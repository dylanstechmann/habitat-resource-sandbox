"""Tests for settlement-002 multi-site scenario contract, validator, habitat emitter, and balance CLI."""

from __future__ import annotations

import copy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement as v1
import settlement_multisite as v2

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-002" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-002"
    / "contributions"
    / "habitat-resource-sandbox.json"
)
TEST_FIXTURES_DIR = REPO_ROOT / "examples" / "settlement-002" / "test-fixtures"

PINNED_SCENARIO_V2_SHA256 = (
    "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea"
)
PINNED_SCENARIO_V2_BYTES = 9129

PINNED_HABITAT_V2_SHA256 = (
    "d35900e4fe968042f2ca6efd06676fd2b48c5eaee8fab1af08d1d7bf6c92c152"
)
PINNED_HABITAT_V2_BYTES = 33611


class SettlementMultisiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = v2.load_scenario_v2(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = v1.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_scenario_v2_digest_and_shape_pinned(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_V2_BYTES)
        self.assertEqual(v1.sha256_bytes(raw), PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(self.scenario["schema"], "settlement-scenario/2")
        self.assertEqual(self.scenario["scenario_id"], "settlement-002")
        self.assertEqual(len(self.scenario["sites"]), 7)
        self.assertEqual(len(self.scenario["deferred_sites"]), 1)
        self.assertEqual(self.scenario["deferred_sites"][0]["site_id"], "deep-space-ship")
        self.assertEqual(len(self.scenario["resources"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["services"]), 17)

    def test_habitat_v2_contribution_pin_and_roundtrip(self) -> None:
        self.assertEqual(len(self.habitat_raw), PINNED_HABITAT_V2_BYTES)
        self.assertEqual(v1.sha256_bytes(self.habitat_raw), PINNED_HABITAT_V2_SHA256)
        rebuilt = v2.build_habitat_contribution_v2(SCENARIO_PATH, REPO_ROOT)
        self.assertEqual(v1.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            v2.validate_contribution_v2(rebuilt, self.scenario, self.scenario_sha),
            [],
        )
        # Spot-check real fixture derivations across sites
        by_site = {sp["site_id"]: sp for sp in rebuilt["site_profiles"]}
        self.assertEqual(len(by_site), 7)
        sat_res = {(r["resource"], r["direction"]): r["value"] for r in by_site["satellite-platform"]["resources"]}
        self.assertEqual(sat_res[("electricity_kwh_per_day", "supply")], 44.0)
        self.assertEqual(sat_res[("crew_hours_per_day", "supply")], 0.0)
        earth_res = {(r["resource"], r["direction"]): r["value"] for r in by_site["earth-subsurface"]["resources"]}
        self.assertEqual(earth_res[("crew_hours_per_day", "supply")], 144.0)
        self.assertEqual(earth_res[("food_kcal_per_day", "demand")], 52800.0)

    def test_validator_rejects_missing_site_bad_applicability_and_null_mismatch(self) -> None:
        c_missing_site = copy.deepcopy(self.habitat_contrib)
        c_missing_site["site_profiles"] = c_missing_site["site_profiles"][:-1]
        errs_s = v2.validate_contribution_v2(c_missing_site, self.scenario, self.scenario_sha)
        self.assertTrue(any("must cover all 7 scenario sites" in e for e in errs_s), errs_s)

        c_bad_app = copy.deepcopy(self.habitat_contrib)
        c_bad_app["site_profiles"][0]["applicability"] = "maybe"
        errs_a = v2.validate_contribution_v2(c_bad_app, self.scenario, self.scenario_sha)
        self.assertTrue(any("applicability" in e for e in errs_a), errs_a)

        c_null = copy.deepcopy(self.habitat_contrib)
        c_null["site_profiles"][0]["resources"][0]["value"] = None
        errs_n = v2.validate_contribution_v2(c_null, self.scenario, self.scenario_sha)
        self.assertTrue(any("must be a number" in e for e in errs_n), errs_n)

        c_sha = copy.deepcopy(self.habitat_contrib)
        c_sha["scenario_sha256"] = "0" * 64
        errs_h = v2.validate_contribution_v2(c_sha, self.scenario, self.scenario_sha)
        self.assertTrue(any("scenario_sha256 mismatch" in e for e in errs_h), errs_h)

    def test_balance_multisite_cli_deterministic_and_participation_split(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "run1"
            out2 = Path(tmp) / "run2"
            for out_dir in (out1, out2):
                res = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(REPO_ROOT / "settlement_multisite.py"),
                        "balance-multisite",
                        str(SCENARIO_PATH),
                        str(TEST_FIXTURES_DIR),
                        "--out",
                        str(out_dir),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)

            expected_files = (
                "multisite-balance.json",
                "multisite-balance.md",
                "multisite-balance.csv",
                "site-summary.csv",
            )
            for fname in expected_files:
                self.assertEqual(
                    (out1 / fname).read_bytes(),
                    (out2 / fname).read_bytes(),
                    f"{fname} was not deterministic",
                )

            report = json.loads((out1 / "multisite-balance.json").read_text(encoding="utf-8"))
            self.assertEqual(report["schema"], "settlement-multisite-balance/2")
            self.assertEqual(report["sustainability"], "not_assessed")
            self.assertEqual(report["site_count"], 7)
            self.assertEqual(report["contribution_count"], 3)
            self.assertEqual(
                report["participation"]["operational"],
                ["habitat-resource-sandbox", "rural-florida-agriculture"],
            )
            self.assertEqual(
                report["participation"]["evidence_or_dimensionless_only"],
                ["iris-color-without-contacts"],
            )

            # Earth electricity deficit: 100 - 150 = -50, modules_needed = ceil(150/100) = 2
            earth = report["sites"]["earth-subsurface"]
            self.assertEqual(earth["resources"]["electricity_kwh_per_day"]["net"], -50.0)
            self.assertEqual(earth["scaling_diagnostic"]["electricity_modules_needed"], 2)

            # Satellite platform: farm is not_applicable, electricity net = +50
            sat = report["sites"]["satellite-platform"]
            self.assertEqual(sat["applicability_counts"]["not_applicable"], 1)
            self.assertEqual(sat["resources"]["electricity_kwh_per_day"]["net"], 50.0)

            # CSV row counts: 63 rows (7*9) + 7 site summary rows
            m_rows = list(csv.DictReader(io.StringIO((out1 / "multisite-balance.csv").read_text())))
            s_rows = list(csv.DictReader(io.StringIO((out1 / "site-summary.csv").read_text())))
            self.assertEqual(len(m_rows), 63)
            self.assertEqual(len(s_rows), 7)

            md = (out1 / "multisite-balance.md").read_text(encoding="utf-8")
            self.assertIn("## 7-site comparative summary", md)
            self.assertIn("## Diagnostic module scaling", md)
            self.assertIn("deep-space-ship", md)

    def test_symlink_out_guard_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "real.json"
            target.write_text("{}", encoding="utf-8")
            link = Path(tmp) / "link.json"
            link.symlink_to(target)
            res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_multisite.py"),
                    "emit-habitat",
                    "--out",
                    str(link),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 2)
            self.assertIn("symlink", res.stderr)


if __name__ == "__main__":
    unittest.main()
