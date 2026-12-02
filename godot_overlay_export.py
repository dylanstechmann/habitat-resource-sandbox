#!/usr/bin/env python3
"""Zero-breakage Godot 3D overlay sidecar exporter for settlement-006.

Reads the deterministic settlement-006 Phase-3 allocation and Phase-1 closure
studies:
  - examples/settlement-006/allocation/allocation.json
  - examples/settlement-006/deep-space-radiator-o2-closure.json
  - examples/settlement-006/habitat-bus-closure-study.json

and emits the optional sidecar JSON ``godot/data/settlement-006-overlay.json``
loaded gracefully by the Godot 4.7.2 walkthrough HUD ("Trade Study [O]"),
strictly leaving ``godot_export.py`` and ``godot/data/walkthrough-scene.json``
byte-untouched.

Pure Python standard library only (Python 3.11 + 3.12 compatible, zero
``/workspace/`` host paths). AI-assisted personal hobby and learning prototype.
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, ``habitability_assessed`` remains
``false``, and ``non_habitable`` remains ``true``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from settlement_006_contract import (
    ALLOCATION_SCHEMA,
    PRIMARY_TIE_BREAK_MODE,
    REPO_ROOT,
    canonical_json_bytes,
    load_strict_json,
    sha256_bytes,
)

OVERLAY_SCHEMA = "habitat-resource-sandbox/godot-settlement-006-overlay/1"
DEFAULT_ALLOCATION_REL = Path("examples/settlement-006/allocation/allocation.json")
DEFAULT_DS_CLOSURE_REL = Path("examples/settlement-006/deep-space-radiator-o2-closure.json")
DEFAULT_BUS_CLOSURE_REL = Path("examples/settlement-006/habitat-bus-closure-study.json")
DEFAULT_OUT_REL = Path("godot/data/settlement-006-overlay.json")

WALKTHROUGH_SITE_IDS: frozenset[str] = frozenset({
    "earth-subsurface",
    "moon-subsurface",
    "mars-subsurface",
    "earth-underwater",
    "orbital-station",
    "satellite-platform",
    "sky-island",
})


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ValueError(f"refusing to write through symlink path: {path}")


def _read_regular_json(path: Path) -> tuple[dict[str, Any], bytes, str]:
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"expected regular non-symlink JSON file: {path}")
    obj, raw = load_strict_json(path)
    if not isinstance(obj, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return obj, raw, sha256_bytes(raw)


def _check_no_workspace_paths(obj: Any, prefix: str = "overlay") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise ValueError(f"{prefix} must not contain host '/workspace/' path")
    elif isinstance(obj, dict):
        for key, val in obj.items():
            if isinstance(key, str) and ("/workspace/" in key or key.strip() == "/workspace"):
                raise ValueError(f"{prefix} key {key!r} must not contain host '/workspace/' path")
            _check_no_workspace_paths(val, f"{prefix}.{key}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _check_no_workspace_paths(item, f"{prefix}[{idx}]")


def build_overlay_payload(root: Path = REPO_ROOT) -> dict[str, Any]:
    """Build the canonical settlement-006 Godot overlay sidecar dict from repo files."""
    root = Path(root).resolve()
    alloc_path = root / DEFAULT_ALLOCATION_REL
    ds_path = root / DEFAULT_DS_CLOSURE_REL
    bus_path = root / DEFAULT_BUS_CLOSURE_REL

    alloc, alloc_raw, alloc_sha = _read_regular_json(alloc_path)
    ds, ds_raw, ds_sha = _read_regular_json(ds_path)
    bus, bus_raw, bus_sha = _read_regular_json(bus_path)

    if alloc.get("schema") != ALLOCATION_SCHEMA or alloc.get("scenario_id") != "settlement-006":
        raise ValueError(f"unexpected allocation schema/scenario in {alloc_path}")
    if ds.get("schema") != "deep-space-radiator-o2-closure/1":
        raise ValueError(f"unexpected deep-space closure schema in {ds_path}")
    if bus.get("schema") != "habitat-bus-closure-study/1":
        raise ValueError(f"unexpected bus closure schema in {bus_path}")

    # Verify allocation's internal closure pins match the files we loaded directly.
    ct = alloc["closure_trade_studies"]
    if ct["deep_space_radiator_o2_closure"]["source"]["sha256"] != ds_sha:
        raise ValueError("allocation deep-space closure sha256 pin mismatch")
    if ct["habitat_bus_closure_study"]["source"]["sha256"] != bus_sha:
        raise ValueError("allocation habitat bus closure sha256 pin mismatch")

    # Enforce standing non-readiness boundary invariants across all three inputs.
    for name, doc in (("allocation", alloc), ("deep_space_closure", ds), ("bus_closure", bus)):
        if doc.get("physical_flight_ready") is not False:
            raise ValueError(f"{name}.physical_flight_ready must remain false")
        if doc.get("habitability_assessed") is not False:
            raise ValueError(f"{name}.habitability_assessed must remain false")
        if doc.get("sustainability") != "not_assessed":
            raise ValueError(f"{name}.sustainability must remain 'not_assessed'")

    leg = alloc["standard_legacy_tie_break_comparison"]
    cf = alloc["counterfactual_cap_inc_simulation"]
    cmp_tf = cf["targeted_vs_full_relief_comparison"]
    lon = alloc["longevity_coverage"]
    totals = alloc["totals"]

    bus_by_site: dict[str, dict[str, Any]] = {}
    for s in bus["sites"]:
        b = s["baseline_electrical_kwh_per_day"]
        d = s["demand_decomposition_kwh_per_day"]
        t = s["thermal_rejection_coupling"]
        g = s["generation_and_storage_sizing"]
        leds = {str(x["target_efficacy_umol_per_j"]): x for x in s["led_efficacy_levers"]}
        bus_by_site[s["site_id"]] = {
            "habitat_archetype": s["habitat_archetype"],
            "is_enclosed_habitat": bool(s["is_enclosed_habitat"]),
            "cea_scale_factor": s["cea_scale_factor"],
            "supply_kwh_per_day": b["supply"],
            "adjusted_demand_kwh_per_day": b["active_14_repo_adjusted_demand"],
            "adjusted_net_kwh_per_day": b["active_14_repo_adjusted_net"],
            "thermal_overhead_kwh_per_day": t["first_order_thermal_overhead_kwh_per_day"],
            "coupled_total_demand_kwh_per_day": t["coupled_total_demand_kwh_per_day"],
            "coupled_deficit_kwh_per_day": t["coupled_deficit_kwh_per_day"],
            "cea_dehumidification_share_of_demand_pct": d["cea_dehumidification_share_of_demand_pct"],
            "cea_leds_share_of_demand_pct": d["cea_leds_share_of_demand_pct"],
            "led_4p0_deficit_closed_pct": leds["4"]["coupled_deficit_closed_pct"],
            "coupled_incremental_continuous_kwe": g["coupled_incremental_continuous_kwe"],
            "coupled_total_continuous_kwe": g["coupled_total_continuous_kwe"],
            "post_led_4p0_incremental_continuous_kwe": g["post_led_4p0_incremental_continuous_kwe"],
            "dark_period_hours": g["dark_period_hours"],
            "dark_period_label": g["dark_period_label"],
            "dark_period_li_ion_pack_mass_kg": g["dark_period_li_ion_pack_mass_kg"],
            "primary_generation_architecture": g["primary_generation_architecture"],
            "generation_trade_note": g["generation_trade_note"],
        }

    leg_by_sc = {sc["scenario_name"]: sc for sc in leg["scenarios"]}
    leg_base_sites = {s["site_id"]: s for s in leg_by_sc["baseline_r0"]["sites"]}
    leg_targ_sites = {
        s["site_id"]: s for s in leg_by_sc["post_cap_inc_targeted_fleet_relief"]["sites"]
    }
    leg_full_sites = {
        s["site_id"]: s for s in leg_by_sc["post_cap_inc_full_fleet_relief"]["sites"]
    }
    targ_added = cmp_tf["targeted_relief_hours_by_site"]

    sites_list: list[dict[str, Any]] = []
    sites_by_id: dict[str, dict[str, Any]] = {}
    for s in alloc["site_summaries"]:
        sid = s["site_id"]
        lb = leg_base_sites[sid]
        lt = leg_targ_sites[sid]
        lf = leg_full_sites[sid]
        entry = {
            "site_id": sid,
            "title": s["title"],
            "tier": s["tier"],
            "in_walkthrough_diorama": sid in WALKTHROUGH_SITE_IDS,
            "allocator_baseline": {
                "task_unit_count": s["task_unit_count"],
                "total_demand_hours": s["total_demand_hours"],
                "automated_hours": s["automated_hours"],
                "crew_hours": s["crew_hours"],
                "unallocated_hours": s["unallocated_hours"],
                "automation_fraction": s["automation_fraction"],
                "humanoid_hours": s["hours_by_performer_class"]["humanoid"],
                "fabrication_bay_hours": s["hours_by_performer_class"]["fabrication_bay"],
                "legacy_standard_humanoid_hours": lb["legacy_standard_humanoid_hours"],
                "legacy_standard_fabrication_bay_hours": lb["legacy_standard_fabrication_bay_hours"],
                "baseline_charging_saved_vs_legacy_kwh_per_week": lb[
                    "charging_saved_vs_legacy_standard_kwh_per_week"
                ],
                "targeted_charging_saved_vs_legacy_kwh_per_week": lt[
                    "charging_saved_vs_legacy_standard_kwh_per_week"
                ],
                "full_charging_saved_vs_legacy_kwh_per_week": lf[
                    "charging_saved_vs_legacy_standard_kwh_per_week"
                ],
                "targeted_relief_added_hours": targ_added[sid],
            },
            "bus_closure": bus_by_site.get(sid),
        }
        sites_list.append(entry)
        sites_by_id[sid] = entry

    # Compact deep-space closure trade summary directly from frozen Phase-1 study.
    ds_pr = ds["passive_radiator_closure"]
    ds_hp = ds["vapor_compression_heat_pump_comparison"]
    ds_o2 = ds["o2_closure_trade"]
    ds_base = ds["baseline_inputs"]

    passive_cases = []
    for c in ds_pr["cases"]:
        by_a = {str(a["areal_mass_kg_per_m2"]): a for a in c["areal_mass_sensitivity"]}
        passive_cases.append({
            "case_id": c["case_id"],
            "sink_temperature_k": c["sink_temperature_k"],
            "nominal_50m2_rejected_kw": c["nominal_50m2_rejected_kw"],
            "primary_required_area_m2": c["primary_load"]["required_area_m2"],
            "augmented_required_area_m2": c["augmented_with_l4_load"]["required_area_m2"],
            "augmented_margin_at_50m2_kw": c["augmented_with_l4_load"]["margin_at_50m2_kw"],
            "augmented_delta_dry_mass_10kg_m2_kg": by_a["10"]["augmented_delta_dry_mass_kg"],
            "augmented_delta_dry_mass_10kg_m2_pct_of_m_dry": by_a["10"][
                "augmented_delta_dry_mass_pct_of_m_dry"
            ],
        })

    hp_cases = []
    for c in ds_hp["cases"]:
        by_sink = {str(sc["sink_temperature_k"]): sc for sc in c["sink_comparisons"]}
        hp_cases.append({
            "case_id": c["case_id"],
            "radiator_temperature_k": c["radiator_temperature_k"],
            "cop_actual_cooling": c["cop_actual_cooling"],
            "augmented_compressor_power_kw": c["augmented_compressor_power_kw"],
            "net_dry_mass_penalty_10kg_m2_200k_kg": by_sink["200"][
                "net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"
            ],
        })

    o2_sweep = []
    for c in ds_o2["sweep"]:
        by_s = {str(x["specific_energy_kwh_per_kg_o2"]): x for x in c["oga_sabatier_coupling"]}
        o2_sweep.append({
            "case_id": c["case_id"],
            "o2_recovery_pct": c["o2_recovery_pct"],
            "coupled_transit_endurance_days": c["coupled_transit_endurance_days"],
            "limiting_consumable": c["limiting_consumable"],
            "exceeds_pure_co2_stoichiometric_ceiling": bool(
                c["exceeds_pure_co2_stoichiometric_ceiling"]
            ),
            "oga_sabatier_power_7kwh_kg_kw": by_s["7"]["total_oga_sabatier_power_kw"],
            "docking_cargo_180d_with_tare_kg": c["docking_cargo_180d"]["total_with_15pct_tare_kg"],
        })

    tank_alt = ds_o2["tank_only_alternative_at_50pct_o2"]
    tank_ripples = {
        r["propulsion_case_id"]: r for r in tank_alt["tsiolkovsky_wet_mass_ripples"]
    }

    payload: dict[str, Any] = {
        "schema": OVERLAY_SCHEMA,
        "scenario_id": "settlement-006",
        "synthetic": True,
        "sustainability": "not_assessed",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "non_habitable": True,
        "construction_blocked": True,
        "gates_status": "BG-001..015 UNRESOLVED",
        "disclaimer": (
            "AI-assisted personal hobby and learning settlement-006 trade-study "
            "overlay sidecar (agent-run analysis; owner review pending). Optional "
            "read-only companion to godot/data/walkthrough-scene.json. All "
            "electrical bus closure, deep-space radiator/O2 trade points, "
            "Allocator v4 stationary-first savings, and longevity counts are "
            "synthetic and illustrative. BG-001..015 remain UNRESOLVED, "
            "sustainability=not_assessed, non_habitable=true, "
            "habitability_assessed=false, and physical_flight_ready=false."
        ),
        "provenance": {
            "inputs": {
                "allocation_json": {
                    "path": DEFAULT_ALLOCATION_REL.as_posix(),
                    "bytes": len(alloc_raw),
                    "sha256": alloc_sha,
                },
                "deep_space_closure_json": {
                    "path": DEFAULT_DS_CLOSURE_REL.as_posix(),
                    "bytes": len(ds_raw),
                    "sha256": ds_sha,
                },
                "habitat_bus_closure_json": {
                    "path": DEFAULT_BUS_CLOSURE_REL.as_posix(),
                    "bytes": len(bus_raw),
                    "sha256": bus_sha,
                },
            }
        },
        "allocator_v4": {
            "primary_tie_break_mode": alloc["primary_tie_break_mode"],
            "legacy_comparison_tie_break_mode": alloc["legacy_comparison_tie_break_mode"],
            "active_repo_count": alloc["contribution_count"],
            "retired_repo_count": alloc["retired_repo_count"],
            "site_count": totals["site_count"],
            "task_definition_count": totals["task_definition_count"],
            "task_unit_count": totals["task_unit_count"],
            "unallocated_hours": totals["unallocated_hours"],
            "baseline_totals": {
                "total_demand_hours": totals["total_demand_hours"],
                "automated_hours": totals["automated_hours"],
                "crew_hours": totals["crew_hours"],
                "s2_or_lower_crew_hours": totals["s2_or_lower_crew_and_unallocated_hours"],
                "s3_crew_floor_hours": totals["s3_crew_hours"],
                "automation_fraction": totals["automation_fraction"],
                "humanoid_hours": totals["hours_by_performer_class"]["humanoid"],
                "fabrication_bay_hours": totals["hours_by_performer_class"]["fabrication_bay"],
            },
            "stationary_first_invariants": {
                "zero_fabrication_bay_to_humanoid_displacement": bool(
                    leg["zero_fabrication_bay_to_humanoid_displacement_in_primary"]
                ),
                "fabrication_bay_invariant_hours_per_week": leg[
                    "primary_fabrication_bay_invariant_hours_per_week"
                ],
                "humanoid_targeted_and_full_hours_per_week": leg[
                    "primary_humanoid_targeted_and_full_hours_per_week"
                ],
                "identical_per_site_crew_hours_all_scenarios": bool(
                    leg["identical_per_site_crew_hours_all_scenarios"]
                ),
            },
            "legacy_comparison_scenarios": [
                {
                    "scenario_name": sc["scenario_name"],
                    "primary_crew_hours": sc["primary_crew_hours"],
                    "crew_hours_delta": sc["crew_hours_delta"],
                    "crew_hours_freed_vs_baseline": sc["primary_crew_hours_freed_vs_baseline"],
                    "primary_humanoid_hours": sc["primary_humanoid_allocated_hours"],
                    "legacy_standard_humanoid_hours": sc["legacy_standard_humanoid_allocated_hours"],
                    "primary_fabrication_bay_hours": sc["primary_fabrication_bay_allocated_hours"],
                    "legacy_standard_fabrication_bay_hours": sc[
                        "legacy_standard_fabrication_bay_allocated_hours"
                    ],
                    "primary_charging_kwh_per_week": sc[
                        "primary_pocket_pal_allocated_charging_kwh_per_week"
                    ],
                    "legacy_standard_charging_kwh_per_week": sc[
                        "legacy_standard_pocket_pal_allocated_charging_kwh_per_week"
                    ],
                    "charging_saved_vs_legacy_kwh_per_week": sc[
                        "pocket_pal_charging_saved_vs_legacy_standard_kwh_per_week"
                    ],
                }
                for sc in leg["scenarios"]
            ],
            "targeted_3site_relief": {
                "sites": list(cmp_tf["targeted_relief_sites"]),
                "added_capacity_hours_per_week": cmp_tf["targeted_added_capacity_hours_per_week"],
                "capacity_charging_savings_vs_full_kwh_per_week": cmp_tf[
                    "capacity_charging_savings_kwh_per_week"
                ],
                "capacity_charging_savings_fraction": cmp_tf["capacity_charging_savings_fraction"],
            },
            "longevity_summary": {
                "unique_link_count": lon["unique_link_count"],
                "owner_review_pending_count": lon["owner_review_pending_link_count"],
                "owner_reviewed_count": lon["owner_reviewed_link_count"],
                "owner_review_not_applicable_count": lon["owner_review_not_applicable_link_count"],
                "covered_hallmark_count": lon["covered_hallmark_count"],
                "research_covered_hallmark_count": lon["research_covered_hallmark_count"],
                "non_thin_hallmark_count": lon["non_thin_evidence_hallmark_count"],
                "thin_hallmark_count": lon["thin_evidence_hallmark_count"],
                "thin_hallmarks": list(lon["thin_evidence_hallmarks"]),
                "e0_only_hallmark_count": lon["e0_only_hallmark_count"],
                "single_repo_hallmark_count": lon["single_repo_hallmark_count"],
                "e4_claimed_hallmark_count": lon["e4_claimed_hallmark_count"],
            },
        },
        "bus_closure_summary": {
            "enclosed_habitat_count": bus["summary_findings"]["enclosed_habitat_count"],
            "cea_1x_dehum_share_pct_range": list(
                bus["summary_findings"]["cea_1x_dehumidification_share_of_demand_pct_range"]
            ),
            "led_4p0_deficit_closed_pct_range": list(
                bus["summary_findings"]["led_only_4p0_umol_j_deficit_closed_pct_range"]
            ),
            "thermal_coupling_kwh_per_kwh": bus["model_parameters"][
                "thermal_rejection_coupling_kwh_per_kwh"
            ],
            "key_takeaway": bus["summary_findings"]["key_takeaway"],
        },
        "sites": sites_list,
        "sites_by_id": sites_by_id,
        "deep_space_trade": {
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "sustainability": "not_assessed",
            "gates_status": ds["bg_gates_status"],
            "active_14_repo_primary_heat_load_kw": ds_base["active_14_repo_primary_heat_load_kw"],
            "active_14_repo_augmented_heat_load_kw": ds_base[
                "active_14_repo_augmented_heat_load_kw"
            ],
            "active_14_repo_water_75pct_reserve_days": ds_base[
                "active_14_repo_water_75pct_reserve_days"
            ],
            "baseline_dry_mass_m_dry_kg": ds_base["baseline_dry_mass_m_dry_kg"],
            "passive_290k_dominates_heat_pump": bool(ds_hp["passive_290k_dominates_all_cases"]),
            "passive_delta_dry_mass_range_kg": [
                ds_pr["augmented_delta_dry_mass_min_kg"],
                ds_pr["augmented_delta_dry_mass_max_kg"],
            ],
            "passive_cases": passive_cases,
            "heat_pump_cases": hp_cases,
            "o2_stoichiometric_ceiling_pct": ds_o2["stoichiometric_bounds"][
                "pure_chemical_co2_stoichiometric_ceiling_pct"
            ],
            "o2_water_matched_breakeven_pct": ds_o2["water_matched_breakeven"][
                "breakeven_o2_recovery_pct"
            ],
            "o2_water_matched_endurance_days": ds_o2["water_matched_breakeven"][
                "target_water_75pct_reserve_days"
            ],
            "tank_only_extra_dry_mass_kg": tank_alt["total_extra_dry_mass_kg"],
            "tank_only_hydrolox_3p2kms_wet_mass_kg": tank_ripples[
                "cryo_hydrolox_450s__cislunar_transfer_3p2_kms"
            ]["delta_wet_mass_kg"],
            "o2_sweep": o2_sweep,
        },
        "standing_boundaries": [
            "BG-001..015 remain UNRESOLVED (0/15 resolved; constructionBlocked=true, nonHabitable=true).",
            "sustainability=not_assessed, habitability_assessed=false, physical_flight_ready=false.",
            "All hardware performers remain R0 / simulation-only (physical_operation_authorized=false).",
            "Owner review pending across all 34 empirical longevity links (0 E4 claims; zero agent self-sign).",
            "walkthrough-scene.json remains frozen settlement-002 baseline; this file is an optional settlement-006 sidecar.",
        ],
    }

    validate_overlay_payload(payload, root)
    return payload


def validate_overlay_payload(data: Any, root: Path = REPO_ROOT) -> None:
    """Validate a settlement-006 Godot overlay sidecar fail-closed."""
    if not isinstance(data, dict):
        raise ValueError("overlay root must be a JSON object")
    _check_no_workspace_paths(data)
    if data.get("schema") != OVERLAY_SCHEMA:
        raise ValueError(f"overlay.schema must be {OVERLAY_SCHEMA!r}")
    if data.get("scenario_id") != "settlement-006":
        raise ValueError("overlay.scenario_id must be 'settlement-006'")
    if data.get("synthetic") is not True:
        raise ValueError("overlay.synthetic must be true")
    if data.get("sustainability") != "not_assessed":
        raise ValueError("overlay.sustainability must be 'not_assessed'")
    if data.get("physical_flight_ready") is not False:
        raise ValueError("overlay.physical_flight_ready must be false")
    if data.get("habitability_assessed") is not False:
        raise ValueError("overlay.habitability_assessed must be false")
    if data.get("non_habitable") is not True:
        raise ValueError("overlay.non_habitable must be true")
    if data.get("construction_blocked") is not True:
        raise ValueError("overlay.construction_blocked must be true")
    if data.get("gates_status") != "BG-001..015 UNRESOLVED":
        raise ValueError("overlay.gates_status must be 'BG-001..015 UNRESOLVED'")

    alloc_v4 = data.get("allocator_v4")
    if not isinstance(alloc_v4, dict):
        raise ValueError("overlay.allocator_v4 must be an object")
    if alloc_v4.get("primary_tie_break_mode") != PRIMARY_TIE_BREAK_MODE:
        raise ValueError(f"overlay.allocator_v4.primary_tie_break_mode must be {PRIMARY_TIE_BREAK_MODE!r}")
    if alloc_v4.get("active_repo_count") != 14:
        raise ValueError("overlay.allocator_v4.active_repo_count must be 14")

    sites = data.get("sites")
    if not isinstance(sites, list) or len(sites) != 9:
        raise ValueError("overlay.sites must contain all 9 settlement-006 sites")
    site_ids = {s.get("site_id") for s in sites if isinstance(s, dict)}
    if not WALKTHROUGH_SITE_IDS.issubset(site_ids):
        raise ValueError("overlay.sites must include all 7 walkthrough sites")

    ds = data.get("deep_space_trade")
    if not isinstance(ds, dict) or ds.get("physical_flight_ready") is not False:
        raise ValueError("overlay.deep_space_trade must keep physical_flight_ready=false")
    if ds.get("passive_290k_dominates_heat_pump") is not True:
        raise ValueError("overlay.deep_space_trade.passive_290k_dominates_heat_pump must be true")

    # Verify provenance pins against repository files.
    root = Path(root).resolve()
    prov_inputs = data.get("provenance", {}).get("inputs", {})
    expected_files = {
        "allocation_json": root / DEFAULT_ALLOCATION_REL,
        "deep_space_closure_json": root / DEFAULT_DS_CLOSURE_REL,
        "habitat_bus_closure_json": root / DEFAULT_BUS_CLOSURE_REL,
    }
    if set(prov_inputs.keys()) != set(expected_files.keys()):
        raise ValueError("overlay.provenance.inputs keys mismatch")
    for key, fpath in expected_files.items():
        raw = fpath.read_bytes()
        entry = prov_inputs[key]
        if entry.get("bytes") != len(raw) or entry.get("sha256") != hashlib.sha256(raw).hexdigest():
            raise ValueError(f"overlay.provenance.inputs.{key} digest mismatch")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Emit or verify optional settlement-006 Godot overlay sidecar JSON."
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=("emit", "check"),
        default=None,
        help="Optional subcommand ('emit' or 'check'); defaults to emit unless --check is passed.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSON path (default: godot/data/settlement-006-overlay.json).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that the target overlay JSON exists, is valid, and matches canonical bytes.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    do_check = bool(args.check or args.command == "check")
    root = Path(__file__).resolve().parent
    out_path = root / DEFAULT_OUT_REL if args.out is None else Path(args.out)

    try:
        payload = build_overlay_payload(root)
        expected_bytes = canonical_json_bytes(payload)
        expected_sha = sha256_bytes(expected_bytes)

        if do_check:
            existing_obj, existing_raw, existing_sha = _read_regular_json(out_path)
            validate_overlay_payload(existing_obj, root)
            if existing_raw != expected_bytes:
                raise ValueError(
                    f"{out_path} differs from canonical overlay export "
                    f"(committed={existing_sha}, rebuilt={expected_sha})"
                )
            print(f"OK: {out_path} ({len(expected_bytes)} bytes, sha256={existing_sha})")
            return 0

        _check_safe_output_path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(expected_bytes)
        print(f"Wrote {out_path} ({len(expected_bytes)} bytes, sha256={expected_sha})")
        return 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
