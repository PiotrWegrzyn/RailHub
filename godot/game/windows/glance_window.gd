## A station at a glance, what a left click on it opens: what it holds, who waits there and what the
## buildings around it still want, with the button opening all of it.
extends "kit/window.gd"

const RIDERS := ["passengers", "mail"]

var station: Vector2i
var told: Dictionary = {}


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(380, 0)


func refresh() -> void:
	var answer: Variant = Answers.ask("station", {"station": station})
	if answer == null:
		close()
		return
	told = answer
	super()


func head() -> Dictionary:
	return {"title": told.name, "icon": Icons.BUILDING, "lamps": [told.level, told.most_level],
		"subtitle": "level %d of %d" % [told.level, told.most_level],
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", stage.look_at.bind(station)]]}


func build(ui: Rows) -> void:
	var held: Array = told.supply.filter(func(flow: Dictionary) -> bool: return flow.amount >= 0.5 and flow.good not in RIDERS)
	var waiting: Array = told.supply.filter(func(flow: Dictionary) -> bool: return flow.amount >= 0.5 and flow.good in RIDERS)
	var short: Array = told.demand.filter(func(flow: Dictionary) -> bool: return flow.amount >= 0.5)
	short.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.amount > b.amount)
	_goods(ui, "In its stockpile", "Up to %d cars of each good" % told.cars, held, "empty", "held")
	_goods(ui, "Waiting", "Up to %d coaches of passengers and as many vans of mail" % told.cars, waiting, "nobody", "waiting")
	_goods(ui, "Still wanted", "What the buildings around are still short of", short, "nothing", "more taken")
	ui.space(4)
	ui.button("Open the station", stage.open.bind("station", {"station": station}), {"look": "Main", "fill": true, "tip": "Its level, storage, facilities and trains; a right click on it opens this too"})


static func _goods(ui: Rows, title: String, help_: String, flows: Array, none: String, what: String) -> void:
	ui.section(title, help_)
	if flows.is_empty():
		ui.text(none, "muted")
		return
	var line := ui.flow({"gap": 10})
	for flow in flows:
		var tip := "%s: %s %s" % [flow.good, Words.number(flow.amount), what]
		if flow.room > 0.0:
			tip += "\nRoom for %s" % Words.number(flow.room)
		var one := line.row({"gap": 3, "tip": tip})
		one.good(flow.good, 24.0)
		one.text(Words.number(flow.amount), "", {"stand": "middle"})
