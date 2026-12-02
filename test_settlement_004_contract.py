"""Tests for settlement-004 20-repo operations & longevity contract, validator, and habitat emitter."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_004_contract as s4

REPO_ROOT = Path(__file__).resolve().parent
BASE_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-003" / "scenario.json"
BASE_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-003" / "allocation" / "allocation.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-004" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "contributions" / "habitat-resource-sandbox.json"
)

PINNED_SCENARIO_SHA256 = "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b"
PINNED_SCENARIO_BYTES = 12094
PINNED_HABITAT_SHA256 = "f7f2ca009ce5b40fb945f9140586f6932a82c01a203154b07a0c4e5e03a9e50b"
PINNED_HABITAT_BYTES = 17412


def _sample_link(repo: str = "habitat-resource-sandbox", depth: str = "in_silico_or_synthetic_only") -> dict[str, object]:
    return {
        "link_id": f"{repo}:sample-link",
        "hallmarks": ["cellular_senescence", "mitochondrial_dysfunction"],
        "approach": "in_vitro_models",
        "evidence_level": "synthetic_fixture",
        "evidence_depth": depth,
        "description": "Synthetic illustrative link for settlement-004 validator unit tests.",
        "source_ref": "air.py",
    }


class Settlement004ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = s4.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = s4.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_scenario_pin_reemit_and_20_repo_vocab(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertEqual(s4.sha256_bytes(raw), PINNED_SCENARIO_SHA256)
        rebuilt = s4.build_scenario(BASE_SCENARIO_PATH, BASE_ALLOCATION_PATH)
        self.assertEqual(s4.canonical_json_bytes(rebuilt), raw)
        self.assertEqual(s4.validate_scenario(rebuilt), [])

        self.assertEqual(self.scenario["schema"], "settlement-operations-scenario/2")
        self.assertEqual(self.scenario["scenario_id"], "settlement-004")
        self.assertEqual(self.scenario["horizon"], "week")
        self.assertEqual(
            self.scenario["base_scenario"],
            {
                "scenario_id": "settlement-003",
                "sha256": "c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6",
                "allocation_sha256": "03122bf6e83c49f1d98fe61b181196f859a70617f59e6a5668a1f9b4c1a41fac",
            },
        )
        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["contributing_repos"]), 20)
        self.assertEqual(self.scenario["contributing_repos"], sorted(self.scenario["contributing_repos"]))
        self.assertEqual(len(self.scenario["performer_classes"]), 6)
        self.assertEqual(len(self.scenario["skills"]), 22)
        self.assertEqual(len(self.scenario["safety_classes"]), 4)
        self.assertEqual(len(self.scenario["readiness"]), 7)
        self.assertEqual(len(self.scenario["statuses"]), 3)
        self.assertEqual(len(self.scenario["hallmarks"]), 12)
        self.assertEqual(len(self.scenario["approaches"]), 7)
        self.assertEqual(len(self.scenario["evidence_levels"]), 3)
        self.assertEqual(
            self.scenario["evidence_depth_grades"],
            [
                "E4_human_or_lifespan",
                "E3_in_vivo_model",
                "E2_target_engagement",
                "E1_in_vitro_or_correlative",
                "E0_hypothesis_or_slogan",
                "in_silico_or_synthetic_only",
                "curriculum_only",
            ],
        )

        by_site = {s["site_id"]: s for s in self.scenario["sites"]}
        ship = by_site["deep-space-ship"]
        self.assertEqual(ship["tier"], "comparative_transit_ledger")
        self.assertEqual(ship["title"], "Deep-Space Transit Habitat (Comparative 5/5 Ledger)")
        self.assertEqual(ship["gravity_g"], 0.0)
        self.assertEqual(ship["atmosphere_mode"], "closed_cabin_microgravity")
        self.assertEqual(ship["resupply_mode"], "tanked_zero_isru_discrete_docking")
        self.assertEqual(ship["boundary_ref"], "examples/spaceship-concept-boundary.json")
        self.assertEqual(ship["source_fixture"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")

        med_zone = next(z for z in self.scenario["zones"] if z["zone_id"] == "medical-research")
        self.assertEqual(
            med_zone["repos"],
            [
                "anagen",
                "geroscience-compound-atlas",
                "iris-color-without-contacts",
                "regen-benchmark-kit",
                "regen-workbench",
                "senescence-module-score",
                "senolytic-likeness-screen",
            ],
        )

    def test_habitat_contribution_pin_reemit_and_deep_space_unlock(self) -> None:
        self.assertEqual(len(self.habitat_raw), PINNED_HABITAT_BYTES)
        self.assertEqual(s4.sha256_bytes(self.habitat_raw), PINNED_HABITAT_SHA256)
        rebuilt = s4.build_habitat_contribution(SCENARIO_PATH, BASE_BALANCE_PATH)
        self.assertEqual(s4.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            s4.validate_contribution(self.habitat_contrib, self.scenario, self.scenario_sha, repo_root=REPO_ROOT),
            [],
        )

        caps = {c["capability_id"]: c for c in self.habitat_contrib["capabilities"]}
        self.assertEqual(len(caps), 9)
        ship_cap = caps["habitat-resource-sandbox:crew-deep-space-ship"]
        self.assertEqual(ship_cap["hours_per_week"], "144")
        self.assertEqual(ship_cap["readiness"], "R0")
        self.assertEqual(ship_cap["status"], "declared_assumption")
        self.assertEqual(ship_cap["source_ref"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-subsurface"]["hours_per_week"], "653.803332")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-surface-rural-florida"]["hours_per_week"], "80")
        self.assertEqual(caps["habitat-resource-sandbox:crew-satellite-platform"]["hours_per_week"], "0")

        tasks = {t["task_id"]: t for t in self.habitat_contrib["tasks"]}
        self.assertEqual(len(tasks), 8)
        ship_t1 = tasks["habitat-resource-sandbox:deep-space-radiator-and-phase-separator-inspection"]
        self.assertEqual(ship_t1["required_skills"], ["instrument_operation"])
        self.assertEqual(ship_t1["safety_class"], "S2_human_in_loop")
        self.assertEqual(ship_t1["hours_per_week"], "4")
        self.assertEqual(ship_t1["site_ids"], ["deep-space-ship"])
        self.assertEqual(ship_t1["source_ref"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")

        ship_t2 = tasks["habitat-resource-sandbox:deep-space-ventilation-and-water-loop-servicing"]
        self.assertEqual(ship_t2["required_skills"], ["liquid_handling", "machine_maintenance"])
        self.assertEqual(ship_t2["safety_class"], "S2_human_in_loop")
        self.assertEqual(ship_t2["hours_per_week"], "6")
        self.assertEqual(ship_t2["site_ids"], ["deep-space-ship"])
        self.assertEqual(ship_t2["source_ref"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")

        ship_t3 = tasks["habitat-resource-sandbox:deep-space-hull-radiator-eva-check"]
        self.assertEqual(ship_t3["required_skills"], ["eva_microgravity_servicing"])
        self.assertEqual(ship_t3["safety_class"], "S2_human_in_loop")
        self.assertEqual(ship_t3["hours_per_week"], "3")
        self.assertEqual(ship_t3["site_ids"], ["deep-space-ship"])
        self.assertEqual(ship_t3["source_ref"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")

    def test_evidence_depth_positive_and_negative_validation(self) -> None:
        # Every declared evidence_depth grade validates cleanly
        for grade in s4.EVIDENCE_DEPTH_GRADES:
            obj = copy.deepcopy(self.habitat_contrib)
            obj["longevity_links"] = [_sample_link(depth=grade)]
            obj["longevity_note"] = None
            self.assertEqual(
                s4.validate_contribution(obj, self.scenario, self.scenario_sha, repo_root=REPO_ROOT),
                [],
                msg=f"expected valid evidence_depth={grade!r}",
            )

        # Missing evidence_depth key rejected
        missing_depth = copy.deepcopy(self.habitat_contrib)
        bad_link = _sample_link()
        bad_link.pop("evidence_depth")
        missing_depth["longevity_links"] = [bad_link]
        errs_missing = s4.validate_contribution(missing_depth, self.scenario, self.scenario_sha)
        self.assertTrue(any("missing required keys: evidence_depth" in e for e in errs_missing), errs_missing)

        # Invalid evidence_depth values rejected
        for bad_grade in ("E5_impossible", "E4", "", None, 4):
            bad_obj = copy.deepcopy(self.habitat_contrib)
            bad_obj["longevity_links"] = [_sample_link(depth=bad_grade)]  # type: ignore[arg-type]
            errs_bad = s4.validate_contribution(bad_obj, self.scenario, self.scenario_sha)
            self.assertTrue(any("evidence_depth" in e for e in errs_bad), f"expected rejection for {bad_grade!r}")

    def test_validator_rejects_unknown_keys_and_invalid_fields(self) -> None:
        def errs(mutator, repo_root: Path | None = None) -> list[str]:
            obj = copy.deepcopy(self.habitat_contrib)
            mutator(obj)
            return s4.validate_contribution(obj, self.scenario, self.scenario_sha, repo_root=repo_root)

        self.assertTrue(errs(lambda c: c.__setitem__("extra_top", True)))
        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("extra_task", 1)))
        self.assertTrue(errs(lambda c: c["capabilities"][0].__setitem__("extra_cap", 1)))
        self.assertTrue(errs(lambda c: c["longevity_links"].append({**_sample_link(), "extra_link": "x"})))
        self.assertTrue(errs(lambda c: c["dependencies"][0].__setitem__("extra_dep", "y")))

        self.assertTrue(errs(lambda c: c.__setitem__("schema", "operations-contribution/1")))
        self.assertTrue(errs(lambda c: c.__setitem__("scenario_sha256", "0" * 64)))
        self.assertTrue(errs(lambda c: c.__setitem__("longevity_note", None)))
        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("hours_per_week", "-1")))
        self.assertTrue(errs(lambda c: c["tasks"][0].__setitem__("source_ref", "../escape.py")))
        self.assertTrue(
            errs(lambda c: c["tasks"][0].__setitem__("source_ref", "missing-file.py"), repo_root=REPO_ROOT)
        )

    def test_validate_scenario_comparative_transit_and_negative_cases(self) -> None:
        bad_tier = copy.deepcopy(self.scenario)
        bad_tier["sites"][-1]["tier"] = "not_a_tier"
        self.assertTrue(any("tier" in e for e in s4.validate_scenario(bad_tier)))

        missing_bref = copy.deepcopy(self.scenario)
        missing_bref["sites"][-1].pop("boundary_ref")
        self.assertTrue(
            any("boundary_ref is required for comparative_transit_ledger" in e for e in s4.validate_scenario(missing_bref))
        )

        bad_alloc_sha = copy.deepcopy(self.scenario)
        bad_alloc_sha["base_scenario"]["allocation_sha256"] = "not-a-sha"
        self.assertTrue(any("allocation_sha256" in e for e in s4.validate_scenario(bad_alloc_sha)))

        empty_depths = copy.deepcopy(self.scenario)
        empty_depths["evidence_depth_grades"] = []
        self.assertTrue(any("evidence_depth_grades" in e for e in s4.validate_scenario(empty_depths)))

    def test_fmt_decimal_and_canonicalize_contribution(self) -> None:
        self.assertEqual(s4.fmt_decimal(0), "0")
        self.assertEqual(s4.fmt_decimal(Decimal("-0.0")), "0")
        self.assertEqual(s4.fmt_decimal("1e-6"), "0.000001")
        self.assertEqual(s4.fmt_decimal("2.500000"), "2.5")
        with self.assertRaises(ValueError):
            s4.fmt_decimal(float("nan"))

        sample = copy.deepcopy(self.habitat_contrib)
        sample["tasks"] = list(reversed(sample["tasks"]))
        sample["longevity_links"] = [{**_sample_link(), "hallmarks": ["mitochondrial_dysfunction", "cellular_senescence"]}]
        sample["longevity_note"] = None
        canon = s4.canonicalize_contribution(sample)
        self.assertEqual(canon["longevity_links"][0]["hallmarks"], ["cellular_senescence", "mitochondrial_dysfunction"])
        self.assertEqual([t["task_id"] for t in canon["tasks"]], sorted(t["task_id"] for t in sample["tasks"]))

    def test_cli_check_validate_emit_and_drift(self) -> None:
        script = str(REPO_ROOT / "settlement_004_contract.py")

        res_chk = subprocess.run(
            [sys.executable, "-B", script, "check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_chk.returncode, 0, res_chk.stderr)
        self.assertIn("20 repos", res_chk.stdout)

        res_val = subprocess.run(
            [
                sys.executable, "-B", script, "validate-contribution",
                str(HABITAT_CONTRIB_PATH), "--scenario", str(SCENARIO_PATH),
                "--repo-root", str(REPO_ROOT),
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_val.returncode, 0, res_val.stderr)
        self.assertIn("tasks=8", res_val.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_scen = Path(tmp) / "scenario.json"
            tmp_hab = Path(tmp) / "habitat.json"
            res_s = subprocess.run(
                [sys.executable, "-B", script, "emit-scenario", "--out", str(tmp_scen)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_s.returncode, 0, res_s.stderr)
            self.assertEqual(tmp_scen.read_bytes(), SCENARIO_PATH.read_bytes())

            res_h = subprocess.run(
                [sys.executable, "-B", script, "emit-habitat", "--out", str(tmp_hab)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_h.returncode, 0, res_h.stderr)
            self.assertEqual(tmp_hab.read_bytes(), self.habitat_raw)

            # Mutated scenario triggers DRIFT on check
            mut_scen = copy.deepcopy(self.scenario)
            mut_scen["disclaimer"] = "mutated"
            tmp_scen.write_text(json.dumps(mut_scen, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            res_drift = subprocess.run(
                [sys.executable, "-B", script, "check", "--scenario", str(tmp_scen)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_drift.returncode, 2)
            self.assertIn("DRIFT:", res_drift.stderr)


if __name__ == "__main__":
    unittest.main()
