"""Create the final Reviewer-3 manuscript with clickable public GitHub links."""

from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.shared import RGBColor


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer3_Revised.docx"
OUTPUT = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
URL = "https://github.com/huxin999/mismeasured-opportunity-icu"


def convert_run_to_external_hyperlink(document: Document, paragraph, run) -> None:
    relationship_id = document.part.relate_to(URL, RT.HYPERLINK, is_external=True)
    run.font.color.rgb = RGBColor(0x05, 0x63, 0xC1)
    run.font.underline = True

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id",
        relationship_id,
    )
    hyperlink.set(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}history",
        "1",
    )
    run_element = run._r
    parent = run_element.getparent()
    index = parent.index(run_element)
    parent.remove(run_element)
    hyperlink.append(run_element)
    parent.insert(index, hyperlink)


def main() -> None:
    shutil.copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)

    linked = 0
    for index in (70, 72):
        paragraph = document.paragraphs[index]
        matching = [run for run in paragraph.runs if run.text == URL]
        if len(matching) != 1:
            raise RuntimeError(
                f"Expected one plain GitHub URL in paragraph {index}; found {len(matching)}"
            )
        convert_run_to_external_hyperlink(document, paragraph, matching[0])
        linked += 1

    document.save(OUTPUT)

    def media_hashes(path: Path) -> dict[str, str]:
        with zipfile.ZipFile(path) as archive:
            return {
                name: hashlib.sha256(archive.read(name)).hexdigest()
                for name in archive.namelist()
                if name.startswith("word/media/") and not name.endswith("/")
            }

    if media_hashes(SOURCE) != media_hashes(OUTPUT):
        raise RuntimeError("Embedded media changed while syncing GitHub links")

    with zipfile.ZipFile(OUTPUT) as archive:
        rels = archive.read("word/_rels/document.xml.rels").decode("utf-8")
        xml = archive.read("word/document.xml").decode("utf-8")
    if rels.count(URL) != 1:
        raise RuntimeError("Public GitHub relationship was not written correctly")
    if xml.count("<w:hyperlink") != linked:
        raise RuntimeError("Both GitHub references are not external Word hyperlinks")

    print(f"Saved {OUTPUT}")
    print(f"Converted {linked} public GitHub URLs into external Word hyperlinks.")


if __name__ == "__main__":
    main()
