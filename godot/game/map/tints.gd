class_name MapTints
extends Node2D
## Washes over many cells at once, each layer by its name: how far stations reach, and the lenses.

const TINT: Shader = preload("res://game/map/tint.gdshader")

var land: MapLand
## How many points of the window up a metre of height shows.
var rise := 1.0:
	set(to):
		rise = to
		for layer: Dictionary in _layers.values():
			layer.paint.set_shader_parameter("rise", to)
var _layers := {}
var _cells: MultiMesh
var _beside: ImageTexture
var _laid_for := 0


func clear(name_: String) -> void:
	if _layers.has(name_):
		_layers[name_].node.visible = false


## Washes the cells of each colour in it, {Color: [cell]}, and draws a line of its own colour round every
## one of those `edged`, spreading as far into them as it is dense.
func wash(name_: String, colours: Dictionary, edged := [], edge := Color.TRANSPARENT) -> void:
	prepare()
	var layer: Dictionary = _layers.get_or_add(name_, {})
	if layer.is_empty():
		var paint := ShaderMaterial.new()
		paint.shader = TINT
		var node := MultiMeshInstance2D.new()
		node.material = paint
		add_child(node)
		layer.merge({"paint": paint, "node": node, "image": null})
	var image := Image.create_empty(land.cols, 2 * land.rows, false, Image.FORMAT_RGBA8)
	for colour: Color in colours:
		for cell: Vector2i in colours[colour]:
			image.set_pixelv(cell - land.first, colour)
	for cell: Vector2i in edged:
		image.set_pixelv(cell - land.first + Vector2i(0, land.rows), edge)
	if layer.image == null or layer.image.get_size() != Vector2(image.get_size()):
		layer.image = ImageTexture.create_from_image(image)
		layer.paint.set_shader_parameter("tints", layer.image)
	else:
		layer.image.update(image)
	for told: Array in [["ups", land.ups], ["rise", rise], ["beside", _beside], ["cols", land.cols], ["rows", land.rows], ["sides", land.sides], ["corners", land.corners], ["cell", Core.METRES]]:
		layer.paint.set_shader_parameter(told[0], told[1])
	layer.node.multimesh = _cells
	layer.node.visible = true


## Lays one instance for every cell, again only for another land.
func prepare() -> void:
	if _laid_for == land.many:
		return
	_laid_for = land.many
	var verts := PackedVector3Array()
	var index := PackedInt32Array()
	for k in land.sides:
		verts.append(Vector3(land.corners[k].x, land.corners[k].y, 0.0))
		index.append_array([k, (k + 1) % land.sides, land.sides])
	verts.append(Vector3.ZERO)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_cells = MultiMesh.new()
	_cells.transform_format = MultiMesh.TRANSFORM_2D
	_cells.mesh = mesh
	_cells.instance_count = land.many
	var places := PackedFloat32Array()
	places.resize(8 * land.many)
	for i in land.many:
		places[8 * i] = 1.0
		places[8 * i + 3] = land.centres[i].x
		places[8 * i + 5] = 1.0
		places[8 * i + 7] = land.centres[i].y
	_cells.buffer = places
	# a row of the picture is as long as the map is wide, so the edges of a row of cells go one under the other
	var sorted := PackedFloat32Array()
	sorted.resize(land.beside.size())
	for i in land.many:
		@warning_ignore("integer_division")
		var line := (i / land.cols) * land.sides
		for k in land.sides:
			sorted[(line + k) * land.cols + i % land.cols] = land.beside[i * land.sides + k]
	_beside = ImageTexture.create_from_image(Image.create_from_data(land.cols, land.rows * land.sides, false, Image.FORMAT_RF, sorted.to_byte_array()))
