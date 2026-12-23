## The bar along the top: at its left the date over the era and the keys running the game, in its middle
## the board with the company's money, at its right the buttons opening the boards, the reports, the help
## and the menu. Under the board hang the plates saying that time stands still and what just happened.
extends Control

const Rows := preload("kit/rows.gd")
const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")
const Board := preload("kit/board.gd")
const Bit := preload("kit/bit.gd")
const Spotlight := preload("kit/spotlight.gd")
const Answers := preload("answers.gd")
const Told := preload("data/told.gd")

const TALL := 44.0
const LEFT := 14.0
const RIGHT := 12.0
const DATE_WIDTH := 96.0
const KEY := Vector2(35, 30)
const GAP := 8.0
const FILLED_EVERY := 0.1
const NOTICE_SECONDS := 4.0
const NOTICE_WIDE := 420.0
const END_YEAR := 2050

const BUTTONS := [
	["boards", Icons.BALANCE_SCALE, "Supply & demand", "Supply and demand (Y)"],
	["reports", Icons.CHART_BAR, "Reports", "Reports (G)"],
	["help", Icons.QUESTION_CIRCLE, "Help", "Buildings, goods and engines (H)"],
	["menu", Icons.BARS, "Menu", "Save and load, sound, main menu (Esc)"],
]
## How much of its words the bar has room for, from the widest screen to the narrowest: the names of the
## buttons, the menu's too, the year the goal is set for, and whether the board hangs through the bar or
## under it.
const FITS := [
	[true, true, true, true],
	[false, true, true, true],
	[false, false, true, true],
	[false, false, false, true],
	[false, true, true, false],
	[false, false, true, false],
]

var stage: Node
var told: Dictionary = {}
var _since := 0.0
var _date: Control
var _keys: HBoxContainer
var _buttons: HBoxContainer
var _money: PanelContainer
var _halves: Control
var _paused: PanelContainer
var _notice: PanelContainer
var _notice_left := 0.0
var _cash := NAN


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	var band := Board.wood(0.0, 0.0, 0.5)
	band.set_anchors_preset(PRESET_TOP_WIDE)
	band.offset_left = -6
	band.offset_right = 6
	band.offset_top = -6
	band.offset_bottom = TALL
	band.mouse_filter = MOUSE_FILTER_STOP
	add_child(band)
	_date = DateBit.new()
	_date.position = Vector2(LEFT, 0)
	_date.size = Vector2(DATE_WIDTH, TALL)
	_date.mouse_filter = MOUSE_FILTER_PASS
	_date.set_meta("tip", _era_tip)
	_date.set_meta("tip_below", 5.0)
	add_child(_date)
	var plate := PanelContainer.new()
	plate.add_theme_stylebox_override("panel", Look.plate(Color("26282B"), Color("33363B"), Color("5C432B"), Color("8F6C48"), 8.0, 1.2, 0.3, Vector2.ZERO, true))
	plate.position = Vector2(LEFT + DATE_WIDTH + 14.0, (TALL - KEY.y) / 2.0)
	add_child(plate)
	_keys = HBoxContainer.new()
	_keys.add_theme_constant_override("separation", 0)
	plate.add_child(_keys)
	_buttons = HBoxContainer.new()
	_buttons.add_theme_constant_override("separation", 6)
	add_child(_buttons)
	_money = Board.wood(12.0, 0.0, 0.6)
	_money.mouse_filter = MOUSE_FILTER_STOP
	_money.margins(8, 9.5, 8, 8.5)
	_money.corners(0, 0, 12, 12)
	add_child(_money)
	var page := Board.page(9.0, 0.0)
	_money.add_child(page)
	_halves = HBoxContainer.new()
	_halves.add_theme_constant_override("separation", 0)
	page.add_child(_halves)
	for half in [CashBit, WorthBit]:
		var piece: Control = half.new()
		piece.mouse_filter = MOUSE_FILTER_PASS
		_halves.add_child(piece)
	_halves.get_child(0).set_meta("tip", _cash_tip)
	_halves.get_child(1).set_meta("tip", _worth_tip)
	_halves.get_child(1).set_meta("spot", "worth")
	Spotlight.stand("worth", _halves.get_child(1))
	for half in _halves.get_children():
		half.set_meta("tip_below", 13.0)
	_paused = _plate()
	_notice = _plate()
	_notice.get_child(0).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	refresh()


## A plate of walnut hanging under the board, taking no clicks.
func _plate() -> PanelContainer:
	var made := Board.wood(7.0, 0.0, 0.5)
	made.corners(0, 0, 7, 7)
	made.margins(14, 5, 14, 5)
	made.mouse_filter = MOUSE_FILTER_IGNORE
	var label := Label.new()
	label.add_theme_color_override("font_color", Palette.BONE)
	label.mouse_filter = MOUSE_FILTER_IGNORE
	made.add_child(label)
	made.hide()
	stage.plates.add_child(made)
	return made


func _process(delta: float) -> void:
	_since += delta
	if _since >= FILLED_EVERY:
		refresh()
	if _notice_left > 0.0:
		_notice_left -= delta
		_notice.modulate.a = clampf(_notice_left / 0.25, 0.0, 1.0)
		_notice.visible = _notice_left > 0.0
	if not is_nan(_cash) and _cash != told.cash:
		_cash = told.cash if absf(told.cash - _cash) < 1.0 or stage.still else lerpf(_cash, told.cash, minf(1.0, delta * 12.0))
		_show_money(_fit())


func refresh() -> void:
	_since = 0.0
	var answer: Variant = Answers.ask("bar")
	if answer == null:
		return
	told = answer
	if is_nan(_cash):
		_cash = told.cash
	_date.show_data([told.day, told.month_name, told.year, told.era])
	_fill_keys()
	_lay()


func _fill_keys() -> void:
	var ui := Rows.of(_keys)
	var o := {"width": KEY.x, "height": KEY.y}
	ui.button(Icons.PAUSE, pause, {"look": "Key", "on": told.paused, "tip": "Stop time while you build (Space)"}.merged(o))
	for speed in told.speeds:
		var now: bool = speed == told.speed
		ui.button("x%d" % speed, run_at.bind(speed), {
			"look": "KeyWaiting" if now and told.paused else "Key", "on": now and not told.paused, "name": "speed:%d" % speed,
			"tip": "Run %d times as fast (- and = change speed)" % speed}.merged(o))
	ui.done()


func pause() -> void:
	Answers.act("pause", {"paused": not told.paused})
	refresh()


func run_at(speed: float) -> void:
	Answers.act("speed", {"speed": speed})
	Answers.act("pause", {"paused": false})
	refresh()


## Goes to the next or the last speed of the row.
func faster(by: int) -> void:
	var speeds: Array = told.speeds
	set_speed(speeds[clampi(speeds.find(told.speed) + by, 0, speeds.size() - 1)])


## Changes how fast time runs, or will once it runs again.
func set_speed(speed: float) -> void:
	Answers.act("speed", {"speed": speed})
	refresh()


func _wide(fit: Array) -> float:
	var whole := 0.0
	for number in BUTTONS.size():
		var named: bool = fit[1] if number == 3 else fit[0]
		whole += (Bit.wide(_label(BUTTONS[number])) + 24.0 if named else 34.0) + (6.0 if number else 0.0)
	return whole


static func _label(button: Array) -> String:
	return "%s  %s" % [button[1], button[2]]


func _keys_right() -> float:
	return LEFT + DATE_WIDTH + 14.0 + KEY.x * (told.speeds.size() + 1)


func _fit() -> Array:
	for fit in FITS:
		var room: float = size.x - _keys_right() - _wide(fit) - RIGHT - 2.0 * GAP
		if room >= (_money_wide(fit[2]) if fit[3] else 0.0):
			return fit
	return FITS[-1]


func _money_wide(year: bool) -> float:
	return CashBit.wanted(_cash_told()) + WorthBit.wanted(_worth_told(year)) + 16.0


func _lay() -> void:
	var fit := _fit()
	var ui := Rows.of(_buttons)
	for number in BUTTONS.size():
		var button: Array = BUTTONS[number]
		var named: bool = fit[1] if number == 3 else fit[0]
		ui.button(_label(button) if named else button[1], stage.toggle.bind(button[0]), {
			"look": "Wood", "on": stage.is_open(button[0]), "tip": button[3], "name": button[0], "lock": button[0] in ["boards", "reports"], "height": 30.0, "width": 0.0 if named else 34.0})
	ui.done()
	var wide := _buttons.get_combined_minimum_size().x
	_buttons.position = Vector2(size.x - RIGHT - wide, (TALL - 30.0) / 2.0)
	_buttons.size = Vector2(wide, 30)
	_show_money(fit)
	var whole := _money.get_combined_minimum_size()
	var left: float = (size.x - whole.x) / 2.0
	if fit[3]:
		left = maxf(minf(left, _buttons.position.x - GAP - whole.x), _keys_right() + GAP)
	_money.position = Vector2(roundf(left), -4.0 if fit[3] else TALL - 6.0)
	_money.size = Vector2(whole.x, 72)
	_hang()


func _show_money(fit: Array) -> void:
	var debt: bool = told.cash < 0.0
	var page: PanelContainer = _money.get_child(0)
	_halves.get_child(0).show_data(_cash_told())
	_halves.get_child(1).show_data(_worth_told(fit[2]))
	page.paint("left_width", _halves.get_child(0).get_combined_minimum_size().x if debt else 0.0)
	page.paint("left_tint", Palette.CHERRY)


func _cash_told() -> Dictionary:
	var debt: bool = told.cash < 0.0
	var under := ""
	if debt:
		under = "Bankrupt" if told.goal.bankrupt != null else "Bankrupt in %s" % Words.count(told.goal.months_left, "month")
	elif not told.last_month.is_empty():
		var came := _sum(told.last_month)
		under = "%s%s last month" % ["+" if came >= 0.0 else "-", Words.dollars(absf(came))]
	return {"cash": Words.dollars(_cash), "under": under, "debt": debt,
		"colour": Palette.BONE if debt else Palette.money(_sum(told.last_month))}


func _worth_told(year: bool) -> Dictionary:
	var goal: Dictionary = told.goal
	var enough: bool = worth() >= goal.target
	var aim := "goal " + Words.short_dollars(goal.target)
	if goal.met != null:
		aim += " met" if goal.met else " missed"
	elif enough:
		aim += " reached"
	elif year:
		aim += " by %d" % END_YEAR
	return {"worth": Words.short_dollars(worth()), "goal": aim, "enough": enough}


func points_at_worth() -> bool:
	return _halves.get_child(1).get_global_rect().has_point(stage.mouse())


func worth() -> float:
	return _sum(told.worth)


static func _sum(books: Dictionary) -> float:
	var whole := 0.0
	for what in books:
		whole += books[what]
	return whole


## Where the board with the money begins, which what lies along the top of the map keeps clear of.
func board_left() -> float:
	return _money.position.x


## How far down the screen windows open: under the plate saying that time stands still.
func reach() -> float:
	return _money.position.y + _money.size.y + 34.0


func tell(notice: String, failed: bool, plain: bool) -> void:
	var words := notice if plain else "%s  %s" % [Icons.EXCLAMATION_TRIANGLE if failed else Icons.CHECK, notice]
	_notice.get_child(0).text = words
	_notice.get_child(0).custom_minimum_size.x = minf(Bit.wide(words) + 2.0, NOTICE_WIDE)
	_notice.paint("left_tint", Palette.CHERRY)
	_notice.paint("left_width", 9999.0 if failed else 0.0)
	_notice_left = NOTICE_SECONDS
	_notice.modulate.a = 1.0
	_notice.show()
	_hang()


func _hang() -> void:
	var middle := _money.position.x + _money.size.x / 2.0
	var top := _money.position.y + _money.size.y + 1.0
	_paused.visible = told.paused and not Core.ask("game").waiting
	var label: Label = _paused.get_child(0)
	label.text = "%s  PAUSED  -  Space to go on" % Icons.PAUSE
	_paused.size = _paused.get_combined_minimum_size()
	_paused.position = Vector2(roundf(middle - _paused.size.x / 2.0), top)
	if not _notice.visible:
		return
	_notice.size = _notice.get_combined_minimum_size()
	var at := Vector2(middle - _notice.size.x / 2.0, top)
	var left: float = stage.kept_left + 6.0
	var right: float = size.x if stage.notes == null else stage.notes.left()
	if stage.guide != null:
		right = minf(right, stage.guide.begins())
	if _paused.visible:
		at.x = _paused.position.x + _paused.size.x + 6.0
		if at.x + _notice.size.x > right - 6.0:
			at = Vector2(middle - _notice.size.x / 2.0, top + _paused.size.y + 6.0)
	at.x = clampf(at.x, left, maxf(left, right - 6.0 - _notice.size.x))
	_notice.position = at.round()


func _era_tip(ui: Rows) -> void:
	var eras: Array = Told.words().eras
	var era := int(told.era)
	ui.text("Era %d of %d%s" % [era, eras.size(), ", since %d" % told.era_since if told.era_since else ""], "bold")
	var o := {"wrap": true, "width": 380.0}
	ui.text(eras[era - 1].brings, "muted", o)
	ui.text("Stations count their room in the era's cars, so each new era's bigger cars give every station more room.", "muted", o)
	if era < eras.size():
		ui.text("Era %d comes once every supply tile is at level %d; the lowest is at %d." % [era + 1, eras[era].level, told.lowest_supply], "muted", o)


func _cash_tip(ui: Rows) -> void:
	var goal: Dictionary = told.goal
	if told.cash < 0.0 and goal.bankrupt == null:
		ui.text("If %d more %s begin with your cash below nothing, the company goes bankrupt and the game ends." % [
			goal.months_left, Words.plural("month", goal.months_left)], "", {"wrap": true, "width": 340.0})
		ui.line()
	for books in [["This month", told.month], ["Last month", told.last_month]]:
		ui.text("%s: %s" % [books[0], Words.dollars(_sum(books[1]))], "bold")
		var rows := ui.grid(2)
		var names: Array = books[1].keys()
		names.sort_custom(func(a: String, b: String) -> bool: return books[1][a] > books[1][b])
		for what in names:
			var amount: float = books[1][what]
			rows.text(Words.dollars(amount), "gain" if amount >= 0.0 else "loss", {"text": "right", "width": 70.0})
			rows.text(what, "muted")


func _worth_tip(ui: Rows) -> void:
	var goal: Dictionary = told.goal
	ui.text("Company worth: %s" % Words.dollars(worth()), "bold")
	var rows := ui.grid(2)
	for part in told.worth:
		var amount: float = told.worth[part]
		rows.text(Words.capital(part), "muted" if amount >= 0.0 else "loss", {"width": 90.0})
		rows.text(Words.dollars(amount), "", {"text": "right", "fill": true})
	ui.text("Stations, track and trains count for 50% of what they cost today.", "muted")
	ui.line()
	ui.text("%s target for 1 January %d: %s" % [goal.difficulty, END_YEAR, Words.dollars(goal.target)])
	if goal.met != null:
		ui.text("Met" if goal.met else "Missed", "gain" if goal.met else "loss")
	elif goal.reached != null:
		ui.text("First reached in %s" % goal.reached, "gain")


## The date over the era: [day, month, year, era]
class DateBit extends Bit:
	func _draw() -> void:
		write(Vector2(0, 14), "%d %s %d" % [data[0], data[1].left(3), data[2]], Palette.BONE, 16, true)
		write(Vector2(0, 31.5), "Era %d" % data[3], Palette.BONE_DIM, 13)


## The cash, large, over what last month brought in or the months left in debt: {cash, under, debt, colour}
class CashBit extends Bit:
	func room() -> Vector2:
		return Vector2(wanted(data), 54.0)

	static func wanted(told: Dictionary) -> float:
		var most := maxf(wide("$888,888", 25, true), wide(told.cash, 25, true))
		return ceilf(maxf(most, maxf(wide("Bankrupt in 8 months", 13, true), wide(told.under, 13, true)))) + 30.0

	func _draw() -> void:
		var middle := size.x / 2.0
		write_middle(Vector2(middle, 19.5 if data.under != "" else 27.0), data.cash, Palette.BONE if data.debt else Palette.INK, 25, true)
		if data.under != "":
			write_middle(Vector2(middle, 42.5), data.under, data.colour, 13, data.debt)
		if not data.debt:
			draw_line(Vector2(size.x - 0.5, 9), Vector2(size.x - 0.5, size.y - 9), Palette.HAIRLINE, 1.5)


## The company's worth over its goal: {worth, goal, enough}
class WorthBit extends Bit:
	func room() -> Vector2:
		return Vector2(wanted(data), 54.0)

	static func wanted(told: Dictionary) -> float:
		var word := wide("Worth", 14) + 7.0
		return ceilf(maxf(word + maxf(wide("$88.8M", 17, true), wide(told.worth, 17, true)), wide(told.goal, 13))) + 30.0

	func _draw() -> void:
		var word := wide("Worth", 14) + 7.0
		var left := (size.x - word - wide(data.worth, 17, true)) / 2.0
		write(Vector2(left, 22), "Worth", Palette.MUTED, 14)
		write(Vector2(left + word, 21), data.worth, Palette.OLIVE if data.enough else Palette.INK, 17, true)
		write_middle(Vector2(size.x / 2.0, 42.5), data.goal, Palette.MUTED, 13)
