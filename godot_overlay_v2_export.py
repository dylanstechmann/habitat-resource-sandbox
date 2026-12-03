#!/usr/bin/env python3
"""Zero-breakage Godot 3D overlay v2 sidecar exporter for settlement-007.

Reads the deterministic settlement-007 Phase-3 allocation, Phase-1A deep-physics
studies, and virtual-cell adapter readiness table:
  - examples/settlement-007/allocation/allocation.json
  - examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json
  - examples/settlement-007/transient-bus-storage-study.json
  - examples/settlement-007/allocation/virtual-cell-adapter-readiness.csv

and emits the optional v2 sidecar JSON ``godot/data/settlement-007-overlay.json``
loaded preferentially by the Godot 4.7.2 walkthrough HUD ("Trade Study [O]")
with seamless fallback to ``godot/data/settlement-006-overlay.json``. Strictly
leaves ``godot_export.py``, ``godot_overlay_export.py``,
``godot/data/walkthrough-scene.json``, and
``godot/data/settlement-006-overlay.json`` byte-untouched.

Pure Python standard library only (Python 3.11 + 3.12 compatible, zero
``/workspace/`` or ``/home/vscode/`` host paths). AI-assisted personal hobby
and learning prototype (agent-run analysis; owner review pending).
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, ``habitability_assessed`` remains
``false``, ``non_habitable`` remains ``true``, and all virtual-cell hooks remain
strictly capped at ``in_silico_or_synthetic_only``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys
from typing import Any

from settlement_007_contract import (
    ALLOCATION_SCHEMA,
    PRIMARY_TIE_BREAK_MODE,
    REPO_ROOT,
    VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
    canonical_json_bytes,
    load_strict_json,
    sha256_bytes,
)

OVERLAY_V2_SCHEMA = "habitat-resource-sandbox/godot-settlement-007-overlay/1"
DEFAULT_ALLOCATION_REL = Path("examples/settlement-007/allocation/allocation.json")
DEFAULT_PYROLYSIS_REL = Path("examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json")
DEFAULT_TRANSIENT_BUS_REL = Path("examples/settlement-007/transient-bus-storage-study.json")
DEFAULT_VC_CSV_REL = Path("examples/settlement-007/allocation/virtual-cell-adapter-readiness.csv")
DEFAULT_OUT_REL = Path("godot/data/settlement-007-overlay.json")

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


def _read_regular_csv(path: Path) -> tuple[list[dict[str, str]], bytes, str]:
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"expected regular non-symlink CSV file: {path}")
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raise ValueError(f"CSV file must use LF line endings: {path}")
    text = raw.decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    return rows, raw, sha256_bytes(raw)


def _check_no_host_paths(obj: Any, prefix: str = "overlay") -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            raise ValueError(f"{prefix} must not contain host '/workspace/' path")
        if "/home/vscode/" in obj or obj.strip() == "/home/vscode":
            raise ValueError(f"{prefix} must not contain host '/home/vscode/' path")
    elif isinstance(obj, dict):
        for key, val in obj.items():
            if isinstance(key, str) and (
                "/workspace/" in key
                or key.strip() == "/workspace"
                or "/home/vscode/" in key
                or key.strip() == "/home/vscode"
            ):
                raise ValueError(f"{prefix} key {key!r} must not contain host path")
            _check_no_host_paths(val, f"{prefix}.{key}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _check_no_host_paths(item, f"{prefix}[{idx}]")


def build_overlay_v2_payload(root: Path = REPO_ROOT) -> dict[str, Any]:
    """Build the canonical settlement-007 Godot v2 overlay sidecar dict from repo files."""
    root = Path(root).resolve()
    alloc_path = root / DEFAULT_ALLOCATION_REL
    pb_path = root / DEFAULT_PYROLYSIS_REL
    tb_path = root / DEFAULT_TRANSIENT_BUS_REL
    vc_csv_path = root / DEFAULT_VC_CSV_REL

    alloc, alloc_raw, alloc_sha = _read_regular_json(alloc_path)
    pb, pb_raw, pb_sha = _read_regular_json(pb_path)
    tb, tb_raw, tb_sha = _read_regular_json(tb_path)
    vc_rows, vc_raw, vc_sha = _read_regular_csv(vc_csv_path)

    if alloc.get("schema") != ALLOCATION_SCHEMA or alloc.get("scenario_id") != "settlement-007":
        raise ValueError(f"unexpected allocation schema/scenario in {alloc_path}")
    if pb.get("schema") != "deep-space-o2-pyrolysis-bosch-trade/1" or pb.get("scenario_id") != "settlement-007":
        raise ValueError(f"unexpected pyrolysis/Bosch schema/scenario in {pb_path}")
    if tb.get("schema") != "transient-bus-storage-study/1" or tb.get("scenario_id") != "settlement-007":
        raise ValueError(f"unexpected transient bus schema/scenario in {tb_path}")

    # Verify allocation's internal Phase-1A study pins match the files we loaded directly.
    ct = alloc["closure_trade_studies"]
    if ct["deep_space_o2_pyrolysis_bosch_trade"]["source"]["sha256"] != pb_sha:
        raise ValueError("allocation deep_space_o2_pyrolysis_bosch_trade sha256 pin mismatch")
    if ct["transient_bus_storage_study"]["source"]["sha256"] != tb_sha:
        raise ValueError("allocation transient_bus_storage_study sha256 pin mismatch")

    # Enforce standing non-readiness boundary invariants across all JSON inputs.
    for name, doc in (
        ("allocation", alloc),
        ("deep_space_pyrolysis_bosch", pb),
        ("transient_bus_storage", tb),
    ):
        if doc.get("physical_flight_ready") is not False:
            raise ValueError(f"{name}.physical_flight_ready must remain false")
        if doc.get("habitability_assessed") is not False:
            raise ValueError(f"{name}.habitability_assessed must remain false")
        if doc.get("sustainability") != "not_assessed":
            raise ValueError(f"{name}.sustainability must remain 'not_assessed'")

    # Parse & verify virtual-cell-adapter-readiness.csv directly against allocation.json.
    vc_alloc = alloc["virtual_cell_adapter_readiness"]
    if len(vc_rows) != vc_alloc["total_hook_count"]:
        raise ValueError(
            f"virtual-cell CSV row count ({len(vc_rows)}) != allocation.json ({vc_alloc['total_hook_count']})"
        )
    csv_per_repo: dict[str, int] = {}
    csv_per_adapter: dict[str, int] = {}
    csv_status_counts: dict[str, int] = {}
    for idx, row in enumerate(vc_rows):
        if row.get("evidence_depth_cap") != VIRTUAL_CELL_EVIDENCE_DEPTH_CAP:
            raise ValueError(f"virtual-cell CSV row {idx} violates evidence_depth_cap")
        if row.get("wet_lab_validation_required") != "true":
            raise ValueError(f"virtual-cell CSV row {idx} must have wet_lab_validation_required=true")
        if row.get("clinical_or_therapeutic_authorized") != "false":
            raise ValueError(
                f"virtual-cell CSV row {idx} must have clinical_or_therapeutic_authorized=false"
            )
        if row.get("counted_toward_empirical_longevity_links") != "0":
            raise ValueError(
                f"virtual-cell CSV row {idx} must have counted_toward_empirical_longevity_links=0"
            )
        r_name = row["repo"]
        a_name = row["canonical_adapter"]
        st_name = row["adapter_status"]
        csv_per_repo[r_name] = csv_per_repo.get(r_name, 0) + 1
        csv_per_adapter[a_name] = csv_per_adapter.get(a_name, 0) + 1
        csv_status_counts[st_name] = csv_status_counts.get(st_name, 0) + 1

    if csv_per_repo != vc_alloc["per_repo_counts"]:
        raise ValueError("virtual-cell CSV per_repo_counts mismatch vs allocation.json")
    if csv_per_adapter != vc_alloc["per_adapter_counts"]:
        raise ValueError("virtual-cell CSV per_adapter_counts mismatch vs allocation.json")

    leg = alloc["standard_legacy_tie_break_comparison"]
    cf = alloc["counterfactual_cap_inc_simulation"]
    cmp_tf = cf["targeted_vs_full_relief_comparison"]
    lon = alloc["longevity_coverage"]
    totals = alloc["totals"]
    s6_bus = ct["habitat_bus_closure_study"]
    s6_ds = ct["deep_space_radiator_o2_closure"]
    ov_sites_by_id = {s["site_id"]: s for s in alloc["energy_and_thermal_overlay"]["sites"]}

    epig_row = next(
        (h for h in lon["hallmarks"] if h["hallmark"] == "epigenetic_alterations"), None
    )
    if epig_row is None or epig_row["highest_research_evidence_depth"] != "E1_in_vitro_or_correlative":
        raise ValueError("epigenetic_alterations must remain locked at E1_in_vitro_or_correlative")

    bus_by_site: dict[str, dict[str, Any]] = {}
    for s in s6_bus["sites"]:
        bus_by_site[s["site_id"]] = {
            "habitat_archetype": s["habitat_archetype"],
            "is_enclosed_habitat": bool(s["is_enclosed_habitat"]),
            "cea_scale_factor": s["cea_scale_factor"],
            "supply_kwh_per_day": s["supply_kwh_per_day"],
            "adjusted_demand_kwh_per_day": s["active_14_repo_adjusted_demand_kwh_per_day"],
            "adjusted_net_kwh_per_day": s["active_14_repo_adjusted_net_kwh_per_day"],
            "thermal_overhead_kwh_per_day": s["first_order_thermal_overhead_kwh_per_day"],
            "coupled_total_demand_kwh_per_day": s["coupled_total_demand_kwh_per_day"],
            "coupled_deficit_kwh_per_day": s["coupled_deficit_kwh_per_day"],
            "cea_dehumidification_share_of_demand_pct": s["cea_dehumidification_share_of_demand_pct"],
            "cea_leds_share_of_demand_pct": s["cea_leds_share_of_demand_pct"],
            "led_4p0_deficit_closed_pct": s["led_4p0_coupled_deficit_closed_pct"],
            "coupled_incremental_continuous_kwe": s["coupled_incremental_continuous_kwe"],
            "coupled_total_continuous_kwe": s["coupled_total_continuous_kwe"],
            "post_led_4p0_incremental_continuous_kwe": s["post_led_4p0_incremental_continuous_kwe"],
            "dark_period_hours": s["dark_period_hours"],
            "dark_period_label": s["dark_period_label"],
            "dark_period_li_ion_pack_mass_kg": s["dark_period_li_ion_pack_mass_kg"],
            "primary_generation_architecture": s["primary_generation_architecture"],
            "generation_trade_note": s["generation_trade_note"],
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
        ov_s = ov_sites_by_id[sid]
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
            "transient_bus_storage": ov_s["transient_bus_storage"],
            "deep_space_pyrolysis_bosch": ov_s["deep_space_pyrolysis_bosch"],
        }
        sites_list.append(entry)
        sites_by_id[sid] = entry

    # Baseline deep-space trade summary (v1-compatible block)
    ds_pr = s6_ds["passive_radiator_summary"]
    ds_hp = s6_ds["vapor_compression_heat_pump_summary"]
    ds_o2 = s6_ds["o2_closure_summary"]
    ds_base = s6_ds["baseline_inputs"]

    passive_cases = [
        {
            "case_id": c["case_id"],
            "sink_temperature_k": c["sink_temperature_k"],
            "nominal_50m2_rejected_kw": c["nominal_50m2_rejected_kw"],
            "primary_required_area_m2": c["primary_required_area_m2"],
            "augmented_required_area_m2": c["augmented_required_area_m2"],
            "augmented_margin_at_50m2_kw": c["augmented_margin_at_50m2_kw"],
            "augmented_delta_dry_mass_10kg_m2_kg": c["augmented_delta_dry_mass_10kg_m2_kg"],
            "augmented_delta_dry_mass_10kg_m2_pct_of_m_dry": c[
                "augmented_delta_dry_mass_10kg_m2_pct_of_m_dry"
            ],
        }
        for c in ds_pr["cases"]
    ]
    hp_cases = [
        {
            "case_id": c["case_id"],
            "radiator_temperature_k": c["radiator_temperature_k"],
            "cop_actual_cooling": c["cop_actual_cooling"],
            "augmented_compressor_power_kw": c["augmented_compressor_power_kw"],
            "net_dry_mass_penalty_10kg_m2_200k_kg": c["net_dry_mass_penalty_10kg_m2_200k_kg"],
        }
        for c in ds_hp["cases"]
    ]
    o2_sweep = [
        {
            "case_id": c["case_id"],
            "o2_recovery_pct": c["o2_recovery_pct"],
            "coupled_transit_endurance_days": c["coupled_transit_endurance_days"],
            "limiting_consumable": c["limiting_consumable"],
            "exceeds_pure_co2_stoichiometric_ceiling": bool(
                c["exceeds_pure_co2_stoichiometric_ceiling"]
            ),
            "oga_sabatier_power_7kwh_kg_kw": c["oga_sabatier_power_7kwh_kg_kw"],
            "docking_cargo_180d_with_tare_kg": c["docking_cargo_180d_with_tare_kg"],
        }
        for c in ds_o2["sweep"]
    ]

    # Phase-1A settlement-007 deep-space >50% O2 pyrolysis / PPA / Bosch trade summary
    pb_regimes_out: list[dict[str, Any]] = []
    pb_feasible_count = 0
    pb_infeasible_count = 0
    for reg in pb["regimes"]:
        archs_out: list[dict[str, Any]] = []
        for arch in reg["architectures"]:
            if arch["feasible"]:
                pb_feasible_count += 1
                stoich = arch["stoichiometry"]
                pt7 = next(
                    x
                    for x in arch["power_and_thermal_sensitivity"]
                    if str(x["oga_specific_energy_kwh_per_kg_o2"]) == "7"
                )
                dm50 = arch["dry_mass_breakeven"]["by_radiator_sink"]["50K"]
                archs_out.append({
                    "architecture_id": arch["architecture_id"],
                    "feasible": True,
                    "zero_solid_carbon": bool(stoich["zero_solid_carbon"]),
                    "solid_carbon_180d_kg": stoich["solid_carbon_180d_kg"],
                    "c2h2_vented_kg_per_day": stoich["c2h2_vented_kg_per_day"],
                    "inc_power_7kwh_kw": pt7["total_incremental_electrical_power_kw"],
                    "delta_radiator_area_50k_m2": pt7["passive_290k_radiator_delta"]["50K"][
                        "incremental_radiator_area_delta_m2"
                    ],
                    "inc_dry_mass_50k_180d_kg": dm50["horizons"]["180d"][
                        "total_incremental_dry_mass_kg"
                    ],
                    "inc_dry_mass_50k_258d_kg": dm50["horizons"]["258p12d_water_matched"][
                        "total_incremental_dry_mass_kg"
                    ],
                    "breakeven_days_50k": dm50["breakeven_days_vs_50pct_tanked_o2"],
                    "breakeven_status_50k": dm50["breakeven_status"],
                    "beats_50pct_tanked_o2_258d_50k": bool(
                        dm50["horizons"]["258p12d_water_matched"][
                            "beats_50pct_tanked_o2_over_horizon"
                        ]
                    ),
                })
            else:
                pb_infeasible_count += 1
                archs_out.append({
                    "architecture_id": arch["architecture_id"],
                    "feasible": False,
                    "infeasibility_reason": arch["infeasibility_reason"],
                })
        pb_regimes_out.append({
            "regime_id": reg["regime_id"],
            "title": reg["title"],
            "o2_recovery_pct": reg["o2_recovery_pct"],
            "recovered_o2_total_kg_per_day": reg["recovered_o2_total_kg_per_day"],
            "co2_utilization_pct": reg["co2_utilization_pct"],
            "required_ch4_h2_recovery_pct_alpha": reg["required_ch4_h2_recovery_pct_alpha"],
            "required_ppa_ch4_split_pct": reg["required_ppa_ch4_split_pct"],
            "ppa_stoichiometrically_feasible": bool(reg["ppa_stoichiometrically_feasible"]),
            "exceeds_pure_co2_stoichiometric_ceiling": bool(
                reg["exceeds_pure_co2_stoichiometric_ceiling"]
            ),
            "min_non_co2_o2_required_kg_per_day": reg["min_non_co2_o2_required_kg_per_day"],
            "coupled_transit_endurance_days": reg["coupled_transit_endurance_days"],
            "limiting_consumable": reg["limiting_consumable"],
            "architectures": archs_out,
        })

    pb_sf = pb["summary_findings"]
    pb_bi = pb["baseline_inputs"]
    pb_reg_b = next(r for r in pb["regimes"] if r["regime_id"] == "regime_b_water_matched_53p88pct")
    pb_reg_c_ppa = next(r for r in pb["regimes"] if r["regime_id"] == "regime_c_ppa_ceiling_80pct")

    # Phase-1A settlement-007 Moon/Mars transient bus storage trade summary
    tb_sf = tb["summary_findings"]
    tb_sites_out: list[dict[str, Any]] = []
    tb_sites_by_id: dict[str, dict[str, Any]] = {}
    tb_total_cases = 0
    tb_nonzero_shortfall_cases = 0
    for site in tb["sites"]:
        cases_out: list[dict[str, Any]] = []
        by_cid: dict[str, dict[str, Any]] = {}
        for c in site["cases"]:
            tb_total_cases += 1
            dt = c["dispatch_totals"]
            st = c["storage_sizing"]
            sc = c["support_crossings"]
            if dt["unserved_kwh"] != "0":
                tb_nonzero_shortfall_cases += 1
            compact = {
                "case_id": c["case_id"],
                "architecture_group": c["architecture_group"],
                "base_fission_kwe": c["base_fission_kwe"],
                "peak_pv_kwe": c["peak_pv_kwe"],
                "led_efficacy_umol_per_j": c["led_efficacy_umol_per_j"],
                "scram_duration_hours": c["scram_duration_hours"],
                "shedding_policy": c["shedding_policy"],
                "li_ion_pack_mass_kg": st["li_ion_pack_mass_kg"],
                "li_ion_mass_reduction_vs_s6_static_pct": st[
                    "li_ion_mass_reduction_vs_s6_static_pct"
                ],
                "service_fraction": dt["service_fraction"],
                "unserved_kwh": dt["unserved_kwh"],
                "atmosphere_crossing": bool(sc["atmosphere_crossing"]),
                "thermal_crossing": bool(sc["thermal_crossing"]),
                "maintenance_crossing": bool(sc["maintenance_crossing"]),
            }
            cases_out.append(compact)
            by_cid[c["case_id"]] = compact

        site_entry = {
            "site_id": site["site_id"],
            "habitat_archetype": site["habitat_archetype"],
            "cycle_hours": site["cycle_hours"],
            "s6_static_li_ion_pack_mass_kg": site["s6_steady_state_reference"][
                "static_dark_period_li_ion_pack_mass_kg"
            ],
            "transient_pure_pv_li_ion_pack_mass_kg": by_cid["pure_pv_li_ion_led_2p4_baseline"][
                "li_ion_pack_mass_kg"
            ],
            "transient_pure_pv_penalty_vs_s6_static_pct": site[
                "transient_pure_pv_penalty_vs_s6_static_pct"
            ],
            "transient_pure_pv_led_4p0_dark_shed_li_ion_kg": by_cid[
                "pure_pv_li_ion_led_4p0_dark_shed"
            ]["li_ion_pack_mass_kg"],
            "hybrid_20_to_30kwe_li_ion_mass_range_kg": list(
                site["hybrid_20_to_30kwe_li_ion_mass_range_kg"]
            ),
            "hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range": list(
                site["hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range"]
            ),
            "hybrid_25kwe_li_ion_pack_mass_kg": by_cid["hybrid_25kwe_fission_pv_batt"][
                "li_ion_pack_mass_kg"
            ],
            "fission_43kwe_48h_failover_li_ion_kg": by_cid["fission_43kwe_scram_48h_48h_batt"][
                "li_ion_pack_mass_kg"
            ],
            "fission_43kwe_n_plus_1_li_ion_kg": by_cid["fission_43kwe_n_plus_1"][
                "li_ion_pack_mass_kg"
            ],
            "case_count": len(cases_out),
            "cases": cases_out,
        }
        tb_sites_out.append(site_entry)
        tb_sites_by_id[site["site_id"]] = site_entry

    # Virtual-cell adapter readiness summary (grounded in virtual-cell-adapter-readiness.csv + allocation.json)
    vc_summary = {
        "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
        "all_capped_in_silico_or_synthetic_only": True,
        "all_wet_lab_validation_required": True,
        "clinical_or_therapeutic_authorized": False,
        "counted_toward_empirical_longevity_links": 0,
        "total_hook_count": len(vc_rows),
        "populated_repo_count": vc_alloc["populated_repo_count"],
        "populated_repos": list(vc_alloc["populated_repos"]),
        "canonical_adapter_covered_count": vc_alloc["canonical_adapter_covered_count"],
        "all_9_canonical_adapters_covered": bool(vc_alloc["all_9_canonical_adapters_covered"]),
        "canonical_adapters": list(vc_alloc["canonical_adapters_covered"]),
        "adapter_status_counts": dict(sorted(csv_status_counts.items())),
        "per_repo_counts": dict(sorted(csv_per_repo.items())),
        "per_adapter_counts": dict(vc_alloc["per_adapter_counts"]),
        "domain_coverage": {
            dom: {
                "repo_count": info["repo_count"],
                "repos": list(info["repos"]),
                "hook_count_non_disjoint": info["hook_count_non_disjoint"],
                "canonical_adapter_count": info["canonical_adapter_count"],
                **(
                    {"subdomains": dict(info["subdomains"])}
                    if "subdomains" in info
                    else {}
                ),
            }
            for dom, info in vc_alloc["domain_coverage"].items()
        },
        "epigenetic_alterations_locked_depth": epig_row["highest_research_evidence_depth"],
    }

    payload: dict[str, Any] = {
        "schema": OVERLAY_V2_SCHEMA,
        "overlay_version": 2,
        "scenario_id": "settlement-007",
        "synthetic": True,
        "sustainability": "not_assessed",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "non_habitable": True,
        "construction_blocked": True,
        "gates_status": "BG-001..015 UNRESOLVED",
        "disclaimer": (
            "AI-assisted personal hobby and learning settlement-007 trade-study, "
            "transient-bus, and virtual-cell readiness overlay sidecar (agent-run "
            "analysis; owner review pending). Optional read-only companion to "
            "godot/data/walkthrough-scene.json. All electrical bus closure, "
            "deep-space >50% O2 pyrolysis/PPA/Bosch trade points, Moon/Mars hourly "
            "transient storage runs, virtual-cell adapter hooks (strictly capped "
            "at in_silico_or_synthetic_only with wet_lab_validation_required=true "
            "and clinical_or_therapeutic_authorized=false), Allocator v5 "
            "stationary-first savings, and empirical longevity counts (0/12 E4, "
            "epigenetic_alterations locked at E1) are synthetic and illustrative. "
            "BG-001..015 remain UNRESOLVED, sustainability=not_assessed, "
            "non_habitable=true, habitability_assessed=false, and "
            "physical_flight_ready=false."
        ),
        "provenance": {
            "inputs": {
                "allocation_json": {
                    "path": DEFAULT_ALLOCATION_REL.as_posix(),
                    "bytes": len(alloc_raw),
                    "sha256": alloc_sha,
                },
                "deep_space_pyrolysis_bosch_json": {
                    "path": DEFAULT_PYROLYSIS_REL.as_posix(),
                    "bytes": len(pb_raw),
                    "sha256": pb_sha,
                },
                "transient_bus_storage_json": {
                    "path": DEFAULT_TRANSIENT_BUS_REL.as_posix(),
                    "bytes": len(tb_raw),
                    "sha256": tb_sha,
                },
                "virtual_cell_readiness_csv": {
                    "path": DEFAULT_VC_CSV_REL.as_posix(),
                    "bytes": len(vc_raw),
                    "sha256": vc_sha,
                },
            }
        },
        "allocator_v4": {
            "allocator_version": "v5",
            "primary_tie_break_mode": alloc["primary_tie_break_mode"],
            "legacy_comparison_tie_break_mode": alloc["legacy_comparison_tie_break_mode"],
            "active_repo_count": alloc["contribution_count"],
            "retired_repo_count": alloc["retired_repo_count"],
            "site_count": totals["site_count"],
            "task_definition_count": totals["task_definition_count"],
            "task_unit_count": totals["task_unit_count"],
            "unallocated_hours": totals["unallocated_hours"],
            "virtual_cell_tool_hook_count": totals["virtual_cell_tool_hook_count"],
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
                "epigenetic_alterations_highest_research_depth": epig_row[
                    "highest_research_evidence_depth"
                ],
            },
        },
        "bus_closure_summary": {
            "enclosed_habitat_count": s6_bus["summary_findings"]["enclosed_habitat_count"],
            "cea_1x_dehum_share_pct_range": list(
                s6_bus["summary_findings"]["cea_1x_dehumidification_share_of_demand_pct_range"]
            ),
            "led_4p0_deficit_closed_pct_range": list(
                s6_bus["summary_findings"]["led_only_4p0_umol_j_deficit_closed_pct_range"]
            ),
            "thermal_coupling_kwh_per_kwh": s6_bus["model_parameters"][
                "thermal_rejection_coupling_kwh_per_kwh"
            ],
            "key_takeaway": s6_bus["summary_findings"]["key_takeaway"],
        },
        "sites": sites_list,
        "sites_by_id": sites_by_id,
        "deep_space_trade": {
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "sustainability": "not_assessed",
            "gates_status": s6_ds["boundary_flags"]["bg_gates_status"],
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
            "tank_only_extra_dry_mass_kg": ds_o2["tank_only_alternative_at_50pct_o2"][
                "total_extra_dry_mass_kg"
            ],
            "tank_only_hydrolox_3p2kms_wet_mass_kg": ds_o2["tank_only_alternative_at_50pct_o2"][
                "hydrolox_450s_3p2kms_delta_wet_mass_kg"
            ],
            "o2_sweep": o2_sweep,
        },
        "deep_space_pyrolysis_bosch_trade": {
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "sustainability": "not_assessed",
            "gates_status": pb["bg_gates_status"],
            "water_matched_o2_recovery_pct": pb_reg_b["o2_recovery_pct"],
            "water_matched_partial_ppa_ch4_split_pct": pb_reg_b["required_ppa_ch4_split_pct"],
            "water_matched_partial_ppa_50k_dry_mass_258d_kg": pb_sf[
                "water_matched_partial_ppa_50k_dry_mass_258d_kg"
            ],
            "water_matched_partial_ppa_beats_tank_only_258d_50k": bool(
                pb_sf["water_matched_partial_ppa_beats_tank_only_258d_50k"]
            ),
            "s6_tank_only_50pct_extra_dry_mass_258d_kg": pb_bi[
                "s6_tank_only_50pct_extra_dry_mass_258d_kg"
            ],
            "water_matched_mode_a_solid_c_180d_kg": pb_sf["water_matched_mode_a_solid_c_180d_kg"],
            "ppa_max_o2_recovery_pct": pb_reg_c_ppa["o2_recovery_pct"],
            "co2_stoichiometric_ceiling_pct": pb_bi["pure_chemical_co2_stoichiometric_ceiling_pct"],
            "co2_ceiling_ppa_feasible": bool(pb_sf["co2_ceiling_ppa_feasible"]),
            "co2_ceiling_mode_a_solid_c_180d_kg": pb_sf["co2_ceiling_mode_a_solid_c_180d_kg"],
            "co2_ceiling_mode_b_solid_c_180d_kg": pb_sf["co2_ceiling_mode_b_solid_c_180d_kg"],
            "regime_count": len(pb_regimes_out),
            "architecture_case_count": pb_feasible_count + pb_infeasible_count,
            "feasible_case_count": pb_feasible_count,
            "infeasible_case_count": pb_infeasible_count,
            "key_takeaway": pb_sf["key_takeaway"],
            "regimes": pb_regimes_out,
        },
        "transient_bus_storage_trade": {
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "sustainability": "not_assessed",
            "gates_status": tb["building_gates_status"],
            "site_count": len(tb_sites_out),
            "total_dispatch_case_count": tb_total_cases,
            "nonzero_shortfall_case_count": tb_nonzero_shortfall_cases,
            "womb_interface_scenario_count": tb["womb_interface_export"]["scenario_count"],
            "moon_transient_pure_pv_li_ion_kg": tb_sf["moon_transient_pure_pv_li_ion_kg"],
            "moon_hybrid_20_to_30kwe_li_ion_range_kg": list(
                tb_sf["moon_hybrid_20_to_30kwe_li_ion_range_kg"]
            ),
            "moon_fission_48h_failover_li_ion_kg": tb_sf["moon_fission_48h_failover_li_ion_kg"],
            "mars_transient_pure_pv_li_ion_kg": tb_sf["mars_transient_pure_pv_li_ion_kg"],
            "mars_hybrid_20_to_30kwe_li_ion_range_kg": list(
                tb_sf["mars_hybrid_20_to_30kwe_li_ion_range_kg"]
            ),
            "mars_fission_48h_failover_li_ion_kg": tb_sf["mars_fission_48h_failover_li_ion_kg"],
            "key_takeaway": tb_sf["key_takeaway"],
            "sites": tb_sites_out,
            "sites_by_id": tb_sites_by_id,
        },
        "virtual_cell_adapter_readiness": vc_summary,
        "standing_boundaries": [
            "BG-001..015 remain UNRESOLVED (0/15 resolved; constructionBlocked=true, nonHabitable=true).",
            "sustainability=not_assessed, habitability_assessed=false, physical_flight_ready=false.",
            "All hardware performers remain R0 / simulation-only (physical_operation_authorized=false).",
            "All 35 virtual-cell tool hooks remain strictly capped at in_silico_or_synthetic_only with wet_lab_validation_required=true, clinical_or_therapeutic_authorized=false, and 0 links counted toward empirical E1-E4 longevity coverage.",
            "Owner review pending across all 34 empirical longevity links (0/12 E4 claims, epigenetic_alterations locked at E1_in_vitro_or_correlative; zero agent self-sign).",
            "walkthrough-scene.json (settlement-002) and settlement-006-overlay.json remain frozen byte-untouched; this file is an optional settlement-007 v2 sidecar.",
        ],
    }

    validate_overlay_v2_payload(payload, root)
    return payload


def validate_overlay_v2_payload(data: Any, root: Path = REPO_ROOT) -> None:
    """Validate a settlement-007 Godot v2 overlay sidecar fail-closed."""
    if not isinstance(data, dict):
        raise ValueError("overlay root must be a JSON object")
    _check_no_host_paths(data)
    if data.get("schema") != OVERLAY_V2_SCHEMA:
        raise ValueError(f"overlay.schema must be {OVERLAY_V2_SCHEMA!r}")
    if data.get("overlay_version") != 2:
        raise ValueError("overlay.overlay_version must be 2")
    if data.get("scenario_id") != "settlement-007":
        raise ValueError("overlay.scenario_id must be 'settlement-007'")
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
        raise ValueError(
            f"overlay.allocator_v4.primary_tie_break_mode must be {PRIMARY_TIE_BREAK_MODE!r}"
        )
    if alloc_v4.get("active_repo_count") != 14:
        raise ValueError("overlay.allocator_v4.active_repo_count must be 14")
    lon = alloc_v4.get("longevity_summary", {})
    if lon.get("e4_claimed_hallmark_count") != 0:
        raise ValueError("overlay longevity_summary.e4_claimed_hallmark_count must be 0")
    if lon.get("epigenetic_alterations_highest_research_depth") != "E1_in_vitro_or_correlative":
        raise ValueError(
            "overlay longevity_summary.epigenetic_alterations_highest_research_depth must be E1_in_vitro_or_correlative"
        )

    sites = data.get("sites")
    if not isinstance(sites, list) or len(sites) != 9:
        raise ValueError("overlay.sites must contain all 9 settlement-007 sites")
    site_ids = {s.get("site_id") for s in sites if isinstance(s, dict)}
    if not WALKTHROUGH_SITE_IDS.issubset(site_ids):
        raise ValueError("overlay.sites must include all 7 walkthrough sites")

    pb = data.get("deep_space_pyrolysis_bosch_trade")
    if not isinstance(pb, dict) or pb.get("physical_flight_ready") is not False:
        raise ValueError("overlay.deep_space_pyrolysis_bosch_trade must keep physical_flight_ready=false")
    if pb.get("co2_ceiling_ppa_feasible") is not False:
        raise ValueError("overlay.deep_space_pyrolysis_bosch_trade.co2_ceiling_ppa_feasible must be false")
    if pb.get("regime_count") != 6 or len(pb.get("regimes", [])) != 6:
        raise ValueError("overlay.deep_space_pyrolysis_bosch_trade must carry all 6 regimes")

    tb = data.get("transient_bus_storage_trade")
    if not isinstance(tb, dict) or tb.get("habitability_assessed") is not False:
        raise ValueError("overlay.transient_bus_storage_trade must keep habitability_assessed=false")
    if tb.get("site_count") != 2 or len(tb.get("sites", [])) != 2:
        raise ValueError("overlay.transient_bus_storage_trade must cover Moon and Mars")

    vc = data.get("virtual_cell_adapter_readiness")
    if not isinstance(vc, dict):
        raise ValueError("overlay.virtual_cell_adapter_readiness must be an object")
    if vc.get("evidence_depth_cap") != VIRTUAL_CELL_EVIDENCE_DEPTH_CAP:
        raise ValueError("overlay virtual_cell_adapter_readiness.evidence_depth_cap violated")
    if vc.get("all_capped_in_silico_or_synthetic_only") is not True:
        raise ValueError("overlay virtual_cell_adapter_readiness.all_capped_in_silico_or_synthetic_only must be true")
    if vc.get("all_wet_lab_validation_required") is not True:
        raise ValueError("overlay virtual_cell_adapter_readiness.all_wet_lab_validation_required must be true")
    if vc.get("clinical_or_therapeutic_authorized") is not False:
        raise ValueError("overlay virtual_cell_adapter_readiness.clinical_or_therapeutic_authorized must be false")
    if vc.get("counted_toward_empirical_longevity_links") != 0 or isinstance(
        vc.get("counted_toward_empirical_longevity_links"), bool
    ):
        raise ValueError("overlay virtual_cell_adapter_readiness.counted_toward_empirical_longevity_links must be 0")
    if vc.get("all_9_canonical_adapters_covered") is not True:
        raise ValueError("overlay virtual_cell_adapter_readiness must cover all 9 canonical adapters")

    # Verify provenance pins against repository files.
    root = Path(root).resolve()
    prov_inputs = data.get("provenance", {}).get("inputs", {})
    expected_files = {
        "allocation_json": root / DEFAULT_ALLOCATION_REL,
        "deep_space_pyrolysis_bosch_json": root / DEFAULT_PYROLYSIS_REL,
        "transient_bus_storage_json": root / DEFAULT_TRANSIENT_BUS_REL,
        "virtual_cell_readiness_csv": root / DEFAULT_VC_CSV_REL,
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
        description="Emit or verify optional settlement-007 Godot v2 overlay sidecar JSON."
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
        help="Output JSON path (default: godot/data/settlement-007-overlay.json).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that the target v2 overlay JSON exists, is valid, and matches canonical bytes.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    do_check = bool(args.check or args.command == "check")
    root = Path(__file__).resolve().parent
    out_path = root / DEFAULT_OUT_REL if args.out is None else Path(args.out)

    try:
        payload = build_overlay_v2_payload(root)
        expected_bytes = canonical_json_bytes(payload)
        expected_sha = sha256_bytes(expected_bytes)

        if do_check:
            existing_obj, existing_raw, existing_sha = _read_regular_json(out_path)
            validate_overlay_v2_payload(existing_obj, root)
            if existing_raw != expected_bytes:
                raise ValueError(
                    f"{out_path} differs from canonical v2 overlay export "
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
