"""Reviewer-2 audit of activity-record density across MRO categories."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis" / "mro_record_density_audit.json"


def main() -> None:
    stays = pd.read_parquet(
        DERIVED / "final_main_analysis_stay.parquet",
        columns=["stay_id", "mro_days"],
    )
    days = pd.read_parquet(
        DERIVED / "preliminary_activity_state_days.parquet"
    )
    days = days.loc[
        days["stay_id"].isin(set(stays["stay_id"]))
        & days["team_eligible_day"]
    ]
    density = (
        days.groupby("stay_id", as_index=False)
        .agg(mean_records_per_eligible_day=("n_primary_records", "mean"))
        .merge(stays, on="stay_id", validate="one_to_one")
    )
    categories = {
        "0": density.loc[density["mro_days"].eq(0)],
        "1": density.loc[density["mro_days"].eq(1)],
        "2_or_more": density.loc[density["mro_days"].ge(2)],
        "3_or_more": density.loc[density["mro_days"].ge(3)],
    }
    correlation = spearmanr(
        density["mro_days"],
        density["mean_records_per_eligible_day"],
    )
    payload = {
        "cohort_n": int(len(density)),
        "overall_mean_records": float(
            density["mean_records_per_eligible_day"].mean()
        ),
        "categories": {
            key: {
                "n": int(len(frame)),
                "mean_records": float(
                    frame["mean_records_per_eligible_day"].mean()
                ),
                "median_records": float(
                    frame["mean_records_per_eligible_day"].median()
                ),
            }
            for key, frame in categories.items()
        },
        "spearman_rho": float(correlation.statistic),
        "spearman_p": float(correlation.pvalue),
    }
    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
