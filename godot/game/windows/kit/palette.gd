## The windows' palette, as docs/principles.md names it (Windows), and the shades of it the kit draws with.
extends RefCounted

const WALNUT := Color("4E3324")
const BRONZE := Color("A98057")
const BRONZE_LIGHT := Color("D6B083")
const BRONZE_DARK := Color("765639")
const GUNMETAL := Color("2D2F32")
const GUNMETAL_LIGHT := Color("45484D")
const CREAM := Color("EFE6DA")
const MARBLE := Color("ECE7E0")
const BEIGE := Color("E2D4C1")
const INK := Color("26231F")
const MUTED := Color("8A7562")
const BONE := Color("F4EADC")
const BONE_DIM := Color("DCCAB2")
const CHERRY := Color("A63D2C")
const CHERRY_LIGHT := Color("C65A46")
const CHERRY_DARK := Color("74291E")
const OLIVE := Color("5F7F45")
const FACE := Color("F8F3EC")
const FACE_HOVER := Color("FFFDF9")
const TRACK := Color("E4D8C7")
const HAIRLINE := Color("E0D3C0")
const CLEAR := Color(0, 0, 0, 0)

## What the bars of a station's stockpile, supply and demand are filled with.
const HELD_FILL := GUNMETAL_LIGHT
const MADE_FILL := Color("4A6FA5")
const MET_FILL := BRONZE

## How each satisfaction reads in lists of buildings on a cream page.
const MOODS := {
	"thriving": OLIVE,
	"content": Color("9C7A22"),
	"short": Color("B8642A"),
	"unsatisfied": CHERRY,
}
## The rarities on a cream page, and as they shine on the map and on wood.
const RARITY := {
	"common": Color("3B8A40"),
	"rare": Color("2F67BF"),
	"epic": Color("8442B8"),
	"legendary": Color("A8780F"),
}

## Who makes a good and who wants it, as the goods lens tints the map and as written on a cream page.
const MAKERS := Color(0.72, 0.36, 0.95)
const BUYERS := Color(0.95, 0.18, 0.16)
const MAKERS_INK := Color("7A3FA8")
const BUYERS_INK := Color("B8322A")

## The colour each style of text is written in (kit/rows.gd).
const INKS := {
	"": INK,
	"muted": MUTED,
	"bronze": BRONZE_DARK,
	"loss": CHERRY,
	"gain": OLIVE,
	"bone": BONE,
	"bone dim": BONE_DIM,
}


## A town's own colour: hues a golden angle apart, so towns numbered one after another look unlike.
static func town(number: int) -> Color:
	return Color.from_hsv(fmod(number * 0.381966, 1.0), 0.75, 0.95)


static func money(amount: float) -> Color:
	if absf(amount) < 0.5:
		return INK
	return OLIVE if amount >= 0.0 else CHERRY
