shader_type canvas_item;
// The land of the maps in the windows as a railway map printed on paper: pale woods of little trees,
// hills and mountains shaded from the upper left, seas and rivers with a thin line along their shores
// and towns as the blocks of their houses. Land not bought yet is fainter, and past the map's edge the
// paper is blank. It works out every pixel from the cells round it, so it is as sharp at every zoom.
// The Python game's railroads/ui/pixel/paper_shader.py, which says what its numbers mean.

// What every cell holds: its biome, its relief, the links of the minor river through it with 64 more
// while the land is not bought, and how many people live there (paper.gd).
uniform sampler2D cells : filter_nearest;
uniform ivec2 cells_size;
// The map point at the upper left corner, how many of its pixels a cell takes and a point of the
// screen does, and how many pixels big it is.
uniform vec2 origin;
uniform float ppc = 8.0;
uniform float density = 2.0;
uniform vec2 panel;
// Whether the cells are squares and not hexagons.
uniform bool squares = false;

uvec4 told(ivec2 cell) {
	return uvec4(texelFetch(cells, cell, 0) * 255.0 + 0.5);
}

const float HEX_RADIUS = 0.5773502691896258;
const float SQRT3 = 1.7320508075688772;

ivec2 cell_at(vec2 p) {
	if (squares) return ivec2(floor(p));
	float px = p.x - 0.5;
	float py = p.y - HEX_RADIUS;
	float q = px - py / SQRT3;
	float r = py * 2.0 / SQRT3;
	float s = -q - r;
	float rq = roundEven(q), rr = roundEven(r), rs = roundEven(s);
	float eq = abs(rq - q), er = abs(rr - r), es = abs(rs - s);
	bool fix_q = eq > er && eq > es;
	bool fix_r = !fix_q && er > es;
	if (fix_q) rq = -rr - rs;
	if (fix_r) rr = -rq - rs;
	int row = int(rr);
	int col = int(rq) + (row - (row & 1)) / 2;
	return ivec2(col, row);
}

const ivec2 ROUND[12] = ivec2[12](
	ivec2(1, 0), ivec2(0, -1), ivec2(-1, -1), ivec2(-1, 0), ivec2(-1, 1), ivec2(0, 1),
	ivec2(1, 0), ivec2(1, -1), ivec2(0, -1), ivec2(-1, 0), ivec2(0, 1), ivec2(1, 1));
// On squares: the cells round one, those by its sides first, and the ways across its sides.
const ivec2 AROUND[8] = ivec2[8](
	ivec2(1, 0), ivec2(0, -1), ivec2(-1, 0), ivec2(0, 1), ivec2(1, -1), ivec2(-1, -1), ivec2(-1, 1), ivec2(1, 1));
const vec2 ACROSS[4] = vec2[4](vec2(1.0, 0.0), vec2(0.0, -1.0), vec2(-1.0, 0.0), vec2(0.0, 1.0));
vec2 middle_of(ivec2 cell) {
	if (squares) return vec2(cell) + 0.5;
	return vec2(float(cell.x) + 0.5 + 0.5 * float(cell.y & 1),
				HEX_RADIUS + float(cell.y) * 1.5 * HEX_RADIUS);
}
const vec2 LINKED[6] = vec2[6](
	vec2(1.0, 0.0), vec2(0.5, 0.866), vec2(-0.5, 0.866), vec2(-1.0, 0.0),
	vec2(-0.5, -0.866), vec2(0.5, -0.866));
const vec3 TINTS[13] = vec3[13](
	vec3(0.9569, 0.9255, 0.8588), vec3(0.9569, 0.9255, 0.8588), vec3(0.9569, 0.9255, 0.8588),
	vec3(0.9686, 0.9608, 0.9333), vec3(0.9059, 0.902, 0.8275), vec3(0.9569, 0.9255, 0.8588),
	vec3(0.9294, 0.8667, 0.7529), vec3(0.9569, 0.9255, 0.8588), vec3(0.9569, 0.9255, 0.8588),
	vec3(0.9529, 0.8745, 0.698), vec3(0.9412, 0.8902, 0.7216), vec3(0.9569, 0.9255, 0.8588),
	vec3(0.9059, 0.8627, 0.7882));

// A number from 0 to 1 for a point of a grid, always the same.
float hash(ivec2 at, int seed) {
	uvec2 q = uvec2(at + 65536) * uvec2(1597334673u, 3812015801u);
	uint n = (q.x ^ q.y ^ (uint(seed) * 2246822519u)) * 1597334673u;
	n = (n ^ (n >> 15u)) * 2246822519u;
	return float((n ^ (n >> 13u)) & 0xffffffu) / 16777215.0;
}

// Soft noise from 0 to 1, its lumps about a unit wide.
float lumps(vec2 p, int seed) {
	vec2 low = floor(p), f = p - low;
	f = f * f * (3.0 - 2.0 * f);
	ivec2 at = ivec2(low);
	float top = mix(hash(at, seed), hash(at + ivec2(1, 0), seed), f.x);
	float foot = mix(hash(at + ivec2(0, 1), seed), hash(at + ivec2(1, 1), seed), f.x);
	return mix(top, foot, f.y);
}

// Noise of lumps `over` cells wide and of ones half as wide each time, as far as the picture is
// fine enough to show them.
float drift(vec2 p, float over, int times, int seed) {
	float sum = 0.0, weight = 1.0, total = 0.0;
	for (int i = 0; i < times; i++) {
		float shows = weight * (i == 0 ? 1.0 : smoothstep(2.5, 6.0, over * ppc));
		sum += shows * lumps(p / over, seed + i);
		total += shows;
		weight *= 0.5;
		over *= 0.5;
	}
	return sum / total;
}

// What the land at a point holds, each from 0 to 1 by how near the cells holding it are.
struct Land {
	vec3 tint;
	vec3 wood;
	float water;
	float open;
	float stream;
	float hills;
	float rocks;
	float sand;
	float tufts;
	float owned;
};

Land land_at(vec2 p) {
	Land land = Land(vec3(0.0), vec3(0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
	ivec2 here = cell_at(p);
	float total = 0.0;
	for (int i = 0; i < (squares ? 9 : 7); i++) {
		ivec2 cell = i == 0 ? here : squares ? here + AROUND[i - 1] : here + ROUND[(here.y & 1) * 6 + min(i, 6) - 1];
		vec2 middle = middle_of(cell);
		vec2 v = p - middle;
		float w = max(0.0, 1.0 - dot(v, v) / (1.15 * 1.15));
		w *= w * w;
		total += w;
		if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
			land.tint += w * vec3(0.9569, 0.9255, 0.8588);
			continue;
		}
		uvec4 kind = told(cell);
		int biome = int(kind.r);
		bool wet = biome <= 2;
		land.tint += w * TINTS[biome];
		if (biome == 8) land.wood.x += w;
		if (biome == 5) land.wood.y += w;
		if (biome == 11) land.wood.z += w;
		if (wet) land.water += w;
		if (wet && biome != 2) land.open += w;
		if ((kind.b & 63u) != 0u) land.stream += w;
		if (kind.g == 1u) land.hills += w;
		if (kind.g == 2u) land.rocks += w;
		if (biome == 9) land.sand += w;
		if (biome == 10) land.tufts += w;
		if ((kind.b & 64u) == 0u) land.owned += w;
	}
	land.tint /= total;
	land.wood /= total;
	land.water /= total;
	land.open /= total;
	land.stream /= total;
	land.hills /= total;
	land.rocks /= total;
	land.sand /= total;
	land.tufts /= total;
	land.owned /= total;
	return land;
}

// Ridges from 0 in the valleys to 1 on the crests, `over` cells apart.
float ridges(vec2 p, float over) {
	float ridge = 1.0 - abs(2.0 * drift(p, over, 3, 11) - 1.0);
	return ridge * ridge;
}

// How high the land stands at a point: hills rolling, mountains in ridges, further apart from
// afar, so that they never turn into a grain.
float height_at(vec2 p) {
	Land land = land_at(p);
	float coarse = max(0.0, log2(24.0 * density / (2.4 * ppc)));
	float over = exp2(floor(coarse)), height = 0.0;
	if (land.hills > 0.0) {
		height += land.hills * (0.35 + 0.65 * drift(p, 2.4 * over, 2, 5)) * 0.62 * over;
	}
	if (land.rocks > 0.0) {
		float near = 2.4 * over;
		float ridge = mix(ridges(p, near), ridges(p, 2.0 * near), fract(coarse));
		height += land.rocks * (0.7 + 1.5 * ridge) * mix(over, 2.0 * over, fract(coarse));
	}
	return height;
}

float from_line(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b - a;
	return length(p - a - ab * clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-6), 0.0, 1.0));
}

// How far a point is from the minor river through its cell, in cells: it runs in from the middle
// of one side, bends by the cell's own and runs out through another, by the cell's links to its
// neighbours (railroads.ui.pixel.streams).
float from_brook(vec2 p) {
	ivec2 cell = cell_at(p);
	if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) return 9.0;
	uint links = told(cell).b & 63u;
	vec2 middle = middle_of(cell), sides[6];
	int count = 0;
	for (int i = 0; i < (squares ? 4 : 6); i++) {
		if (((links >> uint(i)) & 1u) == 0u) continue;
		sides[count] = middle + 0.5 * (squares ? ACROSS[i] : LINKED[i]);
		count++;
	}
	if (count < 2) return count < 1 ? 9.0 : from_line(p, middle, sides[0]);
	float off = 9.0;
	for (int i = 1; i < count; i++) {
		vec2 a = sides[i - 1], b = sides[i], last = a;
		for (int k = 1; k <= 5; k++) {
			float t = float(k) / 5.0;
			vec2 on = mix(mix(a, middle, t), mix(middle, b, t), t);
			off = min(off, from_line(p, last, on));
			last = on;
		}
	}
	return off;
}

// How much of a pixel lies where something from 0 to 1 is over `from`.
float covered(float value, float from) {
	return clamp((value - from) / max(fwidth(value), 1e-5) + 0.5, 0.0, 1.0);
}

// How much of a pixel the shaded side of little trees takes, standing about `apart` cells apart:
// round ones, or firs.
float trees(vec2 p, float apart, float firs) {
	vec2 q = p / apart;
	ivec2 at = ivec2(floor(q));
	float unit = apart * ppc;
	float dark = 0.0;
	for (int dy = -1; dy <= 1; dy++) {
		for (int dx = -1; dx <= 1; dx++) {
			ivec2 one = at + ivec2(dx, dy);
			float size = 0.25 + 0.12 * hash(one, 23);
			vec2 spot = vec2(one) + vec2(0.15 + 0.7 * hash(one, 21) + 0.5 * float(one.y & 1) - 0.25,
										 0.2 + 0.6 * hash(one, 22));
			vec2 v = (q - spot) / size;
			float past = length(v) - 1.0, lit = length(v + 0.45) - 0.95;
			if (firs > 0.5) {
				past = max(v.y - 0.85, 0.9 * abs(v.x) - 0.43 * (v.y + 1.25));
				lit = v.x + 0.12;
			}
			float crown = clamp(0.5 - past * size * unit, 0.0, 1.0);
			float light = clamp(0.5 - lit * size * unit, 0.0, 1.0);
			dark = max(dark, crown * (1.0 - 0.72 * light));
		}
	}
	return dark;
}

// Small dots strewn `apart` points apart or up to twice as far, `size` of that to a side, on a
// `share` of the spots.
float dots(vec2 p, float apart, float size, float share) {
	float unit = exp2(ceil(log2(apart * density / ppc)));
	vec2 q = p / unit;
	q.x += 0.5 * float(int(floor(q.y)) & 1);
	ivec2 at = ivec2(floor(q));
	if (hash(at, 33) > share) return 0.0;
	vec2 spot = vec2(at) + 0.22 + 0.56 * vec2(hash(at, 31), hash(at, 32));
	return clamp((size - length(q - spot)) * unit * ppc + 0.5, 0.0, 1.0);
}

// How much of a pixel the houses of its cell take: the more people, the more blocks in a ring.
vec2 houses(vec2 p) {
	ivec2 cell = cell_at(p);
	if (cell.x < 0 || cell.y < 0 || cell.x >= cells_size.x || cell.y >= cells_size.y) {
		return vec2(0.0);
	}
	float people = float(told(cell).a);
	if (people < 1.0) return vec2(0.0);
	vec2 v = p - middle_of(cell);
	int count = min(7, 1 + int(people / 2.2 + 0.5));
	float cover = 0.0;
	for (int i = 0; i < count; i++) {
		ivec2 key = cell * 8 + ivec2(i, 0);
		float angle = (float(i) + 0.4 * hash(key, 41)) / float(count) * TAU;
		vec2 spot = count > 1 ? 0.3 * vec2(cos(angle), sin(angle)) : vec2(0.0);
		float turn = i % 2 == 0 ? -0.52 : 0.52;
		vec2 q = mat2(vec2(cos(turn), -sin(turn)), vec2(sin(turn), cos(turn))) * (v - spot);
		vec2 size = vec2(0.065 + 0.05 * hash(key, 42), 0.045 + 0.03 * hash(key, 43));
		size = max(size, vec2(0.55, 0.45) * density / ppc);
		vec2 past = abs(q) - size;
		cover = max(cover, clamp(0.5 - max(past.x, past.y) * ppc, 0.0, 1.0));
	}
	return vec2(cover, people < 4.0 ? 0.5 : 0.82);
}

void fragment() {
	vec2 at = origin + (UV * panel) / ppc;
	vec2 p = at + (vec2(drift(at, 2.4, 2, 1), drift(at, 2.4, 2, 3)) - 0.5)
				  * 2.0 * 0.62;
	Land land = land_at(p);
	vec3 rgb = land.tint;

	if (land.sand > 0.0) {
		float heaped = smoothstep(0.3, 0.75, drift(p, 3.0, 2, 51));
		float grains = dots(at, 2.6, 0.16, 0.2 + 0.7 * heaped);
		rgb = mix(rgb, vec3(0.8039, 0.6902, 0.4627), land.sand * (0.75 * grains + 0.1 * heaped));
	}
	if (land.tufts > 0.0) {
		rgb = mix(rgb, vec3(0.7137, 0.6667, 0.4157), 0.8 * land.tufts * dots(at, 4.5, 0.15, 0.6));
	}
	float wooded = land.wood.x + land.wood.y + land.wood.z;
	if (wooded > 0.0) {
		vec3 kinds = land.wood / wooded;
		vec3 floor_green = mat3(vec3(0.8471, 0.8627, 0.7137), vec3(0.8039, 0.8431, 0.7529), vec3(0.7882, 0.8431, 0.6588)) * kinds;
		vec3 tree_green = mat3(vec3(0.6431, 0.6941, 0.502), vec3(0.5176, 0.6078, 0.5098), vec3(0.5255, 0.6392, 0.4157)) * kinds;
		wooded += 0.14 * (drift(p, 0.8, 2, 61) - 0.5);
		float wood = covered(wooded, 0.5);
		rgb = mix(rgb, floor_green, 0.9 * wood);
		float apart = log2(4.0 * density / ppc);
		float near = exp2(ceil(apart));
		float crowns = mix(trees(at, near, kinds.y), trees(at, 2.0 * near, kinds.y),
						   smoothstep(0.55, 0.95, 1.0 - (ceil(apart) - apart)));
		rgb = mix(rgb, tree_green, 0.9 * crowns * smoothstep(0.5, 0.6, wooded));
	}
	if (land.hills + land.rocks > 0.0) {
		float step_wide = max(0.05, 1.0 / ppc);
		float here = height_at(p);
		float slope = (height_at(p + vec2(step_wide, 0.0)) - here
					   + height_at(p + vec2(0.0, step_wide)) - here) / step_wide;
		slope *= clamp(ppc / 6.0, 0.35, 1.0);
		rgb = mix(rgb, vec3(1.0, 0.9882, 0.9569), clamp(0.2 * slope, 0.0, 0.55));
		rgb = mix(rgb, vec3(0.5725, 0.498, 0.4157), clamp(-0.3 * slope, 0.0, 0.75));
	}
	if (land.stream > 0.0) {
		float half_wide = 0.5 * max(0.2 * ppc, 1.1 * density);
		float brook = clamp(half_wide + 0.5 - from_brook(p) * ppc, 0.0, 1.0);
		rgb = mix(rgb, mix(vec3(0.7451, 0.8275, 0.8392), vec3(0.4392, 0.5608, 0.6039), 0.25), brook);
	}
	float wet = covered(land.water, 0.5);
	float out_in = (land.water - 0.5) / max(fwidth(land.water), 1e-5);
	float shore = clamp(0.5 * density + 0.5 - abs(out_in), 0.0, 1.0) * step(0.01, land.water);
	rgb = mix(rgb, vec3(0.7451, 0.8275, 0.8392), wet);
	if (land.open > 0.0) {
		// Lines along the coast, the further out the fainter.
		for (int i = 1; i < 4; i++) {
			float off = abs(out_in - float(i) * 3.6 * density);
			rgb = mix(rgb, vec3(0.4392, 0.5608, 0.6039), wet * land.open * 0.16 * float(4 - i)
										* clamp(0.5 * density - off + 0.5, 0.0, 1.0));
		}
	}
	rgb = mix(rgb, vec3(0.4392, 0.5608, 0.6039), 0.75 * shore);
	rgb = mix(vec3(0.9569, 0.9255, 0.8588), rgb, mix(0.42, 1.0, smoothstep(0.25, 0.75, land.owned)));

	vec2 blocks = houses(at);
	rgb = mix(rgb, vec3(0.4941, 0.3608, 0.2745), blocks.x * blocks.y);
	vec2 sheet = (UV * panel) + origin * ppc;
	rgb += (drift(sheet / ppc, 8.0, 2, 71) - 0.5) * 0.03;
	rgb += (lumps(sheet / (1.6 * density), 81) + lumps(sheet / (4.1 * density), 82) - 1.0) * 0.01;
	COLOR = vec4(rgb, 1.0);
}
