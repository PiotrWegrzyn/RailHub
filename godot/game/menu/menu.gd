## The whole program: the main menu over a layout with its trains running, a game being made ready behind
## the waiting screen, and a game in play.
##
##   godot --path godot res://game/menu/menu.tscn
##
## --game=NAME goes straight to a ready game (data/starts), as game.tscn's --start does.
extends Node

const MainMenu := preload("main_menu.gd")
const Layout := preload("layout.gd")
const Growing := preload("growing.gd")
const WaitingScreen := preload("../windows/waiting_screen.gd")
const Saves := preload("../windows/saves.gd")
const Buildings := preload("../windows/buildings.gd")
const Stage := preload("../windows/stage.gd")
const Told := preload("../windows/data/told.gd")
const Progress := preload("../windows/tutorial/progress.gd")
const Edges := preload("edges.gd")

const GAME := "res://game/game.tscn"
## What the core calls a random place in the world.
const ANYWHERE := "world"
const PICTURE := "res://game/menu/layout.webp"
const FADES := 0.8
## How big the window opens, in points.
const OPENS := Vector2(1280, 800)
## How much of the waiting bar is full once a new game's map is grown, and once the pictures and models are read.
const GROWN := 0.3
const READ := 0.5
## With its map shown as it grows, from how many years to how many the map is looked at, and for how many seconds.
const LOOKS_EVERY := 100
const LOOKS_FOR := 1.0
## How much of a frame goes to growing a map, in milliseconds, the rest being for the waiting screen.
const GROWS := 12.0

var game: Node
var menu: Control
## What was last chosen for a new game, which the menu opens with again.
var _chosen := {}
var _held: CanvasLayer
var _layout: Node3D
var _growing: Node3D
var _picture: TextureRect
var _waiting: CanvasLayer
## Goes up whenever what is on is put away, for what was waiting for it to know.
var _put_away_times := 0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
	_open_window(get_window())
	Stage.fit(get_window())
	get_window().dpi_changed.connect(func() -> void: Stage.fit(get_window()))
	get_window().title = "RailHub"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--game="):
			Saves.begin_game()
			_begin("", Core.STARTS.path_join(arg.trim_prefix("--game=") + ".json"), {})
			return
	open_menu()


## Gives the window its size in points, as big as the screen has room for, unless it was opened with a size of its own.
static func _open_window(window: Window) -> void:
	var plain := Vector2i(ProjectSettings.get_setting("display/window/size/viewport_width"), ProjectSettings.get_setting("display/window/size/viewport_height"))
	if OS.has_feature("web") or window.mode != Window.MODE_WINDOWED or window.size != plain:
		return
	var room := DisplayServer.screen_get_usable_rect(window.current_screen).size - (window.get_size_with_decorations() - window.size)
	window.size = Vector2i(OPENS * DisplayServer.screen_get_scale(window.current_screen)).min(room)
	window.move_to_center()


func open_menu(wrong := "") -> void:
	_held = Stage.new()
	add_child(_held)
	_picture = TextureRect.new()
	_picture.texture = load(PICTURE) if ResourceLoader.exists(PICTURE) else null
	_picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	menu = MainMenu.new()
	for each: String in _chosen:
		menu.set(each, _chosen[each])
	menu.stage = _held
	menu.error = wrong
	menu.start_wanted.connect(_start, CONNECT_DEFERRED)
	menu.load_wanted.connect(_load, CONNECT_DEFERRED)
	menu.tutorial_wanted.connect(_teach, CONNECT_DEFERRED)
	menu.quit_wanted.connect(func() -> void: get_tree().quit())
	var under: Array[Control] = [_picture, Edges.new(), menu]
	for number in under.size():
		_held.root.add_child(under[number])
		_held.root.move_child(under[number], number)
	_run_layout()


## Lets the trains run behind the menu once its map is drawn, the picture fading away into it.
func _run_layout() -> void:
	var times := _put_away_times
	await _frames(3)
	if times != _put_away_times:
		return
	_layout = Layout.new()
	add_child(_layout)
	_held.quality = _layout.quality
	await WaitingScreen.drawn(_layout)
	if times == _put_away_times:
		create_tween().tween_property(_picture, "modulate:a", 0.0, FADES)


func _start(settings: Dictionary) -> void:
	var told: Dictionary = Told.words().new_game
	var random: bool = settings.map == told.random_map
	var key := ANYWHERE
	for group: Dictionary in told.maps:
		for each: Dictionary in group.maps:
			if each.title == settings.map:
				key = each.key
	Saves.begin_game()
	_begin("Setting up a new game" if settings.show_map_growing else "", "", {"grows": settings.merged({"map": key}, true)}, random)


## The tutorial from the first step of a chapter on, over the start made for it.
func _teach(chapter: int) -> void:
	var book: Dictionary = Progress.Steps.book()
	var opening: Array = book.opening
	Saves.begin_game()
	_begin("Setting up the tutorial", Core.STARTS.path_join(book.chapters[chapter].start + ".json"),
		{"tutorial": Progress.first_of(chapter), "at": "%d,%d" % [opening[0], opening[1]]})


func _load(name_: String) -> void:
	_begin("Loading '%s'" % name_, Saves.path_of(name_), {"save": name_})


## Opens a start or a save behind the waiting screen, or grows a new game there with what `more` has it grow by, in place
## of what is on now; one that can't be opened leaves that as it was, with what is wrong said there. The screen says
## what it is `doing` or, given nothing, the make-believe work of a new game.
func _begin(doing: String, path: String, more: Dictionary, random_place := false) -> void:
	if _waiting != null:
		return
	_waiting = WaitingScreen.new()
	_waiting.doing = doing
	_waiting.random_place = random_place
	_waiting.share = 0.0
	add_child(_waiting)
	for each in [game, _layout]:
		if each != null:
			each.process_mode = Node.PROCESS_MODE_DISABLED
	await _frames(2)
	var wrong: String = Saves.about(more.save).problem if more.has("save") else ""
	if more.has("grows"):
		wrong = await _grow(more.grows)
	elif wrong == "":
		wrong = Core.open(path)
		if wrong != "" and more.has("save"):
			wrong = "'%s' is damaged and can't be loaded." % more.save
	if wrong != "":
		_give_up(wrong)
		return
	var stood: bool = Core.ask("game").paused
	if more.has("save"):
		Saves.game = Saves.about(more.save).game
		more.kept = Saves.about(more.save).kept
	elif not more.has("at"):
		more.at = _biggest_town()
	_put_away()
	await _read(GAME)
	if _growing != null:
		_waiting.show_behind(0)
		_growing.free()
		_growing = null
	game = (load(GAME) as PackedScene).instantiate()
	game.flags = {"opened": true}.merged(more)
	game.child_entered_tree.connect(_hear)
	add_child(game)
	# No time passes behind the screen; the game has only now opened its start.
	Core.act("pause", {"paused": true})
	_waiting.share = WaitingScreen.STANDS
	await WaitingScreen.drawn(game)
	_waiting.share = 1.0
	await _frames(2)
	_waiting.finish()
	_waiting = null
	Core.act("pause", {"paused": stood})


## Grows a new game a few years a frame, or a step at a time with its map shown every hundred years; returns what went
## wrong, if anything.
func _grow(settings: Dictionary) -> String:
	Core.begin(settings)
	var next: int = Told.words().new_game.years.history
	while true:
		var told := Core.grow(0.0 if settings.show_map_growing else GROWS)
		_waiting.progress = told.says
		_waiting.share = GROWN * told.share
		if told.over or told.wrong != "":
			return told.wrong
		if settings.show_map_growing and told.year >= next:
			await _show_growing(told.year)
			next += LOOKS_EVERY
		else:
			await get_tree().process_frame
	return ""


## Shows the map as it has grown to a year.
func _show_growing(year: int) -> void:
	Core.watch(true)
	if _growing == null:
		_held.hide()
		# work it began on other threads would hold up that of the map that grows
		if _layout != null:
			_layout.free()
			_layout = null
		_growing = Growing.new()
		add_child(_growing)
	_growing.process_mode = Node.PROCESS_MODE_INHERIT
	await WaitingScreen.drawn(_growing)
	_waiting.show_behind(year)
	await get_tree().create_timer(LOOKS_FOR).timeout
	_growing.process_mode = Node.PROCESS_MODE_DISABLED
	Core.watch(false)


## Listens to the windows of the game in play, which are put up anew once land was bought.
func _hear(part: Node) -> void:
	if part.has_signal("load_wanted"):
		part.left.connect(_leave, CONNECT_DEFERRED)
		part.load_wanted.connect(_load, CONNECT_DEFERRED)


## The cell with the most people within two cells of it, and of those the one with the most on it.
func _biggest_town() -> String:
	var people := {}
	for one: Dictionary in Core.ask("standing"):
		var many: float = Buildings.kinds()[one.kind].people if one.what == "building" else 0.0
		if many > 0.0:
			for near: Dictionary in Core.ask("around", {"cell": one.cell, "steps": 2}):
				people[near.cell] = people.get(near.cell, 0.0) + many * (1.001 if near.away == 0 else 1.0)
	var best := Vector2i(50, 50)
	for cell: Vector2i in people:
		if people[cell] > people.get(best, 0.0):
			best = cell
	return "%d,%d" % [best.x, best.y]


## Reads the game's scenes on another thread, the waiting bar showing how far that has got.
func _read(path: String) -> void:
	ResourceLoader.load_threaded_request(path, "", true)
	var far := []
	var from: float = _waiting.share
	while ResourceLoader.load_threaded_get_status(path, far) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		_waiting.share = lerpf(from, READ, far[0])
		await get_tree().process_frame
	_waiting.share = READ
	await _frames(2)


func _give_up(wrong: String) -> void:
	_waiting.queue_free()
	_waiting = null
	if _growing != null:
		_growing.free()
		_growing = null
	for each in [game, _layout]:
		if each != null:
			each.process_mode = Node.PROCESS_MODE_INHERIT
	if _held != null:
		_held.show()
		if _layout == null:
			_run_layout()
	if game != null:
		game.parts.windows.open("saves", {"message": wrong, "failed": true})
	else:
		menu.error = wrong
		menu.refresh()


func _put_away() -> void:
	_put_away_times += 1
	if menu != null:
		for each: String in MainMenu.KEEPS:
			_chosen[each] = menu.get(each)
	for each in [game, _layout, _held]:
		if each != null:
			remove_child(each)
			each.free()
	game = null
	_layout = null
	_held = null
	menu = null


func _leave() -> void:
	_put_away()
	open_menu()


func _frames(count: int) -> void:
	for frame in count:
		await get_tree().process_frame
