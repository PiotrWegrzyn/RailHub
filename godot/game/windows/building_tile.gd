## A building on a tile framed in the colour of its rarity, faint once it is gone: {kind, box, gone}
extends "kit/bit.gd"

const Buildings := preload("buildings.gd")


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	size_flags_vertical = Control.SIZE_SHRINK_CENTER


func room() -> Vector2:
	return data.box


func tip_at(_where: Vector2) -> String:
	return data.kind


func _draw() -> void:
	var solid: float = 0.45 if data.get("gone", false) else 1.0
	var colour := Buildings.rarity(data.kind)
	var whole := Rect2(Vector2(2, 2), data.box - Vector2(4, 4))
	draw_style_box(Look.flat(Color(colour, 0.2 * solid), 7.0), whole.grow(2.0))
	draw_style_box(Look.plate(Color("EADFCF"), Color("D9CAB4"), Color(colour, solid), Color(colour.darkened(0.12), solid), 6.0, 2.0, 0.0), whole)
	if not Buildings.kinds().has(data.kind):
		return
	var from := Buildings.region(data.kind)
	var share := minf((whole.size.x - 10.0) / from.size.x, (whole.size.y - 8.0) / from.size.y)
	var shown := from.size * share
	draw_texture_rect_region(Buildings.SHEET, Rect2(Vector2(whole.get_center().x - shown.x / 2.0, whole.end.y - 4.0 - shown.y), shown), from, Color(1, 1, 1, solid))
