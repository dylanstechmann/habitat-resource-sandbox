"""Unit tests for deep_space_ledgers.py and examples/deep-space-ship-ledgers.json."""

from __future__ import annotations

import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import deep_space_ledgers as dsl

REPO_ROOT = Path(__file__).resolve().parent
BOUNDARY_PATH = REPO_ROOT / "examples" / "spaceship-concept-boundary.json"
LEDGERS_PATH = REPO_ROOT / "examples" / "deep-space-ship-ledgers.json"

PINNED_BOUNDARY_SHA256 = "5ffe222f2f3343e3e4473f19df1f0007c89e319fa5b9a50ce6b675526c5e7cbb"
PINNED_LEDGERS_SHA256 = "9135e5029572eea39c0cb2b5b277f8c2e96e4a3411ccfa0e0e36e0391ff54ce8"
PINNED_LEDGERS_BYTES = 18015


class DeepSpaceLedgersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.boundary_doc, cls.boundary_sha, cls.boundary_missing = dsl.extract_boundary_metadata(
            BOUNDARY_PATH
        )
        cls.ledgers_doc, cls.ledgers_raw = dsl.load_strict_json(LEDGERS_PATH)

    def test_stefan_boltzmann_formula_accuracy_and_roundtrip(self) -> None:
        eps = Decimal("0.85")
        t_r = Decimal("290")
        t_sink = Decimal("50")
        area = Decimal("50")
        q_load_w = Decimal("15651.52370833333333333333333")

        # Independent formula check using exact CODATA sigma
        # 290^4 - 50^4 = 7072810000 - 6250000 = 7066560000 K^4
        expected_flux = eps * Decimal("5.670374419e-8") * (t_r**4 - t_sink**4)
        flux = dsl.radiative_flux_w_per_m2(eps, t_r, t_sink)
        self.assertEqual(flux, expected_flux)
        self.assertEqual(flux, Decimal("340.59534896179344"))

        q_rej = dsl.radiative_heat_rejection_w(eps, area, t_r, t_sink)
        self.assertEqual(q_rej, expected_flux * area)
        self.assertEqual(q_rej, Decimal("17029.767448089672"))

        # Round-trip identity: Q_rej(A_req) == Q_load
        a_req = dsl.required_radiator_area_m2(q_load_w, eps, t_r, t_sink)
        q_check = dsl.radiative_heat_rejection_w(eps, a_req, t_r, t_sink)
        self.assertLess(abs(q_check - q_load_w), Decimal("1e-20"))

    def test_stefan_boltzmann_monotonicity_and_bounds(self) -> None:
        eps = Decimal("0.85")
        t_r = Decimal("290")
        q_load = Decimal("15000")
        sinks = [Decimal("2.7"), Decimal("50"), Decimal("150"), Decimal("200"), Decimal("240")]

        fluxes = [dsl.radiative_flux_w_per_m2(eps, t_r, ts) for ts in sinks]
        areas = [dsl.required_radiator_area_m2(q_load, eps, t_r, ts) for ts in sinks]
        for i in range(len(sinks) - 1):
            self.assertGreater(fluxes[i], fluxes[i + 1])
            self.assertLess(areas[i], areas[i + 1])

        # Higher radiator temperature strictly increases flux and reduces required area
        flux_290 = dsl.radiative_flux_w_per_m2(eps, Decimal("290"), Decimal("50"))
        flux_310 = dsl.radiative_flux_w_per_m2(eps, Decimal("310"), Decimal("50"))
        self.assertGreater(flux_310, flux_290)

        # Invalid physical parameters fail closed
        for bad_args in (
            (Decimal("0"), Decimal("290"), Decimal("50")),
            (Decimal("1.01"), Decimal("290"), Decimal("50")),
            (Decimal("0.85"), Decimal("200"), Decimal("200")),
            (Decimal("0.85"), Decimal("180"), Decimal("200")),
            (Decimal("0.85"), Decimal("290"), Decimal("-1")),
            (Decimal("0.85"), Decimal("0"), Decimal("0")),
        ):
            with self.assertRaises(dsl.DeepSpaceLedgerError):
                dsl.radiative_flux_w_per_m2(*bad_args)

        with self.assertRaises(dsl.DeepSpaceLedgerError):
            dsl.radiative_heat_rejection_w(eps, Decimal("0"), t_r, Decimal("50"))
        with self.assertRaises(dsl.DeepSpaceLedgerError):
            dsl.required_radiator_area_m2(Decimal("0"), eps, t_r, Decimal("50"))

    def test_zero_local_isru_invariants_and_reserve_math(self) -> None:
        isru = self.ledgers_doc["ledgers"]["zero_local_isru_collection"]

        # Exact integer 0 invariants (not bool, not nonzero float)
        for field in (
            "local_water_l_per_hour",
            "local_o2_kg_per_hour",
            "local_regolith_kg_per_hour",
        ):
            val = isru[field]
            self.assertIs(type(val), int)
            self.assertEqual(val, 0)

        # Verify 24-resident settlement-002 derived demand reference
        dref = isru["demand_reference"]
        self.assertEqual(dref["residents"], 24)
        self.assertEqual(dref["o2_kg_per_person_hour"], 0.035)
        self.assertEqual(dref["o2_kg_per_resident_day"], 0.84)
        self.assertEqual(dref["o2_kg_per_day_24_residents"], 20.16)
        self.assertEqual(dref["water_l_per_day_24_residents_total"], 186.4817)
        self.assertEqual(dref["water_l_per_day_24_residents_habitat_only"], 144.0)
        self.assertEqual(dref["water_l_per_resident_day_habitat_only"], 6.0)
        self.assertEqual(dref["water_l_per_resident_day_total"], 7.770071)

        # Verify exact reserve-day calculations
        net_w0, days_w0 = dsl.compute_tanked_reserve_days(Decimal("12000"), Decimal("186.4817"), Decimal("0"))
        self.assertEqual(net_w0, Decimal("186.4817"))
        self.assertAlmostEqual(float(days_w0), 64.349478, places=6)

        net_w75, days_w75 = dsl.compute_tanked_reserve_days(Decimal("12000"), Decimal("186.4817"), Decimal("0.75"))
        self.assertEqual(net_w75, Decimal("46.620425"))
        self.assertAlmostEqual(float(days_w75), 257.397911, places=6)

        net_o0, days_o0 = dsl.compute_tanked_reserve_days(Decimal("2400"), Decimal("20.16"), Decimal("0"))
        self.assertEqual(net_o0, Decimal("20.16"))
        self.assertAlmostEqual(float(days_o0), 119.047619, places=6)

        # Bottleneck shifts from water (open loop) to oxygen (75% water recycling)
        summary = isru["primary_reserve_summary"]
        self.assertEqual(summary["conservative_open_loop"]["limiting_consumable"], "water")
        self.assertEqual(summary["conservative_open_loop"]["transit_endurance_bound_days"], 64.349478)
        self.assertEqual(summary["water_75pct_open_loop_o2"]["limiting_consumable"], "oxygen")
        self.assertEqual(summary["water_75pct_open_loop_o2"]["transit_endurance_bound_days"], 119.047619)
        self.assertEqual(summary["declared_nominal_partial_closure"]["limiting_consumable"], "oxygen")
        self.assertEqual(summary["declared_nominal_partial_closure"]["transit_endurance_bound_days"], 238.095238)

        # Disallow 100% lossless recovery or negative stock/recovery
        for bad_rec in (Decimal("-0.01"), Decimal("1"), Decimal("1.05")):
            with self.assertRaises(dsl.DeepSpaceLedgerError):
                dsl.compute_tanked_reserve_days(Decimal("1000"), Decimal("10"), bad_rec)
        with self.assertRaises(dsl.DeepSpaceLedgerError):
            dsl.compute_tanked_reserve_days(Decimal("-1"), Decimal("10"), Decimal("0"))
        with self.assertRaises(dsl.DeepSpaceLedgerError):
            dsl.compute_tanked_reserve_days(Decimal("1000"), Decimal("0"), Decimal("0"))

    def test_boundary_linkage_and_deferred_invariants(self) -> None:
        self.assertEqual(self.boundary_sha, PINNED_BOUNDARY_SHA256)
        self.assertEqual(self.ledgers_doc["schema"], "deep-space-ship-ledgers/1")
        self.assertEqual(self.ledgers_doc["boundary_ref"], "examples/spaceship-concept-boundary.json")
        self.assertEqual(self.ledgers_doc["boundary_sha256"], self.boundary_sha)
        self.assertEqual(self.ledgers_doc["ledgers_total_required"], 5)
        self.assertEqual(self.ledgers_doc["ledgers_present"], 2)
        self.assertEqual(
            self.ledgers_doc["implemented_ledgers"],
            ["deep_space_radiator_sink", "zero_local_isru_collection"],
        )

        expected_still_missing = [
            "tanked_propellant_and_consumable_resupply_mass",
            "microgravity_fluid_and_ventilation_separation",
            "radiation_shielding_and_dose_budget",
        ]
        self.assertEqual(self.ledgers_doc["still_missing"], expected_still_missing)

        # Exact partition of boundary missing_physical_ledgers IDs
        boundary_ids = [item["id"] for item in self.boundary_missing]
        self.assertEqual(
            set(self.ledgers_doc["implemented_ledgers"]) | set(self.ledgers_doc["still_missing"]),
            set(boundary_ids),
        )
        self.assertEqual(
            set(self.ledgers_doc["implemented_ledgers"]) & set(self.ledgers_doc["still_missing"]),
            set(),
        )

        # Deferred non-readiness invariants
        self.assertIs(self.ledgers_doc["simulation_ready"], False)
        self.assertIs(self.ledgers_doc["habitability_assessed"], False)
        self.assertEqual(self.ledgers_doc["sustainability"], "not_assessed")
        self.assertIs(self.ledgers_doc["synthetic"], True)
        self.assertEqual(
            self.ledgers_doc["comparison_boundary"],
            {
                "may_enter_site_comparison": False,
                "may_enter_shared_bus_dispatch": False,
                "may_export_support_interface": False,
            },
        )
        self.assertEqual(
            dsl.validate_ledgers(self.ledgers_doc, self.boundary_doc, self.boundary_sha), []
        )

    def test_validator_rejects_tampering(self) -> None:
        # Tamper simulation_ready
        bad = copy.deepcopy(self.ledgers_doc)
        bad["simulation_ready"] = True
        self.assertTrue(dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha))

        # Tamper local_water_l_per_hour to nonzero or boolean
        for bad_val in (0.1, 1, False, True):
            bad = copy.deepcopy(self.ledgers_doc)
            bad["ledgers"]["zero_local_isru_collection"]["local_water_l_per_hour"] = bad_val
            self.assertTrue(
                dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha),
                msg=f"expected rejection for local_water_l_per_hour={bad_val!r}",
            )

        # Tamper still_missing list
        bad = copy.deepcopy(self.ledgers_doc)
        bad["still_missing"] = bad["still_missing"][:-1]
        self.assertTrue(dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha))

        # Tamper radiator required_area_m2
        bad = copy.deepcopy(self.ledgers_doc)
        bad["ledgers"]["deep_space_radiator_sink"]["primary_case"]["required_area_m2"] = 10.0
        self.assertTrue(dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha))

        # Tamper water reserve_days
        bad = copy.deepcopy(self.ledgers_doc)
        bad["ledgers"]["zero_local_isru_collection"]["water_reserve_sensitivity"][0]["reserve_days"] = 999.0
        self.assertTrue(dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha))

        # Tamper boundary_sha256
        bad = copy.deepcopy(self.ledgers_doc)
        bad["boundary_sha256"] = "0" * 64
        self.assertTrue(dsl.validate_ledgers(bad, self.boundary_doc, self.boundary_sha))

    def test_byte_exact_pin_and_cli_check_emit_validate(self) -> None:
        raw = LEDGERS_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_LEDGERS_BYTES)
        self.assertEqual(dsl.sha256_bytes(raw), PINNED_LEDGERS_SHA256)

        rebuilt = dsl.build_deep_space_ledgers()
        self.assertEqual(dsl.canonical_json_bytes(rebuilt), raw)

        # CLI check passes with and without --expect-sha256
        res = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "deep_space_ledgers.py"),
                "check",
                "--expect-sha256",
                PINNED_LEDGERS_SHA256,
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn(PINNED_LEDGERS_SHA256, res.stdout)
        self.assertIn("ledgers_present=2/5", res.stdout)

        # CLI check rejects mismatched --expect-sha256
        bad_sha = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "deep_space_ledgers.py"),
                "check",
                "--expect-sha256",
                "f" * 64,
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(bad_sha.returncode, 2)
        self.assertIn("SHA256 MISMATCH", bad_sha.stderr)

        # CLI emit to temp file produces identical bytes; drift check detects mutation
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir) / "ledgers.json"
            emit_res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "deep_space_ledgers.py"),
                    "emit",
                    "--out",
                    str(tmp_out),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(emit_res.returncode, 0, msg=emit_res.stderr)
            self.assertEqual(tmp_out.read_bytes(), raw)

            val_res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "deep_space_ledgers.py"),
                    "validate",
                    str(tmp_out),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(val_res.returncode, 0, msg=val_res.stderr)

            # Mutate temp file and verify check detects DRIFT
            mutated = json.loads(tmp_out.read_text(encoding="utf-8"))
            mutated["status"] = "mutated"
            tmp_out.write_text(json.dumps(mutated, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            drift_res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "deep_space_ledgers.py"),
                    "check",
                    "--file",
                    str(tmp_out),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(drift_res.returncode, 2)
            self.assertIn("DRIFT", drift_res.stderr)


if __name__ == "__main__":
    unittest.main()
