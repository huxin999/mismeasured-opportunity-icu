"""Build an audit-only, source-faithful hourly eligibility engine.

This module adapts the public CLIF eligibility implementation archived at
commit label 8b0ef52 to the local MIMIC-IV v3.1 data. It deliberately does not
create the V15 hybrid definition, select a primary exposure, or estimate any
outcome association.

The implementation follows the public code's hourly architecture:

* adults in the administrative feasibility cohort;
* an invasive-ventilation episode lasting at least four hours;
* evaluation during the first 72 hourly bins after ventilation starts;
* the first four bins are ineligible (time_from_vent < 4);
* physiology is evaluated only from 08:00 through 16:59;
* continuous variables are forward-filled without a time cap, except lactate,
  which is forward-filled for at most 24 hours;
* component-specific missing-value rules are retained.

MIMIC-IV does not contain every CLIF source field one-for-one. The explicit
local field mappings and any adaptations are recorded in the JSON output.
"""

from __future__ import annotations

import argparse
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

CRITERIA = [
    "patel_flag",
    "team_flag",
    "all_green_no_red",
    "any_yellow_or_green_no_red",
]

VITAL_ITEMIDS = {
    220045: "heart_rate",
    220052: "map",
    220181: "map",
    225312: "map",
    220179: "sbp",
    225309: "sbp",
    220210: "respiratory_rate",
    220277: "spo2",
    223835: "fio2",
    220339: "peep",
}

MED_ITEMIDS = {
    221906: "norepinephrine",
    221289: "epinephrine",
    221749: "phenylephrine",
    229630: "phenylephrine",
    229632: "phenylephrine",
    222315: "vasopressin",
    221662: "dopamine",
    229709: "angiotensin",
    229764: "angiotensin",
}

PARALYTIC_ITEMIDS = (221555, 229233, 222062)
RED_MED_ITEMIDS = (222042, 222051, 229234, 229624)
TRACH_ITEMIDS = (225448, 226237)
IMV_ITEMID = 225792


def write_csv(df: pd.DataFrame, filename: str) -> None:
    df.to_csv(OUTPUT / filename, index=False, encoding="utf-8-sig")


def sql_path(path: Path) -> str:
    return path.as_posix().replace("'", "''")


def build_episodes(con: duckdb.DuckDBPyConnection, mimic: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return first qualifying IMV episodes and an episode-level funnel."""
    cohort = DERIVED / "mimic_admin_feasibility_cohort.parquet"
    if not cohort.exists():
        raise SystemExit(
            "Missing administrative feasibility cohort. "
            "Run analysis/audit_outcome_observability.py first."
        )

    procedure_path = sql_path(mimic / "icu" / "procedureevents.csv.gz")
    cohort_path = sql_path(cohort)

    episodes = con.execute(
        f"""
        WITH p AS (
            SELECT stay_id, starttime, endtime
            FROM read_csv_auto('{procedure_path}', header=true)
            WHERE itemid = {IMV_ITEMID}
              AND starttime IS NOT NULL
              AND endtime IS NOT NULL
              AND endtime > starttime
        ),
        q AS (
            SELECT c.stay_id, c.subject_id, c.hadm_id, c.intime, c.outtime,
                   p.starttime AS vent_start,
                   p.endtime AS vent_end,
                   EXTRACT(EPOCH FROM (p.endtime - p.starttime)) / 3600.0
                       AS vent_duration_h,
                   ROW_NUMBER() OVER (
                       PARTITION BY c.stay_id
                       ORDER BY p.starttime, p.endtime
                   ) AS episode_order
            FROM read_parquet('{cohort_path}') c
            JOIN p USING (stay_id)
            WHERE EXTRACT(EPOCH FROM (p.endtime - p.starttime)) / 3600.0 >= 4.0
        )
        SELECT stay_id, subject_id, hadm_id, intime, outtime,
               vent_start, vent_end, vent_duration_h, episode_order
        FROM q
        WHERE episode_order = 1
        ORDER BY stay_id
        """
    ).df()

    trach = con.execute(
        f"""
        SELECT stay_id, MIN(starttime) AS first_trach_start
        FROM read_csv_auto('{procedure_path}', header=true)
        WHERE itemid IN ({','.join(map(str, TRACH_ITEMIDS))})
        GROUP BY stay_id
        """
    ).df()
    episodes = episodes.merge(trach, on="stay_id", how="left", validate="one_to_one")
    episodes["trach_at_intubation"] = (
        episodes["first_trach_start"].notna()
        & (
            episodes["first_trach_start"]
            >= episodes["vent_start"] - pd.Timedelta(hours=1)
        )
        & (
            episodes["first_trach_start"]
            < episodes["vent_start"] + pd.Timedelta(hours=1)
        )
    )

    cohort_n = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{cohort_path}')").fetchone()[0])
    any_imv_n = int(
        con.execute(
            f"""
            SELECT COUNT(DISTINCT c.stay_id)
            FROM read_parquet('{cohort_path}') c
            JOIN read_csv_auto('{procedure_path}', header=true) p USING (stay_id)
            WHERE p.itemid = {IMV_ITEMID}
            """
        ).fetchone()[0]
    )
    funnel = pd.DataFrame(
        [
            {"step": "administrative_feasibility_cohort", "n": cohort_n},
            {"step": "any_invasive_ventilation_procedure", "n": any_imv_n},
            {"step": "first_imv_episode_ge_4h", "n": len(episodes)},
            {
                "step": "not_tracheostomy_at_intubation",
                "n": int((~episodes["trach_at_intubation"]).sum()),
            },
        ]
    )
    episodes = episodes.loc[~episodes["trach_at_intubation"]].copy()
    return episodes, funnel


def add_trach_flag(
    con: duckdb.DuckDBPyConnection,
    hours: pd.DataFrame,
    episodes: pd.DataFrame,
) -> pd.DataFrame:
    if episodes["first_trach_start"].notna().any():
        trach = episodes.loc[
            episodes["first_trach_start"].notna(),
            ["stay_id", "first_trach_start"],
        ].copy()
        con.register("trach_df", trach)
        flagged = con.execute(
            """
            SELECT h.*,
                   COALESCE(
                       h.bin_start >= date_trunc('hour', t.first_trach_start),
                       FALSE
                   ) AS tracheostomy_flag
            FROM hours_df h
            LEFT JOIN trach_df t USING (stay_id)
            ORDER BY h.stay_id, h.time_from_vent
            """
        ).df()
    else:
        flagged = hours.copy()
        flagged["tracheostomy_flag"] = False
    return flagged


def build_hourly_scaffold(
    con: duckdb.DuckDBPyConnection,
    episodes: pd.DataFrame,
) -> pd.DataFrame:
    con.register("episodes_df", episodes)
    con.execute("CREATE OR REPLACE TEMP TABLE episodes AS SELECT * FROM episodes_df")
    hourly = con.execute(
        """
        SELECT e.stay_id, e.subject_id, e.hadm_id, e.intime, e.outtime,
               e.vent_start, e.vent_end,
               g.time_from_vent,
               date_trunc('hour', e.vent_start)
                   + g.time_from_vent * INTERVAL '1 hour' AS bin_start,
               date_trunc('hour', e.vent_start)
                   + (g.time_from_vent + 1) * INTERVAL '1 hour' AS bin_end,
               EXTRACT(HOUR FROM date_trunc('hour', e.vent_start)
                       + g.time_from_vent * INTERVAL '1 hour')::INTEGER AS recorded_hour
        FROM episodes e
        CROSS JOIN generate_series(0, 71) AS g(time_from_vent)
        WHERE date_trunc('hour', e.vent_start)
                  + g.time_from_vent * INTERVAL '1 hour' < e.outtime
          AND date_trunc('hour', e.vent_start)
                  + g.time_from_vent * INTERVAL '1 hour'
              < e.vent_start + INTERVAL '72 hours'
        ORDER BY e.stay_id, g.time_from_vent
        """
    ).df()
    con.register("hours_df", hourly)
    return hourly


def aggregate_vitals(
    con: duckdb.DuckDBPyConnection,
    mimic: Path,
) -> pd.DataFrame:
    chart_cache = DERIVED / "mimic_qualification_chartevents.parquet"
    if not chart_cache.exists():
        raise SystemExit(
            "Missing qualification chartevents cache. "
            "Run analysis/audit_qualification_fields.py first."
        )
    itemids = ",".join(map(str, VITAL_ITEMIDS))
    cache = sql_path(chart_cache)

    # Cleaning bounds follow the public source configuration. FiO2 is first
    # normalised from the MIMIC percentage convention (20-100) to fractions.
    return con.execute(
        f"""
        WITH src AS (
            SELECT h.stay_id, h.time_from_vent, c.itemid, c.valuenum,
                   CASE c.itemid
                       WHEN 220045 THEN 'heart_rate'
                       WHEN 220052 THEN 'map'
                       WHEN 220181 THEN 'map'
                       WHEN 225312 THEN 'map'
                       WHEN 220179 THEN 'sbp'
                       WHEN 225309 THEN 'sbp'
                       WHEN 220210 THEN 'respiratory_rate'
                       WHEN 220277 THEN 'spo2'
                       WHEN 223835 THEN 'fio2'
                       WHEN 220339 THEN 'peep'
                   END AS metric,
                   CASE
                       WHEN c.itemid = 220045 AND c.valuenum BETWEEN 0 AND 300
                           THEN c.valuenum
                       WHEN c.itemid IN (220052,220181,225312)
                            AND c.valuenum BETWEEN 0 AND 150 THEN c.valuenum
                       WHEN c.itemid IN (220179,225309)
                            AND c.valuenum BETWEEN 0 AND 300 THEN c.valuenum
                       WHEN c.itemid = 220210 AND c.valuenum BETWEEN 0 AND 60
                           THEN c.valuenum
                       WHEN c.itemid = 220277 AND c.valuenum BETWEEN 60 AND 100
                           THEN c.valuenum
                       WHEN c.itemid = 223835
                            AND c.valuenum BETWEEN 0.21 AND 1.0 THEN c.valuenum
                       WHEN c.itemid = 223835
                            AND c.valuenum BETWEEN 20 AND 100 THEN c.valuenum / 100.0
                       WHEN c.itemid = 220339 AND c.valuenum BETWEEN 0 AND 50
                           THEN c.valuenum
                   END AS clean_value
            FROM hours_df h
            JOIN read_parquet('{cache}') c
              ON c.stay_id = h.stay_id
             AND c.charttime >= h.bin_start
             AND c.charttime < h.bin_end
            WHERE c.itemid IN ({itemids})
        )
        SELECT stay_id, time_from_vent,
               MIN(clean_value) FILTER (WHERE metric = 'heart_rate') AS min_hr,
               MAX(clean_value) FILTER (WHERE metric = 'heart_rate') AS max_hr,
               AVG(clean_value) FILTER (WHERE metric = 'map') AS avg_map,
               MAX(clean_value) FILTER (WHERE metric = 'sbp') AS max_sbp,
               MIN(clean_value) FILTER (WHERE metric = 'respiratory_rate') AS min_rr,
               MAX(clean_value) FILTER (WHERE metric = 'respiratory_rate') AS max_rr,
               MIN(clean_value) FILTER (WHERE metric = 'spo2') AS min_spo2,
               MIN(clean_value) FILTER (WHERE metric = 'fio2') AS min_fio2,
               MAX(clean_value) FILTER (WHERE metric = 'peep') AS max_peep,
               COUNT(clean_value) FILTER (WHERE metric = 'map') AS n_map,
               COUNT(clean_value) FILTER (WHERE metric = 'heart_rate') AS n_hr,
               COUNT(clean_value) FILTER (WHERE metric = 'respiratory_rate') AS n_rr,
               COUNT(clean_value) FILTER (WHERE metric = 'spo2') AS n_spo2,
               COUNT(clean_value) FILTER (WHERE metric = 'fio2') AS n_fio2,
               COUNT(clean_value) FILTER (WHERE metric = 'peep') AS n_peep
        FROM src
        GROUP BY stay_id, time_from_vent
        ORDER BY stay_id, time_from_vent
        """
    ).df()


def aggregate_lactate(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    cache = DERIVED / "mimic_lactate_events.parquet"
    if not cache.exists():
        raise SystemExit(
            "Missing lactate cache. Run analysis/audit_qualification_fields.py first."
        )
    # Both lactate lab itemids are included when numeric and inside the public
    # source's 0-40 mmol/L bounds. One value is retained per patient-hour.
    return con.execute(
        f"""
        WITH candidates AS (
            SELECT h.stay_id, h.time_from_vent, l.charttime, l.valuenum,
                   ROW_NUMBER() OVER (
                       PARTITION BY h.stay_id, h.time_from_vent
                       ORDER BY ABS(EXTRACT(EPOCH FROM (l.charttime - h.vent_start))),
                                l.charttime
                   ) AS rn
            FROM hours_df h
            JOIN read_parquet('{sql_path(cache)}') l
              ON l.hadm_id = h.hadm_id
             AND l.charttime >= h.bin_start
             AND l.charttime < h.bin_end
            WHERE l.itemid IN (50813, 53154)
              AND l.valuenum BETWEEN 0 AND 40
        )
        SELECT stay_id, time_from_vent, valuenum AS lactate_raw
        FROM candidates
        WHERE rn = 1
        """
    ).df()


def aggregate_vasoactive(con: duckdb.DuckDBPyConnection, mimic: Path) -> pd.DataFrame:
    input_path = sql_path(mimic / "icu" / "inputevents.csv.gz")
    med_ids = ",".join(map(str, MED_ITEMIDS))
    return con.execute(
        f"""
        WITH med_rows AS (
            SELECT h.stay_id, h.time_from_vent, i.starttime, i.itemid,
                   CASE i.itemid
                       WHEN 221906 THEN 'norepinephrine'
                       WHEN 221289 THEN 'epinephrine'
                       WHEN 221749 THEN 'phenylephrine'
                       WHEN 229630 THEN 'phenylephrine'
                       WHEN 229632 THEN 'phenylephrine'
                       WHEN 222315 THEN 'vasopressin'
                       WHEN 221662 THEN 'dopamine'
                       WHEN 229709 THEN 'angiotensin'
                       WHEN 229764 THEN 'angiotensin'
                   END AS med,
                   CASE
                       WHEN i.itemid IN (221906,221289)
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/kg/min'
                           THEN i.rate
                       WHEN i.itemid IN (221906,221289)
                            AND lower(coalesce(i.rateuom,'')) = 'mg/kg/min'
                           THEN i.rate * 1000.0
                       WHEN i.itemid IN (221906,221289)
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/min'
                            AND i.patientweight > 0
                           THEN i.rate / i.patientweight
                       WHEN i.itemid IN (221749,229630,229632)
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/kg/min'
                           THEN i.rate
                       WHEN i.itemid IN (221749,229630,229632)
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/min'
                            AND i.patientweight > 0
                           THEN i.rate / i.patientweight
                       WHEN i.itemid = 221662
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/kg/min'
                           THEN i.rate
                       WHEN i.itemid = 221662
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/min'
                            AND i.patientweight > 0
                           THEN i.rate / i.patientweight
                       WHEN i.itemid IN (229709,229764)
                            AND lower(coalesce(i.rateuom,'')) = 'mcg/kg/min'
                           THEN i.rate
                       WHEN i.itemid IN (229709,229764)
                            AND lower(coalesce(i.rateuom,'')) = 'ng/kg/min'
                           THEN i.rate / 1000.0
                       WHEN i.itemid = 222315
                            AND lower(coalesce(i.rateuom,'')) IN ('units/hour','units/hr')
                           THEN i.rate / 60.0
                       WHEN i.itemid = 222315
                            AND lower(coalesce(i.rateuom,'')) = 'units/min'
                           THEN i.rate
                   END AS converted_dose
            FROM hours_df h
            JOIN read_csv_auto('{input_path}', header=true) i
              ON i.stay_id = h.stay_id
             AND i.starttime < h.bin_end
             AND i.endtime > h.bin_start
            WHERE i.itemid IN ({med_ids})
        ),
        valid AS (
            SELECT *,
                   CASE lower(med)
                       WHEN 'norepinephrine' THEN converted_dose BETWEEN 0 AND 3
                       WHEN 'epinephrine' THEN converted_dose BETWEEN 0 AND 0.1
                       WHEN 'phenylephrine' THEN converted_dose BETWEEN 0 AND 5
                       WHEN 'dopamine' THEN converted_dose BETWEEN 0 AND 20
                       WHEN 'vasopressin' THEN converted_dose BETWEEN 0 AND 0.1
                       WHEN 'angiotensin' THEN converted_dose BETWEEN 0 AND 0.2
                   END AS in_range
            FROM med_rows
        ),
        ranked AS (
            SELECT *,
                   ROW_NUMBER() OVER (
                       PARTITION BY stay_id, time_from_vent, med
                       ORDER BY starttime DESC
                   ) AS rn
            FROM valid
            WHERE converted_dose IS NOT NULL AND in_range
        ),
        last_dose AS (
            SELECT stay_id, time_from_vent, med,
                   CASE WHEN in_range THEN converted_dose ELSE NULL END AS dose
            FROM ranked
            WHERE rn = 1
        ),
        equivalents AS (
            SELECT stay_id, time_from_vent,
                   SUM(CASE med
                           WHEN 'norepinephrine' THEN dose
                           WHEN 'epinephrine' THEN dose
                           WHEN 'phenylephrine' THEN dose / 10.0
                           WHEN 'dopamine' THEN dose / 100.0
                           WHEN 'vasopressin' THEN dose * 2.5
                           WHEN 'angiotensin' THEN dose * 10.0
                       END) AS ne_equivalent
            FROM last_dose
            GROUP BY stay_id, time_from_vent
        )
        SELECT h.stay_id, h.time_from_vent, e.ne_equivalent
        FROM hours_df h
        JOIN equivalents e USING (stay_id, time_from_vent)
        """
    ).df()


def aggregate_flags(con: duckdb.DuckDBPyConnection, mimic: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    input_path = sql_path(mimic / "icu" / "inputevents.csv.gz")

    paralytics = con.execute(
        f"""
        SELECT DISTINCT h.stay_id, h.time_from_vent, 1 AS paralytics_flag
        FROM hours_df h
        JOIN read_csv_auto('{input_path}', header=true) i
          ON i.stay_id = h.stay_id
         AND i.starttime < h.bin_end
         AND i.endtime > h.bin_start
        WHERE i.itemid IN ({','.join(map(str, PARALYTIC_ITEMIDS))})
        """
    ).df()

    red_meds = con.execute(
        f"""
        SELECT DISTINCT h.stay_id, h.time_from_vent, 1 AS red_meds_flag
        FROM hours_df h
        JOIN read_csv_auto('{input_path}', header=true) i
          ON i.stay_id = h.stay_id
         AND i.starttime < h.bin_end
         AND i.endtime > h.bin_start
        WHERE i.itemid IN ({','.join(map(str, RED_MED_ITEMIDS))})
          AND (
              coalesce(i.rate, 0) > 0
              OR coalesce(i.amount, 0) > 0
          )
        """
    ).df()
    return paralytics, red_meds


def calculate_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the archived public code's component and composite rules."""
    d = df.sort_values(["stay_id", "time_from_vent"]).copy()
    continuous = [
        "min_hr",
        "max_hr",
        "avg_map",
        "max_sbp",
        "min_rr",
        "max_rr",
        "min_spo2",
        "min_fio2",
        "min_peep",
        "max_peep",
    ]
    # Matches apply_fill(): continuous physiology is forward-filled without a
    # cap; lactate is the sole 24-hour-limited continuous source.
    for col in continuous:
        d[col] = d.groupby("stay_id")[col].ffill()

    d["ne_calc_last"] = d.groupby("stay_id")["ne_equivalent"].ffill()
    d["ne_calc_last"] = d.groupby("stay_id")["ne_calc_last"].ffill()
    d["last_ne_dose_last_6_hours"] = (
        d.groupby("stay_id")["ne_calc_last"].shift(6).fillna(0.0)
    )

    d["paralytics_flag"] = d["paralytics_flag"].fillna(0).astype(int)
    d["red_meds_flag"] = d["red_meds_flag"].fillna(0).astype(int)
    d["tracheostomy_flag"] = d["tracheostomy_flag"].fillna(False).astype(bool)

    # Patel / Chicago
    d["patel_map_flag"] = d["avg_map"].between(65, 110, inclusive="both")
    d["patel_sbp_flag"] = d["max_sbp"].isna() | (d["max_sbp"] <= 200)
    d["patel_pulse_flag"] = (
        d["min_hr"].notna()
        & d["max_hr"].notna()
        & (d["min_hr"] >= 40)
        & (d["max_hr"] <= 130)
    )
    d["patel_resp_rate_flag"] = (
        d["min_rr"].notna()
        & d["max_rr"].notna()
        & (d["min_rr"] >= 5)
        & (d["max_rr"] <= 40)
    )
    d["patel_spo2_flag"] = d["min_spo2"].isna() | (d["min_spo2"] >= 88)

    # TEAM
    d["team_pulse_flag"] = d["max_hr"].isna() | (d["max_hr"] <= 150)
    d["team_lactate_flag"] = d["lactate"].isna() | (d["lactate"] <= 4.0)
    d["team_ne_flag"] = d["ne_calc_last"].isna() | (d["ne_calc_last"] <= 0.2)
    d.loc[
        (d["ne_calc_last"] > 1.25 * d["last_ne_dose_last_6_hours"])
        & (d["ne_calc_last"] > 0.1),
        "team_ne_flag",
    ] = False
    d["team_fio2_flag"] = d["min_fio2"].isna() | (d["min_fio2"] <= 0.6)
    d["team_peep_flag"] = d["max_peep"].isna() | (d["max_peep"] <= 16)
    d["team_resp_rate_flag"] = d["max_rr"].isna() | (d["max_rr"] <= 45)
    d["team_spo2_flag"] = d["min_spo2"].isna() | (d["min_spo2"] >= 90)

    # Consensus red and yellow components
    d["red_resp_spo2_flag"] = d["min_spo2"].isna() | (d["min_spo2"] < 90)
    d["red_map_flag"] = d["avg_map"].isna() | (d["avg_map"] < 65)
    d["red_high_support_flag"] = d["ne_calc_last"] > 0.3
    d["red_hypertensive_flag"] = (
        ((d["max_sbp"] > 200) | (d["avg_map"] > 110))
        & (d["red_meds_flag"] == 1)
    )
    d["red_pulse_high_flag"] = d["max_hr"] > 150
    d["red_pulse_low_flag"] = d["min_hr"].isna() | (d["min_hr"] < 40)

    d["yellow_resp_spo2_flag"] = d["min_spo2"].isna() | (d["min_spo2"] >= 90)
    d["yellow_fio2_flag"] = d["min_fio2"] > 0.6
    d["yellow_resp_rate_flag"] = d["max_rr"] > 30
    # The public code names min_peep_set for the yellow criterion. The local
    # aggregation preserves that minimum separately from TEAM's maximum.
    d["yellow_peep_flag"] = d["min_peep"] > 10
    d["yellow_map_flag"] = (
        (d["avg_map"] >= 65)
        & d["ne_calc_last"].between(0.1, 0.3, inclusive="both")
    )
    d["yellow_pulse_flag"] = d["min_hr"].between(120, 150, inclusive="both")
    d["yellow_lactate_flag"] = d["lactate"] > 4.0

    # Consensus green components
    d["green_resp_spo2_flag"] = d["min_spo2"].isna() | (d["min_spo2"] >= 90)
    d["green_resp_rate_flag"] = d["max_rr"].isna() | (d["max_rr"] <= 30)
    d["green_fio2_flag"] = d["min_fio2"].isna() | (d["min_fio2"] <= 0.6)
    d["green_peep_flag"] = d["min_peep"].isna() | (d["min_peep"] <= 10)
    d["green_map_flag"] = (
        ((d["avg_map"] >= 65) & (d["ne_calc_last"] < 0.1))
        | d["ne_calc_last"].isna()
    )
    d["green_pulse_flag"] = d["min_hr"].isna() | (d["min_hr"] < 120)
    d["green_lactate_flag"] = d["lactate"].isna() | (d["lactate"] <= 4.0)
    d["green_hr_flag"] = d["min_hr"].isna() | (d["min_hr"] > 40)

    gate = (
        (d["time_from_vent"] >= 4)
        & (d["recorded_hour"] >= 8)
        & (d["recorded_hour"] < 17)
        & (~d["tracheostomy_flag"])
        & (d["paralytics_flag"] == 0)
    )
    d["source_evaluation_gate"] = gate

    d["patel_flag"] = (
        gate
        & d["patel_map_flag"]
        & d["patel_sbp_flag"]
        & d["patel_pulse_flag"]
        & d["patel_resp_rate_flag"]
        & d["patel_spo2_flag"]
    )
    d["team_flag"] = (
        gate
        & d["team_pulse_flag"]
        & d["team_lactate_flag"]
        & d["team_ne_flag"]
        & d["team_fio2_flag"]
        & d["team_peep_flag"]
        & d["team_resp_rate_flag"]
        & d["team_spo2_flag"]
    )
    d["any_red"] = (
        d["red_resp_spo2_flag"]
        | d["red_map_flag"]
        | d["red_high_support_flag"]
        | d["red_hypertensive_flag"]
        | d["red_pulse_high_flag"]
        | d["red_pulse_low_flag"]
    ) & gate
    d["no_red"] = (~(
        d["red_resp_spo2_flag"]
        | d["red_map_flag"]
        | d["red_high_support_flag"]
        | d["red_hypertensive_flag"]
        | d["red_pulse_high_flag"]
        | d["red_pulse_low_flag"]
    )) & gate
    d["any_yellow"] = (
        d["yellow_resp_spo2_flag"]
        | d["yellow_fio2_flag"]
        | d["yellow_resp_rate_flag"]
        | d["yellow_peep_flag"]
        | d["yellow_map_flag"]
        | d["yellow_pulse_flag"]
        | d["yellow_lactate_flag"]
    ) & gate
    d["any_green"] = (
        d["green_resp_spo2_flag"]
        | d["green_resp_rate_flag"]
        | d["green_fio2_flag"]
        | d["green_peep_flag"]
        | d["green_map_flag"]
        | d["green_pulse_flag"]
        | d["green_lactate_flag"]
        | d["green_hr_flag"]
    ) & gate
    d["all_green"] = (
        gate
        & d["green_resp_spo2_flag"]
        & d["green_resp_rate_flag"]
        & d["green_fio2_flag"]
        & d["green_peep_flag"]
        & d["green_map_flag"]
        & d["green_pulse_flag"]
        & d["green_lactate_flag"]
        & d["green_hr_flag"]
    )
    d["all_green_no_red"] = d["all_green"] & (~d["any_red"])
    d["any_yellow_or_green_no_red"] = (
        (d["any_yellow"] | d["any_green"])
        & (~d["any_red"])
        & gate
    )

    for col in CRITERIA:
        d[col] = d[col].fillna(False).astype(bool)
    return d


def kappa(table: np.ndarray) -> float:
    total = table.sum()
    if total == 0:
        return float("nan")
    po = np.trace(table) / total
    pe = (
        table.sum(axis=0) @ table.sum(axis=1)
    ) / (total * total)
    if pe == 1:
        return float("nan")
    return float((po - pe) / (1 - pe))


def make_agreement(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    gated = df.loc[df["source_evaluation_gate"]].copy()
    pairwise_rows = []
    for i, left in enumerate(CRITERIA):
        for right in CRITERIA[i + 1 :]:
            x = gated[left].astype(bool)
            y = gated[right].astype(bool)
            table = np.array(
                [
                    [(~x & ~y).sum(), (~x & y).sum()],
                    [(x & ~y).sum(), (x & y).sum()],
                ],
                dtype=int,
            )
            union = int(((x | y)).sum())
            pairwise_rows.append(
                {
                    "criterion_1": left,
                    "criterion_2": right,
                    "both_0": int(table[0, 0]),
                    "1_0": int(table[1, 0]),
                    "0_1": int(table[0, 1]),
                    "both_1": int(table[1, 1]),
                    "agreement_pct": round(
                        (table[0, 0] + table[1, 1]) / table.sum() * 100, 3
                    ),
                    "cohen_kappa": round(kappa(table), 4),
                    "observed_positive_agreement": (
                        round(int(table[1, 1]) / union, 4) if union else np.nan
                    ),
                }
            )
    combos = (
        gated.groupby(CRITERIA, dropna=False)
        .size()
        .reset_index(name="n_hours")
        .sort_values("n_hours", ascending=False)
    )
    return pd.DataFrame(pairwise_rows), combos


def summarize(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    episode_any = df.groupby("stay_id")[CRITERIA].max()
    rows = []
    for criterion in CRITERIA:
        rows.append(
            {
                "criterion": criterion,
                "eligible_hours": int(df[criterion].sum()),
                "gated_hours": int(df["source_evaluation_gate"].sum()),
                "eligible_pct_of_gated": (
                    round(df[criterion].sum() / df["source_evaluation_gate"].sum() * 100, 3)
                    if df["source_evaluation_gate"].sum()
                    else np.nan
                ),
                "episodes_with_any_eligible_hour": int(episode_any[criterion].sum()),
                "episode_pct_with_any_eligible_hour": round(
                    episode_any[criterion].mean() * 100, 3
                ),
            }
        )
    summary = pd.DataFrame(rows)

    gated = df["source_evaluation_gate"]
    availability_rows = []
    for col in [c for c in df.columns if c.startswith("obs__")]:
        observed = df[col].astype(bool)
        availability_rows.append(
            {
                "component": col.removeprefix("obs__"),
                "hours_observed_before_forward_fill": int(observed.sum()),
                "hours_total": len(df),
                "pct_all_hours_observed": round(observed.mean() * 100, 3),
                "gated_hours_observed": int((observed & gated).sum()),
                "gated_hours_total": int(gated.sum()),
                "pct_gated_hours_observed": round(
                    observed[gated].mean() * 100, 3
                ),
            }
        )
    availability = pd.DataFrame(availability_rows).sort_values("component")

    assert not df.duplicated(["stay_id", "time_from_vent"]).any()
    assert df["time_from_vent"].between(0, 71).all()
    assert df.loc[df["time_from_vent"] < 4, CRITERIA].sum().sum() == 0
    assert set(df["recorded_hour"].unique()).issubset(set(range(24)))

    summary_json = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "implementation": "source-faithful audit adaptation; not primary exposure selection",
        "source_repository_commit_label": "8b0ef52",
        "episodes": int(df["stay_id"].nunique()),
        "hourly_rows": len(df),
        "evaluation_window": "first 72 hourly bins after IMV start; first four bins ineligible",
        "daytime_window": "08:00-16:59",
        "hourly_architecture": True,
        "gated_hours": int(df["source_evaluation_gate"].sum()),
        "assertions_passed": True,
        "notes": [
            "Administrative feasibility cohort is used only as an audit frame.",
            "Continuous physiology is forward-filled without a cap, matching the archived public code.",
            "Lactate is forward-filled for at most 24 hours.",
            "MIMIC inputevents intervals are mapped to overlapping hourly bins.",
            "No V15 hybrid rule, primary exposure choice, or outcome association is produced.",
        ],
    }
    return summary, availability, summary_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mimic-root", type=Path, default=DEFAULT_MIMIC)
    args = parser.parse_args()
    if not args.mimic_root.exists():
        raise SystemExit(f"MIMIC root not found: {args.mimic_root}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    DERIVED.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    episodes, funnel = build_episodes(con, args.mimic_root)
    if episodes.empty:
        raise SystemExit("No qualifying invasive-ventilation episodes were found.")
    funnel.to_csv(
        OUTPUT / "source_faithful_episode_funnel.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Reconnect so registration does not encounter a pending result handle from
    # the funnel's scalar fetch calls on the same DuckDB connection.
    con.close()
    con = duckdb.connect()
    hours = build_hourly_scaffold(con, episodes)
    hours = add_trach_flag(con, hours, episodes)
    con.register("hours_df", hours)

    vitals = aggregate_vitals(con, args.mimic_root)
    lactate = aggregate_lactate(con)
    ne = aggregate_vasoactive(con, args.mimic_root)
    paralytics, red_meds = aggregate_flags(con, args.mimic_root)

    df = hours.merge(vitals, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")
    df = df.merge(lactate, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")
    df = df.merge(ne, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")
    df = df.merge(paralytics, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")
    df = df.merge(red_meds, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")

    # Derive the observed minimum PEEP alongside the maximum required by TEAM.
    # The raw cache contains only the configured set-PEEP itemid, so min_peep
    # and max_peep share provenance but answer different threshold rules.
    peep = con.execute(
        f"""
        WITH src AS (
            SELECT h.stay_id, h.time_from_vent, c.valuenum
            FROM hours_df h
            JOIN read_parquet('{sql_path(DERIVED / 'mimic_qualification_chartevents.parquet')}') c
              ON c.stay_id = h.stay_id
             AND c.charttime >= h.bin_start
             AND c.charttime < h.bin_end
            WHERE c.itemid = 220339 AND c.valuenum BETWEEN 0 AND 50
        )
        SELECT stay_id, time_from_vent, MIN(valuenum) AS min_peep
        FROM src
        GROUP BY 1,2
        """
    ).df()
    df = df.merge(peep, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one")

    df["lactate_raw"] = df["lactate_raw"].astype(float)
    df = df.sort_values(["stay_id", "time_from_vent"]).reset_index(drop=True)
    observed_specs = {
        "heart_rate": "min_hr",
        "map": "avg_map",
        "sbp": "max_sbp",
        "respiratory_rate": "min_rr",
        "spo2": "min_spo2",
        "fio2": "min_fio2",
        "peep": "min_peep",
        "lactate": "lactate_raw",
        "ne_equivalent": "ne_equivalent",
    }
    for label, col in observed_specs.items():
        df[f"obs__{label}"] = df[col].notna()
    df["lactate"] = df.groupby("stay_id")["lactate_raw"].ffill(limit=24)
    df = calculate_flags(df)

    hourly_path = DERIVED / "mimic_source_faithful_eligibility_hourly.parquet"
    keep = [
        "stay_id",
        "subject_id",
        "hadm_id",
        "vent_start",
        "time_from_vent",
        "bin_start",
        "bin_end",
        "recorded_hour",
        "source_evaluation_gate",
        "tracheostomy_flag",
        "paralytics_flag",
        "red_meds_flag",
        "ne_calc_last",
        "last_ne_dose_last_6_hours",
        "lactate",
        "min_hr",
        "max_hr",
        "avg_map",
        "max_sbp",
        "min_rr",
        "max_rr",
        "min_spo2",
        "min_fio2",
        "min_peep",
        "max_peep",
        *CRITERIA,
    ]
    df[keep].to_parquet(hourly_path, index=False)

    summary, availability, summary_json = summarize(df)
    pairwise, combos = make_agreement(df)
    write_csv(summary, "source_faithful_hourly_flag_summary.csv")
    write_csv(availability, "source_faithful_component_availability.csv")
    write_csv(pairwise, "source_faithful_pairwise_agreement.csv")
    write_csv(combos, "source_faithful_flag_combinations.csv")

    summary_json.update(
        {
            "hourly_parquet": str(hourly_path),
            "hourly_parquet_bytes": hourly_path.stat().st_size,
            "mapping": {
                "heart_rate_chartevents_itemids": [220045],
                "map_chartevents_itemids": [220052, 220181, 225312],
                "sbp_chartevents_itemids": [220179, 225309],
                "respiratory_rate_chartevents_itemids": [220210],
                "spo2_chartevents_itemid": 220277,
                "fio2_chartevents_itemid": 223835,
                "peep_chartevents_itemid": 220339,
                "lactate_labevents_itemids": [50813, 53154],
                "invasive_ventilation_procedureevents_itemid": IMV_ITEMID,
                "tracheostomy_procedureevents_itemids": list(TRACH_ITEMIDS),
                "paralytic_inputevents_itemids": list(PARALYTIC_ITEMIDS),
                "vasoactive_inputevents_itemids": sorted(MED_ITEMIDS),
                "red_medication_inputevents_itemids": list(RED_MED_ITEMIDS),
            },
        }
    )
    with (OUTPUT / "source_faithful_eligibility_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(summary_json, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary_json, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
