"""Tests for the settlement-007 deep-space >50% O2 pyrolysis / PPA / Bosch trade study."""

from __future__ import annotations

import copy
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import deep_space_o2_pyrolysis_study as dpo

REPO_ROOT = Path(__file__).resolve().parent
JSON_PATH = REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json"
CSV_PATH = REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.csv"


class DeepSpaceO2PyrolysisStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.study, cls.raw_json = dpo.load_strict_json(JSON_PATH)
        cls.raw_csv = CSV_PATH.read_bytes()

    def test_byte_exact_determinism_source_pin_and_boundaries(self) -> None:
        rebuilt = dpo.build_study()
        self.assertEqual(dpo.canonical_json_bytes(rebuilt), self.raw_json)
        self.assertEqual(dpo.render_csv_bytes(rebuilt), self.raw_csv)
        self.assertEqual(dpo.validate_study(self.study), [])

        # Standing boundaries
        self.assertIs(self.study["physical_flight_ready"], False)
        self.assertIs(self.study["habitability_assessed"], False)
        self.assertIs(self.study["synthetic_illustrative_only"], True)
        self.assertEqual(self.study["sustainability"], "not_assessed")
        self.assertEqual(self.study["bg_gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(self.study["owner_review_status"], "pending")

        # Exact settlement-006 pin
        pin = self.study["source_pins"]["examples/settlement-006/deep-space-radiator-o2-closure.json"]
        self.assertEqual(pin["bytes"], 110129)
        self.assertEqual(
            pin["sha256"],
            "b1bf34a7712a2a0507f8b34c53a48408ff60173cffa70f97eca0225ade607fa6",
        )
        self.assertIs(pin["modified"], False)

        # Baseline inputs & passive 290 K fluxes match settlement-006
        base = self.study["baseline_inputs"]
        self.assertEqual(base["residents"], 24)
        self.assertEqual(base["crew_o2_demand_kg_per_day"], "20.16")
        self.assertEqual(base["crew_co2_generation_kg_per_day"], "23.04")
        self.assertEqual(base["molar_rq_8dp"], "0.83095825")
        self.assertEqual(base["max_o2_recoverable_from_co2_kg_per_day"], "16.752118")
        self.assertEqual(base["water_75pct_reserve_days"], "258.116556")
        self.assertEqual(base["active_14_repo_augmented_heat_load_kw"], "18.367228")
        self.assertEqual(base["s6_tank_only_50pct_extra_dry_mass_258d_kg"], "252.268603")
        self.assertEqual(
            base["passive_290k_fluxes_w_per_m2"],
            {"50K": "340.595349", "200K": "263.779496", "240K": "180.986585"},
        )

        # Zero /workspace/ path leakage
        self.assertNotIn("/workspace/", self.raw_json.decode("utf-8"))
        self.assertNotIn("/workspace/", self.raw_csv.decode("utf-8"))

    def test_exact_six_regime_iupac_stoichiometry_and_ppa_infeasibility(self) -> None:
        by_reg = {r["regime_id"]: r for r in self.study["regimes"]}
        self.assertEqual(len(by_reg), 6)

        def _arch(reg_id: str, arch_id: str) -> dict[str, object]:
            return next(
                a for a in by_reg[reg_id]["architectures"] if a["architecture_id"] == arch_id
            )

        # (a) 50.0% OGA+Sabatier
        reg_a = by_reg["regime_a_sabatier_50pct"]
        self.assertEqual(reg_a["o2_recovery_pct"], "50")
        self.assertEqual(reg_a["recovered_o2_total_kg_per_day"], "10.08")
        self.assertEqual(reg_a["co2_utilization_pct"], "60.171495")
        self.assertEqual(reg_a["required_ch4_h2_recovery_pct_alpha"], "0")
        a_base = _arch("regime_a_sabatier_50pct", "oga_sabatier_baseline")["stoichiometry"]
        self.assertEqual(a_base["solid_carbon_kg_per_day"], "0")
        self.assertEqual(a_base["ch4_vented_kg_per_day"], "5.053564")

        # (b) 53.878348% water-matched
        reg_b = by_reg["regime_b_water_matched_53p88pct"]
        self.assertEqual(reg_b["o2_recovery_pct"], "53.878348")
        self.assertEqual(reg_b["recovered_o2_total_kg_per_day"], "10.861875")
        self.assertEqual(reg_b["co2_utilization_pct"], "64.838815")
        self.assertEqual(reg_b["required_ch4_h2_recovery_pct_alpha"], "14.396686")
        self.assertEqual(reg_b["required_ppa_ch4_split_pct"], "19.195581")
        b_ppa = _arch("regime_b_water_matched_53p88pct", "sabatier_plus_ppa")
        self.assertIs(b_ppa["feasible"], True)
        self.assertEqual(b_ppa["stoichiometry"]["solid_carbon_kg_per_day"], "0")
        self.assertEqual(b_ppa["stoichiometry"]["c2h2_vented_kg_per_day"], "0.848278")
        b_mode_a = _arch("regime_b_water_matched_53p88pct", "sabatier_plus_ch4_pyrolysis_mode_a")
        self.assertEqual(b_mode_a["stoichiometry"]["solid_carbon_kg_per_day"], "0.586951")
        self.assertEqual(b_mode_a["stoichiometry"]["solid_carbon_180d_kg"], "105.651205")

        # (c1) 75.0%
        reg_c1 = by_reg["regime_c1_high_closure_75pct"]
        self.assertEqual(reg_c1["recovered_o2_total_kg_per_day"], "15.12")
        self.assertEqual(reg_c1["required_ch4_h2_recovery_pct_alpha"], "66.666667")
        self.assertEqual(reg_c1["required_ppa_ch4_split_pct"], "88.888889")
        c1_mode_a = _arch("regime_c1_high_closure_75pct", "sabatier_plus_ch4_pyrolysis_mode_a")
        self.assertEqual(c1_mode_a["stoichiometry"]["solid_carbon_kg_per_day"], "3.783512")
        self.assertEqual(c1_mode_a["stoichiometry"]["solid_carbon_180d_kg"], "681.032229")

        # (c-PPA) 80.0% full PPA ceiling
        reg_cppa = by_reg["regime_c_ppa_ceiling_80pct"]
        self.assertEqual(reg_cppa["recovered_o2_total_kg_per_day"], "16.128")
        self.assertEqual(reg_cppa["required_ch4_h2_recovery_pct_alpha"], "75")
        self.assertEqual(reg_cppa["required_ppa_ch4_split_pct"], "100")
        cppa = _arch("regime_c_ppa_ceiling_80pct", "sabatier_plus_ppa")
        self.assertIs(cppa["feasible"], True)
        self.assertEqual(cppa["stoichiometry"]["solid_carbon_kg_per_day"], "0")
        self.assertEqual(cppa["stoichiometry"]["c2h2_vented_kg_per_day"], "6.561641")
        self.assertEqual(cppa["stoichiometry"]["ch4_vented_kg_per_day"], "0")

        # (c2) 83.095825% pure chemical CO2 ceiling -> PPA INFEASIBLE
        reg_c2 = by_reg["regime_c2_co2_stoich_ceiling_83p10pct"]
        self.assertEqual(reg_c2["o2_recovery_pct"], "83.095825")
        self.assertEqual(reg_c2["recovered_o2_total_kg_per_day"], "16.752118")
        self.assertEqual(reg_c2["co2_utilization_pct"], "100")
        self.assertEqual(reg_c2["required_ch4_h2_recovery_pct_alpha"], "79.657011")
        self.assertIs(reg_c2["ppa_stoichiometrically_feasible"], False)
        c2_ppa = _arch("regime_c2_co2_stoich_ceiling_83p10pct", "sabatier_plus_ppa")
        self.assertIs(c2_ppa["feasible"], False)
        c2_mode_a = _arch("regime_c2_co2_stoich_ceiling_83p10pct", "sabatier_plus_ch4_pyrolysis_mode_a")
        self.assertEqual(c2_mode_a["stoichiometry"]["solid_carbon_kg_per_day"], "5.008739")
        self.assertEqual(c2_mode_a["stoichiometry"]["solid_carbon_180d_kg"], "901.572941")
        c2_mode_b = _arch("regime_c2_co2_stoich_ceiling_83p10pct", "standalone_bosch_mode_b")
        self.assertEqual(c2_mode_b["stoichiometry"]["solid_carbon_kg_per_day"], "6.287882")
        self.assertEqual(c2_mode_b["stoichiometry"]["solid_carbon_180d_kg"], "1131.818699")

        # (d) 85.0% hybrid chemical + non-CO2 O2
        reg_d = by_reg["regime_d_hybrid_85pct"]
        self.assertEqual(reg_d["recovered_o2_total_kg_per_day"], "17.136")
        self.assertIs(reg_d["exceeds_pure_co2_stoichiometric_ceiling"], True)
        self.assertEqual(reg_d["min_non_co2_o2_required_kg_per_day"], "0.383882")
        self.assertEqual(reg_d["min_non_co2_h2o_equivalent_kg_per_day"], "0.43225")
        self.assertEqual(reg_d["coupled_transit_endurance_days"], "258.116556")
        self.assertEqual(reg_d["limiting_consumable"], "water")
        self.assertIs(reg_d["ppa_stoichiometrically_feasible"], False)

    def test_radiator_monotonicity_dry_mass_breakeven_and_cli_roundtrip(self) -> None:
        by_reg = {r["regime_id"]: r for r in self.study["regimes"]}
        for reg in self.study["regimes"]:
            for arch in reg["architectures"]:
                if not arch["feasible"]:
                    continue
                self.assertIs(arch["stoichiometry"]["atom_conservation_verified"], True)
                rad = arch["power_and_thermal_sensitivity"][0]["passive_290k_radiator_delta"]
                a50 = Decimal(rad["50K"]["incremental_radiator_area_delta_m2"])
                a200 = Decimal(rad["200K"]["incremental_radiator_area_delta_m2"])
                a240 = Decimal(rad["240K"]["incremental_radiator_area_delta_m2"])
                self.assertLessEqual(a50, a200)
                self.assertLessEqual(a200, a240)

        # At 53.88%, partial PPA beats 252.27 kg tank-only over 258.12 d at 50 K while Mode B never breaks even
        b_archs = {a["architecture_id"]: a for a in by_reg["regime_b_water_matched_53p88pct"]["architectures"]}
        ppa_50k = b_archs["sabatier_plus_ppa"]["dry_mass_breakeven"]["by_radiator_sink"]["50K"]
        self.assertLess(
            Decimal(ppa_50k["horizons"]["258p12d_water_matched"]["total_incremental_dry_mass_kg"]),
            Decimal("252.268603"),
        )
        bosch_50k = b_archs["standalone_bosch_mode_b"]["dry_mass_breakeven"]["by_radiator_sink"]["50K"]
        self.assertIsNone(bosch_50k["breakeven_days_vs_50pct_tanked_o2"])

        bad = copy.deepcopy(self.study)
        bad["physical_flight_ready"] = True
        self.assertTrue(dpo.validate_study(bad))

        res = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "deep_space_o2_pyrolysis_study.py"), "check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("OK:", res.stdout)

        with tempfile.TemporaryDirectory() as td:
            out_j = Path(td) / "trade.json"
            out_c = Path(td) / "trade.csv"
            r_emit = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "deep_space_o2_pyrolysis_study.py"),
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
