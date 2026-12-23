class_name SignalsOnMap
extends Node3D
## The semaphores beside the blocks: an arm rises and its lamp turns from red to green once the way past
## it is clear. On the guideways of maglevs they are colour lights on slim posts. What stands on a bridge
## or a guideway does so on a bracket off its side.

const Trial := preload("res://signals.gd")
## A post of colour lights: how high the middle of its board is, how far before the post, how far over that
## middle the red lamp is and the green one under it, and how big they are; how wide and high the board is.
const BOARD_AT := 6.0
const BOARD_BEFORE := 0.29
const LAMP_OFF := 0.62
const LAMP_WIDE := 0.36
const BOARD := Vector2(1.3, 2.6)
## A bracket: a platform out from the side it hangs on past the signal, and how deep its struts reach.
const BRACKET := Vector2(1.0, 0.7)
const STRUTS := 1.12
const STEEL := Color(0.45, 0.47, 0.48)
## From how many pixels a metre masts show.
const MASTS_FROM := 0.5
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
		node.visible = dots >= TrainLook.FINE_FROM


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
	var on_rails := func(k: int) -> bool: return _guided[k] == 0
	for part: String in ["body", "fine"]:
		_many(TrainModels.mesh("semaphore", part), part == "fine", on_rails)
		var arm := TrainModels.mesh("semaphore_arm", part)
		if arm != null:
			_arms.append(_many(arm, part == "fine", on_rails))
	_many(_post(), false, func(k: int) -> bool: return _guided[k] == 1)
	_many(_bracket(), false, func(k: int) -> bool: return _masts[k].origin.y > 0.1)
	for glow: bool in [false, true]:
		_lamps.append(_many(_lamp(glow), false, func(_k: int) -> bool: return true, true))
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


## One of a mesh at every mast that wants it, by its number; out of sight at the others.
func _many(mesh: Mesh, fine: bool, wanted: Callable, coloured := false) -> MultiMesh:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = coloured
	many.mesh = mesh
	many.instance_count = _masts.size()
	for k in _masts.size():
		many.set_instance_transform(k, _masts[k] if wanted.call(k) else Transform3D(Basis.from_scale(Vector3.ZERO), _masts[k].origin))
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
	var lamp := Vector3.UP * Trial.ARM_AT + Trial.LAMP
	if _guided[k] == 1:
		lamp = Vector3(-BOARD_BEFORE - 0.06, BOARD_AT + (LAMP_OFF if up < 0.5 else -LAMP_OFF), 0.0)
	for many in _lamps:
		many.set_instance_transform(k, _masts[k] * Transform3D(Basis.IDENTITY, lamp))
		many.set_instance_color(k, Color(clampf(1.0 - up * 2.5, 0.0, 1.0), clampf(up * 2.5 - 1.5, 0.0, 1.0), 0.0))


## A post of colour lights, its board towards the trains it stops.
static func _post() -> Mesh:
	var made := ArrayMesh.new()
	var steel := _paint(STEEL)
	for part: Array in [[0.27, 0.0, 0.16], [0.13, 0.16, BOARD_AT + 0.95]]:
		var tube := CylinderMesh.new()
		tube.top_radius = part[0]
		tube.bottom_radius = part[0]
		tube.radial_segments = 12
		tube.rings = 0
		tube.height = part[2] - part[1]
		TrainLook._add(made, tube, Transform3D(Basis.IDENTITY, Vector3.UP * (part[1] + part[2]) / 2.0), steel)
	_block(made, Vector3(0.38, 0.93, 0.47), Vector3(0.0, 0.93, 0.44), steel)
	_block(made, Vector3(0.06, BOARD.y + 0.19, BOARD.x + 0.19), Vector3(0.03 - BOARD_BEFORE, BOARD_AT, 0.0), _paint(Color(0.9, 0.89, 0.86)))
	var black := _paint(Color(0.12, 0.125, 0.14))
	_block(made, Vector3(0.04, BOARD.y, BOARD.x), Vector3(-0.02 - BOARD_BEFORE, BOARD_AT, 0.0), black)
	for side: float in [1.0, -1.0]:
		_block(made, Vector3(0.46, 0.05, 2.4 * LAMP_WIDE), Vector3(-0.25 - BOARD_BEFORE, BOARD_AT + side * LAMP_OFF + LAMP_WIDE + 0.08, 0.0), black)
	return made


static func _bracket() -> Mesh:
	var made := ArrayMesh.new()
	var steel := _paint(STEEL.darkened(0.2))
	var wide := BRACKET.x + BRACKET.y
	_block(made, Vector3(2.0 * BRACKET.y, 0.16, wide), Vector3(0.0, -0.08, BRACKET.y - wide / 2.0), steel)
	var out := Vector3(0.0, -0.16, 0.54)
	var back := Vector3(0.0, -0.16 - STRUTS, -BRACKET.x)
	for side: float in [-0.54, 0.54]:
		var strut := BoxMesh.new()
		strut.size = Vector3(0.14, 0.14, out.distance_to(back))
		TrainLook._add(made, strut, Transform3D(Basis.looking_at(back - out), (out + back) / 2.0 + Vector3(side, 0.0, 0.0)), steel)
	return made


static func _block(made: ArrayMesh, size: Vector3, at: Vector3, paint: Material) -> void:
	var box := BoxMesh.new()
	box.size = size
	TrainLook._add(made, box, Transform3D(Basis.IDENTITY, at), paint)


static func _paint(colour: Color) -> Material:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.7
	return paint
