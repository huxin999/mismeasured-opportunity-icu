"""Clarify the Figure 6 confidence-interval caption without rebuilding the DOCX."""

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
    caption = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.startswith("Figure 6. Negative controls")
    )
    old = (
        "Panel A is a diverging bar chart for missed turning and oral care. "
        "Panel B is an area chart"
    )
    new = (
        "Panel A is a diverging bar chart for missed turning and oral care; "
        "horizontal lines and caps show 95% confidence intervals. "
        "Panel B is an area chart"
    )
    applied = 0
    for run in caption.runs:
        if old in run.text:
            run.text = run.text.replace(old, new, 1)
            applied += 1
            break
    if applied != 1:
        raise RuntimeError("Could not update Figure 6 caption")
    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError("Embedded media changed")
    print("Updated Figure 6 caption; all media hashes unchanged.")


if __name__ == "__main__":
    main()
