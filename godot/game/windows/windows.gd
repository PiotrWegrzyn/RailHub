## The windows of a running game (../game.gd): the stage over its map, joined to its building tools.
extends "stage.gd"

const Saves := preload("saves.gd")

## How often the game is asked whether something happened, in seconds.
const WATCHED_EVERY := 0.2

var _months := -1
var _since := 0.0
var _save_due := false


func _ready() -> void:
	get_window().content_scale_factor = DisplayServer.screen_get_scale(get_window().current_screen)
	super()
	furnish()
	Saves.kept = _keep
	if Saves.game == "":
		Saves.begin_game()
	_take_up(_flags().get("kept", {}))
	var tools: Variant = get_parent().get("parts").get("building") if get_parent().get("parts") is Dictionary else null
	if tools == null:
		return
	tool_taken.connect(tools.take)
	tools.tool_put_down.connect(put_down)
	tools.told.connect(func(message: String, ok: bool) -> void: tell(message, not ok))
	tools.station_picked.connect(func(cell: Vector2i) -> void: open("station", {"station": cell}))
	tools.cell_picked.connect(func(cell: Vector2i) -> void: open("cell", {"cell": cell}))


func _flags() -> Dictionary:
	return get_parent().get("flags") if get_parent().get("flags") is Dictionary else {}


## What a save keeps besides the game itself: where the map is looked at, from how close, and the cards at
## its edge.
func _keep() -> Dictionary:
	var found := {"notes": JSON.from_native(notes.notes)}
	var camera := _camera()
	if camera != null:
		found.view = [camera.target.x, camera.target.z, camera.span]
	return found


func _take_up(kept: Dictionary) -> void:
	var camera := _camera()
	if camera != null and kept.has("view"):
		camera.jump(Vector3(kept.view[0], 0.0, kept.view[1]), kept.view[2])
	if kept.has("notes"):
		notes.take_up(JSON.to_native(kept.notes))


func _process(delta: float) -> void:
	super(delta)
	_since += delta
	if _since >= WATCHED_EVERY:
		_since = 0.0
		_watch()


## Opens what the game waits for the player to see, puts up cards of what the month brought and keeps the
## game as each year begins, once its cards are picked.
func _watch() -> void:
	var now: Dictionary = Answers.ask("game")
	var news: Array = Answers.ask("bar").goal.news
	if not news.is_empty() and not is_open("goal"):
		open("goal", {"news": news[0]})
	elif news.is_empty() and now.waiting and Answers.ask("boards").choosing != null and not is_open("boards") and not is_open("leave"):
		open("boards")
	if _save_due and not now.waiting:
		_save_due = false
		var done := Saves.autosave()
		tell(done.message, not done.ok)
	if now.months == _months:
		return
	var first := _months < 0
	_months = now.months
	if first:
		return
	_save_due = _save_due or int(now.month) == 0
	for each in Answers.ask("headlines"):
		if not each.big:
			notes.add("news", each)
	if Answers.knows("month_changes"):
		var changed: Variant = Answers.ask("month_changes")
		if changed != null:
			notes.add("month", changed)
