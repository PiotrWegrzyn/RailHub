## The railway as lines on a paper map: the pieces of track the core knows joined into as few lines as
## they make, their bends cut round, and where a schedule runs. A line is {points, kind}.
extends RefCounted

## Single and double track, where a schedule runs, and track on a small map.
enum { SINGLE, DOUBLE, RUN, PLAIN }

## How far, in cells, a bend is cut on each side of its corner at most, as a share of the way to the next
## one, and how many times over.
const BEND := 0.45
const BEND_SHARE := 0.25
const BENDS := 2

## Every piece of track as three points of the map, from one side of its cell through the middle to another, and
## whether it is wider than a single one.
static var _pieces: Array = []
static var _double: PackedInt32Array = []
static var _plain: Array = []
static var _stations: PackedVector2Array = []
## What the core says is built in every cell with track or a stop, as of which version, and how many times that has
## changed, in all games.
static var _railway := {}
static var _built := -1
static var _changes := 0


## Another game is on, whose track nothing is known of yet.
static func begin() -> void:
	_built = -1


## Asks what is built only in the cells where that changed.
static func _read() -> void:
	var now: int = Core.ask("versions").built
	if now == _built:
		return
	var cells: Variant = null if _built < 0 else Core.ask("built_since", {"version": _built, "but_buildings": true})
	_built = now
	var changed: bool = cells == null
	if changed:
		_railway.clear()
	else:
		for cell: Vector2i in cells:
			changed = _railway.erase(cell) or changed
	for built: Dictionary in Core.ask("built", {} if cells == null else {"cells": cells}):
		if built.what != "building":
			_railway.get_or_add(built.cell, []).append(built)
			changed = true
	if changed:
		_changes += 1
		_lay()


## The pieces of all track, with the track inside the stations, from the middle to each side other track joins.
static func _lay() -> void:
	_pieces = []
	_double = PackedInt32Array()
	_stations = PackedVector2Array()
	_plain = []
	var sides := Core.points("track_points")
	var joined := {}
	var stops: Array = []
	# always in the same order, as a ring's line begins at the first of its pieces
	var cells := _railway.keys()
	cells.sort()
	for cell: Vector2i in cells:
		var middle := Core.centre(cell)
		for built: Dictionary in _railway[cell]:
			if built.what != "track":
				stops.append(built)
				if built.what == "station":
					_stations.append(middle)
				continue
			var piece := PackedVector2Array([middle + sides[int(built.ends[0])], middle, middle + sides[int(built.ends[1])]])
			joined[_spot(piece[0])] = true
			joined[_spot(piece[2])] = true
			_pieces.append(piece)
			_double.append(int(built.width != "single"))
	for built: Dictionary in stops:
		var middle := Core.centre(built.cell)
		for end in built.ends:
			var side := middle + sides[int(end)]
			if joined.has(_spot(side)):
				_pieces.append(PackedVector2Array([middle, (middle + side) / 2.0, side]))
				_double.append(0)
	for line in _joined(range(_pieces.size())):
		_plain.append({"points": rounded(line[0]), "kind": PLAIN})


static func _spot(at: Vector2) -> Vector2i:
	return Vector2i((at * 1000.0).round())


## The track of a small map, the same list as long as it hasn't changed.
static func plain() -> Array:
	_read()
	return _plain


## The middle of every station and of every platform added to one.
static func stations() -> PackedVector2Array:
	_read()
	return _stations


## All track but where the runs of a schedule lie, then the runs, each [x, y, x, y, ...].
static func with_runs(runs: Array) -> Array:
	_read()
	var over := {}
	var lines: Array = []
	var laid: Array = []
	for flat in runs:
		var run := PackedVector2Array()
		for i in range(0, flat.size(), 2):
			run.append(Vector2(flat[i], flat[i + 1]))
		for i in range(1, run.size() - 1):
			over[_key(run[i - 1], run[i], run[i + 1])] = true
		laid.append({"points": rounded(run), "kind": RUN})
	var left: Array = []
	for index in _pieces.size():
		var piece: PackedVector2Array = _pieces[index]
		if not over.has(_key(piece[0], piece[1], piece[2])):
			left.append(index)
	for line in _joined(left):
		lines.append({"points": rounded(line[0]), "kind": DOUBLE if line[1] else SINGLE})
	return lines + laid


## Goes up whenever the track changes, or another game's takes its place.
static func version() -> int:
	_read()
	return _changes


static func _key(start: Vector2, middle: Vector2, end: Vector2) -> Array:
	var ends := [_spot(start), _spot(end)]
	ends.sort()
	return [ends[0], _spot(middle), ends[1]]


## A line runs on through a point where it meets just one other piece, of the same width, that a train
## could run on along; where more meet, every line ends there.
static func _joined(kept: Array) -> Array:
	var ends := {}
	for index in kept:
		for side in 2:
			var at := _spot(_pieces[index][side * 2])
			if not ends.has(at):
				ends[at] = []
			ends[at].append(index)
	var used := {}
	var lines: Array = []
	for first in kept:
		if used.has(first):
			continue
		used[first] = true
		var ahead := _walk(first, 1, ends, used)
		var behind := _walk(first, 0, ends, used)
		behind.reverse()
		lines.append([behind + _pieces[first] + ahead, _double[first] == 1])
	return lines


static func _walk(index: int, side: int, ends: Dictionary, used: Dictionary) -> PackedVector2Array:
	var found := PackedVector2Array()
	while true:
		var piece: PackedVector2Array = _pieces[index]
		var meeting: Array = ends[_spot(piece[side * 2])]
		if meeting.size() != 2:
			break
		var other: int = meeting[0] if meeting[1] == index else meeting[1]
		if other == index or used.has(other) or _double[other] != _double[index]:
			break
		var on: PackedVector2Array = _pieces[other]
		var entry := 0 if _spot(on[0]) == _spot(piece[side * 2]) else 1
		if (piece[side * 2] - piece[1]).dot(on[entry * 2] - on[1]) >= 0.0:
			break
		used[other] = true
		found.append(on[1])
		found.append(on[2 - entry * 2])
		index = other
		side = 1 - entry
	return found


## A line without the points along its straight stretches, its bends cut round.
static func rounded(points: PackedVector2Array) -> PackedVector2Array:
	var line := PackedVector2Array()
	for i in points.size():
		if i > 0 and points[i].distance_squared_to(points[i - 1]) < 1e-9:
			continue
		if i > 0 and i < points.size() - 1 and absf((points[i] - points[i - 1]).cross(points[i + 1] - points[i])) < 1e-6:
			continue
		line.append(points[i])
	for time in BENDS if line.size() > 2 else 0:
		var cut := PackedVector2Array([line[0]])
		for i in line.size() - 1:
			var step := line[i + 1] - line[i]
			var off := step * minf(BEND_SHARE, BEND / maxf(step.length(), 1e-9))
			cut.append(line[i] + off)
			cut.append(line[i + 1] - off)
		cut.append(line[-1])
		line = cut
	return line
