"""Validation, determinism and combined-replay checks for multi-level resources."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from multilevel_import import compare_multilevel_construction
from site_comparison import compare_sites, export_support_interface


ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
MULTILEVEL = EXAMPLES / "multilevel-construction-resources.json"
MULTILEVEL_BUS = EXAMPLES / "multilevel-bunker-profiles.json"
FARM_REPORT = EXAMPLES / "indoor-grow-aggregate.json"
FARM_HANDOFF = EXAMPLES / "farm-water-handoff.json"
MANIFEST = EXAMPLES / "component-manifest.json"
SITE_COMPARISON = ROOT / "site_comparison.py"
OCE_EXPORT = Path("/workspace/open-construction-equipment/builds/bunker01/"
                  "construction-resources-multilevel.json")
OCE_SHA256 = "22771174f8ef9579cba1342fef72c12320a517ddf0de2d28fc430d0bf0eaacfc"
DEFAULT_SHA256 = "d7b19acc9398bb675c3eccd6fac182cffa4085b83279fe2c7c1ad7f7a6023a22"
COMBINED_SHA256 = "88e4825be4f4c9c0917546cab1c66b63451431b993f530640848718c8923188e"
OCE_COMBINED_SHA256 = "710e360285f3295e197124e311a09cc421767504846e06c994e08d0a28de6a9f"
WOMB_ROOT = Path("/workspace/artificial-womb-models")


def study(**options):
    return compare_sites(EXAMPLES, 30, farm_report=FARM_REPORT, farm_handoff=FARM_HANDOFF,
                         equipment_manifest=MANIFEST, **options)


def fixture_document():
    return json.loads(MULTILEVEL.read_bytes())


def write_document(directory, document, name="multilevel.json"):
    path = Path(directory) / name
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return path


class MultiLevelImportTests(unittest.TestCase):
    def test_miniature_fixture_recomputes_levels_totals_and_transport(self):
        report = compare_multilevel_construction(MULTILEVEL)
        self.assertEqual(report["schema"],
                         "synthetic-habitat-multilevel-construction-comparison/1")
        scope = report["construction_scope"]
        self.assertEqual(scope["level_count"], 3)
        self.assertFalse(scope["habitable"])
        self.assertTrue(scope["non_habitable"])
        self.assertTrue(scope["construction_blocked"])
        self.assertFalse(scope["gates_resolved"])
        self.assertEqual(scope["unresolved_gate_ids"], ["BG-001", "BG-002"])
        quantities = report["quantities"]["multilevel"]
        self.assertEqual(quantities["levelCount"], 3)
        self.assertEqual(len(quantities["levels"]), 3)
        self.assertAlmostEqual(quantities["totals"]["grossConcreteVolume_m3"], 8.409)
        self.assertAlmostEqual(quantities["totals"]["floorSlabVolume_m3"], 1.122)
        self.assertAlmostEqual(quantities["totals"]["wallShellVolume_m3"], 3.996)
        self.assertAlmostEqual(quantities["totals"]["circulationConcreteVolume_m3"], 2.73)
        self.assertAlmostEqual(quantities["levels"][-1]["roofVolume_m3"], 0.561)
        self.assertAlmostEqual(report["construction_energy"]["modeled_only_subtotal_kwh"], 2.5)
        self.assertEqual(report["construction_energy"]["unknown_work_package_ids"], ["BW-002"])
        transport = report["vertical_transport_energy"]
        self.assertEqual(transport["estimate_status"], "MODELED_SYNTHETIC")
        self.assertEqual(transport["modeled_electric_energy_per_level_kwh"], 4.0)
        self.assertEqual(transport["modeled_only_total_kwh"], 12.0)
        self.assertFalse(transport["included_in_construction_energy_subtotal"])
        self.assertFalse(report["comparison"]["recurring_operating_demand_added"])
        self.assertFalse(report["comparison"]["occupancy_authorized"])

    @unittest.skipUnless(OCE_EXPORT.is_file(), "sibling OCE multi-level export is unavailable")
    def test_real_oce_export_is_accepted_with_its_pin(self):
        report = compare_multilevel_construction(OCE_EXPORT, expected_sha256=OCE_SHA256)
        self.assertTrue(report["source"]["expected_sha256_verified"])
        self.assertEqual(report["construction_scope"]["level_count"], 3)
        self.assertEqual(report["construction_scope"]["unresolved_gate_count"], 15)
        self.assertAlmostEqual(report["quantities"]["multilevel"]["totals"]
                               ["grossConcreteVolume_m3"], 56.8695)
        self.assertEqual(report["vertical_transport_energy"]["modeled_only_total_kwh"], 12.0)
        self.assertEqual(report["construction_energy"]["modeled_only_subtotal_kwh"], 246.0)
        self.assertEqual(len(report["construction_energy"]["unknown_work_package_ids"]), 14)

    def test_revision_labels_are_not_recomputed_and_pin_is_the_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            document = fixture_document()
            tampered = "sha256:" + "0" * 64
            document["planRevision"] = tampered
            document["sources"][0]["revision"] = tampered
            document["constructionEnergy"]["sources"][0]["revision"] = tampered
            path = write_document(temporary, document, "tampered-revision.json")
            original_pin = hashlib.sha256(MULTILEVEL.read_bytes()).hexdigest()

            report = compare_multilevel_construction(path)
            self.assertEqual(report["plan_revision"], tampered)
            verification = report["revision_verification"]
            self.assertEqual(verification["status"], "not_performed")
            self.assertIsNone(verification["verified_binding"])
            self.assertIsNone(verification["pinned_sha256"])
            self.assertTrue(verification["revision_fields_are_producer_labels"])
            self.assertFalse(report["comparison"]["revision_fingerprints_recomputed"])

            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compare_multilevel_construction(path, expected_sha256=original_pin)

            tampered_pin = hashlib.sha256(path.read_bytes()).hexdigest()
            pinned = compare_multilevel_construction(path, expected_sha256=tampered_pin)
            verification = pinned["revision_verification"]
            self.assertEqual(verification["status"], "label_only")
            self.assertEqual(verification["verified_binding"], "full_file_sha256")
            self.assertEqual(verification["pinned_sha256"], tampered_pin)
            self.assertEqual(pinned["plan_revision"], tampered)

            original = compare_multilevel_construction(
                MULTILEVEL, expected_sha256=original_pin)
            self.assertEqual(original["revision_verification"]["status"], "label_only")

    def test_rejects_scope_flags_that_would_imply_habitability_or_release(self):
        cases = (
            ("habitable", True, "habitable"),
            ("nonHabitable", False, "nonHabitable"),
            ("constructionBlocked", False, "constructionBlocked"),
            ("constructionAuthorized", True, "constructionAuthorized"),
            ("habitatDailyOperatingDemandIncluded", True,
             "habitatDailyOperatingDemandIncluded"),
        )
        with tempfile.TemporaryDirectory() as temporary:
            for field, value, pattern in cases:
                document = fixture_document()
                document[field] = value
                path = write_document(temporary, document)
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, pattern):
                    compare_multilevel_construction(path)

    def test_rejects_tampered_level_and_transport_arithmetic(self):
        with tempfile.TemporaryDirectory() as temporary:
            document = fixture_document()
            document["quantities"]["multilevel"]["levels"][1]["levelConcreteVolume_m3"] += 1
            path = write_document(temporary, document, "level.json")
            with self.assertRaisesRegex(ValueError, "levelConcreteVolume_m3"):
                compare_multilevel_construction(path)

            document = fixture_document()
            document["quantities"]["multilevel"]["totals"]["grossConcreteVolume_m3"] += 1
            path = write_document(temporary, document, "total.json")
            with self.assertRaisesRegex(ValueError, "grossConcreteVolume_m3"):
                compare_multilevel_construction(path)

            document = fixture_document()
            document["verticalTransportEnergy"]["modeledOnlyTotal_kWh"] = 13.0
            path = write_document(temporary, document, "transport.json")
            with self.assertRaisesRegex(ValueError, "modeledOnlyTotal_kWh"):
                compare_multilevel_construction(path)

            document = fixture_document()
            document["levelCount"] = 4
            path = write_document(temporary, document, "count.json")
            with self.assertRaisesRegex(ValueError, "levelCount"):
                compare_multilevel_construction(path)

    def test_rejects_unknown_energy_serialized_as_zero(self):
        with tempfile.TemporaryDirectory() as temporary:
            document = fixture_document()
            for row in document["constructionEnergy"]["workPackages"]:
                if row["estimateStatus"] == "UNKNOWN":
                    row["electricEnergy_kWh"] = 0
            path = write_document(temporary, document, "zero-energy.json")
            with self.assertRaisesRegex(ValueError, "null, not zero"):
                compare_multilevel_construction(path)

            document = fixture_document()
            document["verticalTransportEnergy"]["estimateStatus"] = "UNKNOWN"
            document["verticalTransportEnergy"]["modeledElectricEnergyPerLevel_kWh"] = 0
            document["verticalTransportEnergy"]["modeledOnlyTotal_kWh"] = 0
            path = write_document(temporary, document, "zero-transport.json")
            with self.assertRaisesRegex(ValueError, "null, not zero"):
                compare_multilevel_construction(path)

    def test_unknown_vertical_transport_remains_null(self):
        with tempfile.TemporaryDirectory() as temporary:
            document = fixture_document()
            document["quantityInputs"]["multilevel"]["verticalTransport"][
                "electricEnergyPerLevel_kWh"] = None
            transport = document["verticalTransportEnergy"]
            transport["estimateStatus"] = "UNKNOWN"
            transport["modeledElectricEnergyPerLevel_kWh"] = None
            transport["modeledOnlyTotal_kWh"] = None
            path = write_document(temporary, document, "unknown.json")
            report = compare_multilevel_construction(path)
            self.assertEqual(report["vertical_transport_energy"]["estimate_status"], "UNKNOWN")
            self.assertIsNone(
                report["vertical_transport_energy"]["modeled_electric_energy_per_level_kwh"])
            self.assertIsNone(report["vertical_transport_energy"]["modeled_only_total_kwh"])

    def test_rejects_symlink_duplicate_keys_nonfinite_and_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            link = Path(temporary) / "link.json"
            os.symlink(MULTILEVEL, link)
            with self.assertRaisesRegex(ValueError, "symlink"):
                compare_multilevel_construction(link)

            text = MULTILEVEL.read_text(encoding="utf-8")
            duplicate = Path(temporary) / "duplicate.json"
            duplicate.write_text(
                text.replace('"schemaVersion":',
                             '"schemaVersion": "1.0.0", "schemaVersion":', 1),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                compare_multilevel_construction(duplicate)

            nonfinite = Path(temporary) / "nonfinite.json"
            nonfinite.write_text(text.replace('"levelCount": 3', '"levelCount": NaN', 1),
                                 encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-finite"):
                compare_multilevel_construction(nonfinite)

            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compare_multilevel_construction(MULTILEVEL, expected_sha256="0" * 64)

    def test_cli_is_deterministic_and_pin_checked(self):
        digest = hashlib.sha256(MULTILEVEL.read_bytes()).hexdigest()
        command = [sys.executable, str(SITE_COMPARISON), "--multilevel-construction",
                   str(MULTILEVEL), "--expect-multilevel-sha256", digest]
        first = subprocess.check_output(command)
        self.assertEqual(first, subprocess.check_output(command))
        self.assertEqual(json.loads(first)["multilevel_construction_resources"]
                         ["source"]["sha256"], digest)
        result = subprocess.run(command[:-2], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be supplied together", result.stderr)

    def test_default_site_comparison_remains_byte_identical(self):
        output = subprocess.check_output([sys.executable, str(SITE_COMPARISON), "--days", "30"])
        self.assertEqual(hashlib.sha256(output).hexdigest(), DEFAULT_SHA256)
        self.assertNotIn("multilevel_construction_resources", json.loads(output))

    def test_combined_multilevel_and_shared_bus_replay_conserves(self):
        baseline = study()
        digest = hashlib.sha256(MULTILEVEL.read_bytes()).hexdigest()
        report = study(shared_bus=MULTILEVEL_BUS, multilevel_construction=MULTILEVEL,
                       multilevel_sha256=digest)
        self.assertEqual(report["scope"]["sustainability"], "not_assessed")
        self.assertEqual(report["input_sha256"]["multilevel_construction_resources"], digest)
        multilevel = report["multilevel_construction_resources"]
        self.assertEqual(multilevel["source"]["sha256"], digest)
        self.assertEqual(multilevel["vertical_transport_energy"]["modeled_only_total_kwh"], 12.0)
        totals = multilevel["quantities"]["multilevel"]["totals"]
        self.assertAlmostEqual(
            totals["floorSlabVolume_m3"] + totals["wallShellVolume_m3"]
            + totals["roofVolume_m3"] + totals["circulationConcreteVolume_m3"],
            totals["grossConcreteVolume_m3"])
        for base_site, site in zip(baseline["sites"], report["sites"], strict=True):
            self.assertEqual(site["autonomy"], base_site["autonomy"])
            self.assertEqual(site["occupancy"], base_site["occupancy"])
            for run in site["shared_bus"]["runs"]:
                dispatch = run["dispatch"]
                totals = dispatch["totals"]
                self.assertTrue(abs(totals["served_kwh"] + totals["unserved_kwh"]
                                    - totals["requested_kwh"]) < 1e-9)
                self.assertEqual(totals["first_unserved_hour"], 12)
                self.assertGreater(dispatch["categories"]["maintenance_lift"]
                                   ["unserved_kwh"], 0)
        self.assertNotIn("multilevel_construction_resources", baseline)

    def test_combined_cli_is_deterministic(self):
        command = [sys.executable, str(SITE_COMPARISON), "--days", "30",
                   "--shared-bus", "examples/multilevel-bunker-profiles.json",
                   "--multilevel-construction", "examples/multilevel-construction-resources.json",
                   "--expect-multilevel-sha256",
                   hashlib.sha256(MULTILEVEL.read_bytes()).hexdigest()]
        first = subprocess.check_output(command, cwd=ROOT)
        self.assertEqual(first, subprocess.check_output(command, cwd=ROOT))
        self.assertEqual(hashlib.sha256(first).hexdigest(), COMBINED_SHA256)

    @unittest.skipUnless(OCE_EXPORT.is_file(), "sibling OCE multi-level export is unavailable")
    def test_combined_cli_with_real_oce_export_is_deterministic(self):
        command = [sys.executable, str(SITE_COMPARISON), "--days", "30",
                   "--shared-bus", "examples/multilevel-bunker-profiles.json",
                   "--multilevel-construction", str(OCE_EXPORT),
                   "--expect-multilevel-sha256", OCE_SHA256]
        first = subprocess.check_output(command, cwd=ROOT)
        self.assertEqual(first, subprocess.check_output(command, cwd=ROOT))
        self.assertEqual(hashlib.sha256(first).hexdigest(), OCE_COMBINED_SHA256)


class SupportInterfaceTests(unittest.TestCase):
    def test_export_is_derived_bounded_and_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "support.json"
            report = study(support_interface_out=path)
            raw = path.read_bytes()
            metadata = report["support_interface_export"]
            self.assertEqual(metadata["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(metadata["bytes"], len(raw))
            self.assertEqual(metadata["derivation"]["autonomy_case"], "no_deliveries")
            document = json.loads(raw)
            self.assertEqual(set(document), {
                "schema", "source_schema", "days", "duration_hours",
                "oxygen_makeup_enabled", "sites", "scope"})
            self.assertEqual(document["schema"],
                             "synthetic-habitat-support-interface-input/1")
            self.assertEqual(document["source_schema"],
                             "synthetic-habitat-site-comparison/1")
            self.assertEqual(document["days"], 30)
            self.assertEqual(document["duration_hours"], 720)
            expected = {
                "earth-underground": (1 / 3, 0.0, False, True, False, True),
                "moon-subsurface": (1 / 3, 2 / 3, True, False, True, True),
                "mars-subsurface": (0.0, 1 / 3, True, True, True, True),
            }
            self.assertEqual([site["scenario"] for site in document["sites"]],
                             list(expected))
            for site in document["sites"]:
                self.assertEqual(set(site), {"scenario", "support_interface",
                                             "autonomy", "occupancy"})
                interface = site["support_interface"]
                self.assertEqual(set(interface), {
                    "service_fraction", "reserve_crossing", "shortfall_ratio",
                    "atmosphere_crossing", "thermal_crossing", "maintenance_crossing"})
                self.assertTrue(0.0 <= interface["service_fraction"] <= 1.0)
                self.assertTrue(0.0 <= interface["shortfall_ratio"] <= 1.0)
                values = (
                    interface["service_fraction"], interface["shortfall_ratio"],
                    interface["reserve_crossing"], interface["atmosphere_crossing"],
                    interface["thermal_crossing"], interface["maintenance_crossing"],
                )
                reference = expected[site["scenario"]]
                for actual, wanted in zip(values, reference, strict=True):
                    if isinstance(wanted, bool):
                        self.assertIs(actual, wanted)
                    else:
                        self.assertAlmostEqual(actual, wanted)
            with self.assertRaisesRegex(ValueError, "already exists"):
                export_support_interface(report, path)

    def test_cli_flag_writes_the_support_interface(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "support.json"
            result = subprocess.run(
                [sys.executable, str(SITE_COMPARISON), "--days", "30",
                 "--support-interface-out", str(path)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["support_interface_export"]["sha256"],
                             hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                "73837c5223455ddabe10d529d04e39c3eeaa98e4da652424ea1613ba56c67ba3")
            document = json.loads(path.read_bytes())
            self.assertEqual(document["schema"],
                             "synthetic-habitat-support-interface-input/1")

    def test_export_is_deterministic_across_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "first.json"
            second = Path(temporary) / "second.json"
            study(support_interface_out=first)
            study(support_interface_out=second)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    @unittest.skipUnless((WOMB_ROOT / "src/wombmodels").is_dir(),
                         "sibling womb consumer is unavailable")
    def test_round_trip_is_accepted_by_the_womb_consumer(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "support.json"
            output = Path(temporary) / "womb-output"
            study(support_interface_out=source)
            environment = dict(os.environ, PYTHONPATH=str(WOMB_ROOT / "src"))
            result = subprocess.run(
                [sys.executable, "-B", "-m", "wombmodels", "habitat-interface",
                 str(source), "--out", str(output)],
                cwd=WOMB_ROOT, env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            receipt = json.loads((output / "receipt.json").read_bytes())
            self.assertEqual(receipt["input_sha256"],
                             hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(receipt["bundle_kind"],
                             "dimensionless_habitat_support_interface")
            self.assertTrue((output / "support_interface_summary.json").is_file())


if __name__ == "__main__":
    unittest.main()
