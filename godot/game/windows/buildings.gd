## Every kind of building as the windows tell of it (data/buildings.json, from
## tools/godot/window_buildings.py): its picture as it stands on the map, how rare it is and what it trades.
extends RefCounted

const Palette := preload("kit/palette.gd")
const Words := preload("kit/words.gd")
const SHEET := preload("textures/buildings.webp")

static var _kinds: Dictionary = {}


## Every kind by its name, in alphabetical order with big and mega works after the works they grew from.
static func kinds() -> Dictionary:
	if _kinds.is_empty():
		_kinds = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/buildings.json")).kinds
	return _kinds


static func rarity(kind: String) -> Color:
	return Palette.RARITY[kinds().get(kind, {}).get("rarity", "common")]


## What the colour of its name says: "Rare building".
static func rarity_told(kind: String) -> String:
	return "%s building" % Words.capital(kinds().get(kind, {}).get("rarity", "common"))


static func region(kind: String) -> Rect2:
	var at: Array = kinds()[kind].picture
	return Rect2(at[0], at[1], at[2], at[3])


static func good_of(kind: String) -> String:
	var goods: Array = kinds().get(kind, {}).get("goods", [])
	return goods[0] if not goods.is_empty() else ""


## The kinds a search finds: those named by it, then those trading a good named by it.
static func matching(query: String) -> Array:
	var words := query.to_lower().split(" ", false)
	var named: Array = []
	var trading: Array = []
	for kind in kinds():
		var in_name := true
		var in_goods := true
		for word in words:
			in_name = in_name and kind.to_lower().contains(word)
			in_goods = in_goods and kinds()[kind].trades.any(func(good: String) -> bool: return good.contains(word))
		if in_name:
			named.append(kind)
		elif in_goods:
			trading.append(kind)
	return named + trading
