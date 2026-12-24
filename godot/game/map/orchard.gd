class_name MapOrchard
extends RefCounted
## Orchards of the look trial's few looks (orchards.json, laid out by blender/district_orchard.py) in fields of any outline: fruit
## trees in even rows, a cart track where one is left out, and the harvest in hand, with pickers, ladders, baskets and
## animals under the trees, a kitchen garden and hens beside the farmstead.

const COVER: Shader = preload("res://shaders/cover.gdshader")
## Where in such a layout the middle of a cell lies, in metres.
const MIDDLE := Vector2(37.0, 31.5)
## Where the fence round the layout's own square ends among its things: here the cell has one of its own.
const FENCE := 52
## Where the yard ends in it and the trees begin, how far trees keep inside their field, and how far the rest does.
const YARD := 29.0
## The kitchen garden begins so far along the yard, and stands so much nearer to the fruit store than in a square cell, whose
## corner it fills.
const GARDEN := 56.0
const NEARER := 4.4
const TREES_INSIDE := 1.07
const THINGS_INSIDE := 1.04
## To how many degrees what stands there is turned, as every way it is turned takes a picture of its own.
const TURNS := 15.0

static var _looks := []
static var _paint: ShaderMaterial


static func many() -> int:
	if _looks.is_empty():
		_looks = JSON.parse_string(FileAccess.get_file_as_string("res://orchards.json")).districts
	return _looks.size()


## Where a spot of a layout lies on the plain, from the middle of the cell: the farmstead stands with its front to the lower right.
static func _spot(x: float, y: float) -> Vector2:
	return Vector2(y - MIDDLE.y, MIDDLE.x - x)


static func _within(lands: Array[PackedVector2Array], spot: Vector2, inside: float) -> bool:
	return lands.any(func(one: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(spot, one) and Geometry2D.is_point_in_polygon(spot * inside, one))


## The trees that stand in a field, as `Cards.patch` takes them.
static func trees(look: int, lands: Array[PackedVector2Array]) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = look
	var found := []
	for tree: Array in _looks[look].trees:
		var spot := _spot(tree[1], tree[2])
		var tone := rng.randf_range(0.46, 0.53)
		if tree[2] > YARD and _within(lands, spot, TREES_INSIDE):
			found.append({"kind": tree[0], "s": tree[3], "at": Vector3(spot.x, 0.0, spot.y), "tint": Color(tone, tone, tone, 0.15)})
	return found


## What else stands there on the plain, by name x, y and the way each is turned, three each. `aside`: how far the farmstead
## stands off its own place; `free`: whether a spot in its yard is.
static func things(look: int, lands: Array[PackedVector2Array], middle: Vector2, aside: Vector2, free: Callable) -> Dictionary:
	var found := {}
	for one: Array in _looks[look].things.slice(FENCE):
		var spot := _spot(one[1] - (NEARER if one[1] > GARDEN and one[2] < YARD else 0.0), one[2])
		if one[2] < YARD:
			spot += aside
			if not free.call(spot):
				continue
		elif not _within(lands, spot, THINGS_INSIDE):
			continue
		var row: PackedFloat32Array = found.get(one[0], PackedFloat32Array())
		row.append_array([middle.x + spot.x, middle.y + spot.y, fposmod(roundf((one[3] - 90.0) / TURNS) * TURNS, 360.0)])
		found[one[0]] = row
	return found


## The cart track and the trodden yard, over the grass.
static func track(look: int, lands: Array[PackedVector2Array]) -> ArrayMesh:
	if _paint == null:
		var nothing := ImageTexture.create_from_image(Image.create_empty(1, 1, false, Image.FORMAT_RGBA8))
		_paint = ShaderMaterial.new()
		_paint.shader = COVER
		_paint.set_shader_parameter("soft", load("res://textures/orchards.png"))
		_paint.set_shader_parameter("hard", nothing)
		_paint.set_shader_parameter("paving", load("res://textures/paving.webp"))
		_paint.render_priority = -4
	var one: Dictionary = _looks[look]
	var part: Array = one.ground
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for outline in lands:
		for k in Geometry2D.triangulate_polygon(outline):
			var p := outline[k]
			var q := Vector2(MIDDLE.x - p.y, p.x + MIDDLE.y)
			st.set_uv(Vector2(part[0], part[1]) + (q - Vector2.ONE * float(one.span[0])) / float(one.span[1]) * Vector2(part[2], part[3]))
			st.set_uv2(q)
			st.set_color(Color.BLACK)
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(p.x, 0.03, p.y))
	st.set_material(_paint)
	return st.commit()
