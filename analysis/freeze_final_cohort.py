"""Freeze the final cohort hierarchy after locked D01-D07 decisions."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    admin = pd.read_parquet(DERIVED / "mimic_admin_feasibility_cohort.parquet")
    exclusions = pd.read_parquet(
        DERIVED / "final_cohort_structured_exclusion_flags.parquet"
    )
    team = pd.read_parquet(DERIVED / "g1_record_complete_subgroup.parquet")
    proxies = pd.read_parquet(DERIVED / "d07_functional_proxies.parquet")

    cohort = admin.merge(
        exclusions,
        on="stay_id",
        how="left",
        validate="one_to_one",
    )
    # The activity-missing >80% rule cannot precede G1: doing so removes the
    # same documentation sparsity that the G1 gate is designed to quantify and
    # mechanically drives G1 toward 100%. Apply clinical/long-term-immobility
    # exclusions first, evaluate G1, then apply the locked record-complete
    # subgroup downgrade.
    cohort["after_clinical_exclusions"] = ~(
        cohort["longterm_immobility_proxy"].fillna(False)
        | cohort["absolute_contraindication_high_specificity"].fillna(False)
    )
    team_cols = team[
        [
            "stay_id",
            "eligible_days",
            "primary_recorded_days",
            "primary_completeness",
            "record_complete_subgroup",
        ]
    ].rename(
        columns={
            "eligible_days": "team_eligible_days",
            "primary_recorded_days": "team_recorded_days",
        }
    )
    cohort = cohort.merge(
        team_cols,
        on="stay_id",
        how="left",
        validate="one_to_one",
    )
    cohort["has_team_eligible_day"] = cohort["team_eligible_days"].notna()
    cohort["final_team_eligible"] = (
        cohort["after_clinical_exclusions"]
        & cohort["has_team_eligible_day"]
    )
    cohort["final_main_record_complete"] = (
        cohort["final_team_eligible"]
        & cohort["record_complete_subgroup"].fillna(False)
    )
    cohort = cohort.merge(
        proxies[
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
    cohort.to_parquet(DERIVED / "final_cohort_membership.parquet", index=False)

    after = cohort.loc[cohort["after_clinical_exclusions"]]
    final_team = cohort.loc[cohort["final_team_eligible"]]
    final_main = cohort.loc[cohort["final_main_record_complete"]]
    after_activity_sensitivity = final_team.loc[
        ~final_team["activity_missing_over_80pct"].fillna(False)
    ]
    eligible_days = int(final_team["team_eligible_days"].sum())
    recorded_days = int(final_team["team_recorded_days"].sum())
    summary = pd.DataFrame(
        [
            {
                "stage": "administrative_feasibility_frame",
                "n_stays": len(cohort),
            },
            {
                "stage": "after_high_specificity_clinical_exclusions",
                "n_stays": len(after),
            },
            {
                "stage": "final_team_eligible",
                "n_stays": len(final_team),
            },
            {
                "stage": "final_main_record_complete_subgroup",
                "n_stays": len(final_main),
            },
            {
                "stage": "sensitivity_excluding_activity_missing_over_80pct_after_gate",
                "n_stays": len(after_activity_sensitivity),
            },
        ]
    )
    summary.to_csv(
        OUT / "final_cohort_funnel.csv",
        index=False,
        encoding="utf-8-sig",
    )

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "frozen": True,
        "locked_decisions": "D01-D07",
        "administrative_stays": len(cohort),
        "after_clinical_exclusions_stays": len(after),
        "final_team_eligible_stays": len(final_team),
        "final_main_record_complete_stays": len(final_main),
        "final_main_share_of_final_team_eligible_pct": len(final_main)
        / len(final_team)
        * 100,
        "final_main_share_of_administrative_frame_pct": len(final_main)
        / len(cohort)
        * 100,
        "final_team_eligible_days": eligible_days,
        "final_team_recorded_days": recorded_days,
        "final_full_g1_pct": recorded_days / eligible_days * 100,
        "activity_missing80_postgate_sensitivity_stays": len(
            after_activity_sensitivity
        ),
        "assertions_passed": True,
    }
    assert not cohort["stay_id"].duplicated().any()
    assert (
        cohort.loc[cohort["final_main_record_complete"], "final_team_eligible"]
        .all()
    )
    assert (
        cohort.loc[cohort["final_team_eligible"], "after_clinical_exclusions"]
        .all()
    )
    with (OUT / "final_cohort_freeze_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
