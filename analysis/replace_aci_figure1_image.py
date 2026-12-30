from __future__ import annotations

import os
import zipfile
from pathlib import Path


ROOT = Path(r"D:\1219ICU")
DOCX = ROOT / "manuscript" / "ACI_RulesRegenerated_Package" / "ACI_Main_Manuscript.docx"
NEW_PNG = ROOT / "outputs" / "figures" / "Figure1_larger_text.png"
TARGET = "word/media/image3.png"
TEMP = ROOT / "outputs" / "figures" / "_ACI_Main_Manuscript_figure1_update.docx"


def main():
    if not DOCX.exists() or not NEW_PNG.exists():
        raise FileNotFoundError
    new_bytes = NEW_PNG.read_bytes()
    with zipfile.ZipFile(DOCX, "r") as source, zipfile.ZipFile(
        TEMP, "w", compression=zipfile.ZIP_DEFLATED
    ) as target:
        for item in source.infolist():
            data = new_bytes if item.filename == TARGET else source.read(item.filename)
            target.writestr(item, data)
    os.replace(TEMP, DOCX)
    print(DOCX)


if __name__ == "__main__":
    main()
