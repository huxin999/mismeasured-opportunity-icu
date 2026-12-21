"""Support-limited categorical dose-response analysis for discrete MRO-days."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf

from preliminary_target_trial_modeling import prepare_covariates


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    d = prepare_covariates(
        pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    )
    d["mro_category"] = d["mro_days"].astype(int).clip(upper=3).astype(str)
    support = (
        d["mro_category"].value_counts().sort_index().rename_axis("category").reset_index(name="n")
    )
    support.to_csv(
        OUT / "mro_dose_support.csv",
        index=False,
        encoding="utf-8-sig",
    )
    cov_terms = (
        "C(mro_category, Treatment(reference='0')) + age_c + male + "
        "C(admission_type) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + C(era) + C(careunit_group) + sofa_c + "
        "rass_c + rass_missing + lactate_c + lactate_missing + fio2_c + "
        "fio2_missing + peep_c + peep_missing + vasoactive_any + imv_day1"
    )
    model = smf.wls(
        f"daooh90_acute_system ~ {cov_terms}",
        data=d,
    ).fit(cov_type="HC3")
    rows = []
    for cat in sorted(d["mro_category"].unique()):
        if cat == "0":
            rows.append(
                {
                    "mro_category": cat,
                    "difference_vs_0_days": 0.0,
                    "ci_low": 0.0,
                    "ci_high": 0.0,
                }
            )
            continue
        term = f"C(mro_category, Treatment(reference='0'))[T.{cat}]"
        rows.append(
            {
                "mro_category": cat,
                "difference_vs_0_days": float(model.params[term]),
                "ci_low": float(model.conf_int().loc[term, 0]),
                "ci_high": float(model.conf_int().loc[term, 1]),
            }
        )
    result = pd.DataFrame(rows)
    result.to_csv(
        OUT / "dose_response_categorical_coefficients.csv",
        index=False,
        encoding="utf-8-sig",
    )
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "SUPPORT_LIMITED_CATEGORICAL_DOSE_RESPONSE",
        "spline_not_estimable_reason": (
            "MRO-days is discrete, strongly concentrated at 0, 1 and 2, "
            "with sparse higher categories; a flexible spline would be "
            "support-driven and is not reported as a primary dose-response."
        ),
        "support": support.to_dict(orient="records"),
    }
    with (OUT / "dose_response_support_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(manifest)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
