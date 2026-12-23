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
## How many points of the window up a metre of height shows.
var rise := 1.0:
	set(to):
		rise = to
		_paint.set_shader_parameter("rise", to)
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
			for k in land.sides:
				drawn.add(here + land.corners[k], land.up_at(i, k), Vector2.ZERO, Vector2.ZERO, faint)
				drawn.index.append_array([first + k, first + (k + 1) % land.sides, first + land.sides])
			drawn.add(here, land.up_at(i, land.sides), Vector2.ZERO, Vector2.ZERO, faint)
		for k in land.sides:
			if not inside.has(land.beside[i * land.sides + k]):
				drawn.edge(land, i, k, line, colour)


## Draws a line round each of many cells, even where two lie side by side.
func each(name_: String, all: Array, colour: Color, line := 1.6) -> void:
	clear(name_)
	if all.is_empty():
		return
	var one := Drawn.new()
	for k in land.sides:
		one.line(land.corners[k], land.corners[(k + 1) % land.sides], 0.0, 0.0, line, colour)
	# in the mountains every cell has corners of its own height
	var steep := Drawn.new()
	var flat := PackedInt32Array()
	for cell: Vector2i in all:
		var i := land.index_of(cell)
		if land.relief[i] != MapLand.MOUNTAINS:
			flat.append(i)
			continue
		for k in land.sides:
			steep.edge(land, i, k, line, colour)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_2D
	many.mesh = one.mesh()
	many.instance_count = flat.size()
	for n in flat.size():
		many.set_instance_transform_2d(n, Transform2D(0.0, land.centres[flat[n]]))
	var shown := MultiMeshInstance2D.new()
	shown.multimesh = many
	_put(name_, shown)
	if not steep.verts.is_empty():
		var beside := MeshInstance2D.new()
		beside.mesh = steep.mesh()
		beside.material = _paint
		shown.add_child(beside)


## Lines from place to place, `wide` pixels to each side.
func ways(name_: String, all: Array, colour: Color, wide := 2.0) -> void:
	clear(name_)
	var drawn := Drawn.new()
	for way: PackedVector3Array in all:
		for k in way.size() - 1:
			var a := way[k]
			var b := way[k + 1]
			drawn.line(Vector2(a.x, a.z), Vector2(b.x, b.z), a.y, b.y, wide, colour)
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

	func add(at: Vector2, up: float, way: Vector2, uv: Vector2, colour: Color, climbs := 0.0) -> void:
		verts.append(Vector3(at.x, at.y, 0.0))
		ways.append_array([way.x, way.y, climbs, up])
		uvs.append(uv)
		colours.append(colour)

	## One edge of a cell, from its corner `k` to the next.
	func edge(land: MapLand, i: int, k: int, wide: float, colour: Color) -> void:
		var n := (k + 1) % land.sides
		line(land.centres[i] + land.corners[k], land.centres[i] + land.corners[n], land.up_at(i, k), land.up_at(i, n), wide, colour)

	func line(from: Vector2, to: Vector2, from_up: float, to_up: float, wide: float, colour: Color) -> void:
		var first := verts.size()
		for end: Array in [[from, from_up], [to, to_up]]:
			for side: float in [-1.0, 1.0]:
				add(end[0], end[1], to - from, Vector2(side, wide), colour, to_up - from_up)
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
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		return made
