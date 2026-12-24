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

/// How much of a place is open meadow, by the lands round it as the ground has them, how high it lies, and how the
/// noise of the ground makes their edges wander there.
float open_meadow(vec4 lands, float up, float wide, float fine) {
	float dry = smoothstep(0.35, 0.65, lands.g + 0.55 * wide + 0.12 * fine);
	float rocky = smoothstep(0.40, 0.60, lands.b + 0.35 * wide + 0.10 * fine);
	float bare = smoothstep(0.0, 2.0, up) * smoothstep(3.0, 11.0, up + 6.0 * wide);
	float shore = smoothstep(-0.16, -0.07, lands.a + 0.14 * wide + 0.04 * fine - 0.585);
	return (1.0 - dry) * (1.0 - woodiness(lands.r, wide, fine)) * (1.0 - rocky) * (1.0 - bare) * (1.0 - shore);
}
