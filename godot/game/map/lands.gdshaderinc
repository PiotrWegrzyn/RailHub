/// What land lies where, and the grounds of hot, cold and dry ones in the colours of the Python game (ground_palette.py).
/// turf.gdshaderinc has it in the midst of its own, as it needs the noise there and gives the colour of the ground to it.

/// How hot, how cold, how barren and how wooded by nature it is all over the map (core/src/uplands.hpp), and which part of
/// the plain that is: its corner and its size, in metres.
global uniform sampler2D land_climate;
global uniform vec4 land_climate_lies;
/// Four patterns of patches that repeat every LIE metres (lands_tile.gdshader).
global uniform sampler2D lands_lie;

/// How much of each land there is at a place, one in all.
struct Lands {
	float meadow;
	float desert;
	float savanna;
	float jungle;
	float tundra;
	float taiga;
	float steppe;
};

/// What grows on the ground: how thick low tufts, tall ones and small flowers stand, the colour of the first two and of what
/// is dry in them, and how white the flowers are.
struct Growth {
	vec3 much;
	vec3 low;
	vec3 tall;
	vec3 straw;
	float white;
};

/// How much of the sun and of the sky open ground shows, and sand, which is brighter than anything else in the light.
const vec2 OPEN = vec2(1.25, 1.0);
const vec2 SAND_LIT = vec2(2.4, 1.0);
/// The light of the sky in each colour, and how much more of it comes from the sun.
const vec3 SKYLIGHT = vec3(0.338, 0.427, 0.654);
const vec3 SUNNIER = vec3(2.0, 1.5, 0.875);
/// The way back through the toning of the picture (look.gd): the colours are mixed, run through one curve, and unmixed.
const mat3 MIXED = mat3(vec3(0.6103, 0.1086, 0.0775), vec3(0.3272, 0.8318, 0.1562), vec3(-0.0146, -0.0131, 0.6931));
const mat3 UNMIXED = mat3(vec3(1.8477, -0.3179, -0.1540), vec3(-0.8646, 1.4979, -0.2367), vec3(-0.0002, -0.2115, 1.3593));
/// What the light and the shade make of a colour, and of sand.
const vec3 LIGHTER = vec3(1.34, 1.26, 1.12);
const vec3 DARKER = vec3(0.46, 0.56, 0.60);
const vec3 SAND_LIGHTER = vec3(1.13, 1.14, 1.20);
const vec3 SAND_DARKER = vec3(0.56, 0.49, 0.48);

const vec3 SAND_COLOUR = vec3(0.847, 0.722, 0.518);
const vec3 SAND_PALE = vec3(0.886, 0.784, 0.596);
const vec3 SAND_GRAVEL = vec3(0.753, 0.620, 0.455);
const vec3 JUNGLE_GRASS = vec3(0.337, 0.494, 0.227);
const vec3 JUNGLE_DEEP = vec3(0.243, 0.408, 0.196);
const vec3 JUNGLE_EARTH = vec3(0.502, 0.361, 0.235);
const vec3 JUNGLE_BLADE = vec3(0.329, 0.494, 0.212);
const vec3 SAVANNA_GRASS = vec3(0.729, 0.627, 0.361);
const vec3 SAVANNA_DAMP = vec3(0.588, 0.573, 0.306);
const vec3 SAVANNA_DRY = vec3(0.816, 0.737, 0.502);
const vec3 SAVANNA_EARTH = vec3(0.635, 0.400, 0.251);
const vec3 SAVANNA_TIPS = vec3(0.886, 0.808, 0.573);
const vec3 TUNDRA_MOSS = vec3(0.463, 0.502, 0.306);
const vec3 TUNDRA_HEATH = vec3(0.471, 0.384, 0.282);
const vec3 TUNDRA_LICHEN = vec3(0.722, 0.714, 0.596);
const vec3 TAIGA_MOSS = vec3(0.345, 0.408, 0.259);
const vec3 TAIGA_NEEDLES = vec3(0.471, 0.384, 0.259);
const vec3 TAIGA_BERRY = vec3(0.251, 0.337, 0.212);
const vec3 TAIGA_LICHEN = vec3(0.659, 0.690, 0.588);
const vec3 STEPPE_EARTH = vec3(0.682, 0.604, 0.455);
const vec3 STEPPE_PALE = vec3(0.761, 0.690, 0.541);
const vec3 STEPPE_GRASS = vec3(0.690, 0.627, 0.424);
const vec3 STEPPE_TIPS = vec3(0.855, 0.792, 0.596);
const vec3 STEPPE_SAGE = vec3(0.580, 0.588, 0.478);
const vec3 STEPPE_CLAY = vec3(0.808, 0.745, 0.612);
/// The floor of the woods of cold lands and of hot ones, and their crowns from afar.
const vec3 TAIGA_FLOOR = vec3(0.243, 0.259, 0.196);
const vec3 JUNGLE_FLOOR = vec3(0.173, 0.259, 0.141);
const vec3 TAIGA_CROWNS = vec3(0.195, 0.267, 0.196);
const vec3 JUNGLE_CROWNS = vec3(0.226, 0.336, 0.165);

/// The colour that shows as asked for once so much of the sun and all of the sky have fallen on it and the picture is toned,
/// as measured.
vec3 shows(vec3 colour, float sun) {
	vec3 seen = MIXED * pow((clamp(colour, vec3(0.0), vec3(0.95)) + 0.055) / 1.055, vec3(2.4));
	vec3 light = 0.5417 * pow(max(seen, vec3(1e-5)), vec3(0.7107)) / pow(1.0649 - seen, vec3(1.3822));
	return clamp(UNMIXED * light / (SKYLIGHT * (sun * SUNNIER + 1.0)), vec3(0.0), vec3(1.0));
}

vec3 on_open(vec3 colour) {
	return shows(colour, OPEN.x);
}

/// How much brighter light from 0 to 1 makes a colour, or darker shade from 0 to -1.
vec3 lit_by(float light) {
	vec3 by = light < 0.0 ? mix(vec3(1.0), DARKER, min(-light, 1.0)) : mix(vec3(1.0), LIGHTER, min(light, 1.0));
	return by * by;
}

/// Where the patterns of patches are read for a place: twice, so far apart that nobody sees either repeat.
vec2 patches_at(vec2 p, int which) {
	return p / 1024.0 * (which == 0 ? 1.0 : 1.37) + (which == 0 ? 0.0 : 0.31);
}

/// `wide` and `fine` are the noise that makes the edges of all lands wander.
Lands lands_at(vec2 p, float wide, float fine) {
	vec4 c = textureLod(land_climate, (p - land_climate_lies.xy) / land_climate_lies.zw, 0.0);
	Lands found = Lands(1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
	if (c.r + c.g + c.b > 0.0) {
		vec4 share = smoothstep(vec4(0.15), vec4(0.85), c + (1.1 * wide + 0.25 * fine) * 4.0 * c * (1.0 - c));
		float hot = share.r;
		float cold = share.g * (1.0 - hot);
		float mild = 1.0 - hot - cold;
		found = Lands(mild * (1.0 - share.b), hot * share.b, hot * (1.0 - share.b) * (1.0 - share.a), hot * (1.0 - share.b) * share.a, cold * (1.0 - share.a), cold * share.a, mild * share.b);
	}
	return found;
}

float savanna_earth(vec4 b) {
	return smoothstep(0.60, 0.80, b.g);
}

float jungle_earth(vec4 b) {
	return smoothstep(0.60, 0.78, b.g);
}

float heath(vec4 a) {
	return smoothstep(0.35, 0.75, a.a);
}

float lichen(vec4 b) {
	return smoothstep(0.48, 0.84, b.a);
}

float clay(vec4 b) {
	return smoothstep(0.64, 0.86, b.g);
}

/// The colour of all but meadows and sand, by the patches there (`patches_at`) and how the low rolls of the ground are lit.
vec3 others_colour(vec4 a, vec4 b, float rolls, Lands here) {
	vec3 colour = vec3(0.0);
	if (here.savanna > 0.0) {
		vec3 one = mix(on_open(SAVANNA_GRASS), on_open(SAVANNA_DAMP), 0.75 * smoothstep(0.42, 0.70, a.r));
		one = mix(one, on_open(SAVANNA_DRY), 0.8 * smoothstep(0.48, 0.74, a.g));
		colour += here.savanna * lit_by(0.7 * rolls) * mix(one, on_open(SAVANNA_EARTH), 0.85 * savanna_earth(b));
	}
	if (here.jungle > 0.0) {
		vec3 one = mix(on_open(JUNGLE_GRASS), on_open(JUNGLE_DEEP), smoothstep(0.40, 0.60, a.r));
		colour += here.jungle * lit_by(0.5 * rolls) * mix(one, on_open(JUNGLE_EARTH), 0.85 * jungle_earth(b));
	}
	if (here.tundra > 0.0) {
		vec3 one = mix(on_open(TUNDRA_MOSS), on_open(TUNDRA_HEATH), 0.45 * heath(a));
		colour += here.tundra * lit_by(0.7 * rolls) * mix(one, on_open(TUNDRA_LICHEN), 0.45 * lichen(b));
	}
	if (here.taiga > 0.0) {
		vec3 one = mix(on_open(TAIGA_MOSS), on_open(TAIGA_NEEDLES), 0.8 * smoothstep(0.44, 0.72, a.g));
		one = mix(one, on_open(TAIGA_BERRY), 0.6 * smoothstep(0.44, 0.70, a.b));
		colour += here.taiga * lit_by(0.6 * rolls) * mix(one, on_open(TAIGA_LICHEN), 0.45 * smoothstep(0.52, 0.80, b.b));
	}
	if (here.steppe > 0.0) {
		vec3 one = mix(on_open(STEPPE_EARTH), on_open(STEPPE_PALE), smoothstep(0.40, 0.65, a.r));
		one = mix(one, on_open(STEPPE_GRASS), 0.8 * smoothstep(0.36, 0.60, a.g));
		one = mix(one, on_open(STEPPE_SAGE), 0.45 * smoothstep(0.48, 0.76, a.b));
		colour += here.steppe * lit_by(0.35 * rolls) * mix(one, on_open(STEPPE_CLAY), 0.8 * clay(b));
	}
	return colour;
}

/// What grows at a place where so much would on a meadow, whose ground there has the colour `land`.
Growth growth(vec3 on_meadow, vec3 meadow, vec3 straw, vec4 a, vec4 b, Lands here) {
	Growth all = Growth(on_meadow * here.meadow, meadow * here.meadow, meadow * here.meadow, straw * here.meadow, here.tundra);
	if (here.savanna > 0.0) {
		vec3 own = mix(on_open(SAVANNA_GRASS), on_open(SAVANNA_DAMP), 0.6 * smoothstep(0.42, 0.70, a.r));
		float dry = smoothstep(0.50, 0.72, a.g);
		all.much += here.savanna * vec3(0.10 + 0.75 * on_meadow.r, 0.22 + 0.55 * dry + 0.4 * on_meadow.g, 0.0) * (1.0 - 0.9 * savanna_earth(b));
		all.low += here.savanna * own * vec3(1.60, 1.12, 1.27);
		all.tall += here.savanna * mix(own, on_open(SAVANNA_TIPS), 0.50) * vec3(1.52, 1.08, 1.27);
		all.straw += here.savanna * on_open(SAVANNA_TIPS);
	}
	if (here.jungle > 0.0) {
		vec3 own = on_open(JUNGLE_BLADE);
		all.much += here.jungle * vec3(on_meadow.r, 0.6 * on_meadow.g, 0.12 * on_meadow.b) * (1.0 - 0.8 * jungle_earth(b));
		all.low += here.jungle * own;
		all.tall += here.jungle * own;
		all.straw += here.jungle * own * 1.3;
	}
	if (here.tundra > 0.0) {
		float shrubs = heath(a);
		float crust = lichen(b);
		all.much += here.tundra * vec3((0.06 + 0.42 * shrubs) * (1.0 - 0.8 * crust), 0.0, 0.5 * (1.0 - shrubs) * (1.0 - crust) * smoothstep(0.46, 0.62, b.b));
		all.low += here.tundra * on_open(TUNDRA_HEATH) * 1.30;
		all.tall += here.tundra * on_open(TUNDRA_HEATH);
		all.straw += here.tundra * on_open(TUNDRA_HEATH) * 1.6;
	}
	if (here.taiga > 0.0) {
		all.much += here.taiga * vec3(0.06 + 0.40 * smoothstep(0.44, 0.70, a.b), 0.0, 0.0);
		all.low += here.taiga * on_open(TAIGA_BERRY) * 1.35;
		all.tall += here.taiga * on_open(TAIGA_BERRY);
		all.straw += here.taiga * on_open(TAIGA_MOSS);
	}
	if (here.steppe > 0.0) {
		float bare = clay(b);
		all.much += here.steppe * vec3(0.05 + 0.42 * smoothstep(0.46, 0.76, a.b), 0.10 + 0.50 * smoothstep(0.36, 0.60, a.g), 0.0) * (1.0 - bare);
		all.low += here.steppe * on_open(STEPPE_SAGE) * vec3(1.95, 1.75, 1.45);
		all.tall += here.steppe * mix(on_open(STEPPE_GRASS), on_open(STEPPE_TIPS), 0.55) * vec3(1.20, 1.02, 1.10);
		all.straw += here.steppe * on_open(STEPPE_TIPS);
	}
	if (here.desert > 0.0) {
		all.much += here.desert * vec3(0.0, 0.012, 0.0);
		all.low += here.desert * on_open(STEPPE_GRASS);
		all.tall += here.desert * on_open(STEPPE_GRASS);
		all.straw += here.desert * on_open(STEPPE_TIPS);
	}
	return all;
}
