"""Continuous-outcome bias-factor contour for residual baseline-function confounding."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    model = json.loads(
        (OUT / "preliminary_target_trial_model_results.json").read_text(
            encoding="utf-8"
        )
    )
    observed = float(model["linear_ccw_strategy_a_minus_b_days"])
    prevalence_differences = np.array([0.05, 0.10, 0.20, 0.30, 0.40, 0.50])
    rows = []
    for p_diff in prevalence_differences:
        required_day_effect = abs(observed) / p_diff
        rows.append(
            {
                "target_true_difference_days": 0.0,
                "required_confounding_bias_days": abs(observed),
                "unmeasured_function_prevalence_difference": p_diff,
                "required_function_outcome_difference_days": required_day_effect,
            }
        )
    for target in (0.5, 1.0, 2.0):
        required_bias = max(abs(observed) - target, 0.0)
        for p_diff in prevalence_differences:
            rows.append(
                {
                    "target_true_difference_days": target,
                    "required_confounding_bias_days": required_bias,
                    "unmeasured_function_prevalence_difference": p_diff,
                    "required_function_outcome_difference_days": (
                        required_bias / p_diff
                    ),
                }
            )
    contour = pd.DataFrame(rows)
    contour.to_csv(
        OUT / "continuous_outcome_bias_factor_contour.csv",
        index=False,
        encoding="utf-8-sig",
    )
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "ENGINE_VALIDATION_ESTIMATE_DO_NOT_CITE",
        "observed_model_difference_days": observed,
        "identity": (
            "For binary unmeasured baseline function U with homogeneous day "
            "effect delta: observed_difference = true_difference + "
            "delta*(prevalence_high - prevalence_low)."
        ),
        "rule": (
            "To reduce the observed difference to zero, confounding bias must "
            "equal the absolute observed difference. The contour reports the "
            "required function-outcome day difference at each prevalence gap."
        ),
        "output": "continuous_outcome_bias_factor_contour.csv",
    }
    with (OUT / "continuous_outcome_bias_factor_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(
        contour.loc[contour["target_true_difference_days"] == 0].to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()
