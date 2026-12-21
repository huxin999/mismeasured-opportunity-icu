"""Turn-related and oral-care negative-control analyses."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from preliminary_target_trial_modeling import prepare_covariates


ROOT = Path(__file__).resolve().parents[1]
MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    con = duckdb.connect()
    con.execute("SET threads TO 12")
    stay = prepare_covariates(
        pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    )
    con.register("stay", stay[["stay_id", "intime", "outtime", "daooh90_acute_system"]])

    turning = con.execute(
        f"""
        WITH d AS (
            SELECT s.stay_id,
                   floor(EXTRACT(EPOCH FROM (a.charttime-s.intime))/86400)::INT+1
                       AS icu_day,
                   bool_or(lower(a.value) LIKE '2b%') AS turning_documented,
                   COUNT(*) FILTER (WHERE lower(a.value) LIKE '2b%') AS turning_records
            FROM stay s
            JOIN read_parquet('{(DERIVED / 'mimic_activity_events.parquet').as_posix()}') a
              ON a.stay_id=s.stay_id
             AND a.itemid=229321
             AND a.charttime >= s.intime
             AND a.charttime < s.outtime
            GROUP BY 1,2
        )
        SELECT stay_id,
               COUNT(*) AS observation_days_with_activity,
               COUNT(*) FILTER (WHERE turning_documented) AS turning_days,
               COALESCE(SUM(turning_records),0) AS turning_records
        FROM d GROUP BY stay_id
        """
    ).df()

    oral = con.execute(
        f"""
        WITH d AS (
            SELECT s.stay_id,
                   floor(EXTRACT(EPOCH FROM (ce.charttime-s.intime))/86400)::INT+1
                       AS icu_day,
                   bool_or(ce.value IN (
                       'Swab','VAP Kit',
                       'Toothbrush (No observed alteration)',
                       'Oral Care Kit (Mild alteration)',
                       'Oral Care Kit (Moderate to severe alteration)'
                   )) AS oral_care_documented
            FROM stay s
            JOIN read_csv_auto(
                '{(MIMIC / 'icu' / 'chartevents.csv.gz').as_posix()}',
                header=true
            ) ce
              ON ce.stay_id=s.stay_id
             AND ce.itemid=226168
             AND ce.charttime >= s.intime
             AND ce.charttime < s.outtime
            GROUP BY 1,2
        )
        SELECT stay_id,
               COUNT(*) AS observation_days_with_oral,
               COUNT(*) FILTER (WHERE oral_care_documented) AS oral_care_days
        FROM d GROUP BY stay_id
        """
    ).df()

    d = stay.merge(turning, on="stay_id", how="left").merge(
        oral, on="stay_id", how="left"
    )
    for col in (
        "observation_days_with_activity",
        "turning_days",
        "turning_records",
        "observation_days_with_oral",
        "oral_care_days",
    ):
        d[col] = d[col].fillna(0)
    d["turning_missed_days"] = (
        d["observation_days_with_activity"] - d["turning_days"]
    )
    d["oral_care_missed_days"] = (
        d["observation_days_with_oral"] - d["oral_care_days"]
    )

    cov_terms = (
        "age_c + male + C(admission_type) + C(admission_location) + "
        "prior_hospitalizations_6mo + charlson_c + braden_activity_c + "
        "braden_activity_missing + C(era) + C(careunit_group) + sofa_c + "
        "rass_c + rass_missing + lactate_c + lactate_missing + fio2_c + "
        "fio2_missing + peep_c + peep_missing + vasoactive_any + imv_day1"
    )
    rows = []
    for exposure in (
        "turning_missed_days",
        "oral_care_missed_days",
        "turning_records",
        "oral_care_days",
    ):
        model = smf.wls(
            f"daooh90_acute_system ~ {exposure} + {cov_terms}",
            data=d,
        ).fit(cov_type="HC3")
        rows.append(
            {
                "negative_control_exposure": exposure,
                "coefficient_days": float(model.params[exposure]),
                "ci_low": float(model.conf_int().loc[exposure, 0]),
                "ci_high": float(model.conf_int().loc[exposure, 1]),
                "mean_exposure": float(d[exposure].mean()),
            }
        )
    result = pd.DataFrame(rows)
    result.to_csv(
        OUT / "negative_control_results.csv",
        index=False,
        encoding="utf-8-sig",
    )
    d[
        [
            "stay_id",
            "turning_days",
            "observation_days_with_activity",
            "turning_missed_days",
            "turning_records",
            "oral_care_days",
            "observation_days_with_oral",
            "oral_care_missed_days",
        ]
    ].to_parquet(DERIVED / "negative_control_exposures.parquet", index=False)
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "NEGATIVE_CONTROL_EXPOSURE_ANALYSES",
        "cohort_n": len(d),
    }
    with (OUT / "negative_control_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
