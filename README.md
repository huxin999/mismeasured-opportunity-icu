# Mismeasured Opportunity: ICU Rehabilitation Code and R Analysis

This repository contains the analysis code, R figure-generation scripts, aggregate outputs, locked analysis rules, and reviewer audits for:

**How Exposure Definitions Affect Estimates of Missed ICU Rehabilitation Opportunities: A Cross-Field Validation Study**

## Study summary

The analysis uses MIMIC-IV v3.1 under its credentialed PhysioNet data-use agreement. The primary exposure construct is an **algorithm-defined TEAM-threshold candidate opportunity**: the TEAM physiology threshold plus an eight-hour clock-and-availability layer. It is not a clinician-confirmed treatment session. The main day rule requires four consecutive candidate hours wholly within one 24-hour ICU bin. The exposure separates algorithm-ineligible days, recorded bed-level days, unrecorded days, and recorded out-of-bed days.

The final TEAM-candidate cohort contains 5,363 stays. The record-complete main subgroup contains 2,706 stays and 3,699 candidate days. The strict every-candidate-day documentation strategy yields a 13.05-day difference in observed acute-system-free days (full two-stage bootstrap 95% CI 8.25–16.50), but Strategy-A effective support is limited (n=157.8). A one-day grace strategy yields 2.01 days with substantially greater effective support.

Full-cohort structured validation of all 3,699 candidate days evaluated predefined independent mobility fields and hospital PT/OT orders. Same-day direct out-of-bed evidence was present on 462/3,336 S1 days (13.8%) and 297/360 S3 days (82.5%; RR 5.96, 95% CI 5.40–6.59). Composite support from those fields, broader gait/function evidence, or a PT/OT order was present on 1,458/3,336 S1 days (43.7%) and 333/360 S3 days (92.5%; RR 2.12, 95% CI 2.01–2.23). Removing S1 days with discordant direct evidence reduced the observed MRO proportion from 90.2% to 77.7%. This is structured chart validation, not free-text therapist-note adjudication.

## Repository contents

- `analysis/`: Python analysis, sensitivity, figure-synchronization, reviewer-revision, and audit scripts.
- `analysis/build_clinic_rules_v3_figures.R`: current base-R generation script for all six manuscript figures.
- `analysis/full_two_stage_bootstrap_v4.py`: 1,000-replicate bootstrap that refits the adherence model, regenerates clone weights and truncation limits, and refits the outcome models.
- `analysis/validate_candidate_opportunity_full_cohort.py`: local full-cohort structured chart-validation pipeline; patient-level extracts remain excluded from Git.
- `analysis/reviewer1_revise_clinic_v3_humanized.py`, `analysis/reviewer2_revise_clinic_v3_humanized.py`, and `analysis/reviewer3_revise_clinic_v3_humanized.py`: deterministic text-only revision scripts for the three internal reviewer passes.
- `analysis/sync_clinic_v3_github_hyperlinks.py`: inserts the public repository URL as clickable external hyperlinks in the Data availability and Code availability statements.
- `analysis/build_jicm_submission_package.py`: rebuilds the Journal of Intensive Care Medicine submission files, including a SageTrack-ready Main Document with title-page details, AMA references, Statements and Declarations section, 300-dpi TIFF figure conversion, and separate figure legends. The private submission DOCX source files are intentionally not stored in this public repository.
- `analysis/audit_jicm_references.py`: verifies the 47 journal references, DOI resolution, title matching, and first-appearance citation order through Crossref.
- `analysis/combine_full_two_stage_bootstrap_v4.py`: deterministic combination of the four bootstrap partitions.
- `protocol/`: locked analysis rule JSON and the Figure 1 lock manifest.
- `outputs/analysis/`: aggregate CSV/JSON results only.
- `outputs/tables/`: manuscript table source data.
- `outputs/audit/`: aggregate source-data, measurement, DOI, and reviewer-revision audits.
- `outputs/audit/JICM_Reference_Audit_Report.json`: machine-readable Crossref audit for the 47 references.
- `outputs/audit/JICM_Official_Compliance_Audit.md`: final Journal of Intensive Care Medicine format and reporting checklist.
- `outputs/integrity/`: deterministic manuscript integrity audit.
- `literature/`: bibliographic and claim-verification registers.
- `manuscript/CLINIC_V3/`: palette and R diagnostics.
- `manuscript/CLINIC_V4/figures/`: Figure 1 and Figure 4 source files.
- `figures/CLINIC_RULES_V3/`: six V3 PNG/PDF figures, Figure 1/4 draw.io sources, and the 18-color palette.

The complete manuscript text and supplementary Word documents are intentionally
excluded from this public repository.

## Data access boundary

Credentialed patient-level MIMIC-IV records are not included. Raw data, derived patient-level parquet files, validation samples, annotation extracts, prediction caches, and local database paths are excluded by `.gitignore`. Users must obtain MIMIC-IV v3.1 directly through PhysioNet and comply with its data-use agreement.

The code expects the local MIMIC-IV v3.1 layout described in `data/README.md`. Local Windows paths may need modification on other systems.

## Python environment

The dependency snapshot is in `requirements.lock.txt`. The project was run with Python in `.venv` and documented package versions.

Example setup:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
```

## R figure generation

The manuscript figures were rendered with R 4.6.2 using base graphics only. No optional R packages are required.

```powershell
& 'C:\Program Files\R\R-4.6.2\bin\Rscript.exe' analysis\build_clinic_rules_v3_figures.R
```

Targeted scripts rebuild only selected panels:

- `rebuild_clinic_v3_figs_2_3.R`
- `rebuild_clinic_v3_figs_4_5_6.R`

R session and graphics-capability records are stored in `manuscript/CLINIC_V3/`.

## Journal of Intensive Care Medicine submission toolchain

The statistical and R figure code is fully represented in the existing
`analysis/` and `outputs/` directories. The JICM packaging scripts document the
final journal-format transformation:

```powershell
.\.venv\Scripts\python.exe analysis\audit_jicm_references.py
.\.venv\Scripts\python.exe analysis\build_jicm_submission_package.py
```

The package builder uses Python, `python-docx`, Pillow, Poppler
(`pdftocairo`), and LibreOffice. It does not rerun any statistical model and
does not change reported estimates. Submission DOCX files are generated
locally from audited private source files and are intentionally excluded from
Git.

## Reproducibility and audits

The repository contains deterministic audits for:

1. cohort and eligibility construction;
2. outcome observability;
3. target-trial weighting and positivity support;
4. time-varying adherence sensitivity;
5. care-documentation adjustment;
6. grace-period and selection-standardization strategies;
7. table and figure consistency;
8. three simulated internal reviewer passes.

The exact aggregate outputs used for the manuscript are included. Reproduction of patient-level outputs requires separate credentialed access to MIMIC-IV v3.1.

## Interpretation boundary

The largest and most consistent finding is a gap in documented out-of-bed activity within algorithm-defined candidate windows: bed-level documentation predominates, while recorded out-of-bed activity is uncommon. The strict every-candidate-day strategy estimate is policy-specific and has limited support. The grace-strategy and care-documentation-adjusted analyses produce smaller estimates and should not be interpreted as equivalent treatment effects. Documentation cannot establish delivered care. DAOOH90 represents days outside the observed acute hospital system, not days at home. The study does not support a general claim that typical rehabilitation practice independently adds 13 acute-system-free days.

The structured validation strongly supports S1–S3 discrimination but also shows direct discordant out-of-bed evidence on 13.8% of S1 days and a corresponding MRO sensitivity range of 77.7%–90.2%. The MIMIC-IV note module was unavailable in the local installation, so free-text PT/OT session notes and actual therapy attendance could not be adjudicated.

## Public repository

The public code and aggregate-results repository is:

https://github.com/huxin999/mismeasured-opportunity-icu

The Word and PDF manuscripts are not stored in the repository. The latest
submission manuscript contains clickable links to this public repository in
both the Data availability and Code availability statements.

## Citation

When citing this repository before a release DOI is assigned, cite the repository URL and the manuscript title.
