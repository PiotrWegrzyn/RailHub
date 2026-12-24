shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

/// The ground seen from straight above, for the tufts that stand on it: how much of it is open meadow and how high it lies.

#include "res://game/map/meadow.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float open = open_meadow(COLOR, world.y, clouds(p / 47.0) - 0.47, bumps(p / 6.0) - 0.5);
	ALBEDO = vec3(open * (1.0 - UV.x), world.y / 32.0, 0.0);
}
