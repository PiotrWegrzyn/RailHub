/// Pictures of small things with their shade (studio.gd), one instance each. A picture stands upright through the
/// foot of its thing, and what of it lies nearer to the viewer than that lies on the ground.
/// MODEL_MATRIX holds no turn: its first column is how far the picture reaches left, right and up, its second how
/// far down, in metres, and how much further off it lies for every metre to the right, as a long thing across the view
/// does. INSTANCE_CUSTOM: where on the sheet it is.

uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
uniform float bright = 2.0;
/// The way across the picture and the way over the ground to the viewer, and how much of a metre up and of one
/// towards the viewer shows.
uniform vec3 across;
uniform vec3 nearer;
uniform vec2 shows;

/// Where a corner of the picture is from the camera, and in `spot` on the sheet.
vec3 stood(mat4 model, mat4 view, vec2 corner, vec4 on_sheet, out vec2 spot) {
	vec3 reach = model[0].xyz;
	float down = model[1].x;
	float x = mix(-reach.x, reach.y, corner.x);
	float y = corner.y > 0.0 ? corner.y * reach.z : corner.y * down;
	vec3 at = model[3].xyz + across * x;
	at += y > 0.0 ? vec3(0.0, y / shows.x, 0.0) : nearer * (-y / shows.y);
	spot = on_sheet.xy + on_sheet.zw * vec2(corner.x, (reach.z - y) / (reach.z + down));
	return (view * vec4(at, 1.0)).xyz - vec3(0.0, 0.0, model[1].y * x);
}
