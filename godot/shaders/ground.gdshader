shader_type spatial;
render_mode diffuse_lambert_wrap, specular_disabled;

#include "res://shaders/noise.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float patches = fbm(p * 0.018);
	float lush = smoothstep(0.42, 0.62, fbm(p * 0.045 + 3.0));
	float tufts = vnoise(p * 1.7);
	float grain = hash21(floor(p * 9.0));
	vec3 short_grass = vec3(0.36, 0.45, 0.20);
	vec3 long_grass = vec3(0.30, 0.40, 0.15);
	vec3 dry = vec3(0.52, 0.52, 0.28);
	vec3 c = mix(short_grass, long_grass, lush);
	c = mix(c, dry, smoothstep(0.55, 0.75, patches) * 0.55);
	c *= 0.86 + 0.22 * tufts;
	c *= 0.93 + 0.12 * grain;
	float flowers = step(0.992, hash21(floor(p * 4.0))) * smoothstep(0.5, 0.7, fbm(p * 0.03 + 11.0));
	float kind = hash21(floor(p * 4.0) + 7.31);
	vec3 bloom = kind < 0.45 ? vec3(0.93, 0.92, 0.85) : (kind < 0.8 ? vec3(0.92, 0.80, 0.25) : vec3(0.62, 0.45, 0.75));
	c = mix(c, bloom, flowers * 0.0);
	ALBEDO = c * c * 1.15;
	ROUGHNESS = 1.0;
}
