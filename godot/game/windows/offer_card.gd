## A good to load at a stop as its supply card (flow_card.gd), outlined in green when the next stop wants
## it, with what a unit pays there and what a full car weighs under it. A click adds a car for it, and it
## can be dragged onto a place for a car.
## data: as flow_card.gd, with caption, off (no car more fits), hit, pointed, drag, says, tip
extends "flow_card.gd"

const Rows := preload("kit/rows.gd")
const Sound := preload("kit/sound.gd")
const CarChip := preload("car_chip.gd")

const CAPTION := 15.0

var _down := false
var _over := false


func _init() -> void:
	super()
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_entered.connect(_point.bind(true))
	mouse_exited.connect(_point.bind(false))


func _point(on: bool) -> void:
	_over = on
	data.pointed.call(data.flow.good if on else "")


func show_data(given: Variant) -> void:
	var before: Variant = data
	data = given
	if _over and before.flow.good != given.flow.good:
		_point(true)
	modulate.a = 0.5 if given.off else 1.0
	mouse_default_cursor_shape = Control.CURSOR_ARROW if given.off or not given.has("hit") else Control.CURSOR_POINTING_HAND
	if before == null or before.flow != given.flow or before.caption != given.caption or before.get("outline") != given.get("outline") or before.get("by_train") != given.get("by_train"):
		update_minimum_size()
		queue_redraw()


func _get_minimum_size() -> Vector2:
	return Vector2.ZERO if data == null else Vector2(maxf(room().x, wide(data.caption, Look.TINY)), room().y + (CAPTION if data.caption != "" else 0.0))


func _draw() -> void:
	super()
	write_middle(Vector2(room().x / 2.0, room().y + CAPTION / 2.0 + 1.0), data.caption, Palette.MUTED, Look.TINY)


func tip_at(where: Vector2) -> Variant:
	var said: Variant = super(where)
	return said if said != told(data.flow, true) else data.tip


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_down = true
		elif _down and not data.off and data.has("hit") and Rect2(Vector2.ZERO, size).has_point(event.position):
			_down = false
			Sound.play("press")
			data.hit.call()
			Rows.acted()
		accept_event()


func _get_drag_data(_where: Vector2) -> Variant:
	if not data.has("drag"):
		return null
	_down = false
	set_drag_preview(CarChip.preview([data.flow.good], data.says))
	return data.drag
