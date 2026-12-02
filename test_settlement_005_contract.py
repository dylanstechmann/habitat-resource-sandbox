"""Tests for settlement-005 14-repo operations & longevity contract, validator, and hub emitter."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_005_contract as s5

REPO_ROOT = Path(__file__).resolve().parent
BASE_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-004" / "scenario.json"
BASE_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-004" / "allocation" / "allocation.json"
BASE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
BASE_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-004" / "contributions"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-005" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT / "examples" / "settlement-005" / "contributions" / "habitat-resource-sandbox.json"
)

PINNED_SCENARIO_SHA256 = "0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217"
PINNED_SCENARIO_BYTES = 15581
PINNED_HABITAT_SHA256 = "2061425b6bab1e81e3ef3b033dd9ea75f3d29b433d61aab6ef83e60695ae36df"
PINNED_HABITAT_BYTES = 17678

PINNED_RETIRED_S4: dict[str, tuple[str, int, str]] = {
    "open-perfusion-rig": (
        "bio-lab",
        9265,
        "a50b03113959c6033e813b6f4c171716190829548a0f278ee26f8c3a8d589580",
    ),
    "organoid-oxygen-lab": (
        "bio-lab",
        9350,
        "3147d836a0aef432347e1a23a6fd1fa7e875bb5560171696b8260488e21d0b86",
    ),
    "organoid-phenotyping": (
        "bio-lab",
        12791,
        "62a76184b31ba1552f7a9b09fca99365114577cd5f29a495c0cb818317b7790b",
    ),
    "regen-benchmark-kit": (
        "medical-research",
        6399,
        "8d6a4569e6ba2920aae448b6cbd07e8c84f9631263a8b33e09bd08d21ec0b65a",
    ),
    "senescence-module-score": (
        "medical-research",
        9854,
        "7d3cf133718dfc19dda35f8263be750958628f06ab9c3105079653fe4c693a24",
    ),
    "senolytic-likeness-screen": (
        "medical-research",
        6702,
        "1d221852f696529d7c8e3921076be5a00437751c6ef661a691899627f6306139",
    ),
}

PRIOR_WAVE_PINS: dict[str, tuple[int, str]] = {
    "settlement_004_contract.py": (
        47100,
        "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47",
    ),
    "settlement_operations.py": (
        43666,
        "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402",
    ),
    "examples/settlement-004/scenario.json": (
        12094,
        "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b",
    ),
    "examples/settlement-004/allocation/allocation.json": (
        475173,
        "2ac77b6595e4fc3edaa0bf9a10736ccd14cf9977479bf31e48377c2fe329f90f",
    ),
    "examples/settlement-004/deep-space-ship-ledgers-v2.json": (
        49884,
        "a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9",
    ),
}


def _sample_link(
    repo: str = "habitat-resource-sandbox",
    *,
    approach: str = "in_vitro_models",
    evidence_level: str = "synthetic_fixture",
    depth: str = "in_silico_or_synthetic_only",
    owner_review_status: str = "not_applicable_synthetic_or_curriculum",
) -> dict[str, object]:
    return {
        "link_id": f"{repo}:sample-link",
        "hallmarks": ["cellular_senescence", "mitochondrial_dysfunction"],
        "approach": approach,
        "evidence_level": evidence_level,
        "evidence_depth": depth,
        "owner_review_status": owner_review_status,
        "description": "Synthetic illustrative link for settlement-005 validator unit tests.",
        "source_ref": "air.py",
    }


class Settlement005ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = s5.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = s5.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_scenario_pin_reemit_14_active_and_6_retired_repos(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertEqual(s5.sha256_bytes(raw), PINNED_SCENARIO_SHA256)
        rebuilt = s5.build_scenario(
            BASE_SCENARIO_PATH, BASE_ALLOCATION_PATH, BASE_LEDGERS_PATH, BASE_CONTRIBUTIONS_DIR
        )
        self.assertEqual(s5.canonical_json_bytes(rebuilt), raw)
        self.assertEqual(s5.validate_scenario(rebuilt), [])

        self.assertEqual(self.scenario["schema"], "settlement-operations-scenario/3")
        self.assertEqual(self.scenario["scenario_id"], "settlement-005")
        self.assertEqual(self.scenario["horizon"], "week")
        self.assertEqual(
            self.scenario["base_scenario"],
            {
                "scenario_id": "settlement-004",
                "scenario_path": "examples/settlement-004/scenario.json",
                "scenario_bytes": 12094,
                "sha256": "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b",
                "allocation_path": "examples/settlement-004/allocation/allocation.json",
                "allocation_bytes": 475173,
                "allocation_sha256": "2ac77b6595e4fc3edaa0bf9a10736ccd14cf9977479bf31e48377c2fe329f90f",
                "deep_space_ledgers_path": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
                "deep_space_ledgers_bytes": 49884,
                "deep_space_ledgers_sha256": "a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9",
            },
        )

        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["contributing_repos"]), 14)
        self.assertEqual(
            self.scenario["contributing_repos"],
            sorted(self.scenario["contributing_repos"]),
        )
        self.assertEqual(tuple(self.scenario["contributing_repos"]), s5.CONTRIBUTING_REPOS)

        by_zone = {z["zone_id"]: z["repos"] for z in self.scenario["zones"]}
        self.assertEqual(by_zone["bio-lab"], ["bioprinting-workbench"])
        self.assertEqual(
            by_zone["medical-research"],
            [
                "anagen",
                "geroscience-compound-atlas",
                "iris-color-without-contacts",
                "regen-workbench",
            ],
        )

        # Verify retired_repos matches frozen settlement-004 contributions on disk and has zero overlap
        retired = self.scenario["retired_repos"]
        self.assertEqual(len(retired), 6)
        retired_names = [r["repo"] for r in retired]
        self.assertEqual(retired_names, sorted(retired_names))
        self.assertEqual(set(retired_names) & set(self.scenario["contributing_repos"]), set())
        for entry in retired:
            repo_name = entry["repo"]
            exp_zone, exp_bytes, exp_sha = PINNED_RETIRED_S4[repo_name]
            self.assertEqual(entry["zone_id"], exp_zone)
            self.assertEqual(entry["frozen_settlement_004_bytes"], exp_bytes)
            self.assertEqual(entry["frozen_settlement_004_sha256"], exp_sha)
            self.assertIn("settlement-004", entry["retirement_reason"])
            self.assertIn("settlement-005", entry["retirement_reason"])
            frozen_file = REPO_ROOT / entry["frozen_settlement_004_contribution_path"]
            self.assertTrue(frozen_file.is_file(), f"missing frozen file {frozen_file}")
            frozen_bytes = frozen_file.read_bytes()
            self.assertEqual(len(frozen_bytes), exp_bytes)
            self.assertEqual(s5.sha256_bytes(frozen_bytes), exp_sha)

        # Vocabularies
        self.assertEqual(len(self.scenario["performer_classes"]), 6)
        self.assertEqual(len(self.scenario["skills"]), 22)
        self.assertEqual(len(self.scenario["safety_classes"]), 4)
        self.assertEqual(len(self.scenario["readiness"]), 7)
        self.assertEqual(len(self.scenario["statuses"]), 3)
        self.assertEqual(len(self.scenario["hallmarks"]), 12)
        self.assertEqual(len(self.scenario["approaches"]), 7)
        self.assertEqual(len(self.scenario["evidence_levels"]), 3)
        self.assertEqual(tuple(self.scenario["evidence_depth_grades"]), s5.EVIDENCE_DEPTH_LEVELS)
        self.assertEqual(
            self.scenario["owner_review_statuses"],
            [
                "reviewed_with_claim_limits",
                "pending",
                "not_applicable_synthetic_or_curriculum",
            ],
        )

        ship = next(s for s in self.scenario["sites"] if s["site_id"] == "deep-space-ship")
        self.assertEqual(ship["tier"], "comparative_transit_ledger")
        self.assertEqual(ship["boundary_ref"], "examples/spaceship-concept-boundary.json")
        self.assertEqual(ship["source_fixture"], "examples/settlement-004/deep-space-ship-ledgers-v2.json")

    def test_hub_contribution_pin_reemit_and_zero_dangling_dependencies(self) -> None:
        self.assertEqual(len(self.habitat_raw), PINNED_HABITAT_BYTES)
        self.assertEqual(s5.sha256_bytes(self.habitat_raw), PINNED_HABITAT_SHA256)
        rebuilt = s5.build_hub_contribution(SCENARIO_PATH, BASE_BALANCE_PATH)
        self.assertEqual(s5.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            s5.validate_contribution(
                self.habitat_contrib, self.scenario, self.scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )

        self.assertEqual(self.habitat_contrib["schema"], "operations-contribution/3")
        self.assertEqual(self.habitat_contrib["scenario_id"], "settlement-005")
        self.assertEqual(self.habitat_contrib["scenario_sha256"], self.scenario_sha)

        caps = {c["capability_id"]: c for c in self.habitat_contrib["capabilities"]}
        self.assertEqual(len(caps), 9)
        self.assertEqual(caps["habitat-resource-sandbox:crew-deep-space-ship"]["hours_per_week"], "144")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-subsurface"]["hours_per_week"], "653.803332")
        self.assertEqual(caps["habitat-resource-sandbox:crew-earth-surface-rural-florida"]["hours_per_week"], "80")
        self.assertEqual(
            caps["habitat-resource-sandbox:crew-earth-surface-rural-florida"]["source_ref"],
            "examples/settlement-005/scenario.json",
        )
        self.assertEqual(caps["habitat-resource-sandbox:crew-satellite-platform"]["hours_per_week"], "0")

        tasks = {t["task_id"]: t for t in self.habitat_contrib["tasks"]}
        self.assertEqual(len(tasks), 8)
        self.assertIn("habitat-resource-sandbox:deep-space-radiator-and-phase-separator-inspection", tasks)
        self.assertIn("habitat-resource-sandbox:deep-space-ventilation-and-water-loop-servicing", tasks)
        self.assertIn("habitat-resource-sandbox:deep-space-hull-radiator-eva-check", tasks)

        active_set = set(self.scenario["contributing_repos"])
        retired_set = {r["repo"] for r in self.scenario["retired_repos"]}
        dep_repos = [d["on_repo"] for d in self.habitat_contrib["dependencies"]]
        self.assertEqual(
            dep_repos,
            [
                "humanoid-robotics",
                "open-construction-equipment",
                "rural-florida-agriculture",
                "uniStemCourseSimulators",
            ],
        )
        self.assertTrue(set(dep_repos).issubset(active_set))
        self.assertEqual(set(dep_repos) & retired_set, set())

    def test_strict_live_dependency_rejects_retired_unknown_self_and_duplicate_repos(self) -> None:
        # Every single retired repo must raise ContractError with an explicit retired-repo diagnostic
        for retired_repo in s5.RETIRED_REPOS:
            obj = copy.deepcopy(self.habitat_contrib)
            obj["dependencies"].append(
                {"on_repo": retired_repo, "reason": "Stale settlement-004 dependency."}
            )
            with self.assertRaises(s5.ContractError) as ctx:
                s5.validate_contribution(obj, self.scenario, self.scenario_sha)
            msg = str(ctx.exception)
            self.assertIn(retired_repo, msg)
            self.assertIn("retired", msg)
            self.assertTrue(ctx.exception.errors)

            # raise_on_error=False returns structured error list
            errs = s5.validate_contribution(
                obj, self.scenario, self.scenario_sha, raise_on_error=False
            )
            self.assertTrue(any(retired_repo in e and "retired" in e for e in errs), errs)

        # Non-contributing external repo rejected
        unknown_dep = copy.deepcopy(self.habitat_contrib)
        unknown_dep["dependencies"].append(
            {"on_repo": "machine-cad-agent", "reason": "Excluded external repo."}
        )
        with self.assertRaises(s5.ContractError) as ctx_unknown:
            s5.validate_contribution(unknown_dep, self.scenario, self.scenario_sha)
        self.assertIn("machine-cad-agent", str(ctx_unknown.exception))
        self.assertIn("contributing_repos", str(ctx_unknown.exception))

        # Self-dependency rejected
        self_dep = copy.deepcopy(self.habitat_contrib)
        self_dep["dependencies"].append(
            {"on_repo": "habitat-resource-sandbox", "reason": "Self reference."}
        )
        with self.assertRaises(s5.ContractError) as ctx_self:
            s5.validate_contribution(self_dep, self.scenario, self.scenario_sha)
        self.assertIn("self", str(ctx_self.exception))

        # Duplicate on_repo rejected
        dup_dep = copy.deepcopy(self.habitat_contrib)
        dup_dep["dependencies"].append(
            {"on_repo": "humanoid-robotics", "reason": "Duplicate dependency entry."}
        )
        with self.assertRaises(s5.ContractError) as ctx_dup:
            s5.validate_contribution(dup_dep, self.scenario, self.scenario_sha)
        self.assertIn("duplicate on_repo", str(ctx_dup.exception))

        # Retired repo as contribution.repo rejected
        retired_contrib = copy.deepcopy(self.habitat_contrib)
        retired_contrib["repo"] = "open-perfusion-rig"
        retired_contrib["zone_id"] = "bio-lab"
        with self.assertRaises(s5.ContractError) as ctx_ret_repo:
            s5.validate_contribution(retired_contrib, self.scenario, self.scenario_sha)
        self.assertIn("retired", str(ctx_ret_repo.exception))

    def test_owner_review_status_and_evidence_depth_non_overclaiming(self) -> None:
        valid_combos = [
            # Empirical E0..E4 literature links with pending or reviewed_with_claim_limits
            ("pharmacological", "literature_evidence_only", "E0_hypothesis_or_slogan", "pending"),
            ("in_vitro_models", "literature_evidence_only", "E1_in_vitro_or_correlative", "pending"),
            ("gene_editing", "literature_evidence_only", "E2_target_engagement", "reviewed_with_claim_limits"),
            ("pharmacological", "literature_evidence_only", "E3_in_vivo_model", "reviewed_with_claim_limits"),
            ("pharmacological", "literature_evidence_only", "E4_human_or_lifespan", "reviewed_with_claim_limits"),
            # Synthetic / in-silico models
            ("tissue_engineering", "in_silico_model", "in_silico_or_synthetic_only", "not_applicable_synthetic_or_curriculum"),
            ("in_vitro_models", "synthetic_fixture", "in_silico_or_synthetic_only", "not_applicable_synthetic_or_curriculum"),
            # Education / curriculum links
            ("education_training", "literature_evidence_only", "curriculum_only", "not_applicable_synthetic_or_curriculum"),
        ]
        for approach, level, depth, review_status in valid_combos:
            obj = copy.deepcopy(self.habitat_contrib)
            obj["longevity_links"] = [
                _sample_link(
                    approach=approach,
                    evidence_level=level,
                    depth=depth,
                    owner_review_status=review_status,
                )
            ]
            obj["longevity_note"] = None
            self.assertEqual(
                s5.validate_contribution(obj, self.scenario, self.scenario_sha, repo_root=REPO_ROOT),
                [],
                msg=f"expected valid combo: {(approach, level, depth, review_status)}",
            )

        # Missing owner_review_status rejected
        missing_status = copy.deepcopy(self.habitat_contrib)
        bad_link = _sample_link()
        bad_link.pop("owner_review_status")
        missing_status["longevity_links"] = [bad_link]
        with self.assertRaises(s5.ContractError) as ctx_miss:
            s5.validate_contribution(missing_status, self.scenario, self.scenario_sha)
        self.assertIn("missing required keys: owner_review_status", str(ctx_miss.exception))

        # Invalid owner_review_status values rejected
        for bad_status in ("approved", "reviewed", "", None, 1):
            bad_obj = copy.deepcopy(self.habitat_contrib)
            bad_obj["longevity_links"] = [
                _sample_link(owner_review_status=bad_status)  # type: ignore[arg-type]
            ]
            with self.assertRaises(s5.ContractError) as ctx_bad:
                s5.validate_contribution(bad_obj, self.scenario, self.scenario_sha)
            self.assertIn("owner_review_status", str(ctx_bad.exception))

        # Non-overclaiming violations rejected
        overclaiming_cases = [
            # curriculum_only requires approach == education_training
            ("pharmacological", "literature_evidence_only", "curriculum_only", "not_applicable_synthetic_or_curriculum", "curriculum_only"),
            # education_training must use curriculum_only
            ("education_training", "literature_evidence_only", "E1_in_vitro_or_correlative", "pending", "education_training"),
            # in_silico_or_synthetic_only requires in_silico_model or synthetic_fixture
            ("pharmacological", "literature_evidence_only", "in_silico_or_synthetic_only", "not_applicable_synthetic_or_curriculum", "in_silico_or_synthetic_only"),
            # synthetic_fixture cannot claim empirical grades
            ("in_vitro_models", "synthetic_fixture", "E1_in_vitro_or_correlative", "pending", "synthetic_fixture"),
            ("in_vitro_models", "synthetic_fixture", "E3_in_vivo_model", "pending", "synthetic_fixture"),
            # in_silico_model cannot claim E2/E3/E4
            ("pharmacological", "in_silico_model", "E2_target_engagement", "pending", "in_silico_model"),
            ("pharmacological", "in_silico_model", "E3_in_vivo_model", "pending", "in_silico_model"),
            ("pharmacological", "in_silico_model", "E4_human_or_lifespan", "reviewed_with_claim_limits", "E4_human_or_lifespan"),
            # Empirical E0..E4 cannot dodge owner review with not_applicable_synthetic_or_curriculum
            ("pharmacological", "literature_evidence_only", "E0_hypothesis_or_slogan", "not_applicable_synthetic_or_curriculum", "not_applicable_synthetic_or_curriculum"),
            ("pharmacological", "literature_evidence_only", "E3_in_vivo_model", "not_applicable_synthetic_or_curriculum", "not_applicable_synthetic_or_curriculum"),
            ("pharmacological", "literature_evidence_only", "E4_human_or_lifespan", "not_applicable_synthetic_or_curriculum", "not_applicable_synthetic_or_curriculum"),
        ]
        for approach, level, depth, review_status, expected_substr in overclaiming_cases:
            bad_obj = copy.deepcopy(self.habitat_contrib)
            bad_obj["longevity_links"] = [
                _sample_link(
                    approach=approach,
                    evidence_level=level,
                    depth=depth,
                    owner_review_status=review_status,
                )
            ]
            bad_obj["longevity_note"] = None
            with self.assertRaises(s5.ContractError, msg=f"expected rejection for {(approach, level, depth, review_status)}") as ctx_oc:
                s5.validate_contribution(bad_obj, self.scenario, self.scenario_sha)
            self.assertIn(expected_substr, str(ctx_oc.exception))

    def test_validate_scenario_retired_repos_and_negative_cases(self) -> None:
        # Overlap between retired_repos and contributing_repos rejected
        overlap = copy.deepcopy(self.scenario)
        overlap["retired_repos"][0]["repo"] = "bioprinting-workbench"
        overlap["retired_repos"].sort(key=lambda r: r["repo"])
        with self.assertRaises(s5.ContractError) as ctx_ov:
            s5.validate_scenario(overlap)
        self.assertIn("overlap", str(ctx_ov.exception))

        # Unsorted retired_repos rejected
        unsorted_ret = copy.deepcopy(self.scenario)
        unsorted_ret["retired_repos"] = list(reversed(unsorted_ret["retired_repos"]))
        with self.assertRaises(s5.ContractError) as ctx_unsorted:
            s5.validate_scenario(unsorted_ret)
        self.assertIn("sorted", str(ctx_unsorted.exception))

        # Bad retired SHA-256 rejected
        bad_ret_sha = copy.deepcopy(self.scenario)
        bad_ret_sha["retired_repos"][0]["frozen_settlement_004_sha256"] = "not-a-sha"
        with self.assertRaises(s5.ContractError) as ctx_rsha:
            s5.validate_scenario(bad_ret_sha)
        self.assertIn("frozen_settlement_004_sha256", str(ctx_rsha.exception))

        # Bad base_scenario deep_space_ledgers_sha256 rejected
        bad_ledgers = copy.deepcopy(self.scenario)
        bad_ledgers["base_scenario"]["deep_space_ledgers_sha256"] = "bad"
        with self.assertRaises(s5.ContractError) as ctx_led:
            s5.validate_scenario(bad_ledgers)
        self.assertIn("deep_space_ledgers_sha256", str(ctx_led.exception))

        # Mutated owner_review_statuses rejected
        bad_ors = copy.deepcopy(self.scenario)
        bad_ors["owner_review_statuses"] = ["pending"]
        with self.assertRaises(s5.ContractError) as ctx_ors:
            s5.validate_scenario(bad_ors)
        self.assertIn("owner_review_statuses", str(ctx_ors.exception))

        # Missing boundary_ref on comparative_transit_ledger rejected
        missing_bref = copy.deepcopy(self.scenario)
        missing_bref["sites"][-1].pop("boundary_ref")
        with self.assertRaises(s5.ContractError) as ctx_bref:
            s5.validate_scenario(missing_bref)
        self.assertIn("boundary_ref is required for comparative_transit_ledger", str(ctx_bref.exception))

    def test_validator_rejects_unknown_keys_and_invalid_contribution_fields(self) -> None:
        def check_raises(mutator, repo_root: Path | None = None) -> None:
            obj = copy.deepcopy(self.habitat_contrib)
            mutator(obj)
            with self.assertRaises(s5.ContractError):
                s5.validate_contribution(obj, self.scenario, self.scenario_sha, repo_root=repo_root)

        check_raises(lambda c: c.__setitem__("extra_top", True))
        check_raises(lambda c: c["tasks"][0].__setitem__("extra_task", 1))
        check_raises(lambda c: c["capabilities"][0].__setitem__("extra_cap", 1))
        check_raises(lambda c: c["longevity_links"].append({**_sample_link(), "extra_link": "x"}))
        check_raises(lambda c: c["dependencies"][0].__setitem__("extra_dep", "y"))

        check_raises(lambda c: c.__setitem__("schema", "operations-contribution/2"))
        check_raises(lambda c: c.__setitem__("scenario_sha256", "0" * 64))
        check_raises(lambda c: c.__setitem__("longevity_note", None))
        check_raises(lambda c: c["tasks"][0].__setitem__("hours_per_week", "-1"))
        check_raises(lambda c: c["tasks"][0].__setitem__("source_ref", "../escape.py"))
        check_raises(
            lambda c: c["tasks"][0].__setitem__("source_ref", "missing-file.py"),
            repo_root=REPO_ROOT,
        )

    def test_decimal_formatting_canonical_dumps_and_canonicalize_contribution(self) -> None:
        self.assertEqual(s5.fmt_decimal(0), "0")
        self.assertEqual(s5.fmt_decimal(Decimal("-0.0")), "0")
        self.assertEqual(s5.fmt_decimal("1e-6"), "0.000001")
        self.assertEqual(s5.fmt_decimal("2.500000"), "2.5")
        with self.assertRaises(ValueError):
            s5.fmt_decimal(float("nan"))

        dumped = s5.canonical_dumps({"b": Decimal("12.340000"), "a": Decimal("0.000000")})
        self.assertEqual(dumped, '{\n  "a": "0",\n  "b": "12.34"\n}\n')
        with self.assertRaises(ValueError):
            s5.canonical_dumps({"bad": float("nan")})

        sample = copy.deepcopy(self.habitat_contrib)
        sample["tasks"] = list(reversed(sample["tasks"]))
        sample["longevity_links"] = [
            {**_sample_link(), "hallmarks": ["mitochondrial_dysfunction", "cellular_senescence"]}
        ]
        sample["longevity_note"] = None
        canon = s5.canonicalize_contribution(sample)
        self.assertEqual(
            canon["longevity_links"][0]["hallmarks"],
            ["cellular_senescence", "mitochondrial_dysfunction"],
        )
        self.assertEqual(
            [t["task_id"] for t in canon["tasks"]],
            sorted(t["task_id"] for t in sample["tasks"]),
        )

    def test_cli_subcommands_validate_emit_check_and_drift(self) -> None:
        script = str(REPO_ROOT / "settlement_005_contract.py")

        res_chk = subprocess.run(
            [sys.executable, "-B", script, "check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_chk.returncode, 0, res_chk.stderr)
        self.assertIn("14 repos", res_chk.stdout)
        self.assertIn("6 retired", res_chk.stdout)

        res_vscen = subprocess.run(
            [sys.executable, "-B", script, "validate-scenario", str(SCENARIO_PATH)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_vscen.returncode, 0, res_vscen.stderr)
        self.assertIn("repos=14", res_vscen.stdout)
        self.assertIn("retired=6", res_vscen.stdout)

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
        self.assertIn("dependencies=4", res_val.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_scen = Path(tmp) / "scenario.json"
            tmp_hab = Path(tmp) / "habitat.json"
            tmp_bad_dep = Path(tmp) / "bad_dep.json"

            res_s = subprocess.run(
                [sys.executable, "-B", script, "emit-scenario", "--out", str(tmp_scen)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_s.returncode, 0, res_s.stderr)
            self.assertEqual(tmp_scen.read_bytes(), SCENARIO_PATH.read_bytes())

            res_h = subprocess.run(
                [sys.executable, "-B", script, "emit-hub-contribution", "--out", str(tmp_hab)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_h.returncode, 0, res_h.stderr)
            self.assertEqual(tmp_hab.read_bytes(), self.habitat_raw)

            # Retired repo dependency fails CLI validate-contribution with exit code 2
            bad_dep_obj = copy.deepcopy(self.habitat_contrib)
            bad_dep_obj["dependencies"].append(
                {"on_repo": "organoid-phenotyping", "reason": "Stale dependency."}
            )
            tmp_bad_dep.write_text(s5.canonical_dumps(bad_dep_obj), encoding="utf-8")
            res_bad_dep = subprocess.run(
                [
                    sys.executable, "-B", script, "validate-contribution",
                    str(tmp_bad_dep), "--scenario", str(SCENARIO_PATH),
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_bad_dep.returncode, 2)
            self.assertIn("organoid-phenotyping", res_bad_dep.stderr)
            self.assertIn("retired", res_bad_dep.stderr)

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

    def test_prior_wave_files_byte_exact_preservation(self) -> None:
        for rel_path, (expected_bytes, expected_sha) in PRIOR_WAVE_PINS.items():
            path = REPO_ROOT / rel_path
            self.assertTrue(path.is_file(), f"missing prior-wave file: {rel_path}")
            raw = path.read_bytes()
            self.assertEqual(len(raw), expected_bytes, f"byte size drift in {rel_path}")
            self.assertEqual(s5.sha256_bytes(raw), expected_sha, f"sha256 drift in {rel_path}")


if __name__ == "__main__":
    unittest.main()
