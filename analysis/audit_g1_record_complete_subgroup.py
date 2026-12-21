"""Apply the V15 G1 40%-60% downgrade to the TEAM 8-hour primary rule."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"
THRESHOLD = 0.40


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")

    stays = con.execute(
        f"""
        SELECT d.stay_id,
               COUNT(*) AS eligible_days,
               SUM(CASE WHEN a.n_primary_records > 0 THEN 1 ELSE 0 END)
                   AS primary_recorded_days
        FROM read_parquet(
            '{(DERIVED / 'mimic_team_8h_window_day_flags.parquet').as_posix()}'
        ) d
        JOIN read_parquet(
            '{(DERIVED / 'mimic_activity_icu_days.parquet').as_posix()}'
        ) a USING (stay_id, icu_day)
        WHERE d.B_4h_primary
        GROUP BY d.stay_id
        ORDER BY d.stay_id
        """
    ).df()
    stays["primary_completeness"] = (
        stays["primary_recorded_days"] / stays["eligible_days"]
    )
    stays["record_complete_subgroup"] = (
        stays["primary_completeness"] >= THRESHOLD
    )

    team_episode_n = int(
        con.execute(
            f"""
            SELECT COUNT(DISTINCT stay_id)
            FROM read_parquet(
                '{(DERIVED / 'mimic_team_8h_eligibility_hourly.parquet').as_posix()}'
            )
            """
        ).fetchone()[0]
    )
    eligible_stay_n = len(stays)
    complete = stays.loc[stays["record_complete_subgroup"]]
    incomplete = stays.loc[~stays["record_complete_subgroup"]]

    full_days = int(stays["eligible_days"].sum())
    full_recorded = int(stays["primary_recorded_days"].sum())
    subgroup_days = int(complete["eligible_days"].sum())
    subgroup_recorded = int(complete["primary_recorded_days"].sum())

    summary = pd.DataFrame(
        [
            {
                "population": "full_team_eligible",
                "n_stays": eligible_stay_n,
                "share_of_team_eligible_stays_pct": 100.0,
                "share_of_all_team_episodes_pct": eligible_stay_n
                / team_episode_n
                * 100,
                "eligible_days": full_days,
                "recorded_days": full_recorded,
                "g1_pct": full_recorded / full_days * 100,
            },
            {
                "population": "record_complete_subgroup_ge_40pct",
                "n_stays": len(complete),
                "share_of_team_eligible_stays_pct": len(complete)
                / eligible_stay_n
                * 100,
                "share_of_all_team_episodes_pct": len(complete)
                / team_episode_n
                * 100,
                "eligible_days": subgroup_days,
                "recorded_days": subgroup_recorded,
                "g1_pct": subgroup_recorded / subgroup_days * 100,
            },
            {
                "population": "below_40pct_excluded_from_main",
                "n_stays": len(incomplete),
                "share_of_team_eligible_stays_pct": len(incomplete)
                / eligible_stay_n
                * 100,
                "share_of_all_team_episodes_pct": len(incomplete)
                / team_episode_n
                * 100,
                "eligible_days": int(incomplete["eligible_days"].sum()),
                "recorded_days": int(incomplete["primary_recorded_days"].sum()),
                "g1_pct": (
                    incomplete["primary_recorded_days"].sum()
                    / incomplete["eligible_days"].sum()
                    * 100
                ),
            },
        ]
    )
    summary.to_csv(
        OUTPUT / "g1_record_complete_subgroup_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )
    stays.to_parquet(
        DERIVED / "g1_record_complete_subgroup.parquet",
        index=False,
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "primary_rule": "B_4h_primary",
        "activity_field": "229321",
        "full_g1_pct": float(full_recorded / full_days * 100),
        "gate_band": "40%-60%",
        "downgrade_required": True,
        "completeness_threshold": THRESHOLD,
        "team_eligible_stays": eligible_stay_n,
        "record_complete_stays": len(complete),
        "record_complete_share_of_team_eligible_stays_pct": float(
            len(complete) / eligible_stay_n * 100
        ),
        "record_complete_share_of_all_team_episodes_pct": float(
            len(complete) / team_episode_n * 100
        ),
        "subgroup_g1_pct": float(subgroup_recorded / subgroup_days * 100),
        "main_analysis_population": "record_complete_subgroup_ge_40pct",
        "required_title_change": "waste -> underuse",
        "required_abstract_result": (
            "report the record-complete subgroup share of the full eligible cohort"
        ),
    }
    with (OUTPUT / "g1_record_complete_subgroup_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("\n")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
