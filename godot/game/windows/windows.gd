## The windows of a running game (../game.gd): the stage over its map, joined to its building tools.
extends "stage.gd"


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
