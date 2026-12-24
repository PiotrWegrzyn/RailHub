## The map beside a schedule, like a railway map printed on paper (paper/paper.gd): where the schedule
## runs as a broad line with its stops numbered in the order the trains call at them, the other stations as
## small rings, each with its name where there is room for it, and a small disc where each of its trains is.
## The wheel zooms it round the mouse, dragging moves it, clicking a station adds it to the stops and
## resting on one shows its supply and demand. While the player points at a good, each station it comes to or
## is wanted at has how much a month by its name, and a tag at each side of the map sums up the stations
## off it that way.
##
## data: {id, stops, runs, running, standing, stations, adding, add, good, marks} (tools/godot/asked/trains.py)
## and views, which keeps how the map was left by its id, for the next time it shows
extends Control

const Paper := preload("paper/paper.gd")
const Frame := preload("paper/frame.gd")
const Ways := preload("paper/ways.gd")
const Names := preload("paper/names.gd")
const Bit := preload("kit/bit.gd")
const Bits := preload("kit/bits.gd")
const Rows := preload("kit/rows.gd")
const Look := preload("kit/look.gd")
const Palette := preload("kit/palette.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")
const Goods := preload("kit/goods.gd")
const FlowCard := preload("flow_card.gd")

const MOST_ZOOM := 24.0
const ZOOM_STEP := 1.25
const ZOOM := 28.0
const ZOOM_INSET := 12.0
const ZOOM_GAP := 5.0
const GLIDE := 0.25
const REST := 0.15
const TIP_AFTER := 0.3
const PICK_REACH := 12.0
const DRAG_START := 3.0
## How much room the map leaves round the stops when it frames them, for their names, but no more than
## this share of its own size, and how many cells it shows across at least.
const FRAME_ROOM := Vector2(78.0, 46.0)
const FRAME_SHARE := 0.17
const LEAST_SHOWN := 26.0
const LINE_STEP := 6.0
const STOP_REACH := 11.0
const RING_REACH := 5.5
const STOP_LETTERS := 15
const RING_LETTERS := 13
const NUMBER_LETTERS := 14
const TRAIN_REACH := 9.0
const STANDING_REACH := 7.0
const PILL_TALL := 20.0
const PILL_LETTERS := 14
const PILL_ICON := 17.0
const PILL_ROOM := 64.0
const LEAST := 0.5
const EDGE := 8.0
const TAG_APART := 10.0
const TAG_STEP := 4.0
const TIP_WIDE := 640.0
const HALO := Color(0.975, 0.95, 0.905, 0.92)
const NAME_INK := Color(0.44, 0.37, 0.3)
const PALE := 0.5
const HELP := "The stops are numbered in the order the trains call at them. Point at a good beside the map to see how much of it comes to each station a month, in blue, and how much is still wanted there a month, in brown, both on average over the last three months."

var data: Dictionary = {}
var zoom := 1.0
var focus: Variant = null
var _paper: Paper
var _over: Over
var _buttons: VBoxContainer
var _help: Label
var _frame: Frame
var _ways: Array = []
var _ways_of: Array = []
var _framed: Variant = null
var _framed_stops: Array = []
var _gliding: Array = []
var _glided := 0.0
var _pressed := false
var _dragged := false
var _press_at := Vector2.ZERO
var _rested := REST
var _spots: Dictionary = {}
var _labels: Dictionary = {}
var _laid_for: Variant = null
var _laid_in: Array = []
var _hovered: Variant = null
## Since when, in seconds, the mouse has been on the station it is on.
var _hovered_since := 0.0


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	clip_contents = false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_paper = Paper.new()
	_paper.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_paper.hide()
	add_child(_paper)
	_over = Over.new()
	_over.map = self
	_over.data = true
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.clip_contents = true
	_over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_over)
	_buttons = VBoxContainer.new()
	_buttons.add_theme_constant_override("separation", int(ZOOM_GAP))
	add_child(_buttons)
	var ui := Rows.of(_buttons)
	ui.knob(Icons.PLUS, _zoom_on_stops.bind(2.0), {"tip": "Zoom in, or turn the wheel over the map", "size": ZOOM})
	ui.knob(Icons.MINUS, _zoom_on_stops.bind(-2.0), {"tip": "Zoom out; drag the map to move it", "size": ZOOM})
	ui.done()
	_help = Label.new()
	_help.text = Icons.QUESTION_CIRCLE
	_help.add_theme_color_override("font_color", Palette.BRONZE_DARK)
	_help.mouse_filter = Control.MOUSE_FILTER_STOP
	_help.set_meta("tip", HELP)
	_help.position = Vector2(ZOOM_INSET, ZOOM_INSET - 3.0)
	add_child(_help)
	resized.connect(_lay)
	mouse_exited.connect(func() -> void: _hover(null))
	_lay()


func show_data(given: Dictionary) -> void:
	data = given
	if is_node_ready():
		_lay()


func _map() -> Vector2:
	var told: Dictionary = Core.land()
	return Vector2(told.size[0], told.size[1])


func _process(delta: float) -> void:
	if not _gliding.is_empty():
		_glided = minf(_glided + delta / GLIDE, 1.0)
		var share := 1.0 - pow(1.0 - _glided, 3.0)
		zoom = _gliding[0] * pow(_gliding[2] / _gliding[0], share)
		focus = _gliding[1].lerp(_gliding[3], share)
		if _glided >= 1.0:
			_gliding = []
		_lay()
	elif _rested < REST:
		_rested += delta
		if _rested >= REST:
			_lay()


## Works out everything the map shows and where.
func _lay() -> void:
	_buttons.position = Vector2(size.x - ZOOM_INSET - ZOOM, ZOOM_INSET)
	# taller than the screen it is only while the words over it are not laid out yet
	if data.is_empty() or size.x < 40.0 or size.y < 40.0 or size.y > get_viewport_rect().size.y:
		return
	var of := [data.runs, Ways.version()]
	if of != _ways_of:
		_ways_of = of
		_ways = Ways.with_runs(data.runs)
	_keep_framed()
	_frame = Frame.of(size, _map(), zoom, focus)
	_spots = {}
	for station in data.stations:
		_spots[station.cell] = _frame.to_screen(Vector2(station.at[0], station.at[1]))
	_lay_names()
	_paper.show_view(_frame, _ways)
	_paper.show()
	_over.queue_redraw()


## The stops by their stations, each with its numbers.
func numbers() -> Dictionary:
	var found := {}
	for number in data.stops.size():
		if not found.has(data.stops[number]):
			found[data.stops[number]] = PackedStringArray()
		found[data.stops[number]].append(str(number + 1))
	return found


# --- the view -----------------------------------------------------------------------------------------


func _keep_framed() -> void:
	var views: Dictionary = data.get("views", {})
	if _framed != data.id:
		_framed = data.id
		_gliding = []
		var view: Array = views.get(data.id, _view() + [data.stops])
		zoom = view[0]
		focus = view[1]
		_framed_stops = view[2]
	if _framed_stops != data.stops:
		var frame := Frame.of(size, _map(), zoom, focus)
		for station in data.stations:
			if station.cell in data.stops and not frame.holds(frame.to_screen(Vector2(station.at[0], station.at[1]))):
				_glide_to(_view())
				break
	_framed_stops = data.stops.duplicate()
	views[data.id] = [zoom, focus, _framed_stops] if _gliding.is_empty() else [_gliding[2], _gliding[3], _framed_stops]


## How close the map comes and where it is centred to show all of where the schedule runs, or every
## station while it has no stops.
func _view() -> Array:
	var bounds: Variant = null
	for station in data.stations:
		if data.stops.is_empty() or station.cell in data.stops:
			var at := Vector2(station.at[0], station.at[1])
			bounds = Rect2(at, Vector2.ZERO) if bounds == null else bounds.expand(at)
	if bounds == null:
		return [1.0, null]
	for way in _ways:
		if way.kind == Ways.RUN:
			for point in way.points:
				bounds = bounds.expand(point)
	var room := size - 2.0 * FRAME_ROOM.min(size * FRAME_SHARE)
	var scale_ := minf(minf(room.x / maxf(bounds.size.x, 1e-9), room.y / maxf(bounds.size.y, 1e-9)), size.x / LEAST_SHOWN)
	return [clampf(scale_ / Frame.fit(size, _map()), 1.0, MOST_ZOOM), bounds.get_center()]


func _glide_to(view: Array) -> void:
	var start := Frame.of(size, _map(), zoom, focus)
	_gliding = [zoom, start.centre(), view[0], Frame.of(size, _map(), view[0], view[1]).centre()]
	_glided = 0.0


## Zooms in (steps above 0) or out, keeping the map point under `at` where it is.
func _zoom_at(at: Vector2, steps: float) -> void:
	_gliding = []
	var under := _frame.to_map(at)
	zoom = clampf(zoom * pow(ZOOM_STEP, steps), 1.0, MOST_ZOOM)
	var scale_ := Frame.fit(size, _map()) * zoom
	focus = Frame.of(size, _map(), zoom, under - at / scale_ + size / scale_ / 2.0).centre()


## Zooms as the wheel or two fingers on a trackpad turn it; the names find their places once it rests.
func _turn(at: Vector2, steps: float) -> void:
	_zoom_at(at, steps)
	_rested = 0.0
	accept_event()
	_lay()


func _zoom_on_stops(steps: float) -> void:
	var middle: Variant = null
	for station in data.stations:
		if station.cell in data.stops:
			var at := Vector2(station.at[0], station.at[1])
			middle = Rect2(at, Vector2.ZERO) if middle == null else middle.expand(at)
	var to := clampf(zoom * pow(ZOOM_STEP, steps), 1.0, MOST_ZOOM)
	_glide_to([to, _frame.centre() if middle == null else middle.get_center()])


func _gui_input(event: InputEvent) -> void:
	if _frame == null:
		return
	if event is InputEventMouseButton:
		if event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var factor: float = event.factor if event.factor > 0.0 else 1.0
			_turn(event.position, factor if event.button_index == MOUSE_BUTTON_WHEEL_UP else -factor)
		elif event.button_index == MOUSE_BUTTON_LEFT:
			accept_event()
			if event.pressed:
				_pressed = true
				_dragged = false
				_press_at = event.position
			else:
				_pressed = false
				if _dragged:
					_dragged = false
					_lay()
				elif can_add(_station_at(event.position)):
					data.add.call(_station_at(event.position))
					Rows.acted()
	elif event is InputEventMouseMotion:
		if _pressed and not _dragged and event.position.distance_to(_press_at) > DRAG_START:
			_dragged = true
		if _pressed and _dragged:
			_gliding = []
			focus = Frame.of(size, _map(), zoom, _frame.centre() - event.relative / _frame.scale).centre()
			_lay()
		_hover(_station_at(event.position))
	elif event is InputEventMagnifyGesture:
		_turn(event.position, log(event.factor) / log(ZOOM_STEP))
	elif event is InputEventPanGesture:
		_turn(event.position, -event.delta.y)


func _hover(station: Variant) -> void:
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if can_add(station) else Control.CURSOR_ARROW
	if station == _hovered:
		return
	_hovered = station
	_hovered_since = Time.get_ticks_msec() / 1000.0
	_over.queue_redraw()


func _station_at(at: Vector2) -> Variant:
	var nearest: Variant = null
	var least := PICK_REACH
	for station in _spots:
		var away: float = _spots[station].distance_to(at)
		if away <= least:
			least = away
			nearest = station
	return nearest


## Whether a station can be added as the next stop: any but the one the schedule ends with.
func can_add(station: Variant) -> bool:
	return station != null and data.adding and (data.stops.is_empty() or data.stops[-1] != station)


## A station's name, supply and demand, on the cards its own window shows them on, once the mouse has
## rested on it. The map may have moved under a still mouse, so what it is on is found anew.
func tip_at(where: Vector2) -> Variant:
	_hover(_station_at(where))
	if _hovered == null or _dragged or Time.get_ticks_msec() / 1000.0 - _hovered_since < TIP_AFTER:
		return ""
	for station in data.stations:
		if station.cell == _hovered:
			return _tell.bind(station)
	return ""


func _tell(ui: Rows, station: Dictionary) -> void:
	ui.text(station.name, "bold", {"width": TIP_WIDE})
	for half in [["Supply", station.supply, "nothing held or made around"], ["Demand", station.demand, "nothing wanted"]]:
		ui.section(half[0])
		if half[1].is_empty():
			ui.text(half[2], "muted")
			continue
		var line := ui.flow({"gap": 10})
		for flow in half[1]:
			line.draw(FlowCard, {"flow": flow})
	if data.adding:
		ui.text("Click to add it as stop %d" % (data.stops.size() + 1) if can_add(station.cell) else "It is already the last stop", "muted")


# --- the names ----------------------------------------------------------------------------------------


## Finds the place of every station's name, and by it of what the station has of the good pointed at: anew
## once any of these change, or the map has come to rest in another view.
func _lay_names() -> void:
	var stops := numbers()
	var shown_for := [data.stations.map(func(s: Dictionary) -> String: return s.name), stops, data.get("good"), data.get("marks", {})]
	var view := [_frame.origin, _frame.scale, size]
	if _laid_for == shown_for and (not _gliding.is_empty() or _dragged or _rested < REST or _laid_in == view):
		return
	_laid_for = shown_for
	_laid_in = view
	var marks: Dictionary = data.get("marks", {})
	var shown: Array = data.stations.filter(func(s: Dictionary) -> bool: return _frame.holds(_spots[s.cell]))
	var rank := func(s: Dictionary) -> Array: return [0 if stops.has(s.cell) else 1, 0 if marks.has(s.cell) else 1, -s.level]
	shown.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return rank.call(a) < rank.call(b))
	var strewn := PackedVector2Array()
	for way in _ways:
		for i in way.points.size() - 1:
			var a := _frame.to_screen(way.points[i])
			var b := _frame.to_screen(way.points[i + 1])
			if not Rect2(Vector2.ZERO, size).grow(20.0).intersects(Rect2(a, Vector2.ZERO).expand(b).grow(0.5)):
				continue
			var count := maxi(1, ceili(a.distance_to(b) / LINE_STEP))
			for k in count:
				strewn.append(a.lerp(b, float(k) / count))
	var names := Names.new(size, strewn)
	names.taken.append(_buttons_box())
	var places: Array = []
	for station in shown:
		var stop: bool = stops.has(station.cell)
		names.taken.append_array(_mark_boxes(_spots[station.cell], stops.get(station.cell)))
		var letters := STOP_LETTERS if stop else RING_LETTERS
		places.append({"at": _spots[station.cell], "reach": _reach(stops.get(station.cell)), "size": Vector2(Bit.wide(station.name, letters, stop), letters + 1.0),
			"must": stop or marks.has(station.cell), "note": Vector2(PILL_ROOM, PILL_TALL)})
	var found := names.place(places)
	for i in shown.size():
		if found[i] != null:
			names.taken.append(Rect2(found[i].corner, places[i].size))
	_labels = {}
	for i in shown.size():
		if found[i] == null:
			continue
		var at: Vector2 = places[i].at
		var label := {"name": shown[i].name, "size": places[i].size, "corner": found[i].corner - at,
			"tie": null if found[i].tie == null else [found[i].tie[0] - at, found[i].tie[1] - at]}
		if marks.has(shown[i].cell):
			var wide := Vector2(_pill_wide(_parts(marks[shown[i].cell])), PILL_TALL)
			var corner := names.note_spot(found[i], places[i].size, wide)
			names.taken.append(Rect2(corner, wide))
			label.pill = corner - at
		_labels[shown[i].cell] = label


func _buttons_box() -> Rect2:
	return Rect2(size.x - ZOOM_INSET - ZOOM, 0.0, ZOOM_INSET + ZOOM, ZOOM_INSET + 2.0 * ZOOM + ZOOM_GAP)


static func _reach(numbered: Variant) -> Vector2:
	return Vector2(RING_REACH, RING_REACH) if numbered == null else Vector2(_disc_reach(numbered), STOP_REACH)


static func _disc_reach(numbered: PackedStringArray) -> float:
	return maxf(STOP_REACH, Bit.wide("·".join(numbered), NUMBER_LETTERS, true) / 2.0 + 6.0)


static func _mark_boxes(at: Vector2, numbered: Variant) -> Array[Rect2]:
	var reach := _reach(numbered)
	var boxes: Array[Rect2] = [Rect2(at - reach, 2.0 * reach)]
	if numbered != null:
		boxes.append(Rect2(_standing(at, reach.x), Vector2.ZERO).grow(STANDING_REACH + 1.0))
	return boxes


static func _standing(at: Vector2, reach: float) -> Vector2:
	return at + Vector2(reach - 4.0, -STOP_REACH - 3.0)


## What the map writes of a good at a station and on what: in blue what comes, as on a supply card, and in
## brown what is wanted.
static func _parts(mark: Dictionary) -> Array:
	var parts: Array = []
	if mark.comes >= LEAST:
		parts.append(["+" + Words.short_amount(mark.comes), Palette.MADE_FILL])
	if mark.wanted >= LEAST:
		parts.append([Words.short_amount(mark.wanted), Palette.BRONZE_DARK])
	return parts


static func _pill_wide(parts: Array, lead := "") -> float:
	var across := PILL_ICON + 1.0 + (Bit.wide(lead, PILL_LETTERS) + 6.0 if lead != "" else 0.0)
	for part in parts:
		across += Bit.wide(part[0], PILL_LETTERS, true) + 13.0
	return across


class Over extends Bit:
	var map: Control

	func _init() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var told: Dictionary = map.data
		if told.is_empty() or map._frame == null:
			return
		var stops: Dictionary = map.numbers()
		var marks: Dictionary = told.get("marks", {})
		var good: String = told.get("good", "")
		for cell in map._spots:
			if not stops.has(cell) and map._frame.holds(map._spots[cell]):
				_ring(map._spots[cell], good != "" and not marks.has(cell), cell == map._hovered)
		for train in told.running:
			_train(map._frame.to_screen(Vector2(train.at[0], train.at[1])), TRAIN_REACH, Vector2(train.facing[0], train.facing[1]))
		var standing := {}
		for each in told.standing:
			standing[each.cell] = each.trains
		for cell in stops:
			if map._spots.has(cell) and map._frame.holds(map._spots[cell]):
				_stop(map._spots[cell], stops[cell], standing.get(cell, 0), cell == map._hovered)
		for cell in map._labels:
			_label(map._spots[cell], map._labels[cell], stops.has(cell), good != "" and not marks.has(cell))
			if marks.has(cell) and map._labels[cell].has("pill"):
				_pill(map._spots[cell] + map._labels[cell].pill, good, map._parts(marks[cell]))
		if good != "":
			_beyond(good, marks, stops)
		if told.adding and told.stops.size() < 2:
			_hint("Click a station to add it")
		draw_style_box(Look.flat(Palette.CLEAR, 8.0, Palette.BRONZE, 2), Rect2(Vector2.ZERO, size))

	func _ring(at: Vector2, pale: bool, pointed: bool) -> void:
		var reach := RING_REACH + (2.0 if pointed else 0.0)
		var faded := PALE if pale else 1.0
		disc(at, reach, Color(Palette.FACE, faded))
		ring(at, reach, Color(Palette.BRONZE if pointed else Palette.WALNUT, faded), 2.5 if pointed else 2.0)

	func _train(at: Vector2, reach: float, facing := Vector2.ZERO) -> void:
		if facing != Vector2.ZERO:
			var way := facing.normalized()
			var side := way.orthogonal() * reach * 0.82
			draw_colored_polygon(PackedVector2Array([at + way * (reach + 6.5), at + way * reach * 0.55 + side, at + way * reach * 0.55 - side]), Palette.BONE)
		disc(at, reach + 1.5, Palette.BONE)
		disc(at, reach, Palette.OLIVE)
		write_middle(at, Icons.TRAIN, Palette.BONE, int(reach * 1.25))

	func _stop(at: Vector2, numbered: PackedStringArray, trains: int, pointed: bool) -> void:
		var reach: float = map._disc_reach(numbered)
		var disc_ := Rect2(at - Vector2(reach, STOP_REACH), 2.0 * Vector2(reach, STOP_REACH))
		box(Rect2(disc_.position + Vector2(-1, 1), disc_.size + Vector2(2, 2)), Color(0.2, 0.13, 0.08, 0.28), STOP_REACH + 1.0)
		box(disc_, Palette.GUNMETAL_LIGHT if pointed else Palette.GUNMETAL, STOP_REACH, Palette.BRONZE_LIGHT if pointed else Palette.BRONZE, 2)
		write_middle(at, "·".join(numbered), Palette.BONE, NUMBER_LETTERS, true)
		if trains > 0:
			_train(map._standing(at, reach), STANDING_REACH)

	func _label(at: Vector2, label: Dictionary, stop: bool, pale: bool) -> void:
		var ink := Color(Palette.INK if stop else NAME_INK, PALE if pale else 1.0)
		if label.tie != null:
			draw_line(at + label.tie[0], at + label.tie[1], HALO, 3.6, true)
			draw_line(at + label.tie[0], at + label.tie[1], ink, 1.4, true)
		var letters := STOP_LETTERS if stop else RING_LETTERS
		var font := Look.bold() if stop else Look.regular()
		var middle: float = at.y + label.corner.y + label.size.y / 2.0
		var base := Vector2(at.x + label.corner.x, roundf(middle + (font.get_ascent(letters) - font.get_descent(letters)) / 2.0))
		draw_string_outline(font, base, label.name, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, 5, HALO)
		draw_string(font, base, label.name, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, ink)

	func _pill(at: Vector2, good: String, parts: Array, lead := "") -> void:
		var middle := at.y + PILL_TALL / 2.0
		box(Rect2(at, Vector2(map._pill_wide(parts, lead), PILL_TALL)), Palette.FACE, 5.0, Palette.BRONZE, 1)
		var x := at.x
		if lead != "":
			write(Vector2(x + 5.0, middle), lead, Palette.INK, PILL_LETTERS)
			x += wide(lead, PILL_LETTERS) + 6.0
		Goods.draw(self, good, Vector2(x + 2.0, middle - PILL_ICON / 2.0), PILL_ICON)
		x += PILL_ICON + 2.0
		for part in parts:
			var across := wide(part[0], PILL_LETTERS, true) + 10.0
			box(Rect2(x, at.y + 2.0, across, PILL_TALL - 4.0), part[1], 4.0)
			write(Vector2(x + 5.0, middle), part[0], Palette.BONE, PILL_LETTERS, true)
			x += across + 3.0

	func _hint(text: String) -> void:
		var room_ := Vector2(wide(text) + 24.0, 27.0)
		var at := Vector2((size.x - room_.x) / 2.0, size.y - room_.y - 12.0)
		box(Rect2(at, room_), Palette.FACE, room_.y / 2.0, Palette.BRONZE, 1)
		write_middle(at + room_ / 2.0, text)

	## Sums up the stations off the map that have the good or want it in a tag at each side, clear of the
	## stations and their names.
	func _beyond(good: String, marks: Dictionary, stops: Dictionary) -> void:
		var beyond := {}
		for cell in marks:
			if map._spots.has(cell) and not map._frame.holds(map._spots[cell]):
				var side := _side(map._spots[cell])
				if not beyond.has(side):
					beyond[side] = []
				beyond[side].append(cell)
		if beyond.is_empty():
			return
		var taken: Array[Rect2] = [map._buttons_box()]
		for cell in map._spots:
			if map._frame.holds(map._spots[cell]):
				taken.append_array(map._mark_boxes(map._spots[cell], stops.get(cell)))
		for cell in map._labels:
			var label: Dictionary = map._labels[cell]
			taken.append(Rect2(map._spots[cell] + label.corner, label.size))
			if label.has("pill") and marks.has(cell):
				taken.append(Rect2(map._spots[cell] + label.pill, Vector2(map._pill_wide(map._parts(marks[cell])), PILL_TALL)))
		for side in beyond:
			var total := {"wanted": 0.0, "comes": 0.0}
			var middle := Vector2.ZERO
			for cell in beyond[side]:
				total.wanted += marks[cell].wanted
				total.comes += marks[cell].comes
				middle += map._spots[cell] / beyond[side].size()
			var lead := "%s %d" % [{"left": Icons.ARROW_LEFT, "right": Icons.ARROW_RIGHT, "top": Icons.ARROW_UP, "bottom": Icons.ARROW_DOWN}[side], beyond[side].size()]
			var parts: Array = map._parts(total)
			var tag := Vector2(map._pill_wide(parts, lead), PILL_TALL)
			var low := Vector2(EDGE, EDGE)
			var high := size - tag - Vector2(EDGE, EDGE)
			var row := PILL_TALL + TAG_APART
			var at := Vector2(clampf(middle.x - tag.x / 2.0, low.x, maxf(low.x, high.x)), clampf(middle.y - tag.y / 2.0, low.y + row, maxf(low.y + row, high.y - row)))
			match side:
				"left": at.x = low.x
				"right": at.x = high.x
				"top": at.y = low.y
				"bottom": at.y = high.y
			at = _free(at, tag, side in ["left", "right"], taken)
			taken.append(Rect2(at, tag))
			_pill(at, good, parts, lead)

	func _side(at: Vector2) -> String:
		var off := at - size / 2.0
		var across := size.x / 2.0 / maxf(absf(off.x), 1e-6)
		var up := size.y / 2.0 / maxf(absf(off.y), 1e-6)
		if across < up:
			return "left" if off.x < 0.0 else "right"
		return "top" if off.y < 0.0 else "bottom"

	func _free(start: Vector2, tag: Vector2, upright: bool, taken: Array[Rect2]) -> Vector2:
		var most := size - tag
		for step in int((most.y if upright else most.x) / TAG_STEP) * 2 + 1:
			var shift := TAG_STEP * ((step + 1) / 2) * (1.0 if step % 2 == 1 else -1.0)
			var at := start + (Vector2(0, shift) if upright else Vector2(shift, 0))
			if at.x < 0.0 or at.y < 0.0 or at.x > most.x or at.y > most.y:
				continue
			var clear := true
			for other in taken:
				if other.grow(TAG_APART).intersects(Rect2(at, tag)):
					clear = false
					break
			if clear:
				return at
		return start
