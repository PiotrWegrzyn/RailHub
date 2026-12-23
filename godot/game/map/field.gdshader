shader_type spatial;
render_mode specular_disabled, cull_disabled;

/// A field: a crop standing in rows on its soil, or a pasture. Which way the rows run goes by where the
/// field lies. UV: x is how far into the field from its edge, in metres.

#include "res://shaders/noise.gdshaderinc"

uniform vec3 crop : source_color = vec3(0.8, 0.65, 0.25);
uniform vec3 soil : source_color = vec3(0.36, 0.28, 0.2);
/// How far apart the rows are, nothing where it grows all over.
uniform float apart = 2.0;
uniform float covers = 0.6;

varying vec3 world;
varying flat vec2 along;
varying flat float tone;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float own = hash21(floor(MODEL_MATRIX[3].xz));
	float turn = floor(own * 3.0) * 1.0471976;
	along = vec2(cos(turn), sin(turn));
	tone = 0.92 + 0.16 * fract(own * 7.0);
}

void fragment() {
	vec2 p = world.xz;
	float cover = 1.0;
	if (apart > 0.0) {
		float row = dot(p, along) / apart;
		float wide = fwidth(row);
		float in_row = abs(fract(row) - 0.5) * 2.0;
		float rough = 0.35 * (vnoise(p / 0.7) - 0.5);
		cover = mix(smoothstep(-0.18, 0.18, covers - in_row + rough), covers, smoothstep(0.35, 0.8, wide));
	}
	vec3 grown = crop * tone * (0.78 + 0.44 * vnoise(p / 8.0)) * (0.85 + 0.3 * vnoise(p / 0.45));
	vec3 bare = soil * (0.8 + 0.4 * vnoise(p / 1.1));
	ALBEDO = mix(bare, grown, cover);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
