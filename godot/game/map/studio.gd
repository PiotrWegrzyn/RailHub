class_name MapStudio
extends RefCounted
## Takes pictures of models as the map shows them, each with its shade on the ground, side by side on one sheet.

const SHADE: Shader = preload("res://game/map/shade.gdshader")
## How many pixels a metre takes on a sheet, unless told otherwise.
const DOTS := 6.0
const WIDE := 4096
const TALLEST := 2048
const APART := 8
## How bright a picture is taken, so that nothing white is lost, and lit again on the map.
const EXPOSED := 0.5


## A sheet of pictures. Each goes by its model and the way that is turned, [Mesh, Basis] and a material where the model
## is to have another than its own: where on the sheet the model's own middle is, in pixels, and what is seen round
## it, in metres; and those there was no room left for.
class Taken:
	var sheet: ImageTexture
	var image: Image
	var whole := Vector2i.ZERO
	var spots := {}
	var frames := {}
	var left: Array[Array] = []


## Null if the host is gone before they are taken.
static func photograph(host: Node, keys: Array[Array], dots := DOTS) -> Taken:
	var taken := Taken.new()
	var view := MapLook.view_basis()
	var framed := {}
	for key: Array in keys:
		framed[key] = frame(key[0].get_aabb(), key[1], dots)
	keys = keys.duplicate()
	keys.sort_custom(func(a: Array, b: Array) -> bool: return framed[a].size.y > framed[b].size.y)
	var next := Vector2i.ONE * APART
	var tall := 0
	for key: Array in keys:
		var size := Vector2i((framed[key].size * dots).ceil())
		if next.x + size.x + APART > WIDE:
			next = Vector2i(APART, next.y + tall + APART)
			tall = 0
		if next.y > APART and next.y + size.y + APART > TALLEST:
			taken.left.append(key)
			continue
		taken.spots[key] = next
		taken.frames[key] = framed[key]
		next.x += size.x + APART
		tall = maxi(tall, size.y)
	taken.whole = Vector2i(WIDE, next.y + tall + APART)
	var room := _studio(taken.whole, dots)
	host.add_child(room)
	for key: Array in taken.spots:
		var one := MeshInstance3D.new()
		one.mesh = key[0]
		if key.size() > 2:
			one.material_override = key[2]
		# where its middle goes on the picture, and from there on the ground
		var seen: Rect2 = framed[key]
		var at := (Vector2(taken.spots[key]) - Vector2(taken.whole) / 2.0) / dots
		var up := -(at.y + seen.end.y)
		one.transform = Transform3D(key[1], view.x * (at.x - seen.position.x) + away() * up / sin(GameView.PITCH))
		room.add_child(one)
		taken.spots[key] = Vector2(taken.spots[key]) + Vector2(-seen.position.x, seen.end.y) * dots
	for i in 3:
		await RenderingServer.frame_post_draw
	var image: Image = await _handed_over(room) if is_instance_valid(room) else null
	if image == null:
		return null
	room.queue_free()
	image.generate_mipmaps()
	taken.image = image
	taken.sheet = ImageTexture.create_from_image(image)
	return taken


## What a viewport has drawn, without the game standing still until the graphics card hands it over; null if it is gone by
## then.
static func _handed_over(room: SubViewport) -> Image:
	const MOST_FRAMES := 60
	room.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var size := room.size
	var got: Array[PackedByteArray] = []
	RenderingServer.get_rendering_device().texture_get_data_async(RenderingServer.texture_get_rd_texture(room.get_texture().get_rid()), 0, func(bytes: PackedByteArray) -> void: got.append(bytes))
	for i in MOST_FRAMES:
		if not got.is_empty():
			break
		await RenderingServer.frame_post_draw
	if not is_instance_valid(room):
		return null
	if got.is_empty() or got[0].size() != size.x * size.y * 4:
		return room.get_texture().get_image()
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, got[0])


## The way over the ground straight away from the viewer.
static func away() -> Vector3:
	var back := MapLook.view_basis().z
	return -Vector3(back.x, 0.0, back.z).normalized()


## What a model and its shade cover in the picture, in metres from its middle, upwards; or it alone.
static func frame(box: AABB, turn: Basis, dots := DOTS, shade := true) -> Rect2:
	var view := MapLook.view_basis()
	var sun := MapLook.sun_way()
	var found := Rect2()
	for k in 8:
		var corner := turn * box.get_endpoint(k)
		for spot: Vector3 in [corner, corner - sun * maxf(corner.y, 0.0) / sun.y] if shade else [corner]:
			var seen := Vector2(spot.dot(view.x), spot.dot(view.y))
			found = Rect2(seen, Vector2.ZERO) if k == 0 and spot == corner else found.expand(seen)
	return found.grow(1.5 / dots)


static func _studio(whole: Vector2i, dots: float) -> SubViewport:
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
	cam.size = whole.y / dots
	cam.basis = MapLook.view_basis()
	var reach := cam.size / 2.0 / tan(GameView.PITCH)
	cam.near = 1.0
	cam.far = cam.near + GameView.HIGHEST / sin(GameView.PITCH) + 2.0 * reach + 10.0
	cam.position = cam.basis.z * (cam.near + GameView.HIGHEST / sin(GameView.PITCH) + reach)
	cam.current = true
	room.add_child(cam)
	var sun := MapLook.sunlight()
	sun.directional_shadow_max_distance = cam.far
	room.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * (whole.x + whole.y) * 2.0 / dots
	var paint := ShaderMaterial.new()
	paint.shader = SHADE
	plane.material = paint
	ground.mesh = plane
	# what of a thing lies on the ground itself, such as the water of a fountain, is not to be under it
	ground.position.y = -0.06
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	room.add_child(ground)
	return room
