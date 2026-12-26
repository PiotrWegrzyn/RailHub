class_name StreetWorks
extends RefCounted
## What is built into streets: the low walls of the bridges they cross minor rivers on, and what lies between the
## rails where track crosses them on the level.

## Half as long as the wall of a bridge is, how high and how thick, in metres, and how long its stones are.
const WALL := Vector3(7.4, 0.85, 0.46)
const STONE := 0.92
## In the numbers of a street: that a minor river runs under it, or over it where it is a track, which fords those.
const OVER_WATER := 8
const TRACK := 1
## How far from the middle of a street its walls stand, by what it is surfaced with.
const OUT: Array[float] = [0.0, 2.9, 4.6, 6.1, 6.1]
const PLANKS: Shader = preload("res://game/map/planks.gdshader")
## What each road is surfaced with (street.gdshader): which of the pavings, how far that repeats and its tint.
const ROADS := [[7, 6.0, Color(1.2, 1.2, 1.2)], [6, 8.4, Color(1.3, 1.28, 1.2)], [0, 8.4, Color(1.3, 1.3, 1.3)], [0, 8.4, Color(0.99, 1.03, 1.0)], [7, 6.0, Color(1.2, 1.2, 1.2)]]
## How high the tops of the rails lie, how far below them what lies between them, and how far past the outer rails
## that reaches before it slopes down over how far, in metres; a track of earth has no more than planks along the rails.
const RAILS := 0.482
const BELOW := 0.02
const PAST := 1.35
const SLOPE := 2.1
const PAST_ON_TRACK := 1.05
const SLOPE_ON_TRACK := 0.12

## The fences along the streets before buildings: which model stands for each style the core counts them by, how far
## from the middle of its cell one runs, and how many lengths it is of, how far apart.
const FENCES: Array[String] = ["railings_0", "pickets_0", "railings_0", "hedge_0", "railings_0", "rails_0", "rails_0#4", "rails_0#5", "dry_wall_0"]
const FENCE_OUT := 29.9
## What gardens and parks are fenced with, and how near to the water past the side of a cell they need none, in metres.
const FENCED_WITH: Array[String] = ["pickets", "railings", "rails", "hedge", "wattle", "dry_wall", "chains"]
const BY_WATER := 8.5
const LENGTHS := 5
## How many lengths of fence stand along a third of a square's side.
const SQUARE_THIRD := 3
## In the core's number of those that lie on the bed of track, what stands for each of them, from one end to the other.
const ON_TRACK: Array[int] = [1, 4, 16, 8, 2]
## What stands between the name of a thing painted over and the number of its colour.
const PAINTED := "#"
const LENGTH := 6.88
## The colours of rarity, which gates are painted in, then those of the rails round pigs and round cattle.
const PAINTS: Array[Color] = [Color8(86, 190, 92), Color8(78, 140, 232), Color8(168, 92, 222), Color8(232, 186, 52), Color(1.0, 0.33, 0.25), Color(2.2, 2.3, 2.5)]

## How far round some things the grass is worn away, in metres, as in the look trial's villages (district_kit.py), and
## the places trodden bare that are things of their own, how far those reach.
const WORN := {
	"well": 1.7, "pump": 1.3, "swing": 1.6, "haystack": 2.6, "woodpile": 1.5, "chopping_block": 1.7, "hen_house": 1.9, "sty": 2.9, "privy": 1.0,
	"shed": 1.8, "kennel": 1.1, "feeding_hens": 1.4, "chopping": 0.8, "trough": 1.6, "pen": 3.0, "round_bench": 1.6, "village_bench": 0.7,
	"on_a_bench": 0.7, "water_butt": 0.7, "garden_barrow": 0.6, "compost": 1.7, "seesaw": 1.6, "slide": 1.5, "climbing_frame": 1.8, "goal": 1.8,
}
const TRODDEN := {"trodden_0": Vector2(3.2, 2.6), "trodden_1": Vector2(4.4, 3.4)}
const WORN_UP := 0.035
## Things of many small ones about a place, between which the grass goes on.
const SCATTERED: Array[String] = ["flock", "few_hens", "brood", "windfalls", "ferns", "ewes", "few_ewes"]
## Kinds of buildings with a fence round them, what each is fenced with and how the core numbers that.
static var _fenced := {}
static var _styles := []
static var _rooms := {}
static var _wall: ArrayMesh
static var _stone := StandardMaterial3D.new()
static var _made := {}
static var _paints := {}


## A wall of a bridge along x, its road on the side of -z.
static func wall() -> ArrayMesh:
	if _wall != null:
		return _wall
	_stone.vertex_color_use_as_albedo = true
	_stone.roughness = 1.0
	_stone.metallic_specular = 0.1
	var tones := RandomNumberGenerator.new()
	tones.seed = 3
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var many := roundi(2.0 * WALL.x / STONE)
	for course in 3:
		var shift := 0.5 * (course % 2)
		for n in many + course % 2:
			var from := maxf(-WALL.x, -WALL.x + (n - shift) * STONE)
			var to := minf(WALL.x, -WALL.x + (n + 1 - shift) * STONE)
			var tall := WALL.y / 3.0
			_block(st, Vector3((from + to) / 2.0, tall * (course + 0.5) - 0.02, 0.0), Vector3(to - from - 0.02, tall - 0.012, WALL.z), tones.randf_range(0.82, 1.06))
	for n in many:
		_block(st, Vector3(-WALL.x + (n + 0.5) * STONE, WALL.y + 0.07, 0.0), Vector3(STONE - 0.015, 0.15, WALL.z + 0.16), tones.randf_range(0.98, 1.14))
	for end: float in [-1.0, 1.0]:
		_block(st, Vector3(end * (WALL.x + 0.2), 0.52, 0.0), Vector3(0.72, 1.12, 0.74), 1.02)
		_block(st, Vector3(end * (WALL.x + 0.2), 1.14, 0.0), Vector3(0.88, 0.16, 0.9), 1.14)
	st.index()
	st.set_material(_stone)
	_wall = st.commit()
	return _wall


static func _block(st: SurfaceTool, middle: Vector3, size: Vector3, tone: float) -> void:
	st.set_color(Color(0.50 * tone, 0.475 * tone, 0.43 * tone))
	for axis in 3:
		for side: float in [-1.0, 1.0]:
			if axis == 1 and side < 0.0:
				continue
			var out := Vector3.ZERO
			out[axis] = side
			var across := Vector3.ZERO
			across[(axis + 1) % 3] = 1.0
			var up := out.cross(across)
			st.set_normal(out)
			var corners := []
			for spot: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
				corners.append(middle + (out + across * spot.x + up * spot.y) * size / 2.0)
			for k: int in [0, 2, 1, 0, 3, 2]:
				st.add_vertex(corners[k])


## Where the walls of bridges stand in a cell whose streets `edges` tells of, one number for each of its sides.
static func walls(land: MapLand, i: int, edges: PackedInt32Array, corner: Callable) -> Array[Transform3D]:
	var found: Array[Transform3D] = []
	for k in land.sides:
		if not edges[k] & OVER_WATER or edges[k] % OVER_WATER == TRACK:
			continue
		var a: Vector2 = land.corners[corner.call(k - 1)]
		var b: Vector2 = land.corners[corner.call(k)]
		var middle := (a + b) / 2.0
		var at: Vector2 = land.centres[i] + middle - middle.normalized() * OUT[edges[k] % OVER_WATER]
		found.append(Transform3D(Basis(Vector3.UP, -(b - a).angle()), Vector3(at.x, 0.0, at.y)))
	return found


## What lies between and beside the rails of track that far from its middle over so much of its length: of planks (1),
## slabs of concrete (2) or rubber (3), the road climbing to it surfaced as that is. It runs along x.
static func planks(spread: float, half_long: float, made: int, road: int) -> ArrayMesh:
	var key := [snappedf(spread, 0.01), snappedf(half_long, 0.01), made, road]
	if _made.has(key):
		return _made[key]
	var paint := [made, road]
	if not _paints.has(paint):
		_paints[paint] = ShaderMaterial.new()
		_paints[paint].shader = PLANKS
		for told: Array in [["made", made], ["paving", load("res://textures/paving.webp")], ["road", ROADS[road][0]], ["repeats", ROADS[road][1]], ["tint", ROADS[road][2]]]:
			_paints[paint].set_shader_parameter(told[0], told[1])
	var top := RAILS - BELOW
	var flat := spread + (PAST_ON_TRACK if road == TRACK else PAST)
	var foot := flat + (SLOPE_ON_TRACK if road == TRACK else SLOPE)
	var line := [[-foot, 0.04], [-flat, top], [flat, top], [foot, 0.04]]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for n in 3:
		var a: Array = line[n]
		var b: Array = line[n + 1]
		var out := Vector3(0.0, b[0] - a[0], -(b[1] - a[1])).normalized()
		st.set_normal(out)
		for spot: Array in [[-1, a], [1, a], [1, b], [-1, a], [1, b], [-1, b]]:
			st.set_uv(Vector2(spot[0] * half_long, spot[1][0]))
			st.set_uv2(Vector2(0.0, float(n == 1)))
			st.add_vertex(Vector3(spot[0] * half_long, spot[1][1], spot[1][0]))
	for end: float in [-1.0, 1.0]:
		st.set_normal(Vector3(end, 0, 0))
		var corners := line.map(func(one: Array) -> Vector3: return Vector3(end * half_long, one[1], one[0]))
		corners.append_array([Vector3(end * half_long, 0.0, foot), Vector3(end * half_long, 0.0, -foot)])
		for n in range(1, corners.size() - 1):
			for k: int in ([0, n + 1, n] if end < 0.0 else [0, n, n + 1]):
				st.set_uv(Vector2(half_long, corners[k].z))
				st.set_uv2(Vector2.ZERO)
				st.add_vertex(corners[k])
	st.set_material(_paints[paint])
	_made[key] = st.commit()
	return _made[key]


static func fenced(kind: String) -> bool:
	if _fenced.is_empty():
		var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Core.TABLES + "/streets.json"))
		_fenced = told.scenery.FENCES
		_styles = told.fences.STYLES
	return _fenced.has(kind)


## The model of a length of the fence round a kind of building that has one, and that of the gate in it, painted as rare as it is.
static func fence_of(kind: String) -> String:
	return FENCES[_styles.find(_fenced[kind])]


static func gate_of(kind: String) -> String:
	return "%s_gate_0%s%d" % [fence_of(kind).get_slice("_0", 0), PAINTED, MapGlow.rarity(kind)]


## The lengths of fences the core tells of as things of their own, by name x, y and the way each faces, three each; a
## gate has the number of its colour after its name. `on_track` tells which of the lengths of each would lie on the bed
## of track, where it stops short, as it does where one of the buildings of its cell stands (`roofs`, as MapBuildings has
## them), but in cells laid out to stand `within` theirs (MapBuildings.yards), which only their minor rivers part; on squares those draw
## fences of their own (MapYard.fence_round).
static func fences(land: MapLand, told: PackedInt32Array, on_track: PackedInt32Array, roofs: Dictionary, within := {}) -> Dictionary:
	var found := {}
	for at in range(0, told.size(), 5):
		@warning_ignore("integer_division")
		var short := on_track[at / 5]
		var cell := Vector2i(told[at + 1], told[at])
		var here := land.centres[land.index_of(cell)]
		if land.sides == 4 and within.has(cell):
			continue
		# on squares a fence runs along a third of a side, three of the nine lengths that close it: the core tells the
		# side and four times which third
		var square := land.sides == 4
		var third := told[at + 2] / 4 if square else 0
		var turn := 90.0 * (told[at + 2] % 4) if square else 360.0 / land.sides * told[at + 2]
		var out := Vector2.from_angle(deg_to_rad(turn))
		for n in SQUARE_THIRD if square else LENGTHS:
			if not square and short & ON_TRACK[n]:
				continue
			var gated: bool = told[at + 4] > 0 and n == (SQUARE_THIRD / 2 if square else LENGTHS / 2)
			var name_ := FENCES[told[at + 3]]
			if gated:
				name_ = "%s_gate_0%s%d" % [name_.get_slice("_0", 0), PAINTED, told[at + 4] - 1]
			var along := 2.0 * FENCE_OUT / (3 * SQUARE_THIRD) * (third * SQUARE_THIRD + n - 3 * SQUARE_THIRD / 2) if square else LENGTH * (n - LENGTHS / 2)
			var spot := here + out * FENCE_OUT + out.orthogonal() * -1.0 * along
			if within.has(cell):
				if within[cell].any(func(water: PackedVector2Array) -> bool: return _over(water, spot - here, out.orthogonal() * LENGTH / 2.0)):
					continue
			elif roofs.get(cell, []).any(func(roof: Array) -> bool: return _runs_into(roof[3], spot, out.orthogonal() * LENGTH / 2.0)):
				continue
			var row: PackedFloat32Array = found.get(name_, PackedFloat32Array())
			row.append_array([spot.x, spot.y, turn])
			found[name_] = row
	return found


## Whether a length of fence from its middle so far to either side stands over water.
static func _over(water: PackedVector2Array, middle: Vector2, half: Vector2) -> bool:
	return [-0.8, -0.3, 0.3, 0.8].any(func(share: float) -> bool: return Geometry2D.is_point_in_polygon(middle + half * share, water))


## The things of a block of cells without the lengths of fence that would stand in the water past its shore.
static func open_to_water(land: MapLand, things: Dictionary) -> void:
	for name_: String in things:
		if not FENCED_WITH.any(func(kind: String) -> bool: return name_.begins_with(kind)):
			continue
		var all: PackedFloat32Array = things[name_]
		var kept := PackedFloat32Array()
		for k in range(0, all.size(), 3):
			if not land.on_shore(Vector2(all[k], all[k + 1]), BY_WATER):
				kept.append_array(all.slice(k, k + 3))
		things[name_] = kept


## What part of the ground a thing takes up from its middle, or wears bare round it.
static func room_of(name_: String) -> Rect2:
	if _rooms.has(name_):
		return _rooms[name_]
	var room := Rect2()
	var body := StreetModels.mesh(name_)
	if body != null and name_.substr(0, name_.rfind("_")) not in SCATTERED:
		var box := body.get_aabb()
		room = Rect2(box.position.x, box.position.z, box.size.x, box.size.z)
	var bare := bare_round(name_)
	if bare != Vector2.ZERO:
		var worn_ := Rect2(-bare, 2.0 * bare)
		room = room.merge(worn_) if room.has_area() else worn_
	_rooms[name_] = room
	return room


## How far round a thing the grass is worn away, either way, or how far a place trodden bare reaches.
static func bare_round(name_: String) -> Vector2:
	return TRODDEN.get(name_, Vector2.ONE * float(WORN.get(name_.substr(0, name_.rfind("_")), 0.0)))


## Whether a length of fence from its middle so far either way comes over a part of the plain.
static func _runs_into(room: Rect2, middle: Vector2, half: Vector2) -> bool:
	const STEPS := 6
	for n in STEPS + 1:
		if room.has_point(middle + half * (2.0 * n / STEPS - 1.0)):
			return true
	return false


## What a multimesh of the bare ground among these things holds: under those that wear the grass away, but on what is
## paved, and where people tread. `told` as the core's "streets" gives it, with the cells whose ground is "laid" already.
static func worn(land: MapLand, told: Dictionary) -> PackedFloat32Array:
	var paved: Dictionary = told.get("laid", {}).duplicate()
	var cells: PackedInt32Array = told.cells
	var grounds: PackedInt32Array = told.grounds
	@warning_ignore("integer_division")
	for n in cells.size() / 2:
		if grounds.slice(land.sides * n, land.sides * (n + 1)).has(2):
			paved[land.index_of(Vector2i(cells[2 * n + 1], cells[2 * n]))] = true
	var found := PackedFloat32Array()
	for name_: String in told.things:
		var reach := bare_round(name_)
		if reach == Vector2.ZERO:
			continue
		var all: PackedFloat32Array = told.things[name_]
		for k in range(0, all.size(), 3):
			var spot := Vector2(all[k], all[k + 1])
			if paved.has(land.nearest(spot)):
				continue
			var turn := MapCrowd.basis_of(all[k + 2])
			var x := turn.x * (reach.x + 1.0)
			var z := turn.z * (reach.y + 1.0)
			found.append_array([x.x, 0.0, z.x, spot.x, 0.0, 1.0, 0.0, WORN_UP, x.z, 0.0, z.z, spot.y, reach.x, reach.y, 0.0, 0.0])
	return found
