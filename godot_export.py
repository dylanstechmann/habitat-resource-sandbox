#!/usr/bin/env python3
"""Pure-stdlib settlement-002 Godot walkthrough data exporter and validator.

Consumes the frozen settlement-002 scenario, 14-repo 7-site balance JSON,
site-summary CSV, and miniature multi-level construction fixture under a given
repository root, cross-verifies them, and emits canonical JSON for the 3D
Godot walkthrough.

AI-assisted personal hobby and learning prototype. BG-001..015 remain
UNRESOLVED, sustainability remains ``not_assessed``, and integrated
``deep-space-ship`` remains deferred. No physical, habitation, life-support,
clinical, biological, agronomic, fabrication, or construction readiness is
claimed.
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
import sys
from typing import Any

from construction_import import _read_source
from multilevel_import import compare_multilevel_construction
import settlement as v1
import settlement_multisite as v2

WALKTHROUGH_SCHEMA = "habitat-resource-sandbox/godot-walkthrough-data/1"
DEFAULT_OUT_REL_PATH = Path("godot") / "data" / "walkthrough-scene.json"

INPUT_REL_PATHS = {
    "scenario_json": Path("examples/settlement-002/scenario.json"),
    "multisite_balance_json": Path("examples/settlement-002/balance/multisite-balance.json"),
    "site_summary_csv": Path("examples/settlement-002/balance/site-summary.csv"),
    "multilevel_construction_json": Path("examples/multilevel-construction-resources.json"),
}

EXPECTED_CSV_HEADERS = [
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

CSV_NET_RESOURCE_MAP = {
    "electricity_net": "electricity_kwh_per_day",
    "water_net": "water_l_per_day",
    "crew_hours_net": "crew_hours_per_day",
    "robot_hours_net": "robot_hours_per_day",
    "drone_minutes_net": "drone_flight_minutes_per_day",
    "food_kcal_net": "food_kcal_per_day",
}

BOOKKEEPING_LEVEL_DEFS = (
    (
        1,
        "farm and lighting",
        "Not a crop plan, lighting design, thermal model or food-closure analysis.",
    ),
    (
        2,
        "life-support and machinery",
        "Not an ECLSS design, machinery layout, maintenance plan or reliability model.",
    ),
    (
        3,
        "reserves and storage",
        "Not a stockpile design, logistics plan, radiation shield or emergency reserve analysis.",
    ),
)

BUNKER_GATE_IDS = tuple(f"BG-{idx:03d}" for idx in range(1, 16))
ZONE_RING_RADIUS = 18.0

SKY_THEME_HINTS = {
    "earth-subsurface": "subsurface_earth",
    "moon-subsurface": "lunar_vacuum_regolith",
    "mars-subsurface": "martian_thin_co2",
    "earth-underwater": "subsea_umbilical",
    "orbital-station": "orbital_microgravity",
    "satellite-platform": "satellite_tended",
    "sky-island": "high_altitude_sky",
}


def _clean_zero(value: float) -> float:
    return 0.0 if value == 0.0 else value


def _decimal_sum_float(values: list[float]) -> float:
    return float(sum((v1._to_decimal(v) for v in values), Decimal(0)))


def _read_regular_utf8(path: Path) -> tuple[str, bytes, str]:
    raw = _read_source(path)
    digest = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: invalid UTF-8: {exc}") from exc
    return text, raw, digest


def _read_strict_json_regular(path: Path) -> tuple[Any, bytes, str]:
    text, raw, digest = _read_regular_utf8(path)
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=v1._reject_duplicate_keys,
            parse_constant=v1._reject_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return parsed, raw, digest


def _read_site_summary_csv(path: Path) -> tuple[list[dict[str, str]], bytes, str]:
    text, raw, digest = _read_regular_utf8(path)
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != EXPECTED_CSV_HEADERS:
        raise ValueError(
            f"{path}: unexpected CSV header {reader.fieldnames!r}; expected {EXPECTED_CSV_HEADERS!r}"
        )
    rows = list(reader)
    if not rows:
        raise ValueError(f"{path}: site-summary.csv contains no rows")
    for line_no, row in enumerate(rows, start=2):
        if None in row or any(row[col] is None for col in EXPECTED_CSV_HEADERS):
            raise ValueError(f"{path}: malformed CSV row at line {line_no}")
    return rows, raw, digest


def _cross_verify_balance_and_csv(
    scenario: dict[str, Any],
    scenario_sha256: str,
    balance: dict[str, Any],
    csv_rows: list[dict[str, str]],
) -> None:
    if balance.get("schema") != v2.MULTISITE_BALANCE_SCHEMA:
        raise ValueError(f"multisite-balance schema mismatch: {balance.get('schema')!r}")
    if balance.get("scenario_id") != scenario["scenario_id"]:
        raise ValueError("multisite-balance scenario_id mismatch")
    if balance.get("scenario_sha256") != scenario_sha256:
        raise ValueError("multisite-balance scenario_sha256 does not match scenario.json bytes")
    if balance.get("synthetic") is not True:
        raise ValueError("multisite-balance synthetic must be true")
    if balance.get("sustainability") != "not_assessed":
        raise ValueError("multisite-balance sustainability must remain 'not_assessed'")

    deferred = balance.get("deferred_sites")
    if deferred != scenario["deferred_sites"] or not deferred:
        raise ValueError("multisite-balance deferred_sites mismatch")
    if deferred[0].get("site_id") != "deep-space-ship" or deferred[0].get("status") != "deferred":
        raise ValueError("deep-space-ship must remain deferred")

    expected_site_ids = [s["site_id"] for s in scenario["sites"]]
    csv_site_ids = [row["site_id"] for row in csv_rows]
    if csv_site_ids != expected_site_ids:
        raise ValueError(
            f"site-summary.csv site order/set {csv_site_ids!r} != scenario sites {expected_site_ids!r}"
        )

    sites_dict = balance.get("sites")
    if not isinstance(sites_dict, dict) or set(sites_dict.keys()) != set(expected_site_ids):
        raise ValueError("multisite-balance sites do not match scenario sites")

    comparison_by_site = {
        row["site_id"]: row for row in balance.get("cross_site_comparison", [])
    }
    if set(comparison_by_site.keys()) != set(expected_site_ids):
        raise ValueError("multisite-balance cross_site_comparison does not cover all sites")

    canonical_resources = scenario["resources"]
    for site_meta, csv_row in zip(scenario["sites"], csv_rows):
        sid = site_meta["site_id"]
        site_rep = sites_dict[sid]
        comp_row = comparison_by_site[sid]

        if csv_row["site_tier"] != site_meta["tier"] or comp_row["site_tier"] != site_meta["tier"]:
            raise ValueError(f"{sid}: site_tier mismatch between scenario, balance, and CSV")

        app_counts = site_rep["applicability_counts"]
        checks = (
            ("applicable_repos", app_counts["applicable"]),
            ("limited_repos", app_counts["limited_envelope"]),
            ("not_applicable_repos", app_counts["not_applicable"]),
            ("deficit_count", len(site_rep["deficit_resources"])),
            ("surplus_count", len(site_rep["surplus_resources"])),
            ("unassessed_resource_count", len(site_rep["unassessed_resources"])),
        )
        for col, expected_int in checks:
            if int(csv_row[col]) != expected_int or comp_row[col] != expected_int:
                raise ValueError(f"{sid}: {col} mismatch vs site-summary.csv ({csv_row[col]} != {expected_int})")

        total_res_classified = (
            len(site_rep["deficit_resources"])
            + len(site_rep["surplus_resources"])
            + len(site_rep["unassessed_resources"])
        )
        if total_res_classified != len(canonical_resources):
            raise ValueError(f"{sid}: classified resource count {total_res_classified} != {len(canonical_resources)}")

        res_map = site_rep["resources"]
        if set(res_map.keys()) != set(canonical_resources):
            raise ValueError(f"{sid}: missing canonical resources in balance")

        for csv_col, res_name in CSV_NET_RESOURCE_MAP.items():
            net_val = res_map[res_name]["net"]
            if v1._format_num(net_val) != csv_row[csv_col]:
                raise ValueError(
                    f"{sid}.{res_name}: CSV value {csv_row[csv_col]!r} != formatted balance {v1._format_num(net_val)!r}"
                )
            if not math.isclose(net_val, float(csv_row[csv_col]), rel_tol=1e-9, abs_tol=1e-6):
                raise ValueError(f"{sid}.{res_name}: numeric mismatch vs site-summary.csv")


def _zone_applicability(repo_apps: dict[str, dict[str, str]]) -> str:
    values = [info["applicability"] for info in repo_apps.values()]
    if all(v == "not_applicable" for v in values):
        return "not_applicable"
    if all(v == "applicable" for v in values):
        return "applicable"
    return "limited_envelope"


def _compute_site_zone_state(
    zone: dict[str, Any],
    site_rep: dict[str, Any],
    canonical_resources: list[str],
    evidence_only_repos: set[str],
) -> dict[str, Any]:
    zid = zone["zone_id"]
    repos = zone["repos"]
    repo_apps = {repo: dict(site_rep["applicability_by_repo"][repo]) for repo in repos}
    applicability = _zone_applicability(repo_apps)

    supplied: dict[str, dict[str, Any]] = {}
    demanded: dict[str, dict[str, Any]] = {}
    assessed_count = 0
    not_assessed_count = 0

    for res_name in canonical_resources:
        rinfo = site_rep["resources"][res_name]
        sup_vals: list[float] = []
        dem_vals: list[float] = []
        for contrib in rinfo["contributors"]:
            if contrib["zone_id"] != zid:
                continue
            if contrib["status"] == "not_assessed":
                not_assessed_count += 1
                continue
            assessed_count += 1
            val = float(contrib["value"])
            if contrib["direction"] == "supply":
                sup_vals.append(val)
            else:
                dem_vals.append(val)
        if sup_vals:
            supplied[res_name] = {
                "value": _decimal_sum_float(sup_vals),
                "site_status": rinfo["status"],
            }
        if dem_vals:
            demanded[res_name] = {
                "value": _decimal_sum_float(dem_vals),
                "site_status": rinfo["status"],
            }

    all_evidence_only = all(repo in evidence_only_repos for repo in repos)
    if applicability == "not_applicable":
        visual_status = "not_applicable"
        reason = "All zone repositories are marked not_applicable at this site."
    elif all_evidence_only:
        visual_status = "evidence_only"
        reason = "Evidence-only or dimensionless-model zone; physical resources remain not_assessed by design."
    elif applicability == "limited_envelope":
        visual_status = "deficit_or_limited"
        reason = "Zone operates under a limited_envelope constraint at this site."
    else:
        supplied_statuses = {entry["site_status"] for entry in supplied.values()}
        if supplied_statuses and "deficit" not in supplied_statuses:
            visual_status = "surplus"
            reason = "Applicable zone whose supplied physical resources are in site-level surplus_or_balanced."
        else:
            visual_status = "deficit_or_limited"
            reason = "Zone supplies or depends on site-level deficit resources."

    return {
        "applicability": applicability,
        "visual_status": visual_status,
        "visual_status_reason": reason,
        "assessed_entry_count": assessed_count,
        "not_assessed_entry_count": not_assessed_count,
        "repo_applicabilities": {
            repo: {
                "applicability": info["applicability"],
                "applicability_note": info["applicability_note"],
            }
            for repo, info in sorted(repo_apps.items())
        },
        "supplied_resources": supplied,
        "demanded_resources": demanded,
    }


def _build_zones(
    scenario: dict[str, Any],
    balance: dict[str, Any],
    evidence_only_repos: set[str],
) -> list[dict[str, Any]]:
    zones_out: list[dict[str, Any]] = []
    by_service = balance["services"]["by_service"]
    total = len(scenario["zones"])
    for idx, zone in enumerate(scenario["zones"]):
        zid = zone["zone_id"]
        repos = list(zone["repos"])
        ev_count = sum(1 for r in repos if r in evidence_only_repos)
        if ev_count == len(repos):
            pclass = "evidence_or_dimensionless_only"
        elif ev_count == 0:
            pclass = "operational"
        else:
            pclass = "mixed"

        angle_rad = 2.0 * math.pi * idx / total
        angle_deg = _clean_zero(round(360.0 * idx / total, 6))
        pos_x = _clean_zero(round(ZONE_RING_RADIUS * math.cos(angle_rad), 6))
        pos_z = _clean_zero(round(ZONE_RING_RADIUS * math.sin(angle_rad), 6))

        services_provided = sorted(
            sid
            for sid, sdata in by_service.items()
            if any(p["zone_id"] == zid for p in sdata["providers"])
        )
        services_needed = sorted(
            sid
            for sid, sdata in by_service.items()
            if any(n["zone_id"] == zid for n in sdata["needers"])
        )

        zones_out.append(
            {
                "zone_id": zid,
                "title": zone["title"],
                "index": idx,
                "repos": repos,
                "participation_class": pclass,
                "layout": {
                    "kind": "deterministic_radial",
                    "non_metric_diorama_units": True,
                    "radius": ZONE_RING_RADIUS,
                    "angle_deg": angle_deg,
                    "angle_rad": _clean_zero(round(angle_rad, 6)),
                    "position": [pos_x, 0.0, pos_z],
                },
                "services_provided": services_provided,
                "services_needed": services_needed,
            }
        )
    return zones_out


def _build_sites(
    scenario: dict[str, Any],
    balance: dict[str, Any],
    evidence_only_repos: set[str],
) -> list[dict[str, Any]]:
    canonical_resources = scenario["resources"]
    sites_out: list[dict[str, Any]] = []
    for site_meta in scenario["sites"]:
        sid = site_meta["site_id"]
        site_rep = balance["sites"][sid]

        resources_out: dict[str, Any] = {}
        for res_name in canonical_resources:
            rinfo = site_rep["resources"][res_name]
            resources_out[res_name] = {
                "supply_total": rinfo["supply_total"],
                "demand_total": rinfo["demand_total"],
                "net": rinfo["net"],
                "status": rinfo["status"],
                "derived_count": rinfo["derived_count"],
                "declared_assumption_count": rinfo["declared_assumption_count"],
                "not_assessed_count": rinfo["not_assessed_count"],
                "has_unassessed_gaps": rinfo["has_unassessed_gaps"],
            }

        zone_states = {
            zone["zone_id"]: _compute_site_zone_state(
                zone, site_rep, canonical_resources, evidence_only_repos
            )
            for zone in scenario["zones"]
        }

        sites_out.append(
            {
                "site_id": sid,
                "title": site_meta["title"],
                "tier": site_meta["tier"],
                "gravity_g": site_meta["gravity_g"],
                "atmosphere_mode": site_meta["atmosphere_mode"],
                "resupply_mode": site_meta["resupply_mode"],
                "source_fixture": site_meta["source_fixture"],
                "sky_theme_hint": SKY_THEME_HINTS.get(sid, "synthetic_site"),
                "primary_bottleneck": site_rep["primary_bottleneck"],
                "applicability_counts": dict(site_rep["applicability_counts"]),
                "summary_counts": {
                    "deficit_count": len(site_rep["deficit_resources"]),
                    "surplus_count": len(site_rep["surplus_resources"]),
                    "unassessed_resource_count": len(site_rep["unassessed_resources"]),
                },
                "scaling_diagnostic": dict(site_rep["scaling_diagnostic"]),
                "resources": resources_out,
                "zones": zone_states,
            }
        )
    return sites_out


def _build_bunker_core(
    multilevel_doc: dict[str, Any],
    multilevel_sha256: str,
) -> dict[str, Any]:
    geom_in = multilevel_doc["quantityInputs"]["geometry"]
    internal_m = [
        float(geom_in["internalLength_m"]),
        float(geom_in["internalWidth_m"]),
        float(geom_in["internalHeight_m"]),
    ]

    levels_raw = multilevel_doc["quantities"]["multilevel"]["levels"]
    if len(levels_raw) != len(BOOKKEEPING_LEVEL_DEFS):
        raise ValueError("multilevel fixture must contain exactly 3 levels")

    bookkeeping_levels: list[dict[str, Any]] = []
    for (lvl_idx, label, what_not), lvl_data in zip(BOOKKEEPING_LEVEL_DEFS, levels_raw):
        if lvl_data["levelIndex"] != lvl_idx:
            raise ValueError(f"multilevel fixture levelIndex mismatch: {lvl_data['levelIndex']} != {lvl_idx}")
        bookkeeping_levels.append(
            {
                "level_index": lvl_idx,
                "label": label,
                "what_label_is_not": what_not,
                "bookkeeping_only": True,
                "diorama_y_level_index": lvl_idx - 1,
                "quantities": dict(lvl_data),
            }
        )

    fixture_gates = set(multilevel_doc["unresolvedGateIds"])
    gates = [
        {
            "gate_id": gate_id,
            "status": "UNRESOLVED",
            "authority": "human_authority_required",
            "in_miniature_fixture": gate_id in fixture_gates,
        }
        for gate_id in BUNKER_GATE_IDS
    ]

    ce = multilevel_doc["constructionEnergy"]
    miniature_summary = {
        "source_path": INPUT_REL_PATHS["multilevel_construction_json"].as_posix(),
        "source_sha256": multilevel_sha256,
        "exportId": multilevel_doc["exportId"],
        "exportType": multilevel_doc["exportType"],
        "projectId": multilevel_doc["projectId"],
        "status": multilevel_doc["status"],
        "resourceScope": multilevel_doc["resourceScope"],
        "unitSystem": multilevel_doc["unitSystem"],
        "constructionAuthorized": multilevel_doc["constructionAuthorized"],
        "physicalValidationPerformed": multilevel_doc["physicalValidationPerformed"],
        "habitatDailyOperatingDemandIncluded": multilevel_doc["habitatDailyOperatingDemandIncluded"],
        "habitable": multilevel_doc["habitable"],
        "nonHabitable": multilevel_doc["nonHabitable"],
        "constructionBlocked": multilevel_doc["constructionBlocked"],
        "readinessStatus": multilevel_doc["readinessStatus"],
        "levelCount": multilevel_doc["levelCount"],
        "unresolvedGateIds": list(multilevel_doc["unresolvedGateIds"]),
        "provenance": dict(multilevel_doc["provenance"]),
        "quantityInputs": dict(multilevel_doc["quantityInputs"]),
        "quantities": dict(multilevel_doc["quantities"]),
        "constructionEnergy": {
            "modeledOnlySubtotal_kWh": ce["modeledOnlySubtotal_kWh"],
            "modeledAssumptionCount": ce["modeledAssumptionCount"],
            "modeledWorkPackageIds": list(ce["modeledWorkPackageIds"]),
            "unknownWorkPackageIds": list(ce["unknownWorkPackageIds"]),
            "unknownWorkPackageCount": ce["unknownWorkPackageCount"],
            "modeledFleetIds": list(ce["modeledFleetIds"]),
            "unknownFleetIds": list(ce["unknownFleetIds"]),
            "unknownFleetCount": ce["unknownFleetCount"],
            "projectEnergyEstimateAvailable": ce["projectEnergyEstimateAvailable"],
            "notice": ce["notice"],
        },
        "verticalTransportEnergy": dict(multilevel_doc["verticalTransportEnergy"]),
        "notice": multilevel_doc["notice"],
    }

    return {
        "fixture_kind": "miniature_consumer_fixture",
        "internal_m": internal_m,
        "level_count": multilevel_doc["levelCount"],
        "diorama_scale_note": (
            "Non-metric illustrative 3D diorama: radial zone coordinates and stacked "
            "bunker block proportions are visual walkthrough guides only, not metric "
            "CAD, architectural geometry, or scaled fabrication models. Nominal "
            "miniature consumer fixture interior dimensions (2.0 m x 1.5 m x 1.8 m "
            "per level) are one-time synthetic arithmetic inputs only; construction "
            "remains blocked and non-habitable."
        ),
        "bookkeeping_note": (
            "The three levels are fiction-inspired illustrative bookkeeping labels "
            "only (from docs/multi-level-bunker.md), not architecture, and do not "
            "allocate modeled energy, water, food, or maintenance to specific levels."
        ),
        "bookkeeping_levels": bookkeeping_levels,
        "gates": gates,
        "sustainability": "not_assessed",
        "habitable": False,
        "non_habitable": True,
        "construction_blocked": True,
        "construction_authorized": False,
        "physical_validation_performed": False,
        "habitat_daily_operating_demand_included": False,
        "miniature_consumer_fixture": miniature_summary,
    }


def _build_services(scenario: dict[str, Any], balance: dict[str, Any]) -> dict[str, Any]:
    by_service = balance["services"]["by_service"]
    items = []
    for svc in scenario["services"]:
        sid = svc["service_id"]
        bdata = by_service[sid]
        items.append(
            {
                "service_id": sid,
                "provider_zone": svc["provider_zone"],
                "description": svc["description"],
                "providers": [
                    {
                        "repo": p["repo"],
                        "zone_id": p["zone_id"],
                        "status": p["status"],
                    }
                    for p in bdata["providers"]
                ],
                "needers": [
                    {
                        "repo": n["repo"],
                        "zone_id": n["zone_id"],
                        "status": n["status"],
                    }
                    for n in bdata["needers"]
                ],
            }
        )
    return {
        "count": len(items),
        "unmet_needs": list(balance["services"]["unmet_needs"]),
        "unused_provides": list(balance["services"]["unused_provides"]),
        "items": items,
        "cross_zone_edges": list(balance["services"]["cross_zone_edges"]),
    }


def build_walkthrough_scene(root: Path) -> dict[str, Any]:
    """Read frozen settlement-002 and multilevel fixtures under root and build scene JSON."""
    root = Path(root)
    scenario_path = root / INPUT_REL_PATHS["scenario_json"]
    balance_path = root / INPUT_REL_PATHS["multisite_balance_json"]
    csv_path = root / INPUT_REL_PATHS["site_summary_csv"]
    multilevel_path = root / INPUT_REL_PATHS["multilevel_construction_json"]

    scenario, scenario_raw, scenario_sha = _read_strict_json_regular(scenario_path)
    scenario_errors = v2.validate_scenario_v2(scenario)
    if scenario_errors:
        raise ValueError("invalid scenario.json:\n- " + "\n- ".join(scenario_errors))

    balance, balance_raw, balance_sha = _read_strict_json_regular(balance_path)
    csv_rows, csv_raw, csv_sha = _read_site_summary_csv(csv_path)
    _cross_verify_balance_and_csv(scenario, scenario_sha, balance, csv_rows)

    multilevel_doc, multilevel_raw, multilevel_sha = _read_strict_json_regular(multilevel_path)
    compare_multilevel_construction(multilevel_path, expected_sha256=multilevel_sha)

    evidence_only_repos = set(balance["participation"]["evidence_or_dimensionless_only"])
    bunker_core = _build_bunker_core(multilevel_doc, multilevel_sha)

    return {
        "schema": WALKTHROUGH_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "horizon_days": scenario["horizon_days"],
        "population": dict(scenario["population"]),
        "synthetic": True,
        "sustainability": balance["sustainability"],
        "disclaimer": scenario["disclaimer"],
        "honesty_notice": (
            "Personal hobby and learning prototype with visible AI-assisted "
            "(agent-run) analysis. All values, 3D diorama positions, and zone "
            "summaries are synthetic and illustrative; BG-001..015 remain "
            "UNRESOLVED, sustainability remains not_assessed, and integrated "
            "deep-space-ship remains deferred. No physical, habitation, "
            "life-support, clinical, biological, agronomic, fabrication, or "
            "construction readiness is claimed."
        ),
        "provenance": {
            "ai_assisted": True,
            "project_framing": "Personal hobby and learning prototype with visible AI-assisted (agent-run) analysis.",
            "physical_validation_performed": False,
            "habitation_authorized": False,
            "construction_authorized": False,
            "inputs": {
                "scenario_json": {
                    "path": INPUT_REL_PATHS["scenario_json"].as_posix(),
                    "sha256": scenario_sha,
                    "bytes": len(scenario_raw),
                },
                "multisite_balance_json": {
                    "path": INPUT_REL_PATHS["multisite_balance_json"].as_posix(),
                    "sha256": balance_sha,
                    "bytes": len(balance_raw),
                },
                "site_summary_csv": {
                    "path": INPUT_REL_PATHS["site_summary_csv"].as_posix(),
                    "sha256": csv_sha,
                    "bytes": len(csv_raw),
                },
                "multilevel_construction_json": {
                    "path": INPUT_REL_PATHS["multilevel_construction_json"].as_posix(),
                    "sha256": multilevel_sha,
                    "bytes": len(multilevel_raw),
                },
            },
        },
        "resource_order": list(scenario["resources"]),
        "participation": dict(balance["participation"]),
        "zones": _build_zones(scenario, balance, evidence_only_repos),
        "sites": _build_sites(scenario, balance, evidence_only_repos),
        "deferred_sites": list(balance["deferred_sites"]),
        "bunker_core": bunker_core,
        "gates": {
            "bunker_gates": list(bunker_core["gates"]),
            "resolved_count": 0,
            "unresolved_count": len(BUNKER_GATE_IDS),
            "all_unresolved": True,
            "settlement_union_gates": list(balance["gates"]),
        },
        "services": _build_services(scenario, balance),
    }


def canonical_walkthrough_json(data: dict[str, Any]) -> str:
    """Serialize walkthrough scene dict as canonical sorted-key UTF-8 LF JSON."""
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"


def validate_walkthrough_scene(data: dict[str, Any], root: Path) -> None:
    """Validate walkthrough scene payload against invariants and fresh rebuild under root."""
    if not isinstance(data, dict):
        raise ValueError("walkthrough scene root must be a JSON object")
    if data.get("schema") != WALKTHROUGH_SCHEMA:
        raise ValueError(f"schema must be {WALKTHROUGH_SCHEMA!r}")
    if data.get("synthetic") is not True:
        raise ValueError("synthetic must be true")
    if data.get("sustainability") != "not_assessed":
        raise ValueError("sustainability must remain 'not_assessed'")

    bunker = data.get("bunker_core")
    if not isinstance(bunker, dict):
        raise ValueError("bunker_core must be an object")
    if bunker.get("fixture_kind") != "miniature_consumer_fixture":
        raise ValueError("bunker_core.fixture_kind must be 'miniature_consumer_fixture'")
    if bunker.get("internal_m") != [2.0, 1.5, 1.8]:
        raise ValueError("bunker_core.internal_m must be [2.0, 1.5, 1.8]")
    scale_note = bunker.get("diorama_scale_note")
    if not isinstance(scale_note, str) or "non-metric" not in scale_note.lower():
        raise ValueError("bunker_core.diorama_scale_note must explicitly state non-metric scale")
    if bunker.get("sustainability") != "not_assessed":
        raise ValueError("bunker_core.sustainability must remain 'not_assessed'")
    for key, expected_bool in (
        ("habitable", False),
        ("non_habitable", True),
        ("construction_blocked", True),
        ("construction_authorized", False),
        ("physical_validation_performed", False),
        ("habitat_daily_operating_demand_included", False),
    ):
        if bunker.get(key) is not expected_bool:
            raise ValueError(f"bunker_core.{key} must be {expected_bool}")

    levels = bunker.get("bookkeeping_levels")
    expected_levels = [(lvl_idx, label) for lvl_idx, label, _ in BOOKKEEPING_LEVEL_DEFS]
    if not isinstance(levels, list) or [
        (item.get("level_index"), item.get("label"))
        for item in levels
        if isinstance(item, dict)
    ] != expected_levels:
        raise ValueError("bunker_core.bookkeeping_levels must match the 3 docs/multi-level-bunker.md labels")

    bunker_gates = bunker.get("gates")
    if not isinstance(bunker_gates, list) or [
        (g.get("gate_id"), g.get("status"))
        for g in bunker_gates
        if isinstance(g, dict)
    ] != [(gid, "UNRESOLVED") for gid in BUNKER_GATE_IDS]:
        raise ValueError("bunker_core.gates must keep all BG-001..015 UNRESOLVED")

    gates_section = data.get("gates")
    if not isinstance(gates_section, dict) or gates_section.get("resolved_count") != 0 or gates_section.get("unresolved_count") != 15:
        raise ValueError("gates must keep resolved_count=0 and unresolved_count=15")

    deferred = data.get("deferred_sites")
    if (
        not isinstance(deferred, list)
        or not deferred
        or not isinstance(deferred[0], dict)
        or deferred[0].get("site_id") != "deep-space-ship"
    ):
        raise ValueError("deferred_sites[0] must preserve deferred deep-space-ship")

    expected = build_walkthrough_scene(Path(root))
    provenance = data.get("provenance")
    if not isinstance(provenance, dict):
        raise ValueError("provenance must be an object")
    actual_inputs = provenance.get("inputs")
    if actual_inputs != expected["provenance"]["inputs"]:
        raise ValueError("provenance.inputs sha256/bytes mismatch against repository inputs")

    if canonical_walkthrough_json(data) != canonical_walkthrough_json(expected):
        raise ValueError("walkthrough scene does not match canonical build_walkthrough_scene(root) output")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export or verify settlement-002 Godot walkthrough JSON."
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSON path (default: godot/data/walkthrough-scene.json).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that the target JSON exists, is valid, and matches canonical exporter bytes.",
    )
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent
    out_path = root / DEFAULT_OUT_REL_PATH if args.out is None else Path(args.out)

    try:
        scene = build_walkthrough_scene(root)
        validate_walkthrough_scene(scene, root)
        expected_text = canonical_walkthrough_json(scene)
        expected_bytes = expected_text.encode("utf-8")

        if args.check:
            existing_data, existing_raw, existing_sha = _read_strict_json_regular(out_path)
            validate_walkthrough_scene(existing_data, root)
            if existing_raw != expected_bytes:
                raise ValueError(
                    f"{out_path} bytes ({len(existing_raw)} bytes, sha256={existing_sha}) "
                    f"do not match canonical export ({len(expected_bytes)} bytes, "
                    f"sha256={hashlib.sha256(expected_bytes).hexdigest()})"
                )
            print(
                f"OK: {out_path} ({len(expected_bytes)} bytes, sha256={existing_sha})"
            )
            return 0

        v1._check_safe_output_path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(expected_bytes)
        out_sha = hashlib.sha256(expected_bytes).hexdigest()
        print(f"Wrote {out_path} ({len(expected_bytes)} bytes, sha256={out_sha})")
        return 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
