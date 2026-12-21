"""Deterministic audit of the CLINIC-rule V2 manuscript package."""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else ROOT / "manuscript" / "CLINIC_V2"
)
VERSION = PACK.name.split("_")[-1].upper()
MD = PACK / f"CLINIC_Manuscript_{VERSION}.md"
DOCX = PACK / f"CLINIC_Manuscript_{VERSION}.docx"
OUT = PACK / f"clinic_{VERSION.lower()}_audit.json"
EXPECTED_FIGURES = 6 if VERSION == "V3" else 5


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    body, reference_text = text.split("## References", 1)
    abstract = body.split("## Abstract", 1)[1].split("**Keywords:**", 1)[0]
    abstract_words = len(re.findall(r"\b[\w’'-]+\b", abstract))
    citations = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", body):
        citations.extend(int(value) for value in group.split(","))
    prose = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(
            ("#", "|", "!", "**Table", "**Figure", "Note:", "**Keywords")
        ):
            continue
        prose.append(stripped)
    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+", " ".join(prose)
        )
        if sentence.strip()
    ]
    long_sentences = [
        sentence
        for sentence in sentences
        if len(re.findall(r"\b[\w’'-]+\b", sentence)) > 30
    ]
    discussion = body.split("## Discussion", 1)[1].split(
        "## Conclusions", 1
    )[0]
    discussion_refs = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", discussion):
        discussion_refs.extend(int(value) for value in group.split(","))
    with (PACK / "references_verified_pubmed.csv").open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        references = list(csv.DictReader(handle))
    doc = Document(DOCX)
    section = doc.sections[0]
    with zipfile.ZipFile(DOCX) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
        media = [
            name for name in archive.namelist() if name.startswith("word/media/")
        ]
    checks = {
        "abstract_le_250_words": {
            "passed": abstract_words <= 250,
            "evidence": abstract_words,
        },
        "keywords_at_most_five": {
            "passed": len(
                body.split("**Keywords:**", 1)[1]
                .split("\n", 1)[0]
                .strip()
                .split(";")
            )
            <= 5,
            "evidence": body.split("**Keywords:**", 1)[1]
            .split("\n", 1)[0]
            .strip()
            .split(";"),
        },
        "sentences_le_30_words": {
            "passed": len(long_sentences) == 0,
            "evidence": {
                "total": len(sentences),
                "over_30": len(long_sentences),
            },
        },
        "all_45_references_cited": {
            "passed": set(citations) == set(range(1, 46)),
            "evidence": {
                "unique": len(set(citations)),
                "missing": sorted(set(range(1, 46)) - set(citations)),
            },
        },
        "discussion_at_least_15_references": {
            "passed": len(set(discussion_refs)) >= 15,
            "evidence": len(set(discussion_refs)),
        },
        "reference_count_40_to_50": {
            "passed": 40 <= len(references) <= 50,
            "evidence": len(references),
        },
        "word_page_letter_1in_margins": {
            "passed": all(
                [
                    round(section.page_width.inches, 2) == 8.5,
                    round(section.page_height.inches, 2) == 11.0,
                    round(section.top_margin.inches, 2) == 1.0,
                    round(section.bottom_margin.inches, 2) == 1.0,
                    round(section.left_margin.inches, 2) == 1.0,
                    round(section.right_margin.inches, 2) == 1.0,
                ]
            ),
            "evidence": {
                "page": [
                    section.page_width.inches,
                    section.page_height.inches,
                ],
                "margin": section.top_margin.inches,
            },
        },
        "body_times_new_roman_12_1p5": {
            "passed": all(
                [
                    doc.styles["Normal"].font.name == "Times New Roman",
                    doc.styles["Normal"].font.size.pt == 12,
                    abs(
                        doc.styles["Normal"].paragraph_format.line_spacing
                        - 1.5
                    )
                    < 0.01,
                ]
            ),
            "evidence": {
                "font": doc.styles["Normal"].font.name,
                "size": doc.styles["Normal"].font.size.pt,
                "line_spacing": (
                    doc.styles["Normal"].paragraph_format.line_spacing
                ),
            },
        },
        "no_header_or_footer_text": {
            "passed": all(
                [
                    not section.header.paragraphs[0].text.strip(),
                    not section.footer.paragraphs[0].text.strip(),
                ]
            ),
            "evidence": {
                "header": section.header.paragraphs[0].text,
                "footer": section.footer.paragraphs[0].text,
            },
        },
        "three_native_tables": {
            "passed": len(doc.tables) == 3,
            "evidence": len(doc.tables),
        },
        "expected_inline_figures": {
            "passed": len(media) == EXPECTED_FIGURES,
            "evidence": len(media),
        },
        "45_reference_bookmarks": {
            "passed": len(re.findall(r"w:bookmarkStart", xml)) == 45,
            "evidence": len(re.findall(r"w:bookmarkStart", xml)),
        },
        "internal_citation_hyperlinks_present": {
            "passed": len(re.findall(r'w:anchor="ref\d+"', xml)) >= 45,
            "evidence": len(re.findall(r'w:anchor="ref\d+"', xml)),
        },
        "supplement_has_four_tables": {
            "passed": len(
                Document(
                    PACK
                    / f"CLINIC_Supplementary_Materials_{VERSION}.docx"
                ).tables
            )
            == 4,
            "evidence": len(
                Document(
                    PACK
                    / f"CLINIC_Supplementary_Materials_{VERSION}.docx"
                ).tables
            ),
        },
        "drawio_sources_exist": {
            "passed": all(
                (PACK / "figures" / name).exists()
                for name in (
                    "figure1_technical_roadmap.drawio",
                    "graphical_abstract.drawio",
                )
            ),
            "evidence": "technical roadmap and graphical abstract",
        },
    }
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "passed_all": all(check["passed"] for check in checks.values()),
        "checks": checks,
        "external_items_not_inferred": [
            "author names and affiliations",
            "author-approved CRediT statement",
            "funding",
            "competing-interest disclosures",
            "repository URL after public GitHub deposition",
        ],
    }
    with OUT.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed_all"]:
        raise SystemExit("CLINIC V2 audit failed")


if __name__ == "__main__":
    main()
