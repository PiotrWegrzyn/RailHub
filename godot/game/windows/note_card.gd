## A card telling what happened: a month's changes near the stations, each with a picture of the building on
## a tile framed in the colour of its rarity, or a piece of news. (notes.gd)
extends Control

const Board := preload("kit/board.gd")
const Bit := preload("kit/bit.gd")
const Icons := preload("kit/icons.gd")
const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Words := preload("kit/words.gd")
const Sound := preload("kit/sound.gd")
const BuildingTile := preload("building_tile.gd")

signal pressed
signal dismissed

const TILE := Vector2(70, 54)
const ROWS := 2
const ROW := 58.0
const REST := 18.0
const NEWS := 52.0
const CROSS := 22.0

var note: Dictionary
var _rows: Array = []
var _face: Control
var _open := false
var _way: Tween
var _to := Vector2(INF, INF)


## A month's rows, a station each; stations that saw the same buildings change share one. Each pictures one
## kind, one built before one pulled down, and counts the others.
static func rows_of(told: Dictionary) -> Array:
	var near := {}
	for station in told.stations:
		var kinds: Array = station.changes.keys().filter(func(kind: String) -> bool: return station.changes[kind] > 0)
		kinds += station.changes.keys().filter(func(kind: String) -> bool: return station.changes[kind] < 0)
		var key := str([kinds, station.changes, station.cells])
		if not near.has(key):
			near[key] = {"names": [], "kind": kinds[0], "count": int(station.changes[kinds[0]]), "others": kinds.size() - 1}
		near[key].names.append(station.name)
	return near.values()


static func tall_of(note_: Dictionary) -> float:
	if note_.kind != "month":
		return NEWS
	var rows := rows_of(note_.told).size()
	return 8.0 + ROW * mini(rows, ROWS) + (REST if rows > ROWS else 0.0)


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	mouse_default_cursor_shape = CURSOR_POINTING_HAND
	set_meta("tip", "Click to see what changed; right click to dismiss")
	var wood := Board.wood(9.0, 0.0, 0.5)
	wood.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	wood.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(wood)
	if note.kind == "month":
		_rows = rows_of(note.told)
	for number in mini(_rows.size(), ROWS):
		var tile := BuildingTile.new()
		tile.mouse_filter = MOUSE_FILTER_IGNORE
		tile.show_data({"kind": _rows[number].kind, "box": TILE, "gone": _rows[number].count < 0})
		tile.position = Vector2(12, 6 + number * ROW)
		tile.size = TILE
		add_child(tile)
	_face = Face.new()
	_face.card = self
	_face.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_face.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_face)
	var cross := Button.new()
	cross.theme_type_variation = "Round"
	cross.text = Icons.TIMES
	cross.focus_mode = FOCUS_NONE
	cross.add_theme_font_size_override("font_size", 11)
	cross.mouse_default_cursor_shape = CURSOR_POINTING_HAND
	cross.set_meta("tip", "Take this card away")
	for look in ["normal", "hover", "pressed"]:
		var plate: StyleBox = get_theme_stylebox(look, "Round").duplicate()
		plate.set_content_margin_all(0.0)
		cross.add_theme_stylebox_override(look, plate)
	cross.size = Vector2(CROSS, CROSS)
	cross.position = Vector2(size.x - CROSS - 6.0, 6.0)
	cross.pressed.connect(func() -> void:
		Sound.play("close")
		dismissed.emit())
	add_child(cross)
	for change in [mouse_entered, mouse_exited]:
		change.connect(_face.queue_redraw)


func show_open(open: bool) -> void:
	_open = open
	if _face != null:
		_face.queue_redraw()


func go_to(at: Vector2, seconds: float) -> void:
	if at == _to:
		return
	_to = at
	if _way != null:
		_way.kill()
	if seconds <= 0.0:
		position = at
		return
	_way = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_way.tween_property(self, "position", at, seconds)


func leave() -> void:
	if get_parent() != null and get_parent().stage.still:
		queue_free()
		return
	mouse_filter = MOUSE_FILTER_IGNORE
	var way := create_tween()
	way.tween_property(self, "modulate:a", 0.0, 0.12)
	way.tween_callback(queue_free)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			Sound.play("press")
			pressed.emit()
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			Sound.play("close")
			dismissed.emit()
		else:
			return
		accept_event()


class Face extends Bit:
	var card: Control

	func _draw() -> void:
		var note_: Dictionary = card.note
		var fresh := Palette.BONE if note_.seen else Color("EFC58F")
		if card._open or card.get_global_rect().has_point(get_global_mouse_position()):
			draw_style_box(Look.flat(Palette.CLEAR, 9.0, Palette.BRONZE_LIGHT, 2), Rect2(Vector2.ZERO, size))
		if not note_.seen:
			box(Rect2(4.5, 9, 3, size.y - 18.0), Palette.BONE, 1.5)
		if note_.kind != "month":
			var room_ := size.x - 24.0
			write(Vector2(15, 16), "%s  %s" % [Icons.NEWSPAPER, note_.told.date], fresh, Look.SMALL)
			write(Vector2(15, 36), cut(note_.told.title, room_), Palette.BONE)
			return
		var left: float = 12.0 + TILE.x + 9.0
		for number in mini(card._rows.size(), ROWS):
			var row: Dictionary = card._rows[number]
			var y := 6.0 + number * ROW
			var room_ := size.x - 9.0 - left
			write(Vector2(left, y + 10), cut(", ".join(row.names), room_ - (CROSS if number == 0 else 0.0), Look.BODY, true), fresh, Look.BODY, true)
			var count := absi(row.count)
			var words := Words.capital(row.kind) + (" × %d" % count if count > 1 else "") + (" gone" if row.count < 0 else "")
			if row.others > 0:
				words += "  +%d" % row.others
			write(Vector2(left, y + 29), cut(words, room_), Palette.BONE)
			if number == 0:
				write(Vector2(left, y + 46), note_.told.date, Palette.BONE_DIM, Look.SMALL)
		if card._rows.size() > ROWS:
			write(Vector2(14, size.y - 14), "and near %d more" % (card._rows.size() - ROWS), Palette.BONE_DIM, Look.SMALL)
