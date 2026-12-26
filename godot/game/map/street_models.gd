class_name StreetModels
extends RefCounted
## The things that stand in gardens, squares and streets and go along them, each look of a kind a mesh of its own
## under a name such as "well_0".

## The models they come in, each with a picture of its own or painted by its own colours.
const FROM: Array[String] = ["things", "street_things", "farm_things", "camp_things", "sheep_things", "pig_things", "mink_things", "crop_things", "grove_things", "hot_things", "tropic_things", "teak_things", "potato_things", "orchard_things"]

static var _meshes := {}
static var _paints := {}
static var _asked := false


## Begins reading them on another thread.
static func ask() -> void:
	if _asked:
		return
	_asked = true
	for one in FROM:
		if ResourceLoader.exists(_path(one)):
			ResourceLoader.load_threaded_request(_path(one), "", true)


## Whether they are there to be stood.
static func ready() -> bool:
	if not _meshes.is_empty():
		return true
	ask()
	for one in FROM:
		if ResourceLoader.exists(_path(one)) and ResourceLoader.load_threaded_get_status(_path(one)) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	for one in FROM:
		if ResourceLoader.exists(_path(one)):
			_read(one)
	return true


static func names() -> Array:
	return _meshes.keys()


## Its mesh, or null where there is none by that name. One painted over has the number of its colour after its name.
static func mesh(name: String) -> Mesh:
	return _meshes.get(name.get_slice(StreetWorks.PAINTED, 0))


## What it is painted with, or null where it has paint of its own.
static func paint(name: String) -> Material:
	if not _paints.has(name):
		var painted: StandardMaterial3D = _paints[name.get_slice(StreetWorks.PAINTED, 0)].duplicate()
		painted.albedo_color = Color.WHITE.lerp(StreetWorks.PAINTS[int(name.get_slice(StreetWorks.PAINTED, 1))], 0.8)
		_paints[name] = painted
	return _paints[name]


static func _path(one: String) -> String:
	return "res://models/%s.glb" % one


static func _read(one: String) -> void:
	var picture := "res://textures/%s.webp" % one
	var worn: StandardMaterial3D = null
	if ResourceLoader.exists(picture):
		worn = StandardMaterial3D.new()
		worn.vertex_color_use_as_albedo = true
		worn.vertex_color_is_srgb = true
		worn.albedo_texture = load(picture)
		worn.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		worn.roughness = 1.0
	var scene: Node = (ResourceLoader.load_threaded_get(_path(one)) as PackedScene).instantiate()
	for part in scene.find_children("*", "MeshInstance3D", true, false):
		_meshes[String(part.name)] = part.mesh
		_paints[String(part.name)] = worn
	scene.free()
