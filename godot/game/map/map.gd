extends Node3D
## The first, plain picture of the map: cells in the colour of their land, track as grey bands, and a box
## with its name on it for everything built. It asks the core and knows nothing of hexagons itself.

const LANDS := {
	"sea": Color(0.16, 0.3, 0.42), "lake": Color(0.22, 0.4, 0.5), "river": Color(0.25, 0.44, 0.54),
	"barren": Color(0.62, 0.57, 0.42), "grass": Color(0.42, 0.52, 0.25), "forest": Color(0.2, 0.33, 0.15),
	"hills": Color(0.5, 0.53, 0.28), "mountains": Color(0.48, 0.46, 0.43),
}
const TRACK_WIDTHS := {"single": 5.0, "double": 10.0, "quadruple": 20.0}
## Up to how many metres of picture the names show.
const NAMES_TO := 700.0

var view: GameView
var _ground := MeshInstance3D.new()
var _track := MeshInstance3D.new()
var _boxes := MultiMeshInstance3D.new()
var _names := Node3D.new()
var _land_seen := -1
var _built_seen := -1


func _ready() -> void:
	_light()
	view = GameView.new()
	add_child(view)
	for part in [_ground, _track, _boxes, _names]:
		add_child(part)
	var flags: Dictionary = get_parent().get("flags") if get_parent().get("flags") != null else {}
	var stations: Array = Core.ask("built").filter(func(one: Dictionary) -> bool: return one.what == "station")
	var at: Vector2i = stations[0].cell if not stations.is_empty() else Vector2i(50, 50)
	if flags.has("at"):
		var both: PackedStringArray = flags.at.split(",")
		at = Vector2i(int(both[0]), int(both[1]))
	view.jump(Core.place(at), float(flags.get("metres", "900")))


func _process(_delta: float) -> void:
	var now: Dictionary = Core.ask("versions")
	if now.land != _land_seen:
		_land_seen = now.land
		_draw_ground()
	if now.built != _built_seen:
		_built_seen = now.built
		_draw_built()
	_names.visible = view.size < NAMES_TO


func _light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.1, 0.13, 0.15)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.82, 0.9)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.96, 0.9)
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	sun.rotation = Vector3(deg_to_rad(-50.0), deg_to_rad(5.0), 0.0)


func _draw_ground() -> void:
	var land := Core.land()
	var layers: Dictionary = land.layers
	var corners := Core.points("corners")
	var verts := PackedVector3Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()
	var sides := corners.size()
	for i in int(land.grid.rows) * int(land.grid.cols):
		var middle := Vector2(land.centres[2 * i], land.centres[2 * i + 1])
		var colour := _colour(layers, i)
		if land.locked != null and land.locked[i] != 0:
			colour = colour.darkened(0.55)
		colour = colour.lightened(0.04 * float(i % 3)).srgb_to_linear()
		var first := verts.size()
		for corner in corners:
			var at := (middle + corner * 0.985) * Core.METRES
			verts.append(Vector3(at.x, 0.0, at.y))
			colours.append(colour)
		for k in range(1, sides - 1):
			index.append_array([first, first + k, first + k + 1])
	_ground.mesh = _mesh(verts, colours, index)
	_ground.material_override = _paint()


func _colour(layers: Dictionary, i: int) -> Color:
	var terrain: int = layers.terrain[i]
	if terrain != 0:
		return LANDS[["", "sea", "lake", "river"][terrain]]
	var relief: int = layers.relief[i]
	if relief == 2:
		return LANDS.mountains
	var plants: Color = LANDS[["barren", "grass", "forest"][layers.vegetation[i]]]
	return plants.lerp(LANDS.hills, 0.5) if relief == 1 else plants


func _draw_built() -> void:
	for old in _names.get_children():
		old.queue_free()
	var verts := PackedVector3Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()
	# Half way to the cell beyond each track point: a corner's track runs on between the two cells beside it.
	var points := Core.points("track_steps")
	for i in points.size():
		points[i] *= 0.5
	var boxes: Array[Transform3D] = []
	var paints: Array[Color] = []
	var taken := {}
	for one: Dictionary in Core.ask("built"):
		match one.what:
			"track":
				_band(verts, colours, index, one.cell, points[one.ends[0]], points[one.ends[1]], TRACK_WIDTHS[one.width])
			"station":
				_box(boxes, paints, one.cell, Vector2.ZERO, Vector3(34, 7, 34), Color(0.62, 0.3, 0.22), "station")
			"annex":
				_box(boxes, paints, one.cell, Vector2.ZERO, Vector3(30, 7, 30), Color(0.45, 0.4, 0.38), one.facility)
			"building":
				_building(boxes, paints, taken, one)
	_track.mesh = _mesh(verts, colours, index) if not verts.is_empty() else null
	_track.material_override = _paint()
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	var cube := BoxMesh.new()
	cube.material = _paint()
	many.mesh = cube
	many.instance_count = boxes.size()
	for i in boxes.size():
		many.set_instance_transform(i, boxes[i])
		many.set_instance_color(i, paints[i])
	_boxes.multimesh = many


## A building takes as many sixths of its cell as its space, each lying a quarter of the way out.
func _building(boxes: Array[Transform3D], paints: Array[Color], taken: Dictionary, one: Dictionary) -> void:
	var space: int = one.get("space", 1)
	var first: int = taken.get(one.cell, 0)
	taken[one.cell] = first + space
	var paint := Color.from_hsv(absf(float(hash(one.kind) % 997)) / 997.0, 0.35, 0.72)
	if space >= 6:
		_box(boxes, paints, one.cell, Vector2.ZERO, Vector3(44, 3, 44), paint, one.kind)
		return
	var angle := TAU * (first + space / 2.0) / 6.0
	var out := Vector2.from_angle(angle) * 0.27 * Core.METRES
	var wide := 11.0 * sqrt(float(space))
	_box(boxes, paints, one.cell, out, Vector3(wide, 5.0 + 2.0 * space, wide), paint, one.kind)


func _box(boxes: Array[Transform3D], paints: Array[Color], cell: Vector2i, off: Vector2, box: Vector3, paint: Color, name_on_it: String) -> void:
	var at := Core.place(cell) + Vector3(off.x, box.y / 2.0, off.y)
	boxes.append(Transform3D(Basis.from_scale(box), at))
	paints.append(paint)
	var label := Label3D.new()
	label.text = name_on_it
	label.pixel_size = 0.12
	label.font_size = 48
	label.outline_size = 12
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.position = at + Vector3(0, box.y / 2.0 + 3.0, 0)
	_names.add_child(label)


func _band(verts: PackedVector3Array, colours: PackedColorArray, index: PackedInt32Array, cell: Vector2i, from: Vector2, to: Vector2, wide: float) -> void:
	var middle := Core.centre(cell)
	const STEPS := 6
	for i in STEPS + 1:
		var t := float(i) / STEPS
		var at := from.bezier_interpolate(from * 0.4, to * 0.4, to, t)
		var way := from.bezier_derivative(from * 0.4, to * 0.4, to, t).normalized().orthogonal()
		for side: float in [-1.0, 1.0]:
			var spot := (middle + at) * Core.METRES + way * side * wide / 2.0
			verts.append(Vector3(spot.x, 0.4, spot.y))
			colours.append(Color(0.3, 0.27, 0.24).srgb_to_linear())
		if i > 0:
			var n := verts.size()
			index.append_array([n - 4, n - 3, n - 2, n - 3, n - 1, n - 2])


func _mesh(verts: PackedVector3Array, colours: PackedColorArray, index: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_INDEX] = index
	var normals := PackedVector3Array()
	normals.resize(verts.size())
	normals.fill(Vector3.UP)
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _paint() -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true
	paint.roughness = 1.0
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	return paint
