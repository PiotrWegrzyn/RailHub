extends CanvasLayer
## What is under the pointer, in the map's top left: on a strip of wood what land it is and what stands there,
## and on a card below it how the buildings of the cell do, or what a station holds once the pointer has
## rested on it.

const Board := preload("res://game/windows/kit/board.gd")
const Look := preload("res://game/windows/kit/look.gd")
const Palette := preload("res://game/windows/kit/palette.gd")
const Rows := preload("res://game/windows/kit/rows.gd")
const Words := preload("res://game/windows/kit/words.gd")
const Buildings := preload("res://game/windows/buildings.gd")

const CORNER := Vector2(10.0, 54.0)
const GAP := 5.0
## How far the strip keeps from what hangs from the top bar and from the compass, and under how little room beside the
## former it goes below it, that far down.
const OFF_BOARD := 8.0
const COMPASS := 80.0
const LEAST := 200.0
const UNDER_BOARD := 100.0
const PADDING := 10.0
const ICON := 16.0
const PREVIEW_WIDE := 390.0
const STATION_WIDE := 560.0
const GOOD := 20.0
const APART := 8.0
## The room kept at the end of a line for how many more there are than fit.
const MORE := 28.0
## How faint the amounts of a station that stands already are, which no first month is worked out for.
const UNCOUNTED := 0.45
## How long the pointer rests on a station before the card tells of it, and how often a card is filled anew, in
## seconds.
const STATION_AFTER := 1.0
const FILLED_EVERY := 0.5
const RIDERS := ["passengers", "mail"]
## As the map marks where a station gathers and where it hands out.
const SUPPLY := Color(0.56, 0.74, 1.0, 0.95)
const DEMAND := Color(0.98, 0.78, 0.36)

## The cell under the pointer, or null.
var cell: Variant = null:
	set(to):
		if to != cell:
			cell = to
			_since = FILLED_EVERY
## What a station built there would do in its first month is told rather than what stands there.
var placing := false:
	set(to):
		if to != placing:
			placing = to
			_since = FILLED_EVERY
## How far to the right there is room for the strip.
var ends := INF
## A window telling of a place stands where the card would.
var covered := false:
	set(to):
		if to != covered:
			covered = to
			_since = FILLED_EVERY
var _strip: PanelContainer
var _line := Label.new()
var _card := PanelContainer.new()
var _box := VBoxContainer.new()
## The station the pointer rests on, or null, and how long it has.
var _station: Variant = null
var _rested := 0.0
var _since := FILLED_EVERY


func _ready() -> void:
	# over the names on the map and under the windows
	layer = 2
	_strip = Board.wood(6.0, 0.0, 0.4)
	_strip.margins(PADDING, 6, PADDING, 6)
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD
	_line.add_theme_color_override("font_color", Palette.BONE)
	_strip.add_child(_line)
	_card.add_theme_stylebox_override("panel", Look.plate(Color("FDFAF5"), Color("F6F0E6"), Color("B98D5F"), Color("8F6A45"), 8.0, 1.4, 0.5, Vector2(12, 8)))
	_card.add_child(_box)
	for one: Control in [_strip, _card]:
		one.theme = Look.theme()
		one.mouse_filter = Control.MOUSE_FILTER_IGNORE
		one.position = CORNER
		one.hide()
		add_child(one)


func _process(delta: float) -> void:
	if cell == null:
		_strip.hide()
		_card.hide()
		return
	_rested += delta
	_since += delta
	if _since < FILLED_EVERY:
		return
	_since = 0.0
	_say(Words.DOT.join(_said()))
	_card.position.y = _strip.position.y + _strip.size.y + GAP
	var ui := Rows.of(_box)
	_card.visible = not covered and _fill(ui)
	ui.done()
	_card.reset_size()


## On more lines where it is wider than there is room for.
func _say(words: String) -> void:
	var to := ends - OFF_BOARD
	_strip.position.y = CORNER.y
	if to - CORNER.x < LEAST:
		_strip.position.y = UNDER_BOARD
		to = INF
	var room := minf(get_viewport().get_visible_rect().size.x - COMPASS, to) - CORNER.x - 2.0 * PADDING
	var taken := _line.get_theme_font("font").get_multiline_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, room, _line.get_theme_font_size("font_size"))
	# wrapped, a label is as high as its words are at the width it had before
	_line.autowrap_mode = TextServer.AUTOWRAP_OFF if _wide(words) <= room else TextServer.AUTOWRAP_WORD
	_line.custom_minimum_size.x = ceilf(taken.x) + 1.0
	_line.text = words
	_strip.show()
	_strip.reset_size()


func _said() -> Array:
	var ground: Dictionary = Core.ask("ground", {"cell": cell})
	var land: String = Core.ask("cell", {"cell": cell}).title
	land += " hills" if ground.relief == "hills" else ""
	land += ", minor river" if ground.stream else ""
	var said := [land]
	var here: Dictionary = Core.ask("contents", {"cell": cell})
	if not here.built.is_empty():
		said.append_array([", ".join(here.built), "room for %d" % here.room if here.room else "full"])
	var told: Variant = Core.ask("satisfaction", {"cell": cell})
	if told != null:
		said.append(told.mood)
	return said


func _fill(ui: Rows) -> bool:
	if placing:
		return _fill_preview(ui)
	var station: Variant = null
	for one: Dictionary in Core.ask("built", {"cell": cell}):
		if one.what == "station":
			station = cell if one.main == null else one.main
	if station != _station:
		_station = station
		_rested = 0.0
	if station != null and _rested >= STATION_AFTER:
		return _fill_station(ui, station)
	return _fill_buildings(ui, Core.ask("cell", {"cell": cell}).buildings)


func _fill_buildings(ui: Rows, rows: Array) -> bool:
	var bonus: Dictionary = Core.ask("contents", {"cell": cell}).bonus
	for row: Dictionary in rows:
		var line := ui.row({"gap": 8})
		line.text(row.kind + ("" if row.count == 1 else " x%d" % row.count), "bold", {"colour": Buildings.rarity(row.kind)})
		if row.miracle:
			line.text("MIRACLE: always 100%!", "gain")
		elif row.percent != null:
			line.text("%s %s" % [row.mood, Words.percent(row.percent)], "", {"colour": Palette.MOODS[row.mood]})
		_goods(line, "makes", row.makes + ([row.work.good] if row.work != null else []))
		_goods(line, "needs", _names(row.needs))
		_goods(line, "bonus", bonus.get(row.kind, []))
	return not rows.is_empty()


static func _names(flows: Array) -> Array:
	return flows.map(func(flow: Dictionary) -> String: return flow.good)


static func _goods(line: Rows, words: String, goods: Array) -> void:
	if goods.is_empty():
		return
	var part := line.row({"gap": 2})
	part.text(words + " ", "muted")
	for good: String in goods:
		part.good(good, ICON)


func _fill_station(ui: Rows, station: Vector2i) -> bool:
	var told: Dictionary = Core.ask("station", {"station": station})
	ui.text(told.name, "bold")
	ui.line()
	var held: Array = told.supply.filter(func(flow: Dictionary) -> bool: return flow.good not in RIDERS)
	var waiting: Array = told.supply.filter(func(flow: Dictionary) -> bool: return flow.good in RIDERS)
	_amounts(ui, "Its stockpile: up to %d cars of each good" % told.cars, held, "empty", {"wide": STATION_WIDE})
	_amounts(ui, "Waiting: up to %d coaches of passengers and as many vans of mail" % told.cars, waiting, "nobody", {"wide": STATION_WIDE})
	ui.section("What the buildings around are still short of")
	_wants(ui, told.demand)
	return true


## All the buildings around want, what they have enough of too, on one line as far as it goes.
func _wants(ui: Rows, flows: Array) -> void:
	if flows.is_empty():
		ui.text("none", "muted")
		return
	var line := ui.row({"gap": APART})
	var left := STATION_WIDE
	for number in flows.size():
		var amount := Words.number(flows[number].amount)
		left -= GOOD + 3.0 + _wide(amount)
		if left < (0.0 if number == flows.size() - 1 else MORE):
			line.text("+%d" % (flows.size() - number), "muted", {"stand": "middle"})
			return
		_amount(line, flows[number].good, amount)
		left -= APART


func _wide(words: String) -> float:
	return _line.get_theme_font("font").get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, _line.get_theme_font_size("font_size")).x


func _fill_preview(ui: Rows) -> bool:
	var told: Dictionary = Core.ask("station_preview", {"cell": cell})
	ui.text("Its first month, joined to another station", "muted", {"width": PREVIEW_WIDE})
	_amounts(ui, "Supply", told.gathers, "nothing left over around", {"mark": SUPPLY, "faint": not told.counted})
	_amounts(ui, "Demand", told.short, "nothing wanted", {"mark": DEMAND, "faint": not told.counted})
	ui.section("Hands goods out to")
	for row: Dictionary in told.reached:
		var total: int = row.count * row.each
		ui.text("%s: %d %s %s" % [row.kind + ("" if row.count == 1 else " x%d" % row.count), total, row.points, Words.plural("point", total)])
	if told.reached.is_empty():
		ui.text("no buildings", "muted")
	return true


## So much of each, the most first, on as many lines as it takes. o: {mark (the colour the map shows it in), faint, wide}
static func _amounts(ui: Rows, title: String, flows: Array, none: String, o := {}) -> void:
	var head := ui.row({"gap": 6})
	if o.has("mark"):
		head.dot(o.mark, 12.0, {"stand": "middle"})
	head.section(title, "", {"fill": true})
	var part := ui.column()
	part.box.modulate.a = UNCOUNTED if o.get("faint", false) else 1.0
	var shown := flows.filter(func(flow: Dictionary) -> bool: return flow.amount >= 0.5)
	if shown.is_empty():
		part.text(none, "muted")
		return
	var line := part.flow({"gap": APART, "width": o.get("wide", PREVIEW_WIDE)})
	for flow: Dictionary in shown:
		_amount(line, flow.good, Words.number(flow.amount))


static func _amount(line: Rows, good: String, amount: String) -> void:
	var one := line.row({"gap": 3})
	one.good(good, GOOD)
	one.text(amount, "", {"stand": "middle"})
