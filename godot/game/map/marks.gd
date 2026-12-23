class_name MapMarks
extends Node3D
## Marks over the map: washes over cells with a line round them, outlines of single cells, and lines
## between places. Each goes by a name; marking a name anew takes its old mark away.

const MARK: Shader = preload("res://game/map/mark.gdshader")

var land: MapLand
## How many pixels there are to each point of the screen.
var density := 1.0:
	set(to):
		density = to
		_paint.set_shader_parameter("density", to)
var _paint := ShaderMaterial.new()
var _shown := {}


func _init() -> void:
	_paint.shader = MARK
	_paint.render_priority = 10


func clear(name_: String) -> void:
	if _shown.has(name_):
		_shown[name_].queue_free()
		_shown.erase(name_)


## Washes cells in a colour, `wash` as strong, with a line round all of them together.
func cells(name_: String, all: Array, colour: Color, wash := 0.16, line := 1.6) -> void:
	clear(name_)
	var inside := {}
	for cell: Vector2i in all:
		inside[land.index_of(cell)] = true
	var drawn := Drawn.new()
	_mark(drawn, inside, colour, wash, line)
	_show(name_, drawn)


func _mark(drawn: Drawn, inside: Dictionary, colour: Color, wash: float, line: float) -> void:
	var faint := Color(colour, wash)
	for i: int in inside:
		var here := land.centres[i]
		if wash > 0.0:
			var first := drawn.verts.size()
			for corner in land.corners:
				drawn.add(here + corner, Vector3.ZERO, Vector2.ZERO, faint)
			for k in range(1, land.sides - 1):
				drawn.index.append_array([first, first + k, first + k + 1])
		for k in land.sides:
			if not _shared(i, k, inside):
				drawn.line(here + land.corners[k], here + land.corners[(k + 1) % land.sides], line, colour)


## Draws a line round each of many cells, even where two lie side by side.
func each(name_: String, all: Array, colour: Color, line := 1.6) -> void:
	clear(name_)
	if all.is_empty():
		return
	var drawn := Drawn.new()
	for k in land.sides:
		drawn.line(land.corners[k], land.corners[(k + 1) % land.sides], line, colour)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = drawn.mesh()
	many.instance_count = all.size()
	for i in all.size():
		var at := land.centres[land.index_of(all[i])]
		many.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(at.x, 0, at.y)))
	var one := MultiMeshInstance3D.new()
	one.multimesh = many
	_put(name_, one)


## Lines from place to place, in metres, `wide` pixels to each side.
func ways(name_: String, all: Array, colour: Color, wide := 2.0) -> void:
	clear(name_)
	var drawn := Drawn.new()
	for way: PackedVector2Array in all:
		for k in way.size() - 1:
			drawn.line(way[k], way[k + 1], wide, colour)
	_show(name_, drawn)


## Whether another marked cell lies across the edge after corner `k` of a cell.
func _shared(i: int, k: int, inside: Dictionary) -> bool:
	var next := (k + 1) % land.sides
	for m in 3:
		var other := land.mates[(i * land.sides + k) * 3 + m]
		if other < 0 or not inside.has(other):
			continue
		for n in 3:
			if land.mates[(i * land.sides + next) * 3 + n] == other:
				return true
	return false


func _show(name_: String, drawn: Drawn) -> void:
	if drawn.verts.is_empty():
		return
	var one := MeshInstance3D.new()
	one.mesh = drawn.mesh()
	_put(name_, one)


func _put(name_: String, one: GeometryInstance3D) -> void:
	one.material_override = _paint
	one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(one)
	_shown[name_] = one


class Drawn:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()

	func add(at: Vector2, way: Vector3, uv: Vector2, colour: Color) -> void:
		verts.append(Vector3(at.x, 0.5, at.y))
		normals.append(way)
		uvs.append(uv)
		colours.append(colour)

	func line(from: Vector2, to: Vector2, wide: float, colour: Color) -> void:
		var aside := (to - from).normalized().orthogonal()
		var first := verts.size()
		for end: Vector2 in [from, to]:
			for side: float in [-1.0, 1.0]:
				add(end, Vector3(aside.x, 0, aside.y) * side, Vector2(side, wide), colour)
		index.append_array([first, first + 1, first + 2, first + 1, first + 3, first + 2])

	func mesh() -> ArrayMesh:
		return MapLand._mesh(verts, normals, uvs, index, colours)
