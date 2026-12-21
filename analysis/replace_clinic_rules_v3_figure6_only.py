"""Replace only Figure 6 in the GitHub-synced final DOCX."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
FIGURE = PACK / "figures" / "figure6_negative_controls_and_dilution.png"
TARGET = "word/media/image8.png"


def main() -> None:
    replacement = FIGURE.read_bytes()
    temp = DOCX.with_suffix(".figure6-only.tmp.docx")
    with zipfile.ZipFile(DOCX, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }
    new_parts = dict(original_parts)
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
        raise RuntimeError("Figure 6 replacement failed")
    for name, original in original_parts.items():
        if name != TARGET and final_parts[name] != original:
            raise RuntimeError(f"An unrelated DOCX part changed: {name}")
    print(f"Replaced only Figure 6 with {FIGURE}")


if __name__ == "__main__":
    main()
