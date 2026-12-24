class_name MapLenses
extends Node3D
## What the map is shown by, one lens at a time: "satisfaction" (held Shift shows it too), "towns",
## "goods", "growth", "wires", or "" for none.

const Answers := preload("res://game/windows/answers.gd")
const WIRE: Shader = preload("res://game/map/wire.gdshader")
const DIM: Shader = preload("res://game/map/dim.gdshader")
const SIGN: Shader = preload("res://game/map/sign.gdshader")
const DIMMED := Color(0.05, 0.06, 0.1, 0.55)
## Cells by how satisfied their buildings are, and the edge of those where some of them get nothing.
const MOODS := {"thriving": Color(0.2, 0.85, 0.25, 0.5), "content": Color(0.95, 0.88, 0.15, 0.5), "short": Color(1.0, 0.5, 0.1, 0.5), "unsatisfied": Color(0.9, 0.12, 0.1, 0.5)}
const STARVING := Color(0.42, 0.02, 0.02, 0.1)
## Every town in a colour of its own, a golden angle from the one before.
const GOLDEN := 0.381966
## Who makes a good and who wants it, the clearer the more, down from the most on the map in one cell to a
## hundredth of it.
const MAKERS := Color(0.72, 0.36, 0.95)
const BUYERS := Color(0.95, 0.18, 0.16)
const LEAST := 0.15
const MOST := 0.75
const SPAN := 100.0
## The chance of a kind of building coming up in a year, from a LIKELY_SPAN-th of the likeliest cell's to that, and
## land that suits it but where it can't come up now.
const LIKELY: Array[Color] = [Color(0.2, 0.3, 0.75, 0.55), Color(0.1, 0.65, 0.75, 0.55), Color(0.35, 0.85, 0.3, 0.6), Color(0.97, 0.85, 0.2, 0.65), Color(1.0, 0.4, 0.12, 0.7)]
const LIKELY_SPAN := 1000.0
const LIKELY_STEPS := 64
const LACKING := Color(0.55, 0.55, 0.55, 0.45)

var land: MapLand
var tints: MapTints
var lots: MapLots
## How many pixels there are to each point of the screen.
var density := 1.0:
	set(to):
		density = to
		_wire.set_shader_parameter("density", to)
		_sign.set_shader_parameter("density", to)

var _wanted := ""
var _picked := ""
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


## Looks through a lens; the goods one at the good `picked`, where some is left over and short of or, without
## `gaps`, all that is made and wanted, and the growth one at a kind of building.
func look(lens: String, picked := "", gaps := true) -> void:
	_wanted = lens
	_picked = picked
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
		"satisfaction", "goods", "growth": seen = {"built": now.built, "months": now.months}
	if lens == _shown and seen == _seen:
		return
	_shown = lens
	_seen = seen
	_show_wires(lens == "wires")
	var asked: Variant = null
	match lens:
		"satisfaction", "towns": asked = Core.ask(lens)
		"goods" when _picked != "": asked = Core.ask("good_map", {"good": _picked})
		"growth" when _picked != "": asked = Answers.counted("growth_lens", {"kind": _picked})
	if asked == null:
		tints.clear("lens")
		return
	match lens:
		"satisfaction": show_moods(asked)
		"towns": show_towns(asked)
		"goods": show_good(asked)
		"growth": show_growth(asked)


func show_moods(told: Array) -> void:
	var colours := {}
	var starving := []
	for one: Dictionary in told:
		colours.get_or_add(MOODS[one.mood], []).append(one.cell)
		if one.starving:
			starving.append(one.cell)
	tints.wash("lens", colours, starving, STARVING)


func show_towns(told: Array) -> void:
	var colours := {}
	for town: Dictionary in told:
		colours[Color.from_hsv(fposmod(town.town * GOLDEN, 1.0), 0.75, 0.95, 0.5)] = town.cells
	tints.wash("lens", colours)


func show_good(told: Dictionary) -> void:
	var makers: Array = told.left if _gaps else told.made
	var buyers: Array = told.short if _gaps else told.wanted
	var tops := [told.tops.left if _gaps else told.tops.made, told.tops.short if _gaps else told.tops.wanted]
	var colours := {}
	for i: int in told.cells.size():
		if makers[i] <= 0.0 and buyers[i] <= 0.0:
			continue
		var made := _place(makers[i], tops[0])
		var wanted := _place(buyers[i], tops[1])
		colours.get_or_add(Color(MAKERS if made >= wanted else BUYERS, lerpf(LEAST, MOST, maxf(made, wanted))), []).append(told.cells[i])
	tints.wash("lens", colours)


func show_growth(told: Dictionary) -> void:
	var colours := {LACKING: told.missing}
	for i: int in told.cells.size():
		var place := roundf(_place(told.chances[i], told.top, LIKELY_SPAN) * (LIKELY_STEPS - 1)) / (LIKELY_STEPS - 1)
		colours.get_or_add(likely_colour(place), []).append(told.cells[i])
	tints.wash("lens", colours)


## The colour so far of the way from the least likely (0) to the likeliest (1).
static func likely_colour(at: float) -> Color:
	at *= LIKELY.size() - 1
	var low := mini(int(at), LIKELY.size() - 2)
	return LIKELY[low].lerp(LIKELY[low + 1], at - low)


static func _place(amount: float, most: float, span := SPAN) -> float:
	return clampf(log(maxf(amount, 1e-300) / most) / log(span) + 1.0, 0.0, 1.0) if most > 0.0 else 0.0


func _show_wires(on: bool) -> void:
	for one: Node3D in [_dim, _ways, _signs]:
		one.visible = on
	# the marks of the land for sale lie over the picture, so they are dimmed on their own
	lots.modulate = Color.WHITE.lerp(Color(DIMMED, 1.0), DIMMED.a) if on else Color.WHITE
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
