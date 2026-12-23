## The tutorial's window (progress.gd): the step shown, what it explains and what to do. A step done goes on
## by itself, a bar on Next running out until then, and the arrow beside it goes back. What to click is
## framed on the screen (frames.gd) and marked on the map (pointers.gd). It has no cross: it stays until the
## tutorial is over.
extends "../kit/window.gd"

const Progress := preload("progress.gd")

const WIDE := 300.0
const MARGIN := 14.0
const GAP := 8.0
const NEXT_WIDTH := 118.0
const STANDING := "Trains wait at their stops while you set up their schedule. Press Done or close the window."
const GONE := "Something this step needs is gone. Put it back first:"

## Where it stands: in the column along the right edge, along the left one, beside the buttons over the
## minimap, or over the foot of the list at the left of a window covering the map.
enum Place { RIGHT, LEFT, BESIDE, BOTTOM_LEFT }

var progress: Progress
var where := Place.RIGHT:
	set(to):
		if to != where:
			where = to
			_moved = Vector2.ZERO
			_was_moved = false


func _init() -> void:
	stands = Stands.FREE
	wanted = Vector2(WIDE, 0)
	closes = false


func head() -> Dictionary:
	var chapter: Dictionary = Progress.chapter_of(progress.step)
	return {"title": "Tutorial", "icon": Icons.GRADUATION_CAP, "subtitle": "%s, %d of %d" % [chapter.title, progress.step - chapter.first + 1, chapter.steps]}


func place(screen: Vector2, box: Vector2) -> Vector2:
	var top: float = stage.under_bar()
	match where:
		Place.LEFT: return Vector2(MARGIN, top)
		Place.BESIDE: return Vector2(stage.corner.left() - GAP - box.x, top)
		Place.BOTTOM_LEFT: return Vector2(MARGIN, screen.y - MARGIN - box.y)
	return Vector2(screen.x - MARGIN - box.x, top)


func build(ui: Rows) -> void:
	var step: Dictionary = progress.current()
	if step.is_empty():
		return
	ui.text(step.title, "bold", {"size": 18, "wrap": true})
	for paragraph: String in step.text:
		ui.text(paragraph, "", {"wrap": true})
	_task(ui, step)
	var told: String = progress.told.get(progress.step, "")
	if told != "":
		ui.text(told, "", {"wrap": true})


func _task(ui: Rows, step: Dictionary) -> void:
	var asked: Dictionary = progress.asked()
	if not is_same(asked, step):
		ui.text(GONE, "", {"wrap": true})
		_marked(ui, Icons.HAND_POINT_RIGHT, asked.task, "bronze")
	elif step.task == "":
		pass
	elif progress.done():
		_marked(ui, Icons.CHECK, step.task, "gain")
		if progress.looking and not is_nan(progress.left):
			ui.text("Have a good look. The tutorial goes on when you %s." % step.looks, "muted", {"wrap": true})
	else:
		_marked(ui, Icons.HAND_POINT_RIGHT, STANDING if progress.standing else step.task, "bronze")


static func _marked(ui: Rows, icon: String, words: String, style: String) -> void:
	var line := ui.row({"gap": 8})
	line.text(icon, style, {"stand": "top"})
	line.text(words, style + " bold", {"wrap": true, "fill": true})


func foot(ui: Rows) -> void:
	if progress.current().is_empty():
		return
	ui.space(4)
	var line := ui.row({"gap": 6})
	if progress.can_go_back():
		line.button(Icons.ARROW_LEFT, progress.back, {"tip": "Back to the step before", "width": 40.0})
	if not progress.done():
		line.button("Skip this step", progress.skip)
		return
	var last: bool = progress.step + 1 == Progress.all().size()
	var ends: bool = progress.ends_chapter()
	var next := line.button("Finish" if last else "Next chapter" if ends else "Next  %s" % Icons.ARROW_RIGHT, _stop if last else progress.next,
		{"look": "Main", "width": NEXT_WIDTH, "name": "next"})
	if next.get_child_count() == 0:
		next.add_child(RunningOut.new())
	(next.get_child(0) as RunningOut).progress = progress
	if ends and not last:
		line.button("Stop here", _stop)


func _stop() -> void:
	progress.closed = true


func _process(delta: float) -> void:
	super(delta)
	progress.held = rect().has_point(stage.mouse())


## A bar along the foot of Next running out until the step goes on by itself.
class RunningOut extends Control:
	const INSET := 9.0

	var progress: Progress

	func _init() -> void:
		mouse_filter = MOUSE_FILTER_IGNORE
		set_anchors_and_offsets_preset(PRESET_FULL_RECT)

	func _process(_delta: float) -> void:
		queue_redraw()

	func _draw() -> void:
		if progress.looking or is_nan(progress.left):
			return
		var wide := (size.x - 2.0 * INSET) * clampf(progress.left / progress.wait, 0.0, 1.0)
		draw_style_box(Look.flat(Color(Palette.BONE, 0.85), 1.5, Palette.CLEAR, 0, Vector2.ZERO), Rect2(INSET, size.y - 7.0, wide, 3.0))
