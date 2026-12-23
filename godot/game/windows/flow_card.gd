## A good or a need at a glance, as a card of two bars side by side (tools/godot/asked/station.py, flow).
## The left one, under the icon, is now: of a good what the station holds of the most it can, grey, cherry
## once that is all, and of a need what was met this month. The right one is last month, with little
## triangles at the height of the average; beside it from the top the most, the average and last month's
## number. Once the mouse has rested on it, it unfolds to name each number and count the full cars.
## data: {flow, outline, by_train}
extends "kit/bit.gd"

const Answers := preload("answers.gd")
const WAREHOUSE := preload("icons/warehouse.png")

const TALL := 54.0
const HEAD := 12.0
const LEAST := [42.0, 30.0]
const PARTED := 2.0
const ICON := 22.0
const INSET := 5.0
const MONTH := 19
const SIDE := 13
const SHOWN := 0.5
const FILL_ALPHA := 0.55
const LEAST_FILL := 5.0
const STOCK := Color(Palette.GUNMETAL_LIGHT, 0.45)
const REST := 2.0
const UNFOLD := 0.2
const QUARTER := 3
const TIP_GAP := 8.0

var _rested := 0.0
var _unfolded := 0.0


func _init() -> void:
	size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	set_process(false)
	mouse_entered.connect(func() -> void: set_process(true))


func _process(delta: float) -> void:
	var over := get_global_rect().has_point(get_global_mouse_position())
	_rested = _rested + delta if over else 0.0
	var to := clampf((_rested - REST) / UNFOLD, 0.0, 1.0)
	if to != _unfolded:
		_unfolded = to
		z_index = 1 if to > 0.0 else 0
		queue_redraw()
	if not over:
		set_process(false)


static func full(flow: Dictionary) -> bool:
	return flow.room > 0.0 and flow.room <= flow.amount + SHOWN


static func height(flow: Dictionary, amount: float, most: float) -> float:
	if most <= 0.0:
		return 1.0 if amount > 0.0 else 0.0
	var share := clampf(amount / most, 0.0, 1.0)
	return 1.0 - share if flow.met else share


static func share(flow: Dictionary) -> float:
	return height(flow, flow.amount, flow.room if flow.room > 0.0 else flow.most)


static func filled(share_: float, tall: float) -> float:
	return maxf(LEAST_FILL, tall * share_) if share_ > 0.0 else 0.0


## Whether the train alone brings it: the station neither holds it nor gathers any.
func only_by_train() -> bool:
	var flow: Dictionary = data.flow
	return data.get("by_train", 0.0) > 0.0 and maxf(maxf(flow.amount, flow.most), maxf(flow.average, flow.last)) < SHOWN


func _head() -> float:
	return 0.0 if data.flow.met else HEAD


func _widths() -> Vector2:
	var flow: Dictionary = data.flow
	var amount: float = data.by_train if only_by_train() else flow.amount
	var beside := 0.0
	for number in [flow.most, flow.average, flow.last]:
		beside = maxf(beside, wide(Words.short_amount(number), SIDE))
	return Vector2(maxf(LEAST[0], wide(Words.short_amount(amount), MONTH, true) + 2.0 * INSET), maxf(LEAST[1], beside + 2.0 * INSET + 4.0)).ceil()


func room() -> Vector2:
	var widths := _widths()
	return Vector2(widths.x + PARTED + widths.y, _head() + TALL)


func _draw() -> void:
	var flow: Dictionary = data.flow
	var widths := _widths()
	if only_by_train():
		_draw_by_train(widths)
		return
	var labels := wide("last", 12) + 6.0
	var cars := str(Words.full_cars(flow.amount, flow.car))
	var beside := wide(cars, SIDE) + 3.0 + 14.0 + INSET
	var now := widths.x
	var left := now + (_unfolded * beside if flow.car > 0.0 else 0.0)
	var right := widths.y + _unfolded * labels
	var whole := left + PARTED + right
	var shift := 0.0
	if _unfolded > 0.0:
		var parent := get_parent() as Control
		shift = minf(0.0, parent.size.x - position.x - whole)
		box(Rect2(shift - 3, -3, whole + 6, _head() + TALL + 6), Palette.FACE, 9.0, Palette.BRONZE_LIGHT, 1)
	draw_set_transform(Vector2(shift, 0))
	var top := _head()
	var bottom := top + TALL
	var start := left + PARTED
	var fill: Color = Palette.MET_FILL if flow.met else Palette.MADE_FILL
	var held := bottom - filled(share(flow), bottom)
	var came := bottom - filled(height(flow, flow.last, flow.most), bottom)
	half(Rect2(0, 0, left, bottom), true, false, held, Color(fill, FILL_ALPHA) if flow.met else Color(Palette.CHERRY, FILL_ALPHA) if full(flow) else Color(STOCK, STOCK.a * FILL_ALPHA * 1.4))
	half(Rect2(start, 0, right, bottom), false, true, came, Color(fill, FILL_ALPHA))
	if not flow.met:
		draw_texture_rect(WAREHOUSE, Rect2((now - 10.0) / 2.0, 3, 10, 10), false, Palette.BONE if held < 8.0 else Color(Palette.INK, 0.55))
		write_middle(Vector2(start + right / 2.0, 8), Icons.INDUSTRY, Palette.BONE if came < 8.0 else Color(Palette.INK, 0.55), 10)
	var usual := bottom - bottom * height(flow, flow.average, flow.most)
	for side in [[start, 1.0], [start + right, -1.0]]:
		draw_colored_polygon(PackedVector2Array([Vector2(side[0], usual - 3.5), Vector2(side[0], usual + 3.5), Vector2(side[0] + side[1] * 4.6, usual)]), Palette.BRONZE_DARK)
	_draw_amount(flow.good, flow.amount, Vector2(0, top), now)
	var last := bottom - 11.0
	var first := top + INSET + 5.0
	for line in [["last", flow.last, Palette.INK, last], ["avg", flow.average, Color(Palette.INK, 0.6), (last + first) / 2.0], ["max", flow.most, Palette.BRONZE_DARK, first]]:
		write_right(Vector2(start + right - INSET, line[3]), Words.short_amount(line[1]), line[2], SIDE)
		if _unfolded > 0.0:
			write(Vector2(start + INSET + 4.0, line[3]), line[0], Color(Palette.INK, 0.7 * _unfolded), 12)
	if _unfolded > 0.6 and flow.car > 0.0:
		Goods.draw_wagon(self, Vector2(left - INSET - 14.0, last - 4.0), 14.0)
		write_right(Vector2(left - INSET - 17.0, last), cars, Color(Palette.INK, 0.7), SIDE)
	if data.get("outline") != null:
		_outline(whole, bottom, data.outline)
	if data.get("by_train", 0.0) > 0.0:
		_draw_tag()
	draw_set_transform(Vector2.ZERO)


func _outline(whole: float, bottom: float, colour: Color) -> void:
	var rim := Look.flat(Palette.CLEAR, 8.0, colour, 2)
	draw_style_box(rim, Rect2(-1, -1, whole + 2, bottom + 2))


## A half of a card, rounded at the card's corners only, filled from `level` down.
func half(rect: Rect2, left_end: bool, right_end: bool, level: float, fill: Color) -> void:
	_part(rect, left_end, right_end, 7.0, Palette.BEIGE)
	if level < rect.end.y:
		var part := Rect2(rect.position.x, level, rect.size.x, rect.end.y - level)
		_part(part, left_end, right_end, maxf(7.0 - (level - rect.position.y), 0.0), fill)


func _part(rect: Rect2, left_end: bool, right_end: bool, top_round: float, colour: Color) -> void:
	var made := StyleBoxFlat.new()
	made.bg_color = colour
	var foot := int(minf(7.0, rect.size.y))
	made.corner_radius_top_left = int(top_round) if left_end else 0
	made.corner_radius_bottom_left = foot if left_end else 0
	made.corner_radius_top_right = int(top_round) if right_end else 0
	made.corner_radius_bottom_right = foot if right_end else 0
	draw_style_box(made, rect)


func _draw_amount(good: String, amount: float, at: Vector2, across: float, colour := Palette.INK) -> void:
	Goods.draw_badged(self, good, at + Vector2((across - ICON) / 2.0, 6), ICON)
	write_middle(at + Vector2(across / 2.0, TALL - 12.0), Words.short_amount(amount), colour, MONTH, true)


## A good only the train brings: up to how much of it under its icon, and a train.
func _draw_by_train(widths: Vector2) -> void:
	var bottom := _head() + TALL
	half(Rect2(0, 0, widths.x, bottom), true, false, bottom, Palette.CLEAR)
	half(Rect2(widths.x + PARTED, 0, widths.y, bottom), false, true, bottom, Palette.CLEAR)
	_draw_amount(data.flow.good, data.by_train, Vector2(0, _head()), widths.x)
	write_middle(Vector2(widths.x + PARTED + widths.y / 2.0, bottom / 2.0), Icons.TRAIN, Palette.GUNMETAL, 18)
	if data.get("outline") != null:
		_outline(widths.x + PARTED + widths.y, bottom, data.outline)


## A dark tag on the card's top edge saying how much of the good the train brings on top.
func _draw_tag() -> void:
	var text := "%s +%s" % [Icons.TRAIN, Words.short_amount(data.by_train)]
	box(Rect2(-3, -10, wide(text, 11) + 9.0, 14), Palette.GUNMETAL, 4.0)
	write(Vector2(1.5, -3), text, Palette.BONE, 11)


## The category whose small icon the mouse is on, or what the numbers are. It stands under the card, so that
## the card and those beside it show whole.
func tip_at(where: Vector2) -> Variant:
	set_meta("tip_below", TIP_GAP)
	var flow: Dictionary = data.flow
	var at := where - Vector2((_widths().x - ICON) / 2.0, _head() + 6.0)
	if at.x > ICON and at.x < ICON * 1.4 and at.y >= 0.0 and at.y < ICON:
		var need := Goods.at_place(flow.good, ICON, at)
		if need != flow.good:
			var fits: Array = Words.goods()[need].fits.duplicate()
			fits.sort()
			return "%s\n%s" % [Words.capital(need), ", ".join(fits)]
	return told(flow, _head() > 0.0)


static func told(flow: Dictionary, _goods := true) -> String:
	var lines: Array[String] = [Words.capital(flow.good)]
	if flow.met:
		lines.append_array(need_lines(flow))
	else:
		lines.append_array(held_lines(flow))
		lines.append_array(made_lines(flow))
		lines.append_array(car_line(flow))
	return "\n".join(lines)


static func held_lines(flow: Dictionary) -> Array[String]:
	var cars := Words.full_cars(flow.amount, flow.car)
	var lines: Array[String] = ["%s of %s at the station now%s%d full %s" % [Words.number(flow.amount), Words.number(flow.room), Words.DOT, cars, Words.plural("car", cars)]]
	if full(flow):
		lines.append("All it can hold: more storage lets it gather more")
	return lines


static func made_lines(flow: Dictionary) -> Array[String]:
	if flow.most < SHOWN:
		return ["No building around makes it"]
	return ["%s came last month" % Words.number(flow.last), "%s a month on average over the last %d months" % [Words.number(flow.average), QUARTER],
		"The buildings around could make %s a month" % Words.number(flow.most)]


static func car_line(flow: Dictionary) -> Array[String]:
	return ["A car carries %s" % Words.amount_of(flow.good, flow.car)] if flow.car > 0.0 else []


static func need_lines(flow: Dictionary) -> Array[String]:
	var lines: Array[String] = ["%s is still wanted this month" % Words.number(flow.amount), "%s was still wanted as last month ended" % Words.number(flow.last),
		"%s as a month ended, on average over the last %d months" % [Words.number(flow.average), QUARTER],
		"They want up to %s a month of the station" % Words.number(flow.most)]
	lines.append_array(earns(flow.good))
	return lines


## What a unit delivered for a need earns, good by good.
static func earns(need: String) -> Array[String]:
	var prices: Dictionary = Answers.ask("prices")
	if need in ["passengers", "mail"]:
		return ["Each one getting off earns %s while more are wanted" % Words.dollars(prices[need].freight)]
	var lines: Array[String] = ["Each unit earns its freight; buildings take the most valuable first:"]
	var told_: Array[String] = []
	for good in Words.goods()[need].get("handed_out", [need]):
		told_.append("%s %s" % [good, Words.dollars(prices[good].freight)])
	while not told_.is_empty():
		lines.append("   " + ",  ".join(told_.slice(0, 4)))
		told_ = told_.slice(4)
	return lines
