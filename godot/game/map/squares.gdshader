shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, cull_disabled;

/// On a map of squares: the roads of towns, which run along the sides of their cells, half in each, and the lines
/// of the squares themselves. A cell is seven small squares across: half of one along each side for the road, and
/// between them six by six, which are three rows of three places of two by two.

/// A dot for every cell: in red what the road round it is surfaced with, by fifths (squares.gd), in green whether
/// it is land, in blue whether it is the player's.
uniform sampler2D cells : filter_nearest, repeat_disable;
/// How many metres a cell is across, and how many cells the map is.
uniform float metres = 73.0;
uniform ivec2 size = ivec2(1);
/// How strongly the lines round every cell show, and those of its small squares outside towns: none while nothing is
/// being built, so that the open land lies whole.
uniform float big_lines = 0.0;
uniform float small_lines = 0.0;

const float SMALL = 7.0;
const int TRACK = 1;
const int SETTS = 2;
const int STREET = 3;
const int ASPHALT = 4;
/// From the middle of a road, in metres: how far a lane of earth goes, how far setts and a carriageway, and where
/// the kerb ends.
const float LANE = 1.95;
const float PAVED = 3.1;
const float KERB = 3.4;

const vec3 EARTH = vec3(0.235, 0.19, 0.125);
const vec3 SETT = vec3(0.20, 0.19, 0.17);
const vec3 ROADWAY = vec3(0.19, 0.185, 0.17);
const vec3 TAR = vec3(0.075, 0.075, 0.08);
const vec3 STONE = vec3(0.36, 0.345, 0.31);
const vec3 FLAGS = vec3(0.285, 0.27, 0.24);
const vec3 LINE = vec3(0.012, 0.018, 0.006);
/// The footpaths between the places of a town's cell, and how strongly they show.
const vec3 PATH = vec3(0.30, 0.26, 0.17);
const float PATHS = 0.8;

varying vec2 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz / metres;
}

vec4 cell_at(ivec2 cell) {
	if (any(lessThan(cell, ivec2(0))) || any(greaterThanEqual(cell, size))) {
		return vec4(0.0);
	}
	return texelFetch(cells, cell, 0);
}

int road_of(vec4 one) {
	return int(round(one.r * 5.0));
}

/// How much of a line so wide shows so far from its middle, as thin as it may be on the screen.
float line(float away, float half, float pixel) {
	return (1.0 - smoothstep(half - pixel, half + pixel, away)) * clamp(half / pixel, 0.0, 1.0);
}

void fragment() {
	ivec2 cell = ivec2(floor(place));
	vec2 within = fract(place);
	vec4 own = cell_at(cell);
	// the nearest side each way, and the cells across them
	ivec2 step_ = ivec2(within.x < 0.5 ? -1 : 1, within.y < 0.5 ? -1 : 1);
	vec2 away = min(within, 1.0 - within) * metres;
	vec4 across = cell_at(cell + ivec2(step_.x, 0));
	vec4 below = cell_at(cell + ivec2(0, step_.y));
	vec4 corner = cell_at(cell + step_);
	float half_road = metres / SMALL / 2.0;
	float pixel = max(fwidth(place.x), fwidth(place.y)) * metres;
	bool dry = own.g > 0.5;

	// a road runs along a side with land on both sides of it and a town cell on either
	int road = 0;
	float from_middle = 1e6;
	if (dry && across.g > 0.5 && away.x < half_road + pixel) {
		int here = max(road_of(own), road_of(across));
		if (here > 0) {
			road = here;
			from_middle = away.x;
		}
	}
	if (dry && below.g > 0.5 && away.y < half_road + pixel) {
		int here = max(road_of(own), road_of(below));
		if (here > 0) {
			road = max(road, here);
			from_middle = min(from_middle, away.y);
		}
	}
	if (dry && corner.g > 0.5 && across.g > 0.5 && below.g > 0.5 && max(away.x, away.y) < half_road + pixel && road_of(corner) > 0) {
		road = max(road, road_of(corner));
		from_middle = min(from_middle, max(away.x, away.y));
	}

	vec3 colour = LINE;
	float shows = 0.0;
	if (road == TRACK) {
		colour = EARTH;
		shows = 1.0 - smoothstep(LANE - 0.5, LANE + 0.5 + pixel, from_middle);
		// two ruts
		colour *= 1.0 - 0.25 * line(abs(from_middle - 0.8), 0.22, pixel);
	} else if (road == SETTS) {
		colour = SETT;
		shows = 1.0 - smoothstep(PAVED - 0.3, PAVED + 0.3 + pixel, from_middle);
	} else if (road >= STREET) {
		colour = from_middle < PAVED ? (road == ASPHALT ? TAR : ROADWAY) : from_middle < KERB ? STONE : FLAGS;
		shows = 1.0 - smoothstep(half_road - pixel, half_road + pixel, from_middle);
	}

	// the lines of the squares: those round a cell, and inside a town's those of its places and its small squares
	float nearest = min(away.x, away.y);
	bool town = road_of(own) > 0;
	if (shows < 0.5 && dry) {
		vec2 small = abs(fract(within * SMALL) - 0.5) * metres / SMALL;
		vec2 count = floor(within * SMALL);
		// every other line parts two places
		bvec2 parting = bvec2(mod(count.x, 2.0) < 0.5, mod(count.y, 2.0) < 0.5);
		float places = max(parting.x ? line(small.x, 0.55, pixel) : 0.0, parting.y ? line(small.y, 0.55, pixel) : 0.0);
		float fine = max(line(small.x, 0.3, pixel), line(small.y, 0.3, pixel));
		float drawn = 0.0;
		vec3 with = LINE;
		if (town && nearest >= half_road) {
			// footpaths between the places of a block, and the small squares faintly
			drawn = max(PATHS * places, small_lines * 0.5 * fine);
			with = places > 0.3 ? PATH : LINE;
		} else if (!town) {
			drawn = big_lines * line(nearest, 0.6, pixel);
			if (nearest >= half_road) {
				drawn = max(drawn, small_lines * fine);
			}
		}
		if (drawn > shows) {
			colour = with;
			shows = drawn;
		}
	}
	if (shows < 0.004) {
		discard;
	}
	ALBEDO = colour;
	ROUGHNESS = 1.0;
	ALPHA = shows;
}
