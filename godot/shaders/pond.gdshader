shader_type spatial;
render_mode depth_draw_never, cull_disabled, shadows_disabled;

// Still water: olive over the mud at its bank, further in dark with the trees behind it and light with the sky, and a slight ripple.

#include "res://shaders/noise.gdshaderinc"

varying vec2 spot;

void vertex() {
	spot = UV2;
}

float ripple(vec2 p) {
	return vnoise(p * vec2(1.6, 3.4)) + 0.5 * vnoise(p * vec2(3.9, 7.3) + 9.0);
}

void fragment() {
	// How far in from the bank a spot lies, and how far towards the side away from the viewer.
	float deep = COLOR.r + (vnoise(spot * 0.9) - 0.5) * 0.2;
	float away = COLOR.g + (vnoise(spot * 0.35 + 7.0) - 0.5) * 0.2 + (ripple(spot * 2.6) - 0.75) * 0.07;
	vec3 water = mix(vec3(0.15, 0.145, 0.075), vec3(0.055, 0.085, 0.07), smoothstep(0.08, 0.5, deep));
	vec3 mirrored = mix(vec3(0.21, 0.30, 0.33), vec3(0.045, 0.075, 0.045), smoothstep(0.3, 1.0, away));
	water = mix(water, mirrored, 0.8 * smoothstep(0.12, 0.6, deep));
	vec2 e = vec2(0.08, 0.0);
	vec2 slope = vec2(ripple(spot + e.xy) - ripple(spot - e.xy), ripple(spot + e.yx) - ripple(spot - e.yx)) / 0.16;
	water *= 1.0 + 0.035 * clamp(slope.x + slope.y, -1.0, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(-slope.x * 0.03, 1.0, -slope.y * 0.03)), 0.0)).xyz);
	ALBEDO = water;
	ROUGHNESS = 0.3;
	SPECULAR = 0.35;
	ALPHA = smoothstep(0.0, 0.14, deep);
}
