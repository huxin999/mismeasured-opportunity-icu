"""Build Figure 5: post hoc robustness of the strategy association."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
AN = ROOT / "outputs" / "analysis"
OUT = ROOT / "outputs" / "figures" / "publication"


def main() -> None:
    bootstrap = json.loads(
        (AN / "core_model_bootstrap_summary.json").read_text(
            encoding="utf-8"
        )
    )["linear_ccw"]
    time_sens = json.loads(
        (AN / "time_varying_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    care = json.loads(
        (AN / "care_intensity_adjusted_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]["care_documentation_intensity"]
    temporal = json.loads(
        (AN / "temporal_consistency_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    grace = json.loads(
        (AN / "grace_period_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )
    selection = json.loads(
        (AN / "record_completeness_selection_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )

    rows = [
        (
            "Primary CCW",
            bootstrap["point_estimate_days"],
            bootstrap["ci_95"][0],
            bootstrap["ci_95"][1],
            "#24557A",
        ),
        (
            "+ prior-day sedation",
            time_sens["time_varying_sedation"]["linear_difference_days"],
            time_sens["time_varying_sedation"]["model_cluster_ci_low"],
            time_sens["time_varying_sedation"]["model_cluster_ci_high"],
            "#2A9D6F",
        ),
        (
            "+ sedation and documentation",
            time_sens["time_varying_sedation_documentation"][
                "linear_difference_days"
            ],
            time_sens["time_varying_sedation_documentation"][
                "model_cluster_ci_low"
            ],
            time_sens["time_varying_sedation_documentation"][
                "model_cluster_ci_high"
            ],
            "#2A9D6F",
        ),
        (
            "Care-documentation adjusted",
            care["estimate_days"],
            care["cluster_ci_low"],
            care["cluster_ci_high"],
            "#F58518",
        ),
        (
            "One-day grace strategy",
            grace["linear_difference_days"],
            grace["bootstrap_ci_low"],
            grace["bootstrap_ci_high"],
            "#8E44AD",
        ),
        (
            "Selection standardized",
            selection["linear_difference_days"],
            selection["model_cluster_ci_low"],
            selection["model_cluster_ci_high"],
            "#C44E52",
        ),
        (
            "Earlier calendar eras",
            temporal["earlier_eras_2008_2013"]["estimate_days"],
            temporal["earlier_eras_2008_2013"]["cluster_ci_low"],
            temporal["earlier_eras_2008_2013"]["cluster_ci_high"],
            "#6B7280",
        ),
        (
            "Later calendar eras",
            temporal["later_eras_2014_2022"]["estimate_days"],
            temporal["later_eras_2014_2022"]["cluster_ci_low"],
            temporal["later_eras_2014_2022"]["cluster_ci_high"],
            "#6B7280",
        ),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 4.7))
    y = np.arange(len(rows))[::-1]
    for y_value, (label, estimate, low, high, color) in zip(y, rows):
        ax.errorbar(
            estimate,
            y_value,
            xerr=[[estimate - low], [high - estimate]],
            fmt="o",
            color=color,
            ecolor=color,
            capsize=3,
            markersize=5,
        )
    ax.axvline(
        bootstrap["point_estimate_days"],
        color="#24557A",
        linewidth=1,
        linestyle="--",
        alpha=0.7,
    )
    ax.axvline(0, color="#9CA3AF", linewidth=1)
    ax.set_yticks(y, [row[0] for row in rows])
    ax.set_xlabel("Difference in DAOOH90 (days)")
    ax.set_title(
        "Post hoc robustness of the every-eligible-day strategy association",
        loc="left",
        fontweight="bold",
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(
        OUT / "figure5_post_hoc_robustness.png",
        dpi=300,
        bbox_inches="tight",
    )
    fig.savefig(
        OUT / "figure5_post_hoc_robustness.pdf",
        bbox_inches="tight",
    )
    plt.close(fig)
    print(OUT / "figure5_post_hoc_robustness.png")


if __name__ == "__main__":
    main()
