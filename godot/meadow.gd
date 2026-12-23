extends Node3D
## The meadow of the Godot trial: a mat of grass grown blade by blade in Blender and photographed from the camera's
## angle (blender/build_meadow.py), lush here and dry there after the old game's rules, with tufts, tall grass in seed
## and drifts of daisies, buttercups, poppies and clover. Up close every tuft and clump stands as a card of its own, so
## it hides what is behind it; from afar the ground draws them all as one picture that repeats every `PATCH` metres.
## Bushes of hawthorn, hazel and blackthorn (blender/build_bushes.py) stand in thickets as cards at every distance.

signal mapped

const PATCH := 64.0
const CARD := 1.6
const TUFTS := Vector2i(8, 6)
const FLOWERS := Vector2i(8, 4)
const SHORT := 24
const TALL := 40
## Where a tuft's root lies on its picture, from the left and from the foot.
const TUFT_ROOT := Vector2(0.47, 0.27)
const FLOWER_ROOT := Vector2(0.5, 0.36)
const FAR_PX := Vector2i(2048, 1280)
const MAP_PX := 2048
const STEP := 2.5
const CHUNK := 40
## Between how many pixels a metre the cards take over from the ground's own picture. They come up before it goes, so the meadow
## does not pale in between.
const NEAR := Vector2(24.0, 29.0)
## And between how many the tufts that stand where they are put do.
const LONE := Vector2(2.6, 3.2)
## How far from the middle of a line, or past the edge of a box, the grass keeps off, and how far that is told.
const REACH := 6.0
## At most one bush comes up to a plot of this many metres, across the picture and down it.
const PLOT := Vector2(5.4, 6.4)
const LOOKS := {"hawthorn": 0.45, "hazel": 0.35, "blackthorn": 0.20}
const BUSH_CHUNK := 160.0

var ground := ShaderMaterial.new()
var tuft := ShaderMaterial.new()
var clothes: Array[ShaderMaterial] = []
var worn := {}
var lo := Vector2.ZERO
var size := Vector2.ONE
var turn := 0.0
var pitch := 0.0
var patch: MultiMesh
var patches: Array[MultiMeshInstance3D] = []
var edges: Array[MultiMeshInstance3D] = []
var lone: Array[MultiMeshInstance3D] = []
var lone_tuft: ShaderMaterial
var alone := -1.0
var drawn := Rect2i()
var cards := -1.0
var cards_on := true
var sun := Vector3(-0.62, 0.80, 0.34)
var grid := {}
var yards := {}
var kept_off: Image
var relief: Image


## Lays the ground from `from` to `to`. `height` tells how high it is at a spot, `keep` what no grass grows on: lines,
## [points, half their width], and boxes, [middle, half their size, turned by]. `squares` tells the map's squares, and
## `short` the squares where the grass is trodden and short.
func lay(from: Vector2, to: Vector2, height: Callable, yaw: float, down: float, keep: Array, squares: Dictionary, short: Array) -> ShaderMaterial:
	lo = from
	size = to - from
	turn = yaw
	pitch = down
	grid = squares
	for c: Vector2i in short:
		yards[c] = true
	ground.shader = load("res://shaders/ground.gdshader")
	tuft.shader = load("res://shaders/tuft.gdshader")
	# before the trees and all else that stands on sheets, whose crowns it must not show through
	tuft.render_priority = -1
	worn = {
		"meadow_lo": lo, "meadow_size": size, "meadow_turn": -yaw,
		"meadow_nap": load("res://textures/meadow_nap.png"),
	}
	worn.merge(squares)
	_heights(height)
	_maps(keep, squares, short)
	clothe(ground)
	clothe(tuft)
	var sheets: Array[Texture2D] = [load("res://textures/meadow_tufts.png"), load("res://textures/meadow_flowers.png")]
	tuft.set_shader_parameter("tufts", sheets[0])
	tuft.set_shader_parameter("flowers", sheets[1])
	tuft.set_shader_parameter("boxes", _boxes(sheets[0], TUFTS) + _boxes(sheets[1], FLOWERS))
	tuft.set_shader_parameter("right", Basis(Vector3.UP, yaw) * Vector3.RIGHT)
	tuft.set_shader_parameter("back", Basis(Vector3.UP, yaw) * Vector3.BACK)
	tuft.set_shader_parameter("stretch", 1.0 / cos(pitch))
	tuft.set_shader_parameter("deep", 1.0 / sin(pitch))
	_grow()
	return ground


## What part of its square each picture of a sheet takes up, so that no more of a card is drawn than that.
func _boxes(sheet: Texture2D, many: Vector2i) -> PackedVector4Array:
	var picture := sheet.get_image()
	var square := picture.get_size() / many
	var out := PackedVector4Array()
	for k in many.x * many.y:
		var part := picture.get_region(Rect2i(Vector2i(k % many.x, many.y - 1 - k / many.x) * square, square))
		var used := Rect2(part.get_used_rect().grow(1).intersection(Rect2i(Vector2i.ZERO, square)))
		out.append(Vector4(used.position.x / square.x, used.position.y / square.y, used.end.x / square.x, used.end.y / square.y))
	return out


## Lets a material that runs out into the grass, such as the ballast of a track, know what grows there.
func clothe(material: ShaderMaterial) -> void:
	clothes.append(material)
	for name: String in worn:
		material.set_shader_parameter(name, worn[name])


func _wear(name: String, value: Variant) -> void:
	worn[name] = value
	for material in clothes:
		material.set_shader_parameter(name, value)


func _heights(height: Callable) -> void:
	var nx := int(ceil(size.x / STEP))
	var nz := int(ceil(size.y / STEP))
	var high := PackedFloat32Array()
	high.resize((nx + 1) * (nz + 1))
	var k := 0
	for j in nz + 1:
		var z := lo.y + j * STEP
		for i in nx + 1:
			high[k] = height.call(lo.x + i * STEP, z)
			k += 1
	var picture := Image.create_from_data(nx + 1, nz + 1, false, Image.FORMAT_RF, high.to_byte_array())
	relief = picture.duplicate()
	picture.convert(Image.FORMAT_RH)
	_wear("heights", ImageTexture.create_from_image(picture))
	_wear("height_step", STEP)
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * CHUNK * STEP
	plane.subdivide_width = CHUNK - 1
	plane.subdivide_depth = CHUNK - 1
	plane.center_offset = Vector3(plane.size.x, 0.0, plane.size.y) / 2.0
	plane.custom_aabb = AABB(Vector3(0.0, -2.0, 0.0), Vector3(plane.size.x, 4.0, plane.size.y))
	for j in range(0, nz, CHUNK):
		for i in range(0, nx, CHUNK):
			var piece := MeshInstance3D.new()
			piece.mesh = plane
			piece.material_override = ground
			piece.position = Vector3(lo.x + i * STEP, 0.0, lo.y + j * STEP)
			piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(piece)


func high_at(p: Vector2) -> float:
	var on := (p - lo) / STEP
	var a := Vector2i(on.floor()).clamp(Vector2i.ZERO, relief.get_size() - Vector2i(2, 2))
	var f := on - Vector2(a)
	var near := lerpf(relief.get_pixel(a.x, a.y).r, relief.get_pixel(a.x + 1, a.y).r, f.x)
	var far := lerpf(relief.get_pixel(a.x, a.y + 1).r, relief.get_pixel(a.x + 1, a.y + 1).r, f.x)
	return lerpf(near, far, f.y)


## A picture drawn once on the graphics card, over the whole map or over one patch.
func _once(px: Vector2i, flat: bool) -> SubViewport:
	var view := SubViewport.new()
	view.size = px
	view.disable_3d = flat
	view.own_world_3d = not flat
	view.transparent_bg = flat
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	return view


func _maps(keep: Array, squares: Dictionary, short: Array) -> void:
	var px := Vector2i(roundi(MAP_PX * size.x / size.y), MAP_PX)
	var roofs := _once(px, false)
	var eye := Camera3D.new()
	eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	eye.size = size.y
	eye.far = 60.0
	roofs.add_child(eye)
	var middle := Vector3(lo.x + size.x / 2.0, 0.0, lo.y + size.y / 2.0)
	eye.look_at_from_position(middle + Vector3.UP * 30.0, middle, Vector3.FORWARD)
	eye.current = true
	var tents := MeshInstance3D.new()
	tents.mesh = _tents(keep)
	var paint := ShaderMaterial.new()
	paint.shader = load("res://shaders/bounds.gdshader")
	tents.material_override = paint
	roofs.add_child(tents)
	var trodden: ImageTexture = null
	if squares.has("half_extent"):
		var cells := Vector2i((squares.half_extent * 2.0 / squares.big_size).round())
		var picture := Image.create_empty(cells.x, cells.y, false, Image.FORMAT_R8)
		for c: Vector2i in short:
			if Rect2i(Vector2i.ZERO, cells).has_point(c):
				picture.set_pixelv(c, Color.WHITE)
		trodden = ImageTexture.create_from_image(picture)
	worn["bounds"] = roofs.get_texture()
	var views: Array[SubViewport] = [roofs]
	for which in 2:
		var view := _once(px, true)
		var sheet := ColorRect.new()
		sheet.size = px
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/meadow_map.gdshader")
		mat.set_shader_parameter("which", which)
		mat.set_shader_parameter("lo", lo)
		mat.set_shader_parameter("size", size)
		mat.set_shader_parameter("sun", Vector2(sun.x, sun.z))
		if trodden != null:
			mat.set_shader_parameter("trodden", trodden)
			for name: String in ["grid_centre", "half_extent", "big_size"]:
				mat.set_shader_parameter(name, squares[name])
		sheet.material = mat
		view.add_child(sheet)
		views.append(view)
		worn[["meadow_colours", "meadow_state"][which]] = view.get_texture()
	for i in 4:
		await RenderingServer.frame_post_draw
	for view in views:
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	kept_off = roofs.get_texture().get_image()
	_edges(keep)
	mapped.emit()


## Single tufts along whatever the grass runs up to, now close together and now far apart, so that no edge is drawn with a
## ruler. They stand there only while the cards do.
func _edges(keep: Array) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1870
	var some := FastNoiseLite.new()
	some.seed = 1870
	some.frequency = 0.16
	var chunks := {}
	var along := func(a: Vector2, b: Vector2, out: Vector2, near: float, far: float) -> void:
		for k in int(a.distance_to(b) / 0.42):
			var at := a.lerp(b, rng.randf()) + out * rng.randf_range(near, far)
			if rng.randf() > 0.5 + 0.9 * some.get_noise_2dv(at):
				continue
			if _room(at) < 0.02 or _room(at + out * 0.9) < 0.6:
				continue
			var chunk := Vector2i((at / BUSH_CHUNK).floor())
			if not chunks.has(chunk):
				chunks[chunk] = []
			chunks[chunk].append([at, -1.0, rng.randi_range(TALL, TUFTS.x * TUFTS.y - 1), rng.randf_range(0.7, 1.15)])
	for thing: Array in keep:
		if thing.size() == 2:
			var pts: PackedVector2Array = thing[0]
			for i in range(1, pts.size()):
				var side := (pts[i] - pts[i - 1]).normalized().orthogonal()
				for s: Vector2 in [side, -side]:
					along.call(pts[i - 1] + s * float(thing[1]), pts[i] + s * float(thing[1]), s, 0.0, 0.7)
			continue
		var way := Vector2.from_angle(thing[2])
		var half: Vector2 = thing[1]
		for k in 4:
			var out := way.rotated(PI / 2.0 * k)
			var deep := half.x if k % 2 == 0 else half.y
			var wide := half.y if k % 2 == 0 else half.x
			var mid: Vector2 = thing[0] + out * deep
			along.call(mid - out.orthogonal() * wide, mid + out.orthogonal() * wide, out, 0.12, 0.4)
	for chunk: Vector2i in chunks:
		var one := MultiMeshInstance3D.new()
		one.multimesh = _planted(chunks[chunk], AABB(Vector3(chunk.x, 0.0, chunk.y) * BUSH_CHUNK - Vector3(1.0, 1.5, 1.0), Vector3(BUSH_CHUNK + 2.0, 4.0, BUSH_CHUNK + 2.0)))
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		one.visible = cards > 0.0
		add_child(one)
		edges.append(one)


## How far the nearest thing no grass grows on lies from a spot, from two metres inside it to six away.
func _room(p: Vector2) -> float:
	var on := ((p - lo) / size * Vector2(kept_off.get_size())).floor()
	if not Rect2(Vector2.ZERO, kept_off.get_size()).has_point(on):
		return 0.0
	return kept_off.get_pixelv(Vector2i(on)).srgb_to_linear().r * 8.0 - 2.0


func _trodden(p: Vector2) -> bool:
	if not grid.has("half_extent"):
		return false
	var v: Vector2 = p - grid.grid_centre
	var q: Vector2 = Vector2(v.x - v.y, v.x + v.y) * sqrt(0.5) + grid.half_extent
	return yards.has(Vector2i((q / float(grid.big_size)).floor()))


## Bushes on the open meadow, in thickets with hardly any alone, none so near a track, a street or a yard that it would
## hide it. `wooded` tells whether trees stand at a spot, and there none grows either.
func plant(wooded: Callable) -> void:
	if kept_off == null:
		await mapped
	var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://textures/meadow_bushes.json"))
	var looks: Array = told.looks
	var thick := FastNoiseLite.new()
	thick.seed = 1862
	thick.frequency = 1.0 / 33.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 1862
	var up := Vector2(0.0, -1.0).rotated(-turn)
	var grown := []
	for j in int(size.y / PLOT.y):
		for i in int(size.x / PLOT.x):
			var at := lo + (Vector2(i, j) + Vector2(rng.randf_range(0.1, 0.9), rng.randf_range(0.1, 0.9))) * PLOT
			var luck := rng.randf()
			var which := rng.randf()
			var one := rng.randf()
			var tall := rng.randf_range(0.72, 1.12)
			if luck > lerpf(0.006, 0.55, smoothstep(0.64, 0.80, 0.5 + 0.6 * thick.get_noise_2dv(at))):
				continue
			if _room(at) < 3.2 * tall + 0.4 or _room(at + up * 3.5) < 1.5 or _room(at + up * 6.5) < 0.5 or _trodden(at) or wooded.call(at):
				continue
			for kind: String in LOOKS:
				which -= LOOKS[kind]
				if which < 0.0 or kind == LOOKS.keys()[-1]:
					var some := range(looks.size()).filter(func(k: int) -> bool: return looks[k] == kind)
					grown.append([at, some[int(one * some.size())], tall, rng.randf_range(0.9, 1.12)])
					break
	grown.sort_custom(func(a: Array, b: Array) -> bool: return a[0].rotated(turn).y < b[0].rotated(turn).y)
	var quad := QuadMesh.new()
	var paint := ShaderMaterial.new()
	paint.shader = load("res://shaders/bush.gdshader")
	paint.set_shader_parameter("bushes", load("res://textures/meadow_bushes.png"))
	paint.set_shader_parameter("sun", sun.normalized())
	paint.set_shader_parameter("right", Basis(Vector3.UP, turn) * Vector3.RIGHT)
	paint.set_shader_parameter("back", Basis(Vector3.UP, turn) * Vector3.BACK)
	paint.set_shader_parameter("stretch", 1.0 / cos(pitch))
	paint.set_shader_parameter("deep", 1.0 / sin(pitch))
	quad.material = paint
	var all := MultiMesh.new()
	all.transform_format = MultiMesh.TRANSFORM_3D
	all.use_custom_data = true
	all.mesh = quad
	all.instance_count = grown.size()
	all.custom_aabb = AABB(Vector3(lo.x, -2.0, lo.y), Vector3(size.x, 8.0, size.y))
	var shades := {}
	for k in grown.size():
		var at: Vector2 = grown[k][0]
		var root := Vector3(at.x, high_at(at), at.y)
		all.set_instance_transform(k, Transform3D(Basis.IDENTITY, root))
		all.set_instance_custom_data(k, Color(grown[k][1], grown[k][2], grown[k][3]))
		var chunk := Vector2i((at / BUSH_CHUNK).floor())
		for egg: Array in told.eggs[grown[k][1]]:
			var stands := Transform3D(Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(egg[3], egg[4], egg[5]) * grown[k][2]), root + Basis(Vector3.UP, turn) * Vector3(egg[0], egg[1], egg[2]) * grown[k][2])
			if not shades.has(chunk):
				shades[chunk] = []
			shades[chunk].append(stands)
	var stand := MultiMeshInstance3D.new()
	stand.multimesh = all
	stand.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(stand)
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 8
	ball.rings = 3
	for chunk: Vector2i in shades:
		var some := MultiMesh.new()
		some.transform_format = MultiMesh.TRANSFORM_3D
		some.mesh = ball
		some.instance_count = shades[chunk].size()
		for k in some.instance_count:
			some.set_instance_transform(k, shades[chunk][k])
		var throws := MultiMeshInstance3D.new()
		throws.multimesh = some
		throws.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(throws)


## How far the nearest thing no grass grows on lies, as a land of roofs seen from above: over every line a ridge, over
## every box a hipped roof, each falling a metre for every metre from its edge, so the highest roof at a spot is the
## nearest thing's.
func _tents(keep: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var far := Vector2(maxf(size.x, size.y), maxf(size.x, size.y))
	var c := lo + size / 2.0
	for p: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		verts.append(Vector3(c.x + p.x * far.x, -REACH, c.y + p.y * far.y))
	for thing: Array in keep:
		if thing.size() == 2:
			var pts: PackedVector2Array = thing[0]
			var wide: float = thing[1]
			var last := pts[0]
			_cone(verts, last, wide)
			for i in range(1, pts.size()):
				if pts[i].distance_to(last) < 3.0 and i < pts.size() - 1:
					continue
				var side := (pts[i] - last).normalized().orthogonal() * (wide + REACH)
				for s: Vector2 in [side, -side]:
					_quad(verts, Vector3(last.x, wide, last.y), Vector3(pts[i].x, wide, pts[i].y), Vector3(pts[i].x + s.x, -REACH, pts[i].y + s.y), Vector3(last.x + s.x, -REACH, last.y + s.y))
				last = pts[i]
				_cone(verts, last, wide)
			continue
		var at: Vector2 = thing[0]
		var half: Vector2 = thing[1]
		var way := Vector2.from_angle(thing[2])
		var across := way.orthogonal()
		var deep := minf(minf(half.x, half.y), 2.5)
		var place := func(p: Vector2, up: float) -> Vector3:
			var q: Vector2 = at + way * p.x + across * p.y
			return Vector3(q.x, up, q.y)
		var inner := half - Vector2(deep, deep)
		var signs := [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]
		_quad(verts, place.call(signs[0] * inner, deep), place.call(signs[1] * inner, deep), place.call(signs[2] * inner, deep), place.call(signs[3] * inner, deep))
		for k in 4:
			var a: Vector2 = signs[k]
			var b: Vector2 = signs[(k + 1) % 4]
			_quad(verts, place.call(a * inner, deep), place.call(b * inner, deep), place.call(b * half, 0.0), place.call(a * half, 0.0))
			var off := (a + b) / 2.0 * REACH
			_quad(verts, place.call(a * half, 0.0), place.call(b * half, 0.0), place.call(b * half + off, -REACH), place.call(a * half + off, -REACH))
			_cone(verts, at + way * a.x * half.x + across * a.y * half.y, 0.0)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _quad(verts: PackedVector3Array, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	for p: Vector3 in [a, b, c, a, c, d]:
		verts.append(p)


func _cone(verts: PackedVector3Array, at: Vector2, up: float) -> void:
	for k in 16:
		var a := at + Vector2.from_angle(TAU * k / 16.0) * (up + REACH)
		var b := at + Vector2.from_angle(TAU * (k + 1) / 16.0) * (up + REACH)
		verts.append(Vector3(at.x, up, at.y))
		verts.append(Vector3(a.x, -REACH, a.y))
		verts.append(Vector3(b.x, -REACH, b.y))


## What grows on one patch: for every tuft and clump its root, its own number, its square on the sheet and its size,
## those furthest from the camera first.
func _sown() -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1850
	var sown := []
	for kind: Array in [[0.9, 0, SHORT, Vector2(0.75, 1.2)], [1.25, SHORT, TALL, Vector2(0.9, 1.3)], [1.1, TUFTS.x * TUFTS.y, TUFTS.x * TUFTS.y + FLOWERS.x, Vector2(0.8, 1.15)]]:
		var n := roundi(PATCH / float(kind[0]))
		var apart := PATCH / n
		for j in n:
			for i in n:
				var at := Vector2(i + rng.randf(), j + rng.randf()) * apart
				var grown: Vector2 = kind[3]
				sown.append([at, rng.randf(), rng.randi_range(kind[1], int(kind[2]) - 1), rng.randf_range(grown.x, grown.y)])
	sown.sort_custom(func(a: Array, b: Array) -> bool: return a[0].y < b[0].y)
	return sown


func _planted(what: Array, room: AABB) -> MultiMesh:
	var quad := QuadMesh.new()
	quad.material = tuft
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = quad
	many.instance_count = what.size()
	many.custom_aabb = room
	var data := PackedFloat32Array()
	data.resize(what.size() * 16)
	for k in what.size():
		var one: Array = what[k]
		var o := k * 16
		data[o] = 1.0
		data[o + 5] = 1.0
		data[o + 10] = 1.0
		data[o + 3] = one[0].x
		data[o + 11] = one[0].y
		data[o + 12] = one[1]
		data[o + 13] = one[2]
		data[o + 14] = one[3]
		if one.size() > 4:
			data[o + 7] = one[4]
			data[o + 15] = one[5]
	many.buffer = data
	return many


## Tufts that stand where they are put till far off, such as the dry grass along a river: for each its root, its square on the
## sheet, how big it is, how high it stands and how dry it is. From further off whoever wears the meadow's clothes draws them,
## as much as `painted` says.
func stand(tufts: Array) -> void:
	tufts.sort_custom(func(a: Array, b: Array) -> bool: return a[0].rotated(turn).y < b[0].rotated(turn).y)
	lone_tuft = tuft.duplicate()
	clothe(lone_tuft)
	var chunks := {}
	for t: Array in tufts:
		var chunk := Vector2i((t[0] / BUSH_CHUNK).floor())
		if not chunks.has(chunk):
			chunks[chunk] = []
		chunks[chunk].append([t[0], -1.0, t[1], t[2], t[3], t[4]])
	for chunk: Vector2i in chunks:
		var one := MultiMeshInstance3D.new()
		one.multimesh = _planted(chunks[chunk], AABB(Vector3(chunk.x, 0.0, chunk.y) * BUSH_CHUNK - Vector3(1.0, 1.5, 1.0), Vector3(BUSH_CHUNK + 2.0, 4.0, BUSH_CHUNK + 2.0)))
		one.material_override = lone_tuft
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		lone.append(one)


func _grow() -> void:
	var sown := _sown()
	patch = _planted(sown, AABB(Vector3(-1.0, -1.5, -1.0), Vector3(PATCH + 2.0, 4.0, PATCH + 2.0)))
	var all := TUFTS.x * TUFTS.y
	var kinds := {"meadow_tufts": Vector2i(0, SHORT), "meadow_stalks": Vector2i(SHORT, all), "meadow_blooms": Vector2i(all, all + FLOWERS.x)}
	var views := {}
	for name: String in kinds:
		var view := _once(FAR_PX, true)
		var bed := Node2D.new()
		bed.set_script(preload("res://meadow_far.gd"))
		bed.lay(sown, kinds[name], pitch)
		view.add_child(bed)
		views[name] = view
	for i in 4:
		await RenderingServer.frame_post_draw
	for name: String in views:
		var picture: Image = views[name].get_texture().get_image()
		picture.generate_mipmaps()
		_wear(name, ImageTexture.create_from_image(picture))
		views[name].queue_free()


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or patch == null:
		return
	var screen := get_viewport().get_visible_rect().size
	var tall := cam.size
	var back := cam.global_basis.z
	var foot := cam.global_position - back * (cam.global_position.y / back.y)
	if cam.projection == Camera3D.PROJECTION_PERSPECTIVE:
		tall = 2.0 * cam.global_position.distance_to(foot) * tan(deg_to_rad(cam.fov) / 2.0)
	var density := screen.y * get_viewport().scaling_3d_scale / tall
	var near := clampf(inverse_lerp(NEAR.x, NEAR.y, density), 0.0, 1.0) if cards_on else 0.0
	if near != cards:
		cards = near
		_wear("meadow_far", 1.0 - smoothstep(0.25, 1.0, near))
		tuft.set_shader_parameter("shown", smoothstep(0.0, 0.75, near))
		for one in edges:
			one.visible = near > 0.0
	var by := clampf(inverse_lerp(LONE.x, LONE.y, density), 0.0, 1.0)
	if by != alone and lone_tuft != null:
		alone = by
		_wear("painted", 1.0 - smoothstep(0.25, 1.0, by))
		lone_tuft.set_shader_parameter("shown", smoothstep(0.0, 0.75, by))
		for one in lone:
			one.visible = by > 0.0
	var seen := Rect2i()
	if near > 0.0:
		var middle := Vector2(foot.x, foot.z).rotated(turn)
		var half := Vector2(tall * screen.x / screen.y, tall / sin(pitch)) / 2.0 + Vector2(2.0, 2.0)
		var a := Vector2i(((middle - half) / PATCH).floor())
		var b := Vector2i(((middle + half + Vector2(0.0, 2.0)) / PATCH).floor())
		seen = Rect2i(a, b - a + Vector2i.ONE)
	if seen == drawn:
		return
	drawn = seen
	while patches.size() < seen.get_area():
		var one := MultiMeshInstance3D.new()
		one.multimesh = patch
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		one.rotation.y = turn
		add_child(one)
		patches.append(one)
	for k in patches.size():
		patches[k].visible = k < seen.get_area()
		if patches[k].visible:
			var at := Vector2(seen.position + Vector2i(k % seen.size.x, k / seen.size.x)) * PATCH
			at = at.rotated(-turn)
			patches[k].position = Vector3(at.x, 0.0, at.y)
