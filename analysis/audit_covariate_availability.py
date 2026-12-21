"""Audit first-day availability of planned demographic, severity, and clinical covariates."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")

    cohort = (DERIVED / "mimic_admin_feasibility_cohort.parquet").as_posix()
    chart = (DEFAULT_MIMIC / "icu" / "chartevents.csv.gz").as_posix()
    labs = (DEFAULT_MIMIC / "hosp" / "labevents.csv.gz").as_posix()
    inputs = (DEFAULT_MIMIC / "icu" / "inputevents.csv.gz").as_posix()
    outputs = (DEFAULT_MIMIC / "icu" / "outputevents.csv.gz").as_posix()
    procedures = (DEFAULT_MIMIC / "icu" / "procedureevents.csv.gz").as_posix()
    icu = (DEFAULT_MIMIC / "icu" / "icustays.csv.gz").as_posix()
    patients = (DEFAULT_MIMIC / "hosp" / "patients.csv.gz").as_posix()
    admissions = (DEFAULT_MIMIC / "hosp" / "admissions.csv.gz").as_posix()
    services = (DEFAULT_MIMIC / "hosp" / "services.csv.gz").as_posix()

    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE c AS
        SELECT c.*, s.first_careunit, s.last_careunit,
               s.intime - INTERVAL '6 hours' AS win_start,
               s.intime + INTERVAL '24 hours' AS win_end,
               p.gender, p.anchor_year_group,
               a.admission_type, a.insurance, a.race,
               a.hospital_expire_flag
        FROM read_parquet('{cohort}') c
        JOIN read_csv_auto('{icu}', header=true) s ON c.stay_id = s.stay_id
        JOIN read_csv_auto('{patients}', header=true) p
          ON c.subject_id = p.subject_id
        JOIN read_csv_auto('{admissions}', header=true) a
          ON c.hadm_id = a.hadm_id
        """
    )

    # Any service record overlapping the first ICU day; curr_service is used as
    # a post-operative/care-line proxy rather than a definitive surgery flag.
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE svc AS
        SELECT c.stay_id,
               bool_or(lower(s.curr_service) LIKE '%surg%') AS surgical_service_proxy
        FROM c
        JOIN read_csv_auto('{services}', header=true) s
          ON s.hadm_id = c.hadm_id
         AND s.transfertime >= c.intime
         AND s.transfertime < c.intime + INTERVAL '24 hours'
        GROUP BY c.stay_id
        """
    )
    svc = con.execute("SELECT * FROM svc").df()

    chart_flags = con.execute(
        f"""
        WITH x AS (
            SELECT c.stay_id, ce.itemid,
                   CASE
                       WHEN ce.itemid IN (226512,226531,224639) THEN 'weight'
                       WHEN ce.itemid IN (226730,226707) THEN 'height'
                       WHEN ce.itemid BETWEEN 224054 AND 224059 THEN 'braden'
                       WHEN ce.itemid = 228096 THEN 'rass'
                       WHEN ce.itemid IN (220739,223900,223901) THEN 'gcs'
                       WHEN ce.itemid = 220045 THEN 'heart_rate'
                       WHEN ce.itemid IN (220052,220181,225312) THEN 'map'
                       WHEN ce.itemid = 220210 THEN 'respiratory_rate'
                       WHEN ce.itemid = 220277 THEN 'spo2'
                       WHEN ce.itemid = 223835 THEN 'fio2'
                       WHEN ce.itemid = 220339 THEN 'peep'
                   END AS variable
            FROM c
            JOIN read_csv_auto('{chart}', header=true) ce
              ON ce.stay_id = c.stay_id
             AND ce.charttime >= c.win_start
             AND ce.charttime < c.win_end
             AND ce.valuenum IS NOT NULL
            WHERE ce.itemid IN (
                226512,226531,224639,226730,226707,
                224054,224055,224056,224057,224058,224059,
                228096,220739,223900,223901,
                220045,220052,220181,225312,220210,220277,223835,220339
            )
        )
        SELECT stay_id,
               bool_or(variable='weight') AS weight_available,
               bool_or(variable='height') AS height_available,
               bool_or(variable='braden') AS braden_any_available,
               bool_or(variable='rass') AS rass_available,
               bool_or(variable='gcs') AS gcs_any_available,
               bool_or(variable='heart_rate') AS heart_rate_available,
               bool_or(variable='map') AS map_available,
               bool_or(variable='respiratory_rate') AS respiratory_rate_available,
               bool_or(variable='spo2') AS spo2_available,
               bool_or(variable='fio2') AS fio2_available,
               bool_or(variable='peep') AS peep_available
        FROM x GROUP BY stay_id
        """
    ).df()

    lab_flags = con.execute(
        f"""
        WITH x AS (
            SELECT c.stay_id, le.itemid,
                   CASE
                       WHEN le.itemid = 51265 THEN 'platelets'
                       WHEN le.itemid = 50885 THEN 'bilirubin'
                       WHEN le.itemid = 50912 THEN 'creatinine'
                       WHEN le.itemid = 50821 THEN 'pao2'
                       WHEN le.itemid IN (50813,53154) THEN 'lactate'
                   END AS variable
            FROM c
            JOIN read_csv_auto('{labs}', header=true) le
              ON le.subject_id = c.subject_id
             AND le.charttime >= c.win_start
             AND le.charttime < c.win_end
             AND le.valuenum IS NOT NULL
            WHERE le.itemid IN (51265,50885,50912,50821,50813,53154)
        )
        SELECT stay_id,
               bool_or(variable='platelets') AS platelets_available,
               bool_or(variable='bilirubin') AS bilirubin_available,
               bool_or(variable='creatinine') AS creatinine_available,
               bool_or(variable='pao2') AS pao2_available,
               bool_or(variable='lactate') AS lactate_available
        FROM x GROUP BY stay_id
        """
    ).df()

    input_flags = con.execute(
        f"""
        SELECT c.stay_id,
               bool_or(i.itemid IN (221906,221289,221749,229630,229632,222315,221662,229709,229764))
                   AS vasoactive_available,
               bool_or(1=1) AS any_input_available
        FROM c
        LEFT JOIN read_csv_auto('{inputs}', header=true) i
          ON i.stay_id = c.stay_id
         AND i.starttime < c.win_end
         AND i.endtime > c.win_start
        GROUP BY c.stay_id
        """
    ).df()

    output_flags = con.execute(
        f"""
        SELECT c.stay_id,
               bool_or(oe.value IS NOT NULL) AS urine_output_available
        FROM c
        LEFT JOIN read_csv_auto('{outputs}', header=true) oe
          ON oe.stay_id = c.stay_id
         AND oe.charttime >= c.win_start
         AND oe.charttime < c.win_end
        GROUP BY c.stay_id
        """
    ).df()

    procedure_flags = con.execute(
        f"""
        SELECT c.stay_id,
               bool_or(p.itemid = 225792) AS invasive_ventilation_available
        FROM c
        LEFT JOIN read_csv_auto('{procedures}', header=true) p
          ON p.stay_id = c.stay_id
         AND p.starttime < c.win_end
         AND p.endtime > c.win_start
        GROUP BY c.stay_id
        """
    ).df()

    base = con.execute(
        """
        SELECT stay_id, subject_id, hadm_id, age_at_icu, gender,
               first_careunit, last_careunit, anchor_year_group,
               admission_type, insurance, race, hospital_expire_flag
        FROM c ORDER BY stay_id
        """
    ).df()
    base = base.merge(svc, on="stay_id", how="left")
    bool_columns: list[str] = []
    for frame in (svc, chart_flags, lab_flags, input_flags, output_flags, procedure_flags):
        bool_columns.extend(
            col for col in frame.columns if col != "stay_id" and frame[col].dtype == "bool"
        )
    for frame in (chart_flags, lab_flags, input_flags, output_flags, procedure_flags):
        base = base.merge(frame, on="stay_id", how="left", validate="one_to_one")
    for col in sorted(set(bool_columns)):
        base[col] = base[col].astype("boolean").fillna(False).astype(bool)

    base["bmi_available"] = base["weight_available"] & base["height_available"]
    base["gcs_complete"] = (
        base["gcs_any_available"] & True
    )  # any GCS component is retained as availability proxy
    base["sofa_respiration_available"] = (
        base["pao2_available"] & base["fio2_available"]
    )
    base["sofa_coagulation_available"] = base["platelets_available"]
    base["sofa_liver_available"] = base["bilirubin_available"]
    base["sofa_cardiovascular_available"] = (
        base["map_available"] | base["vasoactive_available"]
    )
    base["sofa_cns_available"] = base["gcs_any_available"]
    base["sofa_renal_available"] = (
        base["creatinine_available"] | base["urine_output_available"]
    )
    base["braden_total_proxy_available"] = base["braden_any_available"]
    base["premorbid_function_structured_available"] = False
    base["premorbid_living_structured_available"] = False

    base.to_parquet(
        DERIVED / "first_day_covariate_availability.parquet",
        index=False,
    )

    availability_cols = [
        "gender",
        "age_at_icu",
        "admission_type",
        "first_careunit",
        "anchor_year_group",
        "surgical_service_proxy",
        "weight_available",
        "height_available",
        "bmi_available",
        "braden_any_available",
        "rass_available",
        "gcs_any_available",
        "heart_rate_available",
        "map_available",
        "respiratory_rate_available",
        "spo2_available",
        "fio2_available",
        "peep_available",
        "platelets_available",
        "bilirubin_available",
        "creatinine_available",
        "pao2_available",
        "lactate_available",
        "vasoactive_available",
        "urine_output_available",
        "invasive_ventilation_available",
        "sofa_respiration_available",
        "sofa_coagulation_available",
        "sofa_liver_available",
        "sofa_cardiovascular_available",
        "sofa_cns_available",
        "sofa_renal_available",
        "premorbid_function_structured_available",
        "premorbid_living_structured_available",
    ]
    rows = []
    for col in availability_cols:
        if base[col].dtype == "bool":
            n = int(base[col].sum())
        else:
            n = int(base[col].notna().sum())
        rows.append(
            {
                "variable": col,
                "n_available": n,
                "n_total": len(base),
                "pct_available": n / len(base) * 100,
                "pct_missing": (1 - n / len(base)) * 100,
                "over_30pct_missing": (1 - n / len(base)) > 0.30,
            }
        )
    summary = pd.DataFrame(rows)
    summary.to_csv(
        OUTPUT / "first_day_covariate_availability.csv",
        index=False,
        encoding="utf-8-sig",
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_n": len(base),
        "window": "ICU intime minus 6 hours through ICU intime plus 24 hours",
        "note": (
            "Availability is not variable completeness after cohort restrictions. "
            "Premorbid function/living status and Braden total are not directly "
            "recoverable from the structured fields audited here."
        ),
        "assertions_passed": True,
    }
    assert not base["stay_id"].duplicated().any()
    assert len(base) == 31119
    with (OUTPUT / "first_day_covariate_availability_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
