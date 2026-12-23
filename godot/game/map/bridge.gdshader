shader_type spatial;
render_mode cull_disabled;

/// A bridge of the look trial, a single span with its two slopes along x, bent along the way its track runs,
/// stretched to how far it reaches, raised to how high it stands and its level part repeated as often as it takes.
/// INSTANCE_CUSTOM: which of the repeated ones this is, and how far beside the way it stands.

/// The model: half its level part, one slope and how high its deck lies.
const float HALF = 19.8;
const float SLOPE = 72.0;
const float HIGH = 10.0;
/// How much of the pier under the end of the level part stands past that.
const float PIER = 2.5;
const float BENT = 1.0 / 6.0;
const float STEEP = 1.0 / (1.0 - BENT);

/// The way at even steps from its start to its end: where it is and which way it runs there.
uniform sampler2D way : filter_nearest, repeat_disable;
uniform float way_long;
/// How far along the way the level part begins and ends and the second slope ends, and how high it stands.
uniform float level;
uniform float level_to;
uniform float foot_to;
uniform float high;
uniform float turns;
uniform float narrow;
/// The stretches of tracks that leave the bridge to its side, from x and y to x and y, and how high both ends lie: no
/// parapet stands so near to them.
uniform int leaving_many = 0;
uniform vec4 leaving[96];
uniform vec2 leaving_up[96];
uniform float parapet = 2.3;

varying vec3 here;
varying float deck_up;
varying float gone;

float rise(float x) {
	float u = clamp((HALF + SLOPE - abs(x)) / SLOPE, 0.0, 1.0);
	if (u < BENT) {
		return HIGH * STEEP * u * u / (2.0 * BENT);
	}
	return HIGH * (u > 1.0 - BENT ? 1.0 - STEEP * (1.0 - u) * (1.0 - u) / (2.0 * BENT) : STEEP * (u - BENT / 2.0));
}

/// Whether nothing joins the bridge at the end a part of the model lies towards, so that it ends there with its last pier.
bool ends_at(float x) {
	return (x < 0.0 ? level : foot_to - level_to) < 1.0;
}

float along(float x, float turn) {
	if (x < -HALF && turn < 0.5) {
		return ends_at(x) ? level + x + HALF : level * (1.0 + (x + HALF) / SLOPE);
	}
	if (x > HALF && turn > turns - 1.5) {
		return level_to + (x - HALF) * (ends_at(x) ? 1.0 : (foot_to - level_to) / SLOPE);
	}
	return level + (level_to - level) * (turn + (x + HALF) / (2.0 * HALF)) / turns;
}

void vertex() {
	float turn = INSTANCE_CUSTOM.x;
	float x = VERTEX.x;
	bool sloped = abs(x) > HALF;
	gone = sloped && (high == 0.0 || (turn > 0.5 && x < 0.0) || (turn < turns - 1.5 && x > 0.0)) ? abs(x) - HALF : 0.0;
	if (sloped && gone == 0.0 && ends_at(x)) {
		gone = max(abs(x) - HALF - PIER, 0.0);
	}
	float s = along(x, turn);
	float steps = float(textureSize(way, 0).x - 1);
	float step_at = clamp(s / way_long, 0.0, 1.0) * steps;
	int from = min(int(step_at), int(steps) - 1);
	vec4 spot = mix(texelFetch(way, ivec2(from, 0), 0), texelFetch(way, ivec2(from + 1, 0), 0), step_at - float(from));
	vec2 ahead = normalize(spot.zw);
	vec2 side = vec2(-ahead.y, ahead.x);
	vec2 at = spot.xy + ahead * (s - clamp(s, 0.0, way_long)) + side * (VERTEX.z * narrow + INSTANCE_CUSTOM.y);
	float deck = rise(x);
	deck_up = deck * high / HIGH;
	VERTEX = vec3(at.x, VERTEX.y > deck ? VERTEX.y - deck + deck_up : VERTEX.y * high / HIGH, at.y);
	vec2 flat_way = ahead * NORMAL.x + side * NORMAL.z;
	NORMAL = normalize(vec3(flat_way.x, NORMAL.y, flat_way.y));
	here = VERTEX;
}

void fragment() {
	if (gone > 0.03) {
		discard;
	}
	for (int k = 0; k < leaving_many; k++) {
		vec2 from = leaving[k].xy;
		vec2 on = leaving[k].zw - from;
		vec2 off = here.xz - from;
		float share = clamp(dot(off, on) / max(dot(on, on), 1e-6), 0.0, 1.0);
		float up = mix(leaving_up[k].x, leaving_up[k].y, share);
		if (length(off - on * share) < parapet && abs(up - deck_up) < 1.0 && here.y > up - 0.1) {
			discard;
		}
	}
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.95;
	METALLIC = 0.0;
	SPECULAR = 0.5;
}
