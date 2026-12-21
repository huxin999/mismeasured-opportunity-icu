"""Create CLINIC V3 manuscript from V2 text with the R-rendered figure set."""

from __future__ import annotations

import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "manuscript" / "CLINIC_V2" / "CLINIC_Manuscript_V2.md"
OUT_DIR = ROOT / "manuscript" / "CLINIC_V3"
OUT = OUT_DIR / "CLINIC_Manuscript_V3.md"


FIGURES = """## Figures

![Figure 1](figures/figure1_technical_roadmap.png)

**Figure 1. Technical roadmap.** The R-rendered workflow links cohort construction, four-state exposure measurement, outcome construction, primary target-trial analyses, and post hoc robustness checks.

Interpretation: The sequence separates documented underuse from the estimated policy association and from later specification analyses.

![Figure 2](figures/figure2_funnel_and_area.png)

**Figure 2. Cohort funnel and opportunity trajectory.** Panel A is a funnel of the four cohort stages. Panel B is a stacked area chart of S0–S3 composition across ICU days 1–7.

Interpretation: Cohort eligibility narrowed from 31,119 administrative-frame stays to 2,706 record-complete stays. Daily bed-level documentation remained the dominant eligible state during the ventilation evaluation window.

![Figure 3](figures/figure3_heatmap_and_mro_distribution.png)

**Figure 3. Daily activity-state heatmap and MRO distribution.** Panel A displays row-normalized daily state percentages. Panel B displays the number of stays at 0, 1, 2, and at least 3 MRO-days.

Interpretation: S1 dominated the early eligible window, whereas S3 became uncommon after the early ICU days. Most stays accumulated one or two MRO-days.

![Figure 4](figures/figure4_lollipop_and_bubbles.png)

**Figure 4. Definition dependence and support.** Panel A is a lollipop chart with confidence intervals for six definitions or policies. Panel B relates the estimate to effective Strategy-A sample size in a bubble plot.

Interpretation: The strict strategy produced the largest estimate and limited support. The one-day grace strategy increased effective support to 1,044.8 and produced a 2.01-day estimate.

![Figure 5](figures/figure5_robustness_dumbbell.png)

**Figure 5. Robustness dumbbell plot.** Each row shows an estimate and 95% interval across adherence, care-process, selection, and calendar-era analyses. The dashed line marks the primary estimate.

Interpretation: Narrow time-varying models reproduced the strict estimate. Care-documentation adjustment produced 7.38 days, and the one-day grace strategy produced 2.01 days.

![Figure 6](figures/figure6_negative_controls_and_dilution.png)

**Figure 6. Negative controls and dilution simulation.** Panel A is a diverging bar chart for missed turning and oral care. Panel B is an area chart of observed coefficients under 0%, 20%, 40%, and 60% dilution.

Interpretation: Missed turning showed an inverse association. Increasing unrecorded opportunity fractions produced progressive attenuation.

"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text = V2.read_text(encoding="utf-8")
    prefix, remainder = text.split("## Figures", 1)
    _, references = remainder.split("## References", 1)
    result = prefix + FIGURES + "## References" + references
    OUT.write_text(result, encoding="utf-8")
    for old_name, new_name in (
        ("CLINIC_Supplementary_Materials_V2.md", "CLINIC_Supplementary_Materials_V3.md"),
        ("CLINIC_Cover_Letter_V2.md", "CLINIC_Cover_Letter_V3.md"),
        ("references_verified_pubmed.csv", "references_verified_pubmed.csv"),
    ):
        shutil.copy2(
            ROOT / "manuscript" / "CLINIC_V2" / old_name,
            OUT_DIR / new_name,
        )
    print(OUT)


if __name__ == "__main__":
    main()
