## Where a map shows in its panel: the map point at the panel's upper left corner and how many points
## of the screen a cell takes. The panel starts at (0, 0).
extends RefCounted

const Me := preload("frame.gd")

var panel: Vector2
var origin: Vector2
var scale: float


## `zoom` times as close as the whole map fitting the panel, centred on `focus` but kept on the map, and
## centred on the map along a side it doesn't fill. No focus is the middle of the map.
static func of(panel_: Vector2, map: Vector2, zoom: float, focus: Variant = null) -> Me:
	var made: Me = new()
	made.panel = panel_
	made.scale = fit(panel_, map) * zoom
	var middle: Vector2 = map / 2.0 if focus == null else focus
	made.origin = Vector2(_start(middle.x, panel_.x / made.scale, map.x), _start(middle.y, panel_.y / made.scale, map.y))
	return made


static func fit(panel_: Vector2, map: Vector2) -> float:
	return minf(panel_.x / map.x, panel_.y / map.y)


static func _start(middle: float, span: float, long: float) -> float:
	return (long - span) / 2.0 if span >= long else clampf(middle - span / 2.0, 0.0, long - span)


func centre() -> Vector2:
	return origin + panel / scale / 2.0


func to_screen(at: Vector2) -> Vector2:
	return (at - origin) * scale


func to_map(at: Vector2) -> Vector2:
	return origin + at / scale


func holds(at: Vector2) -> bool:
	return Rect2(Vector2.ZERO, panel).has_point(at)
