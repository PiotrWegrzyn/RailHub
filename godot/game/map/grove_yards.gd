class_name MapGroveYards
extends RefCounted
## The groves of the hot lands (MapYards): oranges, dates, bananas, cocoa, rubber and frankincense, planted before their houses at the back
## of the cell, and those at work among the trees.

## What a grove is planted with: its trees, how far apart its rows are and the trees in them, if it has any, how far a tree strays from
## its place, in metres, and how big it grows.
const PLANTED := {
	"orange farm": {"kinds": ["orange_1", "orange_2", "orange_3"], "apart": Vector2(5.6, 4.5), "strays": 0.2, "size": Vector2(0.94, 1.12)},
	"date palms": {"kinds": ["date_palm_1", "date_palm_2"], "apart": Vector2(8.2, 7.2), "strays": 1.1, "size": Vector2(0.98, 1.24)},
	"banana plantation": {"kinds": ["banana_1", "banana_2", "banana_3"], "apart": Vector2(4.6, 3.7), "strays": 0.45, "size": Vector2(0.95, 1.2)},
	"cocoa plantation": {"kinds": ["cocoa_1", "cocoa_2", "cocoa_3"], "apart": Vector2(5.6, 5.0), "strays": 0.5, "size": Vector2(0.86, 1.04)},
	"rubber plantation": {"kinds": ["rubber_1", "rubber_2", "rubber_3"], "apart": Vector2(7.6, 4.3), "strays": 0.15, "size": Vector2(0.74, 0.86)},
	"incense grove": {"kinds": ["incense_1", "incense_2", "incense_3"], "size": Vector2(0.85, 1.12)},
}
## How far trees keep inside the fence and off the way, in metres.
const INSIDE := 2.6
const OFF_WAY := 2.2
## How far from the middle of the yard along it trees stand beside the houses too.
const BESIDE := 15.0


## Plants the cell before a line so far behind its middle, and beside the houses and their yard past that; where each tree stands.
static func _planted(y: MapYard, kind: String, back: float) -> Array[Vector2]:
	var told: Dictionary = PLANTED[kind]
	var along := y.rows_run()
	var across := along.orthogonal()
	var stood: Array[Vector2] = []
	var many := Vector2i(ceili(34.0 / told.apart.x), ceili(36.0 / told.apart.y))
	var shift := Vector2(y.rng.randf_range(-0.5, 0.5), y.rng.randf_range(-0.5, 0.5))
	for row in range(-many.x, many.x + 1):
		for n in range(-many.y, many.y + 1):
			var at := across * (row + shift.x) * float(told.apart.x) + along * (n + shift.y + 0.5 * (row & 1)) * float(told.apart.y)
			at = y.luck(at, told.strays)
			if (at.y > -back or absf(at.x) > BESIDE) and _open(y, at):
				stood.append(at)
				y.plant(y.pick(told.kinds), at, y.rng.randf_range(told.size.x, told.size.y))
	return stood


## Whether a tree may stand there: inside the fence, off the way and what else is trodden bare round the houses, and clear of these.
static func _open(y: MapYard, at: Vector2, off := OFF_WAY) -> bool:
	for way in y.ways:
		if at.dot(way) > y.within - INSIDE:
			return false
	for k in range(1, y.way.size()):
		if at.distance_to(Geometry2D.get_closest_point_to_segment(at, y.way[k - 1], y.way[k])) < off:
			return false
	for k in y.runs.size():
		var run := y.runs[k]
		if y.worn[k].z > 0.75 and at.distance_to(Geometry2D.get_closest_point_to_segment(at, Vector2(run.x, run.y), Vector2(run.z, run.w))) < y.worn[k].x + 1.0:
			return false
	return y.off_strips(at, 1.0) and not y.taken.any(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) < one.z + 1.3)


## The way through a grove, from its yard over a bend out of the gate, trodden bare.
static func _way(y: MapYard, from: Vector2, wide := 0.9) -> void:
	var to := y.gate() * 1.18 if y.gate() != Vector2.ZERO else Vector2(14, 34)
	var bend := from.lerp(to, 0.5) + (to - from).orthogonal().normalized() * y.rng.randf_range(-2.6, 2.6)
	y.way = [from, bend, to]
	y.tread(from, bend, wide, 1.8, 0.8, 0.0, true)
	y.tread(bend, to, wide, 1.8, 0.8, 0.0, true)


## Stands things before some of the trees, on the side of the viewer: each a name and how far from the trunk it stands.
static func _by_trees(y: MapYard, stood: Array[Vector2], names: Array, many: int) -> void:
	var left := stood.duplicate()
	for n in many:
		if left.is_empty():
			return
		var at: Vector2 = left.pop_at(y.rng.randi_range(0, left.size() - 1))
		var one: Array = names[n % names.size()]
		var spot := at + Vector2(0.0, one[1])
		if y.off_strips(spot, 1.0) and y.ways.all(func(way: Vector2) -> bool: return spot.dot(way) < y.within - 1.0):
			y.put(one[0], spot, 0.0)


static func _along_way(y: MapYard, name_: String, feet: Array, from: float, to: float, turned := 0.0) -> void:
	for n in 24:
		var leg := y.rng.randi_range(0, 1)
		var along := (y.way[leg + 1] - y.way[leg]).normalized()
		var at := y.way[leg].lerp(y.way[leg + 1], y.rng.randf_range(from, to))
		if absf(at.dot(y.gate().normalized())) < MapYard.GATE - 2.9 and y.reach_out(name_, at, rad_to_deg(along.angle()) + turned, feet):
			return


## Shelter about the houses, where a tree fits.
static func _sheltered(y: MapYard, kinds: Array[String], size: Vector2) -> void:
	for place: Vector2 in [Vector2(-24.0, -16.4), Vector2(-17.0, -25.4), Vector2(-1.0, -30.0), Vector2(15.0, -26.2), Vector2(23.4, -17.0)]:
		if y.rng.randf() < 0.75:
			y.tree(y.pick(kinds), y.luck(place, 0.8), y.rng.randf_range(size.x, size.y), 1.4)


static func oranges(y: MapYard) -> void:
	var swapped := y.rng.randf() < 0.35
	var home := y.house("orange_house", y.luck(Vector2(8.0, -20.4) if swapped else Vector2(-7.0, -20.6), 0.4), [Vector3(-4.2, 0.8, 3.6), Vector3(0, 0.8, 3.6), Vector3(4.4, 0, 2.8)])
	var shed := y.house("orange_shed", y.luck(Vector2(-8.6, -19.8) if swapped else Vector2(8.6, -19.6), 0.4), [Vector3(-2.6, 0, 2.8), Vector3(2.6, 0, 2.8)])
	var yard := shed + Vector2(0, 4.8)
	y.tread(home + Vector2(-4, 6.6), home + Vector2(5, 6.4), 1.0, 2.6, 0.8)
	y.tread(home + Vector2(0, 6.4), yard, 1.0, 2.6, 0.84)
	y.reach_out("orange_cart_0", yard + Vector2(0.6, 0.8), y.pick([0.0, 180.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	y.about("orange_crates_%d" % y.rng.randi_range(0, 1), yard + Vector2(-3.6, -0.4), Vector2(1.4, 0.8), 0.0, 1.4)
	y.about("well_%d" % y.rng.randi_range(0, 1), home + Vector2(0, 6.8), Vector2(6, 1.0), 0.0, 1.3)
	y.about("farmer_%d" % y.pick([0, 1, 4]), home + Vector2(0, 6.4), Vector2(6, 1.2), y.rng.randf_range(0, 360), 0.5)
	_way(y, yard + Vector2(-2, 0.6))
	var stood := _planted(y, "orange farm", 10.4)
	_by_trees(y, stood, [["orange_ladder_0", 2.4], ["orange_ladder_1", 2.4], ["windfalls_0", 0.9], ["orange_crates_0", 2.6], ["windfalls_1", 1.0], ["orange_crates_1", 2.6]], 16)
	_along_way(y, "orange_cart_0", [Vector3(-0.6, 0, 1.2), Vector3(1.6, 0, 1.1), Vector3(3.6, 0, 1.1)], 0.3, 0.9)
	_sheltered(y, ["date_palm_2", "orange_1", "poplar"], Vector2(0.72, 0.9))


static func dates(y: MapYard) -> void:
	var home := y.house("date_house", y.luck(Vector2(-7.4, -20.6), 0.4), [Vector3(-3.4, 0, 3.4), Vector3(0.4, 0, 3.2), Vector3(3.8, 0, 2.8)])
	var tower := y.house("pigeon_tower", y.luck(Vector2(5.6, -21.4), 0.5), [Vector3(0, 0, 3.0)])
	var yard := home + Vector2(5, 7.0)
	y.tread(home + Vector2(-4, 6.0), yard, 1.8, 4.0, 0.86)
	y.tread(yard, tower + Vector2(6, 5.0), 1.8, 4.2, 0.84)
	y.reach_out("date_mats_0", tower + Vector2(6.6, 2.4), y.pick([0.0, 345.0, 15.0]), [Vector3(-2, 0, 2.0), Vector3(1.4, 0, 2.0), Vector3(3.6, 0, 1.0)])
	y.about("date_baskets_0", home + Vector2(2, 5.6), Vector2(4, 0.8), y.pick([0.0, 30.0]), 1.4)
	y.about("couched_camels_0", yard + Vector2(-1, 0.6), Vector2(4, 1.2), y.pick([0.0, 330.0, 30.0]), 2.2, 30)
	_way(y, yard, 1.4)
	# a pool that waters the gardens under the palms
	var pool := Vector2(y.rng.randf_range(-13, -7), y.rng.randf_range(3, 9)) * Vector2(1.0 if y.rng.randf() < 0.6 or y.gate().x < 0.0 else -1.0, 1.0)
	if y.off_strips(pool, 5.0):
		y.pool(pool, Vector2(4.6, 3.0), y.rng.randf_range(-0.4, 0.4))
		y.about("reeds_%d" % y.rng.randi_range(0, 2), pool + Vector2(-4.4, -2.2), Vector2(1, 1), 0.0, 0.6)
		for n in 40:
			y.reach_out("bed_%d" % y.pick([0, 1, 2, 3, 4, 5, 7]), pool + Vector2(y.rng.randf_range(-13, 13), y.rng.randf_range(-8, 13)), y.pick([0.0, 90.0]), [Vector3(-2.4, 0, 1.4), Vector3(0, 0, 1.4), Vector3(2.4, 0, 1.4)])
			if y.taken.size() > 48:
				break
		y.about("camel_0", pool + Vector2(5, 3), Vector2(2, 1.4), 180.0, 1.2)
	_planted(y, "date palms", 9.6)
	_along_way(y, "camel_train_%d" % y.rng.randi_range(0, 1), [Vector3(-4, 0, 1.0), Vector3(-0.6, 0, 1.0), Vector3(1.8, 0, 0.6)], 0.25, 0.95, y.pick([0.0, 180.0]))
	_along_way(y, "camel_train_%d" % y.rng.randi_range(0, 1), [Vector3(-4, 0, 1.0), Vector3(-0.6, 0, 1.0), Vector3(1.8, 0, 0.6)], 0.25, 0.95)
	_sheltered(y, ["date_palm_1", "date_palm_2"], Vector2(0.86, 1.05))


static func bananas(y: MapYard) -> void:
	var home := y.house("banana_house", y.luck(Vector2(-7.8, -20.0), 0.4), [Vector3(-2.4, 0.4, 4.0), Vector3(2.6, 0.4, 4.0)])
	var shed := y.house("banana_shed", y.luck(Vector2(8.0, -20.4), 0.4), [Vector3(-2.8, 0, 2.8), Vector3(2.8, 0, 2.8)])
	var yard := shed + Vector2(-1, 5.0)
	y.tread(home + Vector2(0, 6.6), yard, 1.0, 2.6, 0.84)
	y.tread(yard, yard + Vector2(6, -0.4), 1.2, 2.6, 0.84)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	y.reach_out("banana_cart_0", yard + Vector2(1.6, 0.4), y.pick([0.0, 180.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	y.about("washing_%d" % y.rng.randi_range(0, 3), home + Vector2(0, 5.0), Vector2(9, 1.6), y.pick([0.0, 15.0, 345.0]), 1.6)
	y.about("few_hens_%d" % y.rng.randi_range(0, 2), home + Vector2(2, 6.4), Vector2(6, 1.2), y.rng.randf_range(0, 360), 1.6)
	_planted(y, "banana plantation", 9.8)
	for k in 4:
		_along_way(y, "banana_carriers_%d" % (k % 2), [Vector3(-1, 0, 0.7), Vector3(1, 0, 0.7)], 0.1, 0.95, 180.0)
	_sheltered(y, ["banana_1", "banana_3", "cocoa_2"], Vector2(1.1, 1.3))


static func cocoa(y: MapYard) -> void:
	var house := y.house("cocoa_house", y.luck(Vector2(-1.6, -21.4), 0.4), [Vector3(-8, 0, 2.8), Vector3(-4, 0, 3.2), Vector3(0, 0, 3.2), Vector3(4, 0, 3.2), Vector3(8, 0, 2.8)])
	var yard := house + Vector2(0, 5.4)
	y.tread(yard + Vector2(-8, 0), yard + Vector2(8, 0.2), 1.4, 2.8, 0.86)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	y.about("cocoa_breakers_0", yard + Vector2(-7, 0.4), Vector2(2.6, 0.8), y.pick([0.0, 90.0]), 2.3, 30)
	y.about("cocoa_trays_0", yard + Vector2(6, 0.2), Vector2(3, 0.8), 0.0, 2.2, 30)
	y.about("coffee_sacks_0", yard + Vector2(1, -0.6), Vector2(3, 0.6), 0.0, 1.5)
	_planted(y, "cocoa plantation", 9.8)
	_along_way(y, "cocoa_breakers_0", [Vector3(0, 0, 2.0)], 0.3, 0.7)
	_along_way(y, "farm_cart_%d" % y.rng.randi_range(0, 2), [Vector3(-1.4, 0, 1.2), Vector3(1.0, 0, 1.2)], 0.3, 0.9)
	# tall trees left standing to shade the low ones
	for n in 5:
		var at := Vector2(y.rng.randf_range(-22, 22), y.rng.randf_range(-6, 22))
		if _open(y, at, 5.5) and y.off_strips(at, 1.0):
			y.plant(y.pick(["rubber_1", "rubber_3"]), at, y.rng.randf_range(0.84, 0.98))
	_sheltered(y, ["cocoa_1", "banana_2", "rubber_2"], Vector2(0.86, 1.0))


static func rubber(y: MapYard) -> void:
	var home := y.house("rubber_house", y.luck(Vector2(-9.0, -20.0), 0.4), [Vector3(-2.4, 0.6, 4.0), Vector3(2.8, 0.6, 4.2)])
	var works := y.house("rubber_smokehouse", y.luck(Vector2(6.2, -21.2), 0.4), [Vector3(-2, 0, 3.0), Vector3(2, 0, 3.0), Vector3(-1.9, 5.2, 1.8)])
	var yard := works + Vector2(3, 5.6)
	y.tread(home + Vector2(0, 6.4), yard, 1.0, 2.6, 0.84)
	y.tread(yard, yard + Vector2(7, 0), 1.2, 2.6, 0.84)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	for k in 3:
		y.reach_out("latex_lines_%d" % (k % 2), Vector2(y.rng.randf_range(9, 15), -15.8 + 2.9 * k), 0.0, [Vector3(-2, 0, 1.2), Vector3(0, 0, 1.2), Vector3(2, 0, 1.2)])
	y.about("latex_carrier_0", yard + Vector2(-1, 0.4), Vector2(3, 0.8), y.pick([0.0, 180.0]), 0.9)
	y.about("farmer_4", home + Vector2(0, 6.6), Vector2(5, 0.8), y.rng.randf_range(0, 360), 0.5)
	var stood := _planted(y, "rubber plantation", 4.6)
	for k in 4:
		_along_way(y, "latex_carrier_%d" % (k % 2), [Vector3(0, 0, 0.9)], 0.1, 0.95, 180.0)
	_by_trees(y, stood, [["latex_carrier_0", 1.6], ["latex_carrier_1", 1.8]], 6)
	_sheltered(y, ["date_palm_2", "banana_1", "rubber_2"], Vector2(0.8, 1.0))


## Frankincense stands on two sixths of a cell, whichever way they lie: a watchtower as far back there as it fits, a tent and, on the stony
## ground before them, a few old trees.
static func incense(y: MapYard) -> void:
	const HOUSE: Array[Vector3] = [Vector3(-2.6, 0, 2.8), Vector3(1.4, 0, 2.6), Vector3(4.0, 0, 2.4)]
	const TENT: Array[Vector3] = [Vector3(-2.4, 0, 2.4), Vector3(2.4, 0, 2.4)]
	var home := y.house("incense_house", _at_back(y, HOUSE, 0.0), HOUSE)
	var door := home + Vector2(0.4, 4.4)
	y.tread(door + Vector2(-2.4, 0), door + Vector2(2.4, 0.2), 1.2, 3.0, 0.8)
	var tent := _at_back(y, TENT, 0.35)
	if tent != Vector2.INF:
		y.house("incense_tent", tent, TENT)
		y.tread(door, tent + Vector2(0, 3.4), 0.8, 2.6, 0.74)
	var middle: Vector2 = Vector2(y.glade[0].x, y.glade[0].y)
	y.tread(middle, middle + Vector2.from_angle(y.rng.randf_range(0, TAU)) * 4.0, 3.0, 8.0, 0.6)
	y.about("resin_sorters_0", door + Vector2(0, 2.6), Vector2(4.5, 1.6), y.pick([0.0, 345.0, 15.0]), 2.1, 40)
	y.about("couched_camels_0", middle, Vector2(12, 9), y.pick([0.0, 330.0, 30.0]), 2.1, 40)
	var told: Dictionary = PLANTED["incense grove"]
	var stood: Array[Vector2] = []
	for n in 160:
		if stood.size() == 9:
			break
		var at := y.at_edge(y.rng.randf_range(0.0, 9.0))
		if at != Vector2.INF and y.tree(y.pick(told.kinds), at, y.rng.randf_range(told.size.x, told.size.y) * 0.9, 2.5):
			stood.append(at)
	y.taken = y.taken.filter(func(one: Vector3) -> bool: return absf(one.z - 2.5) > 0.01)
	for at in stood:
		y.taken.append(Vector3(at.x, at.y, 0.7))
	_by_trees(y, stood, [["resin_scraper_0", 1.3], ["resin_scraper_1", 1.3], ["resin_scraper_2", 1.3]], 3)
	for n in 4:
		y.about("boulders_%d" % y.rng.randi_range(0, 1), middle, Vector2(20, 13), y.rng.randf_range(0, 360), 1.0)
	for n in 2:
		y.about("goat_%d" % y.rng.randi_range(0, 1), middle, Vector2(14, 10), y.rng.randf_range(0, 360), 0.9)


## The spot in a glade furthest from the viewer where all of a house has room, some luck allowed, or INF.
static func _at_back(y: MapYard, feet: Array[Vector3], astray: float) -> Vector2:
	var best := Vector2.INF
	var least := INF
	for n in 400:
		var ring: Vector3 = y.pick(y.glade)
		var at := Vector2(ring.x, ring.y) + Vector2.from_angle(y.rng.randf_range(0, TAU)) * ring.z * sqrt(y.rng.randf())
		var costs := at.x + at.y + astray * y.rng.randf_range(0.0, 40.0)
		if costs < least and feet.all(func(one: Vector3) -> bool: return y.clear(at + Vector2(one.x, one.y), one.z)):
			best = at
			least = costs
	return best
