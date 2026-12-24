class_name MapGrey
extends RefCounted
## The materials of what is only planned: the same as of what stands, in light shades of grey.

## How light the grey is of what gives back all light, and the lightest there is: dark timber is lifted more than stone.
const LIGHT := 1.9
const LIFTED := 0.6
const LIGHTEST := 0.82
const DRAWN := "\n	ALBEDO = vec3(min(%f * pow(dot(ALBEDO, vec3(0.30, 0.59, 0.11)), %f), %f));\n"
const DEPTH := 0
## What is seen through everything, the lowest first, and how light each is of that, so that sleepers show on their bed.
const BED := 10
const SLEEPERS := 11
const RAILS := 12
const TONES := {DEPTH: 1.0, BED: 0.8, SLEEPERS: 0.38, RAILS: 1.2}
## Where the bed of track thins out into the ground, which nobody lays (shaders/ballast.gdshader).
const THINS := "vec3 below ="

static var _made := {}


## `over`: DEPTH for what stands among the rest, or for what is seen through everything which of it lies over which.
static func of(material: Material, over := DEPTH) -> Material:
	if material == null:
		return null
	var key := [material, over]
	if not _made.has(key):
		var one: Material = material.duplicate()
		if one is ShaderMaterial:
			one.shader = _drained((material as ShaderMaterial).shader, over)
		elif one is BaseMaterial3D:
			var light: float = one.albedo_color.srgb_to_linear().get_luminance()
			one.albedo_color = (Color.WHITE * minf(LIGHT * TONES[over] * pow(light, LIFTED), LIGHTEST)).linear_to_srgb()
			one.albedo_color.a = 1.0
			one.albedo_texture = null
			one.vertex_color_use_as_albedo = false
			one.no_depth_test = over != DEPTH
		if over != DEPTH:
			one.render_priority = over
		_made[key] = one
	return _made[key]


## A shader whose colours end in grey.
static func _drained(shader: Shader, over: int) -> Shader:
	var key := [shader, over]
	if not _made.has(key):
		var code := shader.code
		var at := code.find("{", code.find("void fragment()"))
		var deep := 1
		while deep > 0:
			at += 1
			deep += int(code[at] == "{") - int(code[at] == "}")
		code = code.insert(at, DRAWN % [LIGHT * TONES[over], LIFTED, LIGHTEST])
		if over == BED:
			code = code.replace(THINS, "if (share < 0.5) { discard; }\n	" + THINS)
		if over != DEPTH:
			code = code.replace("shader_type spatial;", "shader_type spatial;\nrender_mode depth_test_disabled;")
		var one := Shader.new()
		one.code = code
		_made[key] = one
	return _made[key]
