#!/usr/bin/env python3
"""Synthetic settlement-002 multi-site comparative contract, validator, and balance CLI.

AI-assisted personal hobby and learning prototype spanning 7 modeled sites
(earth-subsurface, moon-subsurface, mars-subsurface, earth-underwater,
orbital-station, satellite-platform, sky-island) while keeping integrated
deep-space-ship explicitly deferred. All numbers are synthetic and illustrative;
BG-001..015 remain UNRESOLVED and sustainability remains ``not_assessed``.
"""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import io
import math
from pathlib import Path
import sys
from typing import Any

import settlement as v1

SCENARIO_V2_SCHEMA = "settlement-scenario/2"
CONTRIBUTION_V2_SCHEMA = "settlement-contribution/2"
MULTISITE_BALANCE_SCHEMA = "settlement-multisite-balance/2"

VALID_SITE_TIERS = frozenset({"priority_integrated", "comparative_exploration"})
VALID_APPLICABILITIES = frozenset({"applicable", "limited_envelope", "not_applicable"})

REQUIRED_SCENARIO_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "synthetic",
        "disclaimer",
        "horizon_days",
        "population",
        "resources",
        "sites",
        "deferred_sites",
        "zones",
        "services",
    }
)
REQUIRED_SITE_META_KEYS = frozenset(
    {
        "site_id",
        "title",
        "tier",
        "gravity_g",
        "atmosphere_mode",
        "resupply_mode",
        "source_fixture",
    }
)
REQUIRED_CONTRIBUTION_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "synthetic",
        "site_profiles",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_SITE_PROFILE_KEYS = frozenset(
    {"site_id", "applicability", "applicability_note", "resources"}
)

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_SCENARIO_V2_PATH = REPO_ROOT / "examples" / "settlement-002" / "scenario.json"


def _validate_resource_list(
    resources: Any,
    canonical_resources: list[str],
    prefix: str,
) -> list[str]:
    errors: list[str] = []
    canonical_set = set(canonical_resources)
    seen_resources: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()
    if not isinstance(resources, list):
        return [f"{prefix} must be a list"]

    for idx, entry in enumerate(resources):
        ep = f"{prefix}[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ep} must be an object")
            continue
        ekeys = set(entry.keys())
        emissing = sorted(v1.REQUIRED_RESOURCE_KEYS - ekeys)
        eextra = sorted(ekeys - v1.REQUIRED_RESOURCE_KEYS)
        if emissing:
            errors.append(f"{ep} missing keys: {', '.join(emissing)}")
        if eextra:
            errors.append(f"{ep} unexpected keys: {', '.join(eextra)}")

        res = entry.get("resource")
        if res not in canonical_set:
            errors.append(f"{ep}.resource {res!r} is not in scenario.resources")
        else:
            seen_resources.add(res)

        direction = entry.get("direction")
        if direction not in v1.VALID_DIRECTIONS:
            errors.append(f"{ep}.direction must be 'demand' or 'supply'")
        elif res in canonical_set:
            pair = (res, direction)
            if pair in seen_pairs:
                errors.append(f"{ep} duplicates resource+direction {pair}")
            seen_pairs.add(pair)

        status = entry.get("status")
        value = entry.get("value")
        if status not in v1.VALID_RESOURCE_STATUSES:
            errors.append(
                f"{ep}.status must be one of {sorted(v1.VALID_RESOURCE_STATUSES)}"
            )
        elif status == "not_assessed":
            if value is not None:
                errors.append(f"{ep}.value must be null when status is 'not_assessed'")
        else:
            if value is None:
                errors.append(f"{ep}.value must be a number when status is {status!r}")
            elif not v1._is_valid_number(value):
                errors.append(
                    f"{ep}.value must be a finite non-negative number, got {value!r}"
                )

        if not v1._is_non_empty_str(entry.get("basis")):
            errors.append(f"{ep}.basis must be a non-empty string")
        if not v1._is_non_empty_str(entry.get("source_ref")):
            errors.append(f"{ep}.source_ref must be a non-empty string")

    missing = [r for r in canonical_resources if r not in seen_resources]
    if missing:
        errors.append(
            f"{prefix} must cover all {len(canonical_resources)} canonical resources; "
            f"missing: {', '.join(missing)}"
        )
    return errors


def validate_scenario_v2(obj: Any) -> list[str]:
    """Validate a settlement-scenario/2 object and return a list of errors."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["scenario root must be a JSON object"]

    missing = sorted(REQUIRED_SCENARIO_V2_KEYS - set(obj.keys()))
    extra = sorted(set(obj.keys()) - REQUIRED_SCENARIO_V2_KEYS)
    if missing:
        errors.append(f"scenario missing required keys: {', '.join(missing)}")
    if extra:
        errors.append(f"scenario unexpected keys: {', '.join(extra)}")
    if obj.get("schema") != SCENARIO_V2_SCHEMA:
        errors.append(f"scenario.schema must be {SCENARIO_V2_SCHEMA!r}")
    if not v1._is_non_empty_str(obj.get("scenario_id")):
        errors.append("scenario.scenario_id must be a non-empty string")
    if obj.get("synthetic") is not True:
        errors.append("scenario.synthetic must be true")
    if not v1._is_non_empty_str(obj.get("disclaimer")):
        errors.append("scenario.disclaimer must be a non-empty string")

    horizon = obj.get("horizon_days")
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon <= 0:
        errors.append("scenario.horizon_days must be a positive integer")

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
        or not all(v1._is_non_empty_str(r) for r in resources)
    ):
        errors.append("scenario.resources must be a non-empty list of strings")
    elif len(set(resources)) != len(resources):
        errors.append("scenario.resources must not contain duplicates")

    sites = obj.get("sites")
    site_ids: set[str] = set()
    if not isinstance(sites, list) or not sites:
        errors.append("scenario.sites must be a non-empty list")
    else:
        for idx, site in enumerate(sites):
            if not isinstance(site, dict):
                errors.append(f"scenario.sites[{idx}] must be an object")
                continue
            if set(site.keys()) != REQUIRED_SITE_META_KEYS:
                errors.append(
                    f"scenario.sites[{idx}] must have exact keys {sorted(REQUIRED_SITE_META_KEYS)}"
                )
            sid = site.get("site_id")
            if not v1._is_non_empty_str(sid):
                errors.append(f"scenario.sites[{idx}].site_id must be a non-empty string")
            elif sid in site_ids:
                errors.append(f"duplicate scenario site_id: {sid!r}")
            else:
                site_ids.add(sid)
            if site.get("tier") not in VALID_SITE_TIERS:
                errors.append(
                    f"scenario.sites[{idx}].tier must be one of {sorted(VALID_SITE_TIERS)}"
                )
            if not v1._is_valid_number(site.get("gravity_g")):
                errors.append(
                    f"scenario.sites[{idx}].gravity_g must be a finite non-negative number"
                )
            for key in ("title", "atmosphere_mode", "resupply_mode", "source_fixture"):
                if not v1._is_non_empty_str(site.get(key)):
                    errors.append(f"scenario.sites[{idx}].{key} must be a non-empty string")

    deferred = obj.get("deferred_sites")
    if not isinstance(deferred, list):
        errors.append("scenario.deferred_sites must be a list")
    else:
        for idx, item in enumerate(deferred):
            if not isinstance(item, dict):
                errors.append(f"scenario.deferred_sites[{idx}] must be an object")
                continue
            for key in ("site_id", "status", "boundary_ref", "reason"):
                if not v1._is_non_empty_str(item.get(key)):
                    errors.append(
                        f"scenario.deferred_sites[{idx}].{key} must be a non-empty string"
                    )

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
            if not v1._is_non_empty_str(zid):
                errors.append(f"scenario.zones[{idx}].zone_id must be a non-empty string")
            elif zid in zone_ids:
                errors.append(f"duplicate scenario zone_id: {zid!r}")
            else:
                zone_ids.add(zid)
            if not v1._is_non_empty_str(zone.get("title")):
                errors.append(f"scenario.zones[{idx}].title must be a non-empty string")
            repos = zone.get("repos")
            if (
                not isinstance(repos, list)
                or not repos
                or not all(v1._is_non_empty_str(r) for r in repos)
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
            if not v1._is_non_empty_str(sid):
                errors.append(f"scenario.services[{idx}].service_id must be a non-empty string")
            elif sid in service_ids:
                errors.append(f"duplicate scenario service_id: {sid!r}")
            else:
                service_ids.add(sid)
            if svc.get("provider_zone") not in zone_ids:
                errors.append(
                    f"scenario.services[{idx}].provider_zone {svc.get('provider_zone')!r} "
                    "is not a declared zone_id"
                )
            if not v1._is_non_empty_str(svc.get("description")):
                errors.append(f"scenario.services[{idx}].description must be a non-empty string")

    return errors


def load_scenario_v2(path: Path) -> tuple[dict[str, Any], str]:
    obj, raw = v1.load_strict_json(path)
    errors = validate_scenario_v2(obj)
    if errors:
        raise v1.SettlementError("invalid scenario v2:\n- " + "\n- ".join(errors))
    return obj, v1.sha256_bytes(raw)


def validate_contribution_v2(
    obj: Any,
    scenario: dict[str, Any],
    expected_scenario_sha256: str,
) -> list[str]:
    """Validate a settlement-contribution/2 object against a loaded scenario."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["contribution root must be a JSON object"]

    keys = set(obj.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_V2_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_V2_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if obj.get("schema") != CONTRIBUTION_V2_SCHEMA:
        errors.append(
            f"schema must be {CONTRIBUTION_V2_SCHEMA!r}, got {obj.get('schema')!r}"
        )
    if obj.get("scenario_id") != scenario["scenario_id"]:
        errors.append(
            f"scenario_id must be {scenario['scenario_id']!r}, got {obj.get('scenario_id')!r}"
        )

    sha = obj.get("scenario_sha256")
    if not isinstance(sha, str) or not v1.SHA256_RE.match(sha):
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
    if not v1._is_non_empty_str(zone_id) or zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    if not v1._is_non_empty_str(repo):
        errors.append("repo must be a non-empty string")
    elif zone_id in zone_map and repo not in zone_map[zone_id]:
        errors.append(
            f"repo {repo!r} is not listed under zone {zone_id!r} "
            f"(expected one of {sorted(zone_map[zone_id])})"
        )

    if not v1._is_non_empty_str(obj.get("generated_by")):
        errors.append("generated_by must be a non-empty string")

    # Site profiles validation
    expected_site_ids = [s["site_id"] for s in scenario["sites"]]
    expected_site_set = set(expected_site_ids)
    canonical_resources = list(scenario["resources"])
    site_profiles = obj.get("site_profiles")
    seen_sites: set[str] = set()
    if not isinstance(site_profiles, list):
        errors.append("site_profiles must be a list")
    else:
        for idx, sp in enumerate(site_profiles):
            sp_prefix = f"site_profiles[{idx}]"
            if not isinstance(sp, dict):
                errors.append(f"{sp_prefix} must be an object")
                continue
            sp_keys = set(sp.keys())
            smissing = sorted(REQUIRED_SITE_PROFILE_KEYS - sp_keys)
            sextra = sorted(sp_keys - REQUIRED_SITE_PROFILE_KEYS)
            if smissing:
                errors.append(f"{sp_prefix} missing keys: {', '.join(smissing)}")
            if sextra:
                errors.append(f"{sp_prefix} unexpected keys: {', '.join(sextra)}")

            sid = sp.get("site_id")
            if sid not in expected_site_set:
                errors.append(
                    f"{sp_prefix}.site_id {sid!r} is not declared in scenario.sites"
                )
            elif sid in seen_sites:
                errors.append(f"{sp_prefix} duplicates site_id {sid!r}")
            else:
                seen_sites.add(sid)

            app = sp.get("applicability")
            if app not in VALID_APPLICABILITIES:
                errors.append(
                    f"{sp_prefix}.applicability must be one of {sorted(VALID_APPLICABILITIES)}"
                )
            if not v1._is_non_empty_str(sp.get("applicability_note")):
                errors.append(f"{sp_prefix}.applicability_note must be a non-empty string")

            errors.extend(
                _validate_resource_list(
                    sp.get("resources"),
                    canonical_resources,
                    f"{sp_prefix}.resources",
                )
            )

        missing_sites = [s for s in expected_site_ids if s not in seen_sites]
        if missing_sites:
            errors.append(
                f"site_profiles must cover all {len(expected_site_ids)} scenario sites; "
                f"missing: {', '.join(missing_sites)}"
            )

    # Services validation (exact v1 rules)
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
            emissing = sorted(v1.REQUIRED_SERVICE_KEYS - ekeys)
            eextra = sorted(ekeys - v1.REQUIRED_SERVICE_KEYS)
            if emissing:
                errors.append(f"{prefix} missing keys: {', '.join(emissing)}")
            if eextra:
                errors.append(f"{prefix} unexpected keys: {', '.join(eextra)}")

            sid = entry.get("service_id")
            if not isinstance(sid, str) or (
                sid not in canonical_service_ids and not v1.EXTENSION_SERVICE_RE.match(sid)
            ):
                errors.append(
                    f"{prefix}.service_id {sid!r} must be a canonical service id "
                    "or match ^x_[a-z0-9]+(?:_[a-z0-9]+)*$"
                )
            direction = entry.get("direction")
            if direction not in v1.VALID_SERVICE_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'provides' or 'needs'")
            czone = entry.get("counterpart_zone")
            if czone is not None and czone not in zone_map:
                errors.append(
                    f"{prefix}.counterpart_zone {czone!r} must be null or a declared zone_id"
                )
            status = entry.get("status")
            if status not in v1.VALID_SERVICE_STATUSES:
                errors.append(
                    f"{prefix}.status must be one of {sorted(v1.VALID_SERVICE_STATUSES)}"
                )
            if not v1._is_non_empty_str(entry.get("description")):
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
            if set(entry.keys()) != v1.REQUIRED_DEPENDENCY_KEYS:
                errors.append(
                    f"{prefix} must have exact keys {sorted(v1.REQUIRED_DEPENDENCY_KEYS)}"
                )
            on_repo = entry.get("on_repo")
            reason = entry.get("reason")
            if not v1._is_non_empty_str(on_repo):
                errors.append(f"{prefix}.on_repo must be a non-empty string")
            if not v1._is_non_empty_str(reason):
                errors.append(f"{prefix}.reason must be a non-empty string")
            if isinstance(on_repo, str) and isinstance(reason, str):
                pair = (on_repo, reason)
                if pair in seen_deps:
                    errors.append(f"{prefix} duplicates dependency {pair}")
                seen_deps.add(pair)

    gates = obj.get("gates")
    if not isinstance(gates, list) or not all(v1._is_non_empty_str(g) for g in gates):
        errors.append("gates must be a list of non-empty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def _habitat_subsurface_site(
    site_id: str,
    profile_id: str,
    subsurface: dict[str, Any],
    atmosphere: dict[str, Any],
    maintenance: dict[str, Any],
    floor_area: Decimal,
    residents: int,
) -> dict[str, Any]:
    prof = next(p for p in subsurface["profiles"] if p["id"] == profile_id)
    step_h = v1._to_decimal(prof["step_hours"])
    elec_supply = sum(v1._to_decimal(s["onsite_kw"]) * step_h for s in prof["steps"])
    elec_demand = sum(v1._to_decimal(s["load_kw"]) * step_h for s in prof["steps"])
    water_demand = sum(v1._to_decimal(s["demand_l_per_hour"]) * step_h for s in prof["steps"])
    water_local_imp = sum(
        (v1._to_decimal(s["local_water_l_per_hour"]) + v1._to_decimal(s["import_water_l_per_hour"]))
        * step_h
        for s in prof["steps"]
    )
    water_supply = water_local_imp + water_demand * v1._to_decimal(prof["recovery_fraction"])

    atm = next(p for p in atmosphere["profiles"] if p["id"] == profile_id)
    o2_supply = sum(
        v1._to_decimal(s["plant_o2_release_kg"]) + v1._to_decimal(s["makeup_o2_kg"])
        for s in atm["steps"]
    )
    o2_rate = v1._to_decimal(atmosphere["settings"]["crew_o2_kg_per_person_hour"])
    o2_demand = sum(v1._to_decimal(s["crew_person_hours"]) * o2_rate for s in atm["steps"])

    maint = next(p for p in maintenance["profiles"] if p["id"] == profile_id)
    ms = maintenance["settings"]
    repair_hours = sum(
        v1._to_decimal(s["scrubber_failures"]) * v1._to_decimal(ms["scrubber_repair_hours_per_unit"])
        + v1._to_decimal(s["treatment_failures"]) * v1._to_decimal(ms["treatment_repair_hours_per_unit"])
        + v1._to_decimal(s["rejection_failures"]) * v1._to_decimal(ms["rejection_repair_hours_per_unit"])
        for s in maint["steps"]
    )

    crew_supply = Decimal(residents) * Decimal("6.0")
    food_demand = Decimal(residents) * Decimal("2200")

    return {
        "site_id": site_id,
        "applicability": "applicable",
        "applicability_note": (
            f"Priority integrated subsurface profile derived from {profile_id} fixtures "
            "(single-module utility/atmosphere/maintenance ledgers plus 24-resident reference crew-shift "
            "and dietary assumptions)."
        ),
        "resources": [
            {
                "resource": "electricity_kwh_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(elec_supply),
                "status": "derived",
                "basis": f"Daily onsite electrical generation from {profile_id} profile (single-module fixture).",
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(elec_demand),
                "status": "derived",
                "basis": f"Daily base life-support electrical load from {profile_id} profile (single-module fixture).",
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "water_l_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(water_supply),
                "status": "derived",
                "basis": (
                    f"Daily local+import water ({v1._format_num(v1._decimal_to_float(water_local_imp))} L/day) "
                    f"plus steady-state {prof['recovery_fraction']*100:.0f}% recovery on {v1._format_num(v1._decimal_to_float(water_demand))} L/day "
                    f"demand from {profile_id}."
                ),
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(water_demand),
                "status": "derived",
                "basis": f"Daily bulk habitat water demand from {profile_id} profile (single-module fixture).",
                "source_ref": "examples/subsurface-profiles.json",
            },
            {
                "resource": "floor_area_m2",
                "direction": "supply",
                "value": v1._decimal_to_float(floor_area),
                "status": "derived",
                "basis": "Miniature 3-level synthetic bunker consumer fixture floor area (2.0 m * 1.5 m * 3 = 9.0 m2); not sized for 24 residents.",
                "source_ref": "examples/multilevel-construction-resources.json",
            },
            {
                "resource": "crew_hours_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(crew_supply),
                "status": "declared_assumption",
                "basis": f"Illustrative settlement crew labor supply: {residents} residents * 6.0 productive operations shift hours/day = {v1._format_num(v1._decimal_to_float(crew_supply))} h/day.",
                "source_ref": "examples/settlement-002/scenario.json",
            },
            {
                "resource": "crew_hours_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(repair_hours),
                "status": "derived",
                "basis": f"Daily life-support repair hours from {profile_id} maintenance fixture.",
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": "habitat-resource-sandbox tracks crew maintenance hours only and does not allocate humanoid robot hours directly.",
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "drone_flight_minutes_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": "habitat-resource-sandbox does not model aerial drone flight minutes; coordinated via drone-ops repositories.",
                "source_ref": "docs/spaceship-scope.md",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(o2_supply),
                "status": "derived",
                "basis": f"Daily oxygen supply (plant release + makeup O2) from {profile_id} atmosphere profile.",
                "source_ref": "examples/atmosphere-profiles.json",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(o2_demand),
                "status": "derived",
                "basis": f"Daily metabolic O2 demand from {profile_id} atmosphere fixture module.",
                "source_ref": "examples/atmosphere-profiles.json",
            },
            {
                "resource": "consumables_kg_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": "examples/maintenance-profiles.json tracks spare unit counts without unit masses; not imputed.",
                "source_ref": "examples/maintenance-profiles.json",
            },
            {
                "resource": "food_kcal_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(food_demand),
                "status": "declared_assumption",
                "basis": (
                    f"Illustrative 24-resident reference dietary intake ({residents} residents * 2200 kcal/day = "
                    f"{v1._format_num(v1._decimal_to_float(food_demand))} kcal/day); declared assumption, not derived from subsurface dry-food mass."
                ),
                "source_ref": "examples/settlement-002/scenario.json",
            },
        ],
    }


def _habitat_standalone_site(
    site_id: str,
    scenario_file: str,
    scenario_entry_id: str,
    repo_root: Path,
    residents: int,
    crewed: bool,
    note: str,
) -> dict[str, Any]:
    doc, _ = v1.load_strict_json(repo_root / scenario_file)
    sc = next(s for s in doc["scenarios"] if s["id"] == scenario_entry_id)
    step_h = v1._to_decimal(sc["step_hours"])
    cycle_hours = step_h * Decimal(len(sc["steps"]))
    if cycle_hours <= 0 or Decimal(24) % cycle_hours != 0:
        raise v1.SettlementError(f"{scenario_file}:{scenario_entry_id} cycle_hours={cycle_hours} does not divide 24 h")
    scale = Decimal(24) / cycle_hours

    elec_supply = sum(v1._to_decimal(s["supply_kw"]) * step_h for s in sc["steps"]) * scale
    elec_demand = sum(v1._to_decimal(s["load_kw"]) * step_h for s in sc["steps"]) * scale
    water_demand = sum(v1._to_decimal(s["demand_l_per_hour"]) * step_h for s in sc["steps"]) * scale
    water_import = sum(v1._to_decimal(s["import_l_per_hour"]) * step_h for s in sc["steps"]) * scale
    water_supply = water_import + water_demand * v1._to_decimal(sc["recovery_fraction"])

    crew_supply = Decimal(residents) * Decimal("6.0") if crewed else Decimal(0)
    food_demand = Decimal(residents) * Decimal("2200") if crewed else Decimal(0)
    scale_note = f" (scaled {int(scale)}x from {v1._format_num(v1._decimal_to_float(cycle_hours))} h cycle to 24 h)" if scale != 1 else ""

    return {
        "site_id": site_id,
        "applicability": "limited_envelope",
        "applicability_note": note,
        "resources": [
            {
                "resource": "electricity_kwh_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(elec_supply),
                "status": "derived",
                "basis": f"Daily electrical supply from {scenario_entry_id} standalone fixture{scale_note}.",
                "source_ref": scenario_file,
            },
            {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(elec_demand),
                "status": "derived",
                "basis": f"Daily electrical base load from {scenario_entry_id} standalone fixture{scale_note}.",
                "source_ref": scenario_file,
            },
            {
                "resource": "water_l_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(water_supply),
                "status": "derived",
                "basis": (
                    f"Daily water import/condensation ({v1._format_num(v1._decimal_to_float(water_import))} L/day) "
                    f"plus {sc['recovery_fraction']*100:.0f}% steady-state recovery on {v1._format_num(v1._decimal_to_float(water_demand))} L/day "
                    f"from {scenario_entry_id}{scale_note}."
                ),
                "source_ref": scenario_file,
            },
            {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(water_demand),
                "status": "derived",
                "basis": f"Daily water demand from {scenario_entry_id} standalone fixture{scale_note}.",
                "source_ref": scenario_file,
            },
            {
                "resource": "floor_area_m2",
                "direction": "supply",
                "value": None,
                "status": "not_assessed",
                "basis": f"Standalone {scenario_entry_id} exploration fixture models power and water stocks only; internal floor area is not modeled.",
                "source_ref": scenario_file,
            },
            {
                "resource": "crew_hours_per_day",
                "direction": "supply",
                "value": v1._decimal_to_float(crew_supply),
                "status": "declared_assumption",
                "basis": (
                    f"Illustrative crew labor supply for {residents} residents * 6.0 shift h/day."
                    if crewed
                    else "Uncrewed/periodically tended satellite platform: 0 resident crew-hours/day."
                ),
                "source_ref": "examples/settlement-002/scenario.json",
            },
            {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": f"Standalone {scenario_entry_id} fixture does not allocate humanoid robot hours.",
                "source_ref": scenario_file,
            },
            {
                "resource": "drone_flight_minutes_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": f"Standalone {scenario_entry_id} fixture does not model aerial drone flight minutes.",
                "source_ref": "docs/spaceship-scope.md",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "supply",
                "value": None,
                "status": "not_assessed",
                "basis": f"Standalone {scenario_entry_id} fixture has no integrated atmosphere/O2 ledger yet; not imputed.",
                "source_ref": scenario_file,
            },
            {
                "resource": "consumables_kg_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": f"Standalone {scenario_entry_id} fixture has no spares/consumables mass ledger; not imputed.",
                "source_ref": scenario_file,
            },
            {
                "resource": "food_kcal_per_day",
                "direction": "demand",
                "value": v1._decimal_to_float(food_demand),
                "status": "declared_assumption",
                "basis": (
                    f"Illustrative {residents}-resident dietary intake ({residents} * 2200 kcal/day)."
                    if crewed
                    else "Uncrewed/tended satellite platform: 0 resident kcal/day demand."
                ),
                "source_ref": "examples/settlement-002/scenario.json",
            },
        ],
    }


def build_habitat_contribution_v2(
    scenario_path: Path = DEFAULT_SCENARIO_V2_PATH,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Derive habitat-resource-sandbox's 7-site settlement-002 contribution."""
    scenario, scenario_sha = load_scenario_v2(scenario_path)
    residents = scenario["population"]["residents"]

    subsurface, _ = v1.load_strict_json(repo_root / "examples" / "subsurface-profiles.json")
    atmosphere, _ = v1.load_strict_json(repo_root / "examples" / "atmosphere-profiles.json")
    maintenance, _ = v1.load_strict_json(repo_root / "examples" / "maintenance-profiles.json")
    multilevel, _ = v1.load_strict_json(repo_root / "examples" / "multilevel-construction-resources.json")
    geom = multilevel["quantityInputs"]["geometry"]
    floor_area = (
        v1._to_decimal(geom["internalLength_m"])
        * v1._to_decimal(geom["internalWidth_m"])
        * v1._to_decimal(multilevel["levelCount"])
    )

    site_profiles = [
        _habitat_subsurface_site(
            "earth-subsurface", "earth-underground", subsurface, atmosphere, maintenance, floor_area, residents
        ),
        _habitat_subsurface_site(
            "moon-subsurface", "moon-subsurface", subsurface, atmosphere, maintenance, floor_area, residents
        ),
        _habitat_subsurface_site(
            "mars-subsurface", "mars-subsurface", subsurface, atmosphere, maintenance, floor_area, residents
        ),
        _habitat_standalone_site(
            "earth-underwater",
            "scenarios.json",
            "underwater",
            repo_root,
            residents,
            crewed=True,
            note="Lower-priority standalone underwater exploration fixture modeling surface utility feed interruption (power & water ledgers only).",
        ),
        _habitat_standalone_site(
            "orbital-station",
            "examples/iss-like-station-resource-exploration.json",
            "iss-like-station",
            repo_root,
            residents,
            crewed=True,
            note="Lower-priority standalone ISS-like orbital station fixture modeling intermittent external power windows and cargo water resupply.",
        ),
        _habitat_standalone_site(
            "satellite-platform",
            "examples/satellite-platform-resource-exploration.json",
            "satellite-platform",
            repo_root,
            residents,
            crewed=False,
            note="Lower-priority standalone uncrewed/tended satellite platform fixture (sun/eclipse power windows; 12 h cycle scaled 2x to 24 h).",
        ),
        _habitat_standalone_site(
            "sky-island",
            "examples/sky-island-resource-exploration.json",
            "sky-island",
            repo_root,
            residents,
            crewed=True,
            note="Lower-priority standalone high-altitude sky-island fixture modeling wind-generation interruptions and atmospheric condensation.",
        ),
    ]
    site_profiles.sort(key=lambda sp: sp["site_id"])

    contribution = {
        "schema": CONTRIBUTION_V2_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "repo": "habitat-resource-sandbox",
        "zone_id": "life-support",
        "synthetic": True,
        "site_profiles": site_profiles,
        "services": [
            {
                "service_id": "power_and_water_utilities",
                "direction": "provides",
                "counterpart_zone": None,
                "status": "derived",
                "description": (
                    "7-site comparative power and recycled/local/resupply water ledgers spanning "
                    "Earth, Moon, Mars, underwater, ISS-like orbital station, satellite platform, and sky island."
                ),
            },
            {
                "service_id": "air_revitalization",
                "direction": "provides",
                "counterpart_zone": None,
                "status": "derived",
                "description": (
                    "Synthetic oxygen replenishment and energy-limited CO2 scrubbing ledgers for "
                    "priority Earth, Moon, and Mars subsurface profiles (comparative sites remain not_assessed)."
                ),
            },
            {
                "service_id": "food_supply",
                "direction": "needs",
                "counterpart_zone": "farm",
                "status": "declared_assumption",
                "description": (
                    "Requires controlled-environment caloric food production to meet the 24-resident "
                    "reference dietary demand on crewed sites."
                ),
            },
            {
                "service_id": "excavation_and_earthworks",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Requires subsurface excavation and staged bunker build packages on Earth, Moon, "
                    "and Mars (BG-001..015 unresolved)."
                ),
            },
            {
                "service_id": "equipment_maintenance",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Requires scrubber, water-treatment, and heat-rejection repair support across sites."
                ),
            },
            {
                "service_id": "crew_training",
                "direction": "needs",
                "counterpart_zone": "training-center",
                "status": "planned",
                "description": (
                    "Requires multi-site operator training lessons comparing Earth, Moon, Mars, underwater, and orbital bottlenecks."
                ),
            },
        ],
        "dependencies": [
            {"on_repo": "rural-florida-agriculture", "reason": "Multi-site farm water handoff and caloric food supply balance."},
            {"on_repo": "open-construction-equipment", "reason": "Subsurface bunker earthworks, workshop fabrication bay, and equipment maintenance."},
            {"on_repo": "humanoid-robotics", "reason": "Shared-bus reserve margin and cross-site robotics bay coordination."},
            {"on_repo": "aerial-workload-study", "reason": "Orbital and surface habitat-site survey target alignment."},
            {"on_repo": "uniStemCourseSimulators", "reason": "Multi-site settlement bottleneck simulation curriculum."},
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-002 7-site comparative scenario pending.",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).",
            "Integrated deep-space-ship variant remains deferred pending the five physical ledgers in examples/spaceship-concept-boundary.json.",
            "Sustainability remains not_assessed across all 7 modeled sites.",
            "No physical, life-support, habitation, or construction readiness claimed; synthetic/illustrative prototype only.",
        ],
        "generated_by": (
            "python3 -B settlement_multisite.py emit-habitat "
            "--out examples/settlement-002/contributions/habitat-resource-sandbox.json"
        ),
    }

    errors = validate_contribution_v2(contribution, scenario, scenario_sha)
    if errors:
        raise v1.SettlementError("built habitat v2 contribution failed validation: " + "; ".join(errors))
    return contribution


def _modules_needed(supply: Decimal, demand: Decimal) -> int | None:
    if demand <= 0:
        return 0
    if supply <= 0:
        return None
    return int(math.ceil(float(demand / supply)))


def compute_multisite_balance(
    scenario_path: Path,
    contrib_dir: Path,
) -> tuple[dict[str, Any], str, str, str]:
    """Validate all v2 contributions in contrib_dir and produce JSON/MD/2xCSV reports."""
    scenario, scenario_sha = load_scenario_v2(scenario_path)
    if not contrib_dir.is_dir():
        raise v1.SettlementError(f"contribution directory does not exist: {contrib_dir}")

    contrib_files = sorted(p for p in contrib_dir.iterdir() if p.is_file() and p.suffix == ".json")
    if not contrib_files:
        raise v1.SettlementError(f"no .json contribution files found in {contrib_dir}")

    loaded: list[tuple[Path, bytes, dict[str, Any]]] = []
    seen_repos: dict[str, str] = {}
    all_errors: list[str] = []

    for path in contrib_files:
        try:
            obj, raw = v1.load_strict_json(path)
        except v1.SettlementError as exc:
            all_errors.append(str(exc))
            continue
        errs = validate_contribution_v2(obj, scenario, scenario_sha)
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
        raise v1.SettlementError("contribution validation failed:\n- " + "\n- ".join(all_errors))

    loaded.sort(key=lambda item: item[2]["repo"])

    contrib_records: list[dict[str, Any]] = []
    for path, raw, obj in loaded:
        numeric_entries = sum(
            1
            for sp in obj["site_profiles"]
            for r in sp["resources"]
            if r["status"] != "not_assessed"
        )
        pclass = "operational" if numeric_entries >= 1 else "evidence_or_dimensionless_only"
        contrib_records.append(
            {
                "bytes": len(raw),
                "filename": path.name,
                "numeric_resource_entries_across_sites": numeric_entries,
                "participation_class": pclass,
                "repo": obj["repo"],
                "sha256": v1.sha256_bytes(raw),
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
            "as not_assessed across all 7 sites by design; their not_assessed entries are not "
            "operational data gaps."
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

    # Per-site balance aggregation
    sites_report: dict[str, Any] = {}
    cross_site_comparison: list[dict[str, Any]] = []
    multisite_csv_rows: list[list[str]] = []
    site_summary_rows: list[list[str]] = []

    for site_meta in scenario["sites"]:
        sid = site_meta["site_id"]
        tier = site_meta["tier"]
        app_counts = {"applicable": 0, "limited_envelope": 0, "not_applicable": 0}
        app_by_repo: dict[str, dict[str, str]] = {}

        site_sp_by_repo: dict[str, dict[str, Any]] = {}
        for _, _, obj in loaded:
            sp = next(s for s in obj["site_profiles"] if s["site_id"] == sid)
            site_sp_by_repo[obj["repo"]] = sp
            app_counts[sp["applicability"]] += 1
            app_by_repo[obj["repo"]] = {
                "applicability": sp["applicability"],
                "applicability_note": sp["applicability_note"],
                "zone_id": obj["zone_id"],
            }

        resources_report: dict[str, Any] = {}
        deficit_resources: list[str] = []
        surplus_resources: list[str] = []
        unassessed_resources: list[str] = []
        rel_deficits: list[tuple[Decimal, str]] = []

        for res_name in scenario["resources"]:
            demand_sum = Decimal(0)
            supply_sum = Decimal(0)
            not_assessed_count = 0
            derived_count = 0
            assumption_count = 0
            assessed_numeric_count = 0
            contributors: list[dict[str, Any]] = []

            for _, _, obj in loaded:
                sp = site_sp_by_repo[obj["repo"]]
                matching = [r for r in sp["resources"] if r["resource"] == res_name]
                matching.sort(key=lambda r: r["direction"])
                for entry in matching:
                    st = entry["status"]
                    if st == "not_assessed":
                        not_assessed_count += 1
                    else:
                        assessed_numeric_count += 1
                        val_dec = v1._to_decimal(entry["value"])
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
                            "applicability": sp["applicability"],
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
            demand_f = v1._decimal_to_float(demand_sum)
            supply_f = v1._decimal_to_float(supply_sum)
            net_f = v1._decimal_to_float(net_dec)

            if assessed_numeric_count == 0:
                res_status = "no_assessed_values"
                unassessed_resources.append(res_name)
            elif net_dec < 0:
                res_status = "deficit"
                deficit_resources.append(res_name)
                denom = supply_sum if supply_sum > 0 else Decimal(1)
                rel_deficits.append(((demand_sum - supply_sum) / denom, res_name))
            else:
                res_status = "surplus_or_balanced"
                surplus_resources.append(res_name)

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
            multisite_csv_rows.append(
                [
                    sid,
                    tier,
                    res_name,
                    v1._format_num(supply_f),
                    v1._format_num(demand_f),
                    v1._format_num(net_f),
                    str(derived_count),
                    str(assumption_count),
                    str(not_assessed_count),
                    res_status,
                    "true" if has_gaps else "false",
                ]
            )

        elec_r = resources_report["electricity_kwh_per_day"]
        water_r = resources_report["water_l_per_day"]
        floor_r = resources_report["floor_area_m2"]
        scaling_diag = {
            "electricity_modules_needed": _modules_needed(
                v1._to_decimal(elec_r["supply_total"]), v1._to_decimal(elec_r["demand_total"])
            ),
            "floor_modules_needed": _modules_needed(
                v1._to_decimal(floor_r["supply_total"]), v1._to_decimal(floor_r["demand_total"])
            ),
            "note": (
                "Diagnostic ceiling ratio ceil(total_demand / single_module_supply); "
                "does not alter raw derived totals or certify facility sizing."
            ),
            "water_modules_needed": _modules_needed(
                v1._to_decimal(water_r["supply_total"]), v1._to_decimal(water_r["demand_total"])
            ),
        }

        rel_deficits.sort(key=lambda item: (-item[0], item[1]))
        primary_bottleneck = rel_deficits[0][1] if rel_deficits else "none"

        sites_report[sid] = {
            "applicability_by_repo": app_by_repo,
            "applicability_counts": app_counts,
            "deficit_resources": deficit_resources,
            "meta": site_meta,
            "primary_bottleneck": primary_bottleneck,
            "resources": resources_report,
            "scaling_diagnostic": scaling_diag,
            "surplus_resources": surplus_resources,
            "unassessed_resources": unassessed_resources,
        }

        comp_row = {
            "applicable_repos": app_counts["applicable"],
            "crew_hours_net": resources_report["crew_hours_per_day"]["net"],
            "deficit_count": len(deficit_resources),
            "drone_minutes_net": resources_report["drone_flight_minutes_per_day"]["net"],
            "electricity_net": elec_r["net"],
            "food_kcal_net": resources_report["food_kcal_per_day"]["net"],
            "limited_repos": app_counts["limited_envelope"],
            "not_applicable_repos": app_counts["not_applicable"],
            "primary_bottleneck": primary_bottleneck,
            "robot_hours_net": resources_report["robot_hours_per_day"]["net"],
            "site_id": sid,
            "site_tier": tier,
            "surplus_count": len(surplus_resources),
            "unassessed_resource_count": len(unassessed_resources),
            "water_net": water_r["net"],
        }
        cross_site_comparison.append(comp_row)
        site_summary_rows.append(
            [
                sid,
                tier,
                str(app_counts["applicable"]),
                str(app_counts["limited_envelope"]),
                str(app_counts["not_applicable"]),
                str(len(deficit_resources)),
                str(len(surplus_resources)),
                str(len(unassessed_resources)),
                v1._format_num(elec_r["net"]),
                v1._format_num(water_r["net"]),
                v1._format_num(resources_report["crew_hours_per_day"]["net"]),
                v1._format_num(resources_report["robot_hours_per_day"]["net"]),
                v1._format_num(resources_report["drone_flight_minutes_per_day"]["net"]),
                v1._format_num(resources_report["food_kcal_per_day"]["net"]),
            ]
        )

    # Services aggregation (same as v1)
    declared_service_meta = {s["service_id"]: s for s in scenario["services"]}
    all_service_ids = list(declared_service_meta.keys())
    extra_sids = sorted(
        {
            svc["service_id"]
            for _, _, obj in loaded
            for svc in obj["services"]
            if svc["service_id"] not in declared_service_meta
        }
    )
    all_service_ids.extend(extra_sids)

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

    gates_union = sorted({g for _, _, obj in loaded for g in obj["gates"]})

    report = {
        "contribution_count": len(loaded),
        "contributions": contrib_records,
        "cross_site_comparison": cross_site_comparison,
        "deferred_sites": scenario["deferred_sites"],
        "gates": gates_union,
        "horizon_days": scenario["horizon_days"],
        "notes": [
            "Synthetic AI-assisted multi-site hobby/learning balance ledger; no physical, clinical, biological, agronomic, or construction readiness claimed.",
            "Values with status 'not_assessed' are never imputed into numeric sums and are counted explicitly per site and resource.",
            "BG-001..015 remain UNRESOLVED, integrated deep-space-ship remains deferred, and sustainability remains 'not_assessed'.",
        ],
        "participation": participation,
        "population": scenario["population"],
        "repos_without_contribution": repos_without,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "schema": MULTISITE_BALANCE_SCHEMA,
        "services": {
            "by_service": by_service,
            "cross_zone_edges": cross_zone_edges,
            "unmet_needs": unmet_needs,
            "unused_provides": unused_provides,
        },
        "site_count": len(scenario["sites"]),
        "sites": sites_report,
        "sustainability": "not_assessed",
        "synthetic": True,
        "zones_covered": zones_covered,
        "zones_without_contribution": zones_without,
    }

    # Build deterministic CSVs
    m_buf = io.StringIO(newline="")
    mw = csv.writer(m_buf, lineterminator="\n")
    mw.writerow(
        [
            "site_id",
            "site_tier",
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
    for row in multisite_csv_rows:
        mw.writerow(row)

    s_buf = io.StringIO(newline="")
    sw = csv.writer(s_buf, lineterminator="\n")
    sw.writerow(
        [
            "site_id",
            "site_tier",
            "applicable_repos",
            "limited_repos",
            "not_applicable_repos",
            "deficit_count",
            "surplus_count",
            "unassessed_resource_count",
            "electricity_net",
            "water_net",
            "crew_hours_net",
            "robot_hours_net",
            "drone_minutes_net",
            "food_kcal_net",
        ]
    )
    for row in site_summary_rows:
        sw.writerow(row)

    md_text = render_multisite_markdown(report, scenario)
    return report, md_text, m_buf.getvalue(), s_buf.getvalue()


def render_multisite_markdown(report: dict[str, Any], scenario: dict[str, Any]) -> str:
    lines: list[str] = [
        f"# Multi-Site Settlement Balance Report — `{report['scenario_id']}`",
        "",
        "> **AI-assisted, synthetic hobby/learning artifact.** Sustainability is `not_assessed`,",
        "> `BG-001..015` remain UNRESOLVED, and integrated `deep-space-ship` remains deferred.",
        "> Unassessed resources are counted explicitly per site and never imputed.",
        "> No physical, habitation, life-support, clinical, biological, agronomic, or construction readiness is claimed.",
        "",
        "## Scenario summary",
        "",
        f"- **Scenario ID:** `{report['scenario_id']}`",
        f"- **Scenario SHA-256:** `{report['scenario_sha256']}`",
        f"- **Horizon:** {report['horizon_days']} synthetic days",
        f"- **Reference population:** {report['population']['residents']} residents",
        f"- **Sites modeled:** {report['site_count']} (3 priority subsurface + 4 comparative exploration)",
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
            ", ".join(f"`{r}`" for r in report["participation"]["evidence_or_dimensionless_only"])
            if report["participation"]["evidence_or_dimensionless_only"]
            else "_none_"
        ),
        "",
        f"> {report['participation']['note']}",
        "",
        "## 7-site comparative summary",
        "",
        "| Site | Tier | App / Lim / N/A | Deficits | Electricity net (kWh/d) | Water net (L/d) | Crew net (h/d) | Robot net (h/d) | Drone net (min/d) | Food net (kcal/d) | Primary bottleneck |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    for row in report["cross_site_comparison"]:
        lines.append(
            f"| `{row['site_id']}` | `{row['site_tier']}` | "
            f"{row['applicable_repos']} / {row['limited_repos']} / {row['not_applicable_repos']} | "
            f"{row['deficit_count']} | {v1._format_num(row['electricity_net'])} | "
            f"{v1._format_num(row['water_net'])} | {v1._format_num(row['crew_hours_net'])} | "
            f"{v1._format_num(row['robot_hours_net'])} | {v1._format_num(row['drone_minutes_net'])} | "
            f"{v1._format_num(row['food_kcal_net'])} | `{row['primary_bottleneck']}` |"
        )

    lines.extend(
        [
            "",
            "## Diagnostic module scaling (ceil(demand / single-module supply))",
            "",
            "| Site | Electricity modules | Water modules | Floor modules |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for site_meta in scenario["sites"]:
        sid = site_meta["site_id"]
        sd = report["sites"][sid]["scaling_diagnostic"]
        em = str(sd["electricity_modules_needed"]) if sd["electricity_modules_needed"] is not None else "n/a"
        wm = str(sd["water_modules_needed"]) if sd["water_modules_needed"] is not None else "n/a"
        fm = str(sd["floor_modules_needed"]) if sd["floor_modules_needed"] is not None else "n/a"
        lines.append(f"| `{sid}` | {em} | {wm} | {fm} |")

    lines.extend(["", "## Per-site resource breakdowns", ""])
    evidence_set = set(report["participation"]["evidence_or_dimensionless_only"])
    for site_meta in scenario["sites"]:
        sid = site_meta["site_id"]
        sdata = report["sites"][sid]
        lines.extend(
            [
                f"### `{sid}` ({site_meta['title']} — `{site_meta['tier']}`, {site_meta['gravity_g']} g)",
                "",
                "| Resource | Supply | Demand | Net | Derived | Assumed | `not_assessed` | Status |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        for res_name in scenario["resources"]:
            e = sdata["resources"][res_name]
            lines.append(
                f"| `{res_name}` | {v1._format_num(e['supply_total'])} | "
                f"{v1._format_num(e['demand_total'])} | {v1._format_num(e['net'])} | "
                f"{e['derived_count']} | {e['declared_assumption_count']} | "
                f"{e['not_assessed_count']} | `{e['status']}` |"
            )
        na_repos = sorted(
            r for r, info in sdata["applicability_by_repo"].items() if info["applicability"] == "not_applicable"
        )
        if na_repos:
            lines.append("")
            lines.append(
                "- **Repositories marked `not_applicable` at this site:** "
                + ", ".join(f"`{r}`" for r in na_repos)
            )
        op_gaps = [
            f"`{r}` ({sum(1 for c in sdata['resources'][r]['contributors'] if c['status'] == 'not_assessed' and c['repo'] not in evidence_set)} op)"
            for r in scenario["resources"]
            if any(
                c["status"] == "not_assessed" and c["repo"] not in evidence_set
                for c in sdata["resources"][r]["contributors"]
            )
        ]
        if op_gaps:
            lines.append("- **Operational `not_assessed` entries:** " + ", ".join(op_gaps))
        lines.append("")

    # Deferred sites
    lines.extend(["## Deferred sites", ""])
    for item in report["deferred_sites"]:
        lines.append(
            f"- **`{item['site_id']}`** (`{item['status']}`): {item['reason']} (`{item['boundary_ref']}`)"
        )

    # Services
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

    lines.extend(["", "## Open validation gates (union)", ""])
    for gate in report["gates"]:
        lines.append(f"- {gate}")

    lines.extend(
        [
            "",
            "## Next integration steps",
            "",
            "1. Couple the diagnostic multi-module power and water scaling ratios to site-specific energy storage and outage ledgers across Earth, Moon, Mars, underwater, orbital, satellite, and sky-island profiles.",
            "2. Reduce remaining `not_assessed` resource entries in operational repositories where grounded physical fixtures exist (evidence/dimensionless-only repositories remain `not_assessed` by design).",
            "3. Keep `deep-space-ship` deferred until all five physical ledgers in `examples/spaceship-concept-boundary.json` are authored and verified.",
            "4. Keep human-authority gates (`BG-001..015`, owner review, and `sustainability: not_assessed`) open until verified external engineering, agronomic, and clinical reviews occur.",
            "",
        ]
    )
    return "\n".join(lines)


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        scenario, scenario_sha = load_scenario_v2(Path(args.scenario))
        obj, _ = v1.load_strict_json(Path(args.file))
    except (OSError, v1.SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_contribution_v2(obj, scenario, scenario_sha)
    if errors:
        print(f"INVALID: {args.file}", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 2
    print(
        f"OK: {args.file} (repo={obj['repo']}, zone={obj['zone_id']}, "
        f"sites={len(obj['site_profiles'])})"
    )
    return 0


def _cmd_emit_habitat(args: argparse.Namespace) -> int:
    out_path = Path(args.out)
    try:
        v1._check_safe_output_path(out_path)
        contribution = build_habitat_contribution_v2(scenario_path=Path(args.scenario))
        payload = v1.canonical_json_bytes(contribution)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(payload)
    except (OSError, v1.SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {out_path} ({len(payload)} bytes, sha256={v1.sha256_bytes(payload)})")
    return 0


def _cmd_balance_multisite(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    try:
        v1._check_safe_output_path(out_dir)
        report, md_text, m_csv, s_csv = compute_multisite_balance(
            Path(args.scenario), Path(args.contrib_dir)
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        targets = {
            "multisite-balance.json": v1.canonical_json_bytes(report),
            "multisite-balance.md": md_text.encode("utf-8"),
            "multisite-balance.csv": m_csv.encode("utf-8"),
            "site-summary.csv": s_csv.encode("utf-8"),
        }
        for name in targets:
            v1._check_safe_output_path(out_dir / name)
        for name, data in targets.items():
            (out_dir / name).write_bytes(data)
    except (OSError, v1.SettlementError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    digests = ", ".join(f"{k}={v1.sha256_bytes(v)[:12]}" for k, v in targets.items())
    print(f"Wrote multi-site balance reports to {out_dir} ({digests})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate settlement-002 7-site contributions and compute deterministic multi-site balances."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-contribution", help="Validate one settlement-contribution/2 JSON file.")
    p_val.add_argument("file", help="Path to contribution JSON file.")
    p_val.add_argument(
        "--scenario",
        default=str(DEFAULT_SCENARIO_V2_PATH),
        help="Path to settlement-scenario/2 JSON file.",
    )
    p_val.set_defaults(func=_cmd_validate)

    p_emit = sub.add_parser("emit-habitat", help="Emit habitat-resource-sandbox 7-site contribution JSON.")
    p_emit.add_argument(
        "--scenario",
        default=str(DEFAULT_SCENARIO_V2_PATH),
        help="Path to settlement-scenario/2 JSON file.",
    )
    p_emit.add_argument("--out", required=True, help="Output contribution JSON file path.")
    p_emit.set_defaults(func=_cmd_emit_habitat)

    p_bal = sub.add_parser(
        "balance-multisite",
        help="Compute deterministic 7-site balance JSON, Markdown, and CSV reports.",
    )
    p_bal.add_argument("scenario", help="Path to settlement-scenario/2 JSON file.")
    p_bal.add_argument("contrib_dir", help="Directory containing contribution *.json files.")
    p_bal.add_argument("--out", required=True, help="Output directory for balance artifacts.")
    p_bal.set_defaults(func=_cmd_balance_multisite)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
