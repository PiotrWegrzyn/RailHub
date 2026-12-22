shader_type spatial;
render_mode diffuse_lambert_wrap, cull_disabled;

#include "res://shaders/noise.gdshaderinc"

const vec2 SETT = vec2(0.13, 0.21);

// The setts of a street, each drawn `many` times its size.
vec3 setts(vec2 q, float many) {
	vec2 size = SETT * many;
	float course = floor(q.x / size.x);
	float across = (q.y + hash21(vec2(course, 3.0)) * size.y) / size.y;
	vec2 cell = vec2(course, floor(across));
	vec2 f = vec2(fract(q.x / size.x), fract(across));
	float joint = smoothstep(0.0, 0.16, f.x) * smoothstep(1.0, 0.84, f.x) * smoothstep(0.0, 0.08, f.y) * smoothstep(1.0, 0.92, f.y);
	float tone = hash21(cell);
	vec3 stone = mix(vec3(0.42, 0.40, 0.37), vec3(0.60, 0.57, 0.52), tone);
	stone = mix(stone, vec3(0.52, 0.45, 0.38), step(0.82, hash21(cell + 9.0)) * 0.6);
	stone *= 0.86 + 0.2 * vnoise(q * 0.35);
	float worn = vnoise(vec2(q.x * 0.15, q.y * 1.2));
	stone *= 0.92 + 0.1 * worn;
	return mix(vec3(0.25, 0.23, 0.21), stone, joint);
}

void fragment() {
	// From afar two, four or eight setts are drawn as one, for courses less than two pixels wide weave into stripes.
	vec2 pixel = fwidth(UV) / SETT;
	float octave = max(0.0, log2(max(pixel.x, pixel.y) / 0.35));
	float many = exp2(floor(octave));
	vec3 c = mix(setts(UV, many), setts(UV, many * 2.0), smoothstep(0.0, 1.0, fract(octave)));
	ALBEDO = c * c * 1.15;
	ROUGHNESS = 0.9;
}
