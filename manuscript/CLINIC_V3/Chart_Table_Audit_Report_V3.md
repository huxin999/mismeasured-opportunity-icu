# Chart and Table Audit Report: CLINIC V3

## Main tables

- Table 1 matches `table1_baseline_by_mro_category.csv`. The corrected category sizes sum to 2,706: 266 + 1,689 + 751 = 2,706. The ≥2-day group combines 606 stays with exactly 2 MRO-days and 145 with ≥3 days.
- Table 2 values match the bootstrap and sequential-analysis JSON outputs, including 13.05 (8.41–16.46), 13.50 (8.76–16.75), and sequential risks 91.11% vs 79.77%.
- Table 3 values match the sensitivity CSV/JSON outputs for exposure definitions, negative controls, dose support, time-varying models, care adjustment, calendar eras, selection weights, and grace strategy.

## Figures 2–6

- Figure 2 uses the audited cohort funnel and daily S0–S3 composition data.
- Figure 3 uses the audited 0/1/2/≥3 MRO-day counts and daily activity-state percentages.
- Figure 4A and 4B use equal-width layout columns with matched main-panel height. Figure 4B contains separated labels with leader lines; the bubble-size legend spans a dedicated band below both panels rather than entering either data area.
- Figure 5 uses an expanded x-axis and right margin; all confidence-interval labels fit.
- Figure 6A now displays horizontal 95% confidence intervals and end caps for both negative controls.
- Figure 6 caption explicitly identifies the 95% confidence intervals.

## Figure 1

Figure 1 is the author-replaced image. It was preserved byte-for-byte and was not regenerated or overwritten. Its caption uses neutral wording and does not claim that the replacement image was produced by R.

## Numbering and references

The manuscript contains Tables 1–3 and Figures 1–6 in sequential order. Results cite all three main tables and the relevant result-figure panels. No chart/table number mismatch was found.
