"""Verify Figure 1 lock state in the current Humanized V3 DOCX."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
MANIFEST = PACK / "F1_LOCK_MANIFEST.json"
def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    lock = json.loads(MANIFEST.read_text(encoding="utf-8"))
    docx = PACK / lock["document"]
    if lock["status"] != "locked":
        with ZipFile(docx) as archive:
            actual_hash = sha256(archive.read(lock["word_media_member"]))
        print(
            f"UNLOCKED: Figure 1 is not protected in {docx.name}; "
            f"current media SHA-256 is {actual_hash}."
        )
        return

    with ZipFile(docx) as archive:
        member = lock["word_media_member"]
        figure_bytes = archive.read(member)

    actual_hash = sha256(figure_bytes)
    expected_hash = lock["image_sha256"]
    if actual_hash != expected_hash:
        raise RuntimeError(
            "LOCKED FIGURE 1 CHANGED: "
            f"{member} is {actual_hash}, expected {expected_hash}"
        )

    document = Document(docx)
    if len(document.inline_shapes) < 3:
        raise RuntimeError("The expected Figure 1 inline image was not found")
    figure_shape = document.inline_shapes[2]
    relationship_id = figure_shape._inline.graphic.graphicData.pic.blipFill.blip.embed
    target = document.part.rels[relationship_id].target_ref
    if target != lock["word_relationship_target"]:
        raise RuntimeError(
            f"Figure 1 relationship changed: {target!r}, "
            f"expected {lock['word_relationship_target']!r}"
        )

    ratio = figure_shape.width / figure_shape.height
    if abs(ratio - lock["display_aspect_ratio"]) > 0.00001:
        raise RuntimeError(
            f"Figure 1 display ratio changed: {ratio:.6f}, "
            f"expected {lock['display_aspect_ratio']:.6f}"
        )

    print("PASS: locked Figure 1 is intact.")
    print(f"  document: {docx}")
    print(f"  member: {member}")
    print(f"  SHA-256: {actual_hash}")


if __name__ == "__main__":
    main()
