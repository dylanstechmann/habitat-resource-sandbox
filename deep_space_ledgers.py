#!/usr/bin/env python3
"""Partial deep-space physical ledgers for the deferred ship-deep-space concept.

Pure-stdlib, deterministic physical-ledger module implementing 2 of the 5
required spacecraft physical ledgers declared in
``examples/spaceship-concept-boundary.json``:

1. ``deep_space_radiator_sink`` — Stefan-Boltzmann radiative heat rejection
   (Q = emissivity * sigma * A * (T_r^4 - T_sink^4)) with exact CODATA sigma
   and deep-space vs sunlit/planetary-albedo effective sink-temperature bounds.
2. ``zero_local_isru_collection`` — identically zero in-situ water, oxygen, and
   regolith collection during deep-space transit, paired with tanked water and
   oxygen reserve-day accounting scaled to the 24-resident settlement-002
   reference population.

AI-assisted personal hobby and learning prototype. All declared radiator
dimensions, coating parameters, tank stocks, and recovery sensitivities are
synthetic and illustrative. The remaining 3 physical ledgers stay unimplemented
and ``deep-space-ship`` / ``ship-deep-space`` remains DEFERRED
(``simulation_ready: false``, ``habitability_assessed: false``,
``sustainability: "not_assessed"``). Not a spacecraft design, mission study,
safety case, or habitability assessment.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA = "deep-space-ship-ledgers/1"
EXPECTED_BOUNDARY_SCHEMA = "synthetic-habitat-spaceship-scope/1"
EXPECTED_VARIANT_ID = "ship-deep-space"
EXPECTED_SITE_ID = "deep-space-ship"
BOUNDARY_REL_PATH = "examples/spaceship-concept-boundary.json"

IMPLEMENTED_LEDGER_IDS: tuple[str, ...] = (
    "deep_space_radiator_sink",
    "zero_local_isru_collection",
)

# CODATA 2018/2022 exact SI Stefan-Boltzmann constant (W / (m^2 * K^4)):
# sigma = 2 * pi^5 * k_B^4 / (15 * h^3 * c^2) = 5.670374419...e-8 W m^-2 K^-4
STEFAN_BOLTZMANN_SIGMA_STR = "5.670374419e-8"
STEFAN_BOLTZMANN_SIGMA = Decimal(STEFAN_BOLTZMANN_SIGMA_STR)
STEFAN_BOLTZMANN_CODATA_SOURCE = (
    "CODATA 2018/2022 exact SI definition (2 * pi^5 * k_B^4 / (15 * h^3 * c^2))"
)

# Synthetic declared radiator parameters (clearly tagged declared_assumption)
DEFAULT_EMISSIVITY = Decimal("0.85")
DEFAULT_NOMINAL_AREA_M2 = Decimal("50")
DEFAULT_RADIATOR_TEMP_K = Decimal("290")  # 16.85 C active thermal-control loop radiator
KELVIN_OFFSET = Decimal("273.15")
DEFAULT_PRIMARY_SINK_TEMP_K = Decimal("50")

# Ordered effective sink-temperature sensitivity cases (K), strictly increasing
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

# Synthetic declared consumable tank reserves (excluding tank dry mass / boil-off / delta-v penalty)
DEFAULT_TANKED_WATER_L = Decimal("12000")
DEFAULT_TANKED_O2_KG = Decimal("2400")
DEFAULT_WATER_DENSITY_KG_PER_L = Decimal("1")

WATER_RECOVERY_CASES: tuple[tuple[str, Decimal, str], ...] = (
    (
        "zero_recovery_conservative",
        Decimal("0"),
        "Conservative open-loop blowdown bound with zero water recycling.",
    ),
    (
        "orbital_fixture_40pct_recovery",
        Decimal("0.40"),
        "Matches recovery_fraction = 0.40 in examples/iss-like-station-resource-exploration.json.",
    ),
    (
        "subsurface_fixture_75pct_recovery",
        Decimal("0.75"),
        "Matches recovery_fraction = 0.75 in examples/subsurface-profiles.json and examples/wastewater-recycling.json.",
    ),
    (
        "high_closure_90pct_sensitivity",
        Decimal("0.90"),
        "Illustrative 90% microgravity condensate+urine recovery sensitivity (two-phase separation remains unmodeled).",
    ),
)

O2_RECOVERY_CASES: tuple[tuple[str, Decimal, str], ...] = (
    (
        "zero_recovery_open_loop",
        Decimal("0"),
        "Conservative open-loop bound with zero CO2-to-O2 chemical or bioregenerative recovery.",
    ),
    (
        "partial_sabatier_50pct",
        Decimal("0.50"),
        "Illustrative 50% O2 recovery via CO2 reduction + water electrolysis (hydrogen mass balance and power penalties unmodeled).",
    ),
    (
        "high_closure_85pct_sensitivity",
        Decimal("0.85"),
        "Illustrative 85% closed-loop O2 recovery upper sensitivity bound (unverified hardware/bioregenerative closure).",
    ),
)

DISCLAIMER = (
    "AI-assisted personal hobby and learning prototype providing 2 of 5 synthetic, "
    "illustrative physical ledgers (deep_space_radiator_sink and "
    "zero_local_isru_collection) referenced against examples/spaceship-concept-boundary.json. "
    "Three required physical ledgers remain unimplemented "
    "(tanked_propellant_and_consumable_resupply_mass, "
    "microgravity_fluid_and_ventilation_separation, and "
    "radiation_shielding_and_dose_budget). Deep-space transit remains explicitly "
    "DEFERRED (simulation_ready=false, habitability_assessed=false, "
    "sustainability=not_assessed). Not a spacecraft design, mission study, "
    "thermal-vacuum qualification, ECLSS sizing, safety case, or habitability assessment."
)
GENERATED_BY_CMD = (
    "python3 -B deep_space_ledgers.py emit --out examples/deep-space-ship-ledgers.json"
)

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_JSON_BYTES = 16 * 1024 * 1024

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_BOUNDARY_PATH = REPO_ROOT / "examples" / "spaceship-concept-boundary.json"
DEFAULT_MULTISITE_BALANCE_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "balance" / "multisite-balance.json"
)
DEFAULT_ATMOSPHERE_PATH = REPO_ROOT / "examples" / "atmosphere-profiles.json"
DEFAULT_THERMAL_PATH = REPO_ROOT / "examples" / "thermal-profiles.json"
DEFAULT_SUBSURFACE_PATH = REPO_ROOT / "examples" / "subsurface-profiles.json"
DEFAULT_ISS_FIXTURE_PATH = REPO_ROOT / "examples" / "iss-like-station-resource-exploration.json"
DEFAULT_OUT_PATH = REPO_ROOT / "examples" / "deep-space-ship-ledgers.json"


class DeepSpaceLedgerError(ValueError):
    """Raised when a deep-space ledger input, physics parameter, or document is invalid."""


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
            raise DeepSpaceLedgerError(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def _reject_nonfinite_constant(token: str) -> Any:
    raise DeepSpaceLedgerError(f"non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    """Read and strictly parse a bounded UTF-8 JSON file."""
    raw = path.read_bytes()
    if len(raw) > MAX_JSON_BYTES:
        raise DeepSpaceLedgerError(f"JSON file exceeds {MAX_JSON_BYTES} bytes: {path}")
    try:
        obj = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonfinite_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeepSpaceLedgerError(f"invalid JSON in {path}: {exc}") from exc
    return obj, raw


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink():
        raise DeepSpaceLedgerError(f"refusing to write through symlink: {path}")
    for parent in path.parents:
        if parent.is_symlink():
            raise DeepSpaceLedgerError(f"refusing to write through symlink parent: {parent}")


def to_decimal(value: int | float | str | Decimal, field: str = "value") -> Decimal:
    """Convert a finite numeric value or numeric string to Decimal."""
    if isinstance(value, bool):
        raise DeepSpaceLedgerError(f"{field} must be numeric, not bool")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise DeepSpaceLedgerError(f"{field} must be finite, got {value!r}")
        dec = Decimal(str(value))
    elif isinstance(value, str):
        if not value.strip():
            raise DeepSpaceLedgerError(f"{field} must not be blank")
        try:
            dec = Decimal(value)
        except InvalidOperation as exc:
            raise DeepSpaceLedgerError(f"{field} is not a valid decimal: {value!r}") from exc
    else:
        raise DeepSpaceLedgerError(f"{field} must be numeric, got {type(value).__name__}")
    if not dec.is_finite():
        raise DeepSpaceLedgerError(f"{field} must be finite, got {value!r}")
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
    rounded = round_decimal(value, places=places)
    out = float(rounded)
    return 0.0 if out == 0.0 else out


# ---------------------------------------------------------------------------
# Core physical equations (exact Decimal arithmetic)
# ---------------------------------------------------------------------------


def radiative_flux_w_per_m2(
    emissivity: int | float | str | Decimal,
    t_radiator_k: int | float | str | Decimal,
    t_sink_k: int | float | str | Decimal,
) -> Decimal:
    """Compute net Stefan-Boltzmann radiative flux q = eps * sigma * (T_r^4 - T_sink^4) [W/m^2]."""
    eps = to_decimal(emissivity, "emissivity")
    t_r = to_decimal(t_radiator_k, "t_radiator_k")
    t_s = to_decimal(t_sink_k, "t_sink_k")
    if eps <= 0 or eps > 1:
        raise DeepSpaceLedgerError(f"emissivity must be in (0, 1], got {eps}")
    if t_r <= 0:
        raise DeepSpaceLedgerError(f"t_radiator_k must be > 0 K, got {t_r}")
    if t_s < 0:
        raise DeepSpaceLedgerError(f"t_sink_k must be >= 0 K, got {t_s}")
    if t_r <= t_s:
        raise DeepSpaceLedgerError(
            f"radiative heat rejection requires t_radiator_k > t_sink_k (got {t_r} K <= {t_s} K)"
        )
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
        raise DeepSpaceLedgerError(f"area_m2 must be > 0, got {area}")
    return radiative_flux_w_per_m2(emissivity, t_radiator_k, t_sink_k) * area


def required_radiator_area_m2(
    heat_load_w: int | float | str | Decimal,
    emissivity: int | float | str | Decimal,
    t_radiator_k: int | float | str | Decimal,
    t_sink_k: int | float | str | Decimal,
) -> Decimal:
    """Compute required radiator area A_req = Q_load / (eps * sigma * (T_r^4 - T_sink^4)) [m^2]."""
    q_load = to_decimal(heat_load_w, "heat_load_w")
    if q_load <= 0:
        raise DeepSpaceLedgerError(f"heat_load_w must be > 0, got {q_load}")
    flux = radiative_flux_w_per_m2(emissivity, t_radiator_k, t_sink_k)
    return q_load / flux


def compute_tanked_reserve_days(
    tank_stock: int | float | str | Decimal,
    gross_daily_demand: int | float | str | Decimal,
    recovery_fraction: int | float | str | Decimal,
) -> tuple[Decimal, Decimal]:
    """Return (net_daily_drawdown, reserve_days) under zero local ISRU collection.

    Requires ``0 <= recovery_fraction < 1`` (100% lossless closure is disallowed).
    """
    stock = to_decimal(tank_stock, "tank_stock")
    demand = to_decimal(gross_daily_demand, "gross_daily_demand")
    rec = to_decimal(recovery_fraction, "recovery_fraction")
    if stock < 0:
        raise DeepSpaceLedgerError(f"tank_stock must be >= 0, got {stock}")
    if demand <= 0:
        raise DeepSpaceLedgerError(f"gross_daily_demand must be > 0, got {demand}")
    if rec < 0 or rec >= 1:
        raise DeepSpaceLedgerError(f"recovery_fraction must be in [0, 1), got {rec}")
    net_drawdown = demand * (Decimal("1") - rec)
    reserve_days = stock / net_drawdown
    return net_drawdown, reserve_days


# ---------------------------------------------------------------------------
# Source extraction & ledger builders
# ---------------------------------------------------------------------------


def extract_boundary_metadata(boundary_path: Path) -> tuple[dict[str, Any], str, list[dict[str, Any]]]:
    """Load and validate ``examples/spaceship-concept-boundary.json``."""
    doc, raw = load_strict_json(boundary_path)
    if not isinstance(doc, dict):
        raise DeepSpaceLedgerError(f"boundary fixture must be a JSON object: {boundary_path}")
    if doc.get("schema") != EXPECTED_BOUNDARY_SCHEMA:
        raise DeepSpaceLedgerError(
            f"unexpected boundary schema: expected {EXPECTED_BOUNDARY_SCHEMA!r}, got {doc.get('schema')!r}"
        )
    variant = doc.get("deferred_variant")
    if not isinstance(variant, dict) or variant.get("id") != EXPECTED_VARIANT_ID:
        raise DeepSpaceLedgerError(
            f"expected deferred_variant.id == {EXPECTED_VARIANT_ID!r} in {boundary_path}"
        )
    missing = doc.get("missing_physical_ledgers")
    if not isinstance(missing, list) or not missing:
        raise DeepSpaceLedgerError("boundary missing_physical_ledgers must be a non-empty list")
    ids = [item["id"] for item in missing if isinstance(item, dict) and isinstance(item.get("id"), str)]
    if len(ids) != len(missing) or len(set(ids)) != len(ids):
        raise DeepSpaceLedgerError("boundary missing_physical_ledgers must contain unique string IDs")
    for impl_id in IMPLEMENTED_LEDGER_IDS:
        if impl_id not in ids:
            raise DeepSpaceLedgerError(
                f"implemented ledger ID {impl_id!r} not found in {boundary_path}"
            )
    return doc, sha256_bytes(raw), missing


def _find_contributor_value(
    resource_obj: dict[str, Any],
    repo: str,
    direction: str,
) -> Decimal:
    for entry in resource_obj.get("contributors", []):
        if entry.get("repo") == repo and entry.get("direction") == direction:
            if entry.get("value") is None:
                raise DeepSpaceLedgerError(
                    f"expected numeric value for {repo} ({direction}), got null"
                )
            return to_decimal(entry["value"], f"{repo}.{direction}")
    raise DeepSpaceLedgerError(f"missing contributor {repo!r} ({direction}) in multisite balance")


def build_radiator_ledger(
    multisite_balance: dict[str, Any],
    thermal_profiles: dict[str, Any],
    iss_fixture: dict[str, Any],
    *,
    emissivity: Decimal = DEFAULT_EMISSIVITY,
    nominal_area_m2: Decimal = DEFAULT_NOMINAL_AREA_M2,
    t_radiator_k: Decimal = DEFAULT_RADIATOR_TEMP_K,
    primary_t_sink_k: Decimal = DEFAULT_PRIMARY_SINK_TEMP_K,
) -> dict[str, Any]:
    """Build the ``deep_space_radiator_sink`` physical ledger section."""
    residents = int(multisite_balance["population"]["residents"])
    if residents <= 0:
        raise DeepSpaceLedgerError("population.residents must be positive")

    orbital_site = multisite_balance["sites"]["orbital-station"]
    orb_elec = orbital_site["resources"]["electricity_kwh_per_day"]
    orbital_elec_kwh_day = to_decimal(orb_elec["demand_total"], "orbital_station.electricity_demand")
    habitat_base_elec_kwh_day = _find_contributor_value(
        orb_elec, "habitat-resource-sandbox", "demand"
    )

    # Cross-check iss-like-station fixture daily electrical base load (96 kWh/day = 4 kW)
    iss_scenario = iss_fixture["scenarios"][0]
    iss_step_h = to_decimal(iss_scenario["step_hours"], "iss.step_hours")
    iss_daily_kwh = sum(
        (to_decimal(step["load_kw"], "iss.load_kw") * iss_step_h for step in iss_scenario["steps"]),
        Decimal("0"),
    )
    if iss_daily_kwh != habitat_base_elec_kwh_day:
        raise DeepSpaceLedgerError(
            f"iss-like-station base electrical mismatch: {iss_daily_kwh} != {habitat_base_elec_kwh_day}"
        )

    crew_heat_kw_per_person = to_decimal(
        thermal_profiles["settings"]["crew_heat_kw_per_person"], "crew_heat_kw_per_person"
    )
    crew_metabolic_kw = Decimal(residents) * crew_heat_kw_per_person
    crew_metabolic_w = crew_metabolic_kw * Decimal("1000")

    orbital_elec_kw = orbital_elec_kwh_day / Decimal("24")
    orbital_elec_w = orbital_elec_kw * Decimal("1000")
    habitat_base_kw = habitat_base_elec_kwh_day / Decimal("24")
    habitat_base_w = habitat_base_kw * Decimal("1000")

    primary_heat_load_w = orbital_elec_w + crew_metabolic_w
    primary_heat_load_kw = primary_heat_load_w / Decimal("1000")
    habitat_plus_crew_w = habitat_base_w + crew_metabolic_w
    habitat_plus_crew_kw = habitat_plus_crew_w / Decimal("1000")

    def _eval_case(case_id: str, t_sink: Decimal, note: str) -> dict[str, Any]:
        flux = radiative_flux_w_per_m2(emissivity, t_radiator_k, t_sink)
        q_nom_w = radiative_heat_rejection_w(emissivity, nominal_area_m2, t_radiator_k, t_sink)
        q_nom_kw = q_nom_w / Decimal("1000")
        a_req_primary = required_radiator_area_m2(
            primary_heat_load_w, emissivity, t_radiator_k, t_sink
        )
        a_req_base = required_radiator_area_m2(
            habitat_plus_crew_w, emissivity, t_radiator_k, t_sink
        )
        margin_w = q_nom_w - primary_heat_load_w
        margin_kw = margin_w / Decimal("1000")
        return {
            "case_id": case_id,
            "sink_temperature_k": dec_to_float(t_sink),
            "net_radiative_flux_w_per_m2": dec_to_float(flux),
            "nominal_rejected_w": dec_to_float(q_nom_w),
            "nominal_rejected_kw": dec_to_float(q_nom_kw),
            "required_area_m2": dec_to_float(a_req_primary),
            "habitat_base_plus_crew_required_area_m2": dec_to_float(a_req_base),
            "nominal_margin_w": dec_to_float(margin_w),
            "nominal_margin_kw": dec_to_float(margin_kw),
            "sufficient_at_nominal_area": bool(q_nom_w >= primary_heat_load_w),
            "note": note,
        }

    sensitivity = [_eval_case(cid, t_s, note) for cid, t_s, note in SINK_TEMPERATURE_CASES]
    primary_case = next(
        (case for case in sensitivity if Decimal(str(case["sink_temperature_k"])) == primary_t_sink_k),
        None,
    )
    if primary_case is None:
        primary_case = _eval_case(
            "declared_primary_sink",
            primary_t_sink_k,
            "Declared primary deep-space sink temperature case.",
        )

    sunlit_200 = next(
        (case for case in sensitivity if Decimal(str(case["sink_temperature_k"])) == Decimal("200")),
        None,
    )
    sunlit_clause = (
        f" drops below load at T_sink = 200 K (A_req = {sunlit_200['required_area_m2']:.2f} m^2)."
        if sunlit_200 is not None
        else " requires substantially more area at elevated sunlit sink temperatures."
    )
    primary_note_summary = (
        f"a {dec_to_float(nominal_area_m2):g} m^2 radiator sized against "
        f"{dec_to_float(primary_heat_load_kw, 2):.2f} kW at T_sink = "
        f"{dec_to_float(primary_t_sink_k):g} K (A_req = {primary_case['required_area_m2']:.2f} m^2)"
        + sunlit_clause
    )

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
            "emissivity": dec_to_float(emissivity),
            "emissivity_status": "declared_assumption",
            "nominal_radiator_area_m2": dec_to_float(nominal_area_m2),
            "nominal_radiator_area_status": "declared_assumption",
            "radiator_temperature_k": dec_to_float(t_radiator_k),
            "radiator_temperature_c": dec_to_float(t_radiator_k - KELVIN_OFFSET),
            "radiator_temperature_status": "declared_assumption",
            "primary_sink_temperature_k": dec_to_float(primary_t_sink_k),
            "primary_sink_temperature_status": "declared_assumption",
        },
        "albedo_and_view_factor_note": (
            "Unobstructed deep space has a cosmic microwave background temperature of ~2.7 K (2.725 K), "
            "which is an idealized upper bound for heat rejection (view factor F = 1.0, zero absorbed solar "
            "or planetary flux). Practical spacecraft radiators face finite view factors to structural "
            "surfaces and stray solar heating during deep-space cruise (modeled here via a primary declared "
            f"effective sink temperature T_sink = {dec_to_float(primary_t_sink_k):g} K), while sunlit or "
            "near-planet operations add direct solar flux and planetary albedo/infrared backloading that "
            "push effective T_sink into the 200-240 K range. Because Stefan-Boltzmann flux scales as "
            f"(T_r^4 - T_sink^4), {primary_note_summary} Area A represents effective single-sided "
            "radiating area (for an unobstructed double-sided panel, physical panel area is A / 2)."
        ),
        "heat_load_reference": {
            "residents": residents,
            "crew_heat_kw_per_person": dec_to_float(crew_heat_kw_per_person),
            "crew_metabolic_heat_kw": dec_to_float(crew_metabolic_kw),
            "crew_metabolic_heat_w": dec_to_float(crew_metabolic_w),
            "orbital_station_electrical_demand_kwh_per_day": dec_to_float(orbital_elec_kwh_day),
            "orbital_station_electrical_demand_kw": dec_to_float(orbital_elec_kw),
            "orbital_station_electrical_demand_w": dec_to_float(orbital_elec_w),
            "habitat_base_electrical_kwh_per_day": dec_to_float(habitat_base_elec_kwh_day),
            "habitat_base_electrical_kw": dec_to_float(habitat_base_kw),
            "primary_heat_load_kw": dec_to_float(primary_heat_load_kw),
            "primary_heat_load_w": dec_to_float(primary_heat_load_w),
            "habitat_base_plus_crew_heat_load_kw": dec_to_float(habitat_plus_crew_kw),
            "habitat_base_plus_crew_heat_load_w": dec_to_float(habitat_plus_crew_w),
            "primary_heat_load_basis": (
                "Steady-state first-law dissipation of settlement-002 orbital-station total electrical "
                "demand (318.036569 kWh/day / 24 h = 13.251524 kW across all modeled zones) plus "
                "24-resident crew metabolic heat (24 * 0.1 kW = 2.4 kW from examples/thermal-profiles.json) "
                "= 15.651524 kW. The habitat-base-only + 24-crew load (4.0 + 2.4 = 6.4 kW) is also "
                "reported alongside."
            ),
            "source_refs": [
                "examples/settlement-002/balance/multisite-balance.json",
                "examples/thermal-profiles.json",
                "examples/iss-like-station-resource-exploration.json",
            ],
        },
        "primary_case": primary_case,
        "sink_temperature_sensitivity": sensitivity,
        "unmodeled_exclusions": [
            "Two-sided radiator view-factor geometry matrices, fin efficiency, and fluid-loop temperature drop along radiator panels.",
            "Thermal-control loop pumping power, heat-exchanger effectiveness, working-fluid freeze protection, and turndown control.",
            "Transient orbital eclipse/sunlight cycling, coating optical degradation (alpha_s/epsilon aging), and micrometeoroid radiator-tube redundancy.",
        ],
    }


def build_zero_isru_ledger(
    multisite_balance: dict[str, Any],
    atmosphere_profiles: dict[str, Any],
    subsurface_profiles: dict[str, Any],
    iss_fixture: dict[str, Any],
    *,
    tanked_water_l: Decimal = DEFAULT_TANKED_WATER_L,
    tanked_o2_kg: Decimal = DEFAULT_TANKED_O2_KG,
) -> dict[str, Any]:
    """Build the ``zero_local_isru_collection`` physical ledger section."""
    local_water_l_per_hour = 0
    local_o2_kg_per_hour = 0
    local_regolith_kg_per_hour = 0
    assert local_water_l_per_hour == 0
    assert local_o2_kg_per_hour == 0
    assert local_regolith_kg_per_hour == 0

    residents = int(multisite_balance["population"]["residents"])
    if residents <= 0:
        raise DeepSpaceLedgerError("population.residents must be positive")

    # Planetary baseline local water collection from subsurface-profiles.json for contrast
    subsurface_by_id = {p["id"]: p for p in subsurface_profiles["profiles"]}
    earth_local_w = to_decimal(
        subsurface_by_id["earth-underground"]["steps"][0]["local_water_l_per_hour"],
        "earth.local_water_l_per_hour",
    )
    moon_local_w = to_decimal(
        subsurface_by_id["moon-subsurface"]["steps"][0]["local_water_l_per_hour"],
        "moon.local_water_l_per_hour",
    )
    mars_local_w = to_decimal(
        subsurface_by_id["mars-subsurface"]["steps"][0]["local_water_l_per_hour"],
        "mars.local_water_l_per_hour",
    )

    # Water demands from settlement-002 multisite-balance.json
    orbital_water = multisite_balance["sites"]["orbital-station"]["resources"]["water_l_per_day"]
    water_orbital_total_day = to_decimal(orbital_water["demand_total"], "orbital.water_demand_total")
    water_orbital_habitat_day = _find_contributor_value(
        orbital_water, "habitat-resource-sandbox", "demand"
    )
    earth_water = multisite_balance["sites"]["earth-subsurface"]["resources"]["water_l_per_day"]
    water_earth_total_day = to_decimal(earth_water["demand_total"], "earth.water_demand_total")

    # Cross-check iss-like-station habitat water demand (6 L/h * 24 h = 144 L/day)
    iss_scenario = iss_fixture["scenarios"][0]
    iss_step_h = to_decimal(iss_scenario["step_hours"], "iss.step_hours")
    iss_water_day = sum(
        (
            to_decimal(step["demand_l_per_hour"], "iss.demand_l_per_hour") * iss_step_h
            for step in iss_scenario["steps"]
        ),
        Decimal("0"),
    )
    if iss_water_day != water_orbital_habitat_day:
        raise DeepSpaceLedgerError(
            f"iss-like-station water demand mismatch: {iss_water_day} != {water_orbital_habitat_day}"
        )

    water_per_res_total = water_orbital_total_day / Decimal(residents)
    water_per_res_habitat = water_orbital_habitat_day / Decimal(residents)
    water_per_res_earth = water_earth_total_day / Decimal(residents)

    # O2 demand from atmosphere-profiles.json + cross-check with settlement-002 earth-subsurface
    o2_per_person_hour = to_decimal(
        atmosphere_profiles["settings"]["crew_o2_kg_per_person_hour"],
        "crew_o2_kg_per_person_hour",
    )
    o2_per_resident_day = o2_per_person_hour * Decimal("24")
    earth_o2 = multisite_balance["sites"]["earth-subsurface"]["resources"]["oxygen_kg_per_day"]
    earth_module_o2_day = _find_contributor_value(
        earth_o2, "habitat-resource-sandbox", "demand"
    )
    # Single-module earth-underground fixture models 2 crew (24 person-hours per 12h step = 48 p-h/day)
    atm_earth = next(p for p in atmosphere_profiles["profiles"] if p["id"] == "earth-underground")
    earth_fixture_person_hours = sum(
        (to_decimal(step["crew_person_hours"], "crew_person_hours") for step in atm_earth["steps"]),
        Decimal("0"),
    )
    if earth_fixture_person_hours * o2_per_person_hour != earth_module_o2_day:
        raise DeepSpaceLedgerError(
            "atmosphere-profiles.json O2 demand does not reconcile with settlement-002 earth-subsurface"
        )
    o2_24_residents_day = o2_per_resident_day * Decimal(residents)

    tanked_water_kg = tanked_water_l * DEFAULT_WATER_DENSITY_KG_PER_L

    water_sensitivity: list[dict[str, Any]] = []
    water_days_by_case: dict[str, Decimal] = {}
    for cid, rec, note in WATER_RECOVERY_CASES:
        net_tot, days_tot = compute_tanked_reserve_days(tanked_water_l, water_orbital_total_day, rec)
        net_hab, days_hab = compute_tanked_reserve_days(
            tanked_water_l, water_orbital_habitat_day, rec
        )
        water_days_by_case[cid] = days_tot
        water_sensitivity.append(
            {
                "case_id": cid,
                "recovery_fraction": dec_to_float(rec),
                "net_water_drawdown_l_per_day": dec_to_float(net_tot),
                "reserve_days": dec_to_float(days_tot),
                "habitat_only_net_drawdown_l_per_day": dec_to_float(net_hab),
                "habitat_only_reserve_days": dec_to_float(days_hab),
                "note": note,
            }
        )

    o2_sensitivity: list[dict[str, Any]] = []
    o2_days_by_case: dict[str, Decimal] = {}
    for cid, rec, note in O2_RECOVERY_CASES:
        net_o2, days_o2 = compute_tanked_reserve_days(tanked_o2_kg, o2_24_residents_day, rec)
        o2_days_by_case[cid] = days_o2
        o2_sensitivity.append(
            {
                "case_id": cid,
                "recovery_fraction": dec_to_float(rec),
                "net_o2_drawdown_kg_per_day": dec_to_float(net_o2),
                "reserve_days": dec_to_float(days_o2),
                "note": note,
            }
        )

    def _pair_summary(w_case: str, w_rec: Decimal, o_case: str, o_rec: Decimal) -> dict[str, Any]:
        w_days = water_days_by_case[w_case]
        o_days = o2_days_by_case[o_case]
        bound = min(w_days, o_days)
        limiting = "water" if w_days <= o_days else "oxygen"
        return {
            "water_recovery_fraction": dec_to_float(w_rec),
            "o2_recovery_fraction": dec_to_float(o_rec),
            "water_reserve_days": dec_to_float(w_days),
            "o2_reserve_days": dec_to_float(o_days),
            "transit_endurance_bound_days": dec_to_float(bound),
            "limiting_consumable": limiting,
        }

    return {
        "id": "zero_local_isru_collection",
        "category": "resource_supply",
        "status": "implemented_synthetic_ledger",
        "local_water_l_per_hour": local_water_l_per_hour,
        "local_o2_kg_per_hour": local_o2_kg_per_hour,
        "local_regolith_kg_per_hour": local_regolith_kg_per_hour,
        "transit_invariant_note": (
            "During deep-space transit there is no planetary groundwater, ice, atmosphere, or "
            "regolith; local_water_l_per_hour, local_o2_kg_per_hour, and local_regolith_kg_per_hour "
            "are identically zero (== 0). All net water and oxygen losses must be met strictly from "
            "pre-loaded tanked reserves."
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
            "o2_kg_per_day_24_residents": dec_to_float(o2_24_residents_day),
            "o2_single_module_2crew_reference_kg_per_day": dec_to_float(earth_module_o2_day),
            "o2_demand_basis": (
                "Derived from examples/atmosphere-profiles.json crew_o2_kg_per_person_hour "
                "(0.035 kg/(person*h) * 24 h/day = 0.84 kg/(resident*day), reconciling exactly "
                "with settlement-002 earth-subsurface 2-crew single-module demand of 1.68 kg/day), "
                "scaled to 24 settlement-002 residents = 20.16 kg/day."
            ),
            "orbital_organoid_o2_note": (
                "Organoid batch O2 uptake on settlement-002 orbital-station (5.06e-6 kg/day) is "
                "<0.00003% of 24-resident metabolic O2 demand and is excluded from the rounded "
                "metabolic baseline."
            ),
            "water_l_per_day_24_residents_total": dec_to_float(water_orbital_total_day),
            "water_l_per_resident_day_total": dec_to_float(water_per_res_total),
            "water_l_per_day_24_residents_habitat_only": dec_to_float(water_orbital_habitat_day),
            "water_l_per_resident_day_habitat_only": dec_to_float(water_per_res_habitat),
            "water_l_per_day_24_residents_earth_subsurface_ref": dec_to_float(water_earth_total_day),
            "water_l_per_resident_day_earth_subsurface_ref": dec_to_float(water_per_res_earth),
            "water_demand_basis": (
                "Derived from settlement-002 orbital-station multi-zone total water demand "
                "(186.4817 L/day across 24 residents = 7.770071 L/(resident*day): 144.0 L/day "
                "habitat from examples/iss-like-station-resource-exploration.json + 41.9625 L/day "
                "compact orbital hydroponics + 0.5192 L/day bio-lab). The habitat-only subset "
                "(144.0 L/day = 6.0 L/(resident*day)) and earth-subsurface total "
                "(216.8884 L/day = 9.037017 L/(resident*day)) are retained alongside."
            ),
            "source_refs": [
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
            "mass_budget_boundary_note": (
                f"Declared tanked water ({dec_to_float(tanked_water_l):g} L / "
                f"{dec_to_float(tanked_water_kg):g} kg) and oxygen ({dec_to_float(tanked_o2_kg):g} kg) "
                "are synthetic consumable stocks only; tank structural dry mass, cryogenic boil-off, "
                "food/spares mass, docking resupply windows, and delta-v rocket-equation mass penalties "
                "remain unmodeled in tanked_propellant_and_consumable_resupply_mass."
            ),
        },
        "water_reserve_sensitivity": water_sensitivity,
        "o2_reserve_sensitivity": o2_sensitivity,
        "primary_reserve_summary": {
            "conservative_open_loop": _pair_summary(
                "zero_recovery_conservative",
                Decimal("0"),
                "zero_recovery_open_loop",
                Decimal("0"),
            ),
            "water_75pct_open_loop_o2": _pair_summary(
                "subsurface_fixture_75pct_recovery",
                Decimal("0.75"),
                "zero_recovery_open_loop",
                Decimal("0"),
            ),
            "declared_nominal_partial_closure": _pair_summary(
                "subsurface_fixture_75pct_recovery",
                Decimal("0.75"),
                "partial_sabatier_50pct",
                Decimal("0.50"),
            ),
        },
        "unmodeled_exclusions": [
            "Launch/wet/dry mass coupling, cryogenic O2 boil-off, tankage structural mass fraction, and rocket-equation propellant penalties (deferred to tanked_propellant_and_consumable_resupply_mass).",
            "Microgravity phase separation, rotary distillation, urine brine recovery limits, and cabin CO2/O2 mixing fans (deferred to microgravity_fluid_and_ventilation_separation).",
            "Food dry-mass water hydration balance, cabin airlock/leakage gas losses, nitrogen/inert-gas makeup, and EVA consumables.",
        ],
    }


def build_deep_space_ledgers(
    boundary_path: Path = DEFAULT_BOUNDARY_PATH,
    multisite_balance_path: Path = DEFAULT_MULTISITE_BALANCE_PATH,
    atmosphere_path: Path = DEFAULT_ATMOSPHERE_PATH,
    thermal_path: Path = DEFAULT_THERMAL_PATH,
    subsurface_path: Path = DEFAULT_SUBSURFACE_PATH,
    iss_fixture_path: Path = DEFAULT_ISS_FIXTURE_PATH,
) -> dict[str, Any]:
    """Assemble and validate the canonical ``deep-space-ship-ledgers/1`` document."""
    boundary_doc, boundary_sha, boundary_missing = extract_boundary_metadata(boundary_path)
    multisite_balance, multisite_raw = load_strict_json(multisite_balance_path)
    atmosphere_profiles, atmosphere_raw = load_strict_json(atmosphere_path)
    thermal_profiles, thermal_raw = load_strict_json(thermal_path)
    subsurface_profiles, subsurface_raw = load_strict_json(subsurface_path)
    iss_fixture, iss_raw = load_strict_json(iss_fixture_path)

    implemented = list(IMPLEMENTED_LEDGER_IDS)
    still_missing_items = [item for item in boundary_missing if item["id"] not in implemented]
    still_missing = [item["id"] for item in still_missing_items]

    radiator_ledger = build_radiator_ledger(multisite_balance, thermal_profiles, iss_fixture)
    zero_isru_ledger = build_zero_isru_ledger(
        multisite_balance, atmosphere_profiles, subsurface_profiles, iss_fixture
    )

    doc: dict[str, Any] = {
        "schema": SCHEMA,
        "variant_id": EXPECTED_VARIANT_ID,
        "site_id": EXPECTED_SITE_ID,
        "status": "partial_physical_ledgers_deferred",
        "synthetic": True,
        "boundary_ref": BOUNDARY_REL_PATH,
        "boundary_sha256": boundary_sha,
        "source_pins": {
            "examples/spaceship-concept-boundary.json": boundary_sha,
            "examples/settlement-002/balance/multisite-balance.json": sha256_bytes(multisite_raw),
            "examples/atmosphere-profiles.json": sha256_bytes(atmosphere_raw),
            "examples/thermal-profiles.json": sha256_bytes(thermal_raw),
            "examples/subsurface-profiles.json": sha256_bytes(subsurface_raw),
            "examples/iss-like-station-resource-exploration.json": sha256_bytes(iss_raw),
        },
        "ledgers_total_required": len(boundary_missing),
        "ledgers_present": len(implemented),
        "implemented_ledgers": implemented,
        "still_missing": still_missing,
        "simulation_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "comparison_boundary": {
            "may_enter_site_comparison": False,
            "may_enter_shared_bus_dispatch": False,
            "may_export_support_interface": False,
        },
        "disclaimer": DISCLAIMER,
        "generated_by": GENERATED_BY_CMD,
        "ledgers": {
            "deep_space_radiator_sink": radiator_ledger,
            "zero_local_isru_collection": zero_isru_ledger,
        },
        "deferred_ledger_gaps": [
            {
                "id": item["id"],
                "category": item["category"],
                "required_before_simulation": bool(item["required_before_simulation"]),
                "status": "not_implemented",
                "summary": item["summary"],
            }
            for item in still_missing_items
        ],
    }

    errors = validate_ledgers(doc, boundary_doc, boundary_sha)
    if errors:
        raise DeepSpaceLedgerError("built invalid deep-space ledger document: " + "; ".join(errors))
    return doc


# ---------------------------------------------------------------------------
# Strict validator
# ---------------------------------------------------------------------------


def _is_exact_zero_int(value: Any) -> bool:
    return type(value) is int and value == 0


def validate_ledgers(
    doc: Any,
    boundary_doc: dict[str, Any],
    boundary_sha256: str,
) -> list[str]:
    """Validate a ``deep-space-ship-ledgers/1`` document against boundary and physics invariants."""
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
        errors.append(
            f"boundary_sha256 mismatch: expected {boundary_sha256}, got {doc.get('boundary_sha256')!r}"
        )

    required_ids = [item["id"] for item in boundary_doc.get("missing_physical_ledgers", [])]
    expected_implemented = list(IMPLEMENTED_LEDGER_IDS)
    expected_still_missing = [lid for lid in required_ids if lid not in expected_implemented]

    if doc.get("ledgers_total_required") != len(required_ids):
        errors.append(
            f"ledgers_total_required must be {len(required_ids)}, got {doc.get('ledgers_total_required')!r}"
        )
    if doc.get("ledgers_present") != len(expected_implemented):
        errors.append(
            f"ledgers_present must be {len(expected_implemented)}, got {doc.get('ledgers_present')!r}"
        )
    if doc.get("implemented_ledgers") != expected_implemented:
        errors.append(
            f"implemented_ledgers must equal {expected_implemented!r}, got {doc.get('implemented_ledgers')!r}"
        )
    if doc.get("still_missing") != expected_still_missing:
        errors.append(
            f"still_missing must equal {expected_still_missing!r}, got {doc.get('still_missing')!r}"
        )

    # Deferred / non-readiness fail-closed flags
    if doc.get("simulation_ready") is not False:
        errors.append("simulation_ready must be false while physical ledgers remain missing")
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
        for flag in (
            "may_enter_site_comparison",
            "may_enter_shared_bus_dispatch",
            "may_export_support_interface",
        ):
            if cb.get(flag) is not False:
                errors.append(f"comparison_boundary.{flag} must be false")

    for text_field in ("disclaimer", "generated_by"):
        if not isinstance(doc.get(text_field), str) or not doc[text_field].strip():
            errors.append(f"{text_field} must be a non-empty string")

    ledgers = doc.get("ledgers")
    if not isinstance(ledgers, dict) or set(ledgers.keys()) != set(expected_implemented):
        errors.append(f"ledgers must contain exactly keys {expected_implemented!r}")
        return errors

    # --- Validate Ledger 1: deep_space_radiator_sink ---
    rad = ledgers["deep_space_radiator_sink"]
    if not isinstance(rad, dict):
        errors.append("deep_space_radiator_sink must be an object")
    else:
        if rad.get("id") != "deep_space_radiator_sink":
            errors.append("deep_space_radiator_sink.id mismatch")
        if rad.get("stefan_boltzmann_sigma_exact_str") != STEFAN_BOLTZMANN_SIGMA_STR:
            errors.append("stefan_boltzmann_sigma_exact_str must match exact CODATA sigma")
        if rad.get("stefan_boltzmann_sigma_w_per_m2_k4") != float(STEFAN_BOLTZMANN_SIGMA):
            errors.append("stefan_boltzmann_sigma_w_per_m2_k4 must match exact CODATA sigma")
        if not _is_exact_zero_int(rad.get("planetary_conduction_w")):
            errors.append("deep_space_radiator_sink.planetary_conduction_w must be exact integer 0")
        note = rad.get("albedo_and_view_factor_note")
        if not isinstance(note, str) or len(note.strip()) < 40:
            errors.append("deep_space_radiator_sink.albedo_and_view_factor_note must be explanatory")

        params = rad.get("declared_parameters", {})
        hload = rad.get("heat_load_reference", {})
        sens = rad.get("sink_temperature_sensitivity", [])
        if not isinstance(sens, list) or len(sens) < 2:
            errors.append("sink_temperature_sensitivity must contain at least 2 cases")
        else:
            try:
                eps = to_decimal(params["emissivity"], "emissivity")
                area = to_decimal(params["nominal_radiator_area_m2"], "nominal_radiator_area_m2")
                t_r = to_decimal(params["radiator_temperature_k"], "radiator_temperature_k")
                primary_t_sink = to_decimal(
                    params["primary_sink_temperature_k"], "primary_sink_temperature_k"
                )
                q_load_w = to_decimal(hload["primary_heat_load_w"], "primary_heat_load_w")
            except (KeyError, DeepSpaceLedgerError) as exc:
                errors.append(f"radiator parameters invalid: {exc}")
            else:
                def _check_rad_case(label: str, case: Any) -> tuple[Decimal, Decimal] | None:
                    if not isinstance(case, dict):
                        errors.append(f"{label} must be an object")
                        return None
                    try:
                        t_s = to_decimal(case["sink_temperature_k"], f"{label}.sink_temperature_k")
                        flux = radiative_flux_w_per_m2(eps, t_r, t_s)
                        q_nom_w = radiative_heat_rejection_w(eps, area, t_r, t_s)
                        a_req = required_radiator_area_m2(q_load_w, eps, t_r, t_s)
                    except (KeyError, DeepSpaceLedgerError) as exc:
                        errors.append(f"{label} invalid: {exc}")
                        return None
                    if abs(to_decimal(case["net_radiative_flux_w_per_m2"]) - flux) > Decimal("1e-5"):
                        errors.append(f"{label} net_radiative_flux mismatch")
                    if abs(to_decimal(case["nominal_rejected_w"]) - q_nom_w) > Decimal("1e-4"):
                        errors.append(f"{label} nominal_rejected_w mismatch")
                    if abs(to_decimal(case["nominal_rejected_kw"]) - q_nom_w / Decimal("1000")) > Decimal("1e-5"):
                        errors.append(f"{label} nominal_rejected_kw mismatch")
                    if abs(to_decimal(case["required_area_m2"]) - a_req) > Decimal("1e-5"):
                        errors.append(f"{label} required_area_m2 mismatch")
                    if abs(to_decimal(case["nominal_margin_w"]) - (q_nom_w - q_load_w)) > Decimal("1e-4"):
                        errors.append(f"{label} nominal_margin_w mismatch")
                    if case.get("sufficient_at_nominal_area") is not (q_nom_w >= q_load_w):
                        errors.append(f"{label} sufficient_at_nominal_area mismatch")
                    return t_s, a_req

                pcase = rad.get("primary_case")
                p_checked = _check_rad_case("radiator primary_case", pcase)
                if p_checked is not None and p_checked[0] != primary_t_sink:
                    errors.append("radiator primary_case.sink_temperature_k must match declared primary_sink_temperature_k")

                prev_t_sink: Decimal | None = None
                prev_a_req: Decimal | None = None
                for idx, case in enumerate(sens):
                    checked = _check_rad_case(f"radiator sensitivity[{idx}]", case)
                    if checked is None:
                        continue
                    t_s, a_req = checked
                    if prev_t_sink is not None:
                        if t_s <= prev_t_sink:
                            errors.append(f"radiator sensitivity[{idx}] sink_temperature_k must strictly increase")
                        if prev_a_req is not None and a_req <= prev_a_req:
                            errors.append(f"radiator sensitivity[{idx}] required_area_m2 must strictly increase with T_sink")
                    prev_t_sink = t_s
                    prev_a_req = a_req

    # --- Validate Ledger 2: zero_local_isru_collection ---
    isru = ledgers["zero_local_isru_collection"]
    if not isinstance(isru, dict):
        errors.append("zero_local_isru_collection must be an object")
    else:
        if isru.get("id") != "zero_local_isru_collection":
            errors.append("zero_local_isru_collection.id mismatch")
        for zero_field in (
            "local_water_l_per_hour",
            "local_o2_kg_per_hour",
            "local_regolith_kg_per_hour",
        ):
            if not _is_exact_zero_int(isru.get(zero_field)):
                errors.append(f"zero_local_isru_collection.{zero_field} must be identically integer 0")

        try:
            dref = isru["demand_reference"]
            reserves = isru["declared_tank_reserves"]
            w_tank = to_decimal(reserves["tanked_water_l"], "tanked_water_l")
            o_tank = to_decimal(reserves["tanked_o2_kg"], "tanked_o2_kg")
            w_day = to_decimal(dref["water_l_per_day_24_residents_total"], "water_day")
            w_hab_day = to_decimal(dref["water_l_per_day_24_residents_habitat_only"], "water_hab_day")
            o_day = to_decimal(dref["o2_kg_per_day_24_residents"], "o2_day")
            w_sens = isru["water_reserve_sensitivity"]
            o_sens = isru["o2_reserve_sensitivity"]
            p_sum = isru["primary_reserve_summary"]
        except (KeyError, DeepSpaceLedgerError) as exc:
            errors.append(f"zero_local_isru_collection missing/invalid fields: {exc}")
        else:
            for idx, case in enumerate(w_sens):
                try:
                    rec = to_decimal(case["recovery_fraction"])
                    net_w, days_w = compute_tanked_reserve_days(w_tank, w_day, rec)
                    net_hab, days_hab = compute_tanked_reserve_days(w_tank, w_hab_day, rec)
                except (KeyError, DeepSpaceLedgerError) as exc:
                    errors.append(f"water_reserve_sensitivity[{idx}] invalid: {exc}")
                    continue
                if abs(to_decimal(case["net_water_drawdown_l_per_day"]) - net_w) > Decimal("1e-5"):
                    errors.append(f"water_reserve_sensitivity[{idx}] net_water_drawdown mismatch")
                if abs(to_decimal(case["reserve_days"]) - days_w) > Decimal("1e-5"):
                    errors.append(f"water_reserve_sensitivity[{idx}] reserve_days mismatch")
                if abs(to_decimal(case["habitat_only_net_drawdown_l_per_day"]) - net_hab) > Decimal("1e-5"):
                    errors.append(f"water_reserve_sensitivity[{idx}] habitat_only_net_drawdown mismatch")
                if abs(to_decimal(case["habitat_only_reserve_days"]) - days_hab) > Decimal("1e-5"):
                    errors.append(f"water_reserve_sensitivity[{idx}] habitat_only_reserve_days mismatch")
            for idx, case in enumerate(o_sens):
                try:
                    rec = to_decimal(case["recovery_fraction"])
                    net_o, days_o = compute_tanked_reserve_days(o_tank, o_day, rec)
                except (KeyError, DeepSpaceLedgerError) as exc:
                    errors.append(f"o2_reserve_sensitivity[{idx}] invalid: {exc}")
                    continue
                if abs(to_decimal(case["net_o2_drawdown_kg_per_day"]) - net_o) > Decimal("1e-5"):
                    errors.append(f"o2_reserve_sensitivity[{idx}] net_o2_drawdown mismatch")
                if abs(to_decimal(case["reserve_days"]) - days_o) > Decimal("1e-5"):
                    errors.append(f"o2_reserve_sensitivity[{idx}] reserve_days mismatch")
            if isinstance(p_sum, dict):
                for sname, entry in p_sum.items():
                    try:
                        _, wd = compute_tanked_reserve_days(w_tank, w_day, entry["water_recovery_fraction"])
                        _, od = compute_tanked_reserve_days(o_tank, o_day, entry["o2_recovery_fraction"])
                        expected_bound = min(wd, od)
                        expected_lim = "water" if wd <= od else "oxygen"
                    except (KeyError, TypeError, DeepSpaceLedgerError) as exc:
                        errors.append(f"primary_reserve_summary.{sname} invalid: {exc}")
                        continue
                    if abs(to_decimal(entry["transit_endurance_bound_days"]) - expected_bound) > Decimal("1e-5"):
                        errors.append(f"primary_reserve_summary.{sname} transit_endurance_bound_days mismatch")
                    if entry.get("limiting_consumable") != expected_lim:
                        errors.append(f"primary_reserve_summary.{sname} limiting_consumable mismatch")
            else:
                errors.append("zero_local_isru_collection.primary_reserve_summary must be an object")

    # Deferred gaps list must match still_missing
    gaps = doc.get("deferred_ledger_gaps")
    if not isinstance(gaps, list) or [g.get("id") for g in gaps if isinstance(g, dict)] != expected_still_missing:
        errors.append("deferred_ledger_gaps IDs must exactly match still_missing")

    return errors


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


def _cmd_emit(args: argparse.Namespace) -> int:
    out_path = Path(args.out)
    try:
        _check_safe_output_path(out_path)
        doc = build_deep_space_ledgers(
            boundary_path=Path(args.boundary),
            multisite_balance_path=Path(args.multisite_balance),
            atmosphere_path=Path(args.atmosphere),
            thermal_path=Path(args.thermal),
            subsurface_path=Path(args.subsurface),
            iss_fixture_path=Path(args.iss_fixture),
        )
        payload = canonical_json_bytes(doc)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(payload)
    except (OSError, DeepSpaceLedgerError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {out_path} ({len(payload)} bytes, sha256={sha256_bytes(payload)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    target_path = Path(args.file)
    boundary_path = Path(args.boundary)
    try:
        boundary_doc, boundary_sha, _ = extract_boundary_metadata(boundary_path)
        rebuilt = build_deep_space_ledgers(
            boundary_path=boundary_path,
            multisite_balance_path=Path(args.multisite_balance),
            atmosphere_path=Path(args.atmosphere),
            thermal_path=Path(args.thermal),
            subsurface_path=Path(args.subsurface),
            iss_fixture_path=Path(args.iss_fixture),
        )
        rebuilt_bytes = canonical_json_bytes(rebuilt)
        committed_obj, committed_bytes = load_strict_json(target_path)
    except (OSError, DeepSpaceLedgerError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    committed_sha = sha256_bytes(committed_bytes)
    rebuilt_sha = sha256_bytes(rebuilt_bytes)
    if args.expect_sha256 is not None:
        expected = args.expect_sha256.lower()
        if not SHA256_RE.match(expected):
            print(f"ERROR: --expect-sha256 must be 64 lowercase hex chars: {args.expect_sha256!r}", file=sys.stderr)
            return 2
        if committed_sha != expected:
            print(
                f"SHA256 MISMATCH: {target_path} (committed={committed_sha}, expected={expected})",
                file=sys.stderr,
            )
            return 2

    if rebuilt_bytes != committed_bytes:
        print(
            f"DRIFT: {target_path} differs from re-emitted bytes "
            f"(committed={committed_sha}, rebuilt={rebuilt_sha})",
            file=sys.stderr,
        )
        return 2

    errors = validate_ledgers(committed_obj, boundary_doc, boundary_sha)
    if errors:
        print(f"INVALID: {target_path}", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2

    print(
        f"OK: {target_path} ({len(committed_bytes)} bytes, sha256={committed_sha}, "
        f"ledgers_present={committed_obj['ledgers_present']}/{committed_obj['ledgers_total_required']}, "
        f"simulation_ready={committed_obj['simulation_ready']})"
    )
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    target_path = Path(args.file)
    try:
        boundary_doc, boundary_sha, _ = extract_boundary_metadata(Path(args.boundary))
        obj, raw = load_strict_json(target_path)
    except (OSError, DeepSpaceLedgerError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_ledgers(obj, boundary_doc, boundary_sha)
    if errors:
        print(f"INVALID: {target_path}", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2
    print(f"OK: {target_path} ({len(raw)} bytes, sha256={sha256_bytes(raw)})")
    return 0


def _add_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--boundary", default=str(DEFAULT_BOUNDARY_PATH))
    parser.add_argument("--multisite-balance", default=str(DEFAULT_MULTISITE_BALANCE_PATH))
    parser.add_argument("--atmosphere", default=str(DEFAULT_ATMOSPHERE_PATH))
    parser.add_argument("--thermal", default=str(DEFAULT_THERMAL_PATH))
    parser.add_argument("--subsurface", default=str(DEFAULT_SUBSURFACE_PATH))
    parser.add_argument("--iss-fixture", default=str(DEFAULT_ISS_FIXTURE_PATH))


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for deep_space_ledgers.py."""
    parser = argparse.ArgumentParser(
        description="Emit, check, and validate partial deep-space physical ledgers (deep-space-ship-ledgers/1)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser("emit", help="Emit canonical deep-space-ship-ledgers/1 JSON.")
    p_emit.add_argument("--out", default=str(DEFAULT_OUT_PATH))
    _add_source_args(p_emit)
    p_emit.set_defaults(func=_cmd_emit)

    p_chk = sub.add_parser(
        "check",
        help="Re-emit in memory, verify byte-exact equality, optional SHA-256 pin, and physics invariants.",
    )
    p_chk.add_argument("--file", default=str(DEFAULT_OUT_PATH))
    p_chk.add_argument("--expect-sha256", default=None)
    _add_source_args(p_chk)
    p_chk.set_defaults(func=_cmd_check)

    p_val = sub.add_parser("validate", help="Validate a deep-space-ship-ledgers/1 JSON file.")
    p_val.add_argument("file")
    p_val.add_argument("--boundary", default=str(DEFAULT_BOUNDARY_PATH))
    p_val.set_defaults(func=_cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
