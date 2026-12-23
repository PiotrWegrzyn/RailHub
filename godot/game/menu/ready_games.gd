## The games that can be begun while the core grows no maps of its own: the starts of new games written by the Python
## game (Core.STARTS), each a map in a year, taken over with the cash and difficulty picked.
extends RefCounted

const Told := preload("../windows/data/told.gd")
const BEGUN := "user://begun.json"
## What the names of their files begin with, before the map and the year; the other starts are games in play.
const NEW := "new-"


## Every ready game: {map, year, path}, the earliest first.
static func found() -> Array:
	var games: Array = []
	for group: Dictionary in Told.words().new_game.maps:
		for each: Dictionary in group.maps:
			for file in DirAccess.get_files_at(Core.STARTS):
				var parts := file.get_basename().rsplit("-", true, 1)
				if parts.size() == 2 and parts[0] == NEW + each.key and parts[1].is_valid_int():
					games.append({"map": each.title, "year": int(parts[1]), "path": Core.STARTS.path_join(file)})
	games.sort_custom(func(one: Dictionary, other: Dictionary) -> bool: return one.year < other.year)
	return games


## The start with these settings written into it, ready to open.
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
	var file := FileAccess.open(BEGUN, FileAccess.WRITE)
	file.store_string(text)
	return BEGUN
