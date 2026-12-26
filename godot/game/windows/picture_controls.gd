## The choice of how finely the map is drawn (res://quality.gd), each level with what it means.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Words := preload("kit/words.gd")

const MEANS := {
	"auto": "As sharp as runs smoothly on this computer",
	"low": "The fastest, but a little blurred",
	"medium": "In between",
	"high": "The sharpest",
}


## Greyed out while no map is drawn yet to pick for.
static func show(ui: Rows, quality: Quality) -> void:
	var picked := _kept() if quality == null else quality.picked
	var lines := ui.grid(2, {"gap": 8})
	for level: String in [Quality.AUTO] + Quality.LEVELS:
		lines.radio(Words.capital(level), level == picked, Callable() if quality == null else quality.pick.bind(level), {"off": quality == null})
		var now := ": %s now" % quality.level if level == Quality.AUTO and picked == level and quality != null else ""
		lines.text(MEANS[level] + now, "muted", {"fill": true, "stand": "middle"})
	ui.text("Only the map changes: windows and words stay sharp.", "muted small", {"wrap": true})


## What was picked the last time.
static func _kept() -> String:
	var file := ConfigFile.new()
	file.load(Quality.FILE)
	return file.get_value("picture", "level", Quality.AUTO)
