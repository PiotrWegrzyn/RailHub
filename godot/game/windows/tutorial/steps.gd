## What the steps of the tutorial ask for, by their titles in data/tutorial.json: when each is done, the
## cells and buttons to click, the money it gives and what it tells once it is done. It reads all of it off
## the game and what the player has open, so whatever the player does counts however they do it.
extends RefCounted

const Answers := preload("../answers.gd")
const Words := preload("../kit/words.gd")
const Engines := preload("../engines.gd")

const RIDERS := ["passengers", "mail"]
const STOPPED := "Waiting at a signal for "

static var _book: Dictionary = {}

## What the player has open and turned on: lens, selected (a cell or null), boards_open, reports_open,
## worth_shown, trains_tab ("" while shut), schedule, buying_train, engine, speed (0 while time stands),
## laying (how wide a track, "" without track in hand) and cards: "supply" or "demand" while they pick on
## that board, "chosen" once the year has begun, "" before the cards came.
var seen: Dictionary = {}
## The places the steps are about, by the names of the book's `cells`, and how far land the player bought has
## moved every cell of the map since those were written.
var places: Dictionary = {}
var moved := Vector2i.ZERO
var _asked: Dictionary = {}


func _init() -> void:
	move(Vector2i.ZERO)


func move(by: Vector2i) -> void:
	moved += by
	for name_: String in book().cells:
		places[name_] = book().cells[name_] + moved


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/tutorial.json"))
		for name in _book.cells:
			_book.cells[name] = _cell(_book.cells[name])
		for step: Dictionary in _book.steps:
			step.station = _cell(step.station)
		if not Answers.knows("buy_land"):
			_leave_out("More land")
	return _book


## Takes a step out of the lesson, one on what the game can't do yet.
static func _leave_out(title: String) -> void:
	var number: int = _book.steps.find_custom(func(each: Dictionary) -> bool: return each.title == title)
	_book.steps.remove_at(number)
	var last := -1
	for chapter: Dictionary in _book.chapters:
		last += int(chapter.steps)
		if number <= last:
			chapter.steps -= 1
			break


static func _cell(at: Variant) -> Variant:
	return null if at == null else Vector2i(int(at[0]), int(at[1]))


## Looks at the game anew, with what the player has open now.
func look(now: Dictionary) -> void:
	seen = now
	_asked.clear()


func _ask(question: String, args := {}) -> Variant:
	var key := question + str(args)
	if not _asked.has(key):
		_asked[key] = Answers.ask(question, args)
	return _asked[key]


# --- each step ----------------------------------------------------------------------------------------


func done(title: String) -> bool:
	var at := places
	match title:
		"A station": return not near(at.ashford).is_empty()
		"A second station": return not near(at.brookby).is_empty()
		"Track": return _joined(near(at.ashford)) and _joined(near(at.brookby))
		"Time": return not _gathered().is_empty()
		"A schedule": return not _ask("schedules").is_empty()
		"Its stops": return _complete(line())
		"Cars": return _cars(line(), "out").size() > 1 and _goods_car(_cars(line(), "out")) >= 0
		"The way back": return _cars(line(), "back").size() > 1
		"A train": return _runs(line())
		"The first delivery": return not _delivery().is_empty()
		"One car, two goods": return _mixed(2)
		"A third good": return _mixed(book().mix_most)
		"What will it take?": return not _mixed_load().is_empty()
		"Making and using goods": return seen.selected == at.farm
		"Satisfaction": return seen.lens == "satisfaction"
		"Out of reach", "Where it all goes": return seen.selected == at.brewery
		"A wider station": return _raised()
		"Hops for the brewery": return _pulled_for(line(), "hops")
		"From hops to beer": return _brewed() >= 1.0
		"Coal in the hills": return _joined(near(at.coalbrook).slice(0, 1))
		"A coal train": return _runs(_coal_line()) and _cars_for(_coal_line(), "coal") > 0
		"Red signals": return not _held_up().is_empty() or _coal_round() != null
		"A second track": return _doubled()
		"What a ride earns": return _coal_ride() != null
		"Wait for a full load": return _waits_for(_coal_line(), "coal")
		"A train that pays": return _full_load()
		"A works standing still", "From small to big": return seen.selected == at.furniture
		"Planks from the forest": return seen.selected == at.sawmills
		"A station in the woods": return _joined(near(at.elmwood).slice(0, 1))
		"A train for the planks": return _runs(_planks_line()) and _waits_for(_planks_line(), "planks")
		"The first furniture": return _furniture_waiting() >= 1.0
		"The last stage": return _pulled_for(line(), "furniture")
		"What a chain earns": return _best_month(at.brookby, "furniture").get("furniture", 0.0) >= 1.0
		"What a good is worth": return seen.boards_open
		"A new year": return seen.cards != ""
		"Supply cards": return seen.cards in ["demand", "chosen"]
		"A demand card": return seen.cards == "chosen"
		"Passengers and towns": return seen.lens == "towns"
		"What it all costs": return seen.reports_open
		"Shares": return not _ask("shares").owned.is_empty()
		"More land": return _land().bought > 0
		"The goal, and debt": return seen.worth_shown
	return false


## What must still be so of a step's work for the steps standing on it.
func holds(title: String) -> bool:
	if title == "Cars":
		return _goods_car(_cars(line(), "out")) >= 0
	return done(title)


## The cells to click on the map.
func cells(title: String) -> Array:
	var at := places
	match title:
		"A station": return [at.ashford]
		"A second station": return [at.brookby]
		"Track", "A second track": return both_towns()
		"Making and using goods": return [at.farm]
		"Out of reach", "Where it all goes": return [at.brewery]
		"A wider station": return near(at.brookby).slice(0, 1)
		"Coal in the hills": return _branch_cells(at.coalbrook)
		"A station in the woods": return _branch_cells(at.elmwood)
		"A works standing still", "From small to big": return [at.furniture]
		"Planks from the forest": return [at.sawmills]
		"Shares": return [at.orchard]
		"More land": return _land().lots.filter(func(lot: Dictionary) -> bool: return lot.offered).map(func(lot: Dictionary) -> Vector2i: return lot.middle_cell)
	return []


## The cells to take the view to, if not to those to click.
func sights(title: String) -> Array:
	var at := places
	match title:
		"Time": return near(at.ashford).slice(0, 1)
		"The first delivery", "What will it take?", "Satisfaction", "From hops to beer", "What a chain earns", "A new year", "Passengers and towns":
			return both_towns()
		"Coal in the hills": return [at.coalbrook] + both_towns()
		"Red signals": return _shared_track()
		"What a ride earns", "A train that pays": return near(at.coalbrook).slice(0, 1) + both_towns()
		"A station in the woods": return [at.elmwood] + near(at.brookby).slice(0, 1)
		"The first furniture": return near(at.elmwood).slice(0, 1) + both_towns()
	return []


## The buttons to click next.
func spots(title: String) -> Array:
	var at := places
	match title:
		"A station", "A second station": return ["tool:station"]
		"Track": return ["tool:track"]
		"Time", "The first delivery", "What will it take?", "Red signals": return _at_speed(book().waiting_speed)
		"From hops to beer", "What a ride earns", "A train that pays", "The first furniture", "What a chain earns", "A new year":
			return _at_speed(book().round_speed)
		"A schedule": return _or(_to_schedules(), ["new_schedule"])
		"Its stops":
			var missing: Vector2i = at.ashford if line().get("out", -1) < 0 else at.brookby
			return _or(_to_schedules(), _adding(missing))
		"Cars":
			var out: int = line().get("out", -1)
			var wanted := "wheat" if _goods_car(_cars(line(), "out")) < 0 else "passengers"
			return _or(_to_schedules(), [] if out < 0 else ["cargo:%d:%s" % [out, wanted]])
		"The way back":
			var back: int = line().get("back", -1)
			var rides: bool = _cars(line(), "back").any(func(car: Dictionary) -> bool: return car.goods == ["passengers"])
			return _or(_to_schedules(), [] if back < 0 else ["cargo:%d:%s" % [back, "mail" if rides else "passengers"]])
		"A train": return _buy_spots()
		"One car, two goods", "A third good": return _or(_to_schedules(), _drag_spots())
		"Satisfaction": return ["lens:satisfaction"]
		"A wider station": return ["upgrade_station"]
		"Hops for the brewery": return _another_car_spots("hops")
		"The last stage": return _another_car_spots("furniture")
		"Coal in the hills": return ["tool:station" if near(at.coalbrook).is_empty() else "tool:track"]
		"A station in the woods": return ["tool:station" if near(at.elmwood).is_empty() else "tool:track"]
		"A coal train": return _new_train_spots(at.coalbrook, at.brookby, "coal", int(book().coal_cars))
		"A train for the planks": return _new_train_spots(at.elmwood, at.ashford, "planks", 1, true)
		"A second track": return ["tool:track"] if seen.laying == "" else ["width:Double"] if seen.laying == "single" else []
		"Wait for a full load":
			var found := _coal_line()
			return _to_schedules() if found.is_empty() else _or(_open_schedule(found), ["locks:%d" % found.out])
		"What a good is worth": return ["boards"]
		"Supply cards": return _card_spots("supply")
		"A demand card": return _card_spots("demand")
		"Passengers and towns": return ["lens:towns"]
		"What it all costs": return ["reports"]
		"Shares": return ["shares", "buy_shares:%d" % book().control_lot]
		"More land": return ["land"]
		"The goal, and debt": return ["worth"]
		"Your own game": return ["menu", "leave"]
	return []


## The money a step gives as it begins.
func gift(title: String) -> float:
	var at := places
	match title:
		"A wider station":
			var towns := near(at.brookby)
			return 0.0 if towns.is_empty() or _raised() else _price(_ask("station_places", {"station": towns[0]}).upgrade_price)
		"Coal in the hills": return _price_of_a_branch(at.coalbrook)
		"A station in the woods": return _price_of_a_branch(at.elmwood)
		"A second track":
			var ends := both_towns()
			return 0.0 if _doubled() or ends.size() < 2 else _price(_ask("track_quote", {"from": ends[0], "to": ends[1], "width": "double"}).price)
		"Shares":
			for each: Dictionary in _ask("shares", {"cell": at.orchard}):
				if each.kind == "orchard" and _ask("shares").owned.is_empty():
					return _price(each.lot_price) * book().control_lot / book().lot
		"More land": return _land().price
	return 0.0


func told(title: String) -> String:
	match title:
		"Time": return "Ashford has %s." % _listed(_gathered())
		"The first delivery": return _delivery_told()
		"What will it take?": return _mix_told()
		"A wider station": return _reach_told()
		"From hops to beer": return _beer_told()
		"Red signals": return _signal_told()
		"What a ride earns": return _ride_told()
		"A train that pays": return _full_load_told()
		"Planks from the forest":
			return "By train a log earns you %s, a plank %s and a piece of furniture %s." % ["logs", "planks", "furniture"].map(func(good: String) -> String: return Words.dollars(_worth(good, 1.0)))
		"The first furniture": return _furniture_told()
		"What a chain earns": return _chain_told()
		"A demand card": return _year_told()
		"What it all costs": return _costs_told()
		"Shares": return _shares_told()
	return ""


## The only cell a station may be built in at a step, or null.
func only_station(step: Dictionary) -> Variant:
	return null if step.is_empty() or step.station == null else step.station + moved


## The middle of a cell in cell units, of one in the middle of a lot past the map's edge too.
func middle_of(cell: Vector2i) -> Vector2:
	var grid: Dictionary = Core.land().grid
	if not Rect2i(0, 0, int(grid.cols), int(grid.rows)).has_point(cell):
		for lot: Dictionary in _land().lots:
			if lot.middle_cell == cell:
				return Vector2(lot.middle[0], lot.middle[1])
	return Core.centre(cell)


# --- stations and track -------------------------------------------------------------------------------


## The player's stations within a step's reach of a cell, nearest first.
func near(cell: Vector2i) -> Array:
	var stations := {}
	for each: Dictionary in _ask("station_places"):
		stations[each.cell] = true
	var around: Array = _ask("around", {"cell": cell, "steps": int(book().near)})
	return around.map(func(one: Dictionary) -> Vector2i: return one.cell).filter(func(at: Vector2i) -> bool: return stations.has(at))


## The player's station at each town, where there is one.
func both_towns() -> Array:
	var at := places
	return near(at.ashford).slice(0, 1) + near(at.brookby).slice(0, 1)


func name_of(station: Vector2i) -> String:
	return _ask("station_places", {"station": station}).name


func _joined(stations: Array) -> bool:
	return stations.any(func(cell: Vector2i) -> bool: return _ask("station", {"station": cell}).joined)


func _raised() -> bool:
	return near(places.brookby).any(func(cell: Vector2i) -> bool: return _ask("station_places", {"station": cell}).level > 1)


func _reach_told() -> String:
	var highest: Dictionary = {}
	for cell in near(places.brookby):
		var here: Dictionary = _ask("station_places", {"station": cell})
		if highest.is_empty() or here.level > highest.level:
			highest = here
	return "It now hands goods out %d cells away and gathers them from %d, passengers too." % [highest.gives, highest.gathers]


## Where to build the station by a place, and then that and Brookby's, to join them.
func _branch_cells(place: Vector2i) -> Array:
	var station := near(place).slice(0, 1)
	return [place] if station.is_empty() else station + near(places.brookby).slice(0, 1)


## What a station by a place, its track to Brookby and a train cost at most, if there is no station yet.
func _price_of_a_branch(place: Vector2i) -> float:
	var towns := near(places.brookby)
	if towns.is_empty() or not near(place).is_empty():
		return 0.0
	return _price(_ask("station_quote", {"cell": place}).price) + _price(_ask("track_quote", {"from": place, "to": towns[0]}).price) + Engines.of(book().first_engine).price


static func _price(quoted: Variant) -> float:
	return 0.0 if quoted == null else quoted


func _track() -> Array:
	return _ask("built").filter(func(one: Dictionary) -> bool: return one.what == "track")


## The ends of the track both trains run on, where they wait for each other: where the lines meet, and
## Brookby's station.
func _shared_track() -> Array:
	var pieces := {}
	for piece: Dictionary in _track():
		pieces[piece.cell] = pieces.get(piece.cell, 0) + 1
	var meeting := pieces.keys().filter(func(cell: Vector2i) -> bool: return pieces[cell] > 1)
	return both_towns() if meeting.is_empty() else meeting + near(places.brookby).slice(0, 1)


## Whether half the line between the towns, or as much track elsewhere, is double or wider.
func _doubled() -> bool:
	var wide := {}
	for piece: Dictionary in _track():
		if piece.width != "single":
			wide[piece.cell] = true
	return wide.size() >= book().second_track


# --- goods --------------------------------------------------------------------------------------------


## What goods, not passengers or mail, the station at Ashford holds: [[good, how much]], the most first.
func _gathered() -> Array:
	var found: Array = []
	for cell in near(places.ashford):
		for flow: Dictionary in _ask("station", {"station": cell}).supply:
			if flow.good not in RIDERS and flow.amount > 0.0:
				found.append([flow.good, flow.amount])
		if not found.is_empty():
			break
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[1] > b[1])
	return found


## Goods and how much of each: "85 wheat, 13 apples and 15 passengers".
static func _listed(goods: Array) -> String:
	var said := PackedStringArray()
	for each in goods:
		if each[1] >= 0.5:
			said.append("%s %s" % [Words.number(each[1]), each[0]])
	return " and ".join([", ".join(said.slice(0, -1)), said[-1]]) if said.size() > 1 else "".join(said)


func _worth(good: String, amount: float) -> float:
	return amount * _ask("prices")[good].freight


## What went through the stations by a place, month by month, the latest first.
func _months(place: Vector2i) -> Array:
	var found: Array = []
	for cell in near(place):
		found.append_array(_ask("moved", {"station": cell}))
	return found


## What trains unloaded at Brookby in the latest month they brought it goods, not only passengers and mail.
func _delivery() -> Dictionary:
	for month: Dictionary in _months(places.brookby):
		for good: String in month.unloaded:
			if good not in RIDERS and month.unloaded[good] >= 0.5:
				return month
	return {}


func _delivery_told() -> String:
	var month := _delivery()
	var paid := 0.0
	for way: String in ["at_once", "handed"]:
		for good: String in month[way]:
			paid += _worth(good, month[way][good])
	return "The train brought %s. You earned %s." % [_listed(month.unloaded.keys().map(func(good: String) -> Array: return [good, month.unloaded[good]])), Words.dollars(paid)]


## The one of the last months trains brought a place most of a good in, as {good: how much, ...}: what they
## unloaded, with `at_once` and `handed`.
func _best_month(place: Vector2i, good: String) -> Dictionary:
	var best := {}
	for month: Dictionary in _months(place):
		if best.is_empty() or month.unloaded.get(good, 0.0) > best.get(good, 0.0):
			best = month.unloaded.merged({"at_once": month.at_once, "handed": month.handed})
	return best


func _earned_by(month: Dictionary, good: String) -> float:
	return _worth(good, month.at_once.get(good, 0.0) + month.handed.get(good, 0.0))


## How much beer the marked brewery handed out last month.
func _brewed() -> float:
	for each: Dictionary in _ask("cell", {"cell": places.brewery}).buildings:
		for made: Dictionary in each.get("gave", []):
			if each.kind == "brewery" and made.good == "beer":
				return made.done
	return 0.0


func _beer_told() -> String:
	var beer := _brewed()
	var hops: float = beer * book().hops_a_beer
	return "It brewed %s beer of %s hops. The hops earned you %s; the beer would earn %s by train." % [Words.number(beer), Words.number(hops), Words.dollars(_worth("hops", hops)), Words.dollars(_worth("beer", beer))]


func _furniture_waiting() -> float:
	var waiting := 0.0
	for cell in near(places.ashford):
		for flow: Dictionary in _ask("station", {"station": cell}).supply:
			if flow.good == "furniture":
				waiting += flow.amount
	return waiting


func _furniture_told() -> String:
	var month := _best_month(places.ashford, "planks")
	var waiting := "%s furniture" % Words.number(_furniture_waiting())
	if month.get("planks", 0.0) == 0.0:
		return "%s waits at your station." % waiting
	return "The train brought %s planks and you earned %s. Ashford's own homes took some of the furniture made of them, and %s waits at your station." % [Words.number(month.planks), Words.dollars(_earned_by(month, "planks")), waiting]


func _chain_told() -> String:
	var month := _best_month(places.brookby, "furniture")
	var pieces: float = month.get("furniture", 0.0)
	var planks: float = pieces * book().planks_a_piece
	return "%s furniture earned you %s. The %s planks in it earned %s, and as logs they would have earned %s." % [Words.number(pieces), Words.dollars(_earned_by(month, "furniture")), Words.number(planks), Words.dollars(_worth("planks", planks)), Words.dollars(_worth("logs", planks))]


# --- schedules and trains -----------------------------------------------------------------------------


func _schedules() -> Array:
	return _ask("schedules").map(func(each: Dictionary) -> Dictionary: return _ask("schedule", {"schedule": each.id}))


## A schedule from one place to another: {`schedule`, `out` and `back`, its stops there, -1 for one it
## lacks}, or nothing.
static func _from_to(schedule: Dictionary, starts: Array, ends: Array) -> Dictionary:
	return {"schedule": schedule, "out": _stop_at(schedule.stops, starts), "back": _stop_at(schedule.stops, ends)}


static func _stop_at(stops: Array, stations: Array) -> int:
	return stops.find_custom(func(stop: Dictionary) -> bool: return stop.cell in stations)


## The schedule the tutorial works on: of those calling at most of the two towns the one with the fewest
## stops elsewhere, as a train from further off may take on fuel in either, then the one the player has
## open, or else the first.
func line() -> Dictionary:
	var ashford := near(places.ashford)
	var brookby := near(places.brookby)
	return _best(_schedules().map(func(schedule: Dictionary) -> Dictionary: return _from_to(schedule, ashford, brookby)), func(found: Dictionary) -> Array:
		var elsewhere: Array = found.schedule.stops.filter(func(stop: Dictionary) -> bool: return stop.cell not in ashford + brookby)
		return [int(found.out >= 0) + int(found.back >= 0), -elsewhere.size(), int(found.schedule.id == seen.get("schedule", ""))])


static func _best(all: Array, key: Callable) -> Dictionary:
	var best := {}
	var highest: Array = []
	for each: Dictionary in all:
		var told_: Array = key.call(each)
		if best.is_empty() or highest < told_:
			best = each
			highest = told_
	return best


## The schedule calling at the station by a place, for choice one whose trains run on from there to another.
func _line_from(start: Vector2i, end: Vector2i) -> Dictionary:
	var starts := near(start)
	var ends := near(end)
	var all := _schedules().map(func(schedule: Dictionary) -> Dictionary: return _from_to(schedule, starts, ends))
	return _best(all.filter(func(found: Dictionary) -> bool: return found.out >= 0), func(found: Dictionary) -> Array: return [int(_runs(found)), int(_complete(found))])


func _coal_line() -> Dictionary:
	return _line_from(places.coalbrook, places.brookby)


func _planks_line() -> Dictionary:
	return _line_from(places.elmwood, places.ashford)


static func _complete(found: Dictionary) -> bool:
	return not found.is_empty() and found.out >= 0 and found.back >= 0


static func _cars(found: Dictionary, way: String) -> Array:
	return [] if found.is_empty() or found[way] < 0 else found.schedule.stops[found[way]].cars


## The place of the first car for goods, not passengers or mail, or -1.
static func _goods_car(cars: Array) -> int:
	return cars.find_custom(func(car: Dictionary) -> bool: return car.goods.size() > 1 or car.goods[0] not in RIDERS)


func _trains_of(found: Dictionary) -> Array:
	return [] if found.is_empty() else _ask("trains").trains.filter(func(train: Dictionary) -> bool: return train.schedule == found.schedule.id)


## Whether a train runs a line behind an engine that can get there.
func _runs(found: Dictionary) -> bool:
	return _complete(found) and _trains_of(found).any(func(train: Dictionary) -> bool:
		return _ask("would_stand", {"schedule": found.schedule.id, "engine": train.engine}) == "")


static func _cars_for(found: Dictionary, good: String) -> int:
	return _cars(found, "out").filter(func(car: Dictionary) -> bool: return good in car.goods).size()


## How many of the cars a line's first stop asks for all its trains take: a schedule may ask for more than
## their engines pull, and those stay behind.
func _pulled(found: Dictionary) -> int:
	var cars := _cars(found, "out").size()
	if cars > 0 and not _trains_of(found).is_empty():
		for each: Dictionary in found.schedule.stops[found.out].taken:
			cars = mini(cars, int(each.cars))
	return cars


## Whether a car for a good where a line starts is one its trains take along.
func _pulled_for(found: Dictionary, good: String) -> bool:
	return _cars(found, "out").slice(0, _pulled(found)).any(func(car: Dictionary) -> bool: return good in car.goods)


## Whether a line's trains wait where it starts for every car they take a good in to fill.
static func _waits_for(found: Dictionary, good: String) -> bool:
	var cars := _cars(found, "out").filter(func(car: Dictionary) -> bool: return good in car.goods)
	return not cars.is_empty() and cars.all(func(car: Dictionary) -> bool: return car.waits)


func _mixed(goods: float) -> bool:
	return _schedules().any(func(schedule: Dictionary) -> bool:
		return schedule.stops.any(func(stop: Dictionary) -> bool:
			return stop.cars.any(func(car: Dictionary) -> bool: return car.goods.size() >= goods)))


## A car of several goods some train pulls loaded, or nothing.
func _mixed_load() -> Dictionary:
	for train: Dictionary in _ask("trains").trains:
		for car: Dictionary in train.cars:
			if car.goods.size() > 1 and car.load >= 0.5:
				return car
	return {}


func _mix_told() -> String:
	var car := _mixed_load()
	return "This time it took %s %s, worth up to %s. Next time it may be another." % [Words.number(car.load), car.good, Words.dollars(_worth(car.good, car.load))]


## A train standing at a signal for another, or nothing.
func _held_up() -> Dictionary:
	for train: Dictionary in _ask("trains").trains:
		if train.doing.begins_with(STOPPED):
			return train
	return {}


func _signal_told() -> String:
	var train := _held_up()
	return "" if train.is_empty() else "%s is waiting for %s." % [train.title, train.doing.trim_prefix(STOPPED)]


## What the last whole round of a train from the mines made, or null before the first.
func _coal_round() -> Variant:
	for train: Dictionary in _trains_of(_coal_line()):
		if train.last_round != null:
			return train.last_round
	return null


## What the last ride of a train from the mines to its next stop made, or null before one.
func _coal_ride() -> Variant:
	var found := _coal_line()
	return null if found.is_empty() else found.schedule.stops[found.out].last_ride


func _ride_told() -> String:
	var made: float = _coal_ride()
	if made < 0.0:
		return "The coal train lost %s on its way to Brookby: it left before the station had enough coal to pay for the ride." % Words.dollars(-made)
	return "The coal train made %s on its way to Brookby. With both cars full it would make more." % Words.dollars(made)


## Whether trains brought Brookby in a month as much coal as the coal train's cars carry.
func _full_load() -> bool:
	var cars := _cars(_coal_line(), "out").filter(func(car: Dictionary) -> bool: return "coal" in car.goods).slice(0, int(book().coal_cars))
	if cars.is_empty():
		return false
	var full := 0.0
	for car: Dictionary in cars:
		full += car.capacity
	return _best_month(places.brookby, "coal").get("coal", 0.0) >= maxf(book().full * full, 1.0)


func _full_load_told() -> String:
	var month := _best_month(places.brookby, "coal")
	var taken: float = month.at_once.get("coal", 0.0)
	return "The train brought %s coal and you earned %s.%s" % [Words.number(month.coal), Words.dollars(_worth("coal", taken)), " The rest waits at the station for next month." if month.coal - taken >= 1.0 else ""]


# --- the company --------------------------------------------------------------------------------------


## The land for sale round the map: how many lots the player `bought`, the `price` of the next and the `lots`.
func _land() -> Dictionary:
	var offers: Variant = _ask("land_offers")
	return {"bought": 0, "price": 0.0, "lots": []} if offers == null else offers


func _costs_told() -> String:
	var books: Dictionary = _ask("money").last_month
	var stations: float = -books.get("station upkeep", 0.0)
	var track: float = -books.get("track upkeep", 0.0)
	return "" if stations == 0.0 and track == 0.0 else "Last month your stations cost %s and your track %s to keep." % [Words.dollars(stations), Words.dollars(track)]


func _shares_told() -> String:
	var bought: Dictionary = _ask("shares").owned[0]
	var month: float = bought.lot_price / book().lot * bought.owned / book().payback_years / 12.0
	return "Your %d shares of the %s bring up to %s a month.%s" % [bought.owned, bought.kind, Words.dollars(month), " You control it now, so a gold dollar hangs over it." if bought.controls else ""]


## What the cards raised for the new year did to what their goods earn, and what they opened.
func _year_told() -> String:
	var years: Array = _ask("price_history")
	if years.size() < 2:
		return ""
	var before: Dictionary = years[-2]
	var now: Dictionary = years[-1]
	var cards := {}
	for card: Dictionary in _ask("boards").supply.cards:
		cards[card.tile] = card.goods[0]
	var earns := {}
	var engines := PackedStringArray()
	for board: String in ["supply", "demand"]:
		for tile: String in now.tiles:
			if not before.tiles.has(tile) or now.tiles[tile][board] <= before.tiles[tile][board]:
				continue
			var good: String = cards[tile]
			earns[tile] = "%s earns %s instead of %s" % [good, Words.dollars(_ask("prices", {"year": int(now.year)})[good].freight, true), Words.dollars(_ask("prices", {"year": int(before.year)})[good].freight, true)]
			if board == "supply":
				for name: String in Engines.told().engines:
					if Engines.of(name).opened_by == "%s supply %d" % [Words.capital(tile), now.tiles[tile].supply]:
						engines.append(" New engine for sale: %s." % Engines.title(name))
	return "" if earns.is_empty() else "The new year has begun: a unit of %s.%s" % [", ".join(earns.values()), "".join(engines)]


# --- the buttons to click -----------------------------------------------------------------------------


static func _or(first: Array, then: Array) -> Array:
	return then if first.is_empty() else first


## The button that leads to the schedules next; none once they are open.
func _to_schedules() -> Array:
	return ["trains"] if seen.trains_tab == "" else [] if seen.trains_tab == book().schedules_tab else ["tab:" + book().schedules_tab]


## What leads to a schedule of several; none once it is open.
func _open_schedule(found: Dictionary) -> Array:
	return _or(_to_schedules(), [] if found.schedule.id == seen.schedule else ["schedule:" + found.schedule.id])


## The list of stations, and on it the one by a place.
func _adding(place: Vector2i) -> Array:
	return ["add_stop"] + near(place).slice(0, 1).map(func(cell: Vector2i) -> String: return "stop:" + name_of(cell))


func _at_speed(speed: float) -> Array:
	return [] if seen.speed >= speed else ["speed:%d" % speed]


## The way to the first engine's Buy button, which is framed only once that one is picked.
func _buy_spots() -> Array:
	if seen.buying_train:
		return ["buy_engine" if seen.engine == book().first_engine else "engine:" + book().first_engine]
	return _or(_to_schedules(), ["buy_train"])


## The way to a good to load at Ashford on the train to Brookby, and once it has a car the train has no room
## for, to the last one it takes, for the player to make room.
func _another_car_spots(good: String) -> Array:
	var found := line()
	if found.is_empty() or found.out < 0:
		return _to_schedules()
	var pulled := _pulled(found)
	if pulled > 0 and _cars_for(found, good) > 0 and not _pulled_for(found, good):
		return _or(_open_schedule(found), ["car:%d:%d" % [found.out, pulled - 1]])
	return _or(_open_schedule(found), ["cargo:%d:%s" % [found.out, good]])


## A new schedule from one place to another, its stops, its cars for a good, the lock on them if it `waits`
## for a full load, and a train for it, one at a time.
func _new_train_spots(start: Vector2i, end: Vector2i, good: String, cars: int, waits := false) -> Array:
	if seen.buying_train:
		return _buy_spots()
	if not _to_schedules().is_empty():
		return _to_schedules()
	var found := _line_from(start, end)
	if found.is_empty():
		var fresh := _schedules().any(func(each: Dictionary) -> bool: return each.id == seen.schedule and each.stops.is_empty())
		return _adding(start) if fresh else ["new_schedule"]
	if not _open_schedule(found).is_empty():
		return _open_schedule(found)
	if found.back < 0:
		return _adding(end)
	if _cars_for(found, good) < cars:
		return ["cargo:%d:%s" % [found.out, good]]
	return ["locks:%d" % found.out] if waits and not _waits_for(found, good) else ["buy_train"]


## The next good to share a car with wheat, to load at Ashford, and the car there to drop it on.
func _drag_spots() -> Array:
	var cars := _cars(line(), "out")
	var car := _goods_car(cars)
	if car < 0:
		return []
	for good: String in book().sharing + ["wheat"]:
		if good not in cars[car].goods:
			return ["cargo:%d:%s" % [line().out, good], "car:%d:%d" % [line().out, car]]
	return []


## The suggested cards still to pick on a board, then Confirm.
func _card_spots(board: String) -> Array:
	var told_: Dictionary = _ask("boards")[board]
	if int(told_.picks_left) == 0:
		return ["confirm_cards"]
	var picked: Array = told_.cards.filter(func(card: Dictionary) -> bool: return card.picked > 0).map(func(card: Dictionary) -> String: return card.tile)
	var left: Array = book().suggested[board].filter(func(tile: String) -> bool: return tile not in picked)
	return left.slice(0, int(told_.picks_left)).map(func(tile: String) -> String: return "card:%s:%s" % [board, tile])
