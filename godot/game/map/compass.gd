class_name MapCompass
extends Control
## Which way north is, in the top right corner of the map under the bar.

const Look := preload("res://game/windows/kit/look.gd")
const FROM_CORNER := Vector2(36.0, 80.0)
const LONG := 14.0
const HEAD := Vector2(7.0, 5.0)
const LETTER_AT := 25.0
const SIZE := Look.BODY
const PAINT := Color(1.0, 1.0, 1.0, 0.85)

var view: GameView
var _font := Look.regular()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var at := Vector2(size.x - FROM_CORNER.x, FROM_CORNER.y)
	var north := -view.onto_window().y.normalized()
	var side := north.orthogonal()
	var tip := at + north * LONG
	draw_line(at - north * LONG, tip - north * HEAD.x, PAINT, 2.0, true)
	draw_colored_polygon([tip, tip - north * HEAD.x + side * HEAD.y, tip - north * HEAD.x - side * HEAD.y], PAINT)
	var room := _font.get_string_size("N", HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE)
	draw_string(_font, at + north * LETTER_AT + Vector2(-room.x / 2.0, SIZE * 0.35), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE, PAINT)
