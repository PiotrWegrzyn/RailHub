class_name Wagons
extends RefCounted
## Every good's wagon of every age, and the coaches, put together out of what `blender/pack_wagons/` keeps in `wagons/`: a
## body that many goods share, painted for this one, its letters and its picture and, in a full one, its load. A wagon goes
## by the name its model would have, `car_coal_5` or `car_coal_5_empty`.

const FOLDER := "res://wagons/"
const SHADER := preload("res://shaders/wagon.gdshader")

static var _told: Variant = null
static var _paints: Texture2D
static var _made := {}
static var _window := StandardMaterial3D.new()


static func has(name: String) -> bool:
	return not _wagon(name).is_empty()


## The mesh of a wagon, its `body` or its small parts, `fine`.
static func mesh(name: String, part := "body") -> Mesh:
	if not _made.has(name):
		var told := _wagon(name)
		_made[name] = {} if told.is_empty() else _put_together(name.trim_prefix("car_").trim_suffix("_empty"), told, not name.ends_with("_empty"))
	return _made[name].get(part)


static func _wagon(name: String) -> Dictionary:
	if _told == null:
		_told = {}
		if not FileAccess.file_exists(FOLDER + "wagons.json"):
			return {}
		_told = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "wagons.json"))
		_paints = load(FOLDER + "paints.res")
		_window.vertex_color_use_as_albedo = true
		_window.vertex_color_is_srgb = true
		_window.albedo_color.a = 0.36
		_window.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_window.cull_mode = BaseMaterial3D.CULL_DISABLED
		_window.roughness = 0.06
	var told: Dictionary = _told.get(name.trim_prefix("car_").trim_suffix("_empty"), {}) if name.begins_with("car_") else {}
	return {} if name.ends_with("_empty") and not told.get("empty", false) else told


static func _put_together(name: String, told: Dictionary, full: bool) -> Dictionary:
	var paint := ShaderMaterial.new()
	paint.shader = SHADER
	paint.set_shader_parameter("paints", _paints)
	paint.set_shader_parameter("row", int(told.row))
	var picture := "res://textures/goods/%s.webp" % told.good
	if ResourceLoader.exists(picture):
		paint.set_shader_parameter("picture", load(picture))
	var body: Resource = load(FOLDER + "bodies/%s.res" % told.body)
	var own: Resource = load(FOLDER + "goods/%s.res" % name)
	var out := {}
	for part: String in ["body", "fine"]:
		var surfaces := []
		var paints := []
		for from: Array in [[body, "body"], [own, "marks"], [own, "load" if full else "bare"]]:
			for end: String in ["", "_window"]:
				var key: String = from[1] + "_" + part + end
				if from[0].has_meta(key):
					surfaces.append(_unpacked(from[0].get_meta(key)))
					paints.append(paint if end.is_empty() else _window)
		if surfaces.is_empty():
			continue
		var whole := ArrayMesh.new()
		whole.set("_surfaces", surfaces)
		for i in paints.size():
			whole.surface_set_material(i, paints[i])
		out[part] = whole
	return out


## A mesh as the graphics card takes it, out of the one piece its bytes were packed in.
static func _unpacked(kept: Dictionary) -> Dictionary:
	var surface := kept.duplicate(true)
	var whole: PackedByteArray = kept.packed.decompress(kept.long, FileAccess.COMPRESSION_ZSTD)
	var at := 0
	for key: String in ["vertex_data", "attribute_data", "index_data"]:
		surface[key] = whole.slice(at, at + int(kept.cuts[key]))
		at += int(kept.cuts[key])
	var coarser: Array = surface.get("lods", [])
	for k in range(1, coarser.size(), 2):
		var long: int = coarser[k]
		coarser[k] = whole.slice(at, at + long)
		at += long
	for key: String in ["cuts", "long", "packed"]:
		surface.erase(key)
	return surface
