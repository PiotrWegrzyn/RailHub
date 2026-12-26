## A cell of the map: its land and points, and every building there with how satisfied it is, what it makes,
## takes and holds, how last month went for it, and where what it made went. A port's window tells of the
## port with some of the same pieces.
extends "kit/window.gd"

const Bit := preload("kit/bit.gd")
const Buildings := preload("buildings.gd")
const BuildingTile := preload("building_tile.gd")
const RecipeBook := preload("recipe_book.gd")
const Search := preload("search_window.gd")
const GrowthWindow := preload("growth_window.gd")

const NONE := 0.5
const HANDED := 8
## How many of the kinds likeliest to come up are listed, and the longest wait for a new home that is put in years.
const LIKELIEST := 5
const HOME_YEARS := 1000.0
## How wide the name of a good is for the bar beside it.
const NAME_WIDE := 1.35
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
## Whether the kinds that may come up here are shown, and those that can't.
var likeliest_open := false
var blocked_open := false
var _shares: Dictionary = {}


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(560, 0)
	most = 640.0
	keeps = ["books", "likeliest_open", "blocked_open"]


func refresh() -> void:
	var answer: Variant = Answers.ask("cell", {"cell": cell})
	if answer == null or not shows(answer):
		close()
		return
	told = answer
	_shares = {}
	for each in Answers.ask("shares", {"cell": cell}):
		_shares[each.kind] = each
	super()


## Whether what a cell tells now still holds what the window is about.
func shows(_answer: Dictionary) -> bool:
	return true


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
	_may_come_up(ui)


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


## The name of a kind of building, how many of it there are and how satisfied they were last month; without the name
## and the number where the window's title has them.
static func standing(ui: Rows, row: Dictionary, named := true) -> void:
	var name_ := ui.row({"gap": 6})
	if named:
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


func _building(ui: Rows, row: Dictionary, named := true) -> void:
	var top := ui.row({"gap": 10})
	top.draw(BuildingTile, {"kind": row.kind, "box": Vector2(78, 60)})
	standing(top.column({"gap": 4, "fill": true, "stand": "middle"}), row, named)
	_trades(ui, row)
	bonuses(ui, _bonus_of(row), row.work, row.recipes.size() > 1)
	_told_of_recipes(ui, row)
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


## Their supply on the left, what they make, and on the right their demand, what they must have for it, as in a station's
## window: how much of each went and came last month on bars, a works' recipes under one another.
func _trades(ui: Rows, row: Dictionary) -> void:
	var several: bool = row.recipes.size() > 1
	var halves := _halves(ui, several)
	halves[0].section("Supply", MADE_HELP)
	halves[1].section("Demand", GOT_HELP)
	if row.recipes.is_empty():
		_recipe(ui, {"inputs": row.got, "outputs": row.gave}, "")
	for number in row.recipes.size():
		_recipe(ui, row.recipes[number], str(number + 1) if several else "", Icons.ARROW_LEFT, "It makes by this first, as far as its inputs allow" if number == 0 else "It makes by this in the time the ones above leave")


## The left and the right half of a line, with a number before them if there are several and an arrow between them.
static func _halves(ui: Rows, several: bool, stand := "middle", number := "", arrow := "", tip := "") -> Array[Rows]:
	var line := ui.row({"gap": 6})
	if several:
		line.text(number, "muted", {"stand": "middle", "width": 10, "tip": tip})
	var left := line.column({"gap": 3, "stand": stand})
	line.text(arrow, "bronze", {"stand": "middle", "width": 14})
	return [left, line.column({"gap": 3, "stand": stand})]


func _recipe(ui: Rows, recipe: Dictionary, number: String, arrow := "", tip := "") -> void:
	var halves := _halves(ui, number != "", "top" if arrow == "" else "middle", number, arrow, tip)
	for each in [[halves[0], recipe.outputs, Palette.MADE_FILL], [halves[1], recipe.inputs, Palette.MET_FILL]]:
		var column := _badged(each[1])
		for part in each[1]:
			_part(each[0], part, each[2], column)
		if each[1].is_empty():
			each[0].text("nothing", "muted small")


## Whether a category stands beside the icon of any of these goods, for which all of them then leave room.
static func _badged(flows: Array) -> bool:
	return flows.any(func(flow: Dictionary) -> bool: return not Bit.Goods.badges(flow.good).is_empty())


static func _amount(value: float) -> String:
	return Words.number(value) if value >= 10.0 else Words.number(value, 1).trim_suffix(".0")


static func of_all(flow: Dictionary) -> String:
	return "%s of %s" % [_amount(flow.done), _amount(flow.wanted)]


## The bonus goods of a building, with those its recipes make more by before its first month of trade too.
static func _bonus_of(row: Dictionary) -> Array:
	var flows: Array = row.bonus.duplicate()
	for recipe in row.recipes:
		for part in recipe.boosts:
			if not flows.any(func(flow: Dictionary) -> bool: return flow.good == part.good):
				flows.append({"good": part.good, "done": 0.0, "wanted": part.amount})
	return flows


## The bonus goods they can do without, each over a small bar of how much of it came, under their demand, and under
## their supply the work they make besides.
static func bonuses(ui: Rows, flows: Array, work: Variant = null, several := false) -> void:
	if flows.is_empty() and work == null:
		return
	ui.section("Bonus", BONUS_HELP)
	var side := ui
	if work != null:
		var halves := _halves(ui, several, "top")
		side = halves[1]
		halves[0].draw(Under, work.merged({"made": true}))
	var line := side.flow({"gap": 12})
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


## Why recipes made or sold nothing last month, and a button writing each of them out.
func _told_of_recipes(ui: Rows, row: Dictionary) -> void:
	if row.recipes.is_empty():
		return
	for recipe in row.recipes:
		for note in _notes(recipe):
			ui.text("%s  %s" % [Icons.EXCLAMATION_TRIANGLE, note], "loss small", {"wrap": true})
	var shown: bool = books.has(row.kind)
	ui.button("Hide recipes" if shown else "Show recipes", func() -> void:
		if shown: books.erase(row.kind)
		else: books[row.kind] = true, {"look": "Pill", "tip": "Each recipe written out: how much of each good goes in and how much comes out"})
	if shown:
		ui.section("Recipes")
		RecipeBook.fill(ui, row.formulas)


func _part(ui: Rows, part: Dictionary, fill: Color, column: bool) -> void:
	var line := ui.row({"gap": 5, "fill": true})
	line.good(part.good, 22.0, {"column": column})
	var tip: String = part.good
	line.text(("or " if part.get("instead", false) else "") + part.good, "loss small" if fill == Palette.MET_FILL and _starved(part) else "small",
		{"stand": "middle", "cut": true, "fill": true, "weight": NAME_WIDE, "tip": tip})
	if part.get("weight") != null:
		line.text(Words.percent(part.weight), "muted small", {"stand": "middle", "width": 27, "text": "right", "tip": "Weighs %s of its satisfaction" % Words.percent(part.weight)})
	if part.done == null:
		line.text("%s a month" % _amount(part.amount), "muted small", {"stand": "middle", "tip": tip})
		return
	tip += "\n%s last month" % of_all(part)
	if part.get("held", 0.0) >= NONE:
		tip += "\n%s held, waiting to be used" % Words.number(part.held)
	elif part.get("unsold", 0.0) >= NONE:
		tip += "\nMade %s; %s of it nobody took" % [Words.number(part.done + part.unsold), Words.number(part.unsold)]
	line.bar(part.done, part.wanted, fill, {"tip": tip})


static func _starved(part: Dictionary) -> bool:
	return part.done != null and part.done < NONE and part.get("held", 0.0) < NONE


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


# --- what may come up -----------------------------------------------------------------------------------


## When a new home can be looked for here, the chance of the kind the growth lens shows with why none, and the kinds
## likeliest to come up here and those that can't.
func _may_come_up(ui: Rows) -> void:
	var args := {"cell": cell}
	if stage.corner != null and stage.corner.lens == "growth" and stage.growth_shown != "":
		args.kind = stage.growth_shown
	var found: Dictionary = Answers.ask("growth_here", args)
	if found.home != null:
		ui.text(_home(found.home), "muted", {"wrap": true, "tip": "Once the hex is full, a new home goes up in a hex next to it."})
	if found.picked != null:
		_chance(ui, found.picked)
	var likeliest: Array = found.likeliest.slice(0, LIKELIEST)
	ui.opener("May come up here (%d)" % likeliest.size(), func() -> void: likeliest_open = not likeliest_open, {"open": likeliest_open, "down_arrow": true})
	if not likeliest_open:
		return
	if likeliest.is_empty():
		ui.text("Nothing can come up here now.", "muted")
	for each: Dictionary in likeliest:
		GrowthWindow.point(ui, "%s: %s a year" % [Words.capital(each.kind), GrowthWindow.percent(each.chance)])
	if found.blocked.is_empty():
		return
	ui.opener("Can't come up here (%d)" % found.blocked.size(), func() -> void: blocked_open = not blocked_open, {"open": blocked_open, "down_arrow": true})
	if blocked_open:
		for each: Dictionary in found.blocked:
			GrowthWindow.point(ui, "%s: %s" % [Words.capital(each.kind), each.why])


static func _home(chance: float) -> String:
	if chance <= 0.0:
		return "No new home can come up here now."
	var years := 1.0 / chance
	if years < 1.5:
		return "A new home here in about a year."
	if years > HOME_YEARS:
		return "A new home here is unlikely within %s years." % Words.number(HOME_YEARS)
	return "A new home here in about %s years." % Words.number(years)


func _chance(ui: Rows, picked: Dictionary) -> void:
	ui.section("Chance of a %s" % picked.kind)
	if picked.chance > 0.0:
		var line := ui.row({"gap": 6})
		line.text("%s a year" % GrowthWindow.percent(picked.chance), "gain")
		if picked.chance < 0.5:
			line.text("(once in ~%s years)" % Words.number(1.0 / picked.chance), "muted")
	else:
		ui.text("None now:", "bronze")
		for reason: String in picked.reasons if not picked.reasons.is_empty() else ["Its chance here is too small to count."]:
			GrowthWindow.point(ui, reason)
	if picked.one_more != null:
		ui.text(picked.one_more, "muted", {"wrap": true})


## A bonus good over a small bar filled by how much of it came, its name beside it: {good, done, wanted, made}
class Under extends Bit:
	const ICON := 24.0
	const APART := 5.0

	func _init() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func room() -> Vector2:
		return Vector2(_name_from() + ceilf(wide(data.good, Look.SMALL)), ICON + 7.0)

	func _name_from() -> float:
		return ceilf(Goods.wide(data.good, ICON)) + APART

	func _draw() -> void:
		var share: float = clampf(data.done / data.wanted, 0.0, 1.0) if data.wanted > 0.0 else 0.0
		Goods.draw_badged(self, data.good, Vector2.ZERO, ICON, 1.0 if share > 0.0 else 0.6)
		box(Rect2(0, ICON + 2.0, ICON, 4.0), Palette.TRACK, 2.0, Color("CDBCA3"), 1)
		if share > 0.0:
			box(Rect2(0, ICON + 2.0, maxf(ICON * share, 3.0), 4.0), Palette.OLIVE, 2.0)
		write(Vector2(_name_from(), ICON / 2.0 + 1.0), data.good, Palette.INK if share > 0.0 else Palette.MUTED, Look.SMALL)

	func tip_at(where: Vector2) -> String:
		var page: GDScript = load("res://game/windows/hex_details.gd")
		var says := "%s\n%s a month" % [Words.good_label(Goods.at_place(data.good, ICON, where)), page.of_all(data)]
		return says + "\n" + page.WORK_HELP if data.get("made", false) else says
