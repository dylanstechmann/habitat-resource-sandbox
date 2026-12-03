"""Tests for settlement-007 v5 contract, virtual_cell_tool_hooks, allocation, and worksheet checks."""

from __future__ import annotations

import ast
import copy
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_007_contract as s7

REPO_ROOT = Path(__file__).resolve().parent
BASE_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-006" / "scenario.json"
BASE_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-006" / "allocation" / "allocation.json"
BASE_DS_CLOSURE_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
)
BASE_BUS_CLOSURE_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
)
BASE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
BASE_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-004" / "contributions"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-007" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "contributions" / "habitat-resource-sandbox.json"
)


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
        "description": "Synthetic illustrative link for settlement-007 validator unit tests.",
        "source_ref": "air.py",
    }


def _sample_hook(
    repo: str = "habitat-resource-sandbox",
    *,
    slug: str = "hook-cellgemma",
    model_family: str = "cellgemma",
    modality: str = "single_cell_rna_perturbation",
    adapter_status: str = "cataloged_only",
    evidence_depth_cap: str = "in_silico_or_synthetic_only",
    wet_lab_validation_required: object = True,
    clinical_or_therapeutic_authorized: object = False,
    source_ref: str = "air.py",
    notes: str = "Cataloged virtual-cell hook stub; strictly in_silico_or_synthetic_only.",
) -> dict[str, object]:
    return {
        "hook_id": f"{repo}:{slug}",
        "model_family": model_family,
        "modality": modality,
        "adapter_status": adapter_status,
        "evidence_depth_cap": evidence_depth_cap,
        "wet_lab_validation_required": wet_lab_validation_required,
        "clinical_or_therapeutic_authorized": clinical_or_therapeutic_authorized,
        "source_ref": source_ref,
        "notes": notes,
    }


def _sample_worksheet(repo: str = "anagen") -> dict[str, object]:
    air_bytes = (REPO_ROOT / "air.py").read_bytes()
    return {
        "schema_version": s7.OWNER_S3_WORKSHEET_SCHEMA,
        "scenario_id": s7.SCENARIO_ID,
        "repo": repo,
        "authorizing": False,
        "human_adjudication_required": True,
        "agent_self_sign_forbidden": True,
        "disclaimer": "Synthetic non-authorizing owner S3 adjudication worksheet.",
        "links": [
            {
                "link_id": f"{repo}:link-1",
                "repo": repo,
                "hallmarks": ["stem_cell_exhaustion"],
                "current_evidence_tier": "E3_in_vivo_model",
                "current_owner_review_status": "pending",
                "proposed_owner_decision": None,
                "reviewer_identity": None,
                "review_date_utc": None,
                "full_text_checked": False,
                "source_refs": ["air.py"],
                "receipt_pins": [
                    {
                        "path": "air.py",
                        "sha256": s7.sha256_bytes(air_bytes),
                        "bytes": len(air_bytes),
                    }
                ],
                "falsification_criteria": [
                    "Primary human RCT or independent replication shows null effect on target endpoint."
                ],
                "claim_limits": [
                    "Preclinical model evidence only; no human clinical or therapeutic efficacy claimed."
                ],
                "priority_rank": 1,
            }
        ],
    }


def _sample_allocation(scenario: dict[str, object], scenario_sha: str) -> dict[str, object]:
    sites = scenario["sites"]
    site_summaries = [
        {
            "site_id": s["site_id"],
            "total_demand_hours": "10",
            "automated_hours": "6",
            "crew_hours": "4",
            "unallocated_hours": "0",
            "automation_fraction": "0.6",
        }
        for s in sites
    ]
    n_sites = len(sites)
    return {
        "schema": s7.ALLOCATION_SCHEMA,
        "scenario_id": s7.SCENARIO_ID,
        "scenario_sha256": scenario_sha,
        "horizon": "week",
        "primary_tie_break_mode": s7.PRIMARY_TIE_BREAK_MODE,
        "disclaimer": "Synthetic allocation fixture for settlement-007 unit tests.",
        "contribution_count": len(s7.CONTRIBUTING_REPOS),
        "contributions": [{"repo": r} for r in s7.CONTRIBUTING_REPOS],
        "retired_repo_count": len(s7.RETIRED_REPOS),
        "retired_repos": [{"repo": r} for r in s7.RETIRED_REPOS],
        "dangling_retired_dependency_count": 0,
        "live_dependency_count": 83,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "totals": {
            "site_count": n_sites,
            "task_definition_count": 10,
            "capability_count": 10,
            "longevity_link_count": 12,
            "total_demand_hours": str(10 * n_sites),
            "automated_hours": str(6 * n_sites),
            "crew_hours": str(4 * n_sites),
            "unallocated_hours": "0",
            "automation_fraction": "0.6",
        },
        "site_summaries": site_summaries,
        "capability_utilization": [{"capability_id": "habitat-resource-sandbox:crew-earth-subsurface"}],
        "task_assignments": [{"task_id": "habitat-resource-sandbox:scrubber-filter-swap"}],
        "longevity_coverage": {
            "covered_hallmark_count": 12,
            "e4_claimed_hallmark_count": 0,
            "e4_claimed_hallmarks": [],
            "hallmarks": [{"hallmark": h} for h in s7.HALLMARKS_VOCAB],
        },
        "virtual_cell_tool_hooks_summary": {
            "total_hooks": 2,
            "all_capped_in_silico_or_synthetic_only": True,
            "counted_toward_empirical_longevity_links": 0,
        },
        "gates": ["BG-001..015 remain UNRESOLVED."],
        "standing_gates": ["BG-001..015 remain UNRESOLVED."],
    }


class Settlement007ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = s7.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = s7.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_python_311_ast_compatibility_and_no_datetime_utc(self) -> None:
        for fname in (
            "settlement_007_contract.py",
            "deep_space_o2_pyrolysis_study.py",
            "transient_bus_storage_study.py",
        ):
            src = (REPO_ROOT / fname).read_text(encoding="utf-8")
            with self.subTest(file=fname):
                ast.parse(src, filename=fname, feature_version=(3, 11))
                self.assertNotIn("datetime.UTC", src)
                self.assertNotIn("from datetime import UTC", src)

    def test_schema_constants_and_tie_break_modes(self) -> None:
        self.assertEqual(s7.SCENARIO_SCHEMA, "settlement-operations-scenario/5")
        self.assertEqual(s7.CONTRIBUTION_SCHEMA, "operations-contribution/5")
        self.assertEqual(s7.ALLOCATION_SCHEMA, "settlement-operations-allocation/5")
        self.assertEqual(s7.OWNER_S3_WORKSHEET_SCHEMA, "owner-s3-adjudication-worksheet/1")
        self.assertEqual(s7.SCENARIO_ID, "settlement-007")
        self.assertEqual(
            s7.ALLOCATION_TIE_BREAK_MODES,
            ("prefer_non_humanoid_stationary_first", "retain_baseline_non_humanoid", "standard"),
        )
        self.assertEqual(s7.PRIMARY_TIE_BREAK_MODE, "prefer_non_humanoid_stationary_first")
        self.assertEqual(s7.LEGACY_COMPARISON_TIE_BREAK_MODE, "standard")
        self.assertEqual(s7.OPTIONAL_CONTRIBUTION_KEYS, frozenset({"virtual_cell_tool_hooks"}))

    def test_scenario_reemit_and_exact_frozen_settlement_006_pins(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        rebuilt = s7.build_scenario(
            BASE_SCENARIO_PATH,
            BASE_ALLOCATION_PATH,
            BASE_DS_CLOSURE_PATH,
            BASE_BUS_CLOSURE_PATH,
            BASE_LEDGERS_PATH,
            BASE_CONTRIBUTIONS_DIR,
        )
        self.assertEqual(s7.canonical_json_bytes(rebuilt), raw)
        self.assertEqual(s7.validate_scenario(rebuilt), [])

        base = self.scenario["base_scenario"]
        self.assertEqual(base["scenario_id"], "settlement-006")
        self.assertEqual(base["scenario_path"], "examples/settlement-006/scenario.json")
        self.assertEqual(base["scenario_bytes"], 16069)
        self.assertEqual(
            base["sha256"],
            "ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8",
        )
        self.assertEqual(base["allocation_path"], "examples/settlement-006/allocation/allocation.json")
        self.assertEqual(base["allocation_bytes"], 1592555)
        self.assertEqual(
            base["allocation_sha256"],
            "c0ba3a89a0501267e5c3a54ebf138d2a6adfd78c59292f9a857c6e4ace77c7c9",
        )
        self.assertEqual(
            base["deep_space_closure_path"],
            "examples/settlement-006/deep-space-radiator-o2-closure.json",
        )
        self.assertEqual(base["deep_space_closure_bytes"], 110129)
        self.assertEqual(
            base["deep_space_closure_sha256"],
            "b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6",
        )
        self.assertEqual(
            base["bus_closure_path"],
            "examples/settlement-006/habitat-bus-closure-study.json",
        )
        self.assertEqual(base["bus_closure_bytes"], 35029)
        self.assertEqual(
            base["bus_closure_sha256"],
            "56b808f8bb82fdecefa9cb1d95e271379a0da8b214777a9e7b1ae2253742a9a6",
        )
        self.assertEqual(len(self.scenario["contributing_repos"]), 14)
        self.assertEqual(len(self.scenario["retired_repos"]), 6)
        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertNotIn("/workspace/", raw.decode("utf-8"))

    def test_hub_contribution_reemit_and_zero_dangling_dependencies(self) -> None:
        rebuilt = s7.build_hub_contribution(SCENARIO_PATH, BASE_BALANCE_PATH)
        self.assertEqual(s7.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            s7.validate_contribution(
                self.habitat_contrib, self.scenario, self.scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )
        self.assertEqual(self.habitat_contrib["schema"], "operations-contribution/5")
        self.assertEqual(self.habitat_contrib["scenario_id"], "settlement-007")
        self.assertEqual(self.habitat_contrib["scenario_sha256"], self.scenario_sha)
        self.assertNotIn("virtual_cell_tool_hooks", self.habitat_contrib)
        self.assertEqual(len(self.habitat_contrib["capabilities"]), 9)
        self.assertEqual(len(self.habitat_contrib["tasks"]), 8)
        joined_gates = "\n".join(self.habitat_contrib["gates"])
        self.assertIn("examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json", joined_gates)
        self.assertIn("examples/settlement-007/transient-bus-storage-study.json", joined_gates)
        self.assertIn("examples/settlement-007/transient-bus-womb-input.json", joined_gates)
        self.assertNotIn("/workspace/", self.habitat_raw.decode("utf-8"))

    def test_virtual_cell_tool_hooks_valid_and_fail_closed_rejections(self) -> None:
        # Valid sorted hooks spanning documented model families and adapter statuses
        with_hooks = copy.deepcopy(self.habitat_contrib)
        with_hooks["virtual_cell_tool_hooks"] = [
            _sample_hook(slug="01-arc-state-st", model_family="arc-state-st", adapter_status="cataloged_only"),
            _sample_hook(slug="02-bionemo-nim", model_family="bionemo-nim", adapter_status="schema_stub"),
            _sample_hook(slug="03-c2s-scale", model_family="c2s-scale", adapter_status="offline_dry_run_fixture"),
            _sample_hook(slug="04-cellgemma", model_family="cellgemma", adapter_status="live_inference_disabled"),
            _sample_hook(slug="05-tahoe-x1", model_family="tahoe-x1", adapter_status="cataloged_only"),
        ]
        self.assertEqual(
            s7.validate_contribution(with_hooks, self.scenario, self.scenario_sha, repo_root=REPO_ROOT),
            [],
        )
        # Canonicalizer preserves and sorts virtual_cell_tool_hooks by hook_id
        unsorted_copy = copy.deepcopy(with_hooks)
        unsorted_copy["virtual_cell_tool_hooks"] = list(reversed(unsorted_copy["virtual_cell_tool_hooks"]))
        canon = s7.canonicalize_contribution(unsorted_copy)
        self.assertEqual(
            [h["hook_id"] for h in canon["virtual_cell_tool_hooks"]],
            [h["hook_id"] for h in with_hooks["virtual_cell_tool_hooks"]],
        )

        # Fail-closed rejections
        mutations: list[tuple[str, object]] = [
            ("not_a_list", lambda d: d.__setitem__("virtual_cell_tool_hooks", {"hook_id": "x"})),
            ("unsorted_hooks", lambda d: d["virtual_cell_tool_hooks"].reverse()),
            (
                "duplicate_hook_id",
                lambda d: d["virtual_cell_tool_hooks"].append(copy.deepcopy(d["virtual_cell_tool_hooks"][0])),
            ),
            (
                "wrong_repo_prefix",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("hook_id", "anagen:01-arc-state-st"),
            ),
            (
                "hook_id_collides_with_longevity_link",
                lambda d: (
                    d.__setitem__("longevity_links", [_sample_link()]),
                    d["virtual_cell_tool_hooks"][0].__setitem__("hook_id", "habitat-resource-sandbox:sample-link"),
                    d.__setitem__("virtual_cell_tool_hooks", sorted(d["virtual_cell_tool_hooks"], key=lambda h: h["hook_id"])),
                ),
            ),
            (
                "uppercase_model_family",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("model_family", "CellGemma"),
            ),
            (
                "space_in_model_family",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("model_family", "arc state"),
            ),
            (
                "empty_modality",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("modality", "   "),
            ),
            (
                "invalid_adapter_status",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("adapter_status", "live_inference_enabled"),
            ),
            (
                "elevated_evidence_depth_cap_e1",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("evidence_depth_cap", "E1_in_vitro_or_correlative"),
            ),
            (
                "elevated_evidence_depth_cap_e3",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("evidence_depth_cap", "E3_in_vivo_model"),
            ),
            (
                "elevated_evidence_depth_cap_e4",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("evidence_depth_cap", "E4_human_or_lifespan"),
            ),
            (
                "wet_lab_false",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("wet_lab_validation_required", False),
            ),
            (
                "wet_lab_int_one",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("wet_lab_validation_required", 1),
            ),
            (
                "clinical_authorized_true",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("clinical_or_therapeutic_authorized", True),
            ),
            (
                "clinical_authorized_int_zero",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("clinical_or_therapeutic_authorized", 0),
            ),
            (
                "workspace_in_source_ref",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("source_ref", "/workspace/habitat-resource-sandbox/air.py"),
            ),
            (
                "traversal_source_ref",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("source_ref", "../air.py"),
            ),
            (
                "workspace_in_notes",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("notes", "See /workspace/anagen/README.md"),
            ),
            (
                "empty_notes",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("notes", ""),
            ),
            (
                "overlong_notes",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("notes", "x" * 1001),
            ),
            (
                "extra_key_on_hook",
                lambda d: d["virtual_cell_tool_hooks"][0].__setitem__("e4_boost", True),
            ),
            (
                "missing_key_on_hook",
                lambda d: d["virtual_cell_tool_hooks"][0].pop("notes"),
            ),
        ]
        for case_name, mutate in mutations:
            with self.subTest(case=case_name):
                broken = copy.deepcopy(with_hooks)
                mutate(broken)
                errs = s7.validate_contribution(
                    broken, self.scenario, self.scenario_sha, raise_on_error=False
                )
                self.assertTrue(errs, f"expected validation failure for {case_name}")

        # Missing source_ref on disk fails when repo_root is supplied
        missing_disk = copy.deepcopy(with_hooks)
        missing_disk["virtual_cell_tool_hooks"][0]["source_ref"] = "does_not_exist_hook.py"
        errs_disk = s7.validate_contribution(
            missing_disk, self.scenario, self.scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("does not exist" in e for e in errs_disk))

    def test_allocation_and_worksheet_validation_and_cli_check(self) -> None:
        alloc = _sample_allocation(self.scenario, self.scenario_sha)
        self.assertEqual(s7.validate_allocation(alloc, self.scenario, self.scenario_sha), [])

        bad_vchs = copy.deepcopy(alloc)
        bad_vchs["virtual_cell_tool_hooks_summary"]["counted_toward_empirical_longevity_links"] = 1
        errs = s7.validate_allocation(bad_vchs, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("counted_toward_empirical_longevity_links" in e for e in errs))

        ws = _sample_worksheet()
        self.assertEqual(s7.validate_owner_s3_worksheet(ws, repo_root=REPO_ROOT), [])
        bad_ws = copy.deepcopy(ws)
        bad_ws["links"][0]["proposed_owner_decision"] = "reviewed_with_claim_limits"
        with self.assertRaises(s7.ContractError):
            s7.validate_owner_s3_worksheet(bad_ws)

        # CLI check
        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "settlement_007_contract.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            ws_path = Path(td) / "ws.json"
            ws_path.write_bytes(s7.canonical_json_bytes(ws))
            res_ws = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_007_contract.py"),
                    "validate-worksheet",
                    str(ws_path),
                    "--repo-root",
                    str(REPO_ROOT),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_ws.returncode, 0, res_ws.stderr)
            self.assertIn("OK:", res_ws.stdout)


if __name__ == "__main__":
    unittest.main()
