shader_type spatial;
render_mode specular_disabled, cull_disabled;

/// The inside of a field of wheat at the height of its ears (wheat.gd). Its picture repeats every few metres and has a deep furrow
/// between the strips a man sows at a time (blender/wheat_field.py), which from afar would make a field look folded. So what lies
/// between the furrows is laid twice, out of step, the one over the seams of the other, and only a breath of a furrow is left.

#include "res://shaders/field.gdshaderinc"
#include "res://game/map/wheat.gdshaderinc"

/// How many metres the picture repeats after, how wide a strip in it is and how much of that is laid.
const float TILE = 17.0;
const float LAND = 4.25;
const float LAID = 3.2;

varying vec3 world;
varying vec2 spot;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = UV * TILE;
	field_luck = luck_of_field(MODEL_MATRIX[3].xz);
}

/// The picture between two furrows, strip beside strip, each begun somewhere else. `seam`: how far a spot is from where two meet.
vec3 laid(vec2 p, float seed, vec2 dx, vec2 dy, out float seam) {
	float row = floor(p.y / LAID);
	float on = p.y / LAID - row;
	seam = min(on, 1.0 - on);
	float along = hash21(vec2(row + 0.5, seed));
	float which = floor(4.0 * hash21(vec2(row + 7.5, seed)));
	vec2 from = vec2(p.x / TILE + along, (which + 0.13 + on * LAID / LAND) * LAND / TILE);
	return textureGrad(picture, from, dx, dy).rgb;
}

void fragment() {
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	vec2 p = spot + vec2(0.0, 0.7 * (vnoise(spot / 5.0) - 0.5));
	float one;
	float other;
	vec3 a = laid(p, 1.0, dx, dy, one);
	vec3 b = laid(p + vec2(0.0, 0.5 * LAID), 2.0, dx, dy, other);
	vec3 seen = mix(b, a, smoothstep(0.38, 0.62, one / (one + other) + 0.3 * (vnoise(spot * 1.6) - 0.5)));
	float wide = fwidth(spot.y);
	float furrow = abs(fract(p.y / LAND + 0.5) - 0.5) * LAND;
	seen *= 1.0 - 0.24 * (1.0 - smoothstep(0.05, 0.42 + wide, furrow)) * vnoise(spot / 2.7 + 9.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = seen * light * grown_here(world.xz);
	ROUGHNESS = 1.0;
}
