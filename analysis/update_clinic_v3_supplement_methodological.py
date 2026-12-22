"""Append post hoc methodological strengthening methods and tables to supplement."""

from __future__ import annotations

import json
import os
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Supplementary_Materials_V3.docx"
TEMP = DOCX.with_suffix(".strengthening.tmp.docx")
SUMMARY = ROOT / "outputs" / "analysis" / "methodological_strengthening_summary.json"


def set_cell_text(cell, text: str, bold: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(8.5)


def set_three_line_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "bottom", "insideH", "insideV", "left", "right"):
        element = borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single" if edge in {"top", "bottom"} else "nil")
        if edge in {"top", "bottom"}:
            element.set(qn("w:sz"), "8")
            element.set(qn("w:color"), "000000")
    for cell in table.rows[0].cells:
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_borders = tc_pr.first_child_found_in("w:tcBorders")
        if tc_borders is None:
            tc_borders = OxmlElement("w:tcBorders")
            tc_pr.append(tc_borders)
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:color"), "000000")
        tc_borders.append(bottom)


def add_table(document: Document, headers: list[str], rows: list[list[str]]):
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], text, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            set_cell_text(cells[i], text)
    set_three_line_borders(table)
    return table


def ci(d: dict) -> str:
    return f"{d['estimate_days']:.2f} ({d['cluster_ci_low']:.2f} to {d['cluster_ci_high']:.2f})"


def main() -> None:
    s = json.loads(SUMMARY.read_text(encoding="utf-8"))
    document = Document(DOCX)

    document.add_paragraph(
        "Supplementary Methods: Post hoc methodological strengthening analyses",
        style="Heading 1",
    )
    document.add_paragraph(
        "After independent review, we evaluated weight stabilization and alternative "
        "truncation rules, clone-membership overlap, selection-weight stabilization "
        "and overlap, missing-record mechanisms, component-level SOFA, broader "
        "post-baseline care and clinical trajectory measures, and structured-marker "
        "misclassification scenarios. These analyses were post hoc and diagnostic. "
        "They were not adjusted for multiplicity and were not treated as confirmatory "
        "causal tests.",
        style="Normal",
    )
    document.add_paragraph(
        "The full-cohort missing-record analysis included all 7,217 candidate days "
        "from 5,363 TEAM-candidate stays. Activity absence was imputed for 500 "
        "Bernoulli draws under a missing-at-random assumption using observed baseline "
        "variables and ICU day. Worst-case bounds assigned all missing records to S1 "
        "or to S3.",
        style="Normal",
    )
    document.add_paragraph(
        "Post-baseline care and trajectory models used turning and oral-care records, "
        "missed-care fractions, mean primary documentation records, RASS and GCS "
        "levels and changes, MAP, lactate, norepinephrine, FiO2, PEEP and weekend "
        "fraction. These variables may mediate exposure effects or create collider "
        "control; estimates are stress-test diagnostics only.",
        style="Normal",
    )

    document.add_paragraph(
        "Supplementary Table 5. Weight stability, truncation and overlap diagnostics",
        style="Heading 1",
    )
    rows = []
    weight = s["weight_stability"]["scenarios"]
    for key, label in [
        ("unstabilized_1_99", "Artificial-censoring weights, 1st/99th percentile"),
        ("unstabilized_2.5_97.5", "Artificial-censoring weights, 2.5th/97.5th percentile"),
        ("unstabilized_5_95", "Artificial-censoring weights, 5th/95th percentile"),
        ("unstabilized_cap_20", "Artificial-censoring weights, upper cap 20"),
        ("unstabilized_cap_10", "Artificial-censoring weights, upper cap 10"),
        ("stabilized_raw", "Stabilized artificial-censoring weights, raw"),
        ("stabilized_1_99", "Stabilized artificial-censoring weights, 1st/99th percentile"),
    ]:
        d = weight[key]
        rows.append(
            [
                "Artificial-censoring support",
                label,
                ci(d),
                f"{d['strategy_a_effective_n']:.1f}",
                f"{d['max_weight']:.2f}",
                "",
            ]
        )
    overlap = s["weight_stability"]["clone_membership_overlap_diagnostic"]
    rows.append(
        [
            "Clone-group overlap",
            "Membership-overlap weighted diagnostic",
            ci(overlap),
            f"{overlap['strategy_a_effective_n']:.1f}",
            f"{overlap['max_weight']:.2f}",
            f"{100 * overlap['fraction_0.1_to_0.9']:.1f}% with probability 0.10-0.90",
        ]
    )
    selection = s["selection_weights"]["scenarios"]
    for key, label in [
        ("stabilized_1_99", "Selection weights, 1st/99th percentile"),
        ("stabilized_2.5_97.5", "Selection weights, 2.5th/97.5th percentile"),
        ("stabilized_5_95", "Selection weights, 5th/95th percentile"),
        ("cap_3.0", "Selection weights, upper cap 3.0"),
        ("cap_2.0", "Selection weights, upper cap 2.0"),
        ("cap_1.5", "Selection weights, upper cap 1.5"),
    ]:
        d = selection[key]
        rows.append(
            [
                "Selection support",
                label,
                ci(d),
                f"{d['strategy_a_effective_n']:.1f}",
                f"{d['max_weight']:.2f}",
                "",
            ]
        )
    selected_overlap = s["selection_weights"]["selected_overlap_weight_diagnostic"]
    rows.append(
        [
            "Selection overlap",
            "Selected-record overlap diagnostic",
            ci(selected_overlap),
            f"{selected_overlap['strategy_a_effective_n']:.1f}",
            f"{selected_overlap['max_weight']:.2f}",
            "Diagnostic; limited selected overlap",
        ]
    )
    add_table(
        document,
        ["Domain", "Analysis", "Difference in days (cluster 95% CI)", "Effective n", "Maximum weight", "Support note"],
        rows,
    )
    document.add_paragraph(
        "Note: Overlap-weighted estimates are diagnostic support analyses, not "
        "primary causal estimators. All intervals are model-clustered.",
        style="Normal",
    )

    document.add_paragraph(
        "Supplementary Table 6. Missing-record, SOFA, trajectory and marker-error diagnostics",
        style="Heading 1",
    )
    missing = s["missing_records"]
    sofa = s["refined_sofa"]
    care = s["care_trajectory"]["models"]
    bias = s["structured_marker_bias"]
    rows2 = [
        [
            "Full-cohort missing records",
            f"{missing['full_candidate_days']:,} candidate days; {missing['recorded_days']:,} recorded; {missing['missing_record_days']:,} missing",
            "",
            "Observed recorded fraction 51.2%",
        ],
        [
            "Observed recorded-day composition",
            f"MRO {100 * missing['observed_states_recorded']['observed_mro_fraction']:.1f}%; out-of-bed {100 * missing['observed_states_recorded']['observed_out_of_bed_fraction']:.1f}%",
            "",
            "Recorded days only",
        ],
        [
            "Missing-at-random imputation",
            f"Full-cohort MRO {100 * missing['mar_multiple_imputation_bernoulli_500']['mean_full_mro_fraction']:.1f}%",
            f"Predictive interval {100 * missing['mar_multiple_imputation_bernoulli_500']['mro_interval_2.5']:.1f}%-{100 * missing['mar_multiple_imputation_bernoulli_500']['mro_interval_97.5']:.1f}%",
            "500 Bernoulli imputations; MAR assumption",
        ],
        [
            "Worst-case missing-record bounds",
            "MRO 46.2%-95.0%",
            "",
            "All missing records assigned to S3 or S1",
        ],
        [
            "Current approximate SOFA",
            ci(sofa["current_approximate_sofa"]),
            f"Effective n {sofa['current_approximate_sofa']['strategy_a_effective_n']:.1f}",
            "",
        ],
        [
            "Component SOFA, median fill and missing flags",
            ci(sofa["component_sofa_median_fill_with_missing_flags"]),
            f"Effective n {sofa['component_sofa_median_fill_with_missing_flags']['strategy_a_effective_n']:.1f}",
            "1921/2706 stays had all six components",
        ],
        [
            "Component SOFA, complete records",
            ci(sofa["component_sofa_complete_records_only"]),
            f"Effective n {sofa['component_sofa_complete_records_only']['strategy_a_effective_n']:.1f}",
            "Post hoc complete-record diagnostic",
        ],
        [
            "Care-intensity stress model",
            ci(care["care_intensity"]),
            f"Effective n {care['care_intensity']['strategy_a_effective_n']:.1f}",
            "Post-baseline documentation variables",
        ],
        [
            "Clinical-trajectory stress model",
            ci(care["clinical_trajectory"]),
            f"Effective n {care['clinical_trajectory']['strategy_a_effective_n']:.1f}",
            "May cause overadjustment or collider control",
        ],
        [
            "Combined care and trajectory model",
            ci(care["combined_care_and_trajectory"]),
            f"Effective n {care['combined_care_and_trajectory']['strategy_a_effective_n']:.1f}",
            "Interval includes zero; diagnostic only",
        ],
        [
            "Direct structured marker discordance",
            f"Heterogeneous S1 days reclassified: {bias['direct_marker_discordant_S1_days']}/3,336",
            "Corrected MRO 77.7%",
            "Structured marker is not a delivered-care gold standard",
        ],
        [
            "Broader marker discordance",
            f"Heterogeneous S1 days reclassified: {bias['broader_marker_discordant_S1_days']}/3,336",
            "Corrected MRO 72.2%",
            "Structured marker is not a delivered-care gold standard",
        ],
    ]
    add_table(
        document,
        ["Domain", "Analysis/result", "Uncertainty/support", "Interpretation"],
        rows2,
    )
    document.add_paragraph(
        "Note: Predictive intervals from imputation and explicit scenario ranges are "
        "not confidence intervals. Post-baseline models and marker-error scenarios "
        "are hypothesis-generating diagnostics.",
        style="Normal",
    )

    document.save(TEMP)
    os.replace(TEMP, DOCX)
    print(DOCX)


if __name__ == "__main__":
    main()
