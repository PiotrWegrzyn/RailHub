class_name MapWoods
extends Node3D
## The trees of the map on upright sheets. Open wood stands in ready patches, one to a cell; at the edges
## of a wood, on hills and around what is built each tree stands on its own, where the wandering edge of
## the wood, the ground and the room there let it. A chunk's trees are planted when it is first looked at.

## From how many pixels a metre trees stand at all.
const SEEN_FROM := 0.22
## How many places for a tree there are in a cell, and how far a tree keeps from its neighbours.
const PLACES := 120
const PATCHES := 5
const FLOATS := 20
## Bushes of the meadow by what they are (textures/meadow_bushes.json), and how wide and high their shade is, in metres.
const BUSH: Shader = preload("res://game/map/bush.gdshader")
const BUSHES := {"hawthorn": 0.45, "hazel": 0.80, "blackthorn": 1.0}
const BUSH_SHADE := Vector2(4.2, 3.0)
## Of how many chunks trees are kept at least, once they are out of the picture: a chunk of wood is thousands of them.
const KEPT := 48
## For how many microseconds of each frame chunks are sent to be planted, and those planted are put up.
const SENT_FOR := 2000
const SHOWN_FOR := 4000
## Up a mountain spruces take over, all of the trees from so far up to the line none grow above; from so far they stand
## thinner, so many of them missing at the line. As many are missing on the tops of the highest hills, from half way up.
const SPRUCES_UP := 0.5
const THINS_UP := 0.45
const THINNED_UP := 0.65
const TOPS_BARE := 0.3
## As high as the highest hill stands, in metres, and how much the light on the side of a hill shows in its trees.
const HILL := 21.5
const HILL_MOODS := 1.7
## What throws the shade of a crown in a wood, of one standing in the open and of the fronds of a palm, as the sheets of wild
## things name them, and of a trunk, which is so wide in metres.
static var OUTLINES := {"round": _round(6), "lumpy": _round(14, 0.80), "fronds": _round(18, 0.34)}
static var TRUNK := PackedVector2Array([Vector2(-0.5, 0.0), Vector2(0.5, 0.0), Vector2(0.5, 1.0), Vector2(-0.5, 1.0)])
const TRUNK_WIDE := 0.45
## How dark trees stand on land that is not the player's yet.
const UNOWNED := Color(0.42, 0.42, 0.42)

var land: MapLand
var cards: Cards
## By cell: circles no tree may stand in, the x and y of the middle of each and how far it reaches, in metres, for
## what is built there and for the streets along it.
var kept_free := {}
var streets := {}
var _spots := PackedVector2Array()
var _sheet: ArrayMesh
var _patches := {}
var _shades := {}
var _chunks := {}
var _planted := {}
## Where each tree and bush of a chunk stands, by cell; null for a cell of a ready patch.
var _grown := {}
var _asked := {}
var _wanted: Array[Vector2i] = []
## Chunks being planted, so that nothing older comes in after them, and when each was last in the picture.
var _in_hand := {}
var _looked := {}
var _looks := 0
var _jobs := MapJobs.new(5)
var _wild := FastNoiseLite.new()
var _shade_mesh: ArrayMesh
var _shade_meshes := {}
var _dark := StandardMaterial3D.new()
var _shading := true
var _bushes := ShaderMaterial.new()
var _bush_sheet := QuadMesh.new()
## Which bushes of the sheet are of each kind.
var _of_kind := {}
var _thick := FastNoiseLite.new()


func prepare(over: MapLand, pictures: Cards) -> void:
	land = over
	cards = pictures
	_wild.seed = 11
	_wild.frequency = 1.0 / 60.0
	_wild.fractal_octaves = 3
	_dark.cull_mode = BaseMaterial3D.CULL_DISABLED
	_thick.seed = 1862
	_thick.frequency = 1.0 / 33.0
	var looks: Array = JSON.parse_string(FileAccess.get_file_as_string("res://textures/meadow_bushes.json")).looks
	for kind: String in BUSHES:
		_of_kind[kind] = PackedInt32Array(range(looks.size()).filter(func(k: int) -> bool: return looks[k] == kind))
	_bushes.shader = BUSH
	_bushes.set_shader_parameter("bushes", load("res://textures/meadow_bushes.png"))
	_bushes.set_shader_parameter("sun", MapLook.sun_way())
	_bushes.set_shader_parameter("right", Basis(Vector3.UP, GameView.YAW) * Vector3.RIGHT)
	_bushes.set_shader_parameter("back", Basis(Vector3.UP, GameView.YAW) * Vector3.BACK)
	_bushes.set_shader_parameter("stretch", 1.0 / cos(GameView.PITCH))
	_bushes.set_shader_parameter("deep", 1.0 / sin(GameView.PITCH))
	_sheet = Cards.sheet()
	_shade_mesh = crown_shade([])
	for outline: PackedVector2Array in OUTLINES.values() + [TRUNK]:
		_shade_meshes[outline] = _shade_of([[outline, [Transform3D.IDENTITY]]])
	_spots = _scattered()
	for stand: MapWilds.Stand in MapWilds.Stand.values():
		for n in PATCHES:
			var by_paint := {}
			var shades := {}
			var rng := RandomNumberGenerator.new()
			rng.seed = 100 + n
			for k in _spots.size():
				if rng.randf() < 0.06:
					continue
				var tree := MapWilds.tree(stand, rng.randf(), rng.randf(), rng.randf())
				var spot := (_spots[k] * (-1.0 if n % 2 else 1.0)).rotated(0.0 if n < 2 else PI)
				tree.at = Vector3(spot.x, -0.1, spot.y)
				by_paint.get_or_add(cards.paint_of(tree.kind), []).append(tree)
				for shade: Array in _shades_of(tree.at, tree.kind, tree.s):
					shades.get_or_add(shade[0], []).append(shade[1])
			var patch := []
			for paint: ShaderMaterial in by_paint:
				by_paint[paint].sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.x + a.at.z < b.at.x + b.at.z)
				patch.append([Cards.patch(by_paint[paint], cards), paint])
			_patches[[stand, n]] = patch
			_shades[[stand, n]] = _shade_of(shades.keys().map(func(outline: PackedVector2Array) -> Array: return [outline, shades[outline]]))


## Places for trees all over a cell, none too near another.
func _scattered() -> PackedVector2Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var found := PackedVector2Array()
	var reach := land.reach
	var apart := 6.2
	var misses := 0
	while found.size() < PLACES:
		var spot := Vector2(rng.randf_range(-reach, reach), rng.randf_range(-reach, reach))
		var near := not Geometry2D.is_point_in_polygon(spot, land.corners)
		for other in found:
			near = near or other.distance_squared_to(spot) < apart * apart
		if near:
			misses += 1
			if misses > 400:
				misses = 0
				apart *= 0.97
			continue
		found.append(spot)
	return found


## Where the sheet that throws the shade of a crown so wide and high over its foot stands: turned to the sun, as big
## as the crown is from there.
static func shading_at(foot: Vector3, crown: Vector2, from := 0.0) -> Transform3D:
	var sun := MapLook.sun_way()
	var across := sun.cross(Vector3.UP).normalized()
	var along := across.cross(sun)
	var half := crown.x * 0.49
	var high := Vector2((crown.y - from) * 0.48 * along.y, half * sun.y).length()
	return Transform3D(Basis(across * half, along * high, sun), foot + Vector3.UP * lerpf(from, crown.y, 0.55))


## What throws the shade of crowns: a round sheet for each, where `shading_at` puts it; none for one bare sheet.
static func crown_shade(crowns: Array[Transform3D]) -> ArrayMesh:
	return _shade_of([[_round(6), crowns if not crowns.is_empty() else [Transform3D.IDENTITY]]])


## A sheet that throws shade, so many times round as it has points, every other one so far in.
static func _round(points: int, inner := 1.0) -> PackedVector2Array:
	var rim := PackedVector2Array()
	for k in points:
		rim.append(Vector2.from_angle(TAU * k / points) * (inner if k % 2 else 1.0))
	return rim


## One mesh of many sheets that throw shade: outlines, each with all the places it stands at.
static func _shade_of(sheets: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var index := PackedInt32Array()
	for sheet: Array in sheets:
		var cut := Geometry2D.triangulate_polygon(sheet[0])
		for where: Transform3D in sheet[1]:
			for corner in cut:
				index.append(verts.size() + corner)
			for spot: Vector2 in sheet[0]:
				verts.append(where * Vector3(spot.x, spot.y, 0.0))
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	var uvs := PackedVector2Array()
	uvs.resize(verts.size())
	return MapLand._mesh(verts, up, uvs, index)


## Plants the chunks that lie in a part of the map, in metres.
func look_at_part(part: Rect2) -> void:
	_wanted.clear()
	_looks += 1
	for key in land.chunks_in(part):
		_looked[key] = _looks
		if not _asked.has(key):
			_wanted.append(key)
	if _chunks.size() > KEPT:
		_let_go()


## Takes away the trees that were in the picture longest ago.
func _let_go() -> void:
	var old: Array = _chunks.keys().filter(func(key: Vector2i) -> bool: return _looked[key] != _looks)
	old.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _looked[a] < _looked[b])
	for key: Vector2i in old.slice(0, _chunks.size() - KEPT):
		for one: Node in _chunks[key]:
			one.queue_free()
		_chunks.erase(key)
		_grown.erase(key)
		_asked.erase(key)


## What stands in some cells changed: their chunks are planted anew when next looked at.
func forget(cells: Array) -> void:
	for cell: Vector2i in cells:
		_asked.erase(land.chunk_of(cell))


func forget_all() -> void:
	_asked.clear()


## Whether trees or bushes stand near a cell, once any do: then what is kept free there matters to them.
func grow_near(cell: Vector2i) -> bool:
	return _asked.has(land.chunk_of(cell))


## Keeps trees and bushes out of some circles for what is built in a cell now, as `kept_free` has them. Chunks where some
## stand in the way, or may grow again, are planted anew when next looked at.
func keep_off(cell: Vector2i, circles: PackedVector3Array) -> void:
	var before: PackedVector3Array = kept_free.get(cell, PackedVector3Array())
	if circles == before:
		return
	if circles.is_empty():
		kept_free.erase(cell)
	else:
		kept_free[cell] = circles
	var gone := _further(before, circles)
	var come := _further(circles, before)
	var near: Array[Vector2i] = [cell]
	var i := land.index_of(cell)
	for k in range(i * land.sides, (i + 1) * land.sides):
		if land.beside[k] >= 0:
			near.append(land.cell_of(land.beside[k]))
	for one in near:
		var chunk := land.chunk_of(one)
		if _asked.has(chunk) and (_in_hand.has(chunk) or not gone.is_empty() or _stand_in(come, one)):
			_asked.erase(chunk)


## Those of some circles that reach out of each of some others.
static func _further(some: PackedVector3Array, others: PackedVector3Array) -> PackedVector3Array:
	var found := PackedVector3Array()
	for one in some:
		var within := false
		for other in others:
			within = within or Vector2(one.x - other.x, one.y - other.y).length() + one.z <= other.z
		if not within:
			found.append(one)
	return found


## Whether a tree or bush of a cell stands in one of some circles.
func _stand_in(circles: PackedVector3Array, cell: Vector2i) -> bool:
	var grown: Dictionary = _grown[land.chunk_of(cell)]
	if circles.is_empty() or not grown.has(cell):
		return false
	if grown[cell] == null:
		return true
	for foot: Vector2 in grown[cell]:
		if _within(foot, circles):
			return true
	return false


func throw_shade(on: bool) -> void:
	if on == _shading:
		return
	_shading = on
	for of: Dictionary in [_chunks, _planted]:
		for key: Vector2i in of:
			for one: MultiMeshInstance3D in of[key]:
				if one.has_meta("shade"):
					one.visible = on


func _process(_delta: float) -> void:
	var began := Time.get_ticks_usec()
	while not _wanted.is_empty() and not _in_hand.has(_wanted[-1]) and _jobs.room() > 0 and Time.get_ticks_usec() - began < SENT_FOR:
		var key: Vector2i = _wanted.pop_back()
		_asked[key] = true
		_in_hand[key] = true
		_jobs.start(_plant.bind(key, _kept_free_in(key)))
	began = Time.get_ticks_usec()
	while Time.get_ticks_usec() - began < SHOWN_FOR:
		var made := _jobs.taken(1)
		if made.is_empty():
			break
		_in_hand.erase(made[0][0])
		_show(made[0][0], made[0][1])
		_grown[made[0][0]] = made[0][2]


## Whether every tree of the part last looked at stands.
func done() -> bool:
	return _wanted.is_empty() and not _jobs.busy()


## The circles kept free that reach into each cell of a chunk, those of the cells around it too, for the thread
## planting it to have as its own.
func _kept_free_in(key: Vector2i) -> Dictionary:
	var found := {}
	var block := land.block_of(key)
	for y in range(block.position.y, block.end.y):
		for x in range(block.position.x, block.end.x):
			var i := land.index_of(Vector2i(x, y))
			var near := PackedVector3Array()
			near.append_array(kept_free.get(Vector2i(x, y), PackedVector3Array()))
			near.append_array(streets.get(Vector2i(x, y), PackedVector3Array()))
			for k in range(i * land.sides, (i + 1) * land.sides):
				var other := land.beside[k]
				if other < 0:
					continue
				for circle: Vector3 in kept_free.get(land.cell_of(other), PackedVector3Array()):
					if Vector2(circle.x, circle.y).distance_to(land.centres[i]) < land.reach + circle.z:
						near.append(circle)
			if not near.is_empty():
				found[Vector2i(x, y)] = near
	return found


func _exit_tree() -> void:
	_jobs.finish()


func _show(key: Vector2i, groups: Array) -> void:
	for old: Node in _chunks.get(key, []):
		old.queue_free()
	var shown: Array[MultiMeshInstance3D] = []
	for group: Array in groups:
		shown.append(_stood(group[0], group[1], group[2]))
	_chunks[key] = shown


func _stood(mesh: Mesh, paint: Material, buffer: PackedFloat32Array) -> MultiMeshInstance3D:
	var all := MultiMesh.new()
	all.transform_format = MultiMesh.TRANSFORM_3D
	all.use_colors = true
	all.use_custom_data = true
	all.mesh = mesh
	@warning_ignore("integer_division")
	all.instance_count = buffer.size() / FLOATS
	all.buffer = buffer
	var one := MultiMeshInstance3D.new()
	one.multimesh = all
	one.material_override = paint
	if paint == _dark:
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		one.set_meta("shade", true)
		one.visible = _shading
	else:
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(one)
	return one


## Stands what is planted in the towns of a chunk (planted.gd) in place of what stood there.
func show_planted(key: Vector2i, planted: Array[PackedFloat32Array]) -> void:
	for old: Node in _planted.get(key, []):
		old.queue_free()
	_planted[key] = [] if planted[0].is_empty() else [_stood(_sheet, cards.leaves, planted[0]), _stood(_shade_mesh, _dark, planted[1])]


## One chunk's trees, on a thread of their own.
func _plant(key: Vector2i, circles: Dictionary) -> Array:
	var groups := {}
	var grown := {}
	var bushes := []
	var rng := RandomNumberGenerator.new()
	var block := land.block_of(key)
	for y in range(block.position.y, block.end.y):
		for x in range(block.position.x, block.end.x):
			var i := land.index_of(Vector2i(x, y))
			var on_rim := land.on_rim(i)
			if land.terrain[i] != 0 or land.gone[i] != 0 and not on_rim:
				continue
			# so that the trees of a cell stay as they are while those round it come and go
			rng.seed = x * 4099 + y
			var met := PackedColorArray()
			var most := land.lands[i].r
			var least := land.lands[i].r
			for k in land.sides:
				met.append(land.corner_lands(i, k))
				most = maxf(most, met[k].r)
				least = minf(least, met[k].r)
			var here := land.centres[i]
			var feet := PackedVector2Array()
			if most < 0.2:
				_plant_bushes(bushes, groups, feet, i, met, circles.get(Vector2i(x, y), PackedVector3Array()), rng)
				if not feet.is_empty():
					grown[Vector2i(x, y)] = feet
				continue
			var free: PackedVector3Array = circles.get(Vector2i(x, y), PackedVector3Array())
			var tone := UNOWNED if land.locked[i] else Color.WHITE
			var from := 0.0 if land.relief[i] != 0 else 0.18
			var rises := land.rises(i)
			var stand := _stand_at(here, from, 0.5)
			var alike := true
			for corner in land.corners:
				var climate := land.climate_at(here + corner)
				alike = alike and _stand_at(here + corner, from, 0.5) == stand and absf(climate.r - 0.5) > 0.48 and absf(climate.g - 0.5) > 0.48
			if alike and least > 0.99 and free.is_empty() and not rises and land.streams[i] == 0 and not on_rim:
				var n := int(MapLand._chance(here) * PATCHES * 0.999)
				var where := Transform3D(Basis.IDENTITY, Vector3(here.x, 0, here.y))
				for patch: Array in _patches[[stand, n]]:
					_put(groups, patch, where, tone, Color(0, 0, 1, 1))
				_put(groups, [_shades[[stand, n]], _dark], where, Color.WHITE, Color(0, 0, 1, 1))
				grown[Vector2i(x, y)] = null
				continue
			var lies := land.lies_at(here, _spots) if rises else PackedFloat32Array()
			for k in _spots.size():
				var a := rng.randf()
				var b := rng.randf()
				var c := rng.randf()
				var spot := _spots[k]
				var p := here + spot
				var wood := _at(i, spot, met) + 0.55 * _wild.get_noise_2dv(p) + 0.12 * (a - 0.5)
				var up := 0.0
				var climbed := 0.0
				var sunny := 0.0
				if rises:
					up = lies[4 * k]
					climbed = lies[4 * k + 3]
					sunny = clampf(HILL_MOODS * lies[4 * k + 2], -0.45, 0.45) * lies[4 * k + 1]
					var thin := clampf((climbed - THINS_UP) / (1.0 - THINS_UP), 0.0, 1.0) * THINNED_UP
					var bare := clampf(2.0 * up / HILL - 1.0, 0.0, 1.0) * TOPS_BARE * lies[4 * k + 1]
					if climbed >= 1.0 or fmod(c * 13.0, 1.0) < maxf(thin, bare):
						continue
				# the shore wanders into the land
				if wood < 0.5 or _wet(i, spot, met) > 0.40:
					continue
				if _within(p, free) or land.streams[i] != 0 and spot.length() < 20.0:
					continue
				if on_rim:
					var whose := land.lots.whose(p)
					if whose == MapLots.Whose.NOBODY:
						continue
					tone = UNOWNED if whose == MapLots.Whose.SHOWN else Color.WHITE
				stand = _stand_at(p, from, fmod(c * 17.0, 1.0))
				if stand == MapWilds.Stand.BROAD and fmod(b * 11.0, 1.0) < climbed / SPRUCES_UP:
					stand = MapWilds.Stand.SPRUCES
				var tree := MapWilds.tree(stand, a, b, c)
				var kind: String = tree.kind
				var s: float = tree.s
				var tint: Color = tree.tint
				s *= 1.0 - 0.3 * climbed
				tint *= Color(1.0 + sunny, 1.0 + sunny, 1.0 + 0.7 * sunny)
				_stand_card(groups, kind, s, Vector3(p.x, up - 0.15, p.y), tint * tone)
				feet.append(p)
			if not feet.is_empty():
				grown[Vector2i(x, y)] = feet
	if not bushes.is_empty():
		# those behind first, as they are seen through at their edges
		bushes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		for bush: Array in bushes:
			_put(groups, [_bush_sheet, _bushes], bush[1], bush[2], bush[3])
	var made := []
	for group: Array in groups:
		made.append([group[0], group[1], groups[group]])
	return [key, made, grown]


## The bushes of a cell of open meadow, in thickets with hardly any alone, and more of them at the foot of a hill, where its
## ground is lush. Each goes into `bushes` with how near the camera it stands, its shade with that of the trees and its place
## into `feet`.
func _plant_bushes(bushes: Array, groups: Dictionary, feet: PackedVector2Array, i: int, met: PackedColorArray, free: PackedVector3Array, rng: RandomNumberGenerator) -> void:
	if land.relief[i] == MapLand.MOUNTAINS:
		return
	var here := land.climate_at(land.centres[i])
	var only_meadow := here.r + here.g + here.b < 0.01
	var tint := UNOWNED if land.locked[i] else Color.WHITE
	var on_rim := land.on_rim(i)
	var hilly := land.rises(i)
	var lies := land.lies_at(land.centres[i], _spots) if hilly else PackedFloat32Array()
	for k in _spots.size():
		var spot := _spots[k]
		var luck := rng.randf()
		var which := rng.randf()
		var one := rng.randf()
		var size := rng.randf_range(0.72, 1.12)
		var p := land.centres[i] + spot
		var up := lies[4 * k] if hilly else 0.0
		var kind := MapWilds.MEADOW
		if not only_meadow:
			var wet := smoothstep(0.06, 0.12, _wet(i, spot, met))
			kind = MapWilds.about(land.climate_at(p), wet, clampf(0.2 + 1.8 * _thick.get_noise_2dv(p), 0.0, 1.0), luck, which, fmod(one * 17.0, 1.0))
		if kind == "":
			continue
		if kind == MapWilds.MEADOW and (up > 0.4 * HILL or luck > lerpf(0.004, 0.5, smoothstep(0.64, 0.80, 0.5 + 0.6 * _thick.get_noise_2dv(p) + (0.06 if hilly else 0.0)))):
			continue
		if _wet(i, spot, met) > 0.36 or _within(p, free) or land.streams[i] != 0 and spot.length() < 20.0:
			continue
		if on_rim:
			var whose := land.lots.whose(p)
			if whose == MapLots.Whose.NOBODY:
				continue
			tint = UNOWNED if whose == MapLots.Whose.SHOWN else Color.WHITE
		if kind != MapWilds.MEADOW:
			var shown := MapWilds.look(kind, one) if MapWilds.LOOKS.has(kind) else kind
			var tone := 0.46 + 0.8 * luck
			_stand_card(groups, shown, size + 0.1, Vector3(p.x, up - 0.05, p.y), MapWilds.tint(shown, tone) * tint)
			feet.append(p)
			continue
		var some: PackedInt32Array
		for bush: String in BUSHES:
			if which <= BUSHES[bush]:
				some = _of_kind[bush]
				break
		var root := Vector3(p.x, up, p.y)
		bushes.append([p.x + p.y, Transform3D(Basis.IDENTITY, root), tint, Color(some[int(one * some.size() * 0.999)], size, 0.9 + 0.22 * luck, 0.0)])
		_put(groups, [_shade_mesh, _dark], shading_at(root, BUSH_SHADE * size), Color.WHITE, Color(0, 0, 1, 1))
		feet.append(p)


## Stands a picture of a tree or of something wild, and its shade.
func _stand_card(groups: Dictionary, kind: String, s: float, at: Vector3, tint: Color) -> void:
	var place: Array = cards.kinds[kind].place
	_put(groups, [_sheet, cards.paint_of(kind)], cards.stands(kind, s, at), tint, Color(place[0], place[1], place[2], place[3]))
	for shade: Array in _shades_of(at, kind, s):
		_put(groups, [_shade_meshes[shade[0]], _dark], shade[1], Color.WHITE, Color(0, 0, 1, 1))


## What throws the shade of a tree or of something wild: outlines and where each stands, for its crown and, where that
## begins high up, for the trunk under it.
func _shades_of(at: Vector3, kind: String, s: float) -> Array:
	return shades_of(cards, at, kind, s)


## The same for any tree; one that stands `alone` on short grass throws a shade as ragged as its leaves.
static func shades_of(cards: Cards, at: Vector3, kind: String, s: float, alone := false) -> Array:
	var from := cards.crown_from(kind, s)
	var crown := cards.crown(kind, s)
	var over := shading_at(at, crown, from)
	var outline: PackedVector2Array = OUTLINES[cards.kinds[kind].get("shade", "lumpy" if alone else "round")]
	if from < 0.5 * crown.y:
		return [[outline, over]]
	var sun := MapLook.sun_way()
	var foot := at + sun * (over.origin.y - at.y) * sun.y
	var trunk := Transform3D(Basis(over.basis.x.normalized() * TRUNK_WIDE * s, over.origin - foot, sun), foot)
	return [[outline, over], [TRUNK, trunk]]


## Whether a place on the plain lies in one of some circles, as `kept_free` has them.
static func _within(at: Vector2, circles: PackedVector3Array) -> bool:
	for circle in circles:
		if at.distance_squared_to(Vector2(circle.x, circle.y)) <= circle.z * circle.z:
			return true
	return false


## What the woods at a place are of; where two lands meet `chance` picks between them.
func _stand_at(at: Vector2, from: float, chance: float) -> MapWilds.Stand:
	var climate := land.climate_at(at)
	if climate.r > chance:
		return MapWilds.Stand.PALMS if _spruce(at, 0.2) else MapWilds.Stand.JUNGLE
	if climate.g > chance:
		return MapWilds.Stand.TAIGA
	return MapWilds.Stand.SPRUCES if _spruce(at, from) else MapWilds.Stand.BROAD


## Whether spruces grow at a place rather than broadleaved trees: in stands of their own.
func _spruce(at: Vector2, from: float) -> bool:
	return _wild.get_noise_2dv(at * 0.35) > from


## How much water there is at a spot of a cell of land.
func _wet(_i: int, off: Vector2, met: PackedColorArray) -> float:
	var most := 0.0
	for k in land.sides:
		if met[k].a > 0.0:
			most = maxf(most, met[k].a * (1.0 - off.distance_to(land.corners[k]) / land.reach))
			var n := (k + 1) % land.sides
			var middle := (land.corners[k] + land.corners[n]) / 2.0
			most = maxf(most, (met[k].a + met[n].a) / 2.0 * (1.0 - off.distance_to(middle) / middle.length()))
	return most


## How much wood there is at a spot of a cell, between its middle and its corners.
func _at(i: int, off: Vector2, met: PackedColorArray) -> float:
	for k in land.sides:
		var a := land.corners[k]
		var b := land.corners[(k + 1) % land.sides]
		var det := a.cross(b)
		var u := off.cross(b) / det
		var v := a.cross(off) / det
		if u >= -1e-4 and v >= -1e-4:
			return land.lands[i].r * (1.0 - u - v) + met[k].r * u + met[(k + 1) % land.sides].r * v
	return land.lands[i].r


func _put(groups: Dictionary, group: Array, where: Transform3D, tint: Color, place: Color) -> void:
	if not groups.has(group):
		groups[group] = PackedFloat32Array()
	pack(groups[group], where, tint, place)


## One of a multimesh with colours and data of their own, FLOATS numbers long.
static func pack(into: PackedFloat32Array, where: Transform3D, tint: Color, place: Color) -> void:
	var b := where.basis
	var o := where.origin
	into.append_array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z,
		tint.r, tint.g, tint.b, tint.a, place.r, place.g, place.b, place.a])
