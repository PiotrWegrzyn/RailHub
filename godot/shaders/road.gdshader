shader_type spatial;
render_mode diffuse_lambert_wrap, cull_disabled;

#include "res://shaders/noise.gdshaderinc"

void fragment() {
	vec2 q = UV;
	float course = floor(q.x / 0.13);
	float across = (q.y + hash21(vec2(course, 3.0)) * 0.21) / 0.21;
	vec2 cell = vec2(course, floor(across));
	vec2 f = vec2(fract(q.x / 0.13), fract(across));
	float joint = smoothstep(0.0, 0.16, f.x) * smoothstep(1.0, 0.84, f.x) * smoothstep(0.0, 0.08, f.y) * smoothstep(1.0, 0.92, f.y);
	float tone = hash21(cell);
	vec3 stone = mix(vec3(0.42, 0.40, 0.37), vec3(0.60, 0.57, 0.52), tone);
	stone = mix(stone, vec3(0.52, 0.45, 0.38), step(0.82, hash21(cell + 9.0)) * 0.6);
	stone *= 0.86 + 0.2 * vnoise(q * 0.35);
	float worn = vnoise(vec2(q.x * 0.15, q.y * 1.2));
	stone *= 0.92 + 0.1 * worn;
	vec3 c = mix(vec3(0.25, 0.23, 0.21), stone, joint);
	ALBEDO = c * c * 1.15;
	ROUGHNESS = 0.9;
}
