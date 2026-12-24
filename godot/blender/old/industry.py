"""The winery, distillery, sake brewery, tannery, sugar refinery, meat factory, brickworks and glassworks, and what the
bigger works of these trades borrow from them: signs, wheels, sidings, the tank painted as a tin and the glass cone."""

from __future__ import annotations

import math

import numpy as np
import old_art as o
from old import crafts_kit as kit

from railroads.ui.pixel.art import grand_food, industry
from railroads.ui.pixel.art.parts import METRE as M
from railroads.ui.pixel.art.parts import _on_wall

X, Y, Z = np.eye(3)


@o.catches(industry._food_sign)
def _food_sign(p, a, b, length, t, drop) -> None:
    def at(s: float, d: float):
        return _on_wall(a, b, t + s * M / length, drop + d * M)

    def quad(s0, s1, d0, d1, colour) -> None:
        corners = [kit.spot(*at(s, d)) for s, d in ((s0, d1), (s1, d1), (s1, d0), (s0, d0))]
        o.note("poly", at=[tuple(q) for q in corners], known=True, rgb=list(colour))

    quad(-3.2, 3.2, 0, 2.4, industry.FOOD_GILT)
    quad(-3.02, 3.02, 0.18, 2.22, industry.FOOD_GREEN)
    for d in (0.98, 1.6):
        quad(-1.4, 1.4, d - 0.03, d + 0.03, industry.FOOD_GILT)
    cream = industry.FOOD_CREAM
    kit.word_on(at, (-2.8, 2.8), (0.34, 0.86), "ORCHARD & SONS", cream, 0.19)
    kit.word_on(at, (-2.7, 2.7), (1.08, 1.5), "CANNED FRUIT", cream, 0.19)
    kit.word_on(at, (-1.6, 1.6), (1.72, 2.08), "EST 1858", industry.FOOD_GILT, 0.19)


def _sugar_letters(p, a, b, span, drop, tall) -> None:
    kit.made(
        kit.word(
            kit.spot(*_on_wall(a, b, span[0] + 0.03, drop + tall * 0.74)),
            kit.spot(*_on_wall(a, b, span[1] - 0.03, drop + tall * 0.74)),
            Z * tall / M * 0.48,
            "SUGAR REFINERY",
            industry.SUGAR_WHITE,
            0.19,
        )
    )


def _sugar_stroke(kind: str, what: dict) -> bool:
    if kind != "poly" or not kit.like(what["rgb"], industry.SUGAR_WHITE):
        return False
    return float(np.ptp(np.array(what["at"]), axis=0)[:2].max()) < 1.0


kit.changed(industry._sugar_board, leave=_sugar_stroke, add=_sugar_letters)


# Wheels, sidings and wagons ---------------------------------------------------------------------------


@o.catches(industry._food_wheel)
def _food_wheel(p, x, y, r, paint) -> None:
    kit.made(kit.wheel(kit.spot(x, y), r / M, (50, 44, 40), paint, 8))


@o.catches(industry._spoked_wheel)
def _spoked_wheel(p, x, y, r) -> None:
    kit.made(kit.wheel(kit.spot(x, y), r / M, (54, 44, 38), (122, 86, 54), 8))


@o.catches(industry._works_siding)
def _works_siding(p, a, b) -> None:
    kit.siding(kit.ground(*a), kit.ground(*b))


def _stroke(low: float, high: float, colour):
    """A stroke as wide as this, in metres, that stands for a letter."""
    return lambda kind, what: (
        kind == "bar" and low <= what["wide"] <= high and kit.like(what["rgb"], colour)
    )


def _on_side(x, y, s0: float, s1: float, front: float, z0: float, z1: float, text, colour) -> None:
    """A word on the front of what stands at (x, y), `front` before its middle."""
    at = kit.ground(x, y)
    left, right = at + X * s0 - Y * front + Z * z0, at + X * s1 - Y * front + Z * z0
    kit.made(kit.word(left, right, Z * (z1 - z0), text, colour, 0.2))


kit.changed(
    industry._meat_wagon,
    leave=_stroke(0.2, 0.24, industry.WAGON),
    add=lambda p, x, y: _on_side(x, y, -1.6, 0.35, 0.9, 1.84, 2.24, "MEATS", industry.WAGON),
)


def _van_words(p, x, y) -> None:
    for s0, s1, text in ((-3.4, -1.1, "PRIME"), (0.7, 3.3, "MEATS")):
        _on_side(x, y, s0, s1, 1.3, 2.29, 2.61, text, grand_food.MEAT_VAN)


kit.changed(grand_food._meat_van, leave=_stroke(0.17, 0.19, grand_food.MEAT_VAN), add=_van_words)
kit.changed(
    grand_food._food_van,
    leave=_stroke(0.17, 0.19, (236, 232, 220)),
    add=lambda p, x, y: _on_side(x, y, -3.1, -1.2, 1.3, 2.35, 2.95, "FRUIT", (236, 232, 220)),
)


# The tank painted as a tin ----------------------------------------------------------------------------


def _tin(p, x, y, size=1, legs=8) -> None:
    """The drum on its trestle: a tin with rolled rims and ribs, a red label banded in yellow and a peach on it."""
    at = kit.ground(x, y) + Z * legs
    r = 1.6 * size
    tin, red, yellow = industry.FOOD_TIN, industry.FOOD_LABELS[0], industry.FOOD_LABELS[1]
    found = []
    bands = (
        (0.0, 0.22, kit.shade(tin, 0.8), 0.05), (0.22, 0.85, tin, 0.0), (0.85, 1.5, red, 0.03),
        (1.5, 1.95, yellow, 0.03), (1.95, 2.6, red, 0.03), (2.6, 3.18, tin, 0.0),
        (3.18, 3.4, kit.shade(tin, 0.86), 0.05),
    )  # fmt: skip
    for low, high, colour, off in bands:
        ring = [(low * size, r + off), (high * size, r + off)]
        found += kit.lathe(
            at, ring, colour, kit.shade(tin, 1.04) if high > 3.3 else colour, sides=26
        )
    for h in (0.5, 2.95):
        found += kit.lathe(
            at, [(h * size, r + 0.02), ((h + 0.08) * size, r + 0.02)], (150, 154, 164)
        )
    found += kit.lathe(
        at + Z * 3.4 * size, [(0, r * 0.86), (0.03, r * 0.86)], (226, 230, 238), sides=26
    )
    way = np.array([math.sin(math.radians(12)), -math.cos(math.radians(12)), 0.0])
    peach = at + way * (r + 0.02) + Z * 1.72 * size
    found += kit.disc(peach, 0.62 * size, industry.FOOD_PEACH, way, 0.03, 18)
    shine = peach - np.cross(way, Z) * 0.16 + Z * 0.16
    found += kit.disc(shine, 0.3 * size, kit.shade(industry.FOOD_PEACH, 1.12), way, 0.045, 14)
    side = np.cross(way, Z) * -1
    leaf = [peach + Z * 0.5, peach + side * 0.55 + Z * 0.95, peach + side * 0.42 + Z * 0.45]
    found.append(o.Part([q + way * 0.05 for q in leaf], (70, 140, 54), out=way))
    foot = kit.lathe(at - Z * 0.25, [(0, r + 0.2), (0.25, r + 0.2)], (64, 70, 80), (64, 70, 80))
    kit.made(foot + found)


kit.changed(
    industry._food_tank,
    leave=lambda kind, what: kind != "bar" or min(what["a"][2], what["b"][2]) > 8.4,
    add=_tin,
)


# The tannery --------------------------------------------------------------------------------------------

kit.sloping(industry._tan_frame)


@o.catches(industry._tan_bark)
def _tan_bark(p, x, y, half, tall) -> None:
    bark = industry.TAN_BARK
    lumps = [kit.shade(bark, 1.2), kit.shade(bark, 0.8)]
    at = kit.ground(x, y)
    r, high = half / M / math.sqrt(2) * 1.05, tall / M
    kit.made(kit.heap(at, r, high, bark, lumps, 0.13, 60, 3, finish="leaves"))


# The glassworks -----------------------------------------------------------------------------------------

o.in_plane("front", industry._glass_panes)


@o.catches(industry._glass_heap)
def _glass_heap(p, x, y, r, tall, colour) -> None:
    kit.made(kit.heap(kit.ground(x, y), r / M / math.sqrt(2), tall / M, colour, seed=2))


@o.catches(industry._glass_cone)
def _glass_cone(p, x, y, r, tall) -> None:
    """An English glass cone: brick bound with hoops, sooted at its mouth, a glowing arch at its foot."""
    at = kit.ground(x, y)
    r, tall = r / M / math.sqrt(2), tall / M
    brick, soot = industry.GLASS_BRICK, industry.GLASS_SOOT
    shape = ((0, 1.0), (0.1, 0.97), (0.3, 0.82), (0.55, 0.6), (0.8, 0.42), (1.0, 0.32))
    walls = [(h * tall, w * r) for h, w in shape]
    found = kit.lathe(at, walls[:5], brick, None, "brick", 26)
    found += kit.lathe(at, [walls[4], walls[5]], soot, (24, 20, 20), "brick", 26)
    for h in (0.2, 0.35, 0.5, 0.65):
        w = float(np.interp(h * tall, *zip(*walls, strict=True))) + 0.05
        found += kit.lathe(at, [(h * tall, w), (h * tall + 0.16, w - 0.02)], (58, 48, 46), sides=26)
    kit.made(found)
    way = np.array([math.sin(math.radians(17)), -math.cos(math.radians(17)), 0.0])
    foot = at + way * r * 0.985
    along = np.cross(Z, way)

    def arch(wide: float, high: float, off: float, colour) -> o.Part:
        spring = high - wide
        rim = [
            along * wide * math.cos(t) + Z * (spring + wide * math.sin(t))
            for t in np.linspace(0, math.pi, 11)
        ]
        corners = [foot + along * wide, *[foot + q for q in rim], foot - along * wide]
        return o.Part([q + way * off for q in corners], colour, out=way)

    glow, hot = industry.GLASS_GLOW, industry.GLASS_HOT
    kit.made(
        [
            arch(1.5, 3.7, 0.12, kit.shade(brick, 1.2)),
            arch(1.05, 3.1, 0.15, (60, 34, 26)),
            arch(0.95, 2.6, 0.17, glow),
            arch(0.6, 1.6, 0.19, hot),
        ]
    )
    for s, turn, long in ((-0.2, -0.4, 2.4), (-0.5, -1.0, 2.0)):
        start = foot + along * s + Z * 1.25
        end = start + (way + along * turn) * long - Z * 0.35
        o.note("bar", a=tuple(start), b=tuple(end), wide=0.09, rgb=[50, 46, 46])
        kit.made(kit.lump(end, 0.26, glow) + kit.lump(end + way * 0.1, 0.17, hot))


# Casks, vats and sugar ----------------------------------------------------------------------------------

HEADS = {"v": -Y, "u": X, "up": Z}


@o.catches(industry._cask)
def _cask(p, x, y, axis="v", wood=industry.OAK) -> None:
    out = HEADS[axis]
    middle = kit.spot(x, y) + Z * (0.6 if axis == "up" else 0.42)
    kit.made(kit.cask(middle, out, wood, industry.CASK_HEAD, industry.CASK_HOOP), still=True)


@o.catches(grand_food._drink_drum)
def _drink_drum(p, x, y, length, r, body, bands, band, open_end) -> None:
    """A great vat or a straw bale on its side, its end to the front, open on its dark inside or closed."""
    at = kit.spot(x, y) + Z * r
    front, back = at - Y * length / 2, at + Y * length / 2
    rings = [(back, r * 0.97), (at, r), (front, r * 0.97)]
    found = [part for part in o.round_body(rings, -Y, body, None, 18) if part.soft]
    for v in bands:
        ring = [(at + Y * (v + 0.07), r * 1.015), (at + Y * (v - 0.07), r * 1.015)]
        found += [part for part in o.round_body(ring, -Y, band, None, 18) if part.soft]
    if not open_end:
        kit.made(found + kit.disc(front, r * 0.97, kit.shade(body, 1.15), -Y, 0.0, 18), still=True)
        return
    found += kit.disc(front, r * 0.97, kit.shade(body, 0.9), -Y, 0.0, 18, inner=r * 0.86)
    deep = front + Y * 0.9
    ring = [(deep, r * 0.86), (front, r * 0.86)]
    for part in o.round_body(ring, -Y, kit.shade(body, 0.62), None, 18):
        if part.soft:
            part.at, part.n = part.at[::-1], -part.n
            found.append(part)
    kit.made(found + kit.disc(deep, r * 0.86, (52, 38, 30), -Y, 0.0, 18), still=True)


@o.catches(industry._sugar_loaf)
def _sugar_loaf(p, x, y, tall) -> None:
    high = tall / M
    paper, white = kit.shade(industry.SUGAR_BLUE, 1.45), industry.SUGAR_WHITE
    at = kit.spot(x, y)
    wrap = [(0, 0.23 * high), (0.7 * high, 0.09 * high)]
    tip = [(0.7 * high, 0.09 * high), (0.93 * high, 0.05 * high), (high, 0.0)]
    kit.made(kit.lathe(at, wrap, paper, sides=7) + kit.lathe(at, tip, white, sides=7))


@o.catches(industry._sugar_beet)
def _sugar_beet(p, x, y, length, depth, high) -> None:
    beet = industry.SUGAR_BEET
    lumps = [kit.shade(beet, k) for k in (0.82, 1.08, 0.94, 1.16)]
    body, many = kit.shade(beet, 0.92), round(length * depth * 3.2)
    at = kit.ground(x, y)
    heap = kit.heap(at, depth / 2, high, body, lumps, 0.22, many, 7, long=length - depth)
    kit.made(heap, still=True)


@o.catches(industry._sugar_siding)
def _sugar_siding(p, a, b) -> None:
    a, b = kit.ground(*a), kit.ground(*b)
    kit.siding(a, b, industry.SUGAR_SLEEPER)
    stop = kit.block(a + (0, -1.2, 0.7), a + (0.25, 1.2, 1.1), (200, 62, 48))
    for s in (-0.7, 0.7):
        stop += kit.block(a + (0.05, s - 0.1, 0), a + (0.25, s + 0.1, 0.8), (60, 52, 48))
    kit.made(stop, still=True)


@o.catches(industry._sugar_wagon)
def _sugar_wagon(p, x, y, load=(industry.SUGAR_BEET,)) -> None:
    """An open wagon of red-oxide planks on spoked wheels, heaped with its load."""
    at = kit.ground(x, y)
    side, dark = industry.SUGAR_WAGON, (52, 48, 48)
    found = kit.block(at + (-3, -1.2, 0.9), at + (3, 1.2, 1.9), side, kit.shade(side, 0.6))
    for z in (1.23, 1.57):
        found += kit.block(at + (-3, -1.22, z), at + (3, -1.2, z + 0.05), kit.shade(side, 0.65))
    for s in (-2.92, 0.0, 2.92):
        found += kit.block(at + (s - 0.07, -1.26, 0.9), at + (s + 0.07, -1.2, 1.9), dark)
    found += kit.block(at + (-3.1, -1.25, 0.72), at + (3.1, 1.25, 0.92), dark)
    colours = [
        load[(round(s * 3) + round(w * 4)) % len(load)]
        for s in np.linspace(-2.6, 2.6, 9)
        for w in (0.7, 0.2, -0.3, -0.75)
    ]
    most = max(set(colours), key=colours.count)
    top = at + Z * 1.85
    lumps = [kit.shade(c, k) for c in colours for k in (1.1, 0.92)]
    found += kit.heap(top, 1.08, 0.6, kit.shade(most, 0.82), lumps, 0.24, 46, 5, long=3.6)
    for s in (-1.8, 1.8):
        found += kit.wheel(at + (s, -0.95, 0.48), 0.48, (50, 44, 40), (70, 66, 66), 8)
    kit.made(found)


def _distilled(name: str, parts: list) -> list:
    where = kit.box_of((-3.4, 0.4), (0.0, 0.8), (3.2, 4.2))
    return kit.reworded(parts, industry.GILT, "DISTILLERY", taller=1.35, where=where, wider=1.08)


o.mends("distillery")(_distilled)


@o.catches(industry._shoe_stack)
def _shoe_stack(p, x, y, tall) -> None:
    """A square stack of brick: a plinth with a cream band, a tapering shaft banded alike and a black cap."""
    at = kit.ground(x, y)
    brick, trim = industry.SHOE_BRICK, industry.SHOE_TRIM
    high = tall * industry.CHIMNEY_SHARE / M

    def ring(half: float, z: float) -> np.ndarray:
        return at + np.array(
            [(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)]
        )

    def side(z: float) -> float:
        return 1.0 - 0.3 * (z - 2.6) / (high - 2.6)

    found = o.hexahedron(ring(1.3, 0.0), ring(1.3, 2.6), brick, None, finish="brick")
    found += o.hexahedron(ring(1.38, 2.3), ring(1.38, 2.62), trim, None)
    found += o.hexahedron(ring(1.0, 2.6), ring(0.7, high), brick, None, finish="brick")
    for up in (0.35, 0.7, 0.93):
        z = 2.6 + (high - 2.6) * up
        found += o.hexahedron(ring(side(z) + 0.05, z), ring(side(z) + 0.05, z + 0.3), trim, None)
    found += o.hexahedron(ring(0.9, high - 0.7), ring(0.9, high + 0.05), (60, 52, 50), (30, 28, 30))
    kit.made(found, still=True)
