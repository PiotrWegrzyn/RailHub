extends Node3D
## The map: the land with its woods, what is built on it, and the marks over it. It asks the core what
## is where and draws anew only what changed.

## The player points at another cell, or at none (null).
signal pointed_at(cell: Variant)
## The player clicked a cell without dragging the map, with which button.
signal clicked(cell: Variant, button: MouseButton)

## How far beyond the picture woods, track and bridges are made ahead, in metres.
const AHEAD := 250.0
## From how many pixels a metre trees throw a shade, and below how many a wood is only painted.
const SHADE_FROM := 1.1
const TREES_FROM := 0.22
const FLAT_TO := 0.6
## From how many pixels a metre thin lines are smoothed, as in the look trial.
const SMOOTH_FROM := 24.0
const SHADOWS_FROM := 0.7
## How far apart the heights are at which the slope of a mountain is looked for under the pointer, in metres.
const LOOKED_EVERY := 3.0
const HOVERED := Color(1.0, 1.0, 1.0, 0.9)
const FOUND := Color(0.3, 0.95, 1.0, 1.0)
const SELECTED := Color(1.0, 0.85, 0.2, 1.0)
## Who takes what the selected cell makes, and how far it goes by itself.
const TAKERS := Color(0.8, 1.0, 0.72, 0.5)
const HAND_OUT := Color(1.0, 0.85, 0.3, 0.95)

var view: GameView
var land := MapLand.new()
var woods := MapWoods.new()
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
## The cell under the pointer, or null; none on land that is not the player's yet.
var hovered: Variant = null
## The cell the player looks at, or null.
var selected: Variant = null
## Over the picture, in metres on the plain.
var _plain := Node2D.new()
var _sun := MapLook.sunlight()
var _air := MapLook.environment()
var _months_seen := -1
var _land_seen := -1
var _built_seen := -1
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
	lenses.tints = tints
	add_child(land)
	add_child(woods)
	add_child(lenses)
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
	for part: Node in [visited, compass, names]:
		part.view = view
	over.add_child(compass)
	names.stations = stations
	names.buildings = buildings
	names.land = land
	over.add_child(names)
	over.add_child(visited)
	view.moved.connect(_look)
	get_viewport().size_changed.connect(_look)
	view.clicked.connect(func(at: Vector2, button: MouseButton) -> void: clicked.emit(cell_at(at), button))
	_open()


func _open() -> void:
	var flags: Dictionary = get_parent().get("flags") if get_parent().get("flags") != null else {}
	var at := Vector2i(50, 50)
	var places: Array = Core.ask("station_places")
	if not places.is_empty():
		at = places[0].cell
	if flags.has("at"):
		var both: PackedStringArray = flags.at.split(",")
		at = Vector2i(int(both[0]), int(both[1]))
	view.jump(Core.place(at), float(flags.get("metres", "900")))
	lines.dress(land)
	land.looked_at = Vector2(view.target.x, view.target.z)
	land.read()
	view.bounds = land.bounds()
	await cards.photograph(self)
	woods.prepare(land, cards)
	tints.prepare()
	_ready_now = true
	_look()


## Shows the map through a lens (lenses.gd), or as it is for "".
func lens(wanted: String, good := "", gaps := true) -> void:
	lenses.look(wanted, good, gaps)


## Draws a line round each of these cells, until the next time; none takes them away.
func outline(cells: Array, colour := FOUND) -> void:
	marks.each("outlined", cells, colour)
	view.arrows_held = colour == FOUND and not cells.is_empty()


## Points out one of the cells outlined, the one the player was taken to; none for null.
func visit(cell: Variant) -> void:
	marks.cells("visited", [] if cell == null else [cell], HOVERED, 0.0, 1.5)
	visited.cell = cell


## Marks the cell the player looks at, or none for null: who around takes what its buildings make and how far
## that goes by itself, and the lines to the places they traded with last month.
func select(cell: Variant) -> void:
	if cell == selected:
		return
	selected = cell
	supply.cell = cell
	_mark_selected()


func _mark_selected() -> void:
	marks.cells("selected", [] if selected == null else [selected], SELECTED, 0.0, 1.5)
	var told := {"cells": [], "ring": []}
	if selected != null:
		told = Core.ask("takers", {"cell": selected})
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
	var up := MapLand.HIGHEST
	while up > 0.0:
		var at := foot + toward * up
		var cell: Variant = Core.cell_under(at)
		if cell != null and land.height(land.index_of(cell), Vector2(at.x, at.z)) >= up:
			return cell
		up -= LOOKED_EVERY
	return Core.cell_under(foot)


## Whether all that is in the picture stands.
func drawn() -> bool:
	if not _ready_now or _built_seen < 0:
		return false
	var seen := view.seen()
	# from afar neither is laid
	for part: Array in [[lines, MapLayers.TRACK_BED], [guideways, MapLayers.TRACK_BED], [crossings, MapLayers.BODIES]]:
		if view.drawn_dots() > MapLayers.FROM[part[1]] and not part[0].done(seen):
			return false
	return land.done(seen) and woods.done() and buildings.pictures.done() and stations.pictures.done()


func _process(_delta: float) -> void:
	if not _ready_now:
		return
	if get_viewport().scaling_3d_scale != _lines_drawn:
		_look()
	var now: Dictionary = Core.ask("versions")
	if now.land != _land_seen:
		if _land_seen >= 0:
			land.read()
			view.bounds = land.bounds()
			woods.forget_all()
			_built_seen = -1
		_land_seen = now.land
	if now.built != _built_seen:
		_draw_built(null if _built_seen < 0 else Core.ask("built_since", {"version": _built_seen}))
		_built_seen = now.built
		_look()
		_months_seen = -1
	if now.months != _months_seen:
		_months_seen = now.months
		_mark_selected()
	_point()


## Where the pointer is over the map in the window, or INF.
func pointer() -> Vector2:
	return view.pointer if hovered != null else Vector2.INF


func _point() -> void:
	var over: Variant = null
	if get_viewport().get_visible_rect().has_point(view.pointer) and get_viewport().gui_get_hovered_control() == null:
		over = cell_at(view.pointer)
	if over != null and land.locked[land.index_of(over)]:
		over = null
	if over == hovered:
		return
	hovered = over
	marks.cells("hovered", [] if over == null else [over], HOVERED, 0.0, 1.5)
	pointed_at.emit(over)


## Draws what stands in the cells given anew, or everywhere for null.
func _draw_built(cells: Variant) -> void:
	var asked := {}
	var changed := {}
	if cells != null:
		for cell: Vector2i in cells:
			# how track runs depends on what it runs into, a cell on
			for near: Dictionary in Core.ask("around", {"cell": cell, "steps": 1}):
				changed[near.cell] = true
		asked = {"cells": changed.keys()}
	else:
		for part: MapThings in [buildings, lines, guideways, stations]:
			for cell: Vector2i in part.cells():
				changed[cell] = true
	for cell: Vector2i in changed:
		buildings.forget(cell)
		lines.forget(cell)
		guideways.forget(cell)
		stations.forget(cell)
	var here := {}
	var beams: Array = Core.ask("track_lines", asked.merged({"guideways": true}))
	var track: Array = Core.ask("track_lines", asked)
	for one: Dictionary in track + beams:
		changed[one.cell] = true
		here.get_or_add(one.cell, []).append_array(_along(one))
	var standing: Array = Core.ask("standing", asked)
	_clear_ground(changed, here, standing)
	for one: Dictionary in track:
		lines.lay(one)
	for one: Dictionary in beams:
		guideways.lay(one)
	for one: Dictionary in standing:
		if one.what == "building":
			buildings.stand(one)
		else:
			stations.stand(one)
	crossings.stand(Core.ask("bridges"), lines.lines)
	names.queue_redraw()


## Levels the ground under what is built and keeps trees off it.
func _clear_ground(changed: Dictionary, here: Dictionary, standing: Array) -> void:
	var towns := {}
	var fields := {}
	var only_under_rock := {}
	var beside_water := {}
	for cell: Vector2i in here:
		only_under_rock[cell] = here[cell].is_empty()
	for one: Dictionary in standing:
		changed[one.cell] = true
		here.get_or_add(one.cell, [])
		only_under_rock.erase(one.cell)
		var middle := Vector2(one.x, one.y) * Core.METRES
		if one.what == "building":
			if MapKinds.makes_town(one.kind):
				towns[one.cell] = true
			elif MapKinds.FIELDS.has(one.kind):
				fields[one.cell] = true
			here[one.cell].append([middle, MapKinds.KEEPS_OFF[int(one.space)]])
			beside_water.get_or_add(one.cell, []).append_array(buildings.feet(one.kind, middle, int(one.space)))
		else:
			here[one.cell].append([middle, 30.0])
	var stale := {}
	for cell: Vector2i in changed:
		land.bend_round(land.index_of(cell), beside_water.get(cell, []))
		var stands: bool = here.has(cell) and not only_under_rock.get(cell, false)
		if here.has(cell):
			woods.kept_free[cell] = here[cell]
		else:
			woods.kept_free.erase(cell)
		land.build_on(cell, stands, towns.has(cell), towns.has(cell) or fields.has(cell))
		for near: Vector2i in [cell, cell - Vector2i.ONE, cell + Vector2i.ONE, cell + Vector2i(1, -1), cell + Vector2i(-1, 1)]:
			stale[near] = true
	woods.forget(stale.keys())


## Circles along a cell's track that no tree stands in; none for track under a mountain.
func _along(one: Dictionary) -> Array:
	var middle := Core.centre(one.cell) * Core.METRES
	var found := []
	for piece: Dictionary in one.pieces:
		if piece.bed == "tunnel":
			continue
		for path: Array in piece.paths:
			var last := Vector2.INF
			for i in range(0, path.size(), 3):
				var spot := middle + Vector2(path[i], path[i + 1])
				if spot.distance_to(last) > 6.0:
					found.append([spot, 6.5])
					last = spot
	return found


func _look() -> void:
	var dots := view.drawn_dots()
	_lines_drawn = get_viewport().scaling_3d_scale
	var trees := dots > TREES_FROM
	for part: Node in [marks, lenses]:
		part.density = view.density()
	_plain.transform = view.onto_window()
	marks.rise = view.rise()
	tints.rise = view.rise()
	buildings.from_afar = dots < MapLayers.TO[MapLayers.DOTS]
	supply.look()
	owned.queue_redraw()
	var seen := MapLayers.seen_at(dots)
	view.cull_mask = seen
	_sun.shadow_caster_mask = seen
	get_viewport().mesh_lod_threshold = 1.0 if dots > 4.0 else 4.0 if dots > 1.0 else 10.0
	_sun.shadow_enabled = dots > SHADOWS_FROM
	_air.ssao_enabled = dots > MapPictures.UP_TO and _lines_drawn > Quality.LINES.low
	# up close thin lines break into dots without it, further off there is far more on the picture
	get_viewport().msaa_3d = Viewport.MSAA_4X if dots >= SMOOTH_FROM else Viewport.MSAA_DISABLED
	# on a screen as fine as this the cheaper way looks as good
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if view.density() > 1.5 else Viewport.SCREEN_SPACE_AA_SMAA
	_sun.directional_shadow_max_distance = view.far
	land.ground.set_shader_parameter("woods_flat", 1.0 - smoothstep(FLAT_TO, SHADE_FROM, dots))
	woods.visible = trees
	names.queue_redraw()
	land.looked_at = Vector2(view.target.x, view.target.z)
	if not _ready_now:
		return
	var seen_part := view.seen().grow(AHEAD)
	if trees:
		woods.throw_shade(dots > SHADE_FROM)
		woods.look_at_part(seen_part)
	if dots > MapLayers.FROM[MapLayers.BODIES]:
		crossings.look_at_part(seen_part)
	if dots > MapLayers.FROM[MapLayers.TRACK_BED]:
		lines.look_at_part(seen_part)
		guideways.look_at_part(seen_part)
