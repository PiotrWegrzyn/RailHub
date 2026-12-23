extends Node3D
## What blender/lay_districts.py lays out: the example districts, two for every age a town goes through, on a map of their own, and the
## orchards of any map, one of a few to every cell. Grounds lie in one sheet over the meadow; the game's own things come from one model
## with one material, and trees and hedges stand on upright sheets.

const PARTED := 16.0
## How high a pavement lies above its street (district_kit.py).
const STEP := 0.14
## The things of a district stand in squares this wide, in metres, each a mesh of its own, so that up close most of them are not drawn.
const SQUARE := 24.0
const ALL := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
const NO_SHADE := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
const ONLY_SHADE := GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
var main: Node3D
var base := 0.0
var things := {}
var wear: StandardMaterial3D
var pictured := {}


## Stands all districts of a layout in a scene.
func stand(scene: Node3D, path: String) -> void:
	main = scene
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var orchards := _orchard_cells()
	if not data.has("districts") and orchards.is_empty() or not ResourceLoader.exists("res://models/things.glb"):
		return
	base = main._yaw_of(main._at(Vector2(1, 0)) - main._at(Vector2.ZERO))
	pictured = JSON.parse_string(FileAccess.get_file_as_string("res://models/trees.json"))
	things = _parts("things")
	wear = StandardMaterial3D.new()
	wear.vertex_color_use_as_albedo = true
	wear.vertex_color_is_srgb = true
	wear.albedo_texture = load("res://textures/things.webp")
	wear.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	wear.roughness = 1.0
	var leaves := ShaderMaterial.new()
	leaves.shader = load("res://shaders/tree.gdshader")
	leaves.set_shader_parameter("picture", load("res://textures/trees.webp"))
	leaves.set_shader_parameter("sun", main.sun_way())
	var shades := _parts("trees")
	if not orchards.is_empty():
		_orchards(orchards, leaves, shades)
	if not data.has("districts"):
		return
	var cover := _cover(load("res://textures/districts_soft.png"), load("res://textures/districts_hard.png"))
	var raised: ShaderMaterial = cover.duplicate()
	raised.render_priority = -3
	var water := ShaderMaterial.new()
	water.shader = load("res://shaders/pond.gdshader")
	water.render_priority = -2
	water.next_pass = ShaderMaterial.new()
	water.next_pass.shader = load("res://shaders/pond_mark.gdshader")
	water.next_pass.render_priority = -2
	var parts := []
	for one: Dictionary in data.districts:
		_ground(one, cover)
		for ring: Array in one.ponds:
			_pond(ring, water)
			_mirror(one, ring)
		_blocks(one, raised)
		for home: Array in one.homes:
			main._stand(home[0], Transform3D(Basis(Vector3.UP, base + PI / 2.0 - deg_to_rad(home[3])), _spot(home[1], home[2], home[4])))
		var told := _told(one, path.get_file())
		parts.append_array(_seen(one.things, told[0], told[1]))
		_trees(one, leaves, shades)
	for part: Array in _built(parts):
		_show(part[0], wear, part[1])


## What the ground is laid with where two pictures say so.
func _cover(soft: Texture2D, hard: Texture2D) -> ShaderMaterial:
	var cover := ShaderMaterial.new()
	cover.shader = load("res://shaders/cover.gdshader")
	cover.set_shader_parameter("soft", soft)
	cover.set_shader_parameter("hard", hard)
	cover.set_shader_parameter("paving", load("res://textures/paving.webp"))
	cover.render_priority = -4
	return cover


func _orchard_cells() -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for c: Vector2i in main.layout:
		var b: Array = main.layout[c].b
		if not b.is_empty() and b[0][0] == "orchard" and not main.town_cells.has(c):
			found.append(c)
	return found


## The rows of every orchard below its farmstead, in one of a few looks, never the same as the cell before it.
func _orchards(cells: Array[Vector2i], leaves: Material, shades: Dictionary) -> void:
	var looks: Array = JSON.parse_string(FileAccess.get_file_as_string("res://orchards.json")).districts
	var nothing := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	var cover := _cover(load("res://textures/orchards.png"), ImageTexture.create_from_image(nothing))
	var stood := {}
	for c in cells:
		var k := posmod(c.x + 2 * c.y, looks.size())
		var one: Dictionary = looks[k].duplicate(true)
		var by := Vector2(c) * float(main.cm)
		if not stood.has(k):
			var all: Array = one.things
			var from := int(one.shared[0])
			var to := int(one.shared[1])
			var told := _told(one, "orchards.json")
			var own := func(list: Array) -> Array: return list.slice(0, from) + list.slice(to)
			var shared := func(list: Array) -> Array: return list.slice(from, to)
			stood[k] = [own, shared].map(func(some: Callable) -> Array: return _built(_seen(some.call(all), some.call(told[0]), some.call(told[1]))))
		for some: Array in stood[k].slice(0, 1 if cells.has(c + Vector2i.LEFT) else 2):
			for part: Array in some:
				_show(part[0], wear, part[1])
				(get_child(-1) as Node3D).position = _spot(by.x, by.y) - _spot(0, 0)
		one.at = [by.x, by.y]
		for tree: Array in one.trees:
			tree[1] += by.x
			tree[2] += by.y
		_ground(one, cover)
		_trees(one, leaves, shades)


## Where a spot of the map lies, some way above the ground.
func _spot(x: float, y: float, up := 0.0) -> Vector3:
	return main._at(Vector2(x, y)) + Vector3.UP * up


## Every mesh of a model by its name.
func _parts(name: String) -> Dictionary:
	var found := {}
	var node: Node = (load("res://models/%s.glb" % name) as PackedScene).instantiate()
	for part in node.find_children("*", "MeshInstance3D", true, false):
		found[String(part.name)] = (part as MeshInstance3D).mesh
	node.free()
	return found


func _show(mesh: Mesh, material: Material, casting := NO_SHADE) -> void:
	var shown := MeshInstance3D.new()
	shown.mesh = mesh
	shown.material_override = material
	shown.cast_shadow = casting
	add_child(shown)


## One sheet over a whole district: where in the pictures of the grounds a corner lies goes along as its first place, where on the map
## as its second.
func _ground(one: Dictionary, cover: Material) -> void:
	var lo := Vector2(one.at[0], one.at[1]) + Vector2.ONE * float(one.span[0])
	var all := float(one.span[1])
	_show(_sheet(one, PackedVector2Array([lo, lo + Vector2(all, 0), lo + Vector2(all, all), lo + Vector2(0, all)]), 0.03), cover)


func _sheet(one: Dictionary, outline: PackedVector2Array, up: float) -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var lo := Vector2(one.at[0], one.at[1]) + Vector2.ONE * float(one.span[0])
	var part: Array = one.ground
	for k in Geometry2D.triangulate_polygon(outline):
		var q := outline[k]
		st.set_uv(Vector2(part[0], part[1]) + (q - lo) / float(one.span[1]) * Vector2(part[2], part[3]))
		st.set_uv2(q)
		st.set_color(Color(1.0 if one.asphalt else 0.0, 0, 0))
		st.set_normal(Vector3.UP)
		st.add_vertex(_spot(q.x, q.y, up))
	return st.commit()


func _pond(ring: Array, water: Material) -> void:
	var middle := Vector2.ZERO
	var reach := 0.0
	for p: Array in ring:
		middle += Vector2(p[0], p[1]) / ring.size()
	for p: Array in ring:
		reach = maxf(reach, (Vector2(p[0], p[1]) - middle).dot(Vector2(1, -1)))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := [[1.04, 0.0], [0.94, 0.22], [0.8, 0.55], [0.55, 0.9], [0.0, 1.0]]
	for k in ring.size():
		var a := Vector2(ring[k][0], ring[k][1])
		var b := Vector2(ring[(k + 1) % ring.size()][0], ring[(k + 1) % ring.size()][1])
		for s in steps.size() - 1:
			var corners := [[a, steps[s]], [b, steps[s]], [b, steps[s + 1]], [a, steps[s]], [b, steps[s + 1]], [a, steps[s + 1]]]
			for corner: Array in corners:
				var q: Vector2 = middle + (corner[0] - middle) * float(corner[1][0])
				st.set_color(Color(corner[1][1], 0.5 + 0.5 * (q - middle).dot(Vector2(1, -1)) / reach, 0))
				st.set_uv2(q)
				st.set_normal(Vector3.UP)
				st.add_vertex(_spot(q.x, q.y, 0.05 + float(ring[0][2])))
	_show(st.commit(), water)


## What stands round a pond, upside down in it.
func _mirror(one: Dictionary, ring: Array) -> void:
	var middle := Vector2.ZERO
	for p: Array in ring:
		middle += Vector2(p[0], p[1]) / ring.size()
	var reach := 0.0
	for p: Array in ring:
		reach = maxf(reach, middle.distance_to(Vector2(p[0], p[1])))
	var near := func(thing: Array) -> bool: return middle.distance_to(Vector2(thing[1], thing[2])) < reach + 6.0
	var up := 0.05 + float(ring[0][2])
	var over := Transform3D(Basis.from_scale(Vector3(1, -1, 1)), Vector3.UP * 2.0 * up)
	var sheets := []
	for tree: Array in one.trees.filter(near):
		var seen: Dictionary = pictured[tree[0]]
		var s := float(tree[3])
		var before := float(seen.before) * s
		# A sheet nearer to the viewer than its trunk is as much further up it.
		var where := _sheet_of(seen, s, _spot(tree[1], tree[2], tree[4]))
		where.origin -= Vector3(0, before * tan(main.view_pitch), before)
		sheets.append([where.origin.z, over * where, seen.place, Color.WHITE])
	if not sheets.is_empty():
		_upright(sheets, _mirrored(load("res://textures/trees.webp"), true, 1.1, up))
	var under := _mirrored(load("res://textures/things.webp"), false, 0.6, up)
	for part: Array in _built(_seen(one.things.filter(near), [], [])):
		_show(part[0], under, NO_SHADE)
		(get_child(-1) as Node3D).transform = over


func _mirrored(picture: Texture2D, sheets: bool, light: float, up: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/mirrored.gdshader")
	material.set_shader_parameter("picture", picture)
	material.set_shader_parameter("sheets", sheets)
	material.set_shader_parameter("light", light)
	material.set_shader_parameter("water", up)
	material.render_priority = -1
	return material


## The blocks of a town: each a step above its streets, inside a kerb of long stones with their edge worn round.
func _blocks(one: Dictionary, raised: Material) -> void:
	if one.plats.is_empty():
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tones := RandomNumberGenerator.new()
	for plat: Array in one.plats:
		var lo := Vector2(plat[0], plat[1])
		var hi := Vector2(plat[2], plat[3])
		var outline := _rounded(lo, hi, plat[4])
		_show(_sheet(one, outline, STEP), raised)
		for k in outline.size():
			var a := outline[k]
			var b := outline[(k + 1) % outline.size()]
			var many := maxi(1, roundi(a.distance_to(b) / 1.15))
			for n in many:
				_kerbstone(st, a.lerp(b, float(n) / many), a.lerp(b, float(n + 1) / many), (lo + hi) / 2.0, tones.randf_range(0.86, 1.08))
	var stone := StandardMaterial3D.new()
	stone.vertex_color_use_as_albedo = true
	stone.roughness = 1.0
	_show(st.commit(), stone)


## An oblong's outline with its corners rounded.
func _rounded(lo: Vector2, hi: Vector2, r: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for corner: Array in [[hi.x - r, lo.y + r, -90], [hi.x - r, hi.y - r, 0], [lo.x + r, hi.y - r, 90], [lo.x + r, lo.y + r, 180]]:
		for k in 7:
			var a := deg_to_rad(corner[2] + 15.0 * k)
			points.append(Vector2(corner[0], corner[1]) + r * Vector2(cos(a), sin(a)))
	return points


func _kerbstone(st: SurfaceTool, a: Vector2, b: Vector2, middle: Vector2, tone: float) -> void:
	var out := (b - a).orthogonal().normalized()
	if out.dot((a + b) / 2.0 - middle) < 0.0:
		out = -out
	var gap := (b - a) * 0.012
	a += gap
	b -= gap
	# Its top, its worn edge and its face to the street.
	var line := [[-0.3, STEP + 0.012], [-0.035, STEP + 0.012], [0.0, STEP - 0.03], [0.012, 0.0]]
	for k in line.size() - 1:
		var p: Array = line[k]
		var q: Array = line[k + 1]
		var normal := Vector3.UP if k == 0 else (_spot(out.x, out.y) - _spot(0, 0)) + Vector3.UP * (1.0 if k == 1 else 0.0)
		normal = normal.normalized()
		st.set_normal(normal)
		var shade := tone * (1.0 if k < 2 else 0.8)
		st.set_color(Color(0.50 * shade, 0.475 * shade, 0.43 * shade))
		var corners := [_edge(a, out, p), _edge(b, out, p), _edge(b, out, q), _edge(a, out, q)]
		var shown: Vector3 = (corners[2] - corners[0]).cross(corners[1] - corners[0])
		for n: int in ([0, 1, 2, 0, 2, 3] if shown.dot(normal) > 0.0 else [0, 2, 1, 0, 3, 2]):
			st.add_vertex(corners[n])


func _edge(at: Vector2, out: Vector2, place: Array) -> Vector3:
	return _spot(at.x + out.x * place[0], at.y + out.y * place[0], place[1])


## What of the things of a district the camera sees and what the sun does, thing by thing, or two empty lists if they must be drawn whole.
func _told(one: Dictionary, file: String) -> Array:
	var told: Array = main.seen.district(one, file, things, main._model_mesh)
	return [told.slice(0, one.things.size()), told.slice(one.things.size())]


## What some things are to be built of, square by square, each part with how it throws shade: what of them the camera sees and what the sun
## does, or all of them at once. The camera is told of the skyscrapers among them, or it would cut off their tops.
func _seen(list: Array, shown: Array, lit: Array) -> Array:
	var squares := {}
	for k in list.size():
		var one: Array = list[k]
		if not things.has(one[0]):
			push_warning("no model of ", one[0])
			continue
		main.seen.hold(things[one[0]])
		var box := _place(one) * (things[one[0]] as Mesh).get_aabb()
		if box.end.y > main.USUAL_HEIGHT:
			main.towers.append(box)
		squares.get_or_add(Vector2i((Vector2(one[1], one[2]) / SQUARE).floor()), []).append(k)
	var parts := []
	for square: Array in squares.values():
		var of := func(all: Array) -> Array: return square.map(func(k: int) -> Variant: return all[k])
		if shown.is_empty():
			parts.append([_things.bind(of.call(list)), ALL])
		else:
			parts.append([_things.bind(of.call(list), of.call(shown)), NO_SHADE])
			parts.append([_things.bind(of.call(list), of.call(lit), true), ONLY_SHADE])
	return parts


## The meshes of what `_seen` tells of.
func _built(parts: Array) -> Array:
	var arrays: Array = main.seen.on_threads(parts.size(), func(k: int) -> Array: return parts[k][0].call())
	var made := []
	for k in parts.size():
		if not arrays[k].is_empty():
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays[k])
			made.append([mesh, parts[k][1]])
	return made


## A thing looks along x and has z to its right.
func _place(one: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, base - deg_to_rad(one[3])) * Basis.from_scale(Vector3(1, 1, one[5])), _spot(one[1], one[2], one[4]))


## Everything the game's own models are, each in its place, or as much of each as it is told of, or no more than the shape of that.
func _things(list: Array, told := [], shape := false) -> Array:
	var all := SurfaceTool.new()
	var any := false
	for k in list.size():
		var part: RefCounted = main.seen.part(things[list[k][0]], -1 if told.is_empty() else int(told[k]), shape)
		if not part.arrays[Mesh.ARRAY_INDEX].is_empty():
			all.append_from(part, 0, _place(list[k]))
			any = true
	if any and not told.is_empty():
		main.seen.tidy(all)
	return all.commit_to_arrays() if any else []


func _many(mesh: Mesh, places: Array, material: Material, casting := GeometryInstance3D.SHADOW_CASTING_SETTING_ON) -> MultiMeshInstance3D:
	var all := MultiMesh.new()
	all.transform_format = MultiMesh.TRANSFORM_3D
	all.mesh = mesh
	all.instance_count = places.size()
	for k in places.size():
		all.set_instance_transform(k, places[k])
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = all
	shown.material_override = material
	shown.cast_shadow = casting
	shown.lod_bias = main.WHOLE
	add_child(shown)
	return shown


## Trees and hedges: a sheet with its picture for each, those further off first, and what throws their shade.
func _trees(one: Dictionary, leaves: Material, shades: Dictionary) -> void:
	var sheets := []
	var thrown := {}
	var boxes := []
	var tones := RandomNumberGenerator.new()
	tones.seed = 5
	for tree: Array in one.trees:
		var seen: Dictionary = pictured[tree[0]]
		var at := _spot(tree[1], tree[2], tree[4])
		var s := float(tree[3])
		var where := _sheet_of(seen, s, at)
		var warm := tones.randf_range(-0.04, 0.04)
		var tone := tones.randf_range(0.46, 0.53)
		sheets.append([at.z, where, seen.place, Color(tone + warm * 0.5, tone, tone - warm, seen.get("wide", 1.0) * s * 0.6 / PARTED)])
		if not thrown.has(tree[0]):
			thrown[tree[0]] = []
		thrown[tree[0]].append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3.ONE * s), at))
	for hedge: Array in one.hedges:
		var seen: Dictionary = pictured[hedge[0]]
		var level: bool = hedge[0] == "hedge_x"
		var along := Vector2(1, 0) if level else Vector2(0, 1)
		var front := Vector2(0, 1) if level else Vector2(-1, 0)
		var from := Vector2(hedge[1], hedge[2])
		var run := _spot(from.x + along.x, from.y + along.y) - _spot(from.x, from.y)
		var foot: Vector2 = from + front * float(seen.before)
		var long := float(seen.right) - float(seen.left)
		var where := Transform3D(Basis(run * long, Vector3.UP * (seen.high - seen.low), Vector3.BACK), _spot(foot.x, foot.y, hedge[3] + seen.low))
		var middle := from + along * long / 2.0
		sheets.append([_spot(middle.x, middle.y).z, where, seen.place, Color(0.5, 0.5, 0.5, 1.2 / PARTED)])
		var turn := Basis(Vector3.UP, base + (0.0 if level else PI / 2.0)) * Basis.from_scale(Vector3(long, 1.15, 0.62))
		boxes.append(Transform3D(turn, _spot(middle.x, middle.y, hedge[3] + 0.575)))
	if sheets.is_empty():
		return
	_upright(sheets, leaves)
	var dark := StandardMaterial3D.new()
	dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	for name: String in thrown:
		if shades.has(name):
			_many(shades[name], thrown[name], dark, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	if not boxes.is_empty():
		_many(BoxMesh.new(), boxes, dark, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)


## Where a tree's sheet stands: through its trunk, a little nearer to the viewer.
func _sheet_of(seen: Dictionary, s: float, at: Vector3) -> Transform3D:
	var frame := Basis(Vector3.RIGHT * (seen.right - seen.left) * s, Vector3.UP * (seen.high - seen.low) * s, Vector3.BACK)
	return Transform3D(frame, at + Vector3(seen.left, seen.low, seen.before) * s)


## Upright sheets, those further off first.
func _upright(sheets: Array, material: Material) -> void:
	sheets.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var quad := SurfaceTool.new()
	quad.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
		quad.set_uv(Vector2(k.x, 1.0 - k.y))
		quad.set_normal(Vector3.UP)
		quad.add_vertex(Vector3(k.x, k.y, 0))
	var all := MultiMesh.new()
	all.transform_format = MultiMesh.TRANSFORM_3D
	all.use_colors = true
	all.use_custom_data = true
	all.mesh = quad.commit()
	all.instance_count = sheets.size()
	for k in sheets.size():
		var place: Array = sheets[k][2]
		all.set_instance_transform(k, sheets[k][1])
		all.set_instance_color(k, sheets[k][3])
		all.set_instance_custom_data(k, Color(place[0], place[1], place[2], place[3]))
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = all
	shown.material_override = material
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shown)
