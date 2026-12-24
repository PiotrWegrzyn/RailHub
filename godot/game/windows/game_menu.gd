## The menu the last button of the bar opens, and Escape once it has nothing left to close: the saves,
## the sound, how finely the map is drawn and the way back to the main menu.
extends "kit/window.gd"

const SoundControls := preload("sound_controls.gd")
const PictureControls := preload("picture_controls.gd")


func _init() -> void:
	stands = Stands.MENU
	wanted = Vector2(300, 0)


func head() -> Dictionary:
	var bar: Dictionary = Answers.ask("bar")
	return {"title": "Menu", "icon": Icons.BARS, "subtitle": "%s, %s" % [bar.title, bar.goal.difficulty]}


func _lay() -> void:
	corner = Vector2(size.x - 12.0, 48.0)
	super()


func build(ui: Rows) -> void:
	_entry(ui, Icons.SAVE, "Save and load", "F5", func() -> void:
		stage.toggle("saves")
		close())
	ui.space(1)
	SoundControls.show(ui)
	ui.space(1)
	PictureControls.show(ui, stage.quality)
	ui.space(1)
	_entry(ui, Icons.HOME, "Main menu", "", func() -> void:
		stage.open("leave")
		close(), {"name": "leave"})
	ui.text("%d FPS" % Engine.get_frames_per_second(), "muted tiny", {"tip": "Frames drawn a second"})


func _entry(ui: Rows, icon: String, name_: String, key: String, action: Callable, o := {}) -> void:
	var row := ui.entry(false, action, o)
	row.pad(icon, 28.0)
	row.text(name_, "", {"fill": true})
	row.text(key, "muted")
