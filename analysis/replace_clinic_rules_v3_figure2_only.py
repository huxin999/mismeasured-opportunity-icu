"""Replace only Figure 2 in both CLINIC RULES V3 DOCX files."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
FIGURE = PACK / "figures" / "figure2_funnel_and_area.png"
TARGETS = {
    PACK / "CLINIC_Manuscript_V3.docx": "word/media/image2.png",
    PACK / "CLINIC_Manuscript_V3_Humanized.docx": "word/media/image4.png",
}
LOCKED_HUMANIZED_FIGURE1_SHA256 = (
    "1305a5f313bab3aa3157d75691060e4576404ce8c667a95d38d392dc67563313"
)


def replace_member(docx: Path, member: str, replacement: bytes) -> None:
    temp = docx.with_suffix(".figure2-only.tmp.docx")
    with zipfile.ZipFile(docx, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }

    if docx.name == "CLINIC_Manuscript_V3_Humanized.docx":
        import hashlib

        locked_hash = hashlib.sha256(
            original_parts["word/media/image3.png"]
        ).hexdigest()
        if locked_hash != LOCKED_HUMANIZED_FIGURE1_SHA256:
            raise RuntimeError(
                "Locked Humanized Figure 1 no longer matches its approved hash"
            )

    new_parts = dict(original_parts)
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
        raise RuntimeError(f"Figure 2 replacement failed in {docx.name}")
    for name, original in original_parts.items():
        if name != member and final_parts[name] != original:
            raise RuntimeError(f"An unrelated DOCX part changed: {docx.name}:{name}")

    print(f"{docx.name}: replaced only {member}")


def main() -> None:
    replacement = FIGURE.read_bytes()
    for docx, member in TARGETS.items():
        replace_member(docx, member, replacement)
    print("Replaced Figure 2 in both CLINIC RULES V3 manuscripts.")


if __name__ == "__main__":
    main()
