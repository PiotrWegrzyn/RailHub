## Where names go on a map: each beside the mark it names, clear of the other names and marks and of the
## lines running over the map, with room by it for what the map shows there at times. One with no room by
## its mark stands further off, tied to it by a thin line, and one with no room there either is left out
## unless it must show. The Python game's railroads/ui/name_spots.py.
##
## A name is {at, reach, size, must, note}: the middle of its mark, how far the mark reaches to a side and
## up, how big the name is and how big a note the map shows by it at times. Its spot is {corner, tie,
## under, along}: its upper left corner, the line tying it to its mark or null, and where its note goes:
## under it or over it, and how far along it.
extends RefCounted

const GAP := 5.0
const FURTHER := [13.0, 26.0, 42.0]
const APART := 6.0
const NOTE_GAP := 2.0
const TIED_FROM := 10.0
const TIE_STEP := 4.0
const ROUNDS := 3
## What a spot costs a name: a little for each one better liked, more for every point of a line under it,
## for leaving no room for a note or taking another's, for being so far off that it needs a tie and for
## lying over another's, a lot for running into another name or mark, besides the area they share, and
## most for standing off the map. A name costing UNCLEAR has no room there.
const LIKING := 0.8
const LINE := 5.0
const ROOM := 9.0
const FAR := 12.0
const TIE := 40.0
const UNCLEAR := 60.0
const OFF := 400.0
## The squares the points of the lines are counted in, in points of the screen.
const SQUARE := 3.0

var taken: Array[Rect2] = []
var bounds: Rect2
var _across := 1
var _down := 1
var _sums := PackedInt32Array()


## Sets out a map `panel` big whose lines run through these points.
func _init(panel: Vector2, points: PackedVector2Array) -> void:
	bounds = Rect2(Vector2.ZERO, panel).grow(-5.0)
	_across = int(panel.x / SQUARE) + 2
	_down = int(panel.y / SQUARE) + 2
	_sums.resize(_across * _down)
	for point in points:
		var x := int(point.x / SQUARE) + 1
		var y := int(point.y / SQUARE) + 1
		if point.x >= 0.0 and point.y >= 0.0 and x < _across and y < _down:
			_sums[y * _across + x] += 1
	for y in range(1, _down):
		var along := 0
		for x in range(1, _across):
			along += _sums[y * _across + x]
			_sums[y * _across + x] = along + _sums[(y - 1) * _across + x]


## How many points of the lines lie in a box.
func _lines_in(box: Rect2) -> int:
	var left := clampi(int(box.position.x / SQUARE), 0, _across - 1)
	var top := clampi(int(box.position.y / SQUARE), 0, _down - 1)
	var right := clampi(int(ceilf(box.end.x / SQUARE)), left, _across - 1)
	var foot := clampi(int(ceilf(box.end.y / SQUARE)), top, _down - 1)
	return _sums[foot * _across + right] - _sums[top * _across + right] - _sums[foot * _across + left] + _sums[top * _across + left]


## Where each name goes, or null for one with no room. The first ones choose first, then each chooses
## again, now that it knows where the others went.
func place(names: Array) -> Array:
	var placed: Array = []
	placed.resize(names.size())
	for time in ROUNDS:
		var changed := false
		for index in names.size():
			var before: Variant = placed[index]
			placed[index] = null
			var now: Variant = _placed(names[index], placed)
			placed[index] = now
			if (before == null) != (now == null) or before != null and before.box != now.box:
				changed = true
		if not changed:
			break
	return placed.map(func(one: Variant) -> Variant: return null if one == null else one.spot)


func _placed(name: Dictionary, placed: Array) -> Variant:
	var near := Rect2(name.at, Vector2.ZERO).grow_individual(name.size.x + name.reach.x + 60.0, name.size.y + name.reach.y + 80.0,
		name.size.x + name.reach.x + 60.0, name.size.y + name.reach.y + 80.0)
	var boxes: Array[Rect2] = []
	var notes: Array[Rect2] = []
	var ties := PackedVector2Array()
	for box in taken:
		if box.intersects(near):
			boxes.append(box)
	for one in placed:
		if one == null:
			continue
		if one.box.intersects(near):
			boxes.append(one.box)
		if one.note.has_area() and one.note.intersects(near):
			notes.append(one.note)
		ties.append_array(one.tie)
	var best: Variant = null
	var least := INF
	var liked := 0
	for spot in _around(name):
		var box := Rect2(spot.corner, name.size)
		var cost := LIKING * liked + _cost(box, boxes)
		liked += 1
		if cost >= least:
			continue
		for note in notes:
			if note.intersects(box):
				cost += ROOM
		var room := Rect2()
		if name.note != Vector2.ZERO:
			room = Rect2(note_corners(spot, name.size, name.note)[0], name.note)
			for other in boxes:
				if other.intersects(room):
					cost += ROOM
		for point in ties:
			if box.has_point(point):
				cost += TIE
				break
		if cost >= least:
			continue
		var tie: Variant = _tie(name, box)
		if tie != null:
			cost += FAR
			var along := _along(tie)
			for other in boxes:
				if other.has_point(name.at):
					continue
				for point in along:
					if other.has_point(point):
						cost += UNCLEAR
						break
		if cost < least:
			least = cost
			spot.tie = tie
			best = {"spot": spot, "box": box.grow_individual(APART, 0.0, APART, 0.0), "note": room, "tie": PackedVector2Array() if tie == null else _along(tie)}
	return best if name.must or least < UNCLEAR else null


func _cost(box: Rect2, boxes: Array[Rect2]) -> float:
	var cost := 0.0 if bounds.encloses(box) else OFF
	for other in boxes:
		var shared := box.intersection(other)
		if shared.has_area():
			cost += UNCLEAR + shared.get_area()
	return cost + LINE * _lines_in(box)


## Where a note goes by a name of this size at its spot: the upper left corner costing least.
func note_spot(spot: Dictionary, size: Vector2, note: Vector2) -> Vector2:
	var best := Vector2.ZERO
	var least := INF
	var liked := 0
	for corner in note_corners(spot, size, note):
		var cost := LIKING * liked + _cost(Rect2(corner, note), taken)
		liked += 1
		if cost < least:
			least = cost
			best = corner
	return best


## The upper left corners a note may have by a name, the place kept for it first.
static func note_corners(spot: Dictionary, size: Vector2, note: Vector2) -> Array[Vector2]:
	var corner: Vector2 = spot.corner
	var spare := size.x - note.x
	var ends := {true: corner.y + size.y + NOTE_GAP, false: corner.y - note.y - NOTE_GAP}
	var corners: Array[Vector2] = [Vector2(corner.x + spare * spot.along, ends[spot.under])]
	for along in [0.0, 0.5, 1.0]:
		if along != spot.along:
			corners.append(Vector2(corner.x + spare * along, ends[spot.under]))
	for along in [0.0, 0.5, 1.0]:
		corners.append(Vector2(corner.x + spare * along, ends[not spot.under]))
	var beside := corner.y + (size.y - note.y) / 2.0
	corners.append(Vector2(corner.x + size.x + 2.0 * NOTE_GAP, beside))
	corners.append(Vector2(corner.x - note.x - 2.0 * NOTE_GAP, beside))
	return corners


## The spots a name may have round its mark, the best liked first: beside it, over and under it, at its
## corners, then further off. Its note goes away from the mark.
static func _around(name: Dictionary) -> Array:
	var x: float = name.at.x
	var y: float = name.at.y
	var wide: float = name.size.x
	var tall: float = name.size.y
	var across: float = name.reach.x + GAP
	var up: float = name.reach.y + GAP * 0.6
	var over := y - up - tall
	var under := y + up
	var spots := [
		_spot(x + across, y - tall / 2.0), _spot(x - across - wide, y - tall / 2.0, true, 1.0),
		_spot(x - wide / 2.0, over, false, 0.5), _spot(x - wide / 2.0, under, true, 0.5)]
	var near_y := up * 0.55
	var right := x + across * 0.75
	var left := x - across * 0.75 - wide
	spots += [_spot(right, y - near_y - tall, false), _spot(right, y + near_y),
		_spot(left, y - near_y - tall, false, 1.0), _spot(left, y + near_y, true, 1.0)]
	for share in [0.2, 0.8]:
		spots += [_spot(x - wide * share, over, false, 0.5), _spot(x - wide * share, under, true, 0.5)]
	for far in FURTHER:
		for share in [0.5, 0.1, 0.9, -0.25, 1.25, -0.6, 1.6]:
			spots += [_spot(x - wide * share, over - far, false, 0.5), _spot(x - wide * share, under + far, true, 0.5)]
	return spots


static func _spot(x: float, y: float, under := true, along := 0.0) -> Dictionary:
	return {"corner": Vector2(x, y), "tie": null, "under": under, "along": along}


## The line from a mark's edge to a name in `box`, or null where the name stands by it.
static func _tie(name: Dictionary, box: Rect2) -> Variant:
	var inset := minf(6.0, box.size.x / 2.0)
	var to: Vector2 = name.at.clamp(box.position + Vector2(inset, 0), box.end - Vector2(inset, 0))
	var away: float = name.at.distance_to(to)
	if away <= maxf(name.reach.x, name.reach.y) + GAP + TIED_FROM:
		return null
	var way: Vector2 = (to - name.at) / away
	return [name.at + way * (minf(name.reach.x, name.reach.y) + 1.0), to - way * 1.5]


static func _along(tie: Array) -> PackedVector2Array:
	var count := maxi(2, ceili(tie[0].distance_to(tie[1]) / TIE_STEP) + 1)
	var points := PackedVector2Array()
	for i in count:
		points.append(tie[0].lerp(tie[1], float(i) / (count - 1)))
	return points
