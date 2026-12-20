shader_type spatial;
render_mode diffuse_lambert_wrap, specular_disabled;

#include "res://shaders/noise.gdshaderinc"

varying vec3 world;
uniform bool grid_on = false;
uniform vec2 grid_centre = vec2(0.0);
uniform float small_size = 5.0;
uniform float big_size = 20.0;
uniform vec2 half_extent = vec2(0.0);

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
	if (grid_on) {
		float u = world.x - grid_centre.x;
		float w = world.z - grid_centre.y;
		vec2 q = vec2((u - w) * 0.70710678, (u + w) * 0.70710678) + half_extent;
		vec2 small_d = abs(fract(q / small_size + 0.5) - 0.5) * small_size;
		vec2 big_d = abs(fract(q / big_size + 0.5) - 0.5) * big_size;
		vec2 fw = fwidth(q);
		vec2 small_l = 1.0 - smoothstep(fw * 0.5, fw * 1.5 + 0.04, small_d);
		vec2 big_l = 1.0 - smoothstep(fw * 0.5, fw * 1.5 + 0.12, big_d);
		c *= 1.0 - 0.07 * max(small_l.x, small_l.y) - 0.13 * max(big_l.x, big_l.y);
	}
	ALBEDO = c * c * 1.15;
	ROUGHNESS = 1.0;
}
