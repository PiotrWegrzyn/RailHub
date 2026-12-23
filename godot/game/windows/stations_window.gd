## Every station in a table: its level and room, who waits there, what it holds and gathers and what the
## buildings around it still want. Filters over it keep the stations with such goods and show only those.
extends "kit/window.gd"

const StationRow := preload("station_row.gd")
const TrainsWindow := preload("trains_window.gd")
const Told := preload("data/told.gd")

const SHOWN := 0.5
const ALL := "All categories"
const TRAVELLERS := ["passengers", "mail"]
const KINDS := [
	["In stock", "Only the goods held at the station"],
	["Supply", "Only the goods the buildings it gathers from make"],
	["Demand", "Only the goods the buildings it hands out to want"],
]
const LOOK := 36.0
## How often the stations are asked for, in seconds, unless the player did something.
const ASKED_EVERY := 0.5

var kept := {}
var category := ""
var search := ""
var sorted := "Station"
var descending := false

var _stations: Array = []
var _asked_at := -INF


func _init() -> void:
	stands = Stands.WHOLE
	scrolls = false
	keeps = ["kept", "category", "search", "sorted", "descending"]


func head() -> Dictionary:
	return {"title": "Stations", "icon": Icons.BUILDING, "subtitle": Words.count(_stations.size(), "station")}


func refresh() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if stage.fresh or now - _asked_at >= ASKED_EVERY:
		_stations = Answers.ask("stations")
		_asked_at = now
	super()


func build(ui: Rows) -> void:
	if _stations.is_empty():
		TrainsWindow.hint(ui, "No stations yet. Pick Station in the build bar and click the map.")
		return
	var shown: Array = []
	for station in _stations:
		var row := _kept(station)
		if not row.is_empty():
			shown.append(row)
	_filters(ui, shown.size())
	if shown.is_empty():
		TrainsWindow.hint(ui, "No station matches the filters.")
		return
	_sort(shown)
	var heads := ui.row({"gap": 8})
	heads.space(0)
	heads.draw(StationRow.Heads, {"sorted": sorted, "descending": descending, "sort": _sort_by, "tips": _tips()})
	heads.space(LOOK + Rows.BAR)
	var lines := ui.scroll({"reserve": true})
	lines.box.add_theme_constant_override("separation", 1)
	for row in shown:
		if lines.out_of_view():
			continue
		var station: Dictionary = row.station
		var line := lines.entry(false, func() -> void: stage.open("station", {"station": station.cell}))
		line.draw(StationRow, row)
		line.knob(Icons.CROSSHAIRS, func() -> void:
			close()
			stage.look_at(station.cell), {"tip": "Look at this station"})


func _filters(ui: Rows, count: int) -> void:
	var top := ui.row({"gap": 8})
	top.field(search, func(to: String) -> void: search = to, {"hint": "%s  Search stations or goods" % Icons.SEARCH, "fill": false, "width": 260})
	for kind in KINDS:
		top.toggle(kind[0], kept.has(kind[0]), func() -> void:
			if not kept.erase(kind[0]):
				kept[kind[0]] = true, {"tip": kind[1]})
	var choices: Array = [{"text": ALL, "value": ""}]
	for each in Told.words().categories:
		choices.append({"text": Words.capital(each), "value": each})
	top.pick(ALL if category == "" else Words.capital(category), choices, category, func(to: String) -> void: category = to, {"width": 180})
	top.push()
	top.text("%d of %d" % [count, _stations.size()], "muted", {"tip": "Stations shown, of all of yours", "stand": "middle"})
	if _filtered():
		top.button("%s  Clear" % Icons.TIMES, func() -> void:
			kept.clear()
			category = ""
			search = "")


func _filtered() -> bool:
	return not kept.is_empty() or category != "" or search.strip_edges() != ""


## What a station's row shows, or nothing where the filters leave it out: a search for the station's own
## name keeps all its goods the other filters do.
func _kept(station: Dictionary) -> Dictionary:
	var goods := {}
	for flow in station.supply:
		goods[flow.good] = {"held": flow.amount, "made": 0.0 if flow.good in TRAVELLERS else flow.most, "wanted": 0.0}
	for flow in station.demand:
		if not goods.has(flow.good):
			goods[flow.good] = {"held": 0.0, "made": 0.0, "wanted": 0.0}
		goods[flow.good].wanted = flow.most
	var words := search.strip_edges().to_lower()
	if words != "" and words in station.name.to_lower():
		words = ""
	if not kept.is_empty() or category != "" or words != "":
		for good in goods.keys():
			if not _keeps(good, goods[good], words):
				goods.erase(good)
		if goods.is_empty():
			return {}
	var here := func(flow: Dictionary) -> bool: return goods.has(flow.good)
	var told := {"cell": station.cell, "name": station.name, "level": station.level, "cars": station.cars,
		"supply": station.supply.filter(here), "demand": station.demand.filter(here)}
	var waiting: Array = told.supply.filter(func(flow: Dictionary) -> bool: return flow.good in TRAVELLERS and flow.amount >= SHOWN)
	return {"station": told, "waiting": waiting}


func _keeps(good: String, told: Dictionary, words: String) -> bool:
	if kept.has("In stock") and told.held < SHOWN or kept.has("Supply") and told.made < SHOWN or kept.has("Demand") and told.wanted < SHOWN:
		return false
	var known: Dictionary = Words.goods()[good]
	if category != "" and known.category != category:
		return false
	return words == "" or words in good or known.fits.any(func(each: String) -> bool: return words in each)


func _sort_by(name_: String) -> void:
	if name_ == sorted:
		descending = not descending
	else:
		sorted = name_
		descending = name_ != "Station"


static func _sum(flows: Array, what: String) -> float:
	return flows.reduce(func(sum: float, flow: Dictionary) -> float: return sum + flow[what], 0.0)


func _key(row: Dictionary) -> Variant:
	match sorted:
		"Level": return float(row.station.level)
		"Room": return float(row.station.cars)
		"Waiting": return _sum(row.waiting, "amount")
		"Supply": return _sum(row.station.supply, "last")
		"Demand": return _sum(row.station.demand, "amount")
	return row.station.name


func _sort(rows: Array) -> void:
	rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var one: Variant = _key(a)
		var other: Variant = _key(b)
		if one == other:
			return a.station.name < b.station.name
		return other < one if descending else one < other)


static func _tips() -> Dictionary:
	var told: Dictionary = Told.words().station
	return {
		"Level": "Its level, of %d: each gives it room for %d cars more" % [told.most_level, told.level_cars],
		"Room": "How many of the era's cars of each good it has room for: %d for each level and %d or more for each storage upgrade" % [told.level_cars, told.storage_cars],
		"Waiting": "The passengers and mail waiting for a train",
		"Supply": "The goods it holds or gathers, the most held first: on the left what it holds now, filling up to all it can hold, red once full; on the right, from the top, the most the buildings around could make a month, what came a month on average over the last three and what came last month. Sorts by what came last month",
		"Demand": "What the buildings it hands out to still want, each card filling as it is met: on the left this month; on the right, from the top, the most they want a month, what they lacked on average as the last three ended and what they lacked as last month ended",
	}
