"""Apply Reviewer-2 logic and consistency corrections to Humanized V3."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer1_Revised.docx"
OUTPUT = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer2_Revised.docx"
LOG = ROOT / "analysis" / "reviewer2_revision_log.json"

changes: list[dict[str, object]] = []


def replace_once_in_paragraph(paragraph, old: str, new: str, location: str) -> None:
    matches = [run for run in paragraph.runs if old in run.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"{location}: expected one run containing the target; found {len(matches)}"
        )
    run = matches[0]
    run.text = run.text.replace(old, new, 1)
    changes.append(
        {
            "location": location,
            "old": old,
            "new": new,
            "category": "logic-consistency",
        }
    )


def replace_table_cell(table, row: int, col: int, old: str, new: str, location: str) -> None:
    cell = table.cell(row, col)
    if cell.text != old:
        raise RuntimeError(f"{location}: unexpected cell text {cell.text!r}")
    replace_once_in_paragraph(cell.paragraphs[0], old, new, location)


def main() -> None:
    shutil.copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)
    p = document.paragraphs

    # S2 no-record days were not discarded; they were retained as a separate
    # state. This correction preserves the abstract word count.
    replace_once_in_paragraph(
        p[3],
        "unrecorded days were excluded.",
        "No-record days remained separate.",
        "Abstract, Methods",
    )

    # The national cohort supported DAOH90 relative to DAOH30; it did not show
    # that most ICU studies use DAOH90.
    replace_once_in_paragraph(
        p[9],
        "A national cohort supported DAOH90 for most ICU studies ",
        "A national ICU cohort supported DAOH90 over DAOH30 for outcome assessment ",
        "Introduction, outcome rationale",
    )

    # Define the numerator and denominator of G1 at the prespecified gate.
    replace_once_in_paragraph(
        p[28],
        "Final full-cohort G1 was 3,696/7,217 (51.21%), within the prespecified 40%–60% band.",
        "Final full-cohort G1, the proportion of candidate days with a recorded JH-HLM, was 3,696/7,217 (51.21%), within the prespecified 40%–60% band.",
        "Methods, G1 gate",
    )

    # Use an outcome label that states the actual index-hospital restriction.
    replace_once_in_paragraph(
        p[48],
        "55.35 days for the index-only outcome.",
        "55.35 days for the index-discharge-only outcome.",
        "Results, outcome descriptions",
    )
    replace_once_in_paragraph(
        p[59],
        "Both observed and index-only outcomes met the dual-reporting threshold and are reported together.",
        "Both observed and index-discharge-only outcomes met the dual-reporting threshold and are reported together.",
        "Discussion, outcome interpretation",
    )

    # Separate baseline-covariate balance from origin timing balance. Without
    # this distinction, an SMD of 0.13 appears to contradict a stated maximum
    # absolute imbalance of 0.12.
    replace_once_in_paragraph(
        p[50],
        "Maximum absolute weighted covariate imbalance was standardized mean difference (SMD) 0.12.",
        "Maximum absolute weighted baseline-covariate imbalance was standardized mean difference (SMD) 0.12.",
        "Results, balance diagnostics",
    )

    replace_once_in_paragraph(
        p[90],
        "Maximum absolute standardized mean difference after weighting was 0.12.",
        "Maximum absolute weighted baseline-covariate standardized mean difference was 0.12.",
        "Table 1 note",
    )

    table2 = document.tables[1]
    replace_table_cell(
        table2,
        2,
        0,
        "Index-admission-only DAOOH90",
        "Index-discharge-only DAOOH90",
        "Table 2, row 3",
    )

    document.save(OUTPUT)

    import zipfile

    def media_hashes(path: Path) -> dict[str, str]:
        with zipfile.ZipFile(path) as archive:
            return {
                name: hashlib.sha256(archive.read(name)).hexdigest()
                for name in archive.namelist()
                if name.startswith("word/media/") and not name.endswith("/")
            }

    source_media = media_hashes(SOURCE)
    output_media = media_hashes(OUTPUT)
    if source_media != output_media:
        raise RuntimeError("Embedded media changed during Reviewer-2 revision")

    LOG.write_text(
        json.dumps(
            {
                "source": str(SOURCE),
                "output": str(OUTPUT),
                "changes": changes,
                "media_sha256_preserved": output_media,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved {OUTPUT}")
    print(f"Recorded {len(changes)} Reviewer-2 corrections in {LOG}")


if __name__ == "__main__":
    main()
