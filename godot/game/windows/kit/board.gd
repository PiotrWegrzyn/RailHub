## A board of the windows' furniture holding what is put in it: fluted walnut or cream marble with a
## bronze rim (board.gdshader). `make` says which and how much room is left round what it holds.
extends PanelContainer

const Palette := preload("palette.gd")
const SHADER := preload("board.gdshader")
const WALNUT := preload("../textures/walnut.webp")
const MARBLE := preload("../textures/marble.webp")

static var _white: ImageTexture

var spread := 0.0


static func wood(rounding := 14.0, margin := 10.0, shadow := 0.55) -> PanelContainer:
	return _made(WALNUT, Vector4.ONE * rounding, margin, {
		"rim_width": 1.8, "edge": 1.4, "sunk": 0.3, "shadow": shadow}, 26.0 if shadow > 0.0 else 1.0)


static func page(rounding := 12.0, margin := 14.0) -> PanelContainer:
	return _made(MARBLE, Vector4.ONE * rounding, margin, {
		"rim_width": 2.0, "edge": 0.0, "sunk": 0.16, "shadow": 0.0}, 1.0)


static func _made(grain: Texture2D, radii: Vector4, margin: float, uniforms: Dictionary, reach: float) -> PanelContainer:
	var board: PanelContainer = new()
	board.spread = reach
	var material_ := ShaderMaterial.new()
	material_.shader = SHADER
	material_.set_shader_parameter("grain", grain)
	material_.set_shader_parameter("radii", radii)
	material_.set_shader_parameter("spread", reach)
	for name_ in uniforms:
		material_.set_shader_parameter(name_, uniforms[name_])
	board.material = material_
	board.margins(margin, margin, margin, margin)
	return board


func margins(left: float, top: float, right: float, bottom: float) -> void:
	var room := StyleBoxEmpty.new()
	room.content_margin_left = left
	room.content_margin_top = top
	room.content_margin_right = right
	room.content_margin_bottom = bottom
	add_theme_stylebox_override("panel", room)


## The corners' roundings, from the upper left one round.
func corners(upper_left: float, upper_right: float, lower_right: float, lower_left: float) -> void:
	paint("radii", Vector4(upper_left, upper_right, lower_right, lower_left))


func paint(uniform_name: String, value: Variant) -> void:
	(material as ShaderMaterial).set_shader_parameter(uniform_name, value)


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		paint("size", size)
		queue_redraw()


func _draw() -> void:
	if _white == null:
		var dot := Image.create_empty(4, 4, false, Image.FORMAT_RGBA8)
		dot.fill(Color.WHITE)
		_white = ImageTexture.create_from_image(dot)
	draw_texture_rect(_white, Rect2(-Vector2.ONE * spread, size + Vector2.ONE * 2.0 * spread), false)
