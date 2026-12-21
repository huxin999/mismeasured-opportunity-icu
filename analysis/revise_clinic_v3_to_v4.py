"""Apply the independent-review revisions and create CLINIC V4.

The script starts from copies of the locked V3 DOCX and edits paragraphs,
tables and captions in place. Embedded figure media are copied unchanged.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph


ROOT = Path(r"D:\1219ICU")
SRC_DIR = ROOT / "manuscript" / "CLINIC_V3"
DST_DIR = ROOT / "manuscript" / "CLINIC_V4"
SRC_DOCX = SRC_DIR / "CLINIC_Manuscript_V3.docx"
SRC_MD = SRC_DIR / "CLINIC_Manuscript_V3.md"
WORK_DOCX = DST_DIR / "CLINIC_Manuscript_V4_working.docx"
WORK_MD = DST_DIR / "CLINIC_Manuscript_V4_working.md"
OUT_DOCX = DST_DIR / "CLINIC_Manuscript_V4.docx"
OUT_MD = DST_DIR / "CLINIC_Manuscript_V4.md"
BOOTSTRAP = ROOT / "outputs" / "analysis" / "full_two_stage_bootstrap_v4_summary.json"
REPORT = ROOT / "analysis" / "CLINIC_V4_revision_report.txt"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def media_hashes(path: Path) -> dict[str, str]:
    result = {}
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if name.startswith("word/media/"):
                result[name] = hashlib.sha256(archive.read(name)).hexdigest()
    return result


def ci(values: list[float], digits: int = 2) -> str:
    return f"{values[0]:.{digits}f}–{values[1]:.{digits}f}"


def normalize(text: str) -> str:
    text = text.replace("**", "")
    return " ".join(text.replace("\n", " ").split()).strip()


def add_rich_text(paragraph: Paragraph, text: str) -> None:
    label = None
    for candidate in (
        "Background:",
        "Methods:",
        "Results:",
        "Conclusions:",
        "Keywords:",
    ):
        if text.startswith(candidate):
            label = candidate
            break
    remaining = text
    if label:
        run = paragraph.add_run(label)
        run.bold = True
        remaining = text[len(label) :]
        if remaining.startswith(" "):
            remaining = " " + remaining.lstrip()
    citation_pattern = re.compile(r"\[(\d+(?:–\d+)?)\]")
    cursor = 0
    for match in citation_pattern.finditer(remaining):
        if match.start() > cursor:
            paragraph.add_run(remaining[cursor : match.start()])
        citation_run = paragraph.add_run(match.group(1))
        citation_run.font.superscript = True
        cursor = match.end()
    if cursor < len(remaining):
        paragraph.add_run(remaining[cursor:])


def replace_paragraph_text(paragraph: Paragraph, text: str) -> None:
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)
    add_rich_text(paragraph, text)


def append_paragraph_text(paragraph: Paragraph, addition: str) -> str:
    original = paragraph.text
    replacement = original.rstrip() + " " + addition.strip()
    replace_paragraph_text(paragraph, replacement)
    return replacement


def set_cell_text(cell, text: str) -> None:
    paragraphs = cell.paragraphs
    first = paragraphs[0]
    for extra in paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    replace_paragraph_text(first, text)


def main() -> None:
    if not BOOTSTRAP.exists():
        raise RuntimeError("Full two-stage bootstrap summary is not available.")
    bootstrap = json.loads(BOOTSTRAP.read_text(encoding="utf-8"))

    linear_ci = ci(bootstrap["linear_ccw"]["ci_95"])
    twopart_ci = ci(bootstrap["two_part"]["difference_ci_95"])
    prevalence_ci = ci(
        bootstrap["two_part"]["nonzero_prevalence_component_ci_95"]
    )
    intensity_ci = ci(
        bootstrap["two_part"]["conditional_intensity_component_ci_95"]
    )
    seq = bootstrap["sequential_trial_corroboration"]
    seq_a_ci = ci([100 * value for value in seq["strategy_a_risk_ci_95"]])
    seq_b_ci = ci([100 * value for value in seq["strategy_b_risk_ci_95"]])
    seq_diff_ci = ci([100 * value for value in seq["risk_difference_ci_95"]])
    seq_rr_ci = ci(seq["risk_ratio_ci_95"])

    raw_md = WORK_MD.read_text(encoding="utf-8")
    original_doc = Document(WORK_DOCX)
    original_text = [paragraph.text for paragraph in original_doc.paragraphs]

    replacements: dict[int, str] = {
        0: (
            "Mismeasured Opportunity: How Exposure Definition Shapes Estimates "
            "of Documented ICU Rehabilitation and Days Outside Acute Care"
        ),
        2: (
            "Background: Early mobilization evidence uses inconsistent dose "
            "definitions, and electronic documentation does not fully capture "
            "delivered activity. We quantified bed-level documentation within "
            "algorithm-defined TEAM-threshold candidate windows and tested how "
            "exposure definition and strategy intensity changed associations "
            "with days outside acute care."
        ),
        3: (
            "Methods: In MIMIC-IV v3.1, adult first ICU stays lasted ≥48 hours "
            "with ≥4 hours of invasive ventilation. Algorithm-defined candidate "
            "hours met TEAM physiology thresholds plus an eight-hour "
            "clock-and-availability layer; they were not clinician-confirmed "
            "treatment sessions. The primary rule required four consecutive "
            "candidate hours within one 24-hour ICU bin. One and eight hours "
            "were bounds; unrecorded days were excluded. The 51.21% documentation "
            "gate selected the record-complete subgroup. We used "
            "clone–censor–weight emulation, weighted linear/two-part models, "
            "alternative definitions, and diagnostic care-documentation "
            "comparisons. Primary confidence intervals used 1,000 stay-cluster "
            "bootstrap resamples that refitted the adherence model, clone "
            "weights, truncation limits, and outcome models."
        ),
        4: (
            "Results: Of 5,363 TEAM-candidate stays, 2,706 (50.46%) entered the "
            "main cohort. Among 3,699 candidate days, 3,336 were recorded at bed "
            "level and three were unrecorded. Mean 90-day acute-system-free days "
            "were 53.17 and index-only 55.35; later admissions affected 22.51% "
            "and removed 2.02 days. Under the strict every-candidate-day "
            f"documentation strategy, the difference was 13.05 days (full "
            f"two-stage bootstrap 95% CI {linear_ci}); effective Strategy-A "
            "n=157.8. The two-part difference was 13.50 days "
            f"({twopart_ci}), and the nursing-envelope width was 25.49 days. A "
            "one-day grace strategy yielded 2.01 days (0.64–3.32), effective "
            "n=1,044.8; care-documentation adjustment yielded 7.38 days "
            "(3.65–11.12). Diagnostic oral-care documentation was null; turning "
            "documentation showed an inverse association."
        ),
        5: (
            "Conclusions: Bed-level documentation was common within "
            "algorithm-defined candidate windows, but its association with "
            "acute-system-free days depended strongly on strategy intensity: "
            "13.05 days for every candidate day versus 2.01 days with one-day "
            "grace, with limited support for the strict strategy. Unrecorded "
            "days remained separate. Documentation cannot establish delivered "
            "care; algorithm validation, confounding, selection, and "
            "single-center data limit causal interpretation."
        ),
        11: (
            "We examined the association between bed-level documentation within "
            "algorithm-defined TEAM-threshold candidate opportunities and days "
            "alive outside observed in-system acute hospitals after ICU "
            "admission. We separated S0–S3 patient-day states and tested the "
            "primary day definition. We quantified nursing-facility ambiguity by "
            "partial identification. We also fitted a clone-censor-weight "
            "emulation and sequential-trial corroboration. The analysis quantifies "
            "observable documentation among days supported by an executable "
            "clock-and-physiology window, not clinician-confirmed treatment "
            "opportunities. We hypothesized that the documentation gap would be "
            "measurable and that clone origins under an every-candidate-day "
            "documentation strategy would show more observed acute-system-free "
            "days than natural practice. Three patterns would indicate "
            "documentation-driven uncertainty. Broad care-intensity controls "
            "could match the primary association. High-gap stays could have "
            "fewer activity records. The finding could appear only in the most "
            "documented stratum. We present these estimates as exposure-definition "
            "sensitivities rather than effects of typical rehabilitation."
        ),
        20: (
            "The primary construct is an algorithm-defined TEAM-threshold "
            "candidate window plus an 8-hour clock-and-availability layer. It "
            "was designed to identify hours when structured physiology and "
            "time-of-day constraints permitted consideration of out-of-bed care; "
            "it was not a clinician-confirmed opportunity. Invasive mechanical "
            "ventilation was identified from procedure events; the first episode "
            "lasting at least four hours defined the ventilation anchor. Hours "
            "0–3 after ventilation start were excluded, and eligibility was "
            "evaluated through hour 71."
        ),
        30: (
            "The primary outcome was days alive outside any observed in-system "
            "acute hospital from ICU entry through day 90. Death after the index "
            "ICU entry did not contribute subsequent alive days. A second, "
            "index-admission-only outcome counted alive days after leaving only "
            "the index hospital and ignored later in-system readmissions. Every "
            "clone origin occurred during an ICU stay, so days before a later "
            "origin necessarily contributed zero hospital-free days. We report "
            "weighted balance for origin order and ICU day and test an additional "
            "model adjusted for origin ICU day."
        ),
        37: (
            "The primary target-trial emulation compared a strategy in which "
            "every algorithm-defined candidate day was documented as out-of-bed "
            "care with natural practice. Candidate days served as clone origins. "
            "Strategy-A clones deviated when a candidate day lacked JH-HLM ≥3 "
            "documentation. Clone weights used adherence models and "
            "1st/99th-percentile truncation. Weighted linear regression estimated "
            "the DAOOH90 difference with patient-clustered uncertainty. A "
            "two-part model decomposed the mean difference into the probability "
            "of a nonzero outcome and the conditional positive-day difference."
        ),
        38: (
            "Primary inference used 1,000 patient-cluster bootstrap samples. In "
            "each replicate, stays were resampled with replacement; the adherence "
            "model was refitted; clone weights and truncation limits were "
            "regenerated; and the linear, two-part, and sequential models were "
            "refitted. The locked fixed-weight bootstrap was retained as a "
            "secondary sensitivity analysis. Prespecified sensitivity analyses "
            "included the S1 missing-state extremes, S2a/S2b/S2c opportunity "
            "gradients, record-density strata, alternative exposure fields, "
            "record-reliability-calibrated states and zero-inflation-appropriate "
            "outcome models. Diagnostic care-documentation comparisons and "
            "quantitative bias analysis tested residual confounding and exposure "
            "dilution. Target-trial and sustained-strategy methods guided clone "
            "construction [24][25]. Dynamic-regime and marginal-structural-model "
            "methods guided treatment weighting [26][27]. Inverse-probability "
            "weights followed established construction guidance [28]. Diagnostic "
            "comparators followed epidemiologic design principles [29]. Balance "
            "diagnostics and overlap weights informed support assessment [30][31]. "
            "Quantitative bias analysis followed recommended practice [32]."
        ),
        44: (
            "The main-analysis cohort included 2,706 stays and 3,699 "
            "algorithm-defined candidate days (Figure 2A; Table 1). Of these "
            "days, 3,336 were S1, three were S2 and 360 were S3. Daily state "
            "composition is shown in Figures 2B and 3A. MRO-days had a mean of "
            "1.23 (SD 0.70), median of one day (IQR 1–2), and 9.83% of stays had "
            "zero MRO-days (Figure 3B; Table 1). Mean DAOOH90 was 53.17 days "
            "under the observed acute-system outcome and 55.35 days under the "
            "index-only outcome. Later in-system admissions affected 22.51% of "
            "stays and removed a mean of 2.02 days; the nursing-envelope width "
            "had a mean of 25.49 days."
        ),
        46: (
            "Primary origin-day inverse-probability weighting yielded 13.05 "
            f"DAOOH90 days (full two-stage bootstrap 95% CI {linear_ci}). Raw "
            "Strategy-A weights had median 6.26, 95th percentile 37.53, and "
            "maximum 100.00; truncation affected 8/341 clones (2.35%) and yielded "
            "an effective sample size of 157.8. The comparison was "
            "every-candidate-day documentation versus natural practice. The "
            f"two-part standardized difference was 13.50 days ({twopart_ci}); its "
            f"components were 7.16 days from nonzero status ({prevalence_ci}) and "
            f"6.34 days from conditional intensity ({intensity_ci}). Maximum "
            "absolute weighted covariate imbalance was SMD 0.12. Weighted "
            "origin-order SMD was 0.04 and ICU-day SMD was 0.13. Person-time-"
            "weighted sequential corroboration gave standardized risks of 91.11% "
            f"({seq_a_ci}) versus 79.77% ({seq_b_ci}). The risk difference was "
            f"11.33 percentage points ({seq_diff_ci}), and the risk ratio was "
            f"1.14 ({seq_rr_ci})."
        ),
        49: (
            "In diagnostic care-documentation analyses, missed oral care was not "
            "associated with DAOOH90 (1.32 days, 95% CI −2.44 to 5.08). Missed "
            "turning showed an unexpected inverse association (−3.05 days, 95% CI "
            "−4.02 to −2.07). These variables are documentation diagnostics, not "
            "validated negative-control outcomes, because both can affect clinical "
            "outcomes and vary with illness severity and care intensity (Table 3; "
            "Figure 6A). The scenario simulation used a true effect of three days "
            "per missed opportunity. At 20%, 40% and 60% dilution, median observed "
            "coefficients were 2.25, 1.86 and 1.58 days (Figure 6B)."
        ),
        50: (
            "The prior-day sedation model gave 13.18 days (95% CI 9.35–17.02; "
            "effective Strategy-A n = 140.5). The sedation-documentation model "
            "gave 13.02 days (9.14–16.90; effective n = 139.3). The broader "
            "clinical-plus-documentation stress test failed positivity (effective "
            "n = 11.6) and was excluded from effect interpretation. "
            "Care-documentation adjustment reduced the estimate from 13.05 to "
            "7.38 days (95% CI 3.65–11.12). Adjustment only for missed turning and "
            "oral care gave 12.14 days (8.30–15.98). A post hoc model additionally "
            "adjusted for origin ICU day and yielded 13.53 days (model-clustered "
            "95% CI 9.86–17.20). Calendar-era estimates were 10.66 days "
            "(3.45–17.87) in 2008–2013 and 12.94 days (8.93–16.95) in 2014–2022. "
            "The earlier stratum had 44 surviving Strategy-A clones (Table 3; "
            "Figure 5)."
        ),
        53: (
            "Among algorithm-defined TEAM-threshold candidate days in patients "
            "with sufficient documentation, 3,336/3,699 (90.2%) were recorded at "
            "bed level. The main analysis selected patients with a high "
            "documentation density. The target-trial emulation yielded a "
            "13.05-day difference in observed acute-system-free days under the "
            "strict every-candidate-day documentation strategy, with limited "
            "effective support. Allowing one grace day between successful "
            "out-of-bed records increased effective support more than sixfold and "
            "reduced the difference to 2.01 days. Direction was generally "
            "consistent across exposure definitions, but magnitude depended "
            "strongly on policy and documentation. The estimate does not measure "
            "the effect of typical rehabilitation practice."
        ),
        54: (
            "The exposure captures both documentation and care processes; it does "
            "not measure delivered rehabilitation. S1 requires a recorded JH-HLM "
            "of 1–2; S2 unrecorded days were kept outside the primary numerator "
            "and became a separate state. Because the G1 gate was 51.21%, the "
            "main analysis selected the record-complete half of TEAM-candidate "
            "stays. This selection limits transportability: 2,703/2,706 "
            "main-subgroup stays had 80%–100% candidate-day documentation. "
            "Furthermore, an algorithm-defined candidate day was not a "
            "clinician-confirmed opportunity: therapy orders, goals of care, "
            "patient refusal, safety restrictions and contemporaneous staffing "
            "were unavailable. The estimate therefore describes documented care "
            "within a structured proxy population. Delivered-dose target trials "
            "estimate a different estimand [17]. Case mix, staffing and "
            "documentation practice can alter this exposure. Critical illness "
            "myopathy and postextubation dysphagia illustrate how illness "
            "severity can shape later function [33][34]."
        ),
        55: (
            "The nursing-facility envelope remained wide, with a mean width of "
            "25.49 days. DAOOH90 in the primary measure therefore represents days "
            "outside the observed acute system, not days at home. A "
            "nursing-inclusive DAOOH90 is not point identified in MIMIC-IV. The "
            "acute-system outcome remains the primary estimand, and future linked "
            "data are needed to narrow the interval. Both observed and index-only "
            "outcomes met the dual-reporting threshold and are reported together."
        ),
    }

    document = Document(WORK_DOCX)
    if len(document.paragraphs) != len(original_text):
        raise RuntimeError("Unexpected working paragraph count.")
    for index, text in replacements.items():
        replace_paragraph_text(document.paragraphs[index], text)

    addition_56 = (
        "Implementation also matters: the strict policy would require "
        "rehabilitation or trained nursing staff, equipment, weekend coverage, "
        "and protected time on every candidate day. The manuscript does not "
        "model staffing, costs, adverse events, or distributional consequences; "
        "the strict estimate is therefore a demanding methodological benchmark, "
        "not an immediately implementable service specification."
    )
    replacements[56] = append_paragraph_text(
        document.paragraphs[56], addition_56
    )
    replacements[56] = replacements[56].replace(
        "The negative-control results were mixed:",
        "The diagnostic care-documentation comparisons were mixed:",
    )
    replace_paragraph_text(document.paragraphs[56], replacements[56])

    terminology_updates = {
        16: lambda text: text.replace(
            "final TEAM-eligible cohort", "final TEAM-candidate cohort"
        ),
        18: lambda text: text.replace(
            "TEAM-eligible ICU days", "algorithm-defined candidate ICU days"
        ),
        28: lambda text: text.replace(
            "final TEAM-eligible stays", "final TEAM-candidate stays"
        ),
        40: lambda text: (
            text.replace(
                "one consecutive eligible ICU day",
                "one consecutive algorithm-defined candidate ICU day",
            )
            .replace("every-eligible-day rule", "every-candidate-day rule")
            .replace("5,363 TEAM-eligible stays", "5,363 TEAM-candidate stays")
            .replace("eligible-day-count variables", "candidate-day-count variables")
            .replace("full TEAM-eligible population", "full TEAM-candidate population")
        ),
        51: lambda text: text.replace(
            "5,363 TEAM-eligible stays", "5,363 TEAM-candidate stays"
        ),
    }
    for index, transform in terminology_updates.items():
        updated = transform(document.paragraphs[index].text)
        replace_paragraph_text(document.paragraphs[index], updated)
        replacements[index] = updated

    replacements[61] = (
        "This was a single-center retrospective EHR study. Structured "
        "Barthel/ADL fields were unavailable, and narrative phenotyping could "
        "track note length and care intensity. Independent chart review of "
        "candidate days was unavailable in the structured extract, so "
        "false-positive opportunity days could not be quantified. The construct "
        "did not encode therapy orders, patient refusal, goals of care, staffing, "
        "or safety restrictions. Admission location, prior hospitalization, "
        "Charlson and Braden proxies were available. Residual confounding was "
        "quantified with the bias-factor contour. Out-of-hospital readmission "
        "and nursing-facility days were incompletely observed, motivating the "
        "nursing envelope and dual DAOOH reporting. Diagnosis-code exclusions "
        "cannot perfectly identify unstable fractures, active bleeding or "
        "uncontrolled intracranial pressure. EHR underdocumentation may be "
        "related to care intensity and patient acuity, and the record-complete "
        "restriction further limits generalization. Although measurable baseline "
        "imbalances were small after weighting, residual confounding, selection, "
        "and the low effective Strategy-A sample size remained material. Origin "
        "order was well balanced (SMD 0.04), while ICU-day imbalance was 0.13; "
        "adjustment for origin ICU day produced a similar estimate. First-day "
        "SOFA cardiovascular grading approximated any vasoactive infusion as "
        "score 3. The nursing envelope quantifies, rather than removes, "
        "incomplete post-discharge facility observation. The time-varying "
        "sensitivity used preceding-day covariates and median-filled missing "
        "values and did not capture all care-process dynamics. The broader "
        "clinical-plus-documentation model failed positivity support. Few "
        "Strategy-A clones survived in the early calendar-era stratum. The "
        "one-day grace strategy addresses a different policy question. Selection "
        "weights retained the strict point estimate but had low support. Finally, "
        "the every-candidate-day policy is resource intensive; feasibility, "
        "costs, harms, and equity were not modelled."
    )
    replace_paragraph_text(document.paragraphs[61], replacements[61])

    replacements[63] = (
        "Within algorithm-defined TEAM-threshold candidate windows, most candidate "
        "days in the documented subgroup had bed-level records. The stable finding "
        "was therefore a large documentation gap. Its association with "
        "acute-system-free days depended strongly on strategy intensity and "
        "documentation: the every-candidate-day strategy differed by 13.05 days "
        "but had limited effective support, a one-day grace strategy differed by "
        "2.01 days, and broader care-documentation adjustment yielded 7.38 days. "
        "The data do not support a general 13-day benefit from typical "
        "rehabilitation or establish delivered-care effects. Prospective work "
        "should clinically adjudicate candidate opportunities, integrate explicit "
        "work windows and reliable documentation, evaluate implementation "
        "feasibility, and use an outcome that distinguishes acute-system use from "
        "days at home."
    )
    replace_paragraph_text(document.paragraphs[63], replacements[63])

    # Captions, notes, and declarations that needed terminology updates.
    caption_updates = {
        84: (
            "Table 1. Baseline characteristics of the 2,706-stay record-complete "
            "main cohort by bed-level documentation category."
        ),
        86: (
            "Note: Values are mean (SD), median (IQR), or n (%). MRO denotes "
            "missed rehabilitation opportunity, defined here as an "
            "algorithm-defined candidate day with a JH-HLM 1–2 record. SNF "
            "denotes skilled nursing facility. Maximum absolute standardized mean "
            "difference after weighting was 0.12."
        ),
        87: "Table 2. Outcome descriptions and primary target-trial estimates.",
        89: (
            "Note: Positive day differences favor the every-candidate-day "
            "documentation strategy. Primary confidence intervals use the full "
            "two-stage stay-cluster bootstrap that refits adherence and weight "
            "models. The fixed-weight interval is retained as a secondary "
            "sensitivity analysis."
        ),
        90: (
            "Table 3. Exposure-definition, diagnostic and post hoc robustness "
            "analyses."
        ),
        92: (
            "Note: Rows after the primary definition are sensitivity or diagnostic "
            "analyses and are not interchangeable effect estimates. Missed turning "
            "and oral care are care-documentation comparators rather than validated "
            "negative-control outcomes."
        ),
        95: (
            "Figure 1. Technical roadmap. The workflow links cohort construction, "
            "four-state documentation measurement, outcome construction, primary "
            "target-trial analyses, and post hoc robustness checks."
        ),
        96: (
            "Interpretation: The sequence separates observable documentation, the "
            "estimated policy association, and later specification analyses."
        ),
        98: (
            "Figure 2. Cohort funnel and candidate-day documentation trajectory. "
            "Panel A is a funnel of the four cohort stages. Panel B is a stacked "
            "area chart of S0–S3 composition across ICU days 1–7."
        ),
        99: (
            "Interpretation: Cohort eligibility narrowed from 31,119 "
            "administrative-frame stays to 2,706 record-complete stays. Daily "
            "bed-level documentation remained the dominant state within "
            "algorithm-defined candidate windows."
        ),
        101: (
            "Figure 3. Daily documentation-state heatmap and MRO distribution. "
            "Panel A displays row-normalized daily state percentages. Panel B "
            "displays the number of stays at 0, 1, 2, and at least 3 MRO-days."
        ),
        102: (
            "Interpretation: S1 dominated the early candidate window, whereas S3 "
            "became uncommon after the early ICU days. Most stays accumulated one "
            "or two MRO-days."
        ),
        104: (
            "Figure 4. Definition dependence and support. Panel A shows estimates "
            "and the locked fixed-weight bootstrap intervals for six definitions "
            "or policies. Panel B relates each estimate to its effective "
            "Strategy-A sample size; bubble area is proportional to the effective "
            "sample size, and the legend shows values of 68, 158, and 1,045."
        ),
        105: (
            "Interpretation: The strict strategy produced the largest estimate and "
            "limited support. The one-day grace strategy increased effective "
            "support to 1,044.8 and produced a 2.01-day estimate. The fully "
            "reweighted bootstrap interval is reported in Table 2."
        ),
        110: (
            "Figure 6. Diagnostic care-documentation comparisons and dilution "
            "simulation. Panel A is a diverging bar chart for missed turning and "
            "oral care; horizontal lines and caps show 95% confidence intervals. "
            "Panel B is an area chart of observed coefficients under 0%, 20%, 40%, "
            "and 60% dilution."
        ),
        111: (
            "Interpretation: Missed turning showed an inverse association. These "
            "comparators should not be interpreted as causal negative-control "
            "outcomes. Increasing unrecorded opportunity fractions produced "
            "progressive attenuation."
        ),
    }
    for index, text in caption_updates.items():
        replace_paragraph_text(document.paragraphs[index], text)
        replacements[index] = text

    # Table 2: replace primary intervals with full two-stage bootstrap values.
    table2 = document.tables[1]
    set_cell_text(table2.cell(5, 2), linear_ci)
    set_cell_text(
        table2.cell(5, 3), "Primary full two-stage bootstrap association"
    )
    set_cell_text(table2.cell(6, 2), twopart_ci)
    set_cell_text(table2.cell(7, 2), prevalence_ci)
    set_cell_text(table2.cell(8, 2), intensity_ci)
    set_cell_text(table2.cell(9, 2), seq_a_ci)
    set_cell_text(table2.cell(10, 2), seq_b_ci)
    set_cell_text(table2.cell(11, 2), seq_diff_ci)
    set_cell_text(table2.cell(12, 2), seq_rr_ci)
    fixed_row = table2.add_row()
    for cell, value in zip(
        fixed_row.cells,
        [
            "Fixed-weight bootstrap sensitivity",
            "13.05 days",
            "8.41–16.46",
            "Locked analysis; adherence weights held fixed",
        ],
    ):
        set_cell_text(cell, value)

    # Table 3: append the origin ICU-day adjustment.
    table3 = document.tables[2]
    origin_row = table3.add_row()
    for cell, value in zip(
        origin_row.cells,
        [
            "Origin ICU-day adjusted strict strategy",
            "13.53 days",
            "9.86–17.20",
            "Post hoc timing sensitivity",
        ],
    ):
        set_cell_text(cell, value)

    document.save(OUT_DOCX)

    # Transform the Markdown counterpart by matching normalized source paragraphs.
    normalized_to_replacement = {
        normalize(original_text[index]): text
        for index, text in replacements.items()
    }
    prefixes = {}
    for index in (38, 54):
        prefixes[normalize(original_text[index])[:100]] = replacements[index]

    blocks = re.split(r"(\n\s*\n)", raw_md)
    transformed_blocks = []
    for block in blocks:
        if not block.strip() or block.isspace():
            transformed_blocks.append(block)
            continue
        stripped = block.strip()
        normalized = normalize(stripped)
        replacement = normalized_to_replacement.get(normalized)
        if replacement is None and any(
            normalized.startswith(prefix) for prefix in prefixes
        ):
            replacement = next(
                value
                for prefix, value in prefixes.items()
                if normalized.startswith(prefix)
            )
        if replacement is not None:
            prefix = ""
            suffix = ""
            if stripped.startswith("**") and stripped.endswith("**"):
                prefix = suffix = "**"
            transformed_blocks.append(prefix + replacement + suffix)
        else:
            transformed_blocks.append(block)
    revised_md = "".join(transformed_blocks)
    for old, new in (
        ("TEAM-eligible cohort", "TEAM-candidate cohort"),
        ("TEAM-eligible ICU days", "algorithm-defined candidate ICU days"),
        ("TEAM-eligible stays", "TEAM-candidate stays"),
        ("TEAM-eligible population", "TEAM-candidate population"),
        ("TEAM-eligible", "algorithm-defined candidate"),
        ("every-eligible-day rule", "every-candidate-day rule"),
        ("eligible-day-count variables", "candidate-day-count variables"),
        (
            "The negative-control results were mixed:",
            "The diagnostic care-documentation comparisons were mixed:",
        ),
    ):
        revised_md = revised_md.replace(old, new)

    # Table replacements in Markdown.
    revised_md = revised_md.replace(
        "| CCW weighted linear strategy difference | 13.05 days | 8.41–16.46 | Primary association |",
        (
            f"| CCW weighted linear strategy difference | 13.05 days | {linear_ci} | "
            "Primary full two-stage bootstrap association |\n"
            "| Fixed-weight bootstrap sensitivity | 13.05 days | 8.41–16.46 | "
            "Locked analysis; adherence weights held fixed |"
        ),
    )
    revised_md = revised_md.replace(
        "| Two-part standardized difference | 13.50 days | 8.76–16.75 | Model corroboration |",
        f"| Two-part standardized difference | 13.50 days | {twopart_ci} | Model corroboration |",
    )
    revised_md = revised_md.replace(
        "| Nonzero-outcome prevalence component | 7.16 days | 4.34–9.48 | Two-part decomposition |",
        f"| Nonzero-outcome prevalence component | 7.16 days | {prevalence_ci} | Two-part decomposition |",
    )
    revised_md = revised_md.replace(
        "| Conditional positive-day intensity component | 6.34 days | 3.50–8.49 | Two-part decomposition |",
        f"| Conditional positive-day intensity component | 6.34 days | {intensity_ci} | Two-part decomposition |",
    )
    revised_md = revised_md.replace(
        "| Sequential standardized risk, strict strategy | 91.11% | 86.30–95.50 | Any positive DAOOH90 |",
        f"| Sequential standardized risk, strict strategy | 91.11% | {seq_a_ci} | Any positive DAOOH90 |",
    )
    revised_md = revised_md.replace(
        "| Sequential standardized risk, natural practice | 79.77% | 77.70–82.60 | Any positive DAOOH90 |",
        f"| Sequential standardized risk, natural practice | 79.77% | {seq_b_ci} | Any positive DAOOH90 |",
    )
    revised_md = revised_md.replace(
        "| Sequential risk difference | 11.33 percentage points | 6.95–14.93 | Person-time weighted |",
        f"| Sequential risk difference | 11.33 percentage points | {seq_diff_ci} | Person-time weighted |",
    )
    revised_md = revised_md.replace(
        "| Sequential risk ratio | 1.14 | 1.09–1.19 | Person-time weighted |",
        f"| Sequential risk ratio | 1.14 | {seq_rr_ci} | Person-time weighted |",
    )
    revised_md = revised_md.replace(
        "| One-day grace strategy | 2.01 days | 0.64–3.32 | Different policy estimand |",
        (
            "| One-day grace strategy | 2.01 days | 0.64–3.32 | Different policy estimand |\n"
            "| Origin ICU-day adjusted strict strategy | 13.53 days | 9.86–17.20 | "
            "Post hoc timing sensitivity |"
        ),
    )
    OUT_MD.write_text(revised_md, encoding="utf-8")

    if media_hashes(SRC_DOCX) != media_hashes(OUT_DOCX):
        raise RuntimeError("Embedded figure media changed in CLINIC V4.")

    report_lines = [
        f"source_docx={SRC_DOCX}",
        f"source_sha256={sha256(SRC_DOCX)}",
        f"output_docx={OUT_DOCX}",
        f"output_sha256={sha256(OUT_DOCX)}",
        f"output_md_sha256={sha256(OUT_MD)}",
        f"paragraph_replacements={len(replacements)}",
        f"tables={len(document.tables)}",
        "embedded_media_hashes_unchanged=true",
        f"full_bootstrap_linear_ci={linear_ci}",
        f"full_bootstrap_two_part_ci={twopart_ci}",
        f"full_bootstrap_sequence_risk_difference_ci={seq_diff_ci}",
    ]
    REPORT.write_text("\n".join(report_lines), encoding="utf-8")
    print(OUT_DOCX)
    print(OUT_MD)
    print(REPORT)


if __name__ == "__main__":
    main()
