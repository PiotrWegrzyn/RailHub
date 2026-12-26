/// Noise that repeats without a seam over a square, for the pictures of the ground that are drawn ahead.

#include "res://shaders/noise.gdshaderinc"

/// Smooth bumps from 0 to 1, so many across the square and down it; `on` is how far over it a place lies, from 0 to 1.
float repeated(vec2 on, vec2 many, float seed) {
	vec2 at = on * many;
	vec2 i = floor(at);
	vec2 f = fract(at);
	vec2 u = f * f * (3.0 - 2.0 * f);
	vec2 own = vec2(seed * 3.71 + 50.0, seed * 1.13 + 50.0);
	vec2 near = mod(i, many) + own;
	vec2 past = mod(i + 1.0, many) + own;
	return mix(mix(hash21(near), hash21(vec2(past.x, near.y)), u.x), mix(hash21(vec2(near.x, past.y)), hash21(past), u.x), u.y);
}
