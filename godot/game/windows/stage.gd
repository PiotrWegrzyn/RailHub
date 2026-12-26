## Everything of the game drawn over the map: the bar along the top, the buttons over the map, the
## windows, dialogs, notices and tips, one over the other. The game puts one of these over its map and
## hears its signals; a window is opened by its name.
extends CanvasLayer

const Look := preload("kit/look.gd")
const Rows := preload("kit/rows.gd")
const Tips := preload("kit/tips.gd")
const Sound := preload("kit/sound.gd")
const KitWindow := preload("kit/window.gd")
const ListMenu := preload("kit/list_menu.gd")
const Popup_ := preload("kit/popup.gd")
const Spotlight := preload("kit/spotlight.gd")
const Answers := preload("answers.gd")

## The player wants to see a cell of the map.
signal looked_at(cell: Vector2i)
## The player took a tool to build with, or put it away ("" for none), with what it is to build.
signal tool_taken(tool: String, args: Dictionary)
## The player wants the map tinted by a lens: "satisfaction", "towns", "goods" (`good_shown`), "growth"
## (`growth_shown`), "wires" or "" for none.
signal lens_picked(lens: String)
## Cells to outline on the map, what a search `found` or a month changed; none to clear them.
signal outlined(cells: Array, found: bool)
## The one of those the player has the view taken to, or null.
signal visited(cell: Variant)
## The player leaves for the main menu.
signal left
## The player wants a save loaded in place of this game.
signal load_wanted(name_: String)
## The player buys a lot of land beside the map.
signal land_wanted(lot: Variant)

## The windows by the names they are opened by.
const WINDOWS := {
	"menu": "game_menu.gd",
	"leave": "leave_dialog.gd",
	"saves": "saves_window.gd",
	"settings": "settings_window.gd",
	"station": "station_window.gd",
	"stations": "stations_window.gd",
	"trains": "trains_window.gd",
	"buy": "buy_train.gd",
	"boards": "tiles_window.gd",
	"reports": "reports_window.gd",
	"help": "help_window.gd",
	"search": "search_window.gd",
	"growth": "growth_window.gd",
	"cell": "hex_details.gd",
	"building": "building_window.gd",
	"train": "train_glance.gd",
	"shares": "shares_window.gd",
	"glance": "glance_window.gd",
	"port": "port_window.gd",
	"month": "month_window.gd",
	"goal": "goal_dialog.gd",
	"land": "land_dialog.gd",
}

const PLACES_FILE := "user://windows.json"

## The windows telling of one place on the map, one of them open at a time.
const PLACES: Array[String] = ["station", "glance", "port", "cell", "building", "train"]

## The keys opening windows, and those of the windows a step of the tutorial may lock.
const KEYS := {KEY_H: "help", KEY_Y: "boards", KEY_G: "reports", KEY_F5: "saves", KEY_T: "trains", KEY_S: "stations", KEY_F: "search"}
const LOCKED_WITH: Array[String] = ["boards", "reports", "trains", "stations", "search"]

## How many metres of the map the view shows up and down once it is taken to a cell, at most, and how many
## times as close a press on the zoom buttons takes it.
const VISIT := 700.0
const ZOOM_STEP := 1.5

## The keys pressing the main button of these dialogs.
const ENTER: Array[Key] = [KEY_ENTER, KEY_KP_ENTER]
const ENTERED: Array[String] = ["goal", "land"]
## What the map under the windows would zoom or move by.
const WHEELS: Array[MouseButton] = [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT, MOUSE_BUTTON_WHEEL_RIGHT]

## Whether windows come and go at once, as pictures of them want.
var still := false
var root: Control
var bar: Control
## The build bar and the corner of the map, once a game is on.
var build: Control
var corner: Control
## The cards at the right edge telling what happened.
var notes: Control
## How finely the map under it all is drawn (res://quality.gd), null while there is none.
var quality: Quality
## Where the bar hangs what the player is told, over the windows.
var plates: Control
## The good the goods lens shows, and whether where it is left over and short of or all made and wanted.
var good_shown := ""
var gaps_shown := true
## The kind of building whose chance to come up the growth lens shows, "" for none.
var growth_shown := ""
## The tutorial (tutorial/guide.gd) while it leads the player, and how much of the screen it takes at the
## left and at the right, which windows keep clear of.
var guide: Node
var kept_left := 0.0
var kept_right := 0.0
## Asks the building tools to give up what is begun, or the tool in hand; says whether there was anything.
var give_up := Callable()
## The cells the search found and has outlined.
var outlined_now: Array = []
## The windows' scripts being read in behind the map, so that none keeps the player waiting when it is first
## opened, and those read already.
var _reading: Array[String] = []
var _scripts: Array[Resource] = []
var _under: Control
var _windows: Control
var _dialogs: Control
var _guided: Control
var _over: Control
var _tips: Control
var _open: Dictionary = {}
## What each window closed leaves to the next one opened by its name: its `keeps` in this game, and in any where it
## stood and what outlives a game. Where windows stand lasts from one run of the program to the next.
var _left: Dictionary = {}
static var _stood: Dictionary = _placed_before()
var _soon := false
## Whether the windows are filled anew because the player did something, after which all is asked for again.
var fresh := false
## The station whose window makes room while the player builds from it.
var _back_to: Variant = null
## Whether anything of this lay under the mouse a frame ago, where that was, and in how many frames a window just
## opened stands as it will.
var _touched := false
var _touched_at := Vector2.INF
var _settles := 0


func _ready() -> void:
	layer = 10
	Rows.stage = self
	root = _layer(self)
	root.theme = Look.theme()
	add_child(Sound.new())
	_under = _layer(root)
	_windows = _layer(root)
	_dialogs = _layer(root)
	_guided = _layer(root)
	plates = _layer(root)
	_over = _layer(root)
	_tips = Tips.new()
	root.add_child(_tips)
	get_tree().process_frame.connect(_touch)


## Draws everything as big as the screen the window is on wants.
static func fit(screen: Window) -> void:
	screen.content_scale_factor = DisplayServer.screen_get_scale(screen.current_screen)


static func _layer(on: Node) -> Control:
	var made := Control.new()
	made.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	on.add_child(made)
	return made


## Puts the bar and the buttons over the map there, once a game is on.
func furnish() -> void:
	bar = load("res://game/windows/top_bar.gd").new()
	bar.stage = self
	_under.add_child(bar)
	build = load("res://game/windows/build_bar.gd").new()
	build.stage = self
	_under.add_child(build)
	corner = load("res://game/windows/map_corner.gd").new()
	corner.stage = self
	_under.add_child(corner)
	notes = load("res://game/windows/notes.gd").new()
	notes.stage = self
	_under.add_child(notes)
	for script: String in WINDOWS.values():
		_reading.append("res://game/windows/" + script)
		ResourceLoader.load_threaded_request(_reading[-1])


## The camera over the map, or null where no map is shown.
func camera() -> GameView:
	return get_viewport().get_camera_3d() as GameView


## The places of the map at the corners of the screen, in order round it; none without a map.
func view_corners() -> PackedVector2Array:
	var view := camera()
	var found := PackedVector2Array()
	if view != null:
		var screen := get_viewport().get_visible_rect().size
		for corner_ in [Vector2.ZERO, Vector2(screen.x, 0), screen, Vector2(0, screen.y)]:
			var at := view.under(corner_)
			found.append(Vector2(at.x, at.z) / Core.METRES)
	return found


func view_middle() -> Variant:
	var view := camera()
	return null if view == null else Vector2(view.target.x, view.target.z) / Core.METRES


## Takes the view to a place of the map.
func go_to(place: Vector2) -> void:
	var view := camera()
	if view != null:
		view.target = Vector3(place.x, 0, place.y) * Core.METRES


## Takes the view to a cell, close enough to see what stands there.
func look_at(cell: Vector2i) -> void:
	looked_at.emit(cell)
	go_to(Core.centre(cell))
	var view := camera()
	if view != null:
		view.span = minf(view.span, VISIT)


func outline(cells: Array, found := true) -> void:
	if not found:
		outlined.emit(cells, false)
	elif cells != outlined_now:
		outlined_now = cells
		outlined.emit(cells, true)


func visit(cell: Variant) -> void:
	visited.emit(cell)


func zoom(by: int) -> void:
	var view := camera()
	if view != null:
		view.span = clampf(view.span * pow(ZOOM_STEP, -by), GameView.NEAREST, view.furthest())


## A tool to build with taken in hand from a window, which makes room for the map and says what to click;
## a station's window is back once the tool is put down.
func take(tool: String, args: Dictionary, asks: String) -> void:
	var there := window("station")
	close_all()
	build.take(tool, args)
	_back_to = null if there == null else there.station
	tell(asks)


## Another tool was taken than the one from a station's window, which stays shut then.
func forget_station() -> void:
	_back_to = null


## The building tools put down what was in hand.
func put_down() -> void:
	build.dropped()
	_come_back.call_deferred()


## A station moved meanwhile is no longer there: the map picks it at its new place.
func _come_back() -> void:
	if _back_to != null and not is_open("station") and Answers.ask("station", {"station": _back_to}) != null:
		open("station", {"station": _back_to})
	_back_to = null


## How far down the screen windows open: under the board with the money and what hangs from it.
func under_bar() -> float:
	return bar.reach() if bar != null else 8.0


func window(name_: String) -> Control:
	var found: Variant = _open.get(name_)
	return found if is_instance_valid(found) and not found.is_queued_for_deletion() else null


## Opens a window, setting it up with `args`, each a variable of it; one open already is only set up.
func open(name_: String, args := {}) -> Control:
	var made := window(name_)
	if name_ != "menu" and is_open("menu"):
		window("menu").close()
	if name_ in PLACES:
		for other in PLACES:
			if other != name_ and is_open(other):
				window(other).close()
	if name_ == "trains" and build != null and build.tool != "":
		build.take("")
	if made == null:
		made = load("res://game/windows/" + WINDOWS[name_]).new()
		made.stage = self
		for left: Dictionary in [_stood.get(name_, {}), _left.get(name_, {})]:
			for each: String in left:
				made.set(each, left[each])
		for each in args:
			made.set(each, args[each])
		_open[name_] = made
		_settles = 3
		made.closed.connect(_closed.bind(name_))
		# The help opens over the screen trains are bought on; a question stays over what opens meanwhile.
		var buying := window("buy")
		var over_dialog: bool = made.stands == KitWindow.Stands.DIALOG or buying != null and _topmost() == buying
		var on: Control = _over if made.stands == KitWindow.Stands.MENU else _dialogs if over_dialog else _windows
		on.add_child(made)
		if guide != null:
			guide.make_room()
	else:
		for each in args:
			made.set(each, args[each])
		made.move_to_front()
		made.refresh()
	return made


func toggle(name_: String, args := {}) -> void:
	var there := window(name_)
	if there == null:
		open(name_, args)
	elif there.closes:
		there.close()
	refresh_soon()


func is_open(name_: String) -> bool:
	return window(name_) != null


func _closed(name_: String) -> void:
	_remember(name_)
	_open.erase(name_)
	if guide != null:
		guide.make_room()


func _remember(name_: String) -> void:
	var there: Control = _open[name_]
	_left[name_] = {}
	_stood[name_] = {}
	for each: String in there.keeps + KitWindow.PLACED:
		(_stood if each in KitWindow.PLACED or each in KitWindow.OUTLIVES else _left)[name_][each] = there.get(each)


func _exit_tree() -> void:
	for name_: String in _open:
		if is_open(name_):
			_remember(name_)
	var places := {}
	for name_: String in _stood:
		places[name_] = {}
		for each in KitWindow.PLACED:
			places[name_][each] = _stood[name_][each]
	var file := FileAccess.open(PLACES_FILE, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(JSON.from_native(places)))


static func _placed_before() -> Dictionary:
	var told: Variant = JSON.parse_string(FileAccess.get_file_as_string(PLACES_FILE)) if FileAccess.file_exists(PLACES_FILE) else null
	var places: Variant = null if told == null else JSON.to_native(told)
	return places if places is Dictionary else {}


## Closes every window that can be closed; says whether there was any.
func close_all(but: Array = []) -> bool:
	var any := false
	for name_ in _open.keys():
		var there := window(name_)
		if there != null and there.closes and name_ not in but:
			there.close()
			any = true
	return any


## Whether a window standing in one of these ways is open.
func any_stands(ways: Array) -> bool:
	return _open.keys().any(func(name_: String) -> bool: return is_open(name_) and window(name_).stands in ways)


## The list, card or dialog on top of the windows, or null.
func _topmost() -> Control:
	for layer_: Control in [_over, _dialogs]:
		for number in range(layer_.get_child_count() - 1, -1, -1):
			var top: Control = layer_.get_child(number)
			if not top.is_queued_for_deletion() and (top is not KitWindow or top.is_processing()):
				return top
	return null


## Closes what lies on top, else gives up what is being built, else closes every window; with nothing to
## close, opens the menu.
func escape() -> void:
	var top := _topmost()
	if top is ListMenu or top is Popup_:
		top.queue_free()
	elif top != null and (top.closes or top.stands == KitWindow.Stands.DIALOG):
		if top.closes and top.escapes:
			top.close()
	elif give_up.is_valid() and give_up.call():
		pass
	elif not close_all():
		open("menu")


## Presses the main button of the dialog on top where Enter does so; says whether it did.
func _enter() -> bool:
	var top := _topmost()
	if top == null or not ENTERED.any(func(name_: String) -> bool: return window(name_) == top):
		return false
	for button: Button in top.find_children("*", "Button", true, false):
		if button.theme_type_variation == "Main" and button.is_visible_in_tree() and not button.disabled:
			button.pressed.emit()
			return true
	return false


func open_list(field: Control, list: Array, now: Variant, picked: Callable) -> void:
	var made := ListMenu.new()
	made.under = field.get_global_rect()
	made.list = list
	made.now = now
	made.picked = picked
	_over.add_child(made)


## Opens a small card under a button (kit/popup.gd).
func open_popup(field: Control, fill: Callable, typing := false) -> void:
	var made := Popup_.new()
	made.under = field.get_global_rect()
	made.fill = fill
	_over.add_child(made)
	if typing:
		made.start_typing()


## A press beside the field typed in ends the typing, and so does Escape, which does nothing else then; a
## press on a window brings it before the others.
func _input(event: InputEvent) -> void:
	var field := get_viewport().gui_get_focus_owner() as LineEdit
	if event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
		if field != null and not field.get_global_rect().has_point(event.position):
			field.release_focus()
		_bring_forward(event.position)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE and field != null:
		field.release_focus()
		get_viewport().set_input_as_handled()


func _bring_forward(at: Vector2) -> void:
	var pressed: Node = on_top(at)
	while pressed != null and pressed.get_parent() != _windows:
		pressed = pressed.get_parent()
	if pressed != null and pressed.get_index() < _windows.get_child_count() - 1:
		pressed.move_to_front()


## A wheel turned or fingers moved over a window or a bar, which had no use for it, leave the map alone.
func _unhandled_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.button_index in WHEELS or event is InputEventGesture) and on_top(event.position) != null:
		get_viewport().set_input_as_handled()


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or bar == null:
		return
	if event.keycode == KEY_ESCAPE and not event.echo:
		escape()
	elif event.keycode in ENTER and not event.echo and _enter():
		pass
	elif not event.echo and not event.is_command_or_control_pressed() and (build.press(event.keycode) or corner.press(event.keycode)):
		pass
	elif event.keycode in KEYS and not event.echo and not event.is_command_or_control_pressed():
		var wanted: String = KEYS[event.keycode]
		if is_open(wanted) or wanted not in LOCKED_WITH or not Spotlight.locked(wanted):
			toggle(wanted)
	elif event.keycode == KEY_SPACE and not event.echo:
		bar.pause()
	elif event.keycode in [KEY_MINUS, KEY_KP_SUBTRACT]:
		bar.faster(-1)
	elif event.keycode in [KEY_EQUAL, KEY_KP_ADD]:
		bar.faster(1)
	else:
		return
	get_viewport().set_input_as_handled()


## Tells the player what just happened, on a plate under the bar's board; `plain` for what neither was done nor
## went wrong.
func tell(notice: String, failed := false, plain := false) -> void:
	if bar != null:
		bar.tell(notice, failed, plain)


## Does something in the game and tells the player what went wrong, if anything did.
func act(what: String, args := {}) -> Dictionary:
	var done := Answers.act(what, args)
	if not done.get("ok", false) and done.get("message", "") != "":
		tell(done.message, true)
	refresh_soon()
	return done


## Fills the windows anew with the next frame, asking for all of it unless they only show another part of it.
func refresh_soon(asking := true) -> void:
	_soon = true
	fresh = fresh or asking


func _process(_delta: float) -> void:
	if not _reading.is_empty() and ResourceLoader.load_threaded_get_status(_reading[-1]) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		_scripts.append(ResourceLoader.load_threaded_get(_reading.pop_back()))
	if not _soon:
		return
	_soon = false
	for name_ in _open.keys():
		var there := window(name_)
		if there != null:
			there.refresh()
	for part in [bar, build, corner, notes]:
		if part != null:
			part.refresh()
	fresh = false


## Lets what lies under a resting mouse know of it once a window opened over it, or what lay there is gone, as a window
## closed or a button drawn anew: Godot tells only of a mouse that moves, and until then the map would take it for its
## own, or a tip would stay of what is covered now.
func _touch() -> void:
	if not is_inside_tree():
		return
	Core.answer_others()
	_settles = maxi(_settles - 1, 0)
	if _touched and _touched_at == mouse() and (_settles == 1 or get_viewport().gui_get_hovered_control() == null):
		var still := InputEventMouseMotion.new()
		still.position = _touched_at
		get_viewport().push_input(still, true)
	_touched = get_viewport().gui_get_hovered_control() != null
	_touched_at = mouse()


## Where to say the mouse is, for pictures.
func point(at: Vector2) -> void:
	_tips.pretended = at


func mouse() -> Vector2:
	return _tips.mouse()


## The piece on top at a place of the screen, the tips aside; null where the map lies bare.
func on_top(at: Vector2) -> Control:
	for number in range(_tips.get_index() - 1, -1, -1):
		var found := Tips.under(root.get_child(number), at)
		if found != null:
			return found
	return null


## The lens in use; Shift held shows satisfaction.
func lens() -> String:
	if Input.is_key_pressed(KEY_SHIFT) and not get_viewport().gui_get_focus_owner() is LineEdit:
		return "satisfaction"
	return corner.lens


# --- the tutorial -------------------------------------------------------------------------------------


## The tutorial's window stands over the windows and dialogs, or under them all while something else has to
## be read or settled first; its marks on the map lie under everything and its frames over it.
func put_guide(window_: Control, marks: Control, frames: Control) -> void:
	_guided.add_child(window_)
	_under.add_child(marks)
	_under.move_child(marks, 0)
	root.add_child(frames)
	root.move_child(frames, _tips.get_index())


func guide_behind(behind: bool) -> void:
	if behind != (_guided.get_index() < _windows.get_index()):
		root.move_child(_guided, (_windows if behind else _dialogs).get_index())


func keep_clear(left: float, right: float) -> void:
	if left != kept_left or right != kept_right:
		kept_left = left
		kept_right = right
		refresh_soon()
