"""Post hoc time-varying adherence sensitivity for the frozen cohort."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

from preliminary_target_trial_modeling import prepare_covariates


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


BASE_COVARIATES = (
    "age_c + male + C(admission_type) + C(era) + C(careunit_group) + "
    "C(admission_location) + prior_hospitalizations_6mo + charlson_c + "
    "braden_activity_c + braden_activity_missing + sofa_c + rass_c + "
    "rass_missing + lactate_c + lactate_missing + fio2_c + fio2_missing + "
    "peep_c + peep_missing + vasoactive_any + imv_day1"
)

CLINICAL_COVARIATES = (
    "prev_rass_c + prev_rass_missing + prev_gcs_c + prev_gcs_missing + "
    "prev_map_c + prev_map_missing + prev_lactate_log + "
    "prev_lactate_missing + prev_ne_log + prev_ne_missing"
)

DOCUMENTATION_COVARIATES = "prev_records_log + prev_weekend"


def main() -> None:
    stay = prepare_covariates(
        pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    )
    stay_ids = set(stay["stay_id"].astype(int))
    day_cov = pd.read_parquet(
        DERIVED / "day_level_time_varying_covariates.parquet"
    )
    day_cov["icu_day"] = day_cov["icu_day"].astype(int) + 1
    rename = {
        column: "prev_" + column
        for column in day_cov.columns
        if column not in {"stay_id", "icu_day"}
    }
    day_cov = day_cov.rename(columns=rename)

    days = pd.read_parquet(
        DERIVED / "preliminary_activity_state_days.parquet"
    )
    eligible = days.loc[
        days["stay_id"].isin(stay_ids) & days["team_eligible_day"]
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
        day_cov, on=["stay_id", "icu_day"], how="left", validate="one_to_one"
    )
    for source, target in (
        ("prev_daily_rass_min", "prev_rass"),
        ("prev_daily_gcs_min", "prev_gcs"),
        ("prev_daily_map_min", "prev_map"),
        ("prev_daily_lactate_max", "prev_lactate"),
        ("prev_daily_ne_max", "prev_ne"),
        ("prev_n_primary_records", "prev_records"),
    ):
        if target == "prev_rass":
            eligible[f"{target}_missing"] = eligible[source].isna().astype(int)
            eligible[f"{target}_c"] = eligible[source].fillna(0.0)
        elif target == "prev_gcs":
            median = eligible[source].median()
            eligible[f"{target}_missing"] = eligible[source].isna().astype(int)
            eligible[f"{target}_c"] = eligible[source].fillna(median) - median
        elif target == "prev_lactate":
            transformed = np.log1p(eligible[source].clip(lower=0))
            median = transformed.median()
            eligible[f"{target}_missing"] = eligible[source].isna().astype(int)
            eligible[f"{target}_log"] = (
                transformed.fillna(median) - median
            )
        elif target == "prev_ne":
            transformed = np.log1p(
                100 * eligible[source].clip(lower=0)
            )
            median = transformed.median()
            eligible[f"{target}_missing"] = eligible[source].isna().astype(int)
            eligible[f"{target}_log"] = (
                transformed.fillna(median) - median
            )
        elif target == "prev_map":
            median = eligible[source].median()
            eligible[f"{target}_missing"] = eligible[source].isna().astype(int)
            eligible[f"{target}_c"] = eligible[source].fillna(median) - median
        elif target == "prev_records":
            eligible["prev_records_log"] = np.log1p(
                eligible[source].fillna(0)
            )
    eligible["prev_weekend"] = (
        eligible["prev_weekend"].fillna(0).astype(float)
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

    outcome_covariates = (
        "strategy_a + age_c + male + C(admission_type) + "
        "C(admission_location) + prior_hospitalizations_6mo + charlson_c + "
        "braden_activity_c + braden_activity_missing + C(era) + "
        "C(careunit_group) + sofa_c + rass_c + rass_missing + lactate_c + "
        "lactate_missing + fio2_c + fio2_missing + peep_c + peep_missing + "
        "vasoactive_any + imv_day1"
    )

    specs = {
        "baseline": f"adherent ~ {BASE_COVARIATES} + eligible_index + prior_adherent",
        "time_varying_sedation": (
            f"adherent ~ {BASE_COVARIATES} + eligible_index + prior_adherent "
            "+ prev_rass_c + prev_rass_missing"
        ),
        "time_varying_sedation_documentation": (
            f"adherent ~ {BASE_COVARIATES} + eligible_index + prior_adherent "
            "+ prev_rass_c + prev_rass_missing + prev_records_log + "
            "prev_weekend"
        ),
        "time_varying_clinical": (
            f"adherent ~ {BASE_COVARIATES} + eligible_index + prior_adherent "
            f"+ {CLINICAL_COVARIATES}"
        ),
        "time_varying_clinical_documentation": (
            f"adherent ~ {BASE_COVARIATES} + eligible_index + prior_adherent "
            f"+ {CLINICAL_COVARIATES} + {DOCUMENTATION_COVARIATES}"
        ),
    }
    results = {}
    for name, formula in specs.items():
        model = smf.glm(
            formula=formula,
            data=eligible,
            family=sm.families.Binomial(),
        ).fit()
        work = eligible.copy()
        work["adherence_probability"] = np.clip(
            model.predict(work), 0.01, 0.99
        )
        clones: list[dict] = []
        for stay_id, group in work.groupby("stay_id", sort=False):
            group = group.sort_values("eligible_index")
            probabilities = group["adherence_probability"].to_numpy()
            states = group["activity_state"].astype(str).to_numpy()
            indices = group["eligible_index"].to_numpy()
            base = group.iloc[0]
            for origin in indices:
                clones.append(
                    {
                        "stay_id": int(stay_id),
                        "strategy": "B_natural",
                        "strategy_a": 0,
                        "origin_index": int(origin),
                        "artificial_censor_weight": 1.0,
                        **{column: base[column] for column in baseline_columns},
                    }
                )
            for pos, origin in enumerate(indices):
                if states[pos] != "S3":
                    continue
                if len(states[pos + 1 :]) and np.any(
                    states[pos + 1 :] != "S3"
                ):
                    continue
                weight = float(np.prod(1.0 / probabilities[pos:]))
                clones.append(
                    {
                        "stay_id": int(stay_id),
                        "strategy": "A_every_eligible",
                        "strategy_a": 1,
                        "origin_index": int(origin),
                        "artificial_censor_weight": weight,
                        **{column: base[column] for column in baseline_columns},
                    }
                )
        clone_df = pd.DataFrame(clones)
        clone_df = clone_df.merge(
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
        linear = smf.wls(
            f"daooh90_acute_system ~ {outcome_covariates}",
            data=clone_df,
            weights=clone_df["analytic_weight"],
        ).fit(
            cov_type="cluster",
            cov_kwds={"groups": clone_df["stay_id"]},
        )
        a_weight = clone_df.loc[a_mask, "analytic_weight"].to_numpy()
        effective_n = float(a_weight.sum() ** 2 / np.sum(a_weight**2))
        results[name] = {
            "adherence_formula": formula,
            "adherence_events": int(work["adherent"].sum()),
            "adherence_observations": int(len(work)),
            "adherence_probability_q01": float(
                work["adherence_probability"].quantile(0.01)
            ),
            "adherence_probability_q99": float(
                work["adherence_probability"].quantile(0.99)
            ),
            "strategy_a_surviving_clones": int(a_mask.sum()),
            "strategy_b_clones": int((~a_mask).sum()),
            "strategy_a_weighted_effective_n": effective_n,
            "weight_q01": float(q01),
            "weight_q99": float(q99),
            "linear_difference_days": float(linear.params["strategy_a"]),
            "model_cluster_ci_low": float(
                linear.conf_int().loc["strategy_a", 0]
            ),
            "model_cluster_ci_high": float(
                linear.conf_int().loc["strategy_a", 1]
            ),
        }
        clone_df.to_parquet(
            OUT / f"time_varying_sensitivity_clones_{name}.parquet",
            index=False,
        )

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_TIME_VARYING_ADHERENCE_SENSITIVITY",
        "covariate_timing": (
            "One ICU day before each eligibility day; missing values were "
            "median-filled with explicit missing indicators."
        ),
        "models": results,
        "caveat": (
            "These models expand the adherence model with lagged daily "
            "clinical and documentation covariates. They do not measure "
            "time-varying confounding perfectly and remain post hoc."
        ),
    }
    with (
        OUT / "time_varying_ccw_sensitivity.json"
    ).open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    summary_rows = [
        {"model": name, **values} for name, values in results.items()
    ]
    pd.DataFrame(summary_rows).to_csv(
        OUT / "time_varying_ccw_sensitivity.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
