class_name MapMeadow
extends Node3D
## What grows on the open meadow all over the map: the look trial's tufts, tall grass and drifts of flowers (meadow.gd at
## the top), from afar drawn by the ground and up close standing as cards. Where they grow is told by a picture that repeats
## (meadow_tile.gdshader), and what keeps them off by one of the ground round the camera, seen from straight above.

const FAR := preload("res://meadow_far.gd")
const KEPT_OFF: Shader = preload("res://game/map/kept_off.gdshader")
const KEPT_BARE: Shader = preload("res://game/map/kept_bare.gdshader")
const TUFT: Shader = preload("res://game/map/tuft.gdshader")
const TILE: Shader = preload("res://game/map/meadow_tile.gdshader")
const ROCK: Shader = preload("res://game/map/rock_tile.gdshader")
const LANDS: Shader = preload("res://game/map/lands_tile.gdshader")
## The pictures the grounds of hot, cold and dry lands are drawn from, by their number there, and how many dots wide.
const LANDS_TILES := {"lands_lie": [0, 1024], "dunes": [1, 2048], "loose_stones": [2, 2048], "mats": [3, 2048], "ferns": [4, 2048]}
const PATCH := 64.0
const TUFTS := Vector2i(8, 6)
const FLOWERS := Vector2i(8, 4)
const SHORT := 24
const TALL := 40
const FAR_PX := Vector2i(2048, 1280)
const TILE_PX := 2048
## Between how many pixels a metre the cards take over from the ground's own picture. They come up before it goes, so that
## the meadow does not pale in between.
const NEAR := Vector2(40.0, 46.0)
## How wide the square of ground seen from above is, in metres, and how many pixels a metre it has.
const SQUARE := 320.0
const FINE := 4
## How far from the middle of a track, a track on a bridge and a brook no tuft stands.
const OFF_TRACK := 3.3
const OFF_BRIDGE := 6.0
const OFF_BROOK := 5.6
## From that of a street by what it is surfaced with, and round what stands in gardens and orchards.
const OFF_STREET: Array[float] = [0.0, 3.1, 4.9, 6.6, 6.6]
const OFF_THING := 0.2

static var _drawn := {}
static var _sown := []

var land: MapLand
var lines: Array[MapLines] = []
var streets: MapStreets
## All that is built there.
var built: Array[MapThings] = []
## Circles round what stands in each cell, the x and y of the middle of each and how far it reaches, in metres.
var yards := {}
var _tuft := ShaderMaterial.new()
var _patch: MultiMesh
var _patches: Array[MultiMeshInstance3D] = []
var _above := SubViewport.new()
var _laid := MapThings.new()
var _eye := Camera3D.new()
var _seen_as := ShaderMaterial.new()
var _black := StandardMaterial3D.new()
var _bare := ShaderMaterial.new()
var _standing := StandardMaterial3D.new()
## How what stands up leans over onto the ground it hides from the camera.
var _leaning := Basis(Vector3.RIGHT, Vector3.UP - Basis(Vector3.UP, GameView.YAW) * Vector3.BACK / tan(GameView.PITCH), Vector3.BACK)
var _square := Rect2()
var _stale := true
var _near := -1.0
var _shown := Rect2i()


func _init() -> void:
	_tuft.shader = TUFT
	# before the trees and all else that stands on sheets, whose crowns it must not show through
	_tuft.render_priority = -1
	_seen_as.shader = KEPT_OFF
	for paint: StandardMaterial3D in [_black, _standing]:
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paint.cull_mode = BaseMaterial3D.CULL_DISABLED
		paint.no_depth_test = true
	_black.albedo_color = Color(0.0, 1.0, 1.0)
	_black.blend_mode = BaseMaterial3D.BLEND_MODE_MUL
	_standing.albedo_color = Color(0.0, 1.0, 0.0)
	_standing.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_bare.shader = KEPT_BARE
	_bare.set_shader_parameter("soft", load("res://textures/orchards.png"))
	_above.size = Vector2i.ONE * int(SQUARE) * FINE
	_above.own_world_3d = true
	_above.use_hdr_2d = true
	_above.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	_eye.size = SQUARE
	_eye.near = 1.0
	_eye.far = 400.0
	_eye.basis = Basis.looking_at(Vector3.DOWN, Vector3.FORWARD)
	_above.add_child(_eye)
	_above.add_child(_laid)
	add_child(_above)


## Draws what repeats, once for as long as the program runs, and gives it to all that lies on the grass.
func prepare() -> void:
	# held on to while what repeats is drawn from them
	var sheets: Array[Texture2D] = [load("res://textures/meadow_tufts.png"), load("res://textures/meadow_flowers.png")]
	var views := {}
	if _drawn.is_empty():
		_sown = _sow()
		for which in 3:
			var sheet := ColorRect.new()
			sheet.size = Vector2.ONE * TILE_PX
			var paint := ShaderMaterial.new()
			paint.shader = TILE if which < 2 else ROCK
			if which < 2:
				paint.set_shader_parameter("which", which)
			sheet.material = paint
			views[["meadow_lie", "meadow_grows", "rock_faces"][which]] = _once(Vector2i.ONE * TILE_PX, sheet)
		var all := TUFTS.x * TUFTS.y
		var kinds := {"meadow_tufts": Vector2i(0, SHORT), "meadow_stalks": Vector2i(SHORT, all), "meadow_blooms": Vector2i(all, all + FLOWERS.x)}
		for name_: String in kinds:
			var bed := Node2D.new()
			bed.set_script(FAR)
			bed.lay(_sown, kinds[name_], GameView.PITCH)
			views[name_] = _once(FAR_PX, bed)
	# a land of meadows alone needs none of these
	if not _drawn.has("lands_lie") and land.has_other_lands():
		for name_: String in LANDS_TILES:
			var paint := ShaderMaterial.new()
			paint.shader = LANDS
			paint.set_shader_parameter("which", LANDS_TILES[name_][0])
			var sheet := ColorRect.new()
			sheet.size = Vector2.ONE * LANDS_TILES[name_][1]
			sheet.material = paint
			views[name_] = _once(Vector2i.ONE * int(LANDS_TILES[name_][1]), sheet)
	if not views.is_empty():
		for i in 3:
			await RenderingServer.frame_post_draw
		for name_: String in views:
			var picture: Image = views[name_].get_texture().get_image()
			picture.generate_mipmaps()
			_drawn[name_] = ImageTexture.create_from_image(picture)
			views[name_].queue_free()
	if _drawn.has("lands_lie"):
		RenderingServer.global_shader_parameter_set(&"lands_lie", _drawn.lands_lie)
	_patch = _planted()
	for name_: String in _drawn:
		land.ground.set_shader_parameter(name_, _drawn[name_])
	for one: ShaderMaterial in [_tuft, _seen_as]:
		one.set_shader_parameter("rough", MapLook.noise())
		one.set_shader_parameter("meadow_lie", _drawn.meadow_lie)
		one.set_shader_parameter("meadow_grows", _drawn.meadow_grows)
	_tuft.set_shader_parameter("tufts", sheets[0])
	_tuft.set_shader_parameter("flowers", sheets[1])
	_tuft.set_shader_parameter("boxes", _boxes(sheets[0], TUFTS) + _boxes(sheets[1], FLOWERS))
	_tuft.set_shader_parameter("right", Basis(Vector3.UP, GameView.YAW) * Vector3.RIGHT)
	_tuft.set_shader_parameter("back", Basis(Vector3.UP, GameView.YAW) * Vector3.BACK)
	_tuft.set_shader_parameter("stretch", 1.0 / cos(GameView.PITCH))
	_tuft.set_shader_parameter("deep", 1.0 / sin(GameView.PITCH))
	_tuft.set_shader_parameter("open_ground", _above.get_texture())


## How the meadow lies, for the material of whatever runs out into the grass.
static func lie() -> Texture2D:
	return _drawn.get("meadow_lie")


## What stands or how the land lies changed: the ground is looked at again.
func forget() -> void:
	_stale = true


func _once(px: Vector2i, what: CanvasItem) -> SubViewport:
	var view := SubViewport.new()
	view.size = px
	view.disable_3d = true
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.add_child(what)
	add_child(view)
	return view


## What part of its square each picture of a sheet takes up, so that no more of a card is drawn than that.
static func _boxes(sheet: Texture2D, many: Vector2i) -> PackedVector4Array:
	var picture := sheet.get_image()
	var square := picture.get_size() / many
	var out := PackedVector4Array()
	for k in many.x * many.y:
		@warning_ignore("integer_division")
		var part := picture.get_region(Rect2i(Vector2i(k % many.x, many.y - 1 - k / many.x) * square, square))
		var used := Rect2(part.get_used_rect().grow(1).intersection(Rect2i(Vector2i.ZERO, square)))
		out.append(Vector4(used.position.x / square.x, used.position.y / square.y, used.end.x / square.x, used.end.y / square.y))
	return out


## What grows on one patch: for every tuft and clump its root, its own number, its square on the sheet and its size,
## those furthest from the camera first.
static func _sow() -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1850
	var sown := []
	for kind: Array in [[0.9, 0, SHORT, Vector2(0.75, 1.2)], [1.25, SHORT, TALL, Vector2(0.9, 1.3)], [1.1, TUFTS.x * TUFTS.y, TUFTS.x * TUFTS.y + FLOWERS.x, Vector2(0.8, 1.15)]]:
		var n := roundi(PATCH / float(kind[0]))
		var apart := PATCH / n
		for j in n:
			for i in n:
				var at := Vector2(i + rng.randf(), j + rng.randf()) * apart
				var grown: Vector2 = kind[3]
				sown.append([at, rng.randf(), rng.randi_range(kind[1], int(kind[2]) - 1), rng.randf_range(grown.x, grown.y)])
	sown.sort_custom(func(a: Array, b: Array) -> bool: return a[0].y < b[0].y)
	return sown


func _planted() -> MultiMesh:
	var quad := QuadMesh.new()
	quad.material = _tuft
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = quad
	many.instance_count = _sown.size()
	many.custom_aabb = AABB(Vector3(-1.0, -1.5, -1.0), Vector3(PATCH + 2.0, 50.0, PATCH + 2.0))
	var data := PackedFloat32Array()
	for one: Array in _sown:
		data.append_array([1.0, 0.0, 0.0, one[0].x, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, one[0].y, one[1], one[2], one[3], 0.0])
	many.buffer = data
	return many


## Stands the cards in the picture of a view of so many pixels a metre, where it is near enough for them.
func look(view: GameView, dots: float) -> void:
	if _patch == null:
		return
	var near := clampf(inverse_lerp(NEAR.x, NEAR.y, dots), 0.0, 1.0)
	if near != _near:
		_near = near
		land.ground.set_shader_parameter("meadow_far", 1.0 - smoothstep(0.25, 1.0, near))
		_tuft.set_shader_parameter("shown", smoothstep(0.0, 0.75, near))
	var seen := Rect2i()
	if near > 0.0:
		var part := view.seen()
		if _stale or not _square.encloses(part.grow(2.0)):
			_look_down(part.get_center())
		var frame := get_viewport().get_visible_rect().size
		var found := Rect2()
		for k in 4:
			var at := view.under(Vector2(frame.x * (k & 1), frame.y * (k >> 1)))
			var on := Vector2(at.x, at.z).rotated(GameView.YAW)
			found = Rect2(on, Vector2.ZERO) if k == 0 else found.expand(on)
		found = found.grow(2.0).grow_side(SIDE_BOTTOM, 12.0)
		var first := Vector2i((found.position / PATCH).floor())
		seen = Rect2i(first, Vector2i((found.end / PATCH).floor()) - first + Vector2i.ONE)
	if seen == _shown:
		return
	_shown = seen
	while _patches.size() < seen.get_area():
		var one := MultiMeshInstance3D.new()
		one.multimesh = _patch
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		one.rotation.y = GameView.YAW
		add_child(one)
		_patches.append(one)
	for k in _patches.size():
		_patches[k].visible = k < seen.get_area()
		if _patches[k].visible:
			@warning_ignore("integer_division")
			var at := (Vector2(seen.position + Vector2i(k % seen.size.x, k / seen.size.x)) * PATCH).rotated(-GameView.YAW)
			_patches[k].position = Vector3(at.x, 0.0, at.y)


func _process(_delta: float) -> void:
	if _stale and _near > 0.0 and _square.has_area():
		_look_down(_square.get_center())


## Looks at the ground round a place from straight above: the land as it lies, black over all that keeps grass off, and what
## stands there as higher than any land.
func _look_down(middle: Vector2) -> void:
	middle = middle.snapped(Vector2.ONE * 8.0)
	_square = Rect2(middle - Vector2.ONE * SQUARE / 2.0, Vector2.ONE * SQUARE)
	# only once their models are read is it known how much room things in gardens take
	_stale = not StreetModels.ready()
	if _stale:
		return
	_laid.clear(0)
	for one in land.laid_in(_square):
		_lay_over(one, Transform3D.IDENTITY, _seen_as)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any := false
	var block := land.cells_in(_square)
	for y in range(block.position.y, block.end.y):
		for x in range(block.position.x, block.end.x):
			var cell := Vector2i(x, y)
			any = _keep_off(st, cell) or any
			for part in built:
				for one: Array in part.grassless_in(cell):
					if one[2] == MapThings.STANDS:
						_lay_over(one[0], Transform3D(_leaning, Vector3.ZERO) * one[1], _standing)
					else:
						_lay_over(one[0], one[1], _bare if one[2] == MapThings.TRODDEN else _black)
	var told := streets.things_in(block)
	any = _keep_off_streets(st, told) or any
	_stand_things(told.things)
	if any:
		_lay_over(st.commit(), Transform3D.IDENTITY, _black)
	_eye.position = Vector3(middle.x, 300.0, middle.y)
	_above.render_target_update_mode = SubViewport.UPDATE_ONCE
	_tuft.set_shader_parameter("open_square", Vector3(_square.position.x, _square.position.y, SQUARE))


func _lay_over(mesh: Mesh, where: Transform3D, paint: Material) -> void:
	_laid.put(0, mesh, where, 1, false, paint)


## Puts down what keeps grass off a cell besides fields. Gives whether there is any.
func _keep_off(st: SurfaceTool, cell: Vector2i) -> bool:
	var i := land.index_of(cell)
	var here := land.centres[i]
	var any := false
	for circle: Vector3 in yards.get(cell, PackedVector3Array()):
		_round(st, Vector2(circle.x, circle.y), circle.z)
		any = true
	for of in lines:
		for laid: Array in of.lines_in(cell):
			var piece: Dictionary = laid[1]
			for path: Array in piece.paths:
				var way := PackedVector2Array()
				for k in range(0, path.size(), 3):
					way.append(laid[0] + Vector2(path[k], path[k + 1]))
				_strip(st, way, OFF_BRIDGE if piece.bed == "bridge" or piece.lifted else OFF_TRACK)
				any = true
	if land.streams[i] != 0 and land.terrain[i] == 0:
		for banks: Array in land.brooks_of(i):
			var way := PackedVector2Array()
			for k in banks[0].size():
				way.append(here + (banks[0][k] + banks[1][k]) / 2.0)
			_strip(st, way, OFF_BROOK)
			any = true
	return any


## Puts down streets, as the core's "streets" tells of them. Gives whether there is any.
func _keep_off_streets(st: SurfaceTool, told: Dictionary) -> bool:
	var cells: PackedInt32Array = told.cells
	@warning_ignore("integer_division")
	for n in cells.size() / 2:
		var here := land.centres[land.index_of(Vector2i(cells[2 * n + 1], cells[2 * n]))]
		for k in land.sides:
			var road: int = told.edges[land.sides * n + k] % StreetWorks.OVER_WATER
			if road > 0:
				var way := land.ways[k]
				var half := way.normalized().orthogonal() * way.length() / sqrt(3.0)
				_strip(st, PackedVector2Array([here + way - half, here + way + half]), OFF_STREET[road])
	return not cells.is_empty()


## Marks what stands in gardens, streets and orchards, by name x, y and the way it is turned, three each.
func _stand_things(things: Dictionary) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var any := false
	for name_: String in things:
		var room := StreetWorks.room_of(name_)
		if not room.has_area():
			continue
		room = room.grow(OFF_THING)
		var all: PackedFloat32Array = things[name_]
		for k in range(0, all.size(), 3):
			any = true
			var turn := MapCrowd.basis_of(all[k + 2])
			var middle := Vector3(all[k], 200.0, all[k + 1])
			for p: Vector2 in [room.position, Vector2(room.end.x, room.position.y), room.end, room.position, room.end, Vector2(room.position.x, room.end.y)]:
				st.add_vertex(middle + turn * Vector3(p.x, 0.0, p.y))
	if any:
		_lay_over(st.commit(), Transform3D.IDENTITY, _standing)


static func _strip(st: SurfaceTool, way: PackedVector2Array, half: float) -> void:
	for k in way.size() - 1:
		var on := (way[k + 1] - way[k]).normalized()
		var side := on.orthogonal() * half
		var past := on * minf(half, 1.0)
		for p: Vector2 in [way[k] - past - side, way[k] - past + side, way[k + 1] + past + side, way[k] - past - side, way[k + 1] + past + side, way[k + 1] + past - side]:
			st.add_vertex(Vector3(p.x, 200.0, p.y))


static func _round(st: SurfaceTool, middle: Vector2, reach: float) -> void:
	for k in 16:
		for p: Vector2 in [middle, middle + Vector2.from_angle(TAU * k / 16.0) * reach, middle + Vector2.from_angle(TAU * (k + 1) / 16.0) * reach]:
			st.add_vertex(Vector3(p.x, 200.0, p.y))
