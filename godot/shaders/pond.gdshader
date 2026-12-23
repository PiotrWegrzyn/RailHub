shader_type spatial;
render_mode depth_draw_never, cull_disabled, shadows_disabled;

// Still water: olive over the mud at its bank, further in light with the sky and dark with what stands on the far side. A breath of
// wind ruffles it here and there; between, it is smooth.

#include "res://shaders/noise.gdshaderinc"

varying vec2 spot;
varying vec2 seen;

void vertex() {
	spot = UV2;
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	seen = vec2(dot(at, (INV_VIEW_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz), dot(at, (INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz));
}

void fragment() {
	// How far in from the bank a spot lies, and how far towards the side away from the viewer.
	float deep = COLOR.r + (vnoise(spot * 0.9) - 0.5) * 0.1 + (vnoise(spot * 3.1) - 0.5) * 0.03;
	float away = COLOR.g + (vnoise(spot * 0.35 + 7.0) - 0.5) * 0.24;
	// Ripples run across the wind, which is seen side on; those finer than a pixel are left out.
	float fine = clamp(0.05 / max(fwidth(seen.y), 0.001), 0.0, 1.0);
	float ruffled = smoothstep(0.42, 0.72, vnoise(spot * 0.17 + 3.0) * 0.7 + vnoise(spot * 0.5 + 11.0) * 0.3);
	float wave = vnoise(seen * vec2(1.7, 9.0)) + 0.6 * vnoise(seen * vec2(3.7, 21.0) + 5.0) - 0.8;
	float slow = vnoise(seen * vec2(0.45, 1.9) + 2.0) - 0.5;
	vec3 mud = mix(vec3(0.12, 0.10, 0.055), vec3(0.05, 0.075, 0.055), smoothstep(0.1, 0.34, deep));
	vec3 mirrored = mix(vec3(0.225, 0.325, 0.37), vec3(0.04, 0.075, 0.065), smoothstep(0.32, 1.05, away + 0.16 * slow + 0.12 * wave * fine * ruffled));
	vec3 water = mix(mud, mirrored, 0.88 * smoothstep(0.1, 0.42, deep));
	water *= 1.0 + 0.16 * ruffled + 0.2 * wave * fine * ruffled;
	water += vec3(0.11, 0.125, 0.13) * smoothstep(0.5, 0.75, wave) * fine * ruffled * smoothstep(0.2, 0.5, deep);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = water;
	ROUGHNESS = 0.3;
	SPECULAR = 0.35;
	ALPHA = smoothstep(0.02, 0.07, deep);
}
