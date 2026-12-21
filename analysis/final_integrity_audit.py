"""Deterministic final manuscript consistency and artifact audit."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "manuscript" / "Mismeasured_Opportunity_Manuscript_v4_0.md"
OUT = ROOT / "outputs" / "integrity"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    text = MAN.read_text(encoding="utf-8")
    checks = []
    required_strings = {
        "final_team_n": "5,363",
        "final_main_n": "2,706",
        "final_g1": "51.21%",
        "core_effect": "13.05",
        "bootstrap_low": "8.41",
        "bootstrap_high": "16.46",
        "two_part": "13.50",
        "two_part_low": "8.76",
        "two_part_high": "16.75",
        "index_only_mean": "55.35",
        "dual_outcome_affected": "22.51%",
        "envelope_width": "25.49",
        "table_three": "**Table 3.",
        "figure_four": "![Figure 4]",
        "figure_five": "![Figure 5]",
        "time_varying_adherence": "13.02 days",
        "care_intensity_attenuation": "7.38 days",
        "temporal_early": "10.66 days",
        "temporal_late": "12.94 days",
        "one_day_grace": "2.01 days",
        "selection_standardized": "13.57 days",
    }
    for name, value in required_strings.items():
        checks.append(
            {"name": name, "passed": value in text, "evidence": value}
        )
    citation_keys = re.findall(r"\[@ref\d+\]", text)
    checks.append(
        {
            "name": "no_unresolved_citation_keys",
            "passed": len(citation_keys) == 0,
            "evidence": f"count={len(citation_keys)}",
        }
    )
    reference_dois = re.findall(r"doi:(10\.[^\s]+)", text)
    checks.append(
        {
            "name": "ten_doi_references",
            "passed": len(set(reference_dois)) == 10,
            "evidence": f"unique={len(set(reference_dois))}",
        }
    )
    abstract = text.split("## Abstract", 1)[1].split("## Introduction", 1)[0]
    abstract_words = len(re.findall(r"\b[\w’'-]+\b", abstract))
    checks.append(
        {
            "name": "abstract_le_250_words",
            "passed": abstract_words <= 250,
            "evidence": f"words={abstract_words}",
        }
    )
    forbidden_unresolved = [
        "TBD",
        "TODO",
        "PENDING",
        "[@ref",
        "FINAL AUTHOR",
        "Draft status",
        "remain pending",
    ]
    checks.append(
        {
            "name": "no_unresolved_draft_markers",
            "passed": not any(x in text for x in forbidden_unresolved),
            "evidence": ",".join(forbidden_unresolved),
        }
    )
    artifacts = [
        ROOT / "outputs" / "figures" / "publication" / "figure3_primary_and_sensitivity.png",
        ROOT / "outputs" / "figures" / "publication" / "figure4_negative_controls_and_dilution.png",
        ROOT / "outputs" / "figures" / "publication" / "figure5_post_hoc_robustness.png",
        ROOT / "outputs" / "tables" / "table1_baseline_by_mro_category.csv",
        ROOT / "outputs" / "tables" / "table2_core_results.csv",
        ROOT / "outputs" / "tables" / "table3_sensitivity_analyses.csv",
        ROOT / "outputs" / "analysis" / "time_varying_ccw_sensitivity.json",
        ROOT / "outputs" / "analysis" / "care_intensity_adjusted_sensitivity.json",
        ROOT / "outputs" / "analysis" / "temporal_consistency_sensitivity.json",
        ROOT / "outputs" / "analysis" / "grace_period_ccw_sensitivity.json",
        ROOT / "outputs" / "analysis" / "record_completeness_selection_sensitivity.json",
        ROOT / "manuscript" / "Mismeasured_Opportunity_Manuscript_v4_0.docx",
        ROOT / "manuscript" / "Supplementary_Methods_v4_0.md",
        ROOT / "manuscript" / "Supplementary_Methods_v4_0.docx",
    ]
    for path in artifacts:
        checks.append(
            {
                "name": f"artifact_exists::{path.name}",
                "passed": path.exists() and path.stat().st_size > 0,
                "evidence": str(path.stat().st_size if path.exists() else 0),
            }
        )
    checks.extend(
        [
            {
                "name": "three_native_table_blocks",
                "passed": text.count("**Table ") == 3,
                "evidence": f"count={text.count('**Table ')}",
            },
            {
                "name": "five_embedded_figure_links",
                "passed": len(re.findall(r"!\[Figure \d+\]", text)) == 5,
                "evidence": (
                    f"count={len(re.findall(r'!\[Figure \d+\]', text))}"
                ),
            },
        ]
    )
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "manuscript": str(MAN),
        "checks": checks,
        "passed_all": all(c["passed"] for c in checks),
        "remaining_external_fields": [
            "author names and affiliations",
            "corresponding author",
            "institution-specific IRB wording",
            "CRediT roles",
            "funding and conflict-of-interest statements",
        ],
    }
    with (OUT / "final_integrity_audit.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed_all"]:
        raise SystemExit("Final integrity audit failed")


if __name__ == "__main__":
    main()
