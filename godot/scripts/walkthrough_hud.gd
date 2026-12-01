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
var _ready_flag: bool = false

var _ui_root: Control
var _site_dropdown: OptionButton
var _deferred_btn: Button
var _mode_btn: Button
var _metadata_btn: Button
var _zone_buttons: Dictionary = {}
var _zone_detail_label: RichTextLabel
var _site_header_label: Label
var _resource_grid: GridContainer
var _scaling_label: Label
var _metadata_overlay: ColorRect
var _metadata_text: RichTextLabel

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
	_populate_initial_controls()

	if not _site_ids.is_empty():
		select_site(str(_site_ids[0]))
	if not _zone_ids.is_empty():
		select_zone(str(_zone_ids[0]))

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
	if key_ev.keycode == KEY_ESCAPE and _metadata_open:
		set_metadata_open(false)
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
	legend_lbl.text = "Status: [OK] Surplus (Green) | [DEF] Deficit/Limited (Amber) | [EVD] Evidence-Only (Blue) | [N/A] Not Applicable (Gray)   ||   Controls: 1-7 Site | Drag Orbit/Look | Wheel Zoom | WASD Walk | Tab Mode | R Reset | M Bunker Fixture"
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
	if _metadata_overlay != null:
		_metadata_overlay.visible = _metadata_open
	_sync_web_bridge(false)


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
			_js_callbacks = [cb_site, cb_zone, cb_mode, cb_reset, cb_meta]
			js_obj.selectSite = cb_site
			js_obj.selectZone = cb_zone
			js_obj.setCameraMode = cb_mode
			js_obj.resetView = cb_reset
			js_obj.toggleMetadata = cb_meta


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
