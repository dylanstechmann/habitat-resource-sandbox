#!/usr/bin/env python3
"""Complete 5/5 synthetic deep-space physical ledgers (deep-space-ship-ledgers/2).

Pure-stdlib, deterministic physical-ledger module implementing all 5 spacecraft
physical ledgers declared in ``examples/spaceship-concept-boundary.json`` and
extending ``examples/deep-space-ship-ledgers.json`` (v1, 2/5) for comparative
transit bookkeeping in ``settlement-004``:

1. ``deep_space_radiator_sink`` — Stefan-Boltzmann radiative heat rejection
   (``Q = eps * sigma * A * (T_r^4 - T_sink^4)``) with exact CODATA sigma.
2. ``zero_local_isru_collection`` — identically zero in-situ water, oxygen, and
   regolith collection during deep-space transit, with tanked reserve-day bounds.
3. ``tanked_propellant_and_consumable_resupply_mass`` — Tsiolkovsky rocket
   equation (``m_wet / m_dry = exp(delta_v / (Isp * g0))``, exact ``g0 = 9.80665``
   m/s^2), itemized dry + 24-resident consumable manifest, delta-v / propulsion
   sensitivity, and discrete 90-day / 180-day docking resupply manifests.
4. ``microgravity_fluid_and_ventilation_separation`` — forced cabin air
   circulation (6-12 ACH anti-CO2-pocketing blower power), rotary/centrifugal
   condensate & wastewater two-phase separator throughput/power matched to the
   24-resident water load, and porous-tube/capillary microgravity hydroponic
   root-zone delivery power and matric-suction bounds.
5. ``radiation_shielding_and_dose_budget`` — cylindrical habitable volume and
   SPE storm-shelter areal-density shielding mass ledger (20/40/60 g/cm^2 for
   water, HDPE polyethylene, and aluminum using ``1 g/cm^2 = 10 kg/m^2``), plus
   illustrative GCR + SPE dose-budget bookkeeping against the published NASA
   600 mSv career benchmark (NOT a Monte Carlo / HZETRN / OLTARIS transport run).

AI-assisted personal hobby and learning prototype. All parameters, manifests,
and dose-budget rates are synthetic and illustrative. Completing the 5/5
comparative ledger set enables ``comparative_transit_ledger`` operations
bookkeeping ONLY: ``physical_flight_ready: false``,
``habitability_assessed: false``, ``sustainability: "not_assessed"``, and
``BG-001..015`` remain UNRESOLVED. No flight, spacecraft design, mission study,
radiation-transport, habitation, clinical, wet-lab, construction, or
fabrication readiness is claimed.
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

SCHEMA = "deep-space-ship-ledgers/2"
EXPECTED_BOUNDARY_SCHEMA = "synthetic-habitat-spaceship-scope/1"
EXPECTED_V1_SCHEMA = "deep-space-ship-ledgers/1"
EXPECTED_VARIANT_ID = "ship-deep-space"
EXPECTED_SITE_ID = "deep-space-ship"
BOUNDARY_REL_PATH = "examples/spaceship-concept-boundary.json"
V1_LEDGERS_REL_PATH = "examples/deep-space-ship-ledgers.json"

IMPLEMENTED_LEDGER_IDS: tuple[str, ...] = (
    "deep_space_radiator_sink",
    "zero_local_isru_collection",
    "tanked_propellant_and_consumable_resupply_mass",
    "microgravity_fluid_and_ventilation_separation",
    "radiation_shielding_and_dose_budget",
)

# Physical constants (exact SI / BIPM / CODATA definitions)
STEFAN_BOLTZMANN_SIGMA_STR = "5.670374419e-8"
STEFAN_BOLTZMANN_SIGMA = Decimal(STEFAN_BOLTZMANN_SIGMA_STR)
STEFAN_BOLTZMANN_CODATA_SOURCE = (
    "CODATA 2018/2022 exact SI definition (2 * pi^5 * k_B^4 / (15 * h^3 * c^2))"
)
STANDARD_GRAVITY_G0_STR = "9.80665"
STANDARD_GRAVITY_G0 = Decimal(STANDARD_GRAVITY_G0_STR)
STANDARD_GRAVITY_SOURCE = "BIPM / ISO 80000-3 exact standard gravity (9.80665 m/s^2)"
PI_DEC = Decimal("3.141592653589793238462643383")
KELVIN_OFFSET = Decimal("273.15")
AREAL_G_CM2_TO_KG_M2 = Decimal("10")

# Ledger 1 parameters (consistent with v1)
DEFAULT_EMISSIVITY = Decimal("0.85")
DEFAULT_NOMINAL_AREA_M2 = Decimal("50")
DEFAULT_RADIATOR_TEMP_K = Decimal("290")
DEFAULT_PRIMARY_SINK_TEMP_K = Decimal("50")
SINK_TEMPERATURE_CASES: tuple[tuple[str, Decimal, str], ...] = (
    (
        "cmb_ideal_deep_space",
        Decimal("2.7"),
        "Ideal unobstructed cosmic microwave background limit (view factor = 1.0, zero solar/planetary flux).",
    ),
    (
        "deep_space_cruise_nominal",
        Decimal("50"),
        "Primary declared deep-space cruise effective sink accounting for finite structural view factor and hull backloading.",
    ),
    (
        "sunlit_near_planet_conservative",
        Decimal("200"),
        "Conservative sunlit / near-planet effective sink bound incorporating solar irradiance and planetary albedo/IR backload.",
    ),
    (
        "warm_planetary_high_beta_stress",
        Decimal("240"),
        "Severe near-planet / high-beta thermal-environment stress case illustrating T^4 rejection-flux compression.",
    ),
)

# Ledger 2 parameters (consistent with v1)
DEFAULT_TANKED_WATER_L = Decimal("12000")
DEFAULT_TANKED_O2_KG = Decimal("2400")
DEFAULT_WATER_DENSITY_KG_PER_L = Decimal("1")
WATER_RECOVERY_CASES: tuple[tuple[str, Decimal, str], ...] = (
    ("zero_recovery_conservative", Decimal("0"), "Conservative open-loop blowdown bound with zero water recycling."),
    ("orbital_fixture_40pct_recovery", Decimal("0.40"), "Matches recovery_fraction = 0.40 in examples/iss-like-station-resource-exploration.json."),
    ("subsurface_fixture_75pct_recovery", Decimal("0.75"), "Matches recovery_fraction = 0.75 in examples/subsurface-profiles.json and examples/wastewater-recycling.json."),
    ("high_closure_90pct_sensitivity", Decimal("0.90"), "Illustrative 90% microgravity condensate+urine recovery sensitivity (paired with Ledger 4 phase-separation overhead)."),
)
O2_RECOVERY_CASES: tuple[tuple[str, Decimal, str], ...] = (
    ("zero_recovery_open_loop", Decimal("0"), "Conservative open-loop bound with zero CO2-to-O2 chemical or bioregenerative recovery."),
    ("partial_sabatier_50pct", Decimal("0.50"), "Illustrative 50% O2 recovery via CO2 reduction + water electrolysis (hydrogen mass balance and power penalties remain simplified)."),
    ("high_closure_85pct_sensitivity", Decimal("0.85"), "Illustrative 85% closed-loop O2 recovery upper sensitivity bound (unverified hardware/bioregenerative closure)."),
)

# Ledger 3 parameters (mass & Tsiolkovsky propulsion + docking resupply)
DRY_HULL_STRUCTURE_KG = Decimal("60000")
DRY_ECLSS_POWER_THERMAL_KG = Decimal("25000")
DRY_CREW_OUTFITTING_KG = Decimal("12000")
DRY_STORM_SHELTER_ALLOWANCE_KG = Decimal("20000")
TANKAGE_MASS_FRACTION_OF_FLUIDS = Decimal("0.25")
DRY_FOOD_KG_PER_RESIDENT_DAY = Decimal("0.625")
SPARES_KG_PER_RESIDENT_DAY = Decimal("0.50")
INITIAL_CONSUMABLE_HORIZON_DAYS = Decimal("180")
DOCKING_CARGO_TARE_FRACTION = Decimal("0.15")

PROPULSION_MODES: tuple[tuple[str, Decimal, str], ...] = (
    (
        "storable_chemical_320s",
        Decimal("320"),
        "Storable hypergolic chemical propulsion reference (low boil-off; high propellant mass penalty at deep-space delta-v).",
    ),
    (
        "cryo_hydrolox_450s",
        Decimal("450"),
        "Cryogenic LOX/LH2 chemical propulsion reference (boil-off and cryocooler mass/power penalties unmodeled).",
    ),
    (
        "nuclear_thermal_ref_900s",
        Decimal("900"),
        "Illustrative solid-core nuclear thermal propulsion reference (reactor dry mass and neutron shielding excluded from baseline m_dry).",
    ),
)
DELTA_V_CASES_KM_S: tuple[tuple[str, Decimal, str], ...] = (
    ("trim_or_capture_1p0_kms", Decimal("1.0"), "Illustrative orbital trim / cislunar capture maneuver budget."),
    ("cislunar_transfer_3p2_kms", Decimal("3.2"), "Illustrative LEO-to-trans-lunar injection transfer budget."),
    ("deep_space_transfer_4p5_kms", Decimal("4.5"), "Illustrative heliocentric / Mars-class deep-space transfer injection budget."),
)
DOCKING_WINDOWS_DAYS: tuple[int, ...] = (90, 180)

# Shared cylindrical habitat geometry (Ledgers 4 & 5)
HABITAT_RADIUS_M = Decimal("4")
HABITAT_LENGTH_M = Decimal("24")
STORM_SHELTER_RADIUS_M = Decimal("2")
STORM_SHELTER_LENGTH_M = Decimal("12")

# Ledger 4 parameters (microgravity ventilation, rotary separation, capillary hydroponics)
VENTILATION_ACH_CASES: tuple[tuple[str, Decimal, str], ...] = (
    ("minimum_6_ach", Decimal("6"), "Lower-bound continuous forced mixing to suppress stagnant CO2 pockets in 0 g."),
    ("nominal_8_ach", Decimal("8"), "Primary declared cabin air-exchange rate for 24-resident microgravity habitat."),
    ("elevated_10_ach", Decimal("10"), "Elevated mixing mode during exercise periods or localized crew clustering."),
    ("high_purge_12_ach", Decimal("12"), "High-rate cabin purge / contingency circulation bound."),
)
PRIMARY_VENTILATION_ACH = Decimal("8")
BLOWER_DELTA_P_PA = Decimal("350")
BLOWER_EFFICIENCY = Decimal("0.55")
ROTARY_BASE_SLURPER_KW = Decimal("0.25")
ROTARY_DISTILLATION_KWH_PER_L = Decimal("0.12")
ROTARY_PEAK_FACTOR = Decimal("1.5")
ROTARY_ROTOR_RADIUS_M = Decimal("0.12")
ROTARY_ROTOR_RPM = Decimal("1200")
HYDRO_RECIRC_MULTIPLIER = Decimal("20")
HYDRO_LOOP_DELTA_P_KPA = Decimal("40")
HYDRO_PUMP_EFFICIENCY = Decimal("0.35")
HYDRO_CONTROL_DEGASSER_W = Decimal("120")
HYDRO_MATRIC_SUCTION_MIN_KPA = Decimal("0.5")
HYDRO_MATRIC_SUCTION_NOMINAL_KPA = Decimal("1.5")
HYDRO_MATRIC_SUCTION_MAX_KPA = Decimal("3.0")
HYDRO_BUBBLE_POINT_KPA = Decimal("15.0")

# Ledger 5 parameters (radiation shielding & illustrative dose-budget bookkeeping)
SHIELDING_AREAL_DENSITIES_G_CM2: tuple[Decimal, ...] = (
    Decimal("20"),
    Decimal("40"),
    Decimal("60"),
)
SHIELDING_MATERIALS: tuple[tuple[str, Decimal, str], ...] = (
    (
        "water",
        Decimal("1.00"),
        "Hydrogen-rich liquid water shielding (dual-use potable/wastewater tank integration potential).",
    ),
    (
        "polyethylene_hdpe",
        Decimal("0.95"),
        "High-density polyethylene (HDPE) structural/lining polymer with high hydrogen mass fraction.",
    ),
    (
        "aluminum_alloy",
        Decimal("2.70"),
        "Aerospace aluminum-alloy reference hull material (thinner per g/cm^2, higher secondary particle yield than hydrogenous shielding).",
    ),
)
NASA_CAREER_LIMIT_MSV = Decimal("600")
ICRP_OCCUPATIONAL_ANNUAL_MSV = Decimal("20")
TRANSIT_REFERENCE_DAYS = Decimal("180")
DAYS_PER_YEAR = Decimal("365")
ILLUSTRATIVE_DOSE_CASES: tuple[tuple[Decimal, Decimal, Decimal, str], ...] = (
    (
        Decimal("20"),
        Decimal("450"),
        Decimal("50"),
        "Illustrative solar-minimum GCR + one sheltered major SPE bookkeeping case at 20 g/cm^2 water/HDPE-equivalent.",
    ),
    (
        Decimal("40"),
        Decimal("380"),
        Decimal("20"),
        "Illustrative solar-minimum GCR + one sheltered major SPE bookkeeping case at 40 g/cm^2 water/HDPE-equivalent.",
    ),
    (
        Decimal("60"),
        Decimal("330"),
        Decimal("10"),
        "Illustrative solar-minimum GCR + one sheltered major SPE bookkeeping case at 60 g/cm^2 water/HDPE-equivalent.",
    ),
)

DISCLAIMER = (
    "AI-assisted personal hobby and learning prototype completing all 5 synthetic, "
    "illustrative physical ledgers referenced against examples/spaceship-concept-boundary.json "
    "for comparative transit bookkeeping in settlement-004. All radiator, ISRU, rocket-equation, "
    "ventilation, phase-separation, shielding-mass, and radiation dose-budget figures are synthetic "
    "illustrative bookkeeping calculations (NOT a Monte Carlo, HZETRN, or OLTARIS radiation transport "
    "simulation). BG-001..015 remain UNRESOLVED, physical_flight_ready=false, "
    "habitability_assessed=false, and sustainability=not_assessed. Not a spacecraft design, "
    "mission study, flight qualification, ECLSS sizing, safety case, or habitability assessment."
)
GENERATED_BY_CMD = (
    "python3 -B deep_space_ledgers_v2.py emit "
    "--out examples/settlement-004/deep-space-ship-ledgers-v2.json "
    "--csv-out examples/settlement-004/deep-space-ship-ledgers-v2.csv"
)

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_JSON_BYTES = 16 * 1024 * 1024

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_BOUNDARY_PATH = REPO_ROOT / "examples" / "spaceship-concept-boundary.json"
DEFAULT_V1_PATH = REPO_ROOT / "examples" / "deep-space-ship-ledgers.json"
DEFAULT_MULTISITE_BALANCE_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
)
DEFAULT_ATMOSPHERE_PATH = REPO_ROOT / "examples" / "atmosphere-profiles.json"
DEFAULT_THERMAL_PATH = REPO_ROOT / "examples" / "thermal-profiles.json"
DEFAULT_SUBSURFACE_PATH = REPO_ROOT / "examples" / "subsurface-profiles.json"
DEFAULT_ISS_FIXTURE_PATH = REPO_ROOT / "examples" / "iss-like-station-resource-exploration.json"
DEFAULT_OUT_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.json"
DEFAULT_CSV_OUT_PATH = REPO_ROOT / "examples" / "settlement-004" / "deep-space-ship-ledgers-v2.csv"


class DeepSpaceLedgerV2Error(ValueError):
    """Raised when a deep-space v2 ledger input, parameter, or document is invalid."""


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(obj: Any) -> bytes:
    """Serialize JSON canonically (sorted keys, 2-space indent, LF newline, no NaN)."""
    text = json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    return text.encode("utf-8")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise DeepSpaceLedgerV2Error(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def _reject_nonfinite_constant(token: str) -> Any:
    raise DeepSpaceLedgerV2Error(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    """Read and strictly parse a bounded UTF-8 JSON file."""
    raw = path.read_bytes()
    if len(raw) > MAX_JSON_BYTES:
        raise DeepSpaceLedgerV2Error(f"JSON file exceeds {MAX_JSON_BYTES} bytes: {path}")
    try:
        obj = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonfinite_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeepSpaceLedgerV2Error(f"invalid JSON in {path}: {exc}") from exc
    return obj, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise DeepSpaceLedgerV2Error(f"refusing to write through symlink: {path}")


def to_decimal(value: int | float | str | Decimal, field: str = "value") -> Decimal:
    """Convert a finite numeric value or numeric string to Decimal."""
    if isinstance(value, bool):
        raise DeepSpaceLedgerV2Error(f"{field} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise DeepSpaceLedgerV2Error(f"{field} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str):
        if not value.strip():
            raise DeepSpaceLedgerV2Error(f"{field} must not be blank")
        try:
            dec = Decimal(value)
        except InvalidOperation as exc:
            raise DeepSpaceLedgerV2Error(f"{field} is not a valid decimal: {value!r}") from exc
    else:
        raise DeepSpaceLedgerV2Error(f"{field} must be numeric, got {type(value).__name__}")
    if not dec.is_finite():
        raise DeepSpaceLedgerV2Error(f"{field} must be finite, got {value!r}")
    return dec


def round_decimal(value: Decimal, places: int = 6) -> Decimal:
    """Quantize a Decimal deterministically using ROUND_HALF_EVEN and normalize -0."""
    quant = Decimal(1).scaleb(-places)
    rounded = value.quantize(quant, rounding=ROUND_HALF_EVEN)
    if rounded == 0:
        return Decimal(0).quantize(quant)
    return rounded


def dec_to_float(value: Decimal, places: int = 6) -> float:
    """Round Decimal deterministically to ``places`` decimal places as a finite JSON float."""
    out = float(round_decimal(value, places=places))
    return 0.0 if out == 0.0 else out


# ---------------------------------------------------------------------------
# Core physical equations (exact Decimal arithmetic)
# ---------------------------------------------------------------------------


def radiative_flux_w_per_m2(
    emissivity: int | float | str | Decimal,
    t_radiator_k: int | float | str | Decimal,
    t_sink_k: int | float | str | Decimal,
) -> Decimal:
    """Compute net Stefan-Boltzmann flux q = eps * sigma * (T_r^4 - T_sink^4) [W/m^2]."""
    eps = to_decimal(emissivity, "emissivity")
    t_r = to_decimal(t_radiator_k, "t_radiator_k")
    t_s = to_decimal(t_sink_k, "t_sink_k")
    if eps <= 0 or eps > 1:
        raise DeepSpaceLedgerV2Error(f"emissivity must be in (0, 1], got {eps}")
    if t_r <= 0:
        raise DeepSpaceLedgerV2Error(f"t_radiator_k must be > 0 K, got {t_r}")
    if t_s < 0:
        raise DeepSpaceLedgerV2Error(f"t_sink_k must be >= 0 K, got {t_s}")
    if t_r <= t_s:
        raise DeepSpaceLedgerV2Error(f"radiative rejection requires t_radiator_k > t_sink_k ({t_r} <= {t_s})")
    return eps * STEFAN_BOLTZMANN_SIGMA * (t_r**4 - t_s**4)


def radiative_heat_rejection_w(
    emissivity: int | float | str | Decimal,
    area_m2: int | float | str | Decimal,
    t_radiator_k: int | float | str | Decimal,
    t_sink_k: int | float | str | Decimal,
) -> Decimal:
    """Compute total radiative heat rejection Q = eps * sigma * A * (T_r^4 - T_sink^4) [W]."""
    area = to_decimal(area_m2, "area_m2")
    if area <= 0:
        raise DeepSpaceLedgerV2Error(f"area_m2 must be > 0, got {area}")
    return radiative_flux_w_per_m2(emissivity, t_radiator_k, t_sink_k) * area


def required_radiator_area_m2(
    heat_load_w: int | float | str | Decimal,
    emissivity: int | float | str | Decimal,
    t_radiator_k: int | float | str | Decimal,
    t_sink_k: int | float | str | Decimal,
) -> Decimal:
    """Compute required radiator area A_req = Q_load / q_net [m^2]."""
    q_load = to_decimal(heat_load_w, "heat_load_w")
    if q_load <= 0:
        raise DeepSpaceLedgerV2Error(f"heat_load_w must be > 0, got {q_load}")
    return q_load / radiative_flux_w_per_m2(emissivity, t_radiator_k, t_sink_k)


def compute_tanked_reserve_days(
    tank_stock: int | float | str | Decimal,
    gross_daily_demand: int | float | str | Decimal,
    recovery_fraction: int | float | str | Decimal,
) -> tuple[Decimal, Decimal]:
    """Return (net_daily_drawdown, reserve_days) under zero local ISRU."""
    stock = to_decimal(tank_stock, "tank_stock")
    demand = to_decimal(gross_daily_demand, "gross_daily_demand")
    rec = to_decimal(recovery_fraction, "recovery_fraction")
    if stock < 0:
        raise DeepSpaceLedgerV2Error(f"tank_stock must be >= 0, got {stock}")
    if demand <= 0:
        raise DeepSpaceLedgerV2Error(f"gross_daily_demand must be > 0, got {demand}")
    if rec < 0 or rec >= 1:
        raise DeepSpaceLedgerV2Error(f"recovery_fraction must be in [0, 1), got {rec}")
    net = demand * (Decimal("1") - rec)
    return net, stock / net


def tsiolkovsky_mass_ratio(
    delta_v_km_s: int | float | str | Decimal,
    isp_s: int | float | str | Decimal,
) -> Decimal:
    """Compute Tsiolkovsky mass ratio m_wet / m_dry = exp(delta_v / (Isp * g0))."""
    dv_km = to_decimal(delta_v_km_s, "delta_v_km_s")
    isp = to_decimal(isp_s, "isp_s")
    if dv_km < 0:
        raise DeepSpaceLedgerV2Error(f"delta_v_km_s must be >= 0, got {dv_km}")
    if isp <= 0:
        raise DeepSpaceLedgerV2Error(f"isp_s must be > 0, got {isp}")
    dv_m_s = dv_km * Decimal("1000")
    v_e = isp * STANDARD_GRAVITY_G0
    return (dv_m_s / v_e).exp()


def tsiolkovsky_masses(
    m_dry_kg: int | float | str | Decimal,
    delta_v_km_s: int | float | str | Decimal,
    isp_s: int | float | str | Decimal,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Return (mass_ratio, m_wet_kg, m_prop_kg, propellant_mass_fraction)."""
    m_dry = to_decimal(m_dry_kg, "m_dry_kg")
    if m_dry <= 0:
        raise DeepSpaceLedgerV2Error(f"m_dry_kg must be > 0, got {m_dry}")
    ratio = tsiolkovsky_mass_ratio(delta_v_km_s, isp_s)
    m_wet = m_dry * ratio
    m_prop = m_wet - m_dry
    prop_frac = m_prop / m_wet
    return ratio, m_wet, m_prop, prop_frac


def compute_forced_ventilation_case(
    volume_m3: Decimal,
    residents: int,
    ach: Decimal,
    delta_p_pa: Decimal,
    blower_efficiency: Decimal,
) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal]:
    """Return (q_m3_per_h, q_m3_per_min, per_resident_m3_per_min, power_kw, kwh_per_day)."""
    if volume_m3 <= 0 or residents <= 0 or ach <= 0 or delta_p_pa <= 0:
        raise DeepSpaceLedgerV2Error("ventilation volume, residents, ACH, and delta_p must be > 0")
    if blower_efficiency <= 0 or blower_efficiency > 1:
        raise DeepSpaceLedgerV2Error(f"blower_efficiency must be in (0, 1], got {blower_efficiency}")
    q_m3_h = ach * volume_m3
    q_m3_min = q_m3_h / Decimal("60")
    per_res_m3_min = q_m3_min / Decimal(residents)
    q_m3_s = q_m3_h / Decimal("3600")
    power_kw = (q_m3_s * delta_p_pa / blower_efficiency) / Decimal("1000")
    kwh_day = power_kw * Decimal("24")
    return q_m3_h, q_m3_min, per_res_m3_min, power_kw, kwh_day


def compute_centrifugal_accel_g(radius_m: Decimal, rpm: Decimal) -> tuple[Decimal, Decimal]:
    """Return (centripetal_accel_m_s2, centripetal_accel_g) for a rotating separator drum."""
    if radius_m <= 0 or rpm <= 0:
        raise DeepSpaceLedgerV2Error("centrifugal rotor radius_m and rpm must be > 0")
    omega_rad_s = Decimal("2") * PI_DEC * rpm / Decimal("60")
    accel_m_s2 = (omega_rad_s**2) * radius_m
    return accel_m_s2, accel_m_s2 / STANDARD_GRAVITY_G0


def cylinder_volume_and_area(radius_m: Decimal, length_m: Decimal) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Return (volume_m3, lateral_area_m2, endcap_area_m2, total_surface_area_m2)."""
    if radius_m <= 0 or length_m <= 0:
        raise DeepSpaceLedgerV2Error("cylinder radius_m and length_m must be > 0")
    volume = PI_DEC * (radius_m**2) * length_m
    lateral = Decimal("2") * PI_DEC * radius_m * length_m
    endcaps = Decimal("2") * PI_DEC * (radius_m**2)
    return volume, lateral, endcaps, lateral + endcaps


def compute_shielding_shell(
    area_m2: Decimal,
    areal_density_g_cm2: Decimal,
    bulk_density_g_cm3: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    """Return (areal_density_kg_m2, shell_mass_kg, wall_thickness_cm) using exact 1 g/cm^2 = 10 kg/m^2."""
    if area_m2 <= 0 or areal_density_g_cm2 <= 0 or bulk_density_g_cm3 <= 0:
        raise DeepSpaceLedgerV2Error("shielding area, areal density, and bulk density must be > 0")
    areal_kg_m2 = areal_density_g_cm2 * AREAL_G_CM2_TO_KG_M2
    mass_kg = areal_kg_m2 * area_m2
    thickness_cm = areal_density_g_cm2 / bulk_density_g_cm3
    return areal_kg_m2, mass_kg, thickness_cm


# ---------------------------------------------------------------------------
# Source extraction & ledger builders
# ---------------------------------------------------------------------------


def extract_boundary_metadata(boundary_path: Path) -> tuple[dict[str, Any], str, list[dict[str, Any]]]:
    """Load and validate ``examples/spaceship-concept-boundary.json``."""
    doc, raw = load_strict_json(boundary_path)
    if not isinstance(doc, dict) or doc.get("schema") != EXPECTED_BOUNDARY_SCHEMA:
        raise DeepSpaceLedgerV2Error(f"invalid boundary fixture schema in {boundary_path}")
    variant = doc.get("deferred_variant")
    if not isinstance(variant, dict) or variant.get("id") != EXPECTED_VARIANT_ID:
        raise DeepSpaceLedgerV2Error(f"expected deferred_variant.id == {EXPECTED_VARIANT_ID!r}")
    missing = doc.get("missing_physical_ledgers")
    if not isinstance(missing, list) or len(missing) != len(IMPLEMENTED_LEDGER_IDS):
        raise DeepSpaceLedgerV2Error("boundary missing_physical_ledgers must contain exactly 5 entries")
    ids = [item["id"] for item in missing if isinstance(item, dict) and isinstance(item.get("id"), str)]
    if ids != list(IMPLEMENTED_LEDGER_IDS):
        raise DeepSpaceLedgerV2Error(f"boundary ledger IDs {ids!r} != expected {list(IMPLEMENTED_LEDGER_IDS)!r}")
    return doc, sha256_bytes(raw), missing


def extract_v1_metadata(v1_path: Path) -> tuple[dict[str, Any], str]:
    """Load and verify ``examples/deep-space-ship-ledgers.json`` (v1)."""
    doc, raw = load_strict_json(v1_path)
    if not isinstance(doc, dict) or doc.get("schema") != EXPECTED_V1_SCHEMA:
        raise DeepSpaceLedgerV2Error(f"expected v1 schema {EXPECTED_V1_SCHEMA!r} in {v1_path}")
    return doc, sha256_bytes(raw)


def _find_contributor_value(resource_obj: dict[str, Any], repo: str, direction: str) -> Decimal:
    for entry in resource_obj.get("contributors", []):
        if entry.get("repo") == repo and entry.get("direction") == direction:
            if entry.get("value") is None:
                raise DeepSpaceLedgerV2Error(f"expected numeric value for {repo} ({direction})")
            return to_decimal(entry["value"], f"{repo}.{direction}")
    raise DeepSpaceLedgerV2Error(f"missing contributor {repo!r} ({direction})")


def build_radiator_ledger(
    multisite_balance: dict[str, Any],
    thermal_profiles: dict[str, Any],
    iss_fixture: dict[str, Any],
    microgravity_overhead_kw: Decimal,
) -> dict[str, Any]:
    """Build Ledger 1 (``deep_space_radiator_sink``), consistent with v1."""
    residents = int(multisite_balance["population"]["residents"])
    orb_elec = multisite_balance["sites"]["orbital-station"]["resources"]["electricity_kwh_per_day"]
    orbital_elec_kwh_day = to_decimal(orb_elec["demand_total"], "orbital_station.electricity_demand")
    habitat_base_kwh_day = _find_contributor_value(orb_elec, "habitat-resource-sandbox", "demand")

    iss_scenario = iss_fixture["scenarios"][0]
    iss_step_h = to_decimal(iss_scenario["step_hours"], "iss.step_hours")
    iss_daily_kwh = sum(
        (to_decimal(step["load_kw"], "iss.load_kw") * iss_step_h for step in iss_scenario["steps"]),
        Decimal("0"),
    )
    if iss_daily_kwh != habitat_base_kwh_day:
        raise DeepSpaceLedgerV2Error(f"iss base electrical mismatch: {iss_daily_kwh} != {habitat_base_kwh_day}")

    crew_heat_kw_per_person = to_decimal(
        thermal_profiles["settings"]["crew_heat_kw_per_person"], "crew_heat_kw_per_person"
    )
    crew_metabolic_kw = Decimal(residents) * crew_heat_kw_per_person
    crew_metabolic_w = crew_metabolic_kw * Decimal("1000")
    orbital_elec_kw = orbital_elec_kwh_day / Decimal("24")
    orbital_elec_w = orbital_elec_kw * Decimal("1000")
    habitat_base_kw = habitat_base_kwh_day / Decimal("24")
    habitat_base_w = habitat_base_kw * Decimal("1000")

    primary_heat_load_w = orbital_elec_w + crew_metabolic_w
    primary_heat_load_kw = primary_heat_load_w / Decimal("1000")
    habitat_plus_crew_w = habitat_base_w + crew_metabolic_w
    habitat_plus_crew_kw = habitat_plus_crew_w / Decimal("1000")
    augmented_heat_load_kw = primary_heat_load_kw + microgravity_overhead_kw
    augmented_heat_load_w = augmented_heat_load_kw * Decimal("1000")

    eps = DEFAULT_EMISSIVITY
    area = DEFAULT_NOMINAL_AREA_M2
    t_r = DEFAULT_RADIATOR_TEMP_K
    primary_t_sink = DEFAULT_PRIMARY_SINK_TEMP_K

    def _eval_case(case_id: str, t_sink: Decimal, note: str) -> dict[str, Any]:
        flux = radiative_flux_w_per_m2(eps, t_r, t_sink)
        q_nom_w = radiative_heat_rejection_w(eps, area, t_r, t_sink)
        q_nom_kw = q_nom_w / Decimal("1000")
        a_req_primary = required_radiator_area_m2(primary_heat_load_w, eps, t_r, t_sink)
        a_req_base = required_radiator_area_m2(habitat_plus_crew_w, eps, t_r, t_sink)
        a_req_aug = required_radiator_area_m2(augmented_heat_load_w, eps, t_r, t_sink)
        margin_w = q_nom_w - primary_heat_load_w
        return {
            "case_id": case_id,
            "sink_temperature_k": dec_to_float(t_sink),
            "net_radiative_flux_w_per_m2": dec_to_float(flux),
            "nominal_rejected_w": dec_to_float(q_nom_w),
            "nominal_rejected_kw": dec_to_float(q_nom_kw),
            "required_area_m2": dec_to_float(a_req_primary),
            "habitat_base_plus_crew_required_area_m2": dec_to_float(a_req_base),
            "augmented_with_microgravity_eclss_required_area_m2": dec_to_float(a_req_aug),
            "nominal_margin_w": dec_to_float(margin_w),
            "nominal_margin_kw": dec_to_float(margin_w / Decimal("1000")),
            "sufficient_at_nominal_area": bool(q_nom_w >= primary_heat_load_w),
            "note": note,
        }

    sensitivity = [_eval_case(cid, ts, note) for cid, ts, note in SINK_TEMPERATURE_CASES]
    primary_case = next(c for c in sensitivity if Decimal(str(c["sink_temperature_k"])) == primary_t_sink)

    return {
        "id": "deep_space_radiator_sink",
        "category": "thermal",
        "status": "implemented_synthetic_ledger",
        "formula": "Q = emissivity * sigma * A * (T_r^4 - T_sink^4); A_req = Q_load / (emissivity * sigma * (T_r^4 - T_sink^4))",
        "stefan_boltzmann_sigma_w_per_m2_k4": float(STEFAN_BOLTZMANN_SIGMA),
        "stefan_boltzmann_sigma_exact_str": STEFAN_BOLTZMANN_SIGMA_STR,
        "stefan_boltzmann_codata_source": STEFAN_BOLTZMANN_CODATA_SOURCE,
        "planetary_conduction_w": 0,
        "declared_parameters": {
            "emissivity": dec_to_float(eps),
            "emissivity_status": "declared_assumption",
            "nominal_radiator_area_m2": dec_to_float(area),
            "nominal_radiator_area_status": "declared_assumption",
            "radiator_temperature_k": dec_to_float(t_r),
            "radiator_temperature_c": dec_to_float(t_r - KELVIN_OFFSET),
            "radiator_temperature_status": "declared_assumption",
            "primary_sink_temperature_k": dec_to_float(primary_t_sink),
            "primary_sink_temperature_status": "declared_assumption",
        },
        "heat_load_reference": {
            "residents": residents,
            "crew_heat_kw_per_person": dec_to_float(crew_heat_kw_per_person),
            "crew_metabolic_heat_kw": dec_to_float(crew_metabolic_kw),
            "crew_metabolic_heat_w": dec_to_float(crew_metabolic_w),
            "orbital_station_electrical_demand_kwh_per_day": dec_to_float(orbital_elec_kwh_day),
            "orbital_station_electrical_demand_kw": dec_to_float(orbital_elec_kw),
            "orbital_station_electrical_demand_w": dec_to_float(orbital_elec_w),
            "habitat_base_electrical_kwh_per_day": dec_to_float(habitat_base_kwh_day),
            "habitat_base_electrical_kw": dec_to_float(habitat_base_kw),
            "primary_heat_load_kw": dec_to_float(primary_heat_load_kw),
            "primary_heat_load_w": dec_to_float(primary_heat_load_w),
            "habitat_base_plus_crew_heat_load_kw": dec_to_float(habitat_plus_crew_kw),
            "habitat_base_plus_crew_heat_load_w": dec_to_float(habitat_plus_crew_w),
            "microgravity_eclss_incremental_electrical_kw": dec_to_float(microgravity_overhead_kw),
            "augmented_heat_load_with_microgravity_eclss_kw": dec_to_float(augmented_heat_load_kw),
            "source_refs": [
                "examples/deep-space-ship-ledgers.json",
                "examples/settlement-002/balance/multisite-balance.json",
                "examples/thermal-profiles.json",
                "examples/iss-like-station-resource-exploration.json",
            ],
        },
        "primary_case": primary_case,
        "sink_temperature_sensitivity": sensitivity,
        "albedo_and_view_factor_note": (
            "Matches v1 Stefan-Boltzmann radiator physics exactly (Q_load = 15.651524 kW baseline; "
            "A_req = 45.953428 m^2 at T_sink = 50 K and 59.335634 m^2 at sunlit 200 K). Also reports "
            "augmented required area if Ledger 4 microgravity ventilation/separation/hydroponic "
            "electrical load is added directly on top of the orbital-station electrical baseline."
        ),
        "unmodeled_exclusions": [
            "Two-sided radiator view-factor geometry matrices, fin efficiency, and fluid-loop temperature drop.",
            "Thermal-control loop pumping power, heat-exchanger effectiveness, and working-fluid freeze protection.",
            "Transient orbital eclipse cycling, coating optical aging (alpha_s/epsilon), and micrometeoroid redundancy.",
        ],
    }


def build_zero_isru_ledger(
    multisite_balance: dict[str, Any],
    atmosphere_profiles: dict[str, Any],
    subsurface_profiles: dict[str, Any],
    iss_fixture: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Decimal]]:
    """Build Ledger 2 (``zero_local_isru_collection``) consistent with v1, plus derived rates."""
    residents = int(multisite_balance["population"]["residents"])
    subsurface_by_id = {p["id"]: p for p in subsurface_profiles["profiles"]}
    earth_local_w = to_decimal(subsurface_by_id["earth-underground"]["steps"][0]["local_water_l_per_hour"])
    moon_local_w = to_decimal(subsurface_by_id["moon-subsurface"]["steps"][0]["local_water_l_per_hour"])
    mars_local_w = to_decimal(subsurface_by_id["mars-subsurface"]["steps"][0]["local_water_l_per_hour"])

    orbital_water = multisite_balance["sites"]["orbital-station"]["resources"]["water_l_per_day"]
    water_total_day = to_decimal(orbital_water["demand_total"], "orbital.water_demand_total")
    water_hab_day = _find_contributor_value(orbital_water, "habitat-resource-sandbox", "demand")
    water_farm_day = _find_contributor_value(orbital_water, "rural-florida-agriculture", "demand")
    water_biolab_day = water_total_day - water_hab_day - water_farm_day
    earth_water_day = to_decimal(
        multisite_balance["sites"]["earth-subsurface"]["resources"]["water_l_per_day"]["demand_total"]
    )

    iss_scenario = iss_fixture["scenarios"][0]
    iss_step_h = to_decimal(iss_scenario["step_hours"])
    iss_water_day = sum(
        (to_decimal(step["demand_l_per_hour"]) * iss_step_h for step in iss_scenario["steps"]),
        Decimal("0"),
    )
    if iss_water_day != water_hab_day:
        raise DeepSpaceLedgerV2Error(f"iss water mismatch: {iss_water_day} != {water_hab_day}")

    o2_per_person_hour = to_decimal(atmosphere_profiles["settings"]["crew_o2_kg_per_person_hour"])
    co2_per_person_hour = to_decimal(atmosphere_profiles["settings"]["crew_co2_kg_per_person_hour"])
    o2_per_resident_day = o2_per_person_hour * Decimal("24")
    o2_24_day = o2_per_resident_day * Decimal(residents)
    co2_24_day = co2_per_person_hour * Decimal("24") * Decimal(residents)

    tanked_water_l = DEFAULT_TANKED_WATER_L
    tanked_water_kg = tanked_water_l * DEFAULT_WATER_DENSITY_KG_PER_L
    tanked_o2_kg = DEFAULT_TANKED_O2_KG

    water_sens, water_days_by_case = [], {}
    for cid, rec, note in WATER_RECOVERY_CASES:
        net_tot, days_tot = compute_tanked_reserve_days(tanked_water_l, water_total_day, rec)
        net_hab, days_hab = compute_tanked_reserve_days(tanked_water_l, water_hab_day, rec)
        water_days_by_case[cid] = days_tot
        water_sens.append({
            "case_id": cid,
            "recovery_fraction": dec_to_float(rec),
            "net_water_drawdown_l_per_day": dec_to_float(net_tot),
            "reserve_days": dec_to_float(days_tot),
            "habitat_only_net_drawdown_l_per_day": dec_to_float(net_hab),
            "habitat_only_reserve_days": dec_to_float(days_hab),
            "note": note,
        })

    o2_sens, o2_days_by_case = [], {}
    for cid, rec, note in O2_RECOVERY_CASES:
        net_o2, days_o2 = compute_tanked_reserve_days(tanked_o2_kg, o2_24_day, rec)
        o2_days_by_case[cid] = days_o2
        o2_sens.append({
            "case_id": cid,
            "recovery_fraction": dec_to_float(rec),
            "net_o2_drawdown_kg_per_day": dec_to_float(net_o2),
            "reserve_days": dec_to_float(days_o2),
            "note": note,
        })

    def _pair(wc: str, wr: Decimal, oc: str, or_: Decimal) -> dict[str, Any]:
        wd, od = water_days_by_case[wc], o2_days_by_case[oc]
        return {
            "water_recovery_fraction": dec_to_float(wr),
            "o2_recovery_fraction": dec_to_float(or_),
            "water_reserve_days": dec_to_float(wd),
            "o2_reserve_days": dec_to_float(od),
            "transit_endurance_bound_days": dec_to_float(min(wd, od)),
            "limiting_consumable": "water" if wd <= od else "oxygen",
        }

    ledger = {
        "id": "zero_local_isru_collection",
        "category": "resource_supply",
        "status": "implemented_synthetic_ledger",
        "local_water_l_per_hour": 0,
        "local_o2_kg_per_hour": 0,
        "local_regolith_kg_per_hour": 0,
        "transit_invariant_note": (
            "During deep-space transit local_water_l_per_hour, local_o2_kg_per_hour, and "
            "local_regolith_kg_per_hour are identically zero (== 0). All net consumable losses "
            "are met strictly from pre-loaded tanked reserves and discrete docking resupply "
            "(accounted in tanked_propellant_and_consumable_resupply_mass)."
        ),
        "planetary_baseline_comparison": {
            "earth_subsurface_local_water_l_per_hour": dec_to_float(earth_local_w),
            "moon_subsurface_local_water_l_per_hour": dec_to_float(moon_local_w),
            "mars_subsurface_local_water_l_per_hour": dec_to_float(mars_local_w),
            "source_ref": "examples/subsurface-profiles.json",
        },
        "demand_reference": {
            "residents": residents,
            "o2_kg_per_person_hour": dec_to_float(o2_per_person_hour),
            "o2_kg_per_resident_day": dec_to_float(o2_per_resident_day),
            "o2_kg_per_day_24_residents": dec_to_float(o2_24_day),
            "water_l_per_day_24_residents_total": dec_to_float(water_total_day),
            "water_l_per_resident_day_total": dec_to_float(water_total_day / Decimal(residents)),
            "water_l_per_day_24_residents_habitat_only": dec_to_float(water_hab_day),
            "water_l_per_resident_day_habitat_only": dec_to_float(water_hab_day / Decimal(residents)),
            "water_l_per_day_24_residents_earth_subsurface_ref": dec_to_float(earth_water_day),
            "source_refs": [
                "examples/deep-space-ship-ledgers.json",
                "examples/settlement-002/balance/multisite-balance.json",
                "examples/atmosphere-profiles.json",
                "examples/subsurface-profiles.json",
                "examples/iss-like-station-resource-exploration.json",
            ],
        },
        "declared_tank_reserves": {
            "status": "declared_assumption",
            "tanked_water_l": dec_to_float(tanked_water_l),
            "tanked_water_kg": dec_to_float(tanked_water_kg),
            "water_density_kg_per_l": dec_to_float(DEFAULT_WATER_DENSITY_KG_PER_L),
            "tanked_o2_kg": dec_to_float(tanked_o2_kg),
        },
        "water_reserve_sensitivity": water_sens,
        "o2_reserve_sensitivity": o2_sens,
        "primary_reserve_summary": {
            "conservative_open_loop": _pair("zero_recovery_conservative", Decimal("0"), "zero_recovery_open_loop", Decimal("0")),
            "water_75pct_open_loop_o2": _pair("subsurface_fixture_75pct_recovery", Decimal("0.75"), "zero_recovery_open_loop", Decimal("0")),
            "declared_nominal_partial_closure": _pair("subsurface_fixture_75pct_recovery", Decimal("0.75"), "partial_sabatier_50pct", Decimal("0.50")),
        },
        "unmodeled_exclusions": [
            "Cryogenic O2 boil-off kinetics, nitrogen/inert-gas makeup, cabin airlock leakage, and EVA suit consumables.",
            "Food metabolic water release / hydration mass balance and urine brine chemistry limits.",
        ],
    }
    rates = {
        "residents": Decimal(residents),
        "water_total_day": water_total_day,
        "water_hab_day": water_hab_day,
        "water_farm_day": water_farm_day,
        "water_biolab_day": water_biolab_day,
        "o2_24_day": o2_24_day,
        "co2_24_day": co2_24_day,
        "tanked_water_kg": tanked_water_kg,
        "tanked_o2_kg": tanked_o2_kg,
    }
    return ledger, rates


def build_propellant_and_resupply_ledger(rates: dict[str, Decimal]) -> dict[str, Any]:
    """Build Ledger 3 (``tanked_propellant_and_consumable_resupply_mass``)."""
    residents = int(rates["residents"])
    tanked_water_kg = rates["tanked_water_kg"]
    tanked_o2_kg = rates["tanked_o2_kg"]
    tankage_kg = (tanked_water_kg + tanked_o2_kg) * TANKAGE_MASS_FRACTION_OF_FLUIDS
    dry_food_daily_kg = DRY_FOOD_KG_PER_RESIDENT_DAY * Decimal(residents)
    spares_daily_kg = SPARES_KG_PER_RESIDENT_DAY * Decimal(residents)
    tanked_food_kg = dry_food_daily_kg * INITIAL_CONSUMABLE_HORIZON_DAYS
    spares_stock_kg = spares_daily_kg * INITIAL_CONSUMABLE_HORIZON_DAYS

    manifest_items = [
        ("pressure_hull_and_primary_structure_kg", DRY_HULL_STRUCTURE_KG, "dry_hardware", "declared_assumption", "Cylindrical pressure hull, airlocks, trusses, and docking adapters."),
        ("eclss_power_thermal_and_avionics_hardware_kg", DRY_ECLSS_POWER_THERMAL_KG, "dry_hardware", "declared_assumption", "ECLSS racks, radiators, loops, blowers, phase separators, power, and avionics."),
        ("crew_outfitting_and_workstations_kg", DRY_CREW_OUTFITTING_KG, "dry_hardware", "declared_assumption", "24-resident quarters, galley, medical/lab racks, and stowage fixtures (500 kg/resident)."),
        ("radiation_storm_shelter_allowance_kg", DRY_STORM_SHELTER_ALLOWANCE_KG, "dry_hardware", "declared_assumption", "Dedicated storm-shelter structural shielding allocation (full areal-density ledger in Ledger 5)."),
        ("consumable_tankage_and_plumbing_kg", tankage_kg, "dry_hardware", "derived", "25% tankage, manifold, and pressurant hardware mass fraction on 14400 kg tanked water + O2."),
        ("tanked_water_consumable_kg", tanked_water_kg, "consumables_and_spares", "linked_to_ledger_2", "Pre-loaded potable/process water stock matching Ledger 2 (12000 L at 1.0 kg/L)."),
        ("tanked_o2_consumable_kg", tanked_o2_kg, "consumables_and_spares", "linked_to_ledger_2", "Pre-loaded breathable oxygen stock matching Ledger 2 (2400 kg)."),
        ("tanked_dry_food_stock_kg", tanked_food_kg, "consumables_and_spares", "declared_assumption", "180-day dry food stock at 0.625 kg/(resident*day) * 24 residents = 15.0 kg/day."),
        ("maintenance_spares_and_filters_kg", spares_stock_kg, "consumables_and_spares", "declared_assumption", "180-day filters, cartridges, and maintenance spares at 0.50 kg/(resident*day) * 24 = 12.0 kg/day."),
    ]
    dry_hardware_subtotal = sum((m for _, m, grp, _, _ in manifest_items if grp == "dry_hardware"), Decimal("0"))
    consumables_subtotal = sum((m for _, m, grp, _, _ in manifest_items if grp == "consumables_and_spares"), Decimal("0"))
    m_dry_total = dry_hardware_subtotal + consumables_subtotal

    sensitivity: list[dict[str, Any]] = []
    for mode_id, isp_s, mode_note in PROPULSION_MODES:
        v_e = isp_s * STANDARD_GRAVITY_G0
        for dv_id, dv_km_s, dv_note in DELTA_V_CASES_KM_S:
            ratio, m_wet, m_prop, prop_frac = tsiolkovsky_masses(m_dry_total, dv_km_s, isp_s)
            sensitivity.append({
                "case_id": f"{mode_id}__{dv_id}",
                "propulsion_mode": mode_id,
                "isp_s": dec_to_float(isp_s),
                "exhaust_velocity_m_s": dec_to_float(v_e),
                "delta_v_km_s": dec_to_float(dv_km_s),
                "delta_v_m_s": dec_to_float(dv_km_s * Decimal("1000")),
                "m_dry_kg": dec_to_float(m_dry_total),
                "mass_ratio_wet_over_dry": dec_to_float(ratio),
                "propellant_mass_kg": dec_to_float(m_prop),
                "wet_mass_kg": dec_to_float(m_wet),
                "propellant_mass_fraction": dec_to_float(prop_frac),
                "note": f"{mode_note} {dv_note}",
            })

    # Discrete 90-day and 180-day docking cargo resupply manifests (nominal partial closure & open-loop)
    net_water_nom, _ = compute_tanked_reserve_days(tanked_water_kg, rates["water_total_day"], Decimal("0.75"))
    net_o2_nom, _ = compute_tanked_reserve_days(tanked_o2_kg, rates["o2_24_day"], Decimal("0.50"))
    resupply_profiles = (
        ("nominal_partial_closure_75pct_water_50pct_o2", net_water_nom, net_o2_nom, Decimal("0.75"), Decimal("0.50")),
        ("conservative_open_loop_0pct_recovery", rates["water_total_day"], rates["o2_24_day"], Decimal("0"), Decimal("0")),
    )
    docking_manifests: list[dict[str, Any]] = []
    for days in DOCKING_WINDOWS_DAYS:
        d_dec = Decimal(days)
        for prof_id, w_day, o_day, w_rec, o_rec in resupply_profiles:
            w_kg = w_day * d_dec
            o_kg = o_day * d_dec
            f_kg = dry_food_daily_kg * d_dec
            s_kg = spares_daily_kg * d_dec
            subtotal = w_kg + o_kg + f_kg + s_kg
            tare = subtotal * DOCKING_CARGO_TARE_FRACTION
            total = subtotal + tare
            docking_manifests.append({
                "manifest_id": f"docking_{days}d_{prof_id}",
                "resupply_interval_days": days,
                "closure_profile": prof_id,
                "water_recovery_fraction": dec_to_float(w_rec),
                "o2_recovery_fraction": dec_to_float(o_rec),
                "water_makeup_kg": dec_to_float(w_kg),
                "o2_makeup_kg": dec_to_float(o_kg),
                "dry_food_kg": dec_to_float(f_kg),
                "spares_and_filters_kg": dec_to_float(s_kg),
                "net_consumables_subtotal_kg": dec_to_float(subtotal),
                "packaging_and_transfer_tare_fraction": dec_to_float(DOCKING_CARGO_TARE_FRACTION),
                "packaging_and_transfer_tare_kg": dec_to_float(tare),
                "total_docking_cargo_manifest_kg": dec_to_float(total),
            })

    return {
        "id": "tanked_propellant_and_consumable_resupply_mass",
        "category": "mass_and_propulsion",
        "status": "implemented_synthetic_ledger",
        "formula": "m_wet / m_dry = exp(delta_v / (Isp * g0)); m_prop = m_wet - m_dry",
        "standard_gravity_g0_m_s2": float(STANDARD_GRAVITY_G0),
        "standard_gravity_g0_exact_str": STANDARD_GRAVITY_G0_STR,
        "standard_gravity_source": STANDARD_GRAVITY_SOURCE,
        "dry_mass_manifest": {
            "residents": residents,
            "initial_consumable_horizon_days": int(INITIAL_CONSUMABLE_HORIZON_DAYS),
            "dry_food_kg_per_resident_day": dec_to_float(DRY_FOOD_KG_PER_RESIDENT_DAY),
            "spares_kg_per_resident_day": dec_to_float(SPARES_KG_PER_RESIDENT_DAY),
            "items": [
                {
                    "item_id": item_id,
                    "group": grp,
                    "mass_kg": dec_to_float(mass),
                    "basis_status": status,
                    "note": note,
                }
                for item_id, mass, grp, status, note in manifest_items
            ],
            "dry_hardware_subtotal_kg": dec_to_float(dry_hardware_subtotal),
            "initial_consumables_and_spares_subtotal_kg": dec_to_float(consumables_subtotal),
            "total_dry_mass_m_dry_kg": dec_to_float(m_dry_total),
        },
        "propulsion_modes": [
            {
                "mode_id": mid,
                "isp_s": dec_to_float(isp),
                "exhaust_velocity_m_s": dec_to_float(isp * STANDARD_GRAVITY_G0),
                "status": "declared_assumption",
                "note": note,
            }
            for mid, isp, note in PROPULSION_MODES
        ],
        "propellant_sensitivity": sensitivity,
        "docking_resupply_manifests": docking_manifests,
        "unmodeled_exclusions": [
            "Propellant tank structural inert mass fraction (staging / drop-tank sizing), finite-burn gravity losses, and cryogenic LH2/LOX boil-off.",
            "Nuclear thermal reactor/shielding dry-mass penalty, engine thrust-to-weight ratio, and attitude-control RCS propellant.",
            "Rendezvous trajectory launch windows, cargo vehicle carrier dry mass, and docking port throughput constraints.",
        ],
    }


def build_microgravity_fluid_ventilation_ledger(
    rates: dict[str, Decimal],
) -> tuple[dict[str, Any], Decimal]:
    """Build Ledger 4 (``microgravity_fluid_and_ventilation_separation``) and return nominal kW."""
    residents = int(rates["residents"])
    hab_vol_m3, _, _, _ = cylinder_volume_and_area(HABITAT_RADIUS_M, HABITAT_LENGTH_M)

    vent_cases: list[dict[str, Any]] = []
    primary_vent_kw = Decimal("0")
    for cid, ach, note in VENTILATION_ACH_CASES:
        q_h, q_min, per_res_min, p_kw, kwh_day = compute_forced_ventilation_case(
            hab_vol_m3, residents, ach, BLOWER_DELTA_P_PA, BLOWER_EFFICIENCY
        )
        if ach == PRIMARY_VENTILATION_ACH:
            primary_vent_kw = p_kw
        vent_cases.append({
            "case_id": cid,
            "air_changes_per_hour": dec_to_float(ach),
            "cabin_airflow_m3_per_hour": dec_to_float(q_h),
            "cabin_airflow_m3_per_min": dec_to_float(q_min),
            "per_resident_airflow_m3_per_min": dec_to_float(per_res_min),
            "blower_power_kw": dec_to_float(p_kw),
            "blower_energy_kwh_per_day": dec_to_float(kwh_day),
            "note": note,
        })

    # Rotary / centrifugal two-phase separator matched to 24-resident water load
    water_total_day = rates["water_total_day"]
    water_hab_day = rates["water_hab_day"]
    water_farm_day = rates["water_farm_day"]
    water_biolab_day = rates["water_biolab_day"]
    rotary_var_kwh_day = water_total_day * ROTARY_DISTILLATION_KWH_PER_L
    rotary_base_kwh_day = ROTARY_BASE_SLURPER_KW * Decimal("24")
    rotary_total_kwh_day = rotary_var_kwh_day + rotary_base_kwh_day
    rotary_total_kw = rotary_total_kwh_day / Decimal("24")
    peak_throughput_l_day = water_total_day * ROTARY_PEAK_FACTOR
    accel_m_s2, accel_g = compute_centrifugal_accel_g(ROTARY_ROTOR_RADIUS_M, ROTARY_ROTOR_RPM)

    # Porous-tube / capillary microgravity hydroponic root-zone delivery
    hydro_recirc_l_day = water_farm_day * HYDRO_RECIRC_MULTIPLIER
    hydro_recirc_m3_s = (hydro_recirc_l_day / Decimal("1000")) / Decimal("86400")
    hydro_loop_dp_pa = HYDRO_LOOP_DELTA_P_KPA * Decimal("1000")
    hydro_pump_w = (hydro_recirc_m3_s * hydro_loop_dp_pa) / HYDRO_PUMP_EFFICIENCY
    hydro_total_w = hydro_pump_w + HYDRO_CONTROL_DEGASSER_W
    hydro_total_kw = hydro_total_w / Decimal("1000")
    hydro_kwh_day = hydro_total_kw * Decimal("24")

    total_nominal_kw = primary_vent_kw + rotary_total_kw + hydro_total_kw
    total_nominal_kwh_day = total_nominal_kw * Decimal("24")

    ledger = {
        "id": "microgravity_fluid_and_ventilation_separation",
        "category": "eclss_fluid_mechanics",
        "status": "implemented_synthetic_ledger",
        "natural_convection_buoyancy_g": 0,
        "forced_cabin_ventilation": {
            "formula": "Q = ACH * V_hab; P_blower = (Q_m3_s * delta_p_pa) / eta_blower",
            "status": "declared_assumption",
            "residents": residents,
            "habitable_volume_m3": dec_to_float(hab_vol_m3),
            "crew_co2_generation_kg_per_day": dec_to_float(rates["co2_24_day"]),
            "primary_ach": dec_to_float(PRIMARY_VENTILATION_ACH),
            "blower_pressure_drop_pa": dec_to_float(BLOWER_DELTA_P_PA),
            "blower_efficiency": dec_to_float(BLOWER_EFFICIENCY),
            "anti_co2_pocketing_note": (
                "With natural_convection_buoyancy_g = 0, continuous forced cabin circulation "
                "(6-12 ACH) is required to sweep exhaled CO2 (23.04 kg/day across 24 residents "
                "from examples/atmosphere-profiles.json) away from crew breathing zones."
            ),
            "ach_sensitivity": vent_cases,
        },
        "rotary_two_phase_separator": {
            "formula": "P_sep_kwh_day = P_base_kw * 24 + Q_water_l_day * e_specific_kwh_per_l; a_c = omega^2 * r",
            "status": "declared_assumption",
            "habitat_condensate_and_wastewater_l_per_day": dec_to_float(water_hab_day),
            "hydroponic_transpiration_and_return_l_per_day": dec_to_float(water_farm_day),
            "biolab_aqueous_return_l_per_day": dec_to_float(water_biolab_day),
            "total_two_phase_throughput_l_per_day": dec_to_float(water_total_day),
            "total_two_phase_throughput_l_per_hour": dec_to_float(water_total_day / Decimal("24")),
            "design_peak_factor": dec_to_float(ROTARY_PEAK_FACTOR),
            "design_peak_throughput_l_per_day": dec_to_float(peak_throughput_l_day),
            "slurper_continuous_base_kw": dec_to_float(ROTARY_BASE_SLURPER_KW),
            "centrifugal_distillation_specific_kwh_per_l": dec_to_float(ROTARY_DISTILLATION_KWH_PER_L),
            "variable_separation_energy_kwh_per_day": dec_to_float(rotary_var_kwh_day),
            "total_separator_power_kw": dec_to_float(rotary_total_kw),
            "total_separator_energy_kwh_per_day": dec_to_float(rotary_total_kwh_day),
            "rotor_radius_m": dec_to_float(ROTARY_ROTOR_RADIUS_M),
            "rotor_speed_rpm": dec_to_float(ROTARY_ROTOR_RPM),
            "centripetal_acceleration_m_s2": dec_to_float(accel_m_s2),
            "centripetal_acceleration_g": dec_to_float(accel_g),
        },
        "microgravity_hydroponic_root_zone": {
            "formula": "P_hyd_w = (Q_recirc_m3_s * delta_p_loop_pa) / eta_pump; 0 < suction_min < suction_nom < suction_max < bubble_point",
            "status": "declared_assumption",
            "delivery_mechanism": "porous_tube_capillary_negative_matric_pressure",
            "net_crop_water_makeup_l_per_day": dec_to_float(water_farm_day),
            "recirculation_multiplier": dec_to_float(HYDRO_RECIRC_MULTIPLIER),
            "recirculation_flow_l_per_day": dec_to_float(hydro_recirc_l_day),
            "recirculation_flow_l_per_hour": dec_to_float(hydro_recirc_l_day / Decimal("24")),
            "matric_suction_min_kpa": dec_to_float(HYDRO_MATRIC_SUCTION_MIN_KPA),
            "matric_suction_nominal_kpa": dec_to_float(HYDRO_MATRIC_SUCTION_NOMINAL_KPA),
            "matric_suction_max_kpa": dec_to_float(HYDRO_MATRIC_SUCTION_MAX_KPA),
            "porous_tube_bubble_point_kpa": dec_to_float(HYDRO_BUBBLE_POINT_KPA),
            "loop_pressure_drop_kpa": dec_to_float(HYDRO_LOOP_DELTA_P_KPA),
            "pump_efficiency": dec_to_float(HYDRO_PUMP_EFFICIENCY),
            "hydraulic_pumping_power_w": dec_to_float(hydro_pump_w),
            "control_and_membrane_degasser_power_w": dec_to_float(HYDRO_CONTROL_DEGASSER_W),
            "total_hydroponic_delivery_power_kw": dec_to_float(hydro_total_kw),
            "total_hydroponic_delivery_energy_kwh_per_day": dec_to_float(hydro_kwh_day),
        },
        "combined_nominal_electrical_overhead": {
            "primary_ventilation_kw": dec_to_float(primary_vent_kw),
            "rotary_separator_kw": dec_to_float(rotary_total_kw),
            "hydroponic_delivery_kw": dec_to_float(hydro_total_kw),
            "total_microgravity_fluid_ventilation_kw": dec_to_float(total_nominal_kw),
            "total_microgravity_fluid_ventilation_kwh_per_day": dec_to_float(total_nominal_kwh_day),
        },
        "unmodeled_exclusions": [
            "3D cabin CFD velocity fields, crew sleep-station ducting, and local CO2 partial-pressure gradients.",
            "Two-phase slug/annular flow instabilities, biofilm fouling of porous ceramic tubes, and urine brine precipitation.",
            "Acoustic noise attenuation, rotary bearing wear/spares life, and redundant fan/separator fault-tree analysis.",
        ],
    }
    return ledger, total_nominal_kw


def build_radiation_shielding_ledger(rates: dict[str, Decimal]) -> dict[str, Any]:
    """Build Ledger 5 (``radiation_shielding_and_dose_budget``)."""
    residents = int(rates["residents"])
    hab_vol, hab_lat, hab_end, hab_area = cylinder_volume_and_area(HABITAT_RADIUS_M, HABITAT_LENGTH_M)
    sh_vol, sh_lat, sh_end, sh_area = cylinder_volume_and_area(STORM_SHELTER_RADIUS_M, STORM_SHELTER_LENGTH_M)

    geometries = (
        ("habitable_cylinder", HABITAT_RADIUS_M, HABITAT_LENGTH_M, hab_vol, hab_lat, hab_end, hab_area),
        ("spe_storm_shelter", STORM_SHELTER_RADIUS_M, STORM_SHELTER_LENGTH_M, sh_vol, sh_lat, sh_end, sh_area),
    )

    shielding_matrix: list[dict[str, Any]] = []
    for geom_id, _, _, _, _, _, area_m2 in geometries:
        for areal_g_cm2 in SHIELDING_AREAL_DENSITIES_G_CM2:
            for mat_id, bulk_rho, mat_note in SHIELDING_MATERIALS:
                areal_kg_m2, mass_kg, thick_cm = compute_shielding_shell(area_m2, areal_g_cm2, bulk_rho)
                shielding_matrix.append({
                    "case_id": f"{geom_id}__{int(areal_g_cm2)}gcm2__{mat_id}",
                    "geometry_id": geom_id,
                    "material_id": mat_id,
                    "surface_area_m2": dec_to_float(area_m2),
                    "areal_density_g_per_cm2": dec_to_float(areal_g_cm2),
                    "areal_density_kg_per_m2": dec_to_float(areal_kg_m2),
                    "bulk_density_g_per_cm3": dec_to_float(bulk_rho),
                    "wall_thickness_cm": dec_to_float(thick_cm),
                    "shielding_mass_kg": dec_to_float(mass_kg),
                    "note": mat_note,
                })

    # Water dual-use storm-shelter coverage ratio at 20 g/cm^2
    _, shelter_20_mass_kg, _ = compute_shielding_shell(sh_area, Decimal("20"), Decimal("1.00"))
    water_dual_use_fraction = rates["tanked_water_kg"] / shelter_20_mass_kg

    dose_cases: list[dict[str, Any]] = []
    for areal_g_cm2, gcr_yr, spe_ev, note in ILLUSTRATIVE_DOSE_CASES:
        annual_with_spe = gcr_yr + spe_ev
        gcr_180d = gcr_yr * (TRANSIT_REFERENCE_DAYS / DAYS_PER_YEAR)
        total_180d_with_spe = gcr_180d + spe_ev
        yrs_gcr_only = NASA_CAREER_LIMIT_MSV / gcr_yr
        yrs_with_spe = NASA_CAREER_LIMIT_MSV / annual_with_spe
        frac_180d = total_180d_with_spe / NASA_CAREER_LIMIT_MSV
        dose_cases.append({
            "case_id": f"illustrative_budget_{int(areal_g_cm2)}gcm2_water_pe_eq",
            "areal_density_g_per_cm2": dec_to_float(areal_g_cm2),
            "illustrative_gcr_effective_dose_msv_per_year": dec_to_float(gcr_yr),
            "illustrative_spe_storm_shelter_dose_msv_per_event": dec_to_float(spe_ev),
            "illustrative_annual_total_with_one_spe_msv": dec_to_float(annual_with_spe),
            "transit_180d_gcr_only_msv": dec_to_float(gcr_180d),
            "transit_180d_with_one_spe_msv": dec_to_float(total_180d_with_spe),
            "years_to_nasa_600_msv_gcr_only": dec_to_float(yrs_gcr_only),
            "years_to_nasa_600_msv_with_one_annual_spe": dec_to_float(yrs_with_spe),
            "fraction_of_nasa_600_msv_in_180d_with_one_spe": dec_to_float(frac_180d),
            "status": "declared_assumption",
            "note": note,
        })

    return {
        "id": "radiation_shielding_and_dose_budget",
        "category": "radiation_and_structure",
        "status": "implemented_synthetic_ledger",
        "is_radiation_transport_simulation": False,
        "transport_disclaimer": (
            "Illustrative thin-shell shielding mass and effective-dose bookkeeping ledger ONLY. "
            "NOT a Monte Carlo (Geant4/FLUKA/MCNP), HZETRN, or OLTARIS radiation transport "
            "simulation; secondary neutron/fragment buildup, organ-specific RBE/quality factors, "
            "ray-traced spacecraft mass distributions, and electronics SEE/TID are unmodeled."
        ),
        "formula": "areal_density_kg_m2 = areal_density_g_cm2 * 10; mass_kg = areal_density_kg_m2 * surface_area_m2; thickness_cm = areal_density_g_cm2 / bulk_density_g_cm3",
        "areal_density_conversion_kg_per_m2_per_g_cm2": int(AREAL_G_CM2_TO_KG_M2),
        "geometry_reference": {
            "residents": residents,
            "status": "declared_assumption",
            "habitable_cylinder": {
                "radius_m": dec_to_float(HABITAT_RADIUS_M),
                "length_m": dec_to_float(HABITAT_LENGTH_M),
                "volume_m3": dec_to_float(hab_vol),
                "volume_per_resident_m3": dec_to_float(hab_vol / Decimal(residents)),
                "lateral_area_m2": dec_to_float(hab_lat),
                "endcap_area_m2": dec_to_float(hab_end),
                "total_surface_area_m2": dec_to_float(hab_area),
            },
            "spe_storm_shelter": {
                "radius_m": dec_to_float(STORM_SHELTER_RADIUS_M),
                "length_m": dec_to_float(STORM_SHELTER_LENGTH_M),
                "volume_m3": dec_to_float(sh_vol),
                "volume_per_resident_m3": dec_to_float(sh_vol / Decimal(residents)),
                "lateral_area_m2": dec_to_float(sh_lat),
                "endcap_area_m2": dec_to_float(sh_end),
                "total_surface_area_m2": dec_to_float(sh_area),
            },
            "tanked_water_dual_use_fraction_of_20gcm2_shelter": dec_to_float(water_dual_use_fraction),
        },
        "reference_benchmarks": {
            "nasa_career_effective_dose_limit_msv": dec_to_float(NASA_CAREER_LIMIT_MSV),
            "nasa_career_limit_citation": "NASA-STD-3001 Vol. 1 (Rev B/C, 2022) universal astronaut career effective-dose limit (600 mSv).",
            "icrp_terrestrial_occupational_annual_avg_msv": dec_to_float(ICRP_OCCUPATIONAL_ANNUAL_MSV),
            "icrp_citation": "ICRP Publication 103 / 123 occupational (20 mSv/yr 5-yr avg) and spaceflight guidance context (reference benchmark only, not clinical or mission clearance).",
        },
        "shielding_mass_matrix": shielding_matrix,
        "illustrative_dose_budget": dose_cases,
        "unmodeled_exclusions": [
            "3D ray-traced CAD shielding distributions, HZETRN / OLTARIS / Geant4 particle transport, and high-Z secondary neutron yields.",
            "Solar-cycle modulation, acute SPE organ-dose thresholds (bone marrow / lens / CNS), and biological sex/age risk models.",
            "Avionics single-event upsets (SEU/SEL) and total ionizing dose (TID) shielding budgets.",
        ],
    }


def build_deep_space_ledgers_v2(
    boundary_path: Path = DEFAULT_BOUNDARY_PATH,
    v1_path: Path = DEFAULT_V1_PATH,
    multisite_balance_path: Path = DEFAULT_MULTISITE_BALANCE_PATH,
    atmosphere_path: Path = DEFAULT_ATMOSPHERE_PATH,
    thermal_path: Path = DEFAULT_THERMAL_PATH,
    subsurface_path: Path = DEFAULT_SUBSURFACE_PATH,
    iss_fixture_path: Path = DEFAULT_ISS_FIXTURE_PATH,
) -> dict[str, Any]:
    """Assemble and strictly validate the canonical ``deep-space-ship-ledgers/2`` document."""
    boundary_doc, boundary_sha, boundary_missing = extract_boundary_metadata(boundary_path)
    v1_doc, v1_sha = extract_v1_metadata(v1_path)
    multisite_balance, multisite_raw = load_strict_json(multisite_balance_path)
    atmosphere_profiles, atmosphere_raw = load_strict_json(atmosphere_path)
    thermal_profiles, thermal_raw = load_strict_json(thermal_path)
    subsurface_profiles, subsurface_raw = load_strict_json(subsurface_path)
    iss_fixture, iss_raw = load_strict_json(iss_fixture_path)

    zero_isru_ledger, rates = build_zero_isru_ledger(
        multisite_balance, atmosphere_profiles, subsurface_profiles, iss_fixture
    )
    microgravity_ledger, microgravity_kw = build_microgravity_fluid_ventilation_ledger(rates)
    radiator_ledger = build_radiator_ledger(
        multisite_balance, thermal_profiles, iss_fixture, microgravity_kw
    )
    propellant_ledger = build_propellant_and_resupply_ledger(rates)
    radiation_ledger = build_radiation_shielding_ledger(rates)

    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "variant_id": EXPECTED_VARIANT_ID,
        "site_id": EXPECTED_SITE_ID,
        "status": "comparative_transit_ledgers_complete_non_flight",
        "synthetic": True,
        "boundary_ref": BOUNDARY_REL_PATH,
        "boundary_sha256": boundary_sha,
        "v1_ledgers_ref": V1_LEDGERS_REL_PATH,
        "v1_ledgers_sha256": v1_sha,
        "source_pins": {
            "examples/spaceship-concept-boundary.json": boundary_sha,
            "examples/deep-space-ship-ledgers.json": v1_sha,
            "examples/settlement-002/balance/multisite-balance.json": sha256_bytes(multisite_raw),
            "examples/atmosphere-profiles.json": sha256_bytes(atmosphere_raw),
            "examples/thermal-profiles.json": sha256_bytes(thermal_raw),
            "examples/subsurface-profiles.json": sha256_bytes(subsurface_raw),
            "examples/iss-like-station-resource-exploration.json": sha256_bytes(iss_raw),
        },
        "ledgers_total_required": len(boundary_missing),
        "ledgers_present": len(IMPLEMENTED_LEDGER_IDS),
        "implemented_ledgers": list(IMPLEMENTED_LEDGER_IDS),
        "still_missing": [],
        "boundary_ledgers_complete": True,
        "comparative_ledger_ready": True,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "bg_gates_status": "BG-001..015 UNRESOLVED",
        "comparison_boundary": {
            "may_enter_comparative_operations_scenario": True,
            "may_enter_site_comparison": False,
            "may_enter_shared_bus_dispatch": False,
            "may_export_support_interface": False,
        },
        "disclaimer": DISCLAIMER,
        "generated_by": GENERATED_BY_CMD,
        "ledgers": {
            "deep_space_radiator_sink": radiator_ledger,
            "zero_local_isru_collection": zero_isru_ledger,
            "tanked_propellant_and_consumable_resupply_mass": propellant_ledger,
            "microgravity_fluid_and_ventilation_separation": microgravity_ledger,
            "radiation_shielding_and_dose_budget": radiation_ledger,
        },
    }

    errors = validate_ledgers_v2(doc, boundary_doc, boundary_sha, v1_doc, v1_sha)
    if errors:
        raise DeepSpaceLedgerV2Error("built invalid v2 deep-space ledger document: " + "; ".join(errors))
    return doc


def build_summary_csv_bytes(doc: dict[str, Any]) -> bytes:
    """Build deterministic UTF-8 LF companion CSV summarizing all 5 ledgers and boundary flags."""
    bflags = (
        f"ledgers_present={doc['ledgers_present']}/5;"
        f"boundary_ledgers_complete={str(doc['boundary_ledgers_complete']).lower()};"
        f"comparative_ledger_ready={str(doc['comparative_ledger_ready']).lower()};"
        f"physical_flight_ready={str(doc['physical_flight_ready']).lower()};"
        f"habitability_assessed={str(doc['habitability_assessed']).lower()};"
        f"sustainability={doc['sustainability']}"
    )
    ledgers = doc["ledgers"]
    rad = ledgers["deep_space_radiator_sink"]
    isru = ledgers["zero_local_isru_collection"]
    prop = ledgers["tanked_propellant_and_consumable_resupply_mass"]
    vent = ledgers["microgravity_fluid_and_ventilation_separation"]
    shld = ledgers["radiation_shielding_and_dose_budget"]

    rows: list[tuple[str, str, str, str, Any, str, str, str]] = []
    # Ledger 1
    for c in rad["sink_temperature_sensitivity"]:
        rows.append((
            "deep_space_radiator_sink", "thermal", "required_radiator_area_m2",
            f"T_sink={c['sink_temperature_k']}K", c["required_area_m2"], "m^2",
            "derived", bflags,
        ))
    # Ledger 2
    rows.extend([
        ("zero_local_isru_collection", "resource_supply", "local_water_l_per_hour", "transit_invariant", isru["local_water_l_per_hour"], "L/h", "invariant", bflags),
        ("zero_local_isru_collection", "resource_supply", "local_o2_kg_per_hour", "transit_invariant", isru["local_o2_kg_per_hour"], "kg/h", "invariant", bflags),
        ("zero_local_isru_collection", "resource_supply", "local_regolith_kg_per_hour", "transit_invariant", isru["local_regolith_kg_per_hour"], "kg/h", "invariant", bflags),
        ("zero_local_isru_collection", "resource_supply", "transit_endurance_bound_days", "conservative_open_loop", isru["primary_reserve_summary"]["conservative_open_loop"]["transit_endurance_bound_days"], "days", "derived", bflags),
        ("zero_local_isru_collection", "resource_supply", "transit_endurance_bound_days", "declared_nominal_partial_closure", isru["primary_reserve_summary"]["declared_nominal_partial_closure"]["transit_endurance_bound_days"], "days", "derived", bflags),
    ])
    # Ledger 3
    rows.append((
        "tanked_propellant_and_consumable_resupply_mass", "mass_and_propulsion",
        "total_dry_mass_m_dry_kg", "24_resident_180d_manifest",
        prop["dry_mass_manifest"]["total_dry_mass_m_dry_kg"], "kg", "declared_assumption", bflags,
    ))
    for c in prop["propellant_sensitivity"]:
        rows.append((
            "tanked_propellant_and_consumable_resupply_mass", "mass_and_propulsion",
            "wet_mass_kg", f"{c['propulsion_mode']}@{c['delta_v_km_s']}km/s",
            c["wet_mass_kg"], "kg", "derived", bflags,
        ))
    for m in prop["docking_resupply_manifests"]:
        rows.append((
            "tanked_propellant_and_consumable_resupply_mass", "mass_and_propulsion",
            "total_docking_cargo_manifest_kg", m["manifest_id"],
            m["total_docking_cargo_manifest_kg"], "kg", "derived", bflags,
        ))
    # Ledger 4
    for c in vent["forced_cabin_ventilation"]["ach_sensitivity"]:
        rows.append((
            "microgravity_fluid_and_ventilation_separation", "eclss_fluid_mechanics",
            "blower_power_kw", f"{c['air_changes_per_hour']}ACH",
            c["blower_power_kw"], "kW", "derived", bflags,
        ))
    rows.extend([
        ("microgravity_fluid_and_ventilation_separation", "eclss_fluid_mechanics", "total_two_phase_throughput_l_per_day", "24_resident_water_load", vent["rotary_two_phase_separator"]["total_two_phase_throughput_l_per_day"], "L/day", "derived", bflags),
        ("microgravity_fluid_and_ventilation_separation", "eclss_fluid_mechanics", "total_separator_power_kw", "rotary_centrifugal_separator", vent["rotary_two_phase_separator"]["total_separator_power_kw"], "kW", "derived", bflags),
        ("microgravity_fluid_and_ventilation_separation", "eclss_fluid_mechanics", "total_hydroponic_delivery_power_kw", "porous_tube_capillary_loop", vent["microgravity_hydroponic_root_zone"]["total_hydroponic_delivery_power_kw"], "kW", "derived", bflags),
        ("microgravity_fluid_and_ventilation_separation", "eclss_fluid_mechanics", "total_microgravity_fluid_ventilation_kw", "combined_nominal_8ACH", vent["combined_nominal_electrical_overhead"]["total_microgravity_fluid_ventilation_kw"], "kW", "derived", bflags),
    ])
    # Ledger 5
    for s in shld["shielding_mass_matrix"]:
        if s["material_id"] == "water":
            rows.append((
                "radiation_shielding_and_dose_budget", "radiation_and_structure",
                "shielding_mass_kg", f"{s['geometry_id']}@{s['areal_density_g_per_cm2']}g/cm2",
                s["shielding_mass_kg"], "kg", "derived", bflags,
            ))
    for d in shld["illustrative_dose_budget"]:
        rows.append((
            "radiation_shielding_and_dose_budget", "radiation_and_structure",
            "illustrative_annual_total_with_one_spe_msv", f"{d['areal_density_g_per_cm2']}g/cm2_water_pe_eq",
            d["illustrative_annual_total_with_one_spe_msv"], "mSv/yr", "declared_assumption", bflags,
        ))
        rows.append((
            "radiation_shielding_and_dose_budget", "radiation_and_structure",
            "years_to_nasa_600_msv_with_one_annual_spe", f"{d['areal_density_g_per_cm2']}g/cm2_water_pe_eq",
            d["years_to_nasa_600_msv_with_one_annual_spe"], "years", "derived", bflags,
        ))

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "ledger_id", "category", "metric_id", "case_label", "value", "unit", "basis_status", "boundary_flags"
    ])
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


# ---------------------------------------------------------------------------
# Strict validator
# ---------------------------------------------------------------------------


def _is_exact_zero_int(value: Any) -> bool:
    return type(value) is int and value == 0


def validate_ledgers_v2(
    doc: Any,
    boundary_doc: dict[str, Any],
    boundary_sha256: str,
    v1_doc: dict[str, Any],
    v1_sha256: str,
) -> list[str]:
    """Validate a ``deep-space-ship-ledgers/2`` document against boundary, v1, and physics invariants."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["document root must be a JSON object"]

    if doc.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA!r}, got {doc.get('schema')!r}")
    if doc.get("variant_id") != EXPECTED_VARIANT_ID:
        errors.append(f"variant_id must be {EXPECTED_VARIANT_ID!r}")
    if doc.get("site_id") != EXPECTED_SITE_ID:
        errors.append(f"site_id must be {EXPECTED_SITE_ID!r}")
    if doc.get("boundary_ref") != BOUNDARY_REL_PATH:
        errors.append(f"boundary_ref must be {BOUNDARY_REL_PATH!r}")
    if doc.get("boundary_sha256") != boundary_sha256:
        errors.append("boundary_sha256 mismatch")
    if doc.get("v1_ledgers_ref") != V1_LEDGERS_REL_PATH:
        errors.append(f"v1_ledgers_ref must be {V1_LEDGERS_REL_PATH!r}")
    if doc.get("v1_ledgers_sha256") != v1_sha256:
        errors.append("v1_ledgers_sha256 mismatch")

    required_ids = [item["id"] for item in boundary_doc.get("missing_physical_ledgers", [])]
    if doc.get("ledgers_total_required") != 5 or len(required_ids) != 5:
        errors.append("ledgers_total_required must be 5")
    if doc.get("ledgers_present") != 5:
        errors.append(f"ledgers_present must be 5, got {doc.get('ledgers_present')!r}")
    if doc.get("implemented_ledgers") != required_ids:
        errors.append("implemented_ledgers must match all 5 boundary ledger IDs")
    if doc.get("still_missing") != []:
        errors.append("still_missing must be empty []")

    # Mandatory non-readiness & comparative boundary flags
    if doc.get("boundary_ledgers_complete") is not True:
        errors.append("boundary_ledgers_complete must be true")
    if doc.get("comparative_ledger_ready") is not True:
        errors.append("comparative_ledger_ready must be true")
    if doc.get("physical_flight_ready") is not False:
        errors.append("physical_flight_ready must be false")
    if doc.get("habitability_assessed") is not False:
        errors.append("habitability_assessed must be false")
    if doc.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")
    if doc.get("synthetic") is not True:
        errors.append("synthetic must be true")

    cb = doc.get("comparison_boundary")
    if not isinstance(cb, dict):
        errors.append("comparison_boundary must be an object")
    else:
        for false_flag in ("may_enter_site_comparison", "may_enter_shared_bus_dispatch", "may_export_support_interface"):
            if cb.get(false_flag) is not False:
                errors.append(f"comparison_boundary.{false_flag} must be false")
        if cb.get("may_enter_comparative_operations_scenario") is not True:
            errors.append("comparison_boundary.may_enter_comparative_operations_scenario must be true")

    ledgers = doc.get("ledgers")
    if not isinstance(ledgers, dict) or set(ledgers.keys()) != set(IMPLEMENTED_LEDGER_IDS):
        errors.append("ledgers must contain all 5 required ledger keys")
        return errors

    # --- Ledger 1 parity & Stefan-Boltzmann validation ---
    rad = ledgers["deep_space_radiator_sink"]
    v1_rad = v1_doc["ledgers"]["deep_space_radiator_sink"]
    if not _is_exact_zero_int(rad.get("planetary_conduction_w")):
        errors.append("deep_space_radiator_sink.planetary_conduction_w must be exact int 0")
    if rad.get("stefan_boltzmann_sigma_exact_str") != STEFAN_BOLTZMANN_SIGMA_STR:
        errors.append("stefan_boltzmann_sigma_exact_str mismatch")
    try:
        p_rad = rad["declared_parameters"]
        eps = to_decimal(p_rad["emissivity"])
        area = to_decimal(p_rad["nominal_radiator_area_m2"])
        t_r = to_decimal(p_rad["radiator_temperature_k"])
        q_load_w = to_decimal(rad["heat_load_reference"]["primary_heat_load_w"])
        v1_cases = {c["case_id"]: c for c in v1_rad["sink_temperature_sensitivity"]}
        prev_t = None
        for idx, case in enumerate(rad["sink_temperature_sensitivity"]):
            t_s = to_decimal(case["sink_temperature_k"])
            if prev_t is not None and t_s <= prev_t:
                errors.append(f"radiator sensitivity[{idx}] sink_temperature_k must strictly increase")
            prev_t = t_s
            flux = radiative_flux_w_per_m2(eps, t_r, t_s)
            q_nom = radiative_heat_rejection_w(eps, area, t_r, t_s)
            a_req = required_radiator_area_m2(q_load_w, eps, t_r, t_s)
            if abs(to_decimal(case["net_radiative_flux_w_per_m2"]) - flux) > Decimal("1e-5"):
                errors.append(f"radiator sensitivity[{idx}] flux mismatch")
            if abs(to_decimal(case["nominal_rejected_w"]) - q_nom) > Decimal("1e-4"):
                errors.append(f"radiator sensitivity[{idx}] nominal_rejected_w mismatch")
            if abs(to_decimal(case["required_area_m2"]) - a_req) > Decimal("1e-5"):
                errors.append(f"radiator sensitivity[{idx}] required_area_m2 mismatch")
            if case["case_id"] in v1_cases and case["required_area_m2"] != v1_cases[case["case_id"]]["required_area_m2"]:
                errors.append(f"radiator sensitivity[{idx}] diverged from v1 required_area_m2")
    except (KeyError, TypeError, DeepSpaceLedgerV2Error) as exc:
        errors.append(f"deep_space_radiator_sink invalid: {exc}")

    # --- Ledger 2 exact zero ISRU & reserve-day validation ---
    isru = ledgers["zero_local_isru_collection"]
    for zf in ("local_water_l_per_hour", "local_o2_kg_per_hour", "local_regolith_kg_per_hour"):
        if not _is_exact_zero_int(isru.get(zf)):
            errors.append(f"zero_local_isru_collection.{zf} must be exact int 0")
    try:
        w_tank = to_decimal(isru["declared_tank_reserves"]["tanked_water_kg"])
        o_tank = to_decimal(isru["declared_tank_reserves"]["tanked_o2_kg"])
        w_day = to_decimal(isru["demand_reference"]["water_l_per_day_24_residents_total"])
        o_day = to_decimal(isru["demand_reference"]["o2_kg_per_day_24_residents"])
        for idx, case in enumerate(isru["water_reserve_sensitivity"]):
            net_w, days_w = compute_tanked_reserve_days(w_tank, w_day, case["recovery_fraction"])
            if abs(to_decimal(case["net_water_drawdown_l_per_day"]) - net_w) > Decimal("1e-5"):
                errors.append(f"water_reserve_sensitivity[{idx}] drawdown mismatch")
            if abs(to_decimal(case["reserve_days"]) - days_w) > Decimal("1e-5"):
                errors.append(f"water_reserve_sensitivity[{idx}] reserve_days mismatch")
        for idx, case in enumerate(isru["o2_reserve_sensitivity"]):
            net_o, days_o = compute_tanked_reserve_days(o_tank, o_day, case["recovery_fraction"])
            if abs(to_decimal(case["reserve_days"]) - days_o) > Decimal("1e-5"):
                errors.append(f"o2_reserve_sensitivity[{idx}] reserve_days mismatch")
    except (KeyError, TypeError, DeepSpaceLedgerV2Error) as exc:
        errors.append(f"zero_local_isru_collection invalid: {exc}")

    # --- Ledger 3 Tsiolkovsky & mass manifest validation ---
    prop = ledgers["tanked_propellant_and_consumable_resupply_mass"]
    if prop.get("standard_gravity_g0_exact_str") != STANDARD_GRAVITY_G0_STR:
        errors.append("standard_gravity_g0_exact_str must be '9.80665'")
    try:
        man = prop["dry_mass_manifest"]
        items = man["items"]
        items_by_id = {it["item_id"]: to_decimal(it["mass_kg"]) for it in items}
        m_dry = to_decimal(man["total_dry_mass_m_dry_kg"])
        if sum(items_by_id.values(), Decimal("0")) != m_dry:
            errors.append("dry_mass_manifest item sum != total_dry_mass_m_dry_kg")
        if items_by_id.get("tanked_water_consumable_kg") != w_tank:
            errors.append("dry_mass_manifest tanked_water_consumable_kg != Ledger 2 tanked_water_kg")
        if items_by_id.get("tanked_o2_consumable_kg") != o_tank:
            errors.append("dry_mass_manifest tanked_o2_consumable_kg != Ledger 2 tanked_o2_kg")
        if len(prop["propellant_sensitivity"]) != 9:
            errors.append("propellant_sensitivity must have 9 (3 modes x 3 delta-v) cases")
        for idx, case in enumerate(prop["propellant_sensitivity"]):
            ratio, m_wet, m_prop, pfrac = tsiolkovsky_masses(m_dry, case["delta_v_km_s"], case["isp_s"])
            if abs(to_decimal(case["mass_ratio_wet_over_dry"]) - ratio) > Decimal("1e-5"):
                errors.append(f"propellant_sensitivity[{idx}] mass_ratio mismatch")
            if abs(to_decimal(case["wet_mass_kg"]) - m_wet) > Decimal("1e-2"):
                errors.append(f"propellant_sensitivity[{idx}] wet_mass_kg mismatch")
            if abs(to_decimal(case["propellant_mass_kg"]) - m_prop) > Decimal("1e-2"):
                errors.append(f"propellant_sensitivity[{idx}] propellant_mass_kg mismatch")
            if abs(to_decimal(case["propellant_mass_fraction"]) - pfrac) > Decimal("1e-5"):
                errors.append(f"propellant_sensitivity[{idx}] propellant_mass_fraction mismatch")
        for idx, dm in enumerate(prop["docking_resupply_manifests"]):
            sub = (
                to_decimal(dm["water_makeup_kg"])
                + to_decimal(dm["o2_makeup_kg"])
                + to_decimal(dm["dry_food_kg"])
                + to_decimal(dm["spares_and_filters_kg"])
            )
            tare = sub * to_decimal(dm["packaging_and_transfer_tare_fraction"])
            if abs(to_decimal(dm["net_consumables_subtotal_kg"]) - sub) > Decimal("1e-4"):
                errors.append(f"docking_resupply_manifests[{idx}] subtotal mismatch")
            if abs(to_decimal(dm["total_docking_cargo_manifest_kg"]) - (sub + tare)) > Decimal("1e-4"):
                errors.append(f"docking_resupply_manifests[{idx}] total mismatch")
    except (KeyError, TypeError, DeepSpaceLedgerV2Error) as exc:
        errors.append(f"tanked_propellant_and_consumable_resupply_mass invalid: {exc}")

    # --- Ledger 4 microgravity fluid & ventilation validation ---
    vent = ledgers["microgravity_fluid_and_ventilation_separation"]
    if not _is_exact_zero_int(vent.get("natural_convection_buoyancy_g")):
        errors.append("microgravity_fluid_and_ventilation_separation.natural_convection_buoyancy_g must be int 0")
    try:
        fv = vent["forced_cabin_ventilation"]
        v_hab = to_decimal(fv["habitable_volume_m3"])
        res = int(fv["residents"])
        dp_pa = to_decimal(fv["blower_pressure_drop_pa"])
        eta = to_decimal(fv["blower_efficiency"])
        prev_ach = None
        for idx, vc in enumerate(fv["ach_sensitivity"]):
            ach = to_decimal(vc["air_changes_per_hour"])
            if prev_ach is not None and ach <= prev_ach:
                errors.append(f"ach_sensitivity[{idx}] ACH must strictly increase")
            prev_ach = ach
            q_h, q_min, per_res, p_kw, kwh_day = compute_forced_ventilation_case(v_hab, res, ach, dp_pa, eta)
            if abs(to_decimal(vc["cabin_airflow_m3_per_min"]) - q_min) > Decimal("1e-4"):
                errors.append(f"ach_sensitivity[{idx}] cabin_airflow_m3_per_min mismatch")
            if abs(to_decimal(vc["per_resident_airflow_m3_per_min"]) - per_res) > Decimal("1e-4"):
                errors.append(f"ach_sensitivity[{idx}] per_resident_airflow_m3_per_min mismatch")
            if abs(to_decimal(vc["blower_power_kw"]) - p_kw) > Decimal("1e-5"):
                errors.append(f"ach_sensitivity[{idx}] blower_power_kw mismatch")
            if abs(to_decimal(vc["blower_energy_kwh_per_day"]) - kwh_day) > Decimal("1e-4"):
                errors.append(f"ach_sensitivity[{idx}] blower_energy_kwh_per_day mismatch")

        sep = vent["rotary_two_phase_separator"]
        sep_sum = (
            to_decimal(sep["habitat_condensate_and_wastewater_l_per_day"])
            + to_decimal(sep["hydroponic_transpiration_and_return_l_per_day"])
            + to_decimal(sep["biolab_aqueous_return_l_per_day"])
        )
        if abs(sep_sum - w_day) > Decimal("1e-5") or abs(to_decimal(sep["total_two_phase_throughput_l_per_day"]) - w_day) > Decimal("1e-5"):
            errors.append("rotary_two_phase_separator throughput must match 24-resident water load")

        hy = vent["microgravity_hydroponic_root_zone"]
        s_min = to_decimal(hy["matric_suction_min_kpa"])
        s_nom = to_decimal(hy["matric_suction_nominal_kpa"])
        s_max = to_decimal(hy["matric_suction_max_kpa"])
        s_bub = to_decimal(hy["porous_tube_bubble_point_kpa"])
        if not (Decimal("0") < s_min < s_nom < s_max < s_bub):
            errors.append("microgravity hydroponic matric-suction bounds out of order")
    except (KeyError, TypeError, DeepSpaceLedgerV2Error) as exc:
        errors.append(f"microgravity_fluid_and_ventilation_separation invalid: {exc}")

    # --- Ledger 5 radiation shielding & dose budget validation ---
    shld = ledgers["radiation_shielding_and_dose_budget"]
    if shld.get("is_radiation_transport_simulation") is not False:
        errors.append("radiation_shielding_and_dose_budget.is_radiation_transport_simulation must be false")
    if shld.get("areal_density_conversion_kg_per_m2_per_g_cm2") != 10:
        errors.append("areal_density_conversion_kg_per_m2_per_g_cm2 must be 10")
    try:
        gref = shld["geometry_reference"]
        if abs(to_decimal(gref["habitable_cylinder"]["volume_m3"]) - v_hab) > Decimal("1e-4"):
            errors.append("Ledger 5 habitable_cylinder.volume_m3 must match Ledger 4 habitable_volume_m3")
        if to_decimal(shld["reference_benchmarks"]["nasa_career_effective_dose_limit_msv"]) != NASA_CAREER_LIMIT_MSV:
            errors.append("nasa_career_effective_dose_limit_msv must be 600")
        for idx, row in enumerate(shld["shielding_mass_matrix"]):
            area_m2 = to_decimal(row["surface_area_m2"])
            areal_g = to_decimal(row["areal_density_g_per_cm2"])
            rho = to_decimal(row["bulk_density_g_per_cm3"])
            expected_kg_m2, expected_mass, expected_thick = compute_shielding_shell(area_m2, areal_g, rho)
            if abs(to_decimal(row["areal_density_kg_per_m2"]) - expected_kg_m2) > Decimal("1e-5"):
                errors.append(f"shielding_mass_matrix[{idx}] areal_density_kg_per_m2 mismatch")
            if abs(to_decimal(row["shielding_mass_kg"]) - expected_mass) > Decimal("1e-1"):
                errors.append(f"shielding_mass_matrix[{idx}] mass conservation mismatch")
            if abs(to_decimal(row["wall_thickness_cm"]) - expected_thick) > Decimal("1e-4"):
                errors.append(f"shielding_mass_matrix[{idx}] wall_thickness_cm mismatch")
        for idx, dc in enumerate(shld["illustrative_dose_budget"]):
            gcr_yr = to_decimal(dc["illustrative_gcr_effective_dose_msv_per_year"])
            spe_ev = to_decimal(dc["illustrative_spe_storm_shelter_dose_msv_per_event"])
            ann = gcr_yr + spe_ev
            if abs(to_decimal(dc["illustrative_annual_total_with_one_spe_msv"]) - ann) > Decimal("1e-5"):
                errors.append(f"illustrative_dose_budget[{idx}] annual total mismatch")
            if abs(to_decimal(dc["years_to_nasa_600_msv_with_one_annual_spe"]) - (NASA_CAREER_LIMIT_MSV / ann)) > Decimal("1e-5"):
                errors.append(f"illustrative_dose_budget[{idx}] years_to_nasa_600 mismatch")
    except (KeyError, TypeError, DeepSpaceLedgerV2Error) as exc:
        errors.append(f"radiation_shielding_and_dose_budget invalid: {exc}")

    return errors


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


def _cmd_emit(args: argparse.Namespace) -> int:
    out_path = Path(args.out)
    csv_path = Path(args.csv_out)
    try:
        _check_safe_output_path(out_path)
        _check_safe_output_path(csv_path)
        doc = build_deep_space_ledgers_v2(
            boundary_path=Path(args.boundary),
            v1_path=Path(args.v1_ledgers),
            multisite_balance_path=Path(args.multisite_balance),
            atmosphere_path=Path(args.atmosphere),
            thermal_path=Path(args.thermal),
            subsurface_path=Path(args.subsurface),
            iss_fixture_path=Path(args.iss_fixture),
        )
        json_payload = canonical_json_bytes(doc)
        csv_payload = build_summary_csv_bytes(doc)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(json_payload)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        csv_path.write_bytes(csv_payload)
    except (OSError, DeepSpaceLedgerV2Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {out_path} ({len(json_payload)} bytes, sha256={sha256_bytes(json_payload)})")
    print(f"Wrote {csv_path} ({len(csv_payload)} bytes, sha256={sha256_bytes(csv_payload)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    target_path = Path(args.file)
    csv_path = Path(args.csv_file)
    boundary_path = Path(args.boundary)
    v1_path = Path(args.v1_ledgers)
    try:
        boundary_doc, boundary_sha, _ = extract_boundary_metadata(boundary_path)
        v1_doc, v1_sha = extract_v1_metadata(v1_path)
        rebuilt = build_deep_space_ledgers_v2(
            boundary_path=boundary_path,
            v1_path=v1_path,
            multisite_balance_path=Path(args.multisite_balance),
            atmosphere_path=Path(args.atmosphere),
            thermal_path=Path(args.thermal),
            subsurface_path=Path(args.subsurface),
            iss_fixture_path=Path(args.iss_fixture),
        )
        rebuilt_json = canonical_json_bytes(rebuilt)
        rebuilt_csv = build_summary_csv_bytes(rebuilt)
        committed_obj, committed_json = load_strict_json(target_path)
        committed_csv = csv_path.read_bytes()
    except (OSError, DeepSpaceLedgerV2Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    json_sha = sha256_bytes(committed_json)
    csv_sha = sha256_bytes(committed_csv)
    if args.expect_sha256 is not None:
        exp = args.expect_sha256.lower()
        if not SHA256_RE.match(exp):
            print(f"ERROR: --expect-sha256 must be 64 lowercase hex chars: {args.expect_sha256!r}", file=sys.stderr)
            return 2
        if json_sha != exp:
            print(f"SHA256 MISMATCH: {target_path} (committed={json_sha}, expected={exp})", file=sys.stderr)
            return 2
    if args.expect_csv_sha256 is not None:
        exp_csv = args.expect_csv_sha256.lower()
        if not SHA256_RE.match(exp_csv):
            print(f"ERROR: --expect-csv-sha256 must be 64 lowercase hex chars: {args.expect_csv_sha256!r}", file=sys.stderr)
            return 2
        if csv_sha != exp_csv:
            print(f"SHA256 MISMATCH: {csv_path} (committed={csv_sha}, expected={exp_csv})", file=sys.stderr)
            return 2

    if rebuilt_json != committed_json:
        print(
            f"DRIFT: {target_path} differs from re-emitted bytes "
            f"(committed={json_sha}, rebuilt={sha256_bytes(rebuilt_json)})",
            file=sys.stderr,
        )
        return 2
    if rebuilt_csv != committed_csv:
        print(
            f"DRIFT: {csv_path} differs from re-emitted bytes "
            f"(committed={csv_sha}, rebuilt={sha256_bytes(rebuilt_csv)})",
            file=sys.stderr,
        )
        return 2

    errors = validate_ledgers_v2(committed_obj, boundary_doc, boundary_sha, v1_doc, v1_sha)
    if errors:
        print(f"INVALID: {target_path}", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2

    print(
        f"OK: {target_path} ({len(committed_json)} bytes, sha256={json_sha}), "
        f"{csv_path} ({len(committed_csv)} bytes, sha256={csv_sha}), "
        f"ledgers_present={committed_obj['ledgers_present']}/{committed_obj['ledgers_total_required']}, "
        f"physical_flight_ready={committed_obj['physical_flight_ready']}"
    )
    return 0


def _add_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--boundary", default=str(DEFAULT_BOUNDARY_PATH))
    parser.add_argument("--v1-ledgers", default=str(DEFAULT_V1_PATH))
    parser.add_argument("--multisite-balance", default=str(DEFAULT_MULTISITE_BALANCE_PATH))
    parser.add_argument("--atmosphere", default=str(DEFAULT_ATMOSPHERE_PATH))
    parser.add_argument("--thermal", default=str(DEFAULT_THERMAL_PATH))
    parser.add_argument("--subsurface", default=str(DEFAULT_SUBSURFACE_PATH))
    parser.add_argument("--iss-fixture", default=str(DEFAULT_ISS_FIXTURE_PATH))


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for deep_space_ledgers_v2.py."""
    parser = argparse.ArgumentParser(
        description="Emit and check complete 5/5 synthetic deep-space physical ledgers (deep-space-ship-ledgers/2)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser("emit", help="Emit canonical deep-space-ship-ledgers/2 JSON and companion CSV.")
    p_emit.add_argument("--out", default=str(DEFAULT_OUT_PATH))
    p_emit.add_argument("--csv-out", default=str(DEFAULT_CSV_OUT_PATH))
    _add_source_args(p_emit)
    p_emit.set_defaults(func=_cmd_emit)

    p_chk = sub.add_parser("check", help="Re-emit in memory and verify byte-exact JSON/CSV equality and physics invariants.")
    p_chk.add_argument("--file", default=str(DEFAULT_OUT_PATH))
    p_chk.add_argument("--csv-file", default=str(DEFAULT_CSV_OUT_PATH))
    p_chk.add_argument("--expect-sha256", default=None)
    p_chk.add_argument("--expect-csv-sha256", default=None)
    _add_source_args(p_chk)
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
