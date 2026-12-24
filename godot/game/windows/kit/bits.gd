## The kit's small drawn things, each shown what it needs with `show_data`.
extends RefCounted

const Bit := preload("bit.gd")


## A window's head: small round lamps, the lit ones bronze. [lit, total]
class Lamps extends Bit:
	func room() -> Vector2:
		return Vector2(data[1] * 14.0 - 2.0, 14.0)

	func _draw() -> void:
		for lamp in int(data[1]):
			var centre := Vector2(6.0 + lamp * 14.0, size.y / 2.0)
			disc(centre + Vector2(0, 0.8), 6.0, Color(0, 0, 0, 0.35))
			disc(centre, 5.5, Color("6E5033"))
			if lamp < data[0]:
				disc(centre, 4.6, Color("E3BC8D"))
				disc(centre + Vector2(-1.2, -1.4), 1.6, Color("FFF0D8"))
			else:
				disc(centre, 4.6, Palette.GUNMETAL)
				disc(centre + Vector2(-1.2, -1.4), 1.3, Color(1, 1, 1, 0.16))


## A section's head: small spaced capitals with a hairline after them. [text, whether a help mark follows]
class Section extends Bit:
	const MARK := 14.0

	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL

	func _wide() -> float:
		return Look.spaced(2).get_string_size(data[0].to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL - 1).x

	func room() -> Vector2:
		return Vector2(_wide() + (MARK + 8.0 if data[1] else 0.0) + 8.0, 20.0)

	func _draw() -> void:
		var font := Look.spaced(2)
		draw_string(font, Vector2(0, 14), data[0].to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL - 1, Palette.MUTED)
		var end := _wide() + 6.0
		if data[1]:
			write(Vector2(end, 10), Icons.QUESTION_CIRCLE, Palette.BRONZE, 14)
			end += MARK + 6.0
		draw_line(Vector2(end + 4.0, 10.5), Vector2(size.x, 10.5), Palette.HAIRLINE, 1.0)


## A hairline across.
class Line extends Bit:
	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL

	func room() -> Vector2:
		return Vector2(8.0, 7.0)

	func _draw() -> void:
		draw_line(Vector2(0, 3.5), Vector2(size.x, 3.5), Palette.HAIRLINE, 1.0)


## A hairline down.
class Upright extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_EXPAND_FILL

	func room() -> Vector2:
		return Vector2(data.get("wide", 9.0), 8.0)

	func _draw() -> void:
		var middle := size.x / 2.0
		draw_line(Vector2(middle, 2), Vector2(middle, size.y - 2), data.get("colour", Palette.HAIRLINE), data.get("line", 1.0))


## A good or a category as its picture, the categories it belongs to beside it: {good, size, column}
class GoodIcon extends Bit:
	func _init() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		var side: float = data.get("size", 20.0)
		var across: float = side + Goods.GAP + side * Goods.BADGE if data.get("column", false) else Goods.wide(data.good, side)
		return Vector2(ceilf(across), side)

	func _draw() -> void:
		Goods.draw_badged(self, data.good, Vector2(0, (size.y - data.get("size", 20.0)) / 2.0), data.get("size", 20.0), data.get("faded", 1.0))

	func tip_at(where: Vector2) -> String:
		return Words.good_label(Goods.at_place(data.good, data.get("size", 20.0), where))


## The wagon standing for a car's worth of room: {width}
class Wagon extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(data.get("width", Goods.WAGON) + 4.0, 16.0)

	func _draw() -> void:
		var width: float = data.get("width", Goods.WAGON)
		Goods.draw_wagon(self, Vector2(2, (size.y - Goods.wagon_tall(width)) / 2.0), width)


## A round gunmetal pad holding an icon: {icon, size, lit}
class Pad extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2.ONE * data.get("size", 30.0)

	func _draw() -> void:
		var middle := size / 2.0
		var radius: float = data.get("size", 30.0) / 2.0
		disc(middle + Vector2(0, 1), radius, Color(0.2, 0.12, 0.06, 0.22))
		disc(middle, radius - 0.3, Color("212327"))
		disc(middle - Vector2(0, 0.6), radius - 1.4, Color("35383D"))
		disc(middle + Vector2(0, 0.6), radius - 1.6, Palette.GUNMETAL)
		if data.icon is Texture2D:
			var side := radius * 1.15
			draw_texture_rect(data.icon, Rect2(middle - Vector2.ONE * side / 2.0, Vector2.ONE * side), false, Palette.BONE)
		else:
			write_middle(middle, data.icon, Palette.BONE, int(radius))


## A small round mark in a colour that means something: {colour, size}
class Dot extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2.ONE * data.get("size", 14.0)

	func _draw() -> void:
		var radius: float = data.get("size", 14.0) * 0.36
		disc(size / 2.0 + Vector2(0, 0.7), radius + 0.5, Color(0, 0, 0, 0.25))
		disc(size / 2.0, radius, data.colour)


## A bar filled for a share of it, with words on it at its start and at its end, in bone over the fill
## and in ink past it: {share, fill, text, end, past, height}. With `past` a share over a whole one
## stretches the bar's scale, what is over filled with that colour.
class Meter extends Bit:
	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(40.0, data.get("height", 20.0))

	func _draw() -> void:
		var tall: float = data.get("height", 20.0)
		var low := (size.y - tall) / 2.0
		var rounding := tall / 2.0
		var track := Look.flat(Palette.TRACK, rounding, Color("CDBCA3"), 1)
		track.border_width_bottom = 0
		draw_style_box(track, Rect2(0, low, size.x, tall))
		var share := maxf(float(data.get("share", 0.0)), 0.0)
		var past: Variant = data.get("past")
		var scale_ := maxf(share, 1.0) if past != null else 1.0
		var whole := size.x * minf(share, 1.0) / scale_
		var reach := size.x * minf(share, scale_) / scale_
		if past != null and reach > whole:
			_fill(low, tall, reach, past)
		_fill(low, tall, whole, data.fill)
		var text: String = data.get("text", "")
		var end: String = data.get("end", "")
		var middle := low + tall / 2.0
		var filled := _drawn(reach, tall)
		var ends := size.x - 8.0 - wide(end, Look.SMALL)
		if text != "":
			var room_ := wide(text, Look.SMALL)
			var past_fill := filled + 6.0
			_words(Vector2(past_fill if reach < room_ + 14.0 and past_fill >= 8.0 and past_fill + room_ < ends - 4.0 else 8.0, middle), text, filled, Palette.BONE, Palette.INK)
		if end != "":
			_words(Vector2(ends, middle), end, filled, Palette.BONE_DIM, Palette.MUTED)

	## Words over the end of the fill, each letter in the colour that shows on what lies under it.
	func _words(at: Vector2, text: String, filled: float, over: Color, past: Color) -> void:
		if at.x >= filled or at.x + wide(text, Look.SMALL) <= filled:
			write(at, text, past if at.x >= filled else over, Look.SMALL)
			return
		for number in text.length():
			var from := at.x + wide(text.left(number), Look.SMALL)
			write(Vector2(from, at.y), text[number], over if from + wide(text[number], Look.SMALL) / 2.0 < filled else past, Look.SMALL)

	## How far the fill is drawn: a short one as a whole dot.
	func _drawn(reach: float, tall: float) -> float:
		return maxf(reach, minf(tall, size.x)) if reach > 2.0 else reach

	func _fill(low: float, tall: float, reach: float, colour: Color) -> void:
		if reach < 1.0:
			return
		draw_style_box(Look.flat(colour, tall / 2.0), Rect2(0, low, _drawn(reach, tall), tall))
		if reach > tall:
			draw_line(Vector2(tall / 2.0, low + 1.6), Vector2(reach - tall / 2.0, low + 1.6), Color(1, 1, 1, 0.13), 1.6)


## A figure on a small card: a round pad with its icon, its label over its value, followed by the wagon
## if it counts cars: {icon, label, value, wagons, colour}
class Stat extends Bit:
	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL

	func room() -> Vector2:
		return Vector2(96.0, 48.0)

	func _draw() -> void:
		draw_style_box(Look.plate(Color("FCF8F2"), Color("F5EEE4"), Color("E6DAC8"), Color("D3C2AA"), 8.0, 1.0, 0.1), Rect2(Vector2.ZERO, size))
		var left := 12.0
		if data.get("icon", "") != "":
			var centre := Vector2(23, size.y / 2.0)
			disc(centre + Vector2(0, 1), 13.5, Color(0.2, 0.12, 0.06, 0.2))
			disc(centre, 13.0, Color("212327"))
			disc(centre, 12.0, Palette.GUNMETAL)
			write_middle(centre, data.icon, Palette.BONE, 13)
			left = 43.0
		var most := size.x - left - 6.0
		write(Vector2(left, 15), cut(data.label, most, Look.SMALL), Palette.MUTED, Look.SMALL)
		var value: String = data.value
		var fits := Look.BODY
		while fits > Look.TINY and wide(value, fits, true) > most:
			fits -= 1
		write(Vector2(left, 33), cut(value, most, fits, true), data.get("colour", Palette.INK), fits, true)
		if data.get("wagons", false):
			Goods.draw_wagon(self, Vector2(left + wide(value, fits, true) + 7.0, 27))


## An arrow turned down while what it opens is open.
class Fold extends Bit:
	func _init() -> void:
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func room() -> Vector2:
		return Vector2(14, 14)

	func _draw() -> void:
		var middle := size / 2.0
		var points := PackedVector2Array([Vector2(-3.5, -5), Vector2(4, 0), Vector2(-3.5, 5)])
		if data:
			points = PackedVector2Array([Vector2(-5, -3), Vector2(5, -3), Vector2(0, 4.5)])
		for i in 3:
			points[i] += middle
		draw_colored_polygon(points, Palette.BRONZE_DARK)


## A picture in a display case: a beige ground with a bronze rim and a lighter floor along its foot.
## {picture (Texture2D), region, height, grown}
class Showcase extends Bit:
	func _init() -> void:
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func room() -> Vector2:
		return Vector2(data.get("width", 60.0), data.get("height", 120.0))

	func _draw() -> void:
		draw_style_box(Look.plate(Color("EADFCF"), Color("D9CAB4"), Color("8F6A45"), Color("C9A277"), 10.0, 1.8, 0.0, Vector2(13, 7), true), Rect2(Vector2.ZERO, size))
		var floor_ := size.y * 0.74
		draw_rect(Rect2(2, floor_, size.x - 4, 1), Color(1, 1, 1, 0.35))
		var picture: Texture2D = data.get("picture")
		if picture == null:
			return
		var region: Rect2 = data.get("region", Rect2(Vector2.ZERO, picture.get_size()))
		var room_ := size - Vector2(16, 14)
		var grown := minf(minf(room_.x / region.size.x, room_.y / region.size.y), data.get("grown", 100.0))
		var shown := region.size * grown
		draw_texture_rect_region(picture, Rect2((size - shown) / 2.0, shown), region)
