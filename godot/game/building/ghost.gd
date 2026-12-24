extends Node3D
## What the player is about to lay or build, standing see-through where it would stand.

const SEE_THROUGH := 0.38
const TRACK_SEE_THROUGH := 0.46
const AHEAD := 250.0

var map: Node
var _lines := MapLines.new()
var _guideways := MapLines.new(true)
var _crossings := MapCrossings.new()
var _stations := MapStations.new()


func _ready() -> void:
	for part: MapThings in [_lines, _guideways, _crossings, _stations]:
		part.see_through = SEE_THROUGH
		add_child(part)
	_lines.share(map.lines)
	_guideways.share(map.guideways)
	_crossings.share(map.crossings)
	for part: MapThings in [_lines, _guideways, _crossings]:
		part.grey = true
		part.see_through = TRACK_SEE_THROUGH
	map.view.moved.connect(_look)


## Shows what the core's "planned" gives.
func show_plan(plan: Dictionary) -> void:
	clear()
	for one: Dictionary in plan.lines:
		(_guideways if plan.guideways else _lines).lay(one)
	for one: Dictionary in plan.standing:
		_stations.stand(one)
	_crossings.stand(plan.bridges, _lines.lines)
	_look()


func clear() -> void:
	for part: MapLines in [_lines, _guideways]:
		for cell: Vector2i in part.cells():
			part.forget(cell)
	_stations.clear_all()
	_crossings.stand([], {})


func _look() -> void:
	var dots: float = map.view.drawn_dots()
	var seen: Rect2 = map.view.seen().grow(AHEAD)
	if dots > MapLayers.FROM[MapLayers.TRACK_BED]:
		_lines.look_at_part(seen)
		_guideways.look_at_part(seen)
	if dots > MapLayers.FROM[MapLayers.BODIES]:
		_crossings.look_at_part(seen)
