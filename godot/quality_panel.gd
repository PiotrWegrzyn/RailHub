extends CanvasLayer
## Lets whoever looks at the trial pick how finely it is drawn (quality.gd). In the game this belongs in its menu.

const WALNUT := Color("4E3324")
const BRONZE := Color("A98057")
const CREAM := Color("EFE6DA")
const INK := Color("26231F")
const MUTED := Color("8A7562")
const BONE := Color("F4EADC")
const FONT: FontFile = preload("res://fonts/Bitter-Regular.ttf")
const BOLD: FontFile = preload("res://fonts/Bitter-Bold.ttf")
var quality: Node
var buttons := {}
var now := Label.new()


func _init(of: Node) -> void:
	quality = of
	layer = 2


func _ready() -> void:
	var panel := PanelContainer.new()
	var frame := _box(CREAM, 6, Vector2(16, 12))
	frame.shadow_color = Color(0, 0, 0, 0.35)
	frame.shadow_size = 14
	frame.shadow_offset = Vector2(4, 6)
	panel.add_theme_stylebox_override("panel", frame)
	add_child(panel)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 8)
	panel.add_child(rows)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	rows.add_child(row)
	var title := _written(Label.new(), "Picture", BOLD, INK)
	title.custom_minimum_size.x = 100
	row.add_child(title)
	for name_: String in [quality.AUTO] + quality.LEVELS:
		var button: Button = _written(Button.new(), name_.capitalize(), FONT, INK)
		button.toggle_mode = true
		button.focus_mode = Control.FOCUS_NONE
		for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
			button.add_theme_stylebox_override(state, _box(WALNUT if state.ends_with("pressed") else CREAM, 4, Vector2(14, 5)))
		for state: String in ["font_pressed_color", "font_hover_pressed_color"]:
			button.add_theme_color_override(state, BONE)
		button.add_theme_color_override("font_hover_color", BRONZE)
		button.pressed.connect(quality.pick.bind(name_))
		buttons[name_] = button
		row.add_child(button)
	rows.add_child(_written(now, "", FONT, MUTED))
	panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 24)
	panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	quality.changed.connect(_tell)
	var clock := Timer.new()
	clock.wait_time = 0.5
	clock.autostart = true
	clock.timeout.connect(_tell)
	add_child(clock)
	_tell()


func _tell() -> void:
	for name_: String in buttons:
		buttons[name_].set_pressed_no_signal(name_ == quality.picked)
	var lines := roundi(get_viewport().get_visible_rect().size.y * get_viewport().scaling_3d_scale)
	now.text = "%s now: %d lines, %d frames a second" % [quality.level.capitalize(), lines, Engine.get_frames_per_second()]


func _written(what: Control, text: String, font: FontFile, colour: Color) -> Control:
	what.set("text", text)
	what.add_theme_font_override("font", font)
	what.add_theme_font_size_override("font_size", 22)
	what.add_theme_color_override("font_color", colour)
	return what


func _box(fill: Color, round_: int, margin: Vector2) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = BRONZE
	box.set_border_width_all(2)
	box.set_corner_radius_all(round_)
	box.content_margin_left = margin.x
	box.content_margin_right = margin.x
	box.content_margin_top = margin.y
	box.content_margin_bottom = margin.y
	return box
