## A works' recipes written out in amounts: each on a line of its own, what it takes for so many units of its
## good and what that makes, and the same with each bonus good and each input standing in for another.
extends RefCounted

const Rows := preload("kit/rows.gd")
const Icons := preload("kit/icons.gd")
const Words := preload("kit/words.gd")

## How faint the goods of a recipe that opens only later are.
const COMING := 0.45


static func fill(ui: Rows, recipes: Array) -> void:
	for number in recipes.size():
		if recipes.size() > 1:
			var line := ui.row({"gap": 6})
			line.text("Recipe %d" % (number + 1), "bronze bold")
			line.text("made first, as far as its inputs allow" if number == 0 else "in the time left", "muted small", {"stand": "middle"})
		for formula in recipes[number]:
			var card := ui.flow({"gap": 5})
			_terms(card, formula.inputs, formula.coming)
			card.text(Icons.ARROW_RIGHT, "bronze small", {"stand": "middle"})
			_terms(card, formula.outputs, formula.coming)
			if formula.note != "":
				card.text(formula.note, "muted small" if formula.coming else "bronze small", {"stand": "middle"})


static func _terms(ui: Rows, terms: Array, coming: bool) -> void:
	for number in terms.size():
		var term := ui.row({"gap": 3})
		if number > 0:
			term.text("+", "muted small", {"stand": "middle"})
		term.text(_amount(terms[number][0]), "muted" if coming else "bold", {"stand": "middle"})
		term.good(terms[number][1], 20.0, {"faded": COMING if coming else 1.0})


static func _amount(amount: float) -> String:
	if absf(amount - roundf(amount)) < 0.005:
		return Words.number(amount)
	if amount >= 10.0:
		return Words.number(amount, 1)
	return Words.number(amount, 2).rstrip("0").rstrip(".")
