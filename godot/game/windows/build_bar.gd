## The build bar along the foot of the map: what a click on the map builds and how, with a hint over it of
## what the tool in hand does, and the buttons opening the trains and the stations. What is taken in hand
## goes out as the stage's `tool_taken`, again with every change of how it is to be built.
extends Control

const Rows := preload("kit/rows.gd")
const Board := preload("kit/board.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")
const Palette := preload("kit/palette.gd")
const Bit := preload("kit/bit.gd")
const Legend := preload("kit/legend.gd")
const Spotlight := preload("kit/spotlight.gd")
const Answers := preload("answers.gd")
const Told := preload("data/told.gd")

const FOOT := 14.0
const TALL := 34.0
const HINT := 480.0
const FILLED_EVERY := 0.25
const EVERYTHING := "Everything"
const TRACKS_ONLY := "Tracks only"
const KEYS := {KEY_1: "station", KEY_2: "track", KEY_3: "bulldoze"}

var stage: Node
## What is in hand, "" for nothing, and what it was taken up with besides the choices below.
var tool := ""
var of: Dictionary = {}
var width := "single"
var electric := false
var maglev := false
var bridge: Variant = null
var clearing := EVERYTHING

var _wood: PanelContainer
var _box: VBoxContainer
var _since := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_wood = Board.wood(12.0, 0.0, 0.6)
	_wood.margins(10, 9, 10, 9)
	_wood.mouse_filter = MOUSE_FILTER_STOP
	add_child(_wood)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 6)
	_wood.add_child(_box)
	refresh()
	resized.connect(_lay)


func _process(delta: float) -> void:
	_since += delta
	if _since >= FILLED_EVERY:
		refresh()


## Takes a tool in hand, or puts it down with "".
func take(wanted: String, with := {}) -> void:
	stage.forget_station()
	tool = wanted
	of = with
	_say()


## The tool was put down on the map.
func dropped() -> void:
	tool = ""
	of = {}
	refresh()


func _say() -> void:
	_drop_shut(Answers.ask("building_choices"))
	var args := of.duplicate()
	match tool:
		"track": args.merge({"width": width, "electric": electric, "maglev": maglev, "bridge": bridge}, true)
		"bulldoze": args.merge({"only": clearing}, true)
	stage.tool_taken.emit(tool, args)
	stage.refresh_soon()


func _toggle(wanted: String) -> void:
	take("" if tool == wanted else wanted)


func press(key: int) -> bool:
	if not KEYS.has(key):
		return false
	take("" if tool == KEYS[key] or Spotlight.locked("tool:" + KEYS[key]) else KEYS[key])
	return true


func refresh() -> void:
	_since = 0.0
	var ui := Rows.of(_box)
	_fill(ui)
	ui.done()
	_lay()


func _lay() -> void:
	_wood.reset_size()
	_wood.position = Vector2(roundf((size.x - _wood.size.x) / 2.0), size.y - FOOT - _wood.size.y)


func rect() -> Rect2:
	return _wood.get_rect()


func _fill(ui: Rows) -> void:
	var words: Dictionary = Told.words().build
	var open: Dictionary = Answers.ask("building_choices")
	if _drop_shut(open) and tool == "track":
		_say.call_deferred()
	if words.hints.has(tool):
		var hint := ui.row({"gap": 7, "align": "middle"})
		hint.text(words.hints.tracks_only if tool == "bulldoze" and clearing == TRACKS_ONLY else words.hints[tool], "bone")
		hint.help(words.details[tool], {"colour": Palette.BRONZE_LIGHT})
		if tool in ["station", "move_station"]:
			ui.draw(Legend, {"entries": words.reach}, {"align": "middle"})
	if tool == "track":
		_track(ui.row({"gap": 6, "align": "middle"}), words, open)
	elif tool == "bulldoze":
		var choice := ui.row({"gap": 6, "align": "middle"})
		for each in words.clear:
			choice.button(each.only, func() -> void:
				clearing = each.only
				_say(), _look(each.tip, clearing == each.only))
	var line := ui.row({"gap": 6, "align": "middle"})
	for each in words.tools:
		line.button(each.label, _toggle.bind(each.tool), _look(each.tip, tool == each.tool, "tool:" + each.tool))
	line.draw(Diamond, true)
	line.button("%s  Trains" % Icons.TRAIN, stage.toggle.bind("trains"), _look("Your trains (T)", stage.is_open("trains"), "trains"))
	line.button("%s  Stations" % Icons.CUBES, stage.toggle.bind("stations"), _look("What your stations hold (S)", stage.is_open("stations"), "stations"))


static func _look(tip: String, on: bool, name_ := "") -> Dictionary:
	return {"look": "Wood", "tip": tip, "on": on, "name": name_, "lock": name_ != "" and not name_.begins_with("width:"), "height": TALL}


## Nothing stays chosen that can't be built now; says whether anything had to go.
func _drop_shut(open: Dictionary) -> bool:
	var before := [width, electric, maglev, bridge]
	maglev = maglev and open.maglev
	electric = electric and open.electric and not maglev
	if width == "quadruple" and (maglev or not open.quadruple):
		width = "double"
	if bridge != null and not open.bridges.any(func(each: Dictionary) -> bool: return each.bridge == bridge and each.open):
		bridge = null
	return before != [width, electric, maglev, bridge]


func _track(line: Rows, words: Dictionary, open: Dictionary) -> void:
	for each in words.widths:
		if each.width == "quadruple" and (maglev or not open.quadruple):
			continue
		line.button(each.label, func() -> void:
			width = each.width
			_say(), _look(each.tip, width == each.width, "width:" + each.label))
	if open.electric:
		line.button("%s  Electric" % Icons.BOLT, func() -> void:
			electric = not electric
			maglev = false
			_say(), _look(words.electric, electric))
	if open.maglev:
		line.button("%s  Maglev" % Icons.MAGNET, func() -> void:
			maglev = not maglev
			electric = false
			_say(), _look(words.maglev, maglev))
	var named := "Auto"
	for each in open.bridges:
		if each.bridge == bridge:
			named = Words.capital(each.name)
	line.menu("%s  Bridge: %s" % [Icons.ROAD, named], func() -> Array:
		return [{"text": "Auto", "value": null, "tip": words.auto_bridge}] + open.bridges.map(func(each: Dictionary) -> Dictionary:
			return {"text": Words.capital(each.name), "value": each.bridge, "off": not each.open, "tip": words.bridges[each.bridge]}),
		func(to: Variant) -> void:
			bridge = to
			_say(), {"look": "Wood", "now": bridge, "tip": words.auto_bridge if bridge == null else words.bridges[bridge], "height": TALL})


## A bronze diamond between groups of buttons.
class Diamond extends "kit/bit.gd":
	func room() -> Vector2:
		return Vector2(14, TALL)

	func _draw() -> void:
		var at := size / 2.0
		draw_colored_polygon(PackedVector2Array([at + Vector2(0, -5), at + Vector2(4, 0), at + Vector2(0, 5), at + Vector2(-4, 0)]), Palette.BRONZE_LIGHT)
