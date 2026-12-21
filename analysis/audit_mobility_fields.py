"""Audit the MIMIC-IV fields required for the VOC mobility exposure.

This script implements the first field-identification and record-density audit
specified in V15.0 Appendix D. It reads MIMIC-IV v3.1 from D:\\DATA2, writes a
filtered activity-event Parquet cache under data/derived, and writes only
aggregate diagnostics under outputs/audit.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"

ACTIVITY_ITEMIDS = (229321, 229319, 224084, 224056, 224057)
DICTIONARY_ITEMIDS = (
    229321,
    229319,
    224084,
    224056,
    224057,
    228096,
    228299,
    223835,
    220339,
    221906,
)


def write_csv(df: pd.DataFrame, filename: str) -> None:
    df.to_csv(OUTPUT / filename, index=False, encoding="utf-8-sig")


def build_activity_cache(con: duckdb.DuckDBPyConnection, mimic: Path, force: bool) -> Path:
    cache = DERIVED / "mimic_activity_events.parquet"
    if cache.exists() and not force:
        return cache

    DERIVED.mkdir(parents=True, exist_ok=True)
    chartevents = (mimic / "icu" / "chartevents.csv.gz").as_posix()
    itemids = ",".join(str(x) for x in ACTIVITY_ITEMIDS)
    con.execute(
        f"""
        COPY (
            SELECT subject_id, hadm_id, stay_id, charttime, storetime,
                   itemid, value, TRY_CAST(valuenum AS DOUBLE) AS valuenum,
                   valueuom, warning
            FROM read_csv_auto('{chartevents}', header=true)
            WHERE itemid IN ({itemids})
        )
        TO '{cache.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    return cache


def audit(con: duckdb.DuckDBPyConnection, mimic: Path, activity_cache: Path) -> dict:
    d_items = (mimic / "icu" / "d_items.csv.gz").as_posix()
    icustays = (mimic / "icu" / "icustays.csv.gz").as_posix()
    admissions = (mimic / "hosp" / "admissions.csv.gz").as_posix()
    patients = (mimic / "hosp" / "patients.csv.gz").as_posix()

    con.execute(f"CREATE OR REPLACE VIEW activity AS SELECT * FROM read_parquet('{activity_cache.as_posix()}')")
    con.execute(f"CREATE OR REPLACE VIEW stays AS SELECT * FROM read_csv_auto('{icustays}', header=true)")

    itemids = ",".join(str(x) for x in DICTIONARY_ITEMIDS)
    dictionary = con.execute(
        f"""
        SELECT itemid, label, abbreviation, linksto, category, unitname, param_type
        FROM read_csv_auto('{d_items}', header=true)
        WHERE itemid IN ({itemids})
        ORDER BY itemid
        """
    ).df()
    write_csv(dictionary, "target_item_dictionary.csv")

    value_profile = con.execute(
        """
        SELECT itemid, value, valuenum, COUNT(*) AS n
        FROM activity
        GROUP BY itemid, value, valuenum
        ORDER BY itemid, n DESC, value
        """
    ).df()
    write_csv(value_profile, "activity_value_profile.csv")

    time_coverage = con.execute(
        """
        SELECT a.itemid,
               COUNT(*) AS n_events,
               COUNT(DISTINCT a.stay_id) AS n_stays,
               COUNT(DISTINCT a.subject_id) AS n_subjects,
               COUNT(*) FILTER (WHERE s.stay_id IS NULL) AS n_unmatched_stay,
               COUNT(*) FILTER (
                   WHERE a.charttime < s.intime OR a.charttime > s.outtime
               ) AS n_outside_icu,
               COUNT(*) FILTER (
                   WHERE a.charttime BETWEEN s.intime AND s.outtime
               ) AS n_inside_icu,
               MIN(a.charttime) AS min_charttime,
               MAX(a.charttime) AS max_charttime
        FROM activity a
        LEFT JOIN stays s USING (stay_id)
        WHERE a.itemid IN (229321, 229319)
        GROUP BY a.itemid
        ORDER BY a.itemid
        """
    ).df()
    write_csv(time_coverage, "jhhlm_time_coverage.csv")

    duplicates = con.execute(
        """
        SELECT COUNT(*) AS n_rows,
               COUNT(*) - COUNT(
                   DISTINCT (stay_id, charttime, itemid, valuenum, value)
               ) AS excess_exact_duplicate_rows
        FROM activity
        WHERE itemid IN (229321, 229319)
        """
    ).df()
    write_csv(duplicates, "jhhlm_exact_duplicates.csv")

    stay_overlap = con.execute(
        """
        WITH per_stay AS (
            SELECT stay_id,
                   bool_or(itemid = 229319) AS has_229319,
                   bool_or(itemid = 229321) AS has_229321
            FROM activity
            WHERE itemid IN (229321, 229319)
            GROUP BY stay_id
        )
        SELECT COUNT(*) AS n_stays_union,
               COUNT(*) FILTER (WHERE has_229319 AND has_229321) AS both_items,
               COUNT(*) FILTER (WHERE has_229319 AND NOT has_229321) AS only_229319,
               COUNT(*) FILTER (WHERE has_229321 AND NOT has_229319) AS only_229321
        FROM per_stay
        """
    ).df()
    write_csv(stay_overlap, "jhhlm_stay_overlap.csv")

    record_daily = con.execute(
        """
        WITH activity_days AS (
            SELECT a.stay_id,
                   FLOOR(
                       EXTRACT(EPOCH FROM (a.charttime - s.intime)) / 86400
                   )::INT + 1 AS icu_day,
                   COUNT(*) AS n_records
            FROM activity a
            JOIN stays s USING (stay_id)
            WHERE a.itemid = 229321
              AND a.charttime BETWEEN s.intime AND s.outtime
            GROUP BY 1, 2
        )
        SELECT n_records, COUNT(*) AS n_record_days
        FROM activity_days
        GROUP BY n_records
        ORDER BY n_records
        """
    ).df()
    write_csv(record_daily, "jhhlm_records_per_record_day.csv")

    core_counts = {}
    for name, path in (
        ("icustays", icustays),
        ("admissions", admissions),
        ("patients", patients),
    ):
        core_counts[name] = int(
            con.execute(f"SELECT COUNT(*) FROM read_csv_auto('{path}', header=true)").fetchone()[0]
        )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mimic_root": str(mimic),
        "activity_cache_bytes": activity_cache.stat().st_size,
        "core_table_counts": core_counts,
        "activity_itemids": list(ACTIVITY_ITEMIDS),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mimic-root", type=Path, default=DEFAULT_MIMIC)
    parser.add_argument("--force-cache", action="store_true")
    args = parser.parse_args()

    if not args.mimic_root.exists():
        raise SystemExit(f"MIMIC root not found: {args.mimic_root}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    cache = build_activity_cache(con, args.mimic_root, args.force_cache)
    summary = audit(con, args.mimic_root, cache)
    with (OUTPUT / "mobility_field_audit_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

