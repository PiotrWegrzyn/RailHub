class_name MapCrossings
extends MapThings
## The bridges: the look trial's models, each a single span with its two slopes, bent along the way their
## track runs, stretched to how far they reach, raised to how high they stand, and set two side by side
## for four tracks.

const TrackModel := preload("res://game/map/track_model.gd")
const BRIDGE: Shader = preload("res://game/map/bridge.gdshader")
## The model: half its level part, one slope, how high its deck lies and how far to each side it carries track.
const HALF := 19.8
const SLOPE := 72.0
const HIGH := 10.0
const DECK := 0.17
const APART := 10.0
## How near to the middle of a track leaving a slope no parapet stands, how far from it the walls carrying that
## track down stand, and what they are painted.
const PARAPET := 3.1
## How far past the foot of a slope track crossing there is looked for.
const FEET := 16.0
const WALL := 2.4
const WALLS := {"stone": Color(0.62, 0.56, 0.46), "concrete": Color(0.66, 0.65, 0.61), "steel": Color(0.5, 0.46, 0.41), "wood": Color(0.33, 0.25, 0.18)}
## From how far off its middle ballast lies on its deck, by what it is made of.
const FILL := {"stone": 0.0, "concrete": 0.0, "steel": 72.0, "wood": 76.0}

## The cells each bridge standing now, or yet to be built, takes.
var spans := {}
var _wanted := {}
var _asked := {}
## By the line of each bridge, the cells it lies in and the ways of the tracks that leave it there (`_leaving`).
var _left := {}
## Bridges gone that stand on until those taking their place are built.
var _until := {}
## The parts of each bridge built lately and where they stand; what is planned and what stands share them.
var _built := {}
const KEPT := 200
var _jobs := MapJobs.new(2)


func share(other: MapCrossings) -> void:
	_built = other._built


## Puts up every bridge the core's "bridges" lists and takes away those gone.
## `lines` is what track runs through each cell, as MapLines holds it, and `changed` the cells where that may be
## another than the last time, none for all of them.
func stand(all: Array, lines: Dictionary, changed := {}) -> void:
	_wanted.clear()
	var left := {}
	for span: Dictionary in all:
		var way := hash([span.line, span.width])
		var kept: Array = _left.get(way, [])
		if changed.is_empty() or kept.is_empty() or kept[0].any(func(cell: Vector2i) -> bool: return changed.has(cell)):
			var cells := _cells_of(span)
			kept = [cells, _leaving(span, cells, lines)]
		left[way] = kept
		span.leaving = kept[1]
		# read before one is looked at, as that takes a while
		Models.mesh("bridge_%s" % span.bridge)
		_wanted[_key(span)] = span
	_left = left
	for key: int in spans.keys():
		if _wanted.has(key):
			continue
		for next: int in _wanted:
			if not spans.has(next) and _wanted[next].cells.any(func(cell: Vector2i) -> bool: return cell in spans[key]):
				_until.get_or_add(next, []).append(key)
				break
		if not _until.values().any(func(gone: Array) -> bool: return key in gone):
			clear(key)
		spans.erase(key)
	for key: int in _wanted:
		if not spans.has(key):
			spans[key] = _wanted[key].cells
			_asked.erase(key)
	for next: int in _until.keys():
		if not _wanted.has(next):
			_let_go(next)
	_stand_built()


func _let_go(next: int) -> void:
	for gone: int in _until.get(next, []):
		if not spans.has(gone):
			clear(gone)
	_until.erase(next)


func done(part: Rect2) -> bool:
	for key: int in _wanted:
		if _by_cell.has(key):
			continue
		if part.has_point(Vector2(_wanted[key].line[0], _wanted[key].line[1])):
			return false
	return true


## Builds what is not built yet of the bridges in a part of the map, in metres.
func look_at_part(part: Rect2) -> void:
	for key: int in _wanted:
		var span: Dictionary = _wanted[key]
		if _asked.has(key) or _by_cell.has(key) or not part.grow(200.0).has_point(Vector2(span.line[0], span.line[1])):
			continue
		_asked[key] = true
		var name_ := "bridge_%s" % span.bridge
		_jobs.start(_build.bind(key, span, Models.mesh(name_), Models.mesh(name_, "fine")))


static func _line_of(span: Dictionary) -> PackedVector2Array:
	var own := PackedVector2Array()
	for i in range(0, span.line.size(), 2):
		own.append(Vector2(span.line[i], span.line[i + 1]))
	return own


## The cells a bridge lies in, and those a little past its feet.
static func _cells_of(span: Dictionary) -> Array:
	var own := _line_of(span)
	var cells := {}
	for spot in own:
		cells[Core.cell_under(Vector3(spot.x, 0, spot.y))] = true
	for foot: Array in [[own[0], own[1]], [own[-1], own[-2]]]:
		for on: float in [2.0, FEET / 2.0]:
			var beyond: Vector2 = foot[0] + (foot[0] - foot[1]).normalized() * on
			cells[Core.cell_under(Vector3(beyond.x, 0, beyond.y))] = true
	cells.erase(null)
	return cells.keys()


## The ways of the tracks that leave a bridge's own to its side, in metres on the map; one going over it on a bridge of its own
## does not.
static func _leaving(span: Dictionary, cells: Array, lines: Dictionary) -> Array:
	var own := _line_of(span)
	var found := []
	for cell: Vector2i in cells:
		var middle := Core.rail_centre(cell) * Core.METRES
		for piece: Dictionary in lines.get(cell, []):
			if piece.bed == "bridge" and not lines[cell].any(func(other: Dictionary) -> bool: return other.ends != piece.ends and (other.ends[0] in piece.ends or other.ends[1] in piece.ends)):
				continue
			for path: Array in piece.paths:
				var way := PackedVector3Array()
				var strays := false
				var room := 2.5 * int(span.width) + 1.0
				for i in range(0, path.size(), 3):
					var at := middle + Vector2(path[i], path[i + 1])
					way.append(Vector3(at.x, path[i + 2], at.y))
					var off := _beside(own, at)
					if off <= room:
						continue
					# past the foot of a slope its own track runs on, and another may cross there
					var past := true
					for foot: Array in [[own[0], own[1]], [own[-1], own[-2]]]:
						if off > at.distance_to(foot[0]) - 0.01:
							var on: Vector2 = (foot[0] - foot[1]).normalized()
							past = off < FEET and absf((at - foot[0]).cross(on)) > room
					strays = strays or past
				if strays:
					found.append(way)
	return found


static func _beside(line: PackedVector2Array, at: Vector2) -> float:
	var least := INF
	for i in line.size() - 1:
		least = minf(least, at.distance_squared_to(Geometry2D.get_closest_point_to_segment(at, line[i], line[i + 1])))
	return sqrt(least)


static func _key(span: Dictionary) -> int:
	return hash([span.bridge, span.width, span.high, span.level, span.level_to, span.foot_to, span.line, span.leaving])


func _process(_delta: float) -> void:
	if not _jobs.busy():
		return
	for one: Array in _jobs.taken():
		if _built.size() > KEPT:
			_built.clear()
		_built[one[0]] = [one[1], one[2]]
	_stand_built()


func _stand_built() -> void:
	for key: int in _wanted:
		if not _built.has(key) or _by_cell.has(key):
			continue
		_let_go(key)
		for part: Array in _built[key][1]:
			var shown := put(key, part[0], Transform3D(Basis.IDENTITY, _built[key][0]), part[1], part[2], part[3])
			if part.size() > 4:
				RenderingServer.instance_set_custom_aabb(shown, part[4])


func _exit_tree() -> void:
	_jobs.finish()
	super()


## `body` is the model it is made of and `fine` what of it is seen only from close by, if anything.
func _build(key: int, span: Dictionary, body: Mesh, fine: Mesh) -> Array:
	var way := Way.new(span)
	var paint := _paint(way, span.leaving, 2.5 * int(span.width) + 5.0)
	var parts := []
	for part: Array in [[body, MapLayers.BODIES, true], [fine, MapLayers.FINE, false]]:
		if part[0]:
			parts.append([_repeated(part[0], way, int(span.width)), part[1], part[2], paint, way.box(int(span.width))])
	parts.append([_ballast(way, FILL.get(span.bridge, 0.0), int(span.width)), MapLayers.TRACK_BED, false, TrackModel.shared.get("ballast")])
	for leaving: PackedVector3Array in span.leaving:
		parts.append_array(_carried(leaving, way, span))
	return [key, way.start, parts]


## What carries a track that leaves a bridge's slope down to the ground: a wall on either side and its stones on top.
func _carried(leaving: PackedVector3Array, way: Way, span: Dictionary) -> Array:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = WALLS[span.bridge]
	paint.roughness = 1.0
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	var walls := Faces.new()
	var top := Faces.new()
	var own := PackedVector2Array()
	for spot in way.spots:
		own.append(spot + Vector2(way.start.x, way.start.z))
	var edge := 2.5 * int(span.width) + 0.6
	for i in leaving.size() - 1:
		if leaving[i].y < 0.1 and leaving[i + 1].y < 0.1:
			continue
		var ends: Array[Vector3] = [leaving[i], leaving[i + 1]]
		var sides: Array[Vector3] = []
		for k in 2:
			var a := leaving[maxi(i + k - 1, 0)]
			var b := leaving[mini(i + k + 1, leaving.size() - 1)]
			sides.append(Vector3(a.z - b.z, 0, b.x - a.x).normalized())
		for side: float in [-1.0, 1.0]:
			var feet: Array[Vector3] = [ends[0] + sides[0] * side * WALL, ends[1] + sides[1] * side * WALL]
			if _beside(own, Vector2(feet[0].x, feet[0].z)) < edge or _beside(own, Vector2(feet[1].x, feet[1].z)) < edge:
				continue
			walls.four([feet[0], feet[1], Vector3(feet[1].x, -0.5, feet[1].z), Vector3(feet[0].x, -0.5, feet[0].z)], sides[0] * side, way.start, [0.0, 0.0, 0.0, 0.0])
		const STONES: Array[float] = [-WALL, -1.9, -1.44, 1.44, 1.9, WALL]
		for n in STONES.size() - 1:
			var spots: Array[Vector3] = []
			var offs: Array[float] = []
			for corner: Vector2i in [Vector2i(0, n), Vector2i(1, n), Vector2i(1, n + 1), Vector2i(0, n + 1)]:
				var off := STONES[corner.y]
				var bank := TrackModel.BED * (1.0 - smoothstep(1.44, 2.16, absf(off)))
				spots.append(ends[corner.x] + sides[corner.x] * off + Vector3.UP * maxf(bank, 0.02))
				offs.append(absf(off))
			if spots.all(func(spot: Vector3) -> bool: return _beside(own, Vector2(spot.x, spot.z)) < edge):
				continue
			top.four(spots, Vector3.UP, way.start, offs)
	var made := []
	if not walls.verts.is_empty():
		made.append([walls.mesh(), MapLayers.BODIES, true, paint])
	if not top.verts.is_empty():
		made.append([top.mesh(), MapLayers.TRACK_BED, false, TrackModel.shared.get("ballast")])
	return made


## Flat faces of four corners each, going into one mesh.
class Faces:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()

	func four(spots: Array[Vector3], normal: Vector3, from: Vector3, offs: Array[float]) -> void:
		var first := verts.size()
		for k in 4:
			verts.append(spots[k] - from)
			normals.append(normal)
			uvs.append(Vector2(offs[k], 1.0))
		index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])

	func mesh() -> ArrayMesh:
		return MapLand._mesh(verts, normals, uvs, index)


## The way a bridge runs: how far along it each part of its model comes, and where that is.
class Way:
	var start: Vector3
	var level: float
	var level_to: float
	var foot_to: float
	var high: float
	var narrow: float
	var times: int
	var spots := PackedVector2Array()
	var gone := PackedFloat32Array()

	func _init(span: Dictionary) -> void:
		level = span.level
		level_to = span.level_to
		foot_to = span.foot_to
		high = span.high
		narrow = 0.62 if int(span.width) == 1 else 1.0
		# over track a span stands above every track it crosses, and one between those
		times = 2 * span.cells.size() - 1 if span.flyover else maxi(1, roundi((level_to - level) / (2.0 * HALF)))
		var line: PackedFloat32Array = span.line
		start = Vector3(line[0], 0, line[1])
		var far := 0.0
		for i in range(0, line.size(), 2):
			var spot := Vector2(line[i] - start.x, line[i + 1] - start.z)
			if not spots.is_empty():
				far += spots[-1].distance_to(spot)
			spots.append(spot)
			gone.append(far)

	## How far along the way a part of the model lies, `turn` counting the times its level part is repeated.
	func along(x: float, turn: int) -> float:
		if x < -HALF and turn == 0:
			return level * (1.0 + (x + HALF) / SLOPE)
		if x > HALF and turn == times - 1:
			return level_to + (foot_to - level_to) * (x - HALF) / SLOPE
		return level + (level_to - level) * (turn + (x + HALF) / (2.0 * HALF)) / times

	## All it takes up, from its start.
	func box(width: int) -> AABB:
		var found := AABB(Vector3(spots[0].x, 0.0, spots[0].y), Vector3.ZERO)
		for spot in spots:
			found = found.expand(Vector3(spot.x, 0.0, spot.y))
		return found.grow(5.0 * width + 6.0).expand(Vector3(spots[0].x, high + 16.0, spots[0].y))

	## Which part of the model lies so far along the way.
	func model_x(s: float) -> float:
		if s < level:
			return -HALF - SLOPE * (1.0 - s / level)
		return HALF + SLOPE * (s - level_to) / (foot_to - level_to) if s > level_to else 0.0

	## Where that is, and which way it runs there.
	func at(s: float) -> Array[Vector2]:
		var i := clampi(gone.bsearch(s) - 1, 0, spots.size() - 2)
		var way := (spots[i + 1] - spots[i]).normalized()
		var before := way if i == 0 else (spots[i] - spots[i - 1]).normalized()
		var after := way if i + 2 >= spots.size() else (spots[i + 2] - spots[i + 1]).normalized()
		var u := (s - gone[i]) / maxf(gone[i + 1] - gone[i], 1e-6)
		var turned := (before + way).normalized().lerp((way + after).normalized(), clampf(u, 0.0, 1.0)).normalized()
		return [spots[i] + way * (s - gone[i]), turned]


## How high the model's deck lies over the ground so far from its middle: its slopes are bent at their foot
## and their head and straight between.
static func rise(x: float) -> float:
	var u := clampf((HALF + SLOPE - absf(x)) / SLOPE, 0.0, 1.0)
	const BENT := 1.0 / 6.0
	const STEEP := 1.0 / (1.0 - BENT)
	if u < BENT:
		return HIGH * STEEP * u * u / (2.0 * BENT)
	if u > 1.0 - BENT:
		return HIGH * (1.0 - STEEP * (1.0 - u) * (1.0 - u) / (2.0 * BENT))
	return HIGH * STEEP * (u - BENT / 2.0)


## The model as often as its level part has to be repeated, and twice beside each other for four tracks.
static func _repeated(mesh: Mesh, way: Way, width: int) -> MultiMesh:
	var offs := PackedFloat32Array([-APART / 2.0, APART / 2.0] if width == 4 else [0.0])
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = mesh
	many.instance_count = offs.size() * way.times
	for n in many.instance_count:
		@warning_ignore("integer_division")
		many.set_instance_custom_data(n, Color(n % way.times, offs[n / way.times], 0.0, 0.0))
		many.set_instance_transform(n, Transform3D.IDENTITY)
	return many


## How far on from a point a track runs as good as straight.
static func _straight_to(track: PackedVector3Array, from: int) -> int:
	var to := from + 1
	while to + 1 < track.size():
		for i in range(from + 1, to + 1):
			if track[i].distance_to(Geometry3D.get_closest_point_to_segment(track[i], track[from], track[to + 1])) > 0.2:
				return to
		to += 1
	return to


## What bends the model along its way, cut clear of the tracks that leave it to its side.
static func _paint(way: Way, leaving: Array, near: float) -> ShaderMaterial:
	const STEPS := 128
	const MOST := 96
	var line := PackedFloat32Array()
	for n in STEPS:
		var spot := way.at(way.gone[-1] * n / (STEPS - 1.0))
		line.append_array([spot[0].x, spot[0].y, spot[1].x, spot[1].y])
	var paint := ShaderMaterial.new()
	paint.shader = BRIDGE
	paint.set_shader_parameter("way", ImageTexture.create_from_image(Image.create_from_data(STEPS, 1, false, Image.FORMAT_RGBAF, line.to_byte_array())))
	paint.set_shader_parameter("way_long", way.gone[-1])
	for one: String in ["level", "level_to", "foot_to", "high", "narrow"]:
		paint.set_shader_parameter(one, way.get(one))
	paint.set_shader_parameter("turns", float(way.times))
	paint.set_shader_parameter("parapet", PARAPET)
	var stretches := PackedVector4Array()
	var ups := PackedVector2Array()
	for track: PackedVector3Array in leaving:
		var from := 0
		while from < track.size() - 1 and stretches.size() < MOST:
			var to := _straight_to(track, from)
			var a := track[from] - way.start
			var b := track[to] - way.start
			from = to
			if _beside(way.spots, Vector2(a.x + b.x, a.z + b.z) / 2.0) > near + a.distance_to(b) / 2.0:
				continue
			stretches.append(Vector4(a.x, a.z, b.x, b.z))
			ups.append(Vector2(a.y, b.y))
	paint.set_shader_parameter("leaving_many", stretches.size())
	stretches.resize(MOST)
	ups.resize(MOST)
	paint.set_shader_parameter("leaving", stretches)
	paint.set_shader_parameter("leaving_up", ups)
	return paint


## The stones its tracks lie in, on the slopes and, where its deck is closed, over all of it.
func _ballast(way: Way, from: float, width: int) -> ArrayMesh:
	var half := 2.5 * width - 0.25
	var across := PackedFloat32Array()
	for k in int(2.0 * half / 0.5) + 1:
		across.append(-half + k * 2.0 * half / int(2.0 * half / 0.5))
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for run in _strewn(way, from):
		if run.y - run.x < 1.0:
			continue
		var steps := ceili((run.y - run.x) / 1.5)
		var first := verts.size()
		for i in steps + 1:
			var s := lerpf(run.x, run.y, i / float(steps))
			var spot := way.at(s)
			var side := Vector2(-spot[1].y, spot[1].x)
			for y in across:
				var at := spot[0] + side * y
				var off := INF
				for k in width:
					off = minf(off, absf(y - (k - (width - 1) / 2.0) * 5.0))
				var bank := TrackModel.BED * (1.0 - smoothstep(1.44, 2.16, off))
				verts.append(Vector3(at.x, rise(way.model_x(s)) * way.high / HIGH + maxf(bank, DECK + 0.01), at.y))
				normals.append(Vector3.UP)
				uvs.append(Vector2(off, 1.0))
		var many := across.size()
		for i in steps:
			for k in many - 1:
				var a := first + i * many + k
				index.append_array([a, a + many, a + many + 1, a, a + many + 1, a + 1])
	if verts.is_empty():
		return ArrayMesh.new()
	return MapLand._mesh(verts, normals, uvs, index)


## From where to where along a bridge its stones lie.
static func _strewn(way: Way, from: float) -> Array[Vector2]:
	if from < HALF:
		return [Vector2(0.3, way.foot_to - 0.3)]
	return [Vector2(0.3, way.along(-from, 0)), Vector2(way.along(from, way.times - 1), way.foot_to - 0.3)]
