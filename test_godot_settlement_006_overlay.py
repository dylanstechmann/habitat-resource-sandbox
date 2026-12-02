"""Offline tests for the zero-breakage settlement-006 Godot 3D overlay sidecar."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import godot_overlay_export as overlay_exp

ROOT = Path(__file__).resolve().parent
WALKTHROUGH_SCENE_PATH = ROOT / "godot" / "data" / "walkthrough-scene.json"
OVERLAY_JSON_PATH = ROOT / "godot" / "data" / "settlement-006-overlay.json"
DATA_LOADER_GD = ROOT / "godot" / "scripts" / "data_loader.gd"
HUD_GD = ROOT / "godot" / "scripts" / "walkthrough_hud.gd"

EXPECTED_WALKTHROUGH_SHA256 = (
    "728166fef3ada24208fed92fd4f2340f0cccafbd2b35401d3f44012efc438fc9"
)
EXPECTED_WALKTHROUGH_BYTES = 214399


class GodotSettlement006OverlayTests(unittest.TestCase):
    def test_walkthrough_scene_json_remains_byte_untouched(self) -> None:
        raw = WALKTHROUGH_SCENE_PATH.read_bytes()
        self.assertEqual(len(raw), EXPECTED_WALKTHROUGH_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED_WALKTHROUGH_SHA256)

    def test_overlay_export_check_cli_and_schema_invariants(self) -> None:
        self.assertTrue(OVERLAY_JSON_PATH.is_file())
        self.assertFalse(OVERLAY_JSON_PATH.is_symlink())

        raw = OVERLAY_JSON_PATH.read_bytes()
        self.assertNotIn(b"\r\n", raw, "overlay JSON must use LF line endings")
        self.assertNotIn(b"/workspace/", raw, "overlay JSON must not leak host /workspace/ paths")

        data = json.loads(raw.decode("utf-8"))
        overlay_exp.validate_overlay_payload(data, ROOT)

        self.assertEqual(data["schema"], overlay_exp.OVERLAY_SCHEMA)
        self.assertEqual(data["scenario_id"], "settlement-006")
        self.assertTrue(data["synthetic"])
        self.assertEqual(data["sustainability"], "not_assessed")
        self.assertFalse(data["physical_flight_ready"])
        self.assertFalse(data["habitability_assessed"])
        self.assertTrue(data["non_habitable"])
        self.assertTrue(data["construction_blocked"])
        self.assertEqual(data["gates_status"], "BG-001..015 UNRESOLVED")

        # Allocator v4 stationary-first summary & savings
        av4 = data["allocator_v4"]
        self.assertEqual(av4["primary_tie_break_mode"], "prefer_non_humanoid_stationary_first")
        self.assertEqual(av4["legacy_comparison_tie_break_mode"], "standard")
        self.assertEqual(av4["active_repo_count"], 14)
        self.assertEqual(av4["retired_repo_count"], 6)
        self.assertEqual(av4["site_count"], 9)
        self.assertEqual(av4["task_definition_count"], 77)
        self.assertEqual(av4["task_unit_count"], 283)
        self.assertEqual(av4["unallocated_hours"], "0")
        self.assertTrue(av4["stationary_first_invariants"]["zero_fabrication_bay_to_humanoid_displacement"])
        self.assertEqual(
            av4["stationary_first_invariants"]["fabrication_bay_invariant_hours_per_week"],
            "80.652354",
        )
        self.assertEqual(
            av4["stationary_first_invariants"]["humanoid_targeted_and_full_hours_per_week"],
            "295.5",
        )
        savings = {
            sc["scenario_name"]: sc["charging_saved_vs_legacy_kwh_per_week"]
            for sc in av4["legacy_comparison_scenarios"]
        }
        self.assertEqual(
            savings,
            {
                "baseline_r0": "65",
                "post_cap_inc_same_fleet": "0",
                "post_cap_inc_targeted_fleet_relief": "6",
                "post_cap_inc_full_fleet_relief": "102",
            },
        )

        # Longevity summary
        lon = av4["longevity_summary"]
        self.assertEqual(lon["unique_link_count"], 39)
        self.assertEqual(lon["owner_review_pending_count"], 34)
        self.assertEqual(lon["owner_reviewed_count"], 0)
        self.assertEqual(lon["owner_review_not_applicable_count"], 5)
        self.assertEqual(lon["covered_hallmark_count"], 12)
        self.assertEqual(lon["non_thin_hallmark_count"], 7)
        self.assertEqual(lon["thin_hallmark_count"], 5)
        self.assertEqual(lon["e4_claimed_hallmark_count"], 0)

        # Per-site 6-habitat bus closure & deep-space trade points
        self.assertEqual(len(data["sites"]), 9)
        self.assertEqual(data["bus_closure_summary"]["enclosed_habitat_count"], 6)
        for enclosed_site in (
            "earth-subsurface",
            "moon-subsurface",
            "mars-subsurface",
            "earth-underwater",
            "orbital-station",
            "sky-island",
        ):
            entry = data["sites_by_id"][enclosed_site]
            self.assertTrue(entry["in_walkthrough_diorama"])
            self.assertIsInstance(entry["bus_closure"], dict)
            self.assertTrue(entry["bus_closure"]["is_enclosed_habitat"])

        ds = data["deep_space_trade"]
        self.assertFalse(ds["physical_flight_ready"])
        self.assertFalse(ds["habitability_assessed"])
        self.assertTrue(ds["passive_290k_dominates_heat_pump"])
        self.assertEqual(ds["o2_water_matched_breakeven_pct"], "53.878348")
        self.assertEqual(ds["o2_stoichiometric_ceiling_pct"], "83.095825")
        self.assertEqual(len(ds["passive_cases"]), 3)
        self.assertEqual(len(ds["o2_sweep"]), 6)

        # CLI --check and subcommand check both pass
        for cli_args in (["--check"], ["check"]):
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_export.py"), *cli_args],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_validate_overlay_rejects_tampered_boundaries_and_symlinks(self) -> None:
        base = overlay_exp.build_overlay_payload(ROOT)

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
                overlay_exp.validate_overlay_payload(tampered, ROOT)

        tampered_path = copy.deepcopy(base)
        tampered_path["disclaimer"] = "Leaked /workspace/secret path"
        with self.assertRaises(ValueError):
            overlay_exp.validate_overlay_payload(tampered_path, ROOT)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_file = tmp_dir / "overlay.json"
            proc_emit = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_export.py"), "emit", "--out", str(out_file)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_emit.returncode, 0, proc_emit.stderr)
            self.assertEqual(out_file.read_bytes(), OVERLAY_JSON_PATH.read_bytes())

            link = tmp_dir / "symlink.json"
            link.symlink_to(out_file)
            proc_link = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_overlay_export.py"), "emit", "--out", str(link)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_link.returncode, 0)
            self.assertIn("symlink", proc_link.stderr.lower())

    def test_gdscript_wiring_for_optional_overlay_and_guarded_bridge(self) -> None:
        loader_src = DATA_LOADER_GD.read_text(encoding="utf-8")
        hud_src = HUD_GD.read_text(encoding="utf-8")

        # Optional overlay loading in data_loader.gd (graceful no-op if absent)
        self.assertIn("res://data/settlement-006-overlay.json", loader_src)
        self.assertIn(overlay_exp.OVERLAY_SCHEMA, loader_src)
        self.assertIn("func load_optional_overlay(", loader_src)
        self.assertIn("if not FileAccess.file_exists(path):\n\t\treturn false", loader_src)
        self.assertIn("var has_overlay: bool = false", loader_src)

        # HUD button, hotkey KEY_O, toggle methods, and guarded web bridge
        self.assertIn("Trade Study [O]", hud_src)
        self.assertIn("KEY_O", hud_src)
        self.assertIn("func toggle_overlay(", hud_src)
        self.assertIn("func set_overlay_open(", hud_src)
        self.assertIn('"overlayAvailable": _data_loader.has_overlay', hud_src)
        self.assertIn('"overlayOpen": _overlay_open', hud_src)
        self.assertIn("js_obj.toggleOverlay = cb_overlay", hud_src)
        self.assertIn('OS.has_feature("web")', hud_src)
        self.assertIn("JavaScriptBridge.get_interface(", hud_src)

        # Ensure no unescaped single % in GDScript % format lines
        self.assertNotIn("(+8% thermal)", hud_src)
        self.assertIn("(+8%% thermal)", hud_src)


if __name__ == "__main__":
    unittest.main()
