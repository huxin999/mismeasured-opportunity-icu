"""Reviewer-1 deterministic audit for the CLINIC V3 manuscript."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_V3"
MD = PACK / "CLINIC_Manuscript_V3.md"
SUPP = PACK / "CLINIC_Supplementary_Materials_V3.md"
OUT = PACK / "reviewer1_audit.json"


def require_string(text: str, value: str, name: str, checks: list) -> None:
    checks.append(
        {"check": name, "passed": value in text, "evidence": value}
    )


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    supp = SUPP.read_text(encoding="utf-8")
    body_before_tables = text.split("## Tables", 1)[0]
    body = text.split("## References", 1)[0]
    checks = []

    required = {
        "cohort_n": "5,363 TEAM-eligible stays",
        "main_n": "2,706",
        "g1": "51.21%",
        "eligible_days": "3,699",
        "s1_days": "3,336",
        "acute_mean": "53.17",
        "index_mean": "55.35",
        "dual_affected": "22.51%",
        "dual_days": "2.02",
        "envelope_width": "25.49",
        "primary": "13.05",
        "primary_low": "8.41",
        "primary_high": "16.46",
        "two_part": "13.50",
        "two_part_low": "8.76",
        "two_part_high": "16.75",
        "time_sedation": "13.18",
        "time_expanded": "13.02",
        "care_adjusted": "7.38",
        "care_low": "3.65",
        "care_high": "11.12",
        "grace": "2.01",
        "grace_low": "0.64",
        "grace_high": "3.32",
        "selection": "13.57",
        "selection_low": "8.96",
        "selection_high": "18.19",
        "grace_ess": "1,044.8",
        "primary_ess": "157.8",
        "selection_ess": "68.0",
    }
    for name, value in required.items():
        require_string(text, value, f"main_value::{name}", checks)

    citation_sequence = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", body_before_tables):
        citation_sequence.extend(int(value) for value in group.split(","))
    first_seen = []
    for number in citation_sequence:
        if number not in first_seen:
            first_seen.append(number)
    checks.append(
        {
            "check": "citations_ordered_by_first_appearance",
            "passed": first_seen == list(range(1, 46)),
            "evidence": first_seen,
        }
    )
    discussion = body.split("## Discussion", 1)[1].split("## Conclusions", 1)[0]
    discussion_refs = []
    for group in re.findall(r"\[([0-9]+(?:,[0-9]+)*)\]", discussion):
        discussion_refs.extend(int(value) for value in group.split(","))
    checks.append(
        {
            "check": "discussion_uses_at_least_15_references",
            "passed": len(set(discussion_refs)) >= 15,
            "evidence": len(set(discussion_refs)),
        }
    )

    with (PACK / "references_verified_pubmed.csv").open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        refs = list(csv.DictReader(handle))
    dois = [row["doi"].lower() for row in refs]
    checks.extend(
        [
            {
                "check": "reference_count_45",
                "passed": len(refs) == 45,
                "evidence": len(refs),
            },
            {
                "check": "reference_dois_unique",
                "passed": len(dois) == len(set(dois)),
                "evidence": len(set(dois)),
            },
            {
                "check": "all_reference_dois_have_handle_verification",
                "passed": all(
                    "true" in row.get("doi_verification", "").lower()
                    for row in refs
                ),
                "evidence": "doi_verification field for every row",
            },
            {
                "check": "all_45_references_listed",
                "passed": len(
                    re.findall(r"(?m)^\d+\.\s", text.split("## References", 1)[1])
                )
                == 45,
                "evidence": "numbered reference paragraphs",
            },
        ]
    )

    source_an = ROOT / "outputs" / "analysis"
    bootstrap = json.loads(
        (source_an / "core_model_bootstrap_summary.json").read_text(
            encoding="utf-8"
        )
    )
    time_sens = json.loads(
        (source_an / "time_varying_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    care_sens = json.loads(
        (source_an / "care_intensity_adjusted_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    grace_sens = json.loads(
        (source_an / "grace_period_ccw_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )
    selection_sens = json.loads(
        (
            source_an
            / "record_completeness_selection_sensitivity.json"
        ).read_text(encoding="utf-8")
    )
    temporal_sens = json.loads(
        (source_an / "temporal_consistency_sensitivity.json").read_text(
            encoding="utf-8"
        )
    )["models"]
    derived = {
        "primary_estimate": f"{bootstrap['linear_ccw']['point_estimate_days']:.2f}",
        "primary_ci": (
            f"{bootstrap['linear_ccw']['ci_95'][0]:.2f}–"
            f"{bootstrap['linear_ccw']['ci_95'][1]:.2f}"
        ),
        "two_part_estimate": f"{bootstrap['two_part']['point_difference_days']:.2f}",
        "two_part_ci": (
            f"{bootstrap['two_part']['difference_ci_95'][0]:.2f}–"
            f"{bootstrap['two_part']['difference_ci_95'][1]:.2f}"
        ),
        "sedation": f"{time_sens['time_varying_sedation']['linear_difference_days']:.2f}",
        "sedation_documentation": f"{time_sens['time_varying_sedation_documentation']['linear_difference_days']:.2f}",
        "care_adjusted": f"{care_sens['care_documentation_intensity']['estimate_days']:.2f}",
        "grace": f"{grace_sens['linear_difference_days']:.2f}",
        "grace_bootstrap_ci": (
            f"{grace_sens['bootstrap_ci_low']:.2f}–"
            f"{grace_sens['bootstrap_ci_high']:.2f}"
        ),
        "selection": f"{selection_sens['linear_difference_days']:.2f}",
        "selection_ci": (
            f"{selection_sens['model_cluster_ci_low']:.2f}–"
            f"{selection_sens['model_cluster_ci_high']:.2f}"
        ),
        "early_era": f"{temporal_sens['earlier_eras_2008_2013']['estimate_days']:.2f}",
        "late_era": f"{temporal_sens['later_eras_2014_2022']['estimate_days']:.2f}",
    }
    derived_expected = {
        "primary_estimate": "13.05",
        "primary_ci": "8.41–16.46",
        "two_part_estimate": "13.50",
        "two_part_ci": "8.76–16.75",
        "sedation": "13.18",
        "sedation_documentation": "13.02",
        "care_adjusted": "7.38",
        "grace": "2.01",
        "grace_bootstrap_ci": "0.64–3.32",
        "selection": "13.57",
        "selection_ci": "8.96–18.19",
        "early_era": "10.66",
        "late_era": "12.94",
    }
    checks.append(
        {
            "check": "manuscript_matches_analysis_json_rounding",
            "passed": derived == derived_expected,
            "evidence": {
                "derived": derived,
                "expected": derived_expected,
            },
        }
    )

    figure_captions = re.findall(r"\*\*Figure ([1-6])\.", text)
    table_captions = re.findall(r"\*\*Table ([1-3])\.", text)
    checks.extend(
        [
            {
                "check": "six_figures_numbered_in_order",
                "passed": figure_captions == [str(x) for x in range(1, 7)],
                "evidence": figure_captions,
            },
            {
                "check": "three_main_tables_numbered_in_order",
                "passed": table_captions == ["1", "2", "3"],
                "evidence": table_captions,
            },
            {
                "check": "results_cite_all_tables",
                "passed": all(
                    f"Table {number}" in body.split("## Results", 1)[1].split(
                        "## Discussion", 1
                    )[0]
                    for number in (1, 2, 3)
                ),
                "evidence": "Tables 1–3 cited in Results",
            },
            {
                "check": "results_cite_figures_covering_all_panels",
                "passed": all(
                    needle
                    in body.split("## Results", 1)[1].split(
                        "## Discussion", 1
                    )[0]
                    for needle in (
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
                "evidence": "all figure panels cited in Results",
            },
        ]
    )

    prose = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(
            ("#", "|", "!", "**Table", "**Figure", "Note:", "**Keywords")
        ):
            continue
        prose.append(stripped)
    sentences = [
        value.strip()
        for value in re.split(
            r"(?<=[.!?])\s+", " ".join(prose)
        )
        if value.strip()
    ]
    long_sentences = [
        value
        for value in sentences
        if len(re.findall(r"\b[\w’'-]+\b", value)) > 30
    ]
    abstract = body.split("## Abstract", 1)[1].split("**Keywords:**", 1)[0]
    checks.extend(
        [
            {
                "check": "abstract_250_words",
                "passed": len(re.findall(r"\b[\w’'-]+\b", abstract)) <= 250,
                "evidence": len(re.findall(r"\b[\w’'-]+\b", abstract)),
            },
            {
                "check": "no_sentence_over_30_words",
                "passed": not long_sentences,
                "evidence": {
                    "sentences": len(sentences),
                    "over_30": len(long_sentences),
                },
            },
            {
                "check": "two_decimal_mro_precision",
                "passed": all(
                    value not in text
                    for value in ("1.233", "0.695", "SMD 0.118")
                ),
                "evidence": "1.23 (SD 0.70); SMD 0.12",
            },
            {
                "check": "supplement_two_decimal_smd_precision",
                "passed": all(
                    value not in supp
                    for value in ("0.118", "0.165", "0.670")
                ),
                "evidence": "0.12, 0.17, 0.67",
            },
            {
                "check": "no_unresolved_citation_keys",
                "passed": "[@ref" not in text,
                "evidence": "none",
            },
            {
                "check": "no_em_dash",
                "passed": "—" not in body,
                "evidence": body.count("—"),
            },
        ]
    )

    result = {
        "passed_all": all(check["passed"] for check in checks),
        "checks": checks,
        "unresolved_external_items": [
            "author-confirmed CRediT statement",
            "funding information",
            "author-specific competing-interest disclosures",
            "institution-specific ethics wording",
            "public GitHub repository URL",
        ],
    }
    OUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed_all"]:
        raise SystemExit("Reviewer-1 audit failed")


if __name__ == "__main__":
    main()
