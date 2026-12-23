## A chart over the years: lines, steps or bars stacked of parts, with the years named under it, what it
## reaches at its side, and what the mouse points at told beside it.
## data: {height, say ("money", "percent" or a word counted), monthly (points and bars are months), whole
## (counts: marks at whole numbers only), from, to (years, where not those of the points),
## lines: [{name, colour, points: [[year, value], …], lit (drawn over the rest)}], steps (lines go in steps),
## level: {value, colour, name} (a line right across, shown once near), quiet (lines are grey but for the lit
## one and the one pointed at), bars: [{at, wide, name, parts: [{name, colour, value}]}]}
extends "bit.gd"

const Rows := preload("rows.gd")

const FOOT := 20.0
const TOP := 8.0
const HEADROOM := 1.1
const MOST_YEARS := 10
const MOST_MARKS := 6
const NEAR := 26.0

var _side := 40.0
var _first := 0.0
var _last := 1.0
var _low := 0.0
var _high := 1.0
var _at := Vector2(-1, -1)


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_exited.connect(_point.bind(Vector2(-1, -1)))


func _point(at: Vector2) -> void:
	if at != _at:
		_at = at
		queue_redraw()


func room() -> Vector2:
	return Vector2(200.0, data.get("height", 180.0))


static func _told(value: float, say: String) -> String:
	match say:
		"money": return Words.dollars(value)
		"percent": return Words.percent(value)
	return "%s %s" % [Words.number(value), say if roundi(value) == 1 or say == "people" else Words.plural(say, value)]


static func _mark(value: float, say: String) -> String:
	match say:
		"money": return Words.short_dollars(value) if value != 0.0 else "$0"
		"percent": return Words.percent(value)
	return Words.number(value)


## The smallest of 1, 2 and 5 times a power of ten leaving no more than so many steps in `span`.
static func _step(span: float, most: int, whole: bool) -> float:
	var wanted := span / most
	if whole:
		wanted = maxf(wanted, 1.0)
	var power := pow(10.0, floorf(log(wanted) / log(10.0) + 1e-9))
	for by in [1.0, 2.0, 5.0]:
		if by * power >= wanted * (1.0 - 1e-9):
			return by * power
	return 10.0 * power


func _measure() -> void:
	_first = INF
	_last = -INF
	_low = 0.0
	_high = 0.0
	for line in data.get("lines", []):
		for each in line.points:
			_first = minf(_first, each[0])
			_last = maxf(_last, each[0])
			_low = minf(_low, each[1])
			_high = maxf(_high, each[1])
	for bar in data.get("bars", []):
		_first = minf(_first, bar.at)
		_last = maxf(_last, bar.at + bar.wide)
		var up := 0.0
		var down := 0.0
		for part in bar.parts:
			if part.value >= 0.0:
				up += part.value
			else:
				down += part.value
		_high = maxf(_high, up)
		_low = minf(_low, down)
	if _first > _last:
		_first = 0.0
		_last = 1.0
	_first = data.get("from", _first)
	_last = data.get("to", _last)
	if _last - _first < 0.05:
		_last = _first + 1.0
	_high *= HEADROOM
	_low *= HEADROOM
	if _high <= _low:
		_high = _low + 1.0
	_side = 10.0
	for mark in _marks():
		_side = maxf(_side, wide(_mark(mark, data.say), Look.TINY) + 12.0)


func _marks() -> Array:
	var step := _step(_high - _low, MOST_MARKS, data.get("whole", false))
	var found: Array = []
	for number in range(ceili(_low / step - 1e-6), floori(_high / step + 1e-6) + 1):
		found.append(number * step)
	return found


func _plot() -> Rect2:
	return Rect2(_side, TOP, size.x - _side - 8.0, size.y - TOP - FOOT)


func _place(year: float, value: float) -> Vector2:
	var plot := _plot()
	return Vector2(plot.position.x + (year - _first) / (_last - _first) * plot.size.x, plot.end.y - (value - _low) / (_high - _low) * plot.size.y)


func _year_at(x: float) -> float:
	var plot := _plot()
	return _first + (x - plot.position.x) / plot.size.x * (_last - _first)


func _draw() -> void:
	_measure()
	var plot := _plot()
	draw_style_box(Look.flat(Color("FBF7F1"), 7.0, Color("DCCBB3"), 1), Rect2(Vector2.ZERO, size))
	for mark in _marks():
		var y := roundf(_place(_first, mark).y) + 0.5
		draw_line(Vector2(plot.position.x, y), Vector2(plot.end.x, y), Color("CDBCA3") if mark == 0.0 else Color("EBE1D2"), 1.0)
		write_right(Vector2(plot.position.x - 6.0, y), _mark(mark, data.say), Palette.MUTED, Look.TINY)
	var bars: Array = data.get("bars", [])
	_name_years(bars)
	for bar in bars:
		_draw_bar(bar)
	var pointed: Variant = _pointed_line()
	var lines: Array = data.get("lines", [])
	for turn in 2:
		for number in lines.size():
			var lit: bool = lines[number].get("lit", false) or number == pointed
			if lit == (turn == 1):
				_draw_line_(lines[number], lit)
	var level: Variant = data.get("level")
	if level != null and level.value <= _high:
		var y := _place(_first, level.value).y
		draw_dashed_line(Vector2(plot.position.x, y), Vector2(plot.end.x, y), level.colour, 1.6, 6.0)
		write_right(Vector2(plot.end.x - 4.0, y - 9.0), level.name, level.colour, Look.TINY)
	if pointed != null and _at.x >= 0.0:
		var spot: Variant = _spot(lines[pointed])
		if spot != null:
			var at := _place(spot[0], spot[1])
			if data.get("steps", false):
				at.x = clampf(_at.x, at.x, plot.end.x)
			draw_line(Vector2(at.x, plot.position.y), Vector2(at.x, plot.end.y), Color(Palette.BRONZE, 0.55), 1.0)
			disc(at, 5.5, Color("FBF7F1"))
			disc(at, 4.0, _colour(lines[pointed], true))


func _name_years(bars: Array) -> void:
	var plot := _plot()
	var y := plot.end.y + 10.0
	if not bars.is_empty() and bars.size() <= 12 and bars[0].has("mark"):
		for bar in bars:
			var at := _place(bar.at + bar.wide / 2.0, 0).x
			write_middle(Vector2(at, y), cut(bar.mark, plot.size.x / bars.size(), Look.TINY), Palette.MUTED, Look.TINY)
		return
	var step := maxf(1.0, _step(_last - _first, MOST_YEARS, true))
	var middle := 0.5 if not bars.is_empty() and not data.get("monthly", false) else 0.0
	var year := ceilf(_first / step - 1e-6) * step
	while year <= _last + 1e-6 - middle:
		var at := _place(year + middle, 0).x
		if middle == 0.0:
			draw_line(Vector2(at, plot.end.y), Vector2(at, plot.end.y + 3.0), Color("CDBCA3"), 1.0)
		var words := str(int(year))
		write_middle(Vector2(clampf(at, plot.position.x + 4.0, size.x - wide(words, Look.TINY) / 2.0 - 4.0), y), words, Palette.MUTED, Look.TINY)
		year += step


func _colour(line: Dictionary, lit: bool) -> Color:
	return line.colour if lit or not data.get("quiet", false) else Color("CDBCA3")


func _draw_line_(line: Dictionary, lit: bool) -> void:
	var points := PackedVector2Array()
	for each in line.points:
		var at := _place(each[0], each[1])
		if data.get("steps", false) and not points.is_empty():
			points.append(Vector2(at.x, points[-1].y))
		points.append(at)
	if data.get("steps", false) and not points.is_empty():
		points.append(Vector2(_plot().end.x, points[-1].y))
	if points.size() == 1:
		disc(points[0], 3.5, _colour(line, lit))
	elif points.size() > 1:
		draw_polyline(points, _colour(line, lit), 2.4 if lit or not data.get("quiet", false) else 1.2, true)


func _draw_bar(bar: Dictionary) -> void:
	var up := 0.0
	var down := 0.0
	var found: Variant = _pointed_part(bar)
	var gap: float = bar.wide * 0.1
	var number := 0
	for part in bar.parts:
		var from := up if part.value >= 0.0 else down
		var to: float = from + part.value
		if part.value >= 0.0:
			up = to
		else:
			down = to
		var high := _place(bar.at + gap, maxf(from, to))
		var low := _place(bar.at + bar.wide - gap, minf(from, to))
		var rect := Rect2(high, low - high)
		rect.size.x = maxf(rect.size.x, 1.0)
		if rect.size.y > 3.0 and bar.parts.size() > 1:
			rect.size.y -= 1.0
		draw_rect(rect, part.colour)
		if found == number:
			draw_rect(rect.grow(0.5), Palette.INK, false, 1.6)
		number += 1


# --- what the mouse points at ---------------------------------------------------------------------------


func _spot(line: Dictionary) -> Variant:
	var year := _year_at(_at.x)
	var found: Variant = null
	for each in line.points:
		if each[0] > year + 1e-6 and found != null:
			break
		found = each
	return found


## The number of the line nearest to the mouse, or null.
func _pointed_line() -> Variant:
	if not _plot().grow(4.0).has_point(_at):
		return null
	var lines: Array = data.get("lines", [])
	if lines.size() == 1:
		return 0
	var nearest := NEAR
	var found: Variant = null
	for number in lines.size():
		var spot: Variant = _spot(lines[number])
		if spot != null:
			var away := absf(_place(spot[0], spot[1]).y - _at.y)
			if away < nearest:
				nearest = away
				found = number
	return found


func _pointed_bar() -> Variant:
	if not _plot().has_point(_at):
		return null
	var year := _year_at(_at.x)
	for bar in data.get("bars", []):
		if year >= bar.at and year < bar.at + bar.wide:
			return bar
	return null


func _pointed_part(bar: Dictionary) -> Variant:
	var over: Variant = _pointed_bar()
	if over == null or over.at != bar.at:
		return null
	var plot := _plot()
	var value := _low + (plot.end.y - _at.y) / plot.size.y * (_high - _low)
	var up := 0.0
	for number in bar.parts.size():
		if value >= up and value < up + bar.parts[number].value:
			return number
		up += bar.parts[number].value
	return null


func tip_at(where: Vector2) -> Variant:
	if data == null:
		return ""
	_point(where)
	var bar: Variant = _pointed_bar()
	if bar != null:
		return _tell_bar.bind(bar, _pointed_part(bar))
	var line: Variant = _pointed_line()
	if line == null:
		return ""
	var told: Dictionary = data.lines[line]
	var spot: Variant = _spot(told)
	return "" if spot == null else _tell_line.bind(told, spot)


func _when(year: float) -> String:
	if not data.get("monthly", false):
		return str(floori(year + 1e-6))
	var whole := floori(year + 1e-6)
	return "%s %d" % [Words.MONTHS[clampi(roundi((year - whole) * 12.0), 0, 11)], whole]


func _tell_line(ui: Rows, line: Dictionary, spot: Array) -> void:
	ui.text(_when(spot[0]), "muted small")
	var row := ui.row({"gap": 6})
	if line.name != "":
		row.dot(line.colour)
		row.text(line.name)
	row.text(_told(spot[1], data.say), "bold")


func _tell_bar(ui: Rows, bar: Dictionary, part: Variant) -> void:
	ui.text(bar.name, "muted small")
	if part != null and bar.parts.size() > 1:
		var row := ui.row({"gap": 6})
		row.dot(bar.parts[part].colour)
		row.text(bar.parts[part].name)
		row.text(_told(bar.parts[part].value, data.say), "bold")
	var all := 0.0
	for each in bar.parts:
		all += each.value
	ui.text(_told(all, data.say) + (" in all" if bar.parts.size() > 1 else ""), "bold" if bar.parts.size() == 1 else "")
