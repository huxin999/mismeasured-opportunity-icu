from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches

sys.path.insert(0, str(Path(r"D:\1219ICU\manuscript")))
from build_jmir_rules_regenerated import replace_text, find_exact, find_paragraph, remove_paragraph


ROOT = Path(r"D:\1219ICU")
SOURCE_PACKAGE = ROOT / "manuscript" / "JMIR_Rules_Regenerated_Submission_Package"
SOURCE_MAIN = SOURCE_PACKAGE / "JMIR_Rules_Regenerated_Main_Manuscript.docx"
SOURCE_TITLE = SOURCE_PACKAGE / "JMIR_Rules_Title_Page.docx"
SOURCE_COVER = SOURCE_PACKAGE / "JMIR_Rules_Cover_Letter.docx"
SOURCE_APPENDIX = SOURCE_PACKAGE / "JMIR_Rules_Multimedia_Appendix_1.docx"
SOURCE_CHECKLIST = SOURCE_PACKAGE / "JMIR_Rules_STROBE_RECORD_PE_Checklist.docx"
SOURCE_FIGURES = SOURCE_PACKAGE / "Figures"
SOURCE_DRAWIO = SOURCE_PACKAGE / "Drawio_Sources"
PERF = ROOT / "outputs" / "analysis" / "aci_cross_field_performance.json"

OUT = ROOT / "manuscript" / "ACI_Submission_Package"

TITLE = (
    "Development and Cross-Field Validation of a Computable EHR Phenotype for "
    "ICU Rehabilitation Opportunities: Retrospective Measurement Study"
)

ABSTRACT = [
    (
        "Objective: To develop and cross-field validate a computable electronic "
        "health record (EHR) phenotype for documented ICU rehabilitation "
        "opportunities and evaluate how documentation quality affects quality "
        "measurement and downstream target trial estimates."
    ),
    (
        "Methods: In MIMIC-IV v3.1, we classified candidate ICU days as S0 "
        "(TEAM-ineligible), S1 (eligible with bed-level documentation), S2 "
        "(eligible without documentation), or S3 (eligible with out-of-bed "
        "documentation). A 51.21% documentation rate selected 2,706 "
        "record-complete stays. All 3,699 candidate days were audited against "
        "independent structured fields. Sensitivity, specificity, positive and "
        "negative predictive values, agreement, and Cohen kappa were estimated "
        "using 10,000 stay-clustered bootstrap replicates."
    ),
    (
        "Results: S1 comprised 3,336 days, S2 three days, and S3 360 days. The "
        "S1 share was 90.2%. For direct structured evidence, sensitivity was "
        "82.5%, specificity 86.2%, positive predictive value 39.1%, negative "
        "predictive value 97.9%, and kappa 0.46. Composite support showed "
        "higher sensitivity (92.5%) but lower specificity (56.3%) and kappa "
        "(0.18). Removing discordant S1 days reduced the observed "
        "missed-opportunity proportion from 90.2% to 77.7%."
    ),
    (
        "Results: Documentation quality and policy intensity changed downstream "
        "estimates. The every-candidate-day contrast was 13.05 days with "
        "limited effective support (n=157.8); a one-day grace policy yielded "
        "2.01 days with greater support. Care-documentation adjustment yielded "
        "7.38 days. These results are interpreted as measurement stress tests, "
        "not as a clinical effect of rehabilitation."
    ),
    (
        "Conclusions: A four-state computable phenotype separated ICU "
        "rehabilitation opportunities with moderate cross-field agreement. "
        "Direct and composite fields captured different constructs. EHR "
        "quality-monitoring systems should report state definitions, "
        "cross-field performance, completeness gates, and policy sensitivity "
        "together."
    ),
]

KEYWORDS = (
    "Keywords: Computable Phenotype; Electronic Health Records; Critical Care; "
    "Data Quality; Rehabilitation"
)

INTRO_FIRST = (
    "Structured electronic health records (EHRs) are increasingly reused to "
    "measure critical care delivery, quality, and recovery. A reusable measure "
    "must identify clinical concepts from source fields, temporal rules, and "
    "missing-data conventions. ICU rehabilitation provides a difficult test "
    "because eligibility changes over time and structured activity fields "
    "combine delivered care with documentation practice. Recent informatics "
    "work standardized ICU Liberation data elements and mapped bundle concepts "
    "to controlled vocabularies and a common data model 46. That work "
    "established the need for consistent documentation and terminology. A "
    "remaining question is whether a patient-day opportunity state can be "
    "computed and cross-checked across independent structured fields."
)

INTRO_OBJECTIVE = (
    "We developed an S0-S3 computable EHR phenotype for ICU rehabilitation "
    "opportunities. We audited all record-complete candidate days against "
    "independent structured fields and estimated sensitivity, specificity, "
    "predictive values, agreement, and kappa. We then quantified how "
    "completeness selection, field discordance, documentation intensity, and "
    "policy definitions affected quality indicators and downstream target "
    "trial estimates. The target trial served as a measurement stress test "
    "rather than the primary inferential objective."
)

DISCUSSION_PRINCIPAL = (
    "The study developed a four-state computable EHR phenotype and evaluated it "
    "across all 3,699 candidate days in the record-complete cohort. S1 "
    "accounted for 3,336 days (90.2%), while S3 accounted for 360 days. Direct "
    "structured evidence showed 82.5% sensitivity and 86.2% specificity for S3 "
    "against S1. Agreement was moderate (kappa 0.46), with a positive "
    "predictive value of 39.1%. The composite marker was sensitive (92.5%) but "
    "non-specific (56.3%; kappa 0.18). These results form the primary "
    "measurement finding."
)

DISCUSSION_MEASUREMENT = (
    "The phenotype had four useful properties. Its states were mutually "
    "exclusive and reproducible from prespecified physiological, clock, "
    "availability, and documentation rules. S2 retained unrecorded days as an "
    "indeterminate state. The completeness gate made selection explicit: "
    "3,521 of 7,217 full-cohort candidate days lacked an activity record, while "
    "only three S2 days remained in the record-complete analysis cohort. The "
    "independent fields therefore measured both state discrimination and "
    "cross-field discordance. A direct marker occurred on 13.8% of S1 days. "
    "Broader support occurred on 19.9%. These differences show why validation "
    "field selection must be reported with the phenotype."
)

DISCUSSION_APPLICATION = (
    "The downstream analysis was designed as a stress test of the computed "
    "states. The strict every-candidate-day contrast was 13.05 days with "
    "limited effective support (n=157.8). A one-day grace policy increased "
    "effective support substantially and yielded 2.01 days. Adjustment for "
    "care documentation yielded 7.38 days. The change in magnitude identifies "
    "the dependence of downstream estimation on the phenotype boundary, "
    "documentation intensity, and strategy definition. These contrasts "
    "illustrate measurement consequences and do not establish a clinical "
    "benefit of rehabilitation."
)

METHOD_DIAGNOSTIC = (
    "For binary cross-field state discrimination, S1 was treated as the "
    "bed-level state and S3 as the out-of-bed state; the three S2 days were "
    "excluded as indeterminate. The direct structured marker and composite "
    "structured support were evaluated separately as cross-field references, "
    "not clinical gold standards. We calculated sensitivity, specificity, "
    "positive predictive value, negative predictive value, observed agreement, "
    "and Cohen kappa. Uncertainty used 10,000 bootstrap replicates resampling "
    "stay_id with replacement while retaining all candidate days within each "
    "resampled stay."
)

RESULT_DIAGNOSTIC = (
    "Binary state discrimination included 3,696 S1 or S3 days from 2,706 "
    "stays. Against direct structured evidence, sensitivity was 82.5% "
    "(cluster bootstrap 95% CI 78.6%-86.5%), specificity 86.2% "
    "(84.9%-87.4%), positive predictive value 39.1% (35.6%-42.7%), negative "
    "predictive value 97.9% (97.3%-98.4%), agreement 85.8% (84.6%-87.0%), "
    "and kappa 0.46 (0.42-0.50). Composite support yielded sensitivity 92.5% "
    "(89.7%-95.1%), specificity 56.3% (54.3%-58.2%), positive predictive "
    "value 18.6% (16.8%-20.5%), negative predictive value 98.6% "
    "(98.0%-99.1%), agreement 59.8% (58.0%-61.6%), and kappa 0.18 "
    "(0.16-0.20)."
)

COMPARISON_NEW = (
    "Applied Clinical Informatics recently standardized ICU Liberation data "
    "elements and mapped bundle concepts to controlled vocabularies and "
    "OMOP 46. That study established reusable terminology and bundle cards. "
    "The current work addresses a different layer: how patient-day "
    "opportunity states are computed from source fields, how independent "
    "structured fields corroborate those states, and how cross-field "
    "discordance changes quality measurement. A 2026 analysis also showed "
    "substantial hospital and data-stream variation in ICU vital-sign record "
    "density 47. Record quantity is therefore not interchangeable with a "
    "validated opportunity state."
)

REFERENCES_TO_ADD = [
    (
        "46. Islam MF, Douglas M, Mosier J, Subbian V. Standardizing Data "
        "Elements for Implementation of ICU Liberation Bundle. Applied "
        "Clinical Informatics. 2026;17(1):52-59. "
        "https://doi.org/10.1055/a-2802-7458"
    ),
    (
        "47. Mikkelsen Y. Data Stream and Hospital-Level Variation in "
        "Intensive Care Unit Vital-Sign Record Density Across Medical "
        "Information Mart for Intensive Care IV and eICU Collaborative "
        "Research Database: Retrospective Data Quality Study. JMIR Medical "
        "Informatics. 2026;14:e99638. https://doi.org/10.2196/99638"
    ),
]

BOX_ITEMS = [
    "Database, release, extraction date, and eligible care setting.",
    "Unit of analysis, ICU-day anchoring, and observation windows.",
    "Source tables, fields, codes, vocabularies, and units.",
    "Physiological, clock, availability, and carry-forward rules.",
    "Mutually exclusive state definitions and missing/indeterminate states.",
    "Record-completeness metric, threshold, and selection flow.",
    "Independent reference fields and whether they are direct or composite.",
    "Sensitivity, specificity, predictive values, agreement, kappa, and CIs.",
    "Discordance handling, reclassification, and downstream policy contrasts.",
    "Code, data dictionary, software environment, and reproduction instructions.",
]


def replace_run_pattern(doc: Document, pattern: re.Pattern, repl) -> None:
    def replace_in_para(p):
        for run in p.runs:
            if pattern.search(run.text):
                run.text = pattern.sub(repl, run.text)
    for p in doc.paragraphs:
        replace_in_para(p)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_para(p)


def add_heading_before(anchor, text: str, level: str = "Heading 1"):
    p = anchor.insert_paragraph_before(text)
    p.style = level
    return p


def add_body_before(anchor, text: str):
    p = anchor.insert_paragraph_before(text)
    p.style = "Normal"
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def insert_native_table(doc: Document, anchor, rows: list[list[str]], widths=None):
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.autofit = True
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.cell(r, c).text = value
            if widths:
                table.cell(r, c).width = Inches(widths[c])
    anchor._p.addprevious(table._tbl)
    return table


def append_baseline_to_appendix(elements):
    doc = Document(SOURCE_APPENDIX)
    sect = doc.element.body.sectPr
    for el in elements:
        sect.addprevious(deepcopy(el))
    path = OUT / "ACI_Multimedia_Appendix_1.docx"
    doc.save(path)
    return path


def build_main() -> tuple[Path, list]:
    doc = Document(SOURCE_MAIN)
    # Title and abstract/keywords.
    replace_text(doc.paragraphs[0], TITLE)
    for idx, text in zip(range(2, 7), ABSTRACT):
        replace_text(doc.paragraphs[idx], text)
    replace_text(doc.paragraphs[7], KEYWORDS)

    # Introduction: lead with EHR computable phenotype and set the objective.
    replace_text(doc.paragraphs[9], INTRO_FIRST)
    replace_text(doc.paragraphs[12], INTRO_OBJECTIVE)

    # ACI-aligned methods and results additions.
    ethics_h = find_exact(doc, "Ethical Considerations and Data Governance")
    add_heading_before(ethics_h, "Cross-Field Diagnostic Performance", "Heading 2")
    add_body_before(ethics_h, METHOD_DIAGNOSTIC)
    find_exact(doc, "Validation and Target Trial Emulation").text = "Cross-Field Validation and Target Trial Stress Test"
    policy_h = find_exact(doc, "Policy-Dependent Target Trial Application")
    replace_text(policy_h, "Target Trial Measurement Stress Test")
    add_body_before(policy_h, RESULT_DIAGNOSTIC)
    replace_text(
        find_exact(doc, "Candidate-Day State Validation and Discordance"),
        "Cross-Field State Discrimination and Discordance",
    )

    # Recast the three main discussion paragraphs around computable-phenotype
    # measurement and retain the existing literature comparison and limitations.
    replace_text(find_paragraph(doc, "The study provides a reusable S0-S3 EHR phenotype"), DISCUSSION_PRINCIPAL)
    replace_text(find_paragraph(doc, "Four design choices supported the measurement framework"), DISCUSSION_MEASUREMENT)

    # Add direct ACI-context comparison before the limitations.
    limitations_h = find_exact(doc, "Limitations and Future Validation")
    add_body_before(limitations_h, COMPARISON_NEW)

    # Box 1: proposed minimum reporting set.
    ack = find_exact(doc, "Acknowledgements")
    add_heading_before(
        ack,
        "Box 1. Minimum Reporting Set for a Reusable ICU Rehabilitation Opportunity EHR Phenotype",
        "Heading 1",
    )
    for i, item in enumerate(BOX_ITEMS, 1):
        add_body_before(ack, f"{i}. {item}")

    # Renumber original table references before inserting new tables.
    table_pattern = re.compile(r"Table ([1-4])\b")
    table_map = {"1": "Supplementary Table S5", "2": "Table 3", "3": "Table 4", "4": "Table 5"}
    replace_run_pattern(doc, table_pattern, lambda m: table_map[m.group(1)])

    # Capture the baseline section, then move it to Multimedia Appendix 1.
    body = doc.element.body
    children = list(body.iterchildren())
    start = end = None
    for i, el in enumerate(children):
        txt = "".join(el.itertext()).strip()
        if txt.startswith("Supplementary Table S5. Baseline characteristics"):
            start = i
        elif start is not None and txt.startswith("Table 3. Outcome descriptions"):
            end = i
            break
    if start is None or end is None:
        raise ValueError("Could not locate baseline table block")
    baseline_elements = children[start:end]
    for el in baseline_elements:
        body.remove(el)

    # Insert new Table 1 and Table 2 before the remaining table block.
    anchor = find_paragraph(doc, "Table 3. Outcome descriptions")
    table1_caption = add_body_before(
        anchor,
        "Table 1. Computable EHR phenotype specification for documented ICU rehabilitation opportunities.",
    )
    table1_caption.paragraph_format.page_break_before = True
    phenotype_rows = [
        ["Concept", "Source / representation", "Rule", "Measurement role"],
        ["Unit", "Candidate ICU day", "24-hour bins anchored at ICU entry", "Denominator and longitudinal unit"],
        ["Candidate hour", "Structured physiology, clock, availability", "TEAM thresholds plus 8-hour layer", "Eligible work window"],
        ["S0", "No eligible window", "TEAM-ineligible", "Ineligible state"],
        ["S1", "Primary JH-HLM channel", "Eligible; maximum JH-HLM 1-2", "Bed-level documented state"],
        ["S2", "Missing primary activity record", "Eligible; no record", "Indeterminate / missing state"],
        ["S3", "Primary JH-HLM channel", "Eligible; recorded JH-HLM ≥3", "Out-of-bed documented state"],
        ["Completeness G1", "Primary activity channel", "Stay-level record proportion; ≥40% gate", "Selection and transportability"],
        ["Direct marker", "Sitting, RN goal, ambulatory aid", "Same-day independent structured field", "Cross-field reference"],
        ["Composite marker", "Direct marker plus PT/OT order history", "Independent structured support", "Broad cross-field reference"],
    ]
    insert_native_table(doc, anchor, phenotype_rows, widths=[1.0, 1.65, 1.55, 1.35])
    add_body_before(
        anchor,
        "Note: S0-S3 are mutually exclusive patient-day states. G1 is the proportion of candidate days with a record in the primary JH-HLM channel. JH-HLM, Johns Hopkins Highest Level of Mobility; PT/OT, physical and occupational therapy; RN, registered nurse.",
    )
    add_body_before(
        anchor,
        "Interpretation: The specification separates eligibility, documented activity, missingness, and independent cross-field support. This separation makes phenotype implementation and reporting reproducible.",
    )
    table2_caption = add_body_before(
        anchor,
        "Table 2. Cross-field diagnostic performance of S3 against S1.",
    )
    diagnostic_rows = [
        ["Metric", "Direct structured marker", "Composite structured support"],
        ["Analytic days / stays", "3,696 / 2,706", "3,696 / 2,706"],
        ["Sensitivity, % (95% CI)", "82.5 (78.6-86.5)", "92.5 (89.7-95.1)"],
        ["Specificity, % (95% CI)", "86.2 (84.9-87.4)", "56.3 (54.3-58.2)"],
        ["Positive predictive value, % (95% CI)", "39.1 (35.6-42.7)", "18.6 (16.8-20.5)"],
        ["Negative predictive value, % (95% CI)", "97.9 (97.3-98.4)", "98.6 (98.0-99.1)"],
        ["Observed agreement, % (95% CI)", "85.8 (84.6-87.0)", "59.8 (58.0-61.6)"],
        ["Cohen kappa (95% CI)", "0.46 (0.42-0.50)", "0.18 (0.16-0.20)"],
    ]
    insert_native_table(doc, anchor, diagnostic_rows, widths=[2.0, 1.8, 1.8])
    add_body_before(
        anchor,
        "Note: S3 was the positive phenotype state and S1 the negative state; three S2 days were excluded as indeterminate. The structured markers were cross-field references, not clinical gold standards. CIs used 10,000 bootstrap replicates clustered by stay_id.",
    )
    add_body_before(
        anchor,
        "Interpretation: The direct marker supported confirmation of S3 with moderate overall agreement. Composite support was useful for sensitive screening but was non-specific for confirming out-of-bed activity.",
    )

    # Add references 46 and 47 at the end of the reference list.
    references_h = find_exact(doc, "References")
    ref_idx = next(i for i, p in enumerate(doc.paragraphs) if p._element is references_h._element)
    last_ref = doc.paragraphs[-1]
    ref_run_template = next(
        (deepcopy(run._r.rPr) for run in last_ref.runs if run._r.rPr is not None),
        None,
    )
    for ref in REFERENCES_TO_ADD:
        p = doc.add_paragraph(ref)
        if last_ref._p.pPr is not None:
            if p._p.pPr is not None:
                p._p.remove(p._p.pPr)
            p._p.insert(0, deepcopy(last_ref._p.pPr))
        for run in p.runs:
            if ref_run_template is not None:
                if run._r.rPr is not None:
                    run._r.remove(run._r.rPr)
                run._r.insert(0, deepcopy(ref_run_template))
        # Move to immediately after the prior reference list element.
        last_ref._p.addnext(p._p)
        last_ref = p

    doc.core_properties.title = TITLE
    path = OUT / "ACI_Main_Manuscript.docx"
    doc.save(path)
    return path, baseline_elements


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "Figures").mkdir(exist_ok=True)
    (OUT / "Drawio_Sources").mkdir(exist_ok=True)
    main_path, baseline_elements = build_main()
    appendix_path = append_baseline_to_appendix(baseline_elements)

    # Title page.
    title_doc = Document(SOURCE_TITLE)
    replace_text(find_paragraph(title_doc, "Measuring Documented ICU Rehabilitation Opportunities"), TITLE)
    for p in title_doc.paragraphs:
        if p.text.startswith("Keywords"):
            idx = next(i for i, x in enumerate(title_doc.paragraphs) if x._element is p._element)
            replace_text(title_doc.paragraphs[idx + 1], "Computable Phenotype; Electronic Health Records; Critical Care; Data Quality; Rehabilitation")
            break
        if p.text.startswith("Abstract:"):
            replace_text(
                p,
                "Structured abstract. Main text: approximately 4,900 words. Tables: 5. Figures: 6. References: 47. Multimedia appendix: 5 supplementary tables.",
            )
    title_doc.save(OUT / "ACI_Title_Page.docx")

    # Cover letter.
    cover = Document(SOURCE_COVER)
    cover_texts = [
        "Dear Editor,",
        f"We submit \u201c{TITLE}\u201d as a Research Article in Applied Clinical Informatics.",
        "The manuscript develops a computable four-state EHR phenotype for ICU rehabilitation opportunities and cross-field validates it across 3,699 patient-days from 2,706 record-complete stays.",
        "The stable measurement result is a 90.2% bed-level documentation share. Direct structured evidence showed 82.5% sensitivity and 86.2% specificity for S3 against S1, with kappa 0.46. Composite support was sensitive but non-specific. Removing discordant S1 days reduced the observed missed-opportunity proportion from 90.2% to 77.7%.",
        "The study also quantifies how completeness gates, documentation intensity, and policy definitions alter quality indicators and downstream estimates. Target trial results are used as a measurement stress test, not as a clinical effectiveness claim.",
        "The work responds directly to the informatics need for computable phenotype specifications, cross-field validation, and transparent reporting of documentation quality. The manuscript provides a pragmatic phenotype specification and a minimum reporting set for reuse across EHR systems.",
        "The study used MIMIC-IV under a credentialed PhysioNet agreement, followed STROBE and RECORD-PE, and reports all limitations. The author declares no competing interests. The manuscript is not under consideration elsewhere.",
        "Thank you for considering our work.",
        "Sincerely,\nJiahao Hu, ORCID 0009-0003-8104-8582\nDepartment of Rehabilitation Medicine\nThe Second Affiliated Hospital of Dalian Medical University\nDalian, Liaoning, China",
    ]
    while len(cover.paragraphs) < len(cover_texts):
        cover.add_paragraph()
    for p, text in zip(cover.paragraphs, cover_texts):
        replace_text(p, text)
    for p in list(cover.paragraphs)[len(cover_texts):]:
        remove_paragraph(p)
    cover.save(OUT / "ACI_Cover_Letter.docx")

    # Reuse reporting checklist and diagram/figure sources.
    shutil.copy2(SOURCE_CHECKLIST, OUT / "ACI_STROBE_RECORD_PE_Checklist.docx")
    for file in sorted(SOURCE_FIGURES.glob("*.pdf")):
        shutil.copy2(file, OUT / "Figures" / file.name)
    for file in sorted(SOURCE_DRAWIO.glob("*")):
        if file.is_file():
            shutil.copy2(file, OUT / "Drawio_Sources" / file.name)

    # Carry the newly computed performance outputs into the package.
    shutil.copy2(PERF, OUT / "aci_cross_field_performance.json")
    shutil.copy2(
        ROOT / "outputs" / "analysis" / "aci_cross_field_performance.csv",
        OUT / "aci_cross_field_performance.csv",
    )

    files = [p for p in OUT.rglob("*") if p.is_file()]
    manifest = {
        "target_journal": "Applied Clinical Informatics",
        "title": TITLE,
        "source_manuscript": str(SOURCE_MAIN),
        "files": [
            {
                "path": str(p.relative_to(OUT)),
                "bytes": p.stat().st_size,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for p in sorted(files)
        ],
    }
    (OUT / "ACI_File_Manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(main_path)
    print(appendix_path)


if __name__ == "__main__":
    main()
