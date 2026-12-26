## The windows of a running game (../game.gd): the stage over its map, joined to its building tools.
extends "stage.gd"

const Saves := preload("saves.gd")
const Buildings := preload("buildings.gd")
const Guide := preload("tutorial/guide.gd")
const BuyingLand := preload("buying_land.gd")
const Palette := preload("kit/palette.gd")
const Paper := preload("paper/paper.gd")

## How often the game is asked whether something happened, in seconds.
const WATCHED_EVERY := 0.2
## The lenses telling of every cell, which a right click picks one for whatever stands there.
const OF_CELLS: Array[String] = ["goods", "growth"]

## The month the clock stands at and the last one done, which waits for the cards of a new year; -1 before any.
var _months := -1
var _done := -1
var _since := 0.0
var _map: Node
var _tools: Node
var _trains: Node
## What was clicked on the map last, where on the screen and by which button.
var _clicked: Variant = null
var _clicked_at := Vector2.ZERO
var _button := MOUSE_BUTTON_LEFT


func _ready() -> void:
	_fit()
	get_window().dpi_changed.connect(_fit)
	super()
	Answers.begin()
	Paper.begin()
	# A game saved while the schedule of some trains was being changed had them wait.
	Answers.act("hold_schedule", {"schedule": ""})
	furnish()
	Saves.kept = _keep
	if Saves.game == "":
		Saves.begin_game()
	_take_up(_flags().get("kept", {}))
	if not _flags().has("kept") and _flags().has("tutorial"):
		_lead({"step": _flags().tutorial, "start": _flags().tutorial})
	land_wanted.connect(_buy_land, CONNECT_DEFERRED)
	var parts: Variant = get_parent().get("parts")
	if parts is Dictionary:
		_map = parts.get("map")
		_trains = parts.get("trains")
		_join(parts.get("building"))


func _fit() -> void:
	fit(get_window())


func _exit_tree() -> void:
	super()
	Saves.finish()


## Joins the windows to the tools building on the map.
func _join(tools: Node) -> void:
	if tools == null or _map == null:
		return
	_tools = tools
	give_up = tools.give_up
	lens_picked.connect(func(wanted: String) -> void: _map.lens(wanted, growth_shown if wanted == "growth" else good_shown, gaps_shown))
	outlined.connect(_outline)
	visited.connect(_map.visit)
	tool_taken.connect(tools.take)
	tools.tool_put_down.connect(put_down)
	tools.station_moved.connect(notes.station_moved)
	tools.told.connect(func(message: String, ok: bool) -> void: tell(message, not ok, message in Guide.REFUSALS))
	_map.clicked.connect(func(cell: Variant, button: MouseButton) -> void:
		_clicked = cell
		_button = button)
	_map.view.clicked.connect(func(at: Vector2, _with: MouseButton) -> void: _clicked_at = at)
	tools.station_glanced.connect(_pick_station.bind("glance"), CONNECT_DEFERRED)
	tools.station_picked.connect(_pick_station.bind("station"), CONNECT_DEFERRED)
	tools.cell_picked.connect(_pick, CONNECT_DEFERRED)
	tools.land_picked.connect(_pick_land, CONNECT_DEFERRED)
	tools.refuses = func(tool: String, cell: Vector2i, button: MouseButton) -> String: return "" if guide == null else guide.refuses(tool, cell, button)


## What the search found stands out from what a month's card tells of, and either stays while the other goes.
func _outline(cells: Array, found: bool) -> void:
	if found:
		_map.outline(cells)
	else:
		_map.marks.each("month", cells, Palette.BRONZE_LIGHT)


## Has the tutorial lead the player, from a step on or as far as a save says it had got.
func _lead(from: Dictionary) -> void:
	guide = Guide.new()
	guide.stage = self
	guide.progress.take_up(from)
	add_child(guide)


## A left click on a station is after the train or the building it lies on, where it lies on one, else after a glance at the
## station. A right click with the goods or the growth lens on is after what that tells of the cell, whatever stands there
## and however often it is clicked.
func _pick_station(station: Vector2i, name_: String) -> void:
	if name_ == "glance" and (_picks_train() or _picks_building(null)):
		return
	if name_ == "station" and _button == MOUSE_BUTTON_RIGHT and corner.lens in OF_CELLS and _clicked != null:
		open("cell", {"cell": _clicked})
	else:
		_toggle_place(name_, {"station": station})


## Opens the train under the last click; says whether there was one.
func _picks_train() -> bool:
	var train: Variant = null if _trains == null else _trains.train_at(_clicked_at)
	if train != null:
		open("train", {"train": train})
	return train != null


## Opens the building the last click lies on, a port in its own window, and where it lies on none the one of the cell
## nearest to it; says whether there was one.
func _picks_building(cell: Variant) -> bool:
	var found: Dictionary = _map.buildings.hit(_map.view, _clicked_at)
	if found.is_empty() and cell != null:
		found = {"cell": cell, "kind": _map.buildings.nearest(cell, _map.view.under(_clicked_at))}
	if found.get("kind", "") == "":
		return false
	if Buildings.kinds().get(found.kind, {}).get("port", false):
		open("port", {"cell": found.cell})
	else:
		open("building", found)
	return true


## Opens the window of a place on the map, or closes it where it shows that place already.
func _toggle_place(name_: String, args: Dictionary) -> void:
	var there := window(name_)
	var shown := there != null
	for each in args:
		shown = shown and there.get(each) == args[each]
	if shown:
		there.close()
	else:
		open(name_, args)
	refresh_soon()


## A left click is after the train under it, else the building, else the cell's details where none stands. A right
## click is after the cell's details whatever stands there, and closes them where they are open; with the goods or the
## growth lens on it keeps them open.
func _pick(cell: Vector2i) -> void:
	if _button == MOUSE_BUTTON_LEFT:
		if not _picks_train() and not _picks_building(cell):
			open("cell", {"cell": cell})
	elif corner.lens in OF_CELLS:
		open("cell", {"cell": cell})
	else:
		_toggle_place("cell", {"cell": cell})


## Asks whether to buy the lot clicked past the map's edge: {lot, price}
func _pick_land(lot: Dictionary) -> void:
	if not Spotlight.locked("land"):
		open("land", lot)


## The bigger map takes the place of this one, and with it all that is over it, so what the last month brought
## is seen to first.
func _buy_land(lot: Variant) -> void:
	_watch()
	var buying := BuyingLand.new()
	buying.game = get_parent()
	buying.lot = lot
	buying.kept = _keep()
	get_tree().root.add_child(buying)


## Shows on the map which place the windows tell of: a station's reach, a cell or the buildings of one kind in it with
## where their goods go, or a train. What the map says of the cell under the mouse makes way for windows over it.
func _mark_shown() -> void:
	if _tools == null:
		return
	var station: Variant = null
	var cell: Variant = null
	for name_: String in PLACES:
		var there := window(name_)
		if there != null and "station" in there:
			station = there.station
		elif there != null and "cell" in there:
			cell = there.cell
	if station != _tools.opened:
		_tools.opened = station
	_map.select(cell, "" if not is_open("building") else window("building").kind)
	if _trains != null:
		_trains.marked = "" if not is_open("train") else window("train").train
	# The boards and the search step through what they show with the arrow keys.
	_map.view.arrows_held = is_open("boards") or is_open("search") and not outlined_now.is_empty()
	_tools.quiet = any_stands([KitWindow.Stands.WHOLE, KitWindow.Stands.DIALOG])
	_tools.side_taken = any_stands([KitWindow.Stands.SIDE, KitWindow.Stands.MIDDLE])
	_tools.strip_ends = bar.board_left()


func _flags() -> Dictionary:
	return get_parent().get("flags") if get_parent().get("flags") is Dictionary else {}


## What a save keeps besides the game itself: where the map is looked at, from how close, and the cards at
## its edge.
func _keep() -> Dictionary:
	_tell_of_month()
	var found := {"notes": JSON.from_native(notes.notes)}
	var view := camera()
	if view != null:
		found.view = [view.target.x, view.target.z, view.span]
	if guide != null:
		found.tutorial = guide.progress.kept()
	return found


func _take_up(kept: Dictionary) -> void:
	var view := camera()
	if view != null and kept.has("view"):
		view.jump(Vector3(kept.view[0], 0.0, kept.view[1]), kept.view[2])
	if kept.has("notes"):
		notes.take_up(JSON.to_native(kept.notes))
	if kept.has("tutorial"):
		_lead(kept.tutorial)


func _process(delta: float) -> void:
	super(delta)
	_mark_shown()
	_since += delta
	if _since >= WATCHED_EVERY:
		_since = 0.0
		_watch()


## Opens what the game waits for the player to see, keeps the game as each year begins, before its cards are
## picked, puts up cards of what the month brought and has the buildings they tell of glow on the map.
func _watch() -> void:
	var now: Dictionary = Answers.ask("game")
	var news: Array = Answers.ask("bar").goal.news
	if not news.is_empty() and not is_open("goal"):
		open("goal", {"news": news[0]})
	elif news.is_empty() and now.waiting and Answers.ask("boards").choosing != null:
		if guide != null and not guide.asks_for_cards():
			guide.turn_the_year()
		elif not is_open("boards") and not is_open("leave"):
			open("boards")
	_tell_of_month()
	if now.months != _months:
		if _months >= 0 and int(now.month) == 0:
			Saves.autosave()
		_months = now.months
	var saved := Saves.autosaved()
	if not saved.is_empty():
		tell(saved.message, not saved.ok)
	if _map != null:
		_map.glow.marked = notes.glowing(now.months + now.gone)


## Puts up cards of what the last month brought, once each.
func _tell_of_month() -> void:
	var over: int = Answers.ask("versions").months
	if over == _done:
		return
	var first := _done < 0
	_done = over
	if first:
		return
	var changed: Variant = Answers.ask("month_changes")
	if changed != null:
		notes.add("month", changed)
	for each in Answers.ask("headlines"):
		notes.add("news", each)
