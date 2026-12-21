"""Replace only embedded Figures 2 and 3 while preserving every other DOCX part."""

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
    "word/media/image2.png": PACK / "figures" / "figure2_funnel_and_area.png",
    "word/media/image3.png": PACK / "figures" / "figure3_heatmap_and_mro_distribution.png",
}
PROTECTED = {
    "word/media/image1.png": "f6dc198e9215206c032763c125a0bcebb084e506458d75bf01ee838a5421fe49",
    "word/media/image4.png": "863ebed01ab140879e4c546dcd921d48d38c060a10a7277419376373b65b7dc6",
    "word/media/image5.png": "28ecda060a04d221f15650b5f81a0c3606c5cfeffad09f16c0bfbde8b80594fb",
    "word/media/image6.png": "6c8b69c7f5466b46ae70251c8d2ee5e5b21a6da9eea71eab7168928d638038dd",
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
    print("Replaced Figures 2 and 3 only.")
    for name, digest in hashes.items():
        print(name, digest)


if __name__ == "__main__":
    main()
