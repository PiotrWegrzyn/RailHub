## Asks before leaving the game for the main menu.
extends "kit/window.gd"


func _init() -> void:
	stands = Stands.DIALOG
	wanted = Vector2(420, 0)


func head() -> Dictionary:
	return {"title": "Leave this game?", "icon": Icons.HOME}


func build(ui: Rows) -> void:
	ui.text("Anything since your last save or autosave will be lost.", "", {"wrap": true})
	ui.space(4)
	var row := ui.row()
	row.button("Leave for the main menu", func() -> void:
		close()
		stage.left.emit(), {"look": "Danger"})
	row.button("Stay", close)
