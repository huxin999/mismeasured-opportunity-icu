"""Standardize the main clones back toward all TEAM-eligible stays."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    membership = pd.read_parquet(DERIVED / "final_cohort_membership.parquet")
    team_ids = set(
        membership.loc[membership["final_team_eligible"], "stay_id"].astype(int)
    )
    selected_ids = set(
        membership.loc[
            membership["final_main_record_complete"], "stay_id"
        ].astype(int)
    )
    cohort = pd.read_parquet(
        DERIVED / "preliminary_record_complete_analysis_stay.parquet"
    )
    cohort = cohort.loc[cohort["stay_id"].isin(team_ids)].copy()
    cohort["selected"] = cohort["stay_id"].isin(selected_ids).astype(int)
    cohort["age_c"] = (
        cohort["age_at_icu"] - cohort["age_at_icu"].mean()
    ) / 10
    cohort["male"] = cohort["gender"].str.upper().eq("M").astype(int)
    cohort["admission_type"] = (
        cohort["admission_type"].fillna("UNKNOWN").astype(str)
    )
    cohort["admission_location"] = (
        cohort["admission_location"].fillna("UNKNOWN").astype(str)
    )
    cohort["era"] = (
        cohort["anchor_year_group"].fillna("UNKNOWN").astype(str)
    )
    units = cohort["first_careunit"].fillna("UNKNOWN")
    top_units = units.value_counts().head(8).index
    cohort["careunit_group"] = units.where(
        units.isin(top_units), "OTHER"
    )
    cohort["log_eligible_days"] = np.log1p(cohort["team_eligible_days"])
    cohort["prior"] = cohort["prior_hospitalizations_6mo"].fillna(0)
    cohort["braden"] = cohort["braden_activity_first_day_min"].fillna(
        cohort["braden_activity_first_day_min"].median()
    )
    cohort["charlson"] = cohort["charlson_index"].fillna(
        cohort["charlson_index"].median()
    )
    cohort["surgical"] = (
        cohort["surgical_service_proxy"].fillna(False).astype(int)
    )
    selection_model = smf.glm(
        formula=(
            "selected ~ age_c + male + C(admission_type) + "
            "C(admission_location) + C(era) + C(careunit_group) + "
            "log_eligible_days + prior + charlson + braden + surgical"
        ),
        data=cohort,
        family=sm.families.Binomial(),
    ).fit()
    cohort["selection_probability"] = np.clip(
        selection_model.predict(cohort), 0.01, 0.99
    )
    prevalence = cohort["selected"].mean()
    cohort["selection_weight"] = np.where(
        cohort["selected"].eq(1),
        prevalence / cohort["selection_probability"],
        1.0,
    )
    selected_weight = cohort.loc[
        cohort["selected"].eq(1), "selection_weight"
    ]
    q01, q99 = selected_weight.quantile([0.01, 0.99])
    cohort["selection_weight_truncated"] = cohort[
        "selection_weight"
    ].clip(q01, q99)

    clones = pd.read_parquet(
        OUT / "time_varying_sensitivity_clones_baseline.parquet"
    )
    clones = clones.merge(
        cohort[["stay_id", "selection_weight_truncated"]],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    clones["combined_weight"] = (
        clones["analytic_weight"] * clones["selection_weight_truncated"]
    )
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
        data=clones,
        weights=clones["combined_weight"],
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": clones["stay_id"]},
    )
    a_mask = clones["strategy_a"].eq(1)
    a_weight = clones.loc[a_mask, "combined_weight"].to_numpy()
    effective_n = float(a_weight.sum() ** 2 / np.sum(a_weight**2))
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_RECORD_COMPLETENESS_SELECTION_STANDARDIZATION",
        "team_eligible_n": int(len(cohort)),
        "main_record_complete_n": int(cohort["selected"].sum()),
        "selection_model_selected_fraction": float(prevalence),
        "selection_probability_main_q01": float(
            cohort.loc[
                cohort["selected"].eq(1), "selection_probability"
            ].quantile(0.01)
        ),
        "selection_probability_main_q99": float(
            cohort.loc[
                cohort["selected"].eq(1), "selection_probability"
            ].quantile(0.99)
        ),
        "selection_weight_q01": float(q01),
        "selection_weight_q99": float(q99),
        "strategy_a_weighted_effective_n": effective_n,
        "linear_difference_days": float(result.params["strategy_a"]),
        "model_cluster_ci_low": float(
            result.conf_int().loc["strategy_a", 0]
        ),
        "model_cluster_ci_high": float(
            result.conf_int().loc["strategy_a", 1]
        ),
        "caveat": (
            "Selection weights use baseline and eligible-day-count variables "
            "available for all TEAM-eligible stays. They do not recover "
            "documentation processes that are unmeasured or absent from the "
            "eligibility construct; combined effective support is low."
        ),
    }
    cohort[
        [
            "stay_id",
            "selected",
            "selection_probability",
            "selection_weight_truncated",
        ]
    ].to_parquet(
        DERIVED / "record_completeness_selection_weights.parquet",
        index=False,
    )
    with (
        OUT / "record_completeness_selection_sensitivity.json"
    ).open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
