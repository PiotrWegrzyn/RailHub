"""The carriages of the 1850s that run behind the first engines: four compartments in varnished teak, full and empty, and
a purple mail van.

Shapes, sizes and colours are the old game's drawings' (`early_carriages.py`). What those left out is after carriages of
the time that stand at York and Shildon: the Eastern Counties' first class of 1851 and the Stockton & Darlington's No. 31,
and for the mail the Grand Junction's travelling post office and the letter box of the West Coast van No. 186. x is forward
from a carriage's middle, y to its left and z up from the rails.
"""

import math
import random
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise
from pathlib import Path

from mathutils import Vector, noise
from mathutils.geometry import normal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_kit import (
    LEATHER,
    REST,
    STEEL,
    Outline,
    Paint,
    Point,
    Train,
    arc,
    around,
    curved,
    grain,
    half_round,
    patches,
    rect,
    ribbon,
    spaced,
)
from train_people import (
    BROWN_HAIR,
    DARK_HAIR,
    FAIR,
    FAIR_HAIR,
    GREY_HAIR,
    LEG,
    RUDDY,
    SILK_HAT,
    STRAW,
    TANNED,
    Look,
    newspaper,
    person,
)

TEAK = Paint((196, 118, 60), "gloss")
PALE_TEAK = Paint((222, 148, 86), "gloss")
DARK_TEAK = Paint((116, 66, 36), "gloss")
GILT = Paint((236, 192, 98), "gloss")
OAK_FRAME = Paint((86, 62, 48))
PURPLE = Paint((118, 74, 146), "gloss")
PLUM = Paint((78, 54, 88))
CANVAS = Paint((176, 172, 163), "matte")
WINDOW = Paint((104, 118, 128), "window")
IRONWORK = Paint((88, 84, 82), "iron")
DARK_IRON = Paint((54, 53, 55), "iron")
CAST = Paint((116, 104, 92), "iron")
SPOKE = Paint((134, 125, 116), "iron")
TYRE = Paint((146, 140, 132), "iron")
BRIGHT = Paint((166, 164, 160), "iron")
BRASS = Paint((250, 206, 116), "metal")
"""Brighter than the kit's: standing upright it mirrors the ground."""
WORN = Paint((158, 130, 102), "matte")
BRAKE_WOOD = Paint((112, 78, 50), "matte")
CHALK = Paint((236, 232, 222))
INK = Paint((44, 34, 30))
GAP = Paint((22, 19, 18), "matte")
INSIDE = Paint((104, 74, 52))
BLUE_CLOTH = Paint((70, 76, 104), "matte")
SEAT_WOOD = Paint((150, 108, 70))
LACE = Paint((208, 200, 182), "matte")
CARPET = Paint((126, 52, 48), "matte")
MATTING = Paint((158, 128, 84), "matte")
CURTAIN = Paint((74, 96, 72), "matte")
SACKCLOTH = Paint((226, 212, 178), "matte")
ROPE = Paint((196, 178, 138), "matte")
SCARLET = Paint((176, 48, 40), "matte")

HALF, WIDE = 3.531, 1.109
"""Half a body's length and width."""
BEAM_FACE = 3.545
FLOOR = 1.152
EAVES, ROOF_END = 1.174, 3.603
COACH_TOP, COACH_RISE = 2.822, 0.302
VAN_TOP, VAN_RISE = 2.794, 0.288
AXLES = (-2.09, 2.09)
WHEEL = 0.49
LIGHTS = (2.059, 2.635)
FRAME = 0.063
PANELS = (1.289, 1.814)
SILL, CORNICE = 1.238, 2.779
COMPARTMENTS = (-2.648, -0.883, 0.883, 2.648)
BENDS = (1.195, 1.29, 1.4, 1.52, 1.66)
"""Where what runs up a side is cut to follow it as it turns under."""


def turned_under(p: Vector) -> Point:
    """The sides of a body come in a little towards their foot, as a stagecoach's do."""
    return p.x, p.y * (1.0 - 0.16 * max(0.0, 1.66 - p.z) ** 2), p.z


@contextmanager
def _across_the_end(t: Train, way: int) -> Iterator[None]:
    """What is drawn in here as on a left side at y = 0 stands on the end wall, front (way 1) or back (-1)."""
    with t.moved(x=way * HALF, turn=-90.0 * way):
        yield


# What carries them


def buffer(t: Train, y: float, way: int) -> None:
    """A turned iron housing with two rings on it, a steel shank and a head a little domed."""
    foot, ahead = (way * BEAM_FACE, y, 0.99), (way * 9, y, 0.99)
    housing = [(0.0, 0.15), (0.016, 0.148), (0.02, 0.112), (0.056, 0.096), (0.06, 0.108)]
    housing += [(0.078, 0.106), (0.082, 0.09), (0.146, 0.084), (0.15, 0.098), (0.17, 0.096)]
    t.turned(foot, ahead, [*housing, (0.17, 0.045)], IRONWORK, 14, caps=False)
    t.turned(foot, ahead, [(0.16, 0.047), (0.246, 0.047)], STEEL, 10, caps=False)
    head = [(0.238, 0.045), (0.255, 0.176), (0.262, 0.18), (0.269, 0.178), (0.28, 0.13), (0.288, 0)]
    t.turned(foot, ahead, head, TYRE, 22, caps=False)
    t.bolts(around((way * (BEAM_FACE + 0.013), y, 0.99), (way, 0, 0), 0.128, 4, 45), (way, 0, 0),
            IRONWORK, 0.015)  # fmt: skip


def drawgear(t: Train, wood: Paint) -> None:
    """The headstocks, bound in iron at their ends, with their buffers, hooks, couplings and safety chains."""
    for way in (-1, 1):
        beam = (way * 3.44, way * BEAM_FACE)
        t.timber(beam, (-1.065, 1.065), (0.821, 1.123), wood.shaded(0.94), 0.008, 0.3, 7.0 * way)
        for y in (-0.86, 0.86):
            buffer(t, y, way)
        for s in (-1, 1):
            strap = (way * (BEAM_FACE - 0.05), way * (BEAM_FACE + 0.006))
            t.box(strap, (s * 1.02, s * 1.071), (0.815, 1.129), DARK_IRON, 0.004)
            t.box(strap, (s * 0.6, s * 0.645), (0.815, 1.129), DARK_IRON, 0.004)
            t.bolts(
                [(way * (BEAM_FACE + 0.006), s * y, z) for y in (1.045, 0.622) for z in (0.87, 1.075)],
                (way, 0, 0), IRONWORK, 0.014,
            )  # fmt: skip
        t.hook(way * BEAM_FACE, 0.985, way, DARK_IRON)
        at = way * (BEAM_FACE + 0.222)
        t.links([(at, 0, 1.0), (at, 0, 0.46)], DARK_IRON, 0.215, 0.0145, plain=True)
        with t.fine(), t.both_sides():
            x = way * (BEAM_FACE + 0.004)
            t.turned(
                (x, 0.36, 0.95), (way * 9, 0.36, 0.95), [(0, 0.034), (0.012, 0.03)], IRONWORK, 8
            )
            eye = [(x, 0.36, 0.965), (x + way * 0.045, 0.36, 0.96)]
            t.pipe([*eye, (x + way * 0.045, 0.36, 0.915), (x, 0.36, 0.91)], 0.008, IRONWORK, 5, 0)
            sag = [(x + way * 0.04, 0.36, 0.93), (x + way * 0.05, 0.365, 0.56)]
            t.links(sag, DARK_IRON, 0.14, 0.0065, plain=True)
            hook = [(0, 0.57), (0.004, 0.52), (0.024, 0.496), (0.046, 0.512), (0.048, 0.545)]
            t.pipe([(x + way * (0.05 + a), 0.365, z) for a, z in hook], 0.008, DARK_IRON, 5, 0)


def running_gear(t: Train) -> None:
    """The wheels, and at each of them its axleguard, axlebox and spring with the irons that carry it."""

    for x in AXLES:
        t.wheels(x, WHEEL, SPOKE, 8, TYRE, spoke=(0.085, 0.06), boss=0.122, sides=28, skew=11.0)
        with t.both_sides():
            for s in (-1, 1):
                t.box((x + s * 0.092, x + s * 0.13), (0.852, 0.87), (0.3, 0.9), DARK_IRON)
                stay = [
                    (0.13, 0.31),
                    (0.36, 0.83),
                    (0.36, 0.95),
                    (0.3, 0.95),
                    (0.3, 0.85),
                    (0.13, 0.43),
                ]
                t.sheet("side", [(x + s * a, z) for a, z in stay], (0.854, 0.868), DARK_IRON)
            t.box((x - 0.15, x + 0.15), (0.85, 0.872), (0.283, 0.312), DARK_IRON)

            t.box((x - 0.115, x + 0.115), (0.86, 0.995), (0.386, 0.556), CAST, 0.014)
            t.box((x - 0.1, x + 0.1), (0.98, 1.016), (0.4, 0.5), CAST.shaded(0.92), 0.012)
            t.box((x - 0.088, x + 0.088), (0.89, 1.012), (0.552, 0.572), CAST.shaded(1.12))
            t.spring(x, 0.935, 0.775, 1.12, IRONWORK, 6, 0.085, 0.074, 0.0145)
            for s in (-1, 1):
                end = x + s * 0.575
                t.box((end - 0.05, end + 0.05), (0.892, 0.968), (0.806, 0.838), DARK_IRON)
                t.turned(
                    (end, 0.886, 0.782), (end, 9, 0.782), [(0, 0.026), (0.1, 0.026)], IRONWORK, 8
                )
                t.bolts([(end, 0.986, 0.782)], (0, 1, 0), DARK_IRON, 0.018)
                t.bolts(
                    [(x + s * 0.084, 1.012, z) for z in (0.42, 0.482)], (0, 1, 0), IRONWORK, 0.01
                )
            with t.fine():
                for s in (-1, 1):
                    bolt = (x + s * 0.034, 0.9, 0.57)
                    t.tube(bolt, (bolt[0], 0.9, 0.74), 0.009, IRONWORK, 6)
                    t.box((x + s * 0.45, x + s * 0.49), (0.89, 0.98), (0.728, 0.77), DARK_IRON)
                t.turned((x, 1.014, 0.45), (x, 9, 0.45), [(0, 0.026), (0.006, 0.024)], IRONWORK, 10)


def brakes(t: Train) -> None:
    """A wooden block behind each front wheel, let down by hand with a long lever, and the rack that holds the lever."""
    tread = [(2.09 - 0.503 * math.cos(a), 0.49 + 0.503 * math.sin(a)) for a in
             (math.radians(d) for d in (27, 18, 9, 0, -8, -15, -22))]  # fmt: skip
    with t.both_sides():
        with t.tinted(grain((0, 0, 1), 0.3, 3)):
            t.sheet(
                "side",
                [(1.475, 0.302), (1.475, 0.718), *tread],
                (0.688, 0.806),
                BRAKE_WOOD,
                bevel=0.005,
            )
        t.box((1.462, 1.478), (0.715, 0.78), (0.3, 0.72), DARK_IRON)
        t.bar([(1.47, 0.747, 0.69), (1.44, 0.747, 0.86)], 0.05, 0.014, DARK_IRON, (1, 0, 0))
        lever = curved(
            [
                (1.56, 0.505),
                (1.3, 0.532),
                (0.2, 0.615),
                (-1.35, 0.725),
                (-1.6, 0.752),
                (-1.75, 0.752),
            ],
            3,
        )
        widths = [0.052] * 8 + [0.044] * (len(lever) - 12) + [0.036, 0.03, 0.03, 0.034]
        t.sheet("side", ribbon(lever, widths), (1.04, 1.054), IRONWORK)
        t.box((1.262, 1.338), (0.972, 0.99), (0.5, 0.9), DARK_IRON, 0.004)
        t.tube((1.3, 0.98, 0.532), (1.3, 1.07, 0.532), 0.022, IRONWORK, 10)
        t.tube((1.5, 0.74, 0.511), (1.5, 1.066, 0.511), 0.016, IRONWORK, 8)
        for y in (1.028, 1.06):
            t.box((-1.5, -1.462), (y, y + 0.008), (0.52, 0.9), DARK_IRON)
        t.box((-1.5, -1.462), (0.965, 1.068), (0.862, 0.9), DARK_IRON)
        t.box((-1.5, -1.462), (1.028, 1.068), (0.51, 0.524), DARK_IRON)
        t.bolts([(1.3, 1.07, 0.532), (1.5, 1.066, 0.511)], (0, 1, 0), DARK_IRON, 0.02)
        t.bolts([(1.3, 0.99, z) for z in (0.84, 0.875)], (0, 1, 0), IRONWORK, 0.013)
        with t.fine():
            for z in (0.58, 0.63, 0.68, 0.73, 0.78):
                t.box((-1.487, -1.475), (1.06, 1.0685), (z - 0.006, z + 0.006), GAP)
            t.tube((-1.481, 1.02, 0.7), (-1.481, 1.085, 0.7), 0.0065, STEEL, 5)
            t.pipe(
                [(-1.47, 1.078, 0.7), (-1.44, 1.074, 0.62), (-1.45, 1.07, 0.84)],
                0.0035,
                IRONWORK,
                4,
                0,
            )


def underframe(t: Train, wood: Paint) -> None:
    """The timber solebars with the plates and bolts of all that hangs on them, and what is under the floor."""
    plates = (-3.3, -2.45, -1.73, -0.8, 0.0, 0.8, 1.73, 2.45, 3.3)
    with t.both_sides():
        t.timber((-3.45, 3.45), (0.875, 0.972), (0.835, 1.123), wood, 0.008, 0.32, 2.0, 0.3)
        with t.fine():
            for i, x in enumerate(plates):
                if i % 2:
                    t.box((x - 0.027, x + 0.027), (0.97, 0.979), (0.872, 1.088), wood.shaded(0.8))
                    spots = [(x, 0.979, z) for z in (0.903, 1.057)]
                else:
                    spots = [(x - 0.05, 0.979, 0.91), (x + 0.05, 0.979, 1.04)]
                    for a, _, z in spots:
                        t.box((a - 0.026, a + 0.026), (0.97, 0.979), (z - 0.026, z + 0.026),
                              wood.shaded(0.8))  # fmt: skip
                t.bolts(spots, (0, 1, 0), IRONWORK, 0.015)
            for x in AXLES:
                for a in (-0.33, 0.33):
                    t.bolts([(x + a, 0.972, 0.93)], (0, 1, 0), IRONWORK, 0.013)
    t.box((-3.5, 3.5), (-1.045, 1.045), (1.121, 1.156), wood.shaded(0.62))
    for x in (-1.2, 0.0, 1.2):
        t.box((x - 0.05, x + 0.05), (-0.88, 0.88), (0.85, 1.12), wood.shaded(0.7))
    t.tube((-3.44, 0, 0.985), (3.44, 0, 0.985), 0.024, DARK_IRON, 6)
    for side, way in (("right", -1), ("left", 1)):
        x = 2.72 * way
        t.box(
            (x - 0.13, x + 0.13), (way * 0.97, way * 0.98), (0.93, 1.05), BRASS.shaded(0.8), 0.004
        )
        with t.fine():
            t.box((x - 0.12, x + 0.12), (way * 0.979, way * 0.9812), (0.94, 1.04), INK)
            for words, z, tall, wide in (
                ("J. WRIGHT & SONS", 1.008, 0.027, 0.2),
                ("BIRMINGHAM", 0.965, 0.024, 0.15),
            ):
                t.lettering(
                    words,
                    side,
                    way * 0.9812,
                    (x, z),
                    tall,
                    BRASS,
                    "gill",
                    wide,
                    depth=0.001,
                    bold=0.02,
                    curves=1,
                )


def footboards(t: Train, runs: Sequence[tuple[float, float]], irons: Sequence[float]) -> None:
    """Boards to step up from along both sides, worn pale, on irons bolted to the solebars."""
    with t.both_sides():
        for k, (a, b) in enumerate(runs):
            t.timber((a, b), (0.982, 1.145), (0.796, 0.842), WORN, 0.009, 0.42, 5.0 + 11 * k, 0.3)
        for x in irons:
            iron = [(x, 0.978, 1.03), (x, 0.978, 0.8), (x, 0.99, 0.79), (x, 1.128, 0.79)]
            t.bar(iron, 0.036, 0.011, DARK_IRON, (0, 1, 1))
            t.bolts([(x, 0.984, z) for z in (0.905, 0.995)], (0, 1, 0), IRONWORK, 0.014)
            t.bolts([(x, y, 0.842) for y in (1.02, 1.1)], (0, 0, 1), DARK_IRON, 0.011)


# The roof


def roof_height(x: float, y: float, top: float, rise: float) -> float:
    """How high a canvas roof is at a place: half an oval across, let down a little towards its ends."""
    down = min(1.0, max(0.0, (abs(x) - 3.28) / (ROOF_END - 3.28)))
    return top + rise * (1.0 - 0.18 * down**2) * math.sqrt(max(0.0, 1.0 - (y / EAVES) ** 2))


def roof(t: Train, top: float, rise: float, seed: float) -> None:
    """Canvas on boards, painted and sooty along its crown, in lengths lapped over each other, with a gutter along each
    side."""

    def at(x: float, turn: float, lift: float = 0.0) -> Vector:
        y = (EAVES + lift) * math.cos(turn)
        return Vector(
            (x, y, roof_height(x, min(EAVES, max(-EAVES, y)), top, rise) + lift * math.sin(turn))
        )

    n = 20
    turns = [math.pi * i / n for i in range(n + 1)]
    xs = [
        -ROOF_END,
        -3.55,
        -3.46,
        -3.37,
        *(-3.28 + 6.56 * i / 22 for i in range(23)),
        3.37,
        3.46,
        3.55,
        ROOF_END,
    ]
    worn, streaks = patches(0.8, 0.16, seed), grain((0, 1, 0), 0.16, seed)

    def aged(p: Vector) -> float:
        crown = max(0.0, 1.0 - abs(p.y) / 0.42)
        edge = max(0.0, abs(p.y) / EAVES - 0.8)
        return 0.97 * worn(p) * streaks(p) * (1.0 - 0.13 * crown**0.6) * (1.0 - 0.7 * edge)

    with t.tinted(aged):
        for a, b in pairwise(xs):
            for u, v in pairwise(turns):
                t.face(
                    [at(a, u), at(b, u), at(b, v), at(a, v)],
                    CANVAS,
                    at(a, (u + v) / 2) - Vector((a, 0, top - 0.6)),
                )
        for x in (-2.402, -1.201, 0.0, 1.201, 2.402):
            for u, v in pairwise(turns[1:-1]):
                for a in (x - 0.044, x + 0.044):
                    side = [at(a, u, -0.005), at(x, u, 0.011), at(x, v, 0.011), at(a, v, -0.005)]
                    t.face(side, CANVAS.shaded(0.76), (0, 0, 1))
            for u, way in ((turns[1], 1), (turns[-2], -1)):
                end = [at(x - 0.044, u, -0.005), at(x, u, 0.011), at(x + 0.044, u, -0.005)]
                t.face(end, CANVAS.shaded(0.7), (0, way, 0))
    for way in (-1, 1):
        x = way * ROOF_END
        for u, v in pairwise(turns):
            drop = Vector((0, 0, 0.034))
            t.face(
                [at(x, u), at(x, v), at(x, v) - drop, at(x, u) - drop],
                CANVAS.shaded(0.8),
                (way, 0, 0),
            )
            inner = Vector((way * (HALF - 0.01) - x, 0, 0))
            corners = [
                at(x, u) - drop,
                at(x, v) - drop,
                at(x, v) - drop + inner,
                at(x, u) - drop + inner,
            ]
            t.face(corners, DARK_TEAK.shaded(0.5), (0, 0, -1))
    dark = CANVAS.shaded(0.42)
    with t.both_sides():
        t.box((-ROOF_END, ROOF_END), (WIDE - 0.02, 1.166), (top - 0.03, top + 0.006), dark)
        lip = [
            (1.15, top - 0.056),
            (1.197, top - 0.056),
            (1.197, top + 0.017),
            (1.186, top + 0.017),
        ]
        lip += [(1.182, top - 0.008), (1.15, top - 0.008)]
        t.sheet("front", lip, (-ROOF_END, ROOF_END), dark)
        with t.fine():
            for x in spaced((-3.4, 0), (3.4, 0), 0.85):
                t.box((x.x - 0.012, x.x + 0.012), (1.15, 1.2), (top - 0.061, top - 0.052), IRONWORK)
            for way in (-1, 1):
                spout = [
                    (way * 3.57, 1.18, top - 0.05),
                    (way * 3.57, 1.182, top - 0.12),
                    (way * 3.6, 1.2, top - 0.15),
                ]
                t.pipe(spout, 0.013, dark, 6, 0)


def lamp_pot(t: Train, x: float, z: float) -> None:
    """An oil lamp let down through the roof: its iron ring, chimney and pierced cap, the lid it closes with at night and
    the bung that fills its hole by day, on a chain."""
    iron = Paint((96, 95, 96), "iron")
    shape = [
        (-0.012, 0.15),
        (0.014, 0.147),
        (0.02, 0.128),
        (0.092, 0.118),
        (0.108, 0.08),
        (0.122, 0.074),
    ]
    shape += [
        (0.185, 0.074),
        (0.19, 0.112),
        (0.206, 0.114),
        (0.236, 0.088),
        (0.25, 0.034),
        (0.262, 0.028),
        (0.27, 0),
    ]
    t.turned((x, 0, z), (x, 0, 9), shape, iron, 11, caps=False)
    with t.fine():
        for p in around((x, 0, z + 0.155), (0, 0, 1), 0.075, 10):
            out = Vector((p.x - x, p.y, 0)).normalized()
            aside = Vector((-out.y, out.x, 0)) * 0.008
            low, high = (
                p + out * 0.001 - Vector((0, 0, 0.016)),
                p + out * 0.001 + Vector((0, 0, 0.016)),
            )
            t.face([low - aside, low + aside, high + aside, high - aside], GAP, out)
        ring = [
            (x, -0.095, z + 0.2),
            (x, -0.095, z + 0.29),
            (x, 0.095, z + 0.29),
            (x, 0.095, z + 0.2),
        ]
        t.pipe(ring, 0.006, IRONWORK, 5, 0)
        t.turned((x + 0.24, 0.05, z - 0.012), (x + 0.24, 0.05, 9), [(0, 0.074), (0.05, 0.08), (0.056, 0.07), (0.056, 0)],
                 BRAKE_WOOD, 10, caps=False)  # fmt: skip
        t.pipe(
            [(x + 0.12, 0.025, z + 0.03), (x + 0.17, 0.035, z + 0.012), (x + 0.24, 0.05, z + 0.05)],
            0.0045,
            IRONWORK,
            4,
            0,
        )


def rack(t: Train, x: float, y: float, top: float, rise: float, slats: Sequence[float]) -> float:
    """A rack for luggage on a roof: slats on bearers and a low iron rail on posts round them. Gives back how high the
    slats' tops are."""
    crown = top + rise
    deck = crown + 0.03
    for at in [p.x for p in spaced((-x + 0.09, 0), (x - 0.09, 0), 0.62)]:
        points = [
            (at, a, max(roof_height(at, a, top, rise) + 0.01, deck - 0.03))
            for a in (-y, -y / 2, 0, y / 2, y)
        ]
        t.bar(points, 0.045, 0.03, DARK_TEAK)
    with t.tinted(grain(strength=0.35)):
        for k, at in enumerate(slats):
            t.box(
                (-x + 0.03, x - 0.03),
                (at - 0.036, at + 0.036),
                (deck - 0.016, deck),
                WORN.shaded(0.86 + 0.07 * (k % 3)),
                0.003,
            )
    rail = crown + 0.1
    line = [(-x, -y, rail), (x, -y, rail), (x, y, rail), (-x, y, rail)]
    t.pipe(line, 0.0165, BRIGHT, 7, 0.05, closed=True)
    with t.fine():
        t.pipe([(a, b, rail - 0.055) for a, b, _ in line], 0.008, BRIGHT, 5, 0, closed=True)
    posts = [(p.x, s * y) for p in spaced((-x + 0.05, 0), (x - 0.05, 0), 0.75) for s in (-1, 1)]
    for a, b in [*posts, (-x, 0), (x, 0)]:
        foot = roof_height(a, b, top, rise)
        t.tube((a, b, foot), (a, b, rail), 0.0125, IRONWORK, 6)
        with t.fine():
            t.turned(
                (a, b, foot - 0.006),
                (a, b, 9),
                [(0, 0.034), (0.012, 0.032), (0.02, 0.012)],
                IRONWORK,
                7,
                caps=False,
            )
            t.ball((a, b, rail), 0.022, BRIGHT, 6)
    return deck


# The teak carriage


def _loop(u: tuple[float, float], v: tuple[float, float], corner: int, r: float) -> Outline:
    """An upright oblong whose lower corner ahead (1) or behind (-1) is rounded, or neither (0)."""
    (u0, u1), (v0, v1) = u, v
    first = arc(u0 + r, v0 + r, r, 180, 270, 4) if corner < 0 else [(u0, v0)]
    second = arc(u1 - r, v0 + r, r, -90, 0, 4) if corner > 0 else [(u1, v0)]
    return [*first, *second, (u1, v1), (u0, v1)]


def _cut(loop: Outline, step: float = 0.18) -> Outline:
    """A loop with points added on its uprights below the waist, for them to follow a side that turns under."""
    out: Outline = []
    for (a, b), (c, d) in zip(loop, [*loop[1:], loop[0]], strict=True):
        n = max(1, math.ceil(abs(d - b) / step)) if min(b, d) < BENDS[-1] else 1
        out += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
    return out


def _spandrel(
    t: Train, u: tuple[float, float], v0: float, corner: int, r: float, paint: Paint
) -> None:
    """What fills the square corner outside a rounded one."""
    if not corner:
        return
    at = u[1] if corner > 0 else u[0]
    bow = arc(at - corner * r, v0 + r, r, -90, 0 if corner > 0 else -180, 4)
    for (a, b), (c, d) in pairwise(bow):
        t.face([(at, WIDE_AT[0], v0), (a, WIDE_AT[0], b), (c, WIDE_AT[0], d)], paint, (0, 1, 0))


WIDE_AT = [WIDE]
"""Where the wall being built stands, out along y: a side's place, or nothing for an end drawn by `_across_the_end`."""


def _bay(
    t: Train, u: tuple[float, float], light: tuple[float, float], corner: int, seed: int, door: bool = False,
    drop: float = 0.0,
) -> None:  # fmt: skip
    """A window and the panel under it in the teak that frames them, rail by rail and stile by stile, each a board of its
    own. A quarter light and its panel have the lower corner away from the door rounded, as a stagecoach's; a door's light
    slides down into it by `drop`."""
    y, rng = WIDE_AT[0], random.Random(seed)
    middle, half = sum(light) / 2, (light[1] - light[0]) / 2
    hole = (light[0] - FRAME, light[1] + FRAME)
    tall = (LIGHTS[0] - FRAME, LIGHTS[1] + FRAME)
    side = half + 0.057
    panel = (middle - side, middle + side)
    boards = [(u, (SILL, PANELS[0])), (u, (PANELS[1], tall[0])), (u, (tall[1], CORNICE))]
    boards += [((u[0], panel[0]), PANELS), ((panel[1], u[1]), PANELS)]
    boards += [((u[0], hole[0]), tall), ((hole[1], u[1]), tall)]
    for a, b in boards:
        upright = b[1] - b[0] > a[1] - a[0]
        way, step = ((0, 0, 1), (0.1, 0.24)) if upright else ((1, 0, 0), (0.3, 0.1))
        with t.tinted(grain(way, 0.3, rng.uniform(0, 90))):
            t.wall("left", y, a, b, TEAK.varied(rng, 0.07), step=step)

    r = 0.17 if corner else 0.0
    _spandrel(t, panel, PANELS[0], corner, r, TEAK)
    cove = [(0.0, 0.0), (0.012, -0.003), (0.032, -0.013), (0.043, -0.013)]
    t.moulding("left", y, _cut(_loop(panel, PANELS, corner, r)), cove, DARK_TEAK)
    with t.tinted(grain((1, 0, 0), 0.34, rng.uniform(0, 90))):
        field = (panel[0] + 0.03, panel[1] - 0.03), (PANELS[0] + 0.03, PANELS[1] - 0.03)
        t.wall("left", y - 0.0125, *field, PALE_TEAK.varied(rng, 0.05), step=(0.17, 0.047))
    with t.fine():
        inner = [(p.x, p.y) for p in _drawn_in(_loop(panel, PANELS, corner, r), 0.056)]
        t.lining("left", y - 0.0125, _cut(inner, 0.12), 0.0065, GILT, lift=0.0025)

    if door:
        reveal = [(0.0, 0.0), (0.0, 0.005), (0.007, 0.004), (0.007, -0.05)]
        t.moulding("left", y, _loop(hole, tall, 0, 0), reveal, DARK_TEAK)
        glass = _loop(light, (LIGHTS[0] - drop, LIGHTS[1] - drop), 0, 0)
        t.moulding(
            "left",
            y,
            glass,
            [(-0.057, -0.012), (-0.05, -0.006), (-0.01, -0.006), (0.0, -0.012), (0.0, -0.032)],
            PALE_TEAK,
        )
    else:
        _spandrel(t, hole, tall[0], corner, 0.1 + FRAME if corner else 0, TEAK)
        glass = _loop(light, LIGHTS, corner, 0.1)
        t.moulding(
            "left",
            y,
            glass,
            [(-FRAME, 0.0), (-0.057, 0.007), (-0.012, 0.007), (0.0, 0.0), (0.0, -0.028)],
            PALE_TEAK,
        )
    pane = [(light[0] - 0.01, LIGHTS[0] - drop - 0.01), (light[1] + 0.01, LIGHTS[1] - drop + 0.01)]
    (a, b), (c, d) = pane
    t.face(
        [(a, y - 0.024, b), (c, y - 0.024, b), (c, y - 0.024, d), (a, y - 0.024, d)],
        WINDOW,
        (0, 1, 0),
    )

    t.moulding(
        "left",
        y,
        [(u[0] + 0.017, 1.9275), (u[1] - 0.017, 1.9275)],
        half_round(0.067, 0.015, 4),
        GILT,
        closed=False,
    )


def _drawn_in(loop: Outline, by: float) -> list[Vector]:
    """A loop with its inside on its left, drawn in."""
    out = []
    for i, p in enumerate(loop):
        at = Vector(p)
        before = (at - Vector(loop[i - 1])).normalized()
        after = (Vector(loop[(i + 1) % len(loop)]) - at).normalized()
        a, b = Vector((-before.y, before.x)), Vector((-after.y, after.x))
        out.append(at + (a + b) * by / max(0.3, 1.0 + a.dot(b)))
    return out


def coach_sides(t: Train, lowered: Sequence[tuple[int, int]]) -> None:
    """Both sides: at each compartment a door between two quarter lights. `lowered` are the doors whose light is let down,
    each (side, compartment)."""
    WIDE_AT[0] = WIDE
    for s in (-1, 1):
        start = len(t.faces)
        with t.bent(turned_under):
            for k, c in enumerate(COMPARTMENTS):
                drop = 0.22 if (s, k) in lowered else 0.0
                _bay(t, (c - 0.883, c - 0.324), (c - 0.764, c - 0.432), -1, 10 * k + s)
                _bay(t, (c - 0.324, c + 0.324), (c - 0.18, c + 0.18), 0, 10 * k + 3 + s, True, drop)
                _bay(t, (c + 0.324, c + 0.883), (c + 0.432, c + 0.764), 1, 10 * k + 6 + s)
                _door(t, c)
            ups = sorted(
                {c + a for c in COMPARTMENTS for a in (-0.324, 0.324, 0.883)}
                - {COMPARTMENTS[-1] + 0.883}
            )
            for x in ups:
                t.moulding(
                    "left",
                    WIDE,
                    [(x, z) for z in (*BENDS, CORNICE)],
                    half_round(0.037, 0.017, 4),
                    DARK_TEAK,
                    closed=False,
                )
            sill = [(-0.043, -0.03), (-0.043, 0.014), (0.03, 0.014), (0.043, 0.0)]
            t.moulding(
                "left", WIDE, [(-HALF, 1.195), (HALF, 1.195)], sill, TEAK.shaded(0.7), closed=False
            )
            cornice = [(-0.0215, 0.0), (-0.018, 0.012), (0.004, 0.016), (0.0215, 0.03)]
            t.moulding(
                "left", WIDE, [(-HALF, 2.8005), (HALF, 2.8005)], cornice, DARK_TEAK, closed=False
            )
        if s < 0:
            t.faces[start:] = [
                (
                    [Vector((p.x, -p.y, p.z)) for p in reversed(points)],
                    paint._replace(tints=paint.tints[::-1]),
                    fine,
                )
                for points, paint, fine in t.faces[start:]
            ]


def _door(t: Train, c: float) -> None:
    """What a door has on it: its ventilator, hinges, lever, lock and the long grab iron beside it."""
    y = WIDE
    t.box((c - 0.18, c + 0.18), (y - 0.004, y + 0.022), (2.716, 2.768), DARK_TEAK, 0.004)
    t.box((c + 0.19, c + 0.285), (y + 0.03, y + 0.046), (1.833, 1.853), BRASS, 0.005)
    with t.fine():
        for z in (2.731, 2.752):
            t.box((c - 0.165, c + 0.165), (y + 0.02, y + 0.0235), (z - 0.004, z + 0.004), GAP)
        for x in (c - 0.3045, c + 0.3045):
            t.lining(
                "left",
                y,
                [(x, z) for z in (*BENDS, CORNICE)],
                0.005,
                GAP,
                closed=False,
                lift=0.0012,
            )
        for z in (1.34, 1.87, 2.6):
            t.tube((c - 0.324, y + 0.02, z), (c - 0.324, y + 0.02, z + 0.06), 0.0125, BRASS, 6)
            t.box((c - 0.32, c - 0.268), (y, y + 0.006), (z + 0.004, z + 0.056), BRASS)
        t.turned(
            (c + 0.262, y - 0.002, 1.843),
            (c + 0.262, 9, 1.843),
            [(0, 0.03), (0.01, 0.027), (0.012, 0.012), (0.036, 0.011)],
            BRASS,
            8,
            caps=False,
        )
        t.turned((c + 0.29, y, 1.765), (c + 0.29, 9, 1.765), [(0, 0.017), (0.004, 0.015)], BRASS, 8)
        t.box((c + 0.2865, c + 0.2935), (y + 0.003, y + 0.005), (1.75, 1.765), GAP)
        iron = [
            (1.36, 0.0),
            (1.365, 0.045),
            (1.42, 0.062),
            (1.92, 0.062),
            (1.97, 0.045),
            (1.975, 0.0),
        ]
        t.pipe([(c + 0.352, y + b, a) for a, b in iron], 0.0115, BRASS, 5, 0)
        for z in (1.36, 1.975):
            t.turned(
                (c + 0.352, y, z),
                (c + 0.352, 9, z),
                [(0, 0.024), (0.008, 0.02), (0.012, 0.008)],
                BRASS,
                7,
                caps=False,
            )
        t.bar(
            [(c, y - 0.004, 2.052 - 0.03), (c, y + 0.006, 2.01), (c, y + 0.008, 1.985)],
            0.045,
            0.004,
            LEATHER.shaded(0.6),
            (0, 1, 0),
        )


def coach_ends(t: Train) -> None:
    """Both ends: two windows over two panels under the roof's bow, dark posts at the corners and between, a socket for a
    lamp each side and, on the front, irons to climb to the roof."""
    WIDE_AT[0] = 0.0
    for way in (-1, 1):
        with t.bent(turned_under), _across_the_end(t, way):
            _bay(t, (-1.09, 0.0), (-0.728, -0.252), -1, 71 + way)
            _bay(t, (0.0, 1.09), (0.252, 0.728), 1, 75 + way)
            line = [(0.0, z) for z in (1.195, CORNICE)]
            t.moulding("left", 0.0, line, half_round(0.06, 0.018, 4), DARK_TEAK, closed=False)
            sill = [(-0.043, -0.03), (-0.043, 0.014), (0.03, 0.014), (0.043, 0.0)]
            t.moulding(
                "left", 0.0, [(-1.109, 1.195), (1.109, 1.195)], sill, TEAK.shaded(0.7), closed=False
            )
            _gable(t, COACH_TOP, COACH_RISE, CORNICE, TEAK, DARK_TEAK)
        with t.bent(turned_under), t.both_sides():
            post = [(way * (HALF - 0.018), WIDE - 0.018, z) for z in (1.152, *BENDS, COACH_TOP)]
            t.bar(post, 0.056, 0.056, DARK_TEAK, (1, 0, 0))
        with t.fine(), t.both_sides():
            t.box(
                (way * (HALF - 0.09), way * (HALF - 0.04)),
                (WIDE, WIDE + 0.012),
                (2.18, 2.36),
                DARK_IRON,
                0.003,
            )
            t.box(
                (way * (HALF - 0.1), way * (HALF - 0.03)),
                (WIDE + 0.01, WIDE + 0.05),
                (2.25, 2.29),
                DARK_IRON,
                0.005,
            )
            t.bolts(
                [(way * (HALF - 0.065), WIDE + 0.012, z) for z in (2.2, 2.34)],
                (0, 1, 0),
                IRONWORK,
                0.012,
            )
    for z in (1.36, 1.81, 2.26, 2.71):
        rung = [
            (HALF - 0.01, -0.815, z),
            (HALF + 0.075, -0.815, z),
            (HALF + 0.075, -1.015, z),
            (HALF - 0.01, -1.015, z),
        ]
        t.pipe(rung, 0.0125, IRONWORK, 6, 0)
        with t.fine():
            for y in (-0.815, -1.015):
                t.turned(
                    (HALF, y, z),
                    (9, y, z),
                    [(0, 0.03), (0.01, 0.027), (0.012, 0.012)],
                    IRONWORK,
                    8,
                    caps=False,
                )


def _gable(t: Train, top: float, rise: float, low: float, paint: Paint, trim: Paint) -> None:
    """The end wall from a height up to the roof's bow, with a moulding under that."""
    n = 16
    bow = [(-WIDE + 2 * WIDE * i / n) for i in range(n + 1)]
    line = [(u, roof_height(HALF, u, top, rise) - 0.052) for u in bow]
    with t.tinted(grain((1, 0, 0), 0.25, 31)):
        for (a, za), (b, zb) in pairwise(line):
            t.face(
                [
                    (a, WIDE_AT[0], low),
                    (b, WIDE_AT[0], low),
                    (b, WIDE_AT[0], zb),
                    (a, WIDE_AT[0], za),
                ],
                paint,
                (0, 1, 0),
            )
    section = [(-0.025, 0.0), (-0.02, 0.014), (0.004, 0.024), (0.03, 0.034)]
    t.moulding("left", WIDE_AT[0], line, section, trim, closed=False)


def class_words(t: Train) -> None:
    """On every door its class and, on those of the first, a wheel in a garter. There is no number, as every carriage of a
    train is this same one."""
    for side, way in (("right", -1), ("left", 1)):
        with t.bent(turned_under), t.fine():
            for k, c in enumerate(COMPARTMENTS):
                first = k in (1, 2)
                t.lettering("FIRST" if first else "SECOND", side, way * (WIDE - 0.0125), (c, 1.668 if first else 1.55),
                            0.068 if first else 0.062, INK, "clarendon", 0.27 if first else 0.31, None, 0.002, curves=1)  # fmt: skip
                if not first:
                    continue
                z, y = 1.485, way * (WIDE - 0.0125)
                for wide, paint, lift in ((0.03, INK, 0.0015), (0.016, GILT, 0.0025)):
                    t.lining(side, y, arc(c, z, 0.085, 0, 360, 18)[:-1], wide, paint, lift=lift)
                t.lining(side, y, arc(c, z, 0.043, 0, 360, 14)[:-1], 0.011, INK)
                for k in range(4):
                    a, b = 0.04 * math.cos(math.pi * k / 4), 0.04 * math.sin(math.pi * k / 4)
                    t.lining(side, y, [(c - a, z - b), (c + a, z + b)], 0.009, INK, closed=False)


def compartments(t: Train) -> None:
    """The floor, the walls between the compartments and their seats: buttoned blue cloth and curtains in the first class,
    bare boards in the second."""
    t.box((-3.49, 3.49), (-1.05, 1.05), (1.15, 1.165), INSIDE.shaded(0.6))
    for x in (-1.765, 0.0, 1.765):
        t.box((x - 0.02, x + 0.02), (-1.07, 1.07), (1.16, 2.8), INSIDE)
    for k, c in enumerate(COMPARTMENTS):
        first = k in (1, 2)
        cloth = BLUE_CLOTH if first else SEAT_WOOD
        t.box((c - 0.4, c + 0.4), (-1.04, 1.04), (1.165, 1.172), CARPET if first else MATTING)
        for way in (-1, 1):
            wall = c + way * 0.862
            high = 2.3 if first else 1.98
            t.box((wall, wall - way * 0.47), (-1.05, 1.05), (1.165, 1.41), INSIDE.shaded(0.8))
            t.box((wall, wall - way * 0.5), (-1.05, 1.05), (1.405, 1.47), cloth, 0.022)
            t.box((wall, wall - way * 0.085), (-1.05, 1.05), (1.47, high), cloth.shaded(0.92), 0.02)
            with t.fine():
                if first:
                    _buttoned(t, (wall - way * 0.0855, 1.49), (0, high - 1.51), (-way, 0), cloth)
                    _buttoned(t, (wall - way * 0.1, 1.47), (-way * 0.39, 0), (0, 0.6), cloth)
                    for s in (-1, 1):
                        t.box(
                            (wall - way * 0.08, wall - way * 0.119),
                            (s * 0.62, s * 0.98),
                            (high - 0.2, high + 0.008),
                            LACE,
                        )
                        t.box(
                            (wall - way * 0.08, wall - way * 0.42),
                            (s * 0.5, s * 0.58),
                            (1.6, 1.68),
                            cloth.shaded(0.8),
                            0.02,
                        )
                else:
                    for z in (1.62, 1.79):
                        t.box(
                            (wall - way * 0.085, wall - way * 0.0862),
                            (-1.04, 1.04),
                            (z - 0.004, z + 0.004),
                            GAP,
                        )
                    for x in (0.2, 0.3, 0.4):
                        a = wall - way * x
                        t.box((a - 0.005, a + 0.005), (-1.04, 1.04), (1.469, 1.4712), GAP)
            if first:
                with t.fine(), t.both_sides():
                    for u in (c + way * 0.44, c + way * 0.755):
                        _curtain(t, u)


def _buttoned(
    t: Train, foot: tuple[float, float], up: tuple[float, float], out: tuple[float, float], cloth: Paint
) -> None:  # fmt: skip
    """Upholstery drawn in with buttons, bulging `out` between them, across a carriage: from its foot (x, z) by `up`."""
    n = 16
    m = 2 * round(math.hypot(*up) / 0.26)
    start, rise, way = (Vector((a, 0, b)) for a, b in (foot, up, out))

    def bulge(i: int, j: int) -> float:
        u, v = i / 2, j / 2
        return abs(math.sin(math.pi * (u + v) / 2) * math.sin(math.pi * (u - v) / 2)) ** 0.6

    def at(i: int, j: int) -> Vector:
        return (
            start + rise * (j / m) + way * 0.03 * bulge(i, j) + Vector((0, -1.03 + 2.06 * i / n, 0))
        )

    for i in range(n):
        for j in range(m):
            four = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            tints = tuple(0.6 + 0.5 * bulge(*k) for k in four)
            corners = [at(*k) for k in four]
            if normal(corners).dot(way) < 0:
                corners, tints = corners[::-1], tints[::-1]
            t.face(corners, cloth._replace(tints=tints))


def _curtain(t: Train, u: float) -> None:
    """A curtain gathered at a window's edge."""
    folds = [(u - 0.036 + 0.012 * i, 1.062 - 0.012 * (i % 2)) for i in range(7)]
    for (a, y0), (b, y1) in pairwise(folds):
        t.face(
            [(a, y0, 2.02), (b, y1, 2.02), (b, y1, 2.67), (a, y0, 2.67)],
            CURTAIN.shaded(1.1 if y0 > y1 else 0.85),
            (0, 1, 0),
        )


# Who and what rides in it


def riders(t: Train) -> None:
    """The passengers at the windows: gentlemen with their papers and ladies in bonnets in the first class, country folk, a
    soldier and children at the doors in the second."""
    navy, wine, moss = (
        Paint((52, 58, 84), "matte"),
        Paint((112, 44, 40), "matte"),
        Paint((70, 74, 62), "matte"),
    )
    tan, black, lilac = (
        Paint((128, 104, 70), "matte"),
        Paint((44, 42, 46), "matte"),
        Paint((150, 130, 158), "matte"),
    )
    cream, sky = Paint((222, 208, 184), "matte"), Paint((112, 140, 172), "matte")
    grey = Paint((140, 138, 134), "matte")
    farmer = Look(tan, "cap", Paint((96, 78, 58), "matte"), skin=RUDDY, hair=BROWN_HAIR, beard=True)
    granny = Look(
        grey, "bonnet", Paint((60, 56, 60), "matte"), hair=GREY_HAIR, lady=True, shawl=wine
    )
    reader = Look(black, "top", skin=FAIR, hair=DARK_HAIR)
    lady = Look(lilac, "bonnet", cream, Paint((150, 90, 140), "matte"), hair=BROWN_HAIR, lady=True)
    belle = Look(
        sky, "bonnet", STRAW, Paint((60, 90, 140), "matte"), hair=FAIR_HAIR, lady=True, shawl=cream
    )
    banker = Look(
        navy, "top", Paint((112, 106, 100), "matte"), skin=RUDDY, hair=GREY_HAIR, beard=True
    )
    soldier = Look(SCARLET, "cap", navy, skin=TANNED, hair=DARK_HAIR, laced=True)
    clerk = Look(moss, "top", SILK_HAT, skin=FAIR, hair=FAIR_HAIR)
    widow = Look(black, "bonnet", black, Paint((90, 86, 90), "matte"), hair=GREY_HAIR, lady=True)
    boy = Look(navy, "cap", navy, skin=FAIR, hair=FAIR_HAIR)
    girl = Look(cream, "straw", STRAW, wine, hair=BROWN_HAIR, lady=True)
    seats = {
        -1: (farmer, granny, reader, lady, belle, banker, None, soldier),
        1: (widow, clerk, None, belle, lady, reader, None, farmer),
    }
    gazes = (62, 24, 0, 48, 70, 35, 0, 58)
    for s, row in seats.items():
        for i, look in enumerate(row):
            if look is None:
                continue
            c, way = COMPARTMENTS[i // 2], 1 if i % 2 == 0 else -1
            reading = look is reader
            hands = ((0.34, -0.17, 0.34), (0.34, 0.17, 0.34)) if reading else None
            gaze = 0.0 if reading else s * way * gazes[i if s < 0 else 7 - i]
            with t.moved(c - way * 0.645, s * 0.805, 1.47, 0.0 if way > 0 else 180.0):
                person(t, look, hands=hands, gaze=gaze, nod=16.0 if reading else 4.0)
                if reading:
                    newspaper(t, i)
    for s, k, look, size in (
        (-1, 0, girl, 0.665),
        (-1, 3, boy, 0.69),
        (1, 1, girl, 0.66),
        (1, 2, boy, 0.7),
    ):
        with t.moved(COMPARTMENTS[k] + 0.03, s * 0.86, 1.165 + LEG * size, 90.0 * s + 14):
            person(
                t, look, hands=((0.25, -0.15, 0.33), (0.25, 0.15, 0.33)), gaze=-14, nod=6, size=size
            )


def _strap(t: Train, x: float, deep: float, high: float, paint: Paint, wide: float = 0.032) -> None:
    """A leather strap round a trunk that stands about the origin, with its buckle on top."""
    line = [
        (x, -deep / 2 - 0.003, 0.01),
        (x, -deep / 2 - 0.003, high + 0.003),
        (x, deep / 2 + 0.003, high + 0.003),
        (x, deep / 2 + 0.003, 0.01),
    ]
    t.bar(line, wide, 0.006, paint, (0, 1, 1))
    with t.fine():
        y = -deep / 2 - 0.007
        buckle, hole = rect(-0.022, 0.022, -0.017, 0.017), rect(-0.013, 0.013, -0.009, 0.009)
        with t.moved(x, y, high * 0.68):
            t.sheet("side", buckle, (-0.004, 0.0), BRASS, [hole])


def trunk(t: Train, long: float, deep: float, high: float, hide: Paint, kind: str = "flat") -> None:
    """A piece of luggage about the origin: a "flat" leather trunk with a row of nails round its lid, a "domed" one with
    wooden slats and iron corners, or a small "box"."""
    a, b = long / 2, deep / 2
    dark, rng = hide.shaded(0.58), random.Random(int(1000 * long * deep * high) + sum(hide.rgb))
    lid = 0.74 * high
    with t.tinted(patches(0.13, 0.22, rng.uniform(0, 50))):
        if kind == "domed":
            t.box((-a, a), (-b, b), (0.012, lid), hide, 0.008)
            bow = [
                (b * math.cos(w), lid + (high - lid) * math.sin(w))
                for w in (math.pi * i / 8 for i in range(9))
            ]
            t.sheet("front", bow, (-a, a), hide.shaded(1.08))
        else:
            t.box((-a, a), (-b, b), (0.012 if kind == "flat" else 0.0, lid), hide, 0.01)
            t.box(
                (-a - 0.004, a + 0.004),
                (-b - 0.004, b + 0.004),
                (lid + 0.004, high),
                hide.shaded(1.1),
                0.014,
            )
    t.box((-a + 0.004, a - 0.004), (-b + 0.004, b - 0.004), (lid - 0.002, lid + 0.006), GAP)
    if kind == "domed":
        for y, z in ((0.62 * b, high * 0.955), (0.0, high + 0.004), (-0.62 * b, high * 0.955)):
            t.box((-a, a), (y - 0.018, y + 0.018), (z - 0.012, z + 0.004), WORN.shaded(0.9), 0.003)
        for x in (-0.62 * a, 0.62 * a):
            line = [
                (x, -b - 0.003, 0.01),
                (x, -b - 0.003, lid),
                (x, -0.72 * b, high * 0.94),
                (x, 0, high + 0.006),
                (x, 0.72 * b, high * 0.94),
                (x, b + 0.003, lid),
                (x, b + 0.003, 0.01),
            ]
            t.bar(line, 0.03, 0.005, DARK_IRON, (0, 0.6, 1))
    elif kind == "flat":
        for x in (-0.44 * a, 0.44 * a):
            _strap(t, x, deep, high, dark)
    with t.fine():
        t.box((-0.026, 0.026), (-b - 0.012, -b - 0.002), (lid - 0.045, lid + 0.022), BRASS)
        t.box((-0.004, 0.004), (-b - 0.0135, -b - 0.011), (lid - 0.028, lid - 0.012), GAP)
        for s in (-1, 1):
            x = s * (a + 0.004)
            grip = [
                (x, -0.06, 0.52 * high),
                (x + s * 0.024, -0.045, 0.5 * high),
                (x + s * 0.024, 0.045, 0.5 * high),
                (x, 0.06, 0.52 * high),
            ]
            t.pipe(grip, 0.0085, dark, 5, 0)
            for y in (-1, 1):
                for low, up in ((0.0, 0.05), (lid - 0.04, lid)) if kind != "box" else ():
                    t.box(
                        (s * (a - 0.045), s * (a + 0.003)),
                        (y * (b - 0.045), y * (b + 0.003)),
                        (low + 0.01, up + 0.01),
                        BRASS.shaded(0.8),
                    )
        if kind == "flat":
            for y in (-1, 1):
                for p in spaced((-a + 0.03, 0), (a - 0.03, 0), 0.06):
                    t.turned(
                        (p.x, y * (b + 0.004), lid + 0.022),
                        (p.x, y * 9, lid + 0.022),
                        [(0, 0.007), (0.004, 0.0)],
                        BRASS,
                        4,
                        caps=False,
                    )


def hat_box(t: Train, r: float, high: float, hide: Paint) -> None:
    """A round box with a rim to its lid and a strap over it to carry it by."""
    lid = high - 0.07
    side = [
        (0.0, r - 0.006),
        (0.004, r),
        (lid, r),
        (lid, r + 0.008),
        (lid + 0.004, r + 0.011),
        (high - 0.008, r + 0.011),
        (high, r + 0.003),
        (high, 0.0),
    ]
    with t.tinted(patches(0.12, 0.2, 100 * r + high)):
        t.turned((0, 0, 0), (0, 0, 1), side, hide, 20, caps=False)
    dark = hide.shaded(0.5)
    with t.fine():
        t.turned(
            (0, 0, lid - 0.003),
            (0, 0, 1),
            [(0, r + 0.0015), (0.006, r + 0.0115)],
            dark,
            20,
            caps=False,
        )
        line = [
            (0, -r - 0.012, 0.02),
            (0, -r - 0.013, high),
            (0, -0.07, high + 0.004),
            (0, -0.045, high + 0.05),
            (0, 0.045, high + 0.05),
            (0, 0.07, high + 0.004),
            (0, r + 0.013, high),
            (0, r + 0.012, 0.02),
        ]
        t.bar(line, 0.026, 0.006, dark, (0, 0.7, 1))
        with t.moved(0, -r - 0.0165, 0.1):
            t.sheet(
                "side",
                rect(-0.02, 0.02, -0.016, 0.016),
                (-0.004, 0),
                BRASS,
                [rect(-0.011, 0.011, -0.008, 0.008)],
            )


def carpet_bag(
    t: Train, long: float, deep: float, high: float, ground: Paint, figure: Paint
) -> None:
    """A bag made of carpet, with a pattern woven in, closed by a brass frame."""
    rows = []
    for z, wide, reach in (
        (0.0, 0.9, 0.94),
        (0.12, 1.0, 1.0),
        (0.45, 0.98, 1.0),
        (0.75, 0.66, 0.96),
        (0.93, 0.22, 0.9),
        (1.0, 0.12, 0.88),
    ):
        rows.append(
            [
                (x * reach * long / 2, y * wide * deep / 2, z * high)
                for x, y in rect(-1, 1, -1, 1, 0.45, 2)
            ]
        )
    start = len(t.faces)
    t.loft(rows, ground)
    t.faces[start:] = [
        (p, figure if i % 5 in (1, 3) else paint, fine)
        for i, (p, paint, fine) in enumerate(t.faces[start:])
    ]
    t.box((-0.44 * long, 0.44 * long), (-0.014, 0.014), (high - 0.004, high + 0.014), BRASS, 0.004)
    with t.fine():
        for y in (-0.018, 0.018):
            grip = [
                (-0.09, y, high),
                (-0.075, y * 1.4, high + 0.075),
                (0.075, y * 1.4, high + 0.075),
                (0.09, y, high),
            ]
            t.pipe(grip, 0.008, LEATHER.shaded(0.55), 6, 0.05)
        t.ball((0, -0.012, high + 0.018), 0.013, BRASS, 7)


def hamper(t: Train, long: float, deep: float, high: float) -> None:
    """A wicker hamper, its lid held by two pegs."""
    a, b, lid = long / 2, deep / 2, 0.78 * high
    cane = Paint((190, 148, 88), "matte")

    def weave(p: Vector) -> float:
        i, j = round((p.x + p.y) / 0.05), round(p.z / 0.04)
        return 0.78 + 0.34 * ((i + j) % 2)

    with t.tinted(weave):
        for side, at, reach in (("right", -b, a), ("left", b, a), ("front", a, b), ("back", -a, b)):
            t.wall(side, at, (-reach, reach), (0.0, lid), cane, step=(0.05, 0.04))
        t.wall("top", high, (-a, a), (-b, b), cane.shaded(1.08), step=(0.05, 0.05))
    for z in (0.012, lid, high - 0.012):
        ring = [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
        t.pipe(ring, 0.0115, cane.shaded(0.8), 5, 0, closed=True)
    t.box((-a, a), (-b, b), (lid, high - 0.002), cane.shaded(0.86))
    with t.fine():
        for x in (-0.5 * a, 0.5 * a):
            t.tube((x, -b - 0.004, lid + 0.03), (x, -b - 0.03, lid + 0.01), 0.008, WORN, 6)
            t.bar(
                [(x, -b - 0.012, lid - 0.02), (x, -b - 0.016, lid + 0.04)],
                0.02,
                0.004,
                LEATHER.shaded(0.6),
                (0, 1, 0),
            )


def luggage(t: Train, deck: float) -> None:
    """What is on the roof, piece by piece where the old drawing had it, and roped down."""
    tan, dark, buff = Paint((156, 106, 64)), Paint((96, 60, 42)), Paint((170, 130, 86))
    red, green, brown = Paint((112, 46, 44)), Paint((72, 84, 72)), Paint((134, 84, 50))
    lay = t.moved
    with lay(-1.28, -0.3, deck, 2):
        trunk(t, 0.475, 0.41, 0.258, green)
    with lay(-0.768, -0.3, deck, -3):
        trunk(t, 0.475, 0.372, 0.259, buff)
    with lay(-0.76, -0.3, deck + 0.262, 9):
        trunk(t, 0.32, 0.25, 0.137, tan, "box")
    with lay(-0.262, -0.3, deck):
        hat_box(t, 0.186, 0.246, tan)
    with lay(0.256, -0.3, deck, 2):
        trunk(t, 0.475, 0.376, 0.313, brown, "domed")
    with lay(0.27, -0.285, deck + 0.318, -14):
        carpet_bag(t, 0.34, 0.2, 0.2, Paint((72, 92, 82), "matte"), Paint((148, 62, 56), "matte"))
    with lay(0.768, -0.32, deck):
        hat_box(t, 0.186, 0.259, brown)
    with lay(1.279, -0.3, deck, -2):
        trunk(t, 0.475, 0.398, 0.238, red)
    with lay(-1.27, 0.31, deck, 4):
        hamper(t, 0.5, 0.36, 0.25)
    with lay(-0.768, 0.33, deck, 2):
        trunk(t, 0.475, 0.391, 0.234, dark)
    with lay(-0.256, 0.3, deck, -2):
        trunk(t, 0.475, 0.398, 0.217, red)
    with lay(0.256, 0.32, deck):
        hat_box(t, 0.188, 0.301, red)
    with lay(0.768, 0.33, deck, 3):
        trunk(t, 0.475, 0.383, 0.197, dark, "domed")
    with lay(1.279, 0.31, deck, -2):
        trunk(t, 0.475, 0.413, 0.265, red, "domed")
    with lay(1.27, 0.3, deck + 0.27, 12):
        trunk(t, 0.32, 0.25, 0.137, dark, "box")
    with t.fine():
        for x, y in ((-0.24, 0.24), (-0.2, 0.36)):
            stick = [(x - 0.42, y, deck + 0.236), (x + 0.38, y + 0.05, deck + 0.24)]
            t.tube(*stick, 0.012, DARK_TEAK, 7)
        t.pipe(
            [
                (0.18, 0.41, deck + 0.24),
                (0.235, 0.413, deck + 0.24),
                (0.25, 0.44, deck + 0.24),
                (0.22, 0.455, deck + 0.24),
            ],
            0.011,
            DARK_TEAK,
            7,
        )
        cloth = [(0.0, 0.014), (0.1, 0.03), (0.42, 0.034), (0.6, 0.02), (0.64, 0.008)]
        t.turned((-0.6, 0.235, deck + 0.262), (0.2, 0.25, deck + 0.262), cloth, SILK_HAT, 9)


# The mail van

BAYS = (-3.531, -2.118, -0.706, 0.706, 2.118, 3.531)
VAN_LIGHTS = (1.98, 2.585)
VAN_WINDOWS = (-2.8245, -1.412, 1.412, 2.8245)
DOOR, DOORWAY = 0.547, (1.238, 2.664)
PLANKS = [FLOOR + (VAN_TOP - FLOOR) * i / 6 for i in range(7)]


def _planked(
    t: Train,
    u: tuple[float, float],
    hole: tuple[float, float, float, float] | None,
    seed: int,
    top: int = 6,
) -> None:
    """Broad boards one over another with a groove between them, painted, round an opening."""
    rng, y = random.Random(seed), WIDE_AT[0]
    for low, high in list(pairwise(PLANKS))[:top]:
        paint = PURPLE.varied(rng, 0.09)
        holes = [hole] if hole else []
        with t.tinted(patches(0.4, 0.1, rng.uniform(0, 60))):
            t.wall("left", y, u, (low + 0.006, high - 0.006), paint, holes, (0.34, 0.13))
        for z, lip in ((low, low + 0.006), (high, high - 0.006)):
            runs = [u]
            if hole and hole[2] < (z + lip) / 2 < hole[3]:
                runs = [(u[0], hole[0]), (hole[1], u[1])]
            for a, b in runs:
                t.face(
                    [(a, y, lip), (b, y, lip), (b, y - 0.007, z), (a, y - 0.007, z)],
                    paint.shaded(0.42),
                    (0, 1, 0),
                )


def van_sides(t: Train) -> None:
    """Purple boards between pillars, with gilt lines and four barred windows, and the doorway in the middle."""
    WIDE_AT[0] = WIDE
    with t.bent(turned_under), t.both_sides():
        for k, (a, b) in enumerate(pairwise(BAYS)):
            if k == 2:
                _planked(t, (a, b), (-DOOR, DOOR, *DOORWAY), 90)
                continue
            c = VAN_WINDOWS[k - (k > 2)]
            glass = (c - 0.223, c + 0.223)
            frame = (
                glass[0] - FRAME,
                glass[1] + FRAME,
                VAN_LIGHTS[0] - FRAME,
                VAN_LIGHTS[1] + FRAME,
            )
            _planked(t, (a, b), frame, 90 + k)
            section = [(-FRAME, 0.0), (-0.055, 0.014), (-0.014, 0.014), (0.0, 0.004), (0.0, -0.028)]
            t.moulding("left", WIDE, _loop(glass, VAN_LIGHTS, 0, 0), section, GILT)
            y = WIDE - 0.024
            (g0, g1), (z0, z1) = glass, VAN_LIGHTS
            t.face([(g0, y, z0), (g1, y, z0), (g1, y, z1), (g0, y, z1)], WINDOW, (0, 1, 0))
            with t.fine():
                for z in (2.13, 2.28, 2.43):
                    t.tube((g0, y - 0.03, z), (g1, y - 0.03, z), 0.0065, BRASS, 6)
            t.moulding(
                "left",
                WIDE,
                [(a + 0.03, 1.854), (b - 0.03, 1.854)],
                half_round(0.05, 0.013, 4),
                GILT,
                closed=False,
            )
        for a, b in pairwise(BAYS):
            t.moulding(
                "left",
                WIDE,
                [(a + 0.03, 2.7325), (b - 0.03, 2.7325)],
                half_round(0.051, 0.013, 4),
                GILT,
                closed=False,
            )
        dark = PURPLE.shaded(0.66)
        for x in BAYS[1:-1]:
            line = [(x, z) for z in (*BENDS, 2.76)]
            t.moulding(
                "left",
                WIDE,
                line,
                [(-0.04, 0.0), (-0.033, 0.019), (0.033, 0.019), (0.04, 0.0)],
                dark,
                closed=False,
            )
            t.bolts([(x, WIDE + 0.019, z) for z in (1.3, 1.76, 2.2, 2.65)], (0, 1, 0), dark, 0.013)
        sill = [(-0.047, -0.03), (-0.047, 0.014), (0.034, 0.014), (0.047, 0.0)]
        t.moulding(
            "left", WIDE, [(-HALF, 1.199), (HALF, 1.199)], sill, PURPLE.shaded(0.62), closed=False
        )
        cornice = [(-0.018, 0.0), (-0.014, 0.012), (0.004, 0.016), (0.018, 0.03)]
        t.moulding("left", WIDE, [(-HALF, 2.776), (HALF, 2.776)], cornice, dark, closed=False)
        for way in (-1, 1):
            post = [(way * (HALF - 0.018), WIDE - 0.018, z) for z in (1.152, *BENDS, VAN_TOP)]
            t.bar(post, 0.056, 0.056, dark, (1, 0, 0))
        _doorway(t)
        _letter_box(t, 1.412)
        _post_horn(t, 2.8245)
        _catcher(t)


def _doorway(t: Train) -> None:
    """The opening's lining, the edge of its sliding door, a worn brass sill and the grab rails beside it."""
    dark = PURPLE.shaded(0.6)
    lining = [(-0.05, 0.0), (-0.044, 0.012), (0.0, 0.012), (0.004, 0.006), (0.004, -0.075)]
    t.moulding("left", WIDE, _cut(_loop((-DOOR, DOOR), DOORWAY, 0, 0), 0.12), lining, dark)
    t.box(
        (DOOR - 0.1, DOOR + 0.02),
        (WIDE - 0.115, WIDE - 0.078),
        (DOORWAY[0], DOORWAY[1]),
        PURPLE.shaded(0.9),
        0.004,
    )
    t.box(
        (-DOOR, DOOR),
        (WIDE - 0.09, WIDE + 0.021),
        (DOORWAY[0] - 0.014, DOORWAY[0] + 0.01),
        BRASS.shaded(0.86),
        0.004,
    )
    for x in (-0.625, 0.625):
        rail = [(x, WIDE, 1.42), (x, WIDE + 0.055, 1.44), (x, WIDE + 0.055, 2.1), (x, WIDE, 2.12)]
        t.pipe(rail, 0.0135, BRASS, 7, 0)
        with t.fine():
            for z in (1.42, 2.12):
                t.turned(
                    (x, WIDE, z), (x, 9, z), [(0, 0.028), (0.008, 0.026), (0.012, 0.014)], BRASS, 10
                )
    with t.fine():
        t.turned(
            (DOOR - 0.05, WIDE - 0.08, 1.88),
            (DOOR - 0.05, 9, 1.88),
            [(0, 0.028), (0.006, 0.026), (0.0062, 0.014)],
            BRASS,
            12,
        )


def _letter_box(t: Train, c: float) -> None:
    """The brass box let into the side for letters posted late, its slot under a lip."""
    low, high, y = 1.483, 1.642, WIDE
    t.box((c - 0.187, c + 0.187), (y - 0.01, y + 0.018), (low, high), BRASS, 0.007)
    t.box((c - 0.14, c + 0.14), (y + 0.012, y + 0.0195), (1.519, 1.553), GAP)
    t.box((c - 0.15, c + 0.15), (y + 0.01, y + 0.032), (1.553, 1.565), BRASS, 0.003)
    with t.fine():
        for a in (-0.17, 0.17):
            for z in (low + 0.018, high - 0.018):
                t.turned(
                    (c + a, y + 0.018, z),
                    (c + a, 9, z),
                    [(0, 0.009), (0.003, 0.0075)],
                    BRASS.shaded(0.7),
                    8,
                )
        t.box((c - 0.06, c + 0.03), (y + 0.0, y + 0.034), (1.526, 1.529), CHALK)


def _post_horn(t: Train, c: float) -> None:
    """The gilt post horn that marks the mail, with its cords and tassels."""
    z, r = 1.565, 0.105
    turns = [math.radians(90 - 360 * i / 24) for i in range(25)]
    line = [
        (-0.31, 0.135),
        (-0.2, 0.128),
        (-0.1, 0.117),
        *((r * math.cos(a), 0.01 + r * math.sin(a)) for a in turns),
    ]
    line += [(0.09, 0.118), (0.17, 0.122), (0.235, 0.128), (0.285, 0.136), (0.32, 0.142)]
    widths = [
        0.03,
        0.017,
        0.02,
        *(0.024 + 0.012 * i / 24 for i in range(25)),
        0.042,
        0.056,
        0.08,
        0.125,
        0.175,
    ]
    for colour, (du, dv), lift in (
        (GILT, (0, 0), 0.004),
        (PURPLE.shaded(0.35), (0.012, -0.012), 0.002),
    ):
        band = ribbon([(c + a + du, z + b + dv) for a, b in line], widths)
        n = len(line)
        for i in range(n - 1):
            corners = [band[i], band[i + 1], band[2 * n - 2 - i], band[2 * n - 1 - i]]
            t.face([(a, WIDE + lift, b) for a, b in corners], colour, (0, 1, 0))
    with t.fine():
        for a, b, low in ((-0.16, -0.045, -0.13), (0.12, 0.045, -0.155)):
            cord = curved([(c + a, z + 0.115), (c + (a + b) / 2, z - 0.05), (c + b, z + low)], 6)
            t.lining("left", WIDE, cord, 0.008, GILT, closed=False, lift=0.0055)
            tuft = [
                (c + b - 0.008, z + low),
                (c + b + 0.008, z + low),
                (c + b + 0.02, z + low - 0.055),
                (c + b - 0.02, z + low - 0.055),
            ]
            t.face([(u, WIDE + 0.0055, v) for u, v in tuft], GILT, (0, 1, 0))


def _catcher(t: Train) -> None:
    """The rope net on its iron frame that catches bags beside the line at speed, folded up against the side."""
    x0, x1, z0, z1 = -3.416, -2.811, 1.27, 1.81

    def out(z: float) -> float:
        return WIDE + 0.03 + 0.055 * (z - z0) / (z1 - z0)

    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    t.pipe([(x, out(z), z) for x, z in corners], 0.014, DARK_IRON, 8, 0.06, closed=True)
    step = 0.118
    for k in range(-5, 11):
        for lean in (1, -1):
            ends = []
            for z in (z0, z1):
                x = x0 + k * step + (z - z0 if lean > 0 else z1 - z)
                if x < x0:
                    z, x = (
                        (z0 + (x0 - (x0 + k * step)), x0)
                        if lean > 0
                        else (z1 - (x0 - (x0 + k * step)), x0)
                    )
                if x > x1:
                    z, x = (
                        (z0 + (x1 - (x0 + k * step)), x1)
                        if lean > 0
                        else (z1 - (x1 - (x0 + k * step)), x1)
                    )
                ends.append((x, z))
            (a, za), (b, zb) = ends
            if abs(za - zb) < 0.05 or not (z0 - 0.001 <= min(za, zb) and max(za, zb) <= z1 + 0.001):
                continue
            rope = []
            for i in range(5):
                x, z = a + (b - a) * i / 4, za + (zb - za) * i / 4
                sag = math.sin(math.pi * (x - x0) / (x1 - x0)) * math.sin(
                    math.pi * (z - z0) / (z1 - z0)
                )
                rope.append((x, out(z) + 0.035 * max(0.0, sag) + 0.003 * lean, z))
            t.pipe(rope, 0.0062, ROPE, 4, 0)
    for x in (x0 + 0.12, x1 - 0.12):
        t.box((x - 0.03, x + 0.03), (WIDE, WIDE + 0.01), (z0 - 0.055, z0 + 0.03), DARK_IRON, 0.003)
        t.tube((x - 0.035, WIDE + 0.03, z0), (x + 0.035, WIDE + 0.03, z0), 0.021, DARK_IRON, 9)
        t.bolts([(x, WIDE + 0.01, z0 - 0.036)], (0, 1, 0), IRONWORK, 0.011)
    x = (x0 + x1) / 2
    t.box((x - 0.018, x + 0.018), (WIDE, WIDE + 0.1), (z1 - 0.006, z1 + 0.02), DARK_IRON, 0.003)
    with t.fine():
        arm = curved(
            [
                (x1 + 0.02, WIDE + 0.03, z0),
                (x1 + 0.075, WIDE + 0.045, z0 + 0.06),
                (x1 + 0.09, WIDE + 0.05, z0 + 0.36),
            ],
            4,
        )
        t.pipe(arm, 0.011, DARK_IRON, 7, 0)
        t.ball(arm[-1], 0.02, DARK_TEAK, 8)


def van_ends(t: Train) -> None:
    """The planked ends under the roof's bow, with a gilt line along their top and irons to climb by."""
    WIDE_AT[0] = 0.0
    dark = PURPLE.shaded(0.66)
    for way in (-1, 1):
        with t.bent(turned_under), _across_the_end(t, way):
            _planked(t, (-1.1, 1.1), None, 97 + way)
            _gable(t, VAN_TOP, VAN_RISE, VAN_TOP - 0.006, PURPLE, dark)
            t.moulding(
                "left",
                0.0,
                [(-1.08, 2.7325), (1.08, 2.7325)],
                half_round(0.051, 0.013, 4),
                GILT,
                closed=False,
            )
            sill = [(-0.047, -0.03), (-0.047, 0.014), (0.034, 0.014), (0.047, 0.0)]
            t.moulding(
                "left",
                0.0,
                [(-1.109, 1.199), (1.109, 1.199)],
                sill,
                PURPLE.shaded(0.62),
                closed=False,
            )
            for u in (-0.36, 0.36):
                line = [(u, z) for z in (1.245, 2.7)]
                t.moulding(
                    "left",
                    0.0,
                    line,
                    [(-0.036, 0.0), (-0.03, 0.017), (0.03, 0.017), (0.036, 0.0)],
                    dark,
                    closed=False,
                )
                t.bolts(
                    [(u, 0.017, z) for z in (1.3, 1.62, 1.94, 2.26, 2.58)], (0, 1, 0), dark, 0.013
                )


def sorting(t: Train) -> None:
    """Inside the doorways, back to back, the frames the clerks sort letters into on the way, the desks before them and
    sacks waiting on the sill; at the other windows a clerk, a guard in scarlet and parcels."""
    wood, back = Paint((98, 62, 42)), Paint((40, 30, 27), "matte")
    t.box((-3.49, 3.49), (-1.05, 1.05), (1.15, 1.165), INSIDE.shaded(0.6))
    papers = [
        Paint(c, "matte")
        for c in ((248, 242, 226), (236, 222, 190), (222, 196, 160), (240, 200, 196))
    ]
    rng = random.Random(4)
    x0, x1, z0, z1, front, deep = -0.94, 0.94, 1.5, 2.34, 0.82, 0.2
    columns, rows = 8, 4
    for s in (-1, 1):
        t.box((x0, x1), (s * (front - deep), s * (front - deep + 0.012)), (z0, z1 + 0.16), back)
        for i in range(columns + 1):
            x = x0 + (x1 - x0) * i / columns
            t.box((x - 0.007, x + 0.007), (s * (front - deep), s * front), (z0, z1), wood)
        for j in range(rows + 1):
            z = z0 + (z1 - z0) * j / rows
            t.box(
                (x0, x1),
                (s * (front - deep), s * (front + 0.004)),
                (z - 0.007, z + 0.007),
                wood.shaded(1.15),
            )
        t.box((x0, x1), (s * (front - 0.02), s * front), (z1, z1 + 0.16), wood)
        t.box(
            (x0, x1),
            (s * (front - deep), s * (front + 0.05)),
            (z0 - 0.045, z0 - 0.007),
            wood.shaded(1.3),
            0.006,
        )
        t.box((x0, x1), (s * (front - deep), s * front), (1.165, z0 - 0.045), wood.shaded(0.6))
        cell = (x1 - x0) / columns, (z1 - z0) / rows
        for i in range(columns):
            for j in range(rows):
                if rng.random() < 0.08:
                    continue
                x, z = x0 + cell[0] * (i + 0.5), z0 + cell[1] * j + 0.008
                for k in range(3):
                    wide, tall = rng.uniform(0.12, 0.17), rng.uniform(0.09, 0.145)
                    with (
                        t.moved(
                            x + rng.uniform(-0.02, 0.02),
                            s * (front - 0.03 - 0.045 * k),
                            z,
                            s * rng.uniform(-9, 9),
                        ),
                        t.moved(0, 0, 0, s * rng.uniform(4, 15), "X"),
                    ):
                        letter = papers[int(rng.random() * 4)]
                        if k:
                            with t.fine():
                                t.box((-wide / 2, wide / 2), (-0.008, 0.008), (0, tall), letter)
                            continue
                        t.box((-wide / 2, wide / 2), (-0.01, 0.01), (0, tall), letter)
                        with t.fine():
                            if rng.random() < 0.45:
                                seal = Paint((168, 40, 36))
                                t.turned(
                                    (0, s * 0.01, tall * 0.55),
                                    (0, s * 9, tall * 0.55),
                                    [(0, 0.011), (0.003, 0.008)],
                                    seal,
                                    7,
                                )
                            else:
                                for line in (0.38, 0.55, 0.72):
                                    t.box(
                                        (-wide * 0.3, wide * (0.3 if line > 0.5 else 0.1)),
                                        (s * 0.01, s * 0.0105),
                                        (tall * line - 0.003, tall * line + 0.003),
                                        INK.shaded(1.8),
                                    )
        for x, tie, seed in ((-0.27, SCARLET, 3), (0.2, PURPLE.shaded(1.2), 8)):
            with (
                t.moved(x, s * 0.965, DOORWAY[0] + 0.21, 7 * s * (1 if x < 0 else -2)),
                t.moved(0, 0, 0, -90, "Y"),
                t.moved(0, 0, 0, 90, "X"),
            ):
                mail_bag(t, 0.42, 0.4, 0.23, SACKCLOTH.shaded(0.96), tie, seed)

        guard = Look(SCARLET, "top", SILK_HAT, skin=RUDDY, hair=GREY_HAIR, beard=True, laced=True)
        sorter = Look(Paint((70, 74, 62), "matte"), "", skin=FAIR, hair=DARK_HAIR)
        for x, look, turn, gaze in ((1.5, guard, 180, 52), (-1.5, sorter, 0, -40)):
            with t.moved(x, s * 0.8, 1.44, turn):
                person(t, look, hands=((0.3, -0.12, 0.33), (0.3, 0.1, 0.36)), gaze=-s * gaze, nod=8)
                with t.fine():
                    t.box((0.3, 0.315), (-0.09, 0.09), (0.34, 0.46), papers[0])
        with t.fine():
            for x, size, paint in (
                (-3.02, 0.22, 0),
                (-2.72, 0.17, 1),
                (2.62, 0.2, 1),
                (2.93, 0.26, 2),
                (2.86, 0.14, 0),
            ):
                low = 1.78 if size != 0.14 else 2.0
                wrap = Paint(((176, 138, 92), (206, 188, 150), (150, 112, 78))[paint], "matte")
                t.box(
                    (x - size / 2, x + size / 2),
                    (s * 0.7, s * 0.98),
                    (low, low + 0.85 * size),
                    wrap,
                    0.006,
                )
                t.box(
                    (x - 0.006, x + 0.006),
                    (s * 0.697, s * 0.983),
                    (low - 0.002, low + 0.85 * size + 0.003),
                    ROPE,
                )
                t.box(
                    (x - size / 2 - 0.003, x + size / 2 + 0.003),
                    (s * 0.834, s * 0.846),
                    (low - 0.002, low + 0.85 * size + 0.003),
                    ROPE,
                )
        for x in (-2.82, 2.82):
            t.box((x - 0.55, x + 0.55), (s * 0.6, s * 1.06), (1.745, 1.78), wood.shaded(1.2))


def mail_bag(
    t: Train,
    long: float,
    wide: float,
    high: float,
    cloth: Paint,
    tie: Paint,
    seed: int,
    words: str = "",
) -> None:
    """A sack of letters lying about the origin, its neck drawn together ahead with a cord that a label hangs on, and
    maybe words stencilled on its back."""
    shape = [
        (0.0, 0.7, 0.5),
        (0.025, 0.86, 0.78),
        (0.1, 0.97, 0.95),
        (0.3, 1.0, 1.0),
        (0.55, 0.97, 0.97),
        (0.72, 0.84, 0.86),
    ]
    shape += [
        (0.82, 0.58, 0.64),
        (0.875, 0.27, 0.36),
        (0.905, 0.21, 0.29),
        (0.95, 0.33, 0.4),
        (1.0, 0.42, 0.44),
    ]
    n = 14

    def at(k: int, i: int) -> Vector:
        along, w, h = shape[k]
        turn = math.tau * i / n
        c, s = math.cos(turn), math.sin(turn)
        y = wide / 2 * w * math.copysign(abs(c) ** 0.75, c)
        z = high / 2 * h * math.copysign(abs(s) ** (0.85 if s > 0 else 0.6), s)
        spot = Vector((along * 2.2, c * 1.3, s * 1.3)) + Vector((3.1 * seed, 1.7 * seed, seed))
        lump = (
            1.0 + 0.09 * noise.noise(spot) + (0.13 * math.cos(math.pi * i) if along > 0.75 else 0.0)
        )
        return Vector(((along - 0.5) * long, y * lump, high * (0.5 - 0.16 * (1 - h)) + z * lump))

    rings = [[at(k, i) for i in range(n)] for k in range(len(shape))]
    with t.tinted(patches(0.14, 0.16, seed)):
        t.loft(rings, cloth)
    knot = rings[8]
    middle = sum(knot, Vector()) / n
    t.pipe([middle + (p - middle) * 1.16 for p in knot[::2]], 0.013, tie, 5, 0, closed=True)
    with t.fine():
        a = middle + Vector((0.0, -0.1 * wide, 0.16 * high))
        t.pipe(
            [a, a + Vector((0.03, -0.05, -0.02)), a + Vector((0.02, -0.09, -0.06))], 0.005, tie, 5
        )
        b = a + Vector((0.02, -0.1, -0.055))
        t.box(
            (b.x - 0.03, b.x + 0.03), (b.y - 0.003, b.y + 0.003), (b.z - 0.045, b.z + 0.005), CHALK
        )
        if words:
            top = [max(p.z for p in ring) for ring in rings]

            def lay(p: Vector) -> Point:
                share = p.x / long + 0.5
                k = next(i for i in range(len(shape) - 1) if shape[i + 1][0] >= share)
                part = (share - shape[k][0]) / (shape[k + 1][0] - shape[k][0])
                w = shape[k][1] + (shape[k + 1][1] - shape[k][1]) * part
                edge = abs(2 * p.y / (wide * w)) ** (1 / 0.75)
                drop = (1.0 - max(0.0, 1.0 - edge**2) ** 0.425) * high / 2
                return p.x, p.y, top[k] + (top[k + 1] - top[k]) * part - drop + 0.006

            with t.bent(lay):
                t.lettering(words, "top", 0.0, (-0.05 * long, 0.0), 0.12, Paint((84, 60, 104), "matte"), "block",
                            0.36, depth=0.0, curves=1)  # fmt: skip


def mail_bags(t: Train, deck: float) -> None:
    """The bags on the roof: eight in two rows and three on top of them."""
    purple, red = Paint((132, 70, 150), "matte"), Paint((186, 64, 56), "matte")
    below = [(x, y) for x in (-1.281, -0.427, 0.427, 1.281) for y in (0.345, -0.345)]
    shades, ties = (0.95, 1.02, 1.03, 0.96, 0.93, 0.97, 0.94, 0.98), (0, 0, 1, 1, 0, 0, 0, 0)
    for i, (x, y) in enumerate(below):
        turn = (4, -5, -3, 6, 5, -2, -6, 3)[i] + (180 if y > 0 else 0)
        with t.moved(x, y, deck, turn):
            mail_bag(
                t,
                0.8,
                0.6,
                0.27,
                SACKCLOTH.shaded(shades[i]),
                red if ties[i] else purple,
                i + 1,
                "" if i == 4 else "MAIL",
            )
    for i, (x, turn) in enumerate(((-0.8, 9), (0.03, -7), (0.84, 5))):
        with t.moved(x, 0.02 * (i - 1), deck + 0.215, turn):
            mail_bag(
                t,
                0.8,
                0.58,
                0.27,
                SACKCLOTH.shaded(0.99 - 0.03 * i),
                purple if i == 1 else red,
                i + 20,
                "MAIL" if i != 1 else "",
            )


# The three of them


def coach(full: bool) -> Train:
    t = Train()
    underframe(t, OAK_FRAME)
    drawgear(t, OAK_FRAME)
    running_gear(t)
    brakes(t)
    footboards(t, ((-3.387, -0.004), (0.004, 3.387)), (-3.05, -1.62, -0.24, 0.24, 1.62, 3.05))
    lowered = ((-1, 0), (-1, 3), (1, 1), (1, 2)) if full else ()
    coach_sides(t, lowered)
    coach_ends(t)
    class_words(t)
    compartments(t)
    roof(t, COACH_TOP, COACH_RISE, 3.0)
    for x in COMPARTMENTS:
        lamp_pot(t, x, COACH_TOP + COACH_RISE)
    deck = rack(t, 1.593, 0.634, COACH_TOP, COACH_RISE, (-0.52, -0.38, -0.24, 0.24, 0.38, 0.52))
    if full:
        riders(t)
        luggage(t, deck)
    t.grime(0.3, 1.0)
    return t


def van() -> Train:
    t = Train()
    underframe(t, PLUM)
    drawgear(t, PLUM)
    running_gear(t)
    brakes(t)
    footboards(t, ((-0.62, 0.62),), (-0.45, 0.45))
    van_sides(t)
    van_ends(t)
    for side, way in (("right", -1), ("left", 1)):
        with t.bent(turned_under):
            t.lettering(
                "MAIL",
                side,
                way * WIDE,
                (-1.412, 1.545),
                0.27,
                GILT,
                "clarendon",
                1.02,
                PURPLE.shaded(0.35),
                0.005,
                curves=3,
            )
            with t.fine():
                t.lettering(
                    "LETTERS",
                    side,
                    way * (WIDE + 0.018),
                    (1.412, 1.6),
                    0.034,
                    INK,
                    "clarendon",
                    0.24,
                    depth=0.002,
                    curves=2,
                )
    sorting(t)
    roof(t, VAN_TOP, VAN_RISE, 8.0)
    for x in (-2.33, 2.33):
        lamp_pot(t, x, VAN_TOP + VAN_RISE)
    deck = rack(t, 1.766, 0.732, VAN_TOP, VAN_RISE, (-0.62, -0.42, -0.22, -0.02, 0.18, 0.38, 0.58))
    mail_bags(t, deck)
    t.grime(0.3, 1.0)
    return t


if __name__ == "__main__":
    all_three = {
        "car_passengers_2": lambda: coach(full=True),
        "car_passengers_2_empty": lambda: coach(full=False),
        "car_mail_2": van,
    }
    for name in REST[1:] or all_three:
        t = all_three[name]()
        t.drop_hidden(20.0)
        t.save(name)
