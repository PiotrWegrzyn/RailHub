extends Node3D
## The running game: opens a start, lets time pass and puts together the map, the building tools, the
## trains and the windows, each a scene of its own in a folder beside this file, if it is there yet.
##
##   godot --path godot res://game/game.tscn -- --start=poland-1968 --speed=3
##
## Off screen, for looking at a change: --shot=FILE.png takes a picture after --after=SECONDS and quits,
## --at=COL,ROW looks at a cell from --metres=N away, --months=N plays months first,
## --without=windows,trains leaves parts out and --quality=low draws as finely as that (res://quality.gd).
## --small-squares=0.5 shows the small squares of a map of squares everywhere, so strongly.

const PARTS: Array[String] = ["map", "building", "trains", "windows"]
## The most a frame lets pass, so that after a stall the game goes on from where it stood.
const MOST_SECONDS_A_FRAME := 0.25

var parts := {}
var flags := {}
## How finely it is all drawn.
var quality := Quality.new()


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
	for arg in OS.get_cmdline_user_args():
		var both := arg.trim_prefix("--").split("=", true, 1)
		flags[both[0]] = both[1] if both.size() > 1 else ""
	# the menu opens the game itself
	var wrong := "" if flags.has("opened") else Core.open(_start_path())
	if not wrong.is_empty():
		push_error(wrong)
	if flags.has("months"):
		Core.play_months(int(flags.months))
	if flags.has("speed"):
		Core.act("speed", {"speed": int(flags.speed)})
		Core.act("pause", {"paused": false})
	_put_up()
	quality.picked = flags.get("quality", "high" if flags.has("shot") else "")
	add_child(quality)
	if flags.has("shot"):
		_shoot()


## Puts everything up anew around the game the core goes on with once its land has grown and every cell of it has
## moved. `more` are flags as above, such as where to look now.
func start_again(more: Dictionary) -> void:
	for part: String in parts:
		remove_child(parts[part])
		parts[part].free()
	parts.clear()
	flags.merge(more, true)
	_put_up()


func _put_up() -> void:
	var without: PackedStringArray = flags.get("without", "").split(",")
	for part in PARTS:
		if part in without:
			continue
		var path := "res://game/%s/%s.tscn" % [part, part]
		if ResourceLoader.exists(path):
			parts[part] = (load(path) as PackedScene).instantiate()
			add_child(parts[part])
	if parts.has("windows"):
		parts.windows.quality = quality


func _process(delta: float) -> void:
	Core.advance(minf(delta, MOST_SECONDS_A_FRAME))


func _start_path() -> String:
	var asked: String = flags.get("start", "")
	if asked.is_empty():
		return Core.FIRST_START
	return asked if asked.contains("/") else Core.STARTS.path_join(asked + ".json")


func _shoot() -> void:
	await get_tree().create_timer(float(flags.get("after", "1"))).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(flags.shot)
	get_tree().quit()
