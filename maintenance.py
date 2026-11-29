"""Audit synthetic maintenance, spares and service interruptions in an underground habitat."""

import argparse
import json
from math import floor
from pathlib import Path

from habitat import amount, storage


SUBSYSTEMS = ("scrubber", "treatment", "rejection")
SETTINGS = (
    "step_hours", "maintenance_hours_per_interval",
    "scrubber_repair_hours_per_unit", "treatment_repair_hours_per_unit",
    "rejection_repair_hours_per_unit",
    "initial_scrubber_spares", "scrubber_spares_capacity",
    "initial_treatment_spares", "treatment_spares_capacity",
    "initial_rejection_spares", "rejection_spares_capacity",
)
STEP_FIELDS = (
    "scrubber_failures", "treatment_failures", "rejection_failures",
    "scrubber_spares_delivered", "treatment_spares_delivered", "rejection_spares_delivered",
)


def _count(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def quantities(record, fields, *, counts=()):
    if not isinstance(record, dict) or record.keys() != set(fields):
        raise ValueError(f"expected exactly these fields: {', '.join(fields)}")
    limits = {"step_hours": 24}
    values = {}
    for key in fields:
        if key in counts:
            values[key] = _count(record[key], key)
        else:
            values[key] = amount(record[key], key, limit=limits.get(key, 1_000_000_000))
    return values


def audit(settings, profile, cycles, *, deliveries=True, trace=False):
    """Run the spares, labor and down-pool ledgers for every repeated step."""
    config = quantities(settings, SETTINGS)
    hours = config["step_hours"]
    if hours == 0:
        raise ValueError("step_hours must be positive")
    for subsystem in SUBSYSTEMS:
        if config[f"{subsystem}_repair_hours_per_unit"] == 0:
            raise ValueError(f"{subsystem}_repair_hours_per_unit must be positive")
    if not isinstance(profile, dict) or profile.keys() != {"id", "steps"}:
        raise ValueError("profile must contain id and steps")
    name, raw_steps = profile["id"], profile["steps"]
    if not isinstance(name, str) or not name.strip() or not name.isprintable() or len(name) > 96:
        raise ValueError("profile id must be short, nonempty and printable")
    if (not isinstance(raw_steps, list) or not raw_steps or type(cycles) is not int
            or cycles < 1 or len(raw_steps) * cycles > 1000):
        raise ValueError("choose a positive cycle count covering 1 to 1000 intervals")
    steps = [quantities(step, STEP_FIELDS, counts=STEP_FIELDS) for step in raw_steps]

    spares, capacities = {}, {}
    for subsystem in SUBSYSTEMS:
        spares[subsystem], capacities[subsystem] = storage(
            config[f"initial_{subsystem}_spares"], config[f"{subsystem}_spares_capacity"], subsystem)
    down = {subsystem: 0 for subsystem in SUBSYSTEMS}
    totals = {subsystem: {"failures": 0, "repairs": 0, "spares_used": 0, "spares_delivered": 0,
                          "spares_overflow": 0, "service_loss_intervals": 0,
                          "first_service_loss_hour": None}
              for subsystem in SUBSYSTEMS}
    labor = {"available_hours": 0.0, "used_hours": 0.0, "unmet_hours": 0.0}
    rows = []
    for index, step in enumerate(steps * cycles):
        start_hour = index * hours
        remaining = config["maintenance_hours_per_interval"]
        labor["available_hours"] += remaining
        row = {"start_hour": start_hour}
        for subsystem in SUBSYSTEMS:
            failures = step[f"{subsystem}_failures"]
            delivered = step[f"{subsystem}_spares_delivered"] if deliveries else 0
            room = max(0.0, capacities[subsystem] - spares[subsystem])
            taken = min(delivered, room)
            spares[subsystem] += taken
            overflow = delivered - taken
            pool_start = down[subsystem]
            pool = pool_start + failures
            per_unit = config[f"{subsystem}_repair_hours_per_unit"]
            # Repairs are bounded by failed units, spare parts and the remaining labor.
            repairs = int(min(pool, spares[subsystem], floor(remaining / per_unit)))
            used = repairs * per_unit
            remaining -= used
            spares[subsystem] -= repairs
            down[subsystem] = pool - repairs
            # A subsystem that entered the interval with unrepaired units is out of service.
            loss = pool_start > 0
            record = totals[subsystem]
            record["failures"] += failures
            record["repairs"] += repairs
            record["spares_used"] += repairs
            record["spares_delivered"] += taken
            record["spares_overflow"] += overflow
            if loss:
                record["service_loss_intervals"] += 1
                if record["first_service_loss_hour"] is None:
                    record["first_service_loss_hour"] = start_hour
            labor["used_hours"] += used
            labor["unmet_hours"] += pool * per_unit - used
            row[subsystem] = {
                "pool_start": pool_start, "failures": failures, "pool": pool,
                "repairs": repairs, "labor_used_hours": used,
                "labor_unmet_hours": pool * per_unit - used,
                "spares_delivered": taken, "spares_overflow": overflow,
                "spares_end": spares[subsystem], "down_end": down[subsystem],
                "service_loss": loss,
            }
        rows.append(row)

    report = {
        "scenario": name, "cycles": cycles, "duration_hours": hours * len(rows),
        "deliveries_enabled": deliveries,
        "subsystems": {
            subsystem: {**totals[subsystem],
                        "final_spares": spares[subsystem],
                        "final_down_units": down[subsystem]}
            for subsystem in SUBSYSTEMS
        },
        "labor": labor,
        "totals": {f"{subsystem}_{key}": sum(row[subsystem][key] for row in rows)
                   for subsystem in SUBSYSTEMS
                   for key in ("failures", "spares_delivered", "spares_overflow")},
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
        if document["schema"] != "synthetic-habitat-maintenance/1":
            raise ValueError("expected synthetic-habitat-maintenance/1")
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
            audit(document["settings"], profile, args.cycles, deliveries=enabled, trace=args.trace)
            for profile in selected for enabled in (True, False)
        ]
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"schema": "synthetic-habitat-maintenance-audit/1", "runs": results},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
