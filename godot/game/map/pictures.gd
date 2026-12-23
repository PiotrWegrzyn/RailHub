class_name MapPictures
extends Node3D
## Models as they look from afar. The map is always seen from the same side, so one picture of each, taken
## when it first comes up, stands for however many there are of it.

const PICTURE: Shader = preload("res://game/map/picture.gdshader")
const SHADE: Shader = preload("res://game/map/shade.gdshader")
## Up to how many pixels a metre on the screen pictures stand for models, and how many they have themselves.
const UP_TO := 4.5
const DOTS := 6.0
const WIDE := 4096
const TALLEST := 2048
const APART := 8
## How bright a picture is taken, so that nothing white is lost, and lit again on the map.
const EXPOSED := 0.5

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
	var framed := {}
	for key: Array in keys:
		framed[key] = _frame(key[0].get_aabb(), key[1])
	keys.sort_custom(func(a: Array, b: Array) -> bool: return framed[a].size.y > framed[b].size.y)
	var spots := {}
	var next := Vector2i.ONE * APART
	var tall := 0
	for key: Array in keys:
		var size := Vector2i((framed[key].size * DOTS).ceil())
		if next.x + size.x + APART > WIDE:
			next = Vector2i(APART, next.y + tall + APART)
			tall = 0
		if next.y > APART and next.y + size.y + APART > TALLEST:
			_untaken.append(key)
			continue
		spots[key] = next
		next.x += size.x + APART
		tall = maxi(tall, size.y)
	keys.assign(spots.keys())
	var whole := Vector2i(WIDE, next.y + tall + APART)
	var room := _studio(whole)
	add_child(room)
	for key: Array in keys:
		var one := MeshInstance3D.new()
		one.mesh = key[0]
		# where its middle goes on the picture, and from there on the ground
		var frame: Rect2 = framed[key]
		var at := Vector2(spots[key]) / DOTS - Vector2(whole) / DOTS / 2.0
		var up := -(at.y + frame.end.y)
		one.transform = Transform3D(key[1], _view.x * (at.x - frame.position.x) + _away() * up / sin(GameView.PITCH))
		room.add_child(one)
		spots[key] = Vector2(spots[key]) + Vector2(-frame.position.x, frame.end.y) * DOTS
	for i in 3:
		await RenderingServer.frame_post_draw
	var image := room.get_texture().get_image()
	room.queue_free()
	image.generate_mipmaps()
	var paint := ShaderMaterial.new()
	paint.shader = PICTURE
	paint.set_shader_parameter("sheet", ImageTexture.create_from_image(image))
	paint.set_shader_parameter("light", 1.0 / EXPOSED)
	for key: Array in keys:
		var one := MultiMeshInstance3D.new()
		one.multimesh = MultiMesh.new()
		one.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		one.multimesh.mesh = _sheet(key[0].get_aabb(), key[1], framed[key], spots[key], whole)
		one.material_override = paint
		one.layers = MapLayers.PICTURES
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		_kinds[key].shown = one
	_taking = false


## The way over the ground straight away from the viewer.
func _away() -> Vector3:
	return -Vector3(_view.z.x, 0.0, _view.z.z).normalized()


## What a model and its shade cover in the picture, in metres from its middle, upwards.
func _frame(box: AABB, turn: Basis) -> Rect2:
	var sun := MapLook.sun_way()
	var found := Rect2()
	for k in 8:
		var corner := turn * box.get_endpoint(k)
		for spot: Vector3 in [corner, corner - sun * maxf(corner.y, 0.0) / sun.y]:
			var seen := Vector2(spot.dot(_view.x), spot.dot(_view.y))
			found = Rect2(seen, Vector2.ZERO) if k == 0 and spot == corner else found.expand(seen)
	return found.grow(1.5 / DOTS)


func _studio(whole: Vector2i) -> SubViewport:
	var room := SubViewport.new()
	room.size = whole
	room.transparent_bg = true
	room.own_world_3d = true
	room.msaa_3d = Viewport.MSAA_4X
	# whole models: simpler ones lose their panes, and the sun shines through their windows
	room.mesh_lod_threshold = 0.0
	room.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var world := WorldEnvironment.new()
	world.environment = MapLook.environment()
	world.environment.background_mode = Environment.BG_CLEAR_COLOR
	world.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	world.environment.tonemap_exposure = EXPOSED
	world.environment.adjustment_enabled = false
	room.add_child(world)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = whole.y / DOTS
	cam.basis = _view
	var reach := cam.size / 2.0 / tan(GameView.PITCH)
	cam.near = 1.0
	cam.far = cam.near + GameView.HIGHEST / sin(GameView.PITCH) + 2.0 * reach + 10.0
	cam.position = _view.z * (cam.near + GameView.HIGHEST / sin(GameView.PITCH) + reach)
	cam.current = true
	room.add_child(cam)
	var sun := MapLook.sunlight()
	sun.directional_shadow_max_distance = cam.far
	room.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * (whole.x + whole.y) * 2.0 / DOTS
	var paint := ShaderMaterial.new()
	paint.shader = SHADE
	plane.material = paint
	ground.mesh = plane
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(ground)
	return room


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
		ground.append(_view.x * corner.x + _away() * corner.y / sin(GameView.PITCH) + Vector3.UP * 0.1)
	_add(verts, index, ground)
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	for spot in verts:
		uvs.append((middle + Vector2(spot.dot(_view.x), -spot.dot(_view.y)) * DOTS) / Vector2(whole))
	return MapLand._mesh(verts, up, uvs, index)


static func _add(verts: PackedVector3Array, index: PackedInt32Array, corners: Array) -> void:
	var first := verts.size()
	for corner: Vector3 in corners:
		verts.append(corner)
	index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
