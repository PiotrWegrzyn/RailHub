## How far the player has got through the tutorial (steps.gd): the step shown and what became of those
## before it. A step with nothing to do is done once read. A step done goes on to the next by itself, and
## the player can always go back to one behind. A step that stands on what earlier ones built (needs) asks
## for that again first if the player has taken it away since.
extends RefCounted

const Answers := preload("../answers.gd")
const Steps := preload("steps.gd")

var steps := Steps.new()
var step := 0
## The steps done and the last one begun.
var finished: Dictionary = {}
var begun := -1
## The step it starts at, the furthest back the player can go.
var start := 0
## The money each step gave and has not taken back, and what each told once it was done.
var given: Dictionary = {}
var told: Dictionary = {}
var closed := false
## For how many seconds the step has been shown, how many are left until it goes on by itself and of how
## many; none for a step that goes on only by a click.
var shown := 0.0
var left := NAN
var wait := 0.0
## Whether the player still looks at what the step had them open, whether the mouse on the window holds it
## there, and whether the step shown came by itself.
var looking := false
var held := false
var by_itself := false
## Whether trains stand at their stops for the player to finish setting up their schedule.
var standing := false
## The step whose work is gone and asked for again before the one shown, or -1.
var again := -1


static func all() -> Array:
	return Steps.book().steps


static func number_of(title: String) -> int:
	return all().find_custom(func(each: Dictionary) -> bool: return each.title == title)


## The chapter a step is in: {title, first, steps}
static func chapter_of(number: int) -> Dictionary:
	var first := 0
	for chapter: Dictionary in Steps.book().chapters:
		if number < first + int(chapter.steps):
			return {"title": chapter.title, "first": first, "steps": int(chapter.steps)}
		first += int(chapter.steps)
	return {}


## The place of a chapter's first step.
static func first_of(chapter: int) -> int:
	var first := 0
	for number in chapter:
		first += int(Steps.book().chapters[number].steps)
	return first


## The step shown, or nothing once the tutorial is over.
func current() -> Dictionary:
	return {} if closed or step >= all().size() else all()[step]


## The step whose task the player has to do now: the one shown, or one before it whose work is gone.
func asked() -> Dictionary:
	return current() if again < 0 or current().is_empty() else all()[again]


## The buttons to frame now: Done first while trains stand for their schedule.
func spots() -> Array:
	if asked().is_empty():
		return []
	return ["schedule_done"] if standing else steps.spots(asked().title)


## The only buttons that open something now, or null for all: once the tutorial is over or at a step that
## leaves the player free.
func works() -> Variant:
	return null if current().is_empty() or current().free else spots()


## Whether the step shown is done: read, or its task done once.
func done() -> bool:
	return not current().is_empty() and (current().task == "" or finished.has(step))


func ends_chapter() -> bool:
	return step + 1 == all().size() or chapter_of(step + 1) != chapter_of(step)


## Whether only time has to pass until the step goes on.
func counting() -> bool:
	return finished.has(step) and not looking and not is_nan(left)


## The first of the steps one stands on whose work is gone, or -1.
func _gone(from: Dictionary) -> int:
	for title: String in from.needs:
		var need := number_of(title)
		var before := _gone(all()[need])
		if before >= 0:
			return before
		if all()[need].task != "" and not steps.holds(title):
			return need
	return -1


## Begins the step shown, once, and notes whether its task is done; `passed` seconds later a step done that
## long goes on by itself. `trains_wait`: whether trains stand for their schedule to be set up.
func update(passed: float, trains_wait: bool) -> void:
	var now := current()
	if now.is_empty():
		return
	var begins := begun != step
	if begins:
		_begin(now)
	shown += passed
	if now.task == "":
		return
	if not finished.has(step):
		again = _gone(now)
		standing = now.runs and again < 0 and trains_wait
		if again >= 0 or not steps.done(now.title):
			return
		finished[step] = true
		var words := steps.told(now.title)
		if words != "":
			told[step] = words
		looking = now.looks != ""
		if not ends_chapter():
			_wait(Steps.book().done_seconds + _reading([words]), now, begins or looking)
		return
	if is_nan(left):
		return
	if looking:
		if steps.done(now.title):
			return
		looking = false
		_wait(Steps.book().done_seconds, now, true)
	if not held:
		left -= passed
	if left <= 0.0:
		_show(step + 1, true)


## Takes back what the steps skipped before this one gave, and gives what it has to give, as much as the
## player doesn't hold from it yet.
func _begin(now: Dictionary) -> void:
	for behind: int in given:
		if behind < step and not finished.has(behind) and given[behind] > 0.0:
			var back := minf(given[behind], maxf(Answers.ask("money").cash, 0.0))
			if back > 0.0 and Answers.act("tutorial_money", {"amount": -back}).ok:
				given[behind] -= back
	begun = step
	if finished.has(step):
		return
	var holds: float = given.get(step, 0.0)
	var more := steps.gift(now.title) - holds
	if more > 0.0 and Answers.act("tutorial_money", {"amount": more}).ok:
		given[step] = holds + more


static func _reading(texts: Array) -> float:
	var letters := 0
	for each: String in texts:
		letters += each.length()
	return letters / float(Steps.book().read_letters)


## Has the step go on by itself in so many seconds, or later if it may be `unread`, done without the player
## having to read what to do, and has not been shown long enough for that.
func _wait(seconds: float, now: Dictionary, unread: bool) -> void:
	if unread:
		seconds = maxf(seconds, _reading([now.title, now.task, told.get(step, "")] + now.text) - shown)
	left = seconds
	wait = seconds


func _show(number: int, alone := false) -> void:
	step = number
	by_itself = alone
	shown = 0.0
	left = NAN
	looking = false
	again = -1
	standing = false


## Goes on to the step on the supply cards as the new year's cards come, whichever step of their lesson
## before it is shown.
func cards_come() -> void:
	var first := number_of("Supply cards")
	if step < first:
		for before in range(step, first):
			finished[before] = true
		_show(first, true)


func next() -> void:
	if done():
		_show(step + 1)


## Goes on to the next step, done or not.
func skip() -> void:
	if not current().is_empty():
		_show(step + 1)


func can_go_back() -> bool:
	return not current().is_empty() and step > start


## Goes back to the step before, which then stays until the player goes on.
func back() -> void:
	if can_go_back():
		_show(step - 1)


## What a save keeps of it.
func kept() -> Dictionary:
	return {"step": step, "finished": finished.keys(), "begun": begun, "start": start, "closed": closed, "shown": shown,
		"left": null if is_nan(left) else left, "wait": wait, "looking": looking, "by_itself": by_itself,
		"moved": [steps.moved.x, steps.moved.y], "given": given.keys().map(func(number: int) -> Array: return [number, given[number]]),
		"told": told.keys().map(func(number: int) -> Array: return [number, told[number]])}


func take_up(from: Dictionary) -> void:
	step = int(from.step)
	start = int(from.start)
	begun = int(from.get("begun", -1))
	closed = from.get("closed", false)
	shown = from.get("shown", 0.0)
	left = NAN if from.get("left") == null else from.left
	wait = from.get("wait", 0.0)
	looking = from.get("looking", false)
	by_itself = from.get("by_itself", false)
	var moved: Array = from.get("moved", [0, 0])
	steps.move(Vector2i(int(moved[0]), int(moved[1])))
	for number in from.get("finished", []):
		finished[int(number)] = true
	for each in from.get("given", []):
		given[int(each[0])] = each[1]
	for each in from.get("told", []):
		told[int(each[0])] = each[1]
