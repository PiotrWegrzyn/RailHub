## The words of the windows that never change during a game (words.json, written by
## tools/godot/window_words.py).
extends RefCounted

static var _words: Dictionary = {}


static func words() -> Dictionary:
	if _words.is_empty():
		_words = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/words.json"))
	return _words


static func era(number: int) -> Dictionary:
	return words().eras[number - 1]
