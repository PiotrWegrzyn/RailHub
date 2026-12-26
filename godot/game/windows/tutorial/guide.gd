## Leads the player through the tutorial (progress.gd) in the game on the map: shows its window, frames the
## buttons and marks the cells each step wants clicked, takes the view there, and lets nothing else open or
## be built meanwhile. Moving and zooming the map, the speed, the menu and closing what is open always work.
extends Node

const Progress := preload("progress.gd")
const Steps := preload("steps.gd")
const TutorialWindow := preload("tutorial_window.gd")
const Pointers := preload("pointers.gd")
const Frames := preload("frames.gd")
const Spotlight := preload("../kit/spotlight.gd")
const Answers := preload("../answers.gd")
const WaitingScreen := preload("../waiting_screen.gd")

const COLUMN := TutorialWindow.WIDE + 2.0 * TutorialWindow.MARGIN
const LOCKED_CELL := "Locked: this step of the tutorial opens only what it marks."
const MARKED_ONLY := "Not here: this step wants the track between the marked cells."
const ONLY_THERE := "Not here: this step wants the station in the marked cell."
const REFUSALS: Array[String] = [LOCKED_CELL, MARKED_ONLY, ONLY_THERE]
## How often it looks at the game, in seconds.
const EVERY := 0.1
## How much of the picture, and of the width of what stays free of it, the cells of a step may take, how many
## metres of the map it shows up and down for them at most, and how much of its left side a card a click
## there opens takes.
const SHOWN_SHARE := 0.5
const FREE_SHARE := 0.7
const FURTHEST := 3600.0
const CARD := 516.0
## How long the view flies to a step's cells, in seconds: at the least, more for each cell, at the most.
const FLIES := 0.6
const FLIES_A_CELL := 0.06
const FLIES_MOST := 1.8
## How tall the tutorial is at most while a station is to be built.
const STATION_TALL := 390.0

var stage: Node
var progress := Progress.new()
var _window: TutorialWindow
var _pointers := Pointers.new()
var _frames := Frames.new()
var _step_shown := -1
var _since := EVERY
var _covered := false
var _chosen := false
var _was_waiting := false
var _flight: Dictionary = {}
## What alone may be opened or built now: a station only in the first, track only between the second and
## cells only of the last, null for no limit.
var _station_only: Variant = null
var _track_only: Variant = null
var _cells_only: Variant = null


func _ready() -> void:
	_frames.stage = stage
	_pointers.steps = progress.steps
	_window = TutorialWindow.new()
	_window.stage = stage
	_window.progress = progress
	stage.put_guide(_window, _pointers, _frames)
	_look()


func on() -> bool:
	return not progress.current().is_empty()


func _process(delta: float) -> void:
	if get_tree().has_group(WaitingScreen.HIDES):
		return
	_fly(delta)
	_since += delta
	if progress.counting() and not _held_up():
		progress.update(delta, false)
		_since = 0.0 if progress.counting() else EVERY
	if _since >= EVERY:
		_look()
	if not on():
		_end()


## Whether something the player has to read or settle first stands before the tutorial.
func _held_up() -> bool:
	return stage.is_open("goal") or stage.is_open("boards") and not asks_for_cards() and Answers.ask("game").waiting


## Whether the game waits for the player's cards as a year begins: only in the lesson on them.
func asks_for_cards() -> bool:
	return not on() or progress.current().cards


## Begins the year without the player where the tutorial doesn't teach the cards: the lowest tile goes up on
## each board.
func turn_the_year() -> void:
	for board: String in ["supply", "demand"]:
		var told: Dictionary = Answers.ask("boards")[board]
		while told.picks_left > 0:
			var lowest: Dictionary = {}
			for card: Dictionary in told.cards:
				if card.can_pick and (lowest.is_empty() or card.level + card.picked < lowest.level + lowest.picked):
					lowest = card
			if lowest.is_empty() or not Answers.act("pick_card", {"board": board, "tile": lowest.tile}).ok:
				return
			told = Answers.ask("boards")[board]
	Answers.act("confirm_cards")


func _look() -> void:
	var passed := _since
	_since = 0.0
	_note_cards()
	progress.steps.look(_seen())
	if progress.step != _step_shown and on():
		_show_step(progress.current())
		progress.steps.look(_seen())
	progress.update(0.0 if _held_up() else passed, stage.is_open("trains") and stage.window("trains").schedules.holds())
	if progress.step != _step_shown and on():
		_since = EVERY
		return
	make_room()
	_lock_the_rest()
	_point_the_way()
	_window.refresh()


func _note_cards() -> void:
	var waiting: bool = Answers.ask("game").waiting
	if waiting and not _was_waiting and asks_for_cards():
		progress.cards_come()
	_chosen = _chosen or _was_waiting and not waiting and asks_for_cards()
	_was_waiting = waiting


## What the player has open and turned on (steps.gd).
func _seen() -> Dictionary:
	var trains: Control = stage.window("trains")
	var buy: Control = stage.window("buy")
	var cell: Control = stage.window("cell") if stage.is_open("cell") else stage.window("building")
	var boards: Control = stage.window("boards")
	var bar: Dictionary = stage.bar.told
	var cards := "chosen" if _chosen else ""
	if _was_waiting:
		cards = "supply" if boards == null else boards.board
	return {"lens": stage.lens(), "selected": null if cell == null else cell.cell, "boards_open": boards != null, "reports_open": stage.is_open("reports"),
		"worth_shown": stage.bar.points_at_worth(), "trains_tab": "" if trains == null else trains.TABS[trains.tab],
		"schedule": "" if trains == null else trains.schedule, "buying_train": buy != null, "engine": "" if buy == null else buy.engine,
		"speed": 0.0 if bar.paused else bar.speed, "laying": stage.build.width if stage.build.tool == "track" else "", "cards": cards}


## As a step begins the tool in hand is put away, so a click too many on Next builds nothing, unless the step
## came by itself and wants that very tool, time slows to its usual speed, so months don't pass while the
## player reads, the view goes to the step's cells, and unless it goes on in the trains window the windows
## over the map close and the lens goes off. A game taken up at a step already done stays where it was looked at.
func _show_step(step: Dictionary) -> void:
	var first := _step_shown < 0
	_step_shown = progress.step
	if not first:
		if stage.build.tool != "" and (not progress.by_itself or "tool:" + stage.build.tool not in progress.steps.spots(step.title)):
			stage.build.take("")
		stage.bar.set_speed(1)
		if step.in_windows:
			for name_: String in ["station", "glance"]:
				if stage.is_open(name_):
					stage.window(name_).close()
		else:
			stage.close_all(["goal", "menu", "saves", "settings", "leave"] + (["boards"] if _was_waiting else []))
			stage.corner.put_away_lens()
	var cells: Array = progress.steps.sights(step.title)
	if cells.is_empty():
		cells = progress.steps.cells(step.title)
	if not cells.is_empty() and not (first and progress.steps.done(step.title)):
		_show_cells(cells, CARD if step.opens_card else 0.0, _place(step), not first)


## Clear of the windows open and of what the step is about.
func _place(step: Dictionary) -> TutorialWindow.Place:
	if stage.is_open("boards"):
		return TutorialWindow.Place.RIGHT
	if _over_map():
		return TutorialWindow.Place.BOTTOM_LEFT
	if step.on_left:
		return TutorialWindow.Place.LEFT
	var low: bool = stage.corner.top() < stage.under_bar() + STATION_TALL
	return TutorialWindow.Place.BESIDE if step.station != null and low else TutorialWindow.Place.RIGHT


## How much of the right side of the map the tutorial takes from where it stands.
func _covers(where: TutorialWindow.Place) -> float:
	match where:
		TutorialWindow.Place.RIGHT: return COLUMN
		TutorialWindow.Place.BESIDE: return stage.root.size.x - stage.corner.left() + COLUMN
	return 0.0


## Where the tutorial begins at the right of the screen; its edge while it stands at the left.
func begins() -> float:
	return _window.rect().position.x if stage.kept_right > 0.0 else stage.root.size.x


func _over_map() -> bool:
	return stage.is_open("trains") or stage.is_open("station") or stage.is_open("stations")


## Has the tutorial and the windows open keep clear of each other.
func make_room() -> void:
	if not on() or _window == null:
		return
	_window.where = _place(progress.current())
	var right := _window.where in [TutorialWindow.Place.RIGHT, TutorialWindow.Place.BESIDE]
	stage.keep_clear(0.0 if right else COLUMN, COLUMN if right else 0.0)
	_pointers.covered = _covers(_window.where)
	stage.guide_behind(_held_up())
	# a building's card left open would stand before the windows and hide the step
	var covered: bool = _over_map() or stage.is_open("boards")
	if covered and not _covered:
		for name_: String in ["cell", "building", "shares"]:
			if stage.is_open(name_):
				stage.window(name_).close()
	_covered = covered


## Lets only what the step wants clicked open anything or be built.
func _lock_the_rest() -> void:
	var asked: Dictionary = progress.asked()
	var works: Variant = progress.works()
	if Spotlight.working != works:
		Spotlight.working = works
		stage.refresh_soon()
	_station_only = progress.steps.only_station(asked)
	_track_only = null if works == null or asked.is_empty() else progress.steps.cells(asked.title)
	var building: bool = works != null and works.any(func(name_: String) -> bool: return name_.begins_with("tool:")) or stage.build.tool != ""
	_cells_only = [] if _track_only != null and building else _track_only


func _point_the_way() -> void:
	var asked: Dictionary = progress.asked()
	var marked := {}
	Spotlight.wanted = []
	if asked.is_empty() or asked.task != "" and progress.done():
		if on() and is_nan(progress.left):
			Spotlight.wanted = ["next"]
	else:
		Spotlight.wanted = progress.spots()
		var stations: Array = Answers.ask("station_places").map(func(each: Dictionary) -> Vector2i: return each.cell)
		for cell: Vector2i in progress.steps.cells(asked.title):
			marked[cell] = progress.steps.name_of(cell) if cell in stations else asked.place
		_pointers.named = stations
	_frames.drags = asked.get("drags", false)
	_pointers.marked = marked


## Why a click on the map does nothing now, or "" where it may go on; asked with no button for the mouse
## resting there.
func refuses(tool: String, cell: Vector2i, button: MouseButton) -> String:
	if tool != "" and button == MOUSE_BUTTON_RIGHT:
		return ""
	if tool == "" and _cells_only != null and cell not in _cells_only:
		return LOCKED_CELL
	if tool == "track" and _track_only != null and cell not in _track_only:
		return MARKED_ONLY
	if tool == "station" and _station_only != null and cell != _station_only:
		if button != MOUSE_BUTTON_NONE and not _pointers.in_sight(_station_only):
			_show_cells([_station_only], 0.0, _window.where, true)
		return ONLY_THERE
	return ""


# --- the view -----------------------------------------------------------------------------------------


## Takes the view to some cells, in the middle of what a card at the left, the tutorial and the buttons over
## the minimap leave free, and close enough for them to fill most of it.
func _show_cells(cells: Array, card: float, where: TutorialWindow.Place, flies: bool) -> void:
	var camera: GameView = stage.camera()
	if camera == null:
		return
	var across := camera.basis.x
	var ahead := Vector3(-camera.basis.z.x, 0.0, -camera.basis.z.z).normalized()
	var seen := Rect2()
	for number in cells.size():
		var at := progress.steps.middle_of(cells[number]) * Core.METRES
		var there := Vector2(at.dot(Vector2(across.x, across.z)), at.dot(Vector2(ahead.x, ahead.z)))
		seen = Rect2(there, Vector2.ZERO) if number == 0 else seen.expand(there)
	var frame := get_viewport().get_visible_rect().size
	var left := maxf(card, COLUMN if where == TutorialWindow.Place.LEFT else 0.0)
	var right := maxf(_covers(where), stage.root.size.x - stage.corner.left())
	var wide := minf(frame.x * SHOWN_SHARE, (frame.x - left - right) * FREE_SHARE)
	var tall := seen.size.y * camera.basis.y.dot(ahead)
	var span := clampf(maxf(tall / SHOWN_SHARE, seen.size.x * frame.y / wide), stage.VISIT, FURTHEST)
	var middle := seen.get_center()
	var to := across * (middle.x + (right - left) / 2.0 * span / frame.y) + ahead * middle.y
	if camera.bounds.has_area():
		to.x = clampf(to.x, camera.bounds.position.x, camera.bounds.end.x)
		to.z = clampf(to.z, camera.bounds.position.y, camera.bounds.end.y)
	if not flies:
		_flight = {}
		camera.jump(to, span)
		return
	var far := camera.target.distance_to(to) / Core.METRES
	_flight = {"from": camera.target, "to": to, "from_span": camera.span, "to_span": span, "flown": 0.0,
		"seconds": minf(FLIES + FLIES_A_CELL * far, FLIES_MOST), "target": camera.target, "span": camera.span}


## Moves the view on along its flight, at the further of its two zooms until it is there; it ends as soon as
## the player moves it.
func _fly(delta: float) -> void:
	if _flight.is_empty():
		return
	var camera: GameView = stage.camera()
	if camera == null or not camera.target.is_equal_approx(_flight.target) or not is_equal_approx(camera.span, _flight.span):
		_flight = {}
		return
	_flight.flown += delta
	var share := minf(_flight.flown / _flight.seconds, 1.0)
	camera.target = (_flight.from as Vector3).lerp(_flight.to, share * share * (3.0 - 2.0 * share))
	camera.span = _flight.to_span if share >= 1.0 else maxf(_flight.from_span, _flight.to_span)
	_flight.target = camera.target
	_flight.span = camera.span
	if share >= 1.0:
		_flight = {}


## Nothing stays locked in the game after this one, wherever the tutorial was left.
func _exit_tree() -> void:
	Spotlight.wanted = []
	Spotlight.working = null


## Takes the tutorial off the screen: the game goes on freely.
func _end() -> void:
	stage.keep_clear(0.0, 0.0)
	for piece: Node in [_window, _pointers, _frames]:
		piece.queue_free()
	stage.guide = null
	queue_free()
