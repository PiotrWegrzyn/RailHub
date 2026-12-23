extends Node3D
## The track of the whole map, a model in metres: sleepers bedded in broken stone on a low bank, rails on plates held
## by spikes, turnouts with blades and a frog over long timbers, and ends rounded off with the ground strewn round them.
##
## It is cut into pieces of `PIECE` metres, so what is off the picture is not drawn. From close by sleepers, rails and
## fastenings are solid; from afar sleepers and rails are bars on a plane whose edges are worked out to a part of a
## pixel. The rails' bright heads are such ribbons at every distance, so they stay smooth and unbroken.
##
## A line's height is the `y` of its curve. Where that lifts it off the ground, on a bridge and the slopes up to it, only
## sleepers and rails are laid, for what carries them is somebody else's; turnouts lie on level ground.

const GAUGE := 1.435
const HEAD := 0.072
## How far from the middle of the track the middle of each rail's head is.
const OUT := (GAUGE + HEAD) / 2.0
const TOP := 0.482
const RAIL := 0.15
const PLATE := 0.014
## How high the tops of the sleepers and the ballast between them lie, to the middle of its stones.
const WOOD := TOP - RAIL - PLATE
const BED := 0.258
const SLEEPER := Vector2(2.6, 0.25)
## The bank: how far from the middle of the track its top starts to fall, its foot is, and the last stones lie.
const CREST := 1.44
const FOOT := 2.16
const STREWN := 2.95
const COLUMNS := [0.0, 0.8, 1.25, 1.42, 1.55, 1.68, 1.8, 1.92, 2.06, 2.22, 2.5, 2.95]
const STEP := 0.25
const PIECE := 48.0
## A rail's length, with its sleepers closer together at the joints.
const PANEL := 9.0
const A_PANEL := 16
## Sleepers lie under both tracks of a turnout until the tracks are this far apart, then turn over the next metres.
const SHARED := 2.86
const TURNING := 3.5
## How wide the gap is that a wheel's flange runs through, and how far the open blade stands off its rail.
const FLANGE := 0.045
const THROW := 0.105
const HEEL := 4.6
## How high a track may lie before its bank ends: what carries it from there on starts a little sooner.
const LIFTED := 0.02
## From how many pixels a metre sleepers and rails are solid, and from how many spikes and joints show.
const SOLID := 32.0
const SMALL := 40.0

var runs: Array[Run] = []
var turnouts: Array[Turnout] = []
var grid := {}
var rng := RandomNumberGenerator.new()
var near: Array[GeometryInstance3D] = []
var far: Array[GeometryInstance3D] = []
var small: Array[GeometryInstance3D] = []
var shown := -1
var pieces := {}
var stuff := {}


## One track's middle line, a point, a heading and how high it lies every `STEP` metres.
class Run:
	var at := PackedVector2Array()
	var up := PackedFloat32Array()
	var way := PackedVector2Array()
	var bends := PackedByteArray()
	var open_start := true
	var open_end := true

	func length() -> float:
		return (at.size() - 1) * STEP

	func point(s: float) -> Vector2:
		var i := clampi(int(s / STEP), 0, at.size() - 2)
		return at[i].lerp(at[i + 1], s / STEP - i)

	func heading(s: float) -> Vector2:
		var i := clampi(int(s / STEP), 0, at.size() - 2)
		return way[i].lerp(way[i + 1], clampf(s / STEP - i, 0.0, 1.0)).normalized()

	## How high over level ground the track lies.
	func height(s: float) -> float:
		var i := clampi(int(s / STEP), 0, up.size() - 2)
		return lerpf(up[i], up[i + 1], clampf(s / STEP - i, 0.0, 1.0))

	## How many metres it climbs a metre.
	func climb(s: float) -> float:
		var i := clampi(int(s / STEP), 0, up.size() - 2)
		return (up[i + 1] - up[i]) / STEP

	func bent(from: float, to: float) -> bool:
		for i in range(maxi(int(from / STEP), 0), mini(int(to / STEP) + 1, bends.size())):
			if bends[i]:
				return true
		return false


## A track leaving another: `x` counts metres along the main track from the tips of the blades, `to` is which way
## the main track runs as seen from them and `side` on which side of that the branch leaves, 1 for the right.
class Turnout:
	var main: Run
	var branch: Run
	var toe: float
	var to: float
	var side: float
	var backwards: bool
	var frog: float
	## The frog's place counted along the branch.
	var frog_on: float
	var shared: float
	var slant: float

	func forth(x: float) -> Vector2:
		return main.heading(toe + to * x) * to

	func aside(x: float) -> Vector2:
		return -forth(x).orthogonal() * side

	func on_main(x: float, off := 0.0) -> Vector2:
		return main.point(toe + to * x) + aside(x) * off

	func branch_s(s: float) -> float:
		return branch.length() - s if backwards else s

	func on_branch(s: float, off := 0.0) -> Vector2:
		return branch.point(branch_s(s)) - branch_way(s).orthogonal() * side * off

	func branch_way(s: float) -> Vector2:
		return branch.heading(branch_s(s)) * (-1.0 if backwards else 1.0)

	## Where on the branch it stands square beside `x`, and how far off the main track that is.
	func beside(x: float) -> Vector2:
		var s := x
		var m := on_main(x)
		var f := forth(x)
		for k in 4:
			s += (m - on_branch(s)).dot(f) / maxf(branch_way(s).dot(f), 0.2)
		return Vector2(s, (on_branch(s) - m).dot(aside(x)))


## A rail to be swept along a line: its head's middle, the way across it, metres along, how much of its full width it
## has and how much lower it lies than a rail on level ground.
class Rail:
	var at := PackedVector2Array()
	var across := PackedVector2Array()
	var run := PackedFloat32Array()
	var wide := PackedFloat32Array()
	var low := PackedFloat32Array()
	## Whether it is laid of lengths of `PANEL` metres, with a gap between one and the next.
	var jointed := false

	func add(p: Vector2, side: Vector2, s: float, w := 1.0, l := 0.0) -> void:
		at.append(p)
		across.append(side)
		run.append(s)
		wide.append(w)
		low.append(l)


## What stands on one stretch of the map, gathered before it is made into meshes.
class Piece:
	var rails: Array[Rail] = []
	var sleepers: Array[Transform3D] = []
	var boards: Array[Color] = []
	var plates: Array[Transform3D] = []
	var spikes: Array[Transform3D] = []
	var joints: Array[Transform3D] = []


static func right(way: Vector2) -> Vector2:
	return Vector2(-way.y, way.x)


## Lays every line. `sun` points at the sun, and `ground` is the material whose colour the stones run out into.
func lay(lines: Array[Curve3D], sun: Vector3, ground: ShaderMaterial) -> void:
	rng.seed = 1850
	for line in lines:
		runs.append(_run(line))
	_find_turnouts()
	for r in runs.size():
		var run := runs[r]
		for i in range(0, run.at.size(), 8):
			var key := Vector2i((run.at[i] / 6.0).floor())
			if not grid.has(key):
				grid[key] = []
			grid[key].append(Vector2i(r, i))
	_materials(sun, ground)
	for run in runs:
		_bank(run)
	for t in turnouts:
		_turnout(t)
	for run in runs:
		_plain_rails(run)
		_plain_sleepers(run)
	for key: Vector2i in pieces:
		_make(pieces[key])
	_show()


func _process(_delta: float) -> void:
	_show()


## Solid parts from close by, bars from afar, and spikes and joints only where they are bigger than dots.
func _show() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var high := get_viewport().get_visible_rect().size.y
	var density := high / cam.size
	if cam.projection == Camera3D.PROJECTION_PERSPECTIVE:
		var off := cam.global_position.y / maxf(cam.global_basis.z.y, 0.1)
		density = high / (2.0 * off * tan(deg_to_rad(cam.fov) / 2.0))
	var now := 2 if density >= SMALL else 1 if density >= SOLID else 0
	if now == shown:
		return
	shown = now
	for part in near:
		part.visible = now > 0
	for part in far:
		part.visible = now == 0
	for part in small:
		part.visible = now == 2


## A line's middle resampled every `STEP` metres. A curve comes as short chords: the bends between them are rounded
## off, no more than a centimetre from the chords the trains follow.
func _run(line: Curve3D) -> Run:
	var pts := PackedVector2Array()
	var ups := PackedFloat32Array()
	for i in line.point_count:
		var p := line.get_point_position(i)
		var q := Vector2(p.x, p.z)
		if pts.is_empty() or q.distance_to(pts[-1]) > 0.01:
			pts.append(q)
			ups.append(p.y)
	var ways := PackedVector2Array()
	for i in pts.size():
		var a := pts[i] - pts[i - 1] if i > 0 else pts[1] - pts[0]
		var b := pts[i + 1] - pts[i] if i < pts.size() - 1 else a
		if a.length() > 4.0 * b.length():
			ways.append(a.normalized())
		elif b.length() > 4.0 * a.length():
			ways.append(b.normalized())
		else:
			ways.append((a + b).normalized())
	var fine := PackedVector2Array()
	var fine_ups := PackedFloat32Array()
	for i in pts.size() - 1:
		var long := pts[i].distance_to(pts[i + 1])
		var parts := maxi(int(ceil(long / 0.2)), 1)
		var straight := ways[i].dot(ways[i + 1]) > 0.9999999
		for k in parts:
			var u := float(k) / parts
			fine_ups.append(lerpf(ups[i], ups[i + 1], u))
			if straight:
				fine.append(pts[i].lerp(pts[i + 1], u))
				continue
			var v := 1.0 - u
			fine.append(pts[i] * v * v * (1.0 + 2.0 * u) + pts[i + 1] * u * u * (3.0 - 2.0 * u) + (ways[i] * u * v * v - ways[i + 1] * u * u * v) * long)
	fine.append(pts[-1])
	fine_ups.append(ups[-1])
	var run := Run.new()
	run.at.append(fine[0])
	run.up.append(fine_ups[0])
	var left := STEP
	for i in fine.size() - 1:
		var a := fine[i]
		var long := a.distance_to(fine[i + 1])
		var done := 0.0
		while long - done >= left - 1e-6:
			done += left
			run.at.append(a.lerp(fine[i + 1], done / long))
			run.up.append(lerpf(fine_ups[i], fine_ups[i + 1], done / long))
			left = STEP
		left -= long - done
	_head(run)
	return run


## The headings of a run's points and where it bends, aside or upwards.
func _head(run: Run) -> void:
	run.way.clear()
	run.bends.clear()
	for i in run.at.size():
		run.way.append((run.at[mini(i + 1, run.at.size() - 1)] - run.at[maxi(i - 1, 0)]).normalized())
	for i in run.at.size():
		var next := mini(i + 2, run.at.size() - 1)
		run.bends.append(int(run.way[i].dot(run.way[next]) < 0.9999995 or absf(run.climb(i * STEP) - run.climb(next * STEP)) > 0.0005))


## The nearest place on `run` to `p`: how far along it that is.
func _nearest(run: Run, p: Vector2) -> float:
	var best := 0
	var least := INF
	for i in range(0, run.at.size(), 8):
		var d := run.at[i].distance_squared_to(p)
		if d < least:
			least = d
			best = i
	return _settle(run, best * STEP, p)


func _settle(run: Run, s: float, p: Vector2) -> float:
	for k in 3:
		s += (p - run.point(s)).dot(run.heading(s))
	return s


## A line that starts or ends on another leaves it at a turnout: the stretch lying on the other is cut off.
func _find_turnouts() -> void:
	for i in runs.size():
		for backwards: bool in [false, true]:
			var branch := runs[i]
			for j in i:
				var main := runs[j]
				var end := branch.at[-1] if backwards else branch.at[0]
				var s := _nearest(main, end)
				if s < -0.5 or s > main.length() + 0.5 or main.point(s).distance_to(end) > 0.05:
					continue
				var n := branch.at.size()
				var k := 0
				while k < n:
					var p := branch.at[n - 1 - k] if backwards else branch.at[k]
					s = _settle(main, s, p)
					if main.point(s).distance_to(p) > 0.002:
						break
					k += 1
				if k < 2 or k > n - 40:
					continue
				k -= 1
				var toe_at := branch.at[n - 1 - k] if backwards else branch.at[k]
				if backwards:
					branch.at = branch.at.slice(0, n - k)
					branch.up = branch.up.slice(0, n - k)
					branch.open_end = false
				else:
					branch.at = branch.at.slice(k)
					branch.up = branch.up.slice(k)
					branch.open_start = false
				_head(branch)
				var t := Turnout.new()
				t.main = main
				t.branch = branch
				t.backwards = backwards
				t.toe = _nearest(main, toe_at)
				var out := t.on_branch(20.0) - toe_at
				t.to = signf(out.dot(main.heading(t.toe)))
				t.side = 1.0
				t.side = signf(out.dot(t.aside(0.0)))
				_measure(t)
				turnouts.append(t)
				break


## Where the inner rails of a turnout's two tracks cross, how sharply, and where its long timbers end.
func _measure(t: Turnout) -> void:
	var x := 0.0
	while x < 80.0:
		var b := t.beside(x)
		var turn := t.branch_way(b.x).dot(t.forth(x))
		if t.frog == 0.0 and b.y - GAUGE / 2.0 / turn > GAUGE / 2.0:
			t.frog = x
			t.frog_on = b.x
			t.slant = acos(clampf(turn, -1.0, 1.0))
		if b.y > SHARED:
			t.shared = x
			break
		x += 0.05


## Every other track on the ground within reach of a point, with where on it the point is.
func _around(run: Run, p: Vector2, reach := 9.5) -> Array:
	var found := {}
	var key := Vector2i((p / 6.0).floor())
	for i in range(-2, 3):
		for j in range(-2, 3):
			for spot: Vector2i in grid.get(key + Vector2i(i, j), []):
				if runs[spot.x] == run or runs[spot.x].up[spot.y] > LIFTED:
					continue
				var d := runs[spot.x].at[spot.y].distance_to(p)
				if d < reach and d < found.get(spot.x, [INF])[0]:
					found[spot.x] = [d, spot.y * STEP]
	var out := []
	for r: int in found:
		out.append([runs[r], _settle(runs[r], found[r][1], p)])
	return out


## How far a point is from the middle of a run, its open ends rounded off; far off where the run goes on as another.
func _off(run: Run, s: float, p: Vector2) -> float:
	s = _settle(run, s, p)
	var across := absf((p - run.point(s)).dot(right(run.heading(s))))
	for past: float in [-s, s - run.length()]:
		var open := run.open_start if past == -s else run.open_end
		if past > 0.0 and not open:
			return INF
		if open and past > -0.65:
			return 0.7 + Vector2(maxf(across - 0.7, 0.0), past + 0.65).length() if across > 0.7 or past > -0.65 else across
	return across


## The bank at a point: how high it stands, how far the nearest track is and how thickly stones lie. `spots` holds how
## far each track is and which way; between two tracks not far apart the bank goes on from one to the other.
func _bank_at(spots: Array) -> Vector3:
	spots.sort()
	var d: float = spots[0][0]
	var high := BED * (1.0 - smoothstep(CREST, FOOT, d))
	var thick := 1.0 - smoothstep(FOOT - 0.35, STREWN - 0.1, d)
	for other: Array in spots.slice(1):
		if spots[0][1].dot(other[1]) < 0.0:
			var both: float = spots[0][0] + other[0]
			high = maxf(high, (BED - 0.05) * (1.0 - smoothstep(5.5, 7.2, both)))
			thick = maxf(thick, 1.0 - smoothstep(5.8, 7.6, both))
			break
	return Vector3(high, d, thick)


## Where to cut a run between `from` and `to`: seldom where it runs straight, often where it bends or `busy` says so.
func _cuts(run: Run, from: float, to: float, bend: float, straight: float, busy := Callable()) -> PackedFloat32Array:
	var cuts := PackedFloat32Array([from])
	var s := from
	while s < to - 0.01:
		var step := straight
		if busy.is_valid():
			step = minf(step, busy.call(s))
		if step > bend:
			while step > bend and run.bent(s, s + step):
				step = maxf(step / 2.0, bend)
		s = minf(s + step, to)
		if to - s < 0.3 * step:
			s = to
		cuts.append(s)
	return cuts


func _turnouts_of(run: Run) -> Array[Turnout]:
	var out: Array[Turnout] = []
	for t in turnouts:
		if t.main == run or t.branch == run:
			out.append(t)
	return out


## How many metres off the nearest turnout's blades a place on a run is, counted from them towards the frog.
func _into(t: Turnout, run: Run, s: float) -> float:
	return (s - t.toe) * t.to if t.main == run else (t.branch.length() - s if t.backwards else s)


## The ballast of one run, on its own side of the middle between it and any track beside it. At the blades of a turnout
## its strip narrows to nothing at once, so it is laid from one of them to the next. Off the ground there is none.
func _bank(run: Run) -> void:
	var its := _turnouts_of(run)
	var stops := [-2.9 if run.open_start else 0.0, run.length() + (2.9 if run.open_end else 0.0)]
	for t in its:
		if t.main == run:
			stops.append(t.toe)
	for i in range(1, run.up.size()):
		if (run.up[i] > LIFTED) != (run.up[i - 1] > LIFTED):
			stops.append(i * STEP)
	stops.sort()
	for k in stops.size() - 1:
		var from: float = stops[k]
		var to: float = stops[k + 1]
		if run.height((from + to) / 2.0) > LIFTED:
			continue
		var active: Array[Turnout] = []
		for t in its:
			var x := _into(t, run, (from + to) / 2.0)
			if x > 0.0 and (t.branch == run or _into(t, run, from) < 40.0 or _into(t, run, to) < 40.0):
				active.append(t)
		var busy := func(s: float) -> float:
			if (run.open_start and s < 1.2) or (run.open_end and s > run.length() - 2.0):
				return 0.3
			var step := INF
			if run.open_end:
				step = run.length() - 1.9 - s
			for t in active:
				var x := _into(t, run, s)
				if x < 34.0:
					step = minf(step, 0.75)
				elif t.main == run and t.to < 0.0 or t.branch == run and t.backwards:
					step = minf(step, maxf(x - 33.9, 0.75))
			return maxf(step, 0.3)
		var cuts := _cuts(run, from, to, 1.5, 12.0, busy)
		var start := 0
		while start < cuts.size() - 1:
			var end := start + 1
			while end < cuts.size() - 1 and cuts[end + 1] - cuts[start] <= PIECE:
				end += 1
			_bank_piece(run, active, cuts.slice(start, end + 1))
			start = end


func _bank_piece(run: Run, active: Array[Turnout], cuts: PackedFloat32Array) -> void:
	var many := COLUMNS.size() * 2 - 1
	var half := COLUMNS.size() - 1
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var normals := PackedVector3Array()
	var index := PackedInt32Array()
	for s in cuts:
		var mid := run.point(s)
		var side := right(run.heading(s))
		var others := _around(run, mid)
		var limits := [INF, INF]
		for other: Array in others:
			if _is_joined(run, other[0]):
				continue
			var y := (_square_to(other[0], other[1], mid, run.heading(s)) - mid).dot(side)
			var which := 0 if y < 0.0 else 1
			limits[which] = minf(limits[which], absf(y) / 2.0 + 0.02)
		for t in active:
			var x := _into(t, run, s)
			if x > 34.0:
				continue
			var y := t.beside(x).y if t.main == run else (t.on_branch(x) - t.on_main(_settle_on(t, x))).length()
			var way := t.side * t.to if t.main == run else -t.side * (-1.0 if t.backwards else 1.0)
			limits[0 if way < 0.0 else 1] = maxf(y, 0.0) / 2.0
		for k in many:
			var c := k - half
			var x: float = signf(c) * minf(COLUMNS[absi(c)], limits[0 if c < 0 else 1])
			var p := mid + side * x
			var spots := [[_off(run, s, p), mid - p]]
			for other: Array in others:
				spots.append([_off(other[0], other[1], p), other[0].point(_settle(other[0], other[1], p)) - p])
			var bank := _bank_at(spots)
			verts.append(Vector3(p.x, maxf(bank.x, 0.012) + run.height(s), p.y))
			uvs.append(Vector2(bank.y, bank.z))
	for i in cuts.size():
		for k in many:
			var a := verts[i * many + maxi(k - 1, 0)]
			var b := verts[i * many + mini(k + 1, many - 1)]
			var c := verts[maxi(i - 1, 0) * many + k]
			var d := verts[mini(i + 1, cuts.size() - 1) * many + k]
			var n := (b - a).cross(d - c)
			normals.append(n.normalized() * signf(n.y) if n.length() > 1e-7 else Vector3.UP)
	for i in cuts.size() - 1:
		for k in many - 1:
			var a := i * many + k
			index.append_array([a, a + many, a + many + 1, a, a + many + 1, a + 1])
	var mi := _add(_mesh(verts, normals, uvs, PackedVector2Array(), index), "ballast")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The place on another run where the line square to `way` through `p` meets it.
func _square_to(run: Run, s: float, p: Vector2, way: Vector2) -> Vector2:
	for k in 3:
		var turn := run.heading(s).dot(way)
		if absf(turn) < 0.3:
			break
		s += (p - run.point(s)).dot(way) / turn
	return run.point(s)


func _is_joined(run: Run, other: Run) -> bool:
	for t in turnouts:
		if t.main == run and t.branch == other or t.branch == run and t.main == other:
			return true
	return false


## Where on the main track a place `s` metres along the branch stands square beside it.
func _settle_on(t: Turnout, s: float) -> float:
	return (_settle(t.main, t.toe + t.to * s, t.on_branch(s)) - t.toe) * t.to


func _piece(run: Run, s: float) -> Piece:
	var key := Vector2i(runs.find(run), int(floor(s / PIECE)))
	if not pieces.has(key):
		pieces[key] = Piece.new()
	return pieces[key]


## A run's two rails wherever no turnout breaks them, cut where pieces end.
func _plain_rails(run: Run) -> void:
	for side: float in [-1.0, 1.0]:
		var holes := []
		for t in _turnouts_of(run):
			var its := t.side * t.to if t.main == run else -t.side * (-1.0 if t.backwards else 1.0)
			if its != side:
				continue
			var nose := t.frog + 0.045
			if t.main == run:
				holes.append([minf(t.toe, t.toe + t.to * nose), maxf(t.toe, t.toe + t.to * nose)])
			else:
				var b := t.frog_on + 0.045
				holes.append([t.branch.length() - b, t.branch.length()] if t.backwards else [0.0, b])
		holes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		var from := 0.0
		for hole: Array in holes + [[run.length(), run.length()]]:
			var s := from
			while s < hole[0] - 0.02:
				var e := minf((floorf(s / PIECE + 0.001) + 1.0) * PIECE, hole[0])
				if hole[0] - e < 2.0:
					e = hole[0]
				var rail := Rail.new()
				var narrow := func(c: float) -> float:
					return 0.3 if _nose_width(run, side, c - 0.01) < 1.0 or _nose_width(run, side, c + 0.3) < 1.0 else 16.0
				for c in _cuts(run, s, e, 1.0, 16.0, narrow):
					var across := right(run.heading(c)) * side
					var w := _nose_width(run, side, c)
					rail.add(run.point(c) + across * (GAUGE / 2.0 + HEAD * w / 2.0), across, c, w, -run.height(c))
				rail.jointed = true
				_piece(run, (s + e) / 2.0).rails.append(rail)
				s = e
			from = hole[1]


## Past the point of a frog the two rails that make it grow to their full width as they part.
func _nose_width(run: Run, side: float, s: float) -> float:
	var w := 1.0
	for t in turnouts:
		if t.main != run and t.branch != run:
			continue
		var its := t.side * t.to if t.main == run else -t.side * (-1.0 if t.backwards else 1.0)
		if its != side:
			continue
		var past := _into(t, run, s) - (t.frog if t.main == run else t.frog_on)
		if past > 0.0:
			w = minf(w, maxf(past * tan(t.slant) / (2.0 * HEAD), 0.12))
	return w


## Sixteen sleepers to a rail's length, closer at its joints, and what holds the rails to them.
func _plain_sleepers(run: Run) -> void:
	var its := _turnouts_of(run)
	var gaps := PackedFloat32Array()
	var x := 0.24
	for k in A_PANEL:
		gaps.append(x)
		x += 0.52 if k == 0 or k == A_PANEL - 2 else (PANEL - 0.48 - 1.04) / (A_PANEL - 3)
	var count := 0
	for panel in range(0, int(ceil(run.length() / PANEL)) + 1):
		var joint := panel * PANEL
		if panel > 0 and joint < run.length() - 0.5 and _plain(its, run, joint):
			for side: float in [-1.0, 1.0]:
				var way := run.heading(joint)
				var p := run.point(joint) + right(way) * side * OUT
				_piece(run, joint).joints.append(Transform3D(_basis(way, run.climb(joint)), Vector3(p.x, run.height(joint) + TOP - RAIL, p.y)))
		for k in A_PANEL:
			var s := joint + gaps[k]
			count += 1
			if s < 0.2 or s > run.length() - 0.2:
				continue
			_sleeper(run, its, s, count % 4)


func _plain(its: Array[Turnout], run: Run, s: float) -> bool:
	for t in its:
		var x := _into(t, run, s)
		if x > -1.0 and x < t.frog + 2.0:
			return false
	return true


func _sleeper(run: Run, its: Array[Turnout], s: float, which: int) -> void:
	var way := run.heading(s)
	var mid := run.point(s)
	var long := SLEEPER.x
	var seats := [-OUT, OUT]
	var shift := 0.0
	var loose := 1.0
	for t in its:
		var x := _into(t, run, s)
		if x < -0.4 or x > t.shared + 12.0:
			continue
		if t.main == run:
			if x <= t.shared:
				var y := t.beside(maxf(x, 0.0)).y
				var turn := t.slant if x > t.frog else 0.0
				var more := y / cos(turn)
				shift = more / 2.0 * t.side * t.to
				long += more
				loose = 0.35
				if more > 0.02:
					for o: float in [-OUT, OUT]:
						seats.append((y + o) * t.side * t.to)
		else:
			var last := t.beside(t.shared).x
			if x < last + 0.42:
				return
			var u := clampf((x - last) / TURNING, 0.0, 1.0)
			var square := t.forth(t.shared) * (-1.0 if t.backwards else 1.0)
			way = square.lerp(way, smoothstep(0.0, 1.0, u)).normalized()
			loose = 0.35
	if run != runs[0]:
		for other: Array in _around(run, mid, 6.0):
			var o: Run = other[0]
			if runs.find(o) < runs.find(run) and not _is_joined(run, o) and _off(o, other[1], mid) < SLEEPER.x / 2.0 + 0.15:
				return
	var side := right(way)
	mid += side * (shift + rng.randfn(0.0, 0.022) * loose) + way * rng.randfn(0.0, 0.012) * loose
	var skew := way.rotated(rng.randfn(0.0, 0.010) * loose)
	var broad := SLEEPER.y * rng.randf_range(0.90, 1.08)
	var up := run.height(s) + WOOD
	var climb := run.climb(s)
	var piece := _piece(run, s)
	piece.sleepers.append(Transform3D(_basis(skew, climb) * Basis.from_scale(Vector3(long + rng.randfn(0.0, 0.02) * loose, 1.0, broad)), Vector3(mid.x, up + rng.randfn(0.0, 0.003), mid.y)))
	var row := rng.randi_range(0, 7)
	if row in [2, 6] and rng.randf() < 0.45:
		row = [0, 1, 3, 4, 5, 7][rng.randi_range(0, 5)]
	piece.boards.append(Color((row + 0.02) / 8.0, rng.randf(), clampf(rng.randfn(1.0, 0.11), 0.74, 1.28) / 2.0, (which + 0.04) / 4.0))
	seats.sort()
	var k := 0
	while k < seats.size():
		var a: float = seats[k]
		var b := a
		while k + 1 < seats.size() and seats[k + 1] - b < 0.37:
			k += 1
			b = seats[k]
		k += 1
		var p := run.point(s) + side * ((a + b) / 2.0)
		piece.plates.append(Transform3D(_basis(way, climb) * Basis.from_scale(Vector3(0.33 + b - a, PLATE, 0.18)), Vector3(p.x, up, p.y)))
		for end: float in [-1.0, 1.0]:
			var q := run.point(s) + side * ((a if end < 0.0 else b) + end * 0.0625)
			piece.spikes.append(Transform3D(_basis(way * end, climb * end), Vector3(q.x, up + PLATE, q.y)))


## A basis whose x points to the right of `way` and z back along it, tilted as the way climbs.
static func _basis(way: Vector2, climb := 0.0) -> Basis:
	var side := Vector3(-way.y, 0.0, way.x)
	var ahead := Vector3(way.x, climb, way.y).normalized()
	return Basis(side, side.cross(ahead), -ahead)


## The blades, the closing rails up to the frog with their wings, and the check rails across from it.
func _turnout(t: Turnout) -> void:
	var piece := _piece(t.main, t.toe + t.to * 6.0)
	var turn := tan(t.slant)
	var throat := t.frog - FLANGE / turn
	var wing := 1.15
	# the straight blade, closed against the branch's outer rail, and on as the wing beside the branch's point
	var rail := Rail.new()
	var x := 0.3
	while x < throat:
		var gap := t.beside(x).y
		var w := clampf((gap - 0.002) / HEAD, 0.05, 1.0)
		rail.add(t.on_main(x, GAUGE / 2.0 + HEAD * w / 2.0), t.aside(x), t.toe + t.to * x, w, 0.014 * (1.0 - smoothstep(0.0, 2.9, x)))
		x += 0.35 if x < 3.2 else 1.0
	for k in 8:
		x = t.frog - FLANGE / turn + (wing + FLANGE / turn) * k / 7.0
		var b := t.beside(t.frog).x + (x - t.frog)
		var flare := 0.05 * pow(maxf((x - t.frog - wing + 0.35) / 0.35, 0.0), 1.5)
		rail.add(t.on_branch(b, -GAUGE / 2.0 + FLANGE + HEAD / 2.0 + flare), right(t.branch_way(b)) * t.side, t.toe + t.to * x)
	piece.rails.append(rail)
	# the bent blade, standing open, and on as the wing beside the main track's point
	rail = Rail.new()
	x = 0.3
	var ends := t.beside(throat).x
	while x < ends:
		var m := _settle_on(t, x)
		var gap := (t.on_branch(x) - t.on_main(m)).length()
		var w := clampf((gap - 0.002) / HEAD, 0.05, 1.0)
		var open := THROW * pow(maxf(1.0 - x / HEEL, 0.0), 1.5)
		rail.add(t.on_branch(x, -GAUGE / 2.0 - HEAD * w / 2.0 + open), right(t.branch_way(x)) * t.side, x, w, 0.014 * (1.0 - smoothstep(0.0, 2.9, x)))
		x += 0.35 if x < 3.2 else 1.0
	for k in 8:
		x = throat + (wing + FLANGE / turn) * k / 7.0
		var flare := 0.05 * pow(maxf((x - t.frog - wing + 0.35) / 0.35, 0.0), 1.5)
		rail.add(t.on_main(x, GAUGE / 2.0 - FLANGE - HEAD / 2.0 - flare), t.aside(x), x)
	piece.rails.append(rail)
	for on_branch: bool in [false, true]:
		var check := Rail.new()
		for k in 13:
			var u := k / 6.0 - 1.0
			var flare := 0.06 * pow(maxf((absf(u) - 0.72) / 0.28, 0.0), 1.4)
			x = t.frog + u * 1.55
			if on_branch:
				var b := t.beside(t.frog).x + u * 1.55
				check.add(t.on_branch(b, GAUGE / 2.0 - FLANGE - HEAD / 2.0 - flare), right(t.branch_way(b)) * t.side, x)
			else:
				check.add(t.on_main(x, -GAUGE / 2.0 + FLANGE + HEAD / 2.0 + flare), t.aside(x), x)
		piece.rails.append(check)
		for u: float in [-0.9, 0.0, 0.9]:
			x = (t.frog_on if on_branch else t.frog) + u
			var way := t.branch_way(x) if on_branch else t.forth(x)
			var p := t.on_branch(x, GAUGE / 2.0 - FLANGE / 2.0) if on_branch else t.on_main(x, -GAUGE / 2.0 + FLANGE / 2.0)
			piece.plates.append(Transform3D(_basis(way) * Basis.from_scale(Vector3(FLANGE + 0.05, 0.075, 0.11)), Vector3(p.x, WOOD + PLATE + 0.022, p.y)))
	# rods hold the two blades apart, in the gaps between the sleepers
	for rod: float in [0.62, 2.31]:
		var gap := t.beside(rod).y
		var open := THROW * pow(1.0 - rod / HEEL, 1.5)
		var a := GAUGE / 2.0 - 0.02
		var b := -GAUGE / 2.0 + gap + open + 0.02
		var p := t.on_main(rod, (a + b) / 2.0)
		piece.plates.append(Transform3D(_basis(t.forth(rod)) * Basis.from_scale(Vector3(a - b, 0.028, 0.06)), Vector3(p.x, WOOD - 0.002, p.y)))


func _make(piece: Piece) -> void:
	if not piece.rails.is_empty():
		near.append(_add(_solid_rails(piece.rails), "rail"))
		var lines := _rail_lines(piece.rails)
		var heads := _add(lines, "head")
		heads.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		near.append(heads)
		var whole := _add(lines, "rail_line")
		whole.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		far.append(whole)
	if not piece.sleepers.is_empty():
		near.append(_many(_board(), "sleeper", piece.sleepers, piece.boards))
		var bars := _many(_bar(), "sleeper_line", piece.sleepers, piece.boards)
		bars.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		far.append(bars)
		var plates := _many(_plate(), "iron", piece.plates)
		plates.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		near.append(plates)
		var spikes := _many(_spikes(), "iron", piece.spikes)
		spikes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		small.append(spikes)
	if not piece.joints.is_empty():
		var joints := _many(_fishplates(), "iron", piece.joints)
		joints.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		small.append(joints)


func _add(mesh: Mesh, material: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = stuff[material]
	mi.lod_bias = 100.0
	add_child(mi)
	return mi


func _many(mesh: Mesh, material: String, where: Array[Transform3D], own: Array[Color] = []) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = not own.is_empty()
	mm.mesh = mesh
	mm.instance_count = where.size()
	for i in where.size():
		mm.set_instance_transform(i, where[i])
		if mm.use_custom_data:
			mm.set_instance_custom_data(i, own[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = stuff[material]
	mmi.lod_bias = 100.0
	add_child(mmi)
	return mmi


func _materials(sun: Vector3, ground: ShaderMaterial) -> void:
	var stones := load("res://textures/ballast.png")
	var relief := load("res://textures/ballast_relief.png")
	for name: String in ["ballast", "sleeper", "sleeper_line", "rail", "rail_line", "iron"]:
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/%s.gdshader" % name)
		stuff[name] = mat
	for name: String in ["ballast", "sleeper_line", "rail_line"]:
		stuff[name].set_shader_parameter("sun", sun)
	stuff.ballast.set_shader_parameter("stones", stones)
	stuff.ballast.set_shader_parameter("relief", relief)
	stuff.ballast.set_shader_parameter("relief_sharp", relief)
	for name: String in ["grid_on", "grid_centre", "half_extent", "small_size", "big_size"]:
		var value: Variant = ground.get_shader_parameter(name)
		if value != null:
			stuff.ballast.set_shader_parameter(name, value)
	stuff.sleeper.set_shader_parameter("wood", load("res://textures/sleepers.png"))
	stuff.sleeper.set_shader_parameter("wood_relief", load("res://textures/sleepers_relief.png"))
	stuff.sleeper.set_shader_parameter("stones", stones)
	stuff.sleeper.set_shader_parameter("bed", BED)
	stuff.sleeper_line.set_shader_parameter("wood", stuff.sleeper.get_shader_parameter("wood"))
	stuff.sleeper_line.set_shader_parameter("apart", PANEL / A_PANEL)
	stuff.rail_line.set_shader_parameter("panel", PANEL)
	stuff.head = stuff.rail_line.duplicate()
	stuff.head.set_shader_parameter("only_head", true)
	stuff.rail_line.render_priority = 1
	stuff.head.render_priority = 1


## The rails swept along their lines: foot, web and head of a flat-bottomed rail 15 cm high.
func _solid_rails(rails: Array[Rail]) -> ArrayMesh:
	var half := [Vector2(0.0625, 0.0), Vector2(0.0625, 0.009), Vector2(0.020, 0.021), Vector2(0.0085, 0.036), Vector2(0.0085, 0.106), Vector2(0.033, 0.118), Vector2(0.036, 0.123), Vector2(0.036, 0.142), Vector2(0.030, 0.1485)]
	var ring: Array[Vector2] = []
	for p: Vector2 in half:
		ring.append(p)
	for k in half.size():
		var p: Vector2 = half[half.size() - 1 - k]
		ring.append(Vector2(-p.x, p.y))
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for rail in rails:
		for k in ring.size() - 1:
			var a := ring[k]
			var b := ring[k + 1]
			var flat := (b - a).orthogonal().normalized()
			if flat.dot((a + b) / 2.0 - Vector2(0.0, 0.07)) < 0.0:
				flat = -flat
			var base := verts.size()
			for i in rail.at.size():
				var side := Vector3(rail.across[i].x, 0.0, rail.across[i].y)
				var at := Vector3(rail.at[i].x, TOP - RAIL - rail.low[i], rail.at[i].y)
				for p: Vector2 in [a, b]:
					verts.append(at + side * p.x * rail.wide[i] + Vector3.UP * p.y)
					normals.append((side * flat.x + Vector3.UP * flat.y).normalized())
					uvs.append(Vector2(rail.run[i], p.y))
			for i in rail.at.size() - 1:
				var v := base + i * 2
				var turned := (verts[v + 1] - verts[v]).cross(verts[v + 2] - verts[v]).dot(normals[v]) < 0.0
				index.append_array([v, v + 1, v + 2, v + 1, v + 3, v + 2] if turned else [v, v + 2, v + 1, v + 1, v + 2, v + 3])
		for i: int in [0, rail.at.size() - 1]:
			var side := Vector3(rail.across[i].x, 0.0, rail.across[i].y)
			var out := rail.at[i] - rail.at[1 if i == 0 else i - 1]
			var normal := Vector3(out.x, 0.0, out.y).normalized()
			var at := Vector3(rail.at[i].x, TOP - RAIL - rail.low[i], rail.at[i].y)
			var base := verts.size()
			for p: Vector2 in half:
				for edge: float in [-1.0, 1.0]:
					verts.append(at + side * p.x * edge * rail.wide[i] + Vector3.UP * p.y)
					normals.append(normal)
					uvs.append(Vector2(rail.run[i], p.y))
			for k in half.size() - 1:
				var v := base + k * 2
				var turned := side.cross(Vector3.UP).dot(normal) < 0.0
				index.append_array([v, v + 1, v + 2, v + 1, v + 3, v + 2] if turned else [v, v + 2, v + 1, v + 1, v + 2, v + 3])
	return _mesh(verts, normals, uvs, PackedVector2Array(), index)


## The same rails as ribbons, two points to a cut: the shader spreads them as wide as they look.
func _rail_lines(rails: Array[Rail]) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var more := PackedVector2Array()
	var index := PackedInt32Array()
	for rail in rails:
		var base := verts.size()
		for i in rail.at.size():
			for edge: float in [-1.0, 1.0]:
				verts.append(Vector3(rail.at[i].x, TOP + 0.001 - rail.low[i], rail.at[i].y))
				normals.append(Vector3(rail.across[i].x, 0.0, rail.across[i].y))
				uvs.append(Vector2(rail.run[i], edge))
				more.append(Vector2(HEAD / 2.0 * rail.wide[i], float(rail.jointed)))
		for i in rail.at.size() - 1:
			var v := base + i * 2
			index.append_array([v, v + 1, v + 2, v + 1, v + 3, v + 2])
	return _mesh(verts, normals, uvs, more, index)


func _mesh(verts: PackedVector3Array, normals: PackedVector3Array, uvs: PackedVector2Array, more: PackedVector2Array, index: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	if not more.is_empty():
		arrays[Mesh.ARRAY_TEX_UV2] = more
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Flat-shaded faces, each a fan of points in the order that shows it from outside.
func _faces(faces: Array) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for face: Array in faces:
		var n := Vector3.ZERO
		for k in range(1, face.size() - 1):
			n += (face[k + 1] - face[0]).cross(face[k] - face[0])
		n = n.normalized()
		var base := verts.size()
		for p: Vector3 in face:
			verts.append(p)
			normals.append(n)
			uvs.append(Vector2.ZERO)
		for k in range(1, face.size() - 1):
			index.append_array([base, base + k, base + k + 1])
	return _mesh(verts, normals, uvs, PackedVector2Array(), index)


## A box standing on `low`, its top `slope` smaller all round.
func _block(low: Vector3, high: Vector3, slope := 0.0) -> Array:
	var a := [Vector3(low.x, low.y, low.z), Vector3(high.x, low.y, low.z), Vector3(high.x, low.y, high.z), Vector3(low.x, low.y, high.z)]
	var b := [Vector3(low.x + slope, high.y, low.z + slope), Vector3(high.x - slope, high.y, low.z + slope), Vector3(high.x - slope, high.y, high.z - slope), Vector3(low.x + slope, high.y, high.z - slope)]
	var out := [b]
	for k in 4:
		var n := (k + 1) % 4
		out.append([a[k], b[k], b[n], a[n]])
	return out


## One sleeper a metre long and a metre broad, to be stretched, in lengths whose edges the shader makes uneven.
func _board() -> ArrayMesh:
	if stuff.has("board"):
		return stuff.board
	var rings := [-0.5, -0.45, -0.35, -0.2, -0.05, 0.1, 0.25, 0.4, 0.5]
	var section := [Vector2(-0.5, -0.14), Vector2(-0.5, -0.014), Vector2(-0.45, 0.0), Vector2(0.45, 0.0), Vector2(0.5, -0.014), Vector2(0.5, -0.14)]
	var faces := []
	for i in rings.size() - 1:
		for k in section.size() - 1:
			var a: Vector2 = section[k]
			var b: Vector2 = section[k + 1]
			faces.append([Vector3(rings[i], a.y, a.x), Vector3(rings[i + 1], a.y, a.x), Vector3(rings[i + 1], b.y, b.x), Vector3(rings[i], b.y, b.x)])
	for end: float in [-0.5, 0.5]:
		var cap := []
		for p: Vector2 in section:
			cap.append(Vector3(end, p.y, p.x))
		if end > 0.0:
			cap.reverse()
		faces.append(cap)
	stuff.board = _faces(faces)
	return stuff.board


func _bar() -> ArrayMesh:
	if not stuff.has("bar"):
		stuff.bar = _faces([[Vector3(-0.5, 0, -0.5), Vector3(0.5, 0, -0.5), Vector3(0.5, 0, 0.5), Vector3(-0.5, 0, 0.5)]])
	return stuff.bar


func _plate() -> ArrayMesh:
	if not stuff.has("plate"):
		stuff.plate = _faces(_block(Vector3(-0.5, 0.0, -0.5), Vector3(0.5, 1.0, 0.5), 0.02))
	return stuff.plate


## Two spikes on one side of a rail, their heads hooked over its foot: z along the rail, x away from it.
func _spikes() -> ArrayMesh:
	if not stuff.has("spikes"):
		var faces := []
		for z: float in [-0.055, 0.05]:
			faces.append_array(_block(Vector3(0.002, 0.0, z - 0.009), Vector3(0.020, 0.022, z + 0.009)))
			faces.append_array(_block(Vector3(-0.018, 0.012, z - 0.015), Vector3(0.026, 0.032, z + 0.015), 0.006))
		stuff.spikes = _faces(faces)
	return stuff.spikes


## A rail joint: a plate against each side of the web, held by four bolts with square heads and nuts.
func _fishplates() -> ArrayMesh:
	if not stuff.has("fishplates"):
		var faces := []
		for side: float in [-1.0, 1.0]:
			var a := Vector3(side * 0.010, 0.024, -0.24)
			var b := Vector3(side * 0.034, 0.108, 0.24)
			faces.append_array(_block(Vector3(minf(a.x, b.x), a.y, a.z), Vector3(maxf(a.x, b.x), b.y, b.z), 0.004))
			for z: float in [-0.18, -0.065, 0.065, 0.18]:
				var c := Vector3(side * 0.034, 0.052, z - 0.016)
				var d := Vector3(side * 0.058, 0.084, z + 0.016)
				faces.append_array(_block(Vector3(minf(c.x, d.x), c.y, c.z), Vector3(maxf(c.x, d.x), d.y, d.z), 0.003))
		stuff.fishplates = _faces(faces)
	return stuff.fishplates
