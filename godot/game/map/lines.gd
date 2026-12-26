class_name MapLines
extends MapThings
## The track of the map. Each way it runs through a cell is laid once, on a thread of its own, and stood
## in every cell where it runs so, once it comes into view; till then and from far off a plain band shows it.
## One of these holds what has rails, another the guideways of maglevs.

const TrackModel := preload("res://game/map/track_model.gd")
const GuidewayModel := preload("res://game/map/guideway_model.gd")
const BAND: Shader = preload("res://game/map/band.gdshader")
## For how many microseconds of each frame what is laid is stood in its cells.
const STOOD_FOR := 3000

## What is laid where: {cell: shape}, the parts of each shape, and the lines of each cell. The cells are those of the
## railway (Core.fine): on squares small squares, kept by the cell of the map each lies in too.
var lines := {}
var _in_home := {}
var _shape_of := {}
var _parts := {}
var _bands := {}
## The cells each shape still has to be stood in once it is laid.
var _unstood := {}
var _guided := false
var _land: MapLand
## The shapes asked to be laid, and those next, the nearest last.
var _asked := {}
var _wanted := {}
var _order := []
## Whether some track may still be laid ahead.
var _ahead := false
## The look trial's code lays track, which is not all safe to run on two threads at once.
var _jobs := MapJobs.new(1, "track")
var _band := ShaderMaterial.new()
var _bed := ShaderMaterial.new()
var _stone := StandardMaterial3D.new()
var _hollow := StandardMaterial3D.new()


func _init(guided := false) -> void:
	_guided = guided
	TrackModel.dress()
	GuidewayModel.prepare()
	MapStops.prepare()
	_band.shader = BAND
	_band.render_priority = 3
	_bed.shader = BAND
	_bed.render_priority = 2
	_bed.set_shader_parameter("colour", Color(0.62, 0.57, 0.48))
	_bed.set_shader_parameter("near_colour", Color(0.45, 0.41, 0.35))
	_bed.set_shader_parameter("more", 1.0)
	_bed.set_shader_parameter("wider", 0.9)
	if guided:
		_band.set_shader_parameter("colour", Color(0.58, 0.58, 0.57))
		_band.set_shader_parameter("near_colour", Color(0.72, 0.71, 0.69))
	_stone.albedo_color = Color(0.56, 0.53, 0.48)
	_stone.roughness = 1.0
	_hollow.albedo_color = Color(0.03, 0.03, 0.03)
	_hollow.roughness = 1.0


## The cells of the railway with track of this in a cell of the map.
func laid_in(cell: Vector2i) -> Array:
	return _in_home.get(cell, {}).keys() if Core.fine() > 1 else [cell] if lines.has(cell) else []


## The lines of a cell of the map, each piece with where the middle of its own cell lies on the plain: [middle, piece].
func lines_in(cell: Vector2i) -> Array:
	var found := []
	for one: Vector2i in laid_in(cell):
		var middle := _middle(one)
		for piece: Dictionary in lines[one]:
			found.append([middle, piece])
	return found


func grassless_in(cell: Vector2i) -> Array:
	if Core.fine() == 1:
		return grassless.get(cell, [])
	var found := []
	for one: Vector2i in laid_in(cell):
		found.append_array(grassless.get(one, []))
	return found


## The middles of the tracks through a cell of the map and through those beside it, on the plain, a spot at least every
## few metres.
func near(cell: Vector2i) -> Array[PackedVector2Array]:
	const EVERY := 3.0
	var found: Array[PackedVector2Array] = []
	var i := _land.index_of(cell)
	var around: Array[Vector2i] = [cell]
	for k in range(i * _land.sides, (i + 1) * _land.sides):
		if _land.beside[k] >= 0:
			around.append(_land.cell_of(_land.beside[k]))
	var cells: Array[Vector2i] = []
	for home in around:
		cells.append_array(laid_in(home))
	for one in cells:
		for piece: Dictionary in lines.get(one, []):
			if piece.bed == "tunnel":
				continue
			var middle := _middle(one)
			for path: Array in piece.paths:
				var line := PackedVector2Array()
				for n in range(0, path.size(), 3):
					var spot := middle + Vector2(path[n], path[n + 1])
					if not line.is_empty():
						var from := line[-1]
						for step in range(1, ceili(from.distance_to(spot) / EVERY)):
							line.append(from.move_toward(spot, step * EVERY))
					line.append(spot)
				found.append(line)
	return found


## Takes up whatever another has laid already, and the other way round.
func share(other: MapLines) -> void:
	_parts = other._parts


## Lets the banks of the track run out into the ground of its land.
func dress(land: MapLand) -> void:
	_land = land
	for one: String in ["ballast", "ballast_in_wood", "ballast_in_town"]:
		TrackModel.shared[one].set_shader_parameter("rough", land.ground.get_shader_parameter("rough"))


func _paint_in(cell: Vector2i, paint: Material) -> Material:
	if grey and paint == TrackModel.shared.ballast:
		return TrackModel.shared.ballast_in_town
	if _land == null or paint != TrackModel.shared.ballast:
		return paint
	var i := _land.index_of(Core.home(cell))
	return TrackModel.shared.ballast_in_town if _land.streets[i] != 0 else TrackModel.shared.ballast_in_wood if _land.lands[i].r > 0.5 else paint


## Planned track shows through trees, crops and buildings, which make way for it: first its bed, then sleepers and rails.
func _over(material: Material) -> int:
	if material in [_bed, TrackModel.shared.ballast_in_town]:
		return MapGrey.BED
	if material in [TrackModel.shared.rail, TrackModel.shared.rail_line, TrackModel.shared.head, TrackModel.shared.mast]:
		return MapGrey.RAILS
	return MapGrey.SLEEPERS


## Lays a cell's track anew as what grows round it changed.
func paint(cell: Vector2i) -> void:
	if lines.has(cell):
		lay({"cell": cell, "shape": _shape_of[cell], "pieces": lines[cell]})


## Has the ballast of all track run out into the meadow as that lies.
func lie_on(meadow: Texture2D) -> void:
	for name_: String in ["ballast", "ballast_in_wood", "ballast_in_town"]:
		TrackModel.shared[name_].set_shader_parameter("meadow_lie", meadow)
		TrackModel.shared[name_].set_shader_parameter("rough", MapLook.noise())


func forget(cell: Vector2i) -> void:
	clear(cell)
	if lines.has(cell) and Core.fine() > 1:
		var home := Core.home(cell)
		_in_home[home].erase(cell)
		if _in_home[home].is_empty():
			_in_home.erase(home)
	lines.erase(cell)
	_shape_of.erase(cell)
	_bands.erase(cell)
	for shape: String in _unstood:
		_unstood[shape].erase(cell)


## Lays a cell's track as the core's "track_lines" gives it.
func lay(one: Dictionary) -> void:
	var cell: Vector2i = one.cell
	forget(cell)
	lines[cell] = one.pieces
	if Core.fine() > 1:
		_in_home.get_or_add(Core.home(cell), {})[cell] = true
	var where := Transform3D(Basis.IDENTITY, Core.rail_place(cell))
	var shape: String = one.shape
	_shape_of[cell] = shape
	var laid := _parts.has(shape)
	_ahead = _ahead or not laid
	var band := _band_of(one.pieces)
	for paint: Material in [_bed, _band]:
		var shown := put(cell, band, where, MapLayers.TRACK_BAND if laid else MapLayers.TRACK_BAND | MapLayers.TRACK_BED, false, paint)
		_bands.get_or_add(cell, []).append(shown)
	for piece: Dictionary in one.pieces:
		if piece.bed == "tunnel":
			_portals(cell, where, piece)
	if laid:
		_stand(cell, shape)
	else:
		_unstood.get_or_add(shape, []).append(cell)


## Lays what is not laid yet of the track in a part of the map, in metres, the nearest to its middle first.
func look_at_part(part: Rect2) -> void:
	_wanted.clear()
	var middle := part.get_center()
	var far := {}
	for shape: String in _unstood:
		if _parts.has(shape) or _asked.has(shape):
			continue
		for cell: Vector2i in _unstood[shape]:
			var at := _middle(cell)
			if part.has_point(at) and at.distance_to(middle) < far.get(shape, INF):
				far[shape] = at.distance_to(middle)
				_wanted[shape] = lines[cell]
	_order = _wanted.keys()
	_order.sort_custom(func(a: String, b: String) -> bool: return far[a] > far[b])


## Where the middle of a cell lies on the plain, in metres.
func _middle(cell: Vector2i) -> Vector2:
	if Core.fine() > 1:
		return Core.rail_centre(cell) * Core.METRES
	return Core.centre(cell) * Core.METRES if _land == null else _land.centres[_land.index_of(cell)]


func _ask(shape: String, pieces: Array) -> void:
	_asked[shape] = true
	_jobs.start(_lay_shape.bind(shape, pieces))


## While there is nothing else to do lays what has not been looked at yet, one shape after another.
func _lay_ahead() -> void:
	for shape: String in _unstood:
		if not _parts.has(shape) and not _asked.has(shape) and not _unstood[shape].is_empty():
			_ask(shape, lines[_unstood[shape][0]])
			return
	_ahead = false


func _lay_shape(shape: String, pieces: Array) -> Array:
	if _guided:
		return [shape, GuidewayModel.parts(pieces)]
	var model := TrackModel.new()
	model.lay_cell(pieces)
	var parts := model.parts()
	model.free()
	return [shape, parts]


func _stand(cell: Vector2i, shape: String) -> void:
	for band: RID in _bands[cell]:
		RenderingServer.instance_set_layer_mask(band, MapLayers.TRACK_BAND)
	var where := Transform3D(Basis.IDENTITY, Core.rail_place(cell))
	for part: Array in _parts[shape]:
		put(cell, part[0], where, part[2], part[3], _paint_in(cell, part[1]))


func _process(_delta: float) -> void:
	while not _order.is_empty() and _jobs.room() > 0:
		var next: String = _order.pop_back()
		_ask(next, _wanted[next])
	if _ahead and _order.is_empty() and MapJobs.under_way == 0:
		_lay_ahead()
	if _jobs.busy():
		for one: Array in _jobs.taken():
			_parts[one[0]] = one[1]
	# what another laid is stood here too
	var began := Time.get_ticks_usec()
	for shape: String in _unstood.keys():
		if not _parts.has(shape):
			continue
		while not _unstood[shape].is_empty():
			if Time.get_ticks_usec() - began > STOOD_FOR:
				return
			_stand(_unstood[shape].pop_back(), shape)
		_unstood.erase(shape)


## Whether all the track in a part of the map, in metres, stands.
func done(part: Rect2) -> bool:
	for shape: String in _unstood:
		if _unstood[shape].any(func(cell: Vector2i) -> bool: return part.has_point(_middle(cell))):
			return false
	return true


func _exit_tree() -> void:
	_jobs.finish()
	super()


func _band_of(pieces: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for piece: Dictionary in pieces:
		if piece.bed == "tunnel":
			continue
		for path: Array in piece.paths:
			@warning_ignore("integer_division")
			var many := path.size() / 3
			for i in many:
				var at := Vector3(path[3 * i], path[3 * i + 2] + 0.35, path[3 * i + 1])
				var a := 3 * maxi(i - 1, 0)
				var b := 3 * mini(i + 1, many - 1)
				var way := Vector2(path[b] - path[a], path[b + 1] - path[a + 1]).normalized().orthogonal()
				for side: float in [-1.0, 1.0]:
					verts.append(at)
					normals.append(Vector3(way.x, 0, way.y) * side)
					uvs.append(Vector2(side, 1.6))
				if i > 0:
					var n := verts.size()
					index.append_array([n - 4, n - 3, n - 2, n - 3, n - 1, n - 2])
	if verts.is_empty():
		return ArrayMesh.new()
	return MapLand._mesh(verts, normals, uvs, index)


## Plain stone walls where track goes into the rock: at both ends of a piece, or on small squares, where a tunnel is
## many pieces long, at those of its ends the core names in `portals`.
func _portals(cell: Vector2i, where: Transform3D, piece: Dictionary) -> void:
	var path: Array = piece.paths[0]
	var up: float = path[2]
	var ends := [[0, 3, path.size() - 3], [path.size() - 3, path.size() - 6, 0]]
	var wide: float = 5.5 * piece.width + 4.0
	for which in ends.size():
		if piece.has("portals") and not piece.portals[which]:
			continue
		var end: Array = ends[which]
		var at := Vector3(path[end[0]], 0, path[end[0] + 1])
		var inward := (Vector3(path[end[1]], 0, path[end[1] + 1]) - at).normalized()
		var middle := Vector3.ZERO
		for k in int(piece.width):
			var other: Array = piece.paths[k]
			middle += Vector3(other[end[0]], 0, other[end[0] + 1]) / piece.width
		var turn := Basis(Vector3.UP.cross(inward), Vector3.UP, inward)
		for part: Array in [[Vector3(wide, up + 9.0, 2.5), 1.6, (up + 9.0) / 2.0, _stone], [Vector3(wide - 4.0, 6.2, 0.3), 0.3, up + 3.1, _hollow]]:
			var wall := BoxMesh.new()
			wall.size = part[0]
			wall.material = part[3]
			put(cell, wall, where * Transform3D(turn, middle + inward * part[1] + Vector3.UP * part[2]), MapLayers.BODIES)
