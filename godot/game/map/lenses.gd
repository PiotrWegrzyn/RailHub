class_name MapLenses
extends Node3D
## What the map is shown by, one lens at a time: "satisfaction" (held Shift shows it too), "towns",
## "goods", "wires", or "" for none.

const WIRE: Shader = preload("res://game/map/wire.gdshader")
const DIM: Shader = preload("res://game/map/dim.gdshader")
const SIGN: Shader = preload("res://game/map/sign.gdshader")
const DIMMED := Color(0.05, 0.06, 0.1, 0.55)
## Every town in a colour of its own, a golden angle from the one before.
const GOLDEN := 0.381966

var land: MapLand
var tints: MapTints
## How many pixels there are to each point of the screen.
var density := 1.0:
	set(to):
		density = to
		_wire.set_shader_parameter("density", to)
		_sign.set_shader_parameter("density", to)

var _wanted := ""
var _good := ""
var _gaps := true
var _shown := ""
var _seen := {}
var _wire := ShaderMaterial.new()
var _sign := ShaderMaterial.new()
var _dim := MeshInstance3D.new()
var _ways := MeshInstance3D.new()
var _signs := MultiMeshInstance3D.new()


func _init() -> void:
	var dark := ShaderMaterial.new()
	dark.shader = DIM
	dark.set_shader_parameter("colour", DIMMED)
	dark.render_priority = 20
	_wire.shader = WIRE
	_wire.render_priority = 21
	_sign.shader = SIGN
	_sign.render_priority = 22
	var square := QuadMesh.new()
	square.size = Vector2(2, 2)
	_dim.mesh = square
	_dim.material_override = dark
	_ways.material_override = _wire
	_signs.multimesh = MultiMesh.new()
	_signs.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_signs.multimesh.mesh = square
	_signs.material_override = _sign
	for one: GeometryInstance3D in [_dim, _ways, _signs]:
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		one.custom_aabb = AABB(Vector3(-1e5, -10, -1e5), Vector3(2e5, 200, 2e5))
		one.visible = false
		add_child(one)


## Looks through a lens; the goods one at a `good`, where some is left over and short of or, without
## `gaps`, all that is made and wanted.
func look(lens: String, good := "", gaps := true) -> void:
	_wanted = lens
	_good = good
	_gaps = gaps
	_seen = {}


func _process(_delta: float) -> void:
	var typing := get_viewport().gui_get_focus_owner() is LineEdit
	var lens := "satisfaction" if Input.is_key_pressed(KEY_SHIFT) and get_window().has_focus() and not typing else _wanted
	var now: Dictionary = Core.ask("versions")
	var seen := {}
	match lens:
		"wires": seen = {"railway": now.railway}
		"towns": seen = {"built": now.built}
		"satisfaction", "goods": seen = {"built": now.built, "months": now.months}
	if lens == _shown and seen == _seen:
		return
	_shown = lens
	_seen = seen
	_show_wires(lens == "wires")
	match lens:
		"towns": _show_towns()
		_: tints.clear("lens")


func _show_towns() -> void:
	if not Core.has("towns"):
		return
	var colours := {}
	for town: Dictionary in Core.ask("towns"):
		colours[Color.from_hsv(fposmod(town.town * GOLDEN, 1.0), 0.75, 0.95, 0.5)] = town.cells
	tints.wash("lens", colours)


func _show_wires(on: bool) -> void:
	for one: Node3D in [_dim, _ways, _signs]:
		one.visible = on
	if not on:
		return
	var told: Dictionary = Core.ask("wires")
	var ribbon := Ribbon.new()
	# under wires last, so that nothing pale lies over them
	for electric: bool in [false, true]:
		for one: Dictionary in told.lines:
			if one.electric == electric:
				ribbon.along(one.line, one.stops, electric)
	_ways.mesh = ribbon.mesh()
	var gaps: Array = told.gaps
	_signs.multimesh.instance_count = gaps.size()
	for i in gaps.size():
		var at: PackedFloat32Array = gaps[i].at
		_signs.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(at[0], at[2], at[1])))


## Lines to be drawn as wide on the screen at any zoom, rounded off where they end.
class Ribbon:
	var verts := PackedVector3Array()
	var ways := PackedFloat32Array()
	var across := PackedVector2Array()
	var wired := PackedVector2Array()
	var index := PackedInt32Array()

	func along(line: PackedFloat32Array, stops: Array, electric: bool) -> void:
		var many := line.size() / 3
		var flag := Vector2(1.0 if electric else 0.0, 0.0)
		var spots := PackedVector3Array()
		for i in many:
			spots.append(Vector3(line[3 * i], line[3 * i + 2] + 0.6, line[3 * i + 1]))
		var first := verts.size()
		for i in many:
			var before := _flat(spots[i] - spots[maxi(i - 1, 0)])
			var after := _flat(spots[mini(i + 1, many - 1)] - spots[i])
			var way := (before + after).normalized()
			var side := Vector3(-way.z, 0, way.x) / maxf(0.5, way.dot(after if i == 0 else before))
			if i == 0 and stops[0]:
				_pair(spots[i], side, -way, 1.0, flag)
			_pair(spots[i], side, Vector3.ZERO, 0.0, flag)
			if i == many - 1 and stops[1]:
				_pair(spots[i], side, way, 1.0, flag)
		for at in range(first, verts.size() - 2, 2):
			index.append_array([at, at + 1, at + 2, at + 1, at + 3, at + 2])

	func _pair(at: Vector3, side: Vector3, on: Vector3, past: float, flag: Vector2) -> void:
		for to: float in [-1.0, 1.0]:
			var way := side * to + on
			verts.append(at)
			ways.append_array([way.x, way.y, way.z])
			across.append(Vector2(to, past))
			wired.append(flag)

	static func _flat(way: Vector3) -> Vector3:
		return Vector3(way.x, 0, way.z).normalized()

	func mesh() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_CUSTOM0] = ways
		arrays[Mesh.ARRAY_TEX_UV] = across
		arrays[Mesh.ARRAY_TEX_UV2] = wired
		arrays[Mesh.ARRAY_INDEX] = index
		var made := ArrayMesh.new()
		if not verts.is_empty():
			made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		return made
