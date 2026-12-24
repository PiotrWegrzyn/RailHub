## A list of the search window, drawn as one: a row for each thing found with its icons, its name and its
## numbers at the right. data: {rows: [{key, name, goods, colour, numbers: [[text, colour], ...], off, tip}],
## picked, press (called with the key of the row clicked), icons_after (they stand after the names), number (how wide
## the column of each number is)}
extends "kit/bit.gd"

const Sound := preload("kit/sound.gd")
const Rows := preload("kit/rows.gd")

const TALL := 27.0
const ICON := 20.0
const NUMBER := 66.0

var _over := -1


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_exited.connect(func() -> void: _point(-1))


func room() -> Vector2:
	return Vector2(200, TALL * data.rows.size())


func show_data(given: Variant) -> void:
	if data != null and data.rows == given.rows and data.picked == given.picked:
		data = given
		return
	data = given
	update_minimum_size()
	queue_redraw()


func _draw() -> void:
	var most_icons := 0
	for row in data.rows:
		most_icons = maxi(most_icons, row.goods.size())
	var slot := ICON + Goods.GAP + ICON * Goods.BADGE + 2.0
	var column: float = data.get("number", NUMBER)
	for number: int in data.rows.size():
		var row: Dictionary = data.rows[number]
		var y := number * TALL
		var whole := Rect2(0, y, size.x, TALL)
		if row.key == data.picked:
			box(whole.grow_individual(0, -1, 0, -1), Palette.BEIGE, 6.0)
		elif number == _over and not row.off:
			box(whole.grow_individual(0, -1, 0, -1), Color(Palette.BEIGE, 0.5), 6.0)
		var middle := y + TALL / 2.0
		var after: bool = data.get("icons_after", false)
		var first: float = size.x - 8.0 - column * row.numbers.size() - row.goods.size() * slot if after else 5.0
		for at in row.goods.size():
			Goods.draw_badged(self, row.goods[at], Vector2(first + at * slot, middle - ICON / 2.0), ICON, 0.45 if row.off else 1.0)
		var left := 9.0 + (0.0 if after else most_icons * slot)
		var right := size.x - 8.0
		for at in range(row.numbers.size() - 1, -1, -1):
			write_right(Vector2(right, middle), row.numbers[at][0], row.numbers[at][1])
			right -= column
		write(Vector2(left, middle), cut(row.name, right + column - left - 40.0), Color(row.colour, 0.5) if row.off else row.colour)


func _row_at(where: Vector2) -> int:
	var number := int(where.y / TALL)
	return number if where.y >= 0.0 and number < data.rows.size() else -1


func tip_at(where: Vector2) -> String:
	var number := _row_at(where)
	return "" if number < 0 else data.rows[number].tip


func _point(at: int) -> void:
	if at == _over:
		return
	_over = at
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if at >= 0 and not data.rows[at].off else Control.CURSOR_ARROW
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_point(_row_at(event.position))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var number := _row_at(event.position)
		if number >= 0 and not data.rows[number].off:
			Sound.play("press")
			data.press.call(data.rows[number].key)
			Rows.acted()
			accept_event()
