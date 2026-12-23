## Fills a box with the kit's pieces, one after another, again and again: each pass asks for the same
## pieces in the same order, and what is already there is kept and only shown its new words, so that a
## window can be filled anew many times a second while the mouse rests on it, scrolls it or types in it.
##
##     var ui := Rows.of(box)
##     ui.section("Town")
##     var row := ui.row()
##     row.text("Its own town", "muted")
##     row.button("Show", _show)
##     ui.done()
##
## `o` says what is out of the ordinary with a piece: fill (takes the room left), down (takes the height
## left), width, height, align ("middle" or "right"), tip (words, or a function filling its box, shown
## while the mouse rests on it), off (greyed out).
extends RefCounted

const Palette := preload("palette.gd")
const Look := preload("look.gd")
const Icons := preload("icons.gd")
const Words := preload("words.gd")
const Bits := preload("bits.gd")
const Bit := preload("bit.gd")
const Board := preload("board.gd")
const Clickable := preload("clickable.gd")
const Sound := preload("sound.gd")
const Spotlight := preload("spotlight.gd")

## What holds the windows (../stage.gd): it opens lists under fields and fills the windows anew once
## the player did something.
static var stage: Node

const Me := preload("rows.gd")

## How wide words that wrap are at least taken to be before they are laid out.
const FIRST_WIDE := 200.0
## The room a scroll bar and the gap before it take.
const BAR := 18.0

var box: Container
var at := 0
var _subs: Array = []


static func of(container: Container) -> Me:
	var ui: Me
	if container.has_meta("rows"):
		ui = container.get_meta("rows")
	else:
		ui = new()
		ui.box = container
		container.set_meta("rows", ui)
	ui.at = 0
	ui._subs = []
	return ui


## Ends a pass: what it didn't ask for goes.
func done() -> void:
	while box.get_child_count() > at:
		var old := box.get_child(box.get_child_count() - 1)
		box.remove_child(old)
		old.queue_free()
	for sub in _subs:
		sub.done()


## The next piece, kept if it is of the `kind` that stands there, else made.
func next(kind: String, make: Callable, o := {}) -> Control:
	var piece: Control = null
	if at < box.get_child_count():
		piece = box.get_child(at)
		if piece.get_meta("kind") != kind:
			var later := _found(kind)
			while later > at:
				var old := box.get_child(at)
				box.remove_child(old)
				old.queue_free()
				later -= 1
			piece = box.get_child(at) if later == at else null
	if piece == null:
		piece = make.call()
		piece.set_meta("kind", kind)
		piece.set_meta("flags", [piece.size_flags_horizontal, piece.size_flags_vertical, piece.custom_minimum_size])
		box.add_child(piece)
		box.move_child(piece, at)
	at += 1
	_dress(piece, o)
	return piece


## Where the next piece of a kind stands past this one, looking a few further, or -1.
func _found(kind: String) -> int:
	for further in range(at, mini(at + 6, box.get_child_count())):
		if box.get_child(further).get_meta("kind") == kind:
			return further
	return -1


static func _dress(piece: Control, o: Dictionary) -> void:
	if o.has("tip"):
		piece.set_meta("tip", o.tip)
		if piece.mouse_filter == Control.MOUSE_FILTER_IGNORE:
			piece.mouse_filter = Control.MOUSE_FILTER_PASS
	elif piece.has_meta("tip"):
		piece.remove_meta("tip")
	var plain: Array = piece.get_meta("flags")
	var across: int = Control.SIZE_EXPAND_FILL if o.get("fill", false) else plain[0]
	match o.get("align", ""):
		"middle": across = (across & Control.SIZE_EXPAND) | Control.SIZE_SHRINK_CENTER
		"right": across = (across & Control.SIZE_EXPAND) | Control.SIZE_SHRINK_END
	var down: int = Control.SIZE_EXPAND_FILL if o.get("down", false) else plain[1]
	match o.get("stand", ""):
		"top": down = Control.SIZE_SHRINK_BEGIN
		"middle": down = Control.SIZE_SHRINK_CENTER
		"foot": down = Control.SIZE_SHRINK_END
		"fill": down = Control.SIZE_FILL
	if piece.size_flags_horizontal != across:
		piece.size_flags_horizontal = across
	if piece.size_flags_vertical != down:
		piece.size_flags_vertical = down
	var least := Vector2(o.get("width", plain[2].x), o.get("height", plain[2].y))
	if piece.custom_minimum_size != least:
		piece.custom_minimum_size = least
	var weight: float = o.get("weight", 1.0)
	if piece.size_flags_stretch_ratio != weight:
		piece.size_flags_stretch_ratio = weight
	if o.get("name", "") != "":
		piece.set_meta("spot", o.name)
		Spotlight.stand(o.name, piece)


func _sub(container: Container) -> Me:
	var ui := of(container)
	_subs.append(ui)
	return ui


## A line of words. `style` is any of: an ink (muted, bronze, loss, gain, bone, dim), bold, small, tiny,
## big. o: wrap (runs on to more lines), cut (cut short with dots where there is no room), colour, size.
func text(words: String, style := "", o := {}) -> Label:
	var kind := "text " + style + (" wrap" if o.get("wrap", false) else " cut" if o.get("cut", false) else "")
	var label: Label = next(kind, _make_text.bind(style, o), o)
	if label.text != words:
		label.text = words
	if o.get("wrap", false) and label.size.x <= 1.0:
		# made anew it would be a letter wide for a frame, and as tall as that makes it
		label.size.x = maxf(box.size.x, FIRST_WIDE)
		label.get_line_count()
	_colour(label, style, o)
	var side := HORIZONTAL_ALIGNMENT_RIGHT if o.get("text", "") == "right" else HORIZONTAL_ALIGNMENT_CENTER if o.get("text", "") == "middle" else HORIZONTAL_ALIGNMENT_LEFT
	if label.horizontal_alignment != side:
		label.horizontal_alignment = side
	return label


## Gives words the colour and the size asked for, or those of their style back.
static func _colour(label: Label, style: String, o: Dictionary) -> void:
	if o.has("colour"):
		label.add_theme_color_override("font_color", o.colour)
		label.set_meta("coloured", true)
	elif label.has_meta("coloured"):
		label.remove_meta("coloured")
		label.remove_theme_color_override("font_color")
		_style(label, style)
	if o.has("size"):
		label.add_theme_font_size_override("font_size", o.size)
		label.set_meta("sized", true)
	elif label.has_meta("sized"):
		label.remove_meta("sized")
		label.remove_theme_font_size_override("font_size")
		_style(label, style)


static func _style(label: Label, style: String) -> void:
	for word in style.split(" ", false):
		match word:
			"bold": label.add_theme_font_override("font", Look.bold())
			"small": label.add_theme_font_size_override("font_size", Look.SMALL)
			"tiny": label.add_theme_font_size_override("font_size", Look.TINY)
			"big": label.add_theme_font_size_override("font_size", Look.HEAD)
			"dim": label.add_theme_color_override("font_color", Palette.BONE_DIM)
			_: label.add_theme_color_override("font_color", Palette.INKS[word])


static func _make_text(style: String, o: Dictionary) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_PASS
	_style(label, style)
	if o.get("wrap", false):
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	elif o.get("cut", false):
		label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		label.clip_text = true
	return label


func section(words: String, help := "", o := {}) -> Control:
	if help != "":
		o = o.merged({"tip": help})
	return draw(Bits.Section, [words, help != ""], o)


func line() -> Control:
	return draw(Bits.Line, true)


func space(room := 6.0) -> Control:
	return next("space", func() -> Control:
		var gap := Control.new()
		gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return gap, {"height": 0.0 if box is HBoxContainer else room, "width": 0.0 if box is VBoxContainer else room})


## Pushes what follows in a row to its end.
func push() -> Control:
	return next("push", func() -> Control:
		var gap := Control.new()
		gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return gap, {"fill": true})


## A hand-drawn thing (bits.gd) shown what `data` says.
func draw(what: GDScript, data: Variant, o := {}) -> Control:
	var piece: Control = next("draw %s" % what.get_instance_id(), func() -> Control:
		var made: Control = what.new()
		made.mouse_filter = Control.MOUSE_FILTER_PASS
		return made, o)
	piece.show_data(data)
	return piece


func good(name_: String, size := 20.0, o := {}) -> Control:
	return draw(Bits.GoodIcon, {"good": name_, "size": size, "column": o.get("column", false), "faded": o.get("faded", 1.0)}, o)


func wagon(o := {}) -> Control:
	return draw(Bits.Wagon, {}, o)


func pad(icon: Variant, size := 30.0, o := {}) -> Control:
	return draw(Bits.Pad, {"icon": icon, "size": size}, o)


func dot(colour: Color, size := 14.0, o := {}) -> Control:
	return draw(Bits.Dot, {"colour": colour, "size": size}, o)


func stat(icon: String, label: String, value: String, o := {}) -> Control:
	var told := {"tip": "%s: %s%s%s" % [label, value, " cars" if o.get("wagons", false) else "", ("\n" + o.what) if o.has("what") else ""]}
	return draw(Bits.Stat, {"icon": icon, "label": label, "value": value, "wagons": o.get("wagons", false), "colour": o.get("colour", Palette.INK)}, told.merged(o, true))


## A bar filled for a share, with words on it.
func meter(share: float, fill: Color, words := "", o := {}) -> Control:
	return draw(Bits.Meter, {"share": share, "fill": fill, "text": words, "end": o.get("end", ""), "past": o.get("past"), "height": o.get("tall", 20.0)}, o)


## A bar filled for so much of the most there could be, both written on it.
func bar(now: float, most: float, fill: Color, o := {}) -> Control:
	return meter(now / most if most > 0.0 else 0.0, fill, _amount(now), {"end": _amount(most)}.merged(o))


static func _amount(amount: float) -> String:
	return Words.number(amount, 1).trim_suffix(".0") if amount > 0.0 and amount < 1.0 else Words.number(amount)


## A bronze (?) telling more on hover.
func help(tip: Variant, o := {}) -> Label:
	return text(Icons.QUESTION_CIRCLE, "", o.merged({"tip": tip, "colour": Palette.BRONZE}))


func chip(words: String, o := {}) -> Label:
	var label: Label = next("chip", func() -> Label:
		var made := _make_text("small", {})
		made.add_theme_stylebox_override("normal", Look.flat(Palette.BEIGE, 11.0, Palette.CLEAR, 0, Vector2(9, 2)))
		made.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		return made, o)
	if label.text != words:
		label.text = words
	return label


## A button. o: look (Main, Danger, Wood, Pill, Row, Tab, Key), on (shown pressed), left (its words stand
## at its left), icon (a picture before its words), name (the tutorial's for it), lock (a step of the
## tutorial may lock it, though not while it is on).
func button(words: String, action: Callable, o := {}) -> Button:
	var look: String = o.get("look", "")
	if o.get("lock", false) and not o.get("on", false) and Spotlight.locked(o.name):
		o = o.merged({"off": true, "tip": Spotlight.LOCKED}, true)
	var made: Button = next("button " + look, func() -> Button:
		var fresh := Button.new()
		if look != "":
			fresh.theme_type_variation = look
		fresh.focus_mode = Control.FOCUS_NONE
		fresh.pressed.connect(_pressed.bind(fresh))
		return fresh, o)
	made.set_meta("action", action)
	if made.text != words:
		made.text = words
	var off: bool = o.get("off", false)
	if made.disabled != off:
		made.disabled = off
		made.modulate.a = 0.55 if off else 1.0
	made.mouse_default_cursor_shape = Control.CURSOR_ARROW if off else Control.CURSOR_POINTING_HAND
	var toggles := o.has("on")
	if made.toggle_mode != toggles:
		made.toggle_mode = toggles
	if toggles and made.button_pressed != o.on:
		made.set_pressed_no_signal(o.on)
	var side := HORIZONTAL_ALIGNMENT_LEFT if o.get("left", false) else HORIZONTAL_ALIGNMENT_CENTER
	if made.alignment != side:
		made.alignment = side
	if o.has("icon") and made.icon != o.icon:
		made.icon = o.icon
		made.expand_icon = true
	return made


static func _pressed(from: Button) -> void:
	Sound.play("press")
	var action: Callable = from.get_meta("action")
	if action.is_valid():
		action.call()
	acted()


## Has every open window filled anew: the player did something.
static func acted() -> void:
	if is_instance_valid(stage):
		stage.refresh_soon()


func knob(icon: String, action: Callable, o := {}) -> Button:
	var size: float = o.get("size", Look.ROUND)
	return button(icon, action, {"look": "Round", "width": size, "height": size, "stand": "middle"}.merged(o, true))


## A pill turning something on and off.
func toggle(words: String, on: bool, action: Callable, o := {}) -> Button:
	return button("%s  %s" % [Icons.CHECK, words] if on else words, action, o.merged({"look": "Pill", "on": on}, true))


## A row across naming what it opens, with `trailing` greyish at its right before an arrow, beige while
## what it opens is open.
func opener(words: String, action: Callable, o := {}) -> Button:
	var made := button(words, action, o.merged({"look": "Row", "on": o.get("open", false), "left": true, "fill": true}, true))
	var tail: Label
	if made.get_child_count() == 0:
		tail = _make_text("muted", {})
		tail.mouse_filter = Control.MOUSE_FILTER_IGNORE
		tail.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		tail.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		tail.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		tail.offset_right = -10.0
		made.add_child(tail)
	tail = made.get_child(0)
	var arrow := Icons.CHEVRON_DOWN if o.get("down_arrow", false) and o.get("open", false) else Icons.CHEVRON_RIGHT
	tail.text = "%s   %s" % [o.get("trailing", ""), arrow]
	return made


## A square to tick with its words after it.
func check(words: String, on: bool, action: Callable, o := {}) -> Control:
	var hit: Clickable = _clickable("check", action, o)
	hit.plain = Look.flat(Palette.CLEAR, 5.0, Palette.CLEAR, 0, Vector2(2, 2))
	hit.under = hit.plain
	hit._paint()
	var inside: Me = _sub(_inside(hit, "row"))
	inside.draw(Tick, on)
	if words != "":
		inside.text(words, "", {"wrap": o.get("wrap", false)})
	return hit


class Tick extends "bit.gd":
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(20, 20)

	func _draw() -> void:
		draw_style_box(Look.plate(Color("E3D6C3"), Color("F0E7DA"), Color("A98057"), Color("C9A277"), 5.0, 1.4, 0.0, Vector2.ZERO, true), Rect2(Vector2.ZERO, size))
		if data:
			write_middle(size / 2.0, Icons.CHECK, Palette.INK, 14)


## One of several, a ring filled while it is the one chosen.
func radio(words: String, on: bool, action: Callable, o := {}) -> Control:
	var hit: Clickable = _clickable("radio", action, o)
	hit.plain = Look.flat(Palette.CLEAR, 5.0, Palette.CLEAR, 0, Vector2(2, 2))
	hit.under = hit.plain
	hit._paint()
	var inside: Me = _sub(_inside(hit, "row"))
	inside.draw(Ring, on)
	inside.text(words)
	return hit


class Ring extends "bit.gd":
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(20, 20)

	func _draw() -> void:
		disc(size / 2.0, 9.0, Color("A98057"))
		disc(size / 2.0, 7.6, Color("EFE6DA"))
		if data:
			disc(size / 2.0, 5.0, Palette.BRONZE_DARK)


## A slider between two numbers; `changed` is called with the number it is moved to. o: step.
func slider(value: float, low: float, high: float, changed: Callable, o := {}) -> HSlider:
	var made: HSlider = next("slider", func() -> HSlider:
		var fresh := HSlider.new()
		fresh.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		fresh.focus_mode = Control.FOCUS_NONE
		fresh.value_changed.connect(func(to: float) -> void:
			var action: Callable = fresh.get_meta("action")
			action.call(to)
			acted())
		return fresh, {"fill": true, "height": 22.0}.merged(o, true))
	made.set_meta("action", changed)
	made.set_block_signals(true)
	made.min_value = low
	made.max_value = high
	made.step = o.get("step", 1.0)
	made.set_block_signals(false)
	made.editable = not o.get("off", false)
	if not made.has_focus() and made.value != value:
		made.set_value_no_signal(value)
	return made


## A field to type in; `typed` is called with every change and `entered` with Enter. A value that changed
## otherwise than by typing shows even while the player is in it. o: hint.
func field(value: String, typed: Callable, o := {}) -> LineEdit:
	var made: LineEdit = next("field", func() -> LineEdit:
		var fresh := LineEdit.new()
		fresh.context_menu_enabled = false
		fresh.text_changed.connect(func(to: String) -> void:
			fresh.set_meta("typing", true)
			var action: Callable = fresh.get_meta("typed")
			action.call(to)
			acted())
		fresh.text_submitted.connect(func(to: String) -> void:
			var action: Callable = fresh.get_meta("entered", Callable())
			if action.is_valid():
				action.call(to)
			fresh.release_focus()
			acted())
		return fresh, {"fill": true}.merged(o, true))
	made.set_meta("typed", typed)
	made.set_meta("entered", o.get("entered", Callable()))
	made.placeholder_text = o.get("hint", "")
	var given: bool = value != made.get_meta("value", value) and not made.get_meta("typing", false)
	made.set_meta("value", value)
	made.set_meta("typing", false)
	if made.text != value and (given or not made.has_focus()):
		made.text = value
		made.caret_column = value.length()
	return made


## A field opening a list to pick from. `list` holds its entries: words, or {text, value, head, good, muted};
## `picked` is called with the value of the one picked.
func pick(shown: String, list: Variant, now: Variant, picked: Callable, o := {}) -> Button:
	var made: Button = button(shown, Callable(), {"look": "Pick", "left": true}.merged(o, true))
	made.clip_text = true
	made.set_meta("action", func() -> void: stage.open_list(made, list.call() if list is Callable else list, now, picked))
	if made.get_child_count() == 0:
		var arrow := _make_text("bronze", {})
		arrow.text = Icons.CARET_DOWN
		arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		arrow.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		arrow.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		arrow.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		arrow.offset_right = -10.0
		made.add_child(arrow)
	return made


## A button opening a small card under itself, filled by `fill` (popup.gd). o: typing (the cursor goes into
## its first field).
func popup(words: String, fill: Callable, o := {}) -> Button:
	var made := button(words, Callable(), o)
	made.set_meta("action", func() -> void: stage.open_popup(made, fill, o.get("typing", false)))
	return made


## A button opening a list under itself, whose entries are as in `pick`.
func menu(words: String, list: Callable, picked: Callable, o := {}) -> Button:
	var made := button(words, Callable(), o)
	made.set_meta("action", func() -> void: stage.open_list(made, list.call(), o.get("now", NAN), picked))
	return made


## Tabs on a line; `picked` is called with the number of the one pressed.
func tabs(names: Array, now: int, picked: Callable) -> void:
	var line_ := row({"gap": 4})
	for number in names.size():
		line_.button(names[number], picked.bind(number), {"look": "Tab", "on": number == now, "name": "tab:" + names[number]})
	line_.push()


## Boxes for more pieces, each giving what fills it. o: gap.
func row(o := {}) -> Me:
	return _held("row", HBoxContainer, o, ["separation"])


func column(o := {}) -> Me:
	return _held("column", VBoxContainer, {"fill": true}.merged(o, true), ["separation"])


## Runs on to the next line where there is no room.
func flow(o := {}) -> Me:
	return _held("flow", HFlowContainer, {"fill": true}.merged(o, true), ["h_separation", "v_separation"])


func grid(columns: int, o := {}) -> Me:
	var ui := _held("grid", GridContainer, o, ["h_separation", "v_separation"])
	if ui.box.columns != columns:
		ui.box.columns = columns
	return ui


func _held(kind: String, type: Variant, o: Dictionary, gaps: Array) -> Me:
	var made: Container = next("%s %s" % [kind, o.get("gap", "")], func() -> Container:
		var fresh: Container = type.new()
		fresh.mouse_filter = Control.MOUSE_FILTER_PASS
		if o.has("gap"):
			for gap in gaps:
				fresh.add_theme_constant_override(gap, o.gap)
		return fresh, o)
	return _sub(made)


## A light card with a hairline round it. o: colour, rim, room (round what it holds), action (all of it
## can be clicked), on (it is the one chosen).
func card(o := {}) -> Me:
	var room: Vector2 = o.get("room", Vector2(12, 9))
	var made: PanelContainer = next("card %s" % room, func() -> PanelContainer:
		var fresh := PanelContainer.new()
		fresh.mouse_filter = Control.MOUSE_FILTER_PASS
		return fresh, o)
	var look := [o.get("colour", Palette.FACE), o.get("rim", Palette.HAIRLINE), o.get("rim_width", 1)]
	if made.get_meta("look", []) != look:
		made.set_meta("look", look)
		made.add_theme_stylebox_override("panel", Look.flat(look[0], 8.0, look[1], look[2], room))
	return _sub(_inside(made, "column"))


## A row that can be clicked all over, `on` while it is the one chosen. o: twice (called on a double click).
func entry(on: bool, action: Callable, o := {}) -> Me:
	var hit: Clickable = _clickable("entry", action, {"fill": true}.merged(o, true))
	hit.chosen = on
	hit.twice = o.get("twice", Callable())
	return _sub(_inside(hit, "row"))


## Whether the next line of a long list that scrolls, every line as tall as the first, is far out of view.
## It is left as it was then, and filled once the list is scrolled near it.
func out_of_view() -> bool:
	if at == 0:
		return false
	var view: ScrollContainer = box.get_parent().get_parent()
	if not view.has_meta("long"):
		view.set_meta("long", true)
		view.get_v_scroll_bar().value_changed.connect(func(_to: float) -> void: stage.refresh_soon(false))
	var first: float = box.get_child(0).size.y
	var seen: float = view.size.y if view.size.y > 0.0 else view.get_viewport_rect().size.y
	var top := at * (maxf(first, 1.0) + box.get_theme_constant("separation")) - view.scroll_vertical
	if top > -seen and top < 2.0 * seen:
		return false
	if at < box.get_child_count():
		at += 1
	else:
		_clickable("entry", Callable(), {"fill": true, "height": first})
	return true


func _clickable(kind: String, action: Callable, o: Dictionary) -> Control:
	var hit: Clickable = next(kind, func() -> Control: return Clickable.new(), o)
	hit.action = (func() -> void:
		action.call()
		acted()) if action.is_valid() and not o.get("off", false) else Callable()
	hit.modulate.a = 0.5 if o.get("off", false) else 1.0
	return hit


static func _inside(holder: Container, kind: String) -> Container:
	if holder.get_child_count() > 0:
		return holder.get_child(0)
	var made: Container = HBoxContainer.new() if kind == "row" else VBoxContainer.new()
	made.mouse_filter = Control.MOUSE_FILTER_PASS
	holder.add_child(made)
	return made


## A part of the page scrolling on its own, taking the room left. o: reserve (the bar's room is kept even
## while there is none, so what lies in it lines up with what stands over it; Rows.BAR is how much)
func scroll(o := {}) -> Me:
	var made: ScrollContainer = next("scroll", func() -> ScrollContainer:
		var fresh := ScrollContainer.new()
		fresh.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		fresh.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		fresh.size_flags_vertical = Control.SIZE_EXPAND_FILL
		var room := MarginContainer.new()
		room.add_theme_constant_override("margin_right", 10)
		room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		room.size_flags_vertical = Control.SIZE_EXPAND_FILL
		room.mouse_filter = Control.MOUSE_FILTER_PASS
		var inside := VBoxContainer.new()
		inside.mouse_filter = Control.MOUSE_FILTER_PASS
		room.add_child(inside)
		fresh.add_child(room)
		return fresh, o)
	made.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_RESERVE if o.get("reserve", false) else ScrollContainer.SCROLL_MODE_AUTO
	return _sub(made.get_child(0).get_child(0))
