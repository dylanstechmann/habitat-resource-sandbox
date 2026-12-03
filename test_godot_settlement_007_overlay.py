"""Offline tests for the zero-breakage settlement-007 Godot 3D overlay v2 sidecar and GDScript fallback."""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import godot_overlay_export as overlay_v1_exp
import godot_overlay_v2_export as overlay_v2_exp

ROOT = Path(__file__).resolve().parent
GODOT_EXPORT_PY = ROOT / "godot_export.py"
GODOT_OVERLAY_V1_PY = ROOT / "godot_overlay_export.py"
WALKTHROUGH_SCENE_PATH = ROOT / "godot" / "data" / "walkthrough-scene.json"
OVERLAY_V1_JSON_PATH = ROOT / "godot" / "data" / "settlement-006-overlay.json"
OVERLAY_V2_JSON_PATH = ROOT / "godot" / "data" / "settlement-007-overlay.json"
DATA_LOADER_GD = ROOT / "godot" / "scripts" / "data_loader.gd"
HUD_GD = ROOT / "godot" / "scripts" / "walkthrough_hud.gd"

ALLOC_S7_PATH = ROOT / "examples" / "settlement-007" / "allocation" / "allocation.json"
PYROLYSIS_S7_PATH = ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json"
TRANSIENT_BUS_S7_PATH = ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.json"
VC_CSV_S7_PATH = ROOT / "examples" / "settlement-007" / "allocation" / "virtual-cell-adapter-readiness.csv"

FROZEN_V1_AND_SCENE_PINS: dict[Path, tuple[int, str]] = {
    GODOT_EXPORT_PY: (
        33323,
        "15adc06cc389a5439a8214973023577eb1d97f26806c82e5846336d8e2fe09b4",
    ),
    GODOT_OVERLAY_V1_PY: (
        27327,
        "7f5303f39090213894b8964bb0abcbf246a3e504131cd515a22d64c268d7abc8",
    ),
    WALKTHROUGH_SCENE_PATH: (
        214399,
        "728166fef3ada24208fed92fd4f2340f0cccafbd2b35401d3f44012efc438fc9",
    ),
    OVERLAY_V1_JSON_PATH: (
        45870,
        "b395d3c1f0c19b53c4eedd22d9580ef87002f664a776acb3998073707f7e225d",
    ),
}


class GodotSettlement007OverlayTests(unittest.TestCase):
    def test_v1_overlay_and_walkthrough_scene_files_remain_zero_byte_diff(self) -> None:
        for path, (exp_bytes, exp_sha) in FROZEN_V1_AND_SCENE_PINS.items():
            raw = path.read_bytes()
            self.assertEqual(len(raw), exp_bytes, f"size drift in {path.name}")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), exp_sha, f"sha256 drift in {path.name}")

    def test_v2_overlay_schema_check_cli_and_exact_numeric_parity(self) -> None:
        self.assertTrue(OVERLAY_V2_JSON_PATH.is_file())
        self.assertFalse(OVERLAY_V2_JSON_PATH.is_symlink())

        raw = OVERLAY_V2_JSON_PATH.read_bytes()
        self.assertNotIn(b"\r\n", raw, "v2 overlay JSON must use LF line endings")
        self.assertNotIn(b"/workspace/", raw, "v2 overlay JSON must not leak /workspace/ paths")
        self.assertNotIn(b"/home/vscode/", raw, "v2 overlay JSON must not leak /home/vscode/ paths")

        data = json.loads(raw.decode("utf-8"))
        overlay_v2_exp.validate_overlay_v2_payload(data, ROOT)

        # Standing boundary flags
        self.assertEqual(data["schema"], overlay_v2_exp.OVERLAY_V2_SCHEMA)
        self.assertEqual(data["overlay_version"], 2)
        self.assertEqual(data["scenario_id"], "settlement-007")
        self.assertTrue(data["synthetic"])
        self.assertEqual(data["sustainability"], "not_assessed")
        self.assertFalse(data["physical_flight_ready"])
        self.assertFalse(data["habitability_assessed"])
        self.assertTrue(data["non_habitable"])
        self.assertTrue(data["construction_blocked"])
        self.assertEqual(data["gates_status"], "BG-001..015 UNRESOLVED")

        # Load upstream Phase-1A & Phase-3 truth sources for exact numeric parity checks
        alloc = json.loads(ALLOC_S7_PATH.read_text(encoding="utf-8"))
        pb_src = json.loads(PYROLYSIS_S7_PATH.read_text(encoding="utf-8"))
        tb_src = json.loads(TRANSIENT_BUS_S7_PATH.read_text(encoding="utf-8"))
        vc_csv_rows = list(csv.DictReader(io.StringIO(VC_CSV_S7_PATH.read_text(encoding="utf-8"))))

        # Backward-compatible allocator & longevity parity
        av4 = data["allocator_v4"]
        self.assertEqual(av4["allocator_version"], "v5")
        self.assertEqual(av4["primary_tie_break_mode"], "prefer_non_humanoid_stationary_first")
        self.assertEqual(av4["active_repo_count"], 14)
        self.assertEqual(av4["site_count"], 9)
        self.assertEqual(av4["task_definition_count"], alloc["totals"]["task_definition_count"])
        self.assertEqual(av4["task_unit_count"], alloc["totals"]["task_unit_count"])
        self.assertEqual(av4["unallocated_hours"], "0")
        self.assertTrue(av4["stationary_first_invariants"]["zero_fabrication_bay_to_humanoid_displacement"])
        self.assertEqual(
            {
                sc["scenario_name"]: sc["charging_saved_vs_legacy_kwh_per_week"]
                for sc in av4["legacy_comparison_scenarios"]
            },
            alloc["standard_legacy_tie_break_comparison"][
                "charging_saved_vs_legacy_standard_kwh_per_week_by_scenario"
            ],
        )

        lon = av4["longevity_summary"]
        self.assertEqual(lon["unique_link_count"], 39)
        self.assertEqual(lon["owner_review_pending_count"], 34)
        self.assertEqual(lon["owner_reviewed_count"], 0)
        self.assertEqual(lon["owner_review_not_applicable_count"], 5)
        self.assertEqual(lon["non_thin_hallmark_count"], 7)
        self.assertEqual(lon["thin_hallmark_count"], 5)
        self.assertEqual(lon["e4_claimed_hallmark_count"], 0)
        self.assertEqual(
            lon["epigenetic_alterations_highest_research_depth"], "E1_in_vitro_or_correlative"
        )

        # Phase-1A >50% O2 pyrolysis / PPA / Bosch parity
        pb = data["deep_space_pyrolysis_bosch_trade"]
        self.assertFalse(pb["physical_flight_ready"])
        self.assertFalse(pb["habitability_assessed"])
        self.assertEqual(
            pb["water_matched_partial_ppa_50k_dry_mass_258d_kg"],
            pb_src["summary_findings"]["water_matched_partial_ppa_50k_dry_mass_258d_kg"],
        )
        self.assertEqual(
            pb["water_matched_partial_ppa_beats_tank_only_258d_50k"],
            pb_src["summary_findings"]["water_matched_partial_ppa_beats_tank_only_258d_50k"],
        )
        self.assertEqual(
            pb["water_matched_mode_a_solid_c_180d_kg"],
            pb_src["summary_findings"]["water_matched_mode_a_solid_c_180d_kg"],
        )
        self.assertEqual(
            pb["co2_ceiling_mode_a_solid_c_180d_kg"],
            pb_src["summary_findings"]["co2_ceiling_mode_a_solid_c_180d_kg"],
        )
        self.assertEqual(
            pb["co2_ceiling_mode_b_solid_c_180d_kg"],
            pb_src["summary_findings"]["co2_ceiling_mode_b_solid_c_180d_kg"],
        )
        self.assertFalse(pb["co2_ceiling_ppa_feasible"])
        self.assertEqual(pb["regime_count"], 6)
        self.assertEqual(pb["feasible_case_count"], 14)
        self.assertEqual(pb["infeasible_case_count"], 2)

        # Phase-1A Moon/Mars transient bus storage parity
        tb = data["transient_bus_storage_trade"]
        self.assertFalse(tb["physical_flight_ready"])
        self.assertFalse(tb["habitability_assessed"])
        self.assertEqual(tb["site_count"], 2)
        self.assertEqual(tb["total_dispatch_case_count"], 26)
        self.assertEqual(tb["nonzero_shortfall_case_count"], 8)
        self.assertEqual(
            tb["womb_interface_scenario_count"],
            tb_src["womb_interface_export"]["scenario_count"],
        )
        self.assertEqual(
            tb["moon_transient_pure_pv_li_ion_kg"],
            tb_src["summary_findings"]["moon_transient_pure_pv_li_ion_kg"],
        )
        self.assertEqual(
            tb["mars_transient_pure_pv_li_ion_kg"],
            tb_src["summary_findings"]["mars_transient_pure_pv_li_ion_kg"],
        )
        self.assertEqual(
            tb["moon_fission_48h_failover_li_ion_kg"],
            tb_src["summary_findings"]["moon_fission_48h_failover_li_ion_kg"],
        )
        self.assertEqual(
            tb["mars_fission_48h_failover_li_ion_kg"],
            tb_src["summary_findings"]["mars_fission_48h_failover_li_ion_kg"],
        )
        self.assertIsInstance(data["sites_by_id"]["moon-subsurface"]["transient_bus_storage"], dict)
        self.assertIsInstance(data["sites_by_id"]["mars-subsurface"]["transient_bus_storage"], dict)

        # Virtual-cell adapter readiness parity vs CSV & allocation.json
        vc = data["virtual_cell_adapter_readiness"]
        self.assertEqual(vc["evidence_depth_cap"], "in_silico_or_synthetic_only")
        self.assertTrue(vc["all_capped_in_silico_or_synthetic_only"])
        self.assertTrue(vc["all_wet_lab_validation_required"])
        self.assertFalse(vc["clinical_or_therapeutic_authorized"])
        self.assertEqual(vc["counted_toward_empirical_longevity_links"], 0)
        self.assertEqual(vc["total_hook_count"], len(vc_csv_rows))
        self.assertEqual(vc["total_hook_count"], 35)
        self.assertEqual(vc["populated_repo_count"], 6)
        self.assertEqual(vc["canonical_adapter_covered_count"], 9)
        self.assertTrue(vc["all_9_canonical_adapters_covered"])
        self.assertEqual(
            vc["per_repo_counts"],
            alloc["virtual_cell_adapter_readiness"]["per_repo_counts"],
        )
        self.assertEqual(
            vc["per_adapter_counts"],
            alloc["virtual_cell_adapter_readiness"]["per_adapter_counts"],
        )

        # CLI --check and subcommand check both pass
        for cli_args in (["--check"], ["check"]):
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_v2_export.py"), *cli_args],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_validate_v2_overlay_rejects_tampered_boundaries_and_symlinks(self) -> None:
        base = overlay_v2_exp.build_overlay_v2_payload(ROOT)

        for key, bad_val in (
            ("physical_flight_ready", True),
            ("habitability_assessed", True),
            ("sustainability", "assessed"),
            ("non_habitable", False),
            ("gates_status", "RESOLVED"),
        ):
            tampered = copy.deepcopy(base)
            tampered[key] = bad_val
            with self.assertRaises(ValueError):
                overlay_v2_exp.validate_overlay_v2_payload(tampered, ROOT)

        # Virtual-cell cap tampering rejected fail-closed
        for vc_key, bad_val in (
            ("evidence_depth_cap", "E2_target_engagement"),
            ("all_capped_in_silico_or_synthetic_only", False),
            ("all_wet_lab_validation_required", False),
            ("clinical_or_therapeutic_authorized", True),
            ("counted_toward_empirical_longevity_links", 1),
        ):
            tampered_vc = copy.deepcopy(base)
            tampered_vc["virtual_cell_adapter_readiness"][vc_key] = bad_val
            with self.assertRaises(ValueError):
                overlay_v2_exp.validate_overlay_v2_payload(tampered_vc, ROOT)

        # Host path leak rejected
        tampered_path = copy.deepcopy(base)
        tampered_path["disclaimer"] = "Leaked /workspace/secret path"
        with self.assertRaises(ValueError):
            overlay_v2_exp.validate_overlay_v2_payload(tampered_path, ROOT)

        # Temp emit parity & symlink refusal
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_file = tmp_dir / "overlay-v2.json"
            proc_emit = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_v2_export.py"), "emit", "--out", str(out_file)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_emit.returncode, 0, proc_emit.stderr)
            self.assertEqual(out_file.read_bytes(), OVERLAY_V2_JSON_PATH.read_bytes())

            link = tmp_dir / "symlink.json"
            link.symlink_to(out_file)
            proc_link = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_v2_export.py"), "emit", "--out", str(link)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_link.returncode, 0)
            self.assertIn("symlink", proc_link.stderr.lower())

    def test_gdscript_v2_priority_with_v1_fallback_and_safe_format_strings(self) -> None:
        loader_src = DATA_LOADER_GD.read_text(encoding="utf-8")
        hud_src = HUD_GD.read_text(encoding="utf-8")

        # data_loader.gd attempts v2 first and falls back seamlessly to v1
        self.assertIn("res://data/settlement-007-overlay.json", loader_src)
        self.assertIn(overlay_v2_exp.OVERLAY_V2_SCHEMA, loader_src)
        self.assertIn("res://data/settlement-006-overlay.json", loader_src)
        self.assertIn(overlay_v1_exp.OVERLAY_SCHEMA, loader_src)
        v2_pos = loader_src.index("_load_overlay_file(OVERLAY_V2_DATA_PATH")
        v1_pos = loader_src.index("_load_overlay_file(OVERLAY_DATA_PATH")
        self.assertLess(v2_pos, v1_pos, "data_loader.gd must attempt v2 before falling back to v1")
        self.assertIn("func is_overlay_v2() -> bool:", loader_src)
        self.assertIn("func get_overlay_pyrolysis_bosch_trade() -> Dictionary:", loader_src)
        self.assertIn("func get_overlay_transient_bus_trade() -> Dictionary:", loader_src)
        self.assertIn("func get_overlay_virtual_cell_readiness() -> Dictionary:", loader_src)

        # HUD renders v2 sections conditionally while keeping v1 rendering intact
        self.assertIn("SETTLEMENT-007 TRADE STUDY, TRANSIENT BUS & VIRTUAL-CELL OVERLAY", hud_src)
        self.assertIn("SETTLEMENT-006 TRADE STUDY & LEAST-DISPLACEMENT ALLOCATOR v4 OVERLAY", hud_src)
        self.assertIn("DEEP-SPACE >50%% O2 PYROLYSIS / PPA / BOSCH TRADE", hud_src)
        self.assertIn("TRANSIENT FISSION-VS-HYBRID BUS STORAGE", hud_src)
        self.assertIn("VIRTUAL-CELL ADAPTER READINESS", hud_src)
        self.assertIn("if is_v2:", hud_src)
        self.assertIn('"overlayVersion": _data_loader.overlay_version', hud_src)
        self.assertIn('"overlaySchema": _data_loader.overlay_schema', hud_src)

        # Verify no unescaped single % (other than valid format specifiers %s, %d, %.Nf, %%) inside GDScript % format strings
        for lineno, line in enumerate(hud_src.splitlines(), start=1):
            if '" % [' in line or '" % ' in line:
                # Extract the format string before '" %'
                m = re.search(r'"((?:[^"\\]|\\.)*)"\s*%', line)
                if m:
                    fmt_str = m.group(1)
                    cleaned = fmt_str.replace("%%", "")
                    bad_specs = re.findall(r"%(?![sd]|(?:\.\d+)?f)", cleaned)
                    self.assertEqual(
                        bad_specs,
                        [],
                        f"unescaped % in walkthrough_hud.gd line {lineno}: {line!r}",
                    )


if __name__ == "__main__":
    unittest.main()
