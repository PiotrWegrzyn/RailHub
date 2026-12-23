extends Node3D
## The river of the Godot trial after the old game's: one band from meadow to meadow, its water level and a little lower than
## the land, sand along it here and there (shaders/river.gdshader), and dry grass that stands as cards till far off.

## How far the water reaches from its middle, and how far below the meadow it lies.
const WIDE := 11.3
const LOW := -0.3
## The band cut across from its middle out: how far, and how high.
const CUT: Array[Vector2] = [Vector2(0.0, LOW), Vector2(10.8, LOW), Vector2(11.6, -0.25), Vector2(12.6, -0.09), Vector2(13.6, -0.01), Vector2(14.8, 0.02), Vector2(19.0, 0.02)]
const STEP := 2.0
## Where the sand begins, and how wide it is where the grass closes over it and where it lies open.
const SAND := 11.7
const BARE := Vector2(0.2, 2.7)
## Where the meadow's own grass and flowers begin, and where fields end.
const MEADOW := 16.4
const FIELD := 17.2
## The grass along each bank: from how far to how far from the middle it grows, how many tufts to a metre, which pictures of
## the sheet, how big they are and how dry at the water and at the meadow. First what leans over the water, fewer where the
## sand is open, then what stands behind the sand.
const BELTS := [
	[11.2, 12.2, 3.0, 40, 47, 1.0, 1.5, 0.9, 0.9],
	[11.3, 12.3, 3.6, 0, 23, 0.55, 0.85, 0.9, 1.0],
	[12.2, 17.0, 9.5, 0, 23, 0.85, 1.25, 1.0, 0.65],
	[12.6, 16.8, 2.0, 24, 39, 0.8, 1.1, 1.0, 0.7],
]
## How much further from the water the grass begins behind the sand of a bank seen from its back, so as not to hide it.
const BACK := 0.9

var opens := FastNoiseLite.new()


## How much lower than elsewhere the ground lies so far from a river's middle, so that the band covers it.
static func bed(off: float) -> float:
	return -0.9 * clampf((14.6 - off) / 2.5, 0.0, 1.0)


## Lays a river along `line` as far as it runs over `land`. `keep` is what no grass grows on, as `meadow.lay` takes it.
func lay(line: Curve3D, meadow: Node3D, keep: Array, land: Rect2) -> void:
	var steps := maxi(roundi(line.get_baked_length() / STEP), 1)
	var over := range(steps + 1).filter(func(k: int) -> bool:
		var p := line.sample_baked(k * STEP)
		return land.has_point(Vector2(p.x, p.z)))
	var cut: Array[Vector2] = []
	for k in range(CUT.size() - 1, 0, -1):
		cut.append(Vector2(-CUT[k].x, CUT[k].y))
	cut.append_array(CUT)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_custom_format(0, SurfaceTool.CUSTOM_RGB_FLOAT)
	opens.seed = 1801
	opens.frequency = 0.035
	for k: int in over:
		var s := k * STEP
		var side := _across(line, s)
		var p := line.sample_baked(s)
		for one in cut:
			st.set_uv(Vector2(one.x, s))
			st.set_custom(0, Color(side.x, side.y, _bare(s, one.x), 0.0))
			st.add_vertex(Vector3(p.x + side.x * one.x, one.y, p.z + side.y * one.x))
	var many := cut.size()
	for k in over.size() - 1:
		for i in many - 1:
			var a := k * many + i
			for v: int in [a, a + many + 1, a + 1, a, a + many, a + many + 1]:
				st.add_index(v)
	st.generate_normals()
	var stuff := ShaderMaterial.new()
	stuff.shader = load("res://shaders/river.gdshader")
	stuff.set_shader_parameter("sun", meadow.sun)
	stuff.set_shader_parameter("flat_down", sin(meadow.pitch))
	stuff.set_shader_parameter("wide", WIDE)
	meadow.clothe(stuff)
	var band := MeshInstance3D.new()
	band.mesh = st.commit()
	band.material_override = stuff
	band.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(band)
	meadow.stand(_grown(line, over[0], over[-1], keep, Vector2(0.0, 1.0).rotated(-meadow.turn)))


## Which way across the river lies, on the ground, a little smoothed.
func _across(line: Curve3D, s: float) -> Vector2:
	var along := line.sample_baked(minf(s + 4.0, line.get_baked_length())) - line.sample_baked(maxf(s - 4.0, 0.0))
	return Vector2(-along.z, along.x).normalized()


## How wide the sand is so far along the river, on the side `off` lies on.
func _bare(s: float, off: float) -> float:
	return lerpf(BARE.x, BARE.y, smoothstep(-0.12, 0.26, opens.get_noise_2d(s, 400.0 * signf(off))))


func _grown(line: Curve3D, first: int, last: int, keep: Array, viewer: Vector2) -> Array:
	var boxes := keep.filter(func(thing: Array) -> bool: return thing.size() > 2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1847
	var some := FastNoiseLite.new()
	some.seed = 1847
	some.frequency = 0.11
	var middles := PackedVector2Array()
	var sides := PackedVector2Array()
	var near := []
	for k in range(first, last + 1):
		var p := line.sample_baked(k * STEP)
		var middle := Vector2(p.x, p.z)
		middles.append(middle)
		sides.append(_across(line, k * STEP))
		near.append(boxes.filter(func(box: Array) -> bool: return middle.distance_to(box[0]) < 20.0 + box[1].length()))
	var grown := []
	for belt: Array in BELTS:
		for k in int(2.0 * STEP * (last - first) * belt[2]):
			var along := rng.randf() * (last - first)
			var far := rng.randf()
			var luck := rng.randf()
			var which := rng.randi_range(belt[3], belt[4])
			var big := rng.randf_range(belt[5], belt[6])
			var i := int(along)
			var side := 1.0 if k % 2 == 0 else -1.0
			var out := sides[i].lerp(sides[i + 1], along - i) * side
			var off := lerpf(belt[0], belt[1], far)
			var bare := _bare((first + along) * STEP, side)
			var at := middles[i].lerp(middles[i + 1], along - i) + out * off
			var thick := 0.80 + 0.7 * some.get_noise_2dv(at)
			if belt[1] < SAND + 1.0:
				thick *= 1.0 - 0.75 * inverse_lerp(BARE.x, BARE.y, bare)
			elif off < SAND + bare + BACK * maxf(out.dot(viewer), 0.0) * minf(bare, 1.0) - 0.3 * luck:
				continue
			if luck > thick or _taken(at, near[i]):
				continue
			grown.append([at, which, big, _high(off), lerpf(belt[7], belt[8], far)])
	return grown


func _taken(at: Vector2, boxes: Array) -> bool:
	for box: Array in boxes:
		var q: Vector2 = (at - box[0]).rotated(-box[2]).abs() - box[1]
		if maxf(q.x, q.y) < 0.4:
			return true
	return false


## How high the bank is so far from the middle.
func _high(off: float) -> float:
	for k in range(1, CUT.size()):
		if off < CUT[k].x:
			return remap(off, CUT[k - 1].x, CUT[k].x, CUT[k - 1].y, CUT[k].y)
	return CUT[-1].y
