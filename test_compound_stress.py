"""Compound-stress profile set, reserve-margin export, and pinned-default checks."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import shared_bus
from site_comparison import (
    EXAMPLES,
    RESERVE_MARGIN_SCHEMA,
    SUPPORT_INTERFACE_SCHEMA,
    _load_autonomy_profiles,
    _load_occupancy_profiles,
    compare_sites,
    export_reserve_margin,
    export_support_interface,
)


ROOT = Path(__file__).resolve().parent
SITE_COMPARISON = ROOT / "site_comparison.py"
COMPOUND = EXAMPLES / "compound-stress"
COMPOUND_BUS = COMPOUND / "shared-bus-profiles.json"
FARM_REPORT = EXAMPLES / "indoor-grow-aggregate.json"
FARM_HANDOFF = EXAMPLES / "farm-water-handoff.json"
MANIFEST = EXAMPLES / "component-manifest.json"

SCENARIOS = {"earth-humid-heatwave", "mars-dust-storm-sequel", "moon-extended-night"}
OCCUPANCY_FILES = {
    "maintenance": ("maintenance-profiles.json", "synthetic-habitat-maintenance/1"),
    "atmosphere": ("atmosphere-profiles.json", "synthetic-habitat-atmosphere/1"),
    "thermal": ("thermal-profiles.json", "synthetic-habitat-thermal/1"),
    "recycling": ("wastewater-recycling.json", "synthetic-wastewater-recycling/1"),
}
PINNED_SHARED_BUS_SHA256 = (
    "1055a9977f2f97fc65a2bd16ade558f7bd92821ab0239ba9f80cebbb785eeddc"
)
PINNED_DEFAULT_30D_SHA256 = (
    "d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22"
)
PINNED_COLLECTION_SHA256 = (
    "b735a2ba78f3980db2193a302210e5cc0961c8b5391d08c7e0904930022b1dbe"
)
SITE_BOUNDARY_BUS = EXAMPLES / "site-boundary-shared-bus.json"

EQUIPMENT_BUS = COMPOUND / "equipment-support-stress.json"
EQUIPMENT_LIFT_KW = 4.0
PINNED_COMPOUND_RESERVE_SHA256 = (
    "14e371a4dd8f85f7ee4a90b8f7b6b6c8b013373d709f77ba240b8a5cd1e96772"
)
PINNED_COMPOUND_6D_SHA256 = (
    "86e17399c929ebbe42d58354f477a6cfbcb2800e674eafb094ba7dd609fa4f47"
)
MULTILEVEL = EXAMPLES / "multilevel-construction-resources.json"
HUMANOID_ROOT = Path("/workspace/humanoid-robotics")


def study(days=6, **options):
    options.setdefault("shared_bus", COMPOUND_BUS)
    return compare_sites(
        COMPOUND, days,
        farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF, equipment_manifest=MANIFEST,
        **options,
    )


def equipment_study(days=6, **options):
    options.setdefault("shared_bus", EQUIPMENT_BUS)
    return compare_sites(
        COMPOUND, days,
        farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF, equipment_manifest=MANIFEST,
        **options,
    )


def by_site(report):
    return {site["scenario"]: site for site in report["sites"]}


def no_spares_run(site):
    return next(run for run in site["shared_bus"]["runs"]
                if not run["spare_deliveries_enabled"])


class CompoundStressProfileSetTests(unittest.TestCase):
    def test_profile_files_are_complete_and_consistent(self):
        loaded = {}
        for kind, (filename, schema) in OCCUPANCY_FILES.items():
            settings, profiles, digest = _load_occupancy_profiles(COMPOUND / filename, kind)
            self.assertEqual(set(profiles), SCENARIOS, kind)
            loaded[kind] = (settings, profiles, digest)
            self.assertEqual(len(digest), 64)
        step_hours = {settings["step_hours"] for settings, _, _ in loaded.values()}
        self.assertEqual(step_hours, {12.0})
        for name in SCENARIOS:
            counts = {kind: len(profiles[name]["steps"])
                      for kind, (_, profiles, _) in loaded.items()}
            self.assertEqual(set(counts.values()), {2}, name)
            self.assertEqual(12.0 * 60.0 * counts["recycling"], 1440.0)

        autonomy_profiles, autonomy_digest = _load_autonomy_profiles(
            COMPOUND / "subsurface-profiles.json")
        self.assertEqual(set(autonomy_profiles), SCENARIOS)
        self.assertEqual(len(autonomy_digest), 64)
        for name, profile in autonomy_profiles.items():
            self.assertEqual(profile["step_hours"] * len(profile["steps"]), 24, name)

        bus = shared_bus.load_profiles(COMPOUND_BUS)
        self.assertEqual(set(bus["sites"]), SCENARIOS)
        self.assertEqual(bus["settings"]["step_hours"], 12.0)
        self.assertEqual(set(bus["settings"]),
                         {"step_hours", "priority", "thermal_kwh_per_rejected_kwh"})
        for name, site in bus["sites"].items():
            self.assertEqual(set(site), {"generation_kw_by_interval", "initial_storage_kwh",
                                         "storage_capacity_kwh", "collection_kwh_per_l",
                                         "maintenance_lift_kw"})
            self.assertLessEqual(len(site["generation_kw_by_interval"]), 24)

        # Mars dust-storm generation decays across consecutive modeled days.
        mars = bus["sites"]["mars-dust-storm-sequel"]["generation_kw_by_interval"]
        day_totals = [mars[2 * day] + mars[2 * day + 1] for day in range(6)]
        self.assertEqual(day_totals, [7.0, 5.5, 4.0, 2.5, 1.0, 0.5])
        self.assertEqual(day_totals, sorted(day_totals, reverse=True))

        # Moon extended night spans 11 consecutive dark intervals (beyond 10).
        moon = bus["sites"]["moon-extended-night"]["generation_kw_by_interval"]
        self.assertEqual(moon[:11], [0.0] * 11)
        self.assertGreater(moon[11], 0.0)

        # Earth humid heatwave carries the largest thermal rejection demand.
        demands = {}
        for name in SCENARIOS:
            profile = loaded["thermal"][1][name]
            demands[name] = sum(step["rejection_capacity_kwh"] for step in profile["steps"])
        self.assertGreater(demands["earth-humid-heatwave"], demands["mars-dust-storm-sequel"])
        self.assertGreater(demands["earth-humid-heatwave"], demands["moon-extended-night"])

    def test_compound_regime_differentiation(self):
        report = study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        self.assertEqual(report["duration_hours"], 144)
        sites = by_site(report)
        self.assertEqual(set(sites), SCENARIOS)
        unserved = {}
        for name, site in sites.items():
            run = no_spares_run(site)
            unserved[name] = run["dispatch"]["totals"]["unserved_kwh"]
            coupled = run["power_coupled_occupancy"]
            self.assertIn("power_coupled_autonomy", run)
        self.assertAlmostEqual(unserved["earth-humid-heatwave"], 240.315, places=6)
        self.assertAlmostEqual(unserved["mars-dust-storm-sequel"], 542.91, places=6)
        self.assertAlmostEqual(unserved["moon-extended-night"], 770.222, places=6)

        # First thermal ceiling crossings differentiate the three regimes.
        earth_thermal = no_spares_run(sites["earth-humid-heatwave"])["power_coupled_occupancy"]["thermal"]
        mars_thermal = no_spares_run(sites["mars-dust-storm-sequel"])["power_coupled_occupancy"]["thermal"]
        moon_thermal = no_spares_run(sites["moon-extended-night"])["power_coupled_occupancy"]["thermal"]
        self.assertEqual(earth_thermal["first_temp_crossing_hour"], 48.0)
        self.assertEqual(mars_thermal["first_temp_crossing_hour"], 36.0)
        self.assertEqual(moon_thermal["first_temp_crossing_hour"], 24.0)

        # CO2 crossing hours: earth none, mars hour 36 (stuck scrubber), moon hour 24.
        earth_air = no_spares_run(sites["earth-humid-heatwave"])["power_coupled_occupancy"]["air"]
        mars_air = no_spares_run(sites["mars-dust-storm-sequel"])["power_coupled_occupancy"]["air"]
        self.assertIsNone(earth_air["first_co2_crossing_hour"])
        self.assertEqual(mars_air["first_co2_crossing_hour"], 36.0)
        moon_occupancy = next(run for run in sites["moon-extended-night"]["occupancy"]
                              if not run["spare_deliveries_enabled"])
        self.assertEqual(moon_occupancy["first_carbon_dioxide_ceiling_hour"], 24.0)
        self.assertEqual(moon_occupancy["first_oxygen_floor_hour"], 132.0)
        self.assertEqual(moon_occupancy["first_over_temperature_hour"], 72.0)


class CompoundStressReserveMarginTests(unittest.TestCase):
    def test_reserve_margin_export_is_deterministic_and_descriptive(self):
        report = study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "first.json"
            second = Path(temporary) / "second.json"
            meta = export_reserve_margin(report, first)
            export_reserve_margin(report, second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(meta["schema"], RESERVE_MARGIN_SCHEMA)
            self.assertEqual(meta["sha256"], hashlib.sha256(first.read_bytes()).hexdigest())
            self.assertEqual(meta["bytes"], len(first.read_bytes()))
            document = json.loads(first.read_bytes())
            self.assertEqual(document["schema"], RESERVE_MARGIN_SCHEMA)
            self.assertEqual(document["source_schema"], "synthetic-habitat-site-comparison/1")
            self.assertEqual(document["days"], 6)
            self.assertEqual(document["duration_hours"], 144)
            self.assertEqual(document["sustainability"], "not_assessed")
            self.assertIs(document["habitability_assessed"], False)
            self.assertIs(document["physical_operation_authorized"], False)
            self.assertEqual(
                document["shared_bus_profile_sha256"],
                hashlib.sha256(COMPOUND_BUS.read_bytes()).hexdigest(),
            )
            entries = {entry["scenario"]: entry for entry in document["sites"]}
            self.assertEqual(set(entries), SCENARIOS)
            earth = entries["earth-humid-heatwave"]
            self.assertAlmostEqual(
                earth["shared_bus"]["storage_headroom_at_worst_interval_kwh"], 33.81, places=6)
            self.assertAlmostEqual(
                earth["shared_bus"]["unserved_kwh"], 240.315, places=6)
            self.assertEqual(earth["shared_bus"]["first_unserved_hour"], 12.0)
            self.assertEqual(earth["occupancy"]["first_thermal_ceiling_crossing_hour"], 48.0)
            self.assertIsNone(earth["occupancy"]["first_co2_ceiling_crossing_hour"])
            self.assertEqual(earth["shortfall_ratio"], 0.0)
            self.assertEqual(earth["autonomy"]["unmet"]["water_l"], 0.0)
            self.assertAlmostEqual(
                earth["power_coupled"]["water"]["unmet_l"], 187.92, places=6)
            mars = entries["mars-dust-storm-sequel"]
            self.assertEqual(mars["occupancy"]["first_co2_ceiling_crossing_hour"], 36.0)
            self.assertAlmostEqual(mars["power_coupled"]["water"]["unmet_l"], 243.0, places=6)
            self.assertEqual(mars["shortfall_ratio"], 1.0)
            moon = entries["moon-extended-night"]
            self.assertAlmostEqual(
                moon["shared_bus"]["storage_headroom_at_worst_interval_kwh"], 72.0, places=6)
            self.assertEqual(moon["power_coupled"]["thermal"]["first_temp_crossing_hour"], 24.0)
            self.assertAlmostEqual(moon["power_coupled"]["water"]["unmet_l"], 264.0, places=6)
            self.assertGreater(moon["shared_bus"]["unserved_kwh"], mars["shared_bus"]["unserved_kwh"])
            self.assertGreater(mars["shared_bus"]["unserved_kwh"], earth["shared_bus"]["unserved_kwh"])
            self.assertEqual(moon["autonomy"]["unmet"]["energy_kwh"], 504.0)
            # The 4 MiB bound and exclusive create are enforced.
            self.assertLess(meta["bytes"], 4 * 1024 * 1024)

    def test_reserve_margin_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "reserve.json"
            independent = compare_sites(
                COMPOUND, 6, farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF,
                equipment_manifest=MANIFEST)
            with self.assertRaisesRegex(ValueError, "requires a shared-bus replay"):
                export_reserve_margin(independent, path)
            self.assertFalse(path.exists())

            report = study(power_coupled_autonomy=True, power_coupled_occupancy=True)
            meta = export_reserve_margin(report, path)
            self.assertEqual(meta["schema"], RESERVE_MARGIN_SCHEMA)
            with self.assertRaisesRegex(ValueError, "already exists"):
                export_reserve_margin(report, path)

            # The CLI flag requires a shared bus and exits with usage status 2.
            result = subprocess.run(
                [sys.executable, "-B", str(SITE_COMPARISON), "--profiles-dir", str(COMPOUND),
                 "--days", "6", "--reserve-margin-out", str(Path(temporary) / "cli.json")],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("requires a shared-bus replay", result.stderr)

            # The documented CLI invocation writes the same bytes as the function.
            cli_path = Path(temporary) / "cli.json"
            result = subprocess.run(
                [sys.executable, "-B", str(SITE_COMPARISON), "--profiles-dir", str(COMPOUND),
                 "--days", "6", "--shared-bus", str(COMPOUND_BUS),
                 "--power-coupled-autonomy", "--power-coupled-occupancy",
                 "--reserve-margin-out", str(cli_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(cli_path.read_bytes(), path.read_bytes())

    def test_compound_profiles_work_with_shared_bus_coupled_support_interface(self):
        with tempfile.TemporaryDirectory() as temporary:
            coupled_path = Path(temporary) / "coupled.json"
            report = study(
                power_coupled_autonomy=True, power_coupled_occupancy=True,
                support_interface_out=coupled_path, support_interface_source="shared_bus_coupled",
            )
            self.assertEqual(report["support_interface_export"]["source"], "shared_bus_coupled")
            document = json.loads(coupled_path.read_bytes())
            self.assertEqual(document["schema"], SUPPORT_INTERFACE_SCHEMA)
            sites = {site["scenario"]: site["support_interface"] for site in document["sites"]}
            self.assertEqual(set(sites), SCENARIOS)
            for interface in sites.values():
                self.assertTrue(0.0 <= interface["service_fraction"] <= 1.0)
                self.assertTrue(interface["thermal_crossing"])
                # The coupled source surfaces the power-coupled autonomy shortfalls
                # (water and food unmet) on every compound-stress regime.
                self.assertEqual(interface["shortfall_ratio"], 1.0)
            self.assertLess(sites["moon-extended-night"]["service_fraction"],
                            sites["earth-humid-heatwave"]["service_fraction"])


class PinnedDefaultOutputTests(unittest.TestCase):
    def test_pinned_default_outputs_are_untouched(self):
        self.assertEqual(
            hashlib.sha256((EXAMPLES / "shared-bus-profiles.json").read_bytes()).hexdigest(),
            PINNED_SHARED_BUS_SHA256,
        )
        default_out = subprocess.check_output(
            [sys.executable, "-B", str(SITE_COMPARISON), "--days", "30"])
        self.assertEqual(hashlib.sha256(default_out).hexdigest(), PINNED_DEFAULT_30D_SHA256)
        collection_out = subprocess.check_output(
            [sys.executable, "-B", str(SITE_COMPARISON), "--days", "30",
             "--collection-kwh-per-l", "2"])
        self.assertEqual(hashlib.sha256(collection_out).hexdigest(), PINNED_COLLECTION_SHA256)

    def test_site_boundary_mars_and_moon_crossings_are_untouched(self):
        report = compare_sites(
            EXAMPLES, 30, farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF,
            equipment_manifest=MANIFEST, shared_bus=SITE_BOUNDARY_BUS,
            power_coupled_autonomy=True, power_coupled_treatment=True,
            power_coupled_occupancy=True,
        )
        sites = by_site(report)
        mars = sites["mars-subsurface"]["shared_bus"]["runs"][0]
        self.assertEqual(
            mars["power_coupled_occupancy"]["air"]["first_co2_crossing_hour"], 60.0)
        moon = sites["moon-subsurface"]["shared_bus"]["runs"][0]
        self.assertLess(
            moon["power_coupled_occupancy"]["thermal"]["first_temp_crossing_hour"], 144.0)


class EquipmentSupportStressTests(unittest.TestCase):
    """One equipment-support demand/failure case on the Earth compound site."""

    def test_profile_is_additive_and_isolates_the_equipment_support_load(self):
        pinned = shared_bus.load_profiles(COMPOUND_BUS)
        equipment = shared_bus.load_profiles(EQUIPMENT_BUS)
        self.assertEqual(equipment["settings"], pinned["settings"])
        self.assertEqual(set(equipment["sites"]), SCENARIOS)
        earth = equipment["sites"]["earth-humid-heatwave"]
        reference = pinned["sites"]["earth-humid-heatwave"]
        self.assertEqual(earth["maintenance_lift_kw"], EQUIPMENT_LIFT_KW)
        self.assertEqual(reference["maintenance_lift_kw"], 0.2)
        self.assertEqual(
            {key: value for key, value in earth.items() if key != "maintenance_lift_kw"},
            {key: value for key, value in reference.items() if key != "maintenance_lift_kw"},
        )
        for name in ("mars-dust-storm-sequel", "moon-extended-night"):
            self.assertEqual(equipment["sites"][name], pinned["sites"][name])

    def test_equipment_support_failure_shows_unmet_service_over_time(self):
        baseline = study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        report = equipment_study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        base_sites, sites = by_site(baseline), by_site(report)
        for name in ("mars-dust-storm-sequel", "moon-extended-night"):
            self.assertEqual(sites[name], base_sites[name])
        run = no_spares_run(sites["earth-humid-heatwave"])
        base_run = no_spares_run(base_sites["earth-humid-heatwave"])
        totals, base_totals = run["dispatch"]["totals"], base_run["dispatch"]["totals"]
        # The pinned Earth case first fails at hour 12; the stuck support load
        # is unserved from the first interval, so first_unserved_hour moves to 0.
        self.assertEqual(base_totals["first_unserved_hour"], 12.0)
        self.assertEqual(totals["first_unserved_hour"], 0.0)
        self.assertAlmostEqual(base_totals["unserved_kwh"], 240.315, places=6)
        self.assertAlmostEqual(totals["unserved_kwh"], 787.515, places=6)
        self.assertAlmostEqual(
            totals["unserved_kwh"] - base_totals["unserved_kwh"], 547.2, places=6)
        lift = run["dispatch"]["categories"]["maintenance_lift"]
        self.assertEqual(lift["first_unserved_hour"], 0.0)
        self.assertAlmostEqual(lift["requested_kwh"], 576.0, places=6)
        self.assertAlmostEqual(lift["unserved_kwh"], 456.26, places=6)
        unserved_trace = [row["categories"]["maintenance_lift"]["unserved_kwh"]
                          for row in run["dispatch"]["intervals"]]
        self.assertEqual(len(unserved_trace), 12)
        self.assertAlmostEqual(unserved_trace[0], 7.41, places=6)
        self.assertTrue(all(value > 0 for value in unserved_trace))
        self.assertAlmostEqual(sum(unserved_trace), lift["unserved_kwh"], places=6)
        # The unserved support load consumes the surplus that previously
        # carried into storage, so no Earth interval retains stock and later
        # base-autonomy service falls as well.
        self.assertEqual([row["storage_end_kwh"] for row in run["dispatch"]["intervals"]],
                         [0.0] * 12)
        base_unserved = run["dispatch"]["categories"]["base_autonomy"]["unserved_kwh"]
        self.assertAlmostEqual(base_unserved, 234.775, places=6)
        self.assertGreater(
            base_unserved,
            base_run["dispatch"]["categories"]["base_autonomy"]["unserved_kwh"])
        # Occupancy service-loss hours still come from the pinned maintenance
        # schedule; the equipment case adds no failure physics.
        occupancy = next(row for row in sites["earth-humid-heatwave"]["occupancy"]
                         if not row["spare_deliveries_enabled"])
        self.assertEqual(occupancy["first_service_loss_hour"],
                         {"scrubber": None, "treatment": 72.0, "rejection": 36.0})

    def test_equipment_support_demand_is_operating_only(self):
        report = equipment_study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        dispatch = no_spares_run(by_site(report)["earth-humid-heatwave"])["dispatch"]
        totals = dispatch["totals"]
        # Habitat supply is exactly the profile's generation series and the
        # requested total is exactly the sum of the modeled operating demand
        # categories; the farm backlog ledger and any one-time construction
        # allowance are not added to it.
        self.assertAlmostEqual(totals["generation_kwh"], 630.0, places=6)
        self.assertAlmostEqual(
            totals["requested_kwh"],
            sum(dispatch["categories"][name]["requested_kwh"]
                for name in shared_bus.CATEGORIES),
            places=6)
        baseline = study(power_coupled_autonomy=True, power_coupled_occupancy=True)
        base_totals = no_spares_run(
            by_site(baseline)["earth-humid-heatwave"])["dispatch"]["totals"]
        self.assertAlmostEqual(
            totals["requested_kwh"] - base_totals["requested_kwh"], 547.2, places=6)
        occupancy = next(row for row in by_site(report)["earth-humid-heatwave"]["occupancy"]
                         if not row["spare_deliveries_enabled"])
        self.assertEqual(set(occupancy["farm_replay_alternative"]),
                         {"receipts_l", "pending_transfer_l", "unmet_withdrawal_l",
                          "first_shortfall_minute"})
        digest = hashlib.sha256(MULTILEVEL.read_bytes()).hexdigest()
        plain = equipment_study()
        with_construction = equipment_study(
            multilevel_construction=MULTILEVEL, multilevel_sha256=digest)
        self.assertEqual(with_construction["sites"], plain["sites"])
        self.assertEqual(with_construction["input_sha256"]["multilevel_construction_resources"],
                         digest)
        self.assertNotIn("construction_energy", json.dumps(with_construction["sites"]))
        self.assertIn("no recurring habitat operating demand",
                      with_construction["scope"]["multilevel_construction"])

    def test_equipment_support_reserve_margin_export(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "reserve.json"
            second = Path(temporary) / "second.json"
            report = equipment_study(power_coupled_autonomy=True, power_coupled_occupancy=True)
            meta = export_reserve_margin(report, path)
            export_reserve_margin(report, second)
            self.assertEqual(path.read_bytes(), second.read_bytes())
            self.assertEqual(meta["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            document = json.loads(path.read_bytes())
            self.assertEqual(document["schema"], RESERVE_MARGIN_SCHEMA)
            self.assertEqual(document["source_schema"], "synthetic-habitat-site-comparison/1")
            self.assertEqual(document["days"], 6)
            self.assertEqual(document["duration_hours"], 144)
            self.assertEqual(document["sustainability"], "not_assessed")
            self.assertIs(document["habitability_assessed"], False)
            self.assertIs(document["physical_operation_authorized"], False)
            self.assertEqual(document["shared_bus_profile_sha256"],
                             hashlib.sha256(EQUIPMENT_BUS.read_bytes()).hexdigest())
            entries = {entry["scenario"]: entry for entry in document["sites"]}
            earth = entries["earth-humid-heatwave"]
            shared = earth["shared_bus"]
            self.assertEqual(shared["first_unserved_hour"], 0.0)
            self.assertAlmostEqual(shared["unserved_kwh"], 787.515, places=6)
            self.assertAlmostEqual(shared["served_fraction"], 0.458199605783222, places=9)
            self.assertAlmostEqual(
                shared["storage_headroom_at_worst_interval_kwh"], 72.0, places=6)
            self.assertAlmostEqual(shared["minimum_storage_end_kwh"], 0.0, places=6)
            self.assertEqual(earth["occupancy"]["first_service_loss_hour"],
                             {"scrubber": None, "treatment": 72.0, "rejection": 36.0})
            self.assertEqual(earth["occupancy"]["first_thermal_ceiling_crossing_hour"], 48.0)
            self.assertEqual(earth["power_coupled"]["water"]["first_shortfall_hour"], 24.0)
            self.assertAlmostEqual(earth["power_coupled"]["water"]["unmet_l"], 187.92, places=6)
            # Moon and Mars reserve entries are identical to the pinned run.
            pinned_path = Path(temporary) / "pinned.json"
            export_reserve_margin(
                study(power_coupled_autonomy=True, power_coupled_occupancy=True), pinned_path)
            pinned_entries = {entry["scenario"]: entry
                              for entry in json.loads(pinned_path.read_bytes())["sites"]}
            for name in ("mars-dust-storm-sequel", "moon-extended-night"):
                self.assertEqual(entries[name], pinned_entries[name])
            cli_path = Path(temporary) / "cli.json"
            result = subprocess.run(
                [sys.executable, "-B", str(SITE_COMPARISON), "--profiles-dir", str(COMPOUND),
                 "--days", "6", "--shared-bus", str(EQUIPMENT_BUS),
                 "--power-coupled-autonomy", "--power-coupled-occupancy",
                 "--reserve-margin-out", str(cli_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(cli_path.read_bytes(), path.read_bytes())

    def test_existing_compound_reserve_margin_output_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pinned.json"
            export_reserve_margin(
                study(power_coupled_autonomy=True, power_coupled_occupancy=True), path)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             PINNED_COMPOUND_RESERVE_SHA256)
        output = subprocess.check_output(
            [sys.executable, "-B", str(SITE_COMPARISON), "--profiles-dir", str(COMPOUND),
             "--days", "6", "--shared-bus", str(COMPOUND_BUS),
             "--power-coupled-autonomy", "--power-coupled-occupancy"])
        self.assertEqual(hashlib.sha256(output).hexdigest(), PINNED_COMPOUND_6D_SHA256)

    @unittest.skipUnless(ROOT.name == "habitat-resource-sandbox"
                         and (HUMANOID_ROOT / "src/humanoid_robotics").is_dir(),
                         "sibling humanoid-robotics consumer is unavailable")
    def test_reserve_margin_stays_consumer_compatible(self):
        with tempfile.TemporaryDirectory() as temporary:
            equipment_path = Path(temporary) / "equipment.json"
            pinned_path = Path(temporary) / "pinned.json"
            export_reserve_margin(
                equipment_study(power_coupled_autonomy=True, power_coupled_occupancy=True),
                equipment_path)
            export_reserve_margin(
                study(power_coupled_autonomy=True, power_coupled_occupancy=True), pinned_path)
            environment = dict(os.environ, PYTHONPATH=str(HUMANOID_ROOT / "src"))
            command = [sys.executable, "-B", "-m", "humanoid_robotics", "audit-reserve-margin"]
            workspace = str(ROOT.parent)
            pinned = subprocess.run(
                command + [str(pinned_path), "--workspace", workspace],
                cwd=HUMANOID_ROOT, env=environment, capture_output=True, text=True)
            self.assertEqual(pinned.returncode, 0, pinned.stderr)
            pinned_audit = json.loads(pinned.stdout)
            self.assertEqual(pinned_audit["status"], "eligible_for_rehearsal_bookkeeping")
            self.assertTrue(pinned_audit["shared_bus_profile_pin"]["verified"])
            equipment = subprocess.run(
                command + [str(equipment_path), "--workspace", workspace],
                cwd=HUMANOID_ROOT, env=environment, capture_output=True, text=True)
            # The equipment-support export parses and audits, and the pinned
            # artifact check correctly refuses a non-pinned shared-bus profile.
            self.assertEqual(equipment.returncode, 1)
            audit = json.loads(equipment.stdout)
            self.assertEqual(audit["status"], "blocked")
            self.assertEqual(audit["blockers"],
                             ["reserve_margin:shared_bus_profile_digest_mismatch"])
            self.assertFalse(audit["shared_bus_profile_pin"]["verified"])


    @unittest.skipUnless(ROOT.name == "habitat-resource-sandbox"
                         and (HUMANOID_ROOT / "src/humanoid_robotics").is_dir(),
                         "sibling humanoid-robotics consumer is unavailable")
    def test_reserve_margin_explicit_profile_selection_in_consumer(self):
        with tempfile.TemporaryDirectory() as temporary:
            equipment_path = Path(temporary) / "equipment.json"
            export_reserve_margin(
                equipment_study(power_coupled_autonomy=True, power_coupled_occupancy=True),
                equipment_path)
            environment = dict(os.environ, PYTHONPATH=str(HUMANOID_ROOT / "src"))
            command = [sys.executable, "-B", "-m", "humanoid_robotics", "audit-reserve-margin"]
            workspace = str(ROOT.parent)
            default_run = subprocess.run(
                command + [str(equipment_path), "--workspace", workspace],
                cwd=HUMANOID_ROOT, env=environment, capture_output=True, text=True)
            self.assertEqual(default_run.returncode, 1)
            default_audit = json.loads(default_run.stdout)
            self.assertEqual(default_audit["status"], "blocked")
            self.assertEqual(default_audit["blockers"],
                             ["reserve_margin:shared_bus_profile_digest_mismatch"])
            self.assertFalse(default_audit["shared_bus_profile_pin"]["verified"])

            explicit_run = subprocess.run(
                command + [
                    str(equipment_path), "--workspace", workspace,
                    "--shared-bus-profile",
                    "examples/compound-stress/equipment-support-stress.json",
                ],
                cwd=HUMANOID_ROOT, env=environment, capture_output=True, text=True)
            self.assertEqual(explicit_run.returncode, 0, explicit_run.stderr)
            explicit_audit = json.loads(explicit_run.stdout)
            self.assertEqual(explicit_audit["status"], "eligible_for_rehearsal_bookkeeping")
            self.assertEqual(explicit_audit["blockers"], [])
            self.assertTrue(explicit_audit["shared_bus_profile_pin"]["verified"])
            self.assertEqual(
                explicit_audit["shared_bus_profile_pin"]["artifact"],
                "examples/compound-stress/equipment-support-stress.json",
            )
            self.assertEqual(explicit_audit["sustainability"], "not_assessed")
            self.assertIs(explicit_audit["habitability_assessed"], False)
            self.assertIs(explicit_audit["physical_operation_authorized"], False)


if __name__ == "__main__":
    unittest.main()
