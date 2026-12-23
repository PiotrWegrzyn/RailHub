class_name MapStations
extends MapThings
## The player's stations and what belongs to them: each behind its track, its front to the viewer.

## The model of each level. Those of the two highest are longer than a cell, so the third stands for them.
const HOUSES: Array[String] = ["station_l1", "station_l2", "station_l3", "station_l3", "station_l3"]
## How far before a model's own middle its track runs.
const TRACK_AHEAD := 7.6
const PLATFORM := Vector3(54.0, 1.0, 4.6)
const SHED := Vector3(34.0, 9.0, 15.0)

## Every station by its main cell: {name, at (its middle), level}, for its name over it.
var places := {}
var _slab: Mesh
var _roof: Mesh
var _house: Mesh


func _ready() -> void:
	_slab = _block(PLATFORM, Color(0.60, 0.57, 0.51))
	_roof = _block(Vector3(34.0, 0.4, 4.2), Color(0.28, 0.33, 0.31))
	_house = _block(SHED, Color(0.45, 0.30, 0.24))


func forget(cell: Vector2i) -> void:
	clear(cell)
	places.erase(cell)


func stand(one: Dictionary) -> void:
	var cell: Vector2i = one.cell
	var middle := Vector3(one.x, 0.0, one.y) * Core.METRES
	var runs := float(one.get("runs", 0.0))
	var ahead := Vector3(cos(runs), 0.0, sin(runs))
	var front := ahead.cross(Vector3.UP)
	if front.dot(MapLook.view_basis().z) < 0.0:
		front = -front
	var turn := Basis(Vector3.UP.cross(front), Vector3.UP, front)
	var out := float(one.get("outermost", 0.0))
	if one.what == "station" and one.cell == one.station:
		var level := int(one.level)
		var model := HOUSES[clampi(level, 1, HOUSES.size()) - 1]
		var where := Transform3D(turn, middle - front * (out + TRACK_AHEAD))
		put(cell, Models.mesh(model), where, MapLayers.BODIES)
		var fine := Models.mesh(model, "fine")
		if fine != null:
			put(cell, fine, where, MapLayers.FINE, false)
		places[cell] = {"name": one.get("name", ""), "at": middle, "level": level}
	elif one.what == "annex" and one.get("facility", "") == "engine shed":
		put(cell, _house, Transform3D(turn, middle - front * (out + 12.0) + Vector3.UP * SHED.y / 2.0), MapLayers.BODIES)
	else:
		var at := middle - front * (out + 2.0 + PLATFORM.z / 2.0)
		put(cell, _slab, Transform3D(turn, at + Vector3.UP * PLATFORM.y / 2.0), MapLayers.BODIES)
		put(cell, _roof, Transform3D(turn, at + Vector3.UP * 4.6), MapLayers.BODIES)


static func _block(size: Vector3, colour: Color) -> Mesh:
	var cube := BoxMesh.new()
	cube.size = size
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 1.0
	cube.material = paint
	return cube
