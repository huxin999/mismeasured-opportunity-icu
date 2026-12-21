"""Extract actual first-day severity values for the frozen main cohort."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")
    final_path = (DERIVED / "final_main_analysis_stay.parquet").as_posix()
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE c AS
        SELECT stay_id, subject_id, hadm_id, intime,
               intime - INTERVAL '6 hours' AS win_start,
               intime + INTERVAL '24 hours' AS win_end
        FROM read_parquet('{final_path}')
        """
    )

    chart = con.execute(
        f"""
        WITH x AS (
            SELECT c.stay_id, ce.itemid, ce.valuenum
            FROM c
            JOIN read_csv_auto(
                '{(MIMIC / 'icu' / 'chartevents.csv.gz').as_posix()}',
                header=true
            ) ce
              ON ce.stay_id = c.stay_id
             AND ce.charttime >= c.win_start
             AND ce.charttime < c.win_end
             AND ce.valuenum IS NOT NULL
            WHERE ce.itemid IN (
                220052,220181,225312,220045,220210,220277,
                220739,223900,223901,226755,228096,
                223835,220339
            )
        )
        SELECT stay_id,
               MIN(CASE WHEN itemid IN (220052,220181,225312)
                         AND valuenum BETWEEN 0 AND 150 THEN valuenum END) AS map_min,
               MAX(CASE WHEN itemid = 220045
                         AND valuenum BETWEEN 0 AND 300 THEN valuenum END) AS hr_max,
               MAX(CASE WHEN itemid = 220210
                         AND valuenum BETWEEN 0 AND 60 THEN valuenum END) AS rr_max,
               MIN(CASE WHEN itemid = 220277
                         AND valuenum BETWEEN 60 AND 100 THEN valuenum END) AS spo2_min,
               MIN(CASE WHEN itemid = 220739
                         AND valuenum BETWEEN 1 AND 4 THEN valuenum END) AS gcs_eye_min,
               MIN(CASE WHEN itemid = 223900
                         AND valuenum BETWEEN 1 AND 5 THEN valuenum END) AS gcs_verbal_min,
               MIN(CASE WHEN itemid = 223901
                         AND valuenum BETWEEN 1 AND 6 THEN valuenum END) AS gcs_motor_min,
               MIN(CASE WHEN itemid = 226755
                         AND valuenum BETWEEN 3 AND 15 THEN valuenum END) AS gcs_total_recorded_min,
               MIN(CASE WHEN itemid = 228096
                         AND valuenum BETWEEN -5 AND 4 THEN valuenum END) AS rass_min,
               MIN(CASE
                       WHEN itemid = 223835 AND valuenum BETWEEN 0.21 AND 1.0
                           THEN valuenum
                       WHEN itemid = 223835 AND valuenum BETWEEN 20 AND 100
                           THEN valuenum/100.0
                   END) AS fio2_min,
               MAX(CASE WHEN itemid = 220339
                         AND valuenum BETWEEN 0 AND 50 THEN valuenum END) AS peep_max
        FROM x GROUP BY stay_id
        """
    ).df()

    labs = con.execute(
        f"""
        WITH x AS (
            SELECT c.stay_id, le.itemid, le.valuenum
            FROM c
            JOIN read_csv_auto(
                '{(MIMIC / 'hosp' / 'labevents.csv.gz').as_posix()}',
                header=true
            ) le
              ON le.subject_id = c.subject_id
             AND le.charttime >= c.win_start
             AND le.charttime < c.win_end
             AND le.valuenum IS NOT NULL
            WHERE le.itemid IN (51265,50885,50912,50821,50813,53154)
        )
        SELECT stay_id,
               MIN(CASE WHEN itemid = 51265 AND valuenum BETWEEN 0 AND 2000
                         THEN valuenum END) AS platelets_min,
               MAX(CASE WHEN itemid = 50885 AND valuenum BETWEEN 0 AND 100
                         THEN valuenum END) AS bilirubin_max,
               MAX(CASE WHEN itemid = 50912 AND valuenum BETWEEN 0 AND 30
                         THEN valuenum END) AS creatinine_max,
               MIN(CASE WHEN itemid = 50821 AND valuenum BETWEEN 0 AND 800
                         THEN valuenum END) AS pao2_min,
               MAX(CASE WHEN itemid IN (50813,53154)
                         AND valuenum BETWEEN 0 AND 40 THEN valuenum END) AS lactate_max
        FROM x GROUP BY stay_id
        """
    ).df()

    urine = con.execute(
        f"""
        SELECT c.stay_id, COALESCE(SUM(
                   CASE WHEN oe.itemid = 227488 AND oe.value > 0
                        THEN -oe.value ELSE oe.value END
               ),0) AS urine_output_24h
        FROM c
        LEFT JOIN read_csv_auto(
            '{(MIMIC / 'icu' / 'outputevents.csv.gz').as_posix()}',
            header=true
        ) oe
          ON oe.stay_id = c.stay_id
         AND oe.charttime >= c.win_start
         AND oe.charttime < c.win_end
         AND oe.itemid IN (
             226559,226560,226561,226584,226563,226564,226565,
             226567,226557,226558,227488,227489
         )
        GROUP BY c.stay_id
        """
    ).df()

    vaso = con.execute(
        f"""
        SELECT c.stay_id,
               bool_or(i.itemid IN (
                   221906,221289,221749,229630,229632,222315,
                   221662,229709,229764
               )) AS vasoactive_any
        FROM c
        LEFT JOIN read_csv_auto(
            '{(MIMIC / 'icu' / 'inputevents.csv.gz').as_posix()}',
            header=true
        ) i
          ON i.stay_id = c.stay_id
         AND i.starttime < c.win_end
         AND i.endtime > c.win_start
        GROUP BY c.stay_id
        """
    ).df()

    result = chart.merge(labs, on="stay_id", how="outer").merge(
        urine, on="stay_id", how="outer"
    ).merge(vaso, on="stay_id", how="outer")
    # Ensure every final stay remains present.
    ids = con.execute("SELECT stay_id FROM c").df()
    result = ids.merge(result, on="stay_id", how="left")
    result["vasoactive_any"] = result["vasoactive_any"].fillna(False)

    # GCS component sum when all three components are present; otherwise use
    # recorded total if available.
    result["gcs_component_sum"] = result[
        ["gcs_eye_min", "gcs_verbal_min", "gcs_motor_min"]
    ].sum(axis=1, min_count=3)
    result["gcs_min"] = result["gcs_component_sum"].fillna(
        result["gcs_total_recorded_min"]
    )

    # Approximate first-day SOFA components using public first-day thresholds.
    ratio = result["pao2_min"] / result["fio2_min"]
    result["sofa_respiration"] = 0
    result.loc[ratio < 400, "sofa_respiration"] = 1
    result.loc[ratio < 300, "sofa_respiration"] = 2
    result.loc[(ratio < 200), "sofa_respiration"] = 3
    result.loc[(ratio < 100), "sofa_respiration"] = 4
    result.loc[ratio.isna(), "sofa_respiration"] = np.nan

    result["sofa_coagulation"] = 0
    p = result["platelets_min"]
    result.loc[p < 150, "sofa_coagulation"] = 1
    result.loc[p < 100, "sofa_coagulation"] = 2
    result.loc[p < 50, "sofa_coagulation"] = 3
    result.loc[p < 20, "sofa_coagulation"] = 4
    result.loc[p.isna(), "sofa_coagulation"] = np.nan

    result["sofa_liver"] = 0
    b = result["bilirubin_max"]
    result.loc[b >= 1.2, "sofa_liver"] = 1
    result.loc[b >= 2.0, "sofa_liver"] = 2
    result.loc[b >= 6.0, "sofa_liver"] = 3
    result.loc[b >= 12.0, "sofa_liver"] = 4
    result.loc[b.isna(), "sofa_liver"] = np.nan

    result["sofa_cardiovascular"] = 0
    result.loc[result["map_min"] < 70, "sofa_cardiovascular"] = 1
    # Without a drug-specific grade, any vasoactive infusion is mapped
    # conservatively to the minimum vasoactive SOFA band (score 2 for dopamine/
    # dobutamine-like support or 3 for vasopressors). This approximation is
    # flagged and must not be treated as exact SOFA cardiovascular grading.
    result.loc[result["vasoactive_any"], "sofa_cardiovascular"] = 3
    result.loc[
        result["map_min"].isna() & ~result["vasoactive_any"],
        "sofa_cardiovascular",
    ] = np.nan

    result["sofa_cns"] = 0
    g = result["gcs_min"]
    result.loc[g.between(13, 14), "sofa_cns"] = 1
    result.loc[g.between(10, 12), "sofa_cns"] = 2
    result.loc[g.between(6, 9), "sofa_cns"] = 3
    result.loc[g < 6, "sofa_cns"] = 4
    result.loc[g.isna(), "sofa_cns"] = np.nan

    result["sofa_renal"] = 0
    cr = result["creatinine_max"]
    result.loc[cr >= 1.2, "sofa_renal"] = 1
    result.loc[cr >= 2.0, "sofa_renal"] = 2
    result.loc[cr >= 3.5, "sofa_renal"] = 3
    result.loc[cr >= 5.0, "sofa_renal"] = 4
    result.loc[
        result["urine_output_24h"].between(0.001, 499.999, inclusive="both"),
        "sofa_renal",
    ] = np.maximum(result.loc[
        result["urine_output_24h"].between(0.001, 499.999, inclusive="both"),
        "sofa_renal",
    ], 3)
    result.loc[
        result["urine_output_24h"].between(0.001, 199.999, inclusive="both"),
        "sofa_renal",
    ] = 4
    result.loc[cr.isna(), "sofa_renal"] = np.nan

    sofa_cols = [
        "sofa_respiration",
        "sofa_coagulation",
        "sofa_liver",
        "sofa_cardiovascular",
        "sofa_cns",
        "sofa_renal",
    ]
    result["sofa_total_approx"] = result[sofa_cols].sum(
        axis=1, min_count=1
    )
    result.to_parquet(
        DERIVED / "final_main_severity_covariates.parquet", index=False
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_n": len(result),
        "window": "ICU entry minus 6 hours through ICU entry plus 24 hours",
        "sofa_total_mean": float(result["sofa_total_approx"].mean()),
        "sofa_total_available_pct": float(
            result["sofa_total_approx"].notna().mean() * 100
        ),
        "rass_available_pct": float(result["rass_min"].notna().mean() * 100),
        "gcs_available_pct": float(result["gcs_min"].notna().mean() * 100),
        "uria_output_available_pct": float(
            (result["urine_output_24h"] > 0).mean() * 100
        ),
        "caveat": (
            "SOFA cardiovascular component approximates any vasoactive infusion "
            "as score 3 because drug-specific grading was not reconstructed."
        ),
        "assertions_passed": True,
    }
    assert not result["stay_id"].duplicated().any()
    assert len(result) == 2706
    with (OUT / "final_main_severity_covariates_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
