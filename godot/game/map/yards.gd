class_name MapYards
extends RefCounted
## Farms that take up their whole cell, and camps in the woods, each laid out anew by its own luck: where its houses stand, what the
## animals do and where, what they wear bare, and what grows there (MapAnimalYards, MapCropYards, MapCamps). The meadow goes on through
## them. The houses are models of their own and all the rest things (godot/blender/farm_things.py), which the streets show with theirs,
## as is the fence round them.

## How many different ones there are of each kind, as long as nothing runs through them.
const LOOKS := 24
## The same of the commonest, of which hundreds stand on one map.
const LOOKS_OF := {"potato farm": 48, "maize field": 48, "sugar field": 48, "orchard": 72}
## By how many metres the rows of an open field end short of one another.
const ENDS := 2.0
## Those whose animals eat the grass down, all the way to the fence.
const GRAZED: Array[String] = ["cattle ranch", "sheep farm", "pig farm", "chicken farm"]
## The colour of their grass by that of the picture: fresh under cattle, olive and dry under sheep, between the two where hens scratch and
## pigs root.
const SWARDS := {"cattle ranch": Vector3(0.90, 1.16, 1.24), "sheep farm": Vector3(1.02, 0.88, 1.66), "chicken farm": Vector3(0.86, 0.94, 1.22), "pig farm": Vector3(0.86, 0.90, 1.16)}
## Circles over the houses of each from the middle of its cell, the x and y of the middle of each and how far it reaches, for a
## minor river to keep off.
const FEET := {
	"chicken farm": [Vector3(-11, -19.5, 6), Vector3(-3.7, -19.5, 6), Vector3(3.7, -19.5, 6), Vector3(11, -19.5, 6), Vector3(-21.5, -9.5, 4)],
	"cattle ranch": [Vector3(-13.4, -18.6, 6), Vector3(-7, -18.6, 6), Vector3(-1, -18.6, 6), Vector3(4, -18.6, 6), Vector3(10, -15.4, 6), Vector3(13.4, -14.4, 5), Vector3(-22.5, -6.5, 4)],
	"logging camp": [Vector3(-9, -15, 6), Vector3(0, -15, 6), Vector3(10, -12, 6), Vector3(-18, -3, 6)],
	"teak camp": [Vector3(-9, -14, 6), Vector3(0, -15, 6), Vector3(10, -13, 6), Vector3(-17, -3, 6)],
	"sheep farm": [Vector3(-17, -18.4, 4), Vector3(-9.4, -18.4, 6), Vector3(3, -18.6, 5), Vector3(10, -18.6, 5), Vector3(15, -18, 4)],
	"cane field": [Vector3(-12, -19, 6), Vector3(-5, -19, 6), Vector3(10.4, -20, 5)],
	"vineyard": [Vector3(-12, -20, 5), Vector3(-6, -20, 5), Vector3(3, -20, 5), Vector3(9, -20, 5)],
	"rice paddy": [Vector3(-13, -21, 4), Vector3(-7, -21, 4), Vector3(2.6, -20.6, 3), Vector3(10.4, -20, 3)],
	"tea plantation": [Vector3(-9.6, -20.4, 5), Vector3(-4, -20.4, 5), Vector3(1.6, -20.4, 5)],
	"coffee plantation": [Vector3(-12.4, -21, 5), Vector3(-6, -21, 5), Vector3(7, -17.4, 4), Vector3(13, -17.4, 4)],
	"soy field": [Vector3(-12, -20.6, 4), Vector3(-6, -20.6, 4), Vector3(2, -20, 3), Vector3(9, -20, 3)],
	"cotton field": [Vector3(-11, -19.4, 5), Vector3(2.6, -19.6, 5), Vector3(7.4, -19.6, 5)],
	"orange farm": [Vector3(-11, -20, 5), Vector3(-6, -20, 5), Vector3(-2, -20.6, 4), Vector3(6, -19.6, 4), Vector3(11, -19.6, 4)],
	"date palms": [Vector3(-11, -20.6, 5), Vector3(-6, -20.6, 5), Vector3(-3, -20.6, 4), Vector3(5.6, -21.4, 4)],
	"banana plantation": [Vector3(-10, -19.6, 5), Vector3(-5, -19.6, 5), Vector3(5, -20.4, 4), Vector3(11, -20.4, 4)],
	"cocoa plantation": [Vector3(-9.6, -21.4, 4), Vector3(-4, -21.4, 4), Vector3(1, -21.4, 4), Vector3(6.4, -21.4, 4)],
	"rubber plantation": [Vector3(-11.4, -19.4, 5), Vector3(-6, -19.4, 5), Vector3(4, -21, 4), Vector3(8.4, -21, 4)],
	"incense grove": [Vector3(0, 0, 11)],
	"silk farm": [Vector3(-12, -20.6, 5), Vector3(-5, -20.6, 6), Vector3(6, -20.4, 4), Vector3(11, -20.4, 4)],
	"sugar field": [Vector3(-13, -19.4, 4), Vector3(-6, -19.4, 5), Vector3(2, -19.4, 4), Vector3(8, -19.4, 5)],
	"potato farm": [Vector3(-10, -21, 5), Vector3(-6, -17, 5), Vector3(6, -18, 5), Vector3(11, -17, 4)],
	"maize field": [Vector3(-11, -19, 5), Vector3(-5, -19, 5), Vector3(6, -18, 4), Vector3(14, -17, 3)],
	"flax field": [Vector3(-13, -19.4, 4), Vector3(-6, -19.4, 5), Vector3(4, -19.4, 4), Vector3(10, -19.4, 4)],
	"hop garden": [Vector3(-9, -20, 5), Vector3(-3, -20, 5), Vector3(3, -20, 4), Vector3(8, -20, 4)],
	"pig farm": [Vector3(-9.2, -17.8, 5), Vector3(-4, -17.6, 5), Vector3(1.6, -17.6, 5), Vector3(6.8, -18.2, 5), Vector3(10, -19, 4)],
	"mink farm": [Vector3(-4.4, -20.8, 5), Vector3(0.4, -20.8, 5), Vector3(5.2, -20.4, 4), Vector3(-10, 5, 4), Vector3(-3, 5, 4), Vector3(4, 5, 4), Vector3(10, 5, 4)],
	"orchard": [Vector3(-20.6, 11.6, 6), Vector3(-20.6, 5, 5), Vector3(-19, -15.5, 6), Vector3(-22, 18, 4), Vector3(-22, -5, 4)],
}


## Circles that cover two sixths of a cell side by side but for a strip along their sides: how far across from their middle each lies and
## how far it reaches, in metres.
const TWO_SIXTHS: Array[Vector2] = [Vector2(0, 13.4), Vector2(-8.4, 10.4), Vector2(8.4, 10.4), Vector2(-16.0, 6.6), Vector2(16.0, 6.6)]
## The same over two of the nine places of a cell on squares, and how far across one of these is.
const TWO_PLACES: Array[Vector2] = [Vector2(0, 11.4), Vector2(-9.0, 11.4), Vector2(9.0, 11.4), Vector2(-14.6, 9.0), Vector2(14.6, 9.0)]
const PLACE := 20.857


static func lays_out(kind: String) -> bool:
	return FEET.has(kind)


## What a building of a kind is here: sugar is made of cane where it is hot, and what is felled there is teak.
static func sort_of(kind: String, hot: bool) -> String:
	return {"sugar field": "cane field", "logging camp": "teak camp"}.get(kind, kind) if hot else kind


static var _paddies := {}


## Which of its looks one in a cell has.
static func luck_of(cell: Vector2i, kind: String) -> int:
	return absi(hash([cell, kind])) % int(LOOKS_OF.get(kind, LOOKS))


## The glade of one with such luck, with room for its houses, or none if it lies in the open.
static func clearing(kind: String, luck: int) -> Array:
	if not MapCamps.CLEARINGS.has(kind):
		return []
	var open: Array = MapCamps.CLEARINGS[kind][(luck / 4 + luck / 12) % MapCamps.CLEARINGS[kind].size()].duplicate()
	var plan := MapCamps.plan_of(kind, luck)
	for one: Array in plan.houses:
		for foot: Vector3 in MapCamps.CABINS[one[0]]:
			open.append(Vector3(one[1].x + foot.x, one[1].y + foot.y, foot.z + 2.4))
	for at: Vector2 in plan.get("tents", []):
		open.append(Vector3(at.x, at.y, 5.0))
	return open


## The farm of a cell: its "houses", each a model and how it stands, its "things" by name x, y and the way each is turned,
## three each, its "trees" as `Cards.patch` takes them, all from the middle of the cell, its "ground" and what keeps the tufts
## of the meadow off ("kept"). `sides`: the ways to the sides of the cell, `wet` a bit for each with water past it; `through`: what
## runs through the cell, each the outline of a strip of the plain; `room`: the outline of what of the cell a field may take up. A
## farm that sows one has "soils", what is sown and what is harvested, and "rows" too. One that takes up no more than two sixths of its
## cell keeps to these, about their `middle`. `lies_in`: what land that is, as MapYard has it.
static func laid(kind: String, sides: PackedVector2Array, wet: int, through: Array[PackedVector2Array], luck: int, room := PackedVector2Array(), middle := Vector2.ZERO, lies_in := "") -> Dictionary:
	var yard := MapYard.new()
	yard.rng.seed = luck
	yard.look = absi(hash([kind, luck])) % 6
	yard.nth = luck
	yard.lies_in = lies_in
	yard.grazed = kind in GRAZED
	yard.sward = SWARDS.get(kind, Vector3.ONE)
	yard.through = through
	for k in sides.size():
		yard.ways.append(sides[k].normalized())
		if not wet >> k & 1:
			yard.dry.append(yard.ways[k])
	if middle != Vector2.ZERO:
		# two places of a square lie side by side one way or the other
		var beside := middle.normalized().orthogonal() if not yard.on_square() else Vector2.RIGHT if is_equal_approx(snappedf(absf(middle.x) / PLACE, 0.5), 0.5) else Vector2.DOWN
		for one in TWO_SIXTHS if not yard.on_square() else TWO_PLACES:
			var at := middle + beside * one.x
			yard.glade.append(Vector3(at.x, at.y, one.y))
	if yard.on_square() and middle == Vector2.ZERO and StreetWorks.fenced(kind):
		# stone stays stone beside a gate, which is painted whole
		var fence := StreetWorks.fence_of(kind)
		yard.fence_round(fence, "dry_wall_gate_0" if fence.begins_with("dry_wall") else StreetWorks.gate_of(kind))
	if yard.grazed:
		yard.nap = yard.loop if not yard.loop.is_empty() else yard.up_to_fence()
	if yard.on_square() and MapPainted.paints(kind):
		yard.painted = MapPainted.field(kind, luck, room, through)
		yard.field = MapPainted.outline(kind)
	elif MapCropYards.SOWN.has(kind):
		MapCropYards.sow(yard, MapCropYards.told_of(kind, luck), room)
	match kind:
		"sugar field":
			MapCropYards.beet(yard)
		"cane field":
			MapCropYards.cane(yard)
		"vineyard":
			MapCropYards.wine(yard)
		"silk farm":
			MapCropYards.silk(yard)
		"rice paddy":
			MapCropYards.rice(yard)
		"tea plantation":
			MapCropYards.tea(yard)
		"coffee plantation":
			MapCropYards.coffee(yard)
		"soy field":
			MapCropYards.soy(yard)
		"cotton field":
			MapCropYards.cotton(yard)
		"orange farm":
			MapGroveYards.oranges(yard)
		"date palms":
			MapGroveYards.dates(yard)
		"banana plantation":
			MapGroveYards.bananas(yard)
		"cocoa plantation":
			MapGroveYards.cocoa(yard)
		"rubber plantation":
			MapGroveYards.rubber(yard)
		"incense grove":
			MapGroveYards.incense(yard)
		"maize field":
			MapCropYards.maize(yard)
		"potato farm":
			MapCropYards.potatoes(yard)
		"flax field":
			MapCropYards.flax(yard)
		"hop garden":
			MapCropYards.hops(yard)
		"chicken farm":
			MapAnimalYards.poultry(yard)
		"cattle ranch":
			MapAnimalYards.cattle(yard)
		"orchard":
			MapCropYards.orchard(yard)
		"sheep farm":
			MapAnimalYards.sheep(yard)
		"pig farm":
			MapAnimalYards.pigs(yard)
		"mink farm":
			MapAnimalYards.minks(yard)
		"logging camp":
			yard.glade = clearing(kind, luck)
			MapCamps.camp(yard, luck % MapCamps.CAMPS.size(), MapCamps.plan_of(kind, luck))
		"teak camp":
			yard.glade = clearing(kind, luck)
			MapCamps.teak(yard, MapCamps.plan_of(kind, luck))
	var wooded := kind in ["logging camp", "teak camp"]
	if yard.on_square() and middle == Vector2.ZERO and not wooded:
		yard.fill_corners()
	var ground := yard.ground(0.42 if kind == "chicken farm" else 0.2, wooded)
	var made := {"houses": yard.houses, "things": yard.things, "trees": yard.trees, "ground": ground, "kept": yard.kept()}
	if not yard.painted.is_empty():
		made.soils = [yard.painted.mesh] if yard.painted.mesh != null else []
	elif MapCropYards.SOWN.has(kind):
		var told := MapCropYards.told_of(kind, luck)
		var grown := {"row": {}, "apart": told.bands} if told.has("bands") else MapCrops.row(told.row)
		var bare := told.duplicate()
		bare.covers = 0.0
		made.soils = []
		if yard.plots.is_empty():
			var standing := told.duplicate()
			standing.erase("dug")
			made.soils.append(MapFarms.soil(standing, grown, yard.rows_run(), yard.field, yard.sown_earth, yard.winding))
		if not yard.bare_earth.is_empty():
			made.soils.append(MapFarms.soil(bare, grown, yard.rows_run(), yard.field, yard.bare_earth, yard.winding))
		var over := PackedVector3Array()
		for house in yard.houses:
			over.append(Vector3(house[1].origin.x, house[1].origin.z, 6.0))
		over.append_array(yard.bushes)
		if told.has("bands"):
			pass
		elif yard.plots.is_empty():
			var how := {"winding": yard.winding, "luck": luck}
			if yard.on_square() and yard.loop.is_empty():
				how.ends = ENDS
			made.rows = [MapCrops.rows(yard.crops, grown, yard.rows_run(), over, how)]
		else:
			_plots(made, yard, over)
	return made


## What a field in several plots is made of, over the banks that part them.
static func _plots(made: Dictionary, yard: MapYard, over: PackedVector3Array) -> void:
	made.rows = []
	for plot in yard.plots:
		if plot.lands.is_empty():
			continue
		made.soils.append(MapFarms.flat(plot.lands, _paddy(plot.row, plot.wet), 0.015 if plot.row == "" and not plot.wet else 0.03))
		if plot.row != "":
			# what stands dry grows out to the very edge
			var lands: Array[PackedVector2Array] = []
			for land: PackedVector2Array in plot.lands:
				lands.append_array(Geometry2D.offset_polygon(land, 0.0 if plot.wet else 0.5))
			made.rows.append(MapCrops.rows(lands, MapCrops.row(plot.row), yard.rows_run(), over))


## What a plot of rice lies in: `grown` the row that stands there, if any, in water or not.
static func _paddy(grown: String, wet: bool) -> ShaderMaterial:
	var key := [grown, wet]
	if not _paddies.has(key):
		var paint := ShaderMaterial.new()
		paint.shader = preload("res://game/map/paddy.gdshader")
		# the mud round the plots under these, and both under all else that is see-through
		paint.render_priority = -2 if grown == "" and not wet else -1
		paint.set_shader_parameter("wet", wet)
		paint.set_shader_parameter("crop", Color.html("b8923a" if grown == "ripe_rice" else "689436"))
		paint.set_shader_parameter("covers", {"ripe_rice": 0.92, "rice": 0.78, "young_rice": 0.34}.get(grown, 0.0))
		_paddies[key] = paint
	return _paddies[key]
