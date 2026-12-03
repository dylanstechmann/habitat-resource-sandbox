"""Tests for Phase 3 settlement-007 least-displacement Allocator v5, deep-physics integration & virtual-cell readiness."""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_007_allocator as alloc
import settlement_007_contract as contract

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-007" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
DEEP_SPACE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
S6_DS_CLOSURE_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
S6_BUS_CLOSURE_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
S6_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-006" / "allocation" / "allocation.json"
PYROLYSIS_BOSCH_PATH = REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json"
TRANSIENT_BUS_PATH = REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-007" / "contributions"
ALLOCATION_DIR = REPO_ROOT / "examples" / "settlement-007" / "allocation"

PINNED_IMMUTABLE_FILES: dict[str, tuple[int, str]] = {
    "settlement_007_contract.py": (
        107744,
        "90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e",
    ),
    "examples/settlement-007/scenario.json": (
        16908,
        "c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475",
    ),
    "examples/settlement-007/contributions/habitat-resource-sandbox.json": (
        19389,
        "d42f72c6a347b6eaedb09825a21060d18e054a9657ac5ca452397f980ac2d49e",
    ),
    "deep_space_o2_pyrolysis_study.py": (
        52968,
        "d11ba428bc1dd5c2b36c14a48e6dcb1fa48b53e5791c1c78906f5c4593e52aa1",
    ),
    "transient_bus_storage_study.py": (
        66580,
        "9761f0451decebdcc171401c1ebbdeae67ec53028210101850b4ef882418c297",
    ),
    "examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json": (
        163944,
        "c7044a0a40e5946a1acf4f17b19bf0d85c8da8d058649a1ee42bad5d3d64a8ec",
    ),
    "examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.csv": (
        3523,
        "b3ce172cc9beba093087a1bad7d9c59da5b410c46ba4cbcaf0f13b5640180cb7",
    ),
    "examples/settlement-007/transient-bus-storage-study.json": (
        90831,
        "2e7e06dd901ac2b4972e8a9ca5dfe1a20b97c11fa08adcfc6154f9bf55c8058b",
    ),
    "examples/settlement-007/transient-bus-storage-study.csv": (
        5910,
        "6c573daa38eba08e1e5a023126e2ac9738a0012620cdb04d72d18cd021d92c68",
    ),
    "examples/settlement-007/transient-bus-womb-input.json": (
        33115,
        "d96def36946ab360e9f4d91e2e9e3c64d39b2a0ef5257f050435f4c9f6529e3b",
    ),
    "godot_export.py": (
        33323,
        "15adc06cc389a5439a8214973023577eb1d97f26806c82e5846336d8e2fe09b4",
    ),
    "godot_overlay_export.py": (
        27327,
        "7f5303f39090213894b8964bb0abcbf246a3e504131cd515a22d64c268d7abc8",
    ),
    "godot/data/walkthrough-scene.json": (
        214399,
        "728166fef3ada24208fed92fd4f2340f0cccafbd2b35401d3f44012efc438fc9",
    ),
    "godot/data/settlement-006-overlay.json": (
        45870,
        "b395d3c1f0c19b53c4eedd22d9580ef87002f664a776acb3998073707f7e225d",
    ),
}

PINNED_CONTRIBS: dict[str, str] = {
    "aerial-workload-study.json": "4c3c00ae133e7ec7b0f5ca4d651b405ddf9bf944f275a392b245f6c7edff3703",
    "anagen.json": "82d24414bb2998fc35ecfb2051574c548182aeb6d3ffd3093ee198d5069e6c67",
    "artificial-womb-models.json": "31c98a26ee12419a7b8eb9ace4cce139bb6e2eb34dc43433aaf120f4e4f3de8e",
    "base-editing-evidence.json": "7c42baad3dc818a1468fd42a70583aa74b520b86d2708efa13911927ce9b7d6d",
    "bioprinting-workbench.json": "3ebc9325933328c72ae1e951ef48adfa1c8b3f6e2818ebdb3f15ca36c7528a4d",
    "follow-me-drone-agent.json": "f5924a606e0f0357352b6c6ceb0566d1d8842136267002bb10d3849759d4b575",
    "geroscience-compound-atlas.json": "90788cfd39e80d395ed5f136f08b704defa166ded2bd43da1dbb47e1daf132ee",
    "habitat-resource-sandbox.json": "d42f72c6a347b6eaedb09825a21060d18e054a9657ac5ca452397f980ac2d49e",
    "humanoid-robotics.json": "8da209b41f0b838e1df8ca5aef4c2bd12fc552948bba807d27b1d732922f0695",
    "iris-color-without-contacts.json": "77dab9d71ac4213ed1936b26d4e3ca583408acd1e31522b0a2ea7c5123db9885",
    "open-construction-equipment.json": "5bcb5791207367aaf151ea15a8ef72f1a685d26785a655018c4363a63f0821d9",
    "regen-workbench.json": "25a94266263c5dce0e83866b01ff57254a76f2ebc95330d20e73df24480694c2",
    "rural-florida-agriculture.json": "36d5625edec88f1c9ab55967dca3f103c5b0ac2180e8ef336ceab0050b69803b",
    "uniStemCourseSimulators.json": "5f389ceeb08bc92cdd1cb140b63b042732fcf0bea8b05a11f4eb5a02d85ba740",
}


class Settlement007AllocatorTests(unittest.TestCase):
    def test_pinned_immutable_upstream_phase1a_and_godot_files_untouched(self) -> None:
        for rel, (expected_bytes, expected_sha) in PINNED_IMMUTABLE_FILES.items():
            path = REPO_ROOT / rel
            raw = path.read_bytes()
            self.assertEqual(len(raw), expected_bytes, f"size drift in {rel}")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected_sha, f"sha256 drift in {rel}")

    def test_all_14_vendored_contributions_match_phase2_digests(self) -> None:
        scenario, scen_sha = contract.load_scenario(SCENARIO_PATH)
        contribs = alloc.load_contributions(CONTRIBUTIONS_DIR, scenario, scen_sha)
        self.assertEqual(len(contribs), 14)
        self.assertEqual(set(c["filename"] for c in contribs), set(PINNED_CONTRIBS.keys()))
        for entry in contribs:
            self.assertEqual(
                entry["sha256"],
                PINNED_CONTRIBS[entry["filename"]],
                f"digest mismatch for {entry['filename']}",
            )

    def test_committed_11_file_allocation_bundle_and_contract_validation(self) -> None:
        scenario, scen_sha = contract.load_scenario(SCENARIO_PATH)
        report, bundle = alloc.run_allocation(
            scenario_path=SCENARIO_PATH,
            contributions_dir=CONTRIBUTIONS_DIR,
            base_balance_path=BASE_BALANCE_PATH,
            deep_space_ledgers_path=DEEP_SPACE_LEDGERS_PATH,
            s6_deep_space_closure_path=S6_DS_CLOSURE_PATH,
            s6_bus_closure_path=S6_BUS_CLOSURE_PATH,
            pyrolysis_bosch_path=PYROLYSIS_BOSCH_PATH,
            transient_bus_path=TRANSIENT_BUS_PATH,
        )
        self.assertEqual(len(alloc.ALLOCATION_FILENAMES), 11)
        self.assertEqual(set(bundle.keys()), set(alloc.ALLOCATION_FILENAMES))

        for filename in alloc.ALLOCATION_FILENAMES:
            path = ALLOCATION_DIR / filename
            self.assertTrue(path.is_file(), f"missing {path}")
            self.assertFalse(path.is_symlink(), f"symlink not allowed: {path}")
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"CRLF forbidden in {filename}")
            self.assertNotIn(b"/workspace/", raw, f"host /workspace/ path leaked in {filename}")
            self.assertNotIn(b"/home/vscode/", raw, f"host /home/vscode/ path leaked in {filename}")
            self.assertEqual(raw, bundle[filename], f"byte drift in {filename}")

        # Validate committed allocation.json fail-closed against settlement_007_contract
        committed_alloc, _ = contract.load_strict_json(ALLOCATION_DIR / "allocation.json")
        errors = contract.validate_allocation(
            committed_alloc, scenario, scen_sha, raise_on_error=False
        )
        self.assertEqual(errors, [], f"allocation validation errors: {errors}")

        # Verify CLI check passes
        proc = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "settlement_007_allocator.py"), "check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report["schema"], "settlement-operations-allocation/5")

    def test_baseline_totals_least_displacement_and_legacy_comparison_savings(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))

        # Portfolio identity & zero-unallocated baseline
        self.assertEqual(report["primary_tie_break_mode"], "prefer_non_humanoid_stationary_first")
        self.assertEqual(report["legacy_comparison_tie_break_mode"], "standard")
        self.assertEqual(report["contribution_count"], 14)
        self.assertEqual(report["retired_repo_count"], 6)
        self.assertEqual(report["live_dependency_count"], 83)
        self.assertEqual(report["dangling_retired_dependency_count"], 0)
        self.assertFalse(report["physical_flight_ready"])
        self.assertFalse(report["habitability_assessed"])
        self.assertEqual(report["sustainability"], "not_assessed")

        totals = report["totals"]
        self.assertEqual(totals["site_count"], 9)
        self.assertEqual(totals["task_definition_count"], 77)
        self.assertEqual(totals["task_unit_count"], 283)
        self.assertEqual(totals["capability_count"], 31)
        self.assertEqual(totals["longevity_link_count"], 39)
        self.assertEqual(totals["virtual_cell_tool_hook_count"], 35)
        self.assertEqual(totals["total_demand_hours"], "722.902354")
        self.assertEqual(totals["automated_hours"], "352.402354")
        self.assertEqual(totals["crew_hours"], "370.5")
        self.assertEqual(totals["unallocated_hours"], "0")
        self.assertEqual(totals["s2_or_lower_crew_and_unallocated_hours"], "219.5")
        self.assertEqual(totals["s3_crew_hours"], "151")

        by_cls = totals["hours_by_performer_class"]
        self.assertEqual(by_cls["humanoid"], "76")
        self.assertEqual(by_cls["fabrication_bay"], "80.652354")
        self.assertEqual(by_cls["software_agent"], "161.75")
        self.assertEqual(by_cls["construction_equipment"], "23")
        self.assertEqual(by_cls["drone"], "11")
        self.assertEqual(by_cls["crew"], "370.5")

        # 0% fabrication_bay -> humanoid displacement across all 6 scenario pairs
        disp = report["counterfactual_cap_inc_simulation"]["cross_class_displacement"]
        for pair_key in (
            "same_fleet_vs_baseline",
            "targeted_relief_vs_baseline",
            "full_relief_vs_baseline",
            "targeted_relief_vs_same_fleet",
            "full_relief_vs_same_fleet",
            "full_relief_vs_targeted_relief",
        ):
            self.assertEqual(
                disp[pair_key]["fabrication_bay_to_humanoid_hours"],
                "0",
                f"unexpected fab->hum displacement in {pair_key}",
            )

        # Invariant fabrication_bay (80.652354) across all 4 scenarios & humanoid (295.5) under targeted/full
        cf_by_name = {
            sc["scenario_name"]: sc
            for sc in report["counterfactual_cap_inc_simulation"]["scenarios"]
        }
        for sname, sc in cf_by_name.items():
            self.assertEqual(
                sc["portfolio"]["hours_by_performer_class"]["fabrication_bay"],
                "80.652354",
                f"fab_bay drifted in {sname}",
            )
        self.assertEqual(
            cf_by_name["post_cap_inc_targeted_fleet_relief"]["portfolio"]["humanoid_allocated_hours"],
            "295.5",
        )
        self.assertEqual(
            cf_by_name["post_cap_inc_full_fleet_relief"]["portfolio"]["humanoid_allocated_hours"],
            "295.5",
        )
        self.assertTrue(
            cf_by_name["post_cap_inc_targeted_fleet_relief"]["portfolio"]["s2_overflow_cleared"]
        )
        self.assertTrue(
            cf_by_name["post_cap_inc_targeted_fleet_relief"]["portfolio"]["reaches_exact_s3_floor"]
        )

        # Side-by-side legacy standard tie-break comparison: 65 / 0 / 6 / 102 kWh/wk saved with 0 crew lost
        leg = report["standard_legacy_tie_break_comparison"]
        self.assertTrue(leg["identical_portfolio_crew_hours_all_scenarios"])
        self.assertTrue(leg["identical_per_site_crew_hours_all_scenarios"])
        self.assertTrue(leg["zero_fabrication_bay_to_humanoid_displacement_in_primary"])
        self.assertTrue(leg["primary_fabrication_bay_hours_invariant_across_scenarios"])
        self.assertTrue(leg["primary_humanoid_hours_invariant_targeted_vs_full"])
        self.assertEqual(
            leg["charging_saved_vs_legacy_standard_kwh_per_week_by_scenario"],
            {
                "baseline_r0": "65",
                "post_cap_inc_same_fleet": "0",
                "post_cap_inc_targeted_fleet_relief": "6",
                "post_cap_inc_full_fleet_relief": "102",
            },
        )
        for sc in leg["scenarios"]:
            self.assertEqual(sc["crew_hours_delta"], "0")
            self.assertTrue(sc["per_site_crew_hours_identical"])
            for site_row in sc["sites"]:
                self.assertEqual(site_row["crew_delta_hours"], "0")

    def test_empirical_longevity_coverage_strictly_uninflated_and_matches_settlement_006(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))
        s6_report = json.loads(S6_ALLOCATION_PATH.read_text(encoding="utf-8"))
        lon = report["longevity_coverage"]
        s6_lon = s6_report["longevity_coverage"]

        self.assertEqual(lon["unique_link_count"], 39)
        self.assertEqual(lon["owner_review_pending_link_count"], 34)
        self.assertEqual(lon["owner_reviewed_link_count"], 0)
        self.assertEqual(lon["owner_review_not_applicable_link_count"], 5)

        self.assertEqual(lon["covered_hallmark_count"], 12)
        self.assertEqual(lon["research_covered_hallmark_count"], 12)
        self.assertEqual(lon["e0_only_hallmark_count"], 0)
        self.assertEqual(lon["single_repo_hallmark_count"], 0)
        self.assertEqual(lon["non_thin_evidence_hallmark_count"], 7)
        self.assertEqual(lon["thin_evidence_hallmark_count"], 5)
        self.assertEqual(lon["e4_claimed_hallmark_count"], 0)
        self.assertEqual(lon["e4_claimed_hallmarks"], [])
        self.assertEqual(
            set(lon["thin_evidence_hallmarks"]),
            {
                "telomere_attrition",
                "loss_of_proteostasis",
                "epigenetic_alterations",
                "disabled_macroautophagy",
                "dysbiosis",
            },
        )

        # epigenetic_alterations strictly locked at E1_in_vitro_or_correlative
        by_hallmark = {h["hallmark"]: h for h in lon["hallmarks"]}
        epig = by_hallmark["epigenetic_alterations"]
        self.assertEqual(epig["highest_research_evidence_depth"], "E1_in_vitro_or_correlative")
        self.assertTrue(epig["thin_evidence_flag"])
        self.assertEqual(epig["evidence_depth_counts"]["E2_target_engagement"], 0)
        self.assertEqual(epig["evidence_depth_counts"]["E3_in_vivo_model"], 0)
        self.assertEqual(epig["evidence_depth_counts"]["E4_human_or_lifespan"], 0)

        # Exact parity with frozen settlement-006 empirical baseline (0 inflation from 35 virtual-cell hooks)
        for key in (
            "unique_link_count",
            "owner_review_pending_link_count",
            "owner_reviewed_link_count",
            "owner_review_not_applicable_link_count",
            "covered_hallmark_count",
            "research_covered_hallmark_count",
            "non_thin_evidence_hallmark_count",
            "thin_evidence_hallmark_count",
            "e0_only_hallmark_count",
            "single_repo_hallmark_count",
            "e4_claimed_hallmark_count",
            "thin_evidence_hallmarks",
            "non_thin_evidence_hallmarks",
        ):
            self.assertEqual(lon[key], s6_lon[key], f"longevity drift vs s006 on {key}")

    def test_virtual_cell_adapter_readiness_aggregation_csv_and_fail_closed_caps(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))
        vc = report["virtual_cell_adapter_readiness"]
        vchs = report["virtual_cell_tool_hooks_summary"]

        self.assertEqual(vc["total_hook_count"], 35)
        self.assertEqual(vc["populated_repo_count"], 6)
        self.assertEqual(
            vc["populated_repos"],
            [
                "anagen",
                "base-editing-evidence",
                "bioprinting-workbench",
                "geroscience-compound-atlas",
                "iris-color-without-contacts",
                "regen-workbench",
            ],
        )
        self.assertEqual(
            vc["per_repo_counts"],
            {
                "anagen": 8,
                "base-editing-evidence": 4,
                "bioprinting-workbench": 4,
                "geroscience-compound-atlas": 4,
                "iris-color-without-contacts": 6,
                "regen-workbench": 9,
            },
        )
        self.assertEqual(vc["canonical_adapter_covered_count"], 9)
        self.assertTrue(vc["all_9_canonical_adapters_covered"])
        self.assertEqual(
            set(vc["canonical_adapters_covered"]),
            {
                "cellgemma",
                "arc-state-st",
                "arc-state-se",
                "arc-stack",
                "tahoe-x1",
                "luna",
                "c2s-scale",
                "omtx",
                "bionemo-nim",
            },
        )
        self.assertEqual(
            vc["per_adapter_counts"],
            {
                "cellgemma": 7,
                "arc-state-st": 5,
                "arc-state-se": 3,
                "arc-stack": 4,
                "tahoe-x1": 4,
                "luna": 4,
                "c2s-scale": 3,
                "omtx": 4,
                "bionemo-nim": 1,
            },
        )
        self.assertEqual(sum(vc["per_adapter_counts"].values()), 35)
        self.assertEqual(sum(vc["per_repo_counts"].values()), 35)

        # Domain coverage spans regenerative/anti-aging, bioprinting, and cosmetic hair/iris/mouth
        doms = vc["domain_coverage"]
        self.assertEqual(
            set(doms["regenerative_anti_aging"]["repos"]),
            {"base-editing-evidence", "geroscience-compound-atlas", "regen-workbench"},
        )
        self.assertEqual(doms["bioprinting"]["repos"], ["bioprinting-workbench"])
        self.assertEqual(
            set(doms["cosmetic_hair_iris_mouth"]["repos"]),
            {"anagen", "iris-color-without-contacts", "regen-workbench"},
        )
        self.assertEqual(
            doms["cosmetic_hair_iris_mouth"]["subdomains"],
            {
                "hair_follicle": ["anagen"],
                "iris_pigmentation": ["iris-color-without-contacts"],
                "mouth_oral_periodontal": ["regen-workbench"],
            },
        )

        # Strict epistemic safety caps on summary and every individual hook
        self.assertTrue(vc["all_capped_in_silico_or_synthetic_only"])
        self.assertTrue(vc["all_wet_lab_validation_required"])
        self.assertFalse(vc["any_clinical_or_therapeutic_authorized"])
        self.assertFalse(vc["clinical_or_therapeutic_authorized"])
        self.assertEqual(vc["counted_toward_empirical_longevity_links"], 0)
        self.assertTrue(vchs["all_capped_in_silico_or_synthetic_only"])
        self.assertEqual(vchs["counted_toward_empirical_longevity_links"], 0)
        self.assertEqual(vchs["total_hook_count"], 35)

        for hook in vc["hooks"]:
            self.assertEqual(hook["evidence_depth_cap"], "in_silico_or_synthetic_only")
            self.assertTrue(hook["wet_lab_validation_required"])
            self.assertFalse(hook["clinical_or_therapeutic_authorized"])
            self.assertEqual(hook["counted_toward_empirical_longevity_links"], 0)

        # CSV parity with JSON
        csv_rows = list(
            csv.DictReader(
                io.StringIO(
                    (ALLOCATION_DIR / "virtual-cell-adapter-readiness.csv").read_text(encoding="utf-8")
                )
            )
        )
        self.assertEqual(len(csv_rows), 35)
        self.assertEqual(
            [(r["repo"], r["hook_id"]) for r in csv_rows],
            sorted((r["repo"], r["hook_id"]) for r in csv_rows),
        )
        for r in csv_rows:
            self.assertEqual(r["evidence_depth_cap"], "in_silico_or_synthetic_only")
            self.assertEqual(r["wet_lab_validation_required"], "true")
            self.assertEqual(r["clinical_or_therapeutic_authorized"], "false")
            self.assertEqual(r["counted_toward_empirical_longevity_links"], "0")

        # Fail-closed guard: tampering any hook safety cap must raise ContractError
        scenario, scen_sha = contract.load_scenario(SCENARIO_PATH)
        contribs = alloc.load_contributions(CONTRIBUTIONS_DIR, scenario, scen_sha)
        for field, bad_val in (
            ("evidence_depth_cap", "E2_target_engagement"),
            ("wet_lab_validation_required", False),
            ("clinical_or_therapeutic_authorized", True),
        ):
            tampered = copy.deepcopy(contribs)
            target = next(c for c in tampered if c["repo"] == "regen-workbench")
            target["data"]["virtual_cell_tool_hooks"][0][field] = bad_val
            with self.assertRaises(contract.ContractError):
                alloc._build_virtual_cell_adapter_readiness(tampered)

    def test_phase1a_deep_physics_integration_parity_and_csvs(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))
        pb_raw = PYROLYSIS_BOSCH_PATH.read_bytes()
        tb_raw = TRANSIENT_BUS_PATH.read_bytes()
        pb_src = json.loads(pb_raw.decode("utf-8"))
        tb_src = json.loads(tb_raw.decode("utf-8"))

        ct = report["closure_trade_studies"]
        pb = ct["deep_space_o2_pyrolysis_bosch_trade"]
        tb = ct["transient_bus_storage_study"]

        # Exact SHA-256 & byte pins
        self.assertEqual(pb["source"]["bytes"], len(pb_raw))
        self.assertEqual(pb["source"]["sha256"], hashlib.sha256(pb_raw).hexdigest())
        self.assertEqual(tb["source"]["bytes"], len(tb_raw))
        self.assertEqual(tb["source"]["sha256"], hashlib.sha256(tb_raw).hexdigest())

        # Exact numeric parity with Phase-1A JSONs (zero hardcoded drift)
        self.assertEqual(pb["summary_findings"], pb_src["summary_findings"])
        self.assertEqual(tb["summary_findings"], tb_src["summary_findings"])
        self.assertEqual(pb["regime_count"], 6)
        self.assertEqual(pb["architecture_case_count"], 16)
        self.assertEqual(pb["feasible_case_count"], 14)
        self.assertEqual(pb["infeasible_case_count"], 2)
        self.assertEqual(tb["site_count"], 2)
        self.assertEqual(tb["total_dispatch_case_count"], 26)
        self.assertEqual(tb["nonzero_shortfall_case_count"], 8)

        # closure-trade-summary.csv carries all 4 studies (16 + 26 + 20 = 62 rows) with boundary flags
        cl_rows = list(
            csv.DictReader(
                io.StringIO((ALLOCATION_DIR / "closure-trade-summary.csv").read_text(encoding="utf-8"))
            )
        )
        self.assertEqual(len(cl_rows), 62)
        self.assertEqual(
            {r["study_id"] for r in cl_rows},
            {
                "deep_space_o2_pyrolysis_bosch_trade",
                "transient_bus_storage_study",
                "habitat_bus_closure_study",
                "deep_space_radiator_o2_closure",
            },
        )
        for r in cl_rows:
            self.assertEqual(r["physical_flight_ready"], "false")
            self.assertEqual(r["habitability_assessed"], "false")
            self.assertEqual(r["sustainability"], "not_assessed")
            self.assertEqual(r["gates_status"], "BG-001..015 UNRESOLVED")

        # energy-thermal-overlay.csv integrates Moon/Mars transient storage and deep-space pyrolysis/Bosch
        ov_rows = {
            r["site_id"]: r
            for r in csv.DictReader(
                io.StringIO((ALLOCATION_DIR / "energy-thermal-overlay.csv").read_text(encoding="utf-8"))
            )
        }
        self.assertEqual(ov_rows["moon-subsurface"]["transient_cycle_hours"], "708")
        self.assertEqual(
            ov_rows["moon-subsurface"]["transient_pure_pv_li_ion_mass_kg"],
            tb_src["summary_findings"]["moon_transient_pure_pv_li_ion_kg"],
        )
        self.assertEqual(
            ov_rows["moon-subsurface"]["transient_fission_48h_failover_li_ion_mass_kg"],
            tb_src["summary_findings"]["moon_fission_48h_failover_li_ion_kg"],
        )
        self.assertEqual(ov_rows["mars-subsurface"]["transient_cycle_hours"], "720")
        self.assertEqual(
            ov_rows["mars-subsurface"]["transient_pure_pv_li_ion_mass_kg"],
            tb_src["summary_findings"]["mars_transient_pure_pv_li_ion_kg"],
        )
        self.assertEqual(
            ov_rows["mars-subsurface"]["transient_fission_48h_failover_li_ion_mass_kg"],
            tb_src["summary_findings"]["mars_fission_48h_failover_li_ion_kg"],
        )
        self.assertEqual(
            ov_rows["deep-space-ship"]["deep_space_water_matched_partial_ppa_50k_dry_mass_258d_kg"],
            pb_src["summary_findings"]["water_matched_partial_ppa_50k_dry_mass_258d_kg"],
        )
        self.assertEqual(
            ov_rows["deep-space-ship"]["deep_space_co2_ceiling_mode_a_solid_c_180d_kg"],
            pb_src["summary_findings"]["co2_ceiling_mode_a_solid_c_180d_kg"],
        )
        self.assertEqual(
            ov_rows["deep-space-ship"]["deep_space_co2_ceiling_mode_b_solid_c_180d_kg"],
            pb_src["summary_findings"]["co2_ceiling_mode_b_solid_c_180d_kg"],
        )

    def test_cli_emit_to_temp_dir_and_check_drift_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_out = Path(tmp) / "alloc"
            proc_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_007_allocator.py"),
                    "emit",
                    "--out-dir",
                    str(tmp_out),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_emit.returncode, 0, proc_emit.stderr)
            for fname in alloc.ALLOCATION_FILENAMES:
                self.assertEqual(
                    (tmp_out / fname).read_bytes(),
                    (ALLOCATION_DIR / fname).read_bytes(),
                )

            # Mutate one artifact and ensure check fails closed
            (tmp_out / "virtual-cell-adapter-readiness.csv").write_text("tampered\n", encoding="utf-8")
            proc_chk = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_007_allocator.py"),
                    "check",
                    "--out-dir",
                    str(tmp_out),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_chk.returncode, 0)
            self.assertIn("DRIFT", proc_chk.stderr)


if __name__ == "__main__":
    unittest.main()
