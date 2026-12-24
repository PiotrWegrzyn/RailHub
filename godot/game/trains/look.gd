class_name TrainLook
extends Node3D
## One look of an engine, a tender or a car, with all of the trains on the map that wear it standing where
## the core puts them.

const Letters := preload("res://game/windows/kit/look.gd")
const EVERYWHERE := AABB(Vector3(-1e5, -100.0, -1e5), Vector3(4e5, 400.0, 4e5))
## A plain box in place of a model that is still to be made: how wide, how high over the rails and from
## where, in metres, and its colours.
const WIDE := 2.6
const FROM := 0.55
const PROUD := 0.02  # how far off the box its name stands
const HIGH := {"engine": 3.4, "tender": 2.6, "car": 2.9, "unit": 3.6, "tail": 3.6}
const COLOURS := {
	"engine": Color(0.13, 0.22, 0.17), "tender": Color(0.13, 0.22, 0.17), "unit": Color(0.42, 0.16, 0.12),
	"tail": Color(0.42, 0.16, 0.12), "car": Color(0.33, 0.24, 0.17),
}
const RIDERS := {"passengers": Color(0.42, 0.21, 0.11), "mail": Color(0.40, 0.12, 0.10), "dining": Color(0.36, 0.15, 0.16)}
const LETTERS := Color(0.93, 0.88, 0.76)
## How far each model of an engine reaches ahead of its origin and behind it, buffer to buffer
## (tools/godot/train_ends.gd): it stands with the middle between those where the core has it.
const ENDS := "res://data/train_ends.json"
## Goods whose models go by another name.
const CALLED := {"iron ore": "iron", "dairy products": "dairy", "luxury goods": "luxuries"}
## From how many pixels a metre small parts, of semaphores too, and the names on boxes show, and trains
## throw a shade. Seen from further off than the first, which is the look trial's, small parts break into dots.
const FINE_FROM := 24.0
const LETTERS_FROM := 5.0
const INKED := 64  # how tall the letters are drawn on the picture of a name, in pixels
const SHADE_FROM := 1.1
## Up to how many pixels a metre a dark line, a pixel wide, parts trains from the track they would be lost on.
const EDGED_TO := 2.6

## How far ahead of its origin the model has its middle, and where its chimney's mouth is from there:
## along and up from the rails, or null.
var middle := 0.0
## Whether the model of a unit's last car is built facing back, its red lamps lit.
var turned_round := false
var chimney: Variant = null
var _parts: Array[MultiMeshInstance3D] = []
var _body := MultiMeshInstance3D.new()
var _fine: MultiMeshInstance3D
var _edge := MultiMeshInstance3D.new()
var _fine_from := FINE_FROM
static var _ends := {}


## `edge` paints the line round a model and `box_edge` that round a box (TrainsOnMap._draw_edges).
func _init(about: Dictionary, edge: Material, box_edge: Material) -> void:
	if about.get("chimney") != null:
		chimney = Vector2(about.chimney[0], about.chimney[1])
	var model := _model(about)
	var body: Mesh
	var fine: Mesh
	if model.is_empty():
		body = _box(about)
		fine = _name(about)
		_fine_from = LETTERS_FROM
	else:
		body = TrainModels.mesh(model)
		middle = _middle_of(model, body)
		turned_round = model.begins_with("tail_")
		fine = TrainModels.mesh(model, "fine")
	_many(_body, body)
	_edge.multimesh = _body.multimesh
	_edge.custom_aabb = EVERYWHERE
	_edge.position.y = TrainsOnMap.TOP
	_edge.material_override = box_edge if model.is_empty() else edge
	add_child(_edge)
	_edge.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if fine != null:
		_fine = MultiMeshInstance3D.new()
		_many(_fine, fine)
		_fine.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Puts as many of them on the map as there are transforms, twelve numbers each, seen at so many pixels a
## metre.
func stand(places: PackedFloat32Array, dots: float) -> void:
	visible = true
	_body.cast_shadow = (GeometryInstance3D.SHADOW_CASTING_SETTING_ON if dots >= SHADE_FROM
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	if _fine != null:
		_fine.visible = dots >= _fine_from
	_edge.visible = dots < EDGED_TO
	var count := places.size() / 12
	if _body.multimesh.instance_count < count:
		for part in _parts:
			part.multimesh.instance_count = count + 8
	places.resize(_body.multimesh.instance_count * 12)
	for part in _parts:
		if part.visible:
			part.multimesh.visible_instance_count = count
			part.multimesh.buffer = places


func _many(node: MultiMeshInstance3D, mesh: Mesh) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	node.multimesh = many
	node.custom_aabb = EVERYWHERE
	node.position.y = TrainsOnMap.TOP
	_parts.append(node)
	add_child(node)


## The model of a look, or "" where there is none yet. A livery without one wears the engine's own look. The engine at
## a unit's back is the one at its front turned round, which the core sees to.
static func _model(about: Dictionary) -> String:
	if about.part == "car":
		if about.has("look"):
			var place: int = {"first": 1, "last": 2}.get(about.place, 0)
			for look: String in [about.look, about.engine]:
				for name: String in ["unit_%s_%d" % [look, place], "unit_%s_0" % look]:
					if TrainModels.has(name):
						return name
		var name := "car_%s_%d" % [CALLED.get(about.good, about.good.replace(" ", "_")), about.generation]
		if not about.full and TrainModels.has(name + "_empty"):
			name += "_empty"
		return name if TrainModels.has(name) else ""
	var called: String = {"engine": "eng_%s", "tail": "eng_%s", "tender": "tnd_%s", "unit": "unit_%s"}[about.part]
	if about.part == "unit":
		called += "_%d" % (int(about.index) - 1)
	for look: String in [about.look, about.engine]:
		if about.part == "tail" and TrainModels.has("tail_" + look):
			return "tail_" + look
		if TrainModels.has(called % look):
			return called % look
	return ""


static func _middle_of(model: String, body: Mesh) -> float:
	if _ends.is_empty():
		_ends = JSON.parse_string(FileAccess.get_file_as_string(ENDS))
	if _ends.has(model):
		return (_ends[model][0] + _ends[model][1]) / 2.0
	return body.get_aabb().get_center().x


## A box, each of its vertices carrying which way out of the box its corner is.
static func _box(about: Dictionary) -> Mesh:
	var shell := BoxMesh.new()
	shell.size = Vector3(about.length, HIGH[about.part] - FROM, WIDE)
	var arrays := shell.get_mesh_arrays()
	var corners: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var out := PackedFloat32Array()
	for k in corners.size():
		out.append_array([signf(corners[k].x), signf(corners[k].y), signf(corners[k].z)])
		corners[k].y += _half_up(about)
	arrays[Mesh.ARRAY_VERTEX] = corners
	arrays[Mesh.ARRAY_CUSTOM0] = out
	var paint := StandardMaterial3D.new()
	paint.albedo_color = RIDERS.get(about.get("good", ""), COLOURS[about.part])
	paint.roughness = 0.85
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	made.surface_set_material(0, paint)
	return made


## What a box stands for, written on both its sides.
static func _name(about: Dictionary) -> Mesh:
	var picture := _written(about.good.replace("_", " ").capitalize() if about.part == "car" else about.title)
	picture.generate_mipmaps()
	var ink := StandardMaterial3D.new()
	ink.albedo_color = LETTERS
	ink.albedo_texture = ImageTexture.create_from_image(picture)
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var size := Vector2(picture.get_size())
	var words := QuadMesh.new()
	words.size = size * minf((about.length - 0.6) / size.x, (HIGH[about.part] - FROM) * 0.6 / size.y)
	var made := ArrayMesh.new()
	for side: float in [0.0, PI]:
		var turned := Basis(Vector3.UP, side)
		_add(made, words, Transform3D(turned, Vector3(0.0, _half_up(about), 0.0) + turned * Vector3(0.0, 0.0, WIDE / 2.0 + PROUD)), ink)
	return made


## Words in the game's letters as a picture. A TextMesh can't be made of them: their strokes cross.
static func _written(words: String) -> Image:
	var font: FontFile = (Letters.bold() as FontVariation).base_font
	var face: RID = font.get_rids()[0]
	var server := TextServerManager.get_primary_interface()
	var inked := Vector2i(INKED, 0)
	var glyphs := Array(words.to_utf32_buffer().to_int32_array()).map(func(letter: int) -> int:
		return server.font_get_glyph_index(face, INKED, letter, 0))
	for glyph: int in glyphs:
		server.font_render_glyph(face, inked, glyph)
	var sheets := range(server.font_get_texture_count(face, inked)).map(func(number: int) -> Image:
		return server.font_get_texture_image(face, inked, number))
	var picture := Image.create_empty(INKED * (words.length() + 1), 2 * INKED, false, sheets[0].get_format())
	var across := INKED / 2.0
	for glyph: int in glyphs:
		var at := Vector2(across, INKED) + server.font_get_glyph_offset(face, inked, glyph)
		picture.blit_rect(sheets[maxi(server.font_get_glyph_texture_idx(face, inked, glyph), 0)], Rect2i(server.font_get_glyph_uv_rect(face, inked, glyph)), Vector2i(at.round()))
		across += server.font_get_glyph_advance(face, INKED, glyph).x
	return picture.get_region(picture.get_used_rect().grow(2))


static func _half_up(about: Dictionary) -> float:
	return (HIGH[about.part] + FROM) / 2.0


static func _add(made: ArrayMesh, mesh: Mesh, where: Transform3D, paint: Material) -> void:
	var tool := SurfaceTool.new()
	tool.append_from(mesh, 0, where)
	tool.set_material(paint)
	tool.commit(made)
