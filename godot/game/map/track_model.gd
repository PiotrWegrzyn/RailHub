extends "res://track.gd"
## The look trial's model of track, laid for one way it runs through a cell instead of a whole map: made
## once off the screen, on any thread, and then stood wherever track runs alike.

const GROUND_OF_ITS_OWN := "res://shaders/meadow.gdshaderinc"
const GROUND_HERE := "res://game/map/turf.gdshaderinc"
## In the shader of its ballast: where the stones are laid over the ground.
const LAID := "ALBEDO = mix(below, c, lies);"
## How far past a cell's edge track is laid to meet the next cell's, whose first point may lie as far in.
const OVER := 0.25
const WIRE_UP := 5.6
## How far in from where they stop wires are held by a mast, or from the end of the track there; how far it stands
## beside the track, and how far out the stay holding it reaches.
const ANCHOR_IN := 10.7
const BESIDE_STOP := 1.1
const MAST_ASIDE := 3.0
const STAY := 6.4

static var shared := {}

## For each run with wires over it, past which of its ends they go on.
var _wired := {}
## Whether tracks part or cross here.
var _meeting := false
var _stops := []


## The parts made, each [mesh or multimesh, material, layer, whether it throws a shadow].
func parts() -> Array:
	var found := []
	for one: GeometryInstance3D in get_children():
		var layer := MapLayers.TRACK_BED
		if one in near:
			layer = MapLayers.TRACK_SOLID
		elif one in far:
			layer = MapLayers.TRACK_BARS
		elif one in small:
			layer = MapLayers.TRACK_SMALL
		elif one.has_meta("layer"):
			layer = one.get_meta("layer")
		var base: Resource = one.multimesh if one is MultiMeshInstance3D else one.mesh
		found.append([base, one.material_override, layer, one.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF])
	return found + _stops


## Lays a cell's track as "track_lines" gives it.
func lay_cell(pieces_there: Array) -> void:
	var lines: Array[Curve3D] = []
	var starts_open: Array[bool] = []
	var ends_open: Array[bool] = []
	for piece: Dictionary in pieces_there:
		var bed: String = piece.bed
		if bed == "tunnel":
			continue
		var paths: Array = piece.paths
		var width: int = piece.width
		for k in paths.size():
			if piece.electric:
				_wired[lines.size()] = piece.wired_on
			lines.append(_curve(paths[k], piece.open[0], piece.open[1]))
			starts_open.append(k < width and piece.open[0])
			ends_open.append(k < width and piece.open[1])
	rng.seed = 1850
	for k in lines.size():
		var run := _run(lines[k])
		run.open_start = starts_open[k]
		run.open_end = ends_open[k]
		runs.append(run)
	_find_turnouts()
	for r in runs.size():
		for i in range(0, runs[r].at.size(), 8):
			grid.get_or_add(Vector2i((runs[r].at[i] / 6.0).floor()), []).append(Vector2i(r, i))
	_materials(Vector3.UP)
	_meeting = pieces_there.size() > 1 or not turnouts.is_empty()
	for run in runs:
		_bank(run)
	for t in turnouts:
		_turnout(t)
	for run in runs:
		_plain_rails(run)
		_plain_sleepers(run)
	for key: Vector2i in pieces:
		_make(pieces[key])
	if not _wired.is_empty():
		_wire()
	_stops = MapStops.across(pieces_there, BED)


## Where two tracks part so close to the cell's edge that their rails never cross in it, both are laid whole.
func _find_turnouts() -> void:
	super()
	for t in turnouts:
		if t.shared == 0.0:
			t.shared = minf(t.branch.length() - 1.0, 30.0)
	turnouts = turnouts.filter(func(t: Turnout) -> bool: return t.frog > 0.0 and t.frog_on < t.branch.length() - 1.5)


## Where tracks part or cross each has all of its ballast under the strips that end halfway to the next.
func _bank(run: Run) -> void:
	super(run)
	if not _meeting:
		return
	const LOWER := 0.03
	const FINELY := 1.5
	const ACROSS: Array[float] = [-2.95, -2.5, -2.22, -1.8, -1.25, 0.0, 1.25, 1.8, 2.22, 2.5, 2.95]
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	var steps := ceili(run.length() / FINELY)
	var across := ACROSS.size()
	for i in steps + 1:
		var s := run.length() * i / steps
		var mid := run.point(s)
		var side := right(run.heading(s))
		var others := _around(run, mid)
		for k in across:
			var x := ACROSS[k]
			var p := mid + side * x
			var spots := [[absf(x), -side * x]]
			for other: Array in others:
				var by: Run = other[0]
				spots.append([_off(by, other[1], p), by.point(_settle(by, other[1], p)) - p])
			var bank := _bank_at(spots)
			verts.append(Vector3(mid.x + side.x * x, maxf(bank.x - LOWER, 0.008) + run.height(s), mid.y + side.y * x))
			normals.append(Vector3.UP)
			uvs.append(Vector2(bank.y, bank.z))
		if i == 0 or run.height(s) > LIFTED:
			continue
		for k in across - 1:
			var a := (i - 1) * across + k
			index.append_array([a, a + across, a + across + 1, a, a + across + 1, a + 1])
	if index.is_empty():
		return
	var laid := _add(_mesh(verts, normals, uvs, PackedVector2Array(), index), "ballast")
	laid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The look trial's turnouts lie on the plain; here their blades and frog rise with the track they are in.
func _turnout(t: Turnout) -> void:
	var piece := _piece(t.main, t.toe + t.to * 6.0)
	var rails := piece.rails.size()
	var plates := piece.plates.size()
	super(t)
	for rail: Rail in piece.rails.slice(rails):
		for i in rail.at.size():
			rail.low[i] -= t.main.height(_nearest(t.main, rail.at[i]))
	for i in range(plates, piece.plates.size()):
		var at := piece.plates[i].origin
		piece.plates[i].origin.y += t.main.height(_nearest(t.main, Vector2(at.x, at.z)))


func _curve(flat: Array, open_start: bool, open_end: bool) -> Curve3D:
	var spots := PackedVector3Array()
	for i in range(0, flat.size(), 3):
		spots.append(Vector3(flat[i], flat[i + 2], flat[i + 1]))
	if not open_start:
		spots[0] += (spots[0] - spots[1]).normalized() * OVER
	if not open_end:
		spots[-1] += (spots[-1] - spots[-2]).normalized() * OVER
	var line := Curve3D.new()
	line.up_vector_enabled = false
	for spot in spots:
		line.add_point(spot)
	return line


func _show() -> void:
	pass


## Where track goes on into the next cell its bank goes on too: a point about its end or a hair past that is still beside it.
func _off(run: Run, s: float, p: Vector2) -> float:
	const ABOUT := 0.01
	s = _settle(run, s, p)
	if (s < ABOUT and s > -0.3 and not run.open_start) or (s > run.length() - ABOUT and s < run.length() + 0.3 and not run.open_end):
		return absf((p - run.point(s)).dot(right(run.heading(s))))
	return super(run, s, p)


## Makes the materials all track shares, unless they are there.
static func dress() -> void:
	_cube()
	if shared.is_empty():
		var one: Node = load("res://game/map/track_model.gd").new()
		one._dress()
		one.free()


func _materials(_sun: Vector3) -> void:
	stuff = shared


func _dress() -> void:
	super._materials(MapLook.sun_way())
	var stony := Shader.new()
	# past its last stones the ground itself shows, as that changes from a wood to a meadow where no cell ends
	stony.code = (stuff.ballast.shader as Shader).code.replace(GROUND_OF_ITS_OWN, GROUND_HERE).replace(LAID, "if (lies < 0.02 && bare < 0.02) { discard; }\n\t" + LAID)
	stuff.ballast.shader = stony
	stuff.ballast.set_shader_parameter("meadow_nap", load("res://textures/meadow_nap.png"))
	stuff.ballast.set_shader_parameter("meadow_turn", -GameView.YAW)
	stuff.ballast_in_wood = stuff.ballast.duplicate()
	stuff.ballast_in_wood.set_shader_parameter("beneath", 1.0)
	# on a street or a square the last of its stones lie on whatever that is paved with
	var strewn := Shader.new()
	strewn.code = stony.code.replace(LAID, "if (lies < 0.5 && bare < 0.55) { discard; }\n\t" + LAID)
	stuff.ballast_in_town = stuff.ballast.duplicate()
	stuff.ballast_in_town.shader = strewn
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.16, 0.17, 0.17)
	iron.roughness = 0.9
	stuff.mast = iron
	shared = stuff


## Plain masts beside the outer tracks with an arm over each, a wire over every track that has one, and where the
## wires stop a taller mast that holds them, with a stay down to the ground.
func _wire() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k: int in _wired:
		var run := runs[k]
		var on_before: bool = _wired[k][0]
		var on_after: bool = _wired[k][1]
		var from := 0.0 if on_before else BESIDE_STOP if run.open_start else ANCHOR_IN
		var to := run.length() - (0.0 if on_after else BESIDE_STOP if run.open_end else ANCHOR_IN)
		var steps := maxi(1, int((to - from) / 6.0))
		for step in steps:
			_beam_to(st, _over(run, lerpf(from, to, step / float(steps))), _over(run, lerpf(from, to, (step + 1) / float(steps))), 0.05)
		var masts := [[(from + to) / 2.0, 0.0, false]]
		if not on_before:
			masts.append([from, -1.0, run.open_start])
		if not on_after:
			masts.append([to, 1.0, run.open_end])
		for mast: Array in masts:
			_mast(st, run, mast[0], mast[1], mast[2])
	var one := _add(st.commit(), "mast")
	one.set_meta("layer", MapLayers.TRACK_BED)
	one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _over(run: Run, s: float) -> Vector3:
	var at := run.point(s)
	return Vector3(at.x, run.height(s) + WIRE_UP, at.y)


## A mast on whichever side of a track has room for one; one that holds the wires where they stop runs `out`
## along the track with its stay, unless the track ends there too.
func _mast(st: SurfaceTool, run: Run, s: float, out: float, by_stop: bool) -> void:
	var mid := run.point(s)
	var aside := right(run.heading(s))
	for side: float in [1.0, -1.0]:
		var foot := mid + aside * side * MAST_ASIDE
		var free := true
		for other in runs:
			if other != run and _off(other, _nearest(other, foot), foot) < 2.3:
				free = false
		if not free:
			continue
		var ground := Vector3(foot.x, run.height(s), foot.y)
		var tall := WIRE_UP + (1.2 if out == 0.0 else 2.6)
		_beam_to(st, ground, ground + Vector3.UP * tall, 0.24 if out == 0.0 else 0.34)
		if out == 0.0:
			_beam_to(st, ground + Vector3.UP * (WIRE_UP + 0.7), _over(run, s) + Vector3.UP * 0.1, 0.09)
		else:
			_beam_to(st, ground + Vector3.UP * (WIRE_UP + 0.4), _over(run, s), 0.05)
			if not by_stop:
				var way := run.heading(s) * out * STAY
				_beam_to(st, ground + Vector3.UP * (tall - 0.2), ground + Vector3(way.x, 0.0, way.y), 0.06)
		return


static func _beam_to(st: SurfaceTool, from: Vector3, to: Vector3, thick: float) -> void:
	var way := (to - from).normalized()
	var side := way.cross(Vector3.UP if absf(way.y) < 0.9 else Vector3.RIGHT).normalized()
	var lies := Basis(side * thick, way.cross(side) * -thick, way * from.distance_to(to))
	st.append_from(_cube(), 0, Transform3D(lies, (from + to) / 2.0))


static var _unit: BoxMesh


static func _cube() -> BoxMesh:
	if _unit == null:
		_unit = BoxMesh.new()
	return _unit
