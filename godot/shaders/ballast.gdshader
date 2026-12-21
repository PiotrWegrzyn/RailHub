shader_type spatial;
render_mode diffuse_lambert_wrap;

#include "res://shaders/noise.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	vec2 cell = floor(p * 26.0);
	float stones = hash21(cell);
	vec2 f = fract(p * 26.0) - 0.5;
	float round_stone = 1.0 - smoothstep(0.25, 0.5, length(f));
	float big = vnoise(p * 5.0);
	float warm = hash21(cell + 17.0);
	vec3 grey = mix(vec3(0.36, 0.34, 0.31), vec3(0.55, 0.52, 0.47), stones);
	vec3 brown = mix(vec3(0.38, 0.32, 0.26), vec3(0.50, 0.44, 0.36), stones);
	vec3 c = mix(grey, brown, step(0.6, warm));
	c *= 0.78 + 0.22 * round_stone;
	c *= 0.85 + 0.22 * big;
	float middle = 1.0 - smoothstep(0.0, 0.35, abs(UV.y));
	c *= 1.0 - 0.18 * middle * vnoise(p * 1.3);
	float edge = smoothstep(0.7, 1.0, abs(UV.y));
	vec3 grass = vec3(0.33, 0.40, 0.20) * (0.85 + 0.3 * vnoise(p * 3.0));
	c = mix(c, grass, edge * (0.55 + 0.45 * vnoise(p * 2.0)));
	ALBEDO = c * c * 1.05;
	ROUGHNESS = 1.0;
}
