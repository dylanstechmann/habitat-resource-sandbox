"""Conservation, coupling and CLI checks for the maintenance audit."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from maintenance import audit


ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "examples/maintenance-profiles.json"


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        document = json.loads(PROFILES.read_text(encoding="utf-8"))
        self.settings = document["settings"]
        self.earth, self.moon, self.mars = document["profiles"]

    def run_audit(self, profile, cycles=30, **kwargs):
        return audit(self.settings, profile, cycles, trace=True, **kwargs)

    def test_spares_labor_and_down_pools_balance(self):
        for profile in (self.earth, self.moon, self.mars):
            original = copy.deepcopy(profile)
            for deliveries in (True, False):
                run = self.run_audit(profile, deliveries=deliveries)
                for name in ("scrubber", "treatment", "rejection"):
                    subsystem = run["subsystems"][name]
                    self.assertEqual(subsystem["failures"],
                                     subsystem["repairs"] + subsystem["final_down_units"])
                    self.assertAlmostEqual(
                        self.settings[f"initial_{name}_spares"] + subsystem["spares_delivered"],
                        subsystem["spares_used"] + subsystem["final_spares"])
                    self.assertLessEqual(subsystem["final_spares"],
                                         self.settings[f"{name}_spares_capacity"])
                self.assertLessEqual(run["labor"]["used_hours"], run["labor"]["available_hours"])
            self.assertEqual(profile, original)

    def test_deliveries_keep_every_subsystem_in_service(self):
        for profile in (self.earth, self.moon, self.mars):
            run = self.run_audit(profile, deliveries=True)
            for name in ("scrubber", "treatment", "rejection"):
                subsystem = run["subsystems"][name]
                self.assertEqual(subsystem["service_loss_intervals"], 0)
                self.assertIsNone(subsystem["first_service_loss_hour"])
                self.assertEqual(subsystem["final_down_units"], 0)
                self.assertEqual(subsystem["repairs"], subsystem["failures"])

    def test_without_deliveries_each_fixture_loses_a_distinct_subsystem(self):
        earth = self.run_audit(self.earth, deliveries=False)["subsystems"]
        self.assertEqual(earth["scrubber"]["first_service_loss_hour"], 60)
        moon = self.run_audit(self.moon, deliveries=False)["subsystems"]
        self.assertEqual(moon["treatment"]["first_service_loss_hour"], 72)
        mars = self.run_audit(self.mars, deliveries=False)["subsystems"]
        self.assertEqual(mars["rejection"]["first_service_loss_hour"], 36)
        for subsystems in (earth, moon, mars):
            broken = [item for item in subsystems.values()
                      if item["first_service_loss_hour"] is not None]
            self.assertEqual(len(broken), 1)
            self.assertGreater(broken[0]["final_down_units"], 0)

    def test_labor_budget_bounds_repairs(self):
        settings = dict(self.settings, initial_scrubber_spares=10, scrubber_spares_capacity=12)
        profile = {"id": "labor-bound", "steps": [
            {"scrubber_failures": 3, "treatment_failures": 0, "rejection_failures": 0,
             "scrubber_spares_delivered": 0, "treatment_spares_delivered": 0, "rejection_spares_delivered": 0},
            {"scrubber_failures": 0, "treatment_failures": 0, "rejection_failures": 0,
             "scrubber_spares_delivered": 0, "treatment_spares_delivered": 0, "rejection_spares_delivered": 0}]}
        run = audit(settings, profile, 1, trace=True)
        rows = run["intervals"]
        self.assertEqual(rows[0]["scrubber"]["repairs"], 2)
        self.assertEqual(rows[0]["scrubber"]["down_end"], 1)
        self.assertTrue(rows[1]["scrubber"]["service_loss"])
        self.assertEqual(rows[1]["scrubber"]["repairs"], 1)
        self.assertEqual(run["subsystems"]["scrubber"]["final_down_units"], 0)
        self.assertEqual(run["subsystems"]["scrubber"]["first_service_loss_hour"], 12)

    def test_spares_capacity_records_overflow(self):
        profile = {"id": "overflow", "steps": [
            {"scrubber_failures": 0, "treatment_failures": 0, "rejection_failures": 0,
             "scrubber_spares_delivered": 10, "treatment_spares_delivered": 0, "rejection_spares_delivered": 0}]}
        run = self.run_audit(profile, cycles=1)
        scrubber = run["subsystems"]["scrubber"]
        self.assertEqual(scrubber["spares_delivered"], 3)
        self.assertEqual(scrubber["spares_overflow"], 7)
        self.assertEqual(scrubber["final_spares"], 5)

    def test_reject_unusable_cycles_and_invalid_inputs(self):
        for cycles in (0, 501, True, 1.5):
            with self.assertRaises(ValueError):
                self.run_audit(self.earth, cycles=cycles)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, scrubber_repair_hours_per_unit=0), self.earth, 1)
        fractional = copy.deepcopy(self.earth)
        fractional["steps"][0]["scrubber_failures"] = 1.5
        with self.assertRaises(ValueError):
            self.run_audit(fractional, cycles=1)
        boolean = copy.deepcopy(self.earth)
        boolean["steps"][0]["scrubber_failures"] = True
        with self.assertRaises(ValueError):
            self.run_audit(boolean, cycles=1)
        unknown = copy.deepcopy(self.earth)
        unknown["steps"][0]["surprise"] = 1
        with self.assertRaises(ValueError):
            self.run_audit(unknown, cycles=1)
        with self.assertRaises(ValueError):
            audit(self.settings, {"id": "x", "steps": []}, 1)

    def test_cli_matches_fixture_and_is_deterministic(self):
        cmd = [sys.executable, str(ROOT / "maintenance.py"), str(PROFILES),
               "--scenario", "mars-subsurface"]
        first = subprocess.check_output(cmd)
        self.assertEqual(first, subprocess.check_output(cmd))
        runs = json.loads(first)["runs"]
        self.assertEqual([run["deliveries_enabled"] for run in runs], [True, False])
        self.assertEqual(runs[1]["subsystems"]["rejection"]["first_service_loss_hour"], 36)
        self.assertNotIn("intervals", runs[0])


if __name__ == "__main__":
    unittest.main()
