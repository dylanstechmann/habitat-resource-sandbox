"""Byte-pinned replays for the low-priority standalone resource ledgers."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

FOLDER = Path(__file__).resolve().parent
HABITAT = FOLDER / "habitat.py"
SCOPE_PATH = FOLDER / "examples/low-priority-variant-scope.json"
BOUNDARY_PATH = FOLDER / "examples/spaceship-concept-boundary.json"

CASES = {
    "orbital-resource-exploration": {
        "fixture": FOLDER / "examples/orbital-resource-exploration.json",
        "duration_hours": 24,
        "unmet_energy_kwh": 12,
        "unmet_water_l": 87,
        "first_shortfall_hour": 6,
        "stdout_sha256": "20e37447947bf7d6127e3a7913441da2495270b69ab1ff82c5cb51e7d9766a29",
    },
    "iss-like-station": {
        "fixture": FOLDER / "examples/iss-like-station-resource-exploration.json",
        "duration_hours": 24,
        "unmet_energy_kwh": 12,
        "unmet_water_l": 3.6,
        "first_shortfall_hour": 12,
        "stdout_sha256": "0194b08822576c1ef149651f377187ac87399b6ddc767cfdbfa4f3b5f4bdd3aa",
    },
    "satellite-platform": {
        "fixture": FOLDER / "examples/satellite-platform-resource-exploration.json",
        "duration_hours": 12,
        "unmet_energy_kwh": 4,
        "unmet_water_l": 8.8,
        "first_shortfall_hour": 8,
        "stdout_sha256": "af95f27c63578e9703d8a2c7f024619ebfc4fcafef8a33e088f5401b948557fe",
    },
    "sky-island": {
        "fixture": FOLDER / "examples/sky-island-resource-exploration.json",
        "duration_hours": 24,
        "unmet_energy_kwh": 4,
        "unmet_water_l": 21,
        "first_shortfall_hour": 12,
        "stdout_sha256": "b2a9a1d43b1119619e92243a1feaf34cad90d98b8f656facb815c437115ae16b",
    },
}

AUTHORIZATION_FLAGS = (
    "may_enter_site_comparison",
    "may_enter_shared_bus_dispatch",
    "may_export_support_interface",
)


class LowPriorityScenarioTests(unittest.TestCase):
    def replay(self, scenario_id):
        case = CASES[scenario_id]
        command = [sys.executable, str(HABITAT), str(case["fixture"]),
                   "--scenario", scenario_id, "--reserve"]
        output = subprocess.check_output(command)
        return output, json.loads(output)

    def assert_conserved(self, run):
        previous = None
        for interval in run["intervals"]:
            for resource in ("energy_kwh", "water_l"):
                ledger = interval[resource]
                self.assertAlmostEqual(ledger["start"] + ledger["supply"],
                                       ledger["delivered"] + ledger["end"] + ledger["overflow"])
                self.assertAlmostEqual(ledger["demand"], ledger["delivered"] + ledger["unmet"])
            self.assertAlmostEqual(interval["water_l"]["supply"],
                                   interval["import_l"] + interval["recovered_from_previous_l"])
            if previous is not None:
                self.assertEqual(interval["energy_kwh"]["start"], previous["energy_kwh"]["end"])
                self.assertEqual(interval["water_l"]["start"], previous["water_l"]["end"])
                self.assertEqual(interval["recovered_from_previous_l"],
                                 previous["recovered_for_next_l"])
            previous = interval
        self.assertEqual(run["final_energy_kwh"], previous["energy_kwh"]["end"])
        self.assertEqual(run["final_water_l"], previous["water_l"]["end"])
        self.assertEqual(run["water_pending_recovery_l"], previous["recovered_for_next_l"])

    def test_fixtures_are_synthetic_standalone_ledgers(self):
        for scenario_id, case in CASES.items():
            with self.subTest(scenario=scenario_id):
                document = json.loads(case["fixture"].read_text(encoding="utf-8"))
                self.assertEqual(document["schema"], "synthetic-habitat-resources/1")
                scenario, = document["scenarios"]
                self.assertEqual(scenario["id"], scenario_id)
                self.assertRegex(scenario["id"], r"^[a-z0-9][a-z0-9-]{0,39}$")
                self.assertGreaterEqual(len(scenario["steps"]), 4)
                self.assertLessEqual(len(scenario["steps"]), 6)

    def test_pinned_stdout_replay_is_byte_exact(self):
        for scenario_id, case in CASES.items():
            with self.subTest(scenario=scenario_id):
                output, _ = self.replay(scenario_id)
                self.assertEqual(hashlib.sha256(output).hexdigest(), case["stdout_sha256"])
                again, _ = self.replay(scenario_id)
                self.assertEqual(output, again)

    def test_expected_shortfalls_and_conserved_ledgers(self):
        for scenario_id, case in CASES.items():
            with self.subTest(scenario=scenario_id):
                output, report = self.replay(scenario_id)
                self.assertEqual(report["data_kind"], "synthetic")
                run, = report["runs"]
                self.assertEqual(run["scenario"], scenario_id)
                self.assertEqual(run["duration_hours"], case["duration_hours"])
                self.assertAlmostEqual(run["unmet_energy_kwh"], case["unmet_energy_kwh"])
                self.assertAlmostEqual(run["unmet_water_l"], case["unmet_water_l"])
                self.assertEqual(run["first_shortfall_hour"], case["first_shortfall_hour"])
                self.assertIn("reserve", run)
                self.assert_conserved(run)

    def test_low_priority_ids_stay_out_of_integrated_scenarios(self):
        integrated = json.loads((FOLDER / "scenarios.json").read_text(encoding="utf-8"))
        integrated_ids = {scenario["id"] for scenario in integrated["scenarios"]}
        self.assertFalse(integrated_ids & set(CASES))


class LowPriorityScopeTests(unittest.TestCase):
    def setUp(self):
        self.scope = json.loads(SCOPE_PATH.read_text(encoding="utf-8"))

    def test_scope_lists_standalone_variants(self):
        self.assertEqual(self.scope["schema"], "synthetic-habitat-low-priority-scope/1")
        self.assertEqual(self.scope["status"], "standalone_ledger_only")
        ids = [variant["id"] for variant in self.scope["variants"]]
        self.assertEqual(ids, ["orbital-resource-exploration", "iss-like-station",
                               "satellite-platform", "sky-island"])
        self.assertEqual(set(ids), set(CASES))
        for variant in self.scope["variants"]:
            with self.subTest(variant=variant["id"]):
                self.assertIs(variant["simulation_ready"], True)
                self.assertEqual(variant["simulation_scope"], "standalone_ledger_replay_only")
                self.assertTrue((FOLDER / variant["fixture"]).is_file())

    def test_no_variant_may_enter_integrated_comparisons(self):
        for variant in self.scope["variants"]:
            with self.subTest(variant=variant["id"]):
                for flag in AUTHORIZATION_FLAGS:
                    self.assertIs(variant[flag], False)
        deferred = self.scope["deferred_integrated_variant"]
        self.assertEqual(deferred["id"], "ship-deep-space")
        self.assertIs(deferred["simulation_ready"], False)
        for flag in AUTHORIZATION_FLAGS:
            self.assertIs(deferred[flag], False)

    def test_scope_defers_to_boundary_fixture_with_all_flags_false(self):
        self.assertEqual(self.scope["integrated_deferred_boundary"],
                         "examples/spaceship-concept-boundary.json")
        boundary = json.loads(BOUNDARY_PATH.read_text(encoding="utf-8"))
        self.assertEqual(boundary["schema"], "synthetic-habitat-spaceship-scope/1")
        deferred = boundary["deferred_variant"]
        self.assertEqual(deferred["id"], self.scope["deferred_integrated_variant"]["id"])
        self.assertIs(deferred["simulation_ready"], False)
        self.assertIs(deferred["habitability_assessed"], False)
        self.assertEqual(deferred["sustainability"], "not_assessed")
        for flag in AUTHORIZATION_FLAGS:
            self.assertIs(boundary["comparison_boundary"][flag], False)


if __name__ == "__main__":
    unittest.main()
