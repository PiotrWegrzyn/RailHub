## Pulsing brass frames round the buttons the tutorial wants clicked (kit/spotlight.gd), each scrolled into
## sight once, and an arrow from a good to the car it is to be dropped on. A button another window covers has
## none.
extends Control

const Spotlight := preload("../kit/spotlight.gd")
const Look := preload("../kit/look.gd")
const Tips := preload("../kit/tips.gd")

const BRASS := Color(0.86, 0.66, 0.32)
const BEATS := 1.5
const REACH := 3.0
const ARROW := 4.0
const HEAD := 13.0
const LOOKED_EVERY := 0.15

var stage: Node
## Whether the first of the two is to be dragged onto the second.
var drags := false
var _scrolled: Dictionary = {}
var _wanted: Array = []
## Where the buttons wanted stand that show, by their names.
var _shown: Dictionary = {}
var _since := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


## Where the pulse is, from 0 to 1.
static func pulse() -> float:
	return 0.5 + 0.5 * sin(Time.get_ticks_msec() / 1000.0 * BEATS * TAU)


static func brass() -> Color:
	return Color(BRASS, 0.45 + 0.55 * pulse())


func _process(delta: float) -> void:
	if Spotlight.wanted != _wanted:
		_wanted = Spotlight.wanted.duplicate()
		_scrolled.clear()
		_since = LOOKED_EVERY
	_since += delta
	if _since >= LOOKED_EVERY:
		_since = 0.0
		_look()
	if not _shown.is_empty() or visible:
		visible = not _shown.is_empty()
		queue_redraw()


func _look() -> void:
	_shown.clear()
	for name_: String in _wanted:
		var piece := Spotlight.piece(name_)
		if piece == null:
			continue
		if not _scrolled.has(name_):
			_scrolled[name_] = true
			# what is dragged lies just under what it is dropped on, so that one in the middle leaves both in sight
			if not drags or name_ == _wanted[-1]:
				_bring_into_sight(piece)
		var seen := _seen_of(piece)
		if seen.has_area() and _is_on_top(piece, seen.get_center()):
			_shown[name_] = piece


static func _bring_into_sight(piece: Control) -> void:
	var over := piece.get_parent()
	while over != null and not over is ScrollContainer:
		over = over.get_parent()
	if over == null:
		return
	var box: Rect2 = over.get_global_rect()
	var here := piece.get_global_rect()
	if here.position.y < box.position.y or here.end.y > box.end.y:
		over.scroll_vertical += int(here.get_center().y - box.get_center().y)


## The part of a button that shows in what scrolls round it.
static func _seen_of(piece: Control) -> Rect2:
	var found := piece.get_global_rect()
	var over := piece.get_parent() as Control
	while over != null:
		if over is ScrollContainer or over.clip_contents:
			found = found.intersection(over.get_global_rect())
		over = over.get_parent() as Control
	return found


func _is_on_top(piece: Control, at: Vector2) -> bool:
	var top := Tips.under(stage.root, at)
	return top == null or top == piece or piece.is_ancestor_of(top) or top.is_ancestor_of(piece)


func _draw() -> void:
	var places: Array[Rect2] = []
	for name_: String in _shown:
		if not is_instance_valid(_shown[name_]):
			continue
		var seen := _seen_of(_shown[name_])
		places.append(seen)
		draw_style_box(Look.flat(Color.TRANSPARENT, 7.0, brass(), 3, Vector2.ZERO), seen.grow(REACH + 2.0 * pulse()))
	if drags and places.size() == 2 and _wanted.size() == 2:
		_arrow(Vector2(places[0].get_center().x, places[0].position.y + 6.0), Vector2(places[1].get_center().x, places[1].end.y + 4.0))


## An arrow with a dot running along it the way to drag.
func _arrow(from: Vector2, to: Vector2) -> void:
	var along := (to - from).normalized()
	var neck := to - along * HEAD
	var side := along.orthogonal() * HEAD * 0.6
	var colour := Color(BRASS, 0.95)
	draw_line(from, neck, colour, ARROW, true)
	draw_colored_polygon(PackedVector2Array([to, neck + side, neck - side]), colour)
	draw_circle(from.lerp(neck, fmod(Time.get_ticks_msec() / 1000.0, 1.0)), ARROW * 1.6, colour, true, -1.0, true)
