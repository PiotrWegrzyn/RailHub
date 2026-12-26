class_name MapLevelGround
extends RefCounted
## What of a cell of the map lies level under what is built there, and this file alone says it: all of it under buildings
## and the roads round them, else only strips under its track and its station, so that hills begin right beside a railway.
## On squares the railway lies by small squares, on hexagons by whole cells; both tell where it runs in metres.

## How far to either side of its middle a track has its bed, in metres.
const TRACK := 2.6
## How far a station reaches along its track from where trains stop, and across it from its outermost track, more to the
## side its house stands on.
const ALONG := 37.0
const ACROSS := 13.0
const TO_HOUSE := 5.0
## How far track may stray from a straight strip before another begins.
const STRAYS := 0.3

## By cell: whether all of it lies level, and the strips that do, five numbers each: where one begins, x and y, where it
## ends, and how far it reaches to either side, in metres.
var whole := {}
var strips := {}


## Takes up the track of a cell of the railway, as "track_lines" tells of it.
func track(one: Dictionary) -> void:
	var middle := Core.rail_centre(one.cell) * Core.METRES
	var into: PackedFloat32Array = strips.get(Core.home(one.cell), PackedFloat32Array())
	for piece: Dictionary in one.pieces:
		# a mountain is not cut open over a tunnel
		if piece.bed == "tunnel":
			continue
		for path: Array in piece.paths:
			var spots := PackedVector2Array()
			for k in range(0, path.size(), 3):
				spots.append(middle + Vector2(path[k], path[k + 1]))
			var from := 0
			for k in range(2, spots.size() + 1):
				if k == spots.size() or _strays(spots, from, k):
					_add(into, spots[from], spots[k - 1], TRACK)
					from = k - 1
	strips[Core.home(one.cell)] = into


## Takes up a building, a station or what belongs to one, as "standing" tells of it.
func stands(one: Dictionary) -> void:
	if one.what == "building":
		whole[one.cell] = true
		return
	var middle := Vector2(one.x, one.y) * Core.METRES
	var along := Vector2.from_angle(float(one.get("runs", 0.0)))
	var front := along.orthogonal()
	var viewer := MapLook.view_basis().z
	if front.dot(Vector2(viewer.x, viewer.z)) < 0.0:
		front = -front
	middle -= front * TO_HOUSE
	var into: PackedFloat32Array = strips.get(one.cell, PackedFloat32Array())
	_add(into, middle - along * ALONG, middle + along * ALONG, float(one.get("outermost", 0.0)) + ACROSS)
	strips[one.cell] = into


static func _strays(spots: PackedVector2Array, from: int, to: int) -> bool:
	for k in range(from + 1, to):
		if Geometry2D.get_closest_point_to_segment(spots[k], spots[from], spots[to]).distance_to(spots[k]) > STRAYS:
			return true
	return false


## One more strip, or a longer one where it only goes on straight from another.
static func _add(into: PackedFloat32Array, from: Vector2, to: Vector2, half: float) -> void:
	const NEAR := 0.05
	for k in range(0, into.size(), 5):
		if into[k + 4] != half:
			continue
		var a := Vector2(into[k], into[k + 1])
		var b := Vector2(into[k + 2], into[k + 3])
		if absf((b - a).normalized().cross((to - from).normalized())) > 0.01:
			continue
		var far := Vector2.INF
		var end := Vector2.INF
		for pair: Array in [[b, a, from, to], [b, a, to, from], [a, b, from, to], [a, b, to, from]]:
			if pair[0].distance_to(pair[2]) < NEAR:
				far = pair[1]
				end = pair[3]
		if far != Vector2.INF:
			into[k] = far.x
			into[k + 1] = far.y
			into[k + 2] = end.x
			into[k + 3] = end.y
			return
	into.append_array([from.x, from.y, to.x, to.y, half])
