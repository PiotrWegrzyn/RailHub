extends "window_hand.gd"
## Plays the tutorial as a player would, clicking whatever it frames and marks, and says step by step what it
## wanted, gave and told, or where it got stuck:
##
##   godot --path godot --resolution 2560x1600 --script $PWD/tools/godot/window_teach.gd -- \
##       --start=tutorial-2 --tutorial=14 --last=20 --at=11,21 [--out=DIR]
##
## The chapters begin at steps 0, 14, 21, 28, 36 and 40, on the starts tutorial-1, -2, -2, -2, -3 and -2.
## With --out it takes a picture of every step as it comes (t14.png) and once it is done (t14-done.png).

const Spotlight := preload("res://game/windows/kit/spotlight.gd")
const Progress := preload("res://game/windows/tutorial/progress.gd")
const BuyingLand := preload("res://game/windows/buying_land.gd")

## How many times it clicks at one step, and how many seconds it watches, before it gives up.
const TRIES := 60
const PATIENCE := 300.0

var _game: Node
var _began := Time.get_ticks_msec()


func _initialize() -> void:
	read_flags()
	_game = (load("res://game/game.tscn") as PackedScene).instantiate()
	root.add_child(_game)
	_play()


func _say(words: String) -> void:
	print("%6.1f  %s" % [(Time.get_ticks_msec() - _began) / 1000.0, words])


func _play() -> void:
	await rest(4.0)
	stage = _game.parts.windows
	var tools: Node = _game.parts.building
	tools.told.connect(func(message: String, ok: bool) -> void: _say("  %s: %s" % ["told" if ok else "REFUSED", message]))
	var last := int(flags.get("last", "99"))
	var shown := -1
	var tried := 0
	var watched := 0.0
	var over := false
	while not is_instance_valid(stage) or stage.guide != null and stage.guide.progress.step <= last:
		if not is_instance_valid(stage) or _game.parts.windows != stage:
			await _put_up_anew()
			continue
		var progress: Progress = stage.guide.progress
		if progress.step != shown:
			shown = progress.step
			tried = 0
			watched = 0.0
			over = false
			await rest(1.6)
			_say("%d %s, wants %s, marks %s, gives %s, cash %d" % [shown, progress.current().get("title", ""), Spotlight.wanted,
				stage.guide._pointers.marked.keys(), progress.given.get(shown, 0), stage.bar.told.cash])
			await _picture("t%02d" % shown)
		elif progress.done():
			if not over:
				over = true
				_say("  done. %s" % progress.told.get(progress.step, ""))
				await rest(0.4)
				await _picture("t%02d-done" % shown)
			if shown == last and progress.current().task == "":
				break
			await _go_on(progress)
		else:
			if await _act(progress):
				tried += 1
			else:
				watched += 1.0
			if tried > TRIES or watched > PATIENCE:
				_say("STUCK at %s, wants %s" % [progress.current().title, Spotlight.wanted])
				await _picture("stuck")
				break
	_say("The end")
	quit()


## Waits for the game to stand on its bigger map once land was bought.
func _put_up_anew() -> void:
	while root.get_children().any(func(one: Node) -> bool: return one is BuyingLand):
		await rest(0.5)
	stage = _game.parts.windows


func _picture(name_: String) -> void:
	if flags.has("out"):
		await shoot(name_)


## Closes what a step had the player look at, or presses Next.
func _go_on(progress: Progress) -> void:
	if progress.looking and not is_nan(progress.left):
		if stage.corner.lens != "":
			await _click_on("lens:" + stage.corner.lens)
		elif stage.bar.points_at_worth():
			await move(Vector2(500, 500))
		else:
			key(KEY_ESCAPE)
		await rest(0.4)
	elif is_nan(progress.left) or progress.current().task == "":
		await _click_on("next")
	else:
		await rest(0.5)


## Does the next thing the step wants: a framed button, a car dragged onto another, a marked cell of the map;
## says whether there was any, or only time to let go by.
func _act(progress: Progress) -> bool:
	var framed: Array = Spotlight.wanted.filter(func(name_: String) -> bool: return stage.guide._frames._shown.has(name_))
	if stage.guide._frames.drags and framed.size() == 2:
		await drag(Spotlight.piece(framed[0]).get_global_rect().get_center(), Spotlight.piece(framed[1]).get_global_rect().get_center())
		return true
	framed.erase("tool:" + stage.build.tool)
	if stage.is_open("shares"):
		framed.erase("shares")
	if stage.is_open("land"):
		key(KEY_ENTER)
		await rest(1.0)
	elif framed.has("worth"):
		await go_to(Spotlight.piece("worth"))
		await rest(0.5)
	elif not framed.is_empty():
		await _click_on(framed[0])
	elif not stage.guide._pointers.marked.is_empty() and not stage.is_open("trains"):
		var cells: Array = stage.guide._pointers.marked.keys()
		var begun: Variant = _game.parts.building.from
		var cell: Vector2i = cells[0] if begun == null or begun != cells[0] else cells[-1]
		if not stage.guide._pointers.in_sight(cell):
			stage.go_to(progress.steps.middle_of(cell))
			await rest(1.0)
		await move(stage.guide._pointers._at(cell))
		await rest(0.3)
		await click(MOUSE_BUTTON_RIGHT if progress.asked().task.contains("Right-click") else MOUSE_BUTTON_LEFT)
	else:
		if progress.steps.seen.get("speed", 0.0) == 0.0:
			key(KEY_SPACE)
		await rest(1.0)
		return false
	return true


func _click_on(name_: String) -> void:
	var piece: Control = Spotlight.piece(name_)
	if piece == null:
		await rest(0.3)
		return
	_say("  clicks %s" % name_)
	await go_to(piece)
	await click()
