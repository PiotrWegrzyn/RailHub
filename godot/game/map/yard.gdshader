shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, specular_disabled, cull_disabled;

/// The ground of a farm whose animals have the run of it (yards.gd). The meadow goes on through it, but where they tread, feed
/// and drink its grass is worn thin and then bare, as along the lanes of a village (worn.gdshader), and to mud round the water.

#include "res://game/map/meadow.gdshaderinc"
#include "res://game/map/water.gdshaderinc"
#include "res://game/map/outline.gdshaderinc"

uniform sampler2DArray paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
/// Towards the sun.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
/// How light the bare ground is and how much of it is dust and sand scratched up rather than earth.
uniform float bright = 1.3;
uniform float dusty = 0.0;
/// What is seen of ground that is only worn thin.
uniform vec3 thinned = vec3(0.235, 0.232, 0.075);
/// Where they tread, each from one spot to another from the middle of the cell, how far to either side it is worn, over how
/// many more metres that runs out, how bare it is at most and how muddy, or below nothing how deep in sawdust.
uniform int many = 0;
uniform vec4 runs[40];
uniform vec4 worn[40];
/// Pools: the middle of each and how far it reaches along itself and across; which way it lies.
uniform int waters = 0;
uniform vec4 pools[3];
uniform float lies[3];
/// Grass eaten short (godot/blender/build_rows.py), how many metres of it the picture shows, or nothing where the meadow goes on through
/// the farm, and its colour here. It thins out round the fence, the outline.
uniform sampler2D pasture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float eaten_up = 0.0;
uniform vec3 sward = vec3(1.0);
/// How much mud is stirred up in them.
uniform float stirred = 0.0;

const float EARTH = 6.0;
const float GRIT = 4.0;
const float REPEAT = 8.4;
const vec3 SAWDUST = vec3(0.47, 0.32, 0.135);
/// How far round a pool it is all mud.
const float SHORE = 1.7;

varying vec3 world;
varying vec2 spot;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = VERTEX.xz;
}

void fragment() {
	vec2 p = world.xz;
	float pixel = max(length(fwidth(spot)), 0.02);
	vec2 q = spot + 3.4 * (vec2(bumps(p / 4.6), bumps(p / 4.6 + 23.0)) - 0.5) + 1.1 * (vec2(bumps(p / 1.3 + 7.0), bumps(p / 1.3 + 41.0)) - 0.5);
	float left = 1.0;
	float mud = 0.0;
	float chips = 0.0;
	for (int k = 0; k < many; k++) {
		vec2 along = runs[k].zw - runs[k].xy;
		vec2 to = q - runs[k].xy;
		float off = length(to - along * clamp(dot(to, along) / max(dot(along, along), 0.0001), 0.0, 1.0)) - worn[k].x;
		float here = worn[k].z * (1.0 - smoothstep(0.0, worn[k].y, off));
		left *= 1.0 - here;
		mud = max(mud, worn[k].w * here);
		chips = max(chips, -worn[k].w * here);
	}
	float wet = -100.0;
	for (int k = 0; k < waters; k++) {
		float c = cos(lies[k]);
		float s = sin(lies[k]);
		vec2 to = mix(q, spot, 0.45) - pools[k].xy;
		to = vec2(to.x * c + to.y * s, to.y * c - to.x * s);
		wet = max(wet, (1.0 - length(to / pools[k].zw)) * min(pools[k].z, pools[k].w));
	}
	float shore = 1.0 - smoothstep(0.4 * SHORE, 1.8 * SHORE, -wet);
	left *= 1.0 - shore;
	mud = max(mud, shore);
	float bare = 1.0 - left;
	float grazed = eaten_up > 0.0 ? smoothstep(-0.9, 1.3, inside_of(spot) + 2.4 * (bumps(p / 2.6 + 3.0) - 0.5) + 1.2 * (bumps(p / 0.7 + 9.0) - 0.5)) : 0.0;
	if (bare < 0.01 && grazed < 0.01) {
		discard;
	}
	float begins = smoothstep(0.01, 0.16, bare);
	float blade = (bumps(spot * vec2(9.0, 13.0)) - 0.5) * 0.34 * (1.0 - smoothstep(0.04, 0.14, pixel));
	float cover = begins * smoothstep(0.44 - 0.5 * min(pixel, 0.3), 0.60 + 0.5 * min(pixel, 0.3), bare + 0.42 * (bumps(p / 2.3 + 3.0) - 0.5) + 0.26 * (bumps(p / 0.6 + 5.0) - 0.5) + blade);
	float thin = 0.62 * begins * smoothstep(0.06, 0.5, bare + 0.24 * (bumps(p / 1.7 + 11.0) - 0.5));
	float loose = clamp(dusty * (0.35 + 0.9 * bare * bumps(p / 3.7 + 17.0)), 0.0, 1.0) * (1.0 - mud);
	vec3 ground = mix(texture(paving, vec3(p / REPEAT, EARTH)).rgb, 0.92 * texture(paving, vec3(p / REPEAT, GRIT)).rgb, loose);
	ground *= bright * (0.80 + 0.36 * bumps(p / 3.1 + 11.0)) * mix(0.84, 1.0, smoothstep(0.5, 0.9, bare));
	ground = mix(ground, ground * vec3(0.46, 0.43, 0.42), clamp(mud * (0.7 + 0.6 * bumps(p / 1.9 + 31.0)), 0.0, 1.0));
	ground = mix(ground, SAWDUST * (0.72 + 0.56 * bumps(p * 1.9 + 3.0)), smoothstep(0.15, 0.75, chips + 0.5 * (bumps(p / 0.9 + 19.0) - 0.5)));
	vec3 seen = ground * cover + thinned * thin * (1.0 - cover);
	float all = cover + thin * (1.0 - cover);
	float under = waters > 0 ? smoothstep(-0.5 * pixel - 0.02, 0.5 * pixel + 0.02, wet) : 0.0;
	if (under > 0.0) {
		vec3 crested;
		vec3 water = water_at(p, wet, 3.0, 0.0, 0.5, normalize(sun.xz), 0.36 * pixel, crested) * crested;
		// a pond of a farm is dark and green, the cattle stir it up
		water = mix(vec3(0.098, 0.088, 0.046), mix(mix(vec3(0.040, 0.066, 0.040), vec3(0.125, 0.088, 0.055), stirred), water, 0.30 - 0.29 * stirred), smoothstep(-0.1, 1.5, wet)) * 1.2;
		seen = mix(seen, water, under);
		all = mix(all, 1.0, under);
	}
	if (grazed > 0.0) {
		// the picture twice, the second begun elsewhere, so that it is never seen to repeat; its blades stand up as the viewer sees them,
		// so it cannot be turned
		vec3 grass = mix(texture(pasture, p / eaten_up, -0.4).rgb, texture(pasture, p / (1.13 * eaten_up) + vec2(0.37, 0.61), -0.4).rgb, smoothstep(0.42, 0.58, bumps(p / 5.3 + 2.0)));
		// lusher in the hollows and where dung lay, dry and yellow on the humps
		float broad = bumps(p / 13.0 + 5.0) - 0.5 + 0.5 * (bumps(p / 5.1 + 8.0) - 0.5);
		grass *= sward * (1.0 + 0.46 * broad) * mix(vec3(1.0), vec3(1.10, 1.0, 0.86), smoothstep(0.05, 0.42, broad));
		grass = mix(grass, grass * vec3(0.66, 0.84, 0.66), smoothstep(0.62, 0.80, bumps(p / 1.7 + 21.0)));
		seen += grass * grazed * (1.0 - all);
		all += grazed * (1.0 - all);
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = seen / max(all, 0.004);
	ALPHA = all;
	PREMUL_ALPHA_FACTOR = all;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
