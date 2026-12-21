"""Combine the four parallel full two-stage bootstrap partitions."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


OUT = Path(r"D:\1219ICU\outputs\analysis")
PARTS = [f"full_two_stage_bootstrap_v4_part{i}" for i in range(1, 5)]
SUMMARY = OUT / "full_two_stage_bootstrap_v4_summary.json"
DRAWS = OUT / "full_two_stage_bootstrap_v4_draws.csv"


def interval(values: np.ndarray) -> list[float]:
    return [
        float(np.quantile(values, 0.025)),
        float(np.quantile(values, 0.975)),
    ]


def main() -> None:
    frames = [
        pd.read_csv(OUT / f"{prefix}_draws.csv")
        for prefix in PARTS
    ]
    draws = pd.concat(frames, ignore_index=True)
    if len(draws) != 1000:
        raise RuntimeError(f"Expected 1000 bootstrap replicates; found {len(draws)}")
    draws["replicate"] = np.arange(1, len(draws) + 1)
    draws.to_csv(DRAWS, index=False, encoding="utf-8-sig")

    linear = draws["linear_ccw_days"].to_numpy(float)
    two_part = draws["two_part_difference_days"].to_numpy(float)
    prevalence = draws["nonzero_prevalence_component_days"].to_numpy(float)
    intensity = draws["conditional_intensity_component_days"].to_numpy(float)
    risk_a = draws["strategy_a_standardized_risk"].to_numpy(float)
    risk_b = draws["strategy_b_standardized_risk"].to_numpy(float)
    risk_difference = draws["risk_difference"].to_numpy(float)
    risk_ratio = draws["risk_ratio"].to_numpy(float)

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "COMPLETE_FULL_TWO_STAGE_REWEIGHTED_PATIENT_CLUSTER_BOOTSTRAP",
        "bootstrap_unit": "stay_id",
        "bootstrap_replicates": 1000,
        "partition_seeds": [20261221, 20261222, 20261223, 20261224],
        "weights_reestimated": True,
        "truncation_reestimated": True,
        "adherence_model_reestimated": True,
        "linear_ccw": {
            "bootstrap_mean_days": float(linear.mean()),
            "bootstrap_sd_days": float(linear.std(ddof=1)),
            "ci_95": interval(linear),
        },
        "two_part": {
            "difference_ci_95": interval(two_part),
            "nonzero_prevalence_component_ci_95": interval(prevalence),
            "conditional_intensity_component_ci_95": interval(intensity),
        },
        "sequential_trial_corroboration": {
            "strategy_a_risk_ci_95": interval(risk_a),
            "strategy_b_risk_ci_95": interval(risk_b),
            "risk_difference_ci_95": interval(risk_difference),
            "risk_ratio_ci_95": interval(risk_ratio),
        },
    }
    SUMMARY.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(SUMMARY)
    print(DRAWS)


if __name__ == "__main__":
    main()
