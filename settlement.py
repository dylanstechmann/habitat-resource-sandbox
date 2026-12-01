#!/usr/bin/env python3
"""Synthetic settlement-001 cross-repository contract, validator, and balance CLI.

AI-assisted hobby and learning prototype. All numbers are synthetic and
illustrative. Sustainability remains ``not_assessed`` and BG-001..015 remain
UNRESOLVED; no physical, habitation, clinical, biological, agronomic, or
construction readiness is claimed.
"""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

SCENARIO_SCHEMA = "settlement-scenario/1"
CONTRIBUTION_SCHEMA = "settlement-contribution/1"
BALANCE_REPORT_SCHEMA = "settlement-balance-report/1"

VALID_DIRECTIONS = frozenset({"demand", "supply"})
VALID_RESOURCE_STATUSES = frozenset({"derived", "declared_assumption", "not_assessed"})
VALID_SERVICE_DIRECTIONS = frozenset({"provides", "needs"})
VALID_SERVICE_STATUSES = frozenset(
    {"derived", "declared_assumption", "not_assessed", "evidence_only", "planned"}
)

REQUIRED_CONTRIBUTION_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "site",
        "synthetic",
        "resources",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_RESOURCE_KEYS = frozenset(
    {"resource", "direction", "value", "status", "basis", "source_ref"}
)
REQUIRED_SERVICE_KEYS = frozenset(
    {"service_id", "direction", "counterpart_zone", "status", "description"}
)
REQUIRED_DEPENDENCY_KEYS = frozenset({"on_repo", "reason"})

EXTENSION_SERVICE_RE = re.compile(r"^x_[a-z0-9]+(?:_[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-001" / "scenario.json"


class SettlementError(ValueError):
    """Raised when a settlement JSON input fails strict parsing or validation."""


def canonical_json_bytes(obj: Any) -> bytes:
    """Return canonical UTF-8 LF JSON bytes with sorted keys and 2-space indent."""
    text = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SettlementError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> Any:
    raise SettlementError(f"non-finite JSON constant not allowed: {token}")


def load_strict_json(path: Path) -> tuple[Any, bytes]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SettlementError(f"{path}: invalid UTF-8: {exc}") from exc
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as exc:
        raise SettlementError(f"{path}: invalid JSON: {exc}") from exc
    return parsed, raw


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _to_decimal(value: int | float) -> Decimal:
    return Decimal(str(value))


def _decimal_to_float(value: Decimal) -> float:
    return float(round(value, 6))


def _format_num(value: float) -> str:
    d = Decimal(f"{value:.6f}").normalize()
    if d == Decimal(0):
        return "0"
    text = format(d, "f")
    return text


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink():
        raise SettlementError(f"refusing to write through symlink: {path}")
    for parent in path.parents:
        if parent.is_symlink():
            raise SettlementError(f"refusing to write under symlink parent: {parent}")


def validate_scenario(obj: Any) -> list[str]:
    """Validate a settlement-scenario/1 object and return a list of errors."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["scenario root must be a JSON object"]

    required = {
        "schema",
        "scenario_id",
        "synthetic",
        "disclaimer",
        "horizon_days",
        "sites",
        "default_site",
        "population",
        "resources",
        "zones",
        "services",
    }
    missing = sorted(required - set(obj.keys()))
    if missing:
        errors.append(f"scenario missing required keys: {', '.join(missing)}")
    if obj.get("schema") != SCENARIO_SCHEMA:
        errors.append(f"scenario.schema must be {SCENARIO_SCHEMA!r}")
    if not _is_non_empty_str(obj.get("scenario_id")):
        errors.append("scenario.scenario_id must be a non-empty string")
    if obj.get("synthetic") is not True:
        errors.append("scenario.synthetic must be true")
    if not _is_non_empty_str(obj.get("disclaimer")):
        errors.append("scenario.disclaimer must be a non-empty string")
    horizon = obj.get("horizon_days")
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon <= 0:
        errors.append("scenario.horizon_days must be a positive integer")

    sites = obj.get("sites")
    if not isinstance(sites, list) or not sites or not all(_is_non_empty_str(s) for s in sites):
        errors.append("scenario.sites must be a non-empty list of strings")
    elif len(set(sites)) != len(sites):
        errors.append("scenario.sites must not contain duplicates")
    elif obj.get("default_site") not in sites:
        errors.append("scenario.default_site must be in scenario.sites")

    pop = obj.get("population")
    if (
        not isinstance(pop, dict)
        or not isinstance(pop.get("residents"), int)
        or isinstance(pop.get("residents"), bool)
        or pop["residents"] <= 0
    ):
        errors.append("scenario.population.residents must be a positive integer")

    resources = obj.get("resources")
    if (
        not isinstance(resources, list)
        or not resources
        or not all(_is_non_empty_str(r) for r in resources)
    ):
        errors.append("scenario.resources must be a non-empty list of strings")
    elif len(set(resources)) != len(resources):
        errors.append("scenario.resources must not contain duplicates")

    zones = obj.get("zones")
    zone_ids: set[str] = set()
    seen_repos: set[str] = set()
    if not isinstance(zones, list) or not zones:
        errors.append("scenario.zones must be a non-empty list")
    else:
        for idx, zone in enumerate(zones):
            if not isinstance(zone, dict):
                errors.append(f"scenario.zones[{idx}] must be an object")
                continue
            zid = zone.get("zone_id")
            if not _is_non_empty_str(zid):
                errors.append(f"scenario.zones[{idx}].zone_id must be a non-empty string")
            elif zid in zone_ids:
                errors.append(f"duplicate scenario zone_id: {zid!r}")
            else:
                zone_ids.add(zid)
            if not _is_non_empty_str(zone.get("title")):
                errors.append(f"scenario.zones[{idx}].title must be a non-empty string")
            repos = zone.get("repos")
            if (
                not isinstance(repos, list)
                or not repos
                or not all(_is_non_empty_str(r) for r in repos)
            ):
                errors.append(f"scenario.zones[{idx}].repos must be a non-empty list of strings")
            else:
                for repo in repos:
                    if repo in seen_repos:
                        errors.append(f"duplicate repo across scenario zones: {repo!r}")
                    seen_repos.add(repo)

    services = obj.get("services")
    service_ids: set[str] = set()
    if not isinstance(services, list) or not services:
        errors.append("scenario.services must be a non-empty list")
    else:
        for idx, svc in enumerate(services):
            if not isinstance(svc, dict):
                errors.append(f"scenario.services[{idx}] must be an object")
                continue
            sid = svc.get("service_id")
            if not _is_non_empty_str(sid):
                errors.append(f"scenario.services[{idx}].service_id must be a non-empty string")
            elif sid in service_ids:
                errors.append(f"duplicate scenario service_id: {sid!r}")
            else:
                service_ids.add(sid)
            pzone = svc.get("provider_zone")
            if pzone not in zone_ids:
                errors.append(
                    f"scenario.services[{idx}].provider_zone {pzone!r} is not a declared zone_id"
                )
            if not _is_non_empty_str(svc.get("description")):
                errors.append(f"scenario.services[{idx}].description must be a non-empty string")

    return errors


def load_scenario(path: Path) -> tuple[dict[str, Any], str]:
    obj, raw = load_strict_json(path)
    errors = validate_scenario(obj)
    if errors:
        raise SettlementError("invalid scenario:\n- " + "\n- ".join(errors))
    return obj, sha256_bytes(raw)


def validate_contribution(
    obj: Any,
    scenario: dict[str, Any],
    expected_scenario_sha256: str,
) -> list[str]:
    """Validate a settlement-contribution/1 object against a loaded scenario."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["contribution root must be a JSON object"]

    keys = set(obj.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if obj.get("schema") != CONTRIBUTION_SCHEMA:
        errors.append(f"schema must be {CONTRIBUTION_SCHEMA!r}, got {obj.get('schema')!r}")
    if obj.get("scenario_id") != scenario["scenario_id"]:
        errors.append(
            f"scenario_id must be {scenario['scenario_id']!r}, got {obj.get('scenario_id')!r}"
        )

    sha = obj.get("scenario_sha256")
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        errors.append("scenario_sha256 must be a 64-character lowercase hex string")
    elif sha != expected_scenario_sha256:
        errors.append(
            f"scenario_sha256 mismatch: expected {expected_scenario_sha256}, got {sha}"
        )

    if obj.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")

    zone_map = {z["zone_id"]: set(z["repos"]) for z in scenario["zones"]}
    zone_id = obj.get("zone_id")
    repo = obj.get("repo")
    if not _is_non_empty_str(zone_id) or zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    if not _is_non_empty_str(repo):
        errors.append("repo must be a non-empty string")
    elif zone_id in zone_map and repo not in zone_map[zone_id]:
        errors.append(
            f"repo {repo!r} is not listed under zone {zone_id!r} "
            f"(expected one of {sorted(zone_map[zone_id])})"
        )

    site = obj.get("site")
    if site not in scenario["sites"]:
        errors.append(f"site {site!r} is not in scenario.sites {scenario['sites']}")

    if not _is_non_empty_str(obj.get("generated_by")):
        errors.append("generated_by must be a non-empty string")

    # Resources validation
    canonical_resources = list(scenario["resources"])
    canonical_resource_set = set(canonical_resources)
    resources = obj.get("resources")
    seen_resources: set[str] = set()
    seen_res_dir: set[tuple[str, str]] = set()
    if not isinstance(resources, list):
        errors.append("resources must be a list")
    else:
        for idx, entry in enumerate(resources):
            prefix = f"resources[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            ekeys = set(entry.keys())
            emissing = sorted(REQUIRED_RESOURCE_KEYS - ekeys)
            eextra = sorted(ekeys - REQUIRED_RESOURCE_KEYS)
            if emissing:
                errors.append(f"{prefix} missing keys: {', '.join(emissing)}")
            if eextra:
                errors.append(f"{prefix} unexpected keys: {', '.join(eextra)}")

            res = entry.get("resource")
            if res not in canonical_resource_set:
                errors.append(f"{prefix}.resource {res!r} is not in scenario.resources")
            else:
                seen_resources.add(res)

            direction = entry.get("direction")
            if direction not in VALID_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'demand' or 'supply'")
            elif res in canonical_resource_set:
                pair = (res, direction)
                if pair in seen_res_dir:
                    errors.append(f"{prefix} duplicates resource+direction {pair}")
                seen_res_dir.add(pair)

            status = entry.get("status")
            value = entry.get("value")
            if status not in VALID_RESOURCE_STATUSES:
                errors.append(
                    f"{prefix}.status must be one of {sorted(VALID_RESOURCE_STATUSES)}"
                )
            elif status == "not_assessed":
                if value is not None:
                    errors.append(f"{prefix}.value must be null when status is 'not_assessed'")
            else:
                if value is None:
                    errors.append(f"{prefix}.value must be a number when status is {status!r}")
                elif not _is_valid_number(value):
                    errors.append(
                        f"{prefix}.value must be a finite non-negative number, got {value!r}"
                    )

            if not _is_non_empty_str(entry.get("basis")):
                errors.append(f"{prefix}.basis must be a non-empty string")
            if not _is_non_empty_str(entry.get("source_ref")):
                errors.append(f"{prefix}.source_ref must be a non-empty string")

        missing_res = [r for r in canonical_resources if r not in seen_resources]
        if missing_res:
            errors.append(
                f"resources must cover all 9 canonical resources; missing: {', '.join(missing_res)}"
            )

    # Services validation
    canonical_service_ids = {s["service_id"] for s in scenario["services"]}
    services = obj.get("services")
    seen_svc: set[tuple[str, str, str | None]] = set()
    if not isinstance(services, list):
        errors.append("services must be a list")
    else:
        for idx, entry in enumerate(services):
            prefix = f"services[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            ekeys = set(entry.keys())
            emissing = sorted(REQUIRED_SERVICE_KEYS - ekeys)
            eextra = sorted(ekeys - REQUIRED_SERVICE_KEYS)
            if emissing:
                errors.append(f"{prefix} missing keys: {', '.join(emissing)}")
            if eextra:
                errors.append(f"{prefix} unexpected keys: {', '.join(eextra)}")

            sid = entry.get("service_id")
            if not isinstance(sid, str) or (
                sid not in canonical_service_ids and not EXTENSION_SERVICE_RE.match(sid)
            ):
                errors.append(
                    f"{prefix}.service_id {sid!r} must be a canonical service id "
                    "or match ^x_[a-z0-9]+(?:_[a-z0-9]+)*$"
                )

            direction = entry.get("direction")
            if direction not in VALID_SERVICE_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'provides' or 'needs'")

            czone = entry.get("counterpart_zone")
            if czone is not None and czone not in zone_map:
                errors.append(
                    f"{prefix}.counterpart_zone {czone!r} must be null or a declared zone_id"
                )

            status = entry.get("status")
            if status not in VALID_SERVICE_STATUSES:
                errors.append(
                    f"{prefix}.status must be one of {sorted(VALID_SERVICE_STATUSES)}"
                )

            if not _is_non_empty_str(entry.get("description")):
                errors.append(f"{prefix}.description must be a non-empty string")

            if isinstance(sid, str) and isinstance(direction, str) and (czone is None or isinstance(czone, str)):
                key = (sid, direction, czone)
                if key in seen_svc:
                    errors.append(f"{prefix} duplicates service entry {key}")
                seen_svc.add(key)

    # Dependencies validation
    dependencies = obj.get("dependencies")
    seen_deps: set[tuple[str, str]] = set()
    if not isinstance(dependencies, list):
        errors.append("dependencies must be a list")
    else:
        for idx, entry in enumerate(dependencies):
            prefix = f"dependencies[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            ekeys = set(entry.keys())
            if ekeys != REQUIRED_DEPENDENCY_KEYS:
                errors.append(
                    f"{prefix} must have exact keys {sorted(REQUIRED_DEPENDENCY_KEYS)}"
                )
            on_repo = entry.get("on_repo")
            reason = entry.get("reason")
            if not _is_non_empty_str(on_repo):
                errors.append(f"{prefix}.on_repo must be a non-empty string")
            if not _is_non_empty_str(reason):
                errors.append(f"{prefix}.reason must be a non-empty string")
            if isinstance(on_repo, str) and isinstance(reason, str):
                pair = (on_repo, reason)
                if pair in seen_deps:
                    errors.append(f"{prefix} duplicates dependency {pair}")
                seen_deps.add(pair)

    # Gates validation
    gates = obj.get("gates")
    if not isinstance(gates, list) or not all(_is_non_empty_str(g) for g in gates):
        errors.append("gates must be a list of non-empty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def build_habitat_contribution(
    scenario_path: Path = DEFAULT_SCENARIO_PATH,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Derive habitat-resource-sandbox's contribution from existing repo fixtures."""
    scenario, scenario_sha = load_scenario(scenario_path)

    subsurface, _ = load_strict_json(repo_root / "examples" / "subsurface-profiles.json")
    earth_sub = next(p for p in subsurface["profiles"] if p["id"] == "earth-underground")
    step_h = _to_decimal(earth_sub["step_hours"])
    elec_supply = sum(_to_decimal(s["onsite_kw"]) * step_h for s in earth_sub["steps"])
    elec_demand = sum(_to_decimal(s["load_kw"]) * step_h for s in earth_sub["steps"])
    water_demand = sum(_to_decimal(s["demand_l_per_hour"]) * step_h for s in earth_sub["steps"])
    water_local = sum(
        (_to_decimal(s["local_water_l_per_hour"]) + _to_decimal(s["import_water_l_per_hour"]))
        * step_h
        for s in earth_sub["steps"]
    )
    water_recovered = water_demand * _to_decimal(earth_sub["recovery_fraction"])
    water_supply = water_local + water_recovered

    atmosphere, _ = load_strict_json(repo_root / "examples" / "atmosphere-profiles.json")
    earth_atm = next(p for p in atmosphere["profiles"] if p["id"] == "earth-underground")
    o2_supply = sum(
        _to_decimal(s["plant_o2_release_kg"]) + _to_decimal(s["makeup_o2_kg"])
        for s in earth_atm["steps"]
    )
    o2_rate = _to_decimal(atmosphere["settings"]["crew_o2_kg_per_person_hour"])
    o2_demand = sum(_to_decimal(s["crew_person_hours"]) * o2_rate for s in earth_atm["steps"])

    maintenance, _ = load_strict_json(repo_root / "examples" / "maintenance-profiles.json")
    earth_maint = next(p for p in maintenance["profiles"] if p["id"] == "earth-underground")
    ms = maintenance["settings"]
    repair_hours = sum(
        _to_decimal(s["scrubber_failures"]) * _to_decimal(ms["scrubber_repair_hours_per_unit"])
        + _to_decimal(s["treatment_failures"]) * _to_decimal(ms["treatment_repair_hours_per_unit"])
        + _to_decimal(s["rejection_failures"]) * _to_decimal(ms["rejection_repair_hours_per_unit"])
        for s in earth_maint["steps"]
    )

    multilevel, _ = load_strict_json(
        repo_root / "examples" / "multilevel-construction-resources.json"
    )
    geom = multilevel["quantityInputs"]["geometry"]
    floor_area = (
        _to_decimal(geom["internalLength_m"])
        * _to_decimal(geom["internalWidth_m"])
        * _to_decimal(multilevel["levelCount"])
    )

    contribution = {
        "schema": CONTRIBUTION_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "repo": "habitat-resource-sandbox",
        "zone_id": "life-support",
        "site": scenario["default_site"],
        "synthetic": True,
        "resources": [
            {
                "resource": "electricity_kwh_per_day",
                "direction": "supply",
                "value": _decimal_to_float(elec_supply),
                "status": "derived",
                "basis": (
                    "Daily onsite electrical generation from earth-underground profile "
                    "(12 kW * 12 h + 0 kW * 12 h = 144 kWh/day; single-module synthetic fixture)."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": _decimal_to_float(elec_demand),
                "status": "derived",
                "basis": (
                    "Daily base life-support electrical load from earth-underground profile "
                    "(5 kW * 24 h = 120 kWh/day; single-module synthetic fixture)."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "water_l_per_day",
                "direction": "supply",
                "value": _decimal_to_float(water_supply),
                "status": "derived",
                "basis": (
                    "Daily local water collection (0.5 L/h * 24 h = 12 L/day) plus "
                    "75% steady-state wastewater recovery on 48 L/day demand (36 L/day) = 48 L/day."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": _decimal_to_float(water_demand),
                "status": "derived",
                "basis": (
                    "Daily bulk habitat water demand from earth-underground profile "
                    "(2 L/h * 24 h = 48 L/day; single-module synthetic fixture)."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "floor_area_m2",
                "direction": "supply",
                "value": _decimal_to_float(floor_area),
                "status": "derived",
                "basis": (
                    "Miniature 3-level synthetic bunker consumer fixture internal floor area "
                    "(2.0 m * 1.5 m * 3 levels = 9.0 m2); illustrative only, not sized for 24 residents."
                ),
                "source_ref": "examples/multilevel-construction-resources.json",
            },
            {
                "resource": "crew_hours_per_day",
                "direction": "demand",
                "value": _decimal_to_float(repair_hours),
                "status": "derived",
                "basis": (
                    "Daily repair crew hours from earth-underground maintenance profile "
                    "(1 scrubber failure/day * 2.0 h/unit = 2.0 h/day within an 8 h/day repair window)."
                ),
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "habitat-resource-sandbox models crew maintenance hours only and does not "
                    "allocate humanoid robot hours directly; not imputed."
                ),
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "drone_flight_minutes_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "habitat-resource-sandbox does not model aerial drone flight minutes; "
                    "orbital/site survey ledgers are coordinated via drone-ops repositories."
                ),
                "source_ref": "docs/spaceship-scope.md",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "supply",
                "value": _decimal_to_float(o2_supply),
                "status": "derived",
                "basis": (
                    "Daily oxygen supply from earth-underground atmosphere profile "
                    "(0.9 kg plant release + 1.4 kg makeup O2 = 2.3 kg/day)."
                ),
                "source_ref": "examples/atmosphere-profiles.json",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "demand",
                "value": _decimal_to_float(o2_demand),
                "status": "derived",
                "basis": (
                    "Daily crew metabolic O2 demand from earth-underground atmosphere profile "
                    "(48 crew person-hours/day * 0.035 kg/person-hour = 1.68 kg/day; fixture module)."
                ),
                "source_ref": "examples/atmosphere-profiles.json",
            },
            {
                "resource": "consumables_kg_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "examples/maintenance-profiles.json tracks spare unit counts "
                    "(scrubber/treatment/rejection spares) without unit masses; mass consumables are not imputed."
                ),
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "food_kcal_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "examples/subsurface-profiles.json tracks dry food mass (2.0 kg/day in "
                    "earth-underground) without a kcal/kg conversion factor; kcal demand is not imputed."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
        ],
        "services": [
            {
                "service_id": "power_and_water_utilities",
                "direction": "provides",
                "counterpart_zone": None,
                "status": "derived",
                "description": (
                    "Shared electrical bus and recycled/local water ledger modeled for "
                    "earth-subsurface and comparative Moon/Mars/underwater/orbital profiles."
                ),
            },
            {
                "service_id": "air_revitalization",
                "direction": "provides",
                "counterpart_zone": None,
                "status": "derived",
                "description": (
                    "Synthetic oxygen replenishment and energy-limited CO2 scrubbing ledger "
                    "from examples/atmosphere-profiles.json."
                ),
            },
            {
                "service_id": "food_supply",
                "direction": "needs",
                "counterpart_zone": "farm",
                "status": "derived",
                "description": (
                    "Requires dry food production to satisfy daily habitat food demand tracked "
                    "in examples/subsurface-profiles.json."
                ),
            },
            {
                "service_id": "excavation_and_earthworks",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Requires subsurface excavation and staged bunker build packages tracked "
                    "via construction_import.py and multilevel_import.py (BG-001..015 unresolved)."
                ),
            },
            {
                "service_id": "equipment_maintenance",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Requires scrubber, water-treatment, and heat-rejection repair support "
                    "and spare replenishment."
                ),
            },
            {
                "service_id": "crew_training",
                "direction": "needs",
                "counterpart_zone": "training-center",
                "status": "planned",
                "description": (
                    "Requires operator training modules covering habitat outage budgets, "
                    "water recovery intervals, and settlement balance reconciliation."
                ),
            },
        ],
        "dependencies": [
            {
                "on_repo": "rural-florida-agriculture",
                "reason": "Farm water handoff and food supply integration with habitat reservoirs.",
            },
            {
                "on_repo": "open-construction-equipment",
                "reason": "One-time subsurface bunker construction energy, earthworks, and maintenance support.",
            },
            {
                "on_repo": "humanoid-robotics",
                "reason": "Shared-bus reserve-margin audit and robotics bay electrical coordination.",
            },
            {
                "on_repo": "aerial-workload-study",
                "reason": "Site and orbital resource-exploration fixture alignment.",
            },
            {
                "on_repo": "uniStemCourseSimulators",
                "reason": "Operator simulation lessons for outage budgets and cross-ledger balances.",
            },
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-001 scenario and fixture derivations pending.",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).",
            "Sustainability remains not_assessed across all modeled sites.",
            "No physical, life-support, habitation, or construction readiness claimed; synthetic/illustrative prototype only.",
        ],
        "generated_by": (
            "python3 -B settlement.py emit-habitat "
            "--out examples/settlement-001/contributions/habitat-resource-sandbox.json"
        ),
    }

    errors = validate_contribution(contribution, scenario, scenario_sha)
    if errors:
        raise SettlementError("built habitat contribution failed validation: " + "; ".join(errors))
    return contribution


def compute_balance(
    scenario_path: Path,
    contrib_dir: Path,
) -> tuple[dict[str, Any], str, str]:
    """Validate all JSON contributions in contrib_dir and produce JSON/MD/CSV reports."""
    scenario, scenario_sha = load_scenario(scenario_path)
    if not contrib_dir.is_dir():
        raise SettlementError(f"contribution directory does not exist: {contrib_dir}")

    contrib_files = sorted(p for p in contrib_dir.iterdir() if p.is_file() and p.suffix == ".json")
    if not contrib_files:
        raise SettlementError(f"no .json contribution files found in {contrib_dir}")

    loaded: list[tuple[Path, bytes, dict[str, Any]]] = []
    seen_repos: dict[str, str] = {}
    all_errors: list[str] = []

    for path in contrib_files:
        try:
            obj, raw = load_strict_json(path)
        except SettlementError as exc:
            all_errors.append(str(exc))
            continue
        errs = validate_contribution(obj, scenario, scenario_sha)
        if errs:
            for err in errs:
                all_errors.append(f"{path.name}: {err}")
            continue
        repo = obj["repo"]
        if repo in seen_repos:
            all_errors.append(
                f"{path.name}: duplicate contribution for repo {repo!r} (already in {seen_repos[repo]})"
            )
            continue
        seen_repos[repo] = path.name
        loaded.append((path, raw, obj))

    if all_errors:
        raise SettlementError("contribution validation failed:\n- " + "\n- ".join(all_errors))

    # Sort contributions deterministically by repo name
    loaded.sort(key=lambda item: item[2]["repo"])

    contrib_records: list[dict[str, Any]] = []
    for path, raw, obj in loaded:
        numeric_entries = sum(
            1 for r in obj["resources"] if r["status"] != "not_assessed"
        )
        pclass = (
            "operational" if numeric_entries >= 1 else "evidence_or_dimensionless_only"
        )
        contrib_records.append(
            {
                "bytes": len(raw),
                "filename": path.name,
                "numeric_resource_entries": numeric_entries,
                "participation_class": pclass,
                "repo": obj["repo"],
                "sha256": sha256_bytes(raw),
                "site": obj["site"],
                "zone_id": obj["zone_id"],
            }
        )

    participation = {
        "evidence_or_dimensionless_only": sorted(
            rec["repo"]
            for rec in contrib_records
            if rec["participation_class"] == "evidence_or_dimensionless_only"
        ),
        "note": (
            "Evidence-only or dimensionless-model repositories emit every physical resource "
            "as not_assessed by design; their not_assessed entries are not operational data gaps."
        ),
        "operational": sorted(
            rec["repo"]
            for rec in contrib_records
            if rec["participation_class"] == "operational"
        ),
    }

    all_zones = [z["zone_id"] for z in scenario["zones"]]
    all_declared_repos = sorted(r for z in scenario["zones"] for r in z["repos"])
    zones_covered = sorted({obj["zone_id"] for _, _, obj in loaded})
    zones_without = [z for z in all_zones if z not in zones_covered]
    repos_covered = {obj["repo"] for _, _, obj in loaded}
    repos_without = [r for r in all_declared_repos if r not in repos_covered]

    # Resource aggregation
    resources_report: dict[str, Any] = {}
    csv_rows: list[list[str]] = []
    for res_name in scenario["resources"]:
        demand_sum = Decimal(0)
        supply_sum = Decimal(0)
        not_assessed_count = 0
        derived_count = 0
        assumption_count = 0
        assessed_numeric_count = 0
        contributors: list[dict[str, Any]] = []

        for _, _, obj in loaded:
            matching = [r for r in obj["resources"] if r["resource"] == res_name]
            matching.sort(key=lambda r: r["direction"])
            for entry in matching:
                st = entry["status"]
                if st == "not_assessed":
                    not_assessed_count += 1
                else:
                    assessed_numeric_count += 1
                    val_dec = _to_decimal(entry["value"])
                    if st == "derived":
                        derived_count += 1
                    else:
                        assumption_count += 1
                    if entry["direction"] == "demand":
                        demand_sum += val_dec
                    else:
                        supply_sum += val_dec
                contributors.append(
                    {
                        "basis": entry["basis"],
                        "direction": entry["direction"],
                        "repo": obj["repo"],
                        "source_ref": entry["source_ref"],
                        "status": st,
                        "value": entry["value"],
                        "zone_id": obj["zone_id"],
                    }
                )

        net_dec = supply_sum - demand_sum
        demand_f = _decimal_to_float(demand_sum)
        supply_f = _decimal_to_float(supply_sum)
        net_f = _decimal_to_float(net_dec)

        if assessed_numeric_count == 0:
            res_status = "no_assessed_values"
        elif net_dec < 0:
            res_status = "deficit"
        else:
            res_status = "surplus_or_balanced"

        has_gaps = not_assessed_count > 0
        resources_report[res_name] = {
            "contributors": contributors,
            "declared_assumption_count": assumption_count,
            "demand_total": demand_f,
            "derived_count": derived_count,
            "has_unassessed_gaps": has_gaps,
            "net": net_f,
            "not_assessed_count": not_assessed_count,
            "status": res_status,
            "supply_total": supply_f,
        }
        csv_rows.append(
            [
                res_name,
                _format_num(supply_f),
                _format_num(demand_f),
                _format_num(net_f),
                str(derived_count),
                str(assumption_count),
                str(not_assessed_count),
                res_status,
                "true" if has_gaps else "false",
            ]
        )

    # Service aggregation
    declared_service_meta = {s["service_id"]: s for s in scenario["services"]}
    all_service_ids = list(declared_service_meta.keys())
    extra_service_ids: set[str] = set()
    for _, _, obj in loaded:
        for svc in obj["services"]:
            if svc["service_id"] not in declared_service_meta:
                extra_service_ids.add(svc["service_id"])
    all_service_ids.extend(sorted(extra_service_ids))

    by_service: dict[str, Any] = {}
    cross_zone_edges: list[dict[str, Any]] = []
    for sid in all_service_ids:
        providers: list[dict[str, Any]] = []
        needers: list[dict[str, Any]] = []
        for _, _, obj in loaded:
            for svc in obj["services"]:
                if svc["service_id"] != sid:
                    continue
                rec = {
                    "counterpart_zone": svc["counterpart_zone"],
                    "description": svc["description"],
                    "repo": obj["repo"],
                    "status": svc["status"],
                    "zone_id": obj["zone_id"],
                }
                if svc["direction"] == "provides":
                    providers.append(rec)
                else:
                    needers.append(rec)
                if svc["counterpart_zone"] is not None:
                    cross_zone_edges.append(
                        {
                            "direction": svc["direction"],
                            "from_repo": obj["repo"],
                            "from_zone": obj["zone_id"],
                            "service_id": sid,
                            "to_zone": svc["counterpart_zone"],
                        }
                    )
        providers.sort(key=lambda r: (r["repo"], str(r["counterpart_zone"])))
        needers.sort(key=lambda r: (r["repo"], str(r["counterpart_zone"])))
        meta = declared_service_meta.get(sid)
        by_service[sid] = {
            "needers": needers,
            "provider_zone_declared": meta["provider_zone"] if meta else None,
            "providers": providers,
        }

    cross_zone_edges.sort(
        key=lambda e: (e["from_zone"], e["from_repo"], e["service_id"], e["direction"], e["to_zone"])
    )
    unmet_needs = sorted(
        sid for sid, data in by_service.items() if data["needers"] and not data["providers"]
    )
    unused_provides = sorted(
        sid for sid, data in by_service.items() if data["providers"] and not data["needers"]
    )

    # Gates union
    gates_union = sorted({g for _, _, obj in loaded for g in obj["gates"]})

    report = {
        "contribution_count": len(loaded),
        "contributions": contrib_records,
        "gates": gates_union,
        "horizon_days": scenario["horizon_days"],
        "notes": [
            "Synthetic AI-assisted hobby/learning balance ledger; no physical, clinical, biological, agronomic, or construction readiness claimed.",
            "Values with status 'not_assessed' are never imputed into numeric sums and are counted explicitly per resource.",
            "BG-001..015 remain UNRESOLVED and sustainability remains 'not_assessed'.",
        ],
        "participation": participation,
        "population": scenario["population"],
        "repos_without_contribution": repos_without,
        "resources": resources_report,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "schema": BALANCE_REPORT_SCHEMA,
        "services": {
            "by_service": by_service,
            "cross_zone_edges": cross_zone_edges,
            "unmet_needs": unmet_needs,
            "unused_provides": unused_provides,
        },
        "sustainability": "not_assessed",
        "synthetic": True,
        "zones_covered": zones_covered,
        "zones_without_contribution": zones_without,
    }

    # Build deterministic CSV
    csv_buf = io.StringIO(newline="")
    writer = csv.writer(csv_buf, lineterminator="\n")
    writer.writerow(
        [
            "resource",
            "supply_total",
            "demand_total",
            "net",
            "derived_count",
            "declared_assumption_count",
            "not_assessed_count",
            "status",
            "has_unassessed_gaps",
        ]
    )
    for row in csv_rows:
        writer.writerow(row)
    csv_text = csv_buf.getvalue()

    # Build deterministic Markdown
    md_text = render_balance_markdown(report, scenario)
    return report, md_text, csv_text


def render_balance_markdown(report: dict[str, Any], scenario: dict[str, Any]) -> str:
    lines: list[str] = [
        f"# Settlement Balance Report — `{report['scenario_id']}`",
        "",
        "> **AI-assisted, synthetic hobby/learning artifact.** Sustainability is `not_assessed` and",
        "> `BG-001..015` remain UNRESOLVED. Unassessed resources are explicitly counted and never imputed.",
        "> No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness is claimed.",
        "",
        "## Scenario summary",
        "",
        f"- **Scenario ID:** `{report['scenario_id']}`",
        f"- **Scenario SHA-256:** `{report['scenario_sha256']}`",
        f"- **Horizon:** {report['horizon_days']} synthetic days",
        f"- **Reference population:** {report['population']['residents']} residents",
        f"- **Contributions included:** {report['contribution_count']}",
        f"- **Zones covered ({len(report['zones_covered'])}/{len(scenario['zones'])}):** "
        + (", ".join(f"`{z}`" for z in report["zones_covered"]) if report["zones_covered"] else "none"),
        f"- **Zones without contribution:** "
        + (
            ", ".join(f"`{z}`" for z in report["zones_without_contribution"])
            if report["zones_without_contribution"]
            else "none"
        ),
        f"- **Repos without contribution:** "
        + (
            ", ".join(f"`{r}`" for r in report["repos_without_contribution"])
            if report["repos_without_contribution"]
            else "none"
        ),
        f"- **Sustainability:** `{report['sustainability']}`",
        "",
        "## Participation classes",
        "",
        f"- **Operational ({len(report['participation']['operational'])}):** "
        + (
            ", ".join(f"`{r}`" for r in report["participation"]["operational"])
            if report["participation"]["operational"]
            else "_none_"
        ),
        f"- **Evidence or dimensionless only ({len(report['participation']['evidence_or_dimensionless_only'])}):** "
        + (
            ", ".join(
                f"`{r}`" for r in report["participation"]["evidence_or_dimensionless_only"]
            )
            if report["participation"]["evidence_or_dimensionless_only"]
            else "_none_"
        ),
        "",
        f"> {report['participation']['note']}",
        "",
        "## Resource balance",
        "",
        "| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    for res_name in scenario["resources"]:
        entry = report["resources"][res_name]
        lines.append(
            f"| `{res_name}` | {_format_num(entry['supply_total'])} | "
            f"{_format_num(entry['demand_total'])} | {_format_num(entry['net'])} | "
            f"{entry['derived_count']} | {entry['declared_assumption_count']} | "
            f"{entry['not_assessed_count']} | `{entry['status']}` |"
        )

    # Net deficits
    deficits = [
        (r, report["resources"][r])
        for r in scenario["resources"]
        if report["resources"][r]["net"] < 0
    ]
    lines.extend(["", "## Net deficits", ""])
    if not deficits:
        lines.append("No assessed resource shows a net deficit (supply < demand) in this contribution set.")
    else:
        for res_name, entry in deficits:
            demanders = [
                f"`{c['repo']}` ({_format_num(c['value'])}, {c['status']})"
                for c in entry["contributors"]
                if c["direction"] == "demand" and c["value"] is not None
            ]
            suppliers = [
                f"`{c['repo']}` ({_format_num(c['value'])}, {c['status']})"
                for c in entry["contributors"]
                if c["direction"] == "supply" and c["value"] is not None
            ]
            lines.append(
                f"- **`{res_name}`**: supply `{_format_num(entry['supply_total'])}`, "
                f"demand `{_format_num(entry['demand_total'])}`, net **`{_format_num(entry['net'])}`** "
                f"(suppliers: {', '.join(suppliers) if suppliers else 'none'}; "
                f"demanders: {', '.join(demanders) if demanders else 'none'})."
            )

    # not_assessed gaps
    evidence_set = set(report["participation"]["evidence_or_dimensionless_only"])
    gaps = [
        (r, report["resources"][r])
        for r in scenario["resources"]
        if report["resources"][r]["not_assessed_count"] > 0
    ]
    lines.extend(["", "## `not_assessed` gaps (never imputed)", ""])
    if not gaps:
        lines.append("No `not_assessed` resource entries recorded.")
    else:
        for res_name, entry in gaps:
            repos = sorted(
                {c["repo"] for c in entry["contributors"] if c["status"] == "not_assessed"}
            )
            op_repos = [r for r in repos if r not in evidence_set]
            ev_repos = [r for r in repos if r in evidence_set]
            op_str = ", ".join(f"`{r}`" for r in op_repos) if op_repos else "_none_"
            ev_str = ", ".join(f"`{r}`" for r in ev_repos) if ev_repos else "_none_"
            lines.append(
                f"- **`{res_name}`** ({entry['not_assessed_count']} entries): "
                f"operational: {op_str}; evidence/dimensionless-only: {ev_str}"
            )

    # Service matrix
    svcs = report["services"]
    lines.extend(
        [
            "",
            "## Cross-zone service matrix",
            "",
            "| Service ID | Declared provider zone | Providers | Needers |",
            "| --- | --- | --- | --- |",
        ]
    )
    for sid, data in svcs["by_service"].items():
        prov_str = (
            ", ".join(f"`{p['repo']}` ({p['status']})" for p in data["providers"])
            if data["providers"]
            else "_none_"
        )
        need_str = (
            ", ".join(f"`{n['repo']}` ({n['status']})" for n in data["needers"])
            if data["needers"]
            else "_none_"
        )
        pzone = f"`{data['provider_zone_declared']}`" if data["provider_zone_declared"] else "_extension_"
        lines.append(f"| `{sid}` | {pzone} | {prov_str} | {need_str} |")

    lines.extend(["", "### Unmet service needs", ""])
    if svcs["unmet_needs"]:
        for sid in svcs["unmet_needs"]:
            needers = sorted({n["repo"] for n in svcs["by_service"][sid]["needers"]})
            lines.append(f"- **`{sid}`** — needed by " + ", ".join(f"`{r}`" for r in needers))
    else:
        lines.append("None — every needed service has at least one declared provider.")

    lines.extend(["", "### Unused provides", ""])
    if svcs["unused_provides"]:
        for sid in svcs["unused_provides"]:
            provs = sorted({p["repo"] for p in svcs["by_service"][sid]["providers"]})
            lines.append(f"- **`{sid}`** — provided by " + ", ".join(f"`{r}`" for r in provs))
    else:
        lines.append("None — every provided service has at least one declared consumer.")

    # Open gates
    lines.extend(["", "## Open validation gates (union)", ""])
    for gate in report["gates"]:
        lines.append(f"- {gate}")

    # Next integration steps
    lines.extend(["", "## Next integration steps", ""])
    step_items: list[str] = []
    if deficits:
        deficit_names = ", ".join(f"`{r}`" for r, _ in deficits)
        step_items.append(
            f"Scale or reconcile assessed supply-vs-demand deficits ({deficit_names}) by linking "
            "multi-module site capacity profiles to the 24-resident reference population."
        )
    if gaps:
        no_val = [
            f"`{r}`"
            for r in scenario["resources"]
            if report["resources"][r]["status"] == "no_assessed_values"
        ]
        if no_val:
            step_items.append(
                f"Add first-pass quantitative fixtures in operational repositories for fully "
                f"unassessed resources ({', '.join(no_val)}) or keep them explicitly gated "
                "pending owner-supplied conversion factors (evidence/dimensionless-only repositories "
                "remain `not_assessed` by design)."
            )
        else:
            step_items.append(
                "Reduce remaining `not_assessed` resource entries in operational repositories "
                "where grounded physical or operational fixtures are added (without imputing "
                "missing unit conversions; evidence/dimensionless-only repositories remain "
                "`not_assessed` by design)."
            )
    if svcs["unmet_needs"]:
        step_items.append(
            "Wire provider contributions for currently unmet services: "
            + ", ".join(f"`{s}`" for s in svcs["unmet_needs"])
            + "."
        )
    if svcs["unused_provides"]:
        step_items.append(
            "Connect downstream consumers (or explicitly confirm standalone scope) for currently "
            "unreferenced provided services: "
            + ", ".join(f"`{s}`" for s in svcs["unused_provides"])
            + "."
        )
    if report["repos_without_contribution"]:
        step_items.append(
            "Add contributions for uncovered scenario repositories: "
            + ", ".join(f"`{r}`" for r in report["repos_without_contribution"])
            + "."
        )
    step_items.append(
        "Extend per-site comparative balance runs from `earth-subsurface` to `moon-subsurface`, "
        "`mars-subsurface`, `earth-underwater`, and `orbital-station` once site-specific zone fixtures exist."
    )
    step_items.append(
        "Keep human-authority gates (`BG-001..015`, owner review, and `sustainability: not_assessed`) "
        "explicitly open until verified external engineering, agronomic, and clinical reviews occur."
    )
    for idx, item in enumerate(step_items, 1):
        lines.append(f"{idx}. {item}")

    lines.append("")
    return "\n".join(lines)


def _cmd_validate_contribution(args: argparse.Namespace) -> int:
    scenario_path = Path(args.scenario)
    contrib_path = Path(args.file)
    try:
        scenario, scenario_sha = load_scenario(scenario_path)
        obj, _ = load_strict_json(contrib_path)
    except (OSError, SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_contribution(obj, scenario, scenario_sha)
    if errors:
        print(f"INVALID: {contrib_path}", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2
    print(f"OK: {contrib_path} (repo={obj['repo']}, zone={obj['zone_id']}, site={obj['site']})")
    return 0


def _cmd_emit_habitat(args: argparse.Namespace) -> int:
    scenario_path = Path(args.scenario)
    out_path = Path(args.out)
    try:
        _check_safe_output_path(out_path)
        contribution = build_habitat_contribution(scenario_path=scenario_path)
        payload = canonical_json_bytes(contribution)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(payload)
    except (OSError, SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {out_path} ({len(payload)} bytes, sha256={sha256_bytes(payload)})")
    return 0


def _cmd_balance(args: argparse.Namespace) -> int:
    scenario_path = Path(args.scenario)
    contrib_dir = Path(args.contrib_dir)
    out_dir = Path(args.out)
    try:
        _check_safe_output_path(out_dir)
        report, md_text, csv_text = compute_balance(scenario_path, contrib_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = out_dir / "balance-report.json"
        md_path = out_dir / "balance-report.md"
        csv_path = out_dir / "balance.csv"
        for target in (json_path, md_path, csv_path):
            _check_safe_output_path(target)
        json_bytes = canonical_json_bytes(report)
        md_bytes = md_text.encode("utf-8")
        csv_bytes = csv_text.encode("utf-8")
        json_path.write_bytes(json_bytes)
        md_path.write_bytes(md_bytes)
        csv_path.write_bytes(csv_bytes)
    except (OSError, SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(
        f"Wrote balance reports to {out_dir} "
        f"(json={sha256_bytes(json_bytes)[:12]}, "
        f"md={sha256_bytes(md_bytes)[:12]}, "
        f"csv={sha256_bytes(csv_bytes)[:12]})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate settlement-001 contributions and compute deterministic resource/service balances."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-contribution", help="Validate one settlement-contribution/1 JSON file.")
    p_val.add_argument("file", help="Path to contribution JSON file.")
    p_val.add_argument(
        "--scenario",
        default=str(DEFAULT_SCENARIO_PATH),
        help="Path to settlement-scenario/1 JSON file (default: examples/settlement-001/scenario.json).",
    )
    p_val.set_defaults(func=_cmd_validate_contribution)

    p_emit = sub.add_parser("emit-habitat", help="Emit habitat-resource-sandbox contribution JSON.")
    p_emit.add_argument(
        "--scenario",
        default=str(DEFAULT_SCENARIO_PATH),
        help="Path to settlement-scenario/1 JSON file.",
    )
    p_emit.add_argument("--out", required=True, help="Output contribution JSON file path.")
    p_emit.set_defaults(func=_cmd_emit_habitat)

    p_bal = sub.add_parser("balance", help="Compute deterministic balance JSON, Markdown, and CSV reports.")
    p_bal.add_argument("scenario", help="Path to settlement-scenario/1 JSON file.")
    p_bal.add_argument("contrib_dir", help="Directory containing contribution *.json files.")
    p_bal.add_argument("--out", required=True, help="Output directory for balance-report.{json,md} and balance.csv.")
    p_bal.set_defaults(func=_cmd_balance)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
