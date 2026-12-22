"""Post hoc methodological stress analyses requested after independent review.

Outputs are aggregate only. No patient-level records are written to the
repository. Analyses cover:
1. artificial-censoring weight stability, stabilization and truncation;
2. clone-membership overlap diagnostics;
3. selection-weight stabilization and overlap diagnostics;
4. full-cohort missing-record multiple imputation and worst-case bounds;
5. component-level SOFA sensitivity;
6. broader care-intensity and clinical-trajectory stress tests;
7. structured-marker misclassification grid.
"""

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
OUT.mkdir(parents=True, exist_ok=True)

BASE_COVARIATES = (
    "age_c + male + C(admission_type) + C(admission_location) + "
    "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
    "braden_activity_missing + C(era) + C(careunit_group) + sofa_c + "
    "rass_c + rass_missing + lactate_c + lactate_missing + fio2_c + "
    "fio2_missing + peep_c + peep_missing + vasoactive_any + imv_day1"
)


def effective_n(weights: np.ndarray) -> float:
    return float(np.sum(weights) ** 2 / np.sum(weights**2))


def weight_summary(weights: np.ndarray) -> dict[str, float | int]:
    return {
        "n": int(len(weights)),
        "sum": float(np.sum(weights)),
        "mean": float(np.mean(weights)),
        "median": float(np.median(weights)),
        "q95": float(np.quantile(weights, 0.95)),
        "q99": float(np.quantile(weights, 0.99)),
        "max": float(np.max(weights)),
        "effective_n": effective_n(weights),
    }


def fit_outcome(
    data: pd.DataFrame,
    weights: np.ndarray,
    *,
    covariate_formula: str = BASE_COVARIATES,
) -> dict[str, float | int]:
    d = data.copy()
    d["_weight"] = weights
    formula = f"daooh90_acute_system ~ strategy_a + {covariate_formula}"
    model = smf.wls(formula, data=d, weights=d["_weight"]).fit(
        cov_type="cluster",
        cov_kwds={"groups": d["stay_id"]},
    )
    a_w = d.loc[d["strategy_a"].eq(1), "_weight"].to_numpy()
    return {
        "estimate_days": float(model.params["strategy_a"]),
        "cluster_ci_low": float(model.conf_int().loc["strategy_a", 0]),
        "cluster_ci_high": float(model.conf_int().loc["strategy_a", 1]),
        "strategy_a_effective_n": effective_n(a_w),
        "max_weight": float(np.max(weights)),
        "weight_sum": float(np.sum(weights)),
        "design_rank": int(np.linalg.matrix_rank(model.exog)),
        "design_columns": int(model.exog.shape[1]),
    }


def prepare_stay(stay: pd.DataFrame) -> pd.DataFrame:
    d = stay.copy()
    d["age_c"] = (d["age_at_icu"] - d["age_at_icu"].mean()) / 10
    d["male"] = d["gender"].str.upper().eq("M").astype(int)
    d["admission_type"] = d["admission_type"].fillna("UNKNOWN").astype(str)
    d["admission_location"] = (
        d["admission_location"].fillna("INFORMATION NOT AVAILABLE").astype(str)
    )
    d["era"] = d["anchor_year_group"].fillna("UNKNOWN").astype(str)
    units = d["first_careunit"].fillna("UNKNOWN")
    top_units = units.value_counts().head(8).index
    d["careunit_group"] = units.where(units.isin(top_units), "OTHER")
    d["prior_hospitalizations_6mo"] = (
        d["prior_hospitalizations_6mo"].fillna(0).astype(float)
    )
    d["charlson_index"] = d["charlson_index"].fillna(d["charlson_index"].median())
    d["charlson_c"] = (d["charlson_index"] - d["charlson_index"].mean()) / 5
    braden_median = d["braden_activity_first_day_min"].median()
    d["braden_activity_missing"] = (
        d["braden_activity_first_day_min"].isna().astype(int)
    )
    d["braden_activity_c"] = (
        d["braden_activity_first_day_min"].fillna(braden_median) - braden_median
    )
    d["sofa_c"] = (
        d["sofa_total_approx"].fillna(d["sofa_total_approx"].median())
        - d["sofa_total_approx"].median()
    ) / 5
    for source, target in (
        ("rass_min", "rass"),
        ("lactate_max", "lactate"),
        ("fio2_min", "fio2"),
        ("peep_max", "peep"),
    ):
        median = d[source].median()
        d[f"{target}_missing"] = d[source].isna().astype(int)
        d[f"{target}_c"] = d[source].fillna(median) - median
    d["vasoactive_any"] = d["vasoactive_any"].fillna(False).astype(int)
    d["imv_day1"] = (
        d["invasive_ventilation_available"].fillna(False).astype(bool).astype(int)
    )
    return d


def build_stabilized_weights(
    stay: pd.DataFrame,
    clones: pd.DataFrame,
) -> tuple[pd.Series, dict[str, float]]:
    eligible = pd.read_parquet(DERIVED / "preliminary_activity_state_days.parquet")
    eligible = eligible.loc[
        eligible["stay_id"].isin(stay["stay_id"])
        & eligible["team_eligible_day"]
    ].copy()
    eligible = eligible.sort_values(["stay_id", "icu_day"])
    eligible["eligible_index"] = eligible.groupby("stay_id").cumcount() + 1
    eligible["adherent"] = eligible["activity_state"].eq("S3").astype(int)
    eligible["prior_adherent"] = (
        eligible.groupby("stay_id")["adherent"].shift(1).fillna(0)
    )
    eligible = eligible.merge(
        stay[
            [
                "stay_id",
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
        ],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    denominator_formula = (
        "adherent ~ age_c + male + C(admission_type) + C(era) + "
        "C(careunit_group) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1 + eligible_index + "
        "prior_adherent"
    )
    denominator = smf.glm(
        denominator_formula, data=eligible, family=sm.families.Binomial()
    ).fit()
    numerator = smf.glm(
        "adherent ~ eligible_index + prior_adherent",
        data=eligible,
        family=sm.families.Binomial(),
    ).fit()
    eligible["p_den"] = np.clip(denominator.predict(eligible), 0.01, 0.99)
    eligible["p_num"] = np.clip(numerator.predict(eligible), 0.01, 0.99)
    eligible["log_den"] = np.log(eligible["p_den"])
    eligible["log_num"] = np.log(eligible["p_num"])
    eligible["suffix_log_den"] = eligible.groupby("stay_id")["log_den"].transform(
        lambda x: x.iloc[::-1].cumsum().iloc[::-1]
    )
    eligible["suffix_log_num"] = eligible.groupby("stay_id")["log_num"].transform(
        lambda x: x.iloc[::-1].cumsum().iloc[::-1]
    )

    mapping = eligible[
        ["stay_id", "eligible_index", "suffix_log_num", "suffix_log_den"]
    ].rename(columns={"eligible_index": "origin_index"})
    joined = clones[["stay_id", "strategy_a", "origin_index"]].merge(
        mapping,
        on=["stay_id", "origin_index"],
        how="left",
        validate="many_to_one",
    )
    if joined[["suffix_log_num", "suffix_log_den"]].isna().any().any():
        raise RuntimeError("Could not match all Strategy-A clone origins")
    stable_raw = np.exp(joined["suffix_log_num"] - joined["suffix_log_den"])
    stable_raw = np.where(clones["strategy_a"].eq(1), stable_raw, 1.0)
    return pd.Series(stable_raw, index=clones.index), {
        "denominator_probability_min": float(eligible["p_den"].min()),
        "denominator_probability_q05": float(eligible["p_den"].quantile(0.05)),
        "denominator_probability_q95": float(eligible["p_den"].quantile(0.95)),
        "denominator_probability_max": float(eligible["p_den"].max()),
    }


def weight_stability_analyses() -> dict[str, object]:
    stay = prepare_stay(pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet"))
    clones = pd.read_parquet(OUT / "preliminary_target_trial_clones.parquet")
    raw = clones["artificial_censor_weight"].to_numpy(dtype=float)
    a_mask = clones["strategy_a"].eq(1).to_numpy()
    raw_a = raw[a_mask]
    stable_raw_series, support = build_stabilized_weights(stay, clones)
    stable_raw = stable_raw_series.to_numpy(dtype=float)
    stable_a = stable_raw[a_mask]

    scenarios: dict[str, np.ndarray] = {}
    for name, lower, upper in (
        ("unstabilized_1_99", 0.01, 0.99),
        ("unstabilized_2.5_97.5", 0.025, 0.975),
        ("unstabilized_5_95", 0.05, 0.95),
    ):
        lo, hi = np.quantile(raw_a, [lower, upper])
        scenarios[name] = np.where(a_mask, np.clip(raw, lo, hi), raw)
    for cap in (10.0, 20.0, 50.0):
        scenarios[f"unstabilized_cap_{int(cap)}"] = np.where(
            a_mask, np.minimum(raw, cap), raw
        )
    lo, hi = np.quantile(stable_a, [0.01, 0.99])
    scenarios["stabilized_raw"] = stable_raw
    scenarios["stabilized_1_99"] = np.where(
        a_mask, np.clip(stable_raw, lo, hi), stable_raw
    )

    rows = []
    summaries = {}
    for name, weights in scenarios.items():
        estimate = fit_outcome(clones, weights)
        weight_info = weight_summary(weights[a_mask])
        rows.append({"scenario": name, **estimate, **weight_info})
        summaries[name] = {**estimate, **weight_info}

    # Clone-membership overlap diagnostic. This is not a causal treatment
    # propensity score; it measures support for the constructed clone groups.
    overlap_formula = (
        "strategy_a ~ age_c + male + C(admission_type) + C(era) + "
        "C(careunit_group) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1"
    )
    overlap_model = smf.glm(
        overlap_formula, data=clones, family=sm.families.Binomial()
    ).fit()
    e = np.clip(overlap_model.predict(clones), 0.01, 0.99)
    overlap_w = np.where(a_mask, 1.0 - e, e)
    combined_overlap_w = clones["analytic_weight"].to_numpy(dtype=float) * overlap_w
    overlap_estimate = fit_outcome(clones, combined_overlap_w)
    overlap_summary = {
        "membership_probability_min": float(e.min()),
        "membership_probability_q05": float(np.quantile(e, 0.05)),
        "membership_probability_median": float(np.median(e)),
        "membership_probability_q95": float(np.quantile(e, 0.95)),
        "membership_probability_max": float(e.max()),
        "fraction_0.1_to_0.9": float(np.mean((e >= 0.1) & (e <= 0.9))),
        "fraction_0.2_to_0.8": float(np.mean((e >= 0.2) & (e <= 0.8))),
        **overlap_estimate,
        "interpretation": (
            "Diagnostic of support between constructed clone groups; "
            "not a causal treatment propensity-score estimator."
        ),
    }

    pd.DataFrame(rows).to_csv(
        OUT / "weight_stability_truncation_scenarios.csv",
        index=False,
        encoding="utf-8-sig",
    )
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_WEIGHT_STABILITY_AND_TRUNCATION_DIAGNOSTICS",
        "raw_weight_summary": weight_summary(raw_a),
        "current_truncated_weight_summary": weight_summary(
            clones.loc[clones["strategy_a"].eq(1), "analytic_weight"].to_numpy()
        ),
        "stable_raw_weight_summary": weight_summary(stable_a),
        "adherence_model_support": support,
        "scenarios": summaries,
        "clone_membership_overlap_diagnostic": overlap_summary,
    }
    (OUT / "weight_stability_and_overlap_summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def selection_weight_analyses() -> dict[str, object]:
    membership = pd.read_parquet(DERIVED / "final_cohort_membership.parquet")
    team_ids = set(
        membership.loc[membership["final_team_eligible"], "stay_id"].astype(int)
    )
    selected_ids = set(
        membership.loc[
            membership["final_main_record_complete"], "stay_id"
        ].astype(int)
    )
    cohort = pd.read_parquet(DERIVED / "preliminary_record_complete_analysis_stay.parquet")
    cohort = cohort.loc[cohort["stay_id"].isin(team_ids)].copy()
    cohort["selected"] = cohort["stay_id"].isin(selected_ids).astype(int)
    cohort["age_c"] = (cohort["age_at_icu"] - cohort["age_at_icu"].mean()) / 10
    cohort["male"] = cohort["gender"].str.upper().eq("M").astype(int)
    cohort["admission_type"] = cohort["admission_type"].fillna("UNKNOWN").astype(str)
    cohort["admission_location"] = cohort["admission_location"].fillna("UNKNOWN").astype(str)
    cohort["era"] = cohort["anchor_year_group"].fillna("UNKNOWN").astype(str)
    units = cohort["first_careunit"].fillna("UNKNOWN")
    top_units = units.value_counts().head(8).index
    cohort["careunit_group"] = units.where(units.isin(top_units), "OTHER")
    cohort["log_eligible_days"] = np.log1p(cohort["team_eligible_days"])
    cohort["prior"] = cohort["prior_hospitalizations_6mo"].fillna(0)
    cohort["braden"] = cohort["braden_activity_first_day_min"].fillna(
        cohort["braden_activity_first_day_min"].median()
    )
    cohort["charlson"] = cohort["charlson_index"].fillna(cohort["charlson_index"].median())
    cohort["surgical"] = cohort["surgical_service_proxy"].fillna(False).astype(int)
    selection_model = smf.glm(
        "selected ~ age_c + male + C(admission_type) + C(admission_location) + "
        "C(era) + C(careunit_group) + log_eligible_days + prior + charlson + "
        "braden + surgical",
        data=cohort,
        family=sm.families.Binomial(),
    ).fit()
    p = np.clip(selection_model.predict(cohort), 0.01, 0.99)
    cohort["selection_probability"] = p
    prevalence = float(cohort["selected"].mean())
    raw_selection = np.where(
        cohort["selected"].eq(1), prevalence / p, 1.0
    )
    selected_mask = cohort["selected"].eq(1).to_numpy()
    selected_raw = raw_selection[selected_mask]

    clones = pd.read_parquet(OUT / "time_varying_sensitivity_clones_baseline.parquet")
    mapping = pd.DataFrame(
        {
            "stay_id": cohort["stay_id"].to_numpy(),
            "selection_probability": p,
            "selection_weight_raw": raw_selection,
            "selected": cohort["selected"].to_numpy(),
        }
    )
    clones = clones.merge(mapping, on="stay_id", how="left", validate="many_to_one")

    rows = []
    for name, lower, upper in (
        ("stabilized_1_99", 0.01, 0.99),
        ("stabilized_2.5_97.5", 0.025, 0.975),
        ("stabilized_5_95", 0.05, 0.95),
    ):
        lo, hi = np.quantile(selected_raw, [lower, upper])
        sw = np.where(selected_mask, np.clip(raw_selection, lo, hi), 1.0)
        mapping[name] = sw
    for cap in (1.5, 2.0, 3.0):
        sw = np.where(selected_mask, np.minimum(raw_selection, cap), 1.0)
        mapping[f"cap_{cap:.1f}"] = sw
    clones = clones.drop(
        columns=[
            "selection_weight_raw",
            "selected",
        ]
    ).merge(mapping, on="stay_id", how="left", validate="many_to_one")

    summaries = {}
    for name in [
        "stabilized_1_99",
        "stabilized_2.5_97.5",
        "stabilized_5_95",
        "cap_1.5",
        "cap_2.0",
        "cap_3.0",
    ]:
        combined = clones["analytic_weight"].to_numpy(dtype=float) * clones[name].to_numpy(dtype=float)
        estimate = fit_outcome(clones, combined)
        info = {
            "selection_weight_summary": weight_summary(
                clones.loc[clones["strategy_a"].eq(1), name].to_numpy(dtype=float)
            ),
            **estimate,
        }
        summaries[name] = info
        rows.append({"scenario": name, **info, **info["selection_weight_summary"]})

    selected_p = p[selected_mask]
    overlap_weight_selected = 1.0 - selected_p
    mapping["selection_overlap_weight_selected"] = np.where(selected_mask, 1.0 - p, p)
    clones = clones.merge(
        mapping[["stay_id", "selection_overlap_weight_selected"]],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    overlap_combined = (
        clones["analytic_weight"].to_numpy(dtype=float)
        * clones["selection_overlap_weight_selected"].to_numpy(dtype=float)
    )
    overlap_estimate = fit_outcome(clones, overlap_combined)

    pd.DataFrame(rows).to_csv(
        OUT / "selection_weight_stability_scenarios.csv",
        index=False,
        encoding="utf-8-sig",
    )
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_SELECTION_WEIGHT_AND_OVERLAP_DIAGNOSTICS",
        "selection_probability_all": {
            "min": float(np.min(p)),
            "q01": float(np.quantile(p, 0.01)),
            "q05": float(np.quantile(p, 0.05)),
            "median": float(np.median(p)),
            "q95": float(np.quantile(p, 0.95)),
            "q99": float(np.quantile(p, 0.99)),
            "max": float(np.max(p)),
            "fraction_0.1_to_0.9": float(np.mean((p >= 0.1) & (p <= 0.9))),
        },
        "selection_probability_selected": {
            "min": float(np.min(selected_p)),
            "q01": float(np.quantile(selected_p, 0.01)),
            "median": float(np.median(selected_p)),
            "q99": float(np.quantile(selected_p, 0.99)),
            "max": float(np.max(selected_p)),
        },
        "raw_selection_weight_selected": weight_summary(selected_raw),
        "scenarios": summaries,
        "selected_overlap_weight_diagnostic": {
            "weight_summary": weight_summary(overlap_weight_selected),
            **overlap_estimate,
            "interpretation": (
                "Restricts inference toward selected records with overlapping "
                "selection propensity; diagnostic only."
            ),
        },
    }
    (OUT / "selection_weight_and_overlap_summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def full_cohort_missingness_analyses() -> dict[str, object]:
    membership = pd.read_parquet(DERIVED / "final_cohort_membership.parquet")
    team = membership.loc[membership["final_team_eligible"]].copy()
    demographics = pd.read_parquet(
        DERIVED / "preliminary_record_complete_analysis_stay.parquet"
    )
    team = team.merge(
        demographics[
            [
                "stay_id",
                "gender",
                "anchor_year_group",
                "admission_type",
                "first_careunit",
            ]
        ],
        on="stay_id",
        how="left",
        validate="one_to_one",
    )
    flags = pd.read_parquet(DERIVED / "mimic_team_8h_window_day_flags.parquet")
    activity = pd.read_parquet(DERIVED / "mimic_activity_icu_days.parquet")
    candidates = flags.loc[flags["B_4h_primary"]].copy()
    candidates = candidates.merge(
        team[
            [
                "stay_id",
                "subject_id",
                "hadm_id",
                "age_at_icu",
                "gender",
                "anchor_year_group",
                "admission_type",
                "admission_location",
                "first_careunit",
                "prior_hospitalizations_6mo",
                "charlson_index",
                "braden_activity_first_day_min",
            ]
        ],
        on="stay_id",
        how="inner",
        validate="many_to_one",
    ).merge(
        activity[
            [
                "stay_id",
                "icu_day",
                "max_level_primary",
                "n_primary_records",
            ]
        ],
        on=["stay_id", "icu_day"],
        how="left",
        validate="one_to_one",
    )
    candidates["recorded"] = candidates["primary_recorded"].fillna(False)
    candidates["state"] = np.select(
        [
            ~candidates["recorded"],
            candidates["max_level_primary"] >= 3,
        ],
        ["S2", "S3"],
        default="S1",
    )
    candidates["age_c"] = (candidates["age_at_icu"] - candidates["age_at_icu"].mean()) / 10
    candidates["male"] = candidates["gender"].str.upper().eq("M").astype(int)
    candidates["admission_type"] = candidates["admission_type"].fillna("UNKNOWN").astype(str)
    candidates["admission_location"] = candidates["admission_location"].fillna("UNKNOWN").astype(str)
    candidates["era"] = candidates["anchor_year_group"].fillna("UNKNOWN").astype(str)
    units = candidates["first_careunit"].fillna("UNKNOWN")
    top_units = units.value_counts().head(8).index
    candidates["careunit_group"] = units.where(units.isin(top_units), "OTHER")
    candidates["prior_hospitalizations_6mo"] = candidates["prior_hospitalizations_6mo"].fillna(0)
    candidates["charlson"] = candidates["charlson_index"].fillna(candidates["charlson_index"].median())
    candidates["braden"] = candidates["braden_activity_first_day_min"].fillna(
        candidates["braden_activity_first_day_min"].median()
    )
    candidates["log_icu_day"] = np.log1p(candidates["icu_day"])
    observed = candidates.loc[candidates["recorded"]].copy()
    observed["s3"] = observed["state"].eq("S3").astype(int)
    model = smf.glm(
        "s3 ~ age_c + male + C(admission_type) + C(admission_location) + "
        "C(era) + C(careunit_group) + prior_hospitalizations_6mo + "
        "charlson + braden + log_icu_day",
        data=observed,
        family=sm.families.Binomial(),
    ).fit()
    missing = candidates.loc[~candidates["recorded"]].copy()
    missing["p_s3"] = np.clip(model.predict(missing), 0.001, 0.999)
    n_total = len(candidates)
    n_recorded = len(observed)
    n_missing = len(missing)
    n_observed_s3 = int(observed["s3"].sum())
    n_observed_s1 = int((observed["state"] == "S1").sum())
    rng = np.random.default_rng(20261222)
    imputed_props = []
    for _ in range(500):
        imputed_s3 = int(
            rng.binomial(1, missing["p_s3"].to_numpy(dtype=float)).sum()
        )
        imputed_props.append((n_observed_s3 + imputed_s3) / n_total)
    imputed_props = np.asarray(imputed_props)
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_FULL_COHORT_MISSING_RECORD_MECHANISM",
        "full_candidate_days": n_total,
        "recorded_days": n_recorded,
        "missing_record_days": n_missing,
        "observed_states_recorded": {
            "S1": n_observed_s1,
            "S3": n_observed_s3,
            "observed_out_of_bed_fraction": float(n_observed_s3 / n_recorded),
            "observed_mro_fraction": float(n_observed_s1 / n_recorded),
        },
        "observed_recorded_fraction_full": float(n_recorded / n_total),
        "missing_model_probability_S3": {
            "mean": float(missing["p_s3"].mean()),
            "min": float(missing["p_s3"].min()),
            "median": float(missing["p_s3"].median()),
            "max": float(missing["p_s3"].max()),
        },
        "mar_multiple_imputation_bernoulli_500": {
            "mean_full_out_of_bed_fraction": float(imputed_props.mean()),
            "predictive_interval_2.5": float(np.quantile(imputed_props, 0.025)),
            "predictive_interval_97.5": float(np.quantile(imputed_props, 0.975)),
            "mean_full_mro_fraction": float(1.0 - imputed_props.mean()),
            "mro_interval_2.5": float(1.0 - np.quantile(imputed_props, 0.975)),
            "mro_interval_97.5": float(1.0 - np.quantile(imputed_props, 0.025)),
            "assumption": "Missing activity records are imputed under MAR from observed baseline variables and ICU day.",
        },
        "worst_case_bounds": {
            "all_missing_days_S1": {
                "full_out_of_bed_fraction": float(n_observed_s3 / n_total),
                "full_mro_fraction": float((n_observed_s1 + n_missing) / n_total),
            },
            "all_missing_days_S3": {
                "full_out_of_bed_fraction": float((n_observed_s3 + n_missing) / n_total),
                "full_mro_fraction": float(n_observed_s1 / n_total),
            },
        },
    }
    (OUT / "full_cohort_missing_record_imputation_bounds.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


def refined_sofa_analyses() -> dict[str, object]:
    clones = pd.read_parquet(OUT / "preliminary_target_trial_clones.parquet")
    stay = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    components = [
        "sofa_respiration",
        "sofa_coagulation",
        "sofa_liver",
        "sofa_cardiovascular",
        "sofa_cns",
        "sofa_renal",
    ]
    c = stay[["stay_id"] + components].copy()
    for comp in components:
        median = c[comp].median()
        c[f"{comp}_missing"] = c[comp].isna().astype(int)
        c[f"{comp}_c"] = c[comp].fillna(median)
    clones = clones.merge(c, on="stay_id", how="left", validate="many_to_one")
    base_without_sofa = BASE_COVARIATES.replace(" + sofa_c", "")
    component_terms = " + ".join(
        [f"{comp}_c" for comp in components]
        + [f"{comp}_missing" for comp in components]
    )
    current = fit_outcome(clones, clones["analytic_weight"].to_numpy(dtype=float))
    component_median = fit_outcome(
        clones,
        clones["analytic_weight"].to_numpy(dtype=float),
        covariate_formula=base_without_sofa + " + " + component_terms,
    )
    complete_mask = clones[components].notna().all(axis=1).to_numpy()
    complete = fit_outcome(
        clones.loc[complete_mask].reset_index(drop=True),
        clones.loc[complete_mask, "analytic_weight"].to_numpy(dtype=float),
        covariate_formula=base_without_sofa + " + " + " + ".join(
            f"{comp}_c" for comp in components
        ),
    )
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_COMPONENT_LEVEL_SOFA_SENSITIVITY",
        "all_component_complete_stays": int(stay[components].notna().all(axis=1).sum()),
        "all_component_complete_stay_fraction": float(
            stay[components].notna().all(axis=1).mean()
        ),
        "current_approximate_sofa": current,
        "component_sofa_median_fill_with_missing_flags": component_median,
        "component_sofa_complete_records_only": {
            "clone_rows": int(complete_mask.sum()),
            **complete,
        },
        "interpretation": (
            "Component-level models are post hoc diagnostics because "
            "respiration and liver components are incomplete."
        ),
    }
    (OUT / "component_level_sofa_sensitivity.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def care_and_trajectory_analyses() -> dict[str, object]:
    clones = pd.read_parquet(OUT / "time_varying_sensitivity_clones_baseline.parquet")
    care = pd.read_parquet(DERIVED / "negative_control_exposures.parquet")
    care["log_turning_records"] = np.log1p(care["turning_records"].fillna(0))
    care["log_oral_records"] = np.log1p(care["oral_care_days"].fillna(0))
    care["turning_missed_fraction"] = (
        care["turning_missed_days"] / care["observation_days_with_activity"].clip(lower=1)
    )
    care["oral_missed_fraction"] = (
        care["oral_care_missed_days"] / care["observation_days_with_oral"].clip(lower=1)
    )
    daily = pd.read_parquet(DERIVED / "day_level_time_varying_covariates.parquet")
    daily = daily.sort_values(["stay_id", "icu_day"])

    def first_last_change(group: pd.DataFrame, column: str) -> float:
        values = group[column].dropna()
        if len(values) < 2:
            return np.nan
        return float(values.iloc[-1] - values.iloc[0])

    rows = []
    for stay_id, group in daily.groupby("stay_id", sort=False):
        rows.append(
            {
                "stay_id": stay_id,
                "mean_primary_records_per_day": float(group["n_primary_records"].mean()),
                "mean_daily_rass_min": float(group["daily_rass_min"].mean()),
                "rass_min_trajectory_change": first_last_change(group, "daily_rass_min"),
                "mean_daily_gcs_min": float(group["daily_gcs_min"].mean()),
                "gcs_min_trajectory_change": first_last_change(group, "daily_gcs_min"),
                "mean_daily_map_min": float(group["daily_map_min"].mean()),
                "max_daily_lactate": float(group["daily_lactate_max"].max()),
                "max_daily_ne": float(group["daily_ne_max"].max()),
                "max_daily_fio2": float(group["daily_fio2_min"].max()),
                "max_daily_peep": float(group["daily_peep_max"].max()),
                "weekend_fraction": float(group["weekend"].mean()),
            }
        )
    trajectory = pd.DataFrame(rows)
    for col in trajectory.columns:
        if col == "stay_id":
            continue
        median = trajectory[col].median()
        trajectory[f"{col}_missing"] = trajectory[col].isna().astype(int)
        if trajectory[col].isna().any():
            trajectory[col] = trajectory[col].fillna(median)
    merged = clones.merge(care, on="stay_id", how="left", validate="many_to_one")
    merged = merged.merge(trajectory, on="stay_id", how="left", validate="many_to_one")
    weights = merged["analytic_weight"].to_numpy(dtype=float)
    care_terms = (
        "log_turning_records + log_oral_records + turning_missed_fraction + "
        "oral_missed_fraction + mean_primary_records_per_day"
    )
    trajectory_terms = (
        "mean_daily_rass_min + rass_min_trajectory_change + "
        "rass_min_trajectory_change_missing + mean_daily_gcs_min + "
        "gcs_min_trajectory_change + gcs_min_trajectory_change_missing + "
        "mean_daily_map_min + max_daily_lactate + max_daily_ne + "
        "max_daily_fio2 + max_daily_peep + weekend_fraction"
    )
    primary = fit_outcome(merged, weights)
    care_model = fit_outcome(
        merged, weights, covariate_formula=BASE_COVARIATES + " + " + care_terms
    )
    trajectory_model = fit_outcome(
        merged,
        weights,
        covariate_formula=BASE_COVARIATES + " + " + trajectory_terms,
    )
    combined_model = fit_outcome(
        merged,
        weights,
        covariate_formula=(
            BASE_COVARIATES + " + " + care_terms + " + " + trajectory_terms
        ),
    )
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_CARE_INTENSITY_AND_TRAJECTORY_STRESS_TEST",
        "models": {
            "primary": primary,
            "care_intensity": care_model,
            "clinical_trajectory": trajectory_model,
            "combined_care_and_trajectory": combined_model,
        },
        "interpretation": (
            "Post-baseline care and trajectory measures are diagnostic "
            "stress tests and may cause overadjustment, collider control or "
            "additional positivity loss."
        ),
    }
    (OUT / "care_intensity_and_trajectory_stress_test.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def structured_marker_bias_grid() -> dict[str, object]:
    annotation = pd.read_parquet(
        DERIVED / "candidate_opportunity_full_structured_annotation.parquet"
    )
    counts = annotation["activity_state"].value_counts()
    n_s1 = int(counts.get("S1", 0))
    n_s2 = int(counts.get("S2", 0))
    n_s3 = int(counts.get("S3", 0))
    n_total = len(annotation)
    direct_n = int(
        annotation.loc[
            annotation["activity_state"].eq("S1"), "direct_oob_evidence"
        ].sum()
    )
    broader_n = int(
        annotation.loc[
            annotation["activity_state"].eq("S1"), "specific_oob_evidence"
        ].sum()
    )
    fractions = {
        "none": 0.0,
        "5pct_S1_reclassified": 0.05,
        "10pct_S1_reclassified": 0.10,
        "direct_marker_discordant": direct_n / n_s1,
        "broader_marker_discordant": broader_n / n_s1,
        "20pct_S1_reclassified": 0.20,
        "30pct_S1_reclassified": 0.30,
        "50pct_S1_reclassified": 0.50,
        "all_S1_reclassified": 1.0,
    }
    rows = []
    for name, fraction in fractions.items():
        reclassified = n_s1 * fraction
        mro = (n_total - n_s3 - reclassified) / n_total
        rows.append(
            {
                "scenario": name,
                "fraction_S1_reclassified_to_out_of_bed": fraction,
                "reclassified_days": reclassified,
                "corrected_MRO_days": n_s1 - reclassified,
                "historical_MRO_proportion": mro,
                "historical_MRO_percent": mro * 100,
            }
        )
    pd.DataFrame(rows).to_csv(
        OUT / "structured_marker_misclassification_grid.csv",
        index=False,
        encoding="utf-8-sig",
    )
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_STRUCTURED_MARKER_MISCLASSIFICATION_SCENARIOS",
        "candidate_days": {"S1": n_s1, "S2": n_s2, "S3": n_s3, "total": n_total},
        "direct_marker_discordant_S1_days": direct_n,
        "broader_marker_discordant_S1_days": broader_n,
        "scenarios": rows,
        "interpretation": (
            "Scenario analysis; the structured markers are not validated "
            "gold-standard measures of delivered care."
        ),
    }
    (OUT / "structured_marker_misclassification_bias_summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def main() -> None:
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_METHODOLOGICAL_STRENGTHENING_ANALYSES_COMPLETE",
        "weight_stability": weight_stability_analyses(),
        "selection_weights": selection_weight_analyses(),
        "missing_records": full_cohort_missingness_analyses(),
        "refined_sofa": refined_sofa_analyses(),
        "care_trajectory": care_and_trajectory_analyses(),
        "structured_marker_bias": structured_marker_bias_grid(),
    }
    (OUT / "methodological_strengthening_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(OUT / "methodological_strengthening_summary.json")


if __name__ == "__main__":
    main()
