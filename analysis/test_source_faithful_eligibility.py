"""Unit checks for the source-aligned eligibility flag logic."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from build_source_faithful_eligibility import calculate_flags  # noqa: E402


def normal_rows(n: int = 12) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "stay_id": np.full(n, 1),
            "time_from_vent": np.arange(n),
            "recorded_hour": np.full(n, 12),
            "min_hr": np.full(n, 70.0),
            "max_hr": np.full(n, 90.0),
            "avg_map": np.full(n, 80.0),
            "max_sbp": np.full(n, 120.0),
            "min_rr": np.full(n, 15.0),
            "max_rr": np.full(n, 20.0),
            "min_spo2": np.full(n, 96.0),
            "min_fio2": np.full(n, 0.4),
            "min_peep": np.full(n, 5.0),
            "max_peep": np.full(n, 5.0),
            "lactate": np.full(n, 2.0),
            "ne_equivalent": np.full(n, 0.05),
            "paralytics_flag": np.zeros(n),
            "red_meds_flag": np.zeros(n),
            "tracheostomy_flag": np.zeros(n, dtype=bool),
        }
    )


class SourceFaithfulFlagTests(unittest.TestCase):
    def test_first_four_hours_are_never_eligible(self) -> None:
        result = calculate_flags(normal_rows())
        criteria = [
            "patel_flag",
            "team_flag",
            "all_green_no_red",
            "any_yellow_or_green_no_red",
        ]
        self.assertEqual(int(result.loc[result["time_from_vent"] < 4, criteria].sum().sum()), 0)
        self.assertTrue(bool(result.loc[result["time_from_vent"] == 4, "patel_flag"].iloc[0]))
        self.assertTrue(bool(result.loc[result["time_from_vent"] == 4, "team_flag"].iloc[0]))

    def test_patel_missing_map_fails_while_team_missing_map_passes(self) -> None:
        rows = normal_rows()
        rows["avg_map"] = np.nan
        result = calculate_flags(rows).set_index("time_from_vent")
        self.assertFalse(bool(result.loc[4, "patel_map_flag"]))
        self.assertFalse(bool(result.loc[4, "patel_flag"]))
        self.assertTrue(bool(result.loc[4, "team_flag"]))

    def test_team_rejects_large_six_hour_norepinephrine_rise(self) -> None:
        rows = normal_rows(11)
        rows["ne_equivalent"] = 0.10
        rows.loc[rows["time_from_vent"] == 10, "ne_equivalent"] = 0.15
        result = calculate_flags(rows).set_index("time_from_vent")
        self.assertAlmostEqual(result.loc[10, "last_ne_dose_last_6_hours"], 0.10)
        self.assertFalse(bool(result.loc[10, "team_ne_flag"]))
        self.assertFalse(bool(result.loc[10, "team_flag"]))

    def test_team_accepts_modest_six_hour_norepinephrine_change(self) -> None:
        rows = normal_rows(11)
        rows["ne_equivalent"] = 0.10
        rows.loc[rows["time_from_vent"] == 10, "ne_equivalent"] = 0.12
        result = calculate_flags(rows).set_index("time_from_vent")
        self.assertTrue(bool(result.loc[10, "team_ne_flag"]))
        self.assertTrue(bool(result.loc[10, "team_flag"]))

    def test_daytime_window_is_inclusive_08_to_16(self) -> None:
        rows = pd.concat(
            [
                normal_rows(9).iloc[[4]].assign(recorded_hour=7),
                normal_rows(9).iloc[[4]].assign(recorded_hour=8),
                normal_rows(9).iloc[[4]].assign(recorded_hour=16),
                normal_rows(9).iloc[[4]].assign(recorded_hour=17),
            ],
            ignore_index=True,
        )
        rows["stay_id"] = [1, 2, 3, 4]
        result = calculate_flags(rows).set_index("recorded_hour")
        self.assertFalse(bool(result.loc[7, "source_evaluation_gate"]))
        self.assertTrue(bool(result.loc[8, "source_evaluation_gate"]))
        self.assertTrue(bool(result.loc[16, "source_evaluation_gate"]))
        self.assertFalse(bool(result.loc[17, "source_evaluation_gate"]))

    def test_tracheostomy_and_paralysis_block_all_criteria(self) -> None:
        rows = normal_rows()
        rows.loc[rows["time_from_vent"] == 4, "tracheostomy_flag"] = True
        rows.loc[rows["time_from_vent"] == 5, "paralytics_flag"] = 1
        result = calculate_flags(rows).set_index("time_from_vent")
        criteria = [
            "patel_flag",
            "team_flag",
            "all_green_no_red",
            "any_yellow_or_green_no_red",
        ]
        self.assertEqual(int(result.loc[4, criteria].sum()), 0)
        self.assertEqual(int(result.loc[5, criteria].sum()), 0)


if __name__ == "__main__":
    unittest.main()
