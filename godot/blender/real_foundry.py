"""The iron foundry, after the one at Blists Hill in Ironbridge, Shropshire, in metres: a casting hall of brick with cast-iron windows
under a slate roof and a louvred ridge, its cupola furnace standing outside at the gable, fed from a platform on iron columns, and
before it what goes in, pigs of iron, coke and sand, and what comes out, stoves and pots.

The hall runs along x with its great door to the front, -y; the furnace is at its right end and the pattern store at its left.
"""

import math
import random
from itertools import pairwise

from building_kit import cuts
from mathutils import Vector, noise
from real_kit import (
    DARK,
    GREY_TIMBER,
    IRON_GREY,
    SKIN,
    SOOTY,
    TIMBER,
    Place,
    both,
    like,
    off_box,
    off_line,
    weathered,
)
from town_kit import segmental
from train_kit import Paint, patches
from train_people import BROWN_HAIR, DARK_HAIR, Look

BRICK = like((160, 104, 82), "brick")
BLUE_BRICK = like((92, 78, 80), "brick")
RUBBED = like((178, 112, 84))
LIME = like((226, 218, 202), "brick")
SLATE = like((98, 104, 116), "slates")
RIDGE = like((92, 88, 90))
CREAM = like((222, 212, 190))
STONE = like((186, 178, 162))
LOUVRE = like((112, 92, 76))
DOOR = like((88, 104, 124))
"""A touch of the blue that rare goods, such as castings, have everywhere in the game."""
RUST = like((98, 84, 78))
PLATE = like((112, 92, 82), "sheet")
SCALE = like((92, 86, 86), "sheet")
CAST = like((62, 62, 66), "iron")
BLACKED = Paint((40, 40, 44), "gloss")
PIG = like((120, 104, 98))
COKE = like((70, 70, 74), "coal")
SAND = like((204, 164, 112), "sand")
BURNT = like((96, 82, 72), "cinders")
ASH = like((108, 102, 96), "sand")
LETTERS = like((232, 226, 210))
BOARD = like((46, 48, 50))
HOT = Paint((255, 206, 92), "glow")
WARM = Paint((240, 122, 34), "glow")

X0, X1, Y0, Y1 = -14.0, 10.0, -1.0, 9.6
EAVE, PITCH = 6.4, 0.80
MID = (Y0 + Y1) / 2
RIDGE_Z = EAVE + (MID - Y0) * PITCH
BAY = 4.0
FURNACE = 14.3, 3.4
FLOOR = 5.5
"""How high the platform lies from which the furnace is charged."""


def foundry() -> None:
    b = Place(turns=True)
    hall(b)
    store(b)
    platform(b)
    cupola(b)
    pouring(b)
    yard(b)
    ground(b)
    b.drop_far_sides()
    b.save("foundry")


# The casting hall


def hall(b: Place) -> None:
    long = X1 - X0
    middle = (X0 + X1) / 2
    with b.moved(middle, 0, 0), b.on_wall(0, -Y0):
        holes = []
        for k in range(6):
            x = -long / 2 + BAY * (k + 0.5)
            if k == 3:
                holes.append(great_door(b, x))
                continue
            holes.append(
                b.iron_window(
                    x, (1.3, 4.42), 2.1, 0.32, BRICK, CREAM, 40 + k, (5, 7), warm=0.12, sill=STONE, head=RUBBED
                )
            )  # fmt: skip
        b.wall(
            [(-long / 2, 0), (long / 2, 0), (long / 2, EAVE), (-long / 2, EAVE)], BRICK, holes, 3.0
        )
        for k in range(7):
            x = -long / 2 + BAY * k
            x = min(max(x, -long / 2 + 0.28), long / 2 - 0.28)
            b.pier((x - 0.28, x + 0.28), (0.0, EAVE - 0.42), BRICK, 0.14, 5.0 + k)
        door = holes[3]
        for ends in ((-long / 2 - 0.05, door[0] - 0.05), (door[1] + 0.05, long / 2 + 0.05)):
            plinth(b, ends)
        corbels(b, (-long / 2, long / 2), EAVE)
        name_board(b, (-7.3, 5.27), (9.4, 0.66))
    for turn, at, seed in ((90, X1, 11.0), (270, -X0, 12.0)):
        with b.moved(0, MID, 0), b.on_wall(turn, at):
            gable(b, seed, turn == 90)
    with b.moved(middle, 0, 0), b.on_wall(180, Y1):
        b.wall(
            [(-long / 2, 0), (long / 2, 0), (long / 2, EAVE), (-long / 2, EAVE)],
            BRICK,
            (),
            4.0,
            3.0,
        )
    roof(b)


def plinth(b: Place, x: tuple[float, float], high: float = 0.62) -> None:
    """The foot of a wall in hard blue brick under a sloping course."""
    with b.tinted(weathered(8.0, 0.08)):
        for u, v in pairwise(cuts(*x, 1.3)):
            b.face(
                [(u, -0.09, 0), (v, -0.09, 0), (v, -0.09, high - 0.08), (u, -0.09, high - 0.08)],
                BLUE_BRICK,
                (0, -1, 0),
            )
            b.face(
                [(u, -0.09, high - 0.08), (v, -0.09, high - 0.08), (v, 0, high), (u, 0, high)],
                BLUE_BRICK.shaded(1.25),
                (0, -1, 1),
            )
    for u, way in zip(x, (-1, 1), strict=True):
        b.face(
            [(u, -0.09, 0), (u, 0, 0), (u, 0, high), (u, -0.09, high - 0.08)],
            BLUE_BRICK,
            (way, 0, 0),
        )


def name_board(b: Place, at: tuple[float, float], size: tuple[float, float]) -> None:
    """What is made here, in cream on a long black board under the eaves."""
    (x, z), (wide, high) = at, size
    b.box(
        (x - wide / 2, x + wide / 2),
        (-0.24, -0.15),
        (z - high / 2, z + high / 2),
        BOARD,
        0.02,
        BOARD.shaded(1.5),
    )
    b.lettering(
        "IRON FOUNDRY", "right", -0.241, (x, z), 0.42, LETTERS, "block", 0.78 * wide, curves=3
    )


def corbels(b: Place, x: tuple[float, float], top: float) -> None:
    """Courses stepping out under the eaves."""
    for z0, z1, out in ((top - 0.3, top - 0.16, 0.07), (top - 0.16, top, 0.14)):
        b.box(x, (-out, 0.0), (z0, z1), BRICK.shaded(1.06))


def gable(b: Place, seed: float, right: bool) -> None:
    half = (Y1 - Y0) / 2
    outline = [(-half, 0), (half, 0), (half, EAVE), (0, RIDGE_Z), (-half, EAVE)]
    holes = [
        b.iron_window(u, (1.55, 4.75), 1.9, 0.3, BRICK, CREAM, int(seed) + k, (4, 7), warm=0.1, sill=STONE, head=RUBBED)
        for k, u in enumerate((-2.6, 2.6))
    ]  # fmt: skip
    b.wall(outline, BRICK, holes, seed)
    # a round opening under the ridge with iron louvres in it
    r, z = 0.72, 7.75
    b.turned(
        (0, 0.02, z),
        (0, -1, z),
        [(0.0, r + 0.26), (0.07, r + 0.26), (0.07, r), (-0.12, r)],
        RUBBED,
        20,
        caps=False,
    )
    b.face(
        [
            (r * math.cos(t), -0.01, z + r * math.sin(t))
            for t in (math.tau * k / 20 for k in range(20))
        ],
        DARK,
        (0, -1, 0),
    )
    with b.slight(), b.even():
        for k in range(6):
            v = z - r + 0.12 + 0.24 * k
            wide = math.sqrt(max(0.0, r * r - (v + 0.05 - z) ** 2))
            b.face(
                [
                    (-wide, -0.07, v),
                    (wide, -0.07, v),
                    (wide, 0.0, v + 0.16),
                    (-wide, 0.0, v + 0.16),
                ],
                LOUVRE,
                (0, -1, 1),
            )
    for ends in ((-half - 0.05, half + 0.05),):
        plinth(b, ends)
    # iron ties through the wall, with their round plates
    for u in (-half + 0.9, half - 0.9):
        b.turned(
            (u, 0, EAVE - 0.55),
            (u, -1, EAVE - 0.55),
            [(0.0, 0.24), (0.05, 0.22), (0.05, 0.0)],
            CAST,
            10,
        )


def great_door(b: Place, x: float) -> tuple[float, float, float, float]:
    """The hall's door, tall enough for a crane's load, its two leaves standing open on the light inside."""
    wide, high, rise = 3.2, 4.7, 0.46
    opening = segmental(x, (0.0, high), wide, rise, n=8)
    hole = (x - wide / 2, x + wide / 2, 0.0, high)
    b.filled(opening, hole, high - rise, BRICK)
    middle = Vector((x, 2.0))
    for p, q in zip(opening[1:], [*opening[2:], opening[0]], strict=True):
        way = middle - (Vector(p) + Vector(q)) / 2
        b.face(
            [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0.36, q[1]), (p[0], 0.36, p[1])],
            BRICK.shaded(0.8),
            (way.x, 0, way.y),
        )
    b.gauged(x, high, wide, rise, RUBBED, 0.42, STONE, 0.03, 17)
    for side, lean in ((-1, 104), (1, 112)):
        with b.moved(x + side * (wide / 2 + 0.03), -0.06, 0, side * lean):
            run = (0.0, wide / 2) if side < 0 else (-wide / 2, 0.0)
            for turn in (0, 180):
                leaf = run if turn == 0 else (-run[1], -run[0])
                with b.moved(turn=turn), b.moved(0, -0.035):
                    b.barn_boards(
                        [
                            (leaf[0], 0.08),
                            (leaf[1], 0.08),
                            (leaf[1], high - 0.5),
                            (leaf[0], high - 0.5),
                        ],
                        DOOR,
                        (),
                        7 + side,
                        0.2,
                        0.08,
                        worn=0.9,
                    )
                    for v in (0.42, 2.2, 3.85):
                        b.lath(
                            (leaf[0] + 0.02, v),
                            (leaf[1] - 0.02, v),
                            0.2,
                            0.05,
                            DOOR.shaded(0.86),
                            0.0,
                            v,
                        )
                    b.lath(
                        (leaf[0] + 0.1, 0.55),
                        (leaf[1] - 0.1, 2.08),
                        0.17,
                        0.045,
                        DOOR.shaded(0.9),
                        0.0,
                        2.0,
                    )
                    b.lath(
                        (leaf[0] + 0.1, 2.33),
                        (leaf[1] - 0.1, 3.72),
                        0.17,
                        0.045,
                        DOOR.shaded(0.9),
                        0.0,
                        3.0,
                    )
            for u in run:
                b.box((u - 0.01, u + 0.01), (-0.035, 0.035), (0.08, high - 0.5), DOOR.shaded(0.7))
            b.box(run, (-0.035, 0.035), (high - 0.52, high - 0.5), DOOR.shaded(1.1))
    b.box((x - wide / 2 - 0.1, x + wide / 2 + 0.1), (-0.3, 0.4), (-0.1, 0.05), STONE.shaded(0.8))
    return hole


def roof(b: Place) -> None:
    """Slates, sooty towards the ridge, where the smoke of the pouring goes out through the louvres, with panes of glass let in."""
    over, end = 0.42, 0.28
    low = EAVE - over * PITCH + 0.12
    top = RIDGE_Z + 0.12
    old = weathered(21.0, 0.14, 0.08, 2.2)

    def soot(p: Vector) -> float:
        up = max(0.0, min(1.0, (p.z - EAVE) / (RIDGE_Z - EAVE)))
        near = max(0.0, 1.0 - abs(p.x + 2.0) / 9.5)
        return 1.0 - 0.34 * up * up * near

    aged = both(old, soot)
    b.slope(
        ((X0 - end, Y0 - over, low), (X1 + end, Y0 - over, low)),
        ((X0 - end, MID, top), (X1 + end, MID, top)),
        SLATE,
        21.0,
        old=aged,
    )
    b.slope(
        ((X1 + end, Y1 + over, low), (X0 - end, Y1 + over, low)),
        ((X1 + end, MID, top), (X0 - end, MID, top)),
        SLATE,
        22.0,
        old=aged,
        step=2.0,
    )
    for ends in ((X0 - end, -9.4), (5.4, X1 + end)):
        b.ridging((ends[0], MID, top + 0.02), (ends[1], MID, top + 0.02), RIDGE, 5)
    glazing(b, low)
    louvres(b, (-9.0, 5.0), top)
    for y, way in ((Y0 - over - 0.09, -1), (Y1 + over + 0.09, 1)):
        b.gutter((X0 - end, y, low - 0.05), (X1 + end, y, low - 0.05), (0, way, 0), CAST, 0.1)
    for x in (X0 + 0.55, -2.05, 2.05, X1 - 0.55):
        line = [
            (x, Y0 - over - 0.08, low - 0.1),
            (x, Y0 - over - 0.08, low - 0.2),
            (x, Y0 - 0.22, low - 0.75),
            (x, Y0 - 0.22, 0.05),
        ]
        b.downpipe(line, CAST, 0.07)


def fire(x: float, up: float, rng: random.Random) -> Paint:
    """A pane over the casting floor: bright with the iron poured under it and, further along, more and more of the sky in it."""
    heat = 1.12 - abs(x + 1.2) / 7.4 - 0.14 * abs(up - 0.4) + rng.uniform(-0.05, 0.05)
    if heat > 0.44:
        return Paint(
            _between(((240, 122, 34), (248, 160, 60), (255, 206, 92)), (heat - 0.44) / 0.6), "glow"
        )
    glass = Paint((66, 78, 88), "glass").shaded(rng.choice((0.85, 0.95, 1.0, 1.1, 1.25)))
    return glass.towards(Paint((226, 128, 52), "glass"), max(0.0, min(0.9, (heat + 0.2) / 0.64)))


def _between(ramp: tuple, share: float) -> tuple[float, ...]:
    at = max(0.0, min(0.999, share)) * (len(ramp) - 1)
    k = int(at)
    return tuple(p + (q - p) * (at - k) for p, q in zip(ramp[k], ramp[k + 1], strict=True))


def glazing(b: Place, low: float) -> None:
    """Two long strips of glass in the front slope, whose panes glow with the pouring below."""
    rng = random.Random(9)
    v0, v1, wide = 2.05, 4.75, 0.62
    for x0, many in ((-12.6, 15), (-1.6, 16)):
        long = many * wide
        with b.on_slope((x0 + long / 2, Y0 - 0.42, low - 0.02), 0.0, PITCH):
            half = long / 2
            for c, d in ((v0 - 0.1, v0), (v1, v1 + 0.1)):
                b.box((-half - 0.08, half + 0.08), (c, d), (0.0, 0.1), IRON_GREY.shaded(1.2))
            for i in range(many):
                a, e = -half + wide * i, -half + wide * (i + 1)
                for k in range(3):
                    c, d = v0 + (v1 - v0) * k / 3, v0 + (v1 - v0) * (k + 1) / 3 + 0.05 * (k < 2)
                    up = 0.05 + 0.012 * (3 - k)
                    lean = rng.uniform(-0.006, 0.006)
                    ring = [
                        (a, c, up),
                        (e, c, up + lean),
                        (e, d, up - 0.012 + lean),
                        (a, d, up - 0.012),
                    ]
                    b.face(ring, fire(x0 + wide * (i + 0.5), (k + 0.5) / 3, rng), (0, 0, 1))
            with b.slight(), b.even():
                for i in range(many + 1):
                    a = -half + wide * i
                    b.box((a - 0.026, a + 0.026), (v0, v1), (0.03, 0.115), IRON_GREY.shaded(1.35))


def louvres(b: Place, x: tuple[float, float], base: float) -> None:
    """The long lantern on the ridge that lets the smoke out between its slats."""
    half, high, rise = 1.15, 1.25, 0.75
    foot = base - half * PITCH - 0.1
    for turn, long, deep in (
        (0, (x[1] - x[0]) / 2, half),
        (180, (x[1] - x[0]) / 2, half),
        (90, half, (x[1] - x[0]) / 2),
        (270, half, (x[1] - x[0]) / 2),
    ):
        with b.moved((x[0] + x[1]) / 2, MID, 0), b.on_wall(turn, deep):
            top = base + high
            if turn in (0, 180):
                rng = random.Random(4)
                for u, v in pairwise(cuts(-long, long, 0.9)):
                    heat = max(
                        0.0, 1.0 - abs((u + v) / 2 + (x[0] + x[1]) / 2 + 1.2) / 5.5
                    ) + rng.uniform(-0.2, 0.1)
                    inside = (
                        Paint((222, 104, 40), "glow")
                        if heat > 0.55
                        else Paint((132, 40, 16), "glow")
                        if heat > 0.25
                        else DARK
                    )
                    b.face(
                        [(u, 0.05, foot), (v, 0.05, foot), (v, 0.05, top), (u, 0.05, top)],
                        inside,
                        (0, -1, 0),
                    )
                n = 6
                low = foot + 0.3
                with b.slight(), b.tinted(patches(1.2, 0.12, 3.0 + turn)):
                    for k in range(n):
                        z0 = low + (top - low) * k / n
                        for u, v in pairwise(cuts(-long, long, 1.75)):
                            b.face(
                                [
                                    (u, -0.09, z0),
                                    (v, -0.09, z0),
                                    (v, 0.02, z0 + 0.12),
                                    (u, 0.02, z0 + 0.12),
                                ],
                                LOUVRE,
                                (0, -1, 0.8),
                            )
                            b.face(
                                [
                                    (u, -0.09, z0 - 0.03),
                                    (v, -0.09, z0 - 0.03),
                                    (v, -0.09, z0),
                                    (u, -0.09, z0),
                                ],
                                LOUVRE.shaded(1.1),
                                (0, -1, 0),
                            )
                    for k in range(round(2 * long / 1.75) + 1):
                        u = -long + 1.75 * k
                        b.box((u - 0.06, u + 0.06), (-0.12, 0.04), (foot, top), LOUVRE.shaded(0.9))
                b.box((-long, long), (-0.12, 0.05), (foot, foot + 0.3), LOUVRE.shaded(0.8))
            else:
                outline = [
                    (-half, base - 0.1 - half * PITCH),
                    (half, base - 0.1 - half * PITCH),
                    (half, top),
                    (0, top + rise),
                    (-half, top),
                ]
                with b.moved(0, -0.03):
                    b.upright_boards(outline, LOUVRE, (), 5, 0.24, 0.1)
    over = 0.24
    for way, seed in ((-1, 31.0), (1, 32.0)):
        ends = [
            (x[0] - 0.22, MID + way * (half + over), base + high - over * rise / half + 0.06),
            (x[1] + 0.22, MID + way * (half + over), base + high - over * rise / half + 0.06),
        ]
        ridge = [
            (x[0] - 0.22, MID, base + high + rise + 0.06),
            (x[1] + 0.22, MID, base + high + rise + 0.06),
        ]
        if way > 0:
            ends, ridge = ends[::-1], ridge[::-1]
        b.slope(tuple(ends), tuple(ridge), SLATE.shaded(0.86), seed, 0.09, sag=0.02)
    b.ridging(
        (x[0] - 0.22, MID, base + high + rise + 0.07),
        (x[1] + 0.22, MID, base + high + rise + 0.07),
        RIDGE.shaded(0.85),
        6,
        0.12,
    )


# The pattern store


def store(b: Place) -> None:
    """Where the wooden patterns are kept: a low limewashed building with its gable to the front."""
    x0, x1, y0, y1 = -21.2, X0, 1.4, 9.2
    eave, pitch = 3.9, 0.86
    mid = (x0 + x1) / 2
    half = (x1 - x0) / 2
    top = eave + half * pitch
    with b.moved(mid, 0, 0), b.on_wall(0, -y0):
        holes = [
            b.sash_window(-1.95, 1.05, 1.0, 1.7, random.Random(4), casing=0.0, proud=0.0, deep=0.12, bars=(1, 1), apron=False),
            b.sash_window(1.95, 1.05, 1.0, 1.7, random.Random(5), casing=0.0, proud=0.0, deep=0.12, bars=(1, 1), apron=False),
            b.plank_door(0.0, 0.12, 1.15, 2.25, DOOR, DOOR.shaded(0.8), random.Random(6), LIME),
        ]  # fmt: skip
        b.wall([(-half, 0), (half, 0), (half, eave), (0, top), (-half, eave)], LIME, holes, 14.0)
        for u in (-1.95, 0.0, 1.95):
            b.gauged(u, 2.85 if u else 2.52, 1.2, 0.12, RUBBED, 0.26, out=0.012, n=9)
        b.box((-0.75, 0.75), (-0.32, 0.0), (0.0, 0.12), STONE)
        loft(b, eave)
        plinth(b, (-half - 0.05, half + 0.05), 0.4)
    deep = (y1 - y0) / 2
    for turn, at, seed in ((270, -x0, 15.0),):
        with b.moved(0, (y0 + y1) / 2, 0), b.on_wall(turn, at):
            holes = [
                b.sash_window(u, 1.05, 1.0, 1.7, random.Random(20 + k), casing=0.0, proud=0.0, deep=0.12, bars=(1, 1), apron=False)
                for k, u in enumerate((-2.2, 2.2))
            ]  # fmt: skip
            b.wall([(-deep, 0), (deep, 0), (deep, eave), (-deep, eave)], LIME, holes, seed)
            for u in (-2.2, 2.2):
                b.gauged(u, 2.85, 1.2, 0.12, RUBBED, 0.26, out=0.012, n=9)
            plinth(b, (-deep - 0.05, deep + 0.05), 0.4)
    with b.moved(mid, 0, 0), b.on_wall(180, y1):
        b.wall([(-half, 0), (half, 0), (half, eave), (0, top), (-half, eave)], LIME, (), 16.0, 3.0)
    over, end = 0.32, 0.25
    low = eave - over * pitch + 0.1
    b.slope(
        ((x0 - over, y1 + end, low), (x0 - over, y0 - end, low)),
        ((mid, y1 + end, top + 0.1), (mid, y0 - end, top + 0.1)),
        SLATE,
        23.0,
    )
    b.slope(
        ((x1, y0 - end, low + 0.26), (x1, y1 + end, low + 0.26)),
        ((mid, y0 - end, top + 0.1), (mid, y1 + end, top + 0.1)),
        SLATE,
        24.0,
    )
    b.ridging((mid, y0 - end, top + 0.12), (mid, y1 + end, top + 0.12), RIDGE, 7)
    b.gutter(
        (x0 - over - 0.08, y1 + end, low - 0.05),
        (x0 - over - 0.08, y0 - end, low - 0.05),
        (-1, 0, 0),
        CAST,
        0.08,
    )
    b.brick_stack(
        (mid - 0.32, mid + 0.32),
        (7.2, 7.84),
        (top - 0.7, top + 1.1),
        61,
        1,
        Paint((150, 78, 52), "matte"),
    )


def loft(b: Place, eave: float) -> None:
    """A loading door up in the gable under its beam and pulley."""
    z0, z1 = eave + 0.15, eave + 1.75
    b.box((-0.62, 0.62), (-0.03, 0.02), (z0, z1), DOOR.shaded(0.75))
    with b.moved(0, -0.034):
        for a, c in ((-0.56, -0.01), (0.01, 0.56)):
            b.barn_boards(
                [(a, z0 + 0.05), (c, z0 + 0.05), (c, z1 - 0.05), (a, z1 - 0.05)],
                DOOR,
                (),
                9,
                0.18,
                0.08,
            )
    b.box((-0.09, 0.09), (-1.0, 0.0), (z1 + 0.12, z1 + 0.32), TIMBER)
    with b.slight():
        b.turned(
            (-0.05, -0.85, z1 + 0.02), (1, -0.85, z1 + 0.02), [(0.0, 0.12), (0.1, 0.12)], CAST, 10
        )
        b.tube((0.0, -0.96, z1), (0.0, -0.96, z1 - 0.9), 0.018, GREY_TIMBER, 5)


# The furnace


def platform(b: Place) -> None:
    """The floor from which iron, coke and limestone are shovelled into the furnace: planks on iron beams and columns."""
    x0, x1, y0, y1 = X1 + 0.15, 18.7, 0.3, 8.4
    for x in (x0 + 0.5, 14.4, x1 - 0.4):
        for y in (y0 + 0.35, y1 - 0.4):
            shape = [
                (0.0, 0.26),
                (0.12, 0.26),
                (0.16, 0.15),
                (0.4, 0.13),
                (FLOOR - 0.85, 0.115),
                (FLOOR - 0.72, 0.15),
                (FLOOR - 0.6, 0.24),
                (FLOOR - 0.5, 0.24),
            ]
            b.turned((x, y, 0), (x, y, 1), shape, CAST, 10)
    for y in (y0 + 0.35, (y0 + y1) / 2, y1 - 0.4):
        i_beam(b, (x0, y, FLOOR - 0.34), (x1, y, FLOOR - 0.34), 0.32)
    for x in cuts(x0 + 0.1, x1 - 0.1, 1.2):
        with b.slight():
            b.box((x - 0.05, x + 0.05), (y0, y1), (FLOOR - 0.18, FLOOR - 0.06), IRON_GREY)
    rng = random.Random(12)
    fx, fy = FURNACE
    for k in range(round((y1 - y0) / 0.27)):
        a = y0 + 0.27 * k
        board = GREY_TIMBER.varied(rng, 0.16)
        runs = [(x0, x1)]
        if abs(a + 0.135 - fy) < 1.0:
            runs = [(x0, fx - 1.0), (fx + 1.0, x1)]
        for u, v in runs:
            b.box((u, v), (a + 0.008, a + 0.262), (FLOOR - 0.06, FLOOR), board)
    for a, c in (
        ((x0, y0), (x1, y0)),
        ((x1, y0), (x1, 5.9)),
        ((x1, 7.2), (x1, y1)),
        ((x1, y1), (x0, y1)),
    ):
        railing(b, a, c, FLOOR)
    for k in range(5):
        b.box(
            (x1, x1 + 1.15),
            (5.9 + 0.26 * k, 6.15 + 0.26 * k),
            (FLOOR - 0.06, FLOOR),
            GREY_TIMBER.varied(rng, 0.14),
        )
    b.box((x1 + 1.02, x1 + 1.12), (5.95, 6.05), (0.0, FLOOR - 0.06), CAST)
    b.box((x1 + 1.02, x1 + 1.12), (7.05, 7.15), (0.0, FLOOR - 0.06), CAST)
    railing(b, (x1 + 1.1, 5.95), (x1 + 1.1, 7.15), FLOOR)
    railing(b, (x1 + 1.1, 7.15), (x1, 7.15), FLOOR)
    stair(b, (x1 + 0.12, x1 + 1.06), (0.4, 5.92), FLOOR)
    # what lies ready to be charged
    with b.moved(16.7, 6.5, FLOOR):
        b.heap((0, 0, 0), (1.15, 0.95), 0.62, COKE, 3, rings=4, sides=14)
        clods = random.Random(4)
        b.clods(
            [(clods.uniform(-1.2, 1.2), clods.uniform(-1.0, 1.0), 0.05) for _ in range(16)],
            (0.05, 0.1),
            Paint((58, 58, 62), "matte"),
            clods,
        )
    with b.moved(12.0, 6.9, FLOOR):
        pigs(b, 3, 3, 5)
    with b.moved(12.3, 1.9, FLOOR, 24):
        barrow(b, COKE)
    man = Look(
        like((112, 118, 130)),
        "cap",
        like((70, 66, 64)),
        trim=SKIN,
        skin=SKIN,
        legs=like((92, 82, 72)),
    )
    with b.somebody(12.95, 3.9, -12, FLOOR):
        b.worker(man, ((0.52, -0.18, 1.0), (0.3, 0.16, 0.86)), 22, 0.18, 0, 8)
        shovel(b, Vector((0.14, 0.3, 0.72)), Vector((0.86, -0.36, 1.18)))


def i_beam(b: Place, a: tuple, c: tuple, high: float) -> None:
    """A rolled beam lying from a to c, its top at their height plus half its own."""
    p, q = Vector(a), Vector(c)
    along = (q - p).normalized()
    side = Vector((0, 0, 1)).cross(along) * 0.09
    up = Vector((0, 0, high / 2))
    for s in (-1, 1):
        for z0, z1 in ((-1.0, -0.86), (0.86, 1.0)):
            ring = [
                p + side * s + up * z0,
                q + side * s + up * z0,
                q + side * s + up * z1,
                p + side * s + up * z1,
            ]
            b.face(ring, IRON_GREY, side * s)
        ring = [
            p + side * 0.12 * s - up * 0.86,
            q + side * 0.12 * s - up * 0.86,
            q + side * 0.12 * s + up * 0.86,
            p + side * 0.12 * s + up * 0.86,
        ]
        b.face(ring, IRON_GREY.shaded(0.8), side * s)
        ledge = [p + side * s - up * 0.86, q + side * s - up * 0.86, q - up * 0.86, p - up * 0.86]
        b.face(ledge, IRON_GREY.shaded(1.1), (0, 0, 1))
    b.face(
        [p - side - up, q - side - up, q + side - up, p + side - up],
        IRON_GREY.shaded(0.6),
        (0, 0, -1),
    )


def railing(b: Place, a: tuple[float, float], c: tuple[float, float], z: float) -> None:
    p, q = Vector((*a, z)), Vector((*c, z))
    n = max(1, round((q - p).length / 1.35))
    with b.slight():
        for k in range(n + 1):
            at = p.lerp(q, k / n)
            b.tube(at, at + Vector((0, 0, 1.05)), 0.028, IRON_GREY, 5)
        for high in (0.55, 1.05):
            b.tube(p + Vector((0, 0, high)), q + Vector((0, 0, high)), 0.026, IRON_GREY, 5)


def stair(b: Place, x: tuple[float, float], y: tuple[float, float], top: float) -> None:
    n = 22
    with b.slight():
        for u in x:
            foot, head = Vector((u, y[0], 0.02)), Vector((u, y[1], top))
            b.bar([foot, head], 0.05, 0.28, IRON_GREY)
            b.tube(foot + Vector((0, 0, 1.0)), head + Vector((0, 0, 1.0)), 0.026, IRON_GREY, 5)
            for k in range(6):
                at = foot.lerp(head, k / 5)
                b.tube(at, at + Vector((0, 0, 1.0)), 0.022, IRON_GREY, 5)
        for k in range(1, n):
            v, z = y[0] + (y[1] - y[0]) * k / n, top * k / n
            b.box((x[0], x[1]), (v - 0.13, v + 0.13), (z - 0.035, z), IRON_GREY.shaded(1.25))


LOWER, UPPER, HOOD = 0.84, 0.64, 1.08
"""How far the furnace reaches from its middle, below the platform and above it, and its hood."""
SEAMS = (1.75, 4.1, 5.2, 6.9, 8.2, 9.5, 10.8, 11.9)


def cupola(b: Place) -> None:
    """The furnace itself: a riveted iron stack lined with brick, standing on four legs over the doors of its bottom, a belt round it
    for the blast, a spout for the iron, a door at the platform to charge it by and a hood that catches the sparks."""
    x, y = FURNACE
    foot, up = (x, y, 0.0), (x, y, 1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(
                (x + sx * 0.6 - 0.1, x + sx * 0.6 + 0.1),
                (y + sy * 0.6 - 0.1, y + sy * 0.6 + 0.1),
                (0.0, 1.05),
                CAST,
            )
    b.box((x - 0.9, x + 0.9), (y - 0.9, y + 0.9), (0.98, 1.1), CAST)
    n = 18
    burnt = patches(0.9, 0.16, 5.0)

    def heat(p: Vector) -> float:
        turn = math.atan2(p.y - y, p.x - x)
        run = noise.noise(Vector((turn * 1.9, p.z * 0.3, 3.0)))
        soot = 0.30 * max(0.0, min(1.0, (p.z - 9.0) / 5.0))
        return burnt(p) * (1.0 + 0.2 * run) * (1.0 - soot)

    def reach(z: float) -> float:
        return LOWER if z < 5.6 else UPPER

    with b.tinted(heat):
        for z0, z1 in ((1.1, 1.75), (1.75, 2.1), (3.0, 4.1), (4.1, 5.2)):
            b.turned(foot, up, [(z0, LOWER), (z1, LOWER)], SCALE, n, caps=False)
        b.turned(foot, up, [(5.2, LOWER), (5.75, LOWER), (6.15, UPPER)], SCALE, n, caps=False)
        for z0, z1 in pairwise((6.15, *SEAMS[3:])):
            b.turned(foot, up, [(z0, UPPER), (z1, UPPER)], PLATE, n, caps=False)
        for z in SEAMS:
            r = reach(z)
            band = [(z - 0.07, r), (z - 0.07, r + 0.03), (z + 0.07, r + 0.03), (z + 0.07, r)]
            b.turned(foot, up, band, (SCALE if z < 5.6 else PLATE).shaded(1.16), n, caps=False)
        # the belt round it that spreads the blast to its nozzles
        belt = [(2.02, LOWER), (2.02, 1.24), (2.06, 1.28), (3.0, 1.28), (3.04, 1.24), (3.04, LOWER)]
        b.turned(foot, up, belt, SCALE.shaded(0.94), n, caps=False)
        # the hood
        hood = [
            (11.75, UPPER),
            (11.9, UPPER + 0.05),
            (12.45, HOOD),
            (14.1, HOOD),
            (14.16, HOOD + 0.05),
            (14.24, HOOD + 0.05),
            (14.24, HOOD - 0.06),
        ]
        b.turned(foot, up, hood, PLATE, n, caps=False)
    for z0, z1, paint in (
        (14.24, 13.75, SOOTY.shaded(1.5)), (13.75, 13.2, Paint((74, 40, 26), "matte")), (13.2, 12.7, Paint((132, 40, 16), "glow")),
    ):  # fmt: skip
        b.turned(foot, up, [(z0, HOOD - 0.06), (z1, HOOD - 0.07)], paint, n, caps=False)
    b.turned(
        foot, up, [(12.7, HOOD - 0.07), (12.7, 0.0)], Paint((226, 104, 40), "glow"), n, caps=False
    )
    for k in range(4):
        t = math.radians(45 + 90 * k)
        way = Vector((math.cos(t), math.sin(t), 0))
        with b.slight():
            b.bar(
                [
                    Vector(foot) + way * UPPER + Vector((0, 0, 11.2)),
                    Vector(foot) + way * (HOOD + 0.01) + Vector((0, 0, 12.6)),
                ],
                0.05,
                0.05,
                IRON_GREY,
            )
    for z in SEAMS:
        r = reach(z) + 0.03
        spots = [
            Vector((x + r * math.cos(t), y + r * math.sin(t), z + dz))
            for dz in (-0.04, 0.04)
            for t in (math.tau * k / 20 for k in range(20))
        ]
        b.studs(spots, lambda p: (p.x - x, p.y - y, 0), RUST.shaded(1.25), 0.024)
    for k in range(6):
        t = math.radians(-90 + 20 + 60 * k)
        way = Vector((math.cos(t), math.sin(t), 0))
        at = Vector((x, y, 2.5)) + way * 1.28
        b.turned(
            at,
            at + way,
            [(0.0, 0.16), (0.05, 0.16), (0.05, 0.1), (0.09, 0.1), (0.09, 0.0)],
            CAST.shaded(1.3),
            8,
            caps=False,
        )
    # the door it is charged by, over the platform
    with b.moved(x, y, 0), b.on_wall(270, UPPER), b.even():
        z0 = FLOOR + 0.75
        b.box((-0.44, 0.44), (-0.07, 0.12), (z0, z0 + 1.05), CAST)
        b.face(
            [
                (-0.33, -0.075, z0 + 0.12),
                (0.33, -0.075, z0 + 0.12),
                (0.33, -0.075, z0 + 0.94),
                (-0.33, -0.075, z0 + 0.94),
            ],
            Paint((214, 92, 36), "glow"),
            (0, -1, 0),
        )
    with b.moved(x, y, 0), b.on_wall(0, 0.0):
        spout(b)
    # the pipe that brings the blast from the hall's blower
    pipe = [
        (X1 - 0.1, 5.3, 3.9),
        (X1 + 1.3, 5.3, 3.9),
        (X1 + 1.9, 5.0, 3.4),
        (x - 1.15, y + 0.6, 2.55),
    ]
    b.pipe(pipe, 0.26, SCALE.as_("matte").shaded(1.1), 10, 0.6)
    ladder(b, x, y + UPPER)


def ladder(b: Place, x: float, y: float) -> None:
    """The caged ladder up the stack to its hood."""
    with b.slight():
        for side in (-0.22, 0.22):
            b.tube((x + side, y + 0.14, FLOOR), (x + side, y + 0.14, 11.9), 0.024, IRON_GREY, 5)
        for k in range(20):
            z = FLOOR + 0.3 + 0.32 * k
            b.tube(
                (x - 0.22, y + 0.14, z), (x + 0.22, y + 0.14, z), 0.016, IRON_GREY.shaded(1.2), 4
            )
        for z in (8.0, 9.3, 10.6, 11.8):
            hoop = [
                (x + 0.38 * math.cos(t), y + 0.14 + 0.72 * math.sin(t), z)
                for t in (math.pi * k / 7 for k in range(8))
            ]
            b.pipe(hoop, 0.02, IRON_GREY, 4, 0.0)
        for k in range(1, 7, 2):
            t = math.pi * k / 7
            spot = (x + 0.38 * math.cos(t), y + 0.14 + 0.72 * math.sin(t))
            b.tube((*spot, 8.0), (*spot, 11.8), 0.016, IRON_GREY, 4)


def spout(b: Place) -> None:
    """The iron runs out of the furnace's foot down a lined trough into a ladle on its bogie."""
    trough = [(-0.2, 0.0), (0.2, 0.0), (0.2, 0.2), (-0.2, 0.2)]
    a, c = Vector((0, -0.85, 1.62)), Vector((0, -1.95, 1.34))
    for (u0, v0), (u1, v1) in zip(trough, [*trough[1:], trough[0]], strict=True):
        if v0 == v1 == 0.2:
            continue
        ring = [
            a + Vector((u0, 0, v0)),
            a + Vector((u1, 0, v1)),
            c + Vector((u1, 0, v1)),
            c + Vector((u0, 0, v0)),
        ]
        b.face(ring, CAST, (u0 + u1, 0, v0 + v1 - 0.2))
        b.face(ring[::-1], CAST.shaded(0.6), (-u0 - u1, 0, 0.2 - v0 - v1))
    lift = Vector((0, 0, 0.09))
    b.face(
        [
            a + Vector((-0.13, 0, 0)) + lift,
            a + Vector((0.13, 0, 0)) + lift,
            c + Vector((0.11, 0, 0)) + lift,
            c + Vector((-0.11, 0, 0)) + lift,
        ],
        HOT,
        (0, 0, 1),
    )
    fall = [(0.0, -1.95, 1.43), (0.0, -2.12, 1.33), (0.0, -2.2, 1.1), (0.0, -2.22, 0.98)]
    b.pipe(fall, 0.055, HOT, 6, 0.0)
    ladle(b, (0.0, -2.25))


def ladle(b: Place, at: tuple[float, float]) -> None:
    x, y = at
    up = ((x, y, 0.0), (x, y, 1.0))
    b.turned(
        *up,
        [
            (0.36, 0.0),
            (0.36, 0.42),
            (1.02, 0.52),
            (1.05, 0.55),
            (1.08, 0.52),
            (1.06, 0.46),
            (0.98, 0.45),
        ],
        CAST,
        16,
        caps=False,
    )
    b.turned(*up, [(0.985, 0.46), (0.985, 0.0)], HOT, 16, caps=False)
    with b.slight():
        for v in (-0.42, 0.42):
            b.box((x - 0.75, x + 0.75), (y + v - 0.05, y + v + 0.05), (0.26, 0.36), IRON_GREY)
        for u in (-0.55, 0.55):
            for v in (-0.5, 0.5):
                b.turned(
                    (x + u, y + v - 0.04, 0.2),
                    (x + u, y + v + 1, 0.2),
                    [(0.0, 0.2), (0.08, 0.2)],
                    IRON_GREY.shaded(1.2),
                    10,
                )


# Inside


def pouring(b: Place) -> None:
    """What shows through the great door: the black sand of the floor, boxes just poured, still bright at their mouths, and a ladle
    in the hook of a crane, whose light falls on all round it."""
    x0, x1, y0, y1 = -5.6, 5.6, Y0 + 0.36, Y0 + 7.2
    light = Vector((0.0, 0.75, 1.3))

    def lit(p: Vector) -> float:
        return 0.5 + 3.4 / (1.0 + 0.32 * (p - light).length_squared)

    warm = Paint((104, 62, 40), "cinders")
    wall = Paint((92, 50, 34), "matte")
    with b.even(), b.tinted(lit):
        for u, v in pairwise(cuts(x0, x1, 0.9)):
            for c, d in pairwise(cuts(y0, y1, 0.9)):
                b.face([(u, c, 0.03), (v, c, 0.03), (v, d, 0.03), (u, d, 0.03)], warm, (0, 0, 1))
        for z, w in pairwise(cuts(0.03, 6.2, 1.1)):
            for u, v in pairwise(cuts(x0, x1, 1.1)):
                b.face([(u, y1, z), (v, y1, z), (v, y1, w), (u, y1, w)], wall, (0, -1, 0))
            for c, d in pairwise(cuts(y0, y1, 1.1)):
                b.face([(x0, c, z), (x0, d, z), (x0, d, w), (x0, c, w)], wall, (1, 0, 0))
                b.face([(x1, c, z), (x1, d, z), (x1, d, w), (x1, c, w)], wall, (-1, 0, 0))
        rng = random.Random(3)
        for row, y in enumerate((0.7, 2.1, 3.5)):
            for k in range(7):
                x = -4.5 + 1.42 * k + 0.3 * (row % 2)
                if abs(x - light.x) < 1.2 and row == 0:
                    continue
                box = RUST.varied(rng, 0.12)
                b.box((x - 0.46, x + 0.46), (y - 0.34, y + 0.34), (0.03, 0.42), box)
                b.face(
                    [
                        (x - 0.4, y - 0.28, 0.425),
                        (x + 0.4, y - 0.28, 0.425),
                        (x + 0.4, y + 0.28, 0.425),
                        (x - 0.4, y + 0.28, 0.425),
                    ],
                    Paint((120, 80, 52), "matte"),
                    (0, 0, 1),
                )
        for x in (-4.9, 4.9):
            b.box((x - 0.14, x + 0.14), (5.2, 5.48), (0.0, 6.2), CAST.as_("matte"))
        b.box((-5.6, 5.6), (2.85, 3.15), (4.55, 4.9), CAST.as_("matte"))
    rng = random.Random(8)
    for row, y in enumerate((0.7, 2.1, 3.5)):
        for k in range(7):
            x = -4.5 + 1.42 * k + 0.3 * (row % 2)
            if (abs(x - light.x) < 1.2 and row == 0) or rng.random() < 0.25:
                continue
            for dx in (-0.2, 0.2):
                b.turned(
                    (x + dx, y, 0.43),
                    (x + dx, y, 1),
                    [(0.0, 0.11), (0.02, 0.0)],
                    WARM if rng.random() < 0.6 else HOT,
                    7,
                    caps=False,
                )
    x, y = light.x, light.y
    with b.even(), b.tinted(lit):
        b.turned(
            (x, y, 0),
            (x, y, 1),
            [(0.95, 0.0), (0.95, 0.36), (1.62, 0.46), (1.66, 0.42)],
            CAST.as_("matte"),
            14,
            caps=False,
        )
        for side in (-1, 1):
            b.bar(
                [(x + side * 0.5, y, 1.35), (x + side * 0.46, y, 2.3)],
                0.05,
                0.05,
                CAST.as_("matte"),
                (0, 1, 0),
            )
        b.box((x - 0.55, x + 0.55), (y - 0.05, y + 0.05), (2.28, 2.4), CAST.as_("matte"))
        b.tube((x, y, 2.4), (x, y, 4.6), 0.04, CAST.as_("matte"), 5)
    b.turned((x, y, 0), (x, y, 1), [(1.6, 0.44), (1.6, 0.0)], HOT, 14, caps=False)
    man = Look(
        like((150, 120, 92)),
        "cap",
        like((66, 60, 58)),
        trim=SKIN,
        skin=SKIN,
        hair=DARK_HAIR,
        legs=like((84, 74, 68)),
    )
    for at, turn in (((x + 1.15, y + 0.15), 180), ((x - 1.2, y + 0.45), 0)):
        with b.somebody(*at, turn):
            b.worker(man, ((0.55, -0.1, 1.2), (0.5, 0.14, 1.12)), 14, 0.16, 0, 14)


# The yard


def barrow(b: Place, load: Paint) -> None:
    """An iron wheelbarrow, heaped."""
    tub = [(-0.42, -0.36, 0.72), (0.5, -0.36, 0.66), (0.5, 0.36, 0.66), (-0.42, 0.36, 0.72)]
    low = [(-0.22, -0.24, 0.34), (0.24, -0.24, 0.32), (0.24, 0.24, 0.32), (-0.22, 0.24, 0.34)]
    with b.slight():
        for k in range(4):
            j = (k + 1) % 4
            ring = [low[k], low[j], tub[j], tub[k]]
            out = (Vector(low[k]) + Vector(low[j])) / 2
            b.face(ring, RUST, (out.x, out.y, -0.2))
            b.face(ring[::-1], RUST.shaded(0.6), (-out.x, -out.y, 0.4))
        b.heap((0.04, 0, 0.62), (0.44, 0.33), 0.26, load, 5, rings=3, sides=10)
        for side in (-1, 1):
            b.bar(
                [(0.72, side * 0.12, 0.2), (0.1, side * 0.28, 0.34), (-1.05, side * 0.3, 0.6)],
                0.05,
                0.05,
                TIMBER,
            )
            b.tube((-0.36, side * 0.27, 0.0), (-0.32, side * 0.27, 0.42), 0.022, IRON_GREY, 5)
        b.turned((0.72, -0.05, 0.2), (0.72, 1, 0.2), [(0.0, 0.2), (0.1, 0.2)], IRON_GREY, 12)


def shovel(b: Place, grip: Vector, blade: Vector) -> None:
    way = (blade - grip).normalized()
    b.tube(grip, blade, 0.018, TIMBER.shaded(1.3), 5)
    side = way.cross(Vector((0, 0, 1))).normalized() * 0.13
    tip = blade + way * 0.34
    b.face(
        [blade - side, blade + side, tip + side * 0.9, tip - side * 0.9],
        IRON_GREY.shaded(1.4),
        (0, 0, 1),
    )


def pigs(b: Place, rows: int, tiers: int, seed: int, long: float = 1.05) -> None:
    """Pigs of iron stacked crosswise, tier over tier."""
    rng = random.Random(seed)
    each = 0.125
    n = round(long / 0.16)
    for tier in range(tiers):
        for k in range(n):
            u = -long / 2 + long * (k + 0.5) / n + rng.uniform(-0.012, 0.012)
            slip = rng.uniform(-0.05, 0.05)
            pig = PIG.varied(rng, 0.2)
            z0 = tier * each
            half = long / 2 + slip
            for row in range(rows if tier % 2 == 0 else 1):
                shape = [(-0.066, 0.0), (0.066, 0.0), (0.045, each - 0.012), (-0.045, each - 0.012)]
                if tier % 2:
                    for r in range(rows):
                        off = (r - (rows - 1) / 2) * (long + 0.06)
                        b.sheet(
                            "side", [(off + u + p, z0 + q) for p, q in shape], (-half, half), pig
                        )
                else:
                    off = (row - (rows - 1) / 2) * (long + 0.06)
                    b.sheet(
                        "front", [(u + p, z0 + q) for p, q in shape], (off - half, off + half), pig
                    )


def flask(
    b: Place, wide: float, deep: float, high: float, paint: Paint, sand: bool = False
) -> None:
    """A moulding box: an iron frame without top or bottom, a lug at each end."""
    x, y, t = wide / 2, deep / 2, 0.05
    b.box((-x, x), (-y, y), (0.0, high - 0.035), paint)
    b.box((-x, x), (-y, -y + t), (high - 0.035, high), paint.shaded(1.1))
    b.box((-x, x), (y - t, y), (high - 0.035, high), paint.shaded(1.1))
    b.box((-x, -x + t), (-y + t, y - t), (high - 0.035, high), paint.shaded(1.1))
    b.box((x - t, x), (-y + t, y - t), (high - 0.035, high), paint.shaded(1.1))
    b.face(
        [
            (-x + t, -y + t, high - 0.03),
            (x - t, -y + t, high - 0.03),
            (x - t, y - t, high - 0.03),
            (-x + t, y - t, high - 0.03),
        ],
        like((104, 86, 72)) if sand else SOOTY,
        (0, 0, 1),
    )
    with b.slight():
        for side in (-1, 1):
            b.box(
                tuple(sorted((side * x, side * (x + 0.13)))),
                (-0.1, 0.1),
                (high * 0.35, high * 0.65),
                paint.shaded(0.9),
            )


def stove(b: Place, seed: int) -> None:
    """A cast-iron stove, blackleaded: a barrel on three feet between a wide base and a lid, its door and its collar."""
    rng = random.Random(seed)
    tall = rng.choice((0.95, 1.05, 1.2))
    r = 0.24
    shape = [
        (0.12, 0.31),
        (0.18, 0.31),
        (0.2, 0.25),
        (tall * 0.5, r + 0.045),
        (tall - 0.14, r),
        (tall - 0.11, 0.31),
        (tall - 0.05, 0.3),
        (tall, 0.0),
    ]
    b.turned((0, 0, 0), (0, 0, 1), shape, BLACKED, 9, caps=False)
    with b.slight():
        for k in range(3):
            t = math.tau * (k + 0.25) / 3
            b.box(
                (0.24 * math.cos(t) - 0.03, 0.24 * math.cos(t) + 0.03),
                (0.24 * math.sin(t) - 0.03, 0.24 * math.sin(t) + 0.03),
                (0.0, 0.13),
                BLACKED,
            )
        b.box((-0.12, 0.12), (-0.31, -0.24), (0.3, 0.52), BLACKED.shaded(1.6))


def pot(b: Place, r: float) -> None:
    """A round-bellied cooking pot on three stubs of feet, its bow standing up."""
    shape = [
        (0.05, 0.5 * r),
        (0.4 * r, 0.95 * r),
        (0.85 * r, 0.98 * r),
        (1.25 * r, 0.8 * r),
        (1.38 * r, 0.9 * r),
        (1.38 * r, 0.76 * r),
        (1.0 * r, 0.0),
    ]
    with b.soft():
        b.turned((0, 0, 0), (0, 0, 1), shape, BLACKED.shaded(1.15), 8, caps=False)
    with b.fine():
        bow = [
            (0.88 * r * math.cos(t), 0, 1.3 * r + 0.75 * r * math.sin(t))
            for t in (math.pi * k / 6 for k in range(7))
        ]
        b.pipe(bow, 0.014, IRON_GREY, 4, 0.0)


def gear(b: Place, r: float, teeth: int, wide: float, paint: Paint) -> None:
    """A big spur wheel lying in the plane of x and z about the origin, its spokes curved to an oval."""
    rim = 0.17 * r
    b.turned(
        (0, -wide / 2, 0),
        (0, 1, 0),
        [(0.0, r - rim), (0.0, r), (wide, r), (wide, r - rim)],
        paint,
        36,
        closed=True,
    )
    b.turned(
        (0, -wide / 2 - 0.05, 0),
        (0, 1, 0),
        [(0.0, 0.09 * r), (0.0, 0.2 * r), (wide + 0.1, 0.2 * r), (wide + 0.1, 0.09 * r)],
        paint,
        14,
        closed=True,
    )
    for k in range(6):
        t = math.tau * (k + 0.3) / 6
        way = Vector((math.cos(t), 0, math.sin(t)))
        b.bar(
            [way * 0.17 * r, way * (r - 0.8 * rim)], 0.14 * r * 0.55, wide * 0.55, paint, (0, 1, 0)
        )
    with b.slight():
        for k in range(teeth):
            t = math.tau * k / teeth
            way, side = (
                Vector((math.cos(t), 0, math.sin(t))),
                Vector((-math.sin(t), 0, math.cos(t))),
            )
            half = 0.27 * math.tau * r / teeth
            foot, tip = way * (r - 0.01), way * (r + 0.055 * r)
            ring = [
                foot - side * half,
                foot + side * half,
                tip + side * half * 0.6,
                tip - side * half * 0.6,
            ]
            deep = Vector((0, wide / 2, 0))
            for way_ in (-1, 1):
                b.face([p + deep * way_ for p in ring], paint, (0, way_, 0))
            for p, q in pairwise([ring[1], ring[2], ring[3], ring[0]]):
                b.face(
                    [p - deep, q - deep, q + deep, p + deep],
                    paint.shaded(1.12),
                    (p + q) / 2 - foot + way * 0.02,
                )


def bay(b: Place, x: float, y: float, wide: float, deep: float, high: float, seed: int) -> None:
    """Old sleepers set on end and laid on edge to hold something loose on three sides, open to the front."""
    rng = random.Random(seed)
    t = 0.14
    b.boards_box(
        (x - wide / 2, x + wide / 2),
        (y + deep / 2, y + deep / 2 + t),
        (0, high),
        GREY_TIMBER,
        rng,
        0.26,
    )
    for u in (x - wide / 2 - t, x + wide / 2):
        b.boards_box(
            (u, u + t), (y - deep / 2, y + deep / 2 + t), (0, high), GREY_TIMBER, rng, 0.26
        )
    for u in (x - wide / 2 - t - 0.02, x + wide / 2 - 0.02):
        b.box(
            (u, u + t + 0.04),
            (y - deep / 2 - 0.16, y - deep / 2),
            (0, high + 0.16),
            GREY_TIMBER.varied(rng, 0.1),
        )
    for u in (x - wide / 4, x + wide / 4):
        b.box(
            (u - 0.09, u + 0.09),
            (y + deep / 2 + t, y + deep / 2 + t + 0.16),
            (0, high + 0.12),
            GREY_TIMBER.varied(rng, 0.1),
        )


def pipes(b: Place, seed: int) -> None:
    """Cast pipes with their sockets, piled between stakes."""
    rng = random.Random(seed)
    r, long = 0.17, 3.0
    for row in range(3):
        for k in range(5 - row):
            u, z = (k - (4 - row) / 2) * 2.12 * r, 0.12 + r + row * 1.84 * r
            iron = Paint((70, 68, 70), "matte").varied(rng, 0.14)
            flip = 1 if (k + row) % 2 else -1
            a, c = (-long / 2 * flip, u, z), (long / 2 * flip, u, z)
            b.turned(
                a,
                c,
                [
                    (0.0, r + 0.04),
                    (0.16, r + 0.04),
                    (0.2, r),
                    (long, r),
                    (long, r - 0.03),
                    (long - 0.05, 0.0),
                ],
                iron,
                9,
                caps=False,
            )
            b.turned(a, c, [(0.0, r + 0.04), (0.0, r - 0.02), (0.1, 0.0)], DARK, 9, caps=False)
    for x in (-1.0, 1.0):
        b.box((x - 0.08, x + 0.08), (-1.05, 1.05), (0.0, 0.12), GREY_TIMBER)
        for y in (-0.98, 0.98):
            b.box((x - 0.05, x + 0.05), (y - 0.05, y + 0.05), (0.0, 0.85), GREY_TIMBER.shaded(0.85))


def yard(b: Place) -> None:
    rng = random.Random(77)
    # boxes for moulding, piled up as they come
    spots = [
        (-19.8, -2.2, 5),
        (-18.2, -2.0, 4),
        (-16.6, -2.3, 6),
        (-19.4, -4.0, 3),
        (-17.6, -4.1, 4),
    ]
    for u, v, many in spots:
        for k in range(many):
            with b.moved(
                u + rng.uniform(-0.05, 0.05),
                v + rng.uniform(-0.05, 0.05),
                0.33 * k,
                rng.uniform(-4, 4),
            ):
                flask(
                    b, 1.15, 0.85, 0.32, RUST.varied(rng, 0.2), k == many - 1 and rng.random() < 0.5
                )
    # what is finished: stoves and pots in rows, a wheel, pipes
    for row in range(2):
        for k in range(6):
            with b.moved(-12.9 + 0.86 * k + 0.2 * row, -4.5 - 1.0 * row, 0, rng.uniform(-14, 14)):
                stove(b, 10 * row + k)
    for row in range(3):
        for k in range(6):
            with b.moved(
                -7.2 + 0.62 * k + 0.25 * (row % 2), -4.3 - 0.62 * row, 0, rng.uniform(0, 180)
            ):
                pot(b, rng.choice((0.2, 0.24, 0.27)))
    with b.moved(-13.6, -8.0, 0, 3):
        pipes(b, 4)
    with b.moved(-8.9, -8.1, 1.42, 14), b.moved(0, 0, 0, -9, "X"):
        gear(b, 1.28, 40, 0.26, Paint((78, 72, 72), "matte"))
    for u in (-9.7, -8.1):
        b.box((u - 0.09, u + 0.09), (-8.95, -7.25), (0.0, 0.16), GREY_TIMBER)
    # what goes in
    bay(b, 13.0, -5.9, 3.5, 2.7, 1.25, 5)
    b.heap(
        (13.0, -5.7, 0),
        (1.95, 1.75),
        1.35,
        COKE,
        21,
        cut=lambda u, v: 1.3 if abs(u) < 1.72 and v < 1.3 else 0.0,
    )
    b.clods(
        [(13.0 + rng.uniform(-1.6, 1.6), -7.3 + rng.uniform(-0.7, 0.35), 0.05) for _ in range(30)],
        (0.045, 0.1),
        Paint((60, 60, 64), "matte"),
        rng,
    )
    lumps = []
    for _ in range(70):
        t, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        u, v = 1.45 * r * math.cos(t), 1.2 * r * math.sin(t)
        lumps.append((13.0 + u, -5.75 + v, 1.32 * (1 - math.hypot(u / 1.95, v / 1.75)) + 0.02))
    b.clods(lumps, (0.07, 0.14), Paint((64, 64, 68), "matte"), rng, fine=True)
    bay(b, 8.4, -5.9, 3.4, 2.7, 1.05, 6)
    b.heap(
        (8.4, -5.7, 0),
        (1.9, 1.75),
        1.15,
        SAND,
        22,
        rough=0.06,
        cut=lambda u, v: 1.1 if abs(u) < 1.67 and v < 1.3 else 0.0,
    )
    for u, v, turn, tiers in ((17.6, -7.4, 4, 7), (19.7, -7.2, 92, 5)):
        with b.moved(u, v, 0, turn):
            pigs(b, 2, tiers, int(u))
    with b.moved(4.6, -4.4, 0, 200):
        barrow(b, SAND)
    crane(b, (4.0, -7.6))
    people(b)


def crane(b: Place, at: tuple[float, float]) -> None:
    """A hand crane: an iron post with a jib and a tie, a wheel to wind it by and a hook, a casting hanging in its chain."""
    x, y = at
    b.turned(
        (x, y, 0),
        (x, y, 1),
        [
            (0.0, 0.62),
            (0.18, 0.62),
            (0.24, 0.34),
            (0.5, 0.2),
            (3.6, 0.13),
            (3.66, 0.2),
            (3.8, 0.2),
            (3.86, 0.0),
        ],
        CAST.as_("matte"),
        12,
        caps=False,
    )
    turn = math.radians(196)
    way = Vector((math.cos(turn), math.sin(turn), 0))
    post = Vector((x, y, 0))
    tip = post + way * 3.0 + Vector((0, 0, 4.15))
    with b.slight():
        for off in (-0.09, 0.09):
            side = way.cross(Vector((0, 0, 1))) * off
            b.bar(
                [post + side + way * 0.2 + Vector((0, 0, 1.0)), tip + side],
                0.05,
                0.17,
                CAST.as_("matte"),
            )
            b.tube(post + side + Vector((0, 0, 3.75)), tip + side, 0.026, IRON_GREY, 5)
        side = way.cross(Vector((0, 0, 1)))
        b.turned(tip - side * 0.1, tip + side, [(0.0, 0.16), (0.2, 0.16)], CAST.as_("matte"), 10)
        b.tube(tip, tip - Vector((0, 0, 2.6)), 0.02, IRON_GREY, 5)
        hub = post + way * 0.55 + side * 0.16 + Vector((0, 0, 1.25))
        with b.leaning(hub, side):
            b.turned(
                (0, 0, 0),
                (0, 0, 1),
                [(0.0, 0.4), (0.0, 0.46), (0.06, 0.46), (0.06, 0.4)],
                CAST.as_("matte"),
                18,
                closed=True,
            )
            for k in range(3):
                b.bar(
                    [
                        (0.44 * math.cos(t), 0.44 * math.sin(t), 0.03)
                        for t in (math.pi * k / 3, math.pi * k / 3 + math.pi)
                    ],
                    0.04,
                    0.03,
                    CAST.as_("matte"),
                )
    hang = tip - Vector((0, 0, 3.0))
    with b.moved(hang.x, hang.y, hang.z, 20):
        b.sheet(
            "side",
            [(-0.55, -0.3), (0.55, -0.3), (0.55, 0.0), (0.2, 0.42), (-0.2, 0.42), (-0.55, 0.0)],
            (-0.16, 0.16),
            Paint((82, 76, 74), "matte"),
            bevel=0.02,
        )


def people(b: Place) -> None:
    smith = Look(
        like((166, 150, 126)),
        "cap",
        like((74, 70, 70)),
        trim=SKIN,
        skin=SKIN,
        hair=BROWN_HAIR,
        legs=like((88, 78, 70)),
    )
    blue = smith._replace(coat=like((96, 110, 132)), beard=True)
    master = Look(
        like((78, 74, 74)), "top", Paint((34, 33, 36), "matte"), skin=SKIN, legs=like((96, 92, 88))
    )
    x, y = FURNACE
    # the tapper with his rod before the spout
    with b.somebody(x - 1.75, y - 2.9, 38):
        b.worker(smith, ((0.55, -0.12, 1.12), (0.3, 0.2, 0.96)), 16, 0.2, 0, 6)
        b.tube((-0.15, 0.32, 0.8), (1.6, -0.75, 1.62), 0.018, IRON_GREY, 5)
    with b.somebody(x + 1.55, y - 2.75, 158):
        b.worker(blue, ((0.4, -0.16, 1.02), (0.4, 0.18, 1.02)), 8, 0.1, 0, 10)
    with b.somebody(5.65, -4.75, 200):
        b.worker(blue, ((0.52, -0.3, 0.74), (0.52, 0.3, 0.74)), 12, 0.22, 0, 0)
    with b.somebody(2.3, -6.4, 205):
        b.worker(smith, ((0.42, -0.14, 1.3), (0.42, 0.14, 1.2)), 4, 0.06, 8, 0)
    with b.somebody(-5.4, -6.3, 100):
        b.worker(master, ((0.2, -0.2, 0.98), (0.26, 0.12, 1.12)), 0, 0.02, 20, 6)


def ground(b: Place) -> None:
    """Ash and burnt sand trodden into the ground, black before the great door and the furnace, thinning out to the sides."""
    busy = [
        [(-17.8, -3.6), (-8, -4.4), (0, -4.0), (7, -5.2), (14, -4.6), (18.6, -6.2)],
        [(0, -0.5), (0, -5)],
        [(14.3, 3.4), (14.3, -4.0)],
    ]

    def bare(u: float, v: float) -> float:
        path = min(off_line(u, v, line) for line in busy)
        under = off_box(u, v, (10.2, 19.0), (0.0, 8.6), 1.0)
        walls = min(off_box(u, v, (X0, X1), (Y0, Y1)), off_box(u, v, (-21.2, X0), (1.4, 9.2)))
        return max(1.15 - max(0.0, path - 2.3) / 2.4, 1.0 - under / 1.4, 0.75 - walls / 1.6)

    old = weathered(5.0, 0.13, 0.09, 1.6)

    def tone(p: Vector) -> float:
        door = math.hypot(p.x, p.y + 1.6)
        tap = math.hypot(p.x - 14.3, p.y - 0.4)
        return old(p) * (1.0 - 0.42 * max(0.0, 1.0 - door / 5.0) - 0.4 * max(0.0, 1.0 - tap / 4.5))

    b.lay(bare, (-22.4, 21.6), (-10.4, 10.0), ASH, 5, 0.9, tint=tone)
    for (u, v), paint, seed in (((8.4, -6.9), SAND, 13), ((13.0, -7.0), COKE.as_("sand"), 14)):
        b.lay(
            lambda p, q, u=u, v=v: 1.0 - math.hypot((p - u) / 2.1, (q - v) / 1.3),
            (u - 3, u + 3),
            (v - 2.2, v + 2.2),
            paint,
            seed,
            0.5,
            0.048,
            most=0.85,
            wander=0.5,
        )
    x, y = FURNACE
    b.lay(
        lambda u, v: 1.0 - math.hypot(u - x, (v - y + 2.6) * 1.15) / 2.5,
        (x - 3, x + 3),
        (y - 5.4, y + 0.2),
        Paint((255, 150, 64), "sand"),
        8,
        0.5,
        0.05,
        most=0.34,
        wander=0.2,
    )
    b.lay(
        lambda u, v: 1.0 - math.hypot(u, (v + 1.9) * 0.9) / 2.6,
        (-3, 3),
        (-4.4, -0.8),
        Paint((255, 186, 116), "sand"),
        9,
        0.5,
        0.05,
        most=0.16,
        wander=0.2,
    )
    rng = random.Random(6)
    with b.fine():
        spots = []
        while len(spots) < 150:
            u, v = rng.uniform(-20, 20), rng.uniform(-9.4, -1.4)
            if bare(u, v) > 0.7:
                spots.append((u, v, 0.05))
        b.clods(spots, (0.02, 0.055), Paint((92, 84, 78), "matte"), rng, fine=True)
