## What colours on the map mean: for each a patch of it and its name, on as many lines as they need.
## data: {entries: [{colour, name, edge (a line in the colour, not a patch)}], ink, most (how wide)}
extends "bit.gd"

const PATCH := 13.0
const LINE := 20.0
const APART := 14.0


func _places() -> Array:
	var found: Array = []
	var at := Vector2.ZERO
	for entry in data.entries:
		var across := PATCH + 6.0 + wide(entry.name, Look.SMALL)
		if at.x > 0.0 and at.x + across > data.get("most", INF):
			at = Vector2(0, at.y + LINE)
		found.append([entry, at, across])
		at.x += across + APART
	return found


func room() -> Vector2:
	var all := Vector2.ZERO
	for place in _places():
		all = all.max(place[1] + Vector2(place[2], LINE))
	return all


func _draw() -> void:
	for place in _places():
		var entry: Dictionary = place[0]
		var at: Vector2 = place[1]
		var colour := Color(entry.colour)
		var patch := Rect2(at + Vector2(0, (LINE - PATCH) / 2.0), Vector2(PATCH, PATCH))
		if entry.edge:
			box(patch.grow(-1.0), Palette.CLEAR, 3.0, Color(colour, 1.0), 2)
		else:
			box(patch, Color(colour, maxf(colour.a, 0.8)), 3.0, Color(Palette.BONE, 0.5), 1)
		write(at + Vector2(PATCH + 6.0, LINE / 2.0), entry.name, data.get("ink", Palette.BONE_DIM), Look.SMALL)
