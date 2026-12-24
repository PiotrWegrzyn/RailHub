class_name MapKinds
extends RefCounted
## How each kind of building shows on the map: by the look trial's models where there is one, as a field
## with a farmstead, or as a plain box in its own colour.

const MODELS := {
	"house": ["home_house", "home_house_2", "home_house_blue", "home_house_ochre", "home_house_white", "home_house_yellow"],
	"tenement": ["home_tenement", "home_tenement_2", "home_tenement_brown", "home_tenement_buff", "home_tenement_green", "home_tenement_rose"],
	"block of flats": ["home_flats", "home_flats_2", "home_flats_3", "home_flats_blue", "home_flats_brown", "home_flats_cream", "home_flats_green", "home_flats_yellow"],
	"skyscraper": ["home_skyscraper"],
	"bakery": ["bakery"], "big bakery": ["big_bakery"], "barrel maker": ["barrel_maker"], "church": ["church"], "factory": ["factory"],
	"fish drying shed": ["fish_dryer"], "potter": ["potter"], "sausage maker": ["sausage_maker"], "sugar refinery": ["sugar_refinery"],
}

## What grows, on what, how far apart its rows are, how much of the ground it covers and how high it stands,
## then the farmstead, what stands in rows there close up and how far apart, and trees planted there.
const FIELDS := {
	"farm": {"crop": "c9a24a", "soil": "8a6f44", "apart": 0.0, "high": 1.3, "stead": "farmstead_wheat"},
	"potato farm": {"crop": "5f7f3a", "soil": "6b5238", "apart": 2.4, "covers": 0.55, "stead": "farmstead_potato", "row": "row_potato", "rows": 0.85},
	"maize field": {"crop": "8fa03c", "soil": "6f5a3a", "apart": 2.6, "covers": 0.7, "stead": "farmstead_maize", "row": "row_maize", "rows": 0.95},
	"sugar field": {"crop": "4f8a43", "soil": "6b5238", "apart": 2.2, "covers": 0.6, "stead": "farmstead_potato", "row": "row_beet", "rows": 0.7},
	"hop garden": {"crop": "6b8a3a", "soil": "7a6a42", "apart": 4.8, "covers": 0.4, "stead": "farmstead_hops", "row": "row_hops", "rows": 2.4},
	"flax field": {"crop": "7f97b8", "soil": "7a8a52", "apart": 0.0, "high": 0.08, "stead": "farmstead_wheat", "row": "row_flax", "rows": 0.8},
	"soy field": {"crop": "7c9a45", "soil": "6f5a3a", "apart": 1.8, "covers": 0.65, "stead": "farmstead_wheat"},
	"cotton field": {"crop": "d8d4c4", "soil": "6f5a3a", "apart": 2.4, "covers": 0.45, "stead": "farmstead_wheat"},
	"rice paddy": {"crop": "8db35a", "soil": "5c7f88", "apart": 1.6, "covers": 0.6, "stead": "farmstead_wheat"},
	"vineyard": {"crop": "4f7a34", "soil": "9a8458", "apart": 4.0, "covers": 0.42, "high": 0.3, "stead": "farmstead_hops"},
	"tea plantation": {"crop": "3f7a3c", "soil": "7a6440", "apart": 2.6, "covers": 0.75, "high": 0.8, "stead": "farmstead_wheat"},
	"coffee plantation": {"crop": "35632f", "soil": "7a5638", "apart": 3.4, "covers": 0.6, "high": 0.8, "stead": "farmstead_wheat"},
	"cocoa plantation": {"crop": "55703a", "soil": "6f5236", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["apple_2", "hazel"]},
	"rubber plantation": {"crop": "4f6f3a", "soil": "6f5236", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["lime_1", "lime_2"]},
	"banana plantation": {"crop": "6a8f3c", "soil": "6f5a3a", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["hazel", "apple_3"]},
	"incense grove": {"crop": "b0a066", "soil": "a08a58", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["shrub", "hazel"]},
	"date palms": {"crop": "b8a468", "soil": "a08a58", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["poplar", "hazel"]},
	"orange farm": {"crop": "86a04c", "soil": "7a6440", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["apple_2", "apple_3"]},
	"orchard": {"crop": "7f9c4a", "soil": "7a6440", "apart": 0.0, "stead": "farmstead_orchard", "trees": ["apple_1", "apple_2", "apple_3", "pear", "plum", "cherry"]},
	"chicken farm": {"crop": "a89a62", "soil": "8a744a", "apart": 0.0, "stead": "farmstead_chicken"},
	"cattle ranch": {"crop": "7f9e4c", "soil": "6f8a44", "apart": 0.0, "stead": "barn"},
	"sheep farm": {"crop": "93a35e", "soil": "7f9350", "apart": 0.0, "stead": "barn"},
	"pig farm": {"crop": "8a6d4c", "soil": "70563c", "apart": 0.0, "stead": "barn"},
	"mink farm": {"crop": "8f9a5e", "soil": "7a8450", "apart": 5.0, "covers": 0.5, "stead": "barn"},
	"silk farm": {"crop": "6f9448", "soil": "7a6440", "apart": 0.0, "stead": "barn", "trees": ["plum", "hazel"]},
}

## Where in the yard of each farmstead its buildings stand, as circles: how far along it from the model's middle, how far
## before that and how far each reaches, in metres.
const YARDS := {
	"farmstead_chicken": [Vector3(-25, 0, 6), Vector3(-6, -1, 5), Vector3(24, -3, 5)],
	"farmstead_hops": [Vector3(-21, -1, 8), Vector3(-8, -1, 8), Vector3(12, -3, 8)],
	"farmstead_maize": [Vector3(-14, -1, 8), Vector3(-1, -1, 8), Vector3(12, -1, 8), Vector3(24, -1, 8)],
	"farmstead_orchard": [Vector3(-19, -3, 7), Vector3(-10, -3, 7), Vector3(12, -1, 7)],
	"farmstead_potato": [Vector3(-25, -2, 7), Vector3(-15, -2, 7), Vector3(15, -2, 7)],
	"farmstead_wheat": [Vector3(-8, -2, 8), Vector3(3, -2, 7), Vector3(12, -2, 5)],
	"barn": [Vector3(-3, 0, 7), Vector3(6, 0, 7), Vector3(16, 0, 7)],
}

## Those that work among the trees; round everything else the woods are cleared.
const IN_THE_WOODS: Array[String] = ["logging camp", "trapper"]

## How big a plain box is by how many sixths of a cell a building takes: across, up and deep.
const BOXES := {1: Vector3(11, 8, 9), 2: Vector3(20, 9, 13), 3: Vector3(42, 11, 17), 6: Vector3(50, 13, 34)}
## How far from its middle a minor river keeps off, by how many sixths it takes, and how far trees do.
const DRY := {1: 8.0, 2: 11.0, 3: 15.0, 6: 20.0}
const KEEPS_OFF := {1: 11.0, 2: 15.0, 3: 23.0, 6: 46.0}

static var _looks := {}
static var _from_old := {}


static func colour(kind: String) -> Color:
	return Color.html(_look(kind).get("colour", "#9a8a78"))


## How far a building's dot reaches from afar, in metres.
static func dot(kind: String) -> float:
	return float(_look(kind).get("dot", 0.12)) * Core.METRES


## The buildings of the previous game as models (godot/blender/list_buildings.py).
static func _old() -> Dictionary:
	if _from_old.is_empty():
		_from_old = JSON.parse_string(FileAccess.get_file_as_string("res://models/buildings.json"))
	return _from_old


## The farmstead of a farm: its model, whether that fills the cell, where from the middle of the cell its yard lies and circles
## over what stands there, from that: how far along x and z, and how far each reaches. Nothing for what is no such farm.
static func stead(kind: String, hot := true) -> Dictionary:
	var one: Dictionary = _old().steads.get(kind, {})
	if one.is_empty():
		return {}
	var name: String = one.model if hot or not one.has("mild") else one.mild
	var feet: Array = one.feet[name].map(func(foot: Array) -> Vector3: return Vector3(foot[0], foot[1], foot[2]))
	return {"model": name, "fills": one.fills, "at": Vector3(one.at[0], 0.0, one.at[1]), "feet": feet}


## A port: its model by which way its water lies, against the clock from the way x runs, its quay and the corner between two.
static func port(kind: String) -> Dictionary:
	return _old().ports.get(kind, {})


## Whether a kind is a field of the map's own with a farmstead.
static func is_field(kind: String) -> bool:
	return FIELDS.has(kind) and not _old().models.has(kind) and not _old().steads.has(kind)


static func model(kind: String, look: int) -> String:
	var all: Array = _old().models.get(kind, MODELS.get(kind, []))
	return "" if all.is_empty() else all[look % all.size()]


static func _look(kind: String) -> Dictionary:
	if _looks.is_empty():
		_looks = JSON.parse_string(FileAccess.get_file_as_string("res://game/map/looks.json"))
	return _looks.get(kind, {})
