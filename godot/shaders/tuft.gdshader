shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_disabled, specular_disabled, world_vertex_coords;

/// A tuft of grass or a clump of flowers, standing as a card with its photograph on it. It stands upright where its
/// foremost blade touches the ground, looks at the camera and takes the colour of the ground under it.
/// INSTANCE_CUSTOM: its own number, below how thick such tufts stand if it is there, always when it is less than nothing;
/// its square on the sheet, tufts first and then flowers; how big it is; how dry it is where it stands on a river's bank, as
/// high as it was put there.

#include "res://shaders/meadow.gdshaderinc"

uniform sampler2D tufts : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D flowers : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D heights : filter_linear, repeat_disable;
/// How far the nearest track, street or yard lies, from two metres inside it to six away.
uniform sampler2D bounds : source_color, filter_linear, repeat_disable;
uniform vec3 right = vec3(1.0, 0.0, 0.0);
uniform vec3 back = vec3(0.0, 0.0, 1.0);
/// How much taller than on the picture an upright thing is, looked down on at the camera's angle.
uniform float stretch = 1.2247;
/// And how much longer than on the picture the ground is that runs away from the camera.
uniform float deep = 1.7321;
uniform float height_step = 2.5;
/// What part of its square each tuft and clump takes up, from the upper left corner to the lower right one.
uniform vec4 boxes[80];
/// How far the picture's foot lies before the tuft's root, on the ground.
uniform float shown = 1.0;

const float CARD = 1.6;
const vec2 TUFTS = vec2(8.0, 6.0);
const vec2 FLOWERS = vec2(8.0, 4.0);
const float SHORT = 24.0;
const float TALL = 40.0;
/// Dry grass, and what its blades are tinted in the shade and in the light.
const vec3 DRY = vec3(0.2950, 0.3480, 0.0770);
const vec3 DUSKY = vec3(0.98, 0.94, 0.94);
const vec3 BLEACHED = vec3(1.30, 1.18, 0.98);

varying flat vec3 ground;
varying flat float bloom;
varying flat float seen;
varying float sunny;
varying flat float dry;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float own = INSTANCE_CUSTOM.r;
	float cell = INSTANCE_CUSTOM.g;
	float size = INSTANCE_CUSTOM.b;
	vec2 on = (root.xz - meadow_lo) / meadow_size;
	vec4 land = textureLod(meadow_colours, on, 0.0);
	vec4 state = textureLod(meadow_state, on, 0.0);
	float room = textureLod(bounds, on, 0.0).r * 8.0 - 2.0;
	float much = cell < SHORT ? state.r : cell < TALL ? state.g : state.b;
	float there = own < 0.0 ? 1.0 : smoothstep(0.0, 0.14, much - own) * smoothstep(0.05, 0.35, room);
	bloom = 0.0;
	vec2 sheet = TUFTS;
	float foot = 0.27;
	float side = 0.47;
	if (cell >= TUFTS.x * TUFTS.y) {
		bloom = 1.0;
		float kind = state.a + 0.1 * (own - 0.5);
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
	if (INSTANCE_CUSTOM.a == 0.0) {
		root.y = textureLod(heights, ((root.xz - meadow_lo) / height_step + 0.5) / vec2(textureSize(heights, 0)), 0.0).r;
	}
	VERTEX = root + right * (q.x - side) * CARD * size + back * foot * CARD * size * deep + vec3(0.0, (1.0 - q.y) * CARD * size * stretch, 0.0);
	NORMAL = vec3(0.0, 1.0, 0.0);
	ground = mix(land.rgb, DRY, INSTANCE_CUSTOM.a);
	seen = there * shown;
	dry = INSTANCE_CUSTOM.a;
}

void fragment() {
	vec4 t = bloom > 0.5 ? texture(flowers, UV) : texture(tufts, UV);
	// most of a card is the air between its blades, and lighting that costs as much as lighting them
	if (t.a * seen < 0.004) {
		discard;
	}
	if (bloom > 0.5) {
		ALBEDO = t.rgb * seen;
		ALPHA = t.a * seen;
		sunny = BLOOMING.x;
		AO = BLOOMING.y;
	} else {
		vec2 light = t.rg * MOST;
		vec2 own = light / max(t.a, 0.05);
		vec3 tint = DEEP * blade_tint(own);
		if (dry > 0.0) {
			// from further off light and dark blades run together, so they are drawn apart
			float afar = smoothstep(0.03, 0.12, 12.8 * length(vec2(dFdx(UV.x), dFdy(UV.x))));
			light *= mix(1.0, clamp(1.30 - 0.18 / max(own.x, 0.1), 0.65, 1.30), afar);
			tint = mix(tint, mix(DUSKY, BLEACHED, smoothstep(0.3, 1.7, SUNNY * own.x + (1.0 - SUNNY) * own.y)), dry);
		}
		ALBEDO = mix(ground * tint, STRAW, dryness(t.b)) * seen;
		ALPHA = t.a * seen;
		sunny = light.x;
		AO = light.y;
	}
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	DIFFUSE_LIGHT += 0.437 * ATTENUATION * sunny * LIGHT_COLOR / PI;
}
