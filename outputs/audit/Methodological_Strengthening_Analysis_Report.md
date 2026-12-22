# Methodological Strengthening Analyses

These post hoc analyses were added after independent review. All output is
aggregate and is not a confirmatory multiplicity-adjusted analysis.

## Weight stability and truncation

- Current artificial-censoring weights (1st/99th percentile): 13.05 days,
  cluster 95% CI 9.23-16.87, effective n 157.8, maximum weight 66.70.
- Stabilized weights: 13.84 days raw and 13.62 days after 1st/99th-percentile
  truncation; effective n 153.2 and 169.8.
- Alternative percentile truncation produced estimates from 12.95 to 13.84
  days.
- Fixed upper caps of 20 and 10 yielded 12.47 and 11.77 days.
- Clone-membership overlap was limited: 25.9% had probabilities 0.10-0.90.
  The overlap-weighted diagnostic was 10.03 days (7.19-12.86; effective
  n 146.4).

## Selection weights

- Alternative selection truncation produced 13.32-13.57 days.
- Fixed caps from 1.5 to 3.0 increased combined effective n from 68.0 to
  148.6-283.3 while preserving direction.
- The selected-overlap diagnostic was 13.65 days (8.11-19.19; effective
  n 57.6).
- These are support diagnostics and do not recover unmeasured documentation
  processes.

## Full-cohort missing activity records

- Full-cohort candidate days: 7,217; recorded: 3,696; missing: 3,521.
- Observed recorded-day MRO: 90.3%.
- Under MAR imputation from baseline variables and ICU day, full-cohort MRO was
  90.1% (predictive interval 89.6%-90.5%).
- Worst-case MRO bounds were 46.2%-95.0%.
- The wide worst-case range shows that documentation missingness is a major
  identification boundary.

## Refined SOFA and post-baseline stress tests

- Component-level SOFA with median filling and missing flags: 12.68 days
  (9.07-16.29; effective n 157.8).
- Complete component-SOFA records: 12.61 days (8.15-17.06; effective n 98.8).
- Care-intensity stress model: 6.68 days (2.88-10.48).
- Clinical-trajectory stress model: 3.50 days (-0.33 to 7.34).
- Combined care and trajectory model: 2.24 days (-1.65 to 6.13).
- These post-baseline models can cause overadjustment or collider control and
  are not preferred causal estimators.

## Structured-marker misclassification

- Direct-marker discordance reclassified 462/3,336 S1 days and reduced MRO to
  77.7%.
- Broader-marker discordance reclassified 664/3,336 S1 days and reduced MRO to
  72.2%.
- Reclassifying 5%, 10%, 20%, 30%, and 50% of S1 days yielded MRO proportions
  of 85.8%, 81.2%, 72.2%, 63.2%, and 45.2%.
- These are bias scenarios, not validated delivered-care corrections.

## Interpretation

Weight stabilization and component-SOFA analyses preserve the direction of the
strict documentation contrast. However, clone-group overlap, missing-record
worst-case bounds, and broader post-baseline adjustment show that the magnitude
is highly dependent on documentation, care intensity, and illness trajectory.
The stable finding remains the large gap in documented out-of-bed activity,
not a general 13-day treatment effect.
