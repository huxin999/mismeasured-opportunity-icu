"""Sequential-trial-style binary corroboration on cloned eligible-day trials."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    clones = pd.read_parquet(OUT / "preliminary_target_trial_clones.parquet")
    days = pd.read_parquet(
        ROOT / "data" / "derived" / "preliminary_activity_state_days.parquet"
    )
    eligible = days.loc[days["team_eligible_day"]].sort_values(
        ["stay_id", "icu_day"]
    )
    eligible["origin_index"] = eligible.groupby("stay_id").cumcount() + 1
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
        clones["analytic_weight"] * clones["person_time_to_day90"] / 90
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
    model = smf.glm(
        f"any_daooh90 ~ {cov_terms}",
        data=clones,
        family=sm.families.Binomial(),
        var_weights=clones["sequential_person_time_weight"],
    ).fit()
    pred_a = clones.copy()
    pred_b = clones.copy()
    pred_a["strategy_a"] = 1
    pred_b["strategy_a"] = 0
    p_a = model.predict(pred_a)
    p_b = model.predict(pred_b)
    risk_a = float(np.average(p_a, weights=clones["sequential_person_time_weight"]))
    risk_b = float(np.average(p_b, weights=clones["sequential_person_time_weight"]))
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PERSON_TIME_WEIGHTED_CORROBORATION_PENDING_BOOTSTRAP",
        "outcome": "DAOOH90 greater than zero",
        "strategy_a_standardized_risk": risk_a,
        "strategy_b_standardized_risk": risk_b,
        "risk_difference": risk_a - risk_b,
        "risk_ratio": risk_a / risk_b,
        "person_time_weighted": True,
        "mean_person_time_days": float(clones["person_time_to_day90"].mean()),
        "caveat": (
            "Weighted logistic standardized risks using clone IPCW multiplied "
            "by person-time to day 90; cluster bootstrap remains."
        ),
    }
    with (OUT / "sequential_trial_corroboration.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
