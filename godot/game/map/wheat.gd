class_name MapWheat
extends RefCounted
## Fields of wheat of any outline, after the look trial's (blender/wheat_field.py): wheat drawn ahead stalk by stalk from where
## the camera stands, its inside a picture that repeats at the height of the ears and its rims strips along the edges. In
## some the harvest has begun, with stooks on the stubble and reapers at the foot of what still stands.
## All is laid in the farmstead's own frame, x along the field and z away from the farmstead, in metres.

const EARS := 1.2
const TILE := 17.0
const STUBBLE_TILE := 8.5
## Where the wheat still standing ends in a field being reaped, by how far the harvest has come, and where none is.
const UNCUT := 300.0
const CUTS: Array[float] = [UNCUT, 15.0, UNCUT, 4.0, 22.0, UNCUT, -5.0, 11.0]
## How far inside its edge the inside of a field begins, and behind a cut front.
const INSIDE := 2.2
const BEHIND_CUT := 0.9
## The least a piece of a field is, in square metres, to have wheat on it.
const LEAST := 60.0
## How round its corners are; no piece of it is narrower than twice that.
const ROUND := 2.5
## The same where wheat stands in rows, which leaves the narrow ends behind a barn to the meadow.
const THIN := 4.6
## The way across the ground that lies behind a thing as the camera sees it, for every metre of height.
const AHEAD := Vector2(1.0, -1.0)
## An edge seen from outside shows its stalks down to the ground where it is turned to the camera by more than this.
const TURNED := 0.5

## The strips in the picture of the rims: how far from the edge each ends outside and inside, which way along the field it
## runs, between which of its metres it may be taken from, whether it repeats rather than turn back at its ends, and its
## pieces, each the metre it begins at, its line where the strip ends outside and whether the lines run up from there.
const PX := 100.0
const PICTURE := Vector2(4096.0, 3996.0)
const PAD := 8.0
const STRIPS := {
	"front": [2.4, -2.5, Vector2(1, 0), Vector2(6.0, 62.5), false, [[-1.2, 8.0, 1.0], [39.6, 1004.0, -1.0]]],
	"cut": [1.55, -1.2, Vector2(1, 0), Vector2(6.0, 62.5), false, [[-1.2, 1020.0, 1.0], [39.6, 1586.0, -1.0]]],
	"left": [2.4, -2.5, Vector2(0, 1), Vector2(6.0, 39.6), false, [[-1.2, 1602.0, 1.0]]],
	"back": [0.45, -2.5, Vector2(1, 0), Vector2(5.5, 64.0), false, [[2.5, 2614.0, 1.0], [43.3, 3220.0, -1.0]]],
	"right": [0.45, -2.5, Vector2(0, 1), Vector2(5.5, 37.0), false, [[2.5, 3236.0, 1.0]]],
	"margin": [1.6, -2.8, Vector2(1, 0), Vector2(0.0, 34.0), true, [[0.0, 3987.0, -1.0]]],
}
## How far apart the stooks stand, along the field and away from the cut, how far from that the first do and from an edge all.
const STOOKS := Vector2(5.4, 6.2)
const MAX_DEEP := 36.0
const FIRST_STOOK := 5.3
const OFF_EDGE := 2.2
const LOOKS := 6
## How far round them the reapers need the field.
const REAPERS := 8.0
## How far past its edge a field dries the meadow, and how finely its ground knows how far off that is.
const PAST := 3.0
## From how far inside its edge a field is the same all over.
const DEEP := 4.0
const FINE := 2.5
## How far behind the middle of its cell a farmstead stands, and what of the cell round it is not sown: its yard with the ground
## behind it and the way in, and in every third the strip beside it too.
const STEAD_AT := Vector3(0.0, 0.0, -20.5)
const YARD: Array[Vector2] = [Vector2(-60, -60), Vector2(18.5, -60), Vector2(18.5, -13.5), Vector2(15.0, -9.6), Vector2(-14.5, -9.6), Vector2(-20.0, -4.5), Vector2(-60, -4.5)]
const WIDE_YARD: Array[Vector2] = [Vector2(-60, -60), Vector2(60, -60), Vector2(60, -11.0), Vector2(15.0, -9.6), Vector2(-14.5, -9.6), Vector2(-20.0, -4.5), Vector2(-60, -4.5)]
## Trees behind the farmstead and by its lane and bushes along the edges of the field: where they may stand.
const TREES: Array[Vector2] = [Vector2(-16.5, -31.0), Vector2(-7.0, -33.0), Vector2(2.0, -32.6), Vector2(11.0, -33.0), Vector2(-24.5, -20.0), Vector2(-30.0, -10.5), Vector2(17.0, -31.5)]
const KINDS: Array[String] = ["lime_tall", "oak", "chestnut", "maple", "birch", "lime_tall", "poplar"]
const CORNERS: Array[Vector2] = [Vector2(-39.0, -1.5), Vector2(39.5, 0.0), Vector2(20.5, 35.0), Vector2(-20.5, 35.0), Vector2(31.0, -18.0)]

## What a field in rows is seen as from afar (MapFarms.soil).
const LOOK := {"crop": "d9b65e", "soil": "96784a", "covers": 0.95}

static var _stuffs := {}
static var _sheets := {}


## What lies on a field: its `top`, its `ground` and its `rims`, and where it is being reaped its `sheaves` and where the
## `reapers` stand. `lands`: the outlines it is made of. `in_rows`: its wheat stands in rows instead, on what is given as
## `standing`, and only a margin of dry grass and cornflowers runs round it.
static func field(lands: Array[PackedVector2Array], luck: int, in_rows := false) -> Dictionary:
	var made := {}
	var cut: float = CUTS[luck % CUTS.size()]
	var reaped := cut < UNCUT
	var whole: Array[PackedVector2Array] = []
	var thin := ROUND if not in_rows else THIN
	for one in lands:
		for inner in Geometry2D.offset_polygon(one, -thin):
			for part in Geometry2D.offset_polygon(inner, thin, Geometry2D.JOIN_ROUND):
				var outline := _tidied(part)
				if outline.size() > 2 and _area(outline) > LEAST:
					whole.append(outline)
	if whole.is_empty():
		return made
	var top := SurfaceTool.new()
	var rims := SurfaceTool.new()
	var margins := SurfaceTool.new()
	for one: SurfaceTool in [top, rims, margins]:
		one.begin(Mesh.PRIMITIVE_TRIANGLES)
	var standing: Array[PackedVector2Array] = []
	for outline in whole:
		if in_rows:
			standing.append_array(_before(outline, cut))
			_edge_of_stubble(rims, outline, -UNCUT)
			continue
		for part in _before(outline, cut):
			_rim(rims, part, cut)
			for inner in Geometry2D.offset_polygon(outline, -INSIDE, Geometry2D.JOIN_MITER):
				for piece in _before(inner, cut - BEHIND_CUT if reaped else UNCUT):
					_lay(top, Geometry2D.intersect_polygons(piece, part))
		if reaped:
			for part in Geometry2D.clip_polygons(outline, _half(cut)):
				_edge_of_stubble(rims, part, cut)
	if in_rows:
		made.standing = standing
	else:
		made.top = _done(top, _stuff("field_top", "wheat_top", 0))
	made.rims = _done(rims, _stuff("field_rim", "wheat_rim", -2, {"level": EARS + 0.01, "lifted": 1.0}))
	made.ground = _ground(whole.map(_plainer) if in_rows else whole, cut)
	if reaped:
		_harvest(made, whole, luck, cut)
	return made


## By how much the rows of a field run askew of its farmstead, by its luck.
static func askew(luck: int) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([luck, "askew"])
	return deg_to_rad(rng.randf_range(-MapCropYards.TURNED, MapCropYards.TURNED))


## Whether a farmstead has wheat on both its sides, by its luck.
static func yard_of(luck: int) -> Array[Vector2]:
	return WIDE_YARD if luck % 3 == 2 else YARD


## The trees and bushes about a farm, as `Cards.patch` takes them but for where each stands in the farmstead's frame ("on").
static func trees(luck: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck * 31 + 5
	var found := []
	var places := TREES.duplicate()
	for n in rng.randi_range(3, 5):
		var on: Vector2 = places.pop_at(rng.randi_range(0, places.size() - 1))
		found.append([KINDS[rng.randi_range(0, KINDS.size() - 1)], on, rng.randf_range(0.70, 0.92)])
	for on in CORNERS:
		if rng.randf() < 0.62:
			found.append([["hazel", "shrub"][rng.randi_range(0, 1)], on + Vector2(rng.randf_range(-1.5, 1.5), rng.randf_range(-1.0, 1.0)), rng.randf_range(0.5, 0.85)])
	return found.map(func(one: Array) -> Dictionary:
		var tone := rng.randf_range(0.46, 0.53)
		return {"kind": one[0], "on": one[1], "s": one[2], "tint": Color(tone, tone, tone, 0.15)})


## What stands in the yard and on the stubble, each a thing's name, where it stands in the farmstead's frame and its turn there.
static func things(luck: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck * 17 + 3
	var found := []
	if rng.randf() < 0.75:
		found.append(["straw_rick_0", Vector2(rng.randf_range(8.5, 11.0), -13.4), 0.0])
	for k in rng.randi_range(0, 2):
		found.append(["straw_rick_1", Vector2(-19.5 + 5.6 * k, -28.5 - 1.2 * k), 0.0])
	if luck % 3 == 2:
		found.append(["straw_rick_1", Vector2(23.5, -19.0), 0.0])
		found.append(["straw_rick_1", Vector2(27.5, -15.0), 0.0])
	found.append(["few_hens_%d" % rng.randi_range(0, 2), Vector2(rng.randf_range(-3.0, 3.0), -14.0), rng.randf_range(0, 360)])
	var cut: float = CUTS[luck % CUTS.size()]
	if cut < 12.0:
		found.append(["hay_wagon_%d" % rng.randi_range(0, 2), Vector2(rng.randf_range(-12.0, 12.0), cut + 13.0), _way(rng)])
	return found


## A way for a wagon to stand along the field.
static func _way(rng: RandomNumberGenerator) -> float:
	return 0.0 if rng.randf() < 0.5 else 180.0


## The trodden earth round a farmstead with a wheat farm's barn, and the sheaves on the wagon before it.
static func yard() -> Mesh:
	return _sheet("farmstead_wheat", "yard", _stuff("patch", "earth", -6))


static func load_() -> Mesh:
	return _sheet("sheaves", "load", _stuff("field_rim", "sheaves", -1, {"level": 9.0}))


## A sheet of a model, laid anew: the coarser versions an imported mesh comes with join sheets that show different places of
## their picture.
static func _sheet(model: String, part: String, stuff: Material) -> Mesh:
	var key := [model, part]
	if not _stuffs.has(key):
		var st := SurfaceTool.new()
		st.append_from(_part(model, part), 0, Transform3D.IDENTITY)
		_stuffs[key] = _done(st, stuff)
	return _stuffs[key]


## The first part of a model goes by no name.
static func _part(model: String, part: String) -> Mesh:
	var found := Models.mesh(model, part)
	return found if found != null else Models.mesh(model)


static func _stuff(shader: String, picture: String, first: int, more := {}) -> ShaderMaterial:
	var key := [shader, picture, more]
	if not _stuffs.has(key):
		var one := ShaderMaterial.new()
		var own := "res://game/map/%s.gdshader" % shader
		one.shader = load(own if ResourceLoader.exists(own) else "res://shaders/%s.gdshader" % shader)
		one.set_shader_parameter("picture", load("res://textures/%s.webp" % picture))
		for name_: String in more:
			one.set_shader_parameter(name_, more[name_])
		one.render_priority = first
		_stuffs[key] = one
	return _stuffs[key]


static func _done(st: SurfaceTool, stuff: Material) -> ArrayMesh:
	var mesh := st.commit()
	if mesh.get_surface_count() == 0:
		return null
	mesh.surface_set_material(0, stuff)
	return mesh


static func _area(outline: PackedVector2Array) -> float:
	var twice := 0.0
	for k in outline.size():
		twice += outline[k].cross(outline[(k + 1) % outline.size()])
	return absf(twice) / 2.0


## An outline without corners next to each other, running the way whose outside is on the right of each edge.
static func _tidied(outline: PackedVector2Array) -> PackedVector2Array:
	var found := PackedVector2Array()
	for k in outline.size():
		if found.is_empty() or outline[k].distance_to(found[-1]) > 1.5 and outline[k].distance_to(found[0]) > 1.5:
			found.append(outline[k])
	if Geometry2D.is_polygon_clockwise(found):
		found.reverse()
	return found


## An outline drawn by hand without the corners that lie nearly on the way from one to the next.
static func _plainer(outline: PackedVector2Array) -> PackedVector2Array:
	const NEARLY := 0.35
	var found := PackedVector2Array([outline[0]])
	var last := 0
	for k in range(2, outline.size() + 1):
		var on := outline[k % outline.size()]
		for n in range(last + 1, k):
			if outline[n].distance_to(Geometry2D.get_closest_point_to_segment(outline[n], outline[last], on)) > NEARLY:
				last = k - 1
				found.append(outline[last])
				break
	return found


## All of the plain nearer to the farmstead than a line across the field.
static func _half(z: float) -> PackedVector2Array:
	return PackedVector2Array([Vector2(-300, -300), Vector2(300, -300), Vector2(300, z), Vector2(-300, z)])


static func _before(outline: PackedVector2Array, z: float) -> Array[PackedVector2Array]:
	return Geometry2D.intersect_polygons(outline, _half(z))


static func _lay(st: SurfaceTool, parts: Array[PackedVector2Array]) -> void:
	for part in parts:
		for k in Geometry2D.triangulate_polygon(part):
			st.set_normal(Vector3.UP)
			st.set_uv(part[k] / TILE)
			st.add_vertex(Vector3(part[k].x, EARS, part[k].y))


static func _outward(outline: PackedVector2Array, k: int) -> Vector2:
	var run := (outline[(k + 1) % outline.size()] - outline[k]).normalized()
	return Vector2(run.y, -run.x)


## The strips round standing wheat, one along every edge, each meeting the next where their lines cross.
static func _rim(st: SurfaceTool, part: PackedVector2Array, cut: float) -> void:
	var outline := _tidied(part)
	if outline.size() < 3:
		return
	var names: Array[String] = []
	for k in outline.size():
		var n := _outward(outline, k)
		if n.y > 0.9 and outline[k].y > cut - 0.1:
			names.append("cut")
		elif -AHEAD.dot(n) > TURNED:
			names.append("front" if n.y + n.x >= 0.0 else "left")
		else:
			names.append("back" if -n.y >= n.x else "right")
	_strips(st, outline, names, EARS + 0.01)


static func _edge_of_stubble(st: SurfaceTool, part: PackedVector2Array, cut: float) -> void:
	var outline := _tidied(part)
	if outline.size() < 3:
		return
	var names: Array[String] = []
	for k in outline.size():
		names.append("" if _outward(outline, k).y < -0.9 and outline[k].y < cut + 0.1 else "margin")
	_strips(st, outline, names, 0.04)


static func _strips(st: SurfaceTool, outline: PackedVector2Array, names: Array[String], up: float) -> void:
	var many := outline.size()
	for k in many:
		if names[k] == "":
			continue
		var strip: Array = STRIPS[names[k]]
		var n := _outward(outline, k)
		var run := (outline[(k + 1) % many] - outline[k]).normalized()
		var before := (k + many - 1) % many
		var after := (k + 1) % many
		var ring := PackedVector2Array()
		for end: Array in [[k, before, 0], [after, after, 0], [after, after, 1], [k, before, 1]]:
			var own: float = strip[end[2]]
			var next: float = own if names[end[1]] == "" else STRIPS[names[end[1]]][end[2]]
			ring.append(_meeting(outline[end[0]], run, n, own, _outward(outline, end[1]), next))
		_along(st, ring, outline[k], n, run, strip, up, names[k] != "margin")


## Where the line `own` metres outside of an edge crosses that `next` metres outside of the one it meets at a corner.
static func _meeting(corner: Vector2, run: Vector2, n: Vector2, own: float, other: Vector2, next: float) -> Vector2:
	var sharp := run.dot(other)
	if absf(sharp) < 0.2 or own == next and n.dot(other) > -0.5:
		return corner + (n + other) / (1.0 + n.dot(other)) * (own + next) / 2.0
	var on := (next - own * n.dot(other)) / sharp
	return corner + n * own + run * clampf(on, -6.0, 6.0)


## One strip of the picture over a ring beside an edge, cut where it turns back or goes on in the picture's next piece.
static func _along(st: SurfaceTool, ring: PackedVector2Array, corner: Vector2, n: Vector2, run: Vector2, strip: Array, up: float, stands: bool) -> void:
	var on: Vector2 = run if run.dot(strip[2]) > 0.0 else -run
	var turned := -AHEAD.dot(n)
	# stalks stand upright in the picture, whichever way the edge runs
	var lean: float = AHEAD.dot(on) / turned if stands and turned > TURNED else 0.0
	var laid := PackedVector2Array()
	var least := INF
	var most := -INF
	for p in ring:
		var out_ := (p - corner).dot(n)
		var at := p.dot(on) - lean * (EARS - out_)
		laid.append(Vector2(at, out_))
		least = minf(least, at)
		most = maxf(most, at)
	var span: Vector2 = strip[3]
	var long := span.y - span.x
	var pieces: Array = strip[5]
	for turn in range(floori((least - span.x) / long), floori((most - span.x) / long) + 1):
		var back: bool = not strip[4] and posmod(turn, 2) == 1
		var begins := span.x + turn * long
		for q in pieces.size():
			var from := maxf(span.x, pieces[q][0])
			var to: float = span.y if q == pieces.size() - 1 else minf(span.y, pieces[q + 1][0])
			var a := begins + (span.y - to if back else from - span.x)
			var b := begins + (span.y - from if back else to - span.x)
			if b <= least or a >= most:
				continue
			for cut in Geometry2D.intersect_polygons(laid, PackedVector2Array([Vector2(a, -9), Vector2(b, -9), Vector2(b, 9), Vector2(a, 9)])):
				for k in Geometry2D.triangulate_polygon(cut):
					var spot := cut[k]
					var metre := span.y - (spot.x - begins) if back else span.x + spot.x - begins
					st.set_uv(Vector2(PAD + (metre - pieces[q][0]) * PX, pieces[q][1] + pieces[q][2] * (strip[0] - spot.y) * PX) / PICTURE)
					st.set_normal(Vector3.UP)
					var p := corner + n * spot.y + on * (spot.x + lean * (EARS - spot.y) - corner.dot(on))
					st.add_vertex(Vector3(p.x, up, p.y))


## How far inside of outlines a spot lies, less than nothing outside of all.
static func _depth(outlines: Array, spot: Vector2) -> float:
	var found := -INF
	for outline in outlines:
		var gap := INF
		for k in outline.size():
			gap = minf(gap, spot.distance_squared_to(Geometry2D.get_closest_point_to_segment(spot, outline[k], outline[(k + 1) % outline.size()])))
		found = maxf(found, sqrt(gap) * (1.0 if Geometry2D.is_point_in_polygon(spot, outline) else -1.0))
	return found


## Outlines made so much bigger, or smaller below nothing.
static func _grown(outlines: Array, by: float) -> Array[PackedVector2Array]:
	var found: Array[PackedVector2Array] = []
	for outline in outlines:
		found.append_array(Geometry2D.offset_polygon(outline, by))
	return found


static func _in_any(outlines: Array[PackedVector2Array], spot: Vector2) -> bool:
	for outline in outlines:
		if Geometry2D.is_point_in_polygon(spot, outline):
			return true
	return false


## The stubble and, round all of the field, the meadow drying towards it. UV: the spot; UV2: how far inside the field it lies
## and how far past where the wheat stands.
static func _ground(outlines: Array, cut: float) -> ArrayMesh:
	var box := Rect2(outlines[0][0], Vector2.ZERO)
	for outline in outlines:
		for corner in outline:
			box = box.expand(corner)
	box = box.grow(PAST)
	var many := Vector2i((box.size / FINE).ceil()) + Vector2i.ONE
	var deep := PackedFloat32Array()
	# only near the edges does it matter how far off they are
	var inside := _grown(outlines, -DEEP)
	var around := _grown(outlines, PAST + FINE)
	for y in many.y:
		for x in many.x:
			var spot := box.position + Vector2(x, y) * FINE
			deep.append(2.0 * DEEP if _in_any(inside, spot) else _depth(outlines, spot) if _in_any(around, spot) else -2.0 * PAST)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in many.y - 1:
		for x in many.x - 1:
			var k := y * many.x + x
			if maxf(maxf(deep[k], deep[k + 1]), maxf(deep[k + many.x], deep[k + many.x + 1])) < -PAST:
				continue
			# what stands hides the ground under it
			if box.position.y + (y + 2) * FINE < cut and minf(minf(deep[k], deep[k + 1]), minf(deep[k + many.x], deep[k + many.x + 1])) > DEEP:
				continue
			for q: int in [k, k + 1, k + many.x, k + 1, k + many.x + 1, k + many.x]:
				@warning_ignore("integer_division")
				var spot := box.position + Vector2(q % many.x, q / many.x) * FINE
				st.set_normal(Vector3.UP)
				st.set_uv(spot)
				st.set_uv2(Vector2(deep[q], spot.y - cut))
				st.add_vertex(Vector3(spot.x, 0.02, spot.y))
	return _done(st, _stuff("stubble", "stubble", -3, {"metres": STUBBLE_TILE}))


## Puts a sheaf or a stook, a sheet with its picture, among others. What a mesh is made of is slow to ask for, so that is kept.
static func _stand(st: SurfaceTool, part: String, at: Vector3) -> void:
	if not _sheets.has(part):
		_sheets[part] = _part("sheaves", part).surface_get_arrays(0)
	var sheet: Array = _sheets[part]
	for k: int in sheet[Mesh.ARRAY_INDEX]:
		st.set_normal(sheet[Mesh.ARRAY_NORMAL][k])
		st.set_uv(sheet[Mesh.ARRAY_TEX_UV][k])
		st.add_vertex(sheet[Mesh.ARRAY_VERTEX][k] + at)


## Stooks in rows along the stubble, and the reapers with what they have just mown.
static func _harvest(made: Dictionary, outlines: Array[PackedVector2Array], luck: int, cut: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any := false
	var inside := _grown(outlines, -OFF_EDGE)
	for row in ceili((MAX_DEEP - cut) / STOOKS.y):
		var from := rng.randf_range(-2.4, 2.4)
		for k in range(-8, 9):
			var spot := Vector2(k * STOOKS.x + from, cut + FIRST_STOOK + row * STOOKS.y)
			spot += Vector2(rng.randf_range(-1.1, 1.1), rng.randf_range(-0.7, 0.7))
			var look := rng.randi_range(0, LOOKS - 1)
			if rng.randf() < 0.9 and _in_any(inside, spot):
				_stand(st, "stook%d" % look, Vector3(spot.x, 0.0, spot.y))
				any = true
	var at := Vector2(rng.randf_range(-14.0, 14.0), cut)
	if _depth(outlines, at) > REAPERS:
		made.reapers = Vector3(at.x, 0.0, at.y)
		for part: String in ["held", "harvest"]:
			_stand(st, part, made.reapers)
		any = true
	if any:
		made.sheaves = _done(st, _stuff("field_rim", "sheaves", -1, {"level": 0.3}))
