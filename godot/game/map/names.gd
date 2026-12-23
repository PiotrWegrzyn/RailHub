class_name MapNames
extends Control
## The names over the map: every station's on a dark tag above it, and close up those of buildings that
## have no model yet.

const TAG := Color(0.10, 0.09, 0.08, 0.78)
const INK := Color(0.96, 0.92, 0.85)
const SIZE := 14
const KIND_SIZE := 12
const ROOM := 8.0
const KIND_TALL := KIND_SIZE + ROOM
## From how many points a metre buildings show their names, and stations theirs.
const KINDS_FROM := 1.9
const STATIONS_FROM := 0.12

var view: GameView
var stations: MapStations
var buildings: MapBuildings
var land: MapLand
var _font: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var path := "res://fonts/Bitter-Bold.ttf"
	_font = load(path)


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
	var box := Rect2((foot - Vector2(wide / 2.0 + 6.0, size_ + ROOM)).round(), Vector2(roundf(wide) + 12.0, size_ + ROOM))
	for other in taken:
		if other.intersects(box):
			return
	taken.append(box)
	draw_rect(box, back)
	draw_string(_font, box.position + Vector2(6.0, size_ + 2.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, INK)
