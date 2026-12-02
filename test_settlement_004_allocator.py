"""Tests for the Phase 3 settlement-004 Operations, Longevity & Counterfactual CAP-INC allocator."""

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

import settlement_004_allocator as alloc
import settlement_004_contract as contract

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-004" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-004" / "contributions"
ALLOCATION_DIR = REPO_ROOT / "examples" / "settlement-004" / "allocation"

PINNED_SETTLEMENT_004_CONTRACT_PY_SHA256 = (
    "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47"
)
PINNED_SETTLEMENT_OPERATIONS_PY_SHA256 = (
    "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402"
)

PINNED_CONTRIBS: dict[str, tuple[int, str]] = {
    "aerial-workload-study.json": (7812, "e004e9b1691886388ec6041529b1477431f138e0c19027dd83bf147490d27205"),
    "anagen.json": (7811, "feedf2f83e5928c289a38483073a642e2f0f7fae42bf0f50755a47dcf6128908"),
    "artificial-womb-models.json": (8107, "0bd1c3d5035e1d9761a36d460bc6471621a3b5f7c22417a46205e53de0aaf23e"),
    "base-editing-evidence.json": (11769, "0c978c5ea1575866e683022de519765669dea40af1436b5ea63f7e211610cf1a"),
    "bioprinting-workbench.json": (8418, "76a7f0e6177c09dc2836f7e80bd625c30d96d904169a1e1099d46e72603484a2"),
    "follow-me-drone-agent.json": (9672, "18ecdceb6123abafb6983dd011bffd5d9489493cf415aa69a64494c7804e9990"),
    "geroscience-compound-atlas.json": (19162, "e2b79f75d7e30cc2957db683ac577539276295a9bb07de46c369611e49e7b2d7"),
    "habitat-resource-sandbox.json": (17412, "f7f2ca009ce5b40fb945f9140586f6932a82c01a203154b07a0c4e5e03a9e50b"),
    "humanoid-robotics.json": (16473, "c243654677ad27f87a828e32302cdc852876332722f772db21de208bae757629"),
    "iris-color-without-contacts.json": (7989, "55ff573dda7ce447ad8b4df6c32bd8ce18d7f246a3b2792b159dbbacaa12e9de"),
    "open-construction-equipment.json": (11571, "44e4be47af7af404096d5ab482e88a8923afd36e6df74f9d6af064a2d1d18388"),
    "open-perfusion-rig.json": (9265, "a50b03113959c6033e813b6f4c171716190829548a0f278ee26f8c3a8d589580"),
    "organoid-oxygen-lab.json": (9350, "3147d836a0aef432347e1a23a6fd1fa7e875bb5560171696b8260488e21d0b86"),
    "organoid-phenotyping.json": (12791, "62a76184b31ba1552f7a9b09fca99365114577cd5f29a495c0cb818317b7790b"),
    "regen-benchmark-kit.json": (6399, "8d6a4569e6ba2920aae448b6cbd07e8c84f9631263a8b33e09bd08d21ec0b65a"),
    "regen-workbench.json": (15269, "d3c716580c395eec6f7feabb4fe6b568e0f4b36175f162269b2c322bf72e3d5a"),
    "rural-florida-agriculture.json": (15594, "09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872"),
    "senescence-module-score.json": (9854, "7d3cf133718dfc19dda35f8263be750958628f06ab9c3105079653fe4c693a24"),
    "senolytic-likeness-screen.json": (6702, "1d221852f696529d7c8e3921076be5a00437751c6ef661a691899627f6306139"),
    "uniStemCourseSimulators.json": (10116, "2fb21dc796a04ffe78b50da8c63ca770abf2381afa55572b5640c5d85217050a"),
}

PINNED_ALLOCATION: dict[str, tuple[int, str]] = {
    "allocation.json": (475173, "2ac77b6595e4fc3edaa0bf9a10736ccd14cf9977479bf31e48377c2fe329f90f"),
    "allocation.md": (16356, "e17fe4fc691127dc51a6b0f32a1f698d7c0e10d88adcd2eb72afb9befc87dd2d"),
    "counterfactual-cap-inc.csv": (6279, "dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776"),
    "humanoid-gaps.csv": (3226, "defe90eb3ca043705a3e7e70615d07c49797d7683213d4c200d59b37da5a3624"),
    "longevity-coverage.csv": (13876, "50fe6c5a7379c5803c39717cc62bdc82ba320baa7fa91c711a2320b43b892a86"),
    "site-summary.csv": (1432, "14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2"),
    "task-assignments.csv": (88578, "43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e"),
}


def _make_synthetic_bundle(
    scenario: dict[str, object],
    scenario_sha: str,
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
    errs = contract.validate_contribution(contrib_obj, synth_scenario, scenario_sha)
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
            sites_bal[sid] = {
                "resources": {
                    "robot_hours_per_day": {"net": ov.get("robot", 2.0)},
                    "crew_hours_per_day": {"net": ov.get("crew", 10.0)},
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
) -> dict[str, object]:
    return {
        "link_id": f"habitat-resource-sandbox:{slug}",
        "hallmarks": hallmarks,
        "approach": approach,
        "evidence_level": evidence_level,
        "evidence_depth": evidence_depth,
        "description": f"Synthetic link {slug}.",
        "source_ref": "air.py",
    }


class Settlement004AllocatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = contract.load_scenario(SCENARIO_PATH)
        cls.report, cls.bundle = alloc.run_allocation(
            SCENARIO_PATH, CONTRIBUTIONS_DIR, BASE_BALANCE_PATH
        )

    def test_contract_modules_remain_byte_identical(self) -> None:
        self.assertEqual(
            contract.sha256_file(REPO_ROOT / "settlement_004_contract.py"),
            PINNED_SETTLEMENT_004_CONTRACT_PY_SHA256,
        )
        self.assertEqual(
            contract.sha256_file(REPO_ROOT / "settlement_operations.py"),
            PINNED_SETTLEMENT_OPERATIONS_PY_SHA256,
        )

    def test_all_20_contributions_pinned_and_valid(self) -> None:
        found = sorted(p.name for p in CONTRIBUTIONS_DIR.glob("*.json"))
        self.assertEqual(found, sorted(PINNED_CONTRIBS.keys()))
        self.assertEqual(len(found), 20)
        for filename, (exp_bytes, exp_sha) in PINNED_CONTRIBS.items():
            path = CONTRIBUTIONS_DIR / filename
            raw = path.read_bytes()
            self.assertEqual(len(raw), exp_bytes, filename)
            self.assertEqual(contract.sha256_bytes(raw), exp_sha, filename)
            obj, _ = contract.load_strict_json(path)
            self.assertEqual(
                contract.validate_contribution(obj, self.scenario, self.scenario_sha),
                [],
                filename,
            )

    def test_all_7_allocation_outputs_pinned_lf_and_byte_equal_on_reemit(self) -> None:
        self.assertEqual(sorted(PINNED_ALLOCATION.keys()), sorted(alloc.ALLOCATION_FILENAMES))
        self.assertEqual(len(alloc.ALLOCATION_FILENAMES), 7)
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

    def test_conservation_invariants_across_units_sites_caps_hallmarks_and_counterfactuals(self) -> None:
        report = self.report
        self.assertEqual(report["schema"], contract.ALLOCATION_SCHEMA)
        self.assertEqual(report["scenario_id"], "settlement-004")
        self.assertEqual(report["sustainability"], "not_assessed")
        self.assertFalse(report["physical_flight_ready"])
        self.assertFalse(report["habitability_assessed"])
        self.assertEqual(report["contribution_count"], 20)
        self.assertEqual(len(report["site_summaries"]), 9)
        self.assertEqual(report["totals"]["task_unit_count"], 341)

        # Every (task, site) unit conserves hours and never automates S3.
        by_site: dict[str, list[dict[str, object]]] = {}
        for unit in report["task_assignments"]:
            demand = Decimal(unit["demand_hours"])
            auto = Decimal(unit["automated_hours"])
            crew = Decimal(unit["crew_hours"])
            unalloc = Decimal(unit["unallocated_hours"])
            assign_sum = sum((Decimal(a["hours"]) for a in unit["assignments"]), Decimal(0))
            auto_sum = sum(
                (Decimal(a["hours"]) for a in unit["assignments"] if a["performer_class"] != "crew"),
                Decimal(0),
            )
            crew_sum = sum(
                (Decimal(a["hours"]) for a in unit["assignments"] if a["performer_class"] == "crew"),
                Decimal(0),
            )
            self.assertEqual(auto, auto_sum)
            self.assertEqual(crew, crew_sum)
            self.assertEqual(assign_sum + unalloc, demand)
            self.assertEqual(auto + crew + unalloc, demand)
            if unit["safety_class"] == "S3_crew_judgement_only":
                self.assertEqual(auto, Decimal(0))
                self.assertEqual(unit["eligible_automation_capability_ids"], [])
            by_site.setdefault(unit["site_id"], []).append(unit)

        # Every site summary conserves hours and matches task_assignments.
        tot_d = tot_a = tot_c = tot_u = Decimal(0)
        for s in report["site_summaries"]:
            d = Decimal(s["total_demand_hours"])
            a = Decimal(s["automated_hours"])
            c = Decimal(s["crew_hours"])
            u = Decimal(s["unallocated_hours"])
            self.assertEqual(a + c + u, d)
            cls_sum = sum((Decimal(v) for v in s["hours_by_performer_class"].values()), Decimal(0))
            self.assertEqual(cls_sum + u, d)
            self.assertEqual(Decimal(s["hours_by_performer_class"]["crew"]), c)
            units_for_site = by_site.get(s["site_id"], [])
            self.assertEqual(len(units_for_site), s["task_unit_count"])
            self.assertEqual(
                sum((Decimal(x["demand_hours"]) for x in units_for_site), Decimal(0)), d
            )
            tot_d += d
            tot_a += a
            tot_c += c
            tot_u += u

        self.assertEqual(Decimal(report["totals"]["total_demand_hours"]), tot_d)
        self.assertEqual(Decimal(report["totals"]["automated_hours"]), tot_a)
        self.assertEqual(Decimal(report["totals"]["crew_hours"]), tot_c)
        self.assertEqual(Decimal(report["totals"]["unallocated_hours"]), tot_u)
        self.assertEqual(tot_a + tot_c + tot_u, tot_d)

        # Every capability conserves initial == allocated + remaining and remaining >= 0.
        for cap_u in report["capability_utilization"]:
            init_h = Decimal(cap_u["initial_hours_per_week"])
            used_h = Decimal(cap_u["allocated_hours_per_week"])
            rem_h = Decimal(cap_u["remaining_hours_per_week"])
            self.assertGreaterEqual(rem_h, Decimal(0))
            self.assertGreaterEqual(used_h, Decimal(0))
            self.assertEqual(used_h + rem_h, init_h)

        # Every hallmark conserves lab == automated + crew + unallocated and depth counts sum to links.
        lc = report["longevity_coverage"]
        self.assertEqual(
            Decimal(lc["unique_longevity_automated_hours_per_week"])
            + Decimal(lc["unique_longevity_crew_hours_per_week"])
            + Decimal(lc["unique_longevity_unallocated_hours_per_week"]),
            Decimal(lc["unique_longevity_task_hours_per_week"]),
        )
        for hm in lc["hallmarks"]:
            lab = Decimal(hm["lab_hours_per_week"])
            auto = Decimal(hm["automated_hours_per_week"])
            crew = Decimal(hm["crew_hours_per_week"])
            unalloc = Decimal(hm["unallocated_hours_per_week"])
            self.assertEqual(auto + crew + unalloc, lab)
            self.assertEqual(sum(hm["evidence_depth_counts"].values()), len(hm["link_ids"]))
            self.assertEqual(
                sum(
                    cnt
                    for grade, cnt in hm["evidence_depth_counts"].items()
                    if grade != "curriculum_only"
                ),
                hm["non_educational_link_count"],
            )

        # Every counterfactual scenario conserves demand == auto + crew + unalloc per site & portfolio.
        for sc in report["counterfactual_cap_inc_simulation"]["scenarios"]:
            p = sc["portfolio"]
            self.assertEqual(
                Decimal(p["automated_hours"]) + Decimal(p["crew_hours"]) + Decimal(p["unallocated_hours"]),
                Decimal(p["total_demand_hours"]),
            )
            self.assertEqual(
                Decimal(p["humanoid_allocated_hours"]) + Decimal(p["humanoid_remaining_hours"]),
                Decimal(p["humanoid_capacity_hours"]),
            )
            for s in sc["sites"]:
                self.assertEqual(
                    Decimal(s["automated_hours"]) + Decimal(s["crew_hours"]) + Decimal(s["unallocated_hours"]),
                    Decimal(s["total_demand_hours"]),
                )
                self.assertEqual(
                    Decimal(s["humanoid_allocated_hours"]) + Decimal(s["humanoid_remaining_hours"]),
                    Decimal(s["humanoid_capacity_hours"]),
                )

    def test_real_dataset_deep_space_ship_crosscheck_gaps_longevity_and_csvs(self) -> None:
        # deep-space-ship is unlocked (comparative_transit_ledger) with non-zero allocation.
        ss_by_id = {s["site_id"]: s for s in self.report["site_summaries"]}
        ship = ss_by_id["deep-space-ship"]
        self.assertEqual(ship["tier"], "comparative_transit_ledger")
        self.assertEqual(ship["task_unit_count"], 36)
        self.assertEqual(ship["total_demand_hours"], "68.02")
        self.assertEqual(ship["automated_hours"], "36.52")
        self.assertEqual(ship["crew_hours"], "31.5")
        self.assertEqual(ship["unallocated_hours"], "0")
        self.assertGreater(Decimal(ship["automated_hours"]), Decimal(0))

        # Crosscheck highlights earth-subsurface and orbital-station; no_baseline for rural-florida & ship.
        cc = {c["site_id"]: c for c in self.report["settlement_002_crosscheck"]}
        self.assertEqual(cc["earth-subsurface"]["status"], "exceeds_settlement_002_surplus")
        self.assertTrue(cc["earth-subsurface"]["humanoid_exceeds_settlement_002_surplus"])
        self.assertFalse(cc["earth-subsurface"]["crew_exceeds_settlement_002_surplus"])
        self.assertEqual(cc["orbital-station"]["status"], "exceeds_settlement_002_surplus")
        self.assertTrue(cc["orbital-station"]["humanoid_exceeds_settlement_002_surplus"])
        for sid in ("moon-subsurface", "mars-subsurface", "earth-underwater", "satellite-platform", "sky-island"):
            self.assertEqual(cc[sid]["status"], "within_settlement_002_surplus")
        for sid in ("earth-surface-rural-florida", "deep-space-ship"):
            self.assertEqual(cc[sid]["status"], "no_baseline")
            self.assertIsNone(cc[sid]["baseline_robot_surplus_hours_per_week"])

        # Mars drone 0-hour placeholder must not be counted as active automation.
        mars_units = [u for u in self.report["task_assignments"] if u["site_id"] == "mars-subsurface"]
        for u in mars_units:
            self.assertNotIn("follow-me-drone-agent:drone-mars-subsurface", u["eligible_automation_capability_ids"])

        # Humanoid skill gaps: both non-disjoint sum and unique <= S2 ceiling.
        hsg = self.report["humanoid_skill_gaps"]
        self.assertEqual(hsg["unique_s2_and_below_crew_and_unallocated_hours_per_week"], "345.1875")
        self.assertEqual(hsg["non_disjoint_gap_sum_hours_per_week"], "392.1875")
        self.assertEqual(
            [(g["rank"], g["skill_id"], g["crew_and_unallocated_hours_per_week"]) for g in hsg["ranked_gaps"]],
            [
                (1, "instrument_operation", "156.1875"),
                (2, "liquid_handling", "89"),
                (3, "planting_harvesting", "61"),
                (4, "data_review_evidence", "35"),
                (5, "irrigation_maintenance", "30"),
                (6, "sterile_technique", "21"),
            ],
        )

        # Longevity coverage: 12/12 research-covered, 0 E4 claims, 7 thin-evidence hallmarks.
        lc = self.report["longevity_coverage"]
        self.assertEqual(lc["hallmarks_citation"], self.scenario["hallmarks_citation"])
        self.assertEqual(lc["covered_hallmark_count"], 12)
        self.assertEqual(lc["research_covered_hallmark_count"], 12)
        self.assertEqual(lc["uncovered_hallmarks"], [])
        self.assertEqual(lc["research_uncovered_hallmarks"], [])
        self.assertEqual(lc["e4_claimed_hallmarks"], [])
        self.assertEqual(
            lc["thin_evidence_hallmarks"],
            [
                "telomere_attrition",
                "epigenetic_alterations",
                "loss_of_proteostasis",
                "disabled_macroautophagy",
                "deregulated_nutrient_sensing",
                "chronic_inflammation",
                "dysbiosis",
            ],
        )
        self.assertEqual(lc["thin_evidence_hallmark_count"], 7)

        # CSV row counts and canonical ordering across all 5 CSV outputs.
        ta_rows = list(csv.DictReader(io.StringIO(self.bundle["task-assignments.csv"].decode("utf-8"))))
        self.assertEqual(len(ta_rows), 341)
        self.assertEqual(
            [(r["site_id"], r["task_id"]) for r in ta_rows],
            sorted((r["site_id"], r["task_id"]) for r in ta_rows),
        )
        ss_rows = list(csv.DictReader(io.StringIO(self.bundle["site-summary.csv"].decode("utf-8"))))
        self.assertEqual([r["site_id"] for r in ss_rows], [s["site_id"] for s in self.scenario["sites"]])
        hg_rows = list(csv.DictReader(io.StringIO(self.bundle["humanoid-gaps.csv"].decode("utf-8"))))
        self.assertEqual([int(r["rank"]) for r in hg_rows], list(range(1, len(hsg["ranked_gaps"]) + 1)))
        lc_rows = list(csv.DictReader(io.StringIO(self.bundle["longevity-coverage.csv"].decode("utf-8"))))
        self.assertEqual([r["hallmark"] for r in lc_rows], self.scenario["hallmarks"])
        cf_rows = list(csv.DictReader(io.StringIO(self.bundle["counterfactual-cap-inc.csv"].decode("utf-8"))))
        self.assertEqual(len(cf_rows), 30)  # 3 scenarios * (9 sites + PORTFOLIO_TOTAL)

    def test_counterfactual_cap_inc_boundary_flags_saturation_and_monotonicity(self) -> None:
        cf = self.report["counterfactual_cap_inc_simulation"]
        self.assertTrue(cf["counterfactual_simulation_only"])
        self.assertEqual(cf["readiness"], "R0")
        self.assertFalse(cf["physical_operation_authorized"])
        self.assertFalse(cf["sterile_fluid_path"])
        self.assertEqual(cf["gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(
            cf["cap_inc_04_triage_task_ids"],
            [
                "organoid-phenotyping:mask-qc-provenance-audit-earth-subsurface",
                "organoid-phenotyping:mask-qc-provenance-audit-limited-envelope",
            ],
        )

        sc_names = [s["scenario_name"] for s in cf["scenarios"]]
        self.assertEqual(
            sc_names,
            ["baseline_r0", "post_cap_inc_same_fleet", "post_cap_inc_with_fleet_relief"],
        )
        base, same, relief = cf["scenarios"]

        # Portfolio monotonicity: baseline <= post_cap_inc_same_fleet <= post_cap_inc_with_fleet_relief.
        for key in (
            "automated_hours",
            "automation_fraction",
            "crew_hours_freed_vs_baseline",
            "unique_longevity_automated_hours",
            "unique_longevity_automation_fraction",
        ):
            v0 = Decimal(base["portfolio"][key])
            v1 = Decimal(same["portfolio"][key])
            v2 = Decimal(relief["portfolio"][key])
            self.assertLessEqual(v0, v1, f"portfolio {key} base > same")
            self.assertLessEqual(v1, v2, f"portfolio {key} same > relief")
        self.assertGreater(Decimal(same["portfolio"]["automated_hours"]), Decimal(base["portfolio"]["automated_hours"]))
        self.assertGreater(Decimal(relief["portfolio"]["automated_hours"]), Decimal(same["portfolio"]["automated_hours"]))

        # Per-site monotonicity + saturation diagnosis.
        b_sites = {s["site_id"]: s for s in base["sites"]}
        s_sites = {s["site_id"]: s for s in same["sites"]}
        r_sites = {s["site_id"]: s for s in relief["sites"]}
        for sid in b_sites:
            self.assertLessEqual(Decimal(b_sites[sid]["automated_hours"]), Decimal(s_sites[sid]["automated_hours"]), sid)
            self.assertLessEqual(Decimal(s_sites[sid]["automated_hours"]), Decimal(r_sites[sid]["automated_hours"]), sid)
            self.assertLessEqual(Decimal(b_sites[sid]["automation_fraction"]), Decimal(s_sites[sid]["automation_fraction"]), sid)
            self.assertLessEqual(Decimal(s_sites[sid]["automation_fraction"]), Decimal(r_sites[sid]["automation_fraction"]), sid)

        # Six crewed habitat sites saturate under post_cap_inc_same_fleet; fleet relief unsaturates 5 of 6.
        for sid in (
            "earth-subsurface", "moon-subsurface", "mars-subsurface",
            "earth-underwater", "sky-island",
        ):
            self.assertTrue(s_sites[sid]["humanoid_saturated"], sid)
            self.assertFalse(r_sites[sid]["humanoid_saturated"], sid)
        self.assertTrue(s_sites["orbital-station"]["humanoid_saturated"])
        self.assertTrue(r_sites["orbital-station"]["humanoid_saturated"])

        # satellite-platform is untouched by CAP-INC skills and fleet relief.
        self.assertEqual(b_sites["satellite-platform"]["humanoid_capacity_hours"], "7")
        self.assertEqual(s_sites["satellite-platform"]["humanoid_capacity_hours"], "7")
        self.assertEqual(r_sites["satellite-platform"]["humanoid_capacity_hours"], "7")
        self.assertEqual(r_sites["satellite-platform"]["crew_hours_freed_vs_baseline"], "0")

    def test_rule_s3_never_automated_and_software_agent_restrictions(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                _task("s3-judgement", site_ids=["earth-subsurface"], skills=["instrument_operation"],
                      safety="S3_crew_judgement_only", hours="5"),
                _task("s0-data", site_ids=["earth-subsurface"],
                      skills=["data_review_evidence", "scheduling_planning"],
                      safety="S0_software_only", hours="3"),
                _task("s1-data", site_ids=["earth-subsurface"],
                      skills=["data_review_evidence"],
                      safety="S1_supervised_low_risk", hours="4"),
                _task("s0-instrument", site_ids=["earth-subsurface"],
                      skills=["instrument_operation"],
                      safety="S0_software_only", hours="2"),
            ],
            capabilities=[
                _cap("overclaiming-humanoid", performer_class="humanoid",
                     skills=["instrument_operation"], site_ids=["earth-subsurface"],
                     max_safety="S3_crew_judgement_only", hours="40"),
                _cap("broad-sw", performer_class="software_agent",
                     skills=["data_review_evidence", "scheduling_planning", "instrument_operation"],
                     site_ids=["earth-subsurface"], max_safety="S2_human_in_loop", hours="40",
                     readiness="software"),
                _cap("crew", performer_class="crew",
                     skills=["data_review_evidence", "scheduling_planning", "instrument_operation"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="20"),
            ],
        )
        by_tid = {u["task_id"]: u for u in report["task_assignments"]}
        self.assertEqual(by_tid["habitat-resource-sandbox:s3-judgement"]["automated_hours"], "0")
        self.assertEqual(by_tid["habitat-resource-sandbox:s3-judgement"]["crew_hours"], "5")
        self.assertEqual(by_tid["habitat-resource-sandbox:s0-data"]["automated_hours"], "3")
        self.assertEqual(by_tid["habitat-resource-sandbox:s1-data"]["automated_hours"], "0")
        self.assertEqual(by_tid["habitat-resource-sandbox:s1-data"]["crew_hours"], "4")
        # s0-instrument is NOT automated by software_agent, IS automated by humanoid with instrument_operation!
        self.assertEqual(by_tid["habitat-resource-sandbox:s0-instrument"]["automated_hours"], "2")
        self.assertEqual(
            by_tid["habitat-resource-sandbox:s0-instrument"]["eligible_automation_capability_ids"],
            ["habitat-resource-sandbox:overclaiming-humanoid"],
        )

    def test_rule_ordering_greedy_tiebreakers_overflow_and_multisite_relief(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                _task("z-constrained-s1", site_ids=["earth-subsurface"],
                      skills=["fine_manipulation_bench"], safety="S1_supervised_low_risk", hours="6"),
                _task("a-flex-s2", site_ids=["earth-subsurface"],
                      skills=["machine_maintenance"], safety="S2_human_in_loop", hours="5"),
                _task("b-flex-s1", site_ids=["earth-subsurface"],
                      skills=["machine_maintenance"], safety="S1_supervised_low_risk", hours="9"),
                _task("c-gap-inst", site_ids=["earth-subsurface", "satellite-platform"],
                      skills=["instrument_operation"], safety="S2_human_in_loop", hours="4"),
            ],
            capabilities=[
                _cap("zero-placeholder", performer_class="drone",
                     skills=["fine_manipulation_bench"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="0"),
                _cap("cap-a-humanoid", performer_class="humanoid",
                     skills=["fine_manipulation_bench", "machine_maintenance"],
                     site_ids=["earth-subsurface", "satellite-platform"],
                     max_safety="S2_human_in_loop", hours="10"),
                _cap("cap-b-fab", performer_class="fabrication_bay",
                     skills=["machine_maintenance"],
                     site_ids=["earth-subsurface"], max_safety="S2_human_in_loop", hours="10"),
                _cap("crew", performer_class="crew",
                     skills=["fine_manipulation_bench", "machine_maintenance", "instrument_operation"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="5"),
            ],
        )
        by_key = {(u["site_id"], u["task_id"]): u for u in report["task_assignments"]}
        # c-gap-inst has 0 eligible auto at both sites -> runs first (#1 earth-subsurface, #2 satellite-platform).
        # At earth-subsurface, crew takes 4 (leaving 1 crew); at satellite-platform, no crew -> 4 unallocated!
        self.assertEqual(by_key[("earth-subsurface", "habitat-resource-sandbox:c-gap-inst")]["crew_hours"], "4")
        self.assertEqual(by_key[("satellite-platform", "habitat-resource-sandbox:c-gap-inst")]["unallocated_hours"], "4")
        # z-constrained-s1 (1 auto cap: cap-a-humanoid) takes 6 -> leaves 4 on cap-a-humanoid vs 10 on cap-b-fab.
        # a-flex-s2 (2 auto caps, S2) picks cap-b-fab (10 > 4) -> takes 5 (leaves 5).
        # b-flex-s1 (demand 9) takes 5 from cap-b-fab + 4 from cap-a-humanoid -> 9 automated, 0 crew!
        self.assertEqual(by_key[("earth-subsurface", "habitat-resource-sandbox:b-flex-s1")]["automated_hours"], "9")
        self.assertEqual(
            by_key[("earth-subsurface", "habitat-resource-sandbox:b-flex-s1")]["assignments"],
            [
                {"capability_id": "habitat-resource-sandbox:cap-b-fab", "performer_class": "fabrication_bay", "hours": "5"},
                {"capability_id": "habitat-resource-sandbox:cap-a-humanoid", "performer_class": "humanoid", "hours": "4"},
            ],
        )
        # In counterfactual post_cap_inc_with_fleet_relief, multi-site cap-a-humanoid splits cleanly:
        # earth-subsurface gets instrument_operation + 42 h/wk relief (cap=52), automating c-gap-inst;
        # satellite-platform stays excluded (no instrument_operation, cap=10, still 4 unallocated)!
        cf_rel = {
            s["site_id"]: s
            for s in report["counterfactual_cap_inc_simulation"]["scenarios"][2]["sites"]
        }
        self.assertEqual(cf_rel["earth-subsurface"]["humanoid_capacity_hours"], "52")
        self.assertEqual(cf_rel["earth-subsurface"]["crew_hours"], "0")
        self.assertEqual(cf_rel["satellite-platform"]["humanoid_capacity_hours"], "10")
        self.assertEqual(cf_rel["satellite-platform"]["unallocated_hours"], "4")

    def test_synthetic_longevity_evidence_depth_thin_flags_and_gap_sums(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                _task("t-multi-gap", site_ids=["earth-subsurface"],
                      skills=["liquid_handling", "sterile_technique"],
                      safety="S2_human_in_loop", hours="4", hallmarks=["genomic_instability", "dysbiosis"]),
            ],
            capabilities=[
                _cap("hum", performer_class="humanoid",
                     skills=["manipulation_general"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="10"),
                _cap("crew", performer_class="crew",
                     skills=["manipulation_general", "liquid_handling", "sterile_technique"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="20"),
            ],
            longevity_links=[
                # genomic_instability: 3 non-ed links with E2 strongest -> NOT thin!
                _link("gi-1", hallmarks=["genomic_instability"], approach="gene_editing",
                      evidence_level="literature_evidence_only", evidence_depth="E2_target_engagement"),
                _link("gi-2", hallmarks=["genomic_instability"], approach="gene_editing",
                      evidence_level="literature_evidence_only", evidence_depth="E1_in_vitro_or_correlative"),
                _link("gi-3", hallmarks=["genomic_instability"], approach="in_vitro_models",
                      evidence_level="in_silico_model", evidence_depth="in_silico_or_synthetic_only"),
                # dysbiosis: curriculum_only -> covered, NOT research_covered, thin=True!
                _link("dys-curr", hallmarks=["dysbiosis"], approach="education_training",
                      evidence_level="literature_evidence_only", evidence_depth="curriculum_only"),
                # cellular_senescence: 3 links all E1 -> thin because highest_research_depth == E1!
                _link("cs-1", hallmarks=["cellular_senescence"], approach="in_vitro_models",
                      evidence_level="literature_evidence_only", evidence_depth="E1_in_vitro_or_correlative"),
                _link("cs-2", hallmarks=["cellular_senescence"], approach="in_vitro_models",
                      evidence_level="literature_evidence_only", evidence_depth="E1_in_vitro_or_correlative"),
                _link("cs-3", hallmarks=["cellular_senescence"], approach="in_vitro_models",
                      evidence_level="literature_evidence_only", evidence_depth="E1_in_vitro_or_correlative"),
                # mitochondrial_dysfunction: 1 link with E4 -> e4_claimed, still thin because count<=2!
                _link("md-e4", hallmarks=["mitochondrial_dysfunction"], approach="pharmacological",
                      evidence_level="literature_evidence_only", evidence_depth="E4_human_or_lifespan"),
            ],
        )
        # Gap non-disjoint sum = 8 (4 liquid + 4 sterile) vs unique <= S2 ceiling = 4.
        hsg = report["humanoid_skill_gaps"]
        self.assertEqual(hsg["unique_s2_and_below_crew_and_unallocated_hours_per_week"], "4")
        self.assertEqual(hsg["non_disjoint_gap_sum_hours_per_week"], "8")

        # Unique longevity task hours deduplicates multi-hallmark task (4 h/wk, not 8!).
        lc = report["longevity_coverage"]
        self.assertEqual(lc["unique_longevity_task_hours_per_week"], "4")
        self.assertEqual(lc["unique_longevity_s2_or_lower_crew_hours_per_week"], "4")
        self.assertEqual(lc["e4_claimed_hallmarks"], ["mitochondrial_dysfunction"])

        by_hm = {h["hallmark"]: h for h in lc["hallmarks"]}
        self.assertFalse(by_hm["genomic_instability"]["thin_evidence_flag"])
        self.assertEqual(by_hm["genomic_instability"]["thin_evidence_reason"], "none")
        self.assertEqual(by_hm["genomic_instability"]["highest_research_evidence_depth"], "E2_target_engagement")

        self.assertTrue(by_hm["dysbiosis"]["covered"])
        self.assertFalse(by_hm["dysbiosis"]["research_covered"])
        self.assertEqual(by_hm["dysbiosis"]["highest_evidence_depth"], "curriculum_only")
        self.assertIsNone(by_hm["dysbiosis"]["highest_research_evidence_depth"])
        self.assertTrue(by_hm["dysbiosis"]["thin_evidence_flag"])

        self.assertTrue(by_hm["cellular_senescence"]["thin_evidence_flag"])
        self.assertIn("E1_in_vitro_or_correlative", by_hm["cellular_senescence"]["thin_evidence_reason"])

        self.assertTrue(by_hm["mitochondrial_dysfunction"]["thin_evidence_flag"])
        self.assertIn("non_educational_link_count=1", by_hm["mitochondrial_dysfunction"]["thin_evidence_reason"])

        self.assertFalse(by_hm["telomere_attrition"]["covered"])
        self.assertIsNone(by_hm["telomere_attrition"]["highest_evidence_depth"])
        self.assertTrue(by_hm["telomere_attrition"]["thin_evidence_flag"])

    def test_fail_closed_missing_duplicate_or_invalid_contribution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "contribs"
            shutil.copytree(CONTRIBUTIONS_DIR, cdir)

            # Duplicate repo fails closed.
            shutil.copy(cdir / "regen-workbench.json", cdir / "regen-workbench-dup.json")
            with self.assertRaises(contract.OperationsError) as ctx:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("duplicate contribution", str(ctx.exception))
            (cdir / "regen-workbench-dup.json").unlink()

            # Missing repo fails closed.
            (cdir / "anagen.json").unlink()
            with self.assertRaises(contract.OperationsError) as ctx2:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("missing contribution", str(ctx2.exception))

            # Invalid contribution (corrupted scenario_sha256) fails closed.
            bad_obj = json.loads((CONTRIBUTIONS_DIR / "anagen.json").read_text(encoding="utf-8"))
            bad_obj["scenario_sha256"] = "0" * 64
            (cdir / "anagen.json").write_text(json.dumps(bad_obj), encoding="utf-8")
            with self.assertRaises(contract.OperationsError) as ctx3:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("invalid contribution", str(ctx3.exception))

    def test_cli_allocate_check_drift_and_symlink_guard(self) -> None:
        script = str(REPO_ROOT / "settlement_004_allocator.py")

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

            # Mutating one emitted file causes `check` to exit 2 with DRIFT.
            (out_dir / "counterfactual-cap-inc.csv").write_text("tampered\n", encoding="utf-8")
            res_drift = subprocess.run(
                [sys.executable, "-B", script, "check", "--out-dir", str(out_dir)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_drift.returncode, 2)
            self.assertIn("DRIFT:", res_drift.stderr)

            # Symlink guard refuses writing through a symlinked output dir.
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
