"""Apply Reviewer-3 framing and interpretation corrections to Humanized V3."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer2_Revised.docx"
OUTPUT = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer3_Revised.docx"
LOG = ROOT / "analysis" / "reviewer3_revision_log.json"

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
            "category": "interpretation-and-framing",
        }
    )


def main() -> None:
    shutil.copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)
    p = document.paragraphs

    # The outcome covers acute care observable within the linked in-system
    # records. The title should not imply complete ascertainment of all
    # out-of-system acute care.
    new_title = (
        "Mismeasured Opportunity: How Exposure Definition Shapes Estimates of "
        "Documented ICU Rehabilitation and Days Outside Observed Acute Care"
    )
    replace_once_in_paragraph(
        p[0],
        p[0].text,
        new_title,
        "Title",
    )
    document.core_properties.title = new_title

    # Resolve the apparent tension between common bed-level documentation and a
    # large gap by naming the activity that was infrequently documented.
    replace_once_in_paragraph(
        p[5],
        "Bed-level documentation was common within algorithm-defined candidate windows.",
        "Bed-level documentation predominated; documented out-of-bed activity was uncommon.",
        "Abstract, Conclusions",
    )

    replace_once_in_paragraph(
        p[11],
        "We hypothesized a measurable documentation gap.",
        "We hypothesized a measurable gap in documented out-of-bed activity.",
        "Introduction, hypotheses",
    )

    # The policy-definition contrasts were generally positive, but the
    # descriptive categorical MRO support analysis was not monotonic. Avoid an
    # unqualified statement that all directions were consistent.
    replace_once_in_paragraph(
        p[57],
        "Direction was generally consistent across definitions.",
        "Policy-definition contrasts generally remained positive.",
        "Discussion, principal findings",
    )

    replace_once_in_paragraph(
        p[58],
        "The exposure combined documentation and care processes.",
        "The measured exposure combined activity documentation with care processes.",
        "Discussion, exposure interpretation",
    )

    replace_once_in_paragraph(
        p[60],
        "The consistent finding was a large documented opportunity gap.",
        "The consistent finding was a large gap in documented out-of-bed activity.",
        "Discussion, calibrated interpretation",
    )

    replace_once_in_paragraph(
        p[67],
        "Most documented algorithm-defined candidate days had bed-level records. The stable finding was a large documentation gap.",
        "Most documented algorithm-defined candidate days had bed-level records, leaving a large gap in documented out-of-bed activity.",
        "Conclusions",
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
        raise RuntimeError("Embedded media changed during Reviewer-3 revision")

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
    print(f"Recorded {len(changes)} Reviewer-3 corrections in {LOG}")


if __name__ == "__main__":
    main()
