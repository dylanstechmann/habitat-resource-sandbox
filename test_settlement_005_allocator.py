"""Tests for the Phase 3 settlement-005 14-repo Operations, Counterfactual CAP-INC & Energy/Thermal allocator."""

from __future__ import annotations

import copy
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import settlement_005_allocator as alloc
import settlement_005_contract as contract

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-005" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
DEEP_SPACE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-005" / "contributions"
ALLOCATION_DIR = REPO_ROOT / "examples" / "settlement-005" / "allocation"

PINNED_IMMUTABLE_FILES: dict[str, tuple[int, str]] = {
    "settlement_005_contract.py": (
        66976,
        "e7835fac2ac0c7d4af753f0c92c229546ca0ee2c5e6a015a1b4ac8db3dfd5607",
    ),
    "examples/settlement-005/scenario.json": (
        15581,
        "0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217",
    ),
    "settlement_004_contract.py": (
        47100,
        "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47",
    ),
    "settlement_004_allocator.py": (
        82077,
        "57641723bdad659a50528c6d18bcd77cecfa09fc456381c5e1ed56014ab36d21",
    ),
    "settlement_operations.py": (
        43666,
        "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402",
    ),
    "deep_space_ledgers_v2.py": (
        94820,
        "198506b4eeb166be6e9ff0206be288999821258cf3953f7f7671bfc56fe640e4",
    ),
    "examples/settlement-002/balance/multisite-balance.json": (
        720262,
        "4fe6768685526a8d5005e8c58a54e7e8ad267840a3a6e5f7844d7a89258eb736",
    ),
    "examples/settlement-004/deep-space-ship-ledgers-v2.json": (
        49884,
        "a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9",
    ),
}

PINNED_CONTRIBS: dict[str, tuple[int, str]] = {
    "aerial-workload-study.json": (11498, "73fe1949bd1e4ccb5e4c871b4a68e727ff6b8c2371bb831e8cee92d29d7040e6"),
    "anagen.json": (9127, "fa5313c7d9495e648badc8d0a0f02fd381b66c7ebe42f666c0983cac2e1c3b5b"),
    "artificial-womb-models.json": (11206, "022cd17360339b752534eebf11821ed5fb1bf3590150c2198b93210f64ecd231"),
    "base-editing-evidence.json": (17905, "00ce2a3e3e621e39348e9390c7745ac6cf850f1254a6e228a7a2c9d3cf83c9ef"),
    "bioprinting-workbench.json": (17176, "3a05b63776d5ecf0c8b6ac76df8a7cb5bcb30d34d5d14088a010e1435fdd6279"),
    "follow-me-drone-agent.json": (10437, "7028b13fdc5eb8720e99c700207837d011a25d05d3a5d9561f17c8d9d05c2555"),
    "geroscience-compound-atlas.json": (25895, "ff7fffdbfee95eba49ccc9780173da92cbd2832d1285e01253d53954ad5d48e8"),
    "habitat-resource-sandbox.json": (17678, "2061425b6bab1e81e3ef3b033dd9ea75f3d29b433d61aab6ef83e60695ae36df"),
    "humanoid-robotics.json": (16659, "3f6b1a3c3f39d2541d4e30654e9d9a42c540683af22f149d58886838a3904dc0"),
    "iris-color-without-contacts.json": (9962, "d34e5f2ab8e53db290b0c7a544183c48c7bff2bc0f27cd572be94d948dc8554e"),
    "open-construction-equipment.json": (11997, "c82f918acd44a53269b1984d81b39c0f51bf2ed0caa3143355cedfc03fb8b689"),
    "regen-workbench.json": (23459, "ed5751e8f3b8824df433762994bd9f973687da123d11338a167d97b13f53922a"),
    "rural-florida-agriculture.json": (16976, "032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35"),
    "uniStemCourseSimulators.json": (12562, "f5844d019219c004a1c415730a5aae2612784c18655136823074d26c43857fde"),
}

PINNED_ALLOCATION: dict[str, tuple[int, str]] = {
    "allocation-report.md": (19705, "dfbc1868194fd3916fecb85dd511616c66e9150613f5c128216d2145154b09f0"),
    "allocation.json": (1468270, "9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178"),
    "counterfactual-cap-inc.csv": (9175, "2bdaa2ff855fbb68b980bcdedbb961bbfa1a27d60372391f6ccf218fec711ba4"),
    "counterfactual-task-assignments.csv": (300163, "99fa4e219ee1f55dc247cfd14bce75d4d26db9f8589adf05a33bd4f29666e1f1"),
    "energy-thermal-overlay.csv": (4311, "ddea3d440b0652ba734f93030590a1f3311d415f5f1f3940abb4d1ea7c190df3"),
    "humanoid-skill-gaps.csv": (1972, "9b7fb1d1f3ff490c8da1d4c50ba555e72c2c9fb7c65058e142b2d1213d8d1019"),
    "longevity-coverage.csv": (12990, "1f3e23633b55df264e8c5c1dd777913d514c9b32d3394ad0c54a3a315c875bd6"),
    "site-summary.csv": (1841, "e81a89b9531c046f522dccbdb310d5dde5e80d1d0f9692a23ff97f3fc81e0c98"),
    "task-assignments.csv": (72746, "53bc0da4604d6d0ed819a8c43081c2b4ace4355119e4f27325ba81db85c9475f"),
}


def _make_synthetic_bundle(
    scenario: dict[str, object],
    scenario_sha: str,
    deep_space_ledgers: dict[str, object],
    *,
    tasks: list[dict[str, object]],
    capabilities: list[dict[str, object]],
    longevity_links: list[dict[str, object]] | None = None,
    base_balance_override: dict[str, dict[str, float]] | None = None,
) -> dict[str, object]:
    """Run ``allocate_operations`` on a minimal single-repo synthetic scenario."""
    synth_scenario = copy.deepcopy(scenario)
    synth_scenario["contributing_repos"] = ["habitat-resource-sandbox"]
    synth_scenario["zones"] = [
        {"zone_id": "life-support", "title": "Life Support", "repos": ["habitat-resource-sandbox"]}
    ]
    links = longevity_links or []
    contrib_obj = contract.canonicalize_contribution({
        "schema": contract.CONTRIBUTION_SCHEMA,
        "scenario_id": synth_scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "repo": "habitat-resource-sandbox",
        "zone_id": "life-support",
        "generated_by": "unit-test",
        "disclaimer": "Synthetic unit test fixture.",
        "tasks": tasks,
        "capabilities": capabilities,
        "longevity_links": links,
        "longevity_note": None if links else "No links in this unit test fixture.",
        "gates": ["Synthetic test gate."],
        "dependencies": [],
    })
    errs = contract.validate_contribution(
        contrib_obj, synth_scenario, scenario_sha, raise_on_error=False
    )
    if errs:
        raise AssertionError(f"invalid synthetic contribution: {errs}")
    raw = contract.canonical_json_bytes(contrib_obj)
    contributions = [{
        "repo": "habitat-resource-sandbox",
        "zone_id": "life-support",
        "filename": "habitat-resource-sandbox.json",
        "bytes": len(raw),
        "sha256": contract.sha256_bytes(raw),
        "data": contrib_obj,
    }]

    sites_bal: dict[str, object] = {}
    for site in synth_scenario["sites"]:
        sid = site["site_id"]
        if site["tier"] in alloc.SETTLEMENT_002_TIERS:
            ov = (base_balance_override or {}).get(sid, {})
            pruned_rob = ov.get("pruned_robot_day", 0.0)
            pruned_elec = ov.get("pruned_elec_day", 0.0)
            pruned_water = ov.get("pruned_water_day", 0.0)
            elec_dem = ov.get("elec_demand", 318.036569 if sid == "orbital-station" else 100.0)
            elec_sup = ov.get("elec_supply", 104.0 if sid == "orbital-station" else 120.0)
            water_dem = ov.get("water_demand", 186.4817 if sid == "orbital-station" else 100.0)
            sites_bal[sid] = {
                "resources": {
                    "robot_hours_per_day": {
                        "supply_total": 5.0,
                        "demand_total": 3.0,
                        "net": ov.get("robot", 2.0),
                        "contributors": [
                            {"repo": "organoid-phenotyping", "direction": "demand", "value": pruned_rob}
                        ],
                    },
                    "crew_hours_per_day": {
                        "supply_total": 144.0,
                        "demand_total": 134.0,
                        "net": ov.get("crew", 10.0),
                        "contributors": [],
                    },
                    "electricity_kwh_per_day": {
                        "supply_total": elec_sup,
                        "demand_total": elec_dem,
                        "net": elec_sup - elec_dem,
                        "contributors": [
                            {"repo": "organoid-oxygen-lab", "direction": "demand", "value": pruned_elec}
                        ],
                    },
                    "water_l_per_day": {
                        "supply_total": 129.6,
                        "demand_total": water_dem,
                        "net": 129.6 - water_dem,
                        "contributors": [
                            {"repo": "organoid-oxygen-lab", "direction": "demand", "value": pruned_water}
                        ],
                    },
                }
            }
    base_balance = {
        "schema": "settlement-multisite-balance/2",
        "scenario_id": "settlement-002",
        "sites": sites_bal,
    }
    return alloc.allocate_operations(
        scenario=synth_scenario,
        scenario_sha256=scenario_sha,
        contributions=contributions,
        base_balance=base_balance,
        base_balance_sha256="0" * 64,
        base_balance_bytes=123,
        deep_space_ledgers=deep_space_ledgers,
        deep_space_ledgers_sha256="1" * 64,
        deep_space_ledgers_bytes=456,
    )


def _task(
    slug: str,
    *,
    site_ids: list[str],
    skills: list[str],
    safety: str,
    hours: str,
    hallmarks: list[str] | None = None,
) -> dict[str, object]:
    return {
        "task_id": f"habitat-resource-sandbox:{slug}",
        "title": f"Task {slug}",
        "zone_id": "life-support",
        "site_ids": site_ids,
        "required_skills": skills,
        "safety_class": safety,
        "hours_per_week": hours,
        "status": "declared_assumption",
        "source_ref": "air.py",
        "longevity_hallmarks": hallmarks or [],
    }


def _cap(
    slug: str,
    *,
    performer_class: str,
    skills: list[str],
    site_ids: list[str],
    max_safety: str,
    hours: str,
    readiness: str = "R0",
) -> dict[str, object]:
    return {
        "capability_id": f"habitat-resource-sandbox:{slug}",
        "performer_class": performer_class,
        "skills": skills,
        "site_ids": site_ids,
        "max_safety_class": max_safety,
        "hours_per_week": hours,
        "readiness": readiness,
        "status": "declared_assumption",
        "source_ref": "air.py",
    }


def _link(
    slug: str,
    *,
    hallmarks: list[str],
    approach: str,
    evidence_level: str,
    evidence_depth: str,
    owner_review_status: str = "pending",
) -> dict[str, object]:
    return {
        "link_id": f"habitat-resource-sandbox:{slug}",
        "hallmarks": hallmarks,
        "approach": approach,
        "evidence_level": evidence_level,
        "evidence_depth": evidence_depth,
        "owner_review_status": owner_review_status,
        "description": f"Synthetic link {slug}.",
        "source_ref": "air.py",
    }


class Settlement005AllocatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = contract.load_scenario(SCENARIO_PATH)
        cls.deep_space_ledgers, _, _ = alloc.load_deep_space_ledgers(DEEP_SPACE_LEDGERS_PATH)
        cls.report, cls.bundle = alloc.run_allocation(
            SCENARIO_PATH, CONTRIBUTIONS_DIR, BASE_BALANCE_PATH, DEEP_SPACE_LEDGERS_PATH
        )

    def test_contract_scenario_and_prior_waves_remain_byte_identical(self) -> None:
        for rel_path, (exp_bytes, exp_sha) in PINNED_IMMUTABLE_FILES.items():
            raw = (REPO_ROOT / rel_path).read_bytes()
            self.assertEqual(len(raw), exp_bytes, rel_path)
            self.assertEqual(contract.sha256_bytes(raw), exp_sha, rel_path)

    def test_all_14_contributions_pinned_valid_and_zero_dangling_retired_deps(self) -> None:
        found = sorted(p.name for p in CONTRIBUTIONS_DIR.glob("*.json"))
        self.assertEqual(found, sorted(PINNED_CONTRIBS.keys()))
        self.assertEqual(len(found), 14)
        retired_names = {r["repo"] for r in self.scenario["retired_repos"]}
        self.assertEqual(len(retired_names), 6)
        total_deps = 0
        for filename, (exp_bytes, exp_sha) in PINNED_CONTRIBS.items():
            path = CONTRIBUTIONS_DIR / filename
            raw = path.read_bytes()
            self.assertEqual(len(raw), exp_bytes, filename)
            self.assertEqual(contract.sha256_bytes(raw), exp_sha, filename)
            obj, _ = contract.load_strict_json(path)
            self.assertEqual(
                contract.validate_contribution(
                    obj, self.scenario, self.scenario_sha, raise_on_error=False
                ),
                [],
                filename,
            )
            for dep in obj["dependencies"]:
                total_deps += 1
                self.assertNotIn(dep["on_repo"], retired_names)
        self.assertEqual(self.report["live_dependency_count"], total_deps)
        self.assertEqual(self.report["dangling_retired_dependency_count"], 0)

    def test_all_9_allocation_outputs_pinned_lf_deterministic_and_zero_host_paths(self) -> None:
        self.assertEqual(sorted(PINNED_ALLOCATION.keys()), sorted(alloc.ALLOCATION_FILENAMES))
        self.assertEqual(len(alloc.ALLOCATION_FILENAMES), 9)
        host_prefix = "/" + "workspace" + "/"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            alloc.write_allocation_bundle(tmp_dir, self.bundle)
            for filename, (exp_bytes, exp_sha) in PINNED_ALLOCATION.items():
                committed = (ALLOCATION_DIR / filename).read_bytes()
                rebuilt = (tmp_dir / filename).read_bytes()
                self.assertEqual(rebuilt, committed, filename)
                self.assertEqual(len(committed), exp_bytes, filename)
                self.assertEqual(contract.sha256_bytes(committed), exp_sha, filename)
                self.assertEqual(committed.count(b"\r"), 0, f"CR found in {filename}")
                self.assertTrue(committed.endswith(b"\n"), f"missing trailing LF in {filename}")
                self.assertNotIn(host_prefix.encode("utf-8"), committed, f"host path in {filename}")

        for rel in (
            "settlement_005_allocator.py",
            "test_settlement_005_allocator.py",
            "docs/settlement-005.md",
        ):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn(host_prefix, text, f"host path in {rel}")

    def test_14_repo_conservation_invariants_zero_unallocated_and_skill_gaps(self) -> None:
        report = self.report
        self.assertEqual(report["schema"], contract.ALLOCATION_SCHEMA)
        self.assertEqual(report["scenario_id"], "settlement-005")
        self.assertEqual(report["sustainability"], "not_assessed")
        self.assertFalse(report["physical_flight_ready"])
        self.assertFalse(report["habitability_assessed"])
        self.assertEqual(report["contribution_count"], 14)
        self.assertEqual(report["retired_repo_count"], 6)
        self.assertEqual(report["dangling_retired_dependency_count"], 0)
        self.assertEqual(len(report["site_summaries"]), 9)

        totals = report["totals"]
        self.assertEqual(totals["task_definition_count"], 75)
        self.assertEqual(totals["task_unit_count"], 270)
        self.assertEqual(totals["capability_count"], 31)
        self.assertEqual(totals["longevity_link_count"], 38)
        self.assertEqual(totals["total_demand_hours"], "718.152354")
        self.assertEqual(totals["automated_hours"], "347.652354")
        self.assertEqual(totals["crew_hours"], "370.5")
        self.assertEqual(totals["s2_or_lower_crew_and_unallocated_hours"], "219.5")
        self.assertEqual(totals["s3_crew_hours"], "151")
        self.assertEqual(totals["unallocated_hours"], "0")
        self.assertEqual(totals["automation_fraction"], "0.484093")

        # Conservation across all 270 units, 9 sites, and 31 capabilities.
        for unit in report["task_assignments"]:
            demand = Decimal(unit["demand_hours"])
            auto = Decimal(unit["automated_hours"])
            crew = Decimal(unit["crew_hours"])
            unalloc = Decimal(unit["unallocated_hours"])
            self.assertEqual(auto + crew + unalloc, demand)
            self.assertEqual(unalloc, Decimal(0))
            if unit["safety_class"] == "S3_crew_judgement_only":
                self.assertEqual(auto, Decimal(0))
                self.assertEqual(unit["eligible_automation_capability_ids"], [])

        for cap_u in report["capability_utilization"]:
            self.assertEqual(
                Decimal(cap_u["allocated_hours_per_week"]) + Decimal(cap_u["remaining_hours_per_week"]),
                Decimal(cap_u["initial_hours_per_week"]),
            )
            self.assertGreaterEqual(Decimal(cap_u["remaining_hours_per_week"]), Decimal(0))

        # Exact 4 active hardware skill gaps (no retired sterile_technique or data_review_evidence).
        hsg = report["humanoid_skill_gaps"]
        self.assertEqual(hsg["unique_s2_and_below_crew_and_unallocated_hours_per_week"], "219.5")
        self.assertEqual(hsg["non_disjoint_gap_sum_hours_per_week"], "221.5")
        self.assertEqual(
            [(g["rank"], g["skill_id"], g["crew_and_unallocated_hours_per_week"]) for g in hsg["ranked_gaps"]],
            [
                (1, "instrument_operation", "86.5"),
                (2, "planting_harvesting", "61"),
                (3, "liquid_handling", "44"),
                (4, "irrigation_maintenance", "30"),
            ],
        )

    def test_four_counterfactual_scenarios_targeted_relief_displacement_and_sensitivity(self) -> None:
        cf = self.report["counterfactual_cap_inc_simulation"]
        self.assertTrue(cf["counterfactual_simulation_only"])
        self.assertEqual(cf["readiness"], "R0")
        self.assertFalse(cf["physical_operation_authorized"])
        self.assertFalse(cf["sterile_fluid_path"])
        self.assertEqual(cf["gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(
            cf["cap_inc_hardware_skills_added"],
            ["instrument_operation", "planting_harvesting", "liquid_handling", "irrigation_maintenance"],
        )
        self.assertNotIn("sterile_technique", cf["cap_inc_hardware_skills_added"])

        sc_names = [s["scenario_name"] for s in cf["scenarios"]]
        self.assertEqual(
            sc_names,
            [
                "baseline_r0",
                "post_cap_inc_same_fleet",
                "post_cap_inc_targeted_fleet_relief",
                "post_cap_inc_full_fleet_relief",
            ],
        )
        base, same, targeted, full = cf["scenarios"]

        # Same-fleet saturates exactly 3 sites.
        self.assertEqual(
            same["portfolio"]["saturated_sites"],
            ["moon-subsurface", "mars-subsurface", "orbital-station"],
        )
        self.assertEqual(same["portfolio"]["crew_hours_freed_vs_baseline"], "195.680007")
        self.assertEqual(same["portfolio"]["s2_or_lower_crew_and_unallocated_hours"], "23.819993")

        # Targeted 3-site relief clears 100% of <= S2 overflow, hits exact 151 S3 floor, 0 saturated sites!
        self.assertEqual(targeted["portfolio"]["automated_hours"], "567.152354")
        self.assertEqual(targeted["portfolio"]["crew_hours"], "151")
        self.assertEqual(targeted["portfolio"]["s2_or_lower_crew_and_unallocated_hours"], "0")
        self.assertEqual(targeted["portfolio"]["s3_crew_hours"], "151")
        self.assertTrue(targeted["portfolio"]["s2_overflow_cleared"])
        self.assertTrue(targeted["portfolio"]["reaches_exact_s3_floor"])
        self.assertEqual(targeted["portfolio"]["saturated_site_count"], 0)
        self.assertEqual(targeted["portfolio"]["humanoid_capacity_hours"], "405.38001")
        self.assertEqual(targeted["portfolio"]["humanoid_added_capacity_hours_vs_baseline"], "105")
        self.assertEqual(targeted["portfolio"]["humanoid_allocated_hours"], "298.5")
        self.assertEqual(targeted["portfolio"]["crew_hours_freed_vs_baseline"], "219.5")

        # Full 8-site relief frees 0 extra crew hours over targeted relief while adding +189 h/wk cap.
        cmp = cf["targeted_vs_full_relief_comparison"]
        self.assertEqual(cmp["targeted_added_capacity_hours_per_week"], "105")
        self.assertEqual(cmp["full_added_capacity_hours_per_week"], "294")
        self.assertEqual(cmp["capacity_hours_saved_per_week"], "189")
        self.assertEqual(cmp["targeted_added_capacity_charging_kwh_per_week"], "210")
        self.assertEqual(cmp["full_added_capacity_charging_kwh_per_week"], "588")
        self.assertEqual(cmp["capacity_charging_savings_kwh_per_week"], "378")
        self.assertEqual(cmp["capacity_charging_savings_kwh_per_day"], "54")
        self.assertEqual(cmp["allocated_charging_savings_kwh_per_week"], "96")
        self.assertEqual(cmp["additional_crew_hours_freed_by_full_over_targeted"], "0")
        self.assertTrue(cmp["targeted_clears_100pct_s2_overflow"])
        self.assertTrue(cmp["targeted_reaches_exact_s3_floor"])
        self.assertEqual(cmp["targeted_saturated_site_count"], 0)

        # Cross-class displacement explicitly quantified.
        disp = cf["cross_class_displacement"]
        self.assertEqual(disp["targeted_relief_vs_same_fleet"]["fabrication_bay_to_humanoid_hours"], "3")
        self.assertEqual(disp["full_relief_vs_baseline"]["fabrication_bay_to_humanoid_hours"], "18.5")
        self.assertEqual(disp["full_relief_vs_targeted_relief"]["fabrication_bay_to_humanoid_hours"], "48")
        self.assertEqual(
            disp["full_relief_vs_targeted_relief"]["additional_crew_hours_freed_by_non_humanoid_displacement"],
            "0",
        )

        # Read-only least_displacement_sensitivity proves identical crew hours freed per site & portfolio!
        lds = cf["least_displacement_sensitivity"]
        self.assertTrue(lds["read_only_sensitivity_check"])
        ret = lds["retain_baseline_non_humanoid"]
        self.assertTrue(ret["identical_portfolio_crew_hours_freed_all_scenarios"])
        self.assertTrue(ret["identical_per_site_crew_hours_all_scenarios"])
        for row in ret["scenarios"]:
            self.assertEqual(row["baseline_non_humanoid_to_humanoid_displaced_hours"], "0")
            self.assertTrue(row["per_site_crew_hours_matches_standard"])
        ret_by_name = {r["scenario_name"]: r for r in ret["scenarios"]}
        self.assertEqual(ret_by_name["post_cap_inc_targeted_fleet_relief"]["humanoid_allocated_hours"], "295.5")
        self.assertEqual(ret_by_name["post_cap_inc_full_fleet_relief"]["fabrication_bay_allocated_hours"], "48.152354")

        # Per-task counterfactual output matches CSV 1-to-1 (4 * 270 = 1080 rows).
        self.assertEqual(len(cf["counterfactual_task_assignments"]), 1080)
        cf_task_rows = list(
            csv.DictReader(io.StringIO(self.bundle["counterfactual-task-assignments.csv"].decode("utf-8")))
        )
        self.assertEqual(len(cf_task_rows), 1080)
        cf_sum_rows = list(
            csv.DictReader(io.StringIO(self.bundle["counterfactual-cap-inc.csv"].decode("utf-8")))
        )
        self.assertEqual(len(cf_sum_rows), 40)  # 4 scenarios * (9 sites + PORTFOLIO_TOTAL)

    def test_dual_settlement_002_crosscheck(self) -> None:
        cc = {c["site_id"]: c for c in self.report["settlement_002_crosscheck"]}

        # earth-subsurface & orbital-station exceed frozen s002 surplus, but fit active 14-repo adjusted surplus!
        es = cc["earth-subsurface"]
        self.assertEqual(es["status"], "exceeds_settlement_002_surplus")
        self.assertEqual(es["frozen_settlement_002_surplus"]["baseline_robot_surplus_hours_per_week"], "24.581718")
        self.assertEqual(es["active_14_repo_adjusted_surplus"]["pruned_settlement_002_robot_demand_hours_per_week"], "9.625")
        self.assertEqual(es["active_14_repo_adjusted_surplus"]["adjusted_robot_surplus_hours_per_week"], "34.206718")
        self.assertFalse(es["active_14_repo_adjusted_surplus"]["humanoid_exceeds_adjusted_surplus"])
        self.assertEqual(es["adjusted_14_repo_status"], "within_active_14_repo_adjusted_surplus")

        orb = cc["orbital-station"]
        self.assertEqual(orb["status"], "exceeds_settlement_002_surplus")
        self.assertEqual(orb["frozen_settlement_002_surplus"]["baseline_robot_surplus_hours_per_week"], "13.219472")
        self.assertEqual(orb["active_14_repo_adjusted_surplus"]["pruned_settlement_002_robot_demand_hours_per_week"], "4.8125")
        self.assertEqual(orb["active_14_repo_adjusted_surplus"]["adjusted_robot_surplus_hours_per_week"], "18.031972")
        self.assertFalse(orb["active_14_repo_adjusted_surplus"]["humanoid_exceeds_adjusted_surplus"])
        self.assertEqual(orb["adjusted_14_repo_status"], "within_active_14_repo_adjusted_surplus")

        for sid in ("moon-subsurface", "mars-subsurface", "earth-underwater", "sky-island"):
            self.assertEqual(cc[sid]["active_14_repo_adjusted_surplus"]["pruned_settlement_002_robot_demand_hours_per_week"], "4.8125")
            self.assertEqual(cc[sid]["adjusted_14_repo_status"], "within_active_14_repo_adjusted_surplus")

        self.assertEqual(cc["satellite-platform"]["adjusted_14_repo_status"], "within_active_14_repo_adjusted_surplus")
        for sid in ("earth-surface-rural-florida", "deep-space-ship"):
            self.assertEqual(cc[sid]["status"], "no_baseline")
            self.assertEqual(cc[sid]["adjusted_14_repo_status"], "no_baseline")

    def test_energy_thermal_overlay_and_14_repo_deep_space_delta(self) -> None:
        ov = self.report["energy_and_thermal_overlay"]
        self.assertFalse(ov["boundary_flags"]["physical_flight_ready"])
        self.assertFalse(ov["boundary_flags"]["habitability_assessed"])
        self.assertEqual(ov["boundary_flags"]["sustainability"], "not_assessed")
        self.assertEqual(ov["oce_terrestrial_workshop_reference"]["total_kwh_per_day"], "5.65")

        fl = ov["florida_seasonal_microgrid_reference"]
        self.assertEqual(fl["solar_kwh_per_day"]["baseline_annual"], "444")
        self.assertEqual(fl["solar_kwh_per_day"]["wet_season_jun_sep"], "355.2")
        self.assertEqual(fl["solar_kwh_per_day"]["dry_season_oct_may"], "488.4")
        self.assertEqual(fl["curtailed_solar_kwh_per_day"]["baseline_annual"], "170.2")
        self.assertEqual(fl["curtailed_solar_kwh_per_day"]["wet_season_jun_sep"], "78")
        self.assertEqual(fl["curtailed_solar_kwh_per_day"]["dry_season_oct_may"], "217.4")
        self.assertEqual(fl["compound_campus_midday_load_kwh_per_day"]["base_5_active_repos"], "31.351548")
        self.assertEqual(fl["compound_campus_midday_load_kwh_per_day"]["plus1_pocket_pal_stress"], "43.351548")
        self.assertFalse(fl["compound_campus_midday_load_kwh_per_day"]["targeted_fleet_relief_requires_plus1_unit"])

        ds = ov["deep_space_ship_14_repo_ledger_sensitivity"]
        self.assertFalse(ds["frozen_v2_ledgers_modified"])
        self.assertFalse(ds["physical_flight_ready"])
        self.assertFalse(ds["habitability_assessed"])
        self.assertEqual(ds["electrical_reference_kwh_per_day"]["frozen_v2"], "318.036569")
        self.assertEqual(ds["electrical_reference_kwh_per_day"]["active_14_repo"], "311.047819")
        self.assertEqual(ds["primary_heat_load_kw"]["frozen_v2"], "15.651524")
        self.assertEqual(ds["primary_heat_load_kw"]["active_14_repo"], "15.360326")
        self.assertEqual(ds["water_throughput_l_per_day"]["frozen_v2"], "186.4817")
        self.assertEqual(ds["water_throughput_l_per_day"]["active_14_repo"], "185.9625")
        self.assertEqual(ds["ledger_4_microgravity_eclss_overhead"]["frozen_v2_total_kw"], "3.009499")
        self.assertEqual(ds["ledger_4_microgravity_eclss_overhead"]["active_14_repo_total_kw"], "3.006903")
        self.assertEqual(ds["augmented_heat_load_with_l4_kw"]["frozen_v2"], "18.661022")
        self.assertEqual(ds["augmented_heat_load_with_l4_kw"]["active_14_repo"], "18.367228")

        rad_by_k = {r["sink_temperature_k"]: r for r in ds["ledger_1_radiator_sensitivity"]}
        self.assertEqual(rad_by_k["50"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"], "1.669442")
        self.assertEqual(rad_by_k["50"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"], "-1.337461")
        self.assertEqual(rad_by_k["200"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"], "-2.171351")
        self.assertEqual(rad_by_k["240"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"], "-6.310997")

        ov_rows = list(csv.DictReader(io.StringIO(self.bundle["energy-thermal-overlay.csv"].decode("utf-8"))))
        self.assertEqual(len(ov_rows), 10)  # 9 sites + PORTFOLIO_TOTAL
        self.assertEqual(ov_rows[-1]["site_id"], "PORTFOLIO_TOTAL")
        self.assertEqual(ov_rows[-1]["pocket_pal_targeted_vs_full_cap_savings_kwh_wk"], "378")
        self.assertEqual(ov_rows[-1]["pocket_pal_targeted_vs_full_alloc_savings_kwh_wk"], "96")

    def test_12_hallmark_evidence_depth_and_owner_review_invariants(self) -> None:
        lc = self.report["longevity_coverage"]
        self.assertEqual(lc["covered_hallmark_count"], 12)
        self.assertEqual(lc["research_covered_hallmark_count"], 12)
        self.assertEqual(lc["uncovered_hallmarks"], [])
        self.assertEqual(lc["research_uncovered_hallmarks"], [])
        self.assertEqual(lc["e0_only_hallmarks"], [])
        self.assertEqual(lc["e0_only_hallmark_count"], 0)
        self.assertEqual(lc["single_repo_hallmarks"], [])
        self.assertEqual(lc["single_repo_hallmark_count"], 0)
        self.assertEqual(lc["e4_claimed_hallmarks"], [])
        self.assertEqual(lc["e4_claimed_hallmark_count"], 0)
        self.assertEqual(lc["thin_evidence_hallmark_count"], 5)
        self.assertEqual(
            lc["thin_evidence_hallmarks"],
            [
                "telomere_attrition",
                "epigenetic_alterations",
                "loss_of_proteostasis",
                "disabled_macroautophagy",
                "dysbiosis",
            ],
        )
        self.assertEqual(lc["unique_link_count"], 38)
        self.assertEqual(lc["owner_review_pending_link_count"], 33)
        self.assertEqual(lc["owner_reviewed_link_count"], 0)
        self.assertEqual(lc["owner_review_not_applicable_link_count"], 5)

        for hm in lc["hallmarks"]:
            self.assertGreaterEqual(hm["non_educational_repo_count"], 2, hm["hallmark"])
            self.assertEqual(
                sum(hm["owner_review_status_counts"].values()),
                len(hm["link_ids"]),
                hm["hallmark"],
            )

        lc_rows = list(csv.DictReader(io.StringIO(self.bundle["longevity-coverage.csv"].decode("utf-8"))))
        self.assertEqual([r["hallmark"] for r in lc_rows], self.scenario["hallmarks"])

    def test_synthetic_targeted_relief_least_displacement_and_hallmark_flags(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            self.deep_space_ledgers,
            tasks=[
                _task("s3-only", site_ids=["earth-subsurface"], skills=["instrument_operation"],
                      safety="S3_crew_judgement_only", hours="5"),
                _task("gap-inst", site_ids=["earth-subsurface"], skills=["instrument_operation"],
                      safety="S2_human_in_loop", hours="12"),
                _task("dual-maint", site_ids=["earth-subsurface"], skills=["machine_maintenance"],
                      safety="S2_human_in_loop", hours="6"),
            ],
            capabilities=[
                _cap("hum", performer_class="humanoid",
                     skills=["machine_maintenance"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="10"),
                _cap("fab", performer_class="fabrication_bay",
                     skills=["machine_maintenance"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="12"),
                _cap("crew", performer_class="crew",
                     skills=["instrument_operation", "machine_maintenance"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="30"),
            ],
            longevity_links=[
                _link("e0-only", hallmarks=["telomere_attrition"], approach="pharmacological",
                      evidence_level="literature_evidence_only", evidence_depth="E0_hypothesis_or_slogan",
                      owner_review_status="pending"),
                _link("e4-one", hallmarks=["dysbiosis"], approach="pharmacological",
                      evidence_level="literature_evidence_only", evidence_depth="E4_human_or_lifespan",
                      owner_review_status="reviewed_with_claim_limits"),
            ],
        )
        # In baseline: fab (12) > hum (10), so dual-maint (6) goes to fab; gap-inst (12) + s3-only (5) go to crew (17).
        self.assertEqual(report["totals"]["crew_hours"], "17")
        # In same_fleet: gap-inst takes 10 from hum (saturating earth-subsurface!) + 2 crew overflow; dual-maint stays fab.
        cf = report["counterfactual_cap_inc_simulation"]
        self.assertEqual(cf["targeted_vs_full_relief_comparison"]["targeted_relief_sites"], ["earth-subsurface"])
        # In targeted relief: earth-subsurface gets +42 (hum cap = 52); gap-inst takes 12 -> hum rem 40 > fab rem 12 -> dual-maint shifts fab->hum!
        self.assertEqual(cf["cross_class_displacement"]["targeted_relief_vs_baseline"]["fabrication_bay_to_humanoid_hours"], "6")
        # Least-displacement check retains fab on dual-maint with identical 12 crew hours freed!
        lds = cf["least_displacement_sensitivity"]["retain_baseline_non_humanoid"]
        self.assertTrue(lds["identical_portfolio_crew_hours_freed_all_scenarios"])
        self.assertTrue(lds["identical_per_site_crew_hours_all_scenarios"])
        targ_lds = next(r for r in lds["scenarios"] if r["scenario_name"] == "post_cap_inc_targeted_fleet_relief")
        self.assertEqual(targ_lds["baseline_non_humanoid_to_humanoid_displaced_hours"], "0")
        self.assertEqual(targ_lds["fabrication_bay_allocated_hours"], "6")

        # Hallmark audit flags E0-only, single-repo, E4, and owner review counts accurately.
        lc = report["longevity_coverage"]
        self.assertEqual(lc["e0_only_hallmarks"], ["telomere_attrition"])
        self.assertEqual(lc["single_repo_hallmarks"], ["telomere_attrition", "dysbiosis"])
        self.assertEqual(lc["e4_claimed_hallmarks"], ["dysbiosis"])
        self.assertEqual(lc["owner_review_pending_link_count"], 1)
        self.assertEqual(lc["owner_reviewed_link_count"], 1)

    def test_fail_closed_missing_duplicate_or_retired_contribution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "contribs"
            shutil.copytree(CONTRIBUTIONS_DIR, cdir)

            shutil.copy(cdir / "regen-workbench.json", cdir / "regen-workbench-dup.json")
            with self.assertRaises(contract.OperationsError) as ctx:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("duplicate contribution", str(ctx.exception))
            (cdir / "regen-workbench-dup.json").unlink()

            (cdir / "anagen.json").unlink()
            with self.assertRaises(contract.OperationsError) as ctx2:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("missing contribution", str(ctx2.exception))

            bad_obj = json.loads((CONTRIBUTIONS_DIR / "anagen.json").read_text(encoding="utf-8"))
            bad_obj["dependencies"].append({"on_repo": "organoid-phenotyping", "reason": "retired"})
            (cdir / "anagen.json").write_text(json.dumps(bad_obj), encoding="utf-8")
            with self.assertRaises(contract.OperationsError) as ctx3:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("retired settlement-004 repo", str(ctx3.exception))

    def test_cli_allocate_check_drift_and_symlink_guard(self) -> None:
        script = str(REPO_ROOT / "settlement_005_allocator.py")

        res_chk = subprocess.run(
            [sys.executable, "-B", script, "check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_chk.returncode, 0, res_chk.stderr)
        self.assertIn("OK:", res_chk.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "alloc-out"
            res_alloc = subprocess.run(
                [
                    sys.executable, "-B", script, "allocate",
                    "--scenario", str(SCENARIO_PATH),
                    "--contributions", str(CONTRIBUTIONS_DIR),
                    "--base-balance", str(BASE_BALANCE_PATH),
                    "--deep-space-ledgers", str(DEEP_SPACE_LEDGERS_PATH),
                    "--out-dir", str(out_dir),
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_alloc.returncode, 0, res_alloc.stderr)
            for filename in alloc.ALLOCATION_FILENAMES:
                self.assertEqual(
                    (out_dir / filename).read_bytes(),
                    (ALLOCATION_DIR / filename).read_bytes(),
                    filename,
                )

            (out_dir / "energy-thermal-overlay.csv").write_text("tampered\n", encoding="utf-8")
            res_drift = subprocess.run(
                [sys.executable, "-B", script, "check", "--out-dir", str(out_dir)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_drift.returncode, 2)
            self.assertIn("DRIFT:", res_drift.stderr)

            real_dir = Path(tmp) / "real"
            real_dir.mkdir()
            sym_dir = Path(tmp) / "sym"
            sym_dir.symlink_to(real_dir)
            res_sym = subprocess.run(
                [sys.executable, "-B", script, "allocate", "--out-dir", str(sym_dir)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_sym.returncode, 2)
            self.assertIn("symlink", res_sym.stderr)


if __name__ == "__main__":
    unittest.main()
