"""Generate publication baseline table for the frozen main cohort."""

from __future__ import annotations

from pathlib import Path
import json

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "tables"
AN = ROOT / "outputs" / "analysis"


def mean_sd_ci_text(x: pd.Series) -> str:
    x = x.dropna().astype(float)
    return f"{x.mean():.1f} ({x.std(ddof=1):.1f})"


def median_iqr_text(x: pd.Series) -> str:
    x = x.dropna().astype(float)
    return f"{x.median():.1f} ({x.quantile(.25):.1f}–{x.quantile(.75):.1f})"


def count_pct_text(mask: pd.Series) -> str:
    n = int(mask.sum())
    return f"{n} ({n / len(mask) * 100:.1f}%)"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    d["mro_group"] = d["mro_days"].astype(int).clip(upper=2)
    groups = [
        ("Overall", d),
        ("MRO 0 days", d.loc[d["mro_group"] == 0]),
        ("MRO 1 day", d.loc[d["mro_group"] == 1]),
        ("MRO ≥2 days", d.loc[d["mro_group"] == 2]),
    ]

    rows = []
    for name, age_fn in (
        ("Age, years, mean (SD)", lambda x: mean_sd_ci_text(x["age_at_icu"])),
        (
            "Male sex, n (%)",
            lambda x: count_pct_text(x["gender"].str.upper().eq("M")),
        ),
        (
            "Transfer from SNF, n (%)",
            lambda x: count_pct_text(x["prior_snf_transfer"].fillna(False)),
        ),
        (
            "Prior hospitalizations in 6 months, mean (SD)",
            lambda x: mean_sd_ci_text(x["prior_hospitalizations_6mo"]),
        ),
        (
            "Charlson index, median (IQR)",
            lambda x: median_iqr_text(x["charlson_index"]),
        ),
        (
            "Braden Activity, median (IQR)",
            lambda x: median_iqr_text(x["braden_activity_first_day_min"]),
        ),
        (
            "SOFA total, mean (SD)",
            lambda x: mean_sd_ci_text(x["sofa_total_approx"]),
        ),
        ("RASS minimum", lambda x: median_iqr_text(x["rass_min"])),
        ("Lactate maximum", lambda x: median_iqr_text(x["lactate_max"])),
        (
            "Vasoactive infusion, n (%)",
            lambda x: count_pct_text(x["vasoactive_any"].fillna(False)),
        ),
        (
            "Invasive ventilation day 1, n (%)",
            lambda x: count_pct_text(
                x["invasive_ventilation_available"].fillna(False)
            ),
        ),
    ):
        rows.append(
            {
                "characteristic": name,
                **{label: age_fn(frame) for label, frame in groups},
            }
        )
    table = pd.DataFrame(rows)
    table.to_csv(
        OUT / "table1_baseline_by_mro_category.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(table.to_string(index=False))

    model = json.loads(
        (ROOT / "outputs" / "analysis" / "preliminary_target_trial_model_results.json").read_text(
            encoding="utf-8"
        )
    )
    bootstrap = json.loads(
        (ROOT / "outputs" / "analysis" / "core_model_bootstrap_summary.json").read_text(
            encoding="utf-8"
        )
    )
    sequential = json.loads(
        (ROOT / "outputs" / "analysis" / "sequential_trial_corroboration.json").read_text(
            encoding="utf-8"
        )
    )
    linear_ci = bootstrap["linear_ccw"]["ci_95"]
    two_part = bootstrap["two_part"]
    sequential_ci = bootstrap["sequential_trial_corroboration"]
    results = pd.DataFrame(
        [
            {
                "section": "primary",
                "analysis": "CCW weighted linear difference",
                "estimate": model["linear_ccw_strategy_a_minus_b_days"],
                "ci_low": linear_ci[0],
                "ci_high": linear_ci[1],
                "metric": "days",
                "status": "fixed-weight stay-cluster bootstrap",
            },
            {
                "section": "primary",
                "analysis": "Two-part standardized difference",
                "estimate": two_part["point_difference_days"],
                "ci_low": two_part["difference_ci_95"][0],
                "ci_high": two_part["difference_ci_95"][1],
                "metric": "days",
                "status": "models refitted within each bootstrap resample",
            },
            {
                "section": "decomposition",
                "analysis": "Nonzero-outcome prevalence component",
                "estimate": two_part[
                    "point_nonzero_prevalence_component_days"
                ],
                "ci_low": two_part[
                    "nonzero_prevalence_component_ci_95"
                ][0],
                "ci_high": two_part[
                    "nonzero_prevalence_component_ci_95"
                ][1],
                "metric": "days",
                "status": "two-part component",
            },
            {
                "section": "decomposition",
                "analysis": "Conditional positive-day intensity component",
                "estimate": two_part[
                    "point_conditional_intensity_component_days"
                ],
                "ci_low": two_part[
                    "conditional_intensity_component_ci_95"
                ][0],
                "ci_high": two_part[
                    "conditional_intensity_component_ci_95"
                ][1],
                "metric": "days",
                "status": "two-part component",
            },
            {
                "section": "corroboration",
                "analysis": "Sequential-trial standardized risk, strategy A",
                "estimate": sequential_ci[
                    "point_strategy_a_standardized_risk"
                ],
                "ci_low": sequential_ci["strategy_a_risk_ci_95"][0],
                "ci_high": sequential_ci["strategy_a_risk_ci_95"][1],
                "metric": "risk",
                "status": "person-time weighted",
            },
            {
                "section": "corroboration",
                "analysis": "Sequential-trial standardized risk, strategy B",
                "estimate": sequential_ci[
                    "point_strategy_b_standardized_risk"
                ],
                "ci_low": sequential_ci["strategy_b_risk_ci_95"][0],
                "ci_high": sequential_ci["strategy_b_risk_ci_95"][1],
                "metric": "risk",
                "status": "person-time weighted",
            },
            {
                "section": "corroboration",
                "analysis": "Sequential-trial risk difference",
                "estimate": sequential_ci["point_risk_difference"],
                "ci_low": sequential_ci["risk_difference_ci_95"][0],
                "ci_high": sequential_ci["risk_difference_ci_95"][1],
                "metric": "proportion",
                "status": "person-time weighted",
            },
            {
                "section": "corroboration",
                "analysis": "Sequential-trial risk ratio",
                "estimate": sequential_ci["point_risk_ratio"],
                "ci_low": sequential_ci["risk_ratio_ci_95"][0],
                "ci_high": sequential_ci["risk_ratio_ci_95"][1],
                "metric": "ratio",
                "status": "person-time weighted",
            },
        ]
    )
    results.to_csv(
        OUT / "table2_core_results.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(results.to_string(index=False))

    alt = pd.read_csv(AN / "alternative_rule_model_estimates.csv")
    negative = pd.read_csv(AN / "negative_control_results.csv")
    dose = pd.read_csv(AN / "dose_response_categorical_coefficients.csv")
    time_sens = json.loads(
        (AN / "time_varying_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    care_sens = json.loads(
        (AN / "care_intensity_adjusted_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    temporal_sens = json.loads(
        (AN / "temporal_consistency_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    grace_sens = json.loads(
        (AN / "grace_period_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )
    selection_sens = json.loads(
        (AN / "record_completeness_selection_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )
    label_map = {
        "S2a_1h_upper": "S2a: one eligible hour (opportunity upper bound)",
        "S2b_8h_lower": "S2b: eight consecutive eligible hours (lower bound)",
        "S2c_4h_midpoint": "S2c: cross-bin four-hour midpoint rule",
        "S6_reliable_levels": "S6: JH-HLM levels 3, 4, 7 and 8 only",
    }
    sensitivity_rows = []
    for _, row in alt.iterrows():
        sensitivity_rows.append(
            {
                "domain": "Exposure-definition gradient",
                "analysis": label_map[row["label"]],
                "estimate": row["linear_difference_days"],
                "ci_low": row["model_ci_low"],
                "ci_high": row["model_ci_high"],
                "unit": "days",
                "note": (
                    "Sparse surviving clones and rank-deficiency diagnostic"
                    if row["label"] == "S2b_8h_lower"
                    else "Alternative exposure definition"
                ),
            }
        )
    negative_labels = {
        "turning_missed_days": "Missed turning-days negative control",
        "oral_care_missed_days": "Missed oral-care negative control",
    }
    for _, row in negative.loc[
        negative["negative_control_exposure"].isin(negative_labels)
    ].iterrows():
        sensitivity_rows.append(
            {
                "domain": "Negative control",
                "analysis": negative_labels[row["negative_control_exposure"]],
                "estimate": row["coefficient_days"],
                "ci_low": row["ci_low"],
                "ci_high": row["ci_high"],
                "unit": "days",
                "note": (
                    "Unexpected inverse direction; specificity not cleanly met"
                    if row["negative_control_exposure"]
                    == "turning_missed_days"
                    else "Null association"
                ),
            }
        )
    dose_labels = {
        1: "One MRO-day versus zero",
        2: "Two MRO-days versus zero",
        3: "Three or more MRO-days versus zero",
    }
    for _, row in dose.iterrows():
        category = int(row["mro_category"])
        if category == 0:
            continue
        sensitivity_rows.append(
            {
                "domain": "Categorical MRO support",
                "analysis": dose_labels[category],
                "estimate": row["difference_vs_0_days"],
                "ci_low": row["ci_low"],
                "ci_high": row["ci_high"],
                "unit": "days",
                "note": "Discrete support; flexible spline not identified",
            }
        )
    sensitivity_rows.extend(
        [
            {
                "domain": "Measurement boundary",
                "analysis": "Nursing-facility partial-identification envelope width",
                "estimate": 25.49,
                "ci_low": None,
                "ci_high": None,
                "unit": "days",
                "note": "Recording-anchored mean width",
            },
            {
                "domain": "Re-admission rule",
                "analysis": "Stays affected by later in-system admissions",
                "estimate": 22.51,
                "ci_low": None,
                "ci_high": None,
                "unit": "percent",
                "note": "Mean difference between dual outcomes: 2.02 days",
            },
        ]
    )
    for key, label, note in (
        (
            "time_varying_sedation",
            "Post hoc time-varying adherence model: prior-day sedation",
            "Effective Strategy-A n=140.5; max |SMD|=0.165",
        ),
        (
            "time_varying_sedation_documentation",
            "Post hoc time-varying adherence model: prior-day sedation and documentation",
            "Effective Strategy-A n=139.3; max |SMD|=0.165",
        ),
    ):
        sensitivity_rows.append(
            {
                "domain": "Post hoc adherence sensitivity",
                "analysis": label,
                "estimate": time_sens[key]["linear_difference_days"],
                "ci_low": time_sens[key]["model_cluster_ci_low"],
                "ci_high": time_sens[key]["model_cluster_ci_high"],
                "unit": "days",
                "note": note,
            }
        )
    sensitivity_rows.append(
        {
            "domain": "Care-intensity diagnostic",
            "analysis": "Additional adjustment for turning and oral-care documentation",
            "estimate": care_sens["care_documentation_intensity"][
                "estimate_days"
            ],
            "ci_low": care_sens["care_documentation_intensity"][
                "cluster_ci_low"
            ],
            "ci_high": care_sens["care_documentation_intensity"][
                "cluster_ci_high"
            ],
            "unit": "days",
            "note": "Post-baseline proxy; estimate attenuated but remained positive",
        }
    )
    for key, label in (
        ("earlier_eras_2008_2013", "Earlier calendar eras, 2008–2013"),
        ("later_eras_2014_2022", "Later calendar eras, 2014–2022"),
    ):
        sensitivity_rows.append(
            {
                "domain": "Within-database temporal consistency",
                "analysis": label,
                "estimate": temporal_sens[key]["estimate_days"],
                "ci_low": temporal_sens[key]["cluster_ci_low"],
                "ci_high": temporal_sens[key]["cluster_ci_high"],
                "unit": "days",
                "note": (
                    f"Strategy-A surviving clones n="
                    f"{temporal_sens[key]['strategy_a_surviving_clones']}; "
                    "not external validation"
                ),
            }
        )
    sensitivity_rows.extend(
        [
            {
                "domain": "Alternative sustained strategy",
                "analysis": "One-day grace period between out-of-bed successes",
                "estimate": grace_sens["linear_difference_days"],
                "ci_low": grace_sens["bootstrap_ci_low"],
                "ci_high": grace_sens["bootstrap_ci_high"],
                "unit": "days",
                "note": (
                    "Different estimand; effective Strategy-A n="
                    f"{grace_sens['strategy_a_weighted_effective_n']:.1f}"
                ),
            },
            {
                "domain": "Record-completeness selection",
                "analysis": "Standardized toward all TEAM-eligible stays",
                "estimate": selection_sens["linear_difference_days"],
                "ci_low": selection_sens["model_cluster_ci_low"],
                "ci_high": selection_sens["model_cluster_ci_high"],
                "unit": "days",
                "note": (
                    "Low combined effective Strategy-A n="
                    f"{selection_sens['strategy_a_weighted_effective_n']:.1f}"
                ),
            },
        ]
    )
    sensitivity = pd.DataFrame(sensitivity_rows)
    sensitivity.to_csv(
        OUT / "table3_sensitivity_analyses.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(sensitivity.to_string(index=False))


if __name__ == "__main__":
    main()
