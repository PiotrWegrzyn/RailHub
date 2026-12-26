class_name MapCropYards
extends RefCounted
## The farms that sow or plant most of their cell (MapYards), each laid out by its own luck: a farmstead at the back, the field before it
## and what of that is harvested already.

## What is sown on farms whose crop takes up most of their cell: the colour it has from afar and that of its soil, how much of that it
## covers, how far behind the middle of the cell its field ends, how far that reaches of the way to the sides of the cell and how wide
## a strip of it is harvested, at least and at most, or how wide the way through what stays standing after it is. A grove has "bands" so
## far apart instead of a row, worn bare under its trees.
## Of a crop that looks another way on some farms these are its "looks", each what it has in place of that. What is "lifted", from this to
## that share of the field, leaves ground of its own ("dug").
const SOWN := {
	"potato farm": {"row": "potato", "dug": "broken_earth", "crop": "5f7d34", "soil": "a37b50", "covers": 0.26, "back": 11.4, "along": 0, "share": 0.93, "lifted": Vector2(0.28, 0.4), "looks": [
		{}, {"row": "potato_bloom", "crop": "7f8d55"}, {"row": "potato_withered", "crop": "a08439"}]},
	"sugar field": {"row": "beet", "crop": "477d20", "soil": "8f6b47", "covers": 0.42, "back": 11.8, "along": 0, "share": 0.93, "lifted": Vector2(0.18, 0.28)},
	"cane field": {"row": "cane", "crop": "628720", "soil": "7a5a3c", "covers": 0.9, "back": 10.8, "along": 0, "share": 0.93, "reaped": Vector2(7, 11)},
	"maize field": {"row": "maize", "crop": "5a751e", "soil": "6e543a", "covers": 0.86, "back": 11.4, "along": 0, "share": 0.93, "reaped": Vector2(6, 10)},
	"flax field": {"row": "flax", "crop": "5a6f92", "soil": "83844c", "covers": 0.92, "back": 7.4, "share": 0.93, "reaped": Vector2(10, 20)},
	"hop garden": {"row": "hop_row", "crop": "49781d", "soil": "705a3f", "covers": 0.62, "back": 7.6, "share": 0.755, "reaped": Vector2(9, 13)},
	"vineyard": {"row": "vine_row", "crop": "536f18", "soil": "8a7150", "covers": 0.66, "back": 9.6, "share": 0.77, "lane": 4.4},
	"rice paddy": {"row": "rice", "crop": "6d9834", "soil": "6f9a3c", "covers": 1.0, "back": 11.0, "share": 0.93, "reaped": Vector2.ZERO},
	"tea plantation": {"row": "tea_row", "crop": "518327", "soil": "5a4a34", "covers": 0.86, "back": 9.8, "share": 0.75, "lane": 4.0, "winding": 2.2},
	"coffee plantation": {"row": "coffee_row", "crop": "506a1f", "soil": "7c5638", "covers": 0.8, "back": 12.6, "share": 0.75, "lane": 4.6},
	"soy field": {"row": "soy", "crop": "7c9225", "soil": "6c5440", "covers": 0.92, "back": 12.0, "along": 0, "share": 0.93, "reaped": Vector2(6, 10)},
	"cotton field": {"row": "cotton", "crop": "e8e6ce", "soil": "7a614c", "covers": 0.9, "back": 10.8, "along": 0, "share": 0.93, "lane": 5.4},
	"banana plantation": {"bands": 4.6, "crop": "6f5638", "soil": "7d8a46", "covers": 0.72, "back": 9.8, "share": 0.77, "lane": 4.4},
	"cocoa plantation": {"bands": 5.6, "crop": "765a3a", "soil": "6d5434", "covers": 0.5, "back": 9.8, "share": 0.77, "lane": 4.4},
	"rubber plantation": {"bands": 7.6, "crop": "7f6846", "soil": "5f7f3a", "covers": 0.4, "back": 5.0, "share": 0.77, "lane": 4.4},
	"silk farm": {"row": "mulberry", "crop": "5f8c25", "soil": "77703f", "covers": 0.7, "back": 9.8, "share": 0.745, "lane": 5.0},
}
## By how many degrees the rows of a field may be turned off the sides of its square, and by how many metres they wind where nothing else is
## told; what stands on its edge.
const TURNED := 8.0
const WINDING := 0.7
const HEDGE: Array[String] = ["hazel", "shrub", "hazel", "shrub", "lilac_white"]
## How far apart the rows of an orchard are and the trees in them, where its first row stands and how far trees keep inside
## the fence, in metres.
const ROWS := Vector2(7.2, 6.3)
const FIRST_ROW := -7.4
const TREES_INSIDE := 2.6


## What is sown on a farm of a kind with such luck.
static func told_of(kind: String, luck: int) -> Dictionary:
	var told: Dictionary = SOWN[kind]
	if not told.has("looks"):
		return told
	# every third way to lay one out has another house, so that these come with every look of the field
	return told.merged(told.looks[luck / 3 % told.looks.size()], true)


## Sows the cell before the yard but for some of the rows nearest the viewer, which may be harvested by now.
static func sow(y: MapYard, told: Dictionary, room: PackedVector2Array) -> void:
	# numbers that follow one another as seeds begin alike
	y.rng.seed = hash([y.rng.seed, told.back])
	if told.share > 0.9:
		y.within = MapYard.OPEN_SQUARE if y.on_square() else 33.5
	var askew := 2.0 if y.on_square() else 7.0
	# straight along the houses, as the first game sowed them, or any way
	y.along = told.get("along", y.rng.randi_range(0, 1))
	if y.on_square() and not told.has("along"):
		y.turned = deg_to_rad(y.rng.randf_range(-TURNED, TURNED))
	y.row = told.get("row", "")
	var headland := Vector2.from_angle(PI / 2.0 + deg_to_rad(y.rng.randf_range(-askew, askew)))
	if y.on_square() and y.loop.is_empty() and (told.has("along") or told.row == "rice"):
		# the sides that meet the meadow wander, the one before the houses lies along their walls
		y.field = _cut(y.by_hand(room, 2.0, 4.0), headland, -float(told.back), 1.0)[0]
		_overgrown(y, 3.0 - float(told.back))
	else:
		y.field = _cut(room, headland, -float(told.back), 1.0)[0]
		if y.on_square() and y.loop.is_empty():
			y.field = y.by_hand(y.field, 2.6, 6.5)
			_overgrown(y, 3.0 - float(told.back))
		elif y.on_square():
			y.field = Geometry2D.intersect_polygons(y.by_hand(y.field, 1.2), Geometry2D.offset_polygon(y.loop, -1.5)[0])[0]
	var along := y.rows_run()
	var across := MapCrops.across(along)
	var most := -INF
	var least := INF
	for corner in y.field:
		most = maxf(most, corner.dot(across))
		least = minf(least, corner.dot(across))
	var lands := _beside_strips(y, [y.field])
	var earth := _beside_strips(y, Geometry2D.offset_polygon(y.field, MapFarms.STREWN))
	if not y.through.is_empty():
		lands = _opened(lands)
	y.winding = told.get("winding", WINDING if y.on_square() and told.share > 0.9 and not told.has("along") else 0.0)
	if told.has("lane"):
		_way_through(y, lands, earth, told)
		return
	var got_to := most
	if told.has("lifted"):
		got_to -= (most - least) * y.rng.randf_range(told.lifted.x, told.lifted.y)
	else:
		got_to -= y.rng.randf_range(told.reaped.x, told.reaped.y)
	y.stands_to = got_to
	y.ends_at = most
	for one in lands:
		y.crops.append_array(_cut(one, across, got_to, -1.0))
		y.reaped.append_array(_cut(one, across, got_to, 1.0))
	for one in earth:
		y.sown_earth.append_array(_cut(one, across, got_to, -1.0))
		if got_to < most:
			y.bare_earth.append_array(_cut(one, across, got_to, 1.0))


## A few bushes on the edge of an open field, none of them nearer to its houses than so far.
static func _overgrown(y: MapYard, from: float) -> void:
	const TRIES := 14
	var many := y.rng.randi_range(2, 5)
	for n in TRIES:
		var at := y.field[y.rng.randi_range(0, y.field.size() - 1)] * y.rng.randf_range(0.97, 1.03)
		if many > 0 and at.y > from and y.tree(y.pick(HEDGE), at, y.rng.randf_range(0.4, 0.74), 0.9):
			y.bushes.append(Vector3(at.x, at.y, 1.5))
			many -= 1


## What of some lands lies beside all that runs through the cell.
static func _beside_strips(y: MapYard, lands: Array[PackedVector2Array]) -> Array[PackedVector2Array]:
	for strip in y.through:
		var left: Array[PackedVector2Array] = []
		for one in lands:
			left.append_array(Geometry2D.clip_polygons(one, strip))
		lands = left
	return lands


## Lands without the slivers that water left of them between its bends.
static func _opened(lands: Array[PackedVector2Array]) -> Array[PackedVector2Array]:
	const THIN := 1.3
	var found: Array[PackedVector2Array] = []
	for land in lands:
		for inner in Geometry2D.offset_polygon(land, -THIN, Geometry2D.JOIN_ROUND):
			if absf(_area(inner)) > 6.0:
				found.append_array(_rounded(inner, THIN))
	return found


## Sows all but a way from the yard through to the side of the cell nearest the viewer, which carts go along.
static func _way_through(y: MapYard, lands: Array[PackedVector2Array], earth: Array[PackedVector2Array], told: Dictionary) -> void:
	var from := Vector2(y.rng.randf_range(-6.0, 5.0), -float(told.back) - 1.0)
	var to := y.gate() * 1.18 if y.gate() != Vector2.ZERO else Vector2(14, 34)
	var bend := from.lerp(to, 0.5) + (to - from).orthogonal().normalized() * y.rng.randf_range(-2.4, 2.4)
	y.way = [from, bend, to]
	for strip in Geometry2D.offset_polyline(PackedVector2Array(y.way), float(told.lane) / 2.0, Geometry2D.JOIN_ROUND):
		for one in lands:
			y.crops.append_array(Geometry2D.clip_polygons(one, strip))
		for one in earth:
			y.sown_earth.append_array(Geometry2D.clip_polygons(one, strip))
	y.tread(from, bend, 0.9, 1.7, 0.74, 0.0, true)
	y.tread(bend, to, 0.9, 1.7, 0.74, 0.0, true)


## Parts a field into paddies between low banks: most with young rice in water, some ripe and golden, a few just flooded. What is
## at work in the flooded ones stands where they lie.
static func _paddies(y: MapYard) -> void:
	var along := y.rows_run()
	var across := MapCrops.across(along)
	var by := {"rice": [] as Array[PackedVector2Array], "ripe_rice": [] as Array[PackedVector2Array], "young_rice": [] as Array[PackedVector2Array], "": [] as Array[PackedVector2Array]}
	# the banks between them, each a little askew
	var walls := func(way: Vector2, least: float, most: float) -> Array[Vector3]:
		var found: Array[Vector3] = []
		var at := -48.0 + y.rng.randf_range(0.0, 6.0)
		while at < 48.0 + most:
			var askew := way.rotated(y.rng.randf_range(-0.09, 0.09))
			found.append(Vector3(askew.x, askew.y, at))
			at += y.rng.randf_range(least, most)
		return found
	var mud: Array[PackedVector2Array] = []
	var sides: Array[Vector3] = walls.call(along, 11.0, 17.0)
	for k in sides.size() - 1:
		var ends: Array[Vector3] = walls.call(across, 8.0, 13.0)
		for n in ends.size() - 1:
			for land in y.crops + y.reaped:
				var lands: Array[PackedVector2Array] = [land]
				for wall: Array in [[sides[k], 1.0], [sides[k + 1], -1.0], [ends[n], 1.0], [ends[n + 1], -1.0]]:
					var left: Array[PackedVector2Array] = []
					for one in lands:
						left.append_array(_cut(one, Vector2(wall[0].x, wall[0].y), wall[0].z, wall[1]))
					lands = left
				for plot in lands:
					for inner in Geometry2D.offset_polygon(plot, -1.9, Geometry2D.JOIN_ROUND):
						if absf(_area(inner)) < 12.0:
							continue
						mud.append_array(_rounded(inner, 1.5))
						var luck := y.rng.randf()
						by["rice" if luck < 0.5 else "ripe_rice" if luck < 0.72 else "young_rice" if luck < 0.93 else ""].append_array(_rounded(inner, 1.25))
	# the meadow itself grows on the banks
	y.crops = mud
	y.reaped = []
	y.plots.append({"row": "", "lands": mud, "wet": false})
	y.plots.append({"row": "rice", "lands": by["rice"], "wet": true})
	y.plots.append({"row": "ripe_rice", "lands": by["ripe_rice"], "wet": false})
	y.plots.append({"row": "young_rice", "lands": by["young_rice"], "wet": true})
	y.plots.append({"row": "", "lands": by[""], "wet": true})
	var working := ["buffalo_0", "planters_0", "planters_1", "planters_0"]
	for land: PackedVector2Array in by[""] + by["young_rice"] + by["rice"]:
		if working.is_empty() or absf(_area(land)) < 60.0:
			continue
		var middle := Vector2.ZERO
		for corner in land:
			middle += corner / land.size()
		y.put(working.pop_front(), middle, _by_rows(y) + y.pick([0.0, 180.0]))


## An outline grown by so much, its corners round; Godot rounds them the finer the bigger it all is.
static func _rounded(outline: PackedVector2Array, by: float) -> Array[PackedVector2Array]:
	const FINER := 24.0
	var found: Array[PackedVector2Array] = []
	for one in Geometry2D.offset_polygon(Transform2D.IDENTITY.scaled(Vector2.ONE * FINER) * outline, by * FINER, Geometry2D.JOIN_ROUND):
		found.append(Transform2D.IDENTITY.scaled(Vector2.ONE / FINER) * one)
	return found


static func _area(of: PackedVector2Array) -> float:
	var twice := 0.0
	for k in of.size():
		twice += of[k].cross(of[(k + 1) % of.size()])
	return twice / 2.0


## Stands things between the rows of a field, looking along or across them.
static func _among(y: MapYard, names: Array[String], many: int, turns: Array) -> void:
	var along := y.rows_run()
	var across := MapCrops.across(along)
	var apart: float = MapCrops.row(y.row).apart
	var stood := 0
	for n in 60:
		if stood == many:
			return
		var u := y.rng.randf_range(-30.0, 30.0)
		var at := along * u + across * (roundf(y.rng.randf_range(-30.0, 30.0) / apart) * apart + MapCrops.winds(u, y.winding))
		if y.crops.any(func(land: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, land)) and not y.taken.any(func(one: Vector3) -> bool: return at.distance_to(Vector2(one.x, one.y)) < one.z + 4.0):
			y.taken.append(Vector3(at.x, at.y, 1.0))
			y.put(names[stood % names.size()], at, _by_rows(y) + y.pick(turns))
			stood += 1


## Trees that stand over a crop to shade it, far apart.
static func _shaded(y: MapYard, kinds: Array[String], many: int, size: Vector2) -> void:
	var stood: Array[Vector2] = []
	for n in 80:
		if stood.size() == many:
			return
		var at := Vector2(y.rng.randf_range(-28.0, 28.0), y.rng.randf_range(-3.0, 28.0))
		if y.crops.any(func(land: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(at, land)) and not stood.any(func(one: Vector2) -> bool: return at.distance_to(one) < 9.0):
			stood.append(at)
			y.plant(y.local(y.pick(kinds)), at, y.rng.randf_range(size.x, size.y))


## Stands a thing somewhere along the way through a field, turned as that runs or a little off it; where, or INF.
static func _by_the_way(y: MapYard, name_: String, feet: Array, aside: float, turned := 0.0) -> Vector2:
	for n in 30:
		var leg := y.rng.randi_range(0, 1)
		var along := (y.way[leg + 1] - y.way[leg]).normalized()
		var at := y.way[leg].lerp(y.way[leg + 1], y.rng.randf_range(0.16, 0.92)) + along.orthogonal() * y.rng.randf_range(-aside, aside)
		if absf(at.dot(y.gate().normalized())) < MapYard.GATE - 2.9 and y.reach_out(name_, at, rad_to_deg(along.angle()) + turned, feet):
			return at
	return Vector2.INF


## Where the rows end on the side of the viewer, a little past it.
static func _row_ends(y: MapYard, apart: float) -> Array[Vector2]:
	var along := y.rows_run()
	along = along if along.dot(Vector2(0.62, 0.78)) > 0.0 else -along
	var across := MapCrops.across(along)
	var found: Array[Vector2] = []
	for n in range(-20, 20):
		var middle := across * (n + 0.5) * apart
		var best := Vector2.INF
		for land in y.crops:
			for cut in Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([middle - along * 60.0, middle + along * 60.0]), land):
				for end in cut:
					if best == Vector2.INF or end.dot(along) > best.dot(along):
						best = end
		if best != Vector2.INF:
			found.append(best + along * 0.35)
	return found


## What of a land lies past a line across a way, or on this side of it.
static func _cut(land: PackedVector2Array, way: Vector2, at: float, side: float) -> Array[PackedVector2Array]:
	var line := way * at
	var on := way.orthogonal() * 90.0
	var far := way * 90.0 * side
	var found: Array[PackedVector2Array] = []
	found.append_array(Geometry2D.intersect_polygons(land, PackedVector2Array([line + on, line - on, line - on + far, line + on + far])))
	return found


## The way along the rows, to turn a thing by.
static func _by_rows(y: MapYard) -> float:
	return rad_to_deg(y.rows_run().angle())


## A track along the headland, out of the cell to one side of it.
static func _headland(y: MapYard, from: Vector2) -> void:
	var to := Vector2(35.0 if y.rng.randf() < 0.5 else -35.0, from.y + y.rng.randf_range(-3.0, 1.0))
	y.tread(from, from.lerp(to, 0.5) + Vector2(0, y.rng.randf_range(-0.8, 0.8)), 0.7, 1.9, 0.74)
	y.tread(from.lerp(to, 0.5), to, 0.7, 1.9, 0.72)


## A few trees behind a farmstead and at its ends.
static func _sheltered(y: MapYard, kinds: Array[String]) -> void:
	for place: Vector2 in [Vector2(-23.0, -17.0), Vector2(-16.0, -26.0), Vector2(0.0, -30.0), Vector2(15.0, -26.6), Vector2(22.6, -18.0), Vector2(-28.0, -11.4), Vector2(28.4, -12.0)]:
		if y.rng.randf() < 0.7:
			y.tree(y.pick(kinds), y.luck(place, 1.0), y.rng.randf_range(0.66, 0.9), 1.4)


static func _life(y: MapYard, before: Vector2, washing := true, wood := true) -> void:
	y.about("few_hens_%d" % y.rng.randi_range(0, 2), before, Vector2(9, 1.6), y.rng.randf_range(0, 360), 1.6)
	if washing:
		y.about("washing_%d" % y.rng.randi_range(0, 3), before + Vector2(0, -2), Vector2(14, 3), y.pick([0.0, 15.0, 345.0]), 1.6)
	y.about("farmer_%d" % y.pick([0, 1, 4]), before, Vector2(8, 1.4), y.rng.randf_range(0, 360), 0.5)
	if wood:
		# beside the house or behind it, where it hides nothing of the yard
		for n in 14:
			if y.reach_out("woodpile_%d" % (n % 2), before + Vector2(y.rng.randf_range(-15.0, 15.0), y.rng.randf_range(-12.5, -6.5)), 0.0, [Vector3(0, -1.2, 1.3), Vector3(0, 1.2, 1.3)]):
				break


static func beet(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-4, 0, 3.2), Vector3(0, 0, 3.6), Vector3(4, 0, 3.2)]
	const WORKS: Array[Vector3] = [Vector3(-4.8, 0, 2.2), Vector3(-1.6, 0, 4.0), Vector3(2, 0, 4.0)]
	var swapped := y.nth % 2 == 1 and y.through.is_empty()
	y.look = y.nth / 2
	var home := y.house("beet_house", y.luck(Vector2(9.0, -19.6) if swapped else Vector2(-8.6, -19.6), 0.5), HOME)
	var works := y.house("sugar_house", y.luck(Vector2(-6.4, -19.4) if swapped else Vector2(7.6, -19.4), 0.5), WORKS)
	var yard := works + Vector2(0, 5.6)
	y.tread(yard + Vector2(-4, 0), yard + Vector2(5, 0.4), 1.4, 3.0, 0.9)
	y.tread(home + Vector2(0, 4.4), yard, 0.7, 2.2, 0.76)
	_headland(y, yard)
	y.reach_out("beet_cart_0", yard + Vector2(y.rng.randf_range(-1.6, 1.0), 1.0), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	y.about("beet_heap_%d" % y.rng.randi_range(0, 1), yard + Vector2(-6, 0.2), Vector2(2, 0.8), y.pick([0.0, 15.0]), 1.7)
	_life(y, home + Vector2(0, 5.4))
	_sheltered(y, ["lime_tall", "birch", "chestnut", "pear"])
	for k in 3:
		y.reap("beet_heap_%d" % (k % 2), y.pick([0.0, 30.0, 330.0]), 1.8)
	for k in 2:
		y.reap("beet_pullers_%d" % k, _by_rows(y), 1.9)
	for k in 24:
		y.reap("beets_down_%d" % (k % 2), _by_rows(y), 1.3, 12)


static func cane(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-3.4, -1.6, 4.6), Vector3(3.4, -1.6, 4.6)]
	var home := y.house("cane_house", y.luck(Vector2(-8.6, -17.6), 0.5), HOME)
	var mill := y.house("cane_mill", y.luck(Vector2(10.4, -20.0), 0.6), [Vector3(0, 0, 3.6)])
	var yard := mill + Vector2(-0.6, 6.4)
	y.tread(yard + Vector2(-3, 0), yard + Vector2(5, 0.4), 1.6, 3.0, 0.9)
	y.tread(home + Vector2(0, 7.6), yard, 0.7, 2.2, 0.76)
	_headland(y, yard)
	for n in 12:
		if y.reach_out("ox_cart_0", yard + Vector2(y.rng.randf_range(-3.4, 1.0), y.rng.randf_range(0.6, 1.8)), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.8, 0, 1.5), Vector3(1.6, 0, 1.3), Vector3(4.0, 0, 1.6)]):
			break
	y.about("cane_stack_0", yard + Vector2(5.6, -1.0), Vector2(2.0, 1.4), y.pick([0.0, 15.0, 90.0]), 1.8)
	_life(y, home + Vector2(0, 8.0))
	_sheltered(y, ["lime_tall", "oak", "maple", "willow"])
	for k in 2:
		y.reap("cane_cutters_0" if k == 0 else "ox_cart_0", _by_rows(y), 2.4 if k == 0 else 3.4)
	for k in 9:
		y.reap("cane_stack_%d" % (k % 2), _by_rows(y) + y.pick([0.0, 15.0, 90.0]), 1.9, 14)


static func wine(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-3.4, 0, 3.4), Vector3(0.6, 0, 3.4), Vector3(4.2, 2.0, 2.4)]
	const PRESS: Array[Vector3] = [Vector3(-2.4, 0, 3.4), Vector3(2.4, 0, 3.4), Vector3(6.0, 0.4, 1.6)]
	var swapped := y.rng.randf() < 0.4
	var home := y.house("wine_house", y.luck(Vector2(7.4, -20.2) if swapped else Vector2(-9.0, -20.2), 0.4), HOME)
	var press := y.house("press_house", y.luck(Vector2(-7.6, -20.0) if swapped else Vector2(5.4, -20.0), 0.4), PRESS)
	var yard := press + Vector2(0, 5.8)
	y.tread(yard + Vector2(-4, 0), yard + Vector2(4.6, 0.2), 1.4, 3.0, 0.88)
	y.tread(home + Vector2(-0.8, 4.4), yard, 0.8, 2.2, 0.78)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	y.about("treading_0", yard + Vector2(-1.0, 0.8), Vector2(4.4, 0.8), y.pick([0.0, 30.0, 330.0]), 2.0)
	_life(y, home + Vector2(0, 5.6))
	_sheltered(y, ["poplar", "poplar", "cherry", "lime_tall"])
	_by_the_way(y, "grape_cart_0", [Vector3(-0.6, 0, 1.2), Vector3(1.6, 0, 1.1), Vector3(3.6, 0, 1.2)], 0.3)
	for k in 4:
		_by_the_way(y, "grape_pickers_%d" % (k % 2), [Vector3(-0.6, 0, 1.0), Vector3(1.0, 0, 1.0)], 1.5, y.pick([0.0, 90.0, 180.0, 270.0]))
	for at in _row_ends(y, 2.3):
		if y.off_strips(at, 0.4):
			y.put("vine_rose_%d" % (0 if y.rng.randf() < 0.7 else 1), at, y.rng.randf_range(0, 360))


static func silk(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-4.6, 0, 4.6), Vector3(0, 0, 4.8), Vector3(4.6, 0, 4.6)]
	const SHED: Array[Vector3] = [Vector3(-2.4, 0, 2.8), Vector3(2.4, 0, 2.8)]
	var swapped := y.rng.randf() < 0.4
	var home := y.house("silk_house", y.luck(Vector2(8.0, -20.6) if swapped else Vector2(-7.4, -20.6), 0.4), HOME)
	var shed := y.house("silk_shed", y.luck(Vector2(-8.0, -20.4) if swapped else Vector2(8.6, -20.4), 0.4), SHED)
	var yard := shed + Vector2(0, 5.4)
	y.tread(home + Vector2(-4, 7.0), home + Vector2(5, 7.0), 1.0, 2.6, 0.84)
	y.tread(home + Vector2(0, 7.0), yard, 1.0, 2.6, 0.84)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	_headland(y, yard + Vector2(0, 0.6))
	y.about("cocoons_%d" % y.rng.randi_range(0, 1), yard + Vector2(0, 0.4), Vector2(4, 1.0), y.pick([0.0, 0.0, 15.0, 345.0]), 2.5)
	y.about("skeins_0", home + Vector2(0, 8.0), Vector2(7, 1.4), y.pick([0.0, 0.0, 15.0, 345.0]), 2.3, 30)
	y.about("reeling_0", home + Vector2(0, 7.0), Vector2(7, 1.0), y.pick([0.0, 30.0, 330.0]), 1.3)
	_life(y, home + Vector2(0, 7.6))
	_sheltered(y, ["cherry", "willow", "maple", "cherry"])
	for k in 3:
		_by_the_way(y, "leaf_pickers_0", [Vector3(0.3, 0, 1.3)], 1.9, y.pick([0.0, 90.0, 180.0, 270.0]))
	_by_the_way(y, "cocoons_%d" % y.rng.randi_range(0, 1), [Vector3(-1.4, 0, 1.4), Vector3(1.4, 0, 1.4)], 0.2)


static func rice(y: MapYard) -> void:
	_paddies(y)
	var home := y.house("rice_house", y.luck(Vector2(-9.4, -21.0), 0.5), [Vector3(-3.6, 0, 3.0), Vector3(0, 0.4, 3.4), Vector3(3.6, 0, 3.0)] as Array[Vector3])
	for at: Vector2 in [Vector2(2.6, -20.6), Vector2(10.4, -20.0), Vector2(17.8, -17.4)]:
		if y.rng.randf() < 0.85:
			y.house("rice_barn", y.luck(at, 0.5), [Vector3(-1.2, 0, 1.9), Vector3(1.2, 0, 1.9)] as Array[Vector3])
	var yard := home + Vector2(8.0, 6.6)
	y.tread(yard + Vector2(-8, 0), yard + Vector2(10, 0.6), 1.4, 3.2, 0.88)
	_headland(y, yard + Vector2(0, 1.0))
	y.about("rice_racks_0", yard + Vector2(3, 0.4), Vector2(8, 1.2), y.pick([0.0, 0.0, 15.0, 345.0]), 2.3)
	y.about("rice_racks_0", yard + Vector2(-6, 0.8), Vector2(6, 1.2), y.pick([0.0, 0.0, 15.0, 345.0]), 2.3)
	_life(y, yard, true, false)
	_sheltered(y, ["willow", "oak", "maple", "hazel"])


static func tea(y: MapYard) -> void:
	var works := y.house("tea_factory", y.luck(Vector2(-3.0, -20.4), 0.6), [Vector3(-6.6, 0, 3.8), Vector3(-1.0, 0, 4.0), Vector3(4.6, 0, 3.8)] as Array[Vector3])
	var yard := works + Vector2(1, 6.0)
	y.tread(yard + Vector2(-7, 0), yard + Vector2(8, 0.4), 1.4, 3.2, 0.88)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	y.about("tea_scales_0", yard + Vector2(6, 0.6), Vector2(4, 1.0), y.pick([0.0, 30.0, 330.0]), 2.0)
	y.about("farm_cart_%d" % y.rng.randi_range(0, 2), yard + Vector2(-6, 0.4), Vector2(4, 0.6), y.pick([0.0, 180.0]), 2.3)
	_life(y, yard, false, false)
	_sheltered(y, ["birch", "lime_tall", "birch", "maple"])
	_among(y, ["tea_pickers_0", "tea_pickers_1"], 8, [0.0, 0.0, 180.0])
	_shaded(y, ["birch", "birch", "lime_tall"], 6, Vector2(0.62, 0.86))


static func coffee(y: MapYard) -> void:
	const PATIO: Array[Vector3] = [Vector3(-3.0, 0, 3.4), Vector3(0, 0, 3.4), Vector3(3.0, 0, 3.4)]
	var home := y.house("coffee_house", y.luck(Vector2(-7.0, -21.2), 0.4), [Vector3(-5.4, 0, 3.6), Vector3(-1.4, 0, 3.8), Vector3(2.8, 0, 3.6)] as Array[Vector3])
	for n in 20:
		if y.reach_out("coffee_patio_0", Vector2(y.rng.randf_range(8.6, 11.4), y.rng.randf_range(-18.4, -16.2)), 0.0, PATIO):
			break
	var yard := home + Vector2(1.5, 7.2)
	y.tread(yard + Vector2(-6, 0), yard + Vector2(14, 0.6), 1.0, 2.6, 0.84)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.8)
	y.about("coffee_sacks_0", yard + Vector2(-2, -0.2), Vector2(4, 0.5), 0.0, 1.6)
	_life(y, yard, true, false)
	_sheltered(y, ["oak", "maple", "lime_tall", "cherry"])
	_among(y, ["coffee_pickers_0", "coffee_pickers_1"], 7, [0.0, 0.0, 180.0])
	_by_the_way(y, "farm_cart_%d" % y.rng.randi_range(0, 2), [Vector3(-1.4, 0, 1.2), Vector3(1.0, 0, 1.2)], 0.2)
	_shaded(y, ["oak", "maple", "chestnut"], 5, Vector2(0.5, 0.7))


static func soy(y: MapYard) -> void:
	var home := y.house("soy_house", y.luck(Vector2(-8.0, -20.6), 0.5), [Vector3(-4, 0, 3.2), Vector3(0, 0, 3.2), Vector3(3.4, 0, 3.0)] as Array[Vector3])
	var bins := y.house("soy_bins", y.luck(Vector2(5.6, -20.0), 0.5), [Vector3(-3.6, 0.3, 2.0), Vector3(0, 0, 2.2), Vector3(3.7, 0.4, 2.0)] as Array[Vector3])
	var yard := bins + Vector2(-1, 5.4)
	y.tread(home + Vector2(0, 4.6), yard, 1.0, 2.8, 0.84)
	y.tread(yard, yard + Vector2(6, 0.4), 1.2, 2.8, 0.86)
	_headland(y, yard)
	y.about("soy_threshing_0", yard + Vector2(7.6, -0.6), Vector2(3.4, 1.6), y.pick([0.0, 30.0, 330.0]), 3.1, 30)
	y.about("farm_cart_%d" % y.rng.randi_range(0, 2), yard + Vector2(-2, 0.4), Vector2(3, 0.6), y.pick([0.0, 180.0]), 2.3)
	_life(y, home + Vector2(0, 5.0))
	_sheltered(y, ["willow", "poplar", "poplar", "birch"])
	for k in 16:
		y.reap("soy_stooks_%d" % (k % 2), _by_rows(y), 2.0, 12)


static func cotton(y: MapYard) -> void:
	var home := y.house("cotton_house", y.luck(Vector2(-11.0, -19.8), 0.5), [Vector3(-2.2, 0.8, 3.4), Vector3(1.6, 0.8, 3.4)] as Array[Vector3])
	var gin := y.house("cotton_gin", y.luck(Vector2(5.0, -20.2), 0.5), [Vector3(-2.4, 0.8, 3.8), Vector3(2.0, 0.8, 3.8), Vector3(6.6, 0, 1.6)] as Array[Vector3])
	var yard := gin + Vector2(0, 7.4)
	y.tread(yard + Vector2(-4, 0), yard + Vector2(9, 0.2), 1.4, 3.0, 0.9)
	y.tread(gin + Vector2(8.0, 1.0), yard + Vector2(8, 0), 1.2, 2.2, 0.86)
	y.tread(home + Vector2(0, 6.0), yard, 0.7, 2.2, 0.76)
	y.tread(yard, y.way[0], 0.9, 2.0, 0.84)
	_headland(y, yard)
	y.reach_out("cotton_wagon_0", gin + Vector2(8.4, 1.4), 90.0, [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	y.about("cotton_heap_0", yard + Vector2(-3, 0.4), Vector2(3, 0.6), y.pick([0.0, 15.0]), 2.0)
	_life(y, home + Vector2(0, 7.0), true, false)
	_sheltered(y, ["oak", "maple", "oak", "lime_tall"])
	_by_the_way(y, "cotton_wagon_0", [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)], 0.3)
	for k in 4:
		_by_the_way(y, "cotton_heap_%d" % (k % 2), [Vector3(0, 0, 1.9)], 0.9, y.pick([0.0, 90.0]))
	_among(y, ["cotton_pickers_0", "cotton_pickers_1"], 7, [0.0, 0.0, 180.0])


## Potatoes: a store under reed, a whitewashed cottage with its cellar or a boarded barn, clamps put up beside it, and the plough in the
## field.
static func potatoes(y: MapYard) -> void:
	const STORE: Array[Vector3] = [Vector3(0, -4.4, 3.8), Vector3(0, 0, 3.8), Vector3(0, 4.2, 3.8), Vector3(-0.5, 9.2, 2.0)]
	const COTTAGE: Array[Vector3] = [Vector3(-3.6, 0, 3.0), Vector3(0, 0, 3.0), Vector3(3.2, 0, 3.0)]
	const CELLAR: Array[Vector3] = [Vector3(0, -2.6, 3.0), Vector3(0.8, 0.8, 2.0)]
	const BARN: Array[Vector3] = [Vector3(-4, 0.4, 4.0), Vector3(0, 0.4, 4.2), Vector3(4, 0.4, 4.0)]
	const CLAMP: Array[Vector3] = [Vector3(-3.2, 0, 1.8), Vector3(0, 0, 1.8), Vector3(3.2, 0, 1.8)]
	var side := -1.0 if y.rng.randf() < 0.5 else 1.0
	var door: Vector2
	match y.nth % 3:
		0:
			var home := y.house("potato_store", y.luck(Vector2(-10.0 * side, -18.4), 0.6), STORE)
			door = home + Vector2(2.4, 8.8)
		1:
			var home := y.house("potato_cottage", y.luck(Vector2(-9.4 * side, -20.4), 0.6), COTTAGE)
			y.house("potato_cellar", y.luck(Vector2(home.x + 10.2 * side, -18.6), 0.5), CELLAR)
			door = home + Vector2(1.0 * side, 4.4)
		2:
			var home := y.house("potato_barn", y.luck(Vector2(-8.2 * side, -19.8), 0.6), BARN)
			door = home + Vector2(0, 5.6)
	# clamps one behind the other, or in a line, beside the house
	var clamps: Array[Vector2] = [Vector2(8.2 * side, -16.0), Vector2(8.6 * side, -20.4), Vector2(16.6 * side, -17.0), Vector2(-20.4 * side, -15.8)]
	if y.nth % 3 == 1:
		clamps = [Vector2(11.4 * side, -16.0), Vector2(12.4 * side, -20.4), Vector2(-20.4 * side, -15.8)]
	var many := y.rng.randi_range(1, 3)
	for k in clamps.size():
		if many == 0:
			break
		var at := y.luck(clamps[k], 0.5)
		if CLAMP.all(func(one: Vector3) -> bool: return y.clear(at + Vector2(one.x, one.y), one.z)):
			y.house("potato_clamp_open" if many == 1 or y.rng.randf() < 0.3 else "potato_clamp", at, CLAMP, deg_to_rad(y.rng.randf_range(-7.0, 7.0)))
			y.tread(at + Vector2(-4, 1.6), at + Vector2(4, 1.6), 1.0, 2.0, 0.72)
			many -= 1
	var yard := Vector2(door.x + 4.0 * side, clampf(door.y, -13.6, -11.6))
	y.tread(door + Vector2(-2.6, 0), door + Vector2(2.6, 0), 1.4, 2.8, 0.88)
	y.tread(door, yard, 1.2, 2.6, 0.86)
	_headland(y, yard)
	y.reach_out("potato_cart_0", yard + Vector2(y.rng.randf_range(-2.0, 2.0), 0.4), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	y.about("potato_riddle_0", yard, Vector2(9, 1.6), y.pick([0.0, 0.0, 30.0, 330.0]), 1.9, 24)
	y.about("potato_sacks_1", door, Vector2(5, 1.4), y.pick([0.0, 15.0, 345.0]), 1.5)
	_life(y, door + Vector2(0, 0.6), y.nth % 3 == 1, y.nth % 3 == 1)
	_sheltered(y, ["birch", "lime_tall", "maple", "pear", "birch"])
	_lifted(y)


## What goes on where potatoes are lifted: the plough goes along what still stands, those who gather follow it, and haulm burns.
static func _lifted(y: MapYard) -> void:
	if y.reaped.is_empty():
		return
	var along := y.rows_run()
	var across := MapCrops.across(along)
	for n in 24:
		var at := along * y.rng.randf_range(-22.0, 22.0) + across * (y.stands_to + 1.0)
		var turn: float = _by_rows(y) + y.pick([0.0, 180.0])
		var ahead := Vector2.from_angle(deg_to_rad(turn))
		if [at + ahead * 4.0, at - ahead * 6.0].all(func(end: Vector2) -> bool: return y.reaped.any(func(land: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(end, land))):
			if y.reach_out("potato_lifting_0", at, turn, [Vector3(-4.6, 0, 0.9), Vector3(-2.0, 0, 0.9), Vector3(0.4, 0, 0.9), Vector3(2.8, 0, 1.1)]):
				break
	# a clamp at the end of the rows nearest the viewer, straw beside it
	const CLAMP: Array[Vector3] = [Vector3(-3.2, 0, 1.8), Vector3(0, 0, 1.8), Vector3(3.2, 0, 1.8)]
	for n in 30:
		var at := along * y.rng.randf_range(-24.0, 24.0) + across * (y.ends_at - y.rng.randf_range(3.4, 5.2))
		if CLAMP.all(func(one: Vector3) -> bool: return y.on_reaped(at + along * one.x, one.z)):
			y.house("potato_clamp" if y.rng.randf() < 0.5 else "potato_clamp_open", at, CLAMP.map(func(one: Vector3) -> Vector3: return Vector3((along * one.x).x, (along * one.x).y, one.z)), -along.angle())
			break
	y.reap("potato_cart_0", _by_rows(y) + y.pick([0.0, 180.0]), 3.0, 40)
	for k in 5:
		y.reap("potato_pickers_%d" % (k % 2), _by_rows(y), 2.0)
	if y.rng.randf() < 0.45:
		y.reap("haulm_fire_0", y.rng.randf_range(0, 360), 2.0)
	for k in 12:
		y.reap("potato_sacks_0", _by_rows(y) + y.pick([0.0, 90.0]), 1.0, 16)
	for k in 16:
		y.reap("potatoes_down_%d" % (k % 2), _by_rows(y), 1.15, 12)


## Maize: a yellow house with its red crib and wind pump, or a long white one with the cobs under its eave, a crib gold with them and a well
## with a sweep.
static func maize(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-2.6, 0.4, 4.0), Vector3(2.6, 0.4, 4.0)]
	const LONG: Array[Vector3] = [Vector3(-4.8, 0.4, 3.7), Vector3(-0.6, 0.4, 3.7), Vector3(3.4, 0.4, 3.7)]
	const CRIB: Array[Vector3] = [Vector3(-2.8, 0.2, 1.8), Vector3(0, 0.2, 1.8), Vector3(2.8, 0.2, 1.8)]
	const WELL: Array[Vector3] = [Vector3(0, 0, 1.3), Vector3(2.8, 0, 1.3), Vector3(-3.4, -0.5, 0.9)]
	# where a river runs through, it kept off the house on the left (MapYards.FEET)
	var side := 1.0 if y.nth % 4 < 2 or not y.through.is_empty() else -1.0
	y.look = y.nth / 4
	var home: Vector2
	var crib: Vector2
	if y.nth % 2 == 0:
		home = y.house("maize_house", y.luck(Vector2(-8.4 * side, -19.6), 0.6), HOME)
		crib = y.house("corn_crib", y.luck(Vector2(4.4 * side, -17.6 - (1.0 if side < 0.0 else 0.0)), 0.6), [Vector3(-1.8, 0, 2.0), Vector3(1.8, 0, 2.0)] as Array[Vector3])
		y.house("wind_pump", y.luck(Vector2(13.6 * side, -17.8) if y.rng.randf() < 0.6 else Vector2(-19.4 * side, -15.4), 0.6), [Vector3(0, 0, 1.7), Vector3(2.5, 0.6, 1.4)] as Array[Vector3])
	else:
		home = y.house("pannon_house", y.luck(Vector2(-7.6 * side, -19.4), 0.5), LONG)
		crib = y.house("cob_crib", y.luck(Vector2(8.6 * side, -18.8), 0.5), CRIB)
		y.house("well_sweep", y.luck(Vector2(18.6 * side + 1.0, -14.6) if y.rng.randf() < 0.6 else Vector2(-20.4 * side, -13.4), 0.5), WELL)
	var yard := crib + Vector2(-2.0 * side, 4.4)
	y.tread(home + Vector2(0, 5.2), yard, 1.0, 2.8, 0.86)
	y.tread(yard, yard + Vector2(5, 0.4), 1.2, 2.8, 0.84)
	_headland(y, yard)
	y.reach_out("maize_cart_0", yard + Vector2(y.rng.randf_range(0.0, 2.6), 0.6), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)])
	_life(y, home + Vector2(0, 6.4))
	_sheltered(y, ["maple", "oak", "lime_tall", "poplar"])
	y.reap("huskers_0", y.pick([0.0, 30.0, 330.0]), 2.4)
	for k in 16:
		y.reap("maize_shock_%d" % (k % 2), y.rng.randf_range(0, 360), 1.9, 10)
	for k in 5:
		y.reap("pumpkins_%d" % (k % 2), y.rng.randf_range(0, 360), 1.4, 12)


static func flax(y: MapYard) -> void:
	const HOME: Array[Vector3] = [Vector3(-3.8, 0, 3.2), Vector3(0, 0, 3.4), Vector3(3.8, 0, 3.2)]
	const BARN: Array[Vector3] = [Vector3(-3, 0, 3.4), Vector3(0, 0, 3.4), Vector3(3, 0, 3.4)]
	var swapped := y.nth % 2 == 1 and y.through.is_empty()
	y.look = y.nth / 2
	# the field begins right before the houses, the linen lies between
	var close := not y.painted.is_empty()
	var back := -21.8 if close else -20.4
	var home := y.house("flax_house", y.luck(Vector2(8.6 if swapped else -9.0, back), 0.3), HOME)
	var barn := y.house("flax_barn", y.luck(Vector2(-6.6 if swapped else 6.0, back), 0.3), BARN)
	var yard := barn + Vector2(0, 5.0)
	y.tread(yard + Vector2(-4, 0), yard + Vector2(4, 0.2), 1.2, 2.8, 0.88)
	y.tread(home + Vector2(-0.6, 3.6), yard, 0.6, 2.0, 0.74)
	if not close:
		_headland(y, yard + Vector2(0, 2.0))
	var bleached := false
	for n in 30:
		if not bleached:
			bleached = y.reach_out("linen_0", home + Vector2(y.rng.randf_range(-11, 7), y.rng.randf_range(5.3, 5.9) if close else y.rng.randf_range(6.6, 8.6)), y.pick([0.0, 0.0, 15.0, 345.0]), [Vector3(-2.6, 0, 2.6), Vector3(0, 0, 2.6), Vector3(2.6, 0, 2.6)])
	y.about("flax_brake_0", yard + Vector2(-2, 0.4), Vector2(3, 0.6), y.pick([0.0, 15.0, 345.0]), 1.5)
	for n in 12:
		if y.reach_out("flax_cart_0", yard + Vector2(y.rng.randf_range(0, 7), y.rng.randf_range(0.4, 2.2)), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)]):
			break
	_life(y, home + Vector2(0, 4.6))
	_sheltered(y, ["birch", "lime_tall", "willow", "birch"])
	y.reap("flax_pullers_0", _by_rows(y), 2.2)
	for k in 16:
		y.reap("flax_gaits_%d" % (k % 2), _by_rows(y), 1.9, 12)


static func hops(y: MapYard) -> void:
	# where a river runs through, it kept off the kilns on the left (MapYards.FEET)
	var side := 1.0 if y.nth % 2 == 0 or not y.through.is_empty() else -1.0
	y.look = y.nth / 2
	var oast := y.house("oast", y.luck(Vector2(-3.2 - 4.2 * side, -20.8), 0.5), [Vector3(-3, 0, 3.6), Vector3(1.4, 0, 3.8), Vector3(6.8, 0, 3.0), Vector3(10.8, 0, 3.0)])
	var yard := oast + Vector2(1, 5.4)
	y.tread(yard + Vector2(-5, 0), yard + Vector2(10, 0.4), 1.4, 3.0, 0.9)
	var tent := y.rng.randi_range(0, 3)
	for at: Vector2 in [Vector2(12.0 * side, -19.6), Vector2(17.4 * side, -16.2), Vector2(22.0 * side, -11.6)]:
		if y.stand("tent_%d" % (tent % 4), y.luck(at, 0.4), y.pick([0.0, 15.0, 345.0]), 2.5):
			tent += y.pick([1, 2, 3])
	var fire := y.about("fireside_0", Vector2(14.0 * side, -12.4), Vector2(2.4, 1.2), y.rng.randf_range(0, 360), 1.8)
	if fire != Vector2.INF:
		y.tread(fire, fire, 1.6, 2.4, 0.86)
		y.tread(fire, yard + Vector2(8, 0), 0.6, 2.0, 0.7)
	for n in 12:
		if y.reach_out("hop_cart_0", yard + Vector2(y.rng.randf_range(-4, 4), y.rng.randf_range(0.2, 1.6)), y.pick([0.0, 180.0, 345.0]), [Vector3(-0.6, 0, 1.3), Vector3(1.6, 0, 1.2), Vector3(3.6, 0, 1.3)]):
			break
	y.about("hop_poles_0", Vector2(-19.0 * side, -13.4), Vector2(2.4, 2.0), y.rng.randf_range(0, 360), 1.6)
	_life(y, yard)
	_sheltered(y, ["oak", "chestnut", "lime_tall", "pear"])
	y.tread(y.gate() * 0.86, y.gate() * 1.16, 0.7, 1.9, 0.72)
	for k in 3:
		y.reap("hop_pickers_%d" % k, y.pick([_by_rows(y), 0.0, 15.0]), 2.3)
	for k in 4:
		y.reap("hop_bines_0", y.rng.randf_range(0, 360), 1.8)
	for k in 2:
		y.reap("hop_poles_0", y.rng.randf_range(0, 360), 1.6)
	y.reap("hop_cart_0", y.pick([0.0, 180.0, 330.0]), 3.0)


## An orchard: one of three farmsteads, along the side of the cell to the left or along the one at the back, the house first or what the
## fruit is kept in; and the trees in rows before it, some of another sort, with the harvest in hand.
static func orchard(y: MapYard) -> void:
	const GABLE: Array[Vector3] = [Vector3(0, -2.4, 3.6), Vector3(0, 2.4, 3.6), Vector3(4.3, 0, 2.4)]
	const HOUSE: Array[Vector3] = [Vector3(-2.4, 0, 3.6), Vector3(2.4, 0, 3.6), Vector3(0, 4.3, 2.4)]
	const HALL: Array[Vector3] = [Vector3(0, -2.4, 4.9), Vector3(0, 2.8, 4.9), Vector3(0, 7.6, 1.8)]
	const LONG: Array[Vector3] = [Vector3(-4.8, 0.6, 3.6), Vector3(-0.8, 0, 3.4), Vector3(3.2, 0.4, 3.4), Vector3(1.4, 4.8, 1.8), Vector3(-5.5, 3.8, 1.5)]
	const STORE: Array[Vector3] = [Vector3(-3.4, 0, 3.4), Vector3(0, 0.4, 3.4), Vector3(3.4, 0, 3.4), Vector3(0.6, 4.4, 1.8)]
	const PRESS: Array[Vector3] = [Vector3(-1.2, 0, 2.3), Vector3(1.6, 0, 2.2)]
	const MILL: Array[Vector3] = [Vector3(0, 0, 3.6), Vector3(1.8, 3.0, 2.0)]
	var rng := y.rng
	var sort := y.nth % 3
	# along the back, or along the side to the left; a spot is told by how far it lies from there and how far along
	# where a river runs through, it kept off the side to the left (MapYards.FEET)
	var back := y.nth / 3 % 2 == 1 and y.through.is_empty()
	var house_first := y.nth / 6 % 2 == 0
	# so that every farmstead comes in all its colours
	y.look = y.nth / 12
	var spots: Array[Vector2] = []
	if back:
		spots.assign([Vector2(-9.0, -19.0), Vector2(7.6, -19.6), Vector2(18.6, -15.6)] if house_first else [Vector2(8.6, -19.0), Vector2(-7.6, -19.8), Vector2(-19.4, -14.6)])
	else:
		spots.assign([Vector2(-20.6, 7.4), Vector2(-18.8, -14.6), Vector2(-22.6, 17.0)] if house_first else [Vector2(-19.4, -12.4), Vector2(-19.6, 6.0), Vector2(-22.4, 15.6)])
	var home: Vector2
	match sort:
		0:
			home = y.house("apple_house" if back else "apple_gable", y.luck(spots[0], 0.6), HOUSE if back else GABLE)
		1:
			home = y.house("altland_house", y.luck(spots[0], 0.5) + Vector2(1.0, 0.6), HALL)
		2:
			home = y.house("cider_house", y.luck(spots[0], 0.5) + (Vector2.ZERO if back else Vector2(1.2, 1.0)), LONG)
			y.put("apple_heap_%d" % rng.randi_range(0, 1), home + Vector2(1.4, 4.9), rng.randf_range(0, 360))
	var middle := Vector2(0.0, -9.6) if back else Vector2(-10.6, -4.6)
	var door := home + (Vector2(5.0, 0.6) if sort == 0 and not back else Vector2(0, 8.6) if sort == 1 else Vector2(0, 5.0))
	if sort == 2:
		# apples go round under a wheel there
		y.reach_out("apple_mill_0", y.luck(spots[1] + (Vector2(0, 1.4) if back else Vector2(1.0, 0)), 0.6), 0.0, MILL)
		y.about("cider_casks_0", spots[1] + (Vector2(-7.0, -1.0) if back else Vector2(-2.0, 7.0)), Vector2(1.6, 1.2), 0.0, 1.9)
		for k in 2:
			y.about("apple_heap_%d" % k, middle, Vector2(6.5, 3.0) if back else Vector2(3.0, 6.5), rng.randf_range(0, 360), 1.5, 24)
	else:
		var store := y.house("apple_store", y.luck(spots[1], 0.5), STORE)
		y.tread(store + Vector2(-3.0, 4.6), store + Vector2(2.6, 4.6), 1.2, 2.6, 0.9)
		y.tread(store + Vector2(0, 4.8), middle, 1.0, 2.6, 0.88)
	if sort == 0:
		y.house("apple_dovecote", spots[2], [Vector3(0, 0, 2.0)] as Array[Vector3])
	y.tread(door, middle, 0.7, 2.3, 0.78)
	y.tread(middle, middle, 2.6, 3.2, 0.86)
	if sort != 2 and rng.randf() < 0.6:
		y.house("apple_press", y.luck(spots[0].lerp(spots[1], 0.52) + (Vector2(0, -3.0) if back else Vector2(-3.6, 0)), 0.5), PRESS)
	for place: Vector2 in ([Vector2(0, -28.4), Vector2(-14.6, -24.2), Vector2(14.6, -24.4), Vector2(-24.6, -14.6), Vector2(24.6, -14.4)] if back else [Vector2(-26.6, -6.0), Vector2(-26.4, 0.6), Vector2(-17.5, 23.6), Vector2(-26.2, -13.8), Vector2(-14.0, -25.0)]):
		if rng.randf() < 0.6:
			y.tree(y.pick(["lime_tall", "pear", "chestnut", "birch"]), y.luck(place, 0.8), rng.randf_range(0.7, 0.88), 1.2)
	# a kitchen garden and the bees
	var beds := Vector2(-22.6, -8.6) if back and house_first else Vector2(22.0, -10.0) if back else Vector2(rng.randf_range(-9.6, -8.6), -21.8)
	for k in 3:
		y.stand("bed_%d" % y.pick([0, 1, 2, 3, 4, 5, 7]), beds + Vector2(0, 3.3 * k), 270.0, 1.6)
	y.about("watering_%d" % rng.randi_range(0, 3), beds + Vector2(3.4, 3.2), Vector2(0.8, 1.4), rng.randf_range(0, 360), 0.6)
	var bees := Vector2(-20.4, -19.4) if back else Vector2(-3.0, -28.4)
	for k in 2:
		y.about("skeps_%d" % rng.randi_range(0, 1), bees + Vector2(3.4 * k, -1.6 * k), Vector2(1.2, 0.8), 0.0, 1.1)
	y.about("wheelbarrow_%d" % rng.randi_range(0, 1), middle, Vector2(4.5, 4.5), 225.0, 0.9)
	y.about("farmer_%d" % y.pick([0, 1, 4]), middle, Vector2(3.0, 2.4), rng.randf_range(0, 360), 0.5)
	if rng.randf() < 0.5:
		y.about("hen_wife_%d" % rng.randi_range(0, 3), door, Vector2(2.6, 2.6), rng.randf_range(0, 360), 1.8)
		y.about("few_hens_%d" % rng.randi_range(0, 2), door, Vector2(4.4, 4.4), rng.randf_range(0, 360), 1.7)
	else:
		y.about("washing_%d" % rng.randi_range(0, 3), home + (Vector2(-9.0, 0) if back else Vector2(-1.0, 10.0) if sort == 2 else Vector2(6.0, 6.0)), Vector2(2.0, 2.0), y.pick([0.0, 90.0]), 1.6)
	if sort == 1 and y.gate() != Vector2.ZERO:
		# the carved gate stands across the way out of the yard
		var out := (y.gate() - middle).normalized()
		var over := middle + out * 7.0 + out.orthogonal() * 0.7
		if [-2.4, 0.0, 2.4].all(func(off: float) -> bool: return y.clear(over + out.orthogonal() * off, 0.5)):
			y.put("white_gate_0", over, rad_to_deg((-out.orthogonal() if out.orthogonal().x < 0.0 else out.orthogonal()).angle()))
			for off: float in [-2.4, 2.4]:
				y.taken.append(Vector3(over.x + out.orthogonal().x * off, over.y + out.orthogonal().y * off, 1.4))
	y.lane(middle)
	if back:
		# no tree stands between the viewer and the cart in the yard
		y.taken.append(Vector3(middle.x + 5.4, middle.y + 4.6, 1.4))
	_fruit_trees(y, back, middle)


## Fruit trees in rows over what is left of the cell, before a yard along its back or its side, pickers and their baskets among them.
static func _fruit_trees(y: MapYard, back: bool, middle: Vector2) -> void:
	var rng := y.rng
	var stood: Array[Vector2] = []
	var other := rng.randi_range(0, 4)
	for row in 5:
		var deep := FIRST_ROW + ROWS.x * row + (1.6 if back else 0.0)
		var sort: String = MapAnimalYards.FRUIT[3 + rng.randi_range(0, 2)] if row == other else ""
		var from := rng.randf_range(0.0, 1.0) if row % 2 == 0 else ROWS.y / 2.0
		var ends := [INF, -INF]
		for n in range(-5, 6):
			var along := from + n * ROWS.y
			var at := Vector2(along, deep) if back else Vector2(deep, along)
			if y.tree(y.pick(MapAnimalYards.FRUIT.slice(0, 3)) if sort.is_empty() else sort, at + Vector2(rng.randf_range(-0.25, 0.25), rng.randf_range(-0.25, 0.25)), rng.randf_range(0.96, 1.16), TREES_INSIDE):
				stood.append(at)
				ends = [minf(ends[0], along), maxf(ends[1], along)]
		if ends[0] < INF:
			var a := Vector2(ends[0], deep) if back else Vector2(deep, ends[0])
			var b := Vector2(ends[1], deep) if back else Vector2(deep, ends[1])
			y.tread(a, b, 0.9, 1.5, 0.36)
	# what is under and beside the trees may stand close to them
	y.taken = y.taken.filter(func(one: Vector3) -> bool: return absf(one.z - TREES_INSIDE) > 0.01)
	for at in stood:
		y.taken.append(Vector3(at.x, at.y, 0.7))
		if rng.randf() < 0.45:
			y.put("windfalls_%d" % rng.randi_range(0, 1), at + Vector2(0.4, 0.6), rng.randf_range(0, 360))
	for n in mini(8, stood.size()):
		var at: Vector2 = stood.pop_at(rng.randi_range(0, stood.size() - 1))
		var basket := "fruit_basket_%d" % rng.randi_range(0, 3)
		if n < 4:
			y.stand("ladder_%d" % rng.randi_range(0, 2), at + Vector2(1.1, 1.35), 50.0, 0.4)
			y.stand(basket, at + Vector2(0.6, 2.5), 45.0, 0.35)
		else:
			y.stand("picking_%d" % rng.randi_range(0, 1), at + Vector2(1.6, 1.2), 210.0, 0.4)
			y.stand(basket, at + Vector2(2.4, 1.9), 45.0, 0.35)
	y.put("apple_cart_0", middle + Vector2(2.2, 0.6), rad_to_deg((y.gate() - middle).angle()) + 180.0)
	if rng.randf() < 0.5:
		y.about("goose_girl_%d" % rng.randi_range(0, 1), Vector2(10, 4), Vector2(15, 18), rng.randf_range(0, 360), 1.6)
	var beasts: Array = y.pick([["few_ewes_0", "few_ewes_1"], ["few_hens_0", "few_hens_2"]])
	for k in 5:
		y.about(y.pick(beasts), Vector2(8, 0), Vector2(17, 21), rng.randf_range(0, 360), 1.3)
