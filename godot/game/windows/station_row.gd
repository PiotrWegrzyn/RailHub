## A station in the list of them: its name, level and room, the passengers and mail waiting there, the
## goods it holds or gathers and what the buildings around still want, each as a card. Heads stand over
## the same columns.
## data: {station, waiting: [flow]}
extends "kit/bit.gd"

const FlowLine := preload("flow_line.gd")
const TrainRow := preload("train_row.gd")

const TALL := 72.0
const ICON := 18.0
const GAP := 14.0
const COLUMNS := ["Station", "Level", "Room", "Waiting", "Supply", "Demand"]

var _supply := FlowLine.new()
var _demand := FlowLine.new()


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for line in [_supply, _demand]:
		line.mouse_filter = Control.MOUSE_FILTER_PASS
		add_child(line)
	resized.connect(_lay)


func room() -> Vector2:
	return Vector2(60, TALL)


static func columns(across: float) -> Array:
	var fixed := {"Level": 58.0, "Room": 66.0}
	var shares := {"Station": 0.17, "Waiting": 0.13, "Supply": 0.33, "Demand": 0.37}
	var left := across - 124.0 - GAP * (COLUMNS.size() - 1)
	return COLUMNS.map(func(name_: String) -> Array: return [name_, fixed.get(name_, left * shares.get(name_, 0.0))])


func _place(name_: String) -> Vector2:
	var x := 0.0
	for column in columns(size.x):
		if column[0] == name_:
			return Vector2(x, column[1])
		x += column[1] + GAP
	return Vector2.ZERO


func show_data(given: Variant) -> void:
	super(given)
	_supply.show_data({"flows": given.station.supply})
	_demand.show_data({"flows": given.station.demand})


func _lay() -> void:
	for pair in [[_supply, "Supply"], [_demand, "Demand"]]:
		var at := _place(pair[1])
		pair[0].position = Vector2(at.x, 0)
		pair[0].size = Vector2(at.y, size.y)


func _draw() -> void:
	var station: Dictionary = data.station
	var middle := size.y / 2.0
	write(Vector2(0, middle), cut(station.name, _place("Station").y, Look.BODY, true), Palette.INK, Look.BODY, true)
	write(Vector2(_place("Level").x, middle), str(int(station.level)))
	var x := _place("Room").x
	var cars := str(int(station.cars))
	write(Vector2(x, middle), cars)
	Goods.draw_wagon(self, Vector2(x + wide(cars) + 6.0, middle - 6.0), 16.0)
	x = _place("Waiting").x
	if data.waiting.is_empty():
		write(Vector2(x, middle), "nobody", Palette.MUTED)
	for flow in data.waiting:
		Goods.draw_badged(self, flow.good, Vector2(x, middle - ICON / 2.0), ICON)
		x += Goods.wide(flow.good, ICON) + 2.0
		write(Vector2(x, middle), Words.number(flow.amount), Palette.INK, Look.SMALL)
		x += wide(Words.number(flow.amount), Look.SMALL) + 10.0


func tip_at(where: Vector2) -> String:
	var waiting := _place("Waiting")
	if where.x >= waiting.x and where.x < waiting.x + waiting.y:
		return "\n".join(data.waiting.map(func(flow: Dictionary) -> String: return "%s waiting for a train" % Words.amount_of(flow.good, flow.amount)))
	var room_ := _place("Room")
	if where.x >= room_.x and where.x < room_.x + room_.y:
		return "Room for %s of each good, in cars of this era" % Words.count(data.station.cars, "car")
	return "" if where.x > room_.x else "Open this station's window"


class Heads extends "kit/bit.gd":
	const Rows := preload("kit/rows.gd")

	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func show_data(given: Variant) -> void:
		data = given
		update_minimum_size()
		queue_redraw()

	func room() -> Vector2:
		return Vector2(60, 20)

	func _columns() -> Array:
		return load("res://game/windows/station_row.gd").columns(size.x)

	func _draw() -> void:
		var x := 0.0
		for column in _columns():
			var on: bool = column[0] == data.sorted
			write(Vector2(x, size.y / 2.0), column[0] + ("  " + (Icons.CARET_DOWN if data.descending else Icons.CARET_UP) if on else ""), Palette.BRONZE_DARK if on else Palette.MUTED, Look.SMALL, on)
			x += column[1] + GAP

	func _at(where: Vector2) -> String:
		var x := 0.0
		for column in _columns():
			x += column[1] + GAP
			if where.x < x:
				return column[0]
		return ""

	func tip_at(where: Vector2) -> String:
		return data.tips.get(_at(where), "")

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed and _at(event.position) != "":
			data.sort.call(_at(event.position))
			Rows.acted()
			accept_event()
