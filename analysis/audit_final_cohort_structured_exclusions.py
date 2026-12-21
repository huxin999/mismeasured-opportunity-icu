"""Inventory structured proxy exclusions for the V15 final analytic cohort.

These flags are transparent structured-data proxies. MIMIC-IV cannot reliably
distinguish every clinically unstable fracture, active bleed, or episode of
uncontrolled intracranial pressure; the output keeps each component separate
and reports the union as a conservative proxy rather than a perfect construct.
"""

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
    diagnoses = (DEFAULT_MIMIC / "hosp" / "diagnoses_icd.csv.gz").as_posix()
    admissions = (DEFAULT_MIMIC / "hosp" / "admissions.csv.gz").as_posix()
    procedures = (DEFAULT_MIMIC / "icu" / "procedureevents.csv.gz").as_posix()
    inputs = (DEFAULT_MIMIC / "icu" / "inputevents.csv.gz").as_posix()
    dx_dict = (DEFAULT_MIMIC / "hosp" / "d_icd_diagnoses.csv.gz").as_posix()
    days = (DERIVED / "mimic_activity_icu_days.parquet").as_posix()

    flags = con.execute(
        f"""
        WITH c AS (
            SELECT stay_id, subject_id, hadm_id, intime, outtime
            FROM read_parquet('{cohort}')
        ),
        eligible_admissions AS (
            SELECT c.stay_id, a.subject_id, a.hadm_id, a.admittime
            FROM c
            JOIN read_csv_auto('{admissions}', header=true) a
              ON a.subject_id = c.subject_id
             AND a.admittime <= c.outtime
        ),
        dx AS (
            SELECT e.stay_id, d.icd_version, upper(d.icd_code) AS code,
                   lower(dd.long_title) AS long_title
            FROM eligible_admissions e
            JOIN read_csv_auto('{diagnoses}', header=true) d USING (hadm_id)
            JOIN read_csv_auto('{dx_dict}', header=true) dd
              ON dd.icd_code = d.icd_code
             AND dd.icd_version = d.icd_version
        ),
        dx_flags AS (
            SELECT stay_id,
                   bool_or(
                       (icd_version = 9 AND code LIKE '344%')
                       OR (icd_version = 10 AND code LIKE 'G82%')
                       OR (icd_version = 9 AND code = '78072')
                       OR (icd_version = 10 AND code = 'R532')
                   ) AS paraplegia_proxy,
                   bool_or(
                       (icd_version = 9 AND code = 'V463')
                       OR (icd_version = 10 AND code = 'Z993')
                   ) AS wheelchair_dependence_proxy,
                   bool_or(
                       (icd_version = 9 AND (
                           code LIKE '805%' OR code LIKE '806%'
                           OR code LIKE '808%' OR code LIKE '820%'
                           OR code LIKE '821%'
                       ))
                       OR (icd_version = 10 AND (
                           code LIKE 'S12%' OR code LIKE 'S22%'
                           OR code LIKE 'S32%' OR code LIKE 'S72%'
                       ))
                   ) AS substantial_fracture_proxy,
                   bool_or(
                       (icd_version = 9 AND (
                           code LIKE '578%' OR code LIKE '430%'
                           OR code LIKE '431%' OR code LIKE '432%'
                       ))
                       OR (icd_version = 10 AND (
                           code LIKE 'K92%' OR code LIKE 'I60%'
                           OR code LIKE 'I61%' OR code LIKE 'I62%'
                           OR code = 'J942' OR code LIKE 'S271%'
                       ))
                   ) AS hemorrhage_proxy,
                   bool_or(
                       (icd_version = 9 AND code IN ('3484','3485'))
                       OR (icd_version = 10 AND code IN ('G935','G936'))
                   ) AS intracranial_hypertension_proxy,
                   bool_or(
                       (icd_version = 9 AND code LIKE '806%')
                       OR (
                           long_title LIKE '%fracture%'
                           AND long_title LIKE '%spinal cord injury%'
                       )
                       OR long_title LIKE '%unstable disruption of pelvic ring%'
                   ) AS unstable_fracture_high_specificity,
                   bool_or(
                       (icd_version = 9 AND code = '3484')
                       OR (icd_version = 10 AND code = 'G935')
                   ) AS herniation_proxy
            FROM dx
            GROUP BY stay_id
        ),
        proc_flags AS (
            SELECT c.stay_id,
                   bool_or(p.itemid IN (229529,229530)) AS ecmo_proxy,
                   bool_or(p.itemid = 226474) AS icp_bolt_proxy
            FROM c
            LEFT JOIN read_csv_auto('{procedures}', header=true) p
              ON p.stay_id = c.stay_id
             AND p.starttime >= c.intime
             AND p.starttime < c.outtime
            GROUP BY c.stay_id
        ),
        transfusion_flags AS (
            SELECT c.stay_id,
                   bool_or(i.itemid IN (225168,226368,227070,220996)
                           AND COALESCE(i.amount,0) > 0) AS prbc_first24h,
                   bool_or(p.itemid = 229620) AS massive_transfusion_procedure
            FROM c
            LEFT JOIN read_csv_auto('{inputs}', header=true) i
              ON i.stay_id = c.stay_id
             AND i.starttime < c.intime + INTERVAL '24 hours'
             AND i.endtime > c.intime
            LEFT JOIN read_csv_auto('{procedures}', header=true) p
              ON p.stay_id = c.stay_id
             AND p.itemid = 229620
             AND p.starttime >= c.intime
             AND p.starttime < c.intime + INTERVAL '24 hours'
            GROUP BY c.stay_id
        ),
        activity_coverage AS (
            SELECT stay_id,
                   COUNT(*) AS icu_days,
                   COUNT(*) FILTER (WHERE primary_recorded) AS primary_recorded_days,
                   1.0 * COUNT(*) FILTER (WHERE primary_recorded) / COUNT(*)
                       AS primary_day_fraction
            FROM read_parquet('{days}')
            GROUP BY stay_id
        )
        SELECT c.stay_id,
               COALESCE(d.paraplegia_proxy,false) AS paraplegia_proxy,
               COALESCE(d.wheelchair_dependence_proxy,false)
                   AS wheelchair_dependence_proxy,
               COALESCE(d.substantial_fracture_proxy,false)
                   AS substantial_fracture_proxy,
               COALESCE(d.hemorrhage_proxy,false) AS hemorrhage_proxy,
               COALESCE(d.intracranial_hypertension_proxy,false)
                   AS intracranial_hypertension_proxy,
               COALESCE(d.unstable_fracture_high_specificity,false)
                   AS unstable_fracture_high_specificity,
               COALESCE(d.herniation_proxy,false) AS herniation_proxy,
               COALESCE(p.ecmo_proxy,false) AS ecmo_proxy,
               COALESCE(p.icp_bolt_proxy,false) AS icp_bolt_proxy,
               COALESCE(t.prbc_first24h,false) AS prbc_first24h,
               COALESCE(t.massive_transfusion_procedure,false)
                   AS massive_transfusion_procedure,
               a.icu_days, a.primary_recorded_days, a.primary_day_fraction,
               COALESCE(a.primary_day_fraction < 0.20,false)
                   AS activity_missing_over_80pct
        FROM c
        LEFT JOIN dx_flags d USING (stay_id)
        LEFT JOIN proc_flags p USING (stay_id)
        LEFT JOIN transfusion_flags t USING (stay_id)
        LEFT JOIN activity_coverage a USING (stay_id)
        ORDER BY c.stay_id
        """
    ).df()

    flags["longterm_immobility_proxy"] = (
        flags["paraplegia_proxy"] | flags["wheelchair_dependence_proxy"]
    )
    flags["absolute_contraindication_proxy"] = (
        flags["substantial_fracture_proxy"]
        | flags["hemorrhage_proxy"]
        | flags["intracranial_hypertension_proxy"]
        | flags["icp_bolt_proxy"]
        | flags["ecmo_proxy"]
    )
    flags["structured_exclusion_union"] = (
        flags["longterm_immobility_proxy"]
        | flags["absolute_contraindication_proxy"]
        | flags["activity_missing_over_80pct"]
    )
    flags["active_hemorrhage_high_specificity"] = (
        flags["hemorrhage_proxy"]
        & (
            flags["prbc_first24h"]
            | flags["massive_transfusion_procedure"]
        )
    )
    flags["uncontrolled_icp_high_specificity"] = (
        flags["herniation_proxy"] | flags["icp_bolt_proxy"]
    )
    flags["absolute_contraindication_high_specificity"] = (
        flags["unstable_fracture_high_specificity"]
        | flags["active_hemorrhage_high_specificity"]
        | flags["uncontrolled_icp_high_specificity"]
        | flags["ecmo_proxy"]
    )
    flags["structured_exclusion_union_high_specificity"] = (
        flags["longterm_immobility_proxy"]
        | flags["absolute_contraindication_high_specificity"]
        | flags["activity_missing_over_80pct"]
    )

    flags.to_parquet(
        DERIVED / "final_cohort_structured_exclusion_flags.parquet",
        index=False,
    )

    component_cols = [
        "paraplegia_proxy",
        "wheelchair_dependence_proxy",
        "longterm_immobility_proxy",
        "substantial_fracture_proxy",
        "hemorrhage_proxy",
        "intracranial_hypertension_proxy",
        "icp_bolt_proxy",
        "ecmo_proxy",
        "absolute_contraindication_proxy",
        "activity_missing_over_80pct",
        "unstable_fracture_high_specificity",
        "prbc_first24h",
        "massive_transfusion_procedure",
        "active_hemorrhage_high_specificity",
        "herniation_proxy",
        "uncontrolled_icp_high_specificity",
        "absolute_contraindication_high_specificity",
        "structured_exclusion_union",
        "structured_exclusion_union_high_specificity",
    ]
    summary = pd.DataFrame(
        [
            {
                "criterion": col,
                "n_flagged": int(flags[col].sum()),
                "pct_admin_cohort": float(flags[col].mean() * 100),
                "n_remaining_if_excluded": int((~flags[col]).sum()),
            }
            for col in component_cols
        ]
    )
    summary.to_csv(
        OUTPUT / "final_cohort_structured_exclusion_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_cohort_n": len(flags),
        "note": (
            "Diagnosis-code fracture, hemorrhage, and intracranial-hypertension "
            "fields are structured proxies and cannot establish instability, "
            "active bleeding, or uncontrolled pressure by themselves."
        ),
        "activity_missing_rule": (
            "fewer than 20% of all ICU days with a primary-channel 229321 record"
        ),
        "remaining_after_union": int((~flags["structured_exclusion_union"]).sum()),
        "remaining_after_high_specificity_union": int(
            (~flags["structured_exclusion_union_high_specificity"]).sum()
        ),
        "assertions_passed": True,
    }
    assert not flags["stay_id"].duplicated().any()
    assert len(flags) == 31119
    with (
        OUTPUT / "final_cohort_structured_exclusion_summary.json"
    ).open("w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
