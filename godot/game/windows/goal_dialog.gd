## Tells the player that the target is reached, met or missed, that the cash went below nothing, or that
## the company went bankrupt, which leaves only the main menu or a save to load.
extends "kit/window.gd"

var news: Dictionary = {}


func _init() -> void:
	stands = Stands.DIALOG
	wanted = Vector2(400, 0)


func head() -> Dictionary:
	return {"title": news.get("title", ""), "icon": Icons.EXCLAMATION_TRIANGLE if news.get("bad", false) else Icons.TROPHY}


func build(ui: Rows) -> void:
	ui.text(news.get("text", ""), "", {"wrap": true})
	ui.space(4)
	var row := ui.row()
	if news.get("ends_game", false):
		row.button("Main menu", _leave, {"look": "Main"})
		row.button("Load a save", func() -> void:
			_told()
			stage.open("saves", {"tab": 1}))
	else:
		row.button("OK", _told, {"look": "Main", "width": 90.0})


func _told() -> void:
	Answers.act("goal_news_read")
	news = {}
	close()


func _leave() -> void:
	close()
	stage.left.emit()


func close() -> void:
	if news.get("ends_game", false):
		stage.left.emit()
	elif not news.is_empty():
		Answers.act("goal_news_read")
	super()
