class_name WalkthroughHUD
extends CanvasLayer
## High-contrast HUD, site/zone state controller, keyboard shortcuts, and
## OS.has_feature("web") JavaScriptBridge inspection interface.

const RESOURCE_SHORT_LABELS := {
	"electricity_kwh_per_day": "Elec (kWh/d)",
	"water_l_per_day": "Water (L/d)",
	"floor_area_m2": "Floor (m2)",
	"crew_hours_per_day": "Crew (h/d)",
	"robot_hours_per_day": "Robot (h/d)",
	"drone_flight_minutes_per_day": "Drone (min/d)",
	"oxygen_kg_per_day": "O2 (kg/d)",
	"consumables_kg_per_day": "Cons (kg/d)",
	"food_kcal_per_day": "Food (kcal/d)",
}

const STATUS_BADGES := {
	"surplus": "[OK]",
	"deficit_or_limited": "[DEF]",
	"evidence_only": "[EVD]",
	"not_applicable": "[N/A]",
}

const STATUS_HEX := {
	"surplus": "#34d37d",
	"deficit_or_limited": "#f59e0b",
	"evidence_only": "#38bdf8",
	"not_applicable": "#94a3b8",
}

var _data_loader: WalkthroughDataLoader
var _bunker_builder: BunkerBuilder
var _camera_controller: WalkthroughCameraController
var _world_env: WorldEnvironment
var _sun_light: DirectionalLight3D
var _fill_light: DirectionalLight3D

var _site_ids: Array = []
var _zone_ids: Array = []
var _active_site_id: String = ""
var _selected_zone_id: String = ""
var _metadata_open: bool = false
var _overlay_open: bool = false
var _ready_flag: bool = false

var _ui_root: Control
var _site_dropdown: OptionButton
var _deferred_btn: Button
var _mode_btn: Button
var _metadata_btn: Button
var _overlay_btn: Button
var _zone_buttons: Dictionary = {}
var _zone_detail_label: RichTextLabel
var _site_header_label: Label
var _resource_grid: GridContainer
var _scaling_label: Label
var _metadata_overlay: ColorRect
var _metadata_text: RichTextLabel
var _overlay_modal: ColorRect
var _overlay_title_label: Label
var _overlay_text: RichTextLabel

# Keep references alive for Godot 4 Web JavaScriptBridge callbacks
var _js_callbacks: Array = []


func _ready() -> void:
	var root_node := get_parent()
	_data_loader = root_node.get_node("DataLoader") as WalkthroughDataLoader
	_bunker_builder = root_node.get_node("BunkerBuilder") as BunkerBuilder
	_camera_controller = root_node.get_node("CameraController") as WalkthroughCameraController
	_world_env = root_node.get_node("WorldEnvironment") as WorldEnvironment
	_sun_light = root_node.get_node("SunLight") as DirectionalLight3D
	_fill_light = root_node.get_node("FillLight") as DirectionalLight3D

	_camera_controller.set_bunker_builder(_bunker_builder)
	_camera_controller.zone_clicked.connect(_on_zone_clicked)
	_camera_controller.mode_changed.connect(_on_camera_mode_changed)

	_build_ui()

	if not _data_loader.load_walkthrough_data():
		_show_load_error(_data_loader.load_error)
		_sync_web_bridge(true)
		return

	_bunker_builder.build_diorama(_data_loader.scene_data, _world_env, _sun_light, _fill_light)
	_data_loader.load_optional_overlay()
	if _overlay_btn != null:
		_overlay_btn.visible = _data_loader.has_overlay
	_populate_initial_controls()

	if not _site_ids.is_empty():
		select_site(str(_site_ids[0]))
	if not _zone_ids.is_empty():
		select_zone(str(_zone_ids[0]))

	if _data_loader.has_overlay:
		_populate_overlay_panel()

	_ready_flag = true
	_sync_web_bridge(true)


func _input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key_ev := event as InputEventKey
	if not key_ev.pressed or key_ev.echo:
		return

	if key_ev.keycode == KEY_TAB:
		_camera_controller.toggle_camera_mode()
		get_viewport().set_input_as_handled()
		return
	if key_ev.keycode == KEY_R:
		_camera_controller.reset_view()
		get_viewport().set_input_as_handled()
		return
	if key_ev.keycode == KEY_M:
		toggle_metadata()
		get_viewport().set_input_as_handled()
		return
	if key_ev.keycode == KEY_O and _data_loader != null and _data_loader.has_overlay:
		toggle_overlay()
		get_viewport().set_input_as_handled()
		return
	if key_ev.keycode == KEY_ESCAPE:
		if _metadata_open:
			set_metadata_open(false)
			get_viewport().set_input_as_handled()
			return
		if _overlay_open:
			set_overlay_open(false)
			get_viewport().set_input_as_handled()
			return

	var site_idx := _keycode_to_site_index(key_ev.keycode)
	if site_idx >= 0 and site_idx < _site_ids.size():
		select_site(str(_site_ids[site_idx]))
		get_viewport().set_input_as_handled()


func _keycode_to_site_index(code: Key) -> int:
	match code:
		KEY_1, KEY_KP_1:
			return 0
		KEY_2, KEY_KP_2:
			return 1
		KEY_3, KEY_KP_3:
			return 2
		KEY_4, KEY_KP_4:
			return 3
		KEY_5, KEY_KP_5:
			return 4
		KEY_6, KEY_KP_6:
			return 5
		KEY_7, KEY_KP_7:
			return 6
		_:
			return -1


func _make_panel_style(bg: Color, border: Color, border_w: int = 1, radius: int = 6) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = border
	style.set_border_width_all(border_w)
	style.set_corner_radius_all(radius)
	style.content_margin_left = 10
	style.content_margin_right = 10
	style.content_margin_top = 8
	style.content_margin_bottom = 8
	return style


func _build_ui() -> void:
	_ui_root = Control.new()
	_ui_root.name = "UIRoot"
	_ui_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ui_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_ui_root)

	# 1. Top Persistent Disclaimer + Toolbar Stack
	var top_vbox := VBoxContainer.new()
	top_vbox.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_vbox.offset_left = 8
	top_vbox.offset_top = 6
	top_vbox.offset_right = -8
	top_vbox.add_theme_constant_override("separation", 4)
	top_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_root.add_child(top_vbox)

	var banner_panel := PanelContainer.new()
	banner_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.05, 0.08, 0.14, 0.92), Color(0.85, 0.62, 0.22, 0.90), 1, 6)
	)
	top_vbox.add_child(banner_panel)

	var banner_vb := VBoxContainer.new()
	banner_vb.add_theme_constant_override("separation", 2)
	banner_panel.add_child(banner_vb)

	var title_lbl := Label.new()
	title_lbl.text = "HABITAT RESOURCE SANDBOX — SETTLEMENT-002 3D WALKTHROUGH (SYNTHETIC DIORAMA)"
	title_lbl.add_theme_font_size_override("font_size", 14)
	title_lbl.add_theme_color_override("font_color", Color(0.98, 0.95, 0.86, 1.0))
	banner_vb.add_child(title_lbl)

	var warn_lbl := Label.new()
	warn_lbl.text = "AI-ASSISTED PROTOTYPE • NON-METRIC ILLUSTRATIVE DIORAMA • BG-001..015 UNRESOLVED (0/15) • SUSTAINABILITY: NOT_ASSESSED • DEEP-SPACE-SHIP: DEFERRED"
	warn_lbl.add_theme_font_size_override("font_size", 11)
	warn_lbl.add_theme_color_override("font_color", Color(0.98, 0.78, 0.34, 1.0))
	warn_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	banner_vb.add_child(warn_lbl)

	var toolbar_panel := PanelContainer.new()
	toolbar_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.07, 0.11, 0.18, 0.90), Color(0.24, 0.36, 0.50, 0.90), 1, 6)
	)
	top_vbox.add_child(toolbar_panel)

	var toolbar_hb := HBoxContainer.new()
	toolbar_hb.add_theme_constant_override("separation", 8)
	toolbar_panel.add_child(toolbar_hb)

	var site_lbl := Label.new()
	site_lbl.text = "Site [1-7]:"
	site_lbl.add_theme_font_size_override("font_size", 13)
	toolbar_hb.add_child(site_lbl)

	_site_dropdown = OptionButton.new()
	_site_dropdown.focus_mode = Control.FOCUS_NONE
	_site_dropdown.custom_minimum_size = Vector2(270, 28)
	_site_dropdown.item_selected.connect(_on_site_dropdown_selected)
	toolbar_hb.add_child(_site_dropdown)

	_deferred_btn = Button.new()
	_deferred_btn.text = "Deep-Space Ship (Deferred)"
	_deferred_btn.disabled = true
	_deferred_btn.focus_mode = Control.FOCUS_NONE
	_deferred_btn.tooltip_text = "Deferred pending the 5 physical ledgers in examples/spaceship-concept-boundary.json"
	toolbar_hb.add_child(_deferred_btn)

	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toolbar_hb.add_child(spacer)

	_mode_btn = Button.new()
	_mode_btn.text = "Mode: Orbit [Tab]"
	_mode_btn.focus_mode = Control.FOCUS_NONE
	_mode_btn.pressed.connect(func() -> void: _camera_controller.toggle_camera_mode())
	toolbar_hb.add_child(_mode_btn)

	var reset_btn := Button.new()
	reset_btn.text = "Reset View [R]"
	reset_btn.focus_mode = Control.FOCUS_NONE
	reset_btn.pressed.connect(func() -> void: _camera_controller.reset_view())
	toolbar_hb.add_child(reset_btn)

	_metadata_btn = Button.new()
	_metadata_btn.text = "Bunker Core [M]"
	_metadata_btn.focus_mode = Control.FOCUS_NONE
	_metadata_btn.pressed.connect(toggle_metadata)
	toolbar_hb.add_child(_metadata_btn)

	_overlay_btn = Button.new()
	_overlay_btn.text = "Trade Study [O]"
	_overlay_btn.focus_mode = Control.FOCUS_NONE
	_overlay_btn.visible = false
	_overlay_btn.pressed.connect(toggle_overlay)
	toolbar_hb.add_child(_overlay_btn)

	# 2. Left Panel: 10 Zones + Selected Zone Card
	var left_panel := PanelContainer.new()
	left_panel.anchor_left = 0.0
	left_panel.anchor_right = 0.0
	left_panel.anchor_top = 0.0
	left_panel.anchor_bottom = 1.0
	left_panel.offset_left = 8
	left_panel.offset_right = 304
	left_panel.offset_top = 104
	left_panel.offset_bottom = -42
	left_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.06, 0.09, 0.15, 0.88), Color(0.24, 0.36, 0.50, 0.85), 1, 6)
	)
	_ui_root.add_child(left_panel)

	var left_scroll := ScrollContainer.new()
	left_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left_panel.add_child(left_scroll)

	var left_vb := VBoxContainer.new()
	left_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_vb.add_theme_constant_override("separation", 5)
	left_scroll.add_child(left_vb)

	var zones_title := Label.new()
	zones_title.text = "10 Settlement Zones (Click Bay or List)"
	zones_title.add_theme_font_size_override("font_size", 13)
	zones_title.add_theme_color_override("font_color", Color(0.76, 0.88, 1.0, 1.0))
	left_vb.add_child(zones_title)

	var zone_list_vb := VBoxContainer.new()
	zone_list_vb.name = "ZoneButtonList"
	zone_list_vb.add_theme_constant_override("separation", 2)
	left_vb.add_child(zone_list_vb)

	var sep_l := HSeparator.new()
	left_vb.add_child(sep_l)

	var detail_title := Label.new()
	detail_title.text = "Selected Zone Card"
	detail_title.add_theme_font_size_override("font_size", 13)
	detail_title.add_theme_color_override("font_color", Color(0.98, 0.88, 0.52, 1.0))
	left_vb.add_child(detail_title)

	_zone_detail_label = RichTextLabel.new()
	_zone_detail_label.bbcode_enabled = true
	_zone_detail_label.fit_content = true
	_zone_detail_label.scroll_active = false
	_zone_detail_label.add_theme_font_size_override("normal_font_size", 11)
	_zone_detail_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_vb.add_child(_zone_detail_label)

	# 3. Right Panel: Active Site Summary & 9-Resource Net Balance Table
	var right_panel := PanelContainer.new()
	right_panel.anchor_left = 1.0
	right_panel.anchor_right = 1.0
	right_panel.anchor_top = 0.0
	right_panel.anchor_bottom = 1.0
	right_panel.offset_left = -336
	right_panel.offset_right = -8
	right_panel.offset_top = 104
	right_panel.offset_bottom = -42
	right_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.06, 0.09, 0.15, 0.88), Color(0.24, 0.36, 0.50, 0.85), 1, 6)
	)
	_ui_root.add_child(right_panel)

	var right_scroll := ScrollContainer.new()
	right_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	right_panel.add_child(right_scroll)

	var right_vb := VBoxContainer.new()
	right_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_vb.add_theme_constant_override("separation", 6)
	right_scroll.add_child(right_vb)

	_site_header_label = Label.new()
	_site_header_label.text = "Site Summary"
	_site_header_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_site_header_label.add_theme_font_size_override("font_size", 12)
	_site_header_label.add_theme_color_override("font_color", Color(0.84, 0.92, 1.0, 1.0))
	right_vb.add_child(_site_header_label)

	var res_title := Label.new()
	res_title.text = "9-Resource Daily Net Balance (Synthetic)"
	res_title.add_theme_font_size_override("font_size", 13)
	res_title.add_theme_color_override("font_color", Color(0.98, 0.88, 0.52, 1.0))
	right_vb.add_child(res_title)

	_resource_grid = GridContainer.new()
	_resource_grid.columns = 4
	_resource_grid.add_theme_constant_override("h_separation", 6)
	_resource_grid.add_theme_constant_override("v_separation", 3)
	_resource_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_vb.add_child(_resource_grid)

	var sep_r := HSeparator.new()
	right_vb.add_child(sep_r)

	_scaling_label = Label.new()
	_scaling_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_scaling_label.add_theme_font_size_override("font_size", 11)
	_scaling_label.add_theme_color_override("font_color", Color(0.76, 0.82, 0.90, 1.0))
	right_vb.add_child(_scaling_label)

	# 4. Bottom Legend & Controls Bar
	var bottom_panel := PanelContainer.new()
	bottom_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom_panel.offset_left = 8
	bottom_panel.offset_right = -8
	bottom_panel.offset_top = -36
	bottom_panel.offset_bottom = -6
	bottom_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.05, 0.08, 0.14, 0.90), Color(0.22, 0.32, 0.45, 0.85), 1, 5)
	)
	_ui_root.add_child(bottom_panel)

	var legend_lbl := Label.new()
	legend_lbl.text = "Status: [OK] Surplus | [DEF] Deficit/Limited | [EVD] Evidence-Only | [N/A] N/A   ||   Controls: 1-7 Site | Drag Orbit/Look | Wheel Zoom | WASD Walk | Tab Mode | R Reset | M Bunker | O Trade Study"
	legend_lbl.add_theme_font_size_override("font_size", 11)
	legend_lbl.add_theme_color_override("font_color", Color(0.84, 0.89, 0.96, 1.0))
	bottom_panel.add_child(legend_lbl)

	# 5. Bunker Core Metadata Modal Popover
	_metadata_overlay = ColorRect.new()
	_metadata_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_metadata_overlay.color = Color(0.02, 0.04, 0.08, 0.72)
	_metadata_overlay.visible = false
	_ui_root.add_child(_metadata_overlay)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_metadata_overlay.add_child(center)

	var modal_panel := PanelContainer.new()
	modal_panel.custom_minimum_size = Vector2(780, 560)
	modal_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.07, 0.10, 0.17, 0.98), Color(0.88, 0.66, 0.24, 0.95), 2, 8)
	)
	center.add_child(modal_panel)

	var modal_vb := VBoxContainer.new()
	modal_vb.add_theme_constant_override("separation", 8)
	modal_panel.add_child(modal_vb)

	var modal_hb := HBoxContainer.new()
	modal_vb.add_child(modal_hb)

	var modal_title := Label.new()
	modal_title.text = "BUNKER-01 MINIATURE CONSUMER FIXTURE & GATE STATUS (NON-METRIC)"
	modal_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	modal_title.add_theme_font_size_override("font_size", 14)
	modal_title.add_theme_color_override("font_color", Color(1.0, 0.85, 0.42, 1.0))
	modal_hb.add_child(modal_title)

	var close_btn := Button.new()
	close_btn.text = "Close [M / Esc]"
	close_btn.focus_mode = Control.FOCUS_NONE
	close_btn.pressed.connect(func() -> void: set_metadata_open(false))
	modal_hb.add_child(close_btn)

	var modal_scroll := ScrollContainer.new()
	modal_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	modal_vb.add_child(modal_scroll)

	_metadata_text = RichTextLabel.new()
	_metadata_text.bbcode_enabled = true
	_metadata_text.fit_content = true
	_metadata_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_metadata_text.add_theme_font_size_override("normal_font_size", 12)
	modal_scroll.add_child(_metadata_text)

	# 6. Optional Trade Study Overlay Modal (settlement-007 v2 with settlement-006 v1 fallback)
	_overlay_modal = ColorRect.new()
	_overlay_modal.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay_modal.color = Color(0.02, 0.04, 0.08, 0.72)
	_overlay_modal.visible = false
	_ui_root.add_child(_overlay_modal)

	var ov_center := CenterContainer.new()
	ov_center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay_modal.add_child(ov_center)

	var ov_panel := PanelContainer.new()
	ov_panel.custom_minimum_size = Vector2(820, 580)
	ov_panel.add_theme_stylebox_override(
		"panel",
		_make_panel_style(Color(0.06, 0.10, 0.17, 0.98), Color(0.28, 0.72, 0.88, 0.95), 2, 8)
	)
	ov_center.add_child(ov_panel)

	var ov_vb := VBoxContainer.new()
	ov_vb.add_theme_constant_override("separation", 8)
	ov_panel.add_child(ov_vb)

	var ov_hb := HBoxContainer.new()
	ov_vb.add_child(ov_hb)

	_overlay_title_label = Label.new()
	_overlay_title_label.text = "SETTLEMENT-006 TRADE STUDY & LEAST-DISPLACEMENT ALLOCATOR v4 OVERLAY (SYNTHETIC)"
	_overlay_title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_overlay_title_label.add_theme_font_size_override("font_size", 14)
	_overlay_title_label.add_theme_color_override("font_color", Color(0.54, 0.88, 1.0, 1.0))
	ov_hb.add_child(_overlay_title_label)

	var ov_close_btn := Button.new()
	ov_close_btn.text = "Close [O / Esc]"
	ov_close_btn.focus_mode = Control.FOCUS_NONE
	ov_close_btn.pressed.connect(func() -> void: set_overlay_open(false))
	ov_hb.add_child(ov_close_btn)

	var ov_scroll := ScrollContainer.new()
	ov_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	ov_vb.add_child(ov_scroll)

	_overlay_text = RichTextLabel.new()
	_overlay_text.bbcode_enabled = true
	_overlay_text.fit_content = true
	_overlay_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_overlay_text.add_theme_font_size_override("normal_font_size", 12)
	ov_scroll.add_child(_overlay_text)


func _populate_initial_controls() -> void:
	_site_ids.clear()
	_site_dropdown.clear()
	var sites := _data_loader.get_sites()
	for idx in range(sites.size()):
		var site: Dictionary = sites[idx]
		var sid := str(site.get("site_id", ""))
		var title := str(site.get("title", sid))
		_site_ids.append(sid)
		_site_dropdown.add_item("[%d] %s" % [idx + 1, title], idx)

	_zone_ids.clear()
	_zone_buttons.clear()
	var zone_list_vb := _ui_root.find_child("ZoneButtonList", true, false) as VBoxContainer
	for child in zone_list_vb.get_children():
		child.queue_free()

	var btn_normal := StyleBoxFlat.new()
	btn_normal.bg_color = Color(0.11, 0.16, 0.24, 0.88)
	btn_normal.border_color = Color(0.22, 0.32, 0.45, 0.70)
	btn_normal.set_border_width_all(1)
	btn_normal.set_corner_radius_all(4)
	btn_normal.content_margin_left = 6
	btn_normal.content_margin_right = 6
	btn_normal.content_margin_top = 2
	btn_normal.content_margin_bottom = 2

	var btn_hover := btn_normal.duplicate() as StyleBoxFlat
	btn_hover.bg_color = Color(0.16, 0.23, 0.34, 0.95)
	btn_hover.border_color = Color(0.42, 0.60, 0.80, 0.90)

	var zones := _data_loader.get_zones()
	for z_entry in zones:
		var zone: Dictionary = z_entry
		var zid := str(zone.get("zone_id", ""))
		var title := str(zone.get("title", zid))
		_zone_ids.append(zid)
		var btn := Button.new()
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.focus_mode = Control.FOCUS_NONE
		btn.text = title
		btn.add_theme_font_size_override("font_size", 11)
		btn.add_theme_stylebox_override("normal", btn_normal)
		btn.add_theme_stylebox_override("hover", btn_hover)
		btn.add_theme_stylebox_override("pressed", btn_hover)
		btn.pressed.connect(_on_zone_button_pressed.bind(zid))
		zone_list_vb.add_child(btn)
		_zone_buttons[zid] = btn

	_populate_bunker_metadata()


func _populate_bunker_metadata() -> void:
	var bunker := _data_loader.get_bunker_core()
	var gates := _data_loader.get_gates()
	var fixture: Dictionary = bunker.get("miniature_consumer_fixture", {})
	var ce: Dictionary = fixture.get("constructionEnergy", {})
	var vte: Dictionary = fixture.get("verticalTransportEnergy", {})
	var quantities: Dictionary = fixture.get("quantities", {})
	var conc: Dictionary = quantities.get("concrete", {})
	var deferred := _data_loader.get_deferred_sites()

	var lines: Array = []
	lines.append("[b]Fixture Kind:[/b] %s  |  [b]Internal (m):[/b] %s  |  [b]Levels:[/b] %d" % [
		str(bunker.get("fixture_kind", "")),
		str(bunker.get("internal_m", [])),
		int(bunker.get("level_count", 3)),
	])
	lines.append("[b]Invariants:[/b] habitable=%s, non_habitable=%s, construction_blocked=%s, construction_authorized=%s, physical_validation_performed=%s, habitat_daily_operating_demand_included=%s, sustainability=%s" % [
		str(bunker.get("habitable", false)),
		str(bunker.get("non_habitable", true)),
		str(bunker.get("construction_blocked", true)),
		str(bunker.get("construction_authorized", false)),
		str(bunker.get("physical_validation_performed", false)),
		str(bunker.get("habitat_daily_operating_demand_included", false)),
		str(bunker.get("sustainability", "not_assessed")),
	])
	lines.append("[b]Diorama Scale Note:[/b] %s" % str(bunker.get("diorama_scale_note", "")))
	lines.append("[b]Bookkeeping Note:[/b] %s" % str(bunker.get("bookkeeping_note", "")))
	lines.append("[b]Bookkeeping Levels (from docs/multi-level-bunker.md):[/b]")
	for lvl_var in bunker.get("bookkeeping_levels", []):
		if typeof(lvl_var) == TYPE_DICTIONARY:
			var lvl: Dictionary = lvl_var
			lines.append("  • Level %d — %s: %s" % [
				int(lvl.get("level_index", 0)),
				str(lvl.get("label", "")),
				str(lvl.get("what_label_is_not", "")),
			])

	lines.append("[b]Embedded Miniature Fixture (%s):[/b]" % str(fixture.get("exportId", "")))
	lines.append("  • Gross concrete volume (synthetic arithmetic only): %s m3" % str(conc.get("grossVolume_m3", 0.0)))
	lines.append("  • Construction energy modeled-only subtotal: %s kWh (projectEnergyEstimateAvailable=%s; unknown fleets=%s, unknown work packages=%s)" % [
		str(ce.get("modeledOnlySubtotal_kWh", 0.0)),
		str(ce.get("projectEnergyEstimateAvailable", false)),
		str(ce.get("unknownFleetIds", [])),
		str(ce.get("unknownWorkPackageIds", [])),
	])
	lines.append("  • Vertical transport energy modeled-only total: %s kWh (excluded from construction subtotal)" % str(vte.get("modeledOnlyTotal_kWh", 0.0)))
	lines.append("[b]Human Authority Gates:[/b] resolved=%d, unresolved=%d (all_unresolved=%s)" % [
		int(gates.get("resolved_count", 0)),
		int(gates.get("unresolved_count", 15)),
		str(gates.get("all_unresolved", true)),
	])
	lines.append("  • BG-001..015 remain UNRESOLVED (BG-001, BG-002 present in miniature fixture).")

	if not deferred.is_empty() and typeof(deferred[0]) == TYPE_DICTIONARY:
		var d0: Dictionary = deferred[0]
		lines.append("  • Deferred site: %s (%s) — %s" % [
			str(d0.get("site_id", "")),
			str(d0.get("status", "")),
			str(d0.get("reason", "")),
		])

	lines.append("[b]Honesty Notice:[/b] %s" % str(_data_loader.scene_data.get("honesty_notice", "")))
	_metadata_text.text = "\n".join(PackedStringArray(lines))


func select_site(site_id: String) -> void:
	var site := _data_loader.get_site_by_id(site_id)
	if site.is_empty():
		return
	_active_site_id = site_id
	var idx := _site_ids.find(site_id)
	if idx >= 0 and _site_dropdown.selected != idx:
		_site_dropdown.select(idx)

	_bunker_builder.apply_site(site)
	_refresh_site_panel(site)
	_refresh_zone_buttons(site)
	_refresh_zone_detail()
	if _data_loader.has_overlay:
		_populate_overlay_panel()
	_sync_web_bridge(false)


func select_zone(zone_id: String) -> void:
	var zone := _data_loader.get_zone_by_id(zone_id)
	if zone.is_empty():
		return
	_selected_zone_id = zone_id
	_bunker_builder.highlight_zone(zone_id)

	var site := _data_loader.get_site_by_id(_active_site_id)
	if not site.is_empty():
		_refresh_zone_buttons(site)
	_refresh_zone_detail()
	_sync_web_bridge(false)


func set_camera_mode(mode: String) -> void:
	_camera_controller.set_camera_mode(mode)


func toggle_metadata() -> void:
	set_metadata_open(not _metadata_open)


func set_metadata_open(open: bool) -> void:
	_metadata_open = open
	if _metadata_open and _overlay_open:
		_overlay_open = false
		if _overlay_modal != null:
			_overlay_modal.visible = false
	if _metadata_overlay != null:
		_metadata_overlay.visible = _metadata_open
	_sync_web_bridge(false)


func toggle_overlay() -> void:
	if _data_loader == null or not _data_loader.has_overlay:
		set_overlay_open(false)
		return
	set_overlay_open(not _overlay_open)


func set_overlay_open(open: bool) -> void:
	if _data_loader == null or not _data_loader.has_overlay:
		_overlay_open = false
	else:
		_overlay_open = open
	if _overlay_open and _metadata_open:
		_metadata_open = false
		if _metadata_overlay != null:
			_metadata_overlay.visible = false
	if _overlay_modal != null:
		_overlay_modal.visible = _overlay_open
	if _overlay_open:
		_populate_overlay_panel()
	_sync_web_bridge(false)


func _populate_overlay_panel() -> void:
	if _overlay_text == null or _data_loader == null or not _data_loader.has_overlay:
		return
	var ov: Dictionary = _data_loader.get_overlay_data()
	var alloc_v4: Dictionary = _data_loader.get_overlay_allocator()
	var ds: Dictionary = _data_loader.get_overlay_deep_space_trade()
	var bus_sum: Dictionary = _data_loader.get_overlay_bus_summary()
	var active_ov: Dictionary = _data_loader.get_overlay_site_by_id(_active_site_id)
	var is_v2: bool = _data_loader.is_overlay_v2()

	if _overlay_title_label != null:
		if is_v2:
			_overlay_title_label.text = "SETTLEMENT-007 TRADE STUDY, TRANSIENT BUS & VIRTUAL-CELL OVERLAY (SYNTHETIC)"
		else:
			_overlay_title_label.text = "SETTLEMENT-006 TRADE STUDY & LEAST-DISPLACEMENT ALLOCATOR v4 OVERLAY (SYNTHETIC)"

	var lines: Array = []
	lines.append("[color=#fbbf24][b]STANDING BOUNDARIES (%s):[/b] non_habitable=%s | habitability_assessed=%s | physical_flight_ready=%s | sustainability=%s | %s[/color]" % [
		str(ov.get("scenario_id", "settlement-006")),
		str(ov.get("non_habitable", true)),
		str(ov.get("habitability_assessed", false)),
		str(ov.get("physical_flight_ready", false)),
		str(ov.get("sustainability", "not_assessed")),
		str(ov.get("gates_status", "BG-001..015 UNRESOLVED")),
	])

	if not active_ov.is_empty():
		var ab: Dictionary = active_ov.get("allocator_baseline", {})
		lines.append("\n[color=#7dd3fc][b]ACTIVE SITE TRADE SNAPSHOT — %s (%s)[/b][/color]" % [
			str(active_ov.get("title", _active_site_id)),
			_active_site_id,
		])
		lines.append("  • Allocator %s (stationary-first): demand=%s h/wk, auto=%s, crew=%s (auto_frac=%s) | humanoid=%s (legacy std=%s), fab_bay=%s h/wk" % [
			str(alloc_v4.get("allocator_version", "v4")),
			str(ab.get("total_demand_hours", "")),
			str(ab.get("automated_hours", "")),
			str(ab.get("crew_hours", "")),
			str(ab.get("automation_fraction", "")),
			str(ab.get("humanoid_hours", "")),
			str(ab.get("legacy_standard_humanoid_hours", "")),
			str(ab.get("fabrication_bay_hours", "")),
		])
		lines.append("  • Charging saved vs legacy standard (base / targeted / full): %s / %s / %s kWh/wk | targeted relief added: +%s h/wk" % [
			str(ab.get("baseline_charging_saved_vs_legacy_kwh_per_week", "0")),
			str(ab.get("targeted_charging_saved_vs_legacy_kwh_per_week", "0")),
			str(ab.get("full_charging_saved_vs_legacy_kwh_per_week", "0")),
			str(ab.get("targeted_relief_added_hours", "0")),
		])
		var bus_var: Variant = active_ov.get("bus_closure", null)
		if typeof(bus_var) == TYPE_DICTIONARY:
			var bus: Dictionary = bus_var
			lines.append("  • 6-Habitat Bus Closure (+8%% thermal): adj_demand=%s kWh/d, coupled_deficit=%s kWh/d (+%s kWh/d thermal) -> %s kWe inc (%s kWe post-4.0 LED; LED 4.0 closes %s%%)" % [
				str(bus.get("adjusted_demand_kwh_per_day", "")),
				str(bus.get("coupled_deficit_kwh_per_day", "")),
				str(bus.get("thermal_overhead_kwh_per_day", "")),
				str(bus.get("coupled_incremental_continuous_kwe", "")),
				str(bus.get("post_led_4p0_incremental_continuous_kwe", "")),
				str(bus.get("led_4p0_deficit_closed_pct", "")),
			])
			lines.append("  • Dark-period storage (%sh): %s kg Li-ion | Primary arch: [code]%s[/code]" % [
				str(bus.get("dark_period_hours", "")),
				str(bus.get("dark_period_li_ion_pack_mass_kg", "")),
				str(bus.get("primary_generation_architecture", "")),
			])
		var tb_site_var: Variant = active_ov.get("transient_bus_storage", null)
		if typeof(tb_site_var) == TYPE_DICTIONARY:
			var tbs: Dictionary = tb_site_var
			var hyb_rng: Array = tbs.get("hybrid_20_to_30kwe_li_ion_mass_range_kg", [])
			var hyb_str := "%s..%s kg" % [str(hyb_rng[0]), str(hyb_rng[1])] if hyb_rng.size() >= 2 else "n/a"
			lines.append("  • Transient Bus Dispatch (%sh cycle): pure PV=%s kg (+%s%% vs s006 static) | hybrid 20-30 kWe=%s | 43 kWe fission 48h failover=%s kg" % [
				str(tbs.get("cycle_hours", "")),
				str(tbs.get("transient_pure_pv_li_ion_pack_mass_kg", "")),
				str(tbs.get("transient_pure_pv_penalty_vs_s6_static_pct", "")),
				hyb_str,
				str(tbs.get("fission_43kwe_48h_failover_li_ion_kg", "")),
			])

	lines.append("\n[color=#7dd3fc][b]1. 6-HABITAT SHARED ELECTRICAL BUS CLOSURE (+8% Thermal Coupling)[/b][/color]")
	lines.append("  • %s" % str(bus_sum.get("key_takeaway", "")))
	for s_var in ov.get("sites", []):
		if typeof(s_var) != TYPE_DICTIONARY:
			continue
		var sdict: Dictionary = s_var
		var b_var: Variant = sdict.get("bus_closure", null)
		if typeof(b_var) != TYPE_DICTIONARY:
			continue
		var bdict: Dictionary = b_var
		if not bool(bdict.get("is_enclosed_habitat", false)):
			continue
		lines.append("  • [b]%s[/b]: deficit %s kWh/d -> %s kWe inc (%s kWe @ 4.0 LED) | battery %s kg | %s" % [
			str(sdict.get("site_id", "")),
			str(bdict.get("coupled_deficit_kwh_per_day", "")),
			str(bdict.get("coupled_incremental_continuous_kwe", "")),
			str(bdict.get("post_led_4p0_incremental_continuous_kwe", "")),
			str(bdict.get("dark_period_li_ion_pack_mass_kg", "")),
			str(bdict.get("primary_generation_architecture", "")),
		])

	lines.append("\n[color=#7dd3fc][b]2. DEEP-SPACE RADIATOR & O2 CLOSURE TRADE (physical_flight_ready=%s)[/b][/color]" % str(ds.get("physical_flight_ready", false)))
	var pr_range: Array = ds.get("passive_delta_dry_mass_range_kg", [])
	var pr_range_str := "%s..%s kg" % [str(pr_range[0]), str(pr_range[1])] if pr_range.size() >= 2 else "n/a"
	lines.append("  • Passive 290 K radiator dominates vapor-compression heat pumps across all sinks (%s): delta dry mass %s (0 kW compressor); augmented heat=%s kW." % [
		str(ds.get("passive_290k_dominates_heat_pump", true)),
		pr_range_str,
		str(ds.get("active_14_repo_augmented_heat_load_kw", "")),
	])
	for pc_var in ds.get("passive_cases", []):
		if typeof(pc_var) == TYPE_DICTIONARY:
			var pc: Dictionary = pc_var
			lines.append("    - T_sink=%s K: A_req(+L4)=%s m2, margin@50m2=%s kW, delta_m@10kg/m2=%s kg (%s%% m_dry)" % [
				str(pc.get("sink_temperature_k", "")),
				str(pc.get("augmented_required_area_m2", "")),
				str(pc.get("augmented_margin_at_50m2_kw", "")),
				str(pc.get("augmented_delta_dry_mass_10kg_m2_kg", "")),
				str(pc.get("augmented_delta_dry_mass_10kg_m2_pct_of_m_dry", "")),
			])
	lines.append("  • O2 Closure: CO2 stoichiometric ceiling=%s%% | water-matched breakeven=%s%% O2 (%s d) | tank-only alt=%s kg dry (%s kg wet @ 450s/3.2km/s)" % [
		str(ds.get("o2_stoichiometric_ceiling_pct", "")),
		str(ds.get("o2_water_matched_breakeven_pct", "")),
		str(ds.get("o2_water_matched_endurance_days", "")),
		str(ds.get("tank_only_extra_dry_mass_kg", "")),
		str(ds.get("tank_only_hydrolox_3p2kms_wet_mass_kg", "")),
	])

	var inv: Dictionary = alloc_v4.get("stationary_first_invariants", {})
	var lon: Dictionary = alloc_v4.get("longevity_summary", {})
	lines.append("\n[color=#7dd3fc][b]3. LEAST-DISPLACEMENT ALLOCATOR %s (%s)[/b][/color]" % [
		str(alloc_v4.get("allocator_version", "v4")),
		str(alloc_v4.get("primary_tie_break_mode", "")),
	])
	lines.append("  • %d active repos, %d sites, %d units, 0 unallocated | zero fab->hum displacement=%s | fab_bay invariant=%s h/wk | humanoid targeted/full=%s h/wk" % [
		int(alloc_v4.get("active_repo_count", 14)),
		int(alloc_v4.get("site_count", 9)),
		int(alloc_v4.get("task_unit_count", 283)),
		str(inv.get("zero_fabrication_bay_to_humanoid_displacement", true)),
		str(inv.get("fabrication_bay_invariant_hours_per_week", "")),
		str(inv.get("humanoid_targeted_and_full_hours_per_week", "")),
	])
	for sc_var in alloc_v4.get("legacy_comparison_scenarios", []):
		if typeof(sc_var) == TYPE_DICTIONARY:
			var sc: Dictionary = sc_var
			lines.append("    - %s: hum %s (std %s), fab %s (std %s), saved [b]%s kWh/wk[/b] (crew delta %s)" % [
				str(sc.get("scenario_name", "")),
				str(sc.get("primary_humanoid_hours", "")),
				str(sc.get("legacy_standard_humanoid_hours", "")),
				str(sc.get("primary_fabrication_bay_hours", "")),
				str(sc.get("legacy_standard_fabrication_bay_hours", "")),
				str(sc.get("charging_saved_vs_legacy_kwh_per_week", "")),
				str(sc.get("crew_hours_delta", "0")),
			])
	lines.append("  • Longevity Coverage: %d links (%d pending, %d reviewed, %d NA) | %d/12 hallmarks (%d non-thin, %d thin, %d E4)" % [
		int(lon.get("unique_link_count", 39)),
		int(lon.get("owner_review_pending_count", 34)),
		int(lon.get("owner_reviewed_count", 0)),
		int(lon.get("owner_review_not_applicable_count", 5)),
		int(lon.get("covered_hallmark_count", 12)),
		int(lon.get("non_thin_hallmark_count", 7)),
		int(lon.get("thin_hallmark_count", 5)),
		int(lon.get("e4_claimed_hallmark_count", 0)),
	])

	if is_v2:
		var pb: Dictionary = _data_loader.get_overlay_pyrolysis_bosch_trade()
		if not pb.is_empty():
			lines.append("\n[color=#7dd3fc][b]4. DEEP-SPACE >50%% O2 PYROLYSIS / PPA / BOSCH TRADE (settlement-007, physical_flight_ready=%s)[/b][/color]" % [
				str(pb.get("physical_flight_ready", false)),
			])
			lines.append("  • Water-matched %s%% O2: partial PPA (f_PPA=%s%%) achieves 0 kg solid C at %s kg dry mass @50K (vs %s kg tank-only; beats_tank=%s); Mode A deposits %s kg/180d C." % [
				str(pb.get("water_matched_o2_recovery_pct", "")),
				str(pb.get("water_matched_partial_ppa_ch4_split_pct", "")),
				str(pb.get("water_matched_partial_ppa_50k_dry_mass_258d_kg", "")),
				str(pb.get("s6_tank_only_50pct_extra_dry_mass_258d_kg", "")),
				str(pb.get("water_matched_partial_ppa_beats_tank_only_258d_50k", true)),
				str(pb.get("water_matched_mode_a_solid_c_180d_kg", "")),
			])
			lines.append("  • Full PPA caps at %s%% O2; %s%% CO2 ceiling (PPA feasible=%s) forces solid C: Mode A %s kg/180d or Bosch %s kg/180d (%d regimes, %d feasible / %d infeasible)." % [
				str(pb.get("ppa_max_o2_recovery_pct", "")),
				str(pb.get("co2_stoichiometric_ceiling_pct", "")),
				str(pb.get("co2_ceiling_ppa_feasible", false)),
				str(pb.get("co2_ceiling_mode_a_solid_c_180d_kg", "")),
				str(pb.get("co2_ceiling_mode_b_solid_c_180d_kg", "")),
				int(pb.get("regime_count", 6)),
				int(pb.get("feasible_case_count", 14)),
				int(pb.get("infeasible_case_count", 2)),
			])
			for reg_var in pb.get("regimes", []):
				if typeof(reg_var) == TYPE_DICTIONARY:
					var reg: Dictionary = reg_var
					lines.append("    - %s (%s%% O2): alpha=%s%%, f_PPA=%s%%, PPA_feasible=%s, endurance=%s d" % [
						str(reg.get("regime_id", "")),
						str(reg.get("o2_recovery_pct", "")),
						str(reg.get("required_ch4_h2_recovery_pct_alpha", "")),
						str(reg.get("required_ppa_ch4_split_pct", "")),
						str(reg.get("ppa_stoichiometrically_feasible", false)),
						str(reg.get("coupled_transit_endurance_days", "")),
					])

		var tb: Dictionary = _data_loader.get_overlay_transient_bus_trade()
		if not tb.is_empty():
			lines.append("\n[color=#7dd3fc][b]5. MOON (708h) & MARS (720h) TRANSIENT FISSION-VS-HYBRID BUS STORAGE (habitability_assessed=%s)[/b][/color]" % [
				str(tb.get("habitability_assessed", false)),
			])
			lines.append("  • Hourly shared_bus.dispatch() across %d sites (%d cases, %d shortfall stress cases; %d womb interface scenarios)." % [
				int(tb.get("site_count", 2)),
				int(tb.get("total_dispatch_case_count", 26)),
				int(tb.get("nonzero_shortfall_case_count", 8)),
				int(tb.get("womb_interface_scenario_count", 28)),
			])
			for ts_var in tb.get("sites", []):
				if typeof(ts_var) == TYPE_DICTIONARY:
					var ts: Dictionary = ts_var
					var hr: Array = ts.get("hybrid_20_to_30kwe_li_ion_mass_range_kg", [])
					var hr_str := "%s..%s kg" % [str(hr[0]), str(hr[1])] if hr.size() >= 2 else "n/a"
					lines.append("    - [b]%s[/b] (%sh): s006 static %s kg -> transient PV %s kg (+%s%%) | hybrid 20-30 kWe %s | 43 kWe fission 48h failover %s kg (N+1 %s kg)" % [
						str(ts.get("site_id", "")),
						str(ts.get("cycle_hours", "")),
						str(ts.get("s6_static_li_ion_pack_mass_kg", "")),
						str(ts.get("transient_pure_pv_li_ion_pack_mass_kg", "")),
						str(ts.get("transient_pure_pv_penalty_vs_s6_static_pct", "")),
						hr_str,
						str(ts.get("fission_43kwe_48h_failover_li_ion_kg", "")),
						str(ts.get("fission_43kwe_n_plus_1_li_ion_kg", "")),
					])

		var vc: Dictionary = _data_loader.get_overlay_virtual_cell_readiness()
		if not vc.is_empty():
			var doms: Dictionary = vc.get("domain_coverage", {})
			var d_reg: Dictionary = doms.get("regenerative_anti_aging", {})
			var d_bio: Dictionary = doms.get("bioprinting", {})
			var d_cos: Dictionary = doms.get("cosmetic_hair_iris_mouth", {})
			lines.append("\n[color=#7dd3fc][b]6. VIRTUAL-CELL ADAPTER READINESS (CAP=%s)[/b][/color]" % [
				str(vc.get("evidence_depth_cap", "in_silico_or_synthetic_only")),
			])
			lines.append("  • %d dry-run hooks across %d repos & %d/9 canonical adapters (all_9=%s) | wet_lab_required=%s | clinical_authorized=%s | empirical_links_added=%d" % [
				int(vc.get("total_hook_count", 35)),
				int(vc.get("populated_repo_count", 6)),
				int(vc.get("canonical_adapter_covered_count", 9)),
				str(vc.get("all_9_canonical_adapters_covered", true)),
				str(vc.get("all_wet_lab_validation_required", true)),
				str(vc.get("clinical_or_therapeutic_authorized", false)),
				int(vc.get("counted_toward_empirical_longevity_links", 0)),
			])
			lines.append("  • Domains: regenerative/anti-aging (%d repos, %d hooks), bioprinting (%d repo, %d hooks), cosmetic hair/iris/mouth (%d repos, %d hooks) | epigenetic_alterations locked at [code]%s[/code]." % [
				int(d_reg.get("repo_count", 3)),
				int(d_reg.get("hook_count_non_disjoint", 17)),
				int(d_bio.get("repo_count", 1)),
				int(d_bio.get("hook_count_non_disjoint", 4)),
				int(d_cos.get("repo_count", 3)),
				int(d_cos.get("hook_count_non_disjoint", 23)),
				str(vc.get("epigenetic_alterations_locked_depth", "E1_in_vitro_or_correlative")),
			])
			lines.append("  • Adapters: %s" % _join_str_list(vc.get("canonical_adapters", [])))

	lines.append("\n[b]Disclaimer:[/b] %s" % str(ov.get("disclaimer", "")))
	_overlay_text.text = "\n".join(PackedStringArray(lines))


func _refresh_site_panel(site: Dictionary) -> void:
	var app_counts: Dictionary = site.get("applicability_counts", {})
	var sum_counts: Dictionary = site.get("summary_counts", {})
	_site_header_label.text = "%s (%s)\nTier: %s  |  Gravity: %s g\nAtm: %s  |  Resupply: %s\nPrimary Bottleneck: %s\nRepos (App/Lim/NA): %d/%d/%d  |  Res (S/D/U): %d/%d/%d" % [
		str(site.get("title", "")),
		_active_site_id,
		str(site.get("tier", "")),
		str(site.get("gravity_g", 0.0)),
		str(site.get("atmosphere_mode", "")),
		str(site.get("resupply_mode", "")),
		str(site.get("primary_bottleneck", "")),
		int(app_counts.get("applicable", 0)),
		int(app_counts.get("limited_envelope", 0)),
		int(app_counts.get("not_applicable", 0)),
		int(sum_counts.get("surplus_count", 0)),
		int(sum_counts.get("deficit_count", 0)),
		int(sum_counts.get("unassessed_resource_count", 0)),
	]

	for child in _resource_grid.get_children():
		child.queue_free()

	_add_grid_cell("Resource", Color(0.75, 0.85, 0.98, 1.0), true, true)
	_add_grid_cell("Supply", Color(0.75, 0.85, 0.98, 1.0), true, false)
	_add_grid_cell("Demand", Color(0.75, 0.85, 0.98, 1.0), true, false)
	_add_grid_cell("Net", Color(0.75, 0.85, 0.98, 1.0), true, false)

	var resources: Dictionary = site.get("resources", {})
	for res_var in _data_loader.get_resource_order():
		var res_id := str(res_var)
		var entry: Dictionary = resources.get(res_id, {})
		var status := str(entry.get("status", "not_assessed"))
		var net_val := float(entry.get("net", 0.0))
		var sup_val := float(entry.get("supply_total", 0.0))
		var dem_val := float(entry.get("demand_total", 0.0))
		var has_gaps := bool(entry.get("has_unassessed_gaps", false))

		var net_color := Color(0.70, 0.76, 0.84, 1.0)
		if status == "deficit":
			net_color = Color(0.98, 0.45, 0.38, 1.0)
		elif status == "surplus_or_balanced":
			net_color = Color(0.32, 0.86, 0.54, 1.0)

		var label_str := str(RESOURCE_SHORT_LABELS.get(res_id, res_id))
		if has_gaps:
			label_str += " *"

		_add_grid_cell(label_str, Color(0.88, 0.92, 0.97, 1.0), false, true)
		_add_grid_cell(_format_num(sup_val), Color(0.80, 0.86, 0.92, 1.0), false, false)
		_add_grid_cell(_format_num(dem_val), Color(0.80, 0.86, 0.92, 1.0), false, false)
		_add_grid_cell(_format_signed_num(net_val), net_color, true, false)

	var diag: Dictionary = site.get("scaling_diagnostic", {})
	_scaling_label.text = "* Unassessed contributor gaps retained as null (never imputed).\nDiagnostic single-module ceiling ratio: elec=%s, water=%s, floor=%s modules. %s" % [
		_diag_val(diag, "electricity_modules_needed"),
		_diag_val(diag, "water_modules_needed"),
		_diag_val(diag, "floor_modules_needed"),
		str(diag.get("note", "")),
	]


func _diag_val(diag: Dictionary, key: String) -> String:
	var val: Variant = diag.get(key, null)
	if val == null:
		return "not_assessed"
	return str(val)


func _add_grid_cell(text: String, color: Color, _highlight: bool, expand_left: bool) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", 11)
	lbl.add_theme_color_override("font_color", color)
	if expand_left:
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else:
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_resource_grid.add_child(lbl)


func _refresh_zone_buttons(site: Dictionary) -> void:
	var site_zones: Dictionary = site.get("zones", {})
	for zid_var in _zone_ids:
		var zid := str(zid_var)
		var btn := _zone_buttons.get(zid, null) as Button
		if btn == null:
			continue
		var zone := _data_loader.get_zone_by_id(zid)
		var zstate: Dictionary = site_zones.get(zid, {})
		var vstatus := str(zstate.get("visual_status", "not_applicable"))
		var badge := str(STATUS_BADGES.get(vstatus, "[?]"))
		var prefix := ">> " if zid == _selected_zone_id else ""
		btn.text = "%s%s %s" % [prefix, badge, str(zone.get("title", zid))]
		var col := Color.html(str(STATUS_HEX.get(vstatus, "#94a3b8")))
		if zid == _selected_zone_id:
			col = Color(1.0, 0.93, 0.55, 1.0)
		btn.add_theme_color_override("font_color", col)
		btn.add_theme_color_override("font_hover_color", col.lightened(0.15))
		btn.add_theme_color_override("font_pressed_color", col)


func _join_str_list(items: Array) -> String:
	if items.is_empty():
		return "none"
	var parts := PackedStringArray()
	for item in items:
		parts.append(str(item))
	return ", ".join(parts)


func _refresh_zone_detail() -> void:
	if _selected_zone_id.is_empty() or _active_site_id.is_empty():
		return
	var zone := _data_loader.get_zone_by_id(_selected_zone_id)
	var site := _data_loader.get_site_by_id(_active_site_id)
	if zone.is_empty() or site.is_empty():
		return
	var site_zones: Dictionary = site.get("zones", {})
	var zstate: Dictionary = site_zones.get(_selected_zone_id, {})
	var vstatus := str(zstate.get("visual_status", "not_applicable"))
	var color_hex := str(STATUS_HEX.get(vstatus, "#94a3b8"))

	var repos: Array = zone.get("repos", [])
	var supplied: Dictionary = zstate.get("supplied_resources", {})
	var demanded: Dictionary = zstate.get("demanded_resources", {})

	var lines: Array = []
	lines.append("[b]%s[/b] ([code]%s[/code])" % [str(zone.get("title", "")), _selected_zone_id])
	lines.append("[color=%s][b]Status: %s[/b][/color]  |  App: %s" % [color_hex, vstatus, str(zstate.get("applicability", ""))])
	lines.append("[i]%s[/i]" % str(zstate.get("visual_status_reason", "")))
	lines.append("[b]Class:[/b] %s  |  [b]Entries:[/b] %d assessed, %d unassessed" % [
		str(zone.get("participation_class", "")),
		int(zstate.get("assessed_entry_count", 0)),
		int(zstate.get("not_assessed_entry_count", 0)),
	])
	lines.append("[b]Repos:[/b] %s" % _join_str_list(repos))

	if not supplied.is_empty():
		lines.append("[b]Supplied here:[/b]")
		for rkey in supplied.keys():
			var rentry: Dictionary = supplied[rkey]
			lines.append("  + %s: %s (%s)" % [
				str(rkey),
				_format_num(float(rentry.get("value", 0.0))),
				str(rentry.get("site_status", "")),
			])

	if not demanded.is_empty():
		lines.append("[b]Demanded here:[/b]")
		for rkey in demanded.keys():
			var rentry: Dictionary = demanded[rkey]
			lines.append("  - %s: %s (%s)" % [
				str(rkey),
				_format_num(float(rentry.get("value", 0.0))),
				str(rentry.get("site_status", "")),
			])

	var provided: Array = zone.get("services_provided", [])
	var needed: Array = zone.get("services_needed", [])
	lines.append("[b]Services Provided:[/b] %s" % _join_str_list(provided))
	lines.append("[b]Services Needed:[/b] %s" % _join_str_list(needed))

	_zone_detail_label.text = "\n".join(PackedStringArray(lines))


func _format_num(val: float) -> String:
	if absf(val) >= 1000.0:
		return "%.1f" % val
	if absf(val) >= 10.0:
		return "%.2f" % val
	return "%.3f" % val


func _format_signed_num(val: float) -> String:
	var prefix := "+" if val > 0.0 else ""
	return prefix + _format_num(val)


func _show_load_error(msg: String) -> void:
	if _zone_detail_label != null:
		_zone_detail_label.text = "[color=#f87171][b]Load Error:[/b] %s[/color]" % msg


func _on_site_dropdown_selected(index: int) -> void:
	if index >= 0 and index < _site_ids.size():
		select_site(str(_site_ids[index]))


func _on_zone_button_pressed(zone_id: String) -> void:
	select_zone(zone_id)


func _on_zone_clicked(zone_id: String) -> void:
	select_zone(zone_id)


func _on_camera_mode_changed(mode_name: String) -> void:
	if _mode_btn != null:
		var label_mode := "Orbit" if mode_name == "orbit" else "Walk"
		_mode_btn.text = "Mode: %s [Tab]" % label_mode
	_sync_web_bridge(false)


func _build_bridge_state() -> Dictionary:
	var site := _data_loader.get_site_by_id(_active_site_id)
	var site_zones: Dictionary = site.get("zones", {}) if not site.is_empty() else {}
	var zstate: Dictionary = site_zones.get(_selected_zone_id, {})
	var deferred_ids: Array = []
	for d in _data_loader.get_deferred_sites():
		if typeof(d) == TYPE_DICTIONARY:
			deferred_ids.append(str((d as Dictionary).get("site_id", "")))
	var gates := _data_loader.get_gates()

	return {
		"ready": _ready_flag,
		"loadError": _data_loader.load_error,
		"activeSite": _active_site_id,
		"activeSiteTitle": str(site.get("title", "")),
		"activeSiteTier": str(site.get("tier", "")),
		"selectedZone": _selected_zone_id,
		"selectedZoneVisualStatus": str(zstate.get("visual_status", "")),
		"cameraMode": _camera_controller.camera_mode,
		"metadataOpen": _metadata_open,
		"overlayAvailable": _data_loader.has_overlay,
		"overlayOpen": _overlay_open,
		"overlayVersion": _data_loader.overlay_version,
		"overlaySchema": _data_loader.overlay_schema,
		"siteCount": _site_ids.size(),
		"zoneCount": _zone_ids.size(),
		"deferredSites": deferred_ids,
		"sustainability": str(_data_loader.scene_data.get("sustainability", "not_assessed")),
		"bunkerGatesResolved": int(gates.get("resolved_count", 0)),
		"bunkerGatesUnresolved": int(gates.get("unresolved_count", 15)),
	}


func _sync_web_bridge(register_callbacks: bool) -> void:
	if not OS.has_feature("web"):
		return

	var state_json := JSON.stringify(_build_bridge_state())
	JavaScriptBridge.eval(
		"window.__HABITAT_WALKTHROUGH__ = Object.assign(window.__HABITAT_WALKTHROUGH__ || {}, %s);" % state_json,
		true
	)

	if register_callbacks:
		var js_obj: JavaScriptObject = JavaScriptBridge.get_interface("__HABITAT_WALKTHROUGH__")
		if js_obj != null:
			var cb_site := JavaScriptBridge.create_callback(_on_js_select_site)
			var cb_zone := JavaScriptBridge.create_callback(_on_js_select_zone)
			var cb_mode := JavaScriptBridge.create_callback(_on_js_set_camera_mode)
			var cb_reset := JavaScriptBridge.create_callback(_on_js_reset_view)
			var cb_meta := JavaScriptBridge.create_callback(_on_js_toggle_metadata)
			var cb_overlay := JavaScriptBridge.create_callback(_on_js_toggle_overlay)
			_js_callbacks = [cb_site, cb_zone, cb_mode, cb_reset, cb_meta, cb_overlay]
			js_obj.selectSite = cb_site
			js_obj.selectZone = cb_zone
			js_obj.setCameraMode = cb_mode
			js_obj.resetView = cb_reset
			js_obj.toggleMetadata = cb_meta
			js_obj.toggleOverlay = cb_overlay


func _on_js_select_site(args: Array) -> void:
	if not args.is_empty():
		select_site(str(args[0]))


func _on_js_select_zone(args: Array) -> void:
	if not args.is_empty():
		select_zone(str(args[0]))


func _on_js_set_camera_mode(args: Array) -> void:
	if not args.is_empty():
		set_camera_mode(str(args[0]))


func _on_js_reset_view(_args: Array) -> void:
	_camera_controller.reset_view()


func _on_js_toggle_metadata(_args: Array) -> void:
	toggle_metadata()


func _on_js_toggle_overlay(_args: Array) -> void:
	toggle_overlay()
