class_name MapCamps
extends RefCounted
## The logging camps (MapYards), of a few sorts, each in a glade of its own with the timber coming in to it.

## Where in a wood no tree stands, for what lies in a glade of its own: circles from the middle of its cell, a few glades to
## choose from. Each is open towards the viewer, whom trees would hide it from.
const GLADES := [
	[Vector3(-2, -3, 15), Vector3(-13, -11, 10.5), Vector3(8, -12.5, 11), Vector3(-15, 6, 10), Vector3(14, 4, 12), Vector3(0, 13, 11), Vector3(12, 16, 11), Vector3(4, 23, 8), Vector3(15, 26, 7)],
	[Vector3(1, -4, 15), Vector3(-9, -14, 11), Vector3(12, -12, 11.5), Vector3(-13, 4, 11.5), Vector3(16, 3, 11), Vector3(3, 12, 12), Vector3(17, 14, 10), Vector3(-6, 17, 7), Vector3(24, 12, 7)],
	[Vector3(-1, -2, 15.5), Vector3(-14, -8, 11), Vector3(4, -15, 11), Vector3(14, -9, 10), Vector3(-10, 10, 10.5), Vector3(11, 9, 12.5), Vector3(8, 20, 9.5), Vector3(20, 18, 8), Vector3(-19, 1, 7)],
]
## Which kinds stand in one.
const CLEARINGS := {"logging camp": GLADES, "teak camp": GLADES}
## Circles over each house of a logging camp from its middle.
const CABINS := {
	"bunkhouse": [Vector3(-7.6, 0, 3.6), Vector3(-3, 0, 4.2), Vector3(3, 0, 4.2), Vector3(8.8, 1.6, 2.4)],
	"bunkhouse_2": [Vector3(-5, 0.4, 3.9), Vector3(0, 0.4, 3.9), Vector3(5, 0.4, 3.9)],
	"cookhouse": [Vector3(-2, 0, 3.8), Vector3(2.6, 0, 3.8)],
	"camp_stable": [Vector3(-5.6, 1.6, 2.6), Vector3(-1.6, 0, 3.8), Vector3(3, 0, 3.8)],
	"smithy": [Vector3(-0.6, 0.2, 3.6), Vector3(1.0, 3.2, 2.0), Vector3(4.6, 3.4, 2.1)],
	"turf_cabin": [Vector3(-1.6, 0, 3.4), Vector3(1.8, 0, 3.4)],
	"teak_house": [Vector3(-3, 0.6, 3.6), Vector3(0, 0.6, 3.8), Vector3(3, 0.6, 3.6)],
	"elephant_shed": [Vector3(-2.4, 0, 3.6), Vector3(2.4, 0, 3.6)],
}
## Logging camps by sort, some of each: their houses and where these stand, which of their doors is the kitchen's, tents, the fire,
## the landing where timber comes in, what is stacked and on which spots, and the work in hand.
const CAMPS := [
	[
		{"houses": [["bunkhouse", Vector2(-6.4, -15.6)], ["cookhouse", Vector2(11.4, -13.0)], ["camp_stable", Vector2(-17.0, -1.6)]], "kitchen": 1, "fire": Vector2(4.6, -4.4), "landing": Vector2(-4, 1),
			"stacked": ["log_deck_0", "log_deck_1", "log_deck_2"], "spots": [Vector2(-13.0, 6.6), Vector2(8.4, -1.0), Vector2(16.4, 3.6), Vector2(-5.4, 11.0)], "work": ["bucking_0", "skidding_0", "felled_0"]},
		{"houses": [["bunkhouse", Vector2(4.6, -17.4)], ["cookhouse", Vector2(-11.0, -13.2)], ["camp_stable", Vector2(-17.4, 0.4)]], "kitchen": 1, "fire": Vector2(-2.0, -7.0), "landing": Vector2(-3, 1),
			"stacked": ["log_deck_1", "log_deck_3", "log_deck_0"], "spots": [Vector2(-13.0, 8.0), Vector2(8.4, -1.0), Vector2(16.4, 3.6), Vector2(-3.0, 11.0)], "work": ["skidding_0", "bucking_0", "felled_0", "brush_0"]},
		{"houses": [["bunkhouse", Vector2(-10.4, -12.6)], ["cookhouse", Vector2(6.8, -16.4)], ["camp_stable", Vector2(14.4, -5.0)]], "kitchen": 1, "fire": Vector2(1.4, -6.6), "landing": Vector2(-4, 2),
			"stacked": ["log_deck_2", "log_deck_0", "log_deck_1"], "spots": [Vector2(-15.0, 4.0), Vector2(6.0, 4.0), Vector2(-7.4, 12.0), Vector2(17.0, 7.0)], "work": ["bucking_0", "skidding_0", "felled_0"]},
	],
	[
		{"houses": [["cookhouse", Vector2(12.6, -13.6)], ["camp_stable", Vector2(-18.0, 1.0)]], "kitchen": 0, "tents": [Vector2(-17.4, -11.6), Vector2(-11.2, -13.4), Vector2(-5.0, -15.0), Vector2(1.2, -16.4)], "fire": Vector2(-7.0, -6.4), "landing": Vector2(-2, 2),
			"stacked": ["log_deck_3", "log_deck_0"], "spots": [Vector2(8.4, -1.4), Vector2(17.0, 3.0), Vector2(-9.0, 10.4), Vector2(5.0, 14.0)], "work": ["skidding_0", "bucking_0", "felled_0", "brush_0"]},
		{"houses": [["cookhouse", Vector2(-12.4, -13.4)]], "kitchen": 0, "tents": [Vector2(-0.6, -17.0), Vector2(5.8, -16.4), Vector2(12.0, -14.8), Vector2(17.8, -11.8), Vector2(-19.6, -2.0)], "fire": Vector2(5.6, -8.0), "landing": Vector2(-3, 1),
			"stacked": ["log_deck_1", "log_deck_3"], "spots": [Vector2(-14.0, 6.4), Vector2(9.4, 1.0), Vector2(17.4, 2.4), Vector2(-3.4, 11.4)], "work": ["skidding_0", "skidding_0", "felled_0", "bucking_0"]},
		{"houses": [["camp_stable", Vector2(9.0, -15.6)]], "kitchen": 0, "tents": [Vector2(-3.6, -16.0), Vector2(-10.0, -14.0), Vector2(-15.6, -10.6), Vector2(-19.4, -4.4)], "fire": Vector2(-8.6, -5.0), "landing": Vector2(0, 2),
			"stacked": ["log_deck_0", "ties_0"], "spots": [Vector2(-14.4, 5.4), Vector2(10.4, -2.0), Vector2(17.4, 3.0), Vector2(-4.4, 11.4)], "work": ["bucking_0", "skidding_0", "felled_0", "brush_0"]},
	],
	[
		{"houses": [["bunkhouse_2", Vector2(-7.0, -14.8)], ["smithy", Vector2(9.6, -13.6)]], "kitchen": 0, "fire": Vector2(-16.6, -4.0), "landing": Vector2(-1, 2),
			"stacked": ["log_deck_0", "log_deck_1"], "spots": [Vector2(-14.0, 5.4), Vector2(16.6, 0.0), Vector2(-6.4, 11.4), Vector2(8.0, 14.4)], "work": ["felled_0", "bucking_0", "brush_0"]},
		{"houses": [["bunkhouse_2", Vector2(5.6, -16.8)], ["smithy", Vector2(-13.6, -10.6)]], "kitchen": 0, "fire": Vector2(3.0, -7.4), "landing": Vector2(0, 2),
			"stacked": ["log_deck_2", "log_deck_0"], "spots": [Vector2(-15.4, 4.0), Vector2(17.0, -2.4), Vector2(-7.4, 11.4), Vector2(9.0, 14.0)], "work": ["bucking_0", "felled_0", "brush_0"]},
	],
	[
		{"houses": [["turf_cabin", Vector2(-12.4, -12.6)], ["turf_cabin", Vector2(0.4, -16.8)], ["camp_stable", Vector2(13.6, -10.8)]], "kitchen": 1, "fire": Vector2(-5.4, -6.8), "landing": Vector2(-1, 2),
			"stacked": ["cordwood_0", "ties_0", "log_deck_3"], "spots": [Vector2(-15.4, 0.4), Vector2(8.0, -2.4), Vector2(-9.0, 9.4), Vector2(16.4, 4.4), Vector2(2.4, 13.4)], "work": ["skidding_0", "felled_0", "brush_0"]},
		{"houses": [["turf_cabin", Vector2(9.4, -14.0)], ["turf_cabin", Vector2(-3.4, -17.0)], ["camp_stable", Vector2(-15.0, -6.8)]], "kitchen": 0, "fire": Vector2(3.4, -8.0), "landing": Vector2(-1, 2),
			"stacked": ["ties_0", "log_deck_3", "cordwood_0"], "spots": [Vector2(-14.4, 5.4), Vector2(10.4, -2.4), Vector2(17.0, 3.4), Vector2(-3.4, 11.4), Vector2(9.4, 12.4)], "work": ["bucking_0", "felled_0", "brush_0"]},
	],
]
## The camps of hot lands, where elephants bring the teak in: their houses, the landing and where it is stacked.
const TEAK := [
	{"houses": [["teak_house", Vector2(-7.4, -14.6)], ["elephant_shed", Vector2(9.0, -14.0)], ["teak_house", Vector2(-16.0, -2.6)]], "fire": Vector2(0.6, -6.6), "landing": Vector2(-1, 2), "spots": [Vector2(-13.0, 7.4), Vector2(15.6, 1.0), Vector2(4.4, 12.4)]},
	{"houses": [["elephant_shed", Vector2(-10.4, -12.6)], ["teak_house", Vector2(5.4, -16.4)]], "fire": Vector2(-1.4, -6.0), "landing": Vector2(0, 2), "spots": [Vector2(-14.0, 4.4), Vector2(14.4, -3.0), Vector2(-3.0, 13.0)]},
	{"houses": [["teak_house", Vector2(-10.6, -12.8)], ["teak_house", Vector2(4.4, -17.0)], ["elephant_shed", Vector2(15.0, -5.6)]], "fire": Vector2(0.0, -8.0), "landing": Vector2(-2, 2), "spots": [Vector2(-15.0, 3.4), Vector2(-5.4, 12.4), Vector2(10.4, 9.4)]},
]
## Circles over what goes along the track out of a camp, and how far each kind of stack reaches: from its middle, and to the front.
const HAULED := {
	"big_wheels_0": [Vector3(-7.0, 0, 2.3), Vector3(-2.8, 0, 2.3), Vector3(1.4, 0, 2.3), Vector3(5.6, 0, 2.3), Vector3(9.8, 0, 2.3)],
	"log_wagon_0": [Vector3(-2.4, 0, 2.0), Vector3(0.4, 0, 2.0), Vector3(3.2, 0, 2.0), Vector3(5.4, 0, 2.0)],
}
const STACKED := {"log_deck": Vector2(4.3, 4.3), "cordwood": Vector2(3.6, 2.0), "ties": Vector2(2.7, 2.6)}


static func plan_of(kind: String, luck: int) -> Dictionary:
	if kind == "teak camp":
		return TEAK[luck % TEAK.size()]
	var sort: Array = CAMPS[luck % CAMPS.size()]
	return sort[luck / CAMPS.size() % sort.size()]


## Houses round a landing in the woods and the timber coming in to it, by sort: log cabins, tents, a camp that works by steam or
## old huts under turf.
static func camp(y: MapYard, sort: int, plan: Dictionary) -> void:
	var rng := y.rng
	var doors: Array[Vector2] = []
	for one: Array in plan.houses:
		doors.append(y.house(one[0], y.luck(one[1], 0.6), CABINS[one[0]]) + Vector2(0, 4.6))
	var tent := rng.randi_range(0, 3)
	for at: Vector2 in plan.get("tents", []):
		if y.stand("tent_%d" % (tent % 4), y.luck(at, 0.3), y.pick([0.0, 0.0, 15.0, 345.0]), 2.9):
			doors.append(at + Vector2(0, 3.6))
			tent += y.pick([1, 1, 2, 3])
	var fire := y.luck(plan.fire, 0.5)
	y.stand("fireside_0", fire, rng.randf_range(0, 360), 2.1)
	y.tread(fire, fire, 2.0, 2.6, 0.9, 0.1)
	var landing: Vector2 = plan.landing
	for door in doors:
		y.tread(door, landing, 0.8, 2.4, 0.72, 0.2)
	y.tread(landing + Vector2(-7, 0), landing + Vector2(8, 1), 3.4, 5.0, 0.86, 0.35)
	var out := y.gate()
	if out != Vector2.ZERO:
		y.tread(landing, out * 1.25, 1.3, 2.4, 0.84, 0.4)
		var along := (out - landing).normalized()
		var hauled := "big_wheels_0" if sort == 0 else "log_wagon_0"
		y.reach_out(hauled, landing + along * rng.randf_range(9.0, 12.0), rad_to_deg(along.angle()), HAULED[hauled])
	if sort == 2:
		for n in 24:
			var foot := landing + Vector2(rng.randf_range(-4, 9), rng.randf_range(-3, 9))
			if y.reach_out("spar_tree_0", foot, y.pick([0.0, 15.0, 345.0]), [Vector3(0, 0, 1.6), Vector3(2.6, 2.0, 2.6)]):
				y.tread(foot, foot, 2.0, 5.0, 0.8, 0.2)
				break
		for n in 40:
			var engine := landing + Vector2(rng.randf_range(-12, 14), rng.randf_range(-8, 14))
			var turn: float = y.pick([0.0, 15.0, 30.0, 345.0, 330.0])
			if y.reach_out("steam_donkey_0", engine, turn, [Vector3(-2.2, 0.6, 3.0), Vector3(1.4, 0.6, 2.6), Vector3(5.6, 0, 1.6), Vector3(8.4, -0.4, 1.7), Vector3(11.4, -0.8, 1.7)]):
				var pull := Vector2.from_angle(deg_to_rad(turn))
				y.tread(engine, engine, 3.0, 2.6, 0.95, 0.3)
				y.tread(engine + pull * 4.0, engine + pull * 15.0, 0.8, 1.6, 0.8, 0.6)
				break
	# what is stacked lies with its ends in the sun
	var stacked: Array = plan.stacked
	var spots: Array = plan.spots.duplicate()
	for name_: String in stacked:
		while not spots.is_empty():
			var at := y.luck(spots.pop_at(rng.randi_range(0, spots.size() - 1)), 0.8)
			var reach: Vector2 = STACKED[name_.substr(0, name_.rfind("_"))]
			if y.stand(name_, at, y.pick([0.0, 0.0, 15.0, 345.0]), reach.x):
				y.tread(at - Vector2(0, 0.45 * reach.y), at + Vector2(0, 0.6 * reach.y), 0.8 * reach.y, 2.6, 0.8, 0.2)
				break
	for one: String in plan.work:
		match one:
			"bucking_0":
				var saw := y.about(one, landing + Vector2(6, 2), Vector2(13, 9), y.pick([0.0, 30.0, 330.0, 90.0]), 3.0, 40)
				if saw != Vector2.INF:
					y.tread(saw, saw, 2.0, 2.4, 0.95, MapYard.SAWDUST)
			"skidding_0":
				var team := y.about(one, landing + Vector2(7, 5), Vector2(14, 10), y.pick([0.0, 150.0, 180.0, 210.0, 330.0]), 4.6, 40)
				if team != Vector2.INF:
					y.tread(team, landing, 1.0, 2.2, 0.74, 0.4)
			"felled_0":
				var down := y.about(one, Vector2(0, 6), Vector2(20, 16), rng.randf_range(0, 360), 4.8, 40)
				if down != Vector2.INF:
					y.tread(down, down, 3.0, 4.0, 0.5, 0.0)
			"brush_0":
				y.about(one, Vector2(0, 5), Vector2(21, 18), rng.randf_range(0, 360), 2.0, 20)
	var kitchen: Vector2 = doors[plan.kitchen]
	y.about("chopping_%d" % rng.randi_range(0, 2), kitchen + Vector2(0, 1.8), Vector2(3.4, 1.8), rng.randf_range(0, 360), 1.0)
	y.about("woodpile_%d" % rng.randi_range(0, 1), kitchen + Vector2(-1, 2.4), Vector2(5, 2), 0.0, 1.4)
	if rng.randf() < 0.5:
		y.about("washing_%d" % rng.randi_range(0, 3), doors[0] + Vector2(0, 2.0), Vector2(8, 2.4), y.pick([0.0, 15.0, 345.0]), 1.8)
	for k in 14:
		var at := y.about("fresh_stump_%d" % rng.randi_range(0, 2), Vector2(0, 2), Vector2(25, 23), rng.randf_range(0, 360), 0.9, 6)
		if at != Vector2.INF and k < 4:
			y.tread(at, at, 0.8, 1.6, 0.62, 0.6 * MapYard.SAWDUST)
	_edge(y, 26)
	# what lives in the wood looks in where nobody works
	var wild := rng.randf()
	if wild < 0.45:
		_look_in(y, "bear_0" if wild < 0.11 else "deer_%d" % rng.randi_range(0, 1))


## A camp in the jungle: huts of bamboo round a landing, elephants dragging the teak in and stacking it.
static func teak(y: MapYard, plan: Dictionary) -> void:
	const DRAGGED: Array[Vector3] = [Vector3(0.4, 0, 1.9), Vector3(-3.4, 0, 1.6), Vector3(-6.6, 0, 1.4), Vector3(-9.4, 0, 1.3)]
	var rng := y.rng
	var doors: Array[Vector2] = []
	for one: Array in plan.houses:
		doors.append(y.house(one[0], y.luck(one[1], 0.6), CABINS[one[0]]) + Vector2(0, 5.0))
	var fire := y.luck(plan.fire, 0.5)
	y.stand("fireside_0", fire, rng.randf_range(0, 360), 2.1)
	y.tread(fire, fire, 2.0, 2.6, 0.9, 0.1)
	var landing: Vector2 = plan.landing
	for door in doors:
		y.tread(door, landing, 0.9, 2.4, 0.76, 0.2)
	y.tread(landing + Vector2(-8, 0), landing + Vector2(9, 1), 3.6, 5.0, 0.88, 0.35)
	var out := y.gate()
	if out != Vector2.ZERO:
		y.tread(landing, out * 1.25, 1.5, 2.4, 0.86, 0.4)
		var along := (out - landing).normalized()
		y.reach_out("elephant_drag_0", landing + along * rng.randf_range(8.0, 11.0), rad_to_deg(along.angle()) + y.pick([0.0, 180.0]), DRAGGED)
	var spots: Array = plan.spots.duplicate()
	for k in 2:
		var at := y.luck(spots.pop_at(rng.randi_range(0, spots.size() - 1)), 0.8)
		if y.stand("teak_deck_%d" % (k % 2), at, y.pick([0.0, 0.0, 15.0, 345.0]), 4.0):
			y.tread(at - Vector2(0, 1.4), at + Vector2(0, 2.6), 3.0, 2.6, 0.82, 0.2)
	for n in 40:
		var at := landing + Vector2(rng.randf_range(-14, 14), rng.randf_range(-5, 15))
		if y.reach_out("elephant_piling_0", at, y.pick([0.0, 0.0, 345.0]), [Vector3(-0.2, 0, 2.0), Vector3(4.6, -1.6, 2.2), Vector3(4.6, 1.8, 2.2)]):
			y.tread(at, at + Vector2(4.6, 0), 2.6, 3.0, 0.9, 0.3)
			break
	for n in 40:
		var at := landing + Vector2(rng.randf_range(-13, 16), rng.randf_range(-4, 16))
		var turn: float = y.pick([0.0, 150.0, 180.0, 210.0, 330.0])
		if y.reach_out("elephant_drag_1", at, turn, DRAGGED):
			y.tread(at, landing, 1.2, 2.2, 0.78, 0.4)
			break
	y.about("elephants_0", landing + Vector2(0, 5), Vector2(15, 12), y.pick([0.0, 180.0, 210.0]), 2.6, 40)
	y.about("teak_felled_0", Vector2(0, 6), Vector2(20, 16), rng.randf_range(0, 360), 4.8, 40)
	y.about("washing_%d" % rng.randi_range(0, 3), doors[0] + Vector2(0, 2.0), Vector2(8, 2.4), y.pick([0.0, 15.0, 345.0]), 1.8)
	for k in 10:
		y.about("fresh_stump_%d" % rng.randi_range(0, 2), Vector2(0, 2), Vector2(25, 23), rng.randf_range(0, 360), 0.9, 6)
	for k in 22:
		var at := y.at_edge(1.3)
		if at == Vector2.INF:
			continue
		if rng.randf() < 0.6:
			y.stand("ferns_%d" % rng.randi_range(0, 2), at, rng.randf_range(0, 360), 1.2)
		else:
			y.tree(y.pick(["palm_2", "banana_2", "jungle_2", "banana_1"]), at, rng.randf_range(0.5, 0.95), 1.0)


## What grows where a wood opens: ferns, young spruces and stones along the edge of the glade.
static func _edge(y: MapYard, many: int) -> void:
	for k in many:
		var at := y.at_edge(1.3)
		if at == Vector2.INF:
			continue
		var luck := y.rng.randf()
		if luck < 0.56:
			y.stand("ferns_%d" % y.rng.randi_range(0, 2), at, y.rng.randf_range(0, 360), 1.2)
		elif luck < 0.82:
			for n in y.rng.randi_range(2, 4):
				y.tree(y.pick(["spruce_1", "spruce_2", "spruce_3"]), y.luck(at, 1.5), y.rng.randf_range(0.1, 0.3), 0.6)
		else:
			y.stand("boulders_%d" % y.rng.randi_range(0, 1), at, y.rng.randf_range(0, 360), 1.3)


static func _look_in(y: MapYard, beast: String) -> void:
	for n in 40:
		var at := y.at_edge(3.0)
		if at != Vector2.INF and y.stand(beast, at, y.aside(), 1.9):
			return
