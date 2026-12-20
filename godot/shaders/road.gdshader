shader_type spatial;
render_mode diffuse_lambert_wrap, cull_disabled;

#include "res://shaders/noise.gdshaderinc"

void fragment() {
	vec2 q = UV;
	float course = floor(q.x / 0.14);
	float across = (q.y + hash21(vec2(course, 3.0)) * 0.2) / 0.11;
	vec2 cell = vec2(course, floor(across));
	vec2 f = vec2(fract(q.x / 0.14), fract(across));
	float joint = smoothstep(0.0, 0.12, f.x) * smoothstep(1.0, 0.88, f.x) * smoothstep(0.0, 0.1, f.y) * smoothstep(1.0, 0.9, f.y);
	float tone = hash21(cell);
	vec3 stone = mix(vec3(0.60, 0.58, 0.54), vec3(0.74, 0.71, 0.66), tone);
	stone *= 0.9 + 0.15 * vnoise(q * 0.4);
	vec3 c = mix(vec3(0.40, 0.38, 0.34), stone, joint);
	ALBEDO = c * c * 1.2;
	ROUGHNESS = 0.95;
}
