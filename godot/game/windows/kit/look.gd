## How everything in the windows looks: the letters, the plates buttons and fields are made of, and
## the theme every window is drawn in, made once when first asked for.
extends RefCounted

const Palette := preload("palette.gd")

const BODY := 15
const SMALL := 13
const TINY := 11
const HEAD := 20
const ROUND := 30.0

static var _regular: FontVariation
static var _bold: FontVariation
static var _spaced: Dictionary = {}
static var _theme: Theme
static var _plates: Dictionary = {}


## The game's letters. A size counts from the top of the tallest to the foot of the lowest, as in the Python game
## (tools/godot/window_fonts.py), not the em Godot counts in other fonts.
static func regular() -> Font:
	if _regular == null:
		_regular = _cut("res://game/windows/fonts/Bitter-Regular.ttf")
	return _regular


static func bold() -> Font:
	if _bold == null:
		_bold = _cut("res://game/windows/fonts/Bitter-Bold.ttf")
	return _bold


## The regular or bold cut with room between its letters, as titles and section heads are set.
static func spaced(room: int, heavy := false) -> Font:
	var key := [room, heavy]
	if not _spaced.has(key):
		var cut := (bold() if heavy else regular()).duplicate() as FontVariation
		cut.spacing_glyph = room
		_spaced[key] = cut
	return _spaced[key]


## One cut of Bitter, with the icons behind it and the few letters it lacks.
static func _cut(path: String) -> FontVariation:
	var made := FontVariation.new()
	made.base_font = load(path)
	var behind: Array[Font] = [
		load("res://game/windows/fonts/fontawesome-webfont.ttf"),
		load("res://game/windows/fonts/DroidSans.ttf"),
	]
	made.fallbacks = behind
	return made


static func hex(colour: Color) -> String:
	return "#" + colour.to_html(false)


## A plate with a rim lit from above on a soft shadow, drawn once and stretched between its corners,
## sharp at every scale of the screen. `room` is what is left round the words on it.
static func plate(face_top: Color, face_foot: Color, rim_top: Color, rim_foot: Color, rounding := 9.0,
		rim := 1.6, shadow := 0.22, room := Vector2(13, 7), sunk := false, second := 0.0) -> StyleBoxTexture:
	var key := [face_top, face_foot, rim_top, rim_foot, rounding, rim, shadow, room, sunk, second]
	if _plates.has(key):
		return _plates[key]
	var pad := 4.0
	var side := maxf(2.0 * rounding + 8.0, 24.0)
	var whole := side + 2.0 * pad
	var svg := '<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s"><defs>' % [whole, whole, whole, whole]
	svg += '<linearGradient id="r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % [hex(rim_top), hex(rim_foot)]
	svg += '<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>' % [hex(face_top), hex(face_foot)]
	if shadow > 0.0:
		for ring in 4:
			var grow := 2.4 - ring * 0.8
			svg += _box(pad - grow, pad - grow + 1.4, side + 2.0 * grow, rounding + grow, "#2a1a0e", shadow / 4.0 * (1.0 + ring * 0.35))
	svg += _box(pad, pad, side, rounding, "url(#r)", 1.0)
	svg += _box(pad + rim, pad + rim, side - 2.0 * rim, rounding - rim, "url(#f)", 1.0)
	if second > 0.0:
		var inset := rim + 2.2
		svg += '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-opacity="0.75" stroke-width="%s"/>' % [
			pad + inset, pad + inset, side - 2.0 * inset, side - 2.0 * inset, rounding - inset, hex(rim_top), second]
	if sunk:
		svg += '<rect x="%s" y="%s" width="%s" height="1.6" rx="0.8" fill="#2a1a0e" fill-opacity="0.12"/>' % [pad + rounding * 0.6, pad + rim, side - rounding * 1.2]
	svg += "</svg>"
	var box := StyleBoxTexture.new()
	box.texture = DPITexture.create_from_string(svg)
	box.set_texture_margin_all(pad + rounding + 1.0)
	box.set_expand_margin_all(pad)
	box.content_margin_left = room.x
	box.content_margin_right = room.x
	box.content_margin_top = room.y
	box.content_margin_bottom = room.y
	_plates[key] = box
	return box


static func _box(x: float, y: float, side: float, rounding: float, fill: String, alpha: float) -> String:
	return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" fill-opacity="%s"/>' % [
		x, y, side, side, maxf(rounding, 0.0), fill, alpha]


## A flat box, for what lies in the page rather than stands on it.
static func flat(colour: Color, rounding := 5.0, rim := Palette.CLEAR, rim_width := 0, room := Vector2(8, 4)) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(int(rounding))
	box.border_color = rim
	box.set_border_width_all(rim_width)
	box.content_margin_left = room.x
	box.content_margin_right = room.x
	box.content_margin_top = room.y
	box.content_margin_bottom = room.y
	box.anti_aliasing_size = 0.6
	return box


static func theme() -> Theme:
	if _theme == null:
		_theme = _made_theme()
	return _theme


static func _made_theme() -> Theme:
	var t := Theme.new()
	t.default_font = regular()
	t.default_font_size = BODY
	t.set_color("font_color", "Label", Palette.INK)
	t.set_constant("line_spacing", "Label", 1)
	t.set_constant("separation", "HBoxContainer", 8)
	t.set_constant("separation", "VBoxContainer", 6)
	t.set_constant("h_separation", "GridContainer", 8)
	t.set_constant("v_separation", "GridContainer", 6)
	t.set_constant("h_separation", "HFlowContainer", 8)
	t.set_constant("v_separation", "HFlowContainer", 6)

	var cream := plate(Palette.FACE_HOVER, Color("F3ECE1"), Color("C9A277"), Color("8F6A45"))
	var cream_hover := plate(Color.WHITE, Color("FBF3E6"), Color("E0B988"), Color("A98057"), 9.0, 1.6, 0.3)
	var cream_down := plate(Color("E6D9C6"), Color("EFE4D4"), Color("8F6A45"), Color("C9A277"), 9.0, 1.6, 0.0, Vector2(13, 7), true)
	_button(t, "Button", "", cream, cream_hover, cream_down, Palette.INK, Palette.INK, Palette.MUTED)
	_button(t, "Main", "Button",
		plate(Palette.FACE_HOVER, Color("F3ECE1"), Color("CBA37A"), Color("8A6440"), 10.0, 2.6, 0.26, Vector2(16, 9), false, 0.9),
		plate(Color.WHITE, Color("FBF3E6"), Color("E6BF8E"), Color("A98057"), 10.0, 2.6, 0.34, Vector2(16, 9), false, 0.9),
		plate(Color("E6D9C6"), Color("EFE4D4"), Color("8A6440"), Color("CBA37A"), 10.0, 2.6, 0.0, Vector2(16, 9), true, 0.9),
		Palette.INK, Palette.INK, Palette.MUTED)
	_button(t, "Danger", "Button",
		plate(Color("B44836"), Color("97331F"), Color("D07A63"), Palette.CHERRY_DARK),
		plate(Color("C65A46"), Color("A63D2C"), Color("E59A82"), Color("8A3424"), 9.0, 1.6, 0.3),
		plate(Color("8A2E1E"), Color("A63D2C"), Palette.CHERRY_DARK, Color("C0705C"), 9.0, 1.6, 0.0, Vector2(13, 7), true),
		Palette.BONE, Color.WHITE, Palette.BONE)
	var dark := plate(Color("3B3E43"), Color("26282B"), Color("8F6C48"), Color("5C432B"), 7.0, 1.2, 0.35, Vector2(12, 5))
	var dark_hover := plate(Color("50545A"), Color("34373B"), Color("C99B6A"), Color("8F6C48"), 7.0, 1.2, 0.4, Vector2(12, 5))
	var lit := plate(Color("E6C297"), Color("C89B68"), Color("F3D9B5"), Color("8F6C48"), 7.0, 1.2, 0.35, Vector2(12, 5))
	_button(t, "Wood", "Button", dark, dark_hover, lit, Palette.BONE, Color.WHITE, Color("8D8578"))
	t.set_color("font_pressed_color", "Wood", Palette.GUNMETAL)
	t.set_color("font_hover_pressed_color", "Wood", Palette.GUNMETAL)
	var key_clear := flat(Palette.CLEAR, 7.0, Palette.CLEAR, 0, Vector2(6, 4))
	_button(t, "Key", "Button", key_clear, flat(Palette.GUNMETAL_LIGHT, 7.0, Palette.CLEAR, 0, Vector2(6, 4)),
		plate(Color("E6C297"), Color("C89B68"), Color("F3D9B5"), Color("A98057"), 7.0, 1.0, 0.0, Vector2(6, 4)),
		Palette.BONE, Color.WHITE, Palette.MUTED)
	t.set_color("font_pressed_color", "Key", Palette.GUNMETAL)
	t.set_color("font_hover_pressed_color", "Key", Palette.GUNMETAL)
	_button(t, "KeyWaiting", "Key", flat(Palette.CLEAR, 7.0, Palette.BRONZE_LIGHT, 1, Vector2(6, 4)),
		flat(Palette.GUNMETAL_LIGHT, 7.0, Palette.BRONZE_LIGHT, 1, Vector2(6, 4)), flat(Palette.GUNMETAL_LIGHT, 7.0, Palette.BRONZE_LIGHT, 1, Vector2(6, 4)),
		Palette.BONE, Color.WHITE, Palette.MUTED)
	_button(t, "Round", "Button", _disc(Color("44484E"), Color("212327"), Color("C79C6E"), Color("6E5033")),
		_disc(Color("5A5F66"), Color("33363B"), Color("EBC596"), Color("A98057")),
		_disc(Color("E6C297"), Color("C08F5C"), Color("F3D9B5"), Color("765639")),
		Palette.BONE, Color.WHITE, Palette.BONE)
	t.set_color("font_pressed_color", "Round", Palette.GUNMETAL)
	t.set_color("font_hover_pressed_color", "Round", Palette.GUNMETAL)
	_button(t, "Pill", "Button", flat(Palette.FACE, 13.0, Palette.HAIRLINE, 1, Vector2(11, 4)),
		flat(Palette.TRACK, 13.0, Palette.BRONZE_LIGHT, 1, Vector2(11, 4)),
		flat(Palette.BEIGE, 13.0, Palette.BRONZE, 2, Vector2(11, 4)), Palette.MUTED, Palette.INK, Palette.MUTED)
	t.set_color("font_pressed_color", "Pill", Palette.INK)
	t.set_color("font_hover_pressed_color", "Pill", Palette.INK)
	_button(t, "Row", "Button", flat(Palette.CLEAR, 8.0, Palette.CLEAR, 0, Vector2(10, 7)),
		flat(Color(Palette.BEIGE, 0.55), 8.0, Palette.CLEAR, 0, Vector2(10, 7)),
		flat(Palette.BEIGE, 8.0, Palette.CLEAR, 0, Vector2(10, 7)), Palette.INK, Palette.INK, Palette.MUTED)
	t.set_constant("align_to_largest_stylebox", "Row", 0)
	_button(t, "Tab", "Button", flat(Color(Palette.BEIGE, 0.75), 7.0, Palette.CLEAR, 0, Vector2(14, 6)),
		flat(Color("EBDFCD"), 7.0, Palette.CLEAR, 0, Vector2(14, 6)),
		_tab_on(), Palette.MUTED, Palette.INK, Palette.MUTED)
	t.set_color("font_pressed_color", "Tab", Palette.INK)
	t.set_color("font_hover_pressed_color", "Tab", Palette.INK)

	var field := plate(Color("E3D6C3"), Color("EADFCE"), Color("A98057"), Color("C9A277"), 6.0, 1.2, 0.0, Vector2(10, 6), true)
	var field_on := plate(Color("F1E8DA"), Color("F8F3EC"), Color("8F6A45"), Color("C9A277"), 6.0, 1.8, 0.0, Vector2(10, 6), true)
	for part in ["LineEdit", "SpinBox", "TextEdit"]:
		t.set_stylebox("normal", part, field)
		t.set_stylebox("focus", part, field_on)
		t.set_stylebox("read_only", part, field)
		t.set_color("font_color", part, Palette.INK)
		t.set_color("font_placeholder_color", part, Palette.MUTED)
		t.set_color("caret_color", part, Palette.INK)
		t.set_color("selection_color", part, Color(Palette.BRONZE, 0.35))
		t.set_color("font_selected_color", part, Palette.INK)
	_button(t, "Pick", "Button", field, plate(Color("EBDFCD"), Color("F3EADC"), Color("C9A277"), Color("DDB68A"), 6.0, 1.2, 0.0, Vector2(10, 6), true),
		field_on, Palette.INK, Palette.INK, Palette.MUTED)

	t.set_stylebox("panel", "ScrollContainer", StyleBoxEmpty.new())
	for bar in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", bar, flat(Color(Palette.TRACK, 0.6), 5.0, Palette.CLEAR, 0, Vector2(4, 4)))
		t.set_stylebox("scroll_focus", bar, StyleBoxEmpty.new())
		t.set_stylebox("grabber", bar, flat(Palette.BRONZE_LIGHT, 5.0, Color(Palette.BRONZE, 0.7), 1))
		t.set_stylebox("grabber_highlight", bar, flat(Palette.BRONZE, 5.0))
		t.set_stylebox("grabber_pressed", bar, flat(Palette.BRONZE_DARK, 5.0))
	t.set_stylebox("slider", "HSlider", plate(Color("D9CBB6"), Color("E8DDCB"), Color("A98057"), Color("C9A277"), 5.0, 1.0, 0.0, Vector2(4, 5), true))
	t.set_stylebox("grabber_area", "HSlider", plate(Color("C79C6E"), Color("A98057"), Color("8F6A45"), Color("8F6A45"), 5.0, 1.0, 0.0, Vector2(4, 5)))
	t.set_stylebox("grabber_area_highlight", "HSlider", plate(Color("D6B083"), Color("B98D5F"), Color("8F6A45"), Color("8F6A45"), 5.0, 1.0, 0.0, Vector2(4, 5)))
	var knob := _knob(Color("F3D9B5"), Color("A67A4E"))
	t.set_icon("grabber", "HSlider", knob)
	t.set_icon("grabber_highlight", "HSlider", _knob(Color("FFE9CB"), Color("BF9060")))
	t.set_icon("grabber_disabled", "HSlider", _knob(Color("E2D4C1"), Color("C9B79F")))

	t.set_stylebox("panel", "PopupPanel", StyleBoxEmpty.new())
	return t


static func _button(t: Theme, kind: String, base: String, normal: StyleBox, hover: StyleBox, down: StyleBox,
		ink: Color, ink_hover: Color, ink_off: Color) -> void:
	if base != "":
		t.set_type_variation(kind, base)
	t.set_stylebox("normal", kind, normal)
	t.set_stylebox("hover", kind, hover)
	t.set_stylebox("pressed", kind, down)
	t.set_stylebox("hover_pressed", kind, down)
	t.set_stylebox("disabled", kind, normal)
	t.set_stylebox("focus", kind, StyleBoxEmpty.new())
	t.set_color("font_color", kind, ink)
	t.set_color("font_focus_color", kind, ink)
	t.set_color("font_hover_color", kind, ink_hover)
	t.set_color("font_pressed_color", kind, ink)
	t.set_color("font_hover_pressed_color", kind, ink)
	t.set_color("font_disabled_color", kind, ink_off)
	t.set_constant("h_separation", kind, 8)


static func _disc(face_top: Color, face_foot: Color, rim_top: Color, rim_foot: Color) -> StyleBoxTexture:
	var svg := '<svg xmlns="http://www.w3.org/2000/svg" width="38" height="38" viewBox="0 0 38 38"><defs>'
	svg += '<linearGradient id="r" x1="0.2" y1="0" x2="0.8" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % [hex(rim_top), hex(rim_foot)]
	svg += '<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>' % [hex(face_top), hex(face_foot)]
	for ring in 3:
		svg += '<circle cx="19" cy="20.4" r="%s" fill="#140c06" fill-opacity="0.13"/>' % (17.4 - ring)
	svg += '<circle cx="19" cy="19" r="15" fill="url(#r)"/><circle cx="19" cy="19" r="13.3" fill="url(#f)"/>'
	svg += '<path d="M8.4 14.5 A11.5 11.5 0 0 1 29.6 14.5" fill="none" stroke="#ffffff" stroke-opacity="0.16" stroke-width="1.2"/></svg>'
	var box := StyleBoxTexture.new()
	box.texture = DPITexture.create_from_string(svg)
	box.set_expand_margin_all(4.0)
	box.set_content_margin_all(0.0)
	return box


static func _knob(top: Color, foot: Color) -> DPITexture:
	return DPITexture.create_from_string('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20"><defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs><circle cx="10" cy="11" r="8.4" fill="#2a1a0e" fill-opacity="0.2"/><circle cx="10" cy="10" r="8" fill="#765639"/><circle cx="10" cy="10" r="6.8" fill="url(#f)"/></svg>' % [hex(top), hex(foot)])


static func _tab_on() -> StyleBoxFlat:
	var box := flat(Palette.FACE, 7.0, Palette.BRONZE, 0, Vector2(14, 6))
	box.border_width_top = 2
	box.shadow_color = Color(0.3, 0.2, 0.1, 0.18)
	box.shadow_size = 2
	return box
