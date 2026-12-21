"""Correct the Table 1 pooled MRO >=2-day group size without rebuilding the DOCX."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from docx import Document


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
    cell = doc.tables[0].cell(0, 4)
    paragraph = cell.paragraphs[0]
    old = "MRO ≥2 days (n = 606)"
    new = "MRO ≥2 days (n = 751)"
    if paragraph.text.strip() != old:
        raise RuntimeError(f"Unexpected Table 1 header: {paragraph.text!r}")
    applied = 0
    for run in paragraph.runs:
        if old in run.text:
            run.text = run.text.replace(old, new, 1)
            applied += 1
            break
    if applied != 1:
        raise RuntimeError("Could not update Table 1 header")
    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError("Embedded media changed")
    print("Corrected Table 1 MRO >=2-day group size to 751; all media unchanged.")


if __name__ == "__main__":
    main()
