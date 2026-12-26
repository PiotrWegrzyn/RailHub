class_name MapPainted
extends RefCounted
## Fields drawn by the first game's own painter (blender/old_fields.py): each is one picture that lies on the ground of its cell as the
## camera sees it, so that it looks the same from near and from far. Where water or track runs through its cell it is cut to the land left.

const TOLD := "res://models/old_fields.json"
const PAINT: Shader = preload("res://game/map/painted.gdshader")
## What each kind of farm grows, by the name of its pictures.
const CROPS := {"flax field": "flax", "farm": "wheat"}
## The camera's way across the ground to the right and towards the viewer, and how much shorter the ground is seen down the picture.
const RIGHT := Vector2(0.70710678, -0.70710678)
const DOWN := Vector2(0.70710678, 0.70710678)
const TILT := 0.57735027
## How high a field lies over the ground, how far inside its edge no tuft of the meadow grows, and how an edge that is cut is frayed: by
## how much and in lengths of how much, all in metres.
const UP := 0.05
const TUFTS := 4.6
const FRAYED := 0.9
const LENGTH := 0.5

static var _told := {}
static var _paints := {}


static func paints(kind: String) -> bool:
	return CROPS.has(kind) and _read().has(CROPS[kind])


## The outline of the ground a kind's fields take up, from the middle of their cell.
static func outline(kind: String) -> PackedVector2Array:
	var found := PackedVector2Array()
	for corner: Array in _read()[CROPS[kind]].outline:
		found.append(Vector2(corner[0], corner[1]))
	return found


## A field of a kind in the look that comes of `luck`: its "mesh" and the outlines of the ground it keeps the meadow's tufts off
## ("kept"). `room`: what of the cell it may take up; `through`: the strips of what runs through the cell.
static func field(kind: String, luck: int, room: PackedVector2Array, through: Array[PackedVector2Array]) -> Dictionary:
	var told: Dictionary = _read()[CROPS[kind]]
	var look: Dictionary = told.looks[luck % told.looks.size()]
	var size := Vector2(look.size[0], look.size[1])
	var foot := Vector2(look.foot[0], look.foot[1])
	var metre := float(told.metre)
	var sheet := PackedVector2Array()
	for corner: Vector2 in [Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)]:
		var off := (corner - foot) / metre
		sheet.append(RIGHT * off.x + DOWN * off.y / TILT)
	var ground := outline(kind)
	var pieces: Array[PackedVector2Array] = [sheet]
	var kept: Array[PackedVector2Array] = Geometry2D.offset_polygon(ground, -TUFTS)
	if not through.is_empty() or not Geometry2D.clip_polygons(ground, room).is_empty():
		var rng := RandomNumberGenerator.new()
		rng.seed = luck + 5
		# only the sides that water or track cuts are frayed: the others are drawn so in the picture
		var lands: Array[PackedVector2Array] = Geometry2D.intersect_polygons(sheet, Geometry2D.offset_polygon(room, 1.0)[0]) if not room.is_empty() else pieces
		kept = Geometry2D.intersect_polygons(kept[0], room) if not kept.is_empty() and not room.is_empty() else kept
		for strip in through:
			lands = _without(lands, _frayed(strip, rng))
			kept = _without(kept, strip)
		pieces = lands
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for piece in pieces:
		var first := verts.size()
		for corner in piece:
			verts.append(Vector3(corner.x, UP, corner.y))
			normals.append(Vector3.UP)
			uvs.append((foot + Vector2(corner.dot(RIGHT), corner.dot(DOWN) * TILT) * metre) / size)
		for k in Geometry2D.triangulate_polygon(piece):
			index.append(first + k)
	if index.is_empty():
		return {"mesh": null, "kept": kept}
	var mesh := MapLand._mesh(verts, normals, uvs, index)
	mesh.surface_set_material(0, _paint(look.picture, told))
	return {"mesh": mesh, "kept": kept}


static func _without(lands: Array[PackedVector2Array], strip: PackedVector2Array) -> Array[PackedVector2Array]:
	var left: Array[PackedVector2Array] = []
	for one in lands:
		for piece in Geometry2D.clip_polygons(one, strip):
			if not Geometry2D.is_polygon_clockwise(piece):
				left.append(piece)
	return left


## The outline of a strip with an edge as uneven as stalks beside it leave it.
static func _frayed(strip: PackedVector2Array, rng: RandomNumberGenerator) -> PackedVector2Array:
	var wide := Geometry2D.offset_polygon(strip, 0.3)
	if wide.is_empty():
		return strip
	var found := PackedVector2Array()
	var outer: PackedVector2Array = wide[0]
	for k in outer.size():
		var a := outer[k]
		var b := outer[(k + 1) % outer.size()]
		var many := maxi(1, ceili(a.distance_to(b) / LENGTH))
		var out := (b - a).orthogonal().normalized()
		for n in many:
			found.append(a.lerp(b, float(n) / many) + out * rng.randf_range(0.0, FRAYED))
	return found if not Geometry2D.triangulate_polygon(found).is_empty() else strip


static func _paint(picture: String, told: Dictionary) -> ShaderMaterial:
	if not _paints.has(picture):
		var paint := ShaderMaterial.new()
		paint.shader = PAINT
		paint.set_shader_parameter("picture", load("res://textures/%s.webp" % picture))
		if told.has("light"):
			paint.set_shader_parameter("light", Vector3(told.light[0], told.light[1], told.light[2]))
			paint.set_shader_parameter("deep", Vector3(told.deep[0], told.deep[1], told.deep[2]))
		paint.render_priority = -1
		_paints[picture] = paint
	return _paints[picture]


static func _read() -> Dictionary:
	if _told.is_empty() and FileAccess.file_exists(TOLD):
		_told = JSON.parse_string(FileAccess.get_file_as_string(TOLD))
	return _told
