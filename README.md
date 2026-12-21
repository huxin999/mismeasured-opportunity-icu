# Mismeasured Opportunity: ICU Rehabilitation Code and R Analysis

This repository contains the analysis code, R figure-generation scripts, aggregate outputs, locked analysis rules, and reviewer audits for:

**Mismeasured Opportunity: How Exposure Definition Shapes Estimates of Documented ICU Rehabilitation and Days Outside Acute Care**

## Study summary

The analysis uses MIMIC-IV v3.1 under its credentialed PhysioNet data-use agreement. The primary exposure construct is an **algorithm-defined TEAM-threshold candidate opportunity**: the TEAM physiology threshold plus an eight-hour clock-and-availability layer. It is not a clinician-confirmed treatment session. The main day rule requires four consecutive candidate hours wholly within one 24-hour ICU bin. The exposure separates algorithm-ineligible days, recorded bed-level days, unrecorded days, and recorded out-of-bed days.

The final TEAM-candidate cohort contains 5,363 stays. The record-complete main subgroup contains 2,706 stays and 3,699 candidate days. The strict every-candidate-day documentation strategy yields a 13.05-day difference in observed acute-system-free days (full two-stage bootstrap 95% CI 8.25–16.50), but Strategy-A effective support is limited (n=157.8). A one-day grace strategy yields 2.01 days with substantially greater effective support.

A structured chart-validation sample of 250 candidate days evaluated predefined independent mobility fields and hospital PT/OT orders. Same-day specific out-of-bed evidence was present on 37/180 S1 days (20.6%) and 54/67 S3 days (80.6%; RR 3.92, 95% CI 2.91–5.55). Composite support from those fields or a PT/OT order was present on 67/180 S1 days (37.2%) and 61/67 S3 days (91.0%; RR 2.45, 95% CI 2.02–3.07). This is structured chart validation, not free-text therapist-note adjudication.

## Repository contents

- `analysis/`: Python analysis, sensitivity, correction, and audit scripts.
- `analysis/*.R` and `analysis/build_clinic_v3_figures.R`: base-R figure generation.
- `analysis/full_two_stage_bootstrap_v4.py`: 1,000-replicate bootstrap that refits the adherence model, regenerates clone weights and truncation limits, and refits the outcome models.
- `analysis/validate_candidate_opportunity_chart_review.py`: local structured chart-validation pipeline; patient-level extracts remain excluded from Git.
- `analysis/combine_full_two_stage_bootstrap_v4.py`: deterministic combination of the four bootstrap partitions.
- `protocol/`: locked analysis rule JSON.
- `outputs/analysis/`: aggregate CSV/JSON results only.
- `outputs/tables/`: manuscript table source data.
- `outputs/audit/`: aggregate source-data and measurement audits.
- `outputs/integrity/`: deterministic manuscript integrity audit.
- `literature/`: bibliographic and claim-verification registers.
- `manuscript/CLINIC_V3/`: locked V3 source text and diagnostics.
- `manuscript/CLINIC_V4/`: revised English manuscript source and supplementary-methods source.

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
& 'C:\Program Files\R\R-4.6.2\bin\Rscript.exe' analysis\build_clinic_v3_figures.R
```

Targeted scripts rebuild only selected panels:

- `rebuild_clinic_v3_figs_2_3.R`
- `rebuild_clinic_v3_figs_4_5_6.R`

R session and graphics-capability records are stored in `manuscript/CLINIC_V3/`.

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

The largest and most consistent finding is the bed-level documentation gap within algorithm-defined candidate windows. The strict every-candidate-day strategy estimate is policy-specific and has limited support. The grace-strategy and care-documentation-adjusted analyses produce smaller estimates and should not be interpreted as equivalent treatment effects. Documentation cannot establish delivered care. DAOOH90 represents days outside the observed acute hospital system, not days at home. The study does not support a general claim that typical rehabilitation practice independently adds 13 acute-system-free days.

The structured validation supports S1–S3 discrimination but also shows discordant mobility evidence on roughly one fifth of S1 days. The MIMIC-IV note module was unavailable in the local installation, so free-text PT/OT session notes and actual therapy attendance could not be adjudicated.

## Citation

When citing this repository before a release DOI is assigned, cite the repository URL and the manuscript title.
