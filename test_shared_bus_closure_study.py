"""Tests for the settlement-006 6-habitat + satellite shared-bus closure study & womb handoff."""

from __future__ import annotations

import copy
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import shared_bus_closure_study as sbc

REPO_ROOT = Path(__file__).resolve().parent
STUDY_JSON_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
STUDY_CSV_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.csv"
WOMB_JSON_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-womb-input.json"


class SharedBusClosureStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.study, cls.raw_study = sbc.load_strict_json(STUDY_JSON_PATH)
        cls.raw_csv = STUDY_CSV_PATH.read_bytes()
        cls.womb, cls.raw_womb = sbc.load_strict_json(WOMB_JSON_PATH)

    def test_byte_exact_determinism_boundaries_and_zero_workspace_paths(self) -> None:
        rebuilt_study, rebuilt_womb = sbc.build_study_and_womb_input()
        self.assertEqual(sbc.canonical_json_bytes(rebuilt_study), self.raw_study)
        self.assertEqual(sbc.render_csv_bytes(rebuilt_study), self.raw_csv)
        self.assertEqual(sbc.canonical_json_bytes(rebuilt_womb), self.raw_womb)
        self.assertEqual(sbc.validate_study(self.study), [])
        self.assertEqual(sbc.validate_womb_input(self.womb), [])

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

    def test_exact_14_repo_deficits_cea_split_led_levers_and_thermal_coupling(self) -> None:
        by_site = {s["site_id"]: s for s in self.study["sites"]}
        expected_nets = {
            "earth-subsurface": "-832.402514",
            "moon-subsurface": "-828.390716",
            "mars-subsurface": "-828.217892",
            "earth-underwater": "-478.279036",
            "orbital-station": "-207.047819",
            "sky-island": "-233.264401",
            "satellite-platform": "-6.24",
        }
        self.assertEqual(set(by_site.keys()), set(expected_nets.keys()))
        for sid, exp_net in expected_nets.items():
            s = by_site[sid]
            b = s["baseline_electrical_kwh_per_day"]
            self.assertEqual(b["active_14_repo_adjusted_net"], exp_net)

            # Exact demand decomposition conservation
            d = s["demand_decomposition_kwh_per_day"]
            parts = (
                Decimal(d["cea_dehumidification"])
                + Decimal(d["cea_leds"])
                + Decimal(d["cea_other_indoor_pumps_controls_coldroom"])
                + Decimal(d["cea_machinery_or_indoor_humanoid_residual"])
                + Decimal(d["habitat_base_life_support"])
                + Decimal(d["other_active_repos_subtotal"])
            )
            self.assertEqual(parts, Decimal(b["active_14_repo_adjusted_demand"]))

            # +8% thermal-rejection coupling check
            t = s["thermal_rejection_coupling"]
            self.assertEqual(t["coupling_kwh_per_rejected_kwh"], "0.08")
            dem = Decimal(b["active_14_repo_adjusted_demand"])
            expected_coupled = (dem * Decimal("1.08")).quantize(Decimal("0.000001"))
            self.assertLessEqual(
                abs(Decimal(t["coupled_total_demand_kwh_per_day"]) - expected_coupled),
                Decimal("0.000002"),
            )

        # CEA 1.0x dehumidification (36.87-37.97% at 1.0x; 28.93-37.97% across 6) & LEDs (18.80-19.36% at 1.0x; 14.76-19.36% across 6)
        sf = self.study["summary_findings"]
        dehum_min, dehum_max = [Decimal(x) for x in sf["cea_1x_dehumidification_share_of_demand_pct_range"]]
        self.assertGreater(dehum_min, Decimal("36.5"))
        self.assertLess(dehum_max, Decimal("38.5"))
        led_min, led_max = [Decimal(x) for x in sf["cea_leds_share_of_demand_pct_range_across_6_habitats"]]
        self.assertAlmostEqual(float(led_min), 14.756573, places=4)
        self.assertAlmostEqual(float(led_max), 19.362638, places=4)
        kt = sf["key_takeaway"]
        self.assertIn("three 1.0x subsurface habitats", kt)
        self.assertIn("36.87004-37.965957%", kt)
        self.assertIn("28.934458-37.965957%", kt)
        self.assertIn("18.803721-19.362638%", kt)
        self.assertIn("14.756573-19.362638%", kt)
        self.assertIn("uncoupled electrical deficit", kt)

        # Womb input remains byte-exact pinned for artificial-womb-models
        self.assertEqual(len(self.raw_womb), 21522)
        self.assertEqual(
            sbc.sha256_bytes(self.raw_womb),
            "65369136972a829e452bd9c7ebedd6944e25ca7f573c1a20d3eff4e41eb4cd55",
        )

        # LED-only at 3.5-4.0 umol/J closes only 6-9%
        c35_min, _ = [Decimal(x) for x in sf["led_only_3p5_umol_j_deficit_closed_pct_range"]]
        _, c40_max = [Decimal(x) for x in sf["led_only_4p0_umol_j_deficit_closed_pct_range"]]
        self.assertGreater(c35_min, Decimal("6.0"))
        self.assertLess(c40_max, Decimal("9.0"))

        # Moon 354h & Mars 192h fission sizing (~36-38 kWe incremental coupled)
        moon_g = by_site["moon-subsurface"]["generation_and_storage_sizing"]
        mars_g = by_site["mars-subsurface"]["generation_and_storage_sizing"]
        self.assertEqual(moon_g["dark_period_hours"], "354")
        self.assertEqual(mars_g["dark_period_hours"], "192")
        self.assertGreater(Decimal(moon_g["coupled_incremental_continuous_kwe"]), Decimal("36"))
        self.assertLess(Decimal(moon_g["coupled_incremental_continuous_kwe"]), Decimal("38"))
        self.assertGreater(Decimal(mars_g["coupled_incremental_continuous_kwe"]), Decimal("36"))
        self.assertLess(Decimal(mars_g["coupled_incremental_continuous_kwe"]), Decimal("38"))
        self.assertGreater(Decimal(moon_g["dark_period_li_ion_pack_mass_kg"]), Decimal("100000"))
        self.assertGreater(Decimal(mars_g["dark_period_li_ion_pack_mass_kg"]), Decimal("55000"))

    def test_womb_input_conforms_strictly_and_validator_rejects_mutations(self) -> None:
        self.assertEqual(self.womb["schema"], "synthetic-habitat-support-interface-input/1")
        self.assertEqual(self.womb["source_schema"], "synthetic-habitat-site-comparison/1")
        self.assertEqual(self.womb["days"], 30)
        self.assertEqual(self.womb["duration_hours"], 720)
        self.assertIs(self.womb["oxygen_makeup_enabled"], True)
        self.assertEqual(len(self.womb["sites"]), 20)

        by_scen = {s["scenario"]: s for s in self.womb["sites"]}
        for sid in ("earth-subsurface", "moon-subsurface", "mars-subsurface", "earth-underwater", "orbital-station", "sky-island"):
            base = by_scen[f"{sid}_baseline_unmitigated"]["support_interface"]
            led = by_scen[f"{sid}_led_only_4p0"]["support_interface"]
            closed = by_scen[f"{sid}_bus_closed"]["support_interface"]
            self.assertGreater(base["shortfall_ratio"], 0.0)
            self.assertLess(base["service_fraction"], 1.0)
            self.assertIs(base["thermal_crossing"], True)
            # LED-only still fails to clear shortfall
            self.assertGreater(led["shortfall_ratio"], 0.0)
            self.assertLess(led["shortfall_ratio"], base["shortfall_ratio"])
            # Bus-closed reaches nominal dimensionless support state
            self.assertEqual(closed["service_fraction"], 1.0)
            self.assertEqual(closed["shortfall_ratio"], 0.0)
            self.assertIs(closed["reserve_crossing"], False)
            self.assertIs(closed["thermal_crossing"], False)

        # Womb validator rejections
        bad_schema = copy.deepcopy(self.womb)
        bad_schema["schema"] = "wrong/1"
        self.assertTrue(sbc.validate_womb_input(bad_schema))

        bad_dur = copy.deepcopy(self.womb)
        bad_dur["duration_hours"] = 100
        self.assertTrue(sbc.validate_womb_input(bad_dur))

        bad_extra = copy.deepcopy(self.womb)
        bad_extra["sites"][0]["extra_key"] = True
        self.assertTrue(sbc.validate_womb_input(bad_extra))

        bad_range = copy.deepcopy(self.womb)
        bad_range["sites"][0]["support_interface"]["service_fraction"] = 1.5
        self.assertTrue(sbc.validate_womb_input(bad_range))

        bad_ws = copy.deepcopy(self.womb)
        bad_ws["scope"]["note"] = "contains /workspace/leak"
        self.assertTrue(sbc.validate_womb_input(bad_ws))

    def test_cli_check_and_emit_roundtrip(self) -> None:
        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "shared_bus_closure_study.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            out_j = Path(td) / "bus.json"
            out_c = Path(td) / "bus.csv"
            out_w = Path(td) / "womb.json"
            r_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "shared_bus_closure_study.py"),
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
