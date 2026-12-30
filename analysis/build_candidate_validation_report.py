"""Build a standalone report from aggregate candidate-opportunity validation output."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


ROOT = Path(r"D:\1219ICU")
SUMMARY = ROOT / "outputs" / "analysis" / "candidate_opportunity_full_structured_validation_summary.json"
OUTPUT = (
    ROOT
    / "manuscript"
    / "CLINIC_V4"
    / "Candidate_Opportunity_Structured_Chart_Validation_Report.docx"
)


def pct(value: float) -> str:
    return f"{100*value:.1f}%"


def main() -> None:
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    s1 = data["by_state"]["S1"]
    s3 = data["by_state"]["S3"]
    oob = data["S3_vs_S1"]["direct_oob_evidence"]
    composite = data["S3_vs_S1"]["composite_chart_support"]

    doc = Document()
    section = doc.sections[0]
    section.top_margin = section.bottom_margin = Inches(0.75)
    section.left_margin = section.right_margin = Inches(0.8)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.08

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(
        "Full-Cohort Structured Validation of Algorithm-Defined Candidate Opportunity Days"
    )
    run.bold = True
    run.font.size = Pt(15)

    doc.add_heading("Objective", level=1)
    doc.add_paragraph(
        "To test whether algorithm-defined S1, S2, and S3 candidate states differ "
        "on predefined independent structured mobility documentation and hospital "
        "physical/occupational therapy orders. This validation does not claim to "
        "measure whether a therapy session was actually delivered."
    )

    doc.add_heading("Design and sample", level=1)
    doc.add_paragraph(
        "We evaluated all 3,699 candidate ICU days from the 2,706-stay "
        "record-complete main cohort: 3,336 S1, three S2, and 360 S3 days. "
        "Uncertainty was computed using patient-cluster bootstrap."
    )

    doc.add_heading("Independent evidence definitions", level=1)
    for text in (
        "Direct structured out-of-bed marker: Sitting position, an out-of-bed/"
        "transfer/standing/walking RN daily mobility goal, or an ambulatory aid.",
        "Broader mobility/function marker: direct marker plus non-bed-rest gait/"
        "transferring function.",
        "Composite structured support: direct or broader marker, or cumulative "
        "PT/OT order history on or before the sampled day. Order history did not "
        "establish that an order remained active that day.",
        "Absence of corroboration was classified as unconfirmed, not as proof "
        "that no clinical opportunity existed.",
    ):
        doc.add_paragraph(text, style="List Bullet")

    doc.add_heading("Results", level=1)
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    for cell, value in zip(
        table.rows[0].cells,
        ["Measure", "S1", "S3", "Effect", "Interpretation"],
    ):
        cell.text = value
    rows = [
        [
            "Same-day direct structured marker",
            f"{s1['direct_oob_evidence']['n']:,}/3,336 ({pct(s1['direct_oob_evidence']['proportion'])})",
            f"{s3['direct_oob_evidence']['n']:,}/360 ({pct(s3['direct_oob_evidence']['proportion'])})",
            f"RR {oob['risk_ratio']:.2f} ({oob['risk_ratio_95_ci'][0]:.2f}–{oob['risk_ratio_95_ci'][1]:.2f})",
            "Strong S3–S1 discrimination",
        ],
        [
            "Composite structured support",
            f"{s1['composite_chart_support']['n']:,}/3,336 ({pct(s1['composite_chart_support']['proportion'])})",
            f"{s3['composite_chart_support']['n']:,}/360 ({pct(s3['composite_chart_support']['proportion'])})",
            f"RR {composite['risk_ratio']:.2f} ({composite['risk_ratio_95_ci'][0]:.2f}–{composite['risk_ratio_95_ci'][1]:.2f})",
            "Strong S3–S1 discrimination with PT/OT referral evidence",
        ],
    ]
    for values in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run_obj in paragraph.runs:
                    run_obj.font.size = Pt(8)

    doc.add_paragraph(
        f"Among S1 days, {s1['direct_oob_evidence']['n']:,}/3,336 "
        f"({pct(s1['direct_oob_evidence']['proportion'])}; cluster bootstrap "
        f"95% CI {100*s1['direct_oob_evidence']['cluster_bootstrap_95_ci'][0]:.1f}%–"
        f"{100*s1['direct_oob_evidence']['cluster_bootstrap_95_ci'][1]:.1f}%) "
        "had same-day specific out-of-bed evidence. Composite chart support was "
        f"{s1['composite_chart_support']['n']:,}/3,336 "
        f"({pct(s1['composite_chart_support']['proportion'])}; "
        f"{100*s1['composite_chart_support']['cluster_bootstrap_95_ci'][0]:.1f}%–"
        f"{100*s1['composite_chart_support']['cluster_bootstrap_95_ci'][1]:.1f}%). "
        "The three S2 days yielded no precise estimate."
    )

    doc.add_heading("Interpretation", level=1)
    doc.add_paragraph(
        "The validation supports discriminant validity between S1 and S3 states. "
        "It also identifies direct discordant mobility evidence on 13.8% of S1 "
        "days, which may reflect stale JH-HLM documentation, inconsistent "
        "structured fields, or events occurring after the JH-HLM record. Absence "
        "of independent evidence cannot distinguish undocumenting care from a true "
        "non-opportunity day. The findings therefore support the revised "
        "algorithm-defined candidate framing but do not establish that every S1 "
        "day represents a missed clinician-confirmed rehabilitation opportunity."
    )

    doc.add_heading("Limitations", level=1)
    doc.add_paragraph(
        data.get(
            "limitation",
            "Structured chart validation only. The MIMIC-IV note module was "
            "not installed, so actual PT/OT session notes were unavailable.",
        )
    )
    doc.add_paragraph(
        "Activity-tolerance documentation was non-specific and was not used for "
        "composite support. PT/OT order history was cumulative rather than a "
        "determination of active status. Generic Activity orders do not encode "
        "whether the ordered activity was bed-based or out-of-bed. The MIMIC-IV "
        "note module was unavailable, so the reported validation should be called "
        "structured chart validation rather than free-text chart review."
    )

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
