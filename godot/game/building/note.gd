extends CanvasLayer
## The note beside the pointer: what the tool in hand would cost there, what must move for it, or why not.

const Look := preload("res://game/windows/kit/look.gd")
const Palette := preload("res://game/windows/kit/palette.gd")
const AWAY := Vector2(20, 18)
const EDGE := 8.0
const WIDEST := 600.0

var _plate := PanelContainer.new()
var _text := Label.new()


func _ready() -> void:
	# over the windows, whose edges it may reach
	layer = 12
	var board := StyleBoxFlat.new()
	board.bg_color = Color(Palette.WALNUT, 0.94)
	board.border_color = Palette.BRONZE
	board.set_border_width_all(1)
	board.set_corner_radius_all(5)
	board.content_margin_left = 10
	board.content_margin_right = 10
	board.content_margin_top = 5
	board.content_margin_bottom = 6
	_plate.add_theme_stylebox_override("panel", board)
	_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_text.add_theme_font_override("font", Look.regular())
	_text.add_theme_font_size_override("font_size", Look.BODY)
	_plate.add_child(_text)
	add_child(_plate)
	_plate.hide()


func say(text: String, wrong := false) -> void:
	if text == _text.text and _plate.visible:
		return
	_text.text = text
	_text.add_theme_color_override("font_color", Color("F2B5A6") if wrong else Palette.BONE)
	_text.autowrap_mode = TextServer.AUTOWRAP_OFF
	_text.custom_minimum_size.x = 0.0
	if _text.get_combined_minimum_size().x > WIDEST:
		_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_text.custom_minimum_size.x = WIDEST
	_plate.reset_size()


## Puts it beside a point of the window, on whichever side it fits; away for INF.
func stand(at: Vector2) -> void:
	_plate.visible = at.is_finite() and _text.text != ""
	if not _plate.visible:
		return
	var frame := get_viewport().get_visible_rect().size
	var room := _plate.get_combined_minimum_size()
	var to := at + AWAY
	if to.x + room.x > frame.x - EDGE:
		to.x = at.x - AWAY.x - room.x
	if to.y + room.y > frame.y - EDGE:
		to.y = at.y - AWAY.y - room.y
	_plate.position = to.round()
