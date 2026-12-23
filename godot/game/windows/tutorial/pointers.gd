## Marks on the map the cells the tutorial wants clicked: a pulsing line round each, its name on a tag over
## it, and at the edge of the map a swaying arrow towards one that is off it.
extends Control

const Look := preload("../kit/look.gd")
const Frames := preload("frames.gd")
const TopBar := preload("../top_bar.gd")

const WIDE := 4.0
const DARK := Color(0.08, 0.07, 0.06, 0.72)
const INSET := 46.0
const LENGTH := 52.0
const HEAD := 26.0
const RIM := 2.0
const SWAY := 10.0
const TAG := 6.0
## How far over the middle of its cell a tag stands, in cells.
const LIFT := 0.55
const LETTERS := 15

## The cells marked, each with what it is called or "", which of them the map names itself, and how much of
## the map the tutorial's window takes at the right.
var marked: Dictionary = {}
var named: Array = []
var covered := 0.0
## What says where a cell lies (steps.gd).
var steps: RefCounted


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func _process(_delta: float) -> void:
	if visible or not marked.is_empty():
		visible = not marked.is_empty()
		queue_redraw()


## The part of the map the bar along the top and the tutorial's window leave free.
func _clear() -> Rect2:
	return Rect2(0, TopBar.TALL, size.x - covered, size.y - TopBar.TALL)


## Where a place given in cell units shows in the window.
func _shown(place: Vector2) -> Vector2:
	return get_viewport().get_camera_3d().unproject_position(Vector3(place.x, 0.0, place.y) * Core.METRES)


func _at(cell: Vector2i) -> Vector2:
	return _shown(steps.middle_of(cell))


func in_sight(cell: Vector2i) -> bool:
	return _clear().has_point(_at(cell))


func _draw() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var corners := Core.points("corners")
	var hidden: Array = []
	for cell: Vector2i in marked:
		var middle: Vector2 = steps.middle_of(cell)
		var line := PackedVector2Array()
		for corner in corners:
			line.append(_shown(middle + corner))
		line.append(line[0])
		line.append(line[1])
		draw_polyline(line, Frames.brass(), WIDE, true)
		var at := _at(cell)
		if not _clear().has_point(at):
			hidden.append([at.distance_to(_clear().get_center()), at, marked[cell]])
		elif marked[cell] != "" and cell not in named:
			_tag(marked[cell], at - Vector2(0, LIFT * (line[0] - line[3]).length() / 2.0))
	var in_sight_ := hidden.size() < marked.size()
	hidden.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var pointed := false
	for each in hidden:
		if each[2] != "" or not in_sight_ and not pointed:
			_arrow(each[1], each[2])
		pointed = pointed or each[2] == ""


## A name on a dark tag whose foot stands in the middle of `at`.
func _tag(name_: String, at: Vector2) -> void:
	var words := Look.bold().get_string_size(name_, HORIZONTAL_ALIGNMENT_LEFT, -1, LETTERS)
	var box := Rect2(at - Vector2(words.x / 2.0 + TAG, words.y + TAG), words + Vector2(2.0 * TAG, TAG))
	draw_style_box(Look.flat(DARK, 5.0, Color.TRANSPARENT, 0, Vector2.ZERO), box)
	draw_string(Look.bold(), Vector2(box.position.x + TAG, box.end.y - TAG / 2.0 - Look.bold().get_descent(LETTERS)), name_, HORIZONTAL_ALIGNMENT_LEFT, -1, LETTERS, Frames.BRASS.lightened(0.15))


## A swaying arrow at the edge of the map towards a place off it.
func _arrow(to: Vector2, name_: String) -> void:
	var clear_ := _clear()
	var middle := clear_.get_center()
	var way := to - middle
	var half := clear_.size / 2.0 - Vector2(INSET, INSET)
	var share := minf(half.x / absf(way.x) if way.x != 0.0 else INF, half.y / absf(way.y) if way.y != 0.0 else INF)
	var along := way.normalized()
	var side := along.orthogonal()
	var tip := middle + way * share - along * SWAY * Frames.pulse()
	draw_line(tip - along * (LENGTH + RIM), tip - along * HEAD * 0.8, DARK, HEAD * 0.5 + 2.0 * RIM)
	draw_colored_polygon(PackedVector2Array([tip + along * 2.0 * RIM, tip - along * (HEAD + RIM) + side * (HEAD * 0.7 + 2.0 * RIM), tip - along * (HEAD + RIM) - side * (HEAD * 0.7 + 2.0 * RIM)]), DARK)
	draw_line(tip - along * LENGTH, tip - along * HEAD * 0.8, Frames.BRASS, HEAD * 0.5)
	draw_colored_polygon(PackedVector2Array([tip, tip - along * HEAD + side * HEAD * 0.7, tip - along * HEAD - side * HEAD * 0.7]), Frames.BRASS)
	if name_ != "":
		var words := Look.bold().get_string_size(name_, HORIZONTAL_ALIGNMENT_LEFT, -1, LETTERS)
		_tag(name_, tip - along * (LENGTH + 14.0 + words.x / 2.0 * absf(along.x)) + Vector2(0, words.y / 2.0 + TAG / 2.0))
