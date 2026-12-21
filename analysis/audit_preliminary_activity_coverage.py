"""Describe crude JH-HLM coverage in the administrative feasibility cohort.

This is a bridge to G1, not G1 itself. Denominators here are all ICU days in
the administrative cohort, not physiologically eligible days.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cohort = DERIVED / "mimic_admin_feasibility_cohort.parquet"
    days = DERIVED / "mimic_activity_icu_days.parquet"
    if not cohort.exists() or not days.exists():
        raise SystemExit(
            "Required derived tables are missing. Run the outcome and activity-day audits first."
        )

    con = duckdb.connect()
    stay = con.execute(
        f"""
        WITH x AS (
            SELECT c.stay_id,
                   COUNT(*) AS n_icu_days,
                   COUNT(*) FILTER (WHERE d.primary_recorded) AS n_primary_recorded_days,
                   COUNT(*) FILTER (WHERE d.union_recorded) AS n_union_recorded_days,
                   1.0 * COUNT(*) FILTER (WHERE d.primary_recorded) / COUNT(*) AS primary_day_fraction,
                   1.0 * COUNT(*) FILTER (WHERE d.union_recorded) / COUNT(*) AS union_day_fraction
            FROM read_parquet('{cohort.as_posix()}') c
            JOIN read_parquet('{days.as_posix()}') d USING (stay_id)
            GROUP BY c.stay_id
        )
        SELECT *
        FROM x
        """
    ).df()

    summary = pd.DataFrame(
        [
            {
                "n_stays": len(stay),
                "n_icu_days": int(stay["n_icu_days"].sum()),
                "n_primary_recorded_days": int(stay["n_primary_recorded_days"].sum()),
                "n_union_recorded_days": int(stay["n_union_recorded_days"].sum()),
                "stays_any_primary_record": int((stay["n_primary_recorded_days"] > 0).sum()),
                "stays_any_union_record": int((stay["n_union_recorded_days"] > 0).sum()),
                "stays_zero_union_records": int((stay["n_union_recorded_days"] == 0).sum()),
                "stays_union_day_fraction_ge_20pct": int((stay["union_day_fraction"] >= 0.2).sum()),
                "stays_union_day_fraction_ge_40pct": int((stay["union_day_fraction"] >= 0.4).sum()),
                "stays_all_icu_days_union_recorded": int(
                    (stay["n_union_recorded_days"] == stay["n_icu_days"]).sum()
                ),
            }
        ]
    )
    summary.to_csv(
        OUTPUT / "preliminary_activity_coverage_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    distribution = (
        stay.assign(
            union_fraction_bin=pd.cut(
                stay["union_day_fraction"],
                bins=[-0.001, 0, 0.2, 0.4, 0.6, 0.8, 1.0],
                labels=[
                    "0",
                    "(0,20%)",
                    "[20%,40%)",
                    "[40%,60%)",
                    "[60%,80%)",
                    "[80%,100%]",
                ],
                include_lowest=True,
            )
        )
        .groupby("union_fraction_bin", observed=False)
        .size()
        .reset_index(name="n_stays")
    )
    distribution.to_csv(
        OUTPUT / "preliminary_activity_coverage_distribution.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()

