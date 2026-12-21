# Mismeasured Opportunity: ICU Rehabilitation Code and R Analysis

This repository contains the analysis code, R figure-generation scripts, aggregate outputs, locked analysis rules, and reviewer audits for:

**Mismeasured Opportunity: How Exposure Definition Shapes Estimates of Underused ICU Rehabilitation**

## Study summary

The analysis uses MIMIC-IV v3.1 under its credentialed PhysioNet data-use agreement. The primary exposure construct is the TEAM threshold plus an eight-hour availability layer. The main day rule requires four consecutive eligible hours wholly within one 24-hour ICU bin. The exposure separates TEAM-ineligible days, recorded bed-level days, unrecorded days, and recorded out-of-bed days.

The final TEAM-eligible cohort contains 5,363 stays. The record-complete main subgroup contains 2,706 stays and 3,699 eligible days. The strict every-eligible-day target-trial emulation yields a 13.05-day difference in observed acute-system-free days. A one-day grace strategy yields 2.01 days with substantially greater effective support.

## Repository contents

- `analysis/`: Python analysis, sensitivity, correction, and audit scripts.
- `analysis/*.R` and `analysis/build_clinic_v3_figures.R`: base-R figure generation.
- `protocol/`: locked analysis rule JSON.
- `outputs/analysis/`: aggregate CSV/JSON results only.
- `outputs/tables/`: manuscript table source data.
- `outputs/audit/`: aggregate source-data and measurement audits.
- `outputs/integrity/`: deterministic manuscript integrity audit.
- `literature/`: bibliographic and claim-verification registers.
- `manuscript/CLINIC_V3/`: extracted palette and R session diagnostics.

## Data access boundary

Credentialed patient-level MIMIC-IV records are not included. Raw data, derived patient-level parquet files, prediction caches, and local database paths are excluded by `.gitignore`. Users must obtain MIMIC-IV v3.1 directly through PhysioNet and comply with its data-use agreement.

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

The largest and most consistent finding is the documented opportunity burden. The strict every-eligible-day strategy estimate is policy-specific. The grace-strategy and care-documentation-adjusted analyses produce smaller estimates and should not be interpreted as equivalent treatment effects. The study does not support a general claim that typical rehabilitation practice independently adds 13 acute-system-free days.

## Citation

When citing this repository before a release DOI is assigned, cite the repository URL and the manuscript title.
