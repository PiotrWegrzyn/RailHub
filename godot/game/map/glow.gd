class_name MapGlow
extends Node3D
## The light round the buildings that came up near a station over the year behind, in the colour of how rare each is.
## The map is always seen from the same side, so how far every spot of the picture is from a model is worked out once,
## on another thread, however many there are of it.

const LIGHT: Shader = preload("res://game/map/glow.gdshader")
const RARITY: JSON = preload("res://data/tables/rarity.json")
const PORTS: JSON = preload("res://data/tables/ports.json")
## How many pixels a metre takes in the picture a model is measured in.
const DOTS := 3.0
## How far from a building's parts the light still runs round all of them rather than between them, in metres, and how
## much further than measured it is there without that being such a gap.
const GAP := 7.0
const SLACK := 0.5
## How far round a building the light reaches and how wide its bright edge is, in points of the window, where a cell is
## so many points across and where it is as many as the last.
const REACH := Vector2(10.0, 24.0)
const EDGE := Vector2(1.8, 3.0)
const ACROSS := Vector2(32.0, 384.0)
const FAR := 1.0e6
## How much of the edge of a picture is not measured, as past it there is nothing to measure from.
const EDGES := 2

var buildings: MapBuildings
## The buildings that glow, month by month, the newest first, and how strongly from 0 to 1: [[built, shows]], `built` as
## the core's "month_changes" has it.
var marked: Array = []:
	set(to):
		_stale = _stale or to != marked
		marked = to
var _stale := false
## By model and the way it is turned: what shows its light once it is measured, null till then.
var _lights := {}
var _untaken: Array[Array] = []
var _taking := false
var _jobs := MapJobs.new(2)
var _sheet := _bent()
var _white := StandardMaterial3D.new()
var _reach := Vector2.ONE


func _init() -> void:
	_white.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	# lit so that it comes out white
	_white.albedo_color = Color(1.4, 1.4, 1.4)


## Follows the camera, a metre taking so many points of the window.
func look(points: float) -> void:
	var near := clampf(inverse_lerp(log(ACROSS.x), log(ACROSS.y), log(points * Core.METRES)), 0.0, 1.0)
	_reach = Vector2(lerpf(REACH.x, REACH.y, near), lerpf(EDGE.x, EDGE.y, near)) / points
	for one: MultiMeshInstance3D in _lights.values():
		if one != null:
			one.material_override.set_shader_parameter("reach", _reach)


## Looks anew where the buildings that glow stand.
func find() -> void:
	_stale = _stale or not marked.is_empty()


func done() -> bool:
	return not _stale and not _taking and _untaken.is_empty() and not _jobs.busy()


func _process(_delta: float) -> void:
	if _stale:
		_stale = false
		_light()
	if not _taking and not _untaken.is_empty():
		_take()
	if _jobs.busy():
		for one: Array in _jobs.taken():
			_show(one[0], one[1], one[2])


func _exit_tree() -> void:
	_jobs.finish()


## Lights what glows and still stands, each as the newest month that put it up has it.
func _light() -> void:
	var places := {}
	var lit := {}
	for month: Array in marked:
		for one: Dictionary in month[0]:
			var here: Array = buildings.roofs.get(one.cell, []).filter(func(roof: Array) -> bool: return roof[0] == one.kind)
			for n in range(int(one.stood), mini(int(one.stood) + int(one.count), here.size())):
				var which := [one.cell, one.kind, n]
				if lit.has(which):
					continue
				lit[which] = true
				places.get_or_add([here[n][4], here[n][5], _white], []).append([here[n][1], Color(_colour(one.kind), month[1])])
	for key: Array in places:
		if not _lights.has(key):
			_lights[key] = null
			_untaken.append(key)
	for key: Array in _lights:
		if _lights[key] != null:
			_place(_lights[key].multimesh, places.get(key, []))


static func _place(many: MultiMesh, places: Array) -> void:
	many.instance_count = places.size()
	for n in places.size():
		many.set_instance_transform(n, Transform3D(Basis.IDENTITY, places[n][0]))
		many.set_instance_color(n, places[n][1])


## The colour of how rare a building of a kind is, as bright as it goes.
static func _colour(kind: String) -> Color:
	var tier: Array = PORTS.data.TIER_COLOURS[RARITY.data.RARITY[kind]]
	return (Color(tier[0], tier[1], tier[2]) / float(tier.max())).srgb_to_linear()


## Takes pictures of the models not measured yet and has each measured.
func _take() -> void:
	_taking = true
	var keys := _untaken
	_untaken = []
	var taken: MapStudio.Taken = await MapStudio.photograph(self, keys, DOTS)
	if taken == null:
		return
	_untaken.append_array(taken.left)
	for key: Array in taken.spots:
		var seen := MapStudio.frame(key[0].get_aabb(), key[1], DOTS, false)
		var middle: Vector2 = taken.spots[key]
		var corner := (middle + Vector2(seen.position.x, -seen.end.y) * DOTS).floor()
		var model := taken.image.get_region(Rect2i(Vector2i(corner), Vector2i((seen.size * DOTS).ceil()) + Vector2i.ONE))
		var beside := ceili(GAP * DOTS) + EDGES
		var picture := Image.create_empty(model.get_width() + 2 * beside, model.get_height() + 2 * beside, false, model.get_format())
		picture.blit_rect(model, Rect2i(Vector2i.ZERO, model.get_size()), Vector2i.ONE * beside)
		picture.srgb_to_linear()
		picture.convert(Image.FORMAT_R8)
		var size := picture.get_size() - Vector2i.ONE * 2 * EDGES
		var from := corner - Vector2.ONE * (beside - EDGES) - middle
		var covers := Rect2(Vector2(from.x, -from.y - size.y) / DOTS, Vector2(size) / DOTS)
		_jobs.start(_measure.bind(key, covers, picture.get_data(), picture.get_width()))
	_taking = false


func _show(key: Array, covers: Rect2, away: Image) -> void:
	var paint := ShaderMaterial.new()
	paint.shader = LIGHT
	paint.render_priority = 4
	paint.set_shader_parameter("away", ImageTexture.create_from_image(away))
	paint.set_shader_parameter("pixel", 1.0 / DOTS)
	paint.set_shader_parameter("covers", Vector4(covers.position.x, covers.position.y, covers.end.x, covers.end.y))
	paint.set_shader_parameter("reach", _reach)
	var one := MultiMeshInstance3D.new()
	one.multimesh = MultiMesh.new()
	one.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	one.multimesh.use_colors = true
	one.multimesh.mesh = _sheet
	one.material_override = paint
	one.layers = MapLayers.BODIES
	one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	one.extra_cull_margin = 16384.0
	add_child(one)
	_lights[key] = one
	_stale = true


## How far every pixel of a picture is from what it shows, in metres, below 0 on it. `covered` is how much of each
## pixel that takes.
func _measure(key: Array, covers: Rect2, covered: PackedByteArray, wide: int) -> Array:
	var away := PackedFloat32Array()
	away.resize(covered.size())
	for at in covered.size():
		away[at] = FAR if covered[at] == 0 else 0.5 - covered[at] / 255.0
	_spread(away, wide)
	# what is far from all that is too far from it lies between its parts
	var gap := GAP * DOTS
	var out := PackedFloat32Array()
	out.resize(away.size())
	for at in away.size():
		out[at] = FAR if away[at] < gap - 1.0 else maxf(gap - away[at], 0.0)
	_spread(out, wide)
	var slack := SLACK * DOTS
	for at in away.size():
		if away[at] < gap:
			var closer := gap - out[at]
			away[at] = maxf(lerpf(away[at], closer, smoothstep(slack, 2.0 * slack, away[at] - closer)), -0.5)
		away[at] /= DOTS
	@warning_ignore("integer_division")
	var tall := away.size() / wide
	var image := Image.create_from_data(wide, tall, false, Image.FORMAT_RF, away.to_byte_array())
	image = image.get_region(Rect2i(EDGES, EDGES, wide - 2 * EDGES, tall - 2 * EDGES))
	image.convert(Image.FORMAT_RH)
	return [key, covers, image]


## Has every pixel be no further away than those round it and the way to them, but for the edge of the picture.
static func _spread(away: PackedFloat32Array, wide: int) -> void:
	var steps := PackedInt32Array([-1, -wide, -wide - 1, -wide + 1, -wide - 2, -wide + 2, -2 * wide - 1, -2 * wide + 1])
	var long := PackedFloat32Array([1.0, 1.0, sqrt(2.0), sqrt(2.0), sqrt(5.0), sqrt(5.0), sqrt(5.0), sqrt(5.0)])
	@warning_ignore("integer_division")
	var tall := away.size() / wide
	for way: int in [1, -1]:
		for row in range(EDGES, tall - EDGES):
			for col in range(EDGES, wide - EDGES):
				var at := row * wide + col
				if way < 0:
					at = away.size() - 1 - at
				var least := away[at]
				for k in 8:
					least = minf(least, away[at + way * steps[k]] + long[k])
				away[at] = least


## The sheet the light lies on, which the shader bends and stretches.
static func _bent() -> ArrayMesh:
	var verts := PackedVector3Array()
	for up in 3:
		for side in 2:
			verts.append(Vector3(side, up, 0.0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 3, 0, 3, 2, 2, 3, 5, 2, 5, 4])
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made
