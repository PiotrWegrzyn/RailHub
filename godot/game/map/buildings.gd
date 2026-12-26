class_name MapBuildings
extends MapThings
## Every building where the rules say it stands: its model, or its field, or a plain box; from afar a dot.

const FIELD: Shader = preload("res://game/map/field.gdshader")
const DOT: Shader = preload("res://game/map/dot.gdshader")
## How far from the middle of a cell towards its back a field ends and its farmstead begins, in metres.
const HEADLAND := -3.5
const STEAD_AT := Vector3(-1.0, 0.0, -14.0)
## Farmsteads made only of the sides seen when their front runs away to the upper right; the rest face the lower left.
const SIDEWAYS: Array[String] = ["farmstead_wheat", "farmstead_orchard"]
const FIELD_SHARE := 0.93
## How much of the way to the sides of a cell on squares a field reaches: up to the roads there may be, or to the fence round it.
const IN_SQUARE := 6.0 / 7.0
const IN_FENCE := 0.78
## How far inside the sides of its cell what stands about a field on squares keeps, as a share, and how much nearer to its middle.
const BY_SQUARE := 1.2
const DRAWN_IN := 0.88
const WHEAT := "farm"
## How much higher a works' yard lies than it was laid, so that a minor river under it does not show through.
const YARD_UP := 0.012
## The barns of wheat farms by how likely each is, as most of all farms are of wheat (godot/blender/real_wheat_looks.py, real_wheat_barns.py).
const BARNS: Array[String] = ["farmstead_wheat", "farmstead_wheat_bank", "farmstead_wheat_brown", "farmstead_wheat", "farmstead_wheat_bank", "farmstead_wheat_white"]
## How far inside the sides of its cell all in a yard keeps, as a share.
const YARD_WITHIN := 1.22
## The same inside a fence of its own.
const FENCED_SHARE := 0.8
## How far from the middle of a street a field beside it ends, from that of a track and from the side of its cell past which
## there is water, in metres.
const BESIDE_STREET := 7.4
const BESIDE_TRACK := 3.4
const BESIDE_WATER := 9.5
## How far from the middle of its cell towards any side of it a building reaches at most, and how near it comes to the middle
## of a track, in metres.
const WITHIN := 29.4
const OFF_TRACK := 3.2
## How far off its place a building that doesn't fit there is stood, in what steps and how many ways, and how many metres
## off are as bad as a metre of it where it should not be.
const MOVED_UP_TO := 15.0
const MOVED_BY := 1.5
const MOVED_WAYS := 16
const BADLY_STOOD := 4.0

var cards: Cards
var land: MapLand
## What track there is, on the ground and on guideways.
var tracks: Array[MapLines] = []
## Everything with no model of its own and where its name goes: {cell: [[name, place above it]]}.
var named := {}
## Every building by its cell, those of a kind in the order they were built: [[kind, where it stands, or its farmstead,
## how high it is, what it takes up of the plain, its model and the way that is turned]].
var roofs := {}
## What shows of every building from afar, by its cell, those of a kind in the order they were built: [[kind, where it stands,
## its colour, how far its dot reaches]].
var dots := {}
## The small things that stand in a cell with what is built there, by name x, y and the way each is turned, three each, for
## the streets to show with their own.
var things := {}
## The cells whose ground is laid as one with what stands there (MapYards), so that the streets wear none of it away, each with
## the minor rivers through it, over which no fence stands.
var yards := {}
var _fields := {}
## Where those stand that don't fit in their place, from the middle of their cell, by what they take up and that place.
var _fitted := {}
var _boxes := {}
var _far := MultiMeshInstance3D.new()
var _far_stale := false
## Whether buildings are so far that only their dots show.
var from_afar := false


func _ready() -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.use_custom_data = true
	var quad := QuadMesh.new()
	var paint := ShaderMaterial.new()
	paint.shader = DOT
	quad.material = paint
	many.mesh = quad
	_far.multimesh = many
	_far.layers = MapLayers.DOTS
	_far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_far.extra_cull_margin = 16384.0
	add_child(_far)


func forget(cell: Vector2i) -> void:
	clear(cell)
	named.erase(cell)
	roofs.erase(cell)
	things.erase(cell)
	yards.erase(cell)
	if dots.erase(cell):
		_far_stale = true


func stands_in(cell: Vector2i) -> bool:
	return dots.has(cell)


## Stands one building as the core's "standing" gives it.
func stand(one: Dictionary) -> void:
	var cell: Vector2i = one.cell
	var kind: String = one.kind
	var at := Vector3(one.x, 0.0, one.y) * Core.METRES
	_far_stale = true
	dots.get_or_add(cell, []).append([kind, at, MapKinds.colour(kind), MapKinds.dot(kind)])
	var sort := MapYards.sort_of(kind, land.warmth[land.index_of(cell)] > 0.0)
	if MapYards.lays_out(sort):
		_lay_out(cell, kind, sort, Vector2.ZERO if int(one.space) == 6 else Vector2(at.x, at.z) - land.centres[land.index_of(cell)])
		return
	if not MapKinds.stead(kind).is_empty():
		_farm(cell, kind)
		return
	if MapKinds.is_field(kind):
		_sow(cell, kind)
		return
	if not MapKinds.port(kind).is_empty() and land.wet_sides(land.index_of(cell)) != 0:
		_port(cell, kind, at)
		return
	var model := MapKinds.model(kind, int(one.look))
	var size: Vector3 = MapKinds.BOXES[int(one.space)]
	var body := Models.mesh(model) if Models.has(model) else _box(kind, size)
	var room := Transform3D(_front(one), Vector3.ZERO) * body.get_aabb()
	# what takes its whole cell is laid out for it and stands in its very middle
	var spot := Vector2(at.x, at.z) if int(one.space) == 6 else _fit(cell, Rect2(room.position.x, room.position.z, room.size.x, room.size.z), Vector2(at.x, at.z))
	at = Vector3(spot.x, 0.0, spot.y)
	if Models.has(model):
		_model(cell, kind, model, Transform3D(_front(one), at))
		return
	put_model(cell, body, Transform3D(_front(one), at))
	_roof_over(cell, kind, body, Transform3D(_front(one), at))
	named.get_or_add(cell, []).append([kind, at + Vector3(0, size.y, 0)])


## Where a building that takes up so much of the plain round its place stands: as near to that as it keeps inside the
## streets along its cell, off track and off what stands there already, or as good as does.
func _fit(cell: Vector2i, foot: Rect2, place: Vector2) -> Vector2:
	var here := land.centres[land.index_of(cell)]
	var lines := _tracks_near(cell)
	var least := _misfit(cell, here, foot, place, lines) * BADLY_STOOD
	if least == 0.0:
		return place
	var alone := lines.is_empty() and not roofs.has(cell)
	var key := [foot, (place - here).snappedf(0.1)]
	if alone and _fitted.has(key):
		return here + _fitted[key]
	var best := place
	for ring in range(1, int(MOVED_UP_TO / MOVED_BY) + 1):
		if least <= ring * MOVED_BY:
			break
		for k in MOVED_WAYS:
			var spot := place + Vector2.from_angle(TAU * k / MOVED_WAYS) * ring * MOVED_BY
			var costs := _misfit(cell, here, foot, spot, lines) * BADLY_STOOD + ring * MOVED_BY
			if costs < least:
				least = costs
				best = spot
	if alone:
		_fitted[key] = best - here
	return best


## By how many metres in all a building at a place reaches out of its cell, over track and into what stands there.
func _misfit(cell: Vector2i, here: Vector2, foot: Rect2, place: Vector2, lines: Array[PackedVector2Array]) -> float:
	var room := Rect2(foot.position + place, foot.size)
	var half := foot.size / 2.0
	var middle := room.get_center()
	var found := 0.0
	for way in land.ways:
		var out := way.normalized()
		found += maxf((middle - here).dot(out) + absf(out.x) * half.x + absf(out.y) * half.y - WITHIN, 0.0)
	for line in lines:
		var gap := INF
		for spot in line:
			gap = minf(gap, ((spot - middle).abs() - half).max(Vector2.ZERO).length_squared())
		found += maxf(OFF_TRACK - sqrt(gap), 0.0)
	for roof: Array in roofs.get(cell, []):
		var both := room.intersection(roof[3])
		found += minf(both.size.x, both.size.y)
	return found


func _tracks_near(cell: Vector2i) -> Array[PackedVector2Array]:
	var found: Array[PackedVector2Array] = []
	for one in tracks:
		found.append_array(one.near(cell))
	return found


func _model(cell: Vector2i, kind: String, model: String, where: Transform3D) -> void:
	var body := Models.mesh(model)
	put_model(cell, body, where, Models.mesh(model, "fine"))
	var ground := Models.mesh(model, "ground")
	if ground != null:
		put(cell, ground, where.translated(Vector3.UP * YARD_UP), MapLayers.ALWAYS, false)
		keep_off(cell, ground, where)
	_roof_over(cell, kind, body, where)


## A port faces the side of its cell with the most water on either side of it, and of those as good the one nearest the viewer.
## A quay runs along every side with water past it, round the corner where there are two.
func _port(cell: Vector2i, kind: String, at: Vector3) -> void:
	var made := MapKinds.port(kind)
	var i := land.index_of(cell)
	var wet := land.wet_sides(i)
	var past := {}
	for k in land.sides:
		if wet >> k & 1:
			past[roundi(rad_to_deg(Vector2(land.ways[k].x, -land.ways[k].y).angle()) + 360.0) % 360] = land.ways[k].normalized()
	var front := -1
	var most := -INF
	@warning_ignore("integer_division")
	var next := 360 / land.sides
	for way: int in past:
		var towards: Vector2 = past[way]
		var room := float(past.has((way + next) % 360)) + float(past.has((way + 360 - next) % 360)) + 0.28 * towards.dot(Vector2.ONE)
		if room > most:
			most = room
			front = way
	if not made.facing.has(str(front)):
		# on squares, whose sides the models are not made for: the one facing east, turned, and no quays
		_model(cell, kind, made.facing["0"], Transform3D(Basis(Vector3.UP, deg_to_rad(maxi(front, 0))), at))
		return
	_model(cell, kind, made.facing[str(front)], Transform3D(Basis.IDENTITY, at))
	if land.sides != 6:
		return
	for way: int in past:
		var turned := Transform3D(Basis(Vector3.UP, deg_to_rad(way)), at)
		# the dock of the biggest opens to the water
		if kind != "mega port" or way != front:
			put(cell, Models.mesh(made.quay), turned, MapLayers.BODIES)
		if past.has((way + 300) % 360):
			put(cell, Models.mesh(made.corner), turned, MapLayers.BODIES)


## How much of the way to the sides of its cell the field of a kind reaches, which on hexagons is that share.
func _share_of(kind: String, share: float) -> float:
	return share if land.sides != 4 else IN_FENCE if StreetWorks.fenced(kind) else IN_SQUARE


## The track of a cell and of those round it that comes near enough to run into its field.
func _lines_by(cell: Vector2i, i: int) -> Array[PackedVector2Array]:
	return _tracks_near(cell).filter(func(line: PackedVector2Array) -> bool: return Array(line).any(func(spot: Vector2) -> bool: return spot.distance_to(land.centres[i]) < land.reach + BESIDE_TRACK))


## A farm or a camp that takes up its whole cell (MapYards), or two sixths of it about a `middle` of its own. Those with nothing running
## through them come in so many looks.
func _lay_out(cell: Vector2i, kind: String, sort: String, middle: Vector2) -> void:
	var i := land.index_of(cell)
	var through := _through(i, _lines_by(cell, i))
	var luck := MapYards.luck_of(cell, kind)
	var lies_in := "" if land.warmth[i] <= 0.0 else "desert" if land.lands[i].g > 0.5 else "jungle"
	var key: Array = [sort, land.wet_sides(i), luck, middle.snappedf(0.1), lies_in]
	if not through.is_empty():
		key.append_array([i, through])
	var room := PackedVector2Array()
	if MapCropYards.SOWN.has(sort):
		key.append(land.streets[i])
		for corner in land.corners:
			room.append(corner * _share_of(kind, MapCropYards.SOWN[sort].share))
		room = Geometry2D.intersect_polygons(room, land.beside_streets(i, BESIDE_STREET, BESIDE_WATER))[0]
	if not _fields.has(key):
		_fields[key] = MapYards.laid(sort, land.ways, land.wet_sides(i), through, luck, room, middle, lies_in)
		if not _fields[key].trees.is_empty():
			_fields[key].merge(_planted(_fields[key].trees), true)
	var made: Dictionary = _fields[key]
	var where := Transform3D(Basis.IDENTITY, Core.place(cell))
	keep_off(cell, made.kept, where)
	for soil: ArrayMesh in made.get("soils", []):
		put(cell, soil, where, MapLayers.ALWAYS, false)
	for rows: ArrayMesh in made.get("rows", []):
		if rows != null:
			put(cell, rows, where, MapLayers.PLANTS, false)
	put(cell, made.ground, where, MapLayers.ALWAYS, false)
	for house: Array in made.houses:
		var body := Models.mesh(house[0])
		put_model(cell, body, where * house[1], Models.mesh(house[0], "fine"))
		# the first is the farm as far as all that points one out knows
		if house == made.houses[0]:
			_roof_over(cell, kind, body, where * house[1])
	_stand_trees(cell, made, where)
	var here: Dictionary = things.get(cell, {})
	for name_: String in made.things:
		var row: PackedFloat32Array = made.things[name_].duplicate()
		for k in range(0, row.size(), 3):
			row[k] += where.origin.x
			row[k + 1] += where.origin.z
		here[name_] = here.get(name_, PackedFloat32Array()) + row
	things[cell] = here
	yards[cell] = _through(i, [])


## A farm of the previous game (MapFarms).
func _farm(cell: Vector2i, kind: String) -> void:
	var i := land.index_of(cell)
	var lines := _tracks_near(cell).filter(func(line: PackedVector2Array) -> bool: return Array(line).any(func(spot: Vector2) -> bool: return spot.distance_to(land.centres[i]) < land.reach + BESIDE_TRACK))
	var hot := land.warmth[i] > 0.0
	var stead := MapKinds.stead(kind, hot)
	var yard := MapFarms.stands(land, i, stead, lines, OFF_TRACK)
	# rows run one way or the other from cell to cell
	var way := (cell.x * 7 + cell.y * 13) % 2
	var key: Array = [kind, land.streets[i], land.wet_sides(i), hot, way]
	if land.streams[i] != 0 or not lines.is_empty():
		key.append_array([i, land.bends[i], lines])
	if not _fields.has(key):
		var share := _share_of(kind, FENCED_SHARE if StreetWorks.fenced(kind) else FIELD_SHARE)
		var room := PackedVector2Array()
		for corner in land.corners:
			room.append(corner * share)
		room = Geometry2D.intersect_polygons(room, land.beside_streets(i, BESIDE_STREET, BESIDE_WATER))[0]
		_fields[key] = MapFarms.field(MapKinds.FIELDS[kind], MapCrops.of(kind, hot), stead, yard, way, room, _through(i, lines))
	var made: Dictionary = _fields[key]
	var where := Transform3D(Basis.IDENTITY, Core.place(cell))
	keep_off(cell, made.kept, where)
	put(cell, made.ground, where, MapLayers.ALWAYS, false)
	if made.get("rows") != null:
		put(cell, made.rows, where, MapLayers.PLANTS, false)
	if made.has("trees"):
		put(cell, made.trees, where, MapLayers.BODIES, false)
		var shade := put(cell, made.shade, where, MapLayers.BODIES)
		RenderingServer.instance_geometry_set_cast_shadows_setting(shade, RenderingServer.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	_model(cell, kind, stead.model, where.translated(yard))


func _roof_over(cell: Vector2i, kind: String, body: Mesh, where: Transform3D) -> void:
	var room := where * body.get_aabb()
	roofs.get_or_add(cell, []).append([kind, where.origin, room.end.y, Rect2(room.position.x, room.position.z, room.size.x, room.size.z), body, where.basis])


## Where in a cell a building of a kind stands, the nearest to a place on the plain, up so much of its height;
## the place itself where none does.
func roof(cell: Vector2i, kind: Variant, near: Vector3, up := 1.0) -> Vector3:
	var found := near
	var least := INF
	for one: Array in roofs.get(cell, []):
		var away := near.distance_squared_to(one[1])
		if one[0] == kind and away < least:
			least = away
			found = one[1] + Vector3.UP * one[2] * up
	return found


## The building a point of the window lies on, of those standing one before another the nearest to the viewer:
## {cell, kind}; empty where it lies on none. Its own shape counts, not the box round it.
func hit(view: Camera3D, pixel: Vector2) -> Dictionary:
	var from := view.project_ray_origin(pixel)
	var way := view.project_ray_normal(pixel)
	var found := {}
	var least := INF
	for cell: Vector2i in roofs:
		for one: Array in roofs[cell]:
			var foot: Rect2 = one[3]
			if AABB(Vector3(foot.position.x, 0.0, foot.position.y), Vector3(foot.size.x, one[2], foot.size.y)).intersects_ray(from, way) == null:
				continue
			var stands := Transform3D(one[5], one[1])
			var shape: TriangleMesh = one[4].generate_triangle_mesh()
			var met: Dictionary = {} if shape == null else shape.intersect_ray(stands.affine_inverse() * from, stands.basis.inverse() * way)
			if not met.is_empty() and from.distance_squared_to(stands * met.position) < least:
				least = from.distance_squared_to(stands * met.position)
				found = {"cell": cell, "kind": one[0]}
	return found


## The kind of the building of a cell standing nearest to a place on the plain, or "" where none stands there.
func nearest(cell: Vector2i, near: Vector3) -> String:
	var found := ""
	var least := INF
	for one: Array in dots.get(cell, []):
		var away := near.distance_squared_to(one[1])
		if away < least:
			least = away
			found = one[0]
	return found


## A long building lies across the way from the middle of its cell to it, its front never away from the viewer.
func _front(one: Dictionary) -> Basis:
	if int(one.space) != 3:
		return Basis.IDENTITY
	return Basis(Vector3.UP, PI / 2.0) if absf(cos(float(one.facing))) > 0.75 else Basis.IDENTITY


func _box(kind: String, size: Vector3) -> Mesh:
	if not _boxes.has(kind):
		var paint := StandardMaterial3D.new()
		paint.albedo_color = MapKinds.colour(kind)
		paint.roughness = 1.0
		paint.metallic_specular = 0.1
		var roof := paint.duplicate()
		roof.albedo_color = paint.albedo_color.darkened(0.25)
		var made := ArrayMesh.new()
		for part: Array in [[size, 0.0, paint], [Vector3(size.x + 0.8, 0.7, size.z + 0.8), size.y, roof]]:
			var cube := BoxMesh.new()
			cube.size = part[0]
			var st := SurfaceTool.new()
			st.append_from(cube, 0, Transform3D(Basis.IDENTITY, Vector3(0, part[1] + part[0].y / 2.0, 0)))
			st.set_material(part[2])
			st.commit(made)
		_boxes[kind] = made
	return _boxes[kind]


func _sow(cell: Vector2i, kind: String) -> void:
	var field: Dictionary = MapKinds.FIELDS[kind]
	var i := land.index_of(cell)
	var lines := _tracks_near(cell).filter(func(line: PackedVector2Array) -> bool: return Array(line).any(func(spot: Vector2) -> bool: return spot.distance_to(land.centres[i]) < land.reach + BESIDE_TRACK))
	var key: Array = [kind, land.streets[i], land.wet_sides(i)]
	var look := absi(hash(cell)) % 16
	if kind == WHEAT:
		key.append(look)
	if land.streams[i] != 0 or not lines.is_empty():
		key.append_array([i, land.bends[i], lines])
	var free := func(spot: Vector2) -> bool: return _clear_of_all(i, spot, lines, 1.0 if land.sides != 4 else BY_SQUARE)
	if not _fields.has(key) and land.sides == 4 and MapPainted.paints(kind):
		var drawn := MapPainted.field(kind, look, land.beside_streets(i, BESIDE_STREET, BESIDE_WATER), _through(i, lines))
		_fields[key] = {"ground": drawn.mesh, "kept": _raised(drawn.kept, 0.0, null), "painted": true}
		_fields[key].merge(_wheat_trees(look, free))
	if not _fields.has(key):
		var lands := _lands(field, _share_of(kind, FENCED_SHARE if StreetWorks.fenced(kind) else FIELD_SHARE), land.beside_streets(i, BESIDE_STREET, BESIDE_WATER), _through(i, lines), look)
		_fields[key] = _wheat(lands, look, free) if kind == WHEAT else _field(field, lands)
	var where := Transform3D(Basis.IDENTITY, Core.place(cell))
	var made: Dictionary = _fields[key]
	keep_off(cell, made.get("kept", made.ground), where)
	if made.has("painted"):
		if made.ground != null:
			put(cell, made.ground, where, MapLayers.ALWAYS, false)
	elif kind == WHEAT:
		_stand_wheat(cell, made, where * Transform3D(Basis(Vector3.UP, -float(made.askew)) * _stead_way(field), Vector3.ZERO))
		for one: ArrayMesh in made.get("soils", []):
			put(cell, one, where, MapLayers.ALWAYS, false)
	else:
		put(cell, made.ground, where, MapLayers.ALWAYS, false)
	_stand_trees(cell, made, where)
	if made.get("rows") != null:
		put(cell, made.rows, where, MapLayers.PLANTS, false)
	var way := _stead_way(field)
	var stead := way * _clear_stead(i, field, lines)
	if Models.has(field.stead):
		var barn := BARNS[absi(hash([cell, kind])) % BARNS.size()] if kind == WHEAT else ""
		_model(cell, kind, barn if Models.has(barn) else field.stead, where * Transform3D(way, stead))
	if kind == WHEAT:
		var here := {}
		for one: Array in MapWheat.things(look):
			# the harvest of a painted field is in its picture
			if made.has("painted") and (String(one[0]).begins_with("hay_wagon") or one[0] == "straw_rick_0"):
				continue
			var spot := way * Vector3(one[1].x, 0.0, one[1].y)
			if one[1].y < MapWheat.STEAD_AT.z / 2.0:
				spot += stead - way * MapWheat.STEAD_AT
			if _clear_of_all(i, Vector2(spot.x, spot.z), lines, 1.08 if land.sides != 4 else BY_SQUARE):
				here[one[0]] = here.get(one[0], PackedFloat32Array()) + PackedFloat32Array([where.origin.x + spot.x, where.origin.z + spot.z, fposmod(roundf((one[2] - 90.0) / 15.0) * 15.0, 360.0)])
		things[cell] = here
	if field.stead == "farmstead_wheat":
		put(cell, MapWheat.yard(), where * Transform3D(way, stead), MapLayers.BODIES, false)
		if kind == WHEAT:
			put(cell, MapWheat.load_(), where * Transform3D(way, stead), MapLayers.BODIES, false)
	if field.stead == "barn":
		named.get_or_add(cell, []).append([kind, where.origin + stead + Vector3(0, 14, 0)])


## Circles over what a building stands on, the x and y of the middle of each and how far it reaches, in metres, for a
## minor river to keep off.
func feet(kind: String, middle: Vector2, space: int, hot: bool) -> PackedVector3Array:
	var sort := MapYards.sort_of(kind, hot)
	if MapYards.lays_out(sort):
		return PackedVector3Array(MapYards.FEET[sort].map(func(one: Vector3) -> Vector3: return one + Vector3(middle.x, middle.y, 0.0)))
	var stead := MapKinds.stead(kind)
	if stead.is_empty() and not MapKinds.is_field(kind):
		return PackedVector3Array([Vector3(middle.x, middle.y, MapKinds.DRY[space])])
	var found := PackedVector3Array()
	for one in MapFarms.feet(stead, stead.at) if not stead.is_empty() else _yard(MapKinds.FIELDS[kind]):
		found.append(one + Vector3(middle.x, middle.y, 0.0))
	return found


## The same over the buildings of a farmstead where it stands by itself, from the middle of its cell.
static func _yard(field: Dictionary) -> PackedVector3Array:
	var way := _stead_way(field)
	var found := PackedVector3Array()
	for one: Vector3 in MapKinds.YARDS[field.stead]:
		var at := way * (_stead_at(field) + Vector3(one.x, 0.0, one.y))
		found.append(Vector3(at.x, at.z, one.z))
	return found


## What runs through a field from the middle of its cell, each the outline of a strip of the plain: its minor rivers and
## the track beside it.
func _through(i: int, lines: Array[PackedVector2Array]) -> Array[PackedVector2Array]:
	var found: Array[PackedVector2Array] = []
	for pair: Array in land.brooks_of(i):
		var water: PackedVector2Array = pair[0].duplicate()
		var back: PackedVector2Array = pair[1].duplicate()
		back.reverse()
		water.append_array(back)
		found.append(water)
	for line in lines:
		found.append_array(Geometry2D.offset_polyline(Transform2D(0.0, -land.centres[i]) * line, BESIDE_TRACK, Geometry2D.JOIN_MITER))
	return found


## Where along the back of its field a farmstead stands: where the least of its yard is in a minor river or on track, and
## as near to its own place as that lets it.
func _clear_stead(i: int, field: Dictionary, lines: Array[PackedVector2Array]) -> Vector3:
	var at_best := _stead_at(field)
	var best := at_best
	if land.streams[i] == 0 and lines.is_empty():
		return best
	var way := _stead_way(field)
	var yard := _yard(field)
	var brooks := land.brooks_of(i)
	var least := INF
	for aside: float in [0.0, 4.0, -4.0, 8.0, -8.0, 12.0, -12.0, 16.0, -16.0, 20.0, -20.0]:
		var by := way * Vector3(aside, 0.0, 0.0)
		var wet := absf(aside) * 0.02
		for one in yard:
			var at := Vector2(one.x + by.x, one.y + by.z)
			if not Geometry2D.is_point_in_polygon(at * 1.15, land.corners):
				wet += 4.0
			for pair: Array in brooks:
				var room := INF
				for n in pair[0].size():
					room = minf(room, at.distance_to((pair[0][n] + pair[1][n]) / 2.0))
				wet += maxf(one.z + MapLand.STREAM_WIDE + 1.0 - room, 0.0)
			for line in lines:
				var room := INF
				for place in line:
					room = minf(room, at.distance_to(place - land.centres[i]))
				wet += 3.0 * maxf(one.z + OFF_TRACK - room, 0.0)
		if wet < least:
			least = wet
			best = at_best + Vector3(aside, 0.0, 0.0)
	return best


static func _stead_way(field: Dictionary) -> Basis:
	return Basis(Vector3.UP, PI / 2.0) if field.stead in SIDEWAYS else Basis.IDENTITY


## Where a farmstead stands from the middle of its cell, before it is turned.
static func _stead_at(field: Dictionary) -> Vector3:
	return MapWheat.STEAD_AT if field.stead == "farmstead_wheat" else STEAD_AT


## The outlines of a field, up to the streets and the water along its cell and to what runs through it (`_through`); every
## cell with none of these and of the same luck has the same.
func _lands(field: Dictionary, share: float, room: PackedVector2Array, through: Array[PackedVector2Array], luck: int) -> Array[PackedVector2Array]:
	var outline := PackedVector2Array()
	for corner in land.corners:
		outline.append(corner * share)
	outline = Geometry2D.intersect_polygons(outline, room)[0]
	if field.stead == "farmstead_wheat":
		var hand := MapYard.new()
		hand.rng.seed = hash([luck, "wheat"])
		# how much further than it must the meadow comes in beside the farmstead, before it and at the field's near end
		var less := Vector3(hand.rng.randf_range(0.0, 10.0), hand.rng.randf_range(0.0, 5.0), hand.rng.randf_range(0.0, 9.0)) if land.sides == 4 else Vector3.ZERO
		var yard := PackedVector2Array()
		for corner in MapWheat.yard_of(luck):
			var by := Vector2(less.x if corner.x > 18.0 and corner.x < 59.0 else 0.0, 0.0 if corner.y < -59.0 else less.z if corner.x < -19.0 else less.y)
			var turned: Vector3 = _stead_way(field) * Vector3(corner.x + by.x, 0.0, corner.y + by.y)
			yard.append(Vector2(turned.x, turned.z))
		var lands := Geometry2D.clip_polygons(outline, yard)
		if land.sides == 4:
			for k in lands.size():
				lands[k] = hand.by_hand(lands[k], 3.0, 6.0)
		return _clipped(lands, through)
	var far := 200.0
	var before := PackedVector2Array()
	for corner in [Vector3(-far, 0, HEADLAND), Vector3(far, 0, HEADLAND), Vector3(far, 0, far), Vector3(-far, 0, far)]:
		var turned: Vector3 = _stead_way(field) * corner
		before.append(Vector2(turned.x, turned.z))
	return _clipped(Geometry2D.intersect_polygons(outline, before), through)


## What is left of some outlines of the plain without some strips.
static func _clipped(lands: Array[PackedVector2Array], through: Array[PackedVector2Array]) -> Array[PackedVector2Array]:
	for strip in through:
		var clear_: Array[PackedVector2Array] = []
		for one in lands:
			clear_.append_array(Geometry2D.clip_polygons(one, strip))
		lands = clear_
	return lands


## Whether a spot in the yard of a cell, from its middle, is clear of its sides, its minor rivers and track.
func _clear_of_all(i: int, spot: Vector2, lines: Array[PackedVector2Array], within := YARD_WITHIN) -> bool:
	# the shore wanders into the cell: past which there is water, no nearer to that side than a field is
	var wet := land.wet_sides(i)
	for k in land.sides:
		if wet >> k & 1 and spot.dot(land.ways[k].normalized()) > land.ways[k].length() - BESIDE_WATER:
			return false
	return Geometry2D.is_point_in_polygon(spot * within, land.corners) and not _through(i, lines).any(func(strip: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(spot, strip))


## A field of wheat, in some looks being reaped, the ground it keeps the meadow off and the trees about it, where `free` has it
## that a spot is.
func _wheat(lands: Array[PackedVector2Array], look: int, free: Callable) -> Dictionary:
	var turned: Array[PackedVector2Array] = []
	var kept: Array[PackedVector2Array] = []
	var into := Transform2D(Vector2(0, 1), Vector2(-1, 0), Vector2.ZERO)
	var askew := MapWheat.askew(look) if land.sides == 4 else 0.0
	var run := Vector2(0.0, -1.0).rotated(askew)
	var laid := Transform2D(-run.angle(), Vector2.ZERO)
	for one in lands:
		turned.append(laid * one)
		kept.append_array(Geometry2D.offset_polygon(one, 1.0))
	var made := MapWheat.field(turned, look, land.sides == 4).merged({"kept": _raised(kept, 0.0, null), "askew": askew})
	if made.has("standing"):
		var standing: Array[PackedVector2Array] = []
		for one: PackedVector2Array in made.standing:
			standing.append(laid.affine_inverse() * one)
		var how := {"winding": 0.5, "luck": look, "ends": 1.2}
		made.rows = MapCrops.rows(standing, MapCrops.row("wheat"), run, PackedVector3Array(), how)
		made.soils = standing.map(func(one: PackedVector2Array) -> ArrayMesh: return MapFarms.soil(MapWheat.LOOK, MapCrops.row("wheat"), run, one, [one] as Array[PackedVector2Array], how.winding))
	made.merge(_wheat_trees(look, free))
	return made


## The trees and bushes about a field of wheat, where `free` has it that a spot is.
func _wheat_trees(look: int, free: Callable) -> Dictionary:
	var into := Transform2D(Vector2(0, 1), Vector2(-1, 0), Vector2.ZERO)
	var trees := []
	for tree: Dictionary in MapWheat.trees(look):
		var on: Vector2 = into.affine_inverse() * tree.on * (1.0 if land.sides != 4 else DRAWN_IN)
		if free.call(on):
			tree.at = Vector3(on.x, 0.0, on.y)
			trees.append(tree)
	return {} if trees.is_empty() else _planted(trees)


func _stand_wheat(cell: Vector2i, made: Dictionary, where: Transform3D) -> void:
	for part: String in ["ground", "top"]:
		if made.get(part) != null:
			put(cell, made[part], where, MapLayers.ALWAYS, false)
	for part: String in ["rims", "sheaves"]:
		if made.get(part) != null:
			put(cell, made[part], where, MapLayers.BODIES, false)
	if made.has("reapers"):
		put(cell, Models.mesh("reapers"), where * Transform3D(Basis.IDENTITY, made.reapers), MapLayers.BODIES)


## What a field of a kind is made of.
func _field(field: Dictionary, lands: Array[PackedVector2Array]) -> Dictionary:
	var paint := ShaderMaterial.new()
	paint.shader = FIELD
	paint.set_shader_parameter("crop", Color.html(field.crop))
	paint.set_shader_parameter("soil", Color.html(field.soil))
	paint.set_shader_parameter("apart", field.apart)
	paint.set_shader_parameter("covers", field.get("covers", 0.6))
	var made := {"ground": _raised(lands, field.get("high", 0.08), paint)}
	if field.has("trees"):
		var rng := RandomNumberGenerator.new()
		rng.seed = hash(field.trees)
		var trees := []
		var box := Rect2(lands[0][0], Vector2.ZERO)
		for one in lands:
			for corner in one:
				box = box.expand(corner)
		var apart := 8.2
		for x in range(int(box.size.x / apart) + 1):
			for z in range(int(box.size.y / apart) + 1):
				var spot := box.position + Vector2(x + 0.5 * (z % 2) + 0.3, z + 0.5) * apart
				if not lands.any(func(one: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(spot, one) and Geometry2D.is_point_in_polygon(spot * 1.08, one)):
					continue
				var tone := rng.randf_range(0.46, 0.54)
				trees.append({"kind": field.trees[(x + 2 * z) % field.trees.size()], "s": rng.randf_range(0.78, 0.95), "at": Vector3(spot.x, 0.0, spot.y), "tint": Color(tone, tone, tone, 0.15)})
		made.merge(_planted(trees))
	if Models.has(field.get("row", "")):
		made.rows = _rows(lands, field)
	return made


## Stands the trees of what `_planted` made and their shade, if it has any.
func _stand_trees(cell: Vector2i, made: Dictionary, where: Transform3D) -> void:
	if not made.has("stood"):
		return
	for paint: ShaderMaterial in made.stood:
		put(cell, made.stood[paint], where, MapLayers.BODIES, false, paint)
	var shade := put(cell, made.shade, where, MapLayers.BODIES)
	RenderingServer.instance_geometry_set_cast_shadows_setting(shade, RenderingServer.SHADOW_CASTING_SETTING_SHADOWS_ONLY)


## Trees, each as `Cards.patch` takes them, as a mesh for each of their paints ("stood"), and what throws their shade.
func _planted(trees: Array) -> Dictionary:
	trees.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.x + a.at.z < b.at.x + b.at.z)
	var stood := {}
	var shades := {}
	for tree: Dictionary in trees:
		stood.get_or_add(cards.paint_alone(tree.kind), []).append(tree)
		for shade: Array in MapWoods.shades_of(cards, tree.at, tree.kind, tree.s, true):
			shades.get_or_add(shade[0], []).append(shade[1])
	for paint: ShaderMaterial in stood:
		stood[paint] = Cards.patch(stood[paint], cards)
	return {"stood": stood, "shade": MapWoods._shade_of(shades.keys().map(func(outline: PackedVector2Array) -> Array: return [outline, shades[outline]]))}


## A low prism over each outline, its sides leaning in a little.
func _raised(outlines: Array[PackedVector2Array], high: float, paint: Material) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for outline in outlines:
		var first := verts.size()
		var many := outline.size()
		for corner in outline:
			verts.append(Vector3(corner.x, high, corner.y))
		for corner in outline:
			verts.append(Vector3(corner.x, 0.0, corner.y) * 1.005)
		for k in 2 * many:
			normals.append(Vector3.UP)
			uvs.append(Vector2.ZERO)
		for k in Geometry2D.triangulate_polygon(outline):
			index.append(first + k)
		for k in many:
			var n := (k + 1) % many
			index.append_array([first + k, first + n, first + many + k, first + n, first + many + n, first + many + k])
	var mesh := MapLand._mesh(verts, normals, uvs, index)
	mesh.surface_set_material(0, paint)
	return mesh


## The crop plant by plant, in rows of pieces ten metres long.
func _rows(outlines: Array[PackedVector2Array], field: Dictionary) -> MultiMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var places: Array[Transform3D] = []
	var lo := INF
	var hi := -INF
	for outline in outlines:
		for corner in outline:
			lo = minf(lo, corner.y)
			hi = maxf(hi, corner.y)
	var z: float = lo + field.rows
	while z < hi - field.rows:
		var across := PackedVector2Array([Vector2(-200, z), Vector2(200, z)])
		for outline in outlines:
			for cut in Geometry2D.intersect_polyline_with_polygon(across, outline):
				var from := minf(cut[0].x, cut[-1].x)
				var long := absf(cut[0].x - cut[-1].x)
				var pieces := maxi(1, roundi(long / 10.0))
				for k in pieces:
					var turn := Basis(Vector3.UP, PI if rng.randf() < 0.5 else 0.0) * Basis.from_scale(Vector3(long / pieces / 10.0, 1.0, 1.0))
					places.append(Transform3D(turn, Vector3(from + (k + 0.5) * long / pieces, 0.05, z)))
		z += field.rows
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = Models.mesh(field.row)
	many.instance_count = places.size()
	for k in places.size():
		many.set_instance_transform(k, places[k])
	return many


func _process(_delta: float) -> void:
	if not _far_stale or not from_afar:
		return
	_far_stale = false
	var buffer := PackedFloat32Array()
	for cell: Vector2i in dots:
		for one: Array in dots[cell]:
			var at: Vector3 = one[1]
			var paint: Color = one[2].srgb_to_linear()
			buffer.append_array([1.0, 0.0, 0.0, at.x, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, 1.0, at.z, paint.r, paint.g, paint.b, 1.0, one[3], 0.0, 0.0, 0.0])
	@warning_ignore("integer_division")
	_far.multimesh.instance_count = buffer.size() / 20
	if not buffer.is_empty():
		_far.multimesh.buffer = buffer
