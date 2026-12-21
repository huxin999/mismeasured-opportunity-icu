"""Apply Reviewer-1 consistency and citation corrections to Humanized V3."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "manuscript" / "CLINIC_RULES_V3"
SOURCE = PACK / "CLINIC_Manuscript_V3_Humanized_F4Updated.docx"
OUTPUT = PACK / "CLINIC_Manuscript_V3_Humanized_Reviewer1_Revised.docx"
LOG = ROOT / "analysis" / "reviewer1_revision_log.json"

changes: list[dict[str, object]] = []


def replace_once_in_paragraph(paragraph, old: str, new: str, location: str) -> None:
    matches = [run for run in paragraph.runs if old in run.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"{location}: expected one run containing the target; found {len(matches)}"
        )
    run = matches[0]
    updated = run.text.replace(old, new, 1)
    run.text = updated
    changes.append(
        {
            "location": location,
            "old": old,
            "new": new,
            "category": "text-or-citation",
        }
    )


def replace_table_cell(table, row: int, col: int, old: str, new: str, location: str) -> None:
    cell = table.cell(row, col)
    if cell.text != old:
        raise RuntimeError(f"{location}: unexpected cell text {cell.text!r}")
    paragraph = cell.paragraphs[0]
    replace_once_in_paragraph(paragraph, old, new, location)


def set_run_text(paragraph, run_index: int, expected: str, new: str, location: str) -> None:
    run = paragraph.runs[run_index]
    if run.text != expected:
        raise RuntimeError(
            f"{location}: run {run_index} is {run.text!r}, expected {expected!r}"
        )
    run.text = new
    changes.append(
        {
            "location": location,
            "old": expected,
            "new": new,
            "category": "citation-range",
        }
    )


def main() -> None:
    shutil.copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)
    p = document.paragraphs

    # Abstract: distinguish the full-cohort G1 proportion from selection into the
    # record-complete cohort while preserving the abstract word count.
    replace_once_in_paragraph(
        p[3],
        "A 51.21% documentation gate selected the record-complete cohort.",
        "Full-cohort documentation was 51.21%, triggering the record-complete restriction.",
        "Abstract, Methods",
    )
    replace_once_in_paragraph(
        p[4],
        "Among 3,699 candidate days",
        "Of 3,699 candidate days",
        "Abstract, Results",
    )

    # Introduction: align each citation with the source it actually supports.
    replace_once_in_paragraph(
        p[8],
        "Guidelines and systematic reviews describe heterogeneous evidence and incomplete dose reporting ",
        "Clinical practice guidelines synthesize evidence and recommendations for mobility and related ICU care ",
        "Introduction, paragraph 1",
    )
    replace_once_in_paragraph(
        p[8],
        "Safety criteria and implementation studies support structured mobilization within defined limits ",
        "Systematic reviews support mobilization and rehabilitation while emphasizing safety and heterogeneous evidence ",
        "Introduction, paragraph 1",
    )
    replace_once_in_paragraph(
        p[10],
        "Structured mobility programs show that ward-based practice can be standardized ",
        "Expert consensus recommendations define safety criteria for active mobilization of mechanically ventilated adults ",
        "Introduction, paragraph 3",
    )

    # Reporting statements: STROBE belongs to reference 21; RECORD and RECORD-PE
    # belong to references 22-23.
    replace_once_in_paragraph(
        p[14],
        "Reporting followed Strengthening the Reporting of Observational Studies in Epidemiology (STROBE), REporting of studies Conducted using Observational Routinely-collected health Data for PharmacoEpidemiology (RECORD-PE), and target-trial recommendations ",
        "Reporting followed Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) statement principles ",
        "Methods, reporting",
    )
    replace_once_in_paragraph(
        p[14],
        ". The data extensions followed RECORD and RECORD-PE principles ",
        ". Data-extension reporting followed the REporting of studies Conducted using Observational Routinely-collected health Data (RECORD) statement and its pharmacoepidemiology extension (RECORD-PE) ",
        "Methods, reporting",
    )

    # Define abbreviations and units at first substantive use.
    replace_once_in_paragraph(
        p[17],
        "ECMO cannulation represented extracorporeal membrane oxygenation exposure.",
        "Extracorporeal membrane oxygenation (ECMO) cannulation represented exposure.",
        "Methods, exclusions",
    )
    replace_once_in_paragraph(
        p[18],
        "required a 229321 Johns Hopkins Highest Level of Mobility record on at least 40% of candidate ICU days",
        "required a Johns Hopkins Highest Level of Mobility (JH-HLM) record with code 229321 on at least 40% of candidate ICU days",
        "Methods, record completeness",
    )
    replace_once_in_paragraph(
        p[18],
        "independent mobility fields and PT/OT orders",
        "independent mobility fields and physical therapy/occupational therapy (PT/OT) orders",
        "Methods, record completeness",
    )
    replace_once_in_paragraph(
        p[21],
        "heart rate ≤150, lactate ≤4 mmol/L and norepinephrine equivalent ≤0.2 mcg/kg/min.",
        "heart rate ≤150 beats/min, lactate ≤4 mmol/L and norepinephrine equivalent ≤0.2 mcg/kg/min.",
        "Methods, TEAM 8-hour construct",
    )
    replace_once_in_paragraph(
        p[21],
        "They also required FiO2 ≤0.60, PEEP ≤16 cmH2O, respiratory rate ≤45 and SpO2 ≥90.",
        "They also required fraction of inspired oxygen (FiO2) ≤0.60, positive end-expiratory pressure (PEEP) ≤16 cmH2O, respiratory rate ≤45 breaths/min and peripheral oxygen saturation (SpO2) ≥90%.",
        "Methods, TEAM 8-hour construct",
    )
    replace_once_in_paragraph(
        p[30],
        "from ICU entry through day 90.",
        "from ICU entry through day 90 (DAOOH90).",
        "Methods, outcome",
    )
    replace_once_in_paragraph(
        p[31],
        "unknown alive days after SNF, rehabilitation, or long-term care discharge",
        "unknown alive days after skilled nursing facility (SNF), rehabilitation, or long-term care discharge",
        "Methods, nursing envelope",
    )
    replace_once_in_paragraph(
        p[43],
        "We built ICU-day measures from hourly bins for RASS, GCS, MAP, lactate,",
        "We built ICU-day measures from hourly bins for the Richmond Agitation-Sedation Scale (RASS), Glasgow Coma Scale (GCS), mean arterial pressure (MAP), lactate,",
        "Methods, post hoc analyses",
    )

    # Combine adjacent superscripts into readable ranges and align wording with
    # references 24-25.
    replace_once_in_paragraph(
        p[40],
        "Target-trial and sustained-strategy methods guided clone construction ",
        "Target-trial design and specification principles guided clone construction ",
        "Methods, statistical analysis",
    )
    set_run_text(p[40], 4, "24", "24–25", "Methods citation 24-25")
    set_run_text(p[40], 9, "25", "", "Methods citation 24-25")
    set_run_text(p[40], 15, "26", "26–27", "Methods citation 26-27")
    set_run_text(p[40], 20, "27", "", "Methods citation 26-27")
    set_run_text(p[40], 38, "30", "30–31", "Methods citation 30-31")
    set_run_text(p[40], 43, "31", "", "Methods citation 30-31")

    # Add missing body references to Figure 1 and Tables 2 and 4.
    replace_once_in_paragraph(
        p[48],
        "The main cohort included 2,706 stays",
        "Figure 1 summarizes the analysis sequence. The main cohort included 2,706 stays",
        "Results, cohort",
    )
    replace_once_in_paragraph(
        p[49],
        "These patterns support state discrimination while exposing cross-field documentation discordance.",
        "These patterns support state discrimination while exposing cross-field documentation discordance (Table 4).",
        "Results, structured validation",
    )
    replace_once_in_paragraph(
        p[49],
        "standing/walking RN goal",
        "standing/walking registered nurse (RN) goal",
        "Results, structured validation",
    )
    replace_once_in_paragraph(
        p[50],
        "The comparison was every-candidate-day documentation versus natural practice.",
        "The comparison was every-candidate-day documentation versus natural practice (Table 2).",
        "Results, primary estimate",
    )
    replace_once_in_paragraph(
        p[50],
        "Maximum absolute weighted covariate imbalance was SMD 0.12.",
        "Maximum absolute weighted covariate imbalance was standardized mean difference (SMD) 0.12.",
        "Results, balance",
    )

    # Figure 4A/B do not display the S2a/S2b/S2c/S6 estimates.
    replace_once_in_paragraph(
        p[51],
        "(Table 3; Figures 4A and 4B).",
        "(Table 3).",
        "Results, exposure-definition sensitivities",
    )

    # Distinguish full-cohort G1 from the proportion entering the main cohort.
    replace_once_in_paragraph(
        p[58],
        "The G1 gate selected the record-complete half of TEAM-candidate stays at 51.21%. This selection limits transportability.",
        "The full-cohort G1 proportion was 51.21%, triggering restriction to the 2,706-stay record-complete cohort (50.46% of TEAM-candidate stays). This restriction limits transportability.",
        "Discussion, exposure definition",
    )

    # The final two citations were adjacent in reverse order and rendered as 21.
    set_run_text(p[63], 65, "2", "1–2", "Discussion citation 1-2")
    set_run_text(p[63], 74, "1", "", "Discussion citation 1-2")

    replace_once_in_paragraph(
        p[65],
        "First-day SOFA assigned cardiovascular score 3",
        "First-day Sequential Organ Failure Assessment (SOFA) assigned cardiovascular score 3",
        "Limitations, confounding",
    )

    # Replace undefined or outdated internal labels in the tables.
    table2 = document.tables[1]
    replace_table_cell(
        table2,
        5,
        0,
        "CCW weighted linear strategy difference",
        "Clone-censor-weight weighted linear strategy difference",
        "Table 2, row 6",
    )
    replace_table_cell(
        table2,
        3,
        3,
        "D06 trigger met",
        "Dual-outcome trigger met",
        "Table 2, row 4",
    )
    replace_table_cell(
        table2,
        4,
        3,
        "D06 trigger met",
        "Dual-outcome trigger met",
        "Table 2, row 5",
    )

    table3 = document.tables[2]
    replace_table_cell(
        table3,
        5,
        0,
        "Missed turning-days negative control",
        "Missed turning-days documentation diagnostic",
        "Table 3, row 6",
    )
    replace_table_cell(
        table3,
        6,
        0,
        "Missed oral-care negative control",
        "Missed oral-care documentation diagnostic",
        "Table 3, row 7",
    )

    # Correct three bibliographic metadata errors confirmed by DOI registries.
    replace_once_in_paragraph(
        p[123],
        "2026;:aaoag326.",
        "2026:aaoag326.",
        "Reference 2",
    )
    replace_once_in_paragraph(
        p[152],
        "Li F, Thomas LE, Li F.",
        "Li F, Thomas LE.",
        "Reference 31",
    )
    replace_once_in_paragraph(
        p[159],
        "2018;3(3):CD010754.",
        "2018;12(12):CD010754.",
        "Reference 38",
    )

    document.save(OUTPUT)

    # Verify that every embedded media file, especially locked Figure 1, is
    # byte-identical to the source manuscript.
    import zipfile

    def media_hashes(path: Path) -> dict[str, str]:
        with zipfile.ZipFile(path) as archive:
            return {
                name: hashlib.sha256(archive.read(name)).hexdigest()
                for name in archive.namelist()
                if name.startswith("word/media/") and not name.endswith("/")
            }

    source_media = media_hashes(SOURCE)
    output_media = media_hashes(OUTPUT)
    if source_media != output_media:
        raise RuntimeError("Embedded media changed during Reviewer-1 revision")

    LOG.write_text(
        json.dumps(
            {
                "source": str(SOURCE),
                "output": str(OUTPUT),
                "changes": changes,
                "media_sha256_preserved": output_media,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved {OUTPUT}")
    print(f"Recorded {len(changes)} deterministic corrections in {LOG}")


if __name__ == "__main__":
    main()
