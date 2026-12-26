/// How far inside an outline a spot of the plain lies, less than nothing outside of it. The outline is told by how far it reaches from a
/// spot within it, one 64th of a turn after another (MapFarms.around).

uniform vec2 heart = vec2(0.0);
uniform vec4 reaches[16];

float inside_of(vec2 spot) {
	const float MANY = 64.0;
	vec2 to = spot - heart;
	float turn = (atan(to.y, to.x) / 6.2831853 + 1.0) * MANY;
	int k = int(turn);
	float one = reaches[(k % 64) / 4][k % 4];
	float next = reaches[((k + 1) % 64) / 4][(k + 1) % 4];
	float edge = mix(one, next, fract(turn));
	// where the outline runs aslant, it is nearer than straight on from its middle
	float aslant = (next - one) * MANY / 6.2831853 / max(edge, 1.0);
	return (edge - length(to)) / sqrt(1.0 + aslant * aslant);
}
