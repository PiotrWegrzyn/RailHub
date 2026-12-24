/// Shallow turquoise water with low waves in the sun, and its banks: single beaches, with dry grass closing over the sand in
/// between. After the look trial's river (shaders/river.gdshader), for water of any shape. It needs meadow.gdshaderinc.

/// An art pixel of the old game, whose crests and swells are measured in them.
const float ART = 2.28;
const vec3 WATER = vec3(0.0420, 0.2230, 0.2720);
const vec3 DEEPER = vec3(0.0270, 0.1650, 0.2280);
const vec3 PALE = vec3(0.1500, 0.3550, 0.3650);
const vec3 SHADED = vec3(0.0150, 0.0980, 0.1900);
/// What even water in the shade gives back of the bright land round it.
const vec3 GIVEN = vec3(0.0110, 0.0020, 0.0);
/// Light and dark on the water are more of green and blue than of red.
const vec3 LIVELY = vec3(1.0, 1.75, 2.2);
/// How a crest lightens the water and its trough darkens it, from the sky's light alone and then from the sun's.
const vec3 CREST = vec3(0.05, 0.38, 0.42);
const vec3 SUNLIT = vec3(0.10, 0.72, 0.80);
const vec3 SAND = vec3(0.4100, 0.3700, 0.1080);
const vec3 WET_SAND = vec3(0.1900, 0.1620, 0.0620);
const vec3 STONE = vec3(0.4000, 0.3700, 0.2900);
/// How much of the sun and of the sky water shows, brighter in the shade than ground is.
const vec2 WATERY = vec2(0.80, 1.30);

/// How well something `size` metres big shows where a pixel is `dot_size` metres.
float shows(float size, float dot_size) {
	return smoothstep(0.9, 2.2, size / dot_size);
}

/// Four numbers by chance for a box.
vec4 chances(vec2 p) {
	vec4 q = fract(p.xyxy * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}

/// How noise rises across and down.
vec2 slope(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	vec2 b = vec2(hash21(i + vec2(1.0, 0.0)), hash21(i + vec2(0.0, 1.0)));
	float c = a - b.x - b.y + hash21(i + vec2(1.0, 1.0));
	return 6.0 * f * (1.0 - f) * (b - a + c * u.yx);
}

/// How the low waves rise.
vec2 waves(vec2 p) {
	mat2 long_way = mat2(vec2(0.86, 0.51), vec2(-0.51, 0.86)) / 7.3;
	mat2 short_way = mat2(vec2(0.62, -0.78), vec2(0.78, 0.62)) / 3.3;
	return slope(long_way * p + 41.0) * long_way + 0.5 * slope(short_way * p + 17.0) * short_way;
}

/// Crests across the picture, each light with a dark trough under it and thinning out to its ends, one to a box `box` wide and
/// high in most of them, and a few of them glint. `s`: where on the picture; `thick`: half of how thick a crest is; `seed`:
/// which of them.
float crests(vec2 s, vec2 box, float thick, float seed) {
	vec2 q = s / box;
	// no crest reaches further than half a box aside, or up out of its own
	vec2 c = floor(q - vec2(0.5, 1.0));
	float sum = 0.0;
	for (int k = 0; k < 4; k++) {
		vec2 g = c + vec2(float(k & 1), float(k >> 1));
		vec4 luck = chances(g + seed);
		vec2 at = (g + vec2(luck.y, 0.2 + 0.6 * luck.z)) * box;
		float u = (s.x - at.x) / (box.x * (0.13 + 0.30 * luck.w));
		if (luck.x > 0.7 || abs(u) >= 1.0) {
			continue;
		}
		float taper = 1.0 - u * u;
		float own = thick * (0.65 + 0.5 * luck.x) * (0.35 + 0.65 * taper);
		float bend = own * 1.6 * (fract(luck.y * 7.1 + luck.z * 3.7) - 0.5) * u;
		float v = (s.y - at.y + bend) / own;
		float bright = luck.x < 0.03 ? 1.0 + 1.6 * exp(-u * u * 14.0) : 0.75 + 0.7 * luck.x;
		sum += taper * (bright * exp(-v * v * (v < 0.0 ? 3.4 : 1.3)) - 0.62 * exp(-(v - 1.9) * (v - 1.9) * 0.9));
	}
	return sum;
}

/// Stones that lie on the sand, one to a square of 0.42 m in some of them: how much of a spot one covers, how much light it
/// takes there, and how much of the light its shade leaves the sand beside it.
vec3 pebbles(vec2 p, vec2 sunward, float dot_size) {
	const float APART = 0.42;
	vec2 c = floor(p / APART - 0.5);
	vec3 all = vec3(0.0, 1.0, 1.0);
	for (int k = 0; k < 4; k++) {
		vec2 g = c + vec2(float(k & 1), float(k >> 1));
		vec4 luck = chances(g + 301.0);
		if (luck.x > 0.22) {
			continue;
		}
		float r = 0.035 + 0.10 * pow(luck.w, 2.5);
		vec2 v = (p - (g + 0.3 + 0.4 * luck.yz) * APART) / r;
		v.x *= 0.75 + 0.5 * fract(luck.y * 7.1);
		float soft = clamp(0.7 * dot_size / r, 0.05, 0.6);
		float on = 1.0 - smoothstep(1.0 - soft, 1.0 + soft, length(v));
		if (on > all.x) {
			all.xy = vec2(on, (0.86 + 0.34 * dot(v, sunward)) * (0.8 + 0.5 * fract(luck.z * 7.1)));
		}
		all.z = min(all.z, 0.45 + 0.55 * smoothstep(0.75, 1.35, length(v + 0.45 * sunward)));
	}
	return all;
}

/// The water at a spot `wet` metres from its edge, `wide` metres from which it is deepest. `shade`: how squarely the bank
/// there stands before the sun, and `reach` how far its shade then falls. `crested`: how the sun lights the crests there.
vec3 water_at(vec2 p, float wet, float wide, float shade, float reach, vec2 sunward, float dot_size, out vec3 crested) {
	vec2 s = turned(p);
	s.y *= 0.57735;
	float light = clamp(1.0 + 0.72 * dot(waves(p), sunward), 0.77, 1.22);
	float fine = shows(0.333 * ART * 0.5, dot_size);
	if (fine > 0.0) {
		light *= 1.0 + 0.10 * fine * (vnoise(s / vec2(2.0, 0.333) / ART + 5.0) - 0.5);
	}
	float ridge = 0.0;
	float big = shows(0.30, dot_size);
	if (big > 0.0) {
		// crests are never quite straight
		s.y += 0.11 * (vnoise(s * vec2(0.8, 1.6) + 3.0) - 0.5);
		ridge = big * crests(s, vec2(4.0, 0.5) * ART, 0.072 * ART, 81.0);
	}
	float small = shows(0.10, dot_size);
	if (small > 0.0) {
		light *= 1.0 + 0.13 * small * (vnoise(s / vec2(1.5, 0.17) + 71.0) - 0.5);
		s.y += 0.035 * (vnoise(s * vec2(3.1, 4.0) + 9.0) - 0.5);
		ridge += 0.45 * small * crests(s + 3.1, vec2(1.7, 0.19) * ART, 0.022 * ART, 181.0);
	}
	vec3 water = mix(WATER, DEEPER, 0.45 * smoothstep(2.0, wide, wet + 2.4 * (vnoise(p / 9.0) - 0.5)));
	shade = max(shade, 0.0);
	reach = reach * shade + 0.001;
	shade *= 1.0 - smoothstep(0.35 * reach, reach, wet + 0.6 * reach * (vnoise(p / 3.1 + 31.0) - 0.5) + 0.2 * reach * (vnoise(p / 1.1 + 57.0) - 0.5));
	water = mix(water, PALE, 0.55 * (1.0 - smoothstep(0.2, 0.3 * wide, wet)) * (1.0 - 0.75 * shade));
	water = mix(water, SHADED, 0.85 * shade);
	water *= pow(vec3(light), LIVELY) * exp(CREST * ridge);
	crested = mix(vec3(1.0), exp(SUNLIT * ridge), smoothstep(0.0, 0.3, wet));
	// through the last of it the sand shows
	return mix(water, WET_SAND * 1.15, 0.6 * (1.0 - smoothstep(0.0, 0.5, wet)));
}

/// How much of a spot `out_` metres from the water is sand, where the grass there is so light.
float sand_shows(vec2 p, float out_, float bare, Turf grass) {
	// blades that catch the light lean out over the sand
	float blade = SUNNY * grass.sun + (1.0 - SUNNY) * grass.sky;
	return 1.0 - smoothstep(-0.18, 0.18, out_ - bare + 0.55 * (blade - 1.0) + 1.1 * (vnoise(p / 1.5 + 7.0) - 0.5));
}

/// The sand of a spot `out_` metres from the water.
vec3 sand_at(vec2 p, float out_, vec2 sunward, float dot_size) {
	float grain = vnoise(p * 9.0) - 0.5;
	float grit = (hash21(floor(p * 31.0)) - 0.5) * shows(0.04, dot_size);
	vec3 sand = SAND * (1.0 + 0.16 * grain + 0.14 * grit + 0.22 * (vnoise(p / 1.9 + 21.0) - 0.5));
	sand = mix(sand, WET_SAND, 1.0 - smoothstep(0.10, 0.65, out_ + 0.25 * grain));
	float near = shows(0.13, dot_size);
	if (near > 0.0) {
		vec3 stone = pebbles(p, sunward, dot_size);
		sand = mix(sand, mix(sand * stone.z, STONE * stone.y, stone.x), near);
	}
	return sand;
}
