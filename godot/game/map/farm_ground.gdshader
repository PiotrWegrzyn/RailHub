shader_type spatial;
render_mode specular_disabled, cull_disabled, depth_draw_never;

/// The ground of a farm of the previous game: soil a crop stands on in rows, or a pasture. It runs out raggedly into the meadow
/// round it, where poppies, cornflowers and daisies grow in the last of a crop.

#include "res://shaders/noise.gdshaderinc"

uniform vec3 crop : source_color = vec3(0.8, 0.65, 0.25);
uniform vec3 soil : source_color = vec3(0.36, 0.28, 0.2);
/// How far apart the rows are, nothing where it grows all over, how much of the ground they cover and which way they run.
uniform float apart = 2.0;
uniform float covers = 0.6;
/// How far behind the middle of its strip the ridge lies that a crop is earthed up on, by how far apart the rows are, or nothing where
/// it stands on level ground.
uniform float ridged = 0.0;
uniform vec2 along = vec2(1.0, 0.0);
/// Whether anything is sown there.
uniform float sown = 1.0;
/// The sides of the field: which way each faces and how far that way it lies from the middle of the cell.
uniform vec3 edges[16];
uniform int sides = 0;

/// How dark a crop on ridges and the shade among it look from so far that only the ground is drawn.
const float SHADED = 0.76;
const vec3 BLOOMS[4] = { vec3(0.60, 0.03, 0.02), vec3(0.09, 0.15, 0.55), vec3(0.60, 0.03, 0.02), vec3(0.85, 0.83, 0.74) };

varying vec3 world;
varying vec2 spot;
varying flat float tone;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = VERTEX.xz;
	tone = 0.92 + 0.16 * fract(hash21(floor(MODEL_MATRIX[3].xz)) * 7.0);
}

void fragment() {
	vec2 p = world.xz;
	float cover = 1.0;
	float slope = 1.0;
	if (apart > 0.0) {
		float row = dot(spot, vec2(-along.y, along.x)) / apart;
		float wide = fwidth(row);
		float in_row = abs(fract(row) - 0.5) * 2.0;
		float rough = 0.35 * (vnoise(p / 0.7) - 0.5);
		cover = mix(smoothstep(-0.18, 0.18, covers - in_row + rough), covers, smoothstep(0.35, 0.8, wide));
		if (ridged > 0.0) {
			float afar = smoothstep(0.3, 0.55, wide);
			cover = covers * afar;
			// from the top of a ridge down the side in the light, over the furrow and up the dark side of the next, under the leaves
			float down = fract(row - 0.5 + ridged + 0.06 * (vnoise(p / 0.35) - 0.5));
			float shade = 1.0 + 0.26 * sin(6.2832 * down) - 0.34 * smoothstep(0.30, 0.0, abs(fract(down + 0.5) - 0.5));
			slope = mix(shade, SHADED, afar);
		}
	}
	vec3 grown = crop * (ridged > 0.0 ? SHADED : 1.0) * tone * (0.78 + 0.44 * vnoise(p / 8.0)) * (0.85 + 0.3 * vnoise(p / 0.45));
	vec3 bare = soil * slope * (0.8 + 0.4 * vnoise(p / 1.1));
	float inside = 100.0;
	for (int k = 0; k < sides; k++) {
		inside = min(inside, edges[k].z - dot(spot, edges[k].xy));
	}
	float ragged = 2.2 * (vnoise(p / 2.3) - 0.5) + 1.2 * (vnoise(p / 0.6) - 0.5);
	ALPHA = smoothstep(-0.3, 1.9, inside + ragged);
	ALBEDO = mix(bare, grown, cover);
	vec2 bed = floor(p / 0.8);
	vec2 off = fract(p / 0.8) - 0.3 - 0.4 * vec2(hash21(bed), hash21(bed + 7.0));
	float flower = sown * step(length(off), 0.13) * step(0.72, hash21(bed + 3.0)) * step(-0.2, inside) * (1.0 - smoothstep(0.8, 2.6, inside));
	flower *= 1.0 - smoothstep(0.25, 0.6, fwidth(p.x));
	ALBEDO = mix(ALBEDO, BLOOMS[int(4.0 * hash21(bed + 11.0)) % 4], flower);
	ALPHA = max(ALPHA, flower);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
