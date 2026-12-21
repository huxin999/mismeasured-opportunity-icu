"""Audit source-data availability for the four mobilization eligibility packages.

This script does not select a primary eligibility definition. It creates
filtered Parquet caches for the MIMIC-IV fields needed by:

* the source-faithful Patel/Chicago, TEAM, Green, and Yellow packages; and
* the V15 hybrid package that also proposes RASS and other additions.

Only aggregate field diagnostics are written to outputs/audit.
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

CHARTEVENT_ITEMIDS = (
    # Vitals
    220045,  # Heart rate
    220179, 225309,  # SBP, non-invasive / arterial
    220180, 225310,  # DBP
    220181, 225312, 220052,  # MAP
    220210, 224690,  # respiratory rate
    220277,  # SpO2
    # Ventilation and oxygen support
    224687, 224684, 224685, 224686, 224688, 224689, 224690,
    224691, 224696, 220339, 224700, 223835, 223849, 229314,
    223848, 226732,
    # Actual Richmond Agitation-Sedation Scale
    228096,
)
LACTATE_ITEMIDS = (50813, 52442, 53154)
VASOACTIVE_AND_PARALYTIC_ITEMIDS = (
    221555,  # Cisatracurium
    221662,  # Dopamine
    221289, 229617,  # Epinephrine
    221906,  # Norepinephrine
    221749, 229632, 229631, 229630,  # Phenylephrine formulations
    229233,  # Rocuronium
    222315,  # Vasopressin
    222062,  # Vecuronium
)


def build_chartevents_cache(con: duckdb.DuckDBPyConnection, mimic: Path, force: bool) -> Path:
    cache = DERIVED / "mimic_qualification_chartevents.parquet"
    if cache.exists() and not force:
        return cache
    DERIVED.mkdir(parents=True, exist_ok=True)
    raw = (mimic / "icu" / "chartevents.csv.gz").as_posix()
    ids = ",".join(map(str, CHARTEVENT_ITEMIDS))
    con.execute(
        f"""
        COPY (
            SELECT subject_id, hadm_id, stay_id, charttime, storetime,
                   itemid, value, TRY_CAST(valuenum AS DOUBLE) AS valuenum,
                   valueuom, warning
            FROM read_csv_auto('{raw}', header=true)
            WHERE itemid IN ({ids})
        ) TO '{cache.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    return cache


def build_lactate_cache(con: duckdb.DuckDBPyConnection, mimic: Path, force: bool) -> Path:
    cache = DERIVED / "mimic_lactate_events.parquet"
    if cache.exists() and not force:
        return cache
    DERIVED.mkdir(parents=True, exist_ok=True)
    raw = (mimic / "hosp" / "labevents.csv.gz").as_posix()
    ids = ",".join(map(str, LACTATE_ITEMIDS))
    con.execute(
        f"""
        COPY (
            SELECT subject_id, hadm_id, labevent_id, itemid, charttime,
                   value, TRY_CAST(valuenum AS DOUBLE) AS valuenum,
                   valueuom, flag
            FROM read_csv_auto('{raw}', header=true)
            WHERE itemid IN ({ids})
        ) TO '{cache.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    return cache


def build_inputevents_cache(con: duckdb.DuckDBPyConnection, mimic: Path, force: bool) -> Path:
    cache = DERIVED / "mimic_vasoactive_and_paralytics.parquet"
    if cache.exists() and not force:
        return cache
    DERIVED.mkdir(parents=True, exist_ok=True)
    raw = (mimic / "icu" / "inputevents.csv.gz").as_posix()
    ids = ",".join(map(str, VASOACTIVE_AND_PARALYTIC_ITEMIDS))
    con.execute(
        f"""
        COPY (
            SELECT subject_id, hadm_id, stay_id, starttime, endtime,
                   storetime, itemid, amount, amountuom, rate, rateuom,
                   patientweight, statusdescription, originalamount,
                   originalrate
            FROM read_csv_auto('{raw}', header=true)
            WHERE itemid IN ({ids})
        ) TO '{cache.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    return cache


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--mimic-root", type=Path, default=DEFAULT_MIMIC)
    parser.add_argument("--force-cache", action="store_true")
    args = parser.parse_args()

    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    chart_cache = build_chartevents_cache(con, args.mimic_root, args.force_cache)
    lactate_cache = build_lactate_cache(con, args.mimic_root, args.force_cache)
    input_cache = build_inputevents_cache(con, args.mimic_root, args.force_cache)

    d_items = (args.mimic_root / "icu" / "d_items.csv.gz").as_posix()
    d_labitems = (args.mimic_root / "hosp" / "d_labitems.csv.gz").as_posix()
    icustays = (args.mimic_root / "icu" / "icustays.csv.gz").as_posix()

    con.execute(f"CREATE OR REPLACE VIEW q AS SELECT * FROM read_parquet('{chart_cache.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW s AS SELECT * FROM read_csv_auto('{icustays}', header=true)")
    con.execute(f"CREATE OR REPLACE VIEW di AS SELECT * FROM read_csv_auto('{d_items}', header=true)")
    con.execute(f"CREATE OR REPLACE VIEW dl AS SELECT * FROM read_csv_auto('{d_labitems}', header=true)")

    chart_summary = con.execute(
        """
        SELECT q.itemid, di.label, di.linksto, di.category, di.param_type,
               COUNT(*) AS n_rows,
               COUNT(DISTINCT q.stay_id) AS n_stays,
               COUNT(q.valuenum) AS n_numeric,
               COUNT(DISTINCT q.value) AS n_distinct_text,
               MIN(q.valuenum) AS min_numeric,
               MAX(q.valuenum) AS max_numeric,
               COUNT(*) FILTER (
                   WHERE q.charttime < s.intime OR q.charttime > s.outtime
               ) AS n_outside_icu,
               list(DISTINCT q.valueuom) AS units
        FROM q
        LEFT JOIN s USING (stay_id)
        LEFT JOIN di USING (itemid)
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY q.itemid
        """
    ).df()
    chart_summary.to_csv(
        OUTPUT / "qualification_chartevents_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    fio2_profile = con.execute(
        """
        SELECT CASE
                   WHEN valuenum IS NULL THEN 'missing_numeric'
                   WHEN valuenum < 0.20 THEN '<0.20_fraction'
                   WHEN valuenum <= 1.00 THEN '0.20-1.00_fraction'
                   WHEN valuenum < 20 THEN '>1-<20_invalid_or_flow'
                   WHEN valuenum <= 100 THEN '20-100_percent'
                   ELSE '>100_invalid'
               END AS value_band,
               valueuom,
               COUNT(*) AS n
        FROM q
        WHERE itemid = 223835
        GROUP BY 1, 2
        ORDER BY n DESC
        """
    ).df()
    fio2_profile.to_csv(
        OUTPUT / "qualification_fio2_value_bands.csv",
        index=False,
        encoding="utf-8-sig",
    )

    rass_profile = con.execute(
        """
        SELECT value, valuenum, COUNT(*) AS n
        FROM q
        WHERE itemid = 228096
        GROUP BY 1, 2
        ORDER BY valuenum
        """
    ).df()
    rass_profile.to_csv(
        OUTPUT / "qualification_actual_rass_profile.csv",
        index=False,
        encoding="utf-8-sig",
    )

    oxygen_devices = con.execute(
        """
        SELECT value, COUNT(*) AS n, COUNT(DISTINCT stay_id) AS n_stays
        FROM q
        WHERE itemid = 226732
        GROUP BY value
        ORDER BY n DESC
        """
    ).df()
    oxygen_devices.to_csv(
        OUTPUT / "qualification_oxygen_delivery_devices.csv",
        index=False,
        encoding="utf-8-sig",
    )

    lactate_summary = con.execute(
        f"""
        SELECT l.itemid, dl.label, dl.fluid, dl.category,
               COUNT(*) AS n_rows,
               COUNT(DISTINCT l.subject_id) AS n_subjects,
               COUNT(l.valuenum) AS n_numeric,
               MIN(l.valuenum) AS min_numeric,
               MAX(l.valuenum) AS max_numeric,
               list(DISTINCT l.valueuom) AS units
        FROM read_parquet('{lactate_cache.as_posix()}') l
        LEFT JOIN dl USING (itemid)
        GROUP BY 1, 2, 3, 4
        ORDER BY l.itemid
        """
    ).df()
    lactate_summary.to_csv(
        OUTPUT / "qualification_lactate_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    vaso_summary = con.execute(
        f"""
        SELECT i.itemid, di.label,
               COUNT(*) AS n_rows,
               COUNT(DISTINCT i.stay_id) AS n_stays,
               COUNT(i.rate) AS n_rate,
               COUNT(i.patientweight) AS n_weight,
               COUNT(*) FILTER (WHERE i.rate < 0) AS n_negative_rate,
               COUNT(*) FILTER (WHERE i.rate = 0) AS n_zero_rate,
               MIN(i.rate) AS min_rate,
               MAX(i.rate) AS max_rate,
               list(DISTINCT i.rateuom) AS rate_units,
               list(DISTINCT i.amountuom) AS amount_units
        FROM read_parquet('{input_cache.as_posix()}') i
        LEFT JOIN di USING (itemid)
        GROUP BY 1, 2
        ORDER BY n_rows DESC
        """
    ).df()
    vaso_summary.to_csv(
        OUTPUT / "qualification_vasoactive_paralytics_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Field-availability audit only. No eligibility flags or primary "
            "criteria have been selected."
        ),
        "chartevents_itemids": list(CHARTEVENT_ITEMIDS),
        "lactate_itemids": list(LACTATE_ITEMIDS),
        "vasoactive_and_paralytic_itemids": list(VASOACTIVE_AND_PARALYTIC_ITEMIDS),
        "cache_bytes": {
            "chartevents": chart_cache.stat().st_size,
            "lactate": lactate_cache.stat().st_size,
            "vasoactive_and_paralytics": input_cache.stat().st_size,
        },
        "outputs": [
            "qualification_chartevents_summary.csv",
            "qualification_fio2_value_bands.csv",
            "qualification_actual_rass_profile.csv",
            "qualification_oxygen_delivery_devices.csv",
            "qualification_lactate_summary.csv",
            "qualification_vasoactive_paralytics_summary.csv",
        ],
    }
    with (OUTPUT / "qualification_field_audit_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

