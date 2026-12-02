#!/usr/bin/env python3
"""Deterministic settlement-004 Operations, Longevity & Counterfactual CAP-INC allocation engine.

Pure-stdlib sibling module to ``settlement_004_contract.py`` (which remains
untouched and byte-pinned across all 20 contributing repositories). Loads and
validates ``examples/settlement-004/scenario.json``, all 20
``operations-contribution/2`` files, and the ``settlement-002`` baseline
balance ledger, then:

1. Runs the deterministic weekly allocation engine across all 20 repositories
   and all 9 sites (including ``comparative_transit_ledger`` ``deep-space-ship``).
2. Computes ranked humanoid skill gaps (``<= S2_human_in_loop``) reporting both
   the non-disjoint gap sum and the unique ``<= S2`` ceiling.
3. Computes the 9-site ``settlement-002`` baseline crosscheck (7 base sites plus
   ``no_baseline`` for ``earth-surface-rural-florida`` and ``deep-space-ship``).
4. Computes the 12-hallmark López-Otín et al. (2023) longevity coverage and
   ``evidence_depth`` matrix with explicit thin-evidence flagging and zero-E4
   tracking.
5. Re-runs the exact allocator engine in memory across 3 counterfactual
   ``CAP-INC`` scenarios (``baseline_r0``, ``post_cap_inc_same_fleet``,
   ``post_cap_inc_with_fleet_relief``) explicitly flagged simulation-only (R0,
   ``physical_operation_authorized=false``, ``sterile_fluid_path=false``,
   ``BG-001..015 UNRESOLVED``).
6. Emits 7 deterministic UTF-8 LF artifacts into
   ``examples/settlement-004/allocation/``.

AI-assisted personal hobby and learning prototype. All quantities, task hours,
performer capacities, skill-gap rankings, counterfactual CAP-INC scenarios, and
longevity evidence links are synthetic and illustrative. ``BG-001..015`` remain
UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed``
remains ``false``. All hardware remains R0 / simulation-only; no flight,
clinical, wet-lab protocol, sterile fluid-path, therapeutic, habitation,
life-support, agronomic, fabrication, or construction readiness is claimed.
"""

from __future__ import annotations

import argparse
import copy
import csv
from decimal import Decimal
import io
import math
from pathlib import Path
import sys
import tempfile
from typing import Any

from settlement_004_contract import (
    ALLOCATION_SCHEMA,
    DEFAULT_BASE_BALANCE_PATH,
    DEFAULT_SCENARIO_PATH,
    OperationsError,
    REPO_ROOT,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
    validate_contribution,
)

DEFAULT_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-004" / "contributions"
DEFAULT_ALLOCATION_OUT_DIR = REPO_ROOT / "examples" / "settlement-004" / "allocation"

ALLOCATION_FILENAMES: tuple[str, ...] = (
    "allocation.json",
    "allocation.md",
    "task-assignments.csv",
    "site-summary.csv",
    "humanoid-gaps.csv",
    "longevity-coverage.csv",
    "counterfactual-cap-inc.csv",
)

SOFTWARE_AGENT_ALLOWED_SKILLS: frozenset[str] = frozenset(
    {"data_review_evidence", "scheduling_planning"}
)
S0_SAFETY_CLASS = "S0_software_only"
S2_SAFETY_CLASS = "S2_human_in_loop"
S3_SAFETY_CLASS = "S3_crew_judgement_only"
SETTLEMENT_002_TIERS: frozenset[str] = frozenset(
    {"priority_integrated", "comparative_exploration"}
)

CURRICULUM_ONLY_DEPTH = "curriculum_only"
E4_EVIDENCE_DEPTH = "E4_human_or_lifespan"
THIN_RESEARCH_EVIDENCE_DEPTHS: frozenset[str | None] = frozenset({
    None,
    "E0_hypothesis_or_slogan",
    "E1_in_vitro_or_correlative",
    "in_silico_or_synthetic_only",
})
THIN_NON_EDUCATIONAL_LINK_THRESHOLD = 2

CAP_INC_HARDWARE_SKILLS: tuple[str, ...] = (
    "instrument_operation",
    "liquid_handling",
    "planting_harvesting",
    "irrigation_maintenance",
    "sterile_technique",
)
CAP_INC_04_TRIAGE_PREFIX = "organoid-phenotyping:mask-qc-provenance-audit-"
CAP_INC_EXCLUDED_SITES: frozenset[str] = frozenset({"satellite-platform"})

GRAVITY_TERRESTRIAL_RELIEF_SITES: frozenset[str] = frozenset({
    "earth-subsurface",
    "moon-subsurface",
    "mars-subsurface",
    "earth-underwater",
    "sky-island",
    "earth-surface-rural-florida",
})
MICROGRAVITY_RELIEF_SITES: frozenset[str] = frozenset({
    "orbital-station",
    "deep-space-ship",
})
FLEET_RELIEF_HOURS_BY_SITE: dict[str, Decimal] = {
    "earth-subsurface": Decimal(42),
    "moon-subsurface": Decimal(42),
    "mars-subsurface": Decimal(42),
    "earth-underwater": Decimal(42),
    "orbital-station": Decimal(21),
    "satellite-platform": Decimal(0),
    "sky-island": Decimal(42),
    "earth-surface-rural-florida": Decimal(42),
    "deep-space-ship": Decimal(21),
}

ALLOCATION_DISCLAIMER = (
    "AI-assisted personal hobby and learning operations, longevity, and "
    "counterfactual CAP-INC allocation (settlement-004) across 9 sites "
    "(including comparative_transit_ledger deep-space-ship via 5/5 synthetic "
    "physical ledgers) and 20 repositories. All weekly task hours, performer "
    "capacities, humanoid skill gaps, counterfactual CAP-INC scenarios, "
    "settlement-002 crosschecks, and longevity evidence_depth links are "
    "synthetic and illustrative. BG-001..015 remain UNRESOLVED, sustainability "
    "remains not_assessed, physical_flight_ready remains false, "
    "habitability_assessed remains false, sterile_fluid_path remains false, "
    "and all hardware remains R0 / simulation-only with "
    "physical_operation_authorized=false. No flight, clinical, wet-lab "
    "protocol, therapeutic, habitation, life-support, agronomic, fabrication, "
    "or construction readiness is claimed."
)

STANDING_GATES: tuple[str, ...] = (
    "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).",
    "Sustainability remains not_assessed across all 9 settlement-004 sites.",
    "deep-space-ship enters comparative_transit_ledger operations bookkeeping via 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json, with physical_flight_ready=false and habitability_assessed=false.",
    "All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.",
    "Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, or hardware deployment.",
    "All longevity links and evidence_depth grades are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.",
    "Owner review and approval of synthetic settlement-004 weekly operations allocation pending (AI-assisted personal hobby and learning prototype).",
)

HUMANOID_SKILL_GAPS_METHODOLOGY = (
    "Evaluates every (task, site) unit with safety_rank[safety_class] <= "
    "safety_rank['S2_human_in_loop'] and (crew_hours + unallocated_hours) > 0 "
    "against the union of skills across active humanoid capabilities "
    "(initial hours_per_week > 0) at that site. Multi-skill tasks list each "
    "missing prerequisite skill, so per-skill crew_and_unallocated_hours_per_week "
    "values overlap for tasks missing multiple skills: both the non-disjoint "
    "sum across ranked skills and the unique <= S2_human_in_loop ceiling are "
    "reported explicitly. Automating a multi-skill task requires acquiring "
    "every missing prerequisite skill. S3_crew_judgement_only tasks are "
    "intentionally excluded because they are never automatable."
)

LONGEVITY_COVERAGE_METHODOLOGY = (
    "Maps all 12 López-Otín et al. (2023) aging hallmarks across all 20 "
    "contribution longevity_links (including structured evidence_depth grades) "
    "and task longevity_hallmarks tags. Per-hallmark hours sum across all "
    "(task, site) units whose task.longevity_hallmarks includes that hallmark "
    "and are therefore non-disjoint across hallmarks; top-level "
    "unique_longevity_* totals deduplicate multi-hallmark tasks. "
    "highest_evidence_depth and highest_research_evidence_depth rank grades "
    "by scenario.evidence_depth_grades order (E4_human_or_lifespan strongest "
    "to curriculum_only lightest). thin_evidence_flag is true whenever "
    "highest_research_evidence_depth is null or in "
    "{E0_hypothesis_or_slogan, E1_in_vitro_or_correlative, "
    "in_silico_or_synthetic_only} OR non_educational_link_count <= 2. All "
    "entries are literature-evidence-only, in-silico, or synthetic fixtures; "
    "no biological, clinical, or therapeutic claim is made."
)

COUNTERFACTUAL_CAP_INC_METHODOLOGY = (
    "Counterfactual simulation only (readiness=R0, "
    "physical_operation_authorized=false, sterile_fluid_path=false, "
    "BG-001..015 UNRESOLVED). Re-runs the exact deterministic settlement-004 "
    "allocator engine in memory across three scenarios: (1) baseline_r0 "
    "(unmodified 20-repo contributions); (2) post_cap_inc_same_fleet (adds "
    "the 5 hardware gap skills instrument_operation, liquid_handling, "
    "planting_harvesting, irrigation_maintenance, sterile_technique to active "
    "humanoid capabilities excluding satellite-platform, and models CAP-INC-04 "
    "software triage split by evaluating organoid-phenotyping:mask-qc-provenance-audit-* "
    "at S0_software_only, keeping baseline humanoid weekly hour pools unchanged "
    "to expose capacity saturation); and (3) post_cap_inc_with_fleet_relief "
    "(same CAP-INC-01..06 unlocks plus +1 Pocket Pal unit: +42 h/wk on "
    "gravity/terrestrial sites earth-subsurface, moon-subsurface, "
    "mars-subsurface, earth-underwater, sky-island, earth-surface-rural-florida; "
    "+21 h/wk on microgravity sites orbital-station and deep-space-ship; "
    "0 h/wk on satellite-platform)."
)


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise OperationsError(f"refusing to write through symlink path: {path}")


def _parse_finite_number_decimal(value: Any, label: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OperationsError(f"{label} must be a finite number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise OperationsError(f"{label} must be finite, got {value!r}")
    return Decimal(str(value))


def load_contributions(
    contributions_dir: Path,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[dict[str, Any]]:
    """Load and strictly validate all contribution files declared in ``scenario``."""
    if not contributions_dir.is_dir():
        raise OperationsError(f"contributions directory does not exist: {contributions_dir}")

    json_paths = sorted(contributions_dir.glob("*.json"))
    if not json_paths:
        raise OperationsError(f"no contribution JSON files found in {contributions_dir}")

    by_repo: dict[str, dict[str, Any]] = {}
    for path in json_paths:
        if path.is_symlink() or not path.is_file():
            raise OperationsError(f"contribution path must be a regular non-symlink file: {path}")
        obj, raw = load_strict_json(path)
        errors = validate_contribution(obj, scenario, scenario_sha256)
        if errors:
            raise OperationsError(f"invalid contribution {path}: " + "; ".join(errors))
        repo = obj["repo"]
        if repo in by_repo:
            raise OperationsError(
                f"duplicate contribution for repo {repo!r}: {by_repo[repo]['filename']} and {path.name}"
            )
        by_repo[repo] = {
            "repo": repo,
            "zone_id": obj["zone_id"],
            "filename": path.name,
            "bytes": len(raw),
            "sha256": sha256_bytes(raw),
            "data": obj,
        }

    expected_repos = list(scenario["contributing_repos"])
    missing = [r for r in expected_repos if r not in by_repo]
    if missing:
        raise OperationsError(
            "missing contribution file(s) for scenario.contributing_repos: " + ", ".join(missing)
        )
    extra = sorted(set(by_repo.keys()) - set(expected_repos))
    if extra:
        raise OperationsError(
            "unexpected contribution repo(s) not in scenario.contributing_repos: " + ", ".join(extra)
        )

    return [by_repo[repo] for repo in expected_repos]


def load_base_balance(
    base_balance_path: Path,
    scenario: dict[str, Any],
) -> tuple[dict[str, Any], str, int]:
    """Load and validate the settlement-002 baseline balance ledger."""
    obj, raw = load_strict_json(base_balance_path)
    if not isinstance(obj, dict) or not isinstance(obj.get("sites"), dict):
        raise OperationsError(f"invalid settlement-002 balance ledger: {base_balance_path}")

    for site in scenario["sites"]:
        sid = site["site_id"]
        if site["tier"] in SETTLEMENT_002_TIERS:
            site_entry = obj["sites"].get(sid)
            if not isinstance(site_entry, dict) or not isinstance(site_entry.get("resources"), dict):
                raise OperationsError(
                    f"base balance {base_balance_path} missing site resources for {sid!r}"
                )
            res = site_entry["resources"]
            for key in ("robot_hours_per_day", "crew_hours_per_day"):
                if not isinstance(res.get(key), dict) or "net" not in res[key]:
                    raise OperationsError(
                        f"base balance {base_balance_path} missing {sid}.{key}.net"
                    )
                _parse_finite_number_decimal(res[key]["net"], f"{sid}.{key}.net")
    return obj, sha256_bytes(raw), len(raw)


def _is_automation_eligible(
    cap: dict[str, Any],
    task: dict[str, Any],
    site_id: str,
    initial_hours: Decimal,
    safety_rank: dict[str, int],
) -> bool:
    """Return True if ``cap`` is statically eligible to automate ``(task, site_id)``."""
    performer_class = cap["performer_class"]
    if performer_class == "crew":
        return False
    if site_id not in cap["site_ids"]:
        return False
    if initial_hours <= 0:
        return False
    req_skills = set(task["required_skills"])
    if not req_skills.issubset(cap["skills"]):
        return False
    task_safety = task["safety_class"]
    if task_safety == S3_SAFETY_CLASS:
        return False
    if safety_rank[task_safety] > safety_rank[cap["max_safety_class"]]:
        return False
    if performer_class == "software_agent":
        if task_safety != S0_SAFETY_CLASS:
            return False
        if not req_skills.issubset(SOFTWARE_AGENT_ALLOWED_SKILLS):
            return False
    return True


def _is_crew_eligible(
    cap: dict[str, Any],
    task: dict[str, Any],
    site_id: str,
    safety_rank: dict[str, int],
) -> bool:
    """Return True if crew capability ``cap`` can perform ``(task, site_id)``."""
    if cap["performer_class"] != "crew":
        return False
    if site_id not in cap["site_ids"]:
        return False
    if not set(task["required_skills"]).issubset(cap["skills"]):
        return False
    if safety_rank[task["safety_class"]] > safety_rank[cap["max_safety_class"]]:
        return False
    return True


def _run_core_allocation(
    scenario: dict[str, Any],
    cap_records: list[tuple[str, dict[str, Any]]],
    task_records: list[tuple[str, dict[str, Any]]],
) -> dict[str, Any]:
    """Execute the deterministic allocation algorithm over ``cap_records`` and ``task_records``.

    Shared verbatim by the primary ``settlement-004`` allocation and all three
    counterfactual ``CAP-INC`` simulation runs.
    """
    safety_classes = list(scenario["safety_classes"])
    safety_rank: dict[str, int] = {name: idx for idx, name in enumerate(safety_classes)}
    performer_classes = list(scenario["performer_classes"])
    site_order = [site["site_id"] for site in scenario["sites"]]
    site_meta = {site["site_id"]: site for site in scenario["sites"]}

    cap_by_id: dict[str, tuple[str, dict[str, Any]]] = {}
    initial_hours_by_cap: dict[str, Decimal] = {}
    rem_cap: dict[tuple[str, str], Decimal] = {}
    for repo, cap in cap_records:
        cid = cap["capability_id"]
        if cid in cap_by_id:
            raise OperationsError(f"duplicate capability_id across contributions: {cid!r}")
        cap_by_id[cid] = (repo, cap)
        hours = parse_nonneg_decimal_str(cap["hours_per_week"])
        initial_hours_by_cap[cid] = hours
        for sid in cap["site_ids"]:
            rem_cap[(cid, sid)] = hours

    # Expand (task, site) units and compute static automation eligibility.
    units: list[dict[str, Any]] = []
    for repo, task in task_records:
        for sid in task["site_ids"]:
            eligible_auto = sorted(
                cap["capability_id"]
                for _, cap in cap_records
                if _is_automation_eligible(
                    cap, task, sid, initial_hours_by_cap[cap["capability_id"]], safety_rank
                )
            )
            units.append({
                "repo": repo,
                "task": task,
                "site_id": sid,
                "eligible_auto": eligible_auto,
                "safety_rank": safety_rank[task["safety_class"]],
            })

    # Deterministic processing order: (eligible_auto_count, -safety_rank, task_id, site_id).
    units.sort(
        key=lambda u: (
            len(u["eligible_auto"]),
            -u["safety_rank"],
            u["task"]["task_id"],
            u["site_id"],
        )
    )

    # Greedy allocation with dynamic (-rem_cap, cap_id) tie-breaking.
    allocated_units: list[dict[str, Any]] = []
    for order_idx, unit in enumerate(units, start=1):
        task = unit["task"]
        sid = unit["site_id"]
        demand = parse_nonneg_decimal_str(task["hours_per_week"])
        remaining_demand = demand
        assignments: list[dict[str, Any]] = []
        automated_dec = Decimal(0)
        crew_dec = Decimal(0)

        # Phase A: eligible automation capabilities with remaining capacity > 0.
        auto_cands = [cid for cid in unit["eligible_auto"] if rem_cap[(cid, sid)] > 0]
        auto_cands.sort(key=lambda cid: (-rem_cap[(cid, sid)], cid))
        for cid in auto_cands:
            if remaining_demand <= 0:
                break
            avail = rem_cap[(cid, sid)]
            if avail <= 0:
                continue
            take = min(remaining_demand, avail)
            rem_cap[(cid, sid)] -= take
            remaining_demand -= take
            automated_dec += take
            assignments.append({
                "capability_id": cid,
                "performer_class": cap_by_id[cid][1]["performer_class"],
                "hours_dec": take,
            })

        # Phase B: eligible crew capabilities on site with remaining capacity > 0.
        if remaining_demand > 0:
            crew_cands = [
                cap["capability_id"]
                for _, cap in cap_records
                if _is_crew_eligible(cap, task, sid, safety_rank)
                and rem_cap[(cap["capability_id"], sid)] > 0
            ]
            crew_cands.sort(key=lambda cid: (-rem_cap[(cid, sid)], cid))
            for cid in crew_cands:
                if remaining_demand <= 0:
                    break
                avail = rem_cap[(cid, sid)]
                if avail <= 0:
                    continue
                take = min(remaining_demand, avail)
                rem_cap[(cid, sid)] -= take
                remaining_demand -= take
                crew_dec += take
                assignments.append({
                    "capability_id": cid,
                    "performer_class": "crew",
                    "hours_dec": take,
                })

        unallocated_dec = remaining_demand
        assigned_sum = sum((a["hours_dec"] for a in assignments), Decimal(0))
        if assigned_sum + unallocated_dec != demand or automated_dec + crew_dec != assigned_sum:
            raise OperationsError(
                f"conservation violation on ({task['task_id']}, {sid}): "
                f"demand={demand}, assigned={assigned_sum}, unallocated={unallocated_dec}"
            )

        allocated_units.append({
            "processing_order": order_idx,
            "site_id": sid,
            "task_id": task["task_id"],
            "repo": unit["repo"],
            "zone_id": task["zone_id"],
            "title": task["title"],
            "safety_class": task["safety_class"],
            "required_skills": list(task["required_skills"]),
            "longevity_hallmarks": list(task["longevity_hallmarks"]),
            "eligible_automation_capability_ids": list(unit["eligible_auto"]),
            "demand_dec": demand,
            "automated_dec": automated_dec,
            "crew_dec": crew_dec,
            "unallocated_dec": unallocated_dec,
            "assignments": assignments,
        })

    # Canonical output ordering for task_assignments: (site_id, task_id).
    allocated_units.sort(key=lambda u: (u["site_id"], u["task_id"]))

    # Per-site summaries (all 9 sites in scenario["sites"] order).
    site_summaries: list[dict[str, Any]] = []
    site_metrics_dec: dict[str, dict[str, Any]] = {}
    site_class_totals_dec: dict[str, dict[str, Decimal]] = {}
    grand_demand = Decimal(0)
    grand_automated = Decimal(0)
    grand_crew = Decimal(0)
    grand_unallocated = Decimal(0)
    grand_by_class: dict[str, Decimal] = {pc: Decimal(0) for pc in performer_classes}

    s2_rank = safety_rank[S2_SAFETY_CLASS]
    grand_lon_demand = Decimal(0)
    grand_lon_auto = Decimal(0)
    grand_lon_crew = Decimal(0)
    grand_lon_unalloc = Decimal(0)
    grand_lon_s2_crew = Decimal(0)

    for sid in site_order:
        s_units = [u for u in allocated_units if u["site_id"] == sid]
        by_class: dict[str, Decimal] = {pc: Decimal(0) for pc in performer_classes}
        total_demand = Decimal(0)
        automated_h = Decimal(0)
        crew_h = Decimal(0)
        unalloc_h = Decimal(0)
        lon_demand = Decimal(0)
        lon_auto = Decimal(0)
        lon_crew = Decimal(0)
        lon_unalloc = Decimal(0)
        lon_s2_crew = Decimal(0)

        for u in s_units:
            total_demand += u["demand_dec"]
            automated_h += u["automated_dec"]
            crew_h += u["crew_dec"]
            unalloc_h += u["unallocated_dec"]
            for a in u["assignments"]:
                by_class[a["performer_class"]] += a["hours_dec"]
            if u["longevity_hallmarks"]:
                lon_demand += u["demand_dec"]
                lon_auto += u["automated_dec"]
                lon_crew += u["crew_dec"]
                lon_unalloc += u["unallocated_dec"]
                if safety_rank[u["safety_class"]] <= s2_rank:
                    lon_s2_crew += u["crew_dec"]

        class_sum = sum(by_class.values(), Decimal(0))
        if automated_h + crew_h + unalloc_h != total_demand or class_sum + unalloc_h != total_demand:
            raise OperationsError(f"site conservation violation on {sid!r}")
        if lon_auto + lon_crew + lon_unalloc != lon_demand:
            raise OperationsError(f"site longevity conservation violation on {sid!r}")

        hum_cap_h = sum(
            (
                initial_hours_by_cap[cap["capability_id"]]
                for _, cap in cap_records
                if cap["performer_class"] == "humanoid" and sid in cap["site_ids"]
            ),
            Decimal(0),
        )
        hum_rem_h = sum(
            (
                rem_cap[(cap["capability_id"], sid)]
                for _, cap in cap_records
                if cap["performer_class"] == "humanoid" and sid in cap["site_ids"]
            ),
            Decimal(0),
        )
        if by_class["humanoid"] + hum_rem_h != hum_cap_h:
            raise OperationsError(f"humanoid capacity conservation violation on {sid!r}")

        site_class_totals_dec[sid] = by_class
        site_metrics_dec[sid] = {
            "demand_dec": total_demand,
            "automated_dec": automated_h,
            "crew_dec": crew_h,
            "unallocated_dec": unalloc_h,
            "humanoid_capacity_dec": hum_cap_h,
            "humanoid_allocated_dec": by_class["humanoid"],
            "humanoid_remaining_dec": hum_rem_h,
            "lon_demand_dec": lon_demand,
            "lon_automated_dec": lon_auto,
            "lon_crew_dec": lon_crew,
            "lon_unallocated_dec": lon_unalloc,
            "lon_s2_crew_dec": lon_s2_crew,
        }

        grand_demand += total_demand
        grand_automated += automated_h
        grand_crew += crew_h
        grand_unallocated += unalloc_h
        grand_lon_demand += lon_demand
        grand_lon_auto += lon_auto
        grand_lon_crew += lon_crew
        grand_lon_unalloc += lon_unalloc
        grand_lon_s2_crew += lon_s2_crew
        for pc in performer_classes:
            grand_by_class[pc] += by_class[pc]

        auto_fraction = fmt_decimal(automated_h / total_demand) if total_demand > 0 else "0"
        site_summaries.append({
            "site_id": sid,
            "title": site_meta[sid]["title"],
            "tier": site_meta[sid]["tier"],
            "task_unit_count": len(s_units),
            "total_demand_hours": fmt_decimal(total_demand),
            "hours_by_performer_class": {pc: fmt_decimal(by_class[pc]) for pc in performer_classes},
            "automated_hours": fmt_decimal(automated_h),
            "crew_hours": fmt_decimal(crew_h),
            "unallocated_hours": fmt_decimal(unalloc_h),
            "automation_fraction": auto_fraction,
        })

    if grand_automated + grand_crew + grand_unallocated != grand_demand:
        raise OperationsError("global allocation conservation violation")
    if grand_lon_auto + grand_lon_crew + grand_lon_unalloc != grand_lon_demand:
        raise OperationsError("global unique longevity conservation violation")

    return {
        "safety_rank": safety_rank,
        "initial_hours_by_cap": initial_hours_by_cap,
        "rem_cap": rem_cap,
        "allocated_units": allocated_units,
        "site_summaries": site_summaries,
        "site_metrics_dec": site_metrics_dec,
        "site_class_totals_dec": site_class_totals_dec,
        "grand_demand": grand_demand,
        "grand_automated": grand_automated,
        "grand_crew": grand_crew,
        "grand_unallocated": grand_unallocated,
        "grand_by_class": grand_by_class,
        "grand_lon_demand": grand_lon_demand,
        "grand_lon_auto": grand_lon_auto,
        "grand_lon_crew": grand_lon_crew,
        "grand_lon_unalloc": grand_lon_unalloc,
        "grand_lon_s2_crew": grand_lon_s2_crew,
    }


def _build_counterfactual_inputs(
    cap_records: list[tuple[str, dict[str, Any]]],
    task_records: list[tuple[str, dict[str, Any]]],
    *,
    add_fleet_relief: bool,
) -> tuple[list[tuple[str, dict[str, Any]]], list[tuple[str, dict[str, Any]]], list[str]]:
    """Build in-memory counterfactual CAP-INC capability and task records."""
    new_caps: list[tuple[str, dict[str, Any]]] = []
    relief_applied_sites: set[str] = set()
    added_skills = set(CAP_INC_HARDWARE_SKILLS)

    # Sort copy traversal deterministically by capability_id when deciding which
    # active humanoid capability receives the +1 Pocket Pal unit per site.
    cap_items = [(repo, copy.deepcopy(cap)) for repo, cap in cap_records]
    for repo, cap in cap_items:
        if (
            cap["performer_class"] == "humanoid"
            and parse_nonneg_decimal_str(cap["hours_per_week"]) > 0
        ):
            site_ids = list(cap["site_ids"])
            if len(site_ids) == 1:
                sid = site_ids[0]
                if sid not in CAP_INC_EXCLUDED_SITES:
                    cap["skills"] = sorted(set(cap["skills"]) | added_skills)
                if add_fleet_relief and sid not in relief_applied_sites:
                    delta = FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0))
                    if delta > 0:
                        base_h = parse_nonneg_decimal_str(cap["hours_per_week"])
                        cap["hours_per_week"] = fmt_decimal(base_h + delta)
                    relief_applied_sites.add(sid)
                new_caps.append((repo, cap))
            else:
                # Split multi-site humanoid capabilities cleanly so site exclusions
                # and per-site fleet-relief deltas apply accurately.
                for sid in site_ids:
                    sub_cap = copy.deepcopy(cap)
                    sub_cap["capability_id"] = f"{cap['capability_id']}@{sid}"
                    sub_cap["site_ids"] = [sid]
                    if sid not in CAP_INC_EXCLUDED_SITES:
                        sub_cap["skills"] = sorted(set(sub_cap["skills"]) | added_skills)
                    if add_fleet_relief and sid not in relief_applied_sites:
                        delta = FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0))
                        if delta > 0:
                            base_h = parse_nonneg_decimal_str(sub_cap["hours_per_week"])
                            sub_cap["hours_per_week"] = fmt_decimal(base_h + delta)
                        relief_applied_sites.add(sid)
                    new_caps.append((repo, sub_cap))
        else:
            new_caps.append((repo, cap))

    new_tasks: list[tuple[str, dict[str, Any]]] = []
    triage_matched_ids: list[str] = []
    for repo, task in task_records:
        t_copy = copy.deepcopy(task)
        if t_copy["task_id"].startswith(CAP_INC_04_TRIAGE_PREFIX):
            t_copy["safety_class"] = S0_SAFETY_CLASS
            triage_matched_ids.append(t_copy["task_id"])
        new_tasks.append((repo, t_copy))

    return new_caps, new_tasks, sorted(triage_matched_ids)


def _format_counterfactual_scenario(
    scenario: dict[str, Any],
    scenario_name: str,
    description: str,
    core: dict[str, Any],
    baseline_core: dict[str, Any],
) -> dict[str, Any]:
    """Serialize one counterfactual CAP-INC allocation run vs ``baseline_core``."""
    performer_classes = list(scenario["performer_classes"])
    site_order = [site["site_id"] for site in scenario["sites"]]
    site_meta = {site["site_id"]: site for site in scenario["sites"]}

    tot_hum_cap = sum(
        (core["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order),
        Decimal(0),
    )
    tot_hum_alloc = core["grand_by_class"]["humanoid"]
    tot_hum_rem = sum(
        (core["site_metrics_dec"][sid]["humanoid_remaining_dec"] for sid in site_order),
        Decimal(0),
    )
    if tot_hum_alloc + tot_hum_rem != tot_hum_cap:
        raise OperationsError(f"portfolio humanoid capacity mismatch in {scenario_name!r}")

    grand_demand = core["grand_demand"]
    grand_auto = core["grand_automated"]
    grand_crew = core["grand_crew"]
    grand_unalloc = core["grand_unallocated"]
    crew_freed = baseline_core["grand_crew"] - grand_crew

    lon_demand = core["grand_lon_demand"]
    lon_auto = core["grand_lon_auto"]
    lon_crew = core["grand_lon_crew"]
    lon_unalloc = core["grand_lon_unalloc"]
    lon_s2_crew = core["grand_lon_s2_crew"]
    lon_auto_frac = fmt_decimal(lon_auto / lon_demand) if lon_demand > 0 else "0"
    lon_crew_freed = baseline_core["grand_lon_crew"] - lon_crew

    site_rows: list[dict[str, Any]] = []
    for sid in site_order:
        m = core["site_metrics_dec"][sid]
        bm = baseline_core["site_metrics_dec"][sid]
        d = m["demand_dec"]
        a = m["automated_dec"]
        c = m["crew_dec"]
        u = m["unallocated_dec"]
        hc = m["humanoid_capacity_dec"]
        ha = m["humanoid_allocated_dec"]
        hr = m["humanoid_remaining_dec"]
        ld = m["lon_demand_dec"]
        la = m["lon_automated_dec"]
        lc = m["lon_crew_dec"]
        site_rows.append({
            "site_id": sid,
            "tier": site_meta[sid]["tier"],
            "total_demand_hours": fmt_decimal(d),
            "automated_hours": fmt_decimal(a),
            "crew_hours": fmt_decimal(c),
            "unallocated_hours": fmt_decimal(u),
            "automation_fraction": fmt_decimal(a / d) if d > 0 else "0",
            "humanoid_capacity_hours": fmt_decimal(hc),
            "humanoid_allocated_hours": fmt_decimal(ha),
            "humanoid_remaining_hours": fmt_decimal(hr),
            "humanoid_saturated": hc > 0 and hr == 0,
            "crew_hours_freed_vs_baseline": fmt_decimal(bm["crew_dec"] - c),
            "unique_longevity_demand_hours": fmt_decimal(ld),
            "unique_longevity_automated_hours": fmt_decimal(la),
            "unique_longevity_crew_hours": fmt_decimal(lc),
            "unique_longevity_automation_fraction": fmt_decimal(la / ld) if ld > 0 else "0",
        })

    return {
        "scenario_name": scenario_name,
        "description": description,
        "portfolio": {
            "total_demand_hours": fmt_decimal(grand_demand),
            "automated_hours": fmt_decimal(grand_auto),
            "crew_hours": fmt_decimal(grand_crew),
            "unallocated_hours": fmt_decimal(grand_unalloc),
            "automation_fraction": fmt_decimal(grand_auto / grand_demand) if grand_demand > 0 else "0",
            "humanoid_capacity_hours": fmt_decimal(tot_hum_cap),
            "humanoid_allocated_hours": fmt_decimal(tot_hum_alloc),
            "humanoid_remaining_hours": fmt_decimal(tot_hum_rem),
            "crew_hours_freed_vs_baseline": fmt_decimal(crew_freed),
            "unique_longevity_demand_hours": fmt_decimal(lon_demand),
            "unique_longevity_automated_hours": fmt_decimal(lon_auto),
            "unique_longevity_crew_hours": fmt_decimal(lon_crew),
            "unique_longevity_unallocated_hours": fmt_decimal(lon_unalloc),
            "unique_longevity_s2_or_lower_crew_hours": fmt_decimal(lon_s2_crew),
            "unique_longevity_automation_fraction": lon_auto_frac,
            "unique_longevity_crew_hours_freed_vs_baseline": fmt_decimal(lon_crew_freed),
            "hours_by_performer_class": {
                pc: fmt_decimal(core["grand_by_class"][pc]) for pc in performer_classes
            },
        },
        "sites": site_rows,
    }


def allocate_operations(
    scenario: dict[str, Any],
    scenario_sha256: str,
    contributions: list[dict[str, Any]],
    base_balance: dict[str, Any],
    base_balance_sha256: str,
    base_balance_bytes: int,
) -> dict[str, Any]:
    """Run the deterministic settlement-004 weekly operations, longevity & counterfactual engine."""
    performer_classes = list(scenario["performer_classes"])
    site_order = [site["site_id"] for site in scenario["sites"]]
    site_meta = {site["site_id"]: site for site in scenario["sites"]}
    evidence_depth_grades = list(scenario["evidence_depth_grades"])
    depth_rank: dict[str, int] = {grade: idx for idx, grade in enumerate(evidence_depth_grades)}

    # Collect capabilities, tasks, and longevity links across all validated contributions.
    cap_records: list[tuple[str, dict[str, Any]]] = []
    task_records: list[tuple[str, dict[str, Any]]] = []
    link_records: list[tuple[str, dict[str, Any]]] = []
    for entry in contributions:
        repo = entry["repo"]
        data = entry["data"]
        for cap in data["capabilities"]:
            cap_records.append((repo, cap))
        for task in data["tasks"]:
            task_records.append((repo, task))
        for link in data["longevity_links"]:
            link_records.append((repo, link))

    # Step 1: Primary baseline_r0 allocation.
    baseline_core = _run_core_allocation(scenario, cap_records, task_records)
    safety_rank = baseline_core["safety_rank"]
    s2_rank = safety_rank[S2_SAFETY_CLASS]
    initial_hours_by_cap = baseline_core["initial_hours_by_cap"]
    rem_cap = baseline_core["rem_cap"]
    allocated_units = baseline_core["allocated_units"]
    site_summaries = baseline_core["site_summaries"]
    site_class_totals_dec = baseline_core["site_class_totals_dec"]
    grand_demand = baseline_core["grand_demand"]
    grand_automated = baseline_core["grand_automated"]
    grand_crew = baseline_core["grand_crew"]
    grand_unallocated = baseline_core["grand_unallocated"]
    grand_by_class = baseline_core["grand_by_class"]

    # Step 2: Humanoid skill gaps (safety_rank <= safety_rank["S2_human_in_loop"]).
    active_humanoid_skills_by_site: dict[str, set[str]] = {sid: set() for sid in site_order}
    for _, cap in cap_records:
        if cap["performer_class"] == "humanoid" and initial_hours_by_cap[cap["capability_id"]] > 0:
            for sid in cap["site_ids"]:
                active_humanoid_skills_by_site[sid].update(cap["skills"])

    gap_accum: dict[str, dict[str, Any]] = {}
    unique_s2_and_below_cu = Decimal(0)
    for u in allocated_units:
        cu = u["crew_dec"] + u["unallocated_dec"]
        if safety_rank[u["safety_class"]] <= s2_rank and cu > 0:
            unique_s2_and_below_cu += cu
            missing = sorted(set(u["required_skills"]) - active_humanoid_skills_by_site[u["site_id"]])
            has_longevity = bool(u["longevity_hallmarks"])
            for skill_id in missing:
                acc = gap_accum.setdefault(
                    skill_id,
                    {
                        "hours": Decimal(0),
                        "sites": set(),
                        "tasks": set(),
                        "longevity_tasks": set(),
                    },
                )
                acc["hours"] += cu
                acc["sites"].add(u["site_id"])
                acc["tasks"].add(u["task_id"])
                if has_longevity:
                    acc["longevity_tasks"].add(u["task_id"])

    ranked_gaps: list[dict[str, Any]] = []
    non_disjoint_gap_sum = Decimal(0)
    for rank, (skill_id, acc) in enumerate(
        sorted(gap_accum.items(), key=lambda kv: (-kv[1]["hours"], kv[0])), start=1
    ):
        sites_sorted = sorted(acc["sites"])
        tasks_sorted = sorted(acc["tasks"])
        longevity_sorted = sorted(acc["longevity_tasks"])
        non_disjoint_gap_sum += acc["hours"]
        ranked_gaps.append({
            "rank": rank,
            "skill_id": skill_id,
            "crew_and_unallocated_hours_per_week": fmt_decimal(acc["hours"]),
            "site_count": len(sites_sorted),
            "sites": sites_sorted,
            "task_count": len(tasks_sorted),
            "task_ids": tasks_sorted,
            "longevity_linked_task_count": len(longevity_sorted),
            "longevity_linked_task_ids": longevity_sorted,
        })

    # Step 3: settlement-002 baseline crosscheck (all 9 sites).
    crosscheck: list[dict[str, Any]] = []
    base_sites = base_balance["sites"]
    for sid in site_order:
        tier = site_meta[sid]["tier"]
        alloc_hum = site_class_totals_dec[sid]["humanoid"]
        alloc_crew = site_class_totals_dec[sid]["crew"]
        if tier in SETTLEMENT_002_TIERS:
            res = base_sites[sid]["resources"]
            robot_net_day = _parse_finite_number_decimal(
                res["robot_hours_per_day"]["net"], f"{sid}.robot_hours_per_day.net"
            )
            crew_net_day = _parse_finite_number_decimal(
                res["crew_hours_per_day"]["net"], f"{sid}.crew_hours_per_day.net"
            )
            baseline_robot_wk = robot_net_day * Decimal(7)
            baseline_crew_wk = crew_net_day * Decimal(7)
            hum_exceeds = alloc_hum > baseline_robot_wk
            crew_exceeds = alloc_crew > baseline_crew_wk
            status = (
                "exceeds_settlement_002_surplus"
                if (hum_exceeds or crew_exceeds)
                else "within_settlement_002_surplus"
            )
            crosscheck.append({
                "site_id": sid,
                "tier": tier,
                "status": status,
                "baseline_robot_surplus_hours_per_week": fmt_decimal(baseline_robot_wk),
                "allocated_humanoid_hours_per_week": fmt_decimal(alloc_hum),
                "humanoid_exceeds_settlement_002_surplus": hum_exceeds,
                "baseline_crew_surplus_hours_per_week": fmt_decimal(baseline_crew_wk),
                "allocated_crew_hours_per_week": fmt_decimal(alloc_crew),
                "crew_exceeds_settlement_002_surplus": crew_exceeds,
            })
        else:
            crosscheck.append({
                "site_id": sid,
                "tier": tier,
                "status": "no_baseline",
                "baseline_robot_surplus_hours_per_week": None,
                "allocated_humanoid_hours_per_week": fmt_decimal(alloc_hum),
                "humanoid_exceeds_settlement_002_surplus": None,
                "baseline_crew_surplus_hours_per_week": None,
                "allocated_crew_hours_per_week": fmt_decimal(alloc_crew),
                "crew_exceeds_settlement_002_surplus": None,
            })

    # Step 4: Longevity coverage & evidence-depth matrix across all 12 hallmarks.
    hallmark_rows: list[dict[str, Any]] = []
    uncovered_hallmarks: list[str] = []
    research_uncovered_hallmarks: list[str] = []
    thin_evidence_hallmarks: list[str] = []
    e4_claimed_hallmarks: list[str] = []

    for hallmark in scenario["hallmarks"]:
        repos_set: set[str] = set()
        non_ed_repos_set: set[str] = set()
        approaches_set: set[str] = set()
        evidence_set: set[str] = set()
        evidence_depths_set: set[str] = set()
        non_ed_depths: list[str] = []
        depth_counts: dict[str, int] = {grade: 0 for grade in evidence_depth_grades}
        link_ids_set: set[str] = set()

        for repo, link in link_records:
            if hallmark in link["hallmarks"]:
                depth = link["evidence_depth"]
                repos_set.add(repo)
                approaches_set.add(link["approach"])
                evidence_set.add(link["evidence_level"])
                evidence_depths_set.add(depth)
                depth_counts[depth] += 1
                link_ids_set.add(link["link_id"])
                if link["approach"] != "education_training" and depth != CURRICULUM_ONLY_DEPTH:
                    non_ed_repos_set.add(repo)
                if depth != CURRICULUM_ONLY_DEPTH:
                    non_ed_depths.append(depth)

        highest_depth = (
            min(evidence_depths_set, key=lambda g: depth_rank[g])
            if evidence_depths_set
            else None
        )
        highest_research_depth = (
            min(non_ed_depths, key=lambda g: depth_rank[g])
            if non_ed_depths
            else None
        )
        non_ed_link_count = len(non_ed_depths)

        thin_reasons: list[str] = []
        if highest_research_depth is None:
            thin_reasons.append("no non-curriculum research link")
        elif highest_research_depth in THIN_RESEARCH_EVIDENCE_DEPTHS:
            thin_reasons.append(
                f"highest_research_evidence_depth={highest_research_depth} (< E2_target_engagement)"
            )
        if non_ed_link_count <= THIN_NON_EDUCATIONAL_LINK_THRESHOLD:
            thin_reasons.append(
                f"non_educational_link_count={non_ed_link_count} (<= {THIN_NON_EDUCATIONAL_LINK_THRESHOLD})"
            )
        thin_flag = bool(thin_reasons)
        thin_reason = "; ".join(thin_reasons) if thin_reasons else "none"

        linked_tasks_set: set[str] = set()
        lab_h = Decimal(0)
        auto_h = Decimal(0)
        crew_h = Decimal(0)
        unalloc_h = Decimal(0)
        for u in allocated_units:
            if hallmark in u["longevity_hallmarks"]:
                linked_tasks_set.add(u["task_id"])
                lab_h += u["demand_dec"]
                auto_h += u["automated_dec"]
                crew_h += u["crew_dec"]
                unalloc_h += u["unallocated_dec"]

        if auto_h + crew_h + unalloc_h != lab_h:
            raise OperationsError(f"longevity hallmark conservation violation on {hallmark!r}")

        covered = bool(link_ids_set)
        research_covered = bool(non_ed_repos_set)
        if not covered:
            uncovered_hallmarks.append(hallmark)
        if not research_covered:
            research_uncovered_hallmarks.append(hallmark)
        if thin_flag:
            thin_evidence_hallmarks.append(hallmark)
        if depth_counts.get(E4_EVIDENCE_DEPTH, 0) > 0:
            e4_claimed_hallmarks.append(hallmark)

        hallmark_rows.append({
            "hallmark": hallmark,
            "covered": covered,
            "research_covered": research_covered,
            "repos": sorted(repos_set),
            "non_educational_repos": sorted(non_ed_repos_set),
            "approaches": sorted(approaches_set),
            "evidence_levels": sorted(evidence_set),
            "evidence_depths": sorted(evidence_depths_set),
            "highest_evidence_depth": highest_depth,
            "highest_research_evidence_depth": highest_research_depth,
            "evidence_depth_counts": depth_counts,
            "non_educational_link_count": non_ed_link_count,
            "thin_evidence_flag": thin_flag,
            "thin_evidence_reason": thin_reason,
            "link_ids": sorted(link_ids_set),
            "linked_task_ids": sorted(linked_tasks_set),
            "lab_hours_per_week": fmt_decimal(lab_h),
            "automated_hours_per_week": fmt_decimal(auto_h),
            "crew_hours_per_week": fmt_decimal(crew_h),
            "unallocated_hours_per_week": fmt_decimal(unalloc_h),
        })

    # Step 5: Counterfactual CAP-INC simulation (3 scenarios in memory).
    same_fleet_caps, same_fleet_tasks, triage_ids = _build_counterfactual_inputs(
        cap_records, task_records, add_fleet_relief=False
    )
    same_fleet_core = _run_core_allocation(scenario, same_fleet_caps, same_fleet_tasks)

    relief_caps, relief_tasks, _ = _build_counterfactual_inputs(
        cap_records, task_records, add_fleet_relief=True
    )
    relief_core = _run_core_allocation(scenario, relief_caps, relief_tasks)

    counterfactual_scenarios = [
        _format_counterfactual_scenario(
            scenario,
            "baseline_r0",
            "Unmodified 20-repo settlement-004 R0 baseline contributions.",
            baseline_core,
            baseline_core,
        ),
        _format_counterfactual_scenario(
            scenario,
            "post_cap_inc_same_fleet",
            "Counterfactual CAP-INC-01..06 unlocks (5 humanoid hardware gap skills excl. satellite-platform + CAP-INC-04 S0 software triage split) on baseline humanoid hour pools (exposes capacity saturation).",
            same_fleet_core,
            baseline_core,
        ),
        _format_counterfactual_scenario(
            scenario,
            "post_cap_inc_with_fleet_relief",
            "Counterfactual CAP-INC-01..06 unlocks plus +1 Pocket Pal unit (+42 h/wk gravity/terrestrial sites, +21 h/wk microgravity orbital-station and deep-space-ship, 0 on satellite-platform).",
            relief_core,
            baseline_core,
        ),
    ]

    counterfactual_block = {
        "counterfactual_simulation_only": True,
        "readiness": "R0",
        "physical_operation_authorized": False,
        "sterile_fluid_path": False,
        "gates_status": "BG-001..015 UNRESOLVED",
        "methodology_note": COUNTERFACTUAL_CAP_INC_METHODOLOGY,
        "cap_inc_hardware_skills_added": list(CAP_INC_HARDWARE_SKILLS),
        "cap_inc_excluded_sites": sorted(CAP_INC_EXCLUDED_SITES),
        "cap_inc_04_triage_task_prefix": CAP_INC_04_TRIAGE_PREFIX,
        "cap_inc_04_triage_task_ids": triage_ids,
        "fleet_relief_hours_per_week_by_site": {
            sid: fmt_decimal(FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0)))
            for sid in site_order
        },
        "scenarios": counterfactual_scenarios,
    }

    # Per-(site, capability) utilization audit trail.
    capability_utilization: list[dict[str, Any]] = []
    for repo, cap in cap_records:
        cid = cap["capability_id"]
        init_h = initial_hours_by_cap[cid]
        for sid in cap["site_ids"]:
            rem_h = rem_cap[(cid, sid)]
            used_h = init_h - rem_h
            capability_utilization.append({
                "site_id": sid,
                "capability_id": cid,
                "repo": repo,
                "performer_class": cap["performer_class"],
                "readiness": cap["readiness"],
                "max_safety_class": cap["max_safety_class"],
                "initial_hours_per_week": fmt_decimal(init_h),
                "allocated_hours_per_week": fmt_decimal(used_h),
                "remaining_hours_per_week": fmt_decimal(rem_h),
            })
    capability_utilization.sort(key=lambda r: (r["site_id"], r["capability_id"]))

    # Serialize task_assignments cleanly with formatted decimals.
    serialized_tasks: list[dict[str, Any]] = [
        {
            "processing_order": u["processing_order"],
            "site_id": u["site_id"],
            "task_id": u["task_id"],
            "repo": u["repo"],
            "zone_id": u["zone_id"],
            "title": u["title"],
            "safety_class": u["safety_class"],
            "required_skills": u["required_skills"],
            "longevity_hallmarks": u["longevity_hallmarks"],
            "eligible_automation_capability_ids": u["eligible_automation_capability_ids"],
            "demand_hours": fmt_decimal(u["demand_dec"]),
            "automated_hours": fmt_decimal(u["automated_dec"]),
            "crew_hours": fmt_decimal(u["crew_dec"]),
            "unallocated_hours": fmt_decimal(u["unallocated_dec"]),
            "assignments": [
                {
                    "capability_id": a["capability_id"],
                    "performer_class": a["performer_class"],
                    "hours": fmt_decimal(a["hours_dec"]),
                }
                for a in u["assignments"]
            ],
        }
        for u in allocated_units
    ]

    contribution_gates = sorted({
        g
        for entry in contributions
        for g in entry["data"]["gates"]
    })
    all_gates = sorted(set(STANDING_GATES) | set(contribution_gates))

    return {
        "schema": ALLOCATION_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "horizon": scenario["horizon"],
        "base_scenario": dict(scenario["base_scenario"]),
        "base_balance": {
            "schema": base_balance.get("schema"),
            "scenario_id": base_balance.get("scenario_id"),
            "sha256": base_balance_sha256,
            "bytes": base_balance_bytes,
        },
        "disclaimer": ALLOCATION_DISCLAIMER,
        "sustainability": "not_assessed",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "standing_gates": list(STANDING_GATES),
        "gates": all_gates,
        "contribution_count": len(contributions),
        "contributions": [
            {
                "repo": entry["repo"],
                "zone_id": entry["zone_id"],
                "filename": entry["filename"],
                "bytes": entry["bytes"],
                "sha256": entry["sha256"],
                "task_count": len(entry["data"]["tasks"]),
                "capability_count": len(entry["data"]["capabilities"]),
                "longevity_link_count": len(entry["data"]["longevity_links"]),
            }
            for entry in contributions
        ],
        "totals": {
            "site_count": len(site_order),
            "task_definition_count": len(task_records),
            "task_unit_count": len(allocated_units),
            "capability_count": len(cap_records),
            "longevity_link_count": len(link_records),
            "total_demand_hours": fmt_decimal(grand_demand),
            "automated_hours": fmt_decimal(grand_automated),
            "crew_hours": fmt_decimal(grand_crew),
            "unallocated_hours": fmt_decimal(grand_unallocated),
            "automation_fraction": (
                fmt_decimal(grand_automated / grand_demand) if grand_demand > 0 else "0"
            ),
            "hours_by_performer_class": {
                pc: fmt_decimal(grand_by_class[pc]) for pc in performer_classes
            },
        },
        "site_summaries": site_summaries,
        "capability_utilization": capability_utilization,
        "task_assignments": serialized_tasks,
        "humanoid_skill_gaps": {
            "methodology_note": HUMANOID_SKILL_GAPS_METHODOLOGY,
            "unique_s2_and_below_crew_and_unallocated_hours_per_week": fmt_decimal(
                unique_s2_and_below_cu
            ),
            "non_disjoint_gap_sum_hours_per_week": fmt_decimal(non_disjoint_gap_sum),
            "ranked_gaps": ranked_gaps,
        },
        "settlement_002_crosscheck": crosscheck,
        "longevity_coverage": {
            "hallmarks_citation": scenario["hallmarks_citation"],
            "evidence_depth_grades": evidence_depth_grades,
            "methodology_note": LONGEVITY_COVERAGE_METHODOLOGY,
            "covered_hallmark_count": len(scenario["hallmarks"]) - len(uncovered_hallmarks),
            "research_covered_hallmark_count": (
                len(scenario["hallmarks"]) - len(research_uncovered_hallmarks)
            ),
            "thin_evidence_hallmark_count": len(thin_evidence_hallmarks),
            "uncovered_hallmarks": uncovered_hallmarks,
            "research_uncovered_hallmarks": research_uncovered_hallmarks,
            "thin_evidence_hallmarks": thin_evidence_hallmarks,
            "e4_claimed_hallmarks": e4_claimed_hallmarks,
            "unique_longevity_task_hours_per_week": fmt_decimal(baseline_core["grand_lon_demand"]),
            "unique_longevity_automated_hours_per_week": fmt_decimal(baseline_core["grand_lon_auto"]),
            "unique_longevity_crew_hours_per_week": fmt_decimal(baseline_core["grand_lon_crew"]),
            "unique_longevity_unallocated_hours_per_week": fmt_decimal(
                baseline_core["grand_lon_unalloc"]
            ),
            "unique_longevity_s2_or_lower_crew_hours_per_week": fmt_decimal(
                baseline_core["grand_lon_s2_crew"]
            ),
            "hallmarks": hallmark_rows,
        },
        "counterfactual_cap_inc_simulation": counterfactual_block,
    }


def _csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def render_task_assignments_csv(report: dict[str, Any]) -> bytes:
    """Render ``task-assignments.csv`` (LF, sorted by site_id, task_id)."""
    headers = [
        "site_id",
        "task_id",
        "repo",
        "zone_id",
        "safety_class",
        "required_skills",
        "longevity_hallmarks",
        "demand_hours",
        "automated_hours",
        "crew_hours",
        "unallocated_hours",
        "assigned_capabilities",
        "assigned_performer_classes",
    ]
    rows: list[list[Any]] = []
    for item in report["task_assignments"]:
        assigns = item["assignments"]
        rows.append([
            item["site_id"],
            item["task_id"],
            item["repo"],
            item["zone_id"],
            item["safety_class"],
            ";".join(item["required_skills"]),
            ";".join(item["longevity_hallmarks"]),
            item["demand_hours"],
            item["automated_hours"],
            item["crew_hours"],
            item["unallocated_hours"],
            ";".join(f"{a['capability_id']}={a['hours']}" for a in assigns),
            ";".join(sorted({a["performer_class"] for a in assigns})),
        ])
    return _csv_bytes(headers, rows)


def render_site_summary_csv(report: dict[str, Any]) -> bytes:
    """Render ``site-summary.csv`` (LF, ordered by scenario['sites'])."""
    crosscheck_by_site = {c["site_id"]: c for c in report["settlement_002_crosscheck"]}
    headers = [
        "site_id",
        "tier",
        "task_unit_count",
        "total_demand_hours",
        "automated_hours",
        "crew_hours",
        "unallocated_hours",
        "automation_fraction",
        "crew_class_hours",
        "humanoid_hours",
        "drone_hours",
        "construction_equipment_hours",
        "fabrication_bay_hours",
        "software_agent_hours",
        "settlement_002_crosscheck_status",
    ]
    rows: list[list[Any]] = []
    for s in report["site_summaries"]:
        by_cls = s["hours_by_performer_class"]
        rows.append([
            s["site_id"],
            s["tier"],
            s["task_unit_count"],
            s["total_demand_hours"],
            s["automated_hours"],
            s["crew_hours"],
            s["unallocated_hours"],
            s["automation_fraction"],
            by_cls["crew"],
            by_cls["humanoid"],
            by_cls["drone"],
            by_cls["construction_equipment"],
            by_cls["fabrication_bay"],
            by_cls["software_agent"],
            crosscheck_by_site[s["site_id"]]["status"],
        ])
    return _csv_bytes(headers, rows)


def render_humanoid_gaps_csv(report: dict[str, Any]) -> bytes:
    """Render ``humanoid-gaps.csv`` (LF, ranked)."""
    headers = [
        "rank",
        "skill_id",
        "crew_and_unallocated_hours_per_week",
        "site_count",
        "sites",
        "task_count",
        "task_ids",
        "longevity_linked_task_count",
        "longevity_linked_task_ids",
    ]
    rows = [
        [
            g["rank"],
            g["skill_id"],
            g["crew_and_unallocated_hours_per_week"],
            g["site_count"],
            ";".join(g["sites"]),
            g["task_count"],
            ";".join(g["task_ids"]),
            g["longevity_linked_task_count"],
            ";".join(g["longevity_linked_task_ids"]),
        ]
        for g in report["humanoid_skill_gaps"]["ranked_gaps"]
    ]
    return _csv_bytes(headers, rows)


def render_longevity_coverage_csv(report: dict[str, Any]) -> bytes:
    """Render ``longevity-coverage.csv`` (LF, ordered by scenario['hallmarks'])."""
    grades = report["longevity_coverage"]["evidence_depth_grades"]
    headers = [
        "hallmark",
        "covered",
        "research_covered",
        "repo_count",
        "repos",
        "non_educational_repo_count",
        "non_educational_repos",
        "approaches",
        "evidence_levels",
        "evidence_depths",
        "highest_evidence_depth",
        "highest_research_evidence_depth",
        "non_educational_link_count",
        *[f"depth_count_{g}" for g in grades],
        "thin_evidence_flag",
        "thin_evidence_reason",
        "link_count",
        "link_ids",
        "linked_task_count",
        "linked_task_ids",
        "lab_hours_per_week",
        "automated_hours_per_week",
        "crew_hours_per_week",
        "unallocated_hours_per_week",
    ]
    rows = [
        [
            h["hallmark"],
            "true" if h["covered"] else "false",
            "true" if h["research_covered"] else "false",
            len(h["repos"]),
            ";".join(h["repos"]),
            len(h["non_educational_repos"]),
            ";".join(h["non_educational_repos"]),
            ";".join(h["approaches"]),
            ";".join(h["evidence_levels"]),
            ";".join(h["evidence_depths"]),
            h["highest_evidence_depth"] or "",
            h["highest_research_evidence_depth"] or "",
            h["non_educational_link_count"],
            *[h["evidence_depth_counts"][g] for g in grades],
            "true" if h["thin_evidence_flag"] else "false",
            h["thin_evidence_reason"],
            len(h["link_ids"]),
            ";".join(h["link_ids"]),
            len(h["linked_task_ids"]),
            ";".join(h["linked_task_ids"]),
            h["lab_hours_per_week"],
            h["automated_hours_per_week"],
            h["crew_hours_per_week"],
            h["unallocated_hours_per_week"],
        ]
        for h in report["longevity_coverage"]["hallmarks"]
    ]
    return _csv_bytes(headers, rows)


def render_counterfactual_cap_inc_csv(report: dict[str, Any]) -> bytes:
    """Render ``counterfactual-cap-inc.csv`` (LF, 3 scenarios x (9 sites + PORTFOLIO_TOTAL))."""
    cf = report["counterfactual_cap_inc_simulation"]
    sim_only = "true" if cf["counterfactual_simulation_only"] else "false"
    readiness = cf["readiness"]
    phys_auth = "true" if cf["physical_operation_authorized"] else "false"
    sterile_path = "true" if cf["sterile_fluid_path"] else "false"
    gates_status = cf["gates_status"]

    headers = [
        "scenario_name",
        "site_id",
        "tier",
        "total_demand_hours",
        "automated_hours",
        "crew_hours",
        "unallocated_hours",
        "automation_fraction",
        "humanoid_capacity_hours",
        "humanoid_allocated_hours",
        "humanoid_remaining_hours",
        "humanoid_saturated",
        "crew_hours_freed_vs_baseline",
        "unique_longevity_demand_hours",
        "unique_longevity_automated_hours",
        "unique_longevity_crew_hours",
        "unique_longevity_automation_fraction",
        "counterfactual_simulation_only",
        "readiness",
        "physical_operation_authorized",
        "sterile_fluid_path",
        "gates_status",
    ]
    rows: list[list[Any]] = []
    for sc in cf["scenarios"]:
        name = sc["scenario_name"]
        for s in sc["sites"]:
            rows.append([
                name,
                s["site_id"],
                s["tier"],
                s["total_demand_hours"],
                s["automated_hours"],
                s["crew_hours"],
                s["unallocated_hours"],
                s["automation_fraction"],
                s["humanoid_capacity_hours"],
                s["humanoid_allocated_hours"],
                s["humanoid_remaining_hours"],
                "true" if s["humanoid_saturated"] else "false",
                s["crew_hours_freed_vs_baseline"],
                s["unique_longevity_demand_hours"],
                s["unique_longevity_automated_hours"],
                s["unique_longevity_crew_hours"],
                s["unique_longevity_automation_fraction"],
                sim_only,
                readiness,
                phys_auth,
                sterile_path,
                gates_status,
            ])
        p = sc["portfolio"]
        rows.append([
            name,
            "PORTFOLIO_TOTAL",
            "portfolio_total",
            p["total_demand_hours"],
            p["automated_hours"],
            p["crew_hours"],
            p["unallocated_hours"],
            p["automation_fraction"],
            p["humanoid_capacity_hours"],
            p["humanoid_allocated_hours"],
            p["humanoid_remaining_hours"],
            "n/a",
            p["crew_hours_freed_vs_baseline"],
            p["unique_longevity_demand_hours"],
            p["unique_longevity_automated_hours"],
            p["unique_longevity_crew_hours"],
            p["unique_longevity_automation_fraction"],
            sim_only,
            readiness,
            phys_auth,
            sterile_path,
            gates_status,
        ])
    return _csv_bytes(headers, rows)


def render_allocation_markdown(report: dict[str, Any]) -> bytes:
    """Render ``allocation.md`` with per-site, skill-gap, crosscheck, counterfactual, and longevity tables."""
    totals = report["totals"]
    crosscheck_by_site = {c["site_id"]: c for c in report["settlement_002_crosscheck"]}
    gaps_block = report["humanoid_skill_gaps"]
    longevity = report["longevity_coverage"]
    cf = report["counterfactual_cap_inc_simulation"]

    lines: list[str] = [
        f"# Settlement-004 Operations, Longevity & Counterfactual CAP-INC Allocation — `{report['scenario_id']}`",
        "",
        "> **AI-assisted personal hobby and learning prototype.** All weekly task hours,",
        "> performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,",
        "> `settlement-002` crosschecks, and longevity `evidence_depth` links are synthetic",
        "> and illustrative. `BG-001..015` remain **UNRESOLVED**, `sustainability` remains",
        "> **`not_assessed`**, `physical_flight_ready` remains **`false`**,",
        "> `habitability_assessed` remains **`false`**, `sterile_fluid_path` remains",
        "> **`false`**, and all hardware remains **R0 / simulation-only**",
        "> (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol,",
        "> therapeutic, habitation, life-support, agronomic, fabrication, or construction",
        "> readiness is claimed.",
        "",
        "## Scenario & Input Provenance",
        "",
        f"- **Schema:** `{report['schema']}`",
        f"- **Scenario ID:** `{report['scenario_id']}` (`horizon: {report['horizon']}`)",
        f"- **Scenario SHA-256:** `{report['scenario_sha256']}`",
        f"- **Base scenario (`{report['base_scenario']['scenario_id']}`) SHA-256:** `{report['base_scenario']['sha256']}` (allocation: `{report['base_scenario']['allocation_sha256']}`)",
        f"- **Base balance (`settlement-002`) SHA-256:** `{report['base_balance']['sha256']}`",
        f"- **Contributions validated:** {report['contribution_count']}",
        f"- **Sites:** {totals['site_count']} | **Task definitions:** {totals['task_definition_count']} | **Expanded `(task, site)` units:** {totals['task_unit_count']}",
        f"- **Capabilities:** {totals['capability_count']} | **Longevity links:** {totals['longevity_link_count']}",
        f"- **Total weekly demand:** `{totals['total_demand_hours']}` h/wk "
        f"(automated: `{totals['automated_hours']}` h/wk, crew: `{totals['crew_hours']}` h/wk, "
        f"unallocated: `{totals['unallocated_hours']}` h/wk, "
        f"automation fraction: `{totals['automation_fraction']}`)",
        f"- **Boundary flags:** `sustainability: {report['sustainability']}`, "
        f"`physical_flight_ready: false`, `habitability_assessed: false`",
        "",
        "## Per-Site Allocation Summary",
        "",
        "| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | Unallocated (h/wk) | Auto Fraction | `settlement-002` Crosscheck |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for s in report["site_summaries"]:
        st = crosscheck_by_site[s["site_id"]]["status"]
        lines.append(
            f"| `{s['site_id']}` | `{s['tier']}` | {s['task_unit_count']} | "
            f"{s['total_demand_hours']} | {s['automated_hours']} | {s['crew_hours']} | "
            f"{s['unallocated_hours']} | {s['automation_fraction']} | `{st}` |"
        )

    lines.extend([
        "",
        "### Weekly Hours by Performer Class",
        "",
        "| Site | `crew` | `humanoid` | `drone` | `construction_equipment` | `fabrication_bay` | `software_agent` |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for s in report["site_summaries"]:
        bc = s["hours_by_performer_class"]
        lines.append(
            f"| `{s['site_id']}` | {bc['crew']} | {bc['humanoid']} | {bc['drone']} | "
            f"{bc['construction_equipment']} | {bc['fabrication_bay']} | {bc['software_agent']} |"
        )
    tot_bc = totals["hours_by_performer_class"]
    lines.append(
        f"| **Total** | **{tot_bc['crew']}** | **{tot_bc['humanoid']}** | **{tot_bc['drone']}** | "
        f"**{tot_bc['construction_equipment']}** | **{tot_bc['fabrication_bay']}** | "
        f"**{tot_bc['software_agent']}** |"
    )

    lines.extend([
        "",
        "## Humanoid Skill Gaps (`<= S2_human_in_loop`)",
        "",
        f"> {gaps_block['methodology_note']}",
        "",
        f"- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** "
        f"`{gaps_block['unique_s2_and_below_crew_and_unallocated_hours_per_week']}` h/wk",
        f"- **Non-disjoint sum across ranked prerequisite skills:** "
        f"`{gaps_block['non_disjoint_gap_sum_hours_per_week']}` h/wk",
        "",
        "| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    if gaps_block["ranked_gaps"]:
        for g in gaps_block["ranked_gaps"]:
            lines.append(
                f"| {g['rank']} | `{g['skill_id']}` | {g['crew_and_unallocated_hours_per_week']} | "
                f"{g['site_count']} | {g['task_count']} | {g['longevity_linked_task_count']} |"
            )
    else:
        lines.append("| — | *(none)* | 0 | 0 | 0 | 0 |")

    lines.extend([
        "",
        "## `settlement-002` Baseline Crosscheck",
        "",
        "Compares allocated weekly `humanoid` and `crew` hours against `settlement-002` "
        "net weekly surpluses (`robot_hours_per_day.net × 7` and `crew_hours_per_day.net × 7` "
        "from `examples/settlement-002/balance/multisite-balance.json`).",
        "",
        "| Site | Tier | Baseline Robot Surplus (h/wk) | Allocated Humanoid (h/wk) | Humanoid Exceeds? | Baseline Crew Surplus (h/wk) | Allocated Crew (h/wk) | Crew Exceeds? | Status |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | --- | --- |",
    ])
    for c in report["settlement_002_crosscheck"]:
        b_rob = c["baseline_robot_surplus_hours_per_week"] if c["baseline_robot_surplus_hours_per_week"] is not None else "n/a"
        b_crw = c["baseline_crew_surplus_hours_per_week"] if c["baseline_crew_surplus_hours_per_week"] is not None else "n/a"
        h_ex = "n/a" if c["humanoid_exceeds_settlement_002_surplus"] is None else ("`true`" if c["humanoid_exceeds_settlement_002_surplus"] else "`false`")
        c_ex = "n/a" if c["crew_exceeds_settlement_002_surplus"] is None else ("`true`" if c["crew_exceeds_settlement_002_surplus"] else "`false`")
        lines.append(
            f"| `{c['site_id']}` | `{c['tier']}` | {b_rob} | {c['allocated_humanoid_hours_per_week']} | "
            f"{h_ex} | {b_crw} | {c['allocated_crew_hours_per_week']} | {c_ex} | `{c['status']}` |"
        )

    lines.extend([
        "",
        "## Counterfactual `CAP-INC` Simulation (Simulation-Only / R0)",
        "",
        f"> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness={cf['readiness']}`, "
        f"`physical_operation_authorized=false`, `sterile_fluid_path=false`, "
        f"`gates_status={cf['gates_status']}`.",
        f"> {cf['methodology_note']}",
        "",
        "### Portfolio Summary",
        "",
        "| Scenario | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | Auto Fraction | Humanoid Alloc / Cap (h/wk) | Crew Freed vs Baseline (h/wk) | Unique Longevity Auto Fraction |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for sc in cf["scenarios"]:
        p = sc["portfolio"]
        lines.append(
            f"| `{sc['scenario_name']}` | {p['total_demand_hours']} | {p['automated_hours']} | "
            f"{p['crew_hours']} | {p['automation_fraction']} | "
            f"{p['humanoid_allocated_hours']} / {p['humanoid_capacity_hours']} | "
            f"{p['crew_hours_freed_vs_baseline']} | {p['unique_longevity_automation_fraction']} |"
        )

    sc_by_name = {sc["scenario_name"]: sc for sc in cf["scenarios"]}
    s_base = {r["site_id"]: r for r in sc_by_name["baseline_r0"]["sites"]}
    s_same = {r["site_id"]: r for r in sc_by_name["post_cap_inc_same_fleet"]["sites"]}
    s_rel = {r["site_id"]: r for r in sc_by_name["post_cap_inc_with_fleet_relief"]["sites"]}
    lines.extend([
        "",
        "### Per-Site Counterfactual Comparison",
        "",
        "| Site | Demand (h/wk) | Baseline Auto Frac | Same-Fleet Auto Frac (Hum Alloc/Cap, Sat?) | Fleet-Relief Auto Frac (Hum Alloc/Cap, Sat?) | Crew Freed Same / Relief (h/wk) |",
        "| --- | ---: | ---: | --- | --- | ---: |",
    ])
    for s in report["site_summaries"]:
        sid = s["site_id"]
        rb, rs, rr = s_base[sid], s_same[sid], s_rel[sid]
        sat_s = "SAT" if rs["humanoid_saturated"] else "ok"
        sat_r = "SAT" if rr["humanoid_saturated"] else "ok"
        lines.append(
            f"| `{sid}` | {rb['total_demand_hours']} | {rb['automation_fraction']} | "
            f"{rs['automation_fraction']} (`{rs['humanoid_allocated_hours']}/{rs['humanoid_capacity_hours']}`, {sat_s}) | "
            f"{rr['automation_fraction']} (`{rr['humanoid_allocated_hours']}/{rr['humanoid_capacity_hours']}`, {sat_r}) | "
            f"{rs['crew_hours_freed_vs_baseline']} / {rr['crew_hours_freed_vs_baseline']} |"
        )

    uncov_str = ", ".join(f"`{h}`" for h in longevity["uncovered_hallmarks"]) or "none"
    res_uncov_str = ", ".join(f"`{h}`" for h in longevity["research_uncovered_hallmarks"]) or "none"
    thin_str = ", ".join(f"`{h}`" for h in longevity["thin_evidence_hallmarks"]) or "none"
    e4_str = ", ".join(f"`{h}`" for h in longevity["e4_claimed_hallmarks"]) or "none"
    lines.extend([
        "",
        "## Longevity Hallmarks Coverage & Evidence-Depth Matrix",
        "",
        f"- **Citation:** {longevity['hallmarks_citation']}",
        f"- **Covered hallmarks (any `longevity_link`):** {longevity['covered_hallmark_count']}/{len(longevity['hallmarks'])}",
        f"- **Research-covered hallmarks (non-educational):** {longevity['research_covered_hallmark_count']}/{len(longevity['hallmarks'])}",
        f"- **Uncovered hallmarks:** {uncov_str}",
        f"- **Research-uncovered hallmarks:** {res_uncov_str}",
        f"- **Thin-evidence hallmarks ({longevity['thin_evidence_hallmark_count']}/{len(longevity['hallmarks'])}):** {thin_str}",
        f"- **`E4_human_or_lifespan` claimed hallmarks:** {e4_str}",
        f"- **Unique longevity-linked task hours:** `{longevity['unique_longevity_task_hours_per_week']}` h/wk "
        f"(automated: `{longevity['unique_longevity_automated_hours_per_week']}` h/wk, "
        f"crew: `{longevity['unique_longevity_crew_hours_per_week']}` h/wk, "
        f"`<= S2` crew: `{longevity['unique_longevity_s2_or_lower_crew_hours_per_week']}` h/wk)",
        "",
        f"> {longevity['methodology_note']}",
        "",
        "| Hallmark | Research Covered | Non-Ed Links | Highest Depth | Highest Research Depth | Thin? | Thin Reason | Non-Ed Repos | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |",
        "| --- | --- | ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: |",
    ])
    for h in longevity["hallmarks"]:
        non_ed_col = ", ".join(f"`{r}`" for r in h["non_educational_repos"]) or "—"
        hi = f"`{h['highest_evidence_depth']}`" if h["highest_evidence_depth"] else "—"
        hi_r = f"`{h['highest_research_evidence_depth']}`" if h["highest_research_evidence_depth"] else "—"
        lines.append(
            f"| `{h['hallmark']}` | `{'true' if h['research_covered'] else 'false'}` | "
            f"{h['non_educational_link_count']} | {hi} | {hi_r} | "
            f"`{'true' if h['thin_evidence_flag'] else 'false'}` | {h['thin_evidence_reason']} | "
            f"{non_ed_col} | {h['lab_hours_per_week']} | "
            f"{h['automated_hours_per_week']} | {h['crew_hours_per_week']} |"
        )

    lines.extend([
        "",
        "## Standing Gates & Non-Readiness Boundaries",
        "",
    ])
    for gate in report["standing_gates"]:
        lines.append(f"- {gate}")
    lines.append(
        f"- Full deduplicated gate registry ({len(report['gates'])} entries across standing and "
        f"all {report['contribution_count']} contributing repositories) is preserved in `allocation.json`."
    )
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def render_allocation_bundle(report: dict[str, Any]) -> dict[str, bytes]:
    """Render all 7 deterministic allocation artifacts as UTF-8 LF byte blobs."""
    return {
        "allocation.json": canonical_json_bytes(report),
        "allocation.md": render_allocation_markdown(report),
        "task-assignments.csv": render_task_assignments_csv(report),
        "site-summary.csv": render_site_summary_csv(report),
        "humanoid-gaps.csv": render_humanoid_gaps_csv(report),
        "longevity-coverage.csv": render_longevity_coverage_csv(report),
        "counterfactual-cap-inc.csv": render_counterfactual_cap_inc_csv(report),
    }


def write_allocation_bundle(out_dir: Path, bundle: dict[str, bytes]) -> dict[str, tuple[int, str]]:
    """Write all 7 allocation artifacts into ``out_dir`` with symlink checks."""
    _check_safe_output_path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    digests: dict[str, tuple[int, str]] = {}
    for filename in ALLOCATION_FILENAMES:
        payload = bundle[filename]
        target = out_dir / filename
        _check_safe_output_path(target)
        target.write_bytes(payload)
        digests[filename] = (len(payload), sha256_bytes(payload))
    return digests


def run_allocation(
    scenario_path: Path = DEFAULT_SCENARIO_PATH,
    contributions_dir: Path = DEFAULT_CONTRIBUTIONS_DIR,
    base_balance_path: Path = DEFAULT_BASE_BALANCE_PATH,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Load all inputs, run deterministic allocation, and render the 7-file bundle."""
    scenario, scenario_sha = load_scenario(scenario_path)
    contributions = load_contributions(contributions_dir, scenario, scenario_sha)
    base_balance, base_balance_sha, base_balance_bytes = load_base_balance(
        base_balance_path, scenario
    )
    report = allocate_operations(
        scenario=scenario,
        scenario_sha256=scenario_sha,
        contributions=contributions,
        base_balance=base_balance,
        base_balance_sha256=base_balance_sha,
        base_balance_bytes=base_balance_bytes,
    )
    return report, render_allocation_bundle(report)


def _cmd_allocate(args: argparse.Namespace) -> int:
    try:
        report, bundle = run_allocation(
            scenario_path=Path(args.scenario),
            contributions_dir=Path(args.contributions),
            base_balance_path=Path(args.base_balance),
        )
        out_dir = Path(args.out_dir)
        digests = write_allocation_bundle(out_dir, bundle)
    except (OSError, OperationsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    totals = report["totals"]
    print(
        f"Allocated {totals['task_unit_count']} units across {totals['site_count']} sites "
        f"from {report['contribution_count']} contributions into {out_dir}"
    )
    for filename in ALLOCATION_FILENAMES:
        size, digest = digests[filename]
        print(f"  {filename}: {size} bytes sha256={digest}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    try:
        report, bundle = run_allocation(
            scenario_path=Path(args.scenario),
            contributions_dir=Path(args.contributions),
            base_balance_path=Path(args.base_balance),
        )
    except (OSError, OperationsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    drifts: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        write_allocation_bundle(tmp_dir, bundle)
        for filename in ALLOCATION_FILENAMES:
            committed_path = out_dir / filename
            emitted_bytes = (tmp_dir / filename).read_bytes()
            if not committed_path.is_file():
                drifts.append(f"missing committed file: {committed_path}")
                continue
            committed_bytes = committed_path.read_bytes()
            if committed_bytes != emitted_bytes:
                drifts.append(
                    f"{committed_path} differs from re-emitted bytes "
                    f"(committed={sha256_bytes(committed_bytes)}, "
                    f"rebuilt={sha256_bytes(emitted_bytes)})"
                )

    if drifts:
        for msg in drifts:
            print(f"DRIFT: {msg}", file=sys.stderr)
        return 2

    totals = report["totals"]
    print(
        f"OK: validated {report['contribution_count']} contributions, "
        f"allocated {totals['task_unit_count']} units across {totals['site_count']} sites, "
        f"verified byte-exact match for all {len(ALLOCATION_FILENAMES)} outputs in {out_dir}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the settlement-004 allocator CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Run deterministic settlement-004 weekly operations, longevity & counterfactual CAP-INC allocation."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_alloc = sub.add_parser(
        "allocate",
        help="Validate all 20 contributions, allocate weekly tasks, run counterfactual CAP-INC simulation, and emit the 7-file bundle.",
    )
    p_alloc.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH))
    p_alloc.add_argument("--contributions", default=str(DEFAULT_CONTRIBUTIONS_DIR))
    p_alloc.add_argument("--base-balance", default=str(DEFAULT_BASE_BALANCE_PATH))
    p_alloc.add_argument("--out-dir", default=str(DEFAULT_ALLOCATION_OUT_DIR))
    p_alloc.set_defaults(func=_cmd_allocate)

    p_chk = sub.add_parser(
        "check",
        help="Validate all 20 contributions, re-allocate into a temp dir, and verify byte-exact outputs.",
    )
    p_chk.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH))
    p_chk.add_argument("--contributions", default=str(DEFAULT_CONTRIBUTIONS_DIR))
    p_chk.add_argument("--base-balance", default=str(DEFAULT_BASE_BALANCE_PATH))
    p_chk.add_argument("--out-dir", default=str(DEFAULT_ALLOCATION_OUT_DIR))
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
