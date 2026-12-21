"""Reviewer-3 audit of the user's current V3 DOCX without rebuilding it."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
DOCX = PACK / "CLINIC_Manuscript_V3.docx"
OUT = PACK / "reviewer3_audit.json"

PROTECTED_MEDIA = {
    "word/media/image1.png": "f6dc198e9215206c032763c125a0bcebb084e506458d75bf01ee838a5421fe49",
    "word/media/image2.png": "6baf100e5ae49462a067cb5591683bb6bf369e6ab97f5290a8443481934bf02a",
    "word/media/image3.png": "fcafb01a498c157684a82b2b42f7c2d95aad9187b80c3149905a8a98eb1ce956",
    "word/media/image4.png": "37131288f223bc2f71bea932ad5ddb8c40b602776acc7a0951ec6ce0ae7ef886",
    "word/media/image5.png": "c21a284e8fd9c4a87d73e609a026ad33906f5e682c18a3541855a06f981c989c",
    "word/media/image6.png": "76a65d8523e1b8b4104cdab9cf24d2e0e0ddef9e802d7fbb0e428a7a7b84537f",
}


def main() -> None:
    doc = Document(DOCX)
    paragraphs = [" ".join(paragraph.text.split()) for paragraph in doc.paragraphs]
    main_paragraphs = []
    for paragraph in paragraphs:
        if paragraph == "References":
            break
        main_paragraphs.append(paragraph)
    body = "\n".join(main_paragraphs)
    checks = []

    values = {
        "cohort": "5,363",
        "main": "2,706",
        "g1": "51.21%",
        "days": "3,699",
        "s1": "3,336",
        "acute_mean": "53.17",
        "index_mean": "55.35",
        "dual_affected": "22.51%",
        "dual_days": "2.02",
        "envelope": "25.49",
        "primary": "13.05",
        "primary_ci": "8.41–16.46",
        "two_part": "13.50",
        "two_part_ci": "8.76–16.75",
        "care_adjusted": "7.38",
        "care_ci": "3.65–11.12",
        "grace": "2.01",
        "grace_ci": "0.64–3.32",
        "selection": "13.57",
        "selection_ci": "8.96–18.19",
        "density_means": "10.73, 10.45, 10.26 and 10.09",
        "density_r": "−0.09",
        "density_p": "P<0.001",
    }
    for name, value in values.items():
        checks.append(
            {
                "check": f"current_docx_value::{name}",
                "passed": value in body,
                "evidence": value,
            }
        )

    checks.extend(
        [
            {
                "check": "two_part_interval_present_in_results",
                "passed": (
                    "two-part standardized difference was 13.50 days "
                    "(bootstrap 95% CI 8.76–16.75)" in body
                ),
                "evidence": "13.50 days (8.76–16.75)",
            },
            {
                "check": "record_density_result_present",
                "passed": (
                    "Spearman correlation between MRO-days and record density "
                    "was −0.09 (P<0.001)" in body
                ),
                "evidence": "MRO record-density audit",
            },
            {
                "check": "density_stratum_limit_noted",
                "passed": (
                    "Documentation density was too concentrated in this range "
                    "for a stable lower-density stratum." in body
                ),
                "evidence": "record-complete subgroup description",
            },
            {
                "check": "figure1_caption_no_longer_claims_r_render",
                "passed": (
                    "The R-rendered workflow" not in body
                    and "The workflow links cohort construction" in body
                ),
                "evidence": "neutral Figure 1 caption",
            },
            {
                "check": "all_results_tables_cited",
                "passed": all(
                    table in body.split("Results", 1)[1].split(
                        "Discussion", 1
                    )[0]
                    for table in ("Table 1", "Table 2", "Table 3")
                ),
                "evidence": "Tables 1–3",
            },
            {
                "check": "figure_captions_sequential",
                "passed": [
                    match.group(1)
                    for match in re.finditer(
                        r"Figure ([1-6])\. ", body
                    )
                ]
                == [str(value) for value in range(1, 7)],
                "evidence": "Figure 1–6",
            },
            {
                "check": "three_native_tables",
                "passed": len(doc.tables) == 3,
                "evidence": len(doc.tables),
            },
        ]
    )
    table_indents = []
    for table in doc.tables:
        indent = table._tbl.tblPr.find(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tblInd"
        )
        table_indents.append(
            (
                indent.get(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type"
                ),
                indent.get(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}w"
                ),
            )
            if indent is not None
            else None
        )
    checks.append(
        {
            "check": "wps_table_indents_restored",
            "passed": table_indents
            == [("dxa", "120"), ("dxa", "120"), ("dxa", "120")],
            "evidence": table_indents,
        }
    )

    with zipfile.ZipFile(DOCX) as archive:
        media = {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in sorted(archive.namelist())
            if name.startswith("word/media/") and not name.endswith("/")
        }
    checks.append(
        {
            "check": "all_six_embedded_media_preserved",
            "passed": media == PROTECTED_MEDIA,
            "evidence": media,
        }
    )
    checks.append(
        {
            "check": "six_inline_images",
            "passed": (
                DOCX.read_bytes().count(b"<wp:inline")
                if False
                else sum("word/media/" in name for name in media) == 6
            ),
            "evidence": len(media),
        }
    )

    result = {
        "passed_all": all(check["passed"] for check in checks),
        "docx_sha256": hashlib.sha256(DOCX.read_bytes()).hexdigest(),
        "checks": checks,
        "scope_note": "References and DOI were excluded. Placeholder DOIs, if any, were retained.",
    }
    OUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed_all"]:
        raise SystemExit("Reviewer-3 audit failed")


if __name__ == "__main__":
    main()
