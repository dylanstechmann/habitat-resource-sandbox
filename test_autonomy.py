"""Conservation, coupling and CLI checks for the underground resource audit."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from autonomy import audit
from habitat import simulate


ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "examples/subsurface-profiles.json"


class AutonomyTests(unittest.TestCase):
    def setUp(self):
        self.earth, self.moon, self.mars = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"]

    def test_repeat_crosses_cycle_boundaries_without_resetting(self):
        original = copy.deepcopy(self.mars)
        run = audit(self.mars, 30, deliveries=False, trace=True)
        rows = run["intervals"]
        self.assertEqual(run["first_shortfall_hour"], 120)
        self.assertEqual(run["first_shortfall_resources"], ["food_kg"])
        self.assertEqual(len(rows), 60)
        for last, current in zip(rows, rows[1:]):
            for resource in ("energy_kwh", "water_l", "food_kg"):
                self.assertEqual(last[resource]["end"], current[resource]["start"])
            self.assertEqual(last["harvest_for_next_kg"], current["harvest_from_previous_kg"])
            self.assertEqual(last["recovered_for_next_l"], current["recovered_from_previous_l"])
        self.assertEqual(self.mars, original)

    def test_inputs_outputs_and_final_pending_stocks_balance(self):
        for profile in (self.earth, self.moon, self.mars):
            for enabled in (True, False):
                run = audit(profile, 30, deliveries=enabled, trace=True)
                local, external = run["local_inputs"], run["external_receipts"]
                sources = {
                    "energy_kwh": local["onsite_energy_kwh"] + external["import_energy_kwh"],
                    "water_l": local["local_water_l"] + external["import_water_l"] +
                              sum(row["recovered_for_next_l"] for row in run["intervals"]) -
                              run["final_pending_recovery_l"],
                    "food_kg": local["harvest_for_next_kg"] + external["import_food_kg"] -
                               run["final_pending_harvest_kg"],
                }
                for key, supply in sources.items():
                    totals = run["resources"][key]
                    self.assertAlmostEqual(totals["initial"] + supply,
                                           totals["delivered"] + totals["final"] + totals["overflow"])
                    self.assertAlmostEqual(totals["demand"], totals["delivered"] + totals["unmet"])

    def test_water_shortfall_interrupts_food_production(self):
        run = audit(self.moon, 30, deliveries=False, trace=True)
        first = next(row for row in run["intervals"] if row["water_l"]["unmet"])
        self.assertEqual(first["start_hour"], 168)
        self.assertEqual(first["energy_kwh"]["unmet"], 0)
        self.assertEqual(first["harvest_from_previous_kg"], 1)
        self.assertEqual(first["harvest_for_next_kg"], 0)
        self.assertEqual(run["resources"]["food_kg"]["first_shortfall_hour"], 240)

    def test_power_cutoff_disables_recovery_and_harvest_and_keeps_ties(self):
        self.earth["initial_energy_kwh"] = 0
        self.earth["initial_food_kg"] = 0
        self.earth["steps"][0].update(onsite_kw=0, import_kw=5, import_food_kg=1)
        connected = audit(self.earth, 1, deliveries=True, trace=True)["intervals"][0]
        cut = audit(self.earth, 1, deliveries=False, trace=True)
        self.assertEqual(connected["import_energy_kwh"], 60)
        self.assertGreater(connected["recovered_for_next_l"], 0)
        self.assertEqual(cut["first_shortfall_resources"], ["energy_kwh", "food_kg"])
        self.assertEqual(cut["intervals"][0]["recovered_for_next_l"], 0)
        self.assertEqual(cut["intervals"][0]["harvest_for_next_kg"], 0)
        self.assertEqual(sum(cut["external_receipts"].values()), 0)

    def test_reject_unusable_cycles_and_invalid_inputs_even_if_imports_disabled(self):
        for cycles in (0, 501, True, 1.5):
            with self.assertRaises(ValueError):
                audit(self.earth, cycles, deliveries=True)
        self.earth["steps"][0]["import_kw"] = -1
        with self.assertRaisesRegex(ValueError, "import_kw"):
            audit(self.earth, 1, deliveries=False)

    def test_cli_matches_fixture_and_both_modes(self):
        cmd = [sys.executable, str(ROOT / "autonomy.py"), str(PROFILES), "--scenario", "mars-subsurface"]
        runs = json.loads(subprocess.check_output(cmd))["runs"]
        baseline, cut = runs
        self.assertEqual(baseline["duration_hours"], 720)
        self.assertEqual(baseline["external_receipts"]["import_food_kg"], 30)
        self.assertIsNone(baseline["first_shortfall_hour"])
        self.assertEqual(cut["resources"]["food_kg"]["unmet"], 25)
        self.assertNotIn("intervals", cut)

    def test_collection_uses_only_energy_left_after_base_and_charges_only_local_water(self):
        self.earth.update(step_hours=1, initial_energy_kwh=1, energy_capacity_kwh=1,
                          initial_water_l=0, recovery_fraction=0.5)
        self.earth["steps"] = [dict(self.earth["steps"][0], onsite_kw=4, import_kw=0, load_kw=3,
                                    local_water_l_per_hour=4, import_water_l_per_hour=2,
                                    demand_l_per_hour=3)]
        run = audit(self.earth, 2, deliveries=True, collection_kwh_per_l=2, trace=True)
        first, second = run["intervals"]
        self.assertEqual(first["local_water_collection"], {
            "potential_l": 4, "collected_l": 1, "uncollected_l": 3,
            "requested_kwh": 8, "served_kwh": 2, "base_power_met": True,
        })
        self.assertEqual(first["energy_kwh"]["unmet"], 6)
        self.assertEqual(first["water_l"]["delivered"], 3)
        self.assertEqual(first["recovered_for_next_l"], 1.5)
        self.assertEqual(first["harvest_for_next_kg"], 1)
        self.assertEqual(second["local_water_l"], 0.5)
        self.assertEqual(second["water_l"]["supply"], 4)
        self.assertEqual(run["local_inputs"]["local_water_l"], 1.5)
        self.assertEqual(run["external_receipts"]["import_water_l"], 4)
        self.assertEqual(run["local_water_collection"]["first_limited_hour"], 0)

    def test_collection_stops_during_power_cut_and_pending_credits_follow_base_service(self):
        self.earth.update(initial_energy_kwh=0, initial_water_l=0)
        self.earth["steps"][0].update(onsite_kw=0, import_kw=0, import_water_l_per_hour=2)
        run = audit(self.earth, 1, deliveries=True, collection_kwh_per_l=1, trace=True)
        row = run["intervals"][0]
        self.assertFalse(row["local_water_collection"]["base_power_met"])
        self.assertEqual(row["local_water_l"], 0)
        self.assertEqual(row["water_l"]["delivered"], 24)
        self.assertEqual(row["recovered_for_next_l"], 0)
        self.assertEqual(row["harvest_for_next_kg"], 0)

    def test_zero_cost_replays_fixture_resources_and_invalid_costs_fail(self):
        for profile in (self.earth, self.moon, self.mars):
            for enabled in (True, False):
                original = audit(profile, 30, deliveries=enabled)
                free = audit(profile, 30, deliveries=enabled, collection_kwh_per_l=0)
                collection = free.pop("local_water_collection")
                self.assertEqual(free, original)
                self.assertEqual(collection["collected_l"], original["local_inputs"]["local_water_l"])
                self.assertIsNone(collection["first_limited_hour"])
        for invalid in (-1, True, float("nan"), float("inf")):
            with self.subTest(cost=invalid), self.assertRaisesRegex(ValueError, "collection_kwh_per_l"):
                audit(self.earth, 1, deliveries=False, collection_kwh_per_l=invalid)

    def test_full_service_reserves_cover_potential_collection(self):
        settings = dict(self.earth, initial_energy_kwh=0, initial_water_l=0, step_hours=1, steps=[{
            "event": "collection", "load_kw": 3, "supply_kw": 4,
            "import_l_per_hour": 0, "local_water_l_per_hour": 2, "demand_l_per_hour": 3,
        }])
        first = simulate(settings, reserve=True, collection_kwh_per_l=2)
        self.assertEqual(first["intervals"][0]["local_water_collection"]["collected_l"], 0.5)
        reserve = first["reserve"]
        self.assertEqual(reserve["energy_kwh"]["minimum_initial_stock"], 3)
        self.assertEqual(reserve["water_l"]["minimum_initial_stock"], 1)
        settings.update(initial_energy_kwh=3, initial_water_l=1)
        loaded = simulate(settings, collection_kwh_per_l=2)
        self.assertEqual((loaded["unmet_energy_kwh"], loaded["unmet_water_l"]), (0, 0))

    def test_collection_roundoff_is_scaled_to_the_collection_load(self):
        self.earth.update(step_hours=1, initial_energy_kwh=0, energy_capacity_kwh=0)
        step = dict(self.earth["steps"][0], onsite_kw=0.3, load_kw=0.1, local_water_l_per_hour=2)
        self.earth["steps"] = [step]
        full = audit(self.earth, 1, deliveries=False, collection_kwh_per_l=0.1)
        self.assertEqual(full["local_inputs"]["local_water_l"], 2)
        self.assertIsNone(full["local_water_collection"]["first_limited_hour"])
        # A genuinely unserved small load still registers alongside a very large base.
        step.update(onsite_kw=1e9, load_kw=1e9)
        limited = audit(self.earth, 1, deliveries=False, collection_kwh_per_l=1e-6)
        self.assertEqual(limited["local_water_collection"]["uncollected_l"], 2)
        self.assertEqual(limited["local_water_collection"]["first_limited_hour"], 0)
        self.assertEqual(limited["resources"]["energy_kwh"]["unmet"], 2e-6)
