class_name MapYard
extends RefCounted
## One cell laid out as a farm or a camp (MapYards): what stands in it and where, what is worn bare and what is sown, all from the middle
## of the cell, and whether there is room for more.

const PAINT: Shader = preload("res://game/map/yard.gdshader")
const OVER_GROUND := 0.04
## How far from the middle of its cell towards any side all in a yard keeps, inside the fence round it, in metres.
const WITHIN := 28.6
## To how many degrees what stands there is turned, as every way it is turned takes a picture of its own.
const TURNS := 15.0
## How bare the ground is where no tuft of the meadow stands any more, and where none does that animals graze.
const NO_TUFTS := 0.6
const NONE_GRAZED := 0.28
const MOST_RUNS := 40
## How far in from the edge of a field the meadow grows.
const RIM := 1.1
const WEEDS := 2.4
## What the ground looks like where it is only worn thin: dry grass, or the needles of a wood.
const GRASS := Vector3(0.235, 0.232, 0.075)
const LITTER := Vector3(0.105, 0.082, 0.040)
const SAND := Vector3(0.560, 0.400, 0.205)
## In place of how muddy it is, that the ground lies deep in chips and sawdust.
const SAWDUST := -1.0
## The way to the viewer, a little to the left, and how far from the middle of the cell the gate in its fence stands.
const NEAREST := Vector2(0.62, 0.78)
const GATE := 29.9
## How far all about a field without a fence keeps in a cell on squares: inside the road there may be round it.
const OPEN_SQUARE := 31.1
## How long the lengths of a wall that parts a yard on squares are at most: they run into one another a little.
const PARTING := 6.4
## What stands about farms of hot lands in place of trees that do not grow there.
const SHELTER := {"jungle": ["jungle_1", "jungle_2", "jungle_3", "palm_1", "palm_2", "palm_3"], "desert": ["date_palm_1", "date_palm_2"]}
const TEMPERATE: Array[String] = ["oak", "maple", "birch", "chestnut", "copper_beech", "lime_1", "lime_2", "lime_tall", "poplar", "willow", "hazel", "lilac", "lilac_white", "shrub"]
## How many looks the houses of the commonest farms have (godot/blender/farm_looks.py), each a model of its own with _2 or _3 after its
## name.
const LOOKS := {
	"apple_house": 3, "apple_gable": 3, "apple_store": 3, "altland_house": 3, "cider_house": 3, "maize_house": 3, "pannon_house": 3, "beet_house": 3, "sugar_house": 3, "oast": 3, "flax_house": 3, "corn_crib": 3, "henhouse": 3, "henhouse_side": 3, "egg_house": 3, "cow_barn": 3, "cow_barn_side": 3,
	"hill_house": 3, "pig_house": 3, "pig_house_side": 3, "granary": 3, "rice_house": 3, "rice_barn": 3, "tea_factory": 2, "coffee_house": 3, "soy_house": 2,
	"cotton_gin": 2, "cotton_house": 3, "orange_house": 3, "orange_shed": 3, "date_house": 3, "pigeon_tower": 2, "banana_house": 3, "banana_shed": 3,
	"cocoa_house": 2, "cane_house": 2, "wine_house": 2,
}

var rng := RandomNumberGenerator.new()
var ways: Array[Vector2] = []
## The sides with land past them, where a gate may stand.
var dry: Array[Vector2] = []
## What runs through the cell, each the outline of a strip of the plain.
var through: Array[PackedVector2Array] = []
## Circles where something stands: the x and y of the middle of each and how far it reaches.
var taken: Array[Vector3] = []
## Circles all in it keeps to, if it is no more than a glade.
var glade: Array = []
var houses: Array[Array] = []
## What land it lies in: "", "jungle" or "desert".
var lies_in := ""
## Whether animals eat its grass down, how far and what colour that has then.
var grazed := false
var nap := PackedVector2Array()
var sward := Vector3.ONE
## Which look they all have, counted from 0 and through again, and which of the ways to lay out a yard of its kind this is.
var look := 0
var nth := 0
var things := {}
var trees: Array[Dictionary] = []
var runs := PackedVector4Array()
var worn := PackedVector4Array()
var pools := PackedVector4Array()
var lies := PackedFloat32Array()
## How much of its mud what wallows in a pool has stirred up in it.
var stirred := 0.0
## How far towards any side of the cell all in it keeps.
var within := WITHIN
## The fence round it on squares, where each of its lengths begins, and the one with the gate.
var loop := PackedVector2Array()
var gated := -1
## By how much what grows in rows is turned off the way they run along, and where bushes stand at the edge of a field, how far round them
## nothing grows.
var turned := 0.0
var bushes := PackedVector3Array()
## The field of a farm that sows one: its outline, what of that is sown, what is harvested already and along which of MapCrops.ways
## its rows run.
var field := PackedVector2Array()
## A field that is one picture (MapPainted.field), if it is.
var painted := {}
var crops: Array[PackedVector2Array] = []
var reaped: Array[PackedVector2Array] = []
## The earth under both, which is strewn a little past the edges of the field.
var sown_earth: Array[PackedVector2Array] = []
var bare_earth: Array[PackedVector2Array] = []
var along := 0
var row := ""
## How far across the field from the middle of the cell what still stands in it ends, and the field itself.
var stands_to := 0.0
var ends_at := 0.0
## By how many metres to either side its rows wind.
var winding := 0.0
## A field in several plots: of each the row that grows there, its lands and whether these lie under water.
var plots: Array[Dictionary] = []
## The way through a field that stays standing, from the yard, over a bend, out of the cell.
var way: Array[Vector2] = []


func on_square() -> bool:
	return ways.size() == 4


## Whether nothing stands or runs so near a spot, inside the fence and off the field.
func clear(at: Vector2, reach: float) -> bool:
	for way in ways:
		if at.dot(way) > within - reach:
			return false
	if not loop.is_empty() and range(6).any(func(k: int) -> bool: return not Geometry2D.is_point_in_polygon(at + Vector2.from_angle(TAU * k / 6.0) * (reach + 0.4), loop)):
		return false
	if _on(crops, at, 0.6 * reach) or _on(reaped, at, 0.6 * reach):
		return false
	if not glade.is_empty() and not glade.any(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) < one.z - 0.6 * reach):
		return false
	for one in taken:
		if at.distance_squared_to(Vector2(one.x, one.y)) < (one.z + reach) * (one.z + reach):
			return false
	return off_strips(at, reach)


## Whether anything within reach of a spot lies on some lands.
func _on(lands: Array[PackedVector2Array], at: Vector2, reach: float) -> bool:
	return lands.any(func(land: PackedVector2Array) -> bool: return range(7).any(func(k: int) -> bool:
		return Geometry2D.is_point_in_polygon(at + (Vector2.ZERO if k == 6 else Vector2.from_angle(TAU * k / 6.0) * reach), land)))


## All the ground inside a fence that runs straight along the sides of the cell.
func up_to_fence() -> PackedVector2Array:
	var found := PackedVector2Array()
	for k in ways.size():
		found.append((ways[k] + ways[(k + 1) % ways.size()]).normalized() * GATE / cos(PI / ways.size()))
	return found


## Which way the rows of a field run.
func rows_run() -> Vector2:
	return MapCrops.ways()[along].rotated(turned)


## Whether so much round a spot lies on what is harvested already, clear of all else.
func on_reaped(at: Vector2, reach: float) -> bool:
	return off_strips(at, reach) and not taken.any(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) < one.z + reach) and reaped.any(func(land: PackedVector2Array) -> bool:
		return range(6).all(func(k: int) -> bool: return Geometry2D.is_point_in_polygon(at + Vector2.from_angle(TAU * k / 6.0) * reach, land)))


## Stands a thing somewhere on what is harvested already, clear of all else; where, or INF.
func reap(name_: String, turn: float, reach: float, tries := 30) -> Vector2:
	for n in tries:
		if reaped.is_empty():
			break
		var land: PackedVector2Array = pick(reaped)
		var a := rng.randi_range(0, land.size() - 1)
		var at := land[a].lerp(land[rng.randi_range(0, land.size() - 1)], rng.randf()).lerp(land[rng.randi_range(0, land.size() - 1)], rng.randf())
		var fits := range(6).all(func(k: int) -> bool: return Geometry2D.is_point_in_polygon(at + Vector2.from_angle(TAU * k / 6.0) * 0.8 * reach, land))
		if fits and off_strips(at, reach) and not taken.any(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) < one.z + reach):
			taken.append(Vector3(at.x, at.y, reach))
			put(name_, at, turn)
			return at
	return Vector2.INF


func off_strips(at: Vector2, reach: float) -> bool:
	for strip in through:
		for k in 7:
			if Geometry2D.is_point_in_polygon(at + (Vector2.ZERO if k == 6 else Vector2.from_angle(TAU * k / 6.0) * reach), strip):
				return false
	return true


func luck(one: Vector2, spread: float) -> Vector2:
	return one + Vector2(rng.randf_range(-spread, spread), rng.randf_range(-spread, spread))


func pick(from: Array) -> Variant:
	return from[rng.randi_range(0, from.size() - 1)]


## Stands a house at a spot, or as near to that as it stands dry, `feet` the circles over it from there; where it stands.
func house(model: String, at: Vector2, feet: Array, turn := 0.0) -> Vector2:
	at = _dry_for(feet, at)
	var on: int = look % LOOKS.get(model, 1)
	houses.append([model if on == 0 else "%s_%d" % [model, on + 1], Transform3D(Basis(Vector3.UP, turn), Vector3(at.x, 0.0, at.y))])
	for one: Vector3 in feet:
		taken.append(Vector3(at.x + one.x, at.y + one.y, one.z))
	return at


func _same_bank(one: Vector2, other: Vector2) -> bool:
	for n in range(1, 12):
		if not off_strips(one.lerp(other, n / 12.0), 0.0):
			return false
	return true


func _dry_for(feet: Array, place: Vector2) -> Vector2:
	if through.is_empty():
		return place
	var best := place
	var least := INF
	for ring in 9:
		for k in (12 if ring > 0 else 1):
			var at := place + Vector2.from_angle(TAU * k / 12.0) * 3.0 * ring
			var bad := 3.0 * ring
			if not houses.is_empty() and not _same_bank(at, Vector2(houses[0][1].origin.x, houses[0][1].origin.z)):
				bad += 60.0
			for one: Vector3 in feet:
				var foot := at + Vector2(one.x, one.y)
				bad += 0.0 if off_strips(foot, one.z) else 40.0
				for way in ways:
					bad += 40.0 * maxf(foot.dot(way) + one.z - GATE + 0.4, 0.0)
				for other in taken:
					bad += 10.0 * maxf(one.z + other.z - foot.distance_to(Vector2(other.x, other.y)), 0.0)
			if bad < least:
				least = bad
				best = at
		if least < 3.0 * ring + 3.0:
			break
	return best


## Stands a thing where there is room for it; whether there was.
func stand(name_: String, at: Vector2, turn: float, reach: float) -> bool:
	if not clear(at, reach):
		return false
	taken.append(Vector3(at.x, at.y, reach))
	put(name_, at, turn)
	return true


## Stands a long thing where there is room for all of it, `feet` the circles over it from there before it is turned; whether there was.
func reach_out(name_: String, at: Vector2, turn: float, feet: Array) -> bool:
	turn = roundf(turn / TURNS) * TURNS
	var over: Array[Vector3] = []
	for foot: Vector3 in feet:
		var on := at + Vector2(foot.x, foot.y).rotated(deg_to_rad(turn))
		if not off_strips(on, foot.z) or taken.any(func(one: Vector3) -> bool: return on.distance_to(Vector2(one.x, one.y)) < one.z + foot.z - 0.3):
			return false
		over.append(Vector3(on.x, on.y, foot.z))
	taken.append_array(over)
	put(name_, at, turn)
	return true


## A spot so far inside the edge of the glade, or INF if luck finds none.
func at_edge(inside: float) -> Vector2:
	for n in 12:
		var ring: Vector3 = pick(glade)
		var at := Vector2(ring.x, ring.y) + Vector2.from_angle(rng.randf_range(0, TAU)) * (ring.z - inside)
		if glade.all(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) > one.z - inside - 0.01):
			return at
	return Vector2.INF


func put(name_: String, at: Vector2, turn: float) -> void:
	var row: PackedFloat32Array = things.get(name_, PackedFloat32Array())
	row.append_array([at.x, at.y, fposmod(roundf(turn / TURNS) * TURNS, 360.0)])
	things[name_] = row


## Stands a thing somewhere about a spot, in some tries; where it came to stand, or INF.
func about(name_: String, middle: Vector2, spread: Vector2, turn: float, reach: float, tries := 14) -> Vector2:
	for n in tries:
		var at := middle + Vector2(rng.randf_range(-1.0, 1.0) * spread.x, rng.randf_range(-1.0, 1.0) * spread.y)
		if stand(name_, at, turn, reach):
			return at
	return Vector2.INF


## The same for one that keeps to itself: where of some places all that stands there is furthest off.
func apart(name_: String, middle: Vector2, spread: Vector2, turn: float, reach: float) -> Vector2:
	const TRIES := 14
	var best := Vector2.INF
	var most := 0.0
	for n in TRIES:
		var at := middle + Vector2(rng.randf_range(-1.0, 1.0) * spread.x, rng.randf_range(-1.0, 1.0) * spread.y)
		var least := INF
		for one in taken:
			least = minf(least, at.distance_to(Vector2(one.x, one.y)) - one.z)
		if least > most and clear(at, reach):
			most = least
			best = at
	return best if best != Vector2.INF and stand(name_, best, turn, reach) else Vector2.INF


## The tree of a kind that grows here.
func local(kind: String) -> String:
	return pick(SHELTER[lies_in]) if SHELTER.has(lies_in) and kind in TEMPERATE else kind


func tree(kind: String, at: Vector2, size: float, reach: float) -> bool:
	if not clear(at, reach):
		return false
	kind = local(kind)
	taken.append(Vector3(at.x, at.y, reach))
	plant(kind, at, size)
	return true


## The same wherever it is told, among what is sown or in a row with others.
func plant(kind: String, at: Vector2, size: float) -> void:
	var tone := rng.randf_range(0.46, 0.53)
	var lit := Color(tone * 1.18, tone * 1.34, tone * 1.22, 0.15) if kind.begins_with("jungle") or kind.begins_with("palm") else MapWilds.tint(kind, tone)
	trees.append({"kind": kind, "s": size, "at": Vector3(at.x, 0.0, at.y), "tint": lit})


## A pool, how far it reaches along itself and across, and the way it lies.
func pool(at: Vector2, size: Vector2, turn: float) -> void:
	pools.append(Vector4(at.x, at.y, size.x, size.y))
	lies.append(turn)
	var along := Vector2.from_angle(turn) * (size.x - size.y)
	for n in 3:
		var on := at + along * (n - 1)
		taken.append(Vector3(on.x, on.y, size.y + 0.4))


## A way to stand that shows an animal's flank to the viewer.
func aside() -> float:
	return (135.0 if rng.randf() < 0.5 else 315.0) + rng.randf_range(-24, 24)


## Where the gate in the fence stands, as the core has it (streets/fences.cpp): on the side nearest the viewer that no track
## runs across.
func gate() -> Vector2:
	if gated >= 0:
		return (loop[gated] + loop[(gated + 1) % loop.size()]) / 2.0
	var out := Vector2.ZERO
	var most := -INF
	for way in dry:
		var near := way.dot(NEAREST) - (0.0 if off_strips(way * GATE, 2.0) else 10.0)
		if near > most:
			most = near
			out = way
	return out * GATE


## A track from a spot to the gate and out of it.
func lane(from: Vector2) -> void:
	var to := gate()
	if to == Vector2.ZERO:
		return
	var bend := from.lerp(to, 0.5) + (to - from).orthogonal().normalized() * rng.randf_range(-3.0, 3.0)
	for leg: Array in [[from, bend], [bend, to], [to, to + to.normalized() * 5.0]]:
		tread(leg[0], leg[1], 0.7, 1.9, 0.72, 0.0, true)
		for n in 5:
			var at: Vector2 = leg[0].lerp(leg[1], n / 4.0)
			taken.append(Vector3(at.x, at.y, 1.1))


## A length of the wall or the fence there is round the farm, or a gate in it, along a way from a spot, unless something runs
## through there; where it ends.
func length(name_: String, from: Vector2, heading: float) -> Vector2:
	var along := Vector2.from_angle(deg_to_rad(heading)) * StreetWorks.LENGTH
	var kept := true
	for n in 4:
		kept = kept and off_strips(from + along * n / 3.0, 0.8)
	if kept:
		put(name_, from + along / 2.0, heading + 90.0)
		for n in 4:
			var at := from + along * (n + 0.5) / 4.0
			taken.append(Vector3(at.x, at.y, 1.2))
	return from + along


## A wall or a fence from one spot to another, each length of it turned a little from the one before it, and a gate in place of the one so
## many along; where each length begins ("from") and the middle of the gate ("gated").
func run_wall(name_: String, from: Vector2, to: Vector2, gate_ := "", gated := -1) -> Dictionary:
	if not loop.is_empty():
		# no further than the fence round it all
		var within_ := Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([from, to]), loop)
		if not within_.is_empty():
			from = within_[0][0]
			to = within_[-1][-1]
	var many := ceili(from.distance_to(to) / PARTING)
	var way := (to - from) / many
	var aside := way.rotated(PI / 2.0) * tan(deg_to_rad(TURNS))
	var strays := 0
	var found := {"from": [from] as Array[Vector2], "gated": from}
	for n in many:
		var turn := 1 if rng.randf() < 0.5 else -1
		if absi(strays + turn) > 1:
			turn = -turn
		var at: Vector2 = found.from[-1]
		var ends := length(gate_ if n == gated else name_, at, rad_to_deg(way.angle()) + TURNS * turn)
		if n == gated:
			found.gated = at.lerp(ends, 0.5)
		strays += turn
		found.from.append(from + way * (n + 1) + aside * strays)
	return found


## Draws the fence round a farm on squares: lengths of it that turn a little from one to the next, so that its sides wander inwards and its
## corners are round, with a gate in the side nearest the viewer. It closes, as sides across from each other are of the same lengths.
func fence_round(name_: String, gate_: String) -> void:
	const ON_SIDE := 6
	const CORNER: Array[int] = [2, 4]
	var out := gate().normalized()
	var strays: Array = [pick([[1, -1, 1, -1, 0, 0], [1, -1, 0, 0, 0, 0]]), pick([[1, -1, 1, -1, 0, 0], [1, -1, 0, 0, 0, 0]])]
	var at := Vector2.ZERO
	var turns: Array[float] = []
	var may: Array[int] = []
	for side in 4:
		var kept := []
		for n in 60:
			# never out past where the side runs, and never far in
			kept = strays[side % 2].duplicate()
			for k in ON_SIDE:
				kept.push_back(kept.pop_at(rng.randi_range(0, ON_SIDE - 1 - k)))
			var off := 0
			var fits := true
			for turn: int in kept:
				off += turn
				fits = fits and off >= 0 and off <= 1
			if fits and (kept[2] == 0 or kept[3] == 0):
				break
		var heading := 90.0 * side
		# the sides are gone round with the inside of the farm on the right: along the back first
		if out.is_equal_approx(Vector2.from_angle(deg_to_rad(heading - 90.0))):
			may.append(loop.size() + (2 if kept[2] == 0 else 3))
		for turn: int in kept + CORNER:
			loop.append(at)
			turns.append(heading + TURNS * turn)
			at += Vector2.from_angle(deg_to_rad(turns[-1])) * StreetWorks.LENGTH
	var box := Rect2(loop[0], Vector2.ZERO)
	for one in loop:
		box = box.expand(one)
	for k in loop.size():
		loop[k] -= box.get_center()
	gated = may[0] if not may.is_empty() else -1
	for k in loop.size():
		var along := Vector2.from_angle(deg_to_rad(turns[k])) * StreetWorks.LENGTH
		var middle := loop[k] + along / 2.0
		if [0.1, 0.5, 0.9].all(func(share: float) -> bool: return off_strips(loop[k] + along * share, 0.6)):
			put(gate_ if k == gated else name_, middle, turns[k] - 90.0)


## An outline as drawn by hand: its corners rounded and its sides wandering inwards by up to so many metres. No point of it comes to lie
## the other side of another, as all of them only draw nearer to its middle.
func by_hand(outline: PackedVector2Array, wander: float, lopsided := 0.0) -> PackedVector2Array:
	const STEP := 2.6
	const ROUNDED := 9.0
	const MOST_ROUNDED := 20.0
	var middle := Vector2.ZERO
	for corner in outline:
		middle += corner / outline.size()
	var waves: Array[Vector3] = []
	for k in 5:
		waves.append(Vector3(pick([2, 3, 4, 5, 7, 9]), rng.randf_range(0.0, TAU), rng.randf_range(0.4, 1.0)))
	var whole := 0.0
	for wave in waves:
		whole += wave.z
	# how one side of it is fuller than another, and one corner rounder
	var leans: Array[Vector2] = []
	for k in 3:
		leans.append(Vector2(rng.randf_range(0.0, TAU), rng.randf_range(0.4, 1.0)))
	var rounded := PackedFloat32Array()
	for corner in outline:
		rounded.append(lerpf(ROUNDED, MOST_ROUNDED, rng.randf()) if lopsided > 0.0 else ROUNDED)
	var found := PackedVector2Array()
	for k in outline.size():
		var a := outline[k]
		var b := outline[(k + 1) % outline.size()]
		var many := maxi(1, ceili(a.distance_to(b) / STEP))
		for n in many:
			var p := a.lerp(b, float(n) / many)
			var way := (p - middle).angle()
			var drawn := 0.0
			for wave in waves:
				drawn += wave.z * (0.5 + 0.5 * sin(way * wave.x + wave.y)) / whole
			var lean := 0.0
			for wave in leans.size():
				lean += leans[wave].y * sin(way * (wave + 1) + leans[wave].x) / (leans[0].y + leans[1].y + leans[2].y)
			var to_corner := minf(p.distance_to(a), p.distance_to(b))
			var bend := rounded[k] if p.distance_to(a) < p.distance_to(b) else rounded[(k + 1) % outline.size()]
			var in_ := wander * smoothstep(0.15, 0.85, drawn) + lopsided * smoothstep(-0.1, 0.8, lean) + 0.42 * bend * pow(maxf(0.0, 1.0 - to_corner / bend), 2.0) + rng.randf_range(-0.35, 0.35)
			found.append(p + (middle - p).normalized() * maxf(in_, 0.0))
	return found


## Fills the corners behind the houses of a farm on squares, where these leave them free, each with something else: a kitchen garden, a
## few fruit trees, great trees with wood stacked under them or, now and then, bees.
func fill_corners() -> void:
	const OFF := Vector2(6.0, 5.6)
	var sorts := [0, 1, 3, 0, 1, 3, 0, 1, 3, 2]
	if grazed:
		sorts = [1, 3, 1, 3, 1, 3, 2]
	for side: float in [-1.0, 1.0]:
		var middle := Vector2(side * (within - OFF.x), -(within - OFF.y))
		var sort: int = pick(sorts)
		sorts = sorts.filter(func(one: int) -> bool: return one != sort)
		match sort:
			0:
				for k in 6:
					@warning_ignore("integer_division")
					stand("bed_%d" % pick([0, 1, 2, 3, 4, 5, 7]), middle + Vector2(3.3 * (k % 3 - 1), 3.5 * (k / 3) - 1.7), 270.0, 1.5)
				about("watering_%d" % rng.randi_range(0, 3), middle + Vector2(-side * 6.0, 0), Vector2(1.0, 3.0), rng.randf_range(0, 360), 0.6)
			1:
				for k in 4:
					@warning_ignore("integer_division")
					var at := middle + Vector2(5.6 * (k % 2) - 2.8, 5.6 * (k / 2) - 2.8)
					if tree(pick(MapAnimalYards.FRUIT), luck(at, 0.4), rng.randf_range(0.8, 1.0), 1.6):
						put("windfalls_%d" % rng.randi_range(0, 1), at + Vector2(0.4, 0.8), rng.randf_range(0, 360))
			2:
				tree("lime_tall", luck(middle + Vector2(side * 3.4, -2.6), 0.6), rng.randf_range(0.74, 0.9), 1.4)
				for k in 3:
					stand("skeps_%d" % rng.randi_range(0, 1), middle + Vector2(3.0 * (k - 1), 1.6 + rng.randf_range(-0.3, 0.3)), 0.0, 1.0)
				tree(pick(["lilac", "hazel"]), luck(middle + Vector2(-side * 5.0, -2.0), 0.6), rng.randf_range(0.6, 0.8), 1.1)
			3:
				for at: Vector2 in [Vector2(3.2, -2.8), Vector2(-3.0, -2.2), Vector2(2.4, 3.6)]:
					tree(pick(["oak", "maple", "lime_tall", "birch", "chestnut"]), luck(middle + Vector2(side * at.x, at.y), 0.8), rng.randf_range(0.66, 0.88), 1.5)
				about("woodpile_%d" % rng.randi_range(0, 1), middle + Vector2(-side * 2.6, 2.6), Vector2(1.0, 1.0), 0.0, 1.5)


## Has the ground worn between two spots: so far to either side, running out over so much more, how bare and how muddy. Only what `fords`
## goes on past water.
func tread(from: Vector2, to: Vector2, wide: float, out: float, bare: float, mud := 0.0, fords := false) -> void:
	if not fords and not through.is_empty():
		const STEPS := 12
		var got := 0
		while got <= STEPS and off_strips(from.lerp(to, float(got) / STEPS), 0.6 * wide):
			got += 1
		if got == 0:
			return
		to = from.lerp(to, float(got - 1) / STEPS)
	if runs.size() < MOST_RUNS:
		runs.append(Vector4(from.x, from.y, to.x, to.y))
		worn.append(Vector4(wide, out, bare, mud))


## The sheet that shows what is worn bare, how dusty that is, and its pools.
func ground(dusty: float, wooded: bool) -> ArrayMesh:
	var paint := ShaderMaterial.new()
	paint.shader = PAINT
	# under the banks of minor rivers and their water, which ways across them ford
	paint.render_priority = -6
	for told: Array in [["paving", load("res://textures/paving.webp")], ["rough", MapLook.noise()], ["sun", MapLook.sun_way()], ["meadow_turn", GameView.YAW],
			["dusty", dusty], ["thinned", SAND if lies_in == "desert" else LITTER if wooded else GRASS], ["many", runs.size()], ["runs", runs], ["worn", worn], ["waters", pools.size()], ["pools", pools], ["lies", lies], ["stirred", stirred]]:
		paint.set_shader_parameter(told[0], told[1])
	var half := WITHIN * 1.3
	if not nap.is_empty():
		paint.set_shader_parameter("pasture", load("res://textures/pasture.webp"))
		paint.set_shader_parameter("eaten_up", MapFarms.DUG)
		paint.set_shader_parameter("sward", sward)
		MapFarms.tell_outline(paint, nap)
	var verts := PackedVector3Array([Vector3(-half, OVER_GROUND, -half), Vector3(half, OVER_GROUND, -half), Vector3(half, OVER_GROUND, half), Vector3(-half, OVER_GROUND, half)])
	var up := PackedVector3Array()
	up.resize(4)
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	uvs.resize(4)
	var mesh := MapLand._mesh(verts, up, uvs, PackedInt32Array([0, 1, 2, 0, 2, 3]))
	mesh.surface_set_material(0, paint)
	return mesh


## Where no tuft stands: all that is worn bare, a round sheet at a time.
func kept() -> ArrayMesh:
	var verts := PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3.ZERO])
	for k in runs.size():
		if worn[k].z < (NONE_GRAZED if grazed else NO_TUFTS):
			continue
		var from := Vector2(runs[k].x, runs[k].y)
		var to := Vector2(runs[k].z, runs[k].w)
		var reach := worn[k].x + 0.35 * worn[k].y
		var steps := ceili(from.distance_to(to) / maxf(reach, 0.5)) + 1
		for n in steps:
			_round(verts, from.lerp(to, float(n) / maxf(steps - 1, 1)), Vector2(reach, reach), 0.0)
	for k in pools.size():
		_round(verts, Vector2(pools[k].x, pools[k].y), Vector2(pools[k].z, pools[k].w) + Vector2.ONE * 1.4, lies[k])
	for land: PackedVector2Array in painted.get("kept", []):
		for corner in Geometry2D.triangulate_polygon(land):
			verts.append(Vector3(land[corner].x, 0.0, land[corner].y))
	var short: Array[PackedVector2Array] = crops + reaped
	if not nap.is_empty():
		short.append(nap)
	for land in short:
		# weeds grow into the edge of an open field
		for inside in Geometry2D.offset_polygon(land, -WEEDS if loop.is_empty() else -RIM):
			for corner in Geometry2D.triangulate_polygon(inside):
				verts.append(Vector3(inside[corner].x, 0.0, inside[corner].y))
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	uvs.resize(verts.size())
	return MapLand._mesh(verts, up, uvs, PackedInt32Array(range(verts.size())))


static func _round(verts: PackedVector3Array, middle: Vector2, reach: Vector2, turn: float) -> void:
	const MANY := 14
	for k in MANY:
		verts.append(Vector3(middle.x, 0.0, middle.y))
		for n: int in [k, k + 1]:
			var at := middle + (Vector2.from_angle(TAU * n / MANY) * reach).rotated(turn)
			verts.append(Vector3(at.x, 0.0, at.y))
