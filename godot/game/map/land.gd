class_name MapLand
extends Node3D
## The land of the map in chunks of cells, each one mesh: plains, hills each with a round top of its own,
## mountains of bare rock, water, and minor rivers as bands over it. Land something is built on lies level.
## How the lands run into each other is worked out where cells meet at their corners, so nothing here
## knows how many of them a cell has.

## Some of the ground was laid.
signal laid

const CHUNK := 16
const GROUND: Shader = preload("res://game/map/ground.gdshader")
const STREAM: Shader = preload("res://game/map/stream.gdshader")
## How finely the ground of a hill and of a mountain is cut, from the middle of a cell to its edge.
const HILL_CUTS := 5
## As high as any mountain stands, in metres.
const HIGHEST := 86.0
const ROCK_CUTS := 7
## How far from the middle of a street its level ground reaches, and from where on a hill beside it has its whole
## height, in metres.
const LEVEL_BESIDE := Vector2(7.6, 21.0)
## How much bigger than it is the ground of a cell is laid, so that no gap shows between it and the next.
const LAPPED := 1.0006
const STREAM_WIDE := 4.0
const STREAM_BANK := 7.5
## In how many ways a minor river may bend by chance, and in how many directions more, near and far, to keep off buildings.
const BENDS := 14
const WAYS_ROUND := 12

const DRY_LAND := 0
const WOODED := 2
const HILLS := 1
const MOUNTAINS := 2
## How much water there is in the cell of a port, for it to come up to its quays on every side it lies on and to stay out of the
## streets along the others, which its yard stands between.
const BY_QUAYS := 0.8

## The first cell of the land here, up and left of the player's own map where land for sale lies around it.
var first := Vector2i.ZERO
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
## Cells that are not the player's yet, and those where nothing shows, past all that is for sale.
var locked := PackedByteArray()
var gone := PackedByteArray()
## What the land is sold by; its lots cut across the cells at their edge.
var lots: MapLots
## Cells that lie level under what is built on them, and those whose grass is kept short.
var level := PackedByteArray()
var mown := PackedByteArray()
## Where streets run along a cell: a bit for each of its sides, in the order of the core's, then one for each corner
## a street leaves away from it, and one more where the ground of a town lies in it.
var streets := PackedInt32Array()
var peaks := PackedFloat32Array()
var ground := ShaderMaterial.new()
## How high the ground of each cell stands at its corners and its middle, side by side in its row, for what is
## laid over the picture to lie on it.
var ups: ImageTexture
var _ups: Image
var _ups_stale := false
## The way from the middle of a cell to the middle of each of its sides, in the order of the core's.
var ways := PackedVector2Array()
var _banks_of_brooks := ShaderMaterial.new()
var _brook := ShaderMaterial.new()
var _rough := FastNoiseLite.new()
var _sunward := Vector2(MapLook.sun_way().x, MapLook.sun_way().z).normalized()
var _chunks := {}
## Chunks to lay anew, those in hand now and the rest in their order, the nearest to `looked_at` last.
var _dirty := {}
var _laying := {}
var _next := []
var _ordered_from := Vector2.INF
## The place in the middle of the picture, in metres.
var looked_at := Vector2.ZERO
var _jobs := MapJobs.new(5)


func _init() -> void:
	_rough.seed = 7
	_rough.frequency = 1.0 / 55.0
	_rough.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_rough.fractal_octaves = 3
	var nap: Texture2D = load("res://textures/meadow_nap.png")
	var rough := MapLook.noise()
	ground.shader = GROUND
	for one: ShaderMaterial in [_banks_of_brooks, _brook]:
		one.shader = STREAM
	for one: ShaderMaterial in [ground, _banks_of_brooks, _brook]:
		one.set_shader_parameter("meadow_nap", nap)
		one.set_shader_parameter("rough", rough)
		one.set_shader_parameter("meadow_turn", GameView.YAW)
		one.set_shader_parameter("sun", MapLook.sun_way())
	_brook.set_shader_parameter("bank", STREAM_BANK)
	_banks_of_brooks.set_shader_parameter("bank", STREAM_BANK)
	ground.set_shader_parameter("nothing", MapLook.NOTHING)
	# where several meet the water of all lies over the banks of each
	_banks_of_brooks.set_shader_parameter("only_banks", true)
	_banks_of_brooks.render_priority = -5
	_banks_of_brooks.next_pass = _brook
	_brook.render_priority = -4


## Reads the whole land anew, the player's and what is for sale around it; every chunk is laid again.
func read() -> void:
	var around: Variant = Core.ask("land_around") if Core.has("land_around") else null
	var land: Dictionary = Core.land() if around == null else around
	first = Vector2i.ZERO if around == null else -Vector2i(int(around.left), int(around.top))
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
	ways = Core.points("edge_normals")
	for k in ways.size():
		ways[k] *= Core.METRES / 2.0
	mates = PackedInt32Array(land.corner_mates)
	beside = PackedInt32Array(land.edge_mates)
	var layers: Dictionary = land.layers
	terrain = PackedInt32Array(layers.terrain)
	relief = PackedInt32Array(layers.relief)
	streams = PackedInt32Array(layers.stream)
	var plants := PackedInt32Array(layers.vegetation)
	var heat := PackedInt32Array(layers.temperature)
	for array: PackedByteArray in [locked, gone]:
		array.resize(many)
	for i in many:
		var shown := 0 if around == null else int(around.shown[i])
		locked[i] = int(shown == 1 or around == null and land.locked != null and land.locked[i] != 0)
		gone[i] = int(shown == 2)
	for array: PackedByteArray in [level, wooded, mown]:
		array.resize(many)
	level.fill(0)
	mown.fill(0)
	streets.resize(many)
	streets.fill(0)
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
	# mountains end where nothing shows any more, rather than being cut there
	for i in many:
		if gone[i] == 0:
			continue
		for k in range(i * sides, (i + 1) * sides):
			if beside[k] >= 0:
				level[beside[k]] = 1
	bends.resize(many)
	for i in many:
		bends[i] = _bend(i, 0)
	_ups = Image.create_empty(cols * (sides + 1), rows, false, Image.FORMAT_RF)
	ups = ImageTexture.create_from_image(_ups)
	for x in range(0, cols, CHUNK):
		for y in range(0, rows, CHUNK):
			_dirty[Vector2i(x, y) / CHUNK] = true
	lots.part(self)
	for one: ShaderMaterial in [ground, _banks_of_brooks, _brook]:
		lots.tell(one)


static func _chance(p: Vector2) -> float:
	return absf(fmod(sin(p.x * 12.9898 + p.y * 78.233) * 43758.5453, 1.0))


## The part of the plain the map takes, in metres.
func bounds() -> Rect2:
	return Rect2(centres[0], centres[many - 1] - centres[0])


func index_of(cell: Vector2i) -> int:
	return (cell.y - first.y) * cols + cell.x - first.x


func cell_of(i: int) -> Vector2i:
	@warning_ignore("integer_division")
	return Vector2i(i % cols, i / cols) + first


## The cell whose middle is nearest a place on the plain, by its index.
func nearest(place: Vector2) -> int:
	var size := _chunk_size() / CHUNK
	var guess := Vector2i(((place - centres[0]) / size).round())
	var found := 0
	var least := INF
	for y in range(maxi(guess.y - 1, 0), mini(guess.y + 1, rows - 1) + 1):
		for x in range(maxi(guess.x - 1, 0), mini(guess.x + 1, cols - 1) + 1):
			var away := centres[y * cols + x].distance_squared_to(place)
			if away < least:
				least = away
				found = y * cols + x
	return found


## Whether the edge of a lot runs through a cell.
func on_rim(i: int) -> bool:
	if lots.reach == 0.0:
		return false
	for k in range(i * sides, (i + 1) * sides):
		var other := beside[k]
		if other >= 0 and (locked[other] != locked[i] or gone[other] != gone[i]):
			return true
	return false


func has(cell: Vector2i) -> bool:
	return Rect2i(first, Vector2i(cols, rows)).has_point(cell)


func chunk_of(cell: Vector2i) -> Vector2i:
	return (cell - first) / CHUNK


## The cells of a chunk.
func block_of(chunk: Vector2i) -> Rect2i:
	return Rect2i(first + chunk * CHUNK, Vector2i.ONE * CHUNK).intersection(Rect2i(first, Vector2i(cols, rows)))


## Whether some of a block of cells is water and some land.
func has_shore(block: Rect2i) -> bool:
	var wet := 0
	for y in range(block.position.y, block.end.y):
		var i := index_of(Vector2i(block.position.x, y))
		for x in block.size.x:
			wet += int(terrain[i + x] != 0)
	return wet > 0 and wet < block.get_area()


## Whether a place lies so near to a side of its cell past which there is water.
func on_shore(place: Vector2, near: float) -> bool:
	var i := nearest(place)
	for way in ways:
		var long := way.length()
		if (place - centres[i]).dot(way) / long > long - near:
			var next := beside[i * sides + _edge_towards(way)]
			if next >= 0 and terrain[next] != 0:
				return true
	return false


## The chunks that lie in a part of the plain, in metres, the nearest to its middle last.
func chunks_in(part: Rect2) -> Array[Vector2i]:
	var size := _chunk_size()
	var lo := Vector2i(((part.position - centres[0]) / size).floor()).maxi(0)
	var hi := Vector2i(((part.end - centres[0]) / size).floor()).min(Vector2i(cols - 1, rows - 1) / CHUNK)
	var found: Array[Vector2i] = []
	for x in range(lo.x, hi.x + 1):
		for y in range(lo.y, hi.y + 1):
			found.append(Vector2i(x, y))
	var middle := (part.get_center() - centres[0]) / size - Vector2.ONE / 2.0
	found.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return middle.distance_squared_to(a) > middle.distance_squared_to(b))
	return found


## The cells whose middles lie in a part of the plain, in metres, and those round them.
func cells_in(part: Rect2) -> Rect2i:
	var size := _chunk_size() / CHUNK
	var lo := Vector2i(((part.position - centres[0]) / size).floor()) - Vector2i.ONE
	var hi := Vector2i(((part.end - centres[0]) / size).ceil()) + Vector2i.ONE
	return Rect2i(first + lo, hi - lo).intersection(Rect2i(first, Vector2i(cols, rows)))


## The box round everything that stands in a block of cells.
func room_of(block: Rect2i) -> AABB:
	var a := centres[index_of(block.position)]
	var b := centres[index_of(block.end - Vector2i.ONE)]
	return AABB(Vector3(a.x - 2.0 * reach, -5.0, a.y - 2.0 * reach), Vector3(b.x - a.x + 4.0 * reach, HIGHEST + 40.0, b.y - a.y + 4.0 * reach))


func _chunk_size() -> Vector2:
	return (centres[many - 1] - centres[0]) / Vector2(cols, rows) * CHUNK


## Tells which cells have something built on them, so that they lie level, which have their wood cleared and
## which short grass all over.
## Gives whether trees may stand otherwise there now.
func build_on(cell: Vector2i, stands: bool, cleared: bool, short := false) -> bool:
	var i := index_of(cell)
	var was := trodden(i)
	var wood := float(wooded[i] != 0 and not cleared)
	# flat land lies the same whatever stands on it
	var changed := lands[i].r != wood or level[i] != int(stands) and relief[i] != 0
	level[i] = int(stands)
	mown[i] = int(short)
	lands[i].r = wood
	if changed:
		_lay_round(i)
	elif was != trodden(i):
		_dirty[chunk_of(cell)] = true
	return changed


## Tells what grows in a cell of land now, by its number, as forests come and go: only where nothing that clears them
## stands. Gives whether that shows.
func plant(cell: Vector2i, vegetation: int) -> bool:
	var i := index_of(cell)
	wooded[i] = int(vegetation == WOODED and relief[i] != MOUNTAINS)
	var own := Color(wooded[i], float(vegetation == DRY_LAND), lands[i].b, 0.0)
	if own == lands[i]:
		return false
	lands[i] = own
	_lay_round(i)
	return true


## Lets the water in as far as the quays of a port, or back out once that is gone. Gives whether that changed.
func moor(cell: Vector2i, port: bool) -> bool:
	var i := index_of(cell)
	var wet := BY_QUAYS if port and wet_sides(i) != 0 else float(terrain[i] != 0)
	if is_equal_approx(lands[i].a, wet):
		return false
	lands[i].a = wet
	_lay_round(i)
	return true


## Has the ground of a cell laid anew, and that of the chunks round it, as lands run into each other where they meet.
func _lay_round(i: int) -> void:
	_dirty[chunk_of(cell_of(i))] = true
	for k in range(i * sides * 3, (i + 1) * sides * 3):
		if mates[k] >= 0:
			_dirty[chunk_of(cell_of(mates[k]))] = true


## Tells where streets run along a cell (`streets`), so that its ground is level beside them. Gives whether that changed.
func run_streets(cell: Vector2i, along: int) -> bool:
	var i := index_of(cell)
	if streets[i] == along:
		return false
	var was := trodden(i)
	streets[i] = along
	if _rises(i) or was != trodden(i):
		_dirty[chunk_of(cell)] = true
	return true


## How much of the wild grass is missing from a cell: hardly any grows in orchards and the gardens of a town, and none where it is paved.
func trodden(i: int) -> float:
	if streets[i] >> (2 * sides) & 1:
		return 1.0
	var round_ := 0
	for k in sides:
		round_ += streets[i] >> k & 1
	return 0.88 if mown[i] != 0 or level[i] != 0 and round_ > 2 else 0.0


## The sides of a cell past which there is water, bit by bit.
func wet_sides(i: int) -> int:
	var found := 0
	for k in sides:
		var next := beside[i * sides + _edge_towards(ways[k])]
		if next >= 0 and terrain[next] != 0:
			found |= 1 << k
	return found


## What is left of a cell when so many metres from the middle of every street along it and so many from every side past which
## there is water are taken off, from its middle.
func beside_streets(i: int, wide: float, shore: float) -> PackedVector2Array:
	var left := corners
	var wet := wet_sides(i)
	for k in sides:
		if (streets[i] | wet) >> k & 1:
			var way := ways[k].normalized()
			var along := way.orthogonal() * 2.0 * reach
			var edge := way * (ways[k].length() - (shore if wet >> k & 1 else wide))
			var before := PackedVector2Array([edge + along, edge - along, edge - along - way * 3.0 * reach, edge + along - way * 3.0 * reach])
			left = Geometry2D.intersect_polygons(left, before)[0]
	return left


## How much of its height the ground of a cell keeps at a spot beside the streets along it.
func _beside_streets(i: int, off: Vector2) -> float:
	if streets[i] == 0:
		return 1.0
	var room := INF
	for k in sides:
		if streets[i] >> k & 1:
			var way := ways[k].normalized()
			room = minf(room, ways[k].length() - off.dot(way))
		if streets[i] >> (sides + k) & 1:
			var between := (ways[k] + ways[(k + 1) % sides]).normalized() * reach
			room = minf(room, off.distance_to(between))
	return smoothstep(LEVEL_BESIDE.x, LEVEL_BESIDE.y, room)


## Whether the ground rises there; a minor river runs through a level valley between the hills.
func _rises(i: int) -> bool:
	return level[i] == 0 and terrain[i] == 0 and (relief[i] == MOUNTAINS or (relief[i] == HILLS and streams[i] == 0))


## How high the ground stands over the plain at a place, in metres, in a cell known to hold it.
func height(i: int, p: Vector2) -> float:
	if not _rises(i):
		return 0.0
	var off := p - centres[i]
	if relief[i] == HILLS:
		return _hill(i, off) * _beside_streets(i, off)
	for k in sides:
		var a := corners[k]
		var b := corners[(k + 1) % sides]
		var det := a.cross(b)
		var u := off.cross(b) / det
		var v := a.cross(off) / det
		if u >= -1e-4 and v >= -1e-4:
			var foot_a := _corner_height(i, k)
			var foot_b := _corner_height(i, (k + 1) % sides)
			return _craggy(p, peaks[i] * (1.0 - u - v) + foot_a * u + foot_b * v) * _beside_streets(i, off)
	return 0.0


## How high the ground stands at a corner of a cell, or in its middle past the last.
func up_at(i: int, corner: int) -> float:
	return height(i, centres[i] + (corners[corner] * 0.999 if corner < sides else Vector2.ZERO))


func _hill(i: int, off: Vector2) -> float:
	return _on_hill(_shape_of_hill(i), off).x


## Some hills are long and some round, none reaching past its cell: where one's top is, the way it lies, how far it
## reaches along that and across, one through the square of each, and how high it is.
func _shape_of_hill(i: int) -> PackedFloat32Array:
	var one := _chance(centres[i])
	var other := _chance(centres[i].orthogonal())
	var wide := lerpf(20.0, 33.0, other)
	return PackedFloat32Array([(one - 0.5) * 8.0, (other - 0.5) * 8.0, cos(TAU * one), sin(TAU * one), 1.0 / (33.0 * 33.0), 1.0 / (wide * wide), peaks[i]])


## How high a hill is at a spot of its cell, and how steeply it rises there to the east and to the south.
static func _on_hill(shape: PackedFloat32Array, off: Vector2) -> Vector3:
	var x := off.x - shape[0]
	var y := off.y - shape[1]
	var along := x * shape[2] - y * shape[3]
	var across := x * shape[3] + y * shape[2]
	var left := 1.0 - along * along * shape[4] - across * across * shape[5]
	if left <= 0.0:
		return Vector3.ZERO
	var steep := -4.0 * shape[6] * left
	return Vector3(shape[6] * left * left, steep * (along * shape[4] * shape[2] + across * shape[5] * shape[3]), steep * (across * shape[5] * shape[2] - along * shape[4] * shape[3]))


func _craggy(p: Vector2, up: float) -> float:
	return _crag(_rough.get_noise_2dv(p), up)


static func _crag(noise: float, up: float) -> float:
	return maxf(0.0, up + (noise - 0.1) * minf(up, 24.0) * 0.75)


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
		if mates[m] >= 0 and gone[mates[m]] == 0:
			sum += lands[mates[m]]
			met += 1.0
	return sum / met


## How squarely the land beside the water at a corner of a cell, or in its middle for less than nothing, stands before the
## sun: from 1 where it lies towards that to -1, and 0 with no water near.
func _before_sun(i: int, k: int) -> float:
	var towards := Vector2.ZERO
	if k < 0:
		for m in sides:
			var next := beside[i * sides + m]
			if next >= 0 and gone[next] == 0:
				towards += (centres[next] - centres[i]).normalized() * (1.0 - lands[next].a)
	else:
		towards = -corners[k].normalized() * (1.0 - lands[i].a)
		for m in range((i * sides + k) * 3, (i * sides + k) * 3 + 3):
			if mates[m] >= 0 and gone[mates[m]] == 0:
				towards += (centres[mates[m]] - centres[i] - corners[k]).normalized() * (1.0 - lands[mates[m]].a)
	return towards.normalized().dot(_sunward) if towards.length() > 0.01 else 0.0


func _process(_delta: float) -> void:
	if not _dirty.is_empty():
		var middle := (looked_at - centres[0]) / _chunk_size() - Vector2.ONE / 2.0
		if _next.size() != _dirty.size() or middle.distance_to(_ordered_from) > 0.5:
			_ordered_from = middle
			_next = _dirty.keys()
			_next.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return middle.distance_squared_to(a) > middle.distance_squared_to(b))
	while not _next.is_empty() and _jobs.room() > 0 and not _laying.has(_next[-1]):
		var key: Vector2i = _next.pop_back()
		_dirty.erase(key)
		_laying[key] = true
		_jobs.start(_lay.bind(key))
	for one: Array in _jobs.taken():
		laid.emit()
		_laying.erase(one[0])
		_show(one[0], one[1], one[2])
		_ups.blit_rect(one[3], Rect2i(Vector2i.ZERO, one[3].get_size()), Vector2i(one[0].x * (sides + 1), one[0].y) * CHUNK)
		_ups_stale = true
	if _ups_stale:
		_ups_stale = false
		ups.update(_ups)


## Whether the ground of a part of the map, in metres, lies there as it is now.
func done(part: Rect2) -> bool:
	var size := _chunk_size()
	for key: Vector2i in _dirty.keys() + _laying.keys():
		if part.intersects(Rect2(centres[0] + Vector2(key) * size, size)):
			return false
	return true


func _exit_tree() -> void:
	_jobs.finish()


func _show(key: Vector2i, land: ArrayMesh, brooks: ArrayMesh) -> void:
	if not _chunks.has(key):
		var pair := [MeshInstance3D.new(), MeshInstance3D.new()]
		pair[0].material_override = ground
		pair[1].material_override = _banks_of_brooks
		for one: MeshInstance3D in pair:
			one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(one)
		_chunks[key] = pair
	_chunks[key][0].mesh = land
	_chunks[key][1].mesh = brooks


## The ground laid in a part of the map, in metres.
func laid_in(part: Rect2) -> Array[Mesh]:
	var found: Array[Mesh] = []
	for key in chunks_in(part):
		if _chunks.has(key) and _chunks[key][0].mesh != null:
			found.append(_chunks[key][0].mesh)
	return found


## One chunk's ground, on a thread of its own.
func _lay(key: Vector2i) -> Array:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colours := PackedColorArray()
	var uvs := PackedVector2Array()
	var heats := PackedVector2Array()
	var index := PackedInt32Array()
	var brook := Banks.new()
	var measured := PackedFloat32Array()
	var rim := PackedVector2Array()
	for corner in corners:
		rim.append(corner * LAPPED)
	for y in range(key.y * CHUNK, mini((key.y + 1) * CHUNK, rows)):
		for x in range(key.x * CHUNK, mini((key.x + 1) * CHUNK, cols)):
			var i := y * cols + x
			for k in sides + 1:
				measured.append(up_at(i, k))
			if gone[i] != 0 and not on_rim(i):
				continue
			var own := lands[i]
			var here := centres[i]
			var shade := Vector2(trodden(i), float(locked[i]))
			var cuts := 1
			if _rises(i):
				cuts = HILL_CUTS if relief[i] == HILLS else ROCK_CUTS
			var met := PackedColorArray()
			var before := PackedFloat32Array()
			for k in sides:
				met.append(corner_lands(i, k))
				before.append(_before_sun(i, k))
			before.append(_before_sun(i, -1))
			if cuts == 1:
				var from := verts.size()
				verts.append(Vector3(here.x, 0, here.y))
				colours.append(own)
				heats.append(Vector2(warmth[i], before[-1]))
				for k in sides:
					verts.append(Vector3(here.x + rim[k].x, 0, here.y + rim[k].y))
					colours.append(met[k])
					heats.append(Vector2(warmth[i], before[k]))
					index.append_array([from, from + 1 + k, from + 1 + (k + 1) % sides])
				for k in sides + 1:
					normals.append(Vector3.UP)
					uvs.append(shade)
			else:
				var rocky := relief[i] == MOUNTAINS
				var hill := PackedFloat32Array() if rocky else _shape_of_hill(i)
				for k in sides:
					var a := rim[k]
					var b := rim[(k + 1) % sides]
					var from := verts.size()
					var foot_a := 0.0
					var foot_b := 0.0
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
							var rough := 0.0
							var on_hill := Vector3.ZERO
							if rocky:
								rough = _rough.get_noise_2dv(p)
								up = _crag(rough, peaks[i] * (1.0 - u - v) + foot_a * u + foot_b * v)
							else:
								on_hill = _on_hill(hill, off)
								up = on_hill.x
							if streets[i] != 0:
								up *= _beside_streets(i, off)
							heights.append(up)
							verts.append(Vector3(p.x, up, p.y))
							colours.append(own * (1.0 - u - v) + met[k] * u + met[(k + 1) % sides] * v)
							uvs.append(shade)
							heats.append(Vector2(warmth[i], before[-1] * (1.0 - u - v) + before[k] * u + before[(k + 1) % sides] * v))
							var e := 1.5
							var dx := 0.0
							var dz := 0.0
							if streets[i] != 0:
								dx = (height(i, p + Vector2(e, 0)) - height(i, p - Vector2(e, 0))) / (2.0 * e)
								dz = (height(i, p + Vector2(0, e)) - height(i, p - Vector2(0, e))) / (2.0 * e)
							elif rocky:
								# the slope of the plane between the middle and two corners, and of the crags on it
								var det := a.cross(b)
								var rise_a := foot_a - peaks[i]
								var rise_b := foot_b - peaks[i]
								var crags := minf(up, 24.0) * 0.75 / e
								dx = (rise_a * b.y - rise_b * a.y) / det + (_rough.get_noise_2d(p.x + e, p.y) - rough) * crags
								dz = (rise_b * a.x - rise_a * b.x) / det + (_rough.get_noise_2d(p.x, p.y + e) - rough) * crags
							else:
								dx = on_hill.y
								dz = on_hill.z
							normals.append(Vector3(-dx, 1.0, -dz).normalized())
					var row := from
					for m in cuts:
						var long := cuts + 1 - m
						for n in long - 1:
							index.append_array([row + n, row + long + n, row + n + 1])
							if n < long - 2:
								index.append_array([row + n + 1, row + long + n, row + long + n + 1])
						row += long
			if streams[i] != 0 and terrain[i] == 0:
				_run_brook(i, brook)
	var land: ArrayMesh = null if verts.is_empty() else _mesh(verts, normals, uvs, index, colours, heats)
	var brooks: ArrayMesh = null
	if not brook.verts.is_empty():
		var up := PackedVector3Array()
		up.resize(brook.verts.size())
		up.fill(Vector3.UP)
		brooks = _mesh(brook.verts, up, brook.uvs, brook.index, brook.colours)
	@warning_ignore("integer_division")
	var tall := measured.size() / (sides + 1) / mini(CHUNK, cols - key.x * CHUNK)
	return [key, land, brooks, Image.create_from_data(measured.size() / tall, tall, false, Image.FORMAT_RF, measured.to_byte_array())]


## The minor rivers of a chunk, a band between the two banks of each.
class Banks:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	var colours := PackedColorArray()


func _run_brook(i: int, brook: Banks) -> void:
	var tone := Color(1.0 - locked[i], 0.0, 0.0)
	for told: Array in brooks_of(i):
		var both: Array[PackedVector2Array] = [told[0], told[1]]
		var clear: PackedFloat32Array = told[2]
		for n in clear.size():
			tone.a = clear[n]
			var from := brook.verts.size()
			var across := (both[1][n] - both[0][n]).normalized().dot(_sunward)
			for bank in 2:
				tone.g = 0.5 + 0.5 * across * (2.0 * bank - 1.0)
				var p := centres[i] + both[bank][n]
				brook.verts.append(Vector3(p.x, 0.05, p.y))
				brook.uvs.append(Vector2(2.0 * bank - 1.0, 1.0) * Vector2(STREAM_BANK, STREAM_WIDE))
				brook.colours.append(tone)
			if n > 0:
				brook.index.append_array([from - 2, from - 1, from, from - 1, from + 1, from])


## The minor rivers of a cell from its middle, both banks of each and how clearly it shows there: from one edge one
## crosses to another in one bend, or up to its spring, straight over every edge so that it meets the next cell's.
func brooks_of(i: int) -> Array[Array]:
	return _brooks(i, bends[i])


func _brooks(i: int, bend: Vector2) -> Array[Array]:
	const OUT := 9.0
	var outs: Array[Vector2] = []
	var into_water: Array[bool] = []
	for k in ways.size():
		if streams[i] >> k & 1:
			outs.append(ways[k])
			var next := beside[i * sides + _edge_towards(ways[k])]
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


## One of the ways a minor river may bend through a cell, the later ones the wider.
func _bend(i: int, choice: int) -> Vector2:
	if choice >= BENDS:
		return Vector2.from_angle(TAU * choice / WAYS_ROUND) * (12.0 + 8.0 * ((choice - BENDS) / WAYS_ROUND))
	var at := centres[i] + Vector2(3.1, 5.7) * choice
	return Vector2(_chance(at) - 0.5, _chance(at + Vector2(3, 5)) - 0.5) * (16.0 if choice == 0 else 34.0)


## Has the minor river of a cell bend clear of what stands there: circles, the x and y of the middle of each and how far it
## reaches, in metres.
func bend_round(i: int, circles: PackedVector3Array) -> void:
	if streams[i] == 0:
		return
	var best := _bend(i, 0)
	var most := -INF
	for choice in BENDS + 2 * WAYS_ROUND if not circles.is_empty() else 0:
		var bend := _bend(i, choice)
		var room := INF
		for pair: Array in _brooks(i, bend):
			for n in pair[0].size():
				var spot: Vector2 = (pair[0][n] + pair[1][n]) / 2.0 + centres[i]
				for circle in circles:
					room = minf(room, spot.distance_to(Vector2(circle.x, circle.y)) - circle.z)
		if room > most + 0.5:
			most = room
			best = bend
		if room > STREAM_BANK:
			break
	if best != bends[i]:
		bends[i] = best
		_dirty[chunk_of(cell_of(i))] = true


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
