"""Offline validation and aggregate comparison of a construction component manifest."""

import argparse
import hashlib
import hmac
import json
import math
from pathlib import Path
import re


REPORT_SCHEMA = "synthetic-habitat-component-manifest-comparison/1"
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_COMPONENTS = 100_000
SOURCE_REVISION_METHOD = (
    "SHA-256 over UTF-8 canonical JSON (sorted keys, compact separators) of parsed source content; "
    "an integrity fingerprint, not a release or review status"
)
SOURCE_ROLES = {
    "BUNKER-01-SYNTHETIC-PLAN": ("examples/bunker/synthetic-bunker01.json", "ENERGY_ASSUMPTIONS"),
    "BUNKER-01-WORK-BREAKDOWN": ("projects/bunker01/construction/work-breakdown.csv", "WORK_PACKAGE_REGISTER"),
    "BUNKER-01-FLEET-REGISTER": ("projects/bunker01/construction/fleet-register.csv", "FLEET_REGISTER"),
}
TOP_FIELDS = {
    "schemaVersion", "exportId", "exportType", "projectId", "status", "sourceId",
    "constructionAuthorized", "physicalValidationPerformed",
    "habitatDailyOperatingDemandIncluded", "sparesStudyInput", "provenance",
    "sourceRevisionMethod", "sources", "components", "unknownEnergyIds", "counts", "notice",
}
PROVENANCE_FIELDS = {"aiAuthored", "ownerSupplied", "physicalValidationPerformed",
                     "siteSupplied", "sourceType", "statement"}
COUNT_FIELDS = {"components", "workPackages", "fleetEntries", "unknownEnergy"}
COMPONENT_FIELDS = {"componentId", "kind", "name", "revision", "electricEnergy_kWh",
                    "energyUnknown", "provenance"}
ID_PATTERN = re.compile(r"(?:BW|BF)-[0-9]{3}\Z")
REVISION_PATTERN = re.compile(r"r[0-9]+\Z")
SOURCE_REVISION_PATTERN = re.compile(r"sha256:[0-9a-f]{64}\Z")
MAX_VALUE = 1_000_000_000_000


def _object(value, fields, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be an object")
    unknown = sorted(set(value) - fields)
    missing = sorted(fields - set(value))
    if unknown:
        raise ValueError(f"{path} has unknown fields: {', '.join(unknown)}")
    if missing:
        raise ValueError(f"{path} is missing fields: {', '.join(missing)}")
    return value


def _number(value, path, *, strict_low=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{path} must be a finite JSON number")
    if not 0 <= value <= MAX_VALUE or (strict_low and value <= 0):
        raise ValueError(f"{path} must be a {'positive' if strict_low else 'nonnegative'} number")
    return float(value)


def _boolean(value, path):
    if type(value) is not bool:
        raise ValueError(f"{path} must be a JSON boolean")
    return value


def _text(value, path, limit=4096):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit or not value.isprintable():
        raise ValueError(f"{path} must be a printable string of at most {limit} characters")
    return value


def _list(value, path, limit):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"{path} must be an array with at most {limit} entries")
    return value


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _load_json(path):
    with Path(path).open("rb") as source:
        raw = source.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"input exceeds the {MAX_INPUT_BYTES}-byte limit")
    if not raw:
        raise ValueError("input is empty")
    digest = hashlib.sha256(raw).hexdigest()
    try:
        document = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_invalid_constant,
        )
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc
    return document, raw, digest


def _provenance(value, path):
    row = _object(value, PROVENANCE_FIELDS, path)
    for field in ("aiAuthored", "ownerSupplied", "physicalValidationPerformed", "siteSupplied"):
        _boolean(row[field], f"{path}.{field}")
    _text(row["sourceType"], f"{path}.sourceType", 64)
    _text(row["statement"], f"{path}.statement")
    return row


def _validate(document, source):
    data = _object(document, TOP_FIELDS, "input")
    constants = {
        "schemaVersion": "1.0.0",
        "exportId": "BUNKER-01-COMPONENT-MANIFEST",
        "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT",
        "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED",
        "sourceId": "BUNKER-01-SYNTHETIC-PLAN",
        "sourceRevisionMethod": SOURCE_REVISION_METHOD,
    }
    for key, expected in constants.items():
        if data[key] != expected:
            raise ValueError(f"{key} does not match the supported component-manifest export")
    for key in ("constructionAuthorized", "physicalValidationPerformed",
                "habitatDailyOperatingDemandIncluded"):
        if _boolean(data[key], key) is not False:
            raise ValueError(f"{key} must be false")
    if _boolean(data["sparesStudyInput"], "sparesStudyInput") is not True:
        raise ValueError("sparesStudyInput must be true")
    _provenance(data["provenance"], "provenance")
    notice = _text(data["notice"], "notice")
    if "not zero" not in notice or "no failure rates" not in notice:
        raise ValueError("notice must retain the unknown-energy and spares boundaries")

    sources = _list(data["sources"], "sources", 8)
    if len(sources) != 3:
        raise ValueError("sources must contain exactly three records")
    for index, row in enumerate(sources):
        path = f"sources[{index}]"
        record = _object(row, {"sourceId", "canonicalPath", "role", "revision"}, path)
        expected = SOURCE_ROLES.get(record["sourceId"])
        if expected is None or (record["canonicalPath"], record["role"]) != expected:
            raise ValueError(f"{path} does not match its stable source identity")
        revision = _text(record["revision"], f"{path}.revision")
        if not SOURCE_REVISION_PATTERN.fullmatch(revision):
            raise ValueError(f"{path}.revision must be a SHA-256 content fingerprint")

    components = _list(data["components"], "components", MAX_COMPONENTS)
    if not components:
        raise ValueError("components must not be empty")
    ids = set()
    unknown = set()
    packages = fleet = 0
    for index, row in enumerate(components):
        path = f"components[{index}]"
        item = _object(row, COMPONENT_FIELDS, path)
        kind = item["kind"]
        if kind not in {"work_package", "fleet_entry"}:
            raise ValueError(f"{path}.kind is unsupported")
        component_id = _text(item["componentId"], f"{path}.componentId", 32)
        if not ID_PATTERN.fullmatch(component_id):
            raise ValueError(f"{path}.componentId has an unsupported format")
        expected_prefix = "BW" if kind == "work_package" else "BF"
        if not component_id.startswith(expected_prefix):
            raise ValueError(f"{path}.componentId does not match its kind")
        if component_id in ids:
            raise ValueError(f"duplicate component ID: {component_id}")
        ids.add(component_id)
        _text(item["name"], f"{path}.name", 256)
        revision = _text(item["revision"], f"{path}.revision", 16)
        if not REVISION_PATTERN.fullmatch(revision):
            raise ValueError(f"{path}.revision must be a simple r<number> label")
        unknown_flag = _boolean(item["energyUnknown"], f"{path}.energyUnknown")
        if unknown_flag:
            if item["electricEnergy_kWh"] is not None:
                raise ValueError(f"{path} unknown energy must be null, not zero or a modeled value")
            unknown.add(component_id)
        else:
            _number(item["electricEnergy_kWh"], f"{path}.electricEnergy_kWh", strict_low=True)
        if kind == "work_package":
            packages += 1
        else:
            fleet += 1
        _provenance(item["provenance"], f"{path}.provenance")

    declared = _list(data["unknownEnergyIds"], "unknownEnergyIds", MAX_COMPONENTS)
    checked = []
    for index, item in enumerate(declared):
        value = _text(item, f"unknownEnergyIds[{index}]", 32)
        if not ID_PATTERN.fullmatch(value):
            raise ValueError(f"unknownEnergyIds[{index}] has an unsupported format")
        checked.append(value)
    if len(set(checked)) != len(checked) or checked != sorted(checked):
        raise ValueError("unknownEnergyIds must be unique and sorted")
    if checked != sorted(unknown):
        raise ValueError("unknownEnergyIds does not match component coverage")

    counts = _object(data["counts"], COUNT_FIELDS, "counts")
    expected_counts = {"components": len(components), "workPackages": packages,
                       "fleetEntries": fleet, "unknownEnergy": len(unknown)}
    for key, expected in expected_counts.items():
        if type(counts[key]) is not int or counts[key] != expected:
            raise ValueError(f"counts.{key} does not match the components")

    return {
        "schema": REPORT_SCHEMA,
        "data_kind": "synthetic",
        "report_type": "offline_component_manifest_comparison",
        "source": source,
        "counts": {key: counts[key] for key in sorted(counts)},
        "component_kinds": {"work_package": packages, "fleet_entry": fleet},
        "unknown_energy_ids": checked,
        "comparison": {
            "scenario_conversion": "not_emitted_for_component_manifests",
            "reason": (
                "The manifest supplies component identity and one-time construction energy only; "
                "it carries no failure rates, repair times or spares quantities, so it cannot seed "
                "a maintenance scenario."
            ),
            "spares_study_link": (
                "Maintenance fixtures declare their own invented failure schedules; this report "
                "only verifies the manifest bytes and coverage."
            ),
        },
        "limitations": [
            "Aggregate identity and coverage comparison only; this report is not a maintenance scenario or reserve calculation.",
            "SHA-256 provenance supports change pinning, not authenticity or a digital signature.",
            "Null energy means unknown, not zero; no occupancy, construction readiness or physical validation is implied.",
        ],
    }


def compare_manifest(path, *, expected_sha256=None):
    """Read one explicit local path and return a deterministic comparison report."""
    if expected_sha256 is not None and (
        not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256)
    ):
        raise ValueError("expected SHA-256 must contain exactly 64 hexadecimal characters")
    document, raw, digest = _load_json(path)
    if expected_sha256 is not None and not hmac.compare_digest(digest, expected_sha256.lower()):
        raise ValueError(f"source SHA-256 mismatch: computed {digest}")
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
    parser.add_argument("input", help="Explicit path to a component-manifest JSON (no sibling-path discovery)")
    parser.add_argument("--expect-sha256", help="Require the source bytes to match this SHA-256 hex digest")
    args = parser.parse_args(argv)
    try:
        report = compare_manifest(args.input, expected_sha256=args.expect_sha256)
        output = json.dumps(report, indent=2, allow_nan=False) + "\n"
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(output, end="")


if __name__ == "__main__":
    main()
