class_name TrainLook
extends Node3D
## One look of an engine, a tender or a car, with all of the trains on the map that wear it standing where
## the core puts them.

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
static var EDGE := _dark()
static var BOX_EDGE := _dark()
const RIDERS := {"passengers": Color(0.42, 0.21, 0.11), "mail": Color(0.40, 0.12, 0.10), "dining": Color(0.36, 0.15, 0.16)}
const LETTERS := Color(0.93, 0.88, 0.76)
## Goods whose models go by another name.
const CALLED := {"iron ore": "iron", "dairy products": "dairy", "luxury goods": "luxuries"}
## From how many pixels a metre small parts, of semaphores too, and the names on boxes show, and trains
## throw a shade. Seen from further off than the first, which is the look trial's, small parts break into dots.
const FINE_FROM := 24.0
const LETTERS_FROM := 5.0
const SHADE_FROM := 1.1
## Up to how many pixels a metre a dark line, a pixel wide, parts trains from the track they would be lost on.
const EDGED_TO := 2.6

## How far ahead of its origin the model has its middle, and where its chimney's mouth is from there:
## along and up from the rails, or null.
var middle := 0.0
var chimney: Variant = null
var _parts: Array[MultiMeshInstance3D] = []
var _body := MultiMeshInstance3D.new()
var _fine: MultiMeshInstance3D
var _edge := MultiMeshInstance3D.new()
var _fine_from := FINE_FROM


func _init(about: Dictionary) -> void:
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
		middle = body.get_aabb().get_center().x
		fine = TrainModels.mesh(model, "fine")
	_many(_body, body)
	_many(_edge, _hull(body.get_aabb()) if model.is_empty() else body)
	_edge.material_override = BOX_EDGE if model.is_empty() else EDGE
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


## Makes the line round trains a pixel wide where a metre is so many.
static func edge(dots: float) -> void:
	EDGE.set_shader_parameter("wide", 1.0 / dots)
	BOX_EDGE.set_shader_parameter("wide", sqrt(3.0) / dots)


func _many(node: MultiMeshInstance3D, mesh: Mesh) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	node.multimesh = many
	node.custom_aabb = EVERYWHERE
	node.position.y = TrainsOnMap.TOP
	_parts.append(node)
	add_child(node)


## The model of a look, or "" where there is none yet.
static func _model(about: Dictionary) -> String:
	var name := ""
	match about.part:
		"engine":
			name = "eng_" + about.look
		"tender":
			name = "tnd_" + about.look
		"car":
			name = "car_%s_%d" % [CALLED.get(about.good, about.good.replace(" ", "_")), about.generation]
			if not about.full and TrainModels.has(name + "_empty"):
				name += "_empty"
	return name if TrainModels.has(name) else ""


static func _box(about: Dictionary) -> Mesh:
	var shell := BoxMesh.new()
	shell.size = Vector3(about.length, HIGH[about.part] - FROM, WIDE)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = RIDERS.get(about.get("good", ""), COLOURS[about.part])
	paint.roughness = 0.85
	var made := ArrayMesh.new()
	_add(made, shell, Transform3D(Basis.IDENTITY, Vector3(0.0, _half_up(about), 0.0)), paint)
	return made


static func _dark() -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://game/trains/edge.gdshader")
	return paint


## What a box stands for, written on both its sides.
static func _name(about: Dictionary) -> Mesh:
	var text: String = about.good if about.part == "car" else about.title
	var letters := TextMesh.new()
	letters.text = text.replace("_", " ").capitalize() if about.part == "car" else text
	letters.font_size = 64
	letters.pixel_size = 0.012
	letters.depth = 0.0
	letters.curve_step = 3.0
	var ink := StandardMaterial3D.new()
	ink.albedo_color = LETTERS
	var made := ArrayMesh.new()
	var size := letters.get_aabb().size
	var fits := minf((about.length - 0.6) / size.x, (HIGH[about.part] - FROM) * 0.6 / size.y)
	for side: float in [0.0, PI]:
		var turned := Basis(Vector3.UP, side)
		_add(made, letters, Transform3D(turned * Basis.from_scale(Vector3(fits, fits, 1.0)),
				Vector3(0.0, _half_up(about), 0.0) + turned * Vector3(0.0, 0.0, WIDE / 2.0 + PROUD)), ink)
	return made


## A box as big as another, its normals out of its corners, so that the line round it has no gaps.
static func _hull(box: AABB) -> Mesh:
	var plain := BoxMesh.new()
	plain.size = box.size
	var arrays := plain.get_mesh_arrays()
	var corners: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var out := PackedVector3Array()
	for k in corners.size():
		out.append(corners[k].sign().normalized())
		corners[k] += box.get_center()
	arrays[Mesh.ARRAY_VERTEX] = corners
	arrays[Mesh.ARRAY_NORMAL] = out
	arrays[Mesh.ARRAY_TANGENT] = null
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made


static func _half_up(about: Dictionary) -> float:
	return (HIGH[about.part] + FROM) / 2.0


static func _add(made: ArrayMesh, mesh: Mesh, where: Transform3D, paint: Material) -> void:
	var tool := SurfaceTool.new()
	tool.append_from(mesh, 0, where)
	tool.set_material(paint)
	tool.commit(made)
