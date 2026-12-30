"""Offline unit tests for the Habitat Resource Sandbox static web explorer & Pages workflow."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import habitat

ROOT = Path(__file__).resolve().parent


def _load_tool(name: str):
    path = ROOT / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestWebExplorerBundle(unittest.TestCase):
    def test_explorer_data_is_deterministic_and_current(self) -> None:
        builder = _load_tool("build_web_explorer")
        data = builder.build_explorer_data(ROOT)
        rendered = builder.render_json(data)
        tracked_path = ROOT / "web" / "explorer-data.json"
        self.assertTrue(tracked_path.is_file(), "web/explorer-data.json must exist")
        self.assertEqual(tracked_path.read_text(encoding="utf-8"), rendered)
        self.assertEqual(data["sustainability"], "not_assessed")
        self.assertFalse(data["habitability_assessed"])
        self.assertFalse(data["physical_operation_authorized"])
        self.assertEqual(data["bunker_gates_resolved"], 0)
        self.assertEqual(data["bunker_gates_unresolved"], 15)
        self.assertEqual(len(data["walkthrough"]["sites"]), 7)
        self.assertEqual(len(data["walkthrough"]["zones"]), 10)
        self.assertEqual(len(data["pyrolysis_bosch_trade"]["regimes"]), 6)
        self.assertEqual(len(data["transient_bus_study"]["sites"]), 2)
        self.assertEqual(len(data["habitat_24h"]["scenarios"]), 4)

    def test_habitat_24h_reference_vectors_match_python_engine(self) -> None:
        data = json.loads((ROOT / "web" / "explorer-data.json").read_text(encoding="utf-8"))
        scenarios_by_id = {sc["id"]: sc for sc in data["habitat_24h"]["scenarios"]}
        refs = data["habitat_24h"]["python_reference_vectors"]
        for sid, sc in scenarios_by_id.items():
            intr = habitat.compare_interruption(sc, 6, 18, reserve=True, supply="both")
            self.assertAlmostEqual(
                refs[sid]["interrupt_6_18_min_energy_start_kwh"],
                intr["interrupted"]["reserve"]["energy_kwh"]["minimum_initial_stock"],
                places=6,
            )
            self.assertAlmostEqual(
                refs[sid]["interrupt_6_18_min_water_start_l"],
                intr["interrupted"]["reserve"]["water_l"]["minimum_initial_stock"],
                places=6,
            )

    def test_verify_web_bundle_and_staging(self) -> None:
        builder = _load_tool("build_web_explorer")
        verifier = _load_tool("verify_web_bundle")

        res = verifier.verify_web_bundle(root=ROOT, site_dir=ROOT / "web", strict_assets=False, check_workflows=True)
        self.assertEqual(res["status"], "verified")
        self.assertEqual(res["sites"], 7)
        self.assertGreaterEqual(res["pinned_workflow_actions"], 5)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            mock_godot = tmp_root / "godot-web"
            mock_godot.mkdir()
            (mock_godot / "index.html").write_text(
                "<!DOCTYPE html><script>const GODOT_THREADS_ENABLED = false;</script>\n",
                encoding="utf-8",
            )
            for fname in ("index.js", "index.wasm", "index.pck", "index.png"):
                (mock_godot / fname).write_bytes(b"stub")

            staged_dir = tmp_root / "pages-site"
            info = builder.stage_pages_site(
                root=ROOT,
                web_dir=ROOT / "web",
                godot_dir=mock_godot,
                out_dir=staged_dir,
                require_godot=True,
            )
            self.assertTrue(info["godot_staged"])
            strict_res = verifier.verify_web_bundle(
                root=ROOT,
                site_dir=staged_dir,
                strict_assets=True,
                check_workflows=True,
            )
            self.assertEqual(strict_res["status"], "verified")
            self.assertTrue(strict_res["godot_st_verified"])


if __name__ == "__main__":
    unittest.main()
