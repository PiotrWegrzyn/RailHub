/// How a crop differs over its field, the same on its strips from near by (crop.gdshader) as on the ground from afar (farm_ground.gdshader).

#include "res://shaders/noise.gdshaderinc"

/// How much lighter or darker it stands here than elsewhere, from less to more than nothing: drifts that lie across the view, as wind leaves
/// them, broad ones and small.
float drift(vec2 place) {
	vec2 lying = vec2(place.x + place.y, (place.x - place.y) / 4.0);
	return 0.40 * vnoise(place / 11.0) + 0.35 * vnoise(lying / 5.0 + 5.0) + 0.25 * vnoise(place / 3.1 + 9.0) - 0.5;
}

/// How much lighter or darker one bunch of stalks is than the next, from less to more than nothing. A bunch smaller than a pixel is not told
/// apart any more, which would flicker as the map moves; bigger ones take its place, so that a field never runs together into one colour.
float fleck(vec2 place, float pixel) {
	float found = 0.0;
	float bunch = 0.34;
	for (int k = 0; k < 4; k++) {
		float seen = 1.0 - smoothstep(0.9, 1.7, pixel / bunch);
		float coarse = k == 0 ? 1.0 : smoothstep(0.25, 0.9, 2.0 * pixel / bunch);
		found += seen * coarse * (vnoise(place / bunch + 13.0 * float(k)) - 0.5);
		bunch *= 2.0;
	}
	return found;
}

/// How much of what stands here is the one of two sorts that grow among each other, in bunches and in drifts a few metres wide.
float first_sort(vec2 place) {
	return smoothstep(0.22, 0.52, 0.40 * vnoise(place / 5.0 + 31.0) + 0.25 * vnoise(place / 1.7 + 7.0) + 0.35 * vnoise(place / 0.6 + 3.0));
}
