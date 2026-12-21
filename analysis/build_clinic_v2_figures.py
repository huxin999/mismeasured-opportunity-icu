"""Build CLINIC V2 figures and editable draw.io source files."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manuscript" / "CLINIC_V2" / "figures"
AN = ROOT / "outputs" / "analysis"

BLUE = "#2F5D7C"
GREEN = "#2A9D6F"
ORANGE = "#E28B36"
RED = "#B94A48"
PURPLE = "#7D5BA6"
GRAY = "#6B7280"


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def drawio_box(
    cell_id: str,
    value: str,
    x: int,
    y: int,
    width: int,
    height: int,
    fill: str,
) -> str:
    return f"""
        <mxCell id="{cell_id}" value="{escape(value)}" style="rounded=1;whiteSpace=wrap;html=1;arcSize=8;fontColor=#000000;fillColor={fill};strokeColor=#222222;fontSize=13;" vertex="1" parent="1">
          <mxGeometry x="{x}" y="{y}" width="{width}" height="{height}" as="geometry"/>
        </mxCell>"""


def drawio_edge(cell_id: str, source: str, target: str) -> str:
    return f"""
        <mxCell id="{cell_id}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#222222;strokeWidth=2;" edge="1" parent="1" source="{source}" target="{target}">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>"""


def write_drawio(path: Path, title: str, boxes: list[tuple], edges: list[tuple]) -> None:
    body = []
    for box in boxes:
        body.append(drawio_box(*box))
    for edge in edges:
        body.append(drawio_edge(*edge))
    xml = f"""<mxfile host="app.diagrams.net" modified="2026-12-20T00:00:00.000Z" agent="CLINIC-V2" version="24.0.0">
  <diagram id="clinic-v2" name="{escape(title)}">
    <mxGraphModel dx="1200" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1100" pageHeight="850" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
{"".join(body)}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>"""
    path.write_text(xml, encoding="utf-8")


def technical_roadmap() -> None:
    nodes = [
        (0.04, 0.74, 0.24, 0.15, "MIMIC-IV v3.1\n5,363 TEAM-eligible stays", "#DCEAF4"),
        (0.38, 0.74, 0.24, 0.15, "Four-state day audit\nS0–S3; no-record state retained", "#E8F3DD"),
        (0.72, 0.74, 0.24, 0.15, "Primary analysis\n2,706 record-complete stays", "#FBE8D0"),
        (0.04, 0.38, 0.24, 0.16, "Exposure\n1/4/8-hour rules and S6", "#DCEAF4"),
        (0.38, 0.38, 0.24, 0.16, "Outcomes\nAcute-system, index-only, envelope", "#E8F3DD"),
        (0.72, 0.38, 0.24, 0.16, "Primary analysis\nCCW, two-part, sequential", "#FBE8D0"),
        (0.04, 0.06, 0.24, 0.16, "Selection\nWeights toward all 5,363 stays", "#EEE5F7"),
        (0.38, 0.06, 0.24, 0.16, "Strategy intensity\nStrict versus one-day grace", "#EEE5F7"),
        (0.72, 0.06, 0.24, 0.16, "Care process\nTime-varying and documentation", "#EEE5F7"),
    ]
    fig, ax = plt.subplots(figsize=(11, 6.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for x, y, w, h, text, color in nodes:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.012,rounding_size=0.02",
                facecolor=color,
                edgecolor="#222222",
                linewidth=1.2,
            )
        )
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color="black", fontsize=10)
    for start, end in [
        ((0.16, 0.74), (0.16, 0.54)),
        ((0.50, 0.74), (0.50, 0.54)),
        ((0.84, 0.74), (0.84, 0.54)),
        ((0.16, 0.38), (0.16, 0.22)),
        ((0.50, 0.38), (0.50, 0.22)),
        ((0.84, 0.38), (0.84, 0.22)),
        ((0.28, 0.815), (0.38, 0.815)),
        ((0.62, 0.815), (0.72, 0.815)),
        ((0.28, 0.46), (0.38, 0.46)),
        ((0.62, 0.46), (0.72, 0.46)),
        ((0.28, 0.14), (0.38, 0.14)),
        ((0.62, 0.14), (0.72, 0.14)),
    ]:
        ax.add_patch(
            FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, linewidth=1.3, color="#222222")
        )
    ax.text(0.5, 0.98, "Technical roadmap of the exposure measurement and target-trial framework", ha="center", fontsize=14, fontweight="bold", color="black")
    save(fig, "figure1_technical_roadmap")

    boxes = [
        ("a", "MIMIC-IV\\n5,363 TEAM-eligible stays", 40, 40, 260, 80, "#DCEAF4"),
        ("b", "Four-state day audit\\nS0–S3", 380, 40, 260, 80, "#E8F3DD"),
        ("c", "Record-complete\\n2,706 stays", 720, 40, 260, 80, "#FBE8D0"),
        ("d", "Exposure rules\\n1/4/8 h and S6", 40, 220, 260, 90, "#DCEAF4"),
        ("e", "Outcome definitions\\nacute-system and index-only", 380, 220, 260, 90, "#E8F3DD"),
        ("f", "Target-trial analyses\\nCCW and sequential", 720, 220, 260, 90, "#FBE8D0"),
        ("g", "Selection\\nall 5,363 stays", 40, 410, 260, 90, "#EEE5F7"),
        ("h", "Strategy intensity\\nstrict versus grace", 380, 410, 260, 90, "#EEE5F7"),
        ("i", "Care process\\ntime-varying sensitivity", 720, 410, 260, 90, "#EEE5F7"),
    ]
    edges = [
        ("eab", "a", "b"),
        ("ebc", "b", "c"),
        ("ead", "a", "d"),
        ("ebe", "b", "e"),
        ("ecf", "c", "f"),
        ("edg", "d", "g"),
        ("eeh", "e", "h"),
        ("efi", "f", "i"),
        ("ae", "c", "b"),
        ("ade", "d", "e"),
        ("ebe2", "e", "f"),
        ("ag", "g", "h"),
        ("ah", "h", "i"),
    ]
    write_drawio(
        OUT / "figure1_technical_roadmap.drawio",
        "Figure 1 Technical roadmap",
        boxes,
        edges,
    )


def figure2() -> None:
    fig = plt.figure(figsize=(11, 6.8))
    ax1 = fig.add_axes([0.05, 0.08, 0.42, 0.84])
    ax1.axis("off")
    stages = [
        ("Administrative frame", "31,119"),
        ("After high-specificity exclusions", "27,975"),
        ("TEAM-eligible", "5,363"),
        ("Record-complete main cohort", "2,706"),
    ]
    widths = [0.92, 0.78, 0.58, 0.43]
    y_positions = [0.78, 0.57, 0.36, 0.15]
    shades = ["#DCEAF4", "#C9E1F0", "#E8F3DD", "#FBE8D0"]
    for y, width, (label, count), color in zip(y_positions, widths, stages, shades):
        x = (1 - width) / 2
        ax1.add_patch(
            FancyBboxPatch(
                (x, y),
                width,
                0.13,
                boxstyle="round,pad=0.01,rounding_size=0.02",
                facecolor=color,
                edgecolor="#222222",
            )
        )
        ax1.text(0.5, y + 0.085, label, ha="center", va="center", color="black", fontsize=10)
        ax1.text(0.5, y + 0.035, count, ha="center", va="center", color="black", fontsize=11, fontweight="bold")
    ax1.set_title("A  Cohort funnel", loc="left", color="black", fontweight="bold")

    ax2 = fig.add_axes([0.57, 0.5, 0.37, 0.39])
    values = [266, 1689, 606, 145]
    labels = ["0", "1", "2", "≥3"]
    ax2.bar(labels, values, color=[GRAY, BLUE, GREEN, ORANGE])
    ax2.set_xlabel("Missed-opportunity days")
    ax2.set_ylabel("Stays")
    ax2.set_title("B  MRO-day distribution", loc="left", color="black", fontweight="bold")
    ax2.tick_params(colors="black")
    for i, v in enumerate(values):
        ax2.text(i, v + 25, f"{v:,}", ha="center", color="black")

    ax3 = fig.add_axes([0.57, 0.08, 0.37, 0.33])
    state_counts = [3336, 3, 360]
    state_labels = ["S1\nRecorded bed-level", "S2\nNo record", "S3\nRecorded JH-HLM ≥3"]
    ax3.barh(state_labels, state_counts, color=[RED, "#D4A72C", GREEN])
    ax3.set_xlabel("Eligible ICU days")
    ax3.set_title("C  Four-state opportunity burden", loc="left", color="black", fontweight="bold")
    ax3.tick_params(colors="black", labelsize=8)
    for i, v in enumerate(state_counts):
        ax3.text(v + 30, i, f"{v:,}", va="center", color="black")
    save(fig, "figure2_cohort_and_opportunity")


def figure3() -> None:
    labels = ["S2a 1 h", "Primary 4 h", "S2b 8 h", "S2c midpoint", "S6 reliable", "One-day grace"]
    estimates = [15.38, 13.05, 8.06, 14.54, 10.59, 2.01]
    low = [12.27, 8.41, 1.71, 11.11, 6.50, 0.64]
    high = [18.49, 16.46, 14.41, 17.97, 14.69, 3.32]
    colors = [BLUE, RED, GRAY, BLUE, GREEN, PURPLE]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.7), gridspec_kw={"width_ratios": [1.05, 1]})
    y = np.arange(len(labels))[::-1]
    for yi, est, lo, hi, color in zip(y, estimates, low, high, colors):
        ax1.hlines(yi, lo, hi, color=color, linewidth=2.5)
        ax1.plot(est, yi, "o", color=color, markersize=7)
    ax1.axvline(0, color="#777777", linestyle="--", linewidth=1)
    ax1.set_yticks(y, labels)
    ax1.set_xlabel("Difference in acute-system-free days")
    ax1.set_title("A  Definition and strategy dependence", loc="left", color="black", fontweight="bold")
    ax1.tick_params(colors="black")

    strict = 13.05
    care = 7.38
    grace = 2.01
    support = [157.8, 139.3, 1044.8]
    names = ["Strict", "Time-varying", "One-day grace"]
    ax2.scatter(support, [strict, care, grace], s=[90, 90, 130], color=[RED, ORANGE, PURPLE], zorder=3)
    for x, val, label in zip(support, [strict, care, grace], names):
        ax2.annotate(f"{label}: {val:.2f}", (x, val), xytext=(8, 8), textcoords="offset points", color="black", fontsize=9)
    ax2.axhline(0, color="#777777", linewidth=1)
    ax2.set_xscale("log")
    ax2.set_xlabel("Effective Strategy-A sample size (log scale)")
    ax2.set_ylabel("Estimated difference (days)")
    ax2.set_title("B  Support versus estimate", loc="left", color="black", fontweight="bold")
    ax2.tick_params(colors="black")
    fig.tight_layout()
    save(fig, "figure3_definition_gradient_and_support")


def figure4() -> None:
    labels = [
        "Primary",
        "+ prior-day sedation",
        "+ sedation/documentation",
        "Care-documentation adjusted",
        "One-day grace",
        "Selection standardized",
        "Earlier calendar eras",
        "Later calendar eras",
    ]
    est = [13.05, 13.18, 13.02, 7.38, 2.01, 13.57, 10.66, 12.94]
    lo = [8.41, 9.35, 9.14, 3.65, 0.64, 8.96, 3.45, 8.93]
    hi = [16.46, 17.02, 16.90, 11.12, 3.32, 18.19, 17.87, 16.95]
    colors = [RED, GREEN, GREEN, ORANGE, PURPLE, "#C44E52", GRAY, GRAY]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    y = np.arange(len(labels))[::-1]
    ax.scatter(est, y, s=80, c=colors, zorder=3)
    for yi, e, l, h in zip(y, est, lo, hi):
        ax.hlines(yi, l, h, color="#333333", linewidth=2)
        ax.text(h + 0.25, yi, f"{e:.2f} ({l:.2f}–{h:.2f})", va="center", color="black", fontsize=8.5)
    ax.axvline(13.05, color=RED, linestyle="--", linewidth=1)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 25)
    ax.set_xlabel("Difference in acute-system-free days")
    ax.set_title("Robustness across adherence, care-process and selection analyses", loc="left", color="black", fontweight="bold")
    ax.tick_params(colors="black")
    save(fig, "figure4_robustness_dumbbell")


def figure5() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))
    names = ["Missed turning", "Missed oral care"]
    est = [-3.05, 1.32]
    low = [-4.02, -2.44]
    high = [-2.07, 5.08]
    y = [1, 0]
    colors = [RED, BLUE]
    for yi, e, l, h, c, name in zip(y, est, low, high, colors, names):
        ax1.hlines(yi, l, h, color=c, linewidth=2.5)
        ax1.plot(e, yi, "o", color=c, markersize=8)
        ax1.text(h + 0.25, yi, f"{e:.2f}", va="center", color="black")
    ax1.axvline(0, color="#777777", linestyle="--")
    ax1.set_yticks(y, names)
    ax1.set_xlim(-6, 7)
    ax1.set_xlabel("Difference in acute-system-free days")
    ax1.set_title("A  Negative-control outcomes", loc="left", color="black", fontweight="bold")
    ax1.tick_params(colors="black")

    dilution = [0, 0.2, 0.4, 0.6]
    observed = [3.00, 2.25, 1.86, 1.58]
    ax2.plot([x * 100 for x in dilution], observed, marker="o", color=PURPLE, linewidth=2)
    ax2.axhline(3, color=GRAY, linestyle="--")
    ax2.set_xlabel("Unrecorded missed opportunities (%)")
    ax2.set_ylabel("Observed coefficient (days)")
    ax2.set_title("B  Dilution simulation", loc="left", color="black", fontweight="bold")
    ax2.tick_params(colors="black")
    fig.tight_layout()
    save(fig, "figure5_negative_controls_and_dilution")


def graphical_abstract() -> None:
    boxes = [
        ("g1", "5,363\\nTEAM-eligible stays", 40, 70, 240, 90, "#DCEAF4"),
        ("g2", "3,336 / 3,699 days\\nrecorded bed-level opportunity", 380, 70, 260, 90, "#FBE8D0"),
        ("g3", "Strict every-day strategy\\n13.05 days", 760, 70, 250, 90, "#F4D6D4"),
        ("g4", "One-day grace strategy\\n2.01 days", 760, 290, 250, 90, "#E4D7F2"),
        ("g5", "Care-documentation\\nadjusted 7.38 days", 760, 510, 250, 90, "#FBE8D0"),
        ("g6", "Interpret\\nopportunity measurement before attribution", 380, 510, 260, 90, "#E8F3DD"),
    ]
    edges = [
        ("ge1", "g1", "g2"),
        ("ge2", "g2", "g3"),
        ("ge3", "g3", "g4"),
        ("ge4", "g4", "g5"),
        ("ge5", "g5", "g6"),
    ]
    write_drawio(
        OUT / "graphical_abstract.drawio",
        "Graphical Abstract",
        boxes,
        edges,
    )

    fig, ax = plt.subplots(figsize=(11, 5.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    node_data = [
        (0.03, 0.60, 0.25, 0.18, "5,363 TEAM-eligible stays", "#DCEAF4"),
        (0.36, 0.60, 0.28, 0.18, "3,336 / 3,699 eligible days\nrecorded as S1", "#FBE8D0"),
        (0.72, 0.70, 0.25, 0.16, "Strict strategy\n13.05 days", "#F4D6D4"),
        (0.72, 0.43, 0.25, 0.16, "One-day grace\n2.01 days", "#E4D7F2"),
        (0.72, 0.17, 0.25, 0.16, "Care-documentation\nadjusted 7.38 days", "#FBE8D0"),
        (0.36, 0.17, 0.28, 0.18, "Estimate depends on strategy\nand care-process definition", "#E8F3DD"),
    ]
    for x, y, w, h, text, color in node_data:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02", facecolor=color, edgecolor="#222222", linewidth=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color="black", fontsize=11)
    for start, end in [
        ((0.28, 0.69), (0.36, 0.69)),
        ((0.64, 0.69), (0.72, 0.78)),
        ((0.845, 0.70), (0.845, 0.59)),
        ((0.845, 0.43), (0.845, 0.33)),
        ((0.72, 0.25), (0.64, 0.25)),
    ]:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=14, linewidth=1.5, color="#222222"))
    ax.text(0.5, 0.95, "Mismeasured opportunity in ICU rehabilitation", ha="center", color="black", fontsize=16, fontweight="bold")
    save(fig, "graphical_abstract")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    technical_roadmap()
    figure2()
    figure3()
    figure4()
    figure5()
    graphical_abstract()
    print(OUT)


if __name__ == "__main__":
    main()
