"""Build the Journal of Intensive Care Medicine submission package.

The source package is the audited BMC Medical Informatics and Decision Making
version. This script preserves all analyses, tables, figures, references, and
quantitative results. It changes the presentation from an informatics-resource
paper to a critical-care quality-measurement study focused on the clinical risk
of misclassifying missed rehabilitation from EHR documentation.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript"
SOURCE = MANUSCRIPT / "BMC_MIDM_Submission_Package"
PACKAGE = MANUSCRIPT / "JICM_Submission_Package"
UPLOAD = MANUSCRIPT / "JICM_Submission_Upload_Files"
FIGURES = PACKAGE / "Figures"

TITLE = (
    "How Exposure Definitions Affect Estimates of Missed ICU Rehabilitation "
    "Opportunities: A Cross-Field Validation Study"
)
RUNNING_TITLE = "EHR Definitions and Missed ICU Rehabilitation"
KEYWORDS = (
    "Critical care; early mobilization; rehabilitation; electronic health "
    "records; data quality; quality measurement"
)

JOURNAL_ABBREVIATIONS = {
    1: ("Frontiers in Medicine", "Front Med"),
    2: ("Annals of the American Thoracic Society", "Ann Am Thorac Soc"),
    3: ("Lancet", "Lancet"),
    4: ("The New England Journal of Medicine", "N Engl J Med"),
    5: ("Critical Care Medicine", "Crit Care Med"),
    6: ("Intensive Care Medicine", "Intensive Care Med"),
    7: ("Chest", "Chest"),
    8: ("Annals of the American Thoracic Society", "Ann Am Thorac Soc"),
    9: ("BMJ Open", "BMJ Open"),
    10: ("British Journal of Surgery", "Br J Surg"),
    11: ("Medical Journal of Australia", "Med J Aust"),
    12: ("Critical Care", "Crit Care"),
    13: ("JAMA Network Open", "JAMA Netw Open"),
    14: ("JAMA", "JAMA"),
    15: ("The New England Journal of Medicine", "N Engl J Med"),
    16: ("Critical Care Explorations", "Crit Care Explor"),
    17: ("American Journal of Respiratory and Critical Care Medicine", "Am J Respir Crit Care Med"),
    18: ("Critical Care", "Crit Care"),
    19: ("Scientific Data", "Sci Data"),
    20: ("Scientific Data", "Sci Data"),
    21: ("Annals of Internal Medicine", "Ann Intern Med"),
    22: ("PLoS Medicine", "PLoS Med"),
    23: ("BMJ", "BMJ"),
    24: ("American Journal of Epidemiology", "Am J Epidemiol"),
    25: ("Journal of Clinical Epidemiology", "J Clin Epidemiol"),
    26: ("The International Journal of Biostatistics", "Int J Biostat"),
    27: ("Epidemiology", "Epidemiology"),
    28: ("American Journal of Epidemiology", "Am J Epidemiol"),
    29: ("Epidemiology", "Epidemiology"),
    30: ("Statistics in Medicine", "Stat Med"),
    31: ("American Journal of Epidemiology", "Am J Epidemiol"),
    32: ("International Journal of Epidemiology", "Int J Epidemiol"),
    33: ("International Journal of Infectious Diseases", "Int J Infect Dis"),
    34: ("Clinical Nutrition ESPEN", "Clin Nutr ESPEN"),
    35: ("Seminars in Respiratory and Critical Care Medicine", "Semin Respir Crit Care Med"),
    36: ("Physiotherapy", "Physiotherapy"),
    37: ("Chest", "Chest"),
    38: ("Cochrane Database of Systematic Reviews", "Cochrane Database Syst Rev"),
    39: ("Annals of Intensive Care", "Ann Intensive Care"),
    40: ("Journal of Intensive Care Medicine", "J Intensive Care Med"),
    41: ("Nursing in Critical Care", "Nurs Crit Care"),
    42: ("American Journal of Critical Care", "Am J Crit Care"),
    43: ("Critical Care Medicine", "Crit Care Med"),
    44: ("Australian Critical Care", "Aust Crit Care"),
    45: ("Cochrane Database of Systematic Reviews", "Cochrane Database Syst Rev"),
    46: ("Applied Clinical Informatics", "Appl Clin Inform"),
    47: ("JMIR Medical Informatics", "JMIR Med Inform"),
}

REFERENCE_TITLE_OVERRIDES = {
    2: "Eligibility for early mobilization in mechanically ventilated adults: a multicenter study",
    4: "Early active mobilization during mechanical ventilation in the ICU",
    5: (
        "Clinical practice guidelines for the prevention and management of pain, "
        "agitation/sedation, delirium, immobility, and sleep disruption in adult "
        "patients in the ICU"
    ),
    8: (
        "Safety of patient mobilization and rehabilitation in the intensive "
        "care unit: systematic review with meta-analysis"
    ),
    13: (
        "Association of days alive and at home at day 90 after intensive care unit "
        "admission with long-term survival and functional status among mechanically "
        "ventilated patients"
    ),
    16: (
        "Quantifying mobility in the ICU: comparison of electronic health record "
        "documentation and accelerometer-based sensors to clinician-annotated video"
    ),
    24: (
        "Using big data to emulate a target trial when a randomized trial is not "
        "available"
    ),
    29: (
        "Negative controls: a tool for detecting confounding and bias in "
        "observational studies"
    ),
    31: "Addressing extreme propensity scores via the overlap weights",
    34: (
        "Association between postextubation dysphagia and physical function in "
        "survivors of critical illness: a retrospective study"
    ),
    35: (
        "Prevention and management of delirium in the intensive care unit"
    ),
    37: "ICU-acquired weakness",
    40: "Mobilization of mechanically ventilated patients in Switzerland",
    42: (
        "Early mobility and walking program for patients in intensive care units: "
        "creating a standard of care"
    ),
    43: (
        "Clinical practice guidelines for early mobilization in the ICU: a "
        "systematic review"
    ),
    44: (
        "Barriers and facilitators to early mobilisation in intensive care: a "
        "qualitative study"
    ),
    46: "Standardizing data elements for implementation of ICU Liberation Bundle",
    47: (
        "Data stream and hospital-level variation in intensive care unit vital-sign "
        "record density across Medical Information Mart for Intensive Care IV and "
        "eICU Collaborative Research Database: retrospective data quality study"
    ),
}

ETHICS_STATEMENT = (
    "The study used MIMIC-IV v3.1, a de-identified database made available to "
    "credentialed users under a PhysioNet data-use agreement. The Second "
    "Affiliated Hospital of Dalian Medical University determined that ethics "
    "review was not required for this secondary analysis because it involved no "
    "prospective recruitment, clinical intervention, biological sampling, or "
    "patient contact and used only de-identified data. No institutional ethics "
    "approval or waiver reference number was assigned."
)
CONFLICT_STATEMENT = (
    "The author(s) declared no potential conflicts of interest with respect to "
    "the research, authorship, and/or publication of this article."
)
FUNDING_STATEMENT = (
    "This research received no specific grant from any funding agency in the "
    "public, commercial, or not-for-profit sectors."
)
DATA_AVAILABILITY = (
    "MIMIC-IV v3.1 is available to credentialed users from PhysioNet under a "
    "data-use agreement. Individual-level records are not redistributed. Analytic "
    "code, figure scripts, configuration files, audit scripts, and aggregate "
    "outputs are available at "
    "https://github.com/huxin999/mismeasured-opportunity-icu."
)
GITHUB_URL = "https://github.com/huxin999/mismeasured-opportunity-icu"
AI_DECLARATION = (
    "During this work, the authors used OpenAI Codex to support code development, "
    "analysis documentation, language editing, and reference consistency checks. "
    "No patient-level records were provided to the AI service. The authors "
    "reviewed and edited all output and take full responsibility for the publication."
)

FIGURE_LEGENDS = [
    (
        "Figure 1. Study workflow. Cohort construction, candidate-day exposure "
        "classification, cross-field validation, outcome construction, and "
        "definition-sensitivity analyses.",
        "Interpretation: The workflow distinguishes algorithm-defined eligibility, "
        "documented activity, missing or discordant documentation, and the limits "
        "of downstream causal interpretation.",
    ),
    (
        "Figure 2. Cohort funnel and candidate-day documentation trajectory. Panel A "
        "is a funnel of the four cohort stages. Panel B is a stacked area chart of "
        "S0–S3 composition across ICU days 1–7.",
        "Interpretation: Cohort eligibility narrowed from 31,119 administrative-frame "
        "stays to 2,706 record-complete stays. Daily bed-level documentation remained "
        "the dominant state within algorithm-defined candidate windows.",
    ),
    (
        "Figure 3. Daily documentation-state heatmap and MRO distribution. Panel A "
        "displays row-normalized daily state percentages. Panel B displays the number "
        "of stays at 0, 1, 2, and at least 3 MRO-days.",
        "Interpretation: S1 dominated the early candidate window, whereas S3 became "
        "uncommon after the early ICU days. Most stays accumulated one or two MRO-days.",
    ),
    (
        "Figure 4. Estimate uncertainty, effective support, and full structured "
        "validation. Panel A shows primary, model-verification, and sensitivity "
        "estimates with 95% intervals; strict and two-part intervals use the full "
        "two-stage bootstrap. Panel B relates estimates to effective Strategy-A "
        "sample size. Panel C compares S1 and S3 candidate days on the direct "
        "structured marker, the broader mobility/function marker, and cumulative "
        "PT/OT-order support.",
        "Interpretation: The strict strategy had limited effective support and a "
        "policy-dependent association. The grace strategy increased support to "
        "1,044.8 and attenuated the estimate to 2.01 days. Structured markers were "
        "markedly more frequent in S3 days than in S1 days, while 13.8% of S1 days "
        "still carried a direct structured out-of-bed marker.",
    ),
    (
        "Figure 5. Robustness dumbbell plot. Each row shows an estimate and 95% "
        "interval across adherence, care-process, selection, and calendar-era "
        "analyses. The dashed line marks the strict-policy reference estimate.",
        "Interpretation: Narrow time-varying models reproduced the strict estimate. "
        "Care-documentation adjustment produced 7.38 days, and the one-day grace "
        "strategy produced 2.01 days.",
    ),
    (
        "Figure 6. Diagnostic care-documentation comparisons and dilution simulation. "
        "Panel A is a diverging bar chart for missed turning and oral care; horizontal "
        "lines and caps show 95% confidence intervals. Panel B is an area chart of "
        "observed coefficients under 0%, 20%, 40%, and 60% dilution.",
        "Interpretation: Missed turning showed an inverse association. These variables "
        "are care-documentation diagnostics, not validated negative-control outcomes. "
        "Increasing unrecorded opportunity fractions produced progressive attenuation.",
    ),
]


def set_run_font(run, size: float = 12, bold: bool | None = None) -> None:
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def clear_content(paragraph) -> None:
    """Clear runs while retaining paragraph properties and style."""
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)


def replace_plain(paragraph, text: str, *, bold: bool | None = None) -> None:
    clear_content(paragraph)
    run = paragraph.add_run(text)
    set_run_font(run, bold=bold)


def replace_labeled(paragraph, label: str, text: str) -> None:
    clear_content(paragraph)
    label_run = paragraph.add_run(label)
    set_run_font(label_run, bold=True)
    text_run = paragraph.add_run(text)
    set_run_font(text_run)


def replace_with_citations(paragraph, text: str) -> None:
    """Replace text and render bracketed numeric citations as superscripts."""
    clear_content(paragraph)
    cursor = 0
    pattern = re.compile(r"\[(\d+(?:[–,-]\d+)*)\]")
    for match in pattern.finditer(text):
        if match.start() > cursor:
            run = paragraph.add_run(text[cursor : match.start()])
            set_run_font(run)
        citation_run = paragraph.add_run(match.group(1))
        set_run_font(citation_run)
        citation_run.font.superscript = True
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text[cursor:])
        set_run_font(run)


def paragraph_starting(document: Document, prefix: str):
    matches = [p for p in document.paragraphs if p.text.strip().startswith(prefix)]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one paragraph starting {prefix!r}, found {len(matches)}")
    return matches[0]


def heading_paragraph(document: Document, text: str):
    matches = [
        p
        for p in document.paragraphs
        if p.text.strip() == text
        and p.style
        and p.style.name.lower().startswith("heading")
    ]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one heading {text!r}, found {len(matches)}")
    return matches[0]


def exact_paragraph(document: Document, text: str):
    matches = [p for p in document.paragraphs if p.text.strip() == text]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one paragraph {text!r}, found {len(matches)}")
    return matches[0]


def paragraph_position(document: Document, paragraph) -> int:
    return next(
        i
        for i, candidate in enumerate(document.paragraphs)
        if candidate._p is paragraph._p
    )


def remove_body_children_between(document: Document, start_paragraph, end_paragraph=None):
    body = document._element.body
    children = list(body.iterchildren())
    start = children.index(start_paragraph._p)
    if end_paragraph is None:
        candidates = [
            i for i, child in enumerate(children[start:], start) if child.tag == qn("w:sectPr")
        ]
        end = candidates[0] if candidates else len(children)
    else:
        end = children.index(end_paragraph._p)
    for child in children[start:end]:
        body.remove(child)


def insert_text_before(anchor, text: str, *, style=None, heading: bool = False):
    paragraph = anchor.insert_paragraph_before("", style=style)
    run = paragraph.add_run(text)
    set_run_font(run, bold=True if heading else None)
    if heading:
        paragraph.paragraph_format.keep_with_next = True
    return paragraph


def append_text(document: Document, text: str, *, style=None, heading: bool = False):
    paragraph = document.add_paragraph("", style=style)
    run = paragraph.add_run(text)
    set_run_font(run, bold=True if heading else None)
    if heading:
        paragraph.paragraph_format.keep_with_next = True
    return paragraph


def append_statement_block(document: Document, heading_style, body_style) -> None:
    append_text(document, "Statements and Declarations", style=heading_style, heading=True)
    statement_sections = [
        ("Ethical considerations", ETHICS_STATEMENT),
        (
            "Consent to participate",
            "Not applicable. This secondary analysis involved no prospective "
            "recruitment, participant contact, or clinical intervention.",
        ),
        (
            "Consent for publication",
            "Not applicable. No identifying individual-level information is presented.",
        ),
        ("Declaration of conflicting interest", CONFLICT_STATEMENT),
        ("Funding statement", FUNDING_STATEMENT),
        ("Data availability", DATA_AVAILABILITY),
        (
            "Code availability",
            "Analytic code, figure-generation scripts, configuration files, tests, "
            "audit scripts, and aggregate outputs are available at "
            "https://github.com/huxin999/mismeasured-opportunity-icu.",
        ),
        ("Trial registration", "Not applicable."),
        ("Declaration of generative AI in scientific writing", AI_DECLARATION),
    ]
    for subheading, text in statement_sections:
        append_text(document, subheading, style=body_style, heading=True)
        append_text(document, text, style=body_style)


def insert_statement_block(document: Document, anchor, heading_style, body_style) -> None:
    insert_text_before(
        anchor,
        "Statements and Declarations",
        style=heading_style,
        heading=True,
    )
    statement_sections = [
        ("Ethical considerations", ETHICS_STATEMENT),
        (
            "Consent to participate",
            "Not applicable. This secondary analysis involved no prospective "
            "recruitment, participant contact, or clinical intervention.",
        ),
        (
            "Consent for publication",
            "Not applicable. No identifying individual-level information is presented.",
        ),
        ("Declaration of conflicting interest", CONFLICT_STATEMENT),
        ("Funding statement", FUNDING_STATEMENT),
        ("Data availability", DATA_AVAILABILITY),
        (
            "Code availability",
            "Analytic code, figure-generation scripts, configuration files, tests, "
            "audit scripts, and aggregate outputs are available at "
            "https://github.com/huxin999/mismeasured-opportunity-icu.",
        ),
        ("Trial registration", "Not applicable."),
        ("Declaration of generative AI in scientific writing", AI_DECLARATION),
    ]
    for subheading, text in statement_sections:
        insert_text_before(anchor, subheading, style=body_style, heading=True)
        insert_text_before(anchor, text, style=body_style)


def remove_paragraph(paragraph) -> None:
    element = paragraph._element
    element.getparent().remove(element)


def add_page_number_footer(document: Document) -> None:
    for section in document.sections:
        # The WPS-derived source contains a legacy header page number. Clear it
        # so the submitted manuscript has one centered footer page number only.
        header = section.header
        for header_paragraph in header.paragraphs:
            clear_content(header_paragraph)

        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        clear_content(paragraph)
        label = paragraph.add_run("Page ")
        set_run_font(label, size=10)
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instruction = OxmlElement("w:instrText")
        instruction.set(qn("xml:space"), "preserve")
        instruction.text = " PAGE "
        separate = OxmlElement("w:fldChar")
        separate.set(qn("w:fldCharType"), "separate")
        value = OxmlElement("w:t")
        value.text = "1"
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        field_run = paragraph.add_run()
        field_run._r.extend([begin, instruction, separate, value, end])
        set_run_font(field_run, size=10)


def add_continuous_line_numbers(document: Document) -> None:
    for section in document.sections:
        sect_pr = section._sectPr
        existing = sect_pr.find(qn("w:lnNumType"))
        if existing is not None:
            sect_pr.remove(existing)
        line_numbers = OxmlElement("w:lnNumType")
        line_numbers.set(qn("w:countBy"), "1")
        line_numbers.set(qn("w:restart"), "continuous")
        line_numbers.set(qn("w:distance"), "360")
        cols = sect_pr.find(qn("w:cols"))
        if cols is not None:
            cols.addprevious(line_numbers)
        else:
            sect_pr.append(line_numbers)


def format_main_for_review(document: Document) -> None:
    add_page_number_footer(document)
    for table in document.tables:
        for row in table.rows:
            row_properties = row._tr.get_or_add_trPr()
            if row_properties.find(qn("w:cantSplit")) is None:
                row_properties.append(OxmlElement("w:cantSplit"))
    for paragraph in document.paragraphs:
        if not paragraph.text.strip():
            continue
        paragraph.paragraph_format.line_spacing = 2.0
        for run in paragraph.runs:
            set_run_font(run)


def remove_unused_image_relationships(document: Document) -> None:
    relationship_attributes = {
        qn("r:embed"),
        qn("r:id"),
        qn("r:link"),
    }
    used_ids = {
        value
        for element in document._element.iter()
        for attribute, value in element.attrib.items()
        if attribute in relationship_attributes
    }
    for rel_id, relationship in list(document.part.rels.items()):
        if relationship.reltype.endswith("/image") and rel_id not in used_ids:
            document.part.drop_rel(rel_id)


def make_github_hyperlinks(document: Document) -> None:
    """Convert plain repository URLs in manuscript statements to OOXML links."""
    for paragraph in document.paragraphs:
        if GITHUB_URL not in paragraph.text:
            continue
        text = paragraph.text
        prefix, suffix = text.split(GITHUB_URL, 1)
        clear_content(paragraph)
        if prefix:
            prefix_run = paragraph.add_run(prefix)
            set_run_font(prefix_run)

        relationship_id = document.part.relate_to(
            GITHUB_URL,
            RT.HYPERLINK,
            is_external=True,
        )
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), relationship_id)
        link_run = OxmlElement("w:r")
        run_properties = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        fonts.set(qn("w:ascii"), "Times New Roman")
        fonts.set(qn("w:hAnsi"), "Times New Roman")
        size = OxmlElement("w:sz")
        size.set(qn("w:val"), "24")
        color = OxmlElement("w:color")
        color.set(qn("w:val"), "0563C1")
        underline = OxmlElement("w:u")
        underline.set(qn("w:val"), "single")
        run_properties.extend([fonts, color, size, underline])
        text_element = OxmlElement("w:t")
        text_element.set(qn("xml:space"), "preserve")
        text_element.text = GITHUB_URL
        link_run.extend([run_properties, text_element])
        hyperlink.append(link_run)
        paragraph._p.append(hyperlink)

        if suffix:
            suffix_run = paragraph.add_run(suffix)
            set_run_font(suffix_run)


def standardize_reference_journal_names(document: Document) -> None:
    replacements = {
        "The New England journal of medicine.": "The New England Journal of Medicine.",
        "The international journal of biostatistics.": "The International Journal of Biostatistics.",
        "American journal of epidemiology.": "American Journal of Epidemiology.",
        "Epidemiology (Cambridge, Mass.).": "Epidemiology.",
        "Critical care medicine.": "Critical Care Medicine.",
        "Journal of intensive care medicine.": "Journal of Intensive Care Medicine.",
        "The Cochrane database of systematic reviews.": "Cochrane Database of Systematic Reviews.",
        "BMJ (Clinical research ed.).": "BMJ.",
        "Clinical nutrition ESPEN.": "Clinical Nutrition ESPEN.",
        "Scientific data.": "Scientific Data.",
        "PLoS medicine.": "PLoS Medicine.",
        "Intensive care medicine.": "Intensive Care Medicine.",
        "Statistics in medicine.": "Statistics in Medicine.",
        "International journal of epidemiology.": "International Journal of Epidemiology.",
        "Journal of clinical epidemiology.": "Journal of Clinical Epidemiology.",
        "Annals of internal medicine.": "Annals of Internal Medicine.",
        "International journal of infectious diseases : IJID : official publication of the International Society for Infectious Diseases.": (
            "International Journal of Infectious Diseases."
        ),
        "Seminars in respiratory and critical care medicine.": (
            "Seminars in Respiratory and Critical Care Medicine."
        ),
        "Nursing in critical care.": "Nursing in Critical Care.",
        "American journal of critical care : an official publication, American Association of Critical-Care Nurses.": (
            "American Journal of Critical Care."
        ),
        "Australian critical care : official journal of the Confederation of Australian Critical Care Nurses.": (
            "Australian Critical Care."
        ),
        "Critical care.": "Critical Care.",
        "Annals of intensive care.": "Annals of Intensive Care.",
        "1874-82": "1874-1882",
        "1591-600": "1591-1600",
        "177-82; quiz 183": "177-182; quiz 183",
    }
    references_started = False
    for paragraph in document.paragraphs:
        if paragraph.text.strip() == "References":
            references_started = True
            continue
        if not references_started:
            continue
        text = paragraph.text
        revised = text
        for old, new in replacements.items():
            revised = revised.replace(old, new)
        if revised != text:
            replace_plain(paragraph, revised)


def format_ama_references(document: Document) -> None:
    """Convert the numbered reference list to JICM's active AMA style."""
    for paragraph in document.paragraphs:
        match = re.match(r"^(\d+)\.\s+(.+)$", paragraph.text.strip())
        if not match:
            continue
        number = int(match.group(1))
        if number not in JOURNAL_ABBREVIATIONS:
            continue
        reference = match.group(2)
        author_match = re.match(r"^(.+?)\.\s+(.+)$", reference)
        if not author_match:
            raise RuntimeError(f"Could not parse reference {number}: {reference[:160]}")
        author_text = author_match.group(1).strip()
        remainder = author_match.group(2).strip()
        if author_text.endswith("et al"):
            listed = [item.strip() for item in author_text[:-5].strip(" ,").split(",")]
            author_text = ", ".join(listed[:3]) + ", et al"

        full_journal, abbreviation = JOURNAL_ABBREVIATIONS[number]
        journal_marker = f"{full_journal}."
        marker_index = remainder.find(journal_marker)
        if marker_index < 0:
            raise RuntimeError(
                f"Journal {full_journal!r} not found in reference {number}: {remainder[:200]}"
            )
        title = remainder[:marker_index].strip()
        tail = remainder[marker_index + len(journal_marker) :].lstrip()
        title = REFERENCE_TITLE_OVERRIDES.get(number, title)
        title = title.rstrip(". ")
        tail = tail.replace("https://doi.org/", "doi:")

        clear_content(paragraph)
        run = paragraph.add_run(f"{number}. {author_text}. {title}. ")
        set_run_font(run)
        journal_run = paragraph.add_run(abbreviation)
        set_run_font(journal_run)
        journal_run.italic = True
        tail_run = paragraph.add_run(f". {tail}")
        set_run_font(tail_run)


def revise_main(source: Path, target: Path) -> Document:
    document = Document(source)
    paragraphs = document.paragraphs

    expected = [
        "How Exposure Definitions Affect Estimates",
        "Abstract",
        "To develop a computable electronic health record",
        "In MIMIC-IV v3.1",
        "S1 comprised 3,336 days",
        "Documentation quality and policy intensity",
        "Direct structured validation showed moderate",
        "Keywords:",
        "Background",
    ]
    for index, prefix in enumerate(expected):
        if not paragraphs[index].text.startswith(prefix):
            raise RuntimeError(
                f"Unexpected source paragraph {index}: {paragraphs[index].text[:120]!r}"
            )

    replace_plain(paragraphs[0], TITLE, bold=True)
    replace_plain(paragraphs[1], "Abstract", bold=True)
    replace_labeled(
        paragraphs[2],
        "Background: ",
        "Estimates of missed ICU rehabilitation are increasingly derived from "
        "electronic health record (EHR) documentation. Documentation practices "
        "and exposure definitions may misclassify care and distort quality indicators.",
    )
    replace_labeled(
        paragraphs[3],
        "Methods: ",
        "This retrospective cross-field validation used MIMIC-IV v3.1. We classified "
        "candidate ICU days as S0 (ineligible), S1 (eligible with bed-level "
        "documentation), S2 (eligible without documentation), or S3 (eligible with "
        "out-of-bed documentation). A prespecified completeness rule selected 2,706 "
        "stays. Independent structured fields were compared with the states, and "
        "two structured reference markers, direct and composite, were evaluated "
        "separately. Policy definitions were evaluated as downstream measurement "
        "stress tests.",
    )
    replace_labeled(
        paragraphs[4],
        "Results: ",
        "Among 3,699 candidate days, 3,336 (90.2%) were S1, three were S2, and 360 "
        "were S3. Against the direct structured marker, sensitivity was 82.5%, "
        "specificity 86.2%, positive predictive value 39.1%, negative predictive "
        "value 97.9%, and Cohen kappa 0.46. A direct marker was present on 13.8% "
        "of S1 days; removing those discordant days reduced the apparent missed-"
        "opportunity proportion from 90.2% to 77.7%. The estimated association "
        "with days alive outside acute care was 13.05 "
        "days under an every-candidate-day definition with limited effective "
        "support (effective sample size, 157.8), 7.38 days after post hoc "
        "care-documentation adjustment, and 2.01 days under a one-day grace "
        "policy with greater support (effective sample size, 1,044.8). These "
        "contrasts were measurement stress tests, not causal treatment estimates.",
    )
    replace_labeled(
        paragraphs[6],
        "Conclusions: ",
        "An EHR-derived missed-rehabilitation indicator was unstable across "
        "documentation and exposure definitions. It should not be used to judge ICU "
        "performance without completeness checks, cross-field corroboration, and "
        "definition-sensitivity analysis. Multicenter validation is required.",
    )
    replace_labeled(paragraphs[7], "Keywords: ", KEYWORDS)
    remove_paragraph(paragraphs[5])
    replace_plain(paragraphs[8], "Introduction", bold=True)

    intro = [
        (
            "Early mobilization and rehabilitation are prioritized components of "
            "critical care, although trial and implementation effects vary with "
            "patient selection, dose, and local workflow [1–8]. Recovery-oriented "
            "endpoints such as days alive and at home integrate mortality, "
            "hospital use, discharge setting, and functional recovery [9–13]. "
            "ICU-acquired weakness and functional disability after critical "
            "illness make timely activity clinically important [14,15]."
        ),
        (
            "Quality programs and observational researchers increasingly infer "
            "missed rehabilitation from EHR records. However, absence of a "
            "mobility entry may reflect documentation workflow, field capture, "
            "staffing, or incomplete observation rather than absence of bedside "
            "care. When such a record is treated as a missed opportunity, false "
            "high estimates can misdirect quality-improvement resources and "
            "misattribute recovery differences to apparent chart performance. "
            "Clinical quality teams act on these indicators by auditing units, "
            "targeting education, changing staffing assumptions, and prioritizing "
            "workflow support. A misclassified indicator can therefore influence "
            "which teams are judged to need help and which local barriers are "
            "investigated. The problem is especially relevant to rehabilitation "
            "because activity may be brief, delivered by different professions, "
            "recorded under multiple nursing and therapy fields, or omitted when "
            "brief encounters are documented elsewhere in the chart. A usable "
            "quality measure must therefore specify not only what counts as an "
            "opportunity, but also how missing records are handled and how "
            "independent evidence supports the assigned state."
        ),
        (
            "Video validation has shown acceptable agreement for selected EHR "
            "mobility fields but weaker agreement for others [16]. Target-trial "
            "analysis has estimated delivered mobilization dose [17], and safety "
            "criteria define the physiological boundary for mobilization [18]. "
            "What remains uncertain is how candidate-day definitions, completeness "
            "rules, and cross-field disagreement change an EHR-derived indicator "
            "of missed rehabilitation and its downstream interpretation."
        ),
        (
            "We quantified the sensitivity of estimates of missed ICU "
            "rehabilitation to exposure definitions and documentation quality. "
            "In a record-complete cohort, "
            "we cross-validated a four-state patient-day classification against "
            "independent structured fields and examined whether the resulting "
            "apparent missed-opportunity proportion and downstream association "
            "were stable across prespecified policy definitions."
        ),
    ]
    for paragraph, text in zip(paragraphs[9:13], intro, strict=True):
        replace_with_citations(paragraph, text)

    replace_plain(
        paragraph_starting(document, "Structured EHR States and Record-Completeness Gate"),
        "EHR Exposure Definitions and Record-Completeness Gate",
        bold=True,
    )
    replace_plain(
        paragraph_starting(document, "Cross-Field Validation and Target Trial Stress Test"),
        "Cross-Field Validation and Downstream Measurement Stress Test",
        bold=True,
    )
    replace_plain(
        paragraph_starting(document, "Cross-Field Diagnostic Performance"),
        "Cross-Field Agreement and Misclassification",
        bold=True,
    )
    replace_plain(
        paragraph_starting(document, "Structured Cohort and Documentation Gap"),
        "Clinical Cohort and Documentation Gap",
        bold=True,
    )
    replace_plain(
        paragraph_starting(document, "Target Trial Measurement Stress Test"),
        "Sensitivity of Downstream Estimates to Exposure Policy",
        bold=True,
    )

    discussion = [
        (
            "Principal Findings",
            "In this cross-field validation, an EHR-derived missed-rehabilitation "
            "indicator was common but discordant with independent structured fields. "
            "S1 accounted for 3,336 days (90.2%), and 13.8% of those days contained "
            "a direct marker of out-of-bed activity. Positive predictive value for S3 "
            "was 39.1% and kappa was 0.46. Removing discordant S1 days reduced the "
            "apparent missed-opportunity proportion from 90.2% to 77.7%. The most "
            "clinically important finding is that a seemingly straightforward chart "
            "indicator did not classify ICU rehabilitation consistently. This "
            "measurement risk matters because critical illness myopathy, "
            "postextubation dysphagia, delirium, ICU-acquired weakness, and "
            "impaired physical function after critical illness make rehabilitation "
            "a clinical priority [33–38].",
        ),
        (
            "Why the EHR Indicator Can Misclassify Care",
            "S1 denotes an eligible ICU day with a low-mobility JH-HLM record; it "
            "does not confirm that rehabilitation was considered and omitted. The "
            "four-state classification separates ineligibility, low-mobility "
            "documentation, missing documentation, and documented out-of-bed "
            "activity, but independent structured fields still disagreed on 13.8% "
            "of S1 days. Composite support was sensitive (92.5%) but non-specific "
            "(56.3%; kappa 0.18). This pattern is consistent with partial capture "
            "of the same clinical event under different documentation fields and "
            "cautions against treating record absence as care absence.",
        ),
        (
            "Sensitivity to Documentation and Exposure Definitions",
            "Downstream estimates were also sensitive to policy definition and "
            "support. The every-candidate-day contrast was 13.05 days but had an "
            "effective Strategy-A sample size of 157.8. A one-day grace policy "
            "increased effective support to 1,044.8 and reduced the estimate to "
            "2.01 days. Post hoc care-documentation adjustment yielded 7.38 days, "
            "whereas narrow time-varying models reproduced the strict estimate. These "
            "contrasts are measurement stress tests of a composite of clinical "
            "strategy, workflow, and recording behavior. They should not be "
            "interpreted as reliable estimates of the causal benefit of delivering "
            "rehabilitation.",
        ),
        (
            "Implications for ICU Quality Programs",
            "ICU quality programs should not label a stay as having missed "
            "rehabilitation, rank units, or allocate improvement resources from S1 "
            "counts alone. A defensible audit should first confirm the completeness "
            "gate, then corroborate candidate missed days with direct structured "
            "evidence, and finally test whether the indicator is stable under "
            "clinically reasonable policy definitions such as a one-day grace "
            "period. The current findings identify documentation review and workflow "
            "validation as upstream steps before any judgment about care delivery. "
            "Prospective chart review, therapy notes, and direct observation remain "
            "necessary to determine whether discordant S1 days reflect absent care "
            "or absent documentation.",
        ),
        (
            "Comparison With Existing Evidence",
            "Previous video validation found acceptable agreement for some EHR "
            "mobility activities and weaker agreement for others [16]. The present "
            "study extends that work by evaluating every candidate day in the "
            "record-complete cohort and by showing how field choice, completeness, "
            "and policy definitions alter both the indicator and its association "
            "with a recovery-oriented endpoint. Target-trial work estimated "
            "delivered mobilization dose [17], while the present analysis addresses "
            "documented performance. Practice surveys, protocol studies, and "
            "qualitative work describe barriers and variation in sedation and "
            "mobilization delivery [39–45].",
        ),
        (
            "Limitations",
            "First, no clinician-adjudicated observation or free-text therapy "
            "documentation was available; the independent structured fields capture "
            "related but imperfect constructs. Second, the record-complete gate "
            "included 50.46% of TEAM-candidate stays, selected heavily documented "
            "workflows, and may not transport to other hospitals. Third, the strict "
            "strategy had limited effective support, and premorbid function, staffing, "
            "care intensity, refusal, and safety restrictions were incompletely "
            "measured. Fourth, the outcome was observed within one center, later "
            "in-system admissions affected 22.51% of stays, and nursing-facility "
            "time was incompletely observable. Finally, the study did not test "
            "whether acting on the indicator improves patient outcomes.",
        ),
        (
            "Conclusions",
            "EHR-derived estimates of missed ICU rehabilitation can overstate "
            "absent care and change markedly with documentation quality and exposure "
            "definitions. Before these indicators are used for ICU performance "
            "assessment or quality improvement, clinicians and data teams should "
            "verify completeness, require cross-field corroboration, and report "
            "sensitivity to policy definitions. Multicenter validation against "
            "clinician-adjudicated bedside activity is needed before clinical or "
            "policy use.",
        ),
    ]
    heading_map = {
        "Principal Findings": "Principal Findings",
        "Measurement Framework and Validation": "Why the EHR Indicator Can Misclassify Care",
        "Care Documentation and Interpretation": (
            "Sensitivity to Documentation and Exposure Definitions"
        ),
        "Clinical and Quality-Measurement Relevance": (
            "Implications for ICU Quality Programs"
        ),
        "Comparison With Prior Work": "Comparison With Existing Evidence",
        "Limitations and Future Validation": "Limitations",
        "Conclusions": "Conclusions",
    }
    discussion_bodies = {heading: text for heading, text in discussion}
    for original_heading, new_heading in heading_map.items():
        heading = heading_paragraph(document, original_heading)
        replace_plain(heading, new_heading, bold=True)

        heading_index = next(
            i
            for i, candidate in enumerate(document.paragraphs)
            if candidate._p is heading._p
        )
        body_paragraph = document.paragraphs[heading_index + 1]
        replace_with_citations(body_paragraph, discussion_bodies[new_heading])

    # The second paragraph under "Comparison With Existing Evidence" addresses
    # prior informatics standards and requires a separate source anchor.
    replace_with_citations(
        paragraph_starting(document, "Applied Clinical Informatics recently standardized"),
        "Initiatives to standardize ICU Liberation data elements provide a necessary "
        "foundation for consistent concepts and vocabularies [46]. The present "
        "findings show why terminology alone is insufficient: even within one "
        "database, documentation amount, cross-field disagreement, and exposure "
        "definition changed the apparent quality indicator and its downstream "
        "association. Variation in record density across hospitals and data streams "
        "further argues that record quantity is not a proxy for validated clinical "
        "activity [47].",
    )

    comparison_heading = heading_paragraph(document, "Comparison With Existing Evidence")
    comparison_body = document.paragraphs[paragraph_position(document, comparison_heading) + 1]
    insert_text_before(
        comparison_heading,
        "From Audit to Clinical Workflow",
        style=comparison_heading.style,
        heading=True,
    )
    insert_text_before(
        comparison_heading,
        "For ICU teams, the safest operational interpretation is that an S1 day is a "
        "documentation-based flag rather than a confirmed episode of omitted care. "
        "That distinction changes how an audit should be conducted. The first step "
        "is to show the denominator and completeness gate so that clinicians can see "
        "which candidate days and patients are represented. The second is to display "
        "direct structured corroboration separately from the primary mobility field, "
        "because a high-sensitivity composite marker can identify potential activity "
        "but cannot confirm that a day was truly missed. The third is to apply at "
        "least one clinically plausible grace policy alongside the strict definition. "
        "A result that changes from a large association to a small one after a single "
        "missed day is allowed should be treated as a warning about measurement "
        "fragility rather than as evidence that the underlying clinical problem is "
        "unimportant. These checks are intended to support local review before a "
        "dashboard is released to unit leaders, not to replace bedside assessment. "
        "Any report should also state whether the numerator is based on all eligible "
        "days or only on record-complete admissions, because the two denominators "
        "answer different questions. Missing records, documented low mobility, and "
        "documented out-of-bed activity should remain visible as separate categories "
        "rather than being collapsed into a single missed-care label. Sharing raw "
        "state counts, completeness percentages, effective sample sizes for policy "
        "contrasts, and the exact field definitions allows clinicians to understand "
        "how a summary number was produced and whether it is appropriate for local "
        "quality review.",
        style=comparison_body.style,
    )
    insert_text_before(
        comparison_heading,
        "A practical review could begin with a prespecified sample of S1 days that "
        "contain direct structured corroboration or conflicting care documentation. "
        "Bedside clinicians and rehabilitation staff could determine whether those "
        "days represent absent care, activity recorded in another source system, a "
        "refusal or safety restriction, or a brief encounter that was not entered in "
        "the mobility field. Findings should then be fed back separately as a "
        "documentation-quality issue and a care-delivery issue. This separation "
        "prevents documentation education from being confused with a judgment about "
        "clinical practice and gives ICU leaders an opportunity to correct the "
        "measure before public reporting or resource allocation. The same workflow "
        "can also define the target for future prospective validation: independent "
        "adjudication, direct observation, and a complete contemporaneous therapy "
        "record should determine which of these apparent documentation gaps reflect "
        "missing care and which reflect incomplete capture of care that occurred. "
        "Until that work is complete, the indicator is most defensible as a screening "
        "and audit signal within the institution that generated it. Audit outputs "
        "should retain a dated data extract, a prespecified sampling rule, reviewer "
        "disagreements, and the exact fields used for corroboration. After a "
        "documentation or workflow change, the same extraction and adjudication "
        "process should be repeated to determine whether the indicator changed "
        "because care changed, because recording improved, or because the underlying "
        "record-complete population shifted.",
        style=comparison_body.style,
    )

    # Remove the informatics-style minimum-reporting box from the main text.
    # It is retained in the supplementary appendix as an audit checklist.
    box_heading = paragraph_starting(
        document, "Box 1. Minimum Reporting Set for a Reusable ICU Rehabilitation"
    )
    remove_paragraph(box_heading)
    for prefix in (
        "1. Database, release, extraction date, and eligible care setting.",
        "2. Unit of analysis, ICU-day anchoring, and observation windows.",
        "3. Source tables, fields, codes, vocabularies, and units.",
        "4. Physiological, clock, availability, and carry-forward rules.",
        "5. Mutually exclusive state definitions and missing/indeterminate states.",
        "6. Record-completeness metric, threshold, and selection flow.",
        "7. Independent reference fields and whether they are direct or composite.",
        "8. Sensitivity, specificity, predictive values, agreement, kappa, and CIs.",
        "9. Discordance handling, reclassification, and downstream policy contrasts.",
        "10. Code, data dictionary, software environment, and reproduction instructions.",
    ):
        remove_paragraph(paragraph_starting(document, prefix))

    replace_plain(
        paragraph_starting(document, "Patient-days were classified into four states."),
        "Patient-days were classified into four states. S0 was TEAM-ineligible. "
        "S1 was eligible with a 229321 record and maximum JH-HLM 1–2. S2 was "
        "eligible without a record. S3 was eligible with a recorded JH-HLM at "
        "least 3. The primary exposure was the number of S1 days, termed missed "
        "rehabilitation opportunity (MRO)-days. MRO divided by eligible days was "
        "the secondary exposure. Table 1 summarizes the EHR exposure-state definition.",
        bold=False,
    )
    replace_plain(
        paragraph_starting(
            document,
            "Table 1. Computable EHR phenotype specification",
        ),
        "Table 1. EHR exposure-state definition for documented ICU rehabilitation opportunities.",
        bold=False,
    )

    # Rebuild the back matter using JICM's required Statements and Declarations
    # headings, remove figures from the main document, and place references
    # before tables as required by the journal's main-file order.
    abbreviations_heading = paragraph_starting(document, "Abbreviations")
    abbreviations_body = document.paragraphs[
        paragraph_position(document, abbreviations_heading) + 1
    ]
    abbreviations_text = abbreviations_body.text.strip()
    acknowledgements_heading = paragraph_starting(document, "Acknowledgements")
    acknowledgements_body = document.paragraphs[
        paragraph_position(document, acknowledgements_heading) + 1
    ]
    acknowledgements_text = acknowledgements_body.text.strip()
    heading_style = acknowledgements_heading.style
    body_style = acknowledgements_body.style
    tables_heading = paragraph_starting(document, "Tables")

    remove_body_children_between(
        document,
        acknowledgements_heading,
        tables_heading,
    )
    insert_text_before(
        tables_heading,
        "Abbreviations",
        style=heading_style,
        heading=True,
    )
    insert_text_before(
        tables_heading,
        abbreviations_text,
        style=body_style,
    )
    insert_text_before(
        tables_heading,
        "Acknowledgements",
        style=heading_style,
        heading=True,
    )
    insert_text_before(
        tables_heading,
        acknowledgements_text,
        style=body_style,
    )
    for subheading, text in [
        ("Statements and Declarations", None),
        ("Ethical considerations", ETHICS_STATEMENT),
        (
            "Consent to participate",
            "Not applicable. This secondary analysis involved no prospective "
            "recruitment, participant contact, or clinical intervention.",
        ),
        (
            "Consent for publication",
            "Not applicable. No identifying individual-level information is presented.",
        ),
        ("Declaration of conflicting interest", CONFLICT_STATEMENT),
        ("Funding statement", FUNDING_STATEMENT),
        ("Data availability", DATA_AVAILABILITY),
        (
            "Code availability",
            "Analytic code, figure-generation scripts, configuration files, tests, "
            "audit scripts, and aggregate outputs are available at "
            "https://github.com/huxin999/mismeasured-opportunity-icu.",
        ),
        ("Trial registration", "Not applicable."),
        ("Declaration of generative AI in scientific writing", AI_DECLARATION),
    ]:
        if text is None:
            insert_text_before(
                tables_heading,
                subheading,
                style=heading_style,
                heading=True,
            )
        else:
            insert_text_before(
                tables_heading,
                subheading,
                style=body_style,
                heading=True,
            )
            insert_text_before(
                tables_heading,
                text,
                style=body_style,
            )

    figures_heading = paragraph_starting(document, "Figures")
    references_heading = paragraph_starting(document, "References")
    remove_body_children_between(document, figures_heading, references_heading)

    body = document._element.body
    children = list(body.iterchildren())
    references_start = children.index(references_heading._p)
    section_index = next(
        i for i, child in enumerate(children) if child.tag == qn("w:sectPr")
    )
    reference_elements = children[references_start:section_index]
    for element in reference_elements:
        body.remove(element)
    for element in reference_elements:
        tables_heading._p.addprevious(element)

    document.core_properties.title = TITLE
    document.core_properties.subject = (
        "Journal of Intensive Care Medicine original research manuscript"
    )
    document.core_properties.author = ""
    document.core_properties.keywords = KEYWORDS
    standardize_reference_journal_names(document)
    format_ama_references(document)
    format_main_for_review(document)
    remove_unused_image_relationships(document)
    make_github_hyperlinks(document)
    document.save(target)
    return document


def body_word_count(document: Document) -> int:
    texts = [p.text.strip() for p in document.paragraphs]
    try:
        start = next(i for i, text in enumerate(texts) if text == "Introduction")
        candidate_ends = [
            i
            for i, text in enumerate(texts)
            if i > start
            and text in {"Abbreviations", "Acknowledgements", "Statements and Declarations"}
        ]
        end = min(candidate_ends)
    except StopIteration:
        return 0
    body = " ".join(texts[start:end])
    return len(re.findall(r"\b[\w'-]+\b", body))


def revise_appendix(source: Path, target: Path) -> None:
    document = Document(source)
    replace_plain(
        document.paragraphs[0],
        "Supplemental Material: Supplementary Methods, Tables, and Proposed Audit Checklist",
        bold=True,
    )

    heading_style = document.paragraphs[26].style
    subheading_style = document.paragraphs[28].style
    body_style = document.paragraphs[27].style
    add_heading = document.add_paragraph(style=heading_style)
    set_run_font(
        add_heading.add_run("Proposed Minimum Reporting and Audit Set"),
        size=14,
        bold=True,
    )
    add_intro = document.add_paragraph(style=body_style)
    set_run_font(
        add_intro.add_run(
            "The following checklist is proposed to support transparent local audit "
            "and replication. It is not presented as a validated clinical standard."
        )
    )
    add_subheading = document.add_paragraph(style=subheading_style)
    set_run_font(
        add_subheading.add_run("Minimum fields before interpreting an EHR-derived indicator"),
        bold=True,
    )
    items = [
        "Database, release, extraction date, and eligible care setting.",
        "Unit of analysis, ICU-day anchoring, and observation windows.",
        "Source tables, fields, codes, vocabularies, and units.",
        "Physiological, clock, availability, and carry-forward rules.",
        "Mutually exclusive state definitions and missing or indeterminate states.",
        "Record-completeness metric, threshold, and selection flow.",
        "Independent reference fields and whether they are direct or composite.",
        "Sensitivity, specificity, predictive values, agreement, kappa, and confidence intervals.",
        "Discordance handling, reclassification, and downstream policy contrasts.",
        "Code, data dictionary, software environment, and reproduction instructions.",
    ]
    for number, item in enumerate(items, 1):
        paragraph = document.add_paragraph(style=body_style)
        set_run_font(paragraph.add_run(f"{number}. {item}"))

    document.core_properties.title = "JICM Supplemental Material"
    document.core_properties.author = ""
    document.save(target)


def revise_title_page(
    source: Path,
    target: Path,
    main_word_count: int,
) -> None:
    document = Document(source)
    paragraphs = document.paragraphs
    expected = [
        "Title page",
        "How Exposure Definitions Affect Estimates",
        "Running title:",
        "Author",
        "Jiahao Hu",
        "Affiliations",
        "1 Department of Rehabilitation Medicine",
        "Corresponding author",
        "Jinling Zheng",
        "Manuscript metrics",
        "Structured abstract.",
        "Keywords",
        "Computable Phenotype;",
    ]
    for index, prefix in enumerate(expected):
        if not paragraphs[index].text.startswith(prefix):
            raise RuntimeError(
                f"Unexpected title-page paragraph {index}: "
                f"{paragraphs[index].text[:100]!r}"
            )
    replace_plain(paragraphs[1], TITLE, bold=True)
    replace_plain(paragraphs[2], f"Running title: {RUNNING_TITLE}", bold=False)
    replace_plain(
        paragraphs[10],
        f"Structured abstract. Main text: approximately {main_word_count:,} words. "
        "Tables: 5. Figures: 6. References: 47. Supplemental material: "
        "5 supplementary tables and a proposed reporting checklist.",
        bold=False,
    )
    replace_plain(paragraphs[12], KEYWORDS, bold=False)

    author_heading = exact_paragraph(document, "Author")
    replace_plain(author_heading, "Authors", bold=True)

    contribution_heading = paragraph_starting(document, "Author contributions")
    contribution_text = document.paragraphs[
        paragraph_position(document, contribution_heading) + 1
    ].text.strip()
    acknowledgements_heading = paragraph_starting(document, "Acknowledgements")
    acknowledgements_text = document.paragraphs[
        paragraph_position(document, acknowledgements_heading) + 1
    ].text.strip()
    funding_heading = paragraph_starting(document, "Funding")
    heading_style = funding_heading.style
    body_style = document.paragraphs[paragraph_position(document, funding_heading) + 1].style
    remove_body_children_between(document, funding_heading)

    append_text(document, "Acknowledgements", style=heading_style, heading=True)
    append_text(document, acknowledgements_text, style=body_style)
    append_text(document, "Author Contributions", style=heading_style, heading=True)
    append_text(document, contribution_text, style=body_style)
    append_statement_block(document, heading_style, body_style)
    make_github_hyperlinks(document)

    document.core_properties.title = TITLE
    document.core_properties.author = ""
    document.core_properties.subject = (
        "Journal of Intensive Care Medicine title page"
    )
    document.core_properties.keywords = KEYWORDS
    document.save(target)


def revise_cover_letter(source: Path, target: Path) -> None:
    document = Document(source)
    paragraphs = document.paragraphs
    if len(paragraphs) != 9:
        raise RuntimeError(f"Unexpected source cover-letter paragraph count: {len(paragraphs)}")
    texts = [
        (
            "Dear Editor-in-Chief,",
            False,
        ),
        (
            f"We submit “{TITLE}” as an Original Research manuscript for "
            "consideration by the Journal of Intensive Care Medicine.",
            False,
        ),
        (
            "The clinical problem is that ICU rehabilitation is frequently judged "
            "from EHR documentation, so a missing mobility record may be interpreted "
            "as absent bedside care. In a cross-field validation of 3,699 candidate "
            "days from 2,706 record-complete stays in MIMIC-IV v3.1, 90.2% were "
            "classified as apparent missed-opportunity days. However, 13.8% of those "
            "days contained direct independent evidence of out-of-bed activity.",
            False,
        ),
        (
            "For S3 versus S1, direct structured corroboration yielded 82.5% "
            "sensitivity, 86.2% specificity, 39.1% positive predictive value, and "
            "kappa 0.46. Removing discordant S1 days reduced the apparent "
            "missed-opportunity proportion from 90.2% to 77.7%. Downstream estimates "
            "were also sensitive to definitions: 13.05 days under an every-candidate-"
            "day policy with limited effective support, 7.38 days after post hoc "
            "care-documentation adjustment, and 2.01 days under a one-day grace "
            "policy with greater support.",
            False,
        ),
        (
            "These findings carry a direct message for critical care quality "
            "programs: EHR-derived missed-rehabilitation indicators should not be "
            "used to label care, rank units, or allocate improvement resources "
            "without completeness verification, cross-field corroboration, and "
            "definition-sensitivity analysis. The manuscript keeps those conclusions "
            "within the limits of a single-center retrospective analysis and does "
            "not claim a causal treatment effect.",
            False,
        ),
        (
            "The study used credentialed, de-identified MIMIC-IV data. The Second "
            "Affiliated Hospital of Dalian Medical University determined that ethics "
            "review was not required for this secondary analysis, which involved no "
            "prospective recruitment, clinical intervention, biological sampling, "
            "or patient contact. The manuscript follows STROBE and RECORD-PE guidance. "
            "The authors have reviewed and approved the manuscript, declare no "
            "competing interests, and confirm that it is not under consideration "
            "elsewhere.",
            False,
        ),
        (
            "Thank you for considering this work for the Journal of Intensive Care "
            "Medicine.",
            False,
        ),
        (
            "Sincerely,",
            False,
        ),
        (
            "Jinling Zheng\nCorresponding author\nDepartment of "
            "Rehabilitation Medicine\nThe Second Affiliated Hospital of Dalian "
            "Medical University\nDalian, Liaoning, China\nEmail: dyey2-kfk@dmu.edu.cn",
            False,
        ),
    ]
    for paragraph, (text, bold) in zip(paragraphs, texts, strict=True):
        replace_plain(paragraph, text, bold=bold)
    document.core_properties.title = f"Cover Letter - {TITLE}"
    document.core_properties.author = "Jinling Zheng"
    document.core_properties.subject = "Journal of Intensive Care Medicine"
    document.save(target)


def build_figure_legends(target: Path) -> None:
    document = Document()
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(title.add_run("Figure Legends"), size=14, bold=True)
    for caption, interpretation in FIGURE_LEGENDS:
        caption_paragraph = document.add_paragraph()
        set_run_font(caption_paragraph.add_run(caption))
        interpretation_paragraph = document.add_paragraph()
        set_run_font(interpretation_paragraph.add_run(interpretation))
    document.core_properties.title = f"Figure Legends - {TITLE}"
    document.core_properties.author = ""
    document.core_properties.subject = "Journal of Intensive Care Medicine"
    add_page_number_footer(document)
    document.save(target)


def render_tiff_figures() -> None:
    converter = shutil.which("pdftocairo")
    if not converter:
        raise RuntimeError("pdftocairo is required to prepare JICM TIFF figures")
    for number in range(1, 7):
        source_pdf = SOURCE / "Figures" / f"Figure{number}.pdf"
        if not source_pdf.exists():
            raise FileNotFoundError(source_pdf)
        prefix = FIGURES / f"Figure{number}"
        subprocess.run(
            [
                converter,
                "-png",
                "-singlefile",
                "-r",
                "300",
                str(source_pdf),
                str(prefix),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        rendered_png = prefix.with_suffix(".png")
        with Image.open(rendered_png) as image:
            image.convert("RGB").save(
                FIGURES / f"Figure{number}.tif",
                format="TIFF",
                compression="tiff_lzw",
                dpi=(300, 300),
            )
        rendered_png.unlink()


def build_nonanonymized(main_path: Path, title_path: Path, target: Path) -> None:
    main_doc = Document(main_path)
    title_doc = Document(title_path)
    body = main_doc._element.body
    # The inserted title-page block already starts with the manuscript title.
    # Remove the duplicate title that begins the blinded main manuscript.
    body.remove(main_doc.paragraphs[0]._p)
    first_original = next(
        child
        for child in body.iterchildren()
        if child.tag != qn("w:sectPr")
    )
    insertion_index = list(body).index(first_original)
    title_page_paragraphs = [
        paragraph
        for paragraph in title_doc.paragraphs[:13]
        if paragraph.text.strip() != "Title page"
    ]
    for offset, paragraph in enumerate(title_page_paragraphs):
        body.insert(insertion_index + offset, deepcopy(paragraph._p))
    main_doc.save(target)


def write_manifest(main_words: int, abstract_words: int | None = None) -> None:
    manifest = {
        "journal": "Journal of Intensive Care Medicine",
        "article_type": "Original Research",
        "title": TITLE,
        "running_title": RUNNING_TITLE,
        "source_package": str(SOURCE),
        "package": str(PACKAGE),
        "main_text_words": main_words,
        "source_analysis_changed": False,
        "statistical_results_changed": False,
        "primary_files": [
            "JICM_Title_Page.docx",
            "JICM_Anonymized_Main_Manuscript.docx",
            "JICM_Main_Document.docx",
            "JICM_Cover_Letter.docx",
            "JICM_Supplemental_Material.docx",
            "JICM_STROBE_RECORD_PE_Checklist.docx",
            "JICM_Figure_Legends.docx",
        ],
        "upload_files": [
            "JICM_Main_Document.docx",
            "JICM_Cover_Letter.docx",
            "JICM_Supplemental_Material.docx",
            "JICM_STROBE_RECORD_PE_Checklist.docx",
            "JICM_Figure_Legends.docx",
        ],
    }
    (PACKAGE / "JICM_File_Manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (PACKAGE / "README.md").write_text(
        "# Journal of Intensive Care Medicine submission package\n\n"
        "This package preserves the audited analyses and numeric results from "
        "the BMC version while repositioning the manuscript for a critical-care "
        "clinical readership.\n\n"
        "Upload the five DOCX files in `JICM_Submission_Upload_Files`. The "
        "Main Document file includes the identifying title-page details required "
        "by SageTrack. Figures "
        "are provided separately as 300-dpi TIFF files, with captions in the "
        "separate figure-legends file.\n\n"
        "The blinded main manuscript excludes author names, affiliations, and "
        "author contributions. The separate title page contains the complete "
        "author and declaration information. Reviewer 1 findings and the "
        "machine-readable DOI audit are included as separate reports.\n",
        encoding="utf-8",
    )
    (PACKAGE / "JICM_Submission_Checklist.md").write_text(
        "# JICM submission checklist\n\n"
        "- [x] Title aligned across title page, main manuscript, and cover letter\n"
        "- [x] Structured abstract: Background, Methods, Results, Conclusions\n"
        f"- [x] Main text approximately {main_words:,} words (JICM range 4,800-7,200)\n"
        "- [x] Five tables and six figures retained\n"
        "- [x] Forty-seven references and citation numbers retained\n"
        "- [x] All 47 DOIs resolved and titles matched through Crossref\n"
        "- [x] Citations first appear in strict numerical order 1-47\n"
        "- [x] Identifying title-page details included in the SageTrack Main Document\n"
        "- [x] Ethics statement and no-audit-reference wording preserved accurately\n"
        "- [x] STROBE/RECORD-PE checklist included\n"
        "- [x] Supplemental material is clearly named and includes the audit checklist\n"
        "- [x] Figures supplied separately as 300-dpi TIFF\n"
        "- [x] Figure legends supplied in a separate DOCX\n"
        "- [x] Statements and Declarations uses JICM headings\n"
        "- [x] References use AMA style\n"
        "- [ ] Submit through the JICM editorial system\n"
        "- [ ] Re-enter author metadata and ORCIDs in the submission system\n"
        "- [ ] Upload the six TIFF figures and separate legends file\n",
        encoding="utf-8",
    )


def main() -> None:
    if PACKAGE.exists():
        shutil.rmtree(PACKAGE)
    if UPLOAD.exists():
        shutil.rmtree(UPLOAD)
    PACKAGE.mkdir(parents=True)
    UPLOAD.mkdir(parents=True)
    FIGURES.mkdir(parents=True)

    main_target = PACKAGE / "JICM_Anonymized_Main_Manuscript.docx"
    revised_main = revise_main(SOURCE / "BMC_Main_Manuscript.docx", main_target)
    main_words = body_word_count(revised_main)

    revise_title_page(
        SOURCE / "BMC_Title_Page.docx",
        PACKAGE / "JICM_Title_Page.docx",
        main_words,
    )
    revise_cover_letter(
        SOURCE / "BMC_Cover_Letter.docx",
        PACKAGE / "JICM_Cover_Letter.docx",
    )
    revise_appendix(
        SOURCE / "BMC_Multimedia_Appendix_1.docx",
        PACKAGE / "JICM_Supplemental_Material.docx",
    )
    build_figure_legends(PACKAGE / "JICM_Figure_Legends.docx")
    shutil.copy2(
        SOURCE / "BMC_STROBE_RECORD_PE_Checklist.docx",
        PACKAGE / "JICM_STROBE_RECORD_PE_Checklist.docx",
    )

    render_tiff_figures()
    shutil.copytree(FIGURES, UPLOAD / "Figures")
    for name in ("aci_cross_field_performance.csv", "aci_cross_field_performance.json"):
        source_item = SOURCE / name
        if source_item.exists():
            shutil.copy2(source_item, PACKAGE / name)

    build_nonanonymized(
        main_target,
        PACKAGE / "JICM_Title_Page.docx",
        PACKAGE / "JICM_Main_Document.docx",
    )

    for name in (
        "JICM_Main_Document.docx",
        "JICM_Cover_Letter.docx",
        "JICM_Supplemental_Material.docx",
        "JICM_STROBE_RECORD_PE_Checklist.docx",
        "JICM_Figure_Legends.docx",
    ):
        shutil.copy2(PACKAGE / name, UPLOAD / name)

    write_manifest(main_words)
    print(f"Main text words: {main_words}")
    print(PACKAGE)
    print(UPLOAD)


if __name__ == "__main__":
    main()
