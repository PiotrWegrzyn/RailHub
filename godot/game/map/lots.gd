class_name MapLots
extends Node2D
## The land for sale around the player's: a chain round each lot, a padlock in its middle and under it what it
## costs. The land itself lies in shade (land.gd), a little lighter under the pointer.

## A chain's links: how long one is and how high the whole chain, in points of the window.
const LINK := 11.0
const CHAIN_HIGH := 9.0
## How many of their own dots the picture of two links has for each of those.
const FINELY := 6
const STEEL := Color(0.7, 0.72, 0.74)
const STEEL_DARK := Color(0.16, 0.16, 0.17, 0.9)
const BRASS := Color(0.86, 0.66, 0.32)
const BRASS_DARK := Color(0.62, 0.45, 0.2)
const DEAR := Color(0.92, 0.46, 0.36)
const TAG := Color(0.08, 0.07, 0.06, 0.8)
const LIGHT := Color(1.0, 0.97, 0.88, 0.09)
## How big a padlock is, as a share of its lot on the window, and the least and the most it is, in points.
const LOCK_SHARE := 0.16
const LOCK_LEAST := 18.0
const LOCK_MOST := 54.0
const PRICE_SIZE := 15
const ASKED_EVERY := 0.5
const Words := preload("res://game/windows/kit/words.gd")

var view: GameView
## The lots shown as the core's "land_offers" gives them, each with its `outline` in metres.
var all: Array[Dictionary] = []
var price := 0.0
## The lot under the pointer, or null.
var hovered: Variant = null:
	set(to):
		if to != hovered:
			hovered = to
			queue_redraw()
var _sides: Array[PackedVector2Array] = []
var _afforded := true
var _since := 0.0
var _font: Font = load("res://fonts/Bitter-Bold.ttf")
var _chain := _links()


func _init() -> void:
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## Asks anew what is for sale.
func read() -> void:
	all.clear()
	_sides.clear()
	hovered = null
	var told: Variant = Core.ask("land_offers") if Core.has("land_offers") else null
	if told != null:
		price = told.price
		var met := {}
		for one: Dictionary in told.lots:
			var outline := PackedVector2Array()
			for k in range(0, one.corners.size(), 2):
				outline.append(Vector2(one.corners[k], one.corners[k + 1]) * Core.METRES)
			all.append(one.merged({"outline": outline}))
			for k in outline.size():
				var side := PackedVector2Array([outline[k], outline[(k + 1) % outline.size()]])
				var middle := Vector2i(((side[0] + side[1]) / 2.0).round())
				if not met.has(middle):
					met[middle] = true
					_sides.append(side)
	queue_redraw()


## The part of the plain the lots take, in metres.
func bounds() -> Rect2:
	var found := Rect2()
	for one in all:
		for corner: Vector2 in one.outline:
			found = Rect2(corner, Vector2.ZERO) if found == Rect2() else found.expand(corner)
	return found


## The lot a place on the plain lies in, or null.
func at(place: Vector2) -> Variant:
	for one in all:
		if Geometry2D.is_point_in_polygon(place, one.outline):
			return one
	return null


func _process(delta: float) -> void:
	_since += delta
	if _since < ASKED_EVERY or all.is_empty():
		return
	_since = 0.0
	var afforded: bool = Core.ask("bar").cash >= price
	if afforded != _afforded:
		_afforded = afforded
		queue_redraw()


func _draw() -> void:
	var onto := view.onto_window()
	var frame := get_viewport_rect().grow(LINK)
	for one in all:
		if one == hovered and one.offered:
			draw_colored_polygon(onto * (one.outline as PackedVector2Array), LIGHT)
	for side in _sides:
		_draw_chain(onto * side[0], onto * side[1], frame)
	for one in all:
		var middle: Vector2 = onto * (Vector2(one.middle[0], one.middle[1]) * Core.METRES)
		var radius := middle.distance_to(onto * one.outline[0])
		var size := clampf(radius * LOCK_SHARE * 2.0, LOCK_LEAST, LOCK_MOST)
		if not frame.grow(4.0 * size).has_point(middle):
			continue
		_draw_padlock(middle, size)
		if one.offered:
			_draw_price(middle + Vector2(0.0, size * 0.55))


## Links as long as ever along one side of a lot, only where it is seen.
func _draw_chain(from: Vector2, to: Vector2, frame: Rect2) -> void:
	var long := from.distance_to(to)
	var way := (to - from) / long
	var seen := Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([from, to]), PackedVector2Array([frame.position, Vector2(frame.end.x, frame.position.y), frame.end, Vector2(frame.position.x, frame.end.y)]))
	if seen.is_empty() or long < LINK:
		return
	var a: Vector2 = seen[0][0]
	var b: Vector2 = seen[0][-1]
	var aside := way.orthogonal() * CHAIN_HIGH / 2.0
	var pair := LINK * 1.6
	var first := from.distance_to(a) / pair
	var last := from.distance_to(b) / pair
	draw_polygon([a + aside, b + aside, b - aside, a - aside], [Color.WHITE], [Vector2(first, 0), Vector2(last, 0), Vector2(last, 1), Vector2(first, 1)], _chain)


func _draw_padlock(middle: Vector2, size: float) -> void:
	var top := middle - Vector2(0.0, size * 0.15)
	for part: Array in [[STEEL_DARK, 0.16], [STEEL, 0.09]]:
		draw_arc(top, size * 0.28, PI, TAU, 24, part[0], size * part[1], true)
	var body := Rect2(top - Vector2(size * 0.42, 0.0), Vector2(size * 0.84, size * 0.62))
	var plate := StyleBoxFlat.new()
	plate.bg_color = BRASS
	plate.border_color = BRASS_DARK
	plate.set_corner_radius_all(roundi(size * 0.1))
	plate.set_border_width_all(maxi(1, roundi(size * 0.05)))
	draw_style_box(plate, body)
	var hole := top + Vector2(0.0, size * 0.24)
	draw_circle(hole, size * 0.08, STEEL_DARK, true, -1.0, true)
	draw_colored_polygon([hole, hole + Vector2(-0.06, 0.22) * size, hole + Vector2(0.06, 0.22) * size], STEEL_DARK)


func _draw_price(top: Vector2) -> void:
	var text := Words.dollars(price)
	var wide := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, PRICE_SIZE).x
	var box := Rect2((top - Vector2(wide / 2.0 + 7.0, 0.0)).round(), Vector2(roundf(wide) + 14.0, PRICE_SIZE + 9.0))
	draw_rect(box, TAG)
	draw_string(_font, box.position + Vector2(7.0, PRICE_SIZE + 3.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, PRICE_SIZE, BRASS if _afforded else DEAR)


## A picture of two links of a chain side by side, one lying flat and one on its edge.
static func _links() -> ImageTexture:
	var wide := roundi(LINK * 1.6 * FINELY)
	var high := roundi(CHAIN_HIGH * FINELY)
	var image := Image.create_empty(wide, high, false, Image.FORMAT_RGBA8)
	image.fill(Color(STEEL_DARK, 0.0))
	for x in wide:
		for y in high:
			var spot := Vector2(x + 0.5, y + 0.5 - high / 2.0) / FINELY
			var lit := 0.0
			var dark := 0.0
			for link: Array in [[0.0, 3.3], [0.8, 1.1], [1.6, 3.3]]:
				var away := _from_ring(spot - Vector2(LINK * link[0], 0.0), Vector2(LINK * 0.55, link[1]))
				dark = maxf(dark, clampf((1.6 - away) * FINELY, 0.0, 1.0))
				lit = maxf(lit, clampf((0.8 - away) * FINELY, 0.0, 1.0))
			if dark > 0.0:
				image.set_pixel(x, y, Color(STEEL_DARK.lerp(STEEL, lit), maxf(lit, dark * STEEL_DARK.a)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## How far a spot lies from a ring as wide and high as told, from its middle, nearly.
static func _from_ring(spot: Vector2, half: Vector2) -> float:
	var near := INF
	for k in 48:
		near = minf(near, spot.distance_to(Vector2.from_angle(TAU * k / 48.0) * half))
	return near
