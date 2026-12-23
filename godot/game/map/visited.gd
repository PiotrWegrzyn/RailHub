class_name MapVisited
extends Node2D
## An arrow bobbing over the cell the player was taken to, so that it is found among all those outlined.

const PAINT := Color(0.3, 0.95, 1.0, 1.0)
## How far over the middle of its cell its tip hangs, as a share of a cell, and how far it bobs, in points.
const LIFT := 0.55
const BOBS := 10.0
const HALF := 10.0
const TALL := 16.0

var view: GameView
var cell: Variant = null:
	set(to):
		cell = to
		queue_redraw()


func _process(_delta: float) -> void:
	if cell != null:
		queue_redraw()


func _draw() -> void:
	if cell == null:
		return
	var up := view.dots() / view.density() * Core.METRES * LIFT + BOBS * (0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.006))
	var tip := view.unproject_position(Core.place(cell)) - Vector2(0.0, up)
	draw_colored_polygon([tip, tip + Vector2(-HALF, -TALL), tip + Vector2(HALF, -TALL)], PAINT)
