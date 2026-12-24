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
## After how many lots all pictures are taken again at once: a chunk is drawn sheet by sheet.
const MOST_LOTS := 20

## Tells that pictures some chunk had to do without are there now; `anew` once all of them are in another album.
signal taken(anew: bool)


## Pictures taken since all were taken at once.
class Album:
	## Where each is, by the name of its thing and the way it is turned: never changed once given to a thread.
	var known := {}
	var paints: Array[ShaderMaterial] = []
	## Which sheets hold what is too thin.
	var thin := {}


## What chunks are shown from, and how many lots of pictures have been taken in all.
var album := Album.new()
var lots := 0
## Whether more is about to be asked for, which an album begun anew waits for.
var more_to_come := false
## The album all pictures are being taken for anew, or null.
var _next: Album = null
## How many lots were added to the album since all were taken for it at once.
var _lots_here := 0
var _untaken: Array[Array] = []
## What is taken or to be, by its name and the way it is turned, as `_untaken` has it.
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
		_asked[key] = [StreetModels.mesh(name_), basis_of(turn), StreetModels.paint(name_), key]
		_untaken.append(_asked[key])
	return album.known.has(key)


## Other things stand in the streets from now on: only what is asked for from here on is taken into another album, and
## the one there is shows until then.
func begin_anew() -> void:
	_next = Album.new()
	_asked.clear()
	_untaken.clear()


## Whether a chunk that lacks pictures of an album goes on showing what it showed, as all are taken anew or just were.
func keeps(chunk: Vector2i, from: Album) -> bool:
	return _shown.has(chunk) and (_next != null or from != album)


## A model looks along x and has z to its right.
static func basis_of(turn: float) -> Basis:
	return Basis(Vector3.UP, -deg_to_rad(turn))


func _process(delta: float) -> void:
	if _taking or _untaken.is_empty():
		return
	_gathered += delta
	var gathered := _gathered > GATHERED_FOR if _next == null else not more_to_come
	if gathered:
		_gathered = 0.0
		_take()


static func is_thin(name_: String) -> bool:
	return name_.get_slice("_", 0) in TOO_THIN


func _take() -> void:
	_taking = true
	var into := album if _next == null else _next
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
		into.thin[into.paints.size()] = true
	for told: Array in [["sheet", all.sheet], ["bright", 1.0 / MapStudio.EXPOSED], ["across", view.x], ["nearer", -MapStudio.away()], ["shows", Vector2(cos(GameView.PITCH), sin(GameView.PITCH))]]:
		paint.set_shader_parameter(told[0], told[1])
	var more := into.known.duplicate()
	for key: Array in all.spots:
		var seen: Rect2 = all.frames[key]
		var size := seen.size * dots
		var corner: Vector2 = all.spots[key] - Vector2(-seen.position.x, seen.end.y) * dots
		var whole := Vector2(all.whole)
		var runs: Vector3 = key[1].z
		var further := runs.dot(MapStudio.away()) / runs.dot(view.x) / cos(GameView.PITCH) if key[0].get_aabb().size.z > LONG else 0.0
		more[key[3]] = PackedFloat32Array([into.paints.size(), -seen.position.x, seen.end.x, seen.end.y, -seen.position.y,
			corner.x / whole.x, corner.y / whole.y, size.x / whole.x, size.y / whole.y, further])
	into.known = more
	into.paints.append(paint)
	lots += 1
	_taking = false
	if into == album:
		_lots_here += 1
		if _lots_here > MOST_LOTS and _next == null:
			_next = Album.new()
			_untaken.assign(_asked.values())
		taken.emit(false)
	elif into == _next and _untaken.is_empty():
		album = _next
		_next = null
		_lots_here = 0
		taken.emit(true)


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


## Takes away what is shown of all chunks but some.
func keep_only(chunks: Array[Vector2i]) -> void:
	for chunk: Vector2i in _shown.keys():
		if chunk not in chunks:
			_clear(chunk)


func _clear(chunk: Vector2i) -> void:
	for old: Node in _shown.get(chunk, []):
		old.queue_free()
	_shown.erase(chunk)


## Shows what `arranged` made of a chunk with the pictures of an album in place of what was shown of it.
func show_chunk(chunk: Vector2i, sheets: Dictionary, from: Album, room: AABB) -> void:
	_clear(chunk)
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
		one.material_override = from.paints[sheet]
		one.custom_aabb = room
		one.layers = MapLayers.THIN if from.thin.has(sheet) else MapLayers.CROWD
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(one)
		now.append(one)
	_shown[chunk] = now
