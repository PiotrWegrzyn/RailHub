## The games that can be begun while the core grows no maps of its own: the starts exported from the Python
## game (Core.STARTS), each a map in a year, taken over with the cash and difficulty picked for a new game.
extends RefCounted

const Told := preload("../windows/data/told.gd")
const BEGUN := "user://begun.json"
## What of the game a start was taken from doesn't belong to the player: its books, what it delivered and what
## the company was worth, part by part.
const NOT_THEIRS := [
	["money", "month", "{}"], ["money", "last_month", "{}"], ["money", "years", "{}"], ["money", "months", "[]"], ["money", "books_year", "null"],
	["company", "values", "[]"], ["company", "reached", "null"], ["company", "delivered", "[]"],
]


## Every ready game: {map, year, path}, the earliest first.
static func found() -> Array:
	var games: Array = []
	for group: Dictionary in Told.words().new_game.maps:
		for each: Dictionary in group.maps:
			for file in DirAccess.get_files_at(Core.STARTS):
				var parts := file.get_basename().rsplit("-", true, 1)
				if parts.size() == 2 and parts[0] == each.key and parts[1].is_valid_int():
					games.append({"map": each.title, "year": int(parts[1]), "path": Core.STARTS.path_join(file)})
	games.sort_custom(func(one: Dictionary, other: Dictionary) -> bool: return one.year < other.year)
	return games


## The start with these settings written into it and nothing in its books yet, ready to open.
static func with_settings(path: String, settings: Dictionary) -> String:
	var text := FileAccess.get_file_as_string(path)
	var factor := 1.0
	for each: Dictionary in Told.words().new_game.difficulties:
		if each.name == settings.difficulty:
			factor = each.price_factor
	for part in [["\"difficulty\":\"[^\"]*\"", "\"difficulty\":\"%s\"" % settings.difficulty], ["\"cash\":[^,}]+", "\"cash\":%.1f" % settings.cash], ["\"markup\":[^,}]+", "\"markup\":%s" % factor]]:
		var there := RegEx.create_from_string(part[0])
		assert(there.search(text) != null, "The start has no %s" % part[0])
		text = there.sub(text, part[1], true)
	for each: Array in NOT_THEIRS:
		text = _with(text, each[0], each[1], each[2])
	var file := FileAccess.open(BEGUN, FileAccess.WRITE)
	file.store_string(text)
	return BEGUN


## The text of a start with another value of a key in one of its parts, each of which has a line of its own.
static func _with(text: String, part: String, key: String, to: String) -> String:
	var line := text.find("\n\"%s\":" % part)
	var from := text.find("\"%s\":" % key, line) + key.length() + 3
	var ends := from
	var deep := 0
	while deep > 0 or text[ends] not in [",", "}", "]"]:
		if text[ends] in ["{", "["]:
			deep += 1
		elif text[ends] in ["}", "]"]:
			deep -= 1
		ends += 1
	return text.left(from) + to + text.substr(ends)
