## A good's way through a station: what is made of it around, what the station holds and the needs it met
## on a line, the train under the middle one, and arrows joining them, over an arrow last month and under
## it a month on average, as thick as many full cars went along it.
## data: {way (tools/godot/asked/station.py, traffic), most}
extends "flow_card.gd"

const ROOM := 12.0
const TILE := 46.0
const HOLD := 98.0
const NEED_GAP := 3.0
const DROP := 38.0
const TRAIN := 26.0
const ARROW_GAP := 5.0
const THICKEST := 8.0
const THINNEST := 1.5
const APART := 26.0
const BEND := 12.0
const BY_TRAIN := Palette.GUNMETAL_LIGHT

## Where each thing said on hover lies: [rect, words].
var _spots: Array = []


func _init() -> void:
	super()
	size_flags_horizontal = Control.SIZE_EXPAND_FILL


func _process(_delta: float) -> void:
	set_process(false)


static func went(way: Array) -> bool:
	return maxf(way[0], way[1]) >= SHOWN


static func ways(way: Dictionary) -> Array:
	return [way.came, way.stored, way.at_once, way.handed, way.loaded]


## How many full cars of the good went last month the way the most did.
static func most(way: Dictionary) -> float:
	var top := 0.0
	for each in ways(way):
		top = maxf(top, each[0])
	return top / way.supply.car if way.supply.car > 0.0 else 0.0


func _by_train() -> bool:
	return went(data.way.unloaded) or went(data.way.loaded)


func room() -> Vector2:
	return Vector2(420, 2.0 * ROOM + TALL + (DROP + TRAIN if _by_train() else 0.0))


func tip_at(where: Vector2) -> Variant:
	for spot in _spots:
		if spot[0].has_point(where):
			return spot[1]
	return ""


func _draw() -> void:
	_spots = []
	var way: Dictionary = data.way
	var supply: Dictionary = way.supply
	draw_style_box(Look.flat(Palette.FACE, 8.0, Palette.HAIRLINE, 1), Rect2(Vector2.ZERO, size))
	var top := ROOM
	var bottom := top + TALL
	var lane := (top + bottom) / 2.0
	var middle := size.x / 2.0
	var stock := Rect2(middle - HOLD / 2.0, top, HOLD, TALL)
	_draw_stock(supply, stock)
	_spots.append([stock, "\n".join([Words.capital(supply.good)] + held_lines(supply) + car_line(supply))])
	if supply.most >= SHOWN:
		var made := Rect2(ROOM, top, TILE, TALL)
		_tile(supply, supply.most, height(supply, supply.last, supply.most), Color(Palette.MADE_FILL, 0.42), made, Palette.BRONZE_DARK)
		_spots.append([made, "\n".join([Words.capital(supply.good)] + made_lines(supply))])
		_along(way.came, [Vector2(made.end.x + ARROW_GAP, lane), Vector2(stock.position.x - ARROW_GAP, lane)], Palette.MADE_FILL, "came from the buildings around")
	var needs: Array = way.needs
	var across := needs.size() * (TILE + NEED_GAP) - NEED_GAP
	var left := size.x - ROOM - across
	for number in needs.size():
		var need: Dictionary = needs[number].need
		var took: Array = needs[number].took
		var tile := Rect2(left + number * (TILE + NEED_GAP), top, TILE, TALL)
		_tile(need, need.amount, share(need), Color(Palette.MET_FILL, FILL_ALPHA), tile)
		_spots.append([tile, "\n".join(["Took %s %s last month" % [Words.number(took[0]), way.good],
			"%s a month on average over the last %d months" % [Words.number(took[1]), QUARTER], "", told(need)])])
	_along(way.handed, [Vector2(stock.end.x + ARROW_GAP, lane), Vector2(left - ARROW_GAP, lane)], Palette.MET_FILL, "taken by the buildings around of what the station held")
	if _by_train():
		_draw_trains(way, Vector2(middle, bottom), left + across / 2.0)


func _tile(flow: Dictionary, amount: float, share_: float, fill: Color, rect: Rect2, colour := Palette.INK) -> void:
	half(rect, true, true, rect.end.y - filled(share_, TALL), fill)
	_draw_amount(flow.good, amount, rect.position, rect.size.x, colour)


## What the station holds, filling as it nears the most it can, with that most in bronze over how many
## full cars there are.
func _draw_stock(flow: Dictionary, rect: Rect2) -> void:
	half(rect, true, true, rect.end.y - filled(share(flow), TALL), Color(Palette.CHERRY, FILL_ALPHA) if full(flow) else Color(STOCK, 0.35))
	_draw_amount(flow.good, flow.amount, rect.position, maxf(LEAST[0], wide(Words.short_amount(flow.amount), MONTH, true) + 2.0 * INSET))
	var right := rect.end.x - INSET
	write_right(Vector2(right, rect.position.y + INSET + 6.0), Words.short_amount(flow.room), Palette.BRONZE_DARK, SIDE)
	var line := rect.end.y - INSET - 7.0
	Goods.draw_wagon(self, Vector2(right - 14.0, line - 4.0), 14.0)
	write_right(Vector2(right - 17.0, line), str(Words.full_cars(flow.amount, flow.car)), Color(Palette.INK, 0.7), SIDE)


func _draw_trains(way: Dictionary, under: Vector2, needs_middle: float) -> void:
	var centre := Vector2(under.x, under.y + DROP + TRAIN / 2.0)
	disc(centre + Vector2(0, 1), TRAIN / 2.0, Color(0.2, 0.12, 0.06, 0.25))
	disc(centre, TRAIN / 2.0, Palette.GUNMETAL)
	write_middle(centre, Icons.TRAIN, Palette.BONE, 14)
	var over := under.y + ARROW_GAP
	var pad_top := centre.y - TRAIN / 2.0 - ARROW_GAP / 2.0
	var aside := APART / 2.0 if went(way.stored) and went(way.loaded) else 0.0
	_upright(way.stored, Vector2(under.x - aside, pad_top), over, -1.0, "unloaded into the station")
	_upright(way.loaded, Vector2(under.x + aside, over), pad_top, 1.0, "taken away by trains")
	var travellers: bool = way.good in ["passengers", "mail"]
	var more := ""
	if travellers and way.unloaded[0] - way.at_once[0] >= SHOWN:
		more = "%s more came last month than were wanted" % Words.number(way.unloaded[0] - way.at_once[0])
	_along(way.at_once, [Vector2(under.x + TRAIN / 2.0 + ARROW_GAP, centre.y), Vector2(needs_middle, centre.y), Vector2(needs_middle, under.y + ARROW_GAP)],
		BY_TRAIN, "brought by trains and wanted here" if travellers else "taken by the buildings around straight from trains", more)


func _thickness(way: Array) -> float:
	var scale_: float = data.most * data.way.supply.car
	return maxf(THINNEST, THICKEST * minf(1.0, way[0] / scale_)) if scale_ > 0.0 else THINNEST


func _along(way: Array, points: Array, colour: Color, words: String, more := "") -> void:
	if not went(way):
		return
	var thick := _thickness(way)
	_arrow(points, thick, colour, way[0] >= SHOWN)
	var middle: float = (points[0].x + points[1].x) / 2.0
	var level: float = points[0].y
	write_middle(Vector2(middle, level - thick / 2.0 - 9.0), Words.short_amount(way[0]), Palette.INK, 15, true)
	write_middle(Vector2(middle, level + thick / 2.0 + 9.0), "Ø " + Words.short_amount(way[1]), Palette.MUTED, 13)
	_spots.append([Rect2(points[0].x, level - 20.0, points[1].x - points[0].x, 40.0), _way_told(way, words, more)])


func _upright(way: Array, start: Vector2, end: float, side: float, words: String) -> void:
	if not went(way):
		return
	var thick := _thickness(way)
	_arrow([start, Vector2(start.x, end)], thick, BY_TRAIN, way[0] >= SHOWN)
	var middle := (start.y + end) / 2.0
	var beside := start.x + side * (thick / 2.0 + 8.0)
	var last := Words.short_amount(way[0])
	var usual := "Ø " + Words.short_amount(way[1])
	if side > 0.0:
		write(Vector2(beside, middle - 8.0), last, Palette.INK, 15, true)
		write(Vector2(beside, middle + 7.0), usual, Palette.MUTED, 13)
	else:
		write_right(Vector2(beside, middle - 8.0), last, Palette.INK, 15, true)
		write_right(Vector2(beside, middle + 7.0), usual, Palette.MUTED, 13)
	var low := minf(start.x - side * 6.0, start.x + side * 56.0)
	_spots.append([Rect2(low, minf(start.y, end), 62.0, absf(end - start.y)), _way_told(way, words)])


static func _way_told(way: Array, words: String, more := "") -> String:
	var lines: Array[String] = ["%s %s last month" % [Words.number(way[0]), words], "%s a month on average over the last %d months" % [Words.number(way[1]), QUARTER]]
	if more != "":
		lines.append(more)
	return "\n".join(lines)


## An arrow along points joined at right angles, its corners rounded, pale where nothing went that way
## last month.
func _arrow(points: Array, thick: float, colour: Color, strong: bool) -> void:
	var tint := Palette.FACE.lerp(colour, 1.0 if strong else 0.4)
	var end: Vector2 = points[-1]
	var along: Vector2 = (end - points[-2]).normalized()
	var head := 7.0 + thick * 0.6
	var half_ := 4.0 + thick * 0.7
	var neck := end - along * head
	var line := PackedVector2Array([points[0]])
	for number in range(1, points.size() - 1):
		var corner: Vector2 = points[number]
		var near := corner.move_toward(points[number - 1], BEND)
		var far := corner.move_toward(points[number + 1], BEND)
		for step in 9:
			var t := step / 8.0
			line.append(near.lerp(corner, t).lerp(corner.lerp(far, t), t))
	line.append(neck + along)
	draw_polyline(line, tint, thick, true)
	var across := along.orthogonal() * half_
	draw_colored_polygon(PackedVector2Array([end, neck + across, neck - across]), tint)
