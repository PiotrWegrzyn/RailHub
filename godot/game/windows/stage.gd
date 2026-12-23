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
const Answers := preload("answers.gd")

## The player wants to see a cell of the map.
signal looked_at(cell: Vector2i)
## The player took a tool to build with, or put it away ("" for none), with what it is to build.
signal tool_taken(tool: String, args: Dictionary)
## The player leaves for the main menu.
signal left
## The player wants a save loaded in place of this game.
signal load_wanted(name_: String)

## The windows by the names they are opened by.
const WINDOWS := {
	"menu": "game_menu.gd",
	"leave": "leave_dialog.gd",
	"saves": "saves_window.gd",
	"station": "station_window.gd",
	"stations": "stations_window.gd",
	"trains": "trains_window.gd",
	"buy": "buy_train.gd",
	"boards": "tiles_window.gd",
	"reports": "reports_window.gd",
	"help": "help_window.gd",
	"search": "search_window.gd",
	"cell": "hex_details.gd",
	"port": "port_window.gd",
	"month": "month_window.gd",
	"goal": "goal_dialog.gd",
	"land": "land_dialog.gd",
	"gallery": "gallery.gd",
}

## The keys opening windows.
const KEYS := {KEY_H: "help", KEY_Y: "boards", KEY_G: "reports", KEY_F5: "saves", KEY_T: "trains", KEY_S: "stations", KEY_F: "search"}

## Whether windows come and go at once, as pictures of them want.
var still := false
var root: Control
var bar: Control
var _under: Control
var _windows: Control
var _over: Control
var _tips: Control
var _open: Dictionary = {}
var _soon := false


func _ready() -> void:
	layer = 10
	Rows.stage = self
	root = _layer(self)
	root.theme = Look.theme()
	add_child(Sound.new())
	_under = _layer(root)
	_windows = _layer(root)
	_over = _layer(root)
	_tips = Tips.new()
	root.add_child(_tips)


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


## How far down the screen windows open: under the board with the money and what hangs from it.
func under_bar() -> float:
	return bar.reach() if bar != null else 8.0


func window(name_: String) -> Control:
	var found: Variant = _open.get(name_)
	return found if is_instance_valid(found) and not found.is_queued_for_deletion() else null


## Opens a window, setting it up with `args`, each a variable of it; one open already is only set up.
func open(name_: String, args := {}) -> Control:
	var made := window(name_)
	if made == null:
		made = load("res://game/windows/" + WINDOWS[name_]).new()
		made.stage = self
		for each in args:
			made.set(each, args[each])
		_open[name_] = made
		made.closed.connect(func() -> void: _open.erase(name_))
		var dialog: bool = made.stands in [KitWindow.Stands.DIALOG, KitWindow.Stands.MENU]
		(_over if dialog else _windows).add_child(made)
	else:
		for each in args:
			made.set(each, args[each])
		made.move_to_front()
		made.refresh()
	return made


func toggle(name_: String, args := {}) -> void:
	var there := window(name_)
	if there != null:
		there.close()
	else:
		open(name_, args)
	refresh_soon()


func is_open(name_: String) -> bool:
	return window(name_) != null


func close_all() -> void:
	for name_ in _open.keys():
		var there := window(name_)
		if there != null:
			there.close()


func any_open() -> bool:
	for name_ in _open:
		if window(name_) != null:
			return true
	return false


## Closes what lies on top; with nothing to close, opens the menu.
func escape() -> void:
	for number in range(_over.get_child_count() - 1, -1, -1):
		var top := _over.get_child(number)
		if top is ListMenu or top is Popup_:
			top.queue_free()
			return
		if top is KitWindow and top.is_processing() and top.closes:
			top.close()
			return
	if any_open():
		for name_ in _open.keys():
			var there := window(name_)
			if there != null and there.step_back():
				refresh_soon()
				return
		close_all()
	else:
		open("menu")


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


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or bar == null:
		return
	if event.keycode == KEY_ESCAPE and not event.echo:
		escape()
	elif event.keycode in KEYS and not event.echo and not event.is_command_or_control_pressed():
		toggle(KEYS[event.keycode])
	elif event.keycode == KEY_SPACE and not event.echo:
		bar.pause()
	elif event.keycode in [KEY_MINUS, KEY_KP_SUBTRACT]:
		bar.faster(-1)
	elif event.keycode in [KEY_EQUAL, KEY_KP_ADD]:
		bar.faster(1)
	else:
		return
	get_viewport().set_input_as_handled()


## Tells the player what just happened, on a plate under the bar's board.
func tell(notice: String, failed := false) -> void:
	if bar != null:
		bar.tell(notice, failed)


## Does something in the game and tells the player what went wrong, if anything did.
func act(what: String, args := {}) -> Dictionary:
	var done := Answers.act(what, args)
	if not done.get("ok", false) and done.get("message", "") != "":
		tell(done.message, true)
	refresh_soon()
	return done


func refresh_soon() -> void:
	_soon = true


func _process(_delta: float) -> void:
	if not _soon:
		return
	_soon = false
	for name_ in _open.keys():
		var there := window(name_)
		if there != null:
			there.refresh()
	if bar != null:
		bar.refresh()


## Where to say the mouse is, for pictures.
func point(at: Vector2) -> void:
	_tips.pretended = at
