extends RefCounted
## A maglev's guideway through a cell: a plain concrete beam under each of its tracks, on piers that stand
## clear of the rails it runs over.

const TOP := preload("res://track.gd").TOP
## The outline of the beam seen along it, from its top's middle: across and down, in metres.
const BEAM: Array[Vector2] = [Vector2(-1.46, 0.0), Vector2(1.46, 0.0), Vector2(1.46, -0.4), Vector2(0.65, -0.95), Vector2(0.65, -2.3), Vector2(-0.65, -2.3), Vector2(-0.65, -0.95), Vector2(-1.46, -0.4)]
const GROOVE := 0.42
const PIERS_APART := 18.0
const PIER := Vector2(1.6, 1.1)
## How far from the middle of the outer rails' track the legs of a pier over it stand.
const CLEAR := 4.4
## How far past a cell's edge a beam runs to meet the next.
const OVER := 0.05

static var _stone := StandardMaterial3D.new()


static func prepare() -> void:
	_stone.vertex_color_use_as_albedo = true
	_stone.vertex_color_is_srgb = true
	_stone.roughness = 1.0
	_stone.metallic_specular = 0.1
	_stone.cull_mode = BaseMaterial3D.CULL_DISABLED


## The parts of a cell's guideways as "track_lines" gives them, each [mesh or multimesh, material, layer, whether it
## throws a shadow].
static func parts(pieces: Array) -> Array:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for piece: Dictionary in pieces:
		var bed: String = piece.bed
		if bed == "tunnel":
			continue
		for path: Array in piece.paths:
			_beam(st, path)
			_piers(st, path, int(piece.over))
	st.generate_normals()
	return [[st.commit(), _stone, MapLayers.BODIES, true]] + MapStops.across(pieces, TOP)


static func _spots(path: Array) -> PackedVector3Array:
	var spots := PackedVector3Array()
	for i in range(0, path.size(), 3):
		spots.append(Vector3(path[i], float(path[i + 2]) + TOP - 0.03, path[i + 1]))
	spots[0] += (spots[0] - spots[1]).normalized() * OVER
	spots[-1] += (spots[-1] - spots[-2]).normalized() * OVER
	return spots


static func _beam(st: SurfaceTool, path: Array) -> void:
	var spots := _spots(path)
	var sides := PackedVector3Array()
	for i in spots.size():
		var way := spots[mini(i + 1, spots.size() - 1)] - spots[maxi(i - 1, 0)]
		sides.append(Vector3(-way.z, 0.0, way.x).normalized())
	st.set_smooth_group(-1)
	for i in spots.size() - 1:
		for k in BEAM.size():
			var a := BEAM[k]
			var b := BEAM[(k + 1) % BEAM.size()]
			st.set_color(Color8(196, 194, 188) if k == 0 else Color8(160, 158, 152))
			_four(st, spots[i] + sides[i] * a.x + Vector3.UP * a.y, spots[i] + sides[i] * b.x + Vector3.UP * b.y,
				spots[i + 1] + sides[i + 1] * b.x + Vector3.UP * b.y, spots[i + 1] + sides[i + 1] * a.x + Vector3.UP * a.y)
		st.set_color(Color8(70, 72, 80))
		var up := Vector3.UP * 0.02
		_four(st, spots[i] - sides[i] * GROOVE + up, spots[i] + sides[i] * GROOVE + up,
			spots[i + 1] + sides[i + 1] * GROOVE + up, spots[i + 1] - sides[i + 1] * GROOVE + up)


static func _piers(st: SurfaceTool, path: Array, over: int) -> void:
	var line := Curve3D.new()
	line.up_vector_enabled = false
	for spot in _spots(path):
		line.add_point(spot)
	var long := line.get_baked_length()
	var many := maxi(1, roundi(long / PIERS_APART))
	st.set_color(Color8(150, 148, 142))
	for k in many:
		var at := line.sample_baked(long * (k + 0.5) / many)
		var ahead := line.sample_baked(long * (k + 0.5) / many + 0.5) - at
		var way := Vector3(ahead.x, 0.0, ahead.z).normalized()
		var side := Vector3(-way.z, 0.0, way.x)
		var under := at.y - 2.3
		if over == 0:
			_block(st, Vector3(at.x, 0.0, at.z), side * PIER.x / 2.0, way * PIER.y / 2.0, -1.0, under)
			continue
		var out := 2.5 * (over - 1) + CLEAR
		for to: float in [-out, out]:
			_block(st, Vector3(at.x, 0.0, at.z) + side * to, side * PIER.y / 2.0, way * PIER.y / 2.0, -1.0, under)
		_block(st, Vector3(at.x, 0.0, at.z), side * (out + PIER.y / 2.0), way * PIER.y / 2.0, under - 1.2, under)


## An upright block round a place on the plain, from one height to another.
static func _block(st: SurfaceTool, at: Vector3, across: Vector3, along: Vector3, foot: float, head: float) -> void:
	var round_: Array[Vector3] = [at - across - along, at + across - along, at + across + along, at - across + along]
	for k in 4:
		var a := round_[k]
		var b := round_[(k + 1) % 4]
		_four(st, a + Vector3.UP * foot, b + Vector3.UP * foot, b + Vector3.UP * head, a + Vector3.UP * head)
	_four(st, round_[0] + Vector3.UP * head, round_[1] + Vector3.UP * head, round_[2] + Vector3.UP * head, round_[3] + Vector3.UP * head)


static func _four(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	for spot: Vector3 in [a, b, c, a, c, d]:
		st.add_vertex(spot)
