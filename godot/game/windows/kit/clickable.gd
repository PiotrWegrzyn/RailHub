## A row or card holding other things that can be clicked all over, lit under the mouse and while it
## is the one chosen.
extends PanelContainer

const Look := preload("look.gd")
const Palette := preload("palette.gd")
const Sound := preload("sound.gd")

var action: Callable
var twice: Callable
var chosen := false:
	set(on):
		if chosen != on:
			chosen = on
			_paint()
var plain := Look.flat(Palette.CLEAR, 7.0, Palette.CLEAR, 0, Vector2(8, 5))
var under := Look.flat(Color(Palette.BEIGE, 0.5), 7.0, Palette.CLEAR, 0, Vector2(8, 5))
var picked := Look.flat(Palette.BEIGE, 7.0, Palette.CLEAR, 0, Vector2(8, 5))
var _over := false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_PASS
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_entered.connect(_hover.bind(true))
	mouse_exited.connect(_hover.bind(false))


func _ready() -> void:
	_paint()


func _hover(on: bool) -> void:
	_over = on
	_paint()


func _paint() -> void:
	add_theme_stylebox_override("panel", picked if chosen else under if _over and action.is_valid() else plain)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed and action.is_valid():
		accept_event()
		Sound.play("press")
		if event.double_click and twice.is_valid():
			twice.call()
		else:
			action.call()
