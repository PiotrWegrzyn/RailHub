## Supply and demand: the cards of both boards, production then consumption, a slide apart. As a year is
## about to turn the game waits for the player to pick here: supply first, then demand, and once both are
## confirmed the year begins. Until then the window can't be closed.
extends "kit/window.gd"

const TileCard := preload("tile_card.gd")
const Told := preload("data/told.gd")
const Spotlight := preload("kit/spotlight.gd")

const BOARDS := ["supply", "demand"]
const TITLES := {"supply": "Production", "demand": "Consumption"}
const HINTS := {
	"supply": "More of a tile's goods made, each unit earning less",
	"demand": "Buyers take more of a tile's goods, each unit earning more",
}
const SLIDE := 0.35

var board := "supply"
var _told: Dictionary = {}
var _choosing := false


func _init() -> void:
	stands = Stands.WHOLE
	scrolls = false
	keeps = ["board"]


func head() -> Dictionary:
	var parts := ["Era %d" % _told.era, "wagons of generation %d" % _told.wagons]
	if _told.next_era != null:
		parts.append("next era with every supply tile at level %d (lowest %d)" % [_told.next_era.level, _told.lowest_supply])
	return {"title": "Supply and demand", "icon": Icons.BALANCE_SCALE, "subtitle": Words.DOT.join(parts)}


func refresh() -> void:
	_told = Answers.ask("boards")
	var choosing: bool = _told.choosing != null
	if choosing != _choosing:
		_choosing = choosing
		board = "supply"
	closes = not choosing
	super()


func build(ui: Rows) -> void:
	var top := ui.row({"gap": 10})
	if _choosing:
		var left: int = _told[board].picks_left
		top.text("%s: %s" % [TITLES[board], "pick %d" % left if left > 0 and not _told[board].can_confirm else "confirm"], "bold big", {"colour": TileCard.EDGES[board]})
	else:
		for each in BOARDS:
			top.button(TITLES[each], func() -> void: board = each, {"look": "Tab", "on": each == board})
	top.text(HINTS[board], "muted", {"stand": "middle"})
	ui.draw(Field, {"told": _told, "board": board, "choosing": _choosing, "still": stage.still, "pressed": _press}, {"down": true, "fill": true})


func _press(what: String, tile: String) -> void:
	stage.act(what, {"board": board, "tile": tile})


func foot(ui: Rows) -> void:
	if not _choosing:
		return
	var line := ui.row({"gap": 10})
	if board == "demand":
		line.button("%s  Production" % Icons.ARROW_LEFT, func() -> void: board = "supply", {"tip": "Back to the supply cards, to pick others"})
	line.text("Paused until you pick%spicks go up on 1 January %d%sno tile more than %d levels above the lowest on its board" % [Words.DOT, _told.choosing, Words.DOT, Told.words().most_apart], "muted small", {"stand": "middle", "wrap": true})
	line.button("Confirm", _confirm, {"look": "Main", "off": not _told[board].can_confirm, "name": "confirm_cards", "width": 170,
		"tip": "" if _told[board].can_confirm else "Pick your cards first"})


func _confirm() -> void:
	if board == "supply":
		board = "demand"
	elif stage.act("confirm_cards").get("ok", false):
		board = "supply"
		close()


## Its keys work while no dialog or other window lies over it.
func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo or not is_processing() or not is_ancestor_of(stage.on_top(rect().get_center())):
		return
	if _choosing and event.keycode in [KEY_ENTER, KEY_KP_ENTER] and _told[board].can_confirm:
		_confirm()
	elif event.keycode in [KEY_LEFT, KEY_RIGHT] and (not _choosing or event.keycode == KEY_LEFT):
		board = "supply" if event.keycode == KEY_LEFT else "demand"
	else:
		return
	Rows.acted()
	get_viewport().set_input_as_handled()


## Both boards side by side, the one to be seen slid into sight, their cards as large as there is room for.
class Field extends Control:
	const GAP := 14.0
	const MOST := 236.0
	const APART := 40.0
	const WIDER := 1.34

	var data: Dictionary = {}
	var _sides: Array[Control] = []
	var _at := NAN

	func _init() -> void:
		clip_contents = true
		size_flags_horizontal = SIZE_EXPAND_FILL
		size_flags_vertical = SIZE_EXPAND_FILL
		for number in 2:
			var side := Control.new()
			side.mouse_filter = MOUSE_FILTER_IGNORE
			_sides.append(side)
			add_child(side)
		resized.connect(_lay)

	func show_data(given: Dictionary) -> void:
		data = given
		_lay()

	func _process(delta: float) -> void:
		var to := float(BOARDS.find(data.get("board", "supply")))
		if is_nan(_at) or data.get("still", false):
			_at = to
		_at = move_toward(_at, to, delta / SLIDE)
		var eased := _at * _at * (3.0 - 2.0 * _at)
		for number in 2:
			_sides[number].position.x = roundf((number - eased) * (size.x + APART))
			_sides[number].visible = absf(number - eased) < 0.999

	func _lay() -> void:
		if data.is_empty() or size.x < 10.0:
			return
		for number in 2:
			var name_: String = BOARDS[number]
			var side := _sides[number]
			side.size = size
			var cards: Array = data.told[name_].cards
			while side.get_child_count() > cards.size():
				var old := side.get_child(-1)
				side.remove_child(old)
				old.queue_free()
			while side.get_child_count() < cards.size():
				side.add_child(TileCard.new())
			var best := _fit(cards.size())
			var columns: int = best[0]
			var wide: float = best[1]
			var tall := roundf(wide * (TileCard.TALL + TileCard.MARKS))
			var rows := ceili(float(cards.size()) / columns)
			wide = floorf(minf(wide * WIDER, (size.x - 8.0 - (columns - 1) * GAP) / columns))
			var left := roundf((size.x - columns * wide - (columns - 1) * GAP) / 2.0)
			var top := roundf(maxf(0.0, (size.y - rows * tall - (rows - 1) * GAP) / 2.0))
			for i in cards.size():
				var card: Control = side.get_child(i)
				card.position = Vector2(left + (i % columns) * (wide + GAP), top + (i / columns) * (tall + GAP))
				card.size = Vector2(wide, tall)
				card.set_meta("spot", "card:%s:%s" % [name_, cards[i].tile])
				Spotlight.stand(card.get_meta("spot"), card)
				card.show_data({"card": cards[i], "board": name_, "picking": data.choosing and data.board == name_, "pressed": data.pressed})

	## How many cards a row holds and how wide each is, for them to be as large as they can.
	func _fit(count: int) -> Array:
		var best: Array = [1, 0.0]
		for columns in range(1, count + 1):
			var rows := ceili(float(count) / columns)
			var across := (size.x - 8.0 - (columns - 1) * GAP) / columns
			var down := (size.y - 8.0 - (rows - 1) * GAP) / rows / (TileCard.TALL + TileCard.MARKS)
			var wide := floorf(minf(minf(across, down), MOST))
			if wide > best[1]:
				best = [columns, wide]
		return best
