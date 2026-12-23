"""Demote the strict 13.05-day estimate from a headline to a policy-range result."""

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
TEMP = DOCX.with_suffix(".reviewer6.tmp.docx")
MEDIA_TEMP = DOCX.with_suffix(".reviewer6.media.tmp.docx")
LOG = ROOT / "analysis" / "reviewer6_demote_13day_log.json"


def replace_once(paragraph, old: str, new: str, location: str) -> None:
    matches = [run for run in paragraph.runs if old in run.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"{location}: expected one matching run, found {len(matches)}"
        )
    matches[0].text = matches[0].text.replace(old, new, 1)


def main() -> None:
    document = Document(DOCX)
    changes = []

    abstract_results = document.paragraphs[4]
    replace_once(
        abstract_results,
        "Documentation-policy estimates ranged from 2.01 to 13.05 days. "
        "The strict estimate was 13.05 days (95% CI 8.25–16.50; effective n=157.8).",
        "Documentation-policy estimates ranged from 2.01 to 13.05 days "
        "(the strict estimate had 95% CI 8.25–16.50; effective n=157.8 and limited support).",
        "Abstract, Results",
    )
    abstract_conclusion = document.paragraphs[5]
    replace_once(
        abstract_conclusion,
        "The data do not support a general 13-day rehabilitation benefit.",
        "The data do not support a 13-day rehabilitation benefit.",
        "Abstract, Conclusions",
    )
    changes.extend(
        [
            "Abstract: 13.05 now appears once within the policy-estimate range.",
            "Abstract remains 250 words and retains strict CI and effective support.",
        ]
    )

    discussion = next(
        p for p in document.paragraphs if p.text.startswith("Among documented patients")
    )
    old_discussion = discussion.text
    new_discussion = (
        "Among documented patients, 3,336/3,699 candidate days (90.2%) had "
        "bed-level records, leaving a large gap in documented out-of-bed "
        "activity. The main analysis selected stays with high documentation "
        "density. Documentation-policy estimates ranged from 2.01 to 13.05 "
        "days and had different effective support. The strict estimate had "
        "limited support, while a one-day grace strategy increased support more "
        "than sixfold. Policy-definition contrasts generally remained positive. "
        "Magnitude depended on policy and documentation. The contrast reflects "
        "documentation-policy dependence in the record-complete design."
    )
    discussion.text = new_discussion
    changes.append("Discussion: stable documentation gap precedes policy-estimate range.")

    conclusion = next(
        p for p in document.paragraphs
        if p.text.startswith("Most documented algorithm-defined")
    )
    replace_once(
        conclusion,
        "The every-candidate-day strategy differed by 13.05 days with limited "
        "effective support. A one-day grace strategy differed by 2.01 days. "
        "Broader care-documentation adjustment yielded 7.38 days.",
        "Documentation-policy estimates ranged from 2.01 to 13.05 days, with "
        "limited support for the strict estimate. Broader care-documentation "
        "adjustment yielded 7.38 days.",
        "Conclusions",
    )
    changes.append("Conclusions: statement changed to policy-estimate range.")

    fig5_caption = next(p for p in document.paragraphs if p.text.startswith("Figure 5."))
    replace_once(
        fig5_caption,
        "The dashed line marks the primary estimate.",
        "The dashed line marks the strict-policy reference estimate.",
        "Figure 5 caption",
    )
    changes.append("Figure 5 caption renamed primary estimate to strict-policy reference.")

    # Preserve author/font formatting for the rewritten Discussion.
    for run in discussion.runs:
        run.font.name = "Times New Roman"
        run.font.size = docx.shared.Pt(12)

    document.save(TEMP)

    # Replace Figure 1 and Figure 5 only.
    replacements = {
        "word/media/image3.png": PACK / "figures" / "figure1_technical_roadmap.png",
        "word/media/image7.png": PACK / "figures" / "figure5_robustness_dumbbell.png",
    }
    replacement_bytes = {k: v.read_bytes() for k, v in replacements.items()}
    with zipfile.ZipFile(TEMP, "r") as source:
        original_parts = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.is_dir()
        }
    final_parts = dict(original_parts)
    final_parts.update(replacement_bytes)
    with zipfile.ZipFile(MEDIA_TEMP, "w", compression=zipfile.ZIP_DEFLATED) as target:
        with zipfile.ZipFile(TEMP, "r") as source:
            for info in source.infolist():
                data = b"" if info.is_dir() else final_parts[info.filename]
                target.writestr(info, data)

    with zipfile.ZipFile(MEDIA_TEMP) as archive:
        for name, replacement in replacement_bytes.items():
            if archive.read(name) != replacement:
                raise RuntimeError(f"Replacement failed: {name}")
        rels = archive.read("word/_rels/document.xml.rels").decode("utf-8")
        if rels.count("https://github.com/huxin999/mismeasured-opportunity-icu") != 1:
            raise RuntimeError("GitHub relationship was lost")
        xml = archive.read("word/document.xml").decode("utf-8")
        if xml.count("<w:hyperlink") != 2:
            raise RuntimeError("GitHub hyperlinks were lost")

    os.replace(MEDIA_TEMP, DOCX)
    TEMP.unlink(missing_ok=True)
    LOG.write_text(
        json.dumps({"output": str(DOCX), "changes": changes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(DOCX)


if __name__ == "__main__":
    import docx.shared

    main()
