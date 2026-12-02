#!/usr/bin/env python3
"""Deterministic settlement-005 Operations, Longevity, Counterfactual CAP-INC & Energy/Thermal allocator.

Pure-stdlib sibling module to ``settlement_005_contract.py`` (which remains
untouched and byte-pinned across all 14 active repositories). Loads and
validates ``examples/settlement-005/scenario.json``, all 14 active
``operations-contribution/3`` files, the frozen ``settlement-002`` baseline
balance ledger, and the frozen ``settlement-004`` 5/5 deep-space physical
ledgers (without modifying any prior-wave file), then:

1. Runs the deterministic weekly allocation engine across all 14 active
   repositories and all 9 sites (including ``comparative_transit_ledger``
   ``deep-space-ship``), verifying 0 unallocated hours and 0 dangling
   retired-repository dependencies.
2. Computes ranked humanoid skill gaps (``<= S2_human_in_loop``) across the 4
   active hardware skill gaps (reporting both non-disjoint sum and unique
   ``<= S2`` ceiling).
3. Runs a 4-scenario simulation-only counterfactual ``CAP-INC`` replay
   (``baseline_r0``, ``post_cap_inc_same_fleet``,
   ``post_cap_inc_targeted_fleet_relief``, ``post_cap_inc_full_fleet_relief``)
   explicitly flagged R0 / ``counterfactual_simulation_only=true`` /
   ``physical_operation_authorized=false`` / ``sterile_fluid_path=false``,
   emitting per-task counterfactual assignments, cross-class performer
   displacement metrics, and a read-only ``least_displacement_sensitivity``
   check showing identical crew hours freed when ``fabrication_bay`` retains
   its baseline tasks.
4. Computes a dual ``settlement-002`` baseline crosscheck preserving
   ``frozen_settlement_002_surplus`` verbatim alongside
   ``active_14_repo_adjusted_surplus`` (explicitly adding back frozen
   ``settlement-002`` demand of pruned ``organoid-phenotyping`` without
   mutating ``examples/settlement-002/*``).
5. Computes ``energy_and_thermal_overlay`` coupling per-site ``settlement-002``
   electrical supply/demand/net, pruned retired electrical demand, Florida
   seasonal curtailed solar & compound campus midday loads, OCE terrestrial
   workshop load, Pocket Pal charging deltas across all 4 scenarios, and a
   14-repo ``deep-space-ship`` Ledger 1/2/4 sensitivity delta derived from
   frozen ``examples/settlement-004/deep-space-ship-ledgers-v2.json``.
6. Computes the 12-hallmark López-Otín et al. (2023) longevity evidence-depth
   and ``owner_review_status`` audit preserving ``settlement-004``'s exact
   ``thin_evidence_flag`` predicate while tracking ``non_educational_repo_count``,
   ``owner_review_pending_link_count``, ``owner_reviewed_link_count``,
   ``e0_only_hallmarks``, ``single_repo_hallmarks``, and
   ``e4_claimed_hallmarks``.
7. Emits 9 deterministic UTF-8 LF artifacts under
   ``examples/settlement-005/allocation/``.

AI-assisted personal hobby and learning prototype. All quantities, task hours,
performer capacities, skill-gap rankings, counterfactual CAP-INC replays,
energy/thermal overlays, deep-space ledger sensitivity deltas, and longevity
evidence links are synthetic and illustrative. ``BG-001..015`` remain
UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, ``habitability_assessed`` remains
``false``, ``sterile_fluid_path`` remains ``false``, and all hardware remains
R0 / simulation-only with ``physical_operation_authorized=false``. No flight,
clinical, wet-lab protocol, therapeutic, habitation, life-support, agronomic,
electrical, fabrication, or construction readiness is claimed.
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

from settlement_005_contract import (
    ALLOCATION_SCHEMA,
    DEFAULT_BASE_BALANCE_PATH,
    DEFAULT_BASE_LEDGERS_PATH,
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

DEFAULT_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-005" / "contributions"
DEFAULT_ALLOCATION_OUT_DIR = REPO_ROOT / "examples" / "settlement-005" / "allocation"

ALLOCATION_FILENAMES: tuple[str, ...] = (
    "allocation.json",
    "task-assignments.csv",
    "site-summary.csv",
    "humanoid-skill-gaps.csv",
    "longevity-coverage.csv",
    "counterfactual-cap-inc.csv",
    "counterfactual-task-assignments.csv",
    "energy-thermal-overlay.csv",
    "allocation-report.md",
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
E0_EVIDENCE_DEPTH = "E0_hypothesis_or_slogan"
E4_EVIDENCE_DEPTH = "E4_human_or_lifespan"
THIN_RESEARCH_EVIDENCE_DEPTHS: frozenset[str | None] = frozenset({
    None,
    "E0_hypothesis_or_slogan",
    "E1_in_vitro_or_correlative",
    "in_silico_or_synthetic_only",
})
THIN_NON_EDUCATIONAL_LINK_THRESHOLD = 2

OWNER_REVIEW_PENDING = "pending"
OWNER_REVIEW_REVIEWED = "reviewed_with_claim_limits"
OWNER_REVIEW_NA = "not_applicable_synthetic_or_curriculum"

# Active 14-repo hardware skill gaps (no retired organoid-phenotyping sterile_technique
# or CAP-INC-04 mask-QC software triage split).
CAP_INC_HARDWARE_SKILLS: tuple[str, ...] = (
    "instrument_operation",
    "planting_harvesting",
    "liquid_handling",
    "irrigation_maintenance",
)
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

# Energy & thermal overlay reference constants (synthetic declared assumptions
# pinned from rural-florida-agriculture settlement-005 compound-microgrid-stress.json,
# open-construction-equipment settlement-002 fab-schedule.json, humanoid-robotics
# Pocket Pal charging rate, and CODATA 2018/2022 exact Stefan-Boltzmann sigma).
POCKET_PAL_KWH_PER_ROBOT_HOUR = Decimal("2")
OCE_TERRESTRIAL_WORKSHOP_FAB_KWH_D = Decimal("3.6")
OCE_TERRESTRIAL_WORKSHOP_MAINT_KWH_D = Decimal("2.05")
OCE_TERRESTRIAL_WORKSHOP_TOTAL_KWH_D = (
    OCE_TERRESTRIAL_WORKSHOP_FAB_KWH_D + OCE_TERRESTRIAL_WORKSHOP_MAINT_KWH_D
)

FLORIDA_SOLAR_BASELINE_KWH_D = Decimal("444")
FLORIDA_SOLAR_WET_KWH_D = Decimal("355.2")
FLORIDA_SOLAR_DRY_KWH_D = Decimal("488.4")
FLORIDA_CURTAILED_BASELINE_KWH_D = Decimal("170.2")
FLORIDA_CURTAILED_WET_KWH_D = Decimal("78.0")
FLORIDA_CURTAILED_DRY_KWH_D = Decimal("217.4")
FLORIDA_COMPOUND_MIDDAY_BASE_KWH_D = Decimal("31.351548")
FLORIDA_COMPOUND_MIDDAY_PLUS1_KWH_D = Decimal("43.351548")
FLORIDA_BIOPRINTING_DAILY_KWH_D = Decimal("4.701548")
FLORIDA_BIOPRINTING_4H_STORM_OUTAGE_KWH = Decimal("0.783591")

STEFAN_BOLTZMANN_SIGMA_STR = "5.670374419e-8"
STEFAN_BOLTZMANN_SIGMA = Decimal(STEFAN_BOLTZMANN_SIGMA_STR)
DEEP_SPACE_SINK_TEMPS_K: tuple[tuple[str, Decimal], ...] = (
    ("deep_space_cruise_nominal", Decimal("50")),
    ("sunlit_near_planet_conservative", Decimal("200")),
    ("warm_planetary_high_beta_stress", Decimal("240")),
)
DEEP_SPACE_WATER_RECOVERY_CASES: tuple[tuple[str, Decimal], ...] = (
    ("zero_recovery_conservative", Decimal("0")),
    ("orbital_fixture_40pct_recovery", Decimal("0.40")),
    ("subsurface_fixture_75pct_recovery", Decimal("0.75")),
    ("high_closure_90pct_sensitivity", Decimal("0.90")),
)

ALLOCATION_DISCLAIMER = (
    "AI-assisted personal hobby and learning operations, longevity, counterfactual "
    "CAP-INC, and energy/thermal overlay allocation (settlement-005) across 9 sites "
    "(retaining comparative_transit_ledger deep-space-ship via frozen 5/5 synthetic "
    "physical ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json) and "
    "14 active repositories across 10 zones (with 6 pruned settlement-004 repositories "
    "pinned read-only in scenario.retired_repos and 0 dangling retired-repo "
    "dependencies). All weekly task hours, performer capacities, humanoid skill gaps, "
    "counterfactual CAP-INC replays, dual settlement-002 crosschecks, energy/thermal "
    "overlays, deep-space Ledger 1/2/4 sensitivity deltas, and longevity evidence_depth "
    "and owner_review_status annotations are synthetic and illustrative. BG-001..015 "
    "remain UNRESOLVED, sustainability remains not_assessed, physical_flight_ready "
    "remains false, habitability_assessed remains false, sterile_fluid_path remains "
    "false, and all hardware remains R0 / simulation-only with "
    "physical_operation_authorized=false. No flight, clinical, wet-lab protocol, "
    "therapeutic, habitation, life-support, agronomic, electrical, fabrication, or "
    "construction readiness is claimed."
)

STANDING_GATES: tuple[str, ...] = (
    "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).",
    "Sustainability remains not_assessed across all 9 settlement-005 sites.",
    "deep-space-ship remains in comparative_transit_ledger operations bookkeeping via frozen 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json (unmodified; 14-repo Ledger 1/2/4 sensitivity delta is read-only overlay bookkeeping), with physical_flight_ready=false and habitability_assessed=false.",
    "All 6 pruned settlement-004 repositories are retained read-only in scenario.retired_repos; live dependencies are restricted strictly to the 14 active contributing_repos (0 dangling retired-repo dependencies).",
    "All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.",
    "Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, electrical, or hardware deployment.",
    "All longevity links, evidence_depth grades, and owner_review_status annotations are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.",
    "Owner review and approval of synthetic settlement-005 weekly operations allocation, energy/thermal overlay, and empirical longevity links pending (AI-assisted personal hobby and learning prototype).",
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
    "Maps all 12 López-Otín et al. (2023) aging hallmarks across all 14 active "
    "contribution longevity_links (including structured evidence_depth grades "
    "and owner_review_status annotations) and task longevity_hallmarks tags. "
    "Per-hallmark hours sum across all (task, site) units whose "
    "task.longevity_hallmarks includes that hallmark and are therefore "
    "non-disjoint across hallmarks; top-level unique_longevity_* totals "
    "deduplicate multi-hallmark tasks. highest_evidence_depth and "
    "highest_research_evidence_depth rank grades by "
    "scenario.evidence_depth_grades order (E4_human_or_lifespan strongest to "
    "curriculum_only lightest). Preserves settlement-004's exact "
    "thin_evidence_flag predicate for apples-to-apples wave comparison "
    "(highest_research_evidence_depth is null or in {E0_hypothesis_or_slogan, "
    "E1_in_vitro_or_correlative, in_silico_or_synthetic_only} OR "
    "non_educational_link_count <= 2), while also reporting "
    "non_educational_repo_count, owner_review_pending_link_count, "
    "owner_reviewed_link_count, e0_only_hallmarks, single_repo_hallmarks, and "
    "e4_claimed_hallmarks. All entries are literature-evidence-only, "
    "in-silico, or synthetic fixtures; no biological, clinical, or therapeutic "
    "claim is made."
)

COUNTERFACTUAL_CAP_INC_METHODOLOGY = (
    "Counterfactual simulation only (readiness=R0, "
    "physical_operation_authorized=false, sterile_fluid_path=false, "
    "BG-001..015 UNRESOLVED). Re-runs the exact deterministic settlement-005 "
    "allocator engine in memory across four scenarios using the 4 active "
    "hardware skill gaps (instrument_operation, planting_harvesting, "
    "liquid_handling, irrigation_maintenance; retired organoid-phenotyping "
    "sterile_technique and CAP-INC-04 mask-QC triage split are excluded): "
    "(1) baseline_r0 (unmodified 14-repo R0 contributions, 300.38001 h/wk "
    "humanoid capacity); (2) post_cap_inc_same_fleet (adds the 4 active "
    "hardware skills to active humanoid capabilities excluding "
    "satellite-platform on unchanged baseline humanoid hour pools to expose "
    "exact saturated sites); (3) post_cap_inc_targeted_fleet_relief (adds +1 "
    "Pocket Pal unit ONLY on sites that saturated in post_cap_inc_same_fleet: "
    "+42 h/wk gravity/terrestrial, +21 h/wk microgravity); and "
    "(4) post_cap_inc_full_fleet_relief (8-site +294 h/wk / +588 kWh/wk "
    "comparison baseline matching settlement-004). Also quantifies cross-class "
    "performer displacement between fabrication_bay and humanoid under "
    "(-rem_cap, cap_id) tie-breaking and runs a read-only "
    "least_displacement_sensitivity check proving identical crew hours freed "
    "when fabrication_bay retains its baseline tasks."
)

ENERGY_THERMAL_OVERLAY_METHODOLOGY = (
    "Read-only synthetic energy and thermal bookkeeping overlay coupling: "
    "(1) frozen settlement-002 per-site electrical supply/demand/net (kWh/d) "
    "plus explicitly isolated electrical demand of pruned retired repos "
    "(organoid-oxygen-lab and organoid-phenotyping) from "
    "examples/settlement-002/balance/multisite-balance.json without mutating "
    "settlement-002; (2) rural Florida seasonal solar (444/355.2/488.4 kWh/d), "
    "curtailed solar (170.2/78.0/217.4 kWh/d), and 5-repo compound campus "
    "midday load (31.351548 kWh/d base; 43.351548 kWh/d +1 Pocket Pal; "
    "bioprinting-workbench continuous 24h 4h storm-outage +0.783591 kWh); "
    "(3) OCE terrestrial workshop load (5.65 kWh/d = 3.6 fab + 2.05 maint); "
    "(4) Pocket Pal charging load (2 kWh/robot-h) across all 4 counterfactual "
    "scenarios (both capacity-envelope and allocated-utilization); and "
    "(5) a read-only 14-repo deep-space-ship Ledger 1/2/4 sensitivity delta "
    "derived from frozen examples/settlement-004/deep-space-ship-ledgers-v2.json "
    "minus retired organoid-oxygen-lab and organoid-phenotyping footprints, "
    "recomputing CODATA Stefan-Boltzmann radiator margins at 50/200/240 K "
    "with and without Ledger 4 microgravity ECLSS overhead while keeping "
    "deep-space-ship-ledgers-v2.json frozen, physical_flight_ready=false, and "
    "habitability_assessed=false."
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
    """Load and strictly validate all 14 active contribution files declared in ``scenario``."""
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
        errors = validate_contribution(obj, scenario, scenario_sha256, raise_on_error=False)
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
    """Load and validate the frozen settlement-002 baseline balance ledger."""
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
            for key in (
                "robot_hours_per_day",
                "crew_hours_per_day",
                "electricity_kwh_per_day",
                "water_l_per_day",
            ):
                if not isinstance(res.get(key), dict) or "net" not in res[key]:
                    raise OperationsError(
                        f"base balance {base_balance_path} missing {sid}.{key}.net"
                    )
                _parse_finite_number_decimal(res[key]["net"], f"{sid}.{key}.net")
    return obj, sha256_bytes(raw), len(raw)


def load_deep_space_ledgers(
    ledgers_path: Path,
) -> tuple[dict[str, Any], str, int]:
    """Load and strictly validate frozen ``deep-space-ship-ledgers/2``."""
    obj, raw = load_strict_json(ledgers_path)
    if not isinstance(obj, dict) or obj.get("schema") != "deep-space-ship-ledgers/2":
        raise OperationsError(f"invalid deep-space-ship-ledgers/2 document: {ledgers_path}")
    ledgers = obj.get("ledgers")
    if not isinstance(ledgers, dict):
        raise OperationsError(f"deep-space ledgers missing 'ledgers' object: {ledgers_path}")
    for req in (
        "deep_space_radiator_sink",
        "zero_local_isru_collection",
        "microgravity_fluid_and_ventilation_separation",
    ):
        if not isinstance(ledgers.get(req), dict):
            raise OperationsError(f"deep-space ledgers missing {req!r}: {ledgers_path}")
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
    *,
    tie_break_mode: str = "standard",
    baseline_non_humanoid_classes: dict[tuple[str, str], frozenset[str]] | None = None,
) -> dict[str, Any]:
    """Execute the deterministic allocation algorithm over ``cap_records`` and ``task_records``.

    Shared verbatim by the primary ``settlement-005`` allocation, all four
    counterfactual ``CAP-INC`` simulation runs, and the read-only
    ``least_displacement_sensitivity`` check.
    """
    if tie_break_mode not in ("standard", "retain_baseline_non_humanoid", "prefer_non_humanoid"):
        raise OperationsError(f"unsupported tie_break_mode: {tie_break_mode!r}")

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

    allocated_units: list[dict[str, Any]] = []
    for order_idx, unit in enumerate(units, start=1):
        task = unit["task"]
        sid = unit["site_id"]
        tid = task["task_id"]
        demand = parse_nonneg_decimal_str(task["hours_per_week"])
        remaining_demand = demand
        assignments: list[dict[str, Any]] = []
        automated_dec = Decimal(0)
        crew_dec = Decimal(0)

        # Phase A: eligible automation capabilities with remaining capacity > 0.
        auto_cands = [cid for cid in unit["eligible_auto"] if rem_cap[(cid, sid)] > 0]
        if tie_break_mode == "standard":
            auto_cands.sort(key=lambda cid: (-rem_cap[(cid, sid)], cid))
        elif tie_break_mode == "retain_baseline_non_humanoid":
            base_non_hum = (baseline_non_humanoid_classes or {}).get((sid, tid), frozenset())
            auto_cands.sort(
                key=lambda cid: (
                    0 if cap_by_id[cid][1]["performer_class"] in base_non_hum else 1,
                    -rem_cap[(cid, sid)],
                    cid,
                )
            )
        else:  # prefer_non_humanoid
            auto_cands.sort(
                key=lambda cid: (
                    1 if cap_by_id[cid][1]["performer_class"] == "humanoid" else 0,
                    -rem_cap[(cid, sid)],
                    cid,
                )
            )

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
                f"conservation violation on ({tid}, {sid}): "
                f"demand={demand}, assigned={assigned_sum}, unallocated={unallocated_dec}"
            )

        allocated_units.append({
            "processing_order": order_idx,
            "site_id": sid,
            "task_id": tid,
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

    site_summaries: list[dict[str, Any]] = []
    site_metrics_dec: dict[str, dict[str, Any]] = {}
    site_class_totals_dec: dict[str, dict[str, Decimal]] = {}
    grand_demand = Decimal(0)
    grand_automated = Decimal(0)
    grand_crew = Decimal(0)
    grand_unallocated = Decimal(0)
    grand_s2_cu = Decimal(0)
    grand_s3_crew = Decimal(0)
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
        s2_cu = Decimal(0)
        s3_crew = Decimal(0)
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
            if safety_rank[u["safety_class"]] <= s2_rank:
                s2_cu += u["crew_dec"] + u["unallocated_dec"]
            else:
                s3_crew += u["crew_dec"]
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
            "s2_cu_dec": s2_cu,
            "s3_crew_dec": s3_crew,
            "humanoid_capacity_dec": hum_cap_h,
            "humanoid_allocated_dec": by_class["humanoid"],
            "humanoid_remaining_dec": hum_rem_h,
            "fabrication_bay_allocated_dec": by_class["fabrication_bay"],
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
        grand_s2_cu += s2_cu
        grand_s3_crew += s3_crew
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
            "s2_or_lower_crew_and_unallocated_hours": fmt_decimal(s2_cu),
            "s3_crew_hours": fmt_decimal(s3_crew),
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
        "grand_s2_cu": grand_s2_cu,
        "grand_s3_crew": grand_s3_crew,
        "grand_by_class": grand_by_class,
        "grand_lon_demand": grand_lon_demand,
        "grand_lon_auto": grand_lon_auto,
        "grand_lon_crew": grand_lon_crew,
        "grand_lon_unalloc": grand_lon_unalloc,
        "grand_lon_s2_crew": grand_lon_s2_crew,
    }


def _build_counterfactual_caps(
    cap_records: list[tuple[str, dict[str, Any]]],
    *,
    relief_sites: frozenset[str],
) -> list[tuple[str, dict[str, Any]]]:
    """Build in-memory counterfactual CAP-INC capability records for active 14-repo skills."""
    new_caps: list[tuple[str, dict[str, Any]]] = []
    relief_applied_sites: set[str] = set()
    added_skills = set(CAP_INC_HARDWARE_SKILLS)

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
                if sid in relief_sites and sid not in relief_applied_sites:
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
                    if sid in relief_sites and sid not in relief_applied_sites:
                        delta = FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0))
                        if delta > 0:
                            base_h = parse_nonneg_decimal_str(sub_cap["hours_per_week"])
                            sub_cap["hours_per_week"] = fmt_decimal(base_h + delta)
                        relief_applied_sites.add(sid)
                    new_caps.append((repo, sub_cap))
        else:
            new_caps.append((repo, cap))

    return new_caps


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
    base_tot_hum_cap = sum(
        (baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order),
        Decimal(0),
    )
    tot_hum_alloc = core["grand_by_class"]["humanoid"]
    base_tot_hum_alloc = baseline_core["grand_by_class"]["humanoid"]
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
    grand_s2_cu = core["grand_s2_cu"]
    grand_s3_crew = core["grand_s3_crew"]
    crew_freed = baseline_core["grand_crew"] - grand_crew

    lon_demand = core["grand_lon_demand"]
    lon_auto = core["grand_lon_auto"]
    lon_crew = core["grand_lon_crew"]
    lon_unalloc = core["grand_lon_unalloc"]
    lon_s2_crew = core["grand_lon_s2_crew"]
    lon_auto_frac = fmt_decimal(lon_auto / lon_demand) if lon_demand > 0 else "0"
    lon_crew_freed = baseline_core["grand_lon_crew"] - lon_crew

    added_hum_cap = tot_hum_cap - base_tot_hum_cap
    cap_chg_wk = tot_hum_cap * POCKET_PAL_KWH_PER_ROBOT_HOUR
    added_cap_chg_wk = added_hum_cap * POCKET_PAL_KWH_PER_ROBOT_HOUR
    alloc_chg_wk = tot_hum_alloc * POCKET_PAL_KWH_PER_ROBOT_HOUR
    alloc_chg_delta_wk = (tot_hum_alloc - base_tot_hum_alloc) * POCKET_PAL_KWH_PER_ROBOT_HOUR

    site_rows: list[dict[str, Any]] = []
    saturated_sites: list[str] = []
    for sid in site_order:
        m = core["site_metrics_dec"][sid]
        bm = baseline_core["site_metrics_dec"][sid]
        d = m["demand_dec"]
        a = m["automated_dec"]
        c = m["crew_dec"]
        u = m["unallocated_dec"]
        s2_cu = m["s2_cu_dec"]
        s3_c = m["s3_crew_dec"]
        hc = m["humanoid_capacity_dec"]
        ha = m["humanoid_allocated_dec"]
        hr = m["humanoid_remaining_dec"]
        sat = hc > 0 and hr == 0
        if sat:
            saturated_sites.append(sid)
        added_hc = hc - bm["humanoid_capacity_dec"]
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
            "s2_or_lower_crew_and_unallocated_hours": fmt_decimal(s2_cu),
            "s3_crew_hours": fmt_decimal(s3_c),
            "automation_fraction": fmt_decimal(a / d) if d > 0 else "0",
            "humanoid_capacity_hours": fmt_decimal(hc),
            "humanoid_added_capacity_hours_vs_baseline": fmt_decimal(added_hc),
            "humanoid_allocated_hours": fmt_decimal(ha),
            "humanoid_remaining_hours": fmt_decimal(hr),
            "humanoid_saturated": sat,
            "fabrication_bay_allocated_hours": fmt_decimal(m["fabrication_bay_allocated_dec"]),
            "pocket_pal_capacity_charging_kwh_per_week": fmt_decimal(
                hc * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
            "pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(
                ha * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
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
            "s2_or_lower_crew_and_unallocated_hours": fmt_decimal(grand_s2_cu),
            "s3_crew_hours": fmt_decimal(grand_s3_crew),
            "s2_overflow_cleared": grand_s2_cu == 0,
            "reaches_exact_s3_floor": grand_crew == grand_s3_crew and grand_unalloc == 0,
            "saturated_site_count": len(saturated_sites),
            "saturated_sites": saturated_sites,
            "automation_fraction": fmt_decimal(grand_auto / grand_demand) if grand_demand > 0 else "0",
            "humanoid_capacity_hours": fmt_decimal(tot_hum_cap),
            "humanoid_added_capacity_hours_vs_baseline": fmt_decimal(added_hum_cap),
            "humanoid_allocated_hours": fmt_decimal(tot_hum_alloc),
            "humanoid_remaining_hours": fmt_decimal(tot_hum_rem),
            "pocket_pal_capacity_charging_kwh_per_week": fmt_decimal(cap_chg_wk),
            "pocket_pal_added_capacity_charging_kwh_per_week": fmt_decimal(added_cap_chg_wk),
            "pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(alloc_chg_wk),
            "pocket_pal_allocated_charging_delta_kwh_per_week": fmt_decimal(alloc_chg_delta_wk),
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


def _measure_cross_class_displacement(
    ref_name: str,
    ref_core: dict[str, Any],
    target_name: str,
    target_core: dict[str, Any],
) -> dict[str, Any]:
    """Measure non-crew automation shifts (especially ``fabrication_bay`` <-> ``humanoid``)."""
    ref_map = {(u["site_id"], u["task_id"]): u for u in ref_core["allocated_units"]}
    fab_to_hum = Decimal(0)
    hum_to_fab = Decimal(0)
    other_non_hum_to_hum = Decimal(0)
    shifted_units: list[dict[str, Any]] = []

    for u in target_core["allocated_units"]:
        key = (u["site_id"], u["task_id"])
        ru = ref_map[key]
        ref_by_cls: dict[str, Decimal] = {}
        for a in ru["assignments"]:
            ref_by_cls[a["performer_class"]] = (
                ref_by_cls.get(a["performer_class"], Decimal(0)) + a["hours_dec"]
            )
        tgt_by_cls: dict[str, Decimal] = {}
        for a in u["assignments"]:
            tgt_by_cls[a["performer_class"]] = (
                tgt_by_cls.get(a["performer_class"], Decimal(0)) + a["hours_dec"]
            )

        # Measure hours on tasks already automated in ref that shifted between non-crew classes.
        ref_hum = ref_by_cls.get("humanoid", Decimal(0))
        tgt_hum = tgt_by_cls.get("humanoid", Decimal(0))
        ref_fab = ref_by_cls.get("fabrication_bay", Decimal(0))
        tgt_fab = tgt_by_cls.get("fabrication_bay", Decimal(0))

        # Direct fabrication_bay -> humanoid shift on this unit:
        fab_drop = max(Decimal(0), ref_fab - tgt_fab)
        hum_gain = max(Decimal(0), tgt_hum - ref_hum)
        unit_fab_to_hum = min(fab_drop, hum_gain)
        if unit_fab_to_hum > 0:
            fab_to_hum += unit_fab_to_hum
            shifted_units.append({
                "site_id": u["site_id"],
                "task_id": u["task_id"],
                "from_class": "fabrication_bay",
                "to_class": "humanoid",
                "hours_per_week": fmt_decimal(unit_fab_to_hum),
                "crew_hours_in_ref": fmt_decimal(ru["crew_dec"]),
                "crew_hours_in_target": fmt_decimal(u["crew_dec"]),
            })

        # Direct humanoid -> fabrication_bay shift on this unit:
        hum_drop = max(Decimal(0), ref_hum - tgt_hum)
        fab_gain = max(Decimal(0), tgt_fab - ref_fab)
        unit_hum_to_fab = min(hum_drop, fab_gain)
        if unit_hum_to_fab > 0:
            hum_to_fab += unit_hum_to_fab
            shifted_units.append({
                "site_id": u["site_id"],
                "task_id": u["task_id"],
                "from_class": "humanoid",
                "to_class": "fabrication_bay",
                "hours_per_week": fmt_decimal(unit_hum_to_fab),
                "crew_hours_in_ref": fmt_decimal(ru["crew_dec"]),
                "crew_hours_in_target": fmt_decimal(u["crew_dec"]),
            })

        # Any other non-humanoid automation class -> humanoid:
        for cls_name in ("drone", "construction_equipment", "software_agent"):
            c_drop = max(
                Decimal(0),
                ref_by_cls.get(cls_name, Decimal(0)) - tgt_by_cls.get(cls_name, Decimal(0)),
            )
            rem_hum_gain = max(Decimal(0), hum_gain - unit_fab_to_hum)
            unit_other = min(c_drop, rem_hum_gain)
            if unit_other > 0:
                other_non_hum_to_hum += unit_other
                shifted_units.append({
                    "site_id": u["site_id"],
                    "task_id": u["task_id"],
                    "from_class": cls_name,
                    "to_class": "humanoid",
                    "hours_per_week": fmt_decimal(unit_other),
                    "crew_hours_in_ref": fmt_decimal(ru["crew_dec"]),
                    "crew_hours_in_target": fmt_decimal(u["crew_dec"]),
                })

    shifted_units.sort(key=lambda r: (r["from_class"], r["to_class"], r["site_id"], r["task_id"]))
    net_crew_freed = ref_core["grand_crew"] - target_core["grand_crew"]
    # Pure displacement between already-automated classes frees 0 crew hours by definition.
    total_non_hum_to_hum = fab_to_hum + other_non_hum_to_hum
    return {
        "reference_scenario": ref_name,
        "target_scenario": target_name,
        "fabrication_bay_to_humanoid_hours": fmt_decimal(fab_to_hum),
        "other_non_humanoid_to_humanoid_hours": fmt_decimal(other_non_hum_to_hum),
        "total_non_humanoid_to_humanoid_hours": fmt_decimal(total_non_hum_to_hum),
        "humanoid_to_fabrication_bay_hours": fmt_decimal(hum_to_fab),
        "net_fabrication_bay_delta_hours": fmt_decimal(
            target_core["grand_by_class"]["fabrication_bay"]
            - ref_core["grand_by_class"]["fabrication_bay"]
        ),
        "net_humanoid_delta_hours": fmt_decimal(
            target_core["grand_by_class"]["humanoid"] - ref_core["grand_by_class"]["humanoid"]
        ),
        "net_crew_hours_freed_between_scenarios": fmt_decimal(net_crew_freed),
        "additional_crew_hours_freed_by_non_humanoid_displacement": "0",
        "pocket_pal_charging_added_by_displacement_kwh_per_week": fmt_decimal(
            total_non_hum_to_hum * POCKET_PAL_KWH_PER_ROBOT_HOUR
        ),
        "shifted_task_unit_count": len(shifted_units),
        "shifted_task_units": shifted_units,
    }


def _extract_pruned_settlement_002_demand(
    resource_obj: dict[str, Any],
    retired_repos: set[str],
    label: str,
) -> tuple[Decimal, list[str]]:
    """Sum positive frozen ``settlement-002`` demand from retired repos without mutating inputs."""
    total = Decimal(0)
    repos: list[str] = []
    for entry in resource_obj.get("contributors", []):
        repo = entry.get("repo")
        if (
            repo in retired_repos
            and entry.get("direction") == "demand"
            and entry.get("value") is not None
        ):
            val = _parse_finite_number_decimal(entry["value"], f"{label}.{repo}")
            if val > 0:
                total += val
                repos.append(repo)
    return total, sorted(set(repos))


def _extract_repo_settlement_002_demand(
    resource_obj: dict[str, Any],
    repo_name: str,
    label: str,
) -> Decimal:
    """Return frozen ``settlement-002`` demand for a single repo (0 if absent/null)."""
    total = Decimal(0)
    for entry in resource_obj.get("contributors", []):
        if (
            entry.get("repo") == repo_name
            and entry.get("direction") == "demand"
            and entry.get("value") is not None
        ):
            total += _parse_finite_number_decimal(entry["value"], f"{label}.{repo_name}")
    return total


def _radiative_flux_w_per_m2(
    emissivity: Decimal, t_radiator_k: Decimal, t_sink_k: Decimal
) -> Decimal:
    return emissivity * STEFAN_BOLTZMANN_SIGMA * (t_radiator_k**4 - t_sink_k**4)


def _build_deep_space_14_repo_delta(
    base_balance: dict[str, Any],
    deep_space_ledgers: dict[str, Any],
    deep_space_ledgers_sha256: str,
    deep_space_ledgers_bytes: int,
    retired_repos: set[str],
) -> dict[str, Any]:
    """Compute read-only 14-repo deep-space Ledger 1/2/4 sensitivity delta."""
    orb_res = base_balance["sites"]["orbital-station"]["resources"]
    pruned_elec_kwh_d, pruned_elec_repos = _extract_pruned_settlement_002_demand(
        orb_res["electricity_kwh_per_day"],
        retired_repos,
        "orbital-station.electricity_kwh_per_day",
    )
    pruned_water_l_d, pruned_water_repos = _extract_pruned_settlement_002_demand(
        orb_res["water_l_per_day"],
        retired_repos,
        "orbital-station.water_l_per_day",
    )

    l1 = deep_space_ledgers["ledgers"]["deep_space_radiator_sink"]
    l2 = deep_space_ledgers["ledgers"]["zero_local_isru_collection"]
    l4 = deep_space_ledgers["ledgers"]["microgravity_fluid_and_ventilation_separation"]

    eps = _parse_finite_number_decimal(l1["declared_parameters"]["emissivity"], "l1.emissivity")
    area_nom = _parse_finite_number_decimal(
        l1["declared_parameters"]["nominal_radiator_area_m2"], "l1.nominal_radiator_area_m2"
    )
    t_r = _parse_finite_number_decimal(
        l1["declared_parameters"]["radiator_temperature_k"], "l1.radiator_temperature_k"
    )
    crew_heat_kw = _parse_finite_number_decimal(
        l1["heat_load_reference"]["crew_metabolic_heat_kw"], "l1.crew_metabolic_heat_kw"
    )

    # Exact baseline orbital electricity & water from frozen settlement-002 balance
    # (which is the exact upstream reference pinned by deep-space-ship-ledgers-v2.json).
    v2_elec_kwh_d = _parse_finite_number_decimal(
        orb_res["electricity_kwh_per_day"]["demand_total"], "orbital.elec_demand_total"
    )
    v2_water_l_d = _parse_finite_number_decimal(
        orb_res["water_l_per_day"]["demand_total"], "orbital.water_demand_total"
    )
    adj_elec_kwh_d = v2_elec_kwh_d - pruned_elec_kwh_d
    adj_water_l_d = v2_water_l_d - pruned_water_l_d

    v2_primary_heat_kw = v2_elec_kwh_d / Decimal(24) + crew_heat_kw
    adj_primary_heat_kw = adj_elec_kwh_d / Decimal(24) + crew_heat_kw

    # Ledger 4 microgravity ECLSS electrical overhead delta (rotary two-phase separator
    # scales with aqueous throughput at 0.12 kWh/L; forced ventilation & hydroponics unchanged).
    sep_spec_kwh_l = _parse_finite_number_decimal(
        l4["rotary_two_phase_separator"]["centrifugal_distillation_specific_kwh_per_l"],
        "l4.centrifugal_distillation_specific_kwh_per_l",
    )
    v2_sep_kwh_d = _parse_finite_number_decimal(
        l4["rotary_two_phase_separator"]["total_separator_energy_kwh_per_day"],
        "l4.total_separator_energy_kwh_per_day",
    )
    v2_l4_kwh_d = _parse_finite_number_decimal(
        l4["combined_nominal_electrical_overhead"]["total_microgravity_fluid_ventilation_kwh_per_day"],
        "l4.total_microgravity_fluid_ventilation_kwh_per_day",
    )
    sep_delta_kwh_d = pruned_water_l_d * sep_spec_kwh_l
    adj_sep_kwh_d = v2_sep_kwh_d - sep_delta_kwh_d
    adj_l4_kwh_d = v2_l4_kwh_d - sep_delta_kwh_d
    v2_l4_kw = v2_l4_kwh_d / Decimal(24)
    adj_l4_kw = adj_l4_kwh_d / Decimal(24)

    v2_aug_heat_kw = v2_primary_heat_kw + v2_l4_kw
    adj_aug_heat_kw = adj_primary_heat_kw + adj_l4_kw

    radiator_sensitivity: list[dict[str, Any]] = []
    for case_id, t_sink in DEEP_SPACE_SINK_TEMPS_K:
        flux_w_m2 = _radiative_flux_w_per_m2(eps, t_r, t_sink)
        q_nom_w = flux_w_m2 * area_nom
        q_nom_kw = q_nom_w / Decimal(1000)

        v2_req_primary = (v2_primary_heat_kw * Decimal(1000)) / flux_w_m2
        adj_req_primary = (adj_primary_heat_kw * Decimal(1000)) / flux_w_m2
        v2_margin_primary_kw = q_nom_kw - v2_primary_heat_kw
        adj_margin_primary_kw = q_nom_kw - adj_primary_heat_kw

        v2_req_aug = (v2_aug_heat_kw * Decimal(1000)) / flux_w_m2
        adj_req_aug = (adj_aug_heat_kw * Decimal(1000)) / flux_w_m2
        v2_margin_aug_kw = q_nom_kw - v2_aug_heat_kw
        adj_margin_aug_kw = q_nom_kw - adj_aug_heat_kw

        radiator_sensitivity.append({
            "case_id": case_id,
            "sink_temperature_k": fmt_decimal(t_sink),
            "net_radiative_flux_w_per_m2": fmt_decimal(flux_w_m2),
            "nominal_50m2_rejected_kw": fmt_decimal(q_nom_kw),
            "primary_without_l4": {
                "frozen_v2_required_area_m2": fmt_decimal(v2_req_primary),
                "active_14_repo_required_area_m2": fmt_decimal(adj_req_primary),
                "delta_required_area_m2": fmt_decimal(adj_req_primary - v2_req_primary),
                "frozen_v2_nominal_margin_kw": fmt_decimal(v2_margin_primary_kw),
                "active_14_repo_nominal_margin_kw": fmt_decimal(adj_margin_primary_kw),
                "delta_nominal_margin_kw": fmt_decimal(adj_margin_primary_kw - v2_margin_primary_kw),
                "frozen_v2_sufficient_at_50m2": v2_margin_primary_kw >= 0,
                "active_14_repo_sufficient_at_50m2": adj_margin_primary_kw >= 0,
            },
            "augmented_with_l4_overhead": {
                "frozen_v2_required_area_m2": fmt_decimal(v2_req_aug),
                "active_14_repo_required_area_m2": fmt_decimal(adj_req_aug),
                "delta_required_area_m2": fmt_decimal(adj_req_aug - v2_req_aug),
                "frozen_v2_nominal_margin_kw": fmt_decimal(v2_margin_aug_kw),
                "active_14_repo_nominal_margin_kw": fmt_decimal(adj_margin_aug_kw),
                "delta_nominal_margin_kw": fmt_decimal(adj_margin_aug_kw - v2_margin_aug_kw),
                "frozen_v2_sufficient_at_50m2": v2_margin_aug_kw >= 0,
                "active_14_repo_sufficient_at_50m2": adj_margin_aug_kw >= 0,
            },
        })

    tanked_water_l = _parse_finite_number_decimal(
        l2["declared_tank_reserves"]["tanked_water_l"], "l2.tanked_water_l"
    )
    tanked_o2_kg = _parse_finite_number_decimal(
        l2["declared_tank_reserves"]["tanked_o2_kg"], "l2.tanked_o2_kg"
    )
    o2_day = _parse_finite_number_decimal(
        l2["demand_reference"]["o2_kg_per_day_24_residents"], "l2.o2_kg_per_day_24_residents"
    )
    o2_50pct_days = tanked_o2_kg / (o2_day * Decimal("0.5"))

    water_reserve_sensitivity: list[dict[str, Any]] = []
    for cid, rec in DEEP_SPACE_WATER_RECOVERY_CASES:
        net_v2 = v2_water_l_d * (Decimal(1) - rec)
        net_14 = adj_water_l_d * (Decimal(1) - rec)
        days_v2 = tanked_water_l / net_v2
        days_14 = tanked_water_l / net_14
        water_reserve_sensitivity.append({
            "case_id": cid,
            "recovery_fraction": fmt_decimal(rec),
            "frozen_v2_net_drawdown_l_per_day": fmt_decimal(net_v2),
            "active_14_repo_net_drawdown_l_per_day": fmt_decimal(net_14),
            "frozen_v2_reserve_days": fmt_decimal(days_v2),
            "active_14_repo_reserve_days": fmt_decimal(days_14),
            "delta_reserve_days": fmt_decimal(days_14 - days_v2),
        })

    v2_biolab_l_d = _parse_finite_number_decimal(
        l4["rotary_two_phase_separator"]["biolab_aqueous_return_l_per_day"],
        "l4.biolab_aqueous_return_l_per_day",
    )
    adj_biolab_l_d = max(Decimal(0), v2_biolab_l_d - pruned_water_l_d)

    return {
        "frozen_v2_ledgers_path": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
        "frozen_v2_ledgers_bytes": deep_space_ledgers_bytes,
        "frozen_v2_ledgers_sha256": deep_space_ledgers_sha256,
        "frozen_v2_ledgers_modified": False,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "gates_status": "BG-001..015 UNRESOLVED",
        "stefan_boltzmann_sigma_exact_str": STEFAN_BOLTZMANN_SIGMA_STR,
        "pruned_retired_repos_electrical": pruned_elec_repos,
        "pruned_retired_repos_water": pruned_water_repos,
        "electrical_reference_kwh_per_day": {
            "frozen_v2": fmt_decimal(v2_elec_kwh_d),
            "pruned_retired_demand": fmt_decimal(pruned_elec_kwh_d),
            "active_14_repo": fmt_decimal(adj_elec_kwh_d),
            "delta": fmt_decimal(adj_elec_kwh_d - v2_elec_kwh_d),
        },
        "primary_heat_load_kw": {
            "frozen_v2": fmt_decimal(v2_primary_heat_kw),
            "active_14_repo": fmt_decimal(adj_primary_heat_kw),
            "delta": fmt_decimal(adj_primary_heat_kw - v2_primary_heat_kw),
        },
        "ledger_4_microgravity_eclss_overhead": {
            "frozen_v2_rotary_separator_kwh_per_day": fmt_decimal(v2_sep_kwh_d),
            "active_14_repo_rotary_separator_kwh_per_day": fmt_decimal(adj_sep_kwh_d),
            "frozen_v2_total_kw": fmt_decimal(v2_l4_kw),
            "active_14_repo_total_kw": fmt_decimal(adj_l4_kw),
            "delta_kw": fmt_decimal(adj_l4_kw - v2_l4_kw),
            "frozen_v2_total_kwh_per_day": fmt_decimal(v2_l4_kwh_d),
            "active_14_repo_total_kwh_per_day": fmt_decimal(adj_l4_kwh_d),
            "delta_kwh_per_day": fmt_decimal(adj_l4_kwh_d - v2_l4_kwh_d),
        },
        "augmented_heat_load_with_l4_kw": {
            "frozen_v2": fmt_decimal(v2_aug_heat_kw),
            "active_14_repo": fmt_decimal(adj_aug_heat_kw),
            "delta": fmt_decimal(adj_aug_heat_kw - v2_aug_heat_kw),
        },
        "water_throughput_l_per_day": {
            "frozen_v2": fmt_decimal(v2_water_l_d),
            "pruned_retired_demand": fmt_decimal(pruned_water_l_d),
            "active_14_repo": fmt_decimal(adj_water_l_d),
            "delta": fmt_decimal(adj_water_l_d - v2_water_l_d),
            "active_14_repo_biolab_aqueous_return_l_per_day": fmt_decimal(adj_biolab_l_d),
        },
        "ledger_1_radiator_sensitivity": radiator_sensitivity,
        "ledger_2_zero_isru_water_reserve_sensitivity": water_reserve_sensitivity,
        "nominal_partial_closure_endurance_note": (
            f"At nominal 75% H2O / 50% O2 partial closure, tanked water endurance rises "
            f"from {water_reserve_sensitivity[2]['frozen_v2_reserve_days']} to "
            f"{water_reserve_sensitivity[2]['active_14_repo_reserve_days']} days "
            f"(+{water_reserve_sensitivity[2]['delta_reserve_days']} d), while transit endurance remains "
            f"O2-limited at {fmt_decimal(o2_50pct_days)} days (unchanged because crew O2 = {fmt_decimal(o2_day)} kg/d)."
        ),
    }


def allocate_operations(
    scenario: dict[str, Any],
    scenario_sha256: str,
    contributions: list[dict[str, Any]],
    base_balance: dict[str, Any],
    base_balance_sha256: str,
    base_balance_bytes: int,
    deep_space_ledgers: dict[str, Any],
    deep_space_ledgers_sha256: str,
    deep_space_ledgers_bytes: int,
) -> dict[str, Any]:
    """Run the deterministic settlement-005 weekly operations, longevity, counterfactual & overlay engine."""
    performer_classes = list(scenario["performer_classes"])
    site_order = [site["site_id"] for site in scenario["sites"]]
    site_meta = {site["site_id"]: site for site in scenario["sites"]}
    evidence_depth_grades = list(scenario["evidence_depth_grades"])
    depth_rank: dict[str, int] = {grade: idx for idx, grade in enumerate(evidence_depth_grades)}
    owner_review_statuses = list(scenario["owner_review_statuses"])
    retired_repos = {r["repo"] for r in scenario["retired_repos"]}

    cap_records: list[tuple[str, dict[str, Any]]] = []
    task_records: list[tuple[str, dict[str, Any]]] = []
    link_records: list[tuple[str, dict[str, Any]]] = []
    live_dependency_count = 0
    dangling_retired_dependency_count = 0
    for entry in contributions:
        repo = entry["repo"]
        data = entry["data"]
        for cap in data["capabilities"]:
            cap_records.append((repo, cap))
        for task in data["tasks"]:
            task_records.append((repo, task))
        for link in data["longevity_links"]:
            link_records.append((repo, link))
        for dep in data["dependencies"]:
            live_dependency_count += 1
            if dep["on_repo"] in retired_repos:
                dangling_retired_dependency_count += 1

    if dangling_retired_dependency_count != 0:
        raise OperationsError(
            f"found {dangling_retired_dependency_count} dangling retired-repo dependencies"
        )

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

    # Step 3: Dual settlement-002 baseline crosscheck (frozen + active 14-repo adjusted).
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
            pruned_rob_day, pruned_rob_repos = _extract_pruned_settlement_002_demand(
                res["robot_hours_per_day"], retired_repos, f"{sid}.robot_hours_per_day"
            )
            pruned_crew_day, pruned_crew_repos = _extract_pruned_settlement_002_demand(
                res["crew_hours_per_day"], retired_repos, f"{sid}.crew_hours_per_day"
            )

            frozen_robot_wk = robot_net_day * Decimal(7)
            frozen_crew_wk = crew_net_day * Decimal(7)
            pruned_rob_wk = pruned_rob_day * Decimal(7)
            pruned_crew_wk = pruned_crew_day * Decimal(7)
            adj_robot_wk = frozen_robot_wk + pruned_rob_wk
            adj_crew_wk = frozen_crew_wk + pruned_crew_wk

            frozen_hum_exceeds = alloc_hum > frozen_robot_wk
            frozen_crew_exceeds = alloc_crew > frozen_crew_wk
            frozen_status = (
                "exceeds_settlement_002_surplus"
                if (frozen_hum_exceeds or frozen_crew_exceeds)
                else "within_settlement_002_surplus"
            )

            adj_hum_exceeds = alloc_hum > adj_robot_wk
            adj_crew_exceeds = alloc_crew > adj_crew_wk
            adj_status = (
                "exceeds_active_14_repo_adjusted_surplus"
                if (adj_hum_exceeds or adj_crew_exceeds)
                else "within_active_14_repo_adjusted_surplus"
            )

            crosscheck.append({
                "site_id": sid,
                "tier": tier,
                "status": frozen_status,
                "adjusted_14_repo_status": adj_status,
                "allocated_humanoid_hours_per_week": fmt_decimal(alloc_hum),
                "allocated_crew_hours_per_week": fmt_decimal(alloc_crew),
                "frozen_settlement_002_surplus": {
                    "baseline_robot_surplus_hours_per_week": fmt_decimal(frozen_robot_wk),
                    "humanoid_exceeds_settlement_002_surplus": frozen_hum_exceeds,
                    "baseline_crew_surplus_hours_per_week": fmt_decimal(frozen_crew_wk),
                    "crew_exceeds_settlement_002_surplus": frozen_crew_exceeds,
                    "status": frozen_status,
                },
                "active_14_repo_adjusted_surplus": {
                    "pruned_settlement_002_robot_demand_hours_per_week": fmt_decimal(pruned_rob_wk),
                    "pruned_settlement_002_robot_repos": pruned_rob_repos,
                    "adjusted_robot_surplus_hours_per_week": fmt_decimal(adj_robot_wk),
                    "humanoid_exceeds_adjusted_surplus": adj_hum_exceeds,
                    "pruned_settlement_002_crew_demand_hours_per_week": fmt_decimal(pruned_crew_wk),
                    "pruned_settlement_002_crew_repos": pruned_crew_repos,
                    "adjusted_crew_surplus_hours_per_week": fmt_decimal(adj_crew_wk),
                    "crew_exceeds_adjusted_surplus": adj_crew_exceeds,
                    "status": adj_status,
                },
            })
        else:
            crosscheck.append({
                "site_id": sid,
                "tier": tier,
                "status": "no_baseline",
                "adjusted_14_repo_status": "no_baseline",
                "allocated_humanoid_hours_per_week": fmt_decimal(alloc_hum),
                "allocated_crew_hours_per_week": fmt_decimal(alloc_crew),
                "frozen_settlement_002_surplus": {
                    "baseline_robot_surplus_hours_per_week": None,
                    "humanoid_exceeds_settlement_002_surplus": None,
                    "baseline_crew_surplus_hours_per_week": None,
                    "crew_exceeds_settlement_002_surplus": None,
                    "status": "no_baseline",
                },
                "active_14_repo_adjusted_surplus": {
                    "pruned_settlement_002_robot_demand_hours_per_week": None,
                    "pruned_settlement_002_robot_repos": [],
                    "adjusted_robot_surplus_hours_per_week": None,
                    "humanoid_exceeds_adjusted_surplus": None,
                    "pruned_settlement_002_crew_demand_hours_per_week": None,
                    "pruned_settlement_002_crew_repos": [],
                    "adjusted_crew_surplus_hours_per_week": None,
                    "crew_exceeds_adjusted_surplus": None,
                    "status": "no_baseline",
                },
            })

    # Step 4: 12-Hallmark Evidence-Depth & owner_review_status Audit.
    hallmark_rows: list[dict[str, Any]] = []
    uncovered_hallmarks: list[str] = []
    research_uncovered_hallmarks: list[str] = []
    thin_evidence_hallmarks: list[str] = []
    e0_only_hallmarks: list[str] = []
    single_repo_hallmarks: list[str] = []
    e4_claimed_hallmarks: list[str] = []

    portfolio_owner_review_counts: dict[str, int] = {st: 0 for st in owner_review_statuses}
    for _, link in link_records:
        portfolio_owner_review_counts[link["owner_review_status"]] += 1

    for hallmark in scenario["hallmarks"]:
        repos_set: set[str] = set()
        non_ed_repos_set: set[str] = set()
        approaches_set: set[str] = set()
        evidence_set: set[str] = set()
        evidence_depths_set: set[str] = set()
        non_ed_depths: list[str] = []
        depth_counts: dict[str, int] = {grade: 0 for grade in evidence_depth_grades}
        review_counts: dict[str, int] = {st: 0 for st in owner_review_statuses}
        link_ids_set: set[str] = set()

        for repo, link in link_records:
            if hallmark in link["hallmarks"]:
                depth = link["evidence_depth"]
                review_st = link["owner_review_status"]
                repos_set.add(repo)
                approaches_set.add(link["approach"])
                evidence_set.add(link["evidence_level"])
                evidence_depths_set.add(depth)
                depth_counts[depth] += 1
                review_counts[review_st] += 1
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
        non_ed_repo_count = len(non_ed_repos_set)

        # Preserves settlement-004's exact thin_evidence_flag predicate.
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
        if highest_research_depth == E0_EVIDENCE_DEPTH:
            e0_only_hallmarks.append(hallmark)
        if non_ed_repo_count == 1:
            single_repo_hallmarks.append(hallmark)
        if depth_counts.get(E4_EVIDENCE_DEPTH, 0) > 0:
            e4_claimed_hallmarks.append(hallmark)

        hallmark_rows.append({
            "hallmark": hallmark,
            "covered": covered,
            "research_covered": research_covered,
            "repos": sorted(repos_set),
            "non_educational_repos": sorted(non_ed_repos_set),
            "non_educational_repo_count": non_ed_repo_count,
            "approaches": sorted(approaches_set),
            "evidence_levels": sorted(evidence_set),
            "evidence_depths": sorted(evidence_depths_set),
            "highest_evidence_depth": highest_depth,
            "highest_research_evidence_depth": highest_research_depth,
            "evidence_depth_counts": depth_counts,
            "non_educational_link_count": non_ed_link_count,
            "owner_review_status_counts": review_counts,
            "owner_review_pending_link_count": review_counts.get(OWNER_REVIEW_PENDING, 0),
            "owner_reviewed_link_count": review_counts.get(OWNER_REVIEW_REVIEWED, 0),
            "owner_review_not_applicable_link_count": review_counts.get(OWNER_REVIEW_NA, 0),
            "thin_evidence_flag": thin_flag,
            "thin_evidence_reason": thin_reason,
            "link_ids": sorted(link_ids_set),
            "linked_task_ids": sorted(linked_tasks_set),
            "lab_hours_per_week": fmt_decimal(lab_h),
            "automated_hours_per_week": fmt_decimal(auto_h),
            "crew_hours_per_week": fmt_decimal(crew_h),
            "unallocated_hours_per_week": fmt_decimal(unalloc_h),
        })

    # Step 5: 4-Scenario Counterfactual CAP-INC Simulation, Cross-Class Displacement &
    # Read-Only Least-Displacement Sensitivity.
    same_fleet_caps = _build_counterfactual_caps(cap_records, relief_sites=frozenset())
    same_fleet_core = _run_core_allocation(scenario, same_fleet_caps, task_records)

    targeted_relief_sites_list = [
        sid
        for sid in site_order
        if same_fleet_core["site_metrics_dec"][sid]["humanoid_capacity_dec"] > 0
        and same_fleet_core["site_metrics_dec"][sid]["humanoid_remaining_dec"] == 0
        and sid not in CAP_INC_EXCLUDED_SITES
    ]
    targeted_relief_sites = frozenset(targeted_relief_sites_list)
    targeted_caps = _build_counterfactual_caps(cap_records, relief_sites=targeted_relief_sites)
    targeted_core = _run_core_allocation(scenario, targeted_caps, task_records)

    full_relief_sites = frozenset(
        sid for sid in site_order if FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0)) > 0
    )
    full_caps = _build_counterfactual_caps(cap_records, relief_sites=full_relief_sites)
    full_core = _run_core_allocation(scenario, full_caps, task_records)

    scenario_runs: list[tuple[str, str, list[tuple[str, dict[str, Any]]], dict[str, Any]]] = [
        (
            "baseline_r0",
            "Unmodified 14-repo settlement-005 R0 baseline contributions (300.38001 h/wk humanoid capacity).",
            cap_records,
            baseline_core,
        ),
        (
            "post_cap_inc_same_fleet",
            "Counterfactual 4 active hardware skill unlocks (instrument_operation, planting_harvesting, liquid_handling, irrigation_maintenance excl. satellite-platform) on unchanged baseline humanoid pools (exposes exact saturated sites).",
            same_fleet_caps,
            same_fleet_core,
        ),
        (
            "post_cap_inc_targeted_fleet_relief",
            "Counterfactual 4 active hardware skill unlocks plus +1 Pocket Pal unit ONLY on sites that saturated in post_cap_inc_same_fleet (+42 h/wk gravity/terrestrial, +21 h/wk microgravity).",
            targeted_caps,
            targeted_core,
        ),
        (
            "post_cap_inc_full_fleet_relief",
            "Counterfactual 4 active hardware skill unlocks plus 8-site +1 Pocket Pal full relief (+294 h/wk / +588 kWh/wk comparison baseline matching settlement-004).",
            full_caps,
            full_core,
        ),
    ]

    counterfactual_scenarios = [
        _format_counterfactual_scenario(scenario, sname, sdesc, score, baseline_core)
        for sname, sdesc, _, score in scenario_runs
    ]

    # Targeted vs Full relief comparison.
    targeted_added_h = sum(
        (
            targeted_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            - baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            for sid in site_order
        ),
        Decimal(0),
    )
    full_added_h = sum(
        (
            full_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            - baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            for sid in site_order
        ),
        Decimal(0),
    )
    cap_saved_h = full_added_h - targeted_added_h
    cap_chg_targeted_wk = targeted_added_h * POCKET_PAL_KWH_PER_ROBOT_HOUR
    cap_chg_full_wk = full_added_h * POCKET_PAL_KWH_PER_ROBOT_HOUR
    cap_chg_saved_wk = cap_saved_h * POCKET_PAL_KWH_PER_ROBOT_HOUR
    cap_chg_saved_day = cap_chg_saved_wk / Decimal(7)
    cap_chg_saved_frac = (cap_saved_h / full_added_h) if full_added_h > 0 else Decimal(0)

    alloc_chg_targeted_wk = targeted_core["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
    alloc_chg_full_wk = full_core["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
    alloc_chg_saved_wk = alloc_chg_full_wk - alloc_chg_targeted_wk
    alloc_chg_saved_day = alloc_chg_saved_wk / Decimal(7)

    crew_freed_targeted = baseline_core["grand_crew"] - targeted_core["grand_crew"]
    crew_freed_full = baseline_core["grand_crew"] - full_core["grand_crew"]
    targeted_vs_full_comparison = {
        "targeted_relief_sites": targeted_relief_sites_list,
        "targeted_relief_hours_by_site": {
            sid: fmt_decimal(
                targeted_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
                - baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            )
            for sid in site_order
        },
        "full_relief_hours_by_site": {
            sid: fmt_decimal(
                full_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
                - baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"]
            )
            for sid in site_order
        },
        "targeted_added_capacity_hours_per_week": fmt_decimal(targeted_added_h),
        "full_added_capacity_hours_per_week": fmt_decimal(full_added_h),
        "capacity_hours_saved_per_week": fmt_decimal(cap_saved_h),
        "targeted_added_capacity_charging_kwh_per_week": fmt_decimal(cap_chg_targeted_wk),
        "full_added_capacity_charging_kwh_per_week": fmt_decimal(cap_chg_full_wk),
        "capacity_charging_savings_kwh_per_week": fmt_decimal(cap_chg_saved_wk),
        "capacity_charging_savings_kwh_per_day": fmt_decimal(cap_chg_saved_day),
        "capacity_charging_savings_fraction": fmt_decimal(cap_chg_saved_frac),
        "targeted_allocated_charging_kwh_per_week": fmt_decimal(alloc_chg_targeted_wk),
        "full_allocated_charging_kwh_per_week": fmt_decimal(alloc_chg_full_wk),
        "allocated_charging_savings_kwh_per_week": fmt_decimal(alloc_chg_saved_wk),
        "allocated_charging_savings_kwh_per_day": fmt_decimal(alloc_chg_saved_day),
        "crew_hours_freed_targeted": fmt_decimal(crew_freed_targeted),
        "crew_hours_freed_full": fmt_decimal(crew_freed_full),
        "additional_crew_hours_freed_by_full_over_targeted": fmt_decimal(
            crew_freed_full - crew_freed_targeted
        ),
        "targeted_clears_100pct_s2_overflow": targeted_core["grand_s2_cu"] == 0,
        "targeted_reaches_exact_s3_floor": (
            targeted_core["grand_crew"] == targeted_core["grand_s3_crew"]
            and targeted_core["grand_unallocated"] == 0
        ),
        "targeted_saturated_site_count": counterfactual_scenarios[2]["portfolio"]["saturated_site_count"],
        "full_saturated_site_count": counterfactual_scenarios[3]["portfolio"]["saturated_site_count"],
    }

    # Per-task counterfactual assignments (all 4 scenarios x all expanded units).
    base_unit_map = {(u["site_id"], u["task_id"]): u for u in baseline_core["allocated_units"]}
    counterfactual_task_assignments: list[dict[str, Any]] = []
    for sname, _, _, score in scenario_runs:
        for u in score["allocated_units"]:
            bu = base_unit_map[(u["site_id"], u["task_id"])]
            base_classes = sorted({a["performer_class"] for a in bu["assignments"]})
            curr_classes = sorted({a["performer_class"] for a in u["assignments"]})
            counterfactual_task_assignments.append({
                "scenario_name": sname,
                "site_id": u["site_id"],
                "task_id": u["task_id"],
                "repo": u["repo"],
                "zone_id": u["zone_id"],
                "safety_class": u["safety_class"],
                "required_skills": u["required_skills"],
                "demand_hours": fmt_decimal(u["demand_dec"]),
                "automated_hours": fmt_decimal(u["automated_dec"]),
                "crew_hours": fmt_decimal(u["crew_dec"]),
                "unallocated_hours": fmt_decimal(u["unallocated_dec"]),
                "crew_hours_freed_vs_baseline": fmt_decimal(bu["crew_dec"] - u["crew_dec"]),
                "assigned_performer_classes": curr_classes,
                "performer_class_shifted_vs_baseline": curr_classes != base_classes,
                "assignments": [
                    {
                        "capability_id": a["capability_id"],
                        "performer_class": a["performer_class"],
                        "hours": fmt_decimal(a["hours_dec"]),
                    }
                    for a in u["assignments"]
                ],
            })

    # Cross-class performer displacement measurements.
    cross_class_displacement = {
        "methodology_note": (
            "Measures hours shifted between non-crew automation classes (specifically "
            "fabrication_bay and humanoid on shared machine_maintenance tasks) under "
            "the standard (-rem_cap, cap_id) tie-breaker when humanoid pools expand. "
            "Shifting already-automated fabrication_bay tasks onto humanoid frees 0 "
            "additional crew hours while adding 2 kWh/robot-h of Pocket Pal charging load."
        ),
        "same_fleet_vs_baseline": _measure_cross_class_displacement(
            "baseline_r0", baseline_core, "post_cap_inc_same_fleet", same_fleet_core
        ),
        "targeted_relief_vs_baseline": _measure_cross_class_displacement(
            "baseline_r0", baseline_core, "post_cap_inc_targeted_fleet_relief", targeted_core
        ),
        "full_relief_vs_baseline": _measure_cross_class_displacement(
            "baseline_r0", baseline_core, "post_cap_inc_full_fleet_relief", full_core
        ),
        "targeted_relief_vs_same_fleet": _measure_cross_class_displacement(
            "post_cap_inc_same_fleet", same_fleet_core,
            "post_cap_inc_targeted_fleet_relief", targeted_core,
        ),
        "full_relief_vs_same_fleet": _measure_cross_class_displacement(
            "post_cap_inc_same_fleet", same_fleet_core,
            "post_cap_inc_full_fleet_relief", full_core,
        ),
        "full_relief_vs_targeted_relief": _measure_cross_class_displacement(
            "post_cap_inc_targeted_fleet_relief", targeted_core,
            "post_cap_inc_full_fleet_relief", full_core,
        ),
    }

    # Read-only least_displacement_sensitivity check (does NOT mutate primary allocation).
    baseline_non_hum_classes: dict[tuple[str, str], frozenset[str]] = {
        (u["site_id"], u["task_id"]): frozenset(
            a["performer_class"]
            for a in u["assignments"]
            if a["performer_class"] not in ("crew", "humanoid")
        )
        for u in baseline_core["allocated_units"]
    }

    def _run_sensitivity_variant(mode: str) -> tuple[list[dict[str, Any]], bool, bool]:
        rows: list[dict[str, Any]] = []
        all_portfolio_match = True
        all_site_match = True
        for sname, _, scaps, std_core in scenario_runs:
            sens_core = _run_core_allocation(
                scenario,
                scaps,
                task_records,
                tie_break_mode=mode,
                baseline_non_humanoid_classes=baseline_non_hum_classes,
            )
            std_freed = baseline_core["grand_crew"] - std_core["grand_crew"]
            sens_freed = baseline_core["grand_crew"] - sens_core["grand_crew"]
            p_match = sens_freed == std_freed
            s_match = all(
                sens_core["site_metrics_dec"][sid]["crew_dec"]
                == std_core["site_metrics_dec"][sid]["crew_dec"]
                for sid in site_order
            )
            all_portfolio_match = all_portfolio_match and p_match
            all_site_match = all_site_match and s_match
            disp_vs_base = _measure_cross_class_displacement(
                "baseline_r0", baseline_core, sname, sens_core
            )
            hum_saved_h = std_core["grand_by_class"]["humanoid"] - sens_core["grand_by_class"]["humanoid"]
            rows.append({
                "scenario_name": sname,
                "crew_hours": fmt_decimal(sens_core["grand_crew"]),
                "crew_hours_freed_vs_baseline": fmt_decimal(sens_freed),
                "standard_crew_hours_freed_vs_baseline": fmt_decimal(std_freed),
                "portfolio_crew_hours_freed_matches_standard": p_match,
                "per_site_crew_hours_matches_standard": s_match,
                "humanoid_allocated_hours": fmt_decimal(sens_core["grand_by_class"]["humanoid"]),
                "standard_humanoid_allocated_hours": fmt_decimal(std_core["grand_by_class"]["humanoid"]),
                "fabrication_bay_allocated_hours": fmt_decimal(
                    sens_core["grand_by_class"]["fabrication_bay"]
                ),
                "standard_fabrication_bay_allocated_hours": fmt_decimal(
                    std_core["grand_by_class"]["fabrication_bay"]
                ),
                "baseline_non_humanoid_to_humanoid_displaced_hours": disp_vs_base[
                    "total_non_humanoid_to_humanoid_hours"
                ],
                "humanoid_charging_saved_vs_standard_kwh_per_week": fmt_decimal(
                    hum_saved_h * POCKET_PAL_KWH_PER_ROBOT_HOUR
                ),
            })
        return rows, all_portfolio_match, all_site_match

    retain_rows, retain_p_match, retain_s_match = _run_sensitivity_variant(
        "retain_baseline_non_humanoid"
    )
    pref_rows, pref_p_match, pref_s_match = _run_sensitivity_variant("prefer_non_humanoid")

    least_displacement_sensitivity = {
        "read_only_sensitivity_check": True,
        "methodology_note": (
            "Read-only sensitivity check verifying that retaining fabrication_bay (and any other "
            "non-humanoid automation class) on its baseline tasks (retain_baseline_non_humanoid), "
            "or preferring stationary/specialist non-humanoid classes ahead of humanoid on all "
            "dual-eligible tasks (prefer_non_humanoid_stationary_first), yields identical "
            "per-site and portfolio crew hours freed across all 4 counterfactual scenarios while "
            "eliminating zero-benefit fabrication_bay -> humanoid displacement."
        ),
        "retain_baseline_non_humanoid": {
            "identical_portfolio_crew_hours_freed_all_scenarios": retain_p_match,
            "identical_per_site_crew_hours_all_scenarios": retain_s_match,
            "scenarios": retain_rows,
        },
        "prefer_non_humanoid_stationary_first": {
            "identical_portfolio_crew_hours_freed_all_scenarios": pref_p_match,
            "identical_per_site_crew_hours_all_scenarios": pref_s_match,
            "scenarios": pref_rows,
        },
    }

    counterfactual_block = {
        "counterfactual_simulation_only": True,
        "readiness": "R0",
        "physical_operation_authorized": False,
        "sterile_fluid_path": False,
        "gates_status": "BG-001..015 UNRESOLVED",
        "methodology_note": COUNTERFACTUAL_CAP_INC_METHODOLOGY,
        "cap_inc_hardware_skills_added": list(CAP_INC_HARDWARE_SKILLS),
        "cap_inc_excluded_sites": sorted(CAP_INC_EXCLUDED_SITES),
        "pocket_pal_kwh_per_robot_hour": fmt_decimal(POCKET_PAL_KWH_PER_ROBOT_HOUR),
        "targeted_vs_full_relief_comparison": targeted_vs_full_comparison,
        "scenarios": counterfactual_scenarios,
        "cross_class_displacement": cross_class_displacement,
        "least_displacement_sensitivity": least_displacement_sensitivity,
        "counterfactual_task_assignments": counterfactual_task_assignments,
    }

    # Step 6: Energy & Thermal Overlay + 14-Repo Deep-Space Ledger Sensitivity Delta.
    deep_space_delta = _build_deep_space_14_repo_delta(
        base_balance=base_balance,
        deep_space_ledgers=deep_space_ledgers,
        deep_space_ledgers_sha256=deep_space_ledgers_sha256,
        deep_space_ledgers_bytes=deep_space_ledgers_bytes,
        retired_repos=retired_repos,
    )

    florida_wet_base_share_pct = (
        FLORIDA_COMPOUND_MIDDAY_BASE_KWH_D / FLORIDA_CURTAILED_WET_KWH_D * Decimal(100)
    )
    florida_wet_plus1_share_pct = (
        FLORIDA_COMPOUND_MIDDAY_PLUS1_KWH_D / FLORIDA_CURTAILED_WET_KWH_D * Decimal(100)
    )
    florida_reference = {
        "site_id": "earth-surface-rural-florida",
        "source_ref": "rural-florida-agriculture:examples/settlement-005/compound-microgrid-stress.json",
        "solar_kwh_per_day": {
            "baseline_annual": fmt_decimal(FLORIDA_SOLAR_BASELINE_KWH_D),
            "wet_season_jun_sep": fmt_decimal(FLORIDA_SOLAR_WET_KWH_D),
            "dry_season_oct_may": fmt_decimal(FLORIDA_SOLAR_DRY_KWH_D),
        },
        "curtailed_solar_kwh_per_day": {
            "baseline_annual": fmt_decimal(FLORIDA_CURTAILED_BASELINE_KWH_D),
            "wet_season_jun_sep": fmt_decimal(FLORIDA_CURTAILED_WET_KWH_D),
            "dry_season_oct_may": fmt_decimal(FLORIDA_CURTAILED_DRY_KWH_D),
        },
        "compound_campus_midday_load_kwh_per_day": {
            "base_5_active_repos": fmt_decimal(FLORIDA_COMPOUND_MIDDAY_BASE_KWH_D),
            "plus1_pocket_pal_stress": fmt_decimal(FLORIDA_COMPOUND_MIDDAY_PLUS1_KWH_D),
            "wet_season_curtailed_share_pct_base": fmt_decimal(florida_wet_base_share_pct),
            "wet_season_curtailed_headroom_kwh_per_day_base": fmt_decimal(
                FLORIDA_CURTAILED_WET_KWH_D - FLORIDA_COMPOUND_MIDDAY_BASE_KWH_D
            ),
            "wet_season_curtailed_share_pct_plus1": fmt_decimal(florida_wet_plus1_share_pct),
            "wet_season_curtailed_headroom_kwh_per_day_plus1": fmt_decimal(
                FLORIDA_CURTAILED_WET_KWH_D - FLORIDA_COMPOUND_MIDDAY_PLUS1_KWH_D
            ),
            "bioprinting_workbench_daily_kwh": fmt_decimal(FLORIDA_BIOPRINTING_DAILY_KWH_D),
            "bioprinting_continuous_24h_4h_storm_outage_critical_shed_delta_kwh": fmt_decimal(
                FLORIDA_BIOPRINTING_4H_STORM_OUTAGE_KWH
            ),
            "targeted_fleet_relief_requires_plus1_unit": (
                "earth-surface-rural-florida" in targeted_relief_sites
            ),
        },
    }

    overlay_sites: list[dict[str, Any]] = []
    for sid in site_order:
        tier = site_meta[sid]["tier"]
        b_m = baseline_core["site_metrics_dec"][sid]
        s_m = same_fleet_core["site_metrics_dec"][sid]
        t_m = targeted_core["site_metrics_dec"][sid]
        f_m = full_core["site_metrics_dec"][sid]

        cap_kwh_wk = {
            "baseline_r0": b_m["humanoid_capacity_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR,
            "post_cap_inc_same_fleet": s_m["humanoid_capacity_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR,
            "post_cap_inc_targeted_fleet_relief": (
                t_m["humanoid_capacity_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
            "post_cap_inc_full_fleet_relief": (
                f_m["humanoid_capacity_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
        }
        alloc_kwh_wk = {
            "baseline_r0": b_m["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR,
            "post_cap_inc_same_fleet": (
                s_m["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
            "post_cap_inc_targeted_fleet_relief": (
                t_m["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
            "post_cap_inc_full_fleet_relief": (
                f_m["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
            ),
        }

        if tier in SETTLEMENT_002_TIERS:
            res = base_sites[sid]["resources"]
            elec_res = res["electricity_kwh_per_day"]
            e_sup = _parse_finite_number_decimal(
                elec_res["supply_total"], f"{sid}.elec.supply_total"
            )
            e_dem = _parse_finite_number_decimal(
                elec_res["demand_total"], f"{sid}.elec.demand_total"
            )
            e_net = _parse_finite_number_decimal(elec_res["net"], f"{sid}.elec.net")
            e_pruned, e_pruned_repos = _extract_pruned_settlement_002_demand(
                elec_res, retired_repos, f"{sid}.electricity_kwh_per_day"
            )
            e_adj_dem = e_dem - e_pruned
            e_adj_net = e_sup - e_adj_dem
            oce_elec_d = _extract_repo_settlement_002_demand(
                elec_res, "open-construction-equipment", f"{sid}.electricity_kwh_per_day"
            )
            s2_elec_block: dict[str, Any] = {
                "has_settlement_002_balance": True,
                "supply_kwh_per_day": fmt_decimal(e_sup),
                "frozen_demand_kwh_per_day": fmt_decimal(e_dem),
                "frozen_net_kwh_per_day": fmt_decimal(e_net),
                "pruned_retired_demand_kwh_per_day": fmt_decimal(e_pruned),
                "pruned_retired_repos": e_pruned_repos,
                "active_14_repo_adjusted_demand_kwh_per_day": fmt_decimal(e_adj_dem),
                "active_14_repo_adjusted_net_kwh_per_day": fmt_decimal(e_adj_net),
            }
            oce_ref_d: str | None = fmt_decimal(oce_elec_d)
            note = (
                "Frozen settlement-002 electrical ledger with pruned organoid-oxygen-lab and "
                "organoid-phenotyping demand isolated read-only."
                if e_pruned > 0
                else "Frozen settlement-002 electrical ledger (zero pruned retired electrical demand)."
            )
        elif sid == "earth-surface-rural-florida":
            s2_elec_block = {
                "has_settlement_002_balance": False,
                "supply_kwh_per_day": None,
                "frozen_demand_kwh_per_day": None,
                "frozen_net_kwh_per_day": None,
                "pruned_retired_demand_kwh_per_day": None,
                "pruned_retired_repos": [],
                "active_14_repo_adjusted_demand_kwh_per_day": None,
                "active_14_repo_adjusted_net_kwh_per_day": None,
            }
            oce_ref_d = fmt_decimal(OCE_TERRESTRIAL_WORKSHOP_TOTAL_KWH_D)
            note = (
                "Terrestrial rural Florida campus: solar 444/355.2/488.4 kWh/d, curtailed "
                "170.2/78.0/217.4 kWh/d, 5-repo compound midday 31.351548 kWh/d base "
                "(43.351548 +1 Pocket Pal), OCE terrestrial workshop 5.65 kWh/d; "
                "targeted relief adds 0 Pocket Pal units."
            )
        else:  # deep-space-ship
            s2_elec_block = {
                "has_settlement_002_balance": False,
                "supply_kwh_per_day": None,
                "frozen_demand_kwh_per_day": None,
                "frozen_net_kwh_per_day": None,
                "pruned_retired_demand_kwh_per_day": None,
                "pruned_retired_repos": [],
                "active_14_repo_adjusted_demand_kwh_per_day": None,
                "active_14_repo_adjusted_net_kwh_per_day": None,
            }
            oce_ref_d = None
            ds_targeted = "deep-space-ship" in targeted_relief_sites
            note = (
                f"Comparative 5/5 transit ledger anchored to orbital-station electrical "
                f"({deep_space_delta['electrical_reference_kwh_per_day']['frozen_v2']} -> "
                f"{deep_space_delta['electrical_reference_kwh_per_day']['active_14_repo']} kWh/d) and water "
                f"({deep_space_delta['water_throughput_l_per_day']['frozen_v2']} -> "
                f"{deep_space_delta['water_throughput_l_per_day']['active_14_repo']} L/d); "
                + (
                    "targeted relief adds +1 Pocket Pal unit (+21 h/wk, +42 kWh/wk)."
                    if ds_targeted
                    else "targeted relief adds 0 Pocket Pal units (0 W extra transit thermal load)."
                )
            )

        overlay_sites.append({
            "site_id": sid,
            "tier": tier,
            "settlement_002_electrical": s2_elec_block,
            "oce_workshop_reference_kwh_per_day": oce_ref_d,
            "pocket_pal_charging_kwh_per_week": {
                "capacity_envelope": {k: fmt_decimal(v) for k, v in cap_kwh_wk.items()},
                "capacity_delta_vs_baseline": {
                    k: fmt_decimal(v - cap_kwh_wk["baseline_r0"]) for k, v in cap_kwh_wk.items()
                },
                "allocated_utilization": {k: fmt_decimal(v) for k, v in alloc_kwh_wk.items()},
                "allocated_delta_vs_baseline": {
                    k: fmt_decimal(v - alloc_kwh_wk["baseline_r0"])
                    for k, v in alloc_kwh_wk.items()
                },
                "targeted_vs_full_capacity_savings_kwh_per_week": fmt_decimal(
                    cap_kwh_wk["post_cap_inc_full_fleet_relief"]
                    - cap_kwh_wk["post_cap_inc_targeted_fleet_relief"]
                ),
                "targeted_vs_full_allocated_savings_kwh_per_week": fmt_decimal(
                    alloc_kwh_wk["post_cap_inc_full_fleet_relief"]
                    - alloc_kwh_wk["post_cap_inc_targeted_fleet_relief"]
                ),
            },
            "overlay_note": note,
        })

    portfolio_pocket_pal_charging: dict[str, Any] = {}
    base_cap_chg_wk = (
        sum((baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order), Decimal(0))
        * POCKET_PAL_KWH_PER_ROBOT_HOUR
    )
    base_alloc_chg_wk = baseline_core["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
    for sname, _, _, score in scenario_runs:
        c_wk = (
            sum((score["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order), Decimal(0))
            * POCKET_PAL_KWH_PER_ROBOT_HOUR
        )
        a_wk = score["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
        portfolio_pocket_pal_charging[sname] = {
            "capacity_charging_kwh_per_week": fmt_decimal(c_wk),
            "capacity_charging_kwh_per_day": fmt_decimal(c_wk / Decimal(7)),
            "capacity_delta_vs_baseline_kwh_per_week": fmt_decimal(c_wk - base_cap_chg_wk),
            "allocated_charging_kwh_per_week": fmt_decimal(a_wk),
            "allocated_charging_kwh_per_day": fmt_decimal(a_wk / Decimal(7)),
            "allocated_delta_vs_baseline_kwh_per_week": fmt_decimal(a_wk - base_alloc_chg_wk),
        }

    energy_and_thermal_overlay = {
        "methodology_note": ENERGY_THERMAL_OVERLAY_METHODOLOGY,
        "boundary_flags": {
            "simulation_only": True,
            "readiness": "R0",
            "physical_operation_authorized": False,
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "sustainability": "not_assessed",
            "gates_status": "BG-001..015 UNRESOLVED",
        },
        "pocket_pal_kwh_per_robot_hour": fmt_decimal(POCKET_PAL_KWH_PER_ROBOT_HOUR),
        "oce_terrestrial_workshop_reference": {
            "fabrication_kwh_per_day": fmt_decimal(OCE_TERRESTRIAL_WORKSHOP_FAB_KWH_D),
            "maintenance_kwh_per_day": fmt_decimal(OCE_TERRESTRIAL_WORKSHOP_MAINT_KWH_D),
            "total_kwh_per_day": fmt_decimal(OCE_TERRESTRIAL_WORKSHOP_TOTAL_KWH_D),
            "source_ref": "open-construction-equipment:examples/settlement-002/fab-schedule.json",
        },
        "florida_seasonal_microgrid_reference": florida_reference,
        "portfolio_pocket_pal_charging": portfolio_pocket_pal_charging,
        "sites": overlay_sites,
        "deep_space_ship_14_repo_ledger_sensitivity": deep_space_delta,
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
        "retired_repos": [dict(r) for r in scenario["retired_repos"]],
        "base_balance": {
            "schema": base_balance.get("schema"),
            "scenario_id": base_balance.get("scenario_id"),
            "sha256": base_balance_sha256,
            "bytes": base_balance_bytes,
        },
        "deep_space_ledgers_source": {
            "schema": deep_space_ledgers.get("schema"),
            "path": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
            "sha256": deep_space_ledgers_sha256,
            "bytes": deep_space_ledgers_bytes,
            "frozen_unmodified": True,
        },
        "disclaimer": ALLOCATION_DISCLAIMER,
        "sustainability": "not_assessed",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "standing_gates": list(STANDING_GATES),
        "gates": all_gates,
        "contribution_count": len(contributions),
        "retired_repo_count": len(scenario["retired_repos"]),
        "live_dependency_count": live_dependency_count,
        "dangling_retired_dependency_count": dangling_retired_dependency_count,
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
                "dependency_count": len(entry["data"]["dependencies"]),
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
            "s2_or_lower_crew_and_unallocated_hours": fmt_decimal(baseline_core["grand_s2_cu"]),
            "s3_crew_hours": fmt_decimal(baseline_core["grand_s3_crew"]),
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
            "owner_review_statuses": owner_review_statuses,
            "methodology_note": LONGEVITY_COVERAGE_METHODOLOGY,
            "covered_hallmark_count": len(scenario["hallmarks"]) - len(uncovered_hallmarks),
            "research_covered_hallmark_count": (
                len(scenario["hallmarks"]) - len(research_uncovered_hallmarks)
            ),
            "thin_evidence_hallmark_count": len(thin_evidence_hallmarks),
            "e0_only_hallmark_count": len(e0_only_hallmarks),
            "single_repo_hallmark_count": len(single_repo_hallmarks),
            "e4_claimed_hallmark_count": len(e4_claimed_hallmarks),
            "uncovered_hallmarks": uncovered_hallmarks,
            "research_uncovered_hallmarks": research_uncovered_hallmarks,
            "thin_evidence_hallmarks": thin_evidence_hallmarks,
            "e0_only_hallmarks": e0_only_hallmarks,
            "single_repo_hallmarks": single_repo_hallmarks,
            "e4_claimed_hallmarks": e4_claimed_hallmarks,
            "unique_link_count": len(link_records),
            "owner_review_status_counts": portfolio_owner_review_counts,
            "owner_review_pending_link_count": portfolio_owner_review_counts.get(
                OWNER_REVIEW_PENDING, 0
            ),
            "owner_reviewed_link_count": portfolio_owner_review_counts.get(
                OWNER_REVIEW_REVIEWED, 0
            ),
            "owner_review_not_applicable_link_count": portfolio_owner_review_counts.get(
                OWNER_REVIEW_NA, 0
            ),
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
        "energy_and_thermal_overlay": energy_and_thermal_overlay,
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
        "s2_or_lower_crew_and_unallocated_hours",
        "s3_crew_hours",
        "automation_fraction",
        "crew_class_hours",
        "humanoid_hours",
        "drone_hours",
        "construction_equipment_hours",
        "fabrication_bay_hours",
        "software_agent_hours",
        "settlement_002_frozen_crosscheck_status",
        "settlement_002_adjusted_14_repo_status",
    ]
    rows: list[list[Any]] = []
    for s in report["site_summaries"]:
        by_cls = s["hours_by_performer_class"]
        cc = crosscheck_by_site[s["site_id"]]
        rows.append([
            s["site_id"],
            s["tier"],
            s["task_unit_count"],
            s["total_demand_hours"],
            s["automated_hours"],
            s["crew_hours"],
            s["unallocated_hours"],
            s["s2_or_lower_crew_and_unallocated_hours"],
            s["s3_crew_hours"],
            s["automation_fraction"],
            by_cls["crew"],
            by_cls["humanoid"],
            by_cls["drone"],
            by_cls["construction_equipment"],
            by_cls["fabrication_bay"],
            by_cls["software_agent"],
            cc["status"],
            cc["adjusted_14_repo_status"],
        ])
    return _csv_bytes(headers, rows)


def render_humanoid_skill_gaps_csv(report: dict[str, Any]) -> bytes:
    """Render ``humanoid-skill-gaps.csv`` (LF, ranked)."""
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
        "owner_review_pending_link_count",
        "owner_reviewed_link_count",
        "owner_review_not_applicable_link_count",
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
            h["non_educational_repo_count"],
            ";".join(h["non_educational_repos"]),
            ";".join(h["approaches"]),
            ";".join(h["evidence_levels"]),
            ";".join(h["evidence_depths"]),
            h["highest_evidence_depth"] or "",
            h["highest_research_evidence_depth"] or "",
            h["non_educational_link_count"],
            *[h["evidence_depth_counts"][g] for g in grades],
            h["owner_review_pending_link_count"],
            h["owner_reviewed_link_count"],
            h["owner_review_not_applicable_link_count"],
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
    """Render ``counterfactual-cap-inc.csv`` (LF, 4 scenarios x (9 sites + PORTFOLIO_TOTAL))."""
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
        "s2_or_lower_crew_and_unallocated_hours",
        "s3_crew_hours",
        "automation_fraction",
        "humanoid_capacity_hours",
        "humanoid_added_capacity_hours_vs_baseline",
        "humanoid_allocated_hours",
        "humanoid_remaining_hours",
        "humanoid_saturated",
        "fabrication_bay_allocated_hours",
        "pocket_pal_capacity_charging_kwh_per_week",
        "pocket_pal_allocated_charging_kwh_per_week",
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
                s["s2_or_lower_crew_and_unallocated_hours"],
                s["s3_crew_hours"],
                s["automation_fraction"],
                s["humanoid_capacity_hours"],
                s["humanoid_added_capacity_hours_vs_baseline"],
                s["humanoid_allocated_hours"],
                s["humanoid_remaining_hours"],
                "true" if s["humanoid_saturated"] else "false",
                s["fabrication_bay_allocated_hours"],
                s["pocket_pal_capacity_charging_kwh_per_week"],
                s["pocket_pal_allocated_charging_kwh_per_week"],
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
            p["s2_or_lower_crew_and_unallocated_hours"],
            p["s3_crew_hours"],
            p["automation_fraction"],
            p["humanoid_capacity_hours"],
            p["humanoid_added_capacity_hours_vs_baseline"],
            p["humanoid_allocated_hours"],
            p["humanoid_remaining_hours"],
            str(p["saturated_site_count"]),
            p["hours_by_performer_class"]["fabrication_bay"],
            p["pocket_pal_capacity_charging_kwh_per_week"],
            p["pocket_pal_allocated_charging_kwh_per_week"],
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


def render_counterfactual_task_assignments_csv(report: dict[str, Any]) -> bytes:
    """Render ``counterfactual-task-assignments.csv`` (LF, 4 scenarios x all task units)."""
    cf = report["counterfactual_cap_inc_simulation"]
    sim_only = "true" if cf["counterfactual_simulation_only"] else "false"
    readiness = cf["readiness"]
    phys_auth = "true" if cf["physical_operation_authorized"] else "false"
    sterile_path = "true" if cf["sterile_fluid_path"] else "false"
    headers = [
        "scenario_name",
        "site_id",
        "task_id",
        "repo",
        "zone_id",
        "safety_class",
        "required_skills",
        "demand_hours",
        "automated_hours",
        "crew_hours",
        "unallocated_hours",
        "crew_hours_freed_vs_baseline",
        "assigned_performer_classes",
        "assigned_capabilities",
        "performer_class_shifted_vs_baseline",
        "counterfactual_simulation_only",
        "readiness",
        "physical_operation_authorized",
        "sterile_fluid_path",
    ]
    rows: list[list[Any]] = []
    for item in cf["counterfactual_task_assignments"]:
        assigns = item["assignments"]
        rows.append([
            item["scenario_name"],
            item["site_id"],
            item["task_id"],
            item["repo"],
            item["zone_id"],
            item["safety_class"],
            ";".join(item["required_skills"]),
            item["demand_hours"],
            item["automated_hours"],
            item["crew_hours"],
            item["unallocated_hours"],
            item["crew_hours_freed_vs_baseline"],
            ";".join(item["assigned_performer_classes"]),
            ";".join(f"{a['capability_id']}={a['hours']}" for a in assigns),
            "true" if item["performer_class_shifted_vs_baseline"] else "false",
            sim_only,
            readiness,
            phys_auth,
            sterile_path,
        ])
    return _csv_bytes(headers, rows)


def render_energy_thermal_overlay_csv(report: dict[str, Any]) -> bytes:
    """Render ``energy-thermal-overlay.csv`` (LF, 9 sites + PORTFOLIO_TOTAL)."""
    ov = report["energy_and_thermal_overlay"]
    fl = ov["florida_seasonal_microgrid_reference"]
    ds = ov["deep_space_ship_14_repo_ledger_sensitivity"]
    ds_rad_by_k = {r["sink_temperature_k"]: r for r in ds["ledger_1_radiator_sensitivity"]}
    pp_tot = ov["portfolio_pocket_pal_charging"]

    headers = [
        "site_id",
        "tier",
        "settlement_002_elec_supply_kwh_d",
        "settlement_002_elec_demand_kwh_d",
        "settlement_002_elec_net_kwh_d",
        "pruned_retired_elec_demand_kwh_d",
        "adjusted_14_repo_elec_demand_kwh_d",
        "adjusted_14_repo_elec_net_kwh_d",
        "oce_workshop_ref_kwh_d",
        "florida_solar_baseline_kwh_d",
        "florida_solar_wet_kwh_d",
        "florida_solar_dry_kwh_d",
        "florida_curtailed_baseline_kwh_d",
        "florida_curtailed_wet_kwh_d",
        "florida_curtailed_dry_kwh_d",
        "florida_compound_midday_base_kwh_d",
        "florida_compound_midday_plus1_kwh_d",
        "pocket_pal_cap_kwh_wk_baseline",
        "pocket_pal_cap_kwh_wk_same_fleet",
        "pocket_pal_cap_kwh_wk_targeted",
        "pocket_pal_cap_kwh_wk_full",
        "pocket_pal_alloc_kwh_wk_baseline",
        "pocket_pal_alloc_kwh_wk_same_fleet",
        "pocket_pal_alloc_kwh_wk_targeted",
        "pocket_pal_alloc_kwh_wk_full",
        "pocket_pal_targeted_vs_full_cap_savings_kwh_wk",
        "pocket_pal_targeted_vs_full_alloc_savings_kwh_wk",
        "deep_space_primary_heat_kw_v2",
        "deep_space_primary_heat_kw_14_repo",
        "deep_space_aug_heat_kw_v2",
        "deep_space_aug_heat_kw_14_repo",
        "deep_space_water_l_d_v2",
        "deep_space_water_l_d_14_repo",
        "deep_space_margin_50k_primary_kw_14_repo",
        "deep_space_margin_50k_aug_kw_14_repo",
        "deep_space_margin_200k_primary_kw_14_repo",
        "deep_space_margin_200k_aug_kw_14_repo",
        "deep_space_margin_240k_primary_kw_14_repo",
        "deep_space_margin_240k_aug_kw_14_repo",
        "overlay_note",
    ]
    rows: list[list[Any]] = []
    for s in ov["sites"]:
        sid = s["site_id"]
        e = s["settlement_002_electrical"]
        pp = s["pocket_pal_charging_kwh_per_week"]
        cap = pp["capacity_envelope"]
        alloc_c = pp["allocated_utilization"]
        is_fl = sid == "earth-surface-rural-florida"
        is_ds = sid == "deep-space-ship"
        rows.append([
            sid,
            s["tier"],
            e["supply_kwh_per_day"] if e["supply_kwh_per_day"] is not None else "",
            e["frozen_demand_kwh_per_day"] if e["frozen_demand_kwh_per_day"] is not None else "",
            e["frozen_net_kwh_per_day"] if e["frozen_net_kwh_per_day"] is not None else "",
            e["pruned_retired_demand_kwh_per_day"] if e["pruned_retired_demand_kwh_per_day"] is not None else "",
            e["active_14_repo_adjusted_demand_kwh_per_day"] if e["active_14_repo_adjusted_demand_kwh_per_day"] is not None else "",
            e["active_14_repo_adjusted_net_kwh_per_day"] if e["active_14_repo_adjusted_net_kwh_per_day"] is not None else "",
            s["oce_workshop_reference_kwh_per_day"] if s["oce_workshop_reference_kwh_per_day"] is not None else "",
            fl["solar_kwh_per_day"]["baseline_annual"] if is_fl else "",
            fl["solar_kwh_per_day"]["wet_season_jun_sep"] if is_fl else "",
            fl["solar_kwh_per_day"]["dry_season_oct_may"] if is_fl else "",
            fl["curtailed_solar_kwh_per_day"]["baseline_annual"] if is_fl else "",
            fl["curtailed_solar_kwh_per_day"]["wet_season_jun_sep"] if is_fl else "",
            fl["curtailed_solar_kwh_per_day"]["dry_season_oct_may"] if is_fl else "",
            fl["compound_campus_midday_load_kwh_per_day"]["base_5_active_repos"] if is_fl else "",
            fl["compound_campus_midday_load_kwh_per_day"]["plus1_pocket_pal_stress"] if is_fl else "",
            cap["baseline_r0"],
            cap["post_cap_inc_same_fleet"],
            cap["post_cap_inc_targeted_fleet_relief"],
            cap["post_cap_inc_full_fleet_relief"],
            alloc_c["baseline_r0"],
            alloc_c["post_cap_inc_same_fleet"],
            alloc_c["post_cap_inc_targeted_fleet_relief"],
            alloc_c["post_cap_inc_full_fleet_relief"],
            pp["targeted_vs_full_capacity_savings_kwh_per_week"],
            pp["targeted_vs_full_allocated_savings_kwh_per_week"],
            ds["primary_heat_load_kw"]["frozen_v2"] if is_ds else "",
            ds["primary_heat_load_kw"]["active_14_repo"] if is_ds else "",
            ds["augmented_heat_load_with_l4_kw"]["frozen_v2"] if is_ds else "",
            ds["augmented_heat_load_with_l4_kw"]["active_14_repo"] if is_ds else "",
            ds["water_throughput_l_per_day"]["frozen_v2"] if is_ds else "",
            ds["water_throughput_l_per_day"]["active_14_repo"] if is_ds else "",
            ds_rad_by_k["50"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["50"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["200"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["200"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["240"]["primary_without_l4"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["240"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            s["overlay_note"],
        ])

    cmp = report["counterfactual_cap_inc_simulation"]["targeted_vs_full_relief_comparison"]
    rows.append([
        "PORTFOLIO_TOTAL",
        "portfolio_total",
        "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        pp_tot["baseline_r0"]["capacity_charging_kwh_per_week"],
        pp_tot["post_cap_inc_same_fleet"]["capacity_charging_kwh_per_week"],
        pp_tot["post_cap_inc_targeted_fleet_relief"]["capacity_charging_kwh_per_week"],
        pp_tot["post_cap_inc_full_fleet_relief"]["capacity_charging_kwh_per_week"],
        pp_tot["baseline_r0"]["allocated_charging_kwh_per_week"],
        pp_tot["post_cap_inc_same_fleet"]["allocated_charging_kwh_per_week"],
        pp_tot["post_cap_inc_targeted_fleet_relief"]["allocated_charging_kwh_per_week"],
        pp_tot["post_cap_inc_full_fleet_relief"]["allocated_charging_kwh_per_week"],
        cmp["capacity_charging_savings_kwh_per_week"],
        cmp["allocated_charging_savings_kwh_per_week"],
        "", "", "", "", "", "", "", "", "", "", "", "",
        "Portfolio sum for Pocket Pal charging only; site-specific electrical/thermal ledgers are never summed across incompatible site envelopes.",
    ])
    return _csv_bytes(headers, rows)


def render_allocation_markdown(report: dict[str, Any]) -> bytes:
    """Render ``allocation-report.md`` covering all settlement-005 tables and boundaries."""
    totals = report["totals"]
    crosscheck_by_site = {c["site_id"]: c for c in report["settlement_002_crosscheck"]}
    gaps_block = report["humanoid_skill_gaps"]
    longevity = report["longevity_coverage"]
    cf = report["counterfactual_cap_inc_simulation"]
    cmp = cf["targeted_vs_full_relief_comparison"]
    disp = cf["cross_class_displacement"]
    lds = cf["least_displacement_sensitivity"]
    ov = report["energy_and_thermal_overlay"]
    fl = ov["florida_seasonal_microgrid_reference"]
    ds = ov["deep_space_ship_14_repo_ledger_sensitivity"]

    lines: list[str] = [
        f"# Settlement-005 Operations, Longevity, Counterfactual CAP-INC & Energy/Thermal Report — `{report['scenario_id']}`",
        "",
        "> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**",
        "> All weekly task hours, performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,",
        "> dual `settlement-002` crosschecks, energy/thermal overlays, deep-space Ledger 1/2/4 sensitivity deltas,",
        "> and longevity `evidence_depth` / `owner_review_status` annotations are synthetic and illustrative.",
        "> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**,",
        "> `physical_flight_ready` remains **`false`**, `habitability_assessed` remains **`false`**,",
        "> `sterile_fluid_path` remains **`false`**, and all hardware remains **R0 / simulation-only**",
        "> (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol, therapeutic,",
        "> habitation, life-support, agronomic, electrical, fabrication, or construction readiness is claimed.",
        "",
        "## Scenario & Input Provenance",
        "",
        f"- **Schema:** `{report['schema']}`",
        f"- **Scenario ID:** `{report['scenario_id']}` (`horizon: {report['horizon']}`)",
        f"- **Scenario SHA-256:** `{report['scenario_sha256']}`",
        f"- **Base scenario (`{report['base_scenario']['scenario_id']}`) SHA-256:** `{report['base_scenario']['sha256']}` (allocation: `{report['base_scenario']['allocation_sha256']}`)",
        f"- **Base balance (`settlement-002`) SHA-256:** `{report['base_balance']['sha256']}` (read-only, unmodified)",
        f"- **Frozen deep-space ledgers (`deep-space-ship-ledgers/2`) SHA-256:** `{report['deep_space_ledgers_source']['sha256']}` (read-only, unmodified)",
        f"- **Active contributions validated:** {report['contribution_count']} (retired repos pinned read-only: {report['retired_repo_count']}; live dependencies: {report['live_dependency_count']}; dangling retired-repo dependencies: {report['dangling_retired_dependency_count']})",
        f"- **Sites:** {totals['site_count']} | **Task definitions:** {totals['task_definition_count']} | **Expanded `(task, site)` units:** {totals['task_unit_count']}",
        f"- **Capabilities:** {totals['capability_count']} | **Longevity links:** {totals['longevity_link_count']}",
        f"- **Total weekly demand:** `{totals['total_demand_hours']}` h/wk "
        f"(automated: `{totals['automated_hours']}` h/wk, crew: `{totals['crew_hours']}` h/wk "
        f"[`<= S2`: `{totals['s2_or_lower_crew_and_unallocated_hours']}`, `S3` floor: `{totals['s3_crew_hours']}`], "
        f"unallocated: `{totals['unallocated_hours']}` h/wk, "
        f"automation fraction: `{totals['automation_fraction']}`)",
        "",
        "## Per-Site Baseline Allocation Summary (`baseline_r0`)",
        "",
        "| Site | Tier | Units | Demand (h/wk) | Automated (h/wk) | Crew (h/wk) | `<= S2` Crew | `S3` Floor | Unalloc | Auto Frac | Frozen `s002` | Adjusted 14-Repo `s002` |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for s in report["site_summaries"]:
        cc = crosscheck_by_site[s["site_id"]]
        lines.append(
            f"| `{s['site_id']}` | `{s['tier']}` | {s['task_unit_count']} | "
            f"{s['total_demand_hours']} | {s['automated_hours']} | {s['crew_hours']} | "
            f"{s['s2_or_lower_crew_and_unallocated_hours']} | {s['s3_crew_hours']} | "
            f"{s['unallocated_hours']} | {s['automation_fraction']} | `{cc['status']}` | `{cc['adjusted_14_repo_status']}` |"
        )

    lines.extend([
        "",
        "### Weekly Hours by Performer Class (`baseline_r0`)",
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
        f"- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** `{gaps_block['unique_s2_and_below_crew_and_unallocated_hours_per_week']}` h/wk",
        f"- **Non-disjoint sum across ranked prerequisite skills:** `{gaps_block['non_disjoint_gap_sum_hours_per_week']}` h/wk",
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
        "## Dual `settlement-002` Baseline Crosscheck",
        "",
        "Preserves frozen `settlement-002` net weekly surpluses (`robot_hours_per_day.net × 7` and "
        "`crew_hours_per_day.net × 7`) verbatim alongside `active_14_repo_adjusted_surplus` "
        "(adding back frozen `settlement-002` demand of pruned `organoid-phenotyping` without "
        "mutating `examples/settlement-002/*`).",
        "",
        "| Site | Alloc Hum (h/wk) | Frozen Robot Surplus | Frozen Exceeds? | Pruned `s002` Robot Demand | Adjusted 14-Repo Robot Surplus | Adjusted Exceeds? | Alloc Crew | Frozen / Adjusted Crew Surplus |",
        "| --- | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: |",
    ])
    for c in report["settlement_002_crosscheck"]:
        fr = c["frozen_settlement_002_surplus"]
        ad = c["active_14_repo_adjusted_surplus"]
        f_rob = fr["baseline_robot_surplus_hours_per_week"] if fr["baseline_robot_surplus_hours_per_week"] is not None else "n/a"
        f_ex = "n/a" if fr["humanoid_exceeds_settlement_002_surplus"] is None else f"`{str(fr['humanoid_exceeds_settlement_002_surplus']).lower()}`"
        p_rob = ad["pruned_settlement_002_robot_demand_hours_per_week"] if ad["pruned_settlement_002_robot_demand_hours_per_week"] is not None else "n/a"
        a_rob = ad["adjusted_robot_surplus_hours_per_week"] if ad["adjusted_robot_surplus_hours_per_week"] is not None else "n/a"
        a_ex = "n/a" if ad["humanoid_exceeds_adjusted_surplus"] is None else f"`{str(ad['humanoid_exceeds_adjusted_surplus']).lower()}`"
        c_pair = (
            f"{fr['baseline_crew_surplus_hours_per_week']} / {ad['adjusted_crew_surplus_hours_per_week']}"
            if fr["baseline_crew_surplus_hours_per_week"] is not None
            else "n/a"
        )
        lines.append(
            f"| `{c['site_id']}` | {c['allocated_humanoid_hours_per_week']} | {f_rob} | {f_ex} | "
            f"{p_rob} | {a_rob} | {a_ex} | {c['allocated_crew_hours_per_week']} | {c_pair} |"
        )

    lines.extend([
        "",
        "## Counterfactual `CAP-INC` 4-Scenario Simulation (Simulation-Only / R0)",
        "",
        f"> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness={cf['readiness']}`, "
        f"`physical_operation_authorized=false`, `sterile_fluid_path=false`, `gates_status={cf['gates_status']}`.",
        f"> {cf['methodology_note']}",
        "",
        "### Portfolio Summary Across All 4 Scenarios",
        "",
        "| Scenario | Automated (h/wk) | Crew (h/wk) | `<= S2` Rem | Auto Frac | Humanoid Alloc / Cap (h/wk) | Fab Bay (h/wk) | Crew Freed (h/wk) | Sat Sites | Pocket Pal Cap / Alloc (kWh/wk) | Unique Longevity Auto Frac |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for sc in cf["scenarios"]:
        p = sc["portfolio"]
        lines.append(
            f"| `{sc['scenario_name']}` | {p['automated_hours']} | {p['crew_hours']} | "
            f"{p['s2_or_lower_crew_and_unallocated_hours']} | {p['automation_fraction']} | "
            f"{p['humanoid_allocated_hours']} / {p['humanoid_capacity_hours']} | "
            f"{p['hours_by_performer_class']['fabrication_bay']} | "
            f"{p['crew_hours_freed_vs_baseline']} | {p['saturated_site_count']} | "
            f"{p['pocket_pal_capacity_charging_kwh_per_week']} / {p['pocket_pal_allocated_charging_kwh_per_week']} | "
            f"{p['unique_longevity_automation_fraction']} |"
        )

    sc_by_name = {sc["scenario_name"]: sc for sc in cf["scenarios"]}
    s_base = {r["site_id"]: r for r in sc_by_name["baseline_r0"]["sites"]}
    s_same = {r["site_id"]: r for r in sc_by_name["post_cap_inc_same_fleet"]["sites"]}
    s_targ = {r["site_id"]: r for r in sc_by_name["post_cap_inc_targeted_fleet_relief"]["sites"]}
    s_full = {r["site_id"]: r for r in sc_by_name["post_cap_inc_full_fleet_relief"]["sites"]}
    lines.extend([
        "",
        "### Per-Site Counterfactual Comparison (All 4 Scenarios)",
        "",
        "| Site | Demand (h/wk) | Baseline Auto Frac | Same-Fleet (`<=S2` rem, Hum Alloc/Cap, Sat?) | Targeted Relief (`<=S2` rem, Hum Alloc/Cap, Sat?) | Full Relief (`<=S2` rem, Hum Alloc/Cap, Sat?) | Crew Freed Same / Targeted / Full |",
        "| --- | ---: | ---: | --- | --- | --- | ---: |",
    ])
    for s in report["site_summaries"]:
        sid = s["site_id"]
        rb, rs, rt, rf = s_base[sid], s_same[sid], s_targ[sid], s_full[sid]
        sat_s = "SAT" if rs["humanoid_saturated"] else "ok"
        sat_t = "SAT" if rt["humanoid_saturated"] else "ok"
        sat_f = "SAT" if rf["humanoid_saturated"] else "ok"
        lines.append(
            f"| `{sid}` | {rb['total_demand_hours']} | {rb['automation_fraction']} | "
            f"`{rs['s2_or_lower_crew_and_unallocated_hours']}`, `{rs['humanoid_allocated_hours']}/{rs['humanoid_capacity_hours']}`, {sat_s} | "
            f"`{rt['s2_or_lower_crew_and_unallocated_hours']}`, `{rt['humanoid_allocated_hours']}/{rt['humanoid_capacity_hours']}`, {sat_t} | "
            f"`{rf['s2_or_lower_crew_and_unallocated_hours']}`, `{rf['humanoid_allocated_hours']}/{rf['humanoid_capacity_hours']}`, {sat_f} | "
            f"{rs['crew_hours_freed_vs_baseline']} / {rt['crew_hours_freed_vs_baseline']} / {rf['crew_hours_freed_vs_baseline']} |"
        )

    lines.extend([
        "",
        "### Targeted 3-Site Relief vs Full 8-Site Relief",
        "",
        f"- **Saturated sites in `post_cap_inc_same_fleet`:** "
        + (", ".join(f"`{s}`" for s in cmp["targeted_relief_sites"]) or "none"),
        f"- **Added Pocket Pal capacity:** targeted `{cmp['targeted_added_capacity_hours_per_week']}` h/wk (`{cmp['targeted_added_capacity_charging_kwh_per_week']}` kWh/wk) vs full `{cmp['full_added_capacity_hours_per_week']}` h/wk (`{cmp['full_added_capacity_charging_kwh_per_week']}` kWh/wk) -> **saves `{cmp['capacity_hours_saved_per_week']}` h/wk (`{cmp['capacity_charging_savings_kwh_per_week']}` kWh/wk = `{cmp['capacity_charging_savings_kwh_per_day']}` kWh/d; fraction `{cmp['capacity_charging_savings_fraction']}`)**.",
        f"- **Allocated Pocket Pal charging:** targeted `{cmp['targeted_allocated_charging_kwh_per_week']}` kWh/wk vs full `{cmp['full_allocated_charging_kwh_per_week']}` kWh/wk -> **saves `{cmp['allocated_charging_savings_kwh_per_week']}` kWh/wk (`{cmp['allocated_charging_savings_kwh_per_day']}` kWh/d)** with **0 additional crew hours freed** (`{cmp['crew_hours_freed_targeted']}` vs `{cmp['crew_hours_freed_full']}` h/wk; `<= S2` cleared: `{str(cmp['targeted_clears_100pct_s2_overflow']).lower()}`; exact `S3` floor: `{str(cmp['targeted_reaches_exact_s3_floor']).lower()}`; saturated sites: `{cmp['targeted_saturated_site_count']}`).",
        "",
        "### Cross-Class Performer Displacement & Read-Only Least-Displacement Sensitivity",
        "",
        f"- **`post_cap_inc_targeted_fleet_relief` vs `post_cap_inc_same_fleet`:** `{disp['targeted_relief_vs_same_fleet']['fabrication_bay_to_humanoid_hours']}` h/wk shifts `fabrication_bay -> humanoid` (`+0` additional crew hours freed; `+{disp['targeted_relief_vs_same_fleet']['pocket_pal_charging_added_by_displacement_kwh_per_week']}` kWh/wk charging).",
        f"- **`post_cap_inc_full_fleet_relief` vs `baseline_r0`:** `{disp['full_relief_vs_baseline']['fabrication_bay_to_humanoid_hours']}` h/wk of baseline `fabrication_bay` work shifts to `humanoid` (`+0` additional crew hours freed).",
        f"- **`post_cap_inc_full_fleet_relief` vs `post_cap_inc_targeted_fleet_relief`:** `{disp['full_relief_vs_targeted_relief']['fabrication_bay_to_humanoid_hours']}` h/wk shifts `fabrication_bay -> humanoid` (`+0` additional crew hours freed; `+{disp['full_relief_vs_targeted_relief']['pocket_pal_charging_added_by_displacement_kwh_per_week']}` kWh/wk charging).",
        f"- **Read-only `least_displacement_sensitivity` (`retain_baseline_non_humanoid`):** `identical_portfolio_crew_hours_freed_all_scenarios={str(lds['retain_baseline_non_humanoid']['identical_portfolio_crew_hours_freed_all_scenarios']).lower()}`, `identical_per_site_crew_hours_all_scenarios={str(lds['retain_baseline_non_humanoid']['identical_per_site_crew_hours_all_scenarios']).lower()}`.",
        "",
        "| Sensitivity Mode / Scenario | Crew Freed (h/wk) | Matches Standard? | Humanoid Alloc (Sens / Std) | Fab Bay Alloc (Sens / Std) | Baseline Non-Hum -> Hum Displaced | Charging Saved vs Std (kWh/wk) |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    for row in lds["retain_baseline_non_humanoid"]["scenarios"]:
        lines.append(
            f"| `retain_baseline:{row['scenario_name']}` | {row['crew_hours_freed_vs_baseline']} | "
            f"`{str(row['per_site_crew_hours_matches_standard']).lower()}` | "
            f"{row['humanoid_allocated_hours']} / {row['standard_humanoid_allocated_hours']} | "
            f"{row['fabrication_bay_allocated_hours']} / {row['standard_fabrication_bay_allocated_hours']} | "
            f"{row['baseline_non_humanoid_to_humanoid_displaced_hours']} | "
            f"{row['humanoid_charging_saved_vs_standard_kwh_per_week']} |"
        )

    lines.extend([
        "",
        "## Energy & Thermal Overlay + 14-Repo Deep-Space Ledger Sensitivity Delta",
        "",
        f"- **Florida seasonal solar / curtailed solar:** `{fl['solar_kwh_per_day']['baseline_annual']}` / `{fl['solar_kwh_per_day']['wet_season_jun_sep']}` / `{fl['solar_kwh_per_day']['dry_season_oct_may']}` kWh/d solar; `{fl['curtailed_solar_kwh_per_day']['baseline_annual']}` / `{fl['curtailed_solar_kwh_per_day']['wet_season_jun_sep']}` / `{fl['curtailed_solar_kwh_per_day']['dry_season_oct_may']}` kWh/d curtailed.",
        f"- **Florida 5-repo compound campus midday load:** `{fl['compound_campus_midday_load_kwh_per_day']['base_5_active_repos']}` kWh/d base (`{fl['compound_campus_midday_load_kwh_per_day']['wet_season_curtailed_share_pct_base']}%` of wet-season `78` kWh/d curtailed; headroom `{fl['compound_campus_midday_load_kwh_per_day']['wet_season_curtailed_headroom_kwh_per_day_base']}` kWh/d) vs `{fl['compound_campus_midday_load_kwh_per_day']['plus1_pocket_pal_stress']}` kWh/d `+1` Pocket Pal (`{fl['compound_campus_midday_load_kwh_per_day']['wet_season_curtailed_share_pct_plus1']}%`, headroom `{fl['compound_campus_midday_load_kwh_per_day']['wet_season_curtailed_headroom_kwh_per_day_plus1']}` kWh/d); continuous 24h `bioprinting-workbench` adds `+{fl['compound_campus_midday_load_kwh_per_day']['bioprinting_continuous_24h_4h_storm_outage_critical_shed_delta_kwh']}` kWh during the 4h storm outage.",
        f"- **OCE terrestrial workshop reference:** `{ov['oce_terrestrial_workshop_reference']['total_kwh_per_day']}` kWh/d (`{ov['oce_terrestrial_workshop_reference']['fabrication_kwh_per_day']}` fab + `{ov['oce_terrestrial_workshop_reference']['maintenance_kwh_per_day']}` maint).",
        f"- **`deep-space-ship` 14-repo Ledger 1/2/4 sensitivity delta (frozen `deep-space-ship-ledgers-v2.json` unmodified, `physical_flight_ready=false`, `habitability_assessed=false`):**",
        f"  - Electrical ref: `{ds['electrical_reference_kwh_per_day']['frozen_v2']}` -> `{ds['electrical_reference_kwh_per_day']['active_14_repo']}` kWh/d (`{ds['electrical_reference_kwh_per_day']['delta']}` kWh/d)",
        f"  - Primary heat load: `{ds['primary_heat_load_kw']['frozen_v2']}` -> `{ds['primary_heat_load_kw']['active_14_repo']}` kW (`{ds['primary_heat_load_kw']['delta']}` kW)",
        f"  - Ledger 4 microgravity ECLSS overhead: `{ds['ledger_4_microgravity_eclss_overhead']['frozen_v2_total_kw']}` -> `{ds['ledger_4_microgravity_eclss_overhead']['active_14_repo_total_kw']}` kW; augmented heat load: `{ds['augmented_heat_load_with_l4_kw']['frozen_v2']}` -> `{ds['augmented_heat_load_with_l4_kw']['active_14_repo']}` kW",
        f"  - Water throughput: `{ds['water_throughput_l_per_day']['frozen_v2']}` -> `{ds['water_throughput_l_per_day']['active_14_repo']}` L/d (`{ds['water_throughput_l_per_day']['delta']}` L/d); {ds['nominal_partial_closure_endurance_note']}",
        "",
        "| `T_sink` (K) | `Q_rej` at 50 m² (kW) | Primary `A_req` v2 -> 14-repo (m²) | Primary Margin v2 -> 14-repo (kW) | +L4 `A_req` v2 -> 14-repo (m²) | +L4 Margin v2 -> 14-repo (kW) |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in ds["ledger_1_radiator_sensitivity"]:
        pr = r["primary_without_l4"]
        ag = r["augmented_with_l4_overhead"]
        lines.append(
            f"| {r['sink_temperature_k']} | {r['nominal_50m2_rejected_kw']} | "
            f"{pr['frozen_v2_required_area_m2']} -> {pr['active_14_repo_required_area_m2']} | "
            f"{pr['frozen_v2_nominal_margin_kw']} -> {pr['active_14_repo_nominal_margin_kw']} | "
            f"{ag['frozen_v2_required_area_m2']} -> {ag['active_14_repo_required_area_m2']} | "
            f"{ag['frozen_v2_nominal_margin_kw']} -> {ag['active_14_repo_nominal_margin_kw']} |"
        )

    uncov_str = ", ".join(f"`{h}`" for h in longevity["uncovered_hallmarks"]) or "none"
    thin_str = ", ".join(f"`{h}`" for h in longevity["thin_evidence_hallmarks"]) or "none"
    e0_str = ", ".join(f"`{h}`" for h in longevity["e0_only_hallmarks"]) or "none"
    sr_str = ", ".join(f"`{h}`" for h in longevity["single_repo_hallmarks"]) or "none"
    e4_str = ", ".join(f"`{h}`" for h in longevity["e4_claimed_hallmarks"]) or "none"

    lines.extend([
        "",
        "## 12-Hallmark Longevity Evidence-Depth & Owner-Review Audit",
        "",
        f"- **Citation:** {longevity['hallmarks_citation']}",
        f"- **Covered / research-covered hallmarks:** {longevity['covered_hallmark_count']}/12 covered, {longevity['research_covered_hallmark_count']}/12 research-covered (uncovered: {uncov_str})",
        f"- **Thin-evidence hallmarks ({longevity['thin_evidence_hallmark_count']}/12, `settlement-004` predicate preserved):** {thin_str}",
        f"- **Key evidence-depth invariants:** `E0`-only hallmarks: {longevity['e0_only_hallmark_count']}/12 ({e0_str}) | single-repo hallmarks: {longevity['single_repo_hallmark_count']}/12 ({sr_str}) | `E4_human_or_lifespan` claimed: {longevity['e4_claimed_hallmark_count']}/12 ({e4_str})",
        f"- **Unique longevity links ({longevity['unique_link_count']} total) by `owner_review_status`:** `pending={longevity['owner_review_pending_link_count']}`, `reviewed_with_claim_limits={longevity['owner_reviewed_link_count']}`, `not_applicable_synthetic_or_curriculum={longevity['owner_review_not_applicable_link_count']}`",
        f"- **Unique longevity-linked task hours:** `{longevity['unique_longevity_task_hours_per_week']}` h/wk (automated: `{longevity['unique_longevity_automated_hours_per_week']}`, crew: `{longevity['unique_longevity_crew_hours_per_week']}`, `<= S2` crew: `{longevity['unique_longevity_s2_or_lower_crew_hours_per_week']}`)",
        "",
        "| Hallmark | Non-Ed Links | Non-Ed Repos | Highest Research Depth | Thin? | Pending / Reviewed | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for h in longevity["hallmarks"]:
        hi_r = f"`{h['highest_research_evidence_depth']}`" if h["highest_research_evidence_depth"] else "—"
        lines.append(
            f"| `{h['hallmark']}` | {h['non_educational_link_count']} | {h['non_educational_repo_count']} | "
            f"{hi_r} | `{'true' if h['thin_evidence_flag'] else 'false'}` | "
            f"{h['owner_review_pending_link_count']} / {h['owner_reviewed_link_count']} | "
            f"{h['lab_hours_per_week']} | {h['automated_hours_per_week']} | {h['crew_hours_per_week']} |"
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
        f"all {report['contribution_count']} active contributing repositories) is preserved in `allocation.json`."
    )
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def render_allocation_bundle(report: dict[str, Any]) -> dict[str, bytes]:
    """Render all 9 deterministic allocation artifacts as UTF-8 LF byte blobs."""
    return {
        "allocation.json": canonical_json_bytes(report),
        "task-assignments.csv": render_task_assignments_csv(report),
        "site-summary.csv": render_site_summary_csv(report),
        "humanoid-skill-gaps.csv": render_humanoid_skill_gaps_csv(report),
        "longevity-coverage.csv": render_longevity_coverage_csv(report),
        "counterfactual-cap-inc.csv": render_counterfactual_cap_inc_csv(report),
        "counterfactual-task-assignments.csv": render_counterfactual_task_assignments_csv(report),
        "energy-thermal-overlay.csv": render_energy_thermal_overlay_csv(report),
        "allocation-report.md": render_allocation_markdown(report),
    }


def write_allocation_bundle(out_dir: Path, bundle: dict[str, bytes]) -> dict[str, tuple[int, str]]:
    """Write all 9 allocation artifacts into ``out_dir`` with symlink checks."""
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
    deep_space_ledgers_path: Path = DEFAULT_BASE_LEDGERS_PATH,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Load all inputs, run deterministic allocation, and render the 9-file bundle."""
    scenario, scenario_sha = load_scenario(scenario_path)
    contributions = load_contributions(contributions_dir, scenario, scenario_sha)
    base_balance, base_balance_sha, base_balance_bytes = load_base_balance(
        base_balance_path, scenario
    )
    deep_space_ledgers, ds_sha, ds_bytes = load_deep_space_ledgers(deep_space_ledgers_path)
    report = allocate_operations(
        scenario=scenario,
        scenario_sha256=scenario_sha,
        contributions=contributions,
        base_balance=base_balance,
        base_balance_sha256=base_balance_sha,
        base_balance_bytes=base_balance_bytes,
        deep_space_ledgers=deep_space_ledgers,
        deep_space_ledgers_sha256=ds_sha,
        deep_space_ledgers_bytes=ds_bytes,
    )
    return report, render_allocation_bundle(report)


def _cmd_allocate(args: argparse.Namespace) -> int:
    try:
        report, bundle = run_allocation(
            scenario_path=Path(args.scenario),
            contributions_dir=Path(args.contributions),
            base_balance_path=Path(args.base_balance),
            deep_space_ledgers_path=Path(args.deep_space_ledgers),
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
            deep_space_ledgers_path=Path(args.deep_space_ledgers),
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
    """Build the settlement-005 allocator CLI argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Run deterministic settlement-005 weekly operations, longevity, "
            "counterfactual CAP-INC & energy/thermal allocation."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_alloc = sub.add_parser(
        "allocate",
        help=(
            "Validate all 14 active contributions, allocate weekly tasks, run 4-scenario "
            "counterfactual CAP-INC simulation and energy/thermal overlay, and emit the 9-file bundle."
        ),
    )
    p_alloc.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH))
    p_alloc.add_argument("--contributions", default=str(DEFAULT_CONTRIBUTIONS_DIR))
    p_alloc.add_argument("--base-balance", default=str(DEFAULT_BASE_BALANCE_PATH))
    p_alloc.add_argument("--deep-space-ledgers", default=str(DEFAULT_BASE_LEDGERS_PATH))
    p_alloc.add_argument("--out-dir", default=str(DEFAULT_ALLOCATION_OUT_DIR))
    p_alloc.set_defaults(func=_cmd_allocate)

    p_chk = sub.add_parser(
        "check",
        help="Validate all 14 contributions, re-allocate into a temp dir, and verify byte-exact outputs.",
    )
    p_chk.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH))
    p_chk.add_argument("--contributions", default=str(DEFAULT_CONTRIBUTIONS_DIR))
    p_chk.add_argument("--base-balance", default=str(DEFAULT_BASE_BALANCE_PATH))
    p_chk.add_argument("--deep-space-ledgers", default=str(DEFAULT_BASE_LEDGERS_PATH))
    p_chk.add_argument("--out-dir", default=str(DEFAULT_ALLOCATION_OUT_DIR))
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
