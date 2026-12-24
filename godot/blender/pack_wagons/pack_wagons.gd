extends SceneTree
## Makes the game's files of the wagons `trains/light_wagons.py` took apart: a body for each kind, what each good has of its
## own, a picture with every wagon's paints in a row, and a list of them all. `wagons.gd` puts them together again.
##
##   godot --headless --path godot/blender/pack_wagons --script res://pack_wagons.gd -- FROM godot/wagons

var to := ""


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var from := args[0].trim_suffix("/") + "/"
	to = args[1].trim_suffix("/") + "/"
	for folder: String in ["bodies", "goods"]:
		DirAccess.make_dir_recursive_absolute(to + folder)
	var kinds := Array(DirAccess.get_files_at(from)).filter(func(f: String) -> bool: return f.ends_with(".json"))
	kinds.sort()
	var list := {}
	var rows := []
	var widest := 0
	for file: String in kinds:
		var kind: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(from + file))
		var bytes := FileAccess.get_file_as_bytes(from + file.trim_suffix(".json") + ".bin")
		_keep({"body": kind.body}, bytes, "bodies/%s.res" % kind.kind)
		var n: String = kind.kind.get_slice("_", kind.kind.get_slice_count("_") - 1)
		for good: String in kind.goods:
			var one: Dictionary = kind.goods[good]
			var name := "%s_%s" % [good, n]
			list[name] = {"good": good, "body": kind.kind, "row": rows.size(), "empty": not one.load.is_empty()}
			rows.append(one.paints)
			widest = maxi(widest, one.paints.size())
			_keep({"marks": one.marks, "load": one.load, "bare": one.get("bare", {})}, bytes, "goods/%s.res" % name)
	var paints := Image.create_empty(2 * widest, rows.size(), false, Image.FORMAT_RGBA8)
	for y in rows.size():
		for k in rows[y].size():
			var told: Array = rows[y][k]
			paints.set_pixel(2 * k, y, _colour(told[0], int(told[1])))
			paints.set_pixel(2 * k + 1, y, _colour(told[2] if told[2] != null else told[0], 255))
	ResourceSaver.save(ImageTexture.create_from_image(paints), to + "paints.res", ResourceSaver.FLAG_COMPRESS)
	FileAccess.open(to + "wagons.json", FileAccess.WRITE).store_string(JSON.stringify(list, "\t", true) + "\n")
	print("PACKED %d wagons on %d bodies, at most %d paints" % [list.size(), kinds.size(), widest])
	quit()


func _colour(rgb: Array, a: int) -> Color:
	return Color8(clampi(roundi(rgb[0]), 0, 255), clampi(roundi(rgb[1]), 0, 255), clampi(roundi(rgb[2]), 0, 255), a)


## Writes meshes, by what they are and which part of it (`load_fine`), as they lie in the graphics card's memory: the
## bytes of each in one piece, and how long the pieces of that are.
func _keep(meshes: Dictionary, bytes: PackedByteArray, path: String) -> void:
	var kept := Resource.new()
	for what: String in meshes:
		for part: String in meshes[what]:
			var surface := _surface(meshes[what][part], bytes, part.begins_with("body"))
			var whole := PackedByteArray()
			var cuts := {}
			for key: String in ["vertex_data", "attribute_data", "index_data"]:
				cuts[key] = surface[key].size()
				whole.append_array(surface[key])
				surface.erase(key)
			var coarser: Array = surface.get("lods", [])
			for k in range(1, coarser.size(), 2):
				whole.append_array(coarser[k])
				coarser[k] = coarser[k].size()
			surface.merge({"cuts": cuts, "long": whole.size(), "packed": whole.compress(FileAccess.COMPRESSION_ZSTD)})
			kept.set_meta("%s_%s" % [what, part], surface)
	ResourceSaver.save(kept, to + path)


## `far` is whether it is seen from afar too, and wants coarser versions of itself.
func _surface(told: Dictionary, bytes: PackedByteArray, far: bool) -> Dictionary:
	var cut := func(key: String) -> PackedByteArray: return bytes.slice(int(told[key][0]), int(told[key][0] + told[key][1]))
	var raw: PackedByteArray = cut.call("colour")
	var colours := PackedColorArray()
	colours.resize(int(told.corners))
	for i in colours.size():
		colours[i] = Color8(raw[4 * i], raw[4 * i + 1], raw[4 * i + 2], raw[4 * i + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = cut.call("at").to_vector3_array()
	arrays[Mesh.ARRAY_NORMAL] = cut.call("normal").to_vector3_array()
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_TEX_UV] = cut.call("spot").to_vector2_array()
	arrays[Mesh.ARRAY_INDEX] = cut.call("triangles").to_int32_array()
	var sorted := SurfaceTool.new()
	sorted.create_from_arrays(arrays)
	sorted.optimize_indices_for_cache()
	var rough := ImporterMesh.new()
	rough.add_surface(Mesh.PRIMITIVE_TRIANGLES, sorted.commit_to_arrays(), [], {}, null, "", Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	if far:
		rough.generate_lods(60.0, 25.0, [])
	return rough.get_mesh().get("_surfaces")[0]
