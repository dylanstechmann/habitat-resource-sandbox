"""Audit synthetic heat generation and rejection in an underground habitat."""

import argparse
import json
from math import isclose, isfinite
from pathlib import Path

from habitat import amount, service_schedule


SETTINGS = (
    "step_hours", "heat_capacity_kwh_per_c", "initial_temperature_c",
    "temperature_min_c", "temperature_max_c", "crew_heat_kw_per_person",
)
STEP_FIELDS = (
    "crew_person_hours", "equipment_heat_kwh", "grow_light_heat_kwh",
    "rejection_capacity_kwh",
)


def _temperature(value, field):
    if type(value) not in (int, float) or not isfinite(value) or not -273.15 <= value <= 1000:
        raise ValueError(f"{field} must be a finite number between -273.15 and 1000")
    return float(value)


def quantities(record, fields):
    if not isinstance(record, dict) or record.keys() != set(fields):
        raise ValueError(f"expected exactly these fields: {', '.join(fields)}")
    limits = {"step_hours": 24}
    values = {}
    for key in fields:
        if key in ("initial_temperature_c", "temperature_min_c", "temperature_max_c"):
            values[key] = _temperature(record[key], key)
        else:
            values[key] = amount(record[key], key, limit=limits.get(key, 1_000_000_000))
    return values


def _prepare(settings, profile, cycles):
    config = quantities(settings, SETTINGS)
    if config["step_hours"] == 0 or config["heat_capacity_kwh_per_c"] == 0:
        raise ValueError("step_hours and heat_capacity_kwh_per_c must be positive")
    if config["temperature_min_c"] >= config["temperature_max_c"]:
        raise ValueError("temperature_min_c must be below temperature_max_c")
    if not isinstance(profile, dict) or profile.keys() != {"id", "steps"}:
        raise ValueError("profile must contain id and steps")
    name, raw_steps = profile["id"], profile["steps"]
    if not isinstance(name, str) or not name.strip() or not name.isprintable() or len(name) > 96:
        raise ValueError("profile id must be short, nonempty and printable")
    if (not isinstance(raw_steps, list) or not raw_steps or type(cycles) is not int
            or cycles < 1 or len(raw_steps) * cycles > 1000):
        raise ValueError("choose a positive cycle count covering 1 to 1000 intervals")
    return config, name, [quantities(step, STEP_FIELDS) for step in raw_steps]


def _run(config, name, steps, cycles, *, trace=False):
    capacity = config["heat_capacity_kwh_per_c"]
    hours = config["step_hours"]
    floor = config["temperature_min_c"] * capacity
    ceiling = config["temperature_max_c"] * capacity
    content = config["initial_temperature_c"] * capacity
    rows = []
    first_over = first_under = None
    over_intervals = under_intervals = 0
    for index, step in enumerate(steps):
        start_content = content
        generated = (config["crew_heat_kw_per_person"] * step["crew_person_hours"]
                     + step["equipment_heat_kwh"] + step["grow_light_heat_kwh"])
        # Rejection is capped by the site sink and by the comfort-band floor:
        # this ledger cannot cool the cabin below temperature_min_c.
        rejected = min(step["rejection_capacity_kwh"], max(0.0, start_content + generated - floor))
        unmet = max(0.0, max(0.0, start_content + generated - ceiling) - rejected)
        content = start_content + generated - rejected
        start_hour = index * hours
        over = content > ceiling
        under = content < floor
        if over:
            over_intervals += 1
            first_over = start_hour if first_over is None else first_over
        if under:
            under_intervals += 1
            first_under = start_hour if first_under is None else first_under
        rows.append({
            "start_hour": start_hour,
            "crew_heat_kwh": config["crew_heat_kw_per_person"] * step["crew_person_hours"],
            "equipment_heat_kwh": step["equipment_heat_kwh"],
            "grow_light_heat_kwh": step["grow_light_heat_kwh"],
            "generated_kwh": generated,
            "rejection_capacity_kwh": step["rejection_capacity_kwh"],
            "rejected_kwh": rejected,
            "unmet_rejection_kwh": unmet,
            "temperature_start_c": start_content / capacity,
            "temperature_end_c": content / capacity,
            "over_temperature": over,
            "under_temperature": under,
        })
    temperatures = [row["temperature_end_c"] for row in rows]
    report = {
        "scenario": name, "cycles": cycles, "duration_hours": hours * len(steps),
        "temperature": {
            "initial_c": config["initial_temperature_c"],
            "final_c": temperatures[-1],
            "min_c": min(temperatures),
            "max_c": max(temperatures),
        },
        "heat": {
            "generated_kwh": sum(row["generated_kwh"] for row in rows),
            "rejected_kwh": sum(row["rejected_kwh"] for row in rows),
            "unmet_rejection_kwh": sum(row["unmet_rejection_kwh"] for row in rows),
        },
        "first_over_temperature_hour": first_over,
        "over_temperature_intervals": over_intervals,
        "first_under_temperature_hour": first_under,
        "under_temperature_intervals": under_intervals,
        "totals": {key: sum(row[key] for row in rows)
                   for key in ("crew_heat_kwh", "equipment_heat_kwh",
                               "grow_light_heat_kwh", "rejection_capacity_kwh")},
    }
    if trace:
        report["intervals"] = rows
    return report


def audit(settings, profile, cycles, *, availability=None, trace=False):
    config, name, steps = _prepare(settings, profile, cycles)
    repeated = steps * cycles
    service = service_schedule(availability, len(repeated))
    effective = [step if available else dict(step, rejection_capacity_kwh=0.0)
                 for step, available in zip(repeated, service)]
    return _run(config, name, effective, cycles, trace=trace)


def compare_interruption(settings, profile, cycles, start_hour, end_hour, *, trace=False):
    config, name, steps = _prepare(settings, profile, cycles)
    hours = config["step_hours"]
    total = len(steps) * cycles
    if not 0 <= start_hour < end_hour or end_hour > total * hours:
        raise ValueError(f"{name}: interruption hours must be ordered and inside the scenario")

    def boundary(hour):
        position = hour / hours
        index = round(position)
        if not 0 <= index <= total or not isclose(position, index, rel_tol=0, abs_tol=1e-9):
            raise ValueError(f"{name}: interruption hours must align with interval boundaries")
        return index

    start = boundary(start_hour)
    stop = boundary(end_hour)
    flat = steps * cycles
    interrupted = [dict(step) for step in flat]
    for index in range(start, stop):
        interrupted[index]["rejection_capacity_kwh"] = 0.0
    baseline = _run(config, name, flat, cycles, trace=trace)
    changed = _run(config, name, interrupted, cycles, trace=trace)
    return {
        "scenario": name, "cycles": cycles,
        "interruption_hours": {"start": start_hour, "end": end_hour},
        "baseline": baseline, "interrupted": changed,
        "additional_unmet_rejection_kwh":
            changed["heat"]["unmet_rejection_kwh"] - baseline["heat"]["unmet_rejection_kwh"],
        "peak_temperature_delta_c": changed["temperature"]["max_c"] - baseline["temperature"]["max_c"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", type=Path)
    parser.add_argument("--cycles", type=int, default=30)
    parser.add_argument("--scenario", help="Select one profile by ID")
    parser.add_argument("--interrupt", type=float, nargs=2, metavar=("START_HOUR", "END_HOUR"),
                        help="Compare each run with heat rejection disabled over this window")
    parser.add_argument("--trace", action="store_true", help="Include interval balances")
    args = parser.parse_args()
    try:
        document = json.loads(args.profiles.read_text(encoding="utf-8"))
        if document["schema"] != "synthetic-habitat-thermal/1":
            raise ValueError("expected synthetic-habitat-thermal/1")
        profiles = document["profiles"]
        if not isinstance(profiles, list) or not 1 <= len(profiles) <= 32:
            raise ValueError("expected between 1 and 32 profiles")
        ids = [profile["id"] for profile in profiles]
        if any(not isinstance(name, str) for name in ids) or len(set(ids)) != len(ids):
            raise ValueError("profile IDs must be unique strings")
        selected = [profile for profile in profiles if args.scenario in (None, profile["id"])]
        if not selected:
            raise ValueError("no matching scenario")
        if args.interrupt is None:
            results = [audit(document["settings"], profile, args.cycles, trace=args.trace)
                       for profile in selected]
        else:
            start, end = args.interrupt
            results = [compare_interruption(document["settings"], profile, args.cycles,
                                            start, end, trace=args.trace)
                       for profile in selected]
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"schema": "synthetic-habitat-thermal-audit/1", "runs": results},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
