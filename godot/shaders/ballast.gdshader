shader_type spatial;
render_mode specular_disabled;

/// The track's ballast: a picture of a heap of broken stone laid over the bank by where it lies on the
/// map, so the banks of two tracks run into one. From close by the look goes in among the stones and
/// they shade each other; at its foot they thin out one by one over trodden earth into the grass.
/// UV: how far the middle of the nearest track is, and how thickly the stones lie.

#include "res://shaders/noise.gdshaderinc"
#include "res://shaders/meadow.gdshaderinc"

uniform sampler2D stones : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief_sharp : filter_nearest, repeat_enable;
uniform vec3 sun = vec3(0.0, 1.0, 0.0);

const float SPAN = 4.0;
const float LOW = -0.045;
const float TALL = 0.105;
const float RAIL = 0.7535;

varying vec3 world;
varying vec3 bank;
varying float lit;
varying float stony;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	bank = NORMAL;
}

void fragment() {
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec2 lean = eye.xz / max(eye.y, 0.2);
	vec2 p = world.xz;
	vec2 gx = dFdx(p);
	vec2 gy = dFdy(p);
	float fine = min(length(gx), length(gy));
	float close = 1.0 - smoothstep(0.022, 0.040, fine);
	float thick = UV.y;
	vec2 q = p;
	float rise = 0.0;
	if (close > 0.0 && thick > 0.02) {
		const float STEPS = 9.0;
		vec2 at = p + lean * (LOW + TALL);
		vec2 on = lean * (TALL / STEPS);
		float z = LOW + TALL;
		float before = 0.01;
		for (int i = 0; i < 10; i++) {
			float h = LOW + TALL * textureLod(stones, at / SPAN, 0.0).a;
			float gap = z - h;
			if (gap <= 0.0) {
				float back = -gap / (before - gap);
				at += on * back;
				z += TALL / STEPS * back;
				break;
			}
			before = gap;
			at -= on;
			z -= TALL / STEPS;
		}
		q = mix(p, at, close);
		rise = z;
	}
	// a little sharper than the picture's own steps, so the stones still read from afar
	vec4 stone = textureGrad(stones, q / SPAN, gx * 0.7 / SPAN, gy * 0.7 / SPAN);
	vec4 shape = textureGrad(relief, q / SPAN, gx * 0.7 / SPAN, gy * 0.7 / SPAN);
	// which stones lie here at all: each has a number of its own, and further out fewer of them count
	float wander = (vnoise(p * 1.1) - 0.5) * 0.5 + (vnoise(p * 5.0) - 0.5) * 0.35;
	float share = clamp(thick + wander * smoothstep(1.0, 0.75, thick) * smoothstep(0.0, 0.2, thick), 0.0, 1.0);
	float own = textureLod(relief_sharp, q / SPAN, 0.0).a;
	float one = step(1.02 - share, own);
	float many = smoothstep(0.3, 0.72, share + (hash21(floor(p * 11.0)) - 0.5) * 0.35);
	float lies = mix(many, one, close);
	// trodden and oily in the middle, brown with rust along the rails, and never quite the same twice
	float off = UV.x;
	float middle = 1.0 - smoothstep(0.75, 1.65, off);
	float rusty = exp(-pow((off - RAIL) / 0.20, 2.0));
	// from afar many stones share a pixel: what is left of their light and dark is drawn stronger instead
	float strong = mix(1.0 + 2.2 * smoothstep(0.03, 0.11, fine), 0.85, close);
	const vec3 MEAN = vec3(0.138, 0.117, 0.087);
	vec3 same = MEAN * dot(stone.rgb, vec3(1.0)) / dot(MEAN, vec3(1.0));
	vec3 c = max(mix(MEAN, mix(same, stone.rgb, mix(0.35, 1.0, close)), strong), vec3(0.03)) * vec3(0.97, 0.91, 0.80);
	// and paler from afar, where only light and dark tell one sleeper from the next
	vec3 trodden = mix(vec3(0.60, 0.545, 0.48), vec3(0.88, 0.81, 0.72), smoothstep(0.035, 0.10, fine));
	c *= mix(vec3(1.0), trodden, middle);
	c *= mix(vec3(1.0), vec3(1.0, 0.84, 0.70), rusty * 0.7);
	float slow = fbm(p * 0.33);
	c *= 0.84 + 0.34 * slow;
	Turf grass = turf(p);
	vec3 earth = vec3(0.150, 0.112, 0.062) * (0.8 + 0.4 * vnoise(p * 7.0));
	float bare = smoothstep(0.12, 0.62, share + (vnoise(p * 3.1 + 7.0) - 0.5) * 0.5);
	vec3 below = mix(grass.colour, earth, bare * 0.85);
	below *= 1.0 - 0.25 * share;
	ALBEDO = mix(below, c, lies);
	vec3 n = normalize(bank + vec3(shape.x * 2.0 - 1.0, 0.0, shape.y * 2.0 - 1.0) * lies * mix(0.55, 0.9, close));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float seen = mix(mix(grass.sky, 1.0, bare * 0.85), min(shape.b * 1.45, 1.0), lies);
	AO = seen;
	AO_LIGHT_AFFECT = 0.0;
	ROUGHNESS = 1.0;
	// how much of the sun the stones before it let through
	float through = 0.78;
	if (close > 0.0 && lies > 0.0) {
		vec2 way = sun.xz / max(sun.y, 0.2);
		float shade = 0.0;
		for (int i = 1; i <= 5; i++) {
			float up = 0.0085 * float(i);
			float h = LOW + TALL * textureLod(stones, (q + way * up) / SPAN, 0.0).a;
			shade = max(shade, smoothstep(0.0, 0.007, h - rise - up));
		}
		through = mix(through, 1.0 - 0.85 * shade, close);
	}
	lit = mix(mix(grass.sun, 1.0, bare * 0.85), through, lies);
	stony = lies;
}

void light() {
	// the ground takes its light wrapped round as in its own shader, the stones take it straight
	float straight = dot(NORMAL, LIGHT);
	float falls = mix(max(straight + 1.0, 0.0) * 0.25, max(straight, 0.0), stony);
	DIFFUSE_LIGHT += falls * ATTENUATION * lit * LIGHT_COLOR / PI;
}
