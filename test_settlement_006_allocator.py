"""Tests for Phase 3 settlement-006 least-displacement Allocator v4, 14-repo allocation & closure integration."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import settlement_006_allocator as alloc
import settlement_006_contract as contract

REPO_ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-006" / "scenario.json"
BASE_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
DEEP_SPACE_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
DS_CLOSURE_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
BUS_CLOSURE_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-006" / "contributions"
ALLOCATION_DIR = REPO_ROOT / "examples" / "settlement-006" / "allocation"

PINNED_IMMUTABLE_FILES: dict[str, tuple[int, str]] = {
    "settlement_006_contract.py": (
        96957,
        "334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca",
    ),
    "examples/settlement-006/scenario.json": (
        16069,
        "ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8",
    ),
    "deep_space_closure_study.py": (
        52560,
        "37f24dbd226a22345cbc4ca7f5a92f3d91764deebaa1993ff33c0ffbf118f2d9",
    ),
    "shared_bus_closure_study.py": (
        47672,
        "d1ab9029c322812c833093657cff5a8163d6ed95e481bace7ef96ae3ba4bfdc9",
    ),
    "examples/settlement-006/deep-space-radiator-o2-closure.json": (
        110129,
        "b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6",
    ),
    "examples/settlement-006/habitat-bus-closure-study.json": (
        35029,
        "56b808f8bb82fdecefa9cb1d95e271379a0da8b214777a9e7b1ae2253742a9a6",
    ),
    "examples/settlement-006/habitat-bus-closure-womb-input.json": (
        21522,
        "65369136972a829e452bd9c7ebedd6944e25ca7f573c1a20d3eff4e41eb4cd55",
    ),
    "godot_export.py": (
        33323,
        "15adc06cc389a5439a8214973023577eb1d97f26806c82e5846336d8e2fe09b4",
    ),
    "godot/data/walkthrough-scene.json": (
        214399,
        "728166fef3ada24208fed92fd4f2340f0cccafbd2b35401d3f44012efc438fc9",
    ),
}

PINNED_CONTRIBS: dict[str, str] = {
    "aerial-workload-study.json": "87ebf5fe6fb2c2653b0ab4121c4950a9546a009f976e479ff5339ebc49fb74d0",
    "anagen.json": "b3af16fb45b115caabb7061959d90cb0a4ab52ae69c2ada78462843fab5dcbb7",
    "artificial-womb-models.json": "882ae7e61b6d5ae0b8baf891c2e6d7207d1ac2fff82ea39bb59a94306d0a8359",
    "base-editing-evidence.json": "7ca9ef47c53734ac372199587d772c124f18bec9d91cefdd913b7796142f26a5",
    "bioprinting-workbench.json": "21646091b21da90bd5cfd967de0f3eda677fc0d25ccf429b0c4538911bcacf13",
    "follow-me-drone-agent.json": "02e3ed4a9493ce56256d91d14f4cded2ccb19ee616502d092e7c7acf13614595",
    "geroscience-compound-atlas.json": "f71622ac5a5efe48501ffdfdb92c71f312e189899b93ce4289101640ba2c5a8d",
    "habitat-resource-sandbox.json": "2d91f99ccf849bff33dcba8351d80ba6c111737079e3ae41f70778f05ef843d7",
    "humanoid-robotics.json": "279e6b7857cc9a92f2965f5ba5693f741b17430031f57c1fdff7a89581a9cdc3",
    "iris-color-without-contacts.json": "a7d6fe4229f13062fceda3fc8948483b2a15d605e953ca3f33777e5a920f8104",
    "open-construction-equipment.json": "f52ac637e783d55b2e10c2ec6b23bfa653c62b91ee6b4ec2d077326246a93f9c",
    "regen-workbench.json": "031f6673a3eff198f99d18cff82133aaa762c834e871d28d0f45d340b9709400",
    "rural-florida-agriculture.json": "d4862138c874b2d8feb63f9837c34d39b45a3d527d0b376838bfb87b84629f1c",
    "uniStemCourseSimulators.json": "693ce394de8746cabfbd19a4f27fcecad0f8945216817853832ec8b391498a6d",
}


class Settlement006AllocatorTests(unittest.TestCase):
    def test_pinned_immutable_upstream_and_phase1_files_untouched(self) -> None:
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

    def test_committed_10_file_allocation_bundle_and_contract_validation(self) -> None:
        scenario, scen_sha = contract.load_scenario(SCENARIO_PATH)
        report, bundle = alloc.run_allocation(
            scenario_path=SCENARIO_PATH,
            contributions_dir=CONTRIBUTIONS_DIR,
            base_balance_path=BASE_BALANCE_PATH,
            deep_space_ledgers_path=DEEP_SPACE_LEDGERS_PATH,
            deep_space_closure_path=DS_CLOSURE_PATH,
            bus_closure_path=BUS_CLOSURE_PATH,
        )
        self.assertEqual(len(alloc.ALLOCATION_FILENAMES), 10)
        self.assertEqual(set(bundle.keys()), set(alloc.ALLOCATION_FILENAMES))

        for filename in alloc.ALLOCATION_FILENAMES:
            path = ALLOCATION_DIR / filename
            self.assertTrue(path.is_file(), f"missing {path}")
            self.assertFalse(path.is_symlink(), f"symlink not allowed: {path}")
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"CRLF forbidden in {filename}")
            self.assertNotIn(b"/workspace/", raw, f"host /workspace/ path leaked in {filename}")
            self.assertEqual(raw, bundle[filename], f"byte drift in {filename}")

        # Validate committed allocation.json fail-closed against settlement_006_contract
        committed_alloc, _ = contract.load_strict_json(ALLOCATION_DIR / "allocation.json")
        errors = contract.validate_allocation(
            committed_alloc, scenario, scen_sha, raise_on_error=False
        )
        self.assertEqual(errors, [], f"allocation validation errors: {errors}")

        # Verify CLI check passes
        proc = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "settlement_006_allocator.py"), "check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report["schema"], "settlement-operations-allocation/4")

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

        # 0% fabrication_bay -> humanoid cannibalization across all 6 scenario pairs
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

        # Verify counterfactual-cap-inc.csv mirrors the exact PORTFOLIO_TOTAL legacy savings
        cf_csv_rows = list(
            csv.DictReader(io.StringIO((ALLOCATION_DIR / "counterfactual-cap-inc.csv").read_text(encoding="utf-8")))
        )
        port_rows = {
            r["scenario_name"]: r for r in cf_csv_rows if r["site_id"] == "PORTFOLIO_TOTAL"
        }
        self.assertEqual(port_rows["baseline_r0"]["charging_saved_vs_legacy_standard_kwh_per_week"], "65")
        self.assertEqual(port_rows["post_cap_inc_same_fleet"]["charging_saved_vs_legacy_standard_kwh_per_week"], "0")
        self.assertEqual(port_rows["post_cap_inc_targeted_fleet_relief"]["charging_saved_vs_legacy_standard_kwh_per_week"], "6")
        self.assertEqual(port_rows["post_cap_inc_full_fleet_relief"]["charging_saved_vs_legacy_standard_kwh_per_week"], "102")

    def test_longevity_coverage_exact_counts_and_thin_hallmarks(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))
        lon = report["longevity_coverage"]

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

    def test_closure_trade_pin_parity_and_summary_csv(self) -> None:
        report = json.loads((ALLOCATION_DIR / "allocation.json").read_text(encoding="utf-8"))
        ct = report["closure_trade_studies"]

        ds_raw = DS_CLOSURE_PATH.read_bytes()
        bus_raw = BUS_CLOSURE_PATH.read_bytes()
        ds_src = ct["deep_space_radiator_o2_closure"]["source"]
        bus_src = ct["habitat_bus_closure_study"]["source"]

        self.assertEqual(ds_src["bytes"], len(ds_raw))
        self.assertEqual(ds_src["sha256"], hashlib.sha256(ds_raw).hexdigest())
        self.assertEqual(bus_src["bytes"], len(bus_raw))
        self.assertEqual(bus_src["sha256"], hashlib.sha256(bus_raw).hexdigest())

        self.assertTrue(
            ct["deep_space_radiator_o2_closure"]["vapor_compression_heat_pump_summary"][
                "passive_290k_dominates_all_cases"
            ]
        )
        self.assertEqual(
            ct["deep_space_radiator_o2_closure"]["o2_closure_summary"]["water_matched_breakeven"][
                "breakeven_o2_recovery_pct"
            ],
            "53.878348",
        )
        self.assertEqual(
            ct["deep_space_radiator_o2_closure"]["o2_closure_summary"]["stoichiometric_bounds"][
                "pure_chemical_co2_stoichiometric_ceiling_pct"
            ],
            "83.095825",
        )
        self.assertEqual(
            ct["deep_space_radiator_o2_closure"]["o2_closure_summary"]["stoichiometric_bounds"][
                "oga_sabatier_water_makeup_limit_pct"
            ],
            "50",
        )
        self.assertEqual(
            ct["deep_space_radiator_o2_closure"]["o2_closure_summary"]["stoichiometric_bounds"][
                "oga_sabatier_water_makeup_limit_o2_kg_per_day"
            ],
            "10.08",
        )
        self.assertEqual(
            ct["habitat_bus_closure_study"]["summary_findings"]["enclosed_habitat_count"],
            6,
        )

        # allocation-report.md clearly labels coupled vs uncoupled LED deficit closure
        report_md = (ALLOCATION_DIR / "allocation-report.md").read_text(encoding="utf-8")
        self.assertIn("| Coupled LED 4.0 Closed (%) |", report_md)
        self.assertIn("`7.52–8.77%`", report_md)
        self.assertIn("`6.03–8.87%` uncoupled", report_md)

        # closure-trade-summary.csv carries both studies & standing boundaries
        rows = list(
            csv.DictReader(
                io.StringIO((ALLOCATION_DIR / "closure-trade-summary.csv").read_text(encoding="utf-8"))
            )
        )
        self.assertEqual(len(rows), 20)
        studies = {r["study_id"] for r in rows}
        self.assertEqual(studies, {"habitat_bus_closure_study", "deep_space_radiator_o2_closure"})
        for r in rows:
            self.assertEqual(r["physical_flight_ready"], "false")
            self.assertEqual(r["habitability_assessed"], "false")
            self.assertEqual(r["sustainability"], "not_assessed")
            self.assertEqual(r["gates_status"], "BG-001..015 UNRESOLVED")

    def test_cli_emit_to_temp_dir_and_check_drift_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_out = Path(tmp) / "alloc"
            proc_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_006_allocator.py"),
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
            (tmp_out / "closure-trade-summary.csv").write_text("tampered\n", encoding="utf-8")
            proc_chk = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "settlement_006_allocator.py"),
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
