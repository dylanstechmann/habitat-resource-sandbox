"""Compare the independent synthetic site ledgers at a common daily horizon."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path

import autonomy
from construction_import import compare_construction_resources
from equipment_import import compare_manifest
from farm_water import compare as compare_farm
from indoor_import import _load_json
from multilevel_import import compare_multilevel_construction
from occupancy_study import compare as compare_occupancy
import shared_bus as shared_bus_module


EXAMPLES = Path(__file__).resolve().parent / "examples"
RESOURCE_KEYS = ("energy_kwh", "water_l", "food_kg")
SUPPORT_INTERFACE_SCHEMA = "synthetic-habitat-support-interface-input/1"
SUPPORT_RESOURCES = RESOURCE_KEYS
MAX_SUPPORT_INTERFACE_BYTES = 4 * 1024 * 1024


def _load_autonomy_profiles(path):
    document, _, digest = _load_json(path)
    if document["schema"] != "synthetic-underground-autonomy/1":
        raise ValueError("expected synthetic-underground-autonomy/1")
    profiles = {}
    for profile in document["profiles"]:
        name = profile["id"]
        if not isinstance(name, str) or not name.strip() or name in profiles:
            raise ValueError("autonomy profile IDs must be nonempty and unique")
        profiles[name] = profile
    return profiles, digest


def _autonomy_cases(path, days, scenarios, collection_kwh_per_l):
    profiles, digest = _load_autonomy_profiles(path)
    if not scenarios <= profiles.keys():
        raise ValueError("each selected site must have a matching autonomy profile")
    cases = {}
    for name in scenarios:
        cases[name] = []
        for deliveries in (True, False):
            run = autonomy.audit(profiles[name], days, deliveries=deliveries,
                                 collection_kwh_per_l=collection_kwh_per_l)
            if not math.isclose(run["duration_hours"], days * 24, rel_tol=0, abs_tol=1e-9):
                raise ValueError("each selected autonomy cycle must span 24 hours")
            cases[name].append({
                "mode": run["mode"],
                "external_receipts": run["external_receipts"],
                "first_shortfall_hour": run["first_shortfall_hour"],
                "first_shortfall_resources": run["first_shortfall_resources"],
                "unmet": {key: run["resources"][key]["unmet"] for key in RESOURCE_KEYS},
            })
            if "local_water_collection" in run:
                cases[name][-1]["local_water_collection"] = run["local_water_collection"]
    return cases, digest


def _shared_bus_demands(autonomy_rows, occupancy_run, *, thermal_kwh_per_rejected_kwh,
                        maintenance_lift_kw, step_hours):
    atmosphere = occupancy_run["atmosphere"]["intervals"]
    thermal = occupancy_run["thermal"]["intervals"]
    recycling = occupancy_run["recycling"]["intervals"]
    if len({len(autonomy_rows), len(atmosphere), len(thermal), len(recycling)}) != 1:
        raise ValueError("shared-bus demand traces must share one common horizon")
    demands = {name: [] for name in shared_bus_module.CATEGORIES}
    independent_served = {name: [] for name in shared_bus_module.CATEGORIES}
    independent_requested = {name: [] for name in shared_bus_module.CATEGORIES}
    for index, autonomy_row in enumerate(autonomy_rows):
        collection = autonomy_row["local_water_collection"]
        base_requested = max(0.0, autonomy_row["energy_kwh"]["demand"]
                             - collection["requested_kwh"])
        base_served = max(0.0, autonomy_row["energy_kwh"]["delivered"]
                          - collection["served_kwh"])
        farm_requested = recycling[index]["base_load_kwh"]
        farm_served = max(0.0, recycling[index]["energy_kwh"]["delivered"]
                          - recycling[index]["treatment_kwh"])
        air = atmosphere[index]["scrubber_kwh"]
        treatment = recycling[index]["treatment_kwh"]
        thermal_requested = thermal[index]["rejected_kwh"] * thermal_kwh_per_rejected_kwh
        lift = maintenance_lift_kw * step_hours
        demands["air_scrubbing"].append(air)
        demands["water_treatment"].append(treatment)
        demands["thermal_rejection"].append(thermal_requested)
        demands["base_autonomy"].append(max(0.0, base_requested - farm_requested))
        demands["farm_lighting"].append(farm_requested)
        demands["collection"].append(collection["requested_kwh"])
        demands["maintenance_lift"].append(lift)
        independent_served["air_scrubbing"].append(air)
        independent_served["water_treatment"].append(treatment)
        independent_served["thermal_rejection"].append(thermal_requested)
        independent_served["base_autonomy"].append(base_served)
        independent_served["farm_lighting"].append(farm_served)
        independent_served["collection"].append(collection["served_kwh"])
        independent_served["maintenance_lift"].append(lift)
        independent_requested["air_scrubbing"].append(air)
        independent_requested["water_treatment"].append(treatment)
        independent_requested["thermal_rejection"].append(thermal_requested)
        independent_requested["base_autonomy"].append(base_requested)
        independent_requested["farm_lighting"].append(farm_requested)
        independent_requested["collection"].append(collection["requested_kwh"])
        independent_requested["maintenance_lift"].append(lift)
    return demands, independent_served, independent_requested


def _shared_bus_site(autonomy_rows, occupancy_runs, site_config, settings):
    runs = []
    for occupancy_run in occupancy_runs:
        demands, independent_served, independent_requested = _shared_bus_demands(
            autonomy_rows, occupancy_run,
            thermal_kwh_per_rejected_kwh=settings["thermal_kwh_per_rejected_kwh"],
            maintenance_lift_kw=site_config["maintenance_lift_kw"],
            step_hours=settings["step_hours"],
        )
        runs.append({
            "spare_deliveries_enabled": occupancy_run["spare_deliveries_enabled"],
            "autonomy_mode": "no_deliveries",
            "collection_kwh_per_l": site_config["collection_kwh_per_l"],
            "generation_kw_by_interval": list(site_config["generation_kw_by_interval"]),
            "initial_storage_kwh": site_config["initial_storage_kwh"],
            "storage_capacity_kwh": site_config["storage_capacity_kwh"],
            "maintenance_lift_kw": site_config["maintenance_lift_kw"],
            "dispatch": shared_bus_module.dispatch(
                demands,
                [value * settings["step_hours"]
                 for value in site_config["generation_kw_by_interval"]],
                site_config["initial_storage_kwh"],
                site_config["storage_capacity_kwh"],
                priority=settings["priority"],
                independent_served=independent_served,
                independent_requested=independent_requested,
                step_hours=settings["step_hours"],
            ),
        })
    return runs


def _support_interface_case(site):
    closed = next((case for case in site["autonomy"]
                   if case["mode"] == "no_deliveries"), None)
    if closed is None:
        raise ValueError(f"{site['scenario']} has no no-deliveries autonomy case")
    no_spares = next((run for run in site["occupancy"]
                      if not run["spare_deliveries_enabled"]), None)
    if no_spares is None:
        raise ValueError(f"{site['scenario']} has no no-spares occupancy case")
    unmet = [key for key in SUPPORT_RESOURCES if closed["unmet"][key] > 0]
    service_loss = no_spares["first_service_loss_hour"]
    atmosphere_crossing = (
        service_loss.get("scrubber") is not None
        or no_spares["first_oxygen_floor_hour"] is not None
        or no_spares["first_carbon_dioxide_ceiling_hour"] is not None
    )
    thermal_crossing = (
        service_loss.get("rejection") is not None
        or no_spares["first_over_temperature_hour"] is not None
        or no_spares["first_under_temperature_hour"] is not None
    )
    maintenance_crossing = any(value is not None for value in service_loss.values())
    crossings = (atmosphere_crossing, thermal_crossing, maintenance_crossing)
    return {
        "service_fraction": 1.0 - sum(crossings) / len(crossings),
        "reserve_crossing": (closed["first_shortfall_hour"] is not None or bool(unmet)),
        "shortfall_ratio": len(unmet) / len(SUPPORT_RESOURCES),
        "atmosphere_crossing": atmosphere_crossing,
        "thermal_crossing": thermal_crossing,
        "maintenance_crossing": maintenance_crossing,
    }


def _support_interface_document(report):
    return {
        "schema": SUPPORT_INTERFACE_SCHEMA,
        "source_schema": report["schema"],
        "days": report["days"],
        "duration_hours": report["duration_hours"],
        "oxygen_makeup_enabled": report["oxygen_makeup_enabled"],
        "sites": [
            {
                "scenario": site["scenario"],
                "support_interface": _support_interface_case(site),
                "autonomy": site["autonomy"],
                "occupancy": site["occupancy"],
            }
            for site in report["sites"]
        ],
        "scope": {
            "status": "synthetic_support_interface_export",
            "note": (
                "Dimensionless support-interface bookkeeping derived from the synthetic site "
                "comparison; not a habitat, life-support or occupancy analysis."
            ),
        },
    }


def export_support_interface(report, path):
    """Write one bounded exclusive synthetic support-interface input document."""
    document = _support_interface_document(report)
    raw = (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False,
                      allow_nan=False) + "\n").encode("utf-8")
    if len(raw) > MAX_SUPPORT_INTERFACE_BYTES:
        raise ValueError(f"support-interface output exceeds {MAX_SUPPORT_INTERFACE_BYTES} bytes")
    target = Path(path)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(target, flags, 0o644)
    except FileExistsError as exc:
        raise ValueError(f"support-interface output already exists: {target}") from exc
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(raw)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    digest = hashlib.sha256(raw).hexdigest()
    return {
        "schema": SUPPORT_INTERFACE_SCHEMA,
        "source_schema": report["schema"],
        "path": str(target),
        "bytes": len(raw),
        "sha256": digest,
        "derivation": {
            "autonomy_case": "no_deliveries",
            "occupancy_case": "spare_deliveries_enabled=false",
            "service_fraction": (
                "1 - crossed/3, where crossed counts atmosphere, thermal and maintenance "
                "channel crossings in the no-spares occupancy case"
            ),
            "shortfall_ratio": (
                "count of energy_kwh, water_l and food_kg with positive unmet in the "
                "no-deliveries autonomy case, divided by 3"
            ),
            "reserve_crossing": (
                "true when the no-deliveries autonomy case has a first shortfall or any "
                "positive unmet resource"
            ),
            "atmosphere_crossing": (
                "scrubber service loss, oxygen-floor crossing or carbon-dioxide ceiling "
                "crossing in the no-spares occupancy case"
            ),
            "thermal_crossing": (
                "rejection service loss, over-temperature or under-temperature crossing "
                "in the no-spares occupancy case"
            ),
            "maintenance_crossing": (
                "any scrubber, treatment or rejection service loss under no spare deliveries"
            ),
        },
    }


def compare_sites(profiles_dir, days, *, farm_report, farm_handoff, equipment_manifest,
                  equipment_sha256=None, construction_resources=None, construction_sha256=None,
                  multilevel_construction=None, multilevel_sha256=None,
                  scenario=None, oxygen_makeup=True, collection_kwh_per_l=None,
                  shared_bus=None, shared_bus_profile=None, support_interface_out=None):
    """Place comparable metrics together while maintaining each ledger's scope."""
    if (construction_resources is None) != (construction_sha256 is None):
        raise ValueError("construction resources and expected SHA-256 must be supplied together")
    if (multilevel_construction is None) != (multilevel_sha256 is None):
        raise ValueError(
            "multi-level construction resources and expected SHA-256 must be supplied together")
    if shared_bus is not None and shared_bus_profile is not None:
        raise ValueError("supply only one shared-bus profile")
    shared_bus_path = shared_bus if shared_bus is not None else shared_bus_profile
    bus_profile = (
        shared_bus_module.load_profiles(shared_bus_path)
        if shared_bus_path is not None else None
    )
    directory = Path(profiles_dir)
    maintenance = directory / "maintenance-profiles.json"
    recycling = directory / "wastewater-recycling.json"
    occupancy = compare_occupancy(
        maintenance, directory / "atmosphere-profiles.json",
        directory / "thermal-profiles.json", recycling, days,
        scenario=scenario, makeup=oxygen_makeup, trace=bus_profile is not None,
    )
    occupancy_hashes = occupancy["input_sha256"]
    sites = dict.fromkeys(run["scenario"] for run in occupancy["runs"])
    cases, autonomy_hash = _autonomy_cases(
        directory / "subsurface-profiles.json", days, sites.keys(), collection_kwh_per_l,
    )
    # Keep autonomy shipment alternatives outside the spare-delivery comparison.
    for name in sites:
        sites[name] = {"scenario": name, "autonomy": cases[name], "occupancy": []}

    farm_hashes = None
    for run in occupancy["runs"]:
        name = run["scenario"]
        deliveries = run["spare_deliveries_enabled"]
        farm = compare_farm(farm_report, farm_handoff, recycling, name, days,
                            maintenance_path=maintenance, spare_deliveries=deliveries)
        source = {"report_sha256": farm["farm_report_sha256"], "handoff_sha256": farm["handoff_sha256"]}
        if farm_hashes is None:
            farm_hashes = source
        if (farm_hashes != source or farm["recycling_profiles_sha256"] != occupancy_hashes["recycling"]
                or farm["maintenance"]["profiles_sha256"] != occupancy_hashes["maintenance"]):
            raise ValueError("farm and occupancy replays did not consume the same input bytes")

        air = run["atmosphere"]
        thermal = run["thermal"]
        internal = run["recycling"]
        farm_case = farm["cases"]["habitat_reclaimed_only"]
        receipts = farm_case["makeup_l"]
        reclaimed = farm["reclaimed_produced_l"]
        pending = farm["pending_transfer_l"]
        if (internal["totals"]["reclaimed_water_l"] != reclaimed
                or internal["totals"]["treatment_kwh"] != farm["treatment_kwh"]
                or not math.isclose(receipts + pending, reclaimed, rel_tol=1e-9, abs_tol=1e-9)):
            raise ValueError("alternative reclamation ledgers do not reconcile")

        sites[name]["occupancy"].append({
            "spare_deliveries_enabled": deliveries,
            "first_service_loss_hour": {
                key: row["first_service_loss_hour"]
                for key, row in run["maintenance"]["subsystems"].items()
            },
            "first_oxygen_floor_hour": air["atmosphere"]["first_o2_below_floor_hour"],
            "first_carbon_dioxide_ceiling_hour": air["atmosphere"]["first_co2_ceiling_hour"],
            "first_over_temperature_hour": thermal["first_over_temperature_hour"],
            "first_under_temperature_hour": thermal["first_under_temperature_hour"],
            "reclaimed_water_l": reclaimed,
            "treatment_energy_kwh": farm["treatment_kwh"],
            "internal_hydroponic_alternative": {
                "unmet_withdrawal_l": internal["resources"]["grow_water_l"]["unmet"],
                "first_shortfall_hour": internal["resources"]["grow_water_l"]["first_shortfall_hour"],
            },
            "farm_replay_alternative": {
                "receipts_l": receipts,
                "pending_transfer_l": pending,
                "unmet_withdrawal_l": farm_case["unmet_l"],
                "first_shortfall_minute": farm_case["first_shortfall_minute"],
            },
        })

    if bus_profile is not None:
        if bus_profile["settings"]["step_hours"] != occupancy["step_hours"]:
            raise ValueError("shared-bus step_hours must match the occupancy step_hours")
        autonomy_profiles, autonomy_bus_hash = _load_autonomy_profiles(
            directory / "subsurface-profiles.json")
        if autonomy_bus_hash != autonomy_hash:
            raise ValueError("shared-bus replay did not consume the same autonomy bytes")
        occupancy_by_site = {}
        for run in occupancy["runs"]:
            occupancy_by_site.setdefault(run["scenario"], []).append(run)
        for name in sites:
            site_config = bus_profile["sites"].get(name)
            if site_config is None:
                raise ValueError(f"shared-bus profile is missing {name}")
            autonomy_run = autonomy.audit(
                autonomy_profiles[name], days, deliveries=False,
                collection_kwh_per_l=site_config["collection_kwh_per_l"], trace=True,
            )
            if autonomy_run["duration_hours"] != days * 24:
                raise ValueError("shared-bus autonomy cycle must span the report horizon")
            sites[name]["shared_bus"] = {
                "runs": _shared_bus_site(
                    autonomy_run["intervals"], occupancy_by_site[name],
                    site_config, bus_profile["settings"],
                ),
            }

    equipment = compare_manifest(equipment_manifest, expected_sha256=equipment_sha256)
    construction = (
        compare_construction_resources(construction_resources, construction_sha256)
        if construction_resources is not None else None
    )
    construction_hash = construction["source"]["sha256"] if construction is not None else None
    multilevel = (
        compare_multilevel_construction(multilevel_construction, multilevel_sha256)
        if multilevel_construction is not None else None
    )
    report = {
        "schema": "synthetic-habitat-site-comparison/1",
        "days": days,
        "duration_hours": days * 24,
        "oxygen_makeup_enabled": oxygen_makeup,
        "input_sha256": {
            "autonomy": autonomy_hash, **occupancy_hashes, "farm": farm_hashes,
            "construction_resources": construction_hash,
        },
        "sites": list(sites.values()),
        "construction_inventory": {
            "source_sha256": equipment["source"]["sha256"],
            "expected_sha256_verified": equipment["source"]["expected_sha256_verified"],
            "counts": equipment["counts"],
            "unknown_energy_ids": equipment["unknown_energy_ids"],
        },
        "construction_resources": construction,
        "scope": {
            "status": "agent_run_synthetic_comparison",
            "autonomy_and_occupancy": "Independent budgets and shipment controls.",
            "reclaimed_water": "Alternative uses of one treated stream.",
            "construction_inventory": "One-time construction quantities and unknowns.",
            "construction_resources": (
                "Independent one-time stocks and modeled energy subtotal; unknown is not zero and "
                "nothing is added to recurring site demand."
            ),
            "sustainability": "not_assessed",
        },
    }
    if bus_profile is not None:
        report["input_sha256"]["shared_bus_profile"] = bus_profile["sha256"]
        report["shared_bus"] = {
            "profile_sha256": bus_profile["sha256"],
            "step_hours": bus_profile["settings"]["step_hours"],
            "priority": bus_profile["settings"]["priority"],
            "thermal_kwh_per_rejected_kwh":
                bus_profile["settings"]["thermal_kwh_per_rejected_kwh"],
            "scope": (
                "Opt-in synthetic common-horizon dispatch over existing subsystem demand "
                "traces. Independent budgets remain the default; no reliability or "
                "sustainability claim is made."
            ),
        }
        report["scope"]["shared_electricity"] = (
            "Opt-in shared-site electricity ledger; independent budgets remain the default."
        )
    if multilevel is not None:
        report["input_sha256"]["multilevel_construction_resources"] = (
            multilevel["source"]["sha256"])
        report["multilevel_construction_resources"] = multilevel
        report["scope"]["multilevel_construction"] = (
            "Opt-in one-time multi-level stocks and separate vertical-transport allowance; "
            "no occupancy authorization and no recurring habitat operating demand."
        )
    if support_interface_out is not None:
        report["support_interface_export"] = export_support_interface(
            report, support_interface_out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=EXAMPLES)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--scenario")
    parser.add_argument("--no-oxygen-makeup", action="store_true")
    parser.add_argument("--collection-kwh-per-l", type=float,
                        help="Model local water collection with electricity left after autonomy base loads")
    parser.add_argument("--shared-bus", type=Path,
                        help="Dispatch one invented site electricity budget over subsystem demands")
    parser.add_argument("--farm-report", type=Path)
    parser.add_argument("--farm-handoff", type=Path)
    parser.add_argument("--equipment-manifest", type=Path,
                        default=EXAMPLES / "component-manifest.json")
    parser.add_argument("--expect-equipment-sha256")
    parser.add_argument("--construction-resources", type=Path)
    parser.add_argument("--expect-construction-sha256")
    parser.add_argument("--multilevel-construction", type=Path)
    parser.add_argument("--expect-multilevel-sha256")
    parser.add_argument("--support-interface-out", type=Path,
                        help="Write one bounded synthetic womb support-interface input file")
    args = parser.parse_args()
    if (args.farm_report is None) != (args.farm_handoff is None):
        parser.error("--farm-report and --farm-handoff must be supplied together")
    if (args.construction_resources is None) != (args.expect_construction_sha256 is None):
        parser.error("--construction-resources and --expect-construction-sha256 must be supplied together")
    if (args.multilevel_construction is None) != (args.expect_multilevel_sha256 is None):
        parser.error("--multilevel-construction and --expect-multilevel-sha256 must be supplied together")
    try:
        report = compare_sites(
            args.profiles_dir, args.days,
            farm_report=args.farm_report or EXAMPLES / "indoor-grow-aggregate.json",
            farm_handoff=args.farm_handoff or EXAMPLES / "farm-water-handoff.json",
            equipment_manifest=args.equipment_manifest,
            equipment_sha256=args.expect_equipment_sha256,
            construction_resources=args.construction_resources,
            construction_sha256=args.expect_construction_sha256,
            multilevel_construction=args.multilevel_construction,
            multilevel_sha256=args.expect_multilevel_sha256,
            scenario=args.scenario, oxygen_makeup=not args.no_oxygen_makeup,
            collection_kwh_per_l=args.collection_kwh_per_l,
            shared_bus=args.shared_bus,
            support_interface_out=args.support_interface_out,
        )
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
