"""Apply the independent-review revisions to the final submission manuscript."""

from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
DOCX = PACK / "CLINIC_Manuscript_V3_Humanized_Final_GitHub_Synced.docx"
TEMP = DOCX.with_suffix(".reviewer4.tmp.docx")
LOG = ROOT / "analysis" / "reviewer4_final_revision_log.json"

changes: list[dict[str, str]] = []


def replace_once(paragraph, old: str, new: str, location: str) -> None:
    matches = [run for run in paragraph.runs if old in run.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"{location}: expected one matching run, found {len(matches)}"
        )
    run = matches[0]
    run.text = run.text.replace(old, new, 1)
    changes.append({"location": location, "old": old, "new": new})


def main() -> None:
    document = Document(DOCX)
    p = document.paragraphs

    replace_once(
        p[4],
        "Mean 90-day acute-system-free days were 53.17. The strict strategy differed by 13.05 days (95% CI 8.25–16.50; effective n=157.8).",
        "Mean 90-day acute-system-free days were 53.17. This outcome covered days outside the observed acute system, not days at home. The strict documentation-policy estimate differed by 13.05 days (95% CI 8.25–16.50), with limited effective support (n=157.8).",
        "Abstract, Results",
    )
    replace_once(
        p[5],
        "The data do not support a general 13-day rehabilitation benefit.",
        "Findings may not generalize beyond the record-complete subgroup or to low-documentation settings. The data do not support a general 13-day rehabilitation benefit.",
        "Abstract, Conclusions",
    )
    replace_once(
        p[43],
        "These checks describe temporal consistency within the database rather than external transportability.",
        "Post hoc analyses were not adjusted for multiplicity and were interpreted as sensitivity and diagnostic analyses. These checks describe temporal consistency within the database rather than external transportability.",
        "Methods, post hoc analyses",
    )
    replace_once(
        p[60],
        "The 7.38-day estimate is the more conservative care-intensity-adjusted sensitivity.",
        "The primary estimate should therefore be interpreted as a composite documentation-and-care-intensity association. The 7.38-day estimate is the more conservative care-intensity-adjusted sensitivity.",
        "Discussion, exposure interpretation",
    )
    replace_once(
        p[111],
        "Panel A shows primary and policy-sensitivity estimates with 95% intervals;",
        "Panel A shows primary, model-verification, and sensitivity estimates with 95% intervals;",
        "Figure 4 caption",
    )

    document.save(TEMP)

    def media_hashes(path: Path) -> dict[str, str]:
        with zipfile.ZipFile(path) as archive:
            return {
                name: hashlib.sha256(archive.read(name)).hexdigest()
                for name in archive.namelist()
                if name.startswith("word/media/") and not name.endswith("/")
            }

    if media_hashes(DOCX) != media_hashes(TEMP):
        raise RuntimeError("Embedded media changed during final review revision")
    with zipfile.ZipFile(TEMP) as archive:
        rels = archive.read("word/_rels/document.xml.rels").decode("utf-8")
        xml = archive.read("word/document.xml").decode("utf-8")
        if rels.count("https://github.com/huxin999/mismeasured-opportunity-icu") != 1:
            raise RuntimeError("GitHub external relationship was lost")
        if xml.count("<w:hyperlink") != 2:
            raise RuntimeError("GitHub hyperlinks were lost")

    os.replace(TEMP, DOCX)
    LOG.write_text(
        json.dumps({"output": str(DOCX), "changes": changes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved {DOCX}")
    print(f"Recorded {len(changes)} final-review revisions in {LOG}")


if __name__ == "__main__":
    main()
