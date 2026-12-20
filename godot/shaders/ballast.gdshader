shader_type spatial;
render_mode diffuse_lambert_wrap;

#include "res://shaders/noise.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float stones = hash21(floor(p * 22.0));
	float big = vnoise(p * 6.0);
	vec3 c = mix(vec3(0.38, 0.35, 0.31), vec3(0.56, 0.52, 0.46), stones);
	c *= 0.82 + 0.25 * big;
	float edge = smoothstep(0.75, 1.0, abs(UV.y));
	c = mix(c, vec3(0.34, 0.38, 0.22), edge * 0.6);
	ALBEDO = c * c * 1.2;
	ROUGHNESS = 1.0;
}
