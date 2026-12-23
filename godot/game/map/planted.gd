class_name Planted
extends RefCounted
## The trees and bushes of gardens, parks and squares: under the names their layouts have, which pictures of Cards
## stand for them and how much of its size each has.

const LOOKS := {
	"tree": [["lime_tall", "maple", "birch", "oak"], 0.62, 0.78],
	"great_tree": [["oak", "chestnut", "lime_tall", "maple"], 0.86, 1.02],
	"young_tree": [["birch", "lime_1", "lime_2"], 0.46, 0.6],
	"apple_tree": [["apple_1", "apple_2", "apple_3"], 0.86, 1.0],
	"pear_tree": [["pear"], 0.86, 1.0],
	"plum_tree": [["plum"], 0.86, 1.0],
	"cherry_tree": [["cherry"], 0.84, 0.96],
	"willow": [["willow"], 0.82, 0.95],
	"birch": [["birch"], 0.72, 0.9],
	"poplar": [["poplar"], 0.78, 0.9],
	"copper_beech": [["copper_beech"], 0.78, 0.92],
	"chestnut": [["chestnut"], 0.82, 0.96],
	"lime": [["lime_1", "lime_2"], 0.86, 0.96],
	"hawthorn": [["hazel", "shrub"], 0.62, 0.8],
	"hazel": [["hazel"], 0.6, 0.78],
	"blackthorn": [["shrub"], 0.85, 1.1],
	"lilac": [["lilac", "lilac_white"], 0.8, 0.98],
}


## What the multimeshes of them hold, of their pictures and of what throws their shade, from their places: by name
## x, y and a number to pick a look by, three each.
static func plant(trees: Dictionary, cards: Cards) -> Array[PackedFloat32Array]:
	var stood: Array[Tree_] = []
	for name_: String in trees:
		var look: Array = LOOKS[name_]
		var cards_of: Array = look[0]
		var all: PackedFloat32Array = trees[name_]
		for k in range(0, all.size(), 3):
			var pick := all[k + 2] * cards_of.size() * 0.9999
			var one := Tree_.new()
			one.at = Vector3(all[k], -0.05, all[k + 1])
			one.card = cards_of[int(pick)]
			one.size = lerpf(look[1], look[2], fmod(pick * 7.0, 1.0))
			one.chance = fmod(pick * 31.0, 1.0)
			stood.append(one)
	stood.sort_custom(func(a: Tree_, b: Tree_) -> bool: return a.at.x + a.at.z < b.at.x + b.at.z)
	var shown: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array()]
	for one in stood:
		var tone := 0.46 + 0.08 * one.chance
		var warm := (fmod(one.chance * 5.0, 1.0) - 0.5) * 0.06
		var place: Array = cards.kinds[one.card].place
		MapWoods.pack(shown[0], cards.stands(one.card, one.size, one.at), Color(tone + warm * 0.5, tone, tone - warm, 0.2), Color(place[0], place[1], place[2], place[3]))
		MapWoods.pack(shown[1], MapWoods.shading_at(one.at, cards.crown(one.card, one.size)), Color.WHITE, Color(0, 0, 1, 1))
	return shown


## One of them: which picture stands for it, how much of its size it has, and a number to tint it by.
class Tree_:
	var at: Vector3
	var card: String
	var size: float
	var chance: float
