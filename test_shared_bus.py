"""Priority, shedding, storage and validation checks for the shared electricity bus."""

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from shared_bus import CATEGORIES, dispatch, load_profiles


ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "examples/shared-bus-profiles.json"
SITE_COMPARISON = ROOT / "site_comparison.py"
DEFAULT_SHA256 = "d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22"
SHARED_BUS_SHA256 = "da0ab712f7068dce6d51aafe300eb698e518ea5c5ff3800309a4e6ab51e341aa"
PRIORITY = [
    "air_scrubbing",
    "water_treatment",
    "thermal_rejection",
    "base_autonomy",
    "farm_lighting",
    "collection",
    "maintenance_lift",
]


def demands(**values):
    length = max((len(value) for value in values.values() if isinstance(value, list)), default=1)
    result = {}
    for name in CATEGORIES:
        value = values.get(name, 0.0)
        result[name] = list(value) if isinstance(value, list) else [value] * length
    return result


def full(value, intervals=1):
    return [float(value)] * intervals


class SharedBusTests(unittest.TestCase):
    def test_priority_order_serves_earlier_subsystems_first(self):
        report = dispatch(demands(**{name: 5 for name in CATEGORIES}), [10], 0, 0)
        self.assertEqual(report["priority"], PRIORITY)
        categories = report["categories"]
        self.assertEqual(categories["air_scrubbing"]["served_kwh"], 5)
        self.assertEqual(categories["water_treatment"]["served_kwh"], 5)
        for name in PRIORITY[2:]:
            self.assertEqual(categories[name]["served_kwh"], 0)
            self.assertEqual(categories[name]["first_unserved_hour"], 0)
        self.assertIsNone(categories["air_scrubbing"]["first_unserved_hour"])

        reversed_report = dispatch(
            demands(**{name: 5 for name in CATEGORIES}), [10], 0, 0,
            priority=list(reversed(CATEGORIES)),
        )
        self.assertEqual(reversed_report["categories"]["maintenance_lift"]["served_kwh"], 5)
        self.assertEqual(reversed_report["categories"]["collection"]["served_kwh"], 5)
        self.assertEqual(reversed_report["categories"]["air_scrubbing"]["served_kwh"], 0)

    def test_shedding_and_storage_carryover(self):
        report = dispatch(demands(air_scrubbing=[3, 3]), [10, 0], 0, 6)
        first, second = report["intervals"]
        self.assertEqual(first["storage_start_kwh"], 0)
        self.assertEqual(first["storage_end_kwh"], 6)
        self.assertEqual(first["storage_overflow_kwh"], 1)
        self.assertEqual(second["storage_start_kwh"], 6)
        self.assertEqual(second["storage_end_kwh"], 3)
        self.assertEqual(second["storage_overflow_kwh"], 0)
        self.assertEqual(report["totals"]["storage_final_kwh"], 3)
        self.assertEqual(report["totals"]["storage_overflow_kwh"], 1)
        self.assertEqual(report["totals"]["generation_kwh"], 10)
        self.assertEqual(report["categories"]["air_scrubbing"]["served_kwh"], 6)
        self.assertEqual(report["categories"]["air_scrubbing"]["unserved_kwh"], 0)

        limited = dispatch(demands(air_scrubbing=[5, 5], water_treatment=[5, 5]), [4, 0], 2, 10)
        self.assertEqual(limited["categories"]["air_scrubbing"]["served_kwh"], 5)
        self.assertEqual(limited["categories"]["water_treatment"]["served_kwh"], 1)
        self.assertEqual(limited["categories"]["water_treatment"]["unserved_kwh"], 9)
        self.assertEqual(limited["categories"]["water_treatment"]["first_unserved_hour"], 0)
        self.assertEqual(limited["totals"]["first_unserved_hour"], 0)

    def test_served_plus_unserved_equals_requested(self):
        report = dispatch(
            demands(
                air_scrubbing=[1.5, 2.5, 0.5],
                water_treatment=[0, 3, 1],
                thermal_rejection=[0.25, 0.25, 0.25],
                base_autonomy=[4, 4, 4],
                farm_lighting=[1, 1, 1],
                collection=[2, 0, 2],
                maintenance_lift=[0.5, 0.5, 0.5],
            ),
            [3.5, 1.5], 2, 5,
        )
        for row in report["intervals"]:
            self.assertTrue(math.isclose(
                row["served_kwh"] + row["unserved_kwh"], row["requested_kwh"],
                rel_tol=1e-12, abs_tol=1e-9))
            for name, item in row["categories"].items():
                self.assertTrue(math.isclose(
                    item["served_kwh"] + item["unserved_kwh"], item["requested_kwh"],
                    rel_tol=1e-12, abs_tol=1e-9), name)
        totals = report["totals"]
        self.assertTrue(math.isclose(
            totals["served_kwh"] + totals["unserved_kwh"], totals["requested_kwh"],
            rel_tol=1e-12, abs_tol=1e-9))
        for name, item in report["categories"].items():
            self.assertTrue(math.isclose(
                item["served_kwh"] + item["unserved_kwh"], item["requested_kwh"],
                rel_tol=1e-12, abs_tol=1e-9), name)

    def test_independent_budget_difference_is_reported(self):
        report = dispatch(
            demands(air_scrubbing=5, water_treatment=5), [6], 0, 0,
            independent_served={"air_scrubbing": [5], "water_treatment": [3],
                                "thermal_rejection": [0], "base_autonomy": [0],
                                "farm_lighting": [0], "collection": [0],
                                "maintenance_lift": [0]},
            independent_requested={"air_scrubbing": [5], "water_treatment": [5],
                                   "thermal_rejection": [0], "base_autonomy": [0],
                                   "farm_lighting": [0], "collection": [0],
                                   "maintenance_lift": [0]},
        )
        water = report["categories"]["water_treatment"]
        self.assertEqual(water["independent_served_kwh"], 3)
        self.assertEqual(water["independent_unserved_kwh"], 2)
        self.assertEqual(water["unserved_kwh"], 4)
        self.assertEqual(water["additional_unserved_kwh"], 2)
        independent = report["independent_budget"]
        self.assertEqual(independent["requested_kwh"], 10)
        self.assertEqual(independent["served_kwh"], 8)
        self.assertEqual(independent["unserved_kwh"], 2)
        self.assertEqual(independent["shared_served_kwh"], 6)
        self.assertEqual(independent["shared_unserved_kwh"], 4)
        self.assertEqual(independent["additional_unserved_kwh"], 2)
        self.assertEqual(independent["carved_out_kwh"], 0)

    def test_deduplicated_independent_budget_does_not_double_count_carved_farm(self):
        report = dispatch(
            demands(air_scrubbing=[1, 1], water_treatment=[2, 2],
                    base_autonomy=[56, 56], farm_lighting=[4, 4]),
            [40, 40], 0, 0,
            independent_served={
                "air_scrubbing": [1, 1], "water_treatment": [2, 2],
                "thermal_rejection": [0, 0], "base_autonomy": [56, 40],
                "farm_lighting": [4, 2], "collection": [0, 0],
                "maintenance_lift": [0, 0]},
            independent_requested={
                "air_scrubbing": [1, 1], "water_treatment": [2, 2],
                "thermal_rejection": [0, 0], "base_autonomy": [60, 60],
                "farm_lighting": [4, 4], "collection": [0, 0],
                "maintenance_lift": [0, 0]},
        )
        independent = report["independent_budget"]
        self.assertAlmostEqual(independent["requested_kwh"],
                               independent["shared_requested_kwh"])
        self.assertAlmostEqual(independent["requested_kwh"], 126)
        self.assertAlmostEqual(independent["unserved_kwh"], 24)
        self.assertAlmostEqual(independent["raw_unserved_kwh"], 26)
        self.assertAlmostEqual(independent["additional_unserved_kwh"], 22)
        self.assertAlmostEqual(independent["carved_out_kwh"], 8)
        self.assertAlmostEqual(independent["served_kwh"] + independent["unserved_kwh"],
                               independent["requested_kwh"])
        base = report["categories"]["base_autonomy"]
        farm = report["categories"]["farm_lighting"]
        self.assertAlmostEqual(base["deduplicated_requested_kwh"], 112)
        self.assertAlmostEqual(base["deduplicated_served_kwh"], 90)
        self.assertAlmostEqual(base["deduplicated_unserved_kwh"], 22)
        self.assertAlmostEqual(farm["deduplicated_unserved_kwh"], 2)
        self.assertAlmostEqual(base["independent_unserved_kwh"], 24)
        self.assertAlmostEqual(farm["independent_unserved_kwh"], 2)
        self.assertAlmostEqual(
            base["deduplicated_unserved_kwh"] + farm["deduplicated_unserved_kwh"], 24)

        served_all = dispatch(
            demands(air_scrubbing=1, base_autonomy=56, farm_lighting=4),
            [61], 0, 0,
            independent_served={
                "air_scrubbing": [1], "water_treatment": [0],
                "thermal_rejection": [0], "base_autonomy": [60],
                "farm_lighting": [4], "collection": [0], "maintenance_lift": [0]},
            independent_requested={
                "air_scrubbing": [1], "water_treatment": [0],
                "thermal_rejection": [0], "base_autonomy": [60],
                "farm_lighting": [4], "collection": [0], "maintenance_lift": [0]},
        )
        independent = served_all["independent_budget"]
        self.assertAlmostEqual(independent["requested_kwh"],
                               independent["shared_requested_kwh"])
        self.assertAlmostEqual(independent["requested_kwh"], 61)
        self.assertAlmostEqual(independent["served_kwh"], 61)
        self.assertAlmostEqual(independent["unserved_kwh"], 0)
        self.assertAlmostEqual(independent["additional_unserved_kwh"], 0)

    def test_profile_loader_rejects_symlinks_and_special_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            link = Path(temporary) / "profile-link.json"
            os.symlink(PROFILES, link)
            with self.assertRaisesRegex(ValueError, "symlink|special"):
                load_profiles(link)
            fifo = Path(temporary) / "profile-fifo.json"
            os.mkfifo(fifo)
            with self.assertRaisesRegex(ValueError, "symlink|special"):
                load_profiles(fifo)

    def test_rejects_invalid_energy_inputs(self):
        invalid_demands = [
            demands(air_scrubbing=[float("nan")]),
            demands(air_scrubbing=[float("inf")]),
            demands(air_scrubbing=[-1]),
            demands(air_scrubbing=[True]),
        ]
        for case in invalid_demands:
            with self.subTest(case=case), self.assertRaises(ValueError):
                dispatch(case, [0], 0, 0)
        with self.assertRaisesRegex(ValueError, "same length"):
            dispatch({**demands(), "air_scrubbing": [1, 2]}, [0], 0, 0)
        with self.assertRaisesRegex(ValueError, "exactly"):
            dispatch({**demands(), "unknown": [0]}, [0], 0, 0)
        with self.assertRaisesRegex(ValueError, "priority"):
            dispatch(demands(), [0], 0, 0, priority=PRIORITY + ["air_scrubbing"])
        with self.assertRaisesRegex(ValueError, "priority"):
            dispatch(demands(), [0], 0, 0, priority=PRIORITY[:-1])
        with self.assertRaisesRegex(ValueError, "storage"):
            dispatch(demands(), [0], 2, 1)
        with self.assertRaisesRegex(ValueError, "step_hours"):
            dispatch(demands(), [0], 0, 0, step_hours=0)
        with self.assertRaisesRegex(ValueError, "step_hours"):
            dispatch(demands(), [0], 0, 0, step_hours=float("nan"))
        with self.assertRaisesRegex(ValueError, "supplied together"):
            dispatch(demands(), [0], 0, 0, independent_served={name: [0] for name in CATEGORIES})
        with self.assertRaisesRegex(ValueError, "must not exceed"):
            dispatch(demands(air_scrubbing=1), [0], 0, 0,
                     independent_served={**{name: [0] for name in CATEGORIES},
                                         "air_scrubbing": [2]},
                     independent_requested={name: [1] for name in CATEGORIES})
        with self.assertRaisesRegex(ValueError, "must cover"):
            dispatch(demands(air_scrubbing=2), [0], 0, 0,
                     independent_served={name: [0] for name in CATEGORIES},
                     independent_requested={name: [1] for name in CATEGORIES})

    def test_profile_loader_rejects_duplicate_keys_and_non_finite_values(self):
        valid = {
            "schema": "synthetic-shared-electricity-bus-profiles/1",
            "settings": {
                "step_hours": 12,
                "priority": PRIORITY,
                "thermal_kwh_per_rejected_kwh": 0.08,
            },
            "sites": [{
                "id": "earth-underground",
                "generation_kw_by_interval": [7, 0],
                "initial_storage_kwh": 36,
                "storage_capacity_kwh": 72,
                "collection_kwh_per_l": 2,
                "maintenance_lift_kw": 0.2,
            }],
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "profile.json"
            path.write_text(json.dumps(valid), encoding="utf-8")
            loaded = load_profiles(path)
            self.assertEqual(loaded["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(loaded["sites"]["earth-underground"]["initial_storage_kwh"], 36)

            text = json.dumps(valid)
            path.write_text(text.replace('"schema":', '"schema": "duplicate", "schema":', 1),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                load_profiles(path)

            path.write_text(text.replace('"step_hours": 12', '"step_hours": NaN', 1),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-finite"):
                load_profiles(path)

            broken = dict(valid, schema="wrong")
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected synthetic"):
                load_profiles(path)

            duplicate_site = dict(valid, sites=valid["sites"] * 2)
            path.write_text(json.dumps(duplicate_site), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique"):
                load_profiles(path)

            over_capacity = json.loads(json.dumps(valid))
            over_capacity["sites"][0]["initial_storage_kwh"] = 73
            path.write_text(json.dumps(over_capacity), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "initial_storage_kwh"):
                load_profiles(path)

    def test_default_cli_output_is_byte_identical(self):
        output = subprocess.check_output(
            [sys.executable, str(SITE_COMPARISON), "--days", "30"])
        self.assertEqual(hashlib.sha256(output).hexdigest(), DEFAULT_SHA256)
        self.assertNotIn("shared_bus", json.loads(output))

    def test_shared_bus_cli_replay_is_deterministic_and_conserves(self):
        command = [sys.executable, str(SITE_COMPARISON), "--days", "30",
                   "--shared-bus", str(PROFILES)]
        first = subprocess.check_output(command)
        self.assertEqual(first, subprocess.check_output(command))
        self.assertEqual(hashlib.sha256(first).hexdigest(), SHARED_BUS_SHA256)
        report = json.loads(first)
        self.assertEqual(report["shared_bus"]["profile_sha256"],
                         hashlib.sha256(PROFILES.read_bytes()).hexdigest())
        self.assertEqual(report["shared_bus"]["priority"], PRIORITY)
        self.assertEqual(report["scope"]["sustainability"], "not_assessed")
        self.assertEqual(report["scope"]["shared_electricity"],
                         "Opt-in shared-site electricity ledger; independent budgets remain the default.")
        baseline = json.loads(subprocess.check_output(
            [sys.executable, str(SITE_COMPARISON), "--days", "30"]))
        for base_site, site in zip(baseline["sites"], report["sites"], strict=True):
            self.assertEqual(site["autonomy"], base_site["autonomy"])
            self.assertEqual(site["occupancy"], base_site["occupancy"])
            runs = site["shared_bus"]["runs"]
            self.assertEqual([run["spare_deliveries_enabled"] for run in runs], [True, False])
            for run in runs:
                dispatch_report = run["dispatch"]
                self.assertEqual(dispatch_report["priority"], PRIORITY)
                totals = dispatch_report["totals"]
                self.assertTrue(math.isclose(
                    totals["served_kwh"] + totals["unserved_kwh"], totals["requested_kwh"],
                    rel_tol=1e-12, abs_tol=1e-9))
                self.assertEqual(totals["first_unserved_hour"], 12)
                for name in ("air_scrubbing", "water_treatment", "thermal_rejection"):
                    self.assertEqual(dispatch_report["categories"][name]["unserved_kwh"], 0)
                self.assertGreater(
                    dispatch_report["categories"]["base_autonomy"]["unserved_kwh"], 0)
                for row in dispatch_report["intervals"]:
                    self.assertTrue(math.isclose(
                        row["served_kwh"] + row["unserved_kwh"], row["requested_kwh"],
                        rel_tol=1e-12, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
