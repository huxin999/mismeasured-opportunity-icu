"""Synchronize the user's final Figure 1 with the V3 assets and manuscripts."""

from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
FIG_DIR = PACK / "figures"
SOURCE = ROOT / "Figure1_V3_Final.png"
PNG = FIG_DIR / "figure1_technical_roadmap.png"
PDF = FIG_DIR / "figure1_technical_roadmap.pdf"
DOCX_FILES = (
    PACK / "CLINIC_Manuscript_V3.docx",
    PACK / "CLINIC_Manuscript_V3_Humanized.docx",
)

OLD_EXTENT = 'cx="5925185" cy="2567940"'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_docx_figure(path: Path, figure_bytes: bytes) -> None:
    temp = path.with_suffix(".figure1-final.tmp.docx")

    with zipfile.ZipFile(path, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }

    original_media_hashes = {
        name: sha256(data)
        for name, data in original_parts.items()
        if name.startswith("word/media/")
        and name != "word/media/image1.png"
    }
    document_xml = original_parts["word/document.xml"].decode("utf-8")

    with Image.open(SOURCE) as image:
        width, height = image.size

    width_emu = 5925185
    height_emu = round(width_emu * height / width)
    new_extent = f'cx="{width_emu}" cy="{height_emu}"'
    replacement_count = document_xml.count(OLD_EXTENT)
    if replacement_count != 2:
        raise RuntimeError(
            f"Expected two extents for image 1 in {path.name}; "
            f"found {replacement_count}"
        )
    document_xml = document_xml.replace(OLD_EXTENT, new_extent)

    replacement_parts = dict(original_parts)
    replacement_parts["word/document.xml"] = document_xml.encode("utf-8")
    replacement_parts["word/media/image1.png"] = figure_bytes

    with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as target:
        with zipfile.ZipFile(path, "r") as source:
            for info in source.infolist():
                target.writestr(info, replacement_parts[info.filename])
    os.replace(temp, path)

    with zipfile.ZipFile(path, "r") as archive:
        final_parts = {
            name: archive.read(name)
            for name in archive.namelist()
            if not name.endswith("/")
        }

    if final_parts["word/media/image1.png"] != figure_bytes:
        raise RuntimeError(f"Figure 1 media replacement failed in {path.name}")
    for name, expected in original_media_hashes.items():
        if sha256(final_parts[name]) != expected:
            raise RuntimeError(f"Protected media changed in {path.name}: {name}")
    final_xml = final_parts["word/document.xml"].decode("utf-8")
    if final_xml.count(new_extent) != 2:
        raise RuntimeError(f"Figure 1 extent update failed in {path.name}")

    print(
        f"{path.name}: image1 replaced; "
        f"image1 extent updated to {width_emu} x {height_emu} EMU"
    )


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)

    figure_bytes = SOURCE.read_bytes()
    shutil.copy2(SOURCE, PNG)

    with Image.open(SOURCE) as image:
        image.convert("RGB").save(PDF, "PDF", resolution=300.0)

    for docx in DOCX_FILES:
        replace_docx_figure(docx, figure_bytes)

    print("Synchronized final Figure 1 PNG, PDF, and both V3 manuscripts.")


if __name__ == "__main__":
    main()
