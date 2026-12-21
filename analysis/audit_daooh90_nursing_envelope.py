"""Construct a recording-anchored partial-identification envelope for DAOOH.

The directly observable primary outcome is alive days outside any observed
in-system acute hospital. MIMIC-IV has no complete day-by-day nursing-facility
timeline, so nursing occupancy is represented as an envelope:

* upper bound: no days are spent in a nursing facility;
* lower bound: every alive day after a recorded discharge to skilled nursing,
  rehabilitation, or chronic/long-term acute care is treated as a facility day
  until the next observed in-system acute admission, death, or window end.

The envelope is conditional on facility occupancy being anchored by an observed
facility discharge. Facility stays never linked to a recorded discharge cannot
be bounded from MIMIC-IV alone.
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
DERIVED = ROOT / "data" / "derived"
OUTPUT = ROOT / "outputs" / "audit"

FACILITY_DISPOSITIONS = {
    "SKILLED NURSING FACILITY",
    "REHAB",
    "CHRONIC/LONG TERM ACUTE CARE",
}


def merged_interval_length(
    intervals: list[tuple[pd.Timestamp, pd.Timestamp]],
) -> float:
    clean = sorted(
        (start, end)
        for start, end in intervals
        if pd.notna(start) and pd.notna(end) and end > start
    )
    if not clean:
        return 0.0
    total = 0.0
    current_start, current_end = clean[0]
    for start, end in clean[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += (current_end - current_start).total_seconds() / 86400
            current_start, current_end = start, end
    total += (current_end - current_start).total_seconds() / 86400
    return total


def window_bounds(
    t0: pd.Timestamp,
    window_days: int,
    death_ts: pd.Timestamp | pd.NaT,
    admissions: list[tuple[int, pd.Timestamp, pd.Timestamp, str | None]],
    index_hadm_id: int,
) -> dict[str, float]:
    """Return acute-only and nursing-envelope bounds for one index ICU stay."""
    nominal_end = t0 + pd.Timedelta(days=window_days)
    alive_end = nominal_end
    if pd.notna(death_ts) and death_ts < alive_end:
        alive_end = max(death_ts, t0)
    alive_days = max((alive_end - t0).total_seconds() / 86400, 0.0)

    acute_intervals: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    sorted_admissions = sorted(admissions, key=lambda x: (x[1], x[2], x[0]))
    for hadm_id, admit, discharge, _ in sorted_admissions:
        if pd.isna(admit) or pd.isna(discharge):
            continue
        # Some MIMIC rows place ICU intime before the recorded hospital
        # admittime. The index acute interval is anchored at ICU entry, which is
        # the outcome origin and matches the existing observability audit.
        start = t0 if hadm_id == index_hadm_id else max(admit, t0)
        end = min(discharge, alive_end)
        if end > start:
            acute_intervals.append((start, end))
    acute_days = merged_interval_length(acute_intervals)
    upper = max(alive_days - acute_days, 0.0)

    facility_intervals: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for hadm_id, admit, discharge, location in sorted_admissions:
        if pd.isna(discharge) or str(location or "") not in FACILITY_DISPOSITIONS:
            continue
        if discharge < t0 or discharge >= alive_end:
            continue

        # The observed facility stay can only be bounded until the next
        # in-system acute admission. Without one, the maximal compatible
        # duration is death or window end.
        later_starts = [
            later_admit
            for later_hadm, later_admit, _, _ in sorted_admissions
            if later_hadm != hadm_id
            and pd.notna(later_admit)
            and later_admit > discharge
        ]
        facility_end = min(later_starts) if later_starts else alive_end
        facility_end = min(facility_end, alive_end)
        if facility_end > discharge:
            facility_intervals.append((discharge, facility_end))

    facility_days = merged_interval_length(facility_intervals)
    lower = max(upper - facility_days, 0.0)
    return {
        "alive_days": alive_days,
        "acute_days": acute_days,
        "nursing_forced_days": facility_days,
        "envelope_upper": upper,
        "envelope_lower": lower,
        "envelope_width": upper - lower,
    }


def summarize(values: pd.Series) -> dict[str, float]:
    x = values.astype(float)
    return {
        "mean": float(x.mean()),
        "sd": float(x.std(ddof=1)),
        "median": float(x.median()),
        "q1": float(x.quantile(0.25)),
        "q3": float(x.quantile(0.75)),
        "min": float(x.min()),
        "max": float(x.max()),
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    DERIVED.mkdir(parents=True, exist_ok=True)
    mimic = DEFAULT_MIMIC
    cohort_path = DERIVED / "mimic_admin_feasibility_cohort.parquet"
    if not cohort_path.exists():
        raise SystemExit(
            "Missing administrative feasibility cohort. "
            "Run analysis/audit_outcome_observability.py first."
        )

    con = duckdb.connect()
    cohort = con.execute(
        f"SELECT * FROM read_parquet('{cohort_path.as_posix()}')"
    ).df()
    admissions = con.execute(
        f"""
        SELECT subject_id, hadm_id, admittime, dischtime, deathtime,
               discharge_location
        FROM read_csv_auto(
            '{(mimic / 'hosp' / 'admissions.csv.gz').as_posix()}',
            header=true
        )
        """
    ).df()
    patients = con.execute(
        f"""
        SELECT subject_id, dod
        FROM read_csv_auto(
            '{(mimic / 'hosp' / 'patients.csv.gz').as_posix()}',
            header=true
        )
        """
    ).df()

    for col in ("admittime", "dischtime", "deathtime"):
        admissions[col] = pd.to_datetime(admissions[col])
    patients["dod"] = pd.to_datetime(patients["dod"])
    for col in ("intime", "outtime"):
        cohort[col] = pd.to_datetime(cohort[col])

    death_by_hadm = admissions.set_index("hadm_id")["deathtime"].to_dict()
    dod_by_subject = patients.set_index("subject_id")["dod"].to_dict()
    adm_by_subject: dict[int, list[tuple[int, pd.Timestamp, pd.Timestamp, str | None]]] = {}
    for row in admissions.itertuples(index=False):
        adm_by_subject.setdefault(int(row.subject_id), []).append(
            (
                int(row.hadm_id),
                row.admittime,
                row.dischtime,
                row.discharge_location,
            )
        )

    index_location = admissions.set_index("hadm_id")["discharge_location"].to_dict()
    rows = []
    for row in cohort.itertuples(index=False):
        hadm_id = int(row.hadm_id)
        subject_id = int(row.subject_id)
        death_hadm = death_by_hadm.get(hadm_id, pd.NaT)
        death_ts = (
            death_hadm
            if pd.notna(death_hadm)
            else dod_by_subject.get(subject_id, pd.NaT)
        )
        location = index_location.get(hadm_id)
        for window in (30, 90):
            bounds = window_bounds(
                row.intime,
                window,
                death_ts,
                adm_by_subject.get(subject_id, []),
                hadm_id,
            )
            rows.append(
                {
                    "stay_id": int(row.stay_id),
                    "subject_id": subject_id,
                    "hadm_id": hadm_id,
                    "window_days": window,
                    "index_discharge_location": location,
                    "index_facility_discharge": location in FACILITY_DISPOSITIONS,
                    **bounds,
                }
            )

    result = pd.DataFrame(rows).sort_values(["window_days", "stay_id"])
    assert not result.duplicated(["stay_id", "window_days"]).any()
    assert (result["envelope_lower"] <= result["envelope_upper"] + 1e-9).all()
    assert (result["envelope_width"] >= -1e-9).all()
    assert (result["envelope_upper"] <= result["alive_days"] + 1e-9).all()

    out_parquet = DERIVED / "mimic_daooh_nursing_envelope.parquet"
    result.to_parquet(out_parquet, index=False)

    summary_rows = []
    for window, group in result.groupby("window_days"):
        upper = summarize(group["envelope_upper"])
        lower = summarize(group["envelope_lower"])
        width = summarize(group["envelope_width"])
        summary_rows.append(
            {
                "window_days": int(window),
                "n": len(group),
                "lower_bound_mean": lower["mean"],
                "lower_bound_sd": lower["sd"],
                "lower_bound_median": lower["median"],
                "lower_bound_q1": lower["q1"],
                "lower_bound_q3": lower["q3"],
                "upper_bound_mean": upper["mean"],
                "upper_bound_sd": upper["sd"],
                "upper_bound_median": upper["median"],
                "upper_bound_q1": upper["q1"],
                "upper_bound_q3": upper["q3"],
                "mean_envelope_width": width["mean"],
                "median_envelope_width": width["median"],
                "width_q1": width["q1"],
                "width_q3": width["q3"],
                "width_max": width["max"],
                "positive_width_n": int((group["envelope_width"] > 0).sum()),
                "positive_width_pct": float(
                    (group["envelope_width"] > 0).mean() * 100
                ),
                "upper_zero_n": int((group["envelope_upper"] == 0).sum()),
                "lower_zero_n": int((group["envelope_lower"] == 0).sum()),
            }
        )
    summary = pd.DataFrame(summary_rows).sort_values("window_days")
    summary.to_csv(
        OUTPUT / "preliminary_daooh_nursing_envelope_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    categories = []
    for (window, facility), group in result.groupby(
        ["window_days", "index_facility_discharge"]
    ):
        categories.append(
            {
                "window_days": int(window),
                "index_facility_discharge": bool(facility),
                "n": len(group),
                "mean_lower_bound": float(group["envelope_lower"].mean()),
                "mean_upper_bound": float(group["envelope_upper"].mean()),
                "mean_envelope_width": float(group["envelope_width"].mean()),
                "positive_width_pct": float(
                    (group["envelope_width"] > 0).mean() * 100
                ),
            }
        )
    pd.DataFrame(categories).sort_values(
        ["window_days", "index_facility_discharge"]
    ).to_csv(
        OUTPUT / "preliminary_daooh_nursing_envelope_categories.csv",
        index=False,
        encoding="utf-8-sig",
    )

    existing = pd.read_csv(OUTPUT / "preliminary_daooh_observable_distributions.csv")
    observed_90 = existing.loc[
        (existing["window_days"] == 90)
        & (existing["outcome"] == "outside_observed_in_system_acute_hospital"),
        "mean",
    ].iloc[0]
    new_upper_90 = float(
        summary.loc[summary["window_days"] == 90, "upper_bound_mean"].iloc[0]
    )
    assert np.isclose(observed_90, new_upper_90, atol=1e-6)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_n": int(cohort["stay_id"].nunique()),
        "window_days": [30, 90],
        "primary_window": 90,
        "facility_dispositions": sorted(FACILITY_DISPOSITIONS),
        "upper_bound_definition": (
            "alive days outside any observed in-system acute hospitalization"
        ),
        "lower_bound_definition": (
            "upper bound minus every unknown alive day after a recorded facility "
            "discharge, continuing to the next observed in-system acute admission, "
            "death, or window end"
        ),
        "envelope_type": "recording-anchored partial-identification envelope",
        "external_facility_boundary": (
            "Nursing stays never linked to a recorded discharge cannot be bounded "
            "from MIMIC-IV alone."
        ),
        "assertions_passed": True,
        "outputs": [
            out_parquet.name,
            "preliminary_daooh_nursing_envelope_summary.csv",
            "preliminary_daooh_nursing_envelope_categories.csv",
        ],
    }
    with (OUTPUT / "preliminary_daooh_nursing_envelope_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
