"""The coaches of the first railways and from the 1870s to today (those between are in `carriages_2.py`): `car_passengers_1` and
`_3` to `_7`, full and with `_empty`, `car_mail_1` and `_3` to `_7` and `car_dining_3` to `_7`.

Each generation is after a coach of its years, at its true length: three stagecoach bodies in yellow and black on one frame, as
on the Liverpool & Manchester of 1834, a six-wheeler with compartments in green and cream, a
bogie coach in varnished teak, one in crimson and cream, one of fluted stainless steel and one of today in white with a red
stripe. The mail rides in purple all along and the dining car in umber and cream as long as that was worn.

Run with names after the folder: `-- OUT passengers_4 mail_7 passengers_5/empty`; `/quick` leaves the hidden faces in.
"""

import math
import random
import sys
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import coach_parts as cp
from car_parts import BLACK, SOOTY, TREAD, Era, guards, medal, shoes, small_print
from carriages_2 import luggage, mail_bags, rack
from coach_parts import Coach, Livery, Opening
from diesel_parts import flutes
from train_kit import REST, Paint, Train
from wagon_kit import deepen, flatten

COACHES = {
    1: Coach(Era(3, 2.86, 1.08, 1.04, 0.45, (-1.6, 1.6), 0.42, (0.82, 1.04), 0, 0, spokes=10, timber=True, couple=(0.8, 0.92)), 2.86, 1.08, 1.03, 1.74, 2.34, 2.6, 0.16, 3.0, 1.6, 0.0, 0.45),
    3: Coach(Era(3, 4.2, 1.26, 1.2, 0.53, (-2.85, 2.85), 0.5, (0.88, 1.12), 0, 0, spokes=10, timber=True), 4.2, 1.26, 1.1, 1.95, 2.72, 2.94, 0.4, 2.1, 2.85, 0.0, 0.53),
    4: Coach(Era(4, 9.37, 1.4, 1.2, 0.53, (-6.55, 6.55), 0.55, (0.9, 1.1), 0, 0), 9.37, 1.4, 1.06, 2.02, 2.86, 3.06, 0.8, 2.5, 6.55, 2.59, 0.53),
    5: Coach(Era(5, 9.8, 1.41, 1.2, 0.46, (-7.1, 7.1), 0.6, (0.86, 1.06), 0, 0), 9.8, 1.41, 1.0, 1.98, 2.84, 3.0, 0.8, 2.6, 7.1, 2.59, 0.46),
    6: Coach(Era(6, 12.55, 1.5, 1.2, 0.46, (-9.07, 9.07), 0.62, (0.86, 1.06), 0, 0), 12.55, 1.5, 0.98, 1.88, 2.7, 3.08, 0.92, 2.8, 9.07, 2.59, 0.46),
    7: Coach(Era(7, 12.58, 1.41, 1.2, 0.46, (-9.5, 9.5), 0.62, (0.86, 1.06), 0, 0), 12.58, 1.41, 0.95, 1.93, 2.86, 3.08, 0.9, 2.8, 9.5, 2.5, 0.46),
}  # fmt: skip
GOLD, WHITE, CREAM = Paint((222, 176, 84)), Paint((226, 226, 222)), Paint((232, 214, 172))
TEAK, DARK_TEAK, PALE_TEAK = Paint((142, 76, 34)), Paint((96, 50, 26)), Paint((176, 104, 50))
UMBER, PURPLE, VIOLET = Paint((92, 52, 32)), Paint((84, 46, 116)), Paint((112, 68, 150))
LEAD, STEEL_ROOF = Paint((156, 154, 148), "matte"), Paint((128, 130, 132), "matte")
BRIGHT = Paint((172, 176, 181), "paint")
RED, NIGHT = Paint((190, 28, 32)), Paint((46, 50, 56))
STAGE, LACQUER = Paint((226, 176, 48), "gloss"), Paint((44, 42, 46), "gloss")
STYLES = {4: "leaf", 5: "leaf", 6: "swing", 7: "frame"}


def compartments(n: int, pitch: float) -> list[Opening]:
    """A door between two lights at each compartment of an old coach."""
    out: list[Opening] = []
    for k in range(n):
        x = (k - (n - 1) / 2) * pitch
        out += [
            ("light", x - 0.73, x - 0.42),
            ("door", x - 0.33, x + 0.33),
            ("light", x + 0.42, x + 0.73),
        ]
    return out


def row(xs: list[float], half: float, kind: str = "tall") -> list[Opening]:
    return [(kind, x - half, x + half) for x in xs]


def both(*xs: float) -> list[float]:
    return sorted([-x for x in xs] + list(xs))


OPENINGS = {
    1: compartments(3, 1.88),
    3: compartments(5, 1.66),
    4: [("door", -9.05, -8.4), ("frosted", -8.12, -7.72), *row([-6.6 + 1.886 * k for k in range(8)], 0.66), ("frosted", 7.72, 8.12), ("door", 8.4, 9.05)],
    5: [("door", -9.4, -8.72), ("frosted", -8.4, -7.96), *row(both(1.5, 3.3, 5.1, 6.9), 0.62), ("door", -0.36, 0.36), ("frosted", 7.96, 8.4), ("door", 8.72, 9.4)],
    6: [("door", -12.0, -11.2), ("frosted", -10.8, -10.2), *row([-8.9 + 1.98 * k for k in range(10)], 0.76, "light"), ("light", 10.5, 11.3)],
    7: [("door", -12.2, -11.4), ("frosted", -10.95, -10.5), *row(both(1.0, 3.0, 5.0, 7.0, 9.0), 0.7, "tall"), ("frosted", 10.5, 10.95), ("door", 11.4, 12.2)],
}  # fmt: skip


def carriage(t: Train, n: int, p: Livery, openings: list[Opening], seed: float = 2.0) -> Coach:
    """Everything of a coach but what is inside it and written on it."""
    c = COACHES[n]
    cp.sides(t, c, p, openings, p.wood, seed)
    cp.shell_roof(t, c, p.roof, ribs=n == 6)
    cp.end_walls(t, c, p, n > 3)
    doors = [(a + b) / 2 for kind, a, b in openings if kind in ("door", "blank")]
    if n < 4:
        on_axles(
            t,
            c,
            p.lower.shaded(0.5),
            (-c.pivots, c.pivots) if n == 1 else (-c.pivots, 0.0, c.pivots),
        )
    else:
        for w in (-1, 1):
            cp.coach_bogie(t, w * c.pivots, c, STYLES[n])
        kits = {4: ((-2.6, -1.0, 1), (0.8, 2.6, -1)), 5: ((-3.2, -1.2, 1), (-0.4, 1.6, -1)), 6: ((-6.4, -3.6, 1), (-2.4, 0.4, -1), (2.0, 5.0, 1)), 7: ((-6.2, -3.6, 1), (-2.6, -0.4, -1), (1.4, 4.4, 1), (4.0, 6.2, -1))}[n]  # fmt: skip
        cp.under_coach(t, c, n < 6, kits)
        cp.buffers_and_hooks(t, c)
        cp.steps_under(t, c, [x for x in doors if abs(x) > c.pivots or n < 6])
    roof_things(t, n, c, p)
    return c


def on_axles(t: Train, c: Coach, wood: Paint, axles: Sequence[float]) -> None:
    """The frame of a coach without bogies: timber sills, spoked wheels in guards and boards to step on along both sides."""
    e = c.era
    low, high = e.sill
    with t.both_sides():
        t.timber(
            (-c.half + 0.12, c.half - 0.12), (0.93, 1.05), (low, high), wood, 0.008, 0.2, 3.0, 0.8
        )
        for z, y in ((0.52, c.wide + 0.1), (0.86, c.wide + 0.06)):
            t.box((-c.half + 0.35, c.half - 0.35), (y - 0.26, y), (z, z + 0.035), Paint((122, 98, 74), "matte"), 0.006)  # fmt: skip
        for x in (-3.6, -2.1, -0.75, 0.75, 2.1, 3.6) if len(axles) > 2 else (-2.4, -0.8, 0.8, 2.4):
            t.box((x - 0.02, x + 0.02), (1.06, 1.09), (0.5, low + 0.1), BLACK)
            t.box((x - 0.02, x + 0.02), (1.06, c.wide + 0.08), (0.5, 0.52), BLACK)
    for x in axles:
        t.wheels(x, e.r, Paint((112, 74, 48)), e.spokes, TREAD, spoke=(0.07, 0.05), boss=0.12, sides=28)  # fmt: skip
        with t.both_sides():
            guards(t, e, x)
            if x:
                shoes(t, e, x, (-1, 1))
    t.box((-c.half + 0.1, c.half - 0.1), (-0.6, 0.6), (low + 0.05, high - 0.02), SOOTY)
    cp.buffers_and_hooks(t, c)


def roof_things(t: Train, n: int, c: Coach, p: Livery) -> None:
    """Lamps and vents along a roof, or the ducts and coolers of a newer one."""
    top = c.eaves + c.rise
    if n == 1:
        return
    if n == 3:
        for k in range(5):
            x = (k - 2) * 1.66
            t.turned((x, 0, top - 0.03), (x, 0, 9), [(0, 0.15), (0.07, 0.13), (0.09, 0.09), (0.2, 0.08), (0.2, 0.12), (0.24, 0.1), (0.25, 0)], Paint((86, 84, 82), "iron"), 14, caps=False)  # fmt: skip
        return
    if n < 6:
        for k in range(8):
            x = -0.8 * c.half + 1.6 * c.half * k / 7
            for y in (-0.5, 0.5):
                z = top - 0.05
                t.turned((x - 0.16, y, z), (9, y, z), [(0, 0), (0.02, 0.07), (0.16, 0.1), (0.3, 0.07), (0.32, 0)], p.roof.shaded(0.86), 10, caps=False)  # fmt: skip
        return
    for x, half in ((-0.55 * c.half, 1.5), (0.5 * c.half, 1.7)):
        t.box(
            (x - half, x + half), (-0.62, 0.62), (top - 0.08, top + 0.05), p.roof.shaded(0.9), 0.04
        )
        for u in (-0.5, 0.5):
            t.turned((x + u * half, 0, top + 0.054), (x + u * half, 0, 9), [(0, 0.34), (0.04, 0.34), (0.04, 0.29), (0.01, 0.28), (0.01, 0)], BLACK, 18, caps=False)  # fmt: skip


def numbers(t: Train, c: Coach, n: int, told: str, ink: Paint) -> None:
    """The coach's number and its weight, low on both sides clear of its doors."""
    x = -3.0 if told.startswith("No 7") else 2.08 if n == 3 else c.half - 3.5
    small_print(t, (told, "TARE 34 T" if n < 6 else "44 t  88 seats"), c.wide + 0.005, x, c.foot + 0.26, 0.075 if n == 3 else 0.09, ink, "gill" if n < 6 else "narrow")  # fmt: skip


def three_bodies(t: Train, c: Coach, dark: Paint, line: Paint) -> None:
    """What makes a side three stagecoaches in a row: black drawn up between their round lower corners, a gilt line along it."""
    at, up = c.wide + 0.004, 0.5
    for m, ways in ((-1.5 * 1.88, (1,)), (-0.94, (-1, 1)), (0.94, (-1, 1)), (1.5 * 1.88, (-1,))):
        for w in ways:
            curve = [(m + w * 0.42 * (1 - math.sin(a)), c.foot + 0.02 + up * (1 - math.cos(a)) ** 0.8) for a in (math.pi / 2 * k / 8 for k in range(9))]  # fmt: skip
            with t.both_sides():
                for (u, z), (v, y) in pairwise(curve):
                    t.face([(u, at, c.foot + 0.02), (v, at, c.foot + 0.02), (v, at, y), (u, at, z)], dark, (0, 1, 0))  # fmt: skip
                t.pipe([(u, at, z) for u, z in curve], 0.012, line, 6, 0.0)


def passengers(n: int, full: bool = True) -> Train:
    t = Train()
    c, rng = COACHES[n], random.Random(n)
    doors = OPENINGS[n]
    if n == 1:
        p = Livery(STAGE, LACQUER, LACQUER, Paint((86, 76, 68), "matte"), GOLD, GOLD, STAGE)
        carriage(t, n, p, doors)
        cp.band(t, c, (c.waist - 0.03, c.waist - 0.006), GOLD)
        three_bodies(t, c, LACQUER, GOLD)
        for x, words in ((-1.88, "LIVERPOOL"), (0.0, "TRAVELLER"), (1.88, "MANCHESTER")):
            cp.title(t, words, c, x, c.light + 0.115, 0.085, GOLD, "clarendon", 1.4)
        cp.saloon(t, c, (-2.82, 2.82), 1.88, Paint((96, 104, 126), "matte"), full, rng, True)
        deck = rack(t, 1.593, 0.634, c.eaves, c.rise, (-0.52, -0.38, -0.24, 0.24, 0.38, 0.52))
        if full:
            luggage(t, deck)
        seat = Paint((138, 62, 54), "matte")
        t.box((-2.72, -2.3), (-0.5, 0.5), (deck, deck + 0.18), seat, 0.02)
        t.box((-2.78, -2.7), (-0.5, 0.5), (deck, deck + 0.46), seat.shaded(0.8), 0.02)
        return t
    if n == 3:
        p = Livery(Paint((32, 84, 54)), Paint((226, 212, 176)), Paint((226, 212, 176)), LEAD, GOLD, GOLD, Paint((122, 66, 36)))  # fmt: skip
        carriage(t, n, p, doors)
        cp.beading(t, c, p, [])
        for k in range(5):
            x = (k - 2) * 1.66
            cp.title(t, "1" if k in (1, 2) else "3", c, x, 1.5, 0.3, GOLD, "clarendon")
        cp.saloon(t, c, (-4.15, 4.15), 1.66, Paint((58, 76, 122), "matte"), full, rng, True)
    elif n == 4:
        p = Livery(TEAK, TEAK, TEAK, LEAD, PALE_TEAK, GOLD, DARK_TEAK, wood=True)
        carriage(t, n, p, doors)
        cp.title(t, "4172", c, 0.0, c.eaves - 0.14, 0.13, GOLD, "gill")
        for x in (-8.72, 8.72):
            cp.title(t, "1" if x < 0 else "3", c, x, 1.52, 0.3, GOLD, "gill")
        cp.saloon(t, c, (-7.55, 7.55), 1.886, Paint((112, 48, 46), "matte"), full, rng, True)
    elif n == 5:
        crimson = Paint((122, 24, 32))
        p = Livery(crimson, CREAM, crimson, STEEL_ROOF, GOLD, GOLD, Paint((214, 198, 158)))
        carriage(t, n, p, doors)
        for z in (c.waist - 0.02, c.light + 0.05):
            cp.band(t, c, (z - 0.02, z + 0.015), GOLD)
            cp.band(t, c, (z - 0.034, z - 0.02), BLACK)
        for x in (-9.06, 9.06):
            cp.title(t, "1" if x < 0 else "3", c, x, 1.46, 0.28, GOLD, "gill")
        cp.title(t, "24306", c, 7.4, 1.46, 0.12, GOLD, "gill")
        cp.saloon(t, c, (-7.8, 7.8), 1.95, Paint((112, 42, 44), "matte"), full, rng, True)
    elif n == 6:
        p = Livery(BRIGHT, BRIGHT, BRIGHT, Paint((168, 171, 175), "metal"), GOLD, SOOTY, Paint((120, 124, 128), "metal"))  # fmt: skip
        carriage(t, n, p, doors)
        ribbed(t, c, doors)
        blue = Paint((34, 66, 118))
        cp.band(t, c, (c.light + 0.1, c.eaves - 0.06), blue)
        cp.title(t, "SILVER ARROW", c, 0.0, c.light + 0.2, 0.15, WHITE, "gill", 3.4)
        cp.title(t, "5412", c, 10.6, c.waist - 0.12, 0.12, SOOTY, "gill")
        cp.saloon(t, c, (-9.9, 9.9), 1.98, Paint((52, 84, 128), "matte"), full, rng, False)
    else:
        p = Livery(WHITE, NIGHT, WHITE, Paint((172, 174, 176), "matte"), RED, SOOTY, NIGHT)
        carriage(t, n, p, doors)
        cp.band(t, c, (c.waist - 0.36, c.waist - 0.08), RED)
        door_paint(t, c, doors, RED)
        cp.title(t, "EXPRESS", c, -5.4, c.waist - 0.22, 0.17, WHITE, "block")
        for x in (-11.0, 11.0):
            cp.title(t, "2", c, x, c.waist - 0.62, 0.24, SOOTY, "block")
        cp.saloon(t, c, (-10.0, 10.0), 2.0, Paint((46, 78, 120), "matte"), full, rng, False)
    numbers(t, c, n, {3: "No 218", 4: "4172", 5: "24306", 6: "5412", 7: "61 51 20-70 354-2"}[n], p.ink if n < 7 else SOOTY)  # fmt: skip
    return t


def ribbed(t: Train, c: Coach, openings: list[Opening], over: bool = False) -> None:
    """The flutes along a stainless coach, under its windows and between its doors."""
    marks = sorted((a, b) for kind, a, b in openings if kind in ("door", "blank"))
    spans, at = [], -c.half + 0.05
    for a, b in marks:
        if a - at > 0.4:
            spans.append((at, a - 0.05))
        at = b + 0.05
    spans.append((at, c.half - 0.05))
    dull = Paint((176, 180, 186), "metal")
    for s in (-1, 1):
        flutes(t, s, c.wide, spans, (c.foot + 0.06, c.waist - 0.24), 9, dull)
        if over:
            flutes(t, s, c.wide, spans, (c.light + 0.1, c.eaves - 0.08), 3, dull)


def door_paint(t: Train, c: Coach, openings: list[Opening], paint: Paint) -> None:
    """The doors of a new coach in a colour of their own, for people to find them."""
    for kind, a, b in openings:
        if kind == "door":
            cp.band(t, c, (c.foot + 0.05, c.waist), paint, (a + 0.02, b - 0.02), 0.0045)


def mail(n: int) -> Train:
    """The travelling post office: small high lights over the sorting frames, wide doors for the bags, a box for late letters."""
    t = Train()
    c = COACHES[n]
    gilt = GOLD if n < 6 else WHITE
    half = c.half
    if n == 1:
        p = Livery(PURPLE, LACQUER, LACQUER, Paint((86, 76, 68), "matte"), GOLD, GOLD, GOLD)
        carriage(t, n, p, [("light", -2.5, -2.1), ("light", -1.75, -1.35), ("blank", -0.5, 0.5), ("light", 1.35, 1.75), ("light", 2.1, 2.5)])  # fmt: skip
        cp.band(t, c, (c.waist - 0.03, c.waist - 0.006), GOLD)
        three_bodies(t, c, LACQUER, GOLD)
        cp.title(t, "ROYAL MAIL", c, 0.0, c.light + 0.115, 0.09, GOLD, "clarendon", 1.6)
        cp.title(t, "MAIL", c, -1.88, 1.42, 0.26, GOLD, "clarendon", 1.0)
        medal(t, "mail", c.wide, 1.88, 1.42, 0.27, GOLD.shaded(0.8))
        t.box((-2.8, 2.8), (-0.12, 0.12), (c.foot + 0.1, c.light), Paint((150, 112, 72), "matte"))
        mail_bags(
            t,
            rack(t, 1.766, 0.732, c.eaves, c.rise, (-0.62, -0.42, -0.22, -0.02, 0.18, 0.38, 0.58)),
        )
        return t
    if n == 3:
        doors: list[Opening] = [("light", -3.7, -3.2), ("light", -2.8, -2.3), ("light", -1.9, -1.4), ("blank", -0.62, 0.62), ("light", 1.4, 1.9), ("light", 2.3, 2.8), ("light", 3.2, 3.7)]  # fmt: skip
    else:
        a = half - 3.4
        many = {4: 4, 5: 4, 6: 5, 7: 5}[n]
        xs = [1.9 + (a - 1.9) * (k + 0.5) / many for k in range(many)]
        doors = [("door", -half + 0.4, -half + 1.1), *row([-x for x in reversed(xs)], 0.34, "light"), ("blank", -0.85, 0.85), *row(xs, 0.34, "light"), ("blank", half - 2.5, half - 1.1)]  # fmt: skip
    paint = PURPLE if n < 6 else VIOLET
    p = Livery(paint, paint, paint, LEAD if n < 5 else STEEL_ROOF, gilt, gilt, gilt if n < 5 else Paint((150, 152, 156), "metal"))  # fmt: skip
    carriage(t, n, p, doors)
    if n < 6:
        for z in (c.waist - 0.03, c.light + 0.07, c.foot + 0.06):
            cp.band(t, c, (z - 0.012, z + 0.012), gilt)
    else:
        cp.band(t, c, (c.waist - 0.3, c.waist - 0.12), Paint((236, 206, 96)))
    tall = {3: 0.32, 4: 0.42, 5: 0.44, 6: 0.46, 7: 0.5}[n]
    z = (c.foot + c.waist) / 2 + (0.0 if n < 6 else -0.1)
    x = -(half * 0.46)
    cp.title(t, "MAIL", c, x, z, tall, gilt, "roman" if n < 5 else "gill" if n < 7 else "block", 2.4)  # fmt: skip
    r = {3: 0.36, 4: 0.4, 5: 0.42, 6: 0.42, 7: 0.42}[n]
    medal(t, "mail", c.wide, half * 0.5, z + (0.0 if n < 6 else 0.04), r, gilt.shaded(0.8))
    with t.both_sides():
        for w in (-1, 1):
            u = w * (0.88 if n == 3 else 1.16)
            t.box((u - 0.16, u + 0.16), (c.wide, c.wide + 0.03), (c.waist - 0.42, c.waist - 0.2), cp.BRASS, 0.01)  # fmt: skip
            t.box((u - 0.11, u + 0.11), (c.wide + 0.03, c.wide + 0.036), (c.waist - 0.3, c.waist - 0.27), SOOTY)  # fmt: skip
    floor = c.foot + 0.12
    t.box((-half + 0.05, half - 0.05), (-c.wide + 0.05, c.wide - 0.05), (floor - 0.06, floor), Paint((86, 74, 64), "matte"))  # fmt: skip
    frame = Paint((150, 112, 72), "matte")
    t.box((-half + 0.6, half - 0.6), (-0.12, 0.12), (floor, c.eaves), frame)
    with t.fine():
        for s in (-1, 1):
            for v in range(5):
                z0 = c.waist - 0.2 + 0.2 * v
                t.box((-half + 0.7, half - 0.7), tuple(sorted((s * 0.12, s * 0.135))), (z0, z0 + 0.03), frame.shaded(0.6))  # fmt: skip
    numbers(t, c, n, {3: "No 7", 4: "4911", 5: "80306", 6: "6105", 7: "61 51 00-90 112-8"}[n], gilt)
    return t


def dining(n: int) -> Train:
    """The dining car: a kitchen behind small frosted lights at one end and a saloon with laid tables at wide ones."""
    t = Train()
    c, rng = COACHES[n], random.Random(40 + n)
    half = c.half
    if n == 3:
        doors: list[Opening] = [("door", -4.05, -3.45), ("frosted", -3.2, -2.8), ("frosted", -2.6, -2.2), *row([-1.3, 0.2, 1.7], 0.6, "light"), ("light", 2.75, 3.2), ("door", 3.45, 4.05)]  # fmt: skip
        seats = (-2.05, 2.45)
        pitch = 1.5
    else:
        start = -half + {4: 5.6, 5: 5.8, 6: 7.6, 7: 7.6}[n]
        end = half - {4: 1.5, 5: 1.6, 6: 1.6, 7: 2.0}[n]
        many = {4: 6, 5: 6, 6: 8, 7: 8}[n]
        pitch = (end - start) / many
        xs = [start + pitch * (k + 0.5) for k in range(many)]
        small = [-half + 1.7 + 0.95 * k for k in range(int((start + half - 1.9) / 0.95))]
        doors = [("door", -half + 0.42, -half + 1.1), *[("frosted", x, x + 0.52) for x in small], *row(xs, min(0.74, pitch / 2 - 0.2), "tall" if n < 6 else "light"), ("door", half - 1.1, half - 0.42)]  # fmt: skip
        seats = (start, end)
    if n < 6:
        p = Livery(
            UMBER, CREAM, CREAM, LEAD if n < 5 else STEEL_ROOF, GOLD, GOLD, UMBER.shaded(1.15)
        )
        words, font = "DINING CAR", "roman"
    elif n == 6:
        p = Livery(BRIGHT, BRIGHT, BRIGHT, Paint((168, 171, 175), "metal"), GOLD, SOOTY, Paint((120, 124, 128), "metal"))  # fmt: skip
        words, font = "DINING CAR", "gill"
    else:
        wine = Paint((112, 26, 40))
        p = Livery(wine, NIGHT, WHITE, Paint((172, 174, 176), "matte"), GOLD, WHITE, NIGHT)
        words, font = "RESTAURANT", "block"
    carriage(t, n, p, doors, 3.0)
    if n == 4:
        cp.clerestory(t, c, p.roof, 0.86 * half)
    if n < 6:
        for z in (c.waist - 0.03, c.light + 0.07, c.foot + 0.06, c.waist - 0.72):
            cp.band(t, c, (z - 0.012, z + 0.012), GOLD)
        cp.title(
            t, words, c, 0.0 if n == 3 else 1.0, (c.foot + c.waist) / 2 + 0.03, 0.34, GOLD, font
        )
    elif n == 6:
        ribbed(t, c, doors)
        cp.band(t, c, (c.light + 0.1, c.eaves - 0.06), Paint((96, 52, 34)))
        cp.title(t, words, c, 1.0, c.light + 0.2, 0.16, GOLD, font)
    else:
        cp.band(t, c, (c.waist - 0.1, c.waist - 0.04), GOLD)
        cp.title(t, words, c, 1.5, (c.foot + c.waist) / 2 - 0.02, 0.42, WHITE, font)
    cp.saloon(t, c, seats, pitch, Paint((128, 44, 46), "matte"), True, rng, False, True)
    galley = Paint((150, 152, 150), "metal")
    t.box((-half + 1.4, seats[0] - 0.12), (-0.5, 0.5), (c.foot + 0.12, c.waist + 0.1), galley, 0.02)
    t.box((seats[0] - 0.12, seats[0] - 0.06), (-c.wide + 0.06, c.wide - 0.06), (c.foot + 0.12, c.eaves), Paint((124, 82, 50)))  # fmt: skip
    x, top = -half + 2.2, c.eaves + c.rise
    if n < 6:
        t.turned((x, 0.5, top - 0.2), (x, 0.5, 9), [(0, 0.09), (0.42, 0.09), (0.42, 0.15), (0.48, 0.14), (0.5, 0)], Paint((78, 74, 72), "iron"), 14, caps=False)  # fmt: skip
    numbers(
        t, c, n, {3: "No 12", 4: "4018", 5: "1016", 6: "8502", 7: "61 51 88-80 021-6"}[n], p.ink
    )
    return t


MAKERS = {"passengers": passengers, "mail": mail, "dining": dining}

if __name__ == "__main__":
    for told in REST[1:]:
        name, _, how = told.partition("/")
        kind, _, n = name.rpartition("_")
        t = passengers(int(n), how != "empty") if kind == "passengers" else MAKERS[kind](int(n))
        deepen(t, 1.2, 0.95)
        t.grime(0.26, 1.0)
        if how != "quick":
            flatten(t)
            t.drop_hidden(15.0)
        t.save(f"car_{kind}_{n}" + ("_empty" if how == "empty" else ""))
