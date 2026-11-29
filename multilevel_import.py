"""Offline arithmetic comparison for synthetic multi-level construction resources."""

import argparse
import hashlib
import hmac
import json
import math
import re

from construction_import import (
    ABS_TOLERANCE,
    ENERGY_FIELDS,
    GEOMETRY_INPUT_FIELDS,
    REL_TOLERANCE,
    REVISION_PATTERN,
    SOURCE_REVISION_METHOD,
    _boolean,
    _close,
    _constant,
    _identifier,
    _integer,
    _invalid_constant,
    _list,
    _number,
    _object,
    _provenance,
    _read_source,
    _sum,
    _text,
    _unique_object,
)


REPORT_SCHEMA = "synthetic-habitat-multilevel-construction-comparison/1"
MAX_LEVELS = 100
MIN_LEVELS = 2
SOURCE_IDENTITIES = (
    ("BUNKER-01-SYNTHETIC-PLAN", "examples/bunker/synthetic-bunker01-multilevel.json",
     "ENERGY_ASSUMPTIONS"),
    ("BUNKER-01-WORK-BREAKDOWN", "projects/bunker01/construction/work-breakdown.csv",
     "WORK_PACKAGE_REGISTER"),
    ("BUNKER-01-FLEET-REGISTER", "projects/bunker01/construction/fleet-register.csv",
     "FLEET_REGISTER"),
)
DECLARATION_IDENTITY = (
    "BUNKER-01-MULTILEVEL-DECLARATION",
    "examples/bunker/synthetic-bunker01-multilevel.json",
    "MULTILEVEL_DECLARATION",
)
TOP_FIELDS = {
    "schemaVersion", "exportId", "exportType", "projectId", "status", "resourceScope",
    "unitSystem", "constructionAuthorized", "physicalValidationPerformed",
    "habitatDailyOperatingDemandIncluded", "habitable", "nonHabitable", "constructionBlocked",
    "readinessStatus", "levelCount", "unresolvedGateIds", "provenance", "sourceRevisionMethod",
    "planRevision", "sources", "quantityInputs", "quantities", "constructionEnergy",
    "verticalTransportEnergy", "notice",
}
MULTILEVEL_INPUT_FIELDS = {
    "levelCount", "liftShaft", "egressStair", "verticalTransport", "provenance",
}
LIFT_SHAFT_INPUT_FIELDS = {
    "internalLength_m", "internalWidth_m", "wallThickness_m", "provenance",
}
EGRESS_STAIR_INPUT_FIELDS = {
    "clearWidth_m", "horizontalRunPerFlight_m", "waistThickness_m", "landingArea_m2",
    "landingThickness_m", "provenance",
}
VERTICAL_TRANSPORT_INPUT_FIELDS = {
    "electricEnergyPerLevel_kWh", "basis", "provenance",
}
GEOMETRY_QUANTITY_FIELDS = {
    "externalLength_m", "externalWidth_m", "totalStructureHeight_m", "externalFootprint_m2",
    "excavationLength_m", "excavationWidth_m", "excavationDepth_m", "excavationFootprint_m2",
    "excavationVolume_m3", "enclosureDisplacement_m3",
}
CONCRETE_QUANTITY_FIELDS = {
    "floorVolume_m3", "roofVolume_m3", "wallShellVolume_m3", "liftShaftWallVolume_m3",
    "egressStairFlightVolume_m3", "egressStairLandingVolume_m3",
    "circulationConcreteVolume_m3", "grossVolume_m3", "theoreticalAdjustedVolume_m3",
    "orderQuantity", "convention",
}
EARTHWORKS_QUANTITY_FIELDS = {
    "drainageLayerGrossVolume_m3", "nominalCompactedBackfillVolume_m3",
    "looseExcavatedSpoilVolume_m3", "inSituEquivalentRequiredForBackfill_m3",
    "excessInSituVolume_m3", "excessLooseHaulOffVolume_m3",
    "mathematicalInSituDeficitVolume_m3", "borrowOrHaulDecisionMade", "convention",
}
WATERPROOFING_QUANTITY_FIELDS = {"netArea_m2", "wasteAdjustedArea_m2", "convention"}
MULTILEVEL_QUANTITY_FIELDS = {
    "levelCount", "levelModuleHeight_m", "totalStructureHeight_m", "levels", "liftShaft",
    "egressStair", "totals",
}
LEVEL_QUANTITY_FIELDS = {
    "levelIndex", "floorSlabVolume_m3", "wallShellVolume_m3", "liftShaftWallVolume_m3",
    "egressStairFlightVolume_m3", "egressStairLandingVolume_m3", "roofVolume_m3",
    "levelConcreteVolume_m3",
}
LIFT_SHAFT_QUANTITY_FIELDS = {
    "internalLength_m", "internalWidth_m", "wallThickness_m", "externalLength_m",
    "externalWidth_m", "wallCrossSectionArea_m2", "servedLevelCount", "wallVolume_m3",
}
EGRESS_STAIR_QUANTITY_FIELDS = {
    "flightCount", "clearWidth_m", "horizontalRunPerFlight_m", "waistThickness_m",
    "flightPlanArea_m2", "flightVolume_m3", "landingCount", "landingArea_m2",
    "landingThickness_m", "landingVolume_m3",
}
MULTILEVEL_TOTALS_FIELDS = {
    "floorSlabVolume_m3", "wallShellVolume_m3", "roofVolume_m3",
    "liftShaftWallVolume_m3", "egressStairFlightVolume_m3",
    "egressStairLandingVolume_m3", "circulationConcreteVolume_m3", "grossConcreteVolume_m3",
}
VERTICAL_TRANSPORT_ENERGY_FIELDS = {
    "energyScope", "energyUnit", "liftServedLevels", "modeledElectricEnergyPerLevel_kWh",
    "modeledOnlyTotal_kWh", "estimateStatus", "includedInConstructionEnergySubtotal",
    "basis", "provenance", "notice",
}


def _bounded_integer(value, path, minimum=MIN_LEVELS, maximum=MAX_LEVELS):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{path} must be an integer between {minimum} and {maximum}")
    return value


def _sources(value, path, identities):
    rows = _list(value, path, len(identities))
    if len(rows) != len(identities):
        raise ValueError(f"{path} must contain exactly {len(identities)} source records")
    result = []
    for index, (row, expected) in enumerate(zip(rows, identities)):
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
    for key in ("constructionAuthorized", "physicalValidationPerformed",
                "habitatDailyOperatingDemandIncluded", "projectEnergyEstimateAvailable"):
        _boolean(data[key], f"constructionEnergy.{key}", False)
    _provenance(data["provenance"], "constructionEnergy.provenance")
    notice = _text(data["notice"], "constructionEnergy.notice")
    if "not zero" not in notice or "daily operating demand" not in notice:
        raise ValueError("constructionEnergy.notice must retain unknown and operating-demand boundaries")
    _sources(data["sources"], "constructionEnergy.sources", SOURCE_IDENTITIES)

    assumptions = _list(data["assumptions"], "constructionEnergy.assumptions")
    package_totals = {}
    fleet_totals = {}
    pairs = set()
    for index, row in enumerate(assumptions):
        path = f"constructionEnergy.assumptions[{index}]"
        item = _object(row, {"sourceId", "packageId", "fleetId", "electricEnergy_kWh",
                             "basis", "provenance"}, path)
        _constant(item, "sourceId", "BUNKER-01-SYNTHETIC-PLAN", path)
        package = _identifier(item["packageId"], f"{path}.packageId", "workPackage")
        fleet = _identifier(item["fleetId"], f"{path}.fleetId", "fleet")
        if (package, fleet) in pairs:
            raise ValueError(f"duplicate construction energy assumption: {package}/{fleet}")
        pairs.add((package, fleet))
        value = _number(item["electricEnergy_kWh"], f"{path}.electricEnergy_kWh", positive=True)
        _text(item["basis"], f"{path}.basis")
        _provenance(item["provenance"], f"{path}.provenance")
        package_totals[package] = _sum((package_totals.get(package, 0), value),
                                       f"{package} energy subtotal")
        fleet_totals[fleet] = _sum((fleet_totals.get(fleet, 0), value),
                                   f"{fleet} energy subtotal")

    def rows(field, id_field, kind, source_id):
        result = {}
        for index, row in enumerate(_list(data[field], f"constructionEnergy.{field}")):
            path = f"constructionEnergy.{field}[{index}]"
            item = _object(row, {"sourceId", id_field, "estimateStatus", "electricEnergy_kWh"},
                           path)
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
    modeled_packages = sorted(key for key, row in packages.items()
                              if row["estimateStatus"] == "MODELED_SYNTHETIC")
    unknown_packages = sorted(key for key, row in packages.items()
                              if row["estimateStatus"] == "UNKNOWN")
    modeled_fleet = sorted(key for key, row in fleet.items()
                           if row["estimateStatus"] == "MODELED_SYNTHETIC")
    unknown_fleet = sorted(key for key, row in fleet.items()
                           if row["estimateStatus"] == "UNKNOWN")
    if modeled_packages != sorted(package_totals) or modeled_fleet != sorted(fleet_totals):
        raise ValueError("constructionEnergy modeled rows do not match assumption coverage")
    for ident, total in package_totals.items():
        _close(packages[ident]["electricEnergy_kWh"], total,
               f"constructionEnergy.workPackages.{ident}.electricEnergy_kWh")
    for ident, total in fleet_totals.items():
        _close(fleet[ident]["electricEnergy_kWh"], total,
               f"constructionEnergy.fleet.{ident}.electricEnergy_kWh")
    subtotal = _number(data["modeledOnlySubtotal_kWh"],
                       "constructionEnergy.modeledOnlySubtotal_kWh")
    _close(subtotal, _sum(package_totals.values(), "package modeled subtotal"),
           "constructionEnergy.modeledOnlySubtotal_kWh")
    _close(subtotal, _sum(fleet_totals.values(), "fleet modeled subtotal"),
           "constructionEnergy.modeledOnlySubtotal_kWh")
    expected_lists = {
        "modeledWorkPackageIds": modeled_packages,
        "unknownWorkPackageIds": unknown_packages,
        "modeledFleetIds": modeled_fleet,
        "unknownFleetIds": unknown_fleet,
    }
    for field, expected in expected_lists.items():
        kind = "workPackage" if "WorkPackage" in field else "fleet"
        values = [_identifier(item, f"constructionEnergy.{field}[{index}]", kind)
                  for index, item in enumerate(_list(data[field],
                                                     f"constructionEnergy.{field}"))]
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


def _multilevel_inputs(value):
    data = _object(value, MULTILEVEL_INPUT_FIELDS, "quantityInputs.multilevel")
    count = _bounded_integer(data["levelCount"], "quantityInputs.multilevel.levelCount")

    shaft = _object(data["liftShaft"], LIFT_SHAFT_INPUT_FIELDS,
                    "quantityInputs.multilevel.liftShaft")
    shaft_values = {
        key: _number(shaft[key], f"quantityInputs.multilevel.liftShaft.{key}", positive=True)
        for key in ("internalLength_m", "internalWidth_m", "wallThickness_m")
    }
    _provenance(shaft["provenance"], "quantityInputs.multilevel.liftShaft.provenance")

    stair = _object(data["egressStair"], EGRESS_STAIR_INPUT_FIELDS,
                    "quantityInputs.multilevel.egressStair")
    stair_values = {
        key: _number(stair[key], f"quantityInputs.multilevel.egressStair.{key}", positive=True)
        for key in ("clearWidth_m", "horizontalRunPerFlight_m", "waistThickness_m",
                    "landingArea_m2", "landingThickness_m")
    }
    _provenance(stair["provenance"], "quantityInputs.multilevel.egressStair.provenance")

    transport = _object(data["verticalTransport"], VERTICAL_TRANSPORT_INPUT_FIELDS,
                        "quantityInputs.multilevel.verticalTransport")
    raw_energy = transport["electricEnergyPerLevel_kWh"]
    transport_energy = (
        None if raw_energy is None
        else _number(raw_energy, "quantityInputs.multilevel.verticalTransport."
                     "electricEnergyPerLevel_kWh", positive=True)
    )
    _text(transport["basis"], "quantityInputs.multilevel.verticalTransport.basis")
    _provenance(transport["provenance"],
                "quantityInputs.multilevel.verticalTransport.provenance")
    _provenance(data["provenance"], "quantityInputs.multilevel.provenance")
    return {
        "count": count,
        "shaft": shaft_values,
        "stair": stair_values,
        "transport_energy": transport_energy,
        "transport_basis": transport["basis"],
        "transport_provenance": transport["provenance"],
        "provenance": data["provenance"],
    }


def _quantities(inputs_document, quantities_document):
    _object(quantities_document, {"geometry", "concrete", "earthworks", "waterproofing",
                                  "multilevel"}, "quantities")
    inputs = _object(inputs_document, {"geometry", "soilModel", "wasteModel", "multilevel"},
                     "quantityInputs")
    geometry = _object(inputs["geometry"], GEOMETRY_INPUT_FIELDS, "quantityInputs.geometry")
    positive = (
        "internalLength_m", "internalWidth_m", "internalHeight_m", "wallThickness_m",
        "floorThickness_m", "roofThickness_m",
    )
    g = {key: _number(geometry[key], f"quantityInputs.geometry.{key}",
                      positive=key in positive)
         for key in GEOMETRY_INPUT_FIELDS - {"provenance"}}
    _provenance(geometry["provenance"], "quantityInputs.geometry.provenance")
    soil = _object(inputs["soilModel"],
                   {"looseBulkingFactor", "compactedToInSituRatio", "provenance"},
                   "quantityInputs.soilModel")
    loose = _number(soil["looseBulkingFactor"],
                    "quantityInputs.soilModel.looseBulkingFactor", positive=True)
    ratio = _number(soil["compactedToInSituRatio"],
                    "quantityInputs.soilModel.compactedToInSituRatio", positive=True)
    _provenance(soil["provenance"], "quantityInputs.soilModel.provenance")
    waste = _object(inputs["wasteModel"],
                    {"concreteWasteFraction", "waterproofingWasteFraction", "provenance"},
                    "quantityInputs.wasteModel")
    concrete_waste = _number(waste["concreteWasteFraction"],
                             "quantityInputs.wasteModel.concreteWasteFraction")
    waterproof_waste = _number(waste["waterproofingWasteFraction"],
                               "quantityInputs.wasteModel.waterproofingWasteFraction")
    _provenance(waste["provenance"], "quantityInputs.wasteModel.provenance")
    multilevel = _multilevel_inputs(inputs["multilevel"])
    count = multilevel["count"]
    shaft = multilevel["shaft"]
    stair = multilevel["stair"]

    external_length = _sum((g["internalLength_m"], 2 * g["wallThickness_m"]),
                           "external length")
    external_width = _sum((g["internalWidth_m"], 2 * g["wallThickness_m"]),
                          "external width")
    external_footprint = external_length * external_width
    level_module_height = _sum((g["floorThickness_m"], g["internalHeight_m"]),
                               "level module height")
    stacked_height = _sum([level_module_height] * count, "stacked level height")
    total_height = _sum((stacked_height, g["roofThickness_m"]), "total structure height")

    floor_volume = external_footprint * g["floorThickness_m"]
    roof_volume = external_footprint * g["roofThickness_m"]
    external_shell = external_footprint * g["internalHeight_m"]
    clear_internal = (g["internalLength_m"] * g["internalWidth_m"]
                      * g["internalHeight_m"])
    wall_shell = external_shell - clear_internal
    if wall_shell <= 0:
        raise ValueError("quantity inputs produce a non-positive wall shell")

    shaft_external_length = _sum((shaft["internalLength_m"], 2 * shaft["wallThickness_m"]),
                                 "shaft external length")
    shaft_external_width = _sum((shaft["internalWidth_m"], 2 * shaft["wallThickness_m"]),
                                "shaft external width")
    shaft_external_footprint = shaft_external_length * shaft_external_width
    shaft_internal_footprint = shaft["internalLength_m"] * shaft["internalWidth_m"]
    shaft_cross_section = shaft_external_footprint - shaft_internal_footprint
    if shaft_cross_section <= 0:
        raise ValueError("quantity inputs produce a non-positive lift-shaft wall area")
    if (shaft_external_length > g["internalLength_m"]
            or shaft_external_width > g["internalWidth_m"]):
        raise ValueError("lift shaft must fit inside the enclosure internal footprint")
    shaft_wall_per_level = shaft_cross_section * level_module_height

    flight_plan_area = stair["clearWidth_m"] * stair["horizontalRunPerFlight_m"]
    flight_per_level = flight_plan_area * stair["waistThickness_m"]
    landing_per_level = stair["landingArea_m2"] * stair["landingThickness_m"]
    if (stair["horizontalRunPerFlight_m"] > g["internalLength_m"]
            or stair["clearWidth_m"] > g["internalWidth_m"]):
        raise ValueError("egress stair must fit inside the enclosure internal envelope")

    floor_total = _sum([floor_volume] * count, "stacked floor slabs")
    wall_total = _sum([wall_shell] * count, "stacked wall shells")
    shaft_total = _sum([shaft_wall_per_level] * count, "stacked lift-shaft walls")
    flight_total = _sum([flight_per_level] * count, "stacked egress stair flights")
    landing_total = _sum([landing_per_level] * count, "stacked egress stair landings")
    circulation_total = _sum((shaft_total, flight_total, landing_total),
                             "circulation concrete")
    gross_concrete = _sum((floor_total, roof_volume, wall_total, circulation_total),
                          "gross concrete")
    concrete_adjusted = gross_concrete * (1 + concrete_waste)

    levels = []
    for level_index in range(1, count + 1):
        level_roof = roof_volume if level_index == count else 0.0
        level_concrete = _sum(
            (floor_volume, wall_shell, shaft_wall_per_level, flight_per_level,
             landing_per_level, level_roof),
            f"level {level_index} concrete",
        )
        levels.append({
            "levelIndex": level_index,
            "floorSlabVolume_m3": floor_volume,
            "wallShellVolume_m3": wall_shell,
            "liftShaftWallVolume_m3": shaft_wall_per_level,
            "egressStairFlightVolume_m3": flight_per_level,
            "egressStairLandingVolume_m3": landing_per_level,
            "roofVolume_m3": level_roof,
            "levelConcreteVolume_m3": level_concrete,
        })

    excavation_length = _sum((external_length, 2 * g["workingSpace_m"]),
                             "excavation length")
    excavation_width = _sum((external_width, 2 * g["workingSpace_m"]),
                            "excavation width")
    excavation_depth = _sum((g["drainageLayer_m"], total_height, g["roofCover_m"]),
                            "excavation depth")
    excavation_footprint = excavation_length * excavation_width
    excavation_volume = excavation_footprint * excavation_depth
    drainage = excavation_footprint * g["drainageLayer_m"]
    displacement = external_footprint * total_height
    backfill = excavation_volume - displacement - drainage
    if backfill < 0:
        raise ValueError("quantity inputs produce a negative nominal backfill")
    loose_spoil = excavation_volume * loose
    required = backfill / ratio
    excess = excavation_volume - required
    vertical_sides = (2 * _sum((external_length, external_width), "external perimeter")
                      * total_height)
    waterproof_net = _sum((external_footprint, vertical_sides), "net waterproofing")
    waterproof_adjusted = waterproof_net * (1 + waterproof_waste)

    expected = {
        "geometry": {
            "externalLength_m": external_length,
            "externalWidth_m": external_width,
            "totalStructureHeight_m": total_height,
            "externalFootprint_m2": external_footprint,
            "excavationLength_m": excavation_length,
            "excavationWidth_m": excavation_width,
            "excavationDepth_m": excavation_depth,
            "excavationFootprint_m2": excavation_footprint,
            "excavationVolume_m3": excavation_volume,
            "enclosureDisplacement_m3": displacement,
        },
        "concrete": {
            "floorVolume_m3": floor_total,
            "roofVolume_m3": roof_volume,
            "wallShellVolume_m3": wall_total,
            "liftShaftWallVolume_m3": shaft_total,
            "egressStairFlightVolume_m3": flight_total,
            "egressStairLandingVolume_m3": landing_total,
            "circulationConcreteVolume_m3": circulation_total,
            "grossVolume_m3": gross_concrete,
            "theoreticalAdjustedVolume_m3": concrete_adjusted,
        },
        "earthworks": {
            "drainageLayerGrossVolume_m3": drainage,
            "nominalCompactedBackfillVolume_m3": backfill,
            "looseExcavatedSpoilVolume_m3": loose_spoil,
            "inSituEquivalentRequiredForBackfill_m3": required,
            "excessInSituVolume_m3": excess,
            "excessLooseHaulOffVolume_m3": max(0, excess) * loose,
            "mathematicalInSituDeficitVolume_m3": max(0, -excess),
        },
        "waterproofing": {
            "netArea_m2": waterproof_net,
            "wasteAdjustedArea_m2": waterproof_adjusted,
        },
        "multilevel": {
            "levelCount": count,
            "levelModuleHeight_m": level_module_height,
            "totalStructureHeight_m": total_height,
            "levels": levels,
            "liftShaft": {
                "internalLength_m": shaft["internalLength_m"],
                "internalWidth_m": shaft["internalWidth_m"],
                "wallThickness_m": shaft["wallThickness_m"],
                "externalLength_m": shaft_external_length,
                "externalWidth_m": shaft_external_width,
                "wallCrossSectionArea_m2": shaft_cross_section,
                "servedLevelCount": count,
                "wallVolume_m3": shaft_total,
            },
            "egressStair": {
                "flightCount": count,
                "clearWidth_m": stair["clearWidth_m"],
                "horizontalRunPerFlight_m": stair["horizontalRunPerFlight_m"],
                "waistThickness_m": stair["waistThickness_m"],
                "flightPlanArea_m2": flight_plan_area,
                "flightVolume_m3": flight_total,
                "landingCount": count,
                "landingArea_m2": stair["landingArea_m2"],
                "landingThickness_m": stair["landingThickness_m"],
                "landingVolume_m3": landing_total,
            },
            "totals": {
                "floorSlabVolume_m3": floor_total,
                "wallShellVolume_m3": wall_total,
                "roofVolume_m3": roof_volume,
                "liftShaftWallVolume_m3": shaft_total,
                "egressStairFlightVolume_m3": flight_total,
                "egressStairLandingVolume_m3": landing_total,
                "circulationConcreteVolume_m3": circulation_total,
                "grossConcreteVolume_m3": gross_concrete,
            },
        },
    }

    sections = (
        ("geometry", GEOMETRY_QUANTITY_FIELDS, expected["geometry"]),
        ("concrete", CONCRETE_QUANTITY_FIELDS, expected["concrete"]),
        ("earthworks", EARTHWORKS_QUANTITY_FIELDS, expected["earthworks"]),
        ("waterproofing", WATERPROOFING_QUANTITY_FIELDS, expected["waterproofing"]),
    )
    result = {}
    for section, fields, values in sections:
        path = f"quantities.{section}"
        actual = _object(quantities_document[section], fields, path)
        for key, value in values.items():
            if not math.isfinite(value):
                raise ValueError(f"recomputed {path}.{key} is non-finite")
            _close(_number(actual[key], f"{path}.{key}", signed=True), value,
                   f"{path}.{key}")
        if "convention" in fields:
            _text(actual["convention"], f"{path}.convention")
        result[section] = dict(values)
        if "convention" in fields:
            result[section]["convention"] = actual["convention"]
    _boolean(quantities_document["concrete"]["orderQuantity"],
             "quantities.concrete.orderQuantity", False)
    _boolean(quantities_document["earthworks"]["borrowOrHaulDecisionMade"],
             "quantities.earthworks.borrowOrHaulDecisionMade", False)
    result["concrete"]["orderQuantity"] = False
    result["earthworks"]["borrowOrHaulDecisionMade"] = False

    multilevel_path = "quantities.multilevel"
    actual_multilevel = _object(quantities_document["multilevel"],
                                MULTILEVEL_QUANTITY_FIELDS, multilevel_path)
    _bounded_integer(actual_multilevel["levelCount"], f"{multilevel_path}.levelCount")
    if actual_multilevel["levelCount"] != count:
        raise ValueError("quantities.multilevel.levelCount does not match quantity inputs")
    for key in ("levelModuleHeight_m", "totalStructureHeight_m"):
        _close(_number(actual_multilevel[key], f"{multilevel_path}.{key}", positive=True),
               expected["multilevel"][key], f"{multilevel_path}.{key}")
    _close(_number(actual_multilevel["totalStructureHeight_m"],
                   f"{multilevel_path}.totalStructureHeight_m", positive=True),
           expected["geometry"]["totalStructureHeight_m"],
           f"{multilevel_path}.totalStructureHeight_m")

    actual_levels = _list(actual_multilevel["levels"], f"{multilevel_path}.levels",
                          MAX_LEVELS)
    if len(actual_levels) != count:
        raise ValueError("quantities.multilevel.levels must match levelCount")
    component_totals = {
        "floorSlabVolume_m3": [], "wallShellVolume_m3": [], "roofVolume_m3": [],
        "liftShaftWallVolume_m3": [], "egressStairFlightVolume_m3": [],
        "egressStairLandingVolume_m3": [], "levelConcreteVolume_m3": [],
    }
    for index, (row, expected_level) in enumerate(zip(actual_levels, levels)):
        path = f"{multilevel_path}.levels[{index}]"
        item = _object(row, LEVEL_QUANTITY_FIELDS, path)
        if _bounded_integer(item["levelIndex"], f"{path}.levelIndex", 1, MAX_LEVELS) != index + 1:
            raise ValueError(f"{path}.levelIndex must be sequential from 1")
        for key in LEVEL_QUANTITY_FIELDS - {"levelIndex"}:
            _close(_number(item[key], f"{path}.{key}", signed=True),
                   expected_level[key], f"{path}.{key}")
            component_totals[key].append(expected_level[key])
    for key, values in component_totals.items():
        if key == "levelConcreteVolume_m3":
            _close(_sum(values, "level concrete total"),
                   expected["multilevel"]["totals"]["grossConcreteVolume_m3"],
                   "level concrete total")
        else:
            _close(_sum(values, f"level {key} total"),
                   expected["multilevel"]["totals"][key], f"level {key} total")

    actual_shaft = _object(actual_multilevel["liftShaft"], LIFT_SHAFT_QUANTITY_FIELDS,
                           f"{multilevel_path}.liftShaft")
    for key, value in expected["multilevel"]["liftShaft"].items():
        if key in {"servedLevelCount"}:
            if _bounded_integer(actual_shaft[key],
                                f"{multilevel_path}.liftShaft.{key}") != value:
                raise ValueError(f"{multilevel_path}.liftShaft.{key} does not match levelCount")
        else:
            _close(_number(actual_shaft[key], f"{multilevel_path}.liftShaft.{key}",
                           positive=key not in {"wallVolume_m3"}, signed=True),
                   value, f"{multilevel_path}.liftShaft.{key}")

    actual_stair = _object(actual_multilevel["egressStair"], EGRESS_STAIR_QUANTITY_FIELDS,
                           f"{multilevel_path}.egressStair")
    for key, value in expected["multilevel"]["egressStair"].items():
        if key in {"flightCount", "landingCount"}:
            if _bounded_integer(actual_stair[key],
                                f"{multilevel_path}.egressStair.{key}") != value:
                raise ValueError(f"{multilevel_path}.egressStair.{key} does not match levelCount")
        else:
            _close(_number(actual_stair[key], f"{multilevel_path}.egressStair.{key}",
                           positive=key not in {"flightVolume_m3", "landingVolume_m3"},
                           signed=True),
                   value, f"{multilevel_path}.egressStair.{key}")

    actual_totals = _object(actual_multilevel["totals"], MULTILEVEL_TOTALS_FIELDS,
                            f"{multilevel_path}.totals")
    for key, value in expected["multilevel"]["totals"].items():
        _close(_number(actual_totals[key], f"{multilevel_path}.totals.{key}", signed=True),
               value, f"{multilevel_path}.totals.{key}")
    for key in ("floorVolume_m3", "wallShellVolume_m3", "roofVolume_m3",
                "liftShaftWallVolume_m3", "egressStairFlightVolume_m3",
                "egressStairLandingVolume_m3", "circulationConcreteVolume_m3",
                "grossVolume_m3"):
        totals_key = {
            "floorVolume_m3": "floorSlabVolume_m3",
            "wallShellVolume_m3": "wallShellVolume_m3",
            "roofVolume_m3": "roofVolume_m3",
            "liftShaftWallVolume_m3": "liftShaftWallVolume_m3",
            "egressStairFlightVolume_m3": "egressStairFlightVolume_m3",
            "egressStairLandingVolume_m3": "egressStairLandingVolume_m3",
            "circulationConcreteVolume_m3": "circulationConcreteVolume_m3",
            "grossVolume_m3": "grossConcreteVolume_m3",
        }[key]
        _close(_number(actual_totals[totals_key], f"{multilevel_path}.totals.{totals_key}",
                       signed=True),
               expected["concrete"][key], f"quantities.concrete.{key}")

    result["multilevel"] = {
        "levelCount": count,
        "levelModuleHeight_m": level_module_height,
        "totalStructureHeight_m": total_height,
        "levels": levels,
        "liftShaft": expected["multilevel"]["liftShaft"],
        "egressStair": expected["multilevel"]["egressStair"],
        "totals": expected["multilevel"]["totals"],
    }
    return result, multilevel


def _vertical_transport_energy(document, multilevel):
    data = _object(document, VERTICAL_TRANSPORT_ENERGY_FIELDS, "verticalTransportEnergy")
    _constant(data, "energyScope", "VERTICAL_TRANSPORT_ONLY", "verticalTransportEnergy")
    _constant(data, "energyUnit", "kWh", "verticalTransportEnergy")
    if _bounded_integer(data["liftServedLevels"],
                        "verticalTransportEnergy.liftServedLevels") != multilevel["count"]:
        raise ValueError("verticalTransportEnergy.liftServedLevels does not match levelCount")
    _boolean(data["includedInConstructionEnergySubtotal"],
             "verticalTransportEnergy.includedInConstructionEnergySubtotal", False)
    status = data["estimateStatus"]
    if status not in {"MODELED_SYNTHETIC", "UNKNOWN"}:
        raise ValueError("verticalTransportEnergy.estimateStatus is unsupported")
    per_level = data["modeledElectricEnergyPerLevel_kWh"]
    total = data["modeledOnlyTotal_kWh"]
    if status == "UNKNOWN":
        if per_level is not None or total is not None:
            raise ValueError("verticalTransportEnergy unknown energy must be null, not zero")
        expected_per_level = None
    else:
        expected_per_level = _number(
            per_level, "verticalTransportEnergy.modeledElectricEnergyPerLevel_kWh",
            positive=True,
        )
        expected_total = _number(total, "verticalTransportEnergy.modeledOnlyTotal_kWh",
                                 positive=True)
        _close(expected_total, expected_per_level * multilevel["count"],
               "verticalTransportEnergy.modeledOnlyTotal_kWh")
        if multilevel["transport_energy"] is None:
            raise ValueError("modeled vertical transport requires a modeled per-level input")
    if multilevel["transport_energy"] is None:
        if status != "UNKNOWN":
            raise ValueError("null per-level input requires UNKNOWN vertical transport")
    elif status != "MODELED_SYNTHETIC" or not math.isclose(
            multilevel["transport_energy"], expected_per_level,
            rel_tol=REL_TOLERANCE, abs_tol=ABS_TOLERANCE):
        raise ValueError("vertical transport energy does not match quantity inputs")
    if data["basis"] != multilevel["transport_basis"]:
        raise ValueError("verticalTransportEnergy.basis does not match quantity inputs")
    _provenance(data["provenance"], "verticalTransportEnergy.provenance")
    if data["provenance"] != multilevel["transport_provenance"]:
        raise ValueError("verticalTransportEnergy.provenance does not match quantity inputs")
    notice = _text(data["notice"], "verticalTransportEnergy.notice")
    if not all(text in notice for text in ("unknown", "not zero",
                                            "excluded from the constructionEnergy")):
        raise ValueError("verticalTransportEnergy.notice must retain unknown and exclusion boundaries")
    return {
        "energy_scope": "VERTICAL_TRANSPORT_ONLY",
        "energy_unit": "kWh",
        "lift_served_levels": multilevel["count"],
        "modeled_electric_energy_per_level_kwh": expected_per_level,
        "modeled_only_total_kwh": total,
        "estimate_status": status,
        "included_in_construction_energy_subtotal": False,
        "basis": data["basis"],
        "notice": notice,
    }


def _validate(document, source):
    data = _object(document, TOP_FIELDS, "input")
    constants = {
        "schemaVersion": "1.0.0",
        "exportId": "BUNKER-01-CONSTRUCTION-RESOURCES-MULTILEVEL",
        "exportType": "SYNTHETIC_MULTILEVEL_CONSTRUCTION_RESOURCE_EXPORT",
        "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED",
        "resourceScope": "ONE_TIME_CONSTRUCTION_ONLY",
        "unitSystem": "SI",
        "sourceRevisionMethod": SOURCE_REVISION_METHOD,
        "readinessStatus": "BLOCKED_UNRESOLVED_HUMAN_GATES",
    }
    for key, expected in constants.items():
        _constant(data, key, expected)
    for key in ("constructionAuthorized", "physicalValidationPerformed",
                "habitatDailyOperatingDemandIncluded", "habitable"):
        _boolean(data[key], key, False)
    _boolean(data["nonHabitable"], "nonHabitable", True)
    _boolean(data["constructionBlocked"], "constructionBlocked", True)
    notice = _text(data["notice"], "notice")
    if not all(text in notice for text in ("multi-level", "not zero", "non-habitable",
                                           "daily operating demand",
                                           "Construction remains blocked")):
        raise ValueError("notice must retain multi-level, unknown, non-habitable, "
                         "operating-demand and blocking boundaries")
    level_count = _bounded_integer(data["levelCount"], "levelCount")
    gates = [_identifier(item, f"unresolvedGateIds[{index}]", "gate")
             for index, item in enumerate(_list(data["unresolvedGateIds"],
                                                "unresolvedGateIds", 1000))]
    if not gates or gates != sorted(set(gates)):
        raise ValueError("unresolvedGateIds must be nonempty, unique and sorted")
    plan_revision = _text(data["planRevision"], "planRevision", 71)
    if not REVISION_PATTERN.fullmatch(plan_revision):
        raise ValueError("planRevision must be a SHA-256 content fingerprint")
    _provenance(data["provenance"], "provenance")
    energy = _energy(data["constructionEnergy"])
    sources = _sources(data["sources"], "sources", SOURCE_IDENTITIES + (DECLARATION_IDENTITY,))
    if sources[:3] != data["constructionEnergy"]["sources"]:
        raise ValueError("sources must begin with exactly the constructionEnergy sources")
    if plan_revision != sources[0]["revision"]:
        raise ValueError("planRevision does not match the parsed-plan source revision")
    if data["provenance"] != data["constructionEnergy"]["provenance"]:
        raise ValueError("provenance must match constructionEnergy.provenance")
    pinned = source["expected_sha256_verified"]
    revision_verification = {
        "status": "label_only" if pinned else "not_performed",
        "revision_fields_are_producer_labels": True,
        "verified_binding": "full_file_sha256" if pinned else None,
        "pinned_sha256": source["sha256"] if pinned else None,
        "plan_revision": plan_revision,
        "source_revisions": [
            {"source_id": item["sourceId"], "revision": item["revision"]}
            for item in sources
        ],
        "note": (
            "Revision fields are producer-declared labels and are not recomputed; the "
            "verified binding is the full-file SHA-256 pin."
            if pinned else
            "No full-file SHA-256 pin was supplied, so revision verification was not "
            "performed and revision fields remain producer-declared labels."
        ),
    }
    quantities, multilevel = _quantities(data["quantityInputs"], data["quantities"])
    if level_count != multilevel["count"]:
        raise ValueError("levelCount does not match quantityInputs.multilevel.levelCount")
    transport = _vertical_transport_energy(data["verticalTransportEnergy"], multilevel)
    return {
        "schema": REPORT_SCHEMA,
        "data_kind": "synthetic",
        "report_type": "offline_multilevel_construction_resource_comparison",
        "source": source,
        "resource_scope": "ONE_TIME_CONSTRUCTION_ONLY",
        "construction_scope": {
            "level_count": level_count,
            "habitable": False,
            "non_habitable": True,
            "construction_blocked": True,
            "construction_authorized": False,
            "physical_validation_performed": False,
            "habitat_daily_operating_demand_included": False,
            "readiness_status": "BLOCKED_UNRESOLVED_HUMAN_GATES",
            "unresolved_gate_ids": gates,
            "unresolved_gate_count": len(gates),
            "gates_resolved": False,
        },
        "plan_revision": plan_revision,
        "revision_verification": revision_verification,
        "quantities": quantities,
        "construction_energy": energy,
        "vertical_transport_energy": transport,
        "comparison": {
            "quantity_arithmetic_recomputed": True,
            "level_totals_reconciled": True,
            "vertical_transport_recomputed": True,
            "revision_fingerprints_recomputed": False,
            "unknown_energy_is_not_zero": True,
            "habitat_scenario_emitted": False,
            "recurring_operating_demand_added": False,
            "occupancy_authorized": False,
            "multilevel_quantities_converted_to_operating_demand": False,
        },
        "limitations": [
            "One-time synthetic multi-level stocks only; no recurring habitat operating "
            "flow is inferred from floors, walls, circulation or lift energy.",
            "Unknown energy is null coverage, not zero; the modeled subtotal is not total "
            "project energy.",
            "The vertical-transport allowance is separate from the constructionEnergy "
            "package/fleet subtotal and is not habitat operating demand.",
            "Levels are a synthetic stacked-envelope arithmetic declaration, not an "
            "architectural, structural, egress, fire or life-support design.",
            "Unresolved human gates are listed and never resolved by this comparison.",
            "Construction remains synthetic, blocked, nonhabitable and unapproved; this "
            "is not an occupancy or habitat scenario.",
            "Revision fields are producer labels and are not recomputed; only an "
            "explicitly supplied full-file SHA-256 pin binds the input bytes.",
            "SHA-256 supports byte pinning, not authenticity, engineering review or "
            "physical validation.",
        ],
    }


def compare_multilevel_construction(path, expected_sha256=None):
    """Read one explicit regular local path and return a deterministic report."""
    if expected_sha256 is not None and (
        not isinstance(expected_sha256, str)
        or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256)
    ):
        raise ValueError("expected SHA-256 must contain exactly 64 hexadecimal characters")
    raw = _read_source(path)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and not hmac.compare_digest(digest,
                                                              expected_sha256.lower()):
        raise ValueError(f"source SHA-256 mismatch: computed {digest}")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                              parse_constant=_invalid_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc
    if not isinstance(document, dict):
        raise ValueError("input must be a JSON object")
    source = {
        "path": str(path),
        "bytes": len(raw),
        "sha256": digest,
        "expected_sha256_verified": expected_sha256 is not None,
        "export_id": document.get("exportId"),
        "project_id": document.get("projectId"),
        "status": document.get("status"),
        "import_mode": "offline_explicit_path_no_network",
    }
    return _validate(document, source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Explicit path to multi-level construction-resources JSON")
    parser.add_argument("--expect-sha256",
                        help="Require source bytes to match this SHA-256 hex digest")
    args = parser.parse_args(argv)
    try:
        report = compare_multilevel_construction(args.input,
                                                 expected_sha256=args.expect_sha256)
        output = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(output, end="")


if __name__ == "__main__":
    main()
