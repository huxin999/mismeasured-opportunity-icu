"""Insert completed post hoc strengthening analyses into the final manuscript."""

from __future__ import annotations

import json
import os
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
TEMP = DOCX.with_suffix(".strengthening.tmp.docx")
OUT = ROOT / "outputs" / "analysis"


def set_cell(cell, text: str) -> None:
    cell.text = text
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
            run.font.size = Pt(9)


def replace_once(paragraph, old: str, new: str) -> None:
    matches = [run for run in paragraph.runs if old in run.text]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one matching run for: {old[:70]}")
    matches[0].text = matches[0].text.replace(old, new, 1)


def insert_result_paragraph(after, text: str, style):
    new_p = OxmlElement("w:p")
    after._p.addnext(new_p)
    paragraph = Paragraph(new_p, after._parent)
    paragraph.style = style
    paragraph.add_run(text)
    if paragraph.runs:
        run = paragraph.runs[0]
        run.font.name = "Times New Roman"
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
        run.font.size = Pt(12)
    return paragraph


def main() -> None:
    summary = json.loads(
        (OUT / "methodological_strengthening_summary.json").read_text(
            encoding="utf-8"
        )
    )
    document = Document(DOCX)

    # Add support and truncation details to the main tables.
    table2 = document.tables[1]
    set_cell(
        table2.cell(5, 3),
        "Primary full two-stage bootstrap association; effective n=157.8; "
        "maximum truncated weight=66.70; maximum baseline |SMD|=0.12",
    )
    table3 = document.tables[2]
    qualification_updates = {
        11: "Different covariate set; effective Strategy-A n=140.5",
        12: "Different covariate set; effective Strategy-A n=139.3",
        13: "Post-baseline diagnostic; effective Strategy-A n=157.8",
        14: "Post-baseline diagnostic; effective Strategy-A n=157.8",
        15: "Within-database consistency; 44 surviving Strategy-A clones",
        16: "Within-database consistency; 297 surviving Strategy-A clones",
        17: "Low combined support; combined effective Strategy-A n=68.0",
        18: "Different policy estimand; effective Strategy-A n=1,044.8",
        19: "Post hoc timing sensitivity; weighted ICU-day SMD=0.13",
    }
    for row, text in qualification_updates.items():
        set_cell(table3.cell(row, 3), text)

    # Insert new post hoc Results before Discussion.
    discussion_heading = next(
        p for p in document.paragraphs if p.text.strip() == "Discussion"
    )
    previous = discussion_heading._p.getprevious()
    # python-docx Paragraph objects are easier to anchor through the paragraph
    # immediately preceding Discussion.
    prior_paragraph = None
    for p in document.paragraphs:
        if p._p is previous:
            prior_paragraph = p
            break
    if prior_paragraph is None or not prior_paragraph.text.startswith(
        "The one-day grace strategy"
    ):
        raise RuntimeError("Unexpected paragraph before Discussion")
    style = prior_paragraph.style
    added = [
        (
            "Post hoc analyses examined weight stability and selection support. "
            "Stabilized artificial-censoring weights yielded 13.62 days "
            "(cluster 95% CI 9.47–17.77; effective n=169.8). Alternative "
            "truncation produced estimates from 12.95 to 13.84 days. Fixed "
            "upper caps of 20 and 10 yielded 12.47 and 11.77 days. Only 25.9% "
            "of clone rows had membership probabilities between 0.10 and 0.90. "
            "The overlap-weighted diagnostic estimate was 10.03 days "
            "(7.19–12.86; effective n=146.4)."
        ),
        (
            "Alternative selection-weight truncation yielded 13.32–13.57 days. "
            "Fixed selection-weight caps from 1.5 to 3.0 increased combined "
            "effective n from 68.0 to 148.6–283.3. The selected-overlap "
            "diagnostic yielded 13.65 days (8.11–19.19; effective n=57.6)."
        ),
        (
            "Across all 7,217 full-cohort candidate days, 3,521 had no activity "
            "record. Under MAR imputation, full-cohort MRO was 90.1% "
            "(predictive interval 89.6%–90.5%). Worst-case MRO bounds were "
            "46.2%–95.0%."
        ),
        (
            "Component-level SOFA yielded 12.68 days with median filling and "
            "12.61 days in complete records. Broader post-baseline models "
            "yielded 6.68 days after care-intensity adjustment and 3.50 days "
            "after clinical-trajectory adjustment. The combined model yielded "
            "2.24 days (cluster 95% CI −1.65 to 6.13). These diagnostic models "
            "may introduce overadjustment or collider bias."
        ),
        (
            "Reclassifying 5%, 10%, 13.8%, 19.9%, and 30% of S1 days as "
            "out-of-bed yielded historical MRO proportions of 85.8%, 81.2%, "
            "77.7%, 72.2%, and 63.2%, respectively."
        ),
    ]
    anchor = prior_paragraph
    for text in added:
        anchor = insert_result_paragraph(anchor, text, style)

    # Strengthen numeric transparency in Limitations without adding a second
    # defensive disclaimer.
    limitations = next(
        p for p in document.paragraphs if p.text.startswith("Three limitations shape interpretation.")
    )
    replace_once(
        limitations,
        "The selection-standardized estimate had combined effective support of 68.0. Third,",
        "The selection-standardized estimate had combined effective support of 68.0. "
        "Alternative weight stabilization preserved direction, but clone-group overlap remained limited. "
        "The full-cohort MRO estimate was 90.1% under MAR and 46.2%–95.0% under worst-case assumptions. "
        "Component-level SOFA estimates ranged from 12.61 to 12.68 days. Third,",
    )

    document.save(TEMP)
    os.replace(TEMP, DOCX)
    print(DOCX)


if __name__ == "__main__":
    main()
