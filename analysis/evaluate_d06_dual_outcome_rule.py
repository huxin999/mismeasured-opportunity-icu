"""Evaluate the author-locked D06 dual-outcome reporting rule."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "audit"


def main() -> None:
    source = pd.read_csv(
        OUTPUT / "preliminary_daooh_index_vs_system_difference.csv"
    )
    row = source.loc[source["window_days"] == 90].iloc[0]
    affected_pct = float(row["positive_pct"])
    mean_difference = float(row["mean_days_removed"])
    affected_trigger = affected_pct >= 10.0
    mean_trigger = mean_difference >= 1.0
    dual_reporting = affected_trigger or mean_trigger
    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "window_days": 90,
        "rule": {
            "affected_pct_threshold": 10.0,
            "mean_days_threshold": 1.0,
            "logic": "either threshold triggers dual main-table and abstract reporting",
        },
        "observed": {
            "affected_n": int(row["positive_n"]),
            "affected_pct": affected_pct,
            "mean_days_removed": mean_difference,
            "median_days_removed": float(row["median_days_removed"]),
        },
        "triggered": {
            "affected_pct": bool(affected_trigger),
            "mean_days": bool(mean_trigger),
        },
        "dual_reporting_required": bool(dual_reporting),
        "primary_outcome_remains": (
            "alive days outside observed in-system acute hospital"
        ),
        "do_not_switch_primary_to": "in-hospital-only days",
    }
    path = OUTPUT / "d06_dual_outcome_rule_evaluation.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
