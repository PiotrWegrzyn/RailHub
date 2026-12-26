## Shows what the thing under the mouse says of itself: its "tip", words or a function filling the tip's
## box (kit/rows.gd), or what its `tip_at` says of the place the mouse is on.
extends Control

const Rows := preload("rows.gd")
const Look := preload("look.gd")
const Palette := preload("palette.gd")
const WIDEST := 440.0
const DELAY := 0.06
## How far from a list the tip of one of its choices stands, beside it so that it covers none of the others.
const BESIDE := 6.0

var _card: PanelContainer
var _box: VBoxContainer
var _on: Control
var _since := 0.0
## Where to say the mouse is, for pictures of the windows taken with none.
var pretended := Vector2(-1, -1)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# A card with no room beside the mouse lies under it, and what stands on the card must not tell of itself.
	mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_card = PanelContainer.new()
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.add_theme_stylebox_override("panel", Look.plate(Color("FDFAF5"), Color("F6F0E6"), Color("B98D5F"), Color("8F6A45"), 8.0, 1.4, 0.5, Vector2(12, 8)))
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 3)
	_card.add_child(_box)
	_card.hide()
	add_child(_card)


func _process(delta: float) -> void:
	var on := get_viewport().gui_get_hovered_control() if pretended.x < 0.0 else under(get_parent(), pretended)
	while on != null and not on.has_meta("tip") and not on.has_method("tip_at"):
		on = on.get_parent() as Control
	if on == null or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and pretended.x < 0.0:
		_card.hide()
		_on = null
		return
	if on != _on:
		_since = 0.0 if not _card.visible else DELAY
		_on = on
	_since += delta
	if _since < DELAY and pretended.x < 0.0:
		return
	var tip: Variant = on.get_meta("tip") if on.has_meta("tip") else on.tip_at(mouse() - on.global_position)
	if tip is String and tip == "" or tip == null:
		_card.hide()
		return
	var ui := Rows.of(_box)
	if tip is Callable:
		tip.call(ui)
	else:
		var words: String = tip
		var width := 0.0
		for line in words.split("\n"):
			width = maxf(width, Look.regular().get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x)
		ui.text(words, "", {"wrap": true, "size": 14, "width": minf(ceilf(width) + 2.0, WIDEST)})
	ui.done()
	_card.show()
	_card.reset_size()
	var room := size - _card.size - Vector2(6, 6)
	var at := mouse() + Vector2(14, 18)
	var over := mouse().y - 10.0
	if on.has_meta("tip_below"):
		var rect := on.get_global_rect()
		var gap: float = on.get_meta("tip_below")
		at = Vector2(rect.position.x, rect.end.y + gap)
		over = rect.position.y - gap
	var list := on
	while list != null and not list.has_meta("tips_beside"):
		list = list.get_parent() as Control
	if list != null:
		var rect := list.get_global_rect()
		var right := rect.end.x + BESIDE
		at = Vector2(right if right <= room.x else rect.position.x - BESIDE - _card.size.x, on.get_global_rect().get_center().y - _card.size.y / 2.0)
		over = size.y - 6.0
		if at.x < 6.0:
			at = Vector2(rect.position.x, rect.end.y + BESIDE)
			over = rect.position.y - BESIDE
	if at.y > room.y:
		at.y = over - _card.size.y
	_card.position = Vector2(clampf(at.x, 6.0, maxf(room.x, 6.0)), clampf(at.y, 6.0, maxf(room.y, 6.0)))


func mouse() -> Vector2:
	return get_global_mouse_position() if pretended.x < 0.0 else pretended


## The piece on top of all others at a place of the screen, of those that answer the mouse.
static func under(from: Control, at: Vector2) -> Control:
	for number in range(from.get_child_count() - 1, -1, -1):
		var child := from.get_child(number) as Control
		if child != null and child.is_visible_in_tree():
			var deeper := under(child, at)
			if deeper != null:
				return deeper
	if from.get_mouse_filter_with_override() != Control.MOUSE_FILTER_IGNORE and from.get_global_rect().has_point(at) and not from.clip_contents:
		return from
	return null
