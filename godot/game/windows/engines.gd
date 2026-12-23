## What the windows know of every engine (data/engines.json, written by tools/godot/window_engines.py) and
## its picture in each of its looks.
extends RefCounted

const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Bit := preload("kit/bit.gd")

const GROUND := Color("EADFCF")
## The frame round an engine's picture, by its train's category; normal trains have none.
const CATEGORIES := {"express": Color(0.8, 0.26, 0.2), "local": Color(0.3, 0.52, 0.8), "cargo": Color(0.72, 0.49, 0.2)}

static var _told: Dictionary = {}
## The pictures shown so far, held here as a picture only drawn would go once its drawing is done.
static var _pictures: Dictionary = {}


static func told() -> Dictionary:
	if _told.is_empty():
		_told = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/engines.json"))
	return _told


static func of(engine: String) -> Dictionary:
	return told().engines[engine]


static func title(engine: String) -> String:
	return of(engine).title


static func picture(engine: String, look := 0) -> Texture2D:
	var looks: Array = of(engine).looks
	var name: String = looks[clampi(look, 0, looks.size() - 1)].picture
	if not _pictures.has(name):
		_pictures[name] = load("res://game/windows/engines/%s.webp" % name)
	return _pictures[name]



## Draws an engine fitted into a box on a pale ground, framed in its category's colour.
static func draw(on: Control, engine: String, look: int, box: Rect2, category := "") -> void:
	var framed := CATEGORIES.has(category)
	on.draw_style_box(Look.flat(GROUND, 5.0, CATEGORIES.get(category, Color("CDBCA3")), 2 if framed else 1), box)
	var shown := picture(engine, look)
	var room := box.size - Vector2(8, 6)
	var grown := minf(room.x / shown.get_width(), room.y / shown.get_height())
	var size := shown.get_size() * grown
	on.draw_texture_rect(shown, Rect2(box.get_center() - size / 2.0, size), false)


## An engine's picture in the line: {engine, look, category, box}
class Picture extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func room() -> Vector2:
		return data.box

	func _draw() -> void:
		load("res://game/windows/engines.gd").draw(self, data.engine, data.get("look", 0), Rect2((size - data.box) / 2.0, data.box), data.get("category", ""))
