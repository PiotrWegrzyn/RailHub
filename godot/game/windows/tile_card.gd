## A tile's card on the supply or the demand board: over it a row of marks for its levels, reached and
## ahead, with a sign on those bringing more than their share, then its level, what the next one adds, what
## its goods are with a triangle for the way their prices go, what the next level brings and, on demand,
## who starts to buy next.
## data: {card (as `boards` tells of it), board, picking (the player picks on this board now), pressed}
extends "kit/bit.gd"

const Answers := preload("answers.gd")
const Told := preload("data/told.gd")
const Rows := preload("kit/rows.gd")
const Sound := preload("kit/sound.gd")

const USUAL := 190.0
const TALL := 1.12
const MARKS := 0.1
const EDGES := {"supply": Color("B23F4C"), "demand": Color("5F7F45")}
const CATEGORIES := {"food and drink": "food", "basic goods": "common goods", "luxuries": "luxury goods"}
const ICONS := 6
const AHEAD := Color("45484D")
const ENGINE := "New engine for sale: "
const TIP_WIDE := 330.0

var _over := false


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = MOUSE_FILTER_STOP
	mouse_entered.connect(_hover.bind(true))
	mouse_exited.connect(_hover.bind(false))


func _hover(on: bool) -> void:
	_over = on
	queue_redraw()


func show_data(given: Variant) -> void:
	data = given
	var pickable: bool = data.picking and (data.card.can_pick or data.card.picked > 0)
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if pickable else CURSOR_ARROW
	set_meta("spot", "card:%s:%s" % [data.board, data.card.tile])
	queue_redraw()


## How wide the card would be in its usual shape: everything on it is measured by that.
func _base() -> float:
	return size.y / (TALL + MARKS)


func _grown() -> float:
	return _base() / USUAL


func _letters(most := 1.15) -> int:
	return int(roundf(Look.BODY * clampf(_grown(), 0.8, most)))


func _body() -> Rect2:
	var top := _base() * MARKS + 3.0
	return Rect2(0, top, size.x, size.y - top)


static func icons(card: Dictionary) -> Array:
	return [CATEGORIES[card.tile]] if CATEGORIES.has(card.tile) else card.goods.slice(0, ICONS)


func _level() -> int:
	return int(data.card.level + data.card.picked)


func _draw() -> void:
	var card: Dictionary = data.card
	var edge: Color = EDGES[data.board]
	var pickable: bool = data.picking and (card.can_pick or card.picked > 0)
	var body := _body()
	_draw_marks()
	var chosen: bool = card.picked > 0 or _over and pickable
	draw_style_box(Look.plate(Color("FDFAF5"), Color("F6F0E6"), Palette.BRONZE if chosen else Color("D9C7AD"), Palette.BRONZE_DARK if chosen else Color("CBB596"), 9.0, 2.6 if card.picked > 0 else 1.4, 0.4 if chosen else 0.16), body)
	for line in 24:
		draw_rect(Rect2(body.position + Vector2(3, 3 + line), Vector2(body.size.x - 6, 1)), Color(edge, 0.13 * (1.0 - line / 24.0)))
	var letters := _letters()
	var middle := size.x / 2.0
	_draw_title(card.tile, body.position.y + 17.0 * _grown())
	var small := maxi(letters - 1, Look.TINY)
	var line_tall := small * 1.28
	var icon := 27.0 * _grown()
	var lines := _lines(_brief(card.line), small, size.x - 20.0)
	var foot := body.end.y - 7.0
	var band: Variant = card.get("opens")
	if band != null:
		foot -= _draw_band(band, foot, small) + 4.0
	var top := body.position.y + 31.0 * _grown()
	var most := maxi(1, floori((foot - top - letters * 2.95 - icon - 10.0 * _grown()) / line_tall))
	if lines.size() > most:
		lines.resize(most)
		lines[-1] = cut(lines[-1] + " …", size.x - 20.0, small) if lines[-1].length() > 3 else "…"
	var whole := letters * 1.5 + letters * 1.45 + icon + 10.0 * _grown() + lines.size() * line_tall
	var y := top + maxf(0.0, (foot - top - whole) / 2.0) + letters * 0.75
	write_middle(Vector2(middle, y), "Level %d" % _level(), Palette.OLIVE if card.picked > 0 else Palette.INK, letters + 2, true)
	y += letters * 1.5
	write_middle(Vector2(middle, y), card.adds, edge, letters)
	y += letters * 0.8
	_draw_icons(y, icon)
	y += icon + 10.0 * _grown()
	for number in lines.size():
		write_middle(Vector2(middle, y + (number + 0.4) * line_tall), lines[number], Palette.MUTED, small)
	if _has_odds():
		write_middle(_odds_at(), Icons.QUESTION_CIRCLE, Palette.BRONZE, 16)
	if data.picking and not pickable:
		box(body.grow(1.0), Color(Palette.CREAM, 0.68), 9.0)


func _draw_title(tile: String, y: float) -> void:
	var font := Look.spaced(2)
	var letters := _letters() - 2
	var words := tile.to_upper()
	var across := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x
	while across > size.x - 20.0 and letters > 7:
		letters -= 1
		across = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x
	var left := (size.x - across) / 2.0
	draw_string(font, Vector2(left, roundf(y + letters * 0.36)), words, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, Palette.BRONZE_DARK)
	if left > 24.0:
		draw_line(Vector2(12, y), Vector2(left - 8.0, y), Palette.BRONZE_LIGHT, 1.0)
		draw_line(Vector2(left + across + 6.0, y), Vector2(size.x - 12, y), Palette.BRONZE_LIGHT, 1.0)


## What a level brings, its engines told of once.
static func _brief(line: String) -> String:
	var engines: Array = []
	var rest: Array = []
	for part in line.split("; ", false):
		if part.begins_with(ENGINE):
			engines.append(part.trim_prefix(ENGINE))
		else:
			rest.append(part)
	if engines.size() == 1:
		rest.append(ENGINE + engines[0])
	elif not engines.is_empty():
		rest.append("New engines: " + ", ".join(engines))
	return "; ".join(rest)


static func _lines(text: String, letters: int, room_: float) -> Array[String]:
	var found: Array[String] = []
	for word in text.split(" ", false):
		if not found.is_empty() and wide(found[-1] + " " + word, letters) <= room_:
			found[-1] += " " + word
		else:
			found.append(word)
	return found


## The buyer it opens next on a band at its foot, green where the next level does. Gives how tall it is.
func _draw_band(opens: Dictionary, foot: float, letters: int) -> float:
	var tint := Palette.OLIVE if opens.next else Palette.MUTED
	var words: String = opens.text if opens.next else "Level %d: %s" % [opens.level, opens.text]
	var icon := letters * 1.35 if opens.get("need") != null else 0.0
	var room_ := size.x - 26.0 - (icon + 5.0 if icon > 0.0 else 0.0)
	var lines := _lines(words, letters, room_)
	var tall := lines.size() * letters * 1.25 + 9.0
	var rect := Rect2(7, foot - tall, size.x - 14, tall)
	box(rect, Color(tint, 0.13), 6.0, Color(tint, 0.4), 1)
	var x := rect.position.x + 6.0
	if icon > 0.0:
		Goods.draw(self, opens.need, Vector2(x, rect.get_center().y - icon / 2.0), icon)
		x += icon + 5.0
	for number in lines.size():
		write(Vector2(x, rect.position.y + 4.5 + (number + 0.5) * letters * 1.25), lines[number], tint.darkened(0.15), letters)
	return tall


# --- its goods ----------------------------------------------------------------------------------------


func _icon_places(icon: float) -> Dictionary:
	var shown := icons(data.card)
	if shown.size() > 1:
		icon *= 0.72
	icon = minf(icon, (size.x - 22.0) / (shown.size() * (1.2 + Goods.BADGE) + 0.7) - 1.0)
	var pitch := icon * (1.2 + Goods.BADGE) + Goods.GAP
	var whole := shown.size() * pitch + icon * 0.7
	return {"icon": icon, "pitch": pitch, "left": (size.x - whole) / 2.0, "shown": shown}


var _arrow := Rect2()


func _draw_icons(y: float, icon: float) -> void:
	var at := _icon_places(icon)
	var top: float = y + (icon - at.icon) / 2.0
	for number in at.shown.size():
		Goods.draw_badged(self, at.shown[number], Vector2(at.left + number * at.pitch, top), at.icon)
	var arrow: float = at.icon * 0.7
	_arrow = Rect2(Vector2(at.left + at.shown.size() * at.pitch, top + (at.icon - arrow) / 2.0), Vector2(arrow, arrow))
	var ends := [_arrow.position + Vector2(0, arrow * 0.15), _arrow.position + Vector2(arrow, arrow * 0.15), _arrow.position + Vector2(arrow / 2.0, arrow * 0.85)]
	if data.board == "demand":
		ends = ends.map(func(end: Vector2) -> Vector2: return Vector2(end.x, 2.0 * _arrow.get_center().y - end.y))
	draw_colored_polygon(PackedVector2Array(ends), EDGES[data.board])


# --- its levels ---------------------------------------------------------------------------------------


func _mark_wide() -> float:
	return minf(_base() * MARKS, size.x / maxf(data.card.marks.size(), 1.0))


func _mark_middle(number: int) -> Vector2:
	var across := _mark_wide()
	var left: float = (size.x - across * data.card.marks.size()) / 2.0
	return Vector2(left + (number + 0.5) * across, _base() * MARKS - across / 2.0)


func _draw_marks() -> void:
	var card: Dictionary = data.card
	var radius := _mark_wide() / 2.0 - 0.8
	for number in card.marks.size():
		var mark: Dictionary = card.marks[number]
		var middle := _mark_middle(number)
		var ahead: bool = mark.level > _level()
		disc(middle + Vector2(0, 0.8), radius, Color(0.2, 0.12, 0.06, 0.25))
		disc(middle, radius, Palette.BRONZE_DARK if not ahead else Palette.GUNMETAL)
		disc(middle, radius - 1.0, AHEAD if ahead else Palette.BRONZE_LIGHT if mark.level <= card.level else Palette.BRONZE_DARK)
		if not mark.perks.is_empty():
			_sign(mark.perks[0].kind, middle, radius * 0.66, Palette.BRONZE_LIGHT if ahead else Palette.WALNUT)


func _sign(kind: String, at: Vector2, r: float, ink: Color) -> void:
	match kind:
		"buyers":
			var star := PackedVector2Array()
			for i in 10:
				star.append(at + Vector2(sin(i * PI / 5.0), -cos(i * PI / 5.0)) * r * (1.15 if i % 2 == 0 else 0.52))
			draw_colored_polygon(star, ink)
		"bridge":
			var thick := maxf(1.0, r * 0.3)
			draw_rect(Rect2(at + Vector2(-r, -r * 0.55), Vector2(2.0 * r, thick)), ink)
			for x in [-r * 0.85, r * 0.85 - thick]:
				draw_rect(Rect2(at + Vector2(x, -r * 0.55), Vector2(thick, r * 1.35)), ink)
			draw_arc(at + Vector2(0, r * 0.8), r * 0.55, PI, TAU, 12, ink, thick, true)
		_:
			if kind == "engine":
				draw_rect(Rect2(at + Vector2(-r, -r * 0.35), Vector2(r * 1.35, r * 0.8)), ink)
				draw_rect(Rect2(at + Vector2(r * 0.1, -r * 0.85), Vector2(r * 0.9, r * 1.3)), ink)
				draw_rect(Rect2(at + Vector2(-r * 0.8, -r * 0.85), Vector2(r * 0.35, r * 0.5)), ink)
			else:
				draw_rect(Rect2(at + Vector2(-r, -r * 0.7), Vector2(2.0 * r, r * 1.15)), ink)
			for x in [-r * 0.55, r * 0.55]:
				disc(at + Vector2(x, r * 0.6), maxf(1.0, r * 0.28), ink)


# --- what it tells ------------------------------------------------------------------------------------


func _has_odds() -> bool:
	return data.card.get("odds", {}).size() > 1


## Under the end of the title, clear of it on a small card too.
func _odds_at() -> Vector2:
	return Vector2(size.x - 17.0, _body().position.y + maxf(34.0 * _grown(), 17.0 * _grown() + 14.0))


func tip_at(where: Vector2) -> Variant:
	var card: Dictionary = data.card
	if where.y < _base() * MARKS:
		for number in card.marks.size():
			if absf(where.x - _mark_middle(number).x) <= _mark_wide() / 2.0:
				return _tell_mark.bind(card.marks[number])
		return ""
	if _has_odds() and where.distance_to(_odds_at()) < 13.0:
		return _tell_odds
	if _arrow.grow(4.0).has_point(where):
		return _tell_freight
	return _tell


static func _tell_mark(ui: Rows, mark: Dictionary) -> void:
	ui.text("Level %d: %s" % [mark.level, mark.adds], "bronze bold")
	for perk in mark.perks:
		ui.text(perk.text, "", {"wrap": true, "width": TIP_WIDE, "size": 14})


func _tell(ui: Rows) -> void:
	var card: Dictionary = data.card
	ui.text("Level %d: %s" % [_level() + 1, card.adds], "bronze bold")
	if card.line != "":
		ui.text(card.line, "", {"wrap": true, "width": TIP_WIDE, "size": 14})
	for unlock in card.get("unlocks", []):
		ui.text("Level %d: %s" % [unlock.level, unlock.text], "gain" if unlock.level > _level() else "muted", {"wrap": true, "width": TIP_WIDE, "size": 14})
	ui.text("Hover the triangle for the freight of each good.", "muted small")


## What carrying a unit of each of its goods earns now and once it is picked.
func _tell_freight(ui: Rows) -> void:
	var card: Dictionary = data.card
	var prices: Dictionary = Answers.ask("prices")
	ui.text("Freight a unit", "bronze bold")
	var grid := ui.grid(4, {"gap": 8})
	for good in card.goods:
		var base: float = prices[good].freight / card.price
		grid.good(good, 18.0)
		grid.text(Words.capital(good), "", {"size": 14})
		grid.text(Words.dollars(base * card.before, true), "muted", {"size": 14, "text": "right"})
		grid.text("%s %s" % [Icons.ARROW_RIGHT, Words.dollars(base * card.then, true)] if card.then != null else "", "bold", {"size": 14, "colour": EDGES[data.board], "text": "right"})


func _tell_odds(ui: Rows) -> void:
	var odds: Dictionary = data.card.odds
	var all := 0.0
	var none: Array = []
	for kind in odds:
		all += odds[kind]
		if odds[kind] <= 0:
			none.append(kind)
	ui.text("Level %d puts up %d, drawn by these odds" % [_level() + 1, data.card.puts_up], "bronze bold")
	var pool := odds.keys()
	var kinds := pool.duplicate()
	kinds.sort_custom(func(a: String, b: String) -> bool: return odds[a] > odds[b] if odds[a] != odds[b] else pool.find(a) < pool.find(b))
	var grid := ui.grid(2, {"gap": 6})
	for kind in kinds:
		if odds[kind] > 0:
			grid.text(kind, "", {"size": 14, "colour": Palette.RARITY[Told.words().rarity[kind]], "width": 170})
			var share: float = odds[kind] / all
			grid.text(Words.number(share * 100.0, 1) + "%" if share < 0.01 else Words.percent(share), "", {"size": 14, "text": "right"})
	if not none.is_empty():
		ui.text("Can't come up on this map now: %s." % ", ".join(none), "muted", {"wrap": true, "width": TIP_WIDE, "size": 13})
	ui.text("A building that has newly opened comes up for sure on the next level.", "muted", {"wrap": true, "width": TIP_WIDE, "size": 13})


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed and data.picking:
		var card: Dictionary = data.card
		if card.picked > 0 or card.can_pick:
			Sound.play("press")
			data.pressed.call("unpick_card" if card.picked > 0 else "pick_card", card.tile)
			Rows.acted()
		accept_event()
