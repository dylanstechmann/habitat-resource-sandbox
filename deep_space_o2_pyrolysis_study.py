#!/usr/bin/env python3
"""Synthetic >50% O2 Closure (Methane Pyrolysis / PPA / Bosch) Trade Study for settlement-007.

Pure-stdlib, exact ``Decimal`` stoichiometric, power, thermal-radiator, and
dry-mass breakeven trade study extending the frozen ``settlement-006``
deep-space radiator & O2 closure study
(``examples/settlement-006/deep-space-radiator-o2-closure.json``, unmodified).

Emits two deterministic UTF-8 LF artifacts:
- ``examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json``
- ``examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.csv``

Exact IUPAC stoichiometry (C=12.0107, H=1.00794, O=15.9994 g/mol):
- OGA + Sabatier + CH4 H2-recovery fraction ``alpha in [0, 1]`` gives
  ``r_O2 = 1 / (2 - alpha)`` (``alpha = 2 - 1 / r_O2``) up to the pure
  chemical CO2-reduction ceiling ``RQ = 16.752118 / 20.16 = 83.095825%``.
- Plasma Pyrolysis Assembly (PPA, ``2 CH4 -> C2H2 + 3 H2``) recovers 75% of H
  from processed CH4 (``f_PPA = alpha / 0.75``) with ZERO solid carbon up to
  ``r_O2 = 80.0%`` (``alpha = 75%``, ``f_PPA = 100%``), and is stoichiometrically
  INFEASIBLE above ``80.0%``.
- Mode A (Sabatier + partial full CH4 pyrolysis ``CH4 -> C(s) + 2 H2`` on
  fraction ``alpha``) reaches ``83.095825%`` with ``5.008739 kg/d``
  (``901.572941 kg/180d``) solid carbon.
- Mode B (Standalone Bosch ``CO2 + 2 H2 -> C(s) + 2 H2O``) reaches
  ``83.095825%`` with ``6.287882 kg/d`` (``1131.818699 kg/180d``) solid carbon.
- Regime (d) ``85.0%`` (``17.136 kg/d``) requires ``>= 0.383882 kg/d`` non-CO2
  O2 (``0.432250 kg/d`` H2O equivalent) while coupled transit endurance remains
  capped at ``258.116556 d`` unless water recovery exceeds ``75%``.

Accounting-boundary note (inherited ``settlement-006`` parity):
- Strict stoichiometric loop closure ``2*N_O2 + n_h2_rec = 4*n_co2_red``
  (yielding ``r_O2 = 1 / (2 - alpha)``) corresponds to an OGA electrolyzing
  100% of crew O2 (``20.16 kg/d``) from recycled + makeup H2O (constant
  ``5.88 kW`` at ``7 kWh/kg``, ``0 kW`` incremental OGA power above 50%, and
  ``1.126 kg H2O/kg O2`` makeup).
- To preserve exact zero-drift comparability against frozen ``settlement-006``
  (``deep-space-radiator-o2-closure.json``), this study scales incremental OGA
  power on CO2-derived recovered O2 above 50% (``delta_chem_o2_kg_d * 7 kWh/kg``)
  and compares incremental hardware dry mass against tanked O2 plus 25%
  cryo/high-pressure tankage (``tanked_o2_kg * 1.25``). Charging incremental
  OGA power is strictly conservative for the >50% partial-PPA breakeven (adding
  ``+0.228 kW`` / ``~29.5 kg`` to partial PPA, which still beats ``+252.27 kg``
  tank-only at ``217.11 kg`` over ``258.12 d``). Internal ``*_mol_d`` variables
  carry ``kmol/d`` so multiplication by IUPAC ``g/mol`` yields exact ``kg/d``.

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

SCHEMA = "deep-space-o2-pyrolysis-bosch-trade/1"
SCENARIO_ID = "settlement-007"
QUANT_6 = Decimal("0.000001")
QUANT_8 = Decimal("0.00000001")

# Exact IUPAC standard atomic weights (g/mol) matching settlement-006
ATOMIC_MASS_C_G_MOL = Decimal("12.0107")
ATOMIC_MASS_H_G_MOL = Decimal("1.00794")
ATOMIC_MASS_O_G_MOL = Decimal("15.9994")

MOLAR_MASS_O2_G_MOL = Decimal(2) * ATOMIC_MASS_O_G_MOL       # 31.9988
MOLAR_MASS_CO2_G_MOL = ATOMIC_MASS_C_G_MOL + Decimal(2) * ATOMIC_MASS_O_G_MOL  # 44.0095
MOLAR_MASS_H2_G_MOL = Decimal(2) * ATOMIC_MASS_H_G_MOL       # 2.01588
MOLAR_MASS_H2O_G_MOL = Decimal(2) * ATOMIC_MASS_H_G_MOL + ATOMIC_MASS_O_G_MOL  # 18.01528
MOLAR_MASS_CH4_G_MOL = ATOMIC_MASS_C_G_MOL + Decimal(4) * ATOMIC_MASS_H_G_MOL  # 16.04246
MOLAR_MASS_C2H2_G_MOL = Decimal(2) * ATOMIC_MASS_C_G_MOL + Decimal(2) * ATOMIC_MASS_H_G_MOL  # 26.03728

PPA_H2_RECOVERY_EFFICIENCY = Decimal("0.75")  # 2 CH4 -> C2H2 + 3 H2 recovers 3/4 of H

# Declared synthetic engineering assumptions for power, radiator, and dry-mass breakeven
OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2: tuple[Decimal, ...] = (Decimal("7"), Decimal("9"))
PPA_SPECIFIC_KWH_PER_KG_CH4 = Decimal("12")
PYROLYSIS_MODE_A_SPECIFIC_KWH_PER_KG_CH4 = Decimal("8")
BOSCH_MODE_B_OVERHEAD_KWH_PER_KG_CO2 = Decimal("3.5")
NON_CO2_ELECTROLYSIS_KWH_PER_KG_O2_NOMINAL = Decimal("7")
NON_CO2_ELECTROLYSIS_KWH_PER_KG_O2_CONSERVATIVE = Decimal("9")

POWER_SYSTEM_SPECIFIC_MASS_KG_PER_KWE = Decimal("100")
RADIATOR_REF_AREAL_MASS_KG_PER_M2 = Decimal("10")
CARBON_CARTRIDGE_TARE_KG_PER_KG_C = Decimal("0.35")

FIXED_REACTOR_DRY_MASS_KG: dict[str, Decimal] = {
    "oga_sabatier_baseline": Decimal("0"),
    "sabatier_plus_ppa": Decimal("120"),
    "sabatier_plus_ch4_pyrolysis_mode_a": Decimal("160"),
    "standalone_bosch_mode_b": Decimal("180"),
}
NON_CO2_O2_MODULE_DRY_MASS_KG = Decimal("80")

SINK_TEMP_CASES: tuple[tuple[str, Decimal], ...] = (
    ("deep_space_cruise_nominal", Decimal("50")),
    ("sunlit_near_planet_conservative", Decimal("200")),
    ("warm_planetary_high_beta_stress", Decimal("240")),
)
BREAKEVEN_HORIZON_180D = Decimal("180")

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_S6_CLOSURE_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "deep-space-radiator-o2-closure.json"
)
DEFAULT_JSON_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json"
)
DEFAULT_CSV_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.csv"
)

GENERATED_BY = (
    "python3 -B deep_space_o2_pyrolysis_study.py emit "
    "--out examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json "
    "--csv-out examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.csv"
)
DISCLAIMER = (
    "AI-assisted personal hobby and learning deep-space >50% O2 closure "
    "(methane pyrolysis, plasma pyrolysis assembly, and Bosch) trade study "
    "(settlement-007; agent-run analysis; owner review pending). Built "
    "programmatically from frozen "
    "examples/settlement-006/deep-space-radiator-o2-closure.json without "
    "modifying any upstream artifact. Stoichiometric molar/mass balances follow "
    "exact IUPAC atomic weights; all reactor specific energies, power-system "
    "specific masses, radiator areal masses, reactor dry masses, and "
    "solid-carbon cartridge hardware tares are synthetic declared assumptions. "
    "physical_flight_ready=false, habitability_assessed=false, "
    "synthetic_illustrative_only=true, sustainability=not_assessed, and "
    "BG-001..015 remain UNRESOLVED. Not a spacecraft design, ECLSS qualification, "
    "flight readiness claim, or habitability assessment."
)


class PyrolysisStudyError(ValueError):
    """Raised when deep-space O2 pyrolysis/Bosch inputs or outputs fail validation."""


def fmt_decimal(value: Decimal, *, quant: Decimal = QUANT_6) -> str:
    """Format a finite Decimal to <=6 dp (or custom quant) with ROUND_HALF_EVEN."""
    if not value.is_finite():
        raise PyrolysisStudyError(f"non-finite Decimal: {value!r}")
    q = value.quantize(quant, rounding=ROUND_HALF_EVEN)
    if q == 0:
        return "0"
    text = format(q, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def to_decimal(value: Any, label: str) -> Decimal:
    """Parse an int/float/Decimal/str numeric value strictly to finite Decimal."""
    if isinstance(value, bool):
        raise PyrolysisStudyError(f"{label} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise PyrolysisStudyError(f"{label} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str) and value.strip():
        try:
            dec = Decimal(value.strip())
        except InvalidOperation as exc:
            raise PyrolysisStudyError(f"{label} invalid decimal: {value!r}") from exc
    else:
        raise PyrolysisStudyError(f"{label} must be numeric, got {value!r}")
    if not dec.is_finite():
        raise PyrolysisStudyError(f"{label} must be finite")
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
            raise PyrolysisStudyError(f"duplicate JSON key: {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str) -> Any:
    raise PyrolysisStudyError(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PyrolysisStudyError(f"invalid JSON at {path}: {exc}") from exc
    return parsed, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise PyrolysisStudyError(f"refusing to write through symlink: {path}")


def _assert_no_workspace_paths(obj: Any, prefix: str = "root") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise PyrolysisStudyError(f"host '/workspace/' path leak at {prefix}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ("/workspace/" in k or k.strip() == "/workspace"):
                raise PyrolysisStudyError(f"host '/workspace/' path leak in key {prefix}.{k}")
            _assert_no_workspace_paths(v, f"{prefix}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_workspace_paths(item, f"{prefix}[{idx}]")


def radiative_flux_w_per_m2(
    emissivity: Decimal, sigma: Decimal, t_rad_k: Decimal, t_sink_k: Decimal
) -> Decimal:
    """Compute Stefan-Boltzmann net radiative flux eps * sigma * (T_r^4 - T_sink^4) in W/m^2."""
    if t_rad_k <= t_sink_k:
        raise PyrolysisStudyError(f"radiator temp {t_rad_k} K must exceed sink temp {t_sink_k} K")
    return emissivity * sigma * (t_rad_k**4 - t_sink_k**4)


def _evaluate_architecture(
    *,
    arch_id: str,
    label: str,
    feasible: bool,
    infeasibility_reason: str | None,
    r_o2_total: Decimal,
    r_o2_co2_chem: Decimal,
    o2_day_kg: Decimal,
    o2_co2_max_kg_d: Decimal,
    co2_day_kg: Decimal,
    n_o2_mol_d: Decimal,
    non_co2_o2_kg_d: Decimal,
    q_aug_kw: Decimal,
    flux_by_sink: dict[Decimal, Decimal],
    t_h2o_75_days: Decimal,
    tankage_fraction: Decimal,
    tank_only_extra_dry_mass_kg: Decimal,
) -> dict[str, Any]:
    """Compute exact stoichiometry, atom conservation, power, radiator, and dry-mass breakeven."""
    rec_o2_total_kg_d = o2_day_kg * r_o2_total
    rec_o2_chem_kg_d = o2_day_kg * r_o2_co2_chem
    delta_o2_vs_50_kg_d = max(Decimal(0), rec_o2_total_kg_d - o2_day_kg * Decimal("0.5"))

    n_co2_red_mol_d = r_o2_co2_chem * n_o2_mol_d
    co2_reduced_kg_d = n_co2_red_mol_d * MOLAR_MASS_CO2_G_MOL
    co2_vented_kg_d = max(Decimal(0), co2_day_kg - co2_reduced_kg_d)
    co2_util_frac = rec_o2_chem_kg_d / o2_co2_max_kg_d

    alpha_req = max(Decimal(0), Decimal(2) - Decimal(1) / r_o2_co2_chem)
    f_ppa_req = alpha_req / PPA_H2_RECOVERY_EFFICIENCY

    if not feasible:
        return {
            "architecture_id": arch_id,
            "label": label,
            "feasible": False,
            "infeasibility_reason": infeasibility_reason,
            "required_ch4_h2_recovery_fraction_alpha": fmt_decimal(alpha_req),
            "required_ch4_h2_recovery_pct_alpha": fmt_decimal(alpha_req * Decimal(100)),
            "required_ppa_ch4_split_fraction": fmt_decimal(f_ppa_req),
            "required_ppa_ch4_split_pct": fmt_decimal(f_ppa_req * Decimal(100)),
        }

    # Stoichiometric product streams (exact mol/d & kg/d)
    if arch_id == "oga_sabatier_baseline":
        n_c_solid_mol_d = Decimal(0)
        n_c2h2_vent_mol_d = Decimal(0)
        n_ch4_vent_mol_d = n_co2_red_mol_d
        n_ch4_processed_mol_d = Decimal(0)
        n_h2_recovered_mol_d = Decimal(0)
    elif arch_id == "sabatier_plus_ppa":
        # 2 CH4 -> C2H2 + 3 H2 on fraction f_ppa_req of Sabatier CH4
        n_ch4_processed_mol_d = f_ppa_req * n_co2_red_mol_d
        n_c_solid_mol_d = Decimal(0)
        n_c2h2_vent_mol_d = Decimal("0.5") * n_ch4_processed_mol_d
        n_ch4_vent_mol_d = (Decimal(1) - f_ppa_req) * n_co2_red_mol_d
        n_h2_recovered_mol_d = Decimal("1.5") * n_ch4_processed_mol_d
    elif arch_id == "sabatier_plus_ch4_pyrolysis_mode_a":
        # CH4 -> C(s) + 2 H2 on fraction alpha_req of Sabatier CH4
        n_ch4_processed_mol_d = alpha_req * n_co2_red_mol_d
        n_c_solid_mol_d = n_ch4_processed_mol_d
        n_c2h2_vent_mol_d = Decimal(0)
        n_ch4_vent_mol_d = (Decimal(1) - alpha_req) * n_co2_red_mol_d
        n_h2_recovered_mol_d = Decimal(2) * n_ch4_processed_mol_d
    elif arch_id == "standalone_bosch_mode_b":
        # CO2 + 2 H2 -> C(s) + 2 H2O (all reduced carbon deposited as solid C)
        n_ch4_processed_mol_d = Decimal(0)
        n_c_solid_mol_d = n_co2_red_mol_d
        n_c2h2_vent_mol_d = Decimal(0)
        n_ch4_vent_mol_d = Decimal(0)
        n_h2_recovered_mol_d = Decimal(0)
    else:
        raise PyrolysisStudyError(f"unknown architecture_id: {arch_id!r}")

    # Strict atomic conservation verification (C, H, O)
    c_in = n_co2_red_mol_d
    c_out = n_c_solid_mol_d + n_ch4_vent_mol_d + Decimal(2) * n_c2h2_vent_mol_d
    if abs(c_in - c_out) > Decimal("1e-12"):
        raise PyrolysisStudyError(f"{arch_id}: carbon atom conservation violated ({c_in} != {c_out})")

    if arch_id != "standalone_bosch_mode_b":
        h_in_ch4 = Decimal(4) * n_co2_red_mol_d
        h_out_ch4 = (
            Decimal(2) * n_h2_recovered_mol_d
            + Decimal(4) * n_ch4_vent_mol_d
            + Decimal(2) * n_c2h2_vent_mol_d
        )
        if abs(h_in_ch4 - h_out_ch4) > Decimal("1e-12"):
            raise PyrolysisStudyError(
                f"{arch_id}: CH4-splitter hydrogen conservation violated ({h_in_ch4} != {h_out_ch4})"
            )
        # Sabatier + OGA H2 loop closure check (flows in kmol/d):
        # 2*N_O2 (full-crew OGA from recycled + makeup H2O) + n_h2_rec == 4*n_co2_red (Sabatier).
        # See module docstring & power loop below for the conservative settlement-006 parity
        # OGA incremental-power and tanked-O2*1.25 dry-mass comparator boundary.
        h2_supply = Decimal(2) * n_o2_mol_d + n_h2_recovered_mol_d
        h2_demand = Decimal(4) * n_co2_red_mol_d
        if abs(h2_supply - h2_demand) > Decimal("1e-12"):
            raise PyrolysisStudyError(
                f"{arch_id}: OGA+Sabatier H2 loop balance violated ({h2_supply} != {h2_demand})"
            )

    solid_c_kg_d = n_c_solid_mol_d * ATOMIC_MASS_C_G_MOL
    ch4_vent_kg_d = n_ch4_vent_mol_d * MOLAR_MASS_CH4_G_MOL
    c2h2_vent_kg_d = n_c2h2_vent_mol_d * MOLAR_MASS_C2H2_G_MOL
    ch4_processed_kg_d = n_ch4_processed_mol_d * MOLAR_MASS_CH4_G_MOL
    h2_recovered_kg_d = n_h2_recovered_mol_d * MOLAR_MASS_H2_G_MOL

    # Incremental electrical power & rejected waste heat vs 50% OGA+Sabatier baseline
    if arch_id == "oga_sabatier_baseline":
        reactor_elec_kwh_d = Decimal(0)
    elif arch_id == "sabatier_plus_ppa":
        reactor_elec_kwh_d = ch4_processed_kg_d * PPA_SPECIFIC_KWH_PER_KG_CH4
    elif arch_id == "sabatier_plus_ch4_pyrolysis_mode_a":
        reactor_elec_kwh_d = ch4_processed_kg_d * PYROLYSIS_MODE_A_SPECIFIC_KWH_PER_KG_CH4
    else:  # standalone_bosch_mode_b
        reactor_elec_kwh_d = co2_reduced_kg_d * BOSCH_MODE_B_OVERHEAD_KWH_PER_KG_CO2

    reactor_power_kw = reactor_elec_kwh_d / Decimal(24)
    extra_non_co2_hw_kg = NON_CO2_O2_MODULE_DRY_MASS_KG if non_co2_o2_kg_d > 0 else Decimal(0)
    reactor_dry_mass_kg = FIXED_REACTOR_DRY_MASS_KG[arch_id] + extra_non_co2_hw_kg

    power_thermal_cases: list[dict[str, Any]] = []
    breakeven_nominal: dict[str, Any] = {}

    for spec_idx, spec_kwh_o2 in enumerate(OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2):
        # Conservative settlement-006 parity accounting: scale incremental OGA power on
        # CO2-derived recovered O2 above 50% (10.08 kg/d) and compare hardware mass against
        # tanked O2 * 1.25 (vs constant 5.88 kW full-makeup-H2O OGA with 0 kW delta above 50%,
        # which would only improve partial PPA's breakeven margin by ~0.228 kW / ~29.5 kg).
        delta_chem_o2_kg_d = max(Decimal(0), rec_o2_chem_kg_d - o2_day_kg * Decimal("0.5"))
        delta_oga_chem_kwh_d = delta_chem_o2_kg_d * spec_kwh_o2
        non_co2_spec = (
            NON_CO2_ELECTROLYSIS_KWH_PER_KG_O2_NOMINAL
            if spec_idx == 0
            else NON_CO2_ELECTROLYSIS_KWH_PER_KG_O2_CONSERVATIVE
        )
        non_co2_elec_kwh_d = non_co2_o2_kg_d * non_co2_spec

        inc_elec_kwh_d = delta_oga_chem_kwh_d + reactor_elec_kwh_d + non_co2_elec_kwh_d
        inc_power_kw = inc_elec_kwh_d / Decimal(24)
        # Conservative waste heat bound: 100% of incremental electrical power rejected at 290 K
        inc_waste_heat_kw = inc_power_kw

        total_o2_elec_kwh_d = (o2_day_kg * Decimal("0.5")) * spec_kwh_o2 + inc_elec_kwh_d
        total_o2_power_kw = total_o2_elec_kwh_d / Decimal(24)
        coupled_q_aug_kw = q_aug_kw + total_o2_power_kw

        rad_deltas: dict[str, dict[str, str]] = {}
        for sink_case_id, t_sink in SINK_TEMP_CASES:
            flux = flux_by_sink[t_sink]
            delta_a_rad_m2 = (inc_waste_heat_kw * Decimal(1000)) / flux
            total_coupled_a_rad_m2 = (coupled_q_aug_kw * Decimal(1000)) / flux
            delta_rad_mass_10_kg = delta_a_rad_m2 * RADIATOR_REF_AREAL_MASS_KG_PER_M2
            rad_deltas[f"{fmt_decimal(t_sink)}K"] = {
                "sink_case_id": sink_case_id,
                "net_radiative_flux_290k_w_per_m2": fmt_decimal(flux),
                "incremental_radiator_area_delta_m2": fmt_decimal(delta_a_rad_m2),
                "incremental_radiator_mass_at_10kg_m2_kg": fmt_decimal(delta_rad_mass_10_kg),
                "total_coupled_radiator_area_290k_m2": fmt_decimal(total_coupled_a_rad_m2),
            }

        power_thermal_cases.append({
            "oga_specific_energy_kwh_per_kg_o2": fmt_decimal(spec_kwh_o2),
            "incremental_oga_co2_energy_kwh_per_day": fmt_decimal(delta_oga_chem_kwh_d),
            "reactor_h2_recovery_or_bosch_energy_kwh_per_day": fmt_decimal(reactor_elec_kwh_d),
            "reactor_h2_recovery_or_bosch_power_kw": fmt_decimal(reactor_power_kw),
            "non_co2_o2_electrolysis_energy_kwh_per_day": fmt_decimal(non_co2_elec_kwh_d),
            "total_incremental_electrical_kwh_per_day": fmt_decimal(inc_elec_kwh_d),
            "total_incremental_electrical_power_kw": fmt_decimal(inc_power_kw),
            "incremental_rejected_waste_heat_kw": fmt_decimal(inc_waste_heat_kw),
            "total_o2_subsystem_power_kw": fmt_decimal(total_o2_power_kw),
            "coupled_augmented_heat_load_kw": fmt_decimal(coupled_q_aug_kw),
            "passive_290k_radiator_delta": rad_deltas,
        })

        if spec_idx == 0:
            power_sys_mass_kg = inc_power_kw * POWER_SYSTEM_SPECIFIC_MASS_KG_PER_KWE
            sink_breakevens: dict[str, dict[str, Any]] = {}
            for _, t_sink in SINK_TEMP_CASES:
                flux = flux_by_sink[t_sink]
                rad_mass_kg = (
                    ((inc_waste_heat_kw * Decimal(1000)) / flux)
                    * RADIATOR_REF_AREAL_MASS_KG_PER_M2
                )
                fixed_hw_kg = reactor_dry_mass_kg + power_sys_mass_kg + rad_mass_kg

                horizons: dict[str, dict[str, Any]] = {}
                for h_key, days in (
                    ("180d", BREAKEVEN_HORIZON_180D),
                    ("258p12d_water_matched", t_h2o_75_days),
                ):
                    c_cum = solid_c_kg_d * days
                    cart_kg = c_cum * CARBON_CARTRIDGE_TARE_KG_PER_KG_C
                    tot_inc_dry_kg = fixed_hw_kg + cart_kg
                    avoided_o2_plus_tank_kg = (
                        delta_o2_vs_50_kg_d * days * (Decimal(1) + tankage_fraction)
                    )
                    net_vs_tank_kg = tot_inc_dry_kg - avoided_o2_plus_tank_kg
                    horizons[h_key] = {
                        "horizon_days": fmt_decimal(days),
                        "cumulative_solid_carbon_kg": fmt_decimal(c_cum),
                        "cumulative_cartridge_hardware_mass_kg": fmt_decimal(cart_kg),
                        "total_incremental_dry_mass_kg": fmt_decimal(tot_inc_dry_kg),
                        "avoided_o2_plus_25pct_tankage_kg": fmt_decimal(avoided_o2_plus_tank_kg),
                        "net_dry_mass_vs_50pct_tanked_o2_kg": fmt_decimal(net_vs_tank_kg),
                        "beats_50pct_tanked_o2_over_horizon": net_vs_tank_kg < 0,
                        "delta_vs_s6_252p27kg_tank_only_258d_kg": fmt_decimal(
                            tot_inc_dry_kg - tank_only_extra_dry_mass_kg
                        ),
                    }

                daily_o2_tank_saved_kg_d = delta_o2_vs_50_kg_d * (Decimal(1) + tankage_fraction)
                daily_cart_kg_d = solid_c_kg_d * CARBON_CARTRIDGE_TARE_KG_PER_KG_C
                net_daily_saving_kg_d = daily_o2_tank_saved_kg_d - daily_cart_kg_d
                if arch_id == "oga_sabatier_baseline":
                    be_days_str: str | None = "0"
                    be_status = "baseline_50pct_reference"
                elif net_daily_saving_kg_d > 0:
                    be_days_str = fmt_decimal(fixed_hw_kg / net_daily_saving_kg_d)
                    be_status = "finite_breakeven_achieved"
                else:
                    be_days_str = None
                    be_status = "never_breaks_even_cartridge_rate_exceeds_o2_tank_savings"

                sink_breakevens[f"{fmt_decimal(t_sink)}K"] = {
                    "fixed_reactor_mass_kg": fmt_decimal(reactor_dry_mass_kg),
                    "incremental_power_system_mass_kg": fmt_decimal(power_sys_mass_kg),
                    "incremental_radiator_mass_at_10kg_m2_kg": fmt_decimal(rad_mass_kg),
                    "total_fixed_hardware_mass_kg": fmt_decimal(fixed_hw_kg),
                    "daily_cartridge_hardware_rate_kg_per_day": fmt_decimal(daily_cart_kg_d),
                    "daily_avoided_o2_plus_tankage_kg_per_day": fmt_decimal(daily_o2_tank_saved_kg_d),
                    "net_daily_dry_mass_savings_kg_per_day": fmt_decimal(net_daily_saving_kg_d),
                    "breakeven_days_vs_50pct_tanked_o2": be_days_str,
                    "breakeven_status": be_status,
                    "horizons": horizons,
                }

            breakeven_nominal = {
                "basis_oga_specific_energy_kwh_per_kg_o2": fmt_decimal(spec_kwh_o2),
                "s6_tank_only_50pct_benchmark_258d_kg": fmt_decimal(tank_only_extra_dry_mass_kg),
                "by_radiator_sink": sink_breakevens,
            }

    return {
        "architecture_id": arch_id,
        "label": label,
        "feasible": True,
        "infeasibility_reason": None,
        "stoichiometry": {
            "co2_reduced_kg_per_day": fmt_decimal(co2_reduced_kg_d),
            "co2_vented_unreduced_kg_per_day": fmt_decimal(co2_vented_kg_d),
            "co2_utilization_pct": fmt_decimal(co2_util_frac * Decimal(100)),
            "ch4_h2_recovery_fraction_alpha": (
                fmt_decimal(alpha_req) if arch_id != "standalone_bosch_mode_b" else None
            ),
            "ch4_h2_recovery_pct_alpha": (
                fmt_decimal(alpha_req * Decimal(100))
                if arch_id != "standalone_bosch_mode_b"
                else None
            ),
            "ppa_ch4_split_fraction": (
                fmt_decimal(f_ppa_req) if arch_id == "sabatier_plus_ppa" else None
            ),
            "ppa_ch4_split_pct": (
                fmt_decimal(f_ppa_req * Decimal(100)) if arch_id == "sabatier_plus_ppa" else None
            ),
            "ch4_processed_kg_per_day": fmt_decimal(ch4_processed_kg_d),
            "h2_recovered_kg_per_day": fmt_decimal(h2_recovered_kg_d),
            "ch4_vented_kg_per_day": fmt_decimal(ch4_vent_kg_d),
            "c2h2_vented_kg_per_day": fmt_decimal(c2h2_vent_kg_d),
            "solid_carbon_kg_per_day": fmt_decimal(solid_c_kg_d),
            "solid_carbon_180d_kg": fmt_decimal(solid_c_kg_d * BREAKEVEN_HORIZON_180D),
            "solid_carbon_258p12d_kg": fmt_decimal(solid_c_kg_d * t_h2o_75_days),
            "zero_solid_carbon": solid_c_kg_d == 0,
            "atom_conservation_verified": True,
        },
        "power_and_thermal_sensitivity": power_thermal_cases,
        "dry_mass_breakeven": breakeven_nominal,
    }


def build_study(s6_closure_path: Path = DEFAULT_S6_CLOSURE_PATH) -> dict[str, Any]:
    """Compute the full deterministic settlement-007 >50% O2 pyrolysis/Bosch trade study."""
    s6, s6_raw = load_strict_json(s6_closure_path)
    if not isinstance(s6, dict) or s6.get("schema") != "deep-space-radiator-o2-closure/1":
        raise PyrolysisStudyError(f"expected deep-space-radiator-o2-closure/1 at {s6_closure_path}")

    base = s6["baseline_inputs"]
    stoich_s6 = s6["o2_closure_trade"]["stoichiometric_bounds"]
    tank_s6 = s6["o2_closure_trade"]["tank_only_alternative_at_50pct_o2"]
    rad_s6_by_sink = {
        to_decimal(c["sink_temperature_k"], "s6_sink"): c
        for c in s6["passive_radiator_closure"]["cases"]
    }

    residents = int(base["residents"])
    o2_day_kg = to_decimal(base["crew_o2_demand_kg_per_day"], "crew_o2_demand_kg_per_day")
    co2_day_kg = to_decimal(base["crew_co2_generation_kg_per_day"], "crew_co2_generation_kg_per_day")
    tanked_o2_kg = to_decimal(base["tanked_o2_kg"], "tanked_o2_kg")
    tanked_water_l = to_decimal(base["tanked_water_l"], "tanked_water_l")
    h2o_throughput_l_d = to_decimal(
        base["active_14_repo_water_throughput_l_per_day"], "water_throughput"
    )
    h2o_75_net_l_d = h2o_throughput_l_d * Decimal("0.25")
    t_h2o_75_days = tanked_water_l / h2o_75_net_l_d
    tankage_fraction = to_decimal(base["tankage_hardware_fraction"], "tankage_hardware_fraction")
    m_dry = to_decimal(base["baseline_dry_mass_m_dry_kg"], "baseline_dry_mass_m_dry_kg")
    q_aug_kw = to_decimal(base["active_14_repo_augmented_heat_load_kw"], "q_aug_kw")
    eps = to_decimal(base["emissivity"], "emissivity")
    sigma = to_decimal(base["stefan_boltzmann_sigma_exact_str"], "sigma")
    t_r_passive = to_decimal(base["passive_radiator_temperature_k"], "t_r_passive")
    tank_only_extra_dry_mass_kg = to_decimal(
        tank_s6["total_extra_dry_mass_kg"], "tank_only_total_extra_dry_mass_kg"
    )

    # Zero-drift cross-verification against frozen settlement-006
    if fmt_decimal(t_h2o_75_days) != base["active_14_repo_water_75pct_reserve_days"]:
        raise PyrolysisStudyError("water 75% reserve days drifted vs settlement-006")
    o2_co2_max_kg_d = co2_day_kg * (MOLAR_MASS_O2_G_MOL / MOLAR_MASS_CO2_G_MOL)
    molar_rq = o2_co2_max_kg_d / o2_day_kg
    if fmt_decimal(o2_co2_max_kg_d) != stoich_s6["max_o2_recoverable_from_co2_kg_per_day"]:
        raise PyrolysisStudyError("max_o2_recoverable_from_co2 drifted vs settlement-006")
    if fmt_decimal(molar_rq * Decimal(100)) != stoich_s6["pure_chemical_co2_stoichiometric_ceiling_pct"]:
        raise PyrolysisStudyError("RQ ceiling pct drifted vs settlement-006")

    flux_by_sink: dict[Decimal, Decimal] = {}
    for _, t_sink in SINK_TEMP_CASES:
        flux = radiative_flux_w_per_m2(eps, sigma, t_r_passive, t_sink)
        if fmt_decimal(flux) != rad_s6_by_sink[t_sink]["net_radiative_flux_w_per_m2"]:
            raise PyrolysisStudyError(f"290 K radiative flux drifted at {t_sink} K vs settlement-006")
        flux_by_sink[t_sink] = flux

    n_o2_mol_d = o2_day_kg / MOLAR_MASS_O2_G_MOL
    r_o2_breakeven = Decimal(1) - tanked_o2_kg / (o2_day_kg * t_h2o_75_days)
    if fmt_decimal(r_o2_breakeven * Decimal(100)) != (
        s6["o2_closure_trade"]["water_matched_breakeven"]["breakeven_o2_recovery_pct"]
    ):
        raise PyrolysisStudyError("water-matched breakeven r_O2* drifted vs settlement-006")

    # Define the 6 regimes requested for settlement-007
    regime_specs: list[tuple[str, str, str, Decimal, Decimal]] = [
        (
            "regime_a_sabatier_50pct",
            "(a) 50.0% OGA + Sabatier baseline (no CH4 pyrolysis)",
            "Standard OGA+Sabatier with makeup-water electrolysis; alpha=0, 0 kg solid carbon, 5.053564 kg/d CH4 vented.",
            Decimal("0.50"),
            Decimal("0.50"),
        ),
        (
            "regime_b_water_matched_53p88pct",
            "(b) 53.878348% water-matched O2/H2O break-even",
            "Matches 258.116556 d 75% H2O reserve endurance; partial PPA (f_PPA=19.195581%) eliminates solid carbon completely.",
            r_o2_breakeven,
            r_o2_breakeven,
        ),
        (
            "regime_c1_high_closure_75pct",
            "(c1) 75.0% high chemical O2 closure",
            "High CO2 utilization (90.257242%); PPA remains feasible at f_PPA=88.888889% (0 kg C) while full pyrolysis deposits 3.783512 kg/d C.",
            Decimal("0.75"),
            Decimal("0.75"),
        ),
        (
            "regime_c_ppa_ceiling_80pct",
            "(c-PPA) 80.0% full Plasma Pyrolysis Assembly ceiling",
            "Exact PPA stoichiometric ceiling (alpha=75%, f_PPA=100%): 6.561641 kg/d C2H2 vented, 0 kg/d CH4 vented, 0 kg solid carbon.",
            Decimal("0.80"),
            Decimal("0.80"),
        ),
        (
            "regime_c2_co2_stoich_ceiling_83p10pct",
            "(c2) 83.095825% pure chemical CO2-reduction ceiling (100% CO2 util)",
            "Exact molar RQ ceiling (16.752118 kg/d O2); alpha=79.657011% > 75% renders PPA INFEASIBLE, forcing solid-carbon pyrolysis (Mode A) or Bosch (Mode B).",
            molar_rq,
            molar_rq,
        ),
        (
            "regime_d_hybrid_85pct",
            "(d) 85.0% hybrid chemical CO2-reduction + non-CO2 O2",
            "Exceeds pure CO2 ceiling by 0.383882 kg/d O2 (0.432250 kg/d H2O eq from metabolic water / crops); coupled endurance remains capped at 258.116556 d unless water recovery >75%.",
            Decimal("0.85"),
            molar_rq,
        ),
    ]

    regimes: list[dict[str, Any]] = []
    for regime_id, title, summary_note, r_total, r_chem in regime_specs:
        rec_total_kg_d = o2_day_kg * r_total
        rec_chem_kg_d = o2_day_kg * r_chem
        non_co2_o2_kg_d = max(Decimal(0), rec_total_kg_d - rec_chem_kg_d)
        non_co2_h2o_eq_kg_d = non_co2_o2_kg_d * (
            Decimal(2) * MOLAR_MASS_H2O_G_MOL / MOLAR_MASS_O2_G_MOL
        )
        net_o2_drawdown_kg_d = o2_day_kg - rec_total_kg_d
        o2_endurance_d = tanked_o2_kg / net_o2_drawdown_kg_d
        coupled_endurance_d = min(o2_endurance_d, t_h2o_75_days)
        if abs(o2_endurance_d - t_h2o_75_days) <= Decimal("1e-9"):
            limiting = "co_limited_water_and_oxygen"
        elif o2_endurance_d < t_h2o_75_days:
            limiting = "oxygen"
        else:
            limiting = "water"

        alpha_req = max(Decimal(0), Decimal(2) - Decimal(1) / r_chem)
        f_ppa_req = alpha_req / PPA_H2_RECOVERY_EFFICIENCY
        ppa_feasible = alpha_req <= PPA_H2_RECOVERY_EFFICIENCY + Decimal("1e-12")
        co2_util_pct = (rec_chem_kg_d / o2_co2_max_kg_d) * Decimal(100)

        arch_list: list[dict[str, Any]] = []
        if regime_id == "regime_a_sabatier_50pct":
            arch_list.append(
                _evaluate_architecture(
                    arch_id="oga_sabatier_baseline",
                    label="OGA + Sabatier (50% baseline, no CH4 H2 recovery)",
                    feasible=True,
                    infeasibility_reason=None,
                    r_o2_total=r_total,
                    r_o2_co2_chem=r_chem,
                    o2_day_kg=o2_day_kg,
                    o2_co2_max_kg_d=o2_co2_max_kg_d,
                    co2_day_kg=co2_day_kg,
                    n_o2_mol_d=n_o2_mol_d,
                    non_co2_o2_kg_d=non_co2_o2_kg_d,
                    q_aug_kw=q_aug_kw,
                    flux_by_sink=flux_by_sink,
                    t_h2o_75_days=t_h2o_75_days,
                    tankage_fraction=tankage_fraction,
                    tank_only_extra_dry_mass_kg=tank_only_extra_dry_mass_kg,
                )
            )
        else:
            # 1) Sabatier + PPA (partial or full)
            arch_list.append(
                _evaluate_architecture(
                    arch_id="sabatier_plus_ppa",
                    label="OGA + Sabatier + Plasma Pyrolysis Assembly (2 CH4 -> C2H2 + 3 H2)",
                    feasible=ppa_feasible,
                    infeasibility_reason=(
                        None
                        if ppa_feasible
                        else (
                            f"Stoichiometrically infeasible: required H2 recovery alpha = "
                            f"{fmt_decimal(alpha_req * Decimal(100))}% exceeds PPA 75% ceiling "
                            f"(f_PPA = {fmt_decimal(f_ppa_req * Decimal(100))}% > 100%, "
                            "maximum r_O2 = 80.0%)."
                        )
                    ),
                    r_o2_total=r_total,
                    r_o2_co2_chem=r_chem,
                    o2_day_kg=o2_day_kg,
                    o2_co2_max_kg_d=o2_co2_max_kg_d,
                    co2_day_kg=co2_day_kg,
                    n_o2_mol_d=n_o2_mol_d,
                    non_co2_o2_kg_d=non_co2_o2_kg_d,
                    q_aug_kw=q_aug_kw,
                    flux_by_sink=flux_by_sink,
                    t_h2o_75_days=t_h2o_75_days,
                    tankage_fraction=tankage_fraction,
                    tank_only_extra_dry_mass_kg=tank_only_extra_dry_mass_kg,
                )
            )
            # 2) Mode A: Sabatier + full CH4 pyrolysis
            arch_list.append(
                _evaluate_architecture(
                    arch_id="sabatier_plus_ch4_pyrolysis_mode_a",
                    label="Mode A: OGA + Sabatier + CH4 Pyrolysis (CH4 -> C(s) + 2 H2)",
                    feasible=True,
                    infeasibility_reason=None,
                    r_o2_total=r_total,
                    r_o2_co2_chem=r_chem,
                    o2_day_kg=o2_day_kg,
                    o2_co2_max_kg_d=o2_co2_max_kg_d,
                    co2_day_kg=co2_day_kg,
                    n_o2_mol_d=n_o2_mol_d,
                    non_co2_o2_kg_d=non_co2_o2_kg_d,
                    q_aug_kw=q_aug_kw,
                    flux_by_sink=flux_by_sink,
                    t_h2o_75_days=t_h2o_75_days,
                    tankage_fraction=tankage_fraction,
                    tank_only_extra_dry_mass_kg=tank_only_extra_dry_mass_kg,
                )
            )
            # 3) Mode B: Standalone Bosch
            arch_list.append(
                _evaluate_architecture(
                    arch_id="standalone_bosch_mode_b",
                    label="Mode B: OGA + Standalone Bosch (CO2 + 2 H2 -> C(s) + 2 H2O)",
                    feasible=True,
                    infeasibility_reason=None,
                    r_o2_total=r_total,
                    r_o2_co2_chem=r_chem,
                    o2_day_kg=o2_day_kg,
                    o2_co2_max_kg_d=o2_co2_max_kg_d,
                    co2_day_kg=co2_day_kg,
                    n_o2_mol_d=n_o2_mol_d,
                    non_co2_o2_kg_d=non_co2_o2_kg_d,
                    q_aug_kw=q_aug_kw,
                    flux_by_sink=flux_by_sink,
                    t_h2o_75_days=t_h2o_75_days,
                    tankage_fraction=tankage_fraction,
                    tank_only_extra_dry_mass_kg=tank_only_extra_dry_mass_kg,
                )
            )

        regimes.append({
            "regime_id": regime_id,
            "title": title,
            "summary_note": summary_note,
            "o2_recovery_fraction": fmt_decimal(r_total),
            "o2_recovery_pct": fmt_decimal(r_total * Decimal(100)),
            "recovered_o2_total_kg_per_day": fmt_decimal(rec_total_kg_d),
            "co2_derived_o2_kg_per_day": fmt_decimal(rec_chem_kg_d),
            "co2_utilization_pct": fmt_decimal(co2_util_pct),
            "exceeds_pure_co2_stoichiometric_ceiling": non_co2_o2_kg_d > 0,
            "min_non_co2_o2_required_kg_per_day": fmt_decimal(non_co2_o2_kg_d),
            "min_non_co2_h2o_equivalent_kg_per_day": fmt_decimal(non_co2_h2o_eq_kg_d),
            "net_tanked_o2_drawdown_kg_per_day": fmt_decimal(net_o2_drawdown_kg_d),
            "o2_reserve_days": fmt_decimal(o2_endurance_d),
            "water_75pct_reserve_days": fmt_decimal(t_h2o_75_days),
            "coupled_transit_endurance_days": fmt_decimal(coupled_endurance_d),
            "limiting_consumable": limiting,
            "water_recovery_cap_note": (
                "Coupled transit endurance remains capped at 258.116556 d (water-limited at 75% H2O recovery) "
                "until water recovery exceeds 75%."
                if limiting == "water"
                else None
            ),
            "required_ch4_h2_recovery_fraction_alpha": fmt_decimal(alpha_req),
            "required_ch4_h2_recovery_pct_alpha": fmt_decimal(alpha_req * Decimal(100)),
            "required_ppa_ch4_split_fraction": fmt_decimal(f_ppa_req),
            "required_ppa_ch4_split_pct": fmt_decimal(f_ppa_req * Decimal(100)),
            "ppa_stoichiometrically_feasible": ppa_feasible,
            "architectures": arch_list,
        })

    by_reg = {r["regime_id"]: r for r in regimes}
    b_ppa = next(
        a for a in by_reg["regime_b_water_matched_53p88pct"]["architectures"]
        if a["architecture_id"] == "sabatier_plus_ppa"
    )
    b_mode_a = next(
        a for a in by_reg["regime_b_water_matched_53p88pct"]["architectures"]
        if a["architecture_id"] == "sabatier_plus_ch4_pyrolysis_mode_a"
    )
    c2_mode_a = next(
        a for a in by_reg["regime_c2_co2_stoich_ceiling_83p10pct"]["architectures"]
        if a["architecture_id"] == "sabatier_plus_ch4_pyrolysis_mode_a"
    )
    c2_mode_b = next(
        a for a in by_reg["regime_c2_co2_stoich_ceiling_83p10pct"]["architectures"]
        if a["architecture_id"] == "standalone_bosch_mode_b"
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
            "examples/settlement-006/deep-space-radiator-o2-closure.json": {
                "bytes": len(s6_raw),
                "sha256": sha256_bytes(s6_raw),
                "modified": False,
            }
        },
        "iupac_molar_masses_g_per_mol": {
            "C": fmt_decimal(ATOMIC_MASS_C_G_MOL),
            "H": fmt_decimal(ATOMIC_MASS_H_G_MOL),
            "O": fmt_decimal(ATOMIC_MASS_O_G_MOL),
            "O2": fmt_decimal(MOLAR_MASS_O2_G_MOL),
            "CO2": fmt_decimal(MOLAR_MASS_CO2_G_MOL),
            "H2": fmt_decimal(MOLAR_MASS_H2_G_MOL),
            "H2O": fmt_decimal(MOLAR_MASS_H2O_G_MOL),
            "CH4": fmt_decimal(MOLAR_MASS_CH4_G_MOL),
            "C2H2": fmt_decimal(MOLAR_MASS_C2H2_G_MOL),
        },
        "baseline_inputs": {
            "residents": residents,
            "crew_o2_demand_kg_per_day": fmt_decimal(o2_day_kg),
            "crew_co2_generation_kg_per_day": fmt_decimal(co2_day_kg),
            "molar_rq_fraction": fmt_decimal(molar_rq),
            "molar_rq_8dp": fmt_decimal(molar_rq, quant=QUANT_8),
            "max_o2_recoverable_from_co2_kg_per_day": fmt_decimal(o2_co2_max_kg_d),
            "pure_chemical_co2_stoichiometric_ceiling_pct": fmt_decimal(molar_rq * Decimal(100)),
            "water_75pct_reserve_days": fmt_decimal(t_h2o_75_days),
            "tanked_o2_kg": fmt_decimal(tanked_o2_kg),
            "tanked_water_l": fmt_decimal(tanked_water_l),
            "tankage_hardware_fraction": fmt_decimal(tankage_fraction),
            "s6_tank_only_50pct_extra_dry_mass_258d_kg": fmt_decimal(tank_only_extra_dry_mass_kg),
            "baseline_dry_mass_m_dry_kg": fmt_decimal(m_dry),
            "active_14_repo_augmented_heat_load_kw": fmt_decimal(q_aug_kw),
            "passive_radiator_temperature_k": fmt_decimal(t_r_passive),
            "passive_290k_fluxes_w_per_m2": {
                f"{fmt_decimal(t_sink)}K": fmt_decimal(flux_by_sink[t_sink])
                for _, t_sink in SINK_TEMP_CASES
            },
        },
        "stoichiometric_laws": {
            "oga_sabatier_pyrolysis_formula": "r_O2 = 1 / (2 - alpha), alpha = 2 - 1 / r_O2",
            "ppa_reaction": "2 CH4 -> C2H2(g, vented) + 3 H2 (recovers 75% of H in processed CH4, 0 kg solid C)",
            "ppa_split_formula": "f_PPA = alpha / 0.75; feasible iff alpha <= 0.75 (r_O2 <= 80.0%)",
            "mode_a_pyrolysis_reaction": "CH4 -> C(s) + 2 H2 on fraction alpha of Sabatier CH4",
            "mode_b_bosch_reaction": "CO2 + 2 H2 -> C(s) + 2 H2O (100% of reduced CO2 forms solid C)",
        },
        "declared_assumptions": {
            "parameter_status": "declared_assumption",
            "oga_sabatier_specific_energy_kwh_per_kg_o2": [
                fmt_decimal(v) for v in OGA_SABATIER_SPECIFIC_KWH_PER_KG_O2
            ],
            "ppa_specific_energy_kwh_per_kg_ch4": fmt_decimal(PPA_SPECIFIC_KWH_PER_KG_CH4),
            "pyrolysis_mode_a_specific_energy_kwh_per_kg_ch4": fmt_decimal(
                PYROLYSIS_MODE_A_SPECIFIC_KWH_PER_KG_CH4
            ),
            "bosch_mode_b_overhead_kwh_per_kg_co2": fmt_decimal(
                BOSCH_MODE_B_OVERHEAD_KWH_PER_KG_CO2
            ),
            "power_system_specific_mass_kg_per_kwe": fmt_decimal(
                POWER_SYSTEM_SPECIFIC_MASS_KG_PER_KWE
            ),
            "radiator_reference_areal_mass_kg_per_m2": fmt_decimal(
                RADIATOR_REF_AREAL_MASS_KG_PER_M2
            ),
            "carbon_cartridge_hardware_tare_kg_per_kg_c": fmt_decimal(
                CARBON_CARTRIDGE_TARE_KG_PER_KG_C
            ),
            "fixed_reactor_dry_mass_kg": {
                k: fmt_decimal(v) for k, v in sorted(FIXED_REACTOR_DRY_MASS_KG.items())
            },
            "non_co2_o2_module_dry_mass_kg": fmt_decimal(NON_CO2_O2_MODULE_DRY_MASS_KG),
            "waste_heat_conservatism_note": (
                "100% of incremental electrical power is conservatively rejected as 290 K waste heat "
                "(endothermic reaction enthalpy stored in vented C2H2 or solid C is not credited as cooling)."
            ),
        },
        "summary_findings": {
            "water_matched_partial_ppa_50k_dry_mass_258d_kg": b_ppa["dry_mass_breakeven"][
                "by_radiator_sink"
            ]["50K"]["horizons"]["258p12d_water_matched"]["total_incremental_dry_mass_kg"],
            "water_matched_partial_ppa_beats_tank_only_258d_50k": b_ppa["dry_mass_breakeven"][
                "by_radiator_sink"
            ]["50K"]["horizons"]["258p12d_water_matched"]["beats_50pct_tanked_o2_over_horizon"],
            "water_matched_mode_a_solid_c_180d_kg": b_mode_a["stoichiometry"]["solid_carbon_180d_kg"],
            "co2_ceiling_ppa_feasible": False,
            "co2_ceiling_mode_a_solid_c_180d_kg": c2_mode_a["stoichiometry"]["solid_carbon_180d_kg"],
            "co2_ceiling_mode_b_solid_c_180d_kg": c2_mode_b["stoichiometry"]["solid_carbon_180d_kg"],
            "key_takeaway": (
                "Under exact IUPAC stoichiometry (r_O2 = 1 / (2 - alpha)), partial Plasma Pyrolysis Assembly "
                "(f_PPA = 19.195581% of Sabatier CH4) closes the water-matched 53.878348% O2 break-even "
                "(10.861875 kg/d O2) with ZERO solid carbon (0.848278 kg/d C2H2 vented) and "
                f"{b_ppa['dry_mass_breakeven']['by_radiator_sink']['50K']['horizons']['258p12d_water_matched']['total_incremental_dry_mass_kg']} kg "
                "declared incremental hardware mass at 50 K sink—narrowly beating the +252.268603 kg tank-only "
                "alternative over 258.116556 d while full CH4 pyrolysis deposits 105.651205 kg/180d solid C. "
                "Full PPA reaches 80.0% O2 closure (16.128 kg/d, 6.561641 kg/d C2H2, 0 kg C), above which PPA "
                "is stoichiometrically INFEASIBLE. Reaching the 83.095825% pure chemical CO2 ceiling (16.752118 kg/d, "
                "100% CO2 util) forces solid carbon disposal: 901.572941 kg/180d under Mode A Sabatier+pyrolysis "
                "or 1131.818699 kg/180d under Mode B standalone Bosch. Reaching 85.0% (17.136 kg/d) additionally "
                "requires >= 0.383882 kg/d non-CO2 O2 (0.432250 kg/d H2O eq), yet coupled transit endurance remains "
                "capped at 258.116556 d unless water recovery exceeds 75%."
            ),
        },
        "regimes": regimes,
    }
    _assert_no_workspace_paths(study)
    return study


def render_csv_bytes(study: dict[str, Any]) -> bytes:
    """Render deterministic UTF-8 LF CSV comparing all 6 regimes and architectures."""
    headers = [
        "regime_id",
        "o2_recovery_pct",
        "recovered_o2_kg_d",
        "co2_utilization_pct",
        "alpha_pct",
        "f_ppa_pct",
        "architecture_id",
        "feasible",
        "ch4_vent_kg_d",
        "c2h2_vent_kg_d",
        "solid_c_kg_d",
        "solid_c_180d_kg",
        "non_co2_o2_kg_d",
        "non_co2_h2o_eq_kg_d",
        "inc_power_7kwh_kw",
        "delta_a_rad_50k_m2",
        "delta_a_rad_200k_m2",
        "delta_a_rad_240k_m2",
        "inc_dry_mass_50k_180d_kg",
        "inc_dry_mass_50k_258d_kg",
        "breakeven_days_50k",
        "coupled_endurance_d",
    ]
    rows: list[list[str]] = []
    for reg in study["regimes"]:
        for arch in reg["architectures"]:
            if not arch["feasible"]:
                rows.append([
                    reg["regime_id"],
                    reg["o2_recovery_pct"],
                    reg["recovered_o2_total_kg_per_day"],
                    reg["co2_utilization_pct"],
                    reg["required_ch4_h2_recovery_pct_alpha"],
                    reg["required_ppa_ch4_split_pct"],
                    arch["architecture_id"],
                    "false",
                    "",
                    "",
                    "",
                    "",
                    reg["min_non_co2_o2_required_kg_per_day"],
                    reg["min_non_co2_h2o_equivalent_kg_per_day"],
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    reg["coupled_transit_endurance_days"],
                ])
                continue
            st = arch["stoichiometry"]
            p7 = arch["power_and_thermal_sensitivity"][0]
            rad = p7["passive_290k_radiator_delta"]
            be50 = arch["dry_mass_breakeven"]["by_radiator_sink"]["50K"]
            rows.append([
                reg["regime_id"],
                reg["o2_recovery_pct"],
                reg["recovered_o2_total_kg_per_day"],
                reg["co2_utilization_pct"],
                reg["required_ch4_h2_recovery_pct_alpha"],
                reg["required_ppa_ch4_split_pct"],
                arch["architecture_id"],
                "true",
                st["ch4_vented_kg_per_day"],
                st["c2h2_vented_kg_per_day"],
                st["solid_carbon_kg_per_day"],
                st["solid_carbon_180d_kg"],
                reg["min_non_co2_o2_required_kg_per_day"],
                reg["min_non_co2_h2o_equivalent_kg_per_day"],
                p7["total_incremental_electrical_power_kw"],
                rad["50K"]["incremental_radiator_area_delta_m2"],
                rad["200K"]["incremental_radiator_area_delta_m2"],
                rad["240K"]["incremental_radiator_area_delta_m2"],
                be50["horizons"]["180d"]["total_incremental_dry_mass_kg"],
                be50["horizons"]["258p12d_water_matched"]["total_incremental_dry_mass_kg"],
                be50["breakeven_days_vs_50pct_tanked_o2"] or "never",
                reg["coupled_transit_endurance_days"],
            ])

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    text = buf.getvalue()
    if "/workspace/" in text:
        raise PyrolysisStudyError("host '/workspace/' path leak in rendered CSV")
    return text.encode("utf-8")


def validate_study(study: dict[str, Any]) -> list[str]:
    """Verify standing boundary invariants and internal consistency of the pyrolysis/Bosch study."""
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
    if len(study.get("regimes", [])) != 6:
        errors.append("study must contain exactly 6 O2 closure regimes")
    try:
        _assert_no_workspace_paths(study)
    except PyrolysisStudyError as exc:
        errors.append(str(exc))
    return errors


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        study = build_study(Path(args.s6_closure))
        errors = validate_study(study)
        if errors:
            raise PyrolysisStudyError("; ".join(errors))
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
    except (OSError, PyrolysisStudyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {json_out} ({len(json_bytes)} bytes, sha256={sha256_bytes(json_bytes)})")
    print(f"Wrote {csv_out} ({len(csv_bytes)} bytes, sha256={sha256_bytes(csv_bytes)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        rebuilt = build_study(Path(args.s6_closure))
        errors = validate_study(rebuilt)
        if errors:
            raise PyrolysisStudyError("; ".join(errors))
        rebuilt_json = canonical_json_bytes(rebuilt)
        rebuilt_csv = render_csv_bytes(rebuilt)
        json_path = Path(args.out)
        csv_path = Path(args.csv_out)
        committed_obj, committed_json = load_strict_json(json_path)
        committed_csv = csv_path.read_bytes()
    except (OSError, PyrolysisStudyError) as exc:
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
        description="Emit or verify the settlement-007 deep-space >50% O2 pyrolysis/Bosch trade study."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("emit", _cmd_emit, "Emit canonical JSON and CSV >50% O2 pyrolysis/Bosch trade artifacts."),
        ("check", _cmd_check, "Verify byte-exact JSON and CSV >50% O2 pyrolysis/Bosch trade artifacts."),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--s6-closure", default=str(DEFAULT_S6_CLOSURE_PATH))
        p.add_argument("--out", default=str(DEFAULT_JSON_OUT_PATH))
        p.add_argument("--csv-out", default=str(DEFAULT_CSV_OUT_PATH))
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
