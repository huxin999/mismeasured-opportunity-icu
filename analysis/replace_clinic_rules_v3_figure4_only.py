"""Replace and reflow only Figure 4 in both CLINIC RULES V3 DOCX files."""

from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
FIGURE = PACK / "figures" / "figure4_lollipop_and_bubbles.png"
TARGETS = {
    PACK / "CLINIC_Manuscript_V3.docx": "word/media/image4.png",
    PACK / "CLINIC_Manuscript_V3_Humanized.docx": "word/media/image6.png",
}
OLD_WP_EXTENT = 'cx="5943600" cy="2687320"'
OLD_DRAWING_EXTENT = 'cx="5943600" cy="2687541"'
NEW_EXTENT = 'cx="5943600" cy="4484716"'
LOCKED_HUMANIZED_FIGURE1_SHA256 = (
    "1305a5f313bab3aa3157d75691060e4576404ce8c667a95d38d392dc67563313"
)


def replace_figure4(docx: Path, member: str, replacement: bytes) -> None:
    temp = docx.with_suffix(".figure4-only.tmp.docx")
    with zipfile.ZipFile(docx, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }

    if docx.name == "CLINIC_Manuscript_V3_Humanized.docx":
        locked_hash = hashlib.sha256(
            original_parts["word/media/image3.png"]
        ).hexdigest()
        if locked_hash != LOCKED_HUMANIZED_FIGURE1_SHA256:
            raise RuntimeError(
                "Locked Humanized Figure 1 no longer matches its approved hash"
            )

    document_xml = original_parts["word/document.xml"].decode("utf-8")
    wp_count = document_xml.count(OLD_WP_EXTENT)
    drawing_count = document_xml.count(OLD_DRAWING_EXTENT)
    if wp_count != 1 or drawing_count != 1:
        raise RuntimeError(
            f"Unexpected Figure 4 extent entries in {docx.name}: "
            f"word-processing={wp_count}, drawing={drawing_count}"
        )
    document_xml = document_xml.replace(OLD_WP_EXTENT, NEW_EXTENT)
    document_xml = document_xml.replace(OLD_DRAWING_EXTENT, NEW_EXTENT)

    new_parts = dict(original_parts)
    new_parts["word/document.xml"] = document_xml.encode("utf-8")
    new_parts[member] = replacement

    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as target:
        with zipfile.ZipFile(docx, "r") as source:
            for info in source.infolist():
                data = b"" if info.is_dir() else new_parts[info.filename]
                target.writestr(info, data)
    os.replace(temp, docx)

    with zipfile.ZipFile(docx, "r") as archive:
        final_parts = {
            info.filename: archive.read(info.filename)
            for info in archive.infolist()
            if not info.is_dir()
        }
    if final_parts[member] != replacement:
        raise RuntimeError(f"Figure 4 replacement failed in {docx.name}")
    if final_parts["word/document.xml"].decode("utf-8").count(NEW_EXTENT) != 2:
        raise RuntimeError(f"Figure 4 extent update failed in {docx.name}")
    for name, original in original_parts.items():
        if name not in {member, "word/document.xml"} and final_parts[name] != original:
            raise RuntimeError(f"An unrelated DOCX part changed: {docx.name}:{name}")

    print(f"{docx.name}: replaced {member} and updated Figure 4 display size")


def main() -> None:
    replacement = FIGURE.read_bytes()
    for docx, member in TARGETS.items():
        replace_figure4(docx, member, replacement)
    print("Replaced Figure 4 in both CLINIC RULES V3 manuscripts.")


if __name__ == "__main__":
    main()
