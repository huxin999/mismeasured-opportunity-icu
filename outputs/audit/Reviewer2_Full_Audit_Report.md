# Reviewer 2 Full Audit Report

## Scope

The audit covered the complete Humanized V3 manuscript after Reviewer-1
revision: abstract, Introduction, Methods, Results, Discussion, Limitations,
Conclusions, declarations, four tables, six figure captions, all figure and
table citations, and numerical consistency across sections.

Reference-list editing and DOI work were outside this Reviewer-2 assignment.
The reference list and citation numbers were therefore preserved unchanged.

## Editorial judgment

The study question, estimand, clone-censor-weight analysis, sensitivity
analyses, and calibrated interpretation are internally coherent. The
manuscript consistently distinguishes algorithm-defined opportunity,
documentation, and delivered care. No unresolved critical numerical,
logical, or figure/table-reference error was identified after correction.

The limitations concerning measurement validity, limited effective support,
outcome observability, and lack of external validation remain correctly
acknowledged and cannot be removed by textual editing.

## Corrections applied

1. Replaced “unrecorded days were excluded” in the abstract with “No-record
   days remained separate,” aligning the abstract with the Methods definition
   of S2.
2. Corrected the interpretation of the national ICU cohort: the cited study
   supported DAOH90 over DAOH30 for outcome assessment; it did not establish
   that most ICU studies use DAOH90.
3. Defined full-cohort G1 explicitly as the proportion of candidate days with
   a recorded JH-HLM, with numerator 3,696 and denominator 7,217.
4. Renamed the secondary outcome from “index-only” to
   “index-discharge-only” in the abstract-facing Results, Discussion, and
   Table 2 so that the label states the actual restriction.
5. Distinguished baseline-covariate balance from origin-timing balance.
   The maximum absolute weighted baseline-covariate SMD was 0.12, while the
   origin-order and ICU-day SMDs were 0.04 and 0.13.
6. Updated the Table 1 note to identify the 0.12 value explicitly as the
   maximum absolute weighted baseline-covariate standardized mean difference.

The revision contains eight deterministic edits across seven paragraphs and
one table cell.

## Logic and numerical consistency checks

- Candidate-day states: 3,336 S1 + 3 S2 + 360 S3 = 3,699 days.
- MRO support categories: 266 + 1,689 + 606 + 145 = 2,706 stays.
- Full-cohort G1: 3,696/7,217 = 51.21%.
- Record-complete selection: 2,706/5,363 = 50.46%.
- Main-cohort share of administrative frame: 2,706/31,119 = 8.70%.
- Direct marker on S1 days: 462/3,336 = 13.8%.
- Direct marker on S3 days: 297/360 = 82.5%.
- Composite structured support on S3 days: 333/360 = 92.5%.
- Direct-marker sensitivity denominator: 3,336 − 462 = 2,874;
  2,874/3,699 = 77.7%.
- Two-part decomposition: 7.16 + 6.34 = 13.50 days.
- Grace-strategy, care-documentation-adjusted, and selection-standardized
  estimates remain 2.01, 7.38, and 13.57 days, respectively.

The abstract word count is unchanged. Numeric values in the abstract, main
text, Tables 1–4, figure captions, and aggregate source outputs agree after
rounding.

## Figure and table reference checks

- Figures 1–6 are cited in the body.
- Tables 1–4 are cited in the body.
- Figure 4 is cited only for estimates actually displayed in its panels.
- Figure 6 is cited separately for Panels A and B.
- Figure 2 is cited separately for Panels A and B.
- The locked Figure 1 remains byte-identical to the approved image.

## Preserved elements

- Reference list: unchanged from the Reviewer-1 revised manuscript.
- Citation numbering: 1–45 in first-appearance order, without gaps.
- All eight embedded media files: byte-identical to the Reviewer-1 revision.
- Locked Figure 1 SHA-256:
  `1305a5f313bab3aa3157d75691060e4576404ce8c667a95d38d392dc67563313`.

## Files

- Revised manuscript:
  `CLINIC_Manuscript_V3_Humanized_Reviewer2_Revised.docx`
- Revised PDF:
  `CLINIC_Manuscript_V3_Humanized_Reviewer2_Revised.pdf`
- Machine-readable correction log:
  `D:\1219ICU\analysis\reviewer2_revision_log.json`
