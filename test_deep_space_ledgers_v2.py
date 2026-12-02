"""Unit tests for deep_space_ledgers_v2.py and examples/settlement-004/deep-space-ship-ledgers-v2.{json,csv}."""

from __future__ import annotations

import copy
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import deep_space_ledgers_v2 as dsl2

REPO_ROOT = Path(__file__).resolve().parent
BOUNDARY_PATH = REPO_ROOT / "examples" / "spaceship-concept-boundary.json"
V1_PATH = REPO_ROOT / "examples" / "deep-space-ship-ledgers.json"
V2_JSON_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
V2_CSV_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.csv"

PINNED_BOUNDARY_SHA256 = "5ffe222f2f3343e3e4473f19df1f0007c89e319fa5b9a50ce6b675526c5e7cbb"
PINNED_V1_SHA256 = "9135e5029572eea39c0cb2b5b277f8c2e96e4a3411ccfa0e0e36e0391ff54ce8"
PINNED_V2_JSON_SHA256 = "a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9"
PINNED_V2_JSON_BYTES = 49884
PINNED_V2_CSV_SHA256 = "d74f01ba36f5a07f094bfa60ea0c5212a9f37fa6e86b2c90c53f2304d7dad22a"
PINNED_V2_CSV_BYTES = 12886


class DeepSpaceLedgersV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.boundary_doc, cls.boundary_sha, cls.boundary_missing = dsl2.extract_boundary_metadata(BOUNDARY_PATH)
        cls.v1_doc, cls.v1_sha = dsl2.extract_v1_metadata(V1_PATH)
        cls.doc, cls.json_raw = dsl2.load_strict_json(V2_JSON_PATH)
        cls.csv_raw = V2_CSV_PATH.read_bytes()

    def test_top_level_flags_boundary_and_v1_pins(self) -> None:
        self.assertEqual(self.boundary_sha, PINNED_BOUNDARY_SHA256)
        self.assertEqual(self.v1_sha, PINNED_V1_SHA256)
        self.assertEqual(self.doc["schema"], "deep-space-ship-ledgers/2")
        self.assertEqual(self.doc["boundary_ref"], "examples/spaceship-concept-boundary.json")
        self.assertEqual(self.doc["boundary_sha256"], PINNED_BOUNDARY_SHA256)
        self.assertEqual(self.doc["v1_ledgers_ref"], "examples/deep-space-ship-ledgers.json")
        self.assertEqual(self.doc["v1_ledgers_sha256"], PINNED_V1_SHA256)

        self.assertEqual(self.doc["ledgers_total_required"], 5)
        self.assertEqual(self.doc["ledgers_present"], 5)
        self.assertEqual(
            self.doc["implemented_ledgers"],
            [item["id"] for item in self.boundary_missing],
        )
        self.assertEqual(self.doc["still_missing"], [])
        self.assertIs(self.doc["boundary_ledgers_complete"], True)
        self.assertIs(self.doc["comparative_ledger_ready"], True)
        self.assertIs(self.doc["physical_flight_ready"], False)
        self.assertIs(self.doc["habitability_assessed"], False)
        self.assertEqual(self.doc["sustainability"], "not_assessed")
        self.assertIs(self.doc["synthetic"], True)
        self.assertEqual(
            dsl2.validate_ledgers_v2(self.doc, self.boundary_doc, self.boundary_sha, self.v1_doc, self.v1_sha),
            [],
        )

    def test_v1_parity_for_radiator_and_zero_isru(self) -> None:
        rad_v1 = self.v1_doc["ledgers"]["deep_space_radiator_sink"]
        rad_v2 = self.doc["ledgers"]["deep_space_radiator_sink"]
        self.assertEqual(rad_v2["planetary_conduction_w"], 0)
        self.assertIs(type(rad_v2["planetary_conduction_w"]), int)
        self.assertEqual(
            [c["required_area_m2"] for c in rad_v2["sink_temperature_sensitivity"]],
            [c["required_area_m2"] for c in rad_v1["sink_temperature_sensitivity"]],
        )

        isru_v1 = self.v1_doc["ledgers"]["zero_local_isru_collection"]
        isru_v2 = self.doc["ledgers"]["zero_local_isru_collection"]
        for field in ("local_water_l_per_hour", "local_o2_kg_per_hour", "local_regolith_kg_per_hour"):
            self.assertIs(type(isru_v2[field]), int)
            self.assertEqual(isru_v2[field], 0)
        self.assertEqual(isru_v2["primary_reserve_summary"], isru_v1["primary_reserve_summary"])
        self.assertEqual(isru_v2["declared_tank_reserves"]["tanked_water_kg"], 12000.0)
        self.assertEqual(isru_v2["declared_tank_reserves"]["tanked_o2_kg"], 2400.0)

    def test_tsiolkovsky_exact_identity_monotonicity_and_manifests(self) -> None:
        prop = self.doc["ledgers"]["tanked_propellant_and_consumable_resupply_mass"]
        self.assertEqual(prop["standard_gravity_g0_exact_str"], "9.80665")
        self.assertEqual(prop["standard_gravity_g0_m_s2"], 9.80665)

        man = prop["dry_mass_manifest"]
        m_dry = Decimal(str(man["total_dry_mass_m_dry_kg"]))
        self.assertEqual(m_dry, Decimal("139860.0"))
        self.assertEqual(sum(Decimal(str(it["mass_kg"])) for it in man["items"]), m_dry)

        # Direct rocket-equation identity check
        by_mode_dv: dict[tuple[str, float], dict[str, object]] = {}
        for row in prop["propellant_sensitivity"]:
            dv = Decimal(str(row["delta_v_km_s"]))
            isp = Decimal(str(row["isp_s"]))
            expected_ratio = (dv * Decimal("1000") / (isp * Decimal("9.80665"))).exp()
            ratio, m_wet, m_prop, pfrac = dsl2.tsiolkovsky_masses(m_dry, dv, isp)
            self.assertEqual(ratio, expected_ratio)
            self.assertEqual(m_wet, m_dry + m_prop)
            self.assertAlmostEqual(float(ratio), float(row["mass_ratio_wet_over_dry"]), places=6)
            self.assertAlmostEqual(float(m_wet), float(row["wet_mass_kg"]), places=4)
            self.assertAlmostEqual(float(m_prop), float(row["propellant_mass_kg"]), places=4)
            self.assertAlmostEqual(float(pfrac), float(row["propellant_mass_fraction"]), places=6)
            by_mode_dv[(str(row["propulsion_mode"]), float(row["delta_v_km_s"]))] = row

        # Exact symmetry sanity check: 3.2 / 320 == 4.5 / 450 == 0.01
        self.assertEqual(
            by_mode_dv[("storable_chemical_320s", 3.2)]["wet_mass_kg"],
            by_mode_dv[("cryo_hydrolox_450s", 4.5)]["wet_mass_kg"],
        )

        # Monotonicity in delta_v (fixed Isp)
        dvs = [1.0, 3.2, 4.5]
        modes = ["storable_chemical_320s", "cryo_hydrolox_450s", "nuclear_thermal_ref_900s"]
        for mode in modes:
            for i in range(len(dvs) - 1):
                lo = by_mode_dv[(mode, dvs[i])]
                hi = by_mode_dv[(mode, dvs[i + 1])]
                self.assertLess(float(lo["mass_ratio_wet_over_dry"]), float(hi["mass_ratio_wet_over_dry"]))
                self.assertLess(float(lo["propellant_mass_kg"]), float(hi["propellant_mass_kg"]))
                self.assertLess(float(lo["wet_mass_kg"]), float(hi["wet_mass_kg"]))

        # Monotonicity in Isp (fixed delta_v)
        for dv in dvs:
            for i in range(len(modes) - 1):
                low_isp = by_mode_dv[(modes[i], dv)]
                high_isp = by_mode_dv[(modes[i + 1], dv)]
                self.assertGreater(float(low_isp["wet_mass_kg"]), float(high_isp["wet_mass_kg"]))
                self.assertGreater(float(low_isp["propellant_mass_kg"]), float(high_isp["propellant_mass_kg"]))

        # Discrete 90d & 180d docking resupply scaling check (180d == 2 * 90d)
        manifests = {m["manifest_id"]: m for m in prop["docking_resupply_manifests"]}
        self.assertEqual(len(manifests), 4)
        self.assertAlmostEqual(
            manifests["docking_180d_nominal_partial_closure_75pct_water_50pct_o2"]["total_docking_cargo_manifest_kg"],
            2.0 * manifests["docking_90d_nominal_partial_closure_75pct_water_50pct_o2"]["total_docking_cargo_manifest_kg"],
            places=5,
        )

    def test_microgravity_ventilation_separation_and_hydroponics(self) -> None:
        vent = self.doc["ledgers"]["microgravity_fluid_and_ventilation_separation"]
        self.assertIs(type(vent["natural_convection_buoyancy_g"]), int)
        self.assertEqual(vent["natural_convection_buoyancy_g"], 0)

        ach_rows = vent["forced_cabin_ventilation"]["ach_sensitivity"]
        self.assertEqual([r["air_changes_per_hour"] for r in ach_rows], [6.0, 8.0, 10.0, 12.0])
        for i in range(len(ach_rows) - 1):
            self.assertLess(ach_rows[i]["blower_power_kw"], ach_rows[i + 1]["blower_power_kw"])
            self.assertLess(ach_rows[i]["per_resident_airflow_m3_per_min"], ach_rows[i + 1]["per_resident_airflow_m3_per_min"])

        sep = vent["rotary_two_phase_separator"]
        self.assertEqual(sep["total_two_phase_throughput_l_per_day"], 186.4817)
        self.assertGreater(sep["centripetal_acceleration_g"], 190.0)

        hy = vent["microgravity_hydroponic_root_zone"]
        self.assertLess(0.0, hy["matric_suction_min_kpa"])
        self.assertLess(hy["matric_suction_min_kpa"], hy["matric_suction_nominal_kpa"])
        self.assertLess(hy["matric_suction_nominal_kpa"], hy["matric_suction_max_kpa"])
        self.assertLess(hy["matric_suction_max_kpa"], hy["porous_tube_bubble_point_kpa"])

    def test_radiation_shielding_mass_conservation_and_dose_budget(self) -> None:
        shld = self.doc["ledgers"]["radiation_shielding_and_dose_budget"]
        self.assertIs(shld["is_radiation_transport_simulation"], False)
        self.assertIn("NOT a Monte Carlo", shld["transport_disclaimer"])
        self.assertEqual(shld["areal_density_conversion_kg_per_m2_per_g_cm2"], 10)
        self.assertEqual(shld["reference_benchmarks"]["nasa_career_effective_dose_limit_msv"], 600.0)

        matrix = shld["shielding_mass_matrix"]
        self.assertEqual(len(matrix), 18)  # 2 geometries * 3 areal densities * 3 materials
        for row in matrix:
            areal_g = Decimal(str(row["areal_density_g_per_cm2"]))
            area_m2 = Decimal(str(row["surface_area_m2"]))
            expected_mass = areal_g * Decimal("10") * area_m2
            actual_mass = Decimal(str(row["shielding_mass_kg"]))
            self.assertLess(abs(actual_mass - expected_mass), Decimal("0.05"))
            self.assertEqual(Decimal(str(row["areal_density_kg_per_m2"])), areal_g * Decimal("10"))
            rho = Decimal(str(row["bulk_density_g_per_cm3"]))
            self.assertAlmostEqual(float(areal_g / rho), float(row["wall_thickness_cm"]), places=5)

        budget = shld["illustrative_dose_budget"]
        self.assertEqual([b["areal_density_g_per_cm2"] for b in budget], [20.0, 40.0, 60.0])
        for i in range(len(budget) - 1):
            self.assertGreater(
                budget[i]["illustrative_annual_total_with_one_spe_msv"],
                budget[i + 1]["illustrative_annual_total_with_one_spe_msv"],
            )
            self.assertLess(
                budget[i]["years_to_nasa_600_msv_with_one_annual_spe"],
                budget[i + 1]["years_to_nasa_600_msv_with_one_annual_spe"],
            )

    def test_validator_rejects_tampering(self) -> None:
        def errs(mutator) -> list[str]:
            bad = copy.deepcopy(self.doc)
            mutator(bad)
            return dsl2.validate_ledgers_v2(bad, self.boundary_doc, self.boundary_sha, self.v1_doc, self.v1_sha)

        self.assertTrue(errs(lambda d: d.__setitem__("physical_flight_ready", True)))
        self.assertTrue(errs(lambda d: d.__setitem__("habitability_assessed", True)))
        self.assertTrue(errs(lambda d: d.__setitem__("still_missing", ["radiation_shielding_and_dose_budget"])))
        self.assertTrue(errs(lambda d: d["ledgers"]["zero_local_isru_collection"].__setitem__("local_water_l_per_hour", 0.5)))
        self.assertTrue(errs(lambda d: d["ledgers"]["tanked_propellant_and_consumable_resupply_mass"]["propellant_sensitivity"][0].__setitem__("wet_mass_kg", 1.0)))
        self.assertTrue(errs(lambda d: d["ledgers"]["microgravity_fluid_and_ventilation_separation"].__setitem__("natural_convection_buoyancy_g", 1)))
        self.assertTrue(errs(lambda d: d["ledgers"]["radiation_shielding_and_dose_budget"].__setitem__("is_radiation_transport_simulation", True)))
        self.assertTrue(errs(lambda d: d["ledgers"]["radiation_shielding_and_dose_budget"]["shielding_mass_matrix"][0].__setitem__("shielding_mass_kg", 10.0)))

    def test_byte_exact_json_and_csv_pins_and_cli(self) -> None:
        self.assertEqual(len(self.json_raw), PINNED_V2_JSON_BYTES)
        self.assertEqual(dsl2.sha256_bytes(self.json_raw), PINNED_V2_JSON_SHA256)
        self.assertEqual(len(self.csv_raw), PINNED_V2_CSV_BYTES)
        self.assertEqual(dsl2.sha256_bytes(self.csv_raw), PINNED_V2_CSV_SHA256)
        self.assertNotIn(b"\r\n", self.csv_raw)

        # CSV covers all 5 ledgers
        reader = csv.DictReader(io.StringIO(self.csv_raw.decode("utf-8")))
        csv_ledgers = {row["ledger_id"] for row in reader}
        self.assertEqual(csv_ledgers, set(dsl2.IMPLEMENTED_LEDGER_IDS))

        # CLI check passes with pinned SHA-256s
        res = subprocess.run(
            [
                sys.executable, "-B", str(REPO_ROOT / "deep_space_ledgers_v2.py"), "check",
                "--expect-sha256", PINNED_V2_JSON_SHA256,
                "--expect-csv-sha256", PINNED_V2_CSV_SHA256,
            ],
            cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("ledgers_present=5/5", res.stdout)
        self.assertIn("physical_flight_ready=False", res.stdout)

        # Emit to temp directory reproduces exact bytes, and drift check catches mutation
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_json = Path(tmpdir) / "v2.json"
            tmp_csv = Path(tmpdir) / "v2.csv"
            emit_res = subprocess.run(
                [
                    sys.executable, "-B", str(REPO_ROOT / "deep_space_ledgers_v2.py"), "emit",
                    "--out", str(tmp_json), "--csv-out", str(tmp_csv),
                ],
                cwd=REPO_ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(emit_res.returncode, 0, msg=emit_res.stderr)
            self.assertEqual(tmp_json.read_bytes(), self.json_raw)
            self.assertEqual(tmp_csv.read_bytes(), self.csv_raw)

            mutated = json.loads(tmp_json.read_text(encoding="utf-8"))
            mutated["status"] = "mutated"
            tmp_json.write_text(json.dumps(mutated, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            drift_res = subprocess.run(
                [
                    sys.executable, "-B", str(REPO_ROOT / "deep_space_ledgers_v2.py"), "check",
                    "--file", str(tmp_json), "--csv-file", str(tmp_csv),
                ],
                cwd=REPO_ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(drift_res.returncode, 2)
            self.assertIn("DRIFT:", drift_res.stderr)


if __name__ == "__main__":
    unittest.main()
