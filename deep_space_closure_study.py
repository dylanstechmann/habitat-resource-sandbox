#!/usr/bin/env python3
"""Synthetic deep-space radiator & O2 closure trade study for settlement-006.

Pure-stdlib, exact ``Decimal`` trade study extending the frozen 5/5 comparative
deep-space ledgers in ``examples/settlement-004/deep-space-ship-ledgers-v2.json``
and the 14-repo active sensitivity delta in
``examples/settlement-005/allocation/allocation.json`` (without modifying either
frozen upstream file).

Analyses emitted deterministically to
``examples/settlement-006/deep-space-radiator-o2-closure.json`` and
``examples/settlement-006/deep-space-radiator-o2-closure.csv``:

1. Passive ``290 K`` radiator area closure across sink temperatures
   ``50 / 200 / 240 K`` for both ``Q_prim = 15.360326 kW`` and
   ``Q_aug = 18.367228 kW`` (vs ``50 m^2`` baseline), areal-mass sensitivity
   (``rho_rad in {5, 8, 10, 12} kg/m^2``), and Tsiolkovsky wet-mass ripple
   across ``Isp in {320, 450, 900} s`` x ``dv in {1.0, 3.2, 4.5} km/s``.
2. Vapor-compression heat-pump lift comparison (``T_r in {300, 315, 330} K``,
   cabin cold-side ``T_cold = 294.15 K`` from ``examples/thermal-profiles.json``,
   ``eta_Carnot = 0.45``), showing continuous compressor power penalties and
   proving passive radiator expansion at ``290 K`` dominates.
3. O2-closure trade sweep (``r_O2`` at ``0%``, ``50%``, exact water-matched
   break-even ``r_O2* = 53.878348%``, ``60%``, ``75%``, ``85%``), exact pure
   chemical CO2-reduction stoichiometric ceiling (``83.0958%``,
   ``16.752118 / 20.16 kg/d``), tank-only O2 dry-mass alternative, 90d/180d
   docking cargo resupply deltas, and coupled OGA+Sabatier electrical and
   radiator feedback at ``7`` and ``9 kWh/kg O2``.

AI-assisted personal hobby and learning prototype (agent-run analysis; owner
review pending). All quantities are synthetic and illustrative:
``physical_flight_ready=false``, ``habitability_assessed=false``,
``synthetic_illustrative_only=true``, ``sustainability="not_assessed"``, and
``BG-001..015`` remain UNRESOLVED.
"""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
import hashlib
import io
import json
import math
from pathlib import Path
import sys
from typing import Any

SCHEMA = "deep-space-radiator-o2-closure/1"
SCENARIO_ID = "settlement-006"

QUANT_6 = Decimal("0.000001")
KELVIN_OFFSET = Decimal("273.15")

# Study parameter sweeps (declared synthetic assumptions)
SINK_TEMP_CASES: tuple[tuple[str, Decimal], ...] = (
    ("deep_space_cruise_nominal", Decimal("50")),
    ("sunlit_near_planet_conservative", Decimal("200")),
    ("warm_planetary_high_beta_stress", Decimal("240")),
)
RADIATOR_AREAL_MASS_KG_M2: tuple[Decimal, ...] = (
    Decimal("5"),
    Decimal("8"),
    Decimal("10"),
    Decimal("12"),
)
HEAT_PUMP_RADIATOR_TEMPS_K: tuple[Decimal, ...] = (
    Decimal("300"),
    Decimal("315"),
    Decimal("330"),
)
HEAT_PUMP_CARNOT_EFFICIENCY = Decimal("0.45")
HEAT_PUMP_POWER_SYSTEM_KG_PER_KWE = Decimal("100")
HEAT_PUMP_HARDWARE_KG_PER_KWTH = Decimal("20")
HEAT_PUMP_REF_RADIATOR_KG_M2 = Decimal("10")

# IUPAC standard molar masses for pure chemical CO2-to-O2 stoichiometry:
# C = 12.0107, O = 15.9994 -> M_O2 = 31.9988 g/mol, M_CO2 = 44.0095 g/mol
MOLAR_MASS_O2_G_MOL = Decimal("31.9988")
MOLAR_MASS_CO2_G_MOL = Decimal("44.0095")

O2_SWEEP_FIXED_FRACTIONS: tuple[tuple[str, Decimal], ...] = (
    ("open_loop_0pct", Decimal("0")),
    ("nominal_sabatier_50pct", Decimal("0.50")),
    ("enhanced_closure_60pct", Decimal("0.60")),
    ("high_closure_75pct", Decimal("0.75")),
    ("above_co2_stoich_85pct", Decimal("0.85")),
)
OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2: tuple[Decimal, ...] = (
    Decimal("7"),
    Decimal("9"),
)
DOCKING_WINDOWS_DAYS: tuple[int, ...] = (90, 180)

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_V2_LEDGERS_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
DEFAULT_S5_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-005" / "allocation" / "allocation.json"
DEFAULT_THERMAL_PROFILES_PATH = REPO_ROOT / "examples" / "thermal-profiles.json"
DEFAULT_JSON_OUT_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
DEFAULT_CSV_OUT_PATH = REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.csv"

GENERATED_BY = (
    "python3 -B deep_space_closure_study.py emit "
    "--out examples/settlement-006/deep-space-radiator-o2-closure.json "
    "--csv-out examples/settlement-006/deep-space-radiator-o2-closure.csv"
)
DISCLAIMER = (
    "AI-assisted personal hobby and learning deep-space radiator and O2 closure "
    "trade study (settlement-006; agent-run analysis; owner review pending). "
    "Built programmatically from frozen examples/settlement-004/deep-space-ship-ledgers-v2.json, "
    "frozen examples/settlement-005/allocation/allocation.json, and "
    "examples/thermal-profiles.json without modifying any upstream artifact. "
    "All radiator areas, heat-pump Carnot fractions, Tsiolkovsky wet-mass ripples, "
    "stoichiometric O2 bounds, tank-only penalties, docking cargo manifests, and "
    "OGA+Sabatier electrical/thermal feedbacks are synthetic and illustrative. "
    "physical_flight_ready=false, habitability_assessed=false, "
    "synthetic_illustrative_only=true, sustainability=not_assessed, and "
    "BG-001..015 remain UNRESOLVED. Not a spacecraft design, ECLSS qualification, "
    "flight readiness claim, or habitability assessment."
)


class ClosureStudyError(ValueError):
    """Raised when deep-space closure study inputs or outputs fail validation."""


def fmt_decimal(value: Decimal) -> str:
    """Format a finite Decimal to <=6 dp with ROUND_HALF_EVEN and no scientific notation."""
    if not value.is_finite():
        raise ClosureStudyError(f"non-finite Decimal: {value!r}")
    q = value.quantize(QUANT_6, rounding=ROUND_HALF_EVEN)
    if q == 0:
        return "0"
    text = format(q, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def to_decimal(value: Any, label: str) -> Decimal:
    """Parse an int/float/Decimal/str numeric value strictly to finite Decimal."""
    if isinstance(value, bool):
        raise ClosureStudyError(f"{label} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ClosureStudyError(f"{label} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str) and value.strip():
        try:
            dec = Decimal(value.strip())
        except InvalidOperation as exc:
            raise ClosureStudyError(f"{label} invalid decimal: {value!r}") from exc
    else:
        raise ClosureStudyError(f"{label} must be numeric, got {value!r}")
    if not dec.is_finite():
        raise ClosureStudyError(f"{label} must be finite")
    return dec


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(obj: Any) -> bytes:
    return (
        json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ClosureStudyError(f"duplicate JSON key: {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str) -> Any:
    raise ClosureStudyError(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ClosureStudyError(f"invalid JSON at {path}: {exc}") from exc
    return parsed, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ClosureStudyError(f"refusing to write through symlink: {path}")


def _assert_no_workspace_paths(obj: Any, prefix: str = "root") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise ClosureStudyError(f"host '/workspace/' path leak at {prefix}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ("/workspace/" in k or k.strip() == "/workspace"):
                raise ClosureStudyError(f"host '/workspace/' path leak in key {prefix}.{k}")
            _assert_no_workspace_paths(v, f"{prefix}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_workspace_paths(item, f"{prefix}[{idx}]")


def radiative_flux_w_per_m2(emissivity: Decimal, sigma: Decimal, t_rad_k: Decimal, t_sink_k: Decimal) -> Decimal:
    """Compute Stefan-Boltzmann net radiative flux eps * sigma * (T_r^4 - T_sink^4) in W/m^2."""
    if t_rad_k <= t_sink_k:
        raise ClosureStudyError(f"radiator temp {t_rad_k} K must exceed sink temp {t_sink_k} K")
    return emissivity * sigma * (t_rad_k**4 - t_sink_k**4)


def build_study(
    v2_ledgers_path: Path = DEFAULT_V2_LEDGERS_PATH,
    s5_allocation_path: Path = DEFAULT_S5_ALLOCATION_PATH,
    thermal_profiles_path: Path = DEFAULT_THERMAL_PROFILES_PATH,
) -> dict[str, Any]:
    """Compute the full deterministic settlement-006 deep-space radiator & O2 closure study."""
    v2, v2_raw = load_strict_json(v2_ledgers_path)
    alloc, alloc_raw = load_strict_json(s5_allocation_path)
    thermal, thermal_raw = load_strict_json(thermal_profiles_path)

    if not isinstance(v2, dict) or v2.get("schema") != "deep-space-ship-ledgers/2":
        raise ClosureStudyError(f"expected deep-space-ship-ledgers/2 at {v2_ledgers_path}")
    if not isinstance(alloc, dict) or alloc.get("schema") != "settlement-operations-allocation/3":
        raise ClosureStudyError(
            f"expected settlement-operations-allocation/3 at {s5_allocation_path}"
        )
    if not isinstance(thermal, dict) or thermal.get("schema") != "synthetic-habitat-thermal/1":
        raise ClosureStudyError(f"expected synthetic-habitat-thermal/1 at {thermal_profiles_path}")

    l1 = v2["ledgers"]["deep_space_radiator_sink"]
    l2 = v2["ledgers"]["zero_local_isru_collection"]
    l3 = v2["ledgers"]["tanked_propellant_and_consumable_resupply_mass"]
    l4 = v2["ledgers"]["microgravity_fluid_and_ventilation_separation"]
    ds_s5 = alloc["energy_and_thermal_overlay"]["deep_space_ship_14_repo_ledger_sensitivity"]

    # Verify frozen v2 pin consistency inside settlement-005 allocation
    if ds_s5["frozen_v2_ledgers_sha256"] != sha256_bytes(v2_raw):
        raise ClosureStudyError("settlement-005 deep-space v2 sha256 does not match frozen v2 file")

    sigma = to_decimal(l1["stefan_boltzmann_sigma_exact_str"], "sigma")
    eps = to_decimal(l1["declared_parameters"]["emissivity"], "emissivity")
    t_r_passive = to_decimal(l1["declared_parameters"]["radiator_temperature_k"], "radiator_temperature_k")
    a_nom = to_decimal(l1["declared_parameters"]["nominal_radiator_area_m2"], "nominal_radiator_area_m2")
    crew_heat_kw = to_decimal(l1["heat_load_reference"]["crew_metabolic_heat_kw"], "crew_metabolic_heat_kw")
    residents = int(l1["heat_load_reference"]["residents"])

    # Cabin cold-side temperature from examples/thermal-profiles.json (21 C = 294.15 K)
    cabin_temp_c = to_decimal(thermal["settings"]["initial_temperature_c"], "initial_temperature_c")
    t_cabin_k = cabin_temp_c + KELVIN_OFFSET

    # Exact 14-repo active deep-space electrical, L4, and thermal loads (zero drift vs settlement-005)
    e_14_kwh_d = to_decimal(ds_s5["electrical_reference_kwh_per_day"]["active_14_repo"], "active_14_repo_elec")
    l4_14_kwh_d = to_decimal(
        ds_s5["ledger_4_microgravity_eclss_overhead"]["active_14_repo_total_kwh_per_day"],
        "active_14_repo_l4_kwh_d",
    )
    q_prim_14_kw = e_14_kwh_d / Decimal(24) + crew_heat_kw
    q_l4_14_kw = l4_14_kwh_d / Decimal(24)
    q_aug_14_kw = q_prim_14_kw + q_l4_14_kw

    if fmt_decimal(q_prim_14_kw) != ds_s5["primary_heat_load_kw"]["active_14_repo"]:
        raise ClosureStudyError("Q_prim_14_kw drifted from settlement-005 allocation")
    if fmt_decimal(q_aug_14_kw) != ds_s5["augmented_heat_load_with_l4_kw"]["active_14_repo"]:
        raise ClosureStudyError("Q_aug_14_kw drifted from settlement-005 allocation")

    m_dry = to_decimal(l3["dry_mass_manifest"]["total_dry_mass_m_dry_kg"], "total_dry_mass_m_dry_kg")
    g0 = to_decimal(l3["standard_gravity_g0_exact_str"], "g0")
    dry_food_per_res_d = to_decimal(l3["dry_mass_manifest"]["dry_food_kg_per_resident_day"], "dry_food")
    spares_per_res_d = to_decimal(l3["dry_mass_manifest"]["spares_kg_per_resident_day"], "spares")
    dry_food_day_kg = dry_food_per_res_d * Decimal(residents)
    spares_day_kg = spares_per_res_d * Decimal(residents)

    # Extract exact 25% tankage fraction and 15% docking tare fraction from frozen v2
    tanked_water_l = to_decimal(l2["declared_tank_reserves"]["tanked_water_l"], "tanked_water_l")
    tanked_o2_kg = to_decimal(l2["declared_tank_reserves"]["tanked_o2_kg"], "tanked_o2_kg")
    tankage_item = next(
        item for item in l3["dry_mass_manifest"]["items"]
        if item["item_id"] == "consumable_tankage_and_plumbing_kg"
    )
    tankage_fraction = to_decimal(tankage_item["mass_kg"], "tankage_kg") / (tanked_water_l + tanked_o2_kg)
    tare_fraction = to_decimal(
        l3["docking_resupply_manifests"][0]["packaging_and_transfer_tare_fraction"],
        "tare_fraction",
    )

    # 1. Passive 290 K radiator area closure + areal-mass sweep + Tsiolkovsky wet-mass ripple
    s5_rad_by_sink = {
        to_decimal(row["sink_temperature_k"], "s5_sink"): row
        for row in ds_s5["ledger_1_radiator_sensitivity"]
    }

    # Build Tsiolkovsky propulsion x delta-v table from frozen v2
    prop_modes = [
        (m["mode_id"], to_decimal(m["isp_s"], f"isp:{m['mode_id']}"))
        for m in l3["propulsion_modes"]
    ]
    dv_seen: list[tuple[str, Decimal]] = []
    seen_dv_vals: set[Decimal] = set()
    for row in l3["propellant_sensitivity"]:
        dv_km = to_decimal(row["delta_v_km_s"], "delta_v_km_s")
        if dv_km not in seen_dv_vals:
            seen_dv_vals.add(dv_km)
            dv_id = row["case_id"].split("__", 1)[1]
            dv_seen.append((dv_id, dv_km))

    propulsion_cases: list[dict[str, Any]] = []
    for mode_id, isp_s in prop_modes:
        v_e = isp_s * g0
        for dv_id, dv_km_s in dv_seen:
            dv_m_s = dv_km_s * Decimal(1000)
            mass_ratio = (dv_m_s / v_e).exp()
            baseline_wet_kg = m_dry * mass_ratio
            propulsion_cases.append({
                "case_id": f"{mode_id}__{dv_id}",
                "propulsion_mode": mode_id,
                "isp_s": isp_s,
                "delta_v_km_s": dv_km_s,
                "exhaust_velocity_m_s": v_e,
                "mass_ratio": mass_ratio,
                "baseline_wet_kg": baseline_wet_kg,
            })

    passive_radiator_cases: list[dict[str, Any]] = []
    tsiolkovsky_radiator_ripples: list[dict[str, Any]] = []

    for sink_case_id, t_sink in SINK_TEMP_CASES:
        flux = radiative_flux_w_per_m2(eps, sigma, t_r_passive, t_sink)
        q_nom_kw = (flux * a_nom) / Decimal(1000)

        a_req_prim = (q_prim_14_kw * Decimal(1000)) / flux
        a_req_aug = (q_aug_14_kw * Decimal(1000)) / flux

        # Cross-verify zero drift against settlement-005 allocation
        s5_row = s5_rad_by_sink[t_sink]
        if fmt_decimal(a_req_prim) != s5_row["primary_without_l4"]["active_14_repo_required_area_m2"]:
            raise ClosureStudyError(f"A_req_prim drifted at {t_sink} K")
        if fmt_decimal(a_req_aug) != s5_row["augmented_with_l4_overhead"]["active_14_repo_required_area_m2"]:
            raise ClosureStudyError(f"A_req_aug drifted at {t_sink} K")

        delta_a_prim = max(Decimal(0), a_req_prim - a_nom)
        delta_a_aug = max(Decimal(0), a_req_aug - a_nom)

        areal_mass_rows: list[dict[str, Any]] = []
        for rho in RADIATOR_AREAL_MASS_KG_M2:
            dm_prim = delta_a_prim * rho
            dm_aug = delta_a_aug * rho
            pct_prim = (dm_prim / m_dry) * Decimal(100)
            pct_aug = (dm_aug / m_dry) * Decimal(100)
            areal_mass_rows.append({
                "areal_mass_kg_per_m2": fmt_decimal(rho),
                "primary_delta_dry_mass_kg": fmt_decimal(dm_prim),
                "primary_delta_dry_mass_pct_of_m_dry": fmt_decimal(pct_prim),
                "augmented_delta_dry_mass_kg": fmt_decimal(dm_aug),
                "augmented_delta_dry_mass_pct_of_m_dry": fmt_decimal(pct_aug),
                "augmented_total_radiator_mass_kg": fmt_decimal(a_req_aug * rho),
            })
            for pcase in propulsion_cases:
                dm_wet = dm_aug * pcase["mass_ratio"]
                dm_prop = dm_wet - dm_aug
                pct_wet = (dm_wet / pcase["baseline_wet_kg"]) * Decimal(100)
                tsiolkovsky_radiator_ripples.append({
                    "sink_case_id": sink_case_id,
                    "sink_temperature_k": fmt_decimal(t_sink),
                    "areal_mass_kg_per_m2": fmt_decimal(rho),
                    "propulsion_case_id": pcase["case_id"],
                    "propulsion_mode": pcase["propulsion_mode"],
                    "isp_s": fmt_decimal(pcase["isp_s"]),
                    "delta_v_km_s": fmt_decimal(pcase["delta_v_km_s"]),
                    "mass_ratio_wet_over_dry": fmt_decimal(pcase["mass_ratio"]),
                    "delta_dry_mass_kg": fmt_decimal(dm_aug),
                    "delta_propellant_mass_kg": fmt_decimal(dm_prop),
                    "delta_wet_mass_kg": fmt_decimal(dm_wet),
                    "delta_wet_mass_pct_of_baseline_wet": fmt_decimal(pct_wet),
                })

        passive_radiator_cases.append({
            "case_id": sink_case_id,
            "radiator_temperature_k": fmt_decimal(t_r_passive),
            "sink_temperature_k": fmt_decimal(t_sink),
            "net_radiative_flux_w_per_m2": fmt_decimal(flux),
            "nominal_50m2_rejected_kw": fmt_decimal(q_nom_kw),
            "primary_load": {
                "heat_load_kw": fmt_decimal(q_prim_14_kw),
                "required_area_m2": fmt_decimal(a_req_prim),
                "delta_area_over_50m2_m2": fmt_decimal(delta_a_prim),
                "sufficient_at_50m2": a_req_prim <= a_nom,
                "margin_at_50m2_kw": fmt_decimal(q_nom_kw - q_prim_14_kw),
            },
            "augmented_with_l4_load": {
                "heat_load_kw": fmt_decimal(q_aug_14_kw),
                "required_area_m2": fmt_decimal(a_req_aug),
                "delta_area_over_50m2_m2": fmt_decimal(delta_a_aug),
                "sufficient_at_50m2": a_req_aug <= a_nom,
                "margin_at_50m2_kw": fmt_decimal(q_nom_kw - q_aug_14_kw),
            },
            "areal_mass_sensitivity": areal_mass_rows,
        })

    # 2. Vapor-compression heat-pump lift comparison (T_r in {300, 315, 330} K, eta_Carnot = 0.45)
    # Cabin cold side anchored to examples/thermal-profiles.json initial_temperature_c = 21 C (294.15 K)
    passive_aug_area_by_sink = {
        to_decimal(row["sink_temperature_k"], "sink"): to_decimal(
            row["augmented_with_l4_load"]["required_area_m2"], "a_aug"
        )
        for row in passive_radiator_cases
    }
    heat_pump_cases: list[dict[str, Any]] = []
    for t_hot in HEAT_PUMP_RADIATOR_TEMPS_K:
        delta_t_lift = t_hot - t_cabin_k
        cop_carnot = t_cabin_k / delta_t_lift
        cop_actual = HEAT_PUMP_CARNOT_EFFICIENCY * cop_carnot
        w_comp_prim_kw = q_prim_14_kw / cop_actual
        w_comp_aug_kw = q_aug_14_kw / cop_actual
        q_rej_prim_kw = q_prim_14_kw + w_comp_prim_kw
        q_rej_aug_kw = q_aug_14_kw + w_comp_aug_kw
        power_sys_mass_aug_kg = w_comp_aug_kw * HEAT_PUMP_POWER_SYSTEM_KG_PER_KWE
        hp_hw_mass_aug_kg = q_aug_14_kw * HEAT_PUMP_HARDWARE_KG_PER_KWTH
        fixed_hp_penalty_kg = power_sys_mass_aug_kg + hp_hw_mass_aug_kg

        sink_comparisons: list[dict[str, Any]] = []
        for sink_case_id, t_sink in SINK_TEMP_CASES:
            flux_hot = radiative_flux_w_per_m2(eps, sigma, t_hot, t_sink)
            a_req_hp_prim = (q_rej_prim_kw * Decimal(1000)) / flux_hot
            a_req_hp_aug = (q_rej_aug_kw * Decimal(1000)) / flux_hot
            a_passive_aug = (q_aug_14_kw * Decimal(1000)) / radiative_flux_w_per_m2(
                eps, sigma, t_r_passive, t_sink
            )
            area_saved_m2 = a_passive_aug - a_req_hp_aug
            rad_mass_saved_10_kg = area_saved_m2 * HEAT_PUMP_REF_RADIATOR_KG_M2
            net_dry_mass_delta_vs_passive_10_kg = fixed_hp_penalty_kg - rad_mass_saved_10_kg
            rad_mass_saved_12_kg = area_saved_m2 * Decimal("12")
            net_dry_mass_delta_vs_passive_12_kg = fixed_hp_penalty_kg - rad_mass_saved_12_kg
            sink_comparisons.append({
                "sink_case_id": sink_case_id,
                "sink_temperature_k": fmt_decimal(t_sink),
                "elevated_radiative_flux_w_per_m2": fmt_decimal(flux_hot),
                "heat_pump_required_area_prim_m2": fmt_decimal(a_req_hp_prim),
                "heat_pump_required_area_aug_m2": fmt_decimal(a_req_hp_aug),
                "passive_290k_required_area_aug_m2": fmt_decimal(passive_aug_area_by_sink[t_sink]),
                "radiator_area_saved_vs_passive_290k_m2": fmt_decimal(area_saved_m2),
                "radiator_mass_saved_at_10kg_m2_kg": fmt_decimal(rad_mass_saved_10_kg),
                "net_dry_mass_penalty_vs_passive_at_10kg_m2_kg": fmt_decimal(
                    net_dry_mass_delta_vs_passive_10_kg
                ),
                "net_dry_mass_penalty_vs_passive_at_12kg_m2_kg": fmt_decimal(
                    net_dry_mass_delta_vs_passive_12_kg
                ),
                "passive_290k_dominates_on_power_and_mass": (
                    w_comp_aug_kw > 0 and net_dry_mass_delta_vs_passive_12_kg > 0
                ),
            })

        heat_pump_cases.append({
            "case_id": f"heat_pump_lift_{fmt_decimal(t_hot)}k",
            "cold_source_temperature_k": fmt_decimal(t_cabin_k),
            "radiator_temperature_k": fmt_decimal(t_hot),
            "temperature_lift_k": fmt_decimal(delta_t_lift),
            "carnot_efficiency_fraction": fmt_decimal(HEAT_PUMP_CARNOT_EFFICIENCY),
            "cop_carnot_cooling": fmt_decimal(cop_carnot),
            "cop_actual_cooling": fmt_decimal(cop_actual),
            "primary_compressor_power_kw": fmt_decimal(w_comp_prim_kw),
            "primary_compressor_energy_kwh_per_day": fmt_decimal(w_comp_prim_kw * Decimal(24)),
            "primary_total_rejected_heat_kw": fmt_decimal(q_rej_prim_kw),
            "augmented_compressor_power_kw": fmt_decimal(w_comp_aug_kw),
            "augmented_compressor_energy_kwh_per_day": fmt_decimal(w_comp_aug_kw * Decimal(24)),
            "augmented_total_rejected_heat_kw": fmt_decimal(q_rej_aug_kw),
            "illustrative_power_system_mass_penalty_kg": fmt_decimal(power_sys_mass_aug_kg),
            "illustrative_heat_pump_hardware_mass_kg": fmt_decimal(hp_hw_mass_aug_kg),
            "illustrative_fixed_mass_penalty_kg": fmt_decimal(fixed_hp_penalty_kg),
            "sink_comparisons": sink_comparisons,
        })

    # 3. O2-closure trade sweep + stoichiometric ceiling + tank-only alternative + 90d/180d cargo + OGA/Sabatier coupling
    o2_day_kg = to_decimal(l2["demand_reference"]["o2_kg_per_day_24_residents"], "o2_day_kg")
    co2_day_kg = to_decimal(
        l4["forced_cabin_ventilation"]["crew_co2_generation_kg_per_day"], "co2_day_kg"
    )
    h2o_day_14_l = to_decimal(ds_s5["water_throughput_l_per_day"]["active_14_repo"], "h2o_day_14_l")
    h2o_75_net_l_d = h2o_day_14_l * Decimal("0.25")
    t_h2o_75_days = tanked_water_l / h2o_75_net_l_d

    # Exact water-matched break-even O2 recovery fraction r_O2*
    r_o2_breakeven = Decimal(1) - tanked_o2_kg / (o2_day_kg * t_h2o_75_days)

    # Pure chemical CO2-reduction stoichiometric ceiling (all O atoms in exhaled CO2 -> O2)
    o2_in_co2_max_kg_d = co2_day_kg * (MOLAR_MASS_O2_G_MOL / MOLAR_MASS_CO2_G_MOL)
    stoich_ceiling_frac = o2_in_co2_max_kg_d / o2_day_kg
    gap_at_85pct_kg_d = Decimal("0.85") * o2_day_kg - o2_in_co2_max_kg_d
    # Standard ISS-style OGA (2 H2O -> 2 H2 + O2) + Sabatier (CO2 + 4 H2 -> CH4 + 2 H2O)
    # with makeup water electrolysis gives net 2 H2O + CO2 -> 2 O2 + CH4, recovering
    # min(50%, RQ) = 50% of crew metabolic O2 (10.08 kg/d, utilizing 60.171495% of
    # exhaled CO2). With tanked O2 and zero H2/H2O makeup, OGA returns only 2 mol H2
    # per 4 mol H2 needed by Sabatier so steady-state closure collapses to 0%.
    sabatier_oga_water_makeup_frac = min(Decimal("0.50"), stoich_ceiling_frac)
    sabatier_oga_water_makeup_o2_kg_d = o2_day_kg * sabatier_oga_water_makeup_frac
    sabatier_oga_water_makeup_co2_util_frac = (
        sabatier_oga_water_makeup_o2_kg_d / o2_in_co2_max_kg_d
    )

    # Tank-only alternative at r_O2 = 50% to match 75% H2O endurance (258.116556 d)
    o2_needed_50_for_h2o_endurance_kg = o2_day_kg * Decimal("0.50") * t_h2o_75_days
    extra_tanked_o2_kg = o2_needed_50_for_h2o_endurance_kg - tanked_o2_kg
    extra_tankage_hw_kg = extra_tanked_o2_kg * tankage_fraction
    tank_only_total_dry_delta_kg = extra_tanked_o2_kg + extra_tankage_hw_kg
    tank_only_ripples: list[dict[str, Any]] = []
    for pcase in propulsion_cases:
        dm_wet = tank_only_total_dry_delta_kg * pcase["mass_ratio"]
        tank_only_ripples.append({
            "propulsion_case_id": pcase["case_id"],
            "isp_s": fmt_decimal(pcase["isp_s"]),
            "delta_v_km_s": fmt_decimal(pcase["delta_v_km_s"]),
            "delta_dry_mass_kg": fmt_decimal(tank_only_total_dry_delta_kg),
            "delta_propellant_mass_kg": fmt_decimal(dm_wet - tank_only_total_dry_delta_kg),
            "delta_wet_mass_kg": fmt_decimal(dm_wet),
            "delta_wet_mass_pct_of_baseline_wet": fmt_decimal(
                (dm_wet / pcase["baseline_wet_kg"]) * Decimal(100)
            ),
        })

    # Ordered O2 sweep including exact break-even point
    sweep_points: list[tuple[str, Decimal]] = [
        O2_SWEEP_FIXED_FRACTIONS[0],
        O2_SWEEP_FIXED_FRACTIONS[1],
        ("water_matched_breakeven", r_o2_breakeven),
        O2_SWEEP_FIXED_FRACTIONS[2],
        O2_SWEEP_FIXED_FRACTIONS[3],
        O2_SWEEP_FIXED_FRACTIONS[4],
    ]

    # Reference 90d and 180d cargo at r_O2 = 50% and 0% (paired with 14-repo 75% H2O makeup)
    def _docking_cargo(net_o2_d: Decimal, days: int) -> tuple[Decimal, Decimal, Decimal]:
        o2_cargo = net_o2_d * Decimal(days)
        subtotal = (h2o_75_net_l_d + net_o2_d + dry_food_day_kg + spares_day_kg) * Decimal(days)
        total = subtotal * (Decimal(1) + tare_fraction)
        return o2_cargo, subtotal, total

    _, _, ref_cargo_90_50pct = _docking_cargo(o2_day_kg * Decimal("0.50"), 90)
    _, _, ref_cargo_180_50pct = _docking_cargo(o2_day_kg * Decimal("0.50"), 180)
    _, _, ref_cargo_90_0pct = _docking_cargo(o2_day_kg, 90)
    _, _, ref_cargo_180_0pct = _docking_cargo(o2_day_kg, 180)

    flux_by_sink = {
        t_sink: radiative_flux_w_per_m2(eps, sigma, t_r_passive, t_sink)
        for _, t_sink in SINK_TEMP_CASES
    }
    rec_o2_50pct_kg_d = o2_day_kg * Decimal("0.50")

    o2_closure_sweep: list[dict[str, Any]] = []
    for case_id, r_o2 in sweep_points:
        rec_o2_kg_d = o2_day_kg * r_o2
        net_o2_kg_d = o2_day_kg - rec_o2_kg_d
        o2_endurance_d = tanked_o2_kg / net_o2_kg_d
        coupled_endurance_d = min(o2_endurance_d, t_h2o_75_days)
        if abs(o2_endurance_d - t_h2o_75_days) <= Decimal("1e-9"):
            limiting = "co_limited_water_and_oxygen"
        elif o2_endurance_d < t_h2o_75_days:
            limiting = "oxygen"
        else:
            limiting = "water"

        exceeds_stoich = rec_o2_kg_d > o2_in_co2_max_kg_d
        non_co2_o2_req = max(Decimal(0), rec_o2_kg_d - o2_in_co2_max_kg_d)

        o2_90, sub_90, tot_90 = _docking_cargo(net_o2_kg_d, 90)
        o2_180, sub_180, tot_180 = _docking_cargo(net_o2_kg_d, 180)

        oga_feedback: list[dict[str, Any]] = []
        for spec_kwh_per_kg in OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2:
            total_elec_kwh_d = rec_o2_kg_d * spec_kwh_per_kg
            total_power_kw = total_elec_kwh_d / Decimal(24)
            delta_vs_50_elec_kwh_d = (rec_o2_kg_d - rec_o2_50pct_kg_d) * spec_kwh_per_kg
            delta_vs_50_power_kw = delta_vs_50_elec_kwh_d / Decimal(24)
            q_aug_plus_oga_kw = q_aug_14_kw + total_power_kw

            rad_by_sink: dict[str, dict[str, str]] = {}
            for sink_case_id, t_sink in SINK_TEMP_CASES:
                flux = flux_by_sink[t_sink]
                a_tot = (q_aug_plus_oga_kw * Decimal(1000)) / flux
                da_oga = (total_power_kw * Decimal(1000)) / flux
                da_vs_50 = (delta_vs_50_power_kw * Decimal(1000)) / flux
                rad_by_sink[f"{fmt_decimal(t_sink)}K"] = {
                    "sink_case_id": sink_case_id,
                    "coupled_required_area_m2": fmt_decimal(a_tot),
                    "oga_sabatier_area_penalty_m2": fmt_decimal(da_oga),
                    "delta_area_vs_50pct_o2_m2": fmt_decimal(da_vs_50),
                }

            oga_feedback.append({
                "specific_energy_kwh_per_kg_o2": fmt_decimal(spec_kwh_per_kg),
                "total_oga_sabatier_energy_kwh_per_day": fmt_decimal(total_elec_kwh_d),
                "total_oga_sabatier_power_kw": fmt_decimal(total_power_kw),
                "delta_energy_vs_50pct_o2_kwh_per_day": fmt_decimal(delta_vs_50_elec_kwh_d),
                "delta_power_vs_50pct_o2_kw": fmt_decimal(delta_vs_50_power_kw),
                "coupled_augmented_heat_load_kw": fmt_decimal(q_aug_plus_oga_kw),
                "radiator_feedback_290k": rad_by_sink,
            })

        o2_closure_sweep.append({
            "case_id": case_id,
            "o2_recovery_fraction": fmt_decimal(r_o2),
            "o2_recovery_pct": fmt_decimal(r_o2 * Decimal(100)),
            "recovered_o2_kg_per_day": fmt_decimal(rec_o2_kg_d),
            "net_tanked_o2_drawdown_kg_per_day": fmt_decimal(net_o2_kg_d),
            "o2_reserve_days": fmt_decimal(o2_endurance_d),
            "water_75pct_reserve_days": fmt_decimal(t_h2o_75_days),
            "coupled_transit_endurance_days": fmt_decimal(coupled_endurance_d),
            "limiting_consumable": limiting,
            "exceeds_pure_co2_stoichiometric_ceiling": exceeds_stoich,
            "min_non_co2_o2_required_kg_per_day": fmt_decimal(non_co2_o2_req),
            "docking_cargo_90d": {
                "o2_makeup_kg": fmt_decimal(o2_90),
                "net_consumables_subtotal_kg": fmt_decimal(sub_90),
                "total_with_15pct_tare_kg": fmt_decimal(tot_90),
                "delta_vs_50pct_o2_kg": fmt_decimal(tot_90 - ref_cargo_90_50pct),
                "delta_vs_0pct_o2_kg": fmt_decimal(tot_90 - ref_cargo_90_0pct),
            },
            "docking_cargo_180d": {
                "o2_makeup_kg": fmt_decimal(o2_180),
                "net_consumables_subtotal_kg": fmt_decimal(sub_180),
                "total_with_15pct_tare_kg": fmt_decimal(tot_180),
                "delta_vs_50pct_o2_kg": fmt_decimal(tot_180 - ref_cargo_180_50pct),
                "delta_vs_0pct_o2_kg": fmt_decimal(tot_180 - ref_cargo_180_0pct),
            },
            "oga_sabatier_coupling": oga_feedback,
        })

    # Compute summary highlights for quick programmatic verification
    min_passive_dm = min(
        to_decimal(row["augmented_delta_dry_mass_kg"], "dm")
        for case in passive_radiator_cases
        for row in case["areal_mass_sensitivity"]
    )
    max_passive_dm = max(
        to_decimal(row["augmented_delta_dry_mass_kg"], "dm")
        for case in passive_radiator_cases
        for row in case["areal_mass_sensitivity"]
    )
    all_passive_dominate = all(
        sc["passive_290k_dominates_on_power_and_mass"]
        for hp in heat_pump_cases
        for sc in hp["sink_comparisons"]
    )

    study: dict[str, Any] = {
        "schema": SCHEMA,
        "scenario_id": SCENARIO_ID,
        "site_id": "deep-space-ship",
        "generated_by": GENERATED_BY,
        "disclaimer": DISCLAIMER,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "synthetic_illustrative_only": True,
        "sustainability": "not_assessed",
        "bg_gates_status": "BG-001..015 UNRESOLVED",
        "owner_review_status": "pending",
        "source_pins": {
            "examples/settlement-004/deep-space-ship-ledgers-v2.json": {
                "bytes": len(v2_raw),
                "sha256": sha256_bytes(v2_raw),
                "modified": False,
            },
            "examples/settlement-005/allocation/allocation.json": {
                "bytes": len(alloc_raw),
                "sha256": sha256_bytes(alloc_raw),
                "modified": False,
            },
            "examples/thermal-profiles.json": {
                "bytes": len(thermal_raw),
                "sha256": sha256_bytes(thermal_raw),
                "modified": False,
            },
        },
        "baseline_inputs": {
            "residents": residents,
            "stefan_boltzmann_sigma_exact_str": l1["stefan_boltzmann_sigma_exact_str"],
            "emissivity": fmt_decimal(eps),
            "passive_radiator_temperature_k": fmt_decimal(t_r_passive),
            "cabin_cold_source_temperature_c": fmt_decimal(cabin_temp_c),
            "cabin_cold_source_temperature_k": fmt_decimal(t_cabin_k),
            "nominal_radiator_area_m2": fmt_decimal(a_nom),
            "active_14_repo_electrical_kwh_per_day": fmt_decimal(e_14_kwh_d),
            "crew_metabolic_heat_kw": fmt_decimal(crew_heat_kw),
            "active_14_repo_primary_heat_load_kw": fmt_decimal(q_prim_14_kw),
            "active_14_repo_l4_microgravity_eclss_kw": fmt_decimal(q_l4_14_kw),
            "active_14_repo_augmented_heat_load_kw": fmt_decimal(q_aug_14_kw),
            "baseline_dry_mass_m_dry_kg": fmt_decimal(m_dry),
            "standard_gravity_g0_m_s2": fmt_decimal(g0),
            "tanked_water_l": fmt_decimal(tanked_water_l),
            "tanked_o2_kg": fmt_decimal(tanked_o2_kg),
            "tankage_hardware_fraction": fmt_decimal(tankage_fraction),
            "docking_cargo_tare_fraction": fmt_decimal(tare_fraction),
            "crew_o2_demand_kg_per_day": fmt_decimal(o2_day_kg),
            "crew_co2_generation_kg_per_day": fmt_decimal(co2_day_kg),
            "active_14_repo_water_throughput_l_per_day": fmt_decimal(h2o_day_14_l),
            "active_14_repo_water_75pct_net_drawdown_l_per_day": fmt_decimal(h2o_75_net_l_d),
            "active_14_repo_water_75pct_reserve_days": fmt_decimal(t_h2o_75_days),
        },
        "passive_radiator_closure": {
            "formula": "Q = emissivity * sigma * A * (T_r^4 - T_sink^4); delta_m_dry = max(0, A_req - 50) * rho_rad",
            "areal_mass_sweep_kg_per_m2": [fmt_decimal(r) for r in RADIATOR_AREAL_MASS_KG_M2],
            "augmented_delta_dry_mass_min_kg": fmt_decimal(min_passive_dm),
            "augmented_delta_dry_mass_max_kg": fmt_decimal(max_passive_dm),
            "augmented_delta_dry_mass_min_pct_of_m_dry": fmt_decimal((min_passive_dm / m_dry) * Decimal(100)),
            "augmented_delta_dry_mass_max_pct_of_m_dry": fmt_decimal((max_passive_dm / m_dry) * Decimal(100)),
            "cases": passive_radiator_cases,
            "tsiolkovsky_wet_mass_ripples": tsiolkovsky_radiator_ripples,
        },
        "vapor_compression_heat_pump_comparison": {
            "formula": "COP_cooling = eta_Carnot * T_cold / (T_r - T_cold); W_comp = Q_load / COP_cooling; Q_rej = Q_load + W_comp",
            "cold_source_temperature_k": fmt_decimal(t_cabin_k),
            "carnot_efficiency_fraction": fmt_decimal(HEAT_PUMP_CARNOT_EFFICIENCY),
            "illustrative_power_system_specific_mass_kg_per_kwe": fmt_decimal(
                HEAT_PUMP_POWER_SYSTEM_KG_PER_KWE
            ),
            "illustrative_heat_pump_hardware_specific_mass_kg_per_kwth": fmt_decimal(
                HEAT_PUMP_HARDWARE_KG_PER_KWTH
            ),
            "parameter_status": "declared_assumption",
            "passive_290k_dominates_all_cases": all_passive_dominate,
            "conclusion": (
                f"Passive radiator expansion at {fmt_decimal(t_r_passive)} K "
                f"({fmt_decimal(t_cabin_k - t_r_passive)} K below the {fmt_decimal(t_cabin_k)} K cabin setpoint) "
                f"requires 0 kW of vapor-compression electrical power and adds only "
                f"{fmt_decimal(min_passive_dm)}-{fmt_decimal(max_passive_dm)} kg "
                f"({fmt_decimal((min_passive_dm / m_dry) * Decimal(100))}-"
                f"{fmt_decimal((max_passive_dm / m_dry) * Decimal(100))}% of m_dry = {fmt_decimal(m_dry)} kg) "
                f"across 50/200/240 K sinks and 5-12 kg/m^2 areal masses. Lifting T_r to 300/315/330 K "
                f"at eta_Carnot={fmt_decimal(HEAT_PUMP_CARNOT_EFFICIENCY)} adds "
                f"+{heat_pump_cases[0]['augmented_compressor_power_kw']}/"
                f"+{heat_pump_cases[1]['augmented_compressor_power_kw']}/"
                f"+{heat_pump_cases[2]['augmented_compressor_power_kw']} kW "
                "of continuous compressor load (which also becomes extra rejected heat) and carries a "
                "positive net dry-mass penalty across all three sink cases once power-system and "
                "heat-pump hardware masses are counted."
            ),
            "cases": heat_pump_cases,
        },
        "o2_closure_trade": {
            "stoichiometric_bounds": {
                "molar_mass_o2_g_per_mol": fmt_decimal(MOLAR_MASS_O2_G_MOL),
                "molar_mass_co2_g_per_mol": fmt_decimal(MOLAR_MASS_CO2_G_MOL),
                "crew_o2_demand_kg_per_day": fmt_decimal(o2_day_kg),
                "crew_co2_generation_kg_per_day": fmt_decimal(co2_day_kg),
                "max_o2_recoverable_from_co2_kg_per_day": fmt_decimal(o2_in_co2_max_kg_d),
                "pure_chemical_co2_stoichiometric_ceiling_fraction": fmt_decimal(stoich_ceiling_frac),
                "pure_chemical_co2_stoichiometric_ceiling_pct": fmt_decimal(
                    stoich_ceiling_frac * Decimal(100)
                ),
                "oga_sabatier_water_makeup_limit_o2_kg_per_day": fmt_decimal(
                    sabatier_oga_water_makeup_o2_kg_d
                ),
                "oga_sabatier_water_makeup_limit_pct": fmt_decimal(
                    sabatier_oga_water_makeup_frac * Decimal(100)
                ),
                "oga_sabatier_water_makeup_co2_utilization_pct": fmt_decimal(
                    sabatier_oga_water_makeup_co2_util_frac * Decimal(100)
                ),
                "min_non_co2_o2_required_at_85pct_kg_per_day": fmt_decimal(gap_at_85pct_kg_d),
                "stoichiometric_note": (
                    f"Exhaled CO2 ({fmt_decimal(co2_day_kg)} kg/d) contains at most "
                    f"{fmt_decimal(o2_in_co2_max_kg_d)} kg/d of oxygen atoms "
                    f"({fmt_decimal(stoich_ceiling_frac * Decimal(100))}% of "
                    f"{fmt_decimal(o2_day_kg)} kg/d crew O2 demand; molar RQ = "
                    f"{fmt_decimal(stoich_ceiling_frac)}). Standard ISS-style OGA "
                    "(2 H2O -> 2 H2 + O2) + Sabatier (CO2 + 4 H2 -> CH4 + 2 H2O) "
                    "with makeup water electrolysis (net 2 H2O + CO2 -> 2 O2 + CH4) "
                    f"recovers min(50%, RQ) = {fmt_decimal(sabatier_oga_water_makeup_frac * Decimal(100))}% "
                    f"of crew metabolic O2 ({fmt_decimal(sabatier_oga_water_makeup_o2_kg_d)} kg/d, "
                    f"utilizing {fmt_decimal(sabatier_oga_water_makeup_co2_util_frac * Decimal(100))}% "
                    "of exhaled CO2; with tanked O2 and zero H2/H2O makeup, OGA returns only "
                    "2 mol H2 per 4 mol H2 needed by Sabatier so steady-state closure collapses to 0%). "
                    "Exceeding 50% up to the pure chemical CO2-reduction ceiling "
                    f"({fmt_decimal(stoich_ceiling_frac * Decimal(100))}%) requires methane pyrolysis, "
                    "Bosch, or carbon-formation H2 recovery. Reaching 85% O2 closure "
                    f"({fmt_decimal(Decimal('0.85') * o2_day_kg)} kg/d) physically requires at least "
                    f"{fmt_decimal(gap_at_85pct_kg_d)} kg/d of non-CO2 O2 from photosynthetic crop gas "
                    "exchange or metabolic-water electrolysis."
                ),
            },
            "water_matched_breakeven": {
                "target_water_75pct_reserve_days": fmt_decimal(t_h2o_75_days),
                "breakeven_o2_recovery_fraction": fmt_decimal(r_o2_breakeven),
                "breakeven_o2_recovery_pct": fmt_decimal(r_o2_breakeven * Decimal(100)),
                "breakeven_recovered_o2_kg_per_day": fmt_decimal(o2_day_kg * r_o2_breakeven),
                "breakeven_net_drawdown_kg_per_day": fmt_decimal(o2_day_kg * (Decimal(1) - r_o2_breakeven)),
                "endurance_gain_over_50pct_o2_days": fmt_decimal(
                    t_h2o_75_days - tanked_o2_kg / (o2_day_kg * Decimal("0.50"))
                ),
            },
            "tank_only_alternative_at_50pct_o2": {
                "target_endurance_days": fmt_decimal(t_h2o_75_days),
                "baseline_tanked_o2_kg": fmt_decimal(tanked_o2_kg),
                "required_tanked_o2_kg": fmt_decimal(o2_needed_50_for_h2o_endurance_kg),
                "extra_o2_consumable_kg": fmt_decimal(extra_tanked_o2_kg),
                "extra_tankage_hardware_25pct_kg": fmt_decimal(extra_tankage_hw_kg),
                "total_extra_dry_mass_kg": fmt_decimal(tank_only_total_dry_delta_kg),
                "total_extra_dry_mass_pct_of_m_dry": fmt_decimal(
                    (tank_only_total_dry_delta_kg / m_dry) * Decimal(100)
                ),
                "tsiolkovsky_wet_mass_ripples": tank_only_ripples,
            },
            "oga_sabatier_specific_energy_sweep_kwh_per_kg_o2": [
                fmt_decimal(v) for v in OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2
            ],
            "sweep": o2_closure_sweep,
        },
    }
    _assert_no_workspace_paths(study)
    return study


def render_csv_bytes(study: dict[str, Any]) -> bytes:
    """Render a deterministic UTF-8 LF CSV summary of all key deep-space closure trade rows."""
    headers = [
        "section",
        "case_id",
        "parameter_1",
        "parameter_2",
        "metric_primary",
        "metric_secondary",
        "metric_tertiary",
        "delta_dry_mass_kg",
        "delta_power_kw",
        "notes",
    ]
    rows: list[list[str]] = []

    for case in study["passive_radiator_closure"]["cases"]:
        for am in case["areal_mass_sensitivity"]:
            rows.append([
                "passive_radiator_290k",
                f"{case['case_id']}_rho{am['areal_mass_kg_per_m2']}",
                f"T_sink={case['sink_temperature_k']}K",
                f"rho={am['areal_mass_kg_per_m2']}kg/m2",
                f"A_prim={case['primary_load']['required_area_m2']}m2",
                f"A_aug={case['augmented_with_l4_load']['required_area_m2']}m2",
                f"dA_aug={case['augmented_with_l4_load']['delta_area_over_50m2_m2']}m2",
                am["augmented_delta_dry_mass_kg"],
                "0",
                f"pct_m_dry={am['augmented_delta_dry_mass_pct_of_m_dry']}%",
            ])

    for hp in study["vapor_compression_heat_pump_comparison"]["cases"]:
        for sc in hp["sink_comparisons"]:
            rows.append([
                "heat_pump_lift",
                f"{hp['case_id']}__{sc['sink_case_id']}",
                f"T_r={hp['radiator_temperature_k']}K",
                f"T_sink={sc['sink_temperature_k']}K",
                f"COP={hp['cop_actual_cooling']}",
                f"A_hp_aug={sc['heat_pump_required_area_aug_m2']}m2",
                f"A_saved={sc['radiator_area_saved_vs_passive_290k_m2']}m2",
                sc["net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"],
                hp["augmented_compressor_power_kw"],
                f"passive_dominates={sc['passive_290k_dominates_on_power_and_mass']}",
            ])

    for rip in study["passive_radiator_closure"]["tsiolkovsky_wet_mass_ripples"]:
        if rip["areal_mass_kg_per_m2"] == "10":
            rows.append([
                "tsiolkovsky_passive_ripple_10kg_m2",
                f"{rip['sink_case_id']}__{rip['propulsion_case_id']}",
                f"Isp={rip['isp_s']}s",
                f"dv={rip['delta_v_km_s']}km/s",
                f"MR={rip['mass_ratio_wet_over_dry']}",
                f"dM_wet={rip['delta_wet_mass_kg']}kg",
                f"dM_prop={rip['delta_propellant_mass_kg']}kg",
                rip["delta_dry_mass_kg"],
                "0",
                f"pct_wet={rip['delta_wet_mass_pct_of_baseline_wet']}%",
            ])

    for o2 in study["o2_closure_trade"]["sweep"]:
        oga7 = o2["oga_sabatier_coupling"][0]
        oga9 = o2["oga_sabatier_coupling"][1]
        rows.append([
            "o2_closure_sweep",
            o2["case_id"],
            f"r_O2={o2['o2_recovery_pct']}%",
            f"limiting={o2['limiting_consumable']}",
            f"endurance={o2['coupled_transit_endurance_days']}d",
            f"cargo90={o2['docking_cargo_90d']['total_with_15pct_tare_kg']}kg",
            f"cargo180={o2['docking_cargo_180d']['total_with_15pct_tare_kg']}kg",
            o2["docking_cargo_90d"]["delta_vs_50pct_o2_kg"],
            f"{oga7['total_oga_sabatier_power_kw']}/{oga9['total_oga_sabatier_power_kw']}",
            (
                f"exceeds_co2_stoich={o2['exceeds_pure_co2_stoichiometric_ceiling']};"
                f"non_co2_o2={o2['min_non_co2_o2_required_kg_per_day']}kg/d;"
                f"A50K_7_9={oga7['radiator_feedback_290k']['50K']['coupled_required_area_m2']}/"
                f"{oga9['radiator_feedback_290k']['50K']['coupled_required_area_m2']}m2"
            ),
        ])

    tank_alt = study["o2_closure_trade"]["tank_only_alternative_at_50pct_o2"]
    rows.append([
        "o2_tank_only_alternative",
        "tank_only_50pct_to_match_75pct_water",
        f"target={tank_alt['target_endurance_days']}d",
        f"extra_o2={tank_alt['extra_o2_consumable_kg']}kg",
        f"tankage={tank_alt['extra_tankage_hardware_25pct_kg']}kg",
        f"pct_m_dry={tank_alt['total_extra_dry_mass_pct_of_m_dry']}%",
        "0_extra_oga_power",
        tank_alt["total_extra_dry_mass_kg"],
        "0",
        "Matches 258.116556 d 75% H2O endurance without raising r_O2 above 50%",
    ])

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    text = buf.getvalue()
    if "/workspace/" in text:
        raise ClosureStudyError("host '/workspace/' path leak in rendered CSV")
    return text.encode("utf-8")


def validate_study(study: dict[str, Any]) -> list[str]:
    """Verify standing boundary invariants and internal consistency of the closure study."""
    errors: list[str] = []
    if study.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA!r}")
    if study.get("scenario_id") != SCENARIO_ID:
        errors.append(f"scenario_id must be {SCENARIO_ID!r}")
    if study.get("physical_flight_ready") is not False:
        errors.append("physical_flight_ready must be false")
    if study.get("habitability_assessed") is not False:
        errors.append("habitability_assessed must be false")
    if study.get("synthetic_illustrative_only") is not True:
        errors.append("synthetic_illustrative_only must be true")
    if study.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")
    if study.get("bg_gates_status") != "BG-001..015 UNRESOLVED":
        errors.append("bg_gates_status must be 'BG-001..015 UNRESOLVED'")
    if study.get("owner_review_status") != "pending":
        errors.append("owner_review_status must be 'pending'")
    try:
        _assert_no_workspace_paths(study)
    except ClosureStudyError as exc:
        errors.append(str(exc))
    return errors


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        study = build_study(
            Path(args.v2_ledgers),
            Path(args.s5_allocation),
            Path(args.thermal_profiles),
        )
        errors = validate_study(study)
        if errors:
            raise ClosureStudyError("; ".join(errors))
        json_out = Path(args.out)
        csv_out = Path(args.csv_out)
        _check_safe_output_path(json_out)
        _check_safe_output_path(csv_out)
        json_bytes = canonical_json_bytes(study)
        csv_bytes = render_csv_bytes(study)
        json_out.parent.mkdir(parents=True, exist_ok=True)
        csv_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_bytes(json_bytes)
        csv_out.write_bytes(csv_bytes)
    except (OSError, ClosureStudyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {json_out} ({len(json_bytes)} bytes, sha256={sha256_bytes(json_bytes)})")
    print(f"Wrote {csv_out} ({len(csv_bytes)} bytes, sha256={sha256_bytes(csv_bytes)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        rebuilt = build_study(
            Path(args.v2_ledgers),
            Path(args.s5_allocation),
            Path(args.thermal_profiles),
        )
        errors = validate_study(rebuilt)
        if errors:
            raise ClosureStudyError("; ".join(errors))
        rebuilt_json = canonical_json_bytes(rebuilt)
        rebuilt_csv = render_csv_bytes(rebuilt)
        json_path = Path(args.out)
        csv_path = Path(args.csv_out)
        committed_obj, committed_json = load_strict_json(json_path)
        committed_csv = csv_path.read_bytes()
    except (OSError, ClosureStudyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if committed_json != rebuilt_json:
        print(
            f"DRIFT: {json_path} differs from re-emitted bytes "
            f"(committed={sha256_bytes(committed_json)}, rebuilt={sha256_bytes(rebuilt_json)})",
            file=sys.stderr,
        )
        return 2
    if committed_csv != rebuilt_csv:
        print(
            f"DRIFT: {csv_path} differs from re-emitted bytes "
            f"(committed={sha256_bytes(committed_csv)}, rebuilt={sha256_bytes(rebuilt_csv)})",
            file=sys.stderr,
        )
        return 2
    val_errors = validate_study(committed_obj)
    if val_errors:
        print("INVALID:", "; ".join(val_errors), file=sys.stderr)
        return 2
    print(
        f"OK: {json_path.name}={sha256_bytes(committed_json)[:12]} ({len(committed_json)} bytes), "
        f"{csv_path.name}={sha256_bytes(committed_csv)[:12]} ({len(committed_csv)} bytes)"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Emit or verify the settlement-006 deep-space radiator & O2 closure study."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("emit", _cmd_emit, "Emit canonical JSON and CSV deep-space closure study artifacts."),
        ("check", _cmd_check, "Verify byte-exact JSON and CSV deep-space closure study artifacts."),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--v2-ledgers", default=str(DEFAULT_V2_LEDGERS_PATH))
        p.add_argument("--s5-allocation", default=str(DEFAULT_S5_ALLOCATION_PATH))
        p.add_argument("--thermal-profiles", default=str(DEFAULT_THERMAL_PROFILES_PATH))
        p.add_argument("--out", default=str(DEFAULT_JSON_OUT_PATH))
        p.add_argument("--csv-out", default=str(DEFAULT_CSV_OUT_PATH))
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
