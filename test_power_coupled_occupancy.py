"""Tests for power-coupled occupancy replay, site-boundary profiles, and spaceship scope."""

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import shared_bus
from site_comparison import (
    EXAMPLES,
    SUPPORT_INTERFACE_SCHEMA,
    compare_sites,
    export_support_interface,
)


ROOT = Path(__file__).resolve().parent
SITE_COMPARISON = ROOT / "site_comparison.py"
FARM_REPORT = EXAMPLES / "indoor-grow-aggregate.json"
FARM_HANDOFF = EXAMPLES / "farm-water-handoff.json"
MANIFEST = EXAMPLES / "component-manifest.json"
SHARED_BUS = EXAMPLES / "shared-bus-profiles.json"
SHORTFALL_BUS = EXAMPLES / "treatment-power-shortfall.json"
SITE_BOUNDARY_BUS = EXAMPLES / "site-boundary-shared-bus.json"
SPACESHIP_BOUNDARY = EXAMPLES / "spaceship-concept-boundary.json"
WOMB_ROOT = Path("/workspace/artificial-womb-models")

PINNED_SHARED_BUS_SHA256 = (
    "1055a9977f2f97fc65a2bd16ade558f7bd92821ab0239ba9f80cebbb785eeddc"
)
PINNED_DEFAULT_30D_SHA256 = (
    "d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22"
)


def study(days=4, **options):
    return compare_sites(
        EXAMPLES,
        days,
        farm_report=FARM_REPORT,
        farm_handoff=FARM_HANDOFF,
        equipment_manifest=MANIFEST,
        **options,
    )


class PowerCoupledOccupancyTests(unittest.TestCase):
    def test_requires_shared_bus_and_preserves_independent_ledgers(self):
        with self.assertRaisesRegex(ValueError, "requires a shared-bus"):
            study(power_coupled_occupancy=True)

        base = study(days=30, shared_bus=SHARED_BUS)
        coupled = study(days=30, shared_bus=SHARED_BUS, power_coupled_occupancy=True)
        self.assertEqual(coupled["scope"]["sustainability"], "not_assessed")
        self.assertIn("power_coupled_occupancy", coupled["scope"])
        for base_site, site in zip(base["sites"], coupled["sites"], strict=True):
            self.assertEqual(site["autonomy"], base_site["autonomy"])
            self.assertEqual(site["occupancy"], base_site["occupancy"])
            for before, after in zip(
                base_site["shared_bus"]["runs"],
                site["shared_bus"]["runs"],
                strict=True,
            ):
                self.assertEqual(before["dispatch"], after["dispatch"])
                self.assertIn("power_coupled_occupancy", after)

    def test_normal_shared_bus_matches_independent_crossings_and_preserves_mars_stuck_scrubber(self):
        report = study(days=30, shared_bus=SHARED_BUS, power_coupled_occupancy=True)
        by_site = {site["scenario"]: site for site in report["sites"]}

        # Under shared-bus-profiles.json, air_scrubbing and thermal_rejection are
        # fully served (top priorities), so power-coupled replay reproduces the
        # independent occupancy crossings with zero power-induced shortfall.
        for name, site in by_site.items():
            for occ, bus_run in zip(
                site["occupancy"], site["shared_bus"]["runs"], strict=True
            ):
                pco = bus_run["power_coupled_occupancy"]
                air = pco["air"]
                thermal = pco["thermal"]
                self.assertAlmostEqual(air["unscrubbed_co2_kg_from_power"], 0.0)
                self.assertAlmostEqual(thermal["unrejected_heat_kwh_from_power"], 0.0)
                self.assertEqual(
                    air["first_co2_crossing_hour"],
                    occ["first_carbon_dioxide_ceiling_hour"],
                    name,
                )
                self.assertEqual(
                    air["first_o2_crossing_hour"],
                    occ["first_oxygen_floor_hour"],
                    name,
                )
                self.assertEqual(
                    air["co2_ceiling_crossed"],
                    occ["first_carbon_dioxide_ceiling_hour"] is not None,
                )
                self.assertEqual(
                    air["o2_floor_crossed"],
                    occ["first_oxygen_floor_hour"] is not None,
                )
                self.assertEqual(
                    thermal["first_over_temperature_hour"],
                    occ["first_over_temperature_hour"],
                    name,
                )
                self.assertEqual(
                    thermal["first_under_temperature_hour"],
                    occ["first_under_temperature_hour"],
                    name,
                )
                self.assertEqual(
                    thermal["temperature_ceiling_crossed"],
                    occ["first_over_temperature_hour"] is not None,
                )
                self.assertEqual(
                    thermal["temperature_floor_crossed"],
                    occ["first_under_temperature_hour"] is not None,
                )

        # Mars stuck scrubber has zero air_scrubbing requested_kwh in every
        # interval; verify it still crosses CO2 ceiling at hour 60 in both modes.
        mars_runs = by_site["mars-subsurface"]["shared_bus"]["runs"]
        for bus_run in mars_runs:
            self.assertEqual(
                bus_run["dispatch"]["categories"]["air_scrubbing"]["requested_kwh"],
                0.0,
            )
            air = bus_run["power_coupled_occupancy"]["air"]
            self.assertTrue(air["co2_ceiling_crossed"])
            self.assertEqual(air["first_co2_crossing_hour"], 60.0)
            self.assertAlmostEqual(air["max_co2_kg"], 31.1, places=6)
            self.assertAlmostEqual(air["unscrubbed_co2_kg_from_power"], 0.0)

    def test_low_power_shortfall_sheds_thermal_and_air_across_all_sites(self):
        report = study(days=4, shared_bus=SHORTFALL_BUS, power_coupled_occupancy=True)
        by_site = {site["scenario"]: site for site in report["sites"]}

        # Earth & Moon: air_scrubbing is partially served (0.36 kWh/interval vs
        # 0.73/0.48 or 0.85/0.60 kWh) and thermal_rejection is fully shed (0 kWh).
        for name in ("earth-underground", "moon-subsurface"):
            spares_run = by_site[name]["shared_bus"]["runs"][0]
            air = spares_run["power_coupled_occupancy"]["air"]
            thermal = spares_run["power_coupled_occupancy"]["thermal"]
            self.assertGreater(air["unscrubbed_co2_kg_from_power"], 0.0)
            self.assertTrue(thermal["temperature_ceiling_crossed"])
            self.assertFalse(thermal["temperature_floor_crossed"])
            self.assertEqual(thermal["first_temp_crossing_hour"], 12.0)
            self.assertGreater(thermal["max_temp_c"], 26.0)
            self.assertGreater(thermal["unrejected_heat_kwh_from_power"], 0.0)
            # Independent occupancy ledger stayed untouched (no over-temp in 4 days).
            self.assertIsNone(
                by_site[name]["occupancy"][0]["first_over_temperature_hour"]
            )

        # Mars under 30 W shortfall:
        # - Stuck scrubber (zero requested_kwh) STILL crosses CO2 ceiling at hour 60.
        # - Thermal rejection gets partial power in interval 0 and 0 kWh afterwards,
        #   triggering an over-temperature crossing even with spares enabled!
        mars_spares = by_site["mars-subsurface"]["shared_bus"]["runs"][0]
        mars_air = mars_spares["power_coupled_occupancy"]["air"]
        mars_thermal = mars_spares["power_coupled_occupancy"]["thermal"]
        self.assertTrue(mars_air["co2_ceiling_crossed"])
        self.assertEqual(mars_air["first_co2_crossing_hour"], 60.0)
        self.assertAlmostEqual(mars_air["unscrubbed_co2_kg_from_power"], 0.0)
        self.assertTrue(mars_thermal["temperature_ceiling_crossed"])
        self.assertEqual(mars_thermal["first_temp_crossing_hour"], 36.0)
        self.assertGreater(mars_thermal["max_temp_c"], 26.0)
        self.assertGreater(mars_thermal["unrejected_heat_kwh_from_power"], 0.0)
        self.assertIsNone(
            by_site["mars-subsurface"]["occupancy"][0]["first_over_temperature_hour"]
        )

    def test_zero_power_bus_drives_co2_ceiling_and_thermal_crossings(self):
        zero_bus = {
            "schema": "synthetic-shared-electricity-bus-profiles/1",
            "settings": {
                "step_hours": 12,
                "priority": list(shared_bus.CATEGORIES),
                "thermal_kwh_per_rejected_kwh": 0.08,
            },
            "sites": [
                {
                    "id": site_id,
                    "generation_kw_by_interval": [0, 0],
                    "initial_storage_kwh": 0,
                    "storage_capacity_kwh": 0,
                    "collection_kwh_per_l": 2,
                    "maintenance_lift_kw": 0.2,
                }
                for site_id in (
                    "earth-underground",
                    "moon-subsurface",
                    "mars-subsurface",
                )
            ],
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "zero-bus.json"
            path.write_text(json.dumps(zero_bus), encoding="utf-8")
            report = study(days=10, shared_bus=path, power_coupled_occupancy=True)
        for site in report["sites"]:
            spares_run = site["shared_bus"]["runs"][0]
            air = spares_run["power_coupled_occupancy"]["air"]
            thermal = spares_run["power_coupled_occupancy"]["thermal"]
            self.assertTrue(air["co2_ceiling_crossed"], site["scenario"])
            self.assertIsNotNone(air["first_co2_crossing_hour"])
            self.assertGreater(air["max_co2_kg"], 3.0)
            self.assertTrue(thermal["temperature_ceiling_crossed"], site["scenario"])
            self.assertIsNotNone(thermal["first_temp_crossing_hour"])
            self.assertGreater(thermal["unrejected_heat_kwh_from_power"], 0.0)
            if site["scenario"] != "mars-subsurface":
                self.assertGreater(air["unscrubbed_co2_kg_from_power"], 0.0)

    def test_oxygen_floor_crossing_tracked_when_makeup_disabled(self):
        report = study(
            days=10,
            shared_bus=SHARED_BUS,
            power_coupled_occupancy=True,
            oxygen_makeup=False,
        )
        by_site = {site["scenario"]: site for site in report["sites"]}
        expected = {
            "earth-underground": 84.0,
            "moon-subsurface": 48.0,
            "mars-subsurface": 84.0,
        }
        for name, expected_hour in expected.items():
            air = by_site[name]["shared_bus"]["runs"][0]["power_coupled_occupancy"]["air"]
            self.assertTrue(air["o2_floor_crossed"], name)
            self.assertEqual(air["first_o2_crossing_hour"], expected_hour, name)

    def test_conservation_and_direct_export_validation(self):
        report = study(
            days=10,
            shared_bus=SITE_BOUNDARY_BUS,
            power_coupled_autonomy=True,
            power_coupled_occupancy=True,
        )
        for site in report["sites"]:
            for run in site["shared_bus"]["runs"]:
                pco = run["power_coupled_occupancy"]
                for row in pco["air"]["intervals"]:
                    self.assertTrue(
                        math.isclose(
                            row["co2_start_kg"] + row["co2_produced_kg"],
                            row["co2_end_kg"]
                            + row["co2_scrubbed_kg"]
                            + row["plant_co2_uptake_kg"]
                            + row["co2_dump_kg"],
                            rel_tol=1e-12,
                            abs_tol=1e-9,
                        )
                    )
                for row in pco["thermal"]["intervals"]:
                    self.assertTrue(
                        math.isclose(
                            row["temperature_start_c"] * 2.0 + row["generated_kwh"],
                            row["temperature_end_c"] * 2.0 + row["rejected_kwh"],
                            rel_tol=1e-12,
                            abs_tol=1e-9,
                        )
                    )
        with tempfile.TemporaryDirectory() as temporary:
            out_path = Path(temporary) / "direct-coupled.json"
            meta = export_support_interface(
                report, out_path, source="shared_bus_coupled"
            )
            self.assertEqual(meta["source"], "shared_bus_coupled")
            self.assertEqual(meta["schema"], SUPPORT_INTERFACE_SCHEMA)
            self.assertEqual(
                meta["sha256"], hashlib.sha256(out_path.read_bytes()).hexdigest()
            )
            # Re-exporting to existing path fails closed (exclusive write).
            with self.assertRaisesRegex(ValueError, "already exists"):
                export_support_interface(
                    report, out_path, source="shared_bus_coupled"
                )


class SupportInterfaceSourceTests(unittest.TestCase):
    def test_shared_bus_coupled_source_requires_coupled_flags(self):
        with self.assertRaisesRegex(ValueError, "shared_bus_coupled requires"):
            study(support_interface_source="shared_bus_coupled")
        with self.assertRaisesRegex(ValueError, "shared_bus_coupled requires"):
            study(
                shared_bus=SHARED_BUS,
                power_coupled_autonomy=True,
                support_interface_source="shared_bus_coupled",
            )
        with self.assertRaisesRegex(ValueError, "shared_bus_coupled requires"):
            study(
                shared_bus=SHARED_BUS,
                power_coupled_occupancy=True,
                support_interface_source="shared_bus_coupled",
            )
        with self.assertRaisesRegex(ValueError, "support_interface_source must be one of"):
            study(support_interface_source="invalid")

    def test_default_independent_support_interface_is_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            implicit_path = Path(temporary) / "implicit.json"
            explicit_path = Path(temporary) / "explicit.json"
            out_implicit = subprocess.check_output([
                sys.executable,
                "-B",
                str(SITE_COMPARISON),
                "--days",
                "4",
                "--shared-bus",
                str(SHARED_BUS),
                "--power-coupled-autonomy",
                "--power-coupled-treatment",
                "--support-interface-out",
                str(implicit_path),
            ])
            out_explicit = subprocess.check_output([
                sys.executable,
                "-B",
                str(SITE_COMPARISON),
                "--days",
                "4",
                "--shared-bus",
                str(SHARED_BUS),
                "--power-coupled-autonomy",
                "--power-coupled-treatment",
                "--support-interface-out",
                str(explicit_path),
                "--support-interface-source",
                "independent",
            ])
            self.assertEqual(implicit_path.read_bytes(), explicit_path.read_bytes())
            doc_implicit = json.loads(out_implicit)
            doc_explicit = json.loads(out_explicit)
            doc_implicit["support_interface_export"]["path"] = "FIXED"
            doc_explicit["support_interface_export"]["path"] = "FIXED"
            self.assertEqual(doc_implicit, doc_explicit)
            self.assertNotIn("source", doc_implicit["support_interface_export"])

    def test_shared_bus_coupled_support_interface_reflects_power_shortfalls(self):
        with tempfile.TemporaryDirectory() as temporary:
            ind_path = Path(temporary) / "independent.json"
            coupled_path = Path(temporary) / "coupled.json"
            # Under 4-day treatment-power-shortfall.json, independent 4-day autonomy
            # has zero unmet resources, whereas shared-bus coupled replay has energy,
            # water, and food shortfalls plus thermal ceiling crossings on Earth & Moon!
            study(
                days=4,
                shared_bus=SHORTFALL_BUS,
                power_coupled_autonomy=True,
                power_coupled_occupancy=True,
                support_interface_out=ind_path,
                support_interface_source="independent",
            )
            coupled_report = study(
                days=4,
                shared_bus=SHORTFALL_BUS,
                power_coupled_autonomy=True,
                power_coupled_occupancy=True,
                support_interface_out=coupled_path,
                support_interface_source="shared_bus_coupled",
            )
            ind_doc = json.loads(ind_path.read_bytes())
            coupled_doc = json.loads(coupled_path.read_bytes())
            self.assertEqual(coupled_doc["schema"], SUPPORT_INTERFACE_SCHEMA)
            self.assertEqual(
                set(coupled_doc),
                {
                    "schema",
                    "source_schema",
                    "days",
                    "duration_hours",
                    "oxygen_makeup_enabled",
                    "sites",
                    "scope",
                },
            )
            self.assertEqual(
                coupled_report["support_interface_export"]["source"],
                "shared_bus_coupled",
            )
            ind_sites = {s["scenario"]: s["support_interface"] for s in ind_doc["sites"]}
            cpl_sites = {s["scenario"]: s["support_interface"] for s in coupled_doc["sites"]}

            # Independent 4-day autonomy had no shortfalls on any site; coupled has all 3.
            for site_id in ("earth-underground", "moon-subsurface", "mars-subsurface"):
                self.assertEqual(ind_sites[site_id]["shortfall_ratio"], 0.0)
                self.assertFalse(ind_sites[site_id]["reserve_crossing"])
                self.assertAlmostEqual(cpl_sites[site_id]["shortfall_ratio"], 1.0)
                self.assertTrue(cpl_sites[site_id]["reserve_crossing"])
                self.assertTrue(cpl_sites[site_id]["thermal_crossing"])
                self.assertTrue(0.0 <= cpl_sites[site_id]["service_fraction"] <= 1.0)

            # Earth & Moon had thermal_crossing=False independently over 4 days,
            # but thermal_crossing=True when thermal power is shed on the shared bus.
            self.assertFalse(ind_sites["earth-underground"]["thermal_crossing"])
            self.assertTrue(cpl_sites["earth-underground"]["thermal_crossing"])
            self.assertFalse(ind_sites["moon-subsurface"]["thermal_crossing"])
            self.assertTrue(cpl_sites["moon-subsurface"]["thermal_crossing"])

            # Verify exact contract acceptance by artificial-womb-models when present.
            if (WOMB_ROOT / "src/wombmodels").is_dir():
                out_dir = Path(temporary) / "womb-out"
                env = dict(os.environ, PYTHONPATH=str(WOMB_ROOT / "src"))
                result = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "wombmodels",
                        "habitat-interface",
                        str(coupled_path),
                        "--out",
                        str(out_dir),
                    ],
                    cwd=WOMB_ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = json.loads((out_dir / "receipt.json").read_bytes())
                self.assertEqual(
                    receipt["input_sha256"],
                    hashlib.sha256(coupled_path.read_bytes()).hexdigest(),
                )

    def test_cli_support_interface_source_coupled(self):
        with tempfile.TemporaryDirectory() as temporary:
            out_path = Path(temporary) / "coupled-cli.json"
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SITE_COMPARISON),
                    "--days",
                    "10",
                    "--shared-bus",
                    str(SITE_BOUNDARY_BUS),
                    "--power-coupled-autonomy",
                    "--power-coupled-occupancy",
                    "--support-interface-out",
                    str(out_path),
                    "--support-interface-source",
                    "shared_bus_coupled",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(
                report["support_interface_export"]["sha256"],
                hashlib.sha256(out_path.read_bytes()).hexdigest(),
            )
            document = json.loads(out_path.read_bytes())
            self.assertEqual(document["schema"], SUPPORT_INTERFACE_SCHEMA)
            by_site = {s["scenario"]: s["support_interface"] for s in document["sites"]}
            # Earth has full bus service + spill windows in site-boundary-shared-bus.json:
            self.assertEqual(by_site["earth-underground"]["shortfall_ratio"], 0.0)
            self.assertFalse(by_site["earth-underground"]["reserve_crossing"])
            # Moon lunar-night drawdown causes shortfalls plus CO2 & thermal crossings:
            self.assertGreater(by_site["moon-subsurface"]["shortfall_ratio"], 0.0)
            self.assertTrue(by_site["moon-subsurface"]["atmosphere_crossing"])
            self.assertTrue(by_site["moon-subsurface"]["thermal_crossing"])
            # Mars dust storm causes shortfalls + stuck scrubber CO2 + thermal crossings:
            self.assertGreater(by_site["mars-subsurface"]["shortfall_ratio"], 0.0)
            self.assertTrue(by_site["mars-subsurface"]["atmosphere_crossing"])
            self.assertTrue(by_site["mars-subsurface"]["thermal_crossing"])


class SiteBoundaryProfileAndSpaceshipScopeTests(unittest.TestCase):
    def test_pinned_shared_bus_profiles_sha256_is_untouched(self):
        actual = hashlib.sha256(SHARED_BUS.read_bytes()).hexdigest()
        self.assertEqual(actual, PINNED_SHARED_BUS_SHA256)
        default_out = subprocess.check_output(
            [sys.executable, "-B", str(SITE_COMPARISON), "--days", "30"]
        )
        self.assertEqual(
            hashlib.sha256(default_out).hexdigest(), PINNED_DEFAULT_30D_SHA256
        )

    def test_site_boundary_profile_loads_and_differentiates_regimes(self):
        loaded = shared_bus.load_profiles(SITE_BOUNDARY_BUS)
        self.assertEqual(
            set(loaded["sites"]),
            {"earth-underground", "moon-subsurface", "mars-subsurface"},
        )
        # Distinct generation cycle lengths reflecting the three synthetic regimes
        self.assertEqual(
            len(loaded["sites"]["earth-underground"]["generation_kw_by_interval"]), 2
        )
        self.assertEqual(
            len(loaded["sites"]["moon-subsurface"]["generation_kw_by_interval"]), 14
        )
        self.assertEqual(
            len(loaded["sites"]["mars-subsurface"]["generation_kw_by_interval"]), 16
        )

        report = study(
            days=30,
            shared_bus=SITE_BOUNDARY_BUS,
            power_coupled_autonomy=True,
            power_coupled_treatment=True,
            power_coupled_occupancy=True,
        )
        self.assertEqual(report["scope"]["sustainability"], "not_assessed")
        by_site = {site["scenario"]: site for site in report["sites"]}

        # Earth underground: diurnal solar + backup microgrid serves all demand with spill windows
        earth_run = by_site["earth-underground"]["shared_bus"]["runs"][0]
        self.assertAlmostEqual(earth_run["dispatch"]["totals"]["unserved_kwh"], 0.0)
        self.assertGreater(earth_run["dispatch"]["totals"]["storage_overflow_kwh"], 0.0)
        self.assertEqual(
            earth_run["power_coupled_autonomy"]["water_l"]["unmet"], 0.0
        )
        self.assertFalse(
            earth_run["power_coupled_occupancy"]["air"]["co2_ceiling_crossed"]
        )
        self.assertFalse(
            earth_run["power_coupled_occupancy"]["thermal"]["temperature_ceiling_crossed"]
        )

        # Moon subsurface: solar peak overflow followed by lunar-night battery depletion
        moon_run = by_site["moon-subsurface"]["shared_bus"]["runs"][0]
        self.assertGreater(moon_run["dispatch"]["totals"]["storage_overflow_kwh"], 0.0)
        self.assertGreater(moon_run["dispatch"]["totals"]["unserved_kwh"], 0.0)
        self.assertTrue(
            moon_run["power_coupled_occupancy"]["air"]["co2_ceiling_crossed"]
        )
        self.assertGreater(
            moon_run["power_coupled_occupancy"]["air"]["unscrubbed_co2_kg_from_power"],
            0.0,
        )
        self.assertTrue(
            moon_run["power_coupled_occupancy"]["thermal"]["temperature_ceiling_crossed"]
        )
        self.assertLess(
            moon_run["power_coupled_occupancy"]["thermal"]["first_temp_crossing_hour"],
            144.0,
        )

        # Mars subsurface: multi-day dust-storm attenuation sheds thermal & autonomy loads
        mars_run = by_site["mars-subsurface"]["shared_bus"]["runs"][0]
        self.assertAlmostEqual(
            mars_run["dispatch"]["totals"]["storage_overflow_kwh"], 0.0
        )
        self.assertGreater(mars_run["dispatch"]["totals"]["unserved_kwh"], 0.0)
        self.assertTrue(
            mars_run["power_coupled_occupancy"]["air"]["co2_ceiling_crossed"]
        )
        self.assertEqual(
            mars_run["power_coupled_occupancy"]["air"]["first_co2_crossing_hour"],
            60.0,
        )
        self.assertTrue(
            mars_run["power_coupled_occupancy"]["thermal"]["temperature_ceiling_crossed"]
        )
        self.assertGreater(
            mars_run["power_coupled_occupancy"]["thermal"]["unrejected_heat_kwh_from_power"],
            0.0,
        )

    def test_spaceship_concept_boundary_fixture_and_doc_exist_and_stay_deferred(self):
        self.assertTrue(SPACESHIP_BOUNDARY.is_file())
        self.assertTrue((ROOT / "docs/spaceship-scope.md").is_file())
        document = json.loads(SPACESHIP_BOUNDARY.read_text(encoding="utf-8"))
        self.assertEqual(document["schema"], "synthetic-habitat-spaceship-scope/1")
        self.assertEqual(document["status"], "deferred_concept_boundary")
        self.assertEqual(
            document["priority_deployments"],
            ["earth-underground", "moon-subsurface", "mars-subsurface"],
        )
        variant = document["deferred_variant"]
        self.assertIs(variant["simulation_ready"], False)
        self.assertIs(variant["habitability_assessed"], False)
        self.assertEqual(variant["sustainability"], "not_assessed")
        boundary = document["comparison_boundary"]
        self.assertIs(boundary["may_enter_site_comparison"], False)
        self.assertIs(boundary["may_enter_shared_bus_dispatch"], False)
        self.assertIs(boundary["may_export_support_interface"], False)
        ledger_ids = {item["id"] for item in document["missing_physical_ledgers"]}
        self.assertEqual(
            ledger_ids,
            {
                "deep_space_radiator_sink",
                "zero_local_isru_collection",
                "tanked_propellant_and_consumable_resupply_mass",
                "microgravity_fluid_and_ventilation_separation",
                "radiation_shielding_and_dose_budget",
            },
        )
        for item in document["missing_physical_ledgers"]:
            self.assertIs(item["required_before_simulation"], True)


if __name__ == "__main__":
    unittest.main()
