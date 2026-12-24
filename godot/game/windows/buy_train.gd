## The screen a train is bought on: at its left the engines on sale by what they are for, the newest or
## every one of the game, and at its right the one picked, in its display case with its figures and story,
## over the Buy button, which stays in sight.
extends "kit/window.gd"

const Engines := preload("engines.gd")
const SchedulesPage := preload("schedules_page.gd")

const LIST := 330.0
const COLUMNS := 3

var schedule := ""
var engine := ""
var tab := 0
## How far down the list of engines is shown.
var seen_from := 0
var _runs := ""
var _lines: ScrollContainer
var _placed := false


func _init() -> void:
	stands = Stands.DIALOG
	loose = true
	wanted = Vector2(1010, 700)
	scrolls = false
	keeps = ["engine", "tab", "seen_from"]


## Opens in the middle each time, as big as it was left.
func _ready() -> void:
	_moved = Vector2.ZERO
	_was_moved = false
	super()


## The list is shown from where it was left as soon as it is laid out.
func _process(delta: float) -> void:
	super(delta)
	if _placed:
		seen_from = _lines.scroll_vertical
	elif _lines.size.y > 0.0:
		_placed = true
		_lines.scroll_vertical = seen_from


func head() -> Dictionary:
	for each in Answers.ask("schedules"):
		if each.id == schedule:
			_runs = each.title
	return {"title": "Buy a train", "icon": Icons.SHOPPING_CART, "subtitle": "For the schedule %s" % _runs}


func build(ui: Rows) -> void:
	var told: Dictionary = Answers.ask("engines")
	var cash: float = Answers.ask("bar").cash
	var every: Array = Engines.told().every
	var shown: Array = told.newest if tab == 0 else every
	var names: Array = []
	for group in shown:
		names.append_array(group.engines)
	if engine not in names:
		engine = names[0] if not names.is_empty() else ""
	var halves := ui.row({"gap": 14, "down": true, "fill": true})
	var list := halves.column({"fill": false, "width": LIST, "down": true})
	var tabs := list.row({"gap": 4})
	for number in 2:
		var count := 0
		for group in [told.newest, every][number]:
			count += group.engines.size()
		tabs.button("%s (%d)" % [["Newest", "All"][number], count], func() -> void: tab = number, {"look": "Tab", "on": tab == number,
			"tip": ["The two newest engines on sale of each line, on plain track and on wires", "Every engine of the game: older ones stay on sale, and those not on sale yet say the supply tile level that opens them"][number]})
	tabs.push()
	tabs.help(SchedulesPage.tell_guide.bind(Engines.told().guide), {"stand": "middle"})
	var lines := list.scroll()
	_lines = lines.box.get_parent().get_parent()
	lines.box.add_theme_constant_override("separation", 2)
	if names.is_empty():
		lines.text("No engine is on sale yet.", "muted")
	for group in shown:
		lines.section(group.kind)
		for name_ in group.engines:
			var known: Dictionary = Engines.of(name_)
			lines.entry(engine == name_, func() -> void: engine = name_, {"tip": known.summary, "name": "engine:" + name_}).draw(Entry, {"engine": name_, "on_sale": name_ in told.on_sale, "affordable": cash >= known.price})
	halves.draw(Bits.Upright, {})
	if engine != "":
		_engine(halves.column({"down": true}), engine in told.on_sale, cash)


func _engine(ui: Rows, on_sale: bool, cash: float) -> void:
	var known: Dictionary = Engines.of(engine)
	var affordable: bool = cash >= known.price
	var page := ui.scroll()
	page.draw(Bits.Showcase, {"picture": Engines.picture(engine), "height": 176.0, "grown": 0.85})
	if known.looks.size() > 1:
		var looks := page.row({"gap": 8})
		for number in known.looks.size():
			var look := looks.column({"gap": 1, "fill": false, "tip": "Each train comes in one of these looks, picked by its name, and keeps it"})
			look.draw(Engines.Picture, {"engine": engine, "look": number, "box": Vector2(84, 40)})
			look.text(Words.percent(known.looks[number].share), "muted small", {"text": "middle"})
	var title := page.row({"gap": 12})
	var name_ := title.text(known.title.to_upper(), "", {"size": 19, "stand": "middle"})
	name_.add_theme_font_override("font", Look.spaced(2, true))
	title.text(Words.dollars(known.price), "bold", {"size": 18, "stand": "middle", "colour": Palette.BRONZE_DARK if affordable else Palette.CHERRY, "tip": "Its price" if affordable else "Its price: more than the cash you have"})
	title.chip(Words.capital(known.kind), {"tip": "The line it belongs to"})
	_figures(page, known.figures.filter(func(each: Dictionary) -> bool: return not each.origin))
	page.section("Where it comes from")
	page.text(known.story, "", {"wrap": true})
	_figures(page, known.figures.filter(func(each: Dictionary) -> bool: return each.origin))
	ui.line()
	var stands_: String = Answers.ask("would_stand", {"schedule": schedule, "engine": engine}) if on_sale and schedule != "" else ""
	if stands_ != "":
		ui.text("%s  Would stand: %s" % [Icons.EXCLAMATION_TRIANGLE, stands_], "loss", {"wrap": true})
	ui.button("%s  Buy for %s" % [Icons.SHOPPING_CART, Words.dollars(known.price)] if on_sale else "%s  On sale from %s" % [Icons.LOCK, known.opened_by], _buy,
		{"look": "Main", "fill": true, "name": "buy_engine", "off": not on_sale or not affordable, "tip": "Not on sale: this engine is only here to compare" if not on_sale else "It runs %s" % _runs if affordable else "Not enough money"})


func _figures(ui: Rows, figures: Array) -> void:
	var cards := ui.grid(COLUMNS, {"fill": true})
	for each in figures:
		cards.stat(each.icon, each.label, each.value, {"what": each.what} if each.what != "" else {})


func _buy() -> void:
	var done: Dictionary = stage.act("buy_train", {"engine": engine, "schedule": schedule})
	if not done.ok:
		return
	var trains: Control = stage.window("trains")
	if trains != null and done.has("train"):
		trains.bought(done.train)
	close()


## An engine in the list: its picture, its name and price over its speed, the cars it pulls and how far it
## runs; one not on sale says instead what puts it on sale: {engine, on_sale, affordable}
class Entry extends "kit/bit.gd":
	const BOX := Vector2(76, 38)

	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func room() -> Vector2:
		return Vector2(100, 42)

	func _draw() -> void:
		var known: Dictionary = Engines.of(data.engine)
		var middle := size.y / 2.0
		Engines.draw(self, data.engine, 0, Rect2(Vector2(0, middle - BOX.y / 2.0), BOX))
		var price := Words.dollars(known.price)
		var chip := wide(price, Look.SMALL) + 14.0
		box(Rect2(size.x - chip, middle - 19.0, chip, 19), Palette.BEIGE, 9.5)
		write(Vector2(size.x - chip + 7.0, middle - 9.5), price, Palette.BRONZE_DARK if data.affordable and data.on_sale else Palette.MUTED, Look.SMALL)
		var left := BOX.x + 9.0
		write(Vector2(left, middle - 9.5), cut(known.title, size.x - chip - left - 5.0), Palette.INK if data.on_sale else Palette.MUTED)
		var stats := "%s km/h%s%s%s%s" % [Words.number(known.kmh), Words.DOT, known.pulls, Words.DOT, "%s cells" % Words.number(known.tank) if known.tank > 0.0 else "no fuel stops"]
		if not data.on_sale:
			stats = "%s  %s" % [Icons.LOCK, known.opened_by]
		write(Vector2(left, middle + 9.5), cut(stats, size.x - left, Look.SMALL), Palette.MUTED, Look.SMALL)
