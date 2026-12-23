## The choice of how finely the picture is drawn (res://quality.gd), on one line.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Words := preload("kit/words.gd")

const TIP := "How finely the map is drawn. Windows and words stay as sharp as they are."
const TIPS := {
	"auto": "As finely as this computer keeps 60 frames a second at",
	"low": "Half the lines of the screen: the fastest",
	"medium": "Two thirds of the lines of the screen",
	"high": "Every line of the screen: the sharpest",
}


## Nothing while no map is drawn yet.
static func show(ui: Rows, quality: Quality) -> void:
	if quality == null:
		return
	var row := ui.row({"gap": 10})
	row.text("Picture", "", {"stand": "middle"})
	var now := Words.capital(quality.picked)
	if quality.picked == Quality.AUTO:
		now += ", %s now" % quality.level
	row.pick(now, ([Quality.AUTO] + Quality.LEVELS).map(func(level: String) -> Dictionary: return {"text": Words.capital(level), "value": level, "tip": TIPS[level]}),
		quality.picked, quality.pick, {"fill": true, "tip": TIP})
