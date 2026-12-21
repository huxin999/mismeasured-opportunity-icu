"""Convert concatenated superscript citations in the current V3 DOCX to ranges."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
DOCX = PACK / "CLINIC_Manuscript_V3.docx"
OUT = PACK / "citation_range_audit.json"

TARGETS = {
    (6, 7, 8): "6–8",
    (14, 15): "14–15",
    (22, 23): "22–23",
    (24, 25): "24–25",
    (26, 27): "26–27",
    (30, 31): "30–31",
    (33, 34): "33–34",
    (35, 36): "35–36",
    (37, 38): "37–38",
    (39, 40): "39–40",
    (41, 42): "41–42",
}


def media_hashes(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as archive:
        return {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in sorted(archive.namelist())
            if name.startswith("word/media/") and not name.endswith("/")
        }


def superscript_number(run) -> int | None:
    run_properties = run.find(qn("w:rPr"))
    if run_properties is None:
        return None
    vertical = run_properties.find(qn("w:vertAlign"))
    if vertical is None or vertical.get(qn("w:val")) != "superscript":
        return None
    text_node = run.find(qn("w:t"))
    if text_node is None or not (text_node.text or "").isdigit():
        return None
    return int(text_node.text)


def visible_text(run) -> str:
    return "".join((node.text or "") for node in run.findall(qn("w:t")))


def main() -> None:
    before_media = media_hashes(DOCX)
    doc = Document(DOCX)
    applied: dict[str, int] = {value: 0 for value in TARGETS.values()}

    for paragraph in doc.paragraphs:
        if paragraph.text.strip() == "References":
            break
        changed = True
        while changed:
            changed = False
            runs = list(paragraph._p.findall(qn("w:r")))
            significant = [
                run for run in runs if visible_text(run) != ""
            ]
            for position, run in enumerate(significant):
                first = superscript_number(run)
                if first is None:
                    continue
                for target, label in TARGETS.items():
                    length = len(target)
                    candidate = significant[position : position + length]
                    numbers = tuple(
                        superscript_number(candidate_run)
                        for candidate_run in candidate
                    )
                    if numbers != target:
                        continue
                    first_text = run.find(qn("w:t"))
                    first_text.text = label
                    for extra_run in candidate[1:]:
                        paragraph._p.remove(extra_run)
                    applied[label] += 1
                    changed = True
                    break
                if changed:
                    break

    if any(count != 1 for count in applied.values()):
        raise RuntimeError(f"Unexpected replacement counts: {applied}")
    doc.save(DOCX)
    after_media = media_hashes(DOCX)
    if before_media != after_media:
        raise RuntimeError("Embedded media changed during citation-range repair")
    audit = {
        "replacements": applied,
        "embedded_media_unchanged": True,
        "docx_sha256": hashlib.sha256(DOCX.read_bytes()).hexdigest(),
    }
    OUT.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
