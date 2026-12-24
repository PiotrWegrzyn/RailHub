## A page of the help, drawn as one and only as far as it is seen. data: {key, rows, follow, now, era, from,
## sought}: rows are {look, names, ...} as `_row` draws each look, `names` being of what stands in it; `follow`
## is called with what a name or picture clicked leads to and its name there; `now` is what the prices are
## today and `era` the one the world is in. A page with another key is shown from so far down as `from` says,
## or from the row of what is `sought` by its name.
extends "kit/bit.gd"

const Buildings := preload("buildings.gd")
const BuildingTile := preload("building_tile.gd")
const Engines := preload("engines.gd")
const Rows := preload("kit/rows.gd")
const Sound := preload("kit/sound.gd")

const ICON := 20.0
const LINE := 23.0
const HEAD := 27.0
const UNDER_HEAD := 5.0
## How much of the room for two columns the first takes: what a building makes before what it wants, and who
## makes a good before who wants it.
const WANTS := 0.34
const WANTED := 0.43
## Where the generations of cars start, and the least room for one to say all it does.
const CARS := 290.0
const CAR := 68.0
const BAND := Color("E6D9C6")
const LINKED := Color("6B4A2A")
const TIERS := {"common": Color("34994A"), "rare": Color("3D7DD8"), "epic": Color("9A4FD0"), "legendary": Color("E0A32E")}

var _tops: PackedFloat32Array = []
var _tall := 0.0
var _laid_for := 0.0
var _measuring := false
## What answers the mouse: [where, tip (words, or what gives them for the place the mouse is at), what it
## leads to, its name there]
var _spots: Array = []
var _over := Rect2()
var _holder: ScrollContainer


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	resized.connect(func() -> void:
		if data != null and size.x != _laid_for:
			var first := _laid_for == 0.0
			_lay()
			if first:
				_turn())
	mouse_exited.connect(func() -> void: _point(Rect2()))


func _ready() -> void:
	var over := get_parent()
	while over is not ScrollContainer:
		over = over.get_parent()
	_holder = over
	_holder.resized.connect(queue_redraw)
	_holder.get_v_scroll_bar().value_changed.connect(queue_redraw.unbind(1))


func room() -> Vector2:
	return Vector2(200, _tall)


func show_data(given: Variant) -> void:
	var turned: bool = data == null or data.key != given.key
	if not turned and (data.now != given.now or data.era != given.era):
		queue_redraw()
	data = given
	if turned and size.x > 0.0:
		_over = Rect2()
		_lay()
		_turn()


## How far down the page is seen from.
func place() -> int:
	return _holder.scroll_vertical


## Shows the page from where it was left, or from what a link led to, close under the head over it. What
## scrolls it would measure it anew only as the frame ends, so it is made to at once.
func _turn() -> void:
	var from: float = data.from
	for number in _tops.size():
		if data.sought in data.rows[number].get("names", []):
			from = _tops[number] - HEAD - UNDER_HEAD
			break
	_holder.get_combined_minimum_size()
	_holder.notification(Container.NOTIFICATION_SORT_CHILDREN)
	_holder.scroll_vertical = int(from)


func _lay() -> void:
	_laid_for = size.x
	_tops.clear()
	_measuring = true
	var y := 0.0
	for row in data.rows:
		_tops.append(y)
		y += _row(row, y)
	_measuring = false
	_tall = y + 6.0
	update_minimum_size()
	queue_redraw()


func _draw() -> void:
	_spots.clear()
	if _tops.is_empty():
		return
	var top := float(place())
	var first := maxi(_tops.bsearch(top, false) - 1, 0)
	var number := first
	while number < data.rows.size() and _tops[number] < top + _holder.size.y:
		_row(data.rows[number], _tops[number])
		number += 1
	while first >= 0 and data.rows[first].look != "head":
		first -= 1
	if first < 0 or _tops[first] >= top or not data.rows[first].get("stays", true):
		return
	var after := first + 1
	while after < data.rows.size() and data.rows[after].look != "head" and _tops[after] < top + HEAD:
		after += 1
	var y := top
	if after < data.rows.size() and data.rows[after].look == "head":
		y = minf(y, _tops[after] - HEAD)
	_spots.push_front([Rect2(0, y, size.x, HEAD), "", "", ""])
	_head(data.rows[first], y)


## Draws a row, or only says how tall it is while the page is laid out.
func _row(row: Dictionary, y: float) -> float:
	match row.look:
		"note": return _note(row, y)
		"words": return _words(row, y)
		"head": return _head(row, y)
		"guide": return _guide(row, y)
		"building": return _building(row, y)
		"rare": return _rare(row, y)
		"good": return _good(row, y)
		"car": return _car(row, y)
		"engine": return _engine(row, y)
		"tier": return _tier(row, y)
		"none": return _none(row, y)
	return 0.0


func _note(row: Dictionary, y: float) -> float:
	var inside := size.x - 52.0
	var tall := 0.0
	for each in row.words:
		tall += _para(Vector2(40, y + 11.0 + tall), each, inside, Palette.INK, 14, false, true) + 6.0
	tall += 16.0
	if not _measuring:
		box(Rect2(0, y, size.x, tall), Palette.FACE, 8.0, Palette.HAIRLINE, 1)
		write_middle(Vector2(21, y + 21), Icons.INFO, Palette.BRONZE, 17)
		tall = 0.0
		for each in row.words:
			tall += _para(Vector2(40, y + 11.0 + tall), each, inside, Palette.INK, 14) + 6.0
		tall += 16.0
	return tall + 10.0


func _words(row: Dictionary, y: float) -> float:
	if not _measuring:
		write_middle(Vector2(9, y + 14), "♦", Palette.BRONZE, 12)
	return _para(Vector2(26, y + 4), row.words, minf(size.x - 40.0, 720.0)) + 16.0


func _head(row: Dictionary, y: float) -> float:
	if not _measuring:
		box(Rect2(0, y, size.x, HEAD), BAND, 6.0)
		var font := Look.spaced(2)
		var base := y + HEAD / 2.0 + (font.get_ascent(13) - font.get_descent(13)) / 2.0
		draw_string(font, Vector2(10, roundf(base)), row.words.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, row.get("colour", Palette.BRONZE_DARK))
		for column in row.get("columns", []):
			write(Vector2(_across(column[0], column[2] if column.size() > 2 else 0.0), y + HEAD / 2.0), column[1], Palette.MUTED, 13)
		for at in row.get("cars", 0):
			var lit: bool = at + 1 == data.era
			write(Vector2(CARS + at * _car_wide(row.cars), y + HEAD / 2.0), "Gen %d" % (at + 1), Palette.INK if lit else Palette.MUTED, 13, lit)
	return HEAD + UNDER_HEAD


## Where a column starts: so far from the left and by a share of the room there further on.
func _across(x: float, share: float) -> float:
	return x + share * (size.x - x)


## How wide the column of each generation of cars is, of so many.
func _car_wide(generations: int) -> float:
	return (size.x - CARS) / generations


func _line(y: float) -> void:
	draw_line(Vector2(4, y), Vector2(size.x - 4, y), Color(Palette.HAIRLINE, 0.9), 1.0)


func _guide(row: Dictionary, y: float) -> float:
	var tall := _para(Vector2(10, y + 4), row.name, 140.0, Palette.BRONZE_DARK, Look.BODY, true)
	return maxf(tall, _para(Vector2(160, y + 4), row.words, minf(size.x - 180.0, 640.0))) + 12.0


func _building(row: Dictionary, y: float) -> float:
	var told: Dictionary = row.told
	var tall := 74.0
	var name_tall := _para(Vector2(104, y + 10), told.kind, 176.0, Buildings.rarity(told.kind), Look.BODY, true)
	var x := 104.0
	for each in [
		[Icons.TH_LARGE, "%d/6" % told.space, "Takes %d of the six sixths of its cell" % told.space],
		[Icons.USERS, Words.number(told.travellers, 1).trim_suffix(".0"), "Sends %s passengers a month, and mail" % Words.number(told.travellers, 1).trim_suffix(".0")] if told.travellers > 0.0 else null,
		[Icons.CALENDAR, told.since if told.since != "" else "always", "Opens in %s" % told.since if told.since != "" else "Always there"],
	]:
		if each != null:
			x += _mark(Vector2(x, y + 24.0 + name_tall), each[0], each[1], each[2]) + 11.0
	tall = maxf(tall, name_tall + 42.0)
	var wants := _across(300.0, WANTS)
	var room_ := wants - 314.0
	var drawn := 0.0
	if told.port:
		drawn = _para(Vector2(300, y + 10), "goods drawn by tier, see Ports", room_, Palette.MUTED) + 4.0
		if not _measuring:
			_spots.append([Rect2(300, y + 8, room_, drawn), "", "chapter", "Ports"])
	tall = maxf(tall, drawn + _goods(Vector2(300, y + 10 + drawn), told.makes, room_) + 18.0)
	tall = maxf(tall, _goods(Vector2(wants, y + 10), told.wants, size.x - wants - 6.0) + 18.0)
	if not _measuring:
		var picture := Rect2(4, y + (tall - 64.0) / 2.0, 88, 64)
		BuildingTile.paint(self, told.kind, picture)
		for spot in [picture, Rect2(104, y + 10, minf(wide(told.kind, Look.BODY, true), 176.0), name_tall)]:
			_spots.append([spot, Buildings.rarity_told(told.kind), "", ""])
		_line(y + tall)
	return tall


func _rare(row: Dictionary, y: float) -> float:
	if _measuring:
		return 52.0
	var wide_ := size.x / 3.0
	for at in row.cells.size():
		var told: Dictionary = row.cells[at]
		var x: float = at * wide_
		var picture := Rect2(x + 2, y + 3, 62, 46)
		var tip := "%s\nSupply and demand of a %s" % [Buildings.rarity_told(told.kind), told.kind]
		BuildingTile.paint(self, told.kind, picture)
		_spots.append([picture, tip, "Buildings", told.kind])
		_link(Vector2(x + 72, y + 17), cut(told.kind, wide_ - 82.0), Buildings.rarity(told.kind), tip, "Buildings", told.kind)
		write(Vector2(x + 72, y + 36), told.group, Palette.MUTED, 13)
		_spots.append([Rect2(x + 72, y + 27, wide(told.group, 13), 19), "Draws and keeps away as %s" % told.group, "", ""])
	return 52.0


func _good(row: Dictionary, y: float) -> float:
	var told: Dictionary = row.told
	if not _measuring:
		_picture(told.good, Vector2(8, y + 9), 36.0)
	var tall := _para(Vector2(66, y + 9), told.good, 124.0, Palette.INK, Look.BODY, true)
	tall += _para(Vector2(66, y + 10 + tall), told.since if told.since != "" else "always", 124.0, Palette.MUTED, 13) + 20.0
	if data.now.has(told.good) and not _measuring:
		var now: Dictionary = data.now[told.good]
		write(Vector2(190, y + 19), Words.dollars(now.price, now.price < 10.0))
		if now.freight > 0.0:
			write(Vector2(190, y + 38), Words.dollars(now.freight, now.freight < 10.0), Palette.MUTED, 13)
	var wanted := _across(296.0, WANTED)
	tall = maxf(tall, _names(Vector2(296, y + 9), told.made_by, wanted - 312.0) + 16.0)
	tall = maxf(tall, _names(Vector2(wanted, y + 9), told.wanted_by, size.x - wanted - 8.0) + 16.0)
	tall = maxf(tall, 54.0)
	if not _measuring:
		_line(y + tall)
	return tall


func _car(row: Dictionary, y: float) -> float:
	if _measuring:
		return 46.0
	var told: Dictionary = row.told
	_picture(told.good, Vector2(8, y + 9), 28.0)
	_link(Vector2(54, y + 23), cut(told.good, 118.0), Palette.INK, Words.good_label(told.good), "Goods", told.good)
	var now: Dictionary = data.now.get(told.good, {"price": 0.0, "freight": 0.0})
	write(Vector2(180, y + 14), Words.dollars(now.price, now.price < 10.0))
	write(Vector2(180, y + 32), "%s freight" % Words.dollars(now.freight, now.freight < 10.0), Palette.MUTED, 12)
	var room_ := _car_wide(told.cars.size())
	for at in told.cars.size():
		var x: float = CARS + at * room_
		if not told.cars[at] > 0.0:
			write(Vector2(x, y + 22), "-", Palette.MUTED)
			continue
		var lit: bool = at + 1 == data.era
		var holds := Words.number(told.cars[at])
		var worth: float = told.cars[at] * now.price
		write(Vector2(x, y + 14), holds, Palette.INK, Look.BODY, lit)
		if room_ >= CAR:
			write(Vector2(x + wide(holds, Look.BODY, lit), y + 14), Words.plural(" unit", told.cars[at]), Palette.MUTED, 12)
		write(Vector2(x, y + 32), Words.dollars(worth) if room_ >= CAR else Words.short_dollars(worth), Palette.MUTED, 12)
		_spots.append([Rect2(x, y + 4, room_ - 6.0, 38), "A generation %d car: %s, worth %s full" % [at + 1, Words.amount_of(told.good, told.cars[at]), Words.dollars(worth)], "", ""])
	_line(y + 46.0)
	return 46.0


func _engine(row: Dictionary, y: float) -> float:
	var told: Dictionary = row.told
	var about: Dictionary = Engines.of(told.engine)
	var left := 236.0
	var right := size.x - 8.0
	if not _measuring:
		var picture := Rect2(4, y + 10, 218, 76)
		var figures := "Price: %s" % Words.dollars(told.price)
		for each in about.figures:
			figures += "\n%s: %s" % [each.label, each.value]
		for spot in [picture, Rect2(left, y + 10, wide(about.title, 16, true), 20)]:
			_spots.append([spot, figures, "", ""])
		Engines.draw(self, told.engine, 0, picture)
		write(Vector2(left, y + 20), about.title, Palette.BRONZE_DARK, 16, true)
		write_right(Vector2(right, y + 20), Words.dollars(told.price), Palette.INK, 16, true)
	var x := left
	var tall := 45.0 + _para(Vector2(left, y + 32), "%s, %s  ·  first built %d  ·  for sale from %s" % [told.kind, told.power, told.year, told.opened_by], right - left, Palette.MUTED, 13)
	for each in [
		[Icons.TACHOMETER, "%s, %s" % [told.speed, told.pickup], "Top speed, and how soon it gets there"],
		[Icons.TRAIN, "%s, %s" % [told.cars, told.generation], "The most cars it pulls, and the newest generation of them" + ("\nPassengers and mail only, %s times the fare" % Words.number(told.fare, 1).trim_suffix(".0") if told.fare != null else "")],
		[Icons.BALANCE_SCALE, "%s, %s" % [told.tonnes, told.slower], "The heaviest train it pulls, and how much slower it runs pulling that"],
		[Icons.ROAD, told.range, "How far it runs between stops for fuel"],
		[Icons.MONEY_BILL, told.cost, "What it costs to run; it runs on %s" % told.fuel],
	]:
		var wide_ := wide(each[1], 13) + 22.0
		if x > left and x + wide_ > right:
			x = left
			tall += 21.0
		_mark(Vector2(x, y + tall), each[0], each[1], each[2])
		x += wide_ + 14.0
	tall += 14.0
	tall += _para(Vector2(left, y + tall), about.story, right - left, Palette.INK, 13) + 5.0
	x = left
	for origin in told.origins:
		var words := "%s  %s" % [Icons.EXTERNAL, origin[0]]
		if x > left and x + wide(words, 13) > right:
			x = left
			tall += 21.0
		x += _link(Vector2(x, y + tall + 8.0), words, LINKED, "Read about it on Wikipedia\n%s" % origin[1], "url", origin[1], 13) + 16.0
	tall = maxf(tall + 24.0, 96.0)
	if not _measuring:
		_line(y + tall)
	return tall


func _tier(row: Dictionary, y: float) -> float:
	var told: Dictionary = row.told
	if not _measuring:
		disc(Vector2(14, y + 21), 6.0, TIERS[told.tier])
		write(Vector2(28, y + 21), Words.capital(told.tier), Palette.INK, Look.BODY, true)
		write(Vector2(140, y + 21), Words.dollars(told.worth))
	var tall := _goods(Vector2(256, y + 10), told.goods, size.x - 266.0) + 18.0
	if not _measuring:
		_line(y + tall)
	return tall


func _none(_row_: Dictionary, y: float) -> float:
	if not _measuring:
		write_middle(Vector2(size.x / 2.0, y + 60), "Nothing here by that name", Palette.MUTED)
	return 120.0


## A text running on to more lines, `width` wide; how tall it is.
func _para(at: Vector2, words: String, width: float, colour := Palette.INK, size_ := Look.BODY, heavy := false, only_measure := false) -> float:
	var font := Look.bold() if heavy else Look.regular()
	if not _measuring and not only_measure:
		draw_multiline_string(font, at + Vector2(0, font.get_ascent(size_)), words, HORIZONTAL_ALIGNMENT_LEFT, width, size_, -1, colour)
	return font.get_multiline_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, width, size_).y


## A small icon with a few words after it; how wide it is.
func _mark(at: Vector2, icon: String, words: String, tip: String) -> float:
	var long := wide(words, 13)
	if not _measuring:
		write_middle(Vector2(at.x + 8, at.y), icon, Palette.BRONZE, 12)
		write(Vector2(at.x + 20, at.y), words, Palette.MUTED, 13)
		_spots.append([Rect2(at.x, at.y - 10, long + 22, 20), tip, "", ""])
	return long + 20.0


func _link(at: Vector2, words: String, colour: Color, tip: String, to: String, name_: String, size_ := Look.BODY) -> float:
	var long := wide(words, size_)
	if not _measuring:
		var spot := Rect2(at.x, at.y - 10, long, 20)
		write(at, words, colour, size_)
		if spot == _over:
			draw_line(Vector2(at.x, at.y + 9), Vector2(at.x + long, at.y + 9), colour, 1.0)
		_spots.append([spot, tip, to, name_])
	return long


## A good with its categories beside it, each saying what it is.
func _picture(good: String, corner: Vector2, side: float) -> void:
	Goods.draw_badged(self, good, corner, side)
	_spots.append([Rect2(corner, Vector2(Goods.wide(good, side), side)), _good_told.bind(good, corner, side, ""), "", ""])


## What is said of a good drawn at `corner`, then `more` of it, or of the category whose picture beside it the
## mouse is on.
static func _good_told(where: Vector2, good: String, corner: Vector2, side: float, more: String) -> String:
	where -= corner
	var on := Goods.at_place(good, side, where) if where.x <= Goods.wide(good, side) else good
	return Words.good_label(on) + (more if on == good else "")


## Goods with how much of each, running on to more lines: [[good, how much, since], ...]; how tall it is. Each
## leads to what the help says of it, a category to all that is in it.
func _goods(at: Vector2, list: Array, width: float) -> float:
	if list.is_empty():
		if not _measuring:
			write(at + Vector2(0, 10), "-", Palette.MUTED)
		return LINE
	var x := 0.0
	var y := 0.0
	for each in list:
		var since: String = each[2] if each.size() > 2 else ""
		var words: String = each[1]
		var picture := Goods.wide(each[0], ICON)
		var long := picture + 4.0 + wide(words)
		var after := "" if since == "" else cut(" (%s)" % since, width - long, 12)
		long += wide(after, 12)
		if x > 0.0 and x + long > width:
			x = 0.0
			y += LINE
		if not _measuring:
			var spot := Rect2(at + Vector2(x - 2, y - 1), Vector2(long + 4, LINE - 1))
			if spot == _over:
				box(spot, Palette.BEIGE, 5.0)
			Goods.draw_badged(self, each[0], at + Vector2(x, y), ICON)
			write(at + Vector2(x + picture + 4.0, y + 10), words)
			write_right(at + Vector2(x + long, y + 10), after, Palette.MUTED, 12)
			var about: Dictionary = Words.goods()[each[0]]
			var more := "\n%s a month%s" % [words, "\nWanted from %s" % since if since != "" else ""]
			_spots.append([spot, _good_told.bind(each[0], at + Vector2(x, y), ICON, more), "Goods" if about.has("one") or not about.fits.is_empty() else "", each[0]])
		x += long + 13.0
	return y + LINE


## Kinds of building one after another, a works standing for its big and mega ones too; how tall it is.
func _names(at: Vector2, list: Array, width: float) -> float:
	if list.is_empty():
		return _para(at, "every building", width, Palette.MUTED)
	var shown: Array = []
	var held := {}
	for each in list:
		var base: String = Buildings.kinds().get(each, {}).get("base", each)
		if base != each and base in list:
			held[base] = "%s, %s" % [held.get(base, "\n" + base), each]
		else:
			shown.append(each)
	var x := 0.0
	var y := 0.0
	for number in shown.size():
		var each: String = shown[number]
		var known := Buildings.kinds().has(each)
		var drawn: Array = [] if known else each.get_slice("(", 1).trim_suffix(")").split(", ")
		var words := each if known else each.get_slice(" (", 0)
		if number < shown.size() - 1:
			words += ","
		var long: float = wide(words, 14) + 13.0 * drawn.size()
		if long > width:
			words = cut(words, width - 13.0 * drawn.size(), 14)
			long = width
			held[each] = held.get(each, "\n" + each)
		if x > 0.0 and x + long > width:
			x = 0.0
			y += 20.0
		var there := at + Vector2(x, y + 9)
		if known:
			_link(there, words, Buildings.rarity(each), Buildings.rarity_told(each) + held.get(each, ""), "Buildings", each, 14)
		else:
			_link(there, words, Palette.MUTED, "As a %s good" % " or ".join(drawn), "chapter", "Ports", 14)
			for dot in drawn.size() if not _measuring else 0:
				disc(there + Vector2(long - 13.0 * (drawn.size() - dot) + 9.0, 1), 4.0, TIERS[drawn[dot]])
		x += long + 5.0
	return y + 20.0


func _spot_at(where: Vector2) -> Array:
	for spot in _spots:
		if spot[0].has_point(where):
			return spot
	return []


func tip_at(where: Vector2) -> String:
	var spot := _spot_at(where)
	if spot.is_empty():
		return ""
	return spot[1].call(where) if spot[1] is Callable else spot[1]


func _point(at: Rect2) -> void:
	if at != _over:
		_over = at
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var spot := _spot_at(event.position)
		var leads: bool = not spot.is_empty() and spot[2] != ""
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if leads else Control.CURSOR_ARROW
		_point(spot[0] if leads else Rect2())
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var spot := _spot_at(event.position)
		if not spot.is_empty() and spot[2] != "":
			Sound.play("press")
			data.follow.call(spot[2], spot[3])
			Rows.acted()
			accept_event()
