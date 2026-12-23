extends RefCounted
## What of a model can be seen at all. The camera never turns and neither does the sun, so most of what a model is made of never shows, and
## blender/seen.py found out what does. A model is cut down to that here: one mesh is what the camera sees and throws no shade, and one is
## what the sun sees and only throws the shade. The picture stays as it was. A model that has changed since is drawn whole.

const FILE := "res://models/seen.bin"
## How far off a metre's end may lie, in metres, for a way to count as the same.
const ALIKE := 0.001
var told := {}
var stretches := PackedByteArray()
var held := {}
var same := {}
var cut := {}
var to_build := []


## A mesh that is only what it is told to be, so that a SurfaceTool takes it in without asking the graphics card for it.
class Part:
	extends Mesh
	var arrays := []

	func _get_surface_count() -> int:
		return 1

	func _surface_get_primitive_type(_index: int) -> int:
		return Mesh.PRIMITIVE_TRIANGLES

	func _surface_get_format(_index: int) -> int:
		var format := 0
		for k in arrays.size():
			if arrays[k] != null:
				format |= 1 << k
		return format

	func _surface_get_arrays(_index: int) -> Array:
		return arrays

	func _surface_get_array_len(_index: int) -> int:
		return arrays[Mesh.ARRAY_VERTEX].size()

	func _surface_get_array_index_len(_index: int) -> int:
		return arrays[Mesh.ARRAY_INDEX].size()

	func _surface_get_blend_shape_arrays(_index: int) -> Array[Array]:
		return []

	func _surface_get_lods(_index: int) -> Dictionary:
		return {}

	func _surface_get_material(_index: int) -> Material:
		return null

	func _get_blend_shape_count() -> int:
		return 0

	func _get_aabb() -> AABB:
		return AABB()


func _init() -> void:
	var file := FileAccess.open(FILE, FileAccess.READ)
	if file == null:
		return
	var head := file.get_32()
	var long := file.get_32()
	told = JSON.parse_string(file.get_buffer(head).get_string_from_utf8())
	stretches = file.get_buffer(file.get_length() - file.get_position()).decompress(long, FileAccess.COMPRESSION_DEFLATE)


## Nothing is known of what shows from elsewhere or under another sun, and then all is drawn whole.
func look(from: Vector3, sun: Vector3) -> void:
	if told.is_empty():
		return
	for pair: Array in [[from, told.camera], [sun, told.sun]]:
		if (pair[0] as Vector3).normalized().distance_to(Vector3(pair[1][0], pair[1][1], pair[1][2])) > ALIKE:
			told = {}
			return


## A model's body as the camera sees it, what throws its shade and its fine details, for a model facing one of the four ways it was looked
## at from; nothing for any other. They are empty until `build`.
func model(name: String, where: Transform3D, body: Mesh, fine: Mesh) -> Array[Mesh]:
	if not told.get("models", {}).has(name):
		return []
	var way := -1
	for k: int in told.facing.size():
		var turn := Basis(Vector3.UP, deg_to_rad(told.facing[k]))
		if [Vector3.RIGHT, Vector3.UP, Vector3.BACK].all(func(v: Vector3) -> bool: return (where.basis * v).distance_to(turn * v) < ALIKE):
			way = k
	if way < 0 or not _unchanged(name + "/body", body) or fine != null and not _unchanged(name + "/fine", fine):
		return []
	var key := "%s %d" % [name, way]
	if not cut.has(key):
		var shows: Dictionary = told.models[name]
		var made: Array[Mesh] = [_cut(body, shows.body[way]), _cut(body, shows.shade[way], true)]
		if fine != null:
			made.append(_cut(fine, shows.fine[way]))
		cut[key] = made
	return cut[key]


## Where it is told what shows of each thing of a district, first to the camera and then to the sun; nothing if any of it has changed.
func district(one: Dictionary, file: String, things: Dictionary, models: Callable) -> Array:
	if told.is_empty() or told.layouts.get(file) != FileAccess.get_md5("res://" + file):
		return []
	for thing: Array in one.things:
		if not things.has(thing[0]) or not _unchanged("things/" + thing[0], things[thing[0]]):
			return []
	for home: Array in one.homes:
		if not _unchanged(home[0] + "/body", models.call(home[0])):
			return []
	return told.districts.get(one.name, [])


## A mesh read back from the graphics card, once, as that is slow. Only the main thread may do it: others find here what it has read.
func hold(mesh: Mesh) -> Array:
	if not held.has(mesh):
		held[mesh] = range(mesh.get_surface_count()).map(mesh.surface_get_arrays)
	return held[mesh]


## As much of a thing's mesh as shows, all of it if it is not told where, or no more than the shape of it.
func part(mesh: Mesh, at: int, shape := false) -> Part:
	var some := Part.new()
	some.arrays = held[mesh][0] if at < 0 else _taken(held[mesh][0], at, shape)
	return some


func _cut(mesh: Mesh, at: Array, shape := false) -> Mesh:
	var made := ArrayMesh.new()
	for k in mesh.get_surface_count():
		var look := mesh.surface_get_material(k)
		var clear: bool = look is BaseMaterial3D and look.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
		to_build.append([made, hold(mesh)[k], at[k], shape and not clear, look])
	return made


## Fills the models cut so far.
func build() -> void:
	var made := on_threads(to_build.size(), func(k: int) -> Array:
		var arrays := _taken(to_build[k][1], to_build[k][2], to_build[k][3])
		if arrays[Mesh.ARRAY_INDEX].is_empty():
			return []
		var st := SurfaceTool.new()
		st.create_from_arrays(arrays)
		tidy(st)
		return st.commit_to_arrays())
	for k in made.size():
		if not made[k].is_empty():
			var mesh: ArrayMesh = to_build[k][0]
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, made[k])
			mesh.surface_set_material(mesh.get_surface_count() - 1, to_build[k][4])
	to_build.clear()
	held.clear()


## What `make` gives for every number up to `count`, worked out on as many threads as there are.
func on_threads(count: int, make: Callable) -> Array:
	var made := []
	made.resize(count)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(func(k: int) -> void: made[k] = make.call(k), count))
	return made


## Leaves out the corners that no triangle has any more.
func tidy(st: SurfaceTool) -> void:
	st.deindex()
	st.index()


func _taken(arrays: Array, at: int, shape: bool) -> Array:
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var some := PackedInt32Array()
	var from := 0
	for k in stretches.decode_u32(at):
		from += 3 * stretches.decode_u16(at + 4 + 4 * k)
		var to := from + 3 * stretches.decode_u16(at + 6 + 4 * k)
		some.append_array(index.slice(from, to))
		from = to
	var taken := arrays.duplicate()
	if shape:
		taken.fill(null)
		taken[Mesh.ARRAY_VERTEX] = arrays[Mesh.ARRAY_VERTEX]
	taken[Mesh.ARRAY_INDEX] = some
	return taken


func _unchanged(key: String, mesh: Mesh) -> bool:
	if not same.has(key):
		var marks: Array = told.marks.get(key, [])
		var is_same := marks.size() == mesh.get_surface_count()
		for k in marks.size() if is_same else 0:
			var arrays: Array = hold(mesh)[k]
			is_same = is_same and hash([arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_INDEX]]) == int(marks[k])
		if not is_same:
			push_warning("%s has changed since blender/seen.py looked at it: it is drawn whole" % key)
		same[key] = is_same
	return same[key]
