## A small card opened under a button, filled like a window for as long as it is open: a name to type, a
## question before something is sold. A click beside it or Escape closes it.
extends Control

const Rows := preload("rows.gd")
const Look := preload("look.gd")

const FILLED_EVERY := 0.15

var under: Rect2
## Fills it: called with its rows and a function closing it.
var fill: Callable
var _card: PanelContainer
var _box: VBoxContainer
var _since := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_card = PanelContainer.new()
	_card.add_theme_stylebox_override("panel", Look.plate(Color("FDFAF5"), Color("F6F0E6"), Color("B98D5F"), Color("8F6A45"), 8.0, 1.4, 0.55, Vector2(12, 10)))
	add_child(_card)
	_box = VBoxContainer.new()
	_card.add_child(_box)
	refresh()


func refresh() -> void:
	_since = 0.0
	var ui := Rows.of(_box)
	fill.call(ui, queue_free)
	ui.done()
	_card.reset_size()
	var tall := _card.get_combined_minimum_size()
	var below := under.end.y + 4.0
	if below + tall.y > size.y - 6.0 and size.y > 0.0:
		below = under.position.y - tall.y - 4.0
	_card.position = Vector2(clampf(under.position.x, 6.0, maxf(6.0, size.x - tall.x - 6.0)), below)


func _process(delta: float) -> void:
	_since += delta
	if _since > FILLED_EVERY:
		refresh()


## Puts the cursor in the first field of it.
func start_typing() -> void:
	var field := _box.find_children("*", "LineEdit", true, false)
	if not field.is_empty():
		field[0].grab_focus()
		field[0].select_all()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		accept_event()
		queue_free()
