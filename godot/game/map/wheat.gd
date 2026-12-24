class_name MapWheat
extends RefCounted
## Fields of wheat of any outline, after the look trial's (blender/wheat_field.py): wheat drawn ahead stalk by stalk from where
## the camera stands, its inside a picture that repeats at the height of the ears and its rims strips along the edges. In
## some the harvest has begun, with stooks on the stubble and reapers at the foot of what still stands.
## All is laid in the farmstead's own frame, x along the field and z away from the farmstead, in metres.

const EARS := 1.2
const TILE := 17.0
const STUBBLE_TILE := 8.5
## Where the wheat still standing ends in a field being reaped.
const CUT := 17.0
const UNCUT := 300.0
## How far inside its edge the inside of a field begins, and behind a cut front.
const INSIDE := 2.2
const BEHIND_CUT := 0.9
## The least a piece of a field is, in square metres, to have wheat on it.
const LEAST := 60.0
## How round its corners are; no piece of it is narrower than twice that.
const ROUND := 2.5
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
	"front": [2.4, -2.5, Vector2(1, 0), Vector2(3.0, 66.0), false, [[-1.2, 8.0, 1.0], [39.6, 1004.0, -1.0]]],
	"cut": [1.55, -1.2, Vector2(1, 0), Vector2(3.0, 66.0), false, [[-1.2, 1020.0, 1.0], [39.6, 1586.0, -1.0]]],
	"left": [2.4, -2.5, Vector2(0, 1), Vector2(3.0, 39.6), false, [[-1.2, 1602.0, 1.0]]],
	"back": [0.45, -2.5, Vector2(1, 0), Vector2(5.5, 64.0), false, [[2.5, 2614.0, 1.0], [43.3, 3220.0, -1.0]]],
	"right": [0.45, -2.5, Vector2(0, 1), Vector2(5.5, 37.0), false, [[2.5, 3236.0, 1.0]]],
	"margin": [1.6, -2.8, Vector2(1, 0), Vector2(0.0, 34.0), true, [[0.0, 3987.0, -1.0]]],
}
## How far apart the stooks stand, along the field and away from the cut, how far from that the first do and from an edge all.
const STOOKS := Vector2(6.0, 4.5)
const FIRST_STOOK := 5.3
const OFF_EDGE := 2.2
const LOOKS := 6
## How far round them the reapers need the field.
const REAPERS := 8.0
## How far past its edge a field dries the meadow, and how finely its ground knows how far off that is.
const PAST := 3.0
const FINE := 2.5

static var _stuffs := {}


## What lies on a field: its `top`, its `ground` and its `rims`, and where it is being reaped its `sheaves` and where the
## `reapers` stand. `lands`: the outlines it is made of.
static func field(lands: Array[PackedVector2Array], reaped: bool, luck: int) -> Dictionary:
	var made := {}
	var whole: Array[PackedVector2Array] = []
	for one in lands:
		for inner in Geometry2D.offset_polygon(one, -ROUND):
			for part in Geometry2D.offset_polygon(inner, ROUND, Geometry2D.JOIN_ROUND):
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
	for outline in whole:
		for part in _before(outline, CUT if reaped else UNCUT):
			_rim(rims, part, reaped)
			for inner in Geometry2D.offset_polygon(outline, -INSIDE, Geometry2D.JOIN_MITER):
				for piece in _before(inner, CUT - BEHIND_CUT if reaped else UNCUT):
					_lay(top, Geometry2D.intersect_polygons(piece, part))
		if reaped:
			for part in Geometry2D.clip_polygons(outline, _half(CUT)):
				_edge_of_stubble(rims, part)
	made.top = _done(top, _stuff("field_top", "wheat_top", 0))
	made.rims = _done(rims, _stuff("field_rim", "wheat_rim", -2, {"level": EARS + 0.01}))
	made.ground = _ground(whole, CUT if reaped else UNCUT)
	if reaped:
		_harvest(made, whole, luck)
	return made


## The trodden earth round a farmstead with a wheat farm's barn, and the sheaves on the wagon before it.
static func yard() -> Mesh:
	return _sheet("farmstead_wheat", "yard", _stuff("patch", "earth", -3))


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
static func _rim(st: SurfaceTool, part: PackedVector2Array, reaped: bool) -> void:
	var outline := _tidied(part)
	if outline.size() < 3:
		return
	var names: Array[String] = []
	for k in outline.size():
		var n := _outward(outline, k)
		if reaped and n.y > 0.9 and outline[k].y > CUT - 0.1:
			names.append("cut")
		elif -AHEAD.dot(n) > TURNED:
			names.append("front" if n.y + n.x >= 0.0 else "left")
		else:
			names.append("back" if -n.y >= n.x else "right")
	_strips(st, outline, names, EARS + 0.01)


static func _edge_of_stubble(st: SurfaceTool, part: PackedVector2Array) -> void:
	var outline := _tidied(part)
	if outline.size() < 3:
		return
	var names: Array[String] = []
	for k in outline.size():
		names.append("" if _outward(outline, k).y < -0.9 and outline[k].y < CUT + 0.1 else "margin")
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
static func _depth(outlines: Array[PackedVector2Array], spot: Vector2) -> float:
	var found := -INF
	for outline in outlines:
		var gap := INF
		for k in outline.size():
			gap = minf(gap, spot.distance_squared_to(Geometry2D.get_closest_point_to_segment(spot, outline[k], outline[(k + 1) % outline.size()])))
		found = maxf(found, sqrt(gap) * (1.0 if Geometry2D.is_point_in_polygon(spot, outline) else -1.0))
	return found


## The stubble and, round all of the field, the meadow drying towards it. UV: the spot; UV2: how far inside the field it lies
## and how far past where the wheat stands.
static func _ground(outlines: Array[PackedVector2Array], cut: float) -> ArrayMesh:
	var box := Rect2(outlines[0][0], Vector2.ZERO)
	for outline in outlines:
		for corner in outline:
			box = box.expand(corner)
	box = box.grow(PAST)
	var many := Vector2i((box.size / FINE).ceil()) + Vector2i.ONE
	var deep := PackedFloat32Array()
	for y in many.y:
		for x in many.x:
			deep.append(_depth(outlines, box.position + Vector2(x, y) * FINE))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in many.y - 1:
		for x in many.x - 1:
			var k := y * many.x + x
			if maxf(maxf(deep[k], deep[k + 1]), maxf(deep[k + many.x], deep[k + many.x + 1])) < -PAST:
				continue
			for q: int in [k, k + 1, k + many.x, k + 1, k + many.x + 1, k + many.x]:
				@warning_ignore("integer_division")
				var spot := box.position + Vector2(q % many.x, q / many.x) * FINE
				st.set_normal(Vector3.UP)
				st.set_uv(spot)
				st.set_uv2(Vector2(deep[q], spot.y - cut))
				st.add_vertex(Vector3(spot.x, 0.02, spot.y))
	return _done(st, _stuff("stubble", "stubble", -3, {"metres": STUBBLE_TILE}))


## Stooks in rows along the stubble, and the reapers with what they have just mown.
static func _harvest(made: Dictionary, outlines: Array[PackedVector2Array], luck: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck
	var st := SurfaceTool.new()
	var any := false
	for row in 6:
		for k in range(-7, 8):
			var spot := Vector2(k * STOOKS.x + 2.0 * (row % 2), CUT + FIRST_STOOK + row * STOOKS.y)
			spot += Vector2(rng.randf_range(-0.6, 0.6), rng.randf_range(-0.5, 0.5))
			var look := rng.randi_range(0, LOOKS - 1)
			if _depth(outlines, spot) > OFF_EDGE:
				st.append_from(_part("sheaves", "stook%d" % look), 0, Transform3D(Basis.IDENTITY, Vector3(spot.x, 0.0, spot.y)))
				any = true
	var at := Vector2(rng.randf_range(-14.0, 14.0), CUT)
	if _depth(outlines, at) > REAPERS:
		made.reapers = Vector3(at.x, 0.0, at.y)
		for part: String in ["held", "harvest"]:
			st.append_from(_part("sheaves", part), 0, Transform3D(Basis.IDENTITY, made.reapers))
		any = true
	if any:
		made.sheaves = _done(st, _stuff("field_rim", "sheaves", -1, {"level": 0.3}))
