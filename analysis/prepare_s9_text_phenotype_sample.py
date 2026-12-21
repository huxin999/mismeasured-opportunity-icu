"""Prepare a deterministic 250-stay S9 annotation frame.

The installed MIMIC-IV release contains only hosp/ and icu/ modules; the note
module is not present. This script therefore prepares the sampling frame and
annotation template but cannot extract note text locally.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stay = pd.read_parquet(DERIVED / "final_main_analysis_stay.parquet")
    frame = stay.copy()
    frame["sampling_stratum"] = (
        frame["admission_location"].fillna("MISSING")
        + "|"
        + frame["mro_days"].astype(int).clip(upper=3).astype(str)
    )
    rng = np.random.default_rng(20261220)
    frame["sample_priority"] = rng.random(len(frame))
    sample = (
        frame.sort_values(["sampling_stratum", "sample_priority"])
        .groupby("sampling_stratum", group_keys=False)
        .head(max(1, int(np.ceil(250 / frame["sampling_stratum"].nunique()))))
        .head(250)
        .sort_values("sample_priority")
        .head(250)
        .copy()
    )
    # If stratum rounding produced fewer than 250, fill deterministically.
    if len(sample) < 250:
        remaining = frame.loc[~frame["stay_id"].isin(sample["stay_id"])]
        sample = pd.concat(
            [sample, remaining.nsmallest(250 - len(sample), "sample_priority")],
            ignore_index=True,
        )
    sample["s9_subject_id"] = sample["subject_id"]
    sample["s9_hadm_id"] = sample["hadm_id"]
    sample["s9_stay_id"] = sample["stay_id"]
    sample["annotator_1_living"] = ""
    sample["annotator_1_mobility"] = ""
    sample["annotator_2_living"] = ""
    sample["annotator_2_mobility"] = ""
    sample["adjudicated_living"] = ""
    sample["adjudicated_mobility"] = ""
    sample["notes"] = ""
    sample.to_parquet(DERIVED / "s9_text_annotation_sample_250.parquet", index=False)
    sample[
        [
            "s9_subject_id",
            "s9_hadm_id",
            "s9_stay_id",
            "admission_location",
            "mro_days",
            "annotator_1_living",
            "annotator_1_mobility",
            "annotator_2_living",
            "annotator_2_mobility",
            "adjudicated_living",
            "adjudicated_mobility",
            "notes",
        ]
    ].to_csv(
        OUT / "s9_text_annotation_template.csv",
        index=False,
        encoding="utf-8-sig",
    )
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sample_n": len(sample),
        "deterministic_seed": 20261220,
        "local_note_module_available": False,
        "status": (
            "sampling frame ready; discharge-note text unavailable in installed "
            "MIMIC-IV release, so annotation and kappa cannot run locally"
        ),
        "required_annotators": 2,
        "required_kappa_to_activate_adjusted_sensitivity": 0.70,
    }
    with (OUT / "s9_text_phenotype_sample_summary.json").open(
        "w", encoding="utf-8"
    ) as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
