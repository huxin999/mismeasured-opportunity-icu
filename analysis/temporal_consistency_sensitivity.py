"""Post hoc within-database temporal consistency analysis."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
AN = ROOT / "outputs" / "analysis"


FORMULA = (
    "daooh90_acute_system ~ strategy_a + age_c + male + "
    "C(admission_type) + C(admission_location) + "
    "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
    "braden_activity_missing + C(careunit_group) + sofa_c + rass_c + "
    "rass_missing + lactate_c + lactate_missing + fio2_c + fio2_missing + "
    "peep_c + peep_missing + vasoactive_any + imv_day1"
)


def main() -> None:
    clones = pd.read_parquet(
        AN / "time_varying_sensitivity_clones_baseline.parquet"
    )
    strata = {
        "earlier_eras_2008_2013": [
            "2008 - 2010",
            "2011 - 2013",
        ],
        "later_eras_2014_2022": [
            "2014 - 2016",
            "2017 - 2019",
            "2020 - 2022",
        ],
    }
    results = {}
    for name, eras in strata.items():
        frame = clones.loc[clones["era"].isin(eras)].copy()
        model = smf.wls(
            FORMULA,
            data=frame,
            weights=frame["analytic_weight"],
        ).fit(
            cov_type="cluster",
            cov_kwds={"groups": frame["stay_id"]},
        )
        results[name] = {
            "estimate_days": float(model.params["strategy_a"]),
            "cluster_ci_low": float(model.conf_int().loc["strategy_a", 0]),
            "cluster_ci_high": float(model.conf_int().loc["strategy_a", 1]),
            "clone_rows": int(len(frame)),
            "strategy_a_surviving_clones": int(frame["strategy_a"].sum()),
            "strategy_b_clones": int((frame["strategy_a"] == 0).sum()),
        }
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "POST_HOC_WITHIN_DATABASE_TEMPORAL_CONSISTENCY",
        "models": results,
        "caveat": (
            "Calendar-era strata test within-database temporal consistency. "
            "They are not external validation; the earlier stratum has few "
            "surviving Strategy-A clones and imprecise estimates."
        ),
    }
    with (AN / "temporal_consistency_sensitivity.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    pd.DataFrame(
        [{"stratum": name, **values} for name, values in results.items()]
    ).to_csv(
        AN / "temporal_consistency_sensitivity.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
