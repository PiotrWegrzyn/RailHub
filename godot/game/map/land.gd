class_name MapLand
extends Node3D
## The land of the map in chunks of cells, each one mesh: plains, hills one by one over level valleys, mountains with
## winding ridges, water, and minor rivers as bands over it. Land something is built on lies level. How high the ground
## stands the core works out (core/src/uplands.hpp), the same as the Python game drew it. How the lands run into each
## other is worked out where cells meet at their corners, so nothing here knows how many of them a cell has.

## Some of the ground was laid.
signal laid

const CHUNK := 16
const GROUND: Shader = preload("res://game/map/ground.gdshader")
const STREAM: Shader = preload("res://game/map/stream.gdshader")
## As high as any mountain stands, in metres.
const HIGHEST := 150.0
## The way to the light hills and mountains are drawn in, as the camera stands: low, from the left and from behind.
const LOW_LIGHT := Vector3(-0.733, 0.539, -0.410)
## The ground is drawn cut more coarsely, in three steps, from where so many metres are less than two pixels: until then
## ridges and narrow bands of snow would be seen to change.
const COARSER: Array[float] = [6.0, 12.0, 30.0]
## How much bigger than it is the ground of a cell is laid, so that no gap shows between it and the next.
const LAPPED := 1.0006
const STREAM_WIDE := 4.0
const STREAM_BANK := 7.5
## In how many ways a minor river may bend by chance, and in how many directions more, near and far, to keep off buildings.
const BENDS := 14
const WAYS_ROUND := 12

## How much water there is on squares at the ends of a side by which a river one cell wide runs on, and at a corner by which
## two of its cells touch alone; and how far from there track is still laid across.
const OVER_SIDE := 0.667
const OVER_CORNER := 0.80
const CROSSING := 14.0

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
## Cells all of which lies level under what is built on them, and by cell the strips that do, as MapLevelGround tells of them.
var level := PackedByteArray()
var strips := {}
## How finely the ground of each cell is cut, from its middle to its edge; 0 for none that ever rises.
var cuts := PackedInt32Array()
## How high the ground stands (core/src/uplands.hpp).
var shape: RefCounted
## What land lies where, for shaders, and whether forests came or went since it was drawn.
static var _climate: ImageTexture
var _climate_dots := PackedByteArray()
var _climate_wide := Vector2i.ONE
var _climate_part := Rect2(0.0, 0.0, 1.0, 1.0)
var _climate_stale := false
var _climate_jobs := MapJobs.new(1)
## Where streets run along a cell: a bit for each of its sides, in the order of the core's, then one for each corner
## a street leaves away from it, and one more where the ground of a town lies in it.
var streets := PackedInt32Array()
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
	ground.set_shader_parameter("low_light", low_light())
	ground.set_shader_parameter("across", MapLook.view_basis().x)
	ground.set_shader_parameter("upward", MapLook.view_basis().y)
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
	for array: PackedByteArray in [level, wooded]:
		array.resize(many)
	level.fill(0)
	strips.clear()
	streets.resize(many)
	streets.fill(0)
	lands.resize(many)
	warmth.resize(many)
	for i in many:
		var wet := terrain[i] != 0
		var rock := not wet and relief[i] == MOUNTAINS
		var wood := not wet and not rock and plants[i] == WOODED
		wooded[i] = int(wood)
		lands[i] = Color(float(wood), float(not wet and plants[i] == DRY_LAND), float(rock), float(wet))
		warmth[i] = [-1.0, 0.0, 1.0][heat[i]]
	for i in many:
		if lands[i].b > 0.5:
			lands[i].r = _wood_round(i)
	_raise(land)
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


func _raise(land: Dictionary) -> void:
	# mountains end where nothing shows any more, rather than being cut there
	var ends := PackedInt32Array()
	ends.resize(many)
	for i in many:
		if gone[i] == 0:
			continue
		ends[i] = 1
		for k in range(i * sides, (i + 1) * sides):
			if beside[k] >= 0:
				ends[beside[k]] = 1
	var towards := MapLook.view_basis().z
	var light := low_light()
	# threads still laying the land as it was keep the one they have
	shape = ClassDB.instantiate("RailCore")
	shape.raise({"grid": land.grid, "layers": land.layers, "edge_mates": land.edge_mates, "gone": ends, "afar": PackedInt32Array(Array(locked)), "metres": Core.METRES,
		"first_middle": PackedFloat32Array([land.centres[0], land.centres[1]]), "towards": Vector2(towards.x, towards.z).normalized(),
		"light": [light.x, light.z, light.y]})
	cuts = shape.cuts()
	_tell_climate(shape.climate())


## What land lies at a place: how hot, how cold, how barren and how wooded by nature it is there, each running softly into
## the next.
func climate_at(p: Vector2) -> Color:
	var at := Vector2i(((p - _climate_part.position) / _climate_part.size * Vector2(_climate_wide)).floor()).clamp(Vector2i.ZERO, _climate_wide - Vector2i.ONE)
	var k := 4 * (at.y * _climate_wide.x + at.x)
	return Color(_climate_dots[k] / 255.0, _climate_dots[k + 1] / 255.0, _climate_dots[k + 2] / 255.0, _climate_dots[k + 3] / 255.0)


## Tells every shader what land lies where (lands.gdshaderinc).
func _tell_climate(told: Dictionary) -> void:
	_climate_dots = told.lands.to_byte_array()
	_climate_wide = Vector2i(told.cols, told.rows)
	_climate_part = Rect2(told.from[0], told.from[1], told.size[0], told.size[1])
	var picture := Image.create_from_data(told.cols, told.rows, false, Image.FORMAT_RGBA8, _climate_dots)
	if _climate == null or Vector2i(_climate.get_size()) != picture.get_size():
		_climate = ImageTexture.create_from_image(picture)
	else:
		_climate.update(picture)
	RenderingServer.global_shader_parameter_set(&"land_climate", _climate)
	RenderingServer.global_shader_parameter_set(&"land_climate_lies", Vector4(told.from[0], told.from[1], told.size[0], told.size[1]))


static func low_light() -> Vector3:
	return Basis(Vector3.UP, GameView.YAW) * LOW_LIGHT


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


## Whether any land here is hot, cold or dry, and so no meadow.
func has_other_lands() -> bool:
	for i in many:
		if terrain[i] == 0 and gone[i] == 0 and (warmth[i] != 0.0 or lands[i].g > 0.0):
			return true
	return false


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


## Tells what of a cell lies level under what is built there, all of it or strips (MapLevelGround), and whether its wood is
## cleared. Gives cells whose trees may stand otherwise now, one at least of every chunk with any.
func build_on(cell: Vector2i, whole: bool, under: PackedFloat32Array, cleared: bool) -> Array[Vector2i]:
	var i := index_of(cell)
	var wood := 0.0 if cleared else _wood_round(i) if lands[i].b > 0.5 else float(wooded[i] != 0)
	var stale: Array[Vector2i] = []
	if lands[i].r != wood:
		lands[i].r = wood
		_lay_round(i)
		for y in range(-1, 2):
			for x in range(-1, 2):
				if has(cell + Vector2i(x, y)):
					stale.append(cell + Vector2i(x, y))
	if level[i] == int(whole) and strips.get(cell, PackedFloat32Array()) == under:
		return stale
	level[i] = int(whole)
	if under.is_empty():
		strips.erase(cell)
	else:
		strips[cell] = under
	shape.settle(i, whole, under)
	# flat land lies the same whatever stands on it
	for near in _levelled_by(cell):
		_dirty[near] = true
		stale.append(block_of(near).position)
	return stale


## The chunks where the ground rises otherwise once a cell comes to lie level, or no longer does: further for what stands
## among mountains, before which the view is kept open.
func _levelled_by(cell: Vector2i) -> Array[Vector2i]:
	var reach_ := 5 if relief[index_of(cell)] == MOUNTAINS else 3
	var round_it := Rect2i(cell, Vector2i.ONE).grow(reach_).intersection(Rect2i(first, Vector2i(cols, rows)))
	var found: Array[Vector2i] = []
	for y in range(round_it.position.y, round_it.end.y):
		for x in range(round_it.position.x, round_it.end.x):
			var chunk := chunk_of(Vector2i(x, y))
			if cuts[index_of(Vector2i(x, y))] != 0 and chunk not in found:
				found.append(chunk)
	return found


## Tells what grows in a cell of land now, by its number, as forests come and go: only where nothing that clears them
## stands. Gives whether that shows.
func plant(cell: Vector2i, vegetation: int) -> bool:
	var i := index_of(cell)
	wooded[i] = int(vegetation == WOODED and relief[i] != MOUNTAINS)
	shape.plant(i, vegetation)
	_climate_stale = _climate_stale or warmth[i] != 0.0
	var own := Color(_wood_round(i) if lands[i].b > 0.5 else float(wooded[i]), float(vegetation == DRY_LAND), lands[i].b, 0.0)
	if own == lands[i]:
		return false
	lands[i] = own
	_lay_round(i)
	for k in range(i * sides, (i + 1) * sides):
		if beside[k] >= 0 and lands[beside[k]].b > 0.5:
			lands[beside[k]].r = _wood_round(beside[k])
			_lay_round(beside[k])
	return true


## How much of the land round the cell of a mountain is wood: as much climbs its slopes.
func _wood_round(i: int) -> float:
	var sum := 0.0
	for k in range(i * sides, (i + 1) * sides):
		sum += float(beside[k] >= 0 and wooded[beside[k]] != 0)
	return sum / sides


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
	shape.run_streets(i, along)
	if was != trodden(i):
		_dirty[chunk_of(cell)] = true
	for near in _levelled_by(cell):
		_dirty[near] = true
	return true


## How much of the wild grass is missing from a cell: all of it where a town laid a lawn or paving, none in gardens and orchards,
## which lie on the land's own grass.
func trodden(i: int) -> float:
	return float(streets[i] >> (2 * sides) & 1)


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


## Whether any of the ground of a cell may rise.
func rises(i: int) -> bool:
	return cuts[i] != 0 and level[i] == 0


## How high the ground stands over the plain at a place, in metres.
func height(p: Vector2) -> float:
	return shape.height(p.x, p.y)


## The same of many places at once.
func heights(places: PackedVector2Array) -> PackedFloat32Array:
	return shape.heights(places.to_byte_array().to_float32_array())


## How the land lies at spots of a cell from its middle, four numbers each: how high it stands, how hilly it is, how much
## more light its slope catches than the plain, and how far up a mountain it is: 1 at the line above which no tree stands.
func lies_at(here: Vector2, spots: PackedVector2Array) -> PackedFloat32Array:
	return shape.lies((Transform2D(0.0, here) * spots).to_byte_array().to_float32_array())


## How high the ground stands at a corner of a cell, or in its middle past the last.
func up_at(i: int, corner: int) -> float:
	return height(centres[i] + (corners[corner] if corner < sides else Vector2.ZERO)) if cuts[i] != 0 else 0.0


## How much of each land there is at a corner of a cell.
func corner_lands(i: int, k: int) -> Color:
	var sum := lands[i]
	var met := 1.0
	for m in range((i * sides + k) * 3, (i * sides + k) * 3 + 3):
		if mates[m] >= 0 and gone[mates[m]] == 0:
			sum += lands[mates[m]]
			met += 1.0
	sum /= met
	if met == 4.0:
		sum.a = maxf(sum.a, _river_at(cell_of(i) - Vector2i(int(corners[k].x < 0.0), int(corners[k].y < 0.0))))
	return sum


## How much water a river has where four cells meet, the first of them the one up and left, for it to run on there though
## half of them are land: over a side only one cell wide, or over a corner two cells of water touch by alone, unless
## something is laid across it. 0 where none does.
func _river_at(first_of: Vector2i) -> float:
	var right := first_of + Vector2i(1, 0)
	var below := first_of + Vector2i(0, 1)
	var last := first_of + Vector2i.ONE
	var wet := [_is_wet(first_of), _is_wet(right), _is_wet(below), _is_wet(last)]
	if wet.count(true) != 2:
		return 0.0
	if wet[0] == wet[3]:
		var corner := centres[index_of(first_of)] + (centres[index_of(last)] - centres[index_of(first_of)]) / 2.0
		for one: Vector2i in [right, below] if wet[0] else [first_of, last]:
			var under: PackedFloat32Array = strips.get(one, PackedFloat32Array())
			for n in range(0, under.size(), 5):
				var near := Geometry2D.get_closest_point_to_segment(corner, Vector2(under[n], under[n + 1]), Vector2(under[n + 2], under[n + 3]))
				if near.distance_to(corner) < under[n + 4] + CROSSING:
					return 0.0
		return OVER_CORNER
	# the cells past the other end of the side the two of water share
	var on := Vector2i(0, -1) if wet[0] and wet[1] else Vector2i(0, 1) if wet[2] and wet[3] else Vector2i(-1, 0) if wet[0] else Vector2i(1, 0)
	var past: Array = [first_of, right] if on.y < 0 else [below, last] if on.y > 0 else [first_of, below] if on.x < 0 else [right, last]
	return 0.0 if _is_wet(past[0] + on) or _is_wet(past[1] + on) else OVER_SIDE


func _is_wet(cell: Vector2i) -> bool:
	return has(cell) and terrain[index_of(cell)] != 0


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
		_jobs.start(_lay.bind(key, shape))
	for one: Array in _jobs.taken():
		laid.emit()
		_laying.erase(one[0])
		_show(one[0], one[1], one[2])
		_ups.blit_rect(one[3], Rect2i(Vector2i.ZERO, one[3].get_size()), Vector2i(one[0].x * (sides + 1), one[0].y) * CHUNK)
		_ups_stale = true
	if _climate_stale and _climate_jobs.room() > 0:
		_climate_stale = false
		_climate_jobs.start(_work_climate.bind(shape))
	for told: Dictionary in _climate_jobs.taken():
		_tell_climate(told)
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
	_climate_jobs.finish()


func _work_climate(by: RefCounted) -> Dictionary:
	return by.climate()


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
func _lay(key: Vector2i, by: RefCounted) -> Array:
	var cells := PackedInt32Array()
	var own := PackedFloat32Array()
	var met := PackedFloat32Array()
	var shade := PackedFloat32Array()
	var before := PackedFloat32Array()
	var brook := Banks.new()
	var spots := PackedFloat32Array()
	for y in range(key.y * CHUNK, mini((key.y + 1) * CHUNK, rows)):
		for x in range(key.x * CHUNK, mini((key.x + 1) * CHUNK, cols)):
			var i := y * cols + x
			for k in sides + 1:
				var spot := centres[i] + (corners[k] if k < sides else Vector2.ZERO)
				spots.append_array([spot.x, spot.y])
			if gone[i] != 0 and not on_rim(i):
				continue
			cells.append(i)
			var mine := lands[i]
			own.append_array([mine.r, mine.g, mine.b, mine.a])
			shade.append_array([trodden(i), float(locked[i])])
			for k in sides:
				var at := corner_lands(i, k)
				met.append_array([at.r, at.g, at.b, at.a])
				before.append(_before_sun(i, k))
			before.append(_before_sun(i, -1))
			if streams[i] != 0 and terrain[i] == 0:
				_run_brook(i, brook)
	var land: ArrayMesh = null
	if not cells.is_empty():
		land = _cut_ground(by.lay({"cells": cells, "own": own, "met": met, "shade": shade, "before": before, "lapped": LAPPED}))
	var brooks: ArrayMesh = null
	if not brook.verts.is_empty():
		var up := PackedVector3Array()
		up.resize(brook.verts.size())
		up.fill(Vector3.UP)
		brooks = _mesh(brook.verts, up, brook.uvs, brook.index, brook.colours)
	var measured: PackedFloat32Array = by.heights(spots)
	@warning_ignore("integer_division")
	var tall := measured.size() / (sides + 1) / mini(CHUNK, cols - key.x * CHUNK)
	return [key, land, brooks, Image.create_from_data(measured.size() / tall, tall, false, Image.FORMAT_RF, measured.to_byte_array())]


## The mesh of the ground the core cut, coarser where it is seen from further than its triangles can be told apart.
static func _cut_ground(cut: Dictionary) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = cut.verts.to_byte_array().to_vector3_array()
	arrays[Mesh.ARRAY_NORMAL] = cut.normals.to_byte_array().to_vector3_array()
	arrays[Mesh.ARRAY_COLOR] = cut.colours.to_byte_array().to_color_array()
	arrays[Mesh.ARRAY_TEX_UV] = cut.uvs.to_byte_array().to_vector2_array()
	arrays[Mesh.ARRAY_CUSTOM0] = cut.rock.to_byte_array()
	arrays[Mesh.ARRAY_INDEX] = cut.index
	var coarser := {}
	var least: int = cut.index.size()
	for k in COARSER.size():
		var index: PackedInt32Array = cut["index_%d" % (k + 1)]
		if index.size() < least:
			least = index.size()
			coarser[COARSER[k]] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], coarser, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	return mesh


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
