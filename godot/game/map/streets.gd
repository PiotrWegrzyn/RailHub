class_name MapStreets
extends Node3D
## The streets of towns, the ground between them and what stands there and goes along them, a chunk of cells at
## a time as it is first looked at: from afar pictures, from close by models, a few cells at a time.

const STREET: Shader = preload("res://game/map/street.gdshader")
const WORN: Shader = preload("res://game/map/worn.gdshader")
## How far over the ground the pavings lie, in metres.
const UP := 0.03
## From how many pixels a metre what stands in streets shows at all.
const THINGS_FROM := 0.5
## How many cells across and down models are stood at once, and for how many microseconds of each frame; for how many
## what threads have made is put up, and past how many no other chunk is made ready for them.
const PATCH := 4
const STOOD_FOR := 4000
const SHOWN_FOR := 3000
const BEGUN_FOR := 1500
## What there is to do for a chunk: its ground, all that stands on it, of that only the trees, which show from further
## off, or only the pictures anew.
enum { GROUND, THINGS, TREES, PICTURES }
## How far trees keep from the middle of a street, in metres, and in how many steps along it that is looked after.
const FREE := 8.5
const FREE_ALONG := 6

var land: MapLand
var woods: MapWoods
var cards: Cards
var buildings: MapBuildings
## Gives what the core's "streets" says of a block of cells, or no more than their ground.
var asks := func(rows: Array, cols: Array, only_ground: bool) -> Dictionary: return Core.ask("streets", {"rows": rows, "cols": cols, "ground": only_ground})
var _paint := ShaderMaterial.new()
var _bare := ShaderMaterial.new()
var _sheet := PlaneMesh.new()
var _crowd := MapCrowd.new()
var _models := MapThings.new()
var _works := MapThings.new()
var _grounds := {}
var _worn := {}
## Chunks whose ground is laid, those whose things are put up, with what those are, those whose trees are, and what is to
## be done, the most pressing last: [chunk, what].
var _laid := {}
var _dressed := {}
var _planted := {}
var _wanted: Array[Array] = []
## Chunks put up without some of their pictures, and how many lots of those had been taken by then.
var _lacking := {}
## What the core said stands in chunks whose things are the next to be put up.
var _heard := {}
## What is under way, so that nothing older comes in after it.
var _in_hand := {}
## The part of the map last looked at, and how many pixels a metre was then.
var _seen := Rect2()
var _seen_dots := 0.0
var _jobs := MapJobs.new()
## Patches of cells whose models stand, and whether as things are now; and those to be stood, the nearest last.
var _stood := {}
var _near: Array[Vector2i] = []
var _first_corner := 0
## Whether the land's corners go round the way the core's sides do (1), as on hexagons, or the other way (-1).
var _round := 1


func _init() -> void:
	_paint.shader = STREET
	_paint.render_priority = -3
	_bare.shader = WORN
	_bare.render_priority = -2
	for paint: ShaderMaterial in [_paint, _bare]:
		paint.set_shader_parameter("paving", load("res://textures/paving.webp"))
	_sheet.size = Vector2(2.0, 2.0)
	for part: Node in [_crowd, _models, _works]:
		add_child(part)
	_crowd.taken.connect(_take_up_pictures)
	StreetModels.ask()


func prepare(over: MapLand, trees: MapWoods, pictures: Cards) -> void:
	land = over
	for paint: ShaderMaterial in [_paint, _bare]:
		paint.set_shader_parameter("rough", land.ground.get_shader_parameter("rough"))
	land.lots.tell(_paint)
	woods = trees
	cards = pictures
	# which of the land's corners lies between the first side and the second
	var ways := Core.points("edge_normals")
	var between := (ways[0] + ways[1]).normalized()
	var most := -INF
	for k in land.sides:
		var near := land.corners[k].normalized().dot(between)
		if near > most:
			most = near
			_first_corner = k
	var after := (ways[1] + ways[2]).normalized()
	var on := land.corners[posmod(_first_corner + 1, land.sides)].normalized().dot(after)
	var back := land.corners[posmod(_first_corner - 1, land.sides)].normalized().dot(after)
	_round = 1 if on >= back else -1


## Lays the chunks that lie in a part of the map, in metres, at so many pixels a metre: first all of their ground, then
## what stands there, then the pictures some had to do without.
func look_at_part(part: Rect2, dots: float) -> void:
	_seen = part
	_seen_dots = dots
	_wanted.clear()
	var chunks := land.chunks_in(part)
	if dots >= THINGS_FROM:
		for key in chunks:
			if _dressed.has(key) and _lacking.get(key, _crowd.lots) < _crowd.lots:
				_wanted.append([key, PICTURES])
		for key in chunks:
			if not _dressed.has(key):
				_wanted.append([key, THINGS])
	elif dots >= MapWoods.SEEN_FROM:
		for key in chunks:
			if not _planted.has(key):
				_wanted.append([key, TREES])
	for key in chunks:
		if not _laid.has(key):
			_wanted.append([key, GROUND])


## Stands the models of the cells in a part of the map, in metres, and takes away those far from it; none for a part
## without size.
func stand_in_part(part: Rect2) -> void:
	_near.clear()
	if not part.has_area():
		return
	var cells := land.cells_in(part)
	if not cells.has_area():
		return
	var lo := _patch_of(cells.position)
	var hi := _patch_of(cells.end - Vector2i.ONE)
	var kept := Rect2i(lo, hi - lo + Vector2i.ONE).grow(3)
	for patch: Vector2i in _stood.keys():
		if not kept.has_point(patch):
			_models.clear(patch)
			_stood.erase(patch)
	for x in range(lo.x, hi.x + 1):
		for y in range(lo.y, hi.y + 1):
			if not _stood.get(Vector2i(x, y), false):
				_near.append(Vector2i(x, y))
	var middle := Vector2(lo + hi) / 2.0
	_near.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return middle.distance_squared_to(a) > middle.distance_squared_to(b))


func _patch_of(cell: Vector2i) -> Vector2i:
	return (cell - land.first) / PATCH


## Takes up where streets run now in a block of cells: the ground beside them lies level and no wild tree stands
## there. Gives the cells where that changed.
func survey(block: Rect2i) -> Array[Vector2i]:
	var told: Dictionary = asks.call([block.position.y, block.end.y], [block.position.x, block.end.x], true)
	var cells: PackedInt32Array = told.cells
	var along := {}
	@warning_ignore("integer_division")
	for n in cells.size() / 2:
		var bits := 0
		for k in land.sides:
			var at := land.sides * n + k
			bits |= int(told.edges[at] != 0) << k | int(told.spokes[at] != 0) << (land.sides + k) | int(told.grounds[at] != 0) << (2 * land.sides)
		along[Vector2i(cells[2 * n + 1], cells[2 * n])] = bits
	# and where one ran till now
	for cell: Vector2i in [block.position] if block.size == Vector2i.ONE else woods.streets.keys():
		if not along.has(cell) and block.has_point(cell):
			along[cell] = 0
	var changed: Array[Vector2i] = []
	for cell: Vector2i in along:
		if not land.run_streets(cell, along[cell]):
			continue
		changed.append(cell)
		if along[cell] == 0:
			woods.streets.erase(cell)
		else:
			woods.streets[cell] = _kept_free(cell, along[cell])
	return changed


## Circles along the streets of a cell that no tree stands in, as the woods keep them.
func _kept_free(cell: Vector2i, along: int) -> PackedVector3Array:
	var here := land.centres[land.index_of(cell)]
	var found := PackedVector3Array()
	for k in land.sides:
		var a := land.corners[_corner(k - 1)]
		var b := land.corners[_corner(k)]
		if along >> k & 1:
			for n in FREE_ALONG + 1:
				var spot := here + a.lerp(b, float(n) / FREE_ALONG)
				found.append(Vector3(spot.x, spot.y, FREE))
		elif along >> (land.sides + k) & 1:
			found.append(Vector3(here.x + b.x, here.y + b.y, FREE))
	return found


## What stands in some cells changed: when next looked at it is laid anew, and till then shows as it was.
func forget(cells: Array) -> void:
	for cell: Vector2i in cells:
		_laid.erase(land.chunk_of(cell))
		_dressed.erase(land.chunk_of(cell))
		_heard.erase(land.chunk_of(cell))
		_planted.erase(land.chunk_of(cell))
		if _stood.has(_patch_of(cell)):
			_stood[_patch_of(cell)] = false


func forget_all() -> void:
	_crowd.begin_anew()
	_laid.clear()
	_dressed.clear()
	_heard.clear()
	_planted.clear()
	for patch: Vector2i in _stood:
		_stood[patch] = false


func done() -> bool:
	return _wanted.is_empty() and not _jobs.busy() and _crowd.done() and _near.is_empty()


func _process(_delta: float) -> void:
	if not StreetModels.ready():
		return
	var put_off: Array[Array] = []
	var began := Time.get_ticks_usec()
	while not _wanted.is_empty() and _jobs.room() > 0 and Time.get_ticks_usec() - began < BEGUN_FOR:
		var next: Array = _wanted.pop_back()
		if _in_hand.has([next[0], next[1] == GROUND]):
			put_off.append(next)
		else:
			_begin(next[0], next[1])
	put_off.reverse()
	_wanted.append_array(put_off)
	_crowd.more_to_come = not _wanted.is_empty()
	began = Time.get_ticks_usec()
	while Time.get_ticks_usec() - began < SHOWN_FOR:
		var made := _jobs.taken(1)
		if made.is_empty():
			break
		_in_hand.erase([made[0].chunk, made[0].has("ground")])
		_show(made[0])
	began = Time.get_ticks_usec()
	while not _near.is_empty() and Time.get_ticks_usec() - began < STOOD_FOR:
		_stand(_near.pop_back())


func _begin(key: Vector2i, what: int) -> void:
	var block := land.block_of(key)
	if what == GROUND:
		_laid[key] = true
		var told: Dictionary = asks.call([block.position.y, block.end.y], [block.position.x, block.end.x], true)
		if told.cells.is_empty() and not _grounds.has(key):
			return
		_jobs.start(_lay.bind(key, told))
	elif what == TREES:
		var trees: Dictionary = asks.call([block.position.y, block.end.y], [block.position.x, block.end.x], false).trees
		_planted[key] = true
		_jobs.start(_plant.bind(key, trees))
	elif what == THINGS:
		# a frame for each half, or the map would halt as it is moved
		if not _heard.has(key):
			_heard[key] = things_in(block)
			_wanted.append([key, THINGS])
			return
		var told: Dictionary = _heard[key]
		_heard.erase(key)
		_planted[key] = true
		_dressed[key] = _standing(told.things)
		_ask_for_pictures(key)
		_jobs.start(_dress.bind(key, told, _dressed[key], _crowd.album, _crowd.album.known))
	else:
		_ask_for_pictures(key)
		_jobs.start(_arrange.bind(key, _dressed[key], _crowd.album, _crowd.album.known))
	_in_hand[[key, what == GROUND]] = true


func _exit_tree() -> void:
	_jobs.finish()


## All that the core says of a block of cells, the fences there among its things, without what there is no model of.
func things_in(block: Rect2i) -> Dictionary:
	var told: Dictionary = asks.call([block.position.y, block.end.y], [block.position.x, block.end.x], false)
	if land.has_shore(block):
		StreetWorks.open_to_water(land, told.things)
	if land.sides == 4:
		_keep_off_buildings(told.things)
	var fences := StreetWorks.fences(land, told.fences, told.fences_on_track, buildings.roofs, buildings.yards)
	for name_: String in fences:
		told.things[name_] = PackedFloat32Array(told.things.get(name_, [])) + fences[name_]
	for y in range(block.position.y, block.end.y):
		for x in range(block.position.x, block.end.x):
			if buildings.yards.has(Vector2i(x, y)):
				told.get_or_add("laid", {})[land.index_of(Vector2i(x, y))] = true
			var more: Dictionary = buildings.things.get(Vector2i(x, y), {})
			for name_: String in more:
				told.things[name_] = PackedFloat32Array(told.things.get(name_, [])) + more[name_]
	for name_: String in told.things.keys():
		if StreetModels.mesh(name_) == null and not StreetWorks.TRODDEN.has(name_):
			told.things.erase(name_)
	return told


## On squares a building wider than its places stands further in from the street than the core has it, which lays the
## plots by the places alone: takes away what of the core's things a building of its cell would stand on, each thing as
## far round its spot as it is narrow, so that no pond runs under a wall. What lies on a pond's water stays only by a pond
## that does, whoever took the pond away, and the reeds by one taken away here go with it; reeds grow by brooks too.
func _keep_off_buildings(things: Dictionary) -> void:
	const POND := "pond"
	const ON_WATER: Array[String] = ["swans", "ducks", "jetty"]
	const REEDS := "reeds"
	const BY_WATER := 12.0
	var names: Array = things.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return a.begins_with(POND) and not b.begins_with(POND))
	var dry := PackedVector2Array()
	var ponds := PackedVector2Array()
	var near := func(all: PackedVector2Array, spot: Vector2) -> bool:
		return Array(all).any(func(pond: Vector2) -> bool: return pond.distance_to(spot) < BY_WATER)
	for name_: String in names:
		var model: Mesh = StreetModels.mesh(name_)
		var reach := 0.0
		if model != null:
			var box := model.get_aabb()
			reach = minf(box.size.x, box.size.z) / 2.0
		var wet: bool = ON_WATER.any(func(kind: String) -> bool: return name_.begins_with(kind))
		var all: PackedFloat32Array = things[name_]
		var kept := PackedFloat32Array()
		for i in range(0, all.size(), 3):
			var spot := Vector2(all[i], all[i + 1])
			var cell := Vector2i(floori(spot.x / Core.METRES), floori(spot.y / Core.METRES))
			var roofs: Array = buildings.roofs.get(cell, [])
			if roofs.any(func(roof: Array) -> bool: return (roof[3] as Rect2).grow(reach).has_point(spot)):
				if name_.begins_with(POND):
					dry.append(spot)
				continue
			if name_.begins_with(POND):
				ponds.append(spot)
			if (wet and not near.call(ponds, spot)) or (name_.begins_with(REEDS) and near.call(dry, spot)):
				continue
			kept.append_array(all.slice(i, i + 3))
		things[name_] = kept


## The things there are models of, without where the ground is only trodden.
static func _standing(things: Dictionary) -> Dictionary:
	var found := things.duplicate()
	for name_: String in StreetWorks.TRODDEN:
		found.erase(name_)
	return found


## Has the pictures taken that what stands in a chunk still lacks.
func _ask_for_pictures(key: Vector2i) -> void:
	_lacking.erase(key)
	for name_: String in _dressed[key]:
		var turned := {}
		var all: PackedFloat32Array = _dressed[key][name_]
		for k in range(2, all.size(), 3):
			turned[roundi(all[k])] = true
		for turn: int in turned:
			if not _crowd.has_or_wants(name_, turn):
				_lacking[key] = _crowd.lots


## Some pictures were taken. Once all are in another album the chunks in the picture are put up from that, and the rest
## when next looked at.
func _take_up_pictures(anew: bool) -> void:
	if anew:
		var near := land.chunks_in(_seen)
		_crowd.keep_only(near)
		for key: Vector2i in _dressed.keys():
			if key in near:
				_lacking[key] = -1
			else:
				_dressed.erase(key)
	look_at_part(_seen, _seen_dots)


## Shows what a thread made of a chunk in place of what was shown of it.
func _show(made: Dictionary) -> void:
	var key: Vector2i = made.chunk
	if made.has("crowd") and not (_lacking.has(key) and _crowd.keeps(key, made.album)):
		_crowd.show_chunk(key, made.crowd, made.album, land.room_of(land.block_of(key)))
	if made.has("planted"):
		woods.show_planted(key, made.planted)
	if made.has("worn"):
		_show_worn(key, made.worn)
	if made.has("ground"):
		if not _grounds.has(key):
			_grounds[key] = MeshInstance3D.new()
			_grounds[key].material_override = _paint
			_grounds[key].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(_grounds[key])
		_grounds[key].mesh = made.ground
		_works.clear(key)
		for where: Transform3D in made.walls:
			_works.put(key, StreetWorks.wall(), where, MapLayers.BODIES)
	if made.has("planks"):
		var between_rails := [key, "planks"]
		_works.clear(between_rails)
		var planks: PackedFloat32Array = made.planks
		for k in range(0, planks.size(), 6):
			var where := Transform3D(MapCrowd.basis_of(planks[k + 2]), Vector3(planks[k], 0.0, planks[k + 1]))
			@warning_ignore("integer_division")
			_works.put(between_rails, StreetWorks.planks(planks[k + 3], planks[k + 4], int(planks[k + 5]), made.roads[k / 6]), where, MapLayers.TRACK_BED)


func _show_worn(key: Vector2i, places: PackedFloat32Array) -> void:
	if not _worn.has(key):
		_worn[key] = MultiMeshInstance3D.new()
		_worn[key].material_override = _bare
		_worn[key].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_worn[key].layers = MapLayers.CROWD | MapLayers.MODELS
		add_child(_worn[key])
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = _sheet
	@warning_ignore("integer_division")
	many.instance_count = places.size() / 16
	many.buffer = places
	_worn[key].multimesh = many


## Stands the models of a patch of cells.
func _stand(patch: Vector2i) -> void:
	_models.clear(patch)
	_stood[patch] = true
	var block := Rect2i(land.first + patch * PATCH, Vector2i.ONE * PATCH).intersection(Rect2i(land.first, Vector2i(land.cols, land.rows)))
	var things := _standing(things_in(block).things)
	for name_: String in things:
		var body := StreetModels.mesh(name_)
		var paint := StreetModels.paint(name_)
		var layer := MapLayers.THIN_MODELS if MapCrowd.is_thin(name_) else MapLayers.MODELS
		var all: PackedFloat32Array = things[name_]
		for k in range(0, all.size(), 3):
			_models.put(patch, body, Transform3D(MapCrowd.basis_of(all[k + 2]), Vector3(all[k], UP, all[k + 1])), layer, true, paint)


func _arrange(key: Vector2i, things: Dictionary, album: MapCrowd.Album, pictures: Dictionary) -> Dictionary:
	return {"chunk": key, "crowd": MapCrowd.arranged(things, pictures), "album": album}


func _plant(key: Vector2i, trees: Dictionary) -> Dictionary:
	return {"chunk": key, "planted": Planted.plant(trees, cards)}


func _dress(key: Vector2i, told: Dictionary, standing: Dictionary, album: MapCrowd.Album, pictures: Dictionary) -> Dictionary:
	var roads: Array[int] = []
	var planks: PackedFloat32Array = told.planks
	for k in range(0, planks.size(), 6):
		roads.append(_road_at(Vector2(planks[k], planks[k + 1]), told.cells, told.edges))
	return {"roads": roads, "worn": StreetWorks.worn(land, told), "chunk": key, "crowd": MapCrowd.arranged(standing, pictures), "album": album, "planted": Planted.plant(told.trees, cards), "planks": told.planks}


## What the road nearest a place on the plain is surfaced with, of those along the cells of a block.
func _road_at(place: Vector2, cells: PackedInt32Array, edges: PackedInt32Array) -> int:
	var found := 0
	var least := INF
	@warning_ignore("integer_division")
	for n in cells.size() / 2:
		var here := land.centres[land.index_of(Vector2i(cells[2 * n + 1], cells[2 * n]))]
		if here.distance_to(place) > 2.0 * land.reach:
			continue
		for k in land.sides:
			var kind := edges[land.sides * n + k] % StreetWorks.OVER_WATER
			var away := place.distance_to(here + (land.corners[_corner(k - 1)] + land.corners[_corner(k)]) / 2.0)
			if kind > 0 and away < least:
				least = away
				found = kind
	return found


## The ground of a chunk's streets and squares: a wedge from the middle of each cell to each of its sides.
func _lay(key: Vector2i, told: Dictionary) -> Dictionary:
	var made := {"chunk": key, "ground": null, "walls": [] as Array[Transform3D]}
	var cells: PackedInt32Array = told.cells
	if cells.is_empty():
		return made
	var edges: PackedInt32Array = told.edges
	var spokes: PackedInt32Array = told.spokes
	var grounds: PackedInt32Array = told.grounds
	var sides := land.sides
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var runs := PackedFloat32Array()
	var beside := PackedFloat32Array()
	var leaves := PackedFloat32Array()
	@warning_ignore("integer_division")
	for n in cells.size() / 2:
		var i := land.index_of(Vector2i(cells[2 * n + 1], cells[2 * n]))
		var here := land.centres[i]
		made.walls.append_array(StreetWorks.walls(land, i, edges.slice(sides * n, sides * (n + 1)), _corner))
		for k in sides:
			var last := (k + sides - 1) % sides
			var next := (k + 1) % sides
			var a := land.corners[_corner(k - 1)]
			var b := land.corners[_corner(k)]
			var way := (b - a).normalized()
			var half := a.distance_to(b) / 2.0
			for spot: Vector2 in [Vector2.ZERO, a, b]:
				verts.append(Vector3(here.x + spot.x, UP, here.y + spot.y))
				uvs.append(Vector2((spot - (a + b) / 2.0).dot(way), absf((spot - a).cross(way))))
				runs.append_array([edges[sides * n + k], edges[sides * n + last], edges[sides * n + next], grounds[sides * n + k]])
				var before := _from_side(spot, a, land.corners[_corner(k - 2)])
				var after := _from_side(spot, b, land.corners[_corner(k + 1)])
				beside.append_array([before.x, before.y, after.x, after.y])
				leaves.append_array([spokes[sides * n + last], spokes[sides * n + k], half, way.angle()])
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = up
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_CUSTOM0] = runs
	arrays[Mesh.ARRAY_CUSTOM1] = beside
	arrays[Mesh.ARRAY_CUSTOM2] = leaves
	const FLOATS := Mesh.ARRAY_CUSTOM_RGBA_FLOAT
	made.ground = ArrayMesh.new()
	made.ground.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, FLOATS << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | FLOATS << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT | FLOATS << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT)
	return made


## The corner between a side and the next, sides counted as the core counts them and corners as the land does.
func _corner(side: int) -> int:
	return posmod(_first_corner + _round * side, land.sides)


## How far a spot lies from a side that runs from `from` to `to`, to the inside, and how far along it.
static func _from_side(spot: Vector2, from: Vector2, to: Vector2) -> Vector2:
	var way := (to - from).normalized()
	return Vector2(absf((spot - from).cross(way)), (spot - from).dot(way))
