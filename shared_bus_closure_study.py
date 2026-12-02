#!/usr/bin/env python3
"""Synthetic 6-habitat + satellite shared-bus electrical closure study for settlement-006.

Pure-stdlib, exact ``Decimal`` study decomposing the 14-repo active adjusted
electrical deficits from ``examples/settlement-005/allocation/allocation.json``
and ``examples/settlement-002/balance/multisite-balance.json`` across all 6
enclosed habitats (``earth-subsurface`` / ``earth-bunker``,
``moon-subsurface`` / ``lunar-lava-tube``, ``mars-subsurface`` /
``mars-regolith-bunker``, ``earth-underwater`` / ``underwater-habitat``,
``orbital-station``, ``sky-island``) plus ``satellite-platform``.

Emits three deterministic UTF-8 LF artifacts:
- ``examples/settlement-006/habitat-bus-closure-study.json``
- ``examples/settlement-006/habitat-bus-closure-study.csv``
- ``examples/settlement-006/habitat-bus-closure-womb-input.json``
  (strictly conforming to ``synthetic-habitat-support-interface-input/1`` for
  direct Phase 2 consumption by ``artificial-womb-models``).

AI-assisted personal hobby and learning prototype (agent-run analysis; owner
review pending). ``building_gates_status="BG-001..015 UNRESOLVED"``,
``sustainability="not_assessed"``, ``habitability_assessed=false``,
``physical_flight_ready=false``, and ``synthetic_illustrative_only=true``.
No construction, habitation, life-support, electrical, nuclear, agronomic, or
clinical readiness is claimed.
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
import re
import sys
from typing import Any

SCHEMA = "habitat-bus-closure-study/1"
SCENARIO_ID = "settlement-006"
WOMB_INPUT_SCHEMA = "synthetic-habitat-support-interface-input/1"
WOMB_SOURCE_SCHEMA = "synthetic-habitat-site-comparison/1"
WOMB_SCENARIO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,96}$")

QUANT_6 = Decimal("0.000001")
WOMB_HORIZON_DAYS = 30
WOMB_HORIZON_HOURS = WOMB_HORIZON_DAYS * 24

# Enclosed CEA 1.0x reference electrical decomposition (784.6 kWh/d indoor loads
# from rural-florida-agriculture settlement-002 baseline):
#   360.0 kWh/d CEA dehumidification + 183.6 kWh/d CEA LEDs + 241.0 kWh/d other
#   indoor CEA (pumps, controls, packhouse cold room, airflow) = 784.6 kWh/d.
CEA_INDOOR_TOTAL_1X_KWH_D = Decimal("784.6")
CEA_DEHUMIDIFICATION_1X_KWH_D = Decimal("360")
CEA_LEDS_1X_KWH_D = Decimal("183.6")
CEA_OTHER_INDOOR_1X_KWH_D = CEA_INDOOR_TOTAL_1X_KWH_D - CEA_DEHUMIDIFICATION_1X_KWH_D - CEA_LEDS_1X_KWH_D

# LED horticultural efficacy sweep (declared synthetic assumptions):
# Baseline 2.4 umol/J -> target 3.0 / 3.5 / 4.0 umol/J
LED_BASELINE_EFFICACY_UMOL_PER_J = Decimal("2.4")
LED_TARGET_EFFICACIES_UMOL_PER_J: tuple[Decimal, ...] = (
    Decimal("3.0"),
    Decimal("3.5"),
    Decimal("4.0"),
)

# Illustrative battery storage sizing parameters (declared synthetic assumptions)
STORAGE_USABLE_DOD = Decimal("0.80")
STORAGE_DISCHARGE_EFFICIENCY = Decimal("0.90")
STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG = Decimal("0.200")  # 200 Wh/kg pack-level Li-ion

# Site metadata: (site_id, habitat_archetype, is_enclosed_habitat, cea_scale,
#                 dark_period_hours, dark_period_label, primary_generation_architecture,
#                 generation_trade_note)
SITE_SPECS: tuple[tuple[str, str, bool, Decimal, Decimal, str, str, str], ...] = (
    (
        "earth-subsurface",
        "earth-bunker",
        True,
        Decimal("1.0"),
        Decimal("24"),
        "24h_terrestrial_grid_or_weather_outage_buffer",
        "terrestrial_grid_geothermal_or_microreactor_plus_24h_battery",
        "Terrestrial subsurface site can close 37.94 kWe incremental (+8% thermal) via grid tie, "
        "geothermal/micro-CHP, or hybrid PV + 24h storage without space-launch mass constraints.",
    ),
    (
        "moon-subsurface",
        "lunar-lava-tube",
        True,
        Decimal("1.0"),
        Decimal("354"),
        "354h_lunar_night_dark_period",
        "continuous_surface_fission_36_to_38kwe_class_vs_pv_battery",
        "354h lunar night requires ~15.1 MWh usable (~21.0 MWh nameplate, ~105 t Li-ion) for PV+battery "
        "closure; continuous ~36-38 kWe incremental (~42.7 kWe gross, FSP-class) fission strongly dominates.",
    ),
    (
        "mars-subsurface",
        "mars-regolith-bunker",
        True,
        Decimal("1.0"),
        Decimal("192"),
        "192h_martian_dust_storm_dark_period",
        "continuous_surface_fission_36_to_38kwe_class_vs_pv_battery",
        "192h dust-storm blackout requires ~8.19 MWh usable (~11.4 MWh nameplate, ~56.9 t Li-ion) plus "
        "dust-derated PV; continuous ~36-38 kWe incremental (~42.7 kWe gross) fission strongly dominates.",
    ),
    (
        "earth-underwater",
        "underwater-habitat",
        True,
        Decimal("0.5"),
        Decimal("48"),
        "48h_surface_umbilical_storm_interruption",
        "subsea_surface_umbilical_cable_plus_48h_backup_battery",
        "Surface umbilical cable closes 21.96 kWe incremental (+8% thermal) directly, paired with "
        "~1.32 MWh usable (~1.83 MWh nameplate) subsea battery buffer for 48h storm umbilical disconnects.",
    ),
    (
        "orbital-station",
        "orbital-station",
        True,
        Decimal("0.25"),
        Decimal("0.6"),
        "0p6h_36min_leo_eclipse_window",
        "leo_solar_array_expansion_plus_eclipse_battery",
        "Short 0.6h LEO eclipse requires only ~8.40 kWh usable (~11.7 kWh nameplate, ~58 kg) battery; "
        "expanded solar wings (~23.3 kWe sunlit average at 60% insolation) close the 9.66 kWe incremental bus.",
    ),
    (
        "sky-island",
        "sky-island",
        True,
        Decimal("0.25"),
        Decimal("24"),
        "24h_high_altitude_wind_lull_and_night",
        "high_altitude_wind_pv_hybrid_plus_24h_lull_storage",
        "High-altitude wind + PV hybrid closes 10.70 kWe incremental (+8% thermal) with ~316.7 kWh usable "
        "(~439.9 kWh nameplate) storage to ride through a 24h wind lull.",
    ),
    (
        "satellite-platform",
        "satellite-platform",
        False,
        Decimal("0.0"),
        Decimal("8"),
        "8h_fixture_synthetic_eclipse_window",
        "orbital_solar_array_trim_plus_eclipse_battery",
        "Uncrewed satellite platform has 0 CEA load; a small 0.43 kWe incremental (+8% thermal) solar "
        "array trim and ~18.1 kWh usable (~25.1 kWh nameplate) battery closes the 8h fixture eclipse window.",
    ),
)

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_S5_ALLOCATION_PATH = REPO_ROOT / "examples" / "settlement-005" / "allocation" / "allocation.json"
DEFAULT_S2_BALANCE_PATH = REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
DEFAULT_SHARED_BUS_PATH = REPO_ROOT / "examples" / "shared-bus-profiles.json"
DEFAULT_JSON_OUT_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
DEFAULT_CSV_OUT_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.csv"
DEFAULT_WOMB_OUT_PATH = REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-womb-input.json"

GENERATED_BY = (
    "python3 -B shared_bus_closure_study.py emit "
    "--out examples/settlement-006/habitat-bus-closure-study.json "
    "--csv-out examples/settlement-006/habitat-bus-closure-study.csv "
    "--womb-out examples/settlement-006/habitat-bus-closure-womb-input.json"
)
DISCLAIMER = (
    "AI-assisted personal hobby and learning shared-bus electrical closure study "
    "(settlement-006; agent-run analysis; owner review pending). Built programmatically "
    "from frozen examples/settlement-005/allocation/allocation.json, frozen "
    "examples/settlement-002/balance/multisite-balance.json, and "
    "examples/shared-bus-profiles.json without modifying any upstream artifact. "
    "All CEA dehumidification/LED splits, LED efficacy targets, +8% thermal-rejection "
    "coupling factors, fission/PV/umbilical sizing estimates, dark-period battery masses, "
    "and dimensionless womb support-interface exports are synthetic and illustrative. "
    "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed, "
    "habitability_assessed remains false, and physical_flight_ready remains false. "
    "No construction, habitation, life-support, electrical, nuclear, agronomic, or "
    "clinical readiness is claimed."
)


class SharedBusClosureError(ValueError):
    """Raised when shared-bus closure study inputs or outputs fail validation."""


def fmt_decimal(value: Decimal) -> str:
    """Format a finite Decimal to <=6 dp with ROUND_HALF_EVEN and no scientific notation."""
    if not value.is_finite():
        raise SharedBusClosureError(f"non-finite Decimal: {value!r}")
    q = value.quantize(QUANT_6, rounding=ROUND_HALF_EVEN)
    if q == 0:
        return "0"
    text = format(q, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def dec_to_float6(value: Decimal) -> float:
    """Convert a Decimal quantized to 6 dp to a finite JSON float."""
    q = value.quantize(QUANT_6, rounding=ROUND_HALF_EVEN)
    return 0.0 if q == 0 else float(q)


def to_decimal(value: Any, label: str) -> Decimal:
    if isinstance(value, bool):
        raise SharedBusClosureError(f"{label} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise SharedBusClosureError(f"{label} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str) and value.strip():
        try:
            dec = Decimal(value.strip())
        except InvalidOperation as exc:
            raise SharedBusClosureError(f"{label} invalid decimal: {value!r}") from exc
    else:
        raise SharedBusClosureError(f"{label} must be numeric, got {value!r}")
    if not dec.is_finite():
        raise SharedBusClosureError(f"{label} must be finite")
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
            raise SharedBusClosureError(f"duplicate JSON key: {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str) -> Any:
    raise SharedBusClosureError(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SharedBusClosureError(f"invalid JSON at {path}: {exc}") from exc
    return parsed, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise SharedBusClosureError(f"refusing to write through symlink: {path}")


def _assert_no_workspace_paths(obj: Any, prefix: str = "root") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise SharedBusClosureError(f"host '/workspace/' path leak at {prefix}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ("/workspace/" in k or k.strip() == "/workspace"):
                raise SharedBusClosureError(f"host '/workspace/' path leak in key {prefix}.{k}")
            _assert_no_workspace_paths(v, f"{prefix}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_workspace_paths(item, f"{prefix}[{idx}]")


def _clamp_unit_dec(val: Decimal) -> Decimal:
    return max(Decimal(0), min(Decimal(1), val))


def build_study_and_womb_input(
    s5_allocation_path: Path = DEFAULT_S5_ALLOCATION_PATH,
    s2_balance_path: Path = DEFAULT_S2_BALANCE_PATH,
    shared_bus_path: Path = DEFAULT_SHARED_BUS_PATH,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build both the 6-habitat+satellite bus closure study and its womb support-interface input."""
    alloc, alloc_raw = load_strict_json(s5_allocation_path)
    bal, bal_raw = load_strict_json(s2_balance_path)
    sbus, sbus_raw = load_strict_json(shared_bus_path)

    if not isinstance(alloc, dict) or alloc.get("schema") != "settlement-operations-allocation/3":
        raise SharedBusClosureError(
            f"expected settlement-operations-allocation/3 at {s5_allocation_path}"
        )
    if not isinstance(bal, dict) or bal.get("schema") != "settlement-multisite-balance/2":
        raise SharedBusClosureError(
            f"expected settlement-multisite-balance/2 at {s2_balance_path}"
        )
    if not isinstance(sbus, dict) or sbus.get("schema") != "synthetic-shared-electricity-bus-profiles/1":
        raise SharedBusClosureError(
            f"expected synthetic-shared-electricity-bus-profiles/1 at {shared_bus_path}"
        )

    thermal_k = to_decimal(
        sbus["settings"]["thermal_kwh_per_rejected_kwh"], "thermal_kwh_per_rejected_kwh"
    )
    if thermal_k <= 0 or thermal_k >= 1:
        raise SharedBusClosureError(f"thermal_kwh_per_rejected_kwh must be in (0, 1), got {thermal_k}")

    overlay_by_site = {
        s["site_id"]: s for s in alloc["energy_and_thermal_overlay"]["sites"]
    }
    retired_repos = {r["repo"] for r in alloc["retired_repos"]}

    site_rows: list[dict[str, Any]] = []
    womb_sites: list[dict[str, Any]] = []

    for (
        site_id,
        archetype,
        is_enclosed,
        cea_scale,
        dark_hours,
        dark_label,
        gen_arch,
        gen_note,
    ) in SITE_SPECS:
        ov_elec = overlay_by_site[site_id]["settlement_002_electrical"]
        supply = to_decimal(ov_elec["supply_kwh_per_day"], f"{site_id}.supply")
        frozen_dem = to_decimal(ov_elec["frozen_demand_kwh_per_day"], f"{site_id}.frozen_demand")
        pruned_dem = to_decimal(ov_elec["pruned_retired_demand_kwh_per_day"], f"{site_id}.pruned_demand")
        active_dem = to_decimal(
            ov_elec["active_14_repo_adjusted_demand_kwh_per_day"], f"{site_id}.active_demand"
        )
        active_net = to_decimal(
            ov_elec["active_14_repo_adjusted_net_kwh_per_day"], f"{site_id}.active_net"
        )
        uncoupled_deficit = active_dem - supply
        if fmt_decimal(-uncoupled_deficit) != fmt_decimal(active_net):
            raise SharedBusClosureError(f"{site_id}: active_net mismatch vs supply - active_demand")

        # Programmatic active-repo electrical reconciliation from settlement-002 balance
        s2_elec = bal["sites"][site_id]["resources"]["electricity_kwh_per_day"]
        repo_demands: dict[str, Decimal] = {}
        for contrib in s2_elec["contributors"]:
            if contrib["direction"] != "demand" or contrib["value"] is None:
                continue
            rname = contrib["repo"]
            if rname in retired_repos:
                continue
            repo_demands[rname] = to_decimal(contrib["value"], f"{site_id}.{rname}")

        reconciled_sum = sum(repo_demands.values(), Decimal(0))
        if abs(reconciled_sum - active_dem) > Decimal("0.000002"):
            raise SharedBusClosureError(
                f"{site_id}: reconciled active repo demand {reconciled_sum} != {active_dem}"
            )

        hab_base = repo_demands.get("habitat-resource-sandbox", Decimal(0))
        farm_total = repo_demands.get("rural-florida-agriculture", Decimal(0))
        other_active = active_dem - hab_base - farm_total

        # Decompose CEA farm load into dehumidification (360@1x), LEDs (183.6@1x), other indoor (241@1x),
        # and farm machinery / indoor humanoid residual (exact zero-drift identity).
        cea_dehum = CEA_DEHUMIDIFICATION_1X_KWH_D * cea_scale
        cea_leds = CEA_LEDS_1X_KWH_D * cea_scale
        cea_other_indoor = CEA_OTHER_INDOOR_1X_KWH_D * cea_scale
        cea_machinery_residual = farm_total - (cea_dehum + cea_leds + cea_other_indoor)
        if cea_machinery_residual < 0:
            raise SharedBusClosureError(
                f"{site_id}: negative CEA residual {cea_machinery_residual}"
            )

        # +8% thermal-rejection electrical coupling (0.08 kWh/kWh from shared-bus-profiles.json)
        thermal_overhead_first_order = active_dem * thermal_k
        coupled_demand = active_dem + thermal_overhead_first_order
        coupled_net = supply - coupled_demand
        coupled_deficit = coupled_demand - supply

        # Converged self-heating sensitivity: E_conv = E / (1 - k)
        converged_demand = active_dem / (Decimal(1) - thermal_k)
        converged_deficit = converged_demand - supply

        # LED efficacy levers (2.4 -> 3.0 / 3.5 / 4.0 umol/J)
        led_levers: list[dict[str, Any]] = []
        led_4p0_coupled_savings = Decimal(0)
        for target_eff in LED_TARGET_EFFICACIES_UMOL_PER_J:
            red_frac = Decimal(1) - (LED_BASELINE_EFFICACY_UMOL_PER_J / target_eff)
            saved_direct = cea_leds * red_frac
            saved_with_thermal = saved_direct * (Decimal(1) + thermal_k)
            post_uncoupled_def = uncoupled_deficit - saved_direct
            post_coupled_def = coupled_deficit - saved_with_thermal
            pct_uncoupled_closed = (
                (saved_direct / uncoupled_deficit) * Decimal(100)
                if uncoupled_deficit > 0
                else Decimal(0)
            )
            pct_coupled_closed = (
                (saved_with_thermal / coupled_deficit) * Decimal(100)
                if coupled_deficit > 0
                else Decimal(0)
            )
            if target_eff == Decimal("4.0"):
                led_4p0_coupled_savings = saved_with_thermal
            led_levers.append({
                "target_efficacy_umol_per_j": fmt_decimal(target_eff),
                "led_power_reduction_pct": fmt_decimal(red_frac * Decimal(100)),
                "direct_electrical_savings_kwh_per_day": fmt_decimal(saved_direct),
                "thermal_coupled_savings_kwh_per_day": fmt_decimal(saved_with_thermal),
                "remaining_uncoupled_deficit_kwh_per_day": fmt_decimal(post_uncoupled_def),
                "remaining_coupled_deficit_kwh_per_day": fmt_decimal(post_coupled_def),
                "uncoupled_deficit_closed_pct": fmt_decimal(pct_uncoupled_closed),
                "coupled_deficit_closed_pct": fmt_decimal(pct_coupled_closed),
            })

        # Continuous generation sizing (kWe) and dark-period battery storage sizing
        uncoupled_inc_kwe = uncoupled_deficit / Decimal(24)
        coupled_inc_kwe = coupled_deficit / Decimal(24)
        coupled_total_kwe = coupled_demand / Decimal(24)
        post_led_4p0_coupled_def = coupled_deficit - led_4p0_coupled_savings
        post_led_4p0_inc_kwe = post_led_4p0_coupled_def / Decimal(24)
        post_led_4p0_total_kwe = (coupled_demand - led_4p0_coupled_savings) / Decimal(24)
        converged_inc_kwe = converged_deficit / Decimal(24)

        dark_usable_kwh = coupled_total_kwe * dark_hours
        dark_nameplate_kwh = dark_usable_kwh / (STORAGE_USABLE_DOD * STORAGE_DISCHARGE_EFFICIENCY)
        dark_pack_mass_kg = dark_nameplate_kwh / STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG

        site_rows.append({
            "site_id": site_id,
            "habitat_archetype": archetype,
            "is_enclosed_habitat": is_enclosed,
            "cea_scale_factor": fmt_decimal(cea_scale),
            "baseline_electrical_kwh_per_day": {
                "supply": fmt_decimal(supply),
                "frozen_settlement_002_demand": fmt_decimal(frozen_dem),
                "pruned_retired_demand": fmt_decimal(pruned_dem),
                "active_14_repo_adjusted_demand": fmt_decimal(active_dem),
                "active_14_repo_adjusted_net": fmt_decimal(active_net),
                "uncoupled_deficit": fmt_decimal(uncoupled_deficit),
            },
            "demand_decomposition_kwh_per_day": {
                "cea_dehumidification": fmt_decimal(cea_dehum),
                "cea_dehumidification_share_of_demand_pct": fmt_decimal(
                    (cea_dehum / active_dem) * Decimal(100)
                ),
                "cea_dehumidification_share_of_deficit_pct": fmt_decimal(
                    (cea_dehum / uncoupled_deficit) * Decimal(100)
                ),
                "cea_leds": fmt_decimal(cea_leds),
                "cea_leds_share_of_demand_pct": fmt_decimal(
                    (cea_leds / active_dem) * Decimal(100)
                ),
                "cea_leds_share_of_deficit_pct": fmt_decimal(
                    (cea_leds / uncoupled_deficit) * Decimal(100)
                ),
                "cea_other_indoor_pumps_controls_coldroom": fmt_decimal(cea_other_indoor),
                "cea_machinery_or_indoor_humanoid_residual": fmt_decimal(cea_machinery_residual),
                "cea_total_farm_repo": fmt_decimal(farm_total),
                "habitat_base_life_support": fmt_decimal(hab_base),
                "other_active_repos_subtotal": fmt_decimal(other_active),
                "active_repo_breakdown": {
                    k: fmt_decimal(v) for k, v in sorted(repo_demands.items())
                },
            },
            "thermal_rejection_coupling": {
                "coupling_kwh_per_rejected_kwh": fmt_decimal(thermal_k),
                "first_order_thermal_overhead_kwh_per_day": fmt_decimal(thermal_overhead_first_order),
                "coupled_total_demand_kwh_per_day": fmt_decimal(coupled_demand),
                "coupled_net_kwh_per_day": fmt_decimal(coupled_net),
                "coupled_deficit_kwh_per_day": fmt_decimal(coupled_deficit),
                "converged_fixed_point_demand_kwh_per_day": fmt_decimal(converged_demand),
                "converged_fixed_point_deficit_kwh_per_day": fmt_decimal(converged_deficit),
            },
            "led_efficacy_levers": led_levers,
            "generation_and_storage_sizing": {
                "primary_generation_architecture": gen_arch,
                "generation_trade_note": gen_note,
                "uncoupled_incremental_continuous_kwe": fmt_decimal(uncoupled_inc_kwe),
                "coupled_incremental_continuous_kwe": fmt_decimal(coupled_inc_kwe),
                "coupled_total_continuous_kwe": fmt_decimal(coupled_total_kwe),
                "post_led_4p0_incremental_continuous_kwe": fmt_decimal(post_led_4p0_inc_kwe),
                "post_led_4p0_total_continuous_kwe": fmt_decimal(post_led_4p0_total_kwe),
                "converged_thermal_incremental_continuous_kwe": fmt_decimal(converged_inc_kwe),
                "dark_period_label": dark_label,
                "dark_period_hours": fmt_decimal(dark_hours),
                "dark_period_usable_storage_kwh": fmt_decimal(dark_usable_kwh),
                "dark_period_nameplate_storage_kwh": fmt_decimal(dark_nameplate_kwh),
                "dark_period_li_ion_pack_mass_kg": fmt_decimal(dark_pack_mass_kg),
            },
        })

        # Build synthetic-habitat-support-interface-input/1 entries for artificial-womb-models
        # 1) Unmitigated baseline deficit
        base_sf = _clamp_unit_dec(supply / coupled_demand)
        base_sr = _clamp_unit_dec(coupled_deficit / coupled_demand)
        base_atmo_cross = supply < hab_base
        womb_sites.append(
            _make_womb_site_entry(
                scenario=f"{site_id}_baseline_unmitigated",
                service_fraction=base_sf,
                shortfall_ratio=base_sr,
                reserve_crossing=True,
                atmosphere_crossing=base_atmo_cross,
                thermal_crossing=True,
                maintenance_crossing=False,
                unmet_energy_30d_kwh=coupled_deficit * Decimal(WOMB_HORIZON_DAYS),
            )
        )
        # 2) LED-only (4.0 umol/J) intermediate case for the 6 enclosed habitats
        if is_enclosed:
            led_demand = coupled_demand - led_4p0_coupled_savings
            led_def = max(Decimal(0), led_demand - supply)
            led_sf = _clamp_unit_dec(supply / led_demand)
            led_sr = _clamp_unit_dec(led_def / led_demand)
            womb_sites.append(
                _make_womb_site_entry(
                    scenario=f"{site_id}_led_only_4p0",
                    service_fraction=led_sf,
                    shortfall_ratio=led_sr,
                    reserve_crossing=led_def > 0,
                    atmosphere_crossing=base_atmo_cross,
                    thermal_crossing=led_def > 0,
                    maintenance_crossing=False,
                    unmet_energy_30d_kwh=led_def * Decimal(WOMB_HORIZON_DAYS),
                )
            )
        # 3) Bus-closed case (site-matched generation + dark-period storage/fission + 8% thermal)
        womb_sites.append(
            _make_womb_site_entry(
                scenario=f"{site_id}_bus_closed",
                service_fraction=Decimal(1),
                shortfall_ratio=Decimal(0),
                reserve_crossing=False,
                atmosphere_crossing=False,
                thermal_crossing=False,
                maintenance_crossing=False,
                unmet_energy_30d_kwh=Decimal(0),
            )
        )

    # Portfolio summary highlights across the 6 enclosed habitats
    enclosed_rows = [r for r in site_rows if r["is_enclosed_habitat"]]
    dehum_1x_shares = [
        to_decimal(r["demand_decomposition_kwh_per_day"]["cea_dehumidification_share_of_demand_pct"], "d")
        for r in enclosed_rows
        if r["cea_scale_factor"] == "1"
    ]
    dehum_shares_6 = [
        to_decimal(r["demand_decomposition_kwh_per_day"]["cea_dehumidification_share_of_demand_pct"], "d6")
        for r in enclosed_rows
    ]
    led_1x_shares = [
        to_decimal(r["demand_decomposition_kwh_per_day"]["cea_leds_share_of_demand_pct"], "l1")
        for r in enclosed_rows
        if r["cea_scale_factor"] == "1"
    ]
    led_shares_6 = [
        to_decimal(r["demand_decomposition_kwh_per_day"]["cea_leds_share_of_demand_pct"], "l")
        for r in enclosed_rows
    ]
    led_4p0_closures_6 = [
        to_decimal(r["led_efficacy_levers"][-1]["uncoupled_deficit_closed_pct"], "c")
        for r in enclosed_rows
    ]
    led_3p5_closures_6 = [
        to_decimal(r["led_efficacy_levers"][1]["uncoupled_deficit_closed_pct"], "c35")
        for r in enclosed_rows
    ]

    womb_doc: dict[str, Any] = {
        "schema": WOMB_INPUT_SCHEMA,
        "source_schema": WOMB_SOURCE_SCHEMA,
        "days": WOMB_HORIZON_DAYS,
        "duration_hours": WOMB_HORIZON_HOURS,
        "oxygen_makeup_enabled": True,
        "sites": womb_sites,
        "scope": {
            "status": "synthetic_settlement_006_bus_closure_support_interface",
            "building_gates_status": "BG-001..015 UNRESOLVED",
            "sustainability": "not_assessed",
            "habitability_assessed": False,
            "note": (
                "Dimensionless support-interface handoff derived from the settlement-006 "
                "6-habitat + satellite shared-bus electrical closure study comparing "
                "unmitigated baseline deficits, LED-only 4.0 umol/J mitigation, and "
                "bus-closed (+8% thermal-coupled) generation scenarios. Strictly synthetic "
                "bookkeeping; not life-support validation, clinical readiness, or habitability "
                "assessment. Water and food unmet fields are intentionally omitted (undeclared) "
                "rather than fabricated as zero."
            ),
        },
    }
    womb_bytes = canonical_json_bytes(womb_doc)

    study: dict[str, Any] = {
        "schema": SCHEMA,
        "scenario_id": SCENARIO_ID,
        "generated_by": GENERATED_BY,
        "disclaimer": DISCLAIMER,
        "building_gates_status": "BG-001..015 UNRESOLVED",
        "sustainability": "not_assessed",
        "habitability_assessed": False,
        "physical_flight_ready": False,
        "synthetic_illustrative_only": True,
        "owner_review_status": "pending",
        "source_pins": {
            "examples/settlement-005/allocation/allocation.json": {
                "bytes": len(alloc_raw),
                "sha256": sha256_bytes(alloc_raw),
                "modified": False,
            },
            "examples/settlement-002/balance/multisite-balance.json": {
                "bytes": len(bal_raw),
                "sha256": sha256_bytes(bal_raw),
                "modified": False,
            },
            "examples/shared-bus-profiles.json": {
                "bytes": len(sbus_raw),
                "sha256": sha256_bytes(sbus_raw),
                "modified": False,
            },
        },
        "womb_interface_export": {
            "path": "examples/settlement-006/habitat-bus-closure-womb-input.json",
            "schema": WOMB_INPUT_SCHEMA,
            "source_schema": WOMB_SOURCE_SCHEMA,
            "scenario_count": len(womb_sites),
            "bytes": len(womb_bytes),
            "sha256": sha256_bytes(womb_bytes),
        },
        "model_parameters": {
            "cea_indoor_1x_total_kwh_per_day": fmt_decimal(CEA_INDOOR_TOTAL_1X_KWH_D),
            "cea_1x_dehumidification_kwh_per_day": fmt_decimal(CEA_DEHUMIDIFICATION_1X_KWH_D),
            "cea_1x_leds_kwh_per_day": fmt_decimal(CEA_LEDS_1X_KWH_D),
            "cea_1x_other_indoor_kwh_per_day": fmt_decimal(CEA_OTHER_INDOOR_1X_KWH_D),
            "led_baseline_efficacy_umol_per_j": fmt_decimal(LED_BASELINE_EFFICACY_UMOL_PER_J),
            "led_target_efficacies_umol_per_j": [
                fmt_decimal(e) for e in LED_TARGET_EFFICACIES_UMOL_PER_J
            ],
            "thermal_rejection_coupling_kwh_per_kwh": fmt_decimal(thermal_k),
            "storage_usable_dod": fmt_decimal(STORAGE_USABLE_DOD),
            "storage_discharge_efficiency": fmt_decimal(STORAGE_DISCHARGE_EFFICIENCY),
            "storage_pack_specific_energy_kwh_per_kg": fmt_decimal(
                STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG
            ),
            "parameter_status": "declared_assumption",
        },
        "summary_findings": {
            "enclosed_habitat_count": len(enclosed_rows),
            "total_sites_analyzed": len(site_rows),
            "cea_1x_dehumidification_share_of_demand_pct_range": [
                fmt_decimal(min(dehum_1x_shares)),
                fmt_decimal(max(dehum_1x_shares)),
            ],
            "cea_leds_share_of_demand_pct_range_across_6_habitats": [
                fmt_decimal(min(led_shares_6)),
                fmt_decimal(max(led_shares_6)),
            ],
            "led_only_3p5_umol_j_deficit_closed_pct_range": [
                fmt_decimal(min(led_3p5_closures_6)),
                fmt_decimal(max(led_3p5_closures_6)),
            ],
            "led_only_4p0_umol_j_deficit_closed_pct_range": [
                fmt_decimal(min(led_4p0_closures_6)),
                fmt_decimal(max(led_4p0_closures_6)),
            ],
            "key_takeaway": (
                "Across the three 1.0x subsurface habitats, 360 kWh/d CEA dehumidification "
                f"accounts for {fmt_decimal(min(dehum_1x_shares))}-{fmt_decimal(max(dehum_1x_shares))}% "
                "of total 14-repo demand "
                f"({fmt_decimal(min(dehum_shares_6))}-{fmt_decimal(max(dehum_shares_6))}% "
                "across all 6 scaled enclosed habitats at 0.25x-1.0x), while CEA LEDs "
                "(183.6 kWh/d at 1.0x) account for "
                f"{fmt_decimal(min(led_1x_shares))}-{fmt_decimal(max(led_1x_shares))}% at 1.0x "
                f"({fmt_decimal(min(led_shares_6))}-{fmt_decimal(max(led_shares_6))}% "
                "across all 6 scaled enclosed habitats). Upgrading LEDs alone from 2.4 to "
                "3.5-4.0 umol/J closes only "
                f"{fmt_decimal(min(led_3p5_closures_6))}-{fmt_decimal(max(led_4p0_closures_6))}% "
                "of the uncoupled electrical deficit, proving site-matched generation closure "
                "is mandatory. With +8% thermal-rejection electrical coupling (0.08 kWh/kWh), "
                "Moon (354h night) and Mars (192h dust storm) require ~37.7 kWe incremental "
                "continuous power (~34.4 kWe after 4.0 umol/J LEDs; ~42.7 kWe total gross), "
                "where ~36-38 kWe fission strongly dominates PV + 57-105 t battery banks."
            ),
        },
        "sites": site_rows,
    }

    _assert_no_workspace_paths(study)
    _assert_no_workspace_paths(womb_doc)
    return study, womb_doc


def _make_womb_site_entry(
    *,
    scenario: str,
    service_fraction: Decimal,
    shortfall_ratio: Decimal,
    reserve_crossing: bool,
    atmosphere_crossing: bool,
    thermal_crossing: bool,
    maintenance_crossing: bool,
    unmet_energy_30d_kwh: Decimal,
) -> dict[str, Any]:
    """Construct one site entry strictly matching artificial-womb-models habitat_interface & occupancy."""
    has_energy_unmet = unmet_energy_30d_kwh > 0
    return {
        "scenario": scenario,
        "support_interface": {
            "service_fraction": dec_to_float6(service_fraction),
            "reserve_crossing": reserve_crossing,
            "shortfall_ratio": dec_to_float6(shortfall_ratio),
            "atmosphere_crossing": atmosphere_crossing,
            "thermal_crossing": thermal_crossing,
            "maintenance_crossing": maintenance_crossing,
        },
        "autonomy": [
            {
                "mode": "no_deliveries",
                "external_receipts": 0,
                "first_shortfall_hour": 0 if has_energy_unmet else None,
                "first_shortfall_resources": ["energy_kwh"] if has_energy_unmet else [],
                "unmet": {
                    "energy_kwh": dec_to_float6(unmet_energy_30d_kwh),
                },
            }
        ],
        "occupancy": [
            {
                "spare_deliveries_enabled": False,
                "first_service_loss_hour": {
                    "scrubber": 0 if atmosphere_crossing else None,
                    "rejection": 0 if thermal_crossing else None,
                    "treatment": None,
                },
                "first_oxygen_floor_hour": 0 if atmosphere_crossing else None,
                "first_carbon_dioxide_ceiling_hour": 0 if atmosphere_crossing else None,
                "first_over_temperature_hour": 0 if thermal_crossing else None,
                "first_under_temperature_hour": None,
            }
        ],
    }


def validate_womb_input(doc: Any) -> list[str]:
    """Strictly mirror artificial-womb-models synthetic-habitat-support-interface-input/1 validation."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["womb input root must be a JSON object"]
    try:
        _assert_no_workspace_paths(doc, "womb_input")
    except SharedBusClosureError as exc:
        errors.append(str(exc))

    for req in ("schema", "source_schema", "days", "duration_hours", "oxygen_makeup_enabled", "sites"):
        if req not in doc:
            errors.append(f"missing required top-level key: {req}")
    if doc.get("schema") != WOMB_INPUT_SCHEMA:
        errors.append(f"schema must be {WOMB_INPUT_SCHEMA!r}")
    if doc.get("source_schema") != WOMB_SOURCE_SCHEMA:
        errors.append(f"source_schema must be {WOMB_SOURCE_SCHEMA!r}")
    days = doc.get("days")
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 10_000:
        errors.append("days must be an integer in [1, 10000]")
    dur = doc.get("duration_hours")
    if isinstance(dur, bool) or not isinstance(dur, (int, float)) or not math.isfinite(dur):
        errors.append("duration_hours must be a finite number")
    elif isinstance(days, int) and not isinstance(days, bool) and dur != days * 24:
        errors.append("duration_hours must equal days * 24")
    if not isinstance(doc.get("oxygen_makeup_enabled"), bool):
        errors.append("oxygen_makeup_enabled must be boolean")

    sites = doc.get("sites")
    if not isinstance(sites, list) or not 1 <= len(sites) <= 64:
        errors.append("sites must be a list of 1-64 entries")
        return errors

    expected_site_keys = {"scenario", "support_interface", "autonomy", "occupancy"}
    support_fields = (
        "service_fraction",
        "reserve_crossing",
        "shortfall_ratio",
        "atmosphere_crossing",
        "thermal_crossing",
        "maintenance_crossing",
    )
    seen: set[str] = set()
    for idx, site in enumerate(sites):
        prefix = f"sites[{idx}]"
        if not isinstance(site, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if set(site.keys()) != expected_site_keys:
            errors.append(f"{prefix} must have exact keys {sorted(expected_site_keys)}")
            continue
        scen = site["scenario"]
        if not isinstance(scen, str) or not WOMB_SCENARIO_RE.fullmatch(scen):
            errors.append(f"{prefix}.scenario invalid identifier: {scen!r}")
        elif scen in seen:
            errors.append(f"duplicate scenario: {scen!r}")
        seen.add(scen)
        for ledger_key in ("autonomy", "occupancy"):
            if not isinstance(site[ledger_key], list) or len(site[ledger_key]) > 32:
                errors.append(f"{prefix}.{ledger_key} must be a list of <= 32 entries")
        iface = site["support_interface"]
        if not isinstance(iface, dict):
            errors.append(f"{prefix}.support_interface must be an object")
            continue
        if set(iface.keys()) != set(support_fields):
            errors.append(f"{prefix}.support_interface must declare exact keys {list(support_fields)}")
            continue
        for num_field in ("service_fraction", "shortfall_ratio"):
            val = iface[num_field]
            if (
                isinstance(val, bool)
                or not isinstance(val, (int, float))
                or not math.isfinite(val)
                or not 0.0 <= val <= 1.0
            ):
                errors.append(f"{prefix}.support_interface.{num_field} must be float in [0, 1]")
        for bool_field in (
            "reserve_crossing",
            "atmosphere_crossing",
            "thermal_crossing",
            "maintenance_crossing",
        ):
            if not isinstance(iface[bool_field], bool):
                errors.append(f"{prefix}.support_interface.{bool_field} must be boolean")

    return errors


def validate_study(study: dict[str, Any]) -> list[str]:
    """Validate standing boundary invariants of the shared-bus closure study."""
    errors: list[str] = []
    if study.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA!r}")
    if study.get("scenario_id") != SCENARIO_ID:
        errors.append(f"scenario_id must be {SCENARIO_ID!r}")
    if study.get("building_gates_status") != "BG-001..015 UNRESOLVED":
        errors.append("building_gates_status must be 'BG-001..015 UNRESOLVED'")
    if study.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")
    if study.get("habitability_assessed") is not False:
        errors.append("habitability_assessed must be false")
    if study.get("physical_flight_ready") is not False:
        errors.append("physical_flight_ready must be false")
    if study.get("synthetic_illustrative_only") is not True:
        errors.append("synthetic_illustrative_only must be true")
    if study.get("owner_review_status") != "pending":
        errors.append("owner_review_status must be 'pending'")
    try:
        _assert_no_workspace_paths(study, "study")
    except SharedBusClosureError as exc:
        errors.append(str(exc))
    return errors


def render_csv_bytes(study: dict[str, Any]) -> bytes:
    """Render deterministic UTF-8 LF CSV summarizing all 7 sites' electrical closure metrics."""
    headers = [
        "site_id",
        "habitat_archetype",
        "is_enclosed_habitat",
        "cea_scale_factor",
        "supply_kwh_d",
        "active_14_repo_demand_kwh_d",
        "active_14_repo_net_kwh_d",
        "cea_dehumidification_kwh_d",
        "cea_dehumidification_pct_demand",
        "cea_leds_kwh_d",
        "cea_leds_pct_demand",
        "habitat_base_kwh_d",
        "other_active_repos_kwh_d",
        "thermal_8pct_overhead_kwh_d",
        "coupled_demand_kwh_d",
        "coupled_deficit_kwh_d",
        "led_3p0_closed_pct",
        "led_3p5_closed_pct",
        "led_4p0_closed_pct",
        "coupled_incremental_kwe",
        "coupled_total_kwe",
        "post_led_4p0_incremental_kwe",
        "dark_period_hours",
        "dark_usable_storage_kwh",
        "dark_nameplate_storage_kwh",
        "dark_li_ion_pack_mass_kg",
        "primary_generation_architecture",
    ]
    rows: list[list[str]] = []
    for s in study["sites"]:
        b = s["baseline_electrical_kwh_per_day"]
        d = s["demand_decomposition_kwh_per_day"]
        t = s["thermal_rejection_coupling"]
        g = s["generation_and_storage_sizing"]
        lev = {row["target_efficacy_umol_per_j"]: row for row in s["led_efficacy_levers"]}
        rows.append([
            s["site_id"],
            s["habitat_archetype"],
            str(s["is_enclosed_habitat"]).lower(),
            s["cea_scale_factor"],
            b["supply"],
            b["active_14_repo_adjusted_demand"],
            b["active_14_repo_adjusted_net"],
            d["cea_dehumidification"],
            d["cea_dehumidification_share_of_demand_pct"],
            d["cea_leds"],
            d["cea_leds_share_of_demand_pct"],
            d["habitat_base_life_support"],
            d["other_active_repos_subtotal"],
            t["first_order_thermal_overhead_kwh_per_day"],
            t["coupled_total_demand_kwh_per_day"],
            t["coupled_deficit_kwh_per_day"],
            lev["3"]["uncoupled_deficit_closed_pct"],
            lev["3.5"]["uncoupled_deficit_closed_pct"],
            lev["4"]["uncoupled_deficit_closed_pct"],
            g["coupled_incremental_continuous_kwe"],
            g["coupled_total_continuous_kwe"],
            g["post_led_4p0_incremental_continuous_kwe"],
            g["dark_period_hours"],
            g["dark_period_usable_storage_kwh"],
            g["dark_period_nameplate_storage_kwh"],
            g["dark_period_li_ion_pack_mass_kg"],
            g["primary_generation_architecture"],
        ])
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    text = buf.getvalue()
    if "/workspace/" in text:
        raise SharedBusClosureError("host '/workspace/' path leak in rendered CSV")
    return text.encode("utf-8")


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        study, womb_doc = build_study_and_womb_input(
            Path(args.s5_allocation),
            Path(args.s2_balance),
            Path(args.shared_bus),
        )
        errs = validate_study(study) + validate_womb_input(womb_doc)
        if errs:
            raise SharedBusClosureError("; ".join(errs))
        json_out = Path(args.out)
        csv_out = Path(args.csv_out)
        womb_out = Path(args.womb_out)
        for p in (json_out, csv_out, womb_out):
            _check_safe_output_path(p)
            p.parent.mkdir(parents=True, exist_ok=True)
        json_bytes = canonical_json_bytes(study)
        csv_bytes = render_csv_bytes(study)
        womb_bytes = canonical_json_bytes(womb_doc)
        json_out.write_bytes(json_bytes)
        csv_out.write_bytes(csv_bytes)
        womb_out.write_bytes(womb_bytes)
    except (OSError, SharedBusClosureError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {json_out} ({len(json_bytes)} bytes, sha256={sha256_bytes(json_bytes)})")
    print(f"Wrote {csv_out} ({len(csv_bytes)} bytes, sha256={sha256_bytes(csv_bytes)})")
    print(f"Wrote {womb_out} ({len(womb_bytes)} bytes, sha256={sha256_bytes(womb_bytes)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        rebuilt_study, rebuilt_womb = build_study_and_womb_input(
            Path(args.s5_allocation),
            Path(args.s2_balance),
            Path(args.shared_bus),
        )
        errs = validate_study(rebuilt_study) + validate_womb_input(rebuilt_womb)
        if errs:
            raise SharedBusClosureError("; ".join(errs))
        rebuilt_json = canonical_json_bytes(rebuilt_study)
        rebuilt_csv = render_csv_bytes(rebuilt_study)
        rebuilt_womb_bytes = canonical_json_bytes(rebuilt_womb)

        json_path = Path(args.out)
        csv_path = Path(args.csv_out)
        womb_path = Path(args.womb_out)
        committed_study, committed_json = load_strict_json(json_path)
        committed_csv = csv_path.read_bytes()
        committed_womb, committed_womb_bytes = load_strict_json(womb_path)
    except (OSError, SharedBusClosureError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    for label, path, committed, rebuilt in (
        ("study JSON", json_path, committed_json, rebuilt_json),
        ("study CSV", csv_path, committed_csv, rebuilt_csv),
        ("womb input JSON", womb_path, committed_womb_bytes, rebuilt_womb_bytes),
    ):
        if committed != rebuilt:
            print(
                f"DRIFT ({label}): {path} differs from re-emitted bytes "
                f"(committed={sha256_bytes(committed)}, rebuilt={sha256_bytes(rebuilt)})",
                file=sys.stderr,
            )
            return 2

    val_errors = validate_study(committed_study) + validate_womb_input(committed_womb)
    if val_errors:
        print("INVALID:", "; ".join(val_errors), file=sys.stderr)
        return 2

    print(
        f"OK: {json_path.name}={sha256_bytes(committed_json)[:12]} ({len(committed_json)} bytes), "
        f"{csv_path.name}={sha256_bytes(committed_csv)[:12]} ({len(committed_csv)} bytes), "
        f"{womb_path.name}={sha256_bytes(committed_womb_bytes)[:12]} ({len(committed_womb_bytes)} bytes)"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Emit or verify the settlement-006 6-habitat shared-bus closure study & womb input."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("emit", _cmd_emit, "Emit canonical study JSON, CSV, and womb support-interface input JSON."),
        ("check", _cmd_check, "Verify byte-exact study JSON, CSV, and womb support-interface input JSON."),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--s5-allocation", default=str(DEFAULT_S5_ALLOCATION_PATH))
        p.add_argument("--s2-balance", default=str(DEFAULT_S2_BALANCE_PATH))
        p.add_argument("--shared-bus", default=str(DEFAULT_SHARED_BUS_PATH))
        p.add_argument("--out", default=str(DEFAULT_JSON_OUT_PATH))
        p.add_argument("--csv-out", default=str(DEFAULT_CSV_OUT_PATH))
        p.add_argument("--womb-out", default=str(DEFAULT_WOMB_OUT_PATH))
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
