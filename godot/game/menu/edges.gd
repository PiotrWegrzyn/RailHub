## The edges of the screen fading softly into the dark, over what runs behind the main menu.
extends Control

const DARK := Color(0.065, 0.05, 0.04, 0.55)
## How far in from each edge, as a share of the screen.
const REACH := 0.18


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func _draw() -> void:
	var clear := Color(DARK, 0.0)
	var corners: Array[Vector2] = [Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)]
	for side in 4:
		var from := corners[side]
		var to := corners[(side + 1) % 4]
		var inward := (corners[(side + 2) % 4] - to) * REACH
		draw_polygon(PackedVector2Array([from, to, to + inward, from + inward]), PackedColorArray([DARK, DARK, clear, clear]))
