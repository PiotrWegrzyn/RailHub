## The button muting the game and the slider for its volume, on one line.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Icons := preload("kit/icons.gd")
const Sound := preload("kit/sound.gd")


static func show(ui: Rows) -> void:
	var row := ui.row({"gap": 10})
	var icon := Icons.VOLUME_OFF if Sound.muted or Sound.volume <= 0.0 else Icons.VOLUME_UP if Sound.volume >= 0.5 else Icons.VOLUME_DOWN
	row.button(icon, func() -> void: Sound.set_loudness(Sound.volume, not Sound.muted), {
		"look": "Wood", "on": not Sound.muted, "width": 38.0, "height": 30.0, "tip": "Sound on or off"})
	row.slider(roundf(Sound.volume * 100.0), 0.0, 100.0, func(to: float) -> void: Sound.set_loudness(to / 100.0, Sound.muted), {
		"off": Sound.muted, "tip": "How loud the game is"})
	row.text("%d%%" % roundi(Sound.volume * 100.0), "muted", {"width": 40.0, "text": "right"})
