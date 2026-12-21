"""Full patient-cluster bootstrap that refits adherence models and weights.

This is the revision-stage uncertainty analysis for CLINIC V4. In every
replicate it resamples stays, refits the adherence model, regenerates clone
weights and truncation thresholds, and then refits the linear, two-part and
sequential outcome models.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
from scipy.special import expit

from preliminary_target_trial_modeling import prepare_covariates


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"
TEMPLATE = OUT / "preliminary_target_trial_clones.parquet"
SEED = 20261220


def weighted_linear(design: np.ndarray, outcome: np.ndarray, weights: np.ndarray) -> np.ndarray:
    root_weight = np.sqrt(weights)
    beta, *_ = np.linalg.lstsq(
        design * root_weight[:, None],
        outcome * root_weight,
        rcond=None,
    )
    return beta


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
        p = expit(augmented @ beta)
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--replicates", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output-prefix", default="full_two_stage_bootstrap_v4")
    args = parser.parse_args()

    stay = prepare_covariates(
        pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    )
    stay_ids = set(stay["stay_id"].astype(int))
    eligible = pd.read_parquet(
        DERIVED / "preliminary_activity_state_days.parquet"
    )
    eligible = eligible.loc[
        eligible["stay_id"].isin(stay_ids) & eligible["team_eligible_day"]
    ].copy()
    eligible = eligible.sort_values(["stay_id", "icu_day"])
    eligible["eligible_index"] = (
        eligible.groupby("stay_id").cumcount() + 1
    )
    eligible["adherent"] = eligible["activity_state"].eq("S3").astype(int)
    eligible["prior_adherent"] = (
        eligible.groupby("stay_id")["adherent"].shift(1).fillna(0)
    )
    baseline_columns = [
        "age_c",
        "male",
        "admission_type",
        "admission_location",
        "prior_hospitalizations_6mo",
        "charlson_c",
        "braden_activity_c",
        "braden_activity_missing",
        "sofa_c",
        "rass_c",
        "rass_missing",
        "lactate_c",
        "lactate_missing",
        "fio2_c",
        "fio2_missing",
        "peep_c",
        "peep_missing",
        "vasoactive_any",
        "imv_day1",
        "era",
        "careunit_group",
    ]
    eligible = eligible.merge(
        stay[["stay_id", *baseline_columns]],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )

    adherence_formula = (
        "adherent ~ age_c + male + C(admission_type) + C(era) + "
        "C(careunit_group) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1 + eligible_index + "
        "prior_adherent"
    )
    adherence_design = patsy.dmatrix(
        adherence_formula.split("~", 1)[1],
        eligible,
        return_type="dataframe",
    )
    adherence_x = adherence_design.to_numpy(dtype=float)
    adherence_y = eligible["adherent"].to_numpy(dtype=float)

    eligible_index_by_stay = {
        int(stay_id): group.index.to_numpy()
        for stay_id, group in eligible.groupby("stay_id", sort=False)
    }
    eligible_count_by_stay = {
        stay_id: len(indices)
        for stay_id, indices in eligible_index_by_stay.items()
    }

    clones = pd.read_parquet(TEMPLATE)
    clones = clones.merge(
        eligible[["stay_id", "eligible_index", "icu_day"]],
        left_on=["stay_id", "origin_index"],
        right_on=["stay_id", "eligible_index"],
        how="left",
        validate="many_to_one",
    )
    if clones["icu_day"].isna().any():
        raise RuntimeError("Some target-trial clones could not be linked to origin ICU day.")
    clones["person_time_to_day90"] = np.maximum(
        90 - (clones["icu_day"] - 1), 1
    )
    clones["any_daooh90"] = (
        clones["daooh90_acute_system"] > 0
    ).astype(float)
    clone_index_by_stay = {
        int(stay_id): group.index.to_numpy()
        for stay_id, group in clones.groupby("stay_id", sort=False)
    }

    outcome_rhs = (
        "strategy_a + age_c + male + C(admission_type) + "
        "C(admission_location) + prior_hospitalizations_6mo + "
        "charlson_c + braden_activity_c + braden_activity_missing + "
        "C(era) + C(careunit_group) + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1"
    )
    outcome_design = patsy.dmatrix(
        outcome_rhs,
        clones,
        return_type="dataframe",
    )
    outcome_x = outcome_design.to_numpy(dtype=float)
    strategy_column = list(outcome_design.columns).index("strategy_a")
    outcome_x0 = outcome_x.copy()
    outcome_x1 = outcome_x.copy()
    outcome_x0[:, strategy_column] = 0
    outcome_x1[:, strategy_column] = 1
    outcome_y = clones["daooh90_acute_system"].to_numpy(dtype=float)
    positive_y = (outcome_y > 0).astype(float)
    any_y = clones["any_daooh90"].to_numpy(dtype=float)
    person_time = clones["person_time_to_day90"].to_numpy(dtype=float)

    all_stays = np.array(sorted(stay_ids), dtype=int)
    rng = np.random.default_rng(args.seed)

    linear_draws = np.empty(args.replicates)
    two_part_draws = np.empty((args.replicates, 3))
    sequential_draws = np.empty((args.replicates, 4))
    weight_stats = []

    for replicate in range(args.replicates):
        sampled_stays = rng.choice(
            all_stays, size=len(all_stays), replace=True
        )

        adherence_offsets: list[tuple[int, int]] = []
        adherence_positions: list[np.ndarray] = []
        cursor = 0
        for stay_id in sampled_stays:
            positions = eligible_index_by_stay[int(stay_id)]
            adherence_positions.append(positions)
            adherence_offsets.append((int(stay_id), cursor))
            cursor += len(positions)
        sampled_adherence_positions = np.concatenate(adherence_positions)
        adherence_beta = weighted_logistic(
            adherence_x[sampled_adherence_positions],
            adherence_y[sampled_adherence_positions],
            np.ones(len(sampled_adherence_positions), dtype=float),
        )
        adherence_augmented = np.column_stack(
            [np.ones(len(sampled_adherence_positions)), adherence_x[sampled_adherence_positions]]
        )
        sampled_probabilities = np.clip(
            expit(adherence_augmented @ adherence_beta),
            0.01,
            0.99,
        )

        probability_by_occurrence: dict[int, np.ndarray] = {}
        for local_occurrence, (stay_id, offset) in enumerate(adherence_offsets):
            count = eligible_count_by_stay[stay_id]
            probability_by_occurrence[local_occurrence] = sampled_probabilities[
                offset : offset + count
            ]

        clone_blocks: list[np.ndarray] = []
        weight_blocks: list[np.ndarray] = []
        person_time_blocks: list[np.ndarray] = []
        outcome_blocks: list[np.ndarray] = []
        positive_blocks: list[np.ndarray] = []
        any_blocks: list[np.ndarray] = []
        strategy_a_mask_blocks: list[np.ndarray] = []

        for local_occurrence, stay_id in enumerate(sampled_stays):
            stay_id = int(stay_id)
            clone_positions = clone_index_by_stay[stay_id]
            block_clones = clones.loc[clone_positions]
            probs = probability_by_occurrence[local_occurrence]
            block_weights = np.ones(len(clone_positions), dtype=float)
            a_positions = block_clones["strategy_a"].to_numpy(dtype=int).astype(bool)
            for row_index, origin_index in enumerate(
                block_clones.loc[a_positions, "origin_index"].to_numpy(dtype=int)
            ):
                target_local_position = np.flatnonzero(a_positions)[row_index]
                block_weights[target_local_position] = float(
                    np.prod(1.0 / probs[origin_index - 1 :])
                )
            clone_blocks.append(outcome_x[clone_positions])
            weight_blocks.append(block_weights)
            person_time_blocks.append(person_time[clone_positions])
            outcome_blocks.append(outcome_y[clone_positions])
            positive_blocks.append(positive_y[clone_positions])
            any_blocks.append(any_y[clone_positions])
            strategy_a_mask_blocks.append(a_positions)

        replicate_x = np.vstack(clone_blocks)
        replicate_weight = np.concatenate(weight_blocks)
        replicate_time = np.concatenate(person_time_blocks)
        replicate_y = np.concatenate(outcome_blocks)
        replicate_positive = np.concatenate(positive_blocks)
        replicate_any = np.concatenate(any_blocks)
        replicate_a_mask = np.concatenate(strategy_a_mask_blocks)
        q01, q99 = np.quantile(
            replicate_weight[replicate_a_mask], [0.01, 0.99]
        )
        replicate_weight[replicate_a_mask] = np.clip(
            replicate_weight[replicate_a_mask], q01, q99
        )
        if replicate == 0:
            a_weight_for_diagnostic = replicate_weight[replicate_a_mask]
            weight_stats = [
                float(q01),
                float(q99),
                float(
                    a_weight_for_diagnostic.sum() ** 2
                    / np.sum(a_weight_for_diagnostic ** 2)
                ),
            ]

        linear_beta = weighted_linear(
            replicate_x, replicate_y, replicate_weight
        )
        linear_draws[replicate] = float(linear_beta[strategy_column])

        prevalence_beta = weighted_logistic(
            replicate_x,
            replicate_positive,
            replicate_weight,
        )
        positive_mask = replicate_y > 0
        intensity_beta = weighted_linear(
            np.column_stack(
                [np.ones(np.sum(positive_mask)), replicate_x[positive_mask]]
            ),
            replicate_y[positive_mask],
            replicate_weight[positive_mask],
        )
        # Fix the strategy counterfactual rows while retaining all other covariates.
        x0_rep = replicate_x.copy()
        x1_rep = replicate_x.copy()
        x0_rep[:, strategy_column] = 0
        x1_rep[:, strategy_column] = 1
        p0 = np.clip(
            expit(np.column_stack([np.ones(len(x0_rep)), x0_rep]) @ prevalence_beta),
            0,
            1,
        )
        p1 = np.clip(
            expit(np.column_stack([np.ones(len(x1_rep)), x1_rep]) @ prevalence_beta),
            0,
            1,
        )
        m0 = np.column_stack([np.ones(len(x0_rep)), x0_rep]) @ intensity_beta
        m1 = np.column_stack([np.ones(len(x1_rep)), x1_rep]) @ intensity_beta
        mean0 = float(np.average(p0 * m0, weights=replicate_weight))
        mean1 = float(np.average(p1 * m1, weights=replicate_weight))
        prevalence_component = float(
            np.average(
                (p1 - p0) * (m0 + m1) / 2,
                weights=replicate_weight,
            )
        )
        intensity_component = float(
            np.average(
                (m1 - m0) * (p0 + p1) / 2,
                weights=replicate_weight,
            )
        )
        two_part_draws[replicate] = [
            mean1 - mean0,
            prevalence_component,
            intensity_component,
        ]

        sequential_weight = replicate_weight * replicate_time / 90.0
        sequential_beta = weighted_logistic(
            replicate_x,
            replicate_any,
            sequential_weight,
        )
        risk0 = float(
            np.average(
                expit(np.column_stack([np.ones(len(x0_rep)), x0_rep]) @ sequential_beta),
                weights=sequential_weight,
            )
        )
        risk1 = float(
            np.average(
                expit(np.column_stack([np.ones(len(x1_rep)), x1_rep]) @ sequential_beta),
                weights=sequential_weight,
            )
        )
        sequential_draws[replicate] = [risk1, risk0, risk1 - risk0, risk1 / risk0]

        if (replicate + 1) % 25 == 0 or replicate == 0:
            print(f"completed {replicate + 1}/{args.replicates}", flush=True)

    def interval(values: np.ndarray) -> list[float]:
        return [
            float(np.quantile(values, 0.025)),
            float(np.quantile(values, 0.975)),
        ]

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "COMPLETE_FULL_TWO_STAGE_REWEIGHTED_PATIENT_CLUSTER_BOOTSTRAP",
        "bootstrap_unit": "stay_id",
        "bootstrap_replicates": args.replicates,
        "seed": args.seed,
        "weights_reestimated": True,
        "truncation_reestimated": True,
        "adherence_model_reestimated": True,
        "linear_ccw": {
            "bootstrap_mean_days": float(linear_draws.mean()),
            "bootstrap_sd_days": float(linear_draws.std(ddof=1)),
            "ci_95": interval(linear_draws),
        },
        "two_part": {
            "difference_ci_95": interval(two_part_draws[:, 0]),
            "nonzero_prevalence_component_ci_95": interval(two_part_draws[:, 1]),
            "conditional_intensity_component_ci_95": interval(two_part_draws[:, 2]),
        },
        "sequential_trial_corroboration": {
            "strategy_a_risk_ci_95": interval(sequential_draws[:, 0]),
            "strategy_b_risk_ci_95": interval(sequential_draws[:, 1]),
            "risk_difference_ci_95": interval(sequential_draws[:, 2]),
            "risk_ratio_ci_95": interval(sequential_draws[:, 3]),
        },
        "first_replicate_weight_diagnostics": {
            "q01": weight_stats[0],
            "q99": weight_stats[1],
            "strategy_a_effective_n": weight_stats[2],
        },
    }
    summary_path = OUT / f"{args.output_prefix}_summary.json"
    draws_path = OUT / f"{args.output_prefix}_draws.csv"
    summary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    pd.DataFrame(
        {
            "replicate": np.arange(1, args.replicates + 1),
            "linear_ccw_days": linear_draws,
            "two_part_difference_days": two_part_draws[:, 0],
            "nonzero_prevalence_component_days": two_part_draws[:, 1],
            "conditional_intensity_component_days": two_part_draws[:, 2],
            "strategy_a_standardized_risk": sequential_draws[:, 0],
            "strategy_b_standardized_risk": sequential_draws[:, 1],
            "risk_difference": sequential_draws[:, 2],
            "risk_ratio": sequential_draws[:, 3],
        }
    ).to_csv(draws_path, index=False, encoding="utf-8-sig")
    print(summary_path)
    print(draws_path)


if __name__ == "__main__":
    main()
