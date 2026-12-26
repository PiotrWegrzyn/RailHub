class_name MapCrops
extends RefCounted
## What grows on farms, as in the previous game (godot/blender/build_crops.py): crops and vines on upright strips along their rows,
## and the trees of groves on upright sheets, all of them pictures, as the map is only ever seen from one side. Beet, maize, flax
## and hops are grown leaf by leaf instead (godot/blender/build_rows.py), as are the trees of the woods.

const CROP: Shader = preload("res://game/map/crop.gdshader")
## Which way the rows of a field may run: along either pair of the sides of its cell that lie across the view.
const ON_SQUARES: Array[Vector2] = [Vector2(1.0, 0.0), Vector2(0.0, -1.0)]
const ON_HEXAGONS: Array[Vector2] = [Vector2(0.8660254, -0.5), Vector2(0.0, -1.0)]
const OVER_GROUND := 0.07
## Over how much of either end of it a row thins out into the meadow, and how much lighter or darker than the next one it may be.
const THINNING := 2.6
const TONED := 0.07
## The same for bushy plants, whose rows end in a round one, and how much shorter than its field a row of them may be.
const ROUNDED := 1.05
const SHORTER := 0.9
## A colour holds no more than one, so how light a plant is comes to the paint as a share of this.
const LIGHTEST := 2.0
## How long the straight lengths are that a winding row is put together of, in metres.
const BEND := 3.6
## How much lighter or darker a crop stands here and there over its field, at most, and one bunch of it beside another.
const PATCHY := 0.5
const FLECKED := 0.9

static var _told := {}
static var _paints := {}


static func ways() -> Array[Vector2]:
	return ON_SQUARES if Core.land().grid.kind == "square" else ON_HEXAGONS


static func _read() -> Dictionary:
	if _told.is_empty():
		_told = JSON.parse_string(FileAccess.get_file_as_string("res://models/crops.json"))
		_told.rows.merge(JSON.parse_string(FileAccess.get_file_as_string("res://models/rows.json")), true)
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


## The same of a row by its own name.
static func row(name: String) -> Dictionary:
	return {"row": _read().rows[name], "apart": _told.rows[name].apart}


static func _paint(sheet: String) -> ShaderMaterial:
	if not _paints.has(sheet):
		var paint := ShaderMaterial.new()
		paint.shader = CROP
		paint.set_shader_parameter("picture", load("res://textures/%s.webp" % sheet))
		paint.set_shader_parameter("sun", MapLook.sun_way())
		paint.set_shader_parameter("crown", 5.0 if sheet == "groves" else 0.0)
		if sheet == "rows":
			# lit as the trees are, whose light these pictures are drawn in
			paint.set_shader_parameter("light", 2.0)
			paint.set_shader_parameter("fresh", 1.45)
			paint.set_shader_parameter("patchy", PATCHY)
			paint.set_shader_parameter("flecked", FLECKED)
		_paints[sheet] = paint
	return _paints[sheet]


## The way across rows, towards the viewer.
static func across(along: Vector2) -> Vector2:
	return along.orthogonal() if along.orthogonal().dot(Vector2.ONE) > 0.0 else -along.orthogonal()


## The pictures are of rows running down to the right (1); those running the other way are seen in a mirror (-1).
static func seen_from(along: Vector2) -> float:
	return 1.0 if absf(along.dot(ways()[0])) > absf(along.dot(ways()[1])) else -1.0


## The rows of a crop over some outlines of the plain, in the middle of every strip `apart` wide counted from the middle of their
## cell, clear of some circles; the furthest from the viewer first. `along`: which way they run. `told` may say by how many metres they wind
## to either side ("winding"), one along the other, by how many they end short of one another ("ends") and which "luck" that goes by.
## A row's own table may say that every so many of them, more or less, one beside a furrow stays lower ("furrows"), by up to what share
## of its height ("lower"), which other row grows in drifts among it ("among"), and by how much of itself it is lighter or darker from one
## length of it to the next ("strokes").
static func rows(lands: Array[PackedVector2Array], grown: Dictionary, along: Vector2, clear: PackedVector3Array, told := {}) -> ArrayMesh:
	var over := across(along)
	var row: Dictionary = grown.row
	var winding: float = told.get("winding", 0.0)
	var every := int(row.get("furrows", 0))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([7, seen_from(along), told.get("luck", 0)])
	var lo := INF
	var hi := -INF
	for land in lands:
		for corner in land:
			lo = minf(lo, corner.dot(over))
			hi = maxf(hi, corner.dot(over))
	var sheets := Sheets.new()
	var runs := seen_from(along) / float(row.long)
	var strokes: float = row.get("strokes", 0.0)
	var bushy: bool = row.get("bushy", false)
	var shorter: float = told.get("ends", SHORTER if bushy else 0.0)
	# each sort that grows there: its row, what tells the paint of it and how far it stands before the middle of the row
	var sorts: Array = [[row, 1.0 if bushy else 0.0, 0.0]]
	if row.has("among"):
		sorts = [[row, 0.2, 0.0], [_told.rows[row.among], 0.4, 0.03]]
	var furrow := floori(lo / grown.apart) + rng.randi_range(1, maxi(every, 1))
	for n in range(floori(lo / grown.apart), ceili(hi / grown.apart)):
		var low := 1.0
		if every > 0 and n == furrow:
			low -= float(row.lower) * rng.randf_range(0.3, 1.0)
			furrow += rng.randi_range(every - 2, every + 2)
		var middle: Vector2 = over * (n + 0.5) * grown.apart
		var shift := rng.randf()
		var tone := rng.randf_range(1.0 - TONED, 1.0 + TONED)
		for land in lands:
			for cut in Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([middle - along * 200.0, middle + along * 200.0]), land):
				var ends := [(cut[0] - middle).dot(along), (cut[-1] - middle).dot(along)]
				for piece: Vector2 in _clear_of(minf(ends[0], ends[1]), maxf(ends[0], ends[1]), middle, along, clear):
					piece = Vector2(piece.x + rng.randf() * shorter, piece.y - rng.randf() * shorter)
					if piece.y - piece.x < (2.0 * ROUNDED if bushy else 0.4):
						continue
					var thin := minf(ROUNDED if bushy else float(row.get("thins", THINNING)), (piece.y - piece.x) / 2.0)
					var bends := maxi(1, ceili((piece.y - piece.x - 2.0 * thin) / BEND)) if winding > 0.0 or strokes > 0.0 else 1
					# from its one end to the other: where along the row, how much stands there and how light that is
					var nodes: Array[Vector3] = []
					for k in bends + 1:
						nodes.append(Vector3(lerpf(piece.x + thin, piece.y - thin, float(k) / bends), 1.0, tone + strokes * rng.randf_range(-1.0, 1.0)))
					nodes.push_front(Vector3(piece.x, 0.0, nodes[0].z))
					nodes.append(Vector3(piece.y, 0.0, nodes[-1].z))
					for sort: Array in sorts:
						for k in range(1, nodes.size()):
							var from := nodes[k - 1]
							var to := nodes[k]
							var a: Vector2 = middle + along * from.x + over * (winds(from.x, winding) + float(sort[2]))
							var b: Vector2 = middle + along * to.x + over * (winds(to.x, winding) + float(sort[2]))
							sheets.add(
								[Vector3(a.x, OVER_GROUND, a.y), Vector3(b.x, OVER_GROUND, b.y)], float(sort[0].tall) * low,
								[Vector2(from.x * runs + shift, sort[0].bottom), Vector2(to.x * runs + shift, sort[0].top)],
								[Color(from.z / LIGHTEST, 0.0, sort[1], from.y), Color(to.z / LIGHTEST, 0.0, sort[1], to.y)])
	return sheets.mesh(_paint(row.get("sheet", "crops")))


## How far to its side a row that winds lies so far along it.
static func winds(at: float, by: float) -> float:
	return by * (0.72 * sin(at * TAU / 31.0 + 0.6) + 0.28 * sin(at * TAU / 13.0 + 2.0))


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
	var first := ways()[0]
	for i in range(-12, 13):
		for j in range(-12, 13):
			var spot := first * step.x * (i + 0.5 * j) + first.orthogonal() * step.x * j * 0.8660254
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
			[Vector2(place[0], place[1] + place[3]), Vector2(place[0] + place[2], place[1])], [Color(tone / LIGHTEST, 0.0, 1.0), Color(tone / LIGHTEST, 0.0, 1.0)])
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
