## A small thing of the kit drawn by hand from what `show_data` last gave it. A kind of it extends
## this, says how big it is in `room` and draws itself in `_draw`.
extends Control

const Palette := preload("palette.gd")
const Look := preload("look.gd")
const Icons := preload("icons.gd")
const Words := preload("words.gd")
const Goods := preload("goods.gd")

var data: Variant


func show_data(given: Variant) -> void:
	if data != null and typeof(data) == typeof(given) and data == given:
		return
	data = given
	update_minimum_size()
	queue_redraw()


func room() -> Vector2:
	return Vector2.ZERO


func _get_minimum_size() -> Vector2:
	return Vector2.ZERO if data == null else room()


## How wide a line of text is.
static func wide(text: String, size_ := Look.BODY, heavy := false) -> float:
	return (Look.bold() if heavy else Look.regular()).get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x


## A line of text starting at `at`, which is the middle of its height.
func write(at: Vector2, text: String, colour := Palette.INK, size_ := Look.BODY, heavy := false) -> void:
	var font := Look.bold() if heavy else Look.regular()
	var base := at.y + under_middle(text, font, size_)
	draw_string(font, Vector2(at.x, roundf(base)), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, colour)


## How far under the middle of its height the line stands that a text is written on; an icon by itself is centred.
static func under_middle(text: String, font: Font, size_: int) -> float:
	if text.length() == 1 and text.unicode_at(0) >= Icons.FIRST:
		return size_ * Icons.MIDDLE
	return (font.get_ascent(size_) - font.get_descent(size_)) / 2.0


func write_middle(at: Vector2, text: String, colour := Palette.INK, size_ := Look.BODY, heavy := false) -> void:
	write(Vector2(at.x - wide(text, size_, heavy) / 2.0, at.y), text, colour, size_, heavy)


func write_right(at: Vector2, text: String, colour := Palette.INK, size_ := Look.BODY, heavy := false) -> void:
	write(Vector2(at.x - wide(text, size_, heavy), at.y), text, colour, size_, heavy)


## The text as it fits in `most`: whole, or cut short with dots.
static func cut(text: String, most: float, size_ := Look.BODY, heavy := false) -> String:
	if wide(text, size_, heavy) <= most:
		return text
	while text.length() > 1 and wide(text + "…", size_, heavy) > most:
		text = text.left(-1)
	return text.strip_edges(false) + "…"


func box(rect: Rect2, colour: Color, rounding := 5.0, rim := Palette.CLEAR, rim_width := 0) -> void:
	draw_style_box(Look.flat(colour, rounding, rim, rim_width), rect)


func disc(centre: Vector2, radius: float, colour: Color) -> void:
	draw_circle(centre, radius, colour, true, -1.0, true)


func ring(centre: Vector2, radius: float, colour: Color, width := 1.0) -> void:
	draw_circle(centre, radius, colour, false, width, true)
