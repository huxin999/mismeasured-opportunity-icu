"""Unit checks for the recording-anchored DAOOH envelope."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from audit_daooh90_nursing_envelope import window_bounds  # noqa: E402


class NursingEnvelopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.t0 = pd.Timestamp("2030-01-01 00:00")

    def test_no_facility_discharge_makes_bounds_equal(self) -> None:
        admissions = [
            (
                1,
                self.t0,
                self.t0 + pd.Timedelta(days=10),
                "HOME",
            )
        ]
        result = window_bounds(
            self.t0,
            90,
            pd.NaT,
            admissions,
            index_hadm_id=1,
        )
        self.assertEqual(result["envelope_upper"], 80.0)
        self.assertEqual(result["envelope_lower"], 80.0)
        self.assertEqual(result["envelope_width"], 0.0)

    def test_facility_after_index_discharge_without_readmission(self) -> None:
        admissions = [
            (
                1,
                self.t0,
                self.t0 + pd.Timedelta(days=10),
                "SKILLED NURSING FACILITY",
            )
        ]
        result = window_bounds(
            self.t0,
            90,
            pd.NaT,
            admissions,
            index_hadm_id=1,
        )
        self.assertEqual(result["envelope_upper"], 80.0)
        self.assertEqual(result["envelope_lower"], 0.0)
        self.assertEqual(result["nursing_forced_days"], 80.0)

    def test_readmission_ends_facility_and_discharge_home_resets_state(self) -> None:
        admissions = [
            (
                1,
                self.t0,
                self.t0 + pd.Timedelta(days=10),
                "SKILLED NURSING FACILITY",
            ),
            (
                2,
                self.t0 + pd.Timedelta(days=20),
                self.t0 + pd.Timedelta(days=25),
                "HOME",
            ),
        ]
        result = window_bounds(
            self.t0,
            90,
            pd.NaT,
            admissions,
            index_hadm_id=1,
        )
        self.assertEqual(result["acute_days"], 15.0)
        self.assertEqual(result["nursing_forced_days"], 10.0)
        self.assertEqual(result["envelope_upper"], 75.0)
        self.assertEqual(result["envelope_lower"], 65.0)

    def test_second_facility_discharge_creates_new_forced_interval(self) -> None:
        admissions = [
            (
                1,
                self.t0,
                self.t0 + pd.Timedelta(days=10),
                "HOME",
            ),
            (
                2,
                self.t0 + pd.Timedelta(days=20),
                self.t0 + pd.Timedelta(days=25),
                "REHAB",
            ),
        ]
        result = window_bounds(
            self.t0,
            90,
            pd.NaT,
            admissions,
            index_hadm_id=1,
        )
        self.assertEqual(result["acute_days"], 15.0)
        self.assertEqual(result["nursing_forced_days"], 65.0)
        self.assertEqual(result["envelope_upper"], 75.0)
        self.assertEqual(result["envelope_lower"], 10.0)

    def test_death_truncates_both_bounds(self) -> None:
        admissions = [
            (
                1,
                self.t0,
                self.t0 + pd.Timedelta(days=10),
                "SKILLED NURSING FACILITY",
            )
        ]
        death = self.t0 + pd.Timedelta(days=30)
        result = window_bounds(
            self.t0,
            90,
            death,
            admissions,
            index_hadm_id=1,
        )
        self.assertEqual(result["alive_days"], 30.0)
        self.assertEqual(result["envelope_upper"], 20.0)
        self.assertEqual(result["envelope_lower"], 0.0)


if __name__ == "__main__":
    unittest.main()
