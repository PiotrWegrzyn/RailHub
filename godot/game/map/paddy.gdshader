shader_type spatial;
render_mode depth_draw_never, specular_disabled, cull_disabled;

/// What rice stands in (crop_yards.gd): shallow water, brown from its mud, with the clouds in it and no wind on it, or mud once that is let
/// off. Where the plants are too small to be drawn it takes their colour.

#include "res://shaders/noise.gdshaderinc"

uniform bool wet = true;
uniform vec3 crop : source_color = vec3(0.4, 0.6, 0.2);
/// How much of it the crop covers.
uniform float covers = 0.0;
/// How many metres a pixel spans when plants begin to go and when they are gone (MapLayers).
uniform vec2 gone = vec2(0.53, 0.66);

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	vec3 seen = vec3(0.155, 0.107, 0.045) * (0.8 + 0.4 * vnoise(p / 1.1));
	if (wet) {
		vec3 mud = mix(vec3(0.150, 0.118, 0.045), vec3(0.098, 0.128, 0.042), vnoise(p / 6.0 + 3.0)) * (0.75 + 0.5 * vnoise(p / 1.3));
		// the sky lies in it in long shapes, blue, and white where a cloud does; between them one sees down to the mud
		vec2 q = vec2(p.x - p.y, 2.6 * (p.x + p.y));
		float cloud = 0.62 * vnoise(q / 13.0) + 0.26 * vnoise(q / 5.0 + 9.0) + 0.12 * vnoise(q / 2.0 + 5.0);
		seen = mix(mud, mix(vec3(0.075, 0.175, 0.220), vec3(0.380, 0.480, 0.510), smoothstep(0.46, 0.86, cloud)), 0.10 + 0.60 * smoothstep(0.34, 0.66, cloud));
	}
	float afar = covers * smoothstep(gone.x, gone.y, length(dFdx(p)));
	ALBEDO = mix(seen, crop * (0.86 + 0.28 * vnoise(p / 5.0)), afar);
	ALPHA = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
