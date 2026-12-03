#!/usr/bin/env python3
"""Synthetic Moon (708 h) & Mars (720 h) Transient Shared-Bus Storage Study for settlement-007.

Pure-stdlib study invoking the repository's real ``shared_bus.dispatch()``
priority-dispatch engine over deterministic multi-day hourly (``step_hours=1.0``)
profiles for:
- ``moon-subsurface``: 708 h lunar synodic cycle (354 h half-sine sunlit +
  354 h lunar night), and
- ``mars-subsurface``: 720 h 30-day cycle (168 h clear diurnal + 24 h dust-storm
  onset linear decay + 192 h blackout + 24 h clearing linear recovery + 312 h
  clear diurnal).

Compares across both sites:
1. Steady continuous fission (43 kWe gross N+1 vs single-reactor 24 h and 48 h
   unscheduled scram failover with 24 h / 48 h batteries and emergency shedding).
2. Hybrid 20 / 25 / 30 kWe base fission + daytime PV + cyclic battery peaking
   (quantifying Li-ion mass reduction vs settlement-006 static 104,915.72 /
   56,893.07 kg benchmarks AND vs transient pure PV + Li-ion, plus a 50%
   undersized-battery stress case preserving life support via 25 kWe base).
3. Pure PV + Li-ion with 2.4 -> 4.0 umol/J LED upgrade, dark-period LED
   shedding sensitivity, and a 50% undersized-battery shortfall case.

Emits three deterministic UTF-8 LF artifacts:
- ``examples/settlement-007/transient-bus-storage-study.json``
- ``examples/settlement-007/transient-bus-storage-study.csv``
- ``examples/settlement-007/transient-bus-womb-input.json``
  (strictly conforming to ``synthetic-habitat-support-interface-input/1`` with
  non-zero ``first_shortfall_hour``, explicit ``channel_uncertainty``, and
  explicit ``missing_channels`` telemetry-dropout audit cases).

AI-assisted personal hobby and learning prototype (agent-run analysis; owner
review pending). ``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains
``not_assessed``, ``habitability_assessed`` remains ``false``,
``physical_flight_ready`` remains ``false``, and ``synthetic_illustrative_only``
remains ``true``. No construction, habitation, life-support, electrical,
nuclear, agronomic, or clinical readiness is claimed.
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

import shared_bus

SCHEMA = "transient-bus-storage-study/1"
SCENARIO_ID = "settlement-007"
WOMB_INPUT_SCHEMA = "synthetic-habitat-support-interface-input/1"
WOMB_SOURCE_SCHEMA = "synthetic-habitat-site-comparison/1"
WOMB_SCENARIO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,96}$")
WOMB_SUPPORT_FIELDS: tuple[str, ...] = (
    "service_fraction",
    "reserve_crossing",
    "shortfall_ratio",
    "atmosphere_crossing",
    "thermal_crossing",
    "maintenance_crossing",
)
WOMB_OPTIONAL_INTERFACE_FIELDS: frozenset[str] = frozenset({
    "missing_channels",
    "channel_uncertainty",
})

QUANT_6 = Decimal("0.000001")
STEP_HOURS = 1.0
MOON_CYCLE_HOURS = 708
MOON_SUNLIT_HOURS = 354
MOON_NIGHT_HOURS = 354
MARS_CYCLE_HOURS = 720
MARS_CLEAR_PRE_HOURS = 168
MARS_DECAY_RAMP_HOURS = 24
MARS_BLACKOUT_HOURS = 192
MARS_RECOVERY_RAMP_HOURS = 24
MARS_CLEAR_POST_HOURS = 312
WOMB_HORIZON_DAYS = 30
WOMB_HORIZON_HOURS = WOMB_HORIZON_DAYS * 24

# Scram window starts at hour 360 (6 h into lunar night; 168 h into Martian blackout)
SCRAM_START_HOUR = 360

# Storage sizing parameters inherited identically from settlement-006
STORAGE_USABLE_DOD = Decimal("0.80")
STORAGE_DISCHARGE_EFFICIENCY = Decimal("0.90")
STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG = Decimal("0.200")

# Habitat base life-support split (120 kWh/d = 48 air + 36 water + 36 autonomy/controls)
HAB_AIR_SCRUBBING_KWH_D = Decimal("48")
HAB_WATER_TREATMENT_KWH_D = Decimal("36")
HAB_BASE_CONTROLS_KWH_D = Decimal("36")

FISSION_GROSS_KWE = Decimal("43")
HYBRID_BASE_FISSION_KWES: tuple[Decimal, ...] = (Decimal("20"), Decimal("25"), Decimal("30"))
LED_BASELINE_UMOL_J = Decimal("2.4")
LED_UPGRADE_UMOL_J = Decimal("4.0")

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_S6_BUS_STUDY_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "habitat-bus-closure-study.json"
)
DEFAULT_SHARED_BUS_PROFILES_PATH = REPO_ROOT / "examples" / "shared-bus-profiles.json"
DEFAULT_JSON_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.json"
)
DEFAULT_CSV_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.csv"
)
DEFAULT_WOMB_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "transient-bus-womb-input.json"
)

GENERATED_BY = (
    "python3 -B transient_bus_storage_study.py emit "
    "--out examples/settlement-007/transient-bus-storage-study.json "
    "--csv-out examples/settlement-007/transient-bus-storage-study.csv "
    "--womb-out examples/settlement-007/transient-bus-womb-input.json"
)
DISCLAIMER = (
    "AI-assisted personal hobby and learning transient Moon (708 h) and Mars "
    "(720 h) shared-bus storage dispatch study (settlement-007; agent-run "
    "analysis; owner review pending). Executes the repository's real "
    "shared_bus.dispatch() engine over deterministic hourly profiles built from "
    "frozen examples/settlement-006/habitat-bus-closure-study.json and "
    "examples/shared-bus-profiles.json without modifying any upstream artifact. "
    "All solar irradiance curves, dust-storm blackout ramps, reactor scram "
    "windows, Li-ion pack sizing parameters, LED shedding schedules, and "
    "dimensionless womb support-interface exports are synthetic and illustrative. "
    "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed, "
    "habitability_assessed remains false, and physical_flight_ready remains false. "
    "No construction, habitation, life-support, electrical, nuclear, agronomic, "
    "or clinical readiness is claimed."
)


class TransientBusError(ValueError):
    """Raised when transient bus study inputs, dispatch conservation, or outputs fail validation."""


def fmt_decimal(value: Decimal | float | int) -> str:
    """Format a finite numeric value to <=6 dp with ROUND_HALF_EVEN and no exponent."""
    dec = to_decimal(value, "fmt_decimal")
    q = dec.quantize(QUANT_6, rounding=ROUND_HALF_EVEN)
    if q == 0:
        return "0"
    text = format(q, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def dec_to_float6(value: Decimal | float | int) -> float:
    dec = to_decimal(value, "dec_to_float6")
    q = dec.quantize(QUANT_6, rounding=ROUND_HALF_EVEN)
    return 0.0 if q == 0 else float(q)


def to_decimal(value: Any, label: str) -> Decimal:
    if isinstance(value, bool):
        raise TransientBusError(f"{label} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise TransientBusError(f"{label} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str) and value.strip():
        try:
            dec = Decimal(value.strip())
        except InvalidOperation as exc:
            raise TransientBusError(f"{label} invalid decimal: {value!r}") from exc
    else:
        raise TransientBusError(f"{label} must be numeric, got {value!r}")
    if not dec.is_finite():
        raise TransientBusError(f"{label} must be finite")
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
            raise TransientBusError(f"duplicate JSON key: {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str) -> Any:
    raise TransientBusError(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TransientBusError(f"invalid JSON at {path}: {exc}") from exc
    return parsed, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise TransientBusError(f"refusing to write through symlink: {path}")


def _assert_no_workspace_paths(obj: Any, prefix: str = "root") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise TransientBusError(f"host '/workspace/' path leak at {prefix}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ("/workspace/" in k or k.strip() == "/workspace"):
                raise TransientBusError(f"host '/workspace/' path leak in key {prefix}.{k}")
            _assert_no_workspace_paths(v, f"{prefix}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_workspace_paths(item, f"{prefix}[{idx}]")


def _usable_to_nameplate_and_mass(usable_kwh: Decimal) -> tuple[Decimal, Decimal]:
    nameplate = usable_kwh / (STORAGE_USABLE_DOD * STORAGE_DISCHARGE_EFFICIENCY)
    mass_kg = nameplate / STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG
    return nameplate, mass_kg


def _solar_unit_shape(site_id: str) -> tuple[list[float], list[bool]]:
    """Return deterministic hourly solar shape factors and dark-period mask."""
    if site_id == "moon-subsurface":
        shape = [
            math.sin(math.pi * (h + 0.5) / float(MOON_SUNLIT_HOURS))
            if h < MOON_SUNLIT_HOURS
            else 0.0
            for h in range(MOON_CYCLE_HOURS)
        ]
        dark_mask = [h >= MOON_SUNLIT_HOURS for h in range(MOON_CYCLE_HOURS)]
        return shape, dark_mask
    if site_id == "mars-subsurface":
        day_sines = [
            math.sin(math.pi * (h - 6 + 0.5) / 12.0) if 6 <= h < 18 else 0.0
            for h in range(24)
        ]
        shape = []
        dark_mask = []
        blackout_start = MARS_CLEAR_PRE_HOURS + MARS_DECAY_RAMP_HOURS  # 192
        blackout_end = blackout_start + MARS_BLACKOUT_HOURS            # 384
        recovery_end = blackout_end + MARS_RECOVERY_RAMP_HOURS         # 408
        for h in range(MARS_CYCLE_HOURS):
            if h < MARS_CLEAR_PRE_HOURS:
                tau = 1.0
            elif h < blackout_start:
                tau = 1.0 - (h - MARS_CLEAR_PRE_HOURS + 0.5) / float(MARS_DECAY_RAMP_HOURS)
            elif h < blackout_end:
                tau = 0.0
            elif h < recovery_end:
                tau = (h - blackout_end + 0.5) / float(MARS_RECOVERY_RAMP_HOURS)
            else:
                tau = 1.0
            shape.append(day_sines[h % 24] * tau)
            dark_mask.append(blackout_start <= h < blackout_end)
        return shape, dark_mask
    raise TransientBusError(f"unsupported transient site_id: {site_id!r}")


def _build_hourly_demands(
    site_row: dict[str, Any],
    *,
    hours: int,
    thermal_k: Decimal,
    led_efficacy_umol_j: Decimal,
    shed_led_hours: list[bool] | None = None,
    shed_non_critical_hours: list[bool] | None = None,
) -> dict[str, list[float]]:
    """Map settlement-006 site decomposition into the 7 shared_bus.CATEGORIES hourly series."""
    decomp = site_row["demand_decomposition_kwh_per_day"]
    breakdown = decomp["active_repo_breakdown"]

    hab_base = to_decimal(decomp["habitat_base_life_support"], "hab_base")
    if hab_base != HAB_AIR_SCRUBBING_KWH_D + HAB_WATER_TREATMENT_KWH_D + HAB_BASE_CONTROLS_KWH_D:
        raise TransientBusError(f"{site_row['site_id']}: unexpected habitat_base {hab_base}")

    cea_dehum = to_decimal(decomp["cea_dehumidification"], "cea_dehum")
    cea_leds_base = to_decimal(decomp["cea_leds"], "cea_leds")
    cea_other = to_decimal(decomp["cea_other_indoor_pumps_controls_coldroom"], "cea_other")
    cea_mach_res = to_decimal(decomp["cea_machinery_or_indoor_humanoid_residual"], "cea_mach_res")
    oce_kwh_d = to_decimal(breakdown.get("open-construction-equipment", "0"), "oce")
    hum_kwh_d = to_decimal(breakdown.get("humanoid-robotics", "0"), "humanoid")
    other_active = to_decimal(decomp["other_active_repos_subtotal"], "other_active")
    base_extra_repos = other_active - oce_kwh_d - hum_kwh_d

    air_kw = float(HAB_AIR_SCRUBBING_KWH_D / Decimal(24))
    water_kw = float(HAB_WATER_TREATMENT_KWH_D / Decimal(24))
    base_autonomy_kw = float(
        (HAB_BASE_CONTROLS_KWH_D + cea_dehum + cea_other + base_extra_repos) / Decimal(24)
    )
    led_scale = LED_BASELINE_UMOL_J / led_efficacy_umol_j
    led_kw_nominal = float((cea_leds_base * led_scale) / Decimal(24))
    collection_kw_nominal = float(oce_kwh_d / Decimal(24))
    maint_kw_nominal = float((hum_kwh_d + cea_mach_res) / Decimal(24))
    k_float = float(thermal_k)

    demands: dict[str, list[float]] = {cat: [] for cat in shared_bus.CATEGORIES}
    for h in range(hours):
        shed_all_nc = bool(shed_non_critical_hours and shed_non_critical_hours[h])
        shed_led = shed_all_nc or bool(shed_led_hours and shed_led_hours[h])
        led_h = 0.0 if shed_led else led_kw_nominal
        col_h = 0.0 if shed_all_nc else collection_kw_nominal
        mnt_h = 0.0 if shed_all_nc else maint_kw_nominal
        active_h = air_kw + water_kw + base_autonomy_kw + led_h + col_h + mnt_h
        therm_h = active_h * k_float

        demands["air_scrubbing"].append(air_kw)
        demands["water_treatment"].append(water_kw)
        demands["thermal_rejection"].append(therm_h)
        demands["base_autonomy"].append(base_autonomy_kw)
        demands["farm_lighting"].append(led_h)
        demands["collection"].append(col_h)
        demands["maintenance_lift"].append(mnt_h)
    return demands


def _size_cyclic_pv_and_storage(
    demands: dict[str, list[float]],
    solar_shape: list[float],
    base_fission_kw: float,
) -> tuple[list[float], float, float, float]:
    """Compute exact cyclic steady-state PV generation, peak PV kW, usable capacity, and initial SoC.

    Because sum(generation) == sum(total_demand) over the full cycle, the
    peak-to-trough excursion of the cumulative net energy trajectory gives the
    exact minimum lossless usable storage capacity needed for zero shortfalls
    and cyclic SoC closure (storage_final == storage_initial).
    """
    hours = len(solar_shape)
    total_load_h = [
        math.fsum(demands[cat][h] for cat in shared_bus.CATEGORIES) for h in range(hours)
    ]
    total_load_kwh = math.fsum(total_load_h)
    fission_total_kwh = base_fission_kw * hours
    pv_needed_kwh = max(0.0, total_load_kwh - fission_total_kwh)
    shape_sum = math.fsum(solar_shape)
    if pv_needed_kwh > 0.0 and shape_sum <= 0.0:
        raise TransientBusError("positive PV energy required with zero solar shape")
    pv_scale = (pv_needed_kwh / shape_sum) if pv_needed_kwh > 0.0 else 0.0
    # Tiny +1e-9 relative guard prevents IEEE-754 rounding dust from causing a 1e-12 shortfall
    pv_scale_guarded = pv_scale * (1.0 + 1e-9)
    gen = [base_fission_kw + pv_scale_guarded * s for s in solar_shape]
    peak_pv_kw = max((pv_scale_guarded * s for s in solar_shape), default=0.0)

    cum = 0.0
    min_cum = 0.0
    max_cum = 0.0
    for h in range(hours):
        cum += gen[h] - total_load_h[h]
        if cum < min_cum:
            min_cum = cum
        if cum > max_cum:
            max_cum = cum
    usable_cap = (max_cum - min_cum) + 1e-6
    init_soc = (-min_cum) + 5e-7
    init_soc = min(init_soc, usable_cap)
    return gen, peak_pv_kw, usable_cap, init_soc


def _verify_dispatch_conservation(report: dict[str, Any], label: str) -> None:
    """Assert exact global and per-category energy conservation on a shared_bus.dispatch report."""
    tot = report["totals"]
    req = tot["requested_kwh"]
    srv = tot["served_kwh"]
    uns = tot["unserved_kwh"]
    if not math.isclose(srv + uns, req, rel_tol=1e-9, abs_tol=1e-6):
        raise TransientBusError(f"{label}: served+unserved ({srv+uns}) != requested ({req})")
    lhs = tot["storage_initial_kwh"] + tot["generation_kwh"]
    rhs = srv + tot["storage_final_kwh"] + tot["storage_overflow_kwh"]
    if not math.isclose(lhs, rhs, rel_tol=1e-9, abs_tol=1e-6):
        raise TransientBusError(f"{label}: global energy balance failed ({lhs} != {rhs})")
    cat_req = math.fsum(c["requested_kwh"] for c in report["categories"].values())
    cat_srv = math.fsum(c["served_kwh"] for c in report["categories"].values())
    cat_uns = math.fsum(c["unserved_kwh"] for c in report["categories"].values())
    if not math.isclose(cat_req, req, rel_tol=1e-9, abs_tol=1e-6):
        raise TransientBusError(f"{label}: category requested sum mismatch")
    if not math.isclose(cat_srv, srv, rel_tol=1e-9, abs_tol=1e-6):
        raise TransientBusError(f"{label}: category served sum mismatch")
    if not math.isclose(cat_uns, uns, rel_tol=1e-9, abs_tol=1e-6):
        raise TransientBusError(f"{label}: category unserved sum mismatch")


def _run_and_summarize_case(
    *,
    site_id: str,
    case_id: str,
    architecture_group: str,
    description: str,
    demands: dict[str, list[float]],
    generation_kwh: list[float],
    initial_storage_kwh: float,
    storage_capacity_kwh: float,
    priority: list[str],
    base_fission_kw: Decimal,
    peak_pv_kw: Decimal,
    s6_static_mass_kg: Decimal,
    transient_pure_pv_mass_kg: Decimal | None,
    led_efficacy_umol_j: Decimal,
    scram_hours: int,
    shedding_policy: str,
    womb_uncertainty: dict[str, float] | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Invoke shared_bus.dispatch(), assert conservation, and build study row + womb entry."""
    report = shared_bus.dispatch(
        demands,
        generation_kwh,
        initial_storage_kwh,
        storage_capacity_kwh,
        priority=priority,
        step_hours=STEP_HOURS,
    )
    full_label = f"{site_id}_{case_id}"
    _verify_dispatch_conservation(report, full_label)

    tot = report["totals"]
    cats = report["categories"]
    intervals = report["intervals"]

    min_soc_kwh = min(
        [tot["storage_initial_kwh"]] + [row["storage_end_kwh"] for row in intervals]
    )
    req_kwh = to_decimal(tot["requested_kwh"], "req_kwh")
    srv_kwh = to_decimal(tot["served_kwh"], "srv_kwh")
    uns_kwh = to_decimal(tot["unserved_kwh"], "uns_kwh")
    cap_dec = to_decimal(storage_capacity_kwh, "cap")
    nameplate_kwh, pack_mass_kg = _usable_to_nameplate_and_mass(cap_dec)

    service_frac = (srv_kwh / req_kwh) if req_kwh > 0 else Decimal(1)
    shortfall_ratio = (uns_kwh / req_kwh) if req_kwh > 0 else Decimal(0)
    service_frac = max(Decimal(0), min(Decimal(1), service_frac))
    shortfall_ratio = max(Decimal(0), min(Decimal(1), shortfall_ratio))

    first_unserved_raw = tot["first_unserved_hour"]
    first_unserved_int = int(round(first_unserved_raw)) if first_unserved_raw is not None else None

    air_first = cats["air_scrubbing"]["first_unserved_hour"]
    water_first = cats["water_treatment"]["first_unserved_hour"]
    therm_first = cats["thermal_rejection"]["first_unserved_hour"]
    maint_first = cats["maintenance_lift"]["first_unserved_hour"]

    has_unserved = uns_kwh > Decimal("0.000001")
    atmo_cross = cats["air_scrubbing"]["unserved_kwh"] > 1e-6
    therm_cross = cats["thermal_rejection"]["unserved_kwh"] > 1e-6
    maint_cross = cats["maintenance_lift"]["unserved_kwh"] > 1e-6
    reserve_cross = has_unserved

    mass_red_vs_s6_pct = (
        (Decimal(1) - pack_mass_kg / s6_static_mass_kg) * Decimal(100)
        if s6_static_mass_kg > 0
        else Decimal(0)
    )
    mass_red_vs_trans_pv_pct = (
        (Decimal(1) - pack_mass_kg / transient_pure_pv_mass_kg) * Decimal(100)
        if transient_pure_pv_mass_kg and transient_pure_pv_mass_kg > 0
        else None
    )

    cat_summary = {
        name: {
            "requested_kwh": fmt_decimal(cats[name]["requested_kwh"]),
            "served_kwh": fmt_decimal(cats[name]["served_kwh"]),
            "unserved_kwh": fmt_decimal(cats[name]["unserved_kwh"]),
            "first_unserved_hour": (
                int(round(cats[name]["first_unserved_hour"]))
                if cats[name]["first_unserved_hour"] is not None
                else None
            ),
        }
        for name in shared_bus.CATEGORIES
    }

    study_row: dict[str, Any] = {
        "case_id": case_id,
        "womb_scenario": full_label,
        "architecture_group": architecture_group,
        "description": description,
        "horizon_hours": len(generation_kwh),
        "step_hours": fmt_decimal(STEP_HOURS),
        "base_fission_kwe": fmt_decimal(base_fission_kw),
        "peak_pv_kwe": fmt_decimal(peak_pv_kw),
        "led_efficacy_umol_per_j": fmt_decimal(led_efficacy_umol_j),
        "scram_duration_hours": scram_hours,
        "shedding_policy": shedding_policy,
        "storage_sizing": {
            "usable_capacity_kwh": fmt_decimal(cap_dec),
            "initial_storage_kwh": fmt_decimal(tot["storage_initial_kwh"]),
            "min_storage_kwh": fmt_decimal(min_soc_kwh),
            "final_storage_kwh": fmt_decimal(tot["storage_final_kwh"]),
            "overflow_curtailed_kwh": fmt_decimal(tot["storage_overflow_kwh"]),
            "nameplate_capacity_kwh": fmt_decimal(nameplate_kwh),
            "li_ion_pack_mass_kg": fmt_decimal(pack_mass_kg),
            "li_ion_mass_reduction_vs_s6_static_pct": fmt_decimal(mass_red_vs_s6_pct),
            "li_ion_mass_reduction_vs_transient_pure_pv_pct": (
                fmt_decimal(mass_red_vs_trans_pv_pct)
                if mass_red_vs_trans_pv_pct is not None
                else None
            ),
            "cyclic_soc_closed": tot["storage_final_kwh"] + 1e-5 >= tot["storage_initial_kwh"],
        },
        "dispatch_totals": {
            "generation_kwh": fmt_decimal(tot["generation_kwh"]),
            "requested_kwh": fmt_decimal(req_kwh),
            "served_kwh": fmt_decimal(srv_kwh),
            "unserved_kwh": fmt_decimal(uns_kwh),
            "service_fraction": fmt_decimal(service_frac),
            "shortfall_ratio": fmt_decimal(shortfall_ratio),
            "first_shortfall_hour": first_unserved_int,
            "energy_conservation_verified": True,
        },
        "support_crossings": {
            "reserve_crossing": reserve_cross,
            "atmosphere_crossing": atmo_cross,
            "thermal_crossing": therm_cross,
            "maintenance_crossing": maint_cross,
        },
        "categories": cat_summary,
    }

    support_iface: dict[str, Any] = {
        "service_fraction": dec_to_float6(service_frac),
        "reserve_crossing": reserve_cross,
        "shortfall_ratio": dec_to_float6(shortfall_ratio),
        "atmosphere_crossing": atmo_cross,
        "thermal_crossing": therm_cross,
        "maintenance_crossing": maint_cross,
    }
    if womb_uncertainty:
        support_iface["channel_uncertainty"] = {
            k: dec_to_float6(v) for k, v in sorted(womb_uncertainty.items())
        }

    womb_entry: dict[str, Any] = {
        "scenario": full_label,
        "support_interface": support_iface,
        "autonomy": [
            {
                "mode": "no_deliveries",
                "external_receipts": 0,
                "first_shortfall_hour": first_unserved_int,
                "first_shortfall_resources": ["energy_kwh"] if has_unserved else [],
                "unmet": {
                    "energy_kwh": dec_to_float6(uns_kwh),
                },
            }
        ],
        "occupancy": [
            {
                "spare_deliveries_enabled": False,
                "first_service_loss_hour": {
                    "scrubber": int(round(air_first)) if air_first is not None else None,
                    "rejection": int(round(therm_first)) if therm_first is not None else None,
                    "treatment": int(round(water_first)) if water_first is not None else None,
                },
                "first_oxygen_floor_hour": int(round(air_first)) if air_first is not None else None,
                "first_carbon_dioxide_ceiling_hour": (
                    int(round(air_first)) if air_first is not None else None
                ),
                "first_over_temperature_hour": (
                    int(round(therm_first)) if therm_first is not None else None
                ),
                "first_under_temperature_hour": None,
            }
        ],
    }
    return study_row, womb_entry


def _make_missing_channel_womb_entry(
    base_entry: dict[str, Any],
    *,
    scenario: str,
    missing_channels: list[str],
    channel_uncertainty: dict[str, float],
) -> dict[str, Any]:
    """Construct an explicit missing_channels audit entry (omitting missing keys, never imputing)."""
    ordered_missing = [c for c in WOMB_SUPPORT_FIELDS if c in set(missing_channels)]
    present_set = set(WOMB_SUPPORT_FIELDS) - set(ordered_missing)
    src_iface = base_entry["support_interface"]
    new_iface: dict[str, Any] = {
        k: src_iface[k] for k in WOMB_SUPPORT_FIELDS if k in present_set
    }
    new_iface["missing_channels"] = ordered_missing
    filtered_unc = {
        k: dec_to_float6(v)
        for k, v in sorted(channel_uncertainty.items())
        if k in present_set
    }
    if filtered_unc:
        new_iface["channel_uncertainty"] = filtered_unc
    return {
        "scenario": scenario,
        "support_interface": new_iface,
        "autonomy": json.loads(json.dumps(base_entry["autonomy"])),
        "occupancy": json.loads(json.dumps(base_entry["occupancy"])),
    }


def build_study_and_womb_input(
    s6_bus_study_path: Path = DEFAULT_S6_BUS_STUDY_PATH,
    shared_bus_profiles_path: Path = DEFAULT_SHARED_BUS_PROFILES_PATH,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run all Moon & Mars transient dispatch architectures and build womb handoff."""
    s6_bus, s6_bus_raw = load_strict_json(s6_bus_study_path)
    if not isinstance(s6_bus, dict) or s6_bus.get("schema") != "habitat-bus-closure-study/1":
        raise TransientBusError(f"expected habitat-bus-closure-study/1 at {s6_bus_study_path}")
    profiles = shared_bus.load_profiles(shared_bus_profiles_path)
    profiles_raw = shared_bus_profiles_path.read_bytes()

    priority = list(profiles["settings"]["priority"])
    thermal_k = to_decimal(
        profiles["settings"]["thermal_kwh_per_rejected_kwh"], "thermal_kwh_per_rejected_kwh"
    )
    by_site = {s["site_id"]: s for s in s6_bus["sites"]}

    site_results: list[dict[str, Any]] = []
    womb_sites: list[dict[str, Any]] = []

    site_configs = (
        (
            "moon-subsurface",
            "lunar-lava-tube",
            MOON_CYCLE_HOURS,
            "708h_lunar_synodic_cycle_354h_half_sine_sunlit_plus_354h_night",
            {"service_fraction": 0.02, "shortfall_ratio": 0.02},
            ["atmosphere_crossing", "thermal_crossing"],
            "fission_43kwe_scram_48h_24h_batt",
            "fission_43kwe_scram_48h_telemetry_dropout",
        ),
        (
            "mars-subsurface",
            "mars-regolith-bunker",
            MARS_CYCLE_HOURS,
            "720h_30d_mars_cycle_168h_clear_24h_decay_192h_blackout_24h_recovery_312h_clear",
            {"service_fraction": 0.05, "shortfall_ratio": 0.05},
            ["service_fraction", "thermal_crossing", "maintenance_crossing"],
            "hybrid_25kwe_undersized_batt",
            "hybrid_25kwe_undersized_sensor_dropout",
        ),
    )

    for (
        site_id,
        archetype,
        hours,
        profile_label,
        pv_unc,
        missing_chans,
        dropout_source_case,
        dropout_scenario_suffix,
    ) in site_configs:
        s6_row = by_site[site_id]
        coupled_day_kwh = to_decimal(
            s6_row["thermal_rejection_coupling"]["coupled_total_demand_kwh_per_day"],
            f"{site_id}.coupled_day",
        )
        coupled_kw = coupled_day_kwh / Decimal(24)
        s6_static_usable_kwh = to_decimal(
            s6_row["generation_and_storage_sizing"]["dark_period_usable_storage_kwh"],
            f"{site_id}.s6_usable",
        )
        s6_static_mass_kg = to_decimal(
            s6_row["generation_and_storage_sizing"]["dark_period_li_ion_pack_mass_kg"],
            f"{site_id}.s6_mass",
        )

        solar_shape, dark_mask = _solar_unit_shape(site_id)
        base_demands = _build_hourly_demands(
            s6_row,
            hours=hours,
            thermal_k=thermal_k,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
        )
        led4_demands = _build_hourly_demands(
            s6_row,
            hours=hours,
            thermal_k=thermal_k,
            led_efficacy_umol_j=LED_UPGRADE_UMOL_J,
        )
        led4_dark_shed_demands = _build_hourly_demands(
            s6_row,
            hours=hours,
            thermal_k=thermal_k,
            led_efficacy_umol_j=LED_UPGRADE_UMOL_J,
            shed_led_hours=dark_mask,
        )

        # First compute transient pure PV baseline (2.4 umol/J) so all other cases report exact reduction vs it
        pv24_gen, pv24_peak, pv24_usable, pv24_init = _size_cyclic_pv_and_storage(
            base_demands, solar_shape, base_fission_kw=0.0
        )
        _, transient_pure_pv_mass_kg = _usable_to_nameplate_and_mass(to_decimal(pv24_usable, "pv24_u"))

        cases: list[dict[str, Any]] = []
        womb_by_case_id: dict[str, dict[str, Any]] = {}

        def _record(row: dict[str, Any], womb_entry: dict[str, Any]) -> None:
            cases.append(row)
            womb_by_case_id[row["case_id"]] = womb_entry
            womb_sites.append(womb_entry)

        # --- Group 1: Steady Continuous Fission (43 kWe gross N+1 vs 24h & 48h scram failover) ---
        batt_24h_usable = float(coupled_day_kwh) + 1e-4
        batt_48h_usable = float(coupled_day_kwh * Decimal(2)) + 1e-4
        fiss_kw_f = float(FISSION_GROSS_KWE)
        scram_unc = {"service_fraction": 0.01, "shortfall_ratio": 0.01}

        # 1a. N+1 redundant 43 kWe continuous
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="fission_43kwe_n_plus_1",
            architecture_group="steady_fission",
            description="Dual N+1 continuous 43 kWe gross surface fission with 24 h startup/peaking Li-ion buffer (0 scram hours).",
            demands=base_demands,
            generation_kwh=[fiss_kw_f] * hours,
            initial_storage_kwh=batt_24h_usable,
            storage_capacity_kwh=batt_24h_usable,
            priority=priority,
            base_fission_kw=FISSION_GROSS_KWE,
            peak_pv_kw=Decimal(0),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=0,
            shedding_policy="none",
            womb_uncertainty=None,
        ))

        # 1b. Single 43 kWe + 24h scram + 24h battery (rides through cleanly)
        gen_scram_24 = [
            0.0 if SCRAM_START_HOUR <= h < SCRAM_START_HOUR + 24 else fiss_kw_f
            for h in range(hours)
        ]
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="fission_43kwe_scram_24h_24h_batt",
            architecture_group="steady_fission",
            description="Single 43 kWe fission reactor with 24 h scram (h=360..383) bridged cleanly by 24 h failover battery.",
            demands=base_demands,
            generation_kwh=gen_scram_24,
            initial_storage_kwh=batt_24h_usable,
            storage_capacity_kwh=batt_24h_usable,
            priority=priority,
            base_fission_kw=FISSION_GROSS_KWE,
            peak_pv_kw=Decimal(0),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=24,
            shedding_policy="none",
            womb_uncertainty=scram_unc,
        ))

        # 1c. Single 43 kWe + 48h scram + 48h battery (rides through cleanly)
        gen_scram_48 = [
            0.0 if SCRAM_START_HOUR <= h < SCRAM_START_HOUR + 48 else fiss_kw_f
            for h in range(hours)
        ]
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="fission_43kwe_scram_48h_48h_batt",
            architecture_group="steady_fission",
            description="Single 43 kWe fission reactor with 48 h scram (h=360..407) bridged cleanly by 48 h failover battery.",
            demands=base_demands,
            generation_kwh=gen_scram_48,
            initial_storage_kwh=batt_48h_usable,
            storage_capacity_kwh=batt_48h_usable,
            priority=priority,
            base_fission_kw=FISSION_GROSS_KWE,
            peak_pv_kw=Decimal(0),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=48,
            shedding_policy="none",
            womb_uncertainty=scram_unc,
        ))

        # 1d. Single 43 kWe + 48h scram + only 24h battery (non-zero first_shortfall_hour = 384!)
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="fission_43kwe_scram_48h_24h_batt",
            architecture_group="steady_fission",
            description="Single 43 kWe reactor experiencing 48 h scram (h=360..407) with only 24 h battery; depletes at h=384.",
            demands=base_demands,
            generation_kwh=gen_scram_48,
            initial_storage_kwh=batt_24h_usable,
            storage_capacity_kwh=batt_24h_usable,
            priority=priority,
            base_fission_kw=FISSION_GROSS_KWE,
            peak_pv_kw=Decimal(0),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=48,
            shedding_policy="none",
            womb_uncertainty=scram_unc,
        ))

        # 1e. Single 43 kWe + 48h scram + 24h battery + emergency non-critical load shedding
        scram_48_mask = [SCRAM_START_HOUR <= h < SCRAM_START_HOUR + 48 for h in range(hours)]
        scram_shed_demands = _build_hourly_demands(
            s6_row,
            hours=hours,
            thermal_k=thermal_k,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            shed_non_critical_hours=scram_48_mask,
        )
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="fission_43kwe_scram_48h_24h_batt_shed",
            architecture_group="steady_fission",
            description="Single 43 kWe reactor 48 h scram + 24 h battery + emergency shedding of farm LEDs/collection/maintenance during scram; delays shortfall by ~7 h.",
            demands=scram_shed_demands,
            generation_kwh=gen_scram_48,
            initial_storage_kwh=batt_24h_usable,
            storage_capacity_kwh=batt_24h_usable,
            priority=priority,
            base_fission_kw=FISSION_GROSS_KWE,
            peak_pv_kw=Decimal(0),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=48,
            shedding_policy="scram_window_shed_led_collection_maintenance",
            womb_uncertainty=scram_unc,
        ))

        # --- Group 2: Hybrid 20-30 kWe Base Fission + Daytime PV + Battery Peaking ---
        hyb25_cache: tuple[list[float], float, float, float] | None = None
        for base_fiss in HYBRID_BASE_FISSION_KWES:
            gen_h, peak_pv_h, usable_h, init_h = _size_cyclic_pv_and_storage(
                base_demands, solar_shape, base_fission_kw=float(base_fiss)
            )
            if base_fiss == Decimal("25"):
                hyb25_cache = (gen_h, peak_pv_h, usable_h, init_h)
            _record(*_run_and_summarize_case(
                site_id=site_id,
                case_id=f"hybrid_{fmt_decimal(base_fiss)}kwe_fission_pv_batt",
                architecture_group="hybrid_fission_pv_battery",
                description=(
                    f"Hybrid {fmt_decimal(base_fiss)} kWe continuous base fission + cyclic daytime PV "
                    f"(peak {fmt_decimal(peak_pv_h)} kWe) + right-sized cyclic Li-ion peaking battery."
                ),
                demands=base_demands,
                generation_kwh=gen_h,
                initial_storage_kwh=init_h,
                storage_capacity_kwh=usable_h,
                priority=priority,
                base_fission_kw=base_fiss,
                peak_pv_kw=to_decimal(peak_pv_h, "peak_pv"),
                s6_static_mass_kg=s6_static_mass_kg,
                transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
                led_efficacy_umol_j=LED_BASELINE_UMOL_J,
                scram_hours=0,
                shedding_policy="none",
                womb_uncertainty=pv_unc,
            ))

        # Undersized 25 kWe hybrid (50% of cyclic battery -> non-zero shortfall, 25 kWe protects air/water/thermal!)
        assert hyb25_cache is not None
        h25_gen, h25_peak, h25_usable, _ = hyb25_cache
        h25_half_cap = h25_usable * 0.5
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="hybrid_25kwe_undersized_batt",
            architecture_group="hybrid_fission_pv_battery",
            description="Hybrid 25 kWe base fission + daytime PV with 50% undersized battery; hits mid-dark shortfall while 25 kWe base keeps air/water/thermal 100% served.",
            demands=base_demands,
            generation_kwh=h25_gen,
            initial_storage_kwh=h25_half_cap,
            storage_capacity_kwh=h25_half_cap,
            priority=priority,
            base_fission_kw=Decimal("25"),
            peak_pv_kw=to_decimal(h25_peak, "h25_peak"),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=0,
            shedding_policy="priority_dispatch_auto_shed",
            womb_uncertainty=pv_unc,
        ))

        # --- Group 3: Pure PV + Li-ion with 4.0 umol/J LED Upgrade & Dark Shedding Sensitivity ---
        # 3a. Pure PV baseline (2.4 umol/J LEDs)
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="pure_pv_li_ion_led_2p4_baseline",
            architecture_group="pure_pv_li_ion",
            description="Pure PV + right-sized cyclic Li-ion at baseline 2.4 umol/J LEDs (quantifying hourly twilight/ramp storage penalty vs settlement-006 static estimate).",
            demands=base_demands,
            generation_kwh=pv24_gen,
            initial_storage_kwh=pv24_init,
            storage_capacity_kwh=pv24_usable,
            priority=priority,
            base_fission_kw=Decimal(0),
            peak_pv_kw=to_decimal(pv24_peak, "pv24_peak"),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=0,
            shedding_policy="none",
            womb_uncertainty=pv_unc,
        ))

        # 3b. Pure PV with 4.0 umol/J LED upgrade
        pv40_gen, pv40_peak, pv40_usable, pv40_init = _size_cyclic_pv_and_storage(
            led4_demands, solar_shape, base_fission_kw=0.0
        )
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="pure_pv_li_ion_led_4p0_upgrade",
            architecture_group="pure_pv_li_ion",
            description="Pure PV + cyclic Li-ion with 4.0 umol/J LED upgrade (-73.44 kWh/d direct, -79.3152 kWh/d thermal-coupled).",
            demands=led4_demands,
            generation_kwh=pv40_gen,
            initial_storage_kwh=pv40_init,
            storage_capacity_kwh=pv40_usable,
            priority=priority,
            base_fission_kw=Decimal(0),
            peak_pv_kw=to_decimal(pv40_peak, "pv40_peak"),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_UPGRADE_UMOL_J,
            scram_hours=0,
            shedding_policy="none",
            womb_uncertainty=pv_unc,
        ))

        # 3c. Pure PV with 4.0 umol/J LEDs + dark-period LED shedding
        pv40s_gen, pv40s_peak, pv40s_usable, pv40s_init = _size_cyclic_pv_and_storage(
            led4_dark_shed_demands, solar_shape, base_fission_kw=0.0
        )
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="pure_pv_li_ion_led_4p0_dark_shed",
            architecture_group="pure_pv_li_ion",
            description="Pure PV + cyclic Li-ion with 4.0 umol/J LEDs AND 100% dark-period farm_lighting shedding (imposes crop dark-stress agronomic boundary).",
            demands=led4_dark_shed_demands,
            generation_kwh=pv40s_gen,
            initial_storage_kwh=pv40s_init,
            storage_capacity_kwh=pv40s_usable,
            priority=priority,
            base_fission_kw=Decimal(0),
            peak_pv_kw=to_decimal(pv40s_peak, "pv40s_peak"),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_UPGRADE_UMOL_J,
            scram_hours=0,
            shedding_policy="dark_period_100pct_farm_led_shed",
            womb_uncertainty=pv_unc,
        ))

        # 3d. Pure PV with 50% undersized battery (non-zero first_shortfall_hour, full cascade)
        pv24_half_cap = pv24_usable * 0.5
        _record(*_run_and_summarize_case(
            site_id=site_id,
            case_id="pure_pv_undersized_half_batt",
            architecture_group="pure_pv_li_ion",
            description="Pure PV (2.4 umol/J LEDs) with 50% undersized Li-ion bank; depletes mid-dark with full priority-cascade life-support crossings.",
            demands=base_demands,
            generation_kwh=pv24_gen,
            initial_storage_kwh=pv24_half_cap,
            storage_capacity_kwh=pv24_half_cap,
            priority=priority,
            base_fission_kw=Decimal(0),
            peak_pv_kw=to_decimal(pv24_peak, "pv24_peak"),
            s6_static_mass_kg=s6_static_mass_kg,
            transient_pure_pv_mass_kg=transient_pure_pv_mass_kg,
            led_efficacy_umol_j=LED_BASELINE_UMOL_J,
            scram_hours=0,
            shedding_policy="priority_dispatch_auto_shed",
            womb_uncertainty=pv_unc,
        ))

        # Add explicit missing_channels telemetry-dropout audit entry for womb-input
        dropout_womb_entry = _make_missing_channel_womb_entry(
            womb_by_case_id[dropout_source_case],
            scenario=f"{site_id}_{dropout_scenario_suffix}",
            missing_channels=missing_chans,
            channel_uncertainty=pv_unc,
        )
        womb_sites.append(dropout_womb_entry)

        by_cid = {c["case_id"]: c for c in cases}
        site_results.append({
            "site_id": site_id,
            "habitat_archetype": archetype,
            "cycle_hours": hours,
            "profile_label": profile_label,
            "s6_steady_state_reference": {
                "coupled_total_demand_kwh_per_day": fmt_decimal(coupled_day_kwh),
                "coupled_total_continuous_kwe": fmt_decimal(coupled_kw),
                "static_dark_period_usable_storage_kwh": fmt_decimal(s6_static_usable_kwh),
                "static_dark_period_li_ion_pack_mass_kg": fmt_decimal(s6_static_mass_kg),
            },
            "transient_pure_pv_penalty_vs_s6_static_pct": fmt_decimal(
                ((transient_pure_pv_mass_kg / s6_static_mass_kg) - Decimal(1)) * Decimal(100)
            ),
            "hybrid_20_to_30kwe_li_ion_mass_range_kg": [
                by_cid["hybrid_30kwe_fission_pv_batt"]["storage_sizing"]["li_ion_pack_mass_kg"],
                by_cid["hybrid_20kwe_fission_pv_batt"]["storage_sizing"]["li_ion_pack_mass_kg"],
            ],
            "hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range": [
                by_cid["hybrid_20kwe_fission_pv_batt"]["storage_sizing"][
                    "li_ion_mass_reduction_vs_s6_static_pct"
                ],
                by_cid["hybrid_30kwe_fission_pv_batt"]["storage_sizing"][
                    "li_ion_mass_reduction_vs_s6_static_pct"
                ],
            ],
            "womb_missing_channels_audit_scenario": dropout_womb_entry["scenario"],
            "cases": cases,
        })

    womb_doc: dict[str, Any] = {
        "schema": WOMB_INPUT_SCHEMA,
        "source_schema": WOMB_SOURCE_SCHEMA,
        "days": WOMB_HORIZON_DAYS,
        "duration_hours": WOMB_HORIZON_HOURS,
        "oxygen_makeup_enabled": True,
        "sites": womb_sites,
        "scope": {
            "status": "synthetic_settlement_007_transient_bus_support_interface",
            "building_gates_status": "BG-001..015 UNRESOLVED",
            "sustainability": "not_assessed",
            "habitability_assessed": False,
            "note": (
                "Dimensionless transient support-interface handoff generated via real "
                "shared_bus.dispatch() hourly simulations across moon-subsurface (708 h = 29.5 d "
                "lunar synodic cycle) and mars-subsurface (720 h = 30.0 d dust-storm cycle), "
                "carrying non-zero first_shortfall_hour trajectories, declared present-channel "
                "channel_uncertainty blocks, and two explicit missing_channels telemetry-dropout "
                "audit cases (omitting missing keys rather than imputing zero). Top-level days=30 "
                "and duration_hours=720 satisfy the integer-day interface contract. Strictly "
                "synthetic bookkeeping; not life-support validation, clinical readiness, or "
                "habitability assessment."
            ),
        },
    }
    womb_bytes = canonical_json_bytes(womb_doc)

    moon_res = site_results[0]
    mars_res = site_results[1]
    moon_cases = {c["case_id"]: c for c in moon_res["cases"]}
    mars_cases = {c["case_id"]: c for c in mars_res["cases"]}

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
            "examples/settlement-006/habitat-bus-closure-study.json": {
                "bytes": len(s6_bus_raw),
                "sha256": sha256_bytes(s6_bus_raw),
                "modified": False,
            },
            "examples/shared-bus-profiles.json": {
                "bytes": len(profiles_raw),
                "sha256": sha256_bytes(profiles_raw),
                "modified": False,
            },
        },
        "dispatch_engine": {
            "module": "shared_bus.py",
            "function": "shared_bus.dispatch",
            "step_hours": fmt_decimal(STEP_HOURS),
            "priority": priority,
            "thermal_kwh_per_rejected_kwh": fmt_decimal(thermal_k),
            "storage_usable_dod": fmt_decimal(STORAGE_USABLE_DOD),
            "storage_discharge_efficiency": fmt_decimal(STORAGE_DISCHARGE_EFFICIENCY),
            "storage_pack_specific_energy_kwh_per_kg": fmt_decimal(
                STORAGE_PACK_SPECIFIC_ENERGY_KWH_PER_KG
            ),
            "parameter_status": "declared_assumption",
        },
        "womb_interface_export": {
            "path": "examples/settlement-007/transient-bus-womb-input.json",
            "schema": WOMB_INPUT_SCHEMA,
            "source_schema": WOMB_SOURCE_SCHEMA,
            "scenario_count": len(womb_sites),
            "nonzero_shortfall_scenario_count": sum(
                1
                for s in womb_sites
                if isinstance(s["autonomy"][0]["first_shortfall_hour"], int)
                and s["autonomy"][0]["first_shortfall_hour"] > 0
            ),
            "channel_uncertainty_scenario_count": sum(
                1 for s in womb_sites if "channel_uncertainty" in s["support_interface"]
            ),
            "missing_channels_scenario_count": sum(
                1 for s in womb_sites if "missing_channels" in s["support_interface"]
            ),
            "bytes": len(womb_bytes),
            "sha256": sha256_bytes(womb_bytes),
        },
        "summary_findings": {
            "moon_transient_pure_pv_li_ion_kg": moon_cases["pure_pv_li_ion_led_2p4_baseline"][
                "storage_sizing"
            ]["li_ion_pack_mass_kg"],
            "mars_transient_pure_pv_li_ion_kg": mars_cases["pure_pv_li_ion_led_2p4_baseline"][
                "storage_sizing"
            ]["li_ion_pack_mass_kg"],
            "moon_hybrid_20_to_30kwe_li_ion_range_kg": moon_res[
                "hybrid_20_to_30kwe_li_ion_mass_range_kg"
            ],
            "mars_hybrid_20_to_30kwe_li_ion_range_kg": mars_res[
                "hybrid_20_to_30kwe_li_ion_mass_range_kg"
            ],
            "moon_fission_48h_failover_li_ion_kg": moon_cases["fission_43kwe_scram_48h_48h_batt"][
                "storage_sizing"
            ]["li_ion_pack_mass_kg"],
            "mars_fission_48h_failover_li_ion_kg": mars_cases["fission_43kwe_scram_48h_48h_batt"][
                "storage_sizing"
            ]["li_ion_pack_mass_kg"],
            "key_takeaway": (
                "Executing real hourly shared_bus.dispatch() across the 708 h lunar synodic cycle "
                "and 720 h Martian dust-storm cycle shows that twilight/ramp transitions increase "
                "pure PV + Li-ion storage mass above the settlement-006 static benchmarks "
                f"(Moon {moon_cases['pure_pv_li_ion_led_2p4_baseline']['storage_sizing']['li_ion_pack_mass_kg']} kg "
                f"vs 104915.722958 kg, +{moon_res['transient_pure_pv_penalty_vs_s6_static_pct']}%; "
                f"Mars {mars_cases['pure_pv_li_ion_led_2p4_baseline']['storage_sizing']['li_ion_pack_mass_kg']} kg "
                f"vs 56893.07352 kg, +{mars_res['transient_pure_pv_penalty_vs_s6_static_pct']}%). "
                "Upgrading LEDs to 4.0 umol/J plus dark-period LED shedding lowers pure-PV Li-ion "
                f"to {moon_cases['pure_pv_li_ion_led_4p0_dark_shed']['storage_sizing']['li_ion_pack_mass_kg']} kg "
                f"(Moon) and {mars_cases['pure_pv_li_ion_led_4p0_dark_shed']['storage_sizing']['li_ion_pack_mass_kg']} kg "
                "(Mars) at the cost of crop dark-stress. Hybrid 20-30 kWe base fission + daytime PV "
                f"cuts Li-ion pack mass to {moon_res['hybrid_20_to_30kwe_li_ion_mass_range_kg'][0]}-"
                f"{moon_res['hybrid_20_to_30kwe_li_ion_mass_range_kg'][1]} kg on Moon "
                f"({moon_res['hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range'][0]}-"
                f"{moon_res['hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range'][1]}% below 104.9 t) "
                f"and {mars_res['hybrid_20_to_30kwe_li_ion_mass_range_kg'][0]}-"
                f"{mars_res['hybrid_20_to_30kwe_li_ion_mass_range_kg'][1]} kg on Mars "
                f"({mars_res['hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range'][0]}-"
                f"{mars_res['hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range'][1]}% below 56.9 t), "
                "and 25 kWe base fission keeps air_scrubbing, water_treatment, and thermal_rejection "
                "100% served even under a 50% battery deficit. Continuous 43 kWe N+1 fission (or "
                "single-reactor + 48 h scram failover battery at ~14.2 t Li-ion) remains the lowest-mass "
                "closure architecture."
            ),
        },
        "sites": site_results,
    }
    _assert_no_workspace_paths(study)
    _assert_no_workspace_paths(womb_doc)
    return study, womb_doc


def validate_womb_input(doc: Any) -> list[str]:
    """Strictly mirror artificial-womb-models synthetic-habitat-support-interface-input/1 validation."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["womb input root must be a JSON object"]
    try:
        _assert_no_workspace_paths(doc, "womb_input")
    except TransientBusError as exc:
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
    allowed_iface_keys = set(WOMB_SUPPORT_FIELDS) | WOMB_OPTIONAL_INTERFACE_FIELDS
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
        unexpected = sorted(set(iface.keys()) - allowed_iface_keys)
        if unexpected:
            errors.append(f"{prefix}.support_interface unexpected keys: {', '.join(unexpected)}")
            continue

        missing_decl = iface.get("missing_channels")
        missing_set: set[str] = set()
        if missing_decl is not None:
            if not isinstance(missing_decl, list):
                errors.append(f"{prefix}.support_interface.missing_channels must be a list")
                continue
            for name in missing_decl:
                if not isinstance(name, str) or name not in WOMB_SUPPORT_FIELDS:
                    errors.append(f"{prefix}.support_interface.missing_channels invalid channel: {name!r}")
                elif name in missing_set:
                    errors.append(f"{prefix}.support_interface.missing_channels duplicate: {name!r}")
                else:
                    missing_set.add(name)
            for name in missing_set:
                if name in iface:
                    errors.append(
                        f"{prefix}.support_interface declares value for missing channel {name!r}"
                    )

        present = [name for name in WOMB_SUPPORT_FIELDS if name not in missing_set]
        for name in present:
            if name not in iface:
                errors.append(f"{prefix}.support_interface missing undeclared channel {name!r}")
                continue
            val = iface[name]
            if name in ("service_fraction", "shortfall_ratio"):
                if (
                    isinstance(val, bool)
                    or not isinstance(val, (int, float))
                    or not math.isfinite(val)
                    or not 0.0 <= val <= 1.0
                ):
                    errors.append(f"{prefix}.support_interface.{name} must be float in [0, 1]")
            else:
                if not isinstance(val, bool):
                    errors.append(f"{prefix}.support_interface.{name} must be boolean")

        unc = iface.get("channel_uncertainty")
        if unc is not None:
            if not isinstance(unc, dict):
                errors.append(f"{prefix}.support_interface.channel_uncertainty must be an object")
            else:
                for cname, cval in unc.items():
                    if cname not in present:
                        errors.append(
                            f"{prefix}.support_interface.channel_uncertainty names absent/missing channel {cname!r}"
                        )
                    elif (
                        isinstance(cval, bool)
                        or not isinstance(cval, (int, float))
                        or not math.isfinite(cval)
                        or not 0.0 <= cval <= 1.0
                    ):
                        errors.append(
                            f"{prefix}.support_interface.channel_uncertainty.{cname} must be float in [0, 1]"
                        )

    return errors


def validate_study(study: dict[str, Any]) -> list[str]:
    """Validate standing boundary invariants of the transient bus storage study."""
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
    except TransientBusError as exc:
        errors.append(str(exc))
    return errors


def render_csv_bytes(study: dict[str, Any]) -> bytes:
    """Render deterministic UTF-8 LF CSV summarizing all Moon & Mars transient dispatch cases."""
    headers = [
        "site_id",
        "cycle_hours",
        "case_id",
        "architecture_group",
        "base_fission_kwe",
        "peak_pv_kwe",
        "led_efficacy_umol_j",
        "scram_hours",
        "shedding_policy",
        "usable_storage_kwh",
        "nameplate_storage_kwh",
        "li_ion_pack_mass_kg",
        "mass_red_vs_s6_static_pct",
        "mass_red_vs_trans_pv_pct",
        "requested_kwh",
        "served_kwh",
        "unserved_kwh",
        "service_fraction",
        "shortfall_ratio",
        "first_shortfall_hour",
        "atmosphere_crossing",
        "thermal_crossing",
        "maintenance_crossing",
    ]
    rows: list[list[str]] = []
    for s in study["sites"]:
        for c in s["cases"]:
            st = c["storage_sizing"]
            dt = c["dispatch_totals"]
            cr = c["support_crossings"]
            rows.append([
                s["site_id"],
                str(s["cycle_hours"]),
                c["case_id"],
                c["architecture_group"],
                c["base_fission_kwe"],
                c["peak_pv_kwe"],
                c["led_efficacy_umol_per_j"],
                str(c["scram_duration_hours"]),
                c["shedding_policy"],
                st["usable_capacity_kwh"],
                st["nameplate_capacity_kwh"],
                st["li_ion_pack_mass_kg"],
                st["li_ion_mass_reduction_vs_s6_static_pct"],
                st["li_ion_mass_reduction_vs_transient_pure_pv_pct"] or "",
                dt["requested_kwh"],
                dt["served_kwh"],
                dt["unserved_kwh"],
                dt["service_fraction"],
                dt["shortfall_ratio"],
                "" if dt["first_shortfall_hour"] is None else str(dt["first_shortfall_hour"]),
                str(cr["atmosphere_crossing"]).lower(),
                str(cr["thermal_crossing"]).lower(),
                str(cr["maintenance_crossing"]).lower(),
            ])
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    text = buf.getvalue()
    if "/workspace/" in text:
        raise TransientBusError("host '/workspace/' path leak in rendered CSV")
    return text.encode("utf-8")


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        study, womb_doc = build_study_and_womb_input(
            Path(args.s6_bus_study),
            Path(args.shared_bus),
        )
        errs = validate_study(study) + validate_womb_input(womb_doc)
        if errs:
            raise TransientBusError("; ".join(errs))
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
    except (OSError, TransientBusError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {json_out} ({len(json_bytes)} bytes, sha256={sha256_bytes(json_bytes)})")
    print(f"Wrote {csv_out} ({len(csv_bytes)} bytes, sha256={sha256_bytes(csv_bytes)})")
    print(f"Wrote {womb_out} ({len(womb_bytes)} bytes, sha256={sha256_bytes(womb_bytes)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        rebuilt_study, rebuilt_womb = build_study_and_womb_input(
            Path(args.s6_bus_study),
            Path(args.shared_bus),
        )
        errs = validate_study(rebuilt_study) + validate_womb_input(rebuilt_womb)
        if errs:
            raise TransientBusError("; ".join(errs))
        rebuilt_json = canonical_json_bytes(rebuilt_study)
        rebuilt_csv = render_csv_bytes(rebuilt_study)
        rebuilt_womb_bytes = canonical_json_bytes(rebuilt_womb)

        json_path = Path(args.out)
        csv_path = Path(args.csv_out)
        womb_path = Path(args.womb_out)
        committed_study, committed_json = load_strict_json(json_path)
        committed_csv = csv_path.read_bytes()
        committed_womb, committed_womb_bytes = load_strict_json(womb_path)
    except (OSError, TransientBusError) as exc:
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
        description="Emit or verify the settlement-007 transient Moon/Mars shared-bus storage study & womb input."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("emit", _cmd_emit, "Emit canonical transient study JSON, CSV, and womb support-interface input JSON."),
        ("check", _cmd_check, "Verify byte-exact transient study JSON, CSV, and womb support-interface input JSON."),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--s6-bus-study", default=str(DEFAULT_S6_BUS_STUDY_PATH))
        p.add_argument("--shared-bus", default=str(DEFAULT_SHARED_BUS_PROFILES_PATH))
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
