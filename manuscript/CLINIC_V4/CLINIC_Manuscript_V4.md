# Mismeasured Opportunity: How Exposure Definition Shapes Estimates of Underused ICU Rehabilitation

## Abstract

Background: Early mobilization evidence uses inconsistent dose definitions, and electronic documentation does not fully capture delivered activity. We quantified bed-level documentation within algorithm-defined TEAM-threshold candidate windows and tested how exposure definition and strategy intensity changed associations with days outside acute care.

Methods: In MIMIC-IV v3.1, adult first ICU stays lasted ≥48 hours with ≥4 hours of invasive ventilation. Algorithm-defined candidate hours met TEAM physiology thresholds plus an eight-hour clock-and-availability layer; they were not clinician-confirmed treatment sessions. The primary rule required four consecutive candidate hours within one 24-hour ICU bin. One and eight hours were bounds; unrecorded days were excluded. The 51.21% documentation gate selected the record-complete subgroup. We used clone–censor–weight emulation, weighted linear/two-part models, alternative definitions, and diagnostic care-documentation comparisons. Primary confidence intervals used 1,000 stay-cluster bootstrap resamples that refitted the adherence model, clone weights, truncation limits, and outcome models. All 3,699 candidate days were audited against independent structured mobility fields and PT/OT orders.

Results: Of 5,363 TEAM-candidate stays, 2,706 (50.46%) entered the main cohort. Among 3,699 candidate days, 3,336 were recorded at bed level and three were unrecorded. Mean 90-day acute-system-free days were 53.17 and index-only 55.35; later admissions affected 22.51% and removed 2.02 days. Under the strict every-candidate-day documentation strategy, the difference was 13.05 days (full two-stage bootstrap 95% CI 8.25–16.50); effective Strategy-A n=157.8. The two-part difference was 13.50 days (8.66–16.92), and the nursing-envelope width was 25.49 days. A one-day grace strategy yielded 2.01 days (0.64–3.32), effective n=1,044.8; care-documentation adjustment yielded 7.38 days (3.65–11.12). Diagnostic oral-care documentation was null; turning documentation showed an inverse association. In structured chart validation, 462/3,336 S1 days (13.8%) had a same-day direct structured out-of-bed marker versus 297/360 S3 days (82.5%); composite structured support was 1,458/3,336 (43.7%) versus 333/360 (92.5%). Removing 462 discordant direct-marker S1 days reduced the MRO proportion from 90.2% to 77.7%.

Conclusions: Bed-level documentation was common within algorithm-defined candidate windows, but its association with acute-system-free days depended strongly on strategy intensity: 13.05 days for every candidate day versus 2.01 days with one-day grace, with limited support for the strict strategy. Unrecorded days remained separate. Documentation cannot establish delivered care; algorithm validation, confounding, selection, and single-center data limit causal interpretation.


**Keywords:** Early Mobilization; Intensive Care; Electronic Health Records; Target Trial Emulation; Days Alive Outside Hospital

## Introduction

Early mobilization is widely recommended for mechanically ventilated adults, but
the trial evidence is difficult to interpret because mobilization is described
with inconsistent dose definitions. A 2026 review included 31 randomized trials and 3,498 participants. Overall mortality did not differ (risk ratio 1.13, 95% CI 0.89–1.42). Medium-dose mobilization was associated with less ICU-acquired weakness and shorter ICU stay [1]. The review also reported incomplete and inconsistent dose reporting. Eligibility depends on how components are combined. A multicenter study compared Chicago, Trial of Early Activity and Mobilization (TEAM), Green, and Yellow criteria. Structural and continuous-eligibility rules substantially changed the potentially eligible population [2]. The early randomized trial showed better discharge functional outcomes [3]. The TEAM trial found no significant survival benefit from early active mobilization [4]. Guidelines and systematic reviews describe heterogeneous evidence and incomplete dose reporting [5]. Safety criteria and implementation studies support structured mobilization under defined boundaries [6][7][8].

Days alive and at home at day 30 (DAH30) is a validated postoperative outcome
[9], and a scoping review documented substantial variation in definitions
across surveillance and validation studies [10]. DAH30 also correlated with
hospital cost [11]. Days alive and out of hospital (DAOH) integrates
mortality, hospitalization, readmission, and discharge destination into a
patient-centered outcome.
In ICU populations, however,
the 30-day window can show floor effects in severely ill subgroups, and a
national cohort supported DAOH90 for most ICU studies [12]. Days alive and at home at day 90 (DAAH90) was associated with one-year mortality and longer-term function [13]. Ventilator-free and ICU-free day estimates were not statistically associated. Critical illness causes muscle wasting and long-term functional disability [14][15]. These findings support a 90-day horizon for recovery studies. The analysis must represent incomplete readmission and post-discharge facility data explicitly.

Electronic health record (EHR) data combine clinical events with documentation practice. A video-validated ICU study found good EHR agreement for turning, sitting out of bed, and ambulation. Agreement was poor for several other activities. Documentation also underestimated events and duration [16].
An unrecorded day can represent delivered but undocumented mobilization. Previous target-trial analyses estimated the effect of delivered mobilization dose [17]. The opportunity unit here is an ICU day with capacity for out-of-bed care but documentation of bed-level activity. This distinction separates opportunity for a clinical action from delivered treatment dose. Structured mobility programs show that ward-based practice can be standardized [18].

We examined the association between bed-level documentation within algorithm-defined TEAM-threshold candidate opportunities and days alive outside observed in-system acute hospitals after ICU admission. We separated S0–S3 patient-day states and tested the primary day definition. We quantified nursing-facility ambiguity by partial identification. We also fitted a clone-censor-weight emulation and sequential-trial corroboration. The analysis quantifies observable documentation among days supported by an executable clock-and-physiology window, not clinician-confirmed treatment opportunities. We hypothesized that the documentation gap would be measurable and that clone origins under an every-candidate-day documentation strategy would show more observed acute-system-free days than natural practice. Three patterns would indicate documentation-driven uncertainty. Broad care-intensity controls could match the primary association. High-gap stays could have fewer activity records. The finding could appear only in the most documented stratum. We present these estimates as exposure-definition sensitivities rather than effects of typical rehabilitation.

## Methods

### Design, data source, and reporting

This retrospective cohort and target-trial emulation used Medical Information
Mart for Intensive Care IV (MIMIC-IV) v3.1 [19]. MIMIC-IV is a deidentified single-center critical-care database. The eICU Collaborative Research Database
was not used because it lacks the longitudinal mortality and cross-hospital
readmission fields required to construct the 90-day outcome. MIMIC-III established the source-data architecture [20]. Reporting followed
Strengthening the Reporting of Observational Studies in Epidemiology
(STROBE), REporting of studies Conducted using Observational Routinely-collected
health Data for PharmacoEpidemiology (RECORD-PE), and the target-trial reporting
recommendations [21]. Data extensions followed RECORD and RECORD-PE reporting principles [22][23].

### Cohort and exclusions

The administrative frame comprised 31,119 adults aged at least 18 years with a first ICU stay of at least 48 hours who remained alive beyond the first 24 hours. After high-specificity clinical and long-term-immobility exclusions, 27,975 remained. The final TEAM-candidate cohort contained 5,363 stays, of whom 2,706 entered the record-complete primary analysis.

Structured exclusion proxies were separated into high-specificity and broad
definitions. Paraplegia/quadriplegia or wheelchair dependence represented
long-term activity limitation. Potential unstable fracture required a spinal
fracture with spinal-cord injury or unstable pelvic-ring disruption. Potential
active hemorrhage required a hemorrhage diagnosis plus first-day red-cell
transfusion or massive-transfusion coding. Herniation or ICP monitoring
represented severe intracranial hypertension, and extracorporeal membrane
oxygenation (ECMO) cannulation represented ECMO exposure. Broad diagnosis-only definitions were retained as sensitivity
analyses because diagnostic codes cannot establish instability, active bleeding,
or current intracranial pressure.

Record completeness was defined at the patient level. A stay entered the primary analysis when at least 40% of its algorithm-defined candidate ICU days contained a record in the primary 229321 Johns Hopkins Highest Level of Mobility (JH-HLM) channel. All 3699 candidate days from 2706 stays were evaluated with predefined independent structured mobility fields and PT/OT orders. The MIMIC-IV note module was unavailable, so free-text PT/OT session notes were not adjudicated.

### Locked TEAM 8-hour eligibility construct

The primary construct is an algorithm-defined TEAM-threshold candidate window plus an 8-hour clock-and-availability layer. It was designed to identify hours when structured physiology and time-of-day constraints permitted consideration of out-of-bed care; it was not a clinician-confirmed opportunity. Invasive mechanical ventilation was identified from procedure events; the first episode lasting at least four hours defined the ventilation anchor. Hours 0–3 after ventilation start were excluded, and eligibility was evaluated through hour 71.

Eligible hours required heart rate ≤150, lactate ≤4 mmol/L and norepinephrine equivalent ≤0.2 mcg/kg/min. They also required FiO2 ≤0.60, PEEP ≤16 cmH2O, respiratory rate ≤45 and SpO2 ≥90. Norepinephrine could not rise rapidly above the six-hour reference when above 0.1 mcg/kg/min. Continuous components could be carried forward for at most
eight hours; absence of recent evidence failed. Norepinephrine equivalent was
calculated from overlapping input intervals using harmonized units. Absence of
an overlapping vasoactive interval denoted current recorded dose zero rather
than missingness. Hours also required clock time 08:00–16:59 and absence of
tracheostomy or neuromuscular blockade.

### ICU-day windows and the opportunity gradient

ICU days were complete 24-hour bins anchored at ICU entry. The primary day rule
required at least four consecutive eligible hours wholly contained within the
same bin. The one-hour rule was retained as an opportunity upper bound, and the
eight-hour rule as a stricter lower bound.

Every in-stay consecutive four-hour window was classified as same-bin or
cross-bin. Because 4,424/29,581 windows (14.96%) crossed an ICU-bin boundary, the prespecified >10% rule activated S2c. S2c assigns a cross-bin window to the ICU day containing its midpoint. S2c is reported alongside, not instead
of, the primary same-bin rule.

### Activity states, G1, and prespecified downgrade

Patient-days were classified as S0 (TEAM-ineligible), S1 (eligible, 229321
recorded, maximum JH-HLM 1–2), S2 (eligible and unrecorded), or S3 (eligible and
recorded JH-HLM ≥3). The primary exposure was the number of S1 days, termed missed rehabilitation opportunity (MRO)-days. MRO divided by eligible days was the secondary exposure.

The primary recording channel was 229321. The older 229319 channel was not
pooled with the exposure because it was nearly disjoint and absent after 2016.
It was reserved for S8, a channel-specific G1 audit among stays documented only
through 229319.

Final full-cohort G1 was 3,696/7,217 (51.21%), within the prespecified 40%–60% band. The locked downgrade therefore restricts the primary analysis to the record-complete subgroup: 2,706 stays, representing 50.46% of final TEAM-candidate stays and 8.70% of the administrative frame.

### Outcomes and interpretation boundaries

The primary outcome was days alive outside any observed in-system acute hospital from ICU entry through day 90. Death after the index ICU entry did not contribute subsequent alive days. A second, index-admission-only outcome counted alive days after leaving only the index hospital and ignored later in-system readmissions. Every clone origin occurred during an ICU stay, so days before a later origin necessarily contributed zero hospital-free days. We report weighted balance for origin order and ICU day and test an additional model adjusted for origin ICU day.

Because MIMIC-IV does not contain a complete nursing-facility timeline, the
nursing-inclusive outcome was represented by a recording-anchored envelope.
The upper bound equalled the observable acute-system outcome. The lower bound treated unknown alive days after SNF, rehabilitation or long-term care discharge as facility days. This continued until the next in-system admission, death or day 90. The interval and its width were
reported with the primary outcome.

The dual-outcome rule required both outcomes in the main table and abstract. Triggers were at least 10% of stays affected or at least one day removed. Both thresholds were
crossed: 22.51% of stays were affected, and later in-system admissions removed
a mean of 2.02 days. The primary outcome remained the observed acute-system measure.

### Covariates

Premorbid Barthel/ADL scores were not compulsory because structured fields do
not capture them. The main model included admission location and prior
hospitalizations in the six months before ICU entry. Admission location was
available in 2,669/2,706 final main-cohort stays; 35 patients were transferred
from a skilled nursing facility. Age, Charlson Comorbidity Index, admission
type, calendar era, care unit, and first-day Braden Activity were retained as
additional baseline descriptors; Braden Activity is a weak covariate and never
an exposure.

Residual confounding by unmeasured baseline function was quantified with a
continuous-outcome bias-factor contour rather than a risk-ratio E-value. A
narrative-derived functional phenotype was not included because its extraction
error could correlate with note length, care intensity and documentation
quality. Validated text phenotyping would require a separate double-annotation
measurement study and was outside the present structured-data estimand.

### Statistical analysis

The primary target-trial emulation compared a strategy in which every algorithm-defined candidate day was documented as out-of-bed care with natural practice. Candidate days served as clone origins. Strategy-A clones deviated when a candidate day lacked JH-HLM ≥3 documentation. Clone weights used adherence models and 1st/99th-percentile truncation. Weighted linear regression estimated the DAOOH90 difference with patient-clustered uncertainty. A two-part model decomposed the mean difference into the probability of a nonzero outcome and the conditional positive-day difference.

Primary inference used 1,000 patient-cluster bootstrap samples. In each replicate, stays were resampled with replacement; the adherence model was refitted; clone weights and truncation limits were regenerated; and the linear, two-part, and sequential models were refitted. The locked fixed-weight bootstrap was retained as a secondary sensitivity analysis. Prespecified sensitivity analyses included the S1 missing-state extremes, S2a/S2b/S2c opportunity gradients, record-density strata, alternative exposure fields, record-reliability-calibrated states and zero-inflation-appropriate outcome models. Diagnostic care-documentation comparisons and quantitative bias analysis tested residual confounding and exposure dilution. Target-trial and sustained-strategy methods guided clone construction [24][25]. Dynamic-regime and marginal-structural-model methods guided treatment weighting [26][27]. Inverse-probability weights followed established construction guidance [28]. Diagnostic comparators followed epidemiologic design principles [29]. Balance diagnostics and overlap weights informed support assessment [30][31]. Quantitative bias analysis followed recommended practice [32].

Post hoc robustness analyses addressed time-varying confounding and broader
care intensity without changing the locked primary analysis. We built ICU-day
RASS, GCS, MAP, lactate, norepinephrine, FiO2, PEEP and documentation-intensity
measures from the hourly bins. Narrow adherence models added only the preceding
ICU day's RASS, with or without preceding-day documentation intensity and
weekend status; a broader clinical-plus-documentation model was retained as a
positivity stress test. Care-intensity diagnostic models additionally adjusted
the outcome model for total turning records and oral-care documentation days.
Earlier (2008–2013) and later (2014–2022) calendar eras were analyzed separately
for within-database temporal consistency. These analyses are labeled post hoc and provide within-database consistency checks.

Two further post hoc analyses addressed support and selection. The alternative strategy allowed at most one consecutive algorithm-defined candidate ICU day without documented JH-HLM ≥3. Two failures censored a clone. Success immediately after failure contributed inverse-probability weight. This is a different, more permissive strategy than the primary every-candidate-day rule. A logistic model among all 5,363 TEAM-candidate stays estimated selection into the 2,706-stay main cohort. Predictors included demographic, admission, unit, era and candidate-day-count variables. Clinical proxies included prior hospitalizations, Charlson index, Braden Activity and surgical status. Stabilized, 1st/99th-percentile-truncated selection weights were multiplied by clone weights to standardize toward the full TEAM-candidate population. This standardization cannot recover unmeasured documentation processes.

### Ethics and data availability

MIMIC-IV v3.1 is a deidentified database released under a credentialed
PhysioNet data-use agreement. This secondary analysis used no prospective
recruitment, biological sampling or patient contact. No individual-level data
can be shared by the authors; analytic code, aggregate outputs and the locked
analysis rules accompany the submission. Author- and institution-specific
submission metadata are provided separately.

## Results

The main-analysis cohort included 2,706 stays and 3,699 algorithm-defined candidate days (Figure 2A; Table 1). Of these days, 3,336 were S1, three were S2 and 360 were S3. Daily state composition is shown in Figures 2B and 3A. MRO-days had a mean of 1.23 (SD 0.70), median of one day (IQR 1–2), and 9.83% of stays had zero MRO-days (Figure 3B; Table 1). Mean DAOOH90 was 53.17 days under the observed acute-system outcome and 55.35 days under the index-only outcome. Later in-system admissions affected 22.51% of stays and removed a mean of 2.02 days; the nursing-envelope width had a mean of 25.49 days.

Full-cohort G1 was 51.21%. Alternative G1 values were 51.00% for one hour, 56.31% for eight hours and 51.01% for S2c. The 40%–60% band was stable across definitions. Within the record-complete subgroup, 2,703/2,706 stays had 80%–100% eligible-day documentation. Documentation density was too concentrated in this range for a stable lower-density stratum. In the full structured validation of all 3,699 candidate days, 462/3,336 S1 days (13.8%; cluster bootstrap 95% CI 12.6%–15.1%) had a same-day direct structured marker: Sitting, an out-of-bed/transfer/standing/walking RN goal, or an ambulatory aid. Composite support from those markers, broader non-bed-rest gait/transfer function, or cumulative PT/OT order history was present in 1,458/3,336 (43.7%; 41.7%–45.6%). Corresponding S3 proportions were 297/360 (82.5%) and 333/360 (92.5%); the risk ratios versus S1 were 5.96 (5.40–6.59) and 2.12 (2.01–2.23). The three S2 days yielded no precise estimate. Removing 462 S1 days with discordant direct-marker status reduced the historical MRO count from 3,336 to 2,874 days (90.2% to 77.7%); removing all S1 days with the broader mobility/function marker gave 72.2%. PT/OT order history was cumulative and did not establish that an order remained active on the sampled day.

Primary origin-day inverse-probability weighting yielded 13.05 DAOOH90 days (full two-stage bootstrap 95% CI 8.25–16.50). Raw Strategy-A weights had median 6.26, 95th percentile 37.53, and maximum 100.00; truncation affected 8/341 clones (2.35%) and yielded an effective sample size of 157.8. The comparison was every-candidate-day documentation versus natural practice. The two-part standardized difference was 13.50 days (8.66–16.92); its components were 7.16 days from nonzero status (4.13–9.29) and 6.34 days from conditional intensity (3.42–8.49). Maximum absolute weighted covariate imbalance was SMD 0.12. Weighted origin-order SMD was 0.04 and ICU-day SMD was 0.13. Person-time-weighted sequential corroboration gave standardized risks of 91.11% (85.93–95.05) versus 79.77% (77.68–82.24). The risk difference was 11.33 percentage points (6.65–14.83), and the risk ratio was 1.14 (1.08–1.18).

Alternative weighted linear differences were 15.38 days for S2a, 8.06 for S2b, 14.54 for S2c and 10.59 for S6 (Table 3; Figures 4A and 4B). S2b had few surviving clones and rank deficiency, so its estimate provides low-support diagnostic evidence. MRO support comprised 266, 1,689, 606 and 145 stays at 0, 1, 2 and ≥3 days. One MRO-day differed from zero by −8.77 days (95% CI −11.92 to −5.63). Two days differed by −12.51 days (−16.38 to −8.64), and ≥3 days by −19.35 days (−25.05 to −13.66). The discrete support did not identify a stable flexible
spline. In the continuous-outcome contour, eliminating the core 13.05-day
estimate would require a 20-percentage-point unmeasured baseline-function
imbalance accompanied by a 65.25-day function–outcome difference.

Mean primary-channel records per eligible day were 10.73, 10.45, 10.26 and 10.09 at 0, 1, 2 and ≥3 MRO-days. The Spearman correlation between MRO-days and record density was −0.09 (P<0.001).

In diagnostic care-documentation analyses, missed oral care was not associated with DAOOH90 (1.32 days, 95% CI −2.44 to 5.08). Missed turning showed an unexpected inverse association (−3.05 days, 95% CI −4.02 to −2.07). These variables are documentation diagnostics, not validated negative-control outcomes, because both can affect clinical outcomes and vary with illness severity and care intensity (Table 3; Figure 6A). The scenario simulation used a true effect of three days per missed opportunity. At 20%, 40% and 60% dilution, median observed coefficients were 2.25, 1.86 and 1.58 days (Figure 6B).

The prior-day sedation model gave 13.18 days (95% CI 9.35–17.02; effective Strategy-A n = 140.5). The sedation-documentation model gave 13.02 days (9.14–16.90; effective n = 139.3). The broader clinical-plus-documentation stress test failed positivity (effective n = 11.6) and was excluded from effect interpretation. Care-documentation adjustment reduced the estimate from 13.05 to 7.38 days (95% CI 3.65–11.12). Adjustment only for missed turning and oral care gave 12.14 days (8.30–15.98). A post hoc model additionally adjusted for origin ICU day and yielded 13.53 days (model-clustered 95% CI 9.86–17.20). Calendar-era estimates were 10.66 days (3.45–17.87) in 2008–2013 and 12.94 days (8.93–16.95) in 2014–2022. The earlier stratum had 44 surviving Strategy-A clones (Table 3; Figure 5).

The one-day grace strategy increased support and reduced the estimated difference. The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules (Table 3; Figures 4A and 4B). Effective sample rose from 157.8 to 1,044.8. The difference fell to 2.01 days (bootstrap 95% CI 0.64–3.32). Truncated selection weights were used to standardize the strict result toward 5,363 TEAM-candidate stays. The estimate was 13.57 days (95% CI 8.96–18.19), with combined effective Strategy-A n = 68.0. The selection sensitivity produced a positive strict estimate. Effective support remained too low for precise selection adjustment.

## Discussion

Among algorithm-defined TEAM-threshold candidate days in patients with sufficient documentation, 3,336/3,699 (90.2%) were recorded at bed level. The main analysis selected patients with a high documentation density. The target-trial emulation yielded a 13.05-day difference in observed acute-system-free days under the strict every-candidate-day documentation strategy, with limited effective support. Allowing one grace day between successful out-of-bed records increased effective support more than sixfold and reduced the difference to 2.01 days. Direction was generally consistent across exposure definitions, but magnitude depended strongly on policy and documentation. The estimate does not measure the effect of typical rehabilitation practice.

The exposure captures both documentation and care processes; it does not measure delivered rehabilitation. S1 requires a recorded JH-HLM of 1–2; S2 unrecorded days were kept outside the primary numerator and became a separate state. Because the G1 gate was 51.21%, the main analysis selected the record-complete half of TEAM-candidate stays. This selection limits transportability: 2,703/2,706 main-subgroup stays had 80%–100% candidate-day documentation. Furthermore, an algorithm-defined candidate day was not a clinician-confirmed opportunity. Structured validation supported discriminant validity between S1 and S3 states, but 13.8% of S1 days had a direct structured out-of-bed marker based on Sitting, an out-of-bed/transfer/standing/walking RN goal, or an ambulatory aid, and 19.9% had the broader gait/transfer marker. Removing those discordant days lowered the observed MRO proportion from 90.2% to 77.7% for the direct definition and 72.2% for the broader definition. Free-text PT/OT session notes, goals of care, patient refusal, safety restrictions and contemporaneous staffing remained unavailable. The estimate therefore describes documented care within a structured proxy population. Delivered-dose target trials estimate a different estimand [17]. Case mix, staffing and documentation practice can alter this exposure. Critical illness myopathy and postextubation dysphagia illustrate how illness severity can shape later function [33][34].

The nursing-facility envelope remained wide, with a mean width of 25.49 days. DAOOH90 in the primary measure therefore represents days outside the observed acute system, not days at home. A nursing-inclusive DAOOH90 is not point identified in MIMIC-IV. The acute-system outcome remains the primary estimand, and future linked data are needed to narrow the interval. Both observed and index-only outcomes met the dual-reporting threshold and are reported together.

Admission location, recent hospitalization, Charlson comorbidity, Braden Activity and severity measurements partly capture premorbid function and residual confounding. The bias-factor contour shows that very large unmeasured functional differences would be required to explain away the entire core estimate. Confounding remains possible. The diagnostic care-documentation comparisons were mixed: oral care behaved neutrally, while turning showed an inverse association, likely reflecting observation opportunity, illness trajectory or care-intensity coupling. Those results caution against a mechanistic reading of the primary estimate. Narrow post hoc models that added prior-day sedation and activity-documentation intensity reproduced the primary estimate (13.18 and 13.02 days). Adjustment for broader non-rehabilitation care documentation attenuated it to 7.38 days but did not eliminate it, indicating that part of the primary association tracks overall care or documentation intensity. The magnitude therefore depends on the covariate set. The 7.38-day estimate is the more conservative care-intensity-adjusted sensitivity. The grace-period analysis showed greater sensitivity to specification. A clinically more sustainable strategy had stronger support and an estimated difference of about two days. The main consistent finding was the large documented opportunity gap. The data do not support a general 13-day benefit for typical rehabilitation practice. Implementation also matters: the strict policy would require rehabilitation or trained nursing staff, equipment, weekend coverage, and protected time on every candidate day. The manuscript does not model staffing, costs, adverse events, or distributional consequences; the strict estimate is therefore a demanding methodological benchmark, not an immediately implementable service specification.

The small record-density gradient across MRO categories made large differences in total activity-record volume an unlikely sole explanation. Record count measures documentation volume rather than documentation accuracy.

The association is compatible with several pathways: missed out-of-bed activity
may track immobility-related weakness, delirium or delayed discharge planning,
each of which could reduce later days outside hospital. These pathways remain hypotheses because the study did not measure the mediators and care intensity can affect each pathway. These findings identify a measurement and trial-design target. Delirium management and ICU-acquired weakness are established rehabilitation targets [35][36]. ICU-acquired weakness and early-intervention reviews support these research priorities [37][38]. ICUs can count executable work windows
that close without documented out-of-bed care, and future trials can use the
observed uncertainty and strategy contrast when sampling opportunities and
estimating power.

The study is single-center. eICU lacks the longitudinal mortality and cross-hospital readmission fields required for external validation.
We assessed care-unit and calendar-era consistency instead. Clinical exclusions
also used structured proxies; high specificity was prioritized, with broad
diagnosis-only definitions retained as sensitivity bounds. Care-unit and era comparisons measure within-database consistency. Independent external validation remains future work. Practice surveys show variation in sedation, mobilization and rehabilitation delivery [39][40]. The Pro-Motion trial and early walking programs tested protocolized mobilization [41][42]. Systematic reviews of mobilization guidelines synthesized implementation recommendations [43]. Qualitative research identified modifiable barriers and facilitators [44]. Cochrane reviews emphasize survivorship outcomes [45]. Eligibility studies and dose syntheses support separate consideration of eligible opportunities and delivered dose [2][1].

## Limitations

This was a single-center retrospective EHR study. Structured Barthel/ADL fields were unavailable, and narrative phenotyping could track note length and care intensity. Structured independent-field validation covered all 3,699 candidate days, but free-text PT/OT session notes were unavailable because the MIMIC-IV note module was not installed. Consequently, actual delivered sessions and positive predictive value against clinician adjudication could not be quantified. The construct did not encode patient refusal, goals of care, contemporaneous staffing, or safety restrictions. Admission location, prior hospitalization, Charlson and Braden proxies were available. Residual confounding was quantified with the bias-factor contour. Out-of-hospital readmission and nursing-facility days were incompletely observed, motivating the nursing envelope and dual DAOOH reporting. Diagnosis-code exclusions cannot perfectly identify unstable fractures, active bleeding or uncontrolled intracranial pressure. EHR underdocumentation may be related to care intensity and patient acuity, and the record-complete restriction further limits generalization. Although measurable baseline imbalances were small after weighting, residual confounding, selection, and the low effective Strategy-A sample size remained material. Origin order was well balanced (SMD 0.04), while ICU-day imbalance was 0.13; adjustment for origin ICU day produced a similar estimate. First-day SOFA cardiovascular grading approximated any vasoactive infusion as score 3. The nursing envelope quantifies, rather than removes, incomplete post-discharge facility observation. The time-varying sensitivity used preceding-day covariates and median-filled missing values and did not capture all care-process dynamics. The broader clinical-plus-documentation model failed positivity support. Few Strategy-A clones survived in the early calendar-era stratum. The one-day grace strategy addresses a different policy question. Selection weights retained the strict point estimate but had low support. Finally, the every-candidate-day policy is resource intensive; feasibility, costs, harms, and equity were not modelled.

## Conclusions

Within algorithm-defined TEAM-threshold candidate windows, most candidate days in the documented subgroup had bed-level records. The stable finding was therefore a large documentation gap. Its association with acute-system-free days depended strongly on strategy intensity and documentation: the every-candidate-day strategy differed by 13.05 days but had limited effective support, a one-day grace strategy differed by 2.01 days, and broader care-documentation adjustment yielded 7.38 days. The data do not support a general 13-day benefit from typical rehabilitation or establish delivered-care effects. Structured validation supported discrimination between S1 and S3 but also revealed discordant direct structured out-of-bed markers on 13.8% of S1 days; after removing those days, the observed MRO proportion was 77.7% rather than 90.2%. Prospective work should include clinician-adjudicated free-text validation, integrate explicit work windows and reliable documentation, evaluate implementation feasibility, and use an outcome that distinguishes acute-system use from days at home.

## Declarations

### Data availability

Non-sensitive aggregate results, figure source data, and a reproduction guide are publicly available at https://github.com/huxin999/mismeasured-opportunity-icu. Credentialed patient-level MIMIC-IV records are not redistributed.

### Code availability

The analysis code, R figure-generation scripts, tests, configuration, audit scripts, and aggregate results are publicly available at https://github.com/huxin999/mismeasured-opportunity-icu.

### Ethics approval and consent to participate

MIMIC-IV records are distributed by PhysioNet under credentialed data-use agreements. This secondary analysis used de-identified records and involved no new intervention or patient contact.

### Authors' contributions

Author-specific CRediT contributions are provided on the title page after author confirmation.

### Funding

Funding information and the funder role are provided on the title page after author confirmation.

### Declaration of generative AI and AI-assisted technologies in the writing process

During this work, the authors used OpenAI Codex to support code development, analysis documentation, language editing, and reference consistency checks. No patient-level records were provided to the AI service. The authors reviewed and edited all output and take full responsibility for the publication.

### Consent for publication

Not applicable.

### Clinical trial number

Not applicable.

### Competing interests

Author-specific competing-interest disclosures are provided before submission.

### Acknowledgements

The author thanks the MIT Laboratory for Computational Physiology and the PhysioNet team for maintaining and distributing MIMIC-IV. No endorsement by the data providers is implied.

## Tables

**Table 1. Baseline characteristics of the 2,706-stay record-complete main cohort by bed-level documentation category.**

| Characteristic | Overall (n = 2,706) | MRO 0 days (n = 266) | MRO 1 day (n = 1,689) | MRO ≥2 days (n = 751) |
|---|---:|---:|---:|---:|
| Age, years | 63.60 (16.20) | 65.50 (14.00) | 63.20 (16.70) | 63.70 (15.70) |
| Male sex | 1,616 (59.70) | 157 (59.00) | 999 (59.10) | 460 (61.30) |
| Transfer from SNF | 35 (1.30) | 3 (1.10) | 22 (1.30) | 10 (1.30) |
| Prior hospitalizations in 6 months | 0.20 (0.70) | 0.20 (0.60) | 0.20 (0.70) | 0.20 (0.60) |
| Charlson Comorbidity Index | 6.00 (4.00–8.00) | 5.00 (4.00–7.00) | 5.00 (4.00–8.00) | 6.00 (4.00–8.00) |
| Braden Activity | 2.00 (1.00–2.00) | 2.00 (1.00–2.00) | 2.00 (1.00–2.00) | 2.00 (1.00–2.00) |
| SOFA total | 10.50 (3.50) | 10.10 (3.00) | 10.30 (3.40) | 11.20 (3.50) |
| RASS minimum | −4.00 (−5.00 to −3.00) | −4.00 (−5.00 to −3.00) | −4.00 (−5.00 to −3.00) | −4.00 (−5.00 to −3.00) |
| Lactate maximum | 2.90 (1.80–4.90) | 3.10 (2.00–4.70) | 2.80 (1.70–4.70) | 3.20 (1.90–5.30) |
| Vasoactive infusion | 1,772 (65.50) | 189 (71.10) | 1,065 (63.10) | 518 (69.00) |
| Invasive ventilation on day 1 | 2,473 (91.40) | 248 (93.20) | 1,547 (91.60) | 678 (90.30) |

Note: Values are mean (SD), median (IQR), or n (%). MRO is the historical abbreviation for a bed-level documented candidate day, defined as an algorithm-defined candidate day with a JH-HLM 1–2 record. SNF denotes skilled nursing facility. Maximum absolute standardized mean difference after weighting was 0.12.

**Table 2. Outcome descriptions and primary target-trial estimates.**

| Domain | Estimate | 95% CI | Interpretation |
|---|---:|---:|---|
| Acute-system DAOOH90, descriptive | 53.17 days | Not calculated | Primary observed outcome |
| Index-admission-only DAOOH90 | 55.35 days | Not calculated | Ignores later in-system admissions |
| Stays affected by later in-system admission | 22.51% | Not calculated | D06 trigger met |
| Mean days removed by later admission | 2.02 days | Not calculated | D06 trigger met |
| CCW weighted linear strategy difference | 13.05 days | 8.25–16.50 | Primary full two-stage bootstrap association |
| Fixed-weight bootstrap sensitivity | 13.05 days | 8.41–16.46 | Locked analysis; adherence weights held fixed |
| Two-part standardized difference | 13.50 days | 8.66–16.92 | Model corroboration |
| Nonzero-outcome prevalence component | 7.16 days | 4.13–9.29 | Two-part decomposition |
| Conditional positive-day intensity component | 6.34 days | 3.42–8.49 | Two-part decomposition |
| Sequential standardized risk, strict strategy | 91.11% | 85.93–95.05 | Any positive DAOOH90 |
| Sequential standardized risk, natural practice | 79.77% | 77.68–82.24 | Any positive DAOOH90 |
| Sequential risk difference | 11.33 percentage points | 6.65–14.83 | Person-time weighted |
| Sequential risk ratio | 1.14 | 1.08–1.18 | Person-time weighted |

Note: Positive day differences favor the every-candidate-day documentation strategy. Primary confidence intervals use the full two-stage stay-cluster bootstrap that refits adherence and weight models. The fixed-weight interval is retained as a secondary sensitivity analysis.

**Table 3. Exposure-definition, diagnostic and post hoc robustness analyses.**

| Domain and analysis | Estimate | 95% CI | Reporting qualification |
|---|---:|---:|---|
| S2a: one eligible hour | 15.38 days | 12.27–18.49 | Opportunity upper bound |
| S2b: eight consecutive eligible hours | 8.06 days | 1.71–14.41 | Sparse clones |
| S2c: cross-bin midpoint rule | 14.54 days | 11.11–17.97 | Cross-bin definition |
| S6: JH-HLM 3, 4, 7 and 8 only | 10.59 days | 6.50–14.69 | Reliability calibration |
| Missed turning-days negative control | −3.05 days | −4.02 to −2.07 | Inverse direction |
| Missed oral-care negative control | 1.32 days | −2.44 to 5.08 | Null association |
| One MRO-day versus zero | −8.77 days | −11.92 to −5.63 | Categorical support |
| Two MRO-days versus zero | −12.51 days | −16.38 to −8.64 | Categorical support |
| Three or more MRO-days versus zero | −19.35 days | −25.05 to −13.66 | Limited spline support |
| Nursing-facility envelope width | 25.49 days | Not calculated | Partial identification |
| Prior-day sedation model | 13.18 days | 9.35–17.02 | Different covariate set |
| Sedation and documentation model | 13.02 days | 9.14–16.90 | Different covariate set |
| Care-documentation-adjusted estimate | 7.38 days | 3.65–11.12 | Post-baseline diagnostic |
| Missed-care-adjusted estimate | 12.14 days | 8.30–15.98 | Post-baseline diagnostic |
| Earlier calendar eras, 2008–2013 | 10.66 days | 3.45–17.87 | Within-database consistency |
| Later calendar eras, 2014–2022 | 12.94 days | 8.93–16.95 | Within-database consistency |
| Selection standardized toward all TEAM-candidate stays | 13.57 days | 8.96–18.19 | Low combined support |
| One-day grace strategy | 2.01 days | 0.64–3.32 | Different policy estimand |
| Origin ICU-day adjusted strict strategy | 13.53 days | 9.86–17.20 | Post hoc timing sensitivity |

Note: Rows after the primary definition are sensitivity or diagnostic analyses and are not interchangeable effect estimates. Missed turning and oral care are care-documentation comparators rather than validated negative-control outcomes.

## Figures

![Figure 1](figures/figure1_technical_roadmap.png)

Figure 1. Technical roadmap. The workflow links cohort construction, four-state candidate-day measurement, full structured validation, outcome construction, full two-stage bootstrap inference, and the calibrated interpretation boundary.

Interpretation: The sequence separates algorithm-defined candidate documentation, independent structured corroboration, policy-dependent associations, and the limits of delivered-care inference.

![Figure 2](figures/figure2_funnel_and_area.png)

Figure 2. Cohort funnel and candidate-day documentation trajectory. Panel A is a funnel of the four cohort stages. Panel B is a stacked area chart of S0–S3 composition across ICU days 1–7.

Interpretation: Cohort eligibility narrowed from 31,119 administrative-frame stays to 2,706 record-complete stays. Daily bed-level documentation remained the dominant state within algorithm-defined candidate windows.

![Figure 3](figures/figure3_heatmap_and_mro_distribution.png)

Figure 3. Daily documentation-state heatmap and MRO distribution. Panel A displays row-normalized daily state percentages. Panel B displays the number of stays at 0, 1, 2, and at least 3 MRO-days.

Interpretation: S1 dominated the early candidate window, whereas S3 became uncommon after the early ICU days. Most stays accumulated one or two MRO-days.

![Figure 4](figures/figure4_lollipop_and_bubbles.png)

Figure 4. Estimate uncertainty, effective support, and full structured validation. Panel A shows primary and policy-sensitivity estimates with 95% intervals; strict and two-part intervals use the full two-stage bootstrap. Panel B relates estimates to effective Strategy-A sample size. Panel C compares S1 and S3 candidate days on the direct structured marker, the broader mobility/function marker, and cumulative PT/OT-order support.

Interpretation: The strict strategy had limited effective support and a policy-dependent association. The grace strategy increased support to 1,044.8 and attenuated the estimate to 2.01 days. Structured markers were markedly more frequent in S3 than S1 days, while 13.8% of S1 days still carried a direct structured out-of-bed marker.

![Figure 5](figures/figure5_robustness_dumbbell.png)

**Figure 5. Robustness dumbbell plot.** Each row shows an estimate and 95% interval across adherence, care-process, selection, and calendar-era analyses. The dashed line marks the primary estimate.

Interpretation: Narrow time-varying models reproduced the strict estimate. Care-documentation adjustment produced 7.38 days, and the one-day grace strategy produced 2.01 days.

![Figure 6](figures/figure6_negative_controls_and_dilution.png)

Figure 6. Diagnostic care-documentation comparisons and dilution simulation. Panel A is a diverging bar chart for missed turning and oral care; horizontal lines and caps show 95% confidence intervals. Panel B is an area chart of observed coefficients under 0%, 20%, 40%, and 60% dilution.

Interpretation: Missed turning showed an inverse association. These comparators should not be interpreted as causal negative-control outcomes. Increasing unrecorded opportunity fractions produced progressive attenuation.

## References

1. Zhou H, Li S, Tu T, Yang X, Quan M, Shang Z, et al. Dose reporting and dose-stratified effects of early mobilization in mechanically ventilated adult ICU patients: a systematic review and meta-analysis. Frontiers in Medicine. 2026;13:1920374. https://doi.org/10.3389/fmed.2026.1920374

2. Patel BK, Chhikara K, Jain S, Wolfe K, Hochberg CH, Barker AK, et al. Eligibility for Early Mobilization in Mechanically Ventilated Adults: A Multicenter Study. Annals of the American Thoracic Society. 2026;:aaoag326. https://doi.org/10.1093/annalsats/aaoag326

3. Schweickert WD, Pohlman MC, Pohlman AS, Nigos C, Pawlik AJ, Esbrook CL, et al. Early physical and occupational therapy in mechanically ventilated, critically ill patients: a randomised controlled trial. Lancet. 2009;373(9678):1874-82. https://doi.org/10.1016/S0140-6736(09)60658-9

4. Hodgson CL, Bailey M, Bellomo R, Brickell K, Broadley T, Buhr H, et al. Early Active Mobilization during Mechanical Ventilation in the ICU. The New England journal of medicine. 2022;387(19):1747-1758. https://doi.org/10.1056/NEJMoa2209083

5. Devlin JW, Skrobik Y, Gélinas C, Needham DM, Slooter AJC, Pandharipande PP, et al. Clinical Practice Guidelines for the Prevention and Management of Pain, Agitation/Sedation, Delirium, Immobility, and Sleep Disruption in Adult Patients in the ICU. Critical care medicine. 2018;46(9):e825-e873. https://doi.org/10.1097/CCM.0000000000003299

6. Tipping CJ, Harrold M, Holland A, Romero L, Nisbet T, Hodgson CL. The effects of active mobilisation and rehabilitation in ICU on mortality and function: a systematic review. Intensive care medicine. 2017;43(2):171-183. https://doi.org/10.1007/s00134-016-4612-0

7. Stiller K. Physiotherapy in intensive care: an updated systematic review. Chest. 2013;144(3):825-847. https://doi.org/10.1378/chest.12-2930

8. Nydahl P, Sricharoenchai T, Chandra S, Kundt FS, Huang M, Fischill M, et al. Safety of Patient Mobilization and Rehabilitation in the Intensive Care Unit. Systematic Review with Meta-Analysis. Annals of the American Thoracic Society. 2017;14(5):766-777. https://doi.org/10.1513/AnnalsATS.201611-843SR

9. Myles PS, Shulman MA, Heritier S, Wallace S, McIlroy DR, McCluskey S, et al. Validation of days at home as an outcome measure after surgery: a prospective cohort study in Australia. BMJ Open. 2017;7(8):e015828. https://doi.org/10.1136/bmjopen-2017-015828

10. Ribeiro T, Malhotra AK, Bondzi-Simpson A, Eskander A, Ahmadi N, Wright FC, et al. Days at home after surgery as a perioperative outcome: scoping review and recommendations for use in health services research. British Journal of Surgery. 2024;111(12):znae278. https://doi.org/10.1093/bjs/znae278

11. Reilly JR, Myles PS, Wong D, Heritier SR, Brown WA, Richards T, et al. Hospital costs and factors associated with days alive and at home after surgery (DAH30). Medical Journal of Australia. 2022;217(6):311-317. https://doi.org/10.5694/mja2.51658

12. Brown A, Boyle L, McArthur C, Sidebotham D, Campbell D. Evaluation of days alive out of hospital as an outcome after intensive care admission: a national retrospective cohort study. Critical Care. 2026;30(1):155. https://doi.org/10.1186/s13054-026-05846-9

13. Taran S, Coiffard B, Huszti E, Li Q, Chu L, Thomas C, et al. Association of Days Alive and at Home at Day 90 After Intensive Care Unit Admission With Long-term Survival and Functional Status Among Mechanically Ventilated Patients. JAMA Network Open. 2023;6(3):e233265. https://doi.org/10.1001/jamanetworkopen.2023.3265

14. Puthucheary ZA, Rawal J, McPhail M, Connolly B, Ratnayake G, Chan P, et al. Acute skeletal muscle wasting in critical illness. JAMA. 2013;310(15):1591-600. https://doi.org/10.1001/jama.2013.278481

15. Herridge MS, Tansey CM, Matté A, Tomlinson G, Diaz-Granados N, Cooper A, et al. Functional disability 5 years after acute respiratory distress syndrome. The New England journal of medicine. 2011;364(14):1293-304. https://doi.org/10.1056/NEJMoa1011802

16. Fazio S, Doroy A, Da Marto N, Taylor S, Anderson N, Young HM, et al. Quantifying Mobility in the ICU: Comparison of Electronic Health Record Documentation and Accelerometer-Based Sensors to Clinician-Annotated Video. Critical Care Explorations. 2020;2(4):e0091. https://doi.org/10.1097/CCE.0000000000000091

17. Serpa Neto A, Bailey M, Seller D, Agli A, Bellomo R, Brickell K, et al. Impact of mobilization dose on outcome of critically ill patients receiving mechanical ventilation-a target trial emulation using data from the TEAM trial. American Journal of Respiratory and Critical Care Medicine. 2026;212(3):500-510. https://doi.org/10.1093/ajrccm/aamaf109

18. Hodgson CL, Stiller K, Needham DM, Tipping CJ, Harrold M, Baldwin CE, et al. Expert consensus and recommendations on safety criteria for active mobilization of mechanically ventilated critically ill adults. Critical care. 2014;18(6):658. https://doi.org/10.1186/s13054-014-0658-y

19. Johnson AEW, Bulgarelli L, Shen L, Gayles A, Shammout A, Horng S, et al. MIMIC-IV, a freely accessible electronic health record dataset. Scientific data. 2023;10(1):1. https://doi.org/10.1038/s41597-022-01899-x

20. Johnson AE, Pollard TJ, Shen L, Lehman LW, Feng M, Ghassemi M, et al. MIMIC-III, a freely accessible critical care database. Scientific data. 2016;3:160035. https://doi.org/10.1038/sdata.2016.35

21. von Elm E, Altman DG, Egger M, Pocock SJ, Gøtzsche PC, Vandenbroucke JP. The Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) statement: guidelines for reporting observational studies. Annals of internal medicine. 2007;147(8):573-7. https://doi.org/10.7326/0003-4819-147-8-200710160-00010

22. Benchimol EI, Smeeth L, Guttmann A, Harron K, Moher D, Petersen I, et al. The REporting of studies Conducted using Observational Routinely-collected health Data (RECORD) statement. PLoS medicine. 2015;12(10):e1001885. https://doi.org/10.1371/journal.pmed.1001885

23. Langan SM, Schmidt SA, Wing K, Ehrenstein V, Nicholls SG, Filion KB, et al. The reporting of studies conducted using observational routinely collected health data statement for pharmacoepidemiology (RECORD-PE). BMJ (Clinical research ed.). 2018;363:k3532. https://doi.org/10.1136/bmj.k3532

24. Hernán MA, Robins JM. Using Big Data to Emulate a Target Trial When a Randomized Trial Is Not Available. American journal of epidemiology. 2016;183(8):758-64. https://doi.org/10.1093/aje/kwv254

25. Hernán MA, Sauer BC, Hernández-Díaz S, Platt R, Shrier I. Specifying a target trial prevents immortal time bias and other self-inflicted injuries in observational analyses. Journal of clinical epidemiology. 2016;79:70-75. https://doi.org/10.1016/j.jclinepi.2016.04.014

26. Cain LE, Robins JM, Lanoy E, Logan R, Costagliola D, Hernán MA. When to start treatment? A systematic approach to the comparison of dynamic regimes using observational data. The international journal of biostatistics. 2010;6(2):Article 18. https://doi.org/10.2202/1557-4679.1212

27. Robins JM, Hernán MA, Brumback B. Marginal structural models and causal inference in epidemiology. Epidemiology (Cambridge, Mass.). 2000;11(5):550-60. https://doi.org/10.1097/00001648-200009000-00011

28. Cole SR, Hernán MA. Constructing inverse probability weights for marginal structural models. American journal of epidemiology. 2008;168(6):656-64. https://doi.org/10.1093/aje/kwn164

29. Lipsitch M, Tchetgen Tchetgen E, Cohen T. Negative controls: a tool for detecting confounding and bias in observational studies. Epidemiology (Cambridge, Mass.). 2010;21(3):383-8. https://doi.org/10.1097/EDE.0b013e3181d61eeb

30. Austin PC. Balance diagnostics for comparing the distribution of baseline covariates between treatment groups in propensity-score matched samples. Statistics in medicine. 2009;28(25):3083-107. https://doi.org/10.1002/sim.3697

31. Li F, Thomas LE, Li F. Addressing Extreme Propensity Scores via the Overlap Weights. American journal of epidemiology. 2019;188(1):250-257. https://doi.org/10.1093/aje/kwy201

32. Lash TL, Fox MP, MacLehose RF, Maldonado G, McCandless LC, Greenland S. Good practices for quantitative bias analysis. International journal of epidemiology. 2014;43(6):1969-85. https://doi.org/10.1093/ije/dyu149

33. Bagnato S, Boccagni C, Marino G, Prestandrea C, D'Agostino T, Rubino F. Critical illness myopathy after COVID-19. International journal of infectious diseases : IJID : official publication of the International Society for Infectious Diseases. 2020;99:276-278. https://doi.org/10.1016/j.ijid.2020.07.072

34. Tanaka K, Watanabe K, Kashiwagi H. Association between postextubation dysphagia and physical function in survivors of critical illness: A retrospective study. Clinical nutrition ESPEN. 2022;47:147-151. https://doi.org/10.1016/j.clnesp.2021.12.031

35. Mart MF, Williams Roberson S, Salas B, Pandharipande PP, Ely EW. Prevention and Management of Delirium in the Intensive Care Unit. Seminars in respiratory and critical care medicine. 2021;42(1):112-126. https://doi.org/10.1055/s-0040-1710572

36. Anekwe DE, Biswas S, Bussières A, Spahija J. Early rehabilitation reduces the likelihood of developing intensive care unit-acquired weakness: a systematic review and meta-analysis. Physiotherapy. 2020;107:1-10. https://doi.org/10.1016/j.physio.2019.12.004

37. Jolley SE, Bunnell AE, Hough CL. ICU-Acquired Weakness. Chest. 2016;150(5):1129-1140. https://doi.org/10.1016/j.chest.2016.03.045

38. Doiron KA, Hoffmann TC, Beller EM. Early intervention (mobilization or active exercise) for critically ill adults in the intensive care unit. The Cochrane database of systematic reviews. 2018;3(3):CD010754. https://doi.org/10.1002/14651858.CD010754.pub2

39. Luz M, Brandão Barreto B, de Castro REV, Salluh J, Dal-Pizzol F, Araujo C, et al. Practices in sedation, analgesia, mobilization, delirium, and sleep deprivation in adult intensive care units (SAMDS-ICU): an international survey before and during the COVID-19 pandemic. Annals of intensive care. 2022;12(1):9. https://doi.org/10.1186/s13613-022-00985-y

40. Sibilla A, Nydahl P, Greco N, Mungo G, Ott N, Unger I, et al. Mobilization of Mechanically Ventilated Patients in Switzerland. Journal of intensive care medicine. 2020;35(1):55-62. https://doi.org/10.1177/0885066617728486

41. Nydahl P, Günther U, Diers A, Hesse S, Kerschensteiner C, Klarmann S, et al. PROtocol-based MObilizaTION on intensive care units: stepped-wedge, cluster-randomized pilot study (Pro-Motion). Nursing in critical care. 2020;25(6):368-375. https://doi.org/10.1111/nicc.12438

42. Perme C, Chandrashekar R. Early mobility and walking program for patients in intensive care units: creating a standard of care. American journal of critical care : an official publication, American Association of Critical-Care Nurses. 2009;18(3):212-21. https://doi.org/10.4037/ajcc2009598

43. Lang JK, Paykel MS, Haines KJ, Hodgson CL. Clinical Practice Guidelines for Early Mobilization in the ICU: A Systematic Review. Critical care medicine. 2020;48(11):e1121-e1128. https://doi.org/10.1097/CCM.0000000000004574

44. Barber EA, Everard T, Holland AE, Tipping C, Bradley SJ, Hodgson CL. Barriers and facilitators to early mobilisation in Intensive Care: a qualitative study. Australian critical care : official journal of the Confederation of Australian Critical Care Nurses. 2015;28(4):177-82; quiz 183. https://doi.org/10.1016/j.aucc.2014.11.001

45. Schofield-Robinson OJ, Lewis SR, Smith AF, McPeake J, Alderson P. Follow-up services for improving long-term outcomes in intensive care unit (ICU) survivors. The Cochrane database of systematic reviews. 2018;11(11):CD012701. https://doi.org/10.1002/14651858.CD012701.pub2
