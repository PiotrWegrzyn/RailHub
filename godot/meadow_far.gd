extends Node2D
## One patch of the meadow's tufts, of its tall grass or of its flowers, photographed as the camera sees it, for the ground to
## draw from afar: how light they are, how dry and what covers the ground, each by its own number. Those that grow in most
## places lie on top, or what does not grow at a spot would leave a hole in what does.

const PATCH := 64.0
const CARD := 1.6
const TUFTS := Vector2i(8, 6)
const FLOWERS := Vector2i(8, 4)

var sown := []
var flowers := false
var pitch := 0.0


## `kinds` are the first and the last square of the sheets, one behind the other, that are drawn.
func lay(what: Array, kinds: Vector2i, down: float) -> void:
	sown = what.filter(func(one: Array) -> bool: return one[2] >= kinds.x and one[2] < kinds.y)
	sown.sort_custom(func(a: Array, b: Array) -> bool: return a[1] > b[1])
	flowers = kinds.x >= TUFTS.x * TUFTS.y
	pitch = down
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/meadow_far.gdshader")
	mat.set_shader_parameter("flowers", flowers)
	material = mat


func _draw() -> void:
	var px := Vector2(get_viewport_rect().size)
	var grown := Vector2(px.x / PATCH, px.y / (PATCH * sin(pitch)))
	var sheet: Texture2D = load("res://textures/meadow_flowers.png") if flowers else load("res://textures/meadow_tufts.png")
	var many := FLOWERS if flowers else TUFTS
	var square := Vector2(sheet.get_size()) / Vector2(many)
	var root := Vector2(0.5, 0.64) if flowers else Vector2(0.47, 0.73)
	for one: Array in sown:
		var cell: int = one[2] - (TUFTS.x * TUFTS.y if flowers else 0)
		var from := Vector2(cell % many.x, many.y - 1 - cell / many.x) * square
		var card: Vector2 = grown * CARD * float(one[3])
		var at := Vector2(one[0].x * px.x, one[0].y * px.y) / PATCH - root * card
		for dx in [-1, 0, 1]:
			for dy in [-1, 0, 1]:
				var box := Rect2(at + Vector2(dx, dy) * px, card)
				if box.intersects(Rect2(Vector2.ZERO, px)):
					draw_texture_rect_region(sheet, box, Rect2(from, square).grow(-0.5), Color(one[1], 1.0, 1.0))
