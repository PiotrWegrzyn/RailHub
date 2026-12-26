class_name MapSquares
extends MeshInstance3D
## On a map of squares: the roads of towns along the sides of their cells and the lines of the squares, one sheet
## over the whole map (squares.gdshader). Nothing on a map of hexagons.

const PAINT: Shader = preload("res://game/map/squares.gdshader")
## How far over the ground it lies, in metres.
const UP := 0.035

var _paint := ShaderMaterial.new()


static func on_squares() -> bool:
	return Core.land().grid.kind == "square"


func _init() -> void:
	_paint.shader = PAINT
	_paint.render_priority = -3
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sheet := PlaneMesh.new()
	sheet.size = Vector2.ONE
	mesh = sheet
	material_override = _paint


## How strongly the lines round every cell show beside those of the small squares, while any do.
const BIG_LINES := 0.5


## Shows the lines of the small squares everywhere, so strongly, and those round every cell with them: none for 0, as
## the open land lies whole while nothing is being built.
func show_small(strength: float) -> void:
	_paint.set_shader_parameter("small_lines", strength)
	_paint.set_shader_parameter("big_lines", BIG_LINES if strength > 0.0 else 0.0)


## Reads where roads run now and what is land.
func read() -> void:
	visible = on_squares()
	if not visible:
		return
	var grid: Dictionary = Core.land().grid
	var cols := int(grid.cols)
	var rows := int(grid.rows)
	var roads: PackedInt32Array = PackedInt32Array(Core.ask("blocks").roads)
	var terrain: PackedInt32Array = PackedInt32Array(Core.land().layers.terrain)
	var locked: Variant = Core.land().get("locked")
	var dots := PackedByteArray()
	dots.resize(cols * rows * 4)
	for i in cols * rows:
		dots[4 * i] = roads[i] * 51
		dots[4 * i + 1] = 255 if terrain[i] == 0 else 0
		dots[4 * i + 2] = 0 if locked != null and not locked.is_empty() and locked[i] != 0 else 255
		dots[4 * i + 3] = 255
	_paint.set_shader_parameter("cells", ImageTexture.create_from_image(Image.create_from_data(cols, rows, false, Image.FORMAT_RGBA8, dots)))
	_paint.set_shader_parameter("size", Vector2i(cols, rows))
	_paint.set_shader_parameter("metres", Core.METRES)
	var across := Vector2(cols, rows) * Core.METRES
	scale = Vector3(across.x, 1.0, across.y)
	position = Vector3(across.x / 2.0, UP, across.y / 2.0)
