## A train in a table: its engine's picture, its name over what it does now, the schedule it runs, what it
## weighs against the most its engine pulls, what its last round earned, and its cars, each filled by its
## load. A table's heads (Heads) stand over the same columns.
## data: {train, most (the most cars a train of the table pulls), shown (its columns' names)}
extends "kit/bit.gd"

const Engines := preload("engines.gd")
const CarChip := preload("car_chip.gd")

const TALL := 42.0
const PICTURE := Vector2(58, 32)
const NAMES := PICTURE.x + 9.0
const WAGON := Vector2(12, 18)
const LAST_TIP := "What its last whole round earned: its cargo's worth where it was unloaded, less its fuel and car trips"
const LOAD_TIP := "What its cars and their load weigh now, against the most its engine pulls"
## The room between two columns, and the least a column can be made.
const GAP := 10.0
const LEAST := {"Train": NAMES + 60.0, "Schedule": 60.0, "Load": 60.0, "Last round": 60.0}

## How wide the player made columns, by name.
static var given := {}


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func show_data(told: Variant) -> void:
	super(told.merged({"given": given.duplicate()}))


func room() -> Vector2:
	return Vector2(60, TALL)


## How wide each column is in this much room, by name: the train's takes what the others leave.
static func columns(room_: float, most: int, shown: Array) -> Array:
	var fixed := {"Load": 88.0, "Last round": 82.0}.merged(given, true)
	fixed["Cars"] = maxf(most * (WAGON.x + 1.0), wide("no cars", 14)) + 2.0
	var left := room_ - GAP * (shown.size() - 1)
	for name_: String in shown:
		left -= fixed.get(name_, 0.0)
	if "Schedule" in shown and not fixed.has("Schedule"):
		fixed["Schedule"] = left * 0.36
		left -= fixed["Schedule"]
	var found: Array = []
	for name_: String in shown:
		found.append([name_, maxf(left, LEAST["Train"]) if name_ == "Train" else fixed[name_]])
	return found


## Moves the line before a column by so much: the column at its left takes from the one at its right. The cars take
## what they need, so past them it is the train that gives.
static func move_line(number: int, by: float, room_: float, most: int, shown: Array) -> void:
	var all := columns(room_, most, shown)
	var before: Array = all[number - 1]
	var after: Array = all[number] if all[number][0] != "Cars" else all[0]
	by = clampf(by, minf(LEAST[before[0]] - before[1], 0.0), maxf(after[1] - LEAST[after[0]], 0.0))
	for side: Array in [[before, by], [after, -by]]:
		if side[0][0] != "Train":
			given[side[0][0]] = side[0][1] + side[1]


## The most cars any of these trains pulls.
static func most_cars(trains: Array) -> int:
	return trains.reduce(func(most: int, train: Dictionary) -> int: return maxi(most, train.cars.size()), 0)


func _place(name_: String) -> Vector2:
	var x := 0.0
	for column in columns(size.x, data.most, data.shown):
		if column[0] == name_:
			return Vector2(x, column[1])
		x += column[1] + GAP
	return Vector2(-1, 0)


func _draw() -> void:
	var train: Dictionary = data.train
	var middle := size.y / 2.0
	Engines.draw(self, train.engine, int(train.get("look", 0)), Rect2(Vector2(0, middle - PICTURE.y / 2.0), PICTURE), train.category)
	var most := _place("Train").y - NAMES
	write(Vector2(NAMES, middle - 9.0), _named(train.title, most), Palette.INK, Look.BODY, true)
	write(Vector2(NAMES, middle + 9.5), cut(train.doing, most, Look.SMALL), Palette.CHERRY if train.stuck else Palette.MUTED, Look.SMALL)
	var at := _place("Schedule")
	if at.x >= 0.0:
		_schedule(at, middle, train.schedule_title if train.schedule_title != "" else "-")
	at = _place("Load")
	if at.x >= 0.0:
		write(Vector2(at.x, middle), "%s / %s t" % [Words.tonnes(train.tonnes), Words.tonnes(train.most_tonnes)], Palette.MUTED, 14)
	at = _place("Last round")
	if train.last_round == null:
		write_right(Vector2(at.x + at.y, middle), "-", Palette.MUTED)
	else:
		write_right(Vector2(at.x + at.y, middle), Words.dollars(train.last_round), Palette.money(train.last_round))
	at = _place("Cars")
	if train.cars.is_empty():
		write(Vector2(at.x, middle), "no cars", Palette.MUTED, 14)
	for number in train.cars.size():
		_wagon(Rect2(Vector2(at.x + number * (WAGON.x + 1.0), middle - WAGON.y / 2.0), WAGON), train.cars[number])


## A name as it fits, cut short before the number that tells the trains of one engine apart.
static func _named(title: String, most: float) -> String:
	var number := title.substr(title.rfind(" "))
	if not number.strip_edges().is_valid_int():
		number = ""
	return cut(title.trim_suffix(number), most - wide(number, Look.BODY, true), Look.BODY, true) + number


func _schedule(at: Vector2, middle: float, name_: String) -> void:
	var lines := _lines(name_, at.y)
	for number in lines.size():
		write(Vector2(at.x, middle + 18.0 * number - 9.0 * (lines.size() - 1)), cut(lines[number], at.y, 14), Palette.MUTED, 14)


## A schedule's name on one line, or on two when it is long: where it runs from over where it runs to.
static func _lines(name_: String, across: float) -> PackedStringArray:
	var parted := name_.find(" – ")
	if wide(name_, 14) <= across or parted < 0:
		return [name_]
	return [name_.left(parted + 2), name_.substr(parted + 3)]


func _wagon(box_: Rect2, car: Dictionary) -> void:
	box(box_, CarChip.EMPTY, 3.0)
	var good: String = car.good
	var held: float = car.load
	var size_: float = car.capacity
	var gathering: bool = not car.gathering.is_empty()
	if gathering:
		good = car.gathering[0][0]
		held = car.gathering[0][1]
		size_ = car.gathering[0][2]
	var share := clampf(held / maxf(size_, 1e-6), 0.0, 1.0)
	if share > 0.0:
		var tall := box_.size.y * share
		draw_style_box(Look.flat(Color(CarChip.LOADED, 0.45 if gathering else 1.0), minf(3.0, tall / 2.0)), Rect2(box_.position.x, box_.end.y - tall, box_.size.x, tall))
	if car.dining:
		write_middle(box_.get_center(), Icons.COFFEE, Palette.INK, 9)
	else:
		Goods.draw(self, good, box_.get_center() - Vector2(5.5, 5.5), 11.0)
	box(box_, Palette.CLEAR, 3.0, CarChip.EDGE, 1)


## The names tell more only where they are cut short.
func tip_at(where: Vector2) -> String:
	var train: Dictionary = data.train
	for column in columns(size.x, data.most, data.shown):
		var at := _place(column[0])
		if where.x < at.x or where.x > at.x + at.y:
			continue
		match column[0]:
			"Train":
				var short := maxf(wide(train.title, Look.BODY, true), wide(train.doing, Look.SMALL)) > at.y - NAMES
				return "%s\n%s" % [train.title, train.doing] if short else ""
			"Schedule":
				var short := Array(_lines(train.schedule_title, at.y)).any(func(line: String) -> bool: return wide(line, 14) > at.y)
				return train.schedule_title if short else ""
			"Load":
				return LOAD_TIP
			"Last round":
				return LAST_TIP
			"Cars":
				var number := int((where.x - at.x) / (WAGON.x + 1.0))
				return car_tip(train.cars[number]) if number < train.cars.size() else ""
	return ""


static func car_tip(car: Dictionary) -> String:
	if car.dining:
		return "Dining car"
	if not car.gathering.is_empty():
		return gathering_tip(car.gathering)
	return "%s: %s of %s %s" % [car.good, Words.number(car.load), Words.number(car.capacity), units(car.good, car.capacity)]


## What so many units of a good are called: 1 plane, 144 sacks.
static func units(good: String, amount: float) -> String:
	var told: Dictionary = Words.goods()[good]
	return told.one if roundi(amount) == 1 else told.many


## What a car waiting for enough of one of its goods waits for.
static func gathering_tip(goods: Array) -> String:
	var lines := PackedStringArray(["Waits until the station holds enough of one good to fill it:"])
	for each in goods:
		if each[1] >= 0.5 or each == goods[0]:
			lines.append("%s %d of %s" % [each[0], mini(roundi(each[1]), ceili(each[2]) - 1), Words.number(each[2])])
	return "\n".join(lines)


## The heads of the columns: a click sorts by one, another turns the order round, and the lines between them can be
## dragged.
## data: {most, shown, sorted, descending, sort (called with the name)}
class Heads extends "kit/bit.gd":
	const Rows := preload("kit/rows.gd")
	const NEAR := 5.0

	var _line := 0

	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	func show_data(given_: Variant) -> void:
		data = given_
		update_minimum_size()
		queue_redraw()

	func _table() -> GDScript:
		return load("res://game/windows/train_row.gd")

	func _columns() -> Array:
		return _table().columns(size.x, data.most, data.shown)

	func room() -> Vector2:
		return Vector2(60, 20)

	func _draw() -> void:
		var x := 0.0
		for column in _columns():
			var on: bool = column[0] == data.sorted
			var words: String = column[0] + (("  " + (Icons.CARET_DOWN if data.descending else Icons.CARET_UP)) if on else "")
			var ink := Palette.BRONZE_DARK if on else Palette.MUTED
			if x > 0.0:
				draw_line(Vector2(x - GAP / 2.0, 2.0), Vector2(x - GAP / 2.0, size.y - 2.0), Palette.HAIRLINE)
			if column[0] in data.get("right", ["Last round"]):
				write_right(Vector2(x + column[1], size.y / 2.0), words, ink, Look.SMALL, on)
			else:
				write(Vector2(x, size.y / 2.0), words, ink, Look.SMALL, on)
			x += column[1] + GAP

	## The number of the column whose line before it is at a place, or 0.
	func _line_at(x: float) -> int:
		var edge := 0.0
		var all := _columns()
		for number in all.size():
			if number > 0 and absf(x - edge + GAP / 2.0) <= NEAR:
				return number
			edge += all[number][1] + GAP
		return 0

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseMotion and _line == 0:
			mouse_default_cursor_shape = Control.CURSOR_HSIZE if _line_at(event.position.x) > 0 else Control.CURSOR_POINTING_HAND
		elif event is InputEventMouseMotion:
			_table().move_line(_line, event.relative.x, size.x, data.most, data.shown)
			Rows.acted()
			accept_event()
		elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
			_line = _line_at(event.position.x) if event.pressed else 0
			accept_event()
			if not event.pressed or _line > 0:
				return
			var x := 0.0
			for column in _columns():
				if event.position.x < x + column[1] + GAP / 2.0:
					data.sort.call(column[0])
					Rows.acted()
					return
				x += column[1] + GAP
