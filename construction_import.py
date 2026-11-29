"""Offline arithmetic comparison for synthetic one-time construction resources."""

import argparse
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import stat


REPORT_SCHEMA = "synthetic-habitat-construction-resource-comparison/1"
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_ROWS = 100_000
MAX_VALUE = 1_000_000_000_000
REL_TOLERANCE = 1e-9
ABS_TOLERANCE = 1e-8
SOURCE_REVISION_METHOD = (
    "SHA-256 over UTF-8 canonical JSON (sorted keys, compact separators) of parsed source content; "
    "an integrity fingerprint, not a release or review status"
)
SOURCE_IDENTITIES = (
    ("BUNKER-01-SYNTHETIC-PLAN", "examples/bunker/synthetic-bunker01.json", "ENERGY_ASSUMPTIONS"),
    ("BUNKER-01-WORK-BREAKDOWN", "projects/bunker01/construction/work-breakdown.csv", "WORK_PACKAGE_REGISTER"),
    ("BUNKER-01-FLEET-REGISTER", "projects/bunker01/construction/fleet-register.csv", "FLEET_REGISTER"),
)
PROVENANCE_FIELDS = {
    "sourceType", "statement", "aiAuthored", "ownerSupplied", "siteSupplied",
    "physicalValidationPerformed",
}
TOP_FIELDS = {
    "schemaVersion", "exportId", "exportType", "projectId", "status", "resourceScope",
    "unitSystem", "constructionAuthorized", "physicalValidationPerformed",
    "habitatDailyOperatingDemandIncluded", "readinessStatus", "unresolvedGateIds",
    "provenance", "sourceRevisionMethod", "planRevision", "sources", "quantityInputs",
    "quantities", "constructionEnergy", "notice",
}
ENERGY_FIELDS = {
    "schemaVersion", "exportId", "exportType", "projectId", "status", "unitSystem", "energyUnit",
    "energyScope", "constructionAuthorized", "physicalValidationPerformed",
    "habitatDailyOperatingDemandIncluded", "provenance", "sourceRevisionMethod", "sources",
    "assumptions", "modeledOnlySubtotal_kWh", "modeledAssumptionCount", "workPackages", "fleet",
    "modeledWorkPackageIds", "unknownWorkPackageIds", "unknownWorkPackageCount", "modeledFleetIds",
    "unknownFleetIds", "unknownFleetCount", "projectEnergyEstimateAvailable", "notice",
}
GEOMETRY_INPUT_FIELDS = {
    "internalLength_m", "internalWidth_m", "internalHeight_m", "wallThickness_m",
    "floorThickness_m", "roofThickness_m", "workingSpace_m", "drainageLayer_m", "roofCover_m",
    "provenance",
}
QUANTITY_FIELDS = {
    "geometry": {
        "externalLength_m", "externalWidth_m", "totalStructureHeight_m", "externalFootprint_m2",
        "excavationLength_m", "excavationWidth_m", "excavationDepth_m", "excavationFootprint_m2",
        "excavationVolume_m3", "enclosureDisplacement_m3",
    },
    "concrete": {
        "floorVolume_m3", "roofVolume_m3", "wallShellVolume_m3", "grossVolume_m3",
        "theoreticalAdjustedVolume_m3", "orderQuantity", "convention",
    },
    "earthworks": {
        "drainageLayerGrossVolume_m3", "nominalCompactedBackfillVolume_m3",
        "looseExcavatedSpoilVolume_m3", "inSituEquivalentRequiredForBackfill_m3",
        "excessInSituVolume_m3", "excessLooseHaulOffVolume_m3",
        "mathematicalInSituDeficitVolume_m3", "borrowOrHaulDecisionMade", "convention",
    },
    "waterproofing": {"netArea_m2", "wasteAdjustedArea_m2", "convention"},
}
ID_PATTERNS = {
    "workPackage": re.compile(r"BW-[0-9]{3}\Z"),
    "fleet": re.compile(r"BF-[0-9]{3}\Z"),
    "gate": re.compile(r"BG-[0-9]{3}\Z"),
}
REVISION_PATTERN = re.compile(r"sha256:[0-9a-f]{64}\Z")


def _object(value, fields, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be an object")
    unknown = sorted(set(value) - set(fields))
    missing = sorted(set(fields) - set(value))
    if unknown:
        raise ValueError(f"{path} has unknown fields: {', '.join(unknown)}")
    if missing:
        raise ValueError(f"{path} is missing fields: {', '.join(missing)}")
    return value


def _text(value, path, limit=4096):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"{path} must be a nonempty printable string of at most {limit} characters")
    return value


def _number(value, path, *, positive=False, signed=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{path} must be a finite JSON number")
    if (value < 0 and not signed) or (positive and value <= 0) or abs(value) > MAX_VALUE:
        raise ValueError(f"{path} is outside the supported numeric range")
    return float(value)


def _integer(value, path, expected=None):
    if type(value) is not int or value < 0 or (expected is not None and value != expected):
        raise ValueError(f"{path} does not match the recomputed count")
    return value


def _boolean(value, path, expected):
    if type(value) is not bool or value is not expected:
        raise ValueError(f"{path} must be {str(expected).lower()}")
    return value


def _constant(document, key, expected, path="input"):
    if document[key] != expected:
        raise ValueError(f"{path}.{key} must be {expected}")


def _list(value, path, limit=MAX_ROWS):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"{path} must be an array with at most {limit} entries")
    return value


def _identifier(value, path, kind):
    text = _text(value, path, 32)
    if not ID_PATTERNS[kind].fullmatch(text):
        raise ValueError(f"{path} has an unsupported {kind} ID")
    return text


def _provenance(value, path):
    row = _object(value, PROVENANCE_FIELDS, path)
    _constant(row, "sourceType", "SYNTHETIC_AGENT_AUTHORED", path)
    _text(row["statement"], f"{path}.statement")
    for key, expected in (("aiAuthored", True), ("ownerSupplied", False),
                          ("siteSupplied", False), ("physicalValidationPerformed", False)):
        _boolean(row[key], f"{path}.{key}", expected)
    return row


def _sources(value, path):
    rows = _list(value, path, 3)
    if len(rows) != 3:
        raise ValueError(f"{path} must contain exactly three source records")
    result = []
    for index, (row, expected) in enumerate(zip(rows, SOURCE_IDENTITIES)):
        item_path = f"{path}[{index}]"
        item = _object(row, {"sourceId", "canonicalPath", "role", "revision"}, item_path)
        identity = (item["sourceId"], item["canonicalPath"], item["role"])
        if identity != expected:
            raise ValueError(f"{item_path} does not match its stable source identity")
        revision = _text(item["revision"], f"{item_path}.revision", 71)
        if not REVISION_PATTERN.fullmatch(revision):
            raise ValueError(f"{item_path}.revision must be a SHA-256 content fingerprint")
        result.append(item)
    return result


def _sum(values, path):
    try:
        result = math.fsum(values)
    except OverflowError as exc:
        raise ValueError(f"{path} has a non-finite total") from exc
    if not math.isfinite(result):
        raise ValueError(f"{path} has a non-finite total")
    return result


def _close(actual, expected, path):
    if not math.isclose(actual, expected, rel_tol=REL_TOLERANCE, abs_tol=ABS_TOLERANCE):
        raise ValueError(f"{path} does not match recomputed arithmetic: {actual} != {expected}")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _read_source(path):
    source_path = Path(path)
    metadata = source_path.lstat()
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise ValueError("input must be a regular local file, not a symlink or special file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(source_path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("input must be a regular local file")
        with os.fdopen(descriptor, "rb") as source:
            descriptor = -1
            raw = source.read(MAX_INPUT_BYTES + 1)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"input exceeds the {MAX_INPUT_BYTES}-byte limit")
    if not raw:
        raise ValueError("input is empty")
    return raw


def _quantities(inputs_document, quantities_document):
    _object(quantities_document, QUANTITY_FIELDS, "quantities")
    inputs = _object(inputs_document, {"geometry", "soilModel", "wasteModel"}, "quantityInputs")
    geometry = _object(inputs["geometry"], GEOMETRY_INPUT_FIELDS, "quantityInputs.geometry")
    positive = (
        "internalLength_m", "internalWidth_m", "internalHeight_m", "wallThickness_m",
        "floorThickness_m", "roofThickness_m",
    )
    g = {key: _number(geometry[key], f"quantityInputs.geometry.{key}", positive=key in positive)
         for key in GEOMETRY_INPUT_FIELDS - {"provenance"}}
    _provenance(geometry["provenance"], "quantityInputs.geometry.provenance")
    soil = _object(inputs["soilModel"], {"looseBulkingFactor", "compactedToInSituRatio", "provenance"},
                   "quantityInputs.soilModel")
    loose = _number(soil["looseBulkingFactor"], "quantityInputs.soilModel.looseBulkingFactor", positive=True)
    ratio = _number(soil["compactedToInSituRatio"], "quantityInputs.soilModel.compactedToInSituRatio",
                    positive=True)
    _provenance(soil["provenance"], "quantityInputs.soilModel.provenance")
    waste = _object(inputs["wasteModel"], {"concreteWasteFraction", "waterproofingWasteFraction", "provenance"},
                    "quantityInputs.wasteModel")
    concrete_waste = _number(waste["concreteWasteFraction"], "quantityInputs.wasteModel.concreteWasteFraction")
    waterproof_waste = _number(waste["waterproofingWasteFraction"],
                               "quantityInputs.wasteModel.waterproofingWasteFraction")
    _provenance(waste["provenance"], "quantityInputs.wasteModel.provenance")

    external_length = _sum((g["internalLength_m"], 2 * g["wallThickness_m"]), "external length")
    external_width = _sum((g["internalWidth_m"], 2 * g["wallThickness_m"]), "external width")
    height = _sum((g["floorThickness_m"], g["internalHeight_m"], g["roofThickness_m"]), "structure height")
    excavation_length = _sum((external_length, 2 * g["workingSpace_m"]), "excavation length")
    excavation_width = _sum((external_width, 2 * g["workingSpace_m"]), "excavation width")
    depth = _sum((g["drainageLayer_m"], height, g["roofCover_m"]), "excavation depth")
    footprint = external_length * external_width
    excavation_footprint = excavation_length * excavation_width
    excavation = excavation_footprint * depth
    floor = footprint * g["floorThickness_m"]
    roof = footprint * g["roofThickness_m"]
    walls = footprint * g["internalHeight_m"] - (
        g["internalLength_m"] * g["internalWidth_m"] * g["internalHeight_m"]
    )
    gross = _sum((floor, roof, walls), "gross concrete")
    drainage = excavation_footprint * g["drainageLayer_m"]
    displacement = footprint * height
    backfill = excavation - displacement - drainage
    loose_spoil = excavation * loose
    required = backfill / ratio
    excess = excavation - required
    expected = {
        "geometry": {
            "externalLength_m": external_length, "externalWidth_m": external_width,
            "totalStructureHeight_m": height, "externalFootprint_m2": footprint,
            "excavationLength_m": excavation_length, "excavationWidth_m": excavation_width,
            "excavationDepth_m": depth, "excavationFootprint_m2": excavation_footprint,
            "excavationVolume_m3": excavation, "enclosureDisplacement_m3": displacement,
        },
        "concrete": {
            "floorVolume_m3": floor, "roofVolume_m3": roof, "wallShellVolume_m3": walls,
            "grossVolume_m3": gross, "theoreticalAdjustedVolume_m3": gross * (1 + concrete_waste),
        },
        "earthworks": {
            "drainageLayerGrossVolume_m3": drainage, "nominalCompactedBackfillVolume_m3": backfill,
            "looseExcavatedSpoilVolume_m3": loose_spoil, "inSituEquivalentRequiredForBackfill_m3": required,
            "excessInSituVolume_m3": excess, "excessLooseHaulOffVolume_m3": max(0, excess) * loose,
            "mathematicalInSituDeficitVolume_m3": max(0, -excess),
        },
        "waterproofing": {
            "netArea_m2": _sum((footprint, 2 * (external_length + external_width) * height),
                               "net waterproofing"),
            "wasteAdjustedArea_m2": _sum((footprint, 2 * (external_length + external_width) * height),
                                         "net waterproofing") * (1 + waterproof_waste),
        },
    }
    if walls <= 0 or backfill < 0:
        raise ValueError("quantity inputs produce non-positive wall shell or negative backfill")
    for section, fields in QUANTITY_FIELDS.items():
        path = f"quantities.{section}"
        actual = _object(quantities_document[section], fields, path)
        for key, value in expected[section].items():
            if not math.isfinite(value):
                raise ValueError(f"recomputed {path}.{key} is non-finite")
            _close(_number(actual[key], f"{path}.{key}", signed=True), value, f"{path}.{key}")
        if "convention" in fields:
            _text(actual["convention"], f"{path}.convention")
    _boolean(quantities_document["concrete"]["orderQuantity"], "quantities.concrete.orderQuantity", False)
    _boolean(quantities_document["earthworks"]["borrowOrHaulDecisionMade"],
             "quantities.earthworks.borrowOrHaulDecisionMade", False)
    return expected


def _energy(document):
    data = _object(document, ENERGY_FIELDS, "constructionEnergy")
    constants = {
        "schemaVersion": "1.0.0", "exportId": "BUNKER-01-CONSTRUCTION-ENERGY",
        "exportType": "SYNTHETIC_CONSTRUCTION_ENERGY_EXPORT", "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED", "unitSystem": "SI", "energyUnit": "kWh",
        "energyScope": "ONE_TIME_CONSTRUCTION_ONLY", "sourceRevisionMethod": SOURCE_REVISION_METHOD,
    }
    for key, expected in constants.items():
        _constant(data, key, expected, "constructionEnergy")
    for key in ("constructionAuthorized", "physicalValidationPerformed", "habitatDailyOperatingDemandIncluded",
                "projectEnergyEstimateAvailable"):
        _boolean(data[key], f"constructionEnergy.{key}", False)
    _provenance(data["provenance"], "constructionEnergy.provenance")
    notice = _text(data["notice"], "constructionEnergy.notice")
    if "not zero" not in notice or "daily operating demand" not in notice:
        raise ValueError("constructionEnergy.notice must retain unknown and operating-demand boundaries")
    _sources(data["sources"], "constructionEnergy.sources")

    assumptions = _list(data["assumptions"], "constructionEnergy.assumptions")
    package_totals = {}
    fleet_totals = {}
    pairs = set()
    for index, row in enumerate(assumptions):
        path = f"constructionEnergy.assumptions[{index}]"
        item = _object(row, {"sourceId", "packageId", "fleetId", "electricEnergy_kWh", "basis", "provenance"}, path)
        _constant(item, "sourceId", "BUNKER-01-SYNTHETIC-PLAN", path)
        package = _identifier(item["packageId"], f"{path}.packageId", "workPackage")
        fleet = _identifier(item["fleetId"], f"{path}.fleetId", "fleet")
        if (package, fleet) in pairs:
            raise ValueError(f"duplicate construction energy assumption: {package}/{fleet}")
        pairs.add((package, fleet))
        value = _number(item["electricEnergy_kWh"], f"{path}.electricEnergy_kWh", positive=True)
        _text(item["basis"], f"{path}.basis")
        _provenance(item["provenance"], f"{path}.provenance")
        package_totals[package] = _sum((package_totals.get(package, 0), value), f"{package} energy subtotal")
        fleet_totals[fleet] = _sum((fleet_totals.get(fleet, 0), value), f"{fleet} energy subtotal")

    def rows(field, id_field, kind, source_id):
        result = {}
        for index, row in enumerate(_list(data[field], f"constructionEnergy.{field}")):
            path = f"constructionEnergy.{field}[{index}]"
            item = _object(row, {"sourceId", id_field, "estimateStatus", "electricEnergy_kWh"}, path)
            _constant(item, "sourceId", source_id, path)
            ident = _identifier(item[id_field], f"{path}.{id_field}", kind)
            if ident in result:
                raise ValueError(f"duplicate construction energy {kind} ID: {ident}")
            status = item["estimateStatus"]
            if status not in {"MODELED_SYNTHETIC", "UNKNOWN"}:
                raise ValueError(f"{path}.estimateStatus is unsupported")
            if status == "UNKNOWN":
                if item["electricEnergy_kWh"] is not None:
                    raise ValueError(f"{path} unknown energy must be null, not zero")
            else:
                _number(item["electricEnergy_kWh"], f"{path}.electricEnergy_kWh", positive=True)
            result[ident] = item
        return result

    packages = rows("workPackages", "packageId", "workPackage", "BUNKER-01-WORK-BREAKDOWN")
    fleet = rows("fleet", "fleetId", "fleet", "BUNKER-01-FLEET-REGISTER")
    modeled_packages = sorted(key for key, row in packages.items() if row["estimateStatus"] == "MODELED_SYNTHETIC")
    unknown_packages = sorted(key for key, row in packages.items() if row["estimateStatus"] == "UNKNOWN")
    modeled_fleet = sorted(key for key, row in fleet.items() if row["estimateStatus"] == "MODELED_SYNTHETIC")
    unknown_fleet = sorted(key for key, row in fleet.items() if row["estimateStatus"] == "UNKNOWN")
    if modeled_packages != sorted(package_totals) or modeled_fleet != sorted(fleet_totals):
        raise ValueError("constructionEnergy modeled rows do not match assumption coverage")
    for ident, total in package_totals.items():
        _close(packages[ident]["electricEnergy_kWh"], total,
               f"constructionEnergy.workPackages.{ident}.electricEnergy_kWh")
    for ident, total in fleet_totals.items():
        _close(fleet[ident]["electricEnergy_kWh"], total, f"constructionEnergy.fleet.{ident}.electricEnergy_kWh")
    subtotal = _number(data["modeledOnlySubtotal_kWh"], "constructionEnergy.modeledOnlySubtotal_kWh")
    _close(subtotal, _sum(package_totals.values(), "package modeled subtotal"),
           "constructionEnergy.modeledOnlySubtotal_kWh")
    _close(subtotal, _sum(fleet_totals.values(), "fleet modeled subtotal"),
           "constructionEnergy.modeledOnlySubtotal_kWh")
    expected_lists = {
        "modeledWorkPackageIds": modeled_packages, "unknownWorkPackageIds": unknown_packages,
        "modeledFleetIds": modeled_fleet, "unknownFleetIds": unknown_fleet,
    }
    for field, expected in expected_lists.items():
        kind = "workPackage" if "WorkPackage" in field else "fleet"
        values = [_identifier(item, f"constructionEnergy.{field}[{index}]", kind)
                  for index, item in enumerate(_list(data[field], f"constructionEnergy.{field}"))]
        if values != expected or len(values) != len(set(values)):
            raise ValueError(f"constructionEnergy.{field} does not match sorted row coverage")
    for field, expected in (("modeledAssumptionCount", len(assumptions)),
                            ("unknownWorkPackageCount", len(unknown_packages)),
                            ("unknownFleetCount", len(unknown_fleet))):
        _integer(data[field], f"constructionEnergy.{field}", expected)
    return {
        "modeled_only_subtotal_kwh": subtotal,
        "modeled_assumption_count": len(assumptions),
        "unknown_work_package_ids": unknown_packages,
        "unknown_fleet_ids": unknown_fleet,
        "project_energy_estimate_available": False,
    }


def _validate(document, source):
    data = _object(document, TOP_FIELDS, "input")
    constants = {
        "schemaVersion": "1.0.0", "exportId": "BUNKER-01-CONSTRUCTION-RESOURCES",
        "exportType": "SYNTHETIC_CONSTRUCTION_RESOURCE_EXPORT", "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED", "resourceScope": "ONE_TIME_CONSTRUCTION_ONLY",
        "unitSystem": "SI", "sourceRevisionMethod": SOURCE_REVISION_METHOD,
        "readinessStatus": "BLOCKED_UNRESOLVED_HUMAN_GATES",
    }
    for key, expected in constants.items():
        _constant(data, key, expected)
    for key in ("constructionAuthorized", "physicalValidationPerformed", "habitatDailyOperatingDemandIncluded"):
        _boolean(data[key], key, False)
    _provenance(data["provenance"], "provenance")
    notice = _text(data["notice"], "notice")
    if not all(text in notice for text in ("one-time construction", "not zero", "daily operating demand",
                                           "Construction remains blocked")):
        raise ValueError("notice must retain one-time, unknown, operating-demand and blocking boundaries")
    gates = [_identifier(item, f"unresolvedGateIds[{index}]", "gate")
             for index, item in enumerate(_list(data["unresolvedGateIds"], "unresolvedGateIds", 1000))]
    if not gates or gates != sorted(set(gates)):
        raise ValueError("unresolvedGateIds must be nonempty, unique and sorted")
    plan_revision = _text(data["planRevision"], "planRevision", 71)
    if not REVISION_PATTERN.fullmatch(plan_revision):
        raise ValueError("planRevision must be a SHA-256 content fingerprint")
    sources = _sources(data["sources"], "sources")
    quantities = _quantities(data["quantityInputs"], data["quantities"])
    energy = _energy(data["constructionEnergy"])
    if sources != data["constructionEnergy"]["sources"]:
        raise ValueError("sources must exactly match constructionEnergy.sources")
    if plan_revision != sources[0]["revision"]:
        raise ValueError("planRevision does not match the parsed-plan source revision")
    if data["provenance"] != data["constructionEnergy"]["provenance"]:
        raise ValueError("provenance must match constructionEnergy.provenance")
    return {
        "schema": REPORT_SCHEMA,
        "data_kind": "synthetic",
        "report_type": "offline_construction_resource_comparison",
        "source": source,
        "resource_scope": "ONE_TIME_CONSTRUCTION_ONLY",
        "plan_revision": plan_revision,
        "quantities": quantities,
        "construction_energy": energy,
        "comparison": {
            "quantity_arithmetic_recomputed": True,
            "energy_subtotals_recomputed": True,
            "unknown_energy_is_not_zero": True,
            "habitat_scenario_emitted": False,
            "recurring_operating_demand_added": False,
        },
        "limitations": [
            "One-time synthetic stocks only; no recurring habitat operating flow is inferred.",
            "Unknown energy is null coverage, not zero; the modeled subtotal is not total project energy.",
            "SHA-256 supports byte pinning, not authenticity, engineering review or physical validation.",
            "Construction remains synthetic, blocked, nonhabitable and unapproved; this is not a habitat scenario.",
        ],
    }


def compare_construction_resources(path, expected_sha256=None):
    """Read one explicit regular local path and return a deterministic comparison report."""
    if expected_sha256 is not None and (
        not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256)
    ):
        raise ValueError("expected SHA-256 must contain exactly 64 hexadecimal characters")
    raw = _read_source(path)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and not hmac.compare_digest(digest, expected_sha256.lower()):
        raise ValueError(f"source SHA-256 mismatch: computed {digest}")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                              parse_constant=_invalid_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc
    if not isinstance(document, dict):
        raise ValueError("input must be a JSON object")
    source = {
        "path": str(path), "bytes": len(raw), "sha256": digest,
        "expected_sha256_verified": expected_sha256 is not None,
        "export_id": document.get("exportId"), "project_id": document.get("projectId"),
        "status": document.get("status"), "import_mode": "offline_explicit_path_no_network",
    }
    return _validate(document, source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Explicit path to construction-resources JSON")
    parser.add_argument("--expect-sha256", help="Require source bytes to match this SHA-256 hex digest")
    args = parser.parse_args(argv)
    try:
        report = compare_construction_resources(args.input, expected_sha256=args.expect_sha256)
        output = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(output, end="")


if __name__ == "__main__":
    main()
