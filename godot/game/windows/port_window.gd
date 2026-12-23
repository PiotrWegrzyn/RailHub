## A port: its size, how satisfied it is, the goods it gives and takes with the tier of each and how much of its
## month went, the player's shares of it, for a port the player controls the good a mega port's owner picks and
## what its ships carry to their other ports, and where what it gave went.
extends "kit/window.gd"

const BuildingTile := preload("building_tile.gd")
const HexDetails := preload("hex_details.gd")

const SIZES := ["port", "big port", "mega port"]
const MERGES := {
	"port": "Two ports in a neighbourhood merge into a big port",
	"big port": "Two big ports in a neighbourhood merge into a mega port",
	"mega port": "The largest port",
}
const TIERS := {"common": Color("34994A"), "rare": Color("3D7DD8"), "epic": Color("9A4FD0"), "legendary": Color("E0A32E")}
const NAMES := 118.0
const MARKS := 16.0

## Another port is shown from its top.
var cell: Vector2i:
	set(to):
		if to != cell and _scroll != null:
			_scroll.scroll_vertical = 0
		cell = to
var told: Dictionary = {}
## What its cell's own window would tell, null where nothing is known of it.
var about: Variant = null
var _good := ""
var _to: Variant = null
var _said := ""


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(470, 0)
	most = 640.0
	keeps = ["_good", "_to"]


func refresh() -> void:
	var answer: Variant = Answers.ask("port", {"cell": cell})
	if answer == null:
		close()
		return
	told = answer
	about = Answers.ask("cell", {"cell": cell})
	super()


func close() -> void:
	if stage.is_open("shares"):
		stage.window("shares").close()
	super()


static func name_of(kind: String, at: Vector2i) -> String:
	return "%s at %d, %d" % [Words.capital(kind), at.y, at.x]


func head() -> Dictionary:
	return {"title": name_of(told.kind, cell), "icon": Icons.ANCHOR, "lamps": [SIZES.find(told.kind) + 1, SIZES.size()],
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", stage.look_at.bind(cell)]]}


func build(ui: Rows) -> void:
	# A port fills its cell, so it is the only building there.
	var port: Variant = null if about == null else about.buildings[0]
	var top := ui.row({"gap": 10})
	top.draw(BuildingTile, {"kind": told.kind, "box": Vector2(92, 70)})
	var side := top.column({"gap": 4, "stand": "middle"})
	if port != null:
		HexDetails.standing(side, port)
	var mine: Array = Answers.ask("shares", {"cell": cell}).filter(func(each: Dictionary) -> bool: return each.kind == told.kind)
	if not mine.is_empty():
		var line := side.row({"gap": 8})
		var held: int = mine[0].owned
		line.text("Yours: %s of %s shares" % [Words.number(held), Words.number(mine[0].total)] if held > 0 else "%s shares, none yours" % Words.number(mine[0].total), "" if held > 0 else "muted", {"stand": "middle"})
		line.push()
		line.button("Shares", stage.open.bind("shares", {"cell": cell, "kind": told.kind}))
	ui.text(MERGES[told.kind], "muted small", {"wrap": true})
	if port != null:
		HexDetails.points(ui, about.points)
	ui.section("Supply", "What it gives a month, and how much of it buildings and stations took last month")
	for slot in told.gives:
		_slot(ui, slot, Palette.MADE_FILL, "taken")
	for good in told.landed:
		_by_ship(ui, good, "%s landed" % Words.number(told.landed[good]), "by ship")
	if told.gives.is_empty() and told.landed.is_empty():
		ui.text("Nothing", "muted")
	if port != null and port.work != null:
		_work(ui, port.work)
	ui.section("Demand", "What it takes a month, and how much of it came last month")
	for slot in told.takes:
		_slot(ui, slot, Palette.MET_FILL, "met")
	for ship in told.ships:
		_by_ship(ui, ship.good, "%s of %s" % [Words.number(ship.held), Words.number(ship.room)], "in store to ship")
	if told.takes.is_empty() and told.ships.is_empty():
		ui.text("Nothing", "muted")
	if port != null:
		HexDetails.bonuses(ui, port.bonus)
		HexDetails.handed(ui, about.handed)


## What the player does with a port of theirs, always in view.
func foot(ui: Rows) -> void:
	# as far in as what scrolls over it
	var inset := ui.row({"gap": 0})
	inset.space(SHADOW)
	var box := inset.column()
	inset.space(SHADOW)
	if not told.controlled:
		box.line()
		box.text("Control it to pick goods for it and ship them", "muted")
		return
	if told.can_pick:
		_pick(box)
	_ships(box)


func _slot(ui: Rows, slot: Dictionary, fill: Color, done: String) -> void:
	var row := ui.row({"gap": 6})
	row.dot(TIERS[slot.tier], 12.0, {"tip": "%s good" % Words.capital(slot.tier), "stand": "middle", "width": MARKS})
	row.good(slot.good, 24.0, {"column": true})
	row.text(slot.good, "", {"stand": "middle", "width": NAMES, "cut": true})
	var tip := "%s a month, %s" % [Words.number(slot.amount), "picked" if slot.picked else "drawn"]
	if slot.last == null:
		row.text("%s a month" % Words.number(slot.amount), "", {"stand": "middle", "tip": tip})
	else:
		row.bar(slot.last, slot.amount, fill, {"fill": true, "tip": "%s; %s %s last month" % [tip, Words.number(slot.last), done]})


func _work(ui: Rows, work: Dictionary) -> void:
	var row := ui.row({"gap": 6})
	row.space(MARKS)
	row.good(work.good, 24.0, {"column": true})
	row.text(work.good, "", {"stand": "middle", "width": NAMES, "cut": true})
	row.bar(work.done, work.wanted, Palette.MADE_FILL, {"fill": true, "tip": "%s a month\n%s" % [HexDetails.of_all(work), HexDetails.WORK_HELP]})


func _by_ship(ui: Rows, good: String, amount: String, how: String) -> void:
	var row := ui.row({"gap": 6})
	row.text(Icons.SHIP, "muted small", {"stand": "middle", "width": MARKS})
	row.good(good, 24.0, {"column": true})
	row.text(good, "", {"stand": "middle", "width": NAMES, "cut": true})
	row.text(amount, "", {"stand": "middle"})
	row.text(how, "muted small", {"stand": "middle"})


func _pick(ui: Rows) -> void:
	ui.section("Your pick", "A good of any tier this mega port gives as well, as much as its tier is worth")
	var now: Variant = null
	var held := {}
	for slot in told.gives + told.takes:
		held[slot.good] = true
		if slot.picked:
			now = slot
	var list: Array = [{"text": "none", "value": null}]
	for choice in told.pick_choices:
		if held.has(choice.good) and (now == null or now.good != choice.good):
			continue
		list.append({"text": "%s (%s)" % [choice.good, choice.tier], "value": [choice.good, choice.tier], "good": choice.good})
	ui.pick("none" if now == null else "%s (%s)" % [now.good, now.tier], list, null if now == null else [now.good, now.tier], func(to: Variant) -> void:
		_said = stage.act("pick_port_good", {"cell": cell, "good": "" if to == null else to[0], "tier": "" if to == null else to[1]}).get("message", ""), {"fill": true})


func _ships(ui: Rows) -> void:
	ui.section("Ships  %d of %d" % [told.ships.size(), told.most_ships])
	for ship in told.ships:
		var row := ui.row({"gap": 6})
		row.good(ship.good, 24.0)
		row.text("%s to %s" % [ship.good, _port(ship.to_cell)], "", {"stand": "middle"})
		row.push()
		row.knob(Icons.TIMES, func() -> void: stage.act("ship_goods", {"cell": cell, "good": ship.good, "to": null}), {"size": 24.0, "tip": "Stop shipping it"})
	if told.target_cells.is_empty():
		ui.text("Control another port to ship goods to it", "muted")
		return
	if told.ships.size() < told.most_ships:
		var shipped: Array = told.ships.map(func(ship: Dictionary) -> String: return ship.good)
		var goods: Array = told.ship_choices.filter(func(good: String) -> bool: return good not in shipped)
		if _good not in goods:
			_good = goods[0]
		if _to not in told.target_cells:
			_to = told.target_cells[0]
		var row := ui.row({"gap": 6})
		row.pick(_good, goods.map(func(good: String) -> Dictionary: return {"text": good, "value": good, "good": good}), _good, func(to: String) -> void: _good = to, {"fill": true})
		row.pick(_port(_to), told.target_cells.map(func(at: Vector2i) -> Dictionary: return {"text": _port(at), "value": at}), _to, func(to: Vector2i) -> void: _to = to, {"fill": true})
		row.button("%s  Ship" % Icons.SHIP, func() -> void: _said = stage.act("ship_goods", {"cell": cell, "good": _good, "to": _to}).get("message", ""), {"look": "Main",
			"tip": "It buys the good from trains into its store, and every month a ship carries\n%d wagons of it to the other port, free, which gives it to trains" % told.ship_wagons})
	if _said != "":
		ui.text(_said, "muted", {"wrap": true})


func _port(at: Vector2i) -> String:
	for each in Answers.ask("built", {"cell": at}):
		if each.what == "building" and each.kind in SIZES:
			return name_of(each.kind, at)
	return name_of("port", at)
