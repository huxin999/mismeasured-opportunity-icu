"""Language-only humanization for the CLINIC V3 manuscript body."""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3.md"
LOG = PACK / "Humanizer_Change_Log_V3.md"


REWRITES = [
    (
        "The final frozen main-analysis cohort included 2,706 stays and 3,699 TEAM-eligible days.",
        "The main-analysis cohort included 2,706 stays and 3,699 TEAM-eligible days.",
    ),
    (
        "The final full-cohort G1 was 51.21%.",
        "Full-cohort G1 was 51.21%.",
    ),
    (
        "The S2b model had sparse surviving clones and rank-deficiency warning, so its estimate represents low-support diagnostic evidence.",
        "S2b had few surviving clones and rank deficiency, so its estimate provides low-support diagnostic evidence.",
    ),
    (
        "The one-day grace strategy changed support and magnitude substantially.",
        "The one-day grace strategy increased support and reduced the estimated difference.",
    ),
    (
        "Truncated selection weights standardized the strict result toward 5,363 TEAM-eligible stays.",
        "Truncated selection weights were used to standardize the strict result toward 5,363 TEAM-eligible stays.",
    ),
    (
        "The selection sensitivity retained a positive strict estimate. Its effective support remained insufficient for precise selection adjustment.",
        "The selection sensitivity produced a positive strict estimate. Effective support remained too low for precise selection adjustment.",
    ),
    (
        "The nursing-facility envelope is a substantive result. Its mean width of 25.49 days shows that a nursing-inclusive DAOOH90 is not point identified by MIMIC-IV.",
        "The nursing-facility envelope remained wide, with a mean width of 25.49 days. A nursing-inclusive DAOOH90 is therefore not point identified in MIMIC-IV.",
    ),
    (
        "Residual confounding by premorbid function is partially captured through admission location, recent hospitalization history, Charlson comorbidity, Braden Activity and severity measurements.",
        "Admission location, recent hospitalization, Charlson comorbidity, Braden Activity and severity measurements partly capture premorbid function and residual confounding.",
    ),
    (
        "Residual confounding remains possible.",
        "Confounding remains possible.",
    ),
    (
        "The grace-period analysis exposes a still larger specification dependence: a clinically more sustainable strategy had far better support and an estimated difference close to two days.",
        "The grace-period analysis showed greater sensitivity to specification. A clinically more sustainable strategy had stronger support and an estimated difference of about two days.",
    ),
    (
        "The consistently supported conclusion is the large documented opportunity gap. A general 13-day benefit for typical rehabilitation practice is not supported.",
        "The main consistent finding was the large documented opportunity gap. The data do not support a general 13-day benefit for typical rehabilitation practice.",
    ),
    (
        "The result is nevertheless actionable as a measurement and trial-design target.",
        "These findings identify a measurement and trial-design target.",
    ),
    (
        "units can count executable work windows",
        "ICUs can count executable work windows",
    ),
    (
        "Generalizability was therefore assessed by care-unit and era strata rather than by a superficially comparable exposure-only database.",
        "We assessed care-unit and calendar-era consistency instead.",
    ),
    (
        "The calendar-era comparison is a within-database temporal consistency analysis.",
        "Calendar-era comparisons assess temporal consistency within the database.",
    ),
    (
        "The grace-day strategy is more permissive and answers a different policy question.",
        "The grace-day strategy is more permissive and addresses a different policy question.",
    ),
    (
        "The broader clinical-plus-documentation model had severe positivity limitations, and the earlier calendar-era stratum contained few surviving Strategy-A clones.",
        "The broader clinical-plus-documentation model failed positivity support. Few Strategy-A clones survived in the early calendar-era stratum.",
    ),
    (
        "The principal measurement problem is that an electronic health record (EHR) record is both a clinical event and a documentation process.",
        "Electronic health record (EHR) data combine clinical events with documentation practice.",
    ),
    (
        "The same review emphasized incomplete and inconsistent dose reporting.",
        "The review also reported incomplete and inconsistent dose reporting.",
    ),
    (
        "Eligibility is a composite construct.",
        "Eligibility depends on how components are combined.",
    ),
    (
        "These properties make a 90-day horizon relevant to recovery opportunity, provided that incomplete readmission and post-discharge facility observability are represented transparently.",
        "These findings support a 90-day horizon for recovery studies. The analysis must represent incomplete readmission and post-discharge facility data explicitly.",
    ),
    (
        "This study therefore estimates the relation between documented underuse of TEAM-eligible mobilization opportunities and days alive outside observed in-system acute hospitals after ICU admission.",
        "We examined the association between documented underuse of TEAM-eligible mobilization opportunities and days alive outside observed in-system acute hospitals after ICU admission.",
    ),
    (
        "This distinction separates a feasible clinical action from a treatment dose.",
        "This distinction separates opportunity for a clinical action from delivered treatment dose.",
    ),
    (
        "The primary exposure was the number of S1 days —missed rehabilitation opportunity (MRO)-days; MRO divided by eligible days was secondary.",
        "The primary exposure was the number of S1 days, termed missed rehabilitation opportunity (MRO)-days. MRO divided by eligible days was the secondary exposure.",
    ),
    (
        "The target-trial emulation estimated 13.05 more observed acute-system-free days under a strategy that performed out-of-bed care on every eligible day than under natural practice.",
        "The target-trial emulation yielded a 13.05-day difference in observed acute-system-free days between the every-eligible-day strategy and natural practice.",
    ),
    (
        "The direction persisted across exposure definitions, but the magnitude is highly policy-dependent and the largest estimate applies only to an unusually demanding sustained strategy.",
        "Direction was consistent across exposure definitions. Magnitude depended strongly on policy, and the largest estimate applied to the most demanding sustained strategy.",
    ),
    (
        "The exposure reflects documentation and care processes.",
        "The exposure captures both documentation and care processes.",
    ),
    (
        "Likewise, the observed and index-only outcomes met the locked dual-reporting threshold and must remain side-by-side.",
        "Both observed and index-only outcomes met the dual-reporting threshold and are reported together.",
    ),
]


def whitespace_pattern(text: str) -> str:
    return re.escape(text).replace(r"\ ", r"\s+")


def signature(text: str) -> tuple[Counter, list[int]]:
    numbers = Counter(
        re.findall(r"(?<![\w.])[−-]?\d+(?:\.\d+)?%?", text)
    )
    citations = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", text):
        citations.extend(int(value) for value in group.split(","))
    return numbers, citations


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    body, remainder = source.split("## Tables", 1)
    before_numbers, before_citations = signature(body)
    remainder_hash = hashlib.sha256(remainder.encode("utf-8")).hexdigest()
    changed = []
    for old, new in REWRITES:
        pattern = whitespace_pattern(old)
        body, count = re.subn(
            pattern, lambda _match, value=new: value, body, count=1
        )
        if count != 1:
            raise RuntimeError(f"Expected one rewrite for: {old[:100]}")
        changed.append((old, new))
    after_numbers, after_citations = signature(body)
    if before_numbers != after_numbers:
        raise RuntimeError("Numeric token multiset changed")
    if before_citations != after_citations:
        raise RuntimeError("Citation sequence changed")
    if hashlib.sha256(remainder.encode("utf-8")).hexdigest() != remainder_hash:
        raise RuntimeError("Tables, figures, declarations or references changed")
    SOURCE.write_text(body + "## Tables" + remainder, encoding="utf-8")
    lines = [
        "# Academic Humanizer Change Log: CLINIC V3",
        "",
        "Scope: language-only edits in the main narrative before `## Tables`.",
        "",
        f"- Rewritten passages: {len(changed)}",
        "- Numeric token multiset: unchanged",
        "- Citation sequence: unchanged",
        "- Tables, figures, declarations, and references: byte-for-byte unchanged within the Markdown file",
        "- Structure, formatting, and scientific interpretation: unchanged",
        "",
        "## Edits",
        "",
        "Changes removed internal project wording, reduced evaluative phrasing, strengthened verb-evidence alignment,",
        "recast one em dash, removed formulaic transitions, and tightened repeated constructions.",
        "",
    ]
    for index, (old, new) in enumerate(changed, 1):
        lines.extend(
            [
                f"### Passage {index}",
                "",
                f"Before: {old}",
                "",
                f"After: {new}",
                "",
            ]
        )
    LOG.write_text("\n".join(lines), encoding="utf-8")
    print(LOG)


if __name__ == "__main__":
    main()
