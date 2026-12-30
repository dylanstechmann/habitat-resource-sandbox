#!/usr/bin/env python3
"""Deterministic builder & static site stager for the Habitat Resource Sandbox Web Explorer.

Pure Python standard library (zero third-party dependencies).
Reads tracked repository data:
  - `godot/data/walkthrough-scene.json` (settlement-002 7-site matrix, 10 zones, BUNKER-01, BG-001..015)
  - `godot/data/settlement-007-overlay.json` (settlement-007 v2 sidecar & standing boundaries)
  - `examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json` (6 O2 closure regimes)
  - `examples/settlement-007/transient-bus-storage-study.json` (Moon 708 h & Mars 720 h hourly bus cases)
  - `examples/settlement-007/allocation/site-summary.csv` (9-site weekly labor allocation)
  - `examples/settlement-007/allocation/longevity-coverage.csv` (12-hallmark evidence-depth ledger)
  - `scenarios.json` + exact Python `habitat.py` reference results

Emits deterministic `web/explorer-data.json` (sorted keys, zero host paths, zero timestamps).
With `--stage-site OUT_DIR`, copies `web/` + `.nojekyll` and stages `builds/godot-web/` under
`OUT_DIR/walkthrough/` for zero-COOP/COEP GitHub Pages or local HTTP preview.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import shutil
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import habitat  # noqa: E402


def _load_json(path: Path) -> Any:
    def _reject_const(val: str) -> Any:
        raise ValueError(f"Non-standard JSON constant {val!r} in {path}")

    return json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_const)


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def _compact_pyrolysis(pyro: dict[str, Any]) -> dict[str, Any]:
    regimes_out: list[dict[str, Any]] = []
    for r in pyro["regimes"]:
        archs_out: list[dict[str, Any]] = []
        for a in r["architectures"]:
            dmb = a.get("dry_mass_breakeven") or {}
            sinks_out: dict[str, Any] = {}
            for sk, sv in (dmb.get("by_radiator_sink") or {}).items():
                horizons_out: dict[str, Any] = {}
                for hk, hv in (sv.get("horizons") or {}).items():
                    horizons_out[hk] = {
                        "horizon_days": hv.get("horizon_days"),
                        "total_incremental_dry_mass_kg": hv.get("total_incremental_dry_mass_kg"),
                        "avoided_o2_plus_25pct_tankage_kg": hv.get("avoided_o2_plus_25pct_tankage_kg"),
                        "net_dry_mass_vs_50pct_tanked_o2_kg": hv.get("net_dry_mass_vs_50pct_tanked_o2_kg"),
                        "cumulative_solid_carbon_kg": hv.get("cumulative_solid_carbon_kg"),
                        "cumulative_cartridge_hardware_mass_kg": hv.get("cumulative_cartridge_hardware_mass_kg"),
                        "beats_50pct_tanked_o2_over_horizon": hv.get("beats_50pct_tanked_o2_over_horizon"),
                    }
                sinks_out[sk] = {
                    "breakeven_status": sv.get("breakeven_status"),
                    "breakeven_days_vs_50pct_tanked_o2": sv.get("breakeven_days_vs_50pct_tanked_o2"),
                    "fixed_reactor_mass_kg": sv.get("fixed_reactor_mass_kg"),
                    "daily_cartridge_hardware_rate_kg_per_day": sv.get("daily_cartridge_hardware_rate_kg_per_day"),
                    "daily_avoided_o2_plus_tankage_kg_per_day": sv.get("daily_avoided_o2_plus_tankage_kg_per_day"),
                    "horizons": horizons_out,
                }
            st = a.get("stoichiometry") or {}
            archs_out.append(
                {
                    "architecture_id": a["architecture_id"],
                    "label": a["label"],
                    "feasible": a["feasible"],
                    "infeasibility_reason": a.get("infeasibility_reason"),
                    "stoichiometry": {
                        "ch4_h2_recovery_pct_alpha": st.get("ch4_h2_recovery_pct_alpha"),
                        "ppa_ch4_split_pct": st.get("ppa_ch4_split_pct"),
                        "co2_utilization_pct": st.get("co2_utilization_pct"),
                        "solid_carbon_kg_per_day": st.get("solid_carbon_kg_per_day"),
                        "solid_carbon_180d_kg": st.get("solid_carbon_180d_kg"),
                        "solid_carbon_258p12d_kg": st.get("solid_carbon_258p12d_kg"),
                        "c2h2_vented_kg_per_day": st.get("c2h2_vented_kg_per_day"),
                        "ch4_vented_kg_per_day": st.get("ch4_vented_kg_per_day"),
                        "zero_solid_carbon": st.get("zero_solid_carbon"),
                    },
                    "by_radiator_sink": sinks_out,
                }
            )
        regimes_out.append(
            {
                "regime_id": r["regime_id"],
                "title": r["title"],
                "o2_recovery_pct": r["o2_recovery_pct"],
                "co2_utilization_pct": r["co2_utilization_pct"],
                "required_ch4_h2_recovery_pct_alpha": r["required_ch4_h2_recovery_pct_alpha"],
                "required_ppa_ch4_split_pct": r["required_ppa_ch4_split_pct"],
                "ppa_stoichiometrically_feasible": r["ppa_stoichiometrically_feasible"],
                "exceeds_pure_co2_stoichiometric_ceiling": r["exceeds_pure_co2_stoichiometric_ceiling"],
                "recovered_o2_total_kg_per_day": r["recovered_o2_total_kg_per_day"],
                "net_tanked_o2_drawdown_kg_per_day": r["net_tanked_o2_drawdown_kg_per_day"],
                "o2_reserve_days": r["o2_reserve_days"],
                "water_75pct_reserve_days": r["water_75pct_reserve_days"],
                "coupled_transit_endurance_days": r["coupled_transit_endurance_days"],
                "limiting_consumable": r["limiting_consumable"],
                "summary_note": r["summary_note"],
                "architectures": archs_out,
            }
        )

    return {
        "schema": pyro["schema"],
        "site_id": pyro["site_id"],
        "baseline_inputs": pyro["baseline_inputs"],
        "stoichiometric_laws": pyro["stoichiometric_laws"],
        "summary_findings": pyro["summary_findings"],
        "regimes": regimes_out,
    }


def _compact_transient_bus(tbus: dict[str, Any]) -> dict[str, Any]:
    sites_out: list[dict[str, Any]] = []
    for s in tbus["sites"]:
        cases_out: list[dict[str, Any]] = []
        for c in s["cases"]:
            dt = c["dispatch_totals"]
            ss = c["storage_sizing"]
            cases_out.append(
                {
                    "case_id": c["case_id"],
                    "architecture_group": c["architecture_group"],
                    "description": c["description"],
                    "base_fission_kwe": c["base_fission_kwe"],
                    "peak_pv_kwe": c["peak_pv_kwe"],
                    "led_efficacy_umol_per_j": c["led_efficacy_umol_per_j"],
                    "scram_duration_hours": c["scram_duration_hours"],
                    "shedding_policy": c["shedding_policy"],
                    "li_ion_pack_mass_kg": ss["li_ion_pack_mass_kg"],
                    "usable_capacity_kwh": ss["usable_capacity_kwh"],
                    "li_ion_mass_reduction_vs_s6_static_pct": ss["li_ion_mass_reduction_vs_s6_static_pct"],
                    "cyclic_soc_closed": ss["cyclic_soc_closed"],
                    "service_fraction": dt["service_fraction"],
                    "shortfall_ratio": dt["shortfall_ratio"],
                    "requested_kwh": dt["requested_kwh"],
                    "served_kwh": dt["served_kwh"],
                    "unserved_kwh": dt["unserved_kwh"],
                    "first_shortfall_hour": dt["first_shortfall_hour"],
                    "support_crossings": c["support_crossings"],
                    "critical_unserved_kwh": {
                        k: c["categories"][k]["unserved_kwh"]
                        for k in ("air_scrubbing", "water_treatment", "thermal_rejection")
                        if k in c["categories"]
                    },
                }
            )
        sites_out.append(
            {
                "site_id": s["site_id"],
                "profile_label": s["profile_label"],
                "cycle_hours": s["cycle_hours"],
                "s6_steady_state_reference": s["s6_steady_state_reference"],
                "transient_pure_pv_penalty_vs_s6_static_pct": s["transient_pure_pv_penalty_vs_s6_static_pct"],
                "hybrid_20_to_30kwe_li_ion_mass_range_kg": s["hybrid_20_to_30kwe_li_ion_mass_range_kg"],
                "hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range": s["hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range"],
                "cases": cases_out,
            }
        )
    return {
        "schema": tbus["schema"],
        "summary_findings": tbus["summary_findings"],
        "sites": sites_out,
    }


def _build_habitat_24h_section(scenarios_doc: dict[str, Any]) -> dict[str, Any]:
    ref_vectors: dict[str, Any] = {}
    for sc in scenarios_doc["scenarios"]:
        sid = sc["id"]
        base = habitat.simulate(sc, reserve=True)
        intr = habitat.compare_interruption(sc, 6, 18, reserve=True, supply="both")
        ref_vectors[sid] = {
            "baseline_unmet_energy_kwh": round(base["unmet_energy_kwh"], 6),
            "baseline_unmet_water_l": round(base["unmet_water_l"], 6),
            "interrupt_6_18_unmet_energy_kwh": round(intr["interrupted"]["unmet_energy_kwh"], 6),
            "interrupt_6_18_unmet_water_l": round(intr["interrupted"]["unmet_water_l"], 6),
            "interrupt_6_18_min_energy_start_kwh": round(intr["interrupted"]["reserve"]["energy_kwh"]["minimum_initial_stock"], 6),
            "interrupt_6_18_min_energy_cap_kwh": round(intr["interrupted"]["reserve"]["energy_kwh"]["minimum_capacity"], 6),
            "interrupt_6_18_min_water_start_l": round(intr["interrupted"]["reserve"]["water_l"]["minimum_initial_stock"], 6),
            "interrupt_6_18_min_water_cap_l": round(intr["interrupted"]["reserve"]["water_l"]["minimum_capacity"], 6),
        }
    return {
        "schema": scenarios_doc["schema"],
        "scenarios": scenarios_doc["scenarios"],
        "python_reference_vectors": ref_vectors,
    }


def build_explorer_data(root: Path = ROOT) -> dict[str, Any]:
    ws = _load_json(root / "godot" / "data" / "walkthrough-scene.json")
    ov = _load_json(root / "godot" / "data" / "settlement-007-overlay.json")
    pyro = _load_json(root / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json")
    tbus = _load_json(root / "examples" / "settlement-007" / "transient-bus-storage-study.json")
    site_summary = _load_csv(root / "examples" / "settlement-007" / "allocation" / "site-summary.csv")
    longevity_rows = _load_csv(root / "examples" / "settlement-007" / "allocation" / "longevity-coverage.csv")
    scenarios_doc = _load_json(root / "scenarios.json")

    bunker_gates = ws["gates"]["bunker_gates"]
    resolved_count = int(ws["gates"]["resolved_count"])
    unresolved_count = sum(1 for g in bunker_gates if g["status"] == "UNRESOLVED")

    return {
        "schema": "habitat-resource-sandbox/web-explorer-data/1",
        "schema_version": 1,
        "synthetic": True,
        "sustainability": "not_assessed",
        "habitability_assessed": False,
        "physical_operation_authorized": False,
        "physical_flight_ready": False,
        "construction_blocked": True,
        "bunker_gates_resolved": resolved_count,
        "bunker_gates_unresolved": unresolved_count,
        "standing_boundaries": ov["standing_boundaries"],
        "walkthrough": {
            "scenario_id": ws["scenario_id"],
            "horizon_days": ws["horizon_days"],
            "population": ws["population"],
            "honesty_notice": ws["honesty_notice"],
            "disclaimer": ws["disclaimer"],
            "resource_order": ws["resource_order"],
            "bunker_core": ws["bunker_core"],
            "bunker_gates": bunker_gates,
            "deferred_sites": ws["deferred_sites"],
            "zones": ws["zones"],
            "sites": ws["sites"],
            "services": ws["services"],
        },
        "settlement_007": {
            "scenario_id": ov["scenario_id"],
            "overlay_version": ov["overlay_version"],
            "bus_closure_summary": ov["bus_closure_summary"],
            "site_allocation_summary": site_summary,
            "longevity_coverage": [
                {
                    "hallmark": row["hallmark"],
                    "research_covered": row["research_covered"] == "true",
                    "repo_count": int(row["repo_count"]),
                    "repos": row["repos"],
                    "highest_research_evidence_depth": row["highest_research_evidence_depth"],
                    "depth_count_E4": int(row["depth_count_E4_human_or_lifespan"]),
                    "depth_count_E3": int(row["depth_count_E3_in_vivo_model"]),
                    "depth_count_E2": int(row["depth_count_E2_target_engagement"]),
                    "depth_count_E1": int(row["depth_count_E1_in_vitro_or_correlative"]),
                    "owner_review_pending_link_count": int(row["owner_review_pending_link_count"]),
                    "thin_evidence_flag": row["thin_evidence_flag"] == "true",
                    "thin_evidence_reason": row["thin_evidence_reason"],
                }
                for row in longevity_rows
            ],
        },
        "pyrolysis_bosch_trade": _compact_pyrolysis(pyro),
        "transient_bus_study": _compact_transient_bus(tbus),
        "habitat_24h": _build_habitat_24h_section(scenarios_doc),
    }


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def stage_pages_site(
    *,
    root: Path = ROOT,
    web_dir: Path | None = None,
    godot_dir: Path | None = None,
    out_dir: Path,
    require_godot: bool = False,
) -> dict[str, Any]:
    src_web = web_dir or (root / "web")
    src_godot = godot_dir or (root / "builds" / "godot-web")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    web_files = 0
    for item in sorted(src_web.iterdir()):
        if item.name == "walkthrough":
            continue
        dst = out_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
        web_files += 1

    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    godot_staged = False
    godot_files = 0
    if (src_godot / "index.html").is_file():
        dst_wt = out_dir / "walkthrough"
        dst_wt.mkdir(parents=True, exist_ok=True)
        for item in sorted(src_godot.iterdir()):
            if item.is_file():
                shutil.copy2(item, dst_wt / item.name)
                godot_files += 1
        godot_staged = True
    elif require_godot:
        raise FileNotFoundError(
            f"Required Godot WebAssembly export missing at {src_godot / 'index.html'}; "
            "run `bash tools/export_web.sh` first."
        )

    return {
        "out_dir": str(out_dir),
        "web_entries": web_files,
        "godot_staged": godot_staged,
        "godot_files": godot_files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build & stage Habitat Resource Sandbox web explorer.")
    parser.add_argument("--web-dir", type=Path, default=ROOT / "web", help="Tracked web directory (default: web/)")
    parser.add_argument("--check", action="store_true", help="Check web/explorer-data.json byte-exact determinism.")
    parser.add_argument("--stage-site", type=Path, default=None, help="Stage full static site into this directory.")
    parser.add_argument(
        "--require-godot",
        action="store_true",
        help="Fail --stage-site if builds/godot-web/index.html is missing.",
    )
    args = parser.parse_args(argv)

    data = build_explorer_data(ROOT)
    rendered = render_json(data)
    data_path = args.web_dir / "explorer-data.json"

    if args.check:
        if not data_path.is_file():
            print(f"[build_web_explorer] FAIL: missing {data_path}", file=sys.stderr)
            return 1
        if data_path.read_text(encoding="utf-8") != rendered:
            print(
                f"[build_web_explorer] FAIL: {data_path} is out of date; "
                "run `python3 -B tools/build_web_explorer.py` to regenerate.",
                file=sys.stderr,
            )
            return 1
        print(f"[build_web_explorer] OK: {data_path.name} is byte-identical ({len(rendered)} bytes)")
    else:
        args.web_dir.mkdir(parents=True, exist_ok=True)
        data_path.write_text(rendered, encoding="utf-8")
        print(
            f"[build_web_explorer] WROTE {data_path} "
            f"(sites={len(data['walkthrough']['sites'])}, zones={len(data['walkthrough']['zones'])}, "
            f"pyro_regimes={len(data['pyrolysis_bosch_trade']['regimes'])}, "
            f"tbus_sites={len(data['transient_bus_study']['sites'])}, "
            f"scenarios_24h={len(data['habitat_24h']['scenarios'])})"
        )

    if args.stage_site is not None:
        info = stage_pages_site(
            root=ROOT,
            web_dir=args.web_dir,
            out_dir=args.stage_site,
            require_godot=args.require_godot,
        )
        print(
            f"[build_web_explorer] STAGED {info['out_dir']} "
            f"(web_entries={info['web_entries']}, godot_staged={info['godot_staged']}, godot_files={info['godot_files']})"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
