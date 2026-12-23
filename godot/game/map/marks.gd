class_name MapMarks
extends Node2D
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
				drawn.add(here + corner, Vector2.ZERO, Vector2.ZERO, faint)
			for k in range(1, land.sides - 1):
				drawn.index.append_array([first, first + k, first + k + 1])
		for k in land.sides:
			if not inside.has(land.beside[i * land.sides + k]):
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
	many.transform_format = MultiMesh.TRANSFORM_2D
	many.mesh = drawn.mesh()
	many.instance_count = all.size()
	for i in all.size():
		many.set_instance_transform_2d(i, Transform2D(0.0, land.centres[land.index_of(all[i])]))
	var one := MultiMeshInstance2D.new()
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


func _show(name_: String, drawn: Drawn) -> void:
	if drawn.verts.is_empty():
		return
	var one := MeshInstance2D.new()
	one.mesh = drawn.mesh()
	_put(name_, one)


func _put(name_: String, one: Node2D) -> void:
	one.material = _paint
	add_child(one)
	_shown[name_] = one


class Drawn:
	var verts := PackedVector3Array()
	var ways := PackedFloat32Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()

	func add(at: Vector2, way: Vector2, uv: Vector2, colour: Color) -> void:
		verts.append(Vector3(at.x, at.y, 0.0))
		ways.append_array([way.x, way.y])
		uvs.append(uv)
		colours.append(colour)

	func line(from: Vector2, to: Vector2, wide: float, colour: Color) -> void:
		var way := (to - from).normalized()
		var first := verts.size()
		for end: Vector2 in [from, to]:
			for side: float in [-1.0, 1.0]:
				add(end, way, Vector2(side, wide), colour)
		index.append_array([first, first + 1, first + 2, first + 1, first + 3, first + 2])

	func mesh() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_CUSTOM0] = ways
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_COLOR] = colours
		arrays[Mesh.ARRAY_INDEX] = index
		var made := ArrayMesh.new()
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		return made
