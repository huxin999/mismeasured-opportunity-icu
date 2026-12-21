"""Build the author-locked TEAM window audit and preliminary G1.

Author decisions incorporated here:

* TEAM physiology thresholds are primary;
* each component may use only an observation carried forward at most 8 hours;
  absent recent evidence fails conservatively;
* an ICU day is a 24-hour bin anchored at ICU entry;
* primary = at least four consecutive eligible hours wholly inside one bin;
* opportunity upper bound = at least one eligible hour;
* stricter lower bound = at least eight consecutive eligible hours;
* cross-bin four-hour windows are counted before deciding whether S2c is added.

The 8-hour availability layer replaces the public code's unbounded carry and
missing-passes behavior. The resulting construct is therefore named the
"TEAM threshold + 8-hour availability" construct, not an exact reproduction of
the public TEAM implementation.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from build_source_faithful_eligibility import (  # noqa: E402
    DEFAULT_MIMIC,
    DERIVED,
    OUTPUT,
    add_trach_flag,
    aggregate_flags,
    aggregate_lactate,
    aggregate_vasoactive,
    aggregate_vitals,
    build_episodes,
    build_hourly_scaffold,
)


WINDOWS = {"A_1h_upper": 1, "B_4h_primary": 4, "S2b_8h_lower": 8}


def capped_team_flags(df: pd.DataFrame) -> pd.DataFrame:
    d = df.sort_values(["stay_id", "time_from_vent"]).copy()
    continuous = [
        "max_hr",
        "min_rr",
        "max_rr",
        "min_spo2",
        "min_fio2",
        "min_peep",
        "max_peep",
        "lactate_raw",
    ]
    for col in continuous:
        d[col] = d.groupby("stay_id")[col].ffill(limit=8)

    # inputevents are intervals. An hour not overlapped by an interval has a
    # recorded current dose of zero rather than an unmeasured dose.
    d["ne_equivalent"] = d["ne_equivalent"].fillna(0.0)
    d["last_ne_dose_last_6_hours"] = (
        d.groupby("stay_id")["ne_equivalent"].shift(6).fillna(0.0)
    )

    d["team_pulse_recent"] = d["max_hr"].notna() & (d["max_hr"] <= 150)
    d["team_lactate_recent"] = d["lactate_raw"].notna() & (
        d["lactate_raw"] <= 4.0
    )
    d["team_ne_recent"] = d["ne_equivalent"] <= 0.2
    d.loc[
        (d["ne_equivalent"] > 0.1)
        & (d["ne_equivalent"] > 1.25 * d["last_ne_dose_last_6_hours"]),
        "team_ne_recent",
    ] = False
    d["team_fio2_recent"] = d["min_fio2"].notna() & (d["min_fio2"] <= 0.6)
    d["team_peep_recent"] = d["max_peep"].notna() & (d["max_peep"] <= 16)
    d["team_resp_rate_recent"] = d["max_rr"].notna() & (d["max_rr"] <= 45)
    d["team_spo2_recent"] = d["min_spo2"].notna() & (d["min_spo2"] >= 90)

    d["paralytics_flag"] = d["paralytics_flag"].fillna(0).astype(int)
    d["tracheostomy_flag"] = d["tracheostomy_flag"].fillna(False).astype(bool)
    d["source_evaluation_gate"] = (
        (d["time_from_vent"] >= 4)
        & (d["time_from_vent"] < 72)
        & (d["recorded_hour"] >= 8)
        & (d["recorded_hour"] < 17)
        & (~d["tracheostomy_flag"])
        & (d["paralytics_flag"] == 0)
    )
    component_cols = [
        "team_pulse_recent",
        "team_lactate_recent",
        "team_ne_recent",
        "team_fio2_recent",
        "team_peep_recent",
        "team_resp_rate_recent",
        "team_spo2_recent",
    ]
    d["team_8h_eligible_hour"] = (
        d["source_evaluation_gate"] & d[component_cols].all(axis=1)
    )
    return d


def extract_windows(
    hourly: pd.DataFrame,
    k: int,
) -> tuple[list[tuple[int, int, str]], dict[str, int]]:
    """Return eligible k-hour windows as (stay_id, day, placement)."""
    windows: list[tuple[int, int, str]] = []
    counts = {"same_bin": 0, "cross_bin": 0, "outside_stay": 0}
    one_hour = pd.Timedelta(hours=1)
    for stay_id, group in hourly.groupby("stay_id", sort=False):
        g = group.sort_values("bin_start").reset_index(drop=True)
        times = g["bin_start"].to_numpy()
        eligible = g["team_8h_eligible_hour"].to_numpy(dtype=bool)
        intime = pd.Timestamp(g["intime"].iloc[0])
        outtime = pd.Timestamp(g["outtime"].iloc[0])
        n = len(g)
        if n < k:
            continue
        for i in range(n - k + 1):
            if not eligible[i : i + k].all():
                continue
            expected = [pd.Timestamp(times[i]) + j * one_hour for j in range(k)]
            actual = [pd.Timestamp(x) for x in times[i : i + k]]
            if actual != expected:
                continue
            start = actual[0]
            end = start + k * one_hour
            if start < intime or end > outtime:
                counts["outside_stay"] += 1
                continue
            start_offset = (start - intime).total_seconds() / 3600
            end_probe = end - pd.Timedelta(microseconds=1)
            end_offset = (end_probe - intime).total_seconds() / 3600
            start_day = math.floor(start_offset / 24) + 1
            end_day = math.floor(end_offset / 24) + 1
            placement = "same_bin" if start_day == end_day else "cross_bin"
            counts[placement] += 1
            if placement == "same_bin":
                windows.append((int(stay_id), int(start_day), "same_bin"))
            else:
                midpoint = start + (k * one_hour) / 2
                mid_offset = (midpoint - intime).total_seconds() / 3600
                mid_day = math.floor(mid_offset / 24) + 1
                windows.append((int(stay_id), int(mid_day), "cross_bin"))
    return windows, counts


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    DERIVED.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    episodes, _ = build_episodes(con, DEFAULT_MIMIC)
    if episodes.empty:
        raise SystemExit("No qualifying invasive-ventilation episodes were found.")
    con.close()
    con = duckdb.connect()

    hours = build_hourly_scaffold(con, episodes)
    hours = add_trach_flag(con, hours, episodes)
    con.register("hours_df", hours)
    vitals = aggregate_vitals(con, DEFAULT_MIMIC)
    lactate = aggregate_lactate(con)
    ne = aggregate_vasoactive(con, DEFAULT_MIMIC)
    paralytics, _ = aggregate_flags(con, DEFAULT_MIMIC)

    peep = con.execute(
        f"""
        WITH src AS (
            SELECT h.stay_id, h.time_from_vent, c.valuenum
            FROM hours_df h
            JOIN read_parquet(
                '{(DERIVED / 'mimic_qualification_chartevents.parquet').as_posix()}'
            ) c
              ON c.stay_id = h.stay_id
             AND c.charttime >= h.bin_start
             AND c.charttime < h.bin_end
            WHERE c.itemid = 220339 AND c.valuenum BETWEEN 0 AND 50
        )
        SELECT stay_id, time_from_vent, MIN(valuenum) AS min_peep
        FROM src GROUP BY 1,2
        """
    ).df()

    df = hours.merge(
        vitals, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one"
    )
    df = df.merge(
        lactate, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one"
    )
    df = df.merge(
        ne, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one"
    )
    df = df.merge(
        paralytics,
        on=["stay_id", "time_from_vent"],
        how="left",
        validate="one_to_one",
    )
    df = df.merge(
        peep, on=["stay_id", "time_from_vent"], how="left", validate="one_to_one"
    )
    df = capped_team_flags(df)

    hourly_path = DERIVED / "mimic_team_8h_eligibility_hourly.parquet"
    hourly_keep = [
        "stay_id",
        "subject_id",
        "hadm_id",
        "intime",
        "outtime",
        "vent_start",
        "time_from_vent",
        "bin_start",
        "bin_end",
        "recorded_hour",
        "source_evaluation_gate",
        "max_hr",
        "min_rr",
        "max_rr",
        "min_spo2",
        "min_fio2",
        "min_peep",
        "max_peep",
        "lactate_raw",
        "ne_equivalent",
        "last_ne_dose_last_6_hours",
        "team_pulse_recent",
        "team_lactate_recent",
        "team_ne_recent",
        "team_fio2_recent",
        "team_peep_recent",
        "team_resp_rate_recent",
        "team_spo2_recent",
        "team_8h_eligible_hour",
    ]
    df[hourly_keep].to_parquet(hourly_path, index=False)

    window_sets: dict[str, set[tuple[int, int]]] = {}
    placement_counts: dict[str, dict[str, int]] = {}
    for name, k in WINDOWS.items():
        windows, counts = extract_windows(df, k)
        placement_counts[name] = counts
        window_sets[name] = {
            (stay_id, day)
            for stay_id, day, placement in windows
            if placement == "same_bin" or (k == 1 and placement == "cross_bin")
        }

    four_counts = placement_counts["B_4h_primary"]
    all_four_windows = four_counts["same_bin"] + four_counts["cross_bin"]
    cross_bin_pct = (
        four_counts["cross_bin"] / all_four_windows * 100
        if all_four_windows
        else 0.0
    )
    add_s2c = cross_bin_pct > 10.0
    if add_s2c:
        windows_mid, _ = extract_windows(df, 4)
        window_sets["S2c_4h_midpoint"] = {
            (stay_id, day)
            for stay_id, day, placement in windows_mid
            if placement in {"same_bin", "cross_bin"}
        }

    activity = con.execute(
        f"""
        SELECT stay_id, icu_day, primary_recorded, union_recorded
        FROM read_parquet('{(DERIVED / 'mimic_activity_icu_days.parquet').as_posix()}')
        WHERE stay_id IN (SELECT DISTINCT stay_id FROM hours_df)
        """
    ).df()

    day_flags = activity[["stay_id", "icu_day"]].drop_duplicates().copy()
    for rule_name, pairs in window_sets.items():
        wanted = pd.MultiIndex.from_tuples(
            list(pairs), names=["stay_id", "icu_day"]
        )
        key_index = pd.MultiIndex.from_frame(day_flags[["stay_id", "icu_day"]])
        day_flags[rule_name] = key_index.isin(wanted)

    day_flags = day_flags.merge(
        activity, on=["stay_id", "icu_day"], how="left", validate="one_to_one"
    )
    assert not day_flags.duplicated(["stay_id", "icu_day"]).any()
    assert not (
        day_flags["B_4h_primary"] & ~day_flags["A_1h_upper"]
    ).any()
    assert not (
        day_flags["S2b_8h_lower"] & ~day_flags["B_4h_primary"]
    ).any()
    day_path = DERIVED / "mimic_team_8h_window_day_flags.parquet"
    day_flags.to_parquet(day_path, index=False)

    g1_rows = []
    for rule_name in window_sets:
        eligible = day_flags.loc[day_flags[rule_name]]
        for field in ("primary_recorded", "union_recorded"):
            eligible_days = len(eligible)
            recorded_days = int(eligible[field].sum())
            g1_rows.append(
                {
                    "rule": rule_name,
                    "activity_field": (
                        "primary_229321" if field == "primary_recorded" else "union_229321_229319"
                    ),
                    "eligible_days": eligible_days,
                    "recorded_eligible_days": recorded_days,
                    "missing_eligible_days": eligible_days - recorded_days,
                    "g1_pct": (
                        recorded_days / eligible_days * 100 if eligible_days else np.nan
                    ),
                    "episodes_with_eligible_day": int(
                        eligible["stay_id"].nunique()
                    ),
                }
            )
    g1 = pd.DataFrame(g1_rows)
    g1.to_csv(
        OUTPUT / "team_8h_preliminary_g1.csv",
        index=False,
        encoding="utf-8-sig",
    )

    placement_rows = []
    for name, counts in placement_counts.items():
        total = counts["same_bin"] + counts["cross_bin"]
        placement_rows.append(
            {
                "rule": name,
                "window_hours": WINDOWS[name],
                "same_bin_windows": counts["same_bin"],
                "cross_bin_windows": counts["cross_bin"],
                "outside_stay_windows": counts["outside_stay"],
                "total_in_stay_windows": total,
                "cross_bin_pct": (
                    counts["cross_bin"] / total * 100 if total else 0.0
                ),
            }
        )
    placement = pd.DataFrame(placement_rows)
    placement.to_csv(
        OUTPUT / "team_8h_window_placement.csv",
        index=False,
        encoding="utf-8-sig",
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "construct": "TEAM threshold + 8-hour availability layer",
        "source_alignment_warning": (
            "The 8-hour capped carry and missing-fail availability layer replaces "
            "the public code's unbounded forward fill and component missing-passes logic."
        ),
        "primary_rule": "B_4h_primary",
        "opportunity_upper_bound": "A_1h_upper",
        "strict_lower_bound": "S2b_8h_lower",
        "cross_bin_four_hour_pct": cross_bin_pct,
        "cross_bin_rule_threshold_pct": 10.0,
        "s2c_midpoint_added": bool(add_s2c),
        "main_binary_rule": "all TEAM components have evidence no older than 8 hours and pass their thresholds",
        "ne_absence_rule": (
            "No inputevents interval overlapped the hour, so the recorded current "
            "norepinephrine-equivalent dose is zero."
        ),
        "g1_scope": (
            "Preliminary administrative feasibility frame; final clinical exclusions "
            "and covariate-completeness rules are not yet applied."
        ),
        "assertions_passed": True,
        "outputs": [
            hourly_path.name,
            day_path.name,
            "team_8h_preliminary_g1.csv",
            "team_8h_window_placement.csv",
        ],
    }
    with (OUTPUT / "team_8h_window_audit_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("\nG1")
    print(g1.to_string(index=False))
    print("\nWindow placement")
    print(placement.to_string(index=False))


if __name__ == "__main__":
    main()
