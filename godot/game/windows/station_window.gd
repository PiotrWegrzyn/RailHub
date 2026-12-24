## The station window: at its left its goods on two tabs, at a glance and each good's way through it; at
## its right its town, reach and room, the trains calling there, what it hands goods out to and its
## facilities, with the buttons raising its level, adding storage and moving it always in view.
extends "kit/window.gd"

const FlowCard := preload("flow_card.gd")
const TrafficPanel := preload("traffic_panel.gd")
const Told := preload("data/told.gd")

const FACILITY_ICONS := {
	"engine shed": Icons.HOME, "sand tower": Icons.TACHOMETER, "post office": Icons.ENVELOPE, "refreshment room": Icons.COFFEE_CUP,
	"cattle pens": preload("icons/cow.png")}
const TOWN_HELP := "Passengers and mail only board for a stop in another town, so two stations in one town can't carry them to each other"
const SUPPLY_HELP := "Under the warehouse: at the station now, full at all it can hold\nUnder the works: came last month, full at the most that could\nTriangles: on average over the last 3 months\nRest the cursor on a card to see which number is which"
const DEMAND_HELP := "Numbers: still wanted. Colour: met\nLeft: this month. Right: last month\nTriangles: on average over the last 3 months\nRest the cursor on a card to see which number is which"
const TRAFFIC_HELP := "Over an arrow: last month. Under it, Ø: the average over the last 3 months\nThe thicker it is, the more full cars\nTrain: up, unloaded here; down, taken away; right, straight to the buildings\nTiles: the most they could make, held now, still wanted"
const TRAINS_NAMED := 8

var station: Vector2i
var tab := 0
var reached_open := false
var told: Dictionary = {}
var cash := 0.0


func _init() -> void:
	stands = Stands.WHOLE
	scrolls = false
	keeps = ["tab", "reached_open"]


func refresh() -> void:
	var answer: Variant = Answers.ask("station", {"station": station})
	if answer == null:
		close()
		return
	told = answer
	cash = Answers.ask("bar").cash
	super()


func head() -> Dictionary:
	return {
		"title": told.name, "icon": Icons.BUILDING, "lamps": [told.level, told.most_level],
		"subtitle": "Station  ·  level %d of %d" % [told.level, told.most_level],
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", func() -> void:
			stage.look_at(station)
			close()]]}


func build(ui: Rows) -> void:
	var sides := ui.row({"gap": 10, "down": true, "fill": true})
	var goods := sides.column({"down": true, "fill": true})
	goods.tabs(["Overview", "Advanced"], tab, func(to: int) -> void: tab = to)
	if tab == 0:
		_overview(goods)
	else:
		_traffic(goods)
	sides.draw(Bits.Upright, {})
	var wide := clampf((size.x - 60.0) * 0.34, 300.0, 460.0)
	var side := sides.column({"down": true, "fill": false, "width": wide})
	var page := side.scroll()
	_lines(page)
	_room(page)
	_trains(page)
	_reached(page)
	_facilities(page)
	_main_buttons(side)


func _overview(ui: Rows) -> void:
	var halves := ui.scroll().row({"gap": 14, "fill": true})
	for half in [["Supply", SUPPLY_HELP, told.supply, "nothing held or made around"], ["Demand", DEMAND_HELP, told.demand, "nothing wanted"]]:
		if half[0] == "Demand":
			halves.draw(Bits.Upright, {"colour": Color(Palette.BRONZE, 0.7), "line": 2.0})
		var column := halves.column({"stand": "top"})
		column.section(half[0], half[1])
		column.space(2)
		flows(column, half[2], half[3])


## Goods or needs at a glance, as many to a line as fit.
static func flows(ui: Rows, list: Array, none: String) -> void:
	if list.is_empty():
		ui.text(none, "muted")
		return
	var line := ui.flow({"gap": 14})
	for flow in list:
		line.draw(FlowCard, {"flow": flow})


func _traffic(ui: Rows) -> void:
	if told.traffic.is_empty():
		ui.text("Nothing came here or left over the last 3 months", "muted")
		return
	var room: float = _box.size.x - clampf((size.x - 60.0) * 0.34, 300.0, 460.0) - 40.0
	var columns := clampi(int((room + 14.0) / (420.0 + 14.0)), 1, told.traffic.size())
	var heads := ui.row({"gap": 14, "fill": true})
	for number in columns:
		var head_ := heads.row({"fill": true, "gap": 6})
		head_.space(4)
		head_.text(Icons.INDUSTRY, "muted small")
		head_.text("SUPPLY", "muted tiny", {"stand": "middle"})
		if number == 0:
			head_.help(TRAFFIC_HELP)
		head_.push()
		head_.text("STOCKPILE", "muted tiny", {"stand": "middle"})
		head_.push()
		head_.text("DEMAND", "muted tiny", {"stand": "middle"})
		head_.space(4)
	var most := 0.0
	for way in told.traffic:
		most = maxf(most, TrafficPanel.most(way))
	var lines := ui.scroll().row({"gap": 14, "fill": true})
	var stacks: Array = []
	var ends: Array = []
	for number in columns:
		stacks.append(lines.column({"gap": 10, "stand": "top"}))
		ends.append(0.0)
	for way in told.traffic:
		var shortest: int = ends.find(ends.min())
		var by_train := TrafficPanel.went(way.unloaded) or TrafficPanel.went(way.loaded)
		ends[shortest] += 152.0 if by_train else 88.0
		stacks[shortest].draw(TrafficPanel, {"way": way, "most": most})


func _lines(ui: Rows) -> void:
	if not told.joined:
		ui.text("%s  Not joined by track to another station: it gathers and hands out nothing" % Icons.EXCLAMATION_TRIANGLE, "loss", {"wrap": true})
	ui.section("Town")
	if told.town == 0:
		ui.text("No town: nobody here sends passengers")
		return
	var row := ui.row({"gap": 6})
	row.dot(Palette.town(told.town))
	var others: Array = told.town_shared_with
	if others.is_empty():
		row.text("Its own town")
	else:
		row.text("Shared with %s" % ", ".join(others), "", {"wrap": true})
	row.help(TOWN_HELP)


func _room(ui: Rows) -> void:
	var rules: Dictionary = Told.words().station
	ui.section("Reach and room")
	var row := ui.row({"gap": 6})
	row.stat(Icons.SIGN_OUT, "Gives", Words.count(told.gives, "cell"), {"what": "How many cells round it, and round each of its platforms, it hands goods out to"})
	row.stat(Icons.SIGN_IN, "Gathers", Words.count(told.gathers, "cell"), {"what": "How many cells round it, and round each of its platforms, it gathers spare goods from"})
	row.stat(Icons.CUBES, "Holds", Words.number(told.cars), {"wagons": true, "what": "Cars of each good, counted in the era's car for it: %d for each level, and %d for each of the first %d storage upgrades, a car more for every %d after. A new era's bigger cars hold more" % [
		rules.level_cars, rules.storage_cars, rules.storage_step, rules.storage_step]})


func _trains(ui: Rows) -> void:
	ui.section("Trains calling")
	var trains: Array = told.trains
	if trains.is_empty():
		ui.text("No train calls here yet", "muted")
		return
	var row := ui.row()
	var names := row.column({"gap": 3})
	for train in trains.slice(0, TRAINS_NAMED):
		names.text("%s  %s" % [Icons.TRAIN, train.name])
	if trains.size() > TRAINS_NAMED:
		names.text("and %d more" % (trains.size() - TRAINS_NAMED), "muted")
	row.button("%s  Show" % Icons.TRAIN, func() -> void:
		stage.open("trains", {"calling": station, "only": "", "tab": 0, "maximized": false})
		close(), {"stand": "top", "tip": "The %s calling here, in the trains window" % Words.count(trains.size(), "train")})


func _reached(ui: Rows) -> void:
	ui.section("Hands goods out to")
	var kinds: Array = told.hands_to
	ui.opener("%s of buildings" % Words.count(kinds.size(), "kind"), func() -> void: reached_open = not reached_open, {"open": reached_open, "down_arrow": true})
	if not reached_open:
		return
	for each in kinds:
		var total: int = each.count * each.each
		var row := ui.row()
		row.space(4)
		row.text("%s%s" % [Words.capital(each.kind), " x%d" % each.count if each.count > 1 else ""], "", {"fill": true})
		row.text("%d %s %s" % [total, each.points, Words.plural("point", total)], "muted")
	if kinds.is_empty():
		ui.text("no buildings", "muted")


func _facilities(ui: Rows) -> void:
	var facilities: Array = Told.words().facilities
	var built := facilities.filter(func(each: Dictionary) -> bool: return told.facilities[each.name].built).size()
	ui.section("Facilities  %d of %d" % [built, facilities.size()], Told.words().facilities_help)
	for number in facilities.size():
		var facility: Dictionary = facilities[number]
		var now: Dictionary = told.facilities[facility.name]
		if number > 0:
			ui.line()
		var row := ui.row({"gap": 10})
		row.pad(FACILITY_ICONS[facility.name], 30.0, {"stand": "top"})
		var words := row.column({"gap": 2})
		words.text(Words.capital(facility.name))
		words.text(Words.capital(facility.effect), "muted small", {"wrap": true})
		var uses := words.row({"gap": 4})
		uses.good(facility.good)
		uses.text("%s  ·  %s a month" % [Words.amount_of(facility.good, facility.amount), Words.dollars(now.cost)], "muted small", {"stand": "middle"})
		if now.built and facility.name == "engine shed" and told.shed != null:
			_shed(words)
		_facility_button(row, facility, now)


func _shed(ui: Rows) -> void:
	var rules: Dictionary = Told.words().station
	var level: int = told.shed.level
	ui.text("Level %d of %d, %d trains" % [level, rules.shed_levels, level * rules.shed_stalls], "muted small")
	if told.shed.price == null:
		return
	_priced(ui, "%s  Level %d  %s" % [Icons.ARROW_UP, level + 1, Words.dollars(told.shed.price)], told.shed.price,
		"Adds %d stalls to its roundhouse, for %d trains" % [rules.shed_stalls, (level + 1) * rules.shed_stalls],
		_act.bind("upgrade_shed"))


func _facility_button(ui: Rows, facility: Dictionary, now: Dictionary) -> void:
	var o := {"width": 112.0, "stand": "top"}
	var uses := "Uses %s a month; %s" % [Words.amount_of(facility.good, facility.amount), facility.effect]
	if now.built:
		if facility.placed:
			ui.text("%s  Built" % Icons.CHECK, "muted", {"tip": uses, "text": "middle"}.merged(o))
		else:
			ui.button("Close", _act.bind("close_facility", {"facility": facility.name}), {"tip": "Closes it, so it costs nothing more"}.merged(o))
		return
	var low: bool = told.level < facility.level
	var no_shed: bool = facility.by_shed and not told.facilities["engine shed"].built
	var affordable: bool = cash >= now.price
	var lines: Array[String] = ["Puts it up for %s" % Words.dollars(now.price), uses]
	if not affordable:
		lines.append("Not enough money")
	if facility.placed:
		lines.append("Click, then the cell up to %d cells from the station it goes in" % Told.words().station.facility_reach)
	if low:
		lines.append("Raise the station to level %d first" % facility.level)
	if no_shed:
		lines.append("Put up an engine shed first: it stands by its lead track")
	var label := "%s  Level %d" % [Icons.LOCK, facility.level] if low else "%s  Shed" % Icons.LOCK if no_shed else "%s  %s" % [Icons.PLUS, Words.dollars(now.price)]
	ui.button(label, _put_up.bind(facility), {"off": low or no_shed or not affordable, "tip": "\n".join(lines)}.merged(o))


func _put_up(facility: Dictionary) -> void:
	if facility.placed:
		stage.take("facility", {"station": station, "facility": facility.name}, "Where does the %s go?" % facility.name)
	else:
		_act("put_up_facility", {"facility": facility.name})


func _main_buttons(ui: Rows) -> void:
	var rules: Dictionary = Told.words().station
	ui.line()
	if told.upgrade_price == null:
		ui.button("At the top level", Callable(), {"look": "Main", "fill": true, "off": true})
	else:
		_priced(ui, "%s  Upgrade to level %d  ·  %s" % [Icons.ARROW_UP, told.level + 1, Words.dollars(told.upgrade_price)], told.upgrade_price,
			"Hands out within %d cells, gathers within %d" % [told.gives + 1, told.gathers + 1] if told.level < rules.reach_level else
			"A platform more, up to %d cells away, handing out and gathering as far round it as the station does" % rules.platform_reach,
			_upgrade, {"look": "Main", "fill": true, "name": "upgrade_station"})
	var row := ui.row()
	_priced(row, "Storage  +%d cars  %s" % [int(told.storage_adds), Words.dollars(told.storage_price)], told.storage_price,
		"+%d cars of each good, %d in all" % [told.storage_adds, told.cars + told.storage_adds], _act.bind("add_storage"), {"fill": true})
	_priced(row, "%s  Move  %s+" % [Icons.ARROWS_ALT, Words.dollars(told.move_price)], told.move_price, "Move it, keeping its trains", func() -> void:
		stage.take("move_station", {"station": station}, "Where does the station go?"), {"fill": true})
	if told.platforms_left > 0:
		ui.button("%s  Add a platform beside it (%d to add)" % [Icons.PLUS, told.platforms_left], _add_platform, {
			"fill": true, "tip": "Its own way through lets lines come in from another side;\ntrains cross to it inside the station"})


## A button naming what it buys and its price, greyed out while there is not enough money for it.
func _priced(ui: Rows, label: String, price: float, detail: String, action: Callable, o := {}) -> void:
	var affordable := cash >= price
	ui.button(label, action, {"off": not affordable, "tip": detail if affordable else detail + "\nNot enough money"}.merged(o))


func _act(what: String, args := {}) -> void:
	stage.act(what, {"station": station}.merged(args))


func _upgrade() -> void:
	var done: Dictionary = stage.act("upgrade_station", {"station": station})
	if done.ok:
		refresh()
		if told.platforms_left > 0:
			_add_platform()


func _add_platform() -> void:
	stage.take("platform", {"station": station}, "Where does the new platform go?")
