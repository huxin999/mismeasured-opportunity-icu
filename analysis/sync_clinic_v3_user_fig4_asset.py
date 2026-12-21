"""Synchronize the standalone CLINIC V3 Figure 4 assets with ICU F4.png."""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "ICU F4.png"
FIG_DIR = ROOT / "manuscript" / "CLINIC_V3" / "figures"
PNG = FIG_DIR / "figure4_lollipop_and_bubbles.png"
PDF = FIG_DIR / "figure4_lollipop_and_bubbles.pdf"


def main() -> None:
    shutil.copy2(SOURCE, PNG)
    image = Image.open(SOURCE).convert("RGB")
    image.save(PDF, "PDF", resolution=300.0)
    print("Synchronized standalone Figure 4 PNG and PDF with ICU F4.png.")


if __name__ == "__main__":
    main()
