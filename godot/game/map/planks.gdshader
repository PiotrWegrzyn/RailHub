shader_type spatial;
render_mode specular_disabled, cull_disabled;

/// What lies between the rails where a road crosses track: old planks, slabs of concrete or plates of rubber, the
/// rails and the gaps for the wheels beside them cut into it, and the slopes the road climbs to it by.
/// UV: how far along the track and across it, in metres. UV2: how far out its outermost track lies, and whether this
/// is level.

#include "res://shaders/noise.gdshaderinc"

uniform int made = 1;
/// The pavings of streets (street.gdshader) and which of them the road is of, how far that repeats and its tint.
uniform sampler2DArray paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform int road = 7;
uniform float repeats = 6.0;
uniform vec3 tint = vec3(1.3);

varying vec2 spot;

void vertex() {
	spot = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

const float RAIL = 0.7535;
const float APART = 5.0;

float line(float aside, float half_wide, float pixel) {
	float wide = max(half_wide, 0.35 * pixel);
	return (1.0 - smoothstep(wide - 0.5 * pixel, wide + 0.5 * pixel, abs(aside))) * min(1.0, half_wide / wide);
}

void fragment() {
	float pixel = max(length(fwidth(UV)) * 0.7, 0.004);
	vec2 board = made == 1 ? vec2(2.6, 0.24) : made == 2 ? vec2(3.0, 1.28) : vec2(0.9, 0.62);
	float row = floor(UV.y / board.y);
	float along = UV.x / board.x + 0.37 * row * float(made == 1);
	float own = hash21(vec2(floor(along), row) + 3.0);
	float gaps = max(line((fract(UV.y / board.y) - 0.5) * board.y - 0.5 * board.y * sign(fract(UV.y / board.y) - 0.5), 0.012, pixel),
		line((fract(along) - 0.5) * board.x - 0.5 * board.x * sign(fract(along) - 0.5), 0.012, pixel));
	vec3 seen = made == 1 ? vec3(0.150, 0.118, 0.086) * (0.75 + 0.6 * own) : made == 2 ? vec3(0.44, 0.43, 0.41) * (0.88 + 0.2 * own) : vec3(0.055) * (0.85 + 0.4 * own);
	seen *= 0.88 + 0.24 * vnoise(UV * vec2(1.7, 9.0));
	seen *= 1.0 - 0.6 * gaps;
	// the tracks lie APART from one another, as many as reach out so far
	float off = UV.y + UV2.x;
	float nearest = UV2.x < 0.1 ? UV.y : off - APART * clamp(round(off / APART), 0.0, round(2.0 * UV2.x / APART));
	float from_rail = abs(nearest) - RAIL;
	if (UV2.y > 0.5) {
		seen = mix(seen, vec3(0.02), line(from_rail + 0.075, 0.035, pixel) * 0.9);
		seen = mix(seen, vec3(0.42, 0.41, 0.40), line(from_rail, 0.036, pixel));
	} else {
		seen = texture(paving, vec3(spot / repeats, float(road))).rgb * tint;
	}
	ALBEDO = seen;
	ROUGHNESS = 1.0;
}
