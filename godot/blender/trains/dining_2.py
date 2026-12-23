"""The dining car of the 1860s: umber below and cream above, tables laid with white cloths and lamps at its wide windows,
and at the back a kitchen behind small ones, its stovepipe through the roof.

Shapes, sizes and colours are the old game's drawing's (`early_carriages.dining_carriage`), and it rides on the frame of
the carriages it runs with (`carriages_2`). Its doors stand in the ends, for people to come from the next carriage while
the train runs. What the drawing left out is what cars of the kind had: panels lined in gilt, plates to step over between
the cars, brass to hold on to, an ice chest under the floor and a table laid for two at every window.
"""

import math
import random
import sys
from itertools import pairwise
from pathlib import Path

from mathutils import Vector

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from carriages_2 import (
    BAYS,
    BENDS,
    BRASS,
    CARPET,
    DARK_IRON,
    GAP,
    GILT,
    HALF,
    INSIDE,
    IRONWORK,
    OAK_FRAME,
    WIDE,
    WIDE_AT,
    WINDOW,
    _across_the_end,
    _drawn_in,
    _gable,
    brakes,
    drawgear,
    footboards,
    lamp_pot,
    roof,
    roof_height,
    running_gear,
    turned_under,
    underframe,
)
from train_kit import REST, Outline, Paint, Train, around, circle, grain, half_round, patches, rect
from train_people import (
    BROWN_HAIR,
    DARK_HAIR,
    FAIR,
    FAIR_HAIR,
    GREY_HAIR,
    LINEN,
    RUDDY,
    STRAW,
    TANNED,
    Look,
    person,
)
from wagon_kit import flatten

UMBER = Paint((106, 57, 33), "gloss")
CREAM = Paint((242, 216, 154), "gloss")
FROSTED = Paint((206, 214, 214), "glass")
PLUSH = Paint((140, 44, 42), "matte")
WALNUT = Paint((92, 58, 38))
CHINA = Paint((244, 242, 236), "gloss")
CRYSTAL = Paint((214, 228, 232), "gloss")
COPPER = Paint((196, 110, 66), "metal")

TOP, RISE = 2.852, 0.288
SILL, WAIST, CORNICE = 1.268, 1.9125, 2.809
PANEL = (1.35, 1.785)
LIGHTS = (2.022, 2.662)
PANE = 0.54
"""Half as wide as the window at a table."""
KITCHEN_LIGHTS = (2.166, 2.662)
MIDDLES = [(a + b) / 2 for a, b in pairwise(BAYS)]
FLOOR, SEAT, TABLE = 1.165, 1.53, 1.87


# Outside


def _panel(
    t: Train,
    u: tuple[float, float],
    v: tuple[float, float],
    y: float,
    paint: Paint,
    dark: Paint,
    line: Paint,
    inset: float = 0.055,
) -> None:
    """A panel let into the wall round it, in a dark frame and lined inside."""
    t.wall(
        "left",
        y - 0.0125,
        (u[0] - 0.02, u[1] + 0.02),
        (v[0] - 0.02, v[1] + 0.02),
        paint,
        step=(0.3, 0.12),
    )
    loop = _upright(u, v)
    with t.faint(paint, 0.5):
        t.moulding(
            "left", y, loop, [(0.0, 0.0), (0.012, 0.004), (0.036, -0.008), (0.044, -0.0125)], dark
        )
    with t.fine():
        t.lining("left", y - 0.0125, _upright(u, v, inset), 0.0075, line, lift=0.0025)


def _upright(u: tuple[float, float], v: tuple[float, float], inset: float = 0.0) -> Outline:
    """An oblong, anticlockwise, its uprights cut to follow a side that turns under."""
    (a, b), (c, d) = (u[0] + inset, u[1] - inset), (v[0] + inset, v[1] - inset)
    cuts = [z for z in BENDS if c < z < d]
    return [
        (a, c),
        (b, c),
        *((b, z) for z in cuts),
        (b, d),
        (a, d),
        *((a, z) for z in reversed(cuts)),
    ]


def _window(
    t: Train,
    c: float,
    half: float,
    lights: tuple[float, float],
    y: float,
    glass: Paint,
    split: bool,
) -> None:
    """A window in a varnished frame that stands a little proud, in two panes where it is `split`."""
    frame = UMBER.shaded(1.12)
    section = [(-0.046, 0.0), (-0.041, 0.013), (-0.012, 0.013), (0.0, 0.004), (0.0, -0.03)]
    loop = [
        (c - half, lights[0]),
        (c + half, lights[0]),
        (c + half, lights[1]),
        (c - half, lights[1]),
    ]
    t.moulding("left", y, loop, section, frame)
    w = y - 0.024
    t.face([(a, w, b) for a, b in loop], glass, (0, 1, 0))
    if split:
        t.box((c - 0.021, c + 0.021), (w - 0.008, y + 0.008), lights, frame, 0.005)
    with t.fine():
        t.box(
            (c - half - 0.05, c + half + 0.05),
            (y - 0.002, y + 0.024),
            (lights[0] - 0.052, lights[0] - 0.036),
            frame.shaded(0.9),
            0.004,
        )
        for a, b in (
            ((c - half + 0.02, c + half - 0.02),)
            if half < 0.2
            else ((c - half + 0.03, c - 0.05), (c + 0.05, c + half - 0.03))
        ):
            t.tube((a, y - 0.05, lights[0] + 0.1), (b, y - 0.05, lights[0] + 0.1), 0.006, BRASS, 6)


def sides(t: Train) -> None:
    """Both sides: umber panels up to the gilt line at the waist, and over it cream round a wide window at every table and two
    small ones at the kitchen."""
    dark = UMBER.shaded(0.66)
    y = WIDE
    with t.bent(turned_under), t.both_sides():
        for k, (a, b) in enumerate(pairwise(BAYS)):
            c = MIDDLES[k]
            panels = [(a + 0.1, b - 0.1)] if k else [(a + 0.1, c - 0.045), (c + 0.045, b - 0.1)]
            with t.tinted(patches(0.5, 0.06, 3.0 * k)):
                t.wall(
                    "left",
                    y,
                    (a, b),
                    (SILL, WAIST),
                    UMBER,
                    [(*p, *PANEL) for p in panels],
                    (0.36, 0.13),
                )
                for p in panels:
                    _panel(t, p, PANEL, y, UMBER.shaded(1.14), dark, GILT)
            windows = (
                [(c, PANE, LIGHTS)]
                if k
                else [(c + s * 0.2826, 0.122, KITCHEN_LIGHTS) for s in (-1, 1)]
            )
            holes = [(m - h - 0.04, m + h + 0.04, z[0] - 0.04, z[1] + 0.04) for m, h, z in windows]
            with t.tinted(patches(0.5, 0.05, 9.0 + k)):
                t.wall("left", y, (a, b), (WAIST, CORNICE), CREAM, holes, (0.36, 0.2))
            for i, (m, h, z) in enumerate(windows):
                _window(t, m, h, z, y, WINDOW if k or i else FROSTED, bool(k))
            with t.fine():
                line = [
                    (a + 0.05, WAIST + 0.052),
                    (b - 0.05, WAIST + 0.052),
                    (b - 0.05, 2.733),
                    (a + 0.05, 2.733),
                ]
                t.lining("left", y, line, 0.0075, UMBER.towards(CREAM, 0.2), lift=0.0015)
        for x in BAYS[1:-1]:
            with t.faint(UMBER):
                t.moulding(
                    "left",
                    y,
                    [(x, z) for z in (*BENDS, WAIST)],
                    half_round(0.04, 0.014, 4),
                    dark,
                    closed=False,
                )
            with t.faint(CREAM):
                t.moulding(
                    "left",
                    y,
                    [(x, WAIST), (x, 2.75)],
                    half_round(0.034, 0.011, 4),
                    CREAM.shaded(0.84),
                    closed=False,
                )
        t.moulding(
            "left",
            y,
            [(-HALF, WAIST), (HALF, WAIST)],
            half_round(0.066, 0.017, 4),
            GILT,
            closed=False,
        )
        t.moulding(
            "left",
            y,
            [(-HALF, 2.773), (HALF, 2.773)],
            half_round(0.05, 0.013, 4),
            GILT,
            closed=False,
        )
        cornice = [(-0.0215, 0.0), (-0.018, 0.012), (0.004, 0.016), (0.0215, 0.03)]
        t.moulding("left", y, [(-HALF, 2.8305), (HALF, 2.8305)], cornice, dark, closed=False)
        sill = [(-0.043, -0.03), (-0.043, 0.016), (0.03, 0.016), (0.045, 0.0)]
        t.moulding("left", y, [(-HALF, 1.225), (HALF, 1.225)], sill, dark, closed=False)
        for way in (-1, 1):
            foot = [(way * (HALF - 0.018), WIDE - 0.018, z) for z in (1.182, *BENDS[1:], WAIST)]
            t.bar(foot, 0.056, 0.056, dark, (1, 0, 0))
            t.bar(
                [(way * (HALF - 0.018), WIDE - 0.018, z) for z in (WAIST, TOP)],
                0.056,
                0.056,
                CREAM.shaded(0.9),
                (1, 0, 0),
            )
        with t.fine():
            _side_brass(t)


def _side_brass(t: Train) -> None:
    """On the left side: grab irons over the steps at each end, and on the kitchen a hatch that coal goes in by."""
    y = WIDE
    for way in (-1, 1):
        x = way * (HALF - 0.15)
        iron = [
            (1.33, 0.0),
            (1.335, 0.045),
            (1.39, 0.062),
            (2.24, 0.062),
            (2.29, 0.045),
            (2.295, 0.0),
        ]
        t.pipe([(x, y + b, a) for a, b in iron], 0.013, BRASS, 6, 0)
        for z in (1.33, 2.295):
            t.turned(
                (x, y, z),
                (x, 9, z),
                [(0, 0.028), (0.008, 0.024), (0.013, 0.01)],
                BRASS,
                8,
                caps=False,
            )
    a, b = MIDDLES[0] + 0.045, BAYS[1] - 0.1
    c, z0, z1 = (a + b) / 2, PANEL[0] + 0.1, PANEL[1] - 0.1
    t.sheet(
        "side",
        rect(c - 0.17, c + 0.17, z0, z1, 0.02, 2),
        (y - 0.014, y - 0.003),
        UMBER.shaded(0.95),
        bevel=0.004,
    )
    for z in (z0 + 0.05, z1 - 0.05):
        t.box((c - 0.2, c - 0.06), (y - 0.006, y + 0.003), (z - 0.013, z + 0.013), BRASS, 0.002)
        t.tube(
            (c - 0.182, y + 0.002, z - 0.026), (c - 0.182, y + 0.002, z + 0.026), 0.009, BRASS, 6
        )
    t.turned(
        (c + 0.12, y - 0.004, (z0 + z1) / 2),
        (c + 0.12, 9, (z0 + z1) / 2),
        [(0, 0.03), (0.006, 0.028), (0.008, 0.01), (0.022, 0.012), (0.03, 0.022), (0.036, 0.0)],
        BRASS,
        10,
    )


def names(t: Train) -> None:
    """What the car is, in gilt on the middle of its sides, between two crests of a crossed knife and fork."""
    middle = sum(PANEL) / 2
    for side, way in (("right", -1), ("left", 1)):
        at = way * (WIDE - 0.0125)
        with t.bent(turned_under), t.fine():
            t.lettering(
                "DINING CAR",
                side,
                at,
                (MIDDLES[2], middle),
                0.165,
                GILT,
                "clarendon",
                0.9,
                UMBER.shaded(0.35),
                0.005,
                curves=3,
            )
            for x in (MIDDLES[1], MIDDLES[3]):
                t.lining(side, at, circle(x, middle, 0.128, 24), 0.014, GILT, lift=0.004)
                t.lining(side, at, circle(x, middle, 0.108, 24), 0.004, GILT, lift=0.003)
                for flip in (-1, 1):
                    for shape in _knife() if flip > 0 else _fork():
                        a = math.radians(38 * flip)
                        turned = [
                            (
                                x + p * math.cos(a) + q * math.sin(a),
                                middle - p * math.sin(a) + q * math.cos(a),
                            )
                            for p, q in shape
                        ]
                        ends = (at, at + way * (0.006 if flip > 0 else 0.004))
                        t.sheet("side", turned, tuple(sorted(ends)), GILT)


def _knife() -> list[Outline]:
    blade = [(-0.009, -0.01), (0.01, -0.01), (0.013, 0.05), (0.006, 0.088), (-0.009, 0.092)]
    return [blade, [(-0.0075, -0.09), (0.0075, -0.09), (0.0085, -0.014), (-0.0085, -0.014)]]


def _fork() -> list[Outline]:
    tines = [
        [(x - 0.0032, 0.04), (x + 0.0032, 0.04), (x + 0.0022, 0.09), (x - 0.0022, 0.09)]
        for x in (-0.0125, 0.0, 0.0125)
    ]
    foot = [
        (-0.0045, 0.0),
        (0.0045, 0.0),
        (0.0155, 0.026),
        (0.0157, 0.042),
        (-0.0157, 0.042),
        (-0.0155, 0.026),
    ]
    return [*tines, foot, [(-0.0085, -0.09), (0.0085, -0.09), (0.0045, 0.001), (-0.0045, 0.001)]]


def ends(t: Train) -> None:
    """Both ends: a door to the next carriage with a plate to step over on and brass either side of it, and irons up to the
    roof at the kitchen's."""
    WIDE_AT[0] = 0.0
    dark = UMBER.shaded(0.66)
    door, tall = 0.26, (1.24, 2.68)
    for way in (-1, 1):
        with t.bent(turned_under), _across_the_end(t, way):
            t.wall(
                "left",
                0.0,
                (-1.1, 1.1),
                (1.182, WAIST),
                UMBER,
                [(-door, door, *tall), *((*sorted((s * 0.42, s * 0.99)), *PANEL) for s in (-1, 1))],
                (0.36, 0.13),
            )
            t.wall(
                "left",
                0.0,
                (-1.1, 1.1),
                (WAIST, CORNICE),
                CREAM,
                [(-door, door, *tall)],
                (0.36, 0.2),
            )
            for s in (-1, 1):
                a, b = sorted((s * 0.42, s * 0.99))
                _panel(t, (a, b), PANEL, 0.0, UMBER.shaded(1.14), dark, GILT)
                for z, wide, proud in ((WAIST, 0.066, 0.017), (2.773, 0.05, 0.013)):
                    ends_ = (
                        sorted((s * (door + 0.04), s * 1.09))
                        if z < 2
                        else (min(0.0, s * 1.09), max(0.0, s * 1.09))
                    )
                    t.moulding(
                        "left",
                        0.0,
                        [(ends_[0], z), (ends_[1], z)],
                        half_round(wide, proud, 4),
                        GILT,
                        closed=False,
                    )
                with t.fine():
                    line = [(a, WAIST + 0.06), (b, WAIST + 0.06), (b, 2.72), (a, 2.72)]
                    t.lining("left", 0.0, line, 0.0075, UMBER.towards(CREAM, 0.2), lift=0.0015)
            _gable(t, TOP, RISE, CORNICE, CREAM, dark)
            sill = [(-0.043, -0.03), (-0.043, 0.016), (0.03, 0.016), (0.045, 0.0)]
            t.moulding("left", 0.0, [(-1.109, 1.225), (1.109, 1.225)], sill, dark, closed=False)
            _end_door(t, door, tall)
        with t.both_sides():
            x = way * HALF
            iron = [
                (1.36, 0.0),
                (1.37, 0.055),
                (1.44, 0.072),
                (2.2, 0.072),
                (2.27, 0.055),
                (2.28, 0.0),
            ]
            t.pipe([(x + way * b, 0.35, a) for a, b in iron], 0.0145, BRASS, 7, 0)
            with t.fine():
                for z in (1.36, 2.28):
                    t.turned(
                        (x, 0.35, z),
                        (way * 9, 0.35, z),
                        [(0, 0.032), (0.009, 0.027), (0.014, 0.012)],
                        BRASS,
                        8,
                        caps=False,
                    )
        _step_over(t, way)
    for z in (1.36, 1.72, 2.08, 2.44, 2.76):
        x = -HALF
        rung = [
            (x + 0.01, -0.68, z),
            (x - 0.075, -0.68, z),
            (x - 0.075, -0.94, z),
            (x + 0.01, -0.94, z),
        ]
        t.pipe(rung, 0.0125, IRONWORK, 6, 0)
        with t.fine():
            for y in (-0.68, -0.94):
                t.turned(
                    (x, y, z),
                    (-9, y, z),
                    [(0, 0.03), (0.01, 0.027), (0.012, 0.012)],
                    IRONWORK,
                    8,
                    caps=False,
                )


def _end_door(t: Train, door: float, tall: tuple[float, float]) -> None:
    """A varnished door in a dark frame, a pane in its upper half and a panel below, with a brass handle and a kicking plate."""
    dark, leaf = UMBER.shaded(0.66), UMBER.shaded(1.2)
    loop = [(-door, tall[0]), (door, tall[0]), (door, tall[1]), (-door, tall[1])]
    t.moulding(
        "left",
        0.0,
        loop,
        [(-0.036, 0.0), (-0.032, 0.018), (0.012, 0.018), (0.03, 0.0), (0.03, -0.022)],
        dark,
    )
    pane = (-0.135, 0.135, 2.02, 2.52)
    y = -0.02
    with t.tinted(grain((0, 0, 1), 0.2, 5)):
        t.wall("left", y, (-door, door), tall, leaf, [pane], (0.09, 0.3))
    frame = [(pane[0], pane[2]), (pane[1], pane[2]), (pane[1], pane[3]), (pane[0], pane[3])]
    t.moulding(
        "left",
        y,
        frame,
        [(-0.024, 0.0), (-0.02, 0.01), (0.0, 0.006), (0.0, -0.02)],
        BRASS.shaded(0.9),
    )
    t.face([(a, y - 0.014, b) for a, b in frame], WINDOW, (0, 1, 0))
    with t.fine():
        lower = [(-0.15, 1.44), (0.15, 1.44), (0.15, 1.88), (-0.15, 1.88)]
        t.moulding(
            "left", y, lower, [(0.0, 0.0), (0.008, 0.008), (0.024, 0.006), (0.03, 0.0)], dark
        )
        t.lining("left", y, [(p.x, p.y) for p in _drawn_in(lower, 0.05)], 0.006, GILT, lift=0.0015)
        t.box((-0.2, 0.2), (y - 0.001, y + 0.004), (1.275, 1.385), BRASS, 0.001)
        for u in (-0.17, 0.0, 0.17):
            t.bolts([(u, y + 0.004, z) for z in (1.29, 1.37)], (0, 1, 0), BRASS.shaded(0.7), 0.006)
        t.box((0.165, 0.2), (y, y + 0.005), (1.84, 1.99), BRASS, 0.002)
        t.turned(
            (0.182, y, 1.935),
            (0.182, 9, 1.935),
            [(0, 0.014), (0.03, 0.01), (0.034, 0.024), (0.05, 0.027), (0.06, 0.018), (0.064, 0)],
            BRASS,
            10,
        )
        t.face(
            [
                (0.182 + a, y + 0.0056, 1.88 + b)
                for a, b in ((-0.004, -0.014), (0.004, -0.014), (0.004, 0.008), (-0.004, 0.008))
            ],
            GAP,
            (0, 1, 0),
        )
        for z in (1.36, 1.95, 2.55):
            t.tube((-0.23, y + 0.008, z), (-0.23, y + 0.008, z + 0.07), 0.01, BRASS, 6)


def _step_over(t: Train, way: int) -> None:
    """The iron plate between two carriages, ribbed and hinged at the door's foot, between two irons to guide the feet."""
    x = way * (HALF + 0.012)
    t.box((x, x + way * 0.225), (-0.27, 0.27), (1.158, 1.17), IRONWORK, 0.003)
    with t.fine():
        for k in range(6):
            y = -0.225 + 0.09 * k
            t.box(
                (x + way * 0.03, x + way * 0.215),
                (y - 0.006, y + 0.006),
                (1.17, 1.1745),
                IRONWORK.shaded(1.25),
            )
        for y in (-0.2, 0.0, 0.2):
            t.tube(
                (x + way * 0.004, y - 0.05, 1.168),
                (x + way * 0.004, y + 0.05, 1.168),
                0.013,
                DARK_IRON,
                7,
            )
        for s in (-1, 1):
            t.pipe(
                [
                    (x + way * 0.02, s * 0.29, 1.16),
                    (x + way * 0.03, s * 0.31, 1.3),
                    (x, s * 0.31, 1.32),
                ],
                0.007,
                IRONWORK,
                5,
                0.01,
            )


def stovepipe(t: Train, x: float) -> None:
    """The kitchen's stovepipe through the roof: a lead apron, two lengths of sheet iron and a cowl, sooty and rusted."""
    iron, z = Paint((82, 76, 73), "iron"), TOP + RISE
    lead = Paint((116, 117, 118), "matte")
    bow = [
        (x + 0.24 * math.cos(a), 0.24 * math.sin(a)) for a in (math.tau * k / 16 for k in range(16))
    ]
    foot = [Vector((u, v, roof_height(u, v, TOP, RISE) + 0.007)) for u, v in bow]
    neck = around((x, 0, z + 0.075), (0, 0, 1), 0.126, 16)
    for a, b, c, d in zip(foot, foot[1:] + foot[:1], neck[1:] + neck[:1], neck, strict=True):
        t.face([a, b, c, d], lead, (a + b) / 2 - Vector((x, 0, z - 0.4)))
    with t.tinted(patches(0.12, 0.24, 6)):
        t.turned(
            (x, 0, z - 0.02),
            (x, 0, 9),
            [
                (0.0, 0.118),
                (0.2, 0.118),
                (0.204, 0.127),
                (0.232, 0.127),
                (0.236, 0.114),
                (0.395, 0.114),
            ],
            iron,
            16,
            caps=False,
        )
        t.turned(
            (x, 0, z + 0.335),
            (x, 0, 9),
            [(0.0, 0.172), (0.022, 0.174), (0.03, 0.166), (0.1, 0.05), (0.108, 0.0)],
            iron.shaded(1.12),
            16,
            caps=False,
        )
    t.turned((x, 0, z + 0.336), (x, 0, -9), [(0.0, 0.17), (0.001, 0.0)], GAP, 16, caps=False)
    with t.fine():
        for p in around((x, 0, z + 0.3), (0, 0, 1), 0.12, 4, 45):
            out = Vector((p.x - x, p.y, 0)).normalized()
            t.bar([p, p + out * 0.035 + Vector((0, 0, 0.05))], 0.022, 0.005, iron.shaded(0.8), out)
        for k, p in enumerate(around((x, 0, z + 0.198), (0, 0, 1), 0.127, 9)):
            t.ball(p, 0.007, iron.shaded(0.7 + 0.1 * (k % 2)), 5)
        for s in (-1, 1):
            t.pipe(
                [
                    (x + 0.02, s * 0.12, z + 0.21),
                    (x + 0.42, s * 0.5, roof_height(x + 0.42, s * 0.5, TOP, RISE) + 0.012),
                ],
                0.006,
                IRONWORK,
                5,
                0,
            )
            t.turned(
                (x + 0.42, s * 0.5, roof_height(x + 0.42, s * 0.5, TOP, RISE)),
                (x + 0.42, s * 0.62, 9),
                [(0, 0.026), (0.012, 0.022)],
                IRONWORK,
                7,
            )
    c = (x + 0.42, 0.0)
    t.turned(
        (*c, z - 0.01),
        (*c, 9),
        [(0, 0.1), (0.045, 0.096), (0.05, 0.07), (0.07, 0.066), (0.08, 0.02), (0.082, 0.0)],
        Paint((150, 148, 142), "metal"),
        12,
        caps=False,
    )


def ice_chest(t: Train) -> None:
    """The chest slung under the floor for ice and meat, zinc-lined oak in iron straps, with a door to each side."""
    oak, x, z = OAK_FRAME.shaded(1.3), (-0.98, 0.42), (0.47, 0.845)
    with t.tinted(grain((1, 0, 0), 0.24, 12)):
        t.box(x, (-0.79, 0.79), z, oak, 0.006)
    with t.both_sides():
        for u in (x[0] + 0.06, -0.28, x[1] - 0.06):
            t.box((u - 0.024, u + 0.024), (0.788, 0.798), (z[0] - 0.006, z[1]), DARK_IRON)
            t.box((u - 0.024, u + 0.024), (0.0, 0.798), (z[0] - 0.01, z[0] - 0.002), DARK_IRON)
        with t.fine():
            for v in (0.565, 0.66, 0.755):
                t.box(x, (0.789, 0.7905), (v - 0.004, v + 0.004), GAP)
            for u in (-0.88, 0.32):
                for v in (0.55, 0.76):
                    t.box(
                        (min(u, u + math.copysign(0.2, -u)), max(u, u + math.copysign(0.2, -u))),
                        (0.79, 0.797),
                        (v - 0.014, v + 0.014),
                        IRONWORK,
                        0.002,
                    )
            for u in (-0.36, -0.2):
                t.pipe(
                    [(u, 0.79, 0.62), (u, 0.822, 0.625), (u, 0.822, 0.69), (u, 0.79, 0.695)],
                    0.007,
                    BRASS,
                    5,
                    0,
                )
        t.bolts(
            [(u, 0.798, v) for u in (x[0] + 0.06, -0.28, x[1] - 0.06) for v in (0.51, 0.8)],
            (0, 1, 0),
            IRONWORK,
            0.012,
        )
    with t.fine():
        t.pipe([(0.1, 0.3, 0.47), (0.1, 0.3, 0.36), (0.14, 0.3, 0.33)], 0.016, IRONWORK, 6, 0.02)


# Inside


def saloon(t: Train) -> None:
    """The floor with its carpet, the wall of the kitchen, and at every window a table laid for two between chairs in red
    plush, with curtains drawn back beside it."""
    t.box((-3.49, 3.49), (-1.05, 1.05), (1.15, FLOOR), INSIDE.shaded(0.6))
    t.box((BAYS[1], 3.48), (-0.31, 0.31), (FLOOR, FLOOR + 0.007), CARPET)
    with t.fine():
        for s in (-1, 1):
            t.box(
                (BAYS[1], 3.48),
                tuple(sorted((s * 0.262, s * 0.284))),
                (FLOOR + 0.007, FLOOR + 0.0085),
                GILT.as_("matte").shaded(0.8),
            )
    t.box((BAYS[1] - 0.02, BAYS[1] + 0.02), (-1.07, 1.07), (1.16, 2.86), WALNUT)
    for k, c in enumerate(MIDDLES[1:]):
        for s in (-1, 1):
            table(t, c, s, 2 * k + (s > 0))
            for way in (-1, 1):
                chair(t, c + way * 0.468, s, way)
                with t.fine():
                    _drape(t, c + way * (PANE - 0.045), s)


def chair(t: Train, x: float, s: int, way: int) -> None:
    """A seat for two in buttoned plush with a walnut rail along its back; `way` is the way its back lies."""
    y = tuple(sorted((s * 0.36, s * 1.03)))
    t.box((x - 0.2, x + 0.2), y, (SEAT - 0.1, SEAT), PLUSH, 0.03)
    back = x + way * 0.165
    t.box((back - 0.04, back + 0.04), y, (SEAT - 0.02, SEAT + 0.55), PLUSH.shaded(0.94), 0.025)
    t.box((back - 0.03, back + 0.03), y, (SEAT + 0.535, SEAT + 0.58), WALNUT, 0.012)
    with t.fine():
        t.box(
            (x - 0.17, x + 0.17),
            (y[0] + 0.02, y[1] - 0.02),
            (FLOOR, SEAT - 0.1),
            WALNUT.shaded(0.7),
        )
        for v in (0.18, 0.36):
            for u in (0.2, 0.4, 0.6, 0.8):
                p = (back - way * 0.04, y[0] + (y[1] - y[0]) * u, SEAT + v)
                t.turned(
                    p,
                    (p[0] - way, p[1], p[2]),
                    [(-0.002, 0.014), (0.004, 0.009)],
                    PLUSH.shaded(0.55),
                    5,
                )


def _drape(t: Train, x: float, s: int) -> None:
    """A curtain at a window's edge, gathered and tied back."""
    cloth, y = Paint((158, 60, 48), "matte"), s * 1.062
    at = lambda i, z, wide: (x + wide * (i / 6 - 0.5), y - s * 0.016 * (i % 2), z)
    for z0, z1, w0, w1 in ((2.02, 2.25, 0.1, 0.05), (2.25, 2.67, 0.05, 0.12)):
        for i in range(6):
            t.face(
                [at(i, z0, w0), at(i + 1, z0, w0), at(i + 1, z1, w1), at(i, z1, w1)],
                cloth.shaded(1.1 if i % 2 else 0.8),
                (0, s, 0),
            )
    t.box(
        (x - 0.03, x + 0.03),
        tuple(sorted((y - s * 0.022, y + s * 0.005))),
        (2.235, 2.265),
        GILT.as_("matte"),
    )


def table(t: Train, x: float, s: int, kind: int) -> None:
    """A table with a white cloth to over its edges: places laid for two and for two more, a lamp under a pink shade, a bottle
    and a glass, and something different on each."""
    y0, y1 = s * 0.34, s * 1.045
    t.box((x - 0.285, x + 0.285), tuple(sorted((y0, y1))), (TABLE - 0.24, TABLE), LINEN, 0.012)
    lamp = (x, s * 0.5)
    t.turned(
        (*lamp, TABLE + 0.2),
        (*lamp, 9),
        [(0, 0.098), (0.004, 0.1), (0.1, 0.055), (0.104, 0.05)],
        Paint((240, 178, 150), "gloss"),
        12,
        caps=False,
    )
    rng = random.Random(kind * 7 + 1)
    with t.fine():
        t.turned(
            (*lamp, TABLE),
            (*lamp, 9),
            [
                (0, 0.055),
                (0.01, 0.052),
                (0.02, 0.018),
                (0.08, 0.012),
                (0.1, 0.034),
                (0.14, 0.034),
                (0.15, 0.012),
                (0.2, 0.012),
            ],
            BRASS,
            9,
            caps=False,
        )
        t.turned(
            (*lamp, TABLE + 0.299),
            (*lamp, 9),
            [(0, 0.05), (0.002, 0.02), (0.05, 0.018), (0.052, 0.0)],
            CRYSTAL,
            8,
            caps=False,
        )
        for u in (-1, 1):
            for v, served in ((0.8, True), (0.55, False)):
                p = (x + u * 0.165, s * v)
                t.turned(
                    (*p, TABLE),
                    (*p, 9),
                    [
                        (0, 0.055),
                        (0.004, 0.06),
                        (0.014, 0.105),
                        (0.017, 0.104),
                        (0.009, 0.068),
                        (0.008, 0.0),
                    ],
                    CHINA,
                    12,
                    caps=False,
                )
                t.turned(
                    (*p, TABLE + 0.0168),
                    (*p, 9),
                    [(0.0, 0.1), (0.0008, 0.094)],
                    Paint((70, 92, 140)),
                    12,
                    caps=False,
                )
                if served:
                    _served(t, p, kind + (u > 0), rng)
                else:
                    fold = Vector((*p, TABLE + 0.01))
                    for a in range(4):
                        b, d = math.radians(90 * a), math.radians(90 * a + 90)
                        t.face(
                            [
                                fold + Vector((0.05 * math.cos(b), 0.05 * math.sin(b), 0)),
                                fold + Vector((0.05 * math.cos(d), 0.05 * math.sin(d), 0)),
                                fold + Vector((0, 0, 0.1)),
                            ],
                            LINEN.shaded(0.94 if a % 2 else 1.03),
                        )
                for side in (-1, 1):
                    q = p[1] + side * 0.125
                    t.box(
                        tuple(sorted((p[0] - 0.07 * u, p[0] + 0.07 * u))),
                        (q - 0.0055, q + 0.0055),
                        (TABLE, TABLE + 0.004),
                        Paint((206, 208, 212), "metal"),
                    )
                g = (x + u * 0.055, s * (v + 0.09))
                t.turned(
                    (*g, TABLE),
                    (*g, 9),
                    [
                        (0, 0.028),
                        (0.003, 0.026),
                        (0.008, 0.006),
                        (0.055, 0.006),
                        (0.075, 0.028),
                        (0.12, 0.031),
                    ],
                    CRYSTAL,
                    8,
                    caps=False,
                )
                t.turned(
                    (*g, TABLE + 0.1),
                    (*g, 9),
                    [(0, 0.028), (0.001, 0.0)],
                    Paint((128, 24, 40), "gloss"),
                    8,
                    caps=False,
                )
        green = Paint((40, 66, 44), "gloss")
        b = (x - 0.02, s * 0.71)
        t.turned(
            (*b, TABLE),
            (*b, 9),
            [(0, 0.036), (0.006, 0.04), (0.16, 0.04), (0.2, 0.016), (0.28, 0.0145), (0.283, 0.0)],
            green,
            9,
            caps=False,
        )
        t.turned(
            (*b, TABLE + 0.05),
            (*b, 9),
            [(0, 0.0408), (0.075, 0.0408)],
            CHINA.shaded(0.9),
            9,
            caps=False,
        )
        _middle(t, (x, s * 0.42), kind)


def _served(t: Train, p: tuple[float, float], kind: int, rng: random.Random) -> None:
    """What is on a plate: a chop with peas, a fish, a roast with potatoes or a pudding."""
    z = TABLE + 0.012
    if kind % 4 == 0:
        t.turned(
            (p[0], p[1], z),
            (*p, 9),
            [(0, 0.044), (0.02, 0.04), (0.026, 0.0)],
            Paint((142, 82, 50), "gloss"),
            8,
            caps=False,
        )
        for _ in range(7):
            t.ball(
                (
                    p[0] + 0.045 + rng.uniform(-0.02, 0.02),
                    p[1] + rng.uniform(-0.035, 0.035),
                    z + 0.006,
                ),
                0.009,
                Paint((104, 152, 62)),
                5,
            )
    elif kind % 4 == 1:
        body = [
            (-0.07, 0.0),
            (-0.03, -0.024),
            (0.03, -0.02),
            (0.055, -0.006),
            (0.078, -0.022),
            (0.078, 0.022),
            (0.055, 0.006),
            (0.03, 0.02),
            (-0.03, 0.024),
        ]
        t.sheet(
            "top",
            [(p[0] + a, p[1] + b) for a, b in body],
            (z, z + 0.018),
            Paint((214, 176, 120), "gloss"),
            bevel=0.006,
        )
        t.ball((p[0], p[1] + 0.045, z + 0.004), 0.017, Paint((244, 220, 90), "gloss"), 6)
    elif kind % 4 == 2:
        for k in range(3):
            t.box(
                (p[0] - 0.045 + 0.024 * k, p[0] - 0.026 + 0.024 * k),
                (p[1] - 0.034, p[1] + 0.03),
                (z, z + 0.022 - 0.003 * k),
                Paint((150, 74, 60), "gloss"),
                0.004,
            )
        for a in (0.4, 1.5, 2.6):
            t.ball(
                (p[0] + 0.05 * math.cos(a) + 0.02, p[1] + 0.05 * math.sin(a), z + 0.008),
                0.018,
                Paint((232, 206, 132), "gloss"),
                6,
            )
    else:
        t.turned(
            (p[0], p[1], z),
            (*p, 9),
            [(0, 0.05), (0.012, 0.052), (0.045, 0.034), (0.052, 0.0)],
            Paint((108, 60, 42), "gloss"),
            9,
            caps=False,
        )
        t.turned(
            (p[0], p[1], z + 0.04),
            (*p, 9),
            [(0, 0.036), (0.012, 0.024), (0.016, 0.0)],
            CHINA,
            8,
            caps=False,
        )


def _middle(t: Train, p: tuple[float, float], kind: int) -> None:
    """What stands by the lamp: flowers in a glass, rolls in a basket or a silver dish under its cover."""
    z = TABLE
    q = (p[0] - 0.17 if kind % 2 else p[0] + 0.17, p[1])
    if kind % 3 == 0:
        t.turned(
            (*q, z),
            (*q, 9),
            [(0, 0.03), (0.02, 0.032), (0.07, 0.018), (0.11, 0.026)],
            CRYSTAL,
            8,
            caps=False,
        )
        for k, tone in enumerate(
            ((226, 96, 116), (248, 236, 214), (236, 180, 76), (214, 70, 84), (244, 226, 236))
        ):
            a = 1.26 * k
            tip = (
                q[0] + 0.042 * math.cos(a),
                q[1] + 0.042 * math.sin(a),
                z + 0.16 + 0.018 * (k % 2),
            )
            t.pipe([(*q, z + 0.09), tip], 0.0035, Paint((74, 120, 58)), 3, 0)
            t.ball(tip, 0.024, Paint(tone, "matte"), 6, 0.7)
    elif kind % 3 == 1:
        t.turned(
            (*q, z),
            (*q, 9),
            [(0, 0.06), (0.03, 0.075), (0.036, 0.075), (0.036, 0.068), (0.012, 0.05)],
            STRAW.shaded(0.75),
            10,
            caps=False,
        )
        for a in (0.3, 2.3, 4.4):
            t.ball(
                (q[0] + 0.03 * math.cos(a), q[1] + 0.03 * math.sin(a), z + 0.036),
                0.031,
                Paint((206, 146, 80), "matte"),
                7,
                0.75,
            )
    else:
        silver = Paint((214, 216, 220), "metal")
        t.turned(
            (*q, z),
            (*q, 9),
            [
                (0, 0.085),
                (0.006, 0.09),
                (0.01, 0.078),
                (0.04, 0.072),
                (0.07, 0.045),
                (0.082, 0.012),
                (0.09, 0.014),
                (0.1, 0.0),
            ],
            silver,
            12,
            caps=False,
        )


def guests(t: Train) -> None:
    """Who is dining: gentlemen with their hats off, ladies in their bonnets, an officer, and the cook at the kitchen window
    for a breath of air."""
    coat = lambda *c: Paint(c, "matte")
    navy, wine, moss, tan, black = (
        coat(52, 58, 84),
        coat(112, 44, 40),
        coat(70, 74, 62),
        coat(128, 104, 70),
        coat(44, 42, 46),
    )
    lilac, sky, rose, grey = (
        coat(150, 130, 158),
        coat(112, 140, 172),
        coat(196, 128, 132),
        coat(140, 138, 134),
    )
    banker = Look(black, skin=RUDDY, hair=GREY_HAIR, beard=True)
    wife = Look(wine, "bonnet", coat(222, 208, 184), hair=GREY_HAIR, lady=True)
    clerk = Look(moss, skin=FAIR, hair=FAIR_HAIR)
    lady = Look(
        lilac, "bonnet", coat(222, 208, 184), coat(150, 90, 140), hair=BROWN_HAIR, lady=True
    )
    officer = Look(coat(176, 48, 40), skin=TANNED, hair=DARK_HAIR, beard=True, laced=True)
    belle = Look(sky, "bonnet", STRAW, coat(60, 90, 140), hair=FAIR_HAIR, lady=True)
    squire = Look(tan, skin=RUDDY, hair=BROWN_HAIR)
    aunt = Look(grey, "bonnet", coat(60, 56, 60), hair=GREY_HAIR, lady=True, shawl=rose)
    poet = Look(navy, skin=FAIR, hair=DARK_HAIR)
    seats = {
        -1: ((banker, wife), (clerk, lady), (officer, belle), (squire, aunt)),
        1: ((poet, belle), (banker, officer), (lady, squire), (wife, clerk)),
    }
    lift = TABLE - SEAT
    held = (
        ((0.36, -0.12, lift + 0.035), (0.36, 0.12, lift + 0.035)),
        ((0.3, -0.1, lift + 0.2), (0.36, 0.14, lift + 0.03)),
        ((0.38, -0.05, lift + 0.03), (0.34, 0.16, lift + 0.03)),
        ((0.35, -0.15, lift + 0.03), (0.27, 0.07, lift + 0.22)),
    )
    for s, tables in seats.items():
        for k, pair in enumerate(tables):
            for i, look in enumerate(pair):
                way = 1 if i == 0 else -1
                with t.moved(
                    MIDDLES[k + 1] - way * 0.503, s * 0.79, SEAT, 0.0 if way > 0 else 180.0
                ):
                    outward = s * way * (26 if (k + i) % 3 == 1 else 6)
                    person(
                        t,
                        look,
                        hands=held[(2 * k + i + (s > 0)) % 4],
                        gaze=outward,
                        nod=14.0 if (k + i) % 2 else 5.0,
                    )
    white = Paint((244, 240, 230), "matte")
    cook = Look(white, "cap", white, skin=RUDDY, hair=DARK_HAIR, beard=True)
    for s in (-1, 1):
        with t.moved(MIDDLES[0] + 0.2826, s * 0.83, 1.7, 90.0 * s):
            person(t, cook, hands=((0.16, -0.13, 0.42), (0.16, 0.13, 0.42)), gaze=-18 * s, nod=8)


def galley(t: Train) -> None:
    """What shows of the kitchen: the range with its pots, and copper pans along the wall."""
    x = MIDDLES[0]
    t.box((x - 0.62, x + 0.1), (-0.3, 0.3), (FLOOR, 1.98), Paint((44, 43, 45), "iron"), 0.01)
    with t.fine():
        for u, v, r in ((-0.42, -0.1, 0.12), (-0.12, 0.1, 0.1)):
            t.turned(
                (x + u, v, 1.98),
                (x + u, v, 9),
                [(0, r), (0.16, r), (0.165, 0.9 * r), (0.19, 0.03), (0.21, 0.02), (0.215, 0)],
                COPPER,
                11,
                caps=False,
            )
        for s in (-1, 1):
            for k in range(4):
                u = x + 0.12 + 0.14 * k
                t.turned(
                    (u, s * 0.36, 2.34),
                    (u, s * 9, 2.34),
                    [(0, 0.06), (0.03, 0.056), (0.031, 0.0)],
                    COPPER,
                    10,
                    caps=False,
                )
                t.box(
                    (u - 0.008, u + 0.008),
                    tuple(sorted((s * 0.362, s * 0.37))),
                    (2.4, 2.52),
                    COPPER.shaded(0.8),
                )


def dining_car() -> Train:
    t = Train()
    underframe(t, OAK_FRAME)
    drawgear(t, OAK_FRAME)
    running_gear(t)
    brakes(t)
    corners = ((-3.42, -2.74), (2.74, 3.42))
    footboards(t, corners, (-3.24, -2.92, 2.92, 3.24))
    ice_chest(t)
    sides(t)
    names(t)
    ends(t)
    saloon(t)
    galley(t)
    guests(t)
    roof(t, TOP, RISE, 5.0)
    for x in MIDDLES[1:]:
        lamp_pot(t, x, TOP + RISE)
    stovepipe(t, MIDDLES[0])
    t.grime(0.3, 1.0)
    return t


if __name__ == "__main__":
    t = dining_car()
    if "quick" not in REST[1:]:
        flatten(t)
        t.drop_hidden(20.0)
    t.save("car_dining_2")
