shader_type canvas_item;
render_mode unshaded, skip_vertex_transform;

/// A line between a building and a place it traded with, arching low over the ground, or the glints running
/// along it. UV: how high it is over the plain, in metres, and on which side of its middle this corner is.
/// CUSTOM0: which way it runs there, x and y on the plain and up. CUSTOM1: how far it has come and has still to go,
/// in metres, and how far ahead of the others its glints are, as a share of how far apart they run.

/// How many pixels there are to each point of the screen, how many points to a metre, along and up, and how
/// many points wide a line is.
uniform float density = 1.0;
uniform float metre = 1.0;
uniform float rise = 1.0;
uniform float wide = 3.0;
/// For how many seconds the glints have run; none for the line itself.
uniform float seconds = -1.0;
uniform vec3 glint : source_color = vec3(1.0, 0.98, 0.957);

/// How far a line keeps to the right of its way in its middle, how far apart its glints run, how long each is and
/// how far it goes in a second, all in widths of the line.
const float ASIDE = 0.7;
const float APART = 43.0;
const float LONG = 15.0;
const float PACE = 23.0;
/// A glint is strokes laid over each other, each this share of its length and this dense.
const vec4 STROKES = vec4(0.78, 0.58, 0.42, 0.22);
const float DENSE = 0.2;

varying float off;
varying float run;
varying vec2 ends;
varying float ahead;

void vertex() {
	vec2 goes = mat2(MODEL_MATRIX[0].xy, MODEL_MATRIX[1].xy) * CUSTOM0.xy - vec2(0.0, CUSTOM0.z * rise);
	vec2 at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy - vec2(0.0, UV.x * rise);
	float whole = CUSTOM1.x + CUSTOM1.y;
	float middle = 4.0 * CUSTOM1.x * CUSTOM1.y / (whole * whole);
	off = UV.y * (0.5 * wide + 1.0);
	run = CUSTOM1.x * metre;
	ends = CUSTOM1.xy * length(goes) / length(CUSTOM0.xyz);
	ahead = CUSTOM1.z;
	VERTEX = at + normalize(vec2(-goes.y, goes.x)) * (off + ASIDE * wide * middle);
}

void fragment() {
	float past = max(0.5 * wide - min(ends.x, ends.y), 0.0);
	float cover = clamp((0.5 * wide - length(vec2(off, past))) * density + 0.5, 0.0, 1.0);
	if (seconds >= 0.0) {
		float apart = APART * wide;
		float from = run - (seconds * PACE / APART + ahead) * apart;
		float away = abs(mod(from, apart) - 0.5 * apart);
		vec4 strokes = clamp((STROKES * 0.5 * LONG * wide - away) * density + 0.5, 0.0, 1.0);
		COLOR = vec4(glint, cover * (1.0 - pow(1.0 - DENSE, dot(strokes, vec4(1.0)))));
	} else {
		COLOR.a *= cover;
	}
}
