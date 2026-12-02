"""Tests for settlement-006 14-repo contract, allocation validator, and owner-S3 worksheet checks."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_006_contract as s6

REPO_ROOT = Path(__file__).resolve().parent
BASE_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-005" / "scenario.json"
BASE_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-005" / "allocation" / "allocation.json"
BASE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
BASE_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-004" / "contributions"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-006" / "scenario.json"
HABITAT_CONTRIB_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "contributions" / "habitat-resource-sandbox.json"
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
        "description": "Synthetic illustrative link for settlement-006 validator unit tests.",
        "source_ref": "air.py",
    }


def _sample_worksheet(repo: str = "anagen") -> dict[str, object]:
    air_bytes = (REPO_ROOT / "air.py").read_bytes()
    return {
        "schema_version": s6.OWNER_S3_WORKSHEET_SCHEMA,
        "scenario_id": s6.SCENARIO_ID,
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
                        "sha256": s6.sha256_bytes(air_bytes),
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
        "schema": s6.ALLOCATION_SCHEMA,
        "scenario_id": s6.SCENARIO_ID,
        "scenario_sha256": scenario_sha,
        "horizon": "week",
        "primary_tie_break_mode": s6.PRIMARY_TIE_BREAK_MODE,
        "disclaimer": "Synthetic allocation fixture for settlement-006 unit tests.",
        "contribution_count": len(s6.CONTRIBUTING_REPOS),
        "contributions": [{"repo": r} for r in s6.CONTRIBUTING_REPOS],
        "retired_repo_count": len(s6.RETIRED_REPOS),
        "retired_repos": [{"repo": r} for r in s6.RETIRED_REPOS],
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
            "hallmarks": [{"hallmark": h} for h in s6.HALLMARKS_VOCAB],
        },
        "gates": ["BG-001..015 remain UNRESOLVED."],
        "standing_gates": ["BG-001..015 remain UNRESOLVED."],
    }


class Settlement006ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = s6.load_scenario(SCENARIO_PATH)
        cls.habitat_contrib, cls.habitat_raw = s6.load_strict_json(HABITAT_CONTRIB_PATH)

    def test_schema_constants_and_tie_break_modes(self) -> None:
        self.assertEqual(s6.SCENARIO_SCHEMA, "settlement-operations-scenario/4")
        self.assertEqual(s6.CONTRIBUTION_SCHEMA, "operations-contribution/4")
        self.assertEqual(s6.ALLOCATION_SCHEMA, "settlement-operations-allocation/4")
        self.assertEqual(s6.OWNER_S3_WORKSHEET_SCHEMA, "owner-s3-adjudication-worksheet/1")
        self.assertEqual(s6.SCENARIO_ID, "settlement-006")
        self.assertEqual(
            s6.ALLOCATION_TIE_BREAK_MODES,
            ("prefer_non_humanoid_stationary_first", "retain_baseline_non_humanoid", "standard"),
        )
        self.assertEqual(s6.PRIMARY_TIE_BREAK_MODE, "prefer_non_humanoid_stationary_first")
        self.assertEqual(s6.LEGACY_COMPARISON_TIE_BREAK_MODE, "standard")

    def test_scenario_reemit_pins_and_tie_break_declaration(self) -> None:
        raw = SCENARIO_PATH.read_bytes()
        rebuilt = s6.build_scenario(
            BASE_SCENARIO_PATH, BASE_ALLOCATION_PATH, BASE_LEDGERS_PATH, BASE_CONTRIBUTIONS_DIR
        )
        self.assertEqual(s6.canonical_json_bytes(rebuilt), raw)
        self.assertEqual(s6.validate_scenario(rebuilt), [])

        self.assertEqual(self.scenario["schema"], "settlement-operations-scenario/4")
        self.assertEqual(self.scenario["scenario_id"], "settlement-006")
        self.assertEqual(
            self.scenario["primary_tie_break_mode"], "prefer_non_humanoid_stationary_first"
        )
        self.assertEqual(self.scenario["legacy_comparison_tie_break_mode"], "standard")
        self.assertEqual(
            tuple(self.scenario["allocation_tie_break_modes"]), s6.ALLOCATION_TIE_BREAK_MODES
        )

        base = self.scenario["base_scenario"]
        self.assertEqual(base["scenario_id"], "settlement-005")
        self.assertEqual(base["scenario_path"], "examples/settlement-005/scenario.json")
        self.assertEqual(base["scenario_bytes"], len(BASE_SCENARIO_PATH.read_bytes()))
        self.assertEqual(base["sha256"], s6.sha256_file(BASE_SCENARIO_PATH))
        self.assertEqual(base["allocation_path"], "examples/settlement-005/allocation/allocation.json")
        self.assertEqual(base["allocation_bytes"], len(BASE_ALLOCATION_PATH.read_bytes()))
        self.assertEqual(base["allocation_sha256"], s6.sha256_file(BASE_ALLOCATION_PATH))
        self.assertEqual(
            base["deep_space_ledgers_path"], "examples/settlement-004/deep-space-ship-ledgers-v2.json"
        )
        self.assertEqual(base["deep_space_ledgers_bytes"], len(BASE_LEDGERS_PATH.read_bytes()))
        self.assertEqual(base["deep_space_ledgers_sha256"], s6.sha256_file(BASE_LEDGERS_PATH))

        self.assertEqual(len(self.scenario["contributing_repos"]), 14)
        self.assertEqual(len(self.scenario["retired_repos"]), 6)
        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertNotIn("/workspace/", raw.decode("utf-8"))

    def test_hub_contribution_reemit_and_zero_dangling_dependencies(self) -> None:
        rebuilt = s6.build_hub_contribution(SCENARIO_PATH, BASE_BALANCE_PATH)
        self.assertEqual(s6.canonical_json_bytes(rebuilt), self.habitat_raw)
        self.assertEqual(
            s6.validate_contribution(
                self.habitat_contrib, self.scenario, self.scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )
        self.assertEqual(self.habitat_contrib["schema"], "operations-contribution/4")
        self.assertEqual(self.habitat_contrib["scenario_id"], "settlement-006")
        self.assertEqual(self.habitat_contrib["scenario_sha256"], self.scenario_sha)
        self.assertEqual(len(self.habitat_contrib["capabilities"]), 9)
        self.assertEqual(len(self.habitat_contrib["tasks"]), 8)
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
        joined_gates = "\n".join(self.habitat_contrib["gates"])
        self.assertIn("examples/settlement-006/deep-space-radiator-o2-closure.json", joined_gates)
        self.assertIn("examples/settlement-006/habitat-bus-closure-study.json", joined_gates)
        self.assertIn("examples/settlement-006/habitat-bus-closure-womb-input.json", joined_gates)
        self.assertNotIn("/workspace/", self.habitat_raw.decode("utf-8"))

    def test_scenario_validator_rejects_bad_tie_break_and_workspace_leak(self) -> None:
        bad = copy.deepcopy(self.scenario)
        bad["primary_tie_break_mode"] = "standard"
        errs = s6.validate_scenario(bad, raise_on_error=False)
        self.assertTrue(any("primary_tie_break_mode" in e for e in errs))

        bad_ws = copy.deepcopy(self.scenario)
        bad_ws["disclaimer"] = "Contains /workspace/habitat-resource-sandbox leak"
        errs_ws = s6.validate_scenario(bad_ws, raise_on_error=False)
        self.assertTrue(any("/workspace/" in e for e in errs_ws))

    def test_contribution_validator_rejects_retired_dep_overclaim_and_workspace_leak(self) -> None:
        # Retired dependency rejected
        bad_dep = copy.deepcopy(self.habitat_contrib)
        bad_dep["dependencies"].append(
            {"on_repo": "organoid-oxygen-lab", "reason": "stale dependency"}
        )
        errs = s6.validate_contribution(
            bad_dep, self.scenario, self.scenario_sha, raise_on_error=False
        )
        self.assertTrue(any("retired" in e for e in errs))

        # Non-overclaiming: synthetic_fixture claiming E3 rejected
        bad_oc = copy.deepcopy(self.habitat_contrib)
        bad_oc["longevity_links"] = [
            _sample_link(
                evidence_level="synthetic_fixture",
                depth="E3_in_vivo_model",
                owner_review_status="pending",
            )
        ]
        errs_oc = s6.validate_contribution(
            bad_oc, self.scenario, self.scenario_sha, raise_on_error=False
        )
        self.assertTrue(any("cannot claim empirical" in e for e in errs_oc))

        # Empirical evidence_depth cannot use not_applicable_synthetic_or_curriculum
        bad_rev = copy.deepcopy(self.habitat_contrib)
        bad_rev["longevity_links"] = [
            _sample_link(
                evidence_level="literature_evidence_only",
                depth="E2_target_engagement",
                owner_review_status="not_applicable_synthetic_or_curriculum",
            )
        ]
        errs_rev = s6.validate_contribution(
            bad_rev, self.scenario, self.scenario_sha, raise_on_error=False
        )
        self.assertTrue(any("not_applicable_synthetic_or_curriculum" in e for e in errs_rev))

        # Host /workspace/ leak rejected
        bad_ws = copy.deepcopy(self.habitat_contrib)
        bad_ws["gates"].append("Leaked /workspace/habitat-resource-sandbox/air.py path")
        errs_ws = s6.validate_contribution(
            bad_ws, self.scenario, self.scenario_sha, raise_on_error=False
        )
        self.assertTrue(any("/workspace/" in e for e in errs_ws))

    def test_validate_allocation_accepts_valid_and_rejects_boundary_or_math_violations(self) -> None:
        valid = _sample_allocation(self.scenario, self.scenario_sha)
        self.assertEqual(s6.validate_allocation(valid, self.scenario, self.scenario_sha), [])

        # Flipped physical_flight_ready
        bad = copy.deepcopy(valid)
        bad["physical_flight_ready"] = True
        with self.assertRaises(s6.ContractError):
            s6.validate_allocation(bad, self.scenario, self.scenario_sha)

        # Flipped habitability_assessed
        bad = copy.deepcopy(valid)
        bad["habitability_assessed"] = True
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("habitability_assessed" in e for e in errs))

        # Flipped sustainability
        bad = copy.deepcopy(valid)
        bad["sustainability"] = "assessed"
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("sustainability" in e for e in errs))

        # Non-zero dangling retired dependency count
        bad = copy.deepcopy(valid)
        bad["dangling_retired_dependency_count"] = 1
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("dangling_retired_dependency_count" in e for e in errs))

        # Hour conservation violation
        bad = copy.deepcopy(valid)
        bad["site_summaries"][0]["crew_hours"] = "5"
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("total_demand_hours" in e for e in errs))

        # Wrong primary tie-break mode
        bad = copy.deepcopy(valid)
        bad["primary_tie_break_mode"] = "standard"
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("primary_tie_break_mode" in e for e in errs))

        # Host /workspace/ leak
        bad = copy.deepcopy(valid)
        bad["disclaimer"] = "contains /workspace/leak"
        errs = s6.validate_allocation(bad, self.scenario, self.scenario_sha, raise_on_error=False)
        self.assertTrue(any("/workspace/" in e for e in errs))

    def test_owner_s3_worksheet_valid_and_all_anti_rubber_stamp_rejections(self) -> None:
        ws = _sample_worksheet()
        self.assertEqual(s6.validate_owner_s3_worksheet(ws), [])
        self.assertEqual(s6.validate_owner_s3_worksheet(ws, repo_root=REPO_ROOT), [])

        # Every single anti-rubber-stamp violation must fail closed
        mutations: list[tuple[str, object]] = [
            ("wrong_schema_version", lambda d: d.__setitem__("schema_version", "wrong/1")),
            ("wrong_scenario_id", lambda d: d.__setitem__("scenario_id", "settlement-005")),
            ("retired_repo", lambda d: (d.__setitem__("repo", "organoid-oxygen-lab"), d["links"][0].__setitem__("repo", "organoid-oxygen-lab"), d["links"][0].__setitem__("link_id", "organoid-oxygen-lab:link-1"))),
            ("authorizing_true", lambda d: d.__setitem__("authorizing", True)),
            ("authorizing_int_zero", lambda d: d.__setitem__("authorizing", 0)),
            ("human_adjudication_false", lambda d: d.__setitem__("human_adjudication_required", False)),
            ("agent_self_sign_false", lambda d: d.__setitem__("agent_self_sign_forbidden", False)),
            ("empty_links", lambda d: d.__setitem__("links", [])),
            ("link_repo_mismatch", lambda d: d["links"][0].__setitem__("repo", "regen-workbench")),
            ("bad_hallmark", lambda d: d["links"][0].__setitem__("hallmarks", ["not_a_hallmark"])),
            ("e4_forbidden", lambda d: d["links"][0].__setitem__("current_evidence_tier", "E4_human_or_lifespan")),
            ("status_not_pending", lambda d: d["links"][0].__setitem__("current_owner_review_status", "reviewed_with_claim_limits")),
            ("prefilled_decision", lambda d: d["links"][0].__setitem__("proposed_owner_decision", "reviewed_with_claim_limits")),
            ("prefilled_empty_decision", lambda d: d["links"][0].__setitem__("proposed_owner_decision", "")),
            ("self_signed_reviewer", lambda d: d["links"][0].__setitem__("reviewer_identity", "ai-agent")),
            ("stamped_review_date", lambda d: d["links"][0].__setitem__("review_date_utc", "2026-12-02T00:00:00Z")),
            ("full_text_checked_true", lambda d: d["links"][0].__setitem__("full_text_checked", True)),
            ("empty_source_refs", lambda d: d["links"][0].__setitem__("source_refs", [])),
            ("traversal_source_ref", lambda d: d["links"][0].__setitem__("source_refs", ["../air.py"])),
            ("empty_receipt_pins", lambda d: d["links"][0].__setitem__("receipt_pins", [])),
            ("bad_receipt_sha", lambda d: d["links"][0]["receipt_pins"][0].__setitem__("sha256", "not-a-sha")),
            ("zero_receipt_bytes", lambda d: d["links"][0]["receipt_pins"][0].__setitem__("bytes", 0)),
            ("empty_falsification", lambda d: d["links"][0].__setitem__("falsification_criteria", [])),
            ("empty_claim_limits", lambda d: d["links"][0].__setitem__("claim_limits", [])),
            ("priority_rank_zero", lambda d: d["links"][0].__setitem__("priority_rank", 0)),
            ("priority_rank_bool", lambda d: d["links"][0].__setitem__("priority_rank", True)),
            ("priority_rank_str", lambda d: d["links"][0].__setitem__("priority_rank", "1")),
            ("smuggled_approved_key", lambda d: d.__setitem__("approved", True)),
            ("smuggled_link_signoff", lambda d: d["links"][0].__setitem__("signed", True)),
            ("workspace_leak_claim_limit", lambda d: d["links"][0]["claim_limits"].append("See /workspace/anagen/README.md")),
            ("workspace_leak_source_ref", lambda d: d["links"][0]["source_refs"].append("/workspace/anagen/README.md")),
        ]
        for name, mutate in mutations:
            with self.subTest(case=name):
                broken = copy.deepcopy(ws)
                mutate(broken)
                errs = s6.validate_owner_s3_worksheet(broken, raise_on_error=False)
                self.assertTrue(errs, f"expected failure for {name}")
                with self.assertRaises(s6.ContractError):
                    s6.validate_owner_s3_worksheet(broken)

        # Disk pin mismatch under repo_root
        bad_pin = copy.deepcopy(ws)
        bad_pin["links"][0]["receipt_pins"][0]["bytes"] = 1
        errs_disk = s6.validate_owner_s3_worksheet(bad_pin, repo_root=REPO_ROOT, raise_on_error=False)
        self.assertTrue(any("bytes mismatch" in e for e in errs_disk))

        # Directory path in receipt_pins rejected under repo_root
        bad_dir = copy.deepcopy(ws)
        bad_dir["links"][0]["receipt_pins"][0]["path"] = "examples"
        errs_dir = s6.validate_owner_s3_worksheet(bad_dir, repo_root=REPO_ROOT, raise_on_error=False)
        self.assertTrue(any("regular file" in e for e in errs_dir))

    def test_decimal_helpers_and_cli_check(self) -> None:
        self.assertEqual(s6.fmt_decimal(Decimal("1.2345675")), "1.234568")
        self.assertEqual(s6.fmt_decimal(Decimal("1.2345665")), "1.234566")
        self.assertEqual(s6.fmt_decimal(Decimal("-0.0000001")), "0")
        self.assertEqual(s6.parse_nonneg_decimal_str("12.345678"), Decimal("12.345678"))
        self.assertEqual(s6.parse_signed_decimal_str("-832.402514"), Decimal("-832.402514"))
        with self.assertRaises(ValueError):
            s6.parse_nonneg_decimal_str("-1")
        with self.assertRaises(ValueError):
            s6.parse_nonneg_decimal_str("1e3")

        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "settlement_006_contract.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        # Validate worksheet via CLI
        with tempfile.TemporaryDirectory() as td:
            ws_path = Path(td) / "ws.json"
            ws_path.write_bytes(s6.canonical_json_bytes(_sample_worksheet()))
            res_ws = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_006_contract.py"),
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
