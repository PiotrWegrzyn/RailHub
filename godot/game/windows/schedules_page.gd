## The schedules' tab of the trains window: every schedule in a list, and the one open: its name and
## trains, how its refuelling stops are set, and its stops as cards beside the map, each with the cars the
## trains take on there, their locks, the goods they can load and what the next stop wants.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")
const Bit := preload("kit/bit.gd")
const Bits := preload("kit/bits.gd")
const Sound := preload("kit/sound.gd")
const Answers := preload("answers.gd")
const Engines := preload("engines.gd")
const TrainRow := preload("train_row.gd")
const CarChip := preload("car_chip.gd")
const CargoCounts := preload("cargo_counts.gd")
const FlowCard := preload("flow_card.gd")
const OfferCard := preload("offer_card.gd")
const RouteMap := preload("route_map.gd")
const Split := preload("split.gd")
const Told := preload("data/told.gd")

const LIST_SHARE := 0.34
const GAP := 6
## How tall a schedule's top line is: as its Done button, so that nothing moves when that comes.
const TOP := 37.0
const LABEL := 124.0
const ROWS_SHOWN := 5
const SMALL := 25.0
const WANTED := Color("5F9A3C")
## The least height of its stops and map: in a window too low for that all of the schedule scrolls.
const LEAST_STOPS := 240.0
const ROUNDS_TIP := "What its trains' last whole rounds earned together: their cargo's worth where it was unloaded, less their fuel and car trips"

var window: Node
var chosen := ""

var _dragged := 0.0
var _by_wanted := true
var _setting_up := false
## The schedule shown last, or "" once the page was left.
var _seen := ""
var _held := ""
## Which stops' cards are open, by schedule, as the player left them; the rest, null here, are open but for
## those only for refuelling.
var _open_cards: Dictionary = {}
var _generation: Dictionary = {}
var _sorted := "Train"
var _descending := false
var _over_stop := -1


## Shows a schedule with the cards of its stops open but for those only for refuelling.
func open(id: String) -> void:
	chosen = id
	_open_cards.erase(id)


func make() -> void:
	var done: Dictionary = window.stage.act("new_schedule")
	if done.has("schedule"):
		open(done.schedule)


## Has the trains of the schedule open wait at their stops while the player changes it.
func hold(shown: bool) -> void:
	if not shown:
		_seen = ""
		_setting_up = false
		_over_stop = -1
	var wanted := chosen if shown and _setting_up else ""
	if wanted != _held:
		_held = wanted
		Answers.act("hold_schedule", {"schedule": wanted})


## Whether trains wait at their stops for the player to be done with their schedule.
func holds() -> bool:
	return _held != ""


## Does something to the schedule open. Once that changed the player's own stops, and not only those the game puts
## in, its trains wait until the player is done.
func _change(what: String, args := {}) -> void:
	var before := _own_stops()
	if window.stage.act(what, {"schedule": chosen}.merged(args)).ok and _own_stops() != before:
		_setting_up = true


## The stops the player gave the schedule, each with what it is for and what it loads.
func _own_stops() -> Array:
	var told: Variant = Answers.ask("schedule", {"schedule": chosen, "generation": 0})
	return [] if told == null else told.stops.filter(func(stop: Dictionary) -> bool: return not stop.auto).map(func(stop: Dictionary) -> Array:
		return [stop.cell, stop.refuel_only, stop.cars.map(func(car: Dictionary) -> Array: return [car.goods, car.generation, car.waits])])


func _ask() -> Variant:
	Answers.act("settle_schedule", {"schedule": chosen})
	return Answers.ask("schedule", {"schedule": chosen, "generation": _generation.get(chosen, 0)})


func build(ui: Rows) -> void:
	var all: Array = Answers.ask("schedules")
	if not all.any(func(each: Dictionary) -> bool: return each.id == chosen):
		chosen = all[0].id if not all.is_empty() else ""
	var wide := Split.width(ui.box.size.x, _dragged, LIST_SHARE)
	if wide <= 0.0:
		return
	var halves := ui.row({"gap": GAP, "down": true, "fill": true})
	_list(halves.column({"fill": false, "width": wide, "down": true}), all)
	halves.draw(Split, {"moved": func(to: float) -> void: _dragged = to})
	var side: Rows = window.pane(halves)
	if chosen == "":
		window.hint(side, "Press New schedule, give it two stations joined by track and cars to carry, then buy a train for it. More trains can run the same schedule.")
	else:
		_schedule(side, _ask(), ui.box.size.x - wide - Split.WIDE - 2.0 * GAP)


func _list(ui: Rows, all: Array) -> void:
	var top := ui.row()
	top.button("%s  New schedule" % Icons.PLUS, make, {"name": "new_schedule", "lock": true})
	window.buy_button(top, chosen)
	var widths := [44.0, 40.0, 84.0]
	var heads := ui.row({"gap": 8})
	heads.space(2)
	heads.text("Schedule", "muted small", {"fill": true})
	for number in 3:
		heads.text(["Trains", "Stops", "Last rounds"][number], "muted small", {"width": widths[number], "text": "right", "tip": ROUNDS_TIP if number == 2 else ""})
	heads.space(Rows.BAR)
	var lines := ui.scroll({"reserve": true})
	lines.box.add_theme_constant_override("separation", 1)
	for each in all:
		if lines.out_of_view():
			continue
		var line := lines.entry(each.id == chosen, open.bind(each.id), {"name": "schedule:" + each.id})
		var wrong: bool = each.problem != ""
		var words := line.column({"gap": 1, "fill": true})
		var title: Label = words.text(("%s  " % Icons.EXCLAMATION_TRIANGLE if wrong else "") + each.title, ("loss" if wrong else "") + (" bold" if each.id == chosen else ""), {"cut": true, "tip": each.title})
		_tell_if_cut(title)
		if wrong:
			title.set_meta("tip", (title.get_meta("tip") + "\n" if title.has_meta("tip") else "") + each.problem)
		words.draw(CargoCounts, {"carries": each.carries.slice(0, 4), "hint": "taken on over its round"})
		line.text(str(int(each.trains)), "", {"width": widths[0], "text": "right", "stand": "middle"})
		line.text(str(int(each.stops)), "", {"width": widths[1], "text": "right", "stand": "middle"})
		var earned: Variant = each.last_rounds
		line.text("-" if earned == null else Words.dollars(earned), "", {"width": widths[2], "text": "right", "stand": "middle",
			"colour": Palette.MUTED if earned == null else Palette.money(earned), "tip": "" if earned == null else ROUNDS_TIP})
	window.stay_scrolled(lines, "schedules")


## Leaves a text its tip, which has all of it, only where it is cut short.
static func _tell_if_cut(label: Label) -> void:
	if label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x <= maxf(label.size.x, label.custom_minimum_size.x):
		label.remove_meta("tip")


# --- the schedule open --------------------------------------------------------------------------------


func _schedule(ui: Rows, told: Dictionary, room: float) -> void:
	# one that comes up with no cars yet has its trains wait at once
	if _seen != told.id:
		_seen = told.id
		_setting_up = not told.stops.any(func(stop: Dictionary) -> bool: return not stop.cars.is_empty())
	var stage: Node = window.stage
	var trains: Array = window._told.trains.filter(func(t: Dictionary) -> bool: return t.schedule == told.id)
	var top := ui.row({"height": TOP})
	var title: Label = top.text(told.title, "bold", {"cut": true, "size": 17, "tip": told.title, "stand": "middle"})
	window.rename(top, told.label if told.label != "" else told.title, told.label != "", "Name this schedule", "Use its stations' name", "", func(to: String) -> void: stage.act("rename_schedule", {"schedule": told.id, "label": to}))
	top.push()
	if _setting_up and not trains.is_empty():
		top.button("%s  Done" % Icons.CHECK, func() -> void: _setting_up = false, {"look": "Main", "name": "schedule_done",
			"tip": "Its trains wait at their stops while you change it. Done lets them go, as does leaving this schedule or closing the window"})
	window.buy_button(top, told.id)
	var others: Array = window._told.trains.filter(func(t: Dictionary) -> bool: return t.schedule != told.id)
	top.menu("%s  Add a train" % Icons.PLUS, func() -> Array: return others.map(func(t: Dictionary) -> Dictionary: return {"text": t.title, "trailing": "from " + t.schedule_title if t.schedule_title != "" else "", "value": t.id}),
		func(id: String) -> void: stage.act("join_schedule", {"train": id, "schedule": told.id}),
		{"off": others.is_empty(), "tip": "Move a train here from its schedule: it finishes its round first, then runs to this one's first stop, off the map for as long as the way there takes"})
	top.button("%s  Delete" % Icons.TRASH, func() -> void:
		stage.act("delete_schedule", {"schedule": told.id})
		chosen = "", {"look": "Danger", "off": not trains.is_empty(), "tip": "Delete this schedule" if trains.is_empty() else "Move or sell its trains first"})
	# the pencil stands by the name, which is cut short only where the buttons leave it no more room
	title.custom_minimum_size.x = minf(ceilf(Bit.wide(told.title, 17, true)) + 1.0, maxf(room - top.box.get_combined_minimum_size().x, 0.0))
	_tell_if_cut(title)
	_refuelling(ui, told)
	if told.problem != "":
		ui.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, told.problem], "loss", {"wrap": true})
	_trains(ui, trains)
	var halves := ui.row({"gap": 12, "down": true, "fill": true, "height": LEAST_STOPS})
	var stops := halves.column({"down": true, "weight": 0.58})
	var order := stops.row({"gap": 5})
	order.text("Goods by", "muted", {"stand": "middle"})
	order.toggle("wanted next", _by_wanted, func() -> void: _by_wanted = true, {"tip": "The goods the next stop wants most first"})
	order.toggle("waiting here", not _by_wanted, func() -> void: _by_wanted = false, {"tip": "The goods the most of waits here first"})
	order.push()
	order.text("How cars load", "muted", {"stand": "middle"})
	order.help(tell_guide.bind(Engines.told().loading), {"stand": "middle"})
	var cards := stops.scroll()
	_stops(cards, told)
	window.stay_scrolled(cards, "stops")
	halves.draw(RouteMap, window.map_data("schedule " + told.id, {"schedule": told.id}, told.stops, true, func(cell: Vector2i) -> void: _change("add_stop", {"cell": cell})), {"weight": 0.42})


## Fills a tip with a small guide: under each head, names at the left and what to know of each beside them.
static func tell_guide(ui: Rows, guide: Array) -> void:
	for part in guide:
		ui.section(part.head)
		var lines := ui.grid(2, {"gap": 5})
		for line in part.lines:
			lines.text(line[0], "bronze", {"width": 128, "stand": "top"})
			lines.text(line[1], "", {"wrap": true, "width": 360})


func _refuelling(ui: Rows, told: Dictionary) -> void:
	var line := ui.row()
	if told.by_hand:
		line.text("%s  Refuelling stops by hand" % Icons.FIRE, "muted", {"stand": "middle"})
		line.button("Let the game set them", func() -> void: _change("set_refuelling", {"by_hand": false}),
			{"tip": "Takes out every refuelling stop and puts in those its weakest train needs, planned again whenever its stops, its trains or the track change"})
		return
	line.text("%s  Refuelling stops by the game%s%s" % [Icons.FIRE, Words.DOT, "fuel for %s cells" % Words.number(told.tank) if told.tank > 0.0 else "none needed"], "muted",
		{"tip": "The fewest stations on the way for its weakest train that can make the round, planned again whenever its stops, its trains or the track change. Changing one of them sets them all by hand from then on."})


func _trains(ui: Rows, trains: Array) -> void:
	ui.section(Words.count(trains.size(), "train"))
	if trains.is_empty():
		ui.text("This schedule has no trains.", "muted")
		return
	var most := TrainRow.most_cars(trains)
	var columns := ["Train", "Load", "Last round", "Cars"]
	var heads := ui.row()
	heads.space(0)
	heads.draw(TrainRow.Heads, {"most": most, "shown": columns, "sorted": _sorted, "descending": _descending, "sort": func(name_: String) -> void:
		_descending = name_ == _sorted and not _descending
		_sorted = name_})
	heads.space(Rows.BAR)
	window.sort(trains, _sorted, _descending)
	var tall := (TrainRow.TALL + 11.0) * mini(trains.size(), ROWS_SHOWN)
	var lines := ui.scroll({"height": tall, "reserve": true})
	(lines.box.get_parent().get_parent() as Control).size_flags_vertical = Control.SIZE_FILL
	lines.box.add_theme_constant_override("separation", 1)
	for each in trains:
		lines.entry(false, func() -> void:
			window.train = each.id
			window.maximized = false
			window.tab = 0).draw(TrainRow, {"train": each, "most": most, "shown": columns})
	window.stay_scrolled(lines, "trains")


# --- its stops ----------------------------------------------------------------------------------------


func _stops(ui: Rows, told: Dictionary) -> void:
	var opened: Array = _open_cards.get_or_add(told.id, [])
	opened.resize(told.stops.size())
	for number in told.stops.size():
		var open_: bool = not told.stops[number].refuel_only if opened[number] == null else opened[number]
		# a card that would show the same again is left as it is
		var shows := [told.id, number, told.stops.size(), told.stops[number], told.places, told.generation, _generation.get(told.id, 0), open_, _over_stop == number, _by_wanted, ui.box.size.x]
		if ui.at < ui.box.get_child_count() and ui.box.get_child(ui.at).get_meta("shows", []) == shows:
			ui.at += 1
			continue
		_stop(ui, told, number, open_)
		ui.box.get_child(ui.at - 1).set_meta("shows", shows)
	var line := ui.row()
	var last: Variant = told.stops[-1].cell if not told.stops.is_empty() else null
	var choices: Array = window.stations().filter(func(s: Dictionary) -> bool: return s.cell != last)
	if choices.is_empty():
		line.text("Build stations to give it stops.", "muted")
		return
	choices.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.name.naturalnocasecmp_to(b.name) < 0)
	line.menu("%s  Add a stop" % Icons.PLUS, func() -> Array: return choices.map(func(s: Dictionary) -> Dictionary: return {"text": s.name, "value": s.cell, "name": "stop:" + s.name}),
		func(cell: Vector2i) -> void: _change("add_stop", {"cell": cell}), {"name": "add_stop"})
	line.text("A schedule needs a second stop to run." if told.stops.size() == 1 else "or click one on the map", "muted", {"stand": "middle"})


func _stop(ui: Rows, told: Dictionary, number: int, open_: bool) -> void:
	var stop: Dictionary = told.stops[number]
	var over := _over_stop == number
	var card := ui.card({"rim": Palette.BRONZE_DARK if over else Palette.HAIRLINE, "rim_width": 3 if over else 1, "room": Vector2(10, 8)})
	var plate: Control = card.box.get_parent()
	plate.set_drag_forwarding(Callable(), _may_drop.bind(number), _dropped.bind(number))
	if not plate.mouse_exited.is_connected(_no_drop):
		plate.mouse_exited.connect(_no_drop)
	_stop_head(card, told, number, open_)
	if stop.warning != "":
		card.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, stop.warning], "loss", {"wrap": true})
	if not open_:
		return
	if told.stops.size() == 1:
		_first_supply(card, stop)
	elif stop.refuel_only:
		card.text("%s  Only refuels: its cars ride on to %s" % [Icons.FIRE, stop.onward], "muted", {"wrap": true})
	else:
		_cars(card, told, number)
		if stop.last_ride != null:
			var ride := card.row()
			ride.text("Last ride", "muted", {"width": LABEL})
			ride.text(Words.dollars(stop.last_ride), "", {"colour": Palette.money(stop.last_ride),
				"tip": "What the last train's ride from here to %s earned: its cargo's worth where it was unloaded, less its fuel and car trips" % stop.onward})
		_offers(card, told, number)
		_wants(card, stop)


func _stop_head(ui: Rows, told: Dictionary, number: int, open_: bool) -> void:
	var stop: Dictionary = told.stops[number]
	var line := ui.row({"gap": 5})
	line.knob(Icons.CARET_DOWN if open_ else Icons.CARET_RIGHT, func() -> void: _open_cards[told.id][number] = not open_, {"size": SMALL, "tip": "Fold this stop away" if open_ else "Show this stop's cars and goods"})
	var note := ""
	if not open_ and told.stops.size() > 1:
		var locked: int = stop.cars.filter(func(car: Dictionary) -> bool: return car.waits).size()
		var waits := "" if locked == 0 else ", all wait to fill" if locked == stop.cars.size() else ", %d wait to fill" % locked
		note = ("refuels, set by the game" if stop.auto else "only refuels") if stop.refuel_only else "%s to %s%s" % [Words.count(stop.cars.size(), "car"), stop.onward, waits]
	line.draw(Grip, {"number": number, "name": stop.name, "auto": stop.auto, "note": note}, {"fill": true})
	line.knob(Icons.FIRE, func() -> void:
		_open_cards[told.id][number] = open_
		_change("set_refuel_only", {"stop": number, "on": not stop.refuel_only}), {"size": SMALL, "on": stop.refuel_only,
		"tip": "Only refuels here: on. Its cars ride on with their goods, passengers and mail" if stop.refuel_only else "Only refuel here: off. Click for a way longer than the engine carries fuel for: the train only takes on fuel here and goes on with its cars"})
	line.knob(Icons.ARROW_UP, _move.bind(number, number - 1), {"size": SMALL, "off": number == 0, "tip": "Call here one stop earlier, with its cars"})
	line.knob(Icons.ARROW_DOWN, _move.bind(number, number + 1), {"size": SMALL, "off": number == told.stops.size() - 1, "tip": "Call here one stop later, with its cars"})
	line.knob(Icons.TIMES, func() -> void:
		_open_cards.erase(told.id)
		_change("remove_stop", {"stop": number}), {"size": SMALL, "tip": "Remove this stop"})


func _move(from: int, to: int, dragged := false) -> void:
	var opened: Array = _open_cards[chosen]
	opened.insert(to, opened.pop_at(from))
	_change("move_stop", {"from": from, "to": to, "dragged": dragged})


func _may_drop(_at: Vector2, dragged: Variant, number: int) -> bool:
	var may: bool = dragged is Dictionary and dragged.has("stop") and dragged.stop != number
	if may and _over_stop != number:
		_over_stop = number
		window.stage.refresh_soon(false)
	return may


func _dropped(_at: Vector2, dragged: Variant, number: int) -> void:
	_over_stop = -1
	_move(dragged.stop, number, true)
	Rows.acted()


func _no_drop() -> void:
	_over_stop = -1


func _label(ui: Rows, words: String) -> void:
	_tell_if_cut(ui.text(words, "muted", {"width": LABEL, "cut": true, "tip": words, "stand": "middle"}))


## A station's name over what it does, as "Ashford" over "supplies".
func _named(ui: Rows, name_: String, does: String) -> void:
	ui.box.add_theme_constant_override("separation", 1)
	_tell_if_cut(ui.text(name_, "muted", {"width": LABEL, "cut": true, "tip": name_}))
	ui.text(does, "muted small")


## What the only stop so far has to send on: one pointed at shows on the map where it is wanted, for the
## player to choose the next stop by.
func _first_supply(ui: Rows, stop: Dictionary) -> void:
	var line := ui.row()
	_named(line.column({"fill": false, "width": LABEL, "stand": "top"}), stop.name, "supplies")
	var side := line.column()
	if stop.supplies.is_empty():
		side.text("nothing made or waiting here yet", "muted")
		return
	side.text("Point at a good to see on the map where it is wanted", "muted", {"wrap": true})
	var cards := side.flow({"gap": 10})
	for flow in stop.supplies:
		cards.draw(OfferCard, {"flow": flow, "caption": "", "off": false, "pointed": window.point, "tip": FlowCard.told(flow)})


func _cars(ui: Rows, told: Dictionary, number: int) -> void:
	var stop: Dictionary = told.stops[number]
	var full: bool = stop.cars.size() >= int(told.most_cars)
	var line := ui.row()
	_label(line, "Cars to %s" % stop.onward)
	var chips := line.flow({"gap": 5})
	var locked: int = stop.cars.filter(func(car: Dictionary) -> bool: return car.waits).size()
	if not stop.cars.is_empty():
		chips.draw(BigLock, {"locked": locked, "cars": stop.cars.size(), "lock": func(on: bool) -> void: _change("wait_for_all", {"stop": number, "on": on})}, {"name": "locks:%d" % number})
	for index in stop.cars.size():
		var car: Dictionary = stop.cars[index]
		var goods: Array = car.goods
		var tip := ""
		if goods.size() > 1:
			tip = "G%d car of %s: takes whichever pays best at the next stop. With its lock shut it waits for enough of one to fill it, and of several takes first one the station is full of, then one it is %s full of, then the best paid - click a good to take it off\nWeighs up to %s t full" % [car.generation, " or ".join(goods), Told.words().trains.nearly_full, Words.tonnes(car.tonnes)]
		else:
			tip = "G%d %s car of %s - click to remove\nWeighs %s t full" % [car.generation, goods[0], Words.amount_of(goods[0], car.capacity), Words.tonnes(car.tonnes)]
		var chip := {"goods": goods, "caption": Words.tonnes(car.tonnes) + " t", "copies": true, "lock": car.waits, "pointed": window.point,
			"lock_tip": "Waits here for this car to fill. Click to let it leave with what is ready" if car.waits else "Leaves with what is ready in this car. Click to wait here for it to fill",
			"locks": func(on: bool) -> void: _change("wait_for_car", {"stop": number, "car": index, "on": on}),
			"tip": tip + "\nDrag it to move it; drop a good on it to take either",
			"hit": func(good: String) -> void:
				if goods.size() > 1:
					_change("take_off", {"stop": number, "car": index, "good": good})
				else:
					_change("remove_car", {"stop": number, "car": index}),
			"drag": {"car": index, "of": number}, "says": "Drop it where it should go",
			"drops": _car_takes.bind(number, index, goods), "dropped": _car_got.bind(number, index)}
		if not full:
			chip.copy = func() -> void: _change("copy_car", {"stop": number, "car": index})
		chips.draw(CarChip, chip, {"name": "car:%d:%d" % [number, index]})
	for slot in range(stop.cars.size(), maxi(stop.cars.size(), int(told.places))):
		chips.draw(CarChip, {"goods": [], "empty": true, "copies": true, "lock": null, "caption": "", "drops": func(dragged: Variant) -> bool: return dragged is Dictionary and dragged.has("good"),
			"dropped": func(dragged: Dictionary, _after: bool) -> void: _add_car(number, dragged.good)})
	if not stop.cars.is_empty():
		var mixed: bool = stop.cars.any(func(car: Dictionary) -> bool: return car.goods.size() > 1)
		chips.space(4)
		var tail := chips.row({"stand": "middle"})
		tail.button("Clear", func() -> void: _change("clear_cars", {"stop": number}), {"stand": "middle", "tip": "Take every car off this stop"})
		tail.text("%s%s t full" % ["up to " if mixed else "", Words.tonnes(stop.tonnes)], "muted", {"stand": "middle",
			"tip": "What these cars weigh full. Each train takes them from the left while its engine has room for them and can pull them, by what each really loads"})
	if stop.taken.any(func(each: Dictionary) -> bool: return int(each.cars) < stop.cars.size()):
		var most := "at most " if stop.cars.any(func(car: Dictionary) -> bool: return car.goods.size() > 1) else ""
		var notes := PackedStringArray()
		var taken: Array = stop.taken.duplicate()
		taken.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.cars < b.cars)
		for each in taken:
			notes.append("trains behind a %s take %sthe first %d" % [Engines.title(each.engine), most, each.cars])
		var note := ui.row()
		note.space(LABEL)
		note.text(Words.capital("; ".join(notes)), "loss small", {"wrap": true,
			"tip": "A train takes a stop's cars from the left while its engine has room for them and can pull them full; the rest are for bigger engines. A car of several goods takes only one light enough for what the cars in front leave, or stays at the station"})


func _car_takes(dragged: Variant, number: int, _index: int, goods: Array) -> bool:
	if dragged is not Dictionary:
		return false
	if dragged.has("car"):
		return dragged.of == number
	return dragged.has("good") and dragged.mixes and goods.size() < Told.words().trains.mix_most and dragged.good not in goods and goods[0] not in ["passengers", "mail"]


func _car_got(dragged: Dictionary, after: bool, number: int, index: int) -> void:
	if dragged.has("good"):
		_change("take_too", {"stop": number, "car": index, "good": dragged.good})
		return
	var to := index + int(after)
	if dragged.car < to:
		to -= 1
	if to != dragged.car:
		_change("move_car", {"stop": number, "from": dragged.car, "to": to})


func _add_car(number: int, good: String) -> void:
	_change("add_car", {"stop": number, "good": good, "generation": _generation.get(chosen, 0)})


func _offers(ui: Rows, told: Dictionary, number: int) -> void:
	var stop: Dictionary = told.stops[number]
	var line := ui.row()
	var label := line.column({"fill": false, "width": LABEL, "stand": "middle"})
	_named(label, stop.name, "supplies")
	var newest := int(told.generation)
	var asked: int = mini(_generation.get(chosen, 0), newest)
	var choices: Array = []
	for generation in range(newest, 0, -1):
		choices.append({"text": "G%d (newest)" % generation if generation == newest else "G%d" % generation, "value": 0 if generation == newest else generation})
	label.pick("G%d" % (asked if asked > 0 else newest), choices, asked, func(to: int) -> void: _generation[chosen] = to, {"width": 66, "align": "left",
		"tip": "The generation of the cars a click adds: the newest by default, or an older one that holds less and weighs less, for light engines and hills"})
	if stop.offers.is_empty():
		line.text("nothing made or waiting here yet", "muted", {"stand": "middle"})
		return
	var full: bool = stop.cars.size() >= int(told.most_cars)
	var cards := line.flow({"gap": 10})
	var offers := _in_order(stop.offers)
	if _by_wanted:
		offers = offers.filter(func(offer: Dictionary) -> bool: return not offer.goes_back) + offers.filter(func(offer: Dictionary) -> bool: return offer.goes_back)
	for offer in offers:
		var paid: float = 0.0 if offer.goes_back else offer.pay
		var pay := Words.dollars(paid, paid < 100.0)
		var good: String = offer.flow.good
		var card := {"flow": offer.flow, "caption": "%s · %s t" % [pay, Words.tonnes(offer.tonnes)], "off": full, "by_train": offer.by_train, "pointed": window.point,
			"hit": _add_car.bind(number, good), "tip": _offer_tip(offer, stop, pay)}
		if offer.mixes or not full:
			card.drag = {"good": good, "mixes": offer.mixes}
			card.says = "Drop it on an empty place for a car of %s%s" % [good, ", or on a car to let it take that too" if offer.mixes else ""]
		if offer.wanted and not offer.goes_back:
			card.outline = WANTED
		cards.draw(OfferCard, card, {"name": "cargo:%d:%s" % [number, good]})


## The goods to load in the order the next stop uses most of them a month, or the most of them waits here,
## each order breaking its ties by the other.
func _in_order(offers: Array) -> Array:
	var keyed: Array = []
	for number in offers.size():
		var offer: Dictionary = offers[number]
		var key := [-offer.monthly_want, -offer.waiting, -offer.gathered] if _by_wanted else [-offer.waiting, -offer.gathered, -offer.monthly_want]
		keyed.append(key + [number, offer])
	keyed.sort()
	return keyed.map(func(each: Array) -> Dictionary: return each[-1])


func _offer_tip(offer: Dictionary, stop: Dictionary, pay: String) -> String:
	var flow: Dictionary = offer.flow
	var only: bool = offer.by_train > 0.0 and maxf(maxf(flow.amount, flow.most), maxf(flow.average, flow.last)) < 0.5
	var lines := PackedStringArray([Words.capital(flow.good) + "\nNone at this station" if only else FlowCard.told(flow)])
	if offer.by_train > 0.0:
		lines.append("This train brings up to %s from %s\nAdd a car for it to carry on what this station has no use for" % [Words.number(offer.by_train), stop.before])
	lines.append("A full car weighs %s t" % Words.tonnes(offer.tonnes))
	lines.append("All of it came from %s, which pays nothing to have it back" % stop.onward if offer.goes_back else "A unit pays %s at the next stop" % pay)
	return "\n".join(lines)


func _wants(ui: Rows, stop: Dictionary) -> void:
	var line := ui.row()
	_named(line.column({"fill": false, "width": LABEL, "stand": "middle"}), stop.onward, "demands")
	if stop.wants.is_empty():
		line.text("none", "muted")
		return
	var cards := line.flow({"gap": 10})
	for want in _wants_in_order(stop):
		cards.draw(FlowCard, {"flow": want.flow})


## What the next stop wants in the order of the first good loaded for it, or what it still wants most of
## first, that order breaking its ties.
func _wants_in_order(stop: Dictionary) -> Array:
	var goods := _in_order(stop.offers).map(func(offer: Dictionary) -> String: return offer.flow.good)
	var keyed: Array = []
	for number in stop.wants.size():
		var want: Dictionary = stop.wants[number]
		var need: String = want.flow.good
		var fits: Array = Words.goods()[need].fits
		var first := goods.find_custom(func(good: String) -> bool: return good in fits)
		keyed.append([-want.left if _by_wanted else 0.0, first, goods[first] != need, number, want])
	keyed.sort()
	return keyed.map(func(each: Array) -> Dictionary: return each[-1])


## A stop's number and name, by which its card is picked up and dropped on another to call there in its
## place, and at the end what the card folded away holds, left out where there is no room for it: {number,
## name, auto, note}
class Grip extends Bit:
	const NAME := 46.0

	func _init() -> void:
		mouse_default_cursor_shape = Control.CURSOR_DRAG
		mouse_filter = Control.MOUSE_FILTER_STOP
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(80, 24)

	func _draw() -> void:
		var middle := size.y / 2.0
		write(Vector2(0, middle), Icons.BARS, Palette.MUTED, 13)
		disc(Vector2(29, middle), 10.0, Palette.GUNMETAL)
		ring(Vector2(29, middle), 10.0, Palette.BRONZE, 1.5)
		write_middle(Vector2(29, middle), str(data.number + 1), Palette.BONE, 12, true)
		write(Vector2(NAME, middle), cut(data.name, size.x - NAME - 2.0, Look.BODY, true), Palette.INK, Look.BODY, true)
		if NAME + wide(data.name, Look.BODY, true) + 12.0 + wide(data.note, Look.SMALL) <= size.x:
			write_right(Vector2(size.x, middle), data.note, Palette.MUTED, Look.SMALL)

	func tip_at(_where: Vector2) -> String:
		var lines := PackedStringArray(["Drag it onto another stop to change the order"])
		if wide(data.name, Look.BODY, true) > size.x - NAME - 2.0:
			lines.insert(0, data.name)
		if data.auto:
			lines.append("The game put this refuelling stop in; changing it sets them all by hand")
		return "\n".join(lines)

	func _get_drag_data(_at: Vector2) -> Variant:
		set_drag_preview(CarChip.preview([], "%d  %s" % [data.number + 1, data.name]))
		return {"stop": data.number}


## The lock at the head of a stop's cars, having the train wait there for them all to fill or for none; a
## bronze ring round it shows how many of them it waits for: {locked, cars, lock}
class BigLock extends Bit:
	const WIDE := 32.0
	const FOOT := 13.0

	var _over := false

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		size_flags_vertical = Control.SIZE_SHRINK_END
		mouse_entered.connect(_lit.bind(true))
		mouse_exited.connect(_lit.bind(false))

	func _lit(on: bool) -> void:
		_over = on
		queue_redraw()

	func show_data(given: Variant) -> void:
		var same: bool = data != null and data.locked == given.locked and data.cars == given.cars
		data = given
		if not same:
			update_minimum_size()
			queue_redraw()

	func room() -> Vector2:
		return Vector2(WIDE + 6.0, WIDE + FOOT)

	func _draw() -> void:
		var middle := Vector2(WIDE / 2.0, WIDE / 2.0)
		var all: bool = data.locked == data.cars
		disc(middle + Vector2(0, 1), 13.5, Color(0.2, 0.12, 0.06, 0.25))
		disc(middle, 13.0, Palette.BRONZE_DARK if all else Color("212327"))
		disc(middle, 11.8, Palette.BRONZE_LIGHT if all else Palette.GUNMETAL_LIGHT if _over else Palette.GUNMETAL)
		write_middle(middle, Icons.LOCK if data.locked > 0 else Icons.UNLOCK, Palette.GUNMETAL if all else Palette.BONE, 14)
		if data.locked > 0 and not all:
			draw_arc(middle, 14.5, -PI / 2.0, -PI / 2.0 + TAU * data.locked / data.cars, 32, Palette.BRONZE, 3.0, true)
		write_middle(Vector2(WIDE / 2.0, WIDE + FOOT / 2.0 + 0.5), "all" if all else "%d of %d" % [data.locked, data.cars] if data.locked > 0 else "none", Palette.MUTED, 10)

	func tip_at(_where: Vector2) -> String:
		if data.locked == data.cars:
			return "Waits here until every car is full, however long that takes. Click to let them all leave with what is ready"
		if data.locked > 0:
			return "Waits here until %d of its %d cars are full, the ones with a shut lock over them; the others load what comes meanwhile. Click to wait for every car" % [data.locked, data.cars]
		return "Leaves with what is ready: no car waits to fill. Click to wait here until every car is full, or lock single cars over them"

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
			accept_event()
			Sound.play("press")
			data.lock.call(data.locked != data.cars)
			Rows.acted()
