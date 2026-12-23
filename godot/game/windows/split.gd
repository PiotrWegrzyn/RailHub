## The bar between a list and what is chosen in it, dragged to share the room between them.
## data: {moved (called with how wide the list is dragged to)}
extends "kit/bit.gd"

const Rows := preload("kit/rows.gd")

var _dragged := false


func _init() -> void:
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	mouse_default_cursor_shape = Control.CURSOR_HSIZE


func room() -> Vector2:
	return Vector2(9, 8)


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
		queue_redraw()
		accept_event()
	elif event is InputEventMouseMotion and _dragged:
		data.moved.call(get_global_mouse_position().x - get_parent().global_position.x - size.x / 2.0)
		Rows.acted()


## How wide a list is in this much room: as the player dragged it, or a share of it, but never under its
## least nor leaving what is chosen under its own.
static func width(room_: float, dragged: float, share: float) -> float:
	var wanted := room_ * share if dragged <= 0.0 else dragged
	return maxf(minf(wanted, room_ - 640.0), minf(400.0, room_ / 2.0))
