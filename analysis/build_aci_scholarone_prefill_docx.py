from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from docx import Document


ROOT = Path(r"D:\1219ICU")
PACKAGE = ROOT / "manuscript" / "ACI_RulesRegenerated_Package"
UPLOAD = ROOT / "manuscript" / "ACI_Submission_Upload_Files"

TITLE_PAGE = PACKAGE / "ACI_Title_Page.docx"
MAIN = PACKAGE / "ACI_Main_Manuscript.docx"
OUTPUT = UPLOAD / "ACI_NonAnonymized_Main_with_Title_Page.docx"


def main() -> None:
    UPLOAD.mkdir(parents=True, exist_ok=True)

    title_doc = Document(TITLE_PAGE)
    main_doc = Document(MAIN)
    body = main_doc._element.body

    first_original = next(
        child for child in body.iterchildren()
        if child.tag != "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr"
    )
    insertion_index = list(body).index(first_original)

    for offset, paragraph in enumerate(title_doc.paragraphs):
        body.insert(insertion_index + offset, deepcopy(paragraph._p))

    main_doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
