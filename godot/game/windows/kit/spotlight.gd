## What the tutorial has the player click: the names of the buttons it wants, each given by the window that
## draws it (`name` in rows.gd), and those that alone work while a step locks the rest (`lock`).
extends RefCounted

const LOCKED := "Locked: this step of the tutorial doesn't need it"

static var wanted: Array = []
## The buttons that open something now, or null while nothing is locked.
static var working: Variant = null
static var _pieces := {}


static func stand(name: String, piece: Control) -> void:
	_pieces[name] = piece.get_instance_id()


## The button of this name on the screen now, or null.
static func piece(name: String) -> Control:
	var id: int = _pieces.get(name, 0)
	if not is_instance_id_valid(id):
		return null
	var found := instance_from_id(id) as Control
	return found if found.get_meta("spot", "") == name and found.is_visible_in_tree() else null


static func locked(name: String) -> bool:
	return working != null and name not in working
