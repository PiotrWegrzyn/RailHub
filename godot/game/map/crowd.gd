class_name MapCrowd
extends Node3D
## Small things by the thousand as they look from afar: one mesh of pictures for every chunk of the map, a picture
## for each thing turned each way, taken as they first come up.

const CROWD: Shader = preload("res://game/map/crowd.gdshader")
const THIN: Shader = preload("res://game/map/thin.gdshader")
const FLOATS := 16
## How far over the ground the pictures lie, in metres: over the shade of buildings in theirs.
const UP := 0.16
## What is too thin for a model to show it calmly below so many pixels a metre: its pictures are taken as fine as that.
const TOO_THIN: Array[String] = ["railings", "chains", "pickets", "rails", "wattle"]
const THIN_TO := 24.0
## What is as long as this across the way it faces, in metres, stands in its picture as it runs.
const LONG := 5.0
## For how many seconds things without a picture gather before theirs are taken, all on one sheet.
const GATHERED_FOR := 0.3

## Tells that pictures some chunk had to do without are there now.
signal taken

## Where each picture is, by the name of its thing and the way it is turned: never changed once given to a thread; and
## how many lots of them have been taken.
var known := {}
var lots := 0
var _paints: Array[ShaderMaterial] = []
## Which sheets hold what is too thin.
var _thin := {}
var _untaken: Array[Array] = []
var _asked := {}
var _taking := false
var _gathered := 0.0
var _quad: ArrayMesh
var _shown := {}


func _init() -> void:
	var verts := PackedVector3Array()
	var index := PackedInt32Array()
	for y: float in [1.0, 0.0, -1.0]:
		verts.append_array([Vector3(0, y, 0), Vector3(1, y, 0)])
	index.append_array([0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4])
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	uvs.resize(verts.size())
	_quad = MapLand._mesh(verts, up, uvs, index)


func done() -> bool:
	return _untaken.is_empty() and not _taking


## Whether there is a picture of a thing turned some way, in whole degrees; if not it is taken, and `taken` tells when.
func has_or_wants(name_: String, turn: int) -> bool:
	var key := [name_, turn]
	if not _asked.has(key):
		_asked[key] = true
		_untaken.append([StreetModels.mesh(name_), basis_of(turn), StreetModels.paint(name_), key])
	return known.has(key)


## A model looks along x and has z to its right.
static func basis_of(turn: float) -> Basis:
	return Basis(Vector3.UP, -deg_to_rad(turn))


func _process(delta: float) -> void:
	if _taking or _untaken.is_empty():
		return
	_gathered += delta
	if _gathered > GATHERED_FOR:
		_gathered = 0.0
		_take()


static func is_thin(name_: String) -> bool:
	return name_.get_slice("_", 0) in TOO_THIN


func _take() -> void:
	_taking = true
	var thin := is_thin(_untaken[0][3][0])
	var keys := _untaken.filter(func(one: Array) -> bool: return is_thin(one[3][0]) == thin)
	_untaken = _untaken.filter(func(one: Array) -> bool: return is_thin(one[3][0]) != thin)
	var dots := THIN_TO if thin else MapStudio.DOTS
	var all: MapStudio.Taken = await MapStudio.photograph(self, keys, dots)
	_untaken.append_array(all.left)
	var view := MapLook.view_basis()
	var paint := ShaderMaterial.new()
	paint.shader = THIN if thin else CROWD
	if thin:
		_thin[_paints.size()] = true
	for told: Array in [["sheet", all.sheet], ["bright", 1.0 / MapStudio.EXPOSED], ["across", view.x], ["nearer", -MapStudio.away()], ["shows", Vector2(cos(GameView.PITCH), sin(GameView.PITCH))]]:
		paint.set_shader_parameter(told[0], told[1])
	var more := known.duplicate()
	for key: Array in all.spots:
		var seen: Rect2 = all.frames[key]
		var size := seen.size * dots
		var corner: Vector2 = all.spots[key] - Vector2(-seen.position.x, seen.end.y) * dots
		var whole := Vector2(all.whole)
		var runs: Vector3 = key[1].z
		var further := runs.dot(MapStudio.away()) / runs.dot(view.x) / cos(GameView.PITCH) if key[0].get_aabb().size.z > LONG else 0.0
		more[key[3]] = PackedFloat32Array([_paints.size(), -seen.position.x, seen.end.x, seen.end.y, -seen.position.y,
			corner.x / whole.x, corner.y / whole.y, size.x / whole.x, size.y / whole.y, further])
	known = more
	lots += 1
	_paints.append(paint)
	_taking = false
	taken.emit()


## The pictures of a chunk's things, those further off first, sheet by sheet: {sheet: what its multimesh holds}. With
## what `pictures` were known, on any thread. `things`: by name x, y and the way each is turned, three each.
static func arranged(things: Dictionary, pictures: Dictionary) -> Dictionary:
	var rows: Array[PackedFloat32Array] = []
	for name_: String in things:
		var all: PackedFloat32Array = things[name_]
		for k in range(0, all.size(), 3):
			var key := [name_, roundi(all[k + 2])]
			if pictures.has(key):
				var seen: PackedFloat32Array = pictures[key]
				rows.append(PackedFloat32Array([all[k] + all[k + 1], all[k], all[k + 1]]) + seen)
	rows.sort_custom(func(a: PackedFloat32Array, b: PackedFloat32Array) -> bool: return a[0] < b[0])
	var found := {}
	for one in rows:
		var into: PackedFloat32Array = found.get(int(one[3]), PackedFloat32Array())
		into.append_array([one[4], one[7], 0.0, one[1], one[5], one[12], 0.0, UP, one[6], 0.0, 0.0, one[2], one[8], one[9], one[10], one[11]])
		found[int(one[3])] = into
	return found


## Shows what `arranged` made of a chunk in place of what was shown of it.
func show_chunk(chunk: Vector2i, sheets: Dictionary, room: AABB) -> void:
	for old: Node in _shown.get(chunk, []):
		old.queue_free()
	var now := []
	for sheet: int in sheets:
		var one := MultiMeshInstance3D.new()
		one.multimesh = MultiMesh.new()
		one.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		one.multimesh.use_custom_data = true
		one.multimesh.mesh = _quad
		@warning_ignore("integer_division")
		one.multimesh.instance_count = sheets[sheet].size() / FLOATS
		one.multimesh.buffer = sheets[sheet]
		one.material_override = _paints[sheet]
		one.custom_aabb = room
		one.layers = MapLayers.THIN if _thin.has(sheet) else MapLayers.CROWD
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		now.append(one)
	_shown[chunk] = now
