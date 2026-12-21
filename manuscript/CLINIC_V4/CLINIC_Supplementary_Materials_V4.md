# Supplementary Materials

## Supplementary Methods

### Algorithm-defined candidate opportunity

The eligibility construct identifies algorithm-defined candidate opportunity hours, not clinician-approved treatment sessions. Evaluation used hourly physiology, a daytime work window, the absence of tracheostomy and neuromuscular blockade, and the availability layer described in the main text. The structured extract did not encode therapy orders, goals of care, patient refusal or participation, line or weight-bearing restrictions, contemporaneous staffing, or adverse-event risk. Results therefore describe bed-level documentation within executable clock-and-physiology windows.

### Target-trial origins and the 90-day endpoint

Each TEAM-threshold candidate day served as a clone origin. The endpoint was anchored from ICU entry through day 90 as the number of days alive outside an observed in-system acute hospital. Every origin occurred during an ICU stay, so days before a later origin necessarily contributed zero hospital-free days. Weighted balance was assessed for both origin order and ICU day. A post hoc outcome model additionally adjusted for origin ICU day to test residual timing sensitivity.

### Clone construction, censoring, and weights

Natural-practice clones were created at every candidate origin and carried unit weight. Strategy-A clones were retained when the origin and every later candidate day had recorded JH-HLM ≥3. The artificial-censoring weight was the inverse product of the fitted probabilities of documented out-of-bed care from the origin through the last candidate day. Adherence models used patient and admission characteristics, calendar era, care unit, ICU-day physiology, origin order, and the preceding day’s documentation state. Strategy-A weights were truncated at the 1st and 99th percentiles.

Before truncation, Strategy-A weights had median 6.26, 95th percentile 37.53, and maximum 100.00. Truncation affected 8/341 clones (2.35%) and bounded weights to 1.73–66.70. The Kish effective Strategy-A sample size was 157.8 after truncation and 144.5 before truncation. These diagnostics show limited support for the strict sustained strategy.

### Outcome models

The linear model estimated the weighted Strategy-A minus natural-practice difference in DAOOH90. The two-part model combined a weighted logistic model for a nonzero outcome with a weighted linear model for positive days and standardized both parts over the clone population. The sequential corroboration used a weighted logistic model for any positive DAOOH90 after multiplying treatment weights by remaining person-time to day 90. Inference clustered clones within stay.

### Full two-stage bootstrap uncertainty

The V4 primary uncertainty analysis used 1,000 patient-cluster bootstrap replicates. In each replicate, 2,706 stays were sampled with replacement; the adherence model was refitted; clone weights and the 1st/99th-percentile truncation limits were regenerated; and the linear, two-part, and sequential models were refitted. The four parallel replicate partitions used seeds 20261221–20261224. The locked fixed-weight bootstrap is retained only as a secondary sensitivity analysis because it does not propagate adherence-model or weight-estimation uncertainty.

### Diagnostic care-documentation comparisons

Missed turning and missed oral care were compared with DAOOH90 as diagnostic care-documentation indicators. They should not be interpreted as validated negative-control outcomes: both can affect clinical outcomes and can be coupled with illness severity, care intensity, and observation opportunity. Their purpose was to assess specificity and sensitivity to documentation breadth, not to establish exchangeability through a null result.

### Quantitative support and bias diagnostics

The continuous-outcome bias-factor contour describes combinations of unmeasured baseline-function imbalance and function–outcome association that could eliminate the 13.05-day strict-strategy point estimate. It does not estimate the distribution of either quantity. The one-day grace strategy is a different, more permissive sustained strategy and is not a replacement definition of the locked primary estimand.

### Structured chart validation of candidate opportunity

We evaluated all 3,699 candidate ICU days from the 2,706-stay record-complete main cohort: 3,336 S1, three S2, and 360 S3 days. Validation used predefined independent structured fields: position (Sitting), RN daily mobility goal, ambulatory aid, gait/transferring ability, activity tolerance, and hospital PT/OT or activity orders. The direct structured out-of-bed marker required Sitting, an out-of-bed/transfer/standing/walking RN goal, or an ambulatory aid. The broader mobility/function marker additionally allowed non-bed-rest gait/transfer function. Composite support allowed cumulative PT/OT order history on or before the day; this history did not establish that the order remained active that day. Absence of support was interpreted as unconfirmed, not as proof that no clinical opportunity existed. The MIMIC-IV note module was not installed, so free-text PT/OT session notes and actual therapy attendance were not adjudicated.

## Supplementary Table 1. Data fields, source tables, and analytic role

| Measure | Source field | Definition | Analytic role |
|---|---|---|---|
| Activity level | ICU chartevents item 229321 | Johns Hopkins Highest Level of Mobility grade | Primary exposure and activity state |
| Alternate activity field | ICU chartevents item 229319 | Earlier activity channel | Historical channel audit only |
| Braden Activity | ICU chartevents item 224057 | First-day minimum activity item | Weak baseline proxy |
| Oxygenation | ICU chartevents item 223835 | FiO2 with unit harmonization | Hourly TEAM component |
| PEEP | ICU chartevents item 220339 | Hourly maximum | Hourly TEAM component |
| Vasoactive dose | ICU inputevents | Norepinephrine equivalent | Hourly TEAM component |
| Lactate | Hospital labevents | Venous or arterial lactate | Hourly TEAM component |
| RASS | ICU chartevents item 228096 | Actual Richmond Agitation-Sedation Scale | Baseline and lagged sensitivity covariate |
| GCS | ICU chartevents items 220739, 223900, 223901, 226755 | Component sum or recorded total | Lagged sensitivity covariate |
| Discharge and death | Hospital admissions and patients | Discharge location, death time and date of death | 90-day outcome construction |

Note: Credentialed patient-level data remain under the PhysioNet data-use agreement.

## Supplementary Table 2. Availability of preceding-day time-varying covariates

| Covariate group | Available days | Candidate-day universe | Availability (%) |
|---|---:|---:|---:|
| Actual RASS | 14,899 | 15,276 | 97.53 |
| GCS component or recorded total | 14,873 | 15,276 | 97.36 |
| MAP, lactate, norepinephrine, FiO2 or PEEP physiology | 9,021 | 15,276 | 59.05 |
| Primary-channel activity record count | 15,276 | 15,276 | 100.00 |

Note: Time-varying adherence models used the preceding ICU day. Missing covariates were median-filled with explicit missing indicators.

## Supplementary Table 3. Clone support and positivity diagnostics

| Analysis | Surviving Strategy-A clones | Effective Strategy-A sample | Maximum absolute SMD | Support assessment |
|---|---:|---:|---:|---|
| Primary every-candidate-day analysis | 341 | 157.78 | 0.12 | Limited |
| Prior-day sedation adherence model | 341 | 140.45 | 0.17 | Limited |
| Prior-day sedation and documentation model | 341 | 139.29 | 0.17 | Limited |
| Broad clinical and documentation model | 341 | 11.58 | 0.67 | Positivity failure |
| One-day grace strategy | 2,798 | 1,044.85 | Not reported | Good effective support |
| Selection-standardized every-candidate-day analysis | 341 | 68.00 | Not reported | Low combined support |

Note: Effective sample sizes use the Kish weight formula. Strategy-A clone counts can remain equal when changing only the adherence model. For the primary strict strategy, truncation affected 8/341 clones (2.35%), the pre-truncation maximum weight was 100.00, and the post-truncation maximum was 66.70.

## Supplementary Table 4. Continuous-outcome bias-factor contour

| Prevalence imbalance in unmeasured baseline function | Function-outcome difference needed to remove all 13.05 days |
|---:|---:|
| 5 percentage points | 261.00 days |
| 10 percentage points | 130.50 days |
| 20 percentage points | 65.25 days |
| 30 percentage points | 43.50 days |
| 40 percentage points | 32.63 days |
| 50 percentage points | 26.10 days |

Note: The contour quantifies residual confounding under a binary unmeasured function variable and homogeneous day effects. Values show required combinations rather than observed confounder estimates. The analysis does not independently validate the opportunity construct or estimate implementation feasibility.

## Supplementary Table 5. Structured chart validation of candidate opportunity states

| Measure | S1 (n = 3,336) | S3 (n = 360) | S3 vs S1 | Definition |
|---|---|---|---|---|
| Same-day direct structured marker | 462/3,336 (13.8%; 12.6%–15.1%) | 297/360 (82.5%; 78.3%–86.5%) | RR 5.96 (5.40–6.59) | Sitting, out-of-bed/transfer/standing/walking goal, or ambulatory aid |
| Composite structured support | 1,458/3,336 (43.7%; 41.7%–45.6%) | 333/360 (92.5%; 89.6%–95.2%) | RR 2.12 (2.01–2.23) | Direct marker, broader gait/transfer marker, or cumulative PT/OT order history |
| Cumulative PT/OT order history | 1,035/3,336 (31.0%) | 247/360 (68.6%) | Not calculated | POE Physical/Occupational Therapy order on or before the day; active status not established |
| PT/OT order recorded on the candidate day | 319/3,336 (9.6%) | 73/360 (20.3%) | Not calculated | POE order time within the ICU 24-hour bin |
| MRO after removing discordant direct-evidence S1 days | 2,874/3,699 (77.7%) | Original MRO: 3,336/3,699 (90.2%) | Sensitivity bound | Discordant direct-evidence S1 days removed; absence of evidence not relabeled |

Note: Proportions use cluster bootstrap 95% confidence intervals. Activity-tolerance documentation was non-specific and was therefore excluded from composite support. The three S2 days yielded no precise estimate. Structured evidence does not establish that a therapy session was delivered; free-text PT/OT notes were unavailable.
