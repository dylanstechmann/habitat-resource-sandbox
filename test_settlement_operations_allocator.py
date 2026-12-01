"""Tests for the Phase 3 settlement-003 Operations & Longevity allocation engine."""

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

import settlement_operations as ops
import settlement_operations_allocator as alloc

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-003" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-003" / "contributions"
ALLOCATION_DIR = REPO_ROOT / "examples" / "settlement-003" / "allocation"

PINNED_SETTLEMENT_OPERATIONS_PY_SHA256 = (
    "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402"
)

PINNED_CONTRIBS: dict[str, tuple[int, str]] = {
    "aerial-workload-study.json": (5844, "46054e2c522d5de3b36be9dd0c79d4b57f05eaf1b03b0609a283d9344ff68fc0"),
    "artificial-womb-models.json": (6731, "bd0789fc37a422dac1783e5fe707923926c482c021d02cb4fe57c95dc6e215d3"),
    "base-editing-evidence.json": (9119, "a92c6685957d15353265ea84efbd674fe28ce186133e0ede4eaa1a808ed8ca1b"),
    "bioprinting-workbench.json": (6788, "7ec00e5b8aa71ea841ccf9a5a3af36826acfda330647cc3767c98521609d07e5"),
    "follow-me-drone-agent.json": (7969, "4a818ded9f6db438950284a670d7244085ab219e02f6138bdf63dc17ebf00d7b"),
    "habitat-resource-sandbox.json": (15406, "e1995eae0262c9ad4d633e68af816b200ccbd68abfb4661f55ba6e3eb1802ef1"),
    "humanoid-robotics.json": (14485, "6fa4d5221a02deea49f2bac3296798a40f910b4d008e919510c3b81d57607be3"),
    "iris-color-without-contacts.json": (7001, "ef29060149d37b6057fef7ae24476e7e5bf75918714b58c6ecaf504466a1cf27"),
    "open-construction-equipment.json": (8954, "b3a30ab65a4e02d1e13f657e3318bba80b70414e99f7babb560fb0f9188a59b1"),
    "open-perfusion-rig.json": (6908, "888ccad3aa57b1e874ad60c64c0dcbe1fedfb2aca8fded6799601d6e1f19937d"),
    "organoid-oxygen-lab.json": (6649, "6a180e2fd711f8f51c8062d542feb3c4fec97d26ca801c6bcebbf8bdcecddf11"),
    "organoid-phenotyping.json": (9255, "932dfd4bc62efc19ceb252f1e088567e9d4777a2daa6cd0d0eff8239276f32c6"),
    "regen-workbench.json": (11860, "0596b9df5a0b8b956a1df69338f9d971575ed88d21bbfcf03e80ad70a7921abe"),
    "rural-florida-agriculture.json": (12580, "060cced164d3326b0cce23c1f724e732efbc2a6c3afd5b0e9a3483e629b92ff2"),
    "uniStemCourseSimulators.json": (9187, "45aa85c60c5f7281ffbfd1263983908fead8e3ce83b19a7659e90adb164a888c"),
}

PINNED_ALLOCATION: dict[str, tuple[int, str]] = {
    "allocation.json": (292932, "03122bf6e83c49f1d98fe61b181196f859a70617f59e6a5668a1f9b4c1a41fac"),
    "allocation.md": (11338, "ea976f33866148f0cd6550c878f8899007e2d0191cb3f132850032cbf2839eaf"),
    "humanoid-gaps.csv": (2770, "da9fdaae2195b0ce57226c4e484b043a212aa7acfdc6830b1498e79aae0b6605"),
    "longevity-coverage.csv": (6740, "9fe88d28799b6beafa4523c1cc2beb9bda4c499903cb1129718a43ec384fce0e"),
    "site-summary.csv": (1371, "5d8506448738a1e22b480001dc7b0a85fac595ae87d881731caa9fc5fa060d74"),
    "task-assignments.csv": (58040, "0e73d982f5144aea876083c8b609c3e941a16a8ce5a08a9a8041407f1d7d1d12"),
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
    contrib_obj = ops.canonicalize_contribution({
        "schema": ops.CONTRIBUTION_SCHEMA,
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
    errs = ops.validate_contribution(contrib_obj, synth_scenario, scenario_sha)
    if errs:
        raise AssertionError(f"invalid synthetic contribution: {errs}")
    raw = ops.canonical_json_bytes(contrib_obj)
    contributions = [{
        "repo": "habitat-resource-sandbox",
        "zone_id": "life-support",
        "filename": "habitat-resource-sandbox.json",
        "bytes": len(raw),
        "sha256": ops.sha256_bytes(raw),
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


class SettlementOperationsAllocatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario, cls.scenario_sha = ops.load_scenario(SCENARIO_PATH)
        cls.report, cls.bundle = alloc.run_allocation(
            SCENARIO_PATH, CONTRIBUTIONS_DIR, BASE_BALANCE_PATH
        )

    def test_settlement_operations_py_remains_byte_identical(self) -> None:
        digest = ops.sha256_file(REPO_ROOT / "settlement_operations.py")
        self.assertEqual(digest, PINNED_SETTLEMENT_OPERATIONS_PY_SHA256)

    def test_all_15_contributions_pinned_and_valid(self) -> None:
        found = sorted(p.name for p in CONTRIBUTIONS_DIR.glob("*.json"))
        self.assertEqual(found, sorted(PINNED_CONTRIBS.keys()))
        self.assertEqual(len(found), 15)
        for filename, (exp_bytes, exp_sha) in PINNED_CONTRIBS.items():
            path = CONTRIBUTIONS_DIR / filename
            raw = path.read_bytes()
            self.assertEqual(len(raw), exp_bytes, filename)
            self.assertEqual(ops.sha256_bytes(raw), exp_sha, filename)
            obj, _ = ops.load_strict_json(path)
            self.assertEqual(
                ops.validate_contribution(obj, self.scenario, self.scenario_sha),
                [],
                filename,
            )

    def test_all_6_allocation_outputs_pinned_lf_and_byte_equal_on_reemit(self) -> None:
        self.assertEqual(sorted(PINNED_ALLOCATION.keys()), sorted(alloc.ALLOCATION_FILENAMES))
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            alloc.write_allocation_bundle(tmp_dir, self.bundle)
            for filename, (exp_bytes, exp_sha) in PINNED_ALLOCATION.items():
                committed = (ALLOCATION_DIR / filename).read_bytes()
                rebuilt = (tmp_dir / filename).read_bytes()
                self.assertEqual(rebuilt, committed, filename)
                self.assertEqual(len(committed), exp_bytes, filename)
                self.assertEqual(ops.sha256_bytes(committed), exp_sha, filename)
                self.assertEqual(committed.count(b"\r"), 0, f"CR found in {filename}")
                self.assertTrue(committed.endswith(b"\n"), f"missing trailing LF in {filename}")

    def test_conservation_invariants_across_every_unit_site_capability_and_hallmark(self) -> None:
        report = self.report
        self.assertEqual(report["schema"], ops.ALLOCATION_SCHEMA)
        self.assertEqual(report["sustainability"], "not_assessed")
        self.assertEqual(report["contribution_count"], 15)
        self.assertEqual(len(report["site_summaries"]), 9)
        self.assertEqual(report["totals"]["task_unit_count"], 235)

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

        # Every hallmark conserves lab == automated + crew + unallocated.
        for hm in report["longevity_coverage"]["hallmarks"]:
            lab = Decimal(hm["lab_hours_per_week"])
            auto = Decimal(hm["automated_hours_per_week"])
            crew = Decimal(hm["crew_hours_per_week"])
            unalloc = Decimal(hm["unallocated_hours_per_week"])
            self.assertEqual(auto + crew + unalloc, lab)

    def test_real_dataset_crosscheck_gaps_longevity_and_csv_ordering(self) -> None:
        # Crosscheck highlights earth-subsurface and orbital-station robot surplus exceedance.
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

        # Humanoid skill gaps ranking.
        gaps = self.report["humanoid_skill_gaps"]["ranked_gaps"]
        self.assertEqual(
            [(g["rank"], g["skill_id"], g["crew_and_unallocated_hours_per_week"]) for g in gaps],
            [
                (1, "instrument_operation", "152.1875"),
                (2, "liquid_handling", "81"),
                (3, "planting_harvesting", "58"),
                (4, "data_review_evidence", "35"),
                (5, "irrigation_maintenance", "28"),
                (6, "sterile_technique", "21"),
            ],
        )

        # Longevity coverage & uncovered hallmarks.
        lc = self.report["longevity_coverage"]
        self.assertEqual(lc["hallmarks_citation"], self.scenario["hallmarks_citation"])
        self.assertEqual(lc["uncovered_hallmarks"], ["dysbiosis"])
        self.assertEqual(
            lc["research_uncovered_hallmarks"],
            [
                "telomere_attrition",
                "loss_of_proteostasis",
                "disabled_macroautophagy",
                "chronic_inflammation",
                "dysbiosis",
            ],
        )

        # CSV row counts and ordering.
        ta_rows = list(csv.DictReader(io.StringIO(self.bundle["task-assignments.csv"].decode("utf-8"))))
        self.assertEqual(len(ta_rows), 235)
        self.assertEqual(
            [(r["site_id"], r["task_id"]) for r in ta_rows],
            sorted((r["site_id"], r["task_id"]) for r in ta_rows),
        )
        ss_rows = list(csv.DictReader(io.StringIO(self.bundle["site-summary.csv"].decode("utf-8"))))
        self.assertEqual([r["site_id"] for r in ss_rows], [s["site_id"] for s in self.scenario["sites"]])
        hg_rows = list(csv.DictReader(io.StringIO(self.bundle["humanoid-gaps.csv"].decode("utf-8"))))
        self.assertEqual([int(r["rank"]) for r in hg_rows], list(range(1, len(gaps) + 1)))
        lc_rows = list(csv.DictReader(io.StringIO(self.bundle["longevity-coverage.csv"].decode("utf-8"))))
        self.assertEqual([r["hallmark"] for r in lc_rows], self.scenario["hallmarks"])

    def test_rule_s3_never_automated_even_with_s3_robot_cap(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                _task("s3-judgement", site_ids=["earth-subsurface"], skills=["instrument_operation"],
                      safety="S3_crew_judgement_only", hours="5"),
            ],
            capabilities=[
                _cap("overclaiming-humanoid", performer_class="humanoid",
                     skills=["instrument_operation"], site_ids=["earth-subsurface"],
                     max_safety="S3_crew_judgement_only", hours="40"),
                _cap("crew", performer_class="crew",
                     skills=["instrument_operation"], site_ids=["earth-subsurface"],
                     max_safety="S3_crew_judgement_only", hours="10"),
            ],
        )
        unit = report["task_assignments"][0]
        self.assertEqual(unit["eligible_automation_capability_ids"], [])
        self.assertEqual(unit["automated_hours"], "0")
        self.assertEqual(unit["crew_hours"], "5")
        self.assertEqual(unit["unallocated_hours"], "0")
        self.assertEqual(report["humanoid_skill_gaps"]["ranked_gaps"], [])

    def test_rule_software_agent_restricted_to_s0_and_allowed_skills(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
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
        self.assertEqual(by_tid["habitat-resource-sandbox:s0-data"]["automated_hours"], "3")
        self.assertEqual(by_tid["habitat-resource-sandbox:s1-data"]["automated_hours"], "0")
        self.assertEqual(by_tid["habitat-resource-sandbox:s1-data"]["crew_hours"], "4")
        self.assertEqual(by_tid["habitat-resource-sandbox:s0-instrument"]["automated_hours"], "0")
        self.assertEqual(by_tid["habitat-resource-sandbox:s0-instrument"]["crew_hours"], "2")

    def test_rule_ordering_zero_hour_exclusion_and_dynamic_greedy_tiebreakers(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                # 1 eligible cap (humanoid-a; zero-drone ignored): processed before 2-cap task!
                _task("z-constrained-s1", site_ids=["earth-subsurface"],
                      skills=["fine_manipulation_bench"], safety="S1_supervised_low_risk", hours="6"),
                # 2 eligible caps (humanoid-a and fab-b): processed after constrained task;
                # higher safety_rank (S2) goes before S1; ties break on task_id then site.
                _task("a-flex-s2", site_ids=["earth-subsurface"],
                      skills=["machine_maintenance"], safety="S2_human_in_loop", hours="5"),
                _task("b-flex-s1", site_ids=["earth-subsurface"],
                      skills=["machine_maintenance"], safety="S1_supervised_low_risk", hours="7"),
            ],
            capabilities=[
                _cap("zero-placeholder", performer_class="drone",
                     skills=["fine_manipulation_bench"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="0"),
                _cap("cap-a-humanoid", performer_class="humanoid",
                     skills=["fine_manipulation_bench", "machine_maintenance"],
                     site_ids=["earth-subsurface"], max_safety="S2_human_in_loop", hours="10"),
                _cap("cap-b-fab", performer_class="fabrication_bay",
                     skills=["machine_maintenance"],
                     site_ids=["earth-subsurface"], max_safety="S2_human_in_loop", hours="10"),
                _cap("crew", performer_class="crew",
                     skills=["fine_manipulation_bench", "machine_maintenance"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="20"),
            ],
        )
        by_tid = {u["task_id"]: u for u in report["task_assignments"]}
        # Order: z-constrained-s1 (#1) -> a-flex-s2 (#2) -> b-flex-s1 (#3)
        self.assertEqual(by_tid["habitat-resource-sandbox:z-constrained-s1"]["processing_order"], 1)
        self.assertEqual(by_tid["habitat-resource-sandbox:a-flex-s2"]["processing_order"], 2)
        self.assertEqual(by_tid["habitat-resource-sandbox:b-flex-s1"]["processing_order"], 3)
        # z-constrained-s1 takes 6 from cap-a-humanoid (leaving 4 vs cap-b-fab 10).
        self.assertEqual(
            by_tid["habitat-resource-sandbox:z-constrained-s1"]["assignments"],
            [{"capability_id": "habitat-resource-sandbox:cap-a-humanoid", "performer_class": "humanoid", "hours": "6"}],
        )
        # a-flex-s2 picks cap-b-fab (rem 10 > 4), taking 5 (leaving cap-b-fab=5, cap-a-humanoid=4).
        self.assertEqual(
            by_tid["habitat-resource-sandbox:a-flex-s2"]["assignments"],
            [{"capability_id": "habitat-resource-sandbox:cap-b-fab", "performer_class": "fabrication_bay", "hours": "5"}],
        )
        # b-flex-s1 (demand 7) takes remaining 5 from cap-b-fab, then spills 2 into cap-a-humanoid!
        self.assertEqual(
            by_tid["habitat-resource-sandbox:b-flex-s1"]["assignments"],
            [
                {"capability_id": "habitat-resource-sandbox:cap-b-fab", "performer_class": "fabrication_bay", "hours": "5"},
                {"capability_id": "habitat-resource-sandbox:cap-a-humanoid", "performer_class": "humanoid", "hours": "2"},
            ],
        )

    def test_rule_crew_overflow_unallocated_skill_gaps_crosscheck_and_longevity(self) -> None:
        report = _make_synthetic_bundle(
            self.scenario,
            self.scenario_sha,
            tasks=[
                # Automation partial + crew partial + unallocated overflow (no missing humanoid skill).
                _task("t-overflow", site_ids=["earth-subsurface"],
                      skills=["manipulation_general"], safety="S1_supervised_low_risk", hours="10"),
                # Multi-skill S2 task missing 2 skills (liquid_handling + sterile_technique), longevity-linked.
                _task("t-multi-gap", site_ids=["earth-subsurface"],
                      skills=["manipulation_general", "liquid_handling", "sterile_technique"],
                      safety="S2_human_in_loop", hours="4", hallmarks=["dysbiosis"]),
            ],
            capabilities=[
                _cap("hum", performer_class="humanoid",
                     skills=["manipulation_general"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="3"),
                _cap("zero-hum", performer_class="humanoid",
                     skills=["liquid_handling"], site_ids=["earth-subsurface"],
                     max_safety="S2_human_in_loop", hours="0"),
                _cap("crew", performer_class="crew",
                     skills=["manipulation_general", "liquid_handling", "sterile_technique"],
                     site_ids=["earth-subsurface"], max_safety="S3_crew_judgement_only", hours="8"),
            ],
            longevity_links=[
                {
                    "link_id": "habitat-resource-sandbox:edu-link",
                    "hallmarks": ["dysbiosis"],
                    "approach": "education_training",
                    "evidence_level": "literature_evidence_only",
                    "description": "Education-only link.",
                    "source_ref": "air.py",
                },
                {
                    "link_id": "habitat-resource-sandbox:res-link",
                    "hallmarks": ["mitochondrial_dysfunction"],
                    "approach": "in_vitro_models",
                    "evidence_level": "in_silico_model",
                    "description": "Research link.",
                    "source_ref": "air.py",
                },
            ],
            base_balance_override={"earth-subsurface": {"robot": 0.5, "crew": 1.0}},
        )
        by_tid = {u["task_id"]: u for u in report["task_assignments"]}
        # t-multi-gap has 0 eligible auto -> runs #1, consumes 4 crew (crew rem=4).
        # t-overflow has 1 eligible auto -> runs #2, takes 3 hum + 4 crew + 3 unallocated!
        self.assertEqual(by_tid["habitat-resource-sandbox:t-multi-gap"]["crew_hours"], "4")
        self.assertEqual(by_tid["habitat-resource-sandbox:t-overflow"]["automated_hours"], "3")
        self.assertEqual(by_tid["habitat-resource-sandbox:t-overflow"]["crew_hours"], "4")
        self.assertEqual(by_tid["habitat-resource-sandbox:t-overflow"]["unallocated_hours"], "3")

        # Skill gaps: zero-hum does NOT hide liquid_handling; t-overflow has no missing humanoid skill.
        gaps = report["humanoid_skill_gaps"]["ranked_gaps"]
        self.assertEqual(
            [(g["rank"], g["skill_id"], g["crew_and_unallocated_hours_per_week"], g["longevity_linked_task_count"]) for g in gaps],
            [(1, "liquid_handling", "4", 1), (2, "sterile_technique", "4", 1)],
        )

        # Crosscheck: robot baseline 0.5*7=3.5 >= 3 (False), crew baseline 1*7=7 < 8 (True) -> exceeds!
        cc = {c["site_id"]: c for c in report["settlement_002_crosscheck"]}["earth-subsurface"]
        self.assertFalse(cc["humanoid_exceeds_settlement_002_surplus"])
        self.assertTrue(cc["crew_exceeds_settlement_002_surplus"])
        self.assertEqual(cc["status"], "exceeds_settlement_002_surplus")

        # Longevity coverage: dysbiosis covered only by education_training -> in research_uncovered_hallmarks!
        lc = report["longevity_coverage"]
        self.assertNotIn("dysbiosis", lc["uncovered_hallmarks"])
        self.assertIn("dysbiosis", lc["research_uncovered_hallmarks"])
        self.assertNotIn("mitochondrial_dysfunction", lc["research_uncovered_hallmarks"])
        self.assertIn("telomere_attrition", lc["uncovered_hallmarks"])

    def test_fail_closed_missing_duplicate_or_invalid_contribution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "contribs"
            shutil.copytree(CONTRIBUTIONS_DIR, cdir)

            # Duplicate repo fails closed.
            shutil.copy(cdir / "regen-workbench.json", cdir / "regen-workbench-dup.json")
            with self.assertRaises(ops.OperationsError) as ctx:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("duplicate contribution", str(ctx.exception))
            (cdir / "regen-workbench-dup.json").unlink()

            # Missing repo fails closed.
            (cdir / "regen-workbench.json").unlink()
            with self.assertRaises(ops.OperationsError) as ctx2:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("missing contribution", str(ctx2.exception))

            # Invalid contribution (corrupted scenario_sha256) fails closed.
            bad_obj = json.loads((CONTRIBUTIONS_DIR / "regen-workbench.json").read_text(encoding="utf-8"))
            bad_obj["scenario_sha256"] = "0" * 64
            (cdir / "regen-workbench.json").write_text(json.dumps(bad_obj), encoding="utf-8")
            with self.assertRaises(ops.OperationsError) as ctx3:
                alloc.load_contributions(cdir, self.scenario, self.scenario_sha)
            self.assertIn("invalid contribution", str(ctx3.exception))

    def test_cli_allocate_check_drift_and_symlink_guard(self) -> None:
        script = str(REPO_ROOT / "settlement_operations_allocator.py")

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
            (out_dir / "site-summary.csv").write_text("tampered\n", encoding="utf-8")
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
