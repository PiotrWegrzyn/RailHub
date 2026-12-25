shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

/// The ground seen from straight above, for the tufts that stand on it: how much of it is open meadow, how high it lies
/// and how dry the grass is along the water.

#include "res://game/map/meadow.gdshaderinc"

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float wide = clouds(p / 47.0) - 0.47;
	float fine = bumps(p / 6.0) - 0.5;
	float open = open_meadow(p, COLOR, world.y, wide, fine);
	ALBEDO = vec3(open * (1.0 - UV.x), world.y / HIGHEST, dried(p, -how_wet(p, COLOR.a, wide, fine)));
}
