class_name Cards
extends RefCounted
## Pictures of trees that stand on upright sheets: the look trial's own (textures/trees.webp), and spruces
## photographed as the game starts from where the map is seen.

const CARD: Shader = preload("res://game/map/card.gdshader")
const SPRUCES: Array[String] = ["spruce_1", "spruce_2"]
const DOTS_WIDE := 512

## By name: where it is on its sheet and how it stands, in metres from its foot.
var kinds := {}
var leaves := ShaderMaterial.new()
var needles := ShaderMaterial.new()
## For a mesh of trees that stands on its own rather than in a multimesh.
var orchard: ShaderMaterial


func _init() -> void:
	kinds = JSON.parse_string(FileAccess.get_file_as_string("res://models/trees.json"))
	for one: ShaderMaterial in [leaves, needles]:
		one.shader = CARD
		one.set_shader_parameter("sun", MapLook.sun_way())
	leaves.set_shader_parameter("picture", load("res://textures/trees.webp"))
	orchard = leaves.duplicate()
	orchard.set_shader_parameter("told", false)


## Photographs the spruces, one beside the other on a sheet of their own, in `scene`.
func photograph(scene: Node) -> void:
	var wide := DOTS_WIDE * SPRUCES.size()
	var room := SubViewport.new()
	room.size = Vector2i(wide, DOTS_WIDE)
	room.transparent_bg = true
	room.own_world_3d = true
	room.msaa_3d = Viewport.MSAA_4X
	room.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	scene.add_child(room)
	var env := MapLook.environment()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	env.adjustment_enabled = false
	env.glow_enabled = false
	var world := WorldEnvironment.new()
	world.environment = env
	room.add_child(world)
	var sun := MapLook.sunlight()
	sun.directional_shadow_max_distance = 200.0
	room.add_child(sun)
	const SPAN := 14.0
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = SPAN
	cam.far = 200.0
	room.add_child(cam)
	cam.basis = MapLook.view_basis()
	var right := cam.basis.x
	# the middle of the picture, so that a tree's foot stands near its lower edge
	var foot := 0.42 * SPAN
	cam.position = cam.basis.z * 90.0 + cam.basis.y * foot
	for k in SPRUCES.size():
		var tree := MeshInstance3D.new()
		tree.mesh = Models.mesh(SPRUCES[k])
		tree.position = right * SPAN * (k - (SPRUCES.size() - 1) / 2.0)
		room.add_child(tree)
		var tall := SPAN / cos(GameView.PITCH)
		var low := (foot - SPAN / 2.0) / cos(GameView.PITCH)
		kinds[SPRUCES[k]] = {
			"left": -SPAN / 2.0, "right": SPAN / 2.0, "low": low, "high": low + tall, "before": 0.0, "wide": 5.0, "tall": 10.0,
			"place": [float(k) / SPRUCES.size(), 0.0, 1.0 / SPRUCES.size(), 1.0],
		}
	cam.current = true
	for i in 3:
		await RenderingServer.frame_post_draw
	var image := room.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps()
	needles.set_shader_parameter("picture", ImageTexture.create_from_image(image))
	# they are lit already, where the others' pictures are of leaves alone
	needles.set_shader_parameter("light", 1.35)
	needles.set_shader_parameter("fresh", 1.1)
	room.queue_free()


## How a sheet stands with a tree's foot at `at`, `s` times as big as its picture says.
func stands(kind: String, s: float, at: Vector3) -> Transform3D:
	var seen: Dictionary = kinds[kind]
	var from := Vector3(seen.left, seen.low, seen.before)
	var turn := Basis(Vector3.UP, GameView.YAW)
	var frame := turn * Basis(Vector3.RIGHT * (float(seen.right) - from.x) * s, Vector3.UP * (float(seen.high) - from.y) * s, Vector3.BACK)
	return Transform3D(frame, at + turn * from * s)


## How wide and how high a tree's crown is, `s` times as big as its picture says.
func crown(kind: String, s: float) -> Vector2:
	var seen: Dictionary = kinds[kind]
	return Vector2(seen.wide, seen.tall) * s


static func sheet() -> ArrayMesh:
	return patch([])


## A mesh of many trees standing together, each {"kind", "s", "at", "tint"}; none for one bare sheet.
static func patch(trees: Array, cards: Cards = null) -> ArrayMesh:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var index := PackedInt32Array()
	const FRAME: Array[Vector2] = [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	for n in maxi(trees.size(), 1):
		var where := Transform3D.IDENTITY
		var place := [0.0, 0.0, 1.0, 1.0]
		var tint := Color.WHITE
		if not trees.is_empty():
			where = cards.stands(trees[n].kind, trees[n].s, trees[n].at)
			place = cards.kinds[trees[n].kind].place
			tint = trees[n].tint
		var first := verts.size()
		for q in FRAME:
			verts.append(where * Vector3(q.x, q.y, 0))
			uvs.append(Vector2(place[0] + q.x * place[2], place[1] + (1.0 - q.y) * place[3]))
			colours.append(tint)
		index.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	var up := PackedVector3Array()
	up.resize(verts.size())
	up.fill(Vector3.UP)
	return MapLand._mesh(verts, up, uvs, index, colours)
