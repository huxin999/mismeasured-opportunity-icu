"""Replace only embedded Figure 4 and protect all other DOCX media."""

from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "manuscript" / "CLINIC_V3" / "CLINIC_Manuscript_V3.docx"
PNG = (
    ROOT
    / "manuscript"
    / "CLINIC_V3"
    / "figures"
    / "figure4_lollipop_and_bubbles.png"
)
TEMP = DOCX.with_suffix(".tmp.docx")
PROTECTED = {
    "word/media/image1.png": "f6dc198e9215206c032763c125a0bcebb084e506458d75bf01ee838a5421fe49",
    "word/media/image2.png": "6baf100e5ae49462a067cb5591683bb6bf369e6ab97f5290a8443481934bf02a",
    "word/media/image3.png": "fcafb01a498c157684a82b2b42f7c2d95aad9187b80c3149905a8a98eb1ce956",
    "word/media/image5.png": "c21a284e8fd9c4a87d73e609a026ad33906f5e682c18a3541855a06f981c989c",
    "word/media/image6.png": "76a65d8523e1b8b4104cdab9cf24d2e0e0ddef9e802d7fbb0e428a7a7b84537f",
}


def main() -> None:
    replacement = PNG.read_bytes()
    with zipfile.ZipFile(DOCX) as source, zipfile.ZipFile(
        TEMP, "w", compression=zipfile.ZIP_DEFLATED
    ) as target:
        for info in source.infolist():
            data = replacement if info.filename == "word/media/image4.png" else source.read(info.filename)
            target.writestr(info, data)
    os.replace(TEMP, DOCX)
    with zipfile.ZipFile(DOCX) as archive:
        hashes = {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in archive.namelist()
            if name.startswith("word/media/") and not name.endswith("/")
        }
    for name, expected in PROTECTED.items():
        if hashes[name] != expected:
            raise RuntimeError(f"Protected media changed: {name}")
    if hashes["word/media/image4.png"] != hashlib.sha256(replacement).hexdigest():
        raise RuntimeError("Figure 4 replacement failed")
    print("Replaced Figure 4 only; all other media unchanged.")


if __name__ == "__main__":
    main()
