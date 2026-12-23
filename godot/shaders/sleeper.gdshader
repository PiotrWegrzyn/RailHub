shader_type spatial;
render_mode specular_disabled;

/// A sleeper seen from close by: one of eight boards by its instance's own number, its edges uneven, and
/// the ballast's stones lying up its sides wherever they stand higher than the wood behind them.
/// INSTANCE_CUSTOM: the board, a number of its own, its shade, and whether two rails lie on it as usual.

uniform sampler2D wood : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D wood_relief : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D stones : filter_linear_mipmap, repeat_enable;
uniform float bed = 0.258;

const float SPAN = 4.0;
const float LOW = -0.045;
const float TALL = 0.105;

varying vec3 world;
varying vec3 facing;
varying vec3 along;
varying vec2 board;
varying float shade;
varying float side;

float hash11(float x) {
	return fract(sin(x * 91.345) * 47453.5453);
}

void vertex() {
	float own = INSTANCE_CUSTOM.y * 57.0;
	vec3 v = VERTEX;
	float ring = floor((v.x + 0.5) * 20.0 + 0.5);
	float edge = step(0.4, abs(v.z)) * sign(v.z);
	v.z += edge * (hash11(ring + own + edge * 7.0) - 0.55) * 0.09;
	v.y += step(-0.05, v.y) * (hash11(ring * 3.0 + own) - 0.6) * 0.010;
	v.x += step(0.49, abs(v.x)) * sign(v.x) * (hash11(own + v.z * 5.0) - 0.5) * 0.012;
	VERTEX = v;
	world = (MODEL_MATRIX * vec4(v, 1.0)).xyz;
	facing = normalize(mat3(MODEL_MATRIX) * (NORMAL / vec3(dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz), 1.0, dot(MODEL_MATRIX[2].xyz, MODEL_MATRIX[2].xyz))));
	along = normalize(MODEL_MATRIX[0].xyz);
	NORMAL = NORMAL;
	float row = floor(INSTANCE_CUSTOM.x * 8.0 + 0.01);
	float turn = step(0.5, INSTANCE_CUSTOM.y) * 2.0 - 1.0;
	board = vec2(v.x * turn + 0.5, (row + clamp(VERTEX.z * turn + 0.5, 0.03, 0.97)) / 8.0);
	shade = INSTANCE_CUSTOM.z * 2.0;
	side = 1.0 - smoothstep(0.5, 0.8, NORMAL.y);
}

void fragment() {
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec2 lean = eye.xz / max(eye.y, 0.2);
	float px = min(length(dFdx(world.xz)), length(dFdy(world.xz)));
	float close = 1.0 - smoothstep(0.022, 0.040, px);
	for (int i = 0; i < 5; i++) {
		float up = 0.012 * float(i);
		float h = bed + LOW + TALL * textureLod(stones, (world.xz + lean * up) / SPAN, 0.0).a;
		if (h * close + (bed + 0.012) * (1.0 - close) > world.y + up) {
			discard;
		}
	}
	vec3 c = texture(wood, board).rgb * vec3(0.80, 0.75, 0.69);
	vec3 r = texture(wood_relief, board).xyz * 2.0 - 1.0;
	vec3 across = normalize(cross(along, vec3(0.0, 1.0, 0.0)));
	vec3 n = normalize(facing);
	n = normalize(n + (along * r.x - across * r.y) * (1.0 - side));
	// a side narrower than a pixel would flicker between its own dark and the top's light
	n = normalize(mix(n, vec3(0.0, 1.0, 0.0), 0.55 * side * smoothstep(0.012, 0.028, px)));
	// the sawn ends are paler than the sides, dry and full of cracks
	float sawn = side * smoothstep(0.6, 0.9, abs(dot(normalize(facing), along)));
	c *= shade * mix(1.0, 0.78, side) * mix(1.0, 2.1, sawn);
	// dust and splinters of stone in the corner where the wood goes into the ballast
	float low = smoothstep(0.045, 0.0, world.y - bed - 0.012);
	c = mix(c, vec3(0.085, 0.072, 0.052), low * 0.55);
	ALBEDO = c;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	AO = mix(1.0, 0.65, low);
	ROUGHNESS = 1.0;
}
