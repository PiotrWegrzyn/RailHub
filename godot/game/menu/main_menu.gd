## The menu the game opens on: start a new game with its settings chosen first, play a chapter of the
## tutorial, load a saved one, or quit. It stands over whatever is behind it, the layout's picture until
## there is a layout.
extends Control

const Rows := preload("../windows/kit/rows.gd")
const Look := preload("../windows/kit/look.gd")
const Palette := preload("../windows/kit/palette.gd")
const Icons := preload("../windows/kit/icons.gd")
const Words := preload("../windows/kit/words.gd")
const Board := preload("../windows/kit/board.gd")
const Bit := preload("../windows/kit/bit.gd")
const Answers := preload("../windows/answers.gd")
const Told := preload("../windows/data/told.gd")
const SaveList := preload("../windows/save_list.gd")
const SoundControls := preload("../windows/sound_controls.gd")
const PictureControls := preload("../windows/picture_controls.gd")
const WaitingScreen := preload("../windows/waiting_screen.gd")

## A new game was chosen: {map, seed, start_year, cash, stand_in_years, difficulty, show_map_growing}
signal start_wanted(settings: Dictionary)
## The tutorial from a chapter on, counted from 0.
signal tutorial_wanted(chapter: int)
signal load_wanted(name_: String)
signal quit_wanted

const WIDE := 460.0
const TALL := 42.0
const SPACE := 0.4
const FILLED_EVERY := 0.15
const CASH_STEP := 10000.0
## How many of those at once with Ctrl or Cmd held.
const STRIDE := 10.0
## How long a step's button is held before it goes on by itself, and how often from then on, in seconds.
const HELD_FOR := 0.275
const HELD_EVERY := 0.05
## What is chosen for a new game, which lasts while the program runs (menu.gd).
const KEEPS: Array[String] = ["map", "seed_", "start_year", "difficulty", "cash", "stand_in_years", "show_map_growing", "unfolded"]

var stage: Node
var page := "main"
var map := "Poland"
var seed_ := 0
var start_year := 0
var difficulty := "Normal"
var cash := 0.0
var stand_in_years := 0
var show_map_growing := false
var unfolded: Dictionary = {}
var selected := ""
var note := ""
## The games that can be begun ([{map, year}]) while maps aren't grown yet; none where any can.
var ready_games: Array = []
## What went wrong with the last game started or loaded, if anything.
var error := ""

var _wood: PanelContainer
var _page: PanelContainer
var _box: VBoxContainer
var _foot: VBoxContainer
var _scroll: ScrollContainer
var _since := 0.0
var _tall := 0.0
var _hung := 0.0
## The buttons stepping the cash up and down, each with its way, how long one of them is held by now and whether
## it has gone on by itself.
var _steps := {}
var _held_for := 0.0
var _went_on := false


func _init() -> void:
	start_year = int(Told.words().new_game.years.start)
	choose_difficulty(difficulty)
	_pick_seed()


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	if theme == null:
		theme = Look.theme()
	_wood = Board.wood(16.0, 12.0, 0.65)
	_wood.mouse_filter = MOUSE_FILTER_STOP
	add_child(_wood)
	var whole := VBoxContainer.new()
	whole.add_theme_constant_override("separation", 0)
	_wood.add_child(whole)
	var title := Title.new()
	title.show_data("RAILHUB")
	whole.add_child(title)
	_page = Board.page(12.0, 12.0)
	_page.size_flags_vertical = SIZE_EXPAND_FILL
	whole.add_child(_page)
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = SIZE_EXPAND_FILL
	var held := VBoxContainer.new()
	held.add_theme_constant_override("separation", 3)
	_page.add_child(held)
	held.add_child(_scroll)
	var room := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 4)
	room.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(room)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 7)
	room.add_child(_box)
	var under := MarginContainer.new()
	for side in ["left", "right", "bottom"]:
		under.add_theme_constant_override("margin_" + side, 4)
	held.add_child(under)
	_foot = VBoxContainer.new()
	_foot.add_theme_constant_override("separation", 7)
	under.add_child(_foot)
	WaitingScreen.put_version(self)
	refresh()
	_lay(1.0)


func _process(delta: float) -> void:
	_since += delta
	if _since >= FILLED_EVERY:
		refresh()
	_lay(delta)
	_go_on(delta)


## Steps the cash again and again while one of its buttons is held.
func _go_on(delta: float) -> void:
	for button: Button in _steps:
		if is_instance_valid(button) and button.button_pressed:
			_held_for += delta
			while _held_for >= HELD_FOR + HELD_EVERY:
				_held_for -= HELD_EVERY
				_went_on = true
				_step(_steps[button])
			return
	_held_for = 0.0


func _step(way: float) -> void:
	var many := STRIDE if Input.is_key_pressed(KEY_CTRL) or Input.is_key_pressed(KEY_META) else 1.0
	cash = clampf(cash + way * many * CASH_STEP, 0.0, Told.words().new_game.most_cash)


## A button let go of after going on by itself doesn't step once more.
func _step_once(way: float) -> void:
	if not _went_on:
		_step(way)
	_went_on = false


## Hangs the menu from where its first page is centred, growing or shrinking smoothly to what it holds.
func _lay(delta: float) -> void:
	var wanted := _box.get_combined_minimum_size().y + 8.0 + 24.0 + Title.TALL + 24.0
	wanted += _foot.get_combined_minimum_size().y + 7.0 if _foot.get_child_count() > 0 else 0.0
	wanted = minf(wanted, size.y - 24.0)
	var still: bool = stage != null and stage.get("still")
	_tall = wanted if _tall == 0.0 or still or absf(wanted - _tall) < 0.5 else lerpf(_tall, wanted, minf(1.0, delta * 14.0))
	if page == "main" or _hung == 0.0:
		_hung = wanted
	var wide := minf(WIDE + 56.0, size.x - 16.0)
	var top := maxf(12.0, (size.y * SPACE - _hung) / 2.0)
	top = maxf(12.0, minf(top, size.y - _tall - 12.0))
	_wood.position = Vector2((size.x - wide) / 2.0, top).round()
	_wood.size = Vector2(wide, _tall)


func refresh() -> void:
	_since = 0.0
	var ui := Rows.of(_box)
	var foot := Rows.of(_foot)
	if error != "":
		ui.text(error, "loss", {"wrap": true})
	match page:
		"main": _build_main(ui)
		"new": _build_new(ui, foot)
		"tutorial": _build_tutorial(ui, foot)
		"load": _build_load(ui, foot)
	ui.done()
	foot.done()
	_foot.get_parent().visible = _foot.get_child_count() > 0


func go_to(to: String) -> void:
	page = to
	error = ""
	note = ""
	_scroll.scroll_vertical = 0
	if page == "load" and selected == "":
		var saves: Array = Answers.ask("saves").saves
		if not saves.is_empty():
			selected = saves[0].name
	refresh()


## Escape ends the typing in a field, else closes the list open under one, else goes back to the first page.
func _input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE):
		return
	if get_viewport().gui_get_focus_owner() is LineEdit:
		get_viewport().gui_release_focus()
	elif stage != null and stage._topmost() != null:
		stage.escape()
	elif page != "main":
		go_to("main")
	get_viewport().set_input_as_handled()


func _button(ui: Rows, words: String, icon: String, action: Callable, o := {}) -> void:
	ui.button("%s  %s" % [icon, words] if icon != "" else words, action, {"fill": true, "height": TALL}.merged(o, true))


func _build_main(ui: Rows) -> void:
	_button(ui, "New game", Icons.PLAY, go_to.bind("new"), {"look": "Main"})
	_button(ui, "Tutorial", Icons.GRADUATION_CAP, go_to.bind("tutorial"))
	_button(ui, "Load game", Icons.FOLDER_OPEN, go_to.bind("load"))
	if OS.has_feature("web"):
		_button(ui, "Go back", Icons.ARROW_LEFT, quit_wanted.emit)
	else:
		_button(ui, "Quit", Icons.POWER_OFF, quit_wanted.emit)
	ui.space(2)
	SoundControls.show(ui)
	PictureControls.show(ui, stage.quality if stage != null else null)


func _build_tutorial(ui: Rows, foot: Rows) -> void:
	var chapters: Array = Told.words().chapters
	for number in chapters.size():
		var chapter: Dictionary = chapters[number]
		_button(ui, "%d. %s" % [number + 1, chapter.title], "", tutorial_wanted.emit.bind(number), {"look": "Main" if number == 0 else ""})
		ui.text("%s, about %d minutes" % [chapter.about, chapter.minutes], "muted", {"wrap": true, "text": "middle"})
		ui.space(1)
	_button(foot, "Back", Icons.ARROW_LEFT, go_to.bind("main"))


func choose_difficulty(name_: String) -> void:
	difficulty = name_
	cash = _difficulty().cash


func _pick_seed() -> void:
	seed_ = randi_range(0, int(Told.words().new_game.seeds) - 1)


func _difficulty() -> Dictionary:
	for each in Told.words().new_game.difficulties:
		if each.name == difficulty:
			return each
	return {}


func _map_note() -> String:
	for group in Told.words().new_game.maps:
		for each in group.maps:
			if each.title == map:
				return each.note
	return ""


func settings(on: String) -> Dictionary:
	return {"map": on, "seed": seed_, "start_year": start_year, "cash": cash, "stand_in_years": stand_in_years,
		"difficulty": difficulty, "show_map_growing": show_map_growing}


func _build_new(ui: Rows, foot: Rows) -> void:
	var told: Dictionary = Told.words().new_game
	ui.section("Map")
	var list: Array = []
	for group in told.maps:
		list.append({"head": group.level})
		for each in group.maps:
			list.append({"text": each.title, "value": each.title})
	ui.pick(map, list, map, func(to: String) -> void: map = to, {"fill": true})
	ui.text(_map_note(), "muted", {"wrap": true})
	if ready_games.is_empty():
		ui.text("If you don't like any of these:")
		ui.button("%s  Yolo! random map" % Icons.RANDOM, func() -> void: start_wanted.emit(settings(told.random_map)), {"fill": true})
		ui.check("Show map generation", show_map_growing, func() -> void: show_map_growing = not show_map_growing)
		ui.text("Shows the map as its towns grow; loading takes about a minute longer.", "bronze", {"wrap": true})
	else:
		_build_ready(ui)
	ui.section("Difficulty")
	var choices := ui.row({"gap": 14})
	for each in told.difficulties:
		choices.radio(each.name, difficulty == each.name, choose_difficulty.bind(each.name))
	var tiles := ui.row({"gap": 6})
	var icons := [Icons.TAG, Icons.MONEY_BILL, Icons.UNIVERSITY]
	var figures: Array = _difficulty().figures
	for number in figures.size():
		var figure: Dictionary = figures[number]
		tiles.stat(icons[number], figure.label, figure.value, {"what": figure.what})
	ui.text(told.bankruptcy, "muted", {"wrap": true})
	if ready_games.is_empty() and _fold(ui, "Advanced options"):
		_build_advanced(ui, told)
	if _fold(ui, "Cheats"):
		_build_cheats(ui, told)
	_button(foot, "Start", Icons.PLAY, func() -> void: start_wanted.emit(settings(map)), {"look": "Main", "off": not ready_games.is_empty() and _ready_years().is_empty()})
	_button(foot, "Back", Icons.ARROW_LEFT, go_to.bind("main"))


## The years a map is ready in, to pick one of.
func _build_ready(ui: Rows) -> void:
	var years := _ready_years()
	if years.is_empty():
		var maps: Array = []
		for each: Dictionary in ready_games:
			if not maps.has(each.map):
				maps.append(each.map)
		ui.text("Not ready yet in this version. What can be played: %s." % ", ".join(maps), "loss", {"wrap": true})
		return
	if not years.has(start_year):
		start_year = years[0]
	var row := ui.row()
	row.text("Play begins in", "", {"fill": true})
	row.text(str(start_year), "bold")
	ui.slider(years.find(start_year), 0, years.size() - 1, func(to: float) -> void: start_year = years[int(to)])
	ui.text("%d is suggested." % Told.words().new_game.years.start, "bronze")


func _ready_years() -> Array:
	var years: Array = []
	for each: Dictionary in ready_games:
		if each.map == map:
			years.append(each.year)
	return years


func _fold(ui: Rows, name_: String) -> bool:
	var open: bool = unfolded.get(name_, false)
	ui.opener(name_, func() -> void: unfolded[name_] = not open, {"open": open, "down_arrow": true})
	return open


func _build_advanced(ui: Rows, told: Dictionary) -> void:
	var years: Dictionary = told.years
	ui.text("Seed")
	var row := ui.row()
	_number(row, seed_, 0, told.seeds - 1, func(to: int) -> void: seed_ = to)
	row.button(Icons.RANDOM, _pick_seed, {"tip": "A new random seed", "width": 40.0})
	ui.text("The same seed and map grow the same towns.", "muted")
	ui.space(2)
	row = ui.row()
	row.text("Play begins in", "", {"fill": true})
	row.text(str(start_year), "bold")
	ui.slider(start_year, years.earliest, years.end - 1, func(to: float) -> void: start_year = int(to))
	ui.text("%d is suggested." % years.start, "bronze")
	ui.text("Towns grow for %d years from %d first; more years take longer to set up." % [start_year - int(years.history), years.history], "muted", {"wrap": true})


func _build_cheats(ui: Rows, told: Dictionary) -> void:
	ui.text("For trying the game out while it is made.", "muted")
	ui.text("Starting money")
	var row := ui.row()
	_number(row, int(cash), 0, told.most_cash, func(to: int) -> void: cash = to)
	_steps = {
		row.button(Icons.MINUS, _step_once.bind(-1.0), {"width": 40.0}): -1.0,
		row.button(Icons.PLUS, _step_once.bind(1.0), {"width": 40.0}): 1.0,
	}
	ui.text("%s; the usual %s start is %s." % [Words.dollars(cash), difficulty, Words.dollars(_difficulty().cash)], "muted")
	if not ready_games.is_empty():
		return
	row = ui.row()
	row.text("A stand-in player runs the railway first for (years)", "", {"fill": true})
	row.text(str(stand_in_years), "bold")
	ui.slider(stand_in_years, 0, int(told.years.end) - start_year, func(to: float) -> void: stand_in_years = int(to))


## A field for a whole number, kept between `low` and `high`.
func _number(ui: Rows, value: int, low: int, high: int, changed: Callable) -> void:
	ui.field(str(value), func(to: String) -> void: changed.call(clampi(to.to_int(), low, high)))


func _build_load(ui: Rows, foot: Rows) -> void:
	var told: Dictionary = Answers.ask("saves")
	SaveList.show(ui, told.saves, selected, func(to: String, twice: bool) -> void:
		selected = to
		if twice and SaveList.loadable(told.saves, to):
			load_wanted.emit(to), {"height": 320.0})
	SaveList.files(ui, told.saves, selected, func(done: Dictionary) -> void:
		if done.message != "":
			note = done.message
		selected = done.get("name", selected))
	if note != "":
		ui.text(note, "muted", {"wrap": true})
	ui.text("Saves are kept in %s" % told.folder, "muted small", {"wrap": true})
	_button(foot, "Load", Icons.FOLDER_OPEN, func() -> void: load_wanted.emit(selected), {"look": "Main", "off": not SaveList.loadable(told.saves, selected)})
	_button(foot, "Back", Icons.ARROW_LEFT, go_to.bind("main"))


## The game's name on the wood in spaced capitals between two bronze lines.
class Title extends Bit:
	const TALL := 58.0

	func room() -> Vector2:
		return Vector2(300, TALL)

	func _draw() -> void:
		var font := Look.spaced(5, true)
		var across := font.get_string_size(data, HORIZONTAL_ALIGNMENT_LEFT, -1, 31).x - 5.0
		var left := (size.x - across) / 2.0
		var middle := size.y / 2.0 - 3.0
		for step in [[1.4, Color(0, 0, 0, 0.45)], [0.0, Palette.BONE]]:
			draw_string(font, Vector2(left, middle + 11.0 + step[0]), data, HORIZONTAL_ALIGNMENT_LEFT, -1, 31, step[1])
		for ends in [[8.0, left - 16.0], [left + across + 16.0, size.x - 8.0]]:
			draw_line(Vector2(ends[0], middle + 1.0), Vector2(ends[1], middle + 1.0), Color(0, 0, 0, 0.4), 1.5)
			draw_line(Vector2(ends[0], middle), Vector2(ends[1], middle), Palette.BRONZE_LIGHT, 1.5)
