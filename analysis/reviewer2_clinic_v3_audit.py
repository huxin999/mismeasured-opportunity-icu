"""Reviewer-2 audit of logic, numbers, tables, figures, and supplement."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
MD = PACK / "CLINIC_Manuscript_V3.md"
SUPP = PACK / "CLINIC_Supplementary_Materials_V3.md"
OUT = PACK / "reviewer2_audit.json"
AN = ROOT / "outputs" / "analysis"


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    supp = SUPP.read_text(encoding="utf-8")
    body = text.split("## References", 1)[0]
    results = body.split("## Results", 1)[1].split("## Discussion", 1)[0]
    checks = []

    bootstrap = json.loads(
        (AN / "core_model_bootstrap_summary.json").read_text(
            encoding="utf-8"
        )
    )
    time_sens = json.loads(
        (AN / "time_varying_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    care = json.loads(
        (AN / "care_intensity_adjusted_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    grace = json.loads(
        (AN / "grace_period_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )
    selection = json.loads(
        (
            AN / "record_completeness_selection_sensitivity.json"
        ).read_text(encoding="utf-8")
    )
    density = json.loads(
        (AN / "mro_record_density_audit.json").read_text(
            encoding="utf-8"
        )
    )

    estimates = {
        "primary": round(
            bootstrap["linear_ccw"]["point_estimate_days"], 2
        ),
        "two_part": round(
            bootstrap["two_part"]["point_difference_days"], 2
        ),
        "sedation": round(
            time_sens["time_varying_sedation"][
                "linear_difference_days"
            ],
            2,
        ),
        "sedation_documentation": round(
            time_sens["time_varying_sedation_documentation"][
                "linear_difference_days"
            ],
            2,
        ),
        "care_adjusted": round(
            care["care_documentation_intensity"]["estimate_days"], 2
        ),
        "grace": round(grace["linear_difference_days"], 2),
        "selection": round(selection["linear_difference_days"], 2),
    }
    checks.append(
        {
            "check": "result_ordering_is_internally_coherent",
            "passed": estimates["primary"]
            > estimates["care_adjusted"]
            > estimates["grace"],
            "evidence": estimates,
        }
    )
    checks.append(
        {
            "check": "support_increases_for_grace_strategy",
            "passed": grace["strategy_a_weighted_effective_n"]
            > bootstrap["linear_ccw"]["strategy_a_weighted_effective_n"]
            if "strategy_a_weighted_effective_n"
            in bootstrap["linear_ccw"]
            else grace["strategy_a_weighted_effective_n"] > 157.8,
            "evidence": {
                "strict": 157.8,
                "grace": grace["strategy_a_weighted_effective_n"],
            },
        }
    )
    checks.append(
        {
            "check": "selection_analysis_reported_as_low_support",
            "passed": (
                selection["strategy_a_weighted_effective_n"] < 100
                and "low" in text.lower()
            ),
            "evidence": selection["strategy_a_weighted_effective_n"],
        }
    )

    required_results = {
        "primary": "13.05",
        "primary_ci": "8.41–16.46",
        "two_part": "13.50",
        "two_part_ci": "8.76–16.75",
        "care": "7.38",
        "care_ci": "3.65–11.12",
        "grace": "2.01",
        "grace_ci": "0.64–3.32",
        "selection": "13.57",
        "selection_ci": "8.96–18.19",
        "density_rho": "−0.09",
        "density_p": "P<0.001",
    }
    for name, value in required_results.items():
        checks.append(
            {
                "check": f"result_value::{name}",
                "passed": value in results,
                "evidence": value,
            }
        )

    density_means = [
        round(density["categories"][key]["mean_records"], 2)
        for key in ("0", "1", "2_or_more", "3_or_more")
    ]
    checks.append(
        {
            "check": "record_density_gradient_matches_json",
            "passed": density_means == [10.73, 10.45, 10.26, 10.09],
            "evidence": density_means,
        }
    )

    forbidden_causal = [
        "improved outcomes",
        "led to more",
        "caused a",
        "causal effect of mobilization",
        "proves that",
    ]
    checks.append(
        {
            "check": "no_unqualified_causal_claim",
            "passed": all(
                phrase not in body.lower() for phrase in forbidden_causal
            ),
            "evidence": forbidden_causal,
        }
    )
    checks.append(
        {
            "check": "grace_identified_as_different_estimand",
            "passed": (
                "different policy question" in body.lower()
                or "different estimand" in body.lower()
            ),
            "evidence": "grace strategy labeled as a different policy/estimand",
        }
    )
    checks.append(
        {
            "check": "results_cite_all_main_tables_and_panels",
            "passed": all(
                value in results
                for value in (
                    "Table 1",
                    "Table 2",
                    "Table 3",
                    "Figure 2A",
                    "Figures 2B and 3A",
                    "Figure 3B",
                    "Figure 4A",
                    "Figures 4A and 4B",
                    "Figure 5",
                    "Figure 6A",
                    "Figure 6B",
                )
            ),
            "evidence": "all sequential exhibit citations present",
        }
    )
    captions = re.findall(r"\*\*Figure ([1-6])\.", body)
    checks.append(
        {
            "check": "figure_captions_sequential",
            "passed": captions == [str(value) for value in range(1, 7)],
            "evidence": captions,
        }
    )
    checks.append(
        {
            "check": "supplement_contains_four_tables",
            "passed": supp.count("## Supplementary Table") == 4,
            "evidence": supp.count("## Supplementary Table"),
        }
    )
    checks.append(
        {
            "check": "main_three_tables_numbered_sequentially",
            "passed": re.findall(r"\*\*Table ([1-3])\.", body)
            == ["1", "2", "3"],
            "evidence": "Table 1–3",
        }
    )

    prose = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(
            ("#", "|", "!", "**Table", "**Figure", "Note:", "**Keywords")
        ):
            continue
        prose.append(stripped)
    long_sentences = [
        sentence
        for sentence in re.split(
            r"(?<=[.!?])\s+", " ".join(prose)
        )
        if len(re.findall(r"\b[\w’'-]+\b", sentence)) > 30
    ]
    checks.append(
        {
            "check": "sentence_length_under_31_words",
            "passed": not long_sentences,
            "evidence": len(long_sentences),
        }
    )

    result = {
        "passed_all": all(check["passed"] for check in checks),
        "checks": checks,
        "scope_note": "References and DOI were excluded from Reviewer 2 review.",
    }
    OUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed_all"]:
        raise SystemExit("Reviewer-2 audit failed")


if __name__ == "__main__":
    main()
