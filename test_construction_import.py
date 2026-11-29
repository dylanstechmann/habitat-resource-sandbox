"""Strict construction-resource arithmetic, pinning and CLI regression tests."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from construction_import import MAX_INPUT_BYTES, compare_construction_resources


ROOT = Path(__file__).resolve().parent
RESOURCE = ROOT / "examples/construction-resources.json"


class ConstructionImportTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads(RESOURCE.read_text(encoding="utf-8"))
        self.digest = hashlib.sha256(RESOURCE.read_bytes()).hexdigest()

    def rejected(self, mutate, pattern=None):
        document = copy.deepcopy(self.document)
        mutate(document)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "resources.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                compare_construction_resources(path)
            if pattern:
                self.assertRegex(str(caught.exception), pattern)

    def test_valid_miniature_recomputes_quantities_and_energy_coverage(self):
        report = compare_construction_resources(RESOURCE)
        self.assertEqual(report["schema"], "synthetic-habitat-construction-resource-comparison/1")
        self.assertEqual(report["quantities"]["concrete"]["grossVolume_m3"], 2.267)
        self.assertEqual(report["quantities"]["earthworks"]["excessLooseHaulOffVolume_m3"], 8.4702)
        self.assertEqual(report["construction_energy"]["modeled_only_subtotal_kwh"], 2.5)
        self.assertEqual(report["construction_energy"]["unknown_work_package_ids"], ["BW-002"])
        self.assertFalse(report["comparison"]["habitat_scenario_emitted"])
        self.assertFalse(report["comparison"]["recurring_operating_demand_added"])
        self.assertFalse(report["source"]["expected_sha256_verified"])

    def test_right_and_wrong_pins_are_explicit(self):
        report = compare_construction_resources(RESOURCE, self.digest)
        self.assertTrue(report["source"]["expected_sha256_verified"])
        self.assertEqual(report["source"]["sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "source SHA-256 mismatch"):
            compare_construction_resources(RESOURCE, "0" * 64)
        with self.assertRaisesRegex(ValueError, "64 hexadecimal"):
            compare_construction_resources(RESOURCE, "bad")

    def test_changed_inputs_or_quantity_outputs_fail_closed(self):
        cases = (
            (lambda d: d["quantityInputs"]["geometry"].__setitem__("internalLength_m", 2.1), "externalLength_m"),
            (lambda d: d["quantities"]["geometry"].__setitem__("excavationVolume_m3", 13), "excavationVolume_m3"),
            (lambda d: d["quantities"]["concrete"].__setitem__("grossVolume_m3", 2.3), "grossVolume_m3"),
            (lambda d: d["quantities"]["earthworks"].__setitem__("excessLooseHaulOffVolume_m3", 0), "excessLoose"),
            (lambda d: d["quantities"]["waterproofing"].__setitem__("wasteAdjustedArea_m2", 0), "wasteAdjusted"),
        )
        for mutate, pattern in cases:
            with self.subTest(pattern=pattern):
                self.rejected(mutate, pattern)

    def test_energy_subtotals_and_zeroed_unknown_attacks_are_rejected(self):
        cases = (
            (lambda d: d["constructionEnergy"].__setitem__("modeledOnlySubtotal_kWh", 0), "modeledOnlySubtotal"),
            (lambda d: d["constructionEnergy"]["workPackages"][0].__setitem__("electricEnergy_kWh", 2), "workPackages"),
            (lambda d: d["constructionEnergy"]["fleet"][0].__setitem__("electricEnergy_kWh", 3), "fleet"),
            (lambda d: d["constructionEnergy"]["workPackages"][1].__setitem__("electricEnergy_kWh", 0), "null, not zero"),
            (lambda d: d["constructionEnergy"]["fleet"][1].__setitem__("electricEnergy_kWh", 0), "null, not zero"),
            (lambda d: d["constructionEnergy"].__setitem__("unknownWorkPackageIds", []), "unknownWorkPackageIds"),
        )
        for mutate, pattern in cases:
            with self.subTest(pattern=pattern):
                self.rejected(mutate, pattern)

    def test_false_flags_scope_status_and_plan_binding_are_enforced(self):
        cases = (
            lambda d: d.__setitem__("constructionAuthorized", True),
            lambda d: d.__setitem__("physicalValidationPerformed", True),
            lambda d: d.__setitem__("habitatDailyOperatingDemandIncluded", True),
            lambda d: d.__setitem__("resourceScope", "DAILY_OPERATING"),
            lambda d: d.__setitem__("status", "REVIEWED"),
            lambda d: d.__setitem__("readinessStatus", "READY"),
            lambda d: d.__setitem__("planRevision", "sha256:" + "0" * 64),
            lambda d: d["constructionEnergy"].__setitem__("projectEnergyEstimateAvailable", True),
        )
        for mutate in cases:
            with self.subTest(mutate=mutate):
                self.rejected(mutate)

    def test_parser_and_file_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            duplicate = root / "duplicate.json"
            duplicate.write_text(RESOURCE.read_text().replace('"schemaVersion": "1.0.0",',
                '"schemaVersion": "1.0.0", "schemaVersion": "1.0.0",', 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                compare_construction_resources(duplicate)
            nonfinite = root / "nonfinite.json"
            nonfinite.write_text(RESOURCE.read_text().replace('"internalLength_m": 2.0',
                '"internalLength_m": NaN', 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-finite"):
                compare_construction_resources(nonfinite)
            oversized = root / "oversized.json"
            oversized.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "byte limit"):
                compare_construction_resources(oversized)
            link = root / "link.json"
            link.symlink_to(RESOURCE)
            with self.assertRaisesRegex(ValueError, "not a symlink"):
                compare_construction_resources(link)
            with self.assertRaisesRegex(ValueError, "regular local file"):
                compare_construction_resources(root)

    def test_cli_is_deterministic_and_errors_are_concise(self):
        command = [sys.executable, str(ROOT / "construction_import.py"), str(RESOURCE),
                   "--expect-sha256", self.digest]
        first = subprocess.check_output(command)
        self.assertEqual(first, subprocess.check_output(command))
        self.assertTrue(first.endswith(b"\n"))
        self.assertEqual(json.loads(first)["source"]["sha256"], self.digest)
        for arguments, message in (([str(RESOURCE), "--expect-sha256", "0" * 64], "SHA-256 mismatch"),
                                   ([str(RESOURCE) + ".missing"], "No such file"),
                                   ([], "arguments are required")):
            result = subprocess.run([sys.executable, str(ROOT / "construction_import.py"), *arguments],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn(message, result.stderr)
            self.assertLess(len(result.stderr), 1000)


if __name__ == "__main__":
    unittest.main()
