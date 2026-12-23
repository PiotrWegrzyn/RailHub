## The windows of a running game (../game.gd): the stage over its map, joined to its building tools.
extends "stage.gd"

## How often the game is asked whether something happened, in seconds.
const WATCHED_EVERY := 0.2

var _months := -1
var _since := 0.0


func _ready() -> void:
	get_window().content_scale_factor = DisplayServer.screen_get_scale(get_window().current_screen)
	super()
	furnish()
	var tools: Variant = get_parent().get("parts").get("building") if get_parent().get("parts") is Dictionary else null
	if tools == null:
		return
	tool_taken.connect(tools.take)
	tools.tool_put_down.connect(put_down)
	tools.told.connect(func(message: String, ok: bool) -> void: tell(message, not ok))
	tools.station_picked.connect(func(cell: Vector2i) -> void: open("station", {"station": cell}))
	tools.cell_picked.connect(func(cell: Vector2i) -> void: open("cell", {"cell": cell}))


func _process(delta: float) -> void:
	super(delta)
	_since += delta
	if _since >= WATCHED_EVERY:
		_since = 0.0
		_watch()


## Opens what the game waits for the player to see, and puts up cards of what the month brought.
func _watch() -> void:
	var news: Array = Answers.ask("bar").goal.news
	if not news.is_empty() and not is_open("goal"):
		open("goal", {"news": news[0]})
	elif news.is_empty() and Answers.ask("game").waiting and Answers.ask("boards").choosing != null and not is_open("boards") and not is_open("leave"):
		open("boards")
	var months: int = Answers.ask("versions").months
	if months == _months:
		return
	var first := _months < 0
	_months = months
	if first:
		return
	for each in Answers.ask("headlines"):
		if not each.big:
			notes.add("news", each)
	if Answers.knows("month_changes"):
		var changed: Variant = Answers.ask("month_changes")
		if changed != null:
			notes.add("month", changed)
