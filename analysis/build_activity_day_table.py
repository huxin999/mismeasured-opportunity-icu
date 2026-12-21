"""Build the ICU-day mobility table from verified JH-HLM fields.

The table is intentionally independent of physiological eligibility. It
contains:

* a complete ICU-day grid for every ICU stay;
* primary (229321) and complementary backup (229319) record counts;
* daily maximum JH-HLM level for primary-only and union versions; and
* first/last recorded times within the day.

Bin boundaries are half-open: [bin_start, bin_end). Events exactly at the
outtime boundary are not included. This resolves the edge case created when
outtime is an exact multiple of 24 hours after intime.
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
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--mimic-root", type=Path, default=DEFAULT_MIMIC)
    args = parser.parse_args()

    DERIVED.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)

    activity_cache = DERIVED / "mimic_activity_events.parquet"
    if not activity_cache.exists():
        raise SystemExit(
            "Missing activity cache. Run analysis/audit_mobility_fields.py first."
        )
    icustays = (args.mimic_root / "icu" / "icustays.csv.gz").as_posix()
    day_table = DERIVED / "mimic_activity_icu_days.parquet"

    con = duckdb.connect()
    con.execute(
        f"""
        COPY (
            WITH grid AS (
                SELECT s.stay_id,
                       s.subject_id,
                       s.hadm_id,
                       s.intime,
                       s.outtime,
                       g.icu_day,
                       s.intime + (g.icu_day - 1) * INTERVAL '24 hours' AS bin_start,
                       s.intime + g.icu_day * INTERVAL '24 hours' AS bin_end
                FROM read_csv_auto('{icustays}', header=true) s
                CROSS JOIN LATERAL generate_series(
                    1,
                    GREATEST(
                        1,
                        CEIL(
                            EXTRACT(EPOCH FROM (s.outtime - s.intime)) / 86400
                        )::INT
                    )
                ) AS g(icu_day)
            ),
            agg AS (
                SELECT g.stay_id,
                       g.icu_day,
                       COUNT(*) FILTER (WHERE a.itemid = 229321) AS n_primary_records,
                       COUNT(*) FILTER (WHERE a.itemid = 229319) AS n_backup_records,
                       MIN(a.charttime) FILTER (WHERE a.itemid = 229321) AS primary_first_chart,
                       MAX(a.charttime) FILTER (WHERE a.itemid = 229321) AS primary_last_chart,
                       MIN(a.charttime) FILTER (WHERE a.itemid = 229319) AS backup_first_chart,
                       MAX(a.charttime) FILTER (WHERE a.itemid = 229319) AS backup_last_chart,
                       MAX(a.valuenum) FILTER (
                           WHERE a.itemid = 229321 AND a.valuenum BETWEEN 1 AND 8
                       ) AS max_level_primary,
                       MAX(a.valuenum) FILTER (
                           WHERE a.itemid IN (229321, 229319)
                             AND a.valuenum BETWEEN 1 AND 8
                       ) AS max_level_union
                FROM grid g
                LEFT JOIN read_parquet('{activity_cache.as_posix()}') a
                  ON a.stay_id = g.stay_id
                 AND a.itemid IN (229321, 229319)
                 AND a.charttime >= g.bin_start
                 AND a.charttime < g.bin_end
                GROUP BY g.stay_id, g.icu_day
            )
            SELECT g.stay_id,
                   g.subject_id,
                   g.hadm_id,
                   g.intime,
                   g.outtime,
                   g.icu_day,
                   g.bin_start,
                   g.bin_end,
                   COALESCE(a.n_primary_records, 0) AS n_primary_records,
                   COALESCE(a.n_backup_records, 0) AS n_backup_records,
                   a.primary_first_chart,
                   a.primary_last_chart,
                   a.backup_first_chart,
                   a.backup_last_chart,
                   a.max_level_primary,
                   a.max_level_union,
                   a.max_level_primary IS NOT NULL AS primary_recorded,
                   a.max_level_union IS NOT NULL AS union_recorded,
                   CASE
                       WHEN a.max_level_primary IS NULL THEN NULL
                       WHEN a.max_level_primary <= 2 THEN TRUE
                       ELSE FALSE
                   END AS primary_recorded_not_out_of_bed,
                   CASE
                       WHEN a.max_level_union IS NULL THEN NULL
                       WHEN a.max_level_union <= 2 THEN TRUE
                       ELSE FALSE
                   END AS union_recorded_not_out_of_bed
            FROM grid g
            LEFT JOIN agg a USING (stay_id, icu_day)
            ORDER BY g.stay_id, g.icu_day
        ) TO '{day_table.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )

    day_summary = con.execute(
        f"""
        SELECT COUNT(*) AS n_icu_days,
               COUNT(DISTINCT stay_id) AS n_stays,
               COUNT(*) FILTER (WHERE primary_recorded) AS primary_recorded_days,
               COUNT(*) FILTER (WHERE union_recorded) AS union_recorded_days,
               COUNT(*) FILTER (
                   WHERE union_recorded AND NOT primary_recorded
               ) AS union_only_days,
               COUNT(*) FILTER (WHERE primary_recorded_not_out_of_bed) AS primary_low_days,
               COUNT(*) FILTER (WHERE union_recorded_not_out_of_bed) AS union_low_days
        FROM read_parquet('{day_table.as_posix()}')
        """
    ).df()
    day_summary.to_csv(
        OUTPUT / "activity_icu_day_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    max_level_distribution = con.execute(
        f"""
        SELECT max_level_primary, max_level_union, COUNT(*) AS n_icu_days
        FROM read_parquet('{day_table.as_posix()}')
        GROUP BY 1, 2
        ORDER BY 1 NULLS FIRST, 2 NULLS FIRST
        """
    ).df()
    max_level_distribution.to_csv(
        OUTPUT / "activity_icu_day_max_level_distribution.csv",
        index=False,
        encoding="utf-8-sig",
    )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "day_table": str(day_table),
        "day_table_bytes": day_table.stat().st_size,
        "bin_boundary": "[bin_start, bin_end)",
        "note": (
            "Recorded low-activity days are not yet missed-opportunity days; "
            "physiological eligibility has not been joined."
        ),
    }
    with (OUTPUT / "activity_icu_day_build_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

