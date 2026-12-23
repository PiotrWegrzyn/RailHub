## A cell of the map: its land and points, and every building there with how satisfied it is, what it makes,
## takes and holds, how last month went for it, and where what it made went. A port's window tells of the
## port with some of the same pieces.
extends "kit/window.gd"

const Bit := preload("kit/bit.gd")
const Buildings := preload("buildings.gd")
const BuildingTile := preload("building_tile.gd")
const RecipeBook := preload("recipe_book.gd")
const Search := preload("search_window.gd")

const NONE := 0.5
const HANDED := 8
const POINTS_HELP := "Points here, of those in the neighbourhood: buildings draw more of their kind to come up where the points they want stand"
const MADE_HELP := "Last month: how much of each good it makes buildings and stations took, of the most it can make"
const GOT_HELP := "Last month: how much it got of each good it must have, of what it needs"
const BONUS_HELP := "Last month: how much it got of each good it can do without, of what it wants"
const WORK_HELP := "Buildings make work when they are satisfied: all of it at 100%. It goes to the homes up to 8 cells around."

## Another cell is shown from its top.
var cell: Vector2i:
	set(to):
		if to != cell and _scroll != null:
			_scroll.scroll_vertical = 0
		cell = to
var told: Dictionary = {}
## The kinds of works whose recipes are written out.
var books: Dictionary = {}
var _shares: Dictionary = {}


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(500, 0)
	most = 640.0
	keeps = ["books"]


func refresh() -> void:
	var answer: Variant = Answers.ask("cell", {"cell": cell})
	if answer == null:
		close()
		return
	told = answer
	_shares = {}
	for each in Answers.ask("shares", {"cell": cell}):
		_shares[each.kind] = each
	super()


func close() -> void:
	if stage.is_open("shares"):
		stage.window("shares").close()
	super()


func head() -> Dictionary:
	var names: Array = told.buildings.map(func(row: Dictionary) -> String: return row.kind)
	var title: String = told.title
	var land: String = told.land
	if not names.is_empty():
		title = " and ".join(names.slice(0, 2)) + (" +%d" % (names.size() - 2) if names.size() > 2 else "")
		land = told.title + Words.DOT + told.land
	return {"title": Words.capital(title), "icon": Icons.HOME if not names.is_empty() else Icons.MAP_MARKER, "subtitle": land,
		"buttons": [[Icons.CROSSHAIRS, "Look at it on the map", stage.look_at.bind(cell)]]}


func build(ui: Rows) -> void:
	points(ui, told.points)
	if told.buildings.is_empty() and told.others.is_empty():
		ui.text("Nothing built here", "muted")
	for row in told.buildings:
		_building(ui.card({"gap": 6}), row)
	for other in told.others:
		ui.text("•  " + other, "", {"wrap": true})
	handed(ui, told.handed)
	_good_here(ui)


## The points in a cell and of those around, each kind on a chip.
static func points(ui: Rows, around: Array) -> void:
	if around.is_empty():
		ui.text("No points nearby", "muted small")
		return
	var chips := ui.flow({"gap": 6})
	for each in around:
		var last: bool = each == around[-1]
		var place_ := chips.row({"gap": 6}) if last else chips
		place_.chip("%s %d/%d" % [Words.capital(each.name), each.here, each.nearby], {"tip": "%s points: here / nearby" % each.name})
		if last:
			place_.help(POINTS_HELP)


## The name of a kind of building, how many of it there are and how satisfied they were last month.
static func standing(ui: Rows, row: Dictionary) -> void:
	var name_ := ui.row({"gap": 6})
	name_.text(Words.capital(row.kind), "bold", {"colour": Buildings.rarity(row.kind), "tip": Buildings.rarity_told(row.kind)})
	name_.text("× %d" % row.count, "muted")
	name_.push()
	if row.miracle:
		name_.text("MIRACLE: always 100%!", "gain")
	else:
		name_.text(row.mood, "", {"colour": Palette.MOODS.get(row.mood, Palette.MUTED)})
	if row.percent == null:
		return
	var meter := ui.row({"gap": 6})
	meter.meter(row.percent, Palette.CHERRY if row.unsatisfied else Palette.MADE_FILL, "%s satisfied" % Words.percent(row.percent), {"past": Palette.OLIVE,
		"tip": "Satisfied %s last month: 100%% with all it must have, more with bonus goods. Buildings breed by the square of it: half satisfied a quarter as fast, at 150%% more than twice as fast" % Words.percent(row.percent)})
	if row.explained != "":
		meter.help(row.explained)


func _building(ui: Rows, row: Dictionary) -> void:
	var top := ui.row({"gap": 10})
	top.draw(BuildingTile, {"kind": row.kind, "box": Vector2(78, 60)})
	standing(top.column({"gap": 4, "fill": true, "stand": "middle"}), row)
	var boosts := {}
	if row.recipes.is_empty():
		_goods(ui, "Makes", MADE_HELP, row.gave + ([] if row.work == null else [row.work]), Palette.MADE_FILL)
		_goods(ui, "Needs", GOT_HELP, row.got, Palette.MET_FILL)
	else:
		_recipes(ui, row)
		for recipe in row.recipes:
			for part in recipe.boosts:
				boosts[part.good] = true
	bonuses(ui, row.bonus.filter(func(flow: Dictionary) -> bool: return not boosts.has(flow.good)))
	_held(ui, row.stock.filter(func(each: Dictionary) -> bool: return each.amount >= NONE))
	var shares: Variant = _shares.get(row.kind)
	if shares != null and shares.lot_price != null:
		var line := ui.row({"gap": 8})
		if shares.owned > 0:
			line.text("Yours: %s of %s shares" % [Words.number(shares.owned), Words.number(shares.total)], "", {"stand": "middle"})
		else:
			line.text("%s shares, none yours" % Words.number(shares.total), "muted", {"stand": "middle"})
		line.push()
		line.button("Shares", stage.open.bind("shares", {"cell": cell, "kind": row.kind}), {"name": "shares", "lock": true})


## Goods with how much of each went or came last month on bars, two to a row.
func _goods(ui: Rows, title: String, help: String, flows: Array, fill: Color) -> void:
	if flows.is_empty():
		return
	ui.section(title, help)
	var column := _badged(flows)
	var grid := ui.grid(2, {"gap": 8, "fill": true})
	for flow in flows:
		var half := grid.row({"gap": 5, "fill": true})
		half.good(flow.good, 22.0, {"column": column})
		half.bar(flow.done, flow.wanted, fill, {"fill": true, "tip": "%s: %s a month" % [flow.good, of_all(flow)] + (
			"\nWeighs %s of its satisfaction" % Words.percent(flow.weight) if flow.get("weight") != null else "") + ("\n" + WORK_HELP if flow.good == "work" else "")})
		half.text(Words.percent(flow.weight) if flow.get("weight") != null else "", "muted small", {"width": 32})


## Whether a category stands beside the icon of any of these goods, for which all of them then leave room.
static func _badged(flows: Array) -> bool:
	return flows.any(func(flow: Dictionary) -> bool: return not Bit.Goods.badges(flow.good).is_empty())


static func _amount(value: float) -> String:
	return Words.number(value) if value >= 10.0 else Words.number(value, 1).trim_suffix(".0")


static func of_all(flow: Dictionary) -> String:
	return "%s of %s" % [_amount(flow.done), _amount(flow.wanted)]


## The bonus goods they can do without, each over a small bar of how much of it came.
static func bonuses(ui: Rows, flows: Array) -> void:
	if flows.is_empty():
		return
	ui.section("Bonus", BONUS_HELP)
	var line := ui.flow({"gap": 8})
	for flow in flows:
		line.draw(Under, flow)


func _held(ui: Rows, stock: Array) -> void:
	if stock.is_empty():
		return
	var line := ui.flow({"gap": 10})
	line.text("Held", "muted small", {"stand": "middle", "tip": "What it holds, waiting to be used"})
	for each in stock:
		var one := line.row({"gap": 3})
		one.good(each.good, 18.0)
		one.text(Words.number(each.amount), "small", {"stand": "middle", "tip": "%s: %s held, waiting to be used" % [each.good, Words.number(each.amount)]})


# --- recipes --------------------------------------------------------------------------------------------


func _recipes(ui: Rows, row: Dictionary) -> void:
	ui.section("Takes and makes", "%s\n%s" % [GOT_HELP, MADE_HELP])
	var notes: Array = []
	for number in row.recipes.size():
		var recipe: Dictionary = row.recipes[number]
		var line := ui.row({"gap": 6})
		if row.recipes.size() > 1:
			line.text(str(number + 1), "muted", {"stand": "middle", "tip": "It makes by this first, as far as its inputs allow" if number == 0 else "It makes by this in the time the ones above leave"})
		var takes := line.column({"gap": 3, "fill": true, "stand": "middle"})
		var column := _badged(recipe.inputs + recipe.boosts)
		for part in recipe.inputs:
			_part(takes, part, false, Palette.MET_FILL, column)
		for part in recipe.boosts:
			_part(takes, part, true, Palette.OLIVE, column)
		line.text(Icons.ARROW_RIGHT, "bronze", {"stand": "middle"})
		var makes := line.column({"gap": 3, "fill": true, "stand": "middle"})
		column = _badged(recipe.outputs)
		for part in recipe.outputs:
			_part(makes, part, false, Palette.MADE_FILL, column)
		if number == row.recipes.size() - 1 and row.work != null:
			_part(makes, {"good": "work", "amount": row.work.wanted, "done": row.work.done, "wanted": row.work.wanted, "instead": false, "held": 0.0, "unsold": 0.0}, true, Palette.OLIVE, column)
		notes.append_array(_notes(recipe))
	for note in notes:
		ui.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, note], "loss small", {"wrap": true})
	var shown: bool = books.has(row.kind)
	ui.button("Hide recipes" if shown else "Show recipes", func() -> void:
		if shown: books.erase(row.kind)
		else: books[row.kind] = true, {"look": "Pill", "tip": "Each recipe written out: how much of each good goes in and how much comes out"})
	if shown:
		ui.section("Recipes")
		RecipeBook.fill(ui, row.formulas)


func _part(ui: Rows, part: Dictionary, bonus: bool, fill: Color, column: bool) -> void:
	var line := ui.row({"gap": 5, "fill": true})
	if part.instead:
		line.text("or", "muted small", {"stand": "middle"})
	line.good(part.good, 22.0, {"column": column})
	var tip: String = part.good
	if bonus:
		tip += " (bonus): " + (WORK_HELP if part.good == "work" else "it can do without this; with it, it makes more")
	if part.done == null:
		line.text("%s a month" % _amount(part.amount), "muted small", {"stand": "middle", "tip": tip})
		return
	tip += "\n%s last month" % of_all(part)
	if part.held >= NONE:
		tip += "\n%s held, waiting to be used" % Words.number(part.held)
	elif part.unsold >= NONE:
		tip += "\nMade %s; %s of it nobody took" % [Words.number(part.done + part.unsold), Words.number(part.unsold)]
	line.bar(part.done, part.wanted, fill, {"fill": true, "tip": tip})


static func _starved(part: Dictionary) -> bool:
	return part.done != null and part.done < NONE and part.held < NONE


static func _made(part: Dictionary) -> float:
	return (0.0 if part.done == null else float(part.done)) + part.unsold


## Why a recipe made or sold nothing last month.
static func _notes(recipe: Dictionary) -> Array:
	var notes: Array = []
	for part in recipe.outputs:
		if part.done != null and _made(part) >= NONE and part.done < NONE:
			notes.append("Nobody near took its %s last month: it made %s, none was taken." % [part.good, Words.number(_made(part))])
	if not notes.is_empty() or recipe.outputs.is_empty() or _made(recipe.outputs[0]) >= NONE:
		return notes
	if recipe.inputs.any(func(part: Dictionary) -> bool: return part.instead and not _starved(part)):
		return notes
	var missing: Array = recipe.inputs.filter(_starved)
	if not missing.is_empty():
		notes.append("No %s came last month, so it made no %s." % [" or ".join(missing.map(func(part: Dictionary) -> String: return part.good)), recipe.outputs[0].good])
	return notes


# --- where it went --------------------------------------------------------------------------------------


## Where what the buildings in a cell made went last month, the most first.
static func handed(ui: Rows, went: Array) -> void:
	if went.is_empty():
		return
	ui.section("Handed out to")
	for each in went.slice(0, HANDED):
		var line := ui.row({"gap": 6})
		line.good(each.good, 20.0, {"column": true})
		line.text(Words.number(each.amount, 1 if each.amount < 10.0 else 0), "bold", {"stand": "middle", "width": 44, "text": "right"})
		line.text(each.to, "muted", {"stand": "middle", "wrap": true})
	if went.size() > HANDED:
		ui.text("and %d more" % (went.size() - HANDED), "muted small")


## The good of the goods lens here: who made and wanted it, and where what came was from.
func _good_here(ui: Rows) -> void:
	if stage.corner == null or stage.corner.lens != "goods" or stage.good_shown == "":
		return
	var good: String = stage.good_shown
	var found: Variant = Answers.ask("good_in_cell", {"cell": cell, "good": good})
	if found == null:
		return
	ui.section("%s here, last month" % good)
	if found.makers.is_empty() and found.buyers.is_empty():
		ui.text("Nothing here makes or wants it.", "muted")
	for each in found.makers:
		ui.text("%s made %s, left over %s" % [each.kind, Search.amount(each.made), Search.amount(each.left)], "", {"wrap": true, "colour": Palette.MAKERS_INK})
	for each in found.buyers:
		ui.text("%s wants %s %s, got %s, short of %s" % [each.kind, Search.amount(each.wanted), each.need, Search.amount(each.got), Search.amount(maxf(each.wanted - each.got, 0.0))], "", {"wrap": true, "colour": Palette.BUYERS_INK})
	for each in found.nearby:
		ui.text("%s: %s from sellers nearby, %s from stations" % [each.need, Search.amount(each.nearby), Search.amount(maxf(each.got - each.nearby, 0.0))], "muted small", {"wrap": true})


## A bonus good over a small bar filled by how much of it came: {good, done, wanted}
class Under extends Bit:
	const ICON := 26.0

	func _init() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func room() -> Vector2:
		return Vector2(ceilf(Goods.wide(data.good, ICON)), ICON + 7.0)

	func _draw() -> void:
		var share: float = clampf(data.done / data.wanted, 0.0, 1.0) if data.wanted > 0.0 else 0.0
		Goods.draw_badged(self, data.good, Vector2.ZERO, ICON, 1.0 if share > 0.0 else 0.6)
		box(Rect2(0, ICON + 2.0, ICON, 4.0), Palette.TRACK, 2.0, Color("CDBCA3"), 1)
		if share > 0.0:
			box(Rect2(0, ICON + 2.0, maxf(ICON * share, 3.0), 4.0), Palette.OLIVE, 2.0)

	func tip_at(where: Vector2) -> String:
		var good := Goods.at_place(data.good, ICON, where)
		return "%s\n%s a month" % [Words.good_label(good), load("res://game/windows/hex_details.gd").of_all(data)]
