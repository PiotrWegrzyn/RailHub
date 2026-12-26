## What the player sets for the program rather than in a game, the same in the main menu and over a game: how loud
## it is and how finely it draws the map.
extends RefCounted

const Rows := preload("kit/rows.gd")
const SoundControls := preload("sound_controls.gd")
const PictureControls := preload("picture_controls.gd")


static func show(ui: Rows, quality: Quality) -> void:
	ui.section("Sound")
	SoundControls.show(ui)
	ui.space(4)
	ui.section("Picture quality")
	PictureControls.show(ui, quality)
