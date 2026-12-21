"""Alternative target strategy allowing one eligible ICU day without success."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
import statsmodels.formula.api as smf

from preliminary_target_trial_modeling import prepare_covariates


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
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
    eligible["adherent"] = (eligible["activity_state"] == "S3").astype(int)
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
    adherence_model = smf.glm(
        formula=(
            "adherent ~ age_c + male + C(admission_type) + C(era) + "
            "C(careunit_group) + C(admission_location) + "
            "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
            "braden_activity_missing + sofa_c + rass_c + rass_missing + "
            "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
            "peep_missing + vasoactive_any + imv_day1 + eligible_index + "
            "prior_adherent"
        ),
        data=eligible,
        family=sm.families.Binomial(),
    ).fit()
    eligible["p_success"] = np.clip(
        adherence_model.predict(eligible), 0.01, 0.99
    )
    clones = []
    for stay_id, group in eligible.groupby("stay_id", sort=False):
        group = group.sort_values("eligible_index")
        states = group["adherent"].to_numpy()
        probabilities = group["p_success"].to_numpy()
        indices = group["eligible_index"].to_numpy()
        base = group.iloc[0]
        for origin_position, origin in enumerate(indices):
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy": "B_natural",
                    "strategy_a": 0,
                    "origin_index": int(origin),
                    "artificial_censor_weight": 1.0,
                    **{col: base[col] for col in baseline_columns},
                }
            )
            suffix = states[origin_position:]
            # One failure is allowed, but two consecutive eligible days without
            # documented out-of-bed care violate the grace-period strategy.
            violations = np.where((suffix[:-1] == 0) & (suffix[1:] == 0))[0]
            if len(violations):
                continue
            # Success is forced only on the day immediately after a failure.
            forced_success_positions = np.where(suffix[:-1] == 0)[0] + 1
            weight = float(
                np.prod(1.0 / probabilities[origin_position:][forced_success_positions])
            ) if len(forced_success_positions) else 1.0
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy": "A_one_day_grace",
                    "strategy_a": 1,
                    "origin_index": int(origin),
                    "artificial_censor_weight": weight,
                    **{col: base[col] for col in baseline_columns},
                }
            )
    clone_df = pd.DataFrame(clones).merge(
        stay[
            [
                "stay_id",
                "daooh90_acute_system",
                "daooh90_index_only",
                "daooh90_nursing_lower",
            ]
        ],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    a_mask = clone_df["strategy_a"].eq(1)
    q01, q99 = clone_df.loc[
        a_mask, "artificial_censor_weight"
    ].quantile([0.01, 0.99])
    clone_df["analytic_weight"] = clone_df["artificial_censor_weight"]
    clone_df.loc[a_mask, "analytic_weight"] = clone_df.loc[
        a_mask, "artificial_censor_weight"
    ].clip(q01, q99)
    outcome_formula = (
        "daooh90_acute_system ~ strategy_a + age_c + male + "
        "C(admission_type) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + C(era) + C(careunit_group) + sofa_c + "
        "rass_c + rass_missing + lactate_c + lactate_missing + fio2_c + "
        "fio2_missing + peep_c + peep_missing + vasoactive_any + imv_day1"
    )
    result = smf.wls(
        outcome_formula,
        data=clone_df,
        weights=clone_df["analytic_weight"],
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": clone_df["stay_id"]},
    )
    a_weight = clone_df.loc[a_mask, "analytic_weight"].to_numpy()
    effective_n = float(a_weight.sum() ** 2 / np.sum(a_weight**2))
    matrix = patsy.dmatrix(
        outcome_formula.split("~", 1)[1], clone_df, return_type="dataframe"
    )
    design = matrix.to_numpy(dtype=float)
    outcome = clone_df["daooh90_acute_system"].to_numpy(dtype=float)
    weights = clone_df["analytic_weight"].to_numpy(dtype=float)
    strategy_col = list(matrix.columns).index("strategy_a")

    def beta(indices: np.ndarray) -> float:
        xi = design[indices]
        yi = outcome[indices]
        wi = weights[indices]
        xtwx = xi.T @ (xi * wi[:, None])
        xtwy = xi.T @ (yi * wi)
        try:
            coefficient = np.linalg.solve(xtwx, xtwy)
        except np.linalg.LinAlgError:
            coefficient = np.linalg.pinv(xtwx) @ xtwy
        return float(coefficient[strategy_col])

    row_positions = {
        int(stay_id): group.index.to_numpy()
        for stay_id, group in clone_df.groupby("stay_id", sort=False)
    }
    stay_ids = np.array(sorted(row_positions), dtype=int)
    rng = np.random.default_rng(20261220)
    draws = np.empty(1000)
    for b in range(1000):
        sampled = rng.choice(stay_ids, size=len(stay_ids), replace=True)
        indices = np.concatenate([row_positions[int(s)] for s in sampled])
        draws[b] = beta(indices)
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_ONE_DAY_GRACE_PERIOD_STRATEGY",
        "strategy": (
            "Allow at most one consecutive eligible ICU day without "
            "documented JH-HLM >=3; two consecutive failures censor the "
            "clone. The first eligible day may be the single allowed failure."
        ),
        "strategy_a_surviving_clones": int(a_mask.sum()),
        "strategy_b_clones": int((~a_mask).sum()),
        "strategy_a_weighted_effective_n": effective_n,
        "weight_q01": float(q01),
        "weight_q99": float(q99),
        "linear_difference_days": float(result.params["strategy_a"]),
        "model_cluster_ci_low": float(
            result.conf_int().loc["strategy_a", 0]
        ),
        "model_cluster_ci_high": float(
            result.conf_int().loc["strategy_a", 1]
        ),
        "bootstrap_replicates": 1000,
        "bootstrap_seed": 20261220,
        "bootstrap_ci_low": float(np.quantile(draws, 0.025)),
        "bootstrap_ci_high": float(np.quantile(draws, 0.975)),
        "caveat": (
            "This is a different, more permissive sustained strategy and "
            "does not replace the locked every-eligible-day estimand."
        ),
    }
    clone_df.to_parquet(
        OUT / "grace_period_ccw_clones.parquet", index=False
    )
    pd.DataFrame(
        {"replicate": np.arange(1, 1001), "estimate_days": draws}
    ).to_csv(
        OUT / "grace_period_ccw_bootstrap_draws.csv",
        index=False,
        encoding="utf-8-sig",
    )
    with (OUT / "grace_period_ccw_sensitivity.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
