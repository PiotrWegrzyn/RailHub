class_name MapStops
extends RefCounted
## The buffer stops across the ends of track, models of the Python game (tools/godot/stops.py).

static var _meshes := {}
static var paint: StandardMaterial3D


## Reads them all, on the main thread, before any track is laid.
static func prepare() -> void:
	if paint != null:
		return
	paint = StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	paint.roughness = 1.0
	paint.metallic_specular = 0.1
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://game/map/stops.json"))
	for kind: String in all:
		var told: Dictionary = all[kind]
		var spots := PackedVector3Array()
		var ways := PackedVector3Array()
		var paints := PackedColorArray()
		for i in range(0, told.spots.size(), 3):
			spots.append(Vector3(told.spots[i], told.spots[i + 1], told.spots[i + 2]))
			ways.append(Vector3(told.ways[i], told.ways[i + 1], told.ways[i + 2]))
			paints.append(Color8(told.paints[i], told.paints[i + 1], told.paints[i + 2]))
		# the renderer takes a face to be seen from where its corners run clockwise
		for i in range(0, spots.size(), 3):
			if (spots[i + 1] - spots[i]).cross(spots[i + 2] - spots[i]).dot(ways[i]) > 0.0:
				var spot := spots[i + 1]
				spots[i + 1] = spots[i + 2]
				spots[i + 2] = spot
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = spots
		arrays[Mesh.ARRAY_NORMAL] = ways
		arrays[Mesh.ARRAY_COLOR] = paints
		var made := ArrayMesh.new()
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		made.surface_set_material(0, paint)
		_meshes[kind] = made


## The stops across the ends of a cell's pieces of track as "track_lines" gives them, `up` over their lines, each
## [multimesh, material, layer, whether it throws a shadow].
static func across(pieces: Array, up: float) -> Array:
	var stood := {}
	for piece: Dictionary in pieces:
		for end in 2:
			var stop: String = piece.stops[end]
			if stop == "":
				continue
			for k in int(piece.width):
				var path := PackedFloat32Array(piece.paths[k])
				var last := 0 if end == 0 else path.size() - 3
				var before := 3 if end == 0 else path.size() - 6
				var at := Vector3(path[last], path[last + 2] + up, path[last + 1])
				var out := Vector3(path[last] - path[before], 0.0, path[last + 1] - path[before + 1]).normalized()
				stood.get_or_add(stop, []).append(Transform3D(Basis(out, Vector3.UP, out.cross(Vector3.UP)), at))
	var found := []
	for kind: String in stood:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = _meshes[kind]
		many.instance_count = stood[kind].size()
		for i in many.instance_count:
			many.set_instance_transform(i, stood[kind][i])
		found.append([many, paint, MapLayers.TRACK_BED, true])
	return found
