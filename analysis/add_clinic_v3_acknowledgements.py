"""Insert Acknowledgements into the current V3 DOCX without rebuilding it."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import Pt


ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "manuscript" / "CLINIC_V3" / "CLINIC_Manuscript_V3.docx"


def media_hashes(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as archive:
        return {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in sorted(archive.namelist())
            if name.startswith("word/media/") and not name.endswith("/")
        }


def main() -> None:
    before = media_hashes(DOCX)
    doc = Document(DOCX)
    paragraphs = [" ".join(p.text.split()) for p in doc.paragraphs]
    if "Acknowledgements" in paragraphs:
        print("Acknowledgements already present; no change.")
        return
    references = next(
        p for p in doc.paragraphs if p.text.strip() == "References"
    )
    heading = references.insert_paragraph_before(style="Normal")
    heading.paragraph_format.space_before = Pt(8)
    heading.paragraph_format.keep_with_next = True
    run = heading.add_run("Acknowledgements")
    run.bold = True

    body = references.insert_paragraph_before(style="Normal")
    run = body.add_run(
        "The author thanks the MIT Laboratory for Computational Physiology "
        "and the PhysioNet team for maintaining and distributing MIMIC-IV. "
        "No endorsement by the data providers is implied."
    )
    run.bold = False
    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError("Embedded media changed while adding Acknowledgements")
    print("Inserted Acknowledgements; all embedded media hashes unchanged.")


if __name__ == "__main__":
    main()
