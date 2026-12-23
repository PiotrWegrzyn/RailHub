extends "res://track.gd"
## The look trial's model of track, laid for one way it runs through a cell instead of a whole map: made
## once off the screen, on any thread, and then stood wherever track runs alike.

const GROUND_OF_ITS_OWN := "res://shaders/meadow.gdshaderinc"
const GROUND_HERE := "res://game/map/turf.gdshaderinc"
## How far past a cell's edge track is laid to meet the next cell's, whose first point may lie as far in.
const OVER := 0.25
const MAST_EVERY := 36.0
const WIRE_UP := 5.6

static var shared := {}

var electric := false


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
	return found


## Lays a cell's track as "track_lines" gives it.
func lay_cell(pieces_there: Array) -> void:
	var lines: Array[Curve3D] = []
	var ends_open := []
	for piece: Dictionary in pieces_there:
		if piece.bed == "tunnel":
			continue
		electric = electric or piece.electric
		for k in piece.paths.size():
			lines.append(_curve(piece.paths[k], piece.open))
			ends_open.append(piece.open if k < piece.width else [false, false])
	rng.seed = 1850
	for k in lines.size():
		var run := _run(lines[k])
		run.open_start = ends_open[k][0]
		run.open_end = ends_open[k][1]
		runs.append(run)
	_find_turnouts()
	for r in runs.size():
		for i in range(0, runs[r].at.size(), 8):
			grid.get_or_add(Vector2i((runs[r].at[i] / 6.0).floor()), []).append(Vector2i(r, i))
	_materials(Vector3.UP)
	for run in runs:
		_bank(run)
	for t in turnouts:
		_turnout(t)
	for run in runs:
		_plain_rails(run)
		_plain_sleepers(run)
	for key: Vector2i in pieces:
		_make(pieces[key])
	if electric:
		_wire()


## Where two tracks part so close to the cell's edge that their rails never cross in it, both are laid whole.
func _find_turnouts() -> void:
	super()
	for t in turnouts:
		if t.shared == 0.0:
			t.shared = minf(t.branch.length() - 1.0, 30.0)
	turnouts = turnouts.filter(func(t: Turnout) -> bool: return t.frog > 0.0 and t.frog_on < t.branch.length() - 1.5)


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


func _curve(flat: Array, open: Array) -> Curve3D:
	var spots := PackedVector3Array()
	for i in range(0, flat.size(), 3):
		spots.append(Vector3(flat[i], flat[i + 2], flat[i + 1]))
	if not open[0]:
		spots[0] += (spots[0] - spots[1]).normalized() * OVER
	if not open[1]:
		spots[-1] += (spots[-1] - spots[-2]).normalized() * OVER
	var line := Curve3D.new()
	for spot in spots:
		line.add_point(spot)
	return line


func _show() -> void:
	pass


## Where track goes on into the next cell its bank goes on too: a point a hair past the end is still beside it.
func _off(run: Run, s: float, p: Vector2) -> float:
	s = _settle(run, s, p)
	if (s < 0.0 and s > -0.3 and not run.open_start) or (s > run.length() and s < run.length() + 0.3 and not run.open_end):
		return absf((p - run.point(s)).dot(right(run.heading(s))))
	return super(run, s, p)


## Makes the materials all track shares, unless they are there.
static func dress() -> void:
	if shared.is_empty():
		var one: Node = load("res://game/map/track_model.gd").new()
		one._dress()
		one.free()


func _materials(_sun: Vector3) -> void:
	stuff = shared


func _dress() -> void:
	super._materials(MapLook.sun_way())
	var stony := Shader.new()
	stony.code = (stuff.ballast.shader as Shader).code.replace(GROUND_OF_ITS_OWN, GROUND_HERE)
	stuff.ballast.shader = stony
	stuff.ballast.set_shader_parameter("meadow_nap", load("res://textures/meadow_nap.png"))
	stuff.ballast.set_shader_parameter("meadow_turn", -GameView.YAW)
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.16, 0.17, 0.17)
	iron.roughness = 0.9
	stuff.mast = iron
	shared = stuff


## Plain masts beside the outer tracks with an arm over each, and a wire over every track.
func _wire() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cube := BoxMesh.new()
	var bar := func(from: Vector3, to: Vector3, thick: float) -> void:
		var way := (to - from).normalized()
		var side := way.cross(Vector3.UP if absf(way.y) < 0.9 else Vector3.RIGHT).normalized()
		var lies := Basis(side * thick, way.cross(side) * -thick, way * from.distance_to(to))
		st.append_from(cube, 0, Transform3D(lies, (from + to) / 2.0))
	for run in runs:
		var steps := maxi(1, int(run.length() / 6.0))
		for k in steps:
			var s := run.length() * k / steps
			var e := run.length() * (k + 1) / steps
			var a := run.point(s)
			var b := run.point(e)
			bar.call(Vector3(a.x, run.height(s) + WIRE_UP, a.y), Vector3(b.x, run.height(e) + WIRE_UP, b.y), 0.05)
		var at := run.length() / 2.0
		var mid := run.point(at)
		var aside := right(run.heading(at))
		var out := 0.0
		for side: float in [1.0, -1.0]:
			var free := true
			for other in runs:
				if other != run and _off(other, _nearest(other, mid + aside * side * 3.0), mid + aside * side * 3.0) < 2.3:
					free = false
			if free:
				out = side * 3.0
				break
		if out != 0.0:
			var foot := mid + aside * out
			var up := run.height(at)
			bar.call(Vector3(foot.x, up, foot.y), Vector3(foot.x, up + WIRE_UP + 1.2, foot.y), 0.24)
			bar.call(Vector3(foot.x, up + WIRE_UP + 0.7, foot.y), Vector3(mid.x, up + WIRE_UP + 0.1, mid.y), 0.09)
	var one := _add(st.commit(), "mast")
	one.set_meta("layer", MapLayers.TRACK_BED)
	one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
