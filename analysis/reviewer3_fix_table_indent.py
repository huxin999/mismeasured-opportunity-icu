"""Restore table indent properties removed by WPS while preserving all media."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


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
    for table in doc.tables:
        tbl_pr = table._tbl.tblPr
        indent = tbl_pr.find(qn("w:tblInd"))
        if indent is None:
            indent = OxmlElement("w:tblInd")
            tbl_pr.append(indent)
        indent.set(qn("w:type"), "dxa")
        indent.set(qn("w:w"), "120")
    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError("Embedded media changed while restoring table indents")
    print("Restored table indents; all embedded media hashes unchanged.")


if __name__ == "__main__":
    main()
