class_name Cards
extends RefCounted
## Pictures of trees that stand on upright sheets: the look trial's own (textures/trees.webp), those of the woods and
## wilds of every land (textures/wilds.webp) and those of groves (textures/grove_trees.webp).

const CARD: Shader = preload("res://game/map/card.gdshader")

## By name: where it is on its sheet and how it stands, in metres from its foot.
var kinds := {}
var leaves := ShaderMaterial.new()
## Spruces, and what grows and lies about hot, cold and dry lands (blender/build_wilds.py).
var wilds := ShaderMaterial.new()
var _wild := {}
## Oranges, bananas and what else is planted in hot lands (godot/blender/build_groves.py).
var groves := ShaderMaterial.new()
var _planted := {}
var _alone := {}


func _init() -> void:
	kinds = JSON.parse_string(FileAccess.get_file_as_string("res://models/trees.json"))
	_wild = JSON.parse_string(FileAccess.get_file_as_string("res://models/wilds.json"))
	kinds.merge(_wild)
	_planted = JSON.parse_string(FileAccess.get_file_as_string("res://models/grove_trees.json"))
	for kind: String in _planted.keys():
		if kinds.has(kind):
			_planted.erase(kind)
			continue
		var seen: Dictionary = _planted[kind]
		seen.shade = "fronds" if seen.get("rays", 0) > 0 else "lumpy"
		seen.from = seen.get("bare", 0.0)
	kinds.merge(_planted)
	groves.set_shader_parameter("picture", load("res://textures/grove_trees.webp"))
	wilds.set_shader_parameter("picture", load("res://textures/wilds.webp"))
	wilds.set_shader_parameter("fresh", 1.25)
	for one: ShaderMaterial in [leaves, wilds, groves]:
		one.shader = CARD
		one.set_shader_parameter("sun", MapLook.sun_way())
	leaves.set_shader_parameter("picture", load("res://textures/trees.webp"))


## How a sheet stands with a tree's foot at `at`, `s` times as big as its picture says.
func stands(kind: String, s: float, at: Vector3) -> Transform3D:
	var seen: Dictionary = kinds[kind]
	var from := Vector3(seen.left, seen.low, seen.before)
	var turn := Basis(Vector3.UP, GameView.YAW)
	var frame := turn * Basis(Vector3.RIGHT * (float(seen.right) - from.x) * s, Vector3.UP * (float(seen.high) - from.y) * s, Vector3.BACK)
	return Transform3D(frame, at + turn * from * s)


## The material of the sheet a kind is on.
func paint_of(kind: String) -> ShaderMaterial:
	return wilds if _wild.has(kind) else groves if _planted.has(kind) else leaves


## The same for a mesh of trees that stands on its own rather than in a multimesh.
func paint_alone(kind: String) -> ShaderMaterial:
	var paint := paint_of(kind)
	if not _alone.has(paint):
		_alone[paint] = paint.duplicate()
		_alone[paint].set_shader_parameter("told", false)
	return _alone[paint]


## How high its crown begins, `s` times as big as its picture says.
func crown_from(kind: String, s: float) -> float:
	return kinds[kind].get("from", 0.0) * s


## How wide and how high a tree's crown is, `s` times as big as its picture says.
func crown(kind: String, s: float) -> Vector2:
	var seen: Dictionary = kinds[kind]
	return Vector2(seen.wide, seen.tall) * s


static func sheet() -> ArrayMesh:
	return patch([])


## A mesh of many trees standing together, each {"kind", "s", "at", "tint"}; none for one bare sheet.
static func patch(trees: Array, cards: Cards = null) -> ArrayMesh:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()
	const FRAME: Array[Vector2] = [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	for n in maxi(trees.size(), 1):
		var where := Transform3D.IDENTITY
		var place := [0.0, 0.0, 1.0, 1.0]
		var tint := Color.WHITE
		if not trees.is_empty():
			where = cards.stands(trees[n].kind, trees[n].s, trees[n].at)
			place = cards.kinds[trees[n].kind].place
			tint = trees[n].tint
		var first := verts.size()
		for q in FRAME:
			verts.append(where * Vector3(q.x, q.y, 0))
			uvs.append(Vector2(place[0] + q.x * place[2], place[1] + (1.0 - q.y) * place[3]))
			colours.append(tint)
		index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	return MapLand._mesh(verts, up, uvs, index, colours)
