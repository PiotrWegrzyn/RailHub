## The settings (settings.gd) over a running game, opened from its menu.
extends "kit/window.gd"

const Settings := preload("settings.gd")


func _init() -> void:
	wanted = Vector2(440, 0)


func head() -> Dictionary:
	return {"title": "Settings", "icon": Icons.COG}


func build(ui: Rows) -> void:
	Settings.show(ui, stage.quality)
