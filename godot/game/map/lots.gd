class_name MapLots
extends Node2D
## The land for sale around the player's: a chain round each lot, a padlock in its middle and under it what it
## costs. The land itself lies in shade (land.gd), a little lighter under the pointer. Lots are big hexagons standing on a
## corner, numbered by the steps along two of their sides from one of them; their sides run straight across the cells.

## Whose a lot is: the player's, one shown around, or of the rest, where nothing shows.
enum Whose { PLAYER, SHOWN, NOBODY }

## A chain's links: how long one is and how high the whole chain, in points of the window.
const LINK := 11.0
const CHAIN_HIGH := 9.0
## How far the ends of a link are from its middle, and how far the next but one is, as shares of that.
const HALF_LINK := 0.55
const PAIR := 1.6
const OUTLINE := 1.6
## At spots how many metres apart it follows the ground.
const GROUND_EVERY := 12.0
## How many of their own dots the picture of two links has for each of those.
const FINELY := 6
const STEEL := Color(0.7, 0.72, 0.74)
const STEEL_DARK := Color(0.16, 0.16, 0.17, 0.9)
const BRASS := Color(0.86, 0.66, 0.32)
const BRASS_DARK := Color(0.62, 0.45, 0.2)
const DEAR := Color(0.92, 0.46, 0.36)
const TAG := Color(0.08, 0.07, 0.06, 0.72)
const LIFTED: Shader = preload("res://game/map/lifted.gdshader")
## How big a padlock is, as a share of its lot on the window, and the least and the most it is, in points.
const LOCK_SHARE := 0.16
const LOCK_LEAST := 18.0
const LOCK_MOST := 54.0
const PRICE_SIZE := Look.BODY
const PRICE_ROOM := 5.0
const ASKED_EVERY := 0.5
const Look := preload("res://game/windows/kit/look.gd")
const Words := preload("res://game/windows/kit/words.gd")

var view: GameView
## The lots shown as the core's "land_offers" gives them, each with its `outline` in metres.
var all: Array[Dictionary] = []
var price := 0.0
## Where the middle of the lot numbered 0, 0 lies and how far the corners of each are from its middle, in metres; 0 for land
## that is not sold.
var from := Vector2.ZERO
var reach := 0.0
## Whether the lots are squares, as on a map of squares, numbered by columns and rows, and not hexagons.
var square := false
## The lot under the pointer, or null.
var hovered: Variant = null:
	set(to):
		if to != hovered:
			hovered = to
			queue_redraw()
var _sides: Array[PackedVector2Array] = []
var _by_number := {}
var _whose := {}
var _land: MapLand
## The same as a picture for shaders, and which lot its first dot is.
var _picture: ImageTexture
var _first := Vector2i.ZERO
var _afforded := true
var _since := 0.0
var _font := Look.regular()
static var _chain := _links()
var _lifted := Polygon2D.new()


func _init() -> void:
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var light := ShaderMaterial.new()
	light.shader = LIFTED
	_lifted.material = light
	_lifted.show_behind_parent = true
	add_child(_lifted)


## Asks anew what is for sale.
func read() -> void:
	all.clear()
	_sides.clear()
	_by_number.clear()
	hovered = null
	reach = 0.0
	var offers: Variant = Core.ask("land_offers") if Core.has("land_offers") else null
	if offers != null:
		price = offers.price
		var met := {}
		for one: Dictionary in offers.lots:
			var outline := PackedVector2Array()
			for k in range(0, one.corners.size(), 2):
				outline.append(Vector2(one.corners[k], one.corners[k + 1]) * Core.METRES)
			all.append(one.merged({"outline": outline}))
			_by_number[Vector2i(one.lot[0], one.lot[1])] = all[-1]
			for k in outline.size():
				var side := PackedVector2Array([outline[k], outline[(k + 1) % outline.size()]])
				var middle := Vector2i(((side[0] + side[1]) / 2.0).round())
				if not met.has(middle):
					met[middle] = true
					_sides.append(side)
	if not all.is_empty():
		var middle := _middle(all[0])
		reach = middle.distance_to(all[0].outline[0])
		square = all[0].outline.size() == 4
		from = middle - _step(Vector2i(all[0].lot[0], all[0].lot[1]))
	queue_redraw()


static func _middle(lot: Dictionary) -> Vector2:
	return Vector2(lot.middle[0], lot.middle[1]) * Core.METRES


## How far a lot lies from the one numbered 0, 0.
func _step(lot: Vector2i) -> Vector2:
	if square:
		return Vector2(lot) * reach * sqrt(2.0)
	return Vector2(sqrt(3.0) * (lot.x + lot.y / 2.0), 1.5 * lot.y) * reach


## Works out whose every lot is that lies over a land around the player's, from the cell in the middle of each.
func part(land: MapLand) -> void:
	_land = land
	_whose.clear()
	if reach == 0.0:
		return
	var over := land.bounds()
	var lo := Vector2i.MAX
	var hi := Vector2i.MIN
	for corner: Vector2 in [over.position, Vector2(over.end.x, over.position.y), over.end, Vector2(over.position.x, over.end.y)]:
		lo = lo.min(number_at(corner))
		hi = hi.max(number_at(corner))
	_first = lo
	var picture := Image.create_empty(hi.x - lo.x + 1, hi.y - lo.y + 1, false, Image.FORMAT_R8)
	for q in range(lo.x, hi.x + 1):
		for r in range(lo.y, hi.y + 1):
			var middle := from + _step(Vector2i(q, r))
			var one := Whose.NOBODY
			if over.has_point(middle):
				var i := land.nearest(middle)
				one = Whose.NOBODY if land.gone[i] else Whose.SHOWN if land.locked[i] else Whose.PLAYER
			_whose[Vector2i(q, r)] = one
			picture.set_pixel(q - lo.x, r - lo.y, Color(one / 2.0, 0.0, 0.0))
	_picture = ImageTexture.create_from_image(picture)


## Tells a shader (lots.gdshaderinc) whose the land is.
func tell(paint: ShaderMaterial) -> void:
	paint.set_shader_parameter("lots", Vector3(from.x, from.y, reach))
	paint.set_shader_parameter("lots_whose", _picture)
	paint.set_shader_parameter("lots_first", _first)
	paint.set_shader_parameter("lots_square", square)


## The number of the lot a place on the plain lies in.
func number_at(place: Vector2) -> Vector2i:
	var p := (place - from) / reach
	if square:
		return Vector2i((p / sqrt(2.0)).round())
	var steps := Vector3(p.x * sqrt(3.0) / 3.0 - p.y / 3.0, p.y * 2.0 / 3.0, 0.0)
	steps.z = -steps.x - steps.y
	var whole := steps.round()
	var off := (whole - steps).abs()
	if off.x > off.y and off.x > off.z:
		whole.x = -whole.y - whole.z
	elif off.y > off.z:
		whole.y = -whole.x - whole.z
	return Vector2i(int(whole.x), int(whole.y))


## Whose the lot is that a place on the plain lies in.
func whose(place: Vector2) -> Whose:
	return _whose.get(number_at(place), Whose.NOBODY)


## Why a lot only shown is not for sale, in words.
func closed_for(lot: Vector2i) -> String:
	var beside: Array[Vector2i] = [Vector2i(1, 0), Vector2i(1, -1), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(-1, 1), Vector2i(0, 1)]
	if square:
		beside = [Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1)]
	for step: Vector2i in beside:
		if _whose.get(lot + step) == Whose.PLAYER:
			return "There is hardly any land there."
	return "Only land beside yours is for sale."


## The part of the plain the lots take, in metres.
func bounds() -> Rect2:
	var found := Rect2()
	for one in all:
		for corner: Vector2 in one.outline:
			found = Rect2(corner, Vector2.ZERO) if found == Rect2() else found.expand(corner)
	return found


## The lot shown that a place on the plain lies in, or null.
func at(place: Vector2) -> Variant:
	return null if reach == 0.0 else _by_number.get(number_at(place))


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
	_lifted.visible = hovered != null and hovered.offered
	if _lifted.visible:
		var outline := PackedVector2Array()
		for k in hovered.outline.size():
			outline.append_array(_over_ground(hovered.outline[k], hovered.outline[(k + 1) % hovered.outline.size()], onto).slice(1))
		_lifted.polygon = outline
	for side in _sides:
		var box := Rect2(onto * side[0], Vector2.ZERO).expand(onto * side[1]).grow_side(SIDE_TOP, MapLand.HIGHEST * view.rise())
		if box.grow(LINK).intersects(frame):
			_draw_chain(_over_ground(side[0], side[1], onto), frame)
	for one in all:
		var middle := onto * _middle(one) - Vector2(0.0, _land.height(_middle(one)) * view.rise())
		var radius := (onto * _middle(one)).distance_to(onto * one.outline[0])
		var size := clampf(radius * LOCK_SHARE * 2.0, LOCK_LEAST, LOCK_MOST)
		if not frame.grow(4.0 * size).has_point(middle):
			continue
		_draw_padlock(middle, size)
		if one.offered:
			_draw_price(middle + Vector2(0.0, size * 0.55))


## The way from one place on the plain to another in the window, over the ground as it lies.
func _over_ground(from_: Vector2, to: Vector2, onto: Transform2D) -> PackedVector2Array:
	var many := ceili(from_.distance_to(to) / maxf(GROUND_EVERY, 6.0 / maxf(view.rise(), 1e-3)))
	var spots := PackedVector2Array()
	for k in many + 1:
		spots.append(from_.lerp(to, float(k) / many))
	var ups := _land.heights(spots)
	var found := PackedVector2Array()
	for k in many + 1:
		# where it lies on the plain a straight piece does
		if k == 0 or k == many or ups[k - 1] + ups[k] + ups[k + 1] > 0.0:
			found.append(onto * spots[k] - Vector2(0.0, ups[k] * view.rise()))
	return found


## Links about as long as ever, whole ones from corner to corner along one side of a lot.
func _draw_chain(way: PackedVector2Array, frame: Rect2) -> void:
	var far := PackedFloat32Array([0.0])
	for k in range(1, way.size()):
		far.append(far[-1] + way[k - 1].distance_to(way[k]))
	var end := LINK * HALF_LINK + OUTLINE
	if far[-1] < LINK:
		return
	var pair := (far[-1] - 2.0 * end) / maxf(roundf((far[-1] - 2.0 * end) / (LINK * PAIR)), 1.0)
	for k in range(1, way.size()):
		if way[k] == way[k - 1] or not frame.intersects(Rect2(way[k - 1], Vector2.ZERO).expand(way[k]).grow(1.0)):
			continue
		# square to the way on both sides of a bend
		var here := (way[k] - way[k - 1]).normalized()
		var before := here if k == 1 else (here + (way[k - 1] - way[k - 2]).normalized()).normalized()
		var after := here if k == way.size() - 1 else (here + (way[k + 1] - way[k]).normalized()).normalized()
		var a := before.orthogonal() * CHAIN_HIGH / 2.0
		var b := after.orthogonal() * CHAIN_HIGH / 2.0
		var begins := (far[k - 1] - end) / pair
		var ends := (far[k] - end) / pair
		draw_primitive([way[k - 1] + a, way[k] + b, way[k] - b, way[k - 1] - a], [Color.WHITE], [Vector2(begins, 0), Vector2(ends, 0), Vector2(ends, 1), Vector2(begins, 1)], _chain)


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
	draw_polyline_colors([hole, hole + Vector2(0.0, 0.22) * size], [STEEL_DARK, STEEL_DARK], size * 0.09, true)


func _draw_price(top: Vector2) -> void:
	var text := Words.dollars(price)
	var wide := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, PRICE_SIZE).x
	var box := Rect2((top - Vector2(wide / 2.0 + PRICE_ROOM, 0.0)).round(), Vector2(roundf(wide) + 2.0 * PRICE_ROOM, PRICE_SIZE + PRICE_ROOM))
	var tag := StyleBoxFlat.new()
	tag.bg_color = TAG
	tag.set_corner_radius_all(4)
	draw_style_box(tag, box)
	draw_string(_font, box.position + Vector2(PRICE_ROOM, roundf(PRICE_ROOM / 2.0 + _font.get_ascent(PRICE_SIZE))), text, HORIZONTAL_ALIGNMENT_LEFT, -1, PRICE_SIZE, BRASS if _afforded else DEAR)


## A picture of two links of a chain side by side, one lying flat and one on its edge.
static func _links() -> ImageTexture:
	var wide := roundi(LINK * PAIR * FINELY)
	var high := roundi(CHAIN_HIGH * FINELY)
	var image := Image.create_empty(wide, high, false, Image.FORMAT_RGBA8)
	image.fill(Color(STEEL_DARK, 0.0))
	for x in wide:
		for y in high:
			var spot := Vector2(x + 0.5, y + 0.5 - high / 2.0) / FINELY
			var lit := 0.0
			var dark := 0.0
			for link: Array in [[0.0, 3.3], [PAIR / 2.0, 1.1], [PAIR, 3.3]]:
				var away := _from_ring(spot - Vector2(LINK * link[0], 0.0), Vector2(LINK * HALF_LINK, link[1]))
				dark = maxf(dark, clampf((OUTLINE - away) * FINELY, 0.0, 1.0))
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
