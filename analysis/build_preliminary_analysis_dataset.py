"""Build the preliminary stay-level analysis dataset without freezing D07 rules."""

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
OUTPUT = ROOT / "outputs" / "analysis"


def distribution(values: pd.Series) -> dict[str, float]:
    x = values.astype(float)
    return {
        "n": int(x.notna().sum()),
        "mean": float(x.mean()),
        "sd": float(x.std(ddof=1)),
        "median": float(x.median()),
        "q1": float(x.quantile(0.25)),
        "q3": float(x.quantile(0.75)),
        "zero_n": int((x == 0).sum()),
        "zero_pct": float((x == 0).mean() * 100),
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads TO 12")

    # Stay-day states: S0 outside TEAM eligibility, S1 low recorded,
    # S2 eligible and unrecorded, S3 eligible and recorded out of bed.
    day_states = con.execute(
        f"""
        SELECT d.stay_id, d.icu_day, d.primary_recorded,
               d.max_level_primary, d.n_primary_records,
               COALESCE(t.B_4h_primary,false) AS team_eligible_day,
               CASE
                   WHEN NOT COALESCE(t.B_4h_primary,false) THEN 'S0'
                   WHEN NOT COALESCE(d.primary_recorded,false) THEN 'S2'
                   WHEN d.max_level_primary <= 2 THEN 'S1'
                   ELSE 'S3'
               END AS activity_state
        FROM read_parquet('{(DERIVED / 'mimic_activity_icu_days.parquet').as_posix()}') d
        LEFT JOIN read_parquet(
            '{(DERIVED / 'mimic_team_8h_window_day_flags.parquet').as_posix()}'
        ) t USING (stay_id, icu_day)
        WHERE d.stay_id IN (
            SELECT DISTINCT stay_id FROM read_parquet(
                '{(DERIVED / 'mimic_team_8h_eligibility_hourly.parquet').as_posix()}'
            )
        )
        """
    ).df()
    day_states.to_parquet(
        DERIVED / "preliminary_activity_state_days.parquet", index=False
    )

    state_counts = (
        day_states.groupby(["stay_id", "activity_state"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    for state in ("S0", "S1", "S2", "S3"):
        if state not in state_counts:
            state_counts[state] = 0
    state_counts = state_counts.rename(
        columns={s: f"n_{s}_days" for s in ("S0", "S1", "S2", "S3")}
    )

    eligible_summary = (
        day_states.loc[day_states["team_eligible_day"]]
        .groupby("stay_id")
        .agg(
            team_eligible_days=("icu_day", "size"),
            primary_recorded_eligible_days=("primary_recorded", "sum"),
        )
        .reset_index()
    )
    stay = eligible_summary.merge(state_counts, on="stay_id", how="left")
    for col in ("n_S0_days", "n_S1_days", "n_S2_days", "n_S3_days"):
        stay[col] = stay[col].fillna(0).astype(int)
    stay["primary_completeness"] = (
        stay["primary_recorded_eligible_days"] / stay["team_eligible_days"]
    )
    stay["record_complete_subgroup"] = stay["primary_completeness"] >= 0.40
    stay["mro_days"] = stay["n_S1_days"]
    stay["mro_ratio"] = stay["mro_days"] / stay["team_eligible_days"]

    cohort = pd.read_parquet(DERIVED / "mimic_admin_feasibility_cohort.parquet")
    stay = stay.merge(cohort, on="stay_id", how="left", validate="one_to_one")

    # DAOOH envelope provides the observable acute-system outcome and bounds.
    envelope = pd.read_parquet(DERIVED / "mimic_daooh_nursing_envelope.parquet")
    for window in (30, 90):
        w = envelope.loc[
            envelope["window_days"] == window,
            [
                "stay_id",
                "envelope_upper",
                "envelope_lower",
                "envelope_width",
                "alive_days",
                "acute_days",
                "nursing_forced_days",
            ],
        ].rename(
            columns={
                "envelope_upper": f"daooh{window}_acute_system",
                "envelope_lower": f"daooh{window}_nursing_lower",
                "envelope_width": f"daooh{window}_nursing_envelope_width",
                "alive_days": f"alive_days_{window}",
                "acute_days": f"acute_days_{window}",
                "nursing_forced_days": f"forced_nursing_days_{window}",
            }
        )
        stay = stay.merge(w, on="stay_id", how="left", validate="one_to_one")

    # Index-admission-only, mortality, readmission and non-home disposition.
    admissions = con.execute(
        f"""
        SELECT subject_id, hadm_id, admittime, dischtime, deathtime,
               discharge_location
        FROM read_csv_auto(
            '{(DEFAULT_MIMIC / 'hosp' / 'admissions.csv.gz').as_posix()}',
            header=true
        )
        """
    ).df()
    patients = con.execute(
        f"""
        SELECT subject_id, dod
        FROM read_csv_auto(
            '{(DEFAULT_MIMIC / 'hosp' / 'patients.csv.gz').as_posix()}',
            header=true
        )
        """
    ).df()
    for col in ("admittime", "dischtime", "deathtime"):
        admissions[col] = pd.to_datetime(admissions[col])
    patients["dod"] = pd.to_datetime(patients["dod"])
    for col in ("intime", "outtime"):
        stay[col] = pd.to_datetime(stay[col])

    adm_index = admissions.set_index("hadm_id")
    dod = patients.set_index("subject_id")["dod"].to_dict()
    by_subject: dict[int, list[tuple[int, pd.Timestamp, pd.Timestamp, str | None]]] = {}
    for row in admissions.itertuples(index=False):
        by_subject.setdefault(int(row.subject_id), []).append(
            (
                int(row.hadm_id),
                row.admittime,
                row.dischtime,
                row.discharge_location,
            )
        )

    index_only_30 = []
    index_only_90 = []
    died30 = []
    died90 = []
    readmit30 = []
    nonhome = []
    for row in stay.itertuples(index=False):
        idx = adm_index.loc[int(row.hadm_id)]
        death_ts = idx.deathtime
        if pd.isna(death_ts):
            death_ts = dod.get(int(row.subject_id), pd.NaT)
        t0 = row.intime
        location = idx.discharge_location
        nonhome.append(location not in {"HOME", "HOME HEALTH CARE"})
        for window, store in ((30, index_only_30), (90, index_only_90)):
            end = t0 + pd.Timedelta(days=window)
            alive_end = end
            if pd.notna(death_ts) and death_ts < alive_end:
                alive_end = max(death_ts, t0)
            index_end = idx.dischtime
            if pd.notna(death_ts):
                index_end = min(index_end, death_ts)
            acute_index = max(
                (min(index_end, alive_end) - t0).total_seconds() / 86400, 0
            )
            alive = max((alive_end - t0).total_seconds() / 86400, 0)
            store.append(max(alive - acute_index, 0))
            if window == 30:
                died30.append(bool(pd.notna(death_ts) and death_ts < end))
                readmit30.append(
                    any(
                        hadm != int(row.hadm_id)
                        and t0 <= admit < end
                        for hadm, admit, _, _ in by_subject.get(int(row.subject_id), [])
                    )
                )
            else:
                died90.append(bool(pd.notna(death_ts) and death_ts < end))
    stay["daooh30_index_only"] = index_only_30
    stay["daooh90_index_only"] = index_only_90
    stay["died30"] = died30
    stay["died90"] = died90
    stay["readmitted30"] = readmit30
    stay["discharge_nonhome"] = nonhome

    # Attach availability indicators; no D07 imputation or exclusion is applied.
    availability = pd.read_parquet(
        DERIVED / "first_day_covariate_availability.parquet"
    )
    stay = stay.merge(
        availability,
        on="stay_id",
        how="left",
        validate="one_to_one",
        suffixes=("", "_availability"),
    )
    d07_proxies = pd.read_parquet(DERIVED / "d07_functional_proxies.parquet")
    stay = stay.merge(
        d07_proxies[
            [
                "stay_id",
                "admission_location",
                "prior_snf_transfer",
                "prior_hospitalizations_6mo",
                "braden_activity_first_day_min",
                "braden_activity_first_day_mean",
                "charlson_index",
            ]
        ],
        on="stay_id",
        how="left",
        validate="one_to_one",
    )

    out_path = DERIVED / "preliminary_record_complete_analysis_stay.parquet"
    stay.to_parquet(out_path, index=False)

    subgroup = stay.loc[stay["record_complete_subgroup"]].copy()
    state_totals = {
        state: int(day_states.loc[
            day_states["stay_id"].isin(subgroup["stay_id"]),
            "activity_state",
        ].eq(state).sum())
        for state in ("S0", "S1", "S2", "S3")
    }
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cohort_status": "preliminary_unfrozen_pending_D07_and_clinical_exclusions",
        "full_team_eligible_stays": len(stay),
        "record_complete_subgroup_stays": len(subgroup),
        "state_day_counts_subgroup": state_totals,
        "mro_days": distribution(subgroup["mro_days"]),
        "mro_ratio": distribution(subgroup["mro_ratio"]),
        "daooh30_acute_system": distribution(subgroup["daooh30_acute_system"]),
        "daooh90_acute_system": distribution(subgroup["daooh90_acute_system"]),
        "daooh90_index_only": distribution(subgroup["daooh90_index_only"]),
        "daooh90_nursing_width": distribution(
            subgroup["daooh90_nursing_envelope_width"]
        ),
        "died30_n": int(subgroup["died30"].sum()),
        "died90_n": int(subgroup["died90"].sum()),
        "readmitted30_n": int(subgroup["readmitted30"].sum()),
        "discharge_nonhome_n": int(subgroup["discharge_nonhome"].sum()),
    }
    with (OUTPUT / "preliminary_analysis_dataset_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    # Compact descriptive CSV.
    rows = []
    for name, values in (
        ("mro_days", subgroup["mro_days"]),
        ("mro_ratio", subgroup["mro_ratio"]),
        ("daooh30_acute_system", subgroup["daooh30_acute_system"]),
        ("daooh90_acute_system", subgroup["daooh90_acute_system"]),
        ("daooh90_index_only", subgroup["daooh90_index_only"]),
        ("daooh90_nursing_width", subgroup["daooh90_nursing_envelope_width"]),
    ):
        d = distribution(values)
        rows.append({"variable": name, **d})
    pd.DataFrame(rows).to_csv(
        OUTPUT / "preliminary_analysis_descriptives.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
