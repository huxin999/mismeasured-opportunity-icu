"""Write the public GitHub URL into the current V3 manuscript and title page."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "manuscript" / "CLINIC_V3" / "CLINIC_Manuscript_V3.docx"
URL = "https://github.com/huxin999/mismeasured-opportunity-icu"


def media_hashes(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as archive:
        return {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in sorted(archive.namelist())
            if name.startswith("word/media/") and not name.endswith("/")
        }


def set_paragraph_with_link(paragraph, before: str, after: str = "") -> None:
    p = paragraph._p
    p_pr = p.find(qn("w:pPr"))
    for child in list(p):
        if child is not p_pr:
            p.remove(child)
    if before:
        paragraph.add_run(before)
    relationship_id = paragraph.part.relate_to(URL, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    run_properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    run_properties.extend([color, underline])
    run.append(run_properties)
    text = OxmlElement("w:t")
    text.text = URL
    run.append(text)
    hyperlink.append(run)
    p.append(hyperlink)
    if after:
        paragraph.add_run(after)


def update_main() -> None:
    before = media_hashes(MAIN)
    doc = Document(MAIN)
    for index, paragraph in enumerate(doc.paragraphs):
        if paragraph.text.strip() == "Data availability":
            data = doc.paragraphs[index + 1]
            set_paragraph_with_link(
                data,
                "Non-sensitive aggregate results, figure source data, and a "
                "reproduction guide are publicly available at ",
                ". Credentialed patient-level MIMIC-IV records are not redistributed.",
            )
        elif paragraph.text.strip() == "Code availability":
            code = doc.paragraphs[index + 1]
            set_paragraph_with_link(
                code,
                "The analysis code, R figure-generation scripts, tests, "
                "configuration, audit scripts, and aggregate results are publicly "
                "available at ",
                ".",
            )
    doc.save(MAIN)
    after = media_hashes(MAIN)
    if before != after:
        raise RuntimeError("Embedded media changed while updating manuscript URL")


def update_title_page() -> None:
    candidates = list(
        (Path(r"D:\Users\hp\Downloads")).glob("*含作者信息*.docx")
    )
    candidates = [
        path for path in candidates if not path.name.startswith("~$")
    ]
    if len(candidates) != 1:
        raise RuntimeError(f"Could not identify identified title page: {candidates}")
    path = candidates[0]
    doc = Document(path)
    for index, paragraph in enumerate(doc.paragraphs):
        if paragraph.text.strip() == "Data availability":
            data = doc.paragraphs[index + 1]
            set_paragraph_with_link(
                data,
                "MIMIC-IV v3.1 is distributed by PhysioNet to credentialed users "
                "under a data use agreement. Analytic code, R figure scripts, "
                "configuration files, audit scripts, and aggregate outputs are "
                "publicly available at ",
                ". Individual-level records cannot be shared by the author.",
            )
        elif paragraph.text.strip() == "Code availability":
            code = doc.paragraphs[index + 1]
            set_paragraph_with_link(
                code,
                "The analysis code, R figure-generation scripts, tests, "
                "configuration, audit scripts, and aggregate results are publicly "
                "available at ",
                ".",
            )
    doc.save(path)


def main() -> None:
    update_main()
    update_title_page()
    print("Synchronized GitHub URL to manuscript and identified title page.")


if __name__ == "__main__":
    main()
