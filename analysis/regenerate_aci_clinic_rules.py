from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from docx import Document


ROOT = Path(r"D:\1219ICU")
SOURCE = ROOT / "manuscript" / "ACI_Submission_Package"
OUT = ROOT / "manuscript" / "ACI_RulesRegenerated_Package"


REPLACEMENTS = [
    (
        "Results: Documentation quality and policy intensity changed downstream estimates",
        "These results are interpreted as measurement stress tests, not as a clinical effect of rehabilitation.",
        "These results are interpreted as measurement stress tests.",
        "Deleted a redundant defensive closing clause; the measurement role is already stated.",
    ),
    (
        "We developed an S0-S3 computable EHR phenotype",
        "The target trial served as a measurement stress test rather than the primary inferential objective.",
        "The target trial served as a measurement stress test.",
        "Deleted a pre-emptive contrast with a hypothetical reviewer objection.",
    ),
    (
        "This retrospective cohort and target-trial emulation used",
        "We did not use the eICU Collaborative Research Database because it lacks longitudinal mortality and cross-hospital readmission fields for the 90-day outcome.",
        "The eICU Collaborative Research Database was excluded because it lacks longitudinal mortality and cross-hospital readmission fields for the 90-day outcome.",
        "Recast a defensive exclusion as a direct design rationale.",
    ),
    (
        "Structured exclusion proxies were separated",
        "Diagnostic codes cannot establish instability, active bleeding, or current intracranial pressure.",
        "Diagnostic codes supplied proxies for instability, active bleeding, and intracranial pressure.",
        "Recast an inability statement as a positive definition of the proxy.",
    ),
    (
        "The primary construct combined an algorithm-defined TEAM-threshold",
        "It did not establish clinician-confirmed opportunity.",
        "The construct represented structured candidate opportunities; clinician-confirmed opportunity remained a separate construct.",
        "Recast the construct boundary directly.",
    ),
    (
        "Every in-stay consecutive four-hour window",
        "S2c is reported alongside, not instead of, the primary same-bin rule.",
        "S2c is reported as a parallel sensitivity definition; the primary rule retained same-bin assignment.",
        "Recast comparison as a direct sensitivity-definition statement.",
    ),
    (
        "The primary recording channel was 229321",
        "We did not pool the older 229319 channel with the exposure.",
        "The older 229319 channel was analyzed separately because it was nearly disjoint from the primary channel.",
        "Recast channel exclusion as a direct analysis rule.",
    ),
    (
        "Premorbid Barthel/ADL scores",
        "Premorbid Barthel/ADL scores were not mandatory because structured fields do not capture them.",
        "Premorbid Barthel/ADL scores were excluded because structured fields do not capture them.",
        "Removed defensive wording while preserving the data limitation.",
    ),
    (
        "Post hoc robustness analyses examined",
        "They did not change the locked primary analysis.",
        "The locked primary analysis remained unchanged.",
        "Changed negative wording to a factual status statement.",
    ),
    (
        "Post hoc robustness analyses examined",
        "Post hoc analyses were not adjusted for multiplicity and were interpreted as sensitivity and diagnostic analyses.",
        "Post hoc analyses served as unadjusted sensitivity and diagnostic analyses.",
        "Converted the disclaimer into a direct analysis role.",
    ),
    (
        "Post hoc robustness analyses examined",
        "These checks describe temporal consistency within the database rather than external transportability.",
        "These checks measured temporal consistency within the database; external testing remained future work.",
        "Recast the limitation without a defensive contrast.",
    ),
    (
        "Two further post hoc analyses addressed support",
        "This standardization could not recover unmeasured documentation processes.",
        "This standardization addressed observed selection; unmeasured documentation processes remained unresolved.",
        "Recast the limitation as the scope of the performed analysis.",
    ),
    (
        "For binary cross-field discrimination",
        "Neither served as a clinical gold standard.",
        "Both markers served as cross-field references; clinical adjudication was unavailable.",
        "Replaced defensive negation with the positive reference definition and reason.",
    ),
    (
        "Full-cohort G1 was 51.21%",
        "It did not establish an active order on the sampled day.",
        "Order history was cumulative and could predate the sampled day.",
        "Recast as the temporal property of the field.",
    ),
    (
        "Alternative weighted linear differences",
        "Discrete support did not identify a stable flexible spline.",
        "Flexible spline estimation had limited stable support.",
        "Recast a negative statement as a support limitation.",
    ),
    (
        "The author thanks the MIT Laboratory",
        " No endorsement by the data providers is implied.",
        "",
        "Deleted a disclaimer that did not advance the acknowledgement or argument.",
    ),
]


def replace_in_runs(paragraph, old: str, new: str) -> bool:
    replaced = False
    for run in paragraph.runs:
        if old in run.text:
            run.text = run.text.replace(old, new, 1)
            replaced = True
    if not replaced and old in paragraph.text:
        raise ValueError(f"Text crosses run or field boundary: {old!r}")
    return replaced


def main():
    shutil.copytree(SOURCE, OUT, dirs_exist_ok=True)
    path = OUT / "ACI_Main_Manuscript.docx"
    doc = Document(path)
    audit = []
    for prefix, old, new, reason in REPLACEMENTS:
        matches = [p for p in doc.paragraphs if p.text.strip().startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f"Expected one paragraph for {prefix!r}, found {len(matches)}")
        ok = replace_in_runs(matches[0], old, new)
        if not ok:
            raise ValueError(f"Replacement not applied for {old!r}")
        audit.append(
            {
                "location": prefix,
                "removed_or_recast": old,
                "replacement": new,
                "reason": reason,
            }
        )
    outlook = [
        p for p in doc.paragraphs
        if p.text.strip().startswith("The framework can extend across ICU rehabilitation services")
    ]
    if len(outlook) != 1:
        raise ValueError("Expected one Outlook paragraph")
    outlook[0].add_run(
        " This sequence allows another site to reproduce the denominator, "
        "selection flow, and cross-field validation before comparing outcomes."
    )
    doc.save(path)

    audit_path = OUT / "Defensive_Language_Update_Audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(path)
    print(audit_path)


if __name__ == "__main__":
    main()
