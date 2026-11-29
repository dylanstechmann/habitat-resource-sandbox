"""Audit synthetic atmosphere revitalization in an underground habitat."""

import argparse
import json
from pathlib import Path

from autonomy import resource_summary
from habitat import amount, ledger, service_schedule, storage


SETTINGS = (
    "step_hours", "initial_energy_kwh", "energy_capacity_kwh",
    "initial_o2_kg", "o2_capacity_kg", "o2_floor_kg",
    "initial_co2_kg", "co2_ceiling_kg",
    "scrubber_co2_kg_per_hour", "scrubber_kwh_per_kg_co2",
    "crew_o2_kg_per_person_hour", "crew_co2_kg_per_person_hour",
)
STEP_FIELDS = (
    "solar_kwh", "other_energy_kwh", "base_load_kwh", "crew_person_hours",
    "plant_o2_release_kg", "plant_co2_uptake_kg", "makeup_o2_kg",
    "co2_dump_kg", "scrubber_available",
)
RESOURCES = ("energy_kwh", "o2_kg")


def _boolean(value, field):
    if type(value) is not bool:
        raise ValueError(f"{field} must be a JSON boolean")
    return value


def quantities(record, fields):
    if not isinstance(record, dict) or record.keys() != set(fields):
        raise ValueError(f"expected exactly these fields: {', '.join(fields)}")
    limits = {"step_hours": 24}
    values = {}
    for key in fields:
        if key == "scrubber_available":
            values[key] = _boolean(record[key], key)
        else:
            values[key] = amount(record[key], key, limit=limits.get(key, 1_000_000_000))
    return values


def audit(settings, profile, cycles, *, makeup=True, availability=None, trace=False):
    """Run the gas and electricity ledgers for every repeated step."""
    config = quantities(settings, SETTINGS)
    hours = config["step_hours"]
    cost = config["scrubber_kwh_per_kg_co2"]
    if hours == 0 or cost == 0:
        raise ValueError("step_hours and scrubber_kwh_per_kg_co2 must be positive")
    if config["o2_floor_kg"] > config["o2_capacity_kg"]:
        raise ValueError("o2_floor_kg must not exceed o2_capacity_kg")
    if not isinstance(profile, dict) or profile.keys() != {"id", "steps"}:
        raise ValueError("profile must contain id and steps")
    name, raw_steps = profile["id"], profile["steps"]
    if not isinstance(name, str) or not name.strip() or not name.isprintable() or len(name) > 96:
        raise ValueError("profile id must be short, nonempty and printable")
    if (not isinstance(raw_steps, list) or not raw_steps or type(cycles) is not int
            or cycles < 1 or len(raw_steps) * cycles > 1000):
        raise ValueError("choose a positive cycle count covering 1 to 1000 intervals")
    steps = [quantities(step, STEP_FIELDS) for step in raw_steps]

    battery, energy_capacity = storage(config["initial_energy_kwh"], config["energy_capacity_kwh"], "energy")
    oxygen, o2_capacity = storage(config["initial_o2_kg"], config["o2_capacity_kg"], "oxygen")
    scrubber_limit = config["scrubber_co2_kg_per_hour"] * hours
    ceiling = config["co2_ceiling_kg"]
    floor = config["o2_floor_kg"]
    co2 = config["initial_co2_kg"]
    rows = []
    service = service_schedule(availability, len(steps) * cycles)
    for index, step in enumerate(steps * cycles):
        scrubber_available = step["scrubber_available"] and service[index]
        supply = step["solar_kwh"] + step["other_energy_kwh"]
        base_demand = step["base_load_kwh"]
        o2_demand = config["crew_o2_kg_per_person_hour"] * step["crew_person_hours"]
        co2_produced = config["crew_co2_kg_per_person_hour"] * step["crew_person_hours"]
        makeup_o2 = step["makeup_o2_kg"] if makeup else 0.0
        present = co2 + co2_produced
        spare_kwh = max(0.0, battery + supply - base_demand)
        # The scrubber spends energy left over after the base load and can only
        # process carbon dioxide already present in the cabin this interval.
        processed = (
            min(scrubber_limit, present, spare_kwh / cost)
            if scrubber_available else 0.0
        )
        scrubber_kwh = min(spare_kwh, processed * cost)
        energy = ledger(battery, supply, base_demand + scrubber_kwh, energy_capacity)
        powered = energy["unmet"] == 0
        # Grow-light gas exchange continues only while the electrical ledger is
        # fully served, mirroring the harvest rule in the autonomy audit.
        release = step["plant_o2_release_kg"] if powered else 0.0
        uptake = min(step["plant_co2_uptake_kg"] if powered else 0.0,
                     max(0.0, present - processed))
        dumped = min(step["co2_dump_kg"], max(0.0, present - processed - uptake))
        gas = ledger(oxygen, release + makeup_o2, o2_demand, o2_capacity)
        next_co2 = present - processed - uptake - dumped
        rows.append({
            "start_hour": index * hours,
            "energy_kwh": energy,
            "o2_kg": gas,
            "solar_kwh": step["solar_kwh"],
            "other_energy_kwh": step["other_energy_kwh"],
            "base_load_kwh": base_demand,
            "crew_person_hours": step["crew_person_hours"],
            "crew_o2_demand_kg": o2_demand,
            "co2_produced_kg": co2_produced,
            "plant_o2_release_kg": release,
            "plant_co2_uptake_kg": uptake,
            "makeup_o2_kg": makeup_o2,
            "co2_dump_kg": dumped,
            "scrubber_available": scrubber_available,
            "scrubber_kwh": scrubber_kwh,
            "co2_scrubbed_kg": processed,
            "co2_start_kg": co2,
            "co2_end_kg": next_co2,
            "o2_below_floor": gas["end"] < floor,
            "co2_above_ceiling": next_co2 > ceiling,
        })
        battery, oxygen, co2 = energy["end"], gas["end"], next_co2

    stock_fields = {"start_hour", "energy_kwh", "o2_kg", "co2_start_kg", "co2_end_kg",
                    "scrubber_available", "o2_below_floor", "co2_above_ceiling"}
    report = {
        "scenario": name, "cycles": cycles, "duration_hours": hours * len(rows),
        "makeup_o2_enabled": makeup,
        "resources": {key: resource_summary(rows, key) for key in RESOURCES},
        "atmosphere": {
            "o2_floor_kg": floor,
            "co2_ceiling_kg": ceiling,
            "co2_produced_kg": sum(row["co2_produced_kg"] for row in rows),
            "co2_scrubbed_kg": sum(row["co2_scrubbed_kg"] for row in rows),
            "co2_plant_uptake_kg": sum(row["plant_co2_uptake_kg"] for row in rows),
            "co2_dumped_kg": sum(row["co2_dump_kg"] for row in rows),
            "final_co2_kg": co2,
            "first_co2_ceiling_hour": next((row["start_hour"] for row in rows
                                            if row["co2_above_ceiling"]), None),
            "above_ceiling_intervals": sum(row["co2_above_ceiling"] for row in rows),
            "first_o2_below_floor_hour": next((row["start_hour"] for row in rows
                                              if row["o2_below_floor"]), None),
            "below_floor_intervals": sum(row["o2_below_floor"] for row in rows),
        },
        "totals": {key: sum(row[key] for row in rows)
                   for key in rows[0] if key not in stock_fields},
        "final_energy_kwh": battery,
        "final_o2_kg": oxygen,
    }
    if trace:
        report["intervals"] = rows
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", type=Path)
    parser.add_argument("--cycles", type=int, default=30)
    parser.add_argument("--scenario", help="Select one profile by ID")
    parser.add_argument("--trace", action="store_true", help="Include interval balances")
    args = parser.parse_args()
    try:
        document = json.loads(args.profiles.read_text(encoding="utf-8"))
        if document["schema"] != "synthetic-habitat-atmosphere/1":
            raise ValueError("expected synthetic-habitat-atmosphere/1")
        profiles = document["profiles"]
        if not isinstance(profiles, list) or not 1 <= len(profiles) <= 32:
            raise ValueError("expected between 1 and 32 profiles")
        ids = [profile["id"] for profile in profiles]
        if any(not isinstance(name, str) for name in ids) or len(set(ids)) != len(ids):
            raise ValueError("profile IDs must be unique strings")
        selected = [profile for profile in profiles if args.scenario in (None, profile["id"])]
        if not selected:
            raise ValueError("no matching scenario")
        results = [
            audit(document["settings"], profile, args.cycles, makeup=enabled, trace=args.trace)
            for profile in selected for enabled in (True, False)
        ]
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"schema": "synthetic-habitat-atmosphere-audit/1", "runs": results},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
