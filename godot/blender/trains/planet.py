"""The Liverpool & Manchester's "Planet" of 1830 with her tender, after the replica that runs at Manchester.

Shapes and sizes are the old game's drawing's (`PlanetType` and `PlanetTender` in `trains.py`), measured off photos.
What that drawing left out is measured off one more, taken from beside and above at Carrog in 2013. x is forward from
each vehicle's middle, y to its left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Callable, Sequence
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    COPPER,
    GLASS,
    STEEL,
    WHITE,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    circle,
    curved,
    grain,
    patches,
    rect,
    ribbon,
    rounded,
    spaced,
    strung,
)

GREEN = Paint((42, 108, 74), "gloss")
BLACKED = Paint((45, 44, 47), "gloss")
SOOTY = Paint((45, 43, 46))
GEAR = Paint((31, 31, 34), "iron")
FORGED = Paint((56, 56, 61), "iron")
STAVES = Paint((178, 118, 62), "gloss")
BRASS = Paint((250, 206, 116), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
HOOP = Paint((255, 228, 158), "metal")
IVORY = Paint((228, 218, 188))
BEAM_OAK = Paint((192, 146, 86))
TIMBER = Paint((104, 78, 54), "matte")
MAHOGANY = Paint((112, 62, 38), "gloss")
DECK = Paint((150, 106, 72), "matte")
TYRE = Paint((134, 128, 120), "iron")
RUST = Paint((122, 82, 58), "matte")
SOOT = Paint((20, 19, 19), "matte")
INK = Paint((34, 32, 34))
CHALK = Paint((236, 232, 222))

BARREL = (1.53, 0.49)
"""How high a boiler's middle is and how big round, here the wood round the barrel."""
DRUM = (1.5, 0.575)
SHELL = (1.55, 0.515)
JOINT, BACK = -0.985, -1.765
SMOKEBOX = (0.965, 1.572)
FRAME = (0.87, 0.98)
REAR = -2.655
BEAM = (1.932, 2.158)
DRIVER = (-0.755, 0.762)
LEADING = (0.889, 0.452)


def _arched(r: float, z: float, low: float, n: int = 40) -> Outline:
    """A round top r big about a middle z high, on straight sides down to `low`: (y, z)."""
    return [(r, low), *arc(0.0, z, r, 0.0, 180.0, n), (-r, low)]


def _round_way(z: float) -> Callable[[Vector], Point]:
    """Which way a sheet bent over a middle z high faces at a point of it."""
    return lambda p: (0.0, p.y, max(0.0, p.z - z))


def _studs(t: Train, points: list[Point], way: Point, paint: Paint, r: float = 0.019) -> None:
    """The big round heads along the frames."""
    with t.fine():
        for p in points:
            tip = tuple(a + b for a, b in zip(p, way, strict=True))
            dome = [(0.0, r), (0.35 * r, 0.96 * r), (0.7 * r, 0.7 * r), (0.9 * r, 0.0)]
            t.turned(p, tip, dome, paint, 9, caps=False)


def _pin(t: Train, x: float, y: tuple[float, float], z: float, r: float, paint: Paint) -> None:
    """A pin across the engine with a nut on its outer end."""
    long = y[1] - y[0]
    shape = [(0.0, 0.8 * r), (0.006, r), (long - 0.03, r), (long - 0.03, 1.3 * r)]
    shape += [(long - 0.012, 1.3 * r), (long - 0.012, 0.75 * r), (long, 0.7 * r)]
    t.turned((x, y[0], z), (x, 9.0, z), shape, paint, 14)


def _panel(
    t: Train, corners: Sequence[Point], n: int, m: int, paint: Paint, outward: Point
) -> None:
    """A flat four-cornered plate cut into n by m, for `tinted` to show on."""
    a, b, c, d = (Vector(p) for p in corners)
    rows = [
        [a.lerp(b, i / n).lerp(d.lerp(c, i / n), j / m) for i in range(n + 1)] for j in range(m + 1)
    ]
    for low, high in pairwise(rows):
        for i in range(n):
            t.face([low[i], low[i + 1], high[i + 1], high[i]], paint, outward)


# The engine


def frames(t: Train) -> None:
    """The deep frames outside the wheels, ash between iron plates, rising to the beam ahead; the horns that hold
    the axleboxes, and the rods that tie them together."""
    low, high = 0.9, 1.1

    def side(drop: float) -> Outline:
        rise = curved([(1.64, high), (1.76, 1.112), (1.86, 1.155), (1.932, 1.236)], 5)
        top = [(p.x, p.y - drop) for p in rise[::-1]]
        along = [(p.x, high - drop) for p in spaced((1.6, 0), (REAR, 0), 0.24)]
        return [(REAR, low + drop), (1.932, low + drop), *top, *along]

    with t.both_sides():
        inner, outer = FRAME
        with t.tinted(grain(strength=0.45)), t.faint(BLACKED):
            t.sheet("side", side(0.005), (inner + 0.014, outer - 0.014), TIMBER)
        t.sheet("side", side(0.0), (outer - 0.014, outer), BLACKED, bevel=0.002)
        t.sheet("side", side(0.0), (inner, inner + 0.014), BLACKED)

        driver = [(-1.195, low), (-1.075, low), (-0.965, 0.82), (-0.965, 0.545), (-0.545, 0.545)]
        driver += [(-0.545, 0.82), (-0.435, low), (-0.425, low), (-0.425, high), (-1.195, high)]
        turns = (0.0, 0.06, 0.06, 0.02, 0.02, 0.06, 0.04, 0.0, 0.0, 0.0)
        gap = rect(-0.868, -0.642, 0.59, 0.893, 0.012, 2)
        leading = [(0.515, low), (0.6, low), (0.682, 0.8), (0.728, 0.285), (1.05, 0.285)]
        leading += [(1.096, 0.8), (1.178, low), (1.25, low), (1.25, high), (0.515, high)]
        holes = [rect(0.806, 0.972, 0.69, 0.882, 0.006, 2), rect(0.792, 0.986, 0.345, 0.6, 0.01, 2)]
        for outline, cut in ((driver, [gap]), (leading, holes)):
            horn = rounded(outline, turns, 4)
            t.sheet("side", horn, (outer, outer + 0.012), BLACKED, cut, bevel=0.002)
            t.sheet("side", horn, (inner, inner + 0.012), BLACKED, cut)
        for x, z in ((DRIVER[0], (0.55, 0.9)), (LEADING[0], (0.3, 0.88))):
            reach = 0.128 if x < 0 else 0.112
            for way in (-1, 1):
                cheek = tuple(sorted((x + way * reach, x + way * (reach + 0.035))))
                t.box(cheek, (inner + 0.012, outer), z, FORGED)
        t.box((-0.965, -0.545), (inner + 0.01, outer - 0.002), (0.548, 0.585), FORGED, 0.004)
        t.box((0.73, 1.05), (inner + 0.01, outer - 0.002), (0.288, 0.33), FORGED, 0.004)

        t.box(
            (REAR - 0.004, REAR + 0.2), (outer - 0.004, outer + 0.007), (low, high), BLACKED, 0.002
        )
        out = (0.0, 1.0, 0.0)
        rows = (0.948, 1.052)
        plain = (-2.268, -2.066, -1.865, -1.461, -1.261, -0.27, 0.43, 1.365, 1.55, 1.73, 1.87)
        lapped = (-1.15, -1.055, -0.865, -0.66, -0.47, 0.565, 0.79, 0.985, 1.2)
        _studs(t, [(x, outer, z) for x in plain for z in rows], out, BLACKED)
        _studs(t, [(x, outer + 0.012, z) for x in lapped for z in rows], out, BLACKED)
        ends = [(x, outer + 0.007, z) for x in (-2.605, -2.505) for z in rows]
        _studs(t, ends, out, BLACKED)
        small = [(x, z) for x in (-0.918, -0.592) for z in (0.6, 0.675, 0.75, 0.83)]
        small += [(0.748, 0.86), (1.03, 0.86), (0.756, 0.7), (1.022, 0.7), (0.76, 0.5)]
        small += [(1.018, 0.5), (0.76, 0.385), (1.018, 0.385)]
        t.bolts([(x, outer + 0.012, z) for x, z in small], out, FORGED, 0.013)

        for x, z, wide, tall in ((*DRIVER, 0.105, 0.106), (*LEADING, 0.09, 0.112)):
            box = [(x + wide, z + tall), (x - wide, z + tall)]
            box = [*rounded([(x + wide, z), *box, (x - wide, z)], (0, 0.022, 0.022, 0), 4)]
            box += arc(x, z, wide, 180.0, 360.0, 14)[1:-1]
            t.sheet("side", box, (0.95, 1.062), BLACKED, bevel=0.011)
            t.tube((x, 0.8, z), (x, 0.96, z), 0.055, FORGED)
            t.bolts([(x + a, 1.062, z) for a in (-0.6 * wide, 0.6 * wide)], out, FORGED, 0.01)
        x, top = DRIVER[0], DRIVER[1] + 0.106
        cup = [(0.0, 0.024), (0.008, 0.024), (0.01, 0.017), (0.03, 0.017), (0.033, 0.02)]
        cup += [
            (0.038, 0.017),
            (0.078, 0.017),
            (0.08, 0.021),
            (0.094, 0.021),
            (0.1, 0.012),
            (0.103, 0),
        ]
        t.turned((x, 1.012, top), (x, 1.012, 9), cup, BRASS, 14)
        with t.fine():
            nipple = [(0.0, 0.012), (0.012, 0.012), (0.014, 0.007), (0.034, 0.007), (0.036, 0.0)]
            t.turned((LEADING[0], 1.012, 0.564), (LEADING[0], 1.012, 9), nipple, BRASS, 10)

            for a, b in (
                ((1.9, 0.895), (1.055, 0.35)),
                ((0.722, 0.33), (-0.542, 0.572)),
                ((-0.952, 0.572), (-1.985, 0.888)),
            ):
                at = outer + 0.032
                t.tube((a[0], at, a[1]), (b[0], at, b[1]), 0.015, STEEL.shaded(0.62), 10)
                for x, z in (a, b):
                    t.turned((x, outer, z), (x, 9, z), [(0, 0.03), (0.046, 0.03)], FORGED, 12)
                    t.bolts([(x, outer + 0.046, z)], out, FORGED, 0.02)

    t.box((REAR, REAR + 0.06), (-0.872, 0.872), (0.86, 1.095), BLACKED, 0.004)
    row = [(REAR, y, z) for y in (-0.7, -0.45, 0.45, 0.7) for z in (0.93, 1.03)]
    _studs(t, row, (-1.0, 0.0, 0.0), BLACKED, 0.024)
    t.box((REAR - 0.015, REAR), (-0.16, 0.16), (0.72, 1.0), FORGED, 0.004)
    t.box((-1.0, 1.02), (-0.03, 0.03), (0.86, 0.92), GEAR)


def springs(t: Train) -> None:
    """The leaf springs over the axleboxes, carrying the frames on long links from their ends."""
    with t.both_sides():
        for x, half, leaves, camber in ((DRIVER[0], 0.437, 10, 0.038), (LEADING[0], 0.39, 6, 0.03)):
            end = 1.374
            t.spring(x, 0.922, end, 2 * half + 0.05, FORGED, leaves, camber, 0.088, 0.0115)
            t.tube((x, 0.922, 0.86), (x, 0.922, end - camber - leaves * 0.0115), 0.021, RUST, 12)
            with t.fine():
                t.box((x - 0.03, x + 0.03), (0.892, 0.952), (1.098, 1.112), FORGED, 0.003)
            for way in (-1, 1):
                at = x + way * half
                _pin(t, at, (0.8, 1.048), 1.4, 0.0245, FORGED)
                _pin(t, at, (0.84, 1.05), 1.032, 0.022, FORGED)
                for y in (0.824, 0.998):
                    link = rounded(
                        [
                            (at - 0.023, 1.0),
                            (at + 0.023, 1.0),
                            (at + 0.023, 1.43),
                            (at - 0.023, 1.43),
                        ],
                        0.022,
                        3,
                    )
                    t.sheet("side", link, (y, y + 0.018), BLACKED, bevel=0.003)
                    eye = [(0.0, 0.034), (0.004, 0.037), (0.02, 0.037), (0.024, 0.034)]
                    with t.fine():
                        for z in (1.4, 1.032):
                            t.turned((at, y - 0.003, z), (at, 9, z), eye, BLACKED, 14)


def beam(t: Train) -> None:
    """The oak beam across the front between black plates, rounded and worn at its ends, with her number, the
    buffers, the drawhook on its spring and the irons for lamps."""
    back, face = BEAM
    middle, r, half, low, high = (back + face) / 2, (face - back) / 2, 0.955, 0.865, 1.236
    steps = 22
    for s in (-1, 1):
        ends = arc(middle, s * half, r, 0.0 if s > 0 else 180.0, 180.0 if s > 0 else 360.0, 14)
        levels = [low + (high - low) * i / 5 for i in range(6)]
        with t.tinted(patches(0.09, 0.3, 3.0 + s)):
            for (x0, y0), (x1, y1) in pairwise(ends):
                for z0, z1 in pairwise(levels):
                    wall = [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)]
                    t.face(wall, BEAM_OAK, (x0 + x1 - 2 * middle, y0 + y1 - 2 * s * half, 0))
        with t.tinted(grain((0, 1, 0), 0.4, 5.0)):
            t.face([(x, y, high) for x, y in ends], BEAM_OAK.shaded(0.66), (0, 0, 1))
        t.face([(x, y, low) for x, y in ends], BEAM_OAK.shaded(0.4), (0, 0, -1))
        for plate, lip in ((back, -0.006), (face, 0.006)):
            t.box(
                tuple(sorted((plate, plate + lip))),
                (-half - 0.02, half + 0.02),
                (low, high),
                BLACKED,
            )
    ys = [-half + 2 * half * i / steps for i in range(steps + 1)]
    xs = [back + (face - back) * i / 6 for i in range(7)]
    with t.tinted(grain((0, 1, 0), 0.45, 9.0)):
        for y0, y1 in pairwise(ys):
            for i, (x0, x1) in enumerate(pairwise(xs)):
                tone = BEAM_OAK.shaded(0.62 if i % 5 else 0.42)
                t.face([(x0, y0, high), (x1, y0, high), (x1, y1, high), (x0, y1, high)], tone)
    t.face([(back, -half, low), (back, half, low), (face, half, low), (face, -half, low)], GEAR)

    face += 0.006
    for y in (-0.835, 0.835):
        s = 1 if y > 0 else -1
        t.box((face, 2.25), (y - 0.165, y + 0.165), (0.884, high + 0.002), BLACKED, 0.012)
        t.leather_buffer(2.25, y, 1.1, 1, 0.405, 0.158, iron=BLACKED)
        block = [(2.21, y + s * 0.165, z) for z in (0.96, 1.16)]
        _studs(t, block, (0.0, s, 0.0), BLACKED, 0.014)
    for words, y, z, tall in (
        ("N", -0.43, 1.055, 0.2),
        ("o", -0.27, 1.1, 0.102),
        ("9", 0.34, 1.055, 0.2),
    ):
        with t.fine():
            t.lettering(words, "front", face, (y, z), tall, CHALK, "clarendon")

    t.box((face, face + 0.02), (-0.1, 0.1), (0.965, 1.185), FORGED, 0.004)
    corners = [(face + 0.02, y, z) for y in (-0.075, 0.075) for z in (0.99, 1.16)]
    t.bolts(corners, (1, 0, 0), FORGED, 0.015)
    t.box((face + 0.02, 2.295), (-0.036, 0.036), (1.03, 1.12), FORGED, 0.008)
    line = curved(
        [(2.26, 1.075), (2.335, 1.05), (2.38, 0.99), (2.437, 0.966), (2.49, 1.0), (2.503, 1.07)]
        + [(2.474, 1.13), (2.432, 1.155)],
        4,
    )
    n = len(line) - 1
    widths = [0.082 - 0.02 * i / n - 0.05 * max(0.0, i / n - 0.6) / 0.4 for i in range(n + 1)]
    t.sheet(
        "side", ribbon([(p.x, p.y) for p in line], widths), (-0.027, 0.027), FORGED, bevel=0.011
    )
    with t.fine():
        t.links([(2.43, 0, 1.02), (2.43, 0, 0.36)], FORGED, 0.27, 0.0145)

    with t.fine():
        t.coil((1.74, 0, 1.075), (back - 0.008, 0, 1.075), 0.103, 8, 0.0125, BLACKED)
        t.tube((1.67, 0, 1.075), (back, 0, 1.075), 0.021, FORGED, 10)
        t.tube((1.722, 0, 1.075), (1.736, 0, 1.075), 0.128, FORGED, 24)
        t.bolts([(1.722, 0, 1.075)], (-1, 0, 0), FORGED, 0.036)
        for y in (-0.8, 0.0, 0.8):
            t.box((back - 0.014, back - 0.006), (y - 0.02, y + 0.02), (1.2, 1.385), FORGED, 0.002)
            t.box(
                (back - 0.014, back + 0.05),
                (y - 0.02, y + 0.02),
                (high, high + 0.008),
                FORGED,
                0.002,
            )
            t.bolts([(back + 0.03, y, high + 0.008)], (0, 0, 1), FORGED, 0.01)


def wheels(t: Train) -> None:
    """The big driving wheels ahead of the firebox and the little leading ones, round iron spokes let into green
    rims; between them the cylinders under the smokebox and the rods that drive the cranked axle."""
    x, r = DRIVER
    t.wheels(
        *(x, r, GREEN, 14, TYRE, GREEN, (0.052, 0.044), 0.15),
        angle=90.0,
        ferrule=0.034,
        axle=False,
        sides=60,
    )
    t.wheels(
        *(*LEADING, GREEN, 9, TYRE, GREEN, (0.05, 0.042), 0.115),
        angle=20.0,
        left=25.0,
        ferrule=0.032,
        sides=48,
    )
    line, reach = 0.785, 1.16
    pins = t.crank_axle(x, r, [(-0.27, 0.203, 40.0), (0.27, 0.203, 130.0)], FORGED)
    for y, (px, pz) in pins.items():
        s = 1 if y > 0 else -1
        cross = px + math.sqrt(reach**2 - (pz - line) ** 2)
        t.rod((px, pz), (cross, line), y - s * 0.024, STEEL.shaded(0.8), (0.09, 0.06), 0.07, 0.048)
        t.tube((cross, y, line), (1.05, y, line), 0.022, STEEL, 12)
        t.box((cross - 0.09, cross + 0.09), (y - 0.055, y + 0.055), (0.722, 0.848), FORGED, 0.006)
        for z in (0.7, 0.85):
            t.box((0.06, 1.02), (y - 0.034, y + 0.034), (z, z + 0.022), STEEL.shaded(0.75), 0.003)
    with t.both_sides():
        plate = rect(-0.985, 1.02, 0.66, 0.9, 0.02, 3)
        holes = [rect(a, a + 0.34, 0.71, 0.85, 0.06, 4) for a in (-0.4, 0.05, 0.5)]
        t.sheet("side", plate, (0.43, 0.446), GEAR, holes)
        for y in (0.03, 0.1):
            t.turned(
                *((x + 0.05, y, r - 0.02), (x + 0.05, 9, r - 0.02)),
                [(0.0, 0.14), (0.004, 0.15), (0.036, 0.15), (0.04, 0.14)],
                FORGED,
                24,
            )

    t.box((1.02, 1.63), (-0.5, 0.5), (0.52, 0.95), GEAR, 0.012)
    t.box((1.63, 1.652), (-0.535, 0.535), (0.462, 0.95), BLACKED, 0.004)
    t.box((1.57, 1.7), (-0.535, 0.535), (0.455, 0.474), BLACKED, 0.004)
    t.bolts([(1.678, y, 0.474) for y in _steps(-0.5, 0.5, 13)], (0, 0, 1), FORGED, 0.013)
    t.bolts([(1.652, y, 0.505) for y in _steps(-0.49, 0.49, 11)], (1, 0, 0), FORGED, 0.012)
    for y in (-0.27, 0.27):
        cover = [
            (0.0, 0.196),
            (0.018, 0.196),
            (0.022, 0.15),
            (0.044, 0.14),
            (0.05, 0.07),
            (0.052, 0),
        ]
        t.turned((1.652, y, 0.72), (9, y, 0.72), cover, SOOTY, 32)
        t.bolts(around((1.67, y, 0.72), (1, 0, 0), 0.174, 10), (1, 0, 0), FORGED, 0.013)
    with t.fine():
        t.tube((1.715, -0.52, 0.53), (1.715, 0.52, 0.53), 0.013, GREEN, 8)
        for y in (-0.5, -0.1, 0.1, 0.5):
            t.box((1.7, 1.73), (y - 0.012, y + 0.012), (0.5, 0.64), GREEN, 0.003)
        for y in (-0.38, -0.16, 0.16, 0.38):
            cock = [(0.0, 0.016), (0.05, 0.016), (0.055, 0.01), (0.12, 0.01)]
            t.turned((1.6, y, 0.52), (1.6, y, -9), cock, BRASS, 8)


def _steps(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def boiler(t: Train) -> None:
    """The barrel in its varnished oak boards under brass hoops, between the riveted smokebox and the firebox's
    shell, both black iron with a round top on straight sides."""
    z, r = BARREL
    t.lagging((JOINT - 0.01, SMOKEBOX[0] + 0.01), BARREL, 40, STAVES, seed=5)
    hoops = (-0.925, -0.57, -0.281, 0.192, 0.395, 0.925)
    with t.faint(STAVES, 0.4):
        t.bands(hoops, (z, r), HOOP, 0.062)
    for x in hoops:
        with t.fine():
            t.box(
                (x - 0.028, x + 0.028), (-0.022, 0.022), (z - r - 0.03, z - r - 0.004), HOOP, 0.003
            )

    (back, front), (z, r) = SMOKEBOX, DRUM
    t.sheet("front", _arched(r, z, 0.93), (back, front), SOOTY)
    t.sheet("front", _arched(r + 0.008, z, 0.93), (back, back + 0.045), SOOTY, bevel=0.003)
    t.sheet("front", _arched(r + 0.014, z, 0.9), (front - 0.012, front + 0.018), SOOTY, bevel=0.004)
    head = SOOTY.shaded(1.25)
    for x, on in ((back + 0.022, 0.008), (front - 0.045, 0.0)):
        row = strung([(x, y, h) for y, h in _arched(r + on, z, 0.98)], 0.083)
        t.rivets(row, _round_way(z), head, 0.0125)
    face = front + 0.018
    ring = strung([(face, y, h) for y, h in _arched(r - 0.024, z, 0.95)], 0.074)
    t.bolts(ring, (1, 0, 0), head, 0.0135)
    door, middle = 0.4, 1.44
    plate = [
        (0.0, door),
        (0.012, door),
        (0.017, door - 0.006),
        (0.017, 0.31),
        (0.02, 0.3),
        (0.02, 0),
    ]
    t.turned((face, 0, middle), (9, 0, middle), plate, SOOTY.shaded(1.06), 56)
    with t.fine():
        for p in around((face + 0.017, 0, middle), (1, 0, 0), 0.362, 12, 15.0):
            peg = [(0.0, 0.011), (0.02, 0.011), (0.02, 0.0165), (0.036, 0.0165), (0.038, 0.012)]
            t.turned(p, (9, p.y, p.z), peg, FORGED.shaded(1.25), 6)
        for z0, half in ((1.655, 0.1), (1.165, 0.085)):
            foot, out = face + 0.018, face + 0.075
            grip = [(foot, -half, z0), (out, -half, z0), (out, half, z0), (foot, half, z0)]
            t.pipe(grip, 0.0095, STEEL, 8, 0.02)
            for y in (-half, half):
                t.turned((foot, y, z0), (9, y, z0), [(0, 0.022), (0.006, 0.02)], FORGED, 10)
        bracket = [(face, -0.45, 1.79), (face + 0.115, -0.45, 1.79)]
        t.bar(bracket, 0.05, 0.012, FORGED)
        t.box((face + 0.1, face + 0.11), (-0.472, -0.428), (1.73, 1.89), FORGED, 0.002)
        t.box((face, face + 0.012), (-0.49, -0.41), (1.75, 1.83), FORGED, 0.003)
    with t.both_sides():
        patch = [(0.0, r), (0.0, r + 0.01), (0.25, r + 0.01), (0.25, r)]
        t.turned((1.302, 0, z), (9, 0, z), patch, SOOTY, 4, caps=False, start=263.5, sweep=16.5)
        for h in (1.462, 1.572):
            side = math.sqrt((r + 0.01) ** 2 - max(0.0, h - z) ** 2)
            t.rivets([(x, side, h) for x in (1.345, 1.427, 1.509)], (0, 1, 0), head, 0.0165)
        t.rivets([(x, r, 1.45) for x in (1.08, 1.155, 1.23)], (0, 1, 0), head, 0.0125)

    (z, r) = SHELL
    t.sheet("front", _arched(r, z, 0.76), (BACK, JOINT), SOOTY)
    t.sheet("front", _arched(r + 0.012, z, 0.76), (JOINT - 0.045, JOINT), SOOTY, bevel=0.003)
    t.sheet("front", _arched(r + 0.01, z, 0.76), (BACK, BACK + 0.028), SOOTY, bevel=0.004)
    for x, on in ((JOINT - 0.022, 0.012), (JOINT - 0.08, 0.0), (BACK + 0.06, 0.0)):
        row = strung([(x, y, h) for y, h in _arched(r + on, z, 1.12)], 0.073)
        t.rivets(row, _round_way(z), head, 0.0165)
    with t.both_sides():
        rows = [
            (x + 0.05 * (k % 2), r, 1.4 - 0.075 * k)
            for k in range(4)
            for x in _steps(-1.5, -1.1, 5)
        ]
        t.rivets(rows, (0, 1, 0), head, 0.013)
        plug = [(0.0, 0.03), (0.012, 0.03), (0.012, 0.017), (0.03, 0.017)]
        with t.fine():
            t.turned((-1.5, 0.5, 1.66), (-1.5, 1.5, 1.66 + 0.24), plug, FORGED, 8)
        t.box((-1.325, -1.265), (r, r + 0.008), (1.44, 1.56), SOOTY, 0.002)

    with t.tinted(patches(0.16, 0.55, 4.0)):
        low, back = 0.25, -1.71
        for y in (-0.46, 0.46):
            wall = [(-1.62, y, low), (-1.0, y, low), (-1.0, y, 0.78), (back, y, 0.78)]
            _panel(t, wall, 8, 6, RUST, (0, y, 0))
        for (x0, z0), (x1, z1) in (
            ((-1.62, low), (back, 0.78)),
            ((-1.0, 0.78), (-1.0, low)),
            ((-1.0, low), (-1.62, low)),
        ):
            end = [(x0, -0.46, z0), (x0, 0.46, z0), (x1, 0.46, z1), (x1, -0.46, z1)]
            _panel(t, end, 8, 5, RUST, ((x0 + x1) / 2 + 1.33, 0, (z0 + z1) / 2 - 0.52))
        t.box((back - 0.012, back + 0.004), (-0.3, 0.3), (0.42, 0.7), RUST.shaded(0.7), 0.004)
    t.bolts(
        [(back - 0.012, y, z) for y in (-0.27, 0.27) for z in (0.45, 0.67)],
        (-1, 0, 0),
        FORGED,
        0.014,
    )
    t.box((-1.78, -0.98), (-0.53, 0.53), (0.76, 0.8), GEAR, 0.004)


def stays(t: Train) -> None:
    """The flat stays that hold the boiler on the frames, three a side."""
    with t.both_sides():
        for foot, head, wide in (
            ((1.465, 0.925), (1.487, 0.581, 1.442), 0.096),
            ((0.292, 0.925), (0.292, 0.468, 1.62), 0.104),
            ((-1.535, 0.925), (-1.605, 0.527, 1.44), 0.096),
        ):
            (x, y), z = foot, 1.118
            t.box((x - 0.09, x + 0.09), (0.866, 0.988), (1.1, z), BLACKED, 0.003)
            t.bolts([(x + a, y + 0.02, z) for a in (-0.07, 0.07)], (0, 0, 1), FORGED, 0.014)
            t.bar(
                [(x, y - 0.012, z - 0.004), head],
                wide,
                0.02,
                SOOTY.shaded(1.3).as_("gloss"),
                (0, 1, 0),
            )
        t.bolts([(0.292, 0.712, 1.38)], (0, 0.7, 0.7), FORGED, 0.012)
        spot = math.radians(68)
        out = (0.0, math.sin(spot), math.cos(spot))
        with t.moved(0.292, 0.0, BARREL[0], -68.0, "X"):
            t.box((-0.05, 0.05), (-0.062, 0.062), (0.49, 0.507), BLACKED, 0.003)
        bracket = [
            (x, 0.507 * out[1] + a * out[2], BARREL[0] + 0.507 * out[2] - a * out[1])
            for x in (0.264, 0.32)
            for a in (-0.035, 0.035)
        ]
        t.rivets(bracket, out, BLACKED, 0.014)
        t.box((-1.655, -1.555), (0.51, 0.529), (1.42, 1.572), BLACKED, 0.003)
        t.rivets(
            [(x, 0.529, z) for x in (-1.632, -1.578) for z in (1.475, 1.54)],
            (0, 1, 0),
            BLACKED,
            0.016,
        )


def chimney(t: Train) -> None:
    """The tall chimney: a saddle bolted on the smokebox, a pipe with two mouldings and a trumpet's mouth."""
    x, paint = 1.295, SOOTY.shaded(1.08)
    saddle = [
        (0.0, 0.272),
        (0.012, 0.27),
        (0.016, 0.262),
        (0.022, 0.212),
        (0.04, 0.198),
        (0.085, 0.182),
    ]
    t.seated(x, DRUM, [*saddle, (0.13, 0.177), (0.14, 0.177)], paint, 0.13, 48, caps=False)
    z = DRUM[0] + DRUM[1]
    pipe = 0.155

    def ring(at: float, tall: float, proud: float) -> Outline:
        turns = [math.pi * i / 5 for i in range(6)]
        return [
            (at + tall * (1 - math.cos(a)) / 2, pipe + proud * math.sin(a) ** 0.7) for a in turns
        ]

    shape = [(z + 0.14, 0.177), *((h, max(r, 0.172)) for h, r in ring(z + 0.142, 0.026, 0.027))]
    shape += [(z + 0.172, pipe), *ring(3.0, 0.046, 0.02), *ring(3.93, 0.046, 0.02)]
    shape += [
        (3.99, pipe),
        (4.03, 0.158),
        (4.075, 0.168),
        (4.12, 0.186),
        (4.16, 0.208),
        (4.2, 0.238),
    ]
    shape += [(4.222, 0.264), (4.23, 0.274), (4.24, 0.274), (4.246, 0.266)]
    t.turned((x, 0, 0), (x, 0, 1), shape, paint, 44, caps=False)
    mouth = [
        (4.246, 0.266),
        (4.236, 0.25),
        (4.2, 0.216),
        (4.14, 0.176),
        (4.06, 0.148),
        (3.7, 0.142),
        (3.7, 0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), mouth, SOOT, 44, caps=False)
    seam = 188.0
    with t.fine():
        a = math.radians(seam)
        way = (math.cos(a), math.sin(a), 0.0)
        for low, high in ((2.27, 2.99), (3.06, 3.92)):
            t.turned(
                (x, 0, 0),
                (x, 0, 1),
                [(low, pipe + 0.004), (high, pipe + 0.004)],
                paint,
                2,
                caps=False,
                start=seam - 6,
                sweep=12,
            )
            points = [
                (x + (pipe + 0.004) * way[0], (pipe + 0.004) * way[1], p.z)
                for p in spaced((0, 0, low + 0.05), (0, 0, high - 0.05), 0.155)
            ]
            t.rivets(points, way, paint, 0.013)
        for turn in range(30, 360, 60):
            a = math.radians(turn)
            px, py = 0.242 * math.cos(a), 0.242 * math.sin(a)
            drop = DRUM[1] - math.sqrt(DRUM[1] ** 2 - py**2)
            t.bolts([(x + px, py, z + 0.014 - drop)], (0, py, DRUM[1]), FORGED, 0.015)


def mountings(t: Train) -> None:
    """Along the top: the brass column over the safety valve that no one can tie down, the manhole's bolted lid, the
    other valve with its long lever and spring balance, the brass dome and the whistle."""
    crest = BARREL[0] + BARREL[1]
    x = 0.582
    t.sheet(
        "top",
        rect(x - 0.11, x + 0.11, -0.11, 0.11, 0.03, 3),
        (crest - 0.014, crest + 0.026),
        SOOTY,
        bevel=0.003,
    )
    t.bolts(
        [(x + a, b, crest + 0.026) for a in (-0.085, 0.085) for b in (-0.085, 0.085)],
        (0, 0, 1),
        FORGED,
        0.015,
    )
    column = [
        (2.046, 0.078),
        (2.054, 0.078),
        (2.058, 0.069),
        (2.255, 0.067),
        (2.258, 0.076),
        (2.264, 0.079),
    ]
    column += [
        (2.274, 0.079),
        (2.28, 0.075),
        (2.328, 0.053),
        (2.33, 0.057),
        (2.342, 0.057),
        (2.345, 0.046),
    ]
    column += [
        (3.08, 0.0405),
        (3.082, 0.046),
        (3.094, 0.046),
        (3.097, 0.041),
        (3.14, 0.0435),
        (3.175, 0.05),
    ]
    column += [(3.2, 0.06), (3.216, 0.071), (3.224, 0.074), (3.23, 0.073), (3.232, 0.068)]
    t.turned((x, 0, 0), (x, 0, 1), column, BRASS, 28, caps=False)
    inside = [(3.232, 0.068), (3.2, 0.05), (3.12, 0.034), (3.12, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), inside, BRASS.shaded(0.4), 28, caps=False)

    x = -0.025
    with t.tinted(patches(0.05, 0.35, 2.0)):
        neck = [(0.0, 0.18), (0.01, 0.178), (0.02, 0.166), (0.052, 0.164)]
        t.seated(x, BARREL, neck, Paint((84, 58, 46), "matte"), 0.05, 36, caps=False)
    lid = [
        (2.07, 0.16),
        (2.07, 0.232),
        (2.092, 0.234),
        (2.093, 0.228),
        (2.097, 0.228),
        (2.098, 0.234),
    ]
    lid += [
        (2.118, 0.232),
        (2.12, 0.165),
        (2.128, 0.155),
        (2.143, 0.12),
        (2.156, 0.07),
        (2.162, 0.0),
    ]
    t.turned((x, 0, 0), (x, 0, 1), lid, SOOTY, 40, caps=False)
    ring = around((x, 0, 2.119), (0, 0, 1), 0.203, 16, 11.0)
    t.bolts(ring, (0, 0, 1), FORGED, 0.017)
    t.bolts([(p.x, p.y, 2.07) for p in ring], (0, 0, -1), FORGED, 0.017)

    x = -0.775
    valve = [
        (crest - 0.02, 0.082),
        (crest + 0.016, 0.082),
        (crest + 0.02, 0.05),
        (crest + 0.05, 0.043),
    ]
    valve += [
        (crest + 0.09, 0.045),
        (crest + 0.1, 0.06),
        (crest + 0.128, 0.062),
        (crest + 0.136, 0.045),
    ]
    valve += [(crest + 0.165, 0.04), (crest + 0.168, 0.0)]
    t.turned((x, 0, 0), (x, 0, 1), valve, SOOTY.shaded(1.2), 20, caps=False)
    corners = [(x + a, b, crest + 0.016) for a in (-0.066, 0.066) for b in (-0.03, 0.03)]
    t.bolts(corners, (0, 0, 1), FORGED, 0.013)
    pivot, end = (x + 0.1, 0.055, crest + 0.215), (-1.44, -0.505, crest + 0.215)
    with t.fine():
        t.bar([pivot, end], 0.013, 0.036, FORGED)
    with t.fine():
        for s in (-1, 1):
            t.box(
                (x + 0.082, x + 0.106),
                (0.045 + 0.018 * s, 0.053 + 0.018 * s),
                (crest + 0.12, crest + 0.25),
                FORGED,
            )
        t.tube((x + 0.094, 0.02, crest + 0.215), (x + 0.094, 0.085, crest + 0.215), 0.009, STEEL, 8)
        t.tube((x, 0, crest + 0.16), (x, 0, crest + 0.2), 0.01, STEEL, 8)
        ex, ey, ez = end
        t.tube((ex, ey, 1.73), (ex, ey, ez + 0.05), 0.0075, STEEL, 8)
        knob = [(0.0, 0.012), (0.004, 0.027), (0.018, 0.027), (0.022, 0.012)]
        t.turned((ex, ey, ez + 0.02), (ex, ey, 9), knob, STEEL, 12)
        t.box((ex - 0.031, ex + 0.031), (ey - 0.017, ey + 0.017), (1.76, 2.085), BRASS, 0.004)
        t.box((ex - 0.005, ex + 0.005), (ey - 0.019, ey - 0.016), (1.82, 2.05), INK)
        for k in range(9):
            t.box(
                (ex + 0.008, ex + 0.022),
                (ey - 0.0185, ey - 0.016),
                (1.84 + 0.024 * k, 1.843 + 0.024 * k),
                INK,
            )
        t.box((ex - 0.014, ex + 0.014), (ey - 0.012, ey + 0.05), (1.7, 1.735), FORGED, 0.003)

    x, (z, r) = -1.398, SHELL
    foot = [
        (0.0, 0.262),
        (0.014, 0.262),
        (0.022, 0.254),
        (0.026, 0.24),
        (0.034, 0.238),
        (0.042, 0.228),
    ]
    dome = BRASS.as_("polish")
    t.seated(
        x, SHELL, [*foot, (0.052, 0.212), (0.08, 0.203), (0.12, 0.2)], dome, 0.1, 48, caps=False
    )
    body = [
        (z + r + 0.12, 0.2),
        (2.352, 0.197),
        (2.356, 0.206),
        (2.366, 0.21),
        (2.378, 0.21),
        (2.388, 0.205),
    ]
    turns = [math.pi / 2 * i / 10 for i in range(11)]
    body += [(2.39 + 0.18 * math.sin(a), 0.196 * math.cos(a)) for a in turns]
    t.turned((x, 0, 0), (x, 0, 1), body, dome, 48, caps=False)

    x, z = -1.675, SHELL[0] + SHELL[1]
    whistle = [
        (z - 0.02, 0.032),
        (z + 0.012, 0.032),
        (z + 0.016, 0.018),
        (z + 0.075, 0.018),
        (z + 0.08, 0.026),
    ]
    whistle += [
        (z + 0.09, 0.026),
        (z + 0.096, 0.014),
        (z + 0.125, 0.014),
        (z + 0.15, 0.033),
        (z + 0.158, 0.034),
    ]
    whistle += [
        (z + 0.162, 0.03),
        (z + 0.164, 0.01),
        (z + 0.176, 0.01),
        (z + 0.177, 0.034),
        (z + 0.262, 0.034),
    ]
    whistle += [(z + 0.266, 0.03), (z + 0.272, 0.012), (z + 0.285, 0.012), (z + 0.3, 0.0)]
    t.turned((x, 0.0, 0), (x, 0.0, 1), whistle, BRASS, 18, caps=False)
    with t.fine():
        t.pipe(
            [(x, 0.0, z + 0.05), (x - 0.07, 0.0, z + 0.05), (x - 0.09, 0.0, z + 0.12)],
            0.007,
            BRASS,
            8,
        )
        t.ball((x - 0.09, 0, z + 0.13), 0.013, MAHOGANY, 10)


def names(t: Train) -> None:
    """Her name on both sides, black on ivory in a brass frame, on a block of mahogany leaning on the boiler's shoulder;
    and the makers' brass plates on the frames."""
    middle, half, tall = -0.04, 0.365, 0.1
    for side, s in (("right", -1), ("left", 1)):
        with t.moved(middle, 0.0, BARREL[0], 37.0 * s, "X"):
            block = (s * 0.485, s * 0.53)
            t.box(
                (-half - 0.012, half + 0.012),
                tuple(sorted(block)),
                (-tall - 0.012, tall + 0.012),
                MAHOGANY,
                0.006,
            )
            face = s * 0.536
            t.box((-half, half), tuple(sorted((s * 0.53, face))), (-tall, tall), HOOP, 0.002)
            t.lining(
                side,
                face - s * 0.0012,
                [(-half + 0.007, 0), (half - 0.007, 0)],
                2 * tall - 0.014,
                IVORY,
                closed=False,
            )
            with t.fine():
                t.lining(
                    side,
                    face,
                    rect(-half + 0.026, half - 0.026, -tall + 0.026, tall - 0.026, -0.024, 4),
                    0.006,
                    INK,
                )
                t.lettering(
                    "PLANET", side, face, (0, 0), 0.112, INK, "flared", 0.6, depth=0.003, bold=0.016
                )
            corners = [
                (a * (half - 0.018), face, b * (tall - 0.018)) for a in (-1, 1) for b in (-1, 1)
            ]
            t.rivets(corners, (0, s, 0), HOOP, 0.007)

        outer = FRAME[1]
        for x, long, high, lines in (
            (
                0.09,
                0.295,
                0.0625,
                (
                    ("ROBERT STEPHENSON AND COMPY", 0.03, 0.0175, 0.4),
                    ("ENGINEERS", 0.0, 0.0145, 0.15),
                    ("NEWCASTLE UPON TYNE", -0.031, 0.0165, 0.34),
                ),
            ),
            (
                -1.563,
                0.15,
                0.037,
                (
                    ("LIVERPOOL AND MANCHESTER", 0.012, 0.011, 0.2),
                    ("RAILWAY", -0.013, 0.011, 0.075),
                ),
            ),
        ):
            tip, slope = 0.3 * high, 0.24 * long
            shape = [(long, -tip), (long, tip), (long - slope, high), (slope - long, high)]
            shape += [(-long, tip), (-long, -tip), (slope - long, -high), (long - slope, -high)]
            at = s * (outer + 0.007)
            t.sheet(
                "side", [(x + a, 1.0 + b) for a, b in shape], (s * outer, at), BRASS, bevel=0.002
            )
            with t.fine():
                for a in (-0.34 * long, 0.34 * long):
                    for b in (-1, 1):
                        ear = circle(x + a, 1.0 + b * (high + 0.004), 0.018, 12)
                        t.sheet("side", ear, (s * outer, at - s * 0.001), BRASS)
                        _studs(t, [(x + a, at, 1.0 + b * (high + 0.006))], (0, s, 0), BRASS, 0.011)
            with t.fine():
                for words, z, size, wide in lines:
                    t.lettering(
                        words,
                        side,
                        at,
                        (x, 1.0 + z),
                        size,
                        INK,
                        "roman",
                        wide,
                        depth=0.0008,
                        curves=1,
                    )


def footplate(t: Train) -> None:
    """The driver's platform: a floor of boards between two black railings, and over them the levers whose long green
    rods work the valves under the smokebox."""
    top, half = 1.111, FRAME[1]
    with t.tinted(grain((0, 1, 0), 0.3)):
        t.boards(
            "top",
            (REAR, BACK),
            (-half, half),
            (1.088, top),
            6,
            DECK,
            upright=True,
            seed=4,
            spread=0.12,
            groove=0.0,
        )
    t.box((REAR - 0.012, REAR), (-half, half), (1.05, top + 0.004), BLACKED, 0.002)
    with t.fine():
        for x in _steps(REAR, BACK, 7)[1:-1]:
            joint = [(x + a, b, top + 0.0009) for a, b in rect(-0.006, 0.006, -half, half)]
            t.face(joint, DECK.shaded(0.4), (0, 0, 1))
        nails = [(x, y, top) for x in _steps(-2.58, -1.84, 6) for y in (-0.93, -0.35, 0.35, 0.93)]
        t.rivets(nails, (0, 0, 1), FORGED, 0.007)
    with t.both_sides():
        t.box((REAR, BACK - 0.1), (half - 0.012, half + 0.012), (1.06, top + 0.004), BLACKED, 0.002)
        first, last, high, y = -2.442, -1.715, 2.0, 0.9
        for k, x in enumerate(_steps(first, last, 7)):
            post = 0.017 if k in (0, 6) else 0.0135
            with t.fine():
                t.tube((x, y, top), (x, y, high), post, BLACKED, 10)
                shoe = [(0.0, 0.03), (0.01, 0.03), (0.014, 0.021), (0.03, 0.021)]
                t.turned((x, y, top), (x, y, 9), shoe, BLACKED, 10)
                t.turned(
                    (x, y, high - 0.03),
                    (x, y, 9),
                    [(0, post), (0.01, 0.022), (0.03, 0.022)],
                    BLACKED,
                    10,
                )
        with t.fine():
            t.box(
                (first - 0.03, last + 0.03),
                (y - 0.023, y + 0.023),
                (high, high + 0.013),
                BLACKED,
                0.003,
            )
            for x, paint in ((first, STEEL), (last, BLACKED)):
                t.turned(
                    (x, y, high + 0.01),
                    (x, y, 9),
                    [(0, 0.026), (0.012, 0.024), (0.016, 0.015), (0.03, 0.015)],
                    paint,
                    14,
                )
                t.ball((x, y, high + 0.066), 0.042, paint, 18)

            hinge = (-1.66, 0.83, 2.075)
            t.box((-1.72, -1.6), (0.8, 0.9), (high + 0.012, high + 0.022), BLACKED, 0.002)
            t.turned(
                (hinge[0], 0.8, 2.055),
                (hinge[0], 0.9, 2.055),
                [(0.0, 0.036), (0.06, 0.036)],
                BLACKED,
                16,
            )
            t.box((-1.685, -1.635), (0.82, 0.84), (high + 0.02, 2.06), BLACKED, 0.002)
            arm = curved(
                [
                    (-1.66, 0.8, 2.055),
                    (-1.72, 0.79, 2.09),
                    (-1.81, 0.79, 2.12),
                    (-1.93, 0.8, 2.125),
                ],
                4,
            )
            t.pipe(arm, 0.013, GREEN, 8, 0.0)
            t.pipe([(-1.8, 0.79, 2.118), (-1.95, 0.8, 2.126)], 0.018, STEEL, 10)
            long = [
                (-1.66, 0.8, 2.085),
                (-1.52, 0.74, 2.095),
                (-1.4, 0.715, 2.03),
                (-1.02, 0.7, 1.835),
            ]
            long += [(-0.45, 0.7, 1.572), (0.23, 0.7, 1.24), (0.6, 0.7, 1.06)]
            t.pipe(curved(long, 4), 0.0125, GREEN, 8, 0.0)
            t.pipe(
                [(-1.7, 0.7, 1.72), (-0.9, 0.61, 1.548), (0.8, 0.61, 1.222), (1.8, 0.61, 1.05)],
                0.0115,
                GREEN,
                8,
                0.1,
            )
            t.pipe(
                [(-1.78, 0.7, 1.415), (-1.3, 0.61, 1.315), (0.19, 0.61, 1.03)],
                0.0115,
                GREEN,
                8,
                0.1,
            )
            for x, z in ((0.6, 1.06), (0.19, 1.03), (1.8, 1.05)):
                t.box((x - 0.012, x + 0.012), (0.6, 0.72), (z - 0.1, z + 0.02), FORGED, 0.003)
                t.tube((x, 0.55, z - 0.09), (x, 0.87, z - 0.09), 0.016, FORGED, 8)
            rocker = ribbon(
                [(-1.71, 1.75), (-1.77, 1.6), (-1.8, 1.41), (-1.88, 1.27)],
                (0.03, 0.055, 0.045, 0.026),
            )
            t.sheet("side", rocker, (0.695, 0.715), BLACKED, bevel=0.004)
            t.tube((-1.77, 0.5, 1.6), (-1.77, 0.735, 1.6), 0.019, FORGED, 10)
            t.pipe([(-1.88, 0.7, 1.27), (-1.96, 0.7, 1.24)], 0.014, STEEL, 8)


def backhead(t: Train) -> None:
    """What faces the driver: the fire door on its straps, the steam pipe's brass arch and handle, two water gauges, the
    shaft with its levers, the chain and the taps."""
    z, r = SHELL
    at = BACK
    t.sheet("front", _arched(r - 0.006, z, 1.1), (at - 0.006, at), SOOTY)
    ring = strung([(at - 0.006, y, h) for y, h in _arched(r - 0.036, z, 1.17)], 0.082)
    t.rivets(ring, (-1, 0, 0), SOOTY.shaded(1.25), 0.019)

    half, low, spring = 0.215, 1.155, 1.345
    frame = [
        (half + 0.03, low - 0.02),
        *arc(0, spring, half + 0.03, 0, 180, 18),
        (-half - 0.03, low - 0.02),
    ]
    t.sheet("front", frame, (at - 0.024, at - 0.006), SOOTY, bevel=0.003)
    door = [(half, low), *arc(0, spring, half, 0, 180, 18), (-half, low)]
    with t.tinted(patches(0.12, 0.3, 6.0)):
        t.sheet("front", door, (at - 0.046, at - 0.024), Paint((66, 52, 46), "matte"), bevel=0.004)
    glow = Paint((214, 108, 40), "matte")
    with t.fine():
        t.box(
            (at - 0.03, at - 0.025), (-half + 0.03, half - 0.03), (low - 0.012, low + 0.003), glow
        )
        for h in (1.25, 1.41):
            t.box(
                (at - 0.058, at - 0.046),
                (-half - 0.05, half - 0.01),
                (h - 0.022, h + 0.022),
                FORGED,
                0.003,
            )
            t.bolts([(at - 0.058, y, h) for y in _steps(-0.15, 0.13, 4)], (-1, 0, 0), FORGED, 0.013)
            t.tube(
                (at - 0.04, -half - 0.035, h - 0.035),
                (at - 0.04, -half - 0.035, h + 0.035),
                0.016,
                FORGED,
                10,
            )
        ring = around((at - 0.066, 0.17, 1.285), (1, 0, 0), 0.029, 10)
        t.pipe(ring, 0.006, STEEL, 6, 0.0, closed=True)

        middle, big = 1.87, 0.14
        arch = [
            (at - 0.045, big * math.cos(a), middle + big * math.sin(a))
            for a in _steps(0.0, math.pi, 13)
        ]
        t.bar(arch, 0.018, 0.034, BRASS, (0, 0, 1))
        for y in (-big, big):
            t.tube((at, y, middle), (at - 0.055, y, middle), 0.017, BRASS, 10)
        t.turned(
            (at, 0, 1.8),
            (at - 1, 0, 1.8),
            [(0, 0.055), (0.012, 0.055), (0.018, 0.03), (0.07, 0.026)],
            SOOTY,
            20,
        )
        handle = ribbon(
            [(-0.09, 1.79), (0.0, 1.8), (0.09, 1.95), (0.15, 2.07)], (0.026, 0.05, 0.034, 0.024)
        )
        t.sheet("front", handle, (at - 0.084, at - 0.07), FORGED, bevel=0.003)
        t.pipe([(at - 0.078, 0.15, 2.07), (at - 0.2, 0.17, 2.1)], 0.014, STEEL, 10)

        for y in (-0.27, 0.27):
            for h, way in ((1.905, 1), (1.645, -1)):
                boss = [
                    (0.0, 0.042),
                    (0.008, 0.042),
                    (0.012, 0.027),
                    (0.05, 0.024),
                    (0.055, 0.03),
                    (0.075, 0.03),
                ]
                t.turned((at, y, h), (at - 1, y, h), [*boss, (0.08, 0.0)], BRASS, 14)
                t.tube((at - 0.065, y, h), (at - 0.065, y, h - way * 0.04), 0.017, BRASS, 10)
                t.pipe(
                    [
                        (at - 0.075, y, h),
                        (at - 0.1, y - 0.025, h - 0.012),
                        (at - 0.105, y - 0.03, h - 0.07),
                    ],
                    0.006,
                    BRASS,
                    6,
                )
            t.box((at - 0.09, at - 0.04), (y - 0.026, y + 0.026), (1.68, 1.87), GLASS)
            t.tube((at - 0.065, y, 1.68), (at - 0.065, y, 1.87), 0.0085, WHITE.as_("glass"), 8)
            for a, b in ((-0.091, -0.026), (-0.091, 0.026), (-0.039, -0.026), (-0.039, 0.026)):
                t.box(
                    (at + a - 0.004, at + a + 0.004),
                    (y + b - 0.004, y + b + 0.004),
                    (1.675, 1.875),
                    BRASS,
                )
            for h in (1.672, 1.872):
                t.box(
                    (at - 0.1, at - 0.032),
                    (y - 0.034, y + 0.034),
                    (h - 0.006, h + 0.006),
                    BRASS,
                    0.002,
                )
        t.pipe(
            curved(
                [
                    (at - 0.065, 0.27, 1.6),
                    (at - 0.06, 0.27, 1.5),
                    (at - 0.05, 0.38, 1.36),
                    (at - 0.05, 0.43, 1.12),
                ],
                5,
            ),
            0.0065,
            COPPER,
            6,
            0.0,
        )

        shaft = at - 0.12
        t.tube((shaft, -0.5, 1.6), (shaft, 0.66, 1.6), 0.0165, FORGED, 12)
        for y in (-0.44, 0.6):
            t.box((shaft - 0.02, at), (y - 0.012, y + 0.012), (1.57, 1.63), FORGED, 0.003)
        for y in (0.24, 0.32, 0.4, 0.48):
            t.tube((shaft, y - 0.024, 1.6), (shaft, y + 0.024, 1.6), 0.025, STEEL, 12)
            t.pipe([(shaft - 0.01, y, 1.59), (shaft - 0.065, y - 0.01, 1.5)], 0.0065, STEEL, 6)
            t.tube(
                (shaft - 0.065, y - 0.026, 1.5), (shaft - 0.065, y + 0.006, 1.5), 0.0085, STEEL, 6
            )
        for y, tip in ((0.36, 2.3), (0.46, 2.34)):
            lever = curved(
                [
                    (shaft, y, 1.6),
                    (shaft - 0.025, y + 0.004, 1.8),
                    (shaft - 0.012, y + 0.02, 2.02),
                    (shaft + 0.02, y + 0.045, 2.16),
                ],
                4,
            )
            t.bar(lever, 0.012, 0.034, FORGED, (1, 0, 0))
            grip = [(shaft + 0.018, y + 0.044, 2.15), (shaft + 0.062, y + 0.075, tip)]
            t.turned(
                *grip,
                [
                    (0, 0.012),
                    (0.006, 0.02),
                    (0.014, 0.0165),
                    (0.1, 0.018),
                    (0.15, 0.019),
                    (0.162, 0.012),
                ],
                STEEL,
                12,
            )

    hang = [
        (at - 0.07, -0.09, 1.79),
        (at - 0.09, -0.07, 1.55),
        (at - 0.095, 0.0, 1.27),
        (at - 0.09, 0.07, 1.185),
        (at - 0.08, 0.15, 1.26),
    ]
    t.links(curved(hang, 4), STEEL.shaded(0.7), 0.042, 0.0038)
    with t.fine():
        for y, h in ((-0.4, 1.5), (-0.4, 1.36)):
            t.tube((at, y, h), (at - 0.05, y, h), 0.016, BRASS, 10)
        t.pipe(
            [(at - 0.045, -0.4, 1.5), (at - 0.045, -0.4, 1.3), (at - 0.1, -0.4, 1.25)],
            0.011,
            COPPER,
            8,
        )
        t.pipe(
            [(at - 0.05, -0.4, 1.5), (at - 0.11, -0.42, 1.5), (at - 0.115, -0.42, 1.43)],
            0.007,
            BRASS,
            6,
        )

        t.gauge((-1.735, 0.79, 1.86), (-1, 0, 0), 0.066)
        loop = [
            (-1.72, 0.79, 1.79),
            (-1.7, 0.72, 1.62),
            (-1.69, 0.6, 1.66),
            (-1.68, 0.56, 1.74),
            (-1.66, 0.6, 1.79),
        ]
        t.pipe(curved([*loop, (-1.65, 0.6, 1.7), (-1.66, 0.5, 1.69)], 5), 0.0065, COPPER, 6, 0.0)
        coil = [
            (-1.68, -0.49, 1.76),
            (-1.68, -0.56, 1.78),
            (-1.69, -0.6, 1.72),
            (-1.68, -0.56, 1.67),
        ]
        coil += [
            (-1.67, -0.53, 1.72),
            (-1.68, -0.57, 1.76),
            (-1.71, -0.63, 1.68),
            (-1.76, -0.75, 1.6),
        ]
        coil += [(-1.79, -0.84, 1.45), (-1.79, -0.85, 1.12)]
        t.pipe(curved(coil, 5), 0.0065, COPPER, 6, 0.0)


# The tender

FRONT, END = 1.74, -1.16
DECK_TOP, TANK_TOP = 1.142, 1.87
SIDE, BAY = 0.93, 0.4
SEAMS = (0.96, -0.39)
AXLES = (0.95, -0.42)
COKE = Paint((66, 65, 67), "matte")
INNER = Paint((42, 41, 43))
TOP = Paint((60, 58, 58), "matte")


def _around(half: float, front: float) -> Outline:
    """The tank's outside seen from above, from the front of its left arm back round the rear to the right one's: its
    corners rounded."""
    nose = arc(front - 0.265, half - 0.265, 0.265, 0.0, 90.0, 12)
    corner = arc(END + 0.17, half - 0.17, 0.17, 90.0, 180.0, 8)
    left = [*nose, *corner]
    return left + [(x, -y) for x, y in reversed(left)]


def _within(front: float) -> Outline:
    """The bay between the arms, from the front of the right one round its inner end to the left one's."""
    right = [(front - 0.265, 0.0)]
    nose = arc(front - 0.265, -(SIDE - 0.265), 0.265, 0.0, 90.0, 12)
    end = arc(0.4 + 0.3, -(BAY - 0.3) - 0.0, 0.3, 270.0, 180.0, 8)
    right = [*nose, *end]
    return right + [(x, -y) for x, y in reversed(right)]


def _strip(
    t: Train,
    plan: Sequence[Point],
    low: float,
    high: float,
    paint: Paint,
    lift: float,
    way: int = 1,
) -> None:
    """An upright band along a line seen from above, a little in front of what it lies on: a plate or a painted line.
    Its face is on the line's right, or its left (way -1)."""
    spots = [Vector(p) for p in plan]
    outs = []
    for i, p in enumerate(spots):
        before = p - spots[i - 1] if i else spots[1] - p
        after = spots[i + 1] - p if i < len(spots) - 1 else before
        one, two = (Vector((d.y, -d.x)).normalized() for d in (before, after))
        outs.append((one + two).normalized() * way)
    for (a, out), (b, on) in pairwise(zip(spots, outs, strict=True)):
        p, q = a + out * lift, b + on * lift
        corners = [(p.x, p.y, low), (q.x, q.y, low), (q.x, q.y, high), (p.x, p.y, high)]
        t.face(corners, paint, (*(out + on), 0.0))


def _cut(plan: Sequence[Point], starts: float, ends: float) -> Outline:
    """The part of a line between two of its own lengths."""
    out: Outline = []
    passed = 0.0
    for a, b in pairwise([Vector(p) for p in plan]):
        run = (b - a).length
        for here in (starts, ends):
            if passed < here <= passed + run or (here == starts == passed == 0.0):
                out.append(tuple(a.lerp(b, (here - passed) / run)))
        passed += run
        if starts < passed < ends:
            out.append(tuple(b))
    return out


def tender_frame(t: Train) -> None:
    """The deep cast frame: flanges along its edges and between them a double lattice of low ribs."""
    low, high, half = 0.58, 1.14, 0.96
    rib, field = GREEN.shaded(1.28), GREEN.shaded(0.8)
    with t.both_sides():
        face = half - 0.012
        inner = half - 0.05
        with t.fine():
            t.box((END, FRONT), (inner, face), (low, high), field)
        t.box(
            (END + 0.002, FRONT - 0.002),
            (inner, face - 0.002),
            (low + 0.002, high - 0.002),
            GREEN.shaded(0.92),
        )
        with t.fine():
            for z0, z1 in (
                (low, low + 0.017),
                (low + 0.076, low + 0.094),
                (high - 0.094, high - 0.076),
                (high - 0.017, high),
            ):
                t.box((END, FRONT), (face - 0.004, half + 0.002), (z0, z1), rib, 0.003)
            for x0, x1 in (
                (END, END + 0.014),
                (END + 0.07, END + 0.084),
                (FRONT - 0.084, FRONT - 0.07),
                (FRONT - 0.014, FRONT),
            ):
                t.box((x0, x1), (face - 0.004, half + 0.001), (low, high), rib, 0.003)

        foot, top = low + 0.094, high - 0.094
        tall, columns = top - foot, (END + 0.08, -0.41, 0.3, 1.01, FRONT - 0.08)
        level = [foot + tall * i / 6 for i in range(7)]
        with t.fine():
            for odd, even in ((6, 4), (3, 4), (3, 2), (0, 2)):
                path = [(x, level[even if k % 2 else odd]) for k, x in enumerate(columns)]
                t.sheet(
                    "side",
                    ribbon(path, [0.03] * 5),
                    (face - 0.004, half - 0.0015),
                    rib,
                    bevel=0.003,
                )
        with t.fine():
            for k, x in enumerate(columns):
                for z in (level[3],) if k % 2 else (foot + tall / 4, foot + 3 * tall / 4):
                    long = 0.075
                    boss = [(x - long, z), (x, z - 0.0085), (x + long, z), (x, z + 0.0085)]
                    if k in (0, 4):
                        inward = 1 if k == 0 else -1
                        boss = [(x, z - 0.0085), (x + inward * long, z), (x, z + 0.0085)]
                    t.sheet("side", boss, (face - 0.002, face + 0.007), rib, bevel=0.002)
        out = (0.0, 1.0, 0.0)
        heads = [(x, face, high - 0.047) for x in (1.606, 0.967, -0.43, -1.005)]
        heads += [
            (x, face, low + 0.047)
            for x in (0.703, 0.862, 1.031, 1.191, -0.718, -0.543, -0.38, -0.21)
        ]
        heads += [
            (x, face, z) for x in (END + 0.042, FRONT - 0.042) for z in (low + 0.13, high - 0.13)
        ]
        _studs(t, heads, out, BLACKED, 0.0135)
    t.box((END, FRONT - 0.002), (-half + 0.05, half - 0.05), (0.8, high - 0.002), GEAR)
    with t.tinted(patches(0.3, 0.2, 1.0)), t.faint(BLACKED, 0.4, 0.001):
        for x0, x1 in pairwise(_steps(END, FRONT, 9)):
            t.box(
                (x0, x1), (-half + 0.002, half - 0.002), (high - 0.012, DECK_TOP), GREEN.shaded(0.8)
            )
    t.box((FRONT - 0.03, FRONT - 0.004), (-half + 0.05, half - 0.05), (0.62, high - 0.012), BLACKED)
    t.bolts(
        [(FRONT - 0.004, y, z) for y in (-0.8, -0.5, 0.5, 0.8) for z in (0.7, 0.86, 1.02)],
        (1, 0, 0),
        FORGED,
    )


def tender_wheels(t: Train) -> None:
    """The four wheels, and outside them the axleboxes under their springs; wooden brake blocks and the steps."""
    for x, turn in zip(AXLES, (12.0, 31.0), strict=True):
        t.wheels(
            *(x, 0.381, GREEN, 8, TYRE, GREEN, (0.046, 0.038), 0.1),
            angle=turn,
            left=17.0,
            ferrule=0.029,
            sides=44,
        )
    with t.both_sides():
        for x in AXLES:
            t.spring(x, 0.93, 0.585, 0.86, FORGED, 5, 0.035, 0.08, 0.011)
            for way in (-1, 1):
                guard = [
                    (x + way * 0.085, 0.6),
                    (x + way * 0.085, 0.26),
                    (x + way * 0.125, 0.26),
                    (x + way * 0.2, 0.6),
                ]
                t.sheet("side", guard, (0.905, 0.93), BLACKED, bevel=0.003)
            t.box((x - 0.12, x + 0.12), (0.905, 0.935), (0.24, 0.272), BLACKED, 0.004)
            t.sheet(
                "side",
                rect(x - 0.082, x + 0.082, 0.295, 0.475, 0.02, 3),
                (0.86, 1.012),
                BLACKED,
                bevel=0.01,
            )
            t.box(
                (x - 0.09, x + 0.09),
                (0.875, 1.018),
                (0.475, 0.492),
                Paint((96, 96, 98), "iron"),
                0.004,
            )
            t.tube((x, 0.8, 0.381), (x, 0.87, 0.381), 0.05, FORGED)
            with t.fine():
                cup = [
                    (0.0, 0.016),
                    (0.006, 0.016),
                    (0.01, 0.011),
                    (0.05, 0.011),
                    (0.054, 0.016),
                    (0.075, 0.016),
                    (0.08, 0.0),
                ]
                t.turned((x - 0.004, 0.99, 0.492), (x - 0.004, 0.99, 9), cup, BRASS, 12)
                t.bolts(
                    [(x + a, 1.012, z) for a in (-0.055, 0.055) for z in (0.325, 0.44)],
                    (0, 1, 0),
                    FORGED,
                    0.011,
                )
                t.turned(
                    (x, 1.012, 0.381),
                    (x, 9, 0.381),
                    [(0, 0.03), (0.008, 0.028), (0.012, 0.0)],
                    BLACKED,
                    14,
                )
        for wheel, way in ((AXLES[1], 1), (AXLES[0], -1)):
            near = wheel + way * (0.381 + 0.03)
            shape = [
                (wheel + way * 0.411 * math.cos(a), 0.381 + 0.411 * math.sin(a))
                for a in _steps(-0.24, 0.36, 7)
            ]
            block = [*shape, (near + way * 0.095, shape[-1][1]), (near + way * 0.095, shape[0][1])]
            with t.tinted(grain((0, 0, 1), 0.3, 7.0 * way)):
                t.sheet("side", block, (0.69, 0.81), Paint((146, 88, 50), "matte"), bevel=0.004)
            hanger = near + way * 0.1
            t.box(
                tuple(sorted((hanger, hanger + way * 0.014))),
                (0.72, 0.78),
                (0.28, 0.82),
                BLACKED,
                0.002,
            )
            t.bolts(
                [(hanger + way * 0.014, 0.75, z) for z in (0.34, 0.46)], (way, 0, 0), FORGED, 0.014
            )
        t.tube((0.16, 0.75, 0.42), (0.37, 0.75, 0.4), 0.014, FORGED, 10)

        sides = [
            (1.52, 0.6),
            (1.5, 0.45),
            (1.515, 0.335),
            (1.66, 0.335),
            (1.68, 0.45),
            (1.655, 0.6),
        ]
        with t.fine():
            t.bar(
                [(p.x, 0.935, p.y) for p in curved([(*p, 0) for p in sides], 4)],
                0.045,
                0.01,
                BLACKED,
                (0, 1, 0),
            )
            t.box((1.498, 1.678), (0.9, 1.0), (0.322, 0.334), Paint((128, 126, 124), "iron"), 0.004)
    t.tube((0.265, -0.78, 0.6), (0.265, 0.78, 0.6), 0.024, FORGED, 12)
    t.box((0.24, 0.29), (-0.03, 0.03), (0.42, 0.62), FORGED, 0.006)


def _crest(x: float) -> float:
    """How high the lip round the tank stands at x: rising from the front to the back axle, then level."""
    return 2.02 + 0.18 * min(1.0, max(0.0, (1.38 - x) / 1.7))


def tank(t: Train) -> None:
    """The horseshoe of the tank: green riveted sheets lined in black outside, black iron inside the bay and on top,
    and a lip flaring out all round but in front."""
    front = FRONT - 0.03
    outside, bay = _around(SIDE, front), _within(front)
    dark = GREEN.shaded(0.28).as_("paint")
    low = DECK_TOP
    t.face([(x, y, TANK_TOP) for x, y in [*outside, *bay[1:-1]]], TOP, (0, 0, 1))
    fine = []
    for a, b in pairwise(outside):
        run = math.dist(a, b)
        n = max(1, round(run / 0.3))
        fine += [tuple(Vector(a).lerp(Vector(b), i / n)) for i in range(n)]
    fine.append(outside[-1])
    _strip(t, fine, low, TANK_TOP, GREEN, 0.0)
    _strip(t, bay, low, TANK_TOP, INNER, 0.0)

    whole = sum(math.dist(a, b) for a, b in pairwise(outside))

    def along(x: float) -> float:
        """How far along the outside the left side's x comes."""
        return 0.265 * math.pi / 2 + (front - 0.265 - x)

    head = GREEN.shaded(1.18)

    def out_at(p: Vector) -> Point:
        if p.x > front - 0.265:
            s = 1 if p.y > 0 else -1
            return (p.x - front + 0.265, p.y - s * (SIDE - 0.265), 0.0)
        if p.x < END + 0.17 and abs(p.y) > SIDE - 0.17:
            s = 1 if p.y > 0 else -1
            return (p.x - END - 0.17, p.y - s * (SIDE - 0.17), 0.0)
        return (-1.0, 0.0, 0.0) if p.x < END + 0.01 else (0.0, p.y, 0.0)

    for z in (low + 0.03, TANK_TOP - 0.022):
        t.rivets([(p.x, p.y, z) for p in strung(outside, 0.0505)], out_at, head, 0.0115)
    seams = [
        (x + a, s * SIDE, z)
        for x in SEAMS
        for a in (-0.0215, 0.0215)
        for s in (-1, 1)
        for z in _steps(low + 0.088, TANK_TOP - 0.08, 12)
    ]
    t.rivets(seams, lambda p: (0, p.y, 0), head, 0.0115)

    line, wide, notch = 0.024, 0.075, 0.09
    foot, head_line = low + 0.078, TANK_TOP - 0.066
    panels = [
        (0.0, along(SEAMS[0]) - wide, (False, True)),
        (along(SEAMS[0]) + wide, along(SEAMS[1]) - wide, (True, True)),
        (along(SEAMS[1]) + wide, whole - along(SEAMS[1]) - wide, (True, True)),
        (whole - along(SEAMS[1]) + wide, whole - along(SEAMS[0]) - wide, (True, True)),
        (whole - along(SEAMS[0]) + wide, whole, (True, False)),
    ]
    with t.fine():
        for a, b, (first, last) in panels:
            run = _cut(outside, a + notch * first, b - notch * last)
            for z in (foot, head_line):
                _strip(t, run, z - line / 2, z + line / 2, dark, 0.0018)
            for at, way, there in ((a, 1, first), (b, -1, last)):
                if not there:
                    continue
                (x, y) = _cut(outside, at, at + 1e-4)[0]
                s, ahead = (1, -way) if y > 0 else (-1, way)
                for z, up in ((foot, 1), (head_line, -1)):
                    turn = [
                        (x + ahead * notch * math.cos(q), z + up * notch * math.sin(q))
                        for q in _steps(0.0, math.pi / 2, 7)
                    ]
                    t.lining(
                        "left" if s > 0 else "right", s * SIDE, turn, line, dark, False, 0.0018
                    )
                post = [(x, foot + notch), (x, head_line - notch)]
                t.lining("left" if s > 0 else "right", s * SIDE, post, line, dark, False, 0.0018)

    black = INNER.shaded(1.35)
    arm = [
        (x, s * BAY, z)
        for x in _steps(1.0, front - 0.265, 9)
        for s in (-1, 1)
        for z in (low + 0.035, TANK_TOP - 0.03)
    ]
    t.rivets(arm, lambda p: (0, -p.y, 0), black, 0.0115)
    edge = arc(front - 0.265, SIDE - 0.265, 0.238, 90.0, -90.0, 14)
    for s in (-1, 1):
        t.rivets([(x, s * y, TANK_TOP) for x, y in edge], (0, 0, 1), black, 0.0115)
        inside = [(x, s * (BAY + 0.027), TANK_TOP) for x in _steps(1.1, front - 0.3, 7)]
        t.rivets(inside, (0, 0, 1), black, 0.0115)

    start = 1.54

    def shape(x: float, y: float) -> Outline:
        """How far out and how high the lip stands at a point of the tank's side."""
        crest = _crest(x)
        top = crest
        if x > start - 0.15:
            top += math.sqrt(max(0.0, 0.15**2 - (x - start + 0.15) ** 2)) - 0.15
        back = min(1.0, max(0.0, (END + 1.1 - x) / 1.1))
        flare = 0.1 + 0.075 * back * back * (3 - 2 * back)
        rows = [(0.003, TANK_TOP - 0.004), (0.003, min(top, 1.93)), (0.0085, min(top, 1.931))]
        for i in range(1, 8):
            z = 1.931 + max(0.0, top - 1.931) * i / 7
            rows.append((0.0085 + flare * ((z - 1.931) / (crest - 1.931)) ** 1.9, min(top, z)))
        return rows

    line_out = [p for p in outside if p[0] < start - 0.2]
    middle = len(line_out) // 2
    lead = [(start - 0.15 + 0.15 * math.sin(a), SIDE) for a in _steps(math.pi / 2, 0.0, 9)]
    run = [(x, SIDE) for x in _steps(start - 0.15, END + 0.17, 14)[1:-1]]
    across = [(END, y) for y in _steps(SIDE - 0.17, -(SIDE - 0.17), 8)[1:-1]]
    plan = [*lead, *run, *line_out[:middle], *across, *line_out[middle:]]
    plan += [(x, -y) for x, y in reversed([*lead, *run])]
    rim = t.coping(plan, shape, GREEN, GREEN.shaded(0.9))
    with t.fine():
        t.pipe([row[-1] for row in rim], 0.0095, GREEN.shaded(1.12), 8, 0.0)
    with t.fine():
        t.pipe([row[1] + Vector((0, 0, 0.0)) for row in rim], 0.005, GREEN.shaded(1.12), 6, 0.0)
    for row, size in ((0, 0.0085), (-2, 0.0075)):
        points = [p[row].lerp(p[row + 1], 0.55) for p in rim]
        places = strung(points, 0.155)
        t.rivets(places[1:-1], out_at, head, size)


def tender_top(t: Train) -> None:
    """What lies on the tank: the coke heaped in the bay and over its edges, the filler's lid, a hatch, two boxes for
    tools, the fire irons and the oil can."""
    ends = (0.0, 1.6)

    def height(x: float, y: float) -> float:
        share = min(1.0, max(0.0, (x - ends[0]) / (ends[1] - ends[0])))
        rise = math.sin(math.pi * min(1.0, 0.1 + share * 0.93)) ** 0.62
        side = max(0.0, 1.0 - (abs(y + 0.04) / 0.76) ** 2.2) ** 0.55
        bumps = 0.05 * math.sin(9.1 * x + 2.0) * math.sin(7.3 * y + 0.7)
        heap = TANK_TOP - 0.05 + (0.29 + bumps) * rise * side
        if x > 1.25 and abs(y) < BAY:
            heap -= 0.62 * ((x - 1.25) / 0.35) ** 1.5
        return heap

    t.coal(ends, (-0.76, 0.66), height, seed=11, lump=(0.06, 0.135), paint=COKE)
    rng = random.Random(8)
    for _ in range(26):
        x, y = rng.uniform(1.3, 1.68), rng.uniform(-0.34, 0.34)
        r = rng.uniform(0.022, 0.05)
        t.lump((x, y, DECK_TOP + 0.6 * r), r, COKE.varied(rng, 0.3), rng)

    x, top = -0.74, TANK_TOP
    lid = [
        (0.0, 0.222),
        (0.035, 0.22),
        (0.038, 0.236),
        (0.05, 0.24),
        (0.062, 0.236),
        (0.068, 0.2),
        (0.072, 0.0),
    ]
    t.turned((x, 0, top), (x, 0, 9), lid, GREEN.shaded(0.9), 40, caps=False)
    with t.fine():
        t.pipe(
            [
                (x, -0.07, top + 0.07),
                (x, -0.06, top + 0.12),
                (x, 0.06, top + 0.12),
                (x, 0.07, top + 0.07),
            ],
            0.011,
            BLACKED,
            8,
        )
        t.box((x - 0.275, x - 0.2), (-0.045, 0.045), (top + 0.045, top + 0.06), BLACKED, 0.004)
        t.tube((x - 0.262, -0.06, top + 0.05), (x - 0.262, 0.06, top + 0.05), 0.013, BLACKED, 10)
        t.bolts([(x - 0.225, y, top + 0.06) for y in (-0.025, 0.025)], (0, 0, 1), FORGED, 0.01)

    t.box((-0.42, -0.1), (-0.16, 0.3), (top, top + 0.014), TOP.shaded(1.1), 0.004)
    with t.fine():
        t.pipe(
            [
                (-0.36, 0.03, top + 0.01),
                (-0.36, 0.03, top + 0.06),
                (-0.36, 0.13, top + 0.06),
                (-0.36, 0.13, top + 0.01),
            ],
            0.009,
            BLACKED,
            8,
        )
        t.bolts(
            [(a, b, top + 0.014) for a in (-0.39, -0.13) for b in (-0.13, 0.27)],
            (0, 0, 1),
            FORGED,
            0.01,
        )

    for (x0, x1), (y0, y1), tall, lock in (
        ((-0.86, -0.22), (0.5, 0.81), 0.345, True),
        ((-1.02, -0.4), (-0.78, -0.42), 0.27, False),
    ):
        t.box((x0, x1), (y0, y1), (top, top + tall), GREEN.shaded(0.94), 0.004)
        t.box(
            (x0 - 0.012, x1 + 0.012),
            (y0 - 0.012, y1 + 0.012),
            (top + tall, top + tall + 0.05),
            GREEN,
            0.006,
        )
        with t.fine():
            middle = (x0 + x1) / 2
            for x in (x0 + 0.1, x1 - 0.1):
                t.box(
                    (x - 0.02, x + 0.02),
                    (y0 - 0.016, y0 - 0.01),
                    (top + tall - 0.09, top + tall + 0.035),
                    BLACKED,
                    0.002,
                )
            for x, s in ((x0, -1), (x1, 1)):
                z, y = top + 0.2, (y0 + y1) / 2
                t.pipe(
                    [
                        (x, y - 0.07, z),
                        (x + s * 0.035, y - 0.06, z - 0.035),
                        (x + s * 0.035, y + 0.06, z - 0.035),
                        (x, y + 0.07, z),
                    ],
                    0.008,
                    BLACKED,
                    8,
                )
            if lock:
                t.box(
                    (middle - 0.018, middle + 0.018),
                    (y0 - 0.02, y0 - 0.012),
                    (top + tall - 0.05, top + tall + 0.03),
                    STEEL.shaded(0.8),
                    0.002,
                )
                t.pipe(
                    [
                        (middle - 0.013, y0 - 0.02, top + tall - 0.07),
                        (middle - 0.013, y0 - 0.02, top + tall - 0.035),
                        (middle + 0.013, y0 - 0.02, top + tall - 0.035),
                        (middle + 0.013, y0 - 0.02, top + tall - 0.07),
                    ],
                    0.0045,
                    STEEL,
                    6,
                )
                t.box(
                    (middle - 0.022, middle + 0.022),
                    (y0 - 0.03, y0 - 0.012),
                    (top + tall - 0.115, top + tall - 0.07),
                    BRASS,
                    0.004,
                )

    with t.fine():
        worn = STEEL.shaded(0.62)
        for bow, y, ring in ((0.13, 0.80, 1.12), (0.1, 0.74, 1.07)):
            rod = curved(
                [
                    (-0.12, y, top + 0.02),
                    (0.25, y - 0.01, top + 0.7 * bow),
                    (0.6, y, top + bow),
                    (ring - 0.06, y + 0.03, top + 0.02),
                ],
                5,
            )
            t.pipe(rod, 0.0085, worn, 8, 0.0)
            t.pipe(
                around((ring, y + 0.035, top + 0.018), (0, 0.3, 1), 0.042, 12),
                0.0075,
                worn,
                6,
                0.0,
                closed=True,
            )
        t.box((-0.2, -0.12), (0.72, 0.86), (top + 0.004, top + 0.018), worn, 0.003)

        ash = Paint((172, 134, 88), "matte")
        a, b = Vector((1.02, -0.12, 2.09)), Vector((1.86, -0.3, 2.22))
        way = (b - a).normalized()
        t.turned(a, b, [(0.0, 0.016), (0.5, 0.017), ((b - a).length, 0.015)], ash, 10)
        t.tube(b - Vector((0, 0.065, 0)), b + Vector((0, 0.065, 0)), 0.016, ash, 10)
        across = way.cross(Vector((0, 0, 1))).normalized()
        up = across.cross(way)
        rows = []
        for u, w, lift in (
            (0.05, 0.02, 0.0),
            (0.0, 0.1, 0.012),
            (-0.12, 0.125, 0.02),
            (-0.27, 0.115, 0.012),
            (-0.31, 0.07, 0.004),
        ):
            middle = a + way * u
            rows.append(
                [
                    middle + across * w * c + up * (lift * abs(c) - 0.012)
                    for c in (-1.0, -0.5, 0.0, 0.5, 1.0)
                ]
            )
        for one, two in pairwise(rows):
            for i in range(4):
                t.face([one[i], one[i + 1], two[i + 1], two[i]], worn, up)
                t.face([one[i], one[i + 1], two[i + 1], two[i]], worn.shaded(0.6), -up)

        x, y = 1.585, -0.66
        can = [
            (0.0, 0.062),
            (0.004, 0.066),
            (0.02, 0.066),
            (0.024, 0.06),
            (0.11, 0.026),
            (0.115, 0.03),
            (0.125, 0.03),
            (0.13, 0.014),
            (0.145, 0.0),
        ]
        t.turned((x, y, top), (x, y, 9), can, COPPER, 20)
        t.pipe(
            curved(
                [
                    (x + 0.045, y + 0.01, top + 0.04),
                    (x + 0.11, y + 0.03, top + 0.1),
                    (x + 0.2, y + 0.05, top + 0.2),
                ],
                4,
            ),
            0.006,
            COPPER,
            8,
            0.0,
        )
        t.pipe(
            curved(
                [
                    (x - 0.02, y, top + 0.115),
                    (x - 0.075, y - 0.01, top + 0.11),
                    (x - 0.085, y - 0.01, top + 0.05),
                    (x - 0.058, y, top + 0.02),
                ],
                4,
            ),
            0.005,
            COPPER,
            6,
            0.0,
        )

        for s in (1,):
            x, y = 1.44, s * (BAY - 0.02)
            t.turned(
                (x, y, top - 0.12),
                (x, y, 9),
                [
                    (0, 0.018),
                    (0.1, 0.018),
                    (0.104, 0.03),
                    (0.13, 0.03),
                    (0.134, 0.014),
                    (0.19, 0.012),
                ],
                BLACKED,
                12,
            )
            t.tube((x - 0.055, y, top + 0.075), (x + 0.055, y, top + 0.09), 0.009, STEEL, 8)

        x, y = 0.36, 0.2
        t.tube((x, y, 1.7), (x, y, 2.2), 0.024, BLACKED, 12)
        t.turned(
            (x, y, 2.18),
            (x, y, 9),
            [(0, 0.036), (0.03, 0.036), (0.036, 0.012), (0.05, 0.012), (0.054, 0)],
            BLACKED,
            14,
        )
        t.bar([(x, y, 2.215), (x - 0.2, y, 2.22)], 0.03, 0.012, FORGED)
        t.tube((x - 0.185, y, 2.22), (x - 0.185, y, 2.32), 0.014, STEEL, 10)


def tender_ends(t: Train) -> None:
    """The handrails at the arms, the black beam behind with its leather buffers, hook and chains, and what joins the
    tender to the engine: the bar, the plate to step on and the hoses for water."""
    with t.both_sides():
        x, y = 1.44, 0.958
        with t.fine():
            with t.tinted(patches(0.1, 0.3, 1.0)):
                for z0, z1 in pairwise(_steps(1.2, 1.86, 7)):
                    t.tube((x, y, z0), (x, y, z1), 0.0125, Paint((126, 112, 98), "iron"), 10)
            t.ball((x, y, 1.893), 0.034, STEEL, 18)
            t.turned(
                (x, y, 1.85),
                (x, y, 9),
                [(0, 0.0125), (0.004, 0.02), (0.012, 0.02), (0.02, 0.014)],
                STEEL,
                12,
            )
            for z in (1.21, 1.838):
                t.box(
                    (x - 0.045, x + 0.06),
                    (SIDE, SIDE + 0.008),
                    (z - 0.018, z + 0.018),
                    GREEN,
                    0.002,
                )
                t.box((x - 0.016, x + 0.016), (SIDE, y), (z - 0.012, z + 0.012), GREEN, 0.003)
            t.bolts(
                [(x + a, SIDE + 0.008, z) for a in (-0.03, 0.042)],
                (0, 1, 0),
                FORGED.shaded(1.4),
                0.011,
            )

    back = END - 0.06
    t.box((back, END), (-0.98, 0.98), (0.86, 1.15), BLACKED, 0.012)
    for y in (-0.835, 0.835):
        t.box((back - 0.03, back), (y - 0.17, y + 0.17), (0.865, 1.145), BLACKED, 0.008)
        corners = [(back - 0.03, y + a, z) for a in (-0.145, 0.145) for z in (0.895, 1.115)]
        t.bolts(corners, (-1, 0, 0), FORGED, 0.014)
        t.leather_buffer(back - 0.03, y, 1.02, -1, 0.49, 0.158, iron=BLACKED)
    t.bolts(
        [(back, y, z) for y in (-0.55, -0.3, 0.3, 0.55) for z in (0.92, 1.09)],
        (-1, 0, 0),
        FORGED,
        0.017,
    )
    t.hook(back, 1.02, -1, FORGED)
    t.links([(back - 0.245, 0, 0.98), (back - 0.245, 0, 0.36)], FORGED, 0.25, 0.0135)
    with t.fine():
        for y in (-0.4, 0.4):
            t.pipe(
                [
                    (back - 0.01, y, 1.0),
                    (back - 0.045, y, 0.985),
                    (back - 0.045, y, 0.94),
                    (back - 0.01, y, 0.925),
                ],
                0.0085,
                FORGED,
                8,
            )
            t.links([(back - 0.04, y, 0.95), (back - 0.05, y * 0.97, 0.5)], FORGED, 0.095, 0.0075)
        t.box((back - 0.006, back + 0.002), (-0.62, -0.58), (1.1, 1.32), FORGED, 0.002)

        t.bar([(1.55, 0, 0.8), (1.95, 0, 0.8)], 0.09, 0.045, FORGED)
        t.turned(
            (1.92, 0, 0.74),
            (1.92, 0, 9),
            [(0, 0.024), (0.13, 0.024), (0.13, 0.036), (0.15, 0.036)],
            STEEL,
            14,
        )
        t.box((FRONT - 0.03, FRONT + 0.012), (-0.17, 0.17), (0.7, 0.9), FORGED, 0.004)

        plate = [
            (1.69, 0.62),
            (1.98, 0.6),
            (2.03, 0.52),
            (2.04, 0.0),
            (2.03, -0.52),
            (1.98, -0.6),
            (1.69, -0.62),
        ]
        with t.tinted(patches(0.12, 0.25, 3.0)):
            t.sheet(
                "top", plate, (DECK_TOP + 0.002, DECK_TOP + 0.008), Paint((132, 128, 122), "iron")
            )
        t.tube((1.7, -0.6, DECK_TOP + 0.008), (1.7, 0.6, DECK_TOP + 0.008), 0.011, FORGED, 8)

        rubber = Paint((58, 55, 53), "matte")
        for y in (-0.58, 0.58):
            s = 1 if y > 0 else -1
            hose = curved(
                [
                    (1.5, y, 0.6),
                    (1.62, y, 0.53),
                    (1.8, y, 0.45),
                    (1.98, y - 0.01 * s, 0.45),
                    (2.12, y - 0.02 * s, 0.52),
                    (2.26, y - 0.03 * s, 0.61),
                ],
                5,
            )
            t.pipe(hose, 0.033, rubber, 12, 0.0)
            for p, q in ((hose[0], hose[2]), (hose[-1], hose[-3])):
                t.turned(
                    p,
                    q,
                    [
                        (-0.03, 0.04),
                        (0.0, 0.04),
                        (0.005, 0.047),
                        (0.03, 0.047),
                        (0.035, 0.038),
                        (0.07, 0.038),
                    ],
                    BRASS,
                    14,
                )
            t.pipe(
                [
                    hose[-1],
                    (2.42, y - 0.06 * s, 0.72),
                    (2.5, y - 0.09 * s, 0.93),
                    (2.75, y - 0.1 * s, 0.95),
                ],
                0.026,
                COPPER,
                12,
                0.09,
            )


def engine() -> None:
    t = Train()
    parts = (
        frames,
        springs,
        beam,
        wheels,
        boiler,
        stays,
        chimney,
        mountings,
        names,
        footplate,
        backhead,
    )
    for part in parts:
        part(t)
    t.grime(0.3, 1.1, soot=0.2, chimney=1.295)
    t.drop_hidden(20.0)
    t.save("eng_planet")


def tender() -> None:
    t = Train()
    for part in (tender_frame, tender_wheels, tank, tender_top, tender_ends):
        part(t)
    t.grime(0.3, 1.1)
    t.drop_hidden(20.0)
    t.save("tnd_planet")


engine()
tender()
