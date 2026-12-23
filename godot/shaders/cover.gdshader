shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

// The ground of a village or a town over the meadow: trodden earth, gravel, mown grass, setts and flagstones. Two pictures tell how
// deep every spot lies inside each of them, in metres, so that an edge is as sharp close up as from afar. Setts go missing stone by
// stone along theirs, and earth fades into the grass as a farmyard does (patch.gdshader).

#include "res://shaders/noise.gdshaderinc"

uniform sampler2D soft : filter_linear_mipmap, repeat_disable;
uniform sampler2D hard : filter_linear_mipmap, repeat_disable;
uniform sampler2DArray paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
// How much of the light the pictures' lightest point gives back.
uniform float light = 1.3;
uniform vec3 dry = vec3(0.235, 0.232, 0.075);
// What a street's setts are darkened by and a square's small ones lightened.
uniform vec3 carriageway = vec3(0.76, 0.79, 0.77);
uniform vec3 square = vec3(1.02, 1.05, 0.98);
// Mown grass is as light as the meadow's own turf, lying one way and the other where the mower went up and down.
uniform vec3 lawn = vec3(1.66, 1.72, 2.2);
const float MOWN = 1.6;

// Of the pavings, in the order their pictures lie in: how far each repeats and how ragged its edge is, in metres.
const float REPEAT[8] = float[](8.4, 8.4, 8.4, 7.2, 6.0, 8.4, 8.4, 6.0);
const float RAGGED[8] = float[](0.5, 0.5, 0.35, 0.1, 0.12, 0.35, 0.0, 0.0);
const int DIRT = 6;
const int ASPHALT = 7;

// The asphalt streets of a cell run this far from its corner; down their middle goes a broken white line.
const float CELL = 72.0;
const float STREET = 4.5;
const vec3 PAINT = vec3(0.62, 0.61, 0.56);

varying vec2 spot;
varying float asphalt;

void vertex() {
	spot = UV2;
	asphalt = COLOR.r;
}

// How much of a broken line, three metres to every six, covers a spot some way beside a street's middle and along it.
float dashes(float aside, float along, float pixel) {
	float short_of = abs(mod(along - STREET + CELL / 2.0, CELL) - CELL / 2.0);
	float half_wide = max(0.07, 0.3 * pixel);
	float line = 1.0 - smoothstep(half_wide - 0.5 * pixel, half_wide + 0.5 * pixel, abs(aside));
	float dash = abs(mod(along, 6.0) - 3.0);
	return line * (1.0 - smoothstep(1.5 - 0.5 * pixel, 1.5 + 0.5 * pixel, dash)) * step(7.5, short_of);
}

// How deep inside a stuff a spot lies, in metres, up to two.
vec4 depths(vec4 told) {
	return (told - 0.5) * 4.0;
}

void lay(inout vec4 all, vec3 colour, float cover) {
	all = vec4(colour * cover, cover) + all * (1.0 - cover);
}

void pave(inout vec4 all, int which, float deep, float pixel, vec3 tint) {
	if (deep < -0.6) {
		return;
	}
	vec4 seen = texture(paving, vec3(spot / REPEAT[which], float(which)));
	float edge = deep - (seen.a - 0.35) * RAGGED[which];
	float cover = smoothstep(-0.6 * pixel, 0.6 * pixel, edge);
	float broad = 0.9 + 0.2 * vnoise(spot * 0.16 + float(which) * 7.0);
	lay(all, seen.rgb * light * broad * tint, cover);
}

void fragment() {
	float pixel = max(length(fwidth(spot)), 0.02);
	vec4 a = depths(texture(soft, UV));
	vec4 b = depths(texture(hard, UV));
	vec4 all = vec4(0.0);
	float broad = vnoise(spot * 0.45);
	float bare = a.r + (broad - 0.5) * 0.7 + (vnoise(spot * 1.7 + 5.0) - 0.5) * 0.45;
	if (bare > -0.7) {
		vec3 ground = texture(paving, vec3(spot / REPEAT[DIRT], float(DIRT))).rgb * light;
		// Grass creeps in from the edge blade by blade, and the ground dries before it is worn bare.
		float blade = (vnoise(spot * vec2(9.0, 13.0)) - 0.5) * 0.5 + (vnoise(spot * vec2(27.0, 21.0)) - 0.5) * 0.3;
		blade *= 1.0 - smoothstep(0.04, 0.14, pixel);
		float cover = smoothstep(-0.10 - pixel, 0.10 + pixel, bare + blade);
		ground *= 0.84 + 0.32 * vnoise(spot * 0.3 + 11.0);
		ground *= mix(0.86, 1.0, smoothstep(0.0, 0.5, bare));
		float rut = a.a + (vnoise(spot * 0.8 + 3.0) - 0.5) * 0.24;
		ground *= 1.0 - 0.36 * smoothstep(-0.14, 0.16, rut);
		// Rain stands in the ruts here and there.
		float wet = 0.55 * a.a + 1.5 * (vnoise(spot * 0.31 + 31.0) - 0.885);
		float water = smoothstep(0.0, 0.05 + 0.5 * pixel, wet);
		ground = mix(ground, mix(vec3(0.13, 0.12, 0.10), vec3(0.19, 0.22, 0.23), smoothstep(0.0, 0.16, wet)), water);
		lay(all, dry, 0.55 * smoothstep(-0.7, 0.1, bare));
		lay(all, ground, cover);
	}
	// Water and dirt gather in the gutters.
	vec3 street = vec3(1.0 - 0.3 * smoothstep(-0.35, 0.25, a.a + 0.3 * (vnoise(spot * 0.7) - 0.5)));
	float swath = abs(fract(spot.x / (2.0 * MOWN)) * 2.0 - 1.0) - 0.5;
	pave(all, 5, a.b, pixel, lawn * (1.0 + 0.09 * clamp(swath * 2.0 * MOWN / (0.12 + pixel), -1.0, 1.0)));
	pave(all, 4, a.g, pixel, vec3(1.0));
	pave(all, 2, b.b, pixel, square);
	if (asphalt > 0.5) {
		pave(all, ASPHALT, max(b.r, b.g), pixel, street * mix(1.0, 0.86, smoothstep(0.55, 0.75, vnoise(spot * 0.21 + 9.0))));
		vec2 aside = mod(spot - STREET + CELL / 2.0, CELL) - CELL / 2.0;
		float line = max(dashes(aside.x, spot.y, pixel), dashes(aside.y, spot.x, pixel)) * step(0.5, max(b.r, b.g));
		all.rgb = mix(all.rgb, PAINT * all.a, line * (0.6 + 0.4 * vnoise(spot * 3.0)));
	} else {
		pave(all, 0, b.r, pixel, street * carriageway);
		pave(all, 1, b.g, pixel, street * carriageway);
	}
	pave(all, 3, b.a, pixel, vec3(1.0));
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = all.rgb / max(all.a, 0.004);
	ALPHA = all.a;
	PREMUL_ALPHA_FACTOR = all.a;
	ROUGHNESS = 1.0;
}
