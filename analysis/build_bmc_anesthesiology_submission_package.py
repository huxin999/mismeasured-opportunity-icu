"""Build a BMC Anesthesiology Research Article submission package."""

from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
SOURCE_PDF = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.pdf"
SOURCE_TITLE = PACK / "submission_Annals_of_Intensive_Care" / "Title_Page_Identified_Final.docx"
OUT = PACK / "submission_BMC_Anesthesiology"
FIGURES = OUT / "Figures"
REVIEW = OUT / "Author_Review_Copy"
REVIEW_MANUSCRIPT = REVIEW / "BMC_Manuscript_With_Figures.docx"

TITLE = (
    "Mismeasured Opportunity: How Exposure Definition Shapes Estimates of "
    "Documented ICU Rehabilitation and Days Outside Observed Acute Care"
)


def set_run_font(run, size: float = 11, bold: bool | None = None) -> None:
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def replace_paragraph(paragraph, text: str) -> None:
    paragraph.text = text
    if paragraph.runs:
        set_run_font(paragraph.runs[0])


def insert_before(paragraph, text: str):
    new_p = paragraph.insert_paragraph_before("")
    new_p.add_run(text)
    set_run_font(new_p.runs[0])
    return new_p


def set_cell(cell, text: str, bold: bool = False) -> None:
    cell.text = ""
    run = cell.paragraphs[0].add_run(text)
    set_run_font(run, size=9, bold=bold)


def apply_three_line(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH", "insideV", "left", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single" if edge in {"top", "bottom"} else "nil")
        if edge in {"top", "bottom"}:
            element.set(qn("w:sz"), "8")
            element.set(qn("w:color"), "000000")
        borders.append(element)
    tbl_pr.append(borders)
    for cell in table.rows[0].cells:
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_borders = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:color"), "000000")
        tc_borders.append(bottom)
        tc_pr.append(tc_borders)


def build_manuscript() -> Path:
    target = OUT / "BMC_Manuscript.docx"
    shutil.copy2(SOURCE, target)
    document = Document(target)

    data_text = (
        "Credentialed patient-level MIMIC-IV v3.1 records are available from "
        "PhysioNet under its data-use agreement and are not redistributed. "
        "Non-sensitive aggregate results, figure source data, and a reproduction "
        "guide are available from the corresponding author upon reasonable request "
        "and will be deposited in a public repository following institutional "
        "approval and acceptance."
    )
    code_text = (
        "The analysis code, R figure-generation scripts, tests, configuration, "
        "audit scripts, and aggregate results are available from the corresponding "
        "author upon reasonable request and will be deposited publicly following "
        "institutional approval and acceptance."
    )
    paragraphs = document.paragraphs
    for i, paragraph in enumerate(paragraphs):
        if paragraph.text.strip() == "Data availability":
            replace_paragraph(paragraph, "Availability of data and materials")
            replace_paragraph(paragraphs[i + 1], data_text)
        if paragraph.text.strip() == "Code availability":
            replace_paragraph(paragraphs[i + 1], code_text)

    # BMC requires LLM assistance to be documented in Methods.
    ethics_heading = next(
        p for p in document.paragraphs if p.text.strip() == "Ethics and data availability"
    )
    insert_before(
        ethics_heading,
        "Generative artificial intelligence assistance: OpenAI Codex was used to "
        "support code development, analysis documentation, language editing, and "
        "reference consistency checks. No patient-level records were provided to "
        "the AI service. The author reviewed and edited all output and takes full "
        "responsibility for the publication.",
    )
    document.save(target)
    return target


def create_author_review_copy(manuscript: Path) -> Path:
    """Preserve the embedded-figure version for reading only."""
    REVIEW.mkdir(parents=True, exist_ok=True)
    shutil.copy2(manuscript, REVIEW_MANUSCRIPT)
    review_document = Document(REVIEW_MANUSCRIPT)
    heading = next(
        paragraph
        for paragraph in review_document.paragraphs
        if paragraph.text.strip() == "Figures"
    )
    if not heading.runs:
        heading.add_run("Figure legends")
    else:
        heading.runs[0].text = "Figure legends"
        for run in heading.runs[1:]:
            run.text = ""
    review_document.save(REVIEW_MANUSCRIPT)
    return REVIEW_MANUSCRIPT


def remove_figures_from_submission_manuscript(manuscript: Path) -> Path:
    """Keep figure captions in the main file and remove six figure bodies."""
    document = Document(manuscript)
    paragraphs = list(document.paragraphs)
    heading_index = next(
        index
        for index, paragraph in enumerate(paragraphs)
        if paragraph.text.strip() == "Figures"
    )
    acknowledgement_index = next(
        index
        for index, paragraph in enumerate(paragraphs)
        if paragraph.text.strip() == "Acknowledgements"
    )
    if acknowledgement_index <= heading_index:
        raise RuntimeError("Unexpected BMC manuscript section order")

    relationships_to_drop: set[str] = set()
    removed = 0
    for paragraph in paragraphs[heading_index + 1 : acknowledgement_index]:
        blips = paragraph._p.xpath(".//a:blip")
        if not blips:
            continue
        for blip in blips:
            relationship_id = blip.get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/"
                "relationships}embed"
            )
            if relationship_id:
                relationships_to_drop.add(relationship_id)
        element = paragraph._element
        element.getparent().remove(element)
        removed += 1

    if removed != 6 or len(relationships_to_drop) != 6:
        raise RuntimeError(
            "Expected six embedded manuscript figures, "
            f"found {removed} paragraphs and {len(relationships_to_drop)} relationships"
        )

    heading = paragraphs[heading_index]
    if not heading.runs:
        heading.add_run("Figure legends")
    else:
        heading.runs[0].text = "Figure legends"
        for run in heading.runs[1:]:
            run.text = ""

    for relationship_id in relationships_to_drop:
        document.part.drop_rel(relationship_id)
    document.save(manuscript)
    return manuscript


def build_title_page() -> Path:
    target = OUT / "BMC_Title_Page.docx"
    shutil.copy2(SOURCE_TITLE, target)
    document = Document(target)
    for i, paragraph in enumerate(document.paragraphs):
        text = paragraph.text.strip()
        if "containing 4 supplementary tables" in text:
            replace_paragraph(
                paragraph,
                text.replace(
                    "containing 4 supplementary tables",
                    "containing 6 supplementary tables",
                ),
            )
        if text.startswith("MIMIC-IV v3.1 is distributed"):
            replace_paragraph(
                paragraph,
                "Credentialed patient-level MIMIC-IV v3.1 records are available "
                "from PhysioNet under its data-use agreement and are not "
                "redistributed. Aggregate results, figure source data, and analysis "
                "materials are available from the corresponding author upon "
                "reasonable request and will be deposited publicly after approval "
                "and acceptance.",
            )
        if text.startswith("The analysis code, R figure-generation scripts"):
            replace_paragraph(
                paragraph,
                "Analysis code, R scripts, tests, audit materials, and aggregate "
                "results are available from the corresponding author upon "
                "reasonable request and will be deposited publicly after approval "
                "and acceptance.",
            )
    document.save(target)
    return target


def build_cover_letter() -> Path:
    target = OUT / "BMC_Cover_Letter.docx"
    document = Document()
    section = document.sections[0]
    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)

    def para(text: str, *, bold: bool = False, align=None) -> None:
        p = document.add_paragraph()
        run = p.add_run(text)
        set_run_font(run, size=11, bold=bold)
        if align is not None:
            p.alignment = align
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.15

    para("Dear Editor,", bold=True)
    para(
        f"We submit “{TITLE}” for consideration as a Research Article in "
        "BMC Anesthesiology."
    )
    para(
        "The study addresses measurement of ICU rehabilitation using electronic "
        "health records. It distinguishes algorithm-defined TEAM candidate days, "
        "bed-level documentation, absent activity records, and documented "
        "out-of-bed activity."
    )
    para(
        "The stable finding was a large gap in documented out-of-bed activity. "
        "Documentation-policy estimates ranged from 2.01 to 13.05 "
        "acute-system-free days and depended strongly on strategy intensity, "
        "effective support, and care-documentation intensity. The strict "
        "estimate had limited effective support."
    )
    para(
        "The manuscript includes structured validation, full two-stage bootstrap "
        "inference, weight-stability analyses, selection support diagnostics, "
        "missing-record bounds, component-level SOFA analyses, care and "
        "trajectory stress tests, and structured-marker misclassification "
        "scenarios. The interpretations remain limited to documented ICU care "
        "within the record-complete cohort."
    )
    para(
        "The study used de-identified MIMIC-IV v3.1 data under PhysioNet "
        "credentialed access and followed STROBE, RECORD, and RECORD-PE "
        "principles. Patient-level data are not redistributed. Aggregate results "
        "and analysis materials will be made publicly available following "
        "institutional approval and acceptance."
    )
    para(
        "The manuscript is not under consideration elsewhere, and the authors "
        "declare no competing interests."
    )
    para("Thank you for considering our work.")
    para("Sincerely,")
    para("Jiahao Hu")
    para("Department of Rehabilitation Medicine")
    para("The Second Affiliated Hospital of Dalian Medical University")
    para("Dalian, Liaoning, China")
    document.save(target)
    return target


def build_strobe_checklist() -> Path:
    target = OUT / "STROBE_RECORD_PE_Checklist.docx"
    document = Document()
    heading = document.add_paragraph()
    run = heading.add_run("STROBE and RECORD-PE Reporting Checklist")
    set_run_font(run, size=14, bold=True)
    intro = document.add_paragraph()
    set_run_font(
        intro.add_run(
            "Checklist for a retrospective cohort study using routinely collected "
            "electronic health records."
        ),
        size=10,
    )
    rows = [
        ("1a/b", "Title and structured abstract", "Title page; Abstract"),
        ("2", "Scientific background and rationale", "Introduction"),
        ("3", "Specific objectives and hypotheses", "Introduction; Figure 1"),
        ("4", "Study design", "Methods: Design"),
        ("5", "Setting and data source", "Methods: Design and cohort"),
        ("6", "Participants and eligibility", "Methods: Cohort; Figures 1–2; Table 1"),
        ("7", "Exposure, outcome and covariates", "Methods: states, outcomes and covariates"),
        ("8", "Data sources and measurement", "Methods; Supplementary Table S1"),
        ("9", "Bias and measurement limitations", "Methods; Discussion; Limitations"),
        ("10", "Study size and support", "Results; Tables 1–3; Supplementary Tables S3, S5–S6"),
        ("11", "Quantitative variables", "Methods: thresholds and continuous covariates"),
        ("12", "Statistical methods", "Methods: statistical analysis; Supplementary Methods"),
        ("13", "Participant flow", "Results; Figures 1–2"),
        ("14", "Descriptive data", "Table 1; Figure 3"),
        ("15", "Outcome data", "Results; Table 2"),
        ("16", "Main results and uncertainty", "Results; Tables 2–4; Figures 4–5"),
        ("17", "Other and sensitivity analyses", "Table 3; Figure 6; Supplementary Tables S5–S6"),
        ("18", "Key results", "Results; Discussion"),
        ("19", "Limitations", "Discussion; Limitations"),
        ("20", "Interpretation", "Discussion"),
        ("21", "Generalisability", "Discussion; Limitations"),
        ("22", "Funding", "Declarations"),
        ("RECORD 6.1", "Codes and algorithms used to identify participants", "Methods; protocol"),
        ("RECORD 6.2", "Cleaning, linkage, validation and quality control", "Methods; Supplementary Methods"),
        ("RECORD 7.1", "Selection and missing-data mechanisms", "Methods; Results; Supplementary Table S6"),
        ("RECORD 12.1", "Access to protocol, code and algorithms", "Availability statement"),
        ("RECORD-PE", "Exposure, care-intensity and validation reporting", "Methods; Table 4; Supplementary Tables S5–S6"),
    ]
    table = document.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(["Item", "Topic", "Location in manuscript/supplement"]):
        set_cell(table.rows[0].cells[i], text, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            set_cell(cells[i], text)
    apply_three_line(table)
    document.save(target)
    return target


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    manuscript = build_manuscript()
    review_manuscript = create_author_review_copy(manuscript)
    remove_figures_from_submission_manuscript(manuscript)
    title_page = build_title_page()
    cover = build_cover_letter()
    strobe = build_strobe_checklist()

    shutil.copy2(PACK / "CLINIC_Supplementary_Materials_V3.docx", OUT / "Supplementary_Materials.docx")
    shutil.copy2(PACK / "CLINIC_Supplementary_Materials_V3.pdf", OUT / "Supplementary_Materials.pdf")
    figure_names = [
        "figure1_technical_roadmap.pdf",
        "figure2_funnel_and_area.pdf",
        "figure3_heatmap_and_mro_distribution.pdf",
        "figure4_lollipop_and_bubbles.pdf",
        "figure5_robustness_dumbbell.pdf",
        "figure6_negative_controls_and_dilution.pdf",
    ]
    for i, name in enumerate(figure_names, 1):
        shutil.copy2(PACK / "figures" / name, FIGURES / f"Figure{i}.pdf")
    print(manuscript)
    print(review_manuscript)
    print(title_page)
    print(cover)
    print(strobe)


if __name__ == "__main__":
    main()
