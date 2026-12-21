"""Build provisional Figure 1 and Figure 2 from audited preliminary results."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "figures" / "provisional"


def add_box(ax, x, y, w, h, text, face="#F3F4F6"):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1.1,
        edgecolor="#263238",
        facecolor=face,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=9,
        color="#172026",
        wrap=True,
    )


def add_arrow(ax, xy1, xy2):
    ax.add_patch(
        FancyArrowPatch(
            xy1,
            xy2,
            arrowstyle="-|>",
            mutation_scale=12,
            linewidth=1.2,
            color="#263238",
        )
    )


def figure1() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 8.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    nodes = [
        (0.18, 0.90, 0.64, 0.07, "MIMIC-IV v3.1 ICU stays\nn = 94,458", "#E8F1F8"),
        (0.18, 0.79, 0.64, 0.07, "Adult, first ICU stay\nn = 65,366", "#F3F4F6"),
        (0.18, 0.68, 0.64, 0.07, "ICU stay ≥48 hours\nn = 31,142", "#F3F4F6"),
        (0.18, 0.57, 0.64, 0.07, "Alive beyond 24 hours\nn = 31,119", "#F3F4F6"),
        (0.18, 0.46, 0.64, 0.07, "Invasive ventilation documented\nn = 15,351", "#F3F4F6"),
        (0.18, 0.35, 0.64, 0.07, "First ventilation episode ≥4 hours\nn = 14,449", "#F3F4F6"),
        (0.18, 0.24, 0.64, 0.07, "No tracheostomy at ventilation start\nn = 14,446", "#F3F4F6"),
        (0.18, 0.13, 0.64, 0.07, "After high-specificity clinical exclusions\nFinal TEAM-eligible cohort n = 5,363", "#E8F5E9"),
        (0.08, 0.01, 0.84, 0.085, "Final record-complete primary analysis\nn = 2,706 (50.46% of TEAM-eligible stays; G1 51.21%)", "#FDEBD0"),
    ]
    for x, y, w, h, text, color in nodes:
        add_box(ax, x, y, w, h, text, color)
    for i in range(len(nodes) - 1):
        _, y1, _, _, _, _ = nodes[i]
        _, y2, _, _, _, _ = nodes[i + 1]
        add_arrow(ax, (0.5, y1), (0.5, y2 + nodes[i + 1][3]))

    ax.text(
        0.5,
        1.02,
        "Final cohort hierarchy under D01–D07",
        ha="center",
        va="top",
        fontsize=9,
        color="#9B2C2C",
        fontweight="bold",
    )
    fig.savefig(OUT / "figure1_cohort_flow_provisional.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "figure1_cohort_flow_provisional.pdf", bbox_inches="tight")
    plt.close(fig)


def figure2() -> None:
    stay = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    subgroup_ids = set(stay["stay_id"])
    days = pd.read_parquet(DERIVED / "preliminary_activity_state_days.parquet")
    days = days.loc[days["stay_id"].isin(subgroup_ids)]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))

    counts = (
        stay["mro_days"]
        .value_counts()
        .sort_index()
    )
    axes[0].bar(counts.index.astype(str), counts.values, color="#4C78A8")
    axes[0].set_xlabel("MRO-days")
    axes[0].set_ylabel("Stays")
    axes[0].set_title("A  MRO-days distribution", loc="left", fontweight="bold")
    axes[0].spines[["top", "right"]].set_visible(False)
    for x, y in enumerate(counts.values):
        axes[0].text(x, y, f"{y:,}", ha="center", va="bottom", fontsize=8)

    days = days.loc[days["icu_day"].between(1, 7)]
    composition = (
        days.groupby(["icu_day", "activity_state"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=["S0", "S1", "S2", "S3"], fill_value=0)
    )
    proportions = composition.div(composition.sum(axis=1), axis=0) * 100
    colors = {"S0": "#B8C2CC", "S1": "#E45756", "S2": "#F2CF5B", "S3": "#54A24B"}
    bottom = pd.Series(0.0, index=proportions.index)
    for state in ("S0", "S1", "S2", "S3"):
        vals = proportions[state]
        axes[1].bar(
            proportions.index.astype(str),
            vals,
            bottom=bottom,
            color=colors[state],
            label=state,
        )
        bottom += vals
    axes[1].set_ylim(0, 100)
    axes[1].set_xlabel("ICU day")
    axes[1].set_ylabel("Composition (%)")
    axes[1].set_title("B  Four-state composition", loc="left", fontweight="bold")
    axes[1].legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    axes[1].spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        "Final record-complete primary-analysis cohort (D01–D07)",
        color="#9B2C2C",
        fontsize=9,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(OUT / "figure2_mro_states_provisional.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "figure2_mro_states_provisional.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figure1()
    figure2()
    print(OUT)


if __name__ == "__main__":
    main()
