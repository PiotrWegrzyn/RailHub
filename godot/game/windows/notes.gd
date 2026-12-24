## What happened lately, on cards down the right edge of the map over its corner: one for each month that
## changed what stands near the player's stations, with a picture of what came up or went, and one for each
## piece of news history brought. A click opens it, its cross or a right click takes it away.
extends Control

const Icons := preload("kit/icons.gd")
const Rows := preload("kit/rows.gd")
const Board := preload("kit/board.gd")
const NoteCard := preload("note_card.gd")

const WIDE := 262.0
const GAP := 6.0
const MARGIN := 10.0
## How far down the button over the cards stands, clear of the compass, and how tall it is.
const TOP := 110.0
const CLEAR := 28.0
const MOST := 5
const KEPT := 24
const PLATE := 24.0
const COMES := 0.35
## How many months new buildings glow on the map, over how many of the last their glow fades and in what steps.
const GLOWS_FOR := 12.0
const FADES_OVER := 3.0
const FADES_BY := 0.02

var stage: Node
## The newest first: {kind: "month" or "news", seen, told: what month_changes or one of headlines gave}
var notes: Array = []
var _clear: HBoxContainer
var _cards: Dictionary = {}
var _older: PanelContainer
var _count: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_clear = HBoxContainer.new()
	add_child(_clear)
	_older = Board.wood(8.0, 0.0, 0.4)
	_older.margins(10, 3, 10, 3)
	_count = Label.new()
	_count.add_theme_color_override("font_color", Color("DCCAB2"))
	_older.add_child(_count)
	_older.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_older)
	resized.connect(refresh)
	refresh()


## Where the cards begin, or the edge of the screen while there are none.
func left() -> float:
	return size.x - stage.kept_right if notes.is_empty() else size.x - stage.kept_right - MARGIN - WIDE


## Puts a new card over the others, unless nothing in it is worth telling.
func add(kind: String, told: Dictionary) -> void:
	if kind == "month" and told.stations.is_empty():
		return
	notes.push_front({"kind": kind, "told": told, "seen": false})
	while notes.size() > KEPT:
		notes.pop_back()
	refresh()


## The cards a loaded game was left with.
func take_up(kept: Variant) -> void:
	notes = kept if kept is Array else []
	for number in notes.size():
		notes[number].number = -number - 1
	refresh()


## Cards kept from before land was bought, which moved every cell of the map.
static func moved(kept: Array, by: Vector2i) -> Array:
	for note: Dictionary in kept:
		for station: Dictionary in note.told.stations if note.kind == "month" else []:
			station.station += by
			station.cells = station.cells.map(func(cell: Vector2i) -> Vector2i: return cell + by)
		for one: Dictionary in note.told.built if note.kind == "month" else []:
			one.cell += by
	return kept


## Keeps the months of a station that moved its own.
func station_moved(from: Vector2i, to: Vector2i) -> void:
	for note: Dictionary in notes:
		for station: Dictionary in note.told.stations if note.kind == "month" else []:
			if station.station == from:
				station.station = to


## The buildings that glow on the map so many months after play began, month by month, the newest first, and how
## strongly, from 0 to 1: [[built, shows]].
func glowing(months: float) -> Array:
	var found := []
	for note: Dictionary in notes:
		var left: float = note.told.months + GLOWS_FOR - months if note.kind == "month" else 0.0
		if left > 0.0:
			found.append([note.told.built, snappedf(minf(left / FADES_OVER, 1.0), FADES_BY)])
	return found


func dismiss(note: Dictionary) -> void:
	notes.erase(note)
	if _is_open(note):
		stage.window("month").close()
	refresh()


func clear() -> void:
	notes.clear()
	if stage.is_open("month"):
		stage.window("month").close()
	refresh()


func _is_open(note: Dictionary) -> bool:
	var there: Control = stage.window("month")
	return there != null and is_same(there.note, note)


func _press(note: Dictionary) -> void:
	note.seen = true
	if _is_open(note):
		stage.window("month").close()
	else:
		stage.open("month", {"note": note})
	refresh()


func refresh() -> void:
	var ui := Rows.of(_clear)
	ui.button("%s  Clear all" % Icons.TIMES, clear, {"look": "Wood", "height": CLEAR, "tip": "Take all the cards away, the older ones too"})
	ui.done()
	_clear.visible = not notes.is_empty()
	_clear.reset_size()
	var right: float = size.x - stage.kept_right - MARGIN
	var y := TOP
	_clear.position = Vector2(right - _clear.size.x, y)
	y += CLEAR + GAP
	var foot: float = (stage.corner.top() if stage.corner != null else size.y) - PLATE - GAP
	var shown: Array = []
	for note in notes.slice(0, MOST):
		var tall := NoteCard.tall_of(note)
		if not shown.is_empty() and y + tall > foot:
			break
		shown.append(note)
		_put(note, Vector2(right - WIDE, y), tall)
		y += tall + GAP
	for key in _cards.keys():
		if not shown.any(func(note: Dictionary) -> bool: return is_same(note, _cards[key].note)):
			_cards[key].leave()
			_cards.erase(key)
	_older.visible = notes.size() > shown.size()
	_count.text = "%d older" % (notes.size() - shown.size())
	_older.reset_size()
	_older.position = Vector2(right - _older.size.x, y)


func _put(note: Dictionary, at: Vector2, tall: float) -> void:
	var key: int = note.get_or_add("number", Time.get_ticks_usec())
	var card: Control = _cards.get(key)
	if card == null:
		card = NoteCard.new()
		card.note = note
		card.size = Vector2(WIDE, tall)
		card.position = at + Vector2(0.0 if stage.still else WIDE + 2.0 * MARGIN, 0)
		card.pressed.connect(_press.bind(note))
		card.dismissed.connect(dismiss.bind(note))
		_cards[key] = card
		add_child(card)
	card.show_open(_is_open(note))
	card.go_to(at, 0.0 if stage.still else COMES)
