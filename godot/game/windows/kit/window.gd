## A window of the control room: a frame of fluted walnut with a bronze rim, on it a tile with the
## window's icon, its title in spaced capitals and round buttons, the cross last, and what it holds on
## a cream page under them, scrolling while the title stays put. A window extends this, says in `head`
## what stands on the wood and fills its page in `build` and, below what scrolls, its `foot`.
extends Control

const Board := preload("board.gd")
const Rows := preload("rows.gd")
const Look := preload("look.gd")
const Palette := preload("palette.gd")
const Icons := preload("icons.gd")
const Words := preload("words.gd")
const Bits := preload("bits.gd")
const Sound := preload("sound.gd")
const Answers := preload("../answers.gd")

signal closed

enum Stands { WHOLE, MIDDLE, SIDE, DIALOG, MENU, FREE }

const TILE := 42.0
const FILLED_EVERY := 0.15
const TIME := 0.14
## What of where the player moved a window and how big they made it lasts to its next opening.
const PLACED: Array[String] = ["_moved", "_was_moved", "_grown"]
## The sizes a title is written in, the first that fits.
const TITLE_SIZES: Array[int] = [19, 17, 15]
## What else of a window outlives the game it was open in: the tab it is on and the recipes written out.
const OUTLIVES: Array[String] = ["tab", "chapter", "books"]
## The least a window can be made.
const LEAST := Vector2(340, 240)
## The room left inside what scrolls for the shadows of its buttons, which it would cut off.
const SHADOW := 5.0

## Where it stands: over the whole screen under the bar, in its middle, at its left side, in the middle
## over the dimmed map, hanging under a button, or where `place` puts it.
var stands := Stands.MIDDLE
## Whether a dialog can be put elsewhere and pulled bigger all the same.
var loose := false
## How big it is; no height makes it as tall as what it holds.
var wanted := Vector2(560, 460)
## The tallest a window as tall as what it holds may get, 0 for all the room there is.
var most := 0.0
## Whether its page scrolls as one; if not, it lays its page out itself, down to the foot.
var scrolls := true
var closes := true
## Whether Escape closes it too, not only its cross.
var escapes := true
## The names of what is chosen in it that lasts to its next opening in the same game.
var keeps: Array[String] = []
## The upper right corner of a menu.
var corner := Vector2.ZERO
var stage: Node
## Its page fills it from one side to the other: what stands on the page keeps its own room.
var page_room := Vector2(14, 12)

var _wood: PanelContainer
var _head: HBoxContainer
var _page: PanelContainer
var _scroll: ScrollContainer
var _box: VBoxContainer
var _foot: VBoxContainer
var _since := 0.0
var _dragged := false
var _moved := Vector2.ZERO
var _was_moved := false
## How much bigger than it is by itself the player made it.
var _grown := Vector2.ZERO
var _grip: Control


## What stands on its wood: {title, icon, lamps: [lit, total], subtitle, count, buttons: [[icon, what it does, action], ...]}
func head() -> Dictionary:
	return {"title": "", "icon": ""}


func build(_ui: Rows) -> void:
	pass


func foot(_ui: Rows) -> void:
	pass


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP if stands in [Stands.DIALOG, Stands.MENU] else Control.MOUSE_FILTER_IGNORE
	_wood = Board.wood()
	_wood.mouse_filter = Control.MOUSE_FILTER_STOP
	# what is pressed on none of its pieces comes to the wood
	_wood.gui_input.connect(_drag)
	add_child(_wood)
	var whole := VBoxContainer.new()
	whole.add_theme_constant_override("separation", 9)
	whole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_wood.add_child(whole)
	_head = HBoxContainer.new()
	_head.add_theme_constant_override("separation", 8)
	_head.mouse_filter = Control.MOUSE_FILTER_PASS
	_head.custom_minimum_size.y = TILE
	whole.add_child(_head)
	_page = Board.page()
	var clear := SHADOW if scrolls else 0.0
	_page.margins(page_room.x - clear, page_room.y - clear, page_room.x - clear, page_room.y - clear)
	_page.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_page.mouse_filter = Control.MOUSE_FILTER_PASS
	whole.add_child(_page)
	var held := VBoxContainer.new()
	held.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_page.add_child(held)
	_box = VBoxContainer.new()
	_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_box.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_box.mouse_filter = Control.MOUSE_FILTER_PASS
	if scrolls:
		_scroll = ScrollContainer.new()
		_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
		var room := MarginContainer.new()
		for side in ["left", "right", "top", "bottom"]:
			room.add_theme_constant_override("margin_" + side, int(SHADOW))
		room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		room.size_flags_vertical = Control.SIZE_EXPAND_FILL
		room.mouse_filter = Control.MOUSE_FILTER_PASS
		room.add_child(_box)
		_scroll.add_child(room)
		held.add_child(_scroll)
	else:
		held.add_child(_box)
	_foot = VBoxContainer.new()
	_foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	held.add_child(_foot)
	if _moves() and wanted.y > 0.0:
		_grip = Grip.new()
		_grip.dragged = _resize
		add_child(_grip)
	refresh()
	_lay()
	_come()


func _process(delta: float) -> void:
	_since += delta
	if _since >= FILLED_EVERY:
		refresh()
	_lay()


## Fills the window anew from what the game says now.
func refresh() -> void:
	_since = 0.0
	if not is_inside_tree() or is_queued_for_deletion():
		return
	_fill_head()
	var ui := Rows.of(_box)
	build(ui)
	ui.done()
	ui = Rows.of(_foot)
	foot(ui)
	ui.done()
	_foot.visible = _foot.get_child_count() > 0


func _fill_head() -> void:
	var told := head()
	var ui := Rows.of(_head)
	if told.get("icon", "") != "":
		ui.draw(Tile, told.icon)
		ui.space(2)
	var words := ui.column({"gap": 1, "stand": "middle"})
	var title: Label = words.text(told.title.to_upper(), "bone", {"cut": true})
	if not title.resized.is_connected(_fit_title):
		title.add_theme_font_override("font", Look.spaced(2, true))
		title.resized.connect(_fit_title.bind(title))
	_fit_title(title)
	if title.get_meta("cut_short"):
		title.set_meta("tip", told.title)
	if told.has("lamps") or told.get("subtitle", "") != "":
		var second := words.row({"gap": 8})
		if told.has("lamps"):
			second.draw(Bits.Lamps, told.lamps)
		second.text(told.get("subtitle", ""), "dim", {"cut": true, "fill": true, "size": 14})
	for button in told.get("buttons", []):
		ui.knob(button[0], button[2], {"tip": button[1]})
	if closes:
		ui.knob(Icons.TIMES, close, {"tip": "Close (Esc)" if escapes else "Close"})
	ui.done()


## Writes a title as large as fits, and notes whether it is cut even at the smallest.
static func _fit_title(title: Label) -> void:
	var font := Look.spaced(2, true)
	var fits := TITLE_SIZES.filter(func(size_: int) -> bool: return title.size.x <= 0.0 or font.get_string_size(title.text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x <= title.size.x)
	title.set_meta("cut_short", fits.is_empty())
	var wanted_: int = TITLE_SIZES[-1] if fits.is_empty() else fits[0]
	if title.get_theme_font_size("font_size") != wanted_:
		title.add_theme_font_size_override("font_size", wanted_)


class Tile extends "bit.gd":
	func room() -> Vector2:
		return Vector2(42, 42)

	func _draw() -> void:
		draw_style_box(Look.plate(Color("3F4247"), Color("232528"), Color("8F6C48"), Color("4A3522"), 10.0, 1.2, 0.35), Rect2(Vector2.ZERO, size))
		write_middle(size / 2.0, data, Palette.BONE, 18)


## The corner it is made bigger and smaller by.
class Grip extends "bit.gd":
	var dragged: Callable
	var _held := false

	func _init() -> void:
		mouse_default_cursor_shape = Control.CURSOR_FDIAGSIZE
		mouse_filter = Control.MOUSE_FILTER_STOP
		size = Vector2(20, 20)
		data = true

	func _draw() -> void:
		for k in 3:
			var out := 5.0 + 4.0 * k
			draw_line(Vector2(size.x - 4.0, size.y - out), Vector2(size.x - out, size.y - 4.0), Palette.BRONZE_LIGHT, 1.3, true)

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
			_held = event.pressed
			accept_event()
		elif event is InputEventMouseMotion and _held:
			dragged.call(event.relative)


## Makes it so much bigger, its upper left corner staying where it is.
func _resize(by: Vector2) -> void:
	var least := _wood.get_combined_minimum_size().max(LEAST)
	var now := _wood.size
	by = (now + by).clamp(least, (size - _wood.position - Vector2(8, 8)).max(least)) - now
	var corner_ := _wood.position
	_grown = now + by - wanted
	_lay()
	if _wood.position != corner_:
		_moved += corner_ - _wood.position
		_was_moved = true
		_lay()


## Puts the window in its place, as tall as what it holds where it has no height of its own.
func _lay() -> void:
	var screen := size
	var top: float = stage.call("under_bar") if stage != null else 66.0
	var left: float = stage.kept_left if stage != null else 0.0
	var right: float = screen.x - (stage.kept_right if stage != null else 0.0)
	if stands == Stands.WHOLE:
		_wood.position = Vector2(0, top)
		_wood.size = Vector2(right, screen.y - top)
		return
	var room := screen.y - top - 8.0
	if stands in [Stands.SIDE, Stands.FREE]:
		room = minf(room, screen.y - 86.0)
	if most > 0.0:
		room = minf(room, most)
	var across := right - left if stands in [Stands.MIDDLE, Stands.DIALOG] else screen.x
	var box := (wanted + _grown).min(Vector2(across - 16.0, room))
	if wanted.y <= 0.0:
		_wood.size.x = box.x
		var over := _wood.get_combined_minimum_size().y
		if _scroll != null:
			var inside := (_scroll.get_child(0) as Control).get_combined_minimum_size().y
			over -= _scroll.custom_minimum_size.y
			_scroll.custom_minimum_size.y = minf(inside, room - over)
			over += _scroll.custom_minimum_size.y
		box.y = minf(over, room)
	_wood.size = box
	match stands:
		Stands.MIDDLE: _wood.position = Vector2((left + right - box.x) / 2.0, top)
		Stands.SIDE: _wood.position = Vector2(16, maxf(top, 78.0))
		Stands.DIALOG: _wood.position = Vector2((left + right - box.x) / 2.0, maxf((screen.y - box.y) / 2.0, top))
		Stands.MENU: _wood.position = Vector2(clampf(corner.x - box.x, 8.0, screen.x - box.x - 8.0), corner.y)
		Stands.FREE: _wood.position = place(screen, box)
	if _was_moved:
		_wood.position = (_wood.position + _moved).clamp(Vector2(40.0 - box.x, top - 20.0), screen - Vector2(40, 60))
	_wood.position = _wood.position.round()
	if _grip != null:
		_grip.position = _wood.position + _wood.size - _grip.size


## Where the upper left corner of a window this big that `stands` FREE stands on the screen.
func place(_screen: Vector2, _size: Vector2) -> Vector2:
	return Vector2(16, 78)


## Where a drawer this wide stands: out of the side of the window it belongs to, level with its top.
func beside(owner_: Control, screen: Vector2, wide: float) -> Vector2:
	var from: Rect2 = owner_.rect()
	return Vector2(from.end.x + 4.0 if from.end.x + wide + 8.0 <= screen.x else from.position.x - wide - 4.0, from.position.y)


func rect() -> Rect2:
	return _wood.get_global_rect()


## Whether the player can put it elsewhere and pull it bigger: all but the questions, the menu and what takes the
## whole map.
func _moves() -> bool:
	return loose or stands in [Stands.MIDDLE, Stands.SIDE, Stands.FREE]


func _drag(event: InputEvent) -> void:
	if not _moves():
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragged = event.pressed
		if event.pressed:
			move_to_front()
	elif event is InputEventMouseMotion and _dragged:
		_moved += event.relative
		_was_moved = true
		_lay()


func _gui_input(event: InputEvent) -> void:
	if stands == Stands.MENU and event is InputEventMouseButton and event.pressed:
		accept_event()
		close()


func _draw() -> void:
	if stands == Stands.DIALOG:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.08, 0.05, 0.03, 0.45))


func _come() -> void:
	Sound.play("open")
	if stage != null and stage.get("still"):
		return
	modulate.a = 0.0
	var way := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	way.tween_property(self, "modulate:a", 1.0, TIME)
	position.y = 10.0
	way.tween_property(self, "position:y", 0.0, TIME)


func close() -> void:
	if is_queued_for_deletion() or not is_processing():
		return
	Sound.play("close")
	set_process(false)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	closed.emit()
	if stage == null or stage.get("still") or not is_inside_tree():
		queue_free()
		return
	var way := create_tween().set_parallel()
	way.tween_property(self, "modulate:a", 0.0, 0.09)
	way.chain().tween_callback(queue_free)
