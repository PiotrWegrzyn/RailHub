/// The meadow as whatever lies on it sees it: a mat of grass photographed blade by blade, short here and long there,
/// in the colour of its patch, and from afar its tufts and flowers too, which up close stand as cards of their own.

uniform bool grid_on = false;
uniform vec2 grid_centre = vec2(0.0);
uniform float small_size = 5.0;
uniform float big_size = 20.0;
uniform vec2 half_extent = vec2(0.0);

uniform sampler2D meadow_colours : source_color, filter_linear, repeat_disable;
uniform sampler2D meadow_state : filter_linear, repeat_disable;
uniform sampler2D meadow_nap : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D meadow_tufts : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D meadow_stalks : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D meadow_blooms : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 meadow_lo = vec2(0.0);
uniform vec2 meadow_size = vec2(1.0);
uniform float meadow_turn = 0.0;
/// How much of the tufts and flowers the ground draws itself, the rest standing as cards.
uniform float meadow_far = 1.0;

const float NAP = 16.0;
const float PATCH = 64.0;
const float SUNNY = 0.6;
/// The light white stands for in the pictures of the grass.
const float MOST = 2.6;
const vec3 STRAW = vec3(0.53, 0.56, 0.11);
/// Tufts are of a deeper green than the mat they stand in.
const vec3 DEEP = vec3(0.80, 0.90, 0.86);
/// How much of the sun and of the sky flowers show, thin petals glowing in the one and hardly blue from the other.
const vec2 BLOOMING = vec2(1.95, 0.85);
const vec3 DAISY = vec3(0.922, 0.863, 0.631);
const vec3 BUTTERCUP = vec3(0.939, 0.640, 0.010);
const vec3 POPPY = vec3(0.730, 0.042, 0.019);
const vec3 CLOVER = vec3(0.423, 0.138, 0.617);
/// How much lighter than the mean of its petals a posy is drawn from afar, where only the lit ones count.
const float LIT = 1.35;

struct Turf {
	/// What colour the ground is before the light, and how much of the sun and of the sky it gets.
	vec3 colour;
	float sun;
	float sky;
};

vec3 bloom_colour(float kind) {
	return kind < 0.42 ? DAISY : kind < 0.58 ? BUTTERCUP : kind < 0.68 ? POPPY : CLOVER;
}

/// Blades in the light are yellower than those in the shade.
vec3 blade_tint(vec2 light) {
	float l = SUNNY * light.x + (1.0 - SUNNY) * light.y;
	return mix(vec3(0.84, 0.97, 1.06), vec3(1.12, 1.02, 0.84), smoothstep(0.3, 1.7, l));
}

float dryness(float dry) {
	return clamp(dry * 1.5 - 0.45, 0.0, 1.0);
}

float grid_lines(vec2 p) {
	float u = p.x - grid_centre.x;
	float w = p.y - grid_centre.y;
	vec2 q = vec2((u - w) * 0.70710678, (u + w) * 0.70710678) + half_extent;
	vec2 small_d = abs(fract(q / small_size + 0.5) - 0.5) * small_size;
	vec2 big_d = abs(fract(q / big_size + 0.5) - 0.5) * big_size;
	vec2 fw = fwidth(q);
	vec2 small_l = 1.0 - smoothstep(fw * 0.5, fw * 1.5 + 0.04, small_d);
	vec2 big_l = 1.0 - smoothstep(fw * 0.5, fw * 1.5 + 0.12, big_d);
	float left = 1.0 - 0.07 * max(small_l.x, small_l.y) - 0.13 * max(big_l.x, big_l.y);
	return left * left;
}

/// Lays what grows on a patch over the ground, of whose colour `land` it is, where its own number is less than how much of it
/// grows there. `dot_size` is how many metres a pixel is wide.
void overgrow(vec4 tuft, float many, vec3 land, float dot_size, inout vec3 c, inout vec2 light) {
	if (tuft.a < 0.002) {
		return;
	}
	float cover = tuft.a * smoothstep(0.0, 0.14, many - tuft.b / tuft.a) * meadow_far;
	// they lie one over another by how common they are, not by which stands behind, so a little too much of their shade shows; and
	// from further off their tips and their feet run together, so they are drawn apart
	float lit = 0.07 + 0.95 * tuft.r / tuft.a * MOST;
	lit = max(mix(lit, 1.45 * lit - 0.18, smoothstep(0.05, 0.20, dot_size)), 0.05);
	light = mix(light, vec2(lit), cover);
	c = mix(c, mix(land * DEEP * blade_tint(vec2(lit)), STRAW, tuft.g / tuft.a), cover);
}

Turf turf(vec2 p) {
	vec2 on = (p - meadow_lo) / meadow_size;
	vec4 land = texture(meadow_colours, on);
	vec4 state = texture(meadow_state, on);
	float lush = land.a;
	// the picture was taken from where the camera stands, so it turns with it
	vec2 q = p;
	if (meadow_turn != 0.0) {
		float c = cos(meadow_turn);
		float s = sin(meadow_turn);
		q = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
	}
	vec4 nap = texture(meadow_nap, q / NAP);
	vec2 light = mix(nap.rg, nap.ba, smoothstep(0.15, 0.85, lush)) * MOST;
	vec3 c = land.rgb * blade_tint(light);
	if (meadow_far > 0.0) {
		vec2 patch = q / PATCH;
		float dot_size = length(vec2(dFdx(q.x), dFdy(q.x)));
		overgrow(texture(meadow_tufts, patch, -0.4), state.r, land.rgb, dot_size, c, light);
		overgrow(texture(meadow_stalks, patch, -0.4), state.g, land.rgb, dot_size, c, light);
		vec4 bloom = texture(meadow_blooms, patch, -0.7);
		if (bloom.a > 0.002) {
			float own = bloom.g / bloom.a;
			float there = smoothstep(0.0, 0.14, state.b - own) * meadow_far;
			// each posy still shows when it is a dot, but whole meadows do not turn the colour of their flowers from further off
			float afar = smoothstep(0.036, 0.09, dot_size);
			float cover = min(bloom.a * mix(1.5, mix(2.4, 1.1, smoothstep(0.28, 0.75, dot_size)), afar), 1.0) * there;
			c = mix(c, bloom_colour(state.a + 0.1 * (own - 0.5)), cover);
			light = mix(light, bloom.r / bloom.a * 1.8 * mix(1.0, LIT, afar) * BLOOMING, cover);
		}
	}
	if (grid_on) {
		c *= grid_lines(p);
	}
	return Turf(c, light.x, light.y);
}
