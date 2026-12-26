## The list a field opens under itself to pick from (kit/rows.gd, pick). An entry that `carries` goods shows
## them after its words, each with how many cars of it (../cargo_counts.gd).
extends Control

const Rows := preload("rows.gd")
const Look := preload("look.gd")
const Palette := preload("palette.gd")
const Icons := preload("icons.gd")
const CargoCounts := preload("../cargo_counts.gd")
const TALLEST := 360.0
const GAP := 3.0

var under: Rect2
var list: Array
var now: Variant
var picked: Callable


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var card := PanelContainer.new()
	card.set_meta("tips_beside", true)
	card.add_theme_stylebox_override("panel", Look.plate(Color("FDFAF5"), Color("F6F0E6"), Color("B98D5F"), Color("8F6A45"), 8.0, 1.4, 0.55, Vector2(5, 5)))
	add_child(card)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	card.add_child(scroll)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(box)
	var ui := Rows.of(box)
	for each in list:
		var entry: Dictionary = each if each is Dictionary else {"text": each, "value": each}
		if entry.has("head"):
			ui.section(entry.head)
			continue
		var line := ui.entry(typeof(entry.value) == typeof(now) and entry.value == now, _pick.bind(entry.value), {"off": entry.get("off", false), "tip": entry.get("tip", ""), "name": entry.get("name", "")})
		if entry.has("good"):
			line.good(entry.good)
		line.text(entry.text, entry.get("style", ""), {"fill": not entry.has("carries")})
		if not entry.get("carries", []).is_empty():
			line.draw(CargoCounts, {"carries": entry.carries, "hint": "taken on over its round"})
		if entry.has("trailing"):
			line.text(entry.trailing, "muted")
	ui.done()
	card.size.x = maxf(under.size.x, card.get_combined_minimum_size().x)
	var below := size.y - under.end.y - 2.0 * GAP
	var over := under.position.y - 2.0 * GAP
	var whole := minf(box.get_combined_minimum_size().y, TALLEST)
	var upwards := whole + 10.0 > below and over > below
	var tall := minf(whole, maxf(below, over) - 10.0)
	scroll.custom_minimum_size.y = tall
	card.reset_size()
	card.size = Vector2(maxf(under.size.x, box.get_combined_minimum_size().x + 24.0), tall + 10.0)
	card.position = Vector2(clampf(under.position.x, 6.0, size.x - card.size.x - 6.0), under.position.y - card.size.y - GAP if upwards else under.end.y + GAP)


func _pick(value: Variant) -> void:
	queue_free()
	picked.call(value)
	Rows.acted()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		accept_event()
		queue_free()
