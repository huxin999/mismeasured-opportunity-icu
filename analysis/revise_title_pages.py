"""Revise the two supplied title pages while preserving author-unknown placeholders."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt


DOWNLOADS = Path(r"D:\Users\hp\Downloads")
ANON = DOWNLOADS / "题名页_匿名版.docx"
IDENT = DOWNLOADS / "题名页_含作者信息.docx"


def replace_paragraph(paragraph, text: str, *, bold: bool = False) -> None:
    if not paragraph.runs:
        run = paragraph.add_run(text)
    else:
        run = paragraph.runs[0]
        run.text = text
        for extra in paragraph.runs[1:]:
            extra._element.getparent().remove(extra._element)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.bold = bold
    run.italic = False


def normalize_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            if run.font.size is not None and abs(run.font.size.pt - 10.5) < 0.01:
                run.font.size = Pt(12)


def update_common(doc: Document) -> None:
    for paragraph in doc.paragraphs:
        if paragraph.text.startswith("Early Ambulation;"):
            replace_paragraph(
                paragraph,
                "Early Mobilization; Intensive Care; Electronic Health Records; "
                "Target Trial Emulation; Days Alive Outside Hospital",
            )
        if paragraph.text.startswith("Abstract: 229 words."):
            replace_paragraph(
                paragraph,
                "Abstract: 229 words. Main text: 3,572 words "
                "(Introduction through Conclusions). Tables: 3. Figures: 6. "
                "References: 45. Supplementary material: 1 Word file containing "
                "4 supplementary tables.",
            )


def revise_anonymous() -> None:
    doc = Document(ANON)
    normalize_document(doc)
    update_common(doc)
    for paragraph in doc.paragraphs:
        if paragraph.text.startswith("Author names, affiliations, correspondence details"):
            replace_paragraph(
                paragraph,
                "Author names, affiliations, correspondence details, funding, "
                "competing-interest disclosures, and the CRediT statement are "
                "withheld from this file for double-blind review. They are supplied "
                "in the separate non-anonymised title page.",
            )
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.save(ANON)


def add_before(
    before_paragraph,
    heading: str,
    text: str,
) -> None:
    heading_paragraph = before_paragraph.insert_paragraph_before()
    replace_paragraph(heading_paragraph, heading, bold=True)
    text_paragraph = before_paragraph.insert_paragraph_before()
    replace_paragraph(text_paragraph, text)


def revise_identified() -> None:
    doc = Document(IDENT)
    normalize_document(doc)
    update_common(doc)

    for paragraph in list(doc.paragraphs):
        text = paragraph.text.strip()
        if text == "Conflicts of interest":
            replace_paragraph(paragraph, "Competing interests", bold=True)
        elif text == "Author contributions (CRediT)":
            replace_paragraph(paragraph, "Authors' contributions", bold=True)
        elif text.startswith("[Use one sentence. If funded:"):
            replace_paragraph(
                paragraph,
                "AUTHOR INPUT REQUIRED. Insert the factual funding statement. "
                "If no specific funding was received, use: “This research received "
                "no specific grant from any funding agency in the public, commercial, "
                "or not-for-profit sectors.” Include a funder-role sentence only when "
                "a funder exists.",
            )
        elif text.startswith("The authors declare that they have no known competing"):
            replace_paragraph(
                paragraph,
                "AUTHOR CONFIRMATION REQUIRED. Proposed statement after confirmation "
                "by every author: “The authors declare that they have no known "
                "competing financial interests or personal relationships that could "
                "have appeared to influence the work reported in this paper. No author "
                "has a financial relationship with PhysioNet, Beth Israel Deaconess "
                "Medical Center, or the maintainers of MIMIC-IV.”",
            )
        elif text.startswith("Jiahao Hu:"):
            replace_paragraph(
                paragraph,
                "AUTHOR CONFIRMATION REQUIRED. Proposed CRediT roles: Jiahao Hu — "
                "Conceptualization, Methodology, Software, Formal analysis, "
                "Validation, Visualization, Writing – original draft. "
                "[Author 2] — Data curation, Investigation, Writing – review & editing. "
                "[Corresponding author] — Conceptualization, Supervision, "
                "Writing – review & editing. Confirm or revise every role, and add "
                "Funding acquisition only if applicable.",
            )
        elif text.startswith("MIMIC-IV v3.1 is distributed by PhysioNet"):
            replace_paragraph(
                paragraph,
                "MIMIC-IV v3.1 is distributed by PhysioNet to credentialed users "
                "under a data use agreement. Analytic code, configuration files, "
                "audit scripts, figure source code, and aggregate outputs will be "
                "available at [PUBLIC GITHUB URL TO BE INSERTED AFTER DEPOSITION]. "
                "An archived release with DOI [ARCHIVE DOI TO BE INSERTED] will be "
                "deposited before submission. Individual-level records cannot be "
                "shared by the authors.",
            )
        elif text.startswith("Secondary analysis of a de-identified"):
            replace_paragraph(
                paragraph,
                "Secondary analysis of a de-identified, credentialed database. No "
                "prospective recruitment, biological sampling, or patient contact "
                "occurred. [INSTITUTIONAL DETERMINATION TO BE INSERTED: use the exact "
                "IRB/exemption wording and reference number, if assigned, supplied by "
                "the authors' institution.]",
            )
        elif text.startswith("[Optional. The MIMIC-IV database"):
            replace_paragraph(
                paragraph,
                "The MIMIC-IV database is maintained by the MIT Laboratory for "
                "Computational Physiology. No endorsement by the maintainers is implied.",
            )

    ethics_heading = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.strip() == "Ethics approval and consent to participate"
    )
    add_before(
        ethics_heading,
        "Code availability",
        "The analysis code, tests, configuration, audit scripts, figure source code, "
        "and aggregate results are included in the reproducibility package. The "
        "public repository URL and archived DOI are listed under Data availability.",
    )

    ai_heading = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.strip().startswith("Declaration of generative AI")
    )
    add_before(ai_heading, "Consent for publication", "Not applicable.")
    add_before(ai_heading, "Clinical trial number", "Not applicable.")

    doc.core_properties.author = "Jiahao Hu"
    doc.core_properties.last_modified_by = "Jiahao Hu"
    doc.save(IDENT)


def main() -> None:
    revise_anonymous()
    revise_identified()
    print("Revised title pages.")


if __name__ == "__main__":
    main()
