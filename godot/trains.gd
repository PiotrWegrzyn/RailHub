extends Node3D
## The trains running on the trial's track as they do in the game (railroads.sim.trains, .railway, .signals): each
## engine's own speed, pull and time to get going, the game's stand at a station, trains keeping to the right, and a way
## set for a train only once no other holds it.
##
## Ways and signals are worked out from the rails as `track.gd` laid them (`runs`, `turnouts`) and from the scene's
## stations, so a longer line or a station more needs nothing here. The track is cut into blocks: the points of every
## turnout, up to where trains on its two tracks clear each other, and the line between them. A train holds a block of
## points, a platform or single line alone. On line where all trains run one way they follow each other.

## How far an engine of speed 1 runs in a second of play, in cells: 24 cells a month of 150 seconds.
const CELLS_A_SECOND := 24.0 / 150.0
## How many seconds an engine stands taking on fuel at every stop, and how many more for each car. An electric takes on
## none and stands only as long as it takes to change ends.
const STEAM := [5.0, 1.0]
const DIESEL := [2.0, 0.5]
const ELECTRIC := [1.0, 0.0]
## From sim/trains.py: speed, seconds to pick it up, tonnes it pulls, how much slower it runs pulling all of them,
## whether it is an express; where its chimney's mouth is, ahead of its middle and over the rails, in metres, if it has
## one; and what it stands for where that is not water and coal.
const ENGINES := {
	"stirling": [135.0 / 60.0, 12.0, 75.0, 0.3, true, Vector2(2.37, 4.07)],
	"adler": [50.0 / 60.0, 3.0, 11.0, 0.6, false, Vector2(1.34, 3.82)],
	"midland_158a": [85.0 / 60.0, 10.5, 45.0, 0.5, false, Vector2(2.68, 3.86)],
	"met_a": [60.0 / 60.0, 3.0, 22.0, 0.6, false, Vector2(3.46, 3.76)],
	"planet": [55.0 / 60.0, 12.0, 30.0, 0.5, false, Vector2(1.30, 4.24)],
	"dx_goods": [45.0 / 60.0, 50.0, 55.0, 0.3, false, Vector2(2.18, 3.90)],
	"coppernob": [50.0 / 60.0, 3.0, 16.0, 0.6, false, Vector2(2.21, 3.99)],
	"empire": [60.0 / 60.0, 45.0, 65.0, 0.3, false, Vector2(1.44, 4.47)],
	"consolidation": [65.0 / 60.0, 42.0, 125.0, 0.3, false, Vector2(3.71, 3.28)],
	"general": [90.0 / 60.0, 11.0, 35.0, 0.5, false, Vector2(1.46, 3.92)],
	"penydarren": [15.0 / 60.0, 45.0, 7.0, 0.5, false, Vector2(-2.10, 3.66)],
	"catch_me": [12.0 / 60.0, 43.0, 7.0, 0.5, false, Vector2(1.07, 3.95)],
	"salamanca": [12.0 / 60.0, 42.0, 7.0, 0.5, false, Vector2(1.86, 4.23)],
	"puffing_billy": [15.0 / 60.0, 40.0, 7.0, 0.5, false, Vector2(-2.23, 4.50)],
	"locomotion": [18.0 / 60.0, 38.0, 14.0, 0.5, false, Vector2(1.58, 3.95)],
	"rocket": [24.0 / 60.0, 36.0, 8.0, 0.5, false, Vector2(1.29, 4.40)],
	"novelty": [45.0 / 60.0, 3.0, 6.0, 0.6, false, Vector2(-1.97, 2.72)],
	"lion": [27.0 / 60.0, 35.0, 14.0, 0.5, false, Vector2(2.16, 4.13)],
	"prussian_t3": [40.0 / 60.0, 3.0, 50.0, 0.6, false, Vector2(2.69, 3.59)],
	"gladstone": [90.0 / 60.0, 10.0, 48.0, 0.5, false, Vector2(2.40, 3.99)],
	"sierra3": [80.0 / 60.0, 10.0, 65.0, 0.5, false, Vector2(2.92, 4.43)],
	"red_car": [65.0 / 60.0, 1.5, 37.0, 0.6, false, null, ELECTRIC],
	"railmotor": [55.0 / 60.0, 2.5, 23.0, 0.6, false, Vector2(5.94, 4.11)],
	"gcr_8b": [140.0 / 60.0, 10.0, 135.0, 0.3, true, Vector2(3.36, 4.07)],
	"old_maud": [50.0 / 60.0, 40.0, 250.0, 0.3, false, Vector2(4.30, 4.70)],
	"gwr_4300": [100.0 / 60.0, 9.5, 85.0, 0.5, false, Vector2(3.50, 4.01)],
	"lbscr_e2": [55.0 / 60.0, 3.0, 60.0, 0.6, false, Vector2(3.37, 3.89)],
	"ae36": [100.0 / 60.0, 6.0, 150.0, 0.5, false, null, ELECTRIC],
	"flying_scotsman": [130.0 / 60.0, 9.0, 100.0, 0.5, false, Vector2(4.22, 4.22)],
	"pannier": [65.0 / 60.0, 3.0, 70.0, 0.6, false, Vector2(3.53, 3.83)],
	"p5a": [145.0 / 60.0, 5.0, 150.0, 0.5, false, null, ELECTRIC],
	"a4": [160.0 / 60.0, 8.0, 335.0, 0.3, true, Vector2(4.29, 4.20)],
	"gg1": [160.0 / 60.0, 5.0, 335.0, 0.3, true, null, ELECTRIC],
	"et167": [80.0 / 60.0, 1.5, 101.0, 0.6, false, null, ELECTRIC],
	"ge44": [56.0 / 60.0, 2.0, 80.0, 0.6, false, null, DIESEL],
	"aec_railcar": [120.0 / 60.0, 2.0, 51.0, 0.6, false, null, DIESEL],
	"big_boy": [110.0 / 60.0, 35.0, 365.0, 0.3, false, Vector2(7.39, 4.95)],
	"ty2": [80.0 / 60.0, 38.0, 313.0, 0.3, false, Vector2(4.11, 4.46)],
	"sncf_141r": [100.0 / 60.0, 8.0, 215.0, 0.5, false, Vector2(5.18, 4.70)],
	"budd_rdc": [137.0 / 60.0, 2.0, 101.0, 0.6, false, null, DIESEL],
	"f7": [120.0 / 60.0, 7.0, 220.0, 0.5, false, null, DIESEL],
	"e8": [150.0 / 60.0, 7.0, 335.0, 0.3, true, null, DIESEL],
	"class08": [32.0 / 60.0, 2.0, 150.0, 0.6, false, null, DIESEL],
	"vt98": [90.0 / 60.0, 2.0, 101.0, 0.6, false, null, DIESEL],
	"sd24": [105.0 / 60.0, 30.0, 640.0, 0.3, false, null, DIESEL],
	"gtel": [105.0 / 60.0, 30.0, 1000.0, 0.3, false, null, DIESEL],
	"en57": [110.0 / 60.0, 1.2, 217.0, 0.6, false, null, ELECTRIC],
	"sm42": [90.0 / 60.0, 2.0, 185.0, 0.6, false, null, DIESEL],
	"shinkansen": [210.0 / 60.0, 7.0, 550.0, 0.3, true, null, ELECTRIC],
	"eu07": [125.0 / 60.0, 5.0, 335.0, 0.5, false, null, ELECTRIC],
	"de10": [85.0 / 60.0, 2.0, 220.0, 0.6, false, null, DIESEL],
	"et22": [125.0 / 60.0, 8.0, 585.0, 0.3, false, null, ELECTRIC],
	"centennial": [145.0 / 60.0, 28.0, 800.0, 0.3, false, null, DIESEL],
	"db103": [200.0 / 60.0, 4.5, 400.0, 0.5, false, null, ELECTRIC],
	"e60": [145.0 / 60.0, 5.0, 430.0, 0.5, false, null, ELECTRIC],
	"mp15": [105.0 / 60.0, 2.0, 245.0, 0.6, false, null, DIESEL],
	"su46": [120.0 / 60.0, 6.0, 400.0, 0.5, false, null, DIESEL],
	"hst": [200.0 / 60.0, 5.0, 550.0, 0.3, true, null, DIESEL],
	"kiha40": [95.0 / 60.0, 2.0, 217.0, 0.6, false, null, DIESEL],
	"tgv": [270.0 / 60.0, 6.0, 620.0, 0.3, true, null, ELECTRIC],
	"df7": [100.0 / 60.0, 2.0, 260.0, 0.6, false, null, DIESEL],
	"ac6000cw": [120.0 / 60.0, 25.0, 1150.0, 0.3, false, null, DIESEL],
	"db101": [220.0 / 60.0, 4.0, 480.0, 0.5, false, null, ELECTRIC],
	"lint": [120.0 / 60.0, 1.5, 217.0, 0.6, false, null, DIESEL],
	"iore": [80.0 / 60.0, 15.0, 1870.0, 0.3, false, null, ELECTRIC],
	"eurorunner": [140.0 / 60.0, 5.0, 700.0, 0.5, false, null, DIESEL],
	"flirt": [160.0 / 60.0, 1.0, 217.0, 0.6, false, null, ELECTRIC],
	"transrapid": [431.0 / 60.0, 5.0, 765.0, 0.0, true, null, ELECTRIC],
	"n700": [300.0 / 60.0, 4.0, 692.0, 0.3, true, null, ELECTRIC],
	"eu44": [230.0 / 60.0, 3.0, 600.0, 0.5, false, null, ELECTRIC],
	"dg6": [90.0 / 60.0, 1.5, 290.0, 0.6, false, null, DIESEL],
	"impuls": [160.0 / 60.0, 1.2, 225.0, 0.6, false, null, ELECTRIC],
	"sd70ace_t4": [113.0 / 60.0, 22.0, 1325.0, 0.3, false, null, DIESEL],
	"shen24": [120.0 / 60.0, 12.0, 1780.0, 0.3, false, null, ELECTRIC],
}
const FIRST_ENGINE := "planet"
## What a full car of the second generation weighs in the game, in tonnes, and an empty one.
const CAR_TONNES := {
	"passengers": 9.72, "dining": 7.0, "mail": 5.63, "coal": 12.9, "iron": 12.9, "bricks": 11.8, "milk": 10.8,
	"beer": 10.8, "goods": 6.04, "logs": 10.8, "planks": 9.5, "wheat": 12.9, "cattle": 8.0,
}
const EMPTY_TONNES := {"passengers": 7.0, "mail": 5.0}
const EMPTY := 4.0
## How long before a stop a train starts to brake: as long as it takes to get going, at most this many seconds. The
## game's trains stop dead.
const LONGEST_BRAKING := 12.0
## How far short of a red signal a train stands and how far behind the one it follows, and how far before the end of
## its way it asks for more, in cells.
const SIGNAL_GAP := 0.15
const FOLLOW_GAP := 0.5
const SIGHT := 2.0
## How far from each other two tracks are where trains on both clear each other, and how far behind a train's last
## buffer its track is free, in metres.
const CLEAR := 4.0
const BEHIND := 1.0
## Between one vehicle's buffers and the next one's, as `_consist` in main.gd stands them.
const COUPLING := 0.1
## A maglev hangs down round its guideway. Until it has one it is lifted, so that nothing of it is further under the rails
## than this, in metres.
const UNDER := 0.05
## A track this near a station's own is one of its platforms, in metres.
const BESIDE := 6.0
## How far a train standing at a station may reach from the station's middle: no turnout comes nearer.
const STAND := 42.0
## The crossovers between the two main tracks: their radius, how sharply they cross, the straight at either end that
## lies on the main track, and how far one is from the next.
const RADIUS := 60.0
const SLANT := 14.0
const LEAD := 6.0
const APART := 4.0
## An express passes the stations below this level on its way.
const EXPRESS_LEVEL := 4
## How long an engine takes to fade away from one end of its train, and as long to show at the other.
const FADE := 0.5
## The game's smoke: how many puffs each engine has, how far it runs from one to the next, how far they rise and fall
## behind, how big they are at first and at last, all in metres, and how many a second leave one that stands.
const PUFFS := 5
const PUFF_EVERY := 12.0
const RISE := 5.0
const DRIFT := 7.2
const PUFF := Vector2(0.34, 1.24)
const SIMMER := 0.35
## The longest step the trains take at once, in seconds.
const STEP := 1.0 / 30.0
const NEAR := 0
const FAR := 1

var cell := 72.0
var track: Node3D
var blocks: Array[Block] = []
## For every run of the track its blocks in order along it: from, to and which.
var cuts: Array = []
## Where the stations are: which run, how far along it, their level; in order along the main line, and on the branch.
var stations: Array[Station] = []
var halts: Array[Station] = []
var asked_for: Array = []
var trains: Array[Train] = []
var asks := 0
var clock := 0.0
var running := true
var smoke: MultiMesh
var spots := {}


class Station:
	var run: int
	var at: float
	var level: int


class Block:
	## Whether trains follow each other on it.
	var open := false
	var points := false
	var length := 0.0
	## Which ways trains run on it.
	var ways := {}
	## The trains it is set for, the one ahead first.
	var held: Array[Train] = []


## A train's way over the rails: stretches of runs one after the other, `starts` how far along the way each begins.
class Way:
	var runs: Array = []
	var pieces: Array = []
	var starts := PackedFloat32Array([0.0])
	var passes: Array[Pass] = []
	var length := 0.0

	func add(run: int, from: float, to: float) -> void:
		if not pieces.is_empty() and pieces[-1][0] == run and pieces[-1][2] == from:
			pieces[-1][2] = to
			length += absf(to - from)
			starts[-1] = length
			return
		pieces.append([run, from, to])
		length += absf(to - from)
		starts.append(length)

	func piece(d: float) -> int:
		var k := 0
		while k < pieces.size() - 1 and d > starts[k + 1]:
			k += 1
		return k

	func point(d: float) -> Vector2:
		var k := piece(d)
		var p: Array = pieces[k]
		return runs[p[0]].point(p[1] + (d - starts[k]) * signf(p[2] - p[1]))

	func heading(d: float) -> Vector2:
		var k := piece(d)
		var p: Array = pieces[k]
		return runs[p[0]].heading(p[1] + (d - starts[k]) * signf(p[2] - p[1])) * signf(p[2] - p[1])

	## How high over level ground the track lies there.
	func height(d: float) -> float:
		var k := piece(d)
		var p: Array = pieces[k]
		return runs[p[0]].height(p[1] + (d - starts[k]) * signf(p[2] - p[1]))

	## How far along the way a place on a run lies, or minus one.
	func along(run: int, s: float) -> float:
		for k in pieces.size():
			var p: Array = pieces[k]
			if p[0] == run and (s - p[1]) * (s - p[2]) <= 0.0:
				return starts[k] + absf(s - p[1])
		return -1.0


## A block a way runs through, and how far along the way it comes into it and out of it.
class Pass:
	var block: Block
	var from: float
	var to: float


class Vehicle:
	var node: MeshInstance3D
	var fine: MeshInstance3D
	var ends: Vector2
	## The two places it stands on the rails, ahead of its middle and behind it.
	var pivots: Vector2
	var axles := PackedFloat32Array()
	var lift := 0.0
	## Whether its front leads.
	var forward := true
	## How far its leading end is behind the train's front.
	var off := 0.0

	func length() -> float:
		return ends.x - ends.y

	## How far behind the train's front a place `x` ahead of its middle is.
	func back(x: float) -> float:
		return off + (ends.x - x if forward else x - ends.y)


class Train:
	var name: String
	var on_branch := false
	var vehicles: Array[Vehicle] = []
	## How many vehicles lead the cars, the engine and its tender, and how far behind the front the cars begin.
	var leading := 1
	var cars_at := 0.0
	var length := 0.0
	var top := 0.0
	var pickup := 0.0
	var braking := 0.0
	var express := false
	## Whether it ends in a car with a cab and red lamps of its own, so that either end of it can lead.
	var alike := false
	var fuel := STEAM
	## Where its chimney's mouth is, or null.
	var chimney: Variant = Vector2.ZERO
	## The ways it knows, out and back; those to the next end of its line, one for each platform there, and the one taken.
	var known := {}
	var ways: Array[Way] = []
	var way: Way
	var outward := true
	## How far along its way its front is, how fast it runs, and how far the way is set for it.
	var head := 0.0
	var speed := 0.0
	var cleared := 0.0
	## Where along its way it calls, and how many of those calls it has made.
	var calls := PackedFloat32Array()
	var made := 0
	var held := {}
	var wait := 0.0
	var turning := false
	var turned := false
	var asked := 0
	var arrivals := 0
	var run := 0.0

	func next_call() -> float:
		return calls[made] if made < calls.size() else INF

	func brake() -> float:
		return top / braking

	## How long it stands at a stop.
	func stands() -> float:
		return fuel[0] + fuel[1] * (vehicles.size() - leading)


## The crossovers the main line needs so that trains turning round can change to the track on their right, at whichever
## platform they stand: two past the first station, one either way, and two before the last; and one from the far track
## before a branch, where the first two are not beside it. They keep off the platforms where there is room, and off any
## slope. `stops` is the scene's list of stations and `reach` how far each one's model reaches along the track.
static func crossovers(lines: Array[Curve3D], stops: Array, reach: Callable) -> Array[Curve3D]:
	var out: Array[Curve3D] = []
	if lines.size() < 2:
		return out
	var near := lines[NEAR]
	var far := lines[FAR]
	var places := []
	for stop: Array in stops:
		var at := near.get_closest_offset(stop[1])
		if near.sample_baked(at).distance_to(stop[1]) < 1.0:
			var box: AABB = reach.call(stop)
			places.append([at, maxf(STAND, box.end.x), maxf(STAND, -box.position.x)])
	places.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	if places.size() < 2:
		return out
	var wide := near.sample_baked(0.0).distance_to(far.sample_baked(far.get_closest_offset(near.sample_baked(0.0))))
	var long := _crossing_length(wide)
	var both := 2.0 * long + APART
	var add := func(from: float, want: float, to: float, over: Array) -> void:
		var at := _level_place(near, from, want, to, long * over.size() + APART * (over.size() - 1))
		for k in over.size():
			if at >= 0.0:
				out.append(_crossover(near if over[k] else far, far if over[k] else near, at + k * (long + APART), wide))
	var past := func(k: int) -> float: return places[k][0] + places[k][1] + APART
	var short_of := func(k: int) -> float: return places[k][0] - places[k][2] - APART
	add.call(past.call(0), past.call(0), short_of.call(1), [true, false])
	for branch: Curve3D in lines.slice(FAR + 1):
		var leaves := near.get_closest_offset(branch.sample_baked(0.0))
		var k := places.size() - 1
		while k > 0 and places[k][0] > leaves:
			k -= 1
		if k > 0:
			add.call(past.call(k), past.call(k), leaves + LEAD, [false])
	var before: Array = places[-2]
	var last: Array = places[-1]
	var room := Vector2(before[0] + before[1], last[0] - last[2])
	if room.y - room.x < both:
		room = Vector2(before[0] + STAND, last[0] - STAND)
	add.call(room.x, (room.x + room.y - both) / 2.0, room.y, [false, true])
	for branch: Curve3D in lines.slice(FAR + 1):
		for stop: Array in stops:
			var at := branch.get_closest_offset(stop[1])
			if branch.sample_baked(at).distance_to(stop[1]) < 1.0 and near.sample_baked(near.get_closest_offset(stop[1])).distance_to(stop[1]) > 1.0:
				out.append(_passing(branch, at, Basis(Vector3.UP, stop[2]) * Vector3.BACK * wide))
	return out


## Where on a line between two places `long` metres of it lie on level ground, as near as can be to where they are
## wanted, or minus one.
static func _level_place(line: Curve3D, from: float, want: float, to: float, long: float) -> float:
	for k in int(maxf(want - from, to - want)) + 1:
		for at: float in [want + k, want - k]:
			if at < from - 0.01 or at + long > to + 0.01:
				continue
			var level := true
			var s := at - LEAD
			while level and s <= at + long + LEAD:
				level = absf(line.sample_baked(s).y) < 0.01
				s += 1.0
			if level:
				return at
	return -1.0


## A second track beside a halt on single line, `aside` from it, so that two trains can pass there.
static func _passing(line: Curve3D, at: float, aside: Vector3) -> Curve3D:
	var long := _crossing_length(aside.length())
	var middle := line.sample_baked(at)
	var ahead := (line.sample_baked(at + 10.0) - middle).normalized()
	var curve := Curve3D.new()
	for q in _over(aside.length()):
		curve.add_point(middle + ahead * (q.x - STAND - long) + aside.normalized() * q.y)
	var back := _over(aside.length())
	back.reverse()
	for q in back:
		curve.add_point(middle - ahead * (q.x - STAND - long) + aside.normalized() * q.y)
	curve.bake_interval = 0.5
	return curve


static func _crossing_length(wide: float) -> float:
	var turn := deg_to_rad(SLANT)
	return wide / tan(turn) + 2.0 * RADIUS * tan(turn / 2.0)


## A line leaving one straight track `at` metres along the near one and running over to the other, `wide` metres off.
static func _crossover(from: Curve3D, to: Curve3D, at: float, wide: float) -> Curve3D:
	var start := from.sample_baked(at)
	var ahead := (from.sample_baked(at + 10.0) - start).normalized()
	var over := to.sample_baked(to.get_closest_offset(start)) - start
	var aside := (over - ahead * over.dot(ahead)).normalized()
	var curve := Curve3D.new()
	for q in _over(wide):
		curve.add_point(start + ahead * q.x + aside * q.y)
	curve.bake_interval = 0.5
	return curve


## The line from one track over to another beside it, `wide` metres off: along it and across.
static func _over(wide: float) -> PackedVector2Array:
	var turn := deg_to_rad(SLANT)
	var long := _crossing_length(wide)
	var flat := PackedVector2Array([Vector2(-LEAD, 0.0)])
	for k in 13:
		var a := turn * k / 12.0
		flat.append(Vector2(sin(a), 1.0 - cos(a)) * RADIUS)
	for k in range(12, -1, -1):
		var a := turn * k / 12.0
		flat.append(Vector2(long, wide) - Vector2(sin(a), 1.0 - cos(a)) * RADIUS)
	flat.append(Vector2(long + LEAD, wide))
	return flat


## Takes a train to run: its models, front first, how far along its line it stands in the scene and whether that line
## is the branch.
func add(names: Array, line: int, head: float) -> void:
	asked_for.append([names, line, head])


## Cuts the laid track into blocks and sets the trains off. `scene` is main.gd, whose models they are.
func start(scene: Node3D, laid: Node3D, stops: Array, cell_metres: float) -> void:
	cell = cell_metres
	track = laid
	_find_stations(stops)
	_cut_blocks()
	for asked: Array in asked_for:
		var train := _made(scene, asked[0])
		train.on_branch = asked[1] > FAR
		if train.on_branch and halts.is_empty():
			continue
		trains.append(train)
	_find_ways()
	_place_all()
	_lay_smoke()
	_show(0.0)


## Lets the trains run on for so many seconds, in steps of the same length, and shows where they are.
func run_for(seconds: float) -> void:
	var steps := maxi(int(ceil(seconds / STEP - 1e-6)), 1)
	for k in steps:
		_step(seconds / steps)
	_show(seconds)


func _process(delta: float) -> void:
	if running and not trains.is_empty():
		run_for(minf(delta, 0.25))


## Whether the way past a place on the track is set for a train running the way `heading` points: a signal there is
## green.
func clear_past(at: Vector3, heading: Vector3) -> bool:
	var key := [at, heading]
	if not spots.has(key):
		var p := Vector2(at.x, at.z)
		var best := 0
		for r in track.runs.size():
			if _off_run(r, p) < _off_run(best, p) - 0.01:
				best = r
		var s: float = track._nearest(track.runs[best], p)
		spots[key] = [best, s, signf(track.runs[best].heading(s).dot(Vector2(heading.x, heading.z)))]
	var spot: Array = spots[key]
	for train in trains:
		var d := train.way.along(spot[0], spot[1])
		if d < train.head or d > train.cleared - 0.01:
			continue
		var p: Array = train.way.pieces[train.way.piece(d)]
		if signf(p[2] - p[1]) == spot[2]:
			return true
	return false


## The places where trains wait for their way, each a point on the middle of the track and the way they run there.
func signal_spots() -> Array:
	var out := []
	for r in cuts.size():
		for cut: Array in cuts[r]:
			var block: Block = cut[2]
			if block.open:
				for to: float in block.ways:
					out.append(_spot(r, cut[1] if to > 0.0 else cut[0], to))
	for list: Array[Station] in [stations, halts]:
		for train in trains:
			for outward: bool in [true, false]:
				for way: Way in _ways_of(train, outward):
					var p: Array = way.pieces[0]
					var spot := _spot(p[0], p[1] + (train.length + SIGNAL_GAP * cell) * signf(p[2] - p[1]), signf(p[2] - p[1]))
					var known := false
					for other: Array in out:
						known = known or other[0].distance_to(spot[0]) < cell / 2.0 and other[1].dot(spot[1]) > 0.0
					if not known:
						out.append(spot)
	return out


func _spot(run: int, s: float, to: float) -> Array:
	var p: Vector2 = track.runs[run].point(s)
	var way: Vector2 = track.runs[run].heading(s) * to
	return [Vector3(p.x, 0.0, p.y), Vector3(way.x, 0.0, way.y)]


func _off_run(run: int, p: Vector2) -> float:
	var r: Object = track.runs[run]
	return r.point(clampf(track._nearest(r, p), 0.0, r.length())).distance_to(p)


func _find_stations(stops: Array) -> void:
	for stop: Array in stops:
		var p := Vector2(stop[1].x, stop[1].z)
		var station := Station.new()
		station.run = 0
		for r in track.runs.size():
			if _off_run(r, p) < _off_run(station.run, p) - 0.01:
				station.run = r
		station.at = track._nearest(track.runs[station.run], p)
		station.level = int((stop[0] as String).right(1))
		if station.run == NEAR:
			stations.append(station)
		elif station.run > FAR:
			halts.append(station)
	stations.sort_custom(func(a: Station, b: Station) -> bool: return a.at < b.at)


func _cut_blocks() -> void:
	var zones: Array = []
	for run in track.runs:
		zones.append([])
	for t: Object in track.turnouts:
		var x := 0.0
		var beside: Vector2 = t.beside(x)
		while beside.y < CLEAR and x < 80.0:
			x += 0.25
			beside = t.beside(x)
		var block := Block.new()
		block.points = true
		blocks.append(block)
		var on_main := Vector2(t.toe, t.toe + t.to * x)
		var on_branch := Vector2(t.branch_s(0.0), t.branch_s(beside.x))
		zones[track.runs.find(t.main)].append([minf(on_main.x, on_main.y), maxf(on_main.x, on_main.y), block])
		zones[track.runs.find(t.branch)].append([minf(on_branch.x, on_branch.y), maxf(on_branch.x, on_branch.y), block])
	for r in zones.size():
		var list: Array = zones[r]
		list.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		var out := []
		var from := 0.0
		for zone: Array in list:
			_add_line(out, from, zone[0])
			out.append(zone)
			from = maxf(from, zone[1])
		_add_line(out, from, track.runs[r].length())
		out.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		cuts.append(out)


func _add_line(out: Array, from: float, to: float) -> void:
	if to - from < 0.01:
		return
	var block := Block.new()
	block.length = to - from
	blocks.append(block)
	out.append([from, to, block])


## The way over the rails from a place on one run, running up it (1) or down it (-1), to a place on another or the same:
## the shortest, as stretches of runs, or none.
func _find(run: int, s: float, to: float, goal: int, at: float, turns := 6) -> Array:
	if run == goal and (at - s) * to >= 0.0:
		return [[run, s, at]]
	var best := []
	if turns == 0:
		return best
	var least := INF
	for t: Object in track.turnouts:
		var on := []
		var here := 0.0
		if t.main == track.runs[run] and t.to == to and (t.toe - s) * to >= 0.0:
			here = t.toe
			on = _find(track.runs.find(t.branch), t.branch_s(0.0), -1.0 if t.backwards else 1.0, goal, at, turns - 1)
		elif t.branch == track.runs[run] and to == (1.0 if t.backwards else -1.0):
			here = t.branch_s(0.0)
			on = _find(track.runs.find(t.main), t.toe, -t.to, goal, at, turns - 1)
		if on.is_empty():
			continue
		var long := absf(here - s)
		for p: Array in on:
			long += absf(p[2] - p[1])
		if long < least:
			least = long
			best = [[run, s, here]] + on
	return best


## Which main track is on the right of trains running up the line (1) or down it (-1).
func _right_track(to: float) -> int:
	var near: Object = track.runs[NEAR]
	var way: Vector2 = near.heading(stations[0].at)
	var here: Vector2 = near.point(stations[0].at)
	var there: Vector2 = track.runs[FAR].point(track._nearest(track.runs[FAR], here))
	var far_right := (there - here).dot(Vector2(-way.y, way.x)) > 0.0
	return FAR if far_right == (to > 0.0) else NEAR


## Where along a run a station is that stands beside another.
func _beside(station: Station, run: int) -> float:
	return track._nearest(track.runs[run], track.runs[station.run].point(station.at))


func _last_station(train: Train) -> Station:
	return halts[-1] if train.on_branch else stations[-1]


## The ways a train can run from one end of its line to the other, from every platform it can stand at there to every
## one here, its tail at the way's start and its front at its end, the cars' middle beside the station's. A platform it
## could not leave again on the right track is none.
func _ways_of(train: Train, outward: bool) -> Array[Way]:
	if train.known.is_empty():
		var out := _all_ways(train, true)
		var back := _all_ways(train, false)
		var starts := func(ways: Array[Way]) -> Array: return ways.map(func(w: Way) -> int: return w.pieces[0][0])
		var from_first: Array = starts.call(out)
		var from_last: Array = starts.call(back)
		train.known[true] = out.filter(func(w: Way) -> bool: return from_last.has(w.pieces[-1][0]))
		train.known[false] = back.filter(func(w: Way) -> bool: return from_first.has(w.pieces[-1][0]))
	return train.known[outward]


func _all_ways(train: Train, outward: bool) -> Array[Way]:
	var ends: Array[Station] = [stations[0], _last_station(train)]
	if not outward:
		ends.reverse()
	var out: Array[Way] = []
	for from: int in _platforms(ends[0]):
		for to: int in _platforms(ends[1]):
			var way := _way_between(train, ends[0], from, ends[1], to, outward)
			if way != null:
				out.append(way)
	return out


## The stations of the main line a train runs past or calls at between the ends of its line, in the order it comes to
## them.
func _between(train: Train, outward: bool) -> Array[Station]:
	var end := INF
	if train.on_branch:
		for t: Object in track.turnouts:
			if t.branch == track.runs[halts[-1].run]:
				end = t.toe
	var out: Array[Station] = []
	for station in stations.slice(1, stations.size() if train.on_branch else -1):
		if station.at < end:
			out.append(station)
	if not outward:
		out.reverse()
	return out


## The tracks at a station, its own first.
func _platforms(station: Station) -> Array:
	var out := [station.run]
	var p: Vector2 = track.runs[station.run].point(station.at)
	for r in track.runs.size():
		if r != station.run and _off_run(r, p) < BESIDE:
			out.append(r)
	return out


func _way_between(train: Train, a: Station, from: int, b: Station, to: int, outward: bool) -> Way:
	var up := 1.0 if outward else -1.0
	var reach := train.cars_at + (train.length - train.cars_at) / 2.0
	var tail := _beside(a, from) - up * (train.length - train.cars_at) / 2.0
	var front := _beside(b, to) + up * reach
	var way := Way.new()
	way.runs = track.runs
	var goals := []
	for station in _between(train, outward):
		goals.append([_right_track(up), _beside(station, _right_track(up))])
	goals.append([to, front])
	var here := from
	var s := tail
	for goal: Array in goals:
		var found := _find(here, s, up, goal[0], goal[1])
		if found.is_empty():
			return null
		for p: Array in found:
			way.add(p[0], p[1], p[2])
		here = goal[0]
		s = goal[1]
	for k in way.pieces.size():
		var p: Array = way.pieces[k]
		var lo := minf(p[1], p[2])
		var hi := maxf(p[1], p[2])
		for cut: Array in cuts[p[0]]:
			if cut[1] <= lo or cut[0] >= hi:
				continue
			var pass_ := Pass.new()
			pass_.block = cut[2]
			var ends := Vector2(absf(clampf(cut[0], lo, hi) - p[1]), absf(clampf(cut[1], lo, hi) - p[1]))
			pass_.from = way.starts[k] + minf(ends.x, ends.y)
			pass_.to = way.starts[k] + maxf(ends.x, ends.y)
			var last: Pass = null
			for other in way.passes:
				if other.block == pass_.block:
					last = other
			if last != null:
				last.from = minf(last.from, pass_.from)
				last.to = maxf(last.to, pass_.to)
			else:
				way.passes.append(pass_)
	way.passes.sort_custom(func(x: Pass, y: Pass) -> bool: return x.from < y.from)
	return way


## Marks which way trains run through every block, by all the ways any of them can take. A platform is run through both
## ways as a train turns round there, and so is held by one alone.
func _find_ways() -> void:
	for train in trains:
		for outward: bool in [true, false]:
			var ways := _ways_of(train, outward)
			assert(not ways.is_empty(), "no way for " + train.name)
			for way in ways:
				for pass_ in way.passes:
					var p: Array = way.pieces[way.piece((pass_.from + pass_.to) / 2.0)]
					pass_.block.ways[signf(p[2] - p[1])] = true
	for block in blocks:
		block.open = not block.points and block.ways.size() == 1 and block.length > cell


## Where along a way a train calls: at the stations on the track it runs on, an express only at the bigger ones, and at
## its end.
func _calls(train: Train, way: Way) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for station in stations:
		if train.express and station.level < EXPRESS_LEVEL:
			continue
		for run: int in [NEAR, FAR]:
			var d := way.along(run, _beside(station, run))
			if d < 0.0:
				continue
			d += train.cars_at + (train.length - train.cars_at) / 2.0
			if d > train.length + 1.0 and d < way.length - 1.0:
				out.append(d)
	out.append(way.length)
	out.sort()
	return out


## A train made of models of the scene, with its engine's numbers and what its cars weigh. A model named with a minus
## stands in it turned round.
func _made(scene: Node3D, names: Array) -> Train:
	var train := Train.new()
	train.name = names[0]
	var tonnes := 0.0
	var cars := 0
	var off := 0.0
	for named: String in names:
		var name := named.trim_prefix("-")
		var mesh: Mesh = scene._model_mesh(name)
		if mesh == null:
			continue
		var v := Vehicle.new()
		v.forward = name == named
		v.ends = scene._ends(name)
		_find_axles(v, mesh)
		v.lift = maxf(-mesh.get_aabb().position.y - UNDER, 0.0)
		v.off = off
		off += v.length() + COUPLING
		v.node = MeshInstance3D.new()
		v.node.mesh = mesh
		v.node.lod_bias = scene.WHOLE
		add_child(v.node)
		var fine: Mesh = scene._model_mesh(name, "fine")
		if fine != null:
			v.fine = MeshInstance3D.new()
			v.fine.mesh = fine
			v.fine.lod_bias = scene.WHOLE
			v.fine.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			v.fine.add_to_group("fine")
			v.node.add_child(v.fine)
		if name.begins_with("car_"):
			if cars == 0:
				train.leading = train.vehicles.size()
				train.cars_at = v.off
			cars += 1
			var good := name.trim_prefix("car_").trim_suffix("_empty").rsplit("_", true, 1)[0]
			tonnes += EMPTY_TONNES.get(good, EMPTY) if name.ends_with("_empty") else CAR_TONNES.get(good, EMPTY)
		train.vehicles.append(v)
	train.length = off - COUPLING
	train.alike = names[-1].begins_with("tail_")
	var key := train.name.trim_prefix("eng_")
	while not ENGINES.has(key) and key.contains("_"):
		key = key.rsplit("_", true, 1)[0]
	var engine: Array = ENGINES.get(key, ENGINES[FIRST_ENGINE])
	train.top = engine[0] * CELLS_A_SECOND * cell * (1.0 - engine[3] * minf(1.0, tonnes / engine[2]))
	train.pickup = engine[1]
	train.braking = minf(engine[1], LONGEST_BRAKING)
	train.express = engine[4]
	train.chimney = engine[5]
	train.fuel = engine[6] if engine.size() > 6 else STEAM
	if cars == 0:
		# A unit, or an electric or diesel engine alone, goes back the way it came; a steam engine turns round.
		train.leading = train.vehicles.size() if train.fuel == STEAM else 0
		train.cars_at = train.length if train.fuel == STEAM else 0.0
	return train


## Where a vehicle's wheels touch the rails, and so the two places it stands on: the middle of the axles in its front
## half and of those in its back half, as a bogie's pin or a pair of wheels.
func _find_axles(v: Vehicle, mesh: Mesh) -> void:
	var low := PackedFloat32Array()
	for s in mesh.get_surface_count():
		for p: Vector3 in mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
			if p.y < 0.03:
				low.append(p.x)
	low.sort()
	var from := 0
	for i in low.size():
		if i == low.size() - 1 or low[i + 1] - low[i] > 0.3:
			v.axles.append((low[from] + low[i]) / 2.0)
			from = i + 1
	if v.axles.size() < 2:
		var middle := (v.ends.x + v.ends.y) / 2.0
		v.pivots = Vector2(middle + 0.35 * v.length(), middle - 0.35 * v.length())
		return
	var middle := (v.axles[0] + v.axles[-1]) / 2.0
	var sums := Vector4.ZERO
	for x in v.axles:
		if x > middle - 0.1:
			sums += Vector4(x, 1.0, 0.0, 0.0)
		if x < middle + 0.1:
			sums += Vector4(0.0, 0.0, x, 1.0)
	v.pivots = Vector2(sums.x / sums.y, sums.z / sums.w)


## Sets every train down where it could have run to by the game's rules: the first from the near track at the first
## station and the last at the last one, those between on their way in, those from the far track on their way out, and on
## the branch the first at its halt and the next at the first station.
func _place_all() -> void:
	var near: Array = []
	var far: Array = []
	var branch: Array = []
	var k := 0
	for asked: Array in asked_for:
		if asked[1] > FAR and halts.is_empty():
			continue
		[near, far, branch][mini(asked[1], 2)].append([asked[2], trains[k]])
		k += 1
	for list: Array in [near, far]:
		list.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	if not near.is_empty():
		_stand(near.pop_front()[1], true)
	if not near.is_empty():
		_stand(near.pop_back()[1], false)
	for i in branch.size():
		_stand(branch[i][1], i % 2 == 1)
	far.reverse()
	_spread(near, false)
	_spread(far, true)


func _taken(way: Way, from: float, to: float) -> bool:
	for pass_ in way.passes:
		if pass_.from < to and pass_.to > from and not pass_.block.held.is_empty():
			return true
	return false


## Stands a train at an end of its line, ready to set off.
func _stand(train: Train, outward: bool) -> void:
	for way in _ways_of(train, outward):
		if not _taken(way, 0.0, train.length):
			_take_way(train, outward, way.pieces[0][0], train.length)
			train.wait = train.stands() / 2.0 - FADE
			train.turned = true
			return
	push_warning("no platform free for " + train.name)
	_leave_out(train)


## Spreads trains evenly over the open line before the end of it they run to, the first ahead.
func _spread(list: Array, outward: bool) -> void:
	if list.is_empty():
		return
	var room := Vector2.ZERO
	var long := 0.0
	for entry: Array in list:
		long += entry[1].length
	for pass_ in _ways_of(list[0][1], outward)[0].passes:
		if pass_.block.open and pass_.to - pass_.from > room.y - room.x:
			room = Vector2(pass_.from, pass_.to - SIGNAL_GAP * cell)
	var gap := (room.y - room.x - long) / list.size()
	if gap < FOLLOW_GAP * cell:
		push_warning("no room on the line for " + list[-1][1].name)
		_leave_out(list.pop_back()[1])
		_spread(list, outward)
		return
	var ahead := 0.0
	for entry: Array in list:
		var train: Train = entry[1]
		var way := _ways_of(train, outward)[0]
		var end := 0.0
		for pass_ in way.passes:
			if pass_.block.open and pass_.to - pass_.from > (room.y - room.x) / 2.0:
				end = pass_.to
		_take_way(train, outward, way.pieces[0][0], end - SIGNAL_GAP * cell - ahead)
		train.cleared = end
		ahead += train.length + gap


func _leave_out(train: Train) -> void:
	for v in train.vehicles:
		v.node.queue_free()
	trains.erase(train)


## Puts a train on its way from the platform on `run` to the other end of its line, its front `head` along it, holding
## the blocks it stands in and no others.
func _take_way(train: Train, outward: bool, run: int, head: float) -> void:
	train.outward = outward
	train.ways.clear()
	for way in _ways_of(train, outward):
		if way.pieces[0][0] == run:
			train.ways.append(way)
	train.way = train.ways[0]
	train.calls = _calls(train, train.way)
	train.made = 0
	while train.next_call() < head:
		train.made += 1
	train.head = head
	train.cleared = head
	train.speed = 0.0
	var was := train.held
	train.held = {}
	for pass_ in train.way.passes:
		if pass_.from < head and pass_.to > head - train.length:
			_hold(train, pass_)
	for block: Block in was:
		if not train.held.has(block):
			block.held.erase(train)


func _hold(train: Train, pass_: Pass) -> void:
	train.held[pass_.block] = pass_
	if not pass_.block.held.has(train):
		pass_.block.held.append(train)


func _step(dt: float) -> void:
	clock += dt
	var asking: Array[Train] = []
	for train in trains:
		if train.wait > 0.0:
			_stand_still(train, dt)
		elif _wants_way(train):
			if train.asked == 0:
				asks += 1
				train.asked = asks
			asking.append(train)
	asking.sort_custom(func(a: Train, b: Train) -> bool: return a.asked < b.asked)
	for train in asking:
		if _set_way(train):
			train.asked = 0
	for train in trains:
		if train.wait <= 0.0:
			_move(train, dt)


## A train at a stop takes on fuel. At an end of its line its engine leaves one end of it and couples on at the other.
func _stand_still(train: Train, dt: float) -> void:
	train.wait -= dt
	if train.turned or train.head < train.way.length - 0.01:
		return
	if train.wait < train.stands() / 2.0:
		_turn(train)


func _turn(train: Train) -> void:
	var run: int = train.way.pieces[-1][0]
	if not train.alike:
		var cars := train.vehicles.slice(train.leading)
		cars.reverse()
		var off := train.cars_at
		for v: Vehicle in cars:
			v.forward = not v.forward
			v.off = off
			off += v.length() + COUPLING
		train.vehicles = train.vehicles.slice(0, train.leading) + cars
	_take_way(train, not train.outward, run, train.length)
	train.turned = true


## Whether a train should ask for more way: it is not to stop before the end of what is set for it, that is near, and no
## train it follows is still on the line before it.
func _wants_way(train: Train) -> bool:
	if train.cleared >= train.way.length - 0.01 or train.next_call() <= train.cleared:
		return false
	for block: Block in train.held:
		if block.open and block.held[0] != train:
			return false
	var braking := train.speed * train.speed / 2.0 / train.brake() + train.speed + SIGNAL_GAP * cell
	return train.cleared - train.head < maxf(SIGHT * cell, braking)


## Sets the way for a train up to the first place it can stand without being in anyone's way, all of it at once or none:
## its end, at whichever platform is free, or else open line with room for all of it behind the trains there.
func _set_way(train: Train) -> bool:
	return _set_one(train, true) or _set_one(train, false)


func _set_one(train: Train, to_its_end: bool) -> bool:
	for way in train.ways:
		if way.point(train.cleared).distance_to(train.way.point(train.cleared)) > 0.1:
			continue
		var wanted: Array[Pass] = []
		var to := way.length
		var free := true
		for pass_ in way.passes:
			if pass_.to <= train.cleared + 0.01:
				continue
			wanted.append(pass_)
			var block := pass_.block
			var full := train.length + SIGNAL_GAP * cell + 2.0 * BEHIND
			if block.open and full <= block.length and pass_.to < way.length:
				for other in block.held:
					full += other.length + FOLLOW_GAP * cell if other != train else 0.0
				free = free and full <= block.length
				to = minf(pass_.to, way.length)
				break
			free = free and (block.held.is_empty() or block.held == [train])
		if not free or to_its_end and to < way.length:
			continue
		if way != train.way:
			train.way = way
			train.calls = _calls(train, way)
			for pass_ in way.passes:
				if train.held.has(pass_.block):
					train.held[pass_.block] = pass_
		for pass_ in wanted:
			_hold(train, pass_)
		train.cleared = to
		return true
	return false


func _move(train: Train, dt: float) -> void:
	var call := train.next_call()
	var limit := call if call <= train.cleared + 0.01 else train.cleared - SIGNAL_GAP * cell
	for block: Block in train.held:
		if not block.open:
			continue
		var ahead := block.held.find(train) - 1
		if ahead >= 0:
			var other := block.held[ahead]
			var into: float = other.head - other.length - other.held[block].from
			limit = minf(limit, train.held[block].from + into - FOLLOW_GAP * cell)
	var left := maxf(limit - train.head, 0.0)
	var brake := train.brake() * dt
	var most := sqrt(brake * brake / 4.0 + 2.0 * train.brake() * left) - brake / 2.0
	train.speed = minf(minf(train.speed + train.top / train.pickup * dt, train.top), most)
	var gone := minf(train.speed * dt, left)
	if left - gone < 0.002:
		gone = left
		train.speed = 0.0
	train.head += gone
	train.run += gone
	for block: Block in train.held.keys():
		if train.held[block].to < train.head - train.length - BEHIND:
			train.held.erase(block)
			block.held.erase(train)
	if limit == call and train.head >= call - 0.001:
		train.made += 1
		train.head = call
		train.wait = train.stands()
		train.turned = false
		train.arrivals += 1


## Puts every vehicle where its two places on the rails are, and the smoke over the engines.
func _show(seconds: float) -> void:
	var k := 0
	for train in trains:
		var seen := _faded(train)
		for i in train.vehicles.size():
			var v := train.vehicles[i]
			v.node.transform = placed(train, v)
			var fade := 1.0 - seen if i < train.leading else 0.0
			if v.node.transparency != fade:
				v.node.transparency = fade
				v.node.cast_shadow = (GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if fade > 0.5
						else GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
				if v.fine != null:
					v.fine.transparency = fade
		if train.chimney == null:
			continue
		train.run += SIMMER * PUFF_EVERY * seconds if train.speed == 0.0 else 0.0
		var engine := train.vehicles[0].node.transform
		var phase := fposmod(train.run / PUFF_EVERY, 1.0)
		for i in PUFFS:
			var age := (i + phase) / PUFFS
			var at := engine * Vector3(train.chimney.x - age * DRIFT, train.chimney.y + age * RISE, 0.0)
			smoke.set_instance_transform(k, Transform3D(Basis.from_scale(Vector3.ONE * lerpf(PUFF.x, PUFF.y, age)), at))
			smoke.set_instance_color(k, Color(age, float((i * 7 + k * 3) % 11) / 11.0, 0.0, 0.75 * (1.0 - age) * seen))
			k += 1


## How much of a train's engine shows: all of it, but while it changes ends.
func _faded(train: Train) -> float:
	if train.wait <= 0.0 or train.head < train.way.length - 0.01 and not train.turned:
		return 1.0
	var half := train.stands() / 2.0
	return smoothstep(0.0, FADE, absf(train.wait - half))


## Where a vehicle stands: held to the rails at two places, so that it turns with the track under it.
func placed(train: Train, v: Vehicle) -> Transform3D:
	var front := train.head - v.back(v.pivots.x)
	var rear := train.head - v.back(v.pivots.y)
	var a := train.way.point(front)
	var b := train.way.point(rear)
	var at := Vector3(a.x, train.way.height(front), a.y)
	var behind := Vector3(b.x, train.way.height(rear), b.y)
	var x := (at - behind).normalized()
	var side := x.cross(Vector3.UP).normalized()
	var middle := (at + behind) / 2.0 - x * (v.pivots.x + v.pivots.y) / 2.0
	return Transform3D(Basis(x, side.cross(x), side), middle + Vector3.UP * (track.TOP + v.lift))


func _lay_smoke() -> void:
	smoke = MultiMesh.new()
	smoke.transform_format = MultiMesh.TRANSFORM_3D
	smoke.use_colors = true
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0, 2.0)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/smoke.gdshader")
	quad.material = mat
	smoke.mesh = quad
	smoke.instance_count = trains.filter(func(t: Train) -> bool: return t.chimney != null).size() * PUFFS
	smoke.custom_aabb = AABB(Vector3(-1e4, -10.0, -1e4), Vector3(2e4, 60.0, 2e4))
	var puffs := MultiMeshInstance3D.new()
	puffs.multimesh = smoke
	puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(puffs)
