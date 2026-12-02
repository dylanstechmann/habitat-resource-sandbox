class_name WalkthroughDataLoader
extends Node
## Loads and indexes res://data/walkthrough-scene.json for the 3D walkthrough.

const DATA_PATH := "res://data/walkthrough-scene.json"
const EXPECTED_SCHEMA := "habitat-resource-sandbox/godot-walkthrough-data/1"
const OVERLAY_DATA_PATH := "res://data/settlement-006-overlay.json"
const EXPECTED_OVERLAY_SCHEMA := "habitat-resource-sandbox/godot-settlement-006-overlay/1"

var scene_data: Dictionary = {}
var sites_by_id: Dictionary = {}
var zones_by_id: Dictionary = {}
var load_error: String = ""
var is_loaded: bool = false

var overlay_data: Dictionary = {}
var overlay_sites_by_id: Dictionary = {}
var has_overlay: bool = false
var overlay_load_error: String = ""


func load_walkthrough_data(path: String = DATA_PATH) -> bool:
	is_loaded = false
	load_error = ""
	scene_data = {}
	sites_by_id = {}
	zones_by_id = {}

	if not FileAccess.file_exists(path):
		load_error = "Walkthrough JSON file missing: %s" % path
		push_error(load_error)
		return false

	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		load_error = "Failed to open walkthrough JSON: %s (err=%d)" % [path, FileAccess.get_open_error()]
		push_error(load_error)
		return false

	var raw_text := file.get_as_text()
	file.close()

	var parser := JSON.new()
	var err := parser.parse(raw_text)
	if err != OK:
		load_error = "Invalid JSON at line %d: %s" % [parser.get_error_line(), parser.get_error_message()]
		push_error(load_error)
		return false

	var parsed: Variant = parser.data
	if typeof(parsed) != TYPE_DICTIONARY:
		load_error = "Walkthrough JSON root must be a Dictionary"
		push_error(load_error)
		return false

	var root_dict: Dictionary = parsed
	if str(root_dict.get("schema", "")) != EXPECTED_SCHEMA:
		load_error = "Unexpected walkthrough schema: %s" % str(root_dict.get("schema", ""))
		push_error(load_error)
		return false

	if str(root_dict.get("sustainability", "")) != "not_assessed":
		load_error = "Walkthrough invariant failed: sustainability must remain 'not_assessed'"
		push_error(load_error)
		return false

	var raw_sites: Variant = root_dict.get("sites", [])
	var raw_zones: Variant = root_dict.get("zones", [])
	if typeof(raw_sites) != TYPE_ARRAY or (raw_sites as Array).is_empty():
		load_error = "Walkthrough JSON contains no sites"
		push_error(load_error)
		return false
	if typeof(raw_zones) != TYPE_ARRAY or (raw_zones as Array).is_empty():
		load_error = "Walkthrough JSON contains no zones"
		push_error(load_error)
		return false

	for site_entry in (raw_sites as Array):
		if typeof(site_entry) == TYPE_DICTIONARY:
			var site_dict: Dictionary = site_entry
			var sid := str(site_dict.get("site_id", ""))
			if not sid.is_empty():
				sites_by_id[sid] = site_dict

	for zone_entry in (raw_zones as Array):
		if typeof(zone_entry) == TYPE_DICTIONARY:
			var zone_dict: Dictionary = zone_entry
			var zid := str(zone_dict.get("zone_id", ""))
			if not zid.is_empty():
				zones_by_id[zid] = zone_dict

	scene_data = root_dict
	is_loaded = true
	return true


func get_sites() -> Array:
	return scene_data.get("sites", [])


func get_zones() -> Array:
	return scene_data.get("zones", [])


func get_resource_order() -> Array:
	return scene_data.get("resource_order", [])


func get_bunker_core() -> Dictionary:
	return scene_data.get("bunker_core", {})


func get_deferred_sites() -> Array:
	return scene_data.get("deferred_sites", [])


func get_gates() -> Dictionary:
	return scene_data.get("gates", {})


func get_services() -> Dictionary:
	return scene_data.get("services", {})


func get_provenance() -> Dictionary:
	return scene_data.get("provenance", {})


func get_site_by_id(site_id: String) -> Dictionary:
	return sites_by_id.get(site_id, {})


func get_zone_by_id(zone_id: String) -> Dictionary:
	return zones_by_id.get(zone_id, {})


func load_optional_overlay(path: String = OVERLAY_DATA_PATH) -> bool:
	has_overlay = false
	overlay_load_error = ""
	overlay_data = {}
	overlay_sites_by_id = {}

	if not FileAccess.file_exists(path):
		return false

	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		overlay_load_error = "Failed to open overlay JSON: %s (err=%d)" % [path, FileAccess.get_open_error()]
		return false

	var raw_text := file.get_as_text()
	file.close()

	var parser := JSON.new()
	var err := parser.parse(raw_text)
	if err != OK:
		overlay_load_error = "Invalid overlay JSON at line %d: %s" % [parser.get_error_line(), parser.get_error_message()]
		return false

	var parsed: Variant = parser.data
	if typeof(parsed) != TYPE_DICTIONARY:
		overlay_load_error = "Overlay JSON root must be a Dictionary"
		return false

	var root_dict: Dictionary = parsed
	if str(root_dict.get("schema", "")) != EXPECTED_OVERLAY_SCHEMA:
		overlay_load_error = "Unexpected overlay schema: %s" % str(root_dict.get("schema", ""))
		return false
	if str(root_dict.get("sustainability", "")) != "not_assessed":
		overlay_load_error = "Overlay invariant failed: sustainability must remain 'not_assessed'"
		return false
	if bool(root_dict.get("physical_flight_ready", true)) != false:
		overlay_load_error = "Overlay invariant failed: physical_flight_ready must remain false"
		return false
	if bool(root_dict.get("habitability_assessed", true)) != false:
		overlay_load_error = "Overlay invariant failed: habitability_assessed must remain false"
		return false

	var raw_sites: Variant = root_dict.get("sites", [])
	if typeof(raw_sites) == TYPE_ARRAY:
		for site_entry in (raw_sites as Array):
			if typeof(site_entry) == TYPE_DICTIONARY:
				var sdict: Dictionary = site_entry
				var sid := str(sdict.get("site_id", ""))
				if not sid.is_empty():
					overlay_sites_by_id[sid] = sdict

	overlay_data = root_dict
	has_overlay = true
	return true


func get_overlay_data() -> Dictionary:
	return overlay_data


func get_overlay_site_by_id(site_id: String) -> Dictionary:
	return overlay_sites_by_id.get(site_id, {})


func get_overlay_allocator() -> Dictionary:
	return overlay_data.get("allocator_v4", {})


func get_overlay_deep_space_trade() -> Dictionary:
	return overlay_data.get("deep_space_trade", {})


func get_overlay_bus_summary() -> Dictionary:
	return overlay_data.get("bus_closure_summary", {})
