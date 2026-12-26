class_name MapWilds
extends RefCounted
## What grows and lies about of its own accord: of which trees the woods of each land are, and what stands by itself on open
## land that is no meadow, as the Python game has it (woods.py, drylands.py, scenery.py). What land lies where is told by how
## hot, how cold, how barren and how wooded it is there (MapLand.climate_at), and where two meet chance picks between them.

enum Stand { BROAD, SPRUCES, TAIGA, JUNGLE, PALMS }

const BROADLEAVED: Array[String] = ["oak", "lime_1", "maple", "birch", "chestnut", "lime_tall", "lime_2", "hazel"]
const COMMON: Array[int] = [5, 6, 5, 4, 2, 3, 6, 3]
## How large a share of the trees palms are in the jungle and in its stands of palms, and spruces in the taiga.
const PALMS_AMONG := 0.07
const PALMS_IN_STANDS := 0.62
const SPRUCES_AMONG := 0.90
## A bush of the meadow, where one grows.
const MEADOW := "meadow"
## What stands about dry lands, by how often: on open desert, on the steppe and by the water of a desert.
const DESERT := {"saltbush": 0.46, "thorn_bush": 0.78, "boulders": 0.95, "acacia": 1.0}
const STEPPE := {"saltbush": 0.66, "thorn_bush": 0.80, "boulders": 1.0}
const WATERSIDE := {"date_palm": 0.62, "tamarisk": 1.0}
## How likely a spot holds something on open sand and where gravel lies thickest, and how much likelier by the water.
const SPARSE := 0.006
const THICK := 0.055
const BY_WATER := 0.17
## The same for acacias and termites' mounds on the savanna, for mounds where it is driest too, and for spruces on the tundra.
const ACACIAS := 0.0012
const MOUNDS := 0.007
const LONE_SPRUCES := 0.0006
const LOOKS := {"spruce": 3, "jungle": 3, "palm": 3, "date_palm": 2, "acacia": 2, "tamarisk": 2, "saltbush": 4, "thorn_bush": 3, "boulders": 3, "mound": 3}


## A tree of a stand by three numbers of chance: its "kind" (Cards), its size "s" and its "tint".
static func tree(stand: Stand, a: float, b: float, c: float) -> Dictionary:
	var tone := 0.44 + 0.11 * b
	if stand == Stand.JUNGLE or stand == Stand.PALMS:
		var palm := fmod(a * 7.0, 1.0) < (PALMS_IN_STANDS if stand == Stand.PALMS else PALMS_AMONG)
		var size := 0.82 + 0.34 * fmod(c * 7.0, 1.0)
		return {"kind": look("palm" if palm else "jungle", a), "s": size, "tint": Color(tone * 1.18, tone * 1.34, tone * 1.22, 0.3)}
	if stand == Stand.SPRUCES or stand == Stand.TAIGA and fmod(a * 7.0, 1.0) < SPRUCES_AMONG:
		return {"kind": look("spruce", a), "s": 0.85 + 0.45 * c, "tint": tint("spruce", tone)}
	var warm := (c - 0.5) * 0.08
	var birch := stand == Stand.TAIGA
	var shown := Color(tone * 0.98, tone * 0.96, tone * 1.05, 0.3) if birch else Color(tone + warm * 0.5, tone, tone - warm, 0.3)
	return {"kind": "birch" if birch else _broadleaved(a), "s": (0.95 if birch else 0.72) + 0.24 * fmod(c * 7.0, 1.0), "tint": shown}


## The tint of something that stands by itself, so bright.
static func tint(kind: String, tone: float) -> Color:
	if kind.begins_with("spruce"):
		return Color(tone * 1.26, tone * 1.32, tone * 1.12, 0.3)
	return Color(tone * 0.74, tone * 0.76, tone * 0.76, 0.15) if kind.begins_with("boulders") else Color(tone, tone, tone, 0.15)


static func _broadleaved(a: float) -> String:
	var sum := 0
	for one in COMMON:
		sum += one
	var pick := a * sum
	var k := 0
	while pick >= COMMON[k]:
		pick -= COMMON[k]
		k += 1
	return BROADLEAVED[k]


## One of the looks of what the sheet of wild things has several of (wilds.json).
static func look(of: String, chance: float) -> String:
	return "%s_%d" % [of, 1 + int(chance * 0.999 * LOOKS[of])]


## What stands at a spot of open land: something of `LOOKS`, MEADOW or "" for nothing. `wet` is how near the water
## is, `stony` how thick the gravel lies, both from 0 to 1, and the rest are numbers of chance.
static func about(climate: Color, wet: float, stony: float, luck: float, which: float, land: float) -> String:
	var barren := climate.b > fmod(land * 7.0, 1.0)
	var hot := climate.r > land
	if not hot and climate.g > fmod(land * 3.0, 1.0):
		return "spruce" if luck < LONE_SPRUCES else ""
	if barren:
		if luck >= lerpf(SPARSE, THICK, stony) + (BY_WATER * wet if hot else 0.0):
			return ""
		var some: Dictionary = STEPPE if not hot else WATERSIDE if wet > 0.0 else DESERT
		for one: String in some:
			if which <= some[one]:
				return one
	if not hot:
		return MEADOW
	# the open floor of the jungle has nothing but its ferns
	if climate.a > fmod(land * 13.0, 1.0):
		return ""
	return "acacia" if luck < ACACIAS else "mound" if luck < ACACIAS + MOUNDS * (0.4 + 1.2 * stony) else ""
