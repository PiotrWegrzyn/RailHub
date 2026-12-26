extends Node3D
## The building tools on the map: what a click does with the tool in hand, and what it would cost and
## look like, shown under the pointer before the click. The build bar and the windows hand it tools:
##
##   "track" {width, electric, maglev, bridge}, "station", "bulldoze" {only}, "move_station" {station},
##   "platform" {station}, "facility" {station, facility}, "" for none
##
## With none in hand a click picks what stands in the cell.
##
## On squares the railway lies on small squares (Core.fine): there track runs from and to the small square under the
## pointer, a station is put with its trains stopping in that one, and the bulldozer takes up the track of that one.

const Ghost := preload("ghost.gd")
const Note := preload("note.gd")
const Pointed := preload("pointed.gd")
const Words := preload("res://game/windows/kit/words.gd")
const Sound := preload("res://game/windows/kit/sound.gd")

## The player put the tool down on the map.
signal tool_put_down
## How something went, for the player to read.
signal told(message: String, ok: bool)
## A left click on a station, for a glance at it, and a right click, to open all of it.
signal station_glanced(station: Vector2i)
signal station_picked(station: Vector2i)
signal station_moved(from: Vector2i, to: Vector2i)
signal cell_picked(cell: Vector2i)
## A left click on land for sale: {lot, price}.
signal land_picked(lot: Dictionary)

## How long the pointer rests on a cell before the way to it is planned, in seconds.
const REST := 0.12
## For how many milliseconds of each frame its way is then looked for.
const LOOKED_FOR := 5.0
const TRACKS_ONLY := "Tracks only"
const SHED := "engine shed"
const PLACING := ["station", "move_station", "platform"]
## The tools that aim at a cell of the railway, which on squares is a small square.
const ON_RAILS := ["track", "station", "move_station", "bulldoze"]
const AIMED := Color(1.0, 1.0, 1.0, 0.95)

const SELECTED := Color(1.0, 0.85, 0.2, 0.95)
const LEAVING := Color(0.86, 0.28, 0.2, 0.95)
const HANDS_OUT := Color(0.98, 0.78, 0.36, 0.6)
const OTHERS := Color(0.92, 0.6, 0.65, 0.5)
const SHARED := Color(0.82, 0.86, 0.82, 0.6)
const GATHERS := Color(0.24, 0.5, 1.0, 0.46)
const RING := Color(0.56, 0.74, 1.0, 0.95)
const STATIONS := Color(0.98, 0.95, 0.88, 1.0)

var tool := ""
var args := {}
## Where the next piece of track starts, once that is clicked.
var from: Variant = null
## The way the player turned what is being placed, by its place among the ways; none while it takes the
## one it has there by itself.
var turned: Variant = null
## What keeps a click on a cell with a tool, or none for "", from doing anything, in words, or "": the tutorial's.
var refuses := func(_tool: String, _cell: Vector2i, _button: MouseButton) -> String: return ""
## What the windows leave of the map for what is under the pointer to be told in: nothing while one covers it all or
## the trains window is open, only the strip while one stands at its left; and how far to the right the strip may reach.
var quiet := false
var side_taken := false
var strip_ends := INF
## A station whose reach the map shows while its window is open.
var opened: Variant = null:
	set(to):
		opened = to
		_stale = true

var _map: Node
var _ghost := Ghost.new()
var _note := Note.new()
var _pointed := Pointed.new()
var _over: Variant = null
## The cell of the railway under the pointer, or null.
var _at: Variant = null
var _rested := 0.0
var _stale := false
var _built := -1
var _reach_of: Variant = null


func _ready() -> void:
	_map = get_parent().parts.map
	_ghost.map = _map
	add_child(_ghost)
	add_child(_note)
	add_child(_pointed)
	_map.clicked.connect(_click)
	_map.view.wheeled.connect(turn)


## Takes a tool in hand, or the same one with other choices; "" puts it down.
func take(wanted: String, with := {}) -> void:
	if wanted != tool:
		_stop()
	tool = wanted
	args = with
	_stale = true


## Whether the railway lies on small squares of its own.
static func _small() -> bool:
	return Core.fine() > 1


## The cell the tool in hand aims at: for track and stations the cell of the railway under the pointer.
func _aim() -> Variant:
	return _at if _small() and tool in ON_RAILS else _over


## Whether what is being placed has a way of its own for track, which Q or the wheel turns.
func placing() -> bool:
	return tool in PLACING or (tool == "facility" and args.facility == SHED)


## Turns what is being placed so many ways on, back for less than none.
func turn(by: int) -> void:
	if not placing():
		return
	var ways := _ways()
	var now: int = ways.size() - 1 if _aim() == null else maxi(0, ways.find(_ends(_aim())))
	turned = posmod(now + by, ways.size())
	_stale = true


func _stop() -> void:
	from = null
	turned = null


## Gives up what is half built, the track begun before the tool itself; whether there was anything to give up.
func give_up() -> bool:
	if tool == "":
		return false
	if from != null:
		_stop()
		_stale = true
	else:
		_put_down()
	return true


func _put_down() -> void:
	take("")
	tool_put_down.emit()


func _process(delta: float) -> void:
	var built: int = Core.ask("versions").built
	var over: Variant = _map.hovered
	if over != null and _is_locked(over):
		over = null
	var at: Variant = null if over == null else _map.hovered_rail
	if over != _over or (at != _at and _small() and tool in ON_RAILS):
		_over = over
		_at = at
		_rested = 0.0
		_stale = true
	_at = at
	_rested += delta
	if built != _built:
		_built = built
		_reach_of = null
		_stale = true
	if _stale and (tool != "track" or from == null or _aim() in [null, from] or (_rested >= REST and _way_found())):
		_stale = false
		_preview()
	_note.stand(_map.pointer() if _over != null else Vector2.INF)
	_map.view.wheel_held = placing() and _over != null
	_pointed.cell = null if quiet else _map.hovered
	_pointed.placing = tool in ["station", "move_station"]
	_pointed.covered = side_taken or opened != null or _map.selected != null
	_pointed.ends = strip_ends


## Goes on looking for the way of the track to the cell under the pointer; whether that is over.
func _way_found() -> bool:
	return Core.ask("way_found", _asked().merged({"ms": LOOKED_FOR}))


func _is_locked(cell: Vector2i) -> bool:
	return Core.ask("ground", {"cell": cell}).locked


## Shows what a click in the cell under the pointer would do.
func _preview() -> void:
	if _small():
		_map.marks.ways("from", [] if from == null else [_square(from)], SELECTED, 2.0)
		_map.marks.ways("aimed", [] if _aim() == null or tool not in ON_RAILS else [_square(_aim())], AIMED, 1.5)
	else:
		_map.marks.cells("from", [] if from == null else [from], SELECTED, 0.0, 2.0)
	_show_reach()
	var quote := _quote()
	_note.say(_noted(quote), quote.get("price") == null or not quote.get("affordable", true))
	var leaving := {}
	for one: Dictionary in quote.get("leaving", []):
		leaving[one.cell] = true
	_map.marks.cells("leaving", leaving.keys(), LEAVING, 0.22, 2.0)
	var plan: Variant = null
	if quote.get("price") != null and tool != "bulldoze":
		plan = Core.ask("planned", _asked().merged({"what": "station" if tool == "move_station" else tool}))
	if plan == null:
		_ghost.clear()
		return
	_ghost.show_plan(plan)


## The outline of a small square of the railway, on the ground.
static func _square(cell: Vector2i) -> PackedVector3Array:
	var middle := Core.rail_place(cell)
	var half := Core.METRES / Core.fine() / 2.0
	var found := PackedVector3Array()
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1)]:
		found.append(middle + Vector3(corner.x, 0.0, corner.y) * half)
	return found


## What the tool in hand would cost there; nothing without a tool or a cell to use it in.
func _quote() -> Dictionary:
	if _over == null or _aim() == null or (tool == "track" and (from == null or from == _aim())):
		return {}
	match tool:
		"track": return Core.ask("track_quote", _asked())
		"station", "move_station": return Core.ask("station_quote", _asked())
		"platform": return Core.ask("platform_quote", _asked())
		"facility": return Core.ask("facility_quote", _asked())
		"bulldoze": return Core.ask("bulldoze_quote", _asked())
	return {}


## The tool's own arguments for the core, for the cell under the pointer.
func _asked() -> Dictionary:
	match tool:
		"track": return args.merged({"from": from, "to": _aim()})
		"bulldoze":
			var cleared := {"cell": _over, "only_track": args.get("only", "") == TRACKS_ONLY}
			if _small() and _at != null:
				cleared.small = _at
			return cleared
	var asked := args.merged({"cell": _aim()})
	if placing():
		asked.ends = _ends(_aim())
	return asked


func _noted(quote: Dictionary) -> String:
	if tool == "station" and _over != null:
		var refused: String = refuses.call(tool, _over, MOUSE_BUTTON_NONE)
		if refused != "":
			return refused
	if quote.is_empty():
		return ""
	var price: Variant = quote.price
	match tool:
		"track":
			return quote.problem if price == null else "This track: %s, %s%s" % [Words.count(quote.cells, "cell"), Words.dollars(price), _moving(quote)]
		"bulldoze":
			var tracks: bool = _asked().only_track
			if price == null:
				return quote.problem if tracks else ""
			return "%s %s%s" % ["Taking up the track" if tracks else "Clearing", Words.dollars(price), _moving(quote, "taken down")]
	if price == null:
		return "Not here: %s" % quote.problem if quote.problem != "" else "Not here"
	match tool:
		"platform":
			return "Platform %s%s" % [Words.dollars(price), _moving(quote)]
		"facility":
			var cleared := "" if price == 0.0 else "%sclearing %s%s" % [Words.DOT, Words.dollars(price), _moving(quote)]
			return "%s here for %s%s" % [Words.capital(args.facility), Words.dollars(quote.facility_price), cleared]
	var site := "" if quote.site == 0.0 else "%s%s of it clearing%s" % [Words.DOT, Words.dollars(quote.site), _moving(quote)]
	return "Station %s%s" % [Words.dollars(price), site]


## The buildings that make room, and how much angrier people get.
static func _moving(quote: Dictionary, done := "moved aside") -> String:
	if quote.moved == 0:
		return ""
	var anger := "" if quote.angering == 0 else "%sanger +%d" % [Words.DOT, quote.angering * int(Core.ask("building_choices").anger_each)]
	return "%s%s %s%s" % [Words.DOT, Words.count(quote.moved, "building"), done, anger]


## Every way track can run straight through a cell.
static func _ways() -> Array:
	var ends: Array = Core.land().track_ends
	@warning_ignore("integer_division")
	var half: int = Core.points("track_points").size() / 2
	var found := []
	for a: int in ends:
		var b := (a + half) % (2 * half)
		if a < b:
			found.append([a, b])
	return found


func _ends(cell: Vector2i) -> Array:
	if turned != null:
		return _ways()[turned]
	return Core.ask("station_quote" if _small() and tool in ON_RAILS else "platform_quote", {"cell": cell}).ends

## Washes how far the station under the pointer or in hand reaches, among all the others while one is
## being placed.
func _show_reach() -> void:
	var placed := tool in ["station", "move_station"]
	var focus: Variant = null
	if _over != null:
		focus = _station_of(_over, false)
		if focus == null and placed:
			focus = _over if _aim() == null else Core.home(_aim())
	if focus == null and not placed:
		focus = args.station if tool in ["platform", "facility"] else opened
	var wanted: Variant = null if focus == null else [focus, placed]
	if wanted == _reach_of and wanted != null:
		return
	_reach_of = wanted
	if wanted == null:
		_map.tints.clear("reach")
		_map.marks.clear("ring")
		return
	var reach: Dictionary = Core.ask("reach", {"cell": focus, "all": placed})
	_map.tints.wash("reach", {HANDS_OUT: reach.hands_out, SHARED: reach.shared, OTHERS: reach.others, GATHERS: reach.gathers}, reach.stations, STATIONS)
	_map.marks.cells("ring", reach.ring, RING, 0.0, 1.5)


## The station a cell belongs to, by its platforms and, unless left out, its facilities too.
static func _station_of(cell: Vector2i, facilities := true) -> Variant:
	for one: Dictionary in Core.ask("built", {"cell": cell}):
		if one.what == "station":
			return cell if one.main == null else one.main
		if one.what == "annex" and facilities:
			return one.station
	return null


## Whether a small square lies under a station's platform or its house: up to so many small squares from where its
## trains stop, along its track and to either side of it.
static func _on_station(station: Vector2i, small: Variant) -> bool:
	const ALONG := 3.5
	const BESIDE := 2.0
	if small == null:
		return true
	for one: Dictionary in Core.ask("standing", {"cells": [station]}):
		if one.what == "station" and one.has("stop"):
			var stop: Vector2i = one.stop
			var from := Vector2(small - stop).rotated(-float(one.runs))
			return absf(from.x) <= ALONG and absf(from.y) <= BESIDE
	return true


func _click(cell: Variant, button: MouseButton) -> void:
	if button == MOUSE_BUTTON_RIGHT and tool != "":
		_put_down()
		told.emit("Building cancelled.", true)
		return
	if button not in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		return
	var lot: Variant = _map.clicked_lot
	if lot != null and button == MOUSE_BUTTON_LEFT:
		if lot.offered:
			land_picked.emit({"lot": lot.lot, "price": _map.lots.price})
		else:
			told.emit(_map.lots.closed_for(Vector2i(lot.lot[0], lot.lot[1])), false)
	if lot != null or cell == null or _is_locked(cell):
		return
	var refused: String = refuses.call(tool, cell, button)
	if refused != "":
		told.emit(refused, true)
		return
	_over = cell
	_at = _map.hovered_rail
	_stale = true
	if _aim() == null:
		return
	match tool:
		"":
			var station: Variant = _station_of(cell)
			# on squares a station shares its cell with what else stands there: only a click on the station is one
			if station != null and station == cell and _small() and not _on_station(station, _at):
				station = null
			if station == null:
				cell_picked.emit(cell)
			elif button == MOUSE_BUTTON_LEFT:
				station_glanced.emit(station)
			else:
				station_picked.emit(station)
		"track":
			_lay(_aim())
		"station":
			_do("build_station", "station")
		"bulldoze":
			_do("bulldoze", "bulldoze")
		"move_station":
			var from_: Vector2i = args.station
			var moved := _do("move_station", "station")
			if moved.ok:
				var to: Vector2i = moved.get("station", cell)
				station_moved.emit(from_, to)
				_put_down()
				station_picked.emit(to)
		"platform":
			_add_platform()
		"facility":
			if _do("add_facility").ok:
				_put_down()


func _lay(cell: Vector2i) -> void:
	if from == null:
		from = cell
		told.emit("Now click where the track goes.", true)
	elif _do("lay_track").ok:
		from = cell


func _add_platform() -> void:
	var done := Core.act("add_platform", _asked())
	var more: bool = done.ok and int(Core.ask("station_places", {"station": args.station}).platforms_left) > 0
	_said(done, "track", " Click where the next one goes." if more else "")
	if done.ok and not more:
		_put_down()


func _do(what: String, sound := "track") -> Dictionary:
	var done := Core.act(what, _asked())
	_said(done, sound)
	return done


func _said(done: Dictionary, sound: String, more := "") -> void:
	told.emit(done.message + more, done.ok)
	if done.ok:
		Sound.play(sound)


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo or tool == "":
		return
	if event.keycode == KEY_Q and placing():
		turn(1)
	elif event.keycode != KEY_ESCAPE or not give_up():
		return
	get_viewport().set_input_as_handled()
