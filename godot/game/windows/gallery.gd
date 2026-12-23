## Every piece of the kit on one page, for looking at them side by side.
extends "kit/window.gd"

var number := 3.0
var ticked := true
var tab := 0


func _init() -> void:
	wanted = Vector2(900, 640)


func head() -> Dictionary:
	return {"title": "Wieliczka", "icon": Icons.BUILDING, "lamps": [2, 5], "subtitle": "Station  ·  level 2 of 5",
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", Callable()]]}


func build(ui: Rows) -> void:
	ui.tabs(["Overview", "Advanced"], tab, func(to: int) -> void: tab = to)
	ui.section("Reach and room", "How far round it the station hands goods out")
	var stats := ui.row()
	stats.stat(Icons.SIGN_OUT, "Gives", "2 cells")
	stats.stat(Icons.SIGN_IN, "Gathers", "4 cells")
	stats.stat(Icons.CUBES, "Holds", "12", {"wagons": true})
	stats.stat(Icons.TAG, "Goods pay", "normal prices")
	ui.section("Buttons")
	var buttons := ui.row()
	buttons.button("%s  Upgrade to level 3  ·  $75,000" % Icons.ARROW_UP, Callable(), {"look": "Main"})
	buttons.button("%s  Buy a train" % Icons.SHOPPING_CART, Callable())
	buttons.button("Can't", Callable(), {"off": true})
	buttons.button("%s  Sell" % Icons.TRASH, Callable(), {"look": "Danger"})
	buttons.toggle("Wait for a full load", ticked, func() -> void: ticked = not ticked)
	buttons.toggle("Every stop", false, Callable())
	buttons.knob(Icons.PLUS, Callable())
	buttons.knob(Icons.LOCK, Callable(), {"on": true})
	buttons.help("What it means")
	ui.section("Bars")
	ui.bar(34, 50, Palette.HELD_FILL)
	ui.bar(3, 50, Palette.MADE_FILL)
	ui.meter(1.3, Palette.OLIVE, "130%", {"past": Color("8FB36C")})
	ui.section("Fields")
	var fields := ui.row()
	fields.pick("Busko-Zdrój – Bejsce", ["One", "Two"], "One", Callable(), {"width": 220})
	fields.field("Wieliczka", Callable(), {"width": 160})
	fields.slider(number, 0, 10, func(to: float) -> void: number = to)
	var ticks := ui.row({"gap": 18})
	ticks.check("Show map generation", ticked, func() -> void: ticked = not ticked)
	ticks.radio("Easy", false, Callable())
	ticks.radio("Normal", true, Callable())
	ticks.chip("Era 2")
	ticks.dot(Palette.town(3))
	for name_ in ["coal", "wheat", "passengers", "mail", "bread", "steel"]:
		ticks.good(name_, 24)
	ticks.wagon()
	ui.opener("Hands goods out to 4 kinds of buildings", Callable())
	ui.opener("Facilities", Callable(), {"trailing": "0 of 5", "open": true})
	var card := ui.card()
	card.text("Peppercorn A2", "bold")
	card.text("Wait: the way ahead is taken by Rocket 6.", "muted small")
	card.text("$1,234,567,890   $8,111,111,111", "")


func foot(ui: Rows) -> void:
	ui.line()
	var buttons := ui.row()
	buttons.button("Buy it for $12,000", Callable(), {"look": "Main", "fill": true})
	buttons.button("Not now", close, {"fill": true})
