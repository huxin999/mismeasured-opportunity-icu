"""Replace only embedded Figures 4–6 while preserving all other DOCX parts."""

from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
DOCX = PACK / "CLINIC_Manuscript_V3.docx"
TEMP = PACK / "CLINIC_Manuscript_V3.tmp.docx"
REPLACEMENTS = {
    "word/media/image4.png": PACK / "figures" / "figure4_lollipop_and_bubbles.png",
    "word/media/image5.png": PACK / "figures" / "figure5_robustness_dumbbell.png",
    "word/media/image6.png": PACK / "figures" / "figure6_negative_controls_and_dilution.png",
}
PROTECTED = {
    "word/media/image1.png": "f6dc198e9215206c032763c125a0bcebb084e506458d75bf01ee838a5421fe49",
    "word/media/image2.png": "6baf100e5ae49462a067cb5591683bb6bf369e6ab97f5290a8443481934bf02a",
    "word/media/image3.png": "fcafb01a498c157684a82b2b42f7c2d95aad9187b80c3149905a8a98eb1ce956",
}


def main() -> None:
    replacement_bytes = {
        name: path.read_bytes() for name, path in REPLACEMENTS.items()
    }
    with zipfile.ZipFile(DOCX, "r") as source, zipfile.ZipFile(
        TEMP, "w", compression=zipfile.ZIP_DEFLATED
    ) as target:
        for info in source.infolist():
            data = replacement_bytes.get(info.filename, source.read(info.filename))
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
    for name, path in REPLACEMENTS.items():
        expected = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[name] != expected:
            raise RuntimeError(f"Replacement failed: {name}")
    print("Replaced Figures 4, 5, and 6 only.")
    for name, digest in hashes.items():
        print(name, digest)


if __name__ == "__main__":
    main()
