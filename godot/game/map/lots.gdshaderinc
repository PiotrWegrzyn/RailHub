/// Whose the land at a place is. It is sold by the lot, in big hexagons standing on a corner (lots.gd), whose sides run
/// straight across the cells.

/// Where the middle of the lot numbered 0, 0 lies and how far the corners of a lot are from its middle, in metres; 0 for land
/// that is not sold so.
uniform vec3 lots = vec3(0.0);
/// A dot for every lot, black for the player's, grey for one shown around it and white for the rest, where nothing
/// shows; and which lot the first dot is.
uniform sampler2D lots_whose : filter_nearest, repeat_disable;
uniform ivec2 lots_first = ivec2(0);
/// Whether the lots are squares, numbered by columns and rows, as on a map of squares.
uniform bool lots_square = false;

const int OWNED = 0;
const int UNOWNED = 1;
const int BEYOND = 2;

/// `locked`: whether the cell there is not the player's, for where there are no lots.
int whose(vec2 at, bool locked) {
	if (lots.z == 0.0) {
		return locked ? UNOWNED : OWNED;
	}
	vec2 p = (at - lots.xy) / lots.z;
	vec3 steps = vec3(p.x * sqrt(3.0) / 3.0 - p.y / 3.0, p.y * 2.0 / 3.0, 0.0);
	steps.z = -steps.x - steps.y;
	vec3 whole = round(steps);
	vec3 off = abs(whole - steps);
	if (off.x > off.y && off.x > off.z) {
		whole.x = -whole.y - whole.z;
	} else if (off.y > off.z) {
		whole.y = -whole.x - whole.z;
	}
	if (lots_square) {
		whole.xy = round(p / sqrt(2.0));
	}
	ivec2 dot_ = ivec2(whole.xy) - lots_first;
	ivec2 room = textureSize(lots_whose, 0);
	if (any(lessThan(dot_, ivec2(0))) || any(greaterThanEqual(dot_, room))) {
		return BEYOND;
	}
	return int(round(2.0 * texelFetch(lots_whose, dot_, 0).r));
}
