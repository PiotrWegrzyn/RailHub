class_name MapCrossings
extends MapThings
## The bridges: the look trial's models, each a single span with its two slopes, bent along the way their
## track runs, stretched to how far they reach, raised to how high they stand, and set two side by side
## for four tracks.

const TrackModel := preload("res://game/map/track_model.gd")
## The model: half its level part, one slope, how high its deck lies and how far to each side it carries track.
const HALF := 19.8
const SLOPE := 72.0
const HIGH := 10.0
const DECK := 0.17
const APART := 10.0
## How near to the middle of a track leaving a slope no parapet stands, how far from it the walls carrying that
## track down stand, and what they are painted.
const PARAPET := 2.3
const WALL := 2.4
const WALLS := {"stone": Color(0.62, 0.56, 0.46), "concrete": Color(0.66, 0.65, 0.61), "steel": Color(0.5, 0.46, 0.41), "wood": Color(0.33, 0.25, 0.18)}
## From how far off its middle ballast lies on its deck, by what it is made of.
const FILL := {"stone": 0.0, "concrete": 0.0, "steel": 72.0, "wood": 76.0}

## The cells each bridge standing now, or yet to be built, takes.
var spans := {}
var _wanted := {}
var _asked := {}
## Bridges gone that stand on until those taking their place are built.
var _until := {}
## The parts of each bridge built lately and where they stand; what is planned and what stands share them.
var _built := {}
const KEPT := 200
var _jobs := MapJobs.new(2)


func share(other: MapCrossings) -> void:
	_built = other._built


## Puts up every bridge the core's "bridges" lists and takes away those gone.
## `lines` is what track runs through each cell, as MapLines holds it.
func stand(all: Array, lines: Dictionary) -> void:
	_wanted.clear()
	for span: Dictionary in all:
		span.leaving = _leaving(span, lines)
		_wanted[_key(span)] = span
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
		Models.mesh("bridge_%s" % span.bridge)
		_jobs.start(_build.bind(key, span))


## The ways of the tracks that leave a bridge's own to its side, in metres on the map.
static func _leaving(span: Dictionary, lines: Dictionary) -> Array:
	var own := PackedVector2Array()
	for i in range(0, span.line.size(), 2):
		own.append(Vector2(span.line[i], span.line[i + 1]))
	var cells := {}
	for spot in own:
		cells[Core.cell_under(Vector3(spot.x, 0, spot.y))] = true
	cells.erase(null)
	var found := []
	for cell: Vector2i in cells:
		var middle := Core.centre(cell) * Core.METRES
		for piece: Dictionary in lines.get(cell, []):
			for path: Array in piece.paths:
				var way := PackedVector3Array()
				var strays := false
				for i in range(0, path.size(), 3):
					var at := middle + Vector2(path[i], path[i + 1])
					way.append(Vector3(at.x, path[i + 2], at.y))
					var off := _beside(own, at)
					# past the foot of a slope its own track runs on
					strays = strays or (off > 2.5 * span.width + 1.0 and off < at.distance_to(own[0]) - 0.01 and off < at.distance_to(own[-1]) - 0.01)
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
			put(key, part[0], Transform3D(Basis.IDENTITY, _built[key][0]), part[1], part[2], part[3])


func _exit_tree() -> void:
	_jobs.finish()
	super()


func _build(key: int, span: Dictionary) -> Array:
	var way := Way.new(span)
	var name := "bridge_%s" % span.bridge
	var parts := []
	for off: float in ([-APART / 2.0, APART / 2.0] if span.width == 4 else [0.0]):
		for part: Array in [["", MapLayers.BODIES, true], ["fine", MapLayers.FINE, false]]:
			var mesh := Models.mesh(name, part[0])
			if mesh != null:
				parts.append([_bent(mesh, way, off, span.leaving), part[1], part[2], null])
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
	var walls := [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedInt32Array()]
	var top := [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedInt32Array()]
	var own := PackedVector2Array()
	for spot in way.spots:
		own.append(spot + Vector2(way.start.x, way.start.z))
	var edge := 2.5 * int(span.width) + 0.6
	for i in leaving.size() - 1:
		if leaving[i].y < 0.1 and leaving[i + 1].y < 0.1:
			continue
		var ends := [leaving[i], leaving[i + 1]]
		var sides := []
		for k in 2:
			var a := leaving[maxi(i + k - 1, 0)]
			var b := leaving[mini(i + k + 1, leaving.size() - 1)]
			sides.append(Vector3(a.z - b.z, 0, b.x - a.x).normalized())
		for side: float in [-1.0, 1.0]:
			var feet: Array = [ends[0] + sides[0] * side * WALL, ends[1] + sides[1] * side * WALL]
			if _beside(own, Vector2(feet[0].x, feet[0].z)) < edge or _beside(own, Vector2(feet[1].x, feet[1].z)) < edge:
				continue
			_four(walls, [feet[0], feet[1], Vector3(feet[1].x, -0.5, feet[1].z), Vector3(feet[0].x, -0.5, feet[0].z)], sides[0] * side, way.start, [0.0, 0.0, 0.0, 0.0])
		const STONES: Array[float] = [-WALL, -1.9, -1.44, 1.44, 1.9, WALL]
		for n in STONES.size() - 1:
			var spots := []
			var offs := []
			for corner: Array in [[0, n], [1, n], [1, n + 1], [0, n + 1]]:
				var off := STONES[corner[1]]
				var bank := TrackModel.BED * (1.0 - smoothstep(1.44, 2.16, absf(off)))
				spots.append(ends[corner[0]] + sides[corner[0]] * off + Vector3.UP * maxf(bank, 0.02))
				offs.append(absf(off))
			if spots.all(func(spot: Vector3) -> bool: return _beside(own, Vector2(spot.x, spot.z)) < edge):
				continue
			_four(top, spots, Vector3.UP, way.start, offs)
	var made := []
	if not walls[0].is_empty():
		made.append([MapLand._mesh(walls[0], walls[1], walls[2], walls[3]), MapLayers.BODIES, true, paint])
	if not top[0].is_empty():
		made.append([MapLand._mesh(top[0], top[1], top[2], top[3]), MapLayers.TRACK_BED, false, TrackModel.shared.get("ballast")])
	return made


static func _four(into: Array, spots: Array, normal: Vector3, from: Vector3, offs: Array) -> void:
	var first: int = into[0].size()
	for k in 4:
		into[0].append(spots[k] - from)
		into[1].append(normal)
		into[2].append(Vector2(offs[k], 1.0))
	into[3].append_array([first, first + 1, first + 2, first, first + 2, first + 3])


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
		narrow = 0.62 if span.width == 1 else 1.0
		times = maxi(1, roundi((level_to - level) / (2.0 * HALF)))
		start = Vector3(span.line[0], 0, span.line[1])
		var far := 0.0
		for i in range(0, span.line.size(), 2):
			var spot := Vector2(span.line[i] - start.x, span.line[i + 1] - start.z)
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

	## Which part of the model lies so far along the way.
	func model_x(s: float) -> float:
		if s < level:
			return -HALF - SLOPE * (1.0 - s / level)
		return HALF + SLOPE * (s - level_to) / (foot_to - level_to) if s > level_to else 0.0

	## Where that is, and which way it runs there.
	func at(s: float) -> Array:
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


func _bent(mesh: Mesh, way: Way, off: float, leaving: Array) -> ArrayMesh:
	var made := ArrayMesh.new()
	for n in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(n)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var many := verts.size()
		var all := []
		all.resize(Mesh.ARRAY_MAX)
		var new_verts := PackedVector3Array()
		var new_normals := PackedVector3Array()
		var new_index := PackedInt32Array()
		for turn in way.times:
			for i in many:
				var v := verts[i]
				var spot: Array = way.at(way.along(v.x, turn))
				var ahead: Vector2 = spot[1]
				var side := Vector2(-ahead.y, ahead.x)
				var at: Vector2 = spot[0] + side * (v.z * way.narrow + off)
				var deck := rise(v.x)
				var up := v.y + deck * (way.high / HIGH - 1.0) if v.y > deck else v.y * way.high / HIGH
				new_verts.append(Vector3(at.x, up, at.y))
				var m := normals[i]
				var flat := ahead * m.x + side * m.z
				new_normals.append(Vector3(flat.x, m.y, flat.y))
			for i in range(0, index.size(), 3):
				var x := (verts[index[i]].x + verts[index[i + 1]].x + verts[index[i + 2]].x) / 3.0
				if absf(x) > HALF and (way.high == 0.0 or (turn > 0 and x < 0.0) or (turn < way.times - 1 and x > 0.0)):
					continue
				if not leaving.is_empty() and _in_the_way(leaving, way, new_verts, [index[i] + turn * many, index[i + 1] + turn * many, index[i + 2] + turn * many], rise(x) * way.high / HIGH):
					continue
				new_index.append_array([index[i] + turn * many, index[i + 1] + turn * many, index[i + 2] + turn * many])
		all[Mesh.ARRAY_VERTEX] = new_verts
		all[Mesh.ARRAY_NORMAL] = new_normals
		all[Mesh.ARRAY_INDEX] = new_index
		for kind: int in [Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2]:
			if arrays[kind] != null:
				var more: Variant = arrays[kind].duplicate()
				for turn in way.times - 1:
					more.append_array(arrays[kind])
				all[kind] = more
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, all)
		made.surface_set_material(made.get_surface_count() - 1, mesh.surface_get_material(n))
	return made


## Whether a part of a bridge standing over its deck stands where a track leaves it.
static func _in_the_way(leaving: Array, way: Way, verts: PackedVector3Array, three: Array, deck: float) -> bool:
	var middle: Vector3 = (verts[three[0]] + verts[three[1]] + verts[three[2]]) / 3.0
	for line: PackedVector3Array in leaving:
		for i in line.size() - 1:
			var a := line[i] - way.start
			if absf(a.y - deck) > 1.0 or middle.y < a.y - 0.1 or absf(a.x - middle.x) > 12.0 or absf(a.z - middle.z) > 12.0:
				continue
			var b := line[i + 1] - way.start
			var at := Vector2(middle.x, middle.z)
			if at.distance_to(Geometry2D.get_closest_point_to_segment(at, Vector2(a.x, a.z), Vector2(b.x, b.z))) < PARAPET:
				return true
	return false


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
	for run: Array in _strewn(way, from):
		if run[1] - run[0] < 1.0:
			continue
		var steps := ceili((run[1] - run[0]) / 1.5)
		var first := verts.size()
		for i in steps + 1:
			var s := lerpf(run[0], run[1], i / float(steps))
			var spot: Array = way.at(s)
			var side := Vector2(-spot[1].y, spot[1].x)
			for y in across:
				var at: Vector2 = spot[0] + side * y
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


static func _strewn(way: Way, from: float) -> Array:
	if from < HALF:
		return [[0.3, way.foot_to - 0.3]]
	return [[0.3, way.along(-from, 0)], [way.along(from, way.times - 1), way.foot_to - 0.3]]
