shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_disabled, specular_disabled, world_vertex_coords;

/// A tuft of grass or a clump of flowers, standing as a card with its photograph on it, after the look trial's
/// (shaders/tuft.gdshader). It stands upright where its foremost blade touches the ground, looks at the camera and takes
/// the colour of the ground under it.
/// INSTANCE_CUSTOM: its own number, below how thick such tufts stand if it is there; its square on the sheet, tufts
/// first and then flowers; how big it is.

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/lots.gdshaderinc"

uniform sampler2D tufts : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D flowers : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
/// How much of the ground round the picture is open to grass, how high it lies or whether something stands there, and how dry
/// the grass is by the water (kept_off.gdshader), and which square of the plain that is: its corner and how wide it is.
uniform sampler2D open_ground : filter_linear, repeat_disable;
uniform vec3 open_square = vec3(0.0, 0.0, 1.0);
uniform vec3 right = vec3(1.0, 0.0, 0.0);
uniform vec3 back = vec3(0.0, 0.0, 1.0);
/// How much taller than on the picture an upright thing is, looked down on at the camera's angle.
uniform float stretch = 1.2247;
/// And how much longer than on the picture the ground is that runs away from the camera.
uniform float deep = 1.7321;
/// What part of its square each tuft and clump takes up, from the upper left corner to the lower right one.
uniform vec4 boxes[80];
uniform float shown = 1.0;

const float CARD = 1.6;
const vec2 TUFTS = vec2(8.0, 6.0);
const vec2 FLOWERS = vec2(8.0, 4.0);
const float SHORT = 24.0;
const float TALL = 40.0;
/// Where round the root of a card so big what stands there would be drawn over by it, in metres to its right and towards the
/// camera: it rises before what is behind it, and is itself put up a little before its root. How much further tall grass does.
const vec2 OVER[8] = vec2[](vec2(0.0, -0.65), vec2(0.0, -1.3), vec2(0.0, 0.5), vec2(0.0, 1.0), vec2(-0.45, 0.0), vec2(0.45, 0.0), vec2(-0.45, -0.65), vec2(0.45, -0.65));
const float FURTHER = 1.5;

varying flat vec3 ground;
varying flat vec3 straw;
varying flat float white;
varying flat float bloom;
varying flat float seen;
varying flat float dim;
varying float sunny;

vec3 from_above(vec2 p) {
	return textureLod(open_ground, (p - open_square.xy) / open_square.z, 0.0).rgb;
}

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float own = INSTANCE_CUSTOM.r;
	float cell = INSTANCE_CUSTOM.g;
	float own_cell = cell;
	float size = INSTANCE_CUSTOM.b;
	vec2 on = (root.xz - open_square.xy) / open_square.z;
	vec3 lies = from_above(root.xz);
	float open = on.x > 0.0 && on.y > 0.0 && on.x < 1.0 && on.y < 1.0 && lies.g < STANDS ? lies.r : 0.0;
	float reach = size * (cell >= SHORT && cell < TALL ? FURTHER : 1.0);
	for (int k = 0; k < 8 && open > 0.0; k++) {
		open *= 1.0 - step(STANDS, from_above(root.xz + (right.xz * OVER[k].x + back.xz * OVER[k].y) * reach).g);
	}
	vec4 lie = meadow_lies(root.xz);
	vec3 grows = max(textureLod(meadow_grows, root.xz / LIE, 0.0).rgb, vec3(lies.b, 0.0, 0.0));
	Lands lands = lands_at(root.xz, clouds_at(root.xz / 47.0) - 0.47, bumps_at(root.xz / 6.0) - 0.5);
	vec3 mat = mix(meadow_colour(lie), BANK * 1.1, 0.85 * lies.b);
	Growth all = Growth(grows, mat, mat, STRAW, 0.0);
	if (lands.meadow < 1.0) {
		all = growth(grows, mat, STRAW, textureLod(lands_lie, patches_at(root.xz, 0), 0.0), textureLod(lands_lie, patches_at(root.xz, 1), 0.0), lands);
	}
	grows = all.much * open;
	float much = cell < SHORT ? grows.r : cell < TALL ? grows.g : grows.b;
	float there = smoothstep(0.0, 0.14, much - own);
	bloom = 0.0;
	vec2 sheet = TUFTS;
	float foot = 0.27;
	float side = 0.47;
	if (cell >= TUFTS.x * TUFTS.y) {
		bloom = 1.0;
		float kind = lie.a + 0.1 * (own - 0.5);
		float row = kind < 0.42 ? 0.0 : kind < 0.58 ? 1.0 : kind < 0.68 ? 2.0 : 3.0;
		cell = mod(cell, FLOWERS.x) + row * FLOWERS.x;
		sheet = FLOWERS;
		foot = 0.36;
		side = 0.5;
	}
	size *= mix(0.55, 1.0, there) * step(0.001, there);
	vec4 box = boxes[int(cell + bloom * TUFTS.x * TUFTS.y)];
	vec2 q = mix(box.xy, box.zw, UV);
	vec2 square = vec2(mod(cell, sheet.x), sheet.y - 1.0 - floor(cell / sheet.x));
	UV = (square + clamp(q, 0.004, 0.996)) / sheet;
	root.y = lies.g * HIGHEST;
	VERTEX = root + right * (q.x - side) * CARD * size + back * foot * CARD * size * deep + vec3(0.0, (1.0 - q.y) * CARD * size * stretch, 0.0);
	NORMAL = vec3(0.0, 1.0, 0.0);
	ground = own_cell < SHORT ? all.low : all.tall;
	straw = all.straw;
	white = all.white;
	seen = there * shown;
	dim = whose(root.xz, false) == UNOWNED ? 1.0 : 0.0;
}

void fragment() {
	vec4 t = bloom > 0.5 ? texture(flowers, UV) : texture(tufts, UV);
	// most of a card is the air between its blades, and lighting that costs as much as lighting them
	if (t.a * seen < 0.004) {
		discard;
	}
	vec3 colour = t.rgb;
	if (white > 0.0) {
		float light = max(colour.r, max(colour.g, colour.b));
		colour = mix(colour, vec3(light) * vec3(1.0, 0.99, 0.94), white * step(0.5, bloom));
	}
	sunny = BLOOMING.x;
	AO = BLOOMING.y;
	if (bloom < 0.5) {
		vec2 light = t.rg * MOST;
		colour = mix(ground * DEEP * blade_tint(light / max(t.a, 0.05)), straw, clamp(t.b * 1.5 - 0.45, 0.0, 1.0));
		sunny = light.x;
		AO = light.y;
	}
	if (dim > 0.0) {
		colour = unowned(colour);
	}
	ALBEDO = colour * seen;
	ALPHA = t.a * seen;
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += 0.437 * ATTENUATION * sunny * LIGHT_COLOR / PI;
}
