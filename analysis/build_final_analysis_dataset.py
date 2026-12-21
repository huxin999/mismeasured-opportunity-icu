"""Create the frozen primary analysis dataset."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def dist(x: pd.Series) -> dict[str, float]:
    x = x.astype(float)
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
    OUT.mkdir(parents=True, exist_ok=True)
    prelim = pd.read_parquet(
        DERIVED / "preliminary_record_complete_analysis_stay.parquet"
    )
    membership = pd.read_parquet(DERIVED / "final_cohort_membership.parquet")
    final_ids = membership.loc[
        membership["final_main_record_complete"], "stay_id"
    ]
    final = prelim.loc[prelim["stay_id"].isin(final_ids)].copy()
    severity = pd.read_parquet(
        DERIVED / "final_main_severity_covariates.parquet"
    )
    severity_cols = [
        "stay_id",
        "map_min",
        "hr_max",
        "rr_max",
        "spo2_min",
        "rass_min",
        "gcs_min",
        "fio2_min",
        "peep_max",
        "platelets_min",
        "bilirubin_max",
        "creatinine_max",
        "pao2_min",
        "lactate_max",
        "urine_output_24h",
        "vasoactive_any",
        "sofa_respiration",
        "sofa_coagulation",
        "sofa_liver",
        "sofa_cardiovascular",
        "sofa_cns",
        "sofa_renal",
        "sofa_total_approx",
    ]
    final = final.merge(
        severity[severity_cols],
        on="stay_id",
        how="left",
        validate="one_to_one",
    )
    final.to_parquet(DERIVED / "final_main_analysis_stay.parquet", index=False)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "FINAL_LOCKED_D01_D07",
        "n_stays": len(final),
        "team_eligible_days": int(final["team_eligible_days"].sum()),
        "primary_recorded_eligible_days": int(
            final["primary_recorded_eligible_days"].sum()
        ),
        "s1_days": int(final["n_S1_days"].sum()),
        "s2_days": int(final["n_S2_days"].sum()),
        "s3_days": int(final["n_S3_days"].sum()),
        "mro_days": dist(final["mro_days"]),
        "mro_ratio": dist(final["mro_ratio"]),
        "daooh30_acute": dist(final["daooh30_acute_system"]),
        "daooh90_acute": dist(final["daooh90_acute_system"]),
        "daooh90_index": dist(final["daooh90_index_only"]),
        "nursing_envelope_width90": dist(
            final["daooh90_nursing_envelope_width"]
        ),
        "admission_location_counts": {
            str(k): int(v)
            for k, v in final["admission_location"].value_counts(dropna=False).items()
        },
        "prior_snf_transfer_n": int(final["prior_snf_transfer"].sum()),
        "prior_hospitalizations_6mo_mean": float(
            final["prior_hospitalizations_6mo"].mean()
        ),
    }
    with (OUT / "final_main_analysis_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    pd.DataFrame(
        [{"variable": k, **v} for k, v in summary.items() if isinstance(v, dict) and "mean" in v]
    ).to_csv(
        OUT / "final_main_analysis_descriptives.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
