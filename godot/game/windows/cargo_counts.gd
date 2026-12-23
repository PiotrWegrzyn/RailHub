## Goods, or cars of several goods, each as its icons and how many cars of it.
## data: {carries: [{goods, cars}], hint (what the cars are counted for), pointed (called with the good
## under the mouse, or "")}
extends "kit/bit.gd"

const ICON := 18.0
const GAP := 8.0


func _init() -> void:
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_exited.connect(func() -> void: _point(""))


func show_data(given: Variant) -> void:
	var same: bool = data != null and data.carries == given.carries
	data = given
	if not same:
		update_minimum_size()
		queue_redraw()


static func _wide(goods: Array) -> float:
	return Goods.wide(goods[0], ICON) if goods.size() == 1 else ICON


func room() -> Vector2:
	var across := 0.0
	for each in data.carries:
		across += _wide(each.goods) + 2.0 + wide(str(int(each.cars)), Look.SMALL) + GAP
	return Vector2(maxf(across - GAP, wide("no cars")), 22.0)


func _draw() -> void:
	if data.carries.is_empty():
		write(Vector2(0, size.y / 2.0), "no cars", Palette.MUTED)
		return
	var x := 0.0
	for each in data.carries:
		var at := Vector2(x, (size.y - ICON) / 2.0)
		if each.goods.size() == 1:
			Goods.draw_badged(self, each.goods[0], at, ICON)
		else:
			var places: Array[Rect2] = preload("car_chip.gd").parts(each.goods.size(), Rect2(at, Vector2(ICON, ICON)))
			for number in each.goods.size():
				var side := minf(places[number].size.x, places[number].size.y)
				Goods.draw(self, each.goods[number], places[number].get_center() - Vector2.ONE * side / 2.0, side)
		x += _wide(each.goods) + 2.0
		var count := str(int(each.cars))
		write(Vector2(x, size.y / 2.0), count, Palette.MUTED, Look.SMALL)
		x += wide(count, Look.SMALL) + GAP


func _at(where: Vector2) -> Dictionary:
	var x := 0.0
	for each in data.carries:
		var across := _wide(each.goods) + 2.0 + wide(str(int(each.cars)), Look.SMALL)
		if where.x >= x and where.x < x + across:
			return each
		x += across + GAP
	return {}


func tip_at(where: Vector2) -> String:
	var each := _at(where)
	return "" if each.is_empty() else "%s: %s %s" % [" or ".join(each.goods), Words.count(each.cars, "car"), data.get("hint", "")]


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var each := _at(event.position)
		_point(each.goods[0] if not each.is_empty() and each.goods.size() == 1 else "")


func _point(good: String) -> void:
	if data != null and data.has("pointed"):
		data.pointed.call(good)
