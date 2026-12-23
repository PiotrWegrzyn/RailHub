class_name MapTints
extends Node3D
## Washes over many cells at once, each layer by its name: how far stations reach, and the lenses.

const TINT: Shader = preload("res://game/map/tint.gdshader")

var land: MapLand
## How many pixels there are to each point of the screen.
var density := 1.0:
	set(to):
		density = to
		for name_: String in _layers:
			_layers[name_].paint.set_shader_parameter("density", to)
var _layers := {}
var _cells: MultiMesh
var _mates: ImageTexture
var _laid_for := 0


func clear(name_: String) -> void:
	if _layers.has(name_):
		_layers[name_].node.visible = false


## Washes the cells of each colour in it: {Color: [cell]}.
func wash(name_: String, colours: Dictionary) -> void:
	prepare()
	var layer: Dictionary = _layers.get_or_add(name_, {})
	if layer.is_empty():
		var paint := ShaderMaterial.new()
		paint.shader = TINT
		paint.render_priority = 6 + _layers.size()
		paint.set_shader_parameter("density", density)
		var node := MultiMeshInstance3D.new()
		node.multimesh = _cells
		node.material_override = paint
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.custom_aabb = AABB(Vector3(-1e5, -10, -1e5), Vector3(2e5, 20, 2e5))
		add_child(node)
		layer.merge({"paint": paint, "node": node, "image": null})
	var image := Image.create_empty(land.cols, land.rows, false, Image.FORMAT_RGBA8)
	for colour: Color in colours:
		for cell: Vector2i in colours[colour]:
			image.set_pixelv(cell, colour)
	if layer.image == null or layer.image.get_size() != Vector2(image.get_size()):
		layer.image = ImageTexture.create_from_image(image)
		layer.paint.set_shader_parameter("tints", layer.image)
	else:
		layer.image.update(image)
	layer.paint.set_shader_parameter("mates", _mates)
	layer.paint.set_shader_parameter("cols", land.cols)
	layer.paint.set_shader_parameter("sides", land.sides)
	layer.node.multimesh = _cells
	layer.node.visible = true


## Lays one instance for every cell, again only for another land.
func prepare() -> void:
	if _laid_for == land.many:
		return
	_laid_for = land.many
	var verts := PackedVector3Array()
	var outs := PackedVector2Array()
	var firsts := PackedVector2Array()
	for k in land.sides:
		for corner: int in [-1, k, (k + 1) % land.sides]:
			var at := Vector2.ZERO if corner < 0 else land.corners[corner]
			verts.append(Vector3(at.x, 0.4, at.y))
			outs.append(Vector2(0.0 if corner < 0 else 1.0, corner))
			firsts.append(Vector2(k, 0))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = outs
	arrays[Mesh.ARRAY_TEX_UV2] = firsts
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_cells = MultiMesh.new()
	_cells.transform_format = MultiMesh.TRANSFORM_3D
	_cells.mesh = mesh
	_cells.instance_count = land.many
	var places := PackedFloat32Array()
	places.resize(12 * land.many)
	for i in land.many:
		places[12 * i] = 1.0
		places[12 * i + 3] = land.centres[i].x
		places[12 * i + 5] = 1.0
		places[12 * i + 10] = 1.0
		places[12 * i + 11] = land.centres[i].y
	_cells.buffer = places
	# a cell's own line of the picture is as long as the map is wide, so its mates go one under the other
	var deep := land.sides * 3
	var sorted := PackedFloat32Array()
	sorted.resize(land.many * deep)
	for i in land.many:
		@warning_ignore("integer_division")
		var line := (i / land.cols) * deep
		var col := i % land.cols
		for k in deep:
			sorted[(line + k) * land.cols + col] = land.mates[i * deep + k]
	_mates = ImageTexture.create_from_image(Image.create_from_data(land.cols, land.rows * deep, false, Image.FORMAT_RF, sorted.to_byte_array()))
