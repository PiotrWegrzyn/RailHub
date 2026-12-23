class_name SignalsOnMap
extends Node3D
## The semaphores beside the blocks: an arm rises and its lamp turns from red to green once the way past
## it is clear. On the guideways of maglevs they are colour lights on slim posts.

const Trial := preload("res://signals.gd")
const LIGHT_AT := 3.4
## From how many pixels a metre masts show, and their small parts.
const MASTS_FROM := 0.5
const FINE_FROM := 9.0
const ASKS := 0.1

var _version := -1
var _masts: Array[Transform3D] = []
var _guided := PackedInt32Array()
var _clear := PackedInt32Array()
var _risen := PackedFloat32Array()
var _arms: Array[MultiMesh] = []
var _lamps: Array[MultiMesh] = []
var _fine: Array[Node3D] = []
var _asked := 0.0


func look(dots: float) -> void:
	visible = dots >= MASTS_FROM
	for node in _fine:
		node.visible = dots >= FINE_FROM


func _process(delta: float) -> void:
	var version: int = Core.ask("versions").railway
	if version != _version:
		_version = version
		_put_up()
	if not visible or _masts.is_empty():
		return
	_asked += delta
	if _asked >= ASKS:
		_asked = 0.0
		_clear = Core.ask("signals_clear")
	for k in _masts.size():
		if _risen[k] != _clear[k]:
			_risen[k] = move_toward(_risen[k], _clear[k], delta / Trial.TAKES)
			_show(k)


func _put_up() -> void:
	for node in get_children():
		remove_child(node)
		node.queue_free()
	_masts.clear()
	_arms.clear()
	_lamps.clear()
	_fine.clear()
	var told: Dictionary = Core.ask("signals")
	_guided = told.guided
	var at: PackedFloat32Array = told.masts
	for k in _guided.size():
		var i := 5 * k
		var x := Vector3(at[i + 3], 0.0, at[i + 4])
		_masts.append(Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), Vector3(at[i], at[i + 2], at[i + 1])))
	_clear = Core.ask("signals_clear")
	_risen = PackedFloat32Array(Array(_clear))
	if _masts.is_empty():
		return
	for part: String in ["body", "fine"]:
		_many(TrainModels.mesh("semaphore", part), part == "fine", 0)
		var arm := TrainModels.mesh("semaphore_arm", part)
		if arm != null:
			_arms.append(_many(arm, part == "fine", 0))
	var post := CylinderMesh.new()
	post.top_radius = 0.09
	post.bottom_radius = 0.12
	post.height = LIGHT_AT
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.45, 0.47, 0.48)
	post.material = steel
	_many(post, false, 1, Vector3.UP * LIGHT_AT / 2.0)
	for glow: bool in [false, true]:
		_lamps.append(_many(_lamp(glow), false, -1))
		(get_child(-1) as MultiMeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for k in _masts.size():
		_show(k)


func _lamp(glow: bool) -> Mesh:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 2.0 * (Trial.GLOW if glow else Trial.GLASS)
	quad.orientation = PlaneMesh.FACE_X
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/lamp.gdshader")
	mat.set_shader_parameter("glow", glow)
	quad.material = mat
	return quad


## One of a mesh at every mast on rails (0), on guideways (1) or at all of them (-1); out of the way
## elsewhere.
func _many(mesh: Mesh, fine: bool, on: int, up := Vector3.ZERO) -> MultiMesh:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = on < 0
	many.mesh = mesh
	many.instance_count = _masts.size()
	for k in _masts.size():
		var here := _masts[k] * Transform3D(Basis.IDENTITY, up)
		if on < 0:
			here = _masts[k] * Transform3D(Basis.IDENTITY, Vector3.UP * LIGHT_AT if _guided[k] == 1
					else Vector3.UP * Trial.ARM_AT + Trial.LAMP)
		many.set_instance_transform(k, here if on < 0 or _guided[k] == on else Transform3D(Basis.from_scale(Vector3.ZERO), here.origin))
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	if fine:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_fine.append(node)
	add_child(node)
	return many


func _show(k: int) -> void:
	var up := smoothstep(0.0, 1.0, _risen[k])
	if _guided[k] == 0:
		var turned := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-Trial.RISES * up)), Vector3.UP * Trial.ARM_AT)
		for many in _arms:
			many.set_instance_transform(k, _masts[k] * turned)
	for many in _lamps:
		many.set_instance_color(k, Color(clampf(1.0 - up * 2.5, 0.0, 1.0), clampf(up * 2.5 - 1.5, 0.0, 1.0), 0.0))
