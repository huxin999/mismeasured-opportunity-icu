"""Replace and reflow only Figure 5 in the GitHub-synced final DOCX."""

from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
FIGURE = PACK / "figures" / "figure5_robustness_dumbbell.png"
TARGET = "word/media/image7.png"
OLD_WP_EXTENT = 'cx="5943600" cy="3315335"'
OLD_DRAWING_EXTENT = 'cx="5943600" cy="3315903"'
NEW_EXTENT = 'cx="5943600" cy="4238045"'
LOCKED_FIGURE1_SHA256 = (
    "1305a5f313bab3aa3157d75691060e4576404ce8c667a95d38d392dc67563313"
)


def main() -> None:
    replacement = FIGURE.read_bytes()
    temp = DOCX.with_suffix(".figure5-only.tmp.docx")

    with zipfile.ZipFile(DOCX, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }

    if hashlib.sha256(original_parts["word/media/image3.png"]).hexdigest() != LOCKED_FIGURE1_SHA256:
        raise RuntimeError("Locked Figure 1 changed before Figure 5 update")

    document_xml = original_parts["word/document.xml"].decode("utf-8")
    wp_count = document_xml.count(OLD_WP_EXTENT)
    drawing_count = document_xml.count(OLD_DRAWING_EXTENT)
    if wp_count != 1 or drawing_count != 1:
        raise RuntimeError(
            f"Unexpected Figure 5 extents: word-processing={wp_count}, drawing={drawing_count}"
        )
    document_xml = document_xml.replace(OLD_WP_EXTENT, NEW_EXTENT)
    document_xml = document_xml.replace(OLD_DRAWING_EXTENT, NEW_EXTENT)

    new_parts = dict(original_parts)
    new_parts["word/document.xml"] = document_xml.encode("utf-8")
    new_parts[TARGET] = replacement

    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as target:
        with zipfile.ZipFile(DOCX, "r") as source:
            for info in source.infolist():
                data = b"" if info.is_dir() else new_parts[info.filename]
                target.writestr(info, data)
    os.replace(temp, DOCX)

    with zipfile.ZipFile(DOCX, "r") as archive:
        final_parts = {
            info.filename: archive.read(info.filename)
            for info in archive.infolist()
            if not info.is_dir()
        }
    if final_parts[TARGET] != replacement:
        raise RuntimeError("Figure 5 replacement failed")
    if final_parts["word/document.xml"].decode("utf-8").count(NEW_EXTENT) != 2:
        raise RuntimeError("Figure 5 extent update failed")
    if hashlib.sha256(final_parts["word/media/image3.png"]).hexdigest() != LOCKED_FIGURE1_SHA256:
        raise RuntimeError("Locked Figure 1 changed during Figure 5 update")
    for name, original in original_parts.items():
        if name not in {TARGET, "word/document.xml"} and final_parts[name] != original:
            raise RuntimeError(f"An unrelated DOCX part changed: {name}")

    print(f"Replaced only Figure 5 in {DOCX}")
    print("Updated display size to 6.5 x 4.6348 inches.")


if __name__ == "__main__":
    main()
