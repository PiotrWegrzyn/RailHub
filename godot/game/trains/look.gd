class_name TrainLook
extends Node3D
## One look of an engine, a tender or a car, with all of the trains on the map that wear it standing where
## the core puts them.

const EVERYWHERE := AABB(Vector3(-1e5, -100.0, -1e5), Vector3(4e5, 400.0, 4e5))
## A plain box in place of a model that is still to be made: how wide, how high over the rails and from
## where, in metres, and its colours.
const WIDE := 2.6
const FROM := 0.55
const HIGH := {"engine": 3.4, "tender": 2.6, "car": 2.9, "unit": 3.6, "tail": 3.6}
const COLOURS := {
	"engine": Color(0.13, 0.22, 0.17), "tender": Color(0.13, 0.22, 0.17), "unit": Color(0.42, 0.16, 0.12),
	"tail": Color(0.42, 0.16, 0.12), "car": Color(0.33, 0.24, 0.17),
}
const RIDERS := {"passengers": Color(0.42, 0.21, 0.11), "mail": Color(0.40, 0.12, 0.10), "dining": Color(0.36, 0.15, 0.16)}
const LETTERS := Color(0.93, 0.88, 0.76)

## How far ahead of its origin the model has its middle, and where its chimney's mouth is from there:
## along and up from the rails, or null.
var middle := 0.0
var chimney: Variant = null
var _bodies: Array[MultiMesh] = []
var _body := MultiMeshInstance3D.new()
var _fine: MultiMeshInstance3D


func _init(about: Dictionary) -> void:
	if about.get("chimney") != null:
		chimney = Vector2(about.chimney[0], about.chimney[1])
	var model := _model(about)
	var body: Mesh = TrainModels.mesh(model) if not model.is_empty() else _box(about)
	var box := body.get_aabb()
	middle = box.get_center().x if not model.is_empty() else 0.0
	_many(_body, body)
	var fine := TrainModels.mesh(model, "fine") if not model.is_empty() else null
	if fine != null:
		_fine = MultiMeshInstance3D.new()
		_many(_fine, fine)
		_fine.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Puts as many of them on the map as there are transforms, twelve numbers each.
func stand(places: PackedFloat32Array, close: bool, shade: bool) -> void:
	visible = true
	_body.cast_shadow = (GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shade
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	if _fine != null:
		_fine.visible = close
	var count := places.size() / 12
	for one in _bodies:
		if one.instance_count < count:
			one.instance_count = count + 8
	places.resize(_bodies[0].instance_count * 12)
	for one in _bodies:
		one.visible_instance_count = count
		one.buffer = places


func _many(node: MultiMeshInstance3D, mesh: Mesh) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	node.multimesh = many
	node.custom_aabb = EVERYWHERE
	node.position.y = TrainsOnMap.TOP
	_bodies.append(many)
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
			name = "car_%s_%d" % [about.good, about.generation]
			if not about.full and TrainModels.has(name + "_empty"):
				name += "_empty"
	return name if TrainModels.has(name) else ""


static func _box(about: Dictionary) -> Mesh:
	var long: float = about.length
	var high: float = HIGH[about.part]
	var text: String = about.good if about.part == "car" else about.title
	var shell := BoxMesh.new()
	shell.size = Vector3(long, high - FROM, WIDE)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = RIDERS.get(about.get("good", ""), COLOURS[about.part])
	paint.roughness = 0.85
	var letters := TextMesh.new()
	letters.text = text.replace("_", " ").capitalize() if about.part == "car" else text
	letters.font_size = 64
	letters.pixel_size = 0.012
	letters.depth = 0.02
	var ink := StandardMaterial3D.new()
	ink.albedo_color = LETTERS
	var made := ArrayMesh.new()
	var up := (high + FROM) / 2.0
	_add(made, shell, Transform3D(Basis.IDENTITY, Vector3(0.0, up, 0.0)), paint)
	var size := letters.get_aabb().size
	var fits := minf((long - 0.6) / size.x, (high - FROM) * 0.6 / size.y)
	for side: float in [0.0, PI]:
		var turned := Basis(Vector3.UP, side)
		_add(made, letters, Transform3D(turned * Basis.from_scale(Vector3(fits, fits, 1.0)),
				Vector3(0.0, up, 0.0) + turned * Vector3(0.0, 0.0, WIDE / 2.0)), ink)
	return made


static func _add(made: ArrayMesh, mesh: Mesh, where: Transform3D, paint: Material) -> void:
	var tool := SurfaceTool.new()
	tool.append_from(mesh, 0, where)
	tool.set_material(paint)
	tool.commit(made)
