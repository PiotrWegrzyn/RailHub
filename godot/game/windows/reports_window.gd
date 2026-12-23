## Reports: what the company is worth against its target, what money went in and out on, the cars delivered
## each year by what they carried, its stations and the people of the map, and what every tile's goods earn.
extends "kit/window.gd"

const Chart := preload("kit/chart.gd")

const PERIODS := {1: "Monthly", 3: "Quarterly", 12: "Yearly"}
const TABS := ["Company", "Money", "Trade", "Prices"]
## How many periods the table of money shows, the one under way last, and the chart of profits at most.
const SHOWN := 5
const PROFITS := 60
const PROFIT := Color("C6974F")
const LOSS := Color("B8503C")
const LINE := Color("765639")

static var tab := 0
static var period := 12

## The tile lit on the chart of prices.
var lit := ""


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(760, 660)


func head() -> Dictionary:
	return {"title": "Reports", "icon": Icons.CHART_BAR}


func build(ui: Rows) -> void:
	ui.tabs(TABS, tab, func(now: int) -> void: tab = now)
	match tab:
		0: _company(ui)
		1: _money(ui)
		2: _trade(ui)
		3: _prices(ui)


# --- the company ----------------------------------------------------------------------------------------


func _company(ui: Rows) -> void:
	var now: Dictionary = Answers.ask("bar")
	var goal: Dictionary = now.goal
	var worth: Dictionary = now.worth
	var all := 0.0
	for each in worth.values():
		all += each
	var stats := ui.row({"gap": 8})
	stats.stat(Icons.TROPHY, "Worth", Words.short_dollars(all))
	stats.stat(Icons.MONEY_BILL, "Cash", Words.short_dollars(worth.cash), {"colour": Palette.CHERRY if worth.cash < 0.0 else Palette.INK})
	stats.stat(Icons.BUILDING, "Shares", Words.short_dollars(worth.shares), {"tip": "What its shares of buildings would fetch today"})
	stats.stat(Icons.ROAD, "Railway", Words.short_dollars(worth.stations + worth.track + worth.trains), {"tip": "Half of what its stations, track and trains would cost today"})
	ui.section("Company worth", "The %s target: %s on 1 January 2050, the green line" % [goal.difficulty.to_lower(), Words.dollars(goal.target)])
	var points: Array = []
	for each in Answers.ask("worth_history"):
		points.append([each.year + (each.month - 1) / 12.0, each.worth])
	if points.is_empty():
		ui.text("Shown from the start of the next month", "muted")
	else:
		ui.draw(Chart, {"height": 240.0, "say": "money", "monthly": true, "lines": [{"name": "", "colour": LINE, "points": points}],
			"level": {"value": goal.target, "colour": Palette.OLIVE, "name": "target"}})
	var choices: Dictionary = Answers.ask("building_choices")
	ui.section("Anger", "People's anger with your company, raised by every building of theirs it moves aside")
	var row := ui.row({"gap": 8})
	row.pad(Icons.FROWN, 26.0)
	row.text("Anger %d" % choices.anger, "bold", {"stand": "middle"})
	row.text("moving a building aside costs %s times its price" % Words.figures(choices.dearer) if choices.anger > 0 else "moving a building aside costs its plain price", "muted", {"stand": "middle"})


# --- the money ------------------------------------------------------------------------------------------


static func _period_name(each: Dictionary) -> String:
	match period:
		1: return "%s %d" % [Words.MONTHS[each.index].left(3), each.year]
		3: return "Q%d %d" % [each.index + 1, each.year]
	return str(int(each.year))


static func _sum(books: Dictionary) -> float:
	var all := 0.0
	for each in books.values():
		all += each
	return all


func _money(ui: Rows) -> void:
	var periods: Array = Answers.ask("books", {"months": period})
	var row := ui.row({"gap": 14})
	for months in PERIODS:
		row.radio(PERIODS[months], period == months, func() -> void: period = months)
	ui.section("Profit, %s" % PERIODS[period].to_lower())
	var bars: Array = []
	for each in periods.slice(maxi(0, periods.size() - PROFITS)):
		var profit := _sum(each.books)
		var bar := {"at": each.year + each.index * period / 12.0, "wide": period / 12.0, "name": _period_name(each),
			"parts": [{"name": "Profit", "colour": PROFIT if profit >= 0.0 else LOSS, "value": profit}]}
		if periods.size() <= 12:
			bar.mark = _period_name(each)
		bars.append(bar)
	ui.draw(Chart, {"height": 180.0, "say": "money", "monthly": period < 12, "bars": bars,
		"from": minf(bars[0].at, bars[-1].at + period / 12.0 * (1 - SHOWN)) if not bars.is_empty() else 0.0})
	ui.section("Money in and out")
	_table(ui, periods.slice(maxi(0, periods.size() - SHOWN)))


func _table(ui: Rows, shown: Array) -> void:
	var sums := {}
	for each in shown:
		for what in each.books:
			sums[what] = sums.get(what, 0.0) + each.books[what]
	if sums.is_empty():
		ui.text("Nothing yet", "muted")
		return
	var order := sums.keys()
	order.sort_custom(func(a: String, b: String) -> bool:
		return sums[a] < 0.0 if (sums[a] < 0.0) != (sums[b] < 0.0) else absf(sums[a]) > absf(sums[b]))
	var grid := ui.grid(shown.size() + 1, {"gap": 5, "fill": true})
	grid.text("", "", {"fill": true})
	for number in shown.size():
		grid.text(_period_name(shown[number]) + (" so far" if number == shown.size() - 1 else ""), "muted small", {"text": "right", "width": 96})
	for what in order:
		grid.text(Words.capital(what), "", {"fill": true})
		for each in shown:
			var amount: float = each.books.get(what, 0.0)
			grid.text(Words.dollars(amount) if absf(amount) >= 0.5 else "–", "gain" if amount >= 0.5 else "" if amount <= -0.5 else "muted", {"text": "right", "width": 96})
	grid.text("Profit", "bold", {"fill": true})
	for each in shown:
		var profit := _sum(each.books)
		grid.text(Words.dollars(profit), "bold gain" if profit >= 0.0 else "bold loss", {"text": "right", "width": 96})


# --- what was carried -----------------------------------------------------------------------------------


func _trade(ui: Rows) -> void:
	var years: Array = Answers.ask("years")
	ui.section("Cars delivered, by what they carried", "Every good trains delivered, the most cars in all first. Point at a bar to see the good and its cars that year.")
	var sums := {}
	var first := -1
	for number in years.size():
		for good in years[number].delivered:
			sums[good] = sums.get(good, 0.0) + years[number].delivered[good]
			if first < 0:
				first = number
	if first < 0:
		ui.text("No car has delivered anything yet.", "muted")
	else:
		var order := Words.goods().keys().filter(func(good: String) -> bool: return sums.has(good))
		var bars: Array = []
		for each in years.slice(first):
			var parts: Array = []
			for good in order:
				if each.delivered.get(good, 0) > 0:
					parts.append({"name": Words.capital(good), "colour": Words.good_colour(good), "value": float(each.delivered[good])})
			bars.append({"at": float(each.year), "wide": 1.0, "name": str(int(each.year)), "parts": parts})
		ui.draw(Chart, {"height": 240.0, "say": "car", "whole": true, "bars": bars})
		order.sort_custom(func(a: String, b: String) -> bool: return sums[a] > sums[b])
		var key := ui.flow({"gap": 12})
		for good in order:
			var entry := key.row({"gap": 4})
			entry.dot(Words.good_colour(good))
			entry.good(good, 18.0)
			entry.text(Words.number(sums[good]), "small", {"tip": "%s: %s" % [Words.capital(good), Words.count(sums[good], "car")]})
	if years.is_empty():
		return
	_steps(ui, "Stations owned", "station", years, "stations")
	_steps(ui, "Population", "people", years, "population")


func _steps(ui: Rows, title: String, say: String, years: Array, what: String) -> void:
	ui.section(title)
	ui.draw(Chart, {"height": 160.0, "say": say, "whole": true, "steps": true, "to": years[-1].year + 1.0,
		"lines": [{"name": "", "colour": LINE, "points": years.map(func(each: Dictionary) -> Array: return [float(each.year), float(each[what])])}]})


# --- the prices -----------------------------------------------------------------------------------------


func _prices(ui: Rows) -> void:
	var years: Array = Answers.ask("price_history")
	if years.is_empty():
		return
	var now: Dictionary = years[-1].tiles
	ui.text("What a unit of every tile's goods earns against its base price: less the higher its supply, more the higher its demand. Prices change only as tiles go up, on 1 January.", "muted", {"wrap": true, "size": 14})
	var lines: Array = []
	for tile in now:
		var points: Array = []
		for each in years:
			if each.tiles.has(tile):
				points.append([float(each.year), each.tiles[tile].price])
		lines.append({"name": Words.capital(tile), "colour": LINE, "points": points, "lit": tile == lit})
	ui.draw(Chart, {"height": 250.0, "say": "percent", "quiet": true, "lines": lines})
	ui.text("Point at a line, or at a tile below, to follow it.", "muted small")
	var tiles := now.keys()
	tiles.sort_custom(func(a: String, b: String) -> bool: return now[a].price < now[b].price)
	var heads := ui.row({"gap": 6})
	heads.space(2)
	heads.text("Tile", "muted small", {"fill": true})
	for each in ["Price", "Supply level", "Demand level"]:
		heads.text(each, "muted small", {"text": "right", "width": 100})
	heads.space(2)
	for tile in tiles:
		var row := ui.entry(lit == tile, func() -> void: lit = "" if lit == tile else tile)
		row.text(Words.capital(tile), "", {"fill": true})
		row.text(Words.percent(now[tile].price), "bold", {"text": "right", "width": 100})
		row.text(str(int(now[tile].supply)), "", {"text": "right", "width": 100})
		row.text(str(int(now[tile].demand)), "", {"text": "right", "width": 100})
