## Finds a kind of building by its name or by a good it trades, outlines every one on the map and steps
## from one to the next; in its goods tab, where a good is made and wanted, tinting the map by it.
extends "kit/window.gd"

const Buildings := preload("buildings.gd")
const BuildingTile := preload("building_tile.gd")
const SearchList := preload("search_list.gd")

const LISTED := 5

## The kind outlined and the place reached among them, kept while the window is closed and opened again.
static var query := ""
static var goods_query := ""

var tab := 0
var kind := ""
var cells: Array = []
var index := -1
var _counts: Dictionary = {}
var _standing: Dictionary = {}
var _version := -1
var _typed_once := false


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(430, 620)
	scrolls = false


func head() -> Dictionary:
	return {"title": "Find", "icon": Icons.SEARCH, "subtitle": "buildings and goods"}


func close() -> void:
	stage.outline([])
	super()


func refresh() -> void:
	var version: int = Answers.ask("versions").built
	if version != _version:
		_version = version
		_count()
	super()
	if stage.good_shown != "":
		stage.corner.refresh()


## Counts what stands, keeping the order of the buildings already found and the place reached among them.
func _count() -> void:
	_counts = {}
	_standing = {}
	for each in Answers.ask("built"):
		if each.what == "building":
			_counts[each.kind] = _counts.get(each.kind, 0) + 1
			_standing.get_or_add(each.kind, {})[each.cell] = true
	if kind == "":
		return
	var now: Dictionary = _standing.get(kind, {})
	var current: Variant = cells[index] if index >= 0 else null
	var kept := cells.filter(func(cell: Vector2i) -> bool: return now.has(cell))
	var known := {}
	for cell in kept:
		known[cell] = true
	cells = kept + now.keys().filter(func(cell: Vector2i) -> bool: return not known.has(cell))
	index = cells.find(current) if current != null and cells.has(current) else mini(index, cells.size() - 1)
	stage.outline(cells)


func build(ui: Rows) -> void:
	ui.tabs(["Buildings", "Goods"], tab, func(to: int) -> void: tab = to)
	if tab == 0:
		_buildings(ui)
	else:
		_goods(ui)


# --- buildings ------------------------------------------------------------------------------------------


func _buildings(ui: Rows) -> void:
	var typed := ui.field(query, func(to: String) -> void: query = to, {"hint": "%s  A building, or a good it trades" % Icons.SEARCH, "entered": _first})
	if not _typed_once:
		_typed_once = true
		typed.grab_focus.call_deferred()
	var found := Buildings.matching(query)
	var here := found.filter(func(each: String) -> bool: return _counts.has(each))
	var list := ui.scroll({"reserve": true})
	if found.is_empty():
		list.text("Nothing goes by that name.", "muted")
	var rows: Array = []
	for each in here + found.filter(func(other: String) -> bool: return not _counts.has(other)):
		var count: int = _counts.get(each, 0)
		rows.append({"key": each, "name": each, "goods": Buildings.kinds()[each].goods, "colour": Buildings.rarity(each), "off": count == 0,
			"numbers": [[Words.number(count), Palette.MUTED]], "tip": "None on the map" if count == 0 else ""})
	list.draw(SearchList, {"rows": rows, "picked": kind, "press": _choose, "icons_after": true})
	if kind != "":
		_stepper(ui)


func _first(_words: String) -> void:
	for each in Buildings.matching(query):
		if _counts.has(each):
			_choose(each)
			return


## Outlines every building of a kind, the nearest to what the view shows first.
func _choose(picked: String) -> void:
	kind = picked
	index = -1
	var middle: Variant = stage.view_middle()
	cells = _standing.get(kind, {}).keys()
	if middle != null:
		var away := {}
		for cell in cells:
			away[cell] = Core.centre(cell).distance_squared_to(middle)
		cells.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return away[a] < away[b])
	stage.outline(cells)
	get_viewport().gui_release_focus()


## Goes on to the next one or back; the first step forward goes to the nearest, back to the farthest.
func _step(by: int) -> void:
	if cells.is_empty():
		return
	index = posmod((index if index >= 0 else -1 if by > 0 else 0) + by, cells.size())
	stage.look_at(cells[index])


func _clear() -> void:
	kind = ""
	index = -1
	cells = []
	stage.outline([])


func _stepper(ui: Rows) -> void:
	ui.line()
	var row := ui.row({"gap": 10})
	row.draw(BuildingTile, {"kind": kind, "box": Vector2(78, 60)})
	var side := row.column({"gap": 6, "stand": "middle"})
	var top := side.row({"gap": 6})
	top.text(Words.capital(kind), "bold", {"colour": Buildings.rarity(kind)})
	top.text("%s outlined on the map" % Words.number(cells.size()), "muted small", {"stand": "middle"})
	var steps := side.row({"gap": 6})
	steps.button(Icons.ARROW_LEFT, _step.bind(-1), {"width": 44, "off": cells.is_empty(), "tip": "The one before (left arrow)"})
	steps.text("%s of %s" % ["–" if index < 0 else Words.number(index + 1), Words.number(cells.size())], "", {"stand": "middle", "width": 84, "text": "middle"})
	steps.button(Icons.ARROW_RIGHT, _step.bind(1), {"width": 44, "off": cells.is_empty(), "tip": "The next one (right arrow)"})
	steps.push()
	steps.button("%s  Clear" % Icons.TIMES, _clear)


func _unhandled_key_input(event: InputEvent) -> void:
	if event.pressed and is_processing() and tab == 0 and kind != "" and event.keycode in [KEY_LEFT, KEY_RIGHT]:
		_step(-1 if event.keycode == KEY_LEFT else 1)
		Rows.acted()
		get_viewport().set_input_as_handled()


# --- goods ----------------------------------------------------------------------------------------------


static func amount(value: float) -> String:
	return Words.number(value) if value >= 100.0 or value == 0.0 else Words.number(value, 1)


func _goods(ui: Rows) -> void:
	ui.field(goods_query, func(to: String) -> void: goods_query = to, {"hint": "%s  A good" % Icons.SEARCH})
	var words := goods_query.to_lower().split(" ", false)
	var totals: Array = Answers.ask("goods_map")
	var found := totals.filter(func(each: Dictionary) -> bool:
		return Array(words).all(func(word: String) -> bool: return each.good.contains(word)))
	var heads := ui.row({"gap": 0})
	heads.space(8)
	heads.text("a month on the map", "muted small")
	heads.push()
	heads.text("left over", "small", {"colour": Palette.MAKERS_INK, "text": "right", "width": SearchList.NUMBER})
	heads.text("short", "small", {"colour": Palette.BUYERS_INK, "text": "right", "width": SearchList.NUMBER})
	heads.space(8 + Rows.BAR)
	var list := ui.scroll({"reserve": true})
	if totals.is_empty():
		list.text("No month of trade yet.", "muted")
	elif found.is_empty():
		list.text("No good goes by that name.", "muted")
	var rows: Array = []
	for each in found:
		rows.append({"key": each.good, "name": each.good, "goods": [each.good], "colour": Palette.INK, "off": false,
			"numbers": [[amount(each.left), Palette.MAKERS_INK], [amount(each.short), Palette.BUYERS_INK]],
			"tip": "%s, a month on the map:\nmade %s, of it left over %s\nwanted %s, short of %s\nWanted counts every need it meets, whichever good would fill it." % [
				Words.capital(each.good), amount(each.made), amount(each.left), amount(each.wanted), amount(each.short)]})
	list.draw(SearchList, {"rows": rows, "picked": stage.good_shown, "press": func(good: String) -> void: _show("" if stage.good_shown == good else good)})
	if stage.good_shown != "":
		_picked(ui, totals)


## Tints the map by a good, or by none.
func _show(good: String, gaps := true) -> void:
	stage.good_shown = good
	stage.gaps_shown = gaps
	stage.corner.show_goods(good != "")


func _picked(ui: Rows, totals: Array) -> void:
	var good: String = stage.good_shown
	ui.line()
	var top := ui.row({"gap": 8})
	top.good(good, 26.0)
	top.text(Words.capital(good), "bold", {"stand": "middle"})
	for each in totals:
		if each.good == good:
			top.text("made %s, wanted %s a month" % [amount(each.made), amount(each.wanted)], "muted small", {"stand": "middle"})
	var ways := ui.row({"gap": 10})
	ways.radio("Gaps", stage.gaps_shown, _show.bind(good, true))
	ways.radio("All made and wanted", not stage.gaps_shown, _show.bind(good, false))
	ways.push()
	ways.button("%s  Clear" % Icons.TIMES, _show.bind(""))
	var shown: Variant = Answers.ask("good_map", {"good": good})
	if shown == null:
		return
	var sides := ui.row({"gap": 12, "fill": true})
	for side in [["Left over", "most_left", Palette.MAKERS_INK], ["Short of", "most_short", Palette.BUYERS_INK]] if stage.gaps_shown else [["Made", "most_made", Palette.MAKERS_INK], ["Wanted", "most_wanted", Palette.BUYERS_INK]]:
		var column := sides.column({"gap": 2, "stand": "top"})
		column.text(side[0], "bold small", {"colour": side[2]})
		if shown[side[1]].is_empty():
			column.text("none", "muted small")
		for spot in shown[side[1]].slice(0, LISTED):
			var row := column.row({"gap": 6})
			row.knob(Icons.CROSSHAIRS, stage.look_at.bind(spot.cell), {"size": 22.0, "tip": "Look at it on the map"})
			row.text(spot.kind, "small", {"cut": true, "fill": true, "stand": "middle", "tip": "%s%s: %s a month" % [spot.kind, "" if spot.need == null else " (%s)" % spot.need, amount(spot.amount)]})
			row.text(amount(spot.amount), "muted small", {"stand": "middle"})
