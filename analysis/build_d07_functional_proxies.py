"""Build the D07 structured baseline-function proxies."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"
CHARLSON_SQL = Path(
    r"D:\DATA2\EICU 2.0数据\mimic-code-main\mimic-code-main\mimic-iv\concepts\comorbidity\charlson.sql"
)


def sql_path(path: Path) -> str:
    return path.as_posix().replace("'", "''")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")
    cohort = (DERIVED / "mimic_admin_feasibility_cohort.parquet").as_posix()
    admissions = (MIMIC / "hosp" / "admissions.csv.gz").as_posix()
    chartevents = (MIMIC / "icu" / "chartevents.csv.gz").as_posix()

    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE c AS
        SELECT * FROM read_parquet('{cohort}')
        """
    )

    location = con.execute(
        f"""
        SELECT c.stay_id, c.hadm_id,
               COALESCE(a.admission_location,'INFORMATION NOT AVAILABLE')
                   AS admission_location,
               COALESCE(a.admission_type,'UNKNOWN') AS admission_type,
               CASE
                   WHEN a.admission_location = 'TRANSFER FROM SKILLED NURSING FACILITY'
                       THEN true ELSE false
               END AS prior_snf_transfer
        FROM c JOIN read_csv_auto('{admissions}', header=true) a USING (hadm_id)
        """
    ).df()

    prior_hospitalizations = con.execute(
        f"""
        SELECT c.stay_id,
               COUNT(DISTINCT prev.hadm_id) AS prior_hospitalizations_6mo
        FROM c
        LEFT JOIN read_csv_auto('{admissions}', header=true) prev
          ON prev.subject_id = c.subject_id
         AND prev.hadm_id != c.hadm_id
         AND prev.admittime >= c.intime - INTERVAL '180 days'
         AND prev.admittime < c.intime
        GROUP BY c.stay_id
        """
    ).df()

    braden_activity = con.execute(
        f"""
        SELECT c.stay_id,
               MIN(ce.valuenum) AS braden_activity_first_day_min,
               AVG(ce.valuenum) AS braden_activity_first_day_mean
        FROM c
        LEFT JOIN read_csv_auto('{chartevents}', header=true) ce
          ON ce.stay_id = c.stay_id
         AND ce.itemid = 224057
         AND ce.charttime >= c.intime - INTERVAL '6 hours'
         AND ce.charttime < c.intime + INTERVAL '24 hours'
         AND ce.valuenum IS NOT NULL
        GROUP BY c.stay_id
        """
    ).df()

    # Adapt the public mimic-code Charlson query to local compressed CSV files
    # and the present cohort's first-ICU age.
    charlson_sql = CHARLSON_SQL.read_text(encoding="utf-8").replace("`", "")
    diagnoses = sql_path(MIMIC / "hosp" / "diagnoses_icd.csv.gz")
    admissions_sql = sql_path(Path(admissions))
    charlson_sql = charlson_sql.replace(
        "FROM physionet-data.mimiciv_hosp.diagnoses_icd diag",
        f"""FROM (
            SELECT dx.*
            FROM read_csv_auto('{diagnoses}', header=true) dx
            JOIN (SELECT DISTINCT hadm_id FROM c) cc USING (hadm_id)
        ) diag""",
    )
    charlson_sql = charlson_sql.replace(
        "FROM physionet-data.mimiciv_hosp.admissions ad",
        f"""FROM (
            SELECT subject_id, hadm_id
            FROM read_csv_auto('{admissions_sql}', header=true)
            WHERE hadm_id IN (SELECT hadm_id FROM c)
        ) ad""",
    )
    charlson_sql = charlson_sql.replace(
        "FROM physionet-data.mimiciv_derived.age",
        "FROM (SELECT hadm_id, age_at_icu AS age FROM c)",
    )
    charlson = con.execute(charlson_sql).df()
    charlson = charlson.rename(
        columns={"charlson_comorbidity_index": "charlson_index"}
    )

    result = location.merge(
        prior_hospitalizations, on="stay_id", how="left", validate="one_to_one"
    )
    result = result.merge(
        braden_activity, on="stay_id", how="left", validate="one_to_one"
    )
    result = result.merge(
        charlson[["hadm_id", "charlson_index"]],
        on="hadm_id",
        how="left",
        validate="one_to_one",
    )
    result.to_parquet(DERIVED / "d07_functional_proxies.parquet", index=False)

    location_summary = (
        result.groupby("admission_location")
        .size()
        .reset_index(name="n")
        .sort_values("n", ascending=False)
    )
    location_summary["pct"] = location_summary["n"] / len(result) * 100
    location_summary.to_csv(
        OUTPUT / "d07_admission_location_distribution.csv",
        index=False,
        encoding="utf-8-sig",
    )
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_n": len(result),
        "admission_location_missing_n": int(
            result["admission_location"].eq("INFORMATION NOT AVAILABLE").sum()
        ),
        "admission_location_missing_pct": float(
            result["admission_location"].eq("INFORMATION NOT AVAILABLE").mean() * 100
        ),
        "prior_snf_transfer_n": int(result["prior_snf_transfer"].sum()),
        "prior_hospitalizations_6mo_available_pct": float(
            result["prior_hospitalizations_6mo"].notna().mean() * 100
        ),
        "prior_hospitalizations_6mo_mean": float(
            result["prior_hospitalizations_6mo"].mean()
        ),
        "braden_activity_available_pct": float(
            result["braden_activity_first_day_min"].notna().mean() * 100
        ),
        "charlson_available_pct": float(result["charlson_index"].notna().mean() * 100),
        "assertions_passed": True,
    }
    assert not result["stay_id"].duplicated().any()
    assert len(result) == 31119
    with (OUTPUT / "d07_functional_proxy_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(location_summary.to_string(index=False))


if __name__ == "__main__":
    main()
