class_name MapPictures
extends Node3D
## Models as they look from afar. The map is always seen from the same side, so one picture of each, taken
## when it first comes up, stands for however many there are of it.

const PICTURE: Shader = preload("res://game/map/picture.gdshader")
## Up to how many pixels a metre on the screen pictures stand for models.
const UP_TO := 4.5

var _kinds := {}
var _in_cell := {}
var _untaken: Array[Array] = []
var _taking := false
var _stale := {}
var _view := MapLook.view_basis()


## A picture of a model standing in a cell.
func add(cell: Variant, body: Mesh, where: Transform3D) -> void:
	var key := [body, where.basis]
	if not _kinds.has(key):
		_kinds[key] = {"places": {}, "shown": null}
		_untaken.append(key)
	_kinds[key].places.get_or_add(cell, []).append(where.origin)
	_in_cell.get_or_add(cell, {})[key] = true
	_stale[key] = true


func done() -> bool:
	return _untaken.is_empty() and not _taking


func clear(cell: Variant) -> void:
	for key: Array in _in_cell.get(cell, {}):
		_kinds[key].places.erase(cell)
		_stale[key] = true
	_in_cell.erase(cell)


func _process(_delta: float) -> void:
	if not _taking and not _untaken.is_empty():
		take()
	for key: Array in _stale.keys():
		if _kinds[key].shown == null:
			continue
		_stale.erase(key)
		var buffer := PackedFloat32Array()
		for cell: Variant in _kinds[key].places:
			for at: Vector3 in _kinds[key].places[cell]:
				buffer.append_array([1.0, 0.0, 0.0, at.x, 0.0, 1.0, 0.0, at.y, 0.0, 0.0, 1.0, at.z])
		var many: MultiMesh = _kinds[key].shown.multimesh
		@warning_ignore("integer_division")
		many.instance_count = buffer.size() / 12
		if not buffer.is_empty():
			many.buffer = buffer


## Takes the pictures still missing, all on one sheet, standing side by side on one piece of ground.
func take() -> void:
	_taking = true
	var keys := _untaken
	_untaken = []
	var taken: MapStudio.Taken = await MapStudio.photograph(self, keys)
	_untaken.append_array(taken.left)
	var paint := ShaderMaterial.new()
	paint.shader = PICTURE
	paint.set_shader_parameter("sheet", taken.sheet)
	paint.set_shader_parameter("light", 1.0 / MapStudio.EXPOSED)
	for key: Array in taken.spots:
		var one := MultiMeshInstance3D.new()
		one.multimesh = MultiMesh.new()
		one.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		one.multimesh.mesh = _sheet(key[0].get_aabb(), key[1], taken.frames[key], taken.spots[key], taken.whole)
		one.material_override = paint
		one.layers = MapLayers.PICTURES
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		_kinds[key].shown = one
	_taking = false


## What a picture lies on: the five sides of the model's box, then the ground its frame covers.
func _sheet(box: AABB, turn: Basis, frame: Rect2, middle: Vector2, whole: Vector2i) -> ArrayMesh:
	var verts := PackedVector3Array()
	var index := PackedInt32Array()
	const SIDES := [[1, 3, 7, 5], [0, 4, 6, 2], [4, 5, 7, 6], [0, 2, 3, 1], [2, 6, 7, 3]]
	for side: Array in SIDES:
		var corners := side.map(func(k: int) -> Vector3: return turn * (box.position + box.size * Vector3(k & 1, (k >> 1) & 1, k >> 2)))
		var out: Vector3 = (corners[1] - corners[0]).cross(corners[2] - corners[0])
		if absf(out.dot(_view.z)) < 1e-4:
			continue
		if side != SIDES[4] and (corners[0] + corners[2] - 2.0 * (turn * box.get_center())).dot(_view.z) < 0.0:
			continue
		_add(verts, index, corners)
	var ground := []
	for corner: Vector2 in [frame.position, Vector2(frame.end.x, frame.position.y), frame.end, Vector2(frame.position.x, frame.end.y)]:
		ground.append(_view.x * corner.x + MapStudio.away() * corner.y / sin(GameView.PITCH) + Vector3.UP * 0.1)
	_add(verts, index, ground)
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	for spot in verts:
		uvs.append((middle + Vector2(spot.dot(_view.x), -spot.dot(_view.y)) * MapStudio.DOTS) / Vector2(whole))
	return MapLand._mesh(verts, up, uvs, index)


static func _add(verts: PackedVector3Array, index: PackedInt32Array, corners: Array) -> void:
	var first := verts.size()
	for corner: Vector3 in corners:
		verts.append(corner)
	index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
