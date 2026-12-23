class_name MapLand
extends Node3D
## The land of the map in chunks of cells, each one mesh: plains, hills each with a round top of its own,
## mountains of bare rock, water, and minor rivers as bands over it. Land something is built on lies level.
## How the lands run into each other is worked out where cells meet at their corners, so nothing here
## knows how many of them a cell has.

const CHUNK := 16
const GROUND: Shader = preload("res://game/map/ground.gdshader")
const STREAM: Shader = preload("res://game/map/stream.gdshader")
## How finely the ground of a hill and of a mountain is cut, from the middle of a cell to its edge.
const HILL_CUTS := 5
## As high as any mountain stands, in metres.
const HIGHEST := 86.0
const ROCK_CUTS := 7
const STREAM_WIDE := 4.0
const STREAM_BANK := 7.5

const DRY_LAND := 0
const WOODED := 2
const HILLS := 1
const MOUNTAINS := 2

var cols := 0
var rows := 0
var many := 0
var sides := 0
## The middle of every cell, and its corners from there, in metres.
var centres := PackedVector2Array()
var corners := PackedVector2Array()
var mates := PackedInt32Array()
## The cell across each edge of every cell, from each corner to the next; -1 for none.
var beside := PackedInt32Array()
var terrain := PackedInt32Array()
var relief := PackedInt32Array()
var wooded := PackedByteArray()
## How much wood, dry land, rock and water there is in a cell.
var lands := PackedColorArray()
var streams := PackedInt32Array()
var warmth := PackedFloat32Array()
## Where the minor river of each cell bends, from its middle.
var bends := PackedVector2Array()
## How far its corners lie from the middle of a cell.
var reach := 0.0
var locked := PackedByteArray()
var level := PackedByteArray()
var town := PackedByteArray()
var peaks := PackedFloat32Array()
var ground := ShaderMaterial.new()
## How high the ground of each cell stands at its corners and its middle, side by side in its row, for what is
## laid over the picture to lie on it.
var ups: ImageTexture
var _ups: Image
var _ups_stale := false
var _ways := PackedVector2Array()
var _brook := ShaderMaterial.new()
var _rough := FastNoiseLite.new()
var _chunks := {}
## Chunks to lay anew, those in hand now and the rest in their order, the nearest to `looked_at` last.
var _dirty := {}
var _laying := {}
var _next := []
## The place in the middle of the picture, in metres.
var looked_at := Vector2.ZERO
var _jobs := MapJobs.new()


func _init() -> void:
	_rough.seed = 7
	_rough.frequency = 1.0 / 55.0
	_rough.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_rough.fractal_octaves = 3
	var nap: Texture2D = load("res://textures/meadow_nap.png")
	var rough := MapLook.noise()
	ground.shader = GROUND
	_brook.shader = STREAM
	for one: ShaderMaterial in [ground, _brook]:
		one.set_shader_parameter("meadow_nap", nap)
		one.set_shader_parameter("rough", rough)
		one.set_shader_parameter("meadow_turn", -GameView.YAW)
	ground.set_shader_parameter("sun", MapLook.sun_way())
	_brook.render_priority = -4


## Reads the whole land anew; every chunk is laid again.
func read() -> void:
	var land := Core.land()
	cols = land.grid.cols
	rows = land.grid.rows
	many = cols * rows
	var flat := PackedFloat32Array(land.centres)
	centres.resize(many)
	for i in many:
		centres[i] = Vector2(flat[2 * i], flat[2 * i + 1]) * Core.METRES
	corners = Core.points("corners")
	for k in corners.size():
		corners[k] *= Core.METRES
	sides = corners.size()
	reach = 0.0
	for corner in corners:
		reach = maxf(reach, corner.length())
	_ways = Core.points("edge_normals")
	for k in _ways.size():
		_ways[k] *= Core.METRES / 2.0
	mates = PackedInt32Array(land.corner_mates)
	beside = PackedInt32Array(land.edge_mates)
	var layers: Dictionary = land.layers
	terrain = PackedInt32Array(layers.terrain)
	relief = PackedInt32Array(layers.relief)
	streams = PackedInt32Array(layers.stream)
	var plants := PackedInt32Array(layers.vegetation)
	var heat := PackedInt32Array(layers.temperature)
	locked.resize(many)
	locked.fill(0)
	if land.locked != null:
		for i in many:
			locked[i] = land.locked[i]
	for array: PackedByteArray in [level, town, wooded]:
		array.resize(many)
	level.fill(0)
	town.fill(0)
	lands.resize(many)
	warmth.resize(many)
	peaks.resize(many)
	for i in many:
		var wet := terrain[i] != 0
		var rock := not wet and relief[i] == MOUNTAINS
		var wood := not wet and not rock and plants[i] == WOODED
		wooded[i] = int(wood)
		lands[i] = Color(float(wood), float(not wet and plants[i] == DRY_LAND), float(rock), float(wet))
		warmth[i] = [-1.0, 0.0, 1.0][heat[i]]
		var chance := Vector2(centres[i].x * 0.731, centres[i].y * 0.917)
		peaks[i] = 34.0 + 34.0 * _chance(chance) if rock else 5.0 + 8.5 * _chance(chance)
	bends.resize(many)
	for i in many:
		bends[i] = _bend(i, 0)
	_ups = Image.create_empty(cols * (sides + 1), rows, false, Image.FORMAT_RF)
	ups = ImageTexture.create_from_image(_ups)
	for x in range(0, cols, CHUNK):
		for y in range(0, rows, CHUNK):
			_dirty[Vector2i(x, y) / CHUNK] = true


static func _chance(p: Vector2) -> float:
	return absf(fmod(sin(p.x * 12.9898 + p.y * 78.233) * 43758.5453, 1.0))


## The part of the plain the map takes, in metres.
func bounds() -> Rect2:
	return Rect2(centres[0], centres[many - 1] - centres[0])


func index_of(cell: Vector2i) -> int:
	return cell.y * cols + cell.x


## Tells which cells have something built on them, so that they lie level, which are of a town, and which
## have their wood cleared. Gives whether that changed.
func build_on(cell: Vector2i, stands: bool, in_town: bool, cleared: bool) -> bool:
	var i := index_of(cell)
	var wood := float(wooded[i] != 0 and not cleared)
	if level[i] == int(stands) and town[i] == int(in_town) and lands[i].r == wood:
		return false
	level[i] = int(stands)
	town[i] = int(in_town)
	lands[i].r = wood
	_dirty[cell / CHUNK] = true
	for k in range(i * sides * 3, (i + 1) * sides * 3):
		if mates[k] >= 0:
			@warning_ignore("integer_division")
			_dirty[Vector2i(mates[k] % cols, mates[k] / cols) / CHUNK] = true
	return true


## Whether the ground rises there; a minor river runs through a level valley between the hills.
func _rises(i: int) -> bool:
	return level[i] == 0 and terrain[i] == 0 and (relief[i] == MOUNTAINS or (relief[i] == HILLS and streams[i] == 0))


## How high the ground stands over the plain at a place, in metres, in a cell known to hold it.
func height(i: int, p: Vector2) -> float:
	if not _rises(i):
		return 0.0
	if relief[i] == HILLS:
		return _hill(i, p - centres[i])
	var off := p - centres[i]
	for k in sides:
		var a := corners[k]
		var b := corners[(k + 1) % sides]
		var det := a.cross(b)
		var u := off.cross(b) / det
		var v := a.cross(off) / det
		if u >= -1e-4 and v >= -1e-4:
			var foot_a := _corner_height(i, k)
			var foot_b := _corner_height(i, (k + 1) % sides)
			return _craggy(p, peaks[i] * (1.0 - u - v) + foot_a * u + foot_b * v)
	return 0.0


## How high the ground stands at a corner of a cell, or in its middle past the last.
func up_at(i: int, corner: int) -> float:
	return height(i, centres[i] + (corners[corner] * 0.999 if corner < sides else Vector2.ZERO))


func _hill(i: int, off: Vector2) -> float:
	var one := _chance(centres[i])
	var other := _chance(centres[i].orthogonal())
	# some long and some round, none reaching past its cell
	var along := (off - Vector2(one - 0.5, other - 0.5) * 8.0).rotated(TAU * one)
	var far := Vector2(along.x / 33.0, along.y / lerpf(20.0, 33.0, other)).length()
	return 0.0 if far >= 1.0 else peaks[i] * (1.0 - far * far) * (1.0 - far * far)


func _craggy(p: Vector2, up: float) -> float:
	return maxf(0.0, up + (_rough.get_noise_2dv(p) - 0.1) * minf(up, 24.0) * 0.75)


## Mountains stand as high at a corner as those that meet there, and come down to nothing beside other land.
func _corner_height(i: int, k: int) -> float:
	var sum := peaks[i]
	var met := 1
	for m in range((i * sides + k) * 3, (i * sides + k) * 3 + 3):
		var other := mates[m]
		if other < 0:
			continue
		if relief[other] != MOUNTAINS or level[other] != 0 or terrain[other] != 0:
			return 0.0
		sum += peaks[other]
		met += 1
	return 0.72 * sum / met


## How much of each land there is at a corner of a cell.
func corner_lands(i: int, k: int) -> Color:
	var sum := lands[i]
	var met := 1.0
	for m in range((i * sides + k) * 3, (i * sides + k) * 3 + 3):
		if mates[m] >= 0:
			sum += lands[mates[m]]
			met += 1.0
	return sum / met


## How much of what meets at a corner of a cell is a town.
func _corner_town(i: int, k: int) -> float:
	var sum := float(town[i])
	var met := 1.0
	for m in range((i * sides + k) * 3, (i * sides + k) * 3 + 3):
		if mates[m] >= 0:
			sum += town[mates[m]]
			met += 1.0
	return sum / met


func _process(_delta: float) -> void:
	if not _dirty.is_empty():
		_next = _dirty.keys()
		var middle := looked_at / (centres[many - 1] / Vector2(cols, rows)) / CHUNK - Vector2.ONE / 2.0
		_next.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return middle.distance_squared_to(a) > middle.distance_squared_to(b))
	while not _next.is_empty() and _jobs.room() > 0 and not _laying.has(_next[-1]):
		var key: Vector2i = _next.pop_back()
		_dirty.erase(key)
		_laying[key] = true
		_jobs.start(_lay.bind(key))
	for one: Array in _jobs.taken():
		_laying.erase(one[0])
		_show(one[0], one[1], one[2])
		_ups.blit_rect(one[3], Rect2i(Vector2i.ZERO, one[3].get_size()), Vector2i(one[0].x * (sides + 1), one[0].y) * CHUNK)
		_ups_stale = true
	if _ups_stale:
		_ups_stale = false
		ups.update(_ups)


## Whether the ground of a part of the map, in metres, lies there as it is now.
func done(part: Rect2) -> bool:
	var size := centres[many - 1] / Vector2(cols, rows) * CHUNK
	for key: Vector2i in _dirty.keys() + _laying.keys():
		if part.intersects(Rect2(Vector2(key) * size, size)):
			return false
	return true


func _exit_tree() -> void:
	_jobs.finish()


func _show(key: Vector2i, land: ArrayMesh, brooks: ArrayMesh) -> void:
	if not _chunks.has(key):
		var pair := [MeshInstance3D.new(), MeshInstance3D.new()]
		pair[0].material_override = ground
		pair[1].material_override = _brook
		for one: MeshInstance3D in pair:
			one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(one)
		_chunks[key] = pair
	_chunks[key][0].mesh = land
	_chunks[key][1].mesh = brooks


## One chunk's ground, on a thread of its own.
func _lay(key: Vector2i) -> Array:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colours := PackedColorArray()
	var uvs := PackedVector2Array()
	var heats := PackedVector2Array()
	var index := PackedInt32Array()
	var brook := [PackedVector3Array(), PackedVector2Array(), PackedInt32Array(), PackedColorArray()]
	var measured := PackedFloat32Array()
	for y in range(key.y * CHUNK, mini((key.y + 1) * CHUNK, rows)):
		for x in range(key.x * CHUNK, mini((key.x + 1) * CHUNK, cols)):
			var i := y * cols + x
			for k in sides + 1:
				measured.append(up_at(i, k))
			var own := lands[i]
			var here := centres[i]
			var shade := float(locked[i])
			var trodden := float(town[i])
			var cuts := 1
			if _rises(i):
				cuts = HILL_CUTS if relief[i] == HILLS else ROCK_CUTS
			var met := PackedColorArray()
			for k in sides:
				met.append(corner_lands(i, k))
			if cuts == 1:
				var first := verts.size()
				verts.append(Vector3(here.x, 0, here.y))
				colours.append(own)
				for k in sides:
					verts.append(Vector3(here.x + corners[k].x, 0, here.y + corners[k].y))
					colours.append(met[k])
					index.append_array([first, first + 1 + k, first + 1 + (k + 1) % sides])
				for k in sides + 1:
					normals.append(Vector3.UP)
					uvs.append(Vector2(trodden if k == 0 else _corner_town(i, k - 1), shade))
					heats.append(Vector2(warmth[i], 0))
			else:
				for k in sides:
					var a := corners[k]
					var b := corners[(k + 1) % sides]
					var first := verts.size()
					var foot_a := 0.0
					var foot_b := 0.0
					var rocky := relief[i] == MOUNTAINS
					if rocky:
						foot_a = _corner_height(i, k)
						foot_b = _corner_height(i, (k + 1) % sides)
					var heights := PackedFloat32Array()
					for m in cuts + 1:
						for n in cuts + 1 - m:
							var u := float(m) / cuts
							var v := float(n) / cuts
							var off := a * u + b * v
							var p := here + off
							var up := 0.0
							if rocky:
								up = _craggy(p, peaks[i] * (1.0 - u - v) + foot_a * u + foot_b * v)
							else:
								up = _hill(i, off)
							heights.append(up)
							verts.append(Vector3(p.x, up, p.y))
							colours.append(own * (1.0 - u - v) + met[k] * u + met[(k + 1) % sides] * v)
							uvs.append(Vector2(0, shade))
							heats.append(Vector2(warmth[i], 0))
							var e := 1.5
							var dx := 0.0
							var dz := 0.0
							if rocky:
								# the slope of the plane between the middle and two corners, and of the crags on it
								var det := a.cross(b)
								var rise_a := foot_a - peaks[i]
								var rise_b := foot_b - peaks[i]
								dx = (rise_a * b.y - rise_b * a.y) / det + (_rough.get_noise_2d(p.x + e, p.y) - _rough.get_noise_2d(p.x - e, p.y)) / (2.0 * e) * minf(up, 24.0) * 0.75
								dz = (rise_b * a.x - rise_a * b.x) / det + (_rough.get_noise_2d(p.x, p.y + e) - _rough.get_noise_2d(p.x, p.y - e)) / (2.0 * e) * minf(up, 24.0) * 0.75
							else:
								dx = (_hill(i, off + Vector2(e, 0)) - _hill(i, off - Vector2(e, 0))) / (2.0 * e)
								dz = (_hill(i, off + Vector2(0, e)) - _hill(i, off - Vector2(0, e))) / (2.0 * e)
							normals.append(Vector3(-dx, 1.0, -dz).normalized())
					var row := first
					for m in cuts:
						var long := cuts + 1 - m
						for n in long - 1:
							index.append_array([row + n, row + long + n, row + n + 1])
							if n < long - 2:
								index.append_array([row + n + 1, row + long + n, row + long + n + 1])
						row += long
			if streams[i] != 0 and terrain[i] == 0:
				_run_brook(i, brook)
	var land := _mesh(verts, normals, uvs, index, colours, heats)
	var brooks: ArrayMesh = null
	if not brook[0].is_empty():
		var up := PackedVector3Array()
		up.resize(brook[0].size())
		up.fill(Vector3.UP)
		brooks = _mesh(brook[0], up, brook[1], brook[2], brook[3])
	@warning_ignore("integer_division")
	var tall := measured.size() / (sides + 1) / mini(CHUNK, cols - key.x * CHUNK)
	return [key, land, brooks, Image.create_from_data(measured.size() / tall, tall, false, Image.FORMAT_RF, measured.to_byte_array())]


func _run_brook(i: int, brook: Array) -> void:
	var tone := Color(0.42, 0.42, 0.42) if locked[i] else Color.WHITE
	for pair: Array in brooks_of(i):
		for n in pair[0].size():
			tone.a = pair[2][n]
			var first: int = brook[0].size()
			for bank in 2:
				var p: Vector2 = centres[i] + pair[bank][n]
				brook[0].append(Vector3(p.x, 0.05, p.y))
				brook[1].append(Vector2(2.0 * bank - 1.0, 1.0) * Vector2(STREAM_BANK, STREAM_WIDE))
				brook[3].append(tone)
			if n > 0:
				brook[2].append_array([first - 2, first - 1, first, first - 1, first + 1, first])


## The minor rivers of a cell from its middle, both banks of each and how clearly it shows there: from one edge one
## crosses to another in one bend, or up to its spring, straight over every edge so that it meets the next cell's.
func brooks_of(i: int) -> Array[Array]:
	return _brooks(i, bends[i])


func _brooks(i: int, bend: Vector2) -> Array[Array]:
	const OUT := 9.0
	var outs: Array[Vector2] = []
	var into_water: Array[bool] = []
	for k in _ways.size():
		if streams[i] >> k & 1:
			outs.append(_ways[k])
			var next := beside[i * sides + _edge_towards(_ways[k])]
			into_water.append(next >= 0 and terrain[next] != 0)
	var found: Array[Array] = []
	if outs.size() == 2:
		var along := (outs[1] - outs[0]).normalized() * 11.0
		var line := _curve(outs[0], outs[0] * 0.55, bend - along, bend)
		line.append_array(_curve(bend, bend + along, outs[1] * 0.55, outs[1]).slice(1))
		found.append(_banks(line, OUT if into_water[0] else 0.0, OUT if into_water[1] else 0.0, false))
	else:
		# several meet in the middle, one alone rises there
		for k in outs.size():
			var line := _curve(outs[k], outs[k] * 0.55, bend * 1.2, bend * 0.5)
			found.append(_banks(line, OUT if into_water[k] else 0.0, 0.0, outs.size() == 1))
	return found


## One of the ways a minor river may bend through a cell.
func _bend(i: int, choice: int) -> Vector2:
	var at := centres[i] + Vector2(3.1, 5.7) * choice
	return Vector2(_chance(at) - 0.5, _chance(at + Vector2(3, 5)) - 0.5) * (16.0 if choice == 0 else 34.0)


## Has the minor river of a cell bend clear of what stands there, circles of [middle, how far] in metres.
func bend_round(i: int, circles: Array) -> void:
	if streams[i] == 0:
		return
	var best := _bend(i, 0)
	var most := -INF
	for choice in 14 if not circles.is_empty() else 0:
		var bend := _bend(i, choice)
		var room := INF
		for pair: Array in _brooks(i, bend):
			for n in pair[0].size():
				for circle: Array in circles:
					room = minf(room, ((pair[0][n] + pair[1][n]) / 2.0 + centres[i]).distance_to(circle[0]) - circle[1])
		if room > most + 0.5:
			most = room
			best = bend
		if room > STREAM_BANK:
			break
	if best != bends[i]:
		bends[i] = best
		@warning_ignore("integer_division")
		_dirty[Vector2i(i % cols, i / cols) / CHUNK] = true


func _edge_towards(way: Vector2) -> int:
	var found := 0
	var most := -INF
	for k in sides:
		var reach_ := (corners[k] + corners[(k + 1) % sides]).normalized().dot(way.normalized())
		if reach_ > most:
			most = reach_
			found = k
	return found


static func _curve(a: Vector2, b: Vector2, c: Vector2, d: Vector2) -> PackedVector2Array:
	const STEPS := 9
	var found := PackedVector2Array()
	for n in STEPS + 1:
		found.append(a.bezier_interpolate(b, c, d, float(n) / STEPS))
	return found


## Both banks along a line, running on past its ends so far, fading out there, and narrowing to a spring at the last.
static func _banks(line: PackedVector2Array, past_first: float, past_last: float, spring: bool) -> Array:
	var clear := PackedFloat32Array()
	clear.resize(line.size())
	clear.fill(1.0)
	if past_first > 0.0:
		line.insert(0, line[0] + (line[0] - line[1]).normalized() * past_first)
		clear.insert(0, 0.0)
	if past_last > 0.0:
		line.append(line[-1] + (line[-1] - line[-2]).normalized() * past_last)
		clear.append(0.0)
	var banks := [PackedVector2Array(), PackedVector2Array(), clear]
	for n in line.size():
		# square to the edge right at it, where the next cell's goes on
		var way := line[mini(n + 1, line.size() - 1)] - line[maxi(n - 1, 0)]
		if n == 0:
			way = -line[0]
		elif n == line.size() - 1 and line[-1].length() > 20.0:
			way = line[-1]
		var aside := way.normalized().orthogonal() * STREAM_BANK
		if spring:
			aside *= clampf((line.size() - 1 - n) / 4.0, 0.12, 1.0)
		banks[0].append(line[n] - aside)
		banks[1].append(line[n] + aside)
	return banks


static func _mesh(verts: PackedVector3Array, normals: PackedVector3Array, uvs: PackedVector2Array, index: PackedInt32Array, colours := PackedColorArray(), more := PackedVector2Array()) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	if not colours.is_empty():
		arrays[Mesh.ARRAY_COLOR] = colours
	if not more.is_empty():
		arrays[Mesh.ARRAY_TEX_UV2] = more
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
