class_name MapFarms
extends RefCounted
## The farms of the previous game but for wheat fields and orchards, which are the map's own (MapWheat, MapOrchard): each with a
## farmstead of its own in the corner at the back of its cell, or filling that with its animals, and before it what it grows.
## The models and where their buildings stand come from godot/blender/list_buildings.py, the crops from build_crops.py.

const GROUND: Shader = preload("res://game/map/farm_ground.gdshader")
const OVER_GROUND := 0.05
## How far short of the yard of its farmstead a field ends, in metres.
const HEADLAND := 10.2
## The two ways along the sides of the cell that meet behind a farmstead.
const ALONG: Array[Vector2] = [Vector2(0.8660254, -0.5), Vector2(0.0, 1.0)]
## How far inside the sides of its cell all of a farmstead keeps, as a share.
const WITHIN := 1.12


## Circles over the buildings of a farmstead whose yard lies there from the middle of its cell: the x and y of the middle of each
## and how far it reaches.
static func feet(stead: Dictionary, at: Vector3) -> PackedVector3Array:
	var found := PackedVector3Array()
	for one: Vector3 in stead.feet:
		found.append(Vector3(at.x + one.x, at.z + one.y, one.z))
	return found


## Where the yard of a farmstead lies from the middle of its cell: in the corner at the back, or along one of the two sides that
## meet there, where the least of it is in a minor river or on track.
static func stands(land: MapLand, i: int, stead: Dictionary, lines: Array[PackedVector2Array], off_track: float) -> Vector3:
	var best: Vector3 = stead.at
	if stead.fills or land.streams[i] == 0 and lines.is_empty():
		return best
	var yard := feet(stead, stead.at)
	var brooks := land.brooks_of(i)
	var least := INF
	for step: float in [0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0]:
		for way in ALONG:
			var by := way * step
			var bad := step * 0.02
			for one in yard:
				var at := Vector2(one.x, one.y) + by
				if not Geometry2D.is_point_in_polygon(at * WITHIN, land.corners):
					bad += 4.0
				for pair: Array in brooks:
					var room := INF
					for n in pair[0].size():
						room = minf(room, at.distance_to((pair[0][n] + pair[1][n]) / 2.0))
					bad += maxf(one.z + MapLand.STREAM_WIDE + 1.0 - room, 0.0)
				for line in lines:
					var room := INF
					for place in line:
						room = minf(room, at.distance_to(place - land.centres[i]))
					bad += 3.0 * maxf(one.z + off_track - room, 0.0)
			if bad < least:
				least = bad
				best = stead.at + Vector3(by.x, 0.0, by.y)
	return best


## What a farm is made of but for its farmstead, whose yard lies at `yard`, in a cell of which `room` is free of streets and water
## and `through` runs through it: its "ground", what keeps the meadow off ("kept"), and what grows there in "rows", or as "trees"
## with their "shade". `look`: what grows and on what (MapKinds.FIELDS); `way`: along which of MapCrops.WAYS its rows run.
static func field(look: Dictionary, grown: Dictionary, stead: Dictionary, yard: Vector3, way: int, room: PackedVector2Array, through: Array[PackedVector2Array]) -> Dictionary:
	var outline := room
	if not stead.fills:
		var back := Vector2(stead.at.x, stead.at.z)
		var edge := back.normalized() * (back.length() - HEADLAND)
		var along := back.normalized().orthogonal() * 200.0
		outline = Geometry2D.intersect_polygons(outline, PackedVector2Array([edge + along, edge - along, edge - along - back * 8.0, edge + along - back * 8.0]))[0]
	var lands: Array[PackedVector2Array] = [outline]
	for strip in through:
		var left: Array[PackedVector2Array] = []
		for one in lands:
			left.append_array(Geometry2D.clip_polygons(one, strip))
		lands = left
	var paint := ShaderMaterial.new()
	paint.shader = GROUND
	# under all else that is see-through, such as what the map marks
	paint.render_priority = -1
	paint.set_shader_parameter("crop", Color.html(look.crop))
	paint.set_shader_parameter("soil", Color.html(look.soil))
	paint.set_shader_parameter("apart", grown.apart if grown.has("row") else 0.0)
	paint.set_shader_parameter("covers", look.get("covers", 0.6))
	paint.set_shader_parameter("ridged", float(grown.row.get("ridged", 0.0)) / float(grown.apart) if grown.has("row") else 0.0)
	paint.set_shader_parameter("along", MapCrops.WAYS[way])
	paint.set_shader_parameter("sown", 0.0 if grown.is_empty() else 1.0)
	paint.set_shader_parameter("edges", _edges(outline))
	paint.set_shader_parameter("sides", outline.size())
	var ground := _flat(lands, paint)
	var made := {"ground": ground, "kept": ground}
	# what grows keeps clear of a farmstead that had to move out of its corner into the field
	var clear := feet(stead, yard) if yard != stead.at else PackedVector3Array()
	if grown.has("row"):
		made.rows = MapCrops.rows(lands, grown, way, clear)
	elif not grown.is_empty():
		var trees := MapCrops.plants(lands, grown, clear)
		if trees.mesh != null:
			made.trees = trees.mesh
			made.shade = MapWoods.crown_shade(trees.shades)
	return made


## The sides of an outline that bends in nowhere: which way each faces and how far that way it lies.
static func _edges(outline: PackedVector2Array) -> PackedVector3Array:
	var found := PackedVector3Array()
	var middle := Vector2.ZERO
	for corner in outline:
		middle += corner / outline.size()
	for k in outline.size():
		var a := outline[k]
		var out := (outline[(k + 1) % outline.size()] - a).orthogonal().normalized()
		if out.dot(a - middle) < 0.0:
			out = -out
		found.append(Vector3(out.x, out.y, a.dot(out)))
	found.resize(16)
	return found


static func _flat(outlines: Array[PackedVector2Array], paint: Material) -> ArrayMesh:
	var verts := PackedVector3Array()
	var index := PackedInt32Array()
	for outline in outlines:
		var first := verts.size()
		for corner in outline:
			verts.append(Vector3(corner.x, OVER_GROUND, corner.y))
		for k in Geometry2D.triangulate_polygon(outline):
			index.append(first + k)
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	uvs.resize(verts.size())
	var mesh := MapLand._mesh(verts, up, uvs, index)
	mesh.surface_set_material(0, paint)
	return mesh
