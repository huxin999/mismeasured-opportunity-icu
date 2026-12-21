"""Unit checks for the TEAM 8-hour availability and window audit."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from build_team_8h_window_audit import capped_team_flags, extract_windows  # noqa: E402


def hourly_rows(n: int = 11) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "stay_id": np.full(n, 1),
            "time_from_vent": np.arange(n),
            "recorded_hour": np.full(n, 12),
            "max_hr": np.full(n, 90.0),
            "min_rr": np.full(n, 15.0),
            "max_rr": np.full(n, 20.0),
            "min_spo2": np.full(n, 96.0),
            "min_fio2": np.full(n, 0.4),
            "min_peep": np.full(n, 5.0),
            "max_peep": np.full(n, 5.0),
            "lactate_raw": np.full(n, 2.0),
            "ne_equivalent": np.full(n, 0.05),
            "paralytics_flag": np.zeros(n),
            "tracheostomy_flag": np.zeros(n, dtype=bool),
        }
    )


class TeamEightHourTests(unittest.TestCase):
    def test_hr_is_carried_for_eight_following_hours_then_missing_fails(self) -> None:
        rows = hourly_rows()
        rows["max_hr"] = np.nan
        rows.loc[rows["time_from_vent"] == 0, "max_hr"] = 100.0
        result = capped_team_flags(rows).set_index("time_from_vent")
        self.assertEqual(result.loc[8, "max_hr"], 100.0)
        self.assertTrue(bool(result.loc[8, "team_8h_eligible_hour"]))
        self.assertTrue(pd.isna(result.loc[9, "max_hr"]))
        self.assertFalse(bool(result.loc[9, "team_8h_eligible_hour"]))

    def test_one_component_with_no_recent_evidence_blocks_hour(self) -> None:
        rows = hourly_rows()
        rows["min_fio2"] = np.nan
        result = capped_team_flags(rows).set_index("time_from_vent")
        self.assertFalse(bool(result.loc[4, "team_8h_eligible_hour"]))

    def test_four_hour_window_wholly_inside_one_icu_day(self) -> None:
        start = pd.Timestamp("2020-01-01 00:00")
        frame = pd.DataFrame(
            {
                "stay_id": [1] * 4,
                "intime": [start] * 4,
                "outtime": [start + pd.Timedelta(days=2)] * 4,
                "bin_start": pd.date_range("2020-01-01 08:00", periods=4, freq="h"),
                "team_8h_eligible_hour": [True] * 4,
            }
        )
        windows, counts = extract_windows(frame, 4)
        self.assertEqual(counts["same_bin"], 1)
        self.assertEqual(counts["cross_bin"], 0)
        self.assertEqual(windows, [(1, 1, "same_bin")])

    def test_four_hour_window_crossing_icu_bin_boundary_is_classified(self) -> None:
        frame = pd.DataFrame(
            {
                "stay_id": [1] * 4,
                "intime": [pd.Timestamp("2019-12-31 10:00")] * 4,
                "outtime": [pd.Timestamp("2020-01-02 10:00")] * 4,
                "bin_start": pd.date_range("2020-01-01 08:00", periods=4, freq="h"),
                "team_8h_eligible_hour": [True] * 4,
            }
        )
        windows, counts = extract_windows(frame, 4)
        self.assertEqual(counts["same_bin"], 0)
        self.assertEqual(counts["cross_bin"], 1)
        self.assertEqual(windows, [(1, 2, "cross_bin")])


if __name__ == "__main__":
    unittest.main()
