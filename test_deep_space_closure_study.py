"""Tests for the settlement-006 deep-space radiator & O2 closure study."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import deep_space_closure_study as dsc

REPO_ROOT = Path(__file__).resolve().parent
JSON_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
CSV_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.csv"


class DeepSpaceClosureStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.study, cls.raw_json = dsc.load_strict_json(JSON_PATH)
        cls.raw_csv = CSV_PATH.read_bytes()

    def test_byte_exact_determinism_boundaries_and_zero_workspace_paths(self) -> None:
        rebuilt = dsc.build_study()
        self.assertEqual(dsc.canonical_json_bytes(rebuilt), self.raw_json)
        self.assertEqual(dsc.render_csv_bytes(rebuilt), self.raw_csv)
        self.assertEqual(dsc.validate_study(self.study), [])

        # Standing boundaries
        self.assertIs(self.study["physical_flight_ready"], False)
        self.assertIs(self.study["habitability_assessed"], False)
        self.assertIs(self.study["synthetic_illustrative_only"], True)
        self.assertEqual(self.study["sustainability"], "not_assessed")
        self.assertEqual(self.study["bg_gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(self.study["owner_review_status"], "pending")

        # Zero /workspace/ path leakage
        self.assertNotIn("/workspace/", self.raw_json.decode("utf-8"))
        self.assertNotIn("/workspace/", self.raw_csv.decode("utf-8"))

    def test_passive_radiator_area_mass_and_tsiolkovsky_ripples(self) -> None:
        base = self.study["baseline_inputs"]
        self.assertEqual(base["active_14_repo_primary_heat_load_kw"], "15.360326")
        self.assertEqual(base["active_14_repo_augmented_heat_load_kw"], "18.367228")
        self.assertEqual(base["baseline_dry_mass_m_dry_kg"], "139860")

        prc = self.study["passive_radiator_closure"]
        by_sink = {c["sink_temperature_k"]: c for c in prc["cases"]}
        self.assertEqual(set(by_sink.keys()), {"50", "200", "240"})

        # Exact match against settlement-005 radiator areas
        self.assertEqual(by_sink["50"]["primary_load"]["required_area_m2"], "45.09846")
        self.assertIs(by_sink["50"]["primary_load"]["sufficient_at_50m2"], True)
        self.assertEqual(by_sink["50"]["augmented_with_l4_load"]["required_area_m2"], "53.926833")
        self.assertEqual(by_sink["200"]["primary_load"]["required_area_m2"], "58.23169")
        self.assertEqual(by_sink["200"]["augmented_with_l4_load"]["required_area_m2"], "69.630994")
        self.assertEqual(by_sink["240"]["primary_load"]["required_area_m2"], "84.869968")
        self.assertEqual(by_sink["240"]["augmented_with_l4_load"]["required_area_m2"], "101.483921")

        # Dry-mass penalty range across rho in {5, 8, 10, 12} kg/m^2
        min_dm = Decimal(prc["augmented_delta_dry_mass_min_kg"])
        max_dm = Decimal(prc["augmented_delta_dry_mass_max_kg"])
        self.assertGreater(min_dm, Decimal("19.5"))
        self.assertLess(min_dm, Decimal("20.0"))
        self.assertGreater(max_dm, Decimal("617.0"))
        self.assertLess(max_dm, Decimal("618.5"))
        self.assertEqual(prc["augmented_delta_dry_mass_min_pct_of_m_dry"], "0.014038")
        self.assertEqual(prc["augmented_delta_dry_mass_max_pct_of_m_dry"], "0.441732")

        # 3 sinks x 4 areal masses x 3 Isp x 3 dv = 108 Tsiolkovsky ripple cases
        ripples = prc["tsiolkovsky_wet_mass_ripples"]
        self.assertEqual(len(ripples), 108)
        for rip in ripples:
            dm_dry = Decimal(rip["delta_dry_mass_kg"])
            dm_prop = Decimal(rip["delta_propellant_mass_kg"])
            dm_wet = Decimal(rip["delta_wet_mass_kg"])
            self.assertLessEqual(abs((dm_dry + dm_prop) - dm_wet), Decimal("0.000002"))

    def test_heat_pump_lift_comparison_and_passive_dominance(self) -> None:
        hp = self.study["vapor_compression_heat_pump_comparison"]
        self.assertEqual(hp["cold_source_temperature_k"], "294.15")
        self.assertEqual(hp["carnot_efficiency_fraction"], "0.45")
        self.assertIs(hp["passive_290k_dominates_all_cases"], True)

        by_tr = {c["radiator_temperature_k"]: c for c in hp["cases"]}
        self.assertEqual(set(by_tr.keys()), {"300", "315", "330"})
        # Compressor power ~ +0.81 / +2.89 / +4.97 kW
        self.assertAlmostEqual(float(by_tr["300"]["augmented_compressor_power_kw"]), 0.811742, places=5)
        self.assertAlmostEqual(float(by_tr["315"]["augmented_compressor_power_kw"]), 2.893132, places=5)
        self.assertAlmostEqual(float(by_tr["330"]["augmented_compressor_power_kw"]), 4.974523, places=5)
        for case in by_tr.values():
            for sc in case["sink_comparisons"]:
                self.assertIs(sc["passive_290k_dominates_on_power_and_mass"], True)
                self.assertGreater(Decimal(sc["net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"]), 0)

    def test_o2_closure_stoichiometry_breakeven_tank_only_and_oga_feedback(self) -> None:
        o2 = self.study["o2_closure_trade"]
        stoich = o2["stoichiometric_bounds"]
        self.assertEqual(stoich["max_o2_recoverable_from_co2_kg_per_day"], "16.752118")
        self.assertEqual(stoich["pure_chemical_co2_stoichiometric_ceiling_pct"], "83.095825")
        self.assertEqual(stoich["oga_sabatier_water_makeup_limit_o2_kg_per_day"], "10.08")
        self.assertEqual(stoich["oga_sabatier_water_makeup_limit_pct"], "50")
        self.assertEqual(stoich["oga_sabatier_water_makeup_co2_utilization_pct"], "60.171495")
        self.assertNotIn("h2_limited_sabatier_without_pyrolysis_o2_kg_per_day", stoich)
        self.assertNotIn("h2_limited_sabatier_without_pyrolysis_pct", stoich)
        self.assertNotIn("41.547913", stoich["stoichiometric_note"])
        self.assertIn("min(50%, RQ) = 50%", stoich["stoichiometric_note"])
        self.assertIn("10.08 kg/d", stoich["stoichiometric_note"])
        self.assertIn("60.171495%", stoich["stoichiometric_note"])
        self.assertIn("methane pyrolysis", stoich["stoichiometric_note"])
        self.assertEqual(stoich["min_non_co2_o2_required_at_85pct_kg_per_day"], "0.383882")

        be = o2["water_matched_breakeven"]
        self.assertEqual(be["target_water_75pct_reserve_days"], "258.116556")
        self.assertEqual(be["breakeven_o2_recovery_pct"], "53.878348")

        tank = o2["tank_only_alternative_at_50pct_o2"]
        self.assertEqual(tank["total_extra_dry_mass_kg"], "252.268603")
        self.assertEqual(len(tank["tsiolkovsky_wet_mass_ripples"]), 9)

        sweep = {row["case_id"]: row for row in o2["sweep"]}
        self.assertEqual(len(sweep), 6)
        self.assertEqual(sweep["water_matched_breakeven"]["o2_reserve_days"], "258.116556")
        self.assertEqual(
            sweep["water_matched_breakeven"]["limiting_consumable"], "co_limited_water_and_oxygen"
        )
        self.assertIs(sweep["high_closure_75pct"]["exceeds_pure_co2_stoichiometric_ceiling"], False)
        self.assertIs(sweep["above_co2_stoich_85pct"]["exceeds_pure_co2_stoichiometric_ceiling"], True)
        self.assertEqual(sweep["above_co2_stoich_85pct"]["min_non_co2_o2_required_kg_per_day"], "0.383882")

        # Monotonic docking cargo reduction and monotonic OGA/Sabatier radiator area increase
        cargo90 = [Decimal(row["docking_cargo_90d"]["total_with_15pct_tare_kg"]) for row in o2["sweep"]]
        self.assertEqual(cargo90, sorted(cargo90, reverse=True))
        for idx_spec, expected_spec in enumerate(("7", "9")):
            areas_50k = [
                Decimal(
                    row["oga_sabatier_coupling"][idx_spec]["radiator_feedback_290k"]["50K"][
                        "coupled_required_area_m2"
                    ]
                )
                for row in o2["sweep"]
            ]
            self.assertEqual(
                o2["sweep"][1]["oga_sabatier_coupling"][idx_spec]["specific_energy_kwh_per_kg_o2"],
                expected_spec,
            )
            self.assertEqual(areas_50k, sorted(areas_50k))

    def test_validator_rejects_flipped_boundaries_and_cli_roundtrip(self) -> None:
        bad = copy.deepcopy(self.study)
        bad["physical_flight_ready"] = True
        self.assertTrue(dsc.validate_study(bad))

        bad_ws = copy.deepcopy(self.study)
        bad_ws["disclaimer"] = "leaked /workspace/path"
        self.assertTrue(dsc.validate_study(bad_ws))

        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "deep_space_closure_study.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            out_j = Path(td) / "study.json"
            out_c = Path(td) / "study.csv"
            r_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "deep_space_closure_study.py"),
                    "emit",
                    "--out",
                    str(out_j),
                    "--csv-out",
                    str(out_c),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_emit.returncode, 0, r_emit.stderr)
            self.assertEqual(out_j.read_bytes(), self.raw_json)
            self.assertEqual(out_c.read_bytes(), self.raw_csv)


if __name__ == "__main__":
    unittest.main()
