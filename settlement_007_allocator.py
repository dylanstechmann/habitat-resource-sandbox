#!/usr/bin/env python3
"""Deterministic settlement-007 Operations, Least-Displacement Allocator v5, Deep-Physics Trade, Virtual-Cell Readiness & Longevity Hub.

Pure-stdlib sibling module to ``settlement_007_contract.py`` (which remains
untouched and byte-pinned across all 14 active repositories). Loads and
validates ``examples/settlement-007/scenario.json``, all 14 active
``operations-contribution/5`` files, the frozen ``settlement-002`` baseline
balance ledger, the frozen ``settlement-004`` 5/5 deep-space physical ledgers,
the frozen ``settlement-006`` baseline closure studies, and both frozen
Phase-1A ``settlement-007`` deep-physics studies
(``examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json`` and
``examples/settlement-007/transient-bus-storage-study.json``), without
modifying any upstream or prior-wave artifact, then:

1. Runs the deterministic weekly allocation engine across all 14 active
   repositories and all 9 sites using ``prefer_non_humanoid_stationary_first``
   as the primary tie-break policy across baseline AND all 4 counterfactual
   ``CAP-INC`` scenarios, eliminating 100% of zero-benefit
   ``fabrication_bay -> humanoid`` displacement while keeping per-site and
   portfolio crew hours identical to legacy ``standard``.
2. Embeds a structured ``standard_legacy_tie_break_comparison`` block comparing
   ``prefer_non_humanoid_stationary_first`` against legacy ``standard``
   (``(-rem_cap, cap_id)``) side-by-side across all 4 counterfactual scenarios
   and all 9 sites.
3. Computes ranked humanoid skill gaps (``<= S2_human_in_loop``) across the
   active hardware skill gaps, reporting both non-disjoint sum and unique
   ``<= S2`` ceiling.
4. Computes the dual ``settlement-002`` baseline crosscheck preserving
   ``frozen_settlement_002_surplus`` verbatim alongside
   ``active_14_repo_adjusted_surplus``.
5. Integrates both frozen Phase-1A ``settlement-007`` deep-physics studies
   (deep-space ``>50%`` O2 methane pyrolysis / PPA / Bosch trade and Moon
   708 h / Mars 720 h hourly transient shared-bus storage study) alongside the
   pinned ``settlement-006`` baseline closure studies into ``allocation.json``,
   ``closure-trade-summary.csv``, ``energy-thermal-overlay.csv``, and
   ``allocation-report.md`` with exact SHA-256 lineage pins.
6. Aggregates ``virtual_cell_tool_hooks`` across all 14 contributions into
   ``virtual_cell_adapter_readiness`` (and ``virtual_cell_tool_hooks_summary``)
   and ``virtual-cell-adapter-readiness.csv``, explicitly enforcing that every
   hook is capped at ``in_silico_or_synthetic_only``, requires
   ``wet_lab_validation_required=true``, enforces
   ``clinical_or_therapeutic_authorized=false``, and contributes ``0`` links to
   empirical ``E1-E4`` longevity coverage.
7. Computes the 12-hallmark López-Otín et al. (2023) longevity evidence-depth
   and ``owner_review_status`` audit across all 39 unique longevity links,
   preserving uninflated empirical counts (34 ``pending``, 0
   ``reviewed_with_claim_limits``, 5 ``not_applicable_synthetic_or_curriculum``;
   7/12 non-thin, 5/12 honestly thin, 0/12 ``E4``, and
   ``epigenetic_alterations`` locked at ``E1_in_vitro_or_correlative``).
8. Validates ``allocation.json`` fail-closed via
   ``settlement_007_contract.validate_allocation()`` and emits 11 deterministic
   UTF-8 LF artifacts under ``examples/settlement-007/allocation/``.

AI-assisted personal hobby and learning prototype (agent-run analysis; owner
review pending). All quantities, task hours, performer capacities, skill-gap
rankings, counterfactual CAP-INC replays, energy/thermal overlays, pyrolysis /
PPA / Bosch trades, Moon/Mars transient bus simulations, virtual-cell adapter
fixtures, and longevity links are synthetic and illustrative. ``BG-001..015``
remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, ``habitability_assessed`` remains
``false``, ``sterile_fluid_path`` remains ``false``, and all hardware remains
R0 / simulation-only with ``physical_operation_authorized=false``. No flight,
clinical, wet-lab protocol, therapeutic, habitation, life-support, agronomic,
electrical, nuclear, fabrication, or construction readiness is claimed.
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

from settlement_007_contract import (
    ALLOCATION_SCHEMA,
    ALLOCATION_TIE_BREAK_MODES,
    ContractError,
    DEFAULT_BASE_BALANCE_PATH,
    DEFAULT_BASE_BUS_CLOSURE_PATH,
    DEFAULT_BASE_DEEP_SPACE_CLOSURE_PATH,
    DEFAULT_BASE_LEDGERS_PATH,
    DEFAULT_SCENARIO_PATH,
    LEGACY_COMPARISON_TIE_BREAK_MODE,
    PRIMARY_TIE_BREAK_MODE,
    REPO_ROOT,
    VIRTUAL_CELL_ADAPTER_STATUSES,
    VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
    validate_allocation,
    validate_contribution,
)

OperationsError = ContractError

DEFAULT_CONTRIBUTIONS_DIR = REPO_ROOT / "examples" / "settlement-007" / "contributions"
DEFAULT_ALLOCATION_OUT_DIR = REPO_ROOT / "examples" / "settlement-007" / "allocation"
DEFAULT_PYROLYSIS_BOSCH_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "deep-space-o2-pyrolysis-bosch-trade.json"
)
DEFAULT_TRANSIENT_BUS_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "transient-bus-storage-study.json"
)

ALLOCATION_FILENAMES: tuple[str, ...] = (
    "allocation.json",
    "task-assignments.csv",
    "site-summary.csv",
    "humanoid-skill-gaps.csv",
    "longevity-coverage.csv",
    "counterfactual-cap-inc.csv",
    "counterfactual-task-assignments.csv",
    "energy-thermal-overlay.csv",
    "closure-trade-summary.csv",
    "virtual-cell-adapter-readiness.csv",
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

CANONICAL_VIRTUAL_CELL_ADAPTERS: tuple[str, ...] = (
    "cellgemma",
    "arc-state-st",
    "arc-state-se",
    "arc-stack",
    "tahoe-x1",
    "luna",
    "c2s-scale",
    "omtx",
    "bionemo-nim",
)
VIRTUAL_CELL_MODEL_FAMILY_ALIASES: dict[str, str] = {
    "luna-epfl": "luna",
    "omtx-hosted-bio": "omtx",
}
VIRTUAL_CELL_DOMAINS_ORDER: tuple[str, ...] = (
    "regenerative_anti_aging",
    "bioprinting",
    "cosmetic_hair_iris_mouth",
)
VIRTUAL_CELL_REPO_DOMAINS: dict[str, tuple[str, ...]] = {
    "anagen": ("cosmetic_hair_iris_mouth",),
    "base-editing-evidence": ("regenerative_anti_aging",),
    "bioprinting-workbench": ("bioprinting",),
    "geroscience-compound-atlas": ("regenerative_anti_aging",),
    "iris-color-without-contacts": ("cosmetic_hair_iris_mouth",),
    "regen-workbench": ("regenerative_anti_aging", "cosmetic_hair_iris_mouth"),
}
VIRTUAL_CELL_COSMETIC_SUBDOMAINS: dict[str, str] = {
    "anagen": "hair_follicle",
    "iris-color-without-contacts": "iris_pigmentation",
    "regen-workbench": "mouth_oral_periodontal",
}

CAP_INC_HARDWARE_SKILLS: tuple[str, ...] = (
    "instrument_operation",
    "planting_harvesting",
    "liquid_handling",
    "irrigation_maintenance",
)
CAP_INC_EXCLUDED_SITES: frozenset[str] = frozenset({"satellite-platform"})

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
    "AI-assisted personal hobby and learning operations, least-displacement "
    "Allocator v5, deep-physics closure trade, transient storage dispatch, "
    "virtual-cell adapter readiness, counterfactual CAP-INC, and longevity "
    "evidence-depth allocation (settlement-007; agent-run analysis; owner "
    "review pending) across 9 sites and 14 active repositories across 10 zones "
    "(with 6 pruned settlement-004 repositories pinned read-only in "
    "scenario.retired_repos and 0 dangling retired-repo dependencies). "
    "Integrates frozen Phase-1A studies "
    "examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json and "
    "examples/settlement-007/transient-bus-storage-study.json alongside frozen "
    "settlement-006 baseline closure studies and frozen settlement-004 5/5 "
    "deep-space ledgers. Primary tie-break policy is "
    "prefer_non_humanoid_stationary_first with legacy standard retained "
    "side-by-side for wave-to-wave traceability. All virtual_cell_tool_hooks "
    "are strictly capped at in_silico_or_synthetic_only with "
    "wet_lab_validation_required=true and clinical_or_therapeutic_authorized=false "
    "and contribute 0 links toward empirical E1-E4 longevity coverage. "
    "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed, "
    "physical_flight_ready remains false, habitability_assessed remains false, "
    "sterile_fluid_path remains false, and all hardware remains R0 / "
    "simulation-only with physical_operation_authorized=false. No flight, "
    "clinical, wet-lab protocol, therapeutic, habitation, life-support, "
    "agronomic, electrical, nuclear, fabrication, or construction readiness "
    "is claimed."
)

STANDING_GATES: tuple[str, ...] = (
    "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true).",
    "Sustainability remains not_assessed across all 9 settlement-007 sites.",
    "deep-space-ship remains in comparative_transit_ledger operations bookkeeping via frozen 5/5 synthetic ledgers in examples/settlement-004/deep-space-ship-ledgers-v2.json, frozen settlement-006 closure study examples/settlement-006/deep-space-radiator-o2-closure.json, and Phase-1A >50% O2 pyrolysis/PPA/Bosch trade examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json, with physical_flight_ready=false and habitability_assessed=false.",
    "Moon (708 h) and Mars (720 h) hourly transient bus dispatch simulations in examples/settlement-007/transient-bus-storage-study.json (and dimensionless handoff examples/settlement-007/transient-bus-womb-input.json) plus baseline 6-habitat closure examples/settlement-006/habitat-bus-closure-study.json are synthetic illustrative bookkeeping models only (habitability_assessed=false, physical_flight_ready=false, sustainability=not_assessed, BG-001..015 UNRESOLVED).",
    "All 6 pruned settlement-004 repositories are retained read-only in scenario.retired_repos; live dependencies are restricted strictly to the 14 active contributing_repos (0 dangling retired-repo dependencies).",
    "Primary allocation tie-break policy in settlement-007 is prefer_non_humanoid_stationary_first (eliminating 100% of fabrication_bay -> humanoid displacement with 0 crew hours lost) with legacy standard retained side-by-side for wave-to-wave traceability.",
    "All hardware performers (humanoid, drone, construction_equipment, fabrication_bay) remain R0 / simulation-only; physical_operation_authorized=false and no physical operation is authorized.",
    "Counterfactual CAP-INC scenarios are simulation-only sensitivity replays (readiness=R0, physical_operation_authorized=false, sterile_fluid_path=false, BG-001..015 UNRESOLVED) and do not authorize wet-lab, sterile fluid-path, agronomic, electrical, or hardware deployment.",
    "All virtual_cell_tool_hooks are strictly capped at in_silico_or_synthetic_only with wet_lab_validation_required=true and clinical_or_therapeutic_authorized=false, and contribute 0 links toward empirical E1-E4 longevity_links.",
    "All longevity links, evidence_depth grades, and owner_review_status annotations are literature-evidence-only, in-silico, or synthetic fixtures with zero E4_human_or_lifespan claims, epigenetic_alterations locked at E1_in_vitro_or_correlative, and zero agent self-sign; no clinical, wet-lab protocol, therapeutic, or anti-aging readiness is claimed.",
    "Owner review and approval of synthetic settlement-007 weekly operations allocation, deep-physics closure trades, virtual-cell adapter catalog, and empirical longevity links pending (AI-assisted personal hobby and learning prototype).",
)

HUMANOID_SKILL_GAPS_METHODOLOGY = (
    "Evaluates every (task, site) unit with safety_rank[safety_class] <= "
    "safety_rank['S2_human_in_loop'] and (crew_hours + unallocated_hours) > 0 "
    "against the union of skills across active humanoid capabilities "
    "(initial hours_per_week > 0) at that site. Multi-skill tasks list each "
    "missing prerequisite skill, so per-skill crew_and_unallocated_hours_per_week "
    "values overlap for tasks missing multiple skills: both the non-disjoint "
    "sum across ranked skills and the unique <= S2_human_in_loop ceiling are "
    "reported explicitly. S3_crew_judgement_only tasks are intentionally "
    "excluded because they are never automatable."
)

LONGEVITY_COVERAGE_METHODOLOGY = (
    "Maps all 12 López-Otín et al. (2023) aging hallmarks across all 14 active "
    "contribution longevity_links (including structured evidence_depth grades "
    "and owner_review_status annotations) and task longevity_hallmarks tags. "
    "Virtual-cell tool hooks (virtual_cell_tool_hooks) are strictly excluded "
    "from empirical longevity counts (counted_toward_empirical_longevity_links=0). "
    "Per-hallmark hours sum across all (task, site) units whose "
    "task.longevity_hallmarks includes that hallmark and are therefore "
    "non-disjoint across hallmarks; top-level unique_longevity_* totals "
    "deduplicate multi-hallmark tasks. Preserves settlement-004/005/006's exact "
    "thin_evidence_flag predicate (highest_research_evidence_depth is null or "
    "in {E0_hypothesis_or_slogan, E1_in_vitro_or_correlative, "
    "in_silico_or_synthetic_only} OR non_educational_link_count <= 2). All "
    "entries are literature-evidence-only, in-silico, or synthetic fixtures "
    "with zero E4_human_or_lifespan claims and epigenetic_alterations locked "
    "at E1_in_vitro_or_correlative; no biological, clinical, or therapeutic "
    "claim is made."
)

VIRTUAL_CELL_READINESS_METHODOLOGY = (
    "Aggregates optional virtual_cell_tool_hooks declared across all 14 active "
    "settlement-007 operations-contribution/5 files. Normalizes known model-"
    "family aliases (luna-epfl -> luna, omtx-hosted-bio -> omtx) onto the 9 "
    "canonical virtual-cell adapters while preserving exact raw model_family "
    "slugs. Summarizes hook counts per repository, per canonical adapter, and "
    "across the 3 bio/cosmetic portfolio domains (regenerative_anti_aging, "
    "bioprinting, cosmetic_hair_iris_mouth — noting regen-workbench spans both "
    "regenerative/anti-aging and oral/dental/gingival mouth niches). Strictly "
    "verifies every hook has evidence_depth_cap='in_silico_or_synthetic_only', "
    "wet_lab_validation_required=true, clinical_or_therapeutic_authorized=false, "
    "and counted_toward_empirical_longevity_links=0."
)

COUNTERFACTUAL_CAP_INC_METHODOLOGY = (
    "Counterfactual simulation only (readiness=R0, "
    "physical_operation_authorized=false, sterile_fluid_path=false, "
    "BG-001..015 UNRESOLVED). Runs the deterministic settlement-007 Allocator "
    "v5 engine with primary tie-break policy "
    "prefer_non_humanoid_stationary_first across all 4 scenarios using the 4 "
    "active hardware skill gaps (instrument_operation, planting_harvesting, "
    "liquid_handling, irrigation_maintenance; excl. satellite-platform): "
    "(1) baseline_r0 (unmodified 14-repo R0 contributions); "
    "(2) post_cap_inc_same_fleet (adds the 4 active hardware skills on "
    "unchanged baseline humanoid pools to expose exact saturated sites); "
    "(3) post_cap_inc_targeted_fleet_relief (+1 Pocket Pal ONLY on sites "
    "saturated in post_cap_inc_same_fleet); and "
    "(4) post_cap_inc_full_fleet_relief (8-site +1 Pocket Pal comparison "
    "baseline). Stationary-first tie-breaking eliminates 100% of "
    "fabrication_bay -> humanoid displacement across all 6 scenario pairs "
    "with 0 crew hours lost at any site vs legacy standard."
)

ENERGY_THERMAL_OVERLAY_METHODOLOGY = (
    "Read-only synthetic energy, thermal, transient-storage, and closure-trade "
    "bookkeeping overlay coupling: (1) frozen settlement-002 per-site electrical "
    "supply/demand/net (kWh/d) with pruned retired demand isolated read-only; "
    "(2) frozen settlement-006 6-habitat steady-state electrical bus closure "
    "(examples/settlement-006/habitat-bus-closure-study.json) paired with "
    "Phase-1A Moon (708 h) and Mars (720 h) hourly transient dispatch storage "
    "study (examples/settlement-007/transient-bus-storage-study.json); "
    "(3) rural Florida seasonal solar, curtailed solar, and 5-repo compound "
    "campus midday load; (4) OCE terrestrial workshop load (5.65 kWh/d); "
    "(5) Pocket Pal charging load (2 kWh/robot-h) under primary "
    "prefer_non_humanoid_stationary_first alongside legacy standard savings; "
    "and (6) deep-space-ship 14-repo Ledger 1/2/4 sensitivity delta integrated "
    "with frozen settlement-006 radiator/O2 closure and Phase-1A >50% O2 "
    "pyrolysis/PPA/Bosch trade "
    "(examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json)."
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


def canonical_adapter_for_model_family(model_family: str) -> str:
    """Normalize a virtual-cell ``model_family`` slug onto its canonical adapter name."""
    return VIRTUAL_CELL_MODEL_FAMILY_ALIASES.get(model_family, model_family)


def load_contributions(
    contributions_dir: Path,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[dict[str, Any]]:
    """Load and strictly validate all 14 active operations-contribution/5 files."""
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


def load_s6_deep_space_closure_study(
    closure_path: Path,
) -> tuple[dict[str, Any], str, int]:
    """Load and strictly validate frozen settlement-006 ``deep-space-radiator-o2-closure/1``."""
    obj, raw = load_strict_json(closure_path)
    if not isinstance(obj, dict) or obj.get("schema") != "deep-space-radiator-o2-closure/1":
        raise OperationsError(f"invalid deep-space-radiator-o2-closure/1 document: {closure_path}")
    if obj.get("scenario_id") != "settlement-006":
        raise OperationsError(f"deep-space closure study scenario_id mismatch: {closure_path}")
    if obj.get("physical_flight_ready") is not False:
        raise OperationsError("deep-space closure study must have physical_flight_ready=false")
    if obj.get("habitability_assessed") is not False:
        raise OperationsError("deep-space closure study must have habitability_assessed=false")
    if obj.get("sustainability") != "not_assessed":
        raise OperationsError("deep-space closure study must have sustainability='not_assessed'")
    for req in (
        "baseline_inputs",
        "passive_radiator_closure",
        "vapor_compression_heat_pump_comparison",
        "o2_closure_trade",
    ):
        if not isinstance(obj.get(req), dict):
            raise OperationsError(f"deep-space closure study missing {req!r}: {closure_path}")
    return obj, sha256_bytes(raw), len(raw)


def load_s6_bus_closure_study(
    bus_path: Path,
) -> tuple[dict[str, Any], str, int]:
    """Load and strictly validate frozen settlement-006 ``habitat-bus-closure-study/1``."""
    obj, raw = load_strict_json(bus_path)
    if not isinstance(obj, dict) or obj.get("schema") != "habitat-bus-closure-study/1":
        raise OperationsError(f"invalid habitat-bus-closure-study/1 document: {bus_path}")
    if obj.get("scenario_id") != "settlement-006":
        raise OperationsError(f"habitat bus closure study scenario_id mismatch: {bus_path}")
    if obj.get("physical_flight_ready") is not False:
        raise OperationsError("habitat bus closure study must have physical_flight_ready=false")
    if obj.get("habitability_assessed") is not False:
        raise OperationsError("habitat bus closure study must have habitability_assessed=false")
    if obj.get("sustainability") != "not_assessed":
        raise OperationsError("habitat bus closure study must have sustainability='not_assessed'")
    if not isinstance(obj.get("sites"), list) or len(obj["sites"]) < 6:
        raise OperationsError(f"habitat bus closure study missing sites list: {bus_path}")
    for req in ("model_parameters", "summary_findings", "womb_interface_export"):
        if not isinstance(obj.get(req), dict):
            raise OperationsError(f"habitat bus closure study missing {req!r}: {bus_path}")
    return obj, sha256_bytes(raw), len(raw)


def load_pyrolysis_bosch_trade_study(
    study_path: Path,
    *,
    expected_s6_ds_closure_sha256: str | None = None,
) -> tuple[dict[str, Any], str, int]:
    """Load and strictly validate frozen Phase-1A ``deep-space-o2-pyrolysis-bosch-trade/1``."""
    obj, raw = load_strict_json(study_path)
    if not isinstance(obj, dict) or obj.get("schema") != "deep-space-o2-pyrolysis-bosch-trade/1":
        raise OperationsError(
            f"invalid deep-space-o2-pyrolysis-bosch-trade/1 document: {study_path}"
        )
    if obj.get("scenario_id") != "settlement-007":
        raise OperationsError(f"pyrolysis/Bosch study scenario_id mismatch: {study_path}")
    if obj.get("physical_flight_ready") is not False:
        raise OperationsError("pyrolysis/Bosch study must have physical_flight_ready=false")
    if obj.get("habitability_assessed") is not False:
        raise OperationsError("pyrolysis/Bosch study must have habitability_assessed=false")
    if obj.get("sustainability") != "not_assessed":
        raise OperationsError("pyrolysis/Bosch study must have sustainability='not_assessed'")
    if obj.get("synthetic_illustrative_only") is not True:
        raise OperationsError("pyrolysis/Bosch study must have synthetic_illustrative_only=true")
    for req in ("baseline_inputs", "source_pins", "summary_findings", "stoichiometric_laws"):
        if not isinstance(obj.get(req), dict):
            raise OperationsError(f"pyrolysis/Bosch study missing {req!r}: {study_path}")
    if not isinstance(obj.get("regimes"), list) or len(obj["regimes"]) < 6:
        raise OperationsError(f"pyrolysis/Bosch study missing 6 regimes: {study_path}")
    if expected_s6_ds_closure_sha256 is not None:
        pin = obj["source_pins"].get("examples/settlement-006/deep-space-radiator-o2-closure.json")
        if not isinstance(pin, dict) or pin.get("sha256") != expected_s6_ds_closure_sha256:
            raise OperationsError(
                "pyrolysis/Bosch study source_pins mismatch for settlement-006 deep-space closure"
            )
    return obj, sha256_bytes(raw), len(raw)


def load_transient_bus_storage_study(
    study_path: Path,
    *,
    expected_s6_bus_closure_sha256: str | None = None,
) -> tuple[dict[str, Any], str, int]:
    """Load and strictly validate frozen Phase-1A ``transient-bus-storage-study/1``."""
    obj, raw = load_strict_json(study_path)
    if not isinstance(obj, dict) or obj.get("schema") != "transient-bus-storage-study/1":
        raise OperationsError(f"invalid transient-bus-storage-study/1 document: {study_path}")
    if obj.get("scenario_id") != "settlement-007":
        raise OperationsError(f"transient bus study scenario_id mismatch: {study_path}")
    if obj.get("physical_flight_ready") is not False:
        raise OperationsError("transient bus study must have physical_flight_ready=false")
    if obj.get("habitability_assessed") is not False:
        raise OperationsError("transient bus study must have habitability_assessed=false")
    if obj.get("sustainability") != "not_assessed":
        raise OperationsError("transient bus study must have sustainability='not_assessed'")
    if obj.get("synthetic_illustrative_only") is not True:
        raise OperationsError("transient bus study must have synthetic_illustrative_only=true")
    for req in ("dispatch_engine", "source_pins", "summary_findings", "womb_interface_export"):
        if not isinstance(obj.get(req), dict):
            raise OperationsError(f"transient bus study missing {req!r}: {study_path}")
    if not isinstance(obj.get("sites"), list) or len(obj["sites"]) < 2:
        raise OperationsError(f"transient bus study missing Moon/Mars sites: {study_path}")
    if expected_s6_bus_closure_sha256 is not None:
        pin = obj["source_pins"].get("examples/settlement-006/habitat-bus-closure-study.json")
        if not isinstance(pin, dict) or pin.get("sha256") != expected_s6_bus_closure_sha256:
            raise OperationsError(
                "transient bus study source_pins mismatch for settlement-006 habitat bus closure"
            )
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
    tie_break_mode: str = PRIMARY_TIE_BREAK_MODE,
    baseline_non_humanoid_classes: dict[tuple[str, str], frozenset[str]] | None = None,
) -> dict[str, Any]:
    """Execute deterministic Allocator v5 over ``cap_records`` and ``task_records``.

    Supports all three canonical ``settlement-007`` tie-break policies:
    - ``prefer_non_humanoid_stationary_first`` (primary): allocates stationary
      and specialist non-humanoid automation classes before ``humanoid`` on
      every dual-eligible task, then breaks ties by ``(-rem_cap, cap_id)``.
    - ``retain_baseline_non_humanoid``: preserves any non-humanoid class that
      handled the task in baseline before assigning ``humanoid``.
    - ``standard`` (legacy comparison): greedy ``(-rem_cap, cap_id)`` matching
      frozen ``settlement-005``.
    """
    if tie_break_mode not in ALLOCATION_TIE_BREAK_MODES:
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
        if tie_break_mode == "prefer_non_humanoid_stationary_first":
            auto_cands.sort(
                key=lambda cid: (
                    1 if cap_by_id[cid][1]["performer_class"] == "humanoid" else 0,
                    -rem_cap[(cid, sid)],
                    cid,
                )
            )
        elif tie_break_mode == "retain_baseline_non_humanoid":
            base_non_hum = (baseline_non_humanoid_classes or {}).get((sid, tid), frozenset())
            auto_cands.sort(
                key=lambda cid: (
                    0 if cap_by_id[cid][1]["performer_class"] in base_non_hum else 1,
                    -rem_cap[(cid, sid)],
                    cid,
                )
            )
        else:  # standard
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
        "tie_break_mode": tie_break_mode,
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
        "tie_break_mode": core["tie_break_mode"],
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

        ref_hum = ref_by_cls.get("humanoid", Decimal(0))
        tgt_hum = tgt_by_cls.get("humanoid", Decimal(0))
        ref_fab = ref_by_cls.get("fabrication_bay", Decimal(0))
        tgt_fab = tgt_by_cls.get("fabrication_bay", Decimal(0))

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


def _build_closure_trade_integration(
    s6_deep_space_closure: dict[str, Any],
    s6_deep_space_closure_sha256: str,
    s6_deep_space_closure_bytes: int,
    s6_bus_closure: dict[str, Any],
    s6_bus_closure_sha256: str,
    s6_bus_closure_bytes: int,
    pyrolysis_bosch: dict[str, Any],
    pyrolysis_bosch_sha256: str,
    pyrolysis_bosch_bytes: int,
    transient_bus: dict[str, Any],
    transient_bus_sha256: str,
    transient_bus_bytes: int,
) -> dict[str, Any]:
    """Integrate pinned settlement-006 baseline closure studies and Phase-1A settlement-007 deep-physics studies."""
    # 1. Baseline settlement-006 deep-space passive radiator + O2 sweep summary
    pr = s6_deep_space_closure["passive_radiator_closure"]
    passive_cases: list[dict[str, Any]] = []
    for c in pr["cases"]:
        by_areal = {str(a["areal_mass_kg_per_m2"]): a for a in c["areal_mass_sensitivity"]}
        a5 = by_areal["5"]
        a10 = by_areal["10"]
        a12 = by_areal["12"]
        passive_cases.append({
            "case_id": c["case_id"],
            "sink_temperature_k": c["sink_temperature_k"],
            "radiator_temperature_k": c["radiator_temperature_k"],
            "net_radiative_flux_w_per_m2": c["net_radiative_flux_w_per_m2"],
            "nominal_50m2_rejected_kw": c["nominal_50m2_rejected_kw"],
            "primary_required_area_m2": c["primary_load"]["required_area_m2"],
            "primary_margin_at_50m2_kw": c["primary_load"]["margin_at_50m2_kw"],
            "augmented_required_area_m2": c["augmented_with_l4_load"]["required_area_m2"],
            "augmented_delta_area_over_50m2_m2": c["augmented_with_l4_load"]["delta_area_over_50m2_m2"],
            "augmented_margin_at_50m2_kw": c["augmented_with_l4_load"]["margin_at_50m2_kw"],
            "augmented_delta_dry_mass_5kg_m2_kg": a5["augmented_delta_dry_mass_kg"],
            "augmented_delta_dry_mass_10kg_m2_kg": a10["augmented_delta_dry_mass_kg"],
            "augmented_delta_dry_mass_10kg_m2_pct_of_m_dry": a10["augmented_delta_dry_mass_pct_of_m_dry"],
            "augmented_delta_dry_mass_12kg_m2_kg": a12["augmented_delta_dry_mass_kg"],
            "augmented_delta_dry_mass_12kg_m2_pct_of_m_dry": a12["augmented_delta_dry_mass_pct_of_m_dry"],
        })

    hp = s6_deep_space_closure["vapor_compression_heat_pump_comparison"]
    hp_cases: list[dict[str, Any]] = []
    for c in hp["cases"]:
        by_sink = {str(sc["sink_temperature_k"]): sc for sc in c["sink_comparisons"]}
        hp_cases.append({
            "case_id": c["case_id"],
            "radiator_temperature_k": c["radiator_temperature_k"],
            "temperature_lift_k": c["temperature_lift_k"],
            "cop_actual_cooling": c["cop_actual_cooling"],
            "augmented_compressor_power_kw": c["augmented_compressor_power_kw"],
            "augmented_compressor_energy_kwh_per_day": c["augmented_compressor_energy_kwh_per_day"],
            "augmented_total_rejected_heat_kw": c["augmented_total_rejected_heat_kw"],
            "illustrative_fixed_mass_penalty_kg": c["illustrative_fixed_mass_penalty_kg"],
            "net_dry_mass_penalty_10kg_m2_50k_kg": by_sink["50"]["net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"],
            "net_dry_mass_penalty_10kg_m2_200k_kg": by_sink["200"]["net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"],
            "net_dry_mass_penalty_10kg_m2_240k_kg": by_sink["240"]["net_dry_mass_penalty_vs_passive_at_10kg_m2_kg"],
            "passive_290k_dominates_all_sinks": all(
                bool(sc["passive_290k_dominates_on_power_and_mass"]) for sc in c["sink_comparisons"]
            ),
        })

    o2 = s6_deep_space_closure["o2_closure_trade"]
    o2_cases: list[dict[str, Any]] = []
    for c in o2["sweep"]:
        by_spec = {str(x["specific_energy_kwh_per_kg_o2"]): x for x in c["oga_sabatier_coupling"]}
        s7 = by_spec["7"]
        s9 = by_spec["9"]
        o2_cases.append({
            "case_id": c["case_id"],
            "o2_recovery_pct": c["o2_recovery_pct"],
            "recovered_o2_kg_per_day": c["recovered_o2_kg_per_day"],
            "net_tanked_o2_drawdown_kg_per_day": c["net_tanked_o2_drawdown_kg_per_day"],
            "o2_reserve_days": c["o2_reserve_days"],
            "water_75pct_reserve_days": c["water_75pct_reserve_days"],
            "coupled_transit_endurance_days": c["coupled_transit_endurance_days"],
            "limiting_consumable": c["limiting_consumable"],
            "exceeds_pure_co2_stoichiometric_ceiling": bool(
                c["exceeds_pure_co2_stoichiometric_ceiling"]
            ),
            "min_non_co2_o2_required_kg_per_day": c["min_non_co2_o2_required_kg_per_day"],
            "oga_sabatier_power_7kwh_kg_kw": s7["total_oga_sabatier_power_kw"],
            "oga_sabatier_power_9kwh_kg_kw": s9["total_oga_sabatier_power_kw"],
            "coupled_radiator_area_290k_200k_7kwh_m2": s7["radiator_feedback_290k"]["200K"][
                "coupled_required_area_m2"
            ],
            "docking_cargo_90d_with_tare_kg": c["docking_cargo_90d"]["total_with_15pct_tare_kg"],
            "docking_cargo_180d_with_tare_kg": c["docking_cargo_180d"]["total_with_15pct_tare_kg"],
        })

    tank_alt = o2["tank_only_alternative_at_50pct_o2"]
    tank_ripples_by_id = {
        r["propulsion_case_id"]: r for r in tank_alt["tsiolkovsky_wet_mass_ripples"]
    }

    # 2. Baseline settlement-006 6-habitat electrical bus closure summary
    bus_sites: list[dict[str, Any]] = []
    for s in s6_bus_closure["sites"]:
        b = s["baseline_electrical_kwh_per_day"]
        d = s["demand_decomposition_kwh_per_day"]
        t = s["thermal_rejection_coupling"]
        g = s["generation_and_storage_sizing"]
        leds = {str(item["target_efficacy_umol_per_j"]): item for item in s["led_efficacy_levers"]}
        bus_sites.append({
            "site_id": s["site_id"],
            "habitat_archetype": s["habitat_archetype"],
            "is_enclosed_habitat": bool(s["is_enclosed_habitat"]),
            "cea_scale_factor": s["cea_scale_factor"],
            "supply_kwh_per_day": b["supply"],
            "active_14_repo_adjusted_demand_kwh_per_day": b["active_14_repo_adjusted_demand"],
            "active_14_repo_adjusted_net_kwh_per_day": b["active_14_repo_adjusted_net"],
            "uncoupled_deficit_kwh_per_day": b["uncoupled_deficit"],
            "first_order_thermal_overhead_kwh_per_day": t["first_order_thermal_overhead_kwh_per_day"],
            "coupled_total_demand_kwh_per_day": t["coupled_total_demand_kwh_per_day"],
            "coupled_deficit_kwh_per_day": t["coupled_deficit_kwh_per_day"],
            "converged_fixed_point_deficit_kwh_per_day": t["converged_fixed_point_deficit_kwh_per_day"],
            "cea_dehumidification_kwh_per_day": d["cea_dehumidification"],
            "cea_dehumidification_share_of_demand_pct": d["cea_dehumidification_share_of_demand_pct"],
            "cea_leds_kwh_per_day": d["cea_leds"],
            "cea_leds_share_of_demand_pct": d["cea_leds_share_of_demand_pct"],
            "led_3p0_coupled_deficit_closed_pct": leds["3"]["coupled_deficit_closed_pct"],
            "led_3p5_coupled_deficit_closed_pct": leds["3.5"]["coupled_deficit_closed_pct"],
            "led_4p0_coupled_deficit_closed_pct": leds["4"]["coupled_deficit_closed_pct"],
            "uncoupled_incremental_continuous_kwe": g["uncoupled_incremental_continuous_kwe"],
            "coupled_incremental_continuous_kwe": g["coupled_incremental_continuous_kwe"],
            "coupled_total_continuous_kwe": g["coupled_total_continuous_kwe"],
            "post_led_4p0_incremental_continuous_kwe": g["post_led_4p0_incremental_continuous_kwe"],
            "post_led_4p0_total_continuous_kwe": g["post_led_4p0_total_continuous_kwe"],
            "dark_period_hours": g["dark_period_hours"],
            "dark_period_label": g["dark_period_label"],
            "dark_period_nameplate_storage_kwh": g["dark_period_nameplate_storage_kwh"],
            "dark_period_li_ion_pack_mass_kg": g["dark_period_li_ion_pack_mass_kg"],
            "primary_generation_architecture": g["primary_generation_architecture"],
            "generation_trade_note": g["generation_trade_note"],
        })

    # 3. Phase-1A settlement-007 deep-space >50% O2 pyrolysis / PPA / Bosch trade
    pb_regimes: list[dict[str, Any]] = []
    pb_architecture_case_count = 0
    pb_feasible_case_count = 0
    pb_infeasible_case_count = 0
    for reg in pyrolysis_bosch["regimes"]:
        arch_rows: list[dict[str, Any]] = []
        for arch in reg["architectures"]:
            pb_architecture_case_count += 1
            if arch["feasible"]:
                pb_feasible_case_count += 1
                stoich = arch["stoichiometry"]
                pt_by_spec = {
                    str(x["oga_specific_energy_kwh_per_kg_o2"]): x
                    for x in arch["power_and_thermal_sensitivity"]
                }
                pt7 = pt_by_spec["7"]
                pt9 = pt_by_spec["9"]
                rad7 = pt7["passive_290k_radiator_delta"]
                dm_by_sink = arch["dry_mass_breakeven"]["by_radiator_sink"]
                dm50 = dm_by_sink["50K"]
                dm200 = dm_by_sink["200K"]
                dm240 = dm_by_sink["240K"]
                arch_rows.append({
                    "architecture_id": arch["architecture_id"],
                    "label": arch["label"],
                    "feasible": True,
                    "infeasibility_reason": None,
                    "atom_conservation_verified": bool(stoich["atom_conservation_verified"]),
                    "zero_solid_carbon": bool(stoich["zero_solid_carbon"]),
                    "ch4_vented_kg_per_day": stoich["ch4_vented_kg_per_day"],
                    "c2h2_vented_kg_per_day": stoich["c2h2_vented_kg_per_day"],
                    "solid_carbon_kg_per_day": stoich["solid_carbon_kg_per_day"],
                    "solid_carbon_180d_kg": stoich["solid_carbon_180d_kg"],
                    "solid_carbon_258p12d_kg": stoich["solid_carbon_258p12d_kg"],
                    "inc_power_7kwh_kw": pt7["total_incremental_electrical_power_kw"],
                    "inc_power_9kwh_kw": pt9["total_incremental_electrical_power_kw"],
                    "total_o2_subsystem_power_7kwh_kw": pt7["total_o2_subsystem_power_kw"],
                    "delta_radiator_area_50k_m2": rad7["50K"]["incremental_radiator_area_delta_m2"],
                    "delta_radiator_area_200k_m2": rad7["200K"]["incremental_radiator_area_delta_m2"],
                    "delta_radiator_area_240k_m2": rad7["240K"]["incremental_radiator_area_delta_m2"],
                    "inc_dry_mass_50k_180d_kg": dm50["horizons"]["180d"]["total_incremental_dry_mass_kg"],
                    "inc_dry_mass_50k_258d_kg": dm50["horizons"]["258p12d_water_matched"][
                        "total_incremental_dry_mass_kg"
                    ],
                    "inc_dry_mass_200k_258d_kg": dm200["horizons"]["258p12d_water_matched"][
                        "total_incremental_dry_mass_kg"
                    ],
                    "inc_dry_mass_240k_258d_kg": dm240["horizons"]["258p12d_water_matched"][
                        "total_incremental_dry_mass_kg"
                    ],
                    "breakeven_days_50k": dm50["breakeven_days_vs_50pct_tanked_o2"],
                    "breakeven_status_50k": dm50["breakeven_status"],
                    "beats_50pct_tanked_o2_258d_50k": bool(
                        dm50["horizons"]["258p12d_water_matched"]["beats_50pct_tanked_o2_over_horizon"]
                    ),
                })
            else:
                pb_infeasible_case_count += 1
                arch_rows.append({
                    "architecture_id": arch["architecture_id"],
                    "label": arch["label"],
                    "feasible": False,
                    "infeasibility_reason": arch["infeasibility_reason"],
                    "atom_conservation_verified": None,
                    "zero_solid_carbon": None,
                    "ch4_vented_kg_per_day": None,
                    "c2h2_vented_kg_per_day": None,
                    "solid_carbon_kg_per_day": None,
                    "solid_carbon_180d_kg": None,
                    "solid_carbon_258p12d_kg": None,
                    "inc_power_7kwh_kw": None,
                    "inc_power_9kwh_kw": None,
                    "total_o2_subsystem_power_7kwh_kw": None,
                    "delta_radiator_area_50k_m2": None,
                    "delta_radiator_area_200k_m2": None,
                    "delta_radiator_area_240k_m2": None,
                    "inc_dry_mass_50k_180d_kg": None,
                    "inc_dry_mass_50k_258d_kg": None,
                    "inc_dry_mass_200k_258d_kg": None,
                    "inc_dry_mass_240k_258d_kg": None,
                    "breakeven_days_50k": None,
                    "breakeven_status_50k": "stoichiometrically_infeasible",
                    "beats_50pct_tanked_o2_258d_50k": False,
                })

        pb_regimes.append({
            "regime_id": reg["regime_id"],
            "title": reg["title"],
            "o2_recovery_pct": reg["o2_recovery_pct"],
            "recovered_o2_total_kg_per_day": reg["recovered_o2_total_kg_per_day"],
            "co2_derived_o2_kg_per_day": reg["co2_derived_o2_kg_per_day"],
            "co2_utilization_pct": reg["co2_utilization_pct"],
            "required_ch4_h2_recovery_pct_alpha": reg["required_ch4_h2_recovery_pct_alpha"],
            "required_ppa_ch4_split_pct": reg["required_ppa_ch4_split_pct"],
            "ppa_stoichiometrically_feasible": bool(reg["ppa_stoichiometrically_feasible"]),
            "exceeds_pure_co2_stoichiometric_ceiling": bool(
                reg["exceeds_pure_co2_stoichiometric_ceiling"]
            ),
            "min_non_co2_o2_required_kg_per_day": reg["min_non_co2_o2_required_kg_per_day"],
            "min_non_co2_h2o_equivalent_kg_per_day": reg["min_non_co2_h2o_equivalent_kg_per_day"],
            "coupled_transit_endurance_days": reg["coupled_transit_endurance_days"],
            "limiting_consumable": reg["limiting_consumable"],
            "summary_note": reg["summary_note"],
            "architectures": arch_rows,
        })

    # 4. Phase-1A settlement-007 Moon/Mars transient shared-bus storage study
    tb_sites: list[dict[str, Any]] = []
    tb_total_cases = 0
    tb_nonzero_shortfall_cases = 0
    for site in transient_bus["sites"]:
        cases_summary: list[dict[str, Any]] = []
        for c in site["cases"]:
            tb_total_cases += 1
            dt = c["dispatch_totals"]
            st = c["storage_sizing"]
            sc = c["support_crossings"]
            if parse_nonneg_decimal_str(dt["unserved_kwh"]) > 0:
                tb_nonzero_shortfall_cases += 1
            cases_summary.append({
                "case_id": c["case_id"],
                "architecture_group": c["architecture_group"],
                "description": c["description"],
                "base_fission_kwe": c["base_fission_kwe"],
                "peak_pv_kwe": c["peak_pv_kwe"],
                "led_efficacy_umol_per_j": c["led_efficacy_umol_per_j"],
                "scram_duration_hours": c["scram_duration_hours"],
                "shedding_policy": c["shedding_policy"],
                "usable_capacity_kwh": st["usable_capacity_kwh"],
                "nameplate_capacity_kwh": st["nameplate_capacity_kwh"],
                "li_ion_pack_mass_kg": st["li_ion_pack_mass_kg"],
                "li_ion_mass_reduction_vs_s6_static_pct": st[
                    "li_ion_mass_reduction_vs_s6_static_pct"
                ],
                "li_ion_mass_reduction_vs_transient_pure_pv_pct": st[
                    "li_ion_mass_reduction_vs_transient_pure_pv_pct"
                ],
                "cyclic_soc_closed": bool(st["cyclic_soc_closed"]),
                "requested_kwh": dt["requested_kwh"],
                "served_kwh": dt["served_kwh"],
                "unserved_kwh": dt["unserved_kwh"],
                "service_fraction": dt["service_fraction"],
                "shortfall_ratio": dt["shortfall_ratio"],
                "first_shortfall_hour": dt["first_shortfall_hour"],
                "energy_conservation_verified": bool(dt["energy_conservation_verified"]),
                "atmosphere_crossing": bool(sc["atmosphere_crossing"]),
                "thermal_crossing": bool(sc["thermal_crossing"]),
                "maintenance_crossing": bool(sc["maintenance_crossing"]),
                "womb_scenario": c["womb_scenario"],
            })

        tb_sites.append({
            "site_id": site["site_id"],
            "habitat_archetype": site["habitat_archetype"],
            "cycle_hours": site["cycle_hours"],
            "profile_label": site["profile_label"],
            "s6_steady_state_reference": dict(site["s6_steady_state_reference"]),
            "transient_pure_pv_penalty_vs_s6_static_pct": site[
                "transient_pure_pv_penalty_vs_s6_static_pct"
            ],
            "hybrid_20_to_30kwe_li_ion_mass_range_kg": list(
                site["hybrid_20_to_30kwe_li_ion_mass_range_kg"]
            ),
            "hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range": list(
                site["hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range"]
            ),
            "womb_missing_channels_audit_scenario": site["womb_missing_channels_audit_scenario"],
            "case_count": len(cases_summary),
            "cases": cases_summary,
        })

    return {
        "deep_space_o2_pyrolysis_bosch_trade": {
            "source": {
                "schema": pyrolysis_bosch["schema"],
                "path": "examples/settlement-007/deep-space-o2-pyrolysis-bosch-trade.json",
                "bytes": pyrolysis_bosch_bytes,
                "sha256": pyrolysis_bosch_sha256,
                "frozen_unmodified": True,
                "source_pins": dict(pyrolysis_bosch["source_pins"]),
            },
            "boundary_flags": {
                "physical_flight_ready": False,
                "habitability_assessed": False,
                "synthetic_illustrative_only": True,
                "sustainability": "not_assessed",
                "owner_review_status": pyrolysis_bosch.get("owner_review_status", "pending"),
                "bg_gates_status": pyrolysis_bosch["bg_gates_status"],
            },
            "baseline_inputs": dict(pyrolysis_bosch["baseline_inputs"]),
            "stoichiometric_laws": dict(pyrolysis_bosch["stoichiometric_laws"]),
            "summary_findings": dict(pyrolysis_bosch["summary_findings"]),
            "regime_count": len(pb_regimes),
            "architecture_case_count": pb_architecture_case_count,
            "feasible_case_count": pb_feasible_case_count,
            "infeasible_case_count": pb_infeasible_case_count,
            "regimes": pb_regimes,
        },
        "transient_bus_storage_study": {
            "source": {
                "schema": transient_bus["schema"],
                "path": "examples/settlement-007/transient-bus-storage-study.json",
                "bytes": transient_bus_bytes,
                "sha256": transient_bus_sha256,
                "frozen_unmodified": True,
                "source_pins": dict(transient_bus["source_pins"]),
            },
            "womb_interface_export": dict(transient_bus["womb_interface_export"]),
            "boundary_flags": {
                "physical_flight_ready": False,
                "habitability_assessed": False,
                "synthetic_illustrative_only": True,
                "sustainability": "not_assessed",
                "owner_review_status": transient_bus.get("owner_review_status", "pending"),
                "building_gates_status": transient_bus["building_gates_status"],
            },
            "dispatch_engine": dict(transient_bus["dispatch_engine"]),
            "summary_findings": dict(transient_bus["summary_findings"]),
            "site_count": len(tb_sites),
            "total_dispatch_case_count": tb_total_cases,
            "nonzero_shortfall_case_count": tb_nonzero_shortfall_cases,
            "sites": tb_sites,
        },
        "deep_space_radiator_o2_closure": {
            "source": {
                "schema": s6_deep_space_closure["schema"],
                "path": "examples/settlement-006/deep-space-radiator-o2-closure.json",
                "bytes": s6_deep_space_closure_bytes,
                "sha256": s6_deep_space_closure_sha256,
                "frozen_unmodified": True,
            },
            "boundary_flags": {
                "physical_flight_ready": False,
                "habitability_assessed": False,
                "synthetic_illustrative_only": True,
                "sustainability": "not_assessed",
                "bg_gates_status": s6_deep_space_closure["bg_gates_status"],
            },
            "baseline_inputs": dict(s6_deep_space_closure["baseline_inputs"]),
            "passive_radiator_summary": {
                "augmented_delta_dry_mass_min_kg": pr["augmented_delta_dry_mass_min_kg"],
                "augmented_delta_dry_mass_max_kg": pr["augmented_delta_dry_mass_max_kg"],
                "augmented_delta_dry_mass_min_pct_of_m_dry": pr["augmented_delta_dry_mass_min_pct_of_m_dry"],
                "augmented_delta_dry_mass_max_pct_of_m_dry": pr["augmented_delta_dry_mass_max_pct_of_m_dry"],
                "cases": passive_cases,
            },
            "vapor_compression_heat_pump_summary": {
                "passive_290k_dominates_all_cases": bool(hp["passive_290k_dominates_all_cases"]),
                "carnot_efficiency_fraction": hp["carnot_efficiency_fraction"],
                "conclusion": hp["conclusion"],
                "cases": hp_cases,
            },
            "o2_closure_summary": {
                "stoichiometric_bounds": dict(o2["stoichiometric_bounds"]),
                "water_matched_breakeven": dict(o2["water_matched_breakeven"]),
                "tank_only_alternative_at_50pct_o2": {
                    "required_tanked_o2_kg": tank_alt["required_tanked_o2_kg"],
                    "extra_o2_consumable_kg": tank_alt["extra_o2_consumable_kg"],
                    "extra_tankage_hardware_25pct_kg": tank_alt["extra_tankage_hardware_25pct_kg"],
                    "total_extra_dry_mass_kg": tank_alt["total_extra_dry_mass_kg"],
                    "total_extra_dry_mass_pct_of_m_dry": tank_alt["total_extra_dry_mass_pct_of_m_dry"],
                    "hydrolox_450s_3p2kms_delta_wet_mass_kg": tank_ripples_by_id[
                        "cryo_hydrolox_450s__cislunar_transfer_3p2_kms"
                    ]["delta_wet_mass_kg"],
                    "storable_320s_4p5kms_delta_wet_mass_kg": tank_ripples_by_id[
                        "storable_chemical_320s__deep_space_transfer_4p5_kms"
                    ]["delta_wet_mass_kg"],
                },
                "sweep": o2_cases,
            },
        },
        "habitat_bus_closure_study": {
            "source": {
                "schema": s6_bus_closure["schema"],
                "path": "examples/settlement-006/habitat-bus-closure-study.json",
                "bytes": s6_bus_closure_bytes,
                "sha256": s6_bus_closure_sha256,
                "frozen_unmodified": True,
            },
            "womb_interface_export": dict(s6_bus_closure["womb_interface_export"]),
            "boundary_flags": {
                "physical_flight_ready": False,
                "habitability_assessed": False,
                "synthetic_illustrative_only": True,
                "sustainability": "not_assessed",
                "building_gates_status": s6_bus_closure["building_gates_status"],
            },
            "model_parameters": dict(s6_bus_closure["model_parameters"]),
            "summary_findings": dict(s6_bus_closure["summary_findings"]),
            "sites": bus_sites,
        },
    }


def _build_virtual_cell_adapter_readiness(
    contributions: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Aggregate ``virtual_cell_tool_hooks`` across all 14 contributions fail-closed.

    Returns ``(virtual_cell_adapter_readiness, virtual_cell_tool_hooks_summary)``.
    Every hook is strictly asserted to carry
    ``evidence_depth_cap == 'in_silico_or_synthetic_only'``,
    ``wet_lab_validation_required is True``, and
    ``clinical_or_therapeutic_authorized is False``, with ``0`` hooks counted
    toward empirical ``E1-E4`` longevity links.
    """
    hook_rows: list[dict[str, Any]] = []
    by_repo_counts: dict[str, int] = {}
    by_repo_adapters: dict[str, set[str]] = {}
    by_repo_statuses: dict[str, dict[str, int]] = {}
    by_repo_zone: dict[str, str] = {}
    by_adapter_hooks: dict[str, list[dict[str, Any]]] = {
        a: [] for a in CANONICAL_VIRTUAL_CELL_ADAPTERS
    }
    raw_model_family_counts: dict[str, int] = {}
    status_counts: dict[str, int] = {st: 0 for st in VIRTUAL_CELL_ADAPTER_STATUSES}
    seen_hook_ids: set[str] = set()

    for entry in contributions:
        repo = entry["repo"]
        zone_id = entry["zone_id"]
        by_repo_zone[repo] = zone_id
        hooks = entry["data"].get("virtual_cell_tool_hooks", [])
        by_repo_counts[repo] = len(hooks)
        by_repo_adapters[repo] = set()
        by_repo_statuses[repo] = {st: 0 for st in VIRTUAL_CELL_ADAPTER_STATUSES}

        for hook in hooks:
            hid = hook["hook_id"]
            if hid in seen_hook_ids:
                raise OperationsError(f"duplicate virtual_cell_tool_hooks hook_id: {hid!r}")
            seen_hook_ids.add(hid)

            # Fail-closed epistemic boundary assertions on every hook.
            if hook["evidence_depth_cap"] != VIRTUAL_CELL_EVIDENCE_DEPTH_CAP:
                raise OperationsError(
                    f"virtual-cell hook {hid!r} violates evidence_depth_cap: "
                    f"{hook['evidence_depth_cap']!r}"
                )
            if hook["wet_lab_validation_required"] is not True:
                raise OperationsError(
                    f"virtual-cell hook {hid!r} must require wet_lab_validation_required=true"
                )
            if hook["clinical_or_therapeutic_authorized"] is not False:
                raise OperationsError(
                    f"virtual-cell hook {hid!r} must keep clinical_or_therapeutic_authorized=false"
                )

            raw_fam = hook["model_family"]
            canon_adapter = canonical_adapter_for_model_family(raw_fam)
            st = hook["adapter_status"]
            domains = sorted(VIRTUAL_CELL_REPO_DOMAINS.get(repo, ()))

            raw_model_family_counts[raw_fam] = raw_model_family_counts.get(raw_fam, 0) + 1
            status_counts[st] = status_counts.get(st, 0) + 1
            by_repo_statuses[repo][st] = by_repo_statuses[repo].get(st, 0) + 1
            by_repo_adapters[repo].add(canon_adapter)

            row = {
                "repo": repo,
                "zone_id": zone_id,
                "domains": domains,
                "hook_id": hid,
                "canonical_adapter": canon_adapter,
                "model_family": raw_fam,
                "adapter_status": st,
                "modality": hook["modality"],
                "evidence_depth_cap": hook["evidence_depth_cap"],
                "wet_lab_validation_required": True,
                "clinical_or_therapeutic_authorized": False,
                "counted_toward_empirical_longevity_links": 0,
                "source_ref": hook["source_ref"],
                "notes": hook["notes"],
            }
            hook_rows.append(row)
            by_adapter_hooks.setdefault(canon_adapter, []).append(row)

    hook_rows.sort(key=lambda r: (r["repo"], r["hook_id"]))

    populated_repos = sorted(r for r, cnt in by_repo_counts.items() if cnt > 0)
    unpopulated_repos = sorted(r for r, cnt in by_repo_counts.items() if cnt == 0)

    per_repo_summary: list[dict[str, Any]] = []
    for repo in populated_repos:
        adapters = sorted(by_repo_adapters[repo])
        per_repo_summary.append({
            "repo": repo,
            "zone_id": by_repo_zone[repo],
            "domains": sorted(VIRTUAL_CELL_REPO_DOMAINS.get(repo, ())),
            "cosmetic_subdomain": VIRTUAL_CELL_COSMETIC_SUBDOMAINS.get(repo),
            "hook_count": by_repo_counts[repo],
            "canonical_adapter_count": len(adapters),
            "canonical_adapters": adapters,
            "adapter_status_counts": by_repo_statuses[repo],
        })

    per_adapter_summary: list[dict[str, Any]] = []
    covered_canonical: list[str] = []
    for adapter in CANONICAL_VIRTUAL_CELL_ADAPTERS:
        rows_for_a = by_adapter_hooks.get(adapter, [])
        repos_for_a = sorted({r["repo"] for r in rows_for_a})
        raw_slugs_for_a = sorted({r["model_family"] for r in rows_for_a})
        domains_for_a = sorted({d for r in rows_for_a for d in r["domains"]})
        st_counts_for_a = {st: 0 for st in VIRTUAL_CELL_ADAPTER_STATUSES}
        for r in rows_for_a:
            st_counts_for_a[r["adapter_status"]] += 1
        if rows_for_a:
            covered_canonical.append(adapter)
        per_adapter_summary.append({
            "canonical_adapter": adapter,
            "hook_count": len(rows_for_a),
            "repo_count": len(repos_for_a),
            "repos": repos_for_a,
            "raw_model_family_slugs": raw_slugs_for_a,
            "domains": domains_for_a,
            "adapter_status_counts": st_counts_for_a,
            "all_capped_in_silico_or_synthetic_only": all(
                r["evidence_depth_cap"] == VIRTUAL_CELL_EVIDENCE_DEPTH_CAP for r in rows_for_a
            ),
            "all_wet_lab_validation_required": all(
                r["wet_lab_validation_required"] is True for r in rows_for_a
            ),
            "any_clinical_or_therapeutic_authorized": any(
                r["clinical_or_therapeutic_authorized"] is True for r in rows_for_a
            ),
        })

    # Include any non-canonical adapters if ever added in future contributions.
    extra_adapters = sorted(set(by_adapter_hooks.keys()) - set(CANONICAL_VIRTUAL_CELL_ADAPTERS))
    for adapter in extra_adapters:
        rows_for_a = by_adapter_hooks[adapter]
        repos_for_a = sorted({r["repo"] for r in rows_for_a})
        raw_slugs_for_a = sorted({r["model_family"] for r in rows_for_a})
        domains_for_a = sorted({d for r in rows_for_a for d in r["domains"]})
        st_counts_for_a = {st: 0 for st in VIRTUAL_CELL_ADAPTER_STATUSES}
        for r in rows_for_a:
            st_counts_for_a[r["adapter_status"]] += 1
        per_adapter_summary.append({
            "canonical_adapter": adapter,
            "hook_count": len(rows_for_a),
            "repo_count": len(repos_for_a),
            "repos": repos_for_a,
            "raw_model_family_slugs": raw_slugs_for_a,
            "domains": domains_for_a,
            "adapter_status_counts": st_counts_for_a,
            "all_capped_in_silico_or_synthetic_only": all(
                r["evidence_depth_cap"] == VIRTUAL_CELL_EVIDENCE_DEPTH_CAP for r in rows_for_a
            ),
            "all_wet_lab_validation_required": all(
                r["wet_lab_validation_required"] is True for r in rows_for_a
            ),
            "any_clinical_or_therapeutic_authorized": any(
                r["clinical_or_therapeutic_authorized"] is True for r in rows_for_a
            ),
        })

    domain_coverage: dict[str, dict[str, Any]] = {}
    for dom in VIRTUAL_CELL_DOMAINS_ORDER:
        dom_repos = sorted(r for r in populated_repos if dom in VIRTUAL_CELL_REPO_DOMAINS.get(r, ()))
        dom_hooks = [r for r in hook_rows if dom in r["domains"]]
        dom_adapters = sorted({r["canonical_adapter"] for r in dom_hooks})
        dom_entry: dict[str, Any] = {
            "domain": dom,
            "repo_count": len(dom_repos),
            "repos": dom_repos,
            "hook_count_non_disjoint": len(dom_hooks),
            "canonical_adapter_count": len(dom_adapters),
            "canonical_adapters": dom_adapters,
        }
        if dom == "cosmetic_hair_iris_mouth":
            dom_entry["subdomains"] = {
                sub: sorted(r for r, s in VIRTUAL_CELL_COSMETIC_SUBDOMAINS.items() if s == sub and r in populated_repos)
                for sub in ("hair_follicle", "iris_pigmentation", "mouth_oral_periodontal")
            }
            dom_entry["overlap_note"] = (
                "regen-workbench spans both regenerative_anti_aging and "
                "cosmetic_hair_iris_mouth (dental/periodontal/gingival mouth niche fixtures); "
                "per-domain hook_count_non_disjoint sums are therefore non-disjoint while "
                "top-level total_hook_count deduplicates strictly."
            )
        domain_coverage[dom] = dom_entry

    all_capped = all(r["evidence_depth_cap"] == VIRTUAL_CELL_EVIDENCE_DEPTH_CAP for r in hook_rows)
    all_wet_lab = all(r["wet_lab_validation_required"] is True for r in hook_rows)
    any_clinical = any(r["clinical_or_therapeutic_authorized"] is True for r in hook_rows)
    if not (all_capped and all_wet_lab and not any_clinical):
        raise OperationsError("virtual_cell_adapter_readiness safety invariant failed")

    readiness_block: dict[str, Any] = {
        "methodology_note": VIRTUAL_CELL_READINESS_METHODOLOGY,
        "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
        "all_capped_in_silico_or_synthetic_only": True,
        "all_wet_lab_validation_required": True,
        "any_clinical_or_therapeutic_authorized": False,
        "clinical_or_therapeutic_authorized": False,
        "counted_toward_empirical_longevity_links": 0,
        "total_hook_count": len(hook_rows),
        "populated_repo_count": len(populated_repos),
        "populated_repos": populated_repos,
        "unpopulated_repo_count": len(unpopulated_repos),
        "unpopulated_repos": unpopulated_repos,
        "canonical_adapter_vocabulary": list(CANONICAL_VIRTUAL_CELL_ADAPTERS),
        "model_family_aliases": dict(VIRTUAL_CELL_MODEL_FAMILY_ALIASES),
        "canonical_adapter_covered_count": len(covered_canonical),
        "canonical_adapters_covered": covered_canonical,
        "all_9_canonical_adapters_covered": (
            set(CANONICAL_VIRTUAL_CELL_ADAPTERS).issubset(set(covered_canonical))
        ),
        "raw_model_family_counts": dict(sorted(raw_model_family_counts.items())),
        "adapter_status_counts": status_counts,
        "per_repo_counts": {r: by_repo_counts[r] for r in populated_repos},
        "per_adapter_counts": {
            row["canonical_adapter"]: row["hook_count"] for row in per_adapter_summary
        },
        "per_repo": per_repo_summary,
        "per_adapter": per_adapter_summary,
        "domain_coverage": domain_coverage,
        "hooks": hook_rows,
    }

    hooks_summary_block: dict[str, Any] = {
        "all_capped_in_silico_or_synthetic_only": True,
        "all_wet_lab_validation_required": True,
        "any_clinical_or_therapeutic_authorized": False,
        "counted_toward_empirical_longevity_links": 0,
        "total_hook_count": len(hook_rows),
        "populated_repo_count": len(populated_repos),
        "canonical_adapter_covered_count": len(covered_canonical),
        "adapter_status_counts": status_counts,
    }
    return readiness_block, hooks_summary_block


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
    s6_deep_space_closure: dict[str, Any],
    s6_deep_space_closure_sha256: str,
    s6_deep_space_closure_bytes: int,
    s6_bus_closure: dict[str, Any],
    s6_bus_closure_sha256: str,
    s6_bus_closure_bytes: int,
    pyrolysis_bosch: dict[str, Any],
    pyrolysis_bosch_sha256: str,
    pyrolysis_bosch_bytes: int,
    transient_bus: dict[str, Any],
    transient_bus_sha256: str,
    transient_bus_bytes: int,
) -> dict[str, Any]:
    """Run deterministic settlement-007 Allocator v5, deep-physics integration, virtual-cell readiness & longevity audit."""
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

    # Step 1: Primary baseline_r0 allocation under prefer_non_humanoid_stationary_first.
    baseline_core = _run_core_allocation(
        scenario, cap_records, task_records, tie_break_mode=PRIMARY_TIE_BREAK_MODE
    )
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

    # Step 4: 12-Hallmark Evidence-Depth & owner_review_status Audit (strictly excludes virtual_cell_tool_hooks).
    hallmark_rows: list[dict[str, Any]] = []
    uncovered_hallmarks: list[str] = []
    research_uncovered_hallmarks: list[str] = []
    thin_evidence_hallmarks: list[str] = []
    non_thin_evidence_hallmarks: list[str] = []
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
        else:
            non_thin_evidence_hallmarks.append(hallmark)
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

    # Step 4B: Virtual-Cell Adapter Readiness Aggregation (strictly isolated from empirical longevity counts).
    virtual_cell_readiness, virtual_cell_hooks_summary = _build_virtual_cell_adapter_readiness(
        contributions
    )

    # Step 5: 4-Scenario Counterfactual CAP-INC Simulation under PRIMARY_TIE_BREAK_MODE
    # plus side-by-side LEGACY_COMPARISON_TIE_BREAK_MODE ('standard') traceability.
    same_fleet_caps = _build_counterfactual_caps(cap_records, relief_sites=frozenset())
    same_fleet_core = _run_core_allocation(
        scenario, same_fleet_caps, task_records, tie_break_mode=PRIMARY_TIE_BREAK_MODE
    )

    targeted_relief_sites_list = [
        sid
        for sid in site_order
        if same_fleet_core["site_metrics_dec"][sid]["humanoid_capacity_dec"] > 0
        and same_fleet_core["site_metrics_dec"][sid]["humanoid_remaining_dec"] == 0
        and sid not in CAP_INC_EXCLUDED_SITES
    ]
    targeted_relief_sites = frozenset(targeted_relief_sites_list)
    targeted_caps = _build_counterfactual_caps(cap_records, relief_sites=targeted_relief_sites)
    targeted_core = _run_core_allocation(
        scenario, targeted_caps, task_records, tie_break_mode=PRIMARY_TIE_BREAK_MODE
    )

    full_relief_sites = frozenset(
        sid for sid in site_order if FLEET_RELIEF_HOURS_BY_SITE.get(sid, Decimal(0)) > 0
    )
    full_caps = _build_counterfactual_caps(cap_records, relief_sites=full_relief_sites)
    full_core = _run_core_allocation(
        scenario, full_caps, task_records, tie_break_mode=PRIMARY_TIE_BREAK_MODE
    )

    scenario_runs: list[tuple[str, str, list[tuple[str, dict[str, Any]]], dict[str, Any]]] = [
        (
            "baseline_r0",
            "Unmodified 14-repo settlement-007 R0 baseline contributions under prefer_non_humanoid_stationary_first.",
            cap_records,
            baseline_core,
        ),
        (
            "post_cap_inc_same_fleet",
            "Counterfactual 4 active hardware skill unlocks (instrument_operation, planting_harvesting, liquid_handling, irrigation_maintenance excl. satellite-platform) on unchanged baseline humanoid pools under prefer_non_humanoid_stationary_first.",
            same_fleet_caps,
            same_fleet_core,
        ),
        (
            "post_cap_inc_targeted_fleet_relief",
            "Counterfactual 4 active hardware skill unlocks plus +1 Pocket Pal unit ONLY on sites that saturated in post_cap_inc_same_fleet under prefer_non_humanoid_stationary_first.",
            targeted_caps,
            targeted_core,
        ),
        (
            "post_cap_inc_full_fleet_relief",
            "Counterfactual 4 active hardware skill unlocks plus 8-site +1 Pocket Pal full relief comparison baseline under prefer_non_humanoid_stationary_first.",
            full_caps,
            full_core,
        ),
    ]

    counterfactual_scenarios = [
        _format_counterfactual_scenario(scenario, sname, sdesc, score, baseline_core)
        for sname, sdesc, _, score in scenario_runs
    ]

    # Legacy standard tie-break runs for exact wave-to-wave traceability.
    legacy_runs: dict[str, dict[str, Any]] = {}
    for sname, _, scaps, _ in scenario_runs:
        legacy_runs[sname] = _run_core_allocation(
            scenario, scaps, task_records, tie_break_mode=LEGACY_COMPARISON_TIE_BREAK_MODE
        )
    legacy_base = legacy_runs["baseline_r0"]

    legacy_comparison_scenarios: list[dict[str, Any]] = []
    all_portfolio_crew_match = True
    all_per_site_crew_match = True
    zero_fab_to_hum_primary = True
    charging_saved_by_scenario: dict[str, str] = {}

    for sname, _, _, prim_core in scenario_runs:
        std_core = legacy_runs[sname]
        p_crew = prim_core["grand_crew"]
        s_crew = std_core["grand_crew"]
        p_freed = baseline_core["grand_crew"] - p_crew
        s_freed = legacy_base["grand_crew"] - s_crew
        port_match = p_crew == s_crew and p_freed == s_freed
        site_match = all(
            prim_core["site_metrics_dec"][sid]["crew_dec"]
            == std_core["site_metrics_dec"][sid]["crew_dec"]
            for sid in site_order
        )
        all_portfolio_crew_match = all_portfolio_crew_match and port_match
        all_per_site_crew_match = all_per_site_crew_match and site_match

        p_hum = prim_core["grand_by_class"]["humanoid"]
        s_hum = std_core["grand_by_class"]["humanoid"]
        hum_saved = s_hum - p_hum
        p_fab = prim_core["grand_by_class"]["fabrication_bay"]
        s_fab = std_core["grand_by_class"]["fabrication_bay"]
        fab_retained = p_fab - s_fab
        p_chg = p_hum * POCKET_PAL_KWH_PER_ROBOT_HOUR
        s_chg = s_hum * POCKET_PAL_KWH_PER_ROBOT_HOUR
        chg_saved = s_chg - p_chg
        charging_saved_by_scenario[sname] = fmt_decimal(chg_saved)

        p_disp = _measure_cross_class_displacement("baseline_r0", baseline_core, sname, prim_core)
        s_disp = _measure_cross_class_displacement("baseline_r0", legacy_base, sname, std_core)
        if parse_nonneg_decimal_str(p_disp["fabrication_bay_to_humanoid_hours"]) != 0:
            zero_fab_to_hum_primary = False

        per_site_rows: list[dict[str, Any]] = []
        for sid in site_order:
            pm = prim_core["site_metrics_dec"][sid]
            sm = std_core["site_metrics_dec"][sid]
            s_chg_saved = (
                sm["humanoid_allocated_dec"] - pm["humanoid_allocated_dec"]
            ) * POCKET_PAL_KWH_PER_ROBOT_HOUR
            per_site_rows.append({
                "site_id": sid,
                "primary_crew_hours": fmt_decimal(pm["crew_dec"]),
                "legacy_standard_crew_hours": fmt_decimal(sm["crew_dec"]),
                "crew_delta_hours": fmt_decimal(pm["crew_dec"] - sm["crew_dec"]),
                "primary_humanoid_hours": fmt_decimal(pm["humanoid_allocated_dec"]),
                "legacy_standard_humanoid_hours": fmt_decimal(sm["humanoid_allocated_dec"]),
                "humanoid_hours_saved_vs_legacy_standard": fmt_decimal(
                    sm["humanoid_allocated_dec"] - pm["humanoid_allocated_dec"]
                ),
                "primary_fabrication_bay_hours": fmt_decimal(pm["fabrication_bay_allocated_dec"]),
                "legacy_standard_fabrication_bay_hours": fmt_decimal(
                    sm["fabrication_bay_allocated_dec"]
                ),
                "primary_pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(
                    pm["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
                ),
                "legacy_standard_pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(
                    sm["humanoid_allocated_dec"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
                ),
                "charging_saved_vs_legacy_standard_kwh_per_week": fmt_decimal(s_chg_saved),
            })

        legacy_comparison_scenarios.append({
            "scenario_name": sname,
            "primary_crew_hours": fmt_decimal(p_crew),
            "legacy_standard_crew_hours": fmt_decimal(s_crew),
            "crew_hours_delta": fmt_decimal(p_crew - s_crew),
            "primary_crew_hours_freed_vs_baseline": fmt_decimal(p_freed),
            "legacy_standard_crew_hours_freed_vs_baseline": fmt_decimal(s_freed),
            "portfolio_crew_hours_identical": port_match,
            "per_site_crew_hours_identical": site_match,
            "primary_humanoid_allocated_hours": fmt_decimal(p_hum),
            "legacy_standard_humanoid_allocated_hours": fmt_decimal(s_hum),
            "humanoid_hours_saved_vs_legacy_standard": fmt_decimal(hum_saved),
            "primary_fabrication_bay_allocated_hours": fmt_decimal(p_fab),
            "legacy_standard_fabrication_bay_allocated_hours": fmt_decimal(s_fab),
            "fabrication_bay_hours_retained_vs_legacy_standard": fmt_decimal(fab_retained),
            "primary_pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(p_chg),
            "legacy_standard_pocket_pal_allocated_charging_kwh_per_week": fmt_decimal(s_chg),
            "pocket_pal_charging_saved_vs_legacy_standard_kwh_per_week": fmt_decimal(chg_saved),
            "pocket_pal_charging_saved_vs_legacy_standard_kwh_per_day": fmt_decimal(
                chg_saved / Decimal(7)
            ),
            "primary_fab_to_humanoid_displacement_vs_baseline_hours": p_disp[
                "fabrication_bay_to_humanoid_hours"
            ],
            "legacy_standard_fab_to_humanoid_displacement_vs_baseline_hours": s_disp[
                "fabrication_bay_to_humanoid_hours"
            ],
            "sites": per_site_rows,
        })

    prim_fab_values = {
        fmt_decimal(score["grand_by_class"]["fabrication_bay"]) for _, _, _, score in scenario_runs
    }
    standard_legacy_tie_break_comparison = {
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
        "legacy_comparison_tie_break_mode": LEGACY_COMPARISON_TIE_BREAK_MODE,
        "methodology_note": (
            "Side-by-side wave-to-wave comparison of settlement-007 primary "
            "tie-break policy prefer_non_humanoid_stationary_first against "
            "legacy standard (-rem_cap, cap_id) tie-breaking across all 4 "
            "counterfactual scenarios and all 9 sites. Confirms 0 crew hours "
            "lost at every site and 0 h/wk fabrication_bay -> humanoid "
            "displacement."
        ),
        "identical_portfolio_crew_hours_all_scenarios": all_portfolio_crew_match,
        "identical_per_site_crew_hours_all_scenarios": all_per_site_crew_match,
        "zero_fabrication_bay_to_humanoid_displacement_in_primary": zero_fab_to_hum_primary,
        "primary_fabrication_bay_hours_invariant_across_scenarios": len(prim_fab_values) == 1,
        "primary_fabrication_bay_invariant_hours_per_week": fmt_decimal(
            baseline_core["grand_by_class"]["fabrication_bay"]
        ),
        "primary_humanoid_hours_invariant_targeted_vs_full": (
            targeted_core["grand_by_class"]["humanoid"] == full_core["grand_by_class"]["humanoid"]
        ),
        "primary_humanoid_targeted_and_full_hours_per_week": fmt_decimal(
            targeted_core["grand_by_class"]["humanoid"]
        ),
        "charging_saved_vs_legacy_standard_kwh_per_week_by_scenario": charging_saved_by_scenario,
        "scenarios": legacy_comparison_scenarios,
    }

    # Targeted vs Full relief comparison (under primary stationary-first policy).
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
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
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

    # Per-task counterfactual assignments (all 4 scenarios x all expanded units under primary mode).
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

    # Cross-class performer displacement under primary stationary-first policy (verified 0).
    cross_class_displacement = {
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
        "methodology_note": (
            "Measures hours shifted between non-crew automation classes across "
            "all 6 counterfactual scenario pairs under primary "
            "prefer_non_humanoid_stationary_first tie-breaking. Confirms 0 h/wk "
            "fabrication_bay -> humanoid displacement across all pairs."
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
            "post_cap_inc_same_fleet",
            same_fleet_core,
            "post_cap_inc_targeted_fleet_relief",
            targeted_core,
        ),
        "full_relief_vs_same_fleet": _measure_cross_class_displacement(
            "post_cap_inc_same_fleet",
            same_fleet_core,
            "post_cap_inc_full_fleet_relief",
            full_core,
        ),
        "full_relief_vs_targeted_relief": _measure_cross_class_displacement(
            "post_cap_inc_targeted_fleet_relief",
            targeted_core,
            "post_cap_inc_full_fleet_relief",
            full_core,
        ),
    }

    counterfactual_block = {
        "counterfactual_simulation_only": True,
        "readiness": "R0",
        "physical_operation_authorized": False,
        "sterile_fluid_path": False,
        "gates_status": "BG-001..015 UNRESOLVED",
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
        "legacy_comparison_tie_break_mode": LEGACY_COMPARISON_TIE_BREAK_MODE,
        "methodology_note": COUNTERFACTUAL_CAP_INC_METHODOLOGY,
        "cap_inc_hardware_skills_added": list(CAP_INC_HARDWARE_SKILLS),
        "cap_inc_excluded_sites": sorted(CAP_INC_EXCLUDED_SITES),
        "pocket_pal_kwh_per_robot_hour": fmt_decimal(POCKET_PAL_KWH_PER_ROBOT_HOUR),
        "targeted_vs_full_relief_comparison": targeted_vs_full_comparison,
        "scenarios": counterfactual_scenarios,
        "cross_class_displacement": cross_class_displacement,
        "counterfactual_task_assignments": counterfactual_task_assignments,
    }

    # Step 6: Energy, Thermal, Deep-Physics Pyrolysis/Bosch & Transient Bus Overlay.
    deep_space_delta = _build_deep_space_14_repo_delta(
        base_balance=base_balance,
        deep_space_ledgers=deep_space_ledgers,
        deep_space_ledgers_sha256=deep_space_ledgers_sha256,
        deep_space_ledgers_bytes=deep_space_ledgers_bytes,
        retired_repos=retired_repos,
    )
    closure_trade_studies = _build_closure_trade_integration(
        s6_deep_space_closure=s6_deep_space_closure,
        s6_deep_space_closure_sha256=s6_deep_space_closure_sha256,
        s6_deep_space_closure_bytes=s6_deep_space_closure_bytes,
        s6_bus_closure=s6_bus_closure,
        s6_bus_closure_sha256=s6_bus_closure_sha256,
        s6_bus_closure_bytes=s6_bus_closure_bytes,
        pyrolysis_bosch=pyrolysis_bosch,
        pyrolysis_bosch_sha256=pyrolysis_bosch_sha256,
        pyrolysis_bosch_bytes=pyrolysis_bosch_bytes,
        transient_bus=transient_bus,
        transient_bus_sha256=transient_bus_sha256,
        transient_bus_bytes=transient_bus_bytes,
    )
    bus_sites_by_id = {
        s["site_id"]: s for s in closure_trade_studies["habitat_bus_closure_study"]["sites"]
    }
    tb_sites_by_id = {
        s["site_id"]: s for s in closure_trade_studies["transient_bus_storage_study"]["sites"]
    }
    pb_block = closure_trade_studies["deep_space_o2_pyrolysis_bosch_trade"]
    pb_regimes_by_id = {r["regime_id"]: r for r in pb_block["regimes"]}
    pb_reg_b = pb_regimes_by_id["regime_b_water_matched_53p88pct"]
    pb_reg_c_ppa = pb_regimes_by_id["regime_c_ppa_ceiling_80pct"]
    pb_reg_c2 = pb_regimes_by_id["regime_c2_co2_stoich_ceiling_83p10pct"]
    pb_reg_b_by_arch = {a["architecture_id"]: a for a in pb_reg_b["architectures"]}
    pb_reg_c2_by_arch = {a["architecture_id"]: a for a in pb_reg_c2["architectures"]}

    ds_pyrolysis_site_summary = {
        "water_matched_o2_recovery_pct": pb_reg_b["o2_recovery_pct"],
        "water_matched_partial_ppa_ch4_split_pct": pb_reg_b["required_ppa_ch4_split_pct"],
        "water_matched_partial_ppa_c2h2_vented_kg_per_day": pb_reg_b_by_arch["sabatier_plus_ppa"][
            "c2h2_vented_kg_per_day"
        ],
        "water_matched_partial_ppa_solid_c_180d_kg": pb_reg_b_by_arch["sabatier_plus_ppa"][
            "solid_carbon_180d_kg"
        ],
        "water_matched_partial_ppa_50k_dry_mass_258d_kg": pb_block["summary_findings"][
            "water_matched_partial_ppa_50k_dry_mass_258d_kg"
        ],
        "water_matched_partial_ppa_beats_tank_only_258d_50k": bool(
            pb_block["summary_findings"]["water_matched_partial_ppa_beats_tank_only_258d_50k"]
        ),
        "water_matched_mode_a_solid_c_180d_kg": pb_block["summary_findings"][
            "water_matched_mode_a_solid_c_180d_kg"
        ],
        "ppa_max_o2_recovery_pct": pb_reg_c_ppa["o2_recovery_pct"],
        "co2_ceiling_o2_recovery_pct": pb_reg_c2["o2_recovery_pct"],
        "co2_ceiling_ppa_feasible": bool(pb_block["summary_findings"]["co2_ceiling_ppa_feasible"]),
        "co2_ceiling_mode_a_solid_c_180d_kg": pb_reg_c2_by_arch[
            "sabatier_plus_ch4_pyrolysis_mode_a"
        ]["solid_carbon_180d_kg"],
        "co2_ceiling_mode_b_solid_c_180d_kg": pb_reg_c2_by_arch["standalone_bosch_mode_b"][
            "solid_carbon_180d_kg"
        ],
    }

    florida_wet_base_share_pct = (
        FLORIDA_COMPOUND_MIDDAY_BASE_KWH_D / FLORIDA_CURTAILED_WET_KWH_D * Decimal(100)
    )
    florida_wet_plus1_share_pct = (
        FLORIDA_COMPOUND_MIDDAY_PLUS1_KWH_D / FLORIDA_CURTAILED_WET_KWH_D * Decimal(100)
    )
    florida_reference = {
        "site_id": "earth-surface-rural-florida",
        "source_ref": "rural-florida-agriculture:examples/settlement-006/storm-resilience-and-nutrient-replenishment.json",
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

        bus_site = bus_sites_by_id.get(sid)
        tb_site_raw = tb_sites_by_id.get(sid)
        tb_site_summary: dict[str, Any] | None = None
        if tb_site_raw is not None:
            cases_by_id = {c["case_id"]: c for c in tb_site_raw["cases"]}
            tb_site_summary = {
                "cycle_hours": tb_site_raw["cycle_hours"],
                "s6_static_li_ion_pack_mass_kg": tb_site_raw["s6_steady_state_reference"][
                    "static_dark_period_li_ion_pack_mass_kg"
                ],
                "transient_pure_pv_li_ion_pack_mass_kg": cases_by_id[
                    "pure_pv_li_ion_led_2p4_baseline"
                ]["li_ion_pack_mass_kg"],
                "transient_pure_pv_penalty_vs_s6_static_pct": tb_site_raw[
                    "transient_pure_pv_penalty_vs_s6_static_pct"
                ],
                "transient_pure_pv_led_4p0_dark_shed_li_ion_kg": cases_by_id[
                    "pure_pv_li_ion_led_4p0_dark_shed"
                ]["li_ion_pack_mass_kg"],
                "hybrid_20kwe_li_ion_pack_mass_kg": cases_by_id["hybrid_20kwe_fission_pv_batt"][
                    "li_ion_pack_mass_kg"
                ],
                "hybrid_25kwe_li_ion_pack_mass_kg": cases_by_id["hybrid_25kwe_fission_pv_batt"][
                    "li_ion_pack_mass_kg"
                ],
                "hybrid_30kwe_li_ion_pack_mass_kg": cases_by_id["hybrid_30kwe_fission_pv_batt"][
                    "li_ion_pack_mass_kg"
                ],
                "hybrid_20_to_30kwe_li_ion_mass_range_kg": list(
                    tb_site_raw["hybrid_20_to_30kwe_li_ion_mass_range_kg"]
                ),
                "hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range": list(
                    tb_site_raw["hybrid_20_to_30kwe_reduction_vs_s6_static_pct_range"]
                ),
                "fission_43kwe_48h_failover_li_ion_kg": cases_by_id[
                    "fission_43kwe_scram_48h_48h_batt"
                ]["li_ion_pack_mass_kg"],
                "fission_43kwe_n_plus_1_li_ion_kg": cases_by_id["fission_43kwe_n_plus_1"][
                    "li_ion_pack_mass_kg"
                ],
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
            if tb_site_summary is not None and bus_site is not None:
                note = (
                    f"Bus closure ({bus_site['coupled_deficit_kwh_per_day']} kWh/d deficit) + "
                    f"{tb_site_summary['cycle_hours']}h transient dispatch: pure PV Li-ion "
                    f"{tb_site_summary['transient_pure_pv_li_ion_pack_mass_kg']} kg "
                    f"(+{tb_site_summary['transient_pure_pv_penalty_vs_s6_static_pct']}% vs s006 static), "
                    f"hybrid 20-30 kWe {tb_site_summary['hybrid_20_to_30kwe_li_ion_mass_range_kg'][0]}.."
                    f"{tb_site_summary['hybrid_20_to_30kwe_li_ion_mass_range_kg'][1]} kg, "
                    f"43 kWe fission 48h failover {tb_site_summary['fission_43kwe_48h_failover_li_ion_kg']} kg."
                )
            elif bus_site is not None:
                note = (
                    f"Bus closure: coupled deficit {bus_site['coupled_deficit_kwh_per_day']} kWh/d "
                    f"({bus_site['coupled_incremental_continuous_kwe']} kWe inc; "
                    f"{bus_site['post_led_4p0_incremental_continuous_kwe']} kWe post-4.0 LED; "
                    f"arch={bus_site['primary_generation_architecture']})."
                )
            else:
                note = "Frozen settlement-002 electrical ledger."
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
                "stationary-first baseline allocates 0 h/wk humanoid (20.269618 h/wk fab bay)."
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
            note = (
                f"Comparative 5/5 transit ledger + Phase-1A >50% O2 pyrolysis/PPA/Bosch trade: "
                f"partial PPA (f_PPA={ds_pyrolysis_site_summary['water_matched_partial_ppa_ch4_split_pct']}%) "
                f"closes {ds_pyrolysis_site_summary['water_matched_o2_recovery_pct']}% O2 with 0 kg solid C "
                f"and {ds_pyrolysis_site_summary['water_matched_partial_ppa_50k_dry_mass_258d_kg']} kg dry mass at 50 K "
                f"(vs +252.268603 kg tank-only); full PPA caps at {ds_pyrolysis_site_summary['ppa_max_o2_recovery_pct']}% O2; "
                f"{ds_pyrolysis_site_summary['co2_ceiling_o2_recovery_pct']}% CO2 ceiling requires Mode A "
                f"({ds_pyrolysis_site_summary['co2_ceiling_mode_a_solid_c_180d_kg']} kg/180d C) or Mode B Bosch "
                f"({ds_pyrolysis_site_summary['co2_ceiling_mode_b_solid_c_180d_kg']} kg/180d C)."
            )

        legacy_savings_by_sc = {
            sname: fmt_decimal(
                (
                    legacy_runs[sname]["site_metrics_dec"][sid]["humanoid_allocated_dec"]
                    - score["site_metrics_dec"][sid]["humanoid_allocated_dec"]
                )
                * POCKET_PAL_KWH_PER_ROBOT_HOUR
            )
            for sname, _, _, score in scenario_runs
        }

        overlay_sites.append({
            "site_id": sid,
            "tier": tier,
            "settlement_002_electrical": s2_elec_block,
            "habitat_bus_closure": bus_site,
            "transient_bus_storage": tb_site_summary,
            "deep_space_pyrolysis_bosch": ds_pyrolysis_site_summary if sid == "deep-space-ship" else None,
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
                "charging_saved_vs_legacy_standard_kwh_per_week": legacy_savings_by_sc,
            },
            "overlay_note": note,
        })

    portfolio_pocket_pal_charging: dict[str, Any] = {}
    base_cap_chg_wk = (
        sum(
            (baseline_core["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order),
            Decimal(0),
        )
        * POCKET_PAL_KWH_PER_ROBOT_HOUR
    )
    base_alloc_chg_wk = baseline_core["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
    for sname, _, _, score in scenario_runs:
        c_wk = (
            sum(
                (score["site_metrics_dec"][sid]["humanoid_capacity_dec"] for sid in site_order),
                Decimal(0),
            )
            * POCKET_PAL_KWH_PER_ROBOT_HOUR
        )
        a_wk = score["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
        legacy_a_wk = legacy_runs[sname]["grand_by_class"]["humanoid"] * POCKET_PAL_KWH_PER_ROBOT_HOUR
        portfolio_pocket_pal_charging[sname] = {
            "capacity_charging_kwh_per_week": fmt_decimal(c_wk),
            "capacity_charging_kwh_per_day": fmt_decimal(c_wk / Decimal(7)),
            "capacity_delta_vs_baseline_kwh_per_week": fmt_decimal(c_wk - base_cap_chg_wk),
            "allocated_charging_kwh_per_week": fmt_decimal(a_wk),
            "allocated_charging_kwh_per_day": fmt_decimal(a_wk / Decimal(7)),
            "allocated_delta_vs_baseline_kwh_per_week": fmt_decimal(a_wk - base_alloc_chg_wk),
            "legacy_standard_allocated_charging_kwh_per_week": fmt_decimal(legacy_a_wk),
            "charging_saved_vs_legacy_standard_kwh_per_week": fmt_decimal(legacy_a_wk - a_wk),
        }

    energy_and_thermal_overlay = {
        "methodology_note": ENERGY_THERMAL_OVERLAY_METHODOLOGY,
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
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

    report: dict[str, Any] = {
        "schema": ALLOCATION_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "horizon": scenario["horizon"],
        "primary_tie_break_mode": PRIMARY_TIE_BREAK_MODE,
        "legacy_comparison_tie_break_mode": LEGACY_COMPARISON_TIE_BREAK_MODE,
        "base_scenario": dict(scenario["base_scenario"]),
        "retired_repos": [dict(r) for r in scenario["retired_repos"]],
        "base_balance": {
            "schema": base_balance.get("schema"),
            "scenario_id": base_balance.get("scenario_id"),
            "path": "examples/settlement-002/balance/multisite-balance.json",
            "sha256": base_balance_sha256,
            "bytes": base_balance_bytes,
            "frozen_unmodified": True,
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
                "virtual_cell_tool_hook_count": len(entry["data"].get("virtual_cell_tool_hooks", [])),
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
            "virtual_cell_tool_hook_count": virtual_cell_readiness["total_hook_count"],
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
            "non_thin_evidence_hallmark_count": len(non_thin_evidence_hallmarks),
            "thin_evidence_hallmark_count": len(thin_evidence_hallmarks),
            "e0_only_hallmark_count": len(e0_only_hallmarks),
            "single_repo_hallmark_count": len(single_repo_hallmarks),
            "e4_claimed_hallmark_count": len(e4_claimed_hallmarks),
            "uncovered_hallmarks": uncovered_hallmarks,
            "research_uncovered_hallmarks": research_uncovered_hallmarks,
            "non_thin_evidence_hallmarks": non_thin_evidence_hallmarks,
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
        "virtual_cell_tool_hooks_summary": virtual_cell_hooks_summary,
        "virtual_cell_adapter_readiness": virtual_cell_readiness,
        "counterfactual_cap_inc_simulation": counterfactual_block,
        "standard_legacy_tie_break_comparison": standard_legacy_tie_break_comparison,
        "energy_and_thermal_overlay": energy_and_thermal_overlay,
        "closure_trade_studies": closure_trade_studies,
    }

    # Fail-closed contract validation via settlement_007_contract.validate_allocation().
    validate_allocation(report, scenario, scenario_sha256, raise_on_error=True)
    return report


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
        "primary_tie_break_mode",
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
    tie_mode = report["primary_tie_break_mode"]
    for s in report["site_summaries"]:
        by_cls = s["hours_by_performer_class"]
        cc = crosscheck_by_site[s["site_id"]]
        rows.append([
            s["site_id"],
            s["tier"],
            tie_mode,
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
    """Render ``counterfactual-cap-inc.csv`` (4 scenarios x (9 sites + PORTFOLIO_TOTAL) + legacy delta)."""
    cf = report["counterfactual_cap_inc_simulation"]
    leg_by_sc = {
        sc["scenario_name"]: sc
        for sc in report["standard_legacy_tie_break_comparison"]["scenarios"]
    }
    sim_only = "true" if cf["counterfactual_simulation_only"] else "false"
    readiness = cf["readiness"]
    phys_auth = "true" if cf["physical_operation_authorized"] else "false"
    sterile_path = "true" if cf["sterile_fluid_path"] else "false"
    gates_status = cf["gates_status"]
    tie_mode = report["primary_tie_break_mode"]

    headers = [
        "scenario_name",
        "site_id",
        "tier",
        "primary_tie_break_mode",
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
        "legacy_standard_humanoid_allocated_hours",
        "legacy_standard_fabrication_bay_allocated_hours",
        "legacy_standard_pocket_pal_allocated_charging_kwh_per_week",
        "charging_saved_vs_legacy_standard_kwh_per_week",
        "crew_delta_vs_legacy_standard_hours",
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
        leg_sc = leg_by_sc[name]
        leg_sites = {ls["site_id"]: ls for ls in leg_sc["sites"]}
        for s in sc["sites"]:
            ls = leg_sites[s["site_id"]]
            rows.append([
                name,
                s["site_id"],
                s["tier"],
                tie_mode,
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
                ls["legacy_standard_humanoid_hours"],
                ls["legacy_standard_fabrication_bay_hours"],
                ls["legacy_standard_pocket_pal_allocated_charging_kwh_per_week"],
                ls["charging_saved_vs_legacy_standard_kwh_per_week"],
                ls["crew_delta_hours"],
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
            tie_mode,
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
            leg_sc["legacy_standard_humanoid_allocated_hours"],
            leg_sc["legacy_standard_fabrication_bay_allocated_hours"],
            leg_sc["legacy_standard_pocket_pal_allocated_charging_kwh_per_week"],
            leg_sc["pocket_pal_charging_saved_vs_legacy_standard_kwh_per_week"],
            leg_sc["crew_hours_delta"],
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
    tie_mode = report["primary_tie_break_mode"]
    headers = [
        "scenario_name",
        "primary_tie_break_mode",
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
            tie_mode,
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
    """Render ``energy-thermal-overlay.csv`` (9 sites + PORTFOLIO_TOTAL, Phase-1A integrated)."""
    ov = report["energy_and_thermal_overlay"]
    fl = ov["florida_seasonal_microgrid_reference"]
    ds = ov["deep_space_ship_14_repo_ledger_sensitivity"]
    ds_rad_by_k = {r["sink_temperature_k"]: r for r in ds["ledger_1_radiator_sensitivity"]}
    pp_tot = ov["portfolio_pocket_pal_charging"]
    ds_cl = report["closure_trade_studies"]["deep_space_radiator_o2_closure"]
    ds_pr_by_k = {c["sink_temperature_k"]: c for c in ds_cl["passive_radiator_summary"]["cases"]}
    ds_o2_be = ds_cl["o2_closure_summary"]["water_matched_breakeven"]["breakeven_o2_recovery_pct"]
    ds_o2_ceil = ds_cl["o2_closure_summary"]["stoichiometric_bounds"][
        "pure_chemical_co2_stoichiometric_ceiling_pct"
    ]

    headers = [
        "site_id",
        "tier",
        "settlement_002_elec_supply_kwh_d",
        "settlement_002_elec_demand_kwh_d",
        "settlement_002_elec_net_kwh_d",
        "pruned_retired_elec_demand_kwh_d",
        "adjusted_14_repo_elec_demand_kwh_d",
        "adjusted_14_repo_elec_net_kwh_d",
        "bus_coupled_demand_kwh_d",
        "bus_coupled_deficit_kwh_d",
        "bus_thermal_overhead_kwh_d",
        "bus_coupled_incremental_kwe",
        "bus_post_led_4p0_incremental_kwe",
        "bus_led_4p0_deficit_closed_pct",
        "bus_cea_dehum_share_of_demand_pct",
        "bus_dark_period_li_ion_mass_kg",
        "bus_primary_generation_architecture",
        "transient_cycle_hours",
        "transient_pure_pv_li_ion_mass_kg",
        "transient_pure_pv_penalty_vs_s6_pct",
        "transient_hybrid_25kwe_li_ion_mass_kg",
        "transient_hybrid_20_30kwe_li_ion_range_kg",
        "transient_fission_48h_failover_li_ion_mass_kg",
        "transient_fission_n_plus_1_li_ion_mass_kg",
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
        "charging_saved_vs_legacy_std_baseline_kwh_wk",
        "charging_saved_vs_legacy_std_targeted_kwh_wk",
        "charging_saved_vs_legacy_std_full_kwh_wk",
        "deep_space_primary_heat_kw_14_repo",
        "deep_space_aug_heat_kw_14_repo",
        "deep_space_water_l_d_14_repo",
        "deep_space_margin_50k_aug_kw_14_repo",
        "deep_space_margin_200k_aug_kw_14_repo",
        "deep_space_margin_240k_aug_kw_14_repo",
        "deep_space_passive_290k_area_200k_m2",
        "deep_space_passive_290k_area_240k_m2",
        "deep_space_o2_water_matched_breakeven_pct",
        "deep_space_o2_co2_stoichiometric_ceiling_pct",
        "deep_space_water_matched_partial_ppa_split_pct",
        "deep_space_water_matched_partial_ppa_50k_dry_mass_258d_kg",
        "deep_space_water_matched_mode_a_solid_c_180d_kg",
        "deep_space_ppa_max_o2_recovery_pct",
        "deep_space_co2_ceiling_mode_a_solid_c_180d_kg",
        "deep_space_co2_ceiling_mode_b_solid_c_180d_kg",
        "overlay_note",
    ]
    rows: list[list[Any]] = []
    for s in ov["sites"]:
        sid = s["site_id"]
        e = s["settlement_002_electrical"]
        bus = s["habitat_bus_closure"]
        tb = s["transient_bus_storage"]
        pb = s["deep_space_pyrolysis_bosch"]
        pp = s["pocket_pal_charging_kwh_per_week"]
        cap = pp["capacity_envelope"]
        alloc_c = pp["allocated_utilization"]
        leg_sv = pp["charging_saved_vs_legacy_standard_kwh_per_week"]
        is_fl = sid == "earth-surface-rural-florida"
        is_ds = sid == "deep-space-ship"
        tb_range_str = (
            f"{tb['hybrid_20_to_30kwe_li_ion_mass_range_kg'][0]}..{tb['hybrid_20_to_30kwe_li_ion_mass_range_kg'][1]}"
            if tb
            else ""
        )
        rows.append([
            sid,
            s["tier"],
            e["supply_kwh_per_day"] if e["supply_kwh_per_day"] is not None else "",
            e["frozen_demand_kwh_per_day"] if e["frozen_demand_kwh_per_day"] is not None else "",
            e["frozen_net_kwh_per_day"] if e["frozen_net_kwh_per_day"] is not None else "",
            e["pruned_retired_demand_kwh_per_day"] if e["pruned_retired_demand_kwh_per_day"] is not None else "",
            e["active_14_repo_adjusted_demand_kwh_per_day"] if e["active_14_repo_adjusted_demand_kwh_per_day"] is not None else "",
            e["active_14_repo_adjusted_net_kwh_per_day"] if e["active_14_repo_adjusted_net_kwh_per_day"] is not None else "",
            bus["coupled_total_demand_kwh_per_day"] if bus else "",
            bus["coupled_deficit_kwh_per_day"] if bus else "",
            bus["first_order_thermal_overhead_kwh_per_day"] if bus else "",
            bus["coupled_incremental_continuous_kwe"] if bus else "",
            bus["post_led_4p0_incremental_continuous_kwe"] if bus else "",
            bus["led_4p0_coupled_deficit_closed_pct"] if bus else "",
            bus["cea_dehumidification_share_of_demand_pct"] if bus else "",
            bus["dark_period_li_ion_pack_mass_kg"] if bus else "",
            bus["primary_generation_architecture"] if bus else "",
            str(tb["cycle_hours"]) if tb else "",
            tb["transient_pure_pv_li_ion_pack_mass_kg"] if tb else "",
            tb["transient_pure_pv_penalty_vs_s6_static_pct"] if tb else "",
            tb["hybrid_25kwe_li_ion_pack_mass_kg"] if tb else "",
            tb_range_str,
            tb["fission_43kwe_48h_failover_li_ion_kg"] if tb else "",
            tb["fission_43kwe_n_plus_1_li_ion_kg"] if tb else "",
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
            leg_sv["baseline_r0"],
            leg_sv["post_cap_inc_targeted_fleet_relief"],
            leg_sv["post_cap_inc_full_fleet_relief"],
            ds["primary_heat_load_kw"]["active_14_repo"] if is_ds else "",
            ds["augmented_heat_load_with_l4_kw"]["active_14_repo"] if is_ds else "",
            ds["water_throughput_l_per_day"]["active_14_repo"] if is_ds else "",
            ds_rad_by_k["50"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["200"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_rad_by_k["240"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"] if is_ds else "",
            ds_pr_by_k["200"]["augmented_required_area_m2"] if is_ds else "",
            ds_pr_by_k["240"]["augmented_required_area_m2"] if is_ds else "",
            ds_o2_be if is_ds else "",
            ds_o2_ceil if is_ds else "",
            pb["water_matched_partial_ppa_ch4_split_pct"] if pb else "",
            pb["water_matched_partial_ppa_50k_dry_mass_258d_kg"] if pb else "",
            pb["water_matched_mode_a_solid_c_180d_kg"] if pb else "",
            pb["ppa_max_o2_recovery_pct"] if pb else "",
            pb["co2_ceiling_mode_a_solid_c_180d_kg"] if pb else "",
            pb["co2_ceiling_mode_b_solid_c_180d_kg"] if pb else "",
            s["overlay_note"],
        ])

    cmp = report["counterfactual_cap_inc_simulation"]["targeted_vs_full_relief_comparison"]
    leg_sav = report["standard_legacy_tie_break_comparison"][
        "charging_saved_vs_legacy_standard_kwh_per_week_by_scenario"
    ]
    rows.append([
        "PORTFOLIO_TOTAL",
        "portfolio_total",
        "", "", "", "", "", "",
        "", "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "", "",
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
        leg_sav["baseline_r0"],
        leg_sav["post_cap_inc_targeted_fleet_relief"],
        leg_sav["post_cap_inc_full_fleet_relief"],
        "", "", "", "", "", "", "", "", "", "",
        "", "", "", "", "", "",
        "Portfolio sum for Pocket Pal charging only; site-specific electrical/thermal/transient/closure ledgers are never summed across incompatible site envelopes.",
    ])
    return _csv_bytes(headers, rows)


def render_closure_trade_summary_csv(report: dict[str, Any]) -> bytes:
    """Render ``closure-trade-summary.csv`` integrating Phase-1A settlement-007 and baseline settlement-006 studies."""
    ct = report["closure_trade_studies"]
    pb = ct["deep_space_o2_pyrolysis_bosch_trade"]
    tb = ct["transient_bus_storage_study"]
    bus = ct["habitat_bus_closure_study"]
    ds = ct["deep_space_radiator_o2_closure"]

    headers = [
        "study_id",
        "category",
        "site_or_case_id",
        "primary_metric_label",
        "primary_metric_value",
        "secondary_metric_label",
        "secondary_metric_value",
        "tertiary_metric_label",
        "tertiary_metric_value",
        "boundary_or_conclusion",
        "source_sha256",
        "physical_flight_ready",
        "habitability_assessed",
        "sustainability",
        "gates_status",
    ]
    rows: list[list[Any]] = []

    # Phase-1A settlement-007: Deep-space >50% O2 pyrolysis / PPA / Bosch trade (16 cases)
    pb_sha = pb["source"]["sha256"]
    for reg in pb["regimes"]:
        for arch in reg["architectures"]:
            case_label = f"{reg['regime_id']}__{arch['architecture_id']}"
            if arch["feasible"]:
                rows.append([
                    "deep_space_o2_pyrolysis_bosch_trade",
                    f"o2_{reg['o2_recovery_pct']}pct_{arch['architecture_id']}",
                    case_label,
                    "inc_dry_mass_50k_258d_kg",
                    arch["inc_dry_mass_50k_258d_kg"],
                    "solid_carbon_180d_kg",
                    arch["solid_carbon_180d_kg"],
                    "inc_power_7kwh_kw",
                    arch["inc_power_7kwh_kw"],
                    (
                        f"feasible=true; o2={reg['o2_recovery_pct']}%; alpha={reg['required_ch4_h2_recovery_pct_alpha']}%; "
                        f"f_ppa={reg['required_ppa_ch4_split_pct']}%; zero_solid_c={str(arch['zero_solid_carbon']).lower()}; "
                        f"breakeven_50k={arch['breakeven_days_50k']} d ({arch['breakeven_status_50k']}); "
                        f"non_co2_o2={reg['min_non_co2_o2_required_kg_per_day']} kg/d"
                    ),
                    pb_sha,
                    "false",
                    "false",
                    "not_assessed",
                    "BG-001..015 UNRESOLVED",
                ])
            else:
                rows.append([
                    "deep_space_o2_pyrolysis_bosch_trade",
                    f"o2_{reg['o2_recovery_pct']}pct_{arch['architecture_id']}",
                    case_label,
                    "feasible",
                    "false",
                    "required_ppa_ch4_split_pct",
                    reg["required_ppa_ch4_split_pct"],
                    "required_ch4_h2_recovery_pct_alpha",
                    reg["required_ch4_h2_recovery_pct_alpha"],
                    f"feasible=false; {arch['infeasibility_reason']}",
                    pb_sha,
                    "false",
                    "false",
                    "not_assessed",
                    "BG-001..015 UNRESOLVED",
                ])

    # Phase-1A settlement-007: Moon (708 h) & Mars (720 h) transient bus storage study (26 cases)
    tb_sha = tb["source"]["sha256"]
    for site in tb["sites"]:
        sid = site["site_id"]
        for c in site["cases"]:
            rows.append([
                "transient_bus_storage_study",
                f"{sid}__{c['architecture_group']}",
                f"{sid}__{c['case_id']}",
                "li_ion_pack_mass_kg",
                c["li_ion_pack_mass_kg"],
                "li_ion_mass_reduction_vs_s6_static_pct",
                c["li_ion_mass_reduction_vs_s6_static_pct"],
                "service_fraction",
                c["service_fraction"],
                (
                    f"cycle={site['cycle_hours']}h; fission={c['base_fission_kwe']} kWe; "
                    f"pv={c['peak_pv_kwe']} kWe; scram={c['scram_duration_hours']}h; "
                    f"unserved={c['unserved_kwh']} kWh; atm/th/m_cross="
                    f"{str(c['atmosphere_crossing']).lower()}/{str(c['thermal_crossing']).lower()}/{str(c['maintenance_crossing']).lower()}"
                ),
                tb_sha,
                "false",
                "false",
                "not_assessed",
                "BG-001..015 UNRESOLVED",
            ])

    # Pinned settlement-006 baseline studies (20 rows)
    bus_sha = bus["source"]["sha256"]
    for s in bus["sites"]:
        rows.append([
            "habitat_bus_closure_study",
            "enclosed_habitat_bus" if s["is_enclosed_habitat"] else "uncrewed_bus",
            s["site_id"],
            "coupled_incremental_continuous_kwe",
            s["coupled_incremental_continuous_kwe"],
            "post_led_4p0_incremental_continuous_kwe",
            s["post_led_4p0_incremental_continuous_kwe"],
            "dark_period_li_ion_pack_mass_kg",
            s["dark_period_li_ion_pack_mass_kg"],
            f"coupled_deficit={s['coupled_deficit_kwh_per_day']} kWh/d; led_4p0_closed={s['led_4p0_coupled_deficit_closed_pct']}%; arch={s['primary_generation_architecture']}",
            bus_sha,
            "false",
            "false",
            "not_assessed",
            "BG-001..015 UNRESOLVED",
        ])

    ds_sha = ds["source"]["sha256"]
    for c in ds["passive_radiator_summary"]["cases"]:
        rows.append([
            "deep_space_radiator_o2_closure",
            "passive_radiator_290k",
            f"{c['case_id']}_{c['sink_temperature_k']}K",
            "augmented_required_area_m2",
            c["augmented_required_area_m2"],
            "augmented_delta_dry_mass_10kg_m2_kg",
            c["augmented_delta_dry_mass_10kg_m2_kg"],
            "augmented_margin_at_50m2_kw",
            c["augmented_margin_at_50m2_kw"],
            f"delta_area_over_50m2={c['augmented_delta_area_over_50m2_m2']} m2; 0 kW compressor; 5-12 kg/m2 mass={c['augmented_delta_dry_mass_5kg_m2_kg']}..{c['augmented_delta_dry_mass_12kg_m2_kg']} kg",
            ds_sha,
            "false",
            "false",
            "not_assessed",
            "BG-001..015 UNRESOLVED",
        ])

    for c in ds["vapor_compression_heat_pump_summary"]["cases"]:
        rows.append([
            "deep_space_radiator_o2_closure",
            "vapor_compression_heat_pump",
            c["case_id"],
            "augmented_compressor_power_kw",
            c["augmented_compressor_power_kw"],
            "net_dry_mass_penalty_10kg_m2_200k_kg",
            c["net_dry_mass_penalty_10kg_m2_200k_kg"],
            "cop_actual_cooling",
            c["cop_actual_cooling"],
            f"passive_290k_dominates={str(c['passive_290k_dominates_all_sinks']).lower()}; net_penalty_50K/200K/240K={c['net_dry_mass_penalty_10kg_m2_50k_kg']}/{c['net_dry_mass_penalty_10kg_m2_200k_kg']}/{c['net_dry_mass_penalty_10kg_m2_240k_kg']} kg",
            ds_sha,
            "false",
            "false",
            "not_assessed",
            "BG-001..015 UNRESOLVED",
        ])

    for c in ds["o2_closure_summary"]["sweep"]:
        rows.append([
            "deep_space_radiator_o2_closure",
            "o2_closure_sweep",
            c["case_id"],
            "o2_recovery_pct",
            c["o2_recovery_pct"],
            "coupled_transit_endurance_days",
            c["coupled_transit_endurance_days"],
            "oga_sabatier_power_7kwh_kg_kw",
            c["oga_sabatier_power_7kwh_kg_kw"],
            f"limiting={c['limiting_consumable']}; exceeds_co2_stoich={str(c['exceeds_pure_co2_stoichiometric_ceiling']).lower()}; non_co2_o2={c['min_non_co2_o2_required_kg_per_day']} kg/d; cargo180d={c['docking_cargo_180d_with_tare_kg']} kg",
            ds_sha,
            "false",
            "false",
            "not_assessed",
            "BG-001..015 UNRESOLVED",
        ])

    tank = ds["o2_closure_summary"]["tank_only_alternative_at_50pct_o2"]
    rows.append([
        "deep_space_radiator_o2_closure",
        "o2_tank_only_alternative",
        "tank_only_50pct_o2_to_match_75pct_water",
        "total_extra_dry_mass_kg",
        tank["total_extra_dry_mass_kg"],
        "hydrolox_450s_3p2kms_delta_wet_mass_kg",
        tank["hydrolox_450s_3p2kms_delta_wet_mass_kg"],
        "storable_320s_4p5kms_delta_wet_mass_kg",
        tank["storable_320s_4p5kms_delta_wet_mass_kg"],
        f"extra_o2={tank['extra_o2_consumable_kg']} kg + 25pct_tankage={tank['extra_tankage_hardware_25pct_kg']} kg ({tank['total_extra_dry_mass_pct_of_m_dry']}% of m_dry) to match 258.116556 d water endurance",
        ds_sha,
        "false",
        "false",
        "not_assessed",
        "BG-001..015 UNRESOLVED",
    ])

    return _csv_bytes(headers, rows)


def render_virtual_cell_adapter_readiness_csv(report: dict[str, Any]) -> bytes:
    """Render ``virtual-cell-adapter-readiness.csv`` (LF, sorted by repo, hook_id)."""
    vc = report["virtual_cell_adapter_readiness"]
    headers = [
        "repo",
        "zone_id",
        "domains",
        "hook_id",
        "canonical_adapter",
        "model_family",
        "adapter_status",
        "modality",
        "evidence_depth_cap",
        "wet_lab_validation_required",
        "clinical_or_therapeutic_authorized",
        "counted_toward_empirical_longevity_links",
        "source_ref",
        "notes",
    ]
    rows: list[list[Any]] = []
    for h in vc["hooks"]:
        rows.append([
            h["repo"],
            h["zone_id"],
            ";".join(h["domains"]),
            h["hook_id"],
            h["canonical_adapter"],
            h["model_family"],
            h["adapter_status"],
            h["modality"],
            h["evidence_depth_cap"],
            "true" if h["wet_lab_validation_required"] else "false",
            "true" if h["clinical_or_therapeutic_authorized"] else "false",
            str(h["counted_toward_empirical_longevity_links"]),
            h["source_ref"],
            h["notes"],
        ])
    return _csv_bytes(headers, rows)


def render_allocation_markdown(report: dict[str, Any]) -> bytes:
    """Render ``allocation-report.md`` covering all settlement-007 tables, Phase-1A studies, virtual-cell readiness & boundaries."""
    totals = report["totals"]
    crosscheck_by_site = {c["site_id"]: c for c in report["settlement_002_crosscheck"]}
    gaps_block = report["humanoid_skill_gaps"]
    longevity = report["longevity_coverage"]
    vc = report["virtual_cell_adapter_readiness"]
    cf = report["counterfactual_cap_inc_simulation"]
    cmp = cf["targeted_vs_full_relief_comparison"]
    leg = report["standard_legacy_tie_break_comparison"]
    ov = report["energy_and_thermal_overlay"]
    fl = ov["florida_seasonal_microgrid_reference"]
    ds = ov["deep_space_ship_14_repo_ledger_sensitivity"]
    ct = report["closure_trade_studies"]
    pb_cl = ct["deep_space_o2_pyrolysis_bosch_trade"]
    tb_cl = ct["transient_bus_storage_study"]
    bus_cl = ct["habitat_bus_closure_study"]
    ds_cl = ct["deep_space_radiator_o2_closure"]

    lines: list[str] = [
        f"# Settlement-007 Operations, Least-Displacement Allocator v5, Deep-Physics Trade, Virtual-Cell Readiness & Longevity Report — `{report['scenario_id']}`",
        "",
        "> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**",
        "> All weekly task hours, performer capacities, humanoid skill gaps, counterfactual `CAP-INC` replays,",
        "> dual `settlement-002` crosschecks, energy/thermal overlays, deep-space `>50%` O2 pyrolysis/PPA/Bosch trades,",
        "> Moon (708 h) & Mars (720 h) hourly transient bus storage simulations, virtual-cell adapter dry-run hooks,",
        "> and longevity `evidence_depth` / `owner_review_status` annotations are synthetic and illustrative.",
        "> `BG-001..015` remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**,",
        "> `physical_flight_ready` remains **`false`**, `habitability_assessed` remains **`false`**,",
        "> `sterile_fluid_path` remains **`false`**, all virtual-cell hooks remain capped at **`in_silico_or_synthetic_only`**",
        "> with `wet_lab_validation_required=true` and `clinical_or_therapeutic_authorized=false`, and all hardware remains",
        "> **R0 / simulation-only** (`physical_operation_authorized=false`). No flight, clinical, wet-lab protocol,",
        "> therapeutic, habitation, life-support, agronomic, electrical, nuclear, fabrication, or construction readiness is claimed.",
        "",
        "## Scenario & Input Provenance",
        "",
        f"- **Schema:** `{report['schema']}`",
        f"- **Scenario ID:** `{report['scenario_id']}` (`horizon: {report['horizon']}`)",
        f"- **Primary tie-break policy:** `{report['primary_tie_break_mode']}` (legacy comparison: `{report['legacy_comparison_tie_break_mode']}`)",
        f"- **Scenario SHA-256:** `{report['scenario_sha256']}`",
        f"- **Base scenario (`{report['base_scenario']['scenario_id']}`) SHA-256:** `{report['base_scenario']['sha256']}` (allocation: `{report['base_scenario']['allocation_sha256']}`)",
        f"- **Base balance (`settlement-002`) SHA-256:** `{report['base_balance']['sha256']}` (read-only, unmodified)",
        f"- **Frozen deep-space ledgers (`deep-space-ship-ledgers/2`) SHA-256:** `{report['deep_space_ledgers_source']['sha256']}` (read-only, unmodified)",
        f"- **Phase-1A deep-space `>50%` O2 pyrolysis/Bosch trade (`{pb_cl['source']['schema']}`) SHA-256:** `{pb_cl['source']['sha256']}` ({pb_cl['source']['bytes']} bytes, read-only)",
        f"- **Phase-1A transient Moon/Mars bus storage study (`{tb_cl['source']['schema']}`) SHA-256:** `{tb_cl['source']['sha256']}` ({tb_cl['source']['bytes']} bytes, read-only)",
        f"- **Pinned `settlement-006` deep-space closure (`{ds_cl['source']['schema']}`) SHA-256:** `{ds_cl['source']['sha256']}` ({ds_cl['source']['bytes']} bytes, read-only)",
        f"- **Pinned `settlement-006` habitat bus closure (`{bus_cl['source']['schema']}`) SHA-256:** `{bus_cl['source']['sha256']}` ({bus_cl['source']['bytes']} bytes, read-only)",
        f"- **Active contributions validated:** {report['contribution_count']} (retired repos pinned read-only: {report['retired_repo_count']}; live dependencies: {report['live_dependency_count']}; dangling retired-repo dependencies: {report['dangling_retired_dependency_count']})",
        f"- **Sites:** {totals['site_count']} | **Task definitions:** {totals['task_definition_count']} | **Expanded `(task, site)` units:** {totals['task_unit_count']}",
        f"- **Capabilities:** {totals['capability_count']} | **Empirical longevity links:** {totals['longevity_link_count']} | **Virtual-cell tool hooks (excluded from empirical links):** {totals['virtual_cell_tool_hook_count']}",
        f"- **Total weekly demand:** `{totals['total_demand_hours']}` h/wk "
        f"(automated: `{totals['automated_hours']}` h/wk, crew: `{totals['crew_hours']}` h/wk "
        f"[`<= S2`: `{totals['s2_or_lower_crew_and_unallocated_hours']}`, `S3` floor: `{totals['s3_crew_hours']}`], "
        f"unallocated: `{totals['unallocated_hours']}` h/wk, "
        f"automation fraction: `{totals['automation_fraction']}`)",
        "",
        "## Per-Site Baseline Allocation Summary (`baseline_r0`, `prefer_non_humanoid_stationary_first`)",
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
        "### Weekly Hours by Performer Class (`baseline_r0`, Stationary-First Primary)",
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
        "## Primary Stationary-First Policy vs Legacy `standard` Comparison (Wave Traceability)",
        "",
        f"- **Identical portfolio & per-site crew hours across all 4 scenarios:** "
        f"`{str(leg['identical_portfolio_crew_hours_all_scenarios']).lower()}` / "
        f"`{str(leg['identical_per_site_crew_hours_all_scenarios']).lower()}`",
        f"- **Zero `fabrication_bay -> humanoid` displacement in primary:** "
        f"`{str(leg['zero_fabrication_bay_to_humanoid_displacement_in_primary']).lower()}` "
        f"(`fabrication_bay` invariant at `{leg['primary_fabrication_bay_invariant_hours_per_week']}` h/wk across all 4 scenarios; "
        f"`humanoid` invariant at `{leg['primary_humanoid_targeted_and_full_hours_per_week']}` h/wk across targeted and full relief)",
        "",
        "| Scenario | Crew (Prim / Std) | Crew Delta | Humanoid (Prim / Std) | Fab Bay (Prim / Std) | Pocket Pal Alloc (Prim / Std, kWh/wk) | Charging Saved vs Std (kWh/wk) | Fab->Hum Displaced (Prim / Std) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for row in leg["scenarios"]:
        lines.append(
            f"| `{row['scenario_name']}` | {row['primary_crew_hours']} / {row['legacy_standard_crew_hours']} | "
            f"{row['crew_hours_delta']} | "
            f"{row['primary_humanoid_allocated_hours']} / {row['legacy_standard_humanoid_allocated_hours']} | "
            f"{row['primary_fabrication_bay_allocated_hours']} / {row['legacy_standard_fabrication_bay_allocated_hours']} | "
            f"{row['primary_pocket_pal_allocated_charging_kwh_per_week']} / {row['legacy_standard_pocket_pal_allocated_charging_kwh_per_week']} | "
            f"**{row['pocket_pal_charging_saved_vs_legacy_standard_kwh_per_week']}** | "
            f"{row['primary_fab_to_humanoid_displacement_vs_baseline_hours']} / {row['legacy_standard_fab_to_humanoid_displacement_vs_baseline_hours']} |"
        )

    lines.extend([
        "",
        "## Humanoid Skill Gaps (`<= S2_human_in_loop`)",
        "",
        f"- **Unique `<= S2_human_in_loop` crew + unallocated ceiling:** `{gaps_block['unique_s2_and_below_crew_and_unallocated_hours_per_week']}` h/wk",
        f"- **Non-disjoint sum across ranked prerequisite skills:** `{gaps_block['non_disjoint_gap_sum_hours_per_week']}` h/wk",
        "",
        "| Rank | Skill | Crew + Unallocated (h/wk) | Sites | Tasks | Longevity-Linked Tasks |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    for g in gaps_block["ranked_gaps"]:
        lines.append(
            f"| {g['rank']} | `{g['skill_id']}` | {g['crew_and_unallocated_hours_per_week']} | "
            f"{g['site_count']} | {g['task_count']} | {g['longevity_linked_task_count']} |"
        )

    lines.extend([
        "",
        "## Counterfactual `CAP-INC` 4-Scenario Simulation (Primary `prefer_non_humanoid_stationary_first`, R0)",
        "",
        f"> **Boundary flags:** `counterfactual_simulation_only=true`, `readiness={cf['readiness']}`, "
        f"`physical_operation_authorized=false`, `sterile_fluid_path=false`, `gates_status={cf['gates_status']}`.",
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

    lines.extend([
        "",
        f"- **Targeted relief (`{', '.join(cmp['targeted_relief_sites'])}`):** adds `{cmp['targeted_added_capacity_hours_per_week']}` h/wk (`{cmp['targeted_added_capacity_charging_kwh_per_week']}` kWh/wk) vs full `{cmp['full_added_capacity_hours_per_week']}` h/wk (`{cmp['full_added_capacity_charging_kwh_per_week']}` kWh/wk), saving **`{cmp['capacity_hours_saved_per_week']}` h/wk (`{cmp['capacity_charging_savings_kwh_per_week']}` kWh/wk = `{cmp['capacity_charging_savings_kwh_per_day']}` kWh/d; fraction `{cmp['capacity_charging_savings_fraction']}`)** with `0` remaining `<= S2` overflow and exact `{totals['s3_crew_hours']}` h/wk `S3` floor.",
        "",
        "## Integrated Phase-1A Settlement-007 Deep-Physics Trade Studies (Read-Only Pinned)",
        "",
        "### 1. Deep-Space `> 50%` O2 Methane Pyrolysis / PPA / Bosch Trade (`deep-space-o2-pyrolysis-bosch-trade/1`, `physical_flight_ready=false`)",
        "",
        f"> {pb_cl['summary_findings']['key_takeaway']}",
        "",
        f"- **Cases audited:** {pb_cl['regime_count']} O2 closure regimes, {pb_cl['architecture_case_count']} architecture combinations ({pb_cl['feasible_case_count']} stoichiometrically feasible, {pb_cl['infeasible_case_count']} stoichiometrically infeasible PPA cases above 80.0% O2).",
        "",
        "| Regime | O2 Rec (%) | `alpha` (%) | `f_PPA` (%) | Architecture | Feasible | Solid C (180d, kg) | C2H2 Vent (kg/d) | Inc Power @7 kWh/kg (kW) | Inc Dry Mass 50K / 258d (kg) | 50K Breakeven (d) |",
        "| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for reg in pb_cl["regimes"]:
        for arch in reg["architectures"]:
            if arch["feasible"]:
                lines.append(
                    f"| `{reg['regime_id']}` | {reg['o2_recovery_pct']} | "
                    f"{reg['required_ch4_h2_recovery_pct_alpha']} | {reg['required_ppa_ch4_split_pct']} | "
                    f"`{arch['architecture_id']}` | `true` | {arch['solid_carbon_180d_kg']} | "
                    f"{arch['c2h2_vented_kg_per_day']} | {arch['inc_power_7kwh_kw']} | "
                    f"{arch['inc_dry_mass_50k_258d_kg']} | {arch['breakeven_days_50k'] or 'never'} |"
                )
            else:
                lines.append(
                    f"| `{reg['regime_id']}` | {reg['o2_recovery_pct']} | "
                    f"{reg['required_ch4_h2_recovery_pct_alpha']} | {reg['required_ppa_ch4_split_pct']} | "
                    f"`{arch['architecture_id']}` | `false` | — | — | — | — | infeasible |"
                )

    lines.extend([
        "",
        "### 2. Moon (708 h) & Mars (720 h) Hourly Transient Shared-Bus Storage Study (`transient-bus-storage-study/1`, `habitability_assessed=false`)",
        "",
        f"> {tb_cl['summary_findings']['key_takeaway']}",
        "",
        f"- **Hourly dispatch cases audited:** {tb_cl['total_dispatch_case_count']} across {tb_cl['site_count']} sites ({tb_cl['nonzero_shortfall_case_count']} intentional undersized/scram shortfall stress cases); dimensionless womb support-interface export: `{tb_cl['womb_interface_export']['path']}` ({tb_cl['womb_interface_export']['scenario_count']} scenarios, `sha256={tb_cl['womb_interface_export']['sha256']}`).",
        "",
        "| Site | Cycle (h) | s006 Static Li-Ion (kg) | Transient Pure PV (kg) | Transient Penalty (%) | Hybrid 20–30 kWe Range (kg) | 43 kWe Fission 48h Failover (kg) | 43 kWe N+1 Fission (kg) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for site in tb_cl["sites"]:
        by_id = {c["case_id"]: c for c in site["cases"]}
        hr = site["hybrid_20_to_30kwe_li_ion_mass_range_kg"]
        lines.append(
            f"| `{site['site_id']}` | {site['cycle_hours']} | "
            f"{site['s6_steady_state_reference']['static_dark_period_li_ion_pack_mass_kg']} | "
            f"{by_id['pure_pv_li_ion_led_2p4_baseline']['li_ion_pack_mass_kg']} | "
            f"+{site['transient_pure_pv_penalty_vs_s6_static_pct']}% | "
            f"{hr[0]}..{hr[1]} | "
            f"{by_id['fission_43kwe_scram_48h_48h_batt']['li_ion_pack_mass_kg']} | "
            f"{by_id['fission_43kwe_n_plus_1']['li_ion_pack_mass_kg']} |"
        )

    lines.extend([
        "",
        "### 3. Pinned `settlement-006` Baseline Closure, Rural Florida & 14-Repo Deep-Space Overlay Reference",
        "",
        f"- **6-Habitat steady-state bus closure (`habitat-bus-closure-study/1`):** {bus_cl['summary_findings']['key_takeaway']}",
        f"- **Passive 290 K deep-space radiator (`deep-space-radiator-o2-closure/1`):** dominates vapor-compression heat pumps across all 3 sink temperatures (`passive_290k_dominates_all_cases={str(ds_cl['vapor_compression_heat_pump_summary']['passive_290k_dominates_all_cases']).lower()}`); augmented delta dry mass `{ds_cl['passive_radiator_summary']['augmented_delta_dry_mass_min_kg']}`..`{ds_cl['passive_radiator_summary']['augmented_delta_dry_mass_max_kg']}` kg.",
        f"- **Florida seasonal solar / curtailed solar:** `{fl['solar_kwh_per_day']['baseline_annual']}` / `{fl['solar_kwh_per_day']['wet_season_jun_sep']}` / `{fl['solar_kwh_per_day']['dry_season_oct_may']}` kWh/d solar; `{fl['curtailed_solar_kwh_per_day']['baseline_annual']}` / `{fl['curtailed_solar_kwh_per_day']['wet_season_jun_sep']}` / `{fl['curtailed_solar_kwh_per_day']['dry_season_oct_may']}` kWh/d curtailed; 5-repo compound midday load `{fl['compound_campus_midday_load_kwh_per_day']['base_5_active_repos']}` kWh/d base (`{fl['compound_campus_midday_load_kwh_per_day']['plus1_pocket_pal_stress']}` kWh/d +1 Pocket Pal).",
        f"- **14-repo `deep-space-ship` Ledger 1/2/4 sensitivity delta:** electrical `{ds['electrical_reference_kwh_per_day']['frozen_v2']} -> {ds['electrical_reference_kwh_per_day']['active_14_repo']}` kWh/d; augmented heat `{ds['augmented_heat_load_with_l4_kw']['frozen_v2']} -> {ds['augmented_heat_load_with_l4_kw']['active_14_repo']}` kW; water `{ds['water_throughput_l_per_day']['frozen_v2']} -> {ds['water_throughput_l_per_day']['active_14_repo']}` L/d.",
        "",
        "## Virtual-Cell Adapter Readiness (`virtual_cell_tool_hooks`, Strictly Capped `in_silico_or_synthetic_only`)",
        "",
        f"- **Total hooks cataloged:** `{vc['total_hook_count']}` across `{vc['populated_repo_count']}` populated repositories (`{', '.join(vc['populated_repos'])}`) and **`{vc['canonical_adapter_covered_count']}/{len(vc['canonical_adapter_vocabulary'])}` canonical adapters** (`all_9_canonical_adapters_covered={str(vc['all_9_canonical_adapters_covered']).lower()}`).",
        f"- **Strict epistemic boundary invariants:** `all_capped_in_silico_or_synthetic_only={str(vc['all_capped_in_silico_or_synthetic_only']).lower()}`, `all_wet_lab_validation_required={str(vc['all_wet_lab_validation_required']).lower()}`, `clinical_or_therapeutic_authorized={str(vc['clinical_or_therapeutic_authorized']).lower()}`, **`counted_toward_empirical_longevity_links={vc['counted_toward_empirical_longevity_links']}`**.",
        f"- **Adapter status breakdown:** `offline_dry_run_fixture={vc['adapter_status_counts'].get('offline_dry_run_fixture', 0)}`, `schema_stub={vc['adapter_status_counts'].get('schema_stub', 0)}`, `cataloged_only={vc['adapter_status_counts'].get('cataloged_only', 0)}`, `live_inference_disabled={vc['adapter_status_counts'].get('live_inference_disabled', 0)}`.",
        f"- **Domain coverage (non-disjoint where `regen-workbench` spans regenerative/anti-aging and oral/dental/gingival mouth niches):** "
        f"`regenerative_anti_aging` ({vc['domain_coverage']['regenerative_anti_aging']['repo_count']} repos, {vc['domain_coverage']['regenerative_anti_aging']['hook_count_non_disjoint']} hooks, {vc['domain_coverage']['regenerative_anti_aging']['canonical_adapter_count']}/9 adapters), "
        f"`bioprinting` ({vc['domain_coverage']['bioprinting']['repo_count']} repo, {vc['domain_coverage']['bioprinting']['hook_count_non_disjoint']} hooks, {vc['domain_coverage']['bioprinting']['canonical_adapter_count']}/9 adapters), "
        f"`cosmetic_hair_iris_mouth` ({vc['domain_coverage']['cosmetic_hair_iris_mouth']['repo_count']} repos [hair: `anagen`, iris: `iris-color-without-contacts`, mouth/oral: `regen-workbench`], {vc['domain_coverage']['cosmetic_hair_iris_mouth']['hook_count_non_disjoint']} hooks, {vc['domain_coverage']['cosmetic_hair_iris_mouth']['canonical_adapter_count']}/9 adapters).",
        "",
        "### Virtual-Cell Hooks by Repository",
        "",
        "| Repository | Zone | Domains | Hooks | Canonical Adapters Covered |",
        "| --- | --- | --- | ---: | --- |",
    ])
    for r in vc["per_repo"]:
        lines.append(
            f"| `{r['repo']}` | `{r['zone_id']}` | {', '.join(f'`{d}`' for d in r['domains'])} | "
            f"{r['hook_count']} | {r['canonical_adapter_count']} ({', '.join(f'`{a}`' for a in r['canonical_adapters'])}) |"
        )

    lines.extend([
        "",
        "### Virtual-Cell Hooks by Canonical Adapter",
        "",
        "| Canonical Adapter | Raw Slugs | Hooks | Repos | Domains |",
        "| --- | --- | ---: | ---: | --- |",
    ])
    for a in vc["per_adapter"]:
        lines.append(
            f"| `{a['canonical_adapter']}` | {', '.join(f'`{s}`' for s in a['raw_model_family_slugs'])} | "
            f"{a['hook_count']} | {a['repo_count']} ({', '.join(f'`{r}`' for r in a['repos'])}) | "
            f"{', '.join(f'`{d}`' for d in a['domains'])} |"
        )

    uncov_str = ", ".join(f"`{h}`" for h in longevity["uncovered_hallmarks"]) or "none"
    thin_str = ", ".join(f"`{h}`" for h in longevity["thin_evidence_hallmarks"]) or "none"
    non_thin_str = ", ".join(f"`{h}`" for h in longevity["non_thin_evidence_hallmarks"]) or "none"
    e0_str = ", ".join(f"`{h}`" for h in longevity["e0_only_hallmarks"]) or "none"
    sr_str = ", ".join(f"`{h}`" for h in longevity["single_repo_hallmarks"]) or "none"
    e4_str = ", ".join(f"`{h}`" for h in longevity["e4_claimed_hallmarks"]) or "none"
    epig_row = next(h for h in longevity["hallmarks"] if h["hallmark"] == "epigenetic_alterations")

    lines.extend([
        "",
        "## 12-Hallmark Longevity Evidence-Depth & Owner-Review Audit (Strictly Uninflated by Virtual-Cell Hooks)",
        "",
        f"- **Citation:** {longevity['hallmarks_citation']}",
        f"- **Covered / research-covered hallmarks:** {longevity['covered_hallmark_count']}/12 covered, {longevity['research_covered_hallmark_count']}/12 research-covered (uncovered: {uncov_str})",
        f"- **Non-thin hallmarks ({longevity['non_thin_evidence_hallmark_count']}/12):** {non_thin_str}",
        f"- **Honestly thin hallmarks ({longevity['thin_evidence_hallmark_count']}/12, exact `settlement-004/005/006` predicate):** {thin_str}",
        f"- **Invariants:** `E0`-only: {longevity['e0_only_hallmark_count']}/12 ({e0_str}) | single-repo: {longevity['single_repo_hallmark_count']}/12 ({sr_str}) | `E4_human_or_lifespan` claimed: {longevity['e4_claimed_hallmark_count']}/12 ({e4_str}) | `epigenetic_alterations` locked at `{epig_row['highest_research_evidence_depth']}`",
        f"- **Unique empirical longevity links ({longevity['unique_link_count']} total; `0` virtual-cell hooks counted) by `owner_review_status`:** `pending={longevity['owner_review_pending_link_count']}`, `reviewed_with_claim_limits={longevity['owner_reviewed_link_count']}`, `not_applicable_synthetic_or_curriculum={longevity['owner_review_not_applicable_link_count']}`",
        "",
        "| Hallmark | Non-Ed Links | Non-Ed Repos | Highest Research Depth | Thin? | Pending / Reviewed / NA | Lab (h/wk) | Auto (h/wk) | Crew (h/wk) |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for h in longevity["hallmarks"]:
        hi_r = f"`{h['highest_research_evidence_depth']}`" if h["highest_research_evidence_depth"] else "—"
        lines.append(
            f"| `{h['hallmark']}` | {h['non_educational_link_count']} | {h['non_educational_repo_count']} | "
            f"{hi_r} | `{'true' if h['thin_evidence_flag'] else 'false'}` | "
            f"{h['owner_review_pending_link_count']} / {h['owner_reviewed_link_count']} / {h['owner_review_not_applicable_link_count']} | "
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
    """Render all 11 deterministic allocation artifacts as UTF-8 LF byte blobs."""
    return {
        "allocation.json": canonical_json_bytes(report),
        "task-assignments.csv": render_task_assignments_csv(report),
        "site-summary.csv": render_site_summary_csv(report),
        "humanoid-skill-gaps.csv": render_humanoid_skill_gaps_csv(report),
        "longevity-coverage.csv": render_longevity_coverage_csv(report),
        "counterfactual-cap-inc.csv": render_counterfactual_cap_inc_csv(report),
        "counterfactual-task-assignments.csv": render_counterfactual_task_assignments_csv(report),
        "energy-thermal-overlay.csv": render_energy_thermal_overlay_csv(report),
        "closure-trade-summary.csv": render_closure_trade_summary_csv(report),
        "virtual-cell-adapter-readiness.csv": render_virtual_cell_adapter_readiness_csv(report),
        "allocation-report.md": render_allocation_markdown(report),
    }


def write_allocation_bundle(out_dir: Path, bundle: dict[str, bytes]) -> dict[str, tuple[int, str]]:
    """Write all 11 allocation artifacts into ``out_dir`` with symlink checks."""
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
    s6_deep_space_closure_path: Path = DEFAULT_BASE_DEEP_SPACE_CLOSURE_PATH,
    s6_bus_closure_path: Path = DEFAULT_BASE_BUS_CLOSURE_PATH,
    pyrolysis_bosch_path: Path = DEFAULT_PYROLYSIS_BOSCH_PATH,
    transient_bus_path: Path = DEFAULT_TRANSIENT_BUS_PATH,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Load all inputs, run deterministic Allocator v5, and render the 11-file bundle."""
    scenario, scenario_sha = load_scenario(scenario_path)
    contributions = load_contributions(contributions_dir, scenario, scenario_sha)
    base_balance, base_balance_sha, base_balance_bytes = load_base_balance(
        base_balance_path, scenario
    )
    deep_space_ledgers, ds_sha, ds_bytes = load_deep_space_ledgers(deep_space_ledgers_path)
    s6_ds_closure, s6_ds_sha, s6_ds_bytes = load_s6_deep_space_closure_study(
        s6_deep_space_closure_path
    )
    s6_bus_closure, s6_bus_sha, s6_bus_bytes = load_s6_bus_closure_study(s6_bus_closure_path)

    # Verify cryptographic pin parity with scenario.base_scenario
    base_scen = scenario["base_scenario"]
    if base_scen["deep_space_closure_sha256"] != s6_ds_sha:
        raise OperationsError("scenario.base_scenario.deep_space_closure_sha256 mismatch")
    if base_scen["bus_closure_sha256"] != s6_bus_sha:
        raise OperationsError("scenario.base_scenario.bus_closure_sha256 mismatch")
    if base_scen["deep_space_ledgers_sha256"] != ds_sha:
        raise OperationsError("scenario.base_scenario.deep_space_ledgers_sha256 mismatch")

    pyrolysis_bosch, pb_sha, pb_bytes = load_pyrolysis_bosch_trade_study(
        pyrolysis_bosch_path,
        expected_s6_ds_closure_sha256=s6_ds_sha,
    )
    transient_bus, tb_sha, tb_bytes = load_transient_bus_storage_study(
        transient_bus_path,
        expected_s6_bus_closure_sha256=s6_bus_sha,
    )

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
        s6_deep_space_closure=s6_ds_closure,
        s6_deep_space_closure_sha256=s6_ds_sha,
        s6_deep_space_closure_bytes=s6_ds_bytes,
        s6_bus_closure=s6_bus_closure,
        s6_bus_closure_sha256=s6_bus_sha,
        s6_bus_closure_bytes=s6_bus_bytes,
        pyrolysis_bosch=pyrolysis_bosch,
        pyrolysis_bosch_sha256=pb_sha,
        pyrolysis_bosch_bytes=pb_bytes,
        transient_bus=transient_bus,
        transient_bus_sha256=tb_sha,
        transient_bus_bytes=tb_bytes,
    )
    return report, render_allocation_bundle(report)


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        report, bundle = run_allocation(
            scenario_path=Path(args.scenario),
            contributions_dir=Path(args.contributions),
            base_balance_path=Path(args.base_balance),
            deep_space_ledgers_path=Path(args.deep_space_ledgers),
            s6_deep_space_closure_path=Path(args.s6_deep_space_closure),
            s6_bus_closure_path=Path(args.s6_bus_closure),
            pyrolysis_bosch_path=Path(args.pyrolysis_bosch),
            transient_bus_path=Path(args.transient_bus),
        )
        out_dir = Path(args.out_dir)
        digests = write_allocation_bundle(out_dir, bundle)
    except (OSError, OperationsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    totals = report["totals"]
    print(
        f"Allocated {totals['task_unit_count']} units across {totals['site_count']} sites "
        f"from {report['contribution_count']} contributions "
        f"(tie_break={report['primary_tie_break_mode']}, "
        f"virtual_cell_hooks={totals['virtual_cell_tool_hook_count']}) into {out_dir}"
    )
    for filename in ALLOCATION_FILENAMES:
        size, digest = digests[filename]
        print(f"  {filename}: {size} bytes sha256={digest}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    try:
        scenario, scenario_sha = load_scenario(Path(args.scenario))
        report, bundle = run_allocation(
            scenario_path=Path(args.scenario),
            contributions_dir=Path(args.contributions),
            base_balance_path=Path(args.base_balance),
            deep_space_ledgers_path=Path(args.deep_space_ledgers),
            s6_deep_space_closure_path=Path(args.s6_deep_space_closure),
            s6_bus_closure_path=Path(args.s6_bus_closure),
            pyrolysis_bosch_path=Path(args.pyrolysis_bosch),
            transient_bus_path=Path(args.transient_bus),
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
            if filename == "allocation.json":
                loaded_alloc, _ = load_strict_json(committed_path)
                errs = validate_allocation(
                    loaded_alloc, scenario, scenario_sha, raise_on_error=False
                )
                for err in errs:
                    drifts.append(f"allocation contract error: {err}")

    if drifts:
        for msg in drifts:
            print(f"DRIFT: {msg}", file=sys.stderr)
        return 2

    totals = report["totals"]
    print(
        f"OK: validated {report['contribution_count']} contributions, "
        f"allocated {totals['task_unit_count']} units across {totals['site_count']} sites "
        f"(tie_break={report['primary_tie_break_mode']}, "
        f"virtual_cell_hooks={totals['virtual_cell_tool_hook_count']}), "
        f"verified byte-exact match for all {len(ALLOCATION_FILENAMES)} outputs in {out_dir}"
    )
    return 0


def _add_common_args(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--scenario", default=str(DEFAULT_SCENARIO_PATH))
    subparser.add_argument("--contributions", default=str(DEFAULT_CONTRIBUTIONS_DIR))
    subparser.add_argument("--base-balance", default=str(DEFAULT_BASE_BALANCE_PATH))
    subparser.add_argument("--deep-space-ledgers", default=str(DEFAULT_BASE_LEDGERS_PATH))
    subparser.add_argument("--s6-deep-space-closure", default=str(DEFAULT_BASE_DEEP_SPACE_CLOSURE_PATH))
    subparser.add_argument("--s6-bus-closure", default=str(DEFAULT_BASE_BUS_CLOSURE_PATH))
    subparser.add_argument("--pyrolysis-bosch", default=str(DEFAULT_PYROLYSIS_BOSCH_PATH))
    subparser.add_argument("--transient-bus", default=str(DEFAULT_TRANSIENT_BUS_PATH))
    subparser.add_argument("--out-dir", default=str(DEFAULT_ALLOCATION_OUT_DIR))


def build_parser() -> argparse.ArgumentParser:
    """Build the settlement-007 allocator CLI argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Run deterministic settlement-007 least-displacement Allocator v5, "
            "counterfactual CAP-INC, Phase-1A deep-physics trade integration, "
            "virtual-cell adapter readiness & longevity audit."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser(
        "emit",
        aliases=["allocate"],
        help=(
            "Validate all 14 active contributions + Phase-1A studies, run "
            "Allocator v5 (prefer_non_humanoid_stationary_first), and emit the 11-file bundle."
        ),
    )
    _add_common_args(p_emit)
    p_emit.set_defaults(func=_cmd_emit)

    p_chk = sub.add_parser(
        "check",
        help="Validate all inputs, re-emit into a temp dir, validate allocation contract, and verify byte-exact outputs.",
    )
    _add_common_args(p_chk)
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
