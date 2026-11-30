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
from habitat import ledger
from indoor_import import _load_json
from multilevel_import import compare_multilevel_construction
from occupancy_study import SCHEMAS as OCCUPANCY_SCHEMAS, _profiles as _occupancy_profiles, compare as compare_occupancy
import shared_bus as shared_bus_module


EXAMPLES = Path(__file__).resolve().parent / "examples"
RESOURCE_KEYS = ("energy_kwh", "water_l", "food_kg")
SUPPORT_INTERFACE_SCHEMA = "synthetic-habitat-support-interface-input/1"
SUPPORT_INTERFACE_SOURCES = ("independent", "shared_bus_coupled")
SUPPORT_RESOURCES = RESOURCE_KEYS
MAX_SUPPORT_INTERFACE_BYTES = 4 * 1024 * 1024
RESERVE_MARGIN_SCHEMA = "synthetic-habitat-reserve-margin/1"
MAX_RESERVE_MARGIN_BYTES = 4 * 1024 * 1024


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


def _load_occupancy_profiles(path, kind):
    document, _, digest = _load_json(path)
    profiles = _occupancy_profiles(document, OCCUPANCY_SCHEMAS[kind])
    return document["settings"], profiles, digest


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


def _replay_autonomy_stocks(profile, independent_rows, dispatch_rows, collection_cost):
    """Carry water and food forward using the shared bus's delivered electricity."""
    water = profile["initial_water_l"]
    food = profile["initial_food_kg"]
    recovery = harvest = 0.0
    rows = []
    for original, dispatched in zip(independent_rows, dispatch_rows, strict=True):
        if original["start_hour"] != dispatched["start_hour"]:
            raise ValueError("autonomy and shared-bus interval starts must match")
        loads = dispatched["categories"]
        collection = loads["collection"]
        potential_l = original["local_water_collection"]["potential_l"]
        collected_l = (potential_l if collection_cost == 0 else
                       min(potential_l, collection["served_kwh"] / collection_cost))
        # Part of the original base load is now dispatched under farm lighting.
        # Credit its overlapping portion first, as in shared_bus._deduplicated.
        step = profile["steps"][len(rows) % len(profile["steps"])]
        base_kwh = step["load_kw"] * profile["step_hours"]
        overlap = min(base_kwh, loads["farm_lighting"]["requested_kwh"])
        covered = loads["base_autonomy"]["served_kwh"] + min(overlap, loads["farm_lighting"]["served_kwh"])
        base_met = math.isclose(covered, base_kwh, rel_tol=1e-12)
        water_flow = ledger(water, collected_l + recovery + original["import_water_l"],
                            original["water_l"]["demand"], profile["water_capacity_l"])
        food_flow = ledger(food, harvest + original["import_food_kg"],
                           original["food_demand_kg"], profile["food_capacity_kg"])
        potential_recovery = water_flow["delivered"] * profile["recovery_fraction"]
        water_met = water_flow["unmet"] == 0
        next_recovery = potential_recovery if base_met else 0.0
        next_harvest = original["potential_harvest_kg"] if base_met and water_met else 0.0
        rows.append({
            "start_hour": dispatched["start_hour"], "base_power_met": base_met,
            "base_power_requested_kwh": base_kwh, "base_power_covered_kwh": covered,
            "water_demand_met": water_met,
            "potential_collection_l": potential_l, "collected_l": collected_l,
            "uncollected_l": potential_l - collected_l,
            "potential_recovery_l": potential_recovery,
            "withheld_recovery_l": potential_recovery - next_recovery,
            "potential_harvest_kg": original["potential_harvest_kg"],
            "withheld_harvest_kg": original["potential_harvest_kg"] - next_harvest,
            "recovered_from_previous_l": recovery, "recovered_for_next_l": next_recovery,
            "harvest_from_previous_kg": harvest, "harvest_for_next_kg": next_harvest,
            "water_l": water_flow, "food_kg": food_flow,
        })
        water, food = water_flow["end"], food_flow["end"]
        recovery, harvest = next_recovery, next_harvest
    return {
        "water_l": autonomy.resource_summary(rows, "water_l"),
        "food_kg": autonomy.resource_summary(rows, "food_kg"),
        "total_collected_l": math.fsum(row["collected_l"] for row in rows),
        "uncollected_l": math.fsum(row["uncollected_l"] for row in rows),
        "withheld_recovery_l": math.fsum(row["withheld_recovery_l"] for row in rows),
        "withheld_harvest_kg": {
            "base_power_only": math.fsum(row["withheld_harvest_kg"] for row in rows
                                         if not row["base_power_met"] and row["water_demand_met"]),
            "water_shortfall_only": math.fsum(row["withheld_harvest_kg"] for row in rows
                                               if row["base_power_met"] and not row["water_demand_met"]),
            "both": math.fsum(row["withheld_harvest_kg"] for row in rows
                              if not row["base_power_met"] and not row["water_demand_met"]),
        },
        "final_pending_recovery_l": recovery, "final_pending_harvest_kg": harvest,
        "intervals": rows,
    }


def _replay_occupancy_air(settings, profile, independent_rows, dispatch_rows):
    """Replay cabin oxygen and CO2 while scaling scrubbing by shared-bus service."""
    hours = float(settings["step_hours"])
    scrubber_limit = float(settings["scrubber_co2_kg_per_hour"]) * hours
    ceiling = float(settings["co2_ceiling_kg"])
    floor = float(settings["o2_floor_kg"])
    oxygen = float(settings["initial_o2_kg"])
    o2_capacity = float(settings["o2_capacity_kg"])
    co2 = float(settings["initial_co2_kg"])
    steps = profile["steps"]
    rows = []
    first_co2_crossing = None
    first_o2_crossing = None
    unscrubbed_from_power = 0.0
    for index, (original, dispatched) in enumerate(zip(independent_rows, dispatch_rows, strict=True)):
        if original["start_hour"] != dispatched["start_hour"]:
            raise ValueError("atmosphere and shared-bus interval starts must match")
        step = steps[index % len(steps)]
        category = dispatched["categories"]["air_scrubbing"]
        requested_kwh = category["requested_kwh"]
        served_kwh = category["served_kwh"]
        power_scale = (served_kwh / requested_kwh) if requested_kwh > 0 else 1.0
        scrubber_available = original["scrubber_available"]
        present = co2 + original["co2_produced_kg"]
        if scrubber_available:
            unscaled_processed = min(scrubber_limit, present)
            effective_capacity = scrubber_limit * power_scale
            processed = min(effective_capacity, present)
            power_shortfall_co2 = max(0.0, unscaled_processed - processed)
        else:
            effective_capacity = 0.0
            processed = 0.0
            power_shortfall_co2 = 0.0
        unscrubbed_from_power += power_shortfall_co2
        powered = original["energy_kwh"]["unmet"] == 0
        release = float(step["plant_o2_release_kg"]) if powered else 0.0
        uptake = min(
            float(step["plant_co2_uptake_kg"]) if powered else 0.0,
            max(0.0, present - processed),
        )
        dumped = min(float(step["co2_dump_kg"]), max(0.0, present - processed - uptake))
        gas = ledger(oxygen, release + original["makeup_o2_kg"],
                     original["crew_o2_demand_kg"], o2_capacity)
        next_co2 = present - processed - uptake - dumped
        o2_below = gas["end"] < floor
        co2_above = next_co2 > ceiling
        start_hour = dispatched["start_hour"]
        if co2_above and first_co2_crossing is None:
            first_co2_crossing = start_hour
        if o2_below and first_o2_crossing is None:
            first_o2_crossing = start_hour
        rows.append({
            "start_hour": start_hour,
            "air_scrubbing_requested_kwh": requested_kwh,
            "air_scrubbing_served_kwh": served_kwh,
            "power_scale": power_scale,
            "scrubber_available": scrubber_available,
            "effective_scrubber_capacity_kg": effective_capacity,
            "co2_produced_kg": original["co2_produced_kg"],
            "co2_scrubbed_kg": processed,
            "unscrubbed_co2_kg_from_power": power_shortfall_co2,
            "plant_co2_uptake_kg": uptake,
            "co2_dump_kg": dumped,
            "co2_start_kg": co2,
            "co2_end_kg": next_co2,
            "o2_end_kg": gas["end"],
            "o2_below_floor": o2_below,
            "co2_above_ceiling": co2_above,
        })
        oxygen, co2 = gas["end"], next_co2
    return {
        "co2_ceiling_kg": ceiling,
        "o2_floor_kg": floor,
        "co2_ceiling_crossed": first_co2_crossing is not None,
        "o2_floor_crossed": first_o2_crossing is not None,
        "first_co2_crossing_hour": first_co2_crossing,
        "first_o2_crossing_hour": first_o2_crossing,
        "max_co2_kg": max(row["co2_end_kg"] for row in rows),
        "final_co2_kg": co2,
        "final_o2_kg": oxygen,
        "unscrubbed_co2_kg_from_power": unscrubbed_from_power,
        "intervals": rows,
    }


def _replay_occupancy_thermal(settings, independent_rows, dispatch_rows):
    """Replay cabin heat content while scaling active rejection by shared-bus service."""
    capacity = float(settings["heat_capacity_kwh_per_c"])
    floor_c = float(settings["temperature_min_c"])
    ceiling_c = float(settings["temperature_max_c"])
    floor = floor_c * capacity
    ceiling = ceiling_c * capacity
    content = float(settings["initial_temperature_c"]) * capacity
    rows = []
    first_over = None
    first_under = None
    unrejected_from_power = 0.0
    for original, dispatched in zip(independent_rows, dispatch_rows, strict=True):
        if original["start_hour"] != dispatched["start_hour"]:
            raise ValueError("thermal and shared-bus interval starts must match")
        category = dispatched["categories"]["thermal_rejection"]
        requested_kwh = category["requested_kwh"]
        served_kwh = category["served_kwh"]
        power_scale = (served_kwh / requested_kwh) if requested_kwh > 0 else 1.0
        start_content = content
        generated = original["generated_kwh"]
        base_capacity = original["rejection_capacity_kwh"]
        effective_capacity = base_capacity * power_scale
        unscaled_rejected = min(base_capacity, max(0.0, start_content + generated - floor))
        rejected = min(effective_capacity, max(0.0, start_content + generated - floor))
        power_shortfall_heat = max(0.0, unscaled_rejected - rejected)
        unrejected_from_power += power_shortfall_heat
        unmet = max(0.0, max(0.0, start_content + generated - ceiling) - rejected)
        content = start_content + generated - rejected
        start_hour = dispatched["start_hour"]
        over = content > ceiling
        under = content < floor
        if over and first_over is None:
            first_over = start_hour
        if under and first_under is None:
            first_under = start_hour
        rows.append({
            "start_hour": start_hour,
            "thermal_rejection_requested_kwh": requested_kwh,
            "thermal_rejection_served_kwh": served_kwh,
            "power_scale": power_scale,
            "generated_kwh": generated,
            "base_rejection_capacity_kwh": base_capacity,
            "effective_rejection_capacity_kwh": effective_capacity,
            "rejected_kwh": rejected,
            "unrejected_heat_kwh_from_power": power_shortfall_heat,
            "unmet_rejection_kwh": unmet,
            "temperature_start_c": start_content / capacity,
            "temperature_end_c": content / capacity,
            "over_temperature": over,
            "under_temperature": under,
        })
    temperatures = [row["temperature_end_c"] for row in rows]
    crossing_hours = [hour for hour in (first_over, first_under) if hour is not None]
    return {
        "temperature_min_c": floor_c,
        "temperature_max_c": ceiling_c,
        "temperature_ceiling_crossed": first_over is not None,
        "temperature_floor_crossed": first_under is not None,
        "first_over_temperature_hour": first_over,
        "first_under_temperature_hour": first_under,
        "first_temp_crossing_hour": min(crossing_hours) if crossing_hours else None,
        "max_temp_c": max(temperatures),
        "min_temp_c": min(temperatures),
        "final_temp_c": temperatures[-1],
        "unrejected_heat_kwh_from_power": unrejected_from_power,
        "intervals": rows,
    }


def _replay_power_coupled_occupancy(air_settings, air_profile, thermal_settings,
                                    occupancy_run, dispatch_rows):
    """Replay atmosphere and thermal ledgers against shared-bus power service."""
    return {
        "air": _replay_occupancy_air(
            air_settings, air_profile,
            occupancy_run["atmosphere"]["intervals"], dispatch_rows,
        ),
        "thermal": _replay_occupancy_thermal(
            thermal_settings, occupancy_run["thermal"]["intervals"], dispatch_rows,
        ),
    }


def _support_interface_case(site, source="independent"):
    if source not in SUPPORT_INTERFACE_SOURCES:
        raise ValueError(
            "support_interface_source must be one of: " + ", ".join(SUPPORT_INTERFACE_SOURCES))
    no_spares = next((run for run in site["occupancy"]
                      if not run["spare_deliveries_enabled"]), None)
    if no_spares is None:
        raise ValueError(f"{site['scenario']} has no no-spares occupancy case")
    service_loss = no_spares["first_service_loss_hour"]
    if source == "independent":
        closed = next((case for case in site["autonomy"]
                       if case["mode"] == "no_deliveries"), None)
        if closed is None:
            raise ValueError(f"{site['scenario']} has no no-deliveries autonomy case")
        unmet = [key for key in SUPPORT_RESOURCES if closed["unmet"][key] > 0]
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

    shared_bus = site.get("shared_bus")
    if shared_bus is None:
        raise ValueError(
            f"{site['scenario']} has no shared-bus replay for shared_bus_coupled support interface")
    bus_run = next((run for run in shared_bus["runs"]
                    if not run["spare_deliveries_enabled"]), None)
    if bus_run is None:
        raise ValueError(f"{site['scenario']} has no no-spares shared-bus run")
    coupled_autonomy = bus_run.get("power_coupled_autonomy")
    coupled_occupancy = bus_run.get("power_coupled_occupancy")
    if coupled_autonomy is None or coupled_occupancy is None:
        raise ValueError(
            f"{site['scenario']} requires both power_coupled_autonomy and power_coupled_occupancy "
            "for shared_bus_coupled support interface")
    dispatch_totals = bus_run["dispatch"]["totals"]
    coupled_unmet = {
        "energy_kwh": dispatch_totals["unserved_kwh"],
        "water_l": coupled_autonomy["water_l"]["unmet"],
        "food_kg": coupled_autonomy["food_kg"]["unmet"],
    }
    unmet = [key for key in SUPPORT_RESOURCES if coupled_unmet[key] > 0]
    first_shortfalls = (
        dispatch_totals["first_unserved_hour"],
        coupled_autonomy["water_l"]["first_shortfall_hour"],
        coupled_autonomy["food_kg"]["first_shortfall_hour"],
    )
    coupled_air = coupled_occupancy["air"]
    coupled_thermal = coupled_occupancy["thermal"]
    atmosphere_crossing = (
        service_loss.get("scrubber") is not None
        or coupled_air["o2_floor_crossed"]
        or coupled_air["co2_ceiling_crossed"]
    )
    thermal_crossing = (
        service_loss.get("rejection") is not None
        or coupled_thermal["temperature_ceiling_crossed"]
        or coupled_thermal["temperature_floor_crossed"]
    )
    maintenance_crossing = any(value is not None for value in service_loss.values())
    crossings = (atmosphere_crossing, thermal_crossing, maintenance_crossing)
    return {
        "service_fraction": 1.0 - sum(crossings) / len(crossings),
        "reserve_crossing": (any(hour is not None for hour in first_shortfalls) or bool(unmet)),
        "shortfall_ratio": len(unmet) / len(SUPPORT_RESOURCES),
        "atmosphere_crossing": atmosphere_crossing,
        "thermal_crossing": thermal_crossing,
        "maintenance_crossing": maintenance_crossing,
    }


def _support_interface_document(report, source="independent"):
    if source == "independent":
        note = (
            "Dimensionless support-interface bookkeeping derived from the synthetic site "
            "comparison; not a habitat, life-support or occupancy analysis."
        )
    else:
        note = (
            "Dimensionless support-interface bookkeeping derived from the opt-in shared-bus "
            "power-coupled autonomy and occupancy replay; not a habitat, life-support or "
            "occupancy analysis."
        )
    return {
        "schema": SUPPORT_INTERFACE_SCHEMA,
        "source_schema": report["schema"],
        "days": report["days"],
        "duration_hours": report["duration_hours"],
        "oxygen_makeup_enabled": report["oxygen_makeup_enabled"],
        "sites": [
            {
                "scenario": site["scenario"],
                "support_interface": _support_interface_case(site, source=source),
                "autonomy": site["autonomy"],
                "occupancy": site["occupancy"],
            }
            for site in report["sites"]
        ],
        "scope": {
            "status": "synthetic_support_interface_export",
            "note": note,
        },
    }


def export_support_interface(report, path, *, source="independent"):
    """Write one bounded exclusive synthetic support-interface input document."""
    if source not in SUPPORT_INTERFACE_SOURCES:
        raise ValueError(
            "support_interface_source must be one of: " + ", ".join(SUPPORT_INTERFACE_SOURCES))
    document = _support_interface_document(report, source=source)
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
    if source == "independent":
        derivation = {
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
        }
        return {
            "schema": SUPPORT_INTERFACE_SCHEMA,
            "source_schema": report["schema"],
            "path": str(target),
            "bytes": len(raw),
            "sha256": digest,
            "derivation": derivation,
        }
    derivation = {
        "source": "shared_bus_coupled",
        "autonomy_case": "no_deliveries (shared-bus power_coupled_autonomy)",
        "occupancy_case": "spare_deliveries_enabled=false (shared-bus power_coupled_occupancy)",
        "service_fraction": (
            "1 - crossed/3, where crossed counts atmosphere, thermal and maintenance "
            "channel crossings in the no-spares power-coupled occupancy replay"
        ),
        "shortfall_ratio": (
            "count of shared-bus unserved energy_kwh and power-coupled water_l and food_kg "
            "with positive unmet in the no-spares no-deliveries shared-bus run, divided by 3"
        ),
        "reserve_crossing": (
            "true when the no-spares shared-bus dispatch or power-coupled autonomy replay "
            "has a first shortfall or any positive unmet resource"
        ),
        "atmosphere_crossing": (
            "scrubber service loss or oxygen-floor / carbon-dioxide ceiling crossing in the "
            "no-spares power-coupled atmosphere replay"
        ),
        "thermal_crossing": (
            "rejection service loss or temperature ceiling / floor crossing in the "
            "no-spares power-coupled thermal replay"
        ),
        "maintenance_crossing": (
            "any scrubber, treatment or rejection service loss under no spare deliveries"
        ),
    }
    return {
        "schema": SUPPORT_INTERFACE_SCHEMA,
        "source_schema": report["schema"],
        "source": source,
        "path": str(target),
        "bytes": len(raw),
        "sha256": digest,
        "derivation": derivation,
    }


def _reserve_margin_site(site):
    """Describe one site's synthetic reserve margins from its frozen replay cases."""
    no_spares = next((run for run in site["occupancy"]
                      if not run["spare_deliveries_enabled"]), None)
    if no_spares is None:
        raise ValueError(f"{site['scenario']} has no no-spares occupancy case")
    closed = next((case for case in site["autonomy"]
                   if case["mode"] == "no_deliveries"), None)
    if closed is None:
        raise ValueError(f"{site['scenario']} has no no-deliveries autonomy case")
    bus_run = next((run for run in site["shared_bus"]["runs"]
                    if not run["spare_deliveries_enabled"]), None)
    if bus_run is None:
        raise ValueError(f"{site['scenario']} has no no-spares shared-bus run")
    dispatch = bus_run["dispatch"]
    intervals = dispatch["intervals"]
    totals = dispatch["totals"]
    capacity = totals["storage_capacity_kwh"]
    fullest = max(intervals, key=lambda row: row["storage_end_kwh"])
    lowest = min(intervals, key=lambda row: row["storage_end_kwh"])
    requested = totals["requested_kwh"]
    unmet = [key for key in SUPPORT_RESOURCES if closed["unmet"][key] > 0]
    entry = {
        "scenario": site["scenario"],
        "shared_bus": {
            "spare_deliveries_enabled": bus_run["spare_deliveries_enabled"],
            "storage_capacity_kwh": capacity,
            "storage_headroom_at_worst_interval_kwh":
                capacity - fullest["storage_end_kwh"],
            "worst_interval_start_hour": fullest["start_hour"],
            "minimum_storage_end_kwh": lowest["storage_end_kwh"],
            "minimum_storage_start_hour": lowest["start_hour"],
            "storage_overflow_kwh": totals["storage_overflow_kwh"],
            "first_unserved_hour": totals["first_unserved_hour"],
            "unserved_kwh": totals["unserved_kwh"],
            "served_fraction": (totals["served_kwh"] / requested) if requested > 0 else 1.0,
        },
        "occupancy": {
            "first_service_loss_hour": no_spares["first_service_loss_hour"],
            "first_thermal_ceiling_crossing_hour": no_spares["first_over_temperature_hour"],
            "first_thermal_floor_crossing_hour": no_spares["first_under_temperature_hour"],
            "first_co2_ceiling_crossing_hour":
                no_spares["first_carbon_dioxide_ceiling_hour"],
            "first_o2_floor_crossing_hour": no_spares["first_oxygen_floor_hour"],
        },
        "autonomy": {
            "unmet": {key: closed["unmet"][key] for key in SUPPORT_RESOURCES},
            "first_shortfall_hour": closed["first_shortfall_hour"],
        },
        "shortfall_ratio": len(unmet) / len(SUPPORT_RESOURCES),
    }
    coupled = {}
    coupled_occupancy = bus_run.get("power_coupled_occupancy")
    if coupled_occupancy is not None:
        thermal = coupled_occupancy["thermal"]
        air = coupled_occupancy["air"]
        coupled["thermal"] = {
            "first_temp_crossing_hour": thermal["first_temp_crossing_hour"],
            "max_temp_c": thermal["max_temp_c"],
            "min_temp_c": thermal["min_temp_c"],
            "unrejected_heat_kwh_from_power": thermal["unrejected_heat_kwh_from_power"],
        }
        coupled["air"] = {
            "first_co2_crossing_hour": air["first_co2_crossing_hour"],
            "first_o2_crossing_hour": air["first_o2_crossing_hour"],
            "max_co2_kg": air["max_co2_kg"],
            "unscrubbed_co2_kg_from_power": air["unscrubbed_co2_kg_from_power"],
        }
    coupled_autonomy = bus_run.get("power_coupled_autonomy")
    if coupled_autonomy is not None:
        coupled["water"] = {
            "unmet_l": coupled_autonomy["water_l"]["unmet"],
            "first_shortfall_hour": coupled_autonomy["water_l"]["first_shortfall_hour"],
            "final_stock_l": coupled_autonomy["water_l"]["final"],
        }
        coupled["food"] = {
            "unmet_kg": coupled_autonomy["food_kg"]["unmet"],
            "first_shortfall_hour": coupled_autonomy["food_kg"]["first_shortfall_hour"],
            "final_stock_kg": coupled_autonomy["food_kg"]["final"],
        }
    if coupled:
        entry["power_coupled"] = coupled
    return entry


def _reserve_margin_document(report):
    shared_bus = report.get("shared_bus")
    if shared_bus is None:
        raise ValueError("reserve-margin export requires a shared-bus replay")
    return {
        "schema": RESERVE_MARGIN_SCHEMA,
        "source_schema": report["schema"],
        "days": report["days"],
        "duration_hours": report["duration_hours"],
        "shared_bus_profile_sha256": shared_bus["profile_sha256"],
        "sustainability": "not_assessed",
        "habitability_assessed": False,
        "physical_operation_authorized": False,
        "sites": [_reserve_margin_site(site) for site in report["sites"]],
        "scope": {
            "status": "synthetic_reserve_margin_export",
            "note": (
                "Descriptive reserve-margin bookkeeping derived from the synthetic site "
                "comparison and its opt-in shared-bus replays; not a habitat, life-support, "
                "reliability or occupancy analysis, and no physical operation is authorized."
            ),
        },
    }


def export_reserve_margin(report, path):
    """Write one bounded exclusive synthetic reserve-margin export document."""
    document = _reserve_margin_document(report)
    raw = (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False,
                      allow_nan=False) + "\n").encode("utf-8")
    if len(raw) > MAX_RESERVE_MARGIN_BYTES:
        raise ValueError(f"reserve-margin output exceeds {MAX_RESERVE_MARGIN_BYTES} bytes")
    target = Path(path)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(target, flags, 0o644)
    except FileExistsError as exc:
        raise ValueError(f"reserve-margin output already exists: {target}") from exc
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(raw)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    return {
        "schema": RESERVE_MARGIN_SCHEMA,
        "source_schema": report["schema"],
        "path": str(target),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sites": [site["scenario"] for site in document["sites"]],
        "derivation": {
            "storage_headroom": (
                "capacity minus the fullest interval's end storage in the no-spares "
                "shared-bus run"
            ),
            "crossings": (
                "first crossing hours from the no-spares occupancy case and, when present, "
                "the power-coupled replays"
            ),
            "shortfall_ratio": (
                "count of energy_kwh, water_l and food_kg with positive unmet in the "
                "no-deliveries autonomy case, divided by 3"
            ),
            "unserved_kwh": "no-spares shared-bus dispatch unserved energy",
        },
    }


def compare_sites(profiles_dir, days, *, farm_report, farm_handoff, equipment_manifest,
                  equipment_sha256=None, construction_resources=None, construction_sha256=None,
                  multilevel_construction=None, multilevel_sha256=None,
                  scenario=None, oxygen_makeup=True, collection_kwh_per_l=None,
                  shared_bus=None, shared_bus_profile=None, support_interface_out=None,
                  support_interface_source="independent", reserve_margin_out=None,
                  power_coupled_treatment=False, power_coupled_autonomy=False,
                  power_coupled_occupancy=False):
    """Place comparable metrics together while maintaining each ledger's scope."""
    if (construction_resources is None) != (construction_sha256 is None):
        raise ValueError("construction resources and expected SHA-256 must be supplied together")
    if (multilevel_construction is None) != (multilevel_sha256 is None):
        raise ValueError(
            "multi-level construction resources and expected SHA-256 must be supplied together")
    if shared_bus is not None and shared_bus_profile is not None:
        raise ValueError("supply only one shared-bus profile")
    if support_interface_source not in SUPPORT_INTERFACE_SOURCES:
        raise ValueError(
            "support_interface_source must be one of: " + ", ".join(SUPPORT_INTERFACE_SOURCES))
    shared_bus_path = shared_bus if shared_bus is not None else shared_bus_profile
    if power_coupled_treatment and shared_bus_path is None:
        raise ValueError("power-coupled treatment requires a shared-bus profile")
    if power_coupled_autonomy and shared_bus_path is None:
        raise ValueError("power-coupled autonomy requires a shared-bus profile")
    if power_coupled_occupancy and shared_bus_path is None:
        raise ValueError("power-coupled occupancy requires a shared-bus profile")
    if support_interface_source == "shared_bus_coupled":
        if shared_bus_path is None or not power_coupled_autonomy or not power_coupled_occupancy:
            raise ValueError(
                "support-interface source shared_bus_coupled requires --shared-bus, "
                "--power-coupled-autonomy and --power-coupled-occupancy")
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
        air_settings = air_profiles = thermal_settings = None
        if power_coupled_occupancy:
            air_settings, air_profiles, air_bus_hash = _load_occupancy_profiles(
                directory / "atmosphere-profiles.json", "atmosphere")
            thermal_settings, _, thermal_bus_hash = _load_occupancy_profiles(
                directory / "thermal-profiles.json", "thermal")
            if (air_bus_hash != occupancy_hashes["atmosphere"]
                    or thermal_bus_hash != occupancy_hashes["thermal"]):
                raise ValueError(
                    "coupled occupancy replay did not consume the same atmosphere/thermal bytes")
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
            if power_coupled_autonomy:
                for bus_run in sites[name]["shared_bus"]["runs"]:
                    bus_run["power_coupled_autonomy"] = _replay_autonomy_stocks(
                        autonomy_profiles[name], autonomy_run["intervals"],
                        bus_run["dispatch"]["intervals"], site_config["collection_kwh_per_l"],
                    )
            if power_coupled_treatment:
                for bus_run in sites[name]["shared_bus"]["runs"]:
                    allocation = [
                        row["categories"]["water_treatment"]["served_kwh"]
                        for row in bus_run["dispatch"]["intervals"]
                    ]
                    coupled = compare_farm(
                        farm_report, farm_handoff, recycling, name, days,
                        maintenance_path=maintenance,
                        spare_deliveries=bus_run["spare_deliveries_enabled"],
                        treatment_energy_budget=allocation,
                    )
                    if (
                        coupled["farm_report_sha256"] != farm_hashes["report_sha256"]
                        or coupled["handoff_sha256"] != farm_hashes["handoff_sha256"]
                        or coupled["recycling_profiles_sha256"] != occupancy_hashes["recycling"]
                        or coupled["maintenance"]["profiles_sha256"] != occupancy_hashes["maintenance"]
                    ):
                        raise ValueError("coupled treatment inputs differ from the independent replay")
                    bus_run["power_coupled_treatment"] = coupled
            if power_coupled_occupancy:
                for bus_run, occ_run in zip(
                        sites[name]["shared_bus"]["runs"], occupancy_by_site[name], strict=True):
                    if bus_run["spare_deliveries_enabled"] != occ_run["spare_deliveries_enabled"]:
                        raise ValueError("shared-bus and occupancy spare-delivery modes must align")
                    bus_run["power_coupled_occupancy"] = _replay_power_coupled_occupancy(
                        air_settings, air_profiles[name], thermal_settings,
                        occ_run, bus_run["dispatch"]["intervals"],
                    )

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
        if power_coupled_autonomy:
            report["scope"]["power_coupled_autonomy"] = (
                "No-deliveries autonomy water and food replay from frozen shared-bus loads. "
                "Overlapping lighting service counts toward original base demand first. "
                "Water recovery and harvest arrive in the next interval. "
                "The farm treatment alternative has a separate reservoir."
            )
        if power_coupled_treatment:
            report["scope"]["power_coupled_treatment"] = (
                "Treatment and downstream farm receipts recomputed under each interval's "
                "shared-bus allocation and maintenance state. Unused allocation stays reserved. "
                "Dispatch requests are frozen and other subsystem states use independent ledgers."
                if not power_coupled_autonomy else
                "Treatment and farm receipts follow the shared allocation and maintenance state. "
                "Unused allocation stays reserved. Atmosphere and thermal states use independent ledgers."
            )
        if power_coupled_occupancy:
            report["scope"]["power_coupled_occupancy"] = (
                "Atmosphere scrubbing and active heat rejection replayed interval-by-interval "
                "by scaling capacity with shared-bus served/requested electricity whenever "
                "requested_kwh > 0 while preserving stuck/zero-request failure states. "
                "Dispatch requests stay frozen; synthetic bookkeeping only."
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
            report, support_interface_out, source=support_interface_source)
    if reserve_margin_out is not None:
        report["reserve_margin_export"] = export_reserve_margin(report, reserve_margin_out)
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
    parser.add_argument("--power-coupled-autonomy", action="store_true",
                        help="Replay autonomy water and food stocks from shared-bus power service")
    parser.add_argument("--power-coupled-treatment", action="store_true",
                        help="Replay treatment and farm water using the shared-bus treatment allocation")
    parser.add_argument("--power-coupled-occupancy", action="store_true",
                        help="Replay atmosphere scrubbing and heat rejection from shared-bus power service")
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
    parser.add_argument("--support-interface-source", choices=SUPPORT_INTERFACE_SOURCES,
                        default="independent",
                        help="Select independent (default) or shared_bus_coupled support-interface derivation")
    parser.add_argument("--reserve-margin-out", type=Path,
                        help="Write one bounded synthetic reserve-margin export file")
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
            power_coupled_treatment=args.power_coupled_treatment,
            power_coupled_autonomy=args.power_coupled_autonomy,
            power_coupled_occupancy=args.power_coupled_occupancy,
            support_interface_out=args.support_interface_out,
            support_interface_source=args.support_interface_source,
            reserve_margin_out=args.reserve_margin_out,
        )
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
