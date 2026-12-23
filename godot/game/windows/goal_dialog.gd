## Tells the player that the target is reached, met or missed, that the cash went below nothing, or that
## the company went bankrupt, which leaves only the main menu or a save to load. It has to be read: Escape
## leaves it open.
extends "kit/window.gd"

var news: Dictionary = {}


func _init() -> void:
	stands = Stands.DIALOG
	wanted = Vector2(400, 0)
	escapes = false


func head() -> Dictionary:
	return {"title": news.get("title", ""), "icon": Icons.EXCLAMATION_TRIANGLE if news.get("bad", false) else Icons.TROPHY}


func build(ui: Rows) -> void:
	ui.text(news.get("text", ""), "", {"wrap": true})
	ui.space(4)
	var row := ui.row()
	if news.get("ends_game", false):
		row.button("Main menu", close, {"look": "Main"})
		row.button("Load a save", func() -> void:
			_read()
			close()
			stage.open("saves", {"tab": 1}))
	else:
		row.button("OK", close, {"look": "Main", "width": 90.0})


func _read() -> void:
	Answers.act("read_news")
	news = {}


## Closing the news of a bankruptcy leaves the game for the main menu.
func close() -> void:
	if is_processing() and news.get("ends_game", false):
		stage.left.emit()
	elif is_processing() and not news.is_empty():
		_read()
	super()


## Enter answers OK (stage.gd), but doesn't throw a player whose game is over out to the main menu.
func _unhandled_key_input(event: InputEvent) -> void:
	if news.get("ends_game", false) and event.keycode in stage.ENTER:
		get_viewport().set_input_as_handled()
