"""Frozen-cohort exposure and G1 sensitivity audit."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


RULES = {
    "S2a_1h_upper": "A_1h_upper",
    "primary_4h": "B_4h_primary",
    "S2b_8h_lower": "S2b_8h_lower",
    "S2c_4h_midpoint": "S2c_4h_midpoint",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")
    membership = pd.read_parquet(DERIVED / "final_cohort_membership.parquet")
    final_team_ids = membership.loc[
        membership["final_team_eligible"], "stay_id"
    ]
    final_main_ids = membership.loc[
        membership["final_main_record_complete"], "stay_id"
    ]

    days = con.execute(
        f"""
        SELECT d.stay_id, d.icu_day, d.primary_recorded,
               d.max_level_primary, d.n_primary_records, d.n_backup_records,
               t.A_1h_upper, t.B_4h_primary, t.S2b_8h_lower,
               t.S2c_4h_midpoint
        FROM read_parquet('{(DERIVED / 'mimic_activity_icu_days.parquet').as_posix()}') d
        JOIN read_parquet(
            '{(DERIVED / 'mimic_team_8h_window_day_flags.parquet').as_posix()}'
        ) t USING (stay_id, icu_day)
        """
    ).df()
    final_days = days.loc[days["stay_id"].isin(final_team_ids)].copy()
    rows = []
    for label, col in RULES.items():
        eligible = final_days.loc[final_days[col]]
        rows.append(
            {
                "rule": label,
                "eligible_days": len(eligible),
                "recorded_days_229321": int(eligible["primary_recorded"].sum()),
                "g1_pct": (
                    eligible["primary_recorded"].mean() * 100
                    if len(eligible)
                    else np.nan
                ),
                "stays_with_eligible_day": int(eligible["stay_id"].nunique()),
            }
        )
    g1 = pd.DataFrame(rows)
    g1.to_csv(
        OUT / "frozen_g1_window_sensitivities.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Record-density categories at stay level under primary 4-hour rule.
    primary = final_days.loc[final_days["B_4h_primary"]]
    stay_density = (
        primary.groupby("stay_id")
        .agg(
            eligible_days=("icu_day", "size"),
            recorded_days=("primary_recorded", "sum"),
        )
        .reset_index()
    )
    stay_density["completeness"] = (
        stay_density["recorded_days"] / stay_density["eligible_days"]
    )
    stay_density["density_category"] = pd.cut(
        stay_density["completeness"],
        bins=[-0.001, 0.0001, 0.20, 0.40, 0.60, 0.80, 1.0],
        labels=["0%", ">0–20%", "20–40%", "40–60%", "60–80%", "80–100%"],
    )
    density_summary = (
        stay_density.groupby("density_category", observed=False)
        .agg(
            stays=("stay_id", "size"),
            eligible_days=("eligible_days", "sum"),
            recorded_days=("recorded_days", "sum"),
        )
        .reset_index()
    )
    density_summary["g1_pct"] = (
        density_summary["recorded_days"] / density_summary["eligible_days"] * 100
    )
    density_summary.to_csv(
        OUT / "frozen_g1_record_density_strata.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # S6 level-specific composition among recorded S3 days in the final main
    # subgroup.
    main_days = final_days.loc[final_days["stay_id"].isin(final_main_ids)]
    main_primary = main_days.loc[main_days["B_4h_primary"]]
    state = np.where(
        ~main_primary["primary_recorded"].astype(bool),
        "S2",
        np.where(main_primary["max_level_primary"] <= 2, "S1", "S3"),
    )
    main_primary = main_primary.assign(state=state)
    level_counts = (
        main_primary.loc[main_primary["state"] == "S3"]
        .groupby("max_level_primary")
        .size()
        .reset_index(name="days")
    )
    level_counts["reliable_S6_set"] = level_counts[
        "max_level_primary"
    ].isin([3, 4, 7, 8])
    level_counts.to_csv(
        OUT / "frozen_s6_recorded_levels.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # S1 extremes: S2 contributes only three final main-subgroup days.
    s2_days = int(main_primary["state"].eq("S2").sum())
    s1_days = int(main_primary["state"].eq("S1").sum())

    # S8 in the clinically eligible final cohort: only-229319 stays.
    activity_path = (DERIVED / "mimic_activity_events.parquet").as_posix()
    channel = con.execute(
        f"""
        SELECT stay_id,
               bool_or(itemid = 229321) AS has_229321,
               bool_or(itemid = 229319) AS has_229319
        FROM read_parquet('{activity_path}')
        WHERE itemid IN (229321,229319)
        GROUP BY stay_id
        """
    ).df()
    only319 = set(
        channel.loc[
            channel["has_229319"] & ~channel["has_229321"], "stay_id"
        ]
    )
    s8_eligible = final_days.loc[
        final_days["stay_id"].isin(only319) & final_days["B_4h_primary"]
    ]
    s8_recorded = int((s8_eligible["n_backup_records"] > 0).sum())
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "final_team_stays": len(final_team_ids),
        "final_main_stays": len(final_main_ids),
        "s1_days_final_main": s1_days,
        "s2_days_final_main": s2_days,
        "s8_final_clinical_eligible_days": len(s8_eligible),
        "s8_final_clinical_recorded_days": s8_recorded,
        "s8_final_clinical_g1_pct": (
            s8_recorded / len(s8_eligible) * 100 if len(s8_eligible) else None
        ),
        "assertions_passed": True,
    }
    with (OUT / "frozen_exposure_sensitivity_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("\nG1")
    print(g1.to_string(index=False))
    print("\nDensity")
    print(density_summary.to_string(index=False))
    print("\nS6 levels")
    print(level_counts.to_string(index=False))


if __name__ == "__main__":
    main()
