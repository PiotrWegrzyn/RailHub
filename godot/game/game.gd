extends Node3D
## The running game: opens a start, lets time pass and puts together the map, the building tools, the
## trains and the windows, each a scene of its own in a folder beside this file, if it is there yet.
##
##   godot --path godot res://game/game.tscn -- --start=poland-1968 --speed=3
##
## Off screen, for looking at a change: --shot=FILE.png takes a picture after --after=SECONDS and quits,
## --at=COL,ROW looks at a cell from --metres=N away, --months=N plays months first,
## --without=windows,trains leaves parts out and --quality=low draws as finely as that (res://quality.gd).
## --tool=track takes a building tool in hand (with --width=double for track), --clicks=X,Y;X,Y clicks with it at those
## points of the window one after another and --hover=X,Y rests the pointer there, and what the game says is printed.
## --new=poland begins a new game on that start map instead of opening a start, on squares unless --grid=hex, with --seed=N,
## --year=N and --cash=N if they are given.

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
	var wrong := "" if flags.has("opened") else _begin_new() if flags.has("new") else Core.open(_start_path())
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
	if flags.has("tool"):
		_use_tool()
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


## Makes a new game as the flags say and waits for it; returns what went wrong, or "".
func _begin_new() -> String:
	var settings := {"map": flags.new, "seed": int(flags.get("seed", "7")), "start_year": int(flags.get("year", "1850")), "grid": flags.get("grid", "square")}
	if flags.has("cash"):
		settings.cash = float(flags.cash)
	Core.begin(settings)
	while true:
		var told := Core.grow(200.0)
		if told.over or told.wrong != "":
			return told.wrong
	return ""


func _start_path() -> String:
	var asked: String = flags.get("start", "")
	if asked.is_empty():
		return Core.FIRST_START
	return asked if asked.contains("/") else Core.STARTS.path_join(asked + ".json")


## Off screen: uses a building tool as the flags say, the pointer moving and clicking as a player's would.
func _use_tool() -> void:
	var building: Node = parts.get("building")
	if building == null:
		return
	building.told.connect(func(message: String, ok: bool) -> void: print("%s %s" % ["ok:" if ok else "refused:", message]))
	building.station_glanced.connect(func(station: Vector2i) -> void: print("clicked the station of %s" % station))
	building.cell_picked.connect(func(cell: Vector2i) -> void: print("clicked the cell %s" % cell))
	await get_tree().create_timer(1.0).timeout
	var with := {}
	if flags.has("width"):
		with.width = flags.width
	if flags.tool == "bulldoze" and flags.has("only-track"):
		with.only = building.TRACKS_ONLY
	building.take(flags.tool, with)
	var spots := func(text: String) -> Array:
		var found := []
		for one: String in text.split(";", false):
			var both := one.split(",")
			found.append(Vector2(float(both[0]), float(both[1])))
		return found
	for at: Vector2 in spots.call(flags.get("clicks", "")):
		_point_at(at)
		await get_tree().create_timer(0.4).timeout
		for pressed: bool in [true, false]:
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.pressed = pressed
			click.position = at
			click.global_position = at
			Input.parse_input_event(click)
			await get_tree().process_frame
		await get_tree().create_timer(0.3).timeout
	for at: Vector2 in spots.call(flags.get("hover", "")):
		_point_at(at)


func _point_at(at: Vector2) -> void:
	var move := InputEventMouseMotion.new()
	move.position = at
	move.global_position = at
	Input.parse_input_event(move)


func _shoot() -> void:
	await get_tree().create_timer(float(flags.get("after", "1"))).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(flags.shot)
	get_tree().quit()
