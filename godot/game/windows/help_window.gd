## The help, laid out as a book: its chapters at the left, the page of the one open at the right and over it a
## field that leaves only what bears the words typed, with how much of it every chapter holds. Names and
## pictures lead from page to page, and a button in its head back to where one was followed.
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

static var _told: Dictionary = {}

var chapter := "Buildings"
var query := ""
## How far down each page was left, by its chapter and what it was filtered by.
var places: Dictionary = {}
## Where each link followed was: [chapter, query, how far down].
var followed: Array = []
var _counts: Dictionary = {}
var _counted := "?"
var _shown := ""
var _sought := ""
var _list: HelpList


func _init() -> void:
	stands = Stands.MIDDLE
	wanted = Vector2(1138, 720)
	scrolls = false
	keeps = ["chapter", "query", "places", "followed"]


## What the help says (data/help.json), to each good added the needs it meets, by which it is found too.
static func told() -> Dictionary:
	if _told.is_empty():
		_told = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/data/help.json"))
		for row in _told.goods.rows:
			row.needs = Words.goods().keys().filter(func(need: String) -> bool: return row.good in Words.goods()[need].fits)
	return _told


func head() -> Dictionary:
	var said := {"title": "Help", "icon": Icons.QUESTION_CIRCLE, "subtitle": "Buildings, goods and engines"}
	if not followed.is_empty():
		var from: Array = followed[-1]
		said.buttons = [[Icons.ARROW_LEFT, "Back to %s%s" % [from[0], "" if from[1] == "" else " (%s)" % from[1]], _go_back]]
	return said


func close() -> void:
	_leave()
	super()


func build(ui: Rows) -> void:
	_count()
	var whole := ui.row({"gap": 14, "down": true})
	var left := whole.column({"gap": 3, "fill": false, "width": 190.0})
	for name_ in CHAPTERS:
		var many: Variant = _counts.get(name_)
		left.opener("%s   %s" % [CHAPTERS[name_], name_], _open.bind(name_), {"open": name_ == chapter, "trailing": "" if many == null else str(many), "off": many == 0 and name_ != chapter})
	var right := whole.column({"gap": 8, "down": true})
	right.field(query, func(typed: String) -> void: query = typed, {"hint": "%s  Filter by building, good or engine" % Icons.SEARCH})
	var key := _key()
	if key != _shown:
		_leave()
	_list = right.scroll({"reserve": true}).draw(HelpList, {
		"key": key, "rows": _rows(chapter) if key != _shown else _list.data.rows, "follow": _follow,
		"now": Answers.ask("prices"), "era": Answers.ask("bar").era, "from": places.get(key, 0), "sought": _sought})
	_shown = key
	_sought = ""


func _key() -> String:
	return "%s|%s" % [chapter, query]


## Notes how far down the page shown was read.
func _leave() -> void:
	if _list != null:
		places[_shown] = _list.place()


func _open(name_: String) -> void:
	chapter = name_


func _follow(to: String, name_: String) -> void:
	if to == "url":
		OS.shell_open(name_)
		return
	followed.append([chapter, query, _list.place()])
	chapter = name_ if to == "chapter" else to
	query = "" if to == "chapter" else name_
	_sought = query


func _go_back() -> void:
	var from: Array = followed.pop_back()
	chapter = from[0]
	query = from[1]
	places[_key()] = from[2]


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
func _fits(names: Array) -> bool:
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
			rows.append({"look": "head", "words": group, "columns": [[300, "Supply a month"], [300, "Demand a month", HelpList.WANTS]]})
		rows.append({"look": "building", "told": each, "names": [each.kind]})
	return rows


func _rarity() -> Array:
	var rows: Array = [{"look": "note", "words": told().rarity.note}]
	for tier in TIERS:
		var found: Array = told().buildings.rows.filter(func(each: Dictionary) -> bool: return each.rarity == tier and _fits(_named(each.kind) + [tier]))
		if found.is_empty():
			continue
		found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.kind.naturalnocasecmp_to(b.kind) < 0)
		var aims: float = told().rarity.targets[tier]
		rows.append({"look": "head", "words": tier, "colour": Palette.RARITY[tier], "columns": [[130, "Under each name: draws and keeps away as"], [0, "Aims at %s" % Words.count(aims, "doubling"), 0.79]]})
		for at in range(0, found.size(), 3):
			var cells := found.slice(at, at + 3)
			rows.append({"look": "rare", "cells": cells, "names": cells.map(func(each: Dictionary) -> String: return each.kind)})
	return rows


func _goods() -> Array:
	var rows: Array = [{"look": "note", "words": [told().goods.note]}]
	var found: Array = told().goods.rows.filter(func(each: Dictionary) -> bool: return _fits([each.good] + each.needs + each.made_by + each.wanted_by))
	if not found.is_empty():
		rows.append({"look": "head", "words": "Good", "columns": [[190, "Price, freight"], [296, "Supplied by"], [296, "Demanded by", HelpList.WANTED]]})
	rows.append_array(found.map(func(each: Dictionary) -> Dictionary: return {"look": "good", "told": each, "names": [each.good]}))
	return rows


func _cars() -> Array:
	var rows: Array = [{"look": "note", "words": [told().cars.note]}]
	var found: Array = told().goods.rows.filter(func(each: Dictionary) -> bool: return _fits([each.good] + each.needs) and each.cars.any(func(most: float) -> bool: return most > 0.0))
	if not found.is_empty():
		rows.append({"look": "head", "words": "Good", "columns": [[180, "A unit"]], "cars": found[0].cars.size()})
	rows.append_array(found.map(func(each: Dictionary) -> Dictionary: return {"look": "car", "told": each}))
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
