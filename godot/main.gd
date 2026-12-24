extends Node3D
## A small piece of the layout on the game's hex grid: meadow, a wood, a town of three cells, a
## station and a train, lit by the game's sun and seen from its angle, 30 degrees down.

const CELL := 73.0
const R := CELL / sqrt(3.0)
const ROW := 1.5 * R
const COLS := 9
const ROWS := 6
const SUN := Vector3(-0.62, 0.80, 0.34)
const TOWN := [
	Vector2i(3, 1), Vector2i(4, 1), Vector2i(5, 1),
	Vector2i(3, 2), Vector2i(4, 2), Vector2i(5, 2), Vector2i(6, 2),
	Vector2i(3, 3), Vector2i(4, 3), Vector2i(5, 3),
]
const STATION_CELL := Vector2i(4, 4)
const FIELD_CELLS := [Vector2i(1, 2), Vector2i(2, 2), Vector2i(1, 3), Vector2i(2, 3)]
const FARMYARD_CELL := Vector2i(2, 2)
const WORKS_CELL := Vector2i(3, 5)
const BAKERY_SIXTH := [Vector2i(4, 3), 2]
## The same piece of layout on squares, seen from a corner (the map turned 45 degrees under the
## fixed camera). A big square is a cell, as a hex is in the game, big enough for the largest works;
## it is cut into small squares, a slot each. `--slot=9`: slots of 9 m, 8 x 8 to a cell of 72 m, a
## house to a slot and a slot to every track. `--slot=5`: slots of 5 m, 15 x 15 to a cell of 75 m,
## a house on 2 x 2 and track on three slots and one more for every further track.
const MAP_CELLS := Vector2(10, 6)
const CURVE := 60.0
const MAP_CENTRE := Vector3(328.0, 0.0, 190.0)
const TRACKS_APART := 5.0
const LAYOUT_ROW := 7
var slot := 9.0
var per_cell := 8
var cm := 72.0

var rng := RandomNumberGenerator.new()
var height_noise := FastNoiseLite.new()
var wood_noise := FastNoiseLite.new()
var flat_mask := {}
var track_points: PackedVector3Array = []
var shot := ""
var out_path := ""
var cam: Camera3D
var dragging := false
var want_size := 70.0
var want_position := Vector3.ZERO
var off := PackedStringArray()
var bench := false
var squares := false
## Where the camera looks from: turned `view_yaw` about the vertical and `view_pitch` down. The game's
## view is 30 degrees down looking north; `--iso` turns it 45 degrees and tilts it to the true
## isometric angle, atan(1 / sqrt(2)), about 35.3 degrees, so the sun turns with it. Squares are laid
## out turned 45 degrees already, so for them it only tilts.
var view_yaw := 0.0
var iso := false
var yaw_given := false
## `--persp=N` swaps the parallel view for a lens of N degrees, so what lies further off looks
## smaller; the zoom then moves the camera nearer or further rather than widening the view.
var persp_fov := 0.0
var persp_ground := Vector3.ZERO
var view_pitch := deg_to_rad(30.0)
var station_at := Vector3.ZERO
var station_yaw := 0.0
var track_cells := {}
## `--layout=file.json`: homes, farms and works laid out after a piece of a real map of the game in
## 1850 (cell by cell, what stands in it, its land), in place of the hand-made town and track.
var layout := {}
var map_cols := COLS
var map_rows := ROWS
var flat_cells: Array = []
var occupied := {}
var forest := {}
const River := preload("res://river.gd")
## How far from the middle of the river the 4 m squares near it lie.
var water_mask := {}
var river: Curve3D = null
var town_cells: Array = TOWN
var town_centre := Vector3.ZERO
var layout_path := ""
var stops: Array = []
var layout_tracks: Array[Curve3D] = []
## `--train=eng_general,tnd_general,car_us_coach` stands one train of these models alone on the open line
## for `--shot=train`, `--size=METRES` tall in the picture; `--flip` turns it round to show its other side.
var train_names := PackedStringArray()
## The trains run in the open window (trains.gd). `--time=SECONDS` takes a picture so long after they set off, and with
## `--bench` or `--write-movie` they run on from there; a picture without it has them standing at the stations.
const Trains := preload("res://trains.gd")
var train_time := -1.0
var moving: Trains = null
var semaphores: Node3D = null
## Which set of trains runs, `--trains=N`: there are more engines than the line has room for (train_sets.gd).
const TrainSets := preload("res://train_sets.gd")
var train_set := TrainSets.TODAY
var train_flipped := false
var train_size := 16.0
var train_at := Vector3.ZERO
## A train model's second mesh, `fine`, its bands, rivets, gauges and thin pipes, shows only while a metre is
## at least this many pixels, up to 45 metres on a picture 1080 pixels tall: 5 cm are then a pixel, and what is
## thinner than one breaks into dots.
const FINE_SIZE := 24.0
var fine_shown := true
## How finely the picture is drawn: as the player picks, or as `--quality=high`, `medium`, `low` or `auto` says. Pictures and timings of a `--shot` are
## high unless told. `--fps=N` is how many frames a second it keeps to when left to itself, `--scale3d=N` draws that part of the lines instead.
var quality := preload("res://quality.gd").new()
var scaled := false
## At those zooms the picture is smoothed four times over as well, or thin rods and lines break into steps; further off
## there is far more on it and SMAA is enough. `--msaa` and `--off=msaa` set one smoothing for every zoom.
var smooth_by_zoom := true
## Buildings and vehicles are drawn whole at every zoom: the simplified meshes the importer makes leave out thin
## roofs and sheets, and with a camera standing this far off the shadows come from the simplest of them.
const WHOLE := 100.0
## How far the camera stands from the ground it looks at. It sees nothing higher than the usual height, but for
## the towers standing in its picture.
const CAM_BACK := 1400.0
const USUAL_HEIGHT := 30.0
var towers: Array[AABB] = []
## Vehicles stand buffer to buffer, so how long one is counts only below this height, in metres: higher up a cab's
## roof may hang over the tender.
const BUFFERS := 1.3
var ends := {}
## Where on the main line, in cells, one train stands alone to be looked at: open meadow on both sides.
const TRAIN_VIEW := 10.35
## The bridge that carries the main line over the river: its middle in cells along the line, and in metres how long each of
## its ramps is, how long it is between them and how high it carries the track. `blender/bridges.py` has the same numbers.
const BRIDGE_AT := 5.575
const BRIDGE_RAMP := 72.0
const BRIDGE_LEVEL := 39.6
const BRIDGE_HIGH := 10.0
## How high over the line the top of its deck lies.
const BRIDGE_DECK := 0.17
## Which bridge stands there, `--bridge=NAME`, and how far from its middle the track lies on ballast again: past the walls
## of an open deck.
const BRIDGE_FILL := {"stone": 0.0, "concrete": 0.0, "steel": 72.0, "wood": 76.0}
var bridge := "stone"
var meshes := {}
var seen := preload("res://seen.gd").new()
var meadow := preload("res://meadow.gd").new()
## Where track is raised, but not so high that a bush could stand under it.
var low_bridges: PackedVector2Array = []
var sq_cells := MAP_CELLS
var sq_centre := MAP_CENTRE
var ground_lo := Vector2(-320.0, -420.0)
var ground_hi := Vector2.ZERO
var wood_z_hi := 0.0


func _ready() -> void:
	rng.seed = 7
	height_noise.seed = 3
	height_noise.frequency = 0.012
	wood_noise.seed = 11
	wood_noise.frequency = 0.02
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			shot = arg.substr(7)
		elif arg.begins_with("--out="):
			out_path = arg.substr(6)
		elif arg.begins_with("--scale3d="):
			get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
			get_viewport().scaling_3d_scale = float(arg.substr(10))
			scaled = true
		elif arg.begins_with("--quality="):
			quality.picked = arg.substr(10)
		elif arg.begins_with("--fps="):
			quality.aim = float(arg.substr(6))
		elif arg.begins_with("--msaa="):
			get_viewport().msaa_3d = int(arg.substr(7)) as Viewport.MSAA
			smooth_by_zoom = false
		elif arg == "--squares":
			squares = true
		elif arg == "--iso":
			iso = true
			view_pitch = atan(1.0 / sqrt(2.0))
		elif arg.begins_with("--persp="):
			persp_fov = float(arg.substr(8))
		elif arg.begins_with("--yaw="):
			yaw_given = true
			view_yaw = deg_to_rad(float(arg.substr(6)))
		elif arg.begins_with("--slot="):
			slot = float(arg.substr(7))
			per_cell = 8 if slot > 6.0 else 15
			cm = slot * per_cell
		elif arg.begins_with("--layout="):
			layout_path = arg.substr(9)
		elif arg.begins_with("--train="):
			train_names = arg.substr(8).split(",")
		elif arg.begins_with("--trains="):
			train_set = int(arg.substr(9))
		elif arg == "--flip":
			train_flipped = true
		elif arg.begins_with("--size="):
			train_size = float(arg.substr(7))
		elif arg.begins_with("--time="):
			train_time = float(arg.substr(7))
		elif arg.begins_with("--bridge="):
			bridge = arg.substr(9)
		elif arg == "--bench":
			bench = true
		elif arg.begins_with("--off="):
			off = arg.substr(6).split(",")
			if "msaa" in off:
				smooth_by_zoom = false
	if iso and not squares and not yaw_given:
		view_yaw = deg_to_rad(45.0)
	seen.look(Vector3.ZERO if persp_fov > 0.0 or "seen" in off else view_back(), sun_way())
	if layout_path != "":
		_load_layout(layout_path)
	ground_hi = Vector2(CELL * map_cols + 320.0, ROW * map_rows + 420.0)
	wood_z_hi = ROW * map_rows + 30.0
	if squares and not layout.is_empty():
		var lo := Vector2(INF, INF)
		var hi := -lo
		for q: Vector2 in [Vector2.ZERO, Vector2(map_cols, 0), Vector2(0, map_rows), Vector2(map_cols, map_rows)]:
			var w := _sq_world(q * cm)
			lo = Vector2(minf(lo.x, w.x), minf(lo.y, w.z))
			hi = Vector2(maxf(hi.x, w.x), maxf(hi.y, w.z))
		ground_lo = lo - Vector2(220, 260)
		ground_hi = hi + Vector2(220, 300)
		wood_z_hi = hi.y + 100.0
	_environment()
	var lines: Array[Curve3D] = []
	if layout.is_empty():
		lines = _fine_lines() if squares else _hex_lines()
	elif not "rail" in off:
		lines = _layout_lines()
		var cut := _cut_cells(lines)
		if squares:
			stops = _layout_stops(lines)
			lines.append_array(Trains.crossovers(lines, stops, _stop_box))
			for stop: Array in stops:
				for c: Vector2i in _stop_cells(stop):
					cut[c] = true
		_load_layout(layout_path, cut)
	for path in lines:
		for p in path.get_baked_points():
			track_points.append(p)
			for i in range(int(floor(p.x / 2.0)) - 2, int(floor(p.x / 2.0)) + 3):
				for j in range(int(floor(p.z / 2.0)) - 2, int(floor(p.z / 2.0)) + 3):
					track_cells[Vector2i(i, j)] = true
	if not layout.is_empty() and not lines.is_empty():
		if squares:
			station_yaw = stops[0][2]
			station_at = stops[0][1]
		else:
			station_at = Vector3(CELL * 7.6, 0, ROW * LAYOUT_ROW - 0.5 * TRACKS_APART)
	elif not layout.is_empty():
		station_at = town_centre
	elif squares:
		station_yaw = _yaw_of(_sq_world(Vector2(10, 0)) - _sq_world(Vector2.ZERO))
		station_at = _sq_world(Vector2(5.5 * cm, _main_mid() - 1.5 * TRACKS_APART))
	else:
		station_at = cell_centre(STATION_CELL) + Vector3(0, 0, -7.5)
	_mark_flat()
	if not layout.is_empty():
		_water()
	var bare := _no_grass(lines)
	_ground(bare)
	if river != null:
		var stream := River.new()
		add_child(stream)
		stream.lay(river, meadow, bare, Rect2(ground_lo, ground_hi - ground_lo))
	if "roads" in off:
		pass
	elif squares and not layout.is_empty():
		_layout_sq_roads()
	elif squares:
		_fine_roads()
	else:
		_roads()
	var track := preload("res://track.gd").new()
	add_child(track)
	track.lay(lines, sun_way())
	if _bridged():
		_build_bridge(track)
	meadow.clothe(track.stuff.ballast)
	if squares and not layout.is_empty():
		_layout_sq_town()
		_layout_farms()
		var districts := preload("res://districts.gd").new()
		add_child(districts)
		districts.stand(self, layout_path)
		for stop: Array in stops:
			_place(stop[0], stop[1] + Basis(Vector3.UP, stop[2]) * Vector3(0, 0, -7.6), stop[2])
		if not lines.is_empty():
			_run_trains(track, lines)
	elif squares:
		_fine_town()
		_place("station_1850", station_at + Basis(Vector3.UP, station_yaw) * Vector3(0, 0, -7.6), station_yaw)
	elif not layout.is_empty():
		_town()
		_layout_farms()
		if not lines.is_empty():
			_station(lines[0])
	else:
		_town()
		_station(lines[0])
		_hex_farm()
		var works := cell_centre(WORKS_CELL)
		_place("factory", works + Vector3(0, 0, -2), deg_to_rad(-30.0))
	seen.build()
	if not "trees" in off:
		await _wood()
		_bushes()
	if "tufts" in off:
		meadow.cards_on = false
	if "treeshadow" in off:
		for n in get_children():
			if n is MultiMeshInstance3D:
				n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if "shadows" in off:
		for n in get_children():
			if n is DirectionalLight3D:
				n.shadow_enabled = false
	if "ssil" in off or "post" in off:
		for n in get_children():
			if n is WorldEnvironment:
				n.environment.ssil_enabled = false
				if "post" in off:
					n.environment.ssao_enabled = false
	if layout.is_empty() or (not lines.is_empty() and not squares):
		_train()
	_camera()
	if not "window" in off:
		_window()
	if shot == "" and not scaled:
		add_child(preload("res://quality_panel.gd").new(quality))
	if shot == "" and moving != null:
		add_child(TrainSets.new(self, _run_trains.bind(track, lines)))
	if bench:
		_bench()
	elif shot != "" and not OS.has_feature("movie"):
		_capture()
	print("instances ", _count_instances(), " window ", get_viewport().get_visible_rect().size, " screen scale ", DisplayServer.screen_get_scale())


func _count_instances() -> int:
	var n := 0
	var tris := 0
	for c in get_children():
		if c is MultiMeshInstance3D:
			n += c.multimesh.instance_count
			var m: Mesh = c.multimesh.mesh
			var t := 0
			for sidx in m.get_surface_count():
				var arr := m.surface_get_arrays(sidx)
				t += (arr[Mesh.ARRAY_INDEX].size() if arr[Mesh.ARRAY_INDEX] != null else arr[Mesh.ARRAY_VERTEX].size()) / 3
			tris += t * c.multimesh.instance_count
	print("triangles in instances ", tris)
	return n


func view_back() -> Vector3:
	return Basis(Vector3.UP, view_yaw) * Vector3(0, sin(view_pitch), cos(view_pitch))


func view_up() -> Vector3:
	return Basis(Vector3.UP, view_yaw) * Vector3(0, cos(view_pitch), -sin(view_pitch))


func view_right() -> Vector3:
	return Basis(Vector3.UP, view_yaw) * Vector3.RIGHT


func sun_way() -> Vector3:
	return Basis(Vector3.UP, view_yaw) * SUN.normalized()


func ybasis(yaw: float, scale: Vector3) -> Basis:
	return Basis(Vector3.UP, yaw) * Basis.from_scale(scale)


func cell_centre(c: Vector2i) -> Vector3:
	return Vector3(CELL * (c.x + 0.5 * (c.y & 1)), 0.0, ROW * c.y)


func corner(c: Vector2i, k: int) -> Vector3:
	var a := deg_to_rad(60.0 * k - 30.0)
	return cell_centre(c) + Vector3(cos(a) * R, 0.0, sin(a) * R)


func cell_of(p: Vector3) -> Vector2i:
	var best := Vector2i.ZERO
	var best_d := INF
	var row := int(round(p.z / ROW))
	for j in range(row - 1, row + 2):
		for i in range(int(p.x / CELL) - 1, int(p.x / CELL) + 2):
			var d := cell_centre(Vector2i(i, j)).distance_squared_to(Vector3(p.x, 0, p.z))
			if d < best_d:
				best_d = d
				best = Vector2i(i, j)
	return best


func ground_height(x: float, z: float) -> float:
	var h := height_noise.get_noise_2d(x, z) * 0.9 + height_noise.get_noise_2d(x * 3.1, z * 3.1) * 0.15
	var key := Vector2i(floori(x / 4.0), floori(z / 4.0))
	var flat: float = flat_mask.get(key, 0.0)
	h *= 1.0 - flat
	if water_mask.has(key):
		var p := Vector3(x, 0.0, z)
		h += River.bed(river.get_closest_point(p).distance_to(p))
	return h


func _environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.62, 0.7, 0.78)
	var sky := Sky.new()
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.55, 0.68, 0.85)
	sky_mat.sky_horizon_color = Color(0.82, 0.85, 0.86)
	sky_mat.ground_bottom_color = Color(0.35, 0.38, 0.28)
	sky_mat.ground_horizon_color = Color(0.7, 0.72, 0.66)
	sky.sky_material = sky_mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.05
	env.ssao_enabled = true
	env.ssao_radius = 2.5
	env.ssao_intensity = 2.2
	env.ssao_power = 1.4
	env.ssao_detail = 0.8
	env.ssil_enabled = false
	env.ssil_radius = 4.0
	env.ssil_intensity = 0.6
	env.glow_enabled = true
	env.glow_intensity = 0.25
	env.glow_bloom = 0.04
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.92
	env.adjustment_contrast = 1.04
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.96, 0.9)
	sun.shadow_enabled = true
	sun.shadow_blur = 0.8
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.0
	if persp_fov > 0.0:
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		sun.directional_shadow_max_distance = 1700.0 if shot == "far" else 520.0
		if not layout.is_empty():
			sun.directional_shadow_max_distance = 3000.0 if shot == "far" else 1500.0
	else:
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		sun.directional_shadow_fade_start = 1.0
	add_child(sun)
	sun.look_at_from_position(sun_way() * 100.0, Vector3.ZERO, Vector3.UP)


## Quadruple main line along the station, tracks 5 m apart, a double branch off its upper two
## tracks leaving at 60 degrees to the north-east and a single siding off its lowest track down into
## the works' yard, every bend on an arc of CURVE metres.
func _hex_lines() -> Array[Curve3D]:
	var z0 := cell_centre(STATION_CELL).z
	var lines: Array[Curve3D] = []
	for k in 4:
		lines.append(_round_line([Vector2(-340, z0 - 7.5 + 5.0 * k), Vector2(CELL * map_cols + 340, z0 - 7.5 + 5.0 * k)], 0.0, false))
	var up := Vector2(0.5, -0.866)
	var start := Vector2(430, z0 - 2.5)
	var bend := Vector2(500, z0 - 2.5)
	var branch := [start, bend, bend + up * 500.0]
	lines.append(_round_line(branch, 0.0, false))
	lines.append(_round_line(branch, -5.0, false))
	var down := Vector2(-0.5, 0.866)
	var s0 := Vector2(470, z0 + 7.5)
	var s1 := Vector2(420, z0 + 7.5)
	var s2 := s1 + down * 80.0
	lines.append(_round_line([s0, s1, s2, Vector2(200, s2.y)], 0.0, false))
	return lines


func _mark_flat() -> void:
	for p in track_points:
		var ci := int(p.x / 4.0)
		var cj := int(p.z / 4.0)
		for i in range(ci - 5, ci + 6):
			for j in range(cj - 5, cj + 6):
				var d := Vector2(i * 4.0 + 2.0 - p.x, j * 4.0 + 2.0 - p.z).length()
				var f := clampf(1.0 - (d - 8.0) / 12.0, 0.0, 1.0)
				var key := Vector2i(i, j)
				flat_mask[key] = maxf(flat_mask.get(key, 0.0), f)
	if squares and not layout.is_empty():
		for c: Vector2i in flat_cells:
			var lo := Vector2(c) * cm
			var hi := lo + Vector2(cm, cm)
			var w := _sq_world((lo + hi) / 2.0)
			var reach := cm * 0.75 + 30.0
			for i in range(int((w.x - reach) / 4.0), int((w.x + reach) / 4.0) + 1):
				for j in range(int((w.z - reach) / 4.0), int((w.z + reach) / 4.0) + 1):
					var q := _sq_local(Vector3(i * 4.0 + 2.0, 0, j * 4.0 + 2.0))
					var f := clampf(1.0 - q.clamp(lo, hi).distance_to(q) / 15.0 + slot * 1.5 / 15.0, 0.0, 1.0)
					if f > 0.0:
						var key := Vector2i(i, j)
						flat_mask[key] = maxf(flat_mask.get(key, 0.0), f)
		return
	if squares:
		for i in range(-100, 260):
			for j in range(-120, 220):
				var q := _sq_local(Vector3(i * 4.0 + 2.0, 0, j * 4.0 + 2.0))
				var best := INF
				for r: Array in _areas():
					var lo := Vector2(r[0], r[1]) * cm
					var hi := Vector2(r[2], r[3]) * cm
					best = minf(best, q.clamp(lo, hi).distance_to(q))
				var f := clampf(1.0 - best / 15.0, 0.0, 1.0)
				if f > 0.0:
					var key := Vector2i(i, j)
					flat_mask[key] = maxf(flat_mask.get(key, 0.0), f)
		return
	for c in _flat_cells():
		var centre := cell_centre(c)
		for i in range(int((centre.x - R) / 4.0) - 2, int((centre.x + R) / 4.0) + 3):
			for j in range(int((centre.z - R) / 4.0) - 2, int((centre.z + R) / 4.0) + 3):
				var d := Vector2(i * 4.0 + 2.0 - centre.x, j * 4.0 + 2.0 - centre.z).length()
				var f := clampf(1.0 - (d - R) / 15.0, 0.0, 1.0)
				var key := Vector2i(i, j)
				flat_mask[key] = maxf(flat_mask.get(key, 0.0), f)


func _ground(bare: Array) -> ShaderMaterial:
	var grid := {}
	if squares:
		grid = {"grid_on": not "grid" in off, "grid_centre": Vector2(sq_centre.x, sq_centre.z), "half_extent": sq_cells * cm / 2.0, "small_size": slot, "big_size": cm}
	var short: Array = town_cells.duplicate() if squares and not layout.is_empty() else []
	for c: Vector2i in layout:
		if squares and not layout[c].b.is_empty() and layout[c].b[0][0] in ["orchard", "district"]:
			short.append(c)
	add_child(meadow)
	meadow.sun = sun_way()
	return meadow.lay(ground_lo, ground_hi, ground_height, view_yaw, view_pitch, bare, grid, short)


## What no grass grows on, for the meadow: the track, the river, and on squares the streets, the stations, the farmyards,
## the fields and the ground under the bridge, where it would come out through the piers and walls.
func _no_grass(lines: Array[Curve3D]) -> Array:
	var keep := []
	for line in lines:
		var low := PackedVector2Array()
		for p in line.get_baked_points():
			if p.y < 1.8:
				low.append(Vector2(p.x, p.z))
				continue
			if p.y < 6.0:
				low_bridges.append(Vector2(p.x, p.z))
			if low.size() > 1:
				keep.append([low, 2.3])
			low = PackedVector2Array()
		if low.size() > 1:
			keep.append([low, 2.3])
	if river != null:
		var middle := PackedVector2Array()
		for p in river.get_baked_points():
			middle.append(Vector2(p.x, p.z))
		keep.append([middle, River.MEADOW])
	if not squares or layout.is_empty():
		return keep
	var box := func(from: Vector2, to: Vector2) -> Array:
		var middle := _sq_world((from + to) / 2.0)
		return [Vector2(middle.x, middle.z), (to - from) / 2.0, -PI / 4.0]
	if _bridged():
		var under := Vector2(BRIDGE_AT, LAYOUT_ROW + 0.5) * cm
		var half := Vector2(BRIDGE_LEVEL / 2.0 + BRIDGE_RAMP + 0.3, 5.9)
		keep.append(box.call(under - half, under + half))
	var h := slot / 2.0
	var done := {}
	for c: Vector2i in town_cells:
		for e: Array in [[c, Vector2i(1, 0)], [c + Vector2i(0, 1), Vector2i(1, 0)], [c, Vector2i(0, 1)], [c + Vector2i(1, 0), Vector2i(0, 1)]]:
			if done.has(e):
				continue
			done[e] = true
			var along := Vector2(e[1])
			var side := Vector2(along.y, along.x) * h
			var a := Vector2(e[0]) * cm + Vector2(h, h)
			var b := a + along * cm
			var wet_a := _to_shore(a, b)
			var wet_b := _to_shore(b, a)
			var from := a + along * (wet_a if wet_a > 0.0 else -h)
			var to := b - along * (wet_b if wet_b > 0.0 else -h)
			if along.dot(to - from) > 0.0:
				keep.append(box.call(from - side, to + side))
	for c: Vector2i in layout:
		if town_cells.has(c) or layout[c].b.is_empty():
			continue
		if layout[c].b[0][0] == "district":
			keep.append(box.call(Vector2(c) * cm, Vector2(c) * cm + Vector2(cm + slot, cm + slot)))
			continue
		var yard := Vector2(c) * cm + Vector2(0.0, slot)
		keep.append(box.call(yard + Vector2(3.0, 1.0), yard + Vector2(cm - 3.0, 17.0)))
		if layout[c].b[0][0] != "chicken_farm":
			keep.append(box.call(yard + Vector2(2.0, 18.5), Vector2(c) * cm + Vector2(cm - 2.0, cm - 2.0)))
	for stop: Array in stops:
		var room := _stop_box(stop)
		var middle: Vector3 = stop[1] + Basis(Vector3.UP, stop[2]) * (room.get_center() + Vector3(0, 0, -7.6))
		keep.append([Vector2(middle.x, middle.z), Vector2(room.size.x, room.size.z) / 2.0, -stop[2]])
	return keep


func _strip(st: SurfaceTool, a: Vector3, b: Vector3, width: float, lift: float, uv_scale := 1.0) -> void:
	var along := (b - a).normalized()
	var side := along.cross(Vector3.UP).normalized() * width / 2.0
	var length := a.distance_to(b)
	var quad := [a - side, a + side, b + side, b - side]
	var uvs := [Vector2(0, 0), Vector2(0, width), Vector2(length, width), Vector2(length, 0)]
	for k in [0, 2, 1, 0, 3, 2]:
		var v: Vector3 = quad[k]
		st.set_normal(Vector3.UP)
		st.set_uv(uvs[k] * uv_scale)
		st.add_vertex(Vector3(v.x, lift, v.z))


func _roads() -> void:
	var edges := {}
	var corners := {}
	for c in town_cells:
		for k in 6:
			var a := corner(c, k)
			var b := corner(c, (k + 1) % 6)
			var key := [Vector2i(round(a.x * 10), round(a.z * 10)), Vector2i(round(b.x * 10), round(b.z * 10))]
			key.sort()
			edges[str(key)] = [a, b]
			corners[Vector2i(round(a.x * 10), round(a.z * 10))] = a
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var kerbs := SurfaceTool.new()
	kerbs.begin(Mesh.PRIMITIVE_TRIANGLES)
	for pair in edges.values():
		var a: Vector3 = pair[0]
		var b: Vector3 = pair[1]
		var along := (b - a).normalized()
		_strip(st, a - along * 1.2, b + along * 1.2, 5.0, 0.06)
		var side := along.cross(Vector3.UP).normalized()
		for s: float in [-1.0, 1.0]:
			_strip(kerbs, a + side * s * 2.6 + along * 1.6, b + side * s * 2.6 - along * 1.6, 0.3, 0.12)
	st.generate_tangents()
	var road := MeshInstance3D.new()
	road.mesh = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/road.gdshader")
	road.material_override = mat
	add_child(road)
	var kerb := MeshInstance3D.new()
	kerb.mesh = kerbs.commit()
	var kmat := StandardMaterial3D.new()
	kmat.albedo_color = Color(0.72, 0.7, 0.66)
	kmat.roughness = 0.9
	kmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	kerb.material_override = kmat
	add_child(kerb)


func _multimesh(mesh: Mesh, transforms: Array, colours: Array = []) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not colours.is_empty()
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in transforms.size():
		mm.set_instance_transform(i, transforms[i])
		if mm.use_colors:
			mm.set_instance_color(i, colours[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	add_child(mmi)


func _model_mesh(name: String, part := "") -> Mesh:
	var key := name + part
	if meshes.has(key):
		return meshes[key]
	if not ResourceLoader.exists("res://models/%s.glb" % name):
		meshes[key] = Wagons.mesh(name, "body" if part.is_empty() else part)
		return meshes[key]
	var scene: PackedScene = load("res://models/%s.glb" % name)
	var node := scene.instantiate()
	var found := _find_mesh(node, Transform3D.IDENTITY, part)
	node.free()
	var mesh: Mesh = found[0]
	var xform: Transform3D = found[1]
	if mesh != null and not xform.is_equal_approx(Transform3D.IDENTITY):
		var baked := ArrayMesh.new()
		for i in mesh.get_surface_count():
			var st := SurfaceTool.new()
			st.append_from(mesh, i, xform)
			st.set_material(mesh.surface_get_material(i))
			st.commit(baked)
		mesh = baked
	meshes[key] = mesh
	return mesh


## The first mesh in a model's scene but `fine`, or the one of a name, with where its node puts it, so the mesh
## is baked where the exporter left it and every model stands on its own origin.
func _find_mesh(node: Node, parent: Transform3D, part := "") -> Array:
	var here: Transform3D = parent * (node as Node3D).transform if node is Node3D else parent
	if node is MeshInstance3D and (node.name == part or part == "" and node.name != "fine"):
		return [node.mesh, here]
	for child in node.get_children():
		var m: Array = _find_mesh(child, here, part)
		if m[0] != null:
			return m
	return [null, here]


func _place(name: String, at: Vector3, yaw: float, scale := 1.0) -> void:
	_stand(name, Transform3D(ybasis(yaw, Vector3.ONE * scale), at))


## One building or vehicle standing in the scene, with its `fine` mesh, if it has one, for up close. Of a building that faces one of the
## four ways of the map only what the camera or the sun can see is drawn (seen.gd).
func _stand(name: String, where: Transform3D) -> void:
	var mesh := _model_mesh(name)
	if mesh == null:
		return
	var box: AABB = where * mesh.get_aabb()
	if box.end.y > USUAL_HEIGHT:
		towers.append(box)
	var fine := _model_mesh(name, "fine")
	var parts: Array[Mesh] = seen.model(name, where, mesh, fine)
	if parts.is_empty():
		_stand_mesh(mesh, where, GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
	else:
		_stand_mesh(parts[0], where, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
		_stand_mesh(parts[1], where, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	if fine != null:
		_stand_mesh(fine if parts.is_empty() else parts[2], where, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF).add_to_group("fine")


func _stand_mesh(mesh: Mesh, where: Transform3D, casting: GeometryInstance3D.ShadowCastingSetting) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.lod_bias = WHOLE
	mi.cast_shadow = casting
	add_child(mi)
	mi.transform = where
	return mi


## The kinds a home is drawn in, `home_house`, `home_house_2` and on, or the old model while there is none.
func _kinds(name: String, old: String) -> Array[String]:
	var kinds: Array[String] = []
	var next := name
	while _model_mesh(next) != null:
		kinds.append(next)
		next = "%s_%d" % [name, kinds.size() + 1]
	if kinds.is_empty():
		kinds.append(old)
	return kinds


func _town() -> void:
	var yaw := deg_to_rad(-30.0)
	var fence_posts: Array[Transform3D] = []
	var fence_rails: Array[Transform3D] = []
	var beds: Array[Transform3D] = []
	var fruit: Array[Transform3D] = []
	var hedges: Array[Transform3D] = []
	var sheds: Array[Transform3D] = []
	var plan := {}
	if layout.is_empty():
		for c in TOWN:
			var sixths := []
			var garden := rng.randi() % 6
			for k in 6:
				sixths.append("garden" if k == garden else ("townhouse" if rng.randf() < 0.35 else "cottage"))
			plan[c] = sixths
		plan[BAKERY_SIXTH[0]][BAKERY_SIXTH[1]] = "bakery"
	else:
		plan = _layout_plan()
	for c in town_cells:
		var centre := cell_centre(c)
		for k in 6:
			var a := deg_to_rad(60.0 * k)
			var out := Vector3(cos(a), 0, sin(a))
			var what: String = plan[c][k]
			if what == "":
				continue
			if what == "half":
				_place("factory", centre + Vector3(cos(a + PI / 3.0), 0, sin(a + PI / 3.0)) * 17.0, yaw)
				continue
			if what == "pair":
				_place("bakery", centre + Vector3(cos(a + PI / 6.0), 0, sin(a + PI / 6.0)) * 21.0, yaw, 1.25)
				continue
			if what == "whole":
				_place("factory", centre, yaw, 1.3)
				continue
			if what == "garden":
				var e0 := corner(c, k)
				var e1 := corner(c, (k + 1) % 6)
				var inset0 := e0.lerp(centre, 0.12)
				var inset1 := e1.lerp(centre, 0.12)
				var mid := centre.lerp((inset0 + inset1) / 2.0, 0.62)
				var n := int(inset0.distance_to(inset1) / 0.9)
				var along := (inset1 - inset0).normalized()
				var fyaw := atan2(-along.z, along.x)
				for i in (0 if "roads" in off else n + 1):
					var p := inset0.lerp(inset1, float(i) / n)
					fence_posts.append(Transform3D(ybasis(fyaw, Vector3(0.08, 1.0, 0.08)), p + Vector3.UP * 0.5))
				for h: float in ([] if "roads" in off else [0.35, 0.8]):
					var m := (inset0 + inset1) / 2.0 + Vector3.UP * h
					fence_rails.append(Transform3D(ybasis(fyaw, Vector3(inset0.distance_to(inset1), 0.07, 0.04)), m))
				for b in (0 if not layout.is_empty() else 4):
					var off := (b - 1.5) * 2.4
					beds.append(Transform3D(ybasis(fyaw, Vector3(9.0, 0.18, 1.4)), mid + along * 0.0 + (centre - mid).normalized() * off + Vector3.UP * 0.08))
				for t in 3:
					var p := mid + along * (t - 1) * 6.0 + (mid - centre).normalized() * 6.0
					fruit.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * 0.45), p))
			else:
				var at := centre + out * 19.0
				_place(what, at, yaw)
				if what != "bakery":
					_plot(at, yaw, hedges, fruit, sheds)
	var post := BoxMesh.new()
	var white := StandardMaterial3D.new()
	white.albedo_color = Color(0.93, 0.92, 0.88)
	white.roughness = 0.8
	post.material = white
	_multimesh(post, fence_posts)
	var rail := BoxMesh.new()
	rail.material = white
	_multimesh(rail, fence_rails)
	var bed := BoxMesh.new()
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(0.33, 0.24, 0.17)
	soil.roughness = 1.0
	bed.material = soil
	_multimesh(bed, beds)
	_multimesh(_model_mesh("broadleaf_3"), fruit)
	_multimesh(_model_mesh("broadleaf_1"), hedges)
	var shed := BoxMesh.new()
	var planks := StandardMaterial3D.new()
	planks.albedo_color = Color(0.36, 0.27, 0.2)
	planks.roughness = 1.0
	shed.material = planks
	_multimesh(shed, sheds)


func _plot(at: Vector3, yaw: float, hedges: Array[Transform3D], fruit: Array[Transform3D], sheds: Array[Transform3D]) -> void:
	var b := Basis(Vector3.UP, yaw)
	var across := b.x
	var back := -b.z
	var corners := [-across * 8.0 + back * 2.0, across * 8.0 + back * 2.0, across * 8.0 + back * 12.0, -across * 8.0 + back * 12.0]
	for k in [0, 1, 2]:
		var p0: Vector3 = at + corners[(k + 3) % 4]
		var p1: Vector3 = at + corners[k]
		if k == 0:
			p0 = at + corners[0]
			p1 = at + corners[3]
		elif k == 1:
			p0 = at + corners[3]
			p1 = at + corners[2]
		else:
			p0 = at + corners[2]
			p1 = at + corners[1]
		var n := int(p0.distance_to(p1) / 1.1)
		for i in n + 1:
			var p := p0.lerp(p1, float(i) / n)
			var s := rng.randf_range(0.11, 0.14)
			hedges.append(Transform3D(ybasis(rng.randf() * TAU, Vector3(s, s * 0.85, s)), p + Vector3.DOWN * 0.3))
	for t in rng.randi_range(1, 3):
		var p := at + across * rng.randf_range(-5.5, 5.5) + back * rng.randf_range(7.0, 10.0)
		fruit.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.42, 0.55)), p))
	var shed_at := at + across * rng.randf_range(-5.0, 5.0) + back * 6.5 + Vector3.UP * 1.1
	sheds.append(Transform3D(b * Basis.from_scale(Vector3(3.0, 2.2, 2.2)), shed_at))


## A wheat field over four hexes in rows along the map, up to a few metres from each hex's edge,
## with the farmstead, a red barn, its silos and the farmhouse, in the top corner of one of them.
func _hex_farm() -> void:
	var soil_mat := StandardMaterial3D.new()
	soil_mat.albedo_color = Color(0.42, 0.33, 0.22)
	soil_mat.roughness = 1.0
	var rows: Array[Transform3D] = []
	var cols: Array[Color] = []
	for c in FIELD_CELLS:
		var centre := cell_centre(c)
		var hexagon := CylinderMesh.new()
		hexagon.top_radius = R - 2.0
		hexagon.bottom_radius = R - 2.0
		hexagon.height = 0.1
		hexagon.radial_segments = 6
		hexagon.rings = 1
		hexagon.material = soil_mat
		var mi := MeshInstance3D.new()
		mi.mesh = hexagon
		add_child(mi)
		mi.transform = Transform3D(Basis.IDENTITY, centre + Vector3.UP * 0.05)
		var top := -R + 4.0
		if c == FARMYARD_CELL:
			top = -R * 0.25
		var dz := top
		while dz < R - 4.0:
			var half := CELL / 2.0 if absf(dz) <= R / 2.0 else (R - absf(dz)) * sqrt(3.0)
			half -= 4.0
			if half > 1.0:
				rows.append(Transform3D(Basis.from_scale(Vector3(half * 2.0, 1.0, 0.55)), centre + Vector3(0, 0.5, dz)))
				var t := rng.randf_range(0.9, 1.08)
				cols.append(Color(0.52 * t, 0.38 * t, 0.11 * t))
			dz += 0.8
	var wheat := BoxMesh.new()
	var wheat_mat := StandardMaterial3D.new()
	wheat_mat.vertex_color_use_as_albedo = true
	wheat_mat.roughness = 1.0
	wheat.material = wheat_mat
	_multimesh(wheat, rows, cols)
	var yard := cell_centre(FARMYARD_CELL)
	var yaw := deg_to_rad(-30.0)
	_place("barn", yard + Vector3(4, 0, -R * 0.58), yaw)
	_place("cottage", yard + Vector3(-14, 0, -R * 0.45), yaw)


func _station(main_line: Curve3D) -> void:
	_place("station_1850", station_at + Vector3(0, 0, -7.6), 0.0)


func _near_track(p: Vector3, d: float) -> bool:
	var d2 := d * d
	for i in range(0, track_points.size(), 6):
		var q := track_points[i]
		if absf(q.x - p.x) < d and absf(q.z - p.z) < d and Vector2(q.x - p.x, q.z - p.z).length_squared() < d2:
			return true
	return false


func _in_town(p: Vector3, margin: float) -> bool:
	if not layout.is_empty():
		if water_mask.get(Vector2i(int(floor(p.x / 4.0)), int(floor(p.z / 4.0))), INF) < 16.0:
			return true
		if squares:
			var q := _sq_local(p) / cm
			var m := margin / cm
			for dq: Vector2 in [Vector2(-m, -m), Vector2(m, -m), Vector2(-m, m), Vector2(m, m)]:
				var at := q + dq
				if occupied.has(Vector2i(int(floor(at.x)), int(floor(at.y)))):
					return true
			return false
		var here := cell_of(p)
		if occupied.has(here):
			return true
		if margin > 0.0:
			for c: Vector2i in neighbours(here):
				if occupied.has(c) and cell_centre(c).distance_to(Vector3(p.x, 0, p.z)) < R + margin:
					return true
		return false
	if squares:
		var q := _sq_local(p) / cm
		for r: Array in _areas():
			var m := margin / cm
			if q.x > r[0] - m and q.y > r[1] - m and q.x < r[2] + m and q.y < r[3] + m:
				return true
		return false
	for c in TOWN + [STATION_CELL] + FIELD_CELLS + [WORKS_CELL]:
		if cell_centre(c).distance_to(Vector3(p.x, 0, p.z)) < R + margin:
			return true
	return false


func _wood() -> void:
	var broad := [_model_mesh("broadleaf_1"), _model_mesh("broadleaf_2"), _model_mesh("broadleaf_3")]
	var spr := [_model_mesh("spruce_1"), _model_mesh("spruce_2")]
	var groups := {}
	var x := ground_lo.x
	while x < ground_hi.x:
		var z := ground_lo.y
		while z < wood_z_hi:
			var px := x + rng.randf_range(-2.0, 2.0)
			var pz := z + rng.randf_range(-2.0, 2.0)
			var edge := wood_noise.get_noise_2d(px, pz) * 70.0
			var inside := (px + pz * 0.9) < 60.0 + edge or (px > 560.0 + edge and pz < 170.0 + edge * 0.5) or (pz > 300.0 + edge * 0.4 and px > 420.0 + edge) or (px < 180.0 + edge and pz > 290.0 + edge * 0.4)
			if squares:
				var q := _sq_local(Vector3(px, 0, pz)) / cm
				var e := edge / cm
				inside = (q.x > 8.4 + e and q.y < 3.0 + e * 0.5) or (q.y > 5.1 + e * 0.6 and q.x > 3.3 + e) or (q.x < 0.7 + e * 0.5 and q.y > 3.4 + e * 0.5)
			if not layout.is_empty():
				inside = forest.has(cell_at(Vector3(px + edge * 0.5, 0, pz + edge * 0.35)))
			var glade := wood_noise.get_noise_2d(px * 3.0 + 100.0, pz * 3.0) > 0.45
			var p := Vector3(px, 0, pz)
			if inside and not glade and not _near_track(p, 7.0) and not _in_town(p, 4.0):
				p.y = ground_height(px, pz) - 0.2
				var is_spruce := wood_noise.get_noise_2d(px * 0.5 + 400.0, pz * 0.5) > 0.05
				var mesh: Mesh = spr[rng.randi() % 2] if is_spruce else broad[rng.randi() % 3]
				var s := rng.randf_range(0.8, 1.15)
				var t := Transform3D(ybasis(rng.randf() * TAU, Vector3(s, s * rng.randf_range(0.9, 1.1), s)), p)
				if not groups.has(mesh):
					groups[mesh] = []
				groups[mesh].append(t)
			z += 6.2
		x += 6.2
	if "impostors" in off:
		for mesh in groups:
			_multimesh(mesh, groups[mesh])
		return
	var up_cam := view_up()
	var toward := view_back()
	var card_basis := Basis(view_right(), up_cam, toward)
	for mesh in groups:
		var card: Dictionary = await _impostor(mesh)
		var quad := QuadMesh.new()
		quad.size = Vector2(card.size, card.size)
		quad.material = card.material
		var ts: Array[Transform3D] = []
		for t: Transform3D in groups[mesh]:
			var s := t.basis.get_scale().x
			ts.append(Transform3D(card_basis * Basis.from_scale(Vector3.ONE * s), t.origin + card.centre * s))
		_multimesh(quad, ts)


## Renders a tree once, from the game's fixed angle and in the game's light, to a picture with a
## transparent background, so that a wood of thousands of trees is drawn as flat cards. The camera
## never turns, so the card is exactly what the model would show.
func _impostor(mesh: Mesh) -> Dictionary:
	var aabb := mesh.get_aabb()
	var centre := aabb.get_center()
	var size := maxf(aabb.size.y, maxf(aabb.size.x, aabb.size.z)) * 1.12
	var vp := SubViewport.new()
	vp.size = Vector2i(640, 640)
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.55, 0.68, 0.85)
	sky_mat.sky_horizon_color = Color(0.82, 0.85, 0.86)
	sky_mat.ground_bottom_color = Color(0.35, 0.38, 0.28)
	sky_mat.ground_horizon_color = Color(0.7, 0.72, 0.66)
	sky.sky_material = sky_mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.ssao_enabled = true
	env.ssao_radius = 2.5
	env.ssao_intensity = 2.2
	env.ssao_power = 1.4
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	vp.add_child(world_env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.96, 0.9)
	sun.shadow_enabled = true
	sun.light_angular_distance = 1.2
	sun.directional_shadow_max_distance = 80.0
	vp.add_child(sun)
	sun.look_at_from_position(sun_way() * 30.0, Vector3.ZERO, Vector3.UP)
	var model := MeshInstance3D.new()
	model.mesh = mesh
	vp.add_child(model)
	var shot_cam := Camera3D.new()
	shot_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	shot_cam.size = size
	shot_cam.near = 0.5
	shot_cam.far = 200.0
	vp.add_child(shot_cam)
	shot_cam.look_at_from_position(centre + view_back() * 60.0, centre, Vector3.UP)
	shot_cam.current = true
	for i in 4:
		await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.generate_mipmaps()
	vp.queue_free()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.5
	mat.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return {"size": size, "centre": centre, "material": mat}


func _bushes() -> void:
	meadow.plant(func(p: Vector2) -> bool:
		if _in_town(Vector3(p.x, 0, p.y), 3.0):
			return true
		for k in range(0, low_bridges.size(), 8):
			if low_bridges[k].distance_to(p) < 5.0:
				return true
		for off_by: Vector2 in [Vector2.ZERO, Vector2(5, 0), Vector2(-5, 0), Vector2(0, 6), Vector2(0, -4)]:
			var q := p + off_by
			var edge := wood_noise.get_noise_2d(q.x, q.y) * 70.0
			if forest.has(cell_at(Vector3(q.x + edge * 0.5, 0, q.y + edge * 0.35))):
				return true
		return false)


func _train() -> void:
	var along := Basis(Vector3.UP, station_yaw) * Vector3.RIGHT
	var parts := [["engine_1850", 7.4], ["tender_1850", 4.6], ["coach_1850", 6.6], ["coach_1850", 6.6], ["coach_1850", 6.6]]
	var x := 14.0
	for part in parts:
		var length: float = part[1]
		_place(part[0], station_at + along * (x - length / 2.0) + Vector3.UP * 0.47, station_yaw)
		x -= length + 0.3


func _camera() -> void:
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	var target := station_at + Vector3(0, 0, -30)
	cam.size = 70.0
	if shot == "far":
		target = _sq_world(Vector2(5.0, 2.7) * cm) if squares else Vector3(300.0, 0, 200.0)
		cam.size = 290.0 if squares else 320.0
	elif shot == "mid":
		cam.size = 140.0
	elif shot == "junction":
		target = Vector3(560, 0, 170)
		cam.size = 120.0
	elif shot == "field":
		target = cell_centre(Vector2i(2, 2)) + Vector3(0, 0, 20)
		cam.size = 110.0
	elif shot == "wood":
		target = Vector3(120, 0, 60)
		cam.size = 45.0
	elif shot == "train":
		target = station_at + Vector3(-2, 0, 0)
		cam.size = 22.0
	var back := view_back() * CAM_BACK
	if not layout.is_empty():
		target = station_at if shot not in ["far", "mid"] and not track_points.is_empty() else town_centre
		cam.size = {"far": 640.0, "mid": 300.0, "train": 34.0, "street": 70.0}.get(shot, 150.0)
		if shot == "train" and not train_names.is_empty():
			target = train_at
			cam.size = train_size
		elif shot == "street":
			target = town_centre
		elif shot.begins_with("stop") and stops.size() > int(shot.substr(4)):
			var stop: Array = stops[int(shot.substr(4))]
			target = stop[1]
			cam.size = 60.0 if stop[0] in ["station_l1", "station_l2"] else 95.0
		elif shot.begins_with("at="):
			var q := shot.substr(3).split(",")
			target = _sq_world(Vector2(float(q[0]), float(q[1])) * cm)
			cam.size = float(q[2]) if q.size() > 2 else 90.0
		if shot == "far":
			target = sq_centre if squares else Vector3(CELL * map_cols / 2.0, 0, ROW * map_rows / 2.0)
			if squares:
				cam.size = 780.0
	if persp_fov > 0.0:
		cam.projection = Camera3D.PROJECTION_PERSPECTIVE
		cam.fov = persp_fov
		cam.near = 1.0
		cam.far = 6000.0
		back = view_back() * _persp_distance(cam.size)
	add_child(cam)
	cam.look_at_from_position(target + back, target, Vector3.UP)
	cam.current = true
	persp_ground = target
	want_size = cam.size
	want_position = persp_ground if persp_fov > 0.0 else cam.position
	_fit_depth()
	if not scaled:
		if shot != "" and quality.picked == "":
			quality.picked = "high"
		add_child(quality)
	_show_fine()
	var layer := CanvasLayer.new()
	layer.layer = 1
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/edges.gdshader")
	rect.material = mat
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(rect)
	# the tools in the notes still ask for it by the name of the blur that it once was
	if not "tilt" in off:
		add_child(layer)
	if "msaa" in off:
		get_viewport().msaa_3d = Viewport.MSAA_DISABLED
		get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
	if "smaa" in off:
		get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	if "glow" in off:
		for n in get_children():
			if n is WorldEnvironment:
				n.environment.glow_enabled = false
				n.environment.adjustment_enabled = false
	if "ground" in off:
		var plain := Shader.new()
		plain.code = "shader_type spatial; void fragment() { ALBEDO = vec3(0.1, 0.17, 0.03); }"
		meadow.ground.shader = plain


func _window() -> void:
	var walnut := Color("4E3324")
	var bronze := Color("A98057")
	var cream := Color("EFE6DA")
	var ink := Color("26231F")
	var muted := Color("8A7562")
	var bone := Color("F4EADC")
	var regular: FontFile = load("res://fonts/Bitter-Regular.ttf")
	var bold: FontFile = load("res://fonts/Bitter-Bold.ttf")
	var layer := CanvasLayer.new()
	layer.layer = 2
	add_child(layer)
	var panel := PanelContainer.new()
	var frame := StyleBoxFlat.new()
	frame.bg_color = cream
	frame.border_color = bronze
	frame.set_border_width_all(3)
	frame.set_corner_radius_all(6)
	frame.shadow_color = Color(0, 0, 0, 0.35)
	frame.shadow_size = 14
	frame.shadow_offset = Vector2(4, 6)
	panel.add_theme_stylebox_override("panel", frame)
	panel.position = Vector2(1430, 120)
	panel.custom_minimum_size = Vector2(420, 0)
	layer.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	panel.add_child(box)
	var header := PanelContainer.new()
	var head_style := StyleBoxFlat.new()
	head_style.bg_color = walnut
	head_style.corner_radius_top_left = 4
	head_style.corner_radius_top_right = 4
	head_style.content_margin_left = 16
	head_style.content_margin_right = 12
	head_style.content_margin_top = 10
	head_style.content_margin_bottom = 10
	head_style.border_color = walnut.darkened(0.3)
	head_style.border_width_bottom = 2
	header.add_theme_stylebox_override("panel", head_style)
	box.add_child(header)
	var head_row := HBoxContainer.new()
	header.add_child(head_row)
	var title := Label.new()
	title.text = "Wieliczka station"
	title.add_theme_font_override("font", bold)
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", bone)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head_row.add_child(title)
	var close := Label.new()
	close.text = "✕"
	close.add_theme_font_size_override("font_size", 20)
	close.add_theme_color_override("font_color", bronze.lightened(0.3))
	head_row.add_child(close)
	var body := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		body.add_theme_constant_override("margin_" + side, 16)
	box.add_child(body)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 8)
	body.add_child(rows)
	var sub := Label.new()
	sub.text = "Level 1 · opened March 1851"
	sub.add_theme_font_override("font", regular)
	sub.add_theme_font_size_override("font_size", 15)
	sub.add_theme_color_override("font_color", muted)
	rows.add_child(sub)
	var lines := [["Wheat", "34 of 50", 0.68], ["Bread", "12 of 50", 0.24], ["Passengers", "41 of 60", 0.68], ["Mail", "9 of 30", 0.3]]
	for line in lines:
		var row := HBoxContainer.new()
		var name := Label.new()
		name.text = line[0]
		name.custom_minimum_size = Vector2(120, 0)
		name.add_theme_font_override("font", regular)
		name.add_theme_font_size_override("font_size", 17)
		name.add_theme_color_override("font_color", ink)
		row.add_child(name)
		var bar := ProgressBar.new()
		bar.value = line[2] * 100.0
		bar.show_percentage = false
		bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bar.custom_minimum_size = Vector2(0, 14)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var track := StyleBoxFlat.new()
		track.bg_color = Color("E2D4C1")
		track.set_corner_radius_all(3)
		var fill := StyleBoxFlat.new()
		fill.bg_color = bronze
		fill.set_corner_radius_all(3)
		bar.add_theme_stylebox_override("background", track)
		bar.add_theme_stylebox_override("fill", fill)
		row.add_child(bar)
		var amount := Label.new()
		amount.text = line[1]
		amount.custom_minimum_size = Vector2(90, 0)
		amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		amount.add_theme_font_override("font", regular)
		amount.add_theme_font_size_override("font_size", 16)
		amount.add_theme_color_override("font_color", ink)
		row.add_child(amount)
		rows.add_child(row)
	var sep := HSeparator.new()
	rows.add_child(sep)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 10)
	rows.add_child(buttons)
	for label in ["Upgrade · $12,000", "Facilities"]:
		var b := Button.new()
		b.text = label
		b.add_theme_font_override("font", bold)
		b.add_theme_font_size_override("font_size", 16)
		b.add_theme_color_override("font_color", ink)
		var bs := StyleBoxFlat.new()
		bs.bg_color = cream.lightened(0.3)
		bs.border_color = bronze
		bs.set_border_width_all(2)
		bs.set_corner_radius_all(5)
		bs.content_margin_left = 14
		bs.content_margin_right = 14
		bs.content_margin_top = 7
		bs.content_margin_bottom = 7
		bs.shadow_color = Color(0.3, 0.2, 0.1, 0.25)
		bs.shadow_size = 2
		bs.shadow_offset = Vector2(0, 2)
		b.add_theme_stylebox_override("normal", bs)
		buttons.add_child(b)


func _unhandled_input(event: InputEvent) -> void:
	if cam == null:
		return
	if event is InputEventMouseButton:
		var notch := maxf(event.factor, 0.05) if event.factor > 0.0 else 1.0
		if event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			_zoom(pow(0.97, notch))
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			_zoom(pow(1.0 / 0.97, notch))
		elif event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
			dragging = event.pressed
	elif event is InputEventMouseMotion and dragging:
		_pan(-event.relative)
	elif event is InputEventMagnifyGesture:
		_zoom(1.0 / event.factor)
	elif event is InputEventPanGesture:
		_pan(event.delta * 3.0)


func _zoom(by: float) -> void:
	want_size = clampf(want_size * by, 8.0, 420.0)


func _pan(pixels: Vector2) -> void:
	var metres := want_size / get_viewport().get_visible_rect().size.y
	var down := Basis(Vector3.UP, view_yaw) * Vector3.BACK
	want_position += view_right() * pixels.x * metres + down * pixels.y * metres / sin(view_pitch)


func _process(delta: float) -> void:
	if cam == null or shot != "":
		return
	var move := Vector2(Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_up", "ui_down"))
	if move != Vector2.ZERO:
		_pan(move * 600.0 * delta)
	var k := 1.0 - exp(-delta * 14.0)
	cam.size = lerpf(cam.size, want_size, k)
	_show_fine()
	if persp_fov > 0.0:
		persp_ground = persp_ground.lerp(want_position, k)
		cam.position = persp_ground + view_back() * _persp_distance(cam.size)
	else:
		cam.position = cam.position.lerp(want_position, k)
	_fit_depth()


## An orthographic camera sees only as deep as something can stand in its picture, from the highest thing whose
## foot is below it to the ground at its top: the sun's map of shadows covers all of that depth, so every metre
## of empty air in it makes the shadows coarser.
func _fit_depth() -> void:
	if persp_fov > 0.0:
		return
	var reach := cam.size / 2.0 / tan(view_pitch)
	var near := CAM_BACK - reach - USUAL_HEIGHT / sin(view_pitch)
	var screen := get_viewport().get_visible_rect().size
	var half := Vector2(screen.x / screen.y, 1.0) * cam.size / 2.0
	for box in towers:
		var seen: AABB = cam.transform.affine_inverse() * box
		if seen.position.x < half.x and seen.end.x > -half.x and seen.position.y < half.y and seen.end.y > -half.y:
			near = minf(near, -seen.end.z)
	cam.near = near
	cam.far = CAM_BACK + reach + 10.0


func _show_fine() -> void:
	var shows := get_viewport().get_visible_rect().size.y * get_viewport().scaling_3d_scale >= cam.size * FINE_SIZE
	if smooth_by_zoom:
		get_viewport().msaa_3d = Viewport.MSAA_4X if shows else Viewport.MSAA_DISABLED
	if shows != fine_shown:
		fine_shown = shows
		get_tree().set_group("fine", "visible", shows)


func _persp_distance(view_size: float) -> float:
	return view_size / 2.0 / tan(deg_to_rad(persp_fov) / 2.0)


func _bench() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	for i in 90:
		await get_tree().process_frame
	var gpu := 0.0
	var cpu := 0.0
	var frames := 300
	var start := Time.get_ticks_usec()
	for i in frames:
		await get_tree().process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
	var wall := (Time.get_ticks_usec() - start) / 1000.0 / frames
	print("BENCH %s fps %.0f frame %.2f ms gpu %.2f ms cpu %.2f ms size %s" % [shot, 1000.0 / wall, wall, gpu / frames, cpu / frames, get_viewport().get_texture().get_size()])
	get_tree().quit()


func _sq_world(q: Vector2) -> Vector3:
	var v := q - sq_cells * cm / 2.0
	var c := cos(PI / 4.0)
	return sq_centre + Vector3(v.x * c + v.y * c, 0.0, -v.x * c + v.y * c)


func _sq_local(p: Vector3) -> Vector2:
	var u := p.x - sq_centre.x
	var w := p.z - sq_centre.z
	var c := cos(PI / 4.0)
	return Vector2(u * c - w * c, u * c + w * c) + sq_cells * cm / 2.0


func _yaw_of(dir: Vector3) -> float:
	return atan2(-dir.z, dir.x)


## A polyline in metres, moved aside by `offset` and rounded at every bend, on the squares' turned
## map or straight on the hex map's ground. Two bends too near each other for both to be as wide as
## `CURVE` share the way between them.
func _round_line(corners: Array, offset: float, on_squares: bool) -> Curve3D:
	var pts: Array[Vector2] = []
	pts.assign(corners)
	if offset != 0.0:
		var moved: Array[Vector2] = []
		for k in pts.size():
			var d_in := (pts[k] - pts[k - 1]).normalized() if k > 0 else (pts[1] - pts[0]).normalized()
			var d_out := (pts[k + 1] - pts[k]).normalized() if k < pts.size() - 1 else d_in
			var n_in := Vector2(-d_in.y, d_in.x)
			var n_out := Vector2(-d_out.y, d_out.x)
			var n := (n_in + n_out).normalized()
			moved.append(pts[k] + n * offset / maxf(n.dot(n_in), 0.3))
		pts = moved
	var turns := PackedFloat32Array([0.0])
	for k in range(1, pts.size() - 1):
		turns.append(wrapf((pts[k + 1] - pts[k]).angle() - (pts[k] - pts[k - 1]).angle(), -PI, PI))
	turns.append(0.0)
	var share := PackedFloat32Array()
	share.resize(pts.size())
	share.fill(1.0)
	for k in pts.size() - 1:
		var need := CURVE * (tan(absf(turns[k]) / 2.0) + tan(absf(turns[k + 1]) / 2.0))
		var room := pts[k].distance_to(pts[k + 1])
		if need > room:
			share[k] = minf(share[k], room / need)
			share[k + 1] = minf(share[k + 1], room / need)
	var out: Array[Vector2] = [pts[0]]
	for k in range(1, pts.size() - 1):
		var p := pts[k]
		var ain := (p - pts[k - 1]).angle()
		var turn := turns[k]
		var side := 1.0 if turn > 0.0 else -1.0
		var r := CURVE * share[k] - side * offset
		var tangent := r * tan(absf(turn) / 2.0)
		var start := p - Vector2.from_angle(ain) * tangent
		var centre := start + Vector2(-sin(ain), cos(ain)) * side * r
		var phi0 := (start - centre).angle()
		for u in 25:
			out.append(centre + Vector2.from_angle(phi0 + turn * u / 24.0) * r)
	out.append(pts[-1])
	var curve := Curve3D.new()
	for q in out:
		curve.add_point(_sq_world(q) if on_squares else Vector3(q.x, 0.0, q.y))
	curve.bake_interval = 0.5
	return curve


## Rectangles of cells, [x0, y0, x1, y1): the town, the four farms, the works and the station.
func _areas() -> Array:
	return [[4, 0, 8, 3], [1, 1, 3, 3], [2, 4, 3, 5], [5, 3, 6, 4]]


## How wide a band of `n` tracks lies, in metres: a slot a track on 9 m slots, three slots and one
## more a track on 5 m ones.
func _band(n: int) -> float:
	return (n if slot > 6.0 else n + 2) * slot


## The middle of the main line's band, which lies in the fourth row of cells a slot above the next.
func _main_mid() -> float:
	return 4.0 * cm - slot - _band(4) / 2.0


## Quadruple main line along the station, a double branch off its upper two tracks to the north-east
## and a single siding off its lowest track to the works, each track 5 m from the next.
func _fine_lines() -> Array[Curve3D]:
	var lines: Array[Curve3D] = []
	var mid := _main_mid()
	for k in 4:
		var y := mid + (k - 1.5) * TRACKS_APART
		lines.append(_round_line([Vector2(-2.0 * cm, y), Vector2(12.0 * cm, y)], 0.0, true))
	var y1 := mid - 0.5 * TRACKS_APART
	var x1 := 7.4 * cm
	var x2 := 9.5 * cm
	var branch := [Vector2(7.0 * cm, y1), Vector2(x1, y1), Vector2(x2, y1 - (x2 - x1)), Vector2(x2, -1.5 * cm)]
	lines.append(_round_line(branch, 0.0, true))
	lines.append(_round_line(branch, -TRACKS_APART, true))
	var y3 := mid + 1.5 * TRACKS_APART
	var lane := _siding_y()
	var x3 := 0.4 * cm
	lines.append(_round_line([Vector2(-1.5 * cm, y3), Vector2(x3, y3), Vector2(x3 + lane - y3, lane), Vector2(3.0 * cm, lane)], 0.0, true))
	return lines


## The siding runs through the works' cell in the first band of slots far enough below the main line
## for its bends.
func _siding_y() -> float:
	var y3 := _main_mid() + 1.5 * TRACKS_APART
	var top := 4.0 * cm
	while top + _band(1) / 2.0 < y3 + 36.0:
		top += slot
	return top + _band(1) / 2.0


func _road_strip(st: SurfaceTool, kerbs: SurfaceTool, a: Vector2, b: Vector2) -> void:
	var wa: Vector3 = _sq_world(a)
	var wb: Vector3 = _sq_world(b)
	var along: Vector3 = (wb - wa).normalized()
	var w := slot - 1.0
	_strip(st, wa - along * w / 2.0, wb + along * w / 2.0, w, 0.06)
	var side: Vector3 = along.cross(Vector3.UP).normalized()
	for sgn: float in [-1.0, 1.0]:
		_strip(kerbs, wa + side * sgn * (w / 2.0 + 0.1), wb + side * sgn * (w / 2.0 + 0.1), 0.2, 0.1)


## A street a slot wide along the first row and column of slots of every town cell, so the town's
## cells are framed by streets, as every town cell in the game has a road all round it.
func _fine_roads() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var kerbs := SurfaceTool.new()
	kerbs.begin(Mesh.PRIMITIVE_TRIANGLES)
	var town: Array = _areas()[0]
	var x0: float = town[0] * cm + slot / 2.0
	var x1: float = town[2] * cm + slot / 2.0
	var y0: float = town[1] * cm + slot / 2.0
	var y1: float = town[3] * cm + slot / 2.0
	for cy in range(town[1], town[3] + 1):
		var y := cy * cm + slot / 2.0
		_road_strip(st, kerbs, Vector2(x0, y), Vector2(x1, y))
	for cx in range(town[0], town[2] + 1):
		var x := cx * cm + slot / 2.0
		_road_strip(st, kerbs, Vector2(x, y0), Vector2(x, y1))
	var road := MeshInstance3D.new()
	road.mesh = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/road.gdshader")
	road.material_override = mat
	add_child(road)
	var kerb := MeshInstance3D.new()
	kerb.mesh = kerbs.commit()
	var kmat := StandardMaterial3D.new()
	kmat.albedo_color = Color(0.72, 0.7, 0.66)
	kmat.roughness = 0.9
	kmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	kerb.material_override = kmat
	add_child(kerb)


func _at(q: Vector2) -> Vector3:
	return _sq_world(q)


## Everything stands inside its cell. A town cell, inside its streets, has 7 x 7 plots of a house each
## (a slot, or 2 x 2 slots of 5 m): houses round the edge face the streets, gardens with fruit trees
## fill the middle, and one plot by the station is the bakery. The works fills its cell below its
## siding; a farm cell has its farmstead along the top and wheat over the rest.
func _fine_town() -> void:
	var base: float = _yaw_of(_at(Vector2(1, 0)) - _at(Vector2.ZERO))
	var fruit: Array[Transform3D] = []
	var houses := {"cottage": [], "townhouse": []}
	var unit := slot * (1 if slot > 6.0 else 2)
	var town: Array = _areas()[0]
	for cy: int in range(town[1], town[3]):
		for cx: int in range(town[0], town[2]):
			var near_middle := Vector2(cx - 5.5, (cy - 1.5) * 1.3).length()
			var full := clampf(1.15 - near_middle / 4.0, 0.3, 0.95)
			for uy in 7:
				for ux in 7:
					var at := Vector2(cx, cy) * cm + Vector2(slot, slot) + (Vector2(ux, uy) + Vector2(0.5, 0.5)) * unit
					var edge := ux == 0 or ux == 6 or uy == 0 or uy == 6
					if Vector2i(cx, cy) == Vector2i(5, 2) and uy == 6 and ux == 3:
						_place("bakery", _at(at), base)
						continue
					if Vector2i(cx, cy) == Vector2i(5, 2) and uy == 6 and (ux == 2 or ux == 4):
						continue
					if edge and rng.randf() < full:
						var yaw := base
						if uy == 0:
							yaw = base + PI
						elif ux == 0:
							yaw = base - PI / 2.0
						elif ux == 6:
							yaw = base + PI / 2.0
						var kind := "townhouse" if rng.randf() < 0.2 + 0.3 * full else "cottage"
						houses[kind].append(Transform3D(Basis(Vector3.UP, yaw), _at(at)))
					elif not edge and rng.randf() < 0.45:
						var jitter := Vector2(rng.randf_range(-0.25, 0.25), rng.randf_range(-0.25, 0.25)) * unit
						fruit.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.4, 0.55)), _at(at + jitter)))
	for kind in houses:
		var list: Array[Transform3D] = []
		list.assign(houses[kind])
		_multimesh(_model_mesh(kind), list)
	var works_top := _siding_y() + _band(1) / 2.0
	_place("factory", _at(Vector2(2.5 * cm, (works_top + 5.0 * cm) / 2.0)), base)
	var rows: Array[Transform3D] = []
	var cols: Array[Color] = []
	var soils: Array[Transform3D] = []
	var yard := 2.0 * slot if slot > 6.0 else 4.0 * slot
	for farm: Vector2i in [Vector2i(1, 1), Vector2i(2, 1), Vector2i(1, 2), Vector2i(2, 2)]:
		var c0 := Vector2(farm) * cm
		var lo := c0 + Vector2(1.0, yard + 1.0)
		var hi := c0 + Vector2(cm - 1.0, cm - 1.0)
		soils.append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3(hi.x - lo.x, 0.1, hi.y - lo.y)), _at((lo + hi) / 2.0) + Vector3.UP * 0.05))
		var shade := rng.randf_range(0.92, 1.1)
		var y := lo.y + 0.4
		while y < hi.y - 0.3:
			var mid: Vector3 = _at(Vector2((lo.x + hi.x) / 2.0, y))
			rows.append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3(hi.x - lo.x - 0.6, 1.0, 0.5)), mid + Vector3.UP * 0.5))
			var t := shade * rng.randf_range(0.95, 1.05)
			cols.append(Color(0.70 * t, 0.50 * t, 0.14 * t))
			y += 0.8
		_place("barn", _at(c0 + Vector2(0.36 * cm, yard / 2.0)), base)
		_place("cottage", _at(c0 + Vector2(0.84 * cm, yard / 2.0)), base)
	var soil := BoxMesh.new()
	var soil_mat := StandardMaterial3D.new()
	soil_mat.albedo_color = Color(0.42, 0.33, 0.22)
	soil_mat.roughness = 1.0
	soil.material = soil_mat
	_multimesh(soil, soils)
	var wheat := BoxMesh.new()
	var wheat_mat := StandardMaterial3D.new()
	wheat_mat.vertex_color_use_as_albedo = true
	wheat_mat.roughness = 1.0
	wheat.material = wheat_mat
	_multimesh(wheat, rows, cols)
	_multimesh(_model_mesh("broadleaf_3"), fruit)


func _capture() -> void:
	for i in 40:
		await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	img.save_png(out_path)
	get_tree().quit()


func neighbours(c: Vector2i) -> Array:
	var odd := c.y & 1
	var steps := [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(-1 + odd, -1), Vector2i(odd, -1), Vector2i(-1 + odd, 1), Vector2i(odd, 1)]
	var out := []
	for d: Vector2i in steps:
		out.append(c + d)
	return out


func _load_layout(path: String, cut := {}) -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	map_cols = int(data.cols)
	map_rows = int(data.rows)
	town_cells = []
	layout.clear()
	occupied.clear()
	forest.clear()
	flat_cells.clear()
	var homes := Vector3.ZERO
	var count := 0
	for d: Dictionary in data.cells:
		var c := Vector2i(int(d.i), int(d.j))
		if cut.has(c) and int(d.terrain) == 0:
			d.b = []
		layout[c] = d
		if int(d.terrain) != 0:
			flat_cells.append(c)
			continue
		if d.forest and d.b.is_empty():
			forest[c] = true
		if d.b.is_empty():
			continue
		occupied[c] = true
		flat_cells.append(c)
		var small := false
		for b: Array in d.b:
			if int(b[1]) < 6 or b[0] in ["mega_bakery", "steel_mill", "refinery"]:
				small = true
			if b[0] in ["house", "tenement"]:
				homes += cell_centre(c)
				count += 1
		if small:
			town_cells.append(c)
	town_centre = homes / maxf(count, 1)
	if squares:
		sq_cells = Vector2(map_cols, map_rows)
		sq_centre = Vector3(sq_cells.length() * cm / 2.0, 0.0, sq_cells.length() * cm / 2.0)
		var sum := Vector3.ZERO
		for c: Vector2i in town_cells:
			sum += _sq_world((Vector2(c) + Vector2(0.5, 0.5)) * cm)
		town_centre = sum / maxf(town_cells.size(), 1)


## A double main line along one row of the 1850 map from the river east past the map's edge, its
## station at the west end beside the town, and a single branch leaving it to the north-east, at 60
## degrees through the hexes' edges or at 45 degrees over the squares' corners.
func _layout_lines() -> Array[Curve3D]:
	var lines: Array[Curve3D] = []
	if squares:
		var y := (LAYOUT_ROW + 0.5) * cm
		for k in 2:
			var yk := y + (k - 0.5) * TRACKS_APART
			lines.append(_bridged_line(yk) if _bridged() else _round_line([Vector2(6.15 * cm, yk), Vector2((map_cols + 3) * cm, yk)], 0.0, true))
		var y1 := y - 0.5 * TRACKS_APART
		var x1 := 11.5 * cm + (y - y1)
		lines.append(_round_line([Vector2(10.3 * cm, y1), Vector2(x1, y1), Vector2(x1 + 9.0 * cm, y1 - 9.0 * cm)], 0.0, true))
		return lines
	var z := ROW * LAYOUT_ROW
	for k in 2:
		var zk := z + (k - 0.5) * TRACKS_APART
		lines.append(_round_line([Vector2(CELL * 6.6, zk), Vector2(CELL * map_cols + 340.0, zk)], 0.0, false))
	var z1 := z - 0.5 * TRACKS_APART
	var up := Vector2(0.5, -0.866)
	var bend := Vector2(CELL * 11.5 + 0.5 * TRACKS_APART * 0.5 / 0.866, z1)
	lines.append(_round_line([Vector2(CELL * 10.4, z1), bend, bend + up * 640.0], 0.0, false))
	return lines


## Whether the main line goes on over the river: only on a map with water where the bridge stands, and once its model is there.
func _bridged() -> bool:
	var under: Dictionary = layout.get(Vector2i(int(BRIDGE_AT), LAYOUT_ROW), {})
	if not squares or "rail" in off or int(under.get("terrain", 0)) == 0:
		return false
	return _model_mesh("bridge_" + bridge) != null


## How high the bridge carries the main line at a place, in metres along it, on the game's own slope: bent at the foot of
## each ramp and at its head, and straight between.
func _bridge_rise(x: float) -> float:
	var e := 1.0 / 6.0
	var steep := 1.0 / (1.0 - e)
	var u := clampf((BRIDGE_LEVEL / 2.0 + BRIDGE_RAMP - absf(x - BRIDGE_AT * cm)) / BRIDGE_RAMP, 0.0, 1.0)
	if u < e:
		return BRIDGE_HIGH * steep * u * u / (2.0 * e)
	if u > 1.0 - e:
		return BRIDGE_HIGH * (1.0 - steep * (1.0 - u) * (1.0 - u) / (2.0 * e))
	return BRIDGE_HIGH * steep * (u - e / 2.0)


## A track of the main line from the far side of the river, over the bridge and on to the map's edge.
func _bridged_line(y: float) -> Curve3D:
	var curve := Curve3D.new()
	curve.add_point(_sq_world(Vector2(1.1 * cm, y)))
	var half := BRIDGE_LEVEL / 2.0 + BRIDGE_RAMP
	for k in 121:
		var x := BRIDGE_AT * cm + half * (k / 60.0 - 1.0)
		curve.add_point(_sq_world(Vector2(x, y)) + Vector3.UP * _bridge_rise(x))
	curve.add_point(_sq_world(Vector2((map_cols + 3) * cm, y)))
	curve.bake_interval = 0.5
	return curve


## Stands the bridge under the raised line, and strews the track's own ballast between its parapets or walls. At the foot of a
## ramp the stones lie just under the end of the bank on the ground, shaped like it, and over the next metres they fill the deck.
func _build_bridge(track: Node3D) -> void:
	var mid := Vector2(BRIDGE_AT, LAYOUT_ROW + 0.5) * cm
	_stand("bridge_" + bridge, Transform3D(ybasis(_yaw_of(_sq_world(Vector2(10, 0)) - _sq_world(Vector2.ZERO)), Vector3.ONE), _sq_world(mid)))
	var across := [-4.76, -4.4, -4.15, -3.6, -3.25, -2.9, -2.5, -2.1, -1.75, -1.4, -0.85, 0.0]
	for k in range(across.size() - 2, -1, -1):
		across.append(-across[k])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := BRIDGE_LEVEL / 2.0 + BRIDGE_RAMP
	var many := across.size()
	var rows := 0
	var aside := 0.5 * TRACKS_APART
	for run: Array in [[-half + 0.3, -BRIDGE_FILL[bridge]], [BRIDGE_FILL[bridge], half - 0.3]]:
		var steps := ceili((run[1] - run[0]) / 0.5)
		var from := rows
		for i in steps + 1:
			var x := lerpf(run[0], run[1], i / float(steps))
			var up := _bridge_rise(mid.x + x)
			var on := smoothstep(track.LIFTED, 6.0 * track.LIFTED, up)
			for y: float in across:
				var bank: Vector3 = track._bank_at([[absf(y + aside), Vector2(y + aside, 0)], [absf(y - aside), Vector2(y - aside, 0)]])
				var foot := maxf(bank.x - 0.012, BRIDGE_DECK + 0.008)
				var deck: float = track.BED - 0.1 * smoothstep(1.5, 2.3, bank.y) * float(absf(y) > aside)
				st.set_uv(Vector2(bank.y, 1.0))
				st.add_vertex(_sq_world(mid + Vector2(x, y)) + Vector3.UP * (up + lerpf(foot, deck, on)))
			rows += 1
		for i in range(from, rows - 1):
			for k in many - 1:
				var a := i * many + k
				for v: int in [a, a + many, a + many + 1, a, a + many + 1, a + 1]:
					st.add_index(v)
	st.generate_normals()
	var strip := MeshInstance3D.new()
	strip.mesh = st.commit()
	strip.material_override = track.stuff.ballast
	strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(strip)


## The cells track runs through for more than a few metres: what stood there moves aside.
func _cut_cells(lines: Array[Curve3D]) -> Dictionary:
	var hits := {}
	for path in lines:
		for p in path.get_baked_points():
			var c := cell_at(p)
			hits[c] = hits.get(c, 0) + 1
	var cut := {}
	for c: Vector2i in hits:
		if hits[c] >= 4:
			cut[c] = true
	return cut


## The cell a point of the ground lies in, on hexes or on the turned squares.
func cell_at(p: Vector3) -> Vector2i:
	if squares:
		var q := _sq_local(p) / cm
		return Vector2i(int(floor(q.x)), int(floor(q.y)))
	return cell_of(p)


func _flat_cells() -> Array:
	if not layout.is_empty():
		return flat_cells
	return TOWN + [STATION_CELL] + FIELD_CELLS + [WORKS_CELL]


## Each town cell's six sixths after what stands in it: a works of half the cell on its upper half,
## of two sixths on the next two free, homes on the free sixths left, picked at random, and gardens
## in the sixths nothing took.
func _layout_plan() -> Dictionary:
	var plan := {}
	for c: Vector2i in town_cells:
		var sixths := ["garden", "garden", "garden", "garden", "garden", "garden"]
		var free := [0, 1, 2, 3, 4, 5]
		var singles := []
		for b: Array in layout[c].b:
			var space := int(b[1])
			if space >= 6:
				sixths = ["whole", "", "", "", "", ""]
				free = []
			elif space >= 3 and free.has(3) and free.has(4) and free.has(5):
				sixths[3] = "half"
				sixths[4] = ""
				sixths[5] = ""
				free.erase(3)
				free.erase(4)
				free.erase(5)
			elif space == 2:
				for k in free:
					if free.has((k + 1) % 6):
						sixths[k] = "pair"
						sixths[(k + 1) % 6] = ""
						free.erase((k + 1) % 6)
						free.erase(k)
						break
			else:
				singles.append(b[0])
		free.shuffle()
		for what: String in singles:
			if free.is_empty():
				break
			var k: int = free.pop_back()
			sixths[k] = {"house": "cottage", "tenement": "townhouse"}.get(what, "bakery")
		plan[c] = sixths
	return plan


## The farms of the layout: every cell its own, ploughed and sown in rows by its crop, an orchard in
## rows of fruit trees on grass, and its farmstead, a barn and a farmhouse, in its top corner.
func _layout_farms() -> void:
	if squares and _model_mesh("farmstead_wheat") != null:
		_sq_farmsteads()
		return
	var soil_mat := StandardMaterial3D.new()
	soil_mat.albedo_color = Color(0.42, 0.33, 0.22)
	soil_mat.roughness = 1.0
	var rows: Array[Transform3D] = []
	var cols: Array[Color] = []
	var trees: Array[Transform3D] = []
	var soils: Array[Transform3D] = []
	var crops := {
		"farm": [Color(0.52, 0.38, 0.11), 1.0, 0.8, 0.55],
		"maize_field": [Color(0.34, 0.40, 0.12), 2.2, 1.0, 0.6],
		"potato_farm": [Color(0.20, 0.30, 0.11), 0.5, 0.9, 0.6],
		"hop_garden": [Color(0.24, 0.36, 0.12), 4.0, 2.6, 0.5],
		"sugar": [Color(0.22, 0.34, 0.13), 0.45, 0.7, 0.5],
		"flax_field": [Color(0.36, 0.44, 0.55), 0.8, 0.7, 0.5],
		"chicken_farm": [Color(0.45, 0.36, 0.25), 0.0, 1.0, 0.5],
	}
	var yaw := deg_to_rad(-30.0)
	for c: Vector2i in layout:
		var d: Dictionary = layout[c]
		if town_cells.has(c) or d.b.is_empty():
			continue
		var kind: String = d.b[0][0]
		var centre := cell_centre(c)
		if squares:
			_sq_farm(c, kind, crops.get(kind, []), rows, cols, trees, soils)
			continue
		if kind == "orchard":
			for dz in range(int(-R * 0.15), int(R - 6.0), 7):
				var half := CELL / 2.0 if absf(dz) <= R / 2.0 else (R - absf(dz)) * sqrt(3.0)
				var x := -half + 6.0
				while x < half - 6.0:
					trees.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.4, 0.5)), centre + Vector3(x, 0, dz)))
					x += 7.0
		elif crops.has(kind):
			var hexagon := CylinderMesh.new()
			hexagon.top_radius = R - 2.0
			hexagon.bottom_radius = R - 2.0
			hexagon.height = 0.1
			hexagon.radial_segments = 6
			hexagon.rings = 1
			hexagon.material = soil_mat
			var mi := MeshInstance3D.new()
			mi.mesh = hexagon
			add_child(mi)
			mi.transform = Transform3D(Basis.IDENTITY, centre + Vector3.UP * 0.05)
			var crop: Array = crops[kind]
			var height: float = crop[1]
			var dz := -R * 0.25
			while height > 0.0 and dz < R - 4.0:
				var half := CELL / 2.0 if absf(dz) <= R / 2.0 else (R - absf(dz)) * sqrt(3.0)
				half -= 4.0
				if half > 1.0:
					rows.append(Transform3D(Basis.from_scale(Vector3(half * 2.0, height, crop[3])), centre + Vector3(0, height / 2.0, dz)))
					var t := rng.randf_range(0.9, 1.08)
					var colour: Color = crop[0]
					cols.append(Color(colour.r * t, colour.g * t, colour.b * t))
				dz += crop[2]
		else:
			continue
		_place("barn", centre + Vector3(4, 0, -R * 0.58), yaw)
		_place("cottage", centre + Vector3(-14, 0, -R * 0.45), yaw)
	var box := BoxMesh.new()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 1.0
	box.material = mat
	_multimesh(box, rows, cols)
	_multimesh(_model_mesh("broadleaf_3"), trees)
	if not soils.is_empty():
		var soil := BoxMesh.new()
		soil.material = soil_mat
		_multimesh(soil, soils)


## The course of the layout's river, winding through the middles of its cells and rounded at every bend, the land flat
## beside it.
func _water() -> void:
	var cells := []
	for c: Vector2i in layout:
		if int(layout[c].terrain) != 0:
			cells.append(c)
	if cells.is_empty():
		return
	var start: Vector2i = cells[0]
	for c: Vector2i in cells:
		var n := 0
		for m: Vector2i in neighbours(c):
			if cells.has(m):
				n += 1
		if n <= 1 and c.y < start.y + 1:
			start = c
	var chain := [start]
	var left := cells.duplicate()
	left.erase(start)
	while true:
		var last: Vector2i = chain[-1]
		var next := Vector2i(-999, -999)
		for m: Vector2i in neighbours(last):
			if left.has(m):
				next = m
				break
		if next.x == -999:
			break
		chain.append(next)
		left.erase(next)
	var pts := []
	for c: Vector2i in chain:
		if squares:
			pts.append((Vector2(c) + Vector2(0.5, 0.5)) * cm)
		else:
			var p := cell_centre(c)
			pts.append(Vector2(p.x, p.z))
	if pts.size() >= 2:
		var a: Vector2 = pts[0]
		var b: Vector2 = pts[1]
		pts.insert(0, a + (a - b).normalized() * 900.0)
		var y: Vector2 = pts[-1]
		var z: Vector2 = pts[-2]
		pts.append(y + (y - z).normalized() * 900.0)
	river = _round_line(pts, 0.0, squares)
	var baked := river.get_baked_points()
	for k in range(0, baked.size(), 4):
		var p := baked[k]
		var ci := int(floor(p.x / 4.0))
		var cj := int(floor(p.z / 4.0))
		for i in range(ci - 7, ci + 8):
			for j in range(cj - 7, cj + 8):
				var dd := Vector2(i * 4.0 + 2.0 - p.x, j * 4.0 + 2.0 - p.z).length()
				var key := Vector2i(i, j)
				if dd < 19.0:
					water_mask[key] = minf(water_mask.get(key, INF), dd)
				flat_mask[key] = maxf(flat_mask.get(key, 0.0), clampf(1.0 - (dd - 20.0) / 10.0, 0.0, 1.0))


## How much of a stretch from its middle `half` metres each way along `way` lies clear of the river and its banks: from where to
## where, or nothing.
func _dry_part(middle: Vector3, way: Vector3, half: float) -> Vector2:
	var from := INF
	var to := -INF
	for k in ceili(2.0 * half / 0.5) + 1:
		var u := minf(-half + 0.5 * k, half)
		var p := middle + way * u
		p.y = 0.0
		if river.get_closest_point(p).distance_to(p) > River.FIELD:
			from = minf(from, u)
			to = maxf(to, u)
	return Vector2(from, to)


func _by_river(at: Vector3, reach: float) -> bool:
	at.y = 0.0
	return river != null and river.get_closest_point(at).distance_to(at) < River.FIELD + reach


## The pieces of a crop's rows up to the river's bank: one that would run into it moves back along its row, in among the plants
## of the next.
func _dry_rows(pieces: Array) -> Array:
	var out := []
	for piece: Transform3D in pieces:
		var half := 5.0 * piece.basis.x.length()
		if _by_river(piece.origin, half):
			var way := piece.basis.x.normalized()
			var dry := _dry_part(piece.origin, way, half)
			if dry.y - dry.x < 1.0:
				continue
			piece.origin += way * (dry.y - half if dry.x <= -half else dry.x + half)
		out.append(piece)
	return out


## The soil of the fields, cut into strips where it would run into the river.
func _dry_soils(fields: Array[Transform3D]) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for field in fields:
		var wide := field.basis.x
		var deep := field.basis.z
		if not _by_river(field.origin, (wide + deep).length() / 2.0):
			out.append(field)
			continue
		var many := ceili(deep.length() / 0.25)
		for k in many:
			var middle := field.origin + deep * ((k + 0.5) / many - 0.5)
			var dry := _dry_part(middle, wide.normalized(), wide.length() / 2.0)
			if dry.y > dry.x:
				out.append(Transform3D(Basis(wide.normalized() * (dry.y - dry.x), field.basis.y, deep / many), middle + wide.normalized() * (dry.x + dry.y) / 2.0))
	return out


## A farm on squares: its farmstead along the cell's top two slots, the rest ploughed and sown in rows
## of its crop, or planted with fruit trees for an orchard.
func _sq_farm(c: Vector2i, kind: String, crop: Array, rows: Array[Transform3D], cols: Array[Color], trees: Array[Transform3D], soils: Array[Transform3D]) -> void:
	var base: float = _yaw_of(_at(Vector2(1, 0)) - _at(Vector2.ZERO))
	var yard := 2.0 * slot if slot > 6.0 else 4.0 * slot
	var c0 := Vector2(c) * cm
	var lo := c0 + Vector2(1.0, yard + 1.0)
	var hi := c0 + Vector2(cm - 1.0, cm - 1.0)
	if kind == "orchard":
		var y := lo.y + 3.0
		while y < hi.y - 2.0:
			var x := lo.x + 3.0
			while x < hi.x - 2.0:
				trees.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.4, 0.5)), _at(Vector2(x, y))))
				x += 7.0
			y += 7.0
	elif not crop.is_empty():
		soils.append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3(hi.x - lo.x, 0.1, hi.y - lo.y)), _at((lo + hi) / 2.0) + Vector3.UP * 0.05))
		var height: float = crop[1]
		var y := lo.y + 0.4
		while height > 0.0 and y < hi.y - 0.3:
			var mid: Vector3 = _at(Vector2((lo.x + hi.x) / 2.0, y))
			rows.append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3(hi.x - lo.x - 0.6, height, crop[3])), mid + Vector3.UP * height / 2.0))
			var t := rng.randf_range(0.9, 1.08)
			var colour: Color = crop[0]
			cols.append(Color(colour.r * t, colour.g * t, colour.b * t))
			y += crop[2]
	else:
		return
	_place("barn", _at(c0 + Vector2(0.36 * cm, yard / 2.0)), base)
	_place("cottage", _at(c0 + Vector2(0.84 * cm, yard / 2.0)), base)


## Streets along every edge of every town cell, a slot wide: a carriageway of setts 6 m wide between
## stone kerbs and pavements of flags, a square of setts where streets meet, and an oil lamp on a post
## at each corner of a crossing. A street that would run into the river stops at its bank, with a
## pavement across its end.
func _layout_sq_roads() -> void:
	if town_cells.is_empty():
		return
	var road := SurfaceTool.new()
	road.begin(Mesh.PRIMITIVE_TRIANGLES)
	var walk := SurfaceTool.new()
	walk.begin(Mesh.PRIMITIVE_TRIANGLES)
	var kerbs := SurfaceTool.new()
	kerbs.begin(Mesh.PRIMITIVE_TRIANGLES)
	var done := {}
	var corners := {}
	var shores := {}
	var lamps: Array[Transform3D] = []
	var h := slot / 2.0
	var lane := 3.0
	for c: Vector2i in town_cells:
		var x0 := c.x * cm + h
		var y0 := c.y * cm + h
		var edges := [[Vector2(x0, y0), Vector2(x0 + cm, y0)], [Vector2(x0, y0 + cm), Vector2(x0 + cm, y0 + cm)], [Vector2(x0, y0), Vector2(x0, y0 + cm)], [Vector2(x0 + cm, y0), Vector2(x0 + cm, y0 + cm)]]
		for e: Array in edges:
			var key := str(e)
			if done.has(key):
				continue
			done[key] = true
			corners[e[0]] = true
			corners[e[1]] = true
			var a: Vector2 = e[0]
			var b: Vector2 = e[1]
			var along := (b - a).normalized()
			var across := Vector2(-along.y, along.x)
			var wet_a := _to_shore(a, b)
			var wet_b := _to_shore(b, a)
			var from := a + along * maxf(wet_a, lane)
			var to := b - along * maxf(wet_b, lane)
			_strip(road, _sq_world(from), _sq_world(to), 2.0 * lane, 0.06)
			for sgn: float in [-1.0, 1.0]:
				var walk_off := across * sgn * (lane + 0.75)
				_strip(walk, _sq_world(from + walk_off), _sq_world(to + walk_off), 1.5, 0.15)
				var kerb_off := across * sgn * (lane + 0.1)
				_strip(kerbs, _sq_world(from + kerb_off), _sq_world(to + kerb_off), 0.24, 0.17)
			for end: Array in [[a, from, along, wet_a], [b, to, -along, wet_b]]:
				if end[3] == 0.0:
					continue
				var mid: Vector2 = end[1] + end[2] * 0.75
				var inner: Vector2 = end[1] + end[2] * 1.4
				_strip(walk, _sq_world(mid - across * (lane + 1.5)), _sq_world(mid + across * (lane + 1.5)), 1.5, 0.151)
				_strip(kerbs, _sq_world(inner - across * lane), _sq_world(inner + across * lane), 0.24, 0.17)
				for sgn: float in [-1.0, 1.0]:
					shores.get_or_add(end[0], []).append(mid + across * sgn * (lane + 0.45))
	for p: Vector2 in corners:
		if shores.has(p):
			for q: Vector2 in shores[p]:
				if rng.randf() < 0.5:
					lamps.append(Transform3D(Basis.IDENTITY, _sq_world(q)))
			continue
		_strip(road, _sq_world(p - Vector2(lane, 0)), _sq_world(p + Vector2(lane, 0)), 2.0 * lane, 0.061)
		for sx: float in [-1.0, 1.0]:
			for sy: float in [-1.0, 1.0]:
				var q := p + Vector2(sx, sy) * (lane + 0.75)
				_strip(walk, _sq_world(q - Vector2(0.75, 0)), _sq_world(q + Vector2(0.75, 0)), 1.5, 0.15)
				if rng.randf() < 0.5:
					lamps.append(Transform3D(Basis.IDENTITY, _sq_world(p + Vector2(sx, sy) * (lane + 0.45))))
	road.generate_tangents()
	var road_mi := MeshInstance3D.new()
	road_mi.mesh = road.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/road.gdshader")
	road_mi.material_override = mat
	add_child(road_mi)
	var walk_mi := MeshInstance3D.new()
	walk_mi.mesh = walk.commit()
	var wmat := ShaderMaterial.new()
	wmat.shader = load("res://shaders/pavement.gdshader")
	walk_mi.material_override = wmat
	add_child(walk_mi)
	var kerb := MeshInstance3D.new()
	kerb.mesh = kerbs.commit()
	var kmat := StandardMaterial3D.new()
	kmat.albedo_color = Color(0.62, 0.6, 0.56)
	kmat.roughness = 0.9
	kmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	kerb.material_override = kmat
	add_child(kerb)
	_lamps(lamps)


## How far from `a` towards `b` the river and its bank reach, for a street and its pavements to stay
## dry past them; none where `a` lies on dry land.
func _to_shore(a: Vector2, b: Vector2) -> float:
	var far := a.distance_to(b)
	var s := 0.0
	while river != null and s < far:
		var p := _sq_world(a.move_toward(b, s))
		if river.get_closest_point(p).distance_to(p) > 18.0:
			break
		s += 0.5
	return s


## Oil lamps of the 1850s: a cast-iron post 3.2 m high, painted dark green, under a glazed lantern.
func _lamps(at: Array[Transform3D]) -> void:
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.13, 0.17, 0.14)
	iron.roughness = 0.6
	iron.metallic = 0.4
	var post := CylinderMesh.new()
	post.top_radius = 0.05
	post.bottom_radius = 0.09
	post.height = 3.2
	post.radial_segments = 8
	post.material = iron
	var lantern := CylinderMesh.new()
	lantern.top_radius = 0.24
	lantern.bottom_radius = 0.13
	lantern.height = 0.5
	lantern.radial_segments = 4
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.85, 0.8, 0.6)
	glass.roughness = 0.2
	glass.emission_enabled = true
	glass.emission = Color(0.35, 0.28, 0.12)
	lantern.material = glass
	var cap := CylinderMesh.new()
	cap.top_radius = 0.02
	cap.bottom_radius = 0.28
	cap.height = 0.18
	cap.radial_segments = 4
	cap.material = iron
	var posts: Array[Transform3D] = []
	var lanterns: Array[Transform3D] = []
	var caps: Array[Transform3D] = []
	for t in at:
		posts.append(t.translated(Vector3.UP * 1.75))
		lanterns.append(t.translated(Vector3.UP * 3.6))
		caps.append(t.translated(Vector3.UP * 3.94))
	_multimesh(post, posts)
	_multimesh(lantern, lanterns)
	_multimesh(cap, caps)


## What the 1850 map has in a town cell, on squares: inside its streets 7 x 7 plots. Homes and small
## works stand on the plots along the streets, nearest the town's middle first, so they close up
## into street fronts: a sixth of a home on the map is about seven plots here, so it is three houses
## or two tenements of two plots each. Houses stand gable to the street, as in the villages round
## Kraków, so a row of them does not close up into one long roof, and homes side by side or across a
## street from each other are of different kinds; a works of two sixths takes 2 x 2 plots inside and
## one of half the cell or more the middle. A fruit tree stands behind every home and the plots left
## are gardens. The cell with most homes has one skyscraper over them, to show it beside the rest.
func _layout_sq_town() -> void:
	var base: float = _yaw_of(_at(Vector2(1, 0)) - _at(Vector2.ZERO))
	var unit := slot * (1 if slot > 6.0 else 2)
	var fruit: Array[Transform3D] = []
	var kinds := {"house": _kinds("home_house", "cottage"), "tenement": _kinds("home_tenement", "townhouse")}
	var busiest := Vector2i(-1, -1)
	var most := 0
	for c: Vector2i in town_cells:
		var n := 0
		for b: Array in layout[c].b:
			if b[0] in ["house", "tenement"]:
				n += 1
		if n > most:
			most = n
			busiest = c
	for c: Vector2i in town_cells:
		var origin := Vector2(c) * cm + Vector2(slot, slot)
		var middle := _sq_local(town_centre)
		var edge_plots := []
		for uy in 7:
			for ux in 7:
				if ux == 0 or ux == 6 or uy == 0 or uy == 6:
					edge_plots.append(Vector2i(ux, uy))
		edge_plots.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return (origin + Vector2(a) * unit).distance_to(middle) < (origin + Vector2(b) * unit).distance_to(middle))
		var taken := {}
		var inner := [Vector2i(1, 1), Vector2i(4, 1), Vector2i(1, 4), Vector2i(4, 4)]
		var middle_taken := false
		var works := []
		var homes := []
		for b: Array in layout[c].b:
			if int(b[1]) >= 2:
				works.append(b)
			elif b[0] == "house":
				homes += [b, b, b]
			elif b[0] == "tenement":
				homes += [b, b]
			else:
				homes.append(b)
		if c == busiest and _model_mesh("home_skyscraper") != null:
			_place("home_skyscraper", _at(origin + Vector2(3.5, 3.5) * unit), base)
			middle_taken = true
		for b: Array in works:
			var space := int(b[1])
			if space >= 3 and not middle_taken:
				var model := "big_bakery" if b[0] == "big_bakery" and _model_mesh("big_bakery") != null else "factory"
				_place(model, _at(origin + Vector2(3.5, 3.5) * unit), base, 1.0 if space < 6 else 1.3)
				middle_taken = true
				for uy in range(1, 6):
					for ux in range(1, 6):
						taken[Vector2i(ux, uy)] = true
				continue
			for corner: Vector2i in inner:
				if taken.has(corner) or taken.has(corner + Vector2i(1, 1)):
					continue
				var model := str(b[0]) if _model_mesh(str(b[0])) != null else "bakery"
				_place(model, _at(origin + (Vector2(corner) + Vector2(1, 1)) * unit), base, 1.0 if model != "bakery" else 1.25)
				for k in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
					taken[corner + k] = true
				break
		for b: Array in homes:
			var plot := Vector2i(-1, -1)
			var pair := Vector2i(-1, -1)
			for e: Vector2i in edge_plots:
				if taken.has(e):
					continue
				if b[0] != "tenement" or kinds.tenement == ["townhouse"]:
					plot = e
					break
				var step := Vector2i(1, 0) if e.y == 0 or e.y == 6 else Vector2i(0, 1)
				for other: Vector2i in [e + step, e - step]:
					if edge_plots.has(other) and not taken.has(other) and (other.x == e.x or other.y == e.y):
						pair = other
						break
				if pair.x >= 0:
					plot = e
					break
			if plot.x < 0:
				continue
			taken[plot] = true
			var spot := Vector2(plot) + Vector2(0.5, 0.5)
			if pair.x >= 0:
				taken[pair] = true
				spot = (Vector2(plot) + Vector2(pair)) / 2.0 + Vector2(0.5, 0.5)
			var yaw := base
			var inward := Vector2(0, -1)
			if plot.y == 0:
				yaw = base + PI
				inward = Vector2(0, 1)
			elif plot.x == 0:
				yaw = base - PI / 2.0
				inward = Vector2(1, 0)
			elif plot.x == 6:
				yaw = base + PI / 2.0
				inward = Vector2(-1, 0)
			var what := str(b[0]) if _model_mesh(str(b[0])) != null else "bakery"
			if kinds.has(b[0]):
				var along := plot.x + plot.y + c.x + c.y
				if pair.x >= 0:
					along = (mini(plot.x + plot.y, pair.x + pair.y) + 1) / 2
				what = kinds[b[0]][along % kinds[b[0]].size()]
			var stands := spot
			if what.begins_with("home_house"):
				yaw += rng.randf_range(-0.01, 0.01)
				stands += inward * 0.4 / unit
			elif what.begins_with("home_tenement"):
				stands += inward * 0.45 / unit
			_place(what, _at(origin + stands * unit), yaw)
			var back := Vector2i(spot + inward - Vector2(0.5, 0.5))
			if not taken.has(back) and back.x > 0 and back.x < 6 and back.y > 0 and back.y < 6:
				taken[back] = true
				var jitter := Vector2(rng.randf_range(-0.2, 0.2), rng.randf_range(-0.2, 0.2)) * unit
				if what.begins_with("home_tenement"):
					jitter += inward * 1.5
				fruit.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.42, 0.55)), _at(origin + (Vector2(back) + Vector2(0.5, 0.5)) * unit + jitter)))
		if middle_taken:
			continue
		for uy in range(1, 6):
			for ux in range(1, 6):
				if not taken.has(Vector2i(ux, uy)) and rng.randf() < 0.3:
					var at := origin + (Vector2(ux, uy) + Vector2(0.5, 0.5)) * unit
					var jitter := Vector2(rng.randf_range(-0.25, 0.25), rng.randf_range(-0.25, 0.25)) * unit
					fruit.append(Transform3D(ybasis(rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.4, 0.55)), _at(at + jitter)))
	var tree := "fruit_tree" if _model_mesh("fruit_tree") != null else "broadleaf_3"
	if tree == "fruit_tree":
		for i in fruit.size():
			fruit[i] = Transform3D(fruit[i].basis.orthonormalized(), fruit[i].origin)
	_multimesh(_model_mesh(tree), fruit)


## The five levels of station along the line, each a model standing on its track: the grandest by the
## town, the next ones east along the main line and the smallest halt on the branch. Each entry is the
## model, the middle of its track and the way the track runs.
func _layout_stops(lines: Array[Curve3D]) -> Array:
	var east := _yaw_of(_sq_world(Vector2(10, 0)) - _sq_world(Vector2.ZERO))
	var y := (LAYOUT_ROW + 0.5) * cm - 0.5 * TRACKS_APART
	var out := []
	for stop: Array in [["station_l5", 8.0], ["station_l4", 13.0], ["station_l3", 15.6], ["station_l2", 17.8]]:
		if _model_mesh(stop[0]) != null:
			out.append([stop[0], _sq_world(Vector2(stop[1] * cm, y)), east])
	if _model_mesh("station_l1") != null and lines.size() > 2:
		var branch := lines[2]
		var at := branch.get_baked_length() * 0.72
		var p := branch.sample_baked(at)
		var q := branch.sample_baked(at + 2.0)
		out.append(["station_l1", p, _yaw_of(q - p)])
	if _model_mesh("station_l1") != null and _bridged():
		out.append(["station_l1", _sq_world(Vector2(2.0 * cm, y)), east])
	if out.is_empty():
		out.append(["station_1850", _sq_world(Vector2(7.6 * cm, y)), east])
	for stop: Array in out:
		_level_stop(stop)
	return out


## The room a station's model takes about its own origin.
func _stop_box(stop: Array) -> AABB:
	var mesh := _model_mesh(stop[0])
	return mesh.get_aabb() if mesh != null else AABB(Vector3(-11, 0, -4), Vector3(22, 5, 12))


## Lays the ground a station stands on, its yard too, as level as its track, running out into the land round it.
func _level_stop(stop: Array) -> void:
	var box := _stop_box(stop)
	var basis := Basis(Vector3.UP, stop[2])
	var place := Transform3D(basis, stop[1] + basis * Vector3(0, 0, -7.6))
	var lo := Vector2(box.position.x, box.position.z)
	var hi := Vector2(box.end.x, box.end.z)
	var around: AABB = place * box.grow(18.0)
	for i in range(int(around.position.x / 4.0), int(around.end.x / 4.0) + 1):
		for j in range(int(around.position.z / 4.0), int(around.end.z / 4.0) + 1):
			var p := place.affine_inverse() * Vector3(i * 4.0 + 2.0, 0, j * 4.0 + 2.0)
			var q := Vector2(p.x, p.z)
			var f := clampf(1.0 - (q.distance_to(q.clamp(lo, hi)) - 6.0) / 12.0, 0.0, 1.0)
			if f > 0.0:
				flat_mask[Vector2i(i, j)] = maxf(flat_mask.get(Vector2i(i, j), 0.0), f)


## The cells a station's model stands on: its length along the track and its depth behind it.
func _stop_cells(stop: Array) -> Array:
	var box := _stop_box(stop)
	var basis := Basis(Vector3.UP, stop[2])
	var origin: Vector3 = stop[1] + basis * Vector3(0, 0, -7.6)
	var cells := []
	var x := box.position.x
	while x <= box.end.x:
		var z := box.position.z
		while z <= box.end.z:
			var c := cell_at(origin + basis * Vector3(x, 0, z))
			if not cells.has(c):
				cells.append(c)
			z += 6.0
		x += 6.0
	return cells


## Sets the trains of the picked set off, in place of any that ran before, with the semaphores they need, and lets go of the
## engines no train has any more.
func _run_trains(track: Node3D, lines: Array[Curve3D]) -> void:
	for old: Node in [moving, semaphores]:
		if old != null:
			old.free()
	moving = null
	semaphores = null
	for key: String in meshes.keys():
		if key.get_slice("_", 0) in ["eng", "tnd", "unit", "tail"]:
			meshes.erase(key)
	if train_names.is_empty() and (shot == "" or train_time >= 0.0 or train_set != TrainSets.TODAY):
		moving = Trains.new()
		add_child(moving)
	_layout_trains(lines)
	if moving != null:
		moving.start(self, track, stops, cm)
		moving.run_for(maxf(train_time, 0.0))
		moving.running = shot == "" or bench or OS.has_feature("movie")
	_stand_signals(track, lines)
	get_tree().set_group("fine", "visible", fine_shown)


## The trains of the first years on the line: expresses and locals standing at the stations or running
## between them, goods trains out on the main line and the American train on the branch.
func _layout_trains(lines: Array[Curve3D]) -> void:
	layout_tracks = lines
	if train_names.is_empty() and train_set != TrainSets.TODAY:
		TrainSets.send(self, train_set)
		return
	var near := lines[0]
	var far := lines[1]
	var at := func(x_cells: float) -> float:
		return near.get_closest_offset(_sq_world(Vector2(x_cells, LAYOUT_ROW + 0.5) * cm))
	if not train_names.is_empty():
		var long := 0.0
		for name: String in train_names:
			if _model_mesh(name) != null:
				long += _ends(name).x - _ends(name).y + 0.1
		var middle: float = at.call(TRAIN_VIEW)
		_consist(near, middle + (-0.5 if train_flipped else 0.5) * long, train_names, not train_flipped)
		train_at = near.sample_baked(middle) + Vector3.UP * 1.8
		return
	var riders := "car_passengers_2"
	_consist(near, at.call(8.0) + 34.0, ["eng_stirling", "tnd_stirling", riders, riders, "car_dining_2", riders, "car_mail_2"])
	_consist(near, at.call(10.5) + 12.0, ["eng_adler", "tnd_adler", riders, riders])
	_consist(near, at.call(13.0) + 22.0, ["eng_midland_158a", "tnd_midland_158a", riders, riders, "car_mail_2"])
	_consist(near, at.call(15.6) + 14.0, ["eng_met_a", riders, riders])
	_consist(near, at.call(17.8) + 11.0, ["eng_planet", "tnd_planet", riders, "car_mail_2"])
	_consist(far, at.call(10.6), ["eng_dx_goods", "tnd_dx_goods", "car_iron_2", "car_iron_2", "car_bricks_2", "car_bricks_2", "car_milk_2", "car_beer_2", "car_goods_2", "car_goods_2"], false)
	_consist(far, at.call(11.6), ["eng_empire", "tnd_empire", "car_logs_2", "car_logs_2", "car_planks_2", "car_planks_2"], false)
	_consist(far, at.call(14.0), ["eng_coppernob", "tnd_coppernob", "car_coal_2", "car_coal_2", "car_coal_2", "car_coal_2_empty", "car_coal_2_empty"], false)
	_consist(far, at.call(17.0), ["eng_consolidation", "tnd_consolidation", "car_coal_2", "car_coal_2", "car_coal_2", "car_coal_2", "car_wheat_2", "car_wheat_2", "car_cattle_2", "car_cattle_2"], false)
	if lines.size() > 2:
		var branch := lines[2]
		var stop := branch.get_baked_length() * 0.72
		_consist(branch, stop + 14.0, ["eng_general", "tnd_general", riders, riders])
		if _model_mesh("eng_general_jupiter") != null:
			_consist(branch, stop - 34.0, ["eng_general_jupiter", "tnd_general_jupiter", riders, riders])


## The semaphores of the line. In a picture without a time its trains stand where they were put, so a set of running ones
## is made only to tell where they would wait.
func _stand_signals(track: Node3D, lines: Array[Curve3D]) -> void:
	if not train_names.is_empty() or _model_mesh("semaphore") == null or _model_mesh("semaphore_arm") == null:
		return
	var trains := moving
	if trains == null:
		moving = Trains.new()
		add_child(moving)
		_layout_trains(lines)
		moving.start(self, track, stops, cm)
		moving.running = false
	semaphores = preload("res://signals.gd").new()
	add_child(semaphores)
	semaphores.stand(self, moving, stops)
	if trains == null:
		moving.free()
		moving = null


## How far a vehicle's buffers or couplings reach ahead of its origin, and behind it.
func _ends(name: String) -> Vector2:
	if not ends.has(name):
		var end := Vector2(-INF, INF)
		var mesh := _model_mesh(name)
		for s in mesh.get_surface_count():
			for v: Vector3 in mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				if v.y < BUFFERS:
					end = Vector2(maxf(end.x, v.x), minf(end.y, v.x))
		ends[name] = end
	return ends[name]


## A train standing on a track, its head `head` metres along the line, each vehicle set back by its own ends
## and tilted as the line climbs. Running forwards it faces the way the line runs.
func _consist(path: Curve3D, head: float, names: Array, forward := true) -> void:
	if moving != null:
		moving.add(names, layout_tracks.find(path), head)
		return
	var total := path.get_baked_length()
	var d := head
	for name: String in names:
		if _model_mesh(name) == null:
			continue
		var end := _ends(name)
		var mid := d - end.x if forward else d + end.x
		var p := path.sample_baked(clampf(mid, 0.0, total))
		var q := path.sample_baked(clampf(mid + 1.0, 0.0, total))
		var dir := (q - p).normalized() * (1.0 if forward else -1.0)
		_stand(name, Transform3D(ybasis(_yaw_of(dir), Vector3.ONE) * Basis(Vector3.BACK, asin(dir.y)), p + Vector3.UP * 0.482))
		d += (-1.0 if forward else 1.0) * (end.x - end.y + 0.1)


## The farms on squares: a farmstead after its crop along the top of the cell, below a street if the
## town is above, then the field, a grass headland round it: wheat on sheets drawn ahead, the other
## crops in rows of plants 10 m long. In two fields of wheat out of three the harvest has begun, with
## stooks on the stubble; an orchard stands in rows of fruit trees and the hens have their run in the
## yard.
func _sq_farmsteads() -> void:
	var base: float = _yaw_of(_at(Vector2(1, 0)) - _at(Vector2.ZERO))
	var steads := {"farm": "farmstead_wheat", "maize_field": "farmstead_maize", "potato_farm": "farmstead_potato", "hop_garden": "farmstead_hops", "orchard": "farmstead_orchard", "chicken_farm": "farmstead_chicken"}
	var crops := {"maize_field": ["row_maize", 0.9], "potato_farm": ["row_potato", 0.85], "hop_garden": ["row_hops", 2.4], "sugar": ["row_beet", 0.65], "flax_field": ["row_flax", 0.5]}
	var rows := {}
	var wheat := {"field_wheat": [], "field_wheat_cut": []}
	var sheaves := {"load": [], "held": [], "harvest": []}
	var yards: Array[Transform3D] = []
	var soils: Array[Transform3D] = []
	var band := 17.0
	for c: Vector2i in layout:
		var d: Dictionary = layout[c]
		if town_cells.has(c) or d.b.is_empty():
			continue
		var kind: String = d.b[0][0]
		if kind == "district":
			continue
		var c0 := Vector2(c) * cm
		var top := c0.y + slot
		var stead: String = steads.get(kind, "farmstead_wheat")
		if _model_mesh(stead) != null:
			var middle := _at(Vector2(c0.x + cm / 2.0, top + band / 2.0))
			_place(stead, middle, base)
			if kind == "farm":
				yards.append(Transform3D(Basis(Vector3.UP, base), middle))
		var lo := Vector2(c0.x + 2.0, top + band + 1.5)
		var hi := Vector2(c0.x + cm - 2.0, c0.y + cm - 2.0)
		if kind == "orchard":
			continue
		if kind == "farm":
			var cut := hash(c) % 3 != 0
			wheat["field_wheat_cut" if cut else "field_wheat"].append(Transform3D(Basis(Vector3.UP, base), _at(lo)))
			if cut:
				_sq_harvest(lo, base, sheaves)
			continue
		if not crops.has(kind) or _model_mesh(crops[kind][0]) == null:
			continue
		var row: String = crops[kind][0]
		var spacing: float = crops[kind][1]
		if not rows.has(row):
			rows[row] = []
		soils.append(Transform3D(Basis(Vector3.UP, base) * Basis.from_scale(Vector3(hi.x - lo.x, 0.1, hi.y - lo.y)), _at((lo + hi) / 2.0) + Vector3.UP * 0.04))
		var pieces := ceili((hi.x - lo.x) / 10.0)
		var piece := (hi.x - lo.x) / pieces
		var y := lo.y + spacing / 2.0
		while y < hi.y - spacing / 2.0:
			for k in pieces:
				var turn := Basis(Vector3.UP, base + (PI if rng.randf() < 0.5 else 0.0)) * Basis.from_scale(Vector3(piece / 10.0, 1.0, 1.0))
				rows[row].append(Transform3D(turn, _at(Vector2(lo.x + (k + 0.5) * piece, y)) + Vector3.UP * 0.05))
			y += spacing
	var soil_mat := StandardMaterial3D.new()
	soil_mat.albedo_color = Color(0.36, 0.28, 0.2)
	soil_mat.roughness = 1.0
	soils = _dry_soils(soils)
	var soil := BoxMesh.new()
	soil.material = soil_mat
	_multimesh(soil, soils)
	for name: String in wheat:
		_sheets(name, "top", wheat[name], "field_top", "wheat_top")
		_sheets(name, "ground", wheat[name], "patch", "stubble", -3, {"field": Vector2(68.0, 42.5)})
		_sheets(name, "rim", wheat[name], "field_rim", "wheat_rim", -2)
	_sheets("farmstead_wheat", "yard", yards, "patch", "earth", -3)
	sheaves["load"] = yards
	for part: String in sheaves:
		_sheets("sheaves", part, sheaves[part], "field_rim", "sheaves", -1, {"level": 9.0 if part in ["load", "held"] else 0.3})
	for row: String in rows:
		var list: Array[Transform3D] = []
		list.assign(_dry_rows(rows[row]))
		_multimesh(_model_mesh(row), list)


## The harvest in a wheat field: the reapers at the foot of the standing wheat with what they have just mown, and the sheaves set
## up in stooks to dry in three rows along the stubble. The sheaves go into `sheaves`, places by their look.
func _sq_harvest(corner: Vector2, base: float, sheaves: Dictionary) -> void:
	var turn := Basis(Vector3.UP, base)
	var at := _at(corner + Vector2(rng.randf_range(16.0, 50.0), 25.5))
	_place("reapers", at, base)
	for part: String in ["held", "harvest"]:
		sheaves[part].append(Transform3D(turn, at))
	for row in 3:
		for k in 11:
			var spot := corner + Vector2(4.0 + 6.0 * k + 2.0 * (row % 2), 30.8 + 4.5 * row)
			spot += Vector2(rng.randf_range(-0.6, 0.6), rng.randf_range(-0.5, 0.5))
			var look := "stook%d" % rng.randi_range(0, 5)
			if not sheaves.has(look):
				sheaves[look] = []
			sheaves[look].append(Transform3D(turn, _at(spot)))


## A part of a model that holds a picture drawn ahead by wheat_field.py, laid at every one of some places. Its shader lights it as
## the picture was lit; it throws no shadow. It is laid without the coarser versions an imported mesh comes with: those join sheets
## that lie level but show different places of their picture.
func _sheets(name: String, part: String, places: Array, shader: String, picture: String, first := 0, more := {}) -> void:
	var mesh := _model_mesh(name, part)
	if mesh == null or places.is_empty():
		return
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/%s.gdshader" % shader)
	mat.set_shader_parameter("picture", load("res://textures/%s.webp" % picture))
	for key: String in more:
		mat.set_shader_parameter(key, more[key])
	mat.render_priority = first
	var whole := SurfaceTool.new()
	whole.append_from(mesh, 0, Transform3D.IDENTITY)
	_multimesh(whole.commit(), places)
	var laid: MultiMeshInstance3D = get_child(-1)
	laid.material_override = mat
	laid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
