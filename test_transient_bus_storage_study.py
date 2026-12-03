"""Tests for the settlement-007 transient Moon/Mars shared-bus storage study & womb handoff."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import transient_bus_storage_study as tbs

REPO_ROOT = Path(__file__).resolve().parent
STUDY_JSON_PATH = REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.json"
STUDY_CSV_PATH = REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.csv"
WOMB_JSON_PATH = REPO_ROOT / "examples" / "settlement-007" / "transient-bus-womb-input.json"
SIBLING_WOMB_SRC = REPO_ROOT.parent / "artificial-womb-models" / "src"


class TransientBusStorageStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.study, cls.raw_study = tbs.load_strict_json(STUDY_JSON_PATH)
        cls.raw_csv = STUDY_CSV_PATH.read_bytes()
        cls.womb, cls.raw_womb = tbs.load_strict_json(WOMB_JSON_PATH)

    def test_byte_exact_determinism_boundaries_and_zero_workspace_paths(self) -> None:
        rebuilt_study, rebuilt_womb = tbs.build_study_and_womb_input()
        self.assertEqual(tbs.canonical_json_bytes(rebuilt_study), self.raw_study)
        self.assertEqual(tbs.render_csv_bytes(rebuilt_study), self.raw_csv)
        self.assertEqual(tbs.canonical_json_bytes(rebuilt_womb), self.raw_womb)
        self.assertEqual(tbs.validate_study(self.study), [])
        self.assertEqual(tbs.validate_womb_input(self.womb), [])

        # Standing boundaries
        self.assertEqual(self.study["building_gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(self.study["sustainability"], "not_assessed")
        self.assertIs(self.study["habitability_assessed"], False)
        self.assertIs(self.study["physical_flight_ready"], False)
        self.assertIs(self.study["synthetic_illustrative_only"], True)
        self.assertEqual(self.study["owner_review_status"], "pending")

        # Zero /workspace/ host paths
        self.assertNotIn("/workspace/", self.raw_study.decode("utf-8"))
        self.assertNotIn("/workspace/", self.raw_csv.decode("utf-8"))
        self.assertNotIn("/workspace/", self.raw_womb.decode("utf-8"))

    def test_dispatch_energy_conservation_and_architecture_trade_physics(self) -> None:
        by_site = {s["site_id"]: s for s in self.study["sites"]}
        self.assertEqual(set(by_site.keys()), {"moon-subsurface", "mars-subsurface"})
        self.assertEqual(by_site["moon-subsurface"]["cycle_hours"], 708)
        self.assertEqual(by_site["mars-subsurface"]["cycle_hours"], 720)

        for sid, expected_static_mass in (
            ("moon-subsurface", Decimal("104915.722958")),
            ("mars-subsurface", Decimal("56893.07352")),
        ):
            s = by_site[sid]
            self.assertEqual(
                Decimal(s["s6_steady_state_reference"]["static_dark_period_li_ion_pack_mass_kg"]),
                expected_static_mass,
            )
            by_case = {c["case_id"]: c for c in s["cases"]}
            self.assertEqual(len(by_case), 13)

            # Verify energy conservation across every single shared_bus.dispatch() run
            for c in s["cases"]:
                dt = c["dispatch_totals"]
                st = c["storage_sizing"]
                self.assertIs(dt["energy_conservation_verified"], True)
                req = Decimal(dt["requested_kwh"])
                srv = Decimal(dt["served_kwh"])
                uns = Decimal(dt["unserved_kwh"])
                self.assertLessEqual(abs((srv + uns) - req), Decimal("0.00001"))
                lhs = Decimal(st["initial_storage_kwh"]) + Decimal(dt["generation_kwh"])
                rhs = srv + Decimal(st["final_storage_kwh"]) + Decimal(st["overflow_curtailed_kwh"])
                self.assertLessEqual(abs(lhs - rhs), Decimal("0.00002"))

            # Pure PV transient mass exceeds settlement-006 static benchmark due to twilight/ramps
            pv24_mass = Decimal(by_case["pure_pv_li_ion_led_2p4_baseline"]["storage_sizing"]["li_ion_pack_mass_kg"])
            pv40_mass = Decimal(by_case["pure_pv_li_ion_led_4p0_upgrade"]["storage_sizing"]["li_ion_pack_mass_kg"])
            pv40s_mass = Decimal(by_case["pure_pv_li_ion_led_4p0_dark_shed"]["storage_sizing"]["li_ion_pack_mass_kg"])
            self.assertGreater(pv24_mass, expected_static_mass)
            self.assertLess(pv40_mass, pv24_mass)
            self.assertLess(pv40s_mass, pv40_mass)

            # Hybrid 20/25/30 kWe base fission cuts Li-ion mass monotonically vs static & transient pure PV
            m20 = Decimal(by_case["hybrid_20kwe_fission_pv_batt"]["storage_sizing"]["li_ion_pack_mass_kg"])
            m25 = Decimal(by_case["hybrid_25kwe_fission_pv_batt"]["storage_sizing"]["li_ion_pack_mass_kg"])
            m30 = Decimal(by_case["hybrid_30kwe_fission_pv_batt"]["storage_sizing"]["li_ion_pack_mass_kg"])
            self.assertGreater(expected_static_mass, m20)
            self.assertGreater(m20, m25)
            self.assertGreater(m25, m30)
            for cid in (
                "fission_43kwe_n_plus_1",
                "fission_43kwe_scram_24h_24h_batt",
                "fission_43kwe_scram_48h_48h_batt",
                "hybrid_20kwe_fission_pv_batt",
                "hybrid_25kwe_fission_pv_batt",
                "hybrid_30kwe_fission_pv_batt",
                "pure_pv_li_ion_led_2p4_baseline",
                "pure_pv_li_ion_led_4p0_upgrade",
                "pure_pv_li_ion_led_4p0_dark_shed",
            ):
                self.assertEqual(by_case[cid]["dispatch_totals"]["unserved_kwh"], "0")
                self.assertIsNone(by_case[cid]["dispatch_totals"]["first_shortfall_hour"])

            # Scram 48h with 24h battery fails at non-zero hour 384; shedding delays to 391
            scram_fail = by_case["fission_43kwe_scram_48h_24h_batt"]
            scram_shed = by_case["fission_43kwe_scram_48h_24h_batt_shed"]
            self.assertEqual(scram_fail["dispatch_totals"]["first_shortfall_hour"], 384)
            self.assertGreater(scram_shed["dispatch_totals"]["first_shortfall_hour"], 384)
            self.assertIs(scram_fail["support_crossings"]["atmosphere_crossing"], True)

            # Undersized 25 kWe hybrid has non-zero shortfall, yet keeps air & thermal 100% served
            hyb_fail = by_case["hybrid_25kwe_undersized_batt"]
            self.assertGreater(hyb_fail["dispatch_totals"]["first_shortfall_hour"], 0)
            self.assertIs(hyb_fail["support_crossings"]["atmosphere_crossing"], False)
            self.assertIs(hyb_fail["support_crossings"]["thermal_crossing"], False)
            self.assertIs(hyb_fail["support_crossings"]["maintenance_crossing"], True)

    def test_womb_input_features_mutations_and_sibling_habitat_interface_compat(self) -> None:
        self.assertEqual(self.womb["schema"], "synthetic-habitat-support-interface-input/1")
        self.assertEqual(self.womb["source_schema"], "synthetic-habitat-site-comparison/1")
        self.assertEqual(self.womb["days"], 30)
        self.assertEqual(self.womb["duration_hours"], 720)
        self.assertLessEqual(len(self.womb["sites"]), 64)
        self.assertEqual(len(self.womb["sites"]), 28)

        nonzero_shortfall = [
            s["scenario"]
            for s in self.womb["sites"]
            if isinstance(s["autonomy"][0]["first_shortfall_hour"], int)
            and s["autonomy"][0]["first_shortfall_hour"] > 0
        ]
        self.assertGreaterEqual(len(nonzero_shortfall), 8)

        with_unc = [s for s in self.womb["sites"] if "channel_uncertainty" in s["support_interface"]]
        with_missing = [s for s in self.womb["sites"] if "missing_channels" in s["support_interface"]]
        self.assertGreaterEqual(len(with_unc), 20)
        self.assertEqual(len(with_missing), 2)

        # Fail-closed validation checks for missing_channels & channel_uncertainty
        bad_impute = copy.deepcopy(self.womb)
        m_site = next(s for s in bad_impute["sites"] if "missing_channels" in s["support_interface"])
        m_chan = m_site["support_interface"]["missing_channels"][0]
        m_site["support_interface"][m_chan] = False
        self.assertTrue(tbs.validate_womb_input(bad_impute))

        bad_unc = copy.deepcopy(self.womb)
        m_site2 = next(s for s in bad_unc["sites"] if "missing_channels" in s["support_interface"])
        m_chan2 = m_site2["support_interface"]["missing_channels"][0]
        m_site2["support_interface"]["channel_uncertainty"][m_chan2] = 0.05
        self.assertTrue(tbs.validate_womb_input(bad_unc))

        # Direct read-only compatibility smoke test against sibling artificial-womb-models when present
        if (SIBLING_WOMB_SRC / "wombmodels" / "habitat_interface.py").is_file():
            orig_path = list(sys.path)
            sys.path.insert(0, str(SIBLING_WOMB_SRC))
            try:
                from wombmodels.habitat_interface import habitat_interface  # type: ignore[import-not-found]
                with tempfile.TemporaryDirectory() as td:
                    out_dir = Path(td) / "womb_bundle"
                    result = habitat_interface(WOMB_JSON_PATH, out_dir)
                    summary = json.loads((out_dir / "support_interface_summary.json").read_text())
                    self.assertEqual(summary["aggregate"]["n_sites"], 28)
                    self.assertEqual(summary["aggregate"]["n_sites_with_missing_channels"], 2)
                    self.assertEqual(
                        summary["aggregate"]["support_state_counts"]["missing_channel"], 2
                    )
                    self.assertIn("per_site_missing_channels", result["metadata"])
                    self.assertIn("per_site_channel_uncertainty", result["metadata"])
            finally:
                sys.path[:] = orig_path

    def test_cli_check_and_emit_roundtrip(self) -> None:
        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "transient_bus_storage_study.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            out_j = Path(td) / "trans.json"
            out_c = Path(td) / "trans.csv"
            out_w = Path(td) / "womb.json"
            r_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "transient_bus_storage_study.py"),
                    "emit",
                    "--out",
                    str(out_j),
                    "--csv-out",
                    str(out_c),
                    "--womb-out",
                    str(out_w),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_emit.returncode, 0, r_emit.stderr)
            self.assertEqual(out_j.read_bytes(), self.raw_study)
            self.assertEqual(out_c.read_bytes(), self.raw_csv)
            self.assertEqual(out_w.read_bytes(), self.raw_womb)


if __name__ == "__main__":
    unittest.main()
