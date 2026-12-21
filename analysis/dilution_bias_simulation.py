"""Scenario simulation for exposure dilution by unrecorded missed opportunities."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    stay = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    true_mro = stay["mro_days"].to_numpy(dtype=int)
    n = len(true_mro)
    rng = np.random.default_rng(20261220)
    true_beta = 3.0
    baseline = 50.0
    sigma = float(stay["daooh90_acute_system"].std(ddof=1))
    rows = []
    for dilution in (0.0, 0.20, 0.40, 0.60):
        estimates = []
        for _ in range(1000):
            observed_mro = np.zeros(n, dtype=int)
            for i, count in enumerate(true_mro):
                if count == 0:
                    continue
                retained = rng.binomial(count, 1 - dilution)
                observed_mro[i] = retained
            y = baseline + true_beta * true_mro + rng.normal(0, sigma, n)
            x = sm.add_constant(observed_mro)
            estimate = sm.OLS(y, x).fit().params[1]
            estimates.append(float(estimate))
        estimates = np.asarray(estimates)
        rows.append(
            {
                "dilution_fraction": dilution,
                "true_beta_per_day": true_beta,
                "median_observed_beta": float(np.median(estimates)),
                "mean_observed_beta": float(np.mean(estimates)),
                "bias": float(np.mean(estimates) - true_beta),
                "attenuation_fraction": float(1 - np.mean(estimates) / true_beta),
            }
        )
    result = pd.DataFrame(rows)
    result.to_csv(
        OUT / "dilution_bias_simulation.csv",
        index=False,
        encoding="utf-8-sig",
    )
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "SCENARIO_SIMULATION_NOT_EMPIRICAL_EFFECT",
        "n_stays": n,
        "replicates_per_scenario": 1000,
        "true_beta_days_per_missed_opportunity": true_beta,
        "outcome_sd_from_frozen_cohort": sigma,
        "seed": 20261220,
    }
    with (OUT / "dilution_bias_simulation_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
