"""Finalize the identified title page for a single author."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt


PATH = Path(r"D:\Users\hp\Downloads\题名页_含作者信息.docx")


def set_text(paragraph, text: str) -> None:
    if paragraph.runs:
        run = paragraph.runs[0]
        run.text = text
        for extra in paragraph.runs[1:]:
            extra._element.getparent().remove(extra._element)
    else:
        run = paragraph.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.bold = False
    run.italic = False


def remove_paragraph(paragraph) -> None:
    element = paragraph._element
    element.getparent().remove(element)


def main() -> None:
    doc = Document(PATH)
    paragraphs = list(doc.paragraphs)

    for paragraph in paragraphs:
        text = paragraph.text.strip()
        if text == "Authors":
            set_text(paragraph, "Author")
        elif text == "Authors' contributions":
            set_text(paragraph, "Author contributions")
        elif text.startswith("Jiahao Hu1,2"):
            set_text(paragraph, "Jiahao Hu1, ORCID 0009-0003-8104-8582")
        elif text.startswith("[Author 2 full name]"):
            remove_paragraph(paragraph)
        elif text.startswith("[Corresponding author full name]"):
            remove_paragraph(paragraph)
        elif text.startswith("1 Department of Rehabilitation Medicine"):
            set_text(
                paragraph,
                "1 Department of Rehabilitation Medicine, The Second Affiliated "
                "Hospital of Dalian Medical University, Dalian, Liaoning, China",
            )
        elif text.startswith("2 [College or school of rehabilitation]"):
            remove_paragraph(paragraph)
        elif text.startswith("[Full name], [Department]"):
            set_text(paragraph, "[To be completed before submission.]")
        elif text.startswith("AUTHOR INPUT REQUIRED"):
            set_text(
                paragraph,
                "This research received no specific grant from any funding "
                "agency in the public, commercial, or not-for-profit sectors.",
            )
        elif text.startswith("AUTHOR CONFIRMATION REQUIRED. Proposed statement"):
            set_text(paragraph, "The author declares no competing interests.")
        elif text.startswith("AUTHOR CONFIRMATION REQUIRED. Proposed CRediT"):
            set_text(
                paragraph,
                "Jiahao Hu: Conceptualization, Data curation, Formal analysis, "
                "Investigation, Methodology, Project administration, Resources, "
                "Software, Supervision, Validation, Visualization, "
                "Writing – original draft, Writing – review & editing.",
            )
        elif text.startswith("MIMIC-IV v3.1 is distributed by PhysioNet"):
            set_text(
                paragraph,
                "MIMIC-IV v3.1 is distributed by PhysioNet to credentialed users "
                "under a data use agreement. Analytic code, configuration files, "
                "audit scripts, figure source code, and aggregate outputs will be "
                "available at [PUBLIC GITHUB URL TO BE INSERTED AFTER DEPOSITION]. "
                "An archived release with DOI [ARCHIVE DOI TO BE INSERTED] will be "
                "deposited before submission. Individual-level records cannot be "
                "shared by the author.",
            )
        elif text.startswith("Secondary analysis of a de-identified"):
            set_text(
                paragraph,
                "Secondary analysis of a de-identified, credentialed database. No "
                "prospective recruitment, biological sampling, or patient contact "
                "occurred. [INSTITUTIONAL DETERMINATION TO BE INSERTED: use the exact "
                "IRB/exemption wording and reference number, if assigned, supplied by "
                "the author's institution.]",
            )
        elif text.startswith("During this work, the authors used OpenAI Codex"):
            set_text(
                paragraph,
                "During this work, the author used OpenAI Codex to support code "
                "development, analysis documentation, language editing, and reference "
                "consistency checks. No patient-level records were provided to the "
                "AI service. The author reviewed and edited all output and takes full "
                "responsibility for the publication.",
            )
        elif text.startswith(
            "The MIMIC-IV database is maintained by the MIT Laboratory"
        ) or text.startswith("The author thanks the MIT Laboratory"):
            set_text(
                paragraph,
                "The author thanks the MIT Laboratory for Computational Physiology "
                "and the PhysioNet team for maintaining and distributing MIMIC-IV. "
                "No endorsement by the data providers is implied.",
            )

    doc.core_properties.author = "Jiahao Hu"
    doc.core_properties.last_modified_by = "Jiahao Hu"
    heading_texts = {
        "Author",
        "Affiliations",
        "Corresponding author",
        "Manuscript metrics",
        "Keywords",
        "Funding",
        "Competing interests",
        "Author contributions",
        "Data availability",
        "Code availability",
        "Ethics approval and consent to participate",
        "Consent for publication",
        "Clinical trial number",
        "Declaration of generative AI use in the writing process",
        "Acknowledgements",
    }
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text == "Title page":
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(8)
        elif text in heading_texts:
            paragraph.paragraph_format.space_before = Pt(5)
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.keep_with_next = True
        elif text:
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(3)
    doc.save(PATH)
    print("Updated the single-author title page.")


if __name__ == "__main__":
    main()
