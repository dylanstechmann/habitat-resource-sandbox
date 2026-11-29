"""Dispatch one synthetic site electricity budget across subsystem demand traces."""

import argparse
import hashlib
import json
import math
import os
import stat
from pathlib import Path

from indoor_import import MAX_INPUT_BYTES, _invalid_constant, _unique_object


SCHEMA = "synthetic-shared-electricity-bus/1"
PROFILE_SCHEMA = "synthetic-shared-electricity-bus-profiles/1"
CATEGORIES = (
    "air_scrubbing",
    "water_treatment",
    "thermal_rejection",
    "base_autonomy",
    "farm_lighting",
    "collection",
    "maintenance_lift",
)
MAX_INTERVALS = 1000
MAX_VALUE = 1_000_000_000
TOLERANCE = 1e-9


def _amount(value, field, *, limit=MAX_VALUE):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    if not 0 <= value <= limit:
        raise ValueError(f"{field} must be between 0 and {limit}")
    return float(value)


def _series(values, field):
    if not isinstance(values, list) or not 1 <= len(values) <= MAX_INTERVALS:
        raise ValueError(f"{field} must contain between 1 and {MAX_INTERVALS} values")
    return [_amount(value, f"{field}[{index}]") for index, value in enumerate(values)]


def _priority(value):
    if not isinstance(value, (list, tuple)) or len(value) != len(CATEGORIES):
        raise ValueError("priority must list each category exactly once")
    if any(not isinstance(name, str) for name in value):
        raise ValueError("priority entries must be strings")
    if len(set(value)) != len(value) or set(value) != set(CATEGORIES):
        raise ValueError("priority must list each category exactly once")
    return tuple(value)


def _storage(start, capacity):
    capacity = _amount(capacity, "storage_capacity_kwh")
    start = _amount(start, "initial_storage_kwh", limit=capacity)
    return start, capacity


def _independent(served_values, requested_values, demands, intervals):
    if served_values is None and requested_values is None:
        return None, None
    if served_values is None or requested_values is None:
        raise ValueError("independent_served and independent_requested must be supplied together")
    for label, values in (("independent_served", served_values),
                          ("independent_requested", requested_values)):
        if not isinstance(values, dict) or set(values) != set(CATEGORIES):
            raise ValueError(f"{label} must contain exactly: " + ", ".join(CATEGORIES))
    served_result, requested_result = {}, {}
    for name in CATEGORIES:
        served = _series(served_values[name], f"independent_served.{name}")
        independent_requested = _series(
            requested_values[name], f"independent_requested.{name}")
        if len(served) != intervals or len(independent_requested) != intervals:
            raise ValueError(
                f"independent {name} series must match the demand horizon")
        for index, (amount_served, amount_requested) in enumerate(
                zip(served, independent_requested)):
            if amount_served > amount_requested and not math.isclose(
                    amount_served, amount_requested, rel_tol=1e-12, abs_tol=TOLERANCE):
                raise ValueError(
                    f"independent_served.{name}[{index}] must not exceed requested energy")
            if amount_requested + TOLERANCE < demands[name][index]:
                raise ValueError(
                    f"independent_requested.{name}[{index}] must cover the shared demand")
        served_result[name] = served
        requested_result[name] = independent_requested
    return served_result, requested_result


def _deduplicated(independent, independent_demand, requested, intervals):
    """Remove the carved farm share so independent totals use one demand set."""
    carved = [
        max(0.0, independent_demand["base_autonomy"][index]
            - requested["base_autonomy"][index])
        for index in range(intervals)
    ]
    farm_served = independent["farm_lighting"]
    deduplicated_demand = {name: list(independent_demand[name]) for name in CATEGORIES}
    deduplicated_served = {name: list(independent[name]) for name in CATEGORIES}
    for index in range(intervals):
        farm_overlap = min(farm_served[index], carved[index])
        base_requested = requested["base_autonomy"][index]
        base_served = max(0.0, independent["base_autonomy"][index] - farm_overlap)
        deduplicated_demand["base_autonomy"][index] = base_requested
        deduplicated_served["base_autonomy"][index] = min(base_requested, base_served)
    return carved, deduplicated_demand, deduplicated_served


def dispatch(demands, generation_kwh, initial_storage_kwh, storage_capacity_kwh, *,
             priority=CATEGORIES, independent_served=None, independent_requested=None,
             step_hours=12.0):
    """Serve one generation/storage budget against prioritized interval demands."""
    order = _priority(priority)
    if not isinstance(demands, dict) or set(demands) != set(CATEGORIES):
        raise ValueError("demands must contain exactly: " + ", ".join(CATEGORIES))
    requested = {name: _series(demands[name], f"demands.{name}") for name in CATEGORIES}
    lengths = {len(values) for values in requested.values()}
    if len(lengths) != 1:
        raise ValueError("every demand series must have the same length")
    intervals = lengths.pop()
    generation = _series(generation_kwh, "generation_kwh")
    storage, capacity = _storage(initial_storage_kwh, storage_capacity_kwh)
    initial_storage = storage
    step_hours = _amount(step_hours, "step_hours", limit=24)
    if step_hours == 0:
        raise ValueError("step_hours must be positive")
    independent, independent_demand = _independent(
        independent_served, independent_requested, requested, intervals)
    if independent is not None:
        carved, deduplicated_demand, deduplicated_served = _deduplicated(
            independent, independent_demand, requested, intervals)

    totals = {
        name: {"requested_kwh": 0.0, "served_kwh": 0.0, "unserved_kwh": 0.0,
               "first_unserved_hour": None}
        for name in order
    }
    rows = []
    for index in range(intervals):
        supply = generation[index % len(generation)]
        available = storage + supply
        row = {
            "start_hour": index * step_hours,
            "generation_kwh": supply,
            "storage_start_kwh": storage,
            "requested_kwh": 0.0,
            "served_kwh": 0.0,
            "unserved_kwh": 0.0,
            "categories": {},
        }
        served_values, unserved_values, requested_values = [], [], []
        for name in order:
            amount_requested = requested[name][index]
            amount_served = min(amount_requested, available)
            available -= amount_served
            amount_unserved = amount_requested - amount_served
            row["categories"][name] = {
                "requested_kwh": amount_requested,
                "served_kwh": amount_served,
                "unserved_kwh": amount_unserved,
            }
            requested_values.append(amount_requested)
            served_values.append(amount_served)
            unserved_values.append(amount_unserved)
            record = totals[name]
            record["requested_kwh"] += amount_requested
            record["served_kwh"] += amount_served
            record["unserved_kwh"] += amount_unserved
            if (amount_unserved > 0 and record["first_unserved_hour"] is None
                    and not math.isclose(amount_requested, amount_served, rel_tol=1e-12)):
                record["first_unserved_hour"] = row["start_hour"]
        row["requested_kwh"] = math.fsum(requested_values)
        row["served_kwh"] = math.fsum(served_values)
        row["unserved_kwh"] = math.fsum(unserved_values)
        if not math.isclose(row["served_kwh"] + row["unserved_kwh"], row["requested_kwh"],
                            rel_tol=1e-12, abs_tol=TOLERANCE):
            raise ValueError("interval energy conservation failed")
        row["storage_end_kwh"] = min(available, capacity)
        row["storage_overflow_kwh"] = available - row["storage_end_kwh"]
        rows.append(row)
        storage = row["storage_end_kwh"]

    requested_total = math.fsum(row["requested_kwh"] for row in rows)
    served_total = math.fsum(row["served_kwh"] for row in rows)
    unserved_total = math.fsum(row["unserved_kwh"] for row in rows)
    if not math.isclose(served_total + unserved_total, requested_total,
                        rel_tol=1e-12, abs_tol=TOLERANCE):
        raise ValueError("total energy conservation failed")

    first_unserved = min(
        (record["first_unserved_hour"] for record in totals.values()
         if record["first_unserved_hour"] is not None),
        default=None,
    )
    report = {
        "schema": SCHEMA,
        "step_hours": step_hours,
        "interval_count": intervals,
        "priority": list(order),
        "totals": {
            "generation_kwh": math.fsum(row["generation_kwh"] for row in rows),
            "storage_initial_kwh": initial_storage,
            "storage_capacity_kwh": capacity,
            "storage_final_kwh": storage,
            "storage_overflow_kwh": math.fsum(row["storage_overflow_kwh"] for row in rows),
            "requested_kwh": requested_total,
            "served_kwh": served_total,
            "unserved_kwh": unserved_total,
            "first_unserved_hour": first_unserved,
        },
        "categories": {},
        "intervals": rows,
    }
    for name in order:
        record = dict(totals[name])
        record["requested_kwh"] = math.fsum(row["categories"][name]["requested_kwh"] for row in rows)
        record["served_kwh"] = math.fsum(row["categories"][name]["served_kwh"] for row in rows)
        record["unserved_kwh"] = math.fsum(row["categories"][name]["unserved_kwh"] for row in rows)
        if independent is not None:
            independent_requested_total = math.fsum(independent_demand[name])
            independent_served_total = math.fsum(independent[name])
            independent_unserved = math.fsum(
                amount_requested - amount_served
                for amount_requested, amount_served in zip(independent_demand[name], independent[name])
            )
            deduplicated_requested_total = math.fsum(deduplicated_demand[name])
            deduplicated_served_total = math.fsum(deduplicated_served[name])
            deduplicated_unserved = math.fsum(
                amount_requested - amount_served
                for amount_requested, amount_served in zip(deduplicated_demand[name],
                                                           deduplicated_served[name])
            )
            record.update({
                "independent_requested_kwh": independent_requested_total,
                "independent_served_kwh": independent_served_total,
                "independent_unserved_kwh": independent_unserved,
                "deduplicated_requested_kwh": deduplicated_requested_total,
                "deduplicated_served_kwh": deduplicated_served_total,
                "deduplicated_unserved_kwh": deduplicated_unserved,
                "additional_unserved_kwh": record["unserved_kwh"] - deduplicated_unserved,
            })
        report["categories"][name] = record

    if independent is not None:
        independent_requested = math.fsum(
            report["categories"][name]["deduplicated_requested_kwh"] for name in order)
        independent_served_total = math.fsum(
            report["categories"][name]["deduplicated_served_kwh"] for name in order)
        independent_unserved = math.fsum(
            report["categories"][name]["deduplicated_unserved_kwh"] for name in order)
        raw_requested = math.fsum(
            report["categories"][name]["independent_requested_kwh"] for name in order)
        raw_served = math.fsum(
            report["categories"][name]["independent_served_kwh"] for name in order)
        raw_unserved = math.fsum(
            report["categories"][name]["independent_unserved_kwh"] for name in order)
        report["independent_budget"] = {
            "requested_kwh": independent_requested,
            "served_kwh": independent_served_total,
            "unserved_kwh": independent_unserved,
            "raw_requested_kwh": raw_requested,
            "raw_served_kwh": raw_served,
            "raw_unserved_kwh": raw_unserved,
            "shared_requested_kwh": requested_total,
            "shared_served_kwh": served_total,
            "shared_unserved_kwh": unserved_total,
            "carved_out_kwh": math.fsum(carved),
            "additional_unserved_kwh": unserved_total - independent_unserved,
        }
    return report


def _read_profile(path):
    """Read one bounded regular local profile without following symlinks."""
    source_path = Path(path)
    metadata = source_path.lstat()
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise ValueError("profile input must be a regular local file, not a symlink or special file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(source_path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("profile input must be a regular local file")
        with os.fdopen(descriptor, "rb") as source:
            descriptor = -1
            raw = source.read(MAX_INPUT_BYTES + 1)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"profile input exceeds the {MAX_INPUT_BYTES}-byte limit")
    if not raw:
        raise ValueError("profile input is empty")
    digest = hashlib.sha256(raw).hexdigest()
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                              parse_constant=_invalid_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc
    return document, digest


def load_profiles(path):
    """Load and validate an explicit shared-bus generation/storage profile."""
    document, digest = _read_profile(path)
    if not isinstance(document, dict) or document.get("schema") != PROFILE_SCHEMA:
        raise ValueError(f"expected {PROFILE_SCHEMA}")
    if set(document) != {"schema", "settings", "sites"}:
        raise ValueError("profile document must contain exactly schema, settings and sites")
    settings = document["settings"]
    if not isinstance(settings, dict) or set(settings) != {
            "step_hours", "priority", "thermal_kwh_per_rejected_kwh"}:
        raise ValueError(
            "settings must contain exactly step_hours, priority and thermal_kwh_per_rejected_kwh")
    config = {
        "step_hours": _amount(settings["step_hours"], "settings.step_hours", limit=24),
        "priority": list(_priority(settings["priority"])),
        "thermal_kwh_per_rejected_kwh": _amount(
            settings["thermal_kwh_per_rejected_kwh"],
            "settings.thermal_kwh_per_rejected_kwh", limit=1_000_000),
    }
    if config["step_hours"] == 0:
        raise ValueError("settings.step_hours must be positive")
    if not isinstance(document["sites"], list) or not 1 <= len(document["sites"]) <= 32:
        raise ValueError("sites must contain between 1 and 32 entries")
    sites = {}
    for index, site in enumerate(document["sites"]):
        path_name = f"sites[{index}]"
        if not isinstance(site, dict) or set(site) != {
                "id", "generation_kw_by_interval", "initial_storage_kwh",
                "storage_capacity_kwh", "collection_kwh_per_l", "maintenance_lift_kw"}:
            raise ValueError(
                f"{path_name} must contain exactly id, generation_kw_by_interval, "
                "initial_storage_kwh, storage_capacity_kwh, collection_kwh_per_l and "
                "maintenance_lift_kw")
        name = site["id"]
        if (not isinstance(name, str) or not name.strip() or not name.isprintable()
                or len(name) > 96):
            raise ValueError(f"{path_name}.id must be a short, nonempty printable string")
        if name in sites:
            raise ValueError("site IDs must be unique")
        start, capacity = _storage(site["initial_storage_kwh"], site["storage_capacity_kwh"])
        generation = _series(site["generation_kw_by_interval"],
                             f"{path_name}.generation_kw_by_interval")
        if len(generation) > 24:
            raise ValueError(f"{path_name}.generation_kw_by_interval must have at most 24 values")
        sites[name] = {
            "generation_kw_by_interval": generation,
            "initial_storage_kwh": start,
            "storage_capacity_kwh": capacity,
            "collection_kwh_per_l": _amount(
                site["collection_kwh_per_l"], f"{path_name}.collection_kwh_per_l"),
            "maintenance_lift_kw": _amount(
                site["maintenance_lift_kw"], f"{path_name}.maintenance_lift_kw"),
        }
    return {"settings": config, "sites": sites, "sha256": digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", type=Path)
    args = parser.parse_args()
    try:
        result = load_profiles(args.profiles)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
