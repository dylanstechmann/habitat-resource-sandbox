import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from farm_water import compare as replay_farm
from site_comparison import EXAMPLES, compare_sites


FARM_REPORT = EXAMPLES / "indoor-grow-aggregate.json"
FARM_HANDOFF = EXAMPLES / "farm-water-handoff.json"
MANIFEST = EXAMPLES / "component-manifest.json"
CONSTRUCTION = EXAMPLES / "construction-resources.json"
SHARED_BUS = EXAMPLES / "shared-bus-profiles.json"


def study(profiles_dir=EXAMPLES, **options):
    return compare_sites(profiles_dir, 30, farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF,
                         equipment_manifest=MANIFEST, **options)


class SiteComparisonTests(unittest.TestCase):
    def test_coupled_autonomy_conserves_stocks_and_delays_recovery_and_harvest(self):
        with self.assertRaisesRegex(ValueError, "requires a shared-bus"):
            study(power_coupled_autonomy=True)
        comparison = study(shared_bus=SHARED_BUS, power_coupled_autonomy=True)
        for site in comparison["sites"]:
            for run in site["shared_bus"]["runs"]:
                result = run["power_coupled_autonomy"]
                recovery = harvest = 0.0
                for row, bus in zip(result["intervals"], run["dispatch"]["intervals"], strict=True):
                    self.assertEqual(row["recovered_from_previous_l"], recovery)
                    self.assertEqual(row["harvest_from_previous_kg"], harvest)
                    self.assertAlmostEqual(row["collected_l"] * run["collection_kwh_per_l"],
                                           bus["categories"]["collection"]["served_kwh"])
                    water, food = row["water_l"], row["food_kg"]
                    self.assertAlmostEqual(water["supply"], recovery + row["collected_l"])
                    self.assertAlmostEqual(food["supply"], harvest)
                    for flow in (water, food):
                        self.assertAlmostEqual(flow["start"] + flow["supply"],
                                               flow["delivered"] + flow["end"] + flow["overflow"])
                    recovery, harvest = row["recovered_for_next_l"], row["harvest_for_next_kg"]
                    if not row["base_power_met"]:
                        self.assertEqual((recovery, harvest), (0, 0))
                self.assertEqual((result["final_pending_recovery_l"], result["final_pending_harvest_kg"]),
                                 (recovery, harvest))
                self.assertGreater(result["water_l"]["unmet"], 0)
                self.assertGreater(result["food_kg"]["unmet"], 0)

    def test_free_collection_and_base_overlap_with_larger_farm_request(self):
        from site_comparison import _replay_autonomy_stocks
        profile = dict(initial_water_l=0, water_capacity_l=5, initial_food_kg=0, food_capacity_kg=8,
                       recovery_fraction=0.5, step_hours=1, steps=[{"load_kw": 2}])
        original = dict(start_hour=0, local_water_collection={"potential_l": 4}, import_water_l=0,
                        import_food_kg=0, water_l={"demand": 2}, food_demand_kg=1, potential_harvest_kg=1)
        def result(lighting):
            bus = {"start_hour": 0, "categories": {
                "base_autonomy": {"served_kwh": 0}, "farm_lighting": {"requested_kwh": 5, "served_kwh": lighting},
                "collection": {"served_kwh": 0}}}
            return _replay_autonomy_stocks(profile, [original], [bus], 0)
        served = result(2)
        self.assertEqual(4, served["total_collected_l"])
        self.assertEqual((1, 1), (served["final_pending_recovery_l"], served["final_pending_harvest_kg"]))
        partial = result(1)
        self.assertEqual((0, 0), (partial["final_pending_recovery_l"], partial["final_pending_harvest_kg"]))

    def test_coupled_autonomy_reports_distinct_and_simultaneous_blockers(self):
        from site_comparison import _replay_autonomy_stocks
        original = dict(start_hour=0, local_water_collection={"potential_l": 2}, import_water_l=0,
                        import_food_kg=0, water_l={"demand": 2}, food_demand_kg=0,
                        potential_harvest_kg=3)
        for initial_water, base_served, bucket in (
                (1, 1, None), (1, 0, "base_power_only"),
                (0, 1, "water_shortfall_only"), (0, 0, "both")):
            with self.subTest(initial_water=initial_water, base_served=base_served):
                profile = dict(initial_water_l=initial_water, water_capacity_l=5,
                               initial_food_kg=0, food_capacity_kg=8, recovery_fraction=0.5,
                               step_hours=1, steps=[{"load_kw": 1}])
                bus = {"start_hour": 0, "categories": {
                    "base_autonomy": {"served_kwh": base_served},
                    "farm_lighting": {"requested_kwh": 0, "served_kwh": 0},
                    "collection": {"served_kwh": 1}}}
                result = _replay_autonomy_stocks(profile, [original], [bus], 1)
                row = result["intervals"][0]
                self.assertEqual(result["uncollected_l"], 1)
                self.assertEqual(row["base_power_covered_kwh"], base_served)
                self.assertEqual(result["withheld_recovery_l"],
                                 0 if base_served else row["water_l"]["delivered"] * 0.5)
                expected = {key: (3 if key == bucket else 0) for key in
                            ("base_power_only", "water_shortfall_only", "both")}
                self.assertEqual(result["withheld_harvest_kg"], expected)
                self.assertEqual(sum(expected.values()) + row["harvest_for_next_kg"], 3)

    def test_treatment_coupling_requires_bus_and_keeps_default_output(self):
        with self.assertRaisesRegex(ValueError, "requires a shared-bus"):
            study(power_coupled_treatment=True)
        base = study(shared_bus=SHARED_BUS)
        coupled = study(shared_bus=SHARED_BUS, power_coupled_treatment=True)
        for original, site in zip(base["sites"], coupled["sites"]):
            self.assertEqual(original["occupancy"], site["occupancy"])
            for before, after in zip(original["shared_bus"]["runs"], site["shared_bus"]["runs"]):
                self.assertEqual(before["dispatch"], after["dispatch"])
                water = after["power_coupled_treatment"]
                allocation = after["dispatch"]["categories"]["water_treatment"]["served_kwh"]
                self.assertAlmostEqual(water["treatment_energy_budget"]["allocated_kwh"], allocation)
                self.assertLessEqual(water["treatment_kwh"], allocation + 1e-9)

    def test_treatment_shortfall_reaches_farm_receipts_on_cli(self):
        import subprocess
        import sys
        output = subprocess.check_output([
            sys.executable, "-B", str(Path(__file__).parent / "site_comparison.py"),
            "--days", "4", "--shared-bus", str(EXAMPLES / "treatment-power-shortfall.json"),
            "--power-coupled-treatment",
        ])
        result = json.loads(output)
        earth, moon, mars = result["sites"]
        for site in (earth, moon):
            water = site["shared_bus"]["runs"][0]["power_coupled_treatment"]
            self.assertEqual(water["reclaimed_produced_l"], 0)
            self.assertEqual(water["cases"]["habitat_reclaimed_only"]["makeup_l"], 0)
            self.assertEqual(site["occupancy"][0]["reclaimed_water_l"], 42)
        water = mars["shared_bus"]["runs"][0]["power_coupled_treatment"]
        self.assertAlmostEqual(water["reclaimed_produced_l"], 15.12)
        self.assertAlmostEqual(water["cases"]["habitat_reclaimed_only"]["makeup_l"], 12.96)
        self.assertAlmostEqual(water["pending_transfer_l"], 2.16)
        self.assertEqual(result["scope"]["sustainability"], "not_assessed")

    def test_power_limited_collection_reaches_all_sites_without_changing_occupancy(self):
        original = study()
        result = study(collection_kwh_per_l=2)
        expected = [(360, 360, None), (180, 99, 84), (360, 186, 36)]
        for base, site, amounts in zip(original["sites"], result["sites"], expected, strict=True):
            self.assertEqual(site["occupancy"], base["occupancy"])
            for case in site["autonomy"]:
                collection = case["local_water_collection"]
                self.assertEqual(tuple(collection[k] for k in ("potential_l", "collected_l", "first_limited_hour")),
                                 amounts)
                self.assertEqual(collection["collected_l"] * 2, collection["served_kwh"])
                self.assertEqual(collection["collected_l"] + collection["uncollected_l"], amounts[0])

    def test_collection_cli_output_is_byte_identical(self):
        import subprocess
        import sys

        output = subprocess.check_output([
            sys.executable, str(Path(__file__).parent / "site_comparison.py"),
            "--days", "30", "--collection-kwh-per-l", "2"])
        self.assertEqual(
            hashlib.sha256(output).hexdigest(),
            "b735a2ba78f3980db2193a302210e5cc0961c8b5391d08c7e0904930022b1dbe")

    def test_shared_bus_is_opt_in_and_preserves_independent_site_results(self):
        baseline = study()
        result = study(shared_bus=SHARED_BUS)
        self.assertNotIn("shared_bus", baseline["sites"][0])
        self.assertEqual(result["scope"]["sustainability"], "not_assessed")
        self.assertEqual(result["shared_bus"]["profile_sha256"],
                         hashlib.sha256(SHARED_BUS.read_bytes()).hexdigest())
        self.assertEqual(result["input_sha256"]["shared_bus_profile"],
                         result["shared_bus"]["profile_sha256"])
        for base_site, site in zip(baseline["sites"], result["sites"], strict=True):
            self.assertEqual(site["autonomy"], base_site["autonomy"])
            self.assertEqual(site["occupancy"], base_site["occupancy"])
            runs = site["shared_bus"]["runs"]
            self.assertEqual([run["spare_deliveries_enabled"] for run in runs], [True, False])
            for run in runs:
                dispatch = run["dispatch"]
                totals = dispatch["totals"]
                self.assertAlmostEqual(totals["served_kwh"] + totals["unserved_kwh"],
                                       totals["requested_kwh"])
                self.assertEqual(totals["first_unserved_hour"], 12)
                independent = dispatch["independent_budget"]
                self.assertAlmostEqual(independent["requested_kwh"],
                                       totals["requested_kwh"])
                self.assertAlmostEqual(independent["served_kwh"]
                                       + independent["unserved_kwh"],
                                       independent["requested_kwh"])
                self.assertEqual(independent["carved_out_kwh"], 240)
                self.assertGreater(independent["additional_unserved_kwh"], 0)
                for name in ("air_scrubbing", "water_treatment", "thermal_rejection"):
                    self.assertEqual(dispatch["categories"][name]["unserved_kwh"], 0)
                self.assertGreater(dispatch["categories"]["base_autonomy"]["unserved_kwh"], 0)

    def test_shared_bus_independent_budget_deduplicates_carved_farm(self):
        result = study(shared_bus=SHARED_BUS)
        mars = next(site for site in result["sites"]
                    if site["scenario"] == "mars-subsurface")
        run = next(run for run in mars["shared_bus"]["runs"]
                   if run["spare_deliveries_enabled"])
        dispatch = run["dispatch"]
        independent = dispatch["independent_budget"]
        self.assertAlmostEqual(independent["requested_kwh"],
                               dispatch["totals"]["requested_kwh"])
        self.assertAlmostEqual(independent["unserved_kwh"], 684.0)
        self.assertAlmostEqual(independent["raw_unserved_kwh"], 687.69)
        self.assertAlmostEqual(independent["additional_unserved_kwh"], 1664.08)
        self.assertAlmostEqual(independent["additional_unserved_kwh"],
                               dispatch["totals"]["unserved_kwh"] - 684.0)
        self.assertAlmostEqual(independent["served_kwh"] + independent["unserved_kwh"],
                               independent["requested_kwh"])
        self.assertEqual(independent["carved_out_kwh"], 240)
        base = dispatch["categories"]["base_autonomy"]
        farm = dispatch["categories"]["farm_lighting"]
        collection = dispatch["categories"]["collection"]
        self.assertGreater(farm["independent_unserved_kwh"], 0)
        self.assertLess(farm["independent_unserved_kwh"],
                        farm["independent_requested_kwh"])
        self.assertAlmostEqual(farm["deduplicated_unserved_kwh"],
                               farm["independent_unserved_kwh"])
        self.assertAlmostEqual(
            base["deduplicated_unserved_kwh"],
            base["independent_unserved_kwh"] - farm["independent_unserved_kwh"])
        self.assertAlmostEqual(
            base["deduplicated_unserved_kwh"] + farm["deduplicated_unserved_kwh"]
            + collection["deduplicated_unserved_kwh"],
            independent["unserved_kwh"])

    def test_shared_bus_requires_every_selected_site(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "shared-bus.json"
            document = json.loads(SHARED_BUS.read_bytes())
            document["sites"] = document["sites"][:1]
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing moon-subsurface"):
                study(shared_bus=path, scenario="moon-subsurface")

    def test_sites_keep_controls_and_resource_allocations_distinct(self):
        report = study()
        self.assertEqual(report["duration_hours"], 720)
        self.assertEqual(report["scope"]["sustainability"], "not_assessed")
        self.assertEqual(report["input_sha256"]["farm"]["report_sha256"],
                         hashlib.sha256(FARM_REPORT.read_bytes()).hexdigest())
        earth, moon, mars = report["sites"]
        self.assertEqual([site["scenario"] for site in report["sites"]],
                         ["earth-underground", "moon-subsurface", "mars-subsurface"])
        for site in report["sites"]:
            self.assertEqual([run["mode"] for run in site["autonomy"]],
                             ["scheduled_deliveries", "no_deliveries"])
            self.assertEqual([run["spare_deliveries_enabled"] for run in site["occupancy"]],
                             [True, False])
            for run in site["occupancy"]:
                farm = run["farm_replay_alternative"]
                self.assertAlmostEqual(farm["receipts_l"] + farm["pending_transfer_l"],
                                       run["reclaimed_water_l"])

        self.assertEqual(earth["occupancy"][1]["first_carbon_dioxide_ceiling_hour"], 132)
        self.assertEqual(moon["autonomy"][1]["first_shortfall_hour"], 168)
        self.assertEqual(moon["occupancy"][1]["first_service_loss_hour"]["treatment"], 72)
        self.assertEqual(moon["occupancy"][0]["farm_replay_alternative"]["receipts_l"], 348)
        self.assertEqual(moon["occupancy"][1]["farm_replay_alternative"]["receipts_l"], 30)
        self.assertEqual(mars["autonomy"][1]["first_shortfall_hour"], 120)
        self.assertEqual(mars["occupancy"][1]["first_over_temperature_hour"], 60)

    def test_selection_retains_manifest_pin_and_oxygen_option(self):
        digest = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        report = study(scenario="earth-underground", oxygen_makeup=False, equipment_sha256=digest)
        self.assertEqual(len(report["sites"]), 1)
        self.assertEqual(report["sites"][0]["occupancy"][0]["first_oxygen_floor_hour"], 84)
        self.assertFalse(report["oxygen_makeup_enabled"])
        inventory = report["construction_inventory"]
        self.assertEqual(inventory["source_sha256"], digest)
        self.assertTrue(inventory["expected_sha256_verified"])
        self.assertEqual(inventory["counts"]["unknownEnergy"], len(inventory["unknown_energy_ids"]))
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            study(scenario="earth-underground", equipment_sha256="0" * 64)

    def test_rejects_autonomy_cycle_that_does_not_span_the_report_day(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "profiles"
            shutil.copytree(EXAMPLES, directory)
            path = directory / "subsurface-profiles.json"
            document = json.loads(path.read_bytes())
            document["profiles"][0]["step_hours"] = 10
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "cycle must span 24 hours"):
                study(directory, scenario="earth-underground")

    def test_rejects_mismatched_cross_ledger_input_pins(self):
        def changed_replay(*args, **kwargs):
            report = replay_farm(*args, **kwargs)
            report["recycling_profiles_sha256"] = "0" * 64
            return report

        with patch("site_comparison.compare_farm", side_effect=changed_replay):
            with self.assertRaisesRegex(ValueError, "did not consume the same input bytes"):
                study(scenario="moon-subsurface")

    def test_construction_pin_arithmetic_and_no_recurring_demand_addition(self):
        baseline = study()
        digest = hashlib.sha256(CONSTRUCTION.read_bytes()).hexdigest()
        report = study(construction_resources=CONSTRUCTION, construction_sha256=digest)
        self.assertEqual(report["sites"], baseline["sites"])
        self.assertEqual(report["construction_inventory"], baseline["construction_inventory"])
        self.assertEqual(report["input_sha256"]["construction_resources"], digest)
        self.assertIsNone(baseline["input_sha256"]["construction_resources"])
        construction = report["construction_resources"]
        self.assertEqual(construction["source"]["sha256"], digest)
        self.assertTrue(construction["source"]["expected_sha256_verified"])
        self.assertEqual(construction["construction_energy"]["modeled_only_subtotal_kwh"], 2.5)
        self.assertTrue(construction["comparison"]["quantity_arithmetic_recomputed"])
        self.assertNotIn("construction_energy", json.dumps(report["sites"]))
        self.assertEqual(report["scope"]["sustainability"], "not_assessed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            study(scenario="earth-underground", construction_resources=CONSTRUCTION,
                  construction_sha256="0" * 64)
        for options in ({"construction_resources": CONSTRUCTION}, {"construction_sha256": digest}):
            with self.assertRaisesRegex(ValueError, "supplied together"):
                study(**options)

    def test_integrated_cli_construction_report_is_deterministic(self):
        import subprocess
        import sys

        digest = hashlib.sha256(CONSTRUCTION.read_bytes()).hexdigest()
        command = [sys.executable, str(Path(__file__).parent / "site_comparison.py"),
                   "--scenario", "earth-underground", "--construction-resources", str(CONSTRUCTION),
                   "--expect-construction-sha256", digest]
        first = subprocess.check_output(command)
        self.assertEqual(first, subprocess.check_output(command))
        self.assertEqual(json.loads(first)["construction_resources"]["source"]["sha256"], digest)
        result = subprocess.run(command[:-2], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be supplied together", result.stderr)


if __name__ == "__main__":
    unittest.main()
