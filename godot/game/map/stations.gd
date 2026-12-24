class_name MapStations
extends MapThings
## The player's stations and what belongs to them: each behind its track, its front to the viewer.

## The model of each level. Those of the two highest are longer than a cell, so the third stands for them.
const HOUSES: Array[String] = ["station_l1", "station_l2", "station_l3", "station_l3", "station_l3"]
## How far before a model's own middle its track runs.
const TRACK_AHEAD := 7.6
## Where in the models what stands beyond the track begins, and for how much more track there is room before that.
const BEYOND := 14.0
const ROOM := 5.0
const PLATFORM := Vector3(54.0, 1.0, 4.6)
## An engine shed stands longer with each level, and a sand tower beside it once it has one.
const SHED := Vector3(26.0, 9.0, 15.0)
const SHED_GROWS := 12.0
const SAND := Vector3(4.0, 12.0, 4.0)
## From how far out the outermost track of a stop lies there are islands between its tracks, how far in from it.
const ISLANDS_FROM := 8.0
const ISLAND_IN := 3.03
const ISLAND := Vector3(46.0, 1.0, 2.5)

## Every station by its main cell: {name, at (its middle), level}, for its name over it.
var places := {}
## What stands with a plain box for a model, by its cell: [[name, place above it]].
var named := {}
var _slab: Mesh
var _roof: Mesh
var _sheds: Array[Mesh] = []
var _tower: Mesh
var _island: Mesh
## The models of stations with their two sides so far apart as their track asks for.
static var _widened := {}


func _ready() -> void:
	_slab = _block(PLATFORM, Color(0.60, 0.57, 0.51))
	_roof = _block(Vector3(34.0, 0.4, 4.2), Color(0.28, 0.33, 0.31))
	for level in 3:
		_sheds.append(_block(SHED + Vector3(SHED_GROWS * level, 0.0, 0.0), Color(0.45, 0.30, 0.24)))
	_tower = _block(SAND, Color(0.62, 0.55, 0.42))
	_island = _block(ISLAND, Color(0.60, 0.57, 0.51))


func forget(cell: Vector2i) -> void:
	clear(cell)
	places.erase(cell)
	named.erase(cell)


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
	if one.what == "station" and out > ISLANDS_FROM:
		for side: float in [-1.0, 1.0]:
			put_model(cell, _island, Transform3D(turn, middle + front * side * (out - ISLAND_IN) + Vector3.UP * ISLAND.y / 2.0))
	if one.what == "station" and one.cell == one.station:
		var level := int(one.level)
		var model := HOUSES[clampi(level, 1, HOUSES.size()) - 1]
		var where := Transform3D(turn, middle - front * (out + TRACK_AHEAD))
		put_model(cell, _widen(Models.mesh(model), 2.0 * out - ROOM), where, _widen(Models.mesh(model, "fine"), 2.0 * out - ROOM))
		places[cell] = {"name": one.get("name", ""), "at": middle, "level": level}
	elif one.what == "annex" and one.get("facility", "") == "engine shed":
		var level := clampi(int(one.level), 1, _sheds.size())
		var at := middle - front * (out + 12.0)
		put_model(cell, _sheds[level - 1], Transform3D(turn, at + Vector3.UP * SHED.y / 2.0))
		named[cell] = [["engine shed %s" % "I".repeat(level), at + Vector3.UP * SHED.y]]
		if one.sand_tower:
			put_model(cell, _tower, Transform3D(turn, at + ahead * (SHED.x / 2.0 + SHED_GROWS * (level - 1) / 2.0 + 4.0) + Vector3.UP * SAND.y / 2.0))
	else:
		var at := middle - front * (out + 2.0 + PLATFORM.z / 2.0)
		put_model(cell, _slab, Transform3D(turn, at + Vector3.UP * PLATFORM.y / 2.0))
		put_model(cell, _roof, Transform3D(turn, at + Vector3.UP * 4.6))


## A station's model with what stands beyond its track so many metres further off, and what goes over that as much longer.
static func _widen(body: Mesh, by: float) -> Mesh:
	if body == null or by == 0.0 or body.get_aabb().end.z < BEYOND:
		return body
	var key := [body, by]
	if _widened.has(key):
		return _widened[key]
	var made := ArrayMesh.new()
	for i in body.get_surface_count():
		var arrays := body.surface_get_arrays(i)
		var spots: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for k in spots.size():
			spots[k].z += by * clampf((spots[k].z - TRACK_AHEAD) / (BEYOND - TRACK_AHEAD), 0.0, 1.0)
		arrays[Mesh.ARRAY_VERTEX] = spots
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		made.surface_set_material(i, body.surface_get_material(i))
	_widened[key] = made
	return made


static func _block(size: Vector3, colour: Color) -> Mesh:
	var cube := BoxMesh.new()
	cube.size = size
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 1.0
	cube.material = paint
	return cube
