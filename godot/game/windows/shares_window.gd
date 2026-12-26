## The shares of one kind of building in a cell, in a drawer out of the side of the cell's window: how many
## there are and how many are the player's, the buttons trading them, the switch keeping their goods for the
## player's own trains, and what they brought last year and may bring next.
extends "kit/window.gd"

const BuildingTile := preload("building_tile.gd")
const Buildings := preload("buildings.gd")

## The rules shares go by: how many a building is, the fewest traded at once, the part giving control and how
## long they are held.
const RULES: JSON = preload("res://data/tables/ownership.json")
const RESERVED_HELP := "Reserved goods: your part of what it makes goes into the stations around and waits there for your trains; the stations never hand it out to the buildings around. Only with control of the buildings. Without it, your goods still go first to a train of yours waiting there to load them."
const RESULTS := [
	["{whose}: sold", "output", "What they sold of what they made, at its market price; next year at the pace of the last quarter"],
	["Yours: sold to stations", "sold", "Your part of what they made that went into your stations, paid at its market price"],
	["Yours: freight, about", "freight", "About what carrying your part on earns: its freight before what the buyer's satisfaction adds"],
]

var cell: Vector2i
## Set by every press on a Shares button, which takes away what was said of the last trade.
var kind := "":
	set(to):
		kind = to
		_said = ""
var _told: Dictionary = {}
var _lots: Array = []
var _said := ""


func _init() -> void:
	stands = Stands.FREE
	wanted = Vector2(372, 0)
	scrolls = false


## The window it is a drawer of: the cell's, the building's or the port's.
func _of() -> Control:
	for name_: String in ["cell", "building", "port"]:
		if stage.is_open(name_):
			return stage.window(name_)
	return null


func place(screen: Vector2, box: Vector2) -> Vector2:
	var owner_ := _of()
	return beside(owner_, screen, box.x) if owner_ != null else super(screen, box)


func refresh() -> void:
	var owner_ := _of()
	var mine: Array = Answers.ask("shares", {"cell": cell}).filter(func(each: Dictionary) -> bool: return each.kind == kind)
	if mine.is_empty() or owner_ == null or owner_.cell != cell:
		close()
		return
	_told = mine[0]
	_lots = Answers.ask("shares").lots
	super()


func head() -> Dictionary:
	return {"title": "Shares", "icon": Icons.CHART_PIE, "subtitle": "%s of %s yours" % [Words.number(_told.owned), Words.number(_told.total)]}


func build(ui: Rows) -> void:
	var rules: Dictionary = RULES.data
	var held := "Shares bought can be sold %d years later" % (rules.HOLD_MONTHS / 12)
	var count: int = roundi(_told.total / rules.SHARES)
	var top := ui.row({"gap": 10})
	top.draw(BuildingTile, {"kind": kind, "box": Vector2(66, 52)})
	var side := top.column({"gap": 2, "stand": "middle"})
	side.text(Words.capital(kind) + (" × %d" % count if count > 1 else ""), "bold", {"colour": Buildings.rarity(kind), "tip": Buildings.rarity_told(kind)})
	side.text("at %d, %d" % [cell.y, cell.x], "muted small")
	side.text("%s satisfied over the last quarter" % Words.percent(_told.satisfaction), "muted small")
	var part: float = float(_told.owned) / _told.total
	var needed := ceili(rules.CONTROL * _told.total)
	ui.draw(Owned, {"part": part, "control": rules.CONTROL}, {"tip": "Yours: %s of %s\nControl from %s" % [Words.number(_told.owned), Words.number(_told.total), Words.number(needed)]})
	_line(ui, "In all (%d × %s)" % [count, Words.number(rules.SHARES)], Words.number(_told.total),
		"Every building is %s shares, bought and sold %d, %d or %d at a time" % ([Words.number(rules.SHARES)] + _lots))
	_line(ui, "Yours", "%s (%s of what they make)" % [Words.number(_told.owned), Words.percent(part)], "Your part of what they make goes into your stations around them first")
	_line(ui, "Control", "yours" if _told.controls else "from %s shares" % Words.number(needed),
		"With %s of the shares a gold dollar hangs over them, stations serve all of them first and you can keep their goods for your trains; more shares only raise your part" % Words.percent(rules.CONTROL),
		"gain" if _told.controls else "")
	_line(ui, "Can sell now", Words.number(_told.sellable), held)
	if _told.owned > _told.sellable and _told.sellable_from != null:
		_line(ui, "Sellable from %d" % _told.sellable_from, Words.number(_told.owned - _told.sellable), held)
	# what has no price makes nothing to keep
	if _told.controls and _told.lot_price != null:
		var keep := ui.row({"gap": 6})
		keep.check("Reserved goods", _told.reserves, _reserve)
		keep.help(RESERVED_HELP)
	if _told.lot_price != null:
		ui.space(2)
		var trades := ui.grid(3, {"gap": 6})
		for lot in _lots:
			trades.button("Buy %d\n%s" % [lot, Words.short_dollars(_told.lot_price * lot / rules.LOT)], _trade.bind("buy_shares", lot), {"fill": true, "name": "buy_shares:%d" % lot,
				"off": _told.owned + lot > _told.total, "tip": "Buy %d shares for %s: higher the more satisfied they were over the last quarter" % [lot, Words.dollars(_told.lot_price * lot / rules.LOT)]})
		for lot in _lots:
			var few: int = _told.sellable if lot == _lots[0] and 0 < _told.sellable and _told.sellable < lot else lot
			var why := ""
			if few <= _told.sellable:
				why = "Sell %d shares for %s" % [few, Words.dollars(_told.lot_price * few / rules.LOT)]
			elif _told.sellable_from != null:
				why = "%s: from %d" % [held, _told.sellable_from]
			trades.button("Sell %d\n%s" % [few, Words.short_dollars(_told.lot_price * few / rules.LOT)], _trade.bind("sell_shares", few), {"fill": true, "off": few > _told.sellable, "tip": why})
	if _said != "":
		ui.text(_said, "bronze", {"wrap": true})
	_results(ui, count)


static func _line(ui: Rows, label: String, value: String, tip: String, style := "") -> void:
	var row := ui.row({"tip": tip})
	row.text(label, "muted")
	row.push()
	row.text(value, style)


func _trade(what: String, shares: int) -> void:
	var done: Dictionary = stage.act(what, {"cell": cell, "kind": kind, "shares": shares})
	if done.get("ok", false):
		var held: int = Answers.ask("shares", {"cell": cell}).filter(func(each: Dictionary) -> bool: return each.kind == kind)[0].owned
		_said = "You own %s shares of the %s here" % [Words.number(held), Words.many(kind)]
	else:
		_said = ""


func _reserve() -> void:
	_said = ""
	stage.act("reserve_goods", {"cell": cell, "kind": kind, "on": not _told.reserves})


func _results(ui: Rows, count: int) -> void:
	ui.section("Financial results")
	var whose := "The " + kind if count == 1 else "All %d %s" % [count, Words.many(kind)]
	var years := ["last_year", "next_year"]
	var table := ui.grid(3, {"gap": 6})
	table.text("", "", {"fill": true})
	for head_ in ["Last year", "Next year"]:
		table.text(head_, "muted small", {"text": "right", "width": 66})
	for line in RESULTS:
		table.text(line[0].format({"whose": whose}), "muted", {"tip": line[2], "wrap": true})
		for year in years:
			_money(table, null if _told[year] == null else _told[year][line[1]])
	table.text("Yours in all", "bold")
	for year in years:
		_money(table, null if _told[year] == null else _told[year].sold + _told[year].freight, "bold")


static func _money(table: Rows, amount: Variant, style := "") -> void:
	table.text("–" if amount == null else Words.short_dollars(amount), style, {"text": "right", "tip": "" if amount == null else Words.dollars(amount)})


## How much of all the shares is the player's, with a mark where control begins: {part, control}
class Owned extends "kit/bit.gd":
	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL

	func room() -> Vector2:
		return Vector2(60, 16)

	func _draw() -> void:
		var track := Rect2(0, 5, size.x, 8)
		box(track, Palette.TRACK, 4.0, Color("CDBCA3"), 1)
		if data.part > 0.0:
			box(Rect2(track.position, Vector2(maxf(size.x * data.part, 8.0), 8)), Color("D9A83C") if data.part >= data.control else Palette.BRONZE, 4.0)
		var at: float = roundf(size.x * data.control)
		draw_line(Vector2(at, 1), Vector2(at, 16), Palette.BRONZE_DARK, 1.5)
