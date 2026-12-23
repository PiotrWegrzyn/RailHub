## The whole map printed small on paper (paper/paper.gd): the land, the track as plain thin lines, the
## stations as rings and what the view shows framed, the rest a little shaded. Pressing or dragging on it
## moves the view there and the wheel shows the part of the map round the view closer.
extends Control

const Paper := preload("paper/paper.gd")
const Frame := preload("paper/frame.gd")
const Ways := preload("paper/ways.gd")
const Bit := preload("kit/bit.gd")

## It takes as much of the screen as a square this big, its longer side no more than LONGEST.
const SIDE := 230.0
const LONGEST := 300.0
const ZOOMS := [1.0, 2.0, 4.0, 8.0]
const REACH := [2.0, 2.4, 2.8, 3.2]
const FINE := 0.7
## At most so many marks for what the search found, evenly picked among them all.
const MOST_FOUND := 3000

var stage: Node
var closer := 0
var _focus: Variant = null
var _held := false
var _paper: Paper
var _over: Over
var _frame: Frame
var _built := -1
var _stations: PackedVector2Array = []
## How much of a step closer the fingers on a trackpad have made so far.
var _pushed := 0.0


func _init() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	clip_contents = true


func _ready() -> void:
	_paper = Paper.new()
	_paper.fine = FINE
	_paper.rounding = 4.0
	_paper.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(_paper)
	_over = Over.new()
	_over.map = self
	_over.data = true
	_over.mouse_filter = MOUSE_FILTER_IGNORE
	_over.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(_over)


static func room() -> Vector2:
	var map := map_size()
	return (map * minf(SIDE / sqrt(map.x * map.y), LONGEST / maxf(map.x, map.y))).round()


static func map_size() -> Vector2:
	var size_: Array = Core.land().size
	return Vector2(size_[0], size_[1])


func _process(_delta: float) -> void:
	var version: int = Core.ask("versions").built
	if version != _built:
		_built = version
		_stations = PackedVector2Array()
		for built in Core.ask("built"):
			if built.what == "station":
				_stations.append(Core.centre(built.cell))
	if not _held:
		_focus = stage.view_middle()
	_frame = Frame.of(size, map_size(), ZOOMS[closer], _focus)
	_paper.show_view(_frame, Ways.plain())
	_over.queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_held = event.pressed
			if _held:
				_go(event.position)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_come_closer(1.0)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_come_closer(-1.0)
		accept_event()
	elif event is InputEventPanGesture:
		_come_closer(-event.delta.y)
		accept_event()
	elif event is InputEventMouseMotion and _held:
		_go(event.position)


func _come_closer(by: float) -> void:
	_pushed += by
	var whole := int(_pushed)
	_pushed -= whole
	closer = clampi(closer + whole, 0, ZOOMS.size() - 1)


func _go(at: Vector2) -> void:
	stage.go_to(_frame.to_map(at.clamp(Vector2.ZERO, size)))


class Over extends "kit/bit.gd":
	const MARK := Palette.WALNUT
	const HALO := Color(0.99, 0.97, 0.93, 0.95)
	const SHADE := Color(Palette.WALNUT, 0.09)
	const FOUND := Color(0.0, 0.47, 0.6)

	var map: Control

	func _draw() -> void:
		var frame: Variant = map._frame
		if frame == null:
			return
		var reach: float = map.REACH[map.closer]
		for station in map._stations:
			var at: Vector2 = frame.to_screen(station)
			disc(at, reach + 0.5, MARK)
			disc(at, reach - 0.8, Palette.FACE)
		var view := PackedVector2Array()
		for corner in map.stage.view_corners():
			view.append(frame.to_screen(corner))
		if view.size() == 4:
			_shade_round(view)
			view.append(view[0])
			draw_polyline(view, MARK, 3.4, true)
			draw_polyline(view, HALO, 1.4, true)
		if map.stage.is_open("search"):
			var found: Array = map.stage.outlined_now
			for number in range(0, found.size(), maxi(1, found.size() / MOST_FOUND)):
				draw_rect(Rect2(frame.to_screen(Core.centre(found[number])) - Vector2(1.5, 1.5), Vector2(3, 3)), FOUND)
		if map.closer > 0:
			var label := "x%d" % int(map.ZOOMS[map.closer])
			var at := Vector2(size.x - 7.0, 12.0)
			for off in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
				write_right(at + off, label, HALO, Look.BODY, true)
			write_right(at, label, Palette.INK, Look.BODY, true)

	## Shades the paper past each side of the view in turn, each piece once.
	func _shade_round(view: PackedVector2Array) -> void:
		var middle := (view[0] + view[2]) / 2.0
		var left: Array = [PackedVector2Array([Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)])]
		for i in 4:
			var way := (view[(i + 1) % 4] - view[i]).normalized()
			var out := way.orthogonal()
			if out.dot(view[i] - middle) < 0.0:
				out = -out
			var far := 4000.0
			var past := PackedVector2Array([view[i] - way * far, view[i] + way * far, view[i] + (way + out) * far, view[i] + (out - way) * far])
			var kept: Array = []
			for piece in left:
				for part in Geometry2D.intersect_polygons(piece, past):
					draw_colored_polygon(part, SHADE)
				kept.append_array(Geometry2D.clip_polygons(piece, past))
			left = kept


## The world on paper with where the game's map lies framed on it, a faint cross leading there.
class World extends "kit/bit.gd":
	const PAPER := preload("textures/world.webp")
	const NORTH := 84.0
	const SOUTH := -60.0
	const LEAST := 6.0
	const CROSS := Color(Palette.BRONZE_DARK, 0.4)

	func _init() -> void:
		data = true
		mouse_filter = MOUSE_FILTER_STOP
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR

	static func room_() -> Vector2:
		return Vector2(300, 120)

	func _at(lon: float, lat: float) -> Vector2:
		return Vector2((lon + 180.0) / 360.0 * size.x, (NORTH - lat) / (NORTH - SOUTH) * size.y)

	func _draw() -> void:
		draw_texture_rect(PAPER, Rect2(Vector2.ZERO, size), false)
		var bounds: Dictionary = Core.land().bounds
		var here := Rect2(_at(bounds.west, bounds.north), Vector2.ZERO).expand(_at(bounds.east, bounds.south))
		here = here.grow_individual(maxf(0.0, LEAST - here.size.x) / 2.0, maxf(0.0, LEAST - here.size.y) / 2.0, maxf(0.0, LEAST - here.size.x) / 2.0, maxf(0.0, LEAST - here.size.y) / 2.0)
		var middle := here.get_center()
		draw_line(Vector2(0, middle.y), Vector2(here.position.x, middle.y), CROSS)
		draw_line(Vector2(here.end.x, middle.y), Vector2(size.x, middle.y), CROSS)
		draw_line(Vector2(middle.x, 0), Vector2(middle.x, here.position.y), CROSS)
		draw_line(Vector2(middle.x, here.end.y), Vector2(middle.x, size.y), CROSS)
		draw_rect(here, Palette.WALNUT, false, 3.4)
		draw_rect(here, Color(0.99, 0.97, 0.93, 0.95), false, 1.4)
