## The lower right corner of the map: the small maps, over them the buttons that work the map and its
## lenses, and over those what the colours of the lens in use mean.
extends Control

const Rows := preload("kit/rows.gd")
const Board := preload("kit/board.gd")
const Icons := preload("kit/icons.gd")
const Palette := preload("kit/palette.gd")
const Bit := preload("kit/bit.gd")
const Legend := preload("kit/legend.gd")
const Minimap := preload("minimap.gd")
const Told := preload("data/told.gd")

const MARGIN := 10.0
const GAP := 8.0
const PAD := 5.0
const ICON := 40.0
const KEYS := {KEY_M: "map", KEY_W: "world"}

var stage: Node
var map_shown := true
var world_shown := false
## The lens in use, "" for none.
var lens := ""

var _map: PanelContainer
var _world: PanelContainer
var _keys: PanelContainer
var _legend: PanelContainer


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	var small := Minimap.new()
	small.stage = stage
	small.custom_minimum_size = Minimap.room()
	_map = _framed(small, PAD)
	var world := Minimap.World.new()
	world.custom_minimum_size = Minimap.World.room_()
	_world = _framed(world, PAD)
	_keys = _framed(GridContainer.new(), 7.0)
	_keys.get_child(0).add_theme_constant_override("h_separation", 5)
	_keys.get_child(0).add_theme_constant_override("v_separation", 5)
	_legend = _framed(VBoxContainer.new(), 11.0)
	refresh()
	resized.connect(refresh)


func _framed(inside: Control, room: float) -> PanelContainer:
	var made := Board.wood(8.0, 0.0, 0.55)
	made.margins(room, room, room, room)
	made.mouse_filter = MOUSE_FILTER_STOP
	made.add_child(inside)
	add_child(made)
	return made


func press(key: int) -> bool:
	match KEYS.get(key, ""):
		"map": map_shown = not map_shown
		"world": world_shown = not world_shown
		_: return false
	refresh()
	return true


## Where the notices over the corner end.
func top() -> float:
	return _legend.position.y if _legend.visible else _keys.position.y


func _pick(wanted: String) -> void:
	lens = "" if lens == wanted else wanted
	stage.lens_picked.emit(lens)
	if lens == "goods" and stage.good_shown == "":
		stage.open("search", {"tab": 1})


func refresh() -> void:
	var lenses: Dictionary = Told.words().lenses
	var working := [
		[Icons.SEARCH, "Find", "Find buildings (F)", stage.toggle.bind("search"), stage.is_open("search"), "search"],
		[Icons.MINUS, "Zoom out", "Zoom out, or turn the wheel over the map", stage.zoom.bind(-1), false, ""],
		[Icons.PLUS, "Zoom in", "Zoom in, or turn the wheel over the map", stage.zoom.bind(1), false, ""],
		[Icons.MAP, "Map", "Map overview (M)", press.bind(KEY_M), map_shown, ""],
		[Icons.GLOBE, "World", "World map (W)", press.bind(KEY_W), world_shown, ""],
	]
	for each in lenses.lenses:
		working.append([each.icon, each.name, "%s: %s" % [each.name, each.what], _pick.bind(each.lens), lens == each.lens, "lens:" + each.lens])
	var widest := 0.0
	for each in working:
		widest = maxf(widest, Bit.wide("%s  %s" % [each[0], each[1]]) + 24.0)
	var bar: Rect2 = stage.build.rect() if stage.build != null else Rect2()
	var free := size.x - bar.end.x - GAP - MARGIN
	var named := not map_shown and 5.0 * widest + 34.0 <= free
	var across := widest if named else (Minimap.room().x + 2.0 * PAD - 34.0) / 5.0 if map_shown else ICON
	var ui := Rows.of(_keys.get_child(0))
	_keys.get_child(0).columns = 5
	for each in working:
		ui.button("%s  %s" % [each[0], each[1]] if named else each[0], each[3], {"look": "Wood", "tip": each[2], "on": each[4], "name": each[5], "width": floorf(across), "height": 30.0,
			"off": each[5] == "lens:growth"})
	ui.done()
	_explain(lenses)
	_lay(bar)


func _explain(lenses: Dictionary) -> void:
	var told: Dictionary = lenses.get(lens, {}) if lens != "lenses" else {}
	_legend.visible = not told.is_empty()
	if told.is_empty():
		return
	var ui := Rows.of(_legend.get_child(0))
	var top_ := ui.row({"gap": 7})
	top_.text(told.title, "bone")
	if told.has("help"):
		top_.help(told.help, {"colour": Palette.BRONZE_LIGHT})
	if told.has("note"):
		ui.text(told.note, "dim small")
	if told.has("legend"):
		ui.draw(Legend, {"entries": told.legend, "most": 270.0})
	ui.done()


func _lay(bar: Rect2) -> void:
	_map.visible = map_shown
	_world.visible = world_shown
	for part in [_map, _world, _keys, _legend]:
		part.reset_size()
	var right := size.x - MARGIN
	var foot := size.y - MARGIN
	if map_shown:
		_map.position = Vector2(right - _map.size.x, foot - _map.size.y)
		foot = _map.position.y - GAP
	if world_shown:
		_world.position = Vector2((_map.position.x - GAP if map_shown else right) - _world.size.x, size.y - MARGIN - _world.size.y)
		if not map_shown:
			foot = _world.position.y - GAP
		elif bar.end.x > _world.position.x:
			_world.position.y = bar.position.y - GAP - _world.size.y
	_keys.position = Vector2(right - _keys.size.x, foot - _keys.size.y)
	if not map_shown and not world_shown and bar.end.x + GAP > _keys.position.x:
		_keys.position.y = minf(_keys.position.y, bar.position.y - GAP - _keys.size.y)
	_legend.position = Vector2(right - _legend.size.x, _keys.position.y - GAP - _legend.size.y)
