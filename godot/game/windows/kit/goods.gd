## The pictures of the goods, each with the small ones of the categories it belongs to beside it, and
## the wagon standing for a car's worth of room.
extends RefCounted

const Palette := preload("palette.gd")
const Words := preload("words.gd")
const Look := preload("look.gd")
const SHEET := preload("../icons/good_icons.png")
const PIXELS := 64.0
const BADGE := 0.375
const GAP := 1.0

static var _places: Dictionary = {}


static func place(good: String) -> Rect2:
	if _places.is_empty():
		_places = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/icons/good_icons.json"))
	var at: Array = _places.get(good, [0, 0])
	return Rect2(at[0], at[1], PIXELS, PIXELS)


static func badges(good: String) -> Array:
	return Words.goods().get(good, {}).get("badges", [])


static func wide(good: String, size: float) -> float:
	return size + GAP + size * BADGE if not badges(good).is_empty() else size


static func draw(on: CanvasItem, good: String, at: Vector2, size: float, faded := 1.0) -> void:
	on.draw_texture_rect_region(SHEET, Rect2(at, Vector2.ONE * size), place(good), Color(1, 1, 1, faded))


static func draw_badged(on: CanvasItem, good: String, at: Vector2, size: float, faded := 1.0) -> void:
	draw(on, good, at, size, faded)
	var side := size * BADGE
	var top := at.y
	for need in badges(good):
		draw(on, need, Vector2(at.x + size + GAP, top), side, faded)
		top += side + GAP


## The good, or the category of it, at a place in its badged picture.
static func at_place(good: String, size: float, where: Vector2) -> String:
	if where.x > size:
		var number := int(where.y / (size * BADGE + GAP))
		var all := badges(good)
		if number >= 0 and number < all.size():
			return all[number]
	return good


const WAGON := 18.0


static func wagon_tall(width: float) -> float:
	return width * 0.5 * 1.38


static func draw_wagon(on: CanvasItem, at: Vector2, width := WAGON, dark := Palette.GUNMETAL) -> void:
	var body := width * 0.5
	var wheel := body * 0.2
	on.draw_style_box(Look.flat(dark, 2.0), Rect2(at, Vector2(width, body)))
	on.draw_line(at + Vector2(1, 0.8), at + Vector2(width - 1, 0.8), Palette.GUNMETAL_LIGHT, 1.2)
	on.draw_rect(Rect2(at + Vector2(-1.5, body - 1.5), Vector2(width + 3, 2)), dark)
	for share in [0.27, 0.73]:
		var hub := at + Vector2(width * share, body + wheel * 0.9)
		on.draw_circle(hub, wheel, dark, true, -1.0, true)
		on.draw_circle(hub, wheel * 0.4, Palette.BRONZE, true, -1.0, true)
