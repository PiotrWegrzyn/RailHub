extends Node3D
## The semaphores of the line: one wherever trains wait for their way, past the ends of platforms and before points. Its
## arm rises and its lamp turns from red to green when a train may run past it, and it falls again once the engine and its
## tender have gone by.
##
## A mast stands on the right of its own track, so that a train waits beside its own light, or halfway to the next track
## where another runs on that side.

## How far a mast stands off the middle of its track, and how near another track on that side takes its room.
const ASIDE := 3.9
const ROOM := 7.0
## How high the ballast lies between two tracks.
const BETWEEN := 0.16
## How far a mast stands past the front of a waiting train, past what a station's model takes and short of the points.
const AHEAD := 1.5
const PAST := 2.0
const SHORT := 1.0
## A mast so near before points serves for them as well.
const SERVES := 40.0
## Where the arm turns on the mast, how far it rises, in degrees, and in how many seconds.
const ARM_AT := 6.6
const RISES := 45.0
const TAKES := 0.5
## The middle of the lit glass, just before the arm's own, from where the arm turns: along the track, up, and to its right.
const LAMP := Vector3(-0.45, -0.973, 0.907)
const GLASS := 0.35
const GLOW := 1.5
const ASKS := 0.1
## How long before a train's stop is over the arm before it rises, in seconds.
const READY := 2.0

var moving: Node3D
var track: Node3D
var masts: Array[Transform3D] = []
var spots: Array = []
var clear := PackedByteArray()
var risen := PackedFloat32Array()
var arms: Array[MultiMesh] = []
var lamps: Array[MultiMesh] = []
var asked := 0.0


## Stands the masts where the trains of `trains` wait. `scene` is main.gd, whose models they are, and `stops` its list of
## stations.
func stand(scene: Node3D, trains: Node3D, stops: Array) -> void:
	moving = trains
	track = trains.track
	spots = _spots(scene, stops)
	for spot: Array in spots:
		_mast(spot)
	for part: String in ["", "fine"]:
		_many(scene._model_mesh("semaphore", part), part == "fine")
		arms.append(_many(scene._model_mesh("semaphore_arm", part), part == "fine"))
	_light()
	for k in masts.size():
		clear.append(int(_is_up(k)))
		risen.append(float(clear[k]))
		_show(k)


func _process(delta: float) -> void:
	if not is_instance_valid(moving) or not moving.running:
		return
	asked += delta
	if asked >= ASKS:
		asked = 0.0
		for k in masts.size():
			clear[k] = int(_is_up(k))
	for k in masts.size():
		if risen[k] != clear[k]:
			risen[k] = move_toward(risen[k], clear[k], delta / TAKES)
			_show(k)


## Whether a mast's arm is up: some train may run past it, or the engine it rose for is still going by.
func _is_up(k: int) -> bool:
	var spot: Array = spots[k]
	for train: Object in moving.trains:
		var d: float = train.way.along(spot[0], spot[1])
		if d < 0.0 or train.head > d + train.cars_at:
			continue
		var p: Array = train.way.pieces[train.way.piece(d)]
		if signf(p[2] - p[1]) == spot[2] and (train.head > d or _may_pass(train, d, d + absf(spot[3] - spot[1]))):
			return true
	return false


## Whether nothing makes a train stand before a mast `d` along its way: the way is set for it up to `past`, it has no stop to
## make on this side and no train ahead is too near.
func _may_pass(train: Object, d: float, past: float) -> bool:
	if past > train.cleared - 0.01 or train.wait > READY or train.next_call() < d:
		return false
	for block: Object in train.held:
		var ahead: int = block.held.find(train) - 1
		if block.open and ahead >= 0:
			var other: Object = block.held[ahead]
			var tail: float = other.head - other.length - other.held[block].from
			if train.held[block].from + tail - moving.FOLLOW_GAP * moving.cell < d:
				return false
	return true


## Where trains wait: each a run of the track, how far along it the mast stands, which way the trains run that heed it and
## how far along it is the place their way has to be set past, the points where some are near.
func _spots(scene: Node3D, stops: Array) -> Array:
	var out := []
	for stop: Array in stops:
		var box: AABB = scene._stop_box(stop)
		var along := Basis(Vector3.UP, stop[2]).x
		var p := Vector2(stop[1].x, stop[1].z)
		var here := []
		for r in track.runs.size():
			if moving._off_run(r, p) < moving.BESIDE:
				here.append(r)
		var reach := 0.0
		for train: Object in moving.trains:
			if train.on_branch == (here[0] > moving.FAR):
				reach = maxf(reach, (train.cars_at + train.length) / 2.0)
		for r: int in here:
			var s: float = track._nearest(track.runs[r], p)
			var h: Vector2 = track.runs[r].heading(s)
			for to: float in [1.0, -1.0]:
				var ahead := (h * to).dot(Vector2(along.x, along.z)) > 0.0
				var end := box.end.x if ahead else -box.position.x
				var at := s + to * maxf(end + PAST, reach + AHEAD)
				for cut: Array in moving.cuts[r]:
					var edge: float = cut[0] if to > 0.0 else cut[1]
					if cut[2].points and (edge - s) * to > 0.0 and (at + to * SHORT - edge) * to > 0.0:
						at = edge - to * SHORT
				if _runs_past(r, at, to):
					out.append([r, at, to, at])
	for r in moving.cuts.size():
		for cut: Array in moving.cuts[r]:
			if not cut[2].open:
				continue
			for to: float in cut[2].ways:
				var edge: float = cut[1] if to > 0.0 else cut[0]
				var served := false
				for other: Array in out:
					if other[0] == r and other[2] == to and (edge - other[1]) * to >= 0.0 and (edge - other[1]) * to < SERVES:
						other[3] = edge
						served = true
				var at: float = edge - to * (moving.SIGNAL_GAP * moving.cell - AHEAD)
				if not served and _runs_past(r, at, to):
					out.append([r, at, to, edge])
	return out


## Whether some train's way goes past a place on a run in one direction.
func _runs_past(run: int, s: float, to: float) -> bool:
	for train: Object in moving.trains:
		for outward: bool in [true, false]:
			for way: Object in moving._ways_of(train, outward):
				var d: float = way.along(run, s)
				if d < 0.0:
					continue
				var p: Array = way.pieces[way.piece(d)]
				if signf(p[2] - p[1]) == to:
					return true
	return false


func _mast(spot: Array) -> void:
	var run: Object = track.runs[spot[0]]
	var p: Vector2 = run.point(spot[1])
	var way: Vector2 = run.heading(spot[1]) * spot[2]
	var right := Vector2(-way.y, way.x)
	var off := ASIDE
	var high: float = run.height(spot[1])
	for r in track.runs.size():
		if r == spot[0]:
			continue
		var other: Object = track.runs[r]
		var s: float = track._nearest(other, p + right * ROOM / 2.0)
		if s <= 0.0 or s >= other.length():
			continue
		var gap: Vector2 = other.point(s) - p
		if gap.dot(right) > 1.0 and gap.dot(right) < ROOM and absf(gap.dot(way)) < 1.0:
			off = gap.dot(right) / 2.0
			high += BETWEEN
	var at := p + right * off
	masts.append(Transform3D(Basis(Vector3(way.x, 0, way.y), Vector3.UP, Vector3(right.x, 0, right.y)), Vector3(at.x, high, at.y)))


func _many(mesh: Mesh, fine: bool) -> MultiMesh:
	if mesh == null:
		return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = masts.size()
	for k in masts.size():
		mm.set_instance_transform(k, masts[k])
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	if fine:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_to_group("fine")
	add_child(node)
	return mm


## The lit glass before each lantern, and the light round it, which is all that shows from far off.
func _light() -> void:
	for glow: bool in [false, true]:
		var quad := QuadMesh.new()
		quad.size = Vector2.ONE * 2.0 * (GLOW if glow else GLASS)
		quad.orientation = PlaneMesh.FACE_X
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://shaders/lamp.gdshader")
		mat.set_shader_parameter("glow", glow)
		quad.material = mat
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = quad
		mm.instance_count = masts.size()
		for k in masts.size():
			mm.set_instance_transform(k, masts[k] * Transform3D(Basis.IDENTITY, Vector3(0, ARM_AT, 0) + LAMP))
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		lamps.append(mm)


func _show(k: int) -> void:
	var u := smoothstep(0.0, 1.0, risen[k])
	var turned := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-RISES * u)), Vector3(0, ARM_AT, 0))
	for mm in arms:
		if mm != null:
			mm.set_instance_transform(k, masts[k] * turned)
	for mm in lamps:
		mm.set_instance_color(k, Color(clampf(1.0 - u * 2.5, 0.0, 1.0), clampf(u * 2.5 - 1.5, 0.0, 1.0), 0.0))
