## Buys a lot of land beside the map behind the waiting screen. The core goes on with the game on a bigger map,
## where every cell lies further down and right than it did, so all that is on the screen is put up anew as for
## a game loaded, and looks at the middle of the lot from as near as before.
extends "waiting_screen.gd"

const Answers := preload("answers.gd")
const Notes := preload("notes.gd")

## The running game (../game.gd), the lot, and what a save keeps besides the game itself (windows.gd).
var game: Node
var lot: Variant
var kept: Dictionary


func _ready() -> void:
	doing = "Buying land"
	progress = "Growing the land bought from year %d to %d" % [Told.words().new_game.years.history, Answers.ask("game").year]
	share = 0.0
	super()
	_buy()


func _buy() -> void:
	game.process_mode = PROCESS_MODE_DISABLED
	await _frames(2)
	# No time passes behind the screen.
	var stood: bool = Answers.ask("game").paused
	Answers.act("pause", {"paused": true})
	var done := Answers.act("buy_land", {"lot": lot})
	game.process_mode = PROCESS_MODE_INHERIT
	if not done.ok:
		Answers.act("pause", {"paused": stood})
		game.parts.windows.tell(done.message, true)
		queue_free()
		return
	progress = "Joining the land to the map"
	var near: float = kept.view[2]
	_move(Vector2i(done.moved[1], done.moved[0]))
	game.start_again({"at": "%d,%d" % [done.middle_cell.x, done.middle_cell.y], "metres": str(near), "kept": kept})
	share = STANDS
	await drawn(game)
	share = 1.0
	await _frames(2)
	finish()
	Answers.act("pause", {"paused": stood})


## What is kept is of the map as it was: the cards at its edge, the tutorial's places and the view.
func _move(by: Vector2i) -> void:
	kept.erase("view")
	kept.notes = JSON.from_native(Notes.moved(JSON.to_native(kept.notes), by))
	if kept.has("tutorial"):
		kept.tutorial.moved = [kept.tutorial.moved[0] + by.x, kept.tutorial.moved[1] + by.y]


func _frames(count: int) -> void:
	for frame in count:
		await get_tree().process_frame
