class_name TrainsOnMap
extends Node3D
## The trains running on the map, every engine, tender and car as its look-trial model or, where there is
## none yet, as a plain box of its length with its name, and the signals beside the track. The core says
## each frame where everything stands ("trains_drawn"); nothing here moves a train.

const TOP := preload("res://track.gd").TOP
const Trial := preload("res://trains.gd")
const Sound := preload("res://game/windows/kit/sound.gd")
## How far past the picture trains are asked for, in metres, for their shades and smoke to reach into it.
const AHEAD := 20.0
## How big a puff of smoke is at first and at last, from its middle to its edge in metres, as in the old game, and
## how big the biggest has to be on the screen, in points, for smoke to show at all.
const PUFF := Vector2(0.67, 2.47)
const LEAST_PUFF := 0.5
const THICK := 0.9
## How high over the plain a train is pointed at, in metres, and how many pixels beside it still count.
const POINTED_UP := 2.0
const SLACK := 4.0
## From how many metres of map in the picture trains are heard in full, and from how many at their
## quietest, which is so loud against that.
const NEAR := 170.0
const FAR := 8000.0
const QUIETEST := 0.25

var signals := SignalsOnMap.new()
## The train the camera stays with, for looking at one off screen: --follow=ID.
var followed := ""
## Whether nothing of them is heard, as behind the main menu: --quiet.
var quiet := false
var _looks: Array[TrainLook] = []
var _middles := PackedFloat32Array()
var _turned_round := PackedInt32Array()
var _shown := []
var _edge := ShaderMaterial.new()
var _box_edge := ShaderMaterial.new()
var _smoke := MultiMesh.new()
var _puffs := MultiMeshInstance3D.new()


func _ready() -> void:
	add_child(signals)
	var flags: Variant = get_parent().get("flags")
	if flags != null:
		followed = flags.get("follow", "")
		quiet = flags.has("quiet")
	for paint: ShaderMaterial in [_edge, _box_edge]:
		paint.shader = preload("res://game/trains/edge.gdshader")
	_box_edge.set_shader_parameter("cornered", true)
	_smoke.transform_format = MultiMesh.TRANSFORM_3D
	_smoke.use_colors = true
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0, 2.0)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://game/trains/smoke.gdshader")
	quad.material = mat
	_smoke.mesh = quad
	_puffs.multimesh = _smoke
	_puffs.custom_aabb = TrainLook.EVERYWHERE
	_puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_puffs)
	_make_looks()


## The train under a point of the window, by its id, or null.
func train_at(pixel: Vector2) -> Variant:
	var camera := get_viewport().get_camera_3d()
	var at := _over(camera, pixel, POINTED_UP)
	return Core.ask("train_at", {"x": at.x, "y": at.z, "slack": SLACK * camera.size / get_viewport().get_visible_rect().size.y})


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	if not followed.is_empty() and camera is GameView:
		var place: Variant = Core.ask("train_place", {"train": followed})
		if place != null:
			camera.jump(Vector3(place[0], 0.0, place[1]), camera.span)
	var dots := _dots(camera)
	var seen := _seen(camera)
	var drawn: Variant = Core.ask("trains_drawn", {
		"x": seen.position.x, "y": seen.position.y, "width": seen.size.x, "height": seen.size.y,
		"turned": _turned(camera), "middles": _middles, "turned_round": _turned_round,
	})
	if drawn == null:
		return
	if drawn.known > _looks.size():
		_make_looks()
	_draw_edges(dots)
	var now := {}
	for i in drawn.looks.size():
		var look := _looks[drawn.looks[i]]
		look.stand(drawn.at[i], dots)
		now[look] = true
	for look: TrainLook in _shown:
		if not now.has(look):
			look.visible = false
	_shown = now.keys()
	_puff(drawn, camera)
	if not quiet:
		_sound(camera)
	signals.look(dots)


func _make_looks() -> void:
	for about: Dictionary in Core.ask("train_looks", {"from": _looks.size()}):
		var look := TrainLook.new(about, _edge, _box_edge)
		look.visible = false
		_looks.append(look)
		_middles.append(look.middle)
		_turned_round.append(int(look.turned_round))
		add_child(look)


## Makes the line round trains a pixel wide where a metre is so many.
func _draw_edges(dots: float) -> void:
	for paint: ShaderMaterial in [_edge, _box_edge]:
		paint.set_shader_parameter("wide", 1.0 / dots)


## Lays each engine's smoke back over the way it runs, a puff for every so many metres it has gone.
func _puff(drawn: Dictionary, camera: Camera3D) -> void:
	_puffs.visible = PUFF.y * get_viewport().get_visible_rect().size.y / camera.size >= LEAST_PUFF
	if not _puffs.visible:
		return
	var buffer := PackedFloat32Array()
	for i in drawn.engines.size():
		var look := _looks[drawn.engines[i]]
		var chimney: Variant = look.chimney
		if chimney == null:
			continue
		var f: PackedFloat32Array = drawn.fronts.slice(7 * i, 7 * i + 7)
		var along := Vector3(f[3], f[4], f[5])
		var mouth: Vector3 = Vector3(f[0], f[1] + TOP + chimney.y, f[2]) + along * (chimney.x - look.middle)
		var phase := fposmod(f[6] / Trial.PUFF_EVERY, 1.0)
		for k in Trial.PUFFS:
			var age := (k + phase) / Trial.PUFFS
			var at: Vector3 = mouth - along * age * Trial.DRIFT + Vector3.UP * age * Trial.RISE
			var size := lerpf(PUFF.x, PUFF.y, age)
			buffer.append_array([
				size, 0.0, 0.0, at.x, 0.0, size, 0.0, at.y, 0.0, 0.0, size, at.z,
				age, float((k * 7 + i * 3) % 11) / 11.0, 0.0, THICK * (1.0 - age),
			])
	var count := buffer.size() / 16
	if _smoke.instance_count < count:
		_smoke.instance_count = count + 40
	_smoke.visible_instance_count = count
	buffer.resize(_smoke.instance_count * 16)
	if not buffer.is_empty():
		_smoke.buffer = buffer


## Has the trains setting off and paid heard from where they stand, quieter the further away the map is.
func _sound(camera: Camera3D) -> void:
	var away := clampf(inverse_lerp(log(NEAR), log(FAR), log(camera.size)), 0.0, 1.0)
	for one: Dictionary in Core.ask("train_sounds"):
		Sound.play(one.sound, lerpf(1.0, QUIETEST, away), camera.unproject_position(Vector3(one.x, 0.0, one.y)))


## How many dots of the screen a metre is.
static func _dots(camera: Camera3D) -> float:
	return camera.get_viewport().get_texture().get_height() / camera.size


static func _over(camera: Camera3D, pixel: Vector2, up: float) -> Vector3:
	var from := camera.project_ray_origin(pixel)
	var way := camera.project_ray_normal(pixel)
	return from - way * ((from.y - up) / way.y)


## How far the picture's right side is turned from the east.
static func _turned(camera: Camera3D) -> float:
	return atan2(camera.global_basis.x.z, camera.global_basis.x.x)


## What of the ground is in the picture, along its right side and down it.
static func _seen(camera: Camera3D) -> Rect2:
	var size := camera.get_viewport().get_visible_rect().size
	var turned := _turned(camera)
	var found := Rect2()
	for i in 4:
		var at := _over(camera, Vector2(size.x * (i % 2), size.y * (i / 2)), 0.0)
		var spot := Vector2(at.x, at.z).rotated(-turned)
		found = Rect2(spot, Vector2.ZERO) if i == 0 else found.expand(spot)
	return found.grow(AHEAD)
