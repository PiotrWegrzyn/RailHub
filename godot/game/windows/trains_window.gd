## The trains window. On its first tab every train in a table at the left, sorted and picked to upgrade or
## sell together, and at its right the train chosen: what it does and pulls, what its ride earns, its stops
## and where it runs on a paper map. On its second tab the schedules (schedules_page.gd).
extends "kit/window.gd"

const Engines := preload("engines.gd")
const TrainRow := preload("train_row.gd")
const CarChip := preload("car_chip.gd")
const CargoCounts := preload("cargo_counts.gd")
const RouteMap := preload("route_map.gd")
const Split := preload("split.gd")
const SchedulesPage := preload("schedules_page.gd")
const Told := preload("data/told.gd")

const TABS := ["Trains", "Schedules"]
const LIST_SHARE := 0.52
const ANY := "Any schedule"
const FIRST_TIP := "Sends it on to its next stop at once: it takes the way from every train holding any of it and runs on, past trains standing in its way, keeping behind only a train ahead going its way. For untangling a jam."
const CARGO_WORTH := "Goods earn their freight for what the buildings around would take at once; the rest waits at the station. Passengers and mail pay theirs up to as many as the buildings around want a month."
const STATIONS_EVERY := 1.0
## How often all the trains are asked for, in seconds, unless the player did something: with many it takes a while.
const TRAINS_EVERY := 0.5
## The room beside a train's name for its picture and the buttons on both sides of it.
const BESIDE_NAME := 240.0
## The least height of its stops and map: in a window too low for that all of the train scrolls.
const LEAST_STOPS := 150.0

var tab := 0
var train := ""
var maximized := false
## Only the trains of this schedule show, and only those calling at this station.
var only := ""
var calling: Variant = null
var schedules := SchedulesPage.new():
	set(to):
		schedules = to
		schedules.window = self

## The tab the page was filled for last.
var _built := 0
var _told: Dictionary = {}
var _picked: Dictionary = {}
var _sorted := "Train"
var _descending := false
var _shared := 0.0
## How far each list is scrolled, and how each map was left (route_map.gd).
var _scrolled: Dictionary = {}
var _views: Dictionary = {}
var _bill := false
var _good := ""
var _cash := 0.0
var _stations: Array = []
var _stations_at := -INF
var _told_at := -INF


func _init() -> void:
	stands = Stands.WHOLE
	scrolls = false
	keeps = ["tab", "train", "maximized", "only", "calling", "schedules", "_picked", "_sorted", "_descending", "_shared", "_scrolled", "_views", "_bill"]
	schedules.window = self


## The schedule open on the second tab.
var schedule: String:
	get: return schedules.chosen
	set(to): schedules.open(to)


func head() -> Dictionary:
	return {"title": "Trains", "icon": Icons.TRAIN, "subtitle": Words.count(_told.get("trains", []).size(), "train")}


func refresh() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if stage.fresh or now - _told_at >= TRAINS_EVERY:
		_told = Answers.ask("trains")
		_told_at = now
	_cash = Answers.ask("bar").cash
	super()
	schedules.hold(tab == 1)


## The screen a train is bought on goes with it.
func close() -> void:
	schedules.hold(false)
	var buying: Control = stage.window("buy")
	if buying != null:
		buying.close()
	super()


## Every station with what it has and wants, asked for only now and then, as there may be many.
func stations() -> Array:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _stations_at > STATIONS_EVERY:
		_stations = Answers.ask("stations")
		_stations_at = now
	return _stations


## Points at a good, for the map to show where it comes and is wanted.
func point(good: String) -> void:
	if good != _good:
		_good = good
		stage.refresh_soon()


func pointed() -> String:
	return _good


## What the map needs of the good pointed at, each station's by its cell.
func marks() -> Dictionary:
	var found := {}
	if _good != "":
		for mark in Answers.ask("marks", {"good": _good}):
			found[mark.cell] = mark
	return found


func build(ui: Rows) -> void:
	ui.tabs(TABS, tab, func(to: int) -> void: tab = to)
	if tab != _built:
		# nothing of one tab stays on the other, such as how far its list is scrolled
		_built = tab
		ui.done()
	if tab == 1:
		schedules.build(ui)
		return
	var trains: Array = _told.trains
	if trains.is_empty():
		_no_trains(ui)
		return
	if _of(train).is_empty():
		train = trains[0].id
	var room := _box.size.x
	var wide := Split.width(room, _shared, LIST_SHARE)
	if wide <= 0.0:
		return
	var halves := ui.row({"gap": 6, "down": true, "fill": true})
	if not maximized:
		_list(halves.column({"fill": false, "width": wide, "down": true}))
		halves.draw(Split, {"moved": func(to: float) -> void: _shared = to})
		room -= wide
	_train(pane(halves), room)


## The side telling of one train or schedule: it scrolls in a window too low for it, and where all of it fits
## it takes the whole width, without cutting off the shadows of its buttons.
static func pane(halves: Rows) -> Rows:
	var side := halves.scroll()
	var scroll: ScrollContainer = side.box.get_parent().get_parent()
	scroll.clip_contents = scroll.get_v_scroll_bar().visible
	side.box.get_parent().add_theme_constant_override("margin_right", 10 if scroll.clip_contents else 0)
	return side


## Has a list made anew stand where the player had scrolled it, once it is laid out.
func stay_scrolled(ui: Rows, name_: String) -> void:
	var list: ScrollContainer = ui.box.get_parent().get_parent()
	if list.has_meta("back"):
		_scrolled[name_] = list.scroll_vertical
	elif not list.has_meta("new"):
		list.set_meta("new", true)
		await get_tree().process_frame
		if is_instance_valid(list):
			list.scroll_vertical = _scrolled.get(name_, 0)
			list.set_meta("back", true)


func _of(id: String) -> Dictionary:
	for each in _told.trains:
		if each.id == id:
			return each
	return {}


static func hint(ui: Rows, words: String) -> void:
	ui.space(80)
	ui.text(words, "muted", {"wrap": true, "text": "middle"})


func _no_trains(ui: Rows) -> void:
	hint(ui, "You have no trains yet. A train runs a schedule: make one, give it two stations joined by track and cars to carry, then buy a train for it there.")
	ui.space(8)
	var some: bool = not Answers.ask("schedules").is_empty()
	ui.button("Open the schedules" if some else "Make a schedule", func() -> void:
		if not some:
			schedules.make()
		tab = 1, {"look": "Main", "align": "middle"})


# --- the table ----------------------------------------------------------------------------------------


func _list(ui: Rows) -> void:
	var top := ui.row()
	var titles := {}
	for each in Answers.ask("schedules"):
		titles[each.id] = each.title
	if not titles.has(only):
		only = ""
	buy_button(top, only if only != "" else str(_of(train).get("schedule", "")))
	var choices: Array = [{"text": ANY, "value": ""}]
	for id in titles:
		choices.append({"text": titles[id], "value": id})
	top.pick(titles.get(only, ANY), choices, only, func(to: String) -> void: only = to, {"fill": true, "tip": "Show only the trains of one schedule"})
	_picked_buttons(top)
	var called_at := stations().filter(func(s: Dictionary) -> bool: return s.cell == calling)
	if called_at.is_empty():
		calling = null
	else:
		ui.row().toggle("%s  Calling at %s  %s" % [Icons.BUILDING, called_at[0].name, Icons.TIMES], false, func() -> void: calling = null, {"tip": "Showing only the trains calling at this station: click to show them all"})
	var shown: Array = _told.trains.filter(func(t: Dictionary) -> bool: return (only == "" or t.schedule == only) and (calling == null or calling in t.calls_cells))
	var most := TrainRow.most_cars(_told.trains)
	var columns := ["Train", "Schedule", "Last round", "Cars"]
	var heads := ui.row({"gap": 8})
	heads.space(0)
	var every := not shown.is_empty() and shown.all(func(t: Dictionary) -> bool: return _picked.has(t.id))
	heads.check("", every, func() -> void:
		for each in shown:
			if every:
				_picked.erase(each.id)
			else:
				_picked[each.id] = true, {"tip": "Pick every train shown, to upgrade or sell them together"})
	heads.draw(TrainRow.Heads, {"most": most, "shown": columns, "sorted": _sorted, "descending": _descending, "sort": _sort})
	heads.space(Rows.BAR)
	sort(shown, _sorted, _descending)
	var lines := ui.scroll({"reserve": true})
	lines.box.add_theme_constant_override("separation", 1)
	for each in shown:
		if lines.out_of_view():
			continue
		var line := lines.entry(each.id == train, func() -> void: train = each.id, {"twice": func() -> void:
			train = each.id
			maximized = true})
		line.check("", _picked.has(each.id), func() -> void:
			if not _picked.erase(each.id):
				_picked[each.id] = true, {"stand": "middle", "tip": "Pick it to upgrade or sell with the other trains picked"})
		line.draw(TrainRow, {"train": each, "most": most, "shown": columns})
	if shown.is_empty():
		lines.text("No train calls here." if calling != null else "This schedule has no trains.", "muted")
	stay_scrolled(lines, "all trains")


func _sort(name_: String) -> void:
	_descending = name_ == _sorted and not _descending
	_sorted = name_


## Sorts trains by a column, names without regard to case; ties keep the order they were bought in.
static func sort(trains: Array, by: String, descending: bool) -> void:
	var keys := {}
	for number in trains.size():
		var each: Dictionary = trains[number]
		var key: Variant
		match by:
			"Schedule": key = each.schedule_title.to_lower()
			"Load": key = each.tonnes
			"Last round": key = -INF if each.last_round == null else each.last_round
			"Cars": key = each.cars.reduce(func(sum: float, car: Dictionary) -> float: return sum + (0.0 if car.dining else float(car.load)), 0.0)
			_: key = each.title.to_lower()
		keys[each.id] = [key, number]
	trains.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var one: Array = keys[a.id]
		var other: Array = keys[b.id]
		if one[0] == other[0]:
			return one[1] < other[1]
		return other[0] < one[0] if descending else one[0] < other[0])


## A button opening the screen to buy a train for a schedule.
func buy_button(ui: Rows, for_: String, o := {}) -> void:
	ui.button("%s  Buy a train" % Icons.SHOPPING_CART, func() -> void: stage.open("buy", {"schedule": for_}),
		{"off": for_ == "", "tip": "Open a schedule first: a train is bought for the schedule open" if for_ == "" else "Buy a train that runs %s" % title_of(for_), "name": "buy_train", "lock": true}.merged(o, true))


func title_of(schedule_: String) -> String:
	for each in Answers.ask("schedules"):
		if each.id == schedule_:
			return each.title
	return schedule_


## A train just bought is shown, or its schedule when that has no stops yet.
func bought(id: String) -> void:
	train = id
	_told = Answers.ask("trains")
	for each in Answers.ask("schedules"):
		if each.id == _of(id).get("schedule", "") and each.stops < 2:
			schedules.open(each.id)
			tab = 1


func _picked_buttons(ui: Rows) -> void:
	var picked: Array = _told.trains.filter(func(t: Dictionary) -> bool: return _picked.has(t.id))
	var newer := {}
	var resale := 0.0
	for each in picked:
		resale += each.resale
		for engine in each.upgrades:
			if not newer.has(engine):
				newer[engine] = {"trains": [], "price": 0.0}
			newer[engine].trains.append(each.id)
			newer[engine].price += each.upgrades[engine]
	if not picked.is_empty():
		ui.text("%d picked" % picked.size(), "bronze bold")
	var none := "Tick trains to upgrade or sell several at once"
	ui.menu(Icons.ARROW_UP, func() -> Array:
		var engines := newer.keys()
		engines.sort_custom(func(a: String, b: String) -> bool: return [Engines.of(a).get("opens", 0), a] < [Engines.of(b).get("opens", 0), b])
		return engines.map(func(engine: String) -> Dictionary: return {"text": "%s: %s" % [Engines.title(engine), Words.count(newer[engine].trains.size(), "train")], "trailing": Words.dollars(newer[engine].price), "value": engine,
			"tip": upgrade_tip(engine) + "\nAs many as the cash allows, in the order bought"}),
		func(engine: String) -> void: stage.act("swap_engine", {"trains": newer[engine].trains, "engine": engine}),
		{"off": newer.is_empty(), "tip": none if picked.is_empty() else "No newer engine is on sale for the trains picked" if newer.is_empty() else "Swap the engines of the trains picked for a newer one of their line"})
	ui.popup(Icons.TRASH, func(rows: Rows, close_: Callable) -> void:
		rows.text("Sell %s for %s?" % [Words.count(picked.size(), "train"), Words.dollars(resale)])
		var line := rows.row()
		line.button("Sell them", func() -> void:
			stage.act("sell_trains", {"trains": picked.map(func(t: Dictionary) -> String: return t.id)})
			_picked.clear()
			close_.call(), {"look": "Danger"})
		line.button("Keep them", close_),
		{"look": "Danger", "off": picked.is_empty(), "tip": none if picked.is_empty() else "Sell the trains picked for %s" % Words.dollars(resale)})


static func upgrade_tip(engine: String) -> String:
	var told: Dictionary = Engines.of(engine)
	var era: int = Answers.ask("engines").wagon_era
	if told.top_generation > era:
		return told.summary + "\nIts cars stay generation %d, the newest there are, until a new era brings generation %d" % [era, era + 1]
	return told.summary


# --- the train chosen ---------------------------------------------------------------------------------


func _train(ui: Rows, room: float) -> void:
	var told: Dictionary = Answers.ask("train", {"train": train})
	if told.schedule != "":
		Answers.act("settle_schedule", {"schedule": told.schedule})
		told = Answers.ask("train", {"train": train})
	# The buttons go under its name where that leaves them no room.
	var lines := ui.flow()
	var top := lines.row({"fill": true})
	if maximized:
		top.button("%s  All trains" % Icons.ARROW_LEFT, func() -> void: maximized = false, {"tip": "Back to the table of trains"})
	else:
		top.knob(Icons.EXPAND, func() -> void: maximized = true, {"tip": "Fill the window with this train; a double click on its row does too"})
	top.draw(Engines.Picture, {"engine": told.engine, "look": told.get("look", 0), "category": told.get("category", ""), "box": Vector2(66, 36)},
		{"tip": "A normal train" if told.get("category", "") == "" else "%s train" % Words.capital(told.category)})
	var whole := TrainRow.wide(told.title, 17, true) + 2.0
	var most := room - BESIDE_NAME
	top.text(told.title, "bold", {"cut": true, "size": 17, "width": minf(whole, most), "tip": told.title if whole > most else "", "stand": "middle"})
	rename(top, told.label if told.label != "" else told.title, told.label != "", "Name this train", "Use its route's name", "Called after its first and last stations and its category, as it was",
		func(to: String) -> void: stage.act("rename_train", {"train": told.id, "label": to}))
	var buttons := lines.row({"fill": true, "align": "right"})
	buttons.button("%s  %s" % [Icons.FAST_FORWARD, "First in line" if told.first else "Go first"], func() -> void: stage.act("go_first", {"train": told.id}), {"off": not told.running or told.first, "tip": FIRST_TIP})
	var upgrades: Dictionary = _of(train).get("upgrades", {})
	buttons.menu("%s  Upgrade" % Icons.ARROW_UP, _upgrades.bind(upgrades), _upgrade.bind(told.id), {"off": upgrades.is_empty(),
		"tip": "No newer engine of its line is on sale" if upgrades.is_empty() else "Swap its engine for a newer one, keeping its stops and cars; the old engine goes towards the price at %s what it cost" % Told.words().trains.resale})
	buttons.button("%s  Sell" % Icons.TRASH, func() -> void:
		stage.act("sell_trains", {"trains": [told.id]})
		train = "", {"look": "Danger", "tip": "Sell it for %s" % Words.dollars(told.resale)})
	ui.text(Engines.title(told.engine) + Words.DOT + told.status, "muted", {"cut": true, "tip": told.status})
	var runs := ui.flow()
	runs.text("Schedule", "muted")
	runs.pick(told.schedule_title, _schedule_choices, told.schedule, func(to: String) -> void: stage.act("join_schedule", {"train": told.id, "schedule": to}),
		{"width": 260, "tip": "Move it to another schedule: it finishes its round first, then runs to that one's first stop, off the map for as long as the way there takes"})
	runs.button("%s  Open schedule" % Icons.LIST, func() -> void:
		schedules.open(told.schedule)
		tab = 1)
	if told.takes_up_later:
		runs.text("takes up the schedule's new stops after this round", "muted small", {"stand": "middle"})
	ui.line()
	if told.warning != "":
		ui.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, told.warning], "loss", {"wrap": true})
	pulling(ui, told)
	if told.ride != null:
		_ride(ui, told)
	var halves := ui.row({"gap": 12, "down": true, "fill": true, "height": LEAST_STOPS})
	var stops := halves.column({"down": true, "weight": 0.55})
	stops.section("Its stops")
	its_stops(stops.scroll(), told, point)
	halves.draw(RouteMap, map_data("train " + told.id, {"train": told.id}, told.stops, false), {"weight": 0.45})


func map_data(id: String, asked: Dictionary, stops: Array, adding: bool, add := Callable()) -> Dictionary:
	var way: Dictionary = Answers.ask("route", asked)
	return {"id": id, "stops": stops.map(func(s: Dictionary) -> Vector2i: return s.cell), "runs": way.runs, "running": way.running, "standing": way.standing,
		"stations": stations(), "adding": adding, "add": add, "good": _good, "marks": marks(), "views": _views}


## A small pencil opening a card to name something, or to give it back its own name.
static func rename(ui: Rows, name_: String, own: bool, what: String, back: String, back_tip: String, call_it: Callable) -> void:
	var typed := [name_]
	ui.popup(Icons.EDIT, func(rows: Rows, close_: Callable) -> void:
		rows.field(typed[0], func(to: String) -> void: typed[0] = to, {"width": 280, "entered": func(to: String) -> void:
			call_it.call(to.strip_edges())
			close_.call()})
		var line := rows.row()
		line.button("Name it", func() -> void:
			call_it.call(typed[0].strip_edges())
			close_.call(), {"look": "Main"})
		line.button(back, func() -> void:
			call_it.call("")
			close_.call(), {"off": not own, "tip": back_tip}),
		{"look": "Round", "width": 28, "height": 28, "stand": "middle", "tip": what, "typing": true})


func _schedule_choices() -> Array:
	return Answers.ask("schedules").map(func(each: Dictionary) -> Dictionary: return {"text": each.title, "value": each.id, "carries": each.carries})


func _upgrades(upgrades: Dictionary) -> Array:
	var list: Array = []
	for engine in upgrades:
		var tip := upgrade_tip(engine)
		list.append({"head": Engines.title(engine)})
		list.append({"text": "This train", "trailing": Words.dollars(upgrades[engine]), "value": [engine, false], "off": _cash < upgrades[engine], "tip": tip})
		var alike: Dictionary = _told.upgrade_all.get(engine, {"trains": 0})
		if alike.trains > 1:
			list.append({"text": "All %d %s trains with older engines" % [alike.trains, Engines.of(engine).line], "trailing": Words.dollars(alike.price), "value": [engine, true], "off": _cash < alike.least,
				"tip": tip + "\nAs many as the cash allows, in the order bought"})
	return list


func _upgrade(to: Array, id: String) -> void:
	if to[1]:
		stage.act("swap_all_engines", {"engine": to[0]})
	else:
		stage.act("swap_engine", {"trains": [id], "engine": to[0]})


## What a train pulls, a chip for every car filled by its load, what that would earn at its next stop and what it weighs.
static func pulling(ui: Rows, told: Dictionary) -> void:
	var line := ui.flow({"gap": 5})
	line.text("Pulling", "muted", {"stand": "middle", "width": 58})
	if told.cars.is_empty():
		line.text("no cars", "muted", {"stand": "middle"})
		return
	var waits: bool = told.cars.any(func(car: Dictionary) -> bool: return car.waited_for or not car.gathering.is_empty())
	var worth := 0.0
	var loaded := false
	for car in told.cars:
		worth += car.worth
		loaded = loaded or car.load >= 0.5
		line.draw(CarChip, _pulled(car, told.onward, waits))
	line.space(6)
	if told.onward != "" and loaded:
		line.text("worth about %s at %s" % [Words.dollars(worth), told.onward], "bronze", {"stand": "middle",
			"tip": "What its cargo would earn if it were unloaded at %s now.\n%s\nCargo that came from %s only goes back into its stockpile." % [told.onward, CARGO_WORTH, told.onward]})
	line.text("%s / %s t" % [Words.tonnes(told.tonnes), Words.tonnes(told.most_tonnes)], "muted", {"stand": "middle",
		"tip": "What its cars weigh now, against the most its engine pulls;\nit runs at %s of its top speed, %s pulling the most" % [Words.percent(told.speed_share), Words.percent(told.full_speed_share)]})


static func _pulled(car: Dictionary, onward: String, waits: bool) -> Dictionary:
	var made := {"goods": [car.good], "load": car.load, "capacity": car.capacity, "caption": Words.tonnes(car.tonnes) + " t"}
	if waits:
		made.lock = null
	if car.dining:
		return made.merged({"goods": [], "dining": true, "load": 0.0, "tip": "Dining car: carries nothing, costs its trips"}, true)
	if not car.gathering.is_empty():
		var nearest: Array = car.gathering[0]
		return made.merged({"goods": [nearest[0]], "load": nearest[1], "capacity": nearest[2], "gathering": true, "lock": true, "caption": "of " + Words.number(nearest[2]), "tip": TrainRow.gathering_tip(car.gathering)}, true)
	if car.stays:
		return made.merged({"goods": car.goods if not car.goods.is_empty() else [car.good], "load": 0.0, "caption": "stays",
			"tip": "Stays at the station unless the cars in front load something lighter: its engine can't pull it full on top of them"}, true)
	var tip := "%s: %s/%s %s, %s t" % [car.good, Words.number(car.load), Words.number(car.capacity), TrainRow.units(car.good, car.capacity), Words.tonnes(car.tonnes)]
	if not car.goods.is_empty():
		tip = "%s car, now %s" % [" or ".join(car.goods), tip]
	if onward != "" and car.load >= 0.5:
		tip += "\nWorth about %s at %s" % [Words.dollars(car.worth), onward]
	if car.waited_for:
		made.lock = true
	return made.merged({"tip": tip}, true)


static func signed(amount: float) -> String:
	return "+" + Words.dollars(amount) if amount >= 0.5 else Words.dollars(amount)


func _ride(ui: Rows, told: Dictionary) -> void:
	var ride: Dictionary = told.ride
	var worth_tip := "What its cargo would earn if it were unloaded there now.\n" + CARGO_WORTH
	var costs: float = ride.fuel + ride.loaded_cars + ride.empty_cars
	var upkeep := "\n\nNot counted in any one ride: the whole network's upkeep, stations %s, track %s and crews %s a month" % [Words.dollars(told.upkeep.stations), Words.dollars(told.upkeep.track), Words.dollars(told.upkeep.crews)]
	var tiles := ui.row()
	for tile in [[Icons.CUBES, "Cargo worth at %s" % told.onward, ride.cargo, worth_tip],
			[Icons.FIRE, "Ride costs, %s cells" % Words.number(ride.cells), -costs, "Fuel for the way and the trip of every car, loaded or empty"],
			[Icons.MONEY_BILL, "This ride earns", ride.net, "What its cargo earns there, less what the ride costs"]]:
		tiles.stat(tile[0], tile[1], signed(tile[2]), {"colour": Palette.money(tile[2]) if absf(tile[2]) >= 0.5 else Palette.INK, "tip": tile[3] + upkeep})
	ui.opener("The ride's bill", func() -> void: _bill = not _bill, {"open": _bill, "down_arrow": true})
	if not _bill:
		return
	ui.text("Ride to %s, %s cells" % [told.onward, Words.number(ride.cells)], "muted", {"cut": true})
	var bill := ui.grid(2, {"gap": 4})
	for each in [["Cargo", ride.cargo, worth_tip],
			["Running %s cells" % Words.number(ride.cells), -ride.fuel, "Its engine's running cost for every cell, loaded or empty, paid as it sets off"],
			[Words.count(ride.loaded, "loaded car"), -ride.loaded_cars, "Every car costs its trip each time the train leaves a stop with it, but not one only for fuel"],
			[Words.count(ride.empty, "empty car"), -ride.empty_cars, "Empty cars cost their trip too: take only the cars the stop can fill"],
			["Ride earns", ride.net, ""]]:
		bill.text(each[0], "muted" if each[2] != "" else "bold", {"tip": each[2], "width": 190})
		bill.text(signed(each[1]), "", {"colour": Palette.money(each[1]), "text": "right", "width": 90})


## A train's stops in their order, the one it heads for or stands at marked, with what it carries on from each; `pointed`
## is called with the good under the mouse.
static func its_stops(ui: Rows, told: Dictionary, pointed := Callable()) -> void:
	if told.stops.size() < 2:
		ui.text("Its schedule has no stops yet: open it to give it some.", "muted", {"wrap": true})
		return
	for number in told.stops.size():
		var stop: Dictionary = told.stops[number]
		var here: bool = number == int(told.current_stop)
		var line := ui.entry(here, Callable())
		line.text(str(number + 1), "muted", {"width": 16})
		var words := line.column({"gap": 0})
		words.text(stop.name, "bold" if here else "", {"cut": true, "tip": stop.name})
		var notes := PackedStringArray()
		if here:
			notes.append("heading here" if told.running else "standing here")
		var cars: int = stop.cars.reduce(func(sum: int, each: Dictionary) -> int: return sum + int(each.cars), 0)
		if stop.locked > 0:
			notes.append("%s %s" % [Icons.LOCK, "all cars" if int(stop.locked) == cars else "%d of %d cars" % [stop.locked, cars]])
		if not notes.is_empty():
			words.text("   ".join(notes), "muted small", {"cut": true, "tip": "" if stop.locked == 0 else "Waits here until every car is full" if int(stop.locked) == cars else "Waits here until %d of its %d cars are full" % [stop.locked, cars]})
		if stop.refuel_only:
			line.text("only refuels", "muted")
		else:
			line.draw(CargoCounts, {"carries": stop.cars, "hint": "to %s" % stop.onward}.merged({"pointed": pointed} if pointed.is_valid() else {}))
