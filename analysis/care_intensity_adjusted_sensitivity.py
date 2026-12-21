"""Sensitivity adjusting for non-rehabilitation care-documentation intensity."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
AN = ROOT / "outputs" / "analysis"


BASE_OUTCOME_COVARIATES = (
    "age_c + male + C(admission_type) + C(admission_location) + "
    "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
    "braden_activity_missing + C(era) + C(careunit_group) + sofa_c + "
    "rass_c + rass_missing + lactate_c + lactate_missing + fio2_c + "
    "fio2_missing + peep_c + peep_missing + vasoactive_any + imv_day1"
)


def main() -> None:
    clones = pd.read_parquet(
        AN / "time_varying_sensitivity_clones_baseline.parquet"
    )
    care = pd.read_parquet(DERIVED / "negative_control_exposures.parquet")
    care["log_turning_records"] = np.log1p(care["turning_records"].fillna(0))
    care["log_oral_records"] = np.log1p(
        care["oral_care_days"].fillna(0)
    )
    clones = clones.merge(
        care,
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    specs = {
        "primary": "",
        "care_documentation_intensity": (
            "log_turning_records + log_oral_records"
        ),
        "non_rehabilitation_missed_care": (
            "turning_missed_days + oral_care_missed_days"
        ),
        "all_non_rehabilitation_care_measures": (
            "log_turning_records + log_oral_records + "
            "turning_missed_days + oral_care_missed_days"
        ),
    }
    results = {}
    for name, extra in specs.items():
        formula = "daooh90_acute_system ~ strategy_a + " + BASE_OUTCOME_COVARIATES
        if extra:
            formula += " + " + extra
        model = smf.wls(
            formula,
            data=clones,
            weights=clones["analytic_weight"],
        ).fit(
            cov_type="cluster",
            cov_kwds={"groups": clones["stay_id"]},
        )
        results[name] = {
            "estimate_days": float(model.params["strategy_a"]),
            "cluster_ci_low": float(model.conf_int().loc["strategy_a", 0]),
            "cluster_ci_high": float(model.conf_int().loc["strategy_a", 1]),
            "additional_terms": extra or "none",
        }
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_CARE_INTENSITY_ADJUSTED_SENSITIVITY",
        "models": results,
        "caveat": (
            "Non-rehabilitation documentation measures are post-baseline "
            "proxies and may reflect care intensity, observation opportunity "
            "or illness trajectory. These models are diagnostic sensitivities "
            "rather than preferred causal estimators."
        ),
    }
    with (AN / "care_intensity_adjusted_sensitivity.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    pd.DataFrame(
        [{"model": name, **values} for name, values in results.items()]
    ).to_csv(
        AN / "care_intensity_adjusted_sensitivity.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
