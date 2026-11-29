"""Conservation, band-boundary and CLI checks for the heat-rejection audit."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from thermal import audit, compare_interruption


ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "examples/thermal-profiles.json"


class ThermalTests(unittest.TestCase):
    def setUp(self):
        document = json.loads(PROFILES.read_text(encoding="utf-8"))
        self.settings = document["settings"]
        self.earth, self.moon, self.mars = document["profiles"]

    def run_audit(self, profile, cycles=30, **kwargs):
        return audit(self.settings, profile, cycles, trace=True, **kwargs)

    def test_heat_content_balance(self):
        for profile in (self.earth, self.moon, self.mars):
            original = copy.deepcopy(profile)
            run = self.run_audit(profile)
            capacity = self.settings["heat_capacity_kwh_per_c"]
            floor = self.settings["temperature_min_c"] * capacity
            for row in run["intervals"]:
                self.assertAlmostEqual(
                    row["temperature_start_c"] * capacity + row["generated_kwh"],
                    row["temperature_end_c"] * capacity + row["rejected_kwh"])
                self.assertGreaterEqual(row["temperature_end_c"] * capacity, floor - 1e-9)
                self.assertLessEqual(row["rejected_kwh"], row["rejection_capacity_kwh"])
            self.assertAlmostEqual(
                run["heat"]["generated_kwh"],
                run["totals"]["crew_heat_kwh"] + run["totals"]["equipment_heat_kwh"]
                + run["totals"]["grow_light_heat_kwh"])
            self.assertEqual(profile, original)

    def test_site_behaviors(self):
        earth = self.run_audit(self.earth)
        self.assertIsNone(earth["first_over_temperature_hour"])
        self.assertIsNone(earth["first_under_temperature_hour"])
        self.assertEqual(earth["temperature"]["final_c"], 21)
        self.assertEqual(earth["heat"]["unmet_rejection_kwh"], 0)
        moon = self.run_audit(self.moon)
        self.assertEqual(moon["first_over_temperature_hour"], 144)
        self.assertEqual(moon["over_temperature_intervals"], 48)
        self.assertAlmostEqual(moon["temperature"]["final_c"], 45.0)
        self.assertGreater(moon["heat"]["unmet_rejection_kwh"], 0)
        mars = self.run_audit(self.mars)
        self.assertIsNone(mars["first_under_temperature_hour"])
        self.assertAlmostEqual(mars["temperature"]["min_c"], 18.0)
        self.assertAlmostEqual(mars["temperature"]["final_c"], 18.0)

    def test_rejection_cannot_cool_below_the_band_floor(self):
        cold = copy.deepcopy(self.earth)
        cold["steps"] = [dict(self.earth["steps"][0], rejection_capacity_kwh=100)]
        run = self.run_audit(cold, cycles=1)
        row = run["intervals"][0]
        self.assertAlmostEqual(row["temperature_end_c"], self.settings["temperature_min_c"])
        self.assertIsNone(run["first_under_temperature_hour"])

    def test_interruption_comparison(self):
        result = compare_interruption(self.settings, self.earth, 30, 0, 24, trace=True)
        self.assertEqual(result["interruption_hours"], {"start": 0, "end": 24})
        self.assertAlmostEqual(result["peak_temperature_delta_c"], 5.3)
        self.assertEqual(result["interrupted"]["first_over_temperature_hour"], 12)
        self.assertAlmostEqual(result["additional_unmet_rejection_kwh"], 35.4)
        self.assertEqual(result["baseline"]["heat"]["unmet_rejection_kwh"], 0)
        for row in result["interrupted"]["intervals"][:2]:
            self.assertEqual(row["rejected_kwh"], 0)
        with self.assertRaises(ValueError):
            compare_interruption(self.settings, self.earth, 30, 6, 18)
        with self.assertRaises(ValueError):
            compare_interruption(self.settings, self.earth, 30, 12, 12)
        with self.assertRaises(ValueError):
            compare_interruption(self.settings, self.earth, 30, 0, 721)

    def test_reject_unusable_cycles_and_invalid_inputs(self):
        for cycles in (0, 501, True, 1.5):
            with self.assertRaises(ValueError):
                self.run_audit(self.earth, cycles=cycles)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, temperature_min_c=26), self.earth, 1)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, heat_capacity_kwh_per_c=0), self.earth, 1)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, initial_temperature_c=-300), self.earth, 1)
        unknown = copy.deepcopy(self.earth)
        unknown["steps"][0]["surprise"] = 1
        with self.assertRaises(ValueError):
            self.run_audit(unknown, cycles=1)
        with self.assertRaises(ValueError):
            audit(self.settings, {"id": "x", "steps": []}, 1)

    def test_cli_is_deterministic_and_supports_interruptions(self):
        cmd = [sys.executable, str(ROOT / "thermal.py"), str(PROFILES), "--scenario", "moon-subsurface"]
        first = subprocess.check_output(cmd)
        self.assertEqual(first, subprocess.check_output(cmd))
        run = json.loads(first)["runs"][0]
        self.assertEqual(run["first_over_temperature_hour"], 144)
        self.assertNotIn("intervals", run)
        cmd = [sys.executable, str(ROOT / "thermal.py"), str(PROFILES),
               "--scenario", "earth-underground", "--interrupt", "0", "24"]
        comparison = json.loads(subprocess.check_output(cmd))["runs"][0]
        self.assertIn("interrupted", comparison)


if __name__ == "__main__":
    unittest.main()
