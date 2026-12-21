shader_type spatial;
render_mode diffuse_lambert_wrap, cull_disabled;

#include "res://shaders/noise.gdshaderinc"

void fragment() {
	vec2 q = UV;
	float row = floor(q.x / 0.9);
	float across = (q.y + hash21(vec2(row, 5.0)) * 0.4) / 0.6;
	vec2 cell = vec2(row, floor(across));
	vec2 f = vec2(fract(q.x / 0.9), fract(across));
	float joint = smoothstep(0.0, 0.03, f.x) * smoothstep(1.0, 0.97, f.x) * smoothstep(0.0, 0.04, f.y) * smoothstep(1.0, 0.96, f.y);
	float tone = hash21(cell);
	vec3 flag = mix(vec3(0.58, 0.56, 0.52), vec3(0.70, 0.67, 0.62), tone);
	flag *= 0.9 + 0.12 * vnoise(q * 0.8);
	vec3 c = mix(vec3(0.36, 0.34, 0.31), flag, joint);
	ALBEDO = c * c * 1.15;
	ROUGHNESS = 0.95;
}
