## What is shown while a game is made ready: walnut with a cream card in its middle saying what is being
## done, how far it has got and a tip. Once the game stands the screen breaks into hexes that fall away from
## its middle outwards and show it, each carrying the part of the screen it covered.
extends CanvasLayer

const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Board := preload("kit/board.gd")
const Bit := preload("kit/bit.gd")
const Told := preload("data/told.gd")

signal gone

const WIDE := 460.0
const HEX := 40.0
const CRACKING := 0.35
const SPREADING := 0.6
const JITTER := 0.15
const GRAVITY := 2600.0
## The most a frame moves the hexes on, so that the slow first frames of a game can't skip their fall.
const LONGEST_STEP := 0.1
## How much of the bar is full once the game stands and only has to be drawn.
const STANDS := 0.7
## The group it is in while it hides the game, for what goes on by itself to wait for it.
const HIDES := "hides_the_game"

## What is being done; with nothing the make-believe work of a new game.
var doing := ""
## Whether the new game is a random place, which the joke is for.
var random_place := false
## How far it has got, from 0 to 1 with a few words of it, or null while nobody knows.
var share: Variant = null
var progress := ""

var _held: Control
var _wall: Control
var _year_line: Label
var _card: PanelContainer
var _work_line: Label
var _progress_line: Label
var _tip_line: Label
var _bar: Bar
var _pieces: Pieces
var _seconds := 0.0
var _work: Array = []
var _tips: Array = []


func _ready() -> void:
	add_to_group(HIDES)
	layer = 50
	var words: Dictionary = Told.words().waiting
	_work = words.work.duplicate()
	_tips = words.tips.duplicate()
	_work.shuffle()
	_tips.shuffle()
	_held = Control.new()
	_held.theme = Look.theme()
	_held.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_held.mouse_filter = Control.MOUSE_FILTER_STOP
	# an arrow held down moves the map only while nothing has the focus
	_held.focus_mode = Control.FOCUS_ALL
	add_child(_held)
	_held.grab_focus()
	_wall = Board.wood(0.0, 0.0, 0.0)
	for part in ["rim_width", "edge", "sunk"]:
		_wall.paint(part, 0.0)
	_wall.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_held.add_child(_wall)
	var middle := CenterContainer.new()
	middle.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_held.add_child(middle)
	_card = Board.page(12.0, 22.0)
	middle.add_child(_card)
	var lines := VBoxContainer.new()
	lines.custom_minimum_size.x = WIDE
	lines.add_theme_constant_override("separation", 7)
	_card.add_child(lines)
	_work_line = _line(lines, Look.HEAD, Palette.INK)
	_progress_line = _line(lines, Look.BODY, Palette.MUTED)
	_year_line = _line(lines, Look.BODY, Palette.INK)
	_year_line.hide()
	_bar = Bar.new()
	_bar.custom_minimum_size.y = 12.0
	lines.add_child(_bar)
	_tip_line = _line(lines, Look.BODY, Palette.MUTED)
	_tip_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tip_line.custom_minimum_size.y = 42.0
	put_version(_held)
	_say()


## Shows what is behind the screen, the map a new game had in a year, or with 0 the wood again.
func show_behind(year: int) -> void:
	_wall.visible = year == 0
	_year_line.visible = year != 0
	_year_line.text = "The map in %d" % year


static func _line(into: Control, size: int, colour: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", colour)
	into.add_child(label)
	return label


## The game's version (project.godot), small in the lower right corner, here and in the main menu.
static func put_version(on: Control) -> void:
	var version := _line(on, Look.SMALL, Palette.BONE_DIM)
	version.text = "v" + ProjectSettings.get_setting("application/config/version")
	version.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6))
	version.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	version.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	version.grow_vertical = Control.GROW_DIRECTION_BEGIN
	version.position -= Vector2(10, 6)


## Nothing pressed or turned meanwhile is meant for the game behind the screen.
func _input(event: InputEvent) -> void:
	if _pieces == null and event is not InputEventMouseMotion:
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	_seconds += minf(delta, LONGEST_STEP) if _pieces != null else delta
	if _pieces == null:
		_say()
		return
	_pieces.show_at(_seconds)
	if _pieces.fallen(_seconds):
		gone.emit()
		queue_free()


func _say() -> void:
	var words: Dictionary = Told.words().waiting
	_work_line.text = "%s%s" % [doing if doing != "" else _make_believe(words), ".".repeat(1 + int(_seconds * 2.0) % 3)]
	_progress_line.text = progress
	_progress_line.visible = progress != ""
	_bar.visible = share != null
	_bar.show_data(share)
	_tip_line.text = "Tip: %s" % _tips[int(_seconds / words.tip_seconds) % _tips.size()]


func _make_believe(words: Dictionary) -> String:
	var since := _seconds
	if random_place:
		var joking: float = words.joke_seconds * words.jokes.size()
		if since < joking:
			return words.jokes[int(since / words.joke_seconds)]
		since -= joking
	return _work[int(since / words.work_seconds) % _work.size()]


## Waits until the map of a game has drawn what shows of it, or is put away.
static func drawn(of: Node) -> void:
	var map: Node = of.parts.map
	var tree := of.get_tree()
	for frame in 5:
		await tree.process_frame
	while is_instance_valid(map) and not map.drawn():
		await tree.process_frame


## Breaks the screen up over the game it was waiting for.
func finish() -> void:
	await RenderingServer.frame_post_draw
	var picture := ImageTexture.create_from_image(get_viewport().get_texture().get_image())
	remove_from_group(HIDES)
	_pieces = Pieces.new()
	_pieces.picture = picture
	_pieces.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pieces.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_pieces)
	_pieces.break_up(_held.size)
	_held.queue_free()
	_seconds = 0.0


## How far it has got, bronze filling a beige track.
class Bar extends Bit:
	func _draw() -> void:
		box(Rect2(Vector2.ZERO, size), Palette.TRACK, size.y / 2.0, Palette.BEIGE, 1)
		if data != null and data > 0.0:
			box(Rect2(0, 0, maxf(size.y, size.x * data), size.y), Palette.BRONZE, size.y / 2.0)


## The hexes the screen breaks into.
class Pieces extends Control:
	var picture: Texture2D
	var _homes: PackedVector2Array = []
	var _falls: PackedFloat32Array = []
	var _thrown: PackedVector2Array = []
	var _spins: PackedFloat32Array = []
	var _shown_at := 0.0
	var _whole := Vector2.ONE

	func break_up(whole: Vector2) -> void:
		_whole = whole
		var step := Vector2(HEX * 1.5, HEX * sqrt(3.0))
		var reach := whole.length() / 2.0
		for row in int(whole.y / step.y) + 2:
			for col in int(whole.x / step.x) + 2:
				var home := Vector2(col * step.x, row * step.y + (col % 2) * step.y / 2.0)
				var out := home - whole / 2.0
				_homes.append(home)
				_falls.append(CRACKING + out.length() / reach * SPREADING + randf_range(0.0, JITTER))
				_thrown.append(Vector2(out.x / reach * 150.0 + randf_range(-60.0, 60.0), randf_range(-260.0, -40.0)))
				_spins.append(randf_range(-4.0, 4.0))

	func show_at(seconds: float) -> void:
		_shown_at = seconds
		queue_redraw()

	func _place(number: int, seconds: float) -> Vector2:
		var falling := maxf(seconds - _falls[number], 0.0)
		return _homes[number] + _thrown[number] * falling + Vector2(0.0, GRAVITY * falling * falling / 2.0)

	func fallen(seconds: float) -> bool:
		for number in _homes.size():
			if _place(number, seconds).y - HEX <= _whole.y:
				return false
		return true

	func _draw() -> void:
		var corners := PackedVector2Array()
		for number in 6:
			corners.append(Vector2.from_angle(number * PI / 3.0))
		var crack := Color(0, 0, 0, 0.55 * minf(_shown_at / CRACKING, 1.0))
		var rim := corners.duplicate()
		rim.append(corners[0])
		for number in 7:
			rim[number] *= HEX
		for number in _homes.size():
			var place := _place(number, _shown_at)
			if place.y - HEX > _whole.y:
				continue
			var cut := PackedVector2Array()
			var from := PackedVector2Array()
			for corner in corners:
				cut.append(corner * (HEX + 0.6))
				from.append((_homes[number] + corner * (HEX + 0.6)) / _whole)
			draw_set_transform(place, _spins[number] * maxf(_shown_at - _falls[number], 0.0))
			draw_colored_polygon(cut, Color.WHITE, from, picture)
			draw_polyline(rim, crack, 1.5, true)
		draw_set_transform(Vector2.ZERO)
