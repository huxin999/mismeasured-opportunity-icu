"""Provisional clone-censor-weight modeling engine on the unfrozen cohort."""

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


def prepare_covariates(stay: pd.DataFrame) -> pd.DataFrame:
    d = stay.copy()
    d["age_c"] = (d["age_at_icu"] - d["age_at_icu"].mean()) / 10
    d["male"] = (d["gender"].str.upper() == "M").astype(int)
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
    charlson_median = d["charlson_index"].median()
    d["charlson_index"] = d["charlson_index"].fillna(charlson_median)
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


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stay = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    stay = prepare_covariates(stay)
    subgroup = stay.copy()
    subgroup_ids = set(subgroup["stay_id"])

    days = pd.read_parquet(DERIVED / "preliminary_activity_state_days.parquet")
    eligible = days.loc[
        days["stay_id"].isin(subgroup_ids) & days["team_eligible_day"]
    ].copy()
    eligible = eligible.sort_values(["stay_id", "icu_day"])
    eligible["eligible_index"] = (
        eligible.groupby("stay_id").cumcount() + 1
    )
    eligible["adherent"] = (eligible["activity_state"] == "S3").astype(int)
    eligible["prior_adherent"] = (
        eligible.groupby("stay_id")["adherent"].shift(1).fillna(0)
    )
    eligible = eligible.merge(
        subgroup[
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

    adherence_formula = (
        "adherent ~ age_c + male + C(admission_type) + C(era) + "
        "C(careunit_group) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1 + "
        "eligible_index + prior_adherent"
    )
    adherence_model = smf.glm(
        formula=adherence_formula,
        data=eligible,
        family=sm.families.Binomial(),
    ).fit()
    eligible["p_adherent"] = np.clip(
        adherence_model.predict(eligible), 0.01, 0.99
    )

    clones: list[dict] = []
    for stay_id, group in eligible.groupby("stay_id", sort=False):
        group = group.sort_values("eligible_index")
        probs = group["p_adherent"].to_numpy()
        states = group["activity_state"].astype(str).to_numpy()
        indices = group["eligible_index"].to_numpy()
        base = group.iloc[0]

        # Strategy B: natural practice; no artificial censoring.
        for origin in indices:
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy": "B_natural",
                    "strategy_a": 0,
                    "origin_index": int(origin),
                    "artificial_censor_weight": 1.0,
                    "age_c": base["age_c"],
                    "male": base["male"],
                    "admission_type": base["admission_type"],
                    "admission_location": base["admission_location"],
                    "prior_hospitalizations_6mo": base[
                        "prior_hospitalizations_6mo"
                    ],
                    "charlson_c": base["charlson_c"],
                    "braden_activity_c": base["braden_activity_c"],
                    "braden_activity_missing": base[
                        "braden_activity_missing"
                    ],
                    "sofa_c": base["sofa_c"],
                    "rass_c": base["rass_c"],
                    "rass_missing": base["rass_missing"],
                    "lactate_c": base["lactate_c"],
                    "lactate_missing": base["lactate_missing"],
                    "fio2_c": base["fio2_c"],
                    "fio2_missing": base["fio2_missing"],
                    "peep_c": base["peep_c"],
                    "peep_missing": base["peep_missing"],
                    "vasoactive_any": base["vasoactive_any"],
                    "imv_day1": base["imv_day1"],
                    "era": base["era"],
                    "careunit_group": base["careunit_group"],
                }
            )

        # Strategy A: out-of-bed on every TEAM-eligible day from the clone origin.
        # Only clones surviving every later adherence check remain in the
        # weighted outcome regression.
        for pos, origin in enumerate(indices):
            if states[pos] != "S3":
                continue
            future_states = states[pos + 1 :]
            if len(future_states) and not np.all(future_states == "S3"):
                continue
            # Artificial censoring begins at the clone origin: a Strategy-A
            # clone must be out of bed on the origin eligible day and on every
            # later eligible day. All these conditional probabilities enter
            # the inverse-probability product.
            follow_probs = probs[pos:]
            weight = float(np.prod(1.0 / follow_probs))
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy": "A_every_eligible",
                    "strategy_a": 1,
                    "origin_index": int(origin),
                    "artificial_censor_weight": weight,
                    "age_c": base["age_c"],
                    "male": base["male"],
                    "admission_type": base["admission_type"],
                    "admission_location": base["admission_location"],
                    "prior_hospitalizations_6mo": base[
                        "prior_hospitalizations_6mo"
                    ],
                    "charlson_c": base["charlson_c"],
                    "braden_activity_c": base["braden_activity_c"],
                    "braden_activity_missing": base[
                        "braden_activity_missing"
                    ],
                    "sofa_c": base["sofa_c"],
                    "rass_c": base["rass_c"],
                    "rass_missing": base["rass_missing"],
                    "lactate_c": base["lactate_c"],
                    "lactate_missing": base["lactate_missing"],
                    "fio2_c": base["fio2_c"],
                    "fio2_missing": base["fio2_missing"],
                    "peep_c": base["peep_c"],
                    "peep_missing": base["peep_missing"],
                    "vasoactive_any": base["vasoactive_any"],
                    "imv_day1": base["imv_day1"],
                    "era": base["era"],
                    "careunit_group": base["careunit_group"],
                }
            )

    clone_df = pd.DataFrame(clones)
    clone_df = clone_df.merge(
        subgroup[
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

    a_all = clone_df.loc[
        clone_df["strategy_a"] == 1, "artificial_censor_weight"
    ]
    q01, q99 = a_all.quantile([0.01, 0.99])
    clone_df["analytic_weight"] = clone_df["artificial_censor_weight"]
    clone_df.loc[clone_df["strategy_a"] == 1, "analytic_weight"] = (
        clone_df.loc[clone_df["strategy_a"] == 1, "artificial_censor_weight"]
        .clip(q01, q99)
    )
    balance_cols = [
        "age_c",
        "male",
        "prior_hospitalizations_6mo",
        "charlson_c",
        "braden_activity_c",
        "sofa_c",
        "rass_c",
        "lactate_c",
        "fio2_c",
        "peep_c",
        "vasoactive_any",
        "imv_day1",
    ]
    balance_rows = []
    a_mask = clone_df["strategy_a"] == 1
    b_mask = clone_df["strategy_a"] == 0
    for col in balance_cols:
        a_values = clone_df.loc[a_mask, col].astype(float)
        b_values = clone_df.loc[b_mask, col].astype(float)
        a_w = clone_df.loc[a_mask, "analytic_weight"].astype(float)
        b_w = clone_df.loc[b_mask, "analytic_weight"].astype(float)
        a_mean = np.average(a_values, weights=a_w)
        b_mean = np.average(b_values, weights=b_w)
        pooled_sd = np.sqrt(
            (
                np.average((a_values - a_mean) ** 2, weights=a_w)
                + np.average((b_values - b_mean) ** 2, weights=b_w)
            )
            / 2
        )
        balance_rows.append(
            {
                "covariate": col,
                "strategy_a_weighted_mean": float(a_mean),
                "strategy_b_weighted_mean": float(b_mean),
                "weighted_smd": (
                    float((a_mean - b_mean) / pooled_sd)
                    if pooled_sd > 0
                    else 0.0
                ),
            }
        )
    balance = pd.DataFrame(balance_rows)
    balance.to_csv(
        OUT / "core_model_weighted_balance.csv",
        index=False,
        encoding="utf-8-sig",
    )

    cov_terms = (
        "strategy_a + age_c + male + C(admission_type) + "
        "C(admission_location) + prior_hospitalizations_6mo + charlson_c + "
        "braden_activity_c + braden_activity_missing + C(era) + "
        "C(careunit_group) + sofa_c + rass_c + rass_missing + lactate_c + "
        "lactate_missing + fio2_c + fio2_missing + peep_c + peep_missing + "
        "vasoactive_any + imv_day1"
    )
    linear_formula = f"daooh90_acute_system ~ {cov_terms}"
    linear_model = smf.wls(
        linear_formula,
        data=clone_df,
        weights=clone_df["analytic_weight"],
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": clone_df["stay_id"]},
    )

    binary = clone_df.copy()
    binary["positive90"] = (
        binary["daooh90_acute_system"] > 0
    ).astype(int)
    part1_model = smf.glm(
        f"positive90 ~ {cov_terms}",
        data=binary,
        family=sm.families.Binomial(),
        var_weights=binary["analytic_weight"],
    ).fit()

    positive = clone_df.loc[clone_df["daooh90_acute_system"] > 0].copy()
    part2_model = smf.wls(
        f"daooh90_acute_system ~ {cov_terms}",
        data=positive,
        weights=positive["analytic_weight"],
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": positive["stay_id"]},
    )

    # Standardized mean decomposition using both model parts for every clone.
    pred0 = clone_df.copy()
    pred1 = clone_df.copy()
    pred0["strategy_a"] = 0
    pred1["strategy_a"] = 1
    p0 = np.clip(part1_model.predict(pred0), 0, 1)
    p1 = np.clip(part1_model.predict(pred1), 0, 1)
    m0 = part2_model.predict(pred0)
    m1 = part2_model.predict(pred1)
    mean0 = float(np.average(p0 * m0, weights=clone_df["analytic_weight"]))
    mean1 = float(np.average(p1 * m1, weights=clone_df["analytic_weight"]))
    prevalence_component = float(
        np.average((p1 - p0) * (m0 + m1) / 2, weights=clone_df["analytic_weight"])
    )
    intensity_component = float(
        np.average((m1 - m0) * (p0 + p1) / 2, weights=clone_df["analytic_weight"])
    )

    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "CORE_ENGINE_FULL_COVARIATE_PROXY_SET_PENDING_BOOTSTRAP_SENSITIVITIES",
        "cohort_stay_n": len(subgroup),
        "eligible_day_n": len(eligible),
        "strategy_a_clones_surviving": int((clone_df["strategy_a"] == 1).sum()),
        "strategy_b_clones": int((clone_df["strategy_a"] == 0).sum()),
        "weight_q01": float(q01),
        "weight_q99": float(q99),
        "strategy_a_weighted_effective_n": float(
            (clone_df.loc[a_mask, "analytic_weight"].sum() ** 2)
            / (clone_df.loc[a_mask, "analytic_weight"] ** 2).sum()
        ),
        "strategy_b_weighted_effective_n": float(
            (clone_df.loc[b_mask, "analytic_weight"].sum() ** 2)
            / (clone_df.loc[b_mask, "analytic_weight"] ** 2).sum()
        ),
        "max_absolute_weighted_smd": float(balance["weighted_smd"].abs().max()),
        "linear_ccw_strategy_a_minus_b_days": float(
            linear_model.params["strategy_a"]
        ),
        "linear_ci_low": float(linear_model.conf_int().loc["strategy_a", 0]),
        "linear_ci_high": float(linear_model.conf_int().loc["strategy_a", 1]),
        "two_part_mean_a": mean1,
        "two_part_mean_b": mean0,
        "two_part_difference": mean1 - mean0,
        "two_part_prevalence_component": prevalence_component,
        "two_part_intensity_component": intensity_component,
        "caveat": (
            "Core engine on the frozen cohort with D07 proxies plus SOFA, RASS, "
            "lactate, FiO2, PEEP, vasoactive and IMV covariates. Clone-origin "
            "balance, bootstrap uncertainty, sequential trials, splines and "
            "sensitivity models remain before the estimate is final."
        ),
    }
    with (OUT / "preliminary_target_trial_model_results.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    clone_df.to_parquet(OUT / "preliminary_target_trial_clones.parquet", index=False)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
