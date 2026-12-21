"""Generate the CLINIC V2 Markdown from the current scientific manuscript."""

from __future__ import annotations

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "manuscript" / "CLINIC_V2"
SOURCE = ROOT / "manuscript" / "Mismeasured_Opportunity_Manuscript_v4_0.md"
REFH = OUT_DIR / "references_verified_pubmed.csv"
OUT = OUT_DIR / "CLINIC_Manuscript_V2.md"


DECLARATIONS = """## Declarations

### Data availability

Non-sensitive aggregate results and figure source data are included in the analysis package. A reproduction guide accompanies the code and aggregate outputs. Credentialed patient-level MIMIC-IV records are not redistributed.

### Code availability

The analysis code, tests, configuration, audit scripts, and aggregate results form a reproducible package. Repository deposition and the public link will be completed before journal submission.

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
"""


def reference_text(row: dict, number: int) -> str:
    authors = row["authors"].split("; ")
    if len(authors) > 6:
        author_text = ", ".join(authors[:6]) + ", et al"
    else:
        author_text = ", ".join(authors)
    year = row["date"][:4]
    journal = row["journal"].replace("(London, England)", "").strip()
    volume = row.get("volume", "")
    issue = row.get("issue", "")
    pages = row.get("pages", "")
    locator = volume
    if issue:
        locator += f"({issue})"
    if pages:
        locator += f":{pages}"
    return (
        f"{number}. {author_text}. {row['title']}. {journal}. "
        f"{year};{locator}. https://doi.org/{row['doi']}"
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    body = source.split("## Tables", 1)[0].rstrip()
    body = body.replace(
        "**Manuscript status:** v4.0 scientific manuscript with strategy-specification\n"
        "and selection analyses. The locked cohort, exposure and outcome definitions are\n"
        "unchanged. One-day grace-period, record-completeness standardization,\n"
        "time-varying adherence, care-intensity-adjusted and temporal-consistency\n"
        "analyses were added on December 20, 2026. Author identifiers, affiliation,\n"
        "CRediT, funding, competing-interest and institution-specific ethics wording are\n"
        "submission metadata supplied separately.\n\n",
        "",
    )
    # Map the ten v4 citations to their positions in the 45-reference V2 pool.
    mapping = {
        1: 37,
        2: 38,
        3: 39,
        4: 40,
        5: 41,
        6: 42,
        7: 43,
        8: 44,
        9: 45,
        10: 21,
    }

    def remap(match: re.Match) -> str:
        numbers = [mapping[int(value)] for value in match.group(1).split(",")]
        return "[" + ",".join(str(value) for value in numbers) + "]"

    body = re.sub(r"\[([0-9]+(?:,[0-9]+)*)\]", remap, body)
    insertions = [
        (
            "substantially changed the size of the potentially eligible population [37].",
            "substantially changed the size of the potentially eligible population [37]. "
            "The early randomized trial showed better discharge functional outcomes [1]. "
            "The TEAM trial found no significant survival benefit from early active "
            "mobilization [2]. Guidelines and systematic reviews describe heterogeneous "
            "evidence and incomplete dose reporting [3]. Safety criteria and "
            "implementation studies support structured mobilization under defined "
            "boundaries [4][7][8].",
        ),
        (
            "estimates were not statistically associated [42].",
            "estimates were not statistically associated [42]. Critical illness causes "
            "muscle wasting and long-term functional disability [5][6].",
        ),
        (
            "This distinction separates a feasible clinical action from a treatment dose.",
            "This distinction separates a feasible clinical action from a treatment dose. "
            "Structured mobility programs show that ward-based practice can be "
            "standardized [23].",
        ),
        (
            "readmission fields required to construct the 90-day outcome. Reporting followed",
            "readmission fields required to construct the 90-day outcome. MIMIC-III "
            "established the source-data architecture [22]. Reporting followed",
        ),
        (
            "recommendations.",
            "recommendations [18]. Data extensions followed RECORD and RECORD-PE "
            "reporting principles [19][20].",
        ),
        (
            "two-part and sequential models were refitted in each replicate.",
            "two-part and sequential models were refitted in each replicate. "
            "Target-trial and sustained-strategy methods guided clone construction "
            "[9][10]. Dynamic-regime and marginal-structural-model methods guided "
            "treatment weighting [11][12]. Inverse-probability weights followed "
            "established construction guidance [13]. Negative controls followed "
            "epidemiologic design principles [14]. Balance diagnostics and overlap "
            "weights informed support assessment [15][16]. Quantitative bias analysis "
            "followed recommended practice [17].",
        ),
        (
            "with case mix, staffing and documentation practice.",
            "with case mix, staffing and documentation practice. Critical illness myopathy "
            "and postextubation dysphagia illustrate how illness severity can shape later "
            "function [24][25].",
        ),
        (
            "a measurement and trial-design target:",
            "a measurement and trial-design target. Delirium management and "
            "ICU-acquired weakness are established rehabilitation targets [26][27]. "
            "ICU-acquired weakness and early-intervention reviews support these research "
            "priorities [34][35].",
        ),
        (
            "care units and calendar eras is descriptive and cannot replace external validation.",
            "care units and calendar eras is descriptive and cannot replace external validation. "
            "Practice surveys show variation in sedation, mobilization and "
            "rehabilitation delivery [28][29]. The Pro-Motion trial and early walking "
            "programs tested protocolized mobilization [30][31]. Systematic reviews of "
            "mobilization guidelines synthesized implementation recommendations [32]. "
            "Qualitative research identified modifiable barriers and facilitators [33]. "
            "Cochrane reviews emphasize survivorship outcomes [36]. Eligibility studies "
            "and dose syntheses support separate consideration of eligible opportunities "
            "and delivered dose [37][38].",
        ),
    ]
    for anchor, replacement in insertions:
        pattern = re.escape(anchor).replace(r"\ ", r"\s+")
        body, count = re.subn(
            pattern, lambda _match, value=replacement: value, body, count=1
        )
        if count != 1:
            raise RuntimeError(f"Missing insertion anchor: {anchor}")
    sentence_rewrites = [
        (
            "A 2026 systematic review of 31 randomized trials and 3,498 participants reported no statistically significant overall mortality difference (risk ratio 1.13, 95% CI 0.89–1.42), while medium-dose mobilization was associated with lower risk of intensive care unit (ICU)-acquired weakness and shorter ICU stay [38].",
            "A 2026 review included 31 randomized trials and 3,498 participants. Overall mortality did not differ (risk ratio 1.13, 95% CI 0.89–1.42). Medium-dose mobilization was associated with less ICU-acquired weakness and shorter ICU stay [38].",
        ),
        (
            "Eligibility itself is also a composite construct rather than a single clinical state: a multicenter study compared Chicago, Trial of Early Activity and Mobilization (TEAM), Green, and Yellow criteria and found that structural and continuous-eligibility requirements substantially changed the size of the potentially eligible population [37].",
            "Eligibility is a composite construct. A multicenter study compared Chicago, Trial of Early Activity and Mobilization (TEAM), Green, and Yellow criteria. Structural and continuous-eligibility rules substantially changed the potentially eligible population [37].",
        ),
        (
            "In mechanically ventilated patients, days alive and at home at day 90 (DAAH90) was associated with one-year mortality and longer term functional status, whereas conventional ventilator-free and ICU-free day estimates were not statistically associated [42].",
            "Days alive and at home at day 90 (DAAH90) was associated with one-year mortality and longer-term function [42]. Ventilator-free and ICU-free day estimates were not statistically associated.",
        ),
        (
            "In a video-validated ICU study, EHR documentation agreed well with observed turning, sitting out of bed, and ambulation, but agreement was poor for several other activities; documentation also underestimated events and did not consistently capture duration [44].",
            "A video-validated ICU study found good EHR agreement for turning, sitting out of bed, and ambulation. Agreement was poor for several other activities. Documentation also underestimated events and duration [44].",
        ),
        (
            "Previous target-trial analyses of mobilization dose have estimated the effect of delivered dose [45], whereas the relevant opportunity unit is an ICU day on which the patient could participate in out-of-bed care but was documented as remaining in bed.",
            "Previous target-trial analyses estimated the effect of delivered mobilization dose [45]. The opportunity unit here is an ICU day with capacity for out-of-bed care but documentation of bed-level activity.",
        ),
        (
            "We explicitly separate S0–S3 patient-day states, test whether the primary day definition changes measurement completeness, quantify nursing-facility ambiguity by partial identification, and fit a clone–censor–weight target-trial emulation with a sequential-trial corroboration analysis.",
            "We separated S0–S3 patient-day states and tested the primary day definition. We quantified nursing-facility ambiguity by partial identification. We also fitted a clone-censor-weight emulation and sequential-trial corroboration.",
        ),
        (
            "The objective is not to infer a benefit of an unmeasured treatment from an EHR non-record; it is to quantify how much observable underuse remains among days supported by an executable work window.",
            "The analysis quantifies observable underuse among days supported by an executable work window.",
        ),
        (
            "The design would be interpreted as showing documentation-driven uncertainty if broad care-intensity negative controls produced associations of the same magnitude as the primary result, high-gap stays had materially fewer activity records, or the finding appeared only in the most densely documented stratum.",
            "Three patterns would indicate documentation-driven uncertainty. Broad care-intensity controls could match the primary association. High-gap stays could have fewer activity records. The finding could appear only in the most documented stratum.",
        ),
        (
            "Each eligible hour required every TEAM component to pass: heart rate ≤150; lactate ≤4 mmol/L; norepinephrine equivalent ≤0.2 mcg/kg/min without a six-hour rapid-rise deviation; fraction of inspired oxygen (FiO2) ≤0.60; positive end-expiratory pressure (PEEP) ≤16 cmH2O; respiratory rate ≤45; and peripheral oxygen saturation (SpO2) ≥90.",
            "Eligible hours required heart rate ≤150, lactate ≤4 mmol/L and norepinephrine equivalent ≤0.2 mcg/kg/min. They also required FiO2 ≤0.60, PEEP ≤16 cmH2O, respiratory rate ≤45 and SpO2 ≥90. Norepinephrine could not rise rapidly above the six-hour reference when above 0.1 mcg/kg/min.",
        ),
        (
            "Because 4,424 of 29,581 windows (14.96%) crossed an ICU-bin boundary, the prespecified >10% criterion activated S2c, which assigns a cross-bin window to the ICU day containing its midpoint.",
            "Because 4,424/29,581 windows (14.96%) crossed an ICU-bin boundary, the prespecified >10% rule activated S2c. S2c assigns a cross-bin window to the ICU day containing its midpoint.",
        ),
        (
            "The lower bound treated every unknown alive day after a recorded skilled nursing facility (SNF), rehabilitation, or chronic/long-term acute-care discharge as a facility day until the next observed in-system acute admission, death, or day 90.",
            "The lower bound treated unknown alive days after SNF, rehabilitation or long-term care discharge as facility days. This continued until the next in-system admission, death or day 90.",
        ),
        (
            "The locked dual-outcome rule required both outcomes in the main table and abstract when at least 10% of stays were affected by later in-system admissions or the mean number of days removed was at least one day.",
            "The dual-outcome rule required both outcomes in the main table and abstract. Triggers were at least 10% of stays affected or at least one day removed.",
        ),
        (
            "Strategy-A clones deviated when an eligible day was not documented at JH-HLM ≥3 and were artificially censored; clone weights were estimated from adherence models and truncated at the 1st and 99th percentiles.",
            "Strategy-A clones deviated when an eligible day lacked JH-HLM ≥3 documentation. Clone weights used adherence models and 1st/99th-percentile truncation.",
        ),
        (
            "An alternative sustained strategy allowed at most one consecutive eligible ICU day without documented JH-HLM ≥3; two consecutive failures censored a clone, and observed success on a day immediately following failure contributed inverse-probability weight.",
            "The alternative strategy allowed at most one consecutive eligible ICU day without documented JH-HLM ≥3. Two failures censored a clone. Success immediately after failure contributed inverse-probability weight.",
        ),
        (
            "For record completeness, a logistic model among all 5,363 TEAM-eligible stays estimated selection into the 2,706-stay main cohort from age, sex, admission type and location, calendar era, care unit, eligible day count, prior hospitalizations, Charlson index, Braden Activity and surgical proxy.",
            "A logistic model among all 5,363 TEAM-eligible stays estimated selection into the 2,706-stay main cohort. Predictors included demographic, admission, unit, era and eligible-day-count variables. Clinical proxies included prior hospitalizations, Charlson index, Braden Activity and surgical status.",
        ),
        (
            "Alternative definitions gave G1 values of 51.00% for one hour, 56.31% for eight hours and 51.01% for the cross-bin midpoint rule, so the 40%–60% band was stable to the opportunity gradient.",
            "Alternative G1 values were 51.00% for one hour, 56.31% for eight hours and 51.01% for S2c. The 40%–60% band was stable across definitions.",
        ),
        (
            "In the primary target-trial emulation, origin-day inverse probability weights yielded a weighted linear difference of 13.05 DAOOH90 days (percentile bootstrap 95% CI 8.41–16.46) between the every-eligible-day and natural-practice strategies.",
            "Primary origin-day inverse-probability weighting yielded 13.05 DAOOH90 days (bootstrap 95% CI 8.41–16.46). The comparison was every-eligible-day versus natural practice.",
        ),
        (
            "The two-part standardized difference was 13.50 days, with 7.16 days from the probability of a nonzero outcome (95% CI 4.34–9.48) and 6.34 days from conditional intensity (3.50–8.49).",
            "The two-part standardized difference was 13.50 days. Components were 7.16 days from nonzero status (95% CI 4.34–9.48) and 6.34 days from conditional intensity (3.50–8.49).",
        ),
        (
            "Sequential-trial-style logistic corroboration with person-time weighting gave standardized risks of 91.11% versus 79.77%, a risk difference of 11.33 percentage points (95% CI 6.95–14.93) and a risk ratio of 1.14 (1.09–1.19).",
            "Person-time-weighted sequential corroboration gave standardized risks of 91.11% versus 79.77%. The risk difference was 11.33 percentage points (95% CI 6.95–14.93), and the risk ratio was 1.14 (1.09–1.19).",
        ),
        (
            "MRO support comprised 266, 1,689, 606 and 145 stays with 0, 1, 2 and at least 3 MRO-days; relative to zero MRO-days, adjusted differences were −8.77 days (95% CI −11.92 to −5.63) for one, −12.51 days (−16.38 to −8.64) for two and −19.35 days (−25.05 to −13.66) for at least three days.",
            "MRO support comprised 266, 1,689, 606 and 145 stays at 0, 1, 2 and ≥3 days. One MRO-day differed from zero by −8.77 days (95% CI −11.92 to −5.63). Two days differed by −12.51 days (−16.38 to −8.64), and ≥3 days by −19.35 days (−25.05 to −13.66).",
        ),
        (
            "Missed turning was associated in the unexpected negative direction (−3.05 days, 95% CI −4.02 to −2.07), indicating that care-intensity measures are not interchangeable and that the specificity assumption was not cleanly satisfied.",
            "Missed turning showed an unexpected inverse association (−3.05 days, 95% CI −4.02 to −2.07). Care-intensity measures did not behave as interchangeable controls.",
        ),
        (
            "In the prespecified scenario simulation with a true three-day effect per missed opportunity, 20%, 40% and 60% dilution reduced the median observed coefficients to 2.25, 1.86 and 1.58 days.",
            "The scenario simulation used a true effect of three days per missed opportunity. At 20%, 40% and 60% dilution, median observed coefficients were 2.25, 1.86 and 1.58 days.",
        ),
        (
            "In post hoc adherence models, adding prior-day sedation yielded 13.18 days (model-clustered 95% CI 9.35–17.02; effective Strategy-A n = 140.5), and adding prior-day documentation and weekend status yielded 13.02 days (9.14–16.90; effective n = 139.3).",
            "The prior-day sedation model gave 13.18 days (95% CI 9.35–17.02; effective Strategy-A n = 140.5). The sedation-documentation model gave 13.02 days (9.14–16.90; effective n = 139.3).",
        ),
        (
            "Additional adjustment for non-rehabilitation care documentation attenuated the estimate from 13.05 to 7.38 days (3.65–11.12), whereas adjustment only for missed turning and oral care yielded 12.14 days (8.30–15.98).",
            "Care-documentation adjustment reduced the estimate from 13.05 to 7.38 days (95% CI 3.65–11.12). Adjustment only for missed turning and oral care gave 12.14 days (8.30–15.98).",
        ),
        (
            "Calendar-era estimates were 10.66 days (3.45–17.87) in 2008–2013 and 12.94 days (8.93–16.95) in 2014–2022; the earlier stratum contained only 44 surviving Strategy-A clones.",
            "Calendar-era estimates were 10.66 days (3.45–17.87) in 2008–2013 and 12.94 days (8.93–16.95) in 2014–2022. The earlier stratum had 44 surviving Strategy-A clones.",
        ),
        (
            "It retained 2,798 Strategy-A clones compared with 341 under the every-eligible-day rule, increased the weighted effective Strategy-A sample from 157.8 to 1,044.8, and reduced the estimated difference to 2.01 days (fixed-weight bootstrap 95% CI 0.64–3.32).",
            "The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules. Effective sample rose from 157.8 to 1,044.8. The difference fell to 2.01 days (bootstrap 95% CI 0.64–3.32).",
        ),
        (
            "Standardizing the strict-strategy main cohort toward all 5,363 TEAM-eligible stays using truncated selection weights produced 13.57 days (model-clustered 95% CI 8.96–18.19), but combined effective Strategy-A support was only 68.0.",
            "Truncated selection weights standardized the strict result toward 5,363 TEAM-eligible stays. The estimate was 13.57 days (95% CI 8.96–18.19), with combined effective Strategy-A n = 68.0.",
        ),
        (
            "Among patients who remained eligible by an executable four-hour TEAM window and had enough documentation to enter the prespecified main analysis, nearly nine of ten eligible days were recorded as bed-level activity rather than out-of-bed care.",
            "Among patients eligible by the executable four-hour TEAM window, nearly nine of ten days were recorded at bed level. The main analysis included patients with sufficient documentation.",
        ),
        (
            "The result also differs in estimand from target-trial studies of delivered mobilization dose [45]: those analyses estimate a dose strategy, whereas the present strategy concerns documented performance at biologically eligible opportunities and can vary with case mix, staffing and documentation practice.",
            "Delivered-dose target trials estimate a different estimand [45]. The present analysis addresses documented performance at biologically eligible opportunities. Case mix, staffing and documentation practice can alter this exposure.",
        ),
        (
            "Premorbid Barthel/ADLs were not structured, and a narrative-derived phenotype was not introduced because its misclassification could correlate with note length and care intensity; admission location, prior hospitalization, Charlson and Braden proxies were therefore used, with residual confounding quantified by the bias-factor contour.",
            "Structured Barthel/ADL fields were unavailable, and narrative phenotyping could track note length and care intensity. Admission location, prior hospitalization, Charlson and Braden proxies were available. Residual confounding was quantified with the bias-factor contour.",
        ),
        (
            "The grace-day strategy is more permissive and therefore answers a different policy question; record-completeness standardization retained the strict point estimate but had low combined effective support and cannot recover unmeasured documentation.",
            "The grace-day strategy is more permissive and answers a different policy question. Selection weights retained the strict point estimate but had low support.",
        ),
        (
            "Under explicit identification assumptions, the every-eligible-day strategy was associated with 13.05 more observed acute-system-free days than natural practice, but a one-day grace strategy with far better support yielded only 2.01 days.",
            "Under the target-trial identification assumptions, the every-eligible-day strategy differed by 13.05 days from natural practice. A one-day grace strategy with better support differed by 2.01 days.",
        ),
    ]
    for old, new in sentence_rewrites:
        pattern = re.escape(old).replace(r"\ ", r"\s+")
        body, count = re.subn(
            pattern, lambda _match, value=new: value, body, count=1
        )
        if count != 1:
            raise RuntimeError(f"Missing sentence rewrite: {old[:80]}")
    direct_rewrites = [
        (
            "Unrecorded activity was not none; confounding, selection and single-center data limit causal interpretation.",
            "S2 no-record days remained separate. Confounding, selection and single-center data limit causal interpretation.",
        ),
        (
            "Consequently, an unrecorded day cannot be interpreted as a day on which no mobilization occurred.",
            "An unrecorded day can represent delivered but undocumented mobilization.",
        ),
        (
            "Crossing them does not change the primary outcome.",
            "The primary outcome remained the observed acute-system measure.",
        ),
        (
            "These analyses are labeled post hoc and are not external validation.",
            "These analyses are labeled post hoc and provide within-database consistency checks.",
        ),
        (
            "The broader clinical-plus-documentation stress test had severe positivity limitations (effective n = 11.6), so its point estimate was not interpreted.",
            "The broader clinical-plus-documentation stress test failed positivity (effective n = 11.6) and was excluded from effect interpretation.",
        ),
        (
            "The selection sensitivity therefore did not reverse the strict point estimate but was too support-limited to resolve selection uncertainty.",
            "The selection sensitivity retained a positive strict estimate. Its effective support remained insufficient for precise selection adjustment.",
        ),
        (
            "The exposure is a documentation state, not a random indicator of ability.",
            "The exposure reflects documentation and care processes.",
        ),
        (
            "This does not prove absence of confounding.",
            "Residual confounding remains possible.",
        ),
        (
            "The magnitude is therefore covariate-set dependent, and 7.38 days is a more conservative care-intensity-adjusted sensitivity estimate rather than a replacement primary estimate.",
            "The magnitude therefore depends on the covariate set. The 7.38-day estimate is the more conservative care-intensity-adjusted sensitivity.",
        ),
        (
            "The defensible conclusion is therefore the large documented opportunity gap, not a general 13-day benefit of typical rehabilitation practice.",
            "The consistently supported conclusion is the large documented opportunity gap. A general 13-day benefit for typical rehabilitation practice is not supported.",
        ),
        (
            "This study did not measure those mediators, and care-intensity coupling makes them hypotheses rather than demonstrated mechanisms.",
            "These pathways remain hypotheses because the study did not measure the mediators and care intensity can affect each pathway.",
        ),
        (
            "The study is single-center and not externally validated in eICU, which lacks the required longitudinal mortality and cross-hospital readmission fields.",
            "The study is single-center. eICU lacks the longitudinal mortality and cross-hospital readmission fields required for external validation.",
        ),
        (
            "Evaluation across care units and calendar eras is descriptive and cannot replace external validation.",
            "Care-unit and era comparisons measure within-database consistency. Independent external validation remains future work.",
        ),
        (
            "Within-database temporal consistency is not external validation.",
            "The calendar-era comparison is a within-database temporal consistency analysis.",
        ),
    ]
    for old, new in direct_rewrites:
        pattern = re.escape(old).replace(r"\ ", r"\s+")
        body, count = re.subn(
            pattern, lambda _match, value=new: value, body, count=1
        )
        if count != 1:
            raise RuntimeError(f"Missing direct rewrite: {old[:80]}")
    body = body.replace(
        "## Conclusion\n",
        "## Conclusions\n",
    )
    data_heading = "## Data and ethics statement"
    if data_heading in body:
        body = body.split(data_heading, 1)[0].rstrip()
    keywords = (
        "\n\n**Keywords:** Early Mobilization; Intensive Care; Electronic Health "
        "Records; Target Trial Emulation; Days Alive Outside Hospital"
    )
    body = body.replace("\n## Introduction", keywords + "\n\n## Introduction", 1)

    # Carry forward the three current tables and add interpretation below each.
    tables_and_figures = """
## Tables

**Table 1. Baseline characteristics of the 2,706-stay record-complete main cohort by missed-opportunity category.**

| Characteristic | Overall (n = 2,706) | MRO 0 days (n = 266) | MRO 1 day (n = 1,689) | MRO ≥2 days (n = 606) |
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

Note: Values are mean (SD), median (IQR), or n (%). MRO denotes missed rehabilitation opportunity, and SNF denotes skilled nursing facility. Maximum absolute standardized mean difference after weighting was 0.118.

**Table 2. Outcome descriptions and primary target-trial estimates.**

| Domain | Estimate | 95% CI | Interpretation |
|---|---:|---:|---|
| Acute-system DAOOH90, descriptive | 53.17 days | Not calculated | Primary observed outcome |
| Index-admission-only DAOOH90 | 55.35 days | Not calculated | Ignores later in-system admissions |
| Stays affected by later in-system admission | 22.51% | Not calculated | D06 trigger met |
| Mean days removed by later admission | 2.02 days | Not calculated | D06 trigger met |
| CCW weighted linear strategy difference | 13.05 days | 8.41–16.46 | Primary association |
| Two-part standardized difference | 13.50 days | 8.76–16.75 | Model corroboration |
| Nonzero-outcome prevalence component | 7.16 days | 4.34–9.48 | Two-part decomposition |
| Conditional positive-day intensity component | 6.34 days | 3.50–8.49 | Two-part decomposition |
| Sequential standardized risk, strict strategy | 91.11% | 86.30–95.50 | Any positive DAOOH90 |
| Sequential standardized risk, natural practice | 79.77% | 77.70–82.60 | Any positive DAOOH90 |
| Sequential risk difference | 11.33 percentage points | 6.95–14.93 | Person-time weighted |
| Sequential risk ratio | 1.14 | 1.09–1.19 | Person-time weighted |

Note: Positive day differences favor the every-eligible-day strategy. Confidence intervals use 1,000 patient-cluster bootstrap resamples or patient-clustered model estimates as specified in the supplementary methods.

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
| Selection standardized toward all TEAM-eligible stays | 13.57 days | 8.96–18.19 | Low combined support |
| One-day grace strategy | 2.01 days | 0.64–3.32 | Different policy estimand |

Note: Rows after the primary definition are sensitivity or diagnostic analyses and are not interchangeable effect estimates.

## Figures

![Figure 1](figures/figure1_technical_roadmap.png)

**Figure 1. Technical roadmap.** The workflow links cohort construction, four-state exposure measurement, outcome construction, primary target-trial analyses, and post hoc robustness checks.

Interpretation: The sequence separates documented underuse from the estimated policy association and from later specification analyses.

![Figure 2](figures/figure2_cohort_and_opportunity.png)

**Figure 2. Cohort hierarchy and opportunity burden.** Panel A shows the cohort funnel. Panel B shows MRO-day counts. Panel C shows the composition of 3,699 eligible days.

Interpretation: Nearly nine of ten eligible days were recorded as S1 bed-level activity. The S2 no-record state contributed only three days.

![Figure 3](figures/figure3_definition_gradient_and_support.png)

**Figure 3. Exposure definition, strategy intensity and effective support.** Panel A shows estimates for alternative definitions and the one-day grace strategy. Panel B relates estimate magnitude to effective Strategy-A sample size.

Interpretation: The strict strategy produced the largest estimate and the lowest support. The grace strategy produced the smallest estimate and the highest support.

![Figure 4](figures/figure4_robustness_dumbbell.png)

**Figure 4. Robustness across adherence, care-process and selection analyses.** Points show estimates and intervals. The dashed vertical line marks the primary estimate.

Interpretation: Narrow time-varying models reproduced the strict estimate. Care-documentation adjustment and the grace strategy reduced it, while the grace estimand answered a different policy question.

![Figure 5](figures/figure5_negative_controls_and_dilution.png)

**Figure 5. Negative controls and dilution simulation.** Panel A shows missed turning and oral care. Panel B shows attenuation under increasing unrecorded opportunity fractions.

Interpretation: The inverse turning estimate limits a specificity claim. Dilution can materially reduce observed coefficients.
"""

    with REFH.open(encoding="utf-8-sig", newline="") as handle:
        refs = list(csv.DictReader(handle))
    references = "\n\n## References\n\n" + "\n\n".join(
        reference_text(row, number)
        for number, row in enumerate(refs[:45], start=1)
    )
    final = body + "\n\n" + DECLARATIONS.strip() + "\n" + tables_and_figures.strip() + references + "\n"
    OUT.write_text(final, encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
