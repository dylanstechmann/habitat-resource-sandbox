"""Compound-stress profile set, reserve-margin export, and pinned-default checks."""

import hashlib
import json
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


def study(days=6, **options):
    options.setdefault("shared_bus", COMPOUND_BUS)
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


if __name__ == "__main__":
    unittest.main()
