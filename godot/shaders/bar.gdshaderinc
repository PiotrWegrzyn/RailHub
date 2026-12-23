/// Bars drawn flat with edges worked out to a part of a pixel, for what is too thin or too far to be drawn solid
/// without breaking into dots.

/// How many metres on a level plane one pixel is, in the direction `way`.
float pixel_along(vec2 way, vec3 eye, float metres) {
	vec2 away = normalize(eye.xz + vec2(1e-5, 0.0));
	float deep = dot(way, away) / max(eye.y, 0.15);
	float wide = dot(way, vec2(-away.y, away.x));
	return metres * sqrt(deep * deep + wide * wide);
}

/// How much of a pixel `px` metres wide at `at` lies between `from` and `to`.
float cover(float at, float from, float to, float px) {
	return clamp((min(at + px * 0.5, to) - max(at - px * 0.5, from)) / px, 0.0, 1.0);
}
