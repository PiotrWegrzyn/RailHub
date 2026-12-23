## A car as a small upright chip with its good's icon, or those of a car of several goods, each in its part.
## A car a train pulls is filled from the bottom by its load, or paler by how much of the good it waits for
## has gathered. Over it a lock tells whether the train waits for it to fill, over that a plus adds another
## like it, and under it stands a caption, its tonnes.
##
## data: {goods, load, capacity, gathering, caption, dining, empty,
##   lock (null for none, else whether it is shut), lock_tip, locks (called with the new state),
##   copy (called for another car like it), hit (called with the good clicked), good (the car's one good),
##   drag (what it is while dragged), says (beside the mouse then), drops (whether something dragged may be
##   dropped on it), pointed (called with the good under the mouse, or ""), dropped (called with that and whether it fell on the right half), tip}
extends "kit/bit.gd"

const Rows := preload("kit/rows.gd")
const Sound := preload("kit/sound.gd")

const CHIP := Vector2(27, 31)
const LOCK := 15.0
const COPY := 14.0
const CAPTION := 13.0
const EMPTY := Color("DCCFBC")
const LOADED := Color("A9845C")
const EDGE := Color("8A7357")

var _over := ""
var _down := ""
## Which side of the chip what is dragged over it would go to: -1 its left, 1 its right, 2 into it.
var _would := 0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	size_flags_vertical = Control.SIZE_SHRINK_END
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_exited.connect(func() -> void:
		_hover("")
		if data.has("pointed"):
			data.pointed.call(""))


func show_data(given: Variant) -> void:
	# The functions are made anew each time and alike all along.
	var looks: Dictionary = given.duplicate()
	for each in looks.keys():
		if looks[each] is Callable:
			looks[each] = true
	if data != null and get_meta("looks", {}) == looks:
		data = given
		return
	set_meta("looks", looks)
	# the good under the mouse may go with the car a click took off
	if data != null and data.has("pointed") and not given.has("pointed"):
		data.pointed.call("")
	data = given
	update_minimum_size()
	queue_redraw()


func _top() -> float:
	return (LOCK if data.has("lock") else 0.0) + (COPY if data.has("copies") else 0.0)


func room() -> Vector2:
	return Vector2(CHIP.x, _top() + CHIP.y + (CAPTION if data.has("caption") else 0.0))


func _chip() -> Rect2:
	return Rect2(Vector2(0, _top()), CHIP)


## Where each good of a car of several lies: the first in the upper half, the others beside each other below.
static func parts(goods: int, box_: Rect2) -> Array[Rect2]:
	if goods < 2:
		return [box_]
	var half := Vector2(box_.size.x, box_.size.y / 2.0)
	var foot := box_.position + Vector2(0, half.y)
	if goods == 2:
		return [Rect2(box_.position, half), Rect2(foot, half)]
	var part := Vector2(half.x / 2.0, half.y)
	return [Rect2(box_.position, half), Rect2(foot, part), Rect2(foot + Vector2(part.x, 0), part)]


func _draw() -> void:
	var chip := _chip()
	if data.get("empty", false):
		box(chip, Color(Palette.TRACK, 0.7), 4.0, Color("CDBCA3"), 1)
	else:
		_draw_car(chip)
	if _would == 2:
		box(chip.grow(1.0), Palette.CLEAR, 5.0, Palette.BRONZE_DARK, 3)
	elif _would != 0:
		var x := chip.end.x + 2.0 if _would > 0 else -2.0
		draw_line(Vector2(x, chip.position.y - 2), Vector2(x, chip.end.y + 2), Palette.BRONZE_DARK, 3.0)
	if data.get("lock") != null:
		_draw_lock(Vector2(CHIP.x / 2.0, chip.position.y - LOCK / 2.0 - 1.0))
	if data.has("copy"):
		var middle := Vector2(CHIP.x / 2.0, COPY / 2.0)
		if _over == "copy":
			disc(middle, COPY / 2.0, Palette.BRONZE)
		write_middle(middle, Icons.PLUS, Palette.GUNMETAL if _over == "copy" else Color(Palette.MUTED, 0.8), 11)
	if data.has("caption"):
		write_middle(Vector2(CHIP.x / 2.0, chip.end.y + CAPTION / 2.0 + 0.5), data.caption, Palette.MUTED, 10)


func _draw_car(chip: Rect2) -> void:
	box(chip, EMPTY, 4.0)
	var goods: Array = data.get("goods", [])
	var gathering: bool = data.get("gathering", false)
	var share := clampf(float(data.get("load", 0.0)) / maxf(float(data.get("capacity", 0.0)), 1e-6), 0.0, 1.0) if data.has("load") else 0.0
	if share > 0.0:
		var level := chip.end.y - chip.size.y * share
		var fill := Look.flat(Color(LOADED, 0.45 if gathering else 1.0), 4.0)
		if share < 0.95:
			fill.corner_radius_top_left = 0
			fill.corner_radius_top_right = 0
		draw_style_box(fill, Rect2(0, level, chip.size.x, chip.end.y - level))
		if gathering:
			draw_line(Vector2(0, level), Vector2(chip.size.x, level), LOADED, 1.5)
	if data.get("dining", false):
		write_middle(chip.get_center(), Icons.COFFEE, Palette.INK, 15)
	elif goods.size() > 1:
		var places := parts(goods.size(), chip)
		for number in goods.size():
			if _over == goods[number] and data.has("hit"):
				box(places[number], Color(Palette.BRONZE, 0.35), 3.0)
			var side := minf(places[number].size.x, places[number].size.y) - 1.0
			Goods.draw(self, goods[number], places[number].get_center() - Vector2.ONE * side / 2.0, side)
	elif gathering:
		Goods.draw(self, goods[0], Vector2((chip.size.x - 16.0) / 2.0, chip.position.y + 1.0), 16.0)
		write_middle(Vector2(chip.size.x / 2.0, chip.end.y - 7.0), str(mini(roundi(data.load), ceili(data.capacity) - 1)), Palette.INK, 11, true)
	elif not goods.is_empty():
		var badges := Goods.badges(goods[0])
		var icon := 20.0
		for number in badges.size():
			Goods.draw(self, badges[number], Vector2(chip.size.x / 2.0 - badges.size() * 4.5 + number * 9.0, chip.position.y + 1.0), 8.0)
		Goods.draw(self, goods[0], Vector2((chip.size.x - icon) / 2.0, chip.end.y - icon - 1.5), icon)
	box(chip, Palette.CLEAR, 4.0, Palette.BRONZE if _over not in ["", "lock", "copy"] else EDGE, 2 if _over not in ["", "lock", "copy"] else 1)


func _draw_lock(at: Vector2) -> void:
	var lit: bool = _over == "lock" and data.has("locks")
	if data.lock:
		disc(at, LOCK / 2.0, Palette.BRONZE_DARK)
		disc(at, LOCK / 2.0 - 1.3, Palette.BRONZE_LIGHT if lit else Palette.BRONZE)
		write_middle(at, Icons.LOCK, Palette.GUNMETAL, 10)
	else:
		write_middle(at, Icons.UNLOCK, Palette.BRONZE_DARK if lit else Color(Palette.MUTED, 0.7), 12)


## What of it lies under the mouse: the plus, the lock, or the car or one of its goods.
func _at(where: Vector2) -> String:
	var top := _top()
	if where.y < top:
		return "copy" if data.has("copies") and where.y < COPY else "lock"
	if where.y > top + CHIP.y:
		return ""
	var goods: Array = data.get("goods", [])
	if goods.size() > 1:
		var places := parts(goods.size(), _chip())
		for number in goods.size():
			if places[number].has_point(where):
				return goods[number]
	return "car"


func _hover(what: String) -> void:
	if what != _over:
		_over = what
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if _can(what) else Control.CURSOR_ARROW
		queue_redraw()


func _can(what: String) -> bool:
	return data != null and what != "" and data.has({"copy": "copy", "lock": "locks"}.get(what, "hit"))


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover(_at(event.position))
		if data.has("pointed") and not data.goods.is_empty():
			data.pointed.call(data.goods[0] if _over in ["car", "lock", "copy", ""] else _over)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_down = _at(event.position)
		elif _down != "" and _down == _at(event.position) and _can(_down):
			Sound.play("press")
			match _down:
				"copy": data.copy.call()
				"lock": data.locks.call(not data.lock)
				_: data.hit.call(_down)
			_down = ""
			Rows.acted()
		if _can(_at(event.position)):
			accept_event()


func tip_at(where: Vector2) -> Variant:
	match _at(where):
		"copy": return "Add another car like this one" if data.has("copy") else ""
		"lock": return data.get("lock_tip", "The train waits here for this car to fill" if data.get("lock") else "")
		"": return ""
	return data.get("tip", "")


func _get_drag_data(_where: Vector2) -> Variant:
	if not data.has("drag"):
		return null
	_down = ""
	set_drag_preview(preview(data.goods, data.says))
	return data.drag


## What is seen beside the mouse while something is dragged: its goods' icons and what to do with it.
static func preview(goods: Array, says: String) -> Control:
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", Look.plate(Color("FDFAF5"), Color("F6F0E6"), Color("B98D5F"), Color("8F6A45"), 8.0, 1.4, 0.5, Vector2(8, 5)))
	card.position = Vector2(12, 12)
	var ui := Rows.of(HBoxContainer.new())
	card.add_child(ui.box)
	for good in goods:
		ui.good(good, 20.0)
	ui.text(says)
	ui.done()
	var holder := Control.new()
	holder.theme = Look.theme()
	holder.z_index = 50
	holder.add_child(card)
	return holder


func _can_drop_data(where: Vector2, dragged: Variant) -> bool:
	var may: bool = data.has("drops") and data.drops.call(dragged)
	var would := 0
	if may:
		would = 2 if dragged.has("good") else 1 if where.x > CHIP.x / 2.0 else -1
	if would != _would:
		_would = would
		queue_redraw()
	return may


func _drop_data(where: Vector2, dragged: Variant) -> void:
	_would = 0
	queue_redraw()
	data.dropped.call(dragged, where.x > CHIP.x / 2.0)
	Rows.acted()


func _notification(what: int) -> void:
	if _would != 0 and (what == NOTIFICATION_DRAG_END or what == NOTIFICATION_MOUSE_EXIT):
		_would = 0
		queue_redraw()
