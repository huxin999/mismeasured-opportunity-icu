"""Audit JH-HLM recording channels, calendar-year mix, units, and S8 G1."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")

    activity_path = (DERIVED / "mimic_activity_events.parquet").as_posix()
    icu_path = (DEFAULT_MIMIC / "icu" / "icustays.csv.gz").as_posix()
    patients_path = (DEFAULT_MIMIC / "hosp" / "patients.csv.gz").as_posix()
    cohort_path = (DERIVED / "mimic_admin_feasibility_cohort.parquet").as_posix()

    # All-database real-era distribution. MIMIC charttime years are shifted
    # within patient; anchor_year_group is the appropriate real-date grouping.
    by_year_all = con.execute(
        f"""
        SELECT p.anchor_year_group,
               COUNT(*) AS n_records,
               COUNT(DISTINCT a.stay_id) AS n_stays,
               COUNT(DISTINCT CAST(a.charttime AS DATE)) AS n_shifted_record_dates
        FROM read_parquet('{activity_path}') a
        JOIN read_csv_auto('{patients_path}', header=true) p USING (subject_id)
        WHERE a.itemid IN (229321, 229319)
        GROUP BY 1
        ORDER BY 1
        """
    ).df()

    # In-ICU distribution with channel exclusivity and care-unit context.
    by_year_icu = con.execute(
        f"""
        WITH stay_channel AS (
            SELECT stay_id,
                   bool_or(itemid = 229321) AS has_229321,
                   bool_or(itemid = 229319) AS has_229319
            FROM read_parquet('{activity_path}')
            WHERE itemid IN (229321,229319)
            GROUP BY stay_id
        ),
        inside AS (
            SELECT a.stay_id, a.itemid, a.charttime,
                   s.first_careunit, s.last_careunit,
                   p.anchor_year_group,
                   CASE
                       WHEN c.has_229321 AND c.has_229319 THEN 'both'
                       WHEN c.has_229321 THEN 'only_229321'
                       WHEN c.has_229319 THEN 'only_229319'
                       ELSE 'none'
                   END AS channel
            FROM read_parquet('{activity_path}') a
            JOIN read_csv_auto('{icu_path}', header=true) s USING (stay_id)
            JOIN read_csv_auto('{patients_path}', header=true) p
              ON a.subject_id = p.subject_id
            LEFT JOIN stay_channel c USING (stay_id)
            WHERE a.itemid IN (229321,229319)
              AND a.charttime >= s.intime
              AND a.charttime < s.outtime
        )
        SELECT anchor_year_group,
               itemid, COUNT(*) AS n_records,
               COUNT(DISTINCT stay_id) AS n_stays,
               COUNT(DISTINCT CAST(charttime AS DATE)) AS n_shifted_record_dates
        FROM inside
        GROUP BY 1,2
        ORDER BY 1,2
        """
    ).df()

    by_unit = con.execute(
        f"""
        WITH stay_channel AS (
            SELECT stay_id,
                   bool_or(itemid = 229321) AS has_229321,
                   bool_or(itemid = 229319) AS has_229319
            FROM read_parquet('{activity_path}')
            WHERE itemid IN (229321,229319)
            GROUP BY stay_id
        ),
        stay_year AS (
            SELECT a.stay_id,
                   MIN(EXTRACT(YEAR FROM a.charttime)::INTEGER) AS first_year,
                   MAX(EXTRACT(YEAR FROM a.charttime)::INTEGER) AS last_year
            FROM read_parquet('{activity_path}') a
            WHERE a.itemid IN (229321,229319)
            GROUP BY a.stay_id
        )
        SELECT s.first_careunit, s.last_careunit,
               CASE
                   WHEN c.has_229321 AND c.has_229319 THEN 'both'
                   WHEN c.has_229321 THEN 'only_229321'
                   WHEN c.has_229319 THEN 'only_229319'
                   ELSE 'none'
               END AS channel,
               COUNT(DISTINCT c.stay_id) AS n_stays,
               MIN(y.first_year) AS first_shifted_year,
               MAX(y.last_year) AS last_shifted_year
        FROM stay_channel c
        JOIN read_csv_auto('{icu_path}', header=true) s USING (stay_id)
        LEFT JOIN stay_year y USING (stay_id)
        GROUP BY 1,2,3
        ORDER BY 3, n_stays DESC
        """
    ).df()

    by_year_icu.to_csv(
        OUTPUT / "jhhlm_channel_by_year.csv",
        index=False,
        encoding="utf-8-sig",
    )
    by_year_all.to_csv(
        OUTPUT / "jhhlm_channel_by_year_all_records.csv",
        index=False,
        encoding="utf-8-sig",
    )
    by_unit.to_csv(
        OUTPUT / "jhhlm_channel_by_unit.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # S8: among stays with only 229319 documentation anywhere in the ICU
    # activity cache, calculate G1 over TEAM-primary eligible ICU days using
    # 229319 as the recording indicator.
    days = con.execute(
        f"""
        WITH stay_channel AS (
            SELECT stay_id,
                   bool_or(itemid = 229321) AS has_229321,
                   bool_or(itemid = 229319) AS has_229319
            FROM read_parquet('{activity_path}')
            WHERE itemid IN (229321,229319)
            GROUP BY stay_id
        )
        SELECT d.stay_id, d.icu_day, d.n_backup_records,
               d.n_primary_records
        FROM read_parquet(
            '{(DERIVED / 'mimic_activity_icu_days.parquet').as_posix()}'
        ) d
        JOIN read_parquet(
            '{(DERIVED / 'mimic_team_8h_window_day_flags.parquet').as_posix()}'
        ) t USING (stay_id, icu_day)
        JOIN stay_channel c USING (stay_id)
        WHERE t.B_4h_primary
          AND c.has_229319 AND NOT c.has_229321
        """
    ).df()
    eligible_days = len(days)
    recorded_days = int((days["n_backup_records"] > 0).sum()) if eligible_days else 0
    s8 = pd.DataFrame(
        [
            {
                "rule": "S8_only_229319_channel",
                "eligible_days": eligible_days,
                "recorded_by_229319_days": recorded_days,
                "unrecorded_days": eligible_days - recorded_days,
                "g1_pct": recorded_days / eligible_days * 100 if eligible_days else np.nan,
                "episodes_with_eligible_day": int(days["stay_id"].nunique())
                if eligible_days
                else 0,
            }
        ]
    )
    s8.to_csv(
        OUTPUT / "s8_only_229319_g1.csv",
        index=False,
        encoding="utf-8-sig",
    )

    observed_pairs = set(
        zip(by_year_icu["anchor_year_group"], by_year_icu["itemid"])
    )
    expected_groups = {
        "2008 - 2010",
        "2011 - 2013",
        "2014 - 2016",
        "2017 - 2019",
        "2020 - 2022",
    }
    assert all(("2008 - 2010", item) in observed_pairs for item in (229321, 229319))
    assert all((g, 229321) in observed_pairs for g in expected_groups)
    assert all((g, 229319) not in observed_pairs for g in {"2017 - 2019", "2020 - 2022"})
    assert 0 <= recorded_days <= eligible_days

    year_groups = sorted(set(by_year_all["anchor_year_group"].unique()))
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "real_date_axis": "patients.anchor_year_group",
        "anchor_year_groups_observed": year_groups,
        "s8_eligible_days": eligible_days,
        "s8_recorded_days": recorded_days,
        "s8_g1_pct": (
            float(recorded_days / eligible_days * 100) if eligible_days else None
        ),
        "outputs": [
            "jhhlm_channel_by_year.csv",
            "jhhlm_channel_by_year_all_records.csv",
            "jhhlm_channel_by_unit.csv",
            "s8_only_229319_g1.csv",
        ],
    }
    with (OUTPUT / "jhhlm_channel_audit_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("\nBy ICU year")
    print(by_year_icu.to_string(index=False))
    print("\nS8")
    print(s8.to_string(index=False))


if __name__ == "__main__":
    main()
