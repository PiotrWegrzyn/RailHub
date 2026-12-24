## The bar between a list and what is chosen in it, dragged to share the room between them.
## data: {moved (called with how wide the list is dragged to)}
extends "kit/bit.gd"

const Rows := preload("kit/rows.gd")
const WIDE := 9.0

var _dragged := false
## Where on the bar the mouse took hold of it.
var _held := 0.0


func _init() -> void:
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	mouse_default_cursor_shape = Control.CURSOR_HSIZE


func room() -> Vector2:
	return Vector2(WIDE, 8)


func show_data(given: Variant) -> void:
	var fresh := data == null
	data = given
	if fresh:
		update_minimum_size()


func _draw() -> void:
	draw_line(Vector2(size.x / 2.0, 2), Vector2(size.x / 2.0, size.y - 2), Palette.BRONZE if _dragged else Color("D3C2AA"), 2.0 if _dragged else 1.0)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragged = event.pressed
		_held = event.position.x
		queue_redraw()
		accept_event()
	elif event is InputEventMouseMotion and _dragged:
		data.moved.call((get_parent().get_child(get_index() - 1) as Control).size.x + event.position.x - _held)
		Rows.stage.refresh_soon(false)


## How wide a list is in this much room: as the player dragged it, or a share of it, but never under its
## least nor leaving what is chosen under its own; 0 in a window not laid out yet, which is filled anew as
## soon as it is.
static func width(room_: float, dragged: float, share: float) -> float:
	if room_ <= 0.0:
		Rows.stage.refresh_soon(false)
		return 0.0
	var wanted := room_ * share if dragged <= 0.0 else dragged
	return maxf(minf(wanted, room_ - 640.0), minf(400.0, room_ / 2.0))
