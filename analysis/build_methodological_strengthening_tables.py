"""Build aggregate manuscript tables for the post hoc strengthening analyses."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs" / "analysis" / "methodological_strengthening_summary.json"
OUT = ROOT / "outputs" / "tables"


def main() -> None:
    s = json.loads(SOURCE.read_text(encoding="utf-8"))
    rows = []
    for domain, source, labels in (
        (
            "Artificial-censoring support",
            s["weight_stability"]["scenarios"],
            [
                ("unstabilized_1_99", "Unstabilized 1st/99th percentile"),
                ("unstabilized_2.5_97.5", "Unstabilized 2.5th/97.5th percentile"),
                ("unstabilized_5_95", "Unstabilized 5th/95th percentile"),
                ("unstabilized_cap_20", "Unstabilized upper cap 20"),
                ("unstabilized_cap_10", "Unstabilized upper cap 10"),
                ("stabilized_raw", "Stabilized raw"),
                ("stabilized_1_99", "Stabilized 1st/99th percentile"),
            ],
        ),
        (
            "Selection support",
            s["selection_weights"]["scenarios"],
            [
                ("stabilized_1_99", "Selection 1st/99th percentile"),
                ("stabilized_2.5_97.5", "Selection 2.5th/97.5th percentile"),
                ("stabilized_5_95", "Selection 5th/95th percentile"),
                ("cap_3.0", "Selection upper cap 3.0"),
                ("cap_2.0", "Selection upper cap 2.0"),
                ("cap_1.5", "Selection upper cap 1.5"),
            ],
        ),
    ):
        for key, label in labels:
            d = source[key]
            rows.append(
                {
                    "domain": domain,
                    "scenario": label,
                    "estimate_days": d["estimate_days"],
                    "cluster_ci_low": d["cluster_ci_low"],
                    "cluster_ci_high": d["cluster_ci_high"],
                    "effective_n": d["strategy_a_effective_n"],
                    "maximum_weight": d["max_weight"],
                }
            )
    for domain, key, label in (
        (
            "Clone-group overlap",
            "clone_membership_overlap_diagnostic",
            "Clone membership overlap diagnostic",
        ),
    ):
        d = s["weight_stability"][key]
        rows.append(
            {
                "domain": domain,
                "scenario": label,
                "estimate_days": d["estimate_days"],
                "cluster_ci_low": d["cluster_ci_low"],
                "cluster_ci_high": d["cluster_ci_high"],
                "effective_n": d["strategy_a_effective_n"],
                "maximum_weight": d["max_weight"],
            }
        )
    d = s["selection_weights"]["selected_overlap_weight_diagnostic"]
    rows.append(
        {
            "domain": "Selection overlap",
            "scenario": "Selected-record overlap diagnostic",
            "estimate_days": d["estimate_days"],
            "cluster_ci_low": d["cluster_ci_low"],
            "cluster_ci_high": d["cluster_ci_high"],
            "effective_n": d["strategy_a_effective_n"],
            "maximum_weight": d["max_weight"],
        }
    )
    pd.DataFrame(rows).to_csv(
        OUT / "table5_weight_stability_and_support.csv",
        index=False,
        encoding="utf-8-sig",
    )

    missing = s["missing_records"]
    sofa = s["refined_sofa"]
    care = s["care_trajectory"]["models"]
    bias = s["structured_marker_bias"]
    rows2 = [
        {
            "domain": "Missing records",
            "analysis": "Full-cohort candidate days",
            "result": missing["full_candidate_days"],
            "uncertainty_or_bounds": (
                f"{missing['recorded_days']} recorded; {missing['missing_record_days']} missing"
            ),
        },
        {
            "domain": "Missing records",
            "analysis": "MAR-imputed full-cohort MRO",
            "result": missing["mar_multiple_imputation_bernoulli_500"]["mean_full_mro_fraction"],
            "uncertainty_or_bounds": (
                f"{missing['mar_multiple_imputation_bernoulli_500']['mro_interval_2.5']}-"
                f"{missing['mar_multiple_imputation_bernoulli_500']['mro_interval_97.5']}"
            ),
        },
        {
            "domain": "Missing records",
            "analysis": "Worst-case full-cohort MRO bounds",
            "result": "0.462-0.950",
            "uncertainty_or_bounds": "All missing as S3 or S1",
        },
        {
            "domain": "SOFA",
            "analysis": "Current approximate SOFA",
            "result": sofa["current_approximate_sofa"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{sofa['current_approximate_sofa']['cluster_ci_low']}-"
                f"{sofa['current_approximate_sofa']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "SOFA",
            "analysis": "Component SOFA, median fill and flags",
            "result": sofa["component_sofa_median_fill_with_missing_flags"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{sofa['component_sofa_median_fill_with_missing_flags']['cluster_ci_low']}-"
                f"{sofa['component_sofa_median_fill_with_missing_flags']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "SOFA",
            "analysis": "Component SOFA, complete records",
            "result": sofa["component_sofa_complete_records_only"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{sofa['component_sofa_complete_records_only']['cluster_ci_low']}-"
                f"{sofa['component_sofa_complete_records_only']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "Post-baseline stress",
            "analysis": "Care intensity",
            "result": care["care_intensity"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{care['care_intensity']['cluster_ci_low']}-"
                f"{care['care_intensity']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "Post-baseline stress",
            "analysis": "Clinical trajectory",
            "result": care["clinical_trajectory"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{care['clinical_trajectory']['cluster_ci_low']}-"
                f"{care['clinical_trajectory']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "Post-baseline stress",
            "analysis": "Combined care and trajectory",
            "result": care["combined_care_and_trajectory"]["estimate_days"],
            "uncertainty_or_bounds": (
                f"{care['combined_care_and_trajectory']['cluster_ci_low']}-"
                f"{care['combined_care_and_trajectory']['cluster_ci_high']}"
            ),
        },
        {
            "domain": "Structured-marker scenario",
            "analysis": "Direct marker discordance reclassified",
            "result": (
                bias["direct_marker_discordant_S1_days"] / 3336
            ),
            "uncertainty_or_bounds": "Corrected MRO 0.777",
        },
        {
            "domain": "Structured-marker scenario",
            "analysis": "Broader marker discordance reclassified",
            "result": (
                bias["broader_marker_discordant_S1_days"] / 3336
            ),
            "uncertainty_or_bounds": "Corrected MRO 0.722",
        },
    ]
    pd.DataFrame(rows2).to_csv(
        OUT / "table6_missing_sofa_trajectory_and_marker_bias.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(OUT / "table5_weight_stability_and_support.csv")
    print(OUT / "table6_missing_sofa_trajectory_and_marker_bias.csv")


if __name__ == "__main__":
    main()
