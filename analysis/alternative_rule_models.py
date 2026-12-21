"""Core CCW weighted linear models under locked alternative exposure rules."""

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


def state_from_day(row: pd.Series, s6: bool = False) -> str:
    if not bool(row["primary_recorded"]):
        return "S2"
    level = row["max_level_primary"]
    if pd.isna(level) or level <= 2:
        return "S1"
    if s6 and int(level) not in {3, 4, 7, 8}:
        return "S1_S6_unreliable"
    return "S3"


def run_rule(days_all: pd.DataFrame, stay: pd.DataFrame, rule_col: str, s6: bool):
    ids = set(stay["stay_id"])
    d = days_all.loc[
        days_all["stay_id"].isin(ids) & days_all[rule_col].fillna(False)
    ].copy()
    d["activity_state"] = d.apply(lambda r: state_from_day(r, s6=s6), axis=1)
    d = d.sort_values(["stay_id", "icu_day"])
    d["eligible_index"] = d.groupby("stay_id").cumcount() + 1
    d["adherent"] = (d["activity_state"] == "S3").astype(int)
    d["prior_adherent"] = d.groupby("stay_id")["adherent"].shift(1).fillna(0)
    covs = [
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
    d = d.merge(stay[covs], on="stay_id", how="left", validate="many_to_one")
    adherence_formula = (
        "adherent ~ age_c + male + C(admission_type) + C(era) + "
        "C(careunit_group) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + sofa_c + rass_c + rass_missing + "
        "lactate_c + lactate_missing + fio2_c + fio2_missing + peep_c + "
        "peep_missing + vasoactive_any + imv_day1 + eligible_index + "
        "prior_adherent"
    )
    am = smf.glm(
        adherence_formula,
        data=d,
        family=sm.families.Binomial(),
    ).fit()
    d["p_adherent"] = np.clip(am.predict(d), 0.01, 0.99)
    clones = []
    for stay_id, group in d.groupby("stay_id", sort=False):
        group = group.sort_values("eligible_index")
        probs = group["p_adherent"].to_numpy()
        states = group["activity_state"].astype(str).to_numpy()
        indices = group["eligible_index"].to_numpy()
        base = group.iloc[0]
        common = {col: base[col] for col in covs if col != "stay_id"}
        for origin in indices:
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy_a": 0,
                    "origin_index": int(origin),
                    "artificial_censor_weight": 1.0,
                    **common,
                }
            )
        for pos, origin in enumerate(indices):
            if states[pos] != "S3":
                continue
            if len(states[pos + 1 :]) and not np.all(states[pos + 1 :] == "S3"):
                continue
            weight = float(np.prod(1.0 / probs[pos:]))
            clones.append(
                {
                    "stay_id": int(stay_id),
                    "strategy_a": 1,
                    "origin_index": int(origin),
                    "artificial_censor_weight": weight,
                    **common,
                }
            )
    clone_df = pd.DataFrame(clones).merge(
        stay[["stay_id", "daooh90_acute_system"]],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    a_weights = clone_df.loc[
        clone_df["strategy_a"] == 1, "artificial_censor_weight"
    ]
    if len(a_weights) == 0:
        return None
    q01, q99 = a_weights.quantile([0.01, 0.99])
    clone_df["analytic_weight"] = clone_df["artificial_censor_weight"]
    clone_df.loc[clone_df["strategy_a"] == 1, "analytic_weight"] = (
        clone_df.loc[clone_df["strategy_a"] == 1, "artificial_censor_weight"]
        .clip(q01, q99)
    )
    cov_terms = (
        "strategy_a + age_c + male + C(admission_type) + "
        "C(admission_location) + prior_hospitalizations_6mo + charlson_c + "
        "braden_activity_c + braden_activity_missing + C(era) + "
        "C(careunit_group) + sofa_c + rass_c + rass_missing + lactate_c + "
        "lactate_missing + fio2_c + fio2_missing + peep_c + peep_missing + "
        "vasoactive_any + imv_day1"
    )
    model = smf.wls(
        f"daooh90_acute_system ~ {cov_terms}",
        data=clone_df,
        weights=clone_df["analytic_weight"],
    ).fit(cov_type="cluster", cov_kwds={"groups": clone_df["stay_id"]})
    return {
        "rule": rule_col,
        "s6_reliability": s6,
        "eligible_day_clone_pool": len(d),
        "strategy_a_surviving": int((clone_df["strategy_a"] == 1).sum()),
        "strategy_b_clones": int((clone_df["strategy_a"] == 0).sum()),
        "weight_q01": float(q01),
        "weight_q99": float(q99),
        "linear_difference_days": float(model.params["strategy_a"]),
        "model_ci_low": float(model.conf_int().loc["strategy_a", 0]),
        "model_ci_high": float(model.conf_int().loc["strategy_a", 1]),
    }


def main() -> None:
    stay = prepare_covariates(pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet"))
    days = pd.read_parquet(DERIVED / "mimic_activity_icu_days.parquet")
    flags = pd.read_parquet(DERIVED / "mimic_team_8h_window_day_flags.parquet")
    days = days.merge(
        flags[["stay_id", "icu_day", "A_1h_upper", "B_4h_primary", "S2b_8h_lower", "S2c_4h_midpoint"]],
        on=["stay_id", "icu_day"],
        how="inner",
        validate="one_to_one",
    )
    specs = [
        ("S2a_1h_upper", "A_1h_upper", False),
        ("S2b_8h_lower", "S2b_8h_lower", False),
        ("S2c_4h_midpoint", "S2c_4h_midpoint", False),
        ("S6_reliable_levels", "B_4h_primary", True),
    ]
    rows = []
    for label, col, s6 in specs:
        result = run_rule(days, stay, col, s6)
        if result:
            result["label"] = label
            rows.append(result)
    out = pd.DataFrame(rows)
    out.to_csv(
        OUT / "alternative_rule_model_estimates.csv",
        index=False,
        encoding="utf-8-sig",
    )
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "CORE_ALTERNATIVE_RULE_MODELS_NO_BOOTSTRAP",
        "cohort_n": len(stay),
        "rule_count": len(out),
    }
    with (OUT / "alternative_rule_model_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
