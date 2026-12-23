extends Node2D
## One patch of the meadow's tufts, or of its flowers, photographed as the camera sees it, for the ground to draw from
## afar: how light they are, how dry and what covers the ground, each by its own number, the tall grass in seed by half of
## it over a half.

const PATCH := 64.0
const CARD := 1.6
const TUFTS := Vector2i(8, 6)
const FLOWERS := Vector2i(8, 4)
const SHORT := 24

var sown := []
var flowers := false
var pitch := 0.0


func lay(what: Array, bloom: bool, down: float) -> void:
	sown = what
	flowers = bloom
	pitch = down
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/meadow_far.gdshader")
	mat.set_shader_parameter("flowers", bloom)
	material = mat


func _draw() -> void:
	var px := Vector2(get_viewport_rect().size)
	var grown := Vector2(px.x / PATCH, px.y / (PATCH * sin(pitch)))
	var sheet: Texture2D = load("res://textures/meadow_flowers.png") if flowers else load("res://textures/meadow_tufts.png")
	var many := FLOWERS if flowers else TUFTS
	var square := Vector2(sheet.get_size()) / Vector2(many)
	var root := Vector2(0.5, 0.64) if flowers else Vector2(0.47, 0.73)
	for one: Array in sown:
		var cell: int = one[2] - TUFTS.x * TUFTS.y
		if flowers != (cell >= 0):
			continue
		if not flowers:
			cell = one[2]
		var own: float = one[1] if flowers else 0.49 * one[1] + (0.0 if cell < SHORT else 0.5)
		var from := Vector2(cell % many.x, many.y - 1 - cell / many.x) * square
		var card: Vector2 = grown * CARD * float(one[3])
		var at := Vector2(one[0].x * px.x, one[0].y * px.y) / PATCH - root * card
		for dx in [-1, 0, 1]:
			for dy in [-1, 0, 1]:
				var box := Rect2(at + Vector2(dx, dy) * px, card)
				if box.intersects(Rect2(Vector2.ZERO, px)):
					draw_texture_rect_region(sheet, box, Rect2(from, square).grow(-0.5), Color(own, 1.0, 1.0))
