## Goods at a glance on one line (flow_card.gd), the most first, as many as fit; how many more there are is
## written after them and what they are on hover.
## data: {flows}
extends "kit/bit.gd"

const FlowCard := preload("flow_card.gd")

const GAP := 10.0
const MORE := 28.0

var _shown := 0


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	resized.connect(_lay)


func room() -> Vector2:
	return Vector2(80, FlowCard.HEAD + FlowCard.TALL)


func show_data(given: Variant) -> void:
	data = given
	update_minimum_size()
	_lay()


func _lay() -> void:
	if data == null or size.x <= 0.0:
		return
	var flows: Array = data.flows
	var x := 0.0
	_shown = 0
	for number in flows.size():
		var card: Control = get_child(number) if number < get_child_count() else null
		if card == null:
			card = FlowCard.new()
			card.mouse_filter = Control.MOUSE_FILTER_PASS
			add_child(card)
		card.show_data({"flow": flows[number]})
		var across: Vector2 = card.room()
		var rest := GAP + MORE if number < flows.size() - 1 else 0.0
		if number > 0 and x + across.x + rest > size.x:
			break
		card.position = Vector2(x, roundf((size.y - across.y) / 2.0))
		card.size = across
		x += across.x + GAP
		_shown += 1
	while get_child_count() > _shown:
		var old := get_child(get_child_count() - 1)
		remove_child(old)
		old.queue_free()
	queue_redraw()


func _end() -> float:
	if _shown == 0:
		return 0.0
	var last: Control = get_child(_shown - 1)
	return last.position.x + last.size.x + GAP


func _draw() -> void:
	if data.flows.is_empty():
		write(Vector2(0, size.y / 2.0), "–", Palette.MUTED)
	elif _shown < data.flows.size():
		write(Vector2(_end(), size.y / 2.0), "+%d" % (data.flows.size() - _shown), Palette.MUTED)


func tip_at(where: Vector2) -> String:
	if where.x < _end() or _shown >= data.flows.size():
		return ""
	return "\n".join(data.flows.slice(_shown).map(func(flow: Dictionary) -> String: return "%s: %s" % [Words.capital(flow.good), Words.number(flow.amount)]))
