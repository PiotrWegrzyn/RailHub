shader_type spatial;
render_mode depth_draw_never, specular_disabled, cull_disabled;

// Bare ground laid on the meadow: a farmyard, or a field all round and where it is reaped. How far the ground has gone from meadow
// to bare runs from nothing to one. First the grass dries and wears thin, then bare ground shows between it, spot by spot as the
// picture's alpha ranks them, until nothing else is left. From afar, where the picture no longer tells spots apart, the whole of
// it fades.

#include "res://shaders/field.gdshaderinc"

uniform float metres = 8.5;
// How far a field runs to the right and to the front. A farmyard has neither: how bare it is lies in its vertices' alpha.
uniform vec2 field = vec2(0.0);
uniform vec3 dry = vec3(0.235, 0.232, 0.075);

// How far outside its edge a field begins to dry the meadow and how far inside that all is bare, and how round its corners are.
const float OUTSIDE = 2.0;
const float INSIDE = 3.0;
const float CORNER = 5.0;
const float ROW = 0.25;

varying vec3 world;
varying vec2 spot;
varying float share;
varying float reaped;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = VERTEX.xz;
	share = COLOR.a;
	reaped = UV.x;
}

// How far in from the edge of a field a spot lies.
float inside(vec2 p) {
	vec2 q = abs(p - field / 2.0) - field / 2.0 + CORNER;
	return CORNER - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0);
}

void fragment() {
	vec4 seen = texture(picture, spot / metres);
	float afar = textureQueryLod(picture, spot / metres).y;
	float bare = share;
	float rows = 0.0;
	if (field.x > 0.0) {
		bare = clamp((inside(spot) + OUTSIDE) / (OUTSIDE + INSIDE), 0.0, 1.0);
		float row = floor(spot.y / ROW);
		rows = hash21(vec2(row, 3.0)) - 0.5 + vnoise(vec2(spot.x * 0.7, row * 7.31)) - 0.5;
		rows *= 0.22 * (1.0 - smoothstep(1.5, 3.5, afar));
	}
	float wander = (vnoise(world.xz * 0.21) - 0.5) * 0.42 + (vnoise(world.xz * 0.8 + 5.0) - 0.5) * 0.2;
	bare += 4.0 * bare * (1.0 - bare) * (wander + rows);
	float worn = 0.5 * smoothstep(0.0, 0.5, bare);
	float cover = smoothstep(0.28, 1.0, bare);
	if (field.x > 0.0) {
		cover *= smoothstep(-0.3, 0.3, spot.y - reaped);
	}
	float blur = mix(0.5, 8.0, smoothstep(0.5, 4.5, afar));
	cover = clamp((seen.a - 1.0) / blur + cover * (1.0 + 1.0 / blur), 0.0, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALPHA = cover + worn * (1.0 - cover);
	ALBEDO = mix(dry, seen.rgb * light * ripeness(world.xz), cover / max(ALPHA, 0.001));
	ROUGHNESS = 1.0;
}
