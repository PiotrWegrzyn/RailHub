#include "res://shaders/meadow.gdshaderinc"

/// How much of the sun upright blades take beside a flat and level surface, measured on the screen.
const float GRASSY = 0.53;

/// The meadow's colour at `p`, metres on the map, before the light, with the shade its blades throw on one another already
/// in it: for whatever runs out into the grass and is lit as one plain surface. `meadow.clothe(material)` tells the
/// material what grows where.
vec3 ground_colour(vec2 p) {
	Turf here = turf(p);
	return here.colour * mix(here.sky, here.sun * GRASSY, SUNNY);
}
