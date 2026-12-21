"""Apply reviewer-1 corrections to CLINIC V3 manuscript and supplement."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
MAIN = PACK / "CLINIC_Manuscript_V3.md"
SUPP = PACK / "CLINIC_Supplementary_Materials_V3.md"


MAIN_REPLACEMENTS = [
    (
        "The main-analysis cohort included 2,706 stays and 3,699 TEAM-eligible days.",
        "The main-analysis cohort included 2,706 stays and 3,699 TEAM-eligible days (Figure 2A; Table 1).",
    ),
    (
        "Of these days, 3,336 were S1, three were S2 and 360 were S3.",
        "Of these days, 3,336 were S1, three were S2 and 360 were S3. Daily state composition is shown in Figures 2B and 3A.",
    ),
    (
        "MRO-days had a mean of 1.233 (SD 0.695), median of one day (IQR 1–2), and 9.83% of stays had zero MRO-days.",
        "MRO-days had a mean of 1.23 (SD 0.70), median of one day (IQR 1–2), and 9.83% of stays had zero MRO-days (Figure 3B; Table 1).",
    ),
    (
        "Maximum absolute weighted covariate imbalance was SMD 0.118; weighted effective Strategy-A sample size was 157.8.",
        "Maximum absolute weighted covariate imbalance was SMD 0.12; weighted effective Strategy-A sample size was 157.8 (Table 2; Figure 4A).",
    ),
    (
        "Alternative models produced weighted linear differences of 15.38 days for S2a, 8.06 days for S2b, 14.54 days for S2c and 10.59 days for S6.",
        "Alternative models produced weighted linear differences of 15.38 days for S2a, 8.06 days for S2b, 14.54 days for S2c and 10.59 days for S6 (Table 3; Figure 4A and 4B).",
    ),
    (
        "Alternative models produced weighted linear differences of 15.38 days for S2a, 8.06 days for S2b, 14.54 days for S2c and 10.59 days for S6 (Table 3; Figure 4A and 4B).",
        "Alternative models produced weighted linear differences of 15.38 days for S2a, 8.06 days for S2b, 14.54 days for S2c and 10.59 days for S6 (Table 3; Figures 4A and 4B).",
    ),
    (
        "Alternative models produced weighted linear differences of 15.38 days for S2a, 8.06 days for S2b, 14.54 days for S2c and 10.59 days for S6 (Table 3; Figures 4A and 4B).",
        "Alternative weighted linear differences were 15.38 days for S2a, 8.06 for S2b, 14.54 for S2c and 10.59 for S6 (Table 3; Figures 4A and 4B).",
    ),
    (
        "Care-intensity measures did not behave as interchangeable controls.",
        "Care-intensity measures did not behave as interchangeable controls (Table 3; Figure 6A).",
    ),
    (
        "At 20%, 40% and 60% dilution, median observed coefficients were 2.25, 1.86 and 1.58 days.",
        "At 20%, 40% and 60% dilution, median observed coefficients were 2.25, 1.86 and 1.58 days (Figure 6B).",
    ),
    (
        "The earlier stratum had 44 surviving Strategy-A clones.",
        "The earlier stratum had 44 surviving Strategy-A clones (Table 3; Figure 5).",
    ),
    (
        "The sedentation-documentation model gave 13.02 days",
        "The sedation-documentation model gave 13.02 days",
    ),
    (
        "The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules.",
        "The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules (Table 3; Figure 4A and 4B).",
    ),
    (
        "The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules (Table 3; Figure 4A and 4B).",
        "The grace strategy retained 2,798 Strategy-A clones versus 341 under strict rules (Table 3; Figures 4A and 4B).",
    ),
    (
        "RuleSMD0.118",
        "RuleSMD0.12",
    ),
    (
        "Maximum absolute standardized mean difference after weighting was 0.118.",
        "Maximum absolute standardized mean difference after weighting was 0.12.",
    ),
]


SUPP_REPLACEMENTS = [
    ("| Primary every-eligible-day analysis | 341 | 157.78 | 0.118 | Limited |", "| Primary every-eligible-day analysis | 341 | 157.78 | 0.12 | Limited |"),
    ("| Prior-day sedation adherence model | 341 | 140.45 | 0.165 | Limited |", "| Prior-day sedation adherence model | 341 | 140.45 | 0.17 | Limited |"),
    ("| Prior-day sedation and documentation model | 341 | 139.29 | 0.165 | Limited |", "| Prior-day sedation and documentation model | 341 | 139.29 | 0.17 | Limited |"),
    ("| Broad clinical and documentation model | 341 | 11.58 | 0.670 | Positivity failure |", "| Broad clinical and documentation model | 341 | 11.58 | 0.67 | Positivity failure |"),
]


def apply(path: Path, replacements: list[tuple[str, str]]) -> None:
    text = path.read_text(encoding="utf-8")
    for old, new in replacements:
        pattern = re.escape(old).replace(r"\ ", r"\s+")
        text, count = re.subn(
            pattern, lambda _match, value=new: value, text, count=1
        )
        if count != 1:
            raise RuntimeError(f"Missing replacement in {path.name}: {old[:100]}")
    path.write_text(text, encoding="utf-8")


def main() -> None:
    # Remove two intentionally inert typo-correction entries before applying.
    replacements = [
        pair
        for pair in MAIN_REPLACEMENTS
        if pair[0] not in {"The sedentation-documentation model gave 13.02 days", "RuleSMD0.118"}
    ]
    apply(MAIN, replacements)
    apply(SUPP, SUPP_REPLACEMENTS)
    print("Applied reviewer-1 corrections")


if __name__ == "__main__":
    main()
