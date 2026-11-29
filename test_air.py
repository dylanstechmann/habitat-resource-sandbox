"""Conservation, coupling and CLI checks for the atmosphere audit."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from air import audit


ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "examples/atmosphere-profiles.json"


class AtmosphereTests(unittest.TestCase):
    def setUp(self):
        document = json.loads(PROFILES.read_text(encoding="utf-8"))
        self.settings = document["settings"]
        self.earth, self.moon, self.mars = document["profiles"]

    def run_audit(self, profile, cycles=30, **kwargs):
        return audit(self.settings, profile, cycles, trace=True, **kwargs)

    def test_gas_and_energy_balances_close(self):
        for profile in (self.earth, self.moon, self.mars):
            original = copy.deepcopy(profile)
            for makeup in (True, False):
                run = self.run_audit(profile, makeup=makeup)
                rows = run["intervals"]
                for key in ("energy_kwh", "o2_kg"):
                    totals = run["resources"][key]
                    supply = sum(row[key]["supply"] for row in rows)
                    self.assertAlmostEqual(totals["initial"] + supply,
                                           totals["delivered"] + totals["final"] + totals["overflow"])
                    self.assertAlmostEqual(totals["demand"], totals["delivered"] + totals["unmet"])
                for last, current in zip(rows, rows[1:]):
                    self.assertEqual(last["energy_kwh"]["end"], current["energy_kwh"]["start"])
                    self.assertEqual(last["o2_kg"]["end"], current["o2_kg"]["start"])
                    self.assertEqual(last["co2_end_kg"], current["co2_start_kg"])
                atmosphere = run["atmosphere"]
                self.assertAlmostEqual(
                    self.settings["initial_co2_kg"] + atmosphere["co2_produced_kg"],
                    atmosphere["final_co2_kg"] + atmosphere["co2_scrubbed_kg"]
                    + atmosphere["co2_plant_uptake_kg"] + atmosphere["co2_dumped_kg"])
                for row in rows:
                    self.assertAlmostEqual(
                        row["co2_start_kg"] + row["co2_produced_kg"],
                        row["co2_end_kg"] + row["co2_scrubbed_kg"]
                        + row["plant_co2_uptake_kg"] + row["co2_dump_kg"])
            self.assertEqual(profile, original)

    def test_fixture_shortage_hours(self):
        self.assertIsNone(self.run_audit(self.earth, makeup=True)["atmosphere"]["first_o2_below_floor_hour"])
        earth = self.run_audit(self.earth, makeup=False)
        self.assertEqual(earth["atmosphere"]["first_o2_below_floor_hour"], 84)
        self.assertGreater(earth["resources"]["o2_kg"]["unmet"], 0)
        moon = self.run_audit(self.moon, makeup=False)
        self.assertEqual(moon["atmosphere"]["first_o2_below_floor_hour"], 48)
        mars_kept = self.run_audit(self.mars, makeup=True)
        self.assertEqual(mars_kept["atmosphere"]["first_co2_ceiling_hour"], 60)
        self.assertIsNone(mars_kept["atmosphere"]["first_o2_below_floor_hour"])
        mars_cut = self.run_audit(self.mars, makeup=False)
        self.assertEqual(mars_cut["atmosphere"]["first_o2_below_floor_hour"], 84)
        self.assertEqual(mars_cut["atmosphere"]["first_co2_ceiling_hour"], 60)

    def test_scrubber_never_causes_a_base_power_shortfall(self):
        for row in self.run_audit(self.earth)["intervals"]:
            if row["scrubber_kwh"]:
                self.assertEqual(row["energy_kwh"]["unmet"], 0)

    def test_scrubber_bound_by_spare_energy_and_capacity(self):
        limited = copy.deepcopy(self.earth)
        limited["steps"] = [dict(self.earth["steps"][0], crew_person_hours=480)]
        row = self.run_audit(limited, cycles=1, makeup=False)["intervals"][0]
        self.assertEqual(row["co2_scrubbed_kg"],
                         self.settings["scrubber_co2_kg_per_hour"] * self.settings["step_hours"])
        dark = copy.deepcopy(self.earth)
        dark["steps"] = [dict(self.earth["steps"][0], solar_kwh=0, other_energy_kwh=0,
                              base_load_kwh=6, crew_person_hours=48)]
        row = self.run_audit(dark, cycles=1, makeup=False)["intervals"][0]
        self.assertEqual(row["co2_scrubbed_kg"], 0)
        self.assertGreater(row["energy_kwh"]["unmet"], 0)
        self.assertEqual(row["plant_o2_release_kg"], 0)
        self.assertEqual(row["plant_co2_uptake_kg"], 0)

    def test_plant_gas_exchange_requires_full_power(self):
        unpowered = copy.deepcopy(self.earth)
        unpowered["steps"] = [dict(self.earth["steps"][0], solar_kwh=0, other_energy_kwh=0,
                                  base_load_kwh=6, crew_person_hours=0)]
        row = self.run_audit(unpowered, cycles=1)["intervals"][0]
        self.assertGreater(row["energy_kwh"]["unmet"], 0)
        self.assertEqual(row["plant_o2_release_kg"], 0.0)
        self.assertEqual(row["plant_co2_uptake_kg"], 0.0)

    def test_makeup_mode_only_changes_oxygen_inputs(self):
        kept = self.run_audit(self.mars, makeup=True)
        cut = self.run_audit(self.mars, makeup=False)
        self.assertEqual(kept["atmosphere"]["final_co2_kg"], cut["atmosphere"]["final_co2_kg"])
        self.assertGreater(kept["totals"]["makeup_o2_kg"], 0)
        self.assertEqual(cut["totals"]["makeup_o2_kg"], 0)
        self.assertEqual(kept["resources"]["o2_kg"]["unmet"], 0)
        self.assertGreater(cut["resources"]["o2_kg"]["unmet"], 0)

    def test_reject_unusable_cycles_and_invalid_inputs(self):
        for cycles in (0, 501, True, 1.5):
            with self.assertRaises(ValueError):
                self.run_audit(self.earth, cycles=cycles)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, o2_floor_kg=self.settings["o2_capacity_kg"] + 1), self.earth, 1)
        with self.assertRaises(ValueError):
            audit(dict(self.settings, scrubber_kwh_per_kg_co2=0), self.earth, 1)
        numbered = copy.deepcopy(self.earth)
        numbered["steps"][0]["scrubber_available"] = 1
        with self.assertRaises(ValueError):
            self.run_audit(numbered, cycles=1)
        unknown = copy.deepcopy(self.earth)
        unknown["steps"][0]["surprise"] = 1
        with self.assertRaises(ValueError):
            self.run_audit(unknown, cycles=1)
        with self.assertRaises(ValueError):
            audit(self.settings, {"id": "x", "steps": []}, 1)

    def test_cli_matches_fixture_and_is_deterministic(self):
        cmd = [sys.executable, str(ROOT / "air.py"), str(PROFILES), "--scenario", "mars-subsurface"]
        first = subprocess.check_output(cmd)
        self.assertEqual(first, subprocess.check_output(cmd))
        runs = json.loads(first)["runs"]
        self.assertEqual([run["makeup_o2_enabled"] for run in runs], [True, False])
        self.assertEqual(runs[1]["scenario"], "mars-subsurface")
        self.assertNotIn("intervals", runs[0])
        self.assertEqual(runs[1]["atmosphere"]["first_co2_ceiling_hour"], 60)


if __name__ == "__main__":
    unittest.main()
