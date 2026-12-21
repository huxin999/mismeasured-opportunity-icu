"""Build Figure 3 and Figure 4 from current frozen-cohort analyses."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "figures" / "publication"
AN = ROOT / "outputs" / "analysis"


def forest(ax, labels, estimates, lows, highs, xlabel, title):
    y = np.arange(len(labels))[::-1]
    ax.errorbar(
        estimates,
        y,
        xerr=[np.asarray(estimates) - lows, np.asarray(highs) - estimates],
        fmt="o",
        color="#24557A",
        ecolor="#24557A",
        capsize=3,
    )
    ax.axvline(0, color="#6B7280", linewidth=1, linestyle="--")
    ax.set_yticks(y, labels)
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    core = json.loads(
        (AN / "preliminary_target_trial_model_results.json").read_text(
            encoding="utf-8"
        )
    )
    boot = json.loads(
        (AN / "core_model_bootstrap_summary.json").read_text(encoding="utf-8")
    )
    alt = pd.read_csv(AN / "alternative_rule_model_estimates.csv")

    labels = ["Primary 4 h", "S2a 1 h", "S2b 8 h", "S2c midpoint", "S6 reliable"]
    estimates = [
        core["linear_ccw_strategy_a_minus_b_days"],
        *alt.set_index("label").loc[
            ["S2a_1h_upper", "S2b_8h_lower", "S2c_4h_midpoint", "S6_reliable_levels"],
            "linear_difference_days",
        ].tolist(),
    ]
    lows = [
        boot["percentile_ci_2_5"],
        *alt.set_index("label").loc[
            ["S2a_1h_upper", "S2b_8h_lower", "S2c_4h_midpoint", "S6_reliable_levels"],
            "model_ci_low",
        ].tolist(),
    ]
    highs = [
        boot["percentile_ci_97_5"],
        *alt.set_index("label").loc[
            ["S2a_1h_upper", "S2b_8h_lower", "S2c_4h_midpoint", "S6_reliable_levels"],
            "model_ci_high",
        ].tolist(),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [1.35, 1]})
    forest(axes[0], labels, estimates, lows, highs, "Difference in DAOOH90 (days)", "A  Exposure-definition gradient")
    components = [
        core["two_part_prevalence_component"],
        core["two_part_intensity_component"],
    ]
    axes[1].bar(["Nonzero\nprevalence", "Conditional\nintensity"], components, color=["#4C78A8", "#F58518"])
    axes[1].set_ylabel("Contribution to mean difference (days)")
    axes[1].set_title("B  Two-part decomposition", loc="left", fontweight="bold")
    axes[1].spines[["top", "right"]].set_visible(False)
    for i, v in enumerate(components):
        axes[1].text(i, v, f"{v:.2f}", ha="center", va="bottom")
    fig.tight_layout()
    fig.savefig(OUT / "figure3_primary_and_sensitivity.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "figure3_primary_and_sensitivity.pdf", bbox_inches="tight")
    plt.close(fig)

    neg = pd.read_csv(AN / "negative_control_results.csv")
    keep = neg.loc[
        neg["negative_control_exposure"].isin(
            ["turning_missed_days", "oral_care_missed_days"]
        )
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    forest(
        axes[0],
        ["Missed\nturning", "Missed\noral care"],
        keep["coefficient_days"].to_numpy(),
        keep["ci_low"].to_numpy(),
        keep["ci_high"].to_numpy(),
        "Difference in DAOOH90 (days)",
        "A  Care-intensity negative controls",
    )
    dilution = pd.read_csv(AN / "dilution_bias_simulation.csv")
    axes[1].plot(
        dilution["dilution_fraction"] * 100,
        dilution["median_observed_beta"],
        marker="o",
        color="#E45756",
    )
    axes[1].axhline(3.0, color="#6B7280", linestyle="--", linewidth=1, label="True scenario β")
    axes[1].set_xlabel("Unrecorded missed opportunities (%)")
    axes[1].set_ylabel("Observed days per missed opportunity")
    axes[1].set_title("B  Dilution simulation", loc="left", fontweight="bold")
    axes[1].legend(frameon=False)
    axes[1].spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "figure4_negative_controls_and_dilution.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "figure4_negative_controls_and_dilution.pdf", bbox_inches="tight")
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
