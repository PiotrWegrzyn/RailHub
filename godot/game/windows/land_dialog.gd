## Asks to confirm buying a lot of land beside the map.
extends "kit/window.gd"

## What the map tells of the lot clicked: {lot, price}
var lot: Variant = null
var price := 0.0


func _init() -> void:
	stands = Stands.DIALOG
	wanted = Vector2(400, 0)


func head() -> Dictionary:
	return {"title": "Buy land", "icon": Icons.MAP}


func build(ui: Rows) -> void:
	ui.text("This land costs %s. It grows up to this year first, as the rest of the map did." % Words.dollars(price), "", {"wrap": true})
	var cash: float = Answers.ask("bar").cash
	if cash < price:
		ui.text("You have %s." % Words.dollars(cash), "loss")
	ui.space(4)
	var row := ui.row()
	row.button("Buy for %s" % Words.dollars(price), _buy, {"look": "Main", "off": cash < price})
	row.button("Cancel", close)


func _buy() -> void:
	stage.act("buy_land", {"lot": lot})
	close()
