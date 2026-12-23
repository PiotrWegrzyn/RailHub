extends SceneTree
## A hand on the mouse and the keys of the running program, for the scripts that play it off the screen
## (window_play.gd, window_teach.gd).

## Where the mouse is.
var at := Vector2(700.0, 60.0)
## The flags given after `--`.
var flags := {}
## What holds the windows now (game/windows/stage.gd): its tips are told where the mouse is.
var stage: Node


func read_flags() -> void:
	for arg in OS.get_cmdline_user_args():
		var both := arg.trim_prefix("--").split("=", true, 1)
		flags[both[0]] = both[1] if both.size() > 1 else ""


func rest(seconds: float) -> void:
	await create_timer(seconds).timeout


func move(to: Vector2, held := 0) -> void:
	var moved := InputEventMouseMotion.new()
	moved.position = to
	moved.relative = to - at
	moved.button_mask = held
	at = to
	root.push_input(moved, true)
	if is_instance_valid(stage):
		stage.point(at)
	await rest(0.1)


func button(which: MouseButton, down: bool, twice := false) -> void:
	var press := InputEventMouseButton.new()
	press.button_index = which
	press.position = at
	press.pressed = down
	press.double_click = twice and down
	press.factor = 1.0
	press.button_mask = MOUSE_BUTTON_MASK_LEFT if down and which == MOUSE_BUTTON_LEFT else 0
	root.push_input(press, true)


func click(which := MOUSE_BUTTON_LEFT, twice := false) -> void:
	button(which, true, twice)
	button(which, false)
	await rest(0.3)


## Two fingers moved over a trackpad.
func pan(by: Vector2) -> void:
	var moved := InputEventPanGesture.new()
	moved.position = at
	moved.delta = by
	root.push_input(moved, true)
	await rest(0.3)


func drag(from: Vector2, to: Vector2) -> void:
	await move(from)
	button(MOUSE_BUTTON_LEFT, true)
	for k in 8:
		await move(from.lerp(to, (k + 1) / 8.0), MOUSE_BUTTON_MASK_LEFT)
	button(MOUSE_BUTTON_LEFT, false)
	await rest(0.4)


func key(code: Key, letter := 0) -> void:
	var pressed := InputEventKey.new()
	pressed.keycode = code
	pressed.unicode = letter
	pressed.pressed = true
	root.push_input(pressed, true)


func type(words: String) -> void:
	for letter in words:
		key(OS.find_keycode_from_string(letter.to_upper()), letter.unicode_at(0))
	await rest(0.2)


## Moves the mouse onto a piece of a window, which is scrolled into view first.
func go_to(piece: Control) -> void:
	var up: Node = piece.get_parent()
	while up != null and up is not ScrollContainer:
		up = up.get_parent()
	if up != null:
		(up as ScrollContainer).ensure_control_visible(piece)
		await rest(0.25)
	await move(piece.get_global_rect().get_center())


## The last piece on the screen of a kind ("Button", "Label", "LineEdit") with these words on it, one with
## no others before one with more.
func said(kind: String, words: String) -> Control:
	var found: Control = null
	for one: Control in root.find_children("*", kind, true, false):
		if one.is_visible_in_tree() and one.get("text").contains(words):
			found = one
			if one.get("text") == words:
				break
	return found


## A piece on the screen whose tip has these words.
func tipped(words: String) -> Control:
	for one: Control in root.find_children("*", "Control", true, false):
		if one.is_visible_in_tree() and one.has_meta("tip") and str(one.get_meta("tip")).contains(words):
			return one
	return null


func shoot(name_: String) -> void:
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(flags.get("out", "."))
	root.get_texture().get_image().save_png("%s/%s.png" % [flags.get("out", "."), name_])
