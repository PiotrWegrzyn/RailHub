"""The Virginia & Truckee's No. 13 "Empire" of 1873 with her tender, as she is kept at Sacramento: a Mogul of Baldwin's in
wine red, vermilion, gold leaf and polished brass.

Shapes, sizes and colours are the old game's drawing's (`Empire` and `EmpireTender` in `trains.py`), which the user chose.
What that drawing left out, such as the gold line and spear on every spoke, the lead let in between them, the scrolls round
the tender's letters and all of the backhead, is off the same photos laid flat on her sides and looked at closer; they all
show her left side, and the right one is its mirror image. x is forward from each vehicle's middle, y to its left and z up
from the rails.
"""

import math
import random
import sys
from collections.abc import Callable, Sequence
from itertools import pairwise, product
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    BILLET,
    COPPER,
    POLISHED_COPPER,
    REST,
    STEEL,
    TYRE,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    circle,
    curved,
    grain,
    half_round,
    patches,
    rect,
    ribbon,
    rounded,
    spaced,
    strung,
)
from train_parts import (
    cock,
    dial,
    glass,
    heads,
    joint,
    leaf_spring,
    lined,
    nut,
    oil_can,
    only_afar,
    panel,
    side,
    valve,
)

WINE = Paint((66, 27, 34), "gloss")
SHADE = Paint((46, 22, 27), "gloss")
RED = Paint((216, 54, 38), "gloss")
JACKET = Paint((68, 78, 98), "gloss")
BLACK = Paint((38, 36, 40), "gloss")
FLAT = Paint((40, 38, 42))
DEEP = Paint((24, 22, 25))
SOOTY = Paint((44, 43, 45), "matte")
SOOT = Paint((20, 19, 19), "matte")
GEAR = Paint((36, 32, 35), "iron")
FORGED = Paint((60, 57, 60), "iron")
ROOF = Paint((120, 120, 110), "matte")
WHITE = Paint((242, 240, 232))
GOLD = Paint((240, 192, 92))
LINE = Paint((188, 142, 70))
"""Gold leaf where it stands on dark wood in a moulding's shade."""
BRASS = Paint((250, 194, 92), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
BRONZE = Paint((214, 158, 88), "metal")
PIPE = Paint((210, 128, 84), "metal")
MOTION = Paint((186, 187, 186))
TREAD = Paint((112, 107, 102), "iron")
GREEN = Paint((62, 92, 72), "matte")
FLOORING = Paint((112, 82, 54), "matte")
DECKING = Paint((74, 56, 50))
BEAM_WOOD = Paint((62, 36, 32), "gloss")
OAKEN = Paint((116, 72, 40))
CUSHION = Paint((70, 40, 34), "matte")
WINDOW = Paint((104, 118, 128), "window")
CORD = Paint((206, 200, 184), "matte")

DRIVERS = (0.3, -1.346, -2.623)
DRIVER_R = 0.61
MAIN = DRIVERS[1]
PONY, PONY_R = 2.318, 0.34
THROW, CRANK = 0.305, 63.0
"""How far out a crank's pin stands, and where the right side's is from straight ahead; the left one's is a quarter turn
behind it, a little down from straight ahead as she stands in the museum."""
CYLINDER = (1.035, 0.623, 0.284)
"""How far out a cylinder's middle is, how high and how big round."""
ENDS = (0.966, 1.91)
REACH = 1.621
"""From the middle of the big end to the crosshead's pin."""
SPOKES, SKEW = 12, 7.0
BARREL = (1.87, 0.652)
"""How high the boiler's middle is and how big round, ahead of the slope up to the firebox."""
WAIST = (1.965, 0.75)
SLOPE = (-1.27, -1.85)
SMOKEBOX = (1.09, 1.815)
SHELL = 0.612
BACKHEAD = -3.82
BOARDS = 1.58
NARROW, WIDE = 0.88, 1.3
"""How far out the running boards reach beside the boiler, and beside the cab."""
WIDENS = (-2.31, -2.65)
CAB = (-4.72, -3.045)
CAB_OUT = 1.25
DECK = 1.0
WELL = 0.62
"""Half the width of the way between the side floors of the cab, where her crew stand lower down before the fire."""


def _boiler(x: float) -> tuple[float, float]:
    """The boiler's middle and radius at x."""
    share = min(1.0, max(0.0, (SLOPE[0] - x) / (SLOPE[0] - SLOPE[1])))
    return tuple(a + (b - a) * share for a, b in zip(BARREL, WAIST, strict=True))


def _on_boiler(x: float, turn: float, out: float = 0.0) -> Vector:
    """A point on the boiler, `turn` degrees from its top down to the left."""
    z, r = (BARREL[0], SHELL) if x > SMOKEBOX[0] else _boiler(x)
    a = math.radians(turn)
    return Vector((x, (r + out) * math.sin(a), z + (r + out) * math.cos(a)))


def _away(x: float, turn: float) -> Vector:
    """The way out of the boiler there."""
    return _on_boiler(x, turn, 1.0) - _on_boiler(x, turn)


def _along_boiler(
    t: Train,
    xs: Sequence[float],
    turns: tuple[float, float],
    paint: Paint,
    out: float = 0.003,
    n: int = 5,
) -> None:
    """A band painted along the left of the boiler between two turns, laid to its round so that it takes the light alike."""
    marks = [turns[0] + (turns[1] - turns[0]) * i / n for i in range(n + 1)]
    for (a, b), (one, two) in product(pairwise(xs), pairwise(marks)):
        spots = ((a, one), (a, two), (b, two), (b, one))
        t.face([_on_boiler(x, turn, out) for x, turn in spots], paint, _away(a, (one + two) / 2))


def _turns(a: float, b: float, n: int) -> list[float]:
    return [math.radians(a + (b - a) * i / (n - 1)) for i in range(n)]


def _run(name: str, d: float) -> Callable[[float, float], Point]:
    """Where a spot of a drawing stands on the face "left", "right", "front" or "back" at `d`."""
    if name in ("left", "right"):
        return lambda u, v: (u, d, v)
    return lambda u, v: (d, u, v)


def _strip(
    t: Train,
    name: str,
    at: float,
    line: Sequence[tuple[float, float]],
    widths: Sequence[float] | float,
    paint: Paint,
    lift: float = 0.003,
    closed: bool = False,
) -> None:
    """A painted line whose width changes along it, on a face that stands at `at`: a scroll, a spear, the tail of a letter."""
    way = 1 if name in ("left", "front") else -1
    spots = [Vector(p) for p in line]
    if closed:
        spots.append(spots[0])
    n = len(spots)
    wide = [widths] * n if isinstance(widths, float) else list(widths)
    if closed and not isinstance(widths, float):
        wide.append(wide[0])
    lay = _run(name, at + way * lift)
    out = (0, way, 0) if name in ("left", "right") else (way, 0, 0)
    edges = []
    for i, p in enumerate(spots):
        before = spots[-2] if closed and i == 0 else spots[max(i - 1, 0)]
        after = spots[1] if closed and i == n - 1 else spots[min(i + 1, n - 1)]
        along = (after - before).normalized()
        across = Vector((-along.y, along.x)) * wide[i] / 2
        edges.append((p + across, p - across))
    for (a, b), (c, d) in pairwise(edges):
        quad = [lay(*p) for p in (a, b, d, c)]
        if (a - b).length < 1e-6:
            quad = [quad[0], *quad[2:]]
        elif (c - d).length < 1e-6:
            quad = quad[:3]
        t.face(quad, paint, out)


# The engine


def frames(t: Train) -> None:
    """The bar frames inside the wheels with a pedestal round each driving box, the springs over them and the levers that
    share the load from wheel to wheel, and the firebox standing between them with its ashpan."""
    out = (0.5, 0.58)
    with t.both_sides():
        t.box((-4.5, 1.15), out, (0.95, 1.045), GEAR, 0.008)
        t.box((1.1, 3.17), (0.44, 0.52), (0.82, 0.91), GEAR, 0.008)
        t.box((0.95, 3.17), (0.44, 0.52), (0.5, 0.58), GEAR, 0.008)
        t.bar([(0.55, 0.54, 0.44), (0.97, 0.5, 0.54)], 0.08, 0.08, GEAR)
        for x in DRIVERS:
            for a, b in ((-0.25, -0.155), (0.155, 0.25)):
                t.box((x + a, x + b), out, (0.42, 0.96), GEAR, 0.006)
            t.box((x - 0.31, x + 0.31), (0.49, 0.59), (0.335, 0.42), GEAR, 0.006)
            t.box((x - 0.15, x + 0.15), (0.46, 0.63), (0.43, 0.84), FORGED, 0.008)
            t.box((x - 0.06, x + 0.06), (0.49, 0.59), (0.84, 1.09), FORGED, 0.006)
            t.bolts([(x + a, 0.54, 0.335) for a in (-0.2, 0.2)], (0, 0, -1), FORGED, 0.022)
        for ahead, behind in pairwise(DRIVERS):
            t.box((behind + 0.25, ahead - 0.25), out, (0.44, 0.52), GEAR, 0.006)
        for x in DRIVERS:
            leaf_spring(t, x, (0.5, 0.58), 1.24, 0.42, (1.08, 1.205), FORGED, leaves=5, leaf=0.019)
        for ahead, behind in pairwise(DRIVERS):
            middle, half = (ahead + behind) / 2, (ahead - behind) / 2 - 0.42
            lever = [
                (-half - 0.05, 1.085),
                (0.0, 1.05),
                (half + 0.05, 1.085),
                (half + 0.05, 1.13),
                (0.05, 1.165),
                (-0.05, 1.165),
                (-half - 0.05, 1.13),
            ]
            t.sheet(
                "side", [(middle + u, v) for u, v in lever], (0.515, 0.565), FORGED, bevel=0.006
            )
            nut(t, (middle, 0.565, 1.11), (0, 1, 0), FORGED, 0.026)
            for way in (-1, 1):
                at = middle + way * half
                t.box((at - 0.016, at + 0.016), (0.525, 0.555), (1.05, 1.28), GEAR)
        for at in (DRIVERS[0] + 0.42, DRIVERS[-1] - 0.42):
            t.box((at - 0.016, at + 0.016), (0.525, 0.555), (1.0, 1.28), GEAR)

    back, front = BACKHEAD + 0.02, -1.93
    skin = GEAR.shaded(1.2)
    with t.both_sides():
        sides = [(0.69, 1.66), (0.64, 1.42), (0.53, 1.12), (0.47, 0.96), (0.47, 0.86)]
        for (a, b), (c, d) in pairwise(sides):
            t.face([(back, a, b), (front, a, b), (front, c, d), (back, c, d)], skin, (0, 1, -0.3))
        with t.fine():
            for z, y in ((1.5, 0.657), (1.36, 0.614), (1.24, 0.572)):
                row = [(p.x, y, z) for p in spaced((back + 0.08, 0), (front - 0.08, 0), 0.112)]
                heads(t, row, (0, 1, -0.3), skin.shaded(1.25), 0.013)
            seam = [(p.x, 0.47, 0.885) for p in spaced((back + 0.05, 0), (front - 0.05, 0), 0.07)]
            heads(t, seam, (0, 1, 0), skin.shaded(1.25))
            for x in (front - 0.03, back + 0.03):
                spots = [(x, 0.69 - (1.66 - z) * 0.21, z) for z in (1.62, 1.56, 1.5, 1.44, 1.38)]
                heads(t, spots, (0, 1, -0.3), skin.shaded(1.25), 0.012)
    for x, way in ((front, 1), (back, -1)):
        ring = [(x, y, z) for y, z in sides]
        t.face([*ring, *[(x, -y, z) for y, z in sides[::-1]]], skin, (way, 0, 0))
    for a, b in ((-3.75, -2.83), (-2.41, -1.97)):
        rows = [
            [(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)]
            for y, z in ((0.465, 0.87), (0.455, 0.68), (0.33, 0.38))
        ]
        rows[-1] = [(x + (0.1 if x == a else -0.1), y, z) for x, y, z in rows[-1]]
        t.loft(rows, SOOTY.shaded(0.8))
    for x, deep in ((0.93, 0.09), (-0.52, 0.08), (-4.1, 0.09)):
        t.box((x - deep / 2, x + deep / 2), (-0.5, 0.5), (0.9, 1.03), GEAR, 0.006)


def pony(t: Train) -> None:
    """The truck that leads her: one pair of cast plate wheels in a frame that swings on a long radius bar, its spring and
    the lever that shares its load with the first drivers."""

    def dish() -> None:
        plate = [(0.1, 0.277), (0.092, 0.262), (0.094, 0.222), (0.116, 0.19), (0.122, 0.17)]
        plate += [
            (0.116, 0.152),
            (0.103, 0.139),
            (0.14, 0.131),
            (0.158, 0.122),
            (0.158, 0.064),
            (0.154, 0.058),
        ]
        plate += [(0.168, 0.055)]
        t.turned((0, 0, 0), (0, 1, 0), [*plate, (0.168, 0.0)], RED, 32, caps=False)
        with t.faint(RED, 0.5):
            for y, (r0, r1), paint in (
                (0.1015, (0.219, 0.2095), WHITE),
                (0.1605, (0.121, 0.109), GOLD),
            ):
                rise = 0.0042 if paint is WHITE else 0.0
                t.turned((0, 0, 0), (0, 1, 0), [(y, r0), (y + rise, r1)], paint, 32, caps=False)
        with t.fine():
            t.turned((0, 0, 0), (0, 1, 0), [(0.1695, 0.009), (0.1695, 0.0)], SOOT, 8, caps=False)

    t.wheels(PONY, PONY_R, RED, 0, TREAD, WHITE, boss=0.1, sides=32, dress=dish)
    for s, name in ((1, "left"), (-1, "right")):
        at = s * (0.68 + 0.0922)

        def round_(p: Vector) -> Point:
            a, reach = (p.x - PONY) / 0.246, 0.236 + p.z - PONY_R
            return PONY + reach * math.sin(a), p.y, PONY_R + reach * math.cos(a)

        with t.fine(), t.bent(round_):
            t.lettering(
                "GRIFFIN WHEEL CO.  CHICAGO  ",
                name,
                at,
                (PONY, PONY_R),
                0.026,
                RED.shaded(1.12),
                "block",
                1.44,
                depth=0.0035,
                curves=0,
            )
    with t.both_sides():
        t.box((PONY - 0.42, PONY + 0.42), (0.5, 0.58), (0.4, 0.48), GEAR, 0.008)
        t.box((PONY - 0.1, PONY + 0.1), (0.47, 0.62), (0.22, 0.44), FORGED, 0.008)
        for a in (-0.15, 0.11):
            t.box((PONY + a, PONY + a + 0.04), (0.5, 0.58), (0.17, 0.41), GEAR)
        t.box((PONY - 0.17, PONY + 0.17), (0.51, 0.57), (0.14, 0.18), GEAR)
        t.bar([(PONY - 0.38, 0.5, 0.44), (1.35, 0.12, 0.38), (0.98, 0.05, 0.38)], 0.07, 0.05, GEAR)
        with t.fine():
            spots = [(PONY + a, 0.58, 0.44) for a in (-0.38, -0.24, 0.24, 0.38)]
            t.bolts(spots, (0, 1, 0), FORGED, 0.018)
    for x in (PONY - 0.4, PONY + 0.4):
        t.box((x - 0.035, x + 0.035), (-0.5, 0.5), (0.41, 0.48), GEAR, 0.006)
    t.box((PONY - 0.2, PONY + 0.2), (-0.5, 0.5), (0.46, 0.54), GEAR, 0.01)
    drum = [(0.0, 0.18), (0.06, 0.18), (0.07, 0.12), (0.3, 0.11)]
    t.turned((PONY, 0, 0.52), (PONY, 0, 9), drum, FORGED, 24)
    t.box((PONY - 0.2, PONY + 0.2), (-0.5, 0.5), (0.78, 0.86), GEAR, 0.01)
    t.bar([(PONY, 0, 0.74), (1.6, 0, 0.72), (1.0, 0, 0.86)], 0.07, 0.11, GEAR)
    t.tube((1.0, -0.09, 0.38), (1.0, 0.09, 0.38), 0.045, FORGED, 14)
    t.box((0.94, 1.06), (-0.44, 0.44), (0.42, 0.52), GEAR, 0.008)


def _gilt(t: Train, lead: Sequence[int], face: float) -> None:
    """The gold on a driver's spokes, in the wheel's own places as `Train.wheels` has them: along each a gold line edged
    white from the hub to a little diamond, and from that a thin spear to the rim. Between those of `lead` they lie on it."""
    for k in range(SPOKES):
        turn = SKEW + 360.0 * k / SPOKES
        a = math.radians(turn)
        along = Vector((math.cos(a), 0, math.sin(a)))
        across = Vector((-math.sin(a), 0, math.cos(a)))
        covered = k in lead or k - 1 in lead

        def lift(reach: float, on: bool = covered) -> float:
            deep = 0.075 + (0.05 - 0.075) * (reach - 0.135) / (0.5 - 0.135)
            bare = 0.0675 + deep / 2
            return max(bare, face if on and reach > 0.15 else 0.0) + 0.002

        def lay(
            u: float,
            v: float,
            more: float = 0.0,
            along: Vector = along,
            across: Vector = across,
            lift: Callable[[float], float] = lift,
        ) -> Vector:
            return along * u + across * v + Vector((0, lift(u) + more, 0))

        edge, half = 0.0125, 0.0085
        for sign in (-1, 1):
            t.face(
                [
                    lay(0.146, sign * half),
                    lay(0.299, sign * half),
                    lay(0.299, sign * edge),
                    lay(0.146, sign * edge),
                ],
                WHITE,
                (0, 1, 0),
            )
        t.face(
            [lay(0.146, -half), lay(0.299, -half), lay(0.299, half), lay(0.146, half)],
            GOLD,
            (0, 1, 0),
        )
        diamond = [(0.306, 0.0), (0.318, 0.0105), (0.338, 0.0), (0.318, -0.0105)]
        hollow = [(0.312, 0.0), (0.319, 0.0055), (0.329, 0.0), (0.319, -0.0055)]
        for i in range(4):
            j = (i + 1) % 4
            ring = [diamond[i], diamond[j], hollow[j], hollow[i]]
            t.face([lay(u, v) for u, v in ring], GOLD, (0, 1, 0))
        t.face([lay(0.336, -0.0035), lay(0.336, 0.0035), lay(0.487, 0.0)], GOLD, (0, 1, 0))


def _lead(t: Train, spaces: Sequence[int], face: float) -> None:
    """The lead run in flush between a driver's spokes across from its crank, in the wheel's own places, a round-ended hole
    left by the hub in each space."""
    step = 360.0 / SPOKES
    for k in spaces:
        middle = SKEW + step * (k + 0.5)
        near, far = 0.165, 0.507
        half = step / 2 + 0.4
        shape: Outline = []
        for reach, turns in ((near, (-1, 1)), (far, (1, -1))):
            for i in range(5):
                turn = math.radians(middle + half * (turns[0] + (turns[1] - turns[0]) * i / 4))
                shape.append((reach * math.cos(turn), reach * math.sin(turn)))
        turn = math.radians(middle)
        hole = []
        for u, v in (
            (0.176, -0.012),
            (0.24, -0.036),
            *arc(0.262, 0.0, 0.041, -70.0, 70.0, 8),
            (0.24, 0.036),
            (0.176, 0.012),
        ):
            hole.append(
                (u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn))
            )
        t.sheet("side", shape, (0.045, face), RED, [hole])


def drivers(t: Train) -> dict[float, dict[int, tuple[float, float]]]:
    """The six drivers in vermilion with their white tyres. Gives back where each axle's crank pins are."""
    pins = {}
    for x in DRIVERS:
        spaces = (3, 4, 5, 6, 7) if x == MAIN else (4, 5, 6)

        def dress(spaces: tuple[int, ...] = spaces) -> None:
            cap = [(0.13, 0.156), (0.152, 0.152), (0.158, 0.145), (0.158, 0.06)]
            t.turned(
                (0, 0, 0), (0, 1, 0), [*cap, (0.171, 0.054), (0.171, 0.0)], RED, 22, caps=False
            )
            _lead(t, spaces, 0.106)
            with t.fine():
                _gilt(t, spaces, 0.106)
                for r0, r1, paint in ((0.14, 0.125, GOLD), (0.1045, 0.0945, WHITE)):
                    ring = [(0.1605, r0), (0.1605, r1)]
                    t.turned((0, 0, 0), (0, 1, 0), ring, paint, 22, caps=False)

        pins[x] = t.wheels(
            x,
            DRIVER_R,
            RED,
            SPOKES,
            TREAD,
            WHITE,
            (0.07, 0.056),
            0.15,
            THROW,
            CRANK,
            pin=0.235 if x == MAIN else 0.13,
            sides=40,
            left=-90.0,
            skew=SKEW,
            dress=dress,
        )
    return pins


ARCH = [
    (0.664, -0.145),
    (0.645, -0.02),
    (0.634, 0.1),
    (0.598, 0.28),
    (0.513, 0.44),
    (0.368, 0.583),
    (0.18, 0.667),
    (0.0, 0.69),
]
"""One half of the line a fender takes over its wheel, out and up from the axle: upright beside the wheel, round over it."""


def fenders(t: Train) -> None:
    """The black fenders over the drivers under their half-round brass; the last two pairs' run into one brass tongue
    between them."""
    y0, y1 = 0.655, 0.835
    half = [Vector(p) for p in curved(ARCH, 2)]

    def line(x: float, front: float, back: float) -> list[tuple[float, float]]:
        """A fender's line over the axle at x, cut off where each side comes down to a height."""
        there = [(x + p.x, DRIVER_R + p.y) for p in half if DRIVER_R + p.y >= front]
        here = [(x - p.x, DRIVER_R + p.y) for p in half if DRIVER_R + p.y >= back]
        return there + here[-2::-1]

    meet = (DRIVERS[1] + DRIVERS[2]) / 2
    second, third = line(MAIN, 0.56, 0.8), line(DRIVERS[2], 0.8, 0.46)
    second[-1], third[0] = (meet, 0.785), (meet, 0.785)
    with t.both_sides():
        for x, path in (
            (DRIVERS[0], line(DRIVERS[0], 0.72, 0.46)),
            (MAIN, second),
            (DRIVERS[2], third),
        ):
            for (a, b), (c, d) in pairwise(path):
                quad = [
                    Vector((a, y0, b)),
                    Vector((c, y0, d)),
                    Vector((c, y1, d)),
                    Vector((a, y1, b)),
                ]
                away = Vector(((a + c) / 2 - x, 0, (b + d) / 2 - DRIVER_R))
                t.face(quad, BLACK, away)
                t.face([p - away.normalized() * 0.006 for p in quad], SOOTY, -away)
            rim = [(u, y1, v) for u, v in path]
            with only_afar(t, BLACK, 0.55):
                inner = [(x + (u - x) * 0.955, DRIVER_R + (v - DRIVER_R) * 0.955) for u, v in path]
                outer = [(x + (u - x) * 1.05, DRIVER_R + (v - DRIVER_R) * 1.05) for u, v in path]
                for (p, q), (r, s) in pairwise(list(zip(inner, outer, strict=True))):
                    t.face([(u, y1 + 0.001, v) for u, v in (p, q, s, r)], BRASS, (0, 1, 0))
            with t.fine():
                t.pipe(rim, 0.0125, BRASS, 5, 0.0)
                back = [(u, y0 + 0.004, v - 0.012) for u, v in path]
                t.bar(back, 0.03, 0.008, SOOTY, (0, 1, 0))
                for u, v in (path[0], path[-1]):
                    t.ball((u, y1, v), 0.0165, BRASS, 8)
            crown = max(path, key=lambda p: p[1])
            with t.fine():
                for a in (-0.3, 0.3):
                    foot = min(path, key=lambda p, a=a: abs(p[0] - x - a) + (p[1] < 1.0))
                    t.bar(
                        [(foot[0], 0.7, foot[1]), (foot[0], 0.62, crown[1] + 0.12)],
                        0.03,
                        0.008,
                        GEAR,
                        (1, 0, 0),
                    )
        with t.fine():
            tip = [(0.0, 0.0165), (0.03, 0.021), (0.05, 0.012), (0.06, 0.0)]
            t.turned((meet, y1, 0.8), (meet, y1, 0), tip, BRASS, 10, caps=False)


def _end(
    t: Train,
    at: float,
    way: int,
    y: tuple[float, float],
    square: tuple[float, float],
    block: tuple[float, float],
    pin: float,
    cups: Sequence[float],
) -> None:
    """A rod's end as Baldwin made it, laid level about its pin at `at`, the rod going off towards `way`: the brasses in a
    square case of brass with the round cap of the pin on it, the steel block that holds them, a key driven in between,
    bolts through the block and cups for the oil. `square` and `block` are how long and how high each is."""
    y0, y1 = y
    past = square[0] * 0.5
    a, b = sorted((at - way * past, at + way * past))
    half = square[1] / 2
    t.sheet("side", rect(a, b, -half, half, 0.012, 2), (y0, y1 + 0.004), BRASS, bevel=0.007)
    far = past + block[0]
    a, b = sorted((at + way * (past + 0.003), at + way * far))
    high = block[1] / 2
    t.sheet("side", rect(a, b, -high, high, 0.01, 2), (y0 - 0.002, y1 + 0.002), MOTION, bevel=0.006)
    cap = [(0.0, pin), (0.013, pin), (0.019, pin - 0.009), (0.0195, 0.0)]
    t.turned((at, y1 + 0.003, 0), (at, 9, 0), cap, STEEL, 20, caps=False)
    middle = (y0 + y1) / 2
    with t.fine():
        ring = [(0.0206, pin - 0.016), (0.0206, pin - 0.022)]
        t.turned((at, y1 + 0.003, 0), (at, 9, 0), ring, STEEL.shaded(0.6), 20, caps=False)
        key = at + way * (past + 0.004)
        t.box((key - 0.009, key + 0.009), (middle - 0.016, y1 + 0.009), (-0.02, 0.012), SOOT)
        t.bar(
            [
                (key, y1 + 0.004, -0.012),
                (key - way * 0.012, y1 + 0.02, 0.0),
                (key - way * 0.03, y1 + 0.02, 0.004),
            ],
            0.016,
            0.008,
            FORGED,
        )
        for share in (0.27, 0.73):
            u = at + way * (past + block[0] * share)
            for up in (-1, 1):
                nut(t, (u, middle, up * high), (0, 0, up), MOTION.shaded(0.86), 0.0165)
        for u in cups:
            top = half if abs(u) < past else high
            pot = [
                (0.0, 0.021),
                (0.007, 0.021),
                (0.01, 0.014),
                (0.015, 0.027),
                (0.054, 0.029),
                (0.062, 0.0),
            ]
            spot = (at + way * u, middle, top)
            t.turned(spot, (spot[0], middle, 9), pot, BRASS, 10, caps=False)


def rods(t: Train, pins: dict[float, dict[int, tuple[float, float]]]) -> None:
    """The motion outside her wheels: the coupling rods from the main pair to the first and the last, the connecting rods,
    the crossheads each sliding along one bar, and the bars with the yokes that hold them."""
    out, high, _ = CYLINDER
    for s in (-1, 1):
        crank = Vector((pins[MAIN][s][0], 0.0, pins[MAIN][s][1]))
        wrist = Vector((crank.x + math.sqrt(REACH**2 - (crank.z - high) ** 2), 0.0, high))
        with side(t, s):
            for x, way in ((DRIVERS[0], -1), (DRIVERS[2], 1)):
                a, b = pins[x][s], pins[MAIN][s]
                run = abs(b[0] - a[0])
                with t.moved(a[0], 0.0, a[1]):
                    shank = [(0.24, -0.036), (run / 2, -0.042), (run - 0.05, -0.036)]
                    shank += [(u, -v) for u, v in shank[::-1]]
                    flat = [(way * u, v) for u, v in shank]
                    t.sheet("side", flat, (0.952, 0.99), MOTION, bevel=0.006)
                    _end(t, 0.0, way, (0.945, 0.997), (0.135, 0.128), (0.155, 0.132), 0.048, (0.0,))
            with t.moved(crank.x, 0.0, crank.z):
                t.sheet("side", rect(-0.1, 0.1, -0.08, 0.08, 0.014, 2), (0.944, 0.998), MOTION)

            lean = math.degrees(math.atan2(crank.z - wrist.z, wrist.x - crank.x))
            with t.moved(crank.x, 0.0, crank.z, lean, "Y"):
                shank = [
                    (0.26, -0.058),
                    (REACH - 0.09, -0.043),
                    (REACH - 0.09, 0.043),
                    (0.26, 0.058),
                ]
                t.sheet("side", shank, (1.05, 1.096), MOTION, bevel=0.007)
                _end(t, 0.0, 1, (1.038, 1.108), (0.2, 0.172), (0.2, 0.19), 0.074, (0.0, 0.155))
                t.sheet(
                    "side",
                    rect(REACH - 0.17, REACH - 0.03, -0.052, 0.052, 0.012, 2),
                    (1.045, 1.1),
                    MOTION.shaded(0.93),
                    bevel=0.006,
                )
                t.tube((REACH, 0.98, 0), (REACH, 1.1, 0), 0.06, MOTION, 20)

            x, z = wrist.x, high
            plate = [(-0.17, 0.87), (0.215, 0.87), (0.215, 0.56), (0.18, 0.5), (0.1, 0.47)]
            plate += [
                (-0.03, 0.475),
                (-0.085, 0.53),
                (-0.09, 0.6),
                (-0.06, 0.68),
                (-0.075, 0.74),
                (-0.14, 0.79),
            ]
            shape = [
                (x + u, v)
                for u, v in rounded(
                    plate, [0, 0, 0.03, 0.04, 0.05, 0.05, 0.04, 0.03, 0.04, 0.04, 0.03], 3
                )
            ]
            t.sheet("side", shape, (1.098, 1.12), MOTION, bevel=0.006)
            t.sheet(
                "side",
                [
                    (x + u, v)
                    for u, v in (
                        (-0.17, 0.87),
                        (0.215, 0.87),
                        (0.2, 0.52),
                        (0.05, 0.5),
                        (0.05, 0.74),
                    )
                ],
                (0.95, 0.972),
                MOTION,
            )
            t.box((x + 0.12, x + 0.215), (0.97, 1.1), (0.52, 0.86), MOTION, 0.008)
            t.box((x - 0.204, x + 0.29), (0.94, 1.132), (0.905, 0.962), MOTION, 0.007)
            for a, b in ((0.94, 0.972), (1.1, 1.132)):
                t.box((x - 0.19, x + 0.276), (a, b), (0.83, 0.91), MOTION, 0.006)
            with t.fine():
                for u in (-0.172, -0.05, 0.075, 0.2):
                    nut(t, (x + u, 1.132, 0.933), (0, 1, 0), MOTION.shaded(0.88), 0.021)
                t.turned(
                    (x, 1.12, z),
                    (x, 9, z),
                    [
                        (0.0, 0.05),
                        (0.008, 0.05),
                        (0.012, 0.036),
                        (0.04, 0.036),
                        (0.043, 0.02),
                        (0.058, 0.018),
                        (0.06, 0.0),
                    ],
                    MOTION,
                    16,
                )
                t.turned(
                    (x + 0.012, 1.1205, 0.74), (x, 9, 0.74), [(0.0, 0.009), (0.0008, 0.0)], SOOT, 8
                )
                pot = [(0.0, 0.026), (0.006, 0.026), (0.01, 0.015), (0.018, 0.031), (0.055, 0.031)]
                pot += [(0.058, 0.036), (0.064, 0.036), (0.07, 0.01), (0.076, 0.009), (0.08, 0.0)]
                t.turned((x + 0.01, 1.035, 0.962), (x + 0.01, 1.035, 9), pot, BRASS, 12, caps=False)
                gland = [(0.0, 0.06), (0.03, 0.056), (0.034, 0.036)]
                t.turned((x + 0.215, out, z), (9, out, z), gland, MOTION, 18)
            t.tube((x + 0.15, out, z), (ENDS[0], out, z), 0.027, STEEL, 14)
            _pump(t, x)

    with t.both_sides():
        t.box((-0.2, ENDS[0] + 0.02), (0.985, 1.085), (0.852, 0.902), MOTION, 0.006)
        with t.fine():
            nut(t, (0.93, 1.085, 0.877), (0, 1, 0), MOTION.shaded(0.85), 0.019)
            nut(t, (-0.17, 1.02, 0.902), (0, 0, 1), FORGED, 0.018)
        yoke = [(0.5, 0.96), (0.56, 1.15), (0.93, 1.02), (1.12, 0.99), (1.12, 0.72)]
        yoke += [(1.07, 0.7), (0.96, 0.72), (0.9, 0.82), (0.6, 0.86)]
        slot = rect(0.983, 1.087, 0.85, 0.904)
        t.sheet("front", yoke, (-0.215, -0.165), BLACK, [slot], bevel=0.008)


def _pump(t: Train, wrist: float) -> None:
    """The pump that feeds her boiler, worked by the crosshead on its own stroke: a steel plunger on an arm, a brass barrel
    bolted up to the yoke, and the bent brass pipe that carries the water over to the riser."""
    y, z = 1.172, 0.846
    t.box((wrist + 0.16, wrist + 0.285), (1.118, 1.158), (0.81, 0.9), MOTION, 0.008)
    arm = [
        (-0.05, 0.0),
        (-0.05, 0.03),
        (0.005, 0.033),
        (0.02, 0.018),
        (0.2, 0.016),
        (0.205, 0.022),
        (0.23, 0.022),
        (0.23, 0.0),
    ]
    with t.fine():
        t.turned((wrist + 0.217, y, z), (-9, y, z), arm, MOTION, 14, caps=False)
        nut(t, (wrist + 0.217, y + 0.03, z), (0, 1, 0), MOTION, 0.024)
    t.tube((wrist + 0.0, y, z), (-0.16, y, z), 0.0265, STEEL, 16)
    lug = [
        (0.0, 0.122),
        (0.03, 0.112),
        (0.062, 0.05),
        (0.062, -0.05),
        (0.03, -0.112),
        (0.0, -0.122),
    ]
    lug += [(-u, v) for u, v in lug[1:5][::-1]]
    ring = [(y + u, z + v) for u, v in lug]
    t.sheet("front", ring, (-0.158, -0.124), FORGED.shaded(1.25), bevel=0.006)
    t.sheet("front", ring, (-0.186, -0.16), BRASS, bevel=0.005)
    with t.fine():
        for v in (-0.086, 0.086):
            nut(t, (-0.124, y, z + v), (1, 0, 0), MOTION.shaded(0.85), 0.017)
        gland = [(0.0, 0.05), (0.012, 0.05), (0.017, 0.036), (0.026, 0.03)]
        t.turned((-0.124, y, z), (9, y, z), gland, FORGED.shaded(1.25), 16)
    barrel = [
        (0.0, 0.046),
        (0.62, 0.046),
        (0.625, 0.052),
        (0.632, 0.052),
        (0.637, 0.044),
        (0.655, 0.04),
        (0.66, 0.0),
    ]
    t.turned((-0.18, y, z), (-9, y, z), barrel, BRASS, 18, caps=False)
    foot = (-0.597, y)
    t.box(
        (foot[0] - 0.09, foot[0] + 0.09),
        (y - 0.055, y + 0.055),
        (z + 0.03, z + 0.066),
        BRASS,
        0.006,
    )
    t.box(
        (foot[0] - 0.09, foot[0] + 0.09),
        (y - 0.055, y + 0.055),
        (z + 0.068, z + 0.092),
        BRASS,
        0.006,
    )
    with t.fine():
        for a, b in product((-0.068, 0.068), (-0.034, 0.034)):
            nut(t, (foot[0] + a, y + b, z + 0.092), (0, 0, 1), BRASS.shaded(0.85), 0.0125)
    bend = [(foot[0], y, z + 0.08), (foot[0], y, 1.085), (-0.5, 1.02, 1.085), (-0.45, 0.94, 1.085)]
    t.pipe(bend, 0.042, BRASS, 14, 0.075)
    with t.fine():
        t.turned(
            (-0.52, 1.05, 1.085), (-0.45, 0.94, 1.085), [(0.0, 0.05), (0.016, 0.05)], BRASS, 18
        )
        cock(t, (foot[0] + 0.07, y, z - 0.044), (0, 0, -1), 0.9)
    chest = [
        (-0.52, 0.93),
        (-0.33, 0.93),
        (-0.3, 0.98),
        (-0.3, 1.1),
        (-0.36, 1.155),
        (-0.47, 1.155),
        (-0.52, 1.1),
    ]
    t.sheet("side", chest, (0.76, 0.99), BLACK, bevel=0.016)
    t.box((-0.47, -0.35), (0.58, 0.8), (0.97, 1.08), GEAR, 0.01)
    riser = [
        (0.0, 0.052),
        (0.02, 0.052),
        (0.026, 0.04),
        (0.16, 0.04),
        (0.166, 0.054),
        (0.19, 0.054),
    ]
    riser += [
        (0.196, 0.04),
        (0.44, 0.038),
        (0.446, 0.05),
        (0.466, 0.05),
        (0.47, 0.04),
        (0.6, 0.036),
    ]
    riser += [(0.61, 0.05), (0.635, 0.05), (0.645, 0.036), (0.66, 0.02), (0.664, 0.0)]
    t.turned((-0.5, 0.76, 0.94), (-0.5, 0.76, 9), riser, BRASS, 12, caps=False)
    with t.fine():
        for h in (1.115, 1.395):
            for spot in around((-0.5, 0.76, h), (0, 0, 1), 0.044, 4, 45.0):
                nut(t, spot, (0, 0, 1), BRASS.shaded(0.85), 0.009)
    suck = [
        (-0.39, 0.87, 0.95),
        (-0.39, 0.86, 0.5),
        (-0.55, 0.7, 0.36),
        (-0.62, 0.56, 0.33),
        (-0.62, 0.36, 0.33),
    ]
    t.pipe(suck, 0.026, PIPE, 8, 0.08)
    with t.fine():
        t.turned((-0.39, 0.869, 0.9), (-0.39, 0.87, 9), [(0.0, 0.036), (0.035, 0.036)], PIPE, 8)


def valve_gear(t: Train) -> None:
    """What moves her valves: two eccentrics a side on the main axle, their rods, the links between the frames, and the
    rockers that carry it out to the long rods of the steam chests."""
    shaft = (-0.34, 0.86)
    with t.fine(), t.both_sides():
        for y, turn, foot in ((0.16, 160.0, 0.98), (0.29, -40.0, 0.7)):
            a = math.radians(turn)
            at = (MAIN + 0.07 * math.cos(a), DRIVER_R + 0.07 * math.sin(a))
            t.turned(
                (at[0], y - 0.035, at[1]),
                (at[0], 9, at[1]),
                [(0.0, 0.17), (0.07, 0.17)],
                FORGED,
                22,
            )
            t.turned(
                (at[0], y - 0.02, at[1]), (at[0], 9, at[1]), [(0.0, 0.19), (0.04, 0.19)], GEAR, 22
            )
            line = [(at[0] + 0.17, y, at[1] + 0.05), (-0.8, y, 0.74), (-0.5, y, foot)]
            t.bar([tuple(p) for p in curved(line, 4)], 0.03, 0.055, FORGED)
        link = curved([(-0.46, 0.64), (-0.415, 0.83), (-0.46, 1.02)], 4)
        t.bar([(p.x, 0.225, p.y) for p in link], 0.05, 0.07, STEEL, (1, 0, 0))
        t.bar([(-0.44, 0.32, 0.83), (-0.52, 0.32, 1.2)], 0.02, 0.04, FORGED)
        t.bar([(shaft[0], 0.38, shaft[1]), (-0.4, 0.32, 0.84)], 0.04, 0.05, FORGED, (0, 1, 0))
    t.tube((-0.56, -0.62, 1.21), (-0.56, 0.46, 1.21), 0.03, FORGED, 12)
    with t.both_sides():
        t.tube((shaft[0], 0.3, shaft[1]), (shaft[0], 0.965, shaft[1]), 0.034, FORGED, 14)
        t.box((shaft[0] - 0.08, shaft[0] + 0.08), (0.47, 0.74), (0.77, 0.96), GEAR, 0.02)
        arm = [*arc(*shaft, 0.06, 165.0, 375.0, 10), *arc(-0.305, 1.08, 0.036, 5.0, 175.0, 8)]
        t.sheet("side", arm, (0.945, 0.975), BLACK, bevel=0.005)
        with t.fine():
            nut(t, (shaft[0], 0.975, shaft[1]), (0, 1, 0), FORGED, 0.026)
            nut(t, (-0.305, 0.975, 1.08), (0, 1, 0), STEEL, 0.018)
        y, z = 0.93, 1.08
        rod = [(0.0, 0.026), (0.035, 0.026), (0.06, 0.0145), (0.7, 0.0145)]
        t.turned((-0.33, y, z), (9, y, z), rod, STEEL, 14)
        t.tube((0.35, y, z), (1.16, y, z), 0.0145, STEEL, 12)
        with t.fine():
            knuckle = [
                (0.0, 0.02),
                (0.012, 0.03),
                (0.035, 0.03),
                (0.045, 0.02),
                (0.06, 0.02),
                (0.07, 0.034),
            ]
            knuckle += [
                (0.1, 0.034),
                (0.11, 0.02),
                (0.125, 0.02),
                (0.135, 0.03),
                (0.158, 0.03),
                (0.17, 0.02),
            ]
            t.turned((0.42, y, z), (9, y, z), knuckle, STEEL, 8)
            for x in (0.445, 0.568):
                nut(t, (x, y + 0.028, z), (0, 1, 0), STEEL, 0.012)
            gland = [(0.0, 0.05), (0.02, 0.05), (0.026, 0.034), (0.055, 0.032), (0.058, 0.02)]
            t.turned((1.157, y, z), (-9, y, z), gland, STEEL, 16)
            for a in (-0.038, 0.038):
                nut(t, (1.137, y + a, z), (-1, 0, 0), STEEL.shaded(0.8), 0.009)
    reach = [(-0.56, -0.62, 1.42), (-0.9, -0.63, 1.43), (-2.9, -0.66, 1.43), (-3.4, -0.68, 1.6)]
    t.bar(reach, 0.018, 0.05, FORGED)
    lever = [(-0.59, 1.19), (-0.53, 1.19), (-0.54, 1.44), (-0.58, 1.44)]
    t.sheet("side", lever, (-0.64, -0.62), FORGED)


def cylinders(t: Train) -> None:
    """The cylinders in their wine jackets, each with a panel in gold and white bent round it, polished covers on their ends;
    the square steam chests on their blocks, lined in red and gold under a brass oil cup; and the casting between them that
    carries the smokebox, its red line drawn in to its waist."""
    y, z, r = CYLINDER
    back, front = ENDS
    long = front - back
    with t.both_sides():
        case = [(0.0, 0.27), (0.004, 0.288), (0.02, 0.3), (0.07, 0.301), (0.098, 0.296), (0.108, r)]
        case += [
            (long - 0.128, r),
            (long - 0.118, 0.296),
            (long - 0.09, 0.301),
            (long - 0.026, 0.3),
        ]
        case += [(long - 0.006, 0.29), (long, 0.274)]
        for a, b, paint in ((0, 6, BLACK), (5, 7, WINE), (6, 12, BLACK)):
            t.turned((back, y, z), (9, y, z), case[a:b], paint, 38, caps=False)
        cover = [
            (0.0, 0.275),
            (-0.006, 0.262),
            (-0.004, 0.25),
            (0.004, 0.24),
            (0.012, 0.12),
            (0.014, 0.0),
        ]
        t.turned((front, y, z), (9, y, z), cover, STEEL.as_("polish"), 36, caps=False)
        with t.fine():
            boss = [
                (0.012, 0.03),
                (0.022, 0.03),
                (0.028, 0.022),
                (0.05, 0.02),
                (0.056, 0.012),
                (0.057, 0.0),
            ]
            t.turned((front, y, z + 0.02), (9, y, z + 0.02), boss, BRASS, 14, caps=False)
            for a in (0.1, long - 0.12):
                hoop = [(a - 0.004, r + 0.004), (a, r + 0.0085), (a + 0.004, r + 0.004)]
                t.turned((back, y, z), (9, y, z), hoop, SHADE.shaded(1.3), 38, caps=False)
        rear = [
            (0.0, 0.272),
            (0.02, 0.27),
            (0.026, 0.25),
            (0.036, 0.12),
            (0.05, 0.08),
            (0.1, 0.074),
            (0.104, 0.045),
        ]
        t.turned((back, y, z), (0, y, z), rear, MOTION, 26)
        with t.fine():
            spots = around((back - 0.026, y, z), (-1, 0, 0), 0.232, 12, 15.0)
            t.bolts(spots, (-1, 0, 0), MOTION.shaded(0.85), 0.016)

        def wrap(turn: float, x: float, lift: float) -> Vector:
            a = math.radians(turn)
            return Vector((x, y + (r + lift) * math.cos(a), z + (r + lift) * math.sin(a)))

        def hug(
            ends: tuple[float, float], turns: tuple[float, float], n: int, paint: Paint, lift: float
        ) -> None:
            steps = [turns[0] + (turns[1] - turns[0]) * i / n for i in range(n + 1)]
            for a, b in pairwise(steps):
                quad = [
                    wrap(a, ends[0], lift),
                    wrap(a, ends[1], lift),
                    wrap(b, ends[1], lift),
                    wrap(b, ends[0], lift),
                ]
                t.face(
                    quad, paint, wrap((a + b) / 2, ends[0], 1.0) - wrap((a + b) / 2, ends[0], 0.0)
                )

        def frame(
            x: tuple[float, float],
            turns: tuple[float, float],
            wide: float,
            paint: Paint,
            lift: float,
        ) -> None:
            turn = math.degrees(wide / r)
            hug((x[0], x[0] + wide), turns, 14, paint, lift)
            hug((x[1] - wide, x[1]), turns, 14, paint, lift)
            for a in (turns[0], turns[1] - turn):
                hug((x[0] + wide, x[1] - wide), (a, a + turn), 1, paint, lift)

        x0, x1, turns = 1.1, 1.777, (-72.0, 36.0)
        with t.fine():
            frame((x0, x1), turns, 0.0165, GOLD, 0.0036)
            frame((x0 + 0.027, x1 - 0.027), (turns[0] + 5.4, turns[1] - 5.4), 0.0065, WHITE, 0.0036)
        with only_afar(t, WINE, 0.36):
            frame((x0 - 0.004, x1 + 0.004), (turns[0] - 0.8, turns[1] + 0.8), 0.055, GOLD, 0.0005)

        for x in (back + 0.06, front - 0.07):
            shape = [(0.0, 0.026), (0.03, 0.026), (0.035, 0.015), (0.06, 0.015)]
            t.turned((x, y, z - 0.292), (x, y, 0), shape, BRASS, 10)
            with t.fine():
                way = 1 if x < 1.4 else -1
                spout = [(x, y, z - 0.35), (x, y, z - 0.38), (x + way * 0.14, y, z - 0.395)]
                t.pipe(spout, 0.012, COPPER, 8, 0.03)
                t.tube((x, y - 0.03, z - 0.345), (x, y + 0.05, z - 0.345), 0.008, BRASS, 6)
        with t.fine():
            t.box(
                (back + 0.02, front - 0.04), (y + 0.044, y + 0.052), (z - 0.352, z - 0.337), FORGED
            )

    _chests(t)
    _saddle(t)


def _chests(t: Train) -> None:
    """The steam chests: a block cast to the cylinder, on it the chest between two gold lines each over a white one, and a
    stepped lid with its corners cut."""

    def cut(x: tuple[float, float], y: tuple[float, float], by: float) -> Outline:
        (a, b), (c, d) = x, y
        return [(a, c), (b, c), (b, d - by), (b - by, d), (a + by, d), (a, d - by)]

    def rise(plans: Sequence[tuple[float, Outline]], paint: Paint, lid: bool = False) -> None:
        for (z0, one), (z1, two) in pairwise(plans):
            n = len(one)
            for i in range(n):
                j = (i + 1) % n
                quad = [(*one[i], z0), (*one[j], z0), (*two[j], z1), (*two[i], z1)]
                middle = (Vector(one[i]) + Vector(one[j])) / 2 - Vector((1.46, 0.96))
                edge = Vector(one[j]) - Vector(one[i])
                out = Vector((edge.y, -edge.x))
                out = out if out.dot(middle) > 0 else -out
                lean = Vector(one[i]) - Vector(two[i])
                up = 1.0 if lean.length > (z1 - z0) else 0.0
                t.face(quad, paint, (out.normalized().x, out.normalized().y, up * 4))
        if lid:
            t.face([(*p, plans[-1][0]) for p in plans[-1][1]], paint, (0, 0, 1))

    with t.both_sides():
        y, z, _ = CYLINDER
        x0, x1 = 1.165, 1.77
        t.box((x0, x1), (0.53, 1.0), (0.79, 0.985), WINE, 0.008)
        curve = [(y + 0.302 * math.cos(a), z + 0.302 * math.sin(a)) for a in _turns(31, 118, 9)]
        side_ = [*curve, (0.86, 0.985), (1.252, 0.985), (1.252, 0.8)]
        t.sheet("front", side_, (x0, x1), WINE, bevel=0.006)
        for name, at in (("front", x1), ("back", x0)):
            line = [(0.625, 0.965), (1.232, 0.965), (1.232, 0.812)]
            line += [
                (y + 0.324 * math.cos(a), z + 0.324 * math.sin(a)) for a in _turns(35.5, 142, 14)
            ]
            line += [(0.7, 0.8), (0.625, 0.8)]
            with t.fine():
                _strip(t, name, at, line, 0.0085, RED, closed=True)
        with t.fine():
            _strip(
                t,
                "left",
                1.252,
                rect(x0 + 0.02, x1 - 0.02, 0.812, 0.965, 0.03, 4),
                0.0085,
                RED,
                closed=True,
            )
        with only_afar(t, WINE, 0.3):
            _strip(t, "left", 1.252, [(x0 + 0.01, 0.95), (x1 - 0.01, 0.95)], 0.05, RED, 0.0004)
            _strip(t, "left", 1.252, [(x0 + 0.01, 0.825), (x1 - 0.01, 0.825)], 0.05, RED, 0.0004)

        foot = cut((1.112, 1.808), (0.64, 1.288), 0.075)
        rise(
            [(0.985, foot), (1.004, foot), (1.01, cut((1.118, 1.802), (0.646, 1.282), 0.073))],
            BLACK,
            True,
        )
        strip = cut((1.142, 1.776), (0.655, 1.268), 0.07)
        with t.fine():
            rise(
                [(1.004, strip), (1.026, strip), (1.032, cut((1.15, 1.768), (0.66, 1.26), 0.067))],
                BRASS,
                True,
            )
        with only_afar(t, BLACK, 0.5):
            rise([(1.01, strip), (1.05, strip)], BRASS)
        body = cut((1.157, 1.76), (0.665, 1.255), 0.066)
        rise([(1.0, body), (1.24, body)], WINE)
        for z0, z1, paint in (
            (1.043, 1.055, GOLD),
            (1.062, 1.0675, WHITE),
            (1.187, 1.199, GOLD),
            (1.2045, 1.21, WHITE),
        ):
            band = cut((1.1536, 1.7634), (0.665, 1.2584), 0.0665)
            with t.fine():
                rise([(z0, band), (z1, band)], paint)
        band = cut((1.1566, 1.7604), (0.665, 1.2554), 0.0664)
        with only_afar(t, WINE, 0.36):
            rise([(1.03, band), (1.08, band)], GOLD)
            rise([(1.175, band), (1.222, band)], GOLD)
        lid = [
            (1.232, cut((1.142, 1.775), (0.65, 1.27), 0.071)),
            (1.262, cut((1.142, 1.775), (0.65, 1.27), 0.071)),
            (1.27, cut((1.15, 1.767), (0.658, 1.262), 0.068)),
            (1.272, cut((1.185, 1.732), (0.693, 1.227), 0.055)),
            (1.29, cut((1.193, 1.724), (0.701, 1.219), 0.052)),
        ]
        rise(lid, BLACK, True)
        t.face([(*p, 1.232) for p in lid[0][1]], BLACK, (0, 0, -1))
        x, w = 1.458, 0.945
        pot = [
            (0.0, 0.034),
            (0.01, 0.034),
            (0.016, 0.018),
            (0.03, 0.014),
            (0.05, 0.02),
            (0.062, 0.03),
        ]
        pot += [
            (0.082, 0.032),
            (0.1, 0.022),
            (0.108, 0.018),
            (0.112, 0.05),
            (0.12, 0.053),
            (0.128, 0.046),
        ]
        pot += [
            (0.19, 0.046),
            (0.196, 0.053),
            (0.204, 0.05),
            (0.21, 0.022),
            (0.222, 0.018),
            (0.232, 0.03),
        ]
        pot += [(0.246, 0.034), (0.254, 0.028), (0.256, 0.0)]
        t.turned((x, w, 1.288), (x, w, 9), pot, BRASS, 12, caps=False)
        with t.fine():
            for way in (-1, 1):
                a = Vector((x, w, 1.36))
                b = a + Vector((way * 0.075, way * 0.02, 0.0))
                t.tube(a, b, 0.0095, BRASS, 8)
                t.ball(b, 0.0275, BRASS, 10, 0.7)
            for a, b in product((1.215, 1.7), (0.72, 1.2)):
                nut(t, (a, b, 1.29), (0, 0, 1), FORGED, 0.0135)


def _saddle(t: Train) -> None:
    """The casting between the cylinders: two feet curving in to a waist, spread again under the smokebox."""
    back, front = 1.12, 1.84
    low = [
        (0.75, 0.5),
        (0.75, 0.84),
        (0.46, 1.04),
        (0.375, 1.12),
        (0.355, 1.2),
        (0.37, 1.28),
        (0.43, 1.38),
        (0.47, 1.47),
    ]
    low = [low[0], low[1], *[(p.x, p.y) for p in curved(low[2:], 3)]]
    half = SHELL - 0.012
    hug = [(half * math.sin(a), BARREL[0] - half * math.cos(a)) for a in _turns(50, -50, 15)]
    whole = [*low, *hug, *[(-u, v) for u, v in low[::-1]]]
    t.sheet("front", whole, (back, front), WINE, bevel=0.006)
    rim = [
        (0.402, 1.052),
        (0.389, 1.066),
        (0.346, 1.128),
        (0.323, 1.2),
        (0.33, 1.27),
        (0.354, 1.329),
    ]
    rim = [(p.x, p.y) for p in curved(rim, 3)]
    crest = [(0.646 * math.sin(a), BARREL[0] - 0.646 * math.cos(a)) for a in _turns(32.0, 6.9, 9)]
    pin = [(0.077, 1.052)]
    loop = [*rim, *crest, *pin]
    for name, at in (("front", front), ("back", back)):
        for s in (-1, 1):
            with t.fine():
                _strip(t, name, at, [(s * u, v) for u, v in loop], 0.0085, RED, closed=True)
        with only_afar(t, WINE, 0.3):
            for s in (-1, 1):
                edge = [(s * (u - 0.012), v) for u, v in rim]
                _strip(t, name, at, edge, 0.045, RED, 0.0004)
    with t.fine(), t.both_sides():
        for x in spaced((back + 0.06, 0), (front - 0.06, 0), 0.115):
            spot = Vector(
                (
                    x.x,
                    0.585 * math.sin(math.radians(43)),
                    BARREL[0] - 0.63 * math.cos(math.radians(43)),
                )
            )
            nut(t, spot, (0, 0.7, -0.7), FORGED, 0.014)
    with t.both_sides():
        t.pipe(
            [(1.46, 0.42, 1.33), (1.46, 0.56, 1.33), (1.46, 0.6, 1.18), (1.46, 0.74, 1.13)],
            0.065,
            WINE,
            14,
            0.08,
        )
        joint(t, (1.46, 0.592, 1.21), (1.46, 0.596, 1.19), 0.09, WINE, 6, 0.036, 18)


def boiler(t: Train) -> None:
    """The boiler in its jacket of blue-grey Russia iron, sloping up to the firebox, under brass bands with raised edges and
    a broad one of three rolls behind the smokebox; back in the cab it stands bare."""
    n = 48
    step = (SLOPE[1] - SLOPE[0]) / 4
    marks = [
        1.09,
        0.4,
        -0.14,
        -0.75,
        SLOPE[0] + 0.015,
        *(SLOPE[0] + step * i for i in range(5)),
        SLOPE[1] - 0.015,
        -2.4,
    ]
    rings = [[_on_boiler(x, 360.0 * i / n) for i in range(n)] for x in [*marks, CAB[1]]]
    for front, back in pairwise(rings):
        for i in range(n):
            j = (i + 1) % n
            t.face([front[i], front[j], back[j], back[i]], JACKET)
    bare = [
        [_on_boiler(x, 360.0 * i / n, -0.02) for i in range(n)] for x in (CAB[1], BACKHEAD + 0.03)
    ]
    for i in range(n):
        j = (i + 1) % n
        t.face([bare[0][i], bare[0][j], bare[1][j], bare[1][i]], SOOTY)

    for x in (-0.14, -1.22, -1.895, -2.97):
        z, r = _boiler(x)
        band = [(0.0, r + 0.001), (0.004, r + 0.0112), (0.013, r + 0.0112), (0.02, r + 0.0078)]
        band += [(0.038, r + 0.0078), (0.045, r + 0.0112), (0.054, r + 0.0112), (0.058, r + 0.001)]
        t.turned((x + 0.029, 0, z), (x - 9, 0, z), band, BRASS, n, caps=False)
        with t.fine(), t.both_sides():
            low, way = _on_boiler(x, 124.0, 0.018), _away(x, 124.0)
            t.box(
                (x - 0.03, x + 0.03),
                (low.y - 0.02, low.y + 0.02),
                (low.z - 0.045, low.z + 0.03),
                BRASS,
                0.004,
            )
            t.bolts([low + way * 0.012], tuple(way), FORGED, 0.013)
    broad = [(0.0, 0.653), (0.004, 0.668), (0.018, 0.677), (0.031, 0.669), (0.036, 0.676)]
    broad += [(0.05, 0.69), (0.0675, 0.695), (0.085, 0.69), (0.099, 0.676), (0.104, 0.669)]
    broad += [(0.117, 0.677), (0.131, 0.668), (0.135, 0.653)]
    t.turned((1.09, 0, BARREL[0]), (-9, 0, BARREL[0]), broad, BRASS, n, caps=False)

    stud = Paint((196, 196, 190), "metal")
    with t.fine(), t.both_sides():
        for a, b, turn in ((0.93, -0.1, 54.5), (-0.18, -1.18, 54.5), (-1.95, -2.93, 12.0)):
            spots = [_on_boiler(x.x, turn, 0.0005) for x in spaced((a, 0), (b, 0), 0.034)]
            heads(t, spots, tuple(_away(a, turn)), stud, 0.0062)
            edge = [
                _on_boiler(x, turn + d, 0.0012) for x, d in ((a, 1.3), (b, 1.3), (b, 1.8), (a, 1.8))
            ]
            t.face(edge, JACKET.shaded(0.55), _away(a, turn))
        climb = [(-1.26, 114.0), (-1.84, 102.7), (-2.93, 102.7)]
        for (a, one), (b, two) in pairwise(climb):
            count = int(abs(b - a) / 0.034)
            for k in range(1, count):
                share = k / count
                x, turn = a + (b - a) * share, one + (two - one) * share
                if abs(x + 1.895) > 0.035:
                    heads(t, [_on_boiler(x, turn, 0.0005)], tuple(_away(x, turn)), stud, 0.0062)


def smokebox(t: Train) -> None:
    """The smokebox in black varnish with her builder's plate on its sides, and its front: a ring of twelve bolts, a deeply
    dished door on two heavy hinges and in its middle the round plate with her number; the two white stays from it down to
    the deck."""
    (back, front), z, r = SMOKEBOX, BARREL[0], SHELL
    n = 48
    rings = [
        [(x, r * math.sin(math.tau * i / n), z + r * math.cos(math.tau * i / n)) for i in range(n)]
        for x in (front, 1.45, back)
    ]
    for ahead, behind in pairwise(rings):
        for i in range(n):
            j = (i + 1) % n
            t.face([ahead[i], ahead[j], behind[j], behind[i]], BLACK)
    lip = [
        (-0.05, r - 0.01),
        (-0.05, r + 0.014),
        (0.0, r + 0.016),
        (0.046, r + 0.016),
        (0.056, r + 0.006),
    ]
    lip += [(0.057, 0.6), (0.057, 0.503)]
    t.turned((front, 0, z), (9, 0, z), lip, BLACK, n, caps=False)
    door = [
        (0.057, 0.503),
        (0.07, 0.5),
        (0.078, 0.488),
        (0.074, 0.472),
        (0.066, 0.46),
        (0.078, 0.44),
    ]
    door += [
        (0.104, 0.408),
        (0.132, 0.378),
        (0.15, 0.354),
        (0.158, 0.336),
        (0.152, 0.322),
        (0.156, 0.308),
    ]
    door += [(0.178, 0.288), (0.196, 0.268), (0.203, 0.248), (0.203, 0.23)]
    t.turned((front, 0, z), (9, 0, z), door, BLACK, 36, caps=False)

    face = front + 0.057
    pale = BLACK.shaded(1.18)
    with t.fine():
        for p in around((face, 0, z), (1, 0, 0), 0.566, 12, 0.0):
            nut(t, p, (1, 0, 0), pale, 0.021)
        for a in (25.0, 85.0, 145.0, 205.0, 265.0, 325.0):
            to = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a))))
            if to.y > 0.7:
                continue
            at = Vector((face, 0, z))
            line = [at + to * 0.468 + Vector((0.03, 0, 0)), at + to * 0.545 + Vector((0.026, 0, 0))]
            t.bar(line, 0.05, 0.02, pale, tuple(Vector((1, 0, 0)).cross(to)))
            nut(t, at + to * 0.515 + Vector((0.036, 0, 0)), (1, 0, 0), pale, 0.018)
        lap = [
            _on_boiler(x, turn, 0.003)
            for x, turn in (
                (back + 0.02, 107.5),
                (front - 0.07, 107.5),
                (front - 0.07, 117.5),
                (back + 0.02, 117.5),
            )
        ]
        for s in (1, -1):
            plate = [Vector((p.x, s * p.y, p.z)) for p in lap]
            t.face(plate, BLACK.shaded(1.12), (0, s, -0.4))
            for k, turn in enumerate((109.8, 114.6)):
                row = [
                    _on_boiler(x.x + 0.027 * k, turn, 0.003)
                    for x in spaced((back + 0.05, 0), (front - 0.12, 0), 0.054)
                ]
                way = _away(back, turn)
                heads(
                    t,
                    [(p.x, s * p.y, p.z) for p in row],
                    (0, s * way.y, way.z),
                    BLACK.shaded(1.35),
                    0.0145,
                )
        for x in (back + 0.03, front - 0.03):
            for p in around((x, 0, z), (1, 0, 0), r + (0.0 if x < 1.4 else 0.016), 48, 3.75):
                if p.z > 1.4:
                    heads(t, [p], (0, p.y, p.z - z), BLACK.shaded(1.3), 0.011)
    for h in (-0.24, 0.26):
        wide = math.sqrt(0.5**2 - h**2)
        strap = [
            (face + 0.112, 0.255),
            (face + 0.1, 0.3),
            (face + 0.062, wide - 0.06),
            (face + 0.05, wide + 0.05),
        ]
        t.bar([(x, y, z + h) for x, y in strap], 0.022, 0.062, BLACK, (0, 0, 1))
        pin = (face + 0.04, wide + 0.07)
        t.tube((*pin, z + h - 0.055), (*pin, z + h + 0.055), 0.03, BLACK, 14)
        with t.fine():
            t.ball((*pin, z + h + 0.058), 0.024, pale, 10, 0.6)
            t.box(
                (face - 0.002, face + 0.045),
                (wide + 0.045, wide + 0.095),
                (z + h - 0.09, z + h - 0.055),
                BLACK,
                0.005,
            )
            t.bolts(
                [(face + 0.078, 0.35, z + h), (face + 0.062, wide - 0.05, z + h)],
                (1, 0, 0),
                pale,
                0.015,
            )

    at = front + 0.203
    rim = [
        (0.0, 0.236),
        (0.012, 0.236),
        (0.017, 0.231),
        (0.017, 0.2275),
        (0.0135, 0.2265),
        (0.0135, 0.0),
    ]
    t.turned((at, 0, z), (9, 0, z), rim, BLACK, 36, caps=False)
    flat = at + 0.0135
    with t.faint(BLACK, 0.35):
        for r0, r1 in ((0.2275, 0.2185), (0.174, 0.1665)):
            t.turned((flat, 0, z), (9, 0, z), [(0.002, r0), (0.0024, r1)], GOLD, 40, caps=False)

    def over(p: Vector) -> Point:
        a, reach = p.y / 0.196, 0.196 + p.z - z
        return p.x, reach * math.sin(a), z + reach * math.cos(a)

    def under(p: Vector) -> Point:
        a, reach = p.y / 0.196, 0.196 - p.z + z
        return p.x, reach * math.sin(a), z - reach * math.cos(a)

    with t.fine():
        for words, by, length in (
            ("BALDWIN LOCOMOTIVE WORKS", over, 0.72),
            ("PHILADELPHIA.", under, 0.37),
        ):
            with t.bent(by):
                t.lettering(
                    words,
                    "front",
                    flat + 0.0015,
                    (0.0, z),
                    0.031,
                    GOLD,
                    "clarendon",
                    length,
                    curves=1,
                )
    with t.faint(BLACK, 0.3):
        t.lettering("13", "front", flat + 0.0015, (0.0, z), 0.135, GOLD, "clarendon", bold=0.004)

    with t.both_sides():
        top, foot = Vector((1.708, 0.612, 2.04)), Vector((2.865, 0.6, DECK + 0.05))
        way = (foot - top).normalized()
        out = _away(1.708, 74.0)
        palm = [(-0.012, 0.082), (0.012, 0.082), (0.018, 0.074), (0.02, 0.0)]
        seat = _on_boiler(1.708, 74.0)
        t.turned(seat, seat + out, palm, BLACK, 22, caps=False)
        with t.fine():
            for p in around(seat + out * 0.018, tuple(out), 0.054, 3, 30.0):
                nut(t, p, tuple(out), pale, 0.016)
        t.pipe(
            [seat + out * 0.01, seat + out * 0.045 + way * 0.04, seat + out * 0.05 + way * 0.17],
            0.024,
            BLACK,
            12,
            0.03,
        )
        start = seat + out * 0.05 + way * 0.15
        t.tube(start, foot - way * 0.05, 0.0315, WHITE, 14)
        t.tube(foot - way * 0.06, foot, 0.027, BLACK, 12)
        t.box((2.74, 2.98), (0.51, 0.69), (DECK, DECK + 0.026), BLACK, 0.006)
        t.box((2.82, 2.93), (0.56, 0.64), (DECK + 0.026, DECK + 0.05), BLACK, 0.008)
        with t.fine():
            for x, y in ((2.775, 0.6), (2.95, 0.55), (2.95, 0.65)):
                nut(t, (x, y, DECK + 0.026), (0, 0, 1), pale, 0.018)
    _maker(t)


def _maker(t: Train) -> None:
    """The round plate of her makers on each side of the smokebox, its letters standing in brass out of black."""
    x, z, r = 1.42, BARREL[0], 0.155
    for s, name in ((1, "left"), (-1, "right")):
        at = SHELL - 0.022
        shape = [(0.0, r), (0.03, r), (0.036, r - 0.005), (0.036, r - 0.012)]
        t.turned((x, s * at, z), (x, s * 9, z), shape, BRASS, 34, caps=False)
        t.turned(
            (x, s * at, z),
            (x, s * 9, z),
            [(0.036, r - 0.012), (0.031, r - 0.014), (0.031, 0.0)],
            BLACK,
            34,
            caps=False,
        )
        flat = s * (at + 0.031)

        def over(p: Vector) -> Point:
            a, reach = (p.x - x) / 0.12, 0.12 + p.z - z
            return x + reach * math.sin(a), p.y, z + reach * math.cos(a)

        def under(p: Vector) -> Point:
            a, reach = (p.x - x) / 0.12, 0.12 - p.z + z
            return x + reach * math.sin(a), p.y, z - reach * math.cos(a)

        with t.fine():
            for words, by, length in (
                ("BALDWIN LOCOMOTIVE WORKS", over, 0.44),
                ("PHILADELPHIA", under, 0.24),
            ):
                with t.bent(by):
                    t.lettering(
                        words,
                        name,
                        flat,
                        (x, z),
                        0.022,
                        BRASS,
                        "narrow",
                        length,
                        depth=0.003,
                        curves=0,
                    )
            for words, v, high, length in (
                ("1873", 0.052, 0.032, 0.09),
                ("M. BAIRD & CO", 0.0, 0.028, 0.18),
                ("N° 3091", -0.05, 0.03, 0.12),
            ):
                t.lettering(
                    words,
                    name,
                    flat,
                    (x, z + v),
                    high,
                    BRASS,
                    "narrow",
                    length,
                    depth=0.003,
                    curves=0,
                )
            t.turned(
                (x, s * at, z),
                (x, s * 9, z),
                [(0.0325, 0.103), (0.0325, 0.1)],
                BRASS,
                28,
                caps=False,
            )
        with only_afar(t, BLACK, 0.4):
            t.turned(
                (x, s * at, z),
                (x, s * 9, z),
                [(0.0315, 0.13), (0.0315, 0.0)],
                BRASS,
                24,
                caps=False,
            )


def stack(t: Train) -> None:
    """The great spark-catching stack a wood burner needs: a bolted foot, a cone of eight riveted plates, an upright band
    round its mouth and over that a low dome of woven wire under iron straps."""
    x, black = 1.44, Paint((44, 41, 44), "gloss")
    foot = [
        (0.0, 0.345),
        (0.026, 0.345),
        (0.032, 0.338),
        (0.034, 0.262),
        (0.05, 0.236),
        (0.075, 0.226),
        (0.1, 0.225),
    ]
    t.seated(x, (BARREL[0], SHELL), foot, black, 0.075, 38, caps=False)
    neck = [
        (2.58, 0.225),
        (2.644, 0.225),
        (2.648, 0.335),
        (2.654, 0.345),
        (2.676, 0.345),
        (2.682, 0.335),
        (2.684, 0.3),
    ]
    neck += [(2.936, 0.3), (2.94, 0.31)]
    cone = [(2.94, 0.31), (3.2, 0.43), (3.5, 0.569), (3.8, 0.708), (4.0, 0.8)]
    band = [
        (4.0, 0.8),
        (4.002, 0.822),
        (4.012, 0.826),
        (4.034, 0.826),
        (4.04, 0.808),
        (4.286, 0.808),
    ]
    band += [(4.29, 0.818), (4.298, 0.822), (4.307, 0.818), (4.311, 0.808), (4.306, 0.792)]
    with t.tinted(patches(0.4, 0.1, 4.0)):
        t.turned((x, 0, 0), (x, 0, 1), neck, black, 38, caps=False)
        t.turned((x, 0, 0), (x, 0, 1), cone, black, 48, caps=False)
        t.turned((x, 0, 0), (x, 0, 1), band, black, 48, caps=False)

    slope = math.atan2(0.8 - 0.31, 4.0 - 2.94)
    dark, rim = black.shaded(0.6), black.shaded(1.35)
    with t.fine():
        for turn in (11.0, 71.0, 131.0, 191.0, 251.0, 311.0):
            a = math.radians(turn)
            out = Vector((math.cos(a), math.sin(a), 0))
            aside = Vector((-math.sin(a), math.cos(a), 0))
            away = out * math.cos(slope) - Vector((0, 0, math.sin(slope)))
            line = [Vector((x, 0, h)) + out * (0.31 + (h - 2.94) * 0.4623) for h in (2.945, 3.995)]
            edge = [
                p + away * 0.0012 + aside * w
                for p, w in zip((*line, *line[::-1]), (0.02, 0.02, 0.025, 0.025), strict=True)
            ]
            t.face(edge, dark, away)
            row = [line[0].lerp(line[1], (i + 0.5) / 27) + away * 0.0004 for i in range(27)]
            heads(t, row, tuple(away), rim, 0.0085)
            heads(
                t,
                [(x + out.x * 0.3, out.y * 0.3, h) for h in (2.73, 2.79, 2.85, 2.91)],
                tuple(out),
                rim,
                0.009,
            )
        for h, n, r, big in ((4.023, 64, 0.826, 0.0135), (2.956, 40, 0.3175, 0.0085)):
            for spot in around((x, 0, h), (0, 0, 1), r, n):
                heads(t, [spot], (spot.x - x, spot.y, 0), rim, big)
        for turn in range(15, 375, 45):
            a = math.radians(turn)
            nut(t, (x + 0.3125 * math.cos(a), 0.3125 * math.sin(a), 2.648), (0, 0, -1), rim, 0.013)
            y = 0.305 * math.sin(a)
            h = BARREL[0] + math.sqrt(SHELL**2 - y**2) + 0.028
            nut(t, (x + 0.305 * math.cos(a), y, h), (0, y / SHELL, 1), rim, 0.017)
    a = math.radians(137.0)
    lug = Vector((x + 0.355 * math.cos(a), 0.355 * math.sin(a), 2.66))
    t.box(
        (lug.x - 0.028, lug.x + 0.028), (lug.y - 0.028, lug.y + 0.028), (2.59, 2.684), black, 0.008
    )

    wire, iron = Paint((58, 54, 52), "matte"), Paint((84, 80, 78), "iron")
    rise = [
        (4.306, 0.792),
        (4.332, 0.74),
        (4.364, 0.65),
        (4.395, 0.54),
        (4.421, 0.42),
        (4.441, 0.28),
        (4.452, 0.13),
        (4.454, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), rise, wire, 38, caps=False)

    def height(r: float) -> float:
        for (z0, a), (z1, b) in pairwise(rise):
            if b <= r <= a:
                return z0 + (z1 - z0) * (a - r) / (a - b)
        return rise[0][0]

    with t.fine():
        thread = Paint((90, 84, 79), "matte")
        for u in spaced((-0.75, 0), (0.75, 0), 0.05):
            half = math.sqrt(0.785**2 - u.x**2)
            cuts = [half * (2 * i / 6 - 1) for i in range(7)]
            for turned_ in (False, True):
                line = []
                for v in cuts:
                    p = (u.x, v) if turned_ else (v, u.x)
                    line.append(Vector((x + p[0], p[1], height(math.hypot(*p)) + 0.004)))
                for a, b in pairwise(line):
                    wide = Vector((0, 0, 1)).cross(b - a).normalized() * 0.0042
                    t.face([a + wide, a - wide, b - wide, b + wide], thread, (0, 0, 1))
    for k in range(12):
        a = math.radians(30.0 * k)
        out = Vector((math.cos(a), math.sin(a), 0))
        line = [
            Vector((x, 0, height(r) + 0.007)) + out * r for r in (0.13, 0.3, 0.46, 0.62, 0.74, 0.79)
        ]
        t.bar(line, 0.042, 0.009, iron)
        with t.fine():
            for r in (0.24, 0.5, 0.735):
                t.bolts([Vector((x, 0, height(r) + 0.011)) + out * r], (0, 0, 1), iron, 0.0105)
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(4.44, 0.152), (4.462, 0.152), (4.468, 0.144), (4.468, 0.118), (4.458, 0.112)],
        iron,
        24,
        caps=False,
    )
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [(4.458, 0.112), (4.462, 0.03), (4.47, 0.024), (4.472, 0.0)],
        wire.shaded(0.8),
        24,
        caps=False,
    )
    with t.fine():
        t.bar([(x - 0.15, 0.0, 4.47), (x + 0.15, 0.0, 4.47)], 0.034, 0.008, iron)
        clasp = [
            (x + 0.76, 0.0, 4.33),
            (x + 0.822, 0.0, 4.322),
            (x + 0.834, 0.0, 4.3),
            (x + 0.838, 0.0, 4.075),
        ]
        t.bar(clasp, 0.05, 0.012, iron, (0, 1, 0))
        t.box((x + 0.806, x + 0.85), (-0.042, 0.042), (4.05, 4.1), iron, 0.006)
        for y in (-0.05, 0.05):
            t.tube((x - 0.8, y - 0.03, 4.3), (x - 0.8, y + 0.03, 4.3), 0.018, iron, 10)

    middle = Vector((x, 0, 2.812))
    out = Vector((0, 1, 0))
    cover = [
        (0.27, 0.13),
        (0.312, 0.13),
        (0.318, 0.124),
        (0.318, 0.104),
        (0.322, 0.1),
        (0.385, 0.1),
        (0.396, 0.094),
        (0.402, 0.08),
        (0.404, 0.0),
    ]
    t.turned(middle, middle + out, cover, black.shaded(1.08), 26, caps=False)
    with t.fine():
        for p in around(middle + out * 0.318, tuple(out), 0.1155, 8, 22.5):
            t.bolts([p], tuple(out), rim, 0.0085)
        t.turned(
            middle,
            middle + out,
            [(0.403, 0.03), (0.412, 0.028), (0.418, 0.017), (0.448, 0.016), (0.452, 0.0)],
            black,
            12,
            caps=False,
        )
        t.bar(
            [
                middle + Vector((0.03, 0.44, 0.02)),
                middle + Vector((-0.05, 0.44, -0.028)),
                middle + Vector((-0.085, 0.452, -0.04)),
            ],
            0.02,
            0.018,
            black.shaded(1.2),
            (0, 1, 0),
        )


def _scroll(
    t: Train,
    name: str,
    at: float,
    spots: Sequence[Point],
    paint: Paint = GOLD,
    n: int = 2,
    lift: float = 0.003,
) -> None:
    """A brush stroke through some spots of a face, each (across, up, how wide the stroke is there)."""
    run = curved(spots, n)
    _strip(t, name, at, [(p.x, p.y) for p in run], [max(p.z, 0.0) for p in run], paint, lift)


CROSS = [
    [
        (30, 40, 14),
        (72, 54, 20),
        (110, 92, 28),
        (116, 138, 36),
        (95, 176, 40),
        (60, 188, 34),
        (28, 168, 22),
        (6, 140, 12),
        (0, 112, 0),
    ],
    [(8, 168, 3), (38, 205, 10), (86, 216, 14), (116, 240, 12), (128, 280, 12), (133, 316, 4)],
    [(25, 345, 26), (60, 374, 34), (94, 352, 22), (112, 322, 4)],
    [(128, 312, 4), (98, 288, 12), (72, 316, 4)],
    [(318, 120, 8), (250, 130, 12), (188, 110, 17), (150, 72, 20), (130, 28, 6)],
    [
        (318, 118, 6),
        (337, 72, 13),
        (320, 30, 18),
        (282, 13, 27),
        (250, 28, 34),
        (247, 56, 26),
        (266, 74, 6),
    ],
    [(206, 46, 4), (176, 46, 19), (157, 74, 14), (164, 106, 4)],
]
"""A quarter of the gold cross on her headlight's sides, brush stroke by brush stroke, in 3200ths of a metre."""


def _cross(t: Train, name: str, at: float, middle: tuple[float, float]) -> None:
    """The cross of scrolls and lilies in gold leaf."""
    u, v = middle
    k = 1 / 3200
    with t.fine():
        for stroke in CROSS:
            for a, b in product((-1, 1), (-1, 1)):
                _scroll(
                    t, name, at, [(u + a * p[0] * k, v + b * p[1] * k, p[2] * k) for p in stroke]
                )
        for b in (-1, 1):
            stem = [(0, 462, 0), (0, 405, 46), (0, 352, 54), (0, 300, 30), (0, 238, 0)]
            _scroll(t, name, at, [(u, v + b * p[1] * k, p[2] * k) for p in stem], n=2)
            spear = [
                (430, 0, 0),
                (386, 0, 24),
                (354, 0, 58),
                (326, 0, 12),
                (284, 0, 22),
                (252, 0, 10),
                (214, 0, 0),
            ]
            _scroll(t, name, at, [(u + b * p[0] * k, v, p[2] * k) for p in spear], n=1)
        boss = [(0, 55, 0), (0, 44, 46), (0, 20, 72), (0, -20, 72), (0, -44, 46), (0, -55, 0)]
        _scroll(t, name, at, [(u, v + p[1] * k, p[2] * k) for p in boss], n=1)
    with only_afar(t, SHADE, 0.42):
        ground = [
            (0, 440, 10),
            (0, 200, 250),
            (0, 110, 560),
            (0, -110, 560),
            (0, -200, 250),
            (0, -440, 10),
        ]
        _scroll(t, name, at, [(u, v + p[1] * k, p[2] * k) for p in ground], n=1, lift=0.0004)


def headlight(t: Train) -> None:
    """The big oil headlight, a box in dark wine lined red, gold and white with a cross of gold leaf on its doors, the glass
    in a deep rim before a copper mirror, and over its hollow roof a barrel for the smoke to leave by. It stands on a shelf
    edged in brass on two forgings, whose tongues lie bolted on the smokebox."""
    x0, x1, half, z0, z1 = 2.01, 2.505, 0.325, 2.655, 3.312
    eye = 2.985
    skin = SHADE.shaded(1.12)
    for quad, out in (
        ([(x0, half, z0), (x1, half, z0), (x1, half, z1), (x0, half, z1)], (0, 1, 0)),
        ([(x0, -half, z0), (x1, -half, z0), (x1, -half, z1), (x0, -half, z1)], (0, -1, 0)),
        ([(x0, -half, z0), (x0, half, z0), (x0, half, z1), (x0, -half, z1)], (-1, 0, 0)),
    ):
        t.face(quad, skin, out)
    t.sheet("front", rect(-half, half, z0, z1), (x1 - 0.012, x1), skin, [circle(0, eye, 0.29, 40)])
    t.box((1.93, 2.53), (-0.352, 0.352), (2.615, z0), skin.shaded(0.85), 0.007)
    with t.fine(), t.both_sides():
        for x in (x0, x1):
            t.box(
                (x - 0.006, x + 0.006),
                (half - 0.006, half + 0.004),
                (z0, z1),
                skin.shaded(0.8),
                0.003,
            )
            way = 1 if x == x1 else -1
            spots = [(x - way * 0.013, half + 0.0005, z0 + 0.03 + 0.073 * i) for i in range(9)]
            heads(t, spots, (0, 1, 0), skin.shaded(1.9), 0.0052)

    rim = [
        (0.0, 0.32),
        (0.01, 0.32),
        (0.016, 0.314),
        (0.018, 0.298),
        (0.024, 0.302),
        (0.066, 0.302),
    ]
    rim += [
        (0.07, 0.309),
        (0.082, 0.31),
        (0.092, 0.306),
        (0.098, 0.296),
        (0.096, 0.284),
        (0.08, 0.279),
    ]
    t.turned((x1, 0, eye), (9, 0, eye), rim, BLACK, 36, caps=False)
    mirror = [
        (0.08, 0.279),
        (0.05, 0.277),
        (0.0, 0.262),
        (-0.06, 0.232),
        (-0.12, 0.186),
        (-0.165, 0.13),
    ]
    mirror += [(-0.19, 0.07), (-0.197, 0.0)]
    t.turned((x1, 0, eye), (9, 0, eye), mirror, POLISHED_COPPER, 28, caps=False)
    pane = [(0.09, 0.283), (0.104, 0.2), (0.111, 0.1), (0.113, 0.0)]
    t.turned((x1, 0, eye), (9, 0, eye), pane, WINDOW, 28, caps=False)
    with t.fine():
        for (a, r0), (b, r1), paint in (
            ((0.012, 0.3205), (0.0172, 0.313), GOLD),
            ((0.0178, 0.312), (0.0195, 0.2995), GOLD),
            ((0.0995, 0.2945), (0.0985, 0.2865), RED),
        ):
            t.turned(
                (x1, 0, eye), (9, 0, eye), [(a + 0.001, r0), (b + 0.001, r1)], paint, 36, caps=False
            )
        burner = [
            (2.72, 0.05),
            (2.76, 0.05),
            (2.765, 0.03),
            (2.85, 0.028),
            (2.856, 0.045),
            (2.885, 0.045),
            (2.89, 0.022),
        ]
        t.turned((2.4, 0, 0), (2.4, 0, 1), burner, BRASS, 14, caps=False)
        chimney = [(2.89, 0.022), (2.93, 0.034), (2.98, 0.022), (3.2, 0.018)]
        t.turned((2.4, 0, 0), (2.4, 0, 1), chimney, WINDOW, 12, caps=False)
        for s in (-1, 1):
            for up in (-1, 1):
                turns = _turns(17.0, 73.0, 9)
                bow = [(s * 0.333 * math.cos(a), eye + up * 0.333 * math.sin(a)) for a in turns]
                z = z1 - 0.022 if up > 0 else z0 + 0.018
                corner = [(s * (half - 0.022), bow[0][1]), (s * (half - 0.022), z), (bow[-1][0], z)]
                ends = [
                    p for p in bow if abs(p[0]) < half - 0.022 and z0 + 0.018 < p[1] < z1 - 0.022
                ]
                _strip(t, "front", x1, [*ends, *corner[::-1]], 0.0065, RED, closed=True)

    door = panel((2.016, 2.45), (2.69, 3.284), 0.062, 6)
    lines = [(0.0, 0.0125, GOLD), (0.021, 0.0295, Paint((226, 232, 238))), (0.0295, 0.06, skin)]
    for name, s in (("left", 1), ("right", -1)):
        lined(t, name, s * half, door, lines, skin, share=1.15)
        with t.fine():
            _strip(t, name, s * half, rect(2.003, 2.487, 2.672, 3.303), 0.006, RED, closed=True)
        _cross(t, name, s * half, (2.2375, 2.9775))
    with t.fine(), t.both_sides():
        latch = [
            (2.43, half + 0.008, 2.965),
            (2.4, half + 0.016, 2.985),
            (2.352, half + 0.018, 3.03),
        ]
        t.bar(latch, 0.012, 0.014, FORGED, (0, 0, 1))
        t.bolts([(2.425, half, 2.968)], (0, 1, 0), FORGED, 0.013)
        for z in (2.78, 3.2):
            t.tube(
                (x0 + 0.004, half + 0.009, z - 0.04),
                (x0 + 0.004, half + 0.009, z + 0.04),
                0.009,
                FORGED,
                8,
            )

    _lamp_roof(t, skin)
    _lamp_shelf(t)


def _lamp_roof(t: Train, skin: Paint) -> None:
    """The headlight's hollow roof, each of its four faces in a gold line with a white one inside it, and the barrel on it,
    open at both ends."""
    low, high = (1.985, 2.532, 0.347), (2.155, 2.345, 0.12)
    rows = [
        (3.312, 0.0),
        (3.345, 0.0),
        (3.362, 0.2),
        (3.382, 0.42),
        (3.406, 0.6),
        (3.436, 0.76),
        (3.47, 0.88),
    ]
    rows += [(3.505, 0.96), (3.538, 1.0)]

    def level(z: float, share: float, grow: float = 0.0) -> list[Vector]:
        a, b, c = (p + (q - p) * share for p, q in zip(low, high, strict=True))
        a, b, c = a - grow, b + grow, c + grow
        return [Vector(p) for p in ((a, -c, z), (b, -c, z), (b, c, z), (a, c, z))]

    t.loft([level(*row) for row in rows], skin)
    with t.fine():
        for k in range(4):
            j = (k + 1) % 4
            out = [(0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1)][k]

            def spot(
                row: tuple[float, float],
                into: float,
                lift: float,
                k: int = k,
                j: int = j,
                out: Point = out,
            ) -> tuple[Vector, Vector]:
                ring = level(*row)
                a, b = ring[k], ring[j]
                along = (b - a).normalized()
                up = Vector(out).normalized() * lift
                return a + along * into + up, b - along * into + up

            for into, wide, foot, top, paint in (
                (0.014, 0.011, 1, 8, GOLD),
                (0.036, 0.0065, 2, 7, WHITE),
            ):
                rises = rows[foot : top + 1]
                for one, two in pairwise(rises):
                    (a, b), (c, d) = spot(one, into, 0.003), spot(two, into, 0.003)
                    (e, f), (g, h) = spot(one, into + wide, 0.003), spot(two, into + wide, 0.003)
                    t.face([a, e, g, c], paint, out)
                    t.face([b, f, h, d], paint, out)
                for row, way in ((rises[0], 1), (rises[-1], -1)):
                    a, b = spot(row, into, 0.0035)
                    near = rises[1] if way > 0 else rises[-2]
                    share = wide / abs((level(*near)[k] - level(*row)[k]).length)
                    step = (
                        row[0] + (near[0] - row[0]) * share,
                        row[1] + (near[1] - row[1]) * share,
                    )
                    c, d = spot(step, into, 0.0035)
                    t.face([a, b, d, c], paint, out)
            for z, wide, paint in ((3.317, 0.007, RED), (3.332, 0.01, GOLD)):
                ring, up = level(z, 0.0, 0.0025), level(z + wide, 0.0, 0.0025)
                t.face([ring[k], ring[j], up[j], up[k]], paint, (out[0], out[1], 0))
        with t.both_sides():
            grip = [
                (2.135, 0.255, 3.375),
                (2.14, 0.265, 3.425),
                (2.21, 0.27, 3.45),
                (2.28, 0.265, 3.425),
                (2.285, 0.255, 3.375),
            ]
            t.bar([tuple(p) for p in curved(grip, 3)], 0.022, 0.005, FORGED, (0, 1, 0.3))
    with only_afar(t, skin, 0.4):
        for k in range(4):
            j = (k + 1) % 4
            out = [(0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1)][k]
            for one, two in ((rows[0], rows[1]), (rows[1], rows[3])):
                ring, up = level(*one, 0.001), level(*two, 0.001)
                t.face([ring[k], ring[j], up[j], up[k]], GOLD, out)

    x, z, r, half = 2.25, 3.588, 0.195, 0.137
    neck = [level(3.538, 1.0), level(3.55, 1.0)]
    wide = [
        Vector(p)
        for p in (
            (x - r, -half, z - 0.01),
            (x + r, -half, z - 0.01),
            (x + r, half, z - 0.01),
            (x - r, half, z - 0.01),
        )
    ]
    t.loft([*neck, wide, [p + Vector((0, 0, 0.012)) for p in wide]], BLACK)
    turns = _turns(0.0, 180.0, 19)
    for a, b in pairwise(turns):
        for reach, way, paint in ((r, 1, skin), (r - 0.012, -1, SOOT)):
            quad = [
                (x + reach * math.cos(p), y, z + reach * math.sin(p))
                for p, y in ((a, -half), (b, -half), (b, half), (a, half))
            ]
            middle = (a + b) / 2
            t.face(quad, paint, (way * math.cos(middle), 0, way * math.sin(middle)))
        for s in (-1, 1):
            ring = [
                (x + q * math.cos(p), s * half, z + q * math.sin(p))
                for p, q in ((a, r), (b, r), (b, r - 0.014), (a, r - 0.014))
            ]
            t.face(ring, RED, (0, s, 0))
            inside = [
                (x + q * math.cos(p), s * 0.02, z + q * math.sin(p))
                for p, q in ((a, r - 0.012), (b, r - 0.012), (0.0, 0.0))
            ]
            t.face(inside, SOOT, (0, s, 0))
    with t.fine():
        for way in (-1, 1):
            corners = []
            for lift, y in (
                (8.0, half - 0.03),
                (64.0, half - 0.03),
                (64.0, 0.03 - half),
                (8.0, 0.03 - half),
            ):
                a = math.radians(lift)
                corners.append((a, y))
            for (a, y0), (b, y1) in pairwise([*corners, corners[0]]):
                n = 5 if a != b else 1
                for i in range(n):
                    p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                    u, v = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                    wide = 0.007
                    if a == b:
                        lean = wide / r * (1 if a < 0.5 else -1)
                        spots = [(p, u), (q, v), (q + lean, v), (p + lean, u)]
                    else:
                        lean = -math.copysign(wide, u)
                        spots = [(p, u), (q, v), (q, v + lean), (p, u + lean)]
                    quad = [
                        (x + way * (r + 0.003) * math.cos(c), y, z + (r + 0.003) * math.sin(c))
                        for c, y in spots
                    ]
                    t.face(quad, WHITE, (way, 0, 0.7))


def _lamp_shelf(t: Train) -> None:
    """What carries the headlight: the shelf in its brass rail with a turned knob at each corner, and under it the forgings."""
    t.box((1.915, 2.57), (-0.42, 0.42), (2.578, 2.614), BLACK, 0.004)
    t.box((1.93, 2.54), (-0.39, 0.39), (2.555, 2.58), BLACK, 0.008)
    rail = [
        (1.925, 0.425),
        (2.55, 0.425),
        (2.578, 0.397),
        (2.578, -0.397),
        (2.55, -0.425),
        (1.925, -0.425),
    ]
    path = [tuple(p) for p in rail]
    section = [(-0.0225, 0.0), (-0.017, 0.0125), (0.0, 0.0175), (0.017, 0.0125), (0.0225, 0.0)]
    rings = []
    spots = [Vector(p) for p in path]
    for i, p in enumerate(spots):
        before = (p - spots[i - 1]).normalized() if i else (spots[1] - p).normalized()
        after = (spots[i + 1] - p).normalized() if i < len(spots) - 1 else before
        one, two = Vector((before.y, -before.x)), Vector((after.y, -after.x))
        out = -(one + two) / max(0.3, 1.0 + one.dot(two))
        rings.append([Vector((*(p + out * b), 2.5965 + a)) for a, b in section])
    for one, two in pairwise(rings):
        for k in range(len(section) - 1):
            quad = [one[k], two[k], two[k + 1], one[k + 1]]
            t.face(
                quad,
                BRASS,
                (one[k] + two[k]) / 2
                - Vector((2.25, 0, 2.5965))
                + Vector((0, 0, section[k][0] * 20)),
            )
        t.face([one[-1], two[-1], two[0], one[0]], BRASS, (0, 0, 1))
    with t.both_sides():
        end = [(-0.02, 0.0), (-0.016, 0.012), (0.0, 0.0205), (0.03, 0.0225)]
        t.turned((1.925, 0.423, 2.5965), (9, 0.423, 2.5965), end, BRASS, 14, caps=False)
        knob = [
            (2.612, 0.034),
            (2.624, 0.034),
            (2.63, 0.02),
            (2.638, 0.036),
            (2.65, 0.037),
            (2.656, 0.022),
        ]
        knob += [(2.664, 0.031), (2.676, 0.03), (2.684, 0.018), (2.69, 0.013), (2.694, 0.0)]
        t.turned((2.535, 0.392, 0), (2.535, 0.392, 1), knob, BRASS, 12, caps=False)

        post = [
            (2.36, 0.0),
            (2.362, 0.024),
            (2.39, 0.026),
            (2.394, 0.016),
            (2.42, 0.016),
            (2.424, 0.024),
            (2.446, 0.024),
        ]
        post += [
            (2.45, 0.016),
            (2.47, 0.018),
            (2.474, 0.034),
            (2.51, 0.034),
            (2.516, 0.02),
            (2.54, 0.022),
            (2.544, 0.032),
            (2.56, 0.034),
        ]
        t.turned((2.585, 0.405, 0), (2.585, 0.405, 1), post, BLACK, 10, caps=False)
        nut(t, (2.612, 0.405, 2.492), (1, 0, 0), FORGED, 0.018)

        way = [
            (1.6, 45.0, 0.0),
            (1.612, 45.0, 0.062),
            (1.65, 45.0, 0.104),
            (1.71, 45.0, 0.112),
            (1.82, 46.0, 0.108),
            (1.93, 50.0, 0.1),
            (2.04, 58.0, 0.086),
            (2.17, 68.0, 0.07),
            (2.32, 76.0, 0.056),
            (2.46, 80.0, 0.05),
            (2.575, 82.0, 0.05),
        ]
        seat = SHELL + 0.018
        tops, unders = [], []
        for x, turn, wide in way:
            a = math.radians(turn)
            out = Vector((0, math.sin(a), math.cos(a)))
            aside = Vector((0, math.cos(a), -math.sin(a)))
            if x < 1.9:
                b = math.radians(45.0)
                spot = Vector((x, seat * math.sin(b), BARREL[0] + seat * math.cos(b)))
            else:
                share = (x - 1.9) / (2.575 - 1.9)
                b = math.radians(45.0)
                start = Vector((0, seat * math.sin(b), BARREL[0] + seat * math.cos(b)))
                spot = start.lerp(Vector((0, 0.408, 2.488)), share)
                spot.x = x
            tops.append(
                (
                    spot - aside * wide / 2 + out * 0.012,
                    spot + aside * wide / 2 + out * 0.012,
                    out,
                    aside,
                )
            )
            unders.append(
                (spot - aside * wide / 2 - out * 0.014, spot + aside * wide / 2 - out * 0.014)
            )
        for (a, b, out, aside), (c, d, _, _), (e, f), (g, h) in zip(
            tops, tops[1:], unders, unders[1:], strict=False
        ):
            for quad, to in (
                ([a, b, d, c], out),
                ([e, f, h, g], -out),
                ([b, d, h, f], aside),
                ([a, c, g, e], -aside),
            ):
                corners = [p for i, p in enumerate(quad) if (p - quad[i - 1]).length > 1e-7]
                if len(corners) > 2:
                    t.face(corners, BLACK, to)
        with t.fine():
            for into, wide, paint, first, last in (
                (0.008, 0.009, GOLD, 1, 10),
                (0.0225, 0.005, WHITE, 1, 5),
            ):
                for (a, b, out, _), (c, d, _, _) in pairwise(tops[first : last + 1]):
                    for p, q, r, s in ((a, b, c, d), (b, a, d, c)):
                        near, far = (q - p).normalized(), (s - r).normalized()
                        quad = [
                            p + near * into,
                            p + near * (into + wide),
                            r + far * (into + wide),
                            r + far * into,
                        ]
                        t.face([v + out * 0.0022 for v in quad], paint, out)
                a, b, out, _ = tops[first]
                near = (b - a).normalized()
                bow = [
                    a + near * into,
                    b - near * into,
                    b - near * into + Vector((-0.014, 0, 0)),
                    a + near * into + Vector((-0.014, 0, 0)),
                ]
                t.face([v + out * 0.0022 for v in bow], paint, out)
            a, b, out, _ = tops[2]
            for x in (1.645, 1.79):
                b45 = math.radians(45.0)
                spot = Vector(
                    (x, (seat + 0.012) * math.sin(b45), BARREL[0] + (seat + 0.012) * math.cos(b45))
                )
                nut(t, spot, tuple(out), FORGED, 0.018)

        hold = [
            (2.03, 2.455),
            (2.06, 2.45),
            (2.42, 2.462),
            (2.56, 2.5),
            (2.56, 2.52),
            (2.42, 2.525),
            (2.06, 2.51),
            (2.03, 2.53),
        ]
        t.sheet("side", hold, (0.385, 0.408), BLACK, bevel=0.004)
        with t.fine():
            for flip in (-1, 1):
                chain = [
                    (2.075 + 0.0125 * i, 2.4865 + flip * 0.011 * math.sin(math.pi * i / 8))
                    for i in range(25)
                ]
                _strip(t, "left", 0.408, chain, 0.0035, WHITE)
            _scroll(
                t,
                "left",
                0.408,
                [
                    (2.02, 2.452, 0.004),
                    (2.034, 2.472, 0.009),
                    (2.03, 2.5, 0.01),
                    (2.044, 2.528, 0.004),
                ],
            )
        t.box((2.0, 2.06), (0.375, 0.415), (2.45, 2.562), BLACK, 0.006)

    t.tube((2.585, -0.44, 2.434), (2.585, 0.44, 2.434), 0.0135, BLACK, 10)
    t.tube((2.02, -0.42, 2.545), (2.02, 0.42, 2.545), 0.012, BLACK, 8)
    brace = [
        (2.56, -0.43),
        (2.61, -0.43),
        (2.61, 0.43),
        (2.56, 0.43),
        (1.9, 0.14),
        (1.86, 0.12),
        (1.86, -0.12),
        (1.9, -0.14),
    ]
    hollow = rounded([(2.55, -0.3), (2.55, 0.3), (2.1, 0.12), (2.1, -0.12)], 0.05, 4)
    t.sheet("top", brace, (2.375, 2.4), BLACK, [hollow], bevel=0.005)
    t.box((1.85, 1.9), (-0.13, 0.13), (2.36, 2.47), BLACK, 0.006)
    with t.fine():
        t.tube((1.7, 0, 2.8), (2.02, 0, 2.8), 0.011, FORGED, 8)
        for y in (-0.08, 0.08):
            nut(t, (1.9, y, 2.43), (1, 0, 0), FORGED, 0.016)


def _round(x: float, r: float) -> Callable[[Vector], Point]:
    """Bends what is drawn on the faces y = ±r round an upright drum of that radius about x."""

    def by(p: Vector) -> Point:
        a, reach = (p.x - x) / r, abs(p.y)
        return x + reach * math.sin(a), math.copysign(reach * math.cos(a), p.y), p.z

    return by


def _knot(t: Train, name: str, at: float, u: float, v: float, way: int) -> None:
    """The gold knot beside the sand dome's number: two little squares and two loops on crossing lines, and out of them a
    lily pointing `way`, its square side at u."""

    def lay(points: Sequence[Point]) -> list[Point]:
        return [(u + way * p[0], v + p[1], p[2]) for p in points]

    for up in (-1, 1):
        box = [(0.004, 0.028), (0.046, 0.028), (0.046, 0.07), (0.004, 0.07)]
        _strip(
            t,
            name,
            at,
            [(u + way * a, v + up * b) for a, b in box],
            0.009,
            GOLD,
            0.0028,
            closed=True,
        )
        inner = [(0.025, 0.028), (0.025, 0.07)]
        _strip(t, name, at, [(u + way * a, v + up * b) for a, b in inner], 0.006, GOLD, 0.0028)
        loop = [
            (u + way * (0.09 + 0.024 * math.cos(a)), v + up * (0.046 + 0.024 * math.sin(a)))
            for a in _turns(-60, 255, 13)
        ]
        _strip(t, name, at, loop, 0.0065, GOLD, 0.0028)
        cross = [(0.03, up * 0.034, 0.012), (0.066, 0.0, 0.012), (0.1, -up * 0.026, 0.006)]
        _strip(t, name, at, [p[:2] for p in lay(cross)], 0.0095, GOLD, 0.0031)
        _scroll(
            t,
            name,
            at,
            lay([(0.128, 0.0, 0.008), (0.146, up * 0.012, 0.012), (0.156, up * 0.028, 0.0)]),
            n=2,
        )
    _scroll(
        t,
        name,
        at,
        lay(
            [
                (0.07, 0, 0.006),
                (0.13, 0, 0.012),
                (0.158, 0, 0.026),
                (0.172, 0, 0.016),
                (0.2, 0, 0.0),
            ]
        ),
        n=2,
    )


def _facet(turn: float, sides: int) -> float:
    """How far out the flat side of a round drawn with so many sides stands at `turn` degrees, beside its corners."""
    step = 360.0 / sides
    return math.cos(math.radians(step / 2)) / math.cos(math.radians(turn % step - step / 2))


def _saddle_lines(
    t: Train, x: float, boiler: tuple[float, float], r: float, top: float, sides: int
) -> None:
    """Two lines, red and inside it gold, round each side of a dome's skirt, drawn to a point before and behind where the
    boiler comes up to meet them."""
    middle, big = boiler
    turns = [180.0 * i / sides for i in range(sides + 1)]
    for s in (-1, 1):
        for inset, wide, paint in ((0.016, 0.0125, RED), (0.044, 0.0095, GOLD)):
            low, high = [], []
            for turn in turns:
                a = math.radians(turn)
                y = r * math.sin(a)
                foot = middle + math.sqrt(big**2 - y**2) + 0.02
                low.append((a, foot + inset))
                high.append((a, top - inset))
            inside = [i for i in range(len(turns)) if high[i][1] - low[i][1] > wide * 0.9]
            if not inside:
                continue
            first, last = inside[0], inside[-1]

            def lay(a: float, z: float, s: int = s) -> Vector:
                far = r * _facet(math.degrees(a), sides) + 0.0028
                return Vector((x + far * math.cos(a), s * far * math.sin(a), z))

            for i in range(first, last):
                out = (
                    math.cos((low[i][0] + low[i + 1][0]) / 2),
                    s * math.sin((low[i][0] + low[i + 1][0]) / 2),
                    0,
                )
                for (a, one), (b, two), way in (
                    (low[i], low[i + 1], 1),
                    (high[i], high[i + 1], -1),
                ):
                    t.face(
                        [
                            lay(a, one),
                            lay(b, two),
                            lay(b, two + way * wide),
                            lay(a, one + way * wide),
                        ],
                        paint,
                        out,
                    )


def _cartouches(
    t: Train, x: float, low: tuple[float, float], high: tuple[float, float], sides: int, n: int = 6
) -> None:
    """The gold and white panels round the slope of a dome's cap, between interlaced squares: `low` and `high` are how high
    and how big round their edges are."""
    rise, slope = high[0] - low[0], low[1] - high[1]
    out_up = Vector((rise, slope)).normalized()

    def lay(turn: float, share: float, lift: float = 0.003) -> Vector:
        z, r = low[0] + rise * share, (low[1] - slope * share) * _facet(turn, sides)
        r, z = r + out_up.x * lift, z + out_up.y * lift
        a = math.radians(turn)
        return Vector((x + r * math.cos(a), r * math.sin(a), z))

    def band(line: Sequence[tuple[float, float]], wide: float, paint: Paint, lift: float) -> None:
        """A closed line in degrees round the cap and shares of its height, `wide` in metres."""
        long = math.hypot(rise, slope)
        m = len(line)
        for i in range(m):
            (a, b), (c, d) = line[i], line[(i + 1) % m]
            mean = math.radians(1.0) * (low[1] + high[1]) / 2
            along = Vector(((c - a) * mean, (d - b) * long))
            across = Vector((-along.y, along.x)).normalized() * wide / 2
            corners = [360.0 * k / sides for k in range(-1, sides + 2)]
            cuts = sorted(
                {
                    0.0,
                    1.0,
                    *((k - a) / (c - a) for k in corners if min(a, c) + 0.2 < k < max(a, c) - 0.2),
                }
            )
            for one, two in pairwise(cuts):
                p, q = ((a + (c - a) * share, b + (d - b) * share) for share in (one, two))
                du, dv = across.x / mean, across.y / long
                quad = [
                    lay(p[0] + du, p[1] + dv, lift),
                    lay(p[0] - du, p[1] - dv, lift),
                    lay(q[0] - du, q[1] - dv, lift),
                    lay(q[0] + du, q[1] + dv, lift),
                ]
                middle = math.radians((p[0] + q[0]) / 2)
                t.face(
                    quad,
                    paint,
                    (out_up.x * math.cos(middle), out_up.x * math.sin(middle), out_up.y),
                )

    step = 360.0 / n
    with t.fine():
        for k in range(n):
            a, b = step * k + 10.5, step * (k + 1) - 10.5
            band([(a, 0.12), (b, 0.12), (b, 0.88), (a, 0.88)], 0.0095, GOLD, 0.0026)
            a, b = a + 3.6, b - 3.6
            band([(a, 0.26), (b, 0.26), (b, 0.74), (a, 0.74)], 0.005, WHITE, 0.0026)
            for at, way in ((a, 1), (b, -1)):
                band([(at, 0.27), (at + way * 9.0, 0.5), (at, 0.73)], 0.0045, WHITE, 0.0028)
            at = step * k
            for shift in (-2.6, 2.6):
                square = [
                    (at + shift - 6.4, 0.5),
                    (at + shift, 0.04),
                    (at + shift + 6.4, 0.5),
                    (at + shift, 0.96),
                ]
                band(square, 0.0085, GOLD, 0.003 + 0.0003 * (shift > 0))
    with only_afar(t, BLACK, 0.3):
        for k in range(sides):
            a, b = 360.0 * k / sides, 360.0 * (k + 1) / sides
            middle = math.radians((a + b) / 2)
            quad = [
                lay(a, 0.05, 0.0006),
                lay(b, 0.05, 0.0006),
                lay(b, 0.95, 0.0006),
                lay(a, 0.95, 0.0006),
            ]
            t.face(quad, GOLD, (out_up.x * math.cos(middle), out_up.x * math.sin(middle), out_up.y))


def domes(t: Train) -> None:
    """The sand dome with her number between gold knots and the steam dome with its drum of polished brass, the whistle on
    its turret: each on a skirt down to the boiler lined in red and gold, under a hollow cap with gold cartouches."""

    def hoop(
        x: float, low: tuple[float, float], high: tuple[float, float], paint: Paint, n: int = 40
    ) -> None:
        lift = 0.0024
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(low[0], low[1] + lift), (high[0], high[1] + lift)],
            paint,
            n,
            caps=False,
        )

    x, drum = -0.72, 0.342
    skirt = [(0.0, 0.41), (0.012, 0.41), (0.02, 0.402), (0.114, 0.402)]
    t.seated(x, BARREL, skirt, BLACK, 0.114, 40, caps=False)
    base = [
        (2.636, 0.402),
        (2.64, 0.411),
        (2.655, 0.42),
        (2.674, 0.423),
        (2.692, 0.417),
        (2.704, 0.402),
        (2.708, 0.386),
    ]
    base += [(2.718, 0.382), (2.728, 0.366), (2.74, 0.348), (2.75, drum), (2.985, drum)]
    t.turned((x, 0, 0), (x, 0, 1), base, BLACK, 40, caps=False)
    crown = [
        (2.985, drum),
        (2.996, 0.356),
        (3.01, 0.376),
        (3.022, 0.4),
        (3.034, 0.412),
        (3.048, 0.414),
    ]
    crown += [
        (3.062, 0.408),
        (3.071, 0.394),
        (3.08, 0.372),
        (3.1, 0.328),
        (3.13, 0.286),
        (3.165, 0.25),
        (3.2, 0.222),
    ]
    t.turned((x, 0, 0), (x, 0, 1), [*crown, (3.219, 0.17)], BLACK, 40, caps=False)
    cap = [
        (3.21, 0.188),
        (3.23, 0.184),
        (3.236, 0.172),
        (3.264, 0.174),
        (3.27, 0.164),
        (3.288, 0.128),
        (3.306, 0.08),
        (3.32, 0.022),
    ]
    t.turned((x, 0, 0), (x, 0, 1), cap, BLACK, 24, caps=False)
    acorn = [
        (3.318, 0.022),
        (3.328, 0.018),
        (3.334, 0.027),
        (3.344, 0.029),
        (3.352, 0.017),
        (3.36, 0.021),
    ]
    acorn += [(3.374, 0.025), (3.39, 0.021), (3.406, 0.01), (3.415, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), acorn, BRASS, 12, caps=False)
    with t.fine():
        hoop(x, (2.668, 0.4228), (2.68, 0.4215), GOLD)
        for z0, z1, paint in (
            (2.753, 2.7615, RED),
            (2.77, 2.7805, GOLD),
            (2.788, 2.792, GOLD),
            (2.945, 2.949, GOLD),
            (2.9565, 2.967, GOLD),
            (2.9755, 2.984, RED),
        ):
            hoop(x, (z0, drum), (z1, drum), paint)
        hoop(x, (3.05, 0.4142), (3.0605, 0.4095), GOLD)
        hoop(x, (3.2445, 0.1735), (3.2565, 0.174), RED, 24)
    with only_afar(t, BLACK, 0.42):
        for z in (2.75, 2.925):
            t.turned(
                (x, 0, 0),
                (x, 0, 1),
                [(z, drum + 0.0005), (z + 0.06, drum + 0.0005)],
                GOLD,
                40,
                caps=False,
            )
    with only_afar(t, BLACK, 0.3):
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(2.64, 0.4115), (2.674, 0.4232), (2.7, 0.4085)],
            GOLD,
            40,
            caps=False,
        )
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(3.034, 0.4122), (3.048, 0.4142), (3.071, 0.3942)],
            GOLD,
            40,
            caps=False,
        )
    with t.fine():
        _saddle_lines(t, x, BARREL, 0.402, 2.636, 40)
        for name, s in (("left", 1), ("right", -1)):
            with t.bent(_round(x, drum)):
                t.lettering(
                    "13",
                    name,
                    s * (drum + 0.001),
                    (x, 2.868),
                    0.142,
                    GOLD,
                    "clarendon",
                    shade=RED,
                    depth=0.0036,
                    bold=0.012,
                )
                for way in (-1, 1):
                    _knot(t, name, s * drum, x + way * 0.105, 2.868, way)
    with only_afar(t, BLACK, 0.36), t.bent(_round(x, drum)):
        for name, s in (("left", 1), ("right", -1)):
            for a, b in pairwise(spaced((-0.24, 0), (0.24, 0), 0.06)):
                _strip(t, name, s * drum, [(x + a.x, 2.868), (x + b.x, 2.868)], 0.125, GOLD, 0.0004)
    _cartouches(t, x, (3.084, 0.362), (3.196, 0.2255), 40)

    def sheen(p: Vector) -> float:
        """How a tall round of polished brass takes the light: bright towards the sky's side, with a dark streak by it."""
        a = math.atan2(p.y, p.x)
        return (
            0.86
            + 0.1 * math.cos(2.0 * (a - 2.2))
            + 0.07 * math.cos(5.0 * a + 0.8)
            + 0.03 * math.sin(11.0 * a)
        )

    x, drum = -2.443, 0.386
    crest = sum(WAIST)
    skirt = [(0.0, 0.458), (0.012, 0.458), (0.02, 0.448), (0.105, 0.448)]
    t.seated(x, WAIST, skirt, BLACK, 0.105, 44, caps=False)
    z = crest + 0.105
    base = [
        (z, 0.448),
        (z + 0.004, 0.457),
        (z + 0.02, 0.466),
        (z + 0.04, 0.469),
        (z + 0.06, 0.463),
        (z + 0.072, 0.448),
    ]
    base += [
        (z + 0.076, 0.432),
        (z + 0.088, 0.427),
        (z + 0.1, 0.411),
        (z + 0.114, 0.394),
        (z + 0.124, drum + 0.001),
    ]
    t.turned((x, 0, 0), (x, 0, 1), base, BLACK, 44, caps=False)
    with t.moved(x, 0, 0), t.tinted(sheen):
        t.turned((0, 0, 0), (0, 0, 1), [(z + 0.124, drum), (3.276, drum)], BRASS, 56, caps=False)
    crown = [
        (3.276, drum + 0.001),
        (3.287, 0.4),
        (3.301, 0.42),
        (3.313, 0.444),
        (3.325, 0.457),
        (3.34, 0.46),
    ]
    crown += [
        (3.354, 0.454),
        (3.363, 0.44),
        (3.372, 0.418),
        (3.392, 0.37),
        (3.42, 0.318),
        (3.455, 0.272),
        (3.49, 0.236),
        (3.513, 0.208),
        (3.522, 0.17),
    ]
    t.turned((x, 0, 0), (x, 0, 1), crown, BLACK, 44, caps=False)
    turret = [
        (3.516, 0.178),
        (3.526, 0.178),
        (3.537, 0.162),
        (3.548, 0.155),
        (3.648, 0.155),
        (3.655, 0.168),
    ]
    turret += [(3.664, 0.172), (3.672, 0.185), (3.694, 0.186), (3.702, 0.176), (3.706, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), turret, BRASS, 28, caps=False)
    with t.fine():
        hoop(x, (z + 0.036, 0.469), (z + 0.048, 0.4675), GOLD, 44)
        hoop(x, (z + 0.127, drum), (z + 0.1375, drum), RED, 56)
        hoop(x, (3.265, drum), (3.2755, drum), RED, 56)
        hoop(x, (3.342, 0.4602), (3.3525, 0.4555), GOLD, 44)
        _saddle_lines(t, x, WAIST, 0.448, z, 44)
    with only_afar(t, BLACK, 0.3):
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(z + 0.012, 0.462), (z + 0.04, 0.4692), (z + 0.068, 0.4543)],
            GOLD,
            44,
            caps=False,
        )
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(3.325, 0.4572), (3.34, 0.4602), (3.363, 0.4402)],
            GOLD,
            44,
            caps=False,
        )
    _cartouches(t, x, (3.376, 0.4085), (3.488, 0.238), 44)

    a = x - 0.055
    whistle = [
        (3.7, 0.075),
        (3.71, 0.075),
        (3.716, 0.062),
        (3.742, 0.058),
        (3.746, 0.063),
        (3.756, 0.063),
        (3.759, 0.0565),
    ]
    whistle += [
        (3.965, 0.0565),
        (3.97, 0.06),
        (3.978, 0.06),
        (3.984, 0.05),
        (3.988, 0.024),
        (3.996, 0.018),
        (4.004, 0.027),
    ]
    whistle += [(4.018, 0.029), (4.034, 0.02), (4.046, 0.01), (4.052, 0.0)]
    t.turned((a, 0, 0), (a, 0, 1), whistle, BRASS, 16, caps=False)
    with t.fine():
        t.turned((a, 0, 0), (a, 0, 1), [(3.757, 0.0572), (3.7605, 0.0572)], SOOT, 16, caps=False)
        for y in (-0.105, 0.105):
            pop = [
                (3.7, 0.036),
                (3.71, 0.036),
                (3.714, 0.026),
                (3.76, 0.026),
                (3.764, 0.03),
                (3.772, 0.028),
                (3.776, 0.0),
            ]
            t.turned((x + 0.06, y, 0), (x + 0.06, y, 1), pop, BRONZE, 12, caps=False)
        end = -2.995
        t.box((a - 0.12, a - 0.07), (-0.022, 0.022), (3.7, 3.755), FORGED, 0.004)
        t.bar([(a - 0.085, 0.0, 3.745), (end, 0.0, 3.655)], 0.02, 0.028, STEEL)
        t.tube((end, 0.0, 3.4), (end, 0.0, 3.64), 0.0105, BLACK, 8)
        t.tube((end, -0.022, 3.655), (end, 0.022, 3.655), 0.018, STEEL, 10)
        t.ball((end, 0.0, 3.69), 0.016, STEEL, 10)


def bell(t: Train) -> None:
    """The bell between two bowed arms, its yoke over the top under a brass acorn, dark red inside, and the bent crank on
    her left that the cord from the cab rings it by."""
    x = 0.63
    shape = [
        (2.752, 0.172),
        (2.744, 0.184),
        (2.746, 0.191),
        (2.756, 0.192),
        (2.768, 0.185),
        (2.79, 0.164),
        (2.82, 0.145),
    ]
    shape += [
        (2.86, 0.131),
        (2.91, 0.122),
        (2.96, 0.114),
        (2.995, 0.102),
        (3.018, 0.082),
        (3.032, 0.055),
        (3.038, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), shape, BRONZE, 26, caps=False)
    inside = [(2.752, 0.172), (2.82, 0.128), (2.95, 0.1), (3.0, 0.06), (3.0, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), inside, Paint((78, 14, 16)), 18, caps=False)
    with t.fine():
        for z, r in ((2.782, 0.171), (2.948, 0.117)):
            bead = [(z - 0.004, r), (z, r + 0.0045), (z + 0.004, r)]
            t.turned((x, 0, 0), (x, 0, 1), bead, BRONZE, 26, caps=False)
        t.tube((x, 0, 2.79), (x, 0, 3.0), 0.009, FORGED, 8)
        t.ball((x, 0, 2.775), 0.028, FORGED, 10)

    top = sum(BARREL)
    saddle = [
        (0.0, 0.15),
        (0.02, 0.15),
        (0.026, 0.142),
        (0.03, 0.07),
        (0.045, 0.052),
        (0.075, 0.046),
    ]
    t.seated(x, BARREL, saddle, BLACK, 0.04, 24, caps=False)
    with t.fine():
        for s, u in product((-1, 1), (-0.115, 0.115)):
            y = s * 0.05
            nut(
                t,
                (x + u, y, BARREL[0] + math.sqrt(BARREL[1] ** 2 - y**2) + 0.02),
                (0, 0, 1),
                FORGED,
                0.014,
            )
    bow = curved(
        [
            (0.0, 2.602),
            (0.085, 2.612),
            (0.165, 2.665),
            (0.217, 2.76),
            (0.228, 2.86),
            (0.212, 2.945),
            (0.206, 3.0),
        ],
        4,
    )
    t.box((x - 0.045, x + 0.045), (-0.05, 0.05), (top + 0.06, 2.63), BLACK, 0.012)
    with t.both_sides():
        outline = ribbon(
            [(p.x, p.y) for p in bow], [0.05 - 0.018 * i / (len(bow) - 1) for i in range(len(bow))]
        )
        t.sheet("front", outline, (x - 0.026, x + 0.026), BLACK, bevel=0.004)
        with t.fine():
            shell = []
            for i, p in enumerate(bow):
                along = (bow[min(i + 1, len(bow) - 1)] - bow[max(i - 1, 0)]).normalized()
                out = Vector((along.y, -along.x))
                shell.append((p + out * (0.0274 - 0.009 * i / (len(bow) - 1)), out))
            for (a, out), (b, _) in pairwise(shell):
                if a.x < 0.08:
                    continue
                for u in (-0.018, 0.013):
                    quad = [
                        (x + u, a.x, a.y),
                        (x + u + 0.005, a.x, a.y),
                        (x + u + 0.005, b.x, b.y),
                        (x + u, b.x, b.y),
                    ]
                    t.face(quad, GOLD, (0, out.x, out.y))
        hub = [(0.17, 0.02), (0.18, 0.036), (0.238, 0.036), (0.244, 0.028), (0.25, 0.0)]
        t.turned((x, 0, 3.0), (x, 1, 3.0), hub, BLACK, 16, caps=False)
    arch = curved(
        [
            (-0.172, 2.99),
            (-0.166, 3.035),
            (-0.13, 3.078),
            (-0.06, 3.096),
            (0.0, 3.1),
            (0.06, 3.096),
            (0.13, 3.078),
            (0.166, 3.035),
            (0.172, 2.99),
        ],
        3,
    )
    t.sheet(
        "front",
        ribbon([(p.x, p.y) for p in arch], [0.042] * len(arch)),
        (x - 0.03, x + 0.03),
        BLACK,
        bevel=0.005,
    )
    boss = [(3.03, 0.05), (3.085, 0.05), (3.12, 0.044), (3.128, 0.034), (3.134, 0.022)]
    t.turned((x, 0, 0), (x, 0, 1), boss, BLACK, 18, caps=False)
    knob = [
        (3.13, 0.022),
        (3.138, 0.018),
        (3.144, 0.028),
        (3.154, 0.03),
        (3.162, 0.018),
        (3.17, 0.022),
        (3.182, 0.0245),
        (3.196, 0.018),
        (3.21, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), knob, BRASS, 14, caps=False)
    arm = [
        (x, 0.262, 3.0),
        (x + 0.028, 0.264, 3.055),
        (x + 0.012, 0.266, 3.11),
        (x - 0.018, 0.268, 3.16),
        (x - 0.006, 0.27, 3.215),
    ]
    t.pipe([tuple(p) for p in curved(arm, 3)], 0.0135, BLACK, 8, 0.0)
    t.turned(
        (x, 0.244, 3.0),
        (x, 9, 3.0),
        [(0.0, 0.034), (0.03, 0.034), (0.034, 0.022), (0.036, 0.0)],
        BLACK,
        14,
        caps=False,
    )
    with t.fine():
        t.ball((x - 0.006, 0.27, 3.222), 0.019, BLACK, 10)
        cord = [
            (0.61, 0.272, 3.222),
            (0.1, 0.34, 3.1),
            (-0.5, 0.425, 2.995),
            (-1.2, 0.525, 2.93),
            (-1.9, 0.615, 2.925),
        ]
        cord += [(-2.45, 0.685, 2.985), (-2.85, 0.735, 3.105), (CAB[1] - 0.01, 0.76, 3.195)]
        t.pipe([tuple(p) for p in curved(cord, 4)], 0.0075, CORD, 5, 0.0)
        t.turned(
            (CAB[1], 0.76, 3.195),
            (9, 0.76, 3.195),
            [(0.0, 0.022), (0.012, 0.022), (0.018, 0.013)],
            BRASS,
            10,
        )


def fittings(t: Train) -> None:
    """What runs along her boiler: the brass rails on turned pillars, the pipes that drop sand before the main wheels, the
    copper pipes from her pumps to the check valves, and a rod along each side of the smokebox."""
    z, front = 2.525, 1.56
    rail = [(front - 0.05, 0.6, z), (-1.05, 0.6, z), (-1.75, 0.656, z), (CAB[1], 0.656, z)]
    with t.both_sides():
        for a, b, turns, ground in (
            (1.42, SMOKEBOX[0], (30.0, 36.5), BLACK),
            (SMOKEBOX[0] - 0.14, SLOPE[0], (30.0, 36.0), JACKET),
            (SLOPE[1], CAB[1], (36.0, 41.5), JACKET),
        ):
            _along_boiler(t, (a, b), turns, ground.towards(BRASS.as_(ground.finish), 0.55))
            with t.fine():
                _along_boiler(
                    t, (a + 0.004, b - 0.004), (turns[0] - 0.4, turns[1] + 0.4), ground, 0.0045
                )
        with t.fine():
            t.pipe(rail, 0.0195, BRASS, 8, 0.12)
            tip = [
                (-0.004, 0.02),
                (0.0, 0.026),
                (0.012, 0.028),
                (0.02, 0.02),
                (0.026, 0.024),
                (0.034, 0.031),
                (0.046, 0.031),
            ]
            tip += [
                (0.054, 0.02),
                (0.062, 0.027),
                (0.08, 0.029),
                (0.102, 0.018),
                (0.118, 0.007),
                (0.124, 0.0),
            ]
            t.turned((front - 0.06, 0.6, z), (9, 0.6, z), tip, BRASS, 11, caps=False)
            rose = [(0.0, 0.05), (0.008, 0.05), (0.012, 0.036), (0.022, 0.034), (0.03, 0.024)]
            t.turned((CAB[1], 0.656, z), (9, 0.656, z), rose, BRASS, 12, caps=False)
            for x, y in ((1.16, 0.6), (-1.07, 0.6015), (-2.62, 0.656)):
                foot = 2.29 if x > 0 else 2.275 if x > -2 else 2.38
                pillar = [
                    (foot, 0.034),
                    (foot + 0.012, 0.034),
                    (foot + 0.018, 0.024),
                    (foot + 0.03, 0.021),
                    (foot + 0.05, 0.016),
                ]
                pillar += [
                    (z - 0.045, 0.0135),
                    (z - 0.036, 0.022),
                    (z - 0.026, 0.0275),
                    (z + 0.012, 0.0275),
                    (z + 0.022, 0.018),
                    (z + 0.03, 0.014),
                    (z + 0.036, 0.0),
                ]
                t.turned((x, y, 0), (x, y, 1), pillar, BRASS, 8, caps=False)
                t.box(
                    (x - 0.045, x + 0.045),
                    (y - 0.045, y + 0.035),
                    (foot - 0.016, foot),
                    BLACK,
                    0.004,
                )
                hold = _on_boiler(
                    x, math.degrees(math.asin(min(0.99, (y - 0.06) / _boiler(x)[1]))), 0.01
                )
                t.bar([(x, y + 0.005, foot - 0.01), hold], 0.05, 0.014, BLACK, (1, 0, 0))
            strap = [(1.13, 0.575, 2.285), (1.2, 0.555, 2.27), (1.42, 0.4555, 2.292)]
            t.bar(strap, 0.045, 0.012, BLACK, (0, 0.65, 0.76))
            nut(t, (1.4, 0.468, 2.292), (0, 0.65, 0.76), FORGED, 0.016)

        pipe = [_on_boiler(-0.71, turn, 0.028) for turn in (38, 46, 54, 62)]
        pipe += [
            (-0.69, 0.74, 1.93),
            (-0.686, 0.766, 1.8),
            (-0.686, 0.766, 0.42),
            (-0.7, 0.753, 0.14),
        ]
        t.pipe(pipe, 0.019, JACKET.towards(STEEL, 0.3).as_("metal"), 5, 0.09)
        with t.fine():
            t.pipe(pipe, 0.0215, STEEL.shaded(0.86), 8, 0.09)
        with t.fine():
            top = _on_boiler(-0.71, 37.0, 0.022)
            t.box(
                (-0.77, -0.65),
                (top.y - 0.035, top.y + 0.045),
                (top.z - 0.02, top.z + 0.05),
                BLACK,
                0.008,
            )
            t.turned(
                (-0.686, 0.766, 1.615),
                (-0.686, 0.766, 0),
                [(0.0, 0.032), (0.03, 0.032), (0.034, 0.021)],
                STEEL,
                12,
            )
            for h in (1.46, 1.34, 0.98, 0.62):
                t.turned(
                    (-0.686, 0.766, h),
                    (-0.686, 0.766, 9),
                    [(0.0, 0.029), (0.026, 0.029)],
                    STEEL.shaded(0.7),
                    10,
                )
                t.box((-0.74, -0.7), (0.745, 0.785), (h + 0.004, h + 0.022), FORGED, 0.003)

        feed = [
            (-0.5, 0.762, 1.36),
            (0.74, 0.802, 1.36),
            (0.791, 0.802, 1.42),
            (0.791, 0.787, 1.76),
        ]
        t.pipe(feed, 0.0315, PIPE, 11, 0.12)
        with t.fine():
            tee = [
                (0.0, 0.052),
                (0.05, 0.05),
                (0.056, 0.04),
                (0.075, 0.04),
                (0.08, 0.047),
                (0.104, 0.047),
                (0.11, 0.034),
            ]
            t.turned((-0.5, 0.762, 1.36), (9, 1.069, 1.36), tee, BRASS, 12, caps=False)
            for x in (0.33, -0.12):
                t.box((x - 0.012, x + 0.012), (0.75, 0.83), (1.31, 1.51), BLACK, 0.004)
        x, y = 0.791, 0.777
        base = [
            (1.728, 0.036),
            (1.734, 0.055),
            (1.748, 0.055),
            (1.752, 0.044),
            (1.76, 0.044),
            (1.764, 0.055),
            (1.778, 0.055),
            (1.782, 0.066),
        ]
        t.turned((x, y, 0), (x, y, 1), base, PIPE, 20, caps=False)
        plates = [(1.782, 0.06), (1.786, 0.106), (1.79, 0.112), (1.8, 0.112), (1.806, 0.102)]
        t.turned((x, y, 0), (x, y, 1), plates, BLACK, 24, caps=False)
        t.turned((x, y, 0), (x, y, 1), [(1.805, 0.094), (1.945, 0.094)], BRASS, 24, caps=False)
        lid = [(1.944, 0.1), (1.95, 0.108), (1.96, 0.108), (1.966, 0.096), (1.972, 0.03)]
        t.turned((x, y, 0), (x, y, 1), lid, BLACK, 24, caps=False)
        knob = [
            (1.97, 0.03),
            (1.978, 0.018),
            (1.984, 0.013),
            (1.99, 0.024),
            (2.0, 0.027),
            (2.008, 0.014),
            (2.016, 0.018),
            (2.028, 0.02),
            (2.042, 0.011),
            (2.056, 0.0),
        ]
        t.turned((x, y, 0), (x, y, 1), knob, BRASS, 14, caps=False)
        at, way = _on_boiler(0.87, 90.0), Vector((0, 1, 0))
        flange = [(0.0, 0.098), (0.02, 0.098), (0.026, 0.09), (0.03, 0.058), (0.075, 0.056)]
        t.turned(at, at + way, flange, BLACK, 22, caps=False)
        t.pipe([at + way * 0.06, at + way * 0.125, (x + 0.02, y, 1.87)], 0.054, BLACK, 14, 0.05)
        with t.fine():
            for p in around(at + way * 0.026, tuple(way), 0.077, 6, 30.0):
                nut(t, p, tuple(way), FORGED, 0.013)

        rod = [(1.53, 0.0105), (0.84, 0.0105)]
        with t.fine():
            t.tube((rod[0][0], 0.556, 1.48), (rod[1][0], 0.556, 1.48), 0.0115, BRASS, 8)
            t.ball((1.545, 0.556, 1.48), 0.024, BRASS, 12)
            for u in (1.42, 1.16):
                t.turned(
                    (u, 0.5, 1.48),
                    (u, 9, 1.48),
                    [(0.0, 0.018), (0.045, 0.014), (0.05, 0.02), (0.07, 0.02), (0.075, 0.0)],
                    BLACK,
                    10,
                    caps=False,
                )


def _board_edge() -> list[tuple[float, float]]:
    """The outer edge of the left running board from its front corner back, seen from above: beside the boiler it is narrow
    and swings out in an S to the cab's width."""
    corner = [(0.632, 0.56), (0.634, 0.78), (0.628, 0.83), (0.606, 0.866), (0.57, 0.88)]
    a, b = WIDENS
    middle = (NARROW + WIDE) / 2
    swing = [
        (a + 0.02, NARROW),
        (a - 0.05, NARROW + 0.02),
        (a - 0.12, NARROW + 0.09),
        ((a + b) / 2, middle),
    ]
    swing += [(b + 0.12, WIDE - 0.09), (b + 0.05, WIDE - 0.02), (b - 0.02, WIDE)]
    line = [(p.x, p.y) for p in curved(swing, 3)]
    return [*corner, *line, (-4.735, WIDE)]


def boards(t: Train) -> None:
    """The running boards in sheet iron edged with two half-round brasses, on brackets off the boiler and the frames, with
    the bright rod and the pipe that run along under them, and the wooden floor of the cab."""
    edge = _board_edge()
    top, low = BOARDS, 1.51
    with t.both_sides():
        inner = [(-4.735, WELL), (-3.0, WELL), (-3.0, 0.5), (0.632, 0.5)]
        plan = [*edge, *inner]
        t.sheet("top", [(x, y) for x, y in plan], (low, top - 0.002), FLAT.as_("matte"))
        spots = [Vector(p) for p in edge]
        outs = []
        for i, p in enumerate(spots):
            before = (p - spots[i - 1]).normalized() if i else (spots[1] - p).normalized()
            after = (spots[i + 1] - p).normalized() if i < len(spots) - 1 else before
            one, two = Vector((before.y, -before.x)), Vector((after.y, -after.x))
            outs.append((one + two) / max(0.3, 1.0 + one.dot(two)))
        for i in range(len(spots) - 1):
            p, q, a, b = spots[i], spots[i + 1], outs[i], outs[i + 1]
            quad = [
                (*(p + a * 0.002), low),
                (*(q + b * 0.002), low),
                (*(q + b * 0.002), top),
                (*(p + a * 0.002), top),
            ]
            t.face(quad, BRASS, (*a, 0))
            t.face(
                [(*p, low), (*q, low), (*(q + b * 0.002), low), (*(p + a * 0.002), low)],
                BRASS,
                (0, 0, -1),
            )
            t.face(
                [
                    (*(p - a * 0.02), top),
                    (*(q - b * 0.02), top),
                    (*(q + b * 0.002), top),
                    (*(p + a * 0.002), top),
                ],
                BRASS,
                (0, 0, 1),
            )
        with t.fine():
            section = [
                (0.0015, 0.0),
                (0.004, 0.009),
                (0.012, 0.0155),
                (0.021, 0.0155),
                (0.029, 0.009),
                (0.0325, 0.0035),
            ]
            section += [
                (0.036, 0.009),
                (0.044, 0.0155),
                (0.053, 0.0155),
                (0.061, 0.009),
                (0.0635, 0.0),
            ]
            for i in range(len(spots) - 1):
                p, q, a, b = spots[i], spots[i + 1], outs[i], outs[i + 1]
                for (h0, d0), (h1, d1) in pairwise(section):
                    lift = 0.003
                    quad = [
                        (*(p + a * (d0 + lift)), low + h0),
                        (*(q + b * (d0 + lift)), low + h0),
                        (*(q + b * (d1 + lift)), low + h1),
                        (*(p + a * (d1 + lift)), low + h1),
                    ]
                    lean = (h0 + h1) / 2
                    up = 0.8 if d1 < d0 else -0.8 if d1 > d0 else 0.0
                    t.face(quad, BRASS, (a.x, a.y, up if lean > 0 else 0.0))
            screws = [(x.x, NARROW - 0.035, top - 0.002) for x in spaced((0.5, 0), (-2.2, 0), 0.3)]
            t.bolts(screws, (0, 0, 1), FLAT.shaded(1.25), 0.0105)
            for x in (-0.6, -1.65):
                t.box(
                    (x - 0.003, x + 0.003),
                    (0.62, NARROW - 0.004),
                    (top - 0.003, top - 0.0008),
                    SOOT,
                )
            t.tube((-0.72, 0.862, 1.47), (-2.3, 0.862, 1.47), 0.0105, STEEL, 8)
            t.tube((-2.3, 0.862, 1.47), (-3.55, 0.862, 1.47), 0.0105, STEEL, 8)
            for x in (-0.76, -1.7, -2.9):
                t.box((x - 0.02, x + 0.02), (0.85, 0.874), (1.455, 1.509), FORGED, 0.003)
                nut(t, (x + 0.05, 0.862, 1.47), (1, 0, 0), STEEL, 0.017)
            t.tube((-0.7, 0.8, 1.43), (-3.55, 0.8, 1.43), 0.02, BLACK, 10)
        for x in (0.45, -0.35, -1.0, -1.9, -2.25):
            foot = 0.6 if x > -1.3 else 0.68
            arm = [
                (foot, 1.5),
                (NARROW - 0.03, 1.5),
                (NARROW - 0.03, 1.485),
                (foot + 0.05, 1.4),
                (foot - 0.02, 1.33),
                (foot - 0.06, 1.38),
            ]
            t.sheet("front", arm, (x - 0.01, x + 0.01), BLACK)


PILOT_TIP = (4.52, 0.115)
STEEL_BROWN = Paint((52, 40, 40), "gloss")
"""The pilot's rods and irons: black over brown, in varnish."""


def _deck_edge() -> list[tuple[float, float, float]]:
    """The front platform's left edge from behind the cylinder forward, and how low its side hangs there."""
    spots = [
        (1.77, 0.615, 0.9),
        (2.05, 0.63, 0.9),
        (2.25, 0.7, 0.89),
        (2.46, 0.83, 0.855),
        (2.69, 1.04, 0.8),
        (2.82, 1.17, 0.75),
    ]
    spots += [
        (2.88, 1.27, 0.712),
        (2.96, 1.325, 0.705),
        (3.06, 1.345, 0.705),
        (3.15, 1.335, 0.705),
        (3.21, 1.29, 0.705),
    ]
    return [tuple(p) for p in curved(spots, 3)]


def front_end(t: Train) -> None:
    """The platform over the pony truck in sheet iron with a waved side lined in red and white, the step boxes at its
    corners, brass sockets for the flags, the stand in its middle, and the dark varnished beam."""
    edge = _deck_edge()
    half = [(x, y) for x, y, _ in edge]
    plan = [*half, (3.21, 0.0), (1.77, 0.0)]
    with t.both_sides():
        t.sheet("top", plan, (DECK - 0.012, DECK), FLAT.as_("matte"))
        for (x0, y0, z0), (x1, y1, z1) in pairwise(edge):
            out = Vector((-(y1 - y0), x1 - x0, 0)).normalized()
            t.face([(x0, y0, z0), (x1, y1, z1), (x1, y1, DECK), (x0, y0, DECK)], BLACK, out)
            inside = [
                Vector((x, y, z)) - out * 0.02
                for x, y, z in ((x0, y0, z0), (x1, y1, z1), (x1, y1, DECK), (x0, y0, DECK))
            ]
            t.face(inside, BLACK, -out)
            t.face([(x0, y0, z0), (x1, y1, z1), inside[1], inside[0]], BLACK, (0, 0, -1))
        lips = []
        for i, (x, y, z) in enumerate(edge):
            a, b = Vector(edge[max(i - 1, 0)][:2]), Vector(edge[min(i + 1, len(edge) - 1)][:2])
            way = (b - a).normalized()
            lips.append((Vector((x, y, 0)), Vector((-way.y, way.x, 0)), z))
        with only_afar(t, BLACK, 0.5):
            for (p, a, zp), (q, b, zq) in pairwise(lips[1:]):
                if p.x < 1.86:
                    continue
                for (lo, hi), (lo2, hi2) in (
                    ((DECK - 0.075, DECK - 0.005), (DECK - 0.075, DECK - 0.005)),
                    ((zp + 0.004, zp + 0.07), (zq + 0.004, zq + 0.07)),
                ):
                    quad = [
                        p + a * 0.0006 + Vector((0, 0, lo)),
                        q + b * 0.0006 + Vector((0, 0, lo2)),
                        q + b * 0.0006 + Vector((0, 0, hi2)),
                        p + a * 0.0006 + Vector((0, 0, hi)),
                    ]
                    t.face(quad, RED, a)
        with t.fine():
            for lo, hi, paint in ((0.006, 0.027, RED), (0.036, 0.045, WHITE)):
                for (p, a, zp), (q, b, zq) in pairwise(lips):
                    if p.x < 1.83:
                        continue
                    for z0, z1, z2, z3 in (
                        (DECK - hi, DECK - lo, DECK - lo, DECK - hi),
                        (zp + lo, zp + hi, zq + hi, zq + lo),
                    ):
                        quad = [
                            p + a * 0.003 + Vector((0, 0, z0)),
                            p + a * 0.003 + Vector((0, 0, z1)),
                            q + b * 0.003 + Vector((0, 0, z2)),
                            q + b * 0.003 + Vector((0, 0, z3)),
                        ]
                        t.face(quad, paint, a)
            close = min(range(len(lips)), key=lambda i: abs(lips[i][0].x - 1.84))
            p, a, z = lips[close]
            for lo, hi, paint, gap in ((0.0, 0.021, RED, 0.006), (0.03, 0.039, WHITE, 0.036)):
                quad = [
                    (p.x + u, p.y + 0.003 + u * 0.05, h)
                    for u, h in ((lo, z + gap), (hi, z + gap), (hi, DECK - gap), (lo, DECK - gap))
                ]
                t.face(quad, paint, a)

        x, plate = 3.21, rect(0.975, 1.29, 0.705, 0.997)
        t.sheet("front", plate, (x - 0.02, x + 0.012), BLACK)
        with t.faint(BLACK, 0.3):
            for d0, d1, paint in ((0.0, 0.021, RED), (0.031, 0.04, WHITE)):
                a, b = (
                    rect(0.975 + d0, 1.29 - d0, 0.705 + d0, 0.997 - d0),
                    rect(0.975 + d1, 1.29 - d1, 0.705 + d1, 0.997 - d1),
                )
                for k in range(4):
                    j = (k + 1) % 4
                    t.face(
                        [
                            (x + 0.0145, *a[k]),
                            (x + 0.0145, *a[j]),
                            (x + 0.0145, *b[j]),
                            (x + 0.0145, *b[k]),
                        ],
                        paint,
                        (1, 0, 0),
                    )
        box, face = (1.05, 1.378), x + 0.075
        low, high = 0.725, 0.968
        hole = rect(1.216, 1.352, low + 0.03, high - 0.03, 0.014)
        t.sheet(
            "front",
            rect(*box, low, high, 0.018),
            (face - 0.008, face),
            STEEL_BROWN,
            holes=[hole],
            bevel=0.004,
        )
        for a, b in ((box[0], box[0] + 0.012), (1.202, 1.216), (box[1] - 0.012, box[1])):
            t.box((x + 0.012, face - 0.007), (a, b), (low + 0.012, high - 0.012), STEEL_BROWN)
        for a, b in ((low + 0.004, low + 0.02), (high - 0.02, high - 0.004)):
            t.box((x + 0.012, face - 0.007), box, (a, b), STEEL_BROWN)
        t.face(
            [(x + 0.018, u, v) for u, v in rect(1.212, box[1], low + 0.01, high - 0.01)],
            DEEP,
            (1, 0, 0),
        )
        with t.fine():
            t.sheet(
                "front",
                rect(1.072, 1.192, low + 0.03, high - 0.03, 0.01),
                (face, face + 0.007),
                STEEL_BROWN.shaded(1.15),
                bevel=0.003,
            )
            for h in (low + 0.07, high - 0.07):
                t.box(
                    (face + 0.007, face + 0.018),
                    (1.176, 1.212),
                    (h - 0.012, h + 0.012),
                    STEEL_BROWN,
                    0.003,
                )

        x, y = 3.047, 1.196
        socket = [
            (DECK, 0.062),
            (DECK + 0.008, 0.062),
            (DECK + 0.014, 0.05),
            (DECK + 0.024, 0.05),
            (DECK + 0.03, 0.04),
            (DECK + 0.045, 0.031),
        ]
        socket += [
            (DECK + 0.07, 0.0235),
            (DECK + 0.165, 0.0225),
            (DECK + 0.17, 0.03),
            (DECK + 0.184, 0.03),
            (DECK + 0.19, 0.024),
            (DECK + 0.19, 0.0155),
            (DECK + 0.1, 0.0155),
        ]
        t.turned((x, y, 0), (x, y, 1), socket, BRASS, 12, caps=False)
        with t.fine():
            for p in around((x, y, DECK + 0.01), (0, 0, 1), 0.055, 4, 45.0):
                t.bolts([p], (0, 0, 1), BRONZE, 0.007)

    x = PONY - 0.005
    drum = [(DECK, 0.092), (DECK + 0.012, 0.092), (DECK + 0.016, 0.074)]
    for k in range(4):
        h = DECK + 0.022 + 0.032 * k
        drum += [(h, 0.066), (h + 0.006, 0.074), (h + 0.022, 0.074), (h + 0.028, 0.066)]
    drum += [
        (DECK + 0.158, 0.066),
        (DECK + 0.162, 0.1),
        (DECK + 0.17, 0.106),
        (DECK + 0.184, 0.106),
        (DECK + 0.192, 0.098),
        (DECK + 0.196, 0.05),
    ]
    drum += [
        (DECK + 0.225, 0.046),
        (DECK + 0.23, 0.062),
        (DECK + 0.244, 0.062),
        (DECK + 0.248, 0.036),
        (DECK + 0.25, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), drum, BLACK, 14, caps=False)
    t.turned(
        (x, 0, DECK + 0.246),
        (x, 0, 9),
        [(0.0, 0.045), (0.07, 0.045), (0.076, 0.038), (0.076, 0.0)],
        BLACK,
        6,
        caps=False,
    )
    with t.fine():
        t.turned(
            (x, 0, DECK + 0.32),
            (x, 0, 9),
            [(0.0, 0.021), (0.014, 0.02), (0.018, 0.0)],
            FORGED,
            10,
            caps=False,
        )

    wood = grain((0, 1, 0), 0.13, 9.0)
    with t.tinted(wood):
        t.box((3.06, 3.215), (-0.973, 0.973), (0.897, DECK - 0.003), BEAM_WOOD, 0.01)
    t.box((3.07, 3.222), (-0.97, 0.97), (0.71, 0.895), STEEL_BROWN, 0.006)
    with t.fine():
        t.face([(3.2165, u, v) for u, v in rect(-0.97, 0.97, 0.892, 0.8985)], SOOT, (1, 0, 0))
        for s, h in product((-1, 1), (0.86, 0.816, 0.766)):
            nut(t, (3.222, s * 0.912, h), (1, 0, 0), FORGED, 0.018)
        for y in (-0.45, -0.15, 0.15, 0.45):
            nut(t, (3.14, y, DECK - 0.004), (0, 0, 1), FORGED, 0.017)
        for y in (-0.8, 0.8):
            nut(t, (3.14, y, DECK - 0.004), (0, 0, 1), FORGED, 0.017)


def pilot(t: Train) -> None:
    """The pilot: eleven round rods a side from eyes on the beam down to a flat V of iron, its heavy bar down the middle with
    the flat eye for the coupling link, and the braces behind."""
    tip, foot = PILOT_TIP
    iron = STEEL_BROWN
    top_x, top_z = 3.248, 0.82
    corner = (3.24, 1.0)
    outline = [
        (tip + 0.12, 0.045),
        (tip + 0.115, 0.08),
        (tip + 0.02, 0.135),
        (corner[0], corner[1]),
        (corner[0], corner[1] - 0.115),
        (tip - 0.13, 0.055),
    ]
    with t.both_sides():
        t.sheet(
            "top",
            [*outline, (tip - 0.13, 0.0), (tip + 0.12, 0.0)],
            (foot - 0.014, foot + 0.014),
            iron,
            bevel=0.004,
        )
        for k in range(11):
            y_top, x_foot, y_foot = 0.833 - 0.0755 * k, 3.378 + 0.105 * k, 0.869 - 0.0789 * k
            head, end = Vector((top_x, y_top, top_z)), Vector((x_foot, y_foot, foot + 0.02))
            way = (end - head).normalized()
            t.tube(head + way * 0.012, end - way * 0.02, 0.0155, iron, 6)
            flat = Vector((way.x, way.y, 0)).normalized()
            t.tube(end - way * 0.05, end + Vector((0, 0, 0.004)), 0.0165, iron, 6)
            with t.fine():
                eye = [(-0.016, 0.02), (-0.013, 0.025), (0.013, 0.025), (0.016, 0.02)]
                t.turned(
                    (top_x - 0.001, y_top, top_z),
                    (9, y_top, top_z),
                    [(u + 0.014, r) for u, r in eye],
                    iron,
                    6,
                )
                t.bolts([(top_x + 0.029, y_top, top_z)], (1, 0, 0), FORGED, 0.0135)
                pad = end + flat * 0.03
                across = Vector((-flat.y, flat.x, 0)) * 0.022
                lug = [
                    end - flat * 0.012 - across,
                    pad + flat * 0.018 - across,
                    pad + flat * 0.018 + across,
                    end - flat * 0.012 + across,
                ]
                low, high = foot + 0.0135, foot + 0.024
                t.face([(p.x, p.y, high) for p in lug], iron, (0, 0, 1))
                for i in range(4):
                    a, b = lug[i], lug[(i + 1) % 4]
                    t.face(
                        [(a.x, a.y, low), (b.x, b.y, low), (b.x, b.y, high), (a.x, a.y, high)],
                        iron,
                        Vector((b.y - a.y, a.x - b.x, 0)),
                    )
                nut(t, (pad.x, pad.y, high), (0, 0, 1), FORGED, 0.0145)
                nut(t, (pad.x, pad.y, foot - 0.014), (0, 0, -1), FORGED, 0.0125)
        t.box((3.18, 3.255), (0.86, 0.95), (foot - 0.01, 0.712), iron, 0.006)
        with t.fine():
            nut(t, (3.255, 0.905, 0.2), (1, 0, 0), FORGED, 0.017)
            nut(t, (3.255, 0.905, 0.62), (1, 0, 0), FORGED, 0.017)
        t.bar([(3.17, 0.91, 0.18), (2.72, 0.72, 0.7)], 0.06, 0.02, iron)
        t.bar([(3.21, 0.3, 0.72), (3.21, -0.42, foot + 0.02)], 0.05, 0.016, iron, (1, 0, 0))
        t.bar([(3.2, 0.62, 0.7), (4.05, 0.24, foot + 0.03)], 0.04, 0.018, iron)
        t.box((3.222, 3.285), (0.045, 0.078), (0.752, 0.882), iron, 0.012)
        t.turned(
            (3.29, 0.04, 0.823),
            (3.29, 9, 0.823),
            [(0.0, 0.052), (0.034, 0.052), (0.04, 0.046)],
            iron,
            18,
        )
        with t.fine():
            nut(t, (3.29, 0.08, 0.823), (0, 1, 0), FORGED, 0.022)
    knuckle, elbow, end = (
        Vector((3.29, 0, 0.823)),
        Vector((4.33, 0, 0.268)),
        Vector((tip - 0.02, 0, 0.158)),
    )
    way = (elbow - knuckle).normalized()
    t.turned((3.29, -0.036, 0.823), (3.29, 9, 0.823), [(0.0, 0.055), (0.072, 0.055)], iron, 18)
    t.turned(knuckle + way * 0.03, elbow, [(0.0, 0.034), (0.06, 0.0365), (1.06, 0.0365)], iron, 16)
    t.turned(
        elbow - way * 0.05,
        elbow + way * 0.07,
        [(0.0, 0.034), (0.008, 0.046), (0.112, 0.046), (0.12, 0.036)],
        iron,
        8,
    )
    t.bar([elbow + way * 0.05, end - Vector((0.05, 0, -0.01)), end], 0.085, 0.034, iron, (0, 0, 1))
    ring = [(-0.017, 0.062), (0.017, 0.062), (0.017, 0.028), (-0.017, 0.028)]
    t.turned((end.x + 0.04, 0, end.z), (end.x + 0.04, 0, 9), ring, iron, 22, closed=True)
    pin = [
        (-0.03, 0.0235),
        (0.03, 0.0235),
        (0.036, 0.033),
        (0.052, 0.033),
        (0.066, 0.024),
        (0.072, 0.0),
    ]
    t.turned((end.x + 0.04, 0, end.z), (end.x + 0.04, 0, 9), pin, iron, 14, caps=False)


ROOF_SPAN = ((-5.55, -2.93), 1.37)
"""How far the cab's roof reaches back, ahead and to each side."""
EAVES, CROWN = 3.345, 3.49
INSIDE = 1.205
FLOOR = 1.2
"""The floor her crew stand on before the fire, sunk below the running boards."""
UPPER = (
    (0.0, 3.168),
    (0.012, 3.17),
    (0.03, 3.19),
    (0.036, 3.226),
    (0.05, 3.232),
    (0.054, 3.262),
    (0.07, 3.27),
    (0.092, 3.3),
    (0.112, 3.325),
    (0.12, 3.334),
)
"""The cornice under the roof's edge: how far each corner of it stands out from the walls, and how high."""


def _roof_height(y: float) -> float:
    """How high the roof stands that far from its ridge: two low slopes of canvas eased over the middle."""
    half = ROOF_SPAN[1]
    share = min(1.0, abs(y) / half)
    return EAVES + 0.04 + (CROWN - EAVES - 0.04) * (1.0 - share**1.25)


def _arched(
    u: tuple[float, float], v: tuple[float, float], rise: float, r: float = 0.05, n: int = 4
) -> Outline:
    """A window with a level foot, a low arch over it `rise` high and corners rounded into that."""
    a, b = u
    middle, half = (a + b) / 2, (b - a) / 2
    high = [
        (middle + half * c, v[1] + rise * (1.0 - c * c))
        for c in (1.0 - 2.0 * i / (2 * n) for i in range(2 * n + 1))
    ]
    outline = [(a, v[0]), (b, v[0]), *high]
    corner = len(outline) - 1
    return rounded(outline, [0.0 if i not in (2, corner) else r for i in range(len(outline))], 3)


def _pill(u: tuple[float, float], v: tuple[float, float], n: int = 12) -> Outline:
    """An oblong with round ends."""
    r, middle = (v[1] - v[0]) / 2, (v[0] + v[1]) / 2
    return [*arc(u[1] - r, middle, r, -90.0, 90.0, n), *arc(u[0] + r, middle, r, 90.0, 270.0, n)]


def _edged(t: Train, name: str, at: float, ring: Outline) -> None:
    """A half-round moulding round an opening, its crown gilded, on the wine of the cab; from afar a broader dull line."""
    with t.fine():
        rim = [(-0.025, 0.0), (-0.0095, 0.018), (0.0045, 0.018), (0.02, 0.0)]
        t.moulding(name, at, ring, rim, [WINE.shaded(1.12), GOLD, WINE.shaded(0.88)])
    with only_afar(t, WINE, 0.36):
        _strip(t, name, at, ring, 0.066, LINE, 0.0008, closed=True)


def _roof(t: Train) -> None:
    """The roof reaching far out over the footplate and the tender: two low slopes of pale canvas on tin laid in sheets, over
    a deep cornice of dark wood with three gold lines along it."""
    (rear, ahead), half = ROOF_SPAN
    ys = [half * k / 6 for k in range(-6, 7)]
    xs = [p.x for p in spaced((rear, 0), (ahead, 0), 0.44)]
    with t.tinted(patches(0.5, 0.1, 7.0)):
        for (a, b), (y, w) in product(pairwise(xs), pairwise(ys)):
            t.face(
                [
                    (a, y, _roof_height(y)),
                    (b, y, _roof_height(y)),
                    (b, w, _roof_height(w)),
                    (a, w, _roof_height(w)),
                ],
                ROOF,
                (0, 0, 1),
            )
    seam = ROOF.shaded(0.76)
    with t.tinted(patches(0.5, 0.1, 7.0)):
        for x, (y, w) in product(xs[1:-1], pairwise(ys)):
            spots = ((x - 0.036, y), (x + 0.036, y), (x + 0.036, w), (x - 0.036, w))
            t.face(
                [(a, b, _roof_height(b) + 0.0004) for a, b in spots],
                ROOF.towards(seam, 0.42),
                (0, 0, 1),
            )
            with t.fine():
                t.face([(a, b, _roof_height(b) + 0.0016) for a, b in spots], ROOF, (0, 0, 1))
    with t.fine():
        for x, (y, w) in product(xs[1:-1], pairwise(ys)):
            spots = ((x - 0.015, y), (x + 0.015, y), (x + 0.015, w), (x - 0.015, w))
            t.face([(a, b, _roof_height(b) + 0.0032) for a, b in spots], seam, (0, 0, 1))
    with t.fine(), t.both_sides():
        spots = ((rear, 0.605), (ahead, 0.605), (ahead, 0.635), (rear, 0.635))
        t.face([(a, b, _roof_height(b) + 0.0036) for a, b in spots], seam, (0, 0, 1))
        nails = [
            (p.x, half - 0.03, _roof_height(half - 0.03) + 0.0005)
            for p in spaced((rear + 0.05, 0), (ahead - 0.05, 0), 0.13)
        ]
        heads(t, nails, (0, 0.1, 1), ROOF.shaded(0.8), 0.009)

    edge = _roof_height(half)
    pale = ROOF.shaded(1.12)
    with t.both_sides():
        t.face(
            [
                (rear, half, edge),
                (ahead, half, edge),
                (ahead, half, EAVES - 0.008),
                (rear, half, EAVES - 0.008),
            ],
            pale,
            (0, 1, 0),
        )
        shape = [(out - UPPER[-1][0], z) for out, z in UPPER]

        def along(a: tuple[float, float], b: tuple[float, float], lift: float = 0.0) -> list[Point]:
            """A strip of the cornice between two of its corners, cut aslant where it turns round the roof's."""
            (one, low), (two, high) = a, b
            return [
                (rear - one, half + one + lift, low),
                (ahead + one, half + one + lift, low),
                (ahead + two, half + two + lift, high),
                (rear - two, half + two + lift, high),
            ]

        for a, b in pairwise(shape):
            t.face(along(a, b), WINE, (0, b[1] - a[1] + 0.02, a[0] - b[0]))
        t.face(
            [
                (rear, half, EAVES - 0.011),
                (ahead, half, EAVES - 0.011),
                (ahead, half, EAVES - 0.008),
                (rear, half, EAVES - 0.008),
            ],
            WINE,
            (0, 1, 0),
        )
        with only_afar(t, WINE, 0.42):
            for a, b in pairwise(shape[5:]):
                t.face(along(a, b, 0.0008), LINE, (0, b[1] - a[1] + 0.02, a[0] - b[0]))
        with t.fine():
            for z, out in ((3.3365, -0.0015), (3.264, -0.0625), (3.229, -0.0775)):
                bead = half_round(0.0135, 0.0085, 3)
                t.moulding(
                    "left",
                    half + out,
                    [(rear - out, z), (ahead + out, z)],
                    bead,
                    GOLD,
                    closed=False,
                )

    under = [(y, _roof_height(y) - 0.05) for y in (0.0, 0.35, 0.8, INSIDE - 0.02, half - 0.03)]
    with t.both_sides():
        for (a, b), (c, d) in pairwise(under):
            t.face(
                [
                    (rear + 0.02, a, b),
                    (ahead - 0.02, a, b),
                    (ahead - 0.02, c, d),
                    (rear + 0.02, c, d),
                ],
                GREEN.shaded(0.86),
                (0, 0, -1),
            )
        with t.fine():
            for x in (-5.2, -4.72, -4.2, -3.65):
                t.bar([(x, y, z - 0.02) for y, z in under[:-1]], 0.04, 0.05, GREEN.shaded(0.7))
    for x, way in ((ahead, 1), (rear, -1)):
        crest = [(y, _roof_height(y)) for y in ys]
        for (a, b), (c, d) in pairwise(crest):
            t.face([(x, a, b), (x, c, d), (x, c, d - 0.042), (x, a, b - 0.042)], pale, (way, 0, 0))
        steps = [(z - EAVES, out - UPPER[-1][0]) for out, z in UPPER]

        def across(
            k: int,
            one: float,
            low: float,
            two: float,
            high: float,
            lift: float = 0.0,
            crest=crest,
            x: float = x,
            way: int = way,
        ) -> list[Point]:
            """A piece of the cornice over the end of the roof, following its slopes."""
            (a, b), (c, d) = crest[k], crest[k + 1]
            pull = [(half + r) / half for r in (one, two)]
            return [
                (x + way * (one + lift), a * pull[0], b - 0.042 + low),
                (x + way * (one + lift), c * pull[0], d - 0.042 + low),
                (x + way * (two + lift), c * pull[1], d - 0.042 + high),
                (x + way * (two + lift), a * pull[1], b - 0.042 + high),
            ]

        for (low, one), (high, two) in pairwise(steps):
            for k in range(len(crest) - 1):
                t.face(across(k, one, low, two, high), WINE, (way, 0, -0.1))
        with only_afar(t, WINE, 0.42):
            for (low, one), (high, two) in pairwise(steps[5:]):
                for k in range(len(crest) - 1):
                    t.face(across(k, one, low, two, high, 0.0008), LINE, (way, 0, -0.1))
        with t.fine():
            for low, out in ((-0.0085, 0.002), (-0.081, -0.0575), (-0.116, -0.0725)):
                for k in range(len(crest) - 1):
                    t.face(
                        across(k, out, low - 0.0065, out, low + 0.0065, 0.002), GOLD, (way, 0, 0)
                    )

    x0, x1, wide = -4.3, -3.62, 0.34
    lift = 0.052
    ridge = [(y, _roof_height(y)) for y in (-wide, -wide / 2, 0.0, wide / 2, wide)]
    lid = ROOF.shaded(0.88)
    for (a, b), (c, d) in pairwise(ridge):
        t.face(
            [(x0, a, b + lift), (x1, a, b + lift), (x1, c, d + lift), (x0, c, d + lift)],
            lid,
            (0, 0, 1),
        )
        for x, way in ((x0, -1), (x1, 1)):
            t.face(
                [(x, a, b), (x, c, d), (x, c, d + lift), (x, a, b + lift)],
                lid.shaded(0.8),
                (way, 0, 0),
            )
    for y in (-wide, wide):
        z = _roof_height(y)
        t.face(
            [(x0, y, z), (x1, y, z), (x1, y, z + lift), (x0, y, z + lift)],
            lid.shaded(0.8),
            (0, y, 0),
        )
    with t.fine():
        for y in (-0.2, 0.2):
            z = _roof_height(y)
            t.box(
                (x1 - 0.12, x1 + 0.055),
                (y - 0.022, y + 0.022),
                (z + lift - 0.004, z + lift + 0.007),
                FORGED,
                0.003,
            )
            t.tube(
                (x1 + 0.008, y - 0.035, z + 0.04),
                (x1 + 0.008, y + 0.035, z + 0.04),
                0.013,
                FORGED,
                8,
            )
        z = CROWN + lift
        grip = [
            (x0 + 0.05, -0.07, z - 0.004),
            (x0 + 0.05, -0.065, z + 0.03),
            (x0 + 0.05, 0.065, z + 0.03),
            (x0 + 0.05, 0.07, z - 0.004),
        ]
        t.pipe(grip, 0.008, FORGED, 6, 0.015)


def _name(t: Train) -> None:
    """Her name in raised brass letters on both sides of the cab, in a sunk panel with round ends and a gilt moulding."""
    u, v = (-4.568, -3.21), (1.753, 2.174)
    middle = (-4.33 - 3.337) / 2
    for name, s in (("left", 1), ("right", -1)):
        at = s * CAB_OUT
        ring = _pill(u, v)
        slope = [
            (-0.03, 0.0),
            (-0.0155, 0.018),
            (0.006, 0.016),
            (0.014, 0.007),
            (0.026, 0.005),
            (0.044, -0.013),
        ]
        with only_afar(t, WINE, 0.34):
            _strip(t, name, at, ring, 0.07, LINE, 0.0004, closed=True)
        with t.fine():
            t.moulding(name, at, ring, slope, [WINE, LINE.towards(WINE, 0.35), WINE, WINE, WINE])
            t.moulding(
                name,
                at,
                ring,
                [(-0.0135, 0.0165), (-0.008, 0.0212), (0.0, 0.0212), (0.0055, 0.0158)],
                GOLD,
            )
            inner = _pill((u[0] + 0.036, u[1] - 0.036), (v[0] + 0.036, v[1] - 0.036))
            t.lining(name, at - s * 0.0135, inner, 0.0075, LINE)
        shade = Paint((92, 58, 40))
        spot = (middle - s * 0.02, 1.9565)
        with t.fine():
            t.lettering(
                "EMPIRE.",
                name,
                at - s * 0.011,
                spot,
                0.119,
                BRASS.as_("paint"),
                "clarendon",
                1.05,
                shade=shade,
                depth=0.014,
                bold=0.006,
                curves=2,
            )
        afar = BRASS.as_("paint").towards(SHADE, 0.28)
        t.lettering(
            "EMPIRE.",
            name,
            at - s * 0.0125,
            spot,
            0.119,
            afar,
            "clarendon",
            1.05,
            depth=0.004,
            bold=0.006,
            curves=1,
        )


def cab(t: Train) -> None:
    """The cab of varnished wood in deep wine: two arched windows a side over a sill, her name below them, in front a door
    and a small window on each side of the boiler, at the back a wide opening between two arched panels, all edged in gold."""
    back, front = CAB
    out, low, top = CAB_OUT, BOARDS - 0.004, 3.2
    sill = 2.318
    lights = [
        _arched((a, b), (sill, 3.095), 0.092, 0.075)
        for a, b in ((-3.863, -3.166), (-4.592, -3.897))
    ]
    panel_hole = _pill((-4.568, -3.21), (1.753, 2.174))
    with t.both_sides():
        with t.tinted(grain((1, 0, 0), 0.07, 3.0)):
            t.sheet(
                "side", rect(back, front, low, top), (out - 0.022, out), WINE, [*lights, panel_hole]
            )
        t.sheet(
            "side",
            rect(back + 0.03, front - 0.03, low, top),
            (out - 0.045, out - 0.022),
            GREEN,
            lights,
        )
        t.face(
            [(u, out - 0.0135, v) for u, v in _pill((-4.6, -3.18), (1.72, 2.2))], SHADE, (0, 1, 0)
        )
        with t.fine():
            t.box(
                (back - 0.012, front + 0.02), (out - 0.004, out + 0.03), (2.262, 2.284), WINE, 0.007
            )
            t.box(
                (back - 0.005, front + 0.012),
                (out - 0.004, out + 0.012),
                (low, low + 0.03),
                WINE,
                0.005,
            )
        t.box((back - 0.004, front + 0.01), (out - 0.01, out + 0.014), (3.145, 3.2), WINE, 0.005)
    for name, s in (("left", 1), ("right", -1)):
        at = s * out
        for ring in lights:
            _edged(t, name, at, ring)
        with t.fine():
            line = half_round(0.0135, 0.008, 3)
            t.moulding(
                name,
                s * (out + 0.03),
                [(back, 2.274), (front + 0.012, 2.274)],
                line,
                GOLD,
                closed=False,
            )
            post = half_round(0.014, 0.007, 3)
            t.moulding(name, at, [(-3.066, 2.32), (-3.066, 3.12)], post, GOLD, closed=False)
        with only_afar(t, WINE, 0.34):
            _strip(t, name, at, [(back, 2.292), (front, 2.292)], 0.1, LINE, 0.0004)
    with t.both_sides():
        pane = [
            (-3.724, 2.416),
            (-3.31, 2.416),
            *_arched((-3.724, -3.31), (2.416, 2.99), 0.052, 0.0)[2:],
        ]
        frame = _arched((-3.858, -3.171), (sill + 0.004, 3.09), 0.09, 0.07)
        t.sheet("side", frame, (out - 0.05, out - 0.024), WINE.shaded(1.06), [pane], bevel=0.0)
        t.sheet(
            "side",
            [(u, v) for u, v in _arched((-3.74, -3.294), (2.4, 3.0), 0.06, 0.0)],
            (out - 0.04, out - 0.036),
            WINDOW,
        )
        with t.fine():
            t.moulding(
                "left",
                out - 0.024,
                pane,
                [(-0.013, 0.0), (-0.009, 0.007), (0.0, 0.004), (0.004, -0.01)],
                WINE.shaded(1.4),
            )
    _name(t)

    crown = [(y, _roof_height(y) - 0.055) for y in (out, 0.8, 0.4, 0.0, -0.4, -0.8, -out)]
    hug = arc(0.0, WAIST[0], WAIST[1] + 0.002, 211.0, -31.0, 48)
    wall = [(-out, low), *hug, (out, low), *crown]
    doors = [
        _arched(tuple(sorted((s * 0.727, s * 1.157))), (2.065, 3.065), 0.075, 0.07) for s in (-1, 1)
    ]
    small = [
        _arched(tuple(sorted((s * 0.175, s * 0.645))), (2.84, 3.135), 0.05, 0.05) for s in (-1, 1)
    ]
    with t.tinted(grain((0, 1, 0), 0.07, 5.0)):
        t.sheet(
            "front",
            wall,
            (front - 0.022, front),
            WINE,
            small
            + [
                _arched(tuple(sorted((s * 0.797, s * 1.087))), (2.4, 2.995), 0.055, 0.05)
                for s in (-1, 1)
            ],
        )
    lining = [(max(-out + 0.03, min(out - 0.03, a)), b) for a, b in wall]
    glazed = [
        _arched(tuple(sorted((s * 0.797, s * 1.087))), (2.4, 2.995), 0.055, 0.05) for s in (-1, 1)
    ]
    t.sheet("front", lining, (front - 0.045, front - 0.022), GREEN, small + glazed)
    for ring in small + glazed:
        us, vs = zip(*ring, strict=True)
        wide = rect(min(us) - 0.01, max(us) + 0.01, min(vs) - 0.01, max(vs) + 0.01)
        t.sheet("front", wide, (front - 0.034, front - 0.03), WINDOW)
    for ring in doors + small:
        _edged(t, "front", front, ring)
    with t.fine():
        for ring in glazed:
            t.moulding(
                "front",
                front,
                ring,
                [(-0.02, 0.0), (-0.014, 0.008), (-0.002, 0.006), (0.006, -0.008)],
                WINE.shaded(1.4),
            )
    with t.both_sides():
        step = rect(0.747, 1.137, 1.696, 1.956)
        with t.fine():
            t.moulding(
                "front",
                front,
                step,
                [
                    (-0.02, 0.0),
                    (-0.014, 0.01),
                    (-0.004, 0.013),
                    (0.006, 0.013),
                    (0.014, 0.006),
                    (0.022, 0.0),
                ],
                [WINE, WINE.shaded(1.3), GOLD, WINE, WINE.shaded(0.75)],
            )
            t.lining("front", front, rect(0.785, 1.099, 1.734, 1.918), 0.005, LINE)
            for y, z in (
                (0.69, 1.66),
                (0.69, 1.99),
                (1.2, 1.66),
                (1.2, 1.99),
                (1.2, 2.25),
                (0.69, 2.25),
            ):
                if y * y + (z - WAIST[0]) ** 2 > (WAIST[1] + 0.03) ** 2:
                    t.bolts([(front, y, z)], (1, 0, 0), WINE.shaded(1.3), 0.013)
            t.lining("front", front, rect(0.705, 1.18, 1.6, 3.165), 0.005, SOOT)
            for z in (2.2, 2.62, 3.0):
                t.tube(
                    (front + 0.005, 1.182, z - 0.04),
                    (front + 0.005, 1.182, z + 0.04),
                    0.0115,
                    BRASS,
                    8,
                )
            knob = [
                (0.0, 0.019),
                (0.006, 0.019),
                (0.01, 0.008),
                (0.03, 0.021),
                (0.046, 0.015),
                (0.05, 0.0),
            ]
            t.turned((front, 0.735, 2.03), (9, 0.735, 2.03), knob, BRASS, 12, caps=False)
        with only_afar(t, WINE, 0.36):
            _strip(t, "front", front, step, 0.07, LINE, 0.0008, closed=True)
        t.box((front - 0.012, front + 0.02), (0.0, out + 0.014), (3.17, 3.215), WINE, 0.006)

    middle, half = 0.92, 0.2
    rear_ring = [
        (middle + half, 1.83),
        *arc(middle, 2.89, half, 0.0, 180.0, 14),
        *arc(middle, 1.83, half, 180.0, 360.0, 14)[:-1],
    ]
    light = [
        (middle + half - 0.03, 2.62),
        *arc(middle, 2.89, half - 0.03, 0.0, 180.0, 12),
        (middle - half + 0.03, 2.62),
    ]
    with t.both_sides():
        inner = 0.65
        jamb = [(inner, low), (out, low), (out, 3.2), (inner, 3.2)]
        with t.tinted(grain((0, 0, 1), 0.06, 6.0)):
            t.sheet("front", jamb, (back, back + 0.022), WINE, [light])
        t.sheet(
            "front",
            [(inner, low), (out - 0.03, low), (out - 0.03, 3.2), (inner, 3.2)],
            (back + 0.022, back + 0.045),
            GREEN,
            [light],
        )
        us, vs = zip(*light, strict=True)
        t.sheet(
            "front",
            rect(min(us) - 0.01, max(us) + 0.01, min(vs) - 0.01, max(vs) + 0.01),
            (back + 0.028, back + 0.032),
            WINDOW,
        )
        with t.fine():
            t.moulding(
                "back",
                back,
                light,
                [(-0.012, 0.0), (-0.008, 0.008), (0.002, 0.005), (0.006, -0.01)],
                WINE.shaded(1.4),
            )
            t.box(
                (back - 0.012, back + 0.05), (inner - 0.014, inner + 0.012), (low, 3.2), WINE, 0.005
            )
            t.box(
                (back - 0.02, back + 0.01),
                (inner, out + 0.02),
                (low - 0.02, low + 0.028),
                WINE,
                0.006,
            )
            foot = half_round(0.0135, 0.008, 3)
            t.moulding(
                "back",
                back - 0.02,
                [(inner, low + 0.004), (out + 0.02, low + 0.004)],
                foot,
                GOLD,
                closed=False,
            )
        _edged(t, "back", back, rear_ring)
    lintel = [
        (-out, 3.2),
        *((y, _roof_height(y) - 0.055) for y in (-out, -0.6, 0.0, 0.6, out)),
        (out, 3.2),
    ]
    t.sheet("front", lintel, (back, back + 0.04), WINE)
    t.box((back - 0.014, back + 0.04), (-inner - 0.02, inner + 0.02), (3.115, 3.2), WINE, 0.006)
    with t.fine():
        t.moulding(
            "back",
            back - 0.014,
            [(-inner - 0.02, 3.16), (inner + 0.02, 3.16)],
            half_round(0.0135, 0.008, 3),
            GOLD,
            closed=False,
        )
    with only_afar(t, WINE, 0.36):
        _strip(
            t,
            "back",
            back - 0.014,
            [(-inner - 0.02, 3.155), (inner + 0.02, 3.155)],
            0.068,
            LINE,
            0.0008,
        )

    with t.both_sides():
        x, y = -4.652, out + 0.066
        t.tube((x, y, 1.71), (x, y, 2.0), 0.0165, BRASS, 12)
        with t.fine():
            for z in (1.71, 2.002):
                t.ball((x, y, z), 0.03, BRASS, 12)
                foot = [
                    (0.0, 0.034),
                    (0.007, 0.034),
                    (0.013, 0.017),
                    (0.03, 0.014),
                    (0.036, 0.024),
                    (0.05, 0.024),
                    (0.056, 0.014),
                    (0.066, 0.014),
                ]
                t.turned((x, out, z), (x, 9, z), foot, BRASS, 12)
                back_ball = [
                    (0.0, 0.03),
                    (0.01, 0.028),
                    (0.02, 0.016),
                    (0.034, 0.013),
                    (0.05, 0.03),
                    (0.066, 0.016),
                    (0.07, 0.0),
                ]
                t.turned(
                    (x + 0.012, y, z),
                    (9, y, z),
                    [(0.026 + u, r) for u, r in back_ball],
                    BRASS,
                    10,
                    caps=False,
                )
    _roof(t)


def footplate(t: Train) -> None:
    """Where her crew work: the sunk floor before the fire between two boxes with cushions, the backhead with its door, shelf,
    cocks, glass and gauge, the throttle across it, the tall reversing lever, and under the roof the gong and the cords.
    No photo shows any of it: it is as Baldwin's Moguls of the time had it."""
    back, front = CAB
    x = BACKHEAD
    seat = GREEN.shaded(0.9)
    t.boards(
        "top",
        (back - 0.05, x + 0.02),
        (-WELL + 0.012, WELL - 0.012),
        (FLOOR - 0.035, FLOOR),
        8,
        FLOORING,
        seed=3,
        groove=0.004,
    )
    with t.both_sides():
        t.box(
            (back - 0.02, x + 0.05),
            (WELL - 0.012, WELL + 0.012),
            (FLOOR - 0.05, BOARDS),
            WINE.as_("paint"),
        )
        t.boards(
            "top",
            (back + 0.03, front - 0.05),
            (WELL + 0.01, INSIDE),
            (BOARDS - 0.004, BOARDS + 0.022),
            4,
            FLOORING,
            seed=5,
            groove=0.004,
        )
        t.box((-4.63, -3.93), (0.83, INSIDE), (BOARDS + 0.02, 2.0), seat, 0.008)
        t.box((-4.65, -3.91), (0.81, INSIDE), (2.0, 2.075), CUSHION, 0.026)
        with t.fine():
            sunk = [(-0.014, 0.0), (-0.01, 0.008), (0.01, 0.008), (0.014, 0.0)]
            t.moulding("right", 0.83, rect(-4.57, -3.99, 1.67, 1.94), sunk, seat)
            t.box((-4.5, -3.96), (1.18, 1.262), (2.32, 2.35), CUSHION, 0.012)
            for u, v in product((-4.45, -4.28, -4.11), (0.92, 1.08)):
                t.ball((u, v, 2.074), 0.012, CUSHION.shaded(0.6), 8, 0.5)
            t.box((-4.68, -4.655), (0.85, INSIDE - 0.02), (2.1, 2.3), CUSHION, 0.012)

    skin, z, r = Paint((42, 41, 44)), WAIST[0], WAIST[1] - 0.02
    turns = [math.radians(-25.0 + 230.0 * i / 48) for i in range(49)]
    shape = [
        (0.535, FLOOR),
        (0.622, 1.42),
        *((r * math.cos(a), z + r * math.sin(a)) for a in turns),
        (-0.622, 1.42),
        (-0.535, FLOOR),
    ]
    t.sheet("front", shape, (x, x + 0.03), skin)
    with t.fine():
        rows = around((x, 0, z), (-1, 0, 0), r - 0.045, 60)
        heads(t, [p for p in rows if p.z > 1.68], (-1, 0, 0), skin.shaded(1.5), 0.012)
        for s in (-1, 1):
            heads(
                t,
                [(x, s * (0.505 + (h - FLOOR) * 0.38), h) for h in (1.27, 1.35, 1.43, 1.51, 1.59)],
                (-1, 0, 0),
                skin.shaded(1.5),
                0.012,
            )
        stays = [(x, b, c) for b in (-0.4, -0.28, 0.28, 0.4) for c in (1.3, 1.43, 1.56, 1.69)]
        heads(t, stays, (-1, 0, 0), skin.shaded(1.4), 0.011)

    door = 1.5
    hole = _arched((-0.21, 0.21), (door - 0.15, door + 0.09), 0.05, 0.06)
    leaf = _arched((-0.175, 0.175), (door - 0.12, door + 0.06), 0.045, 0.05)
    t.sheet("front", hole, (x - 0.026, x), FORGED, bevel=0.006)
    t.sheet("front", leaf, (x - 0.05, x - 0.026), skin.shaded(1.3), bevel=0.006)
    with t.fine():
        for h in (door - 0.075, door + 0.055):
            t.box((x - 0.06, x - 0.048), (-0.14, 0.222), (h - 0.014, h + 0.014), FORGED, 0.003)
        t.tube((x - 0.045, 0.222, door - 0.13), (x - 0.045, 0.222, door + 0.11), 0.013, STEEL, 10)
        t.bar(
            [
                (x - 0.054, -0.1, door - 0.01),
                (x - 0.09, -0.14, door - 0.01),
                (x - 0.09, -0.27, door + 0.02),
            ],
            0.016,
            0.02,
            STEEL,
        )
        t.turned(
            (x - 0.05, 0.0, door - 0.01),
            (x - 9, 0.0, door - 0.01),
            [(0.0, 0.05), (0.004, 0.05), (0.007, 0.044)],
            FORGED,
            16,
        )
        for a in range(0, 360, 60):
            spot = (
                x - 0.0575,
                0.028 * math.cos(math.radians(a)),
                door - 0.01 + 0.028 * math.sin(math.radians(a)),
            )
            t.turned(spot, (x - 9, *spot[1:]), [(0.0, 0.007), (0.0005, 0.007)], SOOT, 8)
        t.pipe(
            [
                (x - 0.06, -0.06, door + 0.08),
                (x - 0.1, -0.1, door + 0.11),
                (x - 0.12, -0.16, door + 0.26),
            ],
            0.005,
            STEEL,
            5,
            0.02,
        )

    t.box((x - 0.17, x), (-0.31, 0.31), (1.775, 1.79), FORGED, 0.004)
    with t.fine():
        t.box((x - 0.172, x - 0.164), (-0.31, 0.31), (1.775, 1.815), BRASS)
        for y in (-0.24, 0.24):
            t.bar([(x - 0.15, y, 1.774), (x - 0.01, y, 1.68)], 0.018, 0.018, FORGED)
    oil_can(t, (x - 0.085, 0.2, 1.79), 1.15, BRASS, 70.0)
    oil_can(t, (x - 0.08, 0.02, 1.79), 0.9, COPPER, -110.0)
    with t.fine():
        pot = [
            (0.0, 0.0),
            (0.0, 0.045),
            (0.09, 0.052),
            (0.094, 0.055),
            (0.1, 0.052),
            (0.09, 0.044),
            (0.03, 0.04),
            (0.03, 0.0),
        ]
        t.turned((x - 0.09, -0.19, 1.79), (x - 0.09, -0.19, 9), pot, COPPER, 12, caps=False)

        gland = [
            (0.0, 0.08),
            (0.014, 0.08),
            (0.02, 0.05),
            (0.085, 0.048),
            (0.09, 0.062),
            (0.115, 0.062),
            (0.12, 0.023),
            (0.19, 0.023),
        ]
        t.turned((x, 0.0, 2.24), (x - 9, 0.0, 2.24), gland, BRASS, 14)
        for y in (-0.055, 0.055):
            t.tube((x - 0.01, y, 2.24), (x - 0.14, y, 2.24), 0.009, STEEL, 8)
        t.bar(
            [(x - 0.17, 0.3, 2.26), (x - 0.17, 0.0, 2.24), (x - 0.18, -0.6, 2.17)],
            0.02,
            0.038,
            STEEL,
        )
        t.box((x - 0.18, x), (0.28, 0.32), (2.24, 2.28), FORGED, 0.004)
        t.turned(
            (x - 0.18, -0.47, 2.186),
            (x - 0.18, -9, 1.18),
            [(0.0, 0.014), (0.02, 0.023), (0.08, 0.025), (0.14, 0.02), (0.15, 0.0)],
            OAKEN,
            12,
        )
        t.bar([(x - 0.195, -0.33, 2.23), (x - 0.195, -0.52, 2.21)], 0.008, 0.012, STEEL)
        sweep = [
            (x - 0.145, 0.3 - 0.72 * math.cos(a), 2.26 - 0.72 * math.sin(a))
            for a in _turns(-16, 24, 9)
        ]
        t.bar(sweep, 0.012, 0.034, BRASS)
        t.tube(
            (x - 0.145, sweep[4][1], sweep[4][2]), (x, sweep[4][1], sweep[4][2]), 0.014, BRASS, 8
        )

        glass(t, (x, 0.44, 1.93), 1, 0.3, -1.0, FLOOR + 0.03)
        for k in range(3):
            cock(t, (x, -0.42 - 0.032 * k, 2.03 - 0.1 * k), (-1, 0, 0), 1.0)
        funnel = [(0.0, 0.012), (0.035, 0.075), (0.04, 0.075), (0.036, 0.07), (0.008, 0.01)]
        t.turned((x - 0.085, -0.46, 1.68), (x - 0.085, -0.46, 9), funnel, COPPER, 12, caps=False)
        drain = [
            (x - 0.085, -0.46, 1.69),
            (x - 0.085, -0.46, 1.52),
            (x - 0.04, -0.52, 1.42),
            (x - 0.04, -0.5, FLOOR),
        ]
        t.pipe(drain, 0.009, COPPER, 6, 0.04)
    dial(t, (x - 0.03, 0.06, 2.93), (-1, 0, 0), 0.125, BRASS, 55.0)
    with t.fine():
        t.pipe(
            [
                (x - 0.045, 0.06, 2.81),
                (x - 0.045, 0.06, 2.74),
                (x - 0.03, 0.1, 2.68),
                (x + 0.02, 0.1, 2.62),
            ],
            0.0095,
            COPPER,
            6,
            0.02,
        )
        bracket = [(x - 0.01, 0.06, 2.68), (x - 0.01, 0.06, 2.84)]
        t.bar(bracket, 0.05, 0.016, BRASS, (1, 0, 0))
        lamp = (x - 0.05, -0.17, 2.8)
        t.turned(
            lamp,
            (*lamp[:2], 9),
            [(0.0, 0.03), (0.006, 0.042), (0.05, 0.04), (0.062, 0.018), (0.075, 0.018)],
            BRASS,
            14,
        )
        t.turned(
            (*lamp[:2], 2.875),
            (*lamp[:2], 9),
            [(0.0, 0.018), (0.02, 0.024), (0.05, 0.018), (0.12, 0.013)],
            Paint((206, 214, 208), "glass"),
            12,
        )
        t.turned(
            (*lamp[:2], 2.945),
            (*lamp[:2], 9),
            [(0.0, 0.075), (0.035, 0.03), (0.04, 0.03), (0.003, 0.07)],
            COPPER,
            16,
            caps=False,
        )
        t.bar([(x - 0.02, -0.17, 2.68), (x - 0.03, -0.17, 2.805)], 0.03, 0.012, BRASS, (1, 0, 0))
        for y, to in ((-0.29, -0.66), (0.29, 0.66)):
            leaves = valve(t, (x, y, 2.5), (-1, 0, 0), 0.05, 1.0, BRASS, RED)
            t.pipe(
                [
                    leaves,
                    leaves - Vector((0, 0, 0.13)),
                    (x - 0.05, to, 2.2),
                    (x + 0.12, to + math.copysign(0.05, y), 1.98),
                    (x + 0.2, to + math.copysign(0.05, y), 1.66),
                ],
                0.013,
                COPPER,
                8,
                0.06,
            )
        leaves = valve(t, (x, -0.13, 2.52), (-1, 0, 0), 0.04, 0.8, BRASS, FORGED)
        t.pipe(
            [leaves, leaves + Vector((0, -0.05, 0.1)), (x + 0.05, -0.2, 2.72)],
            0.011,
            COPPER,
            8,
            0.03,
        )

        u, y = -4.05, -0.72
        base = BOARDS + 0.02
        t.bar([(u - 0.017, y, base - 0.07), (u - 0.12, y, 2.62)], 0.018, 0.062, STEEL, (1, 0, 0))
        t.turned(
            (u - 0.12, y, 2.6),
            (u - 0.136, y, 2.79),
            [(0.0, 0.018), (0.02, 0.025), (0.13, 0.025), (0.15, 0.015), (0.155, 0.0)],
            OAKEN,
            12,
        )
        t.bar([(u - 0.03, y, 2.3), (u - 0.065, y, 2.72)], 0.008, 0.013, STEEL, (1, 0, 0))
        rack = [
            (u + 0.85 * math.cos(math.radians(a)), base - 0.25 + 0.85 * math.sin(math.radians(a)))
            for a in range(68, 127, 5)
        ]
        for v in (y - 0.028, y + 0.028):
            t.bar([(p, v, q) for p, q in rack], 0.012, 0.05, FORGED)
        for p, q in (rack[0], rack[-1]):
            t.box((p - 0.02, p + 0.02), (y - 0.034, y + 0.034), (base, q), FORGED)

        gong = (-4.32, 0.0, _roof_height(0.0) - 0.12)
        t.turned(
            gong,
            (*gong[:2], -9),
            [
                (0.0, 0.0),
                (0.004, 0.04),
                (0.018, 0.08),
                (0.04, 0.098),
                (0.046, 0.1),
                (0.042, 0.092),
                (0.012, 0.03),
            ],
            BRASS,
            22,
            caps=False,
        )
        t.tube((*gong[:2], gong[2] - 0.05), (*gong[:2], gong[2] + 0.08), 0.011, FORGED, 8)
        t.bar(
            [
                (gong[0] - 0.13, 0.0, gong[2] + 0.06),
                (gong[0] - 0.13, 0.0, gong[2] - 0.06),
                (gong[0] - 0.105, 0.0, gong[2] - 0.045),
            ],
            0.012,
            0.012,
            FORGED,
        )
        cord = curved(
            [
                (front - 0.02, 0.76, 3.195),
                (-3.5, 0.77, 3.08),
                (-4.0, 0.78, 3.06),
                (-4.45, 0.78, 3.14),
            ],
            5,
        )
        t.pipe([tuple(p) for p in cord], 0.0075, CORD, 6, 0.0)
        t.pipe([(-3.9, 0.78, 3.06), (-3.91, 0.78, 2.9), (-3.9, 0.78, 2.78)], 0.0075, CORD, 6, 0.0)
        t.ball((-3.9, 0.78, 2.76), 0.024, OAKEN, 10)
        t.bar(
            [(front - 0.02, 0.0, 3.2), (-3.4, 0.0, 3.16), (-3.75, 0.0, 3.05)], 0.014, 0.022, STEEL
        )
        t.turned(
            (-3.74, 0.0, 3.054),
            (-3.9, 0.0, 3.0),
            [(0.0, 0.013), (0.02, 0.021), (0.1, 0.022), (0.14, 0.014), (0.145, 0.0)],
            OAKEN,
            12,
        )
        t.tube((-2.998, 0.0, 3.4), (-2.998, 0.0, 3.24), 0.0105, BLACK, 8)
        t.bar([(-2.998, 0.0, 3.24), (front - 0.03, 0.0, 3.2)], 0.014, 0.022, STEEL)


def under_cab(t: Train) -> None:
    """Below the cab: the side sheets with a big panel lined red and white, across behind each the sheet with a way through
    for the crew's hands and feet, the brass post and the step hung from it, and the draw beam with the bar to the tender."""
    ground = WINE.as_("paint")
    y = 0.67
    with t.both_sides():
        t.sheet("side", rect(-4.63, -3.46, 0.93, 1.512), (y - 0.012, y), ground)
        ring = panel((-4.5, -3.54), (0.945, 1.455), 0.0, 1)
        bands = [
            (0.0, 0.028, RED),
            (0.028, 0.037, ground),
            (0.037, 0.049, WHITE),
            (0.049, 0.064, ground),
        ]
        lined(t, "left", y, ring, bands, ground, lift=0.002, share=1.0)
        t.box((-4.64, -3.46), (y - 0.016, y + 0.016), (0.915, 0.94), GEAR, 0.005)
        for at in (-4.35, -3.75):
            t.bar([(at, y - 0.02, 0.98), (at, 0.56, 1.0)], 0.05, 0.016, GEAR)

        behind = [
            Vector((DRIVERS[2] - 0.745 * math.cos(a), DRIVER_R + 0.745 * math.sin(a)))
            for a in _turns(-8, 44, 8)
        ]
        sheet = [*[(p.x, p.y) for p in behind], (-3.47, 1.13), (-3.47, 0.5)]
        t.sheet("side", sheet, (0.632, 0.644), BLACK)
        with t.fine():
            middle = Vector(
                (sum(p[0] for p in sheet) / len(sheet), sum(p[1] for p in sheet) / len(sheet))
            )
            inside = [
                (middle.x + (u - middle.x) * 0.8, middle.y + (v - middle.y) * 0.9) for u, v in sheet
            ]
            t.lining("left", 0.644, inside, 0.008, RED.shaded(0.75))

        x0, x1 = -4.642, -4.63
        notch = [(1.135, 0.985), (0.887, 0.985), (0.887, 1.465), (1.135, 1.465)]
        cross = rounded(
            [(y - 0.01, 0.93), (1.135, 0.93), *notch, (1.135, 1.512), (y - 0.01, 1.512)],
            [0, 0, 0, 0.085, 0.085, 0, 0, 0],
            5,
        )
        t.sheet("front", cross, (x0, x1), ground)
        for name, at in (("front", x1), ("back", x0)):
            with t.faint(ground, 0.35):
                pill = [(u, v) for u, v in _pill((1.05, 1.46), (0.69, 0.85), 7)]
                upright = [(v, u) for u, v in pill]
                _strip(t, name, at, upright, 0.011, WHITE, 0.0032, closed=True)
                inner = [(0.77 + (a - 0.77) * 0.62, 1.255 + (b - 1.255) * 0.86) for a, b in upright]
                _strip(t, name, at, inner, 0.0085, RED, 0.0032, closed=True)
            with t.fine():
                edge = [(p.x, p.y) for p in (Vector(q) for q in cross[2:-2])]
                _strip(
                    t,
                    name,
                    at,
                    [
                        (
                            a - 0.012 if a < 1.1 else a,
                            b + (0.0 if a < 1.1 else (0.01 if b > 1.2 else -0.01)),
                        )
                        for a, b in edge
                    ],
                    0.007,
                    LINE,
                    0.0022,
                )
        t.box((x0 - 0.03, x1 + 0.03), (y, 1.17), (0.915, 0.937), GEAR, 0.005)

        post = (-4.636, 1.13)
        brass = [
            (0.98, 0.026),
            (0.99, 0.03),
            (1.004, 0.03),
            (1.012, 0.021),
            (1.45, 0.021),
            (1.458, 0.03),
            (1.475, 0.03),
            (1.482, 0.024),
            (1.512, 0.024),
        ]
        t.turned((*post, 0), (*post, 1), brass, BRASS, 14, caps=False)
        t.turned(
            (*post, 0),
            (*post, 1),
            [
                (0.46, 0.0155),
                (0.9, 0.0155),
                (0.905, 0.026),
                (0.93, 0.03),
                (0.965, 0.03),
                (0.98, 0.022),
            ],
            BLACK,
            12,
        )
        t.tube((-4.636, 0.94, 0.46), (-4.636, 0.94, 0.93), 0.0125, BLACK, 10)
        step = Paint((92, 90, 92), "iron")
        t.box((-4.76, -4.5), (0.93, 1.175), (0.438, 0.456), step, 0.005)
        with t.fine():
            t.box((-4.76, -4.5), (0.924, 0.932), (0.438, 0.5), step)
            for u in (-4.757, -4.503):
                t.box((u - 0.004, u + 0.004), (0.93, 1.175), (0.438, 0.474), step)
            for a, b in product((-4.72, -4.676, -4.59, -4.545), (0.975, 1.02, 1.065, 1.11)):
                t.turned(
                    (a, b, 0.456), (a, b, 9), [(0.0, 0.011), (0.004, 0.0)], STEEL, 4, caps=False
                )
            for v in (0.94, 1.13):
                nut(t, (-4.636, v, 0.436), (0, 0, -1), FORGED, 0.015)

    t.box((-4.66, -4.5), (-0.66, 0.66), (0.86, 1.13), GEAR, 0.01)
    t.box((-4.79, -4.66), (-0.2, 0.2), (0.88, 1.08), FORGED, 0.012)
    t.box((-4.81, -4.79), (-0.1, 0.1), (0.945, 0.985), STEEL.shaded(0.7), 0.004)
    with t.fine():
        t.turned(
            (-4.735, 0, 1.08),
            (-4.735, 0, 9),
            [(0.0, 0.034), (0.02, 0.034), (0.026, 0.022), (0.05, 0.02), (0.054, 0.0)],
            FORGED,
            14,
        )
        for s, v in product((-1, 1), (0.93, 1.05)):
            nut(t, (-4.66, s * 0.33, v), (-1, 0, 0), FORGED, 0.019)
            nut(t, (-4.66, s * 0.54, v), (-1, 0, 0), FORGED, 0.019)
    back = -4.79
    with t.both_sides():
        t.box((back, -4.70), (0.05, WELL - 0.02), (FLOOR - 0.06, FLOOR - 0.036), GEAR, 0.004)
        for q in (0.4, 0.55):
            t.box((back + 0.02, -4.5), (q - 0.025, q + 0.025), (1.12, FLOOR - 0.036), GEAR)


# The tender

TANK, HALF, BEND = (-2.085, 2.643), 1.21, 0.3
"""How far the tender's tank reaches along and to each side, its own middle being 0, and how round its corners are."""
SOLE, BELT, BROW = 1.135, 2.08, 2.344
"""The foot and the top of the tank, and the top of the band that runs on over its sides and round its back."""
LEGS = (-1.0, 0.62)
"""Where the hollow for the wood ends, and how far from the middle each leg of the tank begins."""
MIDDLE = (0.267, 1.602)
"""The middle of what is painted on each side."""
TRUCKS, AXLES, TENDER_R = (1.565, -1.018), 0.601, 0.336
SILL = (0.82, 1.06, 1.05)
"""The foot and the top of the tender's frame, and how far out its face is."""
GILT = Paint((226, 174, 74))
"""The gold leaf of the tender's scrolls and letters."""
SHEETS = Paint((92, 90, 88), "matte")
LID = Paint((84, 42, 32), "gloss")
SPLIT_SHADE = Paint((46, 33, 26), "matte")

MIDDLE_SCROLL = [
    [
        (200, 67, 0),
        (179, 64, 7),
        (135, 64, 7),
        (98, 60, 7),
        (64, 45, 7),
        (43, 22, 7),
        (38, -4, 7),
        (48, -31, 7),
        (75, -52, 7),
        (112, -61, 7),
        (150, -61, 7),
        (182, -51, 7),
        (205, -31, 7),
        (215, -4, 7),
        (213, 22, 7),
        (200, 43, 7),
        (176, 58, 6),
        (157, 63, 5),
    ],
    [
        (168, 0, 3),
        (173, 17, 7),
        (187, 38, 7),
        (209, 54, 7),
        (234, 62, 7),
        (262, 61, 7),
        (286, 52, 7),
        (302, 35, 7),
        (310, 14, 7),
        (312, -6, 7),
        (313, -25, 9),
        (319, -39, 10),
        (329, -47, 0),
    ],
    [(311, -22, 4), (307, -35, 7), (300, -40, 0)],
    [
        (303, -16, 0),
        (297, -27, 6),
        (283, -36, 8),
        (259, -38, 8),
        (238, -29, 13),
        (230, -12, 17),
        (232, 7, 20),
        (244, 20, 22),
        (261, 21, 23),
        (276, 11, 21),
        (278, -4, 17),
        (266, -12, 13),
        (258, -6, 7),
        (257, 1, 2),
    ],
    [(272, -40, 33), (270, -45, 40), (270, -51, 54), (271, -61, 69)],
    [(124, 24, 4), (147, 12, 5), (168, 0, 6)],
    [
        (167, -29, 7),
        (138, -30, 7),
        (107, -29, 7),
        (84, -18, 8),
        (74, 2, 9),
        (81, 20, 9),
        (99, 29, 8),
        (113, 28, 6),
        (123, 19, 8),
        (128, 5, 17),
        (118, -6, 20),
        (104, -5, 14),
        (96, 5, 6),
        (96, 14, 0),
    ],
    [(173, 2, 4), (185, 5, 15), (196, 6, 22), (208, 2, 11), (224, 1, 5)],
    [(183, -32, 0), (192, -26, 14), (196, -17, 18), (205, -10, 6), (213, -6, 0)],
    [(46, 0, 0), (49, 0, 5), (55, 0, 5), (58, 0, 15), (63, 0, 5), (72, 0, 5)],
    [(136, 62, 11), (146, 56, 14), (151, 49, 9), (147, 40, 0)],
    [
        (0, 59, 11),
        (10, 53, 13),
        (12, 42, 13),
        (10, 29, 13),
        (14, 20, 14),
        (22, 11, 12),
        (23, 0, 11),
        (22, -11, 12),
        (15, -20, 14),
        (10, -29, 13),
        (12, -42, 13),
        (10, -53, 13),
        (0, -58, 11),
    ],
    [(19, 24, 5), (25, 29, 4), (28, 33, 0)],
    [(19, -24, 5), (25, -29, 4), (29, -33, 0)],
    [(308, 59, 6), (297, 59, 9), (293, 65, 11), (297, 70, 0)],
]
"""Half the scroll that breaks the lines in the middle of each side, brush stroke by brush stroke: (along, up, width) in
millimetres from its middle."""
MIDDLE_BARS = [
    [(224, 1, 6), (364, 2, 4), (352, 60, 4)],
    [(169, 2, 7), (165, -30, 7)],
    [(354, 59, 5), (305, 59, 6)],
    [(321, 59, 6), (333, 35, 5)],
    [(329, 53, 4), (353, 53, 4)],
]
END_SCROLL = [
    [
        (21, 162, 0),
        (21, 169, 14),
        (19, 178, 8),
        (12, 189, 6),
        (-8, 214, 6),
        (-34, 243, 6),
        (-66, 267, 6),
        (-95, 276, 0),
    ],
    [(65, 274, 3), (65, 267, 5), (77, 265, 5), (86, 256, 5), (91, 242, 6), (99, 239, 5)],
    [
        (52, 227, 0),
        (42, 221, 12),
        (36, 209, 19),
        (45, 197, 15),
        (62, 191, 10),
        (83, 189, 9),
        (106, 187, 9),
        (124, 177, 10),
        (137, 160, 11),
        (144, 138, 10),
        (142, 114, 9),
        (134, 90, 8),
    ],
    [(143, 98, 7), (134, 89, 21), (125, 79, 7)],
    [
        (87, 184, 4),
        (71, 177, 13),
        (60, 163, 19),
        (60, 143, 21),
        (71, 126, 24),
        (86, 120, 21),
        (98, 128, 18),
        (103, 141, 8),
        (101, 149, 0),
    ],
    [
        (53, 144, 2),
        (58, 124, 8),
        (70, 101, 10),
        (80, 82, 13),
        (83, 67, 17),
        (75, 60, 20),
        (66, 58, 4),
    ],
    [
        (157, 36, 5),
        (150, 52, 9),
        (146, 72, 9),
        (153, 91, 9),
        (167, 104, 8),
        (186, 110, 8),
        (206, 107, 8),
        (226, 98, 9),
        (240, 81, 9),
        (250, 58, 10),
        (250, 34, 10),
        (242, 15, 11),
        (228, 5, 12),
        (214, 9, 9),
        (208, 20, 5),
        (206, 28, 0),
    ],
    [(222, 103, 6), (228, 97, 14), (234, 91, 6)],
    [
        (142, 24, 7),
        (159, 23, 11),
        (176, 29, 10),
        (191, 40, 10),
        (206, 44, 14),
        (221, 38, 19),
        (226, 29, 11),
        (224, 23, 0),
    ],
    [(180, 41, 0), (178, 52, 12), (184, 58, 20), (193, 54, 14), (198, 45, 6)],
    [(162, -2, 0), (179, 9, 7), (197, 11, 7), (205, 23, 5)],
    [(203, 23, 4), (208, 7, 6), (221, -2, 9), (234, -2, 9)],
    [(232, -2, 9), (247, 4, 8), (255, 16, 7), (259, 28, 5)],
    [(259, 29, 2), (265, 14, 6), (280, 7, 6), (304, -2, 0)],
]
"""A quarter of the scrolls round the ends of the panel, along counted from 1.9 metres off the middle of the side."""
END_BARS = [
    [(-95, 276, 0), (-72, 274, 6), (69, 273, 5)],
    [(98, 242, 8), (98, 181, 8), (98, 174, 14), (98, 166, 3)],
    [(134, 86, 8), (85, 30, 9), (143, -30, 10)],
    [(52, 42, 13), (55, 30, 13), (125, -50, 11), (144, -33, 10)],
]
AMPERSAND = [
    (-839, 106),
    (-774, 106),
    (-743, 72),
    (-743, 28),
    (-772, 9),
    (-730, -20),
    (-705, 4),
    (-676, 4),
    (-676, -89),
]
AMPERSAND += [
    (-725, -89),
    (-750, -73),
    (-763, -89),
    (-859, -89),
    (-887, -58),
    (-887, 11),
    (-853, 21),
    (-869, 34),
    (-869, 75),
]
AMPERSAND_HOLES = [
    [
        (-783, 54),
        (-790, 39),
        (-805, 34),
        (-821, 39),
        (-827, 54),
        (-821, 68),
        (-805, 74),
        (-790, 68),
    ],
    [
        (-797, -33),
        (-805, -49),
        (-822, -55),
        (-839, -49),
        (-846, -33),
        (-839, -17),
        (-822, -11),
        (-805, -17),
    ],
]
LETTER_V = [
    (-1571, 106),
    (-1451, 106),
    (-1451, 67),
    (-1472, 60),
    (-1425, -35),
    (-1392, 58),
    (-1419, 69),
    (-1419, 106),
]
LETTER_V += [
    (-1300, 106),
    (-1300, 70),
    (-1330, 64),
    (-1409, -90),
    (-1455, -90),
    (-1530, 54),
    (-1550, 69),
    (-1571, 69),
]
LETTER_T = [
    (-262, 109),
    (-47, 109),
    (-47, 26),
    (-86, 26),
    (-91, 56),
    (-111, 72),
    (-130, 61),
    (-136, 34),
    (-133, -33),
]
LETTER_T += [
    (-114, -49),
    (-90, -51),
    (-90, -86),
    (-222, -86),
    (-222, -51),
    (-192, -46),
    (-181, -22),
    (-181, 45),
]
LETTER_T += [(-194, 70), (-211, 70), (-221, 54), (-224, 26), (-262, 26)]
LETTER_R = [
    (439, 115),
    (617, 115),
    (657, 72),
    (657, 25),
    (641, 11),
    (668, -36),
    (676, -42),
    (700, -42),
    (700, -81),
]
LETTER_R += [
    (649, -81),
    (611, -44),
    (609, -16),
    (595, 0),
    (545, -3),
    (526, -22),
    (528, -39),
    (573, -42),
    (573, -81),
]
LETTER_R += [(439, -81), (439, -42), (469, -39), (480, -22), (480, 56), (469, 76), (439, 76)]
LETTER_R_HOLE = [
    (538, 75),
    (594, 75),
    (608, 62),
    (608, 42),
    (594, 30),
    (538, 30),
    (525, 42),
    (525, 62),
]
NAME = [
    (LETTER_V, []),
    (rect(-1161, -1122, -93, -53), []),
    (AMPERSAND, AMPERSAND_HOLES),
    (LETTER_T, []),
    (rect(164, 203, -93, -53), []),
    (LETTER_R, [LETTER_R_HOLE]),
    (rect(939, 978, -93, -53), []),
    ([(x + 767, z) for x, z in LETTER_R], [[(x + 767, z) for x, z in LETTER_R_HOLE]]),
    (rect(1696, 1735, -93, -53), []),
]
"""V. & T. R. R. as it stands on her sides, each letter's outline and the holes in it, in millimetres from the middle."""
NUMBER = [
    [
        (-266, 291),
        (-152, 291),
        (-152, 25),
        (-98, 19),
        (-98, -32),
        (-266, -32),
        (-266, 19),
        (-207, 25),
        (-207, 230),
        (-229, 241),
        (-266, 243),
    ],
    [
        (9, 291),
        (173, 291),
        (207, 255),
        (207, 161),
        (179, 132),
        (207, 98),
        (207, 0),
        (173, -32),
        (9, -32),
        (-25, 0),
        (-25, 69),
        (30, 69),
        (30, 41),
        (52, 19),
        (127, 19),
    ],
]
NUMBER[1] += [
    (152, 44),
    (152, 84),
    (127, 105),
    (84, 105),
    (84, 157),
    (127, 157),
    (152, 180),
    (152, 209),
    (127, 234),
    (52, 234),
    (30, 212),
    (30, 191),
    (-25, 191),
    (-25, 255),
]


def _round_ends(p: Vector) -> Point:
    """Where a spot of a side of the tank drawn flat lies once the side goes round its corners and on along the ends."""
    s, r = (1 if p.y > 0 else -1), BEND + abs(p.y) - HALF
    for middle, way in ((TANK[1] - BEND, 1), (TANK[0] + BEND, -1)):
        past = (p.x - middle) * way
        if past > 0:
            a = min(past / BEND, math.pi / 2)
            y = HALF - BEND - (past - BEND * a) + r * math.cos(a)
            return middle + way * r * math.sin(a), s * y, p.z
    return p


def _to_back() -> list[float]:
    """Where a side drawn flat is cut to go round the tank's back corner, and where the middle of its back then lies."""
    start, turn = TANK[0] + BEND, BEND * math.pi / 2
    return [*(start - turn * k / 9 for k in range(10)), start - turn - (HALF - BEND)]


def _tank_plan(out: float = 0.0, whole: bool = True) -> Outline:
    """The line of the tank's outside seen from above, so far out of it, from its left leg's front round the back to the
    right one's, or only from where its back corners begin."""
    (back, front), r = TANK, BEND + out
    left = (
        [(front + out, LEGS[1]), *arc(front - BEND, HALF - BEND, r, 0.0, 90.0, 9)] if whole else []
    )
    left += arc(back + BEND, HALF - BEND, r, 90.0, 180.0, 9)
    return left + [(x, -y) for x, y in reversed(left)]


def _ledge_plan(out: float = 0.0) -> Outline:
    """The line of the floor's brass edge, from its front corner on the left round the back to the one on the right."""
    left = arc(2.5, 1.02, 0.26 + out, 0.0, 90.0, 8) + arc(-2.247, 1.0, 0.28 + out, 90.0, 180.0, 8)
    return left + [(x, -y) for x, y in reversed(left)]


def _rows(
    t: Train, plan: Outline, z: float, step: float, paint: Paint, r: float, out: float = 0.0
) -> None:
    """Rivets along a line seen from above, their heads turned out of it."""
    line = strung([(x, y, z) for x, y in plan], step)
    for p, q in pairwise(line):
        way = Vector((q.y - p.y, p.x - q.x, 0))
        if way.length > 1e-6:
            way.normalize()
            heads(t, [p + way * out], way, paint, r)


def _nose(x: float, low: float, high: float, r: float) -> Outline:
    """The front end of what runs along the band over the tank, up from its foot and back over a bow to its top."""
    return [(x, low), *arc(x - r, high - r, r, 0.0, 90.0, 8)]


def tank(t: Train) -> None:
    """The riveted water tank, rounded at every corner, a leg on each side of the hollow for the wood, the band that runs
    on over its sides and round its back with a bead along its edge, and its bare top with the round hatch."""
    (back, front), skin = TANK, WINE
    dull = SHADE.as_("matte")
    t.coping(_tank_plan(), lambda x, y: [(0.0, SOLE), (0.0, BELT)], skin, dull, 0.012)
    with t.both_sides():
        t.sheet("side", rect(LEGS[0], front, SOLE, BELT), (LEGS[1], LEGS[1] + 0.012), dull)
    t.sheet("front", rect(-LEGS[1], LEGS[1], SOLE, BELT), (LEGS[0], LEGS[0] + 0.012), dull)

    out, bow, start = 0.01, 0.155, back + BEND
    edge = [*_nose(2.355, BELT, BROW, bow), (start, BROW)]
    with t.both_sides():
        t.sheet("side", [(start, BELT), *edge], (HALF - 0.002, HALF + out), skin)
        t.sheet("side", [(start, BELT), *edge], (HALF - 0.008, HALF - 0.002), dull)
    t.coping(
        _tank_plan(out, False), lambda x, y: [(0.0, BELT), (0.0, BROW)], skin, dull, out + 0.008
    )
    marks = _to_back()
    with t.fine():
        line = [*[(x, z) for x, z in edge[:-1]], *[(x, BROW) for x in marks]]
        with t.both_sides(), t.bent(_round_ends):
            bead = [
                (-0.0145, -0.012),
                (-0.0125, 0.006),
                (-0.004, 0.0135),
                (0.006, 0.0135),
                (0.0135, 0.004),
                (0.0135, -0.012),
            ]
            t.moulding("left", HALF + out, line, bead, skin.shaded(1.15), closed=False)
            step = [
                (x - 0.027, z) if z < BROW - bow else (x, z)
                for x, z in _nose(2.355, BELT, BROW, bow)[:1]
            ]
            step += [
                *arc(2.355 - bow, BROW - bow, bow - 0.027, 0.0, 90.0, 8),
                *[(x, BROW - 0.027) for x in marks],
            ]
            t.moulding(
                "left",
                HALF + out,
                step,
                half_round(0.012, 0.0045, 2),
                skin.shaded(1.1),
                closed=False,
            )
        lip = [(front + 0.0, LEGS[1]), *arc(front - BEND, HALF - BEND, BEND, 0.0, 88.0, 9)]
        for plan in (lip, [(x, -y) for x, y in reversed(lip)]):
            t.coping(
                plan,
                lambda x, y: [
                    (0.0, BELT - 0.026),
                    (0.009, BELT - 0.02),
                    (0.012, BELT - 0.01),
                    (0.007, BELT),
                    (-0.004, BELT + 0.004),
                ],
                skin.shaded(1.15),
                thick=0.006,
            )
        dots = skin.shaded(1.7)
        _rows(t, _tank_plan(), BELT - 0.036, 0.05, dots, 0.008)
        with t.both_sides():
            a = math.asin((0.985 - HALF + BEND) / BEND)
            for x, y, way in (
                (back, 0.916, (-1, 0, 0)),
                (front, 0.9, (1, 0, 0)),
                (front - BEND + BEND * math.cos(a), 0.985, (math.cos(a), math.sin(a), 0)),
            ):
                foot, step = (1.16, 0.036) if x < 0 else (1.17, 0.05)
                heads(
                    t,
                    [(x, y, z.z) for z in spaced((0, 0, foot), (0, 0, BELT - 0.06), step)],
                    way,
                    dots,
                    0.0085,
                )
        heads(
            t,
            [(back, y.y, 1.632) for y in spaced((0, -0.84, 0), (0, 0.84, 0), 0.092)],
            (-1, 0, 0),
            dots,
            0.0085,
        )

    z = BELT - 0.006

    def wide(x: float) -> float:
        return HALF - BEND + math.sqrt(max(0.0, BEND**2 - max(0.0, start - x) ** 2)) - 0.008

    stops = [back + 0.01, back + 0.03, back + 0.08, back + 0.16, start, -1.4, LEGS[0]]
    with t.tinted(patches(0.4, 0.2, 7.0)):
        for a, b in pairwise(stops):
            for c, d in pairwise([k / 4 for k in range(-4, 5)]):
                quad = [(a, c * wide(a)), (b, c * wide(b)), (b, d * wide(b)), (a, d * wide(a))]
                t.face([(p, q, z) for p, q in quad], SHEETS, (0, 0, 1))
        with t.both_sides():
            cuts = [LEGS[0] + (front - BEND - LEGS[0]) * k / 7 for k in range(8)]
            for a, b in pairwise(cuts):
                t.face(
                    [(a, LEGS[1], z), (b, LEGS[1], z), (b, HALF - 0.008, z), (a, HALF - 0.008, z)],
                    SHEETS,
                    (0, 0, 1),
                )
            corner = arc(front - BEND, HALF - BEND, BEND - 0.006, 0.0, 90.0, 9)
            t.face(
                [(p, q, z) for p, q in [(cuts[-1], LEGS[1]), (front - 0.006, LEGS[1]), *corner]],
                SHEETS,
                (0, 0, 1),
            )
    with t.fine():
        bare = SHEETS.shaded(1.25)
        for x in (-1.09, -1.98):
            heads(
                t,
                [(x, y.y, z) for y in spaced((0, -1.1, 0), (0, 1.1, 0), 0.085)],
                (0, 0, 1),
                bare,
                0.0095,
            )
        with t.both_sides():
            heads(
                t,
                [
                    (x.x, HALF - 0.05, z)
                    for x in spaced((-1.74, 0), (2.3, 0), 0.085)
                    if x.x < LEGS[0] or x.x > 2.0
                ],
                (0, 0, 1),
                bare,
                0.0095,
            )
            heads(
                t,
                [(x.x, LEGS[1] + 0.035, z) for x in spaced((2.05, 0), (2.6, 0), 0.085)],
                (0, 0, 1),
                bare,
                0.0095,
            )
            t.box(
                (-1.0, front), (LEGS[1] - 0.004, LEGS[1] + 0.03), (z - 0.03, z + 0.003), dull, 0.002
            )

    x, iron = -1.457, Paint((56, 54, 55), "iron")
    t.turned((x, 0, 0), (x, 0, 1), [(z, 0.25), (z + 0.1, 0.25)], iron.shaded(0.9), 36, caps=False)
    t.turned(
        (x, 0, 0),
        (x, 0, 1),
        [
            (z + 0.094, 0.25),
            (z + 0.094, 0.268),
            (z + 0.118, 0.268),
            (z + 0.127, 0.256),
            (z + 0.136, 0.0),
        ],
        iron,
        36,
        caps=False,
    )
    with t.fine():
        t.turned(
            (x, 0, 0),
            (x, 0, 1),
            [(z, 0.292), (z + 0.01, 0.292), (z + 0.01, 0.25)],
            iron.shaded(0.8),
            36,
            caps=False,
        )
        t.bolts(around((x, 0, z + 0.01), (0, 0, 1), 0.272, 16), (0, 0, 1), iron.shaded(1.3), 0.0105)
        grip = [
            (x - 0.08, 0, z + 0.13),
            (x - 0.075, 0, z + 0.185),
            (x + 0.075, 0, z + 0.185),
            (x + 0.08, 0, z + 0.13),
        ]
        t.pipe(grip, 0.0115, FORGED, 8, 0.03)
        for v in (-0.055, 0.055):
            t.box(
                (x - 0.31, x - 0.12), (v - 0.016, v + 0.016), (z + 0.127, z + 0.139), FORGED, 0.003
            )
        t.tube((x - 0.29, -0.085, z + 0.118), (x - 0.29, 0.085, z + 0.118), 0.014, FORGED, 10)
        t.box((x + 0.2, x + 0.31), (-0.022, 0.022), (z + 0.119, z + 0.131), FORGED, 0.003)
        t.bar([(x + 0.303, 0, z + 0.13), (x + 0.303, 0, z + 0.03)], 0.012, 0.044, FORGED, (0, 1, 0))
        t.links(
            [(x + 0.3, 0.02, z + 0.06), (x + 0.33, 0.08, z + 0.02), (x + 0.36, 0.2, z + 0.008)],
            FORGED,
            0.045,
            0.005,
        )


def _within(u: float, v: float, outline: Outline) -> bool:
    """Whether a spot lies inside an outline."""
    found = False
    for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1], strict=True):
        if (b > v) != (d > v) and u < a + (v - b) * (c - a) / (d - b):
            found = not found
    return found


def _block_letters(
    t: Train,
    lay: Callable[[float, float, float], Point],
    way: Point,
    shapes: Sequence[tuple[Outline, Sequence[Outline]]],
    throw: float,
) -> None:
    """Letters in gold leaf that look carved out of a red block: to the right and below each a shade, bright on what faces
    right and dark on what faces down, a thin black line parting it from the gold. `lay` puts a spot, millimetres across as
    it is read and up, so far out of the face, and `way` is the way out."""
    with t.faint(WINE, 0.12, 0.001):
        for outline, holes in shapes:
            loops = [outline if _area(outline) > 0 else outline[::-1]]
            loops += [hole if _area(hole) < 0 else hole[::-1] for hole in holes]
            for loop in loops:
                for (a, b), (c, d) in zip(loop, loop[1:] + loop[:1], strict=True):
                    right, up = d - b, a - c
                    if right - up <= 0.02 * math.hypot(right, up):
                        continue
                    bright = right > abs(up) * 0.9
                    lift = 0.0023 if bright else 0.0017
                    quad = [(a, b), (c, d), (c + throw, d - throw), (a + throw, b - throw)]
                    t.face([lay(*p, lift) for p in quad], RED if bright else RED.shaded(0.62), way)
            flat = [p for loop in loops for p in loop]
            for tri in tessellate_polygon([[Vector((*p, 0.0)) for p in loop] for loop in loops]):
                t.face([lay(*flat[i], 0.0045) for i in tri], GILT, way)
    with t.fine():
        for outline, holes in shapes:
            for loop in (outline, *holes):
                for (a, b), (c, d) in zip(loop, loop[1:] + loop[:1], strict=True):
                    across = Vector((b - d, c - a)).normalized() * 3.6
                    along = Vector((c - a, d - b)).normalized() * 3.0
                    quad = [Vector((a, b)) - along, Vector((c, d)) + along]
                    corners = [
                        quad[0] - across,
                        quad[1] - across,
                        quad[1] + across,
                        quad[0] + across,
                    ]
                    t.face([lay(*p, 0.0035) for p in corners], DEEP, way)


def _area(loop: Outline) -> float:
    return sum(a * d - b * c for (a, b), (c, d) in zip(loop, loop[1:] + loop[:1], strict=True))


def livery(t: Train) -> None:
    """What the signwriter laid on each side of the tank: V. & T. R. R. in gold on a red block inside a long panel with round
    ends in red, white and gold, scrolls that break its lines in the middle and grow out of its ends in a knot, and round
    it all a thin red line whose corners are cut in, running on round the tank's own. Red and white line the band above."""
    u0, v0 = MIDDLE
    for name, s in (("left", 1), ("right", -1)):
        at = s * HALF

        def ring(d: float) -> Outline:
            return _pill((u0 - 1.9515 + d, u0 + 1.9515 - d), (v0 - 0.2965 + d, v0 + 0.2965 - d), 14)

        lined(
            t,
            name,
            at,
            ring,
            [(0.0, 0.0505, WINE), (0.0505, 0.0855, RED), (0.0855, 0.0955, WHITE)],
            WINE,
            share=1.25,
        )
        upper = [(2.058, 0.39), *arc(2.188, 0.39, 0.13, 180.0, 266.0, 6)[1:], (2.179, 0.193)]
        upper += arc(2.156, 0.0, 0.193, 83.2, 0.0, 8)[1:]
        loop = [(0.347, 0.39), *upper, *[(u, -v) for u, v in reversed(upper[:-1])], (0.347, -0.39)]
        with t.bent(_round_ends):
            for way in (-1, 1):
                path = [(u0 + way * u, v0 + v) for u, v in loop]
                with t.fine():
                    t.lining(name, at, path, 0.013, RED, closed=False, lift=0.003)
                with only_afar(t, WINE, 0.2):
                    t.lining(name, at, path, 0.066, RED, closed=False, lift=0.0006)
                for up in (-1, 1):
                    with t.fine():
                        gold = [(0.347, 0.2905), *arc(1.9455 - 0.2905, 0.0, 0.2905, 90.0, 8.5, 9)]
                        t.lining(
                            name,
                            at,
                            [(u0 + way * u, v0 + up * v) for u, v in gold],
                            0.012,
                            GILT,
                            closed=False,
                            lift=0.0032,
                        )

                        def put(p: Point, start: float, way: int = way, up: int = up) -> Point:
                            return (
                                u0 + way * (start + p[0] / 1000),
                                v0 + up * (p[1] + 2) / 1000,
                                p[2] / 1000,
                            )

                        for stroke in END_SCROLL:
                            _scroll(t, name, at, [put(p, 1.8895) for p in stroke], GILT, 2)
                        for bar in END_BARS:
                            spots = [put(p, 1.8895) for p in bar]
                            _strip(
                                t,
                                name,
                                at,
                                [p[:2] for p in spots],
                                [p[2] for p in spots],
                                GILT,
                                0.0034,
                            )
                        for stroke in MIDDLE_SCROLL:
                            _scroll(
                                t,
                                name,
                                at,
                                [
                                    (
                                        u0 + way * p[0] / 1000,
                                        v0 + up * (0.335 - p[1] / 1000),
                                        p[2] / 1000,
                                    )
                                    for p in stroke
                                ],
                                GILT,
                                2,
                            )
                        for bar in MIDDLE_BARS:
                            spots = [
                                (u0 + way * p[0] / 1000, v0 + up * (0.335 - p[1] / 1000))
                                for p in bar
                            ]
                            _strip(t, name, at, spots, [p[2] / 1000 for p in bar], GILT, 0.0034)
                with only_afar(t, WINE, 0.27):
                    bow = [(u0 + way * u, v0 + v) for u, v in arc(1.63, 0.0, 0.385, 44.0, -44.0, 9)]
                    _strip(t, name, at, bow, 0.12, GILT, 0.0004)
                    lily = [(2.07, 0.21), (2.12, 0.19), (2.17, 0.07), (2.2, 0.0)]
                    _strip(
                        t,
                        name,
                        at,
                        [(u0 + way * u, v0) for u, _ in lily],
                        [w for _, w in lily],
                        GILT,
                        0.0004,
                    )
        with only_afar(t, WINE, 0.34):
            for up in (-1, 1):
                _strip(
                    t,
                    name,
                    at,
                    [(u0 - 0.33, v0 + up * 0.335), (u0 + 0.33, v0 + up * 0.335)],
                    0.118,
                    GILT,
                    0.0014,
                )

        def lay(across: float, up: float, lift: float, s: int = s) -> Point:
            return u0 - s * across / 1000, s * (HALF + lift), v0 + up / 1000

        _block_letters(t, lay, (0, s, 0), NAME, 30.0)
        with t.fine():
            for x in spaced((u0 - 1.86, 0), (u0 + 1.86, 0), 0.0925):
                spot = (s * (u0 - x.x) * 1000, -31.0)
                on = any(
                    _within(*spot, one) and not any(_within(*spot, hole) for hole in holes)
                    for one, holes in NAME
                )
                heads(
                    t,
                    [(x.x, s * (HALF + (0.0045 if on else 0.0)), v0 - 0.031)],
                    (0, s, 0),
                    GILT if on else WINE.shaded(1.7),
                    0.0085,
                )

    marks, out = _to_back(), HALF + 0.01
    with t.both_sides(), t.bent(_round_ends):

        def round_(x: float, low: float, high: float, r: float) -> Outline:
            foot = [(m, low) for m in reversed(marks)]
            return [*foot, *_nose(x, low, high, r), *[(m, high) for m in marks]]

        with t.fine():
            t.lining(
                "left",
                out,
                round_(2.325, 2.107, 2.291, 0.128),
                0.0145,
                RED,
                closed=False,
                lift=0.003,
            )
            t.lining(
                "left",
                out,
                round_(2.307, 2.1235, 2.2735, 0.111),
                0.0055,
                WHITE,
                closed=False,
                lift=0.003,
            )
        with only_afar(t, WINE, 0.27):
            t.lining(
                "left",
                out,
                round_(2.318, 2.1165, 2.2815, 0.12),
                0.062,
                RED,
                closed=False,
                lift=0.0006,
            )


def tender_ends(t: Train) -> None:
    """What stands on the tank's ends: her number, the hooks for the fire irons, the tool box with its sloping lid and the
    black strap behind, a brass grab rail off each corner, and in front the brass cocks the water leaves by."""
    back = TANK[0]

    def lay(across: float, up: float, lift: float) -> Point:
        return back - lift, -across / 1000, MIDDLE[1] + up / 1000

    _block_letters(t, lay, (-1, 0, 0), [(shape, []) for shape in NUMBER], 40.0)
    black = Paint((44, 42, 45), "iron")
    for y in (0.8, 0.0, -0.8):
        x = back - 0.016
        bend = [
            (x - 0.06 + 0.06 * math.cos(a), y, 2.03 - 0.06 * math.sin(a)) for a in _turns(0, 180, 8)
        ]
        with t.fine():
            t.bar([(x, y, 2.3), *bend, (x - 0.12, y, 2.17)], 0.01, 0.03, black, (0, 1, 0))
            t.ball((x - 0.12, y, 2.178), 0.017, STEEL, 10)
            t.bolts([(x - 0.004, y, z) for z in (2.26, 2.19)], (-1, 0, 0), black, 0.011)

    x0 = -2.467
    case = [(x0, 1.148), (x0, 1.35), (back, 1.47), (back, 1.148)]
    t.sheet("side", case, (-0.84, 0.84), WINE)
    slope = Vector((back - x0, 0.12)).normalized()
    lid = [
        (x0 - 0.02, 1.344),
        (x0 - 0.02, 1.366),
        (back, 1.366 + (back - x0 + 0.02) * slope.y / slope.x),
        (back, 1.47),
    ]
    t.sheet("side", lid, (-0.872, 0.872), LID, bevel=0.004)
    with t.fine():
        for y in (-0.44, 0.44):
            strap = [(back, 1.4925), (back - 0.02, 1.487), (back - 0.27, 1.4095)]
            t.bar([(x, y, z + 0.001) for x, z in strap], 0.026, 0.005, STEEL, (0, 0, 1))
            t.tube(
                (back - 0.012, y - 0.04, 1.494), (back - 0.012, y + 0.04, 1.494), 0.008, STEEL, 8
            )
            for u in (0.08, 0.16, 0.24):
                t.bolts([(back - u, y, 1.492 - u * 0.31)], (-0.3, 0, 1), STEEL, 0.008)
        for s in (-1, 1):
            t.box(
                (back - 0.13, back - 0.07),
                tuple(sorted((s * 0.84, s * 0.852))),
                (1.36, 1.4),
                BRASS,
                0.004,
            )
            t.tube((back - 0.1, s * 0.85, 1.38), (back - 0.1, s * 0.872, 1.38), 0.013, BRASS, 10)
        for y in (-0.55, -0.18, 0.18, 0.55):
            t.tube((x0 - 0.002, y, 1.15), (x0 - 0.002, y, 1.34), 0.004, WINE.shaded(0.6), 6)

        a = math.radians(70.0)
        way = Vector((-math.sin(a), math.cos(a), 0))
        foot = Vector((back + BEND, HALF - BEND, 0)) + way * (BEND + 0.012)
        t.bar([foot + Vector((0, 0, z)) for z in (1.19, 1.56)], 0.03, 0.012, black, way)
        t.pipe(
            around(foot + Vector((0, 0, 1.585)), way, 0.024, 14), 0.008, black, 8, 0.0, closed=True
        )
        t.bolts(
            [foot + way * 0.006 + Vector((0, 0, z)) for z in (1.23, 1.35, 1.47)],
            way,
            black.shaded(1.5),
            0.013,
        )

    turn = math.radians(30.0)
    for s, (x, forward) in product((-1, 1), ((TANK[1] - BEND, 1), (back + BEND, -1))):
        way = Vector((forward * math.sin(turn), s * math.cos(turn), 0))
        wall = Vector((x, s * (HALF - BEND), 0)) + way * BEND
        rail = wall + way * 0.089
        up = Vector((0, 0, 1))
        low, high = 1.36, 1.87
        with t.fine():
            for z in (low, high):
                stud = [
                    (0.0, 0.034),
                    (0.006, 0.034),
                    (0.012, 0.022),
                    (0.028, 0.013),
                    (0.042, 0.015),
                    (0.056, 0.024),
                    (0.066, 0.02),
                ]
                t.turned(wall + up * z, wall + up * z + way, stud, BRASS, 14, caps=False)
                t.ball(rail + up * z, 0.029, BRASS, 16)
            shaft = [
                (low, 0.0135),
                (low + 0.04, 0.0165),
                ((low + high) / 2, 0.0185),
                (high - 0.04, 0.0165),
                (high, 0.0135),
            ]
            t.turned(rail, rail + up, shaft, BRASS, 14, caps=False)
        with only_afar(t, WINE, 0.62):
            across = way.cross(up)
            for a, b in ((-1, 0), (0, 1)):
                spots = [wall + way * 0.001 + across * 0.036 * k for k in (a, b)]
                spots = [
                    p - way * 0.036**2 / (2 * BEND) * (1 if k else 0)
                    for p, k in zip(spots, (a, b), strict=True)
                ]
                t.face(
                    [
                        (*spots[0].xy, low),
                        (*spots[1].xy, low),
                        (*spots[1].xy, high),
                        (*spots[0].xy, high),
                    ],
                    GILT,
                    way,
                )

    with t.both_sides():
        t.turned(
            (2.43, 1.19, 1.216),
            (2.43, 9, 1.216),
            [(0.0, 0.05), (0.012, 0.05), (0.014, 0.04), (0.03, 0.04)],
            BRASS,
            16,
        )
        with t.fine():
            t.turned(
                (2.43, 1.222, 1.216),
                (2.43, 9, 1.216),
                [(0.0, 0.045), (0.026, 0.045), (0.03, 0.036)],
                BRASS,
                6,
            )
        elbow = [
            (2.43, 1.235, 1.216),
            (2.44, 1.262, 1.224),
            (2.47, 1.272, 1.23),
            (2.52, 1.262, 1.222),
            (2.56, 1.245, 1.19),
            (2.565, 1.238, 1.15),
        ]
        t.pipe([(p.x, p.y, p.z) for p in curved(elbow, 3)], 0.034, BRASS, 14, 0.0)
        with t.fine():
            t.turned(
                (2.565, 1.238, 1.147),
                (2.565, 1.238, 9),
                [(0.0, 0.056), (0.012, 0.056), (0.016, 0.045), (0.034, 0.045), (0.038, 0.034)],
                BRASS,
                18,
            )
            t.turned(
                (2.48, 1.27, 1.24),
                (2.48, 1.27, 9),
                [
                    (0.0, 0.034),
                    (0.024, 0.03),
                    (0.026, 0.036),
                    (0.044, 0.036),
                    (0.048, 0.022),
                    (0.06, 0.02),
                    (0.062, 0.012),
                    (0.074, 0.01),
                    (0.076, 0.0),
                ],
                BRASS,
                16,
                caps=False,
            )
            t.bar(
                [(2.488, 1.268, 1.302), (2.42, 1.3, 1.3), (2.27, 1.36, 1.29)],
                0.02,
                0.008,
                BRASS,
                (0, 0, 1),
            )
            t.ball((2.262, 1.363, 1.29), 0.014, BRASS, 10)


def _floor_edge(t: Train) -> None:
    """The floor under the tank with its edge of two half-round brasses over a stepped black moulding."""
    plan, inner = _ledge_plan(), _ledge_plan(-0.036)
    t.sheet("top", _ledge_plan(-0.002), (1.1, 1.141), DECKING)
    t.coping(plan, lambda x, y: [(0.002, 1.1), (0.002, 1.146)], BRASS, thick=0.002)
    for (a, b), (c, d) in zip(pairwise(plan), pairwise(inner), strict=True):
        t.face([(*a, 1.146), (*b, 1.146), (*d, 1.146), (*c, 1.146)], BRASS, (0, 0, 1))
    with t.fine():
        section = [
            (0.0015, 0.0),
            (0.004, 0.009),
            (0.012, 0.0155),
            (0.021, 0.0155),
            (0.029, 0.009),
            (0.0325, 0.0035),
        ]
        section += [(0.036, 0.009), (0.044, 0.0155), (0.053, 0.0155), (0.061, 0.009), (0.0635, 0.0)]
        t.coping(
            plan,
            lambda x, y: [(0.003 + d, 1.0995 + 0.752 * h) for h, d in section],
            BRASS,
            thick=0.006,
        )
    steps = [
        (-0.2, 1.056),
        (-0.2, 1.068),
        (-0.115, 1.07),
        (-0.108, 1.083),
        (-0.04, 1.085),
        (-0.03, 1.1),
    ]
    half = [p for p in plan[: len(plan) // 2] if p[0] > -2.45]
    for line in (half, [(x, -y) for x, y in reversed(half)]):
        t.coping(line, lambda x, y: steps, BLACK, thick=0.02)


def tender_frame(t: Train) -> None:
    """The tender's deep timber frame, lined in red and white along its foot and held by bolts on cast washers, the floor over
    it, the step in front and the drawhead behind, and what hangs beneath: bolsters, brake rods and safety chains."""
    foot, top, out = SILL
    _floor_edge(t)
    washers = (1.871, 1.259, -0.712, -1.324)
    with t.both_sides():
        t.sheet("side", rect(-2.4, 2.98, foot, top), (0.93, out), WINE)
        t.box((-2.34, 2.86), (0.28, 0.4), (foot + 0.02, top), GEAR)
        stops = [2.98, *(x + e for x in washers for e in (0.062, -0.062)), -2.462]
        with t.fine():
            for a, b in zip(stops[::2], stops[1::2], strict=True):
                _strip(t, "left", out, [(a, foot + 0.0095), (b, foot + 0.0095)], 0.016, RED, 0.0026)
                _strip(
                    t, "left", out, [(a, foot + 0.022), (b, foot + 0.022)], 0.0055, WHITE, 0.0026
                )
            for x in washers:
                for way in (-1, 1):
                    bow = [
                        (x + way * u, foot + v)
                        for u, v in ((0.062, 0.0215), (0.053, 0.012), (0.044, 0.002))
                    ]
                    _strip(t, "left", out, bow, 0.0055, WHITE, 0.0026)
        with only_afar(t, WINE, 0.32):
            _strip(
                t, "left", out, [(-2.462, foot + 0.031), (2.98, foot + 0.031)], 0.062, RED, 0.0004
            )
        for x in washers:
            dish = [
                (0.0, 0.066),
                (0.012, 0.066),
                (0.019, 0.059),
                (0.017, 0.05),
                (0.008, 0.042),
                (0.009, 0.034),
                (0.02, 0.031),
            ]
            t.turned((x, out, 0.88), (x, 9, 0.88), [*dish, (0.02, 0.0)], BLACK, 22, caps=False)
            nut(t, (x, out + 0.016, 0.88), (0, 1, 0), FORGED, 0.0205)
        with t.fine():
            spots = [
                (x, z) for x in (2.745, 2.604, 2.217, 0.982, -0.316, -1.697) for z in (0.989, 0.864)
            ]
            for x, z in [*spots, (2.57, 0.93)]:
                t.box(
                    (x - 0.0165, x + 0.0165),
                    (out, out + 0.017),
                    (z - 0.0165, z + 0.0165),
                    GEAR.shaded(1.25),
                    0.003,
                )
                t.tube((x, out + 0.017, z), (x, out + 0.026, z), 0.009, FORGED, 6)
    behind = [
        (-out, foot),
        (-0.69, foot),
        (-0.62, foot - 0.04),
        (0.62, foot - 0.04),
        (0.69, foot),
        (out, foot),
        (out, top),
        (-out, top),
    ]
    t.sheet("front", behind, (-2.462, -2.34), WINE)
    t.box((2.86, 2.98), (-out, out), (foot, 1.078), WINE)
    t.box((2.76, 2.985), (-1.06, 1.06), (1.078, 1.1), FLOORING, 0.004)
    t.box((2.62, 2.78), (-1.05, 1.05), (1.06, 1.141), DECKING)
    with t.fine():
        for a, b in pairwise([-1.06 + 2.12 * k / 8 for k in range(9)]):
            t.box(
                (2.7615, 2.984),
                (a + 0.002, b - 0.002),
                (1.098, 1.1015),
                FLOORING.varied(random.Random(int(a * 90)), 0.12),
                0.001,
            )
        runs = {"back": behind[:6], "front": [(-out, foot), (out, foot)]}
        for name, at in (("back", -2.462), ("front", 2.98)):
            line = runs[name]
            _strip(t, name, at, [(u, v + 0.0095) for u, v in line], 0.016, RED, 0.0026)
            _strip(t, name, at, [(u, v + 0.022) for u, v in line], 0.0055, WHITE, 0.0026)
        for y, z in product((-0.93, -0.7, 0.7, 0.93), (0.9, 0.99)):
            t.box(
                (-2.478, -2.462),
                (y - 0.0165, y + 0.0165),
                (z - 0.0165, z + 0.0165),
                GEAR.shaded(1.25),
                0.003,
            )
    with only_afar(t, WINE, 0.32):
        _strip(t, "back", -2.462, [(u, v + 0.031) for u, v in behind[:6]], 0.062, RED, 0.0004)
        _strip(t, "front", 2.98, [(-out, foot + 0.031), (out, foot + 0.031)], 0.062, RED, 0.0004)

    for c in TRUCKS:
        t.box((c - 0.27, c + 0.27), (-0.99, 0.99), (0.735, foot + 0.02), GEAR.shaded(1.1), 0.01)
        t.turned(
            (c, 0, 0.6), (c, 0, 9), [(0.0, 0.2), (0.06, 0.2), (0.08, 0.14), (0.15, 0.14)], GEAR, 18
        )
    t.box((-0.35, -0.17), (-0.95, 0.95), (0.86, top), GEAR)
    t.box((0.62, 0.8), (-0.95, 0.95), (0.86, top), GEAR)

    x, iron = -2.462, Paint((50, 48, 52), "iron")
    t.box((x - 0.035, x), (-0.24, 0.24), (0.76, 1.04), iron, 0.008)
    for y in (-0.15, 0.13):
        t.box((x - 0.275, x - 0.035), (y, y + 0.02), (0.76, 1.04), iron, 0.006)
    for low, high in ((0.76, 0.785), (0.888, 0.912), (1.015, 1.04)):
        t.box((x - 0.275, x - 0.035), (-0.14, 0.14), (low, high), iron, 0.004)
    t.box((x - 0.11, x - 0.03), (-0.14, 0.14), (0.77, 1.03), SOOT)
    with t.fine():
        for y, z in product((-0.2, 0.2), (0.815, 0.985)):
            t.box(
                (x - 0.055, x - 0.035),
                (y - 0.024, y + 0.024),
                (z - 0.024, z + 0.024),
                iron.shaded(1.3),
                0.004,
            )
            t.tube((x - 0.055, y, z), (x - 0.07, y, z), 0.013, FORGED, 8)
        for y in (-0.05, 0.05):
            t.box(
                (x - 0.262, x - 0.05),
                (y - 0.008, y + 0.008),
                (1.04, 1.052),
                iron.shaded(1.3),
                0.002,
            )
        t.tube((x - 0.215, 0, 0.72), (x - 0.215, 0, 1.075), 0.02, FORGED, 12)
        t.box((x - 0.24, x - 0.19), (-0.33, 0.02), (0.735, 0.75), FORGED, 0.004)
        t.turned(
            (x - 0.215, 0, 1.075),
            (x - 0.215, 0, 9),
            [(0.0, 0.03), (0.012, 0.03), (0.02, 0.015), (0.02, 0.0)],
            FORGED,
            12,
            caps=False,
        )
    t.box((2.98, 3.053), (-0.055, 0.055), (0.9, 0.96), FORGED, 0.008)
    t.box((2.975, 2.995), (-0.17, 0.17), (0.85, 1.02), iron, 0.006)

    with t.both_sides():
        step = Paint((92, 90, 92), "iron")
        t.box((2.51, 2.84), (1.0, 1.26), (0.603, 0.622), step, 0.005)
        for u in (2.56, 2.79):
            t.tube((u, 1.02, 0.6), (u, 1.02, foot + 0.01), 0.0145, BLACK, 10)
        with t.fine():
            t.box((2.51, 2.84), (0.994, 1.003), (0.603, 0.655), step)
            for u in (2.513, 2.837):
                t.box((u - 0.004, u + 0.004), (1.0, 1.26), (0.603, 0.64), step)
            for a, b in product(
                (2.55, 2.605, 2.66, 2.715, 2.77, 2.81), (1.045, 1.095, 1.145, 1.195)
            ):
                t.turned(
                    (a, b, 0.622), (a, b, 9), [(0.0, 0.011), (0.004, 0.0)], STEEL, 4, caps=False
                )
            for u in (2.56, 2.79):
                nut(t, (u, 1.02, 0.6), (0, 0, -1), FORGED, 0.015)
            for spots in (
                [
                    (2.25, 0.99, 0.81),
                    (2.24, 0.98, 0.68),
                    (2.3, 0.95, 0.64),
                    (2.44, 0.9, 0.67),
                    (2.58, 0.88, 0.57),
                ],
                [
                    (-1.66, 0.99, 0.81),
                    (-1.7, 0.98, 0.7),
                    (-1.8, 0.95, 0.65),
                    (-1.93, 0.9, 0.67),
                    (-2.03, 0.88, 0.57),
                ],
            ):
                t.links(spots, FORGED, 0.075, 0.0085, plain=True)
            hook = curved(
                [
                    (0.05, 0.82, 0.83),
                    (0.05, 0.82, 0.7),
                    (0.02, 0.82, 0.62),
                    (0.05, 0.82, 0.57),
                    (0.09, 0.82, 0.61),
                ],
                3,
            )
            t.pipe([(p.x, p.y, p.z) for p in hook], 0.0125, FORGED, 8, 0.0)
            t.tube((-0.25, 0.62, 0.68), (0.72, 0.62, 0.68), 0.0125, FORGED, 8)
            t.bar([(0.72, 0.62, 0.62), (0.72, 0.62, 0.9)], 0.05, 0.014, FORGED, (0, 1, 0))
    with t.fine():
        t.tube((-0.4, 0, 0.56), (0.95, 0, 0.6), 0.016, FORGED, 10)
        t.bar([(0.2, 0, 0.45), (0.22, 0, 0.86)], 0.06, 0.018, FORGED, (0, 1, 0))
        t.tube((0.62, 0.32, 0.78), (2.7, 0.32, 0.9), 0.016, FORGED, 10)


def bogies(t: Train) -> None:
    """The two trucks: black plate wheels with white rims in a frame of flat bars, over each pair of boxes the bent lever that
    shares the load between the axles with a leaf spring standing on it, every bar edged in red with a white line inside."""
    disc = Paint((42, 40, 43), "gloss")
    for c in TRUCKS:
        for x in (c - AXLES, c + AXLES):

            def dress() -> None:
                with t.fine():
                    for r in (0.13, 0.235):
                        t.turned(
                            (0, 0.094, 0),
                            (0, 9, 0),
                            [(0.0, r + 0.011), (0.0065, r), (0.0, r - 0.011)],
                            disc.shaded(1.3),
                            28,
                            caps=False,
                        )
                    for rise, a, b, paint in (
                        (0.0012, 0.012, 0.066, disc),
                        (0.0026, 0.0145, 0.0435, WHITE),
                    ):
                        face = [(TYRE + rise, TENDER_R - a), (TYRE + rise, TENDER_R - b)]
                        t.turned((0, 0, 0), (0, 1, 0), face, paint, 40, caps=False)

            t.wheels(
                x,
                TENDER_R,
                disc,
                0,
                TREAD.shaded(0.66),
                disc.towards(WHITE, 0.5),
                boss=0.085,
                sides=40,
                dress=dress,
            )
        with t.moved(c):
            for x in (-1.06, 1.06):
                t.box((x - 0.03, x + 0.03), (-0.95, 0.95), (0.495, 0.545), GEAR, 0.005)
            t.box((-0.18, 0.18), (-0.93, 0.93), (0.42, 0.6), GEAR, 0.008)
            with t.both_sides():
                _truck_side(t)
            with t.fine():
                for s in (-1, 1):
                    t.box((s * 0.185 - 0.02, s * 0.185 + 0.02), (-0.8, 0.8), (0.27, 0.34), GEAR)
                    with t.both_sides():
                        t.box(
                            tuple(sorted((s * 0.205, s * 0.252))),
                            (0.69, 0.79),
                            (0.2, 0.42),
                            Paint((92, 68, 48), "matte"),
                            0.01,
                        )
    board = Paint((120, 92, 62), "matte")
    t.box((-2.33, -2.11), (-0.66, 0.66), (0.55, 0.575), board, 0.005)
    with t.fine():
        for y in (-0.5, 0.0, 0.5):
            t.tube((-2.22, y, 0.45), (-2.22, y, 0.62), 0.014, FORGED, 8)
            t.box((-2.245, -2.195), (y - 0.025, y + 0.025), (0.575, 0.595), FORGED, 0.004)


def _drawn_in(loop: Outline, by: float) -> Outline:
    """An outline with its corners anticlockwise, drawn in from its edge."""
    out = []
    for i, p in enumerate(loop):
        at = Vector(p)
        before, after = (
            (at - Vector(loop[i - 1])).normalized(),
            (Vector(loop[(i + 1) % len(loop)]) - at).normalized(),
        )
        a, b = Vector((-before.y, before.x)), Vector((-after.y, after.x))
        out.append(tuple(at + (a + b) * by / max(0.3, 1.0 + a.dot(b))))
    return out


def _red_edged(t: Train, outline: Outline, y: tuple[float, float], share: float = 0.3) -> None:
    """A flat black bar of a truck's side, its face edged in red with a white line inside."""
    loop = outline if _area(outline) > 0 else outline[::-1]
    t.sheet("side", loop, y, BLACK)
    face = y[1]
    with only_afar(t, BLACK, share):
        for tri in tessellate_polygon([[Vector((*p, 0.0)) for p in _drawn_in(loop, 0.001)]]):
            t.face([(loop[i][0], face + 0.0004, loop[i][1]) for i in tri], RED, (0, 1, 0))
    with t.fine():
        for a, b, paint in ((0.001, 0.0095, RED), (0.0125, 0.0172, WHITE)):
            one, two = _drawn_in(loop, a), _drawn_in(loop, b)
            for i in range(len(loop)):
                j = (i + 1) % len(loop)
                t.face(
                    [(u, face + 0.0028, v) for u, v in (one[i], one[j], two[j], two[i])],
                    paint,
                    (0, 1, 0),
                )


def _truck_side(t: Train) -> None:
    """The left side of a truck about its middle."""
    bar = [(-1.09, 0.5), (1.09, 0.5), (1.09, 0.545)]
    pads = [(0.165, 0.545), (0.148, 0.568), (0.08, 0.568), (0.064, 0.545)]
    bar += [*pads, *[(-u, v) for u, v in reversed(pads)], (-1.09, 0.545)]
    _red_edged(t, bar, (0.945, 0.985))
    outer = [
        (0.853, 0.5),
        (0.845, 0.465),
        (0.8, 0.435),
        (0.765, 0.38),
        (0.748, 0.31),
        (0.742, 0.21),
        (0.695, 0.21),
        (0.695, 0.5),
    ]
    inner = [
        (0.406, 0.5),
        (0.415, 0.47),
        (0.44, 0.44),
        (0.455, 0.38),
        (0.46, 0.21),
        (0.507, 0.21),
        (0.507, 0.5),
    ]
    for s in (-1, 1):
        for leg in (outer, inner):
            _red_edged(t, [(s * u, v) for u, v in leg], (0.935, 0.98))
        for a, b in ((0.507, 0.54), (0.66, 0.695)):
            t.box(tuple(sorted((s * a, s * b))), (0.87, 0.95), (0.21, 0.5), GEAR)
    t.box((-0.8, 0.8), (0.93, 0.975), (0.198, 0.222), BLACK, 0.004)

    t.spring(
        0.0,
        0.965,
        0.352,
        0.76,
        GEAR.shaded(1.25),
        leaves=7,
        camber=-0.105,
        width=0.062,
        leaf=0.0125,
    )
    crown = [
        (0.0, 0.308),
        (0.1, 0.311),
        (0.23, 0.3435),
        (0.345, 0.4),
        (0.442, 0.4645),
        (0.52, 0.5),
        (0.58, 0.503),
        (0.64, 0.5016),
        (0.69, 0.49),
        (0.697, 0.44),
    ]
    sag = [
        (0.695, 0.432),
        (0.56, 0.429),
        (0.507, 0.408),
        (0.394, 0.3355),
        (0.265, 0.279),
        (0.12, 0.246),
        (0.0, 0.238),
    ]
    lever = [
        *crown,
        *sag,
        *[(-u, v) for u, v in reversed(sag[:-1])],
        *[(-u, v) for u, v in reversed(crown[1:])],
    ]
    _red_edged(t, lever, (1.0, 1.035), 0.36)
    with t.fine():
        for s in (-1, 1):
            t.turned(
                (s * 0.375, 1.035, 0.367),
                (s * 0.375, 9, 0.367),
                [(0.0, 0.016), (0.008, 0.016), (0.013, 0.01), (0.014, 0.0)],
                FORGED,
                12,
                caps=False,
            )
    _red_edged(t, rect(-0.0385, 0.0385, 0.345, 0.472), (0.92, 1.043))
    t.box((-0.052, 0.052), (0.985, 1.03), (0.495, 0.532), BLACK, 0.004)
    with t.fine():
        t.lining("left", 1.03, rect(-0.044, 0.044, 0.501, 0.526), 0.0035, WHITE)
        for up in (-1, 1):
            t.lining(
                "left",
                1.03,
                [
                    (u, 0.5135 + up * 0.0105 * (1 - 2 * (u / 0.044) ** 2))
                    for u in (-0.044, -0.022, 0.0, 0.022, 0.044)
                ],
                0.003,
                WHITE,
                closed=False,
                lift=0.0022,
            )
        for u in (0.775, 0.695, 0.475, 0.42, 0.1, -0.135, -0.435, -0.5, -0.74, -0.8):
            low = 0.568 if abs(u) < 0.2 else 0.545
            t.box(
                (u - 0.0175, u + 0.0175),
                (0.947, 0.982),
                (low, low + 0.034),
                STEEL.shaded(0.75),
                0.004,
            )
            t.tube((u, 0.9645, low + 0.034), (u, 0.9645, low + 0.046), 0.011, STEEL.shaded(0.6), 8)

    for x in (-AXLES, AXLES):
        t.box((x - 0.092, x + 0.092), (0.85, 1.028), (0.262, 0.455), GEAR, 0.02)
        top, foot = Vector((1.03, 0.425)), Vector((1.082, 0.296))
        down = (foot - top).normalized()
        away = Vector((-down.y, down.x))

        def on(
            u: float,
            share: float,
            up: float,
            x: float = x,
            top: Vector = top,
            foot: Vector = foot,
            away: Vector = away,
        ) -> Point:
            y, z = top + (foot - top) * share + away * up
            return x + u, y, z

        rows = [
            [on(-w, a, up), on(w, a, up), on(w, b, up), on(-w, b, up)]
            for w, a, b, up in (
                (0.066, -0.06, 1.05, -0.05),
                (0.066, -0.06, 1.05, 0.0),
                (0.058, 0.0, 1.0, 0.008),
            )
        ]
        t.loft(rows, BLACK)
        with only_afar(t, BLACK, 0.36):
            t.face(
                [
                    on(-0.058, 0.0, 0.0084),
                    on(0.058, 0.0, 0.0084),
                    on(0.058, 1.0, 0.0084),
                    on(-0.058, 1.0, 0.0084),
                ],
                RED,
                (0, away.x, away.y),
            )
        with t.fine():
            for w, wide, paint in ((0.05, 0.0085, RED), (0.0395, 0.004, WHITE)):
                k = w / 0.0695
                ring = [(-w, 0.5 - k / 2), (w, 0.5 - k / 2), (w, 0.5 + k / 2), (-w, 0.5 + k / 2)]
                e = wide / 0.139
                small = [
                    (-w + wide, 0.5 - k / 2 + e),
                    (w - wide, 0.5 - k / 2 + e),
                    (w - wide, 0.5 + k / 2 - e),
                    (-w + wide, 0.5 + k / 2 - e),
                ]
                for i in range(4):
                    j = (i + 1) % 4
                    t.face(
                        [on(*p, 0.0112) for p in (ring[i], ring[j], small[j], small[i])],
                        paint,
                        (0, away.x, away.y),
                    )


def cordwood(t: Train) -> None:
    """Split firewood in two ranks right across the tank, four layers deep with the sawn ends out, a few billets thrown on
    top, and before it the face of the stack that stands in the hollow, where her fireman takes the next one from."""
    rng = random.Random(1873)
    back, front = -1.037, 2.063
    for layer in range(4):
        z = BELT + 0.1 + 0.141 * layer
        core = (back + 0.09 * layer + 0.3, front - 0.06 * layer - 0.3)
        top = z + (0.04 if layer < 3 else -0.03)
        t.box(core, (-0.99, 0.99), (z - 0.1, top - 0.004), SPLIT_SHADE.towards(BILLET, 0.45))
        with t.fine():
            t.box((core[0] - 0.005, core[1] + 0.005), (-0.995, 0.995), (z - 0.1, top), SPLIT_SHADE)
        for rank in (-1, 1):
            x = back + 0.09 * layer + rng.uniform(0.08, 0.15)
            while x < front - 0.06 * layer - 0.07:
                r, half = rng.uniform(0.088, 0.112), rng.uniform(0.52, 0.57)
                y, turn, tip = (
                    rank * (0.575 + rng.uniform(-0.02, 0.025)),
                    rng.uniform(-0.035, 0.035),
                    rng.uniform(-0.012, 0.016),
                )
                t.billet((x - turn, y - half, z - tip), (x + turn, y + half, z + tip), r, rng)
                x += r * rng.uniform(1.75, 2.02)
    for x, y, turn, tip in (
        (-0.35, 0.3, 1.2, 0.05),
        (0.55, -0.4, 0.45, 0.03),
        (1.25, 0.35, -0.9, 0.04),
        (1.55, -0.45, 0.2, 0.02),
    ):
        across = Vector((math.sin(turn), math.cos(turn), 0)) * 0.55
        at = Vector((x, y, BELT + 0.1 + 0.141 * 3 + 0.17))
        t.billet(at - across - Vector((0, 0, tip)), at + across + Vector((0, 0, tip)), 0.092, rng)
    t.box((1.0, 1.9), (-0.6, 0.6), (SOLE, BELT), SPLIT_SHADE)
    for layer in range(7):
        z = SOLE + 0.09 + 0.141 * layer
        for x in (front - 0.09 + rng.uniform(-0.02, 0.05),):
            t.billet(
                (x, -0.58 + rng.uniform(0, 0.03), z),
                (x + rng.uniform(-0.03, 0.03), 0.58 - rng.uniform(0, 0.03), z),
                rng.uniform(0.09, 0.108),
                rng,
            )
    for x, y, turn in ((2.38, 0.12, 1.45), (2.52, -0.2, 1.9)):
        across = Vector((math.cos(turn), math.sin(turn), 0)) * 0.4
        at = Vector((x, y, SOLE + 0.1))
        t.billet(at - across, at + across, 0.09, rng)


def tender() -> Train:
    t = Train()
    bogies(t)
    tender_frame(t)
    tank(t)
    livery(t)
    tender_ends(t)
    cordwood(t)
    t.grime(0.26, 1.0)
    t.drop_hidden(20.0)
    return t


def engine() -> Train:
    t = Train()
    frames(t)
    pony(t)
    rods(t, drivers(t))
    fenders(t)
    valve_gear(t)
    cylinders(t)
    boiler(t)
    smokebox(t)
    stack(t)
    headlight(t)
    domes(t)
    bell(t)
    fittings(t)
    boards(t)
    front_end(t)
    pilot(t)
    cab(t)
    footplate(t)
    under_cab(t)
    t.grime(0.26, 1.0, soot=0.16, chimney=1.44)
    t.drop_hidden(20.0)
    return t


for name, make in (("eng_empire", engine), ("tnd_empire", tender)):
    if name in REST[1:] or len(REST) < 2:
        make().save(name)
