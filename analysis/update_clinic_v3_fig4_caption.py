"""Update Figure 4 caption to explain bubble area and legend values."""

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
        if paragraph.text.startswith("Figure 4. Definition dependence")
    )
    new_body = (
        " Panel A shows estimates and intervals for six definitions or policies. "
        "Panel B relates each estimate to its effective Strategy-A sample size; "
        "bubble area is proportional to the effective sample size, and the legend "
        "shows values of 68, 158, and 1,045."
    )
    if len(caption.runs) != 2:
        raise RuntimeError(f"Unexpected Figure 4 caption runs: {len(caption.runs)}")
    caption.runs[1].text = new_body
    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError("Embedded media changed")
    print("Updated Figure 4 caption; all media hashes unchanged.")


if __name__ == "__main__":
    main()
