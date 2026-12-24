class_name MapNames
extends Control
## The names over the map: every station's on a dark tag above it, and close up those of buildings that
## have no model yet.

const Look := preload("res://game/windows/kit/look.gd")

const TAG := Color(0.08, 0.07, 0.06, 0.72)
const INK := Color(0.93, 0.89, 0.82)
const SIZE := Look.BODY
const KIND_SIZE := Look.SMALL
const ROOM := 6.0
const ROUNDING := 5
const KIND_TALL := KIND_SIZE + ROOM
## From how many points a metre buildings show their names, and stations theirs.
const KINDS_FROM := 1.9
const STATIONS_FROM := 0.12

var view: GameView
var stations: MapStations
var buildings: MapBuildings
var land: MapLand
var _font := Look.regular()
var _plate := StyleBoxFlat.new()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_plate.set_corner_radius_all(ROUNDING)


## No name runs into another: stations have theirs first, the bigger before the smaller.
func _draw() -> void:
	var dots := view.dots() / view.density()
	var frame := get_viewport_rect().grow(60.0)
	var taken: Array[Rect2] = []
	if dots > STATIONS_FROM:
		var all: Array = stations.places.values()
		all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.level > b.level)
		for one: Dictionary in all:
			var at := view.unproject_position(one.at + Vector3(0, 26.0, 0))
			if frame.has_point(at):
				_tag(one.name, at, SIZE if dots > 0.6 else SIZE - 2, TAG, taken)
	if dots > KINDS_FROM:
		for named: Dictionary in [stations.named, buildings.named]:
			for cell: Vector2i in named:
				for one: Array in named[cell]:
					var at := view.unproject_position(one[1])
					if frame.has_point(at):
						_tag(one[0], at, KIND_SIZE, Color(TAG, 0.55), taken)


func _tag(text: String, foot: Vector2, size_: int, back: Color, taken: Array[Rect2]) -> void:
	var wide := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x
	var box := Rect2((foot - Vector2(wide / 2.0 + ROOM, size_ + ROOM)).round(), Vector2(roundf(wide) + 2.0 * ROOM, size_ + ROOM))
	for other in taken:
		if other.intersects(box):
			return
	taken.append(box)
	_plate.bg_color = back
	draw_style_box(_plate, box)
	draw_string(_font, box.position + Vector2(ROOM, roundf(ROOM / 2.0 + _font.get_ascent(size_))), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, INK)
