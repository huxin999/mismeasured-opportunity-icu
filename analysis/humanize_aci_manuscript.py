from __future__ import annotations

import sys
from pathlib import Path

from docx import Document

sys.path.insert(0, str(Path(r"D:\1219ICU\manuscript")))
from build_jmir_rules_regenerated import replace_text, find_paragraph


MANUSCRIPT = Path(r"D:\1219ICU\manuscript\ACI_Submission_Package\ACI_Main_Manuscript.docx")

REPLACEMENTS = {
    "Objective: To develop and cross-field validate": (
        "Objective: To develop a computable electronic health record (EHR) "
        "phenotype for documented ICU rehabilitation opportunities and "
        "cross-field validate it. We also examined how documentation quality "
        "affects quality measurement and downstream target trial estimates."
    ),
    "Structured electronic health records (EHRs) are increasingly reused": (
        "Structured electronic health records (EHRs) are increasingly reused to "
        "measure critical care delivery, quality, and recovery. A reusable "
        "measure must specify source fields, temporal rules, and missing-data "
        "conventions. ICU rehabilitation is a difficult test because "
        "eligibility changes over time and activity fields combine delivered "
        "care with documentation practice. Recent informatics work standardized "
        "ICU Liberation data elements and mapped them to controlled "
        "vocabularies and a common data model 46. That study showed why "
        "documentation and terminology need consistent structure. A remaining "
        "question is whether a patient-day opportunity state can be computed "
        "and checked across independent structured fields."
    ),
    "For binary cross-field state discrimination": (
        "For binary cross-field discrimination, S1 represented the bed-level "
        "state and S3 the out-of-bed state. Three S2 days were excluded as "
        "indeterminate. The direct marker and composite support were evaluated "
        "separately as cross-field references. Neither served as a clinical "
        "gold standard. We calculated sensitivity, specificity, positive and "
        "negative predictive values, observed agreement, and Cohen kappa. "
        "Confidence intervals used 10,000 bootstrap replicates that resampled "
        "stay_id with replacement. Each replicate retained all candidate days "
        "within the resampled stay."
    ),
    "Binary state discrimination included 3,696": (
        "Binary state discrimination included 3,696 S1 or S3 days from 2,706 "
        "stays. Against direct structured evidence, sensitivity was 82.5% "
        "(cluster bootstrap 95% CI 78.6%-86.5%). Specificity was 86.2% "
        "(84.9%-87.4%), and positive predictive value was 39.1% "
        "(35.6%-42.7%). Negative predictive value was 97.9% "
        "(97.3%-98.4%), and observed agreement was 85.8% "
        "(84.6%-87.0%). Cohen kappa was 0.46 (0.42-0.50). Composite support "
        "yielded sensitivity of 92.5% (89.7%-95.1%) and specificity of 56.3% "
        "(54.3%-58.2%). Its positive predictive value was 18.6% "
        "(16.8%-20.5%), and its negative predictive value was 98.6% "
        "(98.0%-99.1%). Observed agreement was 59.8% (58.0%-61.6%), and "
        "kappa was 0.18 (0.16-0.20)."
    ),
    "Reclassifying 5%, 10%, 13.8%": (
        "Reclassification scenarios moved 5%, 10%, 13.8%, 19.9%, and 30% of S1 "
        "days to out-of-bed status. The corresponding historical MRO "
        "proportions were 85.8%, 81.2%, 77.7%, 72.2%, and 63.2%."
    ),
    "The study developed a four-state computable EHR phenotype": (
        "This study developed a four-state computable EHR phenotype and "
        "evaluated it across all 3,699 candidate days in the record-complete "
        "cohort. S1 accounted for 3,336 days (90.2%), and S3 accounted for "
        "360 days. Direct structured evidence showed 82.5% sensitivity and "
        "86.2% specificity for S3 against S1. Agreement was moderate "
        "(kappa 0.46), with a positive predictive value of 39.1%. Composite "
        "support was sensitive (92.5%) but non-specific (56.3%; kappa 0.18). "
        "These estimates provide the primary measurement findings."
    ),
    "The phenotype had four useful properties": (
        "Four features made the phenotype reproducible and interpretable. Its "
        "states were mutually exclusive and reproducible from prespecified "
        "physiological, clock, availability, and documentation rules. S2 "
        "retained unrecorded days as an indeterminate state. The completeness "
        "gate made selection explicit: 3,521 of 7,217 full-cohort candidate "
        "days lacked an activity record. Only three S2 days remained in the "
        "record-complete cohort. The independent fields therefore assessed "
        "both state discrimination and cross-field discordance. A direct "
        "marker occurred on 13.8% of S1 days, and broader support occurred "
        "on 19.9%. These differences show why validation-field selection must "
        "be reported with the phenotype."
    ),
    "Applied Clinical Informatics recently standardized": (
        "Applied Clinical Informatics recently standardized ICU Liberation "
        "data elements and mapped bundle concepts to controlled vocabularies "
        "and OMOP 46. That study created reusable terminology and bundle "
        "cards. The current work addresses a different layer. It computes "
        "patient-day opportunity states from source fields, checks those "
        "states against independent structured fields, and measures the "
        "effect of discordance on quality indicators. A 2026 analysis also "
        "showed substantial hospital and data-stream variation in ICU "
        "vital-sign record density 47. Record quantity is therefore not a "
        "substitute for a validated opportunity state."
    ),
}


def main():
    doc = Document(MANUSCRIPT)
    for prefix, replacement in REPLACEMENTS.items():
        replace_text(find_paragraph(doc, prefix), replacement)
    doc.save(MANUSCRIPT)
    print(MANUSCRIPT)


if __name__ == "__main__":
    main()
