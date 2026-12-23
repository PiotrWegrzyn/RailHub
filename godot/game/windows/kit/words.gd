## Numbers and goods as the game's text writes them.
extends RefCounted

const NUMBERS := ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
const DOT := "  ·  "
const MONTHS := ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

static var _goods: Dictionary = {}


static func goods() -> Dictionary:
	if _goods.is_empty():
		_goods = JSON.parse_string(FileAccess.get_file_as_string("res://game/windows/icons/goods.json"))
	return _goods


## A whole number with commas between its thousands, or one with so many `places` after the point.
static func number(amount: float, places := 0) -> String:
	var text := ("%." + str(places) + "f") % absf(amount)
	var parts := text.split(".")
	var whole := parts[0]
	var at := whole.length() - 3
	while at > 0:
		whole = whole.insert(at, ",")
		at -= 3
	if parts.size() > 1:
		whole += "." + parts[1]
	var none := whole.replace(",", "").to_float() == 0.0
	return ("-" if amount < 0.0 and not none else "") + whole


static func dollars(amount: float, cents := false) -> String:
	if cents:
		return "$" + number(amount, 2)
	return ("-" if amount < -0.5 else "") + "$" + number(absf(amount))


## An amount of money in three figures: $165K, $3.41M or -$12.4K, whole below ten thousand.
static func short_dollars(amount: float) -> String:
	var least := absf(amount)
	for unit in [[999.5e6, 1e9, "B"], [999.5e3, 1e6, "M"], [9999.5, 1e3, "K"]]:
		if least >= unit[0]:
			return "%s$%s%s" % ["-" if amount < -0.5 else "", figures(least / unit[1]), unit[2]]
	return dollars(amount)


## A number below a thousand in three figures at most.
static func figures(amount: float) -> String:
	var places := 0 if amount >= 99.95 else 1 if amount >= 9.995 else 2
	var text := ("%." + str(places) + "f") % amount
	return text.rstrip("0").rstrip(".") if text.contains(".") else text


## An amount short enough for a small chip: whole, to a tenth below one, and in thousands from a thousand.
static func short_amount(amount: float) -> String:
	if amount >= 9999.5:
		return number(amount / 1000.0) + "k"
	if amount >= 999.5:
		return number(amount / 1000.0, 1).trim_suffix(".0") + "k"
	return number(amount, 1).trim_suffix(".0") if amount > 0.0 and amount < 0.95 else number(amount)


static func full_cars(held: float, car: float) -> int:
	return int(held / car + 1e-9) if car > 0.0 else 0


static func percent(share: float) -> String:
	return number(share * 100.0) + "%"


static func tonnes(amount: float) -> String:
	return number(amount, 1).trim_suffix(".0")


static func plural(word: String, n: float) -> String:
	return word if n == 1 else word + "s"


## The name of a kind for several of it: breweries, churches, gasworks.
static func many(name: String) -> String:
	if name.ends_with("works") or name.ends_with("shoes"):
		return name
	if name.ends_with("y") and not name.right(2).left(1) in "aeiou":
		return name.left(-1) + "ies"
	return name + ("es" if name.ends_with("s") or name.ends_with("ch") or name.ends_with("sh") else "s")


## So many of something: 1 month, 3 months.
static func count(n: float, word: String) -> String:
	return "%s %s" % [number(n), plural(word, n)]


static func counted(n: int) -> String:
	return NUMBERS[n] if n >= 0 and n < NUMBERS.size() else number(n)


static func capital(text: String) -> String:
	return text.left(1).to_upper() + text.substr(1)


## So much of a good in its units: 89 sacks of coal, 8 head of cattle, 34 passengers.
static func amount_of(good: String, amount: float) -> String:
	var told: Dictionary = goods()[good]
	var whole := number(amount)
	var unit: String = told.one if whole == "1" else told.many
	return "%s %s" % [whole, unit] if told.itself else "%s %s of %s" % [whole, unit, good]


## What hovering a good's icon says: its name and what one unit of it is, and for a category of goods
## what is in it.
static func good_label(good: String) -> String:
	var told: Dictionary = goods().get(good, {})
	var lines: Array[String] = []
	if told.has("one"):
		lines.append("%s: 1 %s = %s kg" % [good, told.one, number(told.kg)])
	var fits: Array = told.get("fits", [])
	if fits.size() > 1:
		var sorted := fits.duplicate()
		sorted.sort()
		lines.append("%s: %s" % [good, ", ".join(sorted)])
	return good if lines.is_empty() else "\n".join(lines)


static func good_colour(good: String) -> Color:
	var c: Array = goods().get(good, {}).get("colour", [0.5, 0.5, 0.5])
	return Color(c[0], c[1], c[2])


## The month and year of a month counted from the game's first, such as June 1868.
static func short_month(date: String) -> String:
	var parts := date.split(" ")
	return "%s %s" % [parts[0].left(3), parts[1]] if parts.size() == 2 else date
