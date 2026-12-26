/// What grows on the open meadow: tufts, tall grass in seed and drifts of flowers, as the ground draws them from afar and
/// as cards of their own stand up close (meadow.gd), after the look trial's (shaders/meadow.gdshaderinc).

#include "res://game/map/turf.gdshaderinc"

/// How thick tufts, tall grass and flowers stand.
uniform sampler2D meadow_grows : filter_linear_mipmap, repeat_enable;

const vec3 STRAW = vec3(0.53, 0.56, 0.11);
/// Tufts are of a deeper green than the mat they stand in.
const vec3 DEEP = vec3(0.80, 0.90, 0.86);
/// How much of the sun and of the sky flowers show, thin petals glowing in the one and hardly blue from the other.
const vec2 BLOOMING = vec2(1.95, 0.85);
/// The dry grass along the water.
const vec3 BANK = vec3(0.2950, 0.3480, 0.0770);
/// How many metres from the middle of a cell of land to that of one of water beside it, nearly.
const float ACROSS = 62.0;
/// How high land that grass grows on lies at most, in the picture of it from above; what stands on it is marked as higher.
const float HIGHEST = 64.0;
const float STANDS = 0.5;

/// How far from its edge a place lies in the water, in metres, less than nothing on land.
float how_wet(vec2 p, float share, float wide, float fine) {
	return (share + 0.14 * wide + 0.04 * fine - 0.585) * ACROSS + 0.5 * (bumps(p / 1.7 + 9.0) - 0.5) + 0.22 * (bumps(p / 0.55 + 3.0) - 0.5);
}

/// How wide the sand is there, hardly any where the grass closes over it.
float beach(vec2 p) {
	return mix(0.2, 2.7, smoothstep(0.42, 0.58, clouds(p / 31.0 + 5.0)));
}

/// How dry the grass is, so far from the water.
float dried(vec2 p, float out_) {
	return 1.0 - smoothstep(4.2, 6.4, out_ + 1.6 * (bumps(p / 2.3 + 13.0) - 0.5));
}

/// How much of a place is open meadow, by the lands round it as the ground has them, how high it lies, and how the
/// noise of the ground makes their edges wander there.
float open_meadow(vec2 p, vec4 lands, float up, float wide, float fine) {
	float dry = smoothstep(0.35, 0.65, lands.g + 0.55 * wide + 0.12 * fine);
	float rocky = smoothstep(0.40, 0.60, lands.b + 0.35 * wide + 0.10 * fine);
	// on the tops of hills it is short and thin
	float bare = 0.75 * smoothstep(9.0, 16.0, up + 6.0 * wide);
	float shore = lands.a > 0.3 ? smoothstep(-0.9, -0.3, how_wet(p, lands.a, wide, fine) + beach(p)) : 0.0;
	return (1.0 - dry) * (1.0 - woodiness(lands.r, wide, fine)) * (1.0 - rocky) * (1.0 - bare) * (1.0 - shore);
}
