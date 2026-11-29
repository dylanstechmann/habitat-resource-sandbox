"""Validation, pinning and CLI checks for the component-manifest import adapter."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from equipment_import import compare_manifest


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "examples/component-manifest.json"


class EquipmentImportTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def broken_report(self, mutate):
        broken = copy.deepcopy(self.document)
        mutate(broken)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.json"
            path.write_text(json.dumps(broken), encoding="utf-8")
            return compare_manifest(path)

    def test_miniature_manifest_is_accepted_with_coverage(self):
        report = compare_manifest(MANIFEST)
        self.assertEqual(report["schema"], "synthetic-habitat-component-manifest-comparison/1")
        self.assertEqual(report["counts"], {"components": 4, "fleetEntries": 2,
                                            "unknownEnergy": 2, "workPackages": 2})
        self.assertEqual(report["component_kinds"], {"work_package": 2, "fleet_entry": 2})
        self.assertEqual(report["unknown_energy_ids"], ["BF-002", "BW-002"])
        self.assertFalse(report["source"]["expected_sha256_verified"])
        self.assertEqual(report["comparison"]["scenario_conversion"],
                         "not_emitted_for_component_manifests")

    def test_pin_is_verified_and_mismatches_rejected(self):
        digest = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        report = compare_manifest(MANIFEST, expected_sha256=digest)
        self.assertTrue(report["source"]["expected_sha256_verified"])
        with self.assertRaises(ValueError):
            compare_manifest(MANIFEST, expected_sha256="0" * 64)
        with self.assertRaises(ValueError):
            compare_manifest(MANIFEST, expected_sha256="not-a-digest")

    def test_tampered_manifests_are_rejected(self):
        cases = (
            lambda d: d["counts"].__setitem__("components", 5),
            lambda d: next(item for item in d["components"]
                           if item["energyUnknown"]).__setitem__("electricEnergy_kWh", 0),
            lambda d: d.__setitem__("unknownEnergyIds", []),
            lambda d: d["components"].append(copy.deepcopy(d["components"][0])),
            lambda d: d["components"][0].__setitem__("surprise", 1),
            lambda d: d.__setitem__("exportId", "OTHER-EXPORT"),
            lambda d: d["components"][0].__setitem__("componentId", "BX-001"),
            lambda d: d["components"][0].__setitem__("kind", "surprise"),
            lambda d: d.__setitem__("schemaVersion", "2.0.0"),
        )
        for mutate in cases:
            with self.assertRaises(ValueError):
                self.broken_report(mutate)

    def test_cli_is_deterministic_and_reports_coverage(self):
        cmd = [sys.executable, str(ROOT / "equipment_import.py"), str(MANIFEST)]
        first = subprocess.check_output(cmd)
        self.assertEqual(first, subprocess.check_output(cmd))
        report = json.loads(first)
        self.assertEqual(report["report_type"], "offline_component_manifest_comparison")
        self.assertEqual(report["source"]["import_mode"], "offline_explicit_path_no_network")


if __name__ == "__main__":
    unittest.main()
