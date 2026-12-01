"""Offline tests for the settlement-002 Godot walkthrough JSON exporter."""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from godot_export import (
    WALKTHROUGH_SCHEMA,
    build_walkthrough_scene,
    canonical_walkthrough_json,
    validate_walkthrough_scene,
)

ROOT = Path(__file__).resolve().parent
SCENARIO_PATH = ROOT / "examples" / "settlement-002" / "scenario.json"
BALANCE_PATH = ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
SITE_SUMMARY_CSV_PATH = ROOT / "examples" / "settlement-002" / "balance" / "site-summary.csv"
MULTILEVEL_PATH = ROOT / "examples" / "multilevel-construction-resources.json"
WALKTHROUGH_JSON_PATH = ROOT / "godot" / "data" / "walkthrough-scene.json"

EXPECTED_SITE_IDS = [
    "earth-subsurface",
    "moon-subsurface",
    "mars-subsurface",
    "earth-underwater",
    "orbital-station",
    "satellite-platform",
    "sky-island",
]

EXPECTED_ZONE_IDS = [
    "life-support",
    "farm",
    "fabrication-yard",
    "robotics-bay",
    "drone-ops",
    "bio-lab",
    "gene-editing-evidence",
    "medical-research",
    "neonatal-support-research",
    "training-center",
]

EXPECTED_RESOURCES = [
    "electricity_kwh_per_day",
    "water_l_per_day",
    "floor_area_m2",
    "crew_hours_per_day",
    "robot_hours_per_day",
    "drone_flight_minutes_per_day",
    "oxygen_kg_per_day",
    "consumables_kg_per_day",
    "food_kcal_per_day",
]

CSV_NET_COLUMNS = {
    "electricity_net": "electricity_kwh_per_day",
    "water_net": "water_l_per_day",
    "crew_hours_net": "crew_hours_per_day",
    "robot_hours_net": "robot_hours_per_day",
    "drone_minutes_net": "drone_flight_minutes_per_day",
    "food_kcal_net": "food_kcal_per_day",
}

EXPECTED_BOOKKEEPING_LEVELS = [
    (1, "farm and lighting"),
    (2, "life-support and machinery"),
    (3, "reserves and storage"),
]


class GodotWalkthroughTests(unittest.TestCase):
    def test_build_walkthrough_scene_exports_all_7_sites_10_zones_and_deferred_ship(self) -> None:
        scene = build_walkthrough_scene(ROOT)
        self.assertEqual(scene["schema"], WALKTHROUGH_SCHEMA)
        self.assertEqual(WALKTHROUGH_SCHEMA, "habitat-resource-sandbox/godot-walkthrough-data/1")
        self.assertTrue(scene["synthetic"])
        self.assertEqual(scene["sustainability"], "not_assessed")
        self.assertEqual(scene["scenario_id"], "settlement-002")

        # Exact 7 site IDs in canonical order
        site_ids = [site["site_id"] for site in scene["sites"]]
        self.assertEqual(site_ids, EXPECTED_SITE_IDS)

        # Exact 10 zone IDs with deterministic radial layout coordinates
        zone_ids = [zone["zone_id"] for zone in scene["zones"]]
        self.assertEqual(zone_ids, EXPECTED_ZONE_IDS)
        positions = []
        for zone in scene["zones"]:
            layout = zone["layout"]
            self.assertEqual(layout["kind"], "deterministic_radial")
            self.assertTrue(layout["non_metric_diorama_units"])
            radius = layout["radius"]
            self.assertGreater(radius, 0.0)
            pos = layout["position"]
            self.assertEqual(len(pos), 3)
            self.assertEqual(pos[1], 0.0)
            self.assertTrue(
                math.isclose(math.hypot(pos[0], pos[2]), radius, rel_tol=1e-6, abs_tol=1e-6),
                f"{zone['zone_id']} position {pos} not on radius {radius}",
            )
            positions.append(tuple(pos))
        self.assertEqual(len(set(positions)), 10)
        self.assertEqual(build_walkthrough_scene(ROOT), scene)

        # Cross-check 9 resource balances per site against site-summary.csv
        with SITE_SUMMARY_CSV_PATH.open(newline="", encoding="utf-8") as handle:
            csv_by_site = {row["site_id"]: row for row in csv.DictReader(handle)}
        self.assertEqual(list(csv_by_site.keys()), EXPECTED_SITE_IDS)

        sites_by_id = {site["site_id"]: site for site in scene["sites"]}
        for site_id, site in sites_by_id.items():
            self.assertEqual(list(site["resources"].keys()), EXPECTED_RESOURCES)
            csv_row = csv_by_site[site_id]
            self.assertEqual(site["tier"], csv_row["site_tier"])
            self.assertEqual(site["applicability_counts"]["applicable"], int(csv_row["applicable_repos"]))
            self.assertEqual(site["applicability_counts"]["limited_envelope"], int(csv_row["limited_repos"]))
            self.assertEqual(site["applicability_counts"]["not_applicable"], int(csv_row["not_applicable_repos"]))
            self.assertEqual(site["summary_counts"]["deficit_count"], int(csv_row["deficit_count"]))
            self.assertEqual(site["summary_counts"]["surplus_count"], int(csv_row["surplus_count"]))
            self.assertEqual(
                site["summary_counts"]["unassessed_resource_count"],
                int(csv_row["unassessed_resource_count"]),
            )
            for csv_col, res_name in CSV_NET_COLUMNS.items():
                self.assertTrue(
                    math.isclose(site["resources"][res_name]["net"], float(csv_row[csv_col]), rel_tol=1e-9, abs_tol=1e-6),
                    f"{site_id}.{res_name} net mismatch vs CSV",
                )

            # Every site carries all 10 zone applicability and visual status tokens
            self.assertEqual(set(site["zones"].keys()), set(EXPECTED_ZONE_IDS))
            for zone_id, zstate in site["zones"].items():
                self.assertIn(zstate["applicability"], {"applicable", "limited_envelope", "not_applicable"}, zone_id)
                self.assertIn(
                    zstate["visual_status"],
                    {"surplus", "deficit_or_limited", "evidence_only", "not_applicable"},
                    zone_id,
                )

        # Spot-check all 4 visual status tokens across real site-zone states
        self.assertEqual(sites_by_id["earth-subsurface"]["zones"]["robotics-bay"]["visual_status"], "surplus")
        self.assertEqual(sites_by_id["earth-subsurface"]["zones"]["farm"]["visual_status"], "deficit_or_limited")
        self.assertEqual(sites_by_id["earth-subsurface"]["zones"]["gene-editing-evidence"]["visual_status"], "evidence_only")
        self.assertEqual(sites_by_id["earth-subsurface"]["zones"]["neonatal-support-research"]["visual_status"], "evidence_only")
        self.assertEqual(sites_by_id["moon-subsurface"]["zones"]["drone-ops"]["visual_status"], "not_applicable")
        self.assertEqual(sites_by_id["satellite-platform"]["zones"]["farm"]["visual_status"], "not_applicable")
        self.assertEqual(sites_by_id["satellite-platform"]["zones"]["gene-editing-evidence"]["visual_status"], "not_applicable")

        # Mars oxygen sign flip while Earth and Moon stay in surplus
        earth_o2 = sites_by_id["earth-subsurface"]["resources"]["oxygen_kg_per_day"]
        moon_o2 = sites_by_id["moon-subsurface"]["resources"]["oxygen_kg_per_day"]
        mars_o2 = sites_by_id["mars-subsurface"]["resources"]["oxygen_kg_per_day"]
        self.assertGreater(earth_o2["net"], 0.0)
        self.assertGreater(moon_o2["net"], 0.0)
        self.assertEqual(mars_o2["net"], -0.030005)
        self.assertEqual(mars_o2["status"], "deficit")

        # Deferred deep-space-ship preserved
        self.assertEqual(len(scene["deferred_sites"]), 1)
        self.assertEqual(scene["deferred_sites"][0]["site_id"], "deep-space-ship")
        self.assertEqual(scene["deferred_sites"][0]["status"], "deferred")

    def test_bunker_core_embeds_miniature_fixture_and_bookkeeping_labels(self) -> None:
        scene = build_walkthrough_scene(ROOT)
        bunker_core = scene["bunker_core"]
        self.assertEqual(bunker_core["fixture_kind"], "miniature_consumer_fixture")
        self.assertEqual(bunker_core["internal_m"], [2.0, 1.5, 1.8])

        scale_note = bunker_core["diorama_scale_note"].lower()
        self.assertIn("non-metric", scale_note)
        self.assertIn("not", scale_note)

        # Three bookkeeping levels matching docs/multi-level-bunker.md
        levels = bunker_core["bookkeeping_levels"]
        self.assertEqual(len(levels), 3)
        self.assertEqual(
            [(item["level_index"], item["label"]) for item in levels],
            EXPECTED_BOOKKEEPING_LEVELS,
        )
        for item in levels:
            self.assertTrue(item["bookkeeping_only"])
            self.assertTrue(item["what_label_is_not"].strip())

        # All 15 BG-001..015 remain UNRESOLVED and sustainability remains not_assessed
        expected_gate_ids = [f"BG-{idx:03d}" for idx in range(1, 16)]
        self.assertEqual([g["gate_id"] for g in bunker_core["gates"]], expected_gate_ids)
        self.assertTrue(all(g["status"] == "UNRESOLVED" for g in bunker_core["gates"]))
        self.assertEqual(scene["gates"]["bunker_gates"], bunker_core["gates"])
        self.assertEqual(scene["gates"]["resolved_count"], 0)
        self.assertEqual(scene["gates"]["unresolved_count"], 15)
        self.assertTrue(scene["gates"]["all_unresolved"])

        self.assertEqual(scene["sustainability"], "not_assessed")
        self.assertEqual(bunker_core["sustainability"], "not_assessed")
        self.assertFalse(bunker_core["habitable"])
        self.assertTrue(bunker_core["non_habitable"])
        self.assertTrue(bunker_core["construction_blocked"])
        self.assertFalse(bunker_core["construction_authorized"])
        self.assertFalse(bunker_core["physical_validation_performed"])
        self.assertFalse(bunker_core["habitat_daily_operating_demand_included"])

        # Embedded verbatim miniature consumer fixture summary
        fixture_raw = json.loads(MULTILEVEL_PATH.read_text(encoding="utf-8"))
        embedded = bunker_core["miniature_consumer_fixture"]
        self.assertEqual(embedded["exportId"], fixture_raw["exportId"])
        self.assertEqual(embedded["levelCount"], 3)
        self.assertEqual(embedded["unresolvedGateIds"], ["BG-001", "BG-002"])
        self.assertEqual(embedded["notice"], fixture_raw["notice"])
        self.assertEqual(
            embedded["quantities"]["multilevel"]["totals"]["grossConcreteVolume_m3"],
            fixture_raw["quantities"]["multilevel"]["totals"]["grossConcreteVolume_m3"],
        )
        self.assertEqual(
            embedded["constructionEnergy"]["modeledOnlySubtotal_kWh"],
            fixture_raw["constructionEnergy"]["modeledOnlySubtotal_kWh"],
        )
        self.assertEqual(
            embedded["verticalTransportEnergy"]["modeledOnlyTotal_kWh"],
            fixture_raw["verticalTransportEnergy"]["modeledOnlyTotal_kWh"],
        )

        # SHA-256 provenance recorded for every input file
        inputs_prov = scene["provenance"]["inputs"]
        expected_paths = {
            "scenario_json": SCENARIO_PATH,
            "multisite_balance_json": BALANCE_PATH,
            "site_summary_csv": SITE_SUMMARY_CSV_PATH,
            "multilevel_construction_json": MULTILEVEL_PATH,
        }
        self.assertEqual(set(inputs_prov.keys()), set(expected_paths.keys()))
        for key, path in expected_paths.items():
            raw = path.read_bytes()
            self.assertEqual(inputs_prov[key]["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(inputs_prov[key]["bytes"], len(raw))

    def test_committed_walkthrough_json_byte_matches_and_check_cli_passes(self) -> None:
        scene = build_walkthrough_scene(ROOT)
        validate_walkthrough_scene(scene, ROOT)
        expected_bytes = canonical_walkthrough_json(scene).encode("utf-8")

        self.assertTrue(WALKTHROUGH_JSON_PATH.is_file(), f"Missing {WALKTHROUGH_JSON_PATH}")
        self.assertFalse(WALKTHROUGH_JSON_PATH.is_symlink())
        self.assertEqual(WALKTHROUGH_JSON_PATH.read_bytes(), expected_bytes)

        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "godot_export.py"), "--check"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_validate_walkthrough_scene_rejects_tampered_gate_sustainability_scale_and_provenance(self) -> None:
        base = build_walkthrough_scene(ROOT)

        tampered_gate = copy.deepcopy(base)
        tampered_gate["bunker_core"]["gates"][0]["status"] = "RESOLVED"
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_gate, ROOT)

        tampered_sustain = copy.deepcopy(base)
        tampered_sustain["sustainability"] = "assessed"
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_sustain, ROOT)

        tampered_dims = copy.deepcopy(base)
        tampered_dims["bunker_core"]["internal_m"] = [4.0, 3.0, 2.5]
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_dims, ROOT)

        tampered_scale = copy.deepcopy(base)
        tampered_scale["bunker_core"]["diorama_scale_note"] = "1:1 metric architectural geometry"
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_scale, ROOT)

        tampered_mars = copy.deepcopy(base)
        for site in tampered_mars["sites"]:
            if site["site_id"] == "mars-subsurface":
                site["resources"]["oxygen_kg_per_day"]["net"] = 0.5
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_mars, ROOT)

        tampered_prov = copy.deepcopy(base)
        tampered_prov["provenance"]["inputs"]["scenario_json"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            validate_walkthrough_scene(tampered_prov, ROOT)

    def test_exporter_rejects_csv_mismatch_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            for rel in (
                "examples/settlement-002/scenario.json",
                "examples/settlement-002/balance/multisite-balance.json",
                "examples/settlement-002/balance/site-summary.csv",
                "examples/multilevel-construction-resources.json",
            ):
                dst = tmp_root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / rel, dst)

            self.assertEqual(build_walkthrough_scene(tmp_root)["schema"], WALKTHROUGH_SCHEMA)

            # Corrupt site-summary.csv and confirm cross-verification fails closed
            csv_path = tmp_root / "examples/settlement-002/balance/site-summary.csv"
            csv_path.write_text(
                csv_path.read_text(encoding="utf-8").replace("-844.650014", "999.0"),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                build_walkthrough_scene(tmp_root)

            # CLI --check fails when target file does not exist or mismatches
            missing_out = tmp_root / "missing.json"
            proc_missing = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_export.py"), "--out", str(missing_out), "--check"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_missing.returncode, 0)

            bad_out = tmp_root / "bad.json"
            bad_out.write_text('{"schema": "bad"}\n', encoding="utf-8")
            proc_bad = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_export.py"), "--out", str(bad_out), "--check"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad.returncode, 0)

            # Symlink --out is refused
            target = tmp_root / "real.json"
            target.write_text("{}", encoding="utf-8")
            link = tmp_root / "link.json"
            link.symlink_to(target)
            proc_link = subprocess.run(
                [sys.executable, "-B", str(ROOT / "godot_export.py"), "--out", str(link)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_link.returncode, 0)
            self.assertIn("symlink", proc_link.stderr.lower())


if __name__ == "__main__":
    unittest.main()
