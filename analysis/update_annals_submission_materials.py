"""Update Annals cover letter and title pages to the current final manuscript."""

from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manuscript" / "CLINIC_RULES_V3" / "submission_Annals_of_Intensive_Care"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE_DOCX = (
    ROOT
    / "manuscript"
    / "CLINIC_RULES_V3"
    / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
)
MAIN_DOCX = OUT / "Main_Manuscript.docx"
REVIEW_DIR = OUT / "Author_Review_Copy"
REVIEW_DOCX = REVIEW_DIR / "Main_Manuscript_With_Figures.docx"

FINAL_TITLE = (
    "Mismeasured Opportunity: How Exposure Definition Shapes Estimates of "
    "Documented ICU Rehabilitation and Days Outside Observed Acute Care"
)
OLD_TITLE = (
    "Mismeasured Opportunity: How Exposure Definition Shapes Estimates of "
    "Underused ICU Rehabilitation"
)


def rename_figure_heading(document: Document) -> None:
    heading = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.strip() == "Figures"
    )
    if not heading.runs:
        heading.add_run("Figure legends")
    else:
        heading.runs[0].text = "Figure legends"
        for run in heading.runs[1:]:
            run.text = ""


def remove_embedded_main_figures(document: Document) -> None:
    paragraphs = list(document.paragraphs)
    heading_index = next(
        index
        for index, paragraph in enumerate(paragraphs)
        if paragraph.text.strip() == "Figures"
    )
    rename_figure_heading(document)

    relationships_to_drop: set[str] = set()
    removed = 0
    for paragraph in paragraphs[heading_index + 1 :]:
        if paragraph.text.strip() == "Acknowledgements" or (
            paragraph.style.name.startswith("Heading")
            and paragraph.text.strip() != "Figure legends"
        ):
            break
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
    for relationship_id in relationships_to_drop:
        document.part.drop_rel(relationship_id)


def prepare_main_manuscript() -> tuple[Path, Path]:
    """Create separate submission and author-review manuscripts."""
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_DOCX, REVIEW_DOCX)
    review_document = Document(REVIEW_DOCX)
    rename_figure_heading(review_document)
    review_document.save(REVIEW_DOCX)

    shutil.copy2(SOURCE_DOCX, MAIN_DOCX)
    document = Document(MAIN_DOCX)
    remove_embedded_main_figures(document)
    document.save(MAIN_DOCX)
    return MAIN_DOCX, REVIEW_DOCX


def copy_vector_figures() -> None:
    source = ROOT / "manuscript" / "CLINIC_RULES_V3" / "figures"
    target = OUT / "Figures"
    target.mkdir(parents=True, exist_ok=True)
    names = [
        "figure1_technical_roadmap.pdf",
        "figure2_funnel_and_area.pdf",
        "figure3_heatmap_and_mro_distribution.pdf",
        "figure4_lollipop_and_bubbles.pdf",
        "figure5_robustness_dumbbell.pdf",
        "figure6_negative_controls_and_dilution.pdf",
    ]
    for number, name in enumerate(names, 1):
        shutil.copy2(source / name, target / f"Figure{number}.pdf")
    previews = REVIEW_DIR / "Figure_PNG_Previews"
    previews.mkdir(parents=True, exist_ok=True)
    for name in [
        "figure1_technical_roadmap.png",
        "figure2_funnel_and_area.png",
        "figure3_heatmap_and_mro_distribution.png",
        "figure4_lollipop_and_bubbles.png",
        "figure5_robustness_dumbbell.png",
        "figure6_negative_controls_and_dilution.png",
    ]:
        candidate = target / name
        if candidate.exists():
            shutil.move(candidate, previews / name)


def replace_text(paragraph, old: str, new: str) -> None:
    if old not in paragraph.text:
        return
    text = paragraph.text.replace(old, new)
    if not paragraph.runs:
        paragraph.add_run(text)
        return
    paragraph.runs[0].text = text
    for run in paragraph.runs[1:]:
        run.text = ""


def update_cover_letter() -> Path:
    source = ROOT / "Cover_Letter_Annals_of_Intensive_Care.docx"
    target = OUT / "Cover_Letter_Annals_of_Intensive_Care_Final.docx"
    shutil.copy2(source, target)
    document = Document(target)
    replacements = {
        (
            "We submit our manuscript, “Mismeasured Opportunity: How Exposure "
            "Definition Shapes Estimates of Underused ICU Rehabilitation,” for "
            "consideration as a Research Article in Annals of Intensive Care."
        ): (
            f"We submit our manuscript, “{FINAL_TITLE},” for consideration as a "
            "Research Article in Annals of Intensive Care."
        ),
        "3,699 eligible days": "3,699 algorithm-defined candidate days",
        (
            "Documented underuse was substantial: 3,336 of 3,699 eligible days "
            "were recorded as bed-level activity. The strict every-eligible-day "
            "strategy differed from natural practice by 13.05 acute-system-free "
            "days (95% CI, 8.41–16.46). A one-day grace strategy produced 2.01 "
            "days (95% CI, 0.64–3.32), and care-documentation adjustment "
            "produced 7.38 days (95% CI, 3.65–11.12). These results show strong "
            "dependence on strategy intensity and care-process specification."
        ): (
            "Of 3,699 algorithm-defined candidate days, 3,336 were recorded as "
            "bed-level activity. The stable finding was a large gap in "
            "documented out-of-bed activity. The strict every-candidate-day "
            "documentation strategy differed from natural practice by 13.05 "
            "acute-system-free days (full two-stage bootstrap 95% CI, "
            "8.25–16.50), with limited effective support. A one-day grace "
            "strategy produced 2.01 days (95% CI, 0.64–3.32), and "
            "care-documentation adjustment produced 7.38 days (95% CI, "
            "3.65–11.12). These results show strong dependence on strategy "
            "intensity and care-process specification."
        ),
        (
            "The manuscript provides a reproducible framework for documenting "
            "ICU mobility opportunities. It keeps the stable opportunity burden "
            "separate from the more specification-dependent strategy association."
        ): (
            "The manuscript provides a reproducible framework for measuring "
            "documented ICU mobility opportunities. It keeps the stable gap in "
            "documented out-of-bed activity separate from the more "
            "specification-dependent strategy association."
        ),
    }
    for paragraph in document.paragraphs:
        original = paragraph.text
        updated = original
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        if updated != original:
            replace_text(paragraph, original, updated)
    replace_text(
        document.paragraphs[3],
        document.paragraphs[3].text,
        "Of 3,699 algorithm-defined candidate days, 3,336 were recorded as "
        "bed-level activity. The stable finding was a large gap in documented "
        "out-of-bed activity. The outcome covered days outside the observed "
        "acute system, not days at home. The strict documentation-policy "
        "estimate differed from natural practice by 13.05 acute-system-free "
        "days (full two-stage bootstrap 95% CI, 8.25–16.50), with limited "
        "effective support (n=157.8). A one-day grace strategy produced 2.01 days "
        "(95% CI, 0.64–3.32), and care-documentation adjustment produced 7.38 "
        "days (95% CI, 3.65–11.12). Findings were restricted to the "
        "record-complete subgroup. These results show strong dependence on "
        "strategy intensity and care-process specification.",
    )
    document.save(target)
    return target


def update_title_page(source: Path, target_name: str, anonymous: bool) -> Path:
    target = OUT / target_name
    shutil.copy2(source, target)
    document = Document(target)
    for paragraph in document.paragraphs:
        text = paragraph.text
        updated = text.replace(OLD_TITLE, FINAL_TITLE)
        updated = updated.replace(
            "Abstract: 229 words. Main text: 3,572 words (Introduction through "
            "Conclusions). Tables: 3.",
            "Abstract: 250 words. Main text: 3,986 words (Introduction through "
            "Conclusions). Tables: 4.",
        )
        updated = updated.replace(
            "Supplementary material: 1 Word file containing 4 supplementary tables.",
            "Supplementary material: 1 Word file containing 6 supplementary tables.",
        )
        updated = updated.replace(
            "are publicly available at "
            "https://github.com/huxin999/mismeasured-opportunity-icu",
            "are available from the corresponding author upon reasonable request "
            "and will be deposited publicly at "
            "https://github.com/huxin999/mismeasured-opportunity-icu after "
            "institutional approval and acceptance",
        )
        if updated != text:
            replace_text(paragraph, text, updated)
        if not anonymous and paragraph.text.strip() == (
            "[To be completed before submission.]"
        ):
            replace_text(
                paragraph,
                paragraph.text,
                "Zheng Jinling\n"
                "The Second Affiliated Hospital of Dalian Medical University\n"
                "Dalian, Liaoning, China\n"
                "Telephone: 17709876361\n"
                "Email: [To be completed by the corresponding author]\n"
                "ORCID: [To be completed by the corresponding author]",
            )
    document.save(target)
    return target


def main() -> None:
    main_manuscript, review_manuscript = prepare_main_manuscript()
    copy_vector_figures()
    cover = update_cover_letter()
    anonymous = update_title_page(
        Path(r"D:\Users\hp\Downloads\题名页_匿名版.docx"),
        "Title_Page_Anonymized_Final.docx",
        anonymous=True,
    )
    identified = update_title_page(
        Path(r"D:\Users\hp\Downloads\题名页_含作者信息.docx"),
        "Title_Page_Identified_Final.docx",
        anonymous=False,
    )
    print(cover)
    print(anonymous)
    print(identified)
    print(main_manuscript)
    print(review_manuscript)


if __name__ == "__main__":
    main()
