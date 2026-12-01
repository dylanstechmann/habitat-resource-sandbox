class_name WalkthroughCameraController
extends Node3D
## Dual-mode camera controller: Orbit (default) and Walk along exterior deck & radial walkways.

signal zone_clicked(zone_id: String)
signal mode_changed(mode_name: String)

const DEFAULT_ORBIT_TARGET := Vector3(0.8, 1.6, -0.3)
const DEFAULT_ORBIT_YAW := 0.50
const DEFAULT_ORBIT_PITCH := -0.60
const DEFAULT_ORBIT_DIST := 51.0

const DEFAULT_WALK_POS := Vector3(10.0, 2.5, 18.0)
const DEFAULT_WALK_YAW := 0.41
const DEFAULT_WALK_PITCH := 0.07
const WALK_EYE_HEIGHT := 2.0
const WALK_SPEED := 8.5
const WALK_MAX_RADIUS := 22.5

var camera_mode: String = "orbit"
var orbit_target: Vector3 = DEFAULT_ORBIT_TARGET
var orbit_yaw: float = DEFAULT_ORBIT_YAW
var orbit_pitch: float = DEFAULT_ORBIT_PITCH
var orbit_distance: float = DEFAULT_ORBIT_DIST

var walk_pos: Vector3 = DEFAULT_WALK_POS
var walk_yaw: float = DEFAULT_WALK_YAW
var walk_pitch: float = DEFAULT_WALK_PITCH

var _camera: Camera3D
var _bunker_builder: BunkerBuilder
var _dragging: bool = false
var _panning: bool = false
var _press_pos: Vector2 = Vector2.ZERO
var _drag_moved: float = 0.0


func _ready() -> void:
	_camera = get_node_or_null("Camera3D") as Camera3D
	if _camera == null:
		_camera = Camera3D.new()
		_camera.name = "Camera3D"
		add_child(_camera)
	_camera.far = 250.0
	_camera.fov = 52.0
	_camera.current = true
	_update_camera_transform()


func set_bunker_builder(builder: BunkerBuilder) -> void:
	_bunker_builder = builder


func set_camera_mode(mode: String) -> void:
	var normalized := mode.strip_edges().to_lower()
	if normalized != "orbit" and normalized != "walk":
		return
	if camera_mode == normalized:
		return
	camera_mode = normalized
	_dragging = false
	_panning = false
	_update_camera_transform()
	mode_changed.emit(camera_mode)


func toggle_camera_mode() -> void:
	if camera_mode == "orbit":
		set_camera_mode("walk")
	else:
		set_camera_mode("orbit")


func reset_view() -> void:
	orbit_target = DEFAULT_ORBIT_TARGET
	orbit_yaw = DEFAULT_ORBIT_YAW
	orbit_pitch = DEFAULT_ORBIT_PITCH
	orbit_distance = DEFAULT_ORBIT_DIST
	walk_pos = DEFAULT_WALK_POS
	walk_yaw = DEFAULT_WALK_YAW
	walk_pitch = DEFAULT_WALK_PITCH
	_update_camera_transform()


func _process(delta: float) -> void:
	if camera_mode != "walk":
		return

	var move_input := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move_input.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move_input.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move_input.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move_input.x += 1.0

	var turn_input := 0.0
	if Input.is_key_pressed(KEY_Q):
		turn_input += 1.0
	if Input.is_key_pressed(KEY_E):
		turn_input -= 1.0
	if turn_input != 0.0:
		walk_yaw += turn_input * 1.6 * delta

	if move_input.length_squared() > 0.0:
		move_input = move_input.normalized()
		var yaw_basis := Basis(Vector3.UP, walk_yaw)
		var forward := yaw_basis * Vector3(0.0, 0.0, 1.0)
		var right := yaw_basis * Vector3(1.0, 0.0, 0.0)
		var step := (forward * move_input.y + right * move_input.x) * WALK_SPEED * delta
		walk_pos = _clamp_walk_position(walk_pos + step)

	if move_input.length_squared() > 0.0 or turn_input != 0.0:
		_update_camera_transform()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_dragging = true
				_panning = mb.shift_pressed
				_press_pos = mb.position
				_drag_moved = 0.0
			else:
				var was_click := _dragging and _drag_moved < 6.0 and not _panning
				_dragging = false
				_panning = false
				if was_click:
					_try_pick_zone(mb.position)
		elif mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
			_panning = mb.pressed
		elif mb.pressed and camera_mode == "orbit":
			if mb.button_index == MOUSE_BUTTON_WHEEL_UP:
				orbit_distance = clamp(orbit_distance - 2.2, 10.0, 62.0)
				_update_camera_transform()
			elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				orbit_distance = clamp(orbit_distance + 2.2, 10.0, 62.0)
				_update_camera_transform()

	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if not _dragging and not _panning:
			return
		_drag_moved += mm.relative.length()
		if camera_mode == "orbit":
			if _panning:
				var right := _camera.global_transform.basis.x
				var forward_flat := Vector3(_camera.global_transform.basis.z.x, 0.0, _camera.global_transform.basis.z.z).normalized()
				var pan_delta := (-right * mm.relative.x - forward_flat * mm.relative.y) * 0.03
				orbit_target = Vector3(
					clamp(orbit_target.x + pan_delta.x, -20.0, 20.0),
					clamp(orbit_target.y, 0.5, 6.0),
					clamp(orbit_target.z + pan_delta.z, -20.0, 20.0)
				)
			else:
				orbit_yaw -= mm.relative.x * 0.0065
				orbit_pitch = clamp(orbit_pitch - mm.relative.y * 0.0055, -1.35, -0.10)
		else:
			walk_yaw -= mm.relative.x * 0.0055
			walk_pitch = clamp(walk_pitch - mm.relative.y * 0.0045, -0.85, 0.75)
		_update_camera_transform()


func _clamp_walk_position(pos: Vector3) -> Vector3:
	var flat := Vector2(pos.x, pos.z)
	if flat.length() > WALK_MAX_RADIUS:
		flat = flat.normalized() * WALK_MAX_RADIUS

	# Keep walker clear of solid central bunker core block [-3.3..3.3] x [-2.6..2.6]
	var min_x := 3.4
	var min_z := 2.7
	if absf(flat.x) < min_x and absf(flat.y) < min_z:
		var dx := min_x - absf(flat.x)
		var dz := min_z - absf(flat.y)
		if dx < dz:
			flat.x = min_x if flat.x >= 0.0 else -min_x
		else:
			flat.y = min_z if flat.y >= 0.0 else -min_z

	return Vector3(flat.x, WALK_EYE_HEIGHT, flat.y)


func _try_pick_zone(screen_pos: Vector2) -> void:
	if _camera == null or _bunker_builder == null:
		return
	var origin := _camera.project_ray_origin(screen_pos)
	var dir := _camera.project_ray_normal(screen_pos)
	var world_3d := _camera.get_world_3d()
	var space_state: PhysicsDirectSpaceState3D = world_3d.direct_space_state if world_3d != null else null
	var hit_zone := _bunker_builder.find_zone_by_ray(origin, dir, space_state)
	if not hit_zone.is_empty():
		zone_clicked.emit(hit_zone)


func _update_camera_transform() -> void:
	if _camera == null:
		return
	if camera_mode == "orbit":
		var rot := Basis.from_euler(Vector3(orbit_pitch, orbit_yaw, 0.0))
		var offset := rot * Vector3(0.0, 0.0, orbit_distance)
		_camera.global_position = orbit_target + offset
		_camera.look_at(orbit_target, Vector3.UP)
	else:
		_camera.global_position = walk_pos
		_camera.global_rotation = Vector3(walk_pitch, walk_yaw, 0.0)
