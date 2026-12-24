shader_type canvas_item;
render_mode unshaded, skip_vertex_transform;

/// A wash over the cells of the map, one instance to a cell in their order. It is thin, so that what
/// stands there shows, and only towards a cell of another colour does it grow stronger, into a line along
/// their edge: cells coloured alike run together. A cell can have an edge of its own colour.

/// The colour of every cell, and in as many rows again below those of their edges.
uniform sampler2D tints : filter_nearest;
/// The cell across each edge of every cell, the edges of a row of cells one under the other; -1 for none.
uniform sampler2D beside : filter_nearest;
/// How high the ground stands at each corner of every cell and in its middle, one beside the other, and how many
/// points of the window up a metre of it shows.
uniform sampler2D ups : filter_nearest;
uniform float rise;
uniform int cols;
uniform int rows;
uniform int sides;
/// Round a cell from its middle, and how wide it is, in metres.
uniform vec2 corners[8];
uniform float cell;

/// How strong the wash is, in shares of the colour's own: from close by and from afar, where a cell is so
/// many pixels wide; and at most by an edge, over how much of a cell in from it.
const float NEAR = 0.42;
const float FAR = 0.75;
const vec2 FAR_CELLS = vec2(40.0, 220.0);
const float GLOW = 1.1;
const float GLOW_REACH = 0.3;
/// How dense the line is, how much paler than the wash, how many pixels wide and in shares of a cell, and
/// how many times as wide round a cell with an edge of its own.
const float LINE = 0.9;
const float LINE_PALER = 0.3;
const float LINE_PIXELS = 2.5;
const vec2 LINE_WIDTHS = vec2(0.008, 0.06);
const float EDGED = 1.6;

varying flat vec4 tint;
varying flat vec4 edge;
varying flat float apart[8];
varying vec2 at;

vec4 colour_of(int one, int below) {
	return one < 0 ? vec4(0.0) : texelFetch(tints, ivec2(one % cols, one / cols + below), 0);
}

void vertex() {
	tint = colour_of(INSTANCE_ID, 0);
	edge = colour_of(INSTANCE_ID, rows);
	at = VERTEX;
	for (int k = 0; k < sides; k++) {
		int other = int(round(texelFetch(beside, ivec2(INSTANCE_ID % cols, (INSTANCE_ID / cols) * sides + k), 0).r));
		vec4 its = colour_of(other, 0);
		apart[k] = edge != colour_of(other, rows) ? 1.0 : clamp(distance(tint.rgb * sign(tint.a), its.rgb * sign(its.a)) * 4.0, 0.0, 1.0);
	}
	float up = texelFetch(ups, ivec2((INSTANCE_ID % cols) * (sides + 1) + VERTEX_ID, INSTANCE_ID / cols), 0).r;
	VERTEX = tint.a == 0.0 ? vec2(0.0) : (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy - vec2(0.0, up * rise);
}

void fragment() {
	vec2 right = dFdx(at) / cell;
	vec2 down = dFdy(at) / cell;
	float pixel = length(right);
	float wide = (edge.a > 0.0 ? EDGED : 1.0) * clamp(LINE_PIXELS * pixel, LINE_WIDTHS.x, LINE_WIDTHS.y) / pixel;
	float glow = 0.0;
	float line = 0.0;
	for (int k = 0; k < sides; k++) {
		vec2 along = corners[(k + 1) % sides] - corners[k];
		vec2 inward = normalize(vec2(-along.y, along.x));
		inward *= -sign(dot(corners[k], inward));
		float gap = max(dot(at - corners[k], inward) / cell, 0.0);
		float near = max(1.0 - gap / GLOW_REACH, 0.0);
		glow = max(glow, apart[k] * near * near);
		float pixels = gap / length(vec2(dot(right, inward), dot(down, inward)));
		line = max(line, apart[k] * (1.0 - smoothstep(wide - 0.5, wide + 0.5, pixels)));
	}
	line *= LINE;
	vec3 bound = edge.a > 0.0 ? edge.rgb : mix(tint.rgb, vec3(1.0), LINE_PALER);
	float wash = tint.a * max(mix(FAR, NEAR, smoothstep(FAR_CELLS.x, FAR_CELLS.y, 1.0 / pixel)), glow * GLOW);
	COLOR = vec4(mix(mix(tint.rgb, edge.rgb, glow * edge.a), bound, line), mix(wash, 1.0, line));
}
