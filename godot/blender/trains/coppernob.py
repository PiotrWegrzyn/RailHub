"""Furness Railway No. 3 of 1846, called Coppernob after the copper dome of her firebox, and her tender.

After photos of her at York, measured from several at once, and after the old game's drawing of her.
"""

import math
import random
import sys
from bisect import bisect
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from itertools import pairwise, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mathutils import Vector, noise
from train_kit import (
    BLACK,
    BRASS,
    COAL,
    COPPER,
    IRON,
    POLISHED_COPPER,
    SMOKEBOX,
    STEEL,
    WHITE,
    Paint,
    Train,
    arc,
    around,
    circle,
    curved,
    patches,
    rect,
    rounded,
    spaced,
    strung,
)

type Line = list[tuple[float, float]]
type Point = Sequence[float]

RED = Paint((166, 48, 36))
VERMILION = Paint((190, 84, 58))
WHEEL_RED = Paint((128, 42, 40))
TYRE_RED = Paint((88, 48, 44))
BEAM_RED = Paint((196, 34, 28))
OLD_BRASS = Paint((222, 184, 104), "iron")
BRIGHT_BRASS = Paint((232, 196, 112), "metal")
PALE = Paint((226, 226, 218))
PLATE = Paint((44, 44, 48))
LID = Paint((36, 36, 40), "matte")
WORN = Paint((92, 92, 94), "iron")
SOOT = Paint((10, 10, 11), "matte")

BOILER = (1.815, 0.64)
DOME, ROUND = -2.2366, 0.665
SKIRT, LEVEL, RISE = 1.80, 2.358, 0.60
"""Where the firebox's copper starts, where it begins to round over and how high it rises from there."""
BOX = (1.80, 2.672)
FLANK = [(0.59, 1.0), (0.59, 1.25), (0.609, 1.415), (0.644, 1.577), (0.676, 1.715), (0.696, 1.83)]
"""Half the smokebox from its foot to where it rounds over, (y, z)."""
WHEELS, WHEEL = (1.163, -1.192), 0.726
THROW, CRANK = 0.277, 19.0
BANDS = (1.693, 0.847, 0.066, -0.679, -1.449)
FLOOR = 1.002

# The tender, about her own middle.
TANK, CORNER = (-1.533, 1.767), 0.17
ARMS, ARM = 2.092, (0.59, 0.205)
"""Where the round fronts of the tank's two arms begin, their inner side and radius."""
FOOT, RIM = 1.145, 2.12
COAL_FROM = -0.613
AXLES, AXLE = (1.257, -0.853), 0.485
TANK_TOP = Paint((64, 44, 42), "matte")
DECK = Paint((116, 86, 60), "matte")


def hull(z: float) -> float:
    """The copper's radius at a height."""
    return ROUND if z <= LEVEL else ROUND * math.sqrt(max(0.0, 1 - ((z - LEVEL) / RISE) ** 2))


def on_dome(turn: float, z: float, lift: float = 0.0) -> tuple[Vector, Vector]:
    """A spot on the dome, `turn` degrees round from the front to the left, and the way it faces."""
    a = math.radians(turn)
    r = hull(z)
    tilt = 0.0 if z <= LEVEL else r * RISE**2 / max(1e-6, (z - LEVEL) * ROUND**2)
    out = Vector((math.cos(a), math.sin(a), 1 / tilt if tilt else 0.0)).normalized()
    return Vector((DOME + r * math.cos(a), r * math.sin(a), z)) + out * lift, out


def over_dome(x: float, y: float) -> float:
    """How high the dome is over a spot."""
    return LEVEL + RISE * math.sqrt(max(0.0, 1 - ((x - DOME) ** 2 + y**2) / ROUND**2))


def smokebox_line(inset: float = 0.0, n: int = 36) -> Line:
    """The smokebox seen from the front, (y, z), from its right foot over the top to its left one."""
    flank = [(y - inset, z) for y, z in FLANK[:-1]]
    top = arc(0.0, FLANK[-1][1], FLANK[-1][0] - inset, 180.0, 0.0, n)
    return [(-y, z) for y, z in flank] + top + flank[::-1]


def from_smokebox(p: Vector) -> tuple[float, float, float]:
    return (0.0, p.y, max(0.0, p.z - FLANK[-1][1]))


def from_boiler(p: Vector) -> tuple[float, float, float]:
    return (0.0, p.y, p.z - BOILER[0])


@contextmanager
def leaning(t: Train, at: Vector, way: Vector) -> Iterator[None]:
    """What is drawn in here about the origin, up along z, stands at a spot along a way."""
    start = len(t.faces)
    yield
    turn = Vector((0, 0, 1)).rotation_difference(way).to_matrix()
    t.faces[start:] = [
        ([turn @ p + at for p in points], *rest) for points, *rest in t.faces[start:]
    ]


def wheels(t: Train) -> None:
    """Two pairs of wheels, a crank's web on each and, in the back pair, the space beyond it filled with a plate."""

    def hub(r: float, seat: float) -> None:
        rings = [
            (0.13, r),
            (0.156, r),
            (0.162, r - 0.012),
            (0.158, r - 0.04),
            (0.16, seat + 0.03),
            (0.172, seat),
        ]
        t.turned((0, 0, 0), (0, 1, 0), rings, WHEEL_RED, 36, caps=False)
        cap = [(0.166, seat), (0.182, seat), (0.187, seat - 0.006), (0.187, 0.0)]
        t.turned((0, 0, 0), (0, 1, 0), cap, OLD_BRASS, 30, caps=False)
        with t.fine():
            groove = [
                (0.156, r),
                (0.165, r - 0.006),
                (0.166, r - 0.022),
                (0.157, r - 0.03),
                (0.157, r - 0.046),
            ]
            groove += [(0.164, r - 0.053), (0.163, r - 0.062)]
            t.turned((0, 0, 0), (0, 1, 0), groove, WHEEL_RED, 40, caps=False)
            t.box((-0.012, 0.012), (0.187, 0.191), (-0.012, 0.012), IRON)
            ring = [(0.0, 0.8 * seat), (0.002, 0.79 * seat), (0.0, 0.78 * seat)]
            t.turned((0, 0.187, 0), (0, 1, 0), ring, OLD_BRASS.shaded(0.6), 30, caps=False)

    def arm(r: float, tip: float) -> None:
        lean = math.degrees(math.acos((r - tip) / THROW))
        web = arc(0, 0, r, lean, 360.0 - lean, 20) + arc(THROW, 0, tip, -lean, lean, 8)
        t.sheet("side", web, (0.07, 0.146), WHEEL_RED, bevel=0.008)

    def studs() -> None:
        with t.fine():
            for k in range(6):
                a = math.radians(60 * k + 30)
                foot = Vector((0.622 * math.cos(a), 0.05, 0.622 * math.sin(a)))
                t.tube(foot, foot * 0.955 + Vector((0, 0.05 * 0.045, 0)), 0.011, WHEEL_RED, 8)

    def front() -> None:
        hub(0.25, 0.114)
        arm(0.24, 0.088)
        studs()

    def back() -> None:
        hub(0.262, 0.114)
        arm(0.295, 0.1)
        studs()
        wedge = [(0.24, -0.066), *arc(0, 0, 0.615, -15.0, 15.0, 8), (0.24, 0.066)]
        t.sheet("side", wedge, (0.055, 0.082), WHEEL_RED, bevel=0.004)
        spots = [(0.405, 0.082, v) for v in (-0.055, 0.055)] + [
            (0.52, 0.082, v) for v in (-0.075, 0.075)
        ]
        t.rivets(spots, (0, 1, 0), WHEEL_RED, 0.016)

    pins = []
    for x, dress in zip(WHEELS, (front, back), strict=True):
        pins.append(
            t.wheels(
                x,
                WHEEL,
                WHEEL_RED,
                12,
                tyre=WORN,
                rim=TYRE_RED,
                spoke=(0.05, 0.036),
                boss=0.2,
                crank=THROW,
                angle=CRANK,
                pin=0.08,
                left=-90.0,
                skew=15.0,
                web=False,
                sides=48,
                dress=dress,
            )
        )
    for s in (-1, 1):
        t.strap_rod(pins[1][s], pins[0][s], s * 0.876, PALE, 0.038, (0.2, 0.118, 0.066))


def boiler(t: Train) -> None:
    """The boiler's cladding in five lengths under black bands, a sheet over its top and the ridged ring at the smokebox."""
    middle, r = BOILER
    ahead = (9, 0, middle)
    lid = math.degrees(math.atan2(0.555, 2.131 - middle))
    # From afar each band between is paler and wider, as a line narrower than a pixel looks.
    reach = 0.045
    edges = [x + s * reach for x in BANDS[-2:0:-1] for s in (-1, 1)]
    pale = RED.towards(BLACK, 0.017 / reach)
    for start, end, out, turn, sides in (
        (-2.1, 1.71, r, 180.0, 60),
        (-1.449, 1.693, r + 0.004, lid, 28),
    ):
        for k, (a, b) in enumerate(pairwise([start, *edges, end])):
            for proud in (0.0, 0.0012)[: 1 + k % 2]:
                paint = pale if k % 2 and not proud else RED
                skin = [(0.0, out + proud), (b - a, out + proud)]
                with t.fine() if proud else nullcontext():
                    t.turned(
                        (a, 0, middle),
                        ahead,
                        skin,
                        paint,
                        sides,
                        caps=False,
                        start=-turn,
                        sweep=2 * turn,
                    )
    for s in (-1, 1):
        a = math.radians(lid)
        low, high = (
            (q * math.sin(a) * s, middle + q * math.cos(a)) for q in (r - 0.001, r + 0.004)
        )
        t.face(
            [(-1.449, *low), (1.693, *low), (1.693, *high), (-1.449, *high)],
            RED.shaded(0.7),
            (0, s * 0.3, -1),
        )
    ring = [
        (1.7, r),
        (1.704, r + 0.013),
        (1.727, r + 0.013),
        (1.731, r + 0.023),
        (1.753, r + 0.023),
    ]
    ring += [(1.757, r + 0.034), (1.779, r + 0.034), (1.783, r + 0.044), (1.803, r + 0.045)]
    # From afar its steps would break into dots, so a plain cone lies under them.
    t.turned((0, 0, middle), ahead, [(1.7, r - 0.002), (1.803, r + 0.041)], RED, 60, caps=False)
    with t.fine():
        t.turned((0, 0, middle), ahead, ring, RED, 60, caps=False)
        t.bands(BANDS, (middle, r + 0.002), BLACK, 0.034)
        for x in BANDS[1:-1]:
            for side in (-1, 1):
                line = [
                    (0.0, r + 0.001),
                    (0.001, r + 0.006),
                    (0.006, r + 0.006),
                    (0.007, r + 0.001),
                ]
                at = (x + side * 0.0245 - 0.0035, 0, middle)
                t.turned(at, ahead, line, VERMILION, 60, caps=False)
            clip = middle - r - 0.03
            t.box((x - 0.02, x + 0.02), (-0.03, -0.008), (clip, clip + 0.03), BLACK)
            t.box((x - 0.02, x + 0.02), (0.008, 0.03), (clip, clip + 0.03), BLACK)
            t.tube((x, -0.05, clip + 0.012), (x, 0.05, clip + 0.012), 0.008, IRON, 8)


def smokebox(t: Train) -> None:
    """The smokebox, round on top and drawn in towards its foot, riveted along all its edges, and its round door."""
    back, front = BOX
    line = smokebox_line()

    def ring(x: float, inset: float) -> list[tuple[float, float, float]]:
        return [(x, y, z) for y, z in smokebox_line(inset)]

    t.loft([ring(back, 0.0), ring(front - 0.006, 0.0), ring(front, 0.005)], SMOKEBOX)
    t.sheet(
        "front", smokebox_line(0.02), (front, front + 0.008), SMOKEBOX.shaded(1.08), bevel=0.003
    )
    side = [p for p in line if p[1] > 1.02]
    for x in (back + 0.042, front - 0.042):
        t.rivets(
            strung([(x, y, z) for y, z in side], 0.0575),
            from_smokebox,
            SMOKEBOX.shaded(1.25),
            0.0145,
        )
    face = [p for p in smokebox_line(0.038) if p[1] > 1.02]
    t.rivets(
        strung([(front + 0.008, y, z) for y, z in face], 0.0575),
        (1, 0, 0),
        SMOKEBOX.shaded(1.25),
        0.0135,
    )
    with t.fine():
        # The angle its foot is bolted down by, and the long thin rod lying on it.
        for s in (-1, 1):
            t.box((back, front + 0.006), (s * 0.59, s * 0.605), (1.0, 1.1), PLATE, 0.003)
            t.box((back, front + 0.006), (s * 0.59, s * 0.68), (1.0, 1.012), PLATE, 0.003)
            t.rivets(
                spaced((1.872, s * 0.605, 1.066), (2.649, s * 0.605, 1.066), 0.13),
                (0, s, 0),
                PLATE,
                0.017,
            )
            t.tube((1.8, s * 0.617, 1.107), (2.7, s * 0.617, 1.107), 0.008, WORN, 8)
            t.box((2.075, 2.125), (s * 0.6, s * 0.63), (1.088, 1.126), PLATE, 0.004)
            t.tube((2.1, s * 0.625, 1.03), (2.1, s * 0.625, 1.09), 0.007, WORN, 8)
    door(t, front + 0.008)
    covers(t, front + 0.008)


def door(t: Train, x: float) -> None:
    level, edge = 1.848, 0.565
    ahead = (9, 0, level)

    def dish(r: float) -> float:
        """How far the door stands out, so far from its middle."""
        return 0.012 + 0.066 * (1 - min(1.0, r / edge) ** 2)

    profile = [(0.0, 0.592), (0.014, 0.592), (0.019, 0.587), (0.019, 0.573), (0.012, edge)]
    profile += [(dish(edge * (1 - k / 7)), edge * (1 - k / 7)) for k in range(1, 8)]
    t.turned((x, 0, level), ahead, profile, SMOKEBOX.shaded(1.12), 56, caps=False)
    with t.fine():
        door_furniture(t, x, level, dish)
        front_rail(t, x)
    t.box((2.745, 2.829), (-0.042, 0.042), (2.503, 2.58), PLATE, 0.006)
    t.lamp(2.787, 0.0, 2.565, 1, PLATE)


def door_furniture(t: Train, x: float, level: float, dish: Callable[[float], float]) -> None:
    """The door's two straps with their hinges, the boss with its two handles in the middle and a grip low down."""
    ahead = (9, 0, level)
    black = SMOKEBOX.shaded(1.5)
    for dz in (-0.257, 0.257):
        z = level + dz
        ys = [0.134 + 0.4 * k / 6 for k in range(7)] + [0.583]
        spine = [(x + dish(math.hypot(y, dz)) + 0.005 if y < 0.56 else x + 0.034, y, z) for y in ys]
        start, *rest = spine
        t.bar([(start[0], start[1] + 0.02, z), *rest], 0.064, 0.011, black, up=(1, 0, 0))
        t.turned(
            (start[0] - 0.005, start[1] + 0.032, z),
            (9, start[1] + 0.032, z),
            [(0.0, 0.032), (0.0105, 0.032), (0.0105, 0.0)],
            black,
            20,
            caps=False,
        )
        up = 1 if dz > 0 else -1
        t.turned(
            (x + 0.036, 0.583, z - 0.034),
            (x + 0.036, 0.583, 9),
            [(0, 0.028), (0.068, 0.028)],
            black,
            16,
        )
        t.box((x, x + 0.062), (0.553, 0.613), (z - up * 0.105, z - up * 0.038), black, 0.006)
        with t.fine():
            spots = [Vector((x + dish(math.hypot(y, dz)) + 0.01, y, z)) for y in (0.17, 0.3, 0.42)]
            t.rivets(spots, (1, 0, 0), black, 0.013)
            t.bolts([(x + 0.062, 0.583, z - up * 0.072)], (1, 0, 0), black, 0.016)
    t.tube((x + 0.036, 0.583, 1.56), (x + 0.036, 0.583, 2.15), 0.014, black, 12)
    with t.fine():
        t.box((x + 0.018, x + 0.054), (0.565, 0.601), (2.15, 2.168), black, 0.004)
    hub = [(0.0, 0.088), (0.014, 0.088), (0.02, 0.08), (0.024, 0.046), (0.06, 0.042)]
    hub += [
        (0.062, 0.034),
        (0.09, 0.034),
        (0.092, 0.03),
        (0.118, 0.028),
        (0.124, 0.018),
        (0.126, 0.0),
    ]
    foot = x + dish(0.0) - 0.004
    t.turned((foot, 0, level), ahead, hub, IRON, 20, caps=False)
    for out, y, z in ((0.076, -0.02, 1.605), (0.106, 0.08, 1.7)):
        way = Vector((0.0, y, z - level))
        start = Vector((foot + out, 0, level))
        reach = way.length
        shaft = [
            (0.0, 0.015),
            (0.03, 0.013),
            (reach - 0.02, 0.0105),
            (reach, 0.012),
            (reach + 0.01, 0.0),
        ]
        t.turned(start, start + way, shaft, IRON, 12, caps=False)
    grip = []
    for y, z, out in (
        (-0.405, 1.552, 0.0),
        (-0.405, 1.552, 0.055),
        (-0.279, 1.443, 0.055),
        (-0.279, 1.443, 0.0),
    ):
        grip.append((x + dish(math.hypot(y, z - level)) + out, y, z))
    t.pipe(grip, 0.0105, STEEL.shaded(0.8), 8, 0.025)
    for p in (grip[0], grip[-1]):
        t.turned(p, (9, *p[1:]), [(0.0, 0.021), (0.007, 0.02), (0.01, 0.012)], black, 12)


def front_rail(t: Train, x: float) -> None:
    """The bent rail over the front, the block a lamp stands on and the flat iron behind it."""
    middle, r = 1.7755, 0.7345
    out = x + 0.062
    turns = [math.radians(-48.3 + 96.6 * k / 18) for k in range(19)]
    line = [(out, r * math.sin(a), middle + r * math.cos(a)) for a in turns]
    t.pipe(line, 0.015, IRON, 8, 0)
    for end in (line[0], line[-1]):
        t.ball(end, 0.024, IRON, 12)
    with t.fine():
        for turn in (-41.0, -16.0, 16.0, 41.0):
            a = math.radians(turn)
            at = Vector((out, r * math.sin(a), middle + r * math.cos(a)))
            foot = Vector((x - 0.004, at.y * 0.965, middle + (at.z - middle) * 0.965))
            t.turned(
                foot, at, [(0.0, 0.021), (0.008, 0.021), (0.016, 0.012), (0.045, 0.011)], IRON, 10
            )
            t.ball(at, 0.022, IRON, 10)
        t.bar(
            [(2.648, 0, 2.52), (2.648, 0, 2.585), (2.678, 0, 2.625), (2.678, 0, 2.793)],
            0.036,
            0.011,
            IRON,
            up=(1, 0, 0.01),
        )
        t.box((x, x + 0.01), (-0.032, 0.032), (2.42, 2.51), PLATE, 0.003)
        t.bolts([(x + 0.01, 0.0, 2.452)], (1, 0, 0), IRON, 0.016)
    t.box((2.655, 2.75), (-0.024, 0.024), (2.527, 2.545), PLATE, 0.003)


def covers(t: Train, x: float) -> None:
    """What of the cylinders shows below the door: two half-round covers with their nuts and a small plate between."""
    black = SMOKEBOX.shaded(1.3)
    for y in (-0.318, 0.318):
        t.sheet("front", arc(y, 1.068, 0.243, 0.0, 180.0, 24), (x, x + 0.018), black, bevel=0.004)
        t.sheet(
            "front",
            [(y - 0.243, 1.0), (y + 0.243, 1.0), (y + 0.243, 1.069), (y - 0.243, 1.069)],
            (x, x + 0.018),
            black,
        )
        rim = [(x + 0.018, *p) for p in arc(y, 1.068, 0.208, 12.0, 168.0, 6)]
        for k, p in enumerate(rim):
            if k % 2:
                t.bolts([p], (1, 0, 0), IRON, 0.02)
                with t.fine():
                    t.tube(p, (p[0] + 0.036, *p[1:]), 0.01, IRON, 8)
            else:
                t.rivets([p], (1, 0, 0), black, 0.012)
    t.box((x, x + 0.014), (-0.097, 0.097), (1.0, 1.25), black, 0.004)
    t.bolts([(x + 0.014, y, 1.215) for y in (-0.066, 0.066)], (1, 0, 0), IRON, 0.02)
    with t.fine():
        for y in (-0.066, 0.066):
            t.tube((x + 0.014, y, 1.215), (x + 0.046, y, 1.215), 0.01, IRON, 8)


def chimney(t: Train) -> None:
    x = 2.213
    skirt = [
        (0.0, 0.305),
        (0.012, 0.304),
        (0.016, 0.29),
        (0.03, 0.268),
        (0.055, 0.245),
        (0.09, 0.227),
        (0.135, 0.213),
    ]
    skirt += [(0.19, 0.205), (0.27, 0.2), (0.36, 0.1965)]
    t.seated(x, (FLANK[-1][1], FLANK[-1][0]), skirt, BLACK, 0.13, 40, caps=False)
    stem = [
        (2.886, 0.1965),
        (2.889, 0.194),
        (2.889, 0.182),
        (3.0, 0.179),
        (3.15, 0.1745),
        (3.3, 0.1715),
        (3.45, 0.17),
        (3.6, 0.1705),
    ]
    stem += [
        (3.7, 0.172),
        (3.704, 0.183),
        (3.71, 0.187),
        (3.738, 0.187),
        (3.744, 0.183),
        (3.746, 0.177),
    ]
    # The rim is nearly a flat dish: the pipe runs up straight almost to its top.
    stem += [(3.78, 0.174), (3.83, 0.1745), (3.866, 0.177), (3.895, 0.186), (3.92, 0.201)]
    stem += [(3.94, 0.225), (3.955, 0.251), (3.965, 0.277), (3.972, 0.285), (3.98, 0.286)]
    stem += [(3.987, 0.281), (3.988, 0.268)]
    t.turned((x, 0, 0), (x, 0, 9), stem, BLACK, 48, caps=False)
    inside = [(3.988, 0.268), (3.972, 0.248), (3.95, 0.216), (3.92, 0.186), (3.88, 0.166)]
    inside += [(3.8, 0.157), (3.2, 0.15)]
    t.turned((x, 0, 0), (x, 0, 9), inside, SOOT, 28, caps=False)
    t.turned((x, 0, 3.2), (x, 0, 9), [(0.0, 0.15), (0.0, 0.0)], SOOT, 28, caps=False)
    with t.fine():
        middle, r = FLANK[-1][1], FLANK[-1][0]
        for k in range(10):
            a = math.radians(36 * k + 18)
            y = 0.288 * math.sin(a)
            foot = Vector((x + 0.288 * math.cos(a), y, middle + math.sqrt(r**2 - y**2) + 0.014))
            t.bolts([foot], (0, y, r), BLACK, 0.015)
        t.box((x + 0.19, x + 0.206), (-0.042, 0.018), (2.63, 2.886), BLACK, 0.003)
        seam = [
            (x - 0.176, 0.02, 2.93),
            (x - 0.1735, 0.02, 3.2),
            (x - 0.169, 0.02, 3.45),
            (x - 0.171, 0.02, 3.69),
        ]
        t.rivets(strung(seam, 0.04), (-1, 0, 0), BLACK, 0.007)


def copper(t: Train) -> None:
    """The dome and the copper lapped from it over the end of the boiler, one skin dented by a hundred years of use."""
    middle, r = BOILER[0], BOILER[1] + 0.006

    def dome_far(p: Vector) -> float:
        across = math.hypot(p.x - DOME, p.y)
        if p.z <= LEVEL:
            return across - ROUND
        up = p.z - LEVEL
        k0 = math.hypot(across / ROUND, up / RISE)
        k1 = math.hypot(across / ROUND**2, up / RISE**2)
        return k0 * (k0 - 1) / k1

    def far(p: Vector) -> float:
        """How far a point is from the skin, dome and barrel flowing into each other."""
        a = dome_far(p)
        b = max(math.hypot(p.y, p.z - middle) - r, DOME + 0.25 - p.x)
        h = max(0.0, 0.13 - abs(a - b)) / 0.13
        return min(a, b) - h * h * 0.13 / 4

    def slope(p: Vector) -> Vector:
        e = 0.002
        return Vector(
            [
                (far(p + d) - far(p - d)) / (2 * e)
                for d in (Vector((e, 0, 0)), Vector((0, e, 0)), Vector((0, 0, e)))
            ]
        )

    def settled(p: Vector, dent: float = 1.0) -> Vector:
        for _ in range(4):
            g = slope(p)
            p = p - g * (far(p) / max(0.2, g.length_squared))
        low = 0.3 + 0.7 * min(1.0, max(0.0, (2.8 - p.z) / 0.45))
        soft = 0.011 * noise.noise(p * 4.3 + Vector((3, 1, 4))) + 0.006 * noise.noise(p * 9.1)
        return p + slope(p).normalized() * soft * low * dent

    def worn(p: Vector) -> Paint:
        """Copper here a little browner, there a little pinker."""
        return POLISHED_COPPER.shaded(
            1.0 + 0.13 * noise.noise(p * 2.7) + 0.06 * noise.noise(p * 7.9)
        )

    columns, rows = 100, 30
    low_ends = []
    for k in range(columns):
        a = math.tau * k / columns
        z, wide = SKIRT, ROUND
        if math.cos(a) > 0 and abs(ROUND * math.sin(a)) < r:
            for _ in range(12):
                z = middle + math.sqrt(max(0.0, r**2 - (wide * math.sin(a)) ** 2))
                wide = hull(z)
        low_ends.append((a, max(SKIRT, z)))
    grid = []
    for a, z0 in low_ends:
        start = math.asin(max(0.0, z0 - LEVEL) / RISE) if z0 > LEVEL else 0.0
        run = max(0.0, LEVEL - z0)
        whole = run + 0.63 * (math.pi / 2 - start)
        column = []
        for i in range(rows + 1):
            along = whole * i / rows
            if along < run:
                p = Vector((DOME + ROUND * math.cos(a), ROUND * math.sin(a), z0 + along))
            else:
                up = start + (along - run) / 0.63
                across = ROUND * math.cos(min(math.pi / 2, up))
                p = Vector(
                    (DOME + across * math.cos(a), across * math.sin(a), LEVEL + RISE * math.sin(up))
                )
            column.append(
                settled(p, 0.0 if i == 0 and z0 == SKIRT else 1.0)
                if i < rows
                else Vector((DOME, 0, LEVEL + RISE))
            )
        grid.append(column)
    for k in range(columns):
        here, there = grid[k], grid[(k + 1) % columns]
        for i in range(rows):
            corners = [here[i], there[i], there[i + 1], here[i + 1]]
            t.face(corners if i < rows - 1 else corners[:3], worn(here[i]))
    ahead = [k for k in range(-columns // 4, columns // 4 + 1) if low_ends[k % columns][1] > SKIRT]
    front = -1.449
    strips = []
    for k in ahead:
        foot = grid[k % columns][0]
        a = low_ends[k % columns][0]
        spot = Vector(
            (
                DOME + hull(low_ends[k % columns][1]) * math.cos(a),
                hull(low_ends[k % columns][1]) * math.sin(a),
                low_ends[k % columns][1],
            )
        )
        end = Vector((front, spot.y, spot.z))
        strip = []
        for i in range(8):
            q = end.lerp(spot, i / 8)
            strip.append(settled(q, 0.4 * min(1.0, max(0.0, (front - 0.02 - q.x) / 0.08))))
        strips.append([*strip, foot])
    for here, there in pairwise(strips):
        for i in range(8):
            corners = [here[i], there[i], there[i + 1], here[i + 1]]
            t.face(
                corners,
                worn(here[i]),
                (0, sum(p.y for p in corners), sum(p.z - middle for p in corners)),
            )
    with t.fine():
        seam = [grid[columns // 4 + 1][i] + Vector((0, 0.001, 0)) for i in range(rows - 4)]
        t.pipe(seam, 0.0022, COPPER.shaded(0.6), 5, 0)


TAILS = {
    (1, 1): (
        146.0,
        (
            (-0.748, 0.3),
            (-0.803, 0.175),
            (-0.861, 0.045),
            (-0.925, -0.075),
            (-1.008, -0.205),
            (-1.11, -0.35),
        ),
    ),
    (1, -1): (
        164.0,
        (
            (-0.776, 0.108),
            (-0.795, 0.005),
            (-0.813, -0.097),
            (-0.838, -0.2),
            (-0.872, -0.29),
            (-0.932, -0.425),
        ),
    ),
    (0, 1): (
        158.0,
        (
            (-0.771, 0.168),
            (-0.809, 0.047),
            (-0.857, -0.08),
            (-0.909, -0.198),
            (-0.961, -0.3),
            (-1.002, -0.375),
        ),
    ),
}
"""How the brass strips leave their wheels: up to where they follow them, in degrees, and on from there, from the axle.
The back one on the right hugs its wheel, the one on the left runs out from it."""


def splashers(t: Train) -> None:
    """The black splashers with a brass strip bent round the outer edge of each, running on down behind the wheel."""
    far, wide, inside, face = 0.798, 0.085, 0.6, 0.862

    def tarnish(p: Vector) -> float:
        return 1.0 + 0.16 * noise.noise(p * 5.3) + 0.12 * noise.noise(p * 17.0)

    def path(x: float, last: float, tail: Line, inset: float) -> Line:
        """The strip's outer edge, or a line so far inside it."""
        n = round((last - 18) / 4)
        turns = [math.radians(18 + (last - 18) * k / n) for k in range(n + 1)]
        line = [Vector((x + far * math.cos(a), WHEEL + far * math.sin(a))) for a in turns]
        line += [Vector((x + u, WHEEL + v)) for u, v in tail]
        out = []
        for k, at in enumerate(line):
            along = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
            out.append((at.x - along.y * inset, at.y + along.x * inset))
        return out

    for at, s in product((0, 1), (-1, 1)):
        x = WHEELS[at]
        last, tail = TAILS.get((at, s)) or TAILS[at, -s]
        outer, lower, under = (path(x, last, tail, inset) for inset in (0.0, wide, 0.012))
        rim, back, deep = s * face, s * (face - 0.009), s * inside
        with t.tinted(tarnish):
            for k in range(len(outer) - 1):
                (a, b), (c, d), (e, f), (g, h) = outer[k], outer[k + 1], lower[k], lower[k + 1]
                up = (a - e, 0, b - f)
                down = (e - a, 0, f - b)
                t.face([(a, rim, b), (c, rim, d), (g, rim, h), (e, rim, f)], OLD_BRASS, (0, s, 0))
                t.face([(a, rim, b), (c, rim, d), (c, back, d), (a, back, b)], OLD_BRASS, up)
                t.face([(e, rim, f), (g, rim, h), (g, back, h), (e, back, f)], OLD_BRASS, down)
                t.face(
                    [(a, back, b), (c, back, d), (g, back, h), (e, back, f)],
                    OLD_BRASS.shaded(0.6),
                    (0, -s, 0),
                )
        for k in range(len(outer) - 1):
            (a, b), (c, d), (e, f) = outer[k], outer[k + 1], lower[k]
            (m, q), (r, w) = under[k], under[k + 1]
            up = (a - e, 0, b - f)
            down = (e - a, 0, f - b)
            t.face([(a, deep, b), (c, deep, d), (c, back, d), (a, back, b)], LID, up)
            t.face([(m, deep, q), (r, deep, w), (r, back, w), (m, back, q)], LID, down)
            t.face([(a, deep, b), (c, deep, d), (r, deep, w), (m, deep, q)], LID, (0, -s, 0))
        for k, way in ((0, 1), (-1, -1)):
            (a, b), (e, f), (m, q) = outer[k], lower[k], under[k]
            t.face(
                [(a, back, b), (a, rim, b), (e, rim, f), (e, back, f)],
                OLD_BRASS,
                (way * 0.3, 0, -1),
            )
            t.face(
                [(a, deep, b), (a, back, b), (m, back, q), (m, deep, q)], LID, (way * 0.3, 0, -1)
            )
        ribs = arc(x, WHEEL, far - 0.012, 24.0, last - 3.0, 22)
        ribs += arc(x, WHEEL, 0.5, last - 3.0, 24.0, 22)
        t.sheet("side", ribs, sorted((deep, deep + s * 0.01)), LID)
        nails = path(x, last, tail, wide / 2)
        t.rivets(
            strung([(u, rim, v) for u, v in nails], 0.13), (0, s, 0), OLD_BRASS.shaded(0.8), 0.006
        )
    ends = (WHEELS[1] + 0.745, WHEELS[0] - 0.745)
    with t.both_sides():
        t.box(ends, (0.5, face - 0.009), (1.006, 1.02), LID, 0.002)
        with t.tinted(tarnish):
            for a, b in pairwise([ends[0] + (ends[1] - ends[0]) * k / 14 for k in range(15)]):
                t.box((a, b), (face - 0.009, face), (0.934, 1.02), OLD_BRASS)
        t.box((-0.066, 0.018), (0.594, 0.664), (1.02, 1.498), RED, 0.006)
        t.bolts([(-0.024, 0.664, z) for z in (1.07, 1.45)], (0, 1, 0), RED, 0.014)
        with t.fine():
            for y, z in ((0.72, 1.052), (0.79, 1.044)):
                t.tube((-0.4, y, z), (0.38, y, z), 0.008, IRON, 8)
                for x in (-0.31, 0.02, 0.27):
                    t.box(
                        (x - 0.016, x + 0.016),
                        (y - 0.016, y + 0.016),
                        (1.02, z + 0.013),
                        PLATE,
                        0.003,
                    )
                    t.bolts([(x, y, z + 0.013)], (0, 0, 1), IRON, 0.009)
            t.rivets(
                spaced((ends[0] + 0.05, 0.9, 1.02), (ends[1] - 0.05, 0.9, 1.02), 0.12),
                (0, 0, 1),
                PLATE,
                0.009,
            )


def frames(t: Train) -> None:
    """The bar frames inside the wheels, forged in one with their uprights, the axleboxes and the tie rods."""
    low, high = 0.498, 0.978
    posts = [
        (-1.735, 0.03),
        (-1.37, 0.07),
        (-1.014, 0.07),
        (-0.65, 0.06),
        (-0.02, 0.06),
        (0.6, 0.06),
    ]
    posts += [(0.985, 0.07), (1.341, 0.07), (1.795, 0.03)]
    windows = [
        rounded(rect(a + wa / 2, b - wb / 2, low + 0.066, high - 0.084), 0.045)
        for (a, wa), (b, wb) in pairwise(posts)
    ]
    with t.both_sides():
        t.sheet("side", rect(-1.75, 1.81, low, high), (0.505, 0.595), PLATE, windows, bevel=0.006)
        t.box((1.81, 2.934), (0.505, 0.595), (0.894, high), PLATE, 0.006)
        for x in WHEELS:
            t.box((x - 0.135, x + 0.135), (0.47, 0.63), (0.6, 0.86), PLATE.shaded(1.15), 0.01)
            t.turned((x, 0.63, WHEEL), (x, 9, WHEEL), [(0.0, 0.115), (0.03, 0.11)], PLATE, 24)
            with t.fine():
                t.bolts(
                    [(x + a, 0.63, z) for a in (-0.1, 0.1) for z in (0.63, 0.83)],
                    (0, 1, 0),
                    IRON,
                    0.013,
                )
                t.box((x - 0.15, x + 0.15), (0.5, 0.6), (0.47, 0.5), PLATE, 0.004)
                for a in (-0.12, 0.12):
                    t.tube((x + a, 0.55, 0.44), (x + a, 0.55, 0.5), 0.012, IRON, 8)
                    t.bolts([(x + a, 0.55, 0.47)], (0, 0, -1), IRON, 0.022)
        with t.fine():
            t.tube((-1.05, 0.57, 0.445), (1.02, 0.57, 0.445), 0.015, PLATE, 10)
            for x in (-0.72, -0.58, 0.53, 0.67):
                t.turned(
                    (x - 0.02, 0.57, 0.445), (9, 0.57, 0.445), [(0, 0.036), (0.04, 0.036)], IRON, 6
                )
            for x, _ in posts[3:6]:
                t.bolts([(x, 0.595, z) for z in (0.53, 0.935)], (0, 1, 0), IRON, 0.016)


def cylinders(t: Train) -> None:
    """The bottom of the casing round the two cylinders under the smokebox, with their drain cocks."""
    trough = [(0.56, 1.0), (0.56, 0.82), (0.53, 0.75), (0.46, 0.69), (0.34, 0.655), (0.0, 0.645)]
    trough += [(-y, z) for y, z in trough[-2::-1]]
    t.loft([[(x, y, z) for y, z in trough] for x in (1.79, 2.72)], PLATE)
    row = strung([(2.72, 0.95 * y, z + 0.03) for y, z in trough[1:-1]], 0.07)
    t.rivets(row, (1, 0, 0), PLATE, 0.013)
    with t.fine():
        for y in (-0.36, 0.36):
            t.tube((2.5, y, 0.66), (2.5, y, 0.56), 0.014, IRON, 8)
            t.box((2.47, 2.53), (y - 0.02, y + 0.02), (0.58, 0.62), BRASS, 0.004)
        t.tube((2.5, -0.5, 0.6), (2.5, 0.5, 0.6), 0.008, IRON, 8)


def motion(t: Train) -> None:
    """What the cylinders drive, lying a little uphill between the frames: slide bars, crossheads and rods to the
    cranks of the back axle, and beside them the eccentrics that work the valves."""
    axle, throw = WHEELS[1], 0.23
    rise = (1.04 - WHEEL) / (2.67 - axle)
    for y, turn in ((-0.27, CRANK + 180.0), (0.27, CRANK + 90.0)):
        a = math.radians(turn)
        pin = (axle + throw * math.cos(a), WHEEL + throw * math.sin(a))
        cross = pin[0] + 2.0
        head = (cross, WHEEL + rise * (cross - axle))

        def on_axis(x: float, lift: float = 0.0, y: float = y) -> tuple[float, float, float]:
            return (x, y, WHEEL + rise * (x - axle) + lift)

        gland = [(0, 0.2), (0.03, 0.2), (0.035, 0.1), (0.1, 0.07)]
        t.turned(on_axis(1.79), on_axis(1.0), gland, IRON, 16)
        t.tube(on_axis(1.7), on_axis(cross), 0.028, STEEL, 10)
        for lift in (-0.12, 0.12):
            t.bar([on_axis(0.62, lift), on_axis(1.74, lift)], 0.06, 0.035, STEEL.shaded(0.8))
        block = (head[1] - 0.1, head[1] + 0.1)
        t.box((cross - 0.09, cross + 0.09), (y - 0.05, y + 0.05), block, IRON, 0.008)
        t.strap_rod(pin, head, y - 0.035, STEEL.shaded(0.85), 0.04, (0.24, 0.15, 0.07))
        for side in (-0.065, 0.065):
            web = arc(axle, WHEEL, 0.12, turn + 60.0, turn + 300.0, 8)
            web += arc(*pin, 0.09, turn - 70.0, turn + 70.0, 6)
            t.sheet("side", web, (y + side - 0.025, y + side + 0.025), IRON)
        t.tube((pin[0], y - 0.05, pin[1]), (pin[0], y + 0.05, pin[1]), 0.055, STEEL, 12)
    t.box((0.58, 0.63), (-0.505, 0.505), (0.8, 1.06), PLATE, 0.005)
    for k, y in enumerate((-0.12, -0.05, 0.05, 0.12)):
        a = math.radians(70 * k + 20)
        at = Vector((axle + 0.055 * math.cos(a), y, WHEEL + 0.055 * math.sin(a)))
        disc = [(0, 0.125), (0.044, 0.125)]
        t.turned(at - Vector((0, 0.022, 0)), at + Vector((0, 1, 0)), disc, IRON, 16)
        with t.fine():
            t.tube(
                at + Vector((0.1, 0, 0.02)), (-0.12, y, 0.86 + 0.05 * (-1) ** k), 0.014, STEEL, 8
            )
    t.tube((-0.1, -0.5, 1.0), (-0.1, 0.5, 1.0), 0.03, IRON, 10)


def ashpan(t: Train) -> None:
    """The firebox under the footplate: riveted plates, then a round ashpan with a row of air holes, and the pipes beside."""
    at, up = (DOME, 0, 0), (DOME, 0, 9)
    black = PLATE.shaded(0.85)
    drum = [
        (0.28, 0.0),
        (0.28, 0.575),
        (0.29, 0.585),
        (0.68, 0.585),
        (0.685, 0.625),
        (0.715, 0.625),
        (0.72, 0.6),
        (1.0, 0.6),
    ]
    t.turned(at, up, drum, black, 40, caps=False)

    def out(p: Vector) -> tuple[float, float, float]:
        return (p.x - DOME, p.y, 0.0)

    t.rivets(around((DOME, 0, 0.33), (0, 0, 1), 0.585, 44), out, black, 0.012)
    t.rivets(around((DOME, 0, 0.75), (0, 0, 1), 0.6, 44), out, black, 0.012)
    with t.fine():
        for p in around((DOME, 0, 0.61), (0, 0, 1), 0.584, 40):
            way = Vector(out(p)).normalized()
            t.turned(p, p + way, [(0.0, 0.018), (0.002, 0.018)], SOOT, 10)
        for turn in range(20, 360, 40):
            a = math.radians(turn)
            for da in (-0.07, 0.07):
                spots = [
                    (DOME + 0.6 * math.cos(a + da), 0.6 * math.sin(a + da), z) for z in (0.82, 0.93)
                ]
                t.bolts(spots, out, black, 0.016)
    with t.both_sides():
        t.sheet(
            "side",
            rect(-2.95, -1.75, 0.55, 0.94),
            (0.6, 0.615),
            black,
            [rect(-2.9, -1.8, 0.6, 0.89, 0.03)],
        )
        t.pipe(
            [(-2.2, 0.8, 0.98), (-2.2, 0.8, 0.86), (-1.97, 0.8, 0.5), (-1.84, 0.8, 0.15)],
            0.021,
            PLATE,
            10,
            0.12,
        )
        feed = [
            (-1.62, 0.7, 0.4),
            (-2.5, 0.7, 0.36),
            (-3.02, 0.7, 0.36),
            (-3.1, 0.7, 0.44),
            (-3.1, 0.7, 0.62),
            (-3.3, 0.7, 0.66),
        ]
        t.pipe(feed, 0.032, PLATE, 12, 0.09)
        with t.fine():
            for x in (-2.0, -2.85):
                t.turned((x, 0.7, 0.383), (9, 0.7, 0.383), [(0.0, 0.05), (0.03, 0.05)], PLATE, 6)
            t.pipe(
                [(-2.55, 0.72, 0.98), (-2.55, 0.72, 0.52), (-2.7, 0.72, 0.42)],
                0.012,
                COPPER,
                8,
                0.05,
            )
            t.box((-2.58, -2.52), (0.695, 0.745), (0.66, 0.74), BRASS, 0.006)
            t.tube((-2.55, 0.745, 0.7), (-2.55, 0.8, 0.7), 0.008, BRASS, 8)


def firebox(t: Train) -> None:
    """The firebox above the floor: black plates under the copper, red beside the boiler, and the firehole's door."""
    at, up = (DOME, 0, 0), (DOME, 0, 9)
    black = PLATE.shaded(0.9)
    t.turned(at, up, [(1.0, 0.64), (1.535, 0.64)], black, 48, caps=False)
    hoop = [
        (1.525, 0.64),
        (1.53, 0.664),
        (1.545, 0.664),
        (1.55, 0.655),
        (1.66, 0.655),
        (1.665, 0.66),
        (1.69, 0.66),
        (1.695, 0.655),
        (1.801, 0.655),
    ]
    t.turned(at, up, hoop, black, 48, caps=False)
    # Beside the boiler the plates are painted as it is.
    t.turned(
        at, up, [(1.0, 0.6625), (1.806, 0.6625)], RED, 20, caps=False, start=-78.0, sweep=156.0
    )
    for s in (-1, 1):
        a = math.radians(78.0)
        edge = Vector((DOME + 0.668 * math.cos(a), s * 0.668 * math.sin(a), 0))
        with t.fine():
            t.bar(
                [edge + Vector((0, 0, 1.0)), edge + Vector((0, 0, 1.8))],
                0.03,
                0.008,
                BLACK,
                up=(edge.x - DOME, edge.y, 0),
            )
    # The copper's lower edge, turned in over the plates.
    rim = [(1.802, 0.65), (1.797, 0.6665), (1.805, 0.6675), (1.815, 0.666)]
    t.turned(at, up, rim, POLISHED_COPPER.shaded(0.9), 96, start=78.0, sweep=204.0)

    def out(p: Vector) -> tuple[float, float, float]:
        return (p.x - DOME, p.y, 0.0)

    ring = [p for p in around((DOME, 0, 1.07), (0, 0, 1), 0.64, 26) if p.x < DOME + 0.2]
    t.rivets(ring, out, black.shaded(1.2), 0.02)
    for z, r, n in ((1.505, 0.64, 60), (1.72, 0.655, 40)):
        t.rivets(
            [p for p in around((DOME, 0, z), (0, 0, 1), r, n) if p.x < DOME],
            out,
            black.shaded(1.2),
            0.012,
        )
    with t.fine():
        firehole(t)


def firehole(t: Train) -> None:
    """The firehole's door on the back of the firebox, hung on two long straps, with rows of holes for the air, and the
    latch it is held shut by."""
    x, level = DOME - 0.625, 1.3
    away = (-1, 0, 0)
    black = PLATE.shaded(0.9)

    def oval(wide: float, high: float, cut: float) -> Line:
        """An oval cut off upright at both its sides."""
        points = [
            (wide * math.cos(math.tau * k / 28), high * math.sin(math.tau * k / 28))
            for k in range(28)
        ]
        return [(max(-cut, min(cut, y)), level + z) for y, z in points]

    t.sheet("front", oval(0.19, 0.175, 0.19), (x - 0.03, x + 0.02), black, bevel=0.005)
    nails = [p for p in oval(0.175, 0.16, 0.2) if abs(p[1] - level) > 0.1]
    t.rivets([(x - 0.03, y, z) for y, z in nails], away, black.shaded(1.4), 0.0125)
    t.sheet(
        "front", oval(0.165, 0.148, 0.135), (x - 0.05, x - 0.03), black.shaded(1.3), bevel=0.004
    )
    pin = -0.2
    for z in (level + 0.092, level - 0.092):
        t.box((x - 0.062, x - 0.05), (pin, 0.115), (z - 0.02, z + 0.02), black.shaded(1.5), 0.003)
        t.turned(
            (x - 0.052, pin, z - 0.045),
            (x - 0.052, pin, 9),
            [(0, 0.0235), (0.09, 0.0235)],
            black,
            12,
        )
        t.box((x - 0.05, x + 0.03), (pin - 0.075, pin), (z - 0.026, z + 0.026), black, 0.005)
        t.rivets([(x - 0.05, pin - 0.055, z)], away, black.shaded(1.4), 0.014)
        t.rivets([(x - 0.062, y, z) for y in (-0.055, 0.035, 0.092)], away, WORN, 0.0125)
    t.tube((x - 0.052, pin, level - 0.15), (x - 0.052, pin, level + 0.16), 0.012, IRON, 10)
    nut(
        t,
        Vector((x - 0.052, pin, level + 0.155)),
        Vector((x - 0.052, pin, level + 0.178)),
        0.017,
        IRON,
    )
    for z, ys in (
        (level + 0.046, [0.1 - 0.024 * k for k in range(7)]),
        (level + 0.002, [-0.02 - 0.03 * k for k in range(4)]),
        (level - 0.048, [0.095 - 0.024 * k for k in range(7)]),
    ):
        for y in ys:
            t.turned((x - 0.05, y, z), (-9, y, z), [(0, 0.0085), (0.0015, 0.0085)], SOOT, 8)
    hub = [(0, 0.024), (0.008, 0.024), (0.01, 0.014), (0.02, 0.013), (0.026, 0.006)]
    t.turned((x - 0.05, 0.045, level), (-9, 0.045, level), hub, WORN, 12)
    t.bar(
        [
            (x - 0.058, 0.045, level),
            (x - 0.06, 0.12, level + 0.012),
            (x - 0.052, 0.19, level + 0.02),
        ],
        0.009,
        0.02,
        WORN,
    )
    t.box((x - 0.07, x + 0.03), (0.175, 0.2), (level - 0.05, level + 0.075), black, 0.004)
    t.pipe(
        [(x - 0.06, 0.188, level), (x - 0.1, 0.225, level - 0.01), (x - 0.09, 0.26, level - 0.05)],
        0.0095,
        IRON,
        8,
        0.03,
    )


def footplate(t: Train) -> None:
    """The floor and the red sheets either side of it, black edged, with a pillar at each end under a brass knob."""
    back, fore, seam, half, top = -3.475, -1.994, -2.797, 0.95, 1.944
    floor = [
        (back, -half),
        (fore, -half),
        (fore, -0.6),
        (-1.66, -0.6),
        (-1.66, 0.6),
        (fore, 0.6),
        (fore, half),
        (back, half),
    ]
    t.sheet("top", floor, (FLOOR - 0.018, FLOOR), WORN.shaded(0.8), [circle(DOME, 0.0, 0.645, 36)])
    t.box((back, back + 0.07), (-0.88, 0.88), (0.72, FLOOR - 0.018), PLATE, 0.008)
    t.box((back + 0.001, back + 0.12), (-0.13, 0.13), (0.76, 0.9), IRON, 0.008)
    with t.fine():
        t.tube((back + 0.05, 0, 0.7), (back + 0.05, 0, 1.05), 0.026, IRON, 12)
        t.ball((back + 0.05, 0, 1.055), 0.034, IRON, 12)
        rng = random.Random(9)
        for _ in range(26):
            spot = Vector((rng.uniform(-3.4, -2.98), rng.gauss(0.0, 0.25), FLOOR + 0.008))
            t.lump(spot, rng.uniform(0.008, 0.02), Paint((30, 30, 32), "matte"), rng)
    with t.both_sides():
        gap = rounded(
            [
                (back + 0.022, 1.33),
                (back + 0.085, 1.33),
                (back + 0.085, 1.77),
                (back + 0.022, 1.77),
            ],
            (0.008, 0.055, 0.055, 0.008),
        )
        plate = rect(back + 0.012, fore, FLOOR - 0.012, top)
        t.sheet("side", plate, (half - 0.012, half), RED, [gap])
        t.sheet("side", plate, (half - 0.014, half - 0.012), PLATE, [gap])
        with t.fine():
            t.pipe([(u, half, v) for u, v in gap], 0.0085, BLACK, 6, 0, closed=True)
        for (a, b), hole in (((back + 0.012, seam), True), ((seam, fore), False)):
            rim = rect(a, b, FLOOR - 0.012, top)
            field = rect(a + (0.1 if hole else 0.045), b - 0.04, FLOOR + 0.045, top - 0.06)
            with t.fine():
                t.sheet("side", rim, (half, half + 0.002), BLACK, [field, gap] if hole else [field])
            left, right = field[0][0] + 0.055, field[1][0] - 0.055
            line = rect(left, right, FLOOR + 0.115, top - 0.13, 0.06)
            with t.fine():
                t.lining("left", half, line, 0.034, BLACK)
        with t.fine():
            t.tube((back + 0.01, half, top), (fore, half, top), 0.0135, BLACK, 10)
        t.box(
            (back, fore + 0.02),
            (half - 0.02, half + 0.036),
            (FLOOR - 0.03, FLOOR - 0.012),
            WORN.shaded(0.75),
            0.003,
        )
        with t.fine():
            for x in (back + 0.012, seam, fore - 0.006):
                t.tube(
                    (x, half + 0.003, FLOOR - 0.03),
                    (x, half + 0.003, top + 0.012),
                    0.0165,
                    BLACK,
                    12,
                )
            for x in (back + 0.012, fore - 0.006):
                knob = [
                    (0.0, 0.021),
                    (0.008, 0.02),
                    (0.012, 0.012),
                    (0.034, 0.011),
                    (0.04, 0.032),
                    (0.046, 0.036),
                    (0.056, 0.031),
                    (0.064, 0.0),
                ]
                t.turned(
                    (x, half + 0.003, top + 0.01), (x, half + 0.003, 9), knob, BRASS, 14, caps=False
                )
            t.bolts(
                spaced(
                    (back + 0.09, half + 0.02, FLOOR - 0.012),
                    (fore - 0.06, half + 0.02, FLOOR - 0.012),
                    0.17,
                ),
                (0, 0, 1),
                IRON,
                0.01,
            )
            for x in (seam - 0.03, seam + 0.03):
                t.rivets(
                    spaced((x, half + 0.002, 1.05), (x, half + 0.002, 1.9), 0.12),
                    (0, 1, 0),
                    BLACK,
                    0.0065,
                )
        sandbox(t, fore)
        step(t, back)


def sandbox(t: Train, back: float) -> None:
    """The red sandbox between the sheet and the back wheel, cut away round the splasher, its lid on top."""
    fore, high, r = back + 0.333, 1.714, 0.812
    x, inside, face = WHEELS[1], 0.63, 0.924
    first = math.acos((fore - x) / r)
    last = math.pi - math.asin((FLOOR - 0.012 - WHEEL) / r)
    bow = [
        (
            x + r * math.cos(first + (last - first) * k / 9),
            WHEEL + r * math.sin(first + (last - first) * k / 9),
        )
        for k in range(10)
    ]
    shape = [(back, FLOOR - 0.012), (back, high), (fore, high), *bow]
    t.sheet("side", shape, (inside, face), RED)
    small = [
        (back + 0.018, FLOOR + 0.012),
        (back + 0.018, high - 0.022),
        (fore - 0.018, high - 0.022),
    ]
    small += [(u - 0.016, v + 0.008) for u, v in bow]
    with t.fine():
        t.sheet("side", shape, (face, face + 0.002), BLACK, [small])
    t.box((back, fore + 0.012), (inside - 0.01, face + 0.012), (high, high + 0.014), BLACK, 0.004)
    lid = [
        (0.0, 0.082),
        (0.018, 0.082),
        (0.024, 0.076),
        (0.026, 0.02),
        (0.04, 0.018),
        (0.052, 0.024),
        (0.06, 0.016),
        (0.063, 0.0),
    ]
    t.turned((back + 0.17, 0.78, high + 0.012), (back + 0.17, 0.78, 9), lid, BLACK, 24, caps=False)
    with t.fine():
        t.bolts(
            [
                (back + 0.17 + a, 0.78 + b, high + 0.014)
                for a in (-0.13, 0.13)
                for b in (-0.11, 0.11)
            ],
            (0, 0, 1),
            IRON,
            0.011,
        )


def step(t: Train, back: float) -> None:
    """The step under the footplate's corner, a tread on a red hanger."""
    edge = back + 0.012
    shape = [
        (edge, 0.978),
        (edge + 0.324, 0.978),
        (edge + 0.282, 0.792),
        (edge + 0.27, 0.432),
        (edge + 0.054, 0.432),
        (edge + 0.042, 0.792),
    ]
    t.sheet("side", shape, (0.915, 0.936), BLACK, bevel=0.003)
    middle = (edge + 0.162, 0.72)
    small = [
        (middle[0] + (u - middle[0]) * 0.86, middle[1] + (v - middle[1]) * 0.93) for u, v in shape
    ]
    t.sheet("side", small, (0.936, 0.939), RED)
    t.box((back, back + 0.4), (0.78, 1.06), (0.39, 0.412), WORN.shaded(0.8), 0.005)
    t.box((back + 0.06, back + 0.29), (0.86, 0.94), (0.412, 0.44), BLACK, 0.006)
    t.bolts(
        [
            (edge + u, 0.939, v)
            for u, v in ((0.05, 0.94), (0.27, 0.94), (0.075, 0.82), (0.25, 0.82))
        ],
        (0, 1, 0),
        BLACK,
        0.013,
    )
    t.bolts([(edge + u, 0.939, 0.47) for u in (0.09, 0.16, 0.23)], (0, 1, 0), BLACK, 0.011)
    with t.fine():
        for y in [0.8 + 0.03 * k for k in range(9)]:
            t.box((back + 0.02, back + 0.38), (y - 0.003, y + 0.003), (0.412, 0.416), WORN)


def front(t: Train) -> None:
    """The timber beam with the red plank and the number on it, the buffers and the hook, the plates beside the smokebox
    with a sandbox under each, and the forked guard irons."""
    face, fore, high, low = 3.08, 3.116, 1.178, 0.762
    t.box((2.934, face), (-1.09, 1.09), (low, high), BLACK, 0.01)
    plank, deep = 0.733, (0.78, 1.17)
    t.box((face, fore), (-plank, plank), deep, BEAM_RED, 0.004)
    inner = rect(-plank + 0.012, plank - 0.012, deep[0] + 0.012, deep[1] - 0.012)
    with t.fine():
        t.lining("front", fore, inner, 0.011, Paint((222, 190, 128)))
        t.lining(
            "front",
            fore,
            [(-plank + 0.02, 0.962), (plank - 0.02, 0.957)],
            0.003,
            BEAM_RED.shaded(0.4),
            closed=False,
        )
        t.lining(
            "front",
            fore,
            [(-plank + 0.02, 0.89), (plank - 0.02, 0.893)],
            0.002,
            BEAM_RED.shaded(0.5),
            closed=False,
        )
    gold, dark = Paint((226, 190, 104), "metal"), BEAM_RED.shaded(0.45)
    with t.fine():
        t.lettering("N", "front", fore, (-0.44, 0.976), 0.187, gold, "block", 0.165, dark, 0.008)
        t.lettering("3", "front", fore, (0.345, 0.976), 0.182, gold, "block", 0.13, dark, 0.008)
        t.sheet(
            "front",
            circle(-0.278, 1.026, 0.046, 28),
            (fore, fore + 0.008),
            gold,
            [circle(-0.278, 1.026, 0.023, 28)],
        )
        spots = [
            (-0.505, 0.91),
            (-0.505, 1.045),
            (-0.375, 0.91),
            (-0.375, 1.045),
            (0.36, 0.905),
            (0.36, 1.05),
            (0.39, 0.95),
        ]
        t.rivets([(fore + 0.008, y, z) for y, z in spots], (1, 0, 0), gold.shaded(0.8), 0.006)
        for y in (-0.625, 0.625):
            for z, lean in ((0.885, 4.0), (1.088, -3.0)):
                with t.moved(fore, y, z, lean, "X"):
                    t.box(
                        (0.0, 0.012), (-0.046, 0.046), (-0.046, 0.046), BEAM_RED.shaded(0.92), 0.004
                    )
                    t.turned(
                        (0.012, 0, 0),
                        (9, 0, 0),
                        [(0, 0.026), (0.024, 0.025)],
                        BEAM_RED.shaded(0.92),
                        6,
                    )
                    t.tube((0.03, 0, 0), (0.046, 0, 0), 0.013, BEAM_RED.shaded(0.85), 10)
    t.hook(fore, 0.962, 1, IRON, square=False)
    t.links([(fore + 0.215, 0, 0.985), (fore + 0.222, 0, 0.52)], IRON, 0.25, 0.0155)
    buffers(t, face, 1, 1.012)
    with t.both_sides():
        with t.fine():
            t.box((2.96, 3.05), (1.09, 1.098), (low + 0.03, high - 0.03), IRON, 0.003)
            t.bolts([(3.005, 1.098, v) for v in (0.84, 0.97, 1.1)], (0, 1, 0), IRON, 0.014)
        platform(t)
    y = 0.62
    t.box((2.955, 3.055), (y - 0.055, y + 0.055), (high, high + 0.014), PLATE, 0.003)
    socket, hole = rect(2.968, 3.042, y - 0.037, y + 0.037), rect(2.984, 3.026, y - 0.02, y + 0.02)
    t.sheet("top", socket, (high + 0.014, high + 0.075), PLATE, [hole])


def buffers(t: Train, face: float, way: int, z: float, long: float = 1.0) -> None:
    """The two buffers on a beam, forward (way 1) or back (-1): a cast base with its bolts, a housing `long` times as
    long as the engine's and a flat head."""
    casing = [
        (0.0, 0.152),
        (0.016, 0.15),
        (0.026, 0.136),
        (0.045, 0.128),
        (0.105, 0.124),
        (0.109, 0.134),
    ]
    casing += [
        (0.128, 0.134),
        (0.132, 0.122),
        (0.212, 0.122),
        (0.216, 0.13),
        (0.232, 0.13),
        (0.236, 0.12),
        (0.236, 0.099),
    ]
    head = [
        (0.3, 0.09),
        (0.312, 0.11),
        (0.326, 0.164),
        (0.333, 0.17),
        (0.346, 0.17),
        (0.354, 0.162),
        (0.36, 0.13),
    ]
    more = 0.376 * (long - 1.0)
    casing = [(d if d < 0.1 else d + more, r) for d, r in casing]
    head = [(d + more, r) for d, r in [*head, (0.3625, 0.0)]]
    corners = [(a, b) for a in (-0.142, 0.142) for b in (-0.138, 0.133)]
    with t.both_sides():
        y = 0.888
        base = sorted((face, face + way * 0.022))
        t.box(base, (y - 0.175, y + 0.175), (z - 0.17, z + 0.165), BLACK, 0.006)
        foot, away = (face + way * 0.018, y, z), (face + way * 9, y, z)
        t.turned(foot, away, casing, BLACK, 26, caps=False)
        t.turned(foot, away, [(0.23 + more, 0.098), (0.31 + more, 0.098)], WORN, 20, caps=False)
        t.turned((face + way * 0.0135, y, z), away, head, IRON, 32, caps=False)
        t.bolts([(face + way * 0.022, y + a, z + b) for a, b in corners], (way, 0, 0), IRON, 0.021)
        with t.fine():
            for a, b in corners:
                t.tube(
                    (face + way * 0.022, y + a, z + b),
                    (face + way * 0.06, y + a, z + b),
                    0.011,
                    IRON,
                    8,
                )


def platform(t: Train) -> None:
    """The plate beside the smokebox on one side, what is bolted to it, and what hangs under it."""
    rim = [(1.9, 0.872), (2.19, 0.88), (2.49, 0.888), (2.71, 0.74), (2.934, 0.683)]
    t.sheet("top", [(1.8, 0.5), (1.8, 0.872), *rim, (2.934, 0.5)], (0.988, 1.0), PLATE.shaded(0.8))
    t.bar([(u, v - 0.006, 0.975) for u, v in [(1.8, 0.872), *rim]], 0.012, 0.05, BLACK)
    box = [(1.973, 0.95), (2.498, 0.95), (2.498, 0.765), (2.208, 0.585), (1.973, 0.585)]
    red = [(2.018, 0.93), (2.454, 0.93), (2.454, 0.788), (2.196, 0.628), (2.018, 0.628)]
    t.sheet("side", box, (0.6, 0.884), BLACK, bevel=0.004)
    t.sheet("side", red, (0.884, 0.887), RED)
    edge = [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(box, red, strict=True)]
    t.rivets(
        strung([(u, 0.884, v) for u, v in edge], 0.052, True), (0, 1, 0), BLACK.shaded(1.3), 0.0075
    )
    lid = [
        (0.0, 0.095),
        (0.012, 0.095),
        (0.016, 0.086),
        (0.034, 0.084),
        (0.04, 0.078),
        (0.042, 0.0),
    ]
    t.turned((2.304, 0.735, 1.0), (2.304, 0.735, 9), lid, PLATE, 28, caps=False)
    with t.fine():
        t.box((2.23, 2.378), (0.722, 0.748), (1.042, 1.054), IRON, 0.003)
        t.bolts([(2.304, 0.735, 1.054)], (0, 0, 1), IRON, 0.016)
        t.links(
            [(2.38, 0.735, 1.05), (2.41, 0.77, 1.012), (2.47, 0.78, 1.008)], IRON, 0.032, 0.0035
        )
        t.box((2.03, 2.13), (0.72, 0.82), (1.0, 1.012), PLATE, 0.003)
        t.turned(
            (2.08, 0.77, 1.012),
            (2.08, 0.77, 9),
            [
                (0, 0.032),
                (0.022, 0.032),
                (0.023, 0.027),
                (0.045, 0.027),
                (0.046, 0.031),
                (0.066, 0.03),
            ],
            IRON,
            6,
        )
        t.tube((2.08, 0.77, 1.07), (2.08, 0.77, 1.1), 0.013, IRON, 10)
        t.bolts(
            [
                (1.87, 0.8, 1.0),
                (1.87, 0.69, 1.0),
                (2.44, 0.67, 1.0),
                (2.54, 0.76, 1.0),
                (2.66, 0.71, 1.0),
                (2.84, 0.64, 1.0),
            ],
            (0, 0, 1),
            IRON,
            0.018,
        )
        t.tube((2.6, 0.67, 1.0), (2.6, 0.67, 1.06), 0.011, BRASS, 8)
        t.tube((2.6, 0.645, 1.055), (2.6, 0.7, 1.055), 0.007, BRASS, 8)
        t.box((2.56, 2.64), (0.64, 0.7), (1.0, 1.008), PLATE, 0.002)
    fork = [
        (2.775, 0.965),
        (2.72, 0.86),
        (2.514, 0.625),
        (2.36, 0.38),
        (2.302, 0.24),
        (2.284, 0.13),
        (2.306, 0.062),
    ]
    t.bar([(u, 0.8, v) for u, v in fork], 0.052, 0.024, PLATE, up=(1, 0, 0.2))
    leg = [(2.262, 0.8, 0.6), (2.268, 0.8, 0.44), (2.303, 0.8, 0.25)]
    t.bar(leg, 0.05, 0.022, PLATE, up=(1, 0, 0.2))
    sand = [(2.09, 0.81, 0.59), (2.06, 0.81, 0.47), (1.86, 0.81, 0.27), (1.7, 0.81, 0.14)]
    t.pipe(sand, 0.024, PLATE, 12, 0.12)
    with t.fine():
        t.turned(
            (2.09, 0.81, 0.585),
            (2.09, 0.81, -9),
            [(0, 0.045), (0.014, 0.045), (0.018, 0.03), (0.04, 0.028)],
            PLATE,
            16,
        )


def handwheel(t: Train, at: Vector, way: Vector, r: float, paint: Paint, spokes: int = 4) -> None:
    """A small wheel to turn by hand, its face towards `way`."""
    with leaning(t, Vector(at), Vector(way).normalized()):
        rim = circle(0.0, r, 0.13 * r, 6)
        t.turned((0, 0, 0), (0, 0, 1), rim, paint, 20 if r < 0.12 else 30, closed=True)
        for k in range(spokes):
            a = math.tau * (k + 0.4) / spokes
            t.tube((0, 0, -0.1 * r), (r * math.cos(a), r * math.sin(a), 0), 0.085 * r, paint, 6)
        boss = [
            (-0.3 * r, 0.24 * r),
            (0.12 * r, 0.24 * r),
            (0.2 * r, 0.12 * r),
            (0.36 * r, 0.1 * r),
        ]
        t.turned((0, 0, 0), (0, 0, 1), boss, paint, 10)


def nut(t: Train, a: Point, b: Point, r: float, paint: Paint = IRON) -> None:
    """A hexagon nut on a pipe or a spindle, from one spot to another."""
    t.turned(a, b, [(0.0, r), ((Vector(b) - Vector(a)).length, r)], paint, 6)


def safety_valves(t: Train) -> None:
    """The brass bell on top of the dome with a short column before and behind it, the lever lying over all three and
    the spring balance at each of its ends."""
    x = -2.225
    at, up = (x, 0, 0), (x, 0, 9)
    base, rim = over_dome(x, 0.165), over_dome(x, 0.246)
    bell = [(rim + 0.004, 0.246), (rim + 0.018, 0.244), (over_dome(x, 0.2) + 0.02, 0.2)]
    bell += [
        (base + 0.02, 0.172),
        (base + 0.034, 0.1665),
        (3.05, 0.1635),
        (3.114, 0.158),
        (3.156, 0.148),
    ]
    bell += [(3.19, 0.132), (3.222, 0.107), (3.246, 0.078), (3.262, 0.044), (3.268, 0.0)]
    t.turned(at, up, bell, BRIGHT_BRASS, 32, caps=False)
    column = [
        (3.12, 0.04),
        (3.22, 0.037),
        (3.25, 0.037),
        (3.262, 0.045),
        (3.268, 0.057),
        (3.278, 0.058),
    ]
    column += [(3.281, 0.052), (3.279, 0.034), (3.24, 0.03)]
    for u in (-2.114, -2.336):
        t.turned((u, 0, 0), (u, 0, 9), column, BRIGHT_BRASS, 16, caps=False)
        t.turned((u, 0, 0), (u, 0, 9), [(3.255, 0.03), (3.255, 0.0)], SOOT, 12, caps=False)
    front, rear = -1.677, -2.771
    lever = [
        (rear - 0.026, 3.366),
        (rear + 0.07, 3.361),
        (x, 3.355),
        (front - 0.07, 3.359),
        (front + 0.026, 3.364),
    ]
    lever += [
        (front + 0.026, 3.38),
        (front - 0.07, 3.378),
        (x, 3.401),
        (rear + 0.07, 3.38),
        (rear - 0.026, 3.383),
    ]
    with t.fine():
        t.sheet("side", lever, (-0.0095, 0.0095), Paint((58, 58, 64), "iron"), bevel=0.003)
        for k in range(10):
            a = math.radians(36 * k + 18)
            u, y = x + 0.216 * math.cos(a), 0.216 * math.sin(a)
            nut(t, (u, y, over_dome(u, y) + 0.012), (u, y, over_dome(u, y) + 0.036), 0.0165)
        for u, r, wide, half, top, pin in (
            (-2.114, 0.0105, 0.016, 0.021, 3.386, 0.011),
            (x, 0.0155, 0.021, 0.026, 3.396, 0.0135),
            (-2.336, 0.0105, 0.016, 0.021, 3.386, 0.011),
        ):
            t.tube((u, 0, 3.25), (u, 0, 3.345), r, IRON, 10)
            t.box((u - wide, u + wide), (-half, half), (3.334, top), IRON, 0.003)
            nut(t, (u, -half - 0.011, 3.374), (u, half + 0.011, 3.374), pin)
        balance(t, front, 1)
        balance(t, rear, -1)


def balance(t: Train, x: float, way: int) -> None:
    """A spring balance: a wheel over the lever's end on a thin screw, the brass barrel with the spring in it, and the
    fork that holds it to an eye in a square hole in the dome."""
    at, up = (x, 0, 0), (x, 0, 9)
    seat = over_dome(x, 0.0)
    barrel = [
        (2.828, 0.024),
        (2.83, 0.036),
        (2.846, 0.0365),
        (2.851, 0.032),
        (3.088, 0.032),
        (3.092, 0.0365),
    ]
    barrel += [(3.108, 0.0365), (3.112, 0.031), (3.113, 0.0)]
    t.turned(at, up, barrel, BRIGHT_BRASS, 16, caps=False)
    with t.fine():
        handwheel(t, (x, 0, 3.396), (0, 0, 1), 0.045, Paint((196, 132, 88), "metal"), 5)
        screw = [(3.165 + 0.0068 * k, 0.0085 if k % 2 else 0.0066) for k in range(33)]
        t.turned(at, up, screw, IRON, 8, caps=False)
        gland = [(3.11, 0.021), (3.128, 0.021), (3.134, 0.0155), (3.156, 0.0145), (3.166, 0.009)]
        t.turned(at, up, gland, IRON, 12)
        for z in (3.06, 3.07, 2.875):
            line = [(z - 0.002, 0.032), (z, 0.0335), (z + 0.002, 0.032)]
            t.turned(at, up, line, BRIGHT_BRASS, 16, caps=False)
        for s in (-1, 1):
            t.box((x - 0.004, x + 0.004), (s * 0.018, s * 0.03), (3.11, 3.128), IRON)
        # The scale the driver reads the pressure off, engraved down the barrel.
        for k in range(11):
            z, half = 2.89 + 0.0145 * k, 0.009 if k % 5 else 0.014
            t.box((x - 0.0325, x - 0.031), (-half, half), (z, z + 0.0022), IRON)
        coil = [(2.768 + 0.0055 * k, 0.0205 if k % 2 else 0.0165) for k in range(12)]
        t.turned(at, up, coil, IRON, 12, caps=False)
        with leaning(t, Vector((x, 0, seat)), Vector((0.35 * way, 0, 1)).normalized()):
            t.box((-0.052, 0.052), (-0.05, 0.05), (-0.008, 0.005), COPPER.shaded(0.8), 0.002)
            t.box((-0.044, 0.044), (-0.042, 0.042), (0.0, 0.0058), SOOT)
            t.tube((0, 0, 0.0), (-0.012 * way, 0, 0.04), 0.011, IRON, 8)
        for s in (-1, 1):
            t.box((x - 0.013, x + 0.013), (s * 0.009, s * 0.019), (seat + 0.012, 2.77), IRON, 0.003)
        t.box((x - 0.015, x + 0.015), (-0.02, 0.02), (2.752, 2.772), IRON, 0.003)
        nut(t, (x, -0.026, seat + 0.03), (x, 0.026, seat + 0.03), 0.0095)


def whistle(t: Train) -> None:
    """The whistle behind the bell: a cup under a bell shaped like an acorn, on a cock with its handle at the side."""
    x = -2.649
    at, up = (x, 0, 0), (x, 0, 9)
    cock = [
        (over_dome(x, 0.0), 0.021),
        (2.862, 0.0145),
        (2.888, 0.0125),
        (2.905, 0.016),
        (2.915, 0.024),
    ]
    cock += [
        (2.93, 0.0275),
        (2.945, 0.024),
        (2.956, 0.015),
        (2.963, 0.014),
        (2.968, 0.021),
        (2.98, 0.036),
    ]
    cock += [(2.998, 0.0455), (3.018, 0.049), (3.032, 0.0495), (3.036, 0.046), (3.036, 0.0)]
    t.turned(at, up, cock, BRIGHT_BRASS, 14, caps=False)
    acorn = [
        (3.047, 0.0),
        (3.047, 0.0465),
        (3.05, 0.0495),
        (3.066, 0.0485),
        (3.083, 0.041),
        (3.096, 0.028),
    ]
    acorn += [
        (3.103, 0.014),
        (3.108, 0.01),
        (3.113, 0.0165),
        (3.119, 0.0165),
        (3.124, 0.009),
        (3.139, 0.0),
    ]
    t.turned(at, up, acorn, BRIGHT_BRASS, 14, caps=False)
    with t.fine():
        t.turned(at, up, [(3.034, 0.03), (3.049, 0.03)], SOOT, 14, caps=False)
        with leaning(t, *on_dome(180.0, over_dome(x, 0.0))):
            pad = [(u * 1.5, v) for u, v in circle(0, 0, 0.042, 20)]
            t.sheet("top", pad, (-0.004, 0.009), BRIGHT_BRASS.shaded(0.85))
            t.bolts([(u, 0, 0.009) for u in (-0.046, 0.046)], (0, 0, 1), IRON, 0.011)
        plug = [(0, 0.012), (0.018, 0.012), (0.02, 0.0095), (0.03, 0.0095)]
        t.turned((x - 0.02, 0, 2.93), (x - 9, 0, 2.93), plug, BRIGHT_BRASS, 10)
        handle = [(x - 0.043, 0, 2.93), (x - 0.06, 0, 2.93), (x - 0.078, 0, 2.905)]
        t.pipe(handle, 0.0065, COPPER, 8)
        nut(t, (x + 0.022, 0, 2.93), (x + 0.036, 0, 2.93), 0.011, BRIGHT_BRASS)


def oval_hole(t: Train, turn: float, z: float, wide: float, tall: float) -> None:
    """A hole cut in the copper, its edge turned over, black behind."""
    spot, out = on_dome(turn, z)
    side = Vector((0, 0, 1)).cross(out).normalized()
    up = out.cross(side)

    def at(u: float, v: float, lift: float) -> Vector:
        p = spot + side * u + up * v
        skin, way = on_dome(math.degrees(math.atan2(p.y, p.x - DOME)), p.z)
        return skin + way * lift

    ring = circle(0.0, 0.0, 1.0, 24)
    t.pipe([at(u * wide, v * tall, 0.001) for u, v in ring], 0.0055, COPPER, 6, 0, closed=True)
    middle = at(0, 0, 0.0025)
    dark = [at(u * wide, v * tall, 0.0025) for u, v in ring]
    for a, b in zip(dark, dark[1:] + dark[:1], strict=True):
        t.face([middle, a, b], SOOT, out)


def globe(
    t: Train, seat: Vector, body: Vector, wheel: Vector, pipe: Sequence[Point], r: float
) -> None:
    """A brass stop valve: its stub out of the dome, the round body, the spindle to its handwheel and the copper pipe
    that leaves it through a union."""
    way = body - seat
    t.tube(seat - way.normalized() * 0.02, body, 0.7 * r, BRIGHT_BRASS, 12)
    t.ball(body, r, BRIGHT_BRASS, 14)
    bonnet = [(0.6 * r, 0.62 * r), (1.3 * r, 0.6 * r), (1.32 * r, 0.8 * r), (1.75 * r, 0.8 * r)]
    bonnet += [(1.78 * r, 0.42 * r), (2.3 * r, 0.38 * r)]
    t.turned(body, wheel, bonnet, BRIGHT_BRASS, 12)
    t.tube(body, wheel, 0.0055, STEEL, 8)
    handwheel(t, wheel, wheel - body, r * 1.75, BRIGHT_BRASS)
    first = Vector(pipe[0])
    fall = (first - body).normalized()
    t.tube(body, first, 0.6 * r, BRIGHT_BRASS, 12)
    nut(t, seat + way * 0.45, seat + way * 0.7, 0.92 * r, BRIGHT_BRASS)
    nut(t, first - fall * 0.014, first + fall * 0.012, 0.88 * r, BRIGHT_BRASS)
    t.pipe(pipe, 0.0115, COPPER, 10, 0.05)


def backhead(t: Train) -> None:
    """What the driver works on the dome: the pressure gauge, the reversing lever and, up close, the valves, the cocks
    and the regulator."""
    gauge(t)
    with t.fine():
        reverser(t)
        cocks(t)
        regulator(t)


def gauge(t: Train) -> None:
    """The pressure gauge on its post out of a hole in the copper, facing back to the driver."""
    face = Vector((-0.985, 0.17, 0.0))
    post = [(-2.452, -0.532, 2.62), (-2.462, -0.53, 2.7), (-2.462, -0.525, 2.93)]
    with t.fine():
        t.bar(post, 0.036, 0.014, IRON, up=face)
    back = Vector((-2.5, -0.517, 2.926)) - face * 0.03
    plate = [(0.0, 0.118), (0.004, 0.128), (0.014, 0.13), (0.022, 0.126), (0.026, 0.116)]
    t.turned(back, back + face, plate, IRON, 24)
    case = [
        (0.024, 0.106),
        (0.062, 0.106),
        (0.066, 0.11),
        (0.072, 0.11),
        (0.077, 0.105),
        (0.077, 0.094),
        (0.07, 0.092),
    ]
    t.turned(back, back + face, case, BRIGHT_BRASS, 28, caps=False)
    t.turned(back, back + face, [(0.069, 0.093), (0.069, 0.0)], WHITE, 28, caps=False)
    with t.fine():
        oval_hole(t, 248.0, 2.642, 0.068, 0.052)
        dial(t, back + face * 0.0695, face)
        for p in around(back + face * 0.012, face, 0.1285, 36):
            t.ball(p, 0.0085, IRON, 6)
        t.bolts([back + Vector((0, 0, z)) for z in (-0.06, 0.06)], -face, IRON, 0.014)


def dial(t: Train, at: Vector, way: Vector) -> None:
    """The gauge's face: its ring of marks, the hand and the pin it turns on."""
    side = Vector((0, 0, 1)).cross(way).normalized()
    up = way.cross(side)
    ink = Paint((30, 30, 34))
    for k in range(25):
        a = math.radians(225 - 270 * k / 24)
        ray, across = side * math.cos(a) + up * math.sin(a), up * math.cos(a) - side * math.sin(a)
        near, far = at + ray * (0.07 if k % 4 else 0.062), at + ray * 0.082
        half = across * 0.0011
        t.face([near - half, near + half, far + half, far - half], ink, way)
    a = math.radians(128)
    ray, across = side * math.cos(a) + up * math.sin(a), up * math.cos(a) - side * math.sin(a)
    tail = at + way * 0.003 - ray * 0.022
    t.face([tail - across * 0.004, tail + across * 0.004, tail + ray * 0.09], ink, way)
    t.turned(at, at + way, [(0.0, 0.009), (0.005, 0.008), (0.006, 0.0)], BRASS, 12)


def cocks(t: Train) -> None:
    """The stop valves on the dome with their copper pipes, the try cocks that show how high the water stands, the
    lubricator and the big feed cock."""
    pipe = [
        (-2.501, -0.66, 2.672),
        (-2.506, -0.694, 2.62),
        (-2.527, -0.714, 2.501),
        (-2.534, -0.702, 2.25),
    ]
    pipe += [(-2.536, -0.69, 2.0), (-2.536, -0.69, 1.02)]
    body, wheel = Vector((-2.5, -0.609, 2.726)), Vector((-2.606, -0.585, 2.732))
    globe(t, Vector((-2.457, -0.54, 2.642)), body, wheel, pipe, 0.031)
    oval_hole(t, 115.5, 2.653, 0.05, 0.04)
    pipe = [
        (-2.551, 0.612, 2.606),
        (-2.575, 0.602, 2.54),
        (-2.61, 0.592, 2.44),
        (-2.636, 0.582, 2.23),
    ]
    pipe += [(-2.655, 0.57, 2.04), (-2.66, 0.57, 1.02)]
    body, wheel = Vector((-2.527, 0.615, 2.663)), Vector((-2.647, 0.573, 2.685))
    globe(t, Vector((-2.495, 0.541, 2.653)), body, wheel, pipe, 0.027)

    spot, out = on_dome(math.degrees(math.atan2(-0.453, -2.587 - DOME)), 2.713)
    stem = [
        (-0.01, 0.024),
        (0.006, 0.024),
        (0.008, 0.015),
        (0.04, 0.014),
        (0.042, 0.019),
        (0.066, 0.019),
    ]
    t.turned(spot, spot + out, [*stem, (0.07, 0.012), (0.085, 0.011)], BRIGHT_BRASS, 10)
    side = Vector((0, 0, 1)).cross(out).normalized()
    tee = spot + out * 0.054 - side * 0.045
    arm = [(0, 0.012), (0.012, 0.016), (0.03, 0.013), (0.06, 0.013), (0.078, 0.016), (0.09, 0.01)]
    t.turned(tee, tee + side, arm, BRIGHT_BRASS, 10)

    slot = 111.0
    (low, out), (high, _) = on_dome(slot, 2.0745), on_dome(slot, 2.2375)
    side = Vector((0, 0, 1)).cross(out).normalized()
    for half, lift, paint in ((0.033, 0.004, COPPER.shaded(0.8)), (0.0275, 0.0055, SOOT)):
        for end in (low, high):
            t.turned(end, end + out, [(-0.004, half), (lift, half)], paint, 20)
        corners = [low - side * half, low + side * half, high + side * half, high - side * half]
        t.face([p + out * lift for p in corners], paint, out)
    back = -side if side.x > 0 else side
    for z in (2.225, 2.153, 2.075):
        spot, out = on_dome(slot, z)
        cock = [
            (0, 0.014),
            (0.02, 0.014),
            (0.022, 0.018),
            (0.04, 0.018),
            (0.043, 0.011),
            (0.062, 0.01),
        ]
        t.turned(spot, spot + out, cock, BRIGHT_BRASS, 10)
        tip = spot + out * 0.03 + Vector((0, 0, 0.01))
        t.tube(tip, tip + back * 0.085, 0.0042, BRIGHT_BRASS, 6)
        t.ball(tip + back * 0.087, 0.0075, BRIGHT_BRASS, 8)
        t.tube(tip, tip - Vector((0, 0, 0.042)), 0.0055, BRIGHT_BRASS, 6)

    spot, out = on_dome(math.degrees(math.atan2(0.68, -2.316 - DOME)), 2.356)
    cup = [
        (-0.005, 0.043),
        (0.006, 0.043),
        (0.008, 0.024),
        (0.03, 0.024),
        (0.034, 0.03),
        (0.056, 0.028),
    ]
    t.turned(spot, spot + out, [*cup, (0.06, 0.013), (0.072, 0.012)], BRIGHT_BRASS, 14)
    corners = [Vector((dx, 0, dz)) for dx in (-0.028, 0.028) for dz in (-0.022, 0.022)]
    t.bolts([spot + out * 0.006 + p for p in corners], out, IRON, 0.008)
    tip = spot + out * 0.045
    t.tube(tip, tip + Vector((0.034, 0.006, 0.1)), 0.0065, IRON, 8)

    spot, out = on_dome(math.degrees(math.atan2(0.676, -2.332 - DOME)), 2.013)
    cup = [
        (-0.005, 0.04),
        (0.006, 0.04),
        (0.008, 0.026),
        (0.03, 0.026),
        (0.036, 0.036),
        (0.07, 0.034),
    ]
    t.turned(spot, spot + out, [*cup, (0.076, 0.016), (0.1, 0.015)], BRIGHT_BRASS, 14)
    tip = spot + out * 0.052
    key = [tip, tip + Vector((-0.075, 0, 0.0)), tip + Vector((-0.082, 0, 0.12))]
    t.pipe(key, 0.0075, BRIGHT_BRASS, 8, 0.02)
    t.tube(tip, tip + Vector((0, 0, 0.075)), 0.012, BRIGHT_BRASS, 8)
    nut(t, tip + Vector((0, 0, 0.05)), tip + Vector((0, 0, 0.066)), 0.019, BRIGHT_BRASS)
    for turn, z, r in ((87.3, 2.063, 0.017), (75.0, 2.2, 0.012)):
        spot, out = on_dome(turn, z)
        plug = [(-0.004, r * 1.5), (0.004, r * 1.5), (0.005, r), (0.028, r * 0.9)]
        t.turned(spot, spot + out, plug, IRON, 10)
    # A flat wheel on an upright spindle beside the firebox, for the dampers.
    t.tube((-2.665, 0.712, 1.0), (-2.665, 0.712, 2.06), 0.0125, IRON, 10)
    handwheel(t, (-2.665, 0.712, 2.033), (0, 0, 1), 0.082, IRON)


def regulator(t: Train) -> None:
    """The regulator on the back of the dome: a flat bright lever on a shaft out of an oval hole, between two stops."""
    oval_hole(t, math.degrees(math.atan2(-0.122, -0.654)), 2.055, 0.082, 0.112)
    hub, away = Vector((-2.9, -0.122, 2.059)), Vector((-1, 0, 0))
    shaft = [
        (0.0, 0.03),
        (0.07, 0.03),
        (0.072, 0.045),
        (0.1, 0.045),
        (0.103, 0.028),
        (0.122, 0.028),
    ]
    t.turned(hub, hub + away, shaft, STEEL, 20)
    nut(t, hub + away * 0.122, hub + away * 0.142, 0.027, STEEL)
    t.tube(hub + away * 0.14, hub + away * 0.156, 0.013, STEEL, 10)
    foot, top = hub + away * 0.088, Vector((-3.0, -0.184, 2.345))
    way = (top - foot).normalized()
    side = (Vector((0, 1, 0)) - way * way.y).normalized()
    tip = top + way * 0.012
    blade = [foot - side * 0.027, foot + side * 0.027, tip + side * 0.017, tip - side * 0.017]
    for lift in (0.006, -0.006):
        t.face([p + away * lift for p in blade], STEEL.shaded(1.15), away * lift)
    for a, b in zip(blade, blade[1:] + blade[:1], strict=True):
        corners = [a + away * 0.006, b + away * 0.006, b - away * 0.006, a - away * 0.006]
        t.face(corners, STEEL, (a + b) / 2 - (foot + top) / 2)
    grip = [
        (-0.016, 0.0),
        (-0.016, 0.011),
        (0.012, 0.012),
        (0.016, 0.009),
        (0.04, 0.009),
        (0.06, 0.0145),
    ]
    grip += [(0.085, 0.017), (0.105, 0.014), (0.118, 0.007), (0.12, 0.0)]
    t.turned(
        top, top + Vector((-0.05, 1, 0.16)), grip, Paint((40, 32, 30), "gloss"), 14, caps=False
    )
    for y, z in ((-0.045, 2.13), (-0.205, 2.155)):
        t.box((-2.965, -2.88), (y - 0.016, y + 0.016), (z - 0.027, z + 0.027), BRIGHT_BRASS, 0.004)
        t.tube((-2.93, y, z), (-2.93, -0.122, 2.09), 0.012, BRIGHT_BRASS, 8)


def reverser(t: Train) -> None:
    """The reversing lever beside the firebox with its latch, and the long flat rod it moves, running forward outside
    the boiler."""
    black = Paint((40, 40, 44), "iron")
    foot, latch, top = (
        Vector((-2.6, -0.77, 1.02)),
        Vector((-2.589, -0.752, 2.184)),
        Vector((-2.577, -0.732, 2.49)),
    )
    t.bar([foot, latch], 0.024, 0.05, black, up=(1, 0, 0))
    grip = [
        (0.0, 0.017),
        (0.02, 0.011),
        (0.09, 0.0105),
        (0.13, 0.0135),
        (0.27, 0.0175),
        (0.302, 0.0165),
        (0.31, 0.0),
    ]
    t.turned(latch, top, grip, STEEL, 12, caps=False)
    t.bar([(-1.7, -0.81, 1.57), (0.42, -0.722, 1.57), (1.094, -0.672, 1.572)], 0.016, 0.05, black)
    with t.fine():
        dull = STEEL.shaded(0.8)
        x, y, z = latch
        t.box((x - 0.062, x + 0.04), (y - 0.021, y + 0.021), (z - 0.02, z + 0.018), dull, 0.004)
        t.bolts([(x + dx, y - 0.021, z) for dx in (-0.045, 0.024)], (0, -1, 0), STEEL, 0.011)
        t.bar(
            [(-2.632, -0.753, 2.17), (-2.634, -0.75, 2.24), (-2.65, -0.744, 2.335)],
            0.012,
            0.012,
            dull,
        )
        t.tube((-2.636, -0.757, 1.3), (-2.63, -0.754, 2.17), 0.0055, dull, 8)
        quadrant = arc(-2.6, 1.02, 0.36, 40.0, 140.0, 14) + arc(-2.6, 1.02, 0.31, 140.0, 40.0, 14)
        t.sheet("side", quadrant, (-0.8, -0.788), black)
        t.box((0.40, 0.44), (-0.738, -0.706), (1.532, 1.608), black, 0.004)
        x, y, z = 1.094, -0.672, 1.572
        t.turned((x, y - 0.024, z), (x, 9, z), [(0.0, 0.034), (0.042, 0.034)], black, 16)
        t.tube((x, -0.52, z), (x, -0.72, z), 0.0135, IRON, 10)
        nut(t, (x, -0.71, z), (x, -0.732, z), 0.022)
        t.box((x - 0.044, x + 0.044), (-0.575, -0.6), (z - 0.052, z + 0.053), black, 0.004)


def rails(t: Train) -> None:
    """The rail along each side of the boiler on its posts, and lower down on the right the rod that opens the blower."""
    with t.both_sides():
        t.tube((-1.615, 0.595, 2.288), (2.6, 0.595, 2.33), 0.0145, IRON, 8)
        with t.fine():
            for x in (-1.36, -0.105, 1.158, 2.429):
                middle, r = (FLANK[-1][1], FLANK[-1][0]) if x > BOX[0] else BOILER
                at, hub = Vector((x, 0.595, 2.288 + 0.01 * (x + 1.615))), Vector((x, 0, middle))
                foot = hub + (at - hub).normalized() * (r - 0.002)
                post = [
                    (0.0, 0.025),
                    (0.01, 0.025),
                    (0.016, 0.0185),
                    (0.045, 0.018),
                    (0.05, 0.0215),
                    (0.058, 0.0215),
                ]
                t.turned(foot, at, [*post, (0.064, 0.0125), ((at - foot).length, 0.0095)], IRON, 10)
                t.ball(at, 0.0235, IRON, 10)
    back, fore = Vector((-2.451, -0.73, 2.075)), Vector((2.08, -0.7, 2.1))
    t.tube(back, fore, 0.0095, IRON, 6)
    with t.fine():
        blower(t, back, fore)


def blower(t: Train, back: Vector, fore: Vector) -> None:
    """The posts of the blower's rod, the cross it is turned by and the valve at its front end."""
    for x in (-0.643, 1.007):
        at, hub = back.lerp(fore, (x - back.x) / (fore.x - back.x)), Vector((x, 0, BOILER[0]))
        foot = hub + (at - hub).normalized() * (BOILER[1] - 0.002)
        post = [(0.0, 0.021), (0.008, 0.021), (0.014, 0.0155), (0.036, 0.015), (0.042, 0.01)]
        t.turned(foot, at, [*post, ((at - foot).length, 0.0085)], IRON, 10)
        t.ball(at, 0.018, IRON, 10)
    cross = [(-0.075, 0.0), (-0.072, 0.009), (-0.055, 0.0115), (-0.03, 0.007)]
    cross += [(-u, r) for u, r in cross[::-1]]
    t.turned(back, back + Vector((0.12, 0, 1)), cross, IRON, 10, caps=False)
    t.ball(back, 0.0165, IRON, 10)
    x, y, z = 2.06, fore.y, fore.z
    valve = [
        (0.0, 0.015),
        (0.03, 0.015),
        (0.034, 0.024),
        (0.06, 0.024),
        (0.064, 0.018),
        (0.1, 0.018),
    ]
    valve += [(0.104, 0.027), (0.128, 0.027), (0.132, 0.017), (0.18, 0.016)]
    t.turned((x, y, z), (9, y, z), valve, IRON, 12)
    t.pipe([(2.2, y, z), (2.3, y, z), (2.302, -0.62, z)], 0.0165, IRON, 10, 0.035)
    nut(t, (2.302, -0.668, z), (2.302, -0.648, z), 0.03)
    t.tube((2.13, y, z), (2.13, y, z + 0.06), 0.009, IRON, 8)
    nut(t, (2.13, y, z + 0.03), (2.13, y, z + 0.045), 0.016)


def clacks(t: Train) -> None:
    """The check valve on each side of the boiler where the feed water comes in, and its pipe from below."""
    x, y = 0.38, 0.735
    with t.both_sides():
        at, up = (x, y, 0), (x, y, 9)
        pot = [
            (1.703, 0.052),
            (1.712, 0.05),
            (1.86, 0.05),
            (1.862, 0.0565),
            (1.874, 0.0565),
            (1.876, 0.05),
        ]
        pot += [(1.892, 0.0505), (1.894, 0.057), (1.908, 0.057), (1.914, 0.05), (1.918, 0.02)]
        t.turned(at, up, pot, BLACK, 18)
        t.box((x - 0.064, x + 0.064), (y - 0.055, y + 0.055), (1.688, 1.706), BLACK, 0.004)
        t.box((x - 0.06, x + 0.06), (y - 0.052, y + 0.052), (1.664, 1.684), BLACK, 0.004)
        u, z = x + 0.012, 1.835
        flange = [(0.0, 0.078), (0.052, 0.076), (0.058, 0.045), (0.1, 0.04)]
        t.turned((u, 0.6, z), (u, 9, z), flange, BLACK, 18)
        pipe = [(x - 0.003, y + 0.004, 1.67), (x - 0.005, y + 0.006, 1.53), (x - 0.014, 0.69, 1.36)]
        with t.fine():
            t.pipe(
                [*pipe, (x - 0.016, 0.655, 1.16), (x - 0.016, 0.655, 0.62)], 0.0215, BLACK, 8, 0.12
            )
            for dx, dy in ((a, b) for a in (-0.048, 0.048) for b in (-0.04, 0.04)):
                for low, high in ((1.706, 1.721), (1.649, 1.664)):
                    nut(t, (x + dx, y + dy, low), (x + dx, y + dy, high), 0.0125)
            for k in range(6):
                a = math.radians(60 * k + 30)
                du, dz = 0.062 * math.cos(a), 0.062 * math.sin(a)
                nut(t, (u + du, 0.65, z + dz), (u + du, 0.665, z + dz), 0.0105)
            nut(t, (x, y, 1.916), (x, y, 1.936), 0.017)


def number_plates(t: Train) -> None:
    """FURNESS 3 RAILWAY in brass on each side of the boiler, on an oval casting that stands off it."""
    x, z, face = 0.86, 1.814, 0.684
    wide, high = 0.235, 0.143

    def oval(by: float) -> Line:
        return [(x + (wide + by) * u, z + (high + by) * v) for u, v in circle(0.0, 0.0, 1.0, 40)]

    with t.both_sides():
        t.sheet("side", oval(0.0), (0.6, face), BLACK)
        with t.fine():
            t.sheet("side", oval(0.0), (face, face + 0.0045), BRIGHT_BRASS, [oval(-0.0135)])
            t.sheet("side", oval(-0.021), (face, face + 0.0015), OLD_BRASS, [oval(-0.0228)])
            t.rivets([(x + dx, face, z) for dx in (-0.205, 0.205)], (0, 1, 0), BRIGHT_BRASS, 0.006)
    brass = Paint((240, 208, 130), "iron")
    for side, way, out in (("left", -1, face), ("right", 1, -face)):
        with t.fine():
            t.lettering("3", side, out, (x, z - 0.001), 0.098, brass, "clarendon", depth=0.004)
        for word, up in (("FURNESS", 1), ("RAILWAY", -1)):
            for k, letter in enumerate(word):
                # The words run round inside the rim, and each letter leans as the oval does there.
                a = math.radians((k - (len(word) - 1) / 2) * 17.2)
                u, v = (wide - 0.048) * math.sin(a), (high - 0.045) * math.cos(a)
                lean = math.degrees(
                    math.atan2((high - 0.045) * math.sin(a), (wide - 0.048) * math.cos(a))
                )
                spot = (x + way * u, z + up * v)
                with t.fine():
                    t.lettering(
                        letter,
                        side,
                        out,
                        spot,
                        0.036,
                        brass,
                        "clarendon",
                        depth=0.004,
                        turn=-up * lean,
                    )


def main() -> None:
    engine()
    tender()


def engine() -> None:
    t = Train()
    wheels(t)
    frames(t)
    cylinders(t)
    with t.fine():
        motion(t)
    boiler(t)
    smokebox(t)
    chimney(t)
    copper(t)
    firebox(t)
    ashpan(t)
    footplate(t)
    splashers(t)
    front(t)
    safety_valves(t)
    whistle(t)
    backhead(t)
    with t.fine():
        rails(t)
    clacks(t)
    number_plates(t)
    t.grime(0.25, 1.0, 0.25, 2.2)
    t.drop_hidden(20.0)
    t.save("eng_coppernob")


class Round:
    """The tank's outline seen from above, walked by its length: from the coal's left side forward, round the left arm,
    back along the left side, round the back and forward again on the right."""

    def __init__(self) -> None:
        back, fore, (inner, r) = TANK[0] + CORNER, ARMS, ARM
        half = [(COAL_FROM, inner, 0.0, -1.0)]
        for u, v in arc(0.0, 0.0, 1.0, -90.0, 90.0, 14):
            half.append((fore + r * u, inner + r + r * v, u, v))
        for u, v in arc(0.0, 0.0, 1.0, 90.0, 180.0, 8):
            half.append((back + CORNER * u, 1.0 - CORNER + CORNER * v, u, v))
        spots = half + [(x, -y, a, -b) for x, y, a, b in half[::-1]]
        self.spots = [(Vector((x, y, 0)), Vector((a, b, 0))) for x, y, a, b in spots]
        self.marks = [0.0]
        for (p, _), (q, _) in pairwise(self.spots):
            self.marks.append(self.marks[-1] + (q - p).length)
        self.middle = self.marks[-1] / 2

    def on(self, side: int, x: float) -> float:
        """How far along a spot on the left (1) or the right side (-1) is."""
        away = 1.0 - CORNER + math.pi / 2 * CORNER * 0.9984 + x - TANK[0] - CORNER
        return self.middle - side * away

    def fore(self, side: int, by: float) -> float:
        """How far along the foremost point of an arm is, or a spot `by` from it towards its inner side."""
        r = ARM[1]
        reach = self.on(side, ARMS) - side * (math.pi / 2 * r * 0.9979 + by)
        return reach

    def _leg(self, s: float) -> tuple[int, float]:
        k = max(0, min(len(self.marks) - 2, bisect(self.marks, s) - 1))
        return k, (s - self.marks[k]) / (self.marks[k + 1] - self.marks[k])

    def at(self, s: float, z: float, out: float = 0.0) -> Vector:
        k, part = self._leg(s)
        (p, a), (q, b) = self.spots[k], self.spots[k + 1]
        return p.lerp(q, part) + a.lerp(b, part).normalized() * out + Vector((0, 0, z))

    def way(self, s: float) -> Vector:
        k, part = self._leg(s)
        return self.spots[k][1].lerp(self.spots[k + 1][1], part).normalized()

    def between(self, a: float, b: float) -> list[float]:
        """Where it bends from one spot to another, both of them among them."""
        low, high = sorted((a, b))
        marks = [low, *(m for m in self.marks if low + 1e-4 < m < high - 1e-4), high]
        return marks if a < b else marks[::-1]


def band(t: Train, line: Round, ends: Line, section: Line, paint: Paint, caps: bool = True) -> None:
    """A strip round the tank between two spots, its section given from its foot up as (how far out, how high)."""
    for a, b in ends:
        for one, two in pairwise(line.between(a, b)):
            for (o0, z0), (o1, z1) in pairwise(section):
                corners = [
                    line.at(one, z0, o0),
                    line.at(two, z0, o0),
                    line.at(two, z1, o1),
                    line.at(one, z1, o1),
                ]
                way = line.way((one + two) / 2) * (z1 - z0) + Vector((0, 0, o0 - o1))
                t.face(corners, paint, way)
        if caps:
            for s, near in ((a, b), (b, a)):
                away = line.at(s, 0) - line.at(s + math.copysign(0.002, near - s), 0)
                end = [line.at(s, z, o) for o, z in section]
                t.face([*end, line.at(s, section[-1][1]), line.at(s, section[0][1])], paint, away)


def panel(
    t: Train, line: Round, ends: tuple[float, float], z: tuple[float, float], width: float = 0.031
) -> None:
    """A black line painted round a panel of the tank, following it round its corners."""
    a, b = sorted(ends)
    outer = rect(a, b, *z, 0.062)
    inner = rect(a + width, b - width, z[0] + width, z[1] - width, 0.062 - width)
    for i, ((s0, z0), (r0, w0)) in enumerate(zip(outer, inner, strict=True)):
        (s1, z1), (r1, w1) = outer[(i + 1) % len(outer)], inner[(i + 1) % len(inner)]
        stops = [(s0, r0), *((m, m) for m in line.between(r0, r1)[1:-1]), (s1, r1)]
        for (p, q), (u, v) in pairwise(stops):
            corners = [
                line.at(p, z0, 0.002),
                line.at(u, z1, 0.002),
                line.at(v, w1, 0.002),
                line.at(q, w0, 0.002),
            ]
            t.face(corners, BLACK, line.way((p + u) / 2))


def studs(t: Train, points: Iterable[Point], way: Point, paint: Paint, r: float) -> None:
    """Rivets of thin plates: lower and plainer than the boiler's, as there are a thousand of them."""
    with t.fine():
        for p in points:
            spot = Vector(p)
            t.turned(
                spot, spot + Vector(way).normalized(), [(0.0, r), (0.6 * r, 0.6 * r)], paint, 5
            )


def rope(
    t: Train, line: Round, ends: tuple[float, float], z: float, out: float, paint: Paint
) -> None:
    """The close row of rivets along an angle iron."""
    a, b = ends
    n = round(abs(b - a) / 0.04)
    for k in range(n):
        s = a + (b - a) * (k + 0.5) / n
        studs(t, [line.at(s, z, out)], line.way(s), paint, 0.0102)


def tank(t: Train, line: Round) -> None:
    """The horseshoe tank: its plates and their rivets, the angle irons round its foot and its top, black lined panels
    and the cast shoes under its corners."""
    whole = line.marks[-1]
    fronts = [line.fore(side, 0.335) for side in (1, -1)]
    band(t, line, [(fronts[0], fronts[1])], [(0.0, FOOT), (0.0, RIM + 0.012)], RED, caps=False)
    bay = [(0.0, fronts[0]), (fronts[1], whole)]
    band(t, line, bay, [(0.0035, FOOT), (0.0035, RIM - 0.02)], Paint((42, 38, 37), "matte"))

    shoes = [line.on(1, -1.385), line.on(-1, -1.385)]
    toes = [(line.on(side, 1.975), line.on(side, ARMS) - side * 0.114) for side in (1, -1)]
    tips = [(toe[1], line.fore(side, 0.36)) for side, toe in zip((1, -1), toes, strict=True)]
    paint = [(0.0012, FOOT - 0.005), (0.0012, 1.246)]
    irons = [(toes[0][0], shoes[0]), (shoes[1], toes[1][0])]
    band(t, line, irons, paint, BLACK, caps=False)
    with t.fine():
        band(
            t,
            line,
            irons,
            [
                (0.0, FOOT - 0.005),
                (0.024, FOOT - 0.005),
                (0.024, FOOT + 0.044),
                (0.0, FOOT + 0.054),
            ],
            BLACK,
        )
    cast = [(0.0, 1.118), (0.05, 1.118), (0.054, 1.19), (0.046, 1.222), (0.014, 1.25), (0.0, 1.252)]
    band(t, line, [(shoes[0], shoes[1]), *toes], cast, PLATE)
    band(t, line, tips, [(0.0, 1.078), (0.05, 1.078), *cast[2:]], PLATE)
    top = [
        (0.0, 2.068),
        (0.0015, 2.068),
        (0.0015, 2.092),
        (0.014, 2.094),
        (0.016, 2.134),
        (0.0, 2.137),
    ]
    top += [(-0.007, 2.136), (-0.007, 2.08)]
    with t.fine():
        band(t, line, [(0.0, whole)], top, BLACK)
    for a, b in irons:
        rope(t, line, (a, b), FOOT + 0.02, 0.024, BLACK.shaded(1.9))
    rope(t, line, (0.6, whole - 0.6), 2.115, 0.0155, BLACK.shaded(1.9))

    low, high = 1.318, 2.0
    for side in (1, -1):
        with t.fine():
            panel(t, line, (line.on(side, 1.653), line.on(side, 0.282)), (low, high))
            panel(t, line, (line.on(side, 0.146), line.on(side, -1.25)), (low, high))
            panel(t, line, (line.on(side, 2.075), line.fore(side, 0.45)), (low, high))
        # The black angle iron where the arm begins, and the lap of two plates at the back.
        x = 1.802
        for ends, section, colour in (
            (
                (x - 0.018, x + 0.018),
                [(0.0, FOOT + 0.05), (0.012, FOOT + 0.05), (0.013, 2.09), (0.0, 2.09)],
                BLACK,
            ),
            (
                (x + 0.018, x + 0.03),
                [(0.0, FOOT + 0.05), (0.017, FOOT + 0.05), (0.017, 2.09), (0.0, 2.09)],
                BLACK,
            ),
        ):
            with t.fine():
                band(t, line, [(line.on(side, ends[0]), line.on(side, ends[1]))], section, colour)
        way = (0, side, 0)
        studs(
            t,
            spaced((x, side * 1.0125, FOOT + 0.08), (x, side * 1.0125, 2.08), 0.032),
            way,
            BLACK.shaded(1.9),
            0.0098,
        )
        bright = RED.shaded(1.18)
        lap = -1.32 if side > 0 else -1.175
        studs(t, spaced((lap, side, FOOT + 0.06), (lap, side, 2.05), 0.031), way, bright, 0.0098)
        for u in (1.497, 0.86, 0.213, -0.42, -1.05):
            studs(t, spaced((u, side, 1.262), (u, side, 2.05), 0.0788), way, bright, 0.0118)
        studs(t, [(-0.01, side, z) for z in (1.44, 1.577, 1.718, 1.85)], way, bright, 0.0118)
        for y, step, r in ((0.822, 0.031, 0.0098), (0.36, 0.13, 0.0118)):
            foot, head = (TANK[0], side * y, 1.27), (TANK[0], side * y, 2.05)
            studs(t, spaced(foot, head, step), (-1, 0, 0), bright, r)
    with t.fine():
        t.turned(
            (1.612, 1.0, 1.864),
            (1.612, 9, 1.864),
            [(0, 0.032), (0.008, 0.032), (0.02, 0.022), (0.024, 0.0)],
            RED,
            16,
        )
    brass = Paint((240, 208, 130), "iron")
    with t.fine():
        t.lettering("3", "back", TANK[0], (0.0, 1.74), 0.2, brass, "clarendon", depth=0.012)


def deck(t: Train) -> None:
    """The top of the tank inside the flare, the filler on it, and the floor of the tender's foot between the arms."""
    level, back, (inner, r) = 2.084, TANK[0] + CORNER, ARM
    tail = arc(back, 1.0 - CORNER, CORNER, 90.0, 180.0, 8)
    tail += [(x, -y) for x, y in tail[::-1]]
    t.sheet("top", [(COAL_FROM, 1.0), *tail, (COAL_FROM, -1.0)], (level - 0.01, level), TANK_TOP)
    arm = [(COAL_FROM, inner), *arc(ARMS, inner + r, r, -90.0, 90.0, 14), (COAL_FROM, 1.0)]
    for s in (1, -1):
        t.sheet("top", [(x, s * y) for x, y in arm], (level - 0.01, level), TANK_TOP)
    with t.fine():
        for s in (1, -1):
            row = spaced((-0.5, s * 0.64, level), (2.05, s * 0.64, level), 0.1)
            studs(t, row, (0, 0, 1), TANK_TOP.shaded(1.5), 0.0115)
    lid = [(0.0, 0.112), (0.045, 0.108), (0.05, 0.118), (0.075, 0.118), (0.09, 0.06), (0.094, 0.0)]
    t.turned((-1.413, -0.78, level), (-1.413, -0.78, 9), lid, PLATE, 24, caps=False)
    with t.fine():
        t.bar([(-1.52, -0.78, 2.165), (-1.27, -0.78, 2.165)], 0.03, 0.01, IRON)
        t.pipe(
            [
                (-1.413, -0.82, 2.17),
                (-1.413, -0.82, 2.205),
                (-1.413, -0.74, 2.205),
                (-1.413, -0.74, 2.17),
            ],
            0.0065,
            IRON,
            8,
        )
        t.box((-1.29, -1.255), (-0.81, -0.75), (2.084, 2.175), IRON, 0.004)
    with t.tinted(patches(0.22, 0.3, 5.0)):
        t.boards("top", (1.82, 2.42), (-0.985, 0.985), (1.045, 1.08), 5, DECK, upright=True, seed=4)
    t.box((2.42, 2.432), (-0.985, 0.985), (1.03, 1.085), WORN, 0.003)


def flare(t: Train, line: Round) -> None:
    """The sheet that stands leaning out round the top of the tank to hold more coal in, a round bead along its edge that
    rolls down at the front and ends in the irons to pull oneself up by."""
    foot, full = 2.128, 1.8

    def edge(x: float) -> float:
        return 2.365 - 0.095 * (x + 1.703) / 3.47

    stations: list[tuple[Vector, Vector, Vector]] = []
    for k in range(6):
        a = math.radians(15.0 * (6 - k))
        x = full + 0.12 * math.sin(a)
        high = edge(full) - 0.12 * (1 - math.cos(a))
        lean = 0.08 * (high - foot) / (edge(full) - foot)
        stations.append(
            (Vector((x, 1.012, foot)), Vector((x, 1.012 + lean, high)), Vector((0, 1, 0)))
        )
    for k in range(9):
        u = k / 8
        low, top = full + (-1.363 - full) * u, full + (-1.66 - full) * u
        stations.append(
            (Vector((low, 1.012, foot)), Vector((top, 1.092, edge(top))), Vector((0, 1, 0)))
        )
    for (a, b), (c, d) in zip(
        arc(-1.363, 0.83, 0.182, 90.0, 180.0, 8)[1:],
        arc(-1.66, 1.05, 0.042, 90.0, 180.0, 8)[1:],
        strict=True,
    ):
        out = Vector((a + 1.363, b - 0.83, 0)).normalized()
        stations.append((Vector((a, b, foot)), Vector((c, d, edge(c))), out))
    stations += [
        (Vector((p.x, -p.y, p.z)), Vector((q.x, -q.y, q.z)), Vector((n.x, -n.y, 0)))
        for p, q, n in stations[::-1]
    ]
    for (p, q, n), (u, v, m) in pairwise(stations):
        out = n + m
        t.face([p, u, v, q], RED, out)
        t.face([p - n * 0.012, u - m * 0.012, v - m * 0.012, q - n * 0.012], RED.shaded(0.55), -out)
        near, far = min(0.9, 0.036 / (q - p).length), min(0.9, 0.036 / (v - u).length)
        strip = [
            q.lerp(p, near) + n * 0.002,
            v.lerp(u, far) + m * 0.002,
            v + m * 0.002,
            q + n * 0.002,
        ]
        with t.fine():
            t.face(strip, BLACK, out)

    def skin(x: float, y: float, share: float) -> Vector:
        """The outside of the sheet so far up, at x on a side or, with y given, across the back."""
        if y:
            low, high = Vector((-1.545, y, foot)), Vector((-1.703, y, edge(-1.703)))
        else:
            low, high = Vector((x, 1.012, foot)), Vector((x, 1.092, edge(x)))
        return low.lerp(high, share)

    bead = [q for _, q, _ in stations]
    for y in (1, -1):
        down = [Vector((1.923, y * 1.012, z)) for z in (1.955, 2.05)]
        bead = down + bead if y > 0 else bead + down[::-1]
    with t.fine():
        t.pipe(bead, 0.0205, PLATE, 8, 0)
    bright, (up, out) = RED.shaded(1.18), Vector((edge(0.0) - foot, 0.08)).normalized()
    with t.both_sides():
        for x in (-1.0, 0.24, 1.35):
            studs(t, [skin(x, 0, k) for k in (0.18, 0.44, 0.7)], (0, up, -out), bright, 0.01)
        # Where the sheets of the side and of the back meet, a row on each.
        for k in range(6):
            share = 0.08 + 0.15 * k
            studs(t, [skin(-1.44 - 0.16 * share, 0, share)], (0, up, -out), bright, 0.0095)
            studs(t, [skin(0, 0.93 + 0.07 * share, share)], (-0.83, 0, -0.55), bright, 0.0095)
        for y in (0.3, 0.62):
            studs(t, [skin(0, y, k) for k in (0.18, 0.44, 0.7)], (-0.83, 0, -0.55), bright, 0.01)
    for s in (1, -1):
        with t.fine():
            irons(t, s)


def irons(t: Train, s: int) -> None:
    """The upright iron on an arm to pull oneself up by, on two round feet."""
    x, face = 1.923, s * 1.004
    for z in (1.95, 1.567):
        t.tube((x - 0.075, face, z), (x + 0.075, face, z), 0.0185, PLATE, 10)
        with t.fine():
            for u in (-0.075, 0.075):
                t.ball((x + u, face, z), 0.0185, PLATE, 10)
    grip = [(x, face, 1.95), (x, s * 1.062, 1.948), (x, s * 1.062, 1.575), (x, s * 1.03, 1.567)]
    t.pipe(grip, 0.0125, PLATE, 8, 0.035)


def chassis(t: Train) -> None:
    """The timber frames with what is bolted to them, the beams across and the four wheels on their axles."""
    for x in AXLES:
        t.wheels(x, AXLE, WHEEL_RED, 8, TYRE_RED, TYRE_RED, (0.082, 0.055), 0.125, sides=34)
    black = PLATE.shaded(0.85)
    outline = [
        (-1.53, 0.80),
        (1.80, 0.80),
        (1.875, 0.70),
        (2.397, 0.70),
        (2.397, 1.045),
        (2.21, 1.045),
        (2.21, 1.14),
        (-1.53, 1.14),
    ]
    t.box((2.27, 2.39), (-0.905, 0.905), (0.74, 1.044), black, 0.008)
    for x in (0.86, -0.42):
        t.box((x - 0.08, x + 0.08), (-0.9, 0.9), (0.84, 1.12), black, 0.006)
    t.sheet("top", rect(-1.5, 1.85, -0.9, 0.9), (1.125, 1.14), black)
    grain = random.Random(5)
    with t.both_sides():
        t.sheet("side", outline, (0.895, 0.997), RED, edge=RED.shaded(0.8), bevel=0.004)
        edge = [(-1.53, 0.812), (1.795, 0.812), (1.88, 0.712), (2.39, 0.712)]
        with t.fine():
            t.lining("left", 0.997, edge, 0.024, BLACK, closed=False)
            for _ in range(9):
                # Checks along the grain of the old timber.
                x, z = grain.uniform(-1.45, 1.9), grain.uniform(0.87, 1.09)
                ends = [(x, z), (x + grain.uniform(0.12, 0.4), z + grain.uniform(-0.004, 0.004))]
                t.lining("left", 0.997, ends, 0.0045, RED.shaded(0.78), closed=False)
        for x in (1.696, 0.845, -0.42, -1.256):
            head = [(0.0, 0.031), (0.006, 0.031), (0.02, 0.024), (0.027, 0.0)]
            t.turned((x, 0.997, 0.945), (x, 9, 0.945), head, RED.shaded(1.1), 14, caps=False)
        with t.fine():
            t.bolts(
                [(x, 0.997, z) for x in (2.02, 2.32) for z in (0.79, 0.97)],
                (0, 1, 0),
                RED.shaded(1.1),
                0.017,
            )
        for x in AXLES:
            guard(t, x)
        with t.fine():
            number_ring(t)
        steps(t)
    for side in ("left", "right"):
        at = 1.0045 if side == "left" else -1.0045
        with t.fine():
            t.lettering("3", side, at, (0.267, 0.985), 0.082, PLATE, "clarendon", depth=0.007)


def grown(outline: Line, by: float) -> Line:
    """An outline with its edge moved out."""
    n = len(outline)
    twice = sum(
        outline[i - 1][0] * outline[i][1] - outline[i][0] * outline[i - 1][1] for i in range(n)
    )
    out: Line = []
    for i, p in enumerate(outline):
        at = Vector(p)
        before, after = (
            (at - Vector(outline[i - 1])).normalized(),
            (Vector(outline[(i + 1) % n]) - at).normalized(),
        )
        a, b = Vector((before.y, -before.x)), Vector((after.y, -after.x))
        spot = at + (a + b) * math.copysign(by, twice) / max(0.5, 1.0 + a.dot(b))
        out.append((spot.x, spot.y))
    return out


def number_ring(t: Train) -> None:
    """The oval with the engine's number cast on it, painted over with the frame."""

    def oval(by: float) -> Line:
        return [
            (0.267 + (0.106 + by) * u, 0.985 + (0.071 + by) * v)
            for u, v in circle(0.0, 0.0, 1.0, 28)
        ]

    t.sheet("side", oval(-0.004), (0.99, 1.0045), RED.shaded(1.06))
    t.sheet("side", oval(0.0), (0.997, 1.013), PLATE, [oval(-0.0125)])


def guard(t: Train, x: float) -> None:
    """What holds one axle box: the red plate it slides in with its two horns, the spring over it and its buckle."""
    half = [
        (0.05, 1.135),
        (0.05, 1.03),
        (0.115, 0.945),
        (0.325, 0.935),
        (0.325, 0.845),
        (0.172, 0.835),
        (0.133, 0.72),
        (0.133, 0.6),
    ]
    soft = [0.0, 0.05, 0.06, 0.044, 0.044, 0.06, 0.08, 0.0]
    hole = [(0.062, 0.6), *arc(0.0, 0.742, 0.062, 0.0, 90.0, 4)]
    plate = [(x + u, v) for u, v in rounded(half, soft, 3)] + [(x + u, v) for u, v in hole]
    plate += [(2 * x - u, v) for u, v in plate[::-1]][1:]
    t.sheet("side", plate, (0.997, 1.02), RED.shaded(1.04), edge=BLACK, bevel=0.004)
    with t.fine():
        t.sheet("side", grown(plate, 0.011), (0.99, 1.0025), BLACK)
    round_head = [(0.0, 0.0195), (0.004, 0.0195), (0.013, 0.015), (0.017, 0.0)]
    with t.fine():
        for u, v in ((0.0, 1.105), (0.0, 0.93), (0.283, 0.89), (-0.283, 0.89)):
            t.turned((x + u, 1.02, v), (x + u, 9, v), round_head, RED.shaded(1.15), 12, caps=False)
    for s in (-1, 1):
        a, b = sorted((x + s * 0.064, x + s * 0.137))
        t.box((a, b), (0.94, 1.034), (0.285, 0.632), PLATE, 0.005)
        t.bolts(
            [(x + s * 0.1, 1.034, v) for v in (0.325, 0.41, 0.495, 0.58)], (0, 1, 0), IRON, 0.0145
        )
        with t.fine():
            for v in (0.325, 0.41, 0.495, 0.58):
                t.tube((x + s * 0.1, 1.03, v), (x + s * 0.1, 1.058, v), 0.007, IRON, 6)
    t.spring(x, 0.948, 0.805, 0.98, PLATE.shaded(1.25), 9, 0.075, 0.088, 0.0125)
    for u in (-0.47, 0.47):
        t.box((x + u - 0.075, x + u + 0.075), (0.9, 0.997), (0.78, 0.806), PLATE, 0.008)
    t.box((x - 0.052, x + 0.052), (0.89, 1.012), (0.585, 0.735), PLATE, 0.008)
    case = [(0.06, 0.345), *arc(0.0, 0.5, 0.06, 0.0, 180.0, 10), (-0.06, 0.345)]
    t.sheet("side", [(x + u, v) for u, v in case], (0.93, 1.062), PLATE, bevel=0.006)
    lid = [(0.048, 0.365), *arc(0.0, 0.485, 0.048, 0.0, 180.0, 10), (-0.048, 0.365)]
    t.sheet("side", [(x + u, v) for u, v in lid], (1.062, 1.088), PLATE.shaded(1.2), bevel=0.008)
    t.ball((x, 1.08, 0.497), 0.034, IRON, 12, 0.7)
    with t.fine():
        t.tube((x - 0.04, 1.07, 0.545), (x + 0.04, 1.07, 0.545), 0.008, IRON, 8)
        t.bolts(
            [(x + u, 1.012, v) for u in (-0.03, 0.03) for v in (0.61, 0.71)], (0, 1, 0), IRON, 0.012
        )


def steps(t: Train) -> None:
    """The step hanging under the tender's front corner on its two rods."""
    t.box((2.03, 2.31), (0.88, 1.12), (0.305, 0.317), WORN, 0.003)
    t.box((2.1, 2.27), (0.93, 1.0), (0.685, 0.703), PLATE, 0.004)
    t.box((2.1, 2.28), (0.995, 1.011), (0.7, 0.785), RED.shaded(1.05), 0.004)
    with t.fine():
        t.tube((2.19, 0.965, 0.29), (2.19, 0.965, 0.7), 0.0125, PLATE, 8)
        t.bolts([(x, 1.011, 0.742) for x in (2.135, 2.245)], (0, 1, 0), RED.shaded(1.15), 0.013)
        t.tube((1.96, 0.965, 0.72), (2.18, 0.965, 0.33), 0.0095, PLATE, 8)
        nut(t, (2.19, 0.965, 0.282), (2.19, 0.965, 0.305), 0.024)
        nut(t, (2.19, 0.965, 0.317), (2.19, 0.965, 0.337), 0.024)
        for x in (2.06, 2.28):
            t.box((x, x + 0.006), (0.89, 1.11), (0.317, 0.324), WORN.shaded(1.3))


def brakes(t: Train) -> None:
    """A block of wood before and behind each wheel on an iron strap, the shaft across that pushes them on, and the
    long rods beside the wheels."""
    wood = Paint((52, 48, 46), "matte")
    with t.both_sides():
        for x in AXLES:
            for way in (1, -1):
                turn = 0.0 if way > 0 else 180.0
                inner = arc(x, AXLE, AXLE + 0.012, turn - 27.0 * way, turn + 33.0 * way, 8)
                outer = arc(x, AXLE, AXLE + 0.125, turn + 33.0 * way, turn - 27.0 * way, 8)
                t.sheet("side", inner + outer, (0.725, 0.885), wood)
                strap = arc(x, AXLE, AXLE + 0.133, turn - 31.0 * way, turn + 38.0 * way, 9)
                t.bar([(u, 0.805, v) for u, v in strap], 0.07, 0.012, PLATE, up=(1, 0, 0))
                a = math.radians(38.0)
                top = (
                    x + way * (AXLE + 0.133) * math.cos(a),
                    0.805,
                    AXLE + (AXLE + 0.133) * math.sin(a),
                )
                t.bar([top, (top[0] - way * 0.02, 0.805, 0.88)], 0.07, 0.014, PLATE, up=(1, 0, 0))
                low = Vector(
                    (
                        x + way * (AXLE + 0.133) * math.cos(math.radians(29)),
                        0,
                        AXLE - 0.619 * math.sin(math.radians(29)),
                    )
                )
                t.tube((low.x, 0.76, low.z), (low.x, 0.965, low.z), 0.024, PLATE, 10)
                with t.fine():
                    for lift in (-12.0, 12.0):
                        a = math.radians(turn + lift)
                        r = AXLE + 0.139
                        spot = Vector((x + r * math.cos(a), 0.805, AXLE + r * math.sin(a)))
                        t.bolts([spot], spot - Vector((x, 0.805, AXLE)), IRON, 0.014)
                    t.turned(
                        (low.x, 0.965, low.z),
                        (low.x, 9, low.z),
                        [(0, 0.034), (0.012, 0.034), (0.016, 0.02), (0.03, 0.018)],
                        IRON,
                        12,
                    )
        reach = 0.618 * math.cos(math.radians(29))
        drop = AXLE - 0.619 * math.sin(math.radians(29))
        front, back = AXLES
        for (a, za), (b, zb), y in (
            ((front - reach, drop), (back - reach, drop), 0.945),
            ((front + reach, drop), (back - 0.43, drop + 0.075), 0.922),
        ):
            with t.fine():
                t.tube((a, y, za), (b, y, zb), 0.0125, PLATE, 8)
                for x, z, way in ((a, za, -1), (b, zb, 1)):
                    t.box(
                        (min(x, x + way * 0.09), max(x, x + way * 0.09)),
                        (y - 0.017, y + 0.017),
                        (z - 0.022, z + 0.022),
                        PLATE,
                        0.004,
                    )
        x, z = 0.25, 0.53
        t.box((x - 0.085, x + 0.085), (0.87, 0.99), (0.785, 0.803), PLATE, 0.004)
        t.sheet(
            "side",
            [
                (x - 0.038, 0.79),
                (x - 0.032, z),
                *arc(x, z, 0.052, 200.0, 340.0, 8),
                (x + 0.032, z),
                (x + 0.038, 0.79),
            ],
            (0.912, 0.934),
            PLATE,
            bevel=0.004,
        )
        t.turned(
            (x, 0.93, z),
            (x, 9, z),
            [(0.0, 0.048), (0.02, 0.046), (0.024, 0.03), (0.034, 0.028)],
            IRON,
            14,
        )
        with t.fine():
            lever = [(x - 0.046, z + 0.1), (x + 0.067, z - 0.114)]
            shape = arc(*lever[0], 0.026, 20.0, 205.0, 6) + arc(*lever[1], 0.026, 200.0, 385.0, 6)
            t.sheet("side", shape, (0.79, 0.815), PLATE, bevel=0.003)
            t.tube((lever[0][0], 0.80, lever[0][1]), (back + 0.6, 0.80, 0.615), 0.016, PLATE, 8)
            t.tube((lever[1][0], 0.80, lever[1][1]), (front - 0.6, 0.80, 0.47), 0.016, PLATE, 8)
            for u, v in lever:
                t.tube((u, 0.775, v), (u, 0.83, v), 0.013, IRON, 8)
    t.tube((0.25, -0.93, 0.53), (0.25, 0.93, 0.53), 0.03, PLATE, 12)
    with t.fine():
        # From the wheel on the right arm down to the shaft.
        t.tube((2.03, -0.795, 0.6), (2.03, -0.795, 1.1), 0.02, PLATE, 8)
        t.sheet(
            "side",
            [(0.225, 0.53), (0.275, 0.53), (0.43, 0.6), (0.41, 0.625)],
            (-0.57, -0.545),
            PLATE,
        )
        t.tube((0.42, -0.5575, 0.61), (2.0, -0.5575, 0.64), 0.014, PLATE, 8)
        t.box((1.96, 2.06), (-0.82, -0.53), (0.61, 0.67), PLATE, 0.006)


def tail(t: Train) -> None:
    """The beam across the back with its red plank, the buffers, the hook, a socket for a lamp and the guard irons."""
    low, high, face = 0.742, 1.142, -1.728
    t.box((face, -1.523), (-1.09, 1.09), (low, high), BLACK, 0.01)
    plank = 0.722
    t.box((face - 0.024, face), (-plank, plank), (low + 0.035, high - 0.03), BEAM_RED, 0.004)
    inner = rect(-plank + 0.012, plank - 0.012, low + 0.047, high - 0.042)
    with t.fine():
        t.lining("back", face - 0.024, inner, 0.011, Paint((222, 190, 128)))
        t.box((face - 0.004, -1.53), (-1.092, 1.092), (high, high + 0.008), PLATE, 0.002)
        for y in (-0.6, 0.6):
            for z in (0.86, 1.03):
                t.bolts([(face - 0.024, y, z)], (-1, 0, 0), BEAM_RED.shaded(0.9), 0.022)
        for z in (0.88, 1.0):
            t.lining(
                "back",
                face - 0.024,
                [(-plank + 0.02, z), (plank - 0.02, z + 0.004)],
                0.005,
                BEAM_RED.shaded(0.7),
                closed=False,
            )
        t.bolts(
            [(-1.625, y, high + 0.008) for y in (-1.02, -0.74, 0.0, 0.74, 1.02)],
            (0, 0, 1),
            IRON,
            0.016,
        )
    buffers(t, face, -1, 1.0, 1.139)
    t.hook(face - 0.024, 0.948, -1, IRON, square=False)
    t.links([(face - 0.239, 0, 0.971), (face - 0.246, 0, 0.5)], IRON, 0.25, 0.0155)
    y = -0.93
    t.box((-1.68, -1.57), (y - 0.055, y + 0.055), (high, high + 0.016), PLATE, 0.003)
    socket, hole = (
        rect(-1.665, -1.585, y - 0.04, y + 0.04),
        rect(-1.648, -1.602, y - 0.022, y + 0.022),
    )
    t.sheet("top", socket, (high + 0.016, high + 0.105), PLATE, [hole])
    with t.both_sides():
        leg = [
            (-1.64, 0.66, 0.76),
            (-1.64, 0.66, 0.42),
            (-1.642, 0.672, 0.31),
            (-1.647, 0.712, 0.225),
            (-1.652, 0.752, 0.15),
            (-1.655, 0.768, 0.075),
        ]
        t.bar(leg, 0.022, 0.062, PLATE, up=(1, 0, 0))
        with t.fine():
            t.box((-1.68, -1.6), (0.62, 0.7), (0.735, 0.745), PLATE, 0.003)
            t.tube((-1.63, 0.665, 0.46), (-1.5, 0.735, 0.6), 0.011, PLATE, 8)
            t.box((-1.72, -1.535), (1.09, 1.099), (low + 0.02, high - 0.02), IRON, 0.003)
            t.bolts([(-1.63, 1.099, z) for z in (0.83, 0.95, 1.07)], (0, 1, 0), IRON, 0.014)
    back = TANK[0]
    for y in (0.48, -0.4):
        with t.fine():
            t.box((back - 0.03, back - 0.004), (y - 0.025, y + 0.025), (1.485, 1.66), PLATE, 0.004)
            t.bolts([(back - 0.03, y, z) for z in (1.51, 1.55)], (-1, 0, 0), IRON, 0.01)
    t.lamp(back - 0.095, 0.48, 1.585, -1, PLATE, Paint((214, 40, 34)))
    for z in (1.56, 1.9):
        rung = [
            (back, -0.79, z),
            (back - 0.08, -0.79, z),
            (back - 0.08, -0.53, z),
            (back, -0.53, z),
        ]
        with t.fine():
            t.pipe(rung, 0.0125, PLATE, 8, 0.03)
            for y in (-0.79, -0.53):
                t.turned(
                    (back, y, z),
                    (-9, y, z),
                    [(0.0, 0.026), (0.005, 0.026), (0.008, 0.016)],
                    PLATE,
                    12,
                )


def load(t: Train) -> None:
    """The coal between the arms, falling away to the plate it is shovelled over, and the tool box behind it."""
    first, last, half = -0.62, 2.03, 0.585

    def top(x: float, y: float) -> float:
        along = (x - first) / (last - first)
        ridge = 0.36 * math.sin(math.pi * min(1.0, 0.3 + along * 0.7)) ** 0.8
        drop = 0.8 * max(0.0, (along - 0.68) / 0.32) ** 1.4
        rough = 0.07 * noise.noise(Vector((x * 2.7, y * 2.7, 1.3))) + 0.03 * noise.noise(
            Vector((x * 9, y * 9, 4.1))
        )
        return 2.0 + ridge * (1.0 - 0.75 * (y / half) ** 2) - drop + rough

    t.coal((first, last), (-half, half), top, 7, (0.09, 0.2))
    rng = random.Random(12)

    def piece() -> Paint:
        return COAL.varied(rng, 0.35).as_("paint" if rng.random() < 0.16 else "matte")

    with t.fine():
        for k in range(210):
            x, y = rng.uniform(first if k % 2 else 1.2, last - 0.02), rng.uniform(-half, half)
            t.lump((x, y, top(x, y) + 0.01), rng.uniform(0.02, 0.055), piece(), rng)
        for _ in range(14):
            x, y = rng.uniform(2.12, 2.36), rng.gauss(0.0, 0.25)
            t.lump((x, y, 1.09), rng.uniform(0.01, 0.028), piece(), rng)
    plank = Paint((50, 45, 43), "matte")
    with t.tinted(patches(0.18, 0.3, 9.0)):
        t.boards(
            "front",
            (-0.588, 0.588),
            (1.08, 1.62),
            (2.066, 2.096),
            2,
            plank,
            seed=2,
            spread=0.2,
            groove=0.006,
        )
    with t.both_sides():
        t.box((2.05, 2.106), (0.574, 0.588), (1.08, 2.072), PLATE)
        t.box((2.098, 2.106), (0.53, 0.588), (1.08, 2.072), PLATE)
        t.bolts(
            [(2.106, 0.554, z) for z in (1.17, 1.32, 1.47, 1.62, 1.77, 1.92)],
            (1, 0, 0),
            IRON,
            0.013,
        )
    tool_box(t)
    brake_wheel(t)
    with t.fine():
        shovel(t)
        # The levers of the valves that let the water into the hoses.
        for x, y in ((1.8, -0.8), (2.0, 0.8)):
            t.turned(
                (x, y, 2.084),
                (x, y, 9),
                [(0.0, 0.032), (0.014, 0.03), (0.018, 0.012), (0.1, 0.011)],
                PLATE,
                10,
            )
            nut(t, (x, y, 2.18), (x, y, 2.2), 0.017)
            t.tube((x, y, 2.17), (x + 0.125, y, 2.176), 0.0085, PLATE, 8)
            t.ball((x + 0.13, y, 2.176), 0.0145, PLATE, 8)


def shovel(t: Train) -> None:
    """The fireman's shovel, left standing in the coal behind the plate."""
    ash = Paint((146, 112, 74), "matte")
    with t.moved(1.86, -0.22, 1.3, -26.0, "Y"), t.moved(0, 0, 0, 13.0, "X"):
        blade = [(-0.13, 0.0), (-0.14, 0.3), (-0.1, 0.355), (0.1, 0.355), (0.14, 0.3), (0.13, 0.0)]
        t.sheet("front", blade, (-0.004, 0.004), WORN)
        with t.fine():
            t.tube((0, 0, 0.33), (0, 0, 0.44), 0.024, WORN, 8)
        t.pipe(curved([(0, 0, 0.4), (0.012, 0, 0.62), (0, 0, 0.86)], 4), 0.0165, ash, 8, 0)
        t.tube((0, -0.055, 0.87), (0, 0.055, 0.87), 0.0165, ash, 8)


def tool_box(t: Train) -> None:
    """A plank chest across the tank with a boarded lid, iron at its corners and a padlock."""
    (a, b), half, low, high = (-1.263, -0.643), 0.62, 2.084, 2.57
    wood = Paint((112, 50, 38), "matte")
    with t.tinted(patches(0.16, 0.16, 3.0)):
        chest(t, (a, b), half, (low, high), wood)
    with t.fine():
        for y in (-0.36, 0.36):
            t.box(
                (a - 0.036, b + 0.02),
                (y - 0.026, y + 0.026),
                (high + 0.034, high + 0.041),
                PLATE,
                0.002,
            )
            t.box(
                (a - 0.036, a - 0.03),
                (y - 0.026, y + 0.026),
                (low + 0.12, high + 0.041),
                PLATE,
                0.002,
            )
            t.tube(
                (a - 0.036, y - 0.035, high + 0.014),
                (a - 0.036, y + 0.035, high + 0.014),
                0.011,
                PLATE,
                8,
            )
            t.bolts(
                [(x, y, high + 0.041) for x in (-1.2, -1.02, -0.84, -0.68)], (0, 0, 1), PLATE, 0.009
            )
            t.bolts([(a - 0.036, y, z) for z in (2.26, 2.4)], (-1, 0, 0), PLATE, 0.009)
        for x in (a, b):
            for y in (-half, half):
                w = math.copysign(0.004, y)
                u = 0.004 if x == b else -0.004
                t.box(sorted((x + u, x - 12 * u)), sorted((y, y + w)), (low, high), PLATE, 0.001)
                t.box(sorted((x, x + u)), sorted((y + w, y - 12 * w)), (low, high), PLATE, 0.001)
        t.box((b, b + 0.036), (-0.022, 0.022), (high - 0.09, high + 0.03), IRON, 0.003)
        t.box((b + 0.012, b + 0.036), (-0.026, 0.026), (high - 0.155, high - 0.1), BRASS, 0.006)
        shackle = [
            (b + 0.024, -0.016, high - 0.1),
            (b + 0.024, -0.016, high - 0.07),
            (b + 0.024, 0.016, high - 0.07),
            (b + 0.024, 0.016, high - 0.1),
        ]
        t.pipe(shackle, 0.0045, STEEL, 6, 0.015)
        for y in (-half, half):
            s = math.copysign(1.0, y)
            loop = [
                (-1.04, y, 2.36),
                (-1.04, y + s * 0.035, 2.35),
                (-0.87, y + s * 0.035, 2.35),
                (-0.87, y, 2.36),
            ]
            t.pipe(loop, 0.009, PLATE, 8, 0.02)


def chest(
    t: Train, ends: tuple[float, float], half: float, z: tuple[float, float], wood: Paint
) -> None:
    """The boards of the tool box."""
    (a, b), (low, high) = ends, z
    for x in (a, b):
        at = (x, x + 0.03) if x < b else (x - 0.03, x)
        t.boards("front", (-half, half), (low, high), at, 3, wood, seed=8, groove=0.004)
    for y in (-half, half):
        at = (y, y + 0.03) if y < 0 else (y - 0.03, y)
        t.boards("side", (a + 0.03, b - 0.03), (low, high), at, 3, wood, seed=9, groove=0.004)
    t.boards(
        "top",
        (a - 0.03, b + 0.03),
        (-half - 0.03, half + 0.03),
        (high, high + 0.034),
        5,
        wood,
        seed=3,
        groove=0.005,
    )


def brake_wheel(t: Train) -> None:
    """The hand brake on the right arm, its wheel tilted to the fireman."""
    x, y, z = 2.03, -0.795, 2.084
    stem = [
        (0.0, 0.062),
        (0.014, 0.062),
        (0.018, 0.032),
        (0.075, 0.026),
        (0.08, 0.034),
        (0.092, 0.034),
        (0.096, 0.017),
        (0.17, 0.017),
    ]
    t.turned((x, y, z), (x, y, 9), stem, PLATE, 12)
    way = Vector((math.sin(math.radians(26)), 0, math.cos(math.radians(26))))
    hub = Vector((x, y, z + 0.175))
    handwheel(t, hub, way, 0.2, Paint((56, 56, 60), "iron"), 4)
    grip = hub + way.cross(Vector((0, 1, 0))).normalized() * 0.187 + way * 0.03
    knob = [(0.0, 0.013), (0.02, 0.012), (0.075, 0.018), (0.095, 0.014), (0.102, 0.0)]
    t.turned(grip, grip + way, knob, PLATE, 8, caps=False)
    with t.fine():
        t.bolts(
            [
                (x + 0.045 * u, y + 0.045 * v, z + 0.014)
                for u, v in ((1, 1), (1, -1), (-1, 1), (-1, -1))
            ],
            (0, 0, 1),
            IRON,
            0.011,
        )


def couplings(t: Train) -> None:
    """What joins the tender to the engine: the bar she is pulled by and the two leather hoses that bring the water."""
    t.sheet(
        "top",
        [(2.2, -0.05), *arc(2.52, 0.0, 0.07, -90.0, 90.0, 8), (2.2, 0.05)],
        (0.88, 0.915),
        WORN,
    )
    with t.fine():
        t.tube((2.52, 0, 0.84), (2.52, 0, 0.96), 0.024, IRON, 10)
    rubber = Paint((58, 46, 40), "matte")
    with t.both_sides():
        # The box of the valve under the tank, a stub out of it, and the hose that reaches over to the engine.
        x, y = 2.02, 0.62
        t.tube((x, y, 0.6), (x, y, 1.05), 0.045, PLATE, 12)
        t.box((x - 0.09, x + 0.09), (y - 0.075, y + 0.075), (0.37, 0.6), PLATE, 0.012)
        t.tube((x + 0.08, y, 0.46), (x + 0.24, y, 0.46), 0.04, PLATE, 12)
        with t.fine():
            t.turned((x, y, 0.6), (x, y, 9), [(0.0, 0.08), (0.018, 0.08), (0.02, 0.046)], PLATE, 12)
            t.bolts(
                [
                    (x + 0.06 * u, y + 0.06 * v, 0.618)
                    for u, v in ((1, 1), (1, -1), (-1, 1), (-1, -1))
                ],
                (0, 0, 1),
                IRON,
                0.012,
            )
            t.turned(
                (x + 0.09, y, 0.46),
                (9, y, 0.46),
                [(0.0, 0.068), (0.018, 0.068), (0.02, 0.042)],
                PLATE,
                12,
            )
            hose = curved(
                [
                    (x + 0.2, y, 0.46),
                    (x + 0.36, y, 0.445),
                    (x + 0.6, 0.655, 0.51),
                    (x + 0.76, 0.69, 0.64),
                    (x + 0.88, 0.7, 0.66),
                ],
                5,
            )
            t.pipe(hose, 0.036, rubber, 10, 0)
            nut(t, (x + 0.2, y, 0.46), (x + 0.26, y, 0.459), 0.055, BRASS)
            nut(t, (x + 0.83, 0.7, 0.66), (x + 0.88, 0.7, 0.66), 0.052, BRASS)


def tender() -> None:
    t = Train()
    line = Round()
    chassis(t)
    brakes(t)
    tank(t, line)
    deck(t)
    flare(t, line)
    load(t)
    tail(t)
    couplings(t)
    t.grime(0.25, 1.0)
    t.drop_hidden(20.0)
    t.save("tnd_coppernob")


main()
