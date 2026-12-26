extends Node3D
## The map: the land with its woods, what is built on it, and the marks over it. It asks the core what
## is where and draws anew only what changed.

## The player points at another cell, or at none (null).
signal pointed_at(cell: Variant)
## The player clicked a cell without dragging the map, with which button.
signal clicked(cell: Variant, button: MouseButton)

## How far beyond the picture woods, track and bridges are made ahead, in metres.
const AHEAD := 250.0
## The same for the models of what stands in streets, which are many.
const STANDS_AHEAD := 60.0
## From how many pixels a metre trees throw a shade, and below how many a wood is only painted.
const SHADE_FROM := 1.1
const FLAT_TO := 0.6
const SHADOWS_FROM := 0.7
## How far apart the heights are at which the slope of a mountain is looked for under the pointer, in metres.
const LOOKED_EVERY := 3.0
const HOVERED := Color(1.0, 1.0, 1.0, 0.9)
const FOUND := Color(0.3, 0.95, 1.0, 1.0)
const SELECTED := Color(1.0, 0.85, 0.2, 1.0)
## Who takes what the selected cell makes, and how far it goes by itself.
const TAKERS := Color(0.8, 1.0, 0.72, 0.5)
const HAND_OUT := Color(1.0, 0.85, 0.3, 0.95)

const Sound := preload("res://game/windows/kit/sound.gd")

var view: GameView
var land := MapLand.new()
var woods := MapWoods.new()
var meadow := MapMeadow.new()
var streets := MapStreets.new()
var cards := Cards.new()
var buildings := MapBuildings.new()
var lines := MapLines.new()
var guideways := MapLines.new(true)
var crossings := MapCrossings.new()
var stations := MapStations.new()
var marks := MapMarks.new()
var names := MapNames.new()
var tints := MapTints.new()
var lenses := MapLenses.new()
var supply := MapSupply.new()
var owned := MapOwned.new()
var visited := MapVisited.new()
var lots := MapLots.new()
var glow := MapGlow.new()
## The cell under the pointer, or null; none on land that is not the player's yet.
var hovered: Variant = null
## The cell of the railway under the pointer (Core.fine), or null: on squares the small square there.
var hovered_rail: Variant = null
## The lot for sale clicked last, or null when that was a cell of the player's.
var clicked_lot: Variant = null
## The cell the player looks at, or null, and the kind of building there, or "" for all of the cell.
var selected: Variant = null
var selected_kind := ""
## Over the picture, in metres on the plain.
var _plain := Node2D.new()
var _sun := MapLook.sunlight()
var _air := MapLook.environment()
var _months_seen := -1
var _month_heard := -1
var _land_seen := -1
var _built_seen := -1
var _rails_seen := -1
## The place on the ground the pointer was last found over.
var _pointed := Vector3.ZERO
var _age_seen := {}
## What part of the window's lines the picture was last drawn in (quality.gd).
var _lines_drawn := 1.0
var _ready_now := false


func _ready() -> void:
	var world := WorldEnvironment.new()
	world.environment = _air
	add_child(world)
	add_child(_sun)
	view = GameView.new()
	add_child(view)
	buildings.cards = cards
	for part: MapThings in [buildings, lines, guideways, crossings, stations]:
		add_child(part)
	for part: MapThings in [buildings, stations]:
		part.take_pictures()
	buildings.land = land
	marks.land = land
	tints.land = land
	lenses.land = land
	lenses.lots = lots
	land.lots = lots
	streets.buildings = buildings
	buildings.tracks = [lines, guideways]
	glow.buildings = buildings
	lenses.tints = tints
	add_child(land)
	add_child(woods)
	meadow.land = land
	meadow.lines = [lines, guideways]
	meadow.built = [buildings, stations]
	meadow.streets = streets
	add_child(meadow)
	land.laid.connect(meadow.forget)
	add_child(streets)
	add_child(lenses)
	add_child(glow)
	var over := CanvasLayer.new()
	add_child(over)
	over.add_child(_plain)
	_plain.add_child(tints)
	_plain.add_child(marks)
	for part: Node in [supply, owned]:
		part.view = view
		part.buildings = buildings
		over.add_child(part)
	var compass := MapCompass.new()
	for part: Node in [visited, compass, names, lots]:
		part.view = view
	over.add_child(lots)
	over.add_child(compass)
	names.stations = stations
	names.buildings = buildings
	names.land = land
	over.add_child(names)
	over.add_child(visited)
	view.moved.connect(_look)
	get_viewport().size_changed.connect(_look)
	view.clicked.connect(_click)
	_open()


func _open() -> void:
	var flags: Dictionary = get_parent().get("flags") if get_parent().get("flags") != null else {}
	@warning_ignore("integer_division")
	var at := Vector2i(int(Core.land().grid.cols) / 2, int(Core.land().grid.rows) / 2)
	var places: Array = Core.ask("station_places")
	if not places.is_empty():
		at = places[0].cell
	if flags.has("at"):
		var both: PackedStringArray = flags.at.split(",")
		at = Vector2i(int(both[0]), int(both[1]))
	view.jump(Core.place(at), float(flags.get("metres", "900")))
	for one: MapLines in [lines, guideways]:
		one.dress(land)
	land.looked_at = Vector2(view.target.x, view.target.z)
	_read_land()
	streets.prepare(land, woods, cards)
	await meadow.prepare()
	lines.lie_on(MapMeadow.lie())
	woods.prepare(land, cards)
	tints.prepare()
	_ready_now = true
	_look()


func _read_land() -> void:
	_land_seen = Core.ask("versions").land
	lots.read()
	land.read()
	view.bounds = land.bounds()
	if not lots.all.is_empty():
		view.bounds = view.bounds.merge(lots.bounds())


func _click(at: Vector2, button: MouseButton) -> void:
	var cell: Variant = cell_at(at)
	clicked_lot = _lot_at(cell, at)
	clicked.emit(cell, button)


## The lot shown at a point of the window, or null, also where the player's land rises before one.
func _lot_at(cell: Variant, pixel: Vector2) -> Variant:
	if cell != null:
		var i := land.index_of(cell)
		if land.locked[i] == 0 and (land.relief[i] != 0 or not land.on_rim(i)):
			return null
	var foot := view.under(pixel)
	return lots.at(Vector2(foot.x, foot.z))


## Shows the map through a lens (lenses.gd), or as it is for "".
func lens(wanted: String, picked := "", gaps := true) -> void:
	lenses.look(wanted, picked, gaps)


## Draws a line round each of these cells, until the next time; none takes them away.
func outline(cells: Array, colour := FOUND) -> void:
	marks.each("outlined", cells, colour)


## Points out one of the cells outlined, the one the player was taken to; none for null.
func visit(cell: Variant) -> void:
	marks.cells("visited", [] if cell == null else [cell], HOVERED, 0.0, 1.5)
	visited.cell = cell


## Marks the cell the player looks at, or none for null: who around takes what its buildings make and how far
## that goes by itself, and the lines to the places they traded with last month. With a kind, only for the
## buildings of that kind there, with a light round each in place of the line round the cell.
func select(cell: Variant, kind := "") -> void:
	if cell == selected and kind == selected_kind:
		return
	selected = cell
	selected_kind = kind
	supply.kind = kind
	supply.cell = cell
	glow.chosen = null if cell == null or kind == "" else {"cell": cell, "kind": kind}
	_mark_selected()


func _mark_selected() -> void:
	marks.cells("selected", [] if selected == null or selected_kind != "" else [selected], SELECTED, 0.0, 1.5)
	var told := {"cells": [], "ring": []}
	if selected != null:
		told = Core.ask("takers", {"cell": selected} if selected_kind == "" else {"cell": selected, "kind": selected_kind})
	if told.cells.is_empty():
		tints.clear("takers")
	else:
		tints.wash("takers", {TAKERS: told.cells})
	marks.cells("ring_of_takers", told.ring, HAND_OUT, 0.0, 1.75)


## The cell whose ground shows at a point of the window, the slope of a mountain too; null off the map.
func cell_at(pixel: Vector2) -> Variant:
	var foot := view.under(pixel)
	var way := view.project_ray_normal(pixel)
	var toward := Vector3(way.x, 0.0, way.z) / way.y
	var spots := PackedVector2Array()
	for k in ceili(MapLand.HIGHEST / LOOKED_EVERY):
		var at := foot + toward * (MapLand.HIGHEST - k * LOOKED_EVERY)
		spots.append(Vector2(at.x, at.z))
	_pointed = foot
	# the first from above that lies in the ground
	var ups := land.heights(spots)
	for k in ups.size():
		if ups[k] >= MapLand.HIGHEST - k * LOOKED_EVERY:
			_pointed = Vector3(spots[k].x, 0.0, spots[k].y)
			break
	return Core.cell_under(_pointed)


## Whether all that is in the picture stands.
func drawn() -> bool:
	if not _ready_now or _built_seen < 0:
		return false
	var seen := view.seen()
	# from afar neither is laid
	for part: Array in [[lines, MapLayers.TRACK_BED], [guideways, MapLayers.TRACK_BED], [crossings, MapLayers.BODIES]]:
		if view.drawn_dots() > MapLayers.FROM[part[1]] and not part[0].done(seen):
			return false
	return land.done(seen) and woods.done() and streets.done() and buildings.pictures.done() and stations.pictures.done() and glow.done()


func _process(_delta: float) -> void:
	if not _ready_now:
		return
	if get_viewport().scaling_3d_scale != _lines_drawn:
		_look()
	var now: Dictionary = Core.ask("versions")
	if now.land != _land_seen:
		_plant(Core.ask("land_since", {"version": _land_seen}))
		_look()
		_land_seen = now.land
	if now.built != _built_seen:
		var along: Array = _run_streets()
		var changed: Variant = null if _built_seen < 0 else Core.ask("built_since", {"version": _built_seen})
		_draw_built(changed, along)
		if changed != null and now.months != _month_heard:
			_hear_growth(changed)
		_built_seen = now.built
		_rails_seen = now.get("rails", -1)
		_look()
		_months_seen = -1
	if now.months != _months_seen:
		_months_seen = now.months
		_mark_selected()
		# as the world comes to a new age other people and carriages fill its streets
		var age: Dictionary = Core.ask("streets_age")
		if age != _age_seen:
			if not _age_seen.is_empty():
				streets.forget_all()
				_look()
			_age_seen = age
	_month_heard = now.months
	_point()


## Where the pointer is over the map in the window, or INF.
func pointer() -> Vector2:
	return view.pointer if hovered != null else Vector2.INF


func _point() -> void:
	var over: Variant = null
	if get_viewport().get_visible_rect().has_point(view.pointer) and get_viewport().gui_get_hovered_control() == null:
		over = cell_at(view.pointer)
		lots.hovered = _lot_at(over, view.pointer)
	else:
		lots.hovered = null
	if lots.hovered != null or over != null and land.locked[land.index_of(over)]:
		over = null
	hovered_rail = null if over == null else Core.rail_under(_pointed)
	if over == hovered:
		return
	hovered = over
	marks.cells("hovered", [] if over == null else [over], HOVERED, 0.0, 1.5)
	pointed_at.emit(over)


## Takes up what grows now in the cells given, as forests come and go, or reads the whole land anew for null.
func _plant(changed: Variant) -> void:
	if changed == null:
		_read_land()
		woods.forget_all()
		_built_seen = -1
		return
	var stale := {}
	for one: Dictionary in changed:
		if land.plant(one.cell, int(one.vegetation)):
			lines.paint(one.cell)
			_go_stale(stale, one.cell)
	woods.forget(stale.keys())


## A soft tock for a building that came up or merged on the screen as a month went by.
func _hear_growth(changed: Array) -> void:
	if get_parent().get("flags") != null and get_parent().flags.has("quiet"):
		return
	for cell: Vector2i in changed:
		var at := view.unproject_position(Core.place(cell))
		if buildings.stands_in(cell) and get_viewport().get_visible_rect().has_point(at):
			Sound.play("grow", Sound.from_so_far(view.size), at)
			return


## Takes up where streets run now; gives the cells where that changed.
func _run_streets() -> Array:
	var cells: Variant = null if _built_seen < 0 else Core.ask("streets_since", {"version": _built_seen, "age": _age_seen})
	if cells == null:
		streets.forget_all()
		return streets.survey(Rect2i(Vector2i.ZERO, Vector2i(int(Core.land().grid.cols), int(Core.land().grid.rows))))
	streets.forget(cells)
	var changed := []
	for cell: Vector2i in cells:
		changed.append_array(streets.survey(Rect2i(cell, Vector2i.ONE)))
	return changed


## Draws what stands in the cells given anew, or everywhere for null, and the track and the fields in those whose
## streets changed.
func _draw_built(cells: Variant, beside_streets := []) -> void:
	var asked := {}
	var changed := {}
	# The cells of the railway whose track is laid anew: on squares small squares, else the cells that changed.
	var relaid := {}
	var small := Core.fine() > 1
	var rails_changed: Variant = null if not small or cells == null else Core.ask("rails_since", {"version": _rails_seen})
	var bridges: Array = Core.ask("bridges")
	if cells != null and (not small or rails_changed != null):
		for cell: Vector2i in cells:
			changed[cell] = true
		# how track runs depends on what it runs into, a cell on
		if small:
			for cell: Vector2i in rails_changed:
				for down in range(-1, 2):
					for across in range(-1, 2):
						relaid[cell + Vector2i(across, down)] = true
		else:
			for cell: Vector2i in Core.ask("built_since", {"version": _built_seen, "but_buildings": true}):
				for near: Dictionary in Core.ask("around", {"cell": cell, "steps": 1}):
					changed[near.cell] = true
		for cell: Vector2i in beside_streets:
			if not lines.laid_in(cell).is_empty() or buildings.roofs.has(cell):
				changed[cell] = true
		# and how high a bridge lies on all of it
		var over: Dictionary = relaid if small else changed
		for span: Array in crossings.spans.values() + bridges.map(func(one: Dictionary) -> Array: return one.cells):
			if span.any(func(cell: Vector2i) -> bool: return over.has(cell)):
				for cell: Vector2i in span:
					over[cell] = true
		if small:
			# the ground of a cell is cleared for all its track at once
			for cell: Vector2i in relaid:
				changed[Core.home(cell)] = true
			for cell: Vector2i in changed:
				for part: MapLines in [lines, guideways]:
					for one: Vector2i in part.laid_in(cell):
						relaid[one] = true
		else:
			relaid = changed
		asked = {"cells": changed.keys()}
	else:
		cells = null
		for part: MapThings in [buildings, stations]:
			for cell: Vector2i in part.cells():
				changed[cell] = true
		for part: MapThings in [lines, guideways]:
			for cell: Vector2i in part.cells():
				relaid[cell] = true
				changed[Core.home(cell)] = true
	for cell: Vector2i in changed:
		buildings.forget(cell)
		stations.forget(cell)
	for cell: Vector2i in relaid:
		lines.forget(cell)
		guideways.forget(cell)
	var here := {}
	var asked_rails := {} if cells == null else {"cells": relaid.keys()}
	var beams: Array = Core.ask("track_lines", asked_rails.merged({"guideways": true}))
	var track: Array = Core.ask("track_lines", asked_rails)
	var level := MapLevelGround.new()
	for one: Dictionary in track + beams:
		level.track(one)
		var home := Core.home(one.cell)
		changed[home] = true
		here.get_or_add(home, PackedVector3Array()).append_array(_along(one))
	var standing: Array = Core.ask("standing", asked)
	_clear_ground(changed, here, standing, beside_streets, level)
	for one: Dictionary in track:
		lines.lay(one)
	for one: Dictionary in beams:
		guideways.lay(one)
	for one: Dictionary in standing:
		if one.what == "building":
			buildings.stand(one)
		else:
			stations.stand(one)
	crossings.stand(bridges, lines.lines, {} if cells == null else relaid)
	glow.find()
	names.queue_redraw()


## Levels the ground under what is built and keeps trees off it.
func _clear_ground(changed: Dictionary, here: Dictionary, standing: Array, beside_streets: Array, level: MapLevelGround) -> void:
	var cleared := {}
	var beside_water := {}
	for cell: Vector2i in changed:
		meadow.yards.erase(cell)
	for one: Dictionary in standing:
		changed[one.cell] = true
		level.stands(one)
		here.get_or_add(one.cell, PackedVector3Array())
		var middle := Vector2(one.x, one.y) * Core.METRES
		if one.what == "building":
			var hot := land.warmth[land.index_of(one.cell)] > 0.0
			var open := MapYards.clearing(MapYards.sort_of(one.kind, hot), MapYards.luck_of(one.cell, one.kind))
			for circle: Vector3 in open if not open.is_empty() else [Vector3(0, 0, MapKinds.KEEPS_OFF[int(one.space)])]:
				here[one.cell].append(circle + Vector3(middle.x, middle.y, 0.0))
			if one.kind not in MapKinds.IN_THE_WOODS and not cleared.has(one.cell):
				cleared[one.cell] = true
				var whole := land.centres[land.index_of(one.cell)]
				here[one.cell].append(Vector3(whole.x, whole.y, land.reach))
			var feet := buildings.feet(one.kind, middle, int(one.space), hot)
			beside_water.get_or_add(one.cell, PackedVector3Array()).append_array(feet)
			meadow.yards.get_or_add(one.cell, PackedVector3Array()).append_array(feet)
		else:
			here[one.cell].append(Vector3(middle.x, middle.y, 30.0))
	var ports := {}
	for one: Dictionary in standing:
		if one.what == "building" and not MapKinds.port(one.kind).is_empty():
			ports[one.cell] = true
	var stale := {}
	for cell: Vector2i in changed:
		var moored := land.moor(cell, ports.has(cell))
		land.bend_round(land.index_of(cell), beside_water.get(cell, PackedVector3Array()))
		woods.keep_off(cell, here.get(cell, PackedVector3Array()))
		for near in land.build_on(cell, level.whole.has(cell), level.strips.get(cell, PackedFloat32Array()), cleared.has(cell)):
			stale[near] = true
		if moored:
			_go_stale(stale, cell)
	for cell: Vector2i in beside_streets:
		if woods.grow_near(cell):
			stale[cell] = true
	woods.forget(stale.keys())
	meadow.forget()


## The trees of a cell and of those round it are to be planted anew.
static func _go_stale(stale: Dictionary, cell: Vector2i) -> void:
	for near: Vector2i in [cell, cell - Vector2i.ONE, cell + Vector2i.ONE, cell + Vector2i(1, -1), cell + Vector2i(-1, 1)]:
		stale[near] = true


## Circles along a cell's track that no tree stands in, as the woods keep them; none for track under a mountain.
func _along(one: Dictionary) -> PackedVector3Array:
	var middle := Core.rail_centre(one.cell) * Core.METRES
	var found := PackedVector3Array()
	for piece: Dictionary in one.pieces:
		if piece.bed == "tunnel":
			continue
		for path: Array in piece.paths:
			var last := Vector2.INF
			for i in range(0, path.size(), 3):
				var spot := middle + Vector2(path[i], path[i + 1])
				if spot.distance_to(last) > 6.0:
					found.append(Vector3(spot.x, spot.y, 6.5))
					last = spot
	return found


func _look() -> void:
	var dots := view.drawn_dots()
	_lines_drawn = get_viewport().scaling_3d_scale
	var trees := dots > MapWoods.SEEN_FROM
	for part: Node in [marks, lenses]:
		part.density = view.density()
	_plain.transform = view.onto_window()
	marks.rise = view.rise()
	tints.rise = view.rise()
	buildings.from_afar = dots < MapLayers.TO[MapLayers.DOTS]
	glow.look(view.dots() / view.density())
	supply.look()
	owned.queue_redraw()
	lots.queue_redraw()
	var seen := MapLayers.seen_at(dots)
	view.cull_mask = seen
	_sun.shadow_caster_mask = seen
	get_viewport().mesh_lod_threshold = 1.0 if dots > 4.0 else 4.0 if dots > 1.0 else 10.0
	_sun.shadow_enabled = dots > SHADOWS_FROM
	_air.ssao_enabled = dots > MapPictures.UP_TO and _lines_drawn > Quality.LINES.low
	# up close thin lines break into dots without it, further off there is far more on the picture
	get_viewport().msaa_3d = Viewport.MSAA_4X if dots >= MapCrowd.THIN_TO else Viewport.MSAA_DISABLED
	# on a screen as fine as this the cheaper way looks as good
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if view.density() > 1.5 else Viewport.SCREEN_SPACE_AA_SMAA
	_sun.directional_shadow_max_distance = view.far
	land.ground.set_shader_parameter("woods_flat", 1.0 - smoothstep(FLAT_TO, SHADE_FROM, dots))
	woods.visible = trees
	names.queue_redraw()
	land.looked_at = Vector2(view.target.x, view.target.z)
	if not _ready_now:
		return
	meadow.look(view, dots)
	var seen_part := view.seen().grow(AHEAD)
	if trees:
		woods.throw_shade(dots > SHADE_FROM)
		woods.look_at_part(seen_part)
	streets.look_at_part(seen_part, dots)
	streets.stand_in_part(view.seen().grow(STANDS_AHEAD) if dots >= MapPictures.UP_TO else Rect2())
	if dots > MapLayers.FROM[MapLayers.BODIES]:
		crossings.look_at_part(seen_part)
	if dots > MapLayers.FROM[MapLayers.TRACK_BED]:
		lines.look_at_part(seen_part)
		guideways.look_at_part(seen_part)
