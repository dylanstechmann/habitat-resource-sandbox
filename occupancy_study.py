"""Compare scheduled spares and their effect on synthetic habitat service."""

import argparse
import json
from pathlib import Path

import air
from habitat import amount
from indoor_import import _load_json
import maintenance
import recycling
import thermal


SCHEMAS = {
    "maintenance": "synthetic-habitat-maintenance/1",
    "atmosphere": "synthetic-habitat-atmosphere/1",
    "thermal": "synthetic-habitat-thermal/1",
    "recycling": "synthetic-wastewater-recycling/1",
}


def _profiles(document, schema):
    if not isinstance(document, dict) or document.get("schema") != schema:
        raise ValueError(f"expected {schema}")
    profiles = document.get("profiles")
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= 32:
        raise ValueError("expected between 1 and 32 profiles")
    indexed = {}
    for profile in profiles:
        if not isinstance(profile, dict) or profile.keys() != {"id", "steps"}:
            raise ValueError("profile must contain id and steps")
        name = profile["id"]
        if not isinstance(name, str) or name in indexed:
            raise ValueError("profile IDs must be unique strings")
        if not isinstance(profile["steps"], list) or not profile["steps"]:
            raise ValueError("profile steps must be a nonempty array")
        indexed[name] = profile
    return indexed


def compare(maintenance_path, atmosphere_path, thermal_path, recycling_path,
            cycles, *, scenario=None, makeup=True, trace=False):
    """Replay each resource ledger against the same interval-start service schedule."""
    paths = (maintenance_path, atmosphere_path, thermal_path, recycling_path)
    settings, profiles, digests = {}, {}, {}
    for (name, schema), path in zip(SCHEMAS.items(), paths):
        document, _, digests[name] = _load_json(path)
        profiles[name] = _profiles(document, schema)
        settings[name] = document["settings"]
    hours = [amount(config["step_hours"], "step_hours", limit=24) for config in settings.values()]
    if hours[0] == 0 or any(value != hours[0] for value in hours):
        raise ValueError("all profiles must share a positive step_hours value")
    names = profiles["maintenance"].keys()
    if any(index.keys() != names for index in profiles.values()):
        raise ValueError("all profile files must cover the same scenario IDs")
    if scenario is not None and scenario not in names:
        raise ValueError("no matching scenario")

    results = []
    for ident in names if scenario is None else (scenario,):
        selected = {name: profile[ident] for name, profile in profiles.items()}
        if len({len(profile["steps"]) for profile in selected.values()}) != 1:
            raise ValueError(f"{ident}: all profiles must have the same number of intervals per cycle")
        for deliveries in (True, False):
            spares = maintenance.audit(settings["maintenance"], selected["maintenance"], cycles,
                                       deliveries=deliveries, trace=True)
            schedules = {
                subsystem: [not row[subsystem]["service_loss"] for row in spares["intervals"]]
                for subsystem in maintenance.SUBSYSTEMS
            }
            if not trace:
                del spares["intervals"]
            results.append({
                "scenario": ident,
                "spare_deliveries_enabled": deliveries,
                "maintenance": spares,
                "atmosphere": air.audit(
                    settings["atmosphere"], selected["atmosphere"], cycles,
                    makeup=makeup, availability=schedules["scrubber"], trace=trace,
                ),
                "thermal": thermal.audit(
                    settings["thermal"], selected["thermal"], cycles,
                    availability=schedules["rejection"], trace=trace,
                ),
                "recycling": recycling.audit(
                    settings["recycling"], selected["recycling"], cycles,
                    availability=schedules["treatment"], trace=trace,
                ),
            })
    return {
        "schema": "synthetic-habitat-occupancy-study/1",
        "cycles": cycles,
        "step_hours": hours[0],
        "input_sha256": digests,
        "boundary": (
            "Agent-run synthetic comparison with independent power and inventory ledgers. "
            "The study couples maintenance availability only; it supplies no habitat design or occupancy evidence."
        ),
        "runs": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in SCHEMAS:
        parser.add_argument(f"{name}_profiles", type=Path)
    parser.add_argument("--cycles", type=int, default=30)
    parser.add_argument("--scenario")
    parser.add_argument("--no-oxygen-makeup", action="store_true")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    try:
        result = compare(
            args.maintenance_profiles, args.atmosphere_profiles, args.thermal_profiles,
            args.recycling_profiles, args.cycles, scenario=args.scenario,
            makeup=not args.no_oxygen_makeup, trace=args.trace,
        )
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
