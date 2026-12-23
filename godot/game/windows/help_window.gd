## The help, laid out as a book: its chapters at the left, the page of the one open at the right and over it a
## field that leaves only what bears the words typed, with how much of it every chapter holds.
extends "kit/window.gd"

const HelpList := preload("help_list.gd")
const Buildings := preload("buildings.gd")
const Engines := preload("engines.gd")

const CHAPTERS := {
	"Buildings": Icons.HOME,
	"Rarity": Icons.STAR,
	"Goods": Icons.SHOPPING_BASKET,
	"Cars": Icons.CUBES,
	"Loading cars": Icons.LOCK,
	"Engines": Icons.TRAIN,
	"Kinds of trains": Icons.ROAD,
	"Ports": Icons.ANCHOR,
	"Towns": Icons.USERS,
	"Goal": Icons.TROPHY,
	"Map": Icons.MAP,
}
const TIERS := ["common", "rare", "epic", "legendary"]
const FIRST_GEN := -588.0
const GEN := 84.0

static var _told: Dictionary = {}

static var chapter := "Buildings"
static var query := ""
var _counts: Dictionary = {}
var _counted := "?"
var _shown := ""
var _list: Control


func _init() -> void:
	stands = Stands.MIDDLE
	wanted = Vector2(1138, 720)
	scrolls = false


static func told() -> Dictionary:
	if _told.is_empty():
		_told = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/help.json"))
	return _told


func head() -> Dictionary:
	return {"title": "Help", "icon": Icons.QUESTION_CIRCLE, "subtitle": "Buildings, goods and engines"}


func step_back() -> bool:
	if query == "":
		return false
	query = ""
	refresh()
	return true


func build(ui: Rows) -> void:
	_count()
	var whole := ui.row({"gap": 14, "down": true})
	var left := whole.column({"gap": 3, "fill": false, "width": 190.0})
	for name_ in CHAPTERS:
		var many: Variant = _counts.get(name_)
		left.opener("%s   %s" % [CHAPTERS[name_], name_], _open.bind(name_), {"open": name_ == chapter, "trailing": "" if many == null else str(many), "off": many == 0 and name_ != chapter})
	var right := whole.column({"gap": 8, "down": true})
	right.field(query, func(typed: String) -> void: query = typed, {"hint": "%s  Filter by building, good or engine" % Icons.SEARCH})
	var page := right.scroll({"reserve": true})
	var key := "%s|%s" % [chapter, query]
	_list = page.draw(HelpList, {"key": key, "rows": _rows(chapter) if key != _shown else _list.data.rows, "follow": _follow, "now": Answers.ask("prices")})
	if key != _shown:
		_shown = key
		page.box.get_parent().get_parent().scroll_vertical = 0


func _open(name_: String) -> void:
	chapter = name_


func _follow(to: String, name_: String) -> void:
	match to:
		"url": OS.shell_open(name_)
		"chapter":
			chapter = name_
			query = ""
		_:
			chapter = to
			query = name_


func _count() -> void:
	if query == _counted:
		return
	_counted = query
	_counts.clear()
	if query.strip_edges() == "":
		return
	for name_ in CHAPTERS:
		var rows := _rows(name_)
		var many := 0
		for row in rows:
			many += row.cells.size() if row.look == "rare" else 0 if row.look in ["note", "words", "head", "none"] else 1
		if name_ not in ["Loading cars", "Towns", "Goal", "Map"]:
			_counts[name_] = many


## Whether every word typed is part of one of these names.
static func _fits(names: Array) -> bool:
	for word in query.to_lower().split(" ", false):
		if not names.any(func(name_: String) -> bool: return name_.to_lower().contains(word)):
			return false
	return true


static func _named(kind: String) -> Array:
	return [kind] + Buildings.kinds().get(kind, {}).get("trades", [])


func _rows(name_: String) -> Array:
	var rows: Array = []
	match name_:
		"Buildings": rows = _buildings()
		"Rarity": rows = _rarity()
		"Goods": rows = _goods()
		"Cars": rows = _cars()
		"Loading cars": return _guide(Engines.told().loading, false)
		"Engines": rows = _engines()
		"Kinds of trains": rows = _guide(told().kinds, true)
		"Ports": rows = _ports()
		_: return told()[name_.to_lower()].map(func(words: String) -> Dictionary: return {"look": "words", "words": words})
	if query.strip_edges() != "":
		rows = rows.filter(func(row: Dictionary) -> bool: return row.look != "note")
		if rows.is_empty():
			return [{"look": "none"}]
	return rows


func _buildings() -> Array:
	var rows: Array = [{"look": "note", "words": [told().buildings.note]}]
	var group := ""
	for each in told().buildings.rows:
		if not _fits(_named(each.kind)):
			continue
		if each.group != group:
			group = each.group
			rows.append({"look": "head", "words": group, "columns": [[300, "Makes a month"], [494, "Wants a month"]]})
		rows.append({"look": "building", "told": each})
	return rows


func _rarity() -> Array:
	var rows: Array = [{"look": "note", "words": told().rarity.note}]
	for tier in TIERS:
		var found: Array = told().buildings.rows.filter(func(each: Dictionary) -> bool: return each.rarity == tier and _fits(_named(each.kind) + [tier]))
		if found.is_empty():
			continue
		found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.kind.naturalnocasecmp_to(b.kind) < 0)
		var aims: float = told().rarity.targets[tier]
		rows.append({"look": "head", "words": tier, "colour": Palette.RARITY[tier], "columns": [[-180, "aims at %s" % Words.count(aims, "doubling")]]})
		for at in range(0, found.size(), 3):
			rows.append({"look": "rare", "cells": found.slice(at, at + 3)})
	return rows


func _goods() -> Array:
	var rows: Array = [{"look": "note", "words": [told().goods.note]}]
	var found: Array = told().goods.rows.filter(func(each: Dictionary) -> bool: return _fits([each.good] + each.made_by + each.wanted_by))
	if not found.is_empty():
		rows.append({"look": "head", "words": "Good", "columns": [[190, "Price, freight"], [296, "Made by"], [544, "Wanted by"]]})
	rows.append_array(found.map(func(each: Dictionary) -> Dictionary: return {"look": "good", "told": each}))
	return rows


func _cars() -> Array:
	var rows: Array = [{"look": "note", "words": [told().cars.note]}]
	var found: Array = told().goods.rows.filter(func(each: Dictionary) -> bool: return _fits([each.good]) and each.cars.any(func(most: float) -> bool: return most > 0.0))
	var now: int = Answers.ask("bar").era
	var places: Array = range(told().goods.rows[0].cars.size()).map(func(at: int) -> float: return FIRST_GEN + at * GEN)
	if not found.is_empty():
		rows.append({"look": "head", "words": "Good", "columns": [[180, "A unit"]] + range(places.size()).map(func(at: int) -> Array: return [places[at], "Gen %d" % (at + 1), at + 1 == now])})
	rows.append_array(found.map(func(each: Dictionary) -> Dictionary: return {"look": "car", "told": each, "columns": places, "generation": now}))
	return rows


func _engines() -> Array:
	var rows: Array = [{"look": "note", "words": [told().engines.note]}]
	for each in told().engines.rows:
		if _fits([Engines.title(each.engine), each.kind, each.power] + each.origins.map(func(origin: Array) -> String: return origin[0])):
			rows.append({"look": "engine", "told": each})
	return rows


func _guide(parts: Array, filtered: bool) -> Array:
	var rows: Array = []
	for part in parts:
		var lines: Array = part.lines.filter(func(line: Array) -> bool: return _fits(line)) if filtered else part.lines
		if lines.is_empty():
			continue
		rows.append({"look": "head", "words": part.head, "stays": false})
		rows.append_array(lines.map(func(line: Array) -> Dictionary: return {"look": "guide", "name": line[0], "words": line[1]}))
	return rows


func _ports() -> Array:
	var rows: Array = [{"look": "note", "words": told().ports.note}]
	rows.append({"look": "head", "words": "Tier", "columns": [[140, "Worth a month"], [256, "Goods, units a month"]]})
	for each in told().ports.tiers:
		var goods: Array = each.goods.filter(func(good: Array) -> bool: return _fits([good[0], each.tier]))
		if not goods.is_empty():
			rows.append({"look": "tier", "told": each.merged({"goods": goods}, true)})
	return rows if rows.size() > 2 else rows.slice(0, 1)
