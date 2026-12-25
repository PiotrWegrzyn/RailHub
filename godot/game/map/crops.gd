class_name MapCrops
extends RefCounted
## What grows on farms, as in the previous game (godot/blender/build_crops.py): crops and vines on upright strips along their rows,
## and the trees of groves on upright sheets, all of them pictures, as the map is only ever seen from one side.

const CROP: Shader = preload("res://game/map/crop.gdshader")
## Which way the rows of a field may run: along either pair of the sides of its cell that lie across the view.
const WAYS: Array[Vector2] = [Vector2(0.8660254, -0.5), Vector2(0.0, -1.0)]
const OVER_GROUND := 0.07
## Over how much of either end of it a row thins out into the meadow, and how much lighter or darker than the next one it may be.
const THINNING := 2.6
const TONED := 0.07
## The same for bushy plants, whose rows end in a round one, and how much shorter than its field a row of them may be.
const ROUNDED := 0.75
const SHORTER := 0.9

static var _told := {}
static var _paints := {}


static func _read() -> Dictionary:
	if _told.is_empty():
		_told = JSON.parse_string(FileAccess.get_file_as_string("res://models/crops.json"))
	return _told


## What grows on a kind of farm: "row", where on the strips it is and how it stands, or "looks" of its plants, and how far "apart"
## its rows or its plants are, in metres; nothing where nothing does.
static func of(kind: String, hot: bool) -> Dictionary:
	var names: Array = _read().farms.get(kind, [])
	if names.is_empty():
		return {}
	var name: String = names[0 if hot else 1]
	if _told.rows.has(name):
		return {"row": _told.rows[name], "apart": _told.rows[name].apart}
	return _told.plants[name]


static func _paint(sheet: String) -> ShaderMaterial:
	if not _paints.has(sheet):
		var paint := ShaderMaterial.new()
		paint.shader = CROP
		paint.set_shader_parameter("picture", load("res://textures/%s.webp" % sheet))
		paint.set_shader_parameter("sun", MapLook.sun_way())
		paint.set_shader_parameter("crown", 5.0 if sheet == "groves" else 0.0)
		_paints[sheet] = paint
	return _paints[sheet]


## The rows of a crop over some outlines of the plain, in the middle of every strip `apart` wide counted from the middle of their
## cell, clear of some circles; the furthest from the viewer first.
static func rows(lands: Array[PackedVector2Array], grown: Dictionary, way: int, clear: PackedVector3Array) -> ArrayMesh:
	var along := WAYS[way]
	var across := along.orthogonal() if along.orthogonal().dot(Vector2.ONE) > 0.0 else -along.orthogonal()
	var row: Dictionary = grown.row
	var rng := RandomNumberGenerator.new()
	rng.seed = 7 + way
	var lo := INF
	var hi := -INF
	for land in lands:
		for corner in land:
			lo = minf(lo, corner.dot(across))
			hi = maxf(hi, corner.dot(across))
	var sheets := Sheets.new()
	# the picture is of a row running down to the right; the other way it is seen in a mirror
	var runs := (1.0 if way == 0 else -1.0) / float(row.long)
	var bushy: bool = row.get("bushy", false)
	var ends_round := 1.0 if bushy else 0.0
	for n in range(floori(lo / grown.apart), ceili(hi / grown.apart)):
		var middle: Vector2 = across * (n + 0.5) * grown.apart
		var shift := rng.randf()
		var tone := rng.randf_range(1.0 - TONED, 1.0 + TONED)
		for land in lands:
			for cut in Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([middle - along * 200.0, middle + along * 200.0]), land):
				var ends := [(cut[0] - middle).dot(along), (cut[-1] - middle).dot(along)]
				for piece: Vector2 in _clear_of(minf(ends[0], ends[1]), maxf(ends[0], ends[1]), middle, along, clear):
					if bushy:
						piece = Vector2(piece.x + rng.randf() * SHORTER, piece.y - rng.randf() * SHORTER)
						if piece.y - piece.x < 2.0 * ROUNDED:
							continue
					var thin := minf(ROUNDED if bushy else THINNING, (piece.y - piece.x) / 2.0)
					for part: Array in [[piece.x, piece.x + thin, 0.0, 1.0], [piece.x + thin, piece.y - thin, 1.0, 1.0], [piece.y - thin, piece.y, 1.0, 0.0]]:
						var a: Vector2 = middle + along * float(part[0])
						var b: Vector2 = middle + along * float(part[1])
						sheets.add(
							[Vector3(a.x, OVER_GROUND, a.y), Vector3(b.x, OVER_GROUND, b.y)], float(row.tall),
							[Vector2(part[0] * runs + shift, row.bottom), Vector2(part[1] * runs + shift, row.top)],
							[Color(tone, 0.0, ends_round, part[2]), Color(tone, 0.0, ends_round, part[3])])
	return sheets.mesh(_paint("crops"))


## What of a row from one place along it to another lies outside some circles.
static func _clear_of(from: float, to: float, middle: Vector2, along: Vector2, circles: PackedVector3Array) -> Array[Vector2]:
	var left: Array[Vector2] = [Vector2(from, to)]
	for one in circles:
		var at := Vector2(one.x, one.y) - middle
		var off := absf(at.dot(along.orthogonal()))
		if off >= one.z:
			continue
		var half := sqrt(one.z * one.z - off * off)
		var kept: Array[Vector2] = []
		for piece in left:
			kept.append(Vector2(piece.x, minf(piece.y, at.dot(along) - half)))
			kept.append(Vector2(maxf(piece.x, at.dot(along) + half), piece.y))
		left = kept
	return left.filter(func(piece: Vector2) -> bool: return piece.y - piece.x > 0.8)


## The plants of a grove over some outlines of the plain, every one as far from the six nearest it, clear of some circles: their
## "mesh" and the "shades" of their crowns (MapWoods.crown_shade).
static func plants(lands: Array[PackedVector2Array], grown: Dictionary, clear: PackedVector3Array) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = grown.looks.size() + int(grown.apart * 100.0)
	var spots: Array[Vector2] = []
	var step := Vector2(1.0, 0.0) * float(grown.apart)
	for i in range(-12, 13):
		for j in range(-12, 13):
			var spot := WAYS[0] * step.x * (i + 0.5 * j) + WAYS[0].orthogonal() * step.x * j * 0.8660254
			var inside := func(land: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(spot * 1.05, land) and Geometry2D.is_point_in_polygon(spot, land)
			if lands.any(inside) and not Array(clear).any(func(one: Vector3) -> bool: return spot.distance_to(Vector2(one.x, one.y)) < one.z + 1.5):
				spots.append(spot)
	spots.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x + a.y < b.x + b.y)
	var right := MapLook.view_basis().x
	var sheets := Sheets.new()
	var shades: Array[Transform3D] = []
	for spot in spots:
		var look: Dictionary = grown.looks[rng.randi() % grown.looks.size()]
		var s := rng.randf_range(0.92, 1.06)
		var tone := rng.randf_range(0.93, 1.05)
		var foot := Vector3(spot.x + rng.randf_range(-0.4, 0.4), 0.0, spot.y + rng.randf_range(-0.4, 0.4))
		var from: Vector3 = foot + right * float(look.left) * s + Vector3.UP * float(look.low) * s
		var place: Array = look.place
		sheets.add(
			[from, from + right * (look.right - look.left) * s], (look.high - look.low) * s,
			[Vector2(place[0], place[1] + place[3]), Vector2(place[0] + place[2], place[1])], [Color(tone, tone, tone), Color(tone, tone, tone)])
		shades.append(MapWoods.shading_at(foot, Vector2(look.right - look.left, look.high) * s))
	return {"mesh": sheets.mesh(_paint("groves")), "shades": shades}


## Upright sheets put together into one mesh.
class Sheets:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()

	## One over the two ends of its foot, so high, where on the picture its foot begins and its top ends, and its colour at
	## either end, whose green is how far up it a corner is.
	func add(foot: Array, tall: float, seen: Array, tones: Array) -> void:
		var first := verts.size()
		for q: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
			verts.append(foot[q.x] + Vector3.UP * tall * q.y)
			uvs.append(Vector2(seen[q.x].x, seen[q.y].y))
			colours.append(Color(tones[q.x].r, q.y, tones[q.x].b, tones[q.x].a))
		index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])

	func mesh(paint: Material) -> ArrayMesh:
		if verts.is_empty():
			return null
		var up := PackedVector3Array()
		up.resize(verts.size())
		up.fill(Vector3.UP)
		var made := MapLand._mesh(verts, up, uvs, index, colours)
		made.surface_set_material(0, paint)
		return made
