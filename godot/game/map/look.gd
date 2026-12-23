class_name MapLook
extends RefCounted
## The light the map stands in, the look trial's own, turned with the camera.

const SUN := Vector3(-0.62, 0.80, 0.34)
## What shows where there is no land.
const NOTHING := Color(0.09, 0.12, 0.13)

static var _noise: ImageTexture


static func view_basis() -> Basis:
	return Basis.from_euler(Vector3(-GameView.PITCH, GameView.YAW, 0.0))


static func sun_way() -> Vector3:
	return Basis(Vector3.UP, GameView.YAW) * SUN.normalized()


static func environment() -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = NOTHING
	var sky := Sky.new()
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	var air := ProceduralSkyMaterial.new()
	air.sky_top_color = Color(0.55, 0.68, 0.85)
	air.sky_horizon_color = Color(0.82, 0.85, 0.86)
	air.ground_bottom_color = Color(0.35, 0.38, 0.28)
	air.ground_horizon_color = Color(0.7, 0.72, 0.66)
	sky.sky_material = air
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
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.92
	env.adjustment_contrast = 1.04
	return env


static func sunlight() -> DirectionalLight3D:
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.96, 0.9)
	sun.shadow_enabled = true
	sun.shadow_blur = 0.8
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_fade_start = 1.0
	sun.basis = Basis.looking_at(-sun_way(), Vector3.UP)
	return sun


## The noise of the ground (turf.gdshaderinc): clouds of several sizes, and bumps.
static func noise() -> ImageTexture:
	if _noise != null:
		return _noise
	const WIDE := 1024
	var clouds := FastNoiseLite.new()
	clouds.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	clouds.frequency = 8.0 / WIDE
	clouds.fractal_octaves = 5
	clouds.fractal_gain = 0.5
	var bumps := FastNoiseLite.new()
	bumps.seed = 3
	bumps.noise_type = FastNoiseLite.TYPE_VALUE_CUBIC
	bumps.frequency = 64.0 / WIDE
	bumps.fractal_type = FastNoiseLite.FRACTAL_NONE
	var a := clouds.get_seamless_image(WIDE, WIDE)
	var b := bumps.get_seamless_image(WIDE, WIDE)
	a.convert(Image.FORMAT_L8)
	b.convert(Image.FORMAT_L8)
	var both := PackedByteArray()
	var first := a.get_data()
	var second := b.get_data()
	both.resize(2 * WIDE * WIDE)
	for i in WIDE * WIDE:
		both[2 * i] = first[i]
		both[2 * i + 1] = second[i]
	var image := Image.create_from_data(WIDE, WIDE, false, Image.FORMAT_RG8, both)
	image.generate_mipmaps()
	_noise = ImageTexture.create_from_image(image)
	return _noise
