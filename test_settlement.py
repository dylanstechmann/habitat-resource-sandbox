"""Tests for settlement-001 scenario validation, habitat contribution, and balance CLI."""

from __future__ import annotations

import copy
import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import settlement

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-001" / "scenario.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-001" / "contributions"
BALANCE_DIR = REPO_ROOT / "examples" / "settlement-001" / "balance"
HABITAT_CONTRIB_PATH = CONTRIBUTIONS_DIR / "habitat-resource-sandbox.json"
TEST_FIXTURES_DIR = REPO_ROOT / "examples" / "settlement-001" / "test-fixtures"

PINNED_SCENARIO_SHA256 = (
    "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00"
)
PINNED_SCENARIO_BYTES = 6432

PINNED_HABITAT_CONTRIB_SHA256 = (
    "b8803899267bc7228a7383fed7626eb8e0ee61ce07899972cf74b059059e3e81"
)
PINNED_HABITAT_CONTRIB_BYTES = 7598

PINNED_CONTRIBUTIONS = {
    "aerial-workload-study": (
        "a3739f8d3668e39cf8e2f393772cc5158e0959f2aee1b7cd921ddefd9734af5b",
        7408,
    ),
    "artificial-womb-models": (
        "ceb2d955c49c32d6a346d26715bfd22744e2947ce6799ed0f86464675a0eab14",
        10752,
    ),
    "base-editing-evidence": (
        "39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031",
        8484,
    ),
    "bioprinting-workbench": (
        "386c15016ca5c5c75fc56021ab6cf10c99fe2c5b30675c04ccb9985c12bccbe8",
        10026,
    ),
    "follow-me-drone-agent": (
        "f4084af57268009d4eb9cc74be972e99b291c9b9a6c780da657b5e4225f45f2b",
        8404,
    ),
    "habitat-resource-sandbox": (
        PINNED_HABITAT_CONTRIB_SHA256,
        PINNED_HABITAT_CONTRIB_BYTES,
    ),
    "humanoid-robotics": (
        "1cc00f5c613f776061736ba26a16925565142b673b617b6878c73fb8436d3e61",
        9305,
    ),
    "iris-color-without-contacts": (
        "f23e60018ba012f42a732e27c2ae696347ec5ee9264747f6f732c360fd4de793",
        7594,
    ),
    "open-construction-equipment": (
        "12ecab632b3105eb03a3e8ae3d1952c0a1f88811522ba7bb356bd9d53c7c939d",
        10197,
    ),
    "organoid-oxygen-lab": (
        "ee0a1e9b5aab2c6e8302c6554d0819276bbcd5d9d8efb17473789939a56ad2b3",
        8038,
    ),
    "organoid-phenotyping": (
        "7b62d3f03cce337d95a2cbecb16f27cbdfe628090af308c2156f8532c1a5b172",
        8366,
    ),
    "regen-workbench": (
        "d44da09bf3ebc6291b437c8daa4632021b94ddb799e4478367f9882a0bc33435",
        10057,
    ),
    "rural-florida-agriculture": (
        "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c",
        10908,
    ),
    "uniStemCourseSimulators": (
        "1bdfdeba1080934a0c42df7090ee28809a0f5496128a38c64aadd08d0cec53f3",
        7931,
    ),
}

PINNED_BALANCE_FILES = {
    "balance-report.json": (
        "738b3e269be66335c4808309abc289da21cbb8b15ed03d208cdf08b0543756e8",
        138831,
    ),
    "balance-report.md": (
        "b7966ef19718fcc2232c57a8f5d60a287810037f0356ff60141e67fe1dd9ce8d",
        24684,
    ),
    "balance.csv": (
        "1f316d2cb7da83cb782042406801cd2b065cad6a9f2cc16baf88fc4cb5bbc594",
        690,
    ),
}


class SettlementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = settlement.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = settlement.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_scenario_digest_and_shape_pinned(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertEqual(settlement.sha256_bytes(raw), PINNED_SCENARIO_SHA256)
        self.assertEqual(self.scenario["schema"], "settlement-scenario/1")
        self.assertEqual(self.scenario["scenario_id"], "settlement-001")
        self.assertEqual(len(self.scenario["resources"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["services"]), 17)
        all_repos = [r for z in self.scenario["zones"] for r in z["repos"]]
        self.assertEqual(len(all_repos), 14)

    def test_habitat_contribution_pin_and_roundtrip(self) -> None:
        self.assertEqual(len(self.habitat_raw), PINNED_HABITAT_CONTRIB_BYTES)
        self.assertEqual(
            settlement.sha256_bytes(self.habitat_raw), PINNED_HABITAT_CONTRIB_SHA256
        )
        rebuilt = settlement.build_habitat_contribution(SCENARIO_PATH, REPO_ROOT)
        self.assertEqual(settlement.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            settlement.validate_contribution(rebuilt, self.scenario, self.scenario_sha),
            [],
        )

    def test_cli_validate_contribution_accepts_valid_and_rejects_invalid(self) -> None:
        ok = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "settlement.py"),
                "validate-contribution",
                str(HABITAT_CONTRIB_PATH),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("OK:", ok.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad.json"
            bad = copy.deepcopy(self.habitat_contrib)
            bad["scenario_sha256"] = "0" * 64
            bad_path.write_bytes(settlement.canonical_json_bytes(bad))
            fail = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement.py"),
                    "validate-contribution",
                    str(bad_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fail.returncode, 2)
            self.assertIn("scenario_sha256 mismatch", fail.stderr)

    def test_validator_rejects_null_status_mismatch(self) -> None:
        # not_assessed with numeric value
        c1 = copy.deepcopy(self.habitat_contrib)
        for entry in c1["resources"]:
            if entry["status"] == "not_assessed":
                entry["value"] = 1.0
                break
        errs1 = settlement.validate_contribution(c1, self.scenario, self.scenario_sha)
        self.assertTrue(any("must be null" in e for e in errs1), errs1)

        # derived with null value
        c2 = copy.deepcopy(self.habitat_contrib)
        for entry in c2["resources"]:
            if entry["status"] == "derived":
                entry["value"] = None
                break
        errs2 = settlement.validate_contribution(c2, self.scenario, self.scenario_sha)
        self.assertTrue(any("must be a number" in e for e in errs2), errs2)

        # bool or negative number rejected
        c3 = copy.deepcopy(self.habitat_contrib)
        c3["resources"][0]["value"] = -5.0
        errs3 = settlement.validate_contribution(c3, self.scenario, self.scenario_sha)
        self.assertTrue(any("finite non-negative" in e for e in errs3), errs3)

        c4 = copy.deepcopy(self.habitat_contrib)
        c4["resources"][0]["value"] = True
        errs4 = settlement.validate_contribution(c4, self.scenario, self.scenario_sha)
        self.assertTrue(any("finite non-negative" in e for e in errs4), errs4)

    def test_validator_rejects_missing_resource_unknown_zone_and_bad_service(self) -> None:
        c_missing = copy.deepcopy(self.habitat_contrib)
        c_missing["resources"] = [
            r for r in c_missing["resources"] if r["resource"] != "food_kcal_per_day"
        ]
        errs_m = settlement.validate_contribution(c_missing, self.scenario, self.scenario_sha)
        self.assertTrue(any("food_kcal_per_day" in e for e in errs_m), errs_m)

        c_zone = copy.deepcopy(self.habitat_contrib)
        c_zone["zone_id"] = "nonexistent-zone"
        errs_z = settlement.validate_contribution(c_zone, self.scenario, self.scenario_sha)
        self.assertTrue(any("zone_id" in e for e in errs_z), errs_z)

        c_repo = copy.deepcopy(self.habitat_contrib)
        c_repo["zone_id"] = "farm"
        errs_r = settlement.validate_contribution(c_repo, self.scenario, self.scenario_sha)
        self.assertTrue(any("not listed under zone" in e for e in errs_r), errs_r)

        c_svc = copy.deepcopy(self.habitat_contrib)
        c_svc["services"].append(
            {
                "service_id": "invalid_custom_service",
                "direction": "provides",
                "counterpart_zone": None,
                "status": "planned",
                "description": "Missing x_ prefix.",
            }
        )
        errs_s = settlement.validate_contribution(c_svc, self.scenario, self.scenario_sha)
        self.assertTrue(any("service_id" in e for e in errs_s), errs_s)

        # Valid x_ extension service passes
        c_ext = copy.deepcopy(self.habitat_contrib)
        c_ext["services"].append(
            {
                "service_id": "x_custom_sensor_loop",
                "direction": "provides",
                "counterpart_zone": "farm",
                "status": "planned",
                "description": "Valid extension service.",
            }
        )
        self.assertEqual(
            settlement.validate_contribution(c_ext, self.scenario, self.scenario_sha), []
        )

    def test_balance_cli_deterministic_on_synthetic_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "run1"
            out2 = Path(tmp) / "run2"
            for out_dir in (out1, out2):
                res = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(REPO_ROOT / "settlement.py"),
                        "balance",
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

            for fname in ("balance-report.json", "balance-report.md", "balance.csv"):
                b1 = (out1 / fname).read_bytes()
                b2 = (out2 / fname).read_bytes()
                self.assertEqual(b1, b2, f"{fname} was not deterministic")

            report = json.loads((out1 / "balance-report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["schema"], "settlement-balance-report/1")
            self.assertEqual(report["sustainability"], "not_assessed")
            self.assertEqual(report["contribution_count"], 2)
            self.assertEqual(report["zones_covered"], ["farm", "life-support"])
            self.assertEqual(len(report["zones_without_contribution"]), 8)
            self.assertEqual(
                report["participation"]["operational"],
                ["habitat-resource-sandbox", "rural-florida-agriculture"],
            )
            self.assertEqual(
                report["participation"]["evidence_or_dimensionless_only"],
                [],
            )
            for rec in report["contributions"]:
                self.assertEqual(rec["participation_class"], "operational")
                self.assertGreaterEqual(rec["numeric_resource_entries"], 1)

            # Electricity deficit: 100 supply - 120 demand = -20
            elec = report["resources"]["electricity_kwh_per_day"]
            self.assertEqual(elec["supply_total"], 100.0)
            self.assertEqual(elec["demand_total"], 120.0)
            self.assertEqual(elec["net"], -20.0)
            self.assertEqual(elec["status"], "deficit")

            # Water surplus: 50 - 30 = 20
            water = report["resources"]["water_l_per_day"]
            self.assertEqual(water["net"], 20.0)
            self.assertEqual(water["status"], "surplus_or_balanced")

            # Consumables fully not_assessed
            cons = report["resources"]["consumables_kg_per_day"]
            self.assertEqual(cons["not_assessed_count"], 2)
            self.assertEqual(cons["status"], "no_assessed_values")
            self.assertTrue(cons["has_unassessed_gaps"])

            # Service matching checks
            self.assertEqual(
                report["services"]["unmet_needs"],
                ["excavation_and_earthworks", "x_pollinator_monitoring"],
            )
            self.assertEqual(report["services"]["unused_provides"], ["air_revitalization"])

            # Gates union deduplicated
            self.assertEqual(
                report["gates"],
                ["Shared gate.", "Synthetic test gate A.", "Synthetic test gate B."],
            )

            # CSV has header + 9 resource rows
            rows = list(csv.DictReader(io.StringIO((out1 / "balance.csv").read_text())))
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["resource"], "electricity_kwh_per_day")
            self.assertEqual(rows[0]["net"], "-20")

            # Markdown contains required sections
            md = (out1 / "balance-report.md").read_text(encoding="utf-8")
            self.assertIn("## Participation classes", md)
            self.assertIn("## Net deficits", md)
            self.assertIn("## `not_assessed` gaps", md)
            self.assertIn("### Unmet service needs", md)
            self.assertIn("## Next integration steps", md)

    def test_participation_class_separates_evidence_only_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "contribs"
            cdir.mkdir()
            for src in TEST_FIXTURES_DIR.glob("*.json"):
                shutil.copyfile(src, cdir / src.name)

            iris_fixture = {
                "schema": "settlement-contribution/1",
                "scenario_id": "settlement-001",
                "scenario_sha256": self.scenario_sha,
                "repo": "iris-color-without-contacts",
                "zone_id": "medical-research",
                "site": "earth-subsurface",
                "synthetic": True,
                "resources": [
                    {
                        "resource": r,
                        "direction": "demand",
                        "value": None,
                        "status": "not_assessed",
                        "basis": "Evidence-only fixture; physical resources not modeled.",
                        "source_ref": "test-fixture",
                    }
                    for r in self.scenario["resources"]
                ],
                "services": [
                    {
                        "service_id": "ocular_pharmacology_evidence",
                        "direction": "provides",
                        "counterpart_zone": "medical-research",
                        "status": "evidence_only",
                        "description": "Synthetic ocular evidence fixture.",
                    }
                ],
                "dependencies": [
                    {"on_repo": "habitat-resource-sandbox", "reason": "Synthetic test dependency."}
                ],
                "gates": ["Synthetic evidence-only gate."],
                "generated_by": "synthetic-test-fixture",
            }
            (cdir / "sample-iris.json").write_bytes(
                settlement.canonical_json_bytes(iris_fixture)
            )

            report, md, _ = settlement.compute_balance(SCENARIO_PATH, cdir)
            self.assertEqual(
                report["participation"]["operational"],
                ["habitat-resource-sandbox", "rural-florida-agriculture"],
            )
            self.assertEqual(
                report["participation"]["evidence_or_dimensionless_only"],
                ["iris-color-without-contacts"],
            )
            by_repo = {c["repo"]: c for c in report["contributions"]}
            self.assertEqual(
                by_repo["iris-color-without-contacts"]["participation_class"],
                "evidence_or_dimensionless_only",
            )
            self.assertEqual(
                by_repo["iris-color-without-contacts"]["numeric_resource_entries"], 0
            )
            self.assertIn("## Participation classes", md)
            self.assertIn("evidence/dimensionless-only: `iris-color-without-contacts`", md)

    def test_fourteen_repo_contributions_and_committed_balance_pinned(self) -> None:
        files = sorted(CONTRIBUTIONS_DIR.glob("*.json"))
        self.assertEqual(len(files), 14)
        for repo, (exp_sha, exp_bytes) in sorted(PINNED_CONTRIBUTIONS.items()):
            path = CONTRIBUTIONS_DIR / f"{repo}.json"
            raw = path.read_bytes()
            self.assertEqual(len(raw), exp_bytes, repo)
            self.assertEqual(settlement.sha256_bytes(raw), exp_sha, repo)
            obj, _ = settlement.load_strict_json(path)
            self.assertEqual(
                settlement.validate_contribution(obj, self.scenario, self.scenario_sha),
                [],
                repo,
            )

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "balance"
            res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement.py"),
                    "balance",
                    str(SCENARIO_PATH),
                    str(CONTRIBUTIONS_DIR),
                    "--out",
                    str(out),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            for fname, (exp_sha, exp_bytes) in sorted(PINNED_BALANCE_FILES.items()):
                committed = (BALANCE_DIR / fname).read_bytes()
                rebuilt = (out / fname).read_bytes()
                self.assertEqual(rebuilt, committed, f"{fname} diverged from committed bytes")
                self.assertEqual(len(committed), exp_bytes, fname)
                self.assertEqual(settlement.sha256_bytes(committed), exp_sha, fname)

        report = json.loads((BALANCE_DIR / "balance-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["contribution_count"], 14)
        self.assertEqual(report["zones_without_contribution"], [])
        self.assertEqual(report["repos_without_contribution"], [])
        self.assertEqual(report["sustainability"], "not_assessed")
        self.assertEqual(report["services"]["unmet_needs"], [])
        self.assertEqual(report["services"]["unused_provides"], [])
        self.assertEqual(
            report["participation"]["evidence_or_dimensionless_only"],
            [
                "artificial-womb-models",
                "base-editing-evidence",
                "iris-color-without-contacts",
            ],
        )
        self.assertEqual(len(report["participation"]["operational"]), 11)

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
                    str(REPO_ROOT / "settlement.py"),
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
