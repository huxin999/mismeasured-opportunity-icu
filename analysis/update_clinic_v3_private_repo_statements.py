"""Align the final generic manuscript with the repository's private status."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
LOG = ROOT / "analysis" / "private_repository_statement_update_log.json"


def update_paragraph_runs(paragraph, changes: dict[int, tuple[str, str]]) -> None:
    for index, (old, new) in changes.items():
        run = paragraph.runs[index]
        if run.text != old:
            raise RuntimeError(
                f"Paragraph {paragraph.text!r}, run {index}: "
                f"expected {old!r}, found {run.text!r}"
            )
        run.text = new


def main() -> None:
    document = Document(DOCX)
    data_paragraph = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.startswith(
            "Non-sensitive aggregate results, figure source data"
        )
    )
    code_paragraph = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.startswith(
            "The analysis code, R figure-generation scripts"
        )
    )

    update_paragraph_runs(
        data_paragraph,
        {
            0: (
                "Non-sensitive aggregate results, figure source data, and a "
                "reproduction guide are publicly available at ",
                "Non-sensitive aggregate results, figure source data, and a "
                "reproduction guide are available from the corresponding "
                "author upon reasonable request and will be deposited publicly at ",
            ),
            5: (
                ". Credentialed patient-level MIMIC-IV records are not redistributed.",
                " following institutional approval and acceptance. Credentialed "
                "patient-level MIMIC-IV records are not redistributed.",
            ),
        },
    )
    update_paragraph_runs(
        code_paragraph,
        {
            0: (
                "The analysis code, R figure-generation scripts, tests, "
                "configuration, audit scripts, and aggregate results are "
                "publicly available at ",
                "The analysis code, R figure-generation scripts, tests, "
                "configuration, audit scripts, and aggregate results are "
                "available from the corresponding author upon reasonable request "
                "and will be deposited publicly at ",
            ),
            5: (
                ".",
                " following institutional approval and acceptance.",
            ),
        },
    )

    if "publicly available at" in data_paragraph.text.lower():
        raise RuntimeError("Data statement still claims current public availability.")
    if "publicly available at" in code_paragraph.text.lower():
        raise RuntimeError("Code statement still claims current public availability.")

    document.save(DOCX)
    LOG.write_text(
        json.dumps(
            {
                "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                "document": str(DOCX),
                "repository_status": "private",
                "data_statement": data_paragraph.text,
                "code_statement": code_paragraph.text,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(DOCX)
    print(LOG)


if __name__ == "__main__":
    main()
