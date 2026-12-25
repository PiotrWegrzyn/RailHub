"""The distillery, after the one of the manor farm at Białaczów in central Poland, in metres: potatoes go in at the cellar and vodka
comes out. A tall gabled bay with two windows as high as itself shows the copper columns the spirit rises in; beside it stand the
mash house, limewashed on a foot of boulders, and a low boiler house. The vapour goes over the roof in a copper swan's neck to
its condenser.

The front, -y, looks to the lower left of the picture. It takes two sixths of a cell and never turns.
"""

import math
import random
from itertools import pairwise

from building_kit import cuts
from mathutils import Vector
from real_kit import (
    DARK,
    GREY_TIMBER,
    IRON_GREY,
    SKIN,
    TIMBER,
    Place,
    clipped,
    like,
    off_box,
    off_line,
    top_at,
    weathered,
)
from town_kit import segmental
from train_kit import Paint, curved, patches
from train_people import BROWN_HAIR, GREY_HAIR, STRAW, Look

WASH = like((232, 225, 210), "plaster")
TRIM = like((240, 235, 222))
BOULDER = like((168, 158, 144), "fieldstone")
SLATE = like((92, 94, 100), "slates")
RIDGE = like((84, 84, 90))
COPPER = like((206, 128, 88), "copper")
COPPER_ROOF = like((142, 98, 80), "seams")
BRIGHT = like((232, 156, 104), "copper")
BRASS = like((222, 178, 92), "copper")
PLUM = like((98, 80, 104))
"""A touch of the purple that epic goods, such as vodka, have everywhere in the game."""
SASH = like((232, 226, 212))
BARS = like((92, 84, 92))
BRICK = like((162, 104, 80), "brick")
BOARD = like((58, 46, 66))
LETTERS = like((238, 226, 200))
SETTS = like((158, 150, 140), "setts")
EARTH = like((150, 128, 98), "earth")
SPUDS = like((184, 150, 108), "potatoes")
SPUD = like((190, 156, 112))
CASK = like((176, 126, 76))
WICKER = like((180, 136, 84))
CLEAR = Paint((168, 208, 204), "glass")

STILL = (-5.3, 0.3)
HOUSE = (0.3, 11.6)
BOILER = (-11.7, -5.3)
FRONT, SET, SHY, BACK = -2.7, -1.6, -0.8, 6.3
"""Where the fronts of the still bay, the mash house and the boiler house stand, and their backs."""
TALL, EAVE, LOW = 9.3, 7.2, 3.7
FLAT, PITCH = 0.42, 0.52


def distillery() -> None:
    b = Place()
    still_bay(b)
    mash_house(b)
    boiler_house(b)
    vapour(b)
    yard(b)
    ground(b)
    b.drop_far_sides()
    b.save("distillery")


def footing(b: Place, x: tuple[float, float], high: float, gaps: tuple = ()) -> None:
    """The foot of a wall, of boulders off the fields, a little proud of it under a sloping course."""
    ends = [x[0], *(e for gap in gaps for e in gap), x[1]]
    for start, stop in zip(ends[::2], ends[1::2], strict=True):
        with b.tinted(weathered(4.0, 0.08, 0.04)):
            for u, v in pairwise(cuts(start, stop, 1.4)):
                b.face(
                    [(u, -0.1, 0), (v, -0.1, 0), (v, -0.1, high - 0.07), (u, -0.1, high - 0.07)],
                    BOULDER,
                    (0, -1, 0),
                )
                b.face(
                    [(u, -0.12, high - 0.07), (v, -0.12, high - 0.07), (v, 0, high), (u, 0, high)],
                    TRIM.shaded(0.86),
                    (0, -1, 1),
                )
        for u, way in ((start, -1), (stop, 1)):
            b.face(
                [(u, -0.1, 0), (u, 0, 0), (u, 0, high), (u, -0.1, high - 0.07)],
                BOULDER,
                (way, 0, 0),
            )


def cornice(b: Place, x: tuple[float, float], z: float, out: float = 0.2) -> None:
    b.cornice(
        x,
        [
            (0.0, z - 0.42),
            (0.05, z - 0.4),
            (0.07, z - 0.26),
            (out * 0.7, z - 0.16),
            (out, z - 0.1),
            (out, z),
        ],
        TRIM,
    )


def sash(
    b: Place, x: float, z: tuple[float, float], wide: float = 1.05, rise: float = 0.16, **more
) -> tuple:
    """A window under a low arch, a hood moulded in the plaster over it."""
    hole = b.arched_window(
        x, z, wide, rise, WASH, TRIM, SASH, deep=0.16, architrave=0.0, sill=0.1, n=5, head=segmental, rail=0.62, ring=0.07, **more
    )  # fmt: skip
    half = wide / 2 + 0.2
    outer = segmental(x, z, wide, rise, 0.24, 5)[2:]
    inner = segmental(x, z, wide, rise, 0.1, 5)[2:]
    with b.slight(), b.even():
        for (p, q), (r, s) in zip(pairwise(outer), pairwise(inner), strict=True):
            b.face([(u, -0.07, v) for u, v in (p, q, s, r)], TRIM, (0, -1, 0))
            b.face(
                [(p[0], -0.07, p[1]), (q[0], -0.07, q[1]), (q[0], 0, q[1]), (p[0], 0, p[1])],
                TRIM,
                (0, 0, 1),
            )
            b.face(
                [(r[0], -0.07, r[1]), (s[0], -0.07, s[1]), (s[0], 0, s[1]), (r[0], 0, r[1])],
                TRIM.shaded(0.6),
                (0, 0, -1),
            )
        for side in (-1, 1):
            u = x + side * (half - 0.03)
            low = z[1] - rise
            b.box((u - 0.09, u + 0.09), (-0.09, 0.0), (low - 0.2, low + 0.06), TRIM)
    return hole


# The still bay


def still_bay(b: Place) -> None:
    x0, x1 = STILL
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    top = TALL + half * FLAT
    windows = (-1.27, 1.27)
    z, wide, rise = (1.35, 8.25), 1.5, 0.5
    with b.moved(mid, 0, 0), b.on_wall(0, -FRONT):
        holes = [tall_window(b, u, z, wide, rise) for u in windows]
        r, eye = 0.44, TALL + 0.28
        b.wall(
            [(-half, 0), (half, 0), (half, TALL), (0, top), (-half, TALL)], WASH, holes, 6.0, 0.9
        )
        b.turned(
            (0, 0.02, eye),
            (0, -1, eye),
            [(0.0, r + 0.2), (0.09, r + 0.2), (0.09, r), (-0.1, r)],
            TRIM,
            18,
            caps=False,
        )
        b.face(
            [
                (r * math.cos(t), -0.02, eye + r * math.sin(t))
                for t in (math.tau * k / 18 for k in range(18))
            ],
            Paint((40, 50, 62), "glass"),
            (0, -1, 0),
        )
        with b.slight():
            for t in (0, 60, 120):
                c, s = r * math.cos(math.radians(t)), r * math.sin(math.radians(t))
                b.bar([(-c, -0.04, eye - s), (c, -0.04, eye + s)], 0.05, 0.03, SASH, (0, -1, 0))
        for side in (-1, 1):
            u = side * (half - 0.34)
            b.pier((u - 0.34, u + 0.34), (0.0, TALL - 0.3), WASH, 0.12, 8.0 + side)
        footing(b, (-half - 0.1, half + 0.1), 1.0)
        # the gable's own mouldings, run up its slopes
        with b.slight(), b.even():
            for side in (-1, 1):
                a, c = Vector((side * (half + 0.12), TALL - 0.1)), Vector((0, top - 0.06))
                for out, low, high in ((0.1, -0.42, -0.2), (0.2, -0.2, 0.0)):
                    ring = [
                        (a.x, a.y + low),
                        (a.x, a.y + high),
                        (c.x, c.y + high),
                        (c.x, c.y + low),
                    ]
                    b.sheet("side", ring, (-out, 0.0), TRIM)
        cornice(b, (-half - 0.05, half + 0.05), 1.0 + 7.65, 0.1)
    for turn, at in ((90, x1), (270, -x0)):
        with b.moved(0, (FRONT + BACK) / 2, 0), b.on_wall(turn, at):
            deep = (BACK - FRONT) / 2
            b.wall([(-deep, 0), (deep, 0), (deep, TALL), (-deep, TALL)], WASH, (), 9.0 + turn)
            cornice(b, (-deep, deep), TALL - 0.08, 0.18)
    with b.moved(mid, 0, 0), b.on_wall(180, BACK):
        b.wall([(-half, 0), (half, 0), (half, TALL), (0, top), (-half, TALL)], WASH, (), 12.0, 3.0)
    copper_roof(b, mid, half, top)
    inside(b, mid, half, windows)


def tall_window(b: Place, x: float, z: tuple[float, float], wide: float, rise: float) -> tuple:
    """A window as high as the bay, in iron bars, clear enough to see the column behind it."""
    opening = segmental(x, z, wide, rise, n=8)
    half, spring = wide / 2, z[1] - rise
    hole = (x - half, x + half, *z)
    b.filled(opening, hole, spring, WASH)
    middle, deep = Vector((x, sum(z) / 2)), 0.26
    for p, q in zip(opening, [*opening[1:], opening[0]], strict=True):
        way = middle - (Vector(p) + Vector(q)) / 2
        n = max(1, round((Vector(p) - Vector(q)).length / 1.6))
        for k in range(n):
            u, v = Vector(p).lerp(Vector(q), k / n), Vector(p).lerp(Vector(q), (k + 1) / n)
            b.face(
                [(u.x, 0, u.y), (v.x, 0, v.y), (v.x, deep, v.y), (u.x, deep, u.y)],
                WASH.shaded(0.88),
                (way.x, 0, way.y),
            )
    b.face([(u, deep + 0.02, v) for u, v in opening], Paint((60, 74, 84), "pane"), (0, -1, 0))
    across, up = 3, 13
    w, h, bar = wide / across, (z[1] - z[0]) / up, 0.045
    with b.even(), b.slight():
        for i in range(across + 1):
            u = x - half + i * w
            head = top_at(opening, min(max(u, x - half + 0.01), x + half - 0.01))
            a, c = (
                max(x - half, u - bar / 2 * (1 + (i in (0, across)))),
                min(x + half, u + bar / 2 * (1 + (i in (0, across)))),
            )
            b.face(
                [(a, deep, z[0]), (c, deep, z[0]), (c, deep, head), (a, deep, head)],
                BARS,
                (0, -1, 0),
            )
        for k in range(up + 1):
            v = z[0] + k * h
            thick = bar * (2.2 if k in (0, 4, 9) else 1.0)
            run = clipped(
                [
                    (x - half, v - thick / 2),
                    (x + half, v - thick / 2),
                    (x + half, v + thick / 2),
                    (x - half, v + thick / 2),
                ],
                opening,
            )
            if len(run) > 2:
                b.face([(u, deep - 0.004, w_) for u, w_ in run], BARS, (0, -1, 0))
        # its hood
        outer, inner = (
            segmental(x, z, wide, rise, 0.3, 8)[2:],
            segmental(x, z, wide, rise, 0.12, 8)[2:],
        )
        for (p, q), (r, s) in zip(pairwise(outer), pairwise(inner), strict=True):
            b.face([(u, -0.08, v) for u, v in (p, q, s, r)], TRIM, (0, -1, 0))
            b.face(
                [(p[0], -0.08, p[1]), (q[0], -0.08, q[1]), (q[0], 0, q[1]), (p[0], 0, p[1])],
                TRIM,
                (0, 0, 1),
            )
            b.face(
                [(r[0], -0.08, r[1]), (s[0], -0.08, s[1]), (s[0], 0, s[1]), (r[0], 0, r[1])],
                TRIM.shaded(0.6),
                (0, 0, -1),
            )
    b.sill((x - half - 0.16, x + half + 0.16), z[0] + 0.01, 0.16, TRIM, deep, 0.16)
    return hole


def inside(b: Place, mid: float, half: float, windows: tuple[float, float]) -> None:
    """What the tall windows show by lamplight: two copper columns in rings, bolted one on the other, before galleries of iron."""
    y0, y1 = FRONT + 0.3, FRONT + 3.6
    wall, floor = Paint((214, 180, 128), "lamplit"), Paint((112, 74, 52), "lamplit")
    iron = Paint((52, 46, 46), "lamplit")

    def lit(p: Vector) -> float:
        return 1.0 - 0.28 * abs(math.sin(p.z * 1.18 + 0.4)) - 0.12 * (p.y - y0) / (y1 - y0)

    with b.even(), b.tinted(lit):
        for c, d in pairwise(cuts(0.4, TALL, 0.9)):
            for u, v in pairwise(cuts(mid - half + 0.05, mid + half - 0.05, 1.4)):
                b.face([(u, y1, c), (v, y1, c), (v, y1, d), (u, y1, d)], wall, (0, -1, 0))
            b.face(
                [
                    (mid - half + 0.05, y0, c),
                    (mid - half + 0.05, y1, c),
                    (mid - half + 0.05, y1, d),
                    (mid - half + 0.05, y0, d),
                ],
                wall.shaded(0.8),
                (1, 0, 0),
            )
            b.face(
                [
                    (mid + half - 0.05, y0, c),
                    (mid + half - 0.05, y1, c),
                    (mid + half - 0.05, y1, d),
                    (mid + half - 0.05, y0, d),
                ],
                wall.shaded(0.9),
                (-1, 0, 0),
            )
        b.face(
            [
                (mid - half, y0, 0.42),
                (mid + half, y0, 0.42),
                (mid + half, y1, 0.42),
                (mid - half, y1, 0.42),
            ],
            floor,
            (0, 0, 1),
        )
    shine = Vector((0.35, -0.8, 0.45)).normalized()

    def round_(p: Vector, x: float, y: float) -> float:
        """Copper as it shines: one bright streak, dark towards its sides."""
        way = Vector((p.x - x, p.y - y, 0)).normalized()
        front = max(0.0, way.dot(Vector((0.75, -0.65, 0)).normalized()))
        return 0.42 + 0.5 * front + 0.5 * max(0.0, way.dot(shine)) ** 10

    for k, u in enumerate(windows):
        x, y = mid + u - 0.95, FRONT + 1.32
        r = 0.6 if k == 0 else 0.52
        copper, ring = Paint((206, 104, 52), "lamplit"), Paint((255, 166, 96), "lamplit")
        with b.even(), b.tinted(lambda p, x=x, y=y: round_(p, x, y)):
            z = 0.95
            while z < 8.5:
                b.turned((x, y, 0), (x, y, 1), [(z, r), (z + 0.5, r)], copper, 18, caps=False)
                b.turned(
                    (x, y, 0),
                    (x, y, 1),
                    [(z + 0.5, r), (z + 0.5, r + 0.07), (z + 0.58, r + 0.07), (z + 0.58, r)],
                    ring,
                    18,
                    caps=False,
                )
                z += 0.58
            b.turned(
                (x, y, 0),
                (x, y, 1),
                [(0.42, r + 0.2), (0.9, r + 0.2), (0.95, r)],
                iron.shaded(1.6),
                14,
                caps=False,
            )
        for z in (2.4, 4.14, 5.88):
            at = Vector((x + 0.45 * r, y - 0.9 * r, z))
            b.turned(
                at,
                at + Vector((0.5, -1, 0)),
                [(0.0, 0.17), (0.05, 0.17), (0.05, 0.1), (0.055, 0.0)],
                Paint((240, 196, 104), "lamplit"),
                10,
                caps=False,
            )
    with b.even(), b.slight():
        for z in (3.75, 6.4):
            b.box((mid - half + 0.05, mid + half - 0.05), (y0 + 1.9, y1), (z - 0.12, z), iron)
            for dz in (0.5, 1.0):
                b.tube(
                    (mid - half + 0.05, y0 + 1.95, z + dz),
                    (mid + half - 0.05, y0 + 1.95, z + dz),
                    0.025,
                    iron,
                    5,
                )
        for u in (-2.2, 0.1):
            b.pipe(
                [
                    (mid + u, y0 + 1.5, 0.5),
                    (mid + u, y0 + 1.5, 7.4),
                    (mid + u + 0.5, y0 + 1.2, 8.0),
                ],
                0.07,
                Paint((226, 178, 92), "lamplit"),
                7,
            )


def copper_roof(b: Place, mid: float, half: float, top: float) -> None:
    """Sheets of copper, browned by the weather, over the still bay, a long glazed lantern on its ridge."""
    over, end = 0.35, 0.32
    low = TALL - over * FLAT + 0.1
    for way, seed in ((-1, 41.0), (1, 42.0)):
        eave = [
            (mid + way * (half + over), BACK + end, low),
            (mid + way * (half + over), FRONT - end, low),
        ]
        ridge = [(mid, BACK + end, top + 0.1), (mid, FRONT - end, top + 0.1)]
        if way > 0:
            eave, ridge = eave[::-1], ridge[::-1]
        b.slope(
            tuple(eave),
            tuple(ridge),
            COPPER_ROOF,
            seed,
            0.12,
            1.0,
            weathered(seed, 0.16, 0.1, 1.5),
            sag=0.0,
        )
    b.tube(
        (mid, FRONT - end, top + 0.12),
        (mid, BACK + end, top + 0.12),
        0.07,
        COPPER.as_("matte").shaded(0.85),
        7,
    )


# The mash house


def mash_house(b: Place) -> None:
    x0, x1 = HOUSE
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    y0 = SET
    top = EAVE + (BACK - y0) / 2 * PITCH
    bays = (-4.0, -1.35, 1.35, 4.0)
    with b.moved(mid, 0, 0), b.on_wall(0, -y0):
        holes = [sash(b, u, (4.25, 5.95)) for u in bays]
        holes += [sash(b, u, (1.45, 3.05)) for u in bays[1:3]]
        holes.append(door(b, bays[0]))
        holes.append(hatch(b, bays[3]))
        b.wall([(-half, 0), (half, 0), (half, EAVE), (-half, EAVE)], WASH, holes, 7.0)
        cornice(b, (-half, half + 0.2), EAVE - 0.1, 0.2)
        b.cornice((-half, half + 0.07), [(0.0, 3.5), (0.07, 3.54), (0.07, 3.78), (0.0, 3.84)], TRIM)
        b.pier((half - 0.6, half), (0.0, EAVE - 0.4), WASH, 0.09, 10.0)
        footing(
            b,
            (-half, half + 0.1),
            1.0,
            ((bays[0] - 0.95, bays[0] + 0.95), (bays[3] - 0.95, bays[3] + 0.95)),
        )
        sign(b, (0.35, 3.98 + 2.6))
    deep = (BACK - y0) / 2
    with b.moved(0, (y0 + BACK) / 2, 0), b.on_wall(90, x1):
        holes = [sash(b, u, z) for u in (-2.0, 2.0) for z in ((1.45, 3.05), (4.25, 5.95))]
        b.wall([(-deep, 0), (deep, 0), (deep, EAVE), (0, top), (-deep, EAVE)], WASH, holes, 11.0)
        b.cornice((-deep - 0.07, deep), [(0.0, 3.5), (0.07, 3.54), (0.07, 3.78), (0.0, 3.84)], TRIM)
        footing(b, (-deep - 0.1, deep), 1.0)
        for side in (-1, 1):
            u = side * (deep - 0.3)
            b.pier((u - 0.3, u + 0.3), (0.0, EAVE - 0.1), WASH, 0.09, 13.0 + side)
        with b.slight(), b.even():
            for side in (-1, 1):
                a, c = Vector((side * (deep + 0.1), EAVE - 0.08)), Vector((0, top - 0.02))
                ring = [(a.x, a.y - 0.26), (a.x, a.y), (c.x, c.y), (c.x, c.y - 0.26)]
                b.sheet("side", ring, (-0.13, 0.0), TRIM)
        r, eye = 0.36, EAVE + 0.55
        b.turned(
            (0, 0.02, eye),
            (0, -1, eye),
            [(0.0, r + 0.15), (0.07, r + 0.15), (0.07, r), (-0.06, r)],
            TRIM,
            14,
            caps=False,
        )
        b.face(
            [
                (r * math.cos(t), -0.02, eye + r * math.sin(t))
                for t in (math.tau * k / 14 for k in range(14))
            ],
            Paint((40, 50, 62), "glass"),
            (0, -1, 0),
        )
    with b.moved(mid, 0, 0), b.on_wall(180, BACK):
        b.wall([(-half, 0), (half, 0), (half, EAVE), (-half, EAVE)], WASH, (), 14.0, 3.0)
    over, end = 0.36, 0.3
    low, ridge = EAVE - over * PITCH + 0.12, top + 0.12
    y_mid = (y0 + BACK) / 2
    b.slope(
        ((x0, y0 - over, low), (x1 + end, y0 - over, low)),
        ((x0, y_mid, ridge), (x1 + end, y_mid, ridge)),
        SLATE,
        43.0,
    )
    b.slope(
        ((x1 + end, BACK + over, low), (x0, BACK + over, low)),
        ((x1 + end, y_mid, ridge), (x0, y_mid, ridge)),
        SLATE,
        44.0,
        step=2.0,
    )
    b.ridging((x0, y_mid, ridge + 0.02), (x1 + end, y_mid, ridge + 0.02), RIDGE, 5)
    y = y0 - over - 0.09
    b.gutter(
        (x0, y, low - 0.05),
        (x1 + end, y, low - 0.05),
        (0, -1, 0),
        COPPER.as_("matte").shaded(0.8),
        0.09,
    )
    b.downpipe(
        [
            (x1 - 0.12, y, low - 0.1),
            (x1 - 0.12, y, low - 0.25),
            (x1 - 0.12, y0 - 0.17, low - 0.7),
            (x1 - 0.12, y0 - 0.17, 0.1),
        ],
        COPPER.as_("matte").shaded(0.8),
        0.06,
    )
    # two small dormers that air the malt floor
    for u in (5.6, 8.9):
        dormer(b, u, y0, low, over)


def dormer(b: Place, x: float, y0: float, low: float, over: float) -> None:
    """A low hatch in the slates with a louvred front."""
    y = y0 + 1.25
    z = low + (y - (y0 - over)) * PITCH
    half, high = 0.62, 0.72
    back = (high + 0.05) / PITCH
    b.box((x - half, x + half), (y, y + 0.06), (z - 0.05, z + high), like((120, 112, 104)))
    b.face(
        [
            (x - half + 0.08, y - 0.006, z + 0.04),
            (x + half - 0.08, y - 0.006, z + 0.04),
            (x + half - 0.08, y - 0.006, z + high - 0.05),
            (x - half + 0.08, y - 0.006, z + high - 0.05),
        ],
        DARK,
        (0, -1, 0),
    )
    with b.slight(), b.even():
        for k in range(4):
            v = z + 0.08 + 0.15 * k
            b.face(
                [
                    (x - half + 0.08, y - 0.07, v),
                    (x + half - 0.08, y - 0.07, v),
                    (x + half - 0.08, y - 0.012, v + 0.085),
                    (x - half + 0.08, y - 0.012, v + 0.085),
                ],
                like((168, 158, 146)),
                (0, -1, 1),
            )
    for side in (-1, 1):
        u = x + side * half
        b.face(
            [(u, y, z), (u, y, z + high), (u, y + back, z + high)],
            like((120, 112, 104)),
            (side, 0, 0),
        )
    a, c = x - half - 0.12, x + half + 0.12
    b.slope(
        ((a, y - 0.14, z + high - 0.02), (c, y - 0.14, z + high - 0.02)),
        ((a, y + back + 0.5, z + high + 0.26), (c, y + back + 0.5, z + high + 0.26)),
        SLATE.shaded(0.94),
        50.0 + x,
        0.07,
        0.8,
        sag=0.0,
    )


def door(b: Place, x: float) -> tuple:
    """The way in, its two leaves under a light, three steps up."""
    z, wide, high = 0.62, 1.4, 2.45
    b._door_frame((x - wide / 2, x + wide / 2), (z, z + high), TRIM, WASH, 0.2)
    for a, c, seed in ((x - wide / 2, x - 0.01, 3), (x + 0.01, x + wide / 2, 4)):
        with b.moved(0, 0.2, 0):
            b.barn_boards(
                [(a, z), (c, z), (c, z + 1.95), (a, z + 1.95)], PLUM, (), seed, 0.17, 0.08, worn=0.4
            )
            for v in (z + 0.3, z + 1.5):
                b.strap_hinge(a if a < x - 0.5 else c, v, 0.5 if a < x - 0.5 else -0.5, 0.01)
    b.box((x - wide / 2, x + wide / 2), (0.12, 0.22), (z + 1.95, z + 2.05), TRIM)
    b.face(
        [
            (x - wide / 2, 0.21, z + 2.05),
            (x + wide / 2, 0.21, z + 2.05),
            (x + wide / 2, 0.21, z + high),
            (x - wide / 2, 0.21, z + high),
        ],
        Paint((58, 70, 84), "glass"),
        (0, -1, 0),
    )
    b.steps(x, 1.9, z, 1.05, random.Random(3), 3, like((184, 176, 162)))
    return x - wide / 2 - 0.075, x + wide / 2 + 0.075, z, z + high + 0.075


def hatch(b: Place, x: float) -> tuple:
    """The mouth of the cellar, where the potatoes go down: a low arch of brick, dark behind."""
    wide, high, rise = 1.5, 1.75, 0.35
    opening = segmental(x, (0.0, high), wide, rise, n=6)
    hole = (x - wide / 2, x + wide / 2, 0.0, high)
    b.filled(opening, hole, high - rise, WASH)
    middle = Vector((x, 0.8))
    for p, q in zip(opening[1:], [*opening[2:], opening[0]], strict=True):
        way = middle - (Vector(p) + Vector(q)) / 2
        b.face(
            [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0.5, q[1]), (p[0], 0.5, p[1])],
            BRICK.shaded(0.8),
            (way.x, 0, way.y),
        )
    b.face([(u, 0.5, v) for u, v in opening], DARK, (0, -1, 0))
    b.gauged(x, high, wide, rise, BRICK.as_("matte"), 0.3, out=0.05, n=13)
    for side in (-1, 1):
        u = x + side * (wide / 2 + 0.14)
        b.box((u - 0.14, u + 0.14), (-0.06, 0.0), (0.0, high - rise), BRICK)
    return hole


def sign(b: Place, at: tuple[float, float]) -> None:
    """The name on a long board between the two rows of windows."""
    x, z = at[0], 3.66
    wide, high = 6.6, 0.62
    b.box(
        (x - wide / 2, x + wide / 2),
        (-0.17, -0.07),
        (z - high / 2, z + high / 2),
        BOARD,
        0.02,
        BRASS.as_("matte").shaded(0.8),
    )
    b.lettering(
        "VODKA DISTILLERY",
        "right",
        -0.171,
        (x, z),
        0.36,
        LETTERS,
        "clarendon",
        0.88 * wide,
        curves=3,
    )


# The boiler house


def boiler_house(b: Place) -> None:
    x0, x1 = BOILER
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    top = LOW + (BACK - SHY) / 2 * PITCH
    with b.moved(mid, 0, 0), b.on_wall(0, -SHY):
        holes = [sash(b, u, (1.35, 2.85)) for u in (-1.9, 1.75)]
        b.wall([(-half, 0), (half, 0), (half, LOW), (-half, LOW)], WASH, holes, 17.0)
        cornice(b, (-half - 0.1, half), LOW - 0.1, 0.16)
        footing(b, (-half - 0.1, half), 0.9)
    deep = (BACK - SHY) / 2
    with b.moved(0, (SHY + BACK) / 2, 0), b.on_wall(270, -x0):
        b.wall([(-deep, 0), (deep, 0), (deep, LOW), (0, top), (-deep, LOW)], WASH, (), 18.0, 2.0)
    with b.moved(mid, 0, 0), b.on_wall(180, BACK):
        b.wall([(-half, 0), (half, 0), (half, LOW), (-half, LOW)], WASH, (), 19.0, 3.0)
    over, end = 0.34, 0.28
    low, ridge, y = LOW - over * PITCH + 0.12, top + 0.12, (SHY + BACK) / 2
    b.slope(
        ((x0 - end, SHY - over, low), (x1, SHY - over, low)),
        ((x0 - end, y, ridge), (x1, y, ridge)),
        SLATE,
        45.0,
    )
    b.slope(
        ((x1, BACK + over, low), (x0 - end, BACK + over, low)),
        ((x1, y, ridge), (x0 - end, y, ridge)),
        SLATE,
        46.0,
        step=2.0,
    )
    b.ridging((x0 - end, y, ridge + 0.02), (x1, y, ridge + 0.02), RIDGE, 6)
    b.gutter(
        (x0 - end, SHY - over - 0.09, low - 0.05),
        (x1, SHY - over - 0.09, low - 0.05),
        (0, -1, 0),
        COPPER.as_("matte").shaded(0.8),
        0.08,
    )
    stack(b, (-9.6, 4.4), 12.4)


def stack(b: Place, at: tuple[float, float], high: float) -> None:
    """A square chimney, limewashed like the house, drawn in as it rises, under a head of brick."""
    x, y = at
    foot, head = 0.72, 0.5
    old = weathered(31.0, 0.08, 0.05)

    def half(z: float) -> float:
        return foot + (head - foot) * z / high

    for k in range(4):
        with (
            b.moved(x, y, 0, 90 * k),
            b.tinted(lambda p: old(p) * (1.0 - 0.28 * max(0.0, (p.z - high + 3.0) / 3.0))),
        ):
            for c, d in pairwise(cuts(3.5, high - 0.9, 1.5)):
                h0, h1 = half(c), half(d)
                b.face([(-h0, -h0, c), (h0, -h0, c), (h1, -h1, d), (-h1, -h1, d)], WASH, (0, -1, 0))
            for c, d, out in (
                (high - 0.9, high - 0.72, 0.09),
                (high - 0.72, high - 0.3, 0.02),
                (high - 0.3, high - 0.14, 0.11),
                (high - 0.14, high, 0.17),
            ):
                h = head + out
                b.face([(-h, -h, c), (h, -h, c), (h, -h, d), (-h, -h, d)], BRICK, (0, -1, 0))
                b.face([(-h, -h, d), (h, -h, d), (0, 0, d)], BRICK.shaded(0.7), (0, 0, 1))
                b.face([(-h, -h, c), (h, -h, c), (0, 0, c)], BRICK.shaded(0.5), (0, 0, -1))
    b.box((x - 0.3, x + 0.3), (y - 0.3, y + 0.3), (high, high + 0.01), DARK)
    with b.slight():
        for z in (5.6, 7.6, 9.6):
            h = half(z) + 0.012
            b.box((x - h, x + h), (y - h, y + h), (z - 0.05, z + 0.05), IRON_GREY)


# The vapour


def vapour(b: Place) -> None:
    """Off the head of the columns the vapour goes over the roof in a swan's neck of copper, down into the condenser on its stand
    and, as spirit, on into the house."""
    x, y = 2.75, 0.75
    roof = EAVE + 0.12 + (y - SET) * PITCH
    z0 = roof + 0.75
    head = (STILL[0] + STILL[1]) / 2 + 0.9, 0.75
    foot = TALL + (((STILL[1] - STILL[0]) / 2) - 0.9) * FLAT + 0.1
    old = patches(0.6, 0.08, 6.0)
    with b.tinted(old):
        dome = [
            (foot - 0.3, 0.62),
            (foot + 0.35, 0.62),
            (foot + 0.45, 0.68),
            (foot + 0.55, 0.62),
            (foot + 0.95, 0.5),
            (foot + 1.25, 0.3),
            (foot + 1.5, 0.22),
        ]
        b.turned((*head, 0), (*head, 1), dome, COPPER, 18, caps=False)
        neck = [
            (head[0], head[1], foot + 1.4),
            (head[0], head[1], foot + 2.25),
            (head[0] + 0.45, y, foot + 2.85),
            (head[0] + 1.35, y, foot + 2.95),
            (x - 0.35, y, foot + 2.5),
            (x, y, foot + 1.7),
            (x, y, z0 + 2.5),
        ]
        b.pipe(curved(neck, 5), 0.17, COPPER, 12, 0.0)
        tank = [
            (z0, 0.0),
            (z0 + 0.02, 0.42),
            (z0 + 0.2, 0.66),
            (z0 + 0.32, 0.7),
            (z0 + 2.0, 0.7),
            (z0 + 2.1, 0.75),
            (z0 + 2.2, 0.7),
            (z0 + 2.42, 0.44),
            (z0 + 2.55, 0.2),
        ]
        b.turned((x, y, 0), (x, y, 1), tank, COPPER, 20, caps=False)
    for z in (z0 + 0.34, z0 + 1.15, z0 + 1.96):
        b.turned(
            (x, y, 0),
            (x, y, 1),
            [(z - 0.05, 0.7), (z - 0.05, 0.735), (z + 0.05, 0.735), (z + 0.05, 0.7)],
            BRIGHT,
            20,
            caps=False,
        )
    with b.slight():
        for sx in (-1, 1):
            for sy in (-1, 1):
                u, v = x + sx * 0.62, y + sy * 0.62
                b.box(
                    (u - 0.05, u + 0.05),
                    (v - 0.05, v + 0.05),
                    (roof + sy * 0.62 * PITCH - 0.05, z0 + 0.1),
                    IRON_GREY,
                )
        for sy in (-1, 1):
            b.box(
                (x - 0.72, x + 0.72),
                (y + sy * 0.62 - 0.05, y + sy * 0.62 + 0.05),
                (z0 - 0.02, z0 + 0.08),
                IRON_GREY,
            )
        b.pipe(
            [
                (x + 0.6, y - 0.3, z0 + 0.45),
                (x + 1.25, y - 0.3, z0 + 0.45),
                (x + 1.25, y - 0.3, roof - 0.3),
            ],
            0.07,
            BRASS,
            7,
        )
        for t in (0, 90, 180, 270):
            c, s = math.cos(math.radians(t + 20)), math.sin(math.radians(t + 20))
            b.turned(
                (head[0] + 0.66 * c, head[1] + 0.66 * s, foot + 0.45),
                (head[0] + c, head[1] + s, foot + 0.45),
                [(0.0, 0.05), (0.05, 0.05), (0.05, 0.0)],
                BRASS,
                6,
                caps=False,
            )


# The yard


def cask(b: Place, rng: random.Random, r: float = 0.33, long: float = 0.95) -> None:
    """An oak cask lying along y, its bung up."""
    rows = [(0.0, 0.8), (0.22, 0.95), (0.5, 1.0), (0.78, 0.95), (1.0, 0.8)]
    wood = CASK.varied(rng, 0.14)
    a, c = (0, -long / 2, r), (0, long / 2, r)
    with b.tinted(patches(0.25, 0.12, rng.uniform(0, 50))):
        b.turned(a, c, [(t * long, w * r) for t, w in rows], wood, 12, caps=False)
    for t in (0.07, 0.28, 0.72, 0.93):
        w = r * (0.8 + 0.2 * math.sin(math.pi * t)) + 0.006
        b.turned(
            a,
            c,
            [(t * long - 0.028, w), (t * long + 0.028, w)],
            IRON_GREY.as_("matte").shaded(0.8),
            12,
            caps=False,
        )
    for end, way in ((a, -1), (c, 1)):
        spot = Vector(end) + Vector((0, way * -0.03, 0))
        b.turned(
            spot,
            spot + Vector((0, way, 0)),
            [(0.0, 0.8 * r), (0.0, 0.0)],
            wood.shaded(1.15),
            12,
            caps=False,
        )


def carboy(b: Place, rng: random.Random) -> None:
    """A great glass bottle of spirit in its wicker jacket, corked."""
    r = 0.27
    b.turned(
        (0, 0, 0),
        (0, 0, 1),
        [(0.0, 0.0), (0.0, 0.8 * r), (0.12, r), (0.34, r), (0.4, 0.92 * r)],
        WICKER.varied(rng, 0.12),
        9,
        caps=False,
    )
    with b.soft():
        b.turned(
            (0, 0, 0),
            (0, 0, 1),
            [(0.4, 0.9 * r), (0.52, 0.66 * r), (0.6, 0.3 * r), (0.72, 0.24 * r)],
            CLEAR.varied(rng, 0.08),
            9,
            caps=False,
        )
    b.turned(
        (0, 0, 0),
        (0, 0, 1),
        [(0.71, 0.29 * r), (0.76, 0.29 * r), (0.76, 0.0)],
        CASK.shaded(1.2),
        7,
        caps=False,
    )
    for side in (-1, 1):
        with b.fine():
            b.pipe(
                [
                    (side * r, -0.07, 0.33),
                    (side * (r + 0.07), -0.07, 0.38),
                    (side * (r + 0.07), 0.07, 0.38),
                    (side * r, 0.07, 0.33),
                ],
                0.017,
                WICKER.shaded(0.7),
                4,
                0,
            )


def bottles(b: Place, rng: random.Random) -> None:
    """A slatted crate of clear bottles, their necks up."""
    x, y = 0.42, 0.28
    b.box((-x, x), (-y, y), (0.0, 0.05), GREY_TIMBER)
    for turn, long, deep in ((0, x, y), (90, y, x), (180, x, y), (270, y, x)):
        with b.on_wall(turn, deep):
            for k in range(2):
                b.box(
                    (-long, long),
                    (0.0, 0.02),
                    (0.03 + 0.12 * k, 0.12 + 0.12 * k),
                    TIMBER.varied(rng, 0.12).shaded(1.3),
                )
    with b.slight():
        for i in range(6):
            for k in range(4):
                u, v = -x + 2 * x * (i + 0.5) / 6, -y + 2 * y * (k + 0.5) / 4
                b.turned(
                    (u, v, 0),
                    (u, v, 1),
                    [(0.06, 0.05), (0.25, 0.05), (0.31, 0.02), (0.38, 0.02), (0.38, 0.0)],
                    CLEAR.varied(rng, 0.12),
                    5,
                    caps=False,
                )


def yard(b: Place) -> None:
    rng = random.Random(41)
    with b.moved(7.9, -5.1, 0, 180):
        b.wagon(SPUDS, SPUD, 5)
    # the heap before the cellar's mouth
    x = (HOUSE[0] + HOUSE[1]) / 2 + 4.0
    b.heap((x, SET - 1.05, 0), (1.55, 1.25), 0.95, SPUDS, 9, rings=5, sides=16, rough=0.1, flat=0.1)
    spots = []
    for _ in range(46):
        t, r = rng.uniform(0, math.tau), rng.uniform(0.85, 1.35)
        spots.append(
            (
                x + 1.5 * r * math.cos(t),
                SET - 1.05 + 1.15 * r * math.sin(t) * (1 if math.sin(t) < 0 else 0.4),
                0.04,
            )
        )
    b.clods(spots, (0.045, 0.07), SPUD, rng)
    # casks on their skids, two rows and one on top
    for v in (-3.35, -4.75):
        for y in (v - 0.3, v + 0.3):
            b.box((-11.3, -7.1), (y - 0.06, y + 0.06), (0.0, 0.12), GREY_TIMBER)
        for k in range(6):
            with b.moved(-10.95 + 0.7 * k, v, 0.12, rng.uniform(-3, 3)):
                cask(b, rng)
        if v > -4:
            for k in range(5):
                with b.moved(-10.6 + 0.7 * k, v, 0.12 + 0.575, rng.uniform(-3, 3)):
                    cask(b, rng)
            for k in range(4):
                with b.moved(-10.25 + 0.7 * k, v, 0.12 + 1.15, rng.uniform(-3, 3)):
                    cask(b, rng)
    # carboys and crates of bottles by the door
    for row in range(2):
        for k in range(6):
            with b.moved(-4.75 + 0.66 * k + 0.2 * row, -4.0 - 0.62 * row, 0, rng.uniform(0, 90)):
                carboy(b, rng)
    for u, v, z in ((0.2, -4.25, 0), (1.15, -4.2, 0), (0.25, -4.2, 0.36), (0.7, -5.0, 0)):
        with b.moved(u, v, z, rng.uniform(-6, 6)):
            bottles(b, rng)
    people(b, x)


def fork(b: Place, a: Vector, c: Vector) -> None:
    """A broad fork for potatoes, from its handle to its tines."""
    way = (c - a).normalized()
    b.tube(a, c, 0.018, TIMBER.shaded(1.3), 5)
    side = way.cross(Vector((0, 0, 1))).normalized()
    for k in range(-2, 3):
        b.tube(
            c + side * 0.06 * k, c + side * 0.06 * k + way * 0.34, 0.012, IRON_GREY.shaded(1.3), 4
        )
    b.tube(c - side * 0.13, c + side * 0.13, 0.014, IRON_GREY, 4)


def people(b: Place, x: float) -> None:
    hand = Look(
        like((206, 192, 164)),
        "straw",
        STRAW,
        trim=SKIN,
        skin=SKIN,
        hair=BROWN_HAIR,
        legs=like((96, 84, 72)),
    )
    with b.somebody(x - 1.9, SET - 2.2, 42):
        b.worker(hand, ((0.55, -0.16, 0.86), (0.26, 0.2, 0.92)), 28, 0.22, 0, 6)
        fork(b, Vector((0.05, 0.34, 0.98)), Vector((1.0, -0.42, 0.62)))
    master = Look(
        like((92, 84, 96)),
        "cap",
        like((70, 60, 74)),
        skin=SKIN,
        hair=GREY_HAIR,
        beard=True,
        legs=like((84, 80, 78)),
    )
    with b.somebody(-0.9, -5.4, 62):
        b.worker(master, ((0.3, -0.16, 1.22), (0.18, 0.2, 0.96)), 0, 0.03, 12, 4)
        b.tube((0.33, -0.17, 1.26), (0.33, -0.17, 1.44), 0.03, CLEAR, 6)
    cooper = hand._replace(coat=like((132, 116, 94)), hat="cap", hat_paint=like((84, 74, 64)))
    with b.somebody(-6.5, -4.4, 172):
        b.worker(cooper, ((0.5, -0.2, 0.8), (0.5, 0.2, 0.8)), 20, 0.16, 0, 8)


def ground(b: Place) -> None:
    """Setts before the doors, their joints full of earth towards the edges, and earth trodden bare round them."""
    busy = [[(-10.5, -4.0), (-4, -4.2), (3, -4.4), (10.8, -4.6)]]

    def paved(u: float, v: float) -> float:
        return 1.15 - max(0.0, off_box(u, v, (-6.2, 11.2), (-5.9, 1.0), 1.0)) / 0.9

    def bare(u: float, v: float) -> float:
        path = off_line(u, v, busy[0])
        walls = min(
            off_box(u, v, STILL, (FRONT, BACK)),
            off_box(u, v, HOUSE, (SET, BACK)),
            off_box(u, v, BOILER, (SHY, BACK)),
        )
        return max(1.1 - max(0.0, path - 1.6) / 1.9, 0.8 - walls / 1.3)

    b.lay(bare, (-13.4, 13.4), (-8.0, 7.6), EARTH, 7, 0.8)
    b.lay(paved, (-8, 13), (-7.6, 0.6), SETTS, 8, 0.8, 0.046, wander=0.5)
