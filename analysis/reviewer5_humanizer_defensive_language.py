"""Reduce defensive phrasing in the final manuscript without changing evidence."""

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
TEMP = DOCX.with_suffix(".reviewer5.tmp.docx")
LOG = ROOT / "analysis" / "reviewer5_defensive_language_log.json"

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
        p[11],
        " This approach therefore tests exposure definition rather than treatment efficacy.",
        "",
        "Introduction, final sentence",
    )
    replace_once(
        p[34],
        "Braden Activity was a weak covariate and was never treated as an exposure.",
        "Braden Activity was included only as a baseline covariate.",
        "Methods, covariates",
    )
    replace_once(
        p[35],
        "We quantified residual confounding by unmeasured baseline function with a continuous-outcome bias-factor contour. We did not use a risk-ratio E-value.",
        "Because the primary outcome was continuous, residual confounding by unmeasured baseline function was assessed with a bias-factor contour.",
        "Methods, residual confounding",
    )
    replace_once(
        p[57],
        "The estimate does not represent typical rehabilitation practice. The contrast therefore quantifies policy dependence rather than treatment efficacy.",
        "The contrast reflects documentation-policy dependence in the record-complete design.",
        "Discussion, principal findings",
    )
    replace_once(
        p[60],
        "We did not model staffing, costs, adverse events, or distributional consequences.",
        "Staffing, costs, adverse events, and distributional consequences were outside the current analysis.",
        "Discussion, implementation scope",
    )
    replace_once(
        p[60],
        "The strict estimate is therefore a demanding methodological benchmark, not an immediately implementable service specification.",
        "The strict estimate describes a demanding documentation contrast with limited effective support.",
        "Discussion, strict-estimate interpretation",
    )
    replace_once(
        p[67],
        "The data do not support a general 13-day rehabilitation benefit or a delivered-care effect.",
        "",
        "Conclusions, repeated disclaimer",
    )
    replace_once(
        p[67],
        "These findings support measurement-focused trials rather than broad claims about rehabilitation efficacy.",
        "These findings identify documentation measurement and strategy intensity as targets for future trials.",
        "Conclusions, final sentence",
    )
    replace_once(
        p[118],
        "These comparators should not be interpreted as causal negative-control outcomes.",
        "These variables are care-documentation diagnostics, not validated negative-control outcomes.",
        "Figure 6 interpretation",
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
        raise RuntimeError("Embedded media changed during defensive-language revision")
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
    print(f"Recorded {len(changes)} defensive-language revisions in {LOG}")


if __name__ == "__main__":
    main()
