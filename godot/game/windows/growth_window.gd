## Every kind of building that comes up by itself with how many of it stand and how many the map may get a year,
## the likeliest first, and the one-off buildings this game may get; the kind picked tints the map by its chance.
extends "kit/window.gd"

const Buildings := preload("buildings.gd")
const BuildingTile := preload("building_tile.gd")
const SearchList := preload("search_list.gd")

const NUMBER := 86.0
## How faint the name of a kind is that can't come up now.
const FAINT := 0.6
## How many lines of buildings are worked out in a frame, the old answers standing till all are.
const AT_ONCE := 16
## Smaller chances read as under this percentage.
const LEAST_PERCENT := 0.0001

var query := ""
## Its lines and one-offs, as "growth" tells of them.
var told: Dictionary = {}
## The lines worked out so far of those it will show next, and what they were counted of.
var _coming: Array = []
var _counted_of: Array = []


func _init() -> void:
	stands = Stands.SIDE
	wanted = Vector2(430, 620)
	scrolls = false
	keeps = ["query"]


func head() -> Dictionary:
	return {"title": "Growth", "icon": Icons.LEAF, "subtitle": "what may come up"}


func refresh() -> void:
	if told.is_empty():
		told = Answers.ask("growth")
		_counted_of = _now()
	super()


static func _now() -> Array:
	var now: Dictionary = Answers.ask("versions")
	return [now.built, now.months]


func _process(delta: float) -> void:
	super(delta)
	if _counted_of == _now() and _coming.is_empty():
		return
	if _coming.is_empty():
		_counted_of = _now()
	var next: Dictionary = Answers.ask("growth", {"from": _coming.size(), "many": AT_ONCE})
	_coming += next.lines
	if _coming.size() == told.lines.size():
		told = {"lines": _coming, "one_offs": next.one_offs}
		_coming = []
		refresh()


func build(ui: Rows) -> void:
	ui.field(query, func(to: String) -> void: query = to, {"hint": "%s  Find a building" % Icons.SEARCH})
	ui.text("New ones the map may get; pick one to see where on the map.", "muted small", {"wrap": true})
	var heads := ui.row({"gap": 0})
	heads.space(8)
	heads.text("Building", "bronze small")
	heads.push()
	for column: String in ["Standing", "New a year"]:
		heads.text(column, "bronze small", {"text": "right", "width": NUMBER})
	heads.space(8 + Rows.BAR)
	var words := query.to_lower().split(" ", false)
	var found: Array = told.lines.filter(func(each: Dictionary) -> bool:
		return Array(words).all(func(word: String) -> bool: return each.kind.contains(word)))
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return a.per_year > b.per_year if a.per_year != b.per_year else a.kind < b.kind)
	var list := ui.scroll({"reserve": true})
	if found.is_empty():
		list.text("Nothing goes by that name.", "muted")
	list.draw(SearchList, {"rows": found.map(_row), "picked": stage.growth_shown, "press": _pick, "number": NUMBER})
	_one_offs(list)
	for each: Dictionary in told.lines:
		if each.kind == stage.growth_shown:
			_picked(ui, each)


static func _row(each: Dictionary) -> Dictionary:
	var grows: bool = each.per_year > 0.0
	var tip: Array = ["%s: %s" % [Words.capital(each.kind), a_year(each.per_year)]]
	if each.why_none != null:
		tip.append(each.why_none)
	return {"key": each.kind, "name": each.kind, "goods": [], "colour": Color(Buildings.rarity(each.kind), 1.0 if grows else FAINT), "off": false,
		"numbers": [[Words.number(each.standing), Palette.MUTED], [_short(each.per_year), Palette.OLIVE if grows else Palette.MUTED]],
		"tip": "\n".join(tip + each.other_ways)}


## Tints the map by a kind's chance, or by none.
func _pick(kind: String) -> void:
	stage.growth_shown = "" if stage.growth_shown == kind else kind
	stage.corner.show_growth()


## The one-off buildings this game may get: each one's chance, when, and why none now.
func _one_offs(ui: Rows) -> void:
	if told.one_offs.is_empty():
		return
	ui.section("One-off buildings this game may get")
	for each: Dictionary in told.one_offs:
		ui.text("%s: %s %s" % [Words.capital(each.kind), percent(each.chance), each.when], "" if each.why_none == null else "muted", {"wrap": true})
		if each.why_none != null:
			ui.text(each.why_none, "bronze", {"wrap": true})


func _picked(ui: Rows, each: Dictionary) -> void:
	ui.line()
	var row := ui.row({"gap": 10})
	row.draw(BuildingTile, {"kind": each.kind, "box": Vector2(78, 60)})
	var side := row.column({"gap": 3, "stand": "middle"})
	side.text(Words.capital(each.kind), "bold", {"colour": Buildings.rarity(each.kind), "tip": Buildings.rarity_told(each.kind)})
	side.text("%s standing, %s" % [Words.number(each.standing), a_year(each.per_year)], "muted small", {"wrap": true})
	if each.why_none != null:
		side.text(each.why_none, "bronze small", {"wrap": true})
	for way: String in each.other_ways:
		point(ui, way, "small")
	var ways := ui.row({"gap": 6})
	ways.button("%s  Likeliest cell" % Icons.CROSSHAIRS, func() -> void: stage.look_at(each.best), {"off": each.best == null})
	ways.push()
	ways.button("%s  Clear" % Icons.TIMES, _pick.bind(each.kind))


## One of several things told, its lines standing clear of the bullet before it.
static func point(ui: Rows, words: String, style := "") -> void:
	var row := ui.row({"gap": 6})
	row.text("•", style, {"stand": "top"})
	row.text(words, style, {"wrap": true})


# --- in words -------------------------------------------------------------------------------------------


## How many a year, at most: a count a year, or once in so many years.
static func a_year(many: float) -> String:
	if many <= 0.0:
		return "none"
	if many >= 1.0:
		return "up to %s a year" % Words.number(many, 1)
	var years := 1.0 / many
	if years >= 1000.0:
		return "under once in 1,000 years"
	return "up to once in %s years" % Words.number(years) if years >= 1.5 else "up to about one a year"


static func _short(many: float) -> String:
	if many <= 0.0:
		return "-"
	if many >= 1.0:
		return "%s/yr" % Words.number(many, 1)
	return "1/1000+ yr" if 1.0 / many >= 1000.0 else "1/%s yr" % Words.number(1.0 / many)


## A chance as a percentage to two digits that count.
static func percent(chance: float) -> String:
	if chance <= 0.0:
		return "0%"
	if chance >= 0.995:
		return "100%"
	var share := chance * 100.0
	if share >= 10.0:
		return "%s%%" % Words.number(share)
	if share < LEAST_PERCENT:
		return "under %s%%" % ("%f" % LEAST_PERCENT).rstrip("0")
	return "%s%%" % Words.number(share, 1 - floori(log(share) / log(10.0)))
