"""Reviewer-3 in-place corrections that preserve the user's embedded Figure 1."""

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
    corrections = 0

    density_paragraph = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.startswith("Full-cohort G1 was 51.21%.")
    )
    old = (
        "Within the record-complete subgroup, 2,703/2,706 stays had "
        "80%–100% eligible-day documentation."
    )
    new = (
        "Within the record-complete subgroup, 2,703/2,706 stays had "
        "80%–100% eligible-day documentation. Documentation density was too "
        "concentrated in this range for a stable lower-density stratum."
    )
    for run in density_paragraph.runs:
        if old in run.text:
            run.text = run.text.replace(old, new, 1)
            corrections += 1
            break
    if corrections != 1:
        raise RuntimeError("Could not apply record-density clarification")

    figure_caption = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.startswith("Figure 1. Technical roadmap.")
    )
    caption_corrections = 0
    for run in figure_caption.runs:
        if "The R-rendered workflow" in run.text:
            run.text = run.text.replace(
                "The R-rendered workflow", "The workflow", 1
            )
            caption_corrections += 1
            break
    if caption_corrections != 1:
        raise RuntimeError("Could not update Figure 1 caption")

    doc.save(DOCX)
    after = media_hashes(DOCX)
    if before != after:
        raise RuntimeError(
            f"Embedded media changed:\nbefore={before}\nafter={after}"
        )
    print("Applied two in-place corrections; all embedded media hashes unchanged.")
    for name, digest in after.items():
        print(name, digest)


if __name__ == "__main__":
    main()
