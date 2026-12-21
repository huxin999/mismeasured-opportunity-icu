"""Quantify the observable boundary of DAOOH30/DAOOH90 in MIMIC-IV v3.1.

This is an administrative feasibility audit, not the final analytic cohort.
It applies only age >=18, first ICU stay, and ICU stay >=48 hours. Clinical
activity contraindications and exposure-record completeness are intentionally
not applied here.

The audit compares:
1. index-admission-only days alive outside hospital;
2. days alive outside any observed in-system acute hospitalization.

MIMIC-IV does not provide a complete day-by-day timeline for stays in nursing
facilities, so this script does not claim to estimate a full nursing-facility
DAOOH outcome. It reports exposure to relevant discharge dispositions instead.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
OUTPUT = ROOT / "outputs" / "audit"
DERIVED = ROOT / "data" / "derived"


def merged_interval_length(intervals: list[tuple[pd.Timestamp, pd.Timestamp]]) -> float:
    if not intervals:
        return 0.0
    intervals = sorted((start, end) for start, end in intervals)
    intervals = [(a, b) for a, b in intervals if b > a]
    if not intervals:
        return 0.0
    total = 0.0
    cur_start, cur_end = intervals[0]
    for start, end in intervals[1:]:
        if start <= cur_end:
            cur_end = max(cur_end, end)
        else:
            total += (cur_end - cur_start).total_seconds() / 86400
            cur_start, cur_end = start, end
    total += (cur_end - cur_start).total_seconds() / 86400
    return total


def summarize(values: pd.Series, label: str, window: int) -> dict:
    v = values.astype(float)
    return {
        "window_days": window,
        "outcome": label,
        "n": int(v.notna().sum()),
        "mean": float(v.mean()),
        "sd": float(v.std(ddof=1)),
        "median": float(v.median()),
        "q1": float(v.quantile(0.25)),
        "q3": float(v.quantile(0.75)),
        "zero_days_n": int((v == 0).sum()),
        "zero_days_pct": float((v == 0).mean() * 100),
        "at_max_days_n": int((v == window).sum()),
        "at_max_days_pct": float((v == window).mean() * 100),
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    mimic = DEFAULT_MIMIC
    con = duckdb.connect()

    icu_path = (mimic / "icu" / "icustays.csv.gz").as_posix()
    adm_path = (mimic / "hosp" / "admissions.csv.gz").as_posix()
    pat_path = (mimic / "hosp" / "patients.csv.gz").as_posix()

    icu = con.execute(f"SELECT * FROM read_csv_auto('{icu_path}', header=true)").df()
    adm = con.execute(f"SELECT * FROM read_csv_auto('{adm_path}', header=true)").df()
    pats = con.execute(f"SELECT * FROM read_csv_auto('{pat_path}', header=true)").df()

    for col in ("intime", "outtime"):
        icu[col] = pd.to_datetime(icu[col])
    for col in ("admittime", "dischtime", "deathtime"):
        adm[col] = pd.to_datetime(adm[col])
    pats["dod"] = pd.to_datetime(pats["dod"])

    icu = icu.merge(
        pats[["subject_id", "anchor_age", "anchor_year", "dod"]],
        on="subject_id",
        how="left",
        validate="many_to_one",
    )
    icu = icu.merge(
        adm[
            [
                "subject_id",
                "hadm_id",
                "admittime",
                "dischtime",
                "deathtime",
                "discharge_location",
                "hospital_expire_flag",
            ]
        ],
        on=["subject_id", "hadm_id"],
        how="left",
        validate="many_to_one",
    )

    icu["age_at_icu"] = icu["anchor_age"] + icu["intime"].dt.year - icu["anchor_year"]
    icu = icu.sort_values(["subject_id", "intime", "stay_id"])
    icu["icu_order"] = icu.groupby("subject_id").cumcount() + 1
    icu["icu_hours"] = (icu["outtime"] - icu["intime"]).dt.total_seconds() / 3600
    icu["died_within_24h"] = (
        icu["deathtime"].notna()
        & (icu["deathtime"] >= icu["intime"])
        & (icu["deathtime"] <= icu["intime"] + pd.Timedelta(hours=24))
    )

    mask_adult = icu["age_at_icu"] >= 18
    mask_first = icu["icu_order"] == 1
    mask_48h = icu["icu_hours"] >= 48
    mask_survive24 = ~icu["died_within_24h"]

    funnel = pd.DataFrame(
        [
            {"step": "all_icu_stays", "n": len(icu)},
            {"step": "adult_age_ge_18", "n": int(mask_adult.sum())},
            {"step": "first_icu_stay", "n": int((mask_adult & mask_first).sum())},
            {
                "step": "first_icu_stay_ge_48h",
                "n": int((mask_adult & mask_first & mask_48h).sum()),
            },
            {
                "step": "administrative_audit_cohort",
                "n": int((mask_adult & mask_first & mask_48h & mask_survive24).sum()),
            },
        ]
    )
    funnel.to_csv(OUTPUT / "preliminary_cohort_funnel.csv", index=False, encoding="utf-8-sig")

    base = icu.loc[mask_adult & mask_first & mask_48h & mask_survive24].copy()
    DERIVED.mkdir(parents=True, exist_ok=True)
    base[
        [
            "stay_id",
            "subject_id",
            "hadm_id",
            "intime",
            "outtime",
            "age_at_icu",
        ]
    ].to_parquet(
        DERIVED / "mimic_admin_feasibility_cohort.parquet",
        index=False,
    )
    base["discharge_location"] = base["discharge_location"].fillna("MISSING")

    disposition = (
        base.groupby("discharge_location", dropna=False)
        .size()
        .reset_index(name="n")
        .sort_values("n", ascending=False)
    )
    disposition["pct"] = disposition["n"] / len(base) * 100
    disposition.to_csv(
        OUTPUT / "preliminary_discharge_dispositions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    adm_by_subject: dict[int, list[tuple[int, pd.Timestamp, pd.Timestamp]]] = {}
    for rec in adm[
        ["subject_id", "hadm_id", "admittime", "dischtime"]
    ].itertuples(index=False, name=None):
        sid, hadm_id, admittime, dischtime = rec
        adm_by_subject.setdefault(int(sid), []).append(
            (int(hadm_id), admittime, dischtime)
        )

    outcomes: list[dict] = []
    for row in base.itertuples(index=False):
        sid = int(row.subject_id)
        t0 = row.intime
        index_hadm = int(row.hadm_id)

        if pd.notna(row.deathtime):
            death_ts = row.deathtime
            death_precision = "timestamp"
        elif pd.notna(row.dod):
            death_ts = row.dod
            death_precision = "date_midnight"
        else:
            death_ts = pd.NaT
            death_precision = "none"

        later_all = [
            (hadm_id, admittime, dischtime)
            for hadm_id, admittime, dischtime in adm_by_subject.get(sid, [])
            if hadm_id != index_hadm
            and pd.notna(admittime)
            and pd.notna(dischtime)
        ]

        for window in (30, 90):
            nominal_end = t0 + pd.Timedelta(days=window)
            alive_end = nominal_end
            if pd.notna(death_ts) and death_ts < alive_end:
                alive_end = max(death_ts, t0)

            # Index admission occupancy starts exactly at ICU entry t0.
            index_end = row.dischtime
            if pd.notna(death_ts):
                index_end = min(index_end, death_ts) if pd.notna(index_end) else death_ts
            index_occupied = 0.0
            if pd.notna(index_end) and index_end > t0:
                clipped = min(index_end, alive_end)
                if clipped > t0:
                    index_occupied = (clipped - t0).total_seconds() / 86400

            intervals: list[tuple[pd.Timestamp, pd.Timestamp]] = []
            if index_occupied > 0:
                intervals.append((t0, min(index_end, alive_end)))
            later_count = 0
            for _, later_start, later_end in later_all:
                if t0 <= later_start < nominal_end:
                    later_count += 1
                if later_start < alive_end and later_end > t0:
                    start = max(later_start, t0)
                    end = min(later_end, alive_end)
                    if end > start:
                        intervals.append((start, end))
            system_occupied = merged_interval_length(intervals)

            alive_days_nominal = max((alive_end - t0).total_seconds() / 86400, 0.0)
            index_only = max(alive_days_nominal - index_occupied, 0.0)
            system_acute = max(alive_days_nominal - system_occupied, 0.0)

            outcomes.append(
                {
                    "stay_id": int(row.stay_id),
                    "subject_id": sid,
                    "window": window,
                    "index_only_days": index_only,
                    "system_acute_days": system_acute,
                    "later_admission_count_in_window": later_count,
                    "died_in_window": bool(pd.notna(death_ts) and death_ts < nominal_end),
                    "death_precision": death_precision,
                    "snf_or_rehab_discharge": row.discharge_location
                    in {
                        "SKILLED NURSING FACILITY",
                        "REHAB",
                        "CHRONIC/LONG TERM ACUTE CARE",
                    },
                }
            )

    out = pd.DataFrame(outcomes)
    if (out["system_acute_days"] > out["index_only_days"] + 1e-9).any():
        raise AssertionError(
            "Invalid outcome construction: system_acute_days exceeded index_only_days"
        )
    dist_rows = []
    for window in (30, 90):
        w = out[out["window"] == window]
        dist_rows.append(summarize(w["index_only_days"], "index_admission_only", window))
        dist_rows.append(
            summarize(w["system_acute_days"], "outside_observed_in_system_acute_hospital", window)
        )
    pd.DataFrame(dist_rows).to_csv(
        OUTPUT / "preliminary_daooh_observable_distributions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    difference_rows = []
    for window in (30, 90):
        w = out[out["window"] == window]
        diff = w["index_only_days"] - w["system_acute_days"]
        difference_rows.append(
            {
                "window_days": window,
                "n": len(diff),
                "mean_days_removed": float(diff.mean()),
                "sd": float(diff.std(ddof=1)),
                "median_days_removed": float(diff.median()),
                "q1": float(diff.quantile(0.25)),
                "q3": float(diff.quantile(0.75)),
                "positive_n": int((diff > 1e-9).sum()),
                "positive_pct": float((diff > 1e-9).mean() * 100),
            }
        )
    pd.DataFrame(difference_rows).to_csv(
        OUTPUT / "preliminary_daooh_index_vs_system_difference.csv",
        index=False,
        encoding="utf-8-sig",
    )

    readmission_summary = []
    for window in (30, 90):
        w = out[out["window"] == window]
        future_adm_event = w["later_admission_count_in_window"] > 0
        readmission_summary.append(
            {
                "window_days": window,
                "n_stays": len(w),
                "any_later_indexed_admission_n": int(future_adm_event.sum()),
                "any_later_indexed_admission_pct": float(future_adm_event.mean() * 100),
                "died_in_window_n": int(w["died_in_window"].sum()),
                "died_in_window_pct": float(w["died_in_window"].mean() * 100),
                "death_date_precision_n": int(
                    ((w["died_in_window"]) & (w["death_precision"] == "date_midnight")).sum()
                ),
                "snf_or_rehab_discharge_n": int(w["snf_or_rehab_discharge"].sum()),
                "snf_or_rehab_discharge_pct": float(w["snf_or_rehab_discharge"].mean() * 100),
            }
        )
    pd.DataFrame(readmission_summary).to_csv(
        OUTPUT / "preliminary_followup_feasibility.csv",
        index=False,
        encoding="utf-8-sig",
    )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "preliminary_cohort_n": int(len(base)),
        "note": (
            "Administrative feasibility cohort only: adults, first ICU stay, "
            "ICU stay >=48 hours, not dying within 24 hours. Clinical exclusions "
            "and activity-record completeness are not applied."
        ),
        "nursing_facility_timeline_available": False,
        "outputs": [
            "preliminary_cohort_funnel.csv",
            "preliminary_discharge_dispositions.csv",
            "preliminary_daooh_observable_distributions.csv",
            "preliminary_daooh_index_vs_system_difference.csv",
            "preliminary_followup_feasibility.csv",
        ],
    }
    with (OUTPUT / "outcome_observability_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

