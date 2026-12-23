shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled;

/// A wash over the cells of the map, one instance to a cell in their order: cells coloured alike run
/// together, and towards where they end the wash glows and a thin line runs along the border.
/// UV: x how far out from the cell's middle, y which corner the vertex is, -1 for the middle; UV2.x: the
/// corner its triangle begins at.

uniform sampler2D tints : filter_nearest, source_color;
/// The cells meeting at each corner of each cell, three to a corner, one under the other; -1 for none.
uniform sampler2D mates : filter_nearest;
uniform int cols;
uniform int sides;
uniform float density = 1.0;

varying flat vec4 own;
varying flat float borders;
varying float glow;
varying float out_from;

vec4 tint_of(int cell) {
	return cell < 0 ? vec4(0.0) : texelFetch(tints, ivec2(cell % cols, cell / cols), 0);
}

int mate(int cell, int corner, int k) {
	return int(round(texelFetch(mates, ivec2(cell % cols, (cell / cols) * sides * 3 + corner * 3 + k), 0).r));
}

void vertex() {
	own = tint_of(INSTANCE_ID);
	out_from = UV.x;
	glow = 0.0;
	borders = 1.0;
	if (own.a == 0.0) {
		VERTEX = vec3(0.0);
	} else {
		int first = int(round(UV2.x));
		int corner = int(round(UV.y));
		if (corner >= 0) {
			for (int k = 0; k < 3; k++) {
				int beside = mate(INSTANCE_ID, corner, k);
				glow = max(glow, beside < 0 || tint_of(beside) == own ? 0.0 : 1.0);
			}
		}
		for (int k = 0; k < 3; k++) {
			int across = mate(INSTANCE_ID, first, k);
			for (int n = 0; n < 3; n++) {
				if (across >= 0 && across == mate(INSTANCE_ID, (first + 1) % sides, n)) {
					borders = tint_of(across) == own ? 0.0 : 1.0;
				}
			}
		}
	}
}

void fragment() {
	float from_edge = (1.0 - out_from) / max(fwidth(out_from), 1e-5) / density;
	float line = borders * (1.0 - smoothstep(0.7, 1.7, from_edge));
	ALBEDO = own.rgb;
	ALPHA = clamp(own.a * (0.6 + 0.7 * glow * out_from * out_from) + line * 0.55, 0.0, 1.0);
}
