class_name BunkerBuilder
extends Node3D
## Builds the non-metric 3-level cutaway bunker diorama, 10 radial zone bays,
## and site-dependent sky/lighting/status materials from walkthrough-scene.json.

const VISUAL_STATUS_COLORS := {
	"surplus": Color(0.18, 0.80, 0.45, 1.0),
	"deficit_or_limited": Color(0.95, 0.56, 0.16, 1.0),
	"evidence_only": Color(0.24, 0.68, 0.96, 1.0),
	"not_applicable": Color(0.42, 0.46, 0.52, 1.0),
}

const VISUAL_STATUS_LABELS := {
	"surplus": "SURPLUS",
	"deficit_or_limited": "DEFICIT / LIMITED",
	"evidence_only": "EVIDENCE ONLY",
	"not_applicable": "N/A AT SITE",
}

const SKY_THEMES := {
	"subsurface_earth": {
		"sky_top": Color(0.08, 0.11, 0.16, 1.0),
		"sky_horizon": Color(0.22, 0.25, 0.29, 1.0),
		"ground_bottom": Color(0.09, 0.07, 0.06, 1.0),
		"ground_horizon": Color(0.18, 0.14, 0.11, 1.0),
		"terrain_color": Color(0.19, 0.16, 0.14, 1.0),
		"sun_color": Color(1.0, 0.94, 0.86, 1.0),
		"sun_energy": 1.25,
		"ambient_color": Color(0.32, 0.35, 0.40, 1.0),
		"ambient_energy": 0.55,
		"fog_enabled": true,
		"fog_color": Color(0.16, 0.18, 0.22, 1.0),
		"fog_density": 0.0055,
	},
	"lunar_vacuum_regolith": {
		"sky_top": Color(0.01, 0.015, 0.03, 1.0),
		"sky_horizon": Color(0.05, 0.06, 0.09, 1.0),
		"ground_bottom": Color(0.14, 0.15, 0.17, 1.0),
		"ground_horizon": Color(0.26, 0.27, 0.30, 1.0),
		"terrain_color": Color(0.34, 0.35, 0.38, 1.0),
		"sun_color": Color(0.98, 0.99, 1.0, 1.0),
		"sun_energy": 1.65,
		"ambient_color": Color(0.22, 0.24, 0.28, 1.0),
		"ambient_energy": 0.35,
		"fog_enabled": false,
		"fog_color": Color(0.05, 0.06, 0.09, 1.0),
		"fog_density": 0.0,
	},
	"martian_thin_co2": {
		"sky_top": Color(0.28, 0.16, 0.11, 1.0),
		"sky_horizon": Color(0.68, 0.41, 0.25, 1.0),
		"ground_bottom": Color(0.28, 0.13, 0.08, 1.0),
		"ground_horizon": Color(0.55, 0.28, 0.16, 1.0),
		"terrain_color": Color(0.49, 0.24, 0.14, 1.0),
		"sun_color": Color(1.0, 0.85, 0.68, 1.0),
		"sun_energy": 1.30,
		"ambient_color": Color(0.46, 0.28, 0.20, 1.0),
		"ambient_energy": 0.55,
		"fog_enabled": true,
		"fog_color": Color(0.58, 0.34, 0.21, 1.0),
		"fog_density": 0.0085,
	},
	"subsea_umbilical": {
		"sky_top": Color(0.02, 0.11, 0.18, 1.0),
		"sky_horizon": Color(0.06, 0.28, 0.38, 1.0),
		"ground_bottom": Color(0.02, 0.08, 0.12, 1.0),
		"ground_horizon": Color(0.05, 0.20, 0.27, 1.0),
		"terrain_color": Color(0.08, 0.22, 0.28, 1.0),
		"sun_color": Color(0.62, 0.90, 1.0, 1.0),
		"sun_energy": 1.05,
		"ambient_color": Color(0.12, 0.34, 0.44, 1.0),
		"ambient_energy": 0.65,
		"fog_enabled": true,
		"fog_color": Color(0.05, 0.24, 0.34, 1.0),
		"fog_density": 0.011,
	},
	"orbital_microgravity": {
		"sky_top": Color(0.01, 0.02, 0.06, 1.0),
		"sky_horizon": Color(0.08, 0.22, 0.44, 1.0),
		"ground_bottom": Color(0.01, 0.03, 0.08, 1.0),
		"ground_horizon": Color(0.05, 0.16, 0.32, 1.0),
		"terrain_color": Color(0.07, 0.10, 0.17, 1.0),
		"sun_color": Color(0.95, 0.97, 1.0, 1.0),
		"sun_energy": 1.50,
		"ambient_color": Color(0.20, 0.30, 0.48, 1.0),
		"ambient_energy": 0.45,
		"fog_enabled": false,
		"fog_color": Color(0.04, 0.09, 0.18, 1.0),
		"fog_density": 0.0,
	},
	"satellite_tended": {
		"sky_top": Color(0.01, 0.01, 0.04, 1.0),
		"sky_horizon": Color(0.07, 0.09, 0.18, 1.0),
		"ground_bottom": Color(0.01, 0.01, 0.03, 1.0),
		"ground_horizon": Color(0.04, 0.06, 0.12, 1.0),
		"terrain_color": Color(0.08, 0.09, 0.14, 1.0),
		"sun_color": Color(1.0, 0.96, 0.88, 1.0),
		"sun_energy": 1.60,
		"ambient_color": Color(0.18, 0.22, 0.32, 1.0),
		"ambient_energy": 0.40,
		"fog_enabled": false,
		"fog_color": Color(0.03, 0.04, 0.08, 1.0),
		"fog_density": 0.0,
	},
	"high_altitude_sky": {
		"sky_top": Color(0.11, 0.30, 0.62, 1.0),
		"sky_horizon": Color(0.68, 0.80, 0.92, 1.0),
		"ground_bottom": Color(0.45, 0.54, 0.66, 1.0),
		"ground_horizon": Color(0.70, 0.78, 0.88, 1.0),
		"terrain_color": Color(0.32, 0.40, 0.50, 1.0),
		"sun_color": Color(1.0, 0.97, 0.90, 1.0),
		"sun_energy": 1.45,
		"ambient_color": Color(0.42, 0.52, 0.66, 1.0),
		"ambient_energy": 0.65,
		"fog_enabled": true,
		"fog_color": Color(0.64, 0.74, 0.86, 1.0),
		"fog_density": 0.0045,
	},
}

var _world_env_node: WorldEnvironment
var _sun_light: DirectionalLight3D
var _fill_light: DirectionalLight3D
var _env: Environment
var _sky_mat: ProceduralSkyMaterial
var _terrain_mat: StandardMaterial3D
var _selection_ring: MeshInstance3D
var _selection_mat: StandardMaterial3D
var _lift_car: MeshInstance3D
var _zone_visuals: Dictionary = {}
var _zone_positions: Dictionary = {}
var _pulse_time: float = 0.0


func build_diorama(
	scene_data: Dictionary,
	world_env: WorldEnvironment,
	sun_light: DirectionalLight3D,
	fill_light: DirectionalLight3D
) -> void:
	_world_env_node = world_env
	_sun_light = sun_light
	_fill_light = fill_light

	for child in get_children():
		child.queue_free()
	_zone_visuals.clear()
	_zone_positions.clear()

	_setup_environment()
	_build_ground_and_deck()
	_build_bunker_core(scene_data.get("bunker_core", {}))
	_build_zone_ring(scene_data.get("zones", []))
	_build_selection_ring()


func _process(delta: float) -> void:
	_pulse_time += delta
	if _selection_ring != null and _selection_ring.visible:
		var scale_pulse := 1.0 + 0.05 * sin(_pulse_time * 3.5)
		_selection_ring.scale = Vector3(scale_pulse, 1.0, scale_pulse)
	if _lift_car != null:
		_lift_car.position.y = 3.2 + 1.9 * sin(_pulse_time * 0.9)


func _setup_environment() -> void:
	_sky_mat = ProceduralSkyMaterial.new()
	var sky := Sky.new()
	sky.sky_material = _sky_mat

	_env = Environment.new()
	_env.background_mode = Environment.BG_SKY
	_env.sky = sky
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC

	if _world_env_node != null:
		_world_env_node.environment = _env
	if _sun_light != null:
		_sun_light.position = Vector3(16.0, 24.0, 14.0)
		_sun_light.rotation_degrees = Vector3(-48.0, 35.0, 0.0)
		_sun_light.shadow_enabled = false
	if _fill_light != null:
		_fill_light.position = Vector3(-16.0, 14.0, -14.0)
		_fill_light.rotation_degrees = Vector3(-28.0, -140.0, 0.0)
		_fill_light.shadow_enabled = false


func _make_material(
	albedo: Color,
	roughness: float = 0.65,
	metallic: float = 0.15,
	emission: Color = Color(0, 0, 0, 1),
	emission_energy: float = 0.0,
	transparent: bool = false
) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = albedo
	mat.roughness = roughness
	mat.metallic = metallic
	if emission_energy > 0.0:
		mat.emission_enabled = true
		mat.emission = emission
		mat.emission_energy_multiplier = emission_energy
	if transparent:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return mat


func _add_box(
	parent: Node3D,
	mesh_name: String,
	size: Vector3,
	pos: Vector3,
	mat: Material
) -> MeshInstance3D:
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = mesh_name
	var box := BoxMesh.new()
	box.size = size
	mesh_inst.mesh = box
	mesh_inst.material_override = mat
	mesh_inst.position = pos
	parent.add_child(mesh_inst)
	return mesh_inst


func _add_cylinder(
	parent: Node3D,
	mesh_name: String,
	radius_top: float,
	radius_bottom: float,
	height: float,
	pos: Vector3,
	mat: Material,
	radial_segments: int = 24
) -> MeshInstance3D:
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = mesh_name
	var cyl := CylinderMesh.new()
	cyl.top_radius = radius_top
	cyl.bottom_radius = radius_bottom
	cyl.height = height
	cyl.radial_segments = radial_segments
	mesh_inst.mesh = cyl
	mesh_inst.material_override = mat
	mesh_inst.position = pos
	parent.add_child(mesh_inst)
	return mesh_inst


func _add_label(
	parent: Node3D,
	label_name: String,
	text: String,
	pos: Vector3,
	color: Color = Color(0.95, 0.97, 1.0, 1.0),
	font_size: int = 34,
	pixel_size: float = 0.014,
	h_align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER
) -> Label3D:
	var label := Label3D.new()
	label.name = label_name
	label.text = text
	label.position = pos
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.horizontal_alignment = h_align
	label.font_size = font_size
	label.pixel_size = pixel_size
	label.outline_size = 8
	label.modulate = color
	label.outline_modulate = Color(0.04, 0.06, 0.09, 0.95)
	parent.add_child(label)
	return label


func _build_ground_and_deck() -> void:
	var env_root := Node3D.new()
	env_root.name = "GroundDeck"
	add_child(env_root)

	_terrain_mat = _make_material(Color(0.20, 0.17, 0.15, 1.0), 0.92, 0.02)
	_add_cylinder(env_root, "ExteriorTerrain", 95.0, 95.0, 0.4, Vector3(0, -0.45, 0), _terrain_mat, 48)

	var deck_mat := _make_material(Color(0.14, 0.17, 0.22, 1.0), 0.72, 0.25)
	_add_cylinder(env_root, "WalkableDeck", 22.8, 23.4, 0.32, Vector3(0, -0.18, 0), deck_mat, 48)

	var plaza_mat := _make_material(Color(0.20, 0.25, 0.32, 1.0), 0.60, 0.30)
	_add_cylinder(env_root, "CentralPlaza", 6.2, 6.4, 0.16, Vector3(0, -0.02, 0), plaza_mat, 32)

	var ring_inst := MeshInstance3D.new()
	ring_inst.name = "RadialGuideRing"
	var torus := TorusMesh.new()
	torus.inner_radius = 17.85
	torus.outer_radius = 18.15
	torus.rings = 64
	torus.ring_segments = 8
	ring_inst.mesh = torus
	ring_inst.position = Vector3(0, 0.01, 0)
	ring_inst.material_override = _make_material(
		Color(0.28, 0.42, 0.56, 1.0), 0.5, 0.2, Color(0.16, 0.34, 0.50, 1.0), 0.45
	)
	env_root.add_child(ring_inst)


func _build_bunker_core(bunker_core: Dictionary) -> void:
	var core := Node3D.new()
	core.name = "BunkerCore"
	add_child(core)

	var concrete_mat := _make_material(Color(0.46, 0.50, 0.56, 1.0), 0.78, 0.10)
	var wall_mat := _make_material(Color(0.32, 0.36, 0.42, 1.0), 0.75, 0.15)
	var trim_mat := _make_material(Color(0.68, 0.56, 0.26, 1.0), 0.45, 0.40)

	var width := 5.6
	var depth := 4.2
	var level_h := 2.2
	var levels: Array = bunker_core.get("bookkeeping_levels", [])
	var level_count: int = max(3, levels.size())

	# Back wall (-Z), Left wall (-X), and stub right pillar (+X) leaving front cutaway open
	var total_h := level_count * level_h
	_add_box(core, "BackWall", Vector3(width, total_h + 0.3, 0.26), Vector3(0.0, total_h * 0.5, -depth * 0.5), wall_mat)
	_add_box(core, "LeftWall", Vector3(0.26, total_h + 0.3, depth), Vector3(-width * 0.5, total_h * 0.5, 0.0), wall_mat)
	_add_box(core, "RightBackPier", Vector3(0.26, total_h + 0.3, 1.4), Vector3(width * 0.5, total_h * 0.5, -1.4), wall_mat)
	_add_box(core, "FrontCornerBeam", Vector3(0.24, total_h + 0.3, 0.24), Vector3(width * 0.5, total_h * 0.5, depth * 0.5), trim_mat)

	# Vertical Lift Shaft (spans all 3 levels on the left-back side)
	var shaft_mat := _make_material(
		Color(0.28, 0.74, 0.92, 0.38), 0.25, 0.30, Color(0.18, 0.62, 0.85, 1.0), 0.35, true
	)
	_add_box(core, "LiftShaftGlass", Vector3(1.15, total_h + 0.2, 1.15), Vector3(-1.85, total_h * 0.5, -1.05), shaft_mat)
	var car_mat := _make_material(Color(0.95, 0.76, 0.25, 1.0), 0.35, 0.50, Color(0.90, 0.65, 0.18, 1.0), 0.65)
	_lift_car = _add_box(core, "LiftCar", Vector3(0.86, 0.65, 0.86), Vector3(-1.85, 3.2, -1.05), car_mat)

	# Stacked slabs and level-specific illustrative props
	var plant_mat := _make_material(Color(0.22, 0.76, 0.38, 1.0), 0.65, 0.05)
	var grow_led_mat := _make_material(Color(0.92, 0.38, 0.86, 1.0), 0.35, 0.10, Color(0.90, 0.30, 0.82, 1.0), 0.90)
	var mach_mat := _make_material(Color(0.32, 0.66, 0.86, 1.0), 0.42, 0.60)
	var crate_mat := _make_material(Color(0.84, 0.64, 0.30, 1.0), 0.55, 0.20)
	var stair_mat := _make_material(Color(0.58, 0.62, 0.68, 1.0), 0.60, 0.25)

	for idx in range(level_count):
		var y_base := float(idx) * level_h
		_add_box(core, "FloorSlab_%d" % (idx + 1), Vector3(width, 0.18, depth), Vector3(0.0, y_base + 0.09, 0.0), concrete_mat)

		# Egress stair flight steps per level on right-back side
		for step_i in range(4):
			var sy := y_base + 0.32 + float(step_i) * 0.45
			var sz := -0.8 + float(step_i) * 0.52
			_add_box(core, "Stair_%d_%d" % [idx + 1, step_i], Vector3(0.75, 0.14, 0.48), Vector3(1.95, sy, sz), stair_mat)

		var label_text := "L%d" % (idx + 1)
		if idx < levels.size() and typeof(levels[idx]) == TYPE_DICTIONARY:
			var lvl_dict: Dictionary = levels[idx]
			label_text = "L%d: %s\n(bookkeeping)" % [
				int(lvl_dict.get("level_index", idx + 1)),
				str(lvl_dict.get("label", "")),
			]

		if idx == 0:
			# Level 1: Farm & Lighting illustrative props
			_add_box(core, "FarmBedA", Vector3(1.8, 0.42, 0.9), Vector3(0.15, y_base + 0.39, 0.65), plant_mat)
			_add_box(core, "FarmBedB", Vector3(1.8, 0.42, 0.9), Vector3(0.15, y_base + 0.39, -0.65), plant_mat)
			_add_box(core, "GrowLightA", Vector3(1.7, 0.10, 0.35), Vector3(0.15, y_base + 1.55, 0.65), grow_led_mat)
			_add_box(core, "GrowLightB", Vector3(1.7, 0.10, 0.35), Vector3(0.15, y_base + 1.55, -0.65), grow_led_mat)
		elif idx == 1:
			# Level 2: Life Support & Machinery illustrative props
			_add_cylinder(core, "LifeSupportTankA", 0.42, 0.42, 1.45, Vector3(-0.35, y_base + 0.90, 0.45), mach_mat, 18)
			_add_cylinder(core, "LifeSupportTankB", 0.36, 0.36, 1.30, Vector3(0.60, y_base + 0.82, 0.45), mach_mat, 18)
			_add_box(core, "ScrubberConsole", Vector3(1.4, 0.95, 0.8), Vector3(0.15, y_base + 0.65, -0.75), trim_mat)
		else:
			# Level 3: Reserves & Storage illustrative props
			_add_box(core, "ReserveRackA", Vector3(1.1, 1.15, 0.9), Vector3(-0.35, y_base + 0.75, 0.45), crate_mat)
			_add_box(core, "ReserveRackB", Vector3(0.95, 0.85, 0.85), Vector3(0.85, y_base + 0.60, 0.45), crate_mat)
			_add_cylinder(core, "ReserveTank", 0.40, 0.40, 1.25, Vector3(0.25, y_base + 0.80, -0.75), mach_mat, 16)

		_add_label(
			core,
			"LevelLabel_%d" % (idx + 1),
			label_text,
			Vector3(width * 0.5 + 0.40, y_base + 1.10, 0.35),
			Color(0.94, 0.96, 1.0, 1.0),
			28,
			0.0095,
			HORIZONTAL_ALIGNMENT_LEFT
		)

	# Roof slab on top of Level 3
	_add_box(core, "RoofSlab", Vector3(width + 0.3, 0.24, depth + 0.3), Vector3(0.0, total_h + 0.12, 0.0), concrete_mat)
	_add_label(
		core,
		"BunkerCoreBanner",
		"BUNKER-01 MINIATURE FIXTURE\nNON-METRIC / BG-001..015 UNRESOLVED",
		Vector3(0.0, total_h + 1.55, 0.0),
		Color(1.0, 0.84, 0.38, 1.0),
		28,
		0.011
	)


func _build_zone_ring(zones: Array) -> void:
	var zones_root := Node3D.new()
	zones_root.name = "RadialZones"
	add_child(zones_root)

	var walkway_mat := _make_material(Color(0.24, 0.29, 0.36, 1.0), 0.70, 0.25)

	for zone_entry in zones:
		if typeof(zone_entry) != TYPE_DICTIONARY:
			continue
		var zone: Dictionary = zone_entry
		var zid := str(zone.get("zone_id", ""))
		var title := str(zone.get("title", zid))
		var layout: Dictionary = zone.get("layout", {})
		var pos_arr: Array = layout.get("position", [0.0, 0.0, 0.0])
		var pos := Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2]))
		var angle_rad := float(layout.get("angle_rad", 0.0))
		var radius := float(layout.get("radius", 18.0))
		_zone_positions[zid] = pos

		# Radial walkway connecting plaza edge (4.5) to bay edge (radius - 2.3)
		var walk_start := 4.5
		var walk_end := maxf(walk_start + 1.0, radius - 2.3)
		var walk_len := walk_end - walk_start
		var walk_mid := (walk_start + walk_end) * 0.5
		var walkway := _add_box(
			zones_root,
			"Walkway_%s" % zid,
			Vector3(walk_len, 0.08, 1.25),
			Vector3(walk_mid * cos(angle_rad), 0.01, walk_mid * sin(angle_rad)),
			walkway_mat
		)
		walkway.rotation.y = -angle_rad

		# Zone bay root
		var bay := Node3D.new()
		bay.name = "ZoneBay_%s" % zid
		bay.position = pos
		zones_root.add_child(bay)

		var pad_mat := _make_material(Color(0.22, 0.26, 0.32, 1.0), 0.62, 0.28)
		var bezel_mat := _make_material(Color(0.45, 0.50, 0.58, 1.0), 0.40, 0.35, Color(0.2, 0.25, 0.3, 1.0), 0.55)

		_add_cylinder(bay, "PadBase", 2.25, 2.45, 0.34, Vector3(0, 0.17, 0), pad_mat, 8)
		_add_cylinder(bay, "StatusBezel", 2.36, 2.42, 0.12, Vector3(0, 0.36, 0), bezel_mat, 8)

		_build_zone_props(bay, zid, bezel_mat)

		var label := _add_label(
			bay,
			"ZoneLabel",
			"%s\n[...]" % title,
			Vector3(0.0, 3.05, 0.0),
			Color(0.95, 0.97, 1.0, 1.0),
			32,
			0.010
		)

		# Clickable collision body for 3D raycast picking
		var collider_body := StaticBody3D.new()
		collider_body.name = "PickBody_%s" % zid
		collider_body.set_meta("zone_id", zid)
		var col_shape := CollisionShape3D.new()
		var cyl_shape := CylinderShape3D.new()
		cyl_shape.radius = 2.65
		cyl_shape.height = 3.2
		col_shape.shape = cyl_shape
		col_shape.position = Vector3(0, 1.5, 0)
		collider_body.add_child(col_shape)
		bay.add_child(collider_body)

		_zone_visuals[zid] = {
			"bay": bay,
			"bezel_mat": bezel_mat,
			"label": label,
			"title": title,
		}


func _build_zone_props(bay: Node3D, zone_id: String, accent_mat: Material) -> void:
	var body_mat := _make_material(Color(0.76, 0.80, 0.86, 1.0), 0.52, 0.30)
	var glass_mat := _make_material(Color(0.42, 0.78, 0.96, 0.58), 0.20, 0.20, Color(0.2, 0.5, 0.7, 1.0), 0.25, true)

	match zone_id:
		"life-support":
			_add_cylinder(bay, "UtilTankA", 0.50, 0.50, 1.85, Vector3(-0.65, 1.26, 0.0), body_mat, 16)
			_add_cylinder(bay, "UtilTankB", 0.42, 0.42, 1.55, Vector3(0.55, 1.11, -0.35), body_mat, 16)
			_add_box(bay, "SolarMast", Vector3(1.6, 0.12, 0.9), Vector3(0.45, 2.0, 0.45), accent_mat)
		"farm":
			_add_box(bay, "GreenhouseA", Vector3(1.5, 1.05, 2.1), Vector3(-0.75, 0.92, 0.0), glass_mat)
			_add_box(bay, "GreenhouseB", Vector3(1.5, 1.05, 2.1), Vector3(0.90, 0.92, 0.0), glass_mat)
			_add_box(bay, "CropRowA", Vector3(1.1, 0.35, 1.7), Vector3(-0.75, 0.62, 0.0), _make_material(Color(0.20, 0.76, 0.36, 1.0)))
			_add_box(bay, "CropRowB", Vector3(1.1, 0.35, 1.7), Vector3(0.90, 0.62, 0.0), _make_material(Color(0.20, 0.76, 0.36, 1.0)))
		"fabrication-yard":
			_add_box(bay, "GantryPillarL", Vector3(0.28, 2.15, 0.28), Vector3(-1.15, 1.45, -0.65), accent_mat)
			_add_box(bay, "GantryPillarR", Vector3(0.28, 2.15, 0.28), Vector3(1.15, 1.45, -0.65), accent_mat)
			_add_box(bay, "GantryBeam", Vector3(2.65, 0.28, 0.36), Vector3(0.0, 2.45, -0.65), accent_mat)
			_add_box(bay, "FabTable", Vector3(1.65, 0.70, 1.15), Vector3(0.0, 0.75, 0.45), body_mat)
		"robotics-bay":
			_add_box(bay, "RobotBayArchL", Vector3(0.35, 1.85, 1.2), Vector3(-1.05, 1.30, 0.0), body_mat)
			_add_box(bay, "RobotBayArchR", Vector3(0.35, 1.85, 1.2), Vector3(1.05, 1.30, 0.0), body_mat)
			_add_box(bay, "RobotBayTop", Vector3(2.45, 0.32, 1.2), Vector3(0.0, 2.25, 0.0), accent_mat)
			_add_cylinder(bay, "HumanoidRig", 0.26, 0.36, 1.50, Vector3(0.0, 1.15, 0.2), accent_mat, 12)
		"drone-ops":
			_add_cylinder(bay, "HelipadDisc", 1.75, 1.75, 0.14, Vector3(0.0, 0.46, 0.0), body_mat, 24)
			_add_box(bay, "HMark", Vector3(1.15, 0.06, 0.26), Vector3(0.0, 0.56, 0.0), accent_mat)
			_add_box(bay, "DroneHoverBody", Vector3(0.90, 0.22, 0.90), Vector3(0.0, 1.85, 0.0), accent_mat)
		"bio-lab":
			_add_cylinder(bay, "LabDome", 1.15, 1.25, 1.35, Vector3(-0.35, 1.05, 0.0), glass_mat, 20)
			_add_cylinder(bay, "BioreactorA", 0.32, 0.32, 1.55, Vector3(1.0, 1.15, -0.35), body_mat, 14)
			_add_cylinder(bay, "BioreactorB", 0.32, 0.32, 1.55, Vector3(1.0, 1.15, 0.45), accent_mat, 14)
		"gene-editing-evidence":
			_add_box(bay, "EvidenceMonolithL", Vector3(0.55, 1.95, 1.10), Vector3(-0.65, 1.35, 0.0), glass_mat)
			_add_box(bay, "EvidenceMonolithR", Vector3(0.55, 1.65, 1.10), Vector3(0.65, 1.20, 0.0), accent_mat)
		"medical-research":
			_add_box(bay, "MedBay", Vector3(1.85, 1.25, 1.45), Vector3(0.0, 1.00, 0.0), body_mat)
			_add_cylinder(bay, "OcularDish", 0.58, 0.24, 0.45, Vector3(0.0, 1.90, 0.2), accent_mat, 18)
		"neonatal-support-research":
			_add_cylinder(bay, "SupportKiosk", 0.85, 0.95, 1.35, Vector3(0.0, 1.05, 0.0), glass_mat, 18)
			_add_cylinder(bay, "TelemetryPillar", 0.26, 0.26, 2.05, Vector3(0.85, 1.40, -0.45), accent_mat, 12)
		_:
			# training-center or fallback
			_add_cylinder(bay, "SimTier1", 1.55, 1.65, 0.45, Vector3(0.0, 0.62, 0.0), body_mat, 20)
			_add_cylinder(bay, "SimTier2", 1.05, 1.15, 0.45, Vector3(0.0, 1.05, 0.0), accent_mat, 20)
			_add_box(bay, "SimDisplay", Vector3(1.6, 0.95, 0.16), Vector3(0.0, 1.85, -0.45), glass_mat)


func _build_selection_ring() -> void:
	_selection_ring = MeshInstance3D.new()
	_selection_ring.name = "SelectionRing"
	var torus := TorusMesh.new()
	torus.inner_radius = 2.55
	torus.outer_radius = 2.90
	torus.rings = 36
	torus.ring_segments = 12
	_selection_ring.mesh = torus
	_selection_mat = _make_material(
		Color(1.0, 0.92, 0.35, 1.0), 0.2, 0.2, Color(1.0, 0.88, 0.25, 1.0), 1.4
	)
	_selection_ring.material_override = _selection_mat
	_selection_ring.visible = false
	add_child(_selection_ring)


func apply_site(site_data: Dictionary) -> void:
	var hint := str(site_data.get("sky_theme_hint", "subsurface_earth"))
	var theme: Dictionary = SKY_THEMES.get(hint, SKY_THEMES["subsurface_earth"])

	if _sky_mat != null:
		_sky_mat.sky_top_color = theme["sky_top"]
		_sky_mat.sky_horizon_color = theme["sky_horizon"]
		_sky_mat.ground_bottom_color = theme["ground_bottom"]
		_sky_mat.ground_horizon_color = theme["ground_horizon"]

	if _env != null:
		_env.ambient_light_color = theme["ambient_color"]
		_env.ambient_light_energy = float(theme["ambient_energy"])
		_env.fog_enabled = bool(theme["fog_enabled"])
		if _env.fog_enabled:
			_env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
			_env.fog_light_color = theme["fog_color"]
			_env.fog_density = float(theme["fog_density"])

	if _sun_light != null:
		_sun_light.light_color = theme["sun_color"]
		_sun_light.light_energy = float(theme["sun_energy"])

	if _fill_light != null:
		_fill_light.light_color = theme["ambient_color"]
		_fill_light.light_energy = max(0.35, float(theme["ambient_energy"]) * 0.8)

	if _terrain_mat != null:
		_terrain_mat.albedo_color = theme["terrain_color"]

	var site_zones: Dictionary = site_data.get("zones", {})
	for zid_variant in _zone_visuals.keys():
		var zid := str(zid_variant)
		var visual: Dictionary = _zone_visuals[zid]
		var zstate: Dictionary = site_zones.get(zid, {})
		var vstatus := str(zstate.get("visual_status", "not_applicable"))
		var color: Color = VISUAL_STATUS_COLORS.get(vstatus, VISUAL_STATUS_COLORS["not_applicable"])
		var status_text: String = VISUAL_STATUS_LABELS.get(vstatus, vstatus.to_upper())

		var bezel_mat: StandardMaterial3D = visual["bezel_mat"]
		bezel_mat.albedo_color = color
		bezel_mat.emission = color
		bezel_mat.emission_energy_multiplier = 0.25 if vstatus == "not_applicable" else 0.75

		var label: Label3D = visual["label"]
		label.text = "%s\n[%s]" % [str(visual["title"]), status_text]
		label.modulate = color.lightened(0.35)


func highlight_zone(zone_id: String) -> void:
	if _selection_ring == null:
		return
	if not _zone_positions.has(zone_id):
		_selection_ring.visible = false
		return
	var pos: Vector3 = _zone_positions[zone_id]
	_selection_ring.position = Vector3(pos.x, 0.22, pos.z)
	_selection_ring.visible = true


func get_zone_position(zone_id: String) -> Vector3:
	return _zone_positions.get(zone_id, Vector3.ZERO)


func find_zone_by_ray(ray_origin: Vector3, ray_dir: Vector3, space_state: PhysicsDirectSpaceState3D) -> String:
	if space_state != null:
		var query := PhysicsRayQueryParameters3D.create(ray_origin, ray_origin + ray_dir * 120.0)
		query.collide_with_bodies = true
		query.collide_with_areas = true
		var hit := space_state.intersect_ray(query)
		if not hit.is_empty():
			var collider: Variant = hit.get("collider", null)
			if collider != null and collider is Object and (collider as Object).has_meta("zone_id"):
				return str((collider as Object).get_meta("zone_id"))

	# Geometric ray-sphere fallback near each zone pad center
	var best_zone := ""
	var best_dist := 3.2
	for zid_variant in _zone_positions.keys():
		var zid := str(zid_variant)
		var center: Vector3 = _zone_positions[zid] + Vector3(0.0, 1.0, 0.0)
		var to_center := center - ray_origin
		var proj := to_center.dot(ray_dir)
		if proj <= 0.0:
			continue
		var closest := ray_origin + ray_dir * proj
		var perp := closest.distance_to(center)
		if perp < best_dist:
			best_dist = perp
			best_zone = zid
	return best_zone
