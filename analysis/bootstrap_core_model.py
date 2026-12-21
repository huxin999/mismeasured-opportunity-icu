"""Patient-cluster bootstrap for the frozen-cohort core analyses."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
from scipy.special import expit


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "analysis"
N_BOOT = 1000
SEED = 20261220


def main() -> None:
    clones = pd.read_parquet(OUT / "preliminary_target_trial_clones.parquet")
    days = pd.read_parquet(
        ROOT / "data" / "derived" / "preliminary_activity_state_days.parquet"
    )
    eligible = days.loc[days["team_eligible_day"]].sort_values(
        ["stay_id", "icu_day"]
    )
    eligible["origin_index"] = (
        eligible.groupby("stay_id").cumcount() + 1
    )
    clones = clones.merge(
        eligible[["stay_id", "origin_index", "icu_day"]],
        on=["stay_id", "origin_index"],
        how="left",
        validate="many_to_one",
    )
    clones["person_time_to_day90"] = np.maximum(
        90 - (clones["icu_day"] - 1), 1
    )
    clones["sequential_person_time_weight"] = (
        clones["analytic_weight"]
        * clones["person_time_to_day90"]
        / 90
    )
    clones["any_daooh90"] = (
        clones["daooh90_acute_system"] > 0
    ).astype(int)
    cov_terms = (
        "strategy_a + age_c + male + C(admission_type) + "
        "C(admission_location) + prior_hospitalizations_6mo + charlson_c + "
        "braden_activity_c + braden_activity_missing + C(era) + "
        "C(careunit_group) + sofa_c + rass_c + rass_missing + lactate_c + "
        "lactate_missing + fio2_c + fio2_missing + peep_c + peep_missing + "
        "vasoactive_any + imv_day1"
    )
    matrix = patsy.dmatrix(cov_terms, clones, return_type="dataframe")
    X = matrix.to_numpy(dtype=float)
    y = clones["daooh90_acute_system"].to_numpy(dtype=float)
    w = clones["analytic_weight"].to_numpy(dtype=float)
    seq_y = clones["any_daooh90"].to_numpy(dtype=int)
    seq_w = clones["sequential_person_time_weight"].to_numpy(dtype=float)
    strategy_col = list(matrix.columns).index("strategy_a")
    X0 = X.copy()
    X1 = X.copy()
    X0[:, strategy_col] = 0
    X1[:, strategy_col] = 1

    def weighted_linear(
        design: np.ndarray,
        outcome: np.ndarray,
        weights: np.ndarray,
        intercept: bool = True,
    ) -> np.ndarray:
        if intercept:
            design = np.column_stack([np.ones(len(design)), design])
        # Some admission-location and era cells are empty in the positive
        # outcome subset. A minimum-norm weighted least-squares solve mirrors
        # the reference model's rank-deficient pseudoinverse solution.
        root_weight = np.sqrt(weights)
        weighted_design = design * root_weight[:, None]
        weighted_outcome = outcome * root_weight
        beta, *_ = np.linalg.lstsq(
            weighted_design, weighted_outcome, rcond=None
        )
        return beta

    def linear_difference(indices: np.ndarray) -> float:
        Xi = X[indices]
        yi = y[indices]
        wi = w[indices]
        xtwx = Xi.T @ (Xi * wi[:, None])
        xtwy = Xi.T @ (yi * wi)
        try:
            beta = np.linalg.solve(xtwx, xtwy)
        except np.linalg.LinAlgError:
            beta = np.linalg.pinv(xtwx) @ xtwy
        return float(beta[strategy_col])

    def weighted_logistic(
        design: np.ndarray,
        outcome: np.ndarray,
        weights: np.ndarray,
        max_iter: int = 50,
        ridge: float = 1e-8,
    ) -> np.ndarray:
        augmented = np.column_stack([np.ones(len(design)), design])
        beta = np.zeros(augmented.shape[1])
        for _ in range(max_iter):
            eta = augmented @ beta
            p = expit(eta)
            gradient = augmented.T @ (weights * (outcome - p))
            hessian = augmented.T @ (
                (weights * p * (1 - p))[:, None] * augmented
            )
            hessian += np.eye(hessian.shape[0]) * ridge
            try:
                step = np.linalg.solve(hessian, gradient)
            except np.linalg.LinAlgError:
                step = np.linalg.pinv(hessian) @ gradient
            beta += step
            if np.max(np.abs(step)) < 1e-8:
                break
        return beta

    def two_part(indices: np.ndarray) -> np.ndarray:
        Xi = X[indices]
        yi = y[indices]
        wi = w[indices]
        positive_mask = yi > 0
        prevalence_beta = weighted_logistic(
            Xi, positive_mask.astype(float), wi
        )
        intensity_beta = weighted_linear(
            Xi[positive_mask], yi[positive_mask], wi[positive_mask]
        )
        x0i = X0[indices]
        x1i = X1[indices]
        a0 = np.column_stack([np.ones(len(x0i)), x0i])
        a1 = np.column_stack([np.ones(len(x1i)), x1i])
        p0 = np.clip(expit(a0 @ prevalence_beta), 0, 1)
        p1 = np.clip(expit(a1 @ prevalence_beta), 0, 1)
        m0 = a0 @ intensity_beta
        m1 = a1 @ intensity_beta
        mean0 = float(np.average(p0 * m0, weights=wi))
        mean1 = float(np.average(p1 * m1, weights=wi))
        prevalence_component = float(
            np.average((p1 - p0) * (m0 + m1) / 2, weights=wi)
        )
        intensity_component = float(
            np.average((m1 - m0) * (p0 + p1) / 2, weights=wi)
        )
        return np.array(
            [
                mean1 - mean0,
                prevalence_component,
                intensity_component,
            ]
        )

    def sequential(indices: np.ndarray) -> np.ndarray:
        Xi = X[indices]
        yi = seq_y[indices]
        wi = seq_w[indices]
        beta = weighted_logistic(Xi, yi.astype(float), wi)
        a0 = np.column_stack([np.ones(len(indices)), X0[indices]])
        a1 = np.column_stack([np.ones(len(indices)), X1[indices]])
        risk0 = float(np.average(expit(a0 @ beta), weights=wi))
        risk1 = float(np.average(expit(a1 @ beta), weights=wi))
        return np.array([risk1, risk0, risk1 - risk0, risk1 / risk0])

    row_positions: dict[int, np.ndarray] = {}
    for stay_id, group in clones.groupby("stay_id", sort=False):
        row_positions[int(stay_id)] = group.index.to_numpy()
    stay_ids = np.array(sorted(row_positions), dtype=int)
    rng = np.random.default_rng(SEED)
    all_indices = np.arange(len(clones))
    original_linear = linear_difference(all_indices)
    original_two_part = two_part(all_indices)
    original_sequential = sequential(all_indices)
    linear_draws = np.empty(N_BOOT)
    two_part_draws = np.empty((N_BOOT, 3))
    sequential_draws = np.empty((N_BOOT, 4))
    for b in range(N_BOOT):
        sampled = rng.choice(stay_ids, size=len(stay_ids), replace=True)
        indices = np.concatenate([row_positions[int(s)] for s in sampled])
        linear_draws[b] = linear_difference(indices)
        two_part_draws[b] = two_part(indices)
        sequential_draws[b] = sequential(indices)

    def interval(values: np.ndarray) -> list[float]:
        return [
            float(np.quantile(values, 0.025)),
            float(np.quantile(values, 0.975)),
        ]

    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "COMPLETE_FIXED_WEIGHT_PATIENT_CLUSTER_BOOTSTRAP",
        "bootstrap_unit": "stay_id",
        "bootstrap_replicates": N_BOOT,
        "seed": SEED,
        "linear_ccw": {
            "point_estimate_days": original_linear,
            "bootstrap_mean_days": float(linear_draws.mean()),
            "bootstrap_sd_days": float(linear_draws.std(ddof=1)),
            "ci_95": interval(linear_draws),
        },
        "two_part": {
            "point_difference_days": float(original_two_part[0]),
            "point_nonzero_prevalence_component_days": float(
                original_two_part[1]
            ),
            "point_conditional_intensity_component_days": float(
                original_two_part[2]
            ),
            "difference_ci_95": interval(two_part_draws[:, 0]),
            "nonzero_prevalence_component_ci_95": interval(
                two_part_draws[:, 1]
            ),
            "conditional_intensity_component_ci_95": interval(
                two_part_draws[:, 2]
            ),
        },
        "sequential_trial_corroboration": {
            "point_strategy_a_standardized_risk": float(
                original_sequential[0]
            ),
            "point_strategy_b_standardized_risk": float(
                original_sequential[1]
            ),
            "point_risk_difference": float(original_sequential[2]),
            "point_risk_ratio": float(original_sequential[3]),
            "strategy_a_risk_ci_95": interval(sequential_draws[:, 0]),
            "strategy_b_risk_ci_95": interval(sequential_draws[:, 1]),
            "risk_difference_ci_95": interval(sequential_draws[:, 2]),
            "risk_ratio_ci_95": interval(sequential_draws[:, 3]),
        },
        # Retain earlier top-level keys for existing downstream readers.
        "point_estimate_days": original_linear,
        "bootstrap_mean_days": float(linear_draws.mean()),
        "bootstrap_sd_days": float(linear_draws.std(ddof=1)),
        "percentile_ci_2_5": float(np.quantile(linear_draws, 0.025)),
        "percentile_ci_97_5": float(np.quantile(linear_draws, 0.975)),
        "weights_held_fixed": True,
        "caveat": (
            "Bootstrap resamples stays and clusters all clones; inverse-"
            "probability weights are held fixed rather than re-estimated. "
            "The two-part and sequential models are refitted within each "
            "bootstrap resample."
        ),
    }
    with (OUT / "core_model_bootstrap_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    pd.DataFrame(
        {
            "replicate": np.arange(1, N_BOOT + 1),
            "linear_ccw_days": linear_draws,
            "two_part_difference_days": two_part_draws[:, 0],
            "nonzero_prevalence_component_days": two_part_draws[:, 1],
            "conditional_intensity_component_days": two_part_draws[:, 2],
            "strategy_a_standardized_risk": sequential_draws[:, 0],
            "strategy_b_standardized_risk": sequential_draws[:, 1],
            "risk_difference": sequential_draws[:, 2],
            "risk_ratio": sequential_draws[:, 3],
        }
    ).to_csv(
        OUT / "core_model_bootstrap_draws.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
