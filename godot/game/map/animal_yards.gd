class_name MapAnimalYards
extends RefCounted
## The farms that keep animals (MapYards), each laid out by its own luck: where its houses stand, what the animals do and where they do it.

const FRUIT: Array[String] = ["apple_1", "apple_2", "apple_3", "plum", "cherry", "pear"]
const BUSHES: Array[String] = ["hazel", "shrub", "hazel", "lilac"]
## Great trees that cattle lie under, and where their shade falls from their feet, in metres.
const SHADY: Array[String] = ["oak", "chestnut", "lime_tall", "maple", "oak"]
const SHADE_AT := Vector2(1.2, -4.4)


## Hens: one long house along the back of the cell or along its side to the left, bare ground before it and small houses out on the grass;
## or an egg ranch, all in small houses.
static func poultry(y: MapYard) -> void:
	var rng := y.rng
	# where a river runs through, it kept off the back (MapYards.FEET)
	var sort := y.nth % 3 if y.through.is_empty() else 0
	y.look = y.nth / 3
	if sort == 1:
		_egg_ranch(y)
		return
	const LONG: Array[Vector3] = [Vector3(-11.6, 0, 4.2), Vector3(-7, 0, 4.2), Vector3(0, 0, 5.6), Vector3(7, 0, 4.2), Vector3(11.6, 0, 4.2)]
	const SIDE: Array[Vector3] = [Vector3(0, -11.6, 4.2), Vector3(0, -7, 4.2), Vector3(0, 0, 5.6), Vector3(0, 7, 4.2), Vector3(0, 11.6, 4.2)]
	var back := sort == 0
	var house := y.house("henhouse", Vector2(rng.randf_range(-1.2, 1.2), -19.5), LONG) if back else y.house("henhouse_side", Vector2(-20.4, rng.randf_range(-0.8, 0.8)), SIDE)
	# a spot so far along the house from its middle and so far out before it
	var spot := func(along: float, out: float) -> Vector2: return house + (Vector2(along, out) if back else Vector2(out, along))
	var crib := y.luck(Vector2(-21.6, -9.2) if back else Vector2(2.6, -24.6), 0.7)
	if y.clear(crib, 2.4):
		crib = y.house("corn_crib", crib, [Vector3(-1.8, 0, 2.0), Vector3(1.8, 0, 2.0)] as Array[Vector3])
		y.tread(crib + Vector2(0, 3.0), spot.call(-3.0, 9.0), 1.0, 2.6, 0.8)
	# before the house it is bare all along, thinning out into the grass further off
	var door: Vector2 = spot.call(0.0, 7.0 if back else 8.4)
	y.tread(spot.call(-13.4, 6.6), spot.call(13.4, 6.6), 2.4, 4.6, 1.0)
	y.tread(spot.call(-9.0, 13.0), spot.call(10.0, 13.5), 3.0, 9.0, 0.34)
	# the farmer's wife scatters grain and those near her crowd round
	var grain := door + (Vector2(rng.randf_range(-5.0, 5.0), 6.4) if back else Vector2(6.4, rng.randf_range(-5.0, 5.0)))
	y.stand("hen_wife_%d" % rng.randi_range(0, 3), grain, rng.randf_range(0.0, 360.0), 2.2)
	y.tread(door, grain, 1.3, 2.4, 0.85)
	y.tread(grain, grain, 2.6, 4.0, 0.92)
	for k in 3:
		var way := Vector2.from_angle(TAU * k / 3.0 + rng.randf_range(-0.4, 0.4))
		y.about("flock_%d" % rng.randi_range(0, 3), grain + way * 5.4, Vector2(1.2, 1.2), rng.randf_range(0, 360), 3.0)
	# those just out of their doors
	for along: float in [-12.0, -7.4, 7.4, 12.0]:
		if rng.randf() < 0.85:
			y.about(y.pick(["few_hens_0", "few_hens_1", "few_hens_2", "flock_1"]), spot.call(along, 9.4), Vector2(1.2, 1.2), rng.randf_range(0, 360), 1.9)
	for along: float in [-9.6, 9.6]:
		var at: Vector2 = spot.call(along + rng.randf_range(-1.5, 1.5), 12.0)
		if y.stand("feeder_0", at, y.pick([0.0, 15.0, 345.0]), 1.4):
			y.tread(at - Vector2(1.2, 0), at + Vector2(1.2, 0), 1.0, 2.2, 0.8)
	y.about("drinker_0", spot.call(4.5, 9.4), Vector2(1.2, 1.2), 0.0, 0.7)
	y.lane(door)
	# small houses out on the grass, each with a flock of its own
	var places: Array[Vector2] = [Vector2(-20, 5), Vector2(-10, 17), Vector2(5, 22), Vector2(17, 13), Vector2(22, 0)]
	if not back:
		places.assign([Vector2(12, -18), Vector2(21, -7), Vector2(20, 7), Vector2(9, 21), Vector2(-5, 23)])
	for n in 5:
		places.push_back(places.pop_at(rng.randi_range(0, 4 - n)))
	var out := 0
	for place in places:
		var at := y.luck(place, 1.8)
		if out == 3 or not y.clear(at, 2.3):
			continue
		out += 1
		y.stand("coop_%d" % rng.randi_range(0, 2), at, 0.0, 2.0)
		var before := at + Vector2(0, 3.4)
		y.tread(before - Vector2(1.0, 0), before + Vector2(1.0, 0), 1.2, 3.0, 0.86)
		y.tread(before, before.lerp(grain, 0.8), 0.5, 2.0, 0.42)
		y.about(y.pick(["drinker_0", "feeder_0"]), before + Vector2(2.6, 0.6), Vector2(0.8, 0.8), y.pick([0.0, 30.0, 330.0]), 1.0)
		y.about("flock_%d" % rng.randi_range(0, 3), before + Vector2(-1.0, 2.4), Vector2(2.4, 1.6), rng.randf_range(0, 360), 2.6)
		y.about("few_hens_%d" % rng.randi_range(0, 2), at + Vector2(-4.5, 0.6), Vector2(1.6, 2.4), rng.randf_range(0, 360), 1.8)
	_fruit(y, rng.randi_range(3, 5))
	y.about("perch_0", Vector2(12, 4), Vector2(9, 6), y.pick([0.0, 45.0, 90.0, 135.0]), 1.4)
	y.about("brood_0", door + Vector2(-3, 9), Vector2(12, 7), rng.randf_range(0, 360), 1.2)
	for k in 2:
		y.about("cockerel_%d" % rng.randi_range(0, 2), door + Vector2(0, 6), Vector2(13, 5), rng.randf_range(0, 360), 0.8)
	for k in 7:
		y.about("few_hens_%d" % rng.randi_range(0, 2), Vector2(0, 7), Vector2(22, 17), rng.randf_range(0, 360), 2.0, 6)


## White houses for the hens in rows out on the grass, a flock on bare ground before each, below the house where their eggs are packed.
static func _egg_ranch(y: MapYard) -> void:
	var rng := y.rng
	const HOME: Array[Vector3] = [Vector3(-3.4, 0, 3.4), Vector3(0, 0, 3.4), Vector3(2.8, 0, 3.4), Vector3(1.6, 3.8, 1.6)]
	var side := 1.0 if y.nth / 3 % 2 == 0 else -1.0
	var home := y.house("egg_house", y.luck(Vector2(-9.2 * side, -20.2), 0.5), HOME)
	y.tree(y.pick(SHADY), y.luck(Vector2(3.8 * side, -23.4), 0.8), rng.randf_range(0.7, 0.86), 2.2)
	var crib := y.house("corn_crib", y.luck(Vector2(13.6 * side, -18.4), 0.5), [Vector3(-1.8, 0, 2.0), Vector3(1.8, 0, 2.0)] as Array[Vector3])
	var yard := Vector2(home.x + 5.4 * side, -13.0)
	y.tread(home + Vector2(-0.6, 4.6), yard, 1.0, 2.6, 0.9)
	y.tread(yard, crib + Vector2(-1.0 * side, 3.4), 1.0, 2.6, 0.84)
	y.lane(yard)
	y.stand("hen_wife_%d" % rng.randi_range(0, 3), yard + Vector2(-2.4 * side, 1.6), rng.randf_range(0.0, 360.0), 1.9)
	y.about("maize_cart_0", crib + Vector2(-3.0 * side, 4.4), Vector2(2.6, 0.8), y.pick([0.0, 180.0, 15.0]), 2.4)
	var coop := "coop_%d" % (y.look % 3)
	for row in 3:
		var before := -1.2 + 10.0 * row
		var ends := Vector2(INF, -INF)
		for n in 6:
			var at := Vector2(-25.0 + 9.4 * n + 4.7 * (row % 2), before - 3.6) + Vector2(rng.randf_range(-0.5, 0.5), rng.randf_range(-0.4, 0.4))
			if not y.clear(at + Vector2(0, 3.6), 2.6) or not y.stand(coop, at, 0.0, 2.0):
				continue
			ends = Vector2(minf(ends.x, at.x), maxf(ends.y, at.x))
			var out := at + Vector2(0, 3.6)
			y.tread(out - Vector2(0.9, 0), out + Vector2(0.9, 0), 1.2, 2.8, 0.88)
			y.about("flock_%d" % rng.randi_range(0, 3) if n % 2 == row % 2 else "few_hens_%d" % rng.randi_range(0, 2), out + Vector2(0, 1.4), Vector2(1.4, 0.9), rng.randf_range(0, 360), 2.2)
			if rng.randf() < 0.4:
				y.about(y.pick(["drinker_0", "feeder_0"]), out + Vector2(3.0, -0.6), Vector2(0.8, 0.8), y.pick([0.0, 30.0, 330.0]), 0.9)
		if ends.x < INF:
			y.tread(Vector2(ends.x, before + 0.4), Vector2(ends.y, before + 0.4), 0.5, 2.0, 0.5)
	_fruit(y, rng.randi_range(2, 4))
	for k in 2:
		y.about("cockerel_%d" % rng.randi_range(0, 2), Vector2(0, 6), Vector2(18, 10), rng.randf_range(0, 360), 0.8)
	for k in 5:
		y.about("few_hens_%d" % rng.randi_range(0, 2), Vector2(0, 7), Vector2(24, 18), rng.randf_range(0, 360), 1.8, 6)


## A long red barn along the back of the cell or along its side to the left, a pond, a stack of hay and the herd at grass before it.
static func cattle(y: MapYard) -> void:
	var rng := y.rng
	# the barn, the silo at its end and the store of straw before that
	const LONG: Array[Vector3] = [Vector3(-13.4, 0, 5.2), Vector3(-8, 0, 5.2), Vector3(-3, 0, 5.2), Vector3(1.6, 0, 5.2), Vector3(7.4, -2.4, 3.2), Vector3(8.8, 4.3, 4.0), Vector3(12.0, 4.3, 4.0)]
	const SIDE: Array[Vector3] = [Vector3(0, 13.4, 5.2), Vector3(0, 8, 5.2), Vector3(0, 3, 5.2), Vector3(0, -1.6, 5.2), Vector3(-2.4, -7.4, 3.2), Vector3(4.3, -8.8, 4.0), Vector3(4.3, -12.0, 4.0)]
	# where a river runs through, it kept off the back (MapYards.FEET)
	var aside := y.nth % 2 == 1 and y.through.is_empty()
	y.look = y.nth / 2
	var barn: Vector2
	var door: Vector2
	var barrack: Vector2
	var pond: Vector2
	if aside:
		barn = y.house("cow_barn_side", Vector2(-20.6, rng.randf_range(-0.6, 0.6)), SIDE)
		door = barn + Vector2(9.0, 0)
		barrack = Vector2(-1.6, -25.6)
		pond = y.pick([Vector2(16.0, -9.4), Vector2(18.0, 7.6), Vector2(4.6, 20.4)])
		y.tread(barn + Vector2(7.4, -3.6), barn + Vector2(7.4, 12.6), 2.0, 4.4, 1.0, 0.45)
		y.tread(door + Vector2(2.6, -6), door + Vector2(3.0, 5), 2.0, 8.0, 0.36)
	else:
		barn = y.house("cow_barn", Vector2(rng.randf_range(-0.6, 1.4), -18.6), LONG)
		door = barn + Vector2(0, 8.4)
		barrack = Vector2(-22.6, -6.4)
		pond = y.pick([Vector2(-15.5, 9.0), Vector2(18.6, 2.6), Vector2(-8.5, 17.0)])
		# trodden to mud before the doors of the byre, and along their ways to the gate and to the water
		y.tread(barn + Vector2(-12.6, 7.2), barn + Vector2(3.6, 7.2), 2.0, 4.4, 1.0, 0.45)
		y.tread(door + Vector2(-5, 2.5), door + Vector2(6, 3.0), 2.0, 8.0, 0.36)
	if y.on_square():
		# white rails between the yard and the meadow, as in the first game, the way to the gate through them
		if aside:
			_walled_off(y, "rails_0#5", "rails_gate_0#5")
		else:
			y.run_wall("rails_0#5", Vector2(-MapYard.GATE, -2.4), Vector2(MapYard.GATE, -2.4), "rails_gate_0#5", 4)
	# the dung is wheeled out to a heap at the end of the yard, and straw lies in bales by the rails
	barrack = y.luck(barrack, 0.7)
	if y.stand("muck_heap_0", barrack, 0.0, 2.6):
		y.tread(barrack, door + (barrack - door).normalized() * 4.0, 1.0, 2.8, 0.7, 0.3)
	y.about("round_bales_0", Vector2(-15.4, 14.0) if aside else Vector2(17.0, -6.2), Vector2(2.0, 3.0) if aside else Vector2(5.0, 1.0), y.pick([85.0, 95.0]) if aside else y.pick([0.0, 5.0]), 3.4, 30)
	# a hedge of round bushes behind the byre
	for k in 6:
		y.tree(y.pick(["shrub", "hazel", "shrub"]), y.luck(Vector2(-2.0 + 3.1 * k, -27.4) if aside else Vector2(-27.0, -4.0 - 3.1 * k), 0.35), rng.randf_range(0.5, 0.72), 1.1)
	y.lane(door)
	var size := Vector2(rng.randf_range(5.4, 6.6), rng.randf_range(3.3, 4.2))
	var lies := rng.randf_range(-0.5, 0.5)
	if y.clear(pond, 5.0):
		y.pool(pond, size, lies)
		y.tread(door + Vector2(0, 1), pond + (door - pond).normalized() * 3.4, 0.7, 2.6, 0.74, 0.3)
		y.tread(pond + (door - pond).normalized() * 4.0, pond + (door - pond).normalized() * 4.0, 2.0, 3.2, 0.9, 0.8)
		for k in 3:
			var at := pond + (Vector2.from_angle(rng.randf_range(0.5, 2.6)) * (size + Vector2.ONE * 0.2)).rotated(lies)
			y.put("reeds_%d" % rng.randi_range(0, 2), at, rng.randf_range(0, 360))
		y.tree("willow", pond + Vector2(-size.x - 2.6, 1.0), 0.72, 1.6)
		for k in rng.randi_range(2, 3):
			var way := Vector2.from_angle(TAU * (k / 3.0) + rng.randf_range(2.6, 3.6))
			var rim := (way * size).rotated(lies)
			var at := pond + rim + rim.normalized() * 1.5
			y.stand("cow_%d" % rng.randi_range(0, 5), at, rad_to_deg((-rim).angle()) + rng.randf_range(-14, 14), 1.7)
	# in the shade of a great tree some lie and chew
	var shady: Array[Vector2] = [Vector2(23.0, 10.5), Vector2(-22.0, 14.5), Vector2(25.0, -3.5), Vector2(-24.5, 3.0), Vector2(17.0, 20.0)]
	var grown := 0
	for n in shady.size():
		var at := y.luck(shady.pop_at(rng.randi_range(0, shady.size() - 1)), 1.2)
		if grown == 2 or at.distance_to(pond + Vector2(6, 6)) < 7.0 or not y.tree(y.pick(SHADY), at, rng.randf_range(0.74, 0.9), 1.5):
			continue
		grown += 1
		y.tread(at + SHADE_AT * 0.4, at + SHADE_AT, 0.8, 4.4, 0.42)
		for k in rng.randi_range(2, 3) if grown == 1 else rng.randi_range(0, 2):
			y.about("cow_%d" % rng.randi_range(9, 11), at + SHADE_AT, Vector2(4.4, 2.6), y.aside() + rng.randf_range(-40, 40), 1.9)
	var feed := y.about("hay_rack_0", Vector2(4, 3), Vector2(12, 7), y.pick([0.0, 90.0, 30.0, 330.0]), 2.0)
	if feed != Vector2.INF:
		y.tread(feed, feed, 2.0, 3.0, 0.9, 0.5)
		for k in 2:
			var way := Vector2.from_angle(rng.randf_range(0, TAU))
			y.stand("cow_%d" % rng.randi_range(6, 8), feed + way * 4.1, rad_to_deg((-way).angle()), 1.7)
	y.about("water_trough_0", door + (Vector2(2.2, -5) if aside else Vector2(-5, 2.2)), Vector2(0.8, 3) if aside else Vector2(3, 0.8), 90.0 if aside else 0.0, 1.7)
	# the herd grazes facing much the same way
	for herd in 3:
		var middle := Vector2.from_angle(rng.randf_range(0, TAU)) * rng.randf_range(4.0, 17.0) + Vector2(0, 6)
		var way := y.aside()
		for k in rng.randi_range(5, 7):
			var which := rng.randi_range(0, 5) if rng.randf() < 0.8 else rng.randi_range(6, 8)
			var at := y.about("cow_%d" % which, middle, Vector2(9.5, 8.0), way + rng.randf_range(-38, 38), 2.2)
			if k == 0 and at != Vector2.INF:
				y.about("calf_%d" % rng.randi_range(0, 1), at, Vector2(3.6, 3.6), way + rng.randf_range(-60, 60), 1.1)
	for place: Vector2 in [Vector2(25, 6), Vector2(-26, 9), Vector2(14, 23), Vector2(-14, 23), Vector2(-27, -1), Vector2(26, -9)]:
		if rng.randf() < 0.6:
			y.tree(y.pick(BUSHES.slice(0, 3)), y.luck(place, 1.0), rng.randf_range(0.5, 0.8), 1.2)
	# and some keep to themselves all over the meadow
	for k in rng.randi_range(6, 9):
		var at := y.apart("cow_%d" % rng.randi_range(0, 11), Vector2(8, 2) if aside else Vector2(0, 11), Vector2(20, 27) if aside else Vector2(28, 17), y.aside(), 2.2)
		if rng.randf() < 0.25 and at != Vector2.INF:
			y.about("calf_%d" % rng.randi_range(0, 1), at, Vector2(3.6, 3.6), rng.randf_range(0, 360), 1.1)


## A stone house and its barn over a yard where the ewes are shorn, and dry walls from side to side that part the pastures below.
static func sheep(y: MapYard) -> void:
	var rng := y.rng
	const HOUSE: Array[Vector3] = [Vector3(-7.4, 0, 3.4), Vector3(-3, 0, 4.4), Vector3(2.4, 0, 4.4), Vector3(0, 3.6, 2.4)]
	const BARN: Array[Vector3] = [Vector3(-3.4, 0, 4.6), Vector3(2.6, 0, 4.8), Vector3(8.4, 0, 4.0)]
	# along the back, the house to the left or to the right, or one behind the other along the side to the left; where a river runs through,
	# it kept off the back (MapYards.FEET)
	var sort := y.nth % 3 if y.through.is_empty() else 0
	y.look = y.nth / 3
	var swapped := sort == 1
	var aside := sort == 2
	var home := y.house("hill_house", y.luck(Vector2(13.2, -17.6) if swapped else Vector2(-17.0, -15.4) if aside else Vector2(-9.0, -18.4), 0.4), HOUSE)
	var barn := y.house("wool_barn", y.luck(Vector2(-9.4, -18.2) if swapped else Vector2(-20.6, 2.6) if aside else Vector2(6.8, -18.6), 0.4), BARN)
	var through_gate := _walled_off(y, "dry_wall_0", "dry_wall_gate_0") if aside else _parted(y, "dry_wall_0", "dry_wall_gate_0")
	var door := barn + Vector2(0, 6.4)
	var pasture := Vector2(11, 1) if aside else Vector2(0, 12)
	y.tread(home + Vector2(0, 6.4), door, 1.0, 2.8, 0.74)
	y.tread(door + Vector2(-2, 0), door + Vector2(7, 0.6), 2.0, 3.6, 0.86)
	y.tread(door, through_gate, 0.9, 2.4, 0.78)
	y.tread(through_gate + Vector2(-1.5, 0), through_gate + Vector2(1.5, 0), 1.4, 3.0, 0.9, 0.2)
	var out := y.gate()
	if out != Vector2.ZERO:
		var mid := through_gate.lerp(out, 0.5) + Vector2(rng.randf_range(-2.5, 2.5), 0)
		for one: Array in [[through_gate, mid], [mid, out], [out, out * 1.16]]:
			y.tread(one[0], one[1], 0.6, 1.9, 0.7)
	# the clip in hand before the barn
	y.reach_out("wool_cart_0", door + Vector2(rng.randf_range(-3.0, -1.6), 1.4), y.pick([0.0, 15.0, 345.0, 180.0, 195.0]), [Vector3(-0.6, 0, 1.5), Vector3(1.6, 0, 1.2), Vector3(3.6, 0.3, 1.5)])
	var pen := y.about("sheep_pen_0", barn + Vector2(0, 13.0 if aside else 11.4), Vector2(4, 2.4) if aside else Vector2(15, 3.4), y.pick([0.0, 15.0, 30.0, 345.0]), 2.9, 40)
	if pen != Vector2.INF:
		y.tread(pen, pen, 2.0, 1.6, 0.9, 0.4)
	y.about("woolpacks_0", barn + Vector2(-5.0, 6.6), Vector2(2.6, 1.0), y.pick([0.0, 0.0, 15.0]), 2.3)
	y.about("washing_%d" % rng.randi_range(0, 3), home + Vector2(-2, 8.0), Vector2(5, 1.6), y.pick([0.0, 15.0, 345.0]), 1.6)
	y.about("woodpile_%d" % rng.randi_range(0, 1), home + Vector2(4, 6.0), Vector2(3, 1), 0.0, 1.3)
	for k in 2:
		y.about("few_hens_%d" % rng.randi_range(0, 2), home + Vector2(0, 8.0), Vector2(7, 2.4), rng.randf_range(0, 360), 1.7)
	# trees for shelter behind the houses and a few old ones out on the pasture
	for place: Vector2 in [Vector2(-22.6, -13.0), Vector2(-15.6, -25.0), Vector2(21.0, -17.6), Vector2(0.4, -28.4), Vector2(25.4, -10.4), Vector2(-26.4, -6.0)]:
		if rng.randf() < 0.75:
			y.tree(y.pick(["birch", "oak", "maple", "birch"]), y.luck(place, 1.0), rng.randf_range(0.62, 0.84), 1.4)
	for place: Vector2 in [Vector2(-23.0, 10.0), Vector2(24.5, 6.0), Vector2(-4.0, 27.0), Vector2(23.0, 13.0), Vector2(-15.0, 21.0)]:
		if rng.randf() < 0.42:
			var stood := y.luck(place, 1.6)
			if y.tree(y.pick(SHADY), stood, rng.randf_range(0.6, 0.8), 1.4):
				y.tread(stood + SHADE_AT * 0.4, stood + SHADE_AT, 0.7, 4.2, 0.36)
	y.about("shepherd_0", through_gate + (Vector2(7, 3) if aside else Vector2(3, 7)), Vector2(6, 4), y.pick([45.0, 60.0, 90.0, 120.0, 135.0]), 1.6)
	# the hill shows through the thin turf, mostly beside a stone
	for k in 7:
		var stone := y.about("boulders_%d" % rng.randi_range(0, 1), pasture, Vector2(16, 26) if aside else Vector2(26, 16), rng.randf_range(0, 360), 1.3)
		if stone != Vector2.INF:
			var by := stone + Vector2.from_angle(rng.randf_range(0.0, TAU)) * rng.randf_range(0.4, 1.4)
			y.tread(by, by + Vector2.from_angle(rng.randf_range(0.0, TAU)) * rng.randf_range(0.6, 2.2), rng.randf_range(0.7, 1.3), rng.randf_range(1.5, 2.5), rng.randf_range(0.7, 0.95))
	for k in 3:
		y.about(y.pick(["hay_rack_0", "water_trough_0"]) if k == 0 else "ferns_%d" % rng.randi_range(0, 2), pasture, Vector2(14, 24) if aside else Vector2(24, 14), y.pick([0.0, 30.0, 330.0]), 1.9)
	for k in 9:
		y.about("ewes_%d" % rng.randi_range(0, 3), pasture, Vector2(19, 26) if aside else Vector2(26, 19), y.aside(), 3.5, 30)
	for k in 7:
		y.about("few_ewes_%d" % rng.randi_range(0, 1), pasture, Vector2(21, 27) if aside else Vector2(27, 21), y.aside(), 2.0, 16)


## A pink sty with walled runs and mud below it from fence to fence, rooted up and wallowed in, with arks to sleep in.
static func pigs(y: MapYard) -> void:
	var rng := y.rng
	const STY: Array[Vector3] = [Vector3(-6.6, 1.4, 4.4), Vector3(-1.4, 1.6, 4.6), Vector3(4.2, 1.6, 4.6), Vector3(9.4, 1.0, 4.4), Vector3(12.4, 0.2, 3.4)]
	const SIDE: Array[Vector3] = [Vector3(1.4, 6.6, 4.4), Vector3(1.6, 1.4, 4.6), Vector3(1.6, -4.2, 4.6), Vector3(1.0, -9.4, 4.4), Vector3(0.2, -12.4, 3.4)]
	# along the back of the cell or along its side to the left; where a river runs through, it kept off the back (MapYards.FEET)
	var back := y.nth % 2 == 0 or not y.through.is_empty()
	y.look = y.nth / 2
	var over := func(along: float, out: float) -> Vector2: return Vector2(along, out) if back else Vector2(out, along)
	var sty := y.house("pig_house", y.luck(Vector2(-2.6, -19.2), 0.5), STY) if back else y.house("pig_house_side", y.luck(Vector2(-21.4, 1.6), 0.5), SIDE)
	var store := y.luck((Vector2(18.6, -12.6) if rng.randf() < 0.6 else Vector2(-19.0, -15.8)) if back else Vector2(-13.6, -21.0), 0.6)
	if y.clear(store, 3.0):
		y.house("granary", store, [Vector3(0, 0, 3.0)] as Array[Vector3])
	var gated := _parted(y, "rails_0#4", "rails_gate_0#4", 6.4) if back else _walled_off(y, "rails_0#4", "rails_gate_0#4")
	var yard := sty + (Vector2(0, 9.4) if back else Vector2(8.8, 0))
	y.stirred = 1.0
	y.tread(yard + over.call(-10, 0), yard + over.call(12.4 if back else 10.0, 0), 1.6, 3.0, 0.95, 0.5)
	y.tread(yard + over.call(3, 0), gated, 1.0, 2.4, 0.95, 0.6)
	var out := y.gate()
	if out != Vector2.ZERO:
		for one: Array in [[gated, out], [out, out * 1.16]]:
			y.tread(one[0], one[1], 0.9, 2.2, 0.9, 0.5)
	y.about("swill_0", yard + over.call(9.0, 0.6), over.call(2.4, 0.8), y.pick([0.0, 30.0, 330.0]), 1.8)
	y.about("farm_cart_0", yard + over.call(0, 0.4), over.call(7, 0.6), y.pick([0.0, 180.0, 15.0]) + (0.0 if back else 90.0), 2.4)
	# great oaks and chestnuts, whose acorns they are let out for, stand on what grass there is left
	for place: Vector2 in [Vector2(-24.0, 6.0), Vector2(25.4, 3.4), Vector2(-16.0, 20.0), Vector2(22.0, 15.0), Vector2(-1.0, 28.6), Vector2(-26.4, -3.0)]:
		if rng.randf() < 0.55:
			y.tree(y.pick(SHADY), y.luck(place, 1.2), rng.randf_range(0.66, 0.84), 1.5)
	var middle: Vector2 = over.call(0, 11)
	for k in 3:
		for n in 30:
			var size := Vector2(rng.randf_range(2.2, 3.2), rng.randf_range(1.4, 2.0))
			var at: Vector2 = middle + over.call(rng.randf_range(-22, 22), rng.randf_range(-9, 14))
			if y.clear(at, 3.4):
				y.pool(at, size, rng.randf_range(-0.6, 0.6))
				y.tread(at, at, 3.0, 4.0, 1.0, 1.0)
				if k < 2:
					y.put("wallowing_%d" % k, at + Vector2(0.2, 0.2), rng.randf_range(0, 360))
				break
	var feast := y.about("feeding_pigs_0", gated + over.call(0, 8.4), over.call(10, 2.4), y.pick([0.0, 15.0, 345.0]), 3.7, 40)
	if feast != Vector2.INF:
		y.tread(feast - Vector2(2.4, 0), feast + Vector2(2.4, 0), 2.8, 3.0, 1.0, 0.9)
	for k in 5:
		var ark := y.about("ark_%d" % (k % 2), middle, over.call(24, 14), y.pick([0.0, 0.0, 15.0, 345.0, 30.0]), 2.3, 40)
		if ark != Vector2.INF:
			y.tread(ark + Vector2(0, 2.6), ark + Vector2(0, 3.0), 2.2, 3.6, 1.0, 0.8)
	for k in 2:
		var bed := y.about("sow_%d" % k, middle, over.call(22, 13), y.pick([0.0, 15.0, 345.0, 330.0]), 1.9, 30)
		if bed != Vector2.INF:
			y.tread(bed, bed, 1.6, 2.4, 0.96, 0.4)
	for k in 7:
		var at := y.about("pigs_%d" % rng.randi_range(0, 3), middle, over.call(26, 15), rng.randf_range(0, 360), 3.3, 30)
		if at != Vector2.INF:
			y.tread(at, at + Vector2.from_angle(rng.randf_range(0, TAU)) * 3.0, 3.0, 4.0, 1.0, rng.randf_range(0.6, 1.0))
	for k in 6:
		y.about("few_pigs_%d" % rng.randi_range(0, 2), middle, over.call(27, 17), rng.randf_range(0, 360), 1.7, 20)
	for k in 3:
		y.about("piglets_%d" % rng.randi_range(0, 1), middle, over.call(24, 15), rng.randf_range(0, 360), 1.4, 20)
	for k in 5:
		y.about("clods_%d" % rng.randi_range(0, 1), middle, over.call(24, 15), rng.randf_range(0, 360), 1.2, 12)


## Rows of open sheds with cages below a cream house, and a few minks that have got out.
static func minks(y: MapYard) -> void:
	var rng := y.rng
	const HOUSE: Array[Vector3] = [Vector3(-2.4, 0, 3.8), Vector3(2.4, 0, 3.8), Vector3(7.2, 0.4, 3.2), Vector3(0, 3.4, 1.8)]
	# the sheds lie one before the other below the house, or side by side to the right of it; where a river runs through, it kept off the
	# first (MapYards.FEET)
	var back := y.nth % 2 == 0 or not y.through.is_empty()
	var over := func(along: float, out: float) -> Vector2: return Vector2(along, out) if back else Vector2(out, along)
	var home := y.house("mink_house", y.luck(Vector2(rng.randf_range(-7.0, 3.0), -20.8) if back else Vector2(-19.4, -11.4), 0.4), HOUSE)
	var shed := range(-5, 6).map(func(n: int) -> Vector3:
		var foot: Vector2 = over.call(2.1 * n, 0)
		return Vector3(foot.x, foot.y, 1.9))
	var yard := home + Vector2(1.6, 6.6)
	y.tread(yard + Vector2(-5, 0), yard + Vector2(7, 0.4), 1.4, 3.0, 0.86)
	y.lane(yard)
	var aside := rng.randf_range(-3.0, 3.0) + (0.0 if back else 2.4)
	var kind := rng.randi_range(1, 2)
	var apart := rng.randf_range(5.9, 6.3)
	for k in 5:
		var at: Vector2 = over.call(aside + rng.randf_range(-0.8, 0.8) - 0.6 * k, (-7.6 if back else -6.6) + apart * k)
		if shed.any(func(foot: Vector3) -> bool: return not y.off_strips(at + Vector2(foot.x, foot.y), 2.0)):
			continue
		y.house("mink_shed_%d" % (kind if rng.randf() < 0.8 else 3 - kind) + ("" if back else "_side"), at, shed)
		y.tread(at + over.call(-12.4, 2.9), at + over.call(12.4, 2.9), 0.5, 1.5, 0.7)
		y.about("minks_%d" % rng.randi_range(0, 2), at + over.call(0, 3.0), over.call(11, 0.3), rng.randf_range(0, 360), 1.0, 20)
	for side: float in [-1.0, 1.0]:
		y.tread(over.call(side * 13.8 + aside - 1.0, -7), over.call(side * 13.8 + aside - 1.0, 18), 0.6, 1.8, 0.72)
	# pelts drying by the house, in view
	const RACK: Array[Vector3] = [Vector3(-2.4, 0, 1.0), Vector3(0, 0, 1.0), Vector3(2.6, -0.2, 1.2)]
	var racks := 2
	for place: Vector2 in [home + Vector2(-9.6, 3.6), home + Vector2(14.6, 3.4), home + Vector2(-9.0, 0.2), yard + Vector2(-12.0, 0.6), yard + Vector2(12.0, 0.4), home + Vector2(-1.4, 13.6), home + Vector2(-1.8, 18.4)]:
		if racks > 0 and y.reach_out("pelts_%d" % (racks % 2), place, 0.0, RACK):
			racks -= 1
	y.about("feed_round_0", Vector2(0, 5), Vector2(17, 13), y.pick([0.0, 90.0, 270.0]), 1.2, 60)
	y.about("feed_round_0", yard, Vector2(8, 1.0), y.pick([0.0, 15.0, 180.0]), 1.4, 20)
	var out := y.gate()
	if out != Vector2.ZERO:
		var beside := out * 0.86 + out.orthogonal().normalized() * (-5.6 if rng.randf() < 0.5 else 5.6)
		y.stand("mink_sign_0", beside, 0.0, 1.0)
	for place: Vector2 in [Vector2(-22.0, -14.0), Vector2(20.0, -17.0), Vector2(25.0, -6.0), Vector2(-26.0, 0.0), Vector2(24.6, 8.0), Vector2(-24.0, 12.0), Vector2(-10.0, 27.6), Vector2(14.0, 25.4)]:
		if rng.randf() < 0.7:
			y.tree(y.pick(["birch", "lime_tall", "hazel", "maple", "birch"]), y.luck(place, 1.0), rng.randf_range(0.56, 0.86), 1.4)
	y.about("washing_%d" % rng.randi_range(0, 3), home + Vector2(-9, 3), Vector2(3, 3), y.pick([0.0, 90.0, 345.0]), 1.7)
	for k in 5:
		y.about("minks_%d" % rng.randi_range(0, 2), Vector2(0, 6), Vector2(25, 20), rng.randf_range(0, 360), 1.6, 20)


## Has the pastures parted by lengths of a wall or a fence, each turned a little from the one before it: from side to side below
## the yard, and from there down to the fence nearest the viewer; where the gate in it stands, the way from the yard down.
static func _parted(y: MapYard, wall: String, gate: String, below := 4.8) -> Vector2:
	const GATED := 4
	if y.on_square():
		var from := Vector2(-MapYard.GATE, -below + y.rng.randf_range(-1.0, 1.0))
		var across := y.run_wall(wall, from, from + Vector2(2.0 * MapYard.GATE, 0.0), gate, GATED + 1)
		var on_way: Vector2 = across.from[y.rng.randi_range(3, 4)]
		y.run_wall(wall, on_way, Vector2(on_way.x + y.rng.randf_range(-2.0, 2.0), MapYard.GATE))
		return across.gated
	var stride := cos(deg_to_rad(MapYard.TURNS)) * StreetWorks.LENGTH
	var rise := sin(deg_to_rad(MapYard.TURNS)) * StreetWorks.LENGTH
	var ways: Array[int] = []
	var leg: Array[int] = []
	var fork := 0
	var at := Vector2.ZERO
	for n in 60:
		ways.assign(range(9).map(func(_k: int) -> int: return 1 if y.rng.randf() < 0.5 else -1))
		leg.assign(range(5).map(func(_k: int) -> int: return 1 if y.rng.randf() < 0.5 else -1))
		fork = y.rng.randi_range(2, 3)
		var foot_x := -MapYard.GATE + fork * stride - rise * _sum(leg, 5)
		at = Vector2(-MapYard.GATE, (MapYard.GATE - absf(foot_x) * 0.5) / 0.866 - leg.size() * stride - rise * _sum(ways, fork))
		if absi(_sum(leg, 5)) < 3 and range(1, 9).all(func(k: int) -> bool: return absf(at.y + rise * _sum(ways, k) + below) < 3.0):
			break
	var gated := Vector2.ZERO
	for n in ways.size():
		if n == fork:
			var down := at
			for way: int in leg:
				down = y.length(wall, down, 90.0 + MapYard.TURNS * way)
		var on := y.length(gate if n == GATED else wall, at, MapYard.TURNS * ways[n])
		if n == GATED:
			gated = at.lerp(on, 0.5)
		at = on
	return gated


## The same from the fence at the back down to the one nearest the viewer, beside a yard along the side to the left; where the gate in it
## stands.
static func _walled_off(y: MapYard, wall: String, gate: String) -> Vector2:
	const GATED := 4
	if y.on_square():
		return y.run_wall(wall, Vector2(-8.0, -MapYard.GATE), Vector2(-8.0, MapYard.GATE), gate, GATED).gated
	var rise := sin(deg_to_rad(MapYard.TURNS)) * StreetWorks.LENGTH
	var ways: Array[int] = []
	for n in 60:
		ways.assign(range(9).map(func(_k: int) -> int: return 1 if y.rng.randf() < 0.5 else -1))
		if absi(_sum(ways, 9)) == 1 and range(1, 9).all(func(k: int) -> bool: return absf(rise * _sum(ways, k)) < 4.0):
			break
	# nine lengths reach from fence to fence there
	var from := -8.0 + 0.5 * rise * _sum(ways, 9)
	var at := Vector2(from, -(MapYard.GATE - absf(from) * 0.5) / 0.866)
	var gated := Vector2.ZERO
	for n in ways.size():
		var on := y.length(gate if n == GATED else wall, at, 90.0 + MapYard.TURNS * ways[n])
		if n == GATED:
			gated = at.lerp(on, 0.5)
		at = on
	return gated


static func _sum(of: Array[int], many: int) -> int:
	return of.slice(0, many).reduce(func(sum: int, one: int) -> int: return sum + one, 0)


## A few fruit trees that give shade along the sides, and bushes in the corners.
static func _fruit(y: MapYard, many: int) -> void:
	var places: Array[Vector2] = [Vector2(24.5, 9), Vector2(17, 21), Vector2(0, 28), Vector2(-15, 21.5), Vector2(-25, 11.5), Vector2(25.4, -8), Vector2(9, 27)]
	var stood := 0
	for n in places.size():
		var place: Vector2 = places.pop_at(y.rng.randi_range(0, places.size() - 1))
		var at := y.luck(place, 1.4)
		if stood < many and y.tree(y.pick(FRUIT), at, y.rng.randf_range(0.86, 1.06), 1.6):
			stood += 1
			y.tread(at, at, 0.8, 2.6, 0.46)
		elif y.tree(y.pick(BUSHES), at, y.rng.randf_range(0.5, 0.8), 1.2):
			pass
