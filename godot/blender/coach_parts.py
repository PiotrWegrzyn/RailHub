"""What passenger coaches from the 1870s on are built of: sides with windows cut through them, doors, roofs, gangways,
bogies, seats and the people on them, in metres and at their true length."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from car_parts import (
    BLACK,
    CAST,
    IRONWORK,
    RUBBER,
    SOOTY,
    Era,
    coupling,
    disc_wheels,
    grab,
    laminated,
    written,
)
from engine_parts import WINDOW
from train_kit import Paint, Train, grain, patches

BRASS = Paint((196, 156, 74), "metal")
CHROME = Paint((190, 192, 194), "metal")
SKINS = tuple(
    Paint(c, "matte") for c in ((226, 186, 152), (214, 168, 132), (184, 136, 100), (232, 196, 166))
)
HAIRS = tuple(
    Paint(c, "matte")
    for c in ((44, 34, 28), (92, 62, 40), (150, 118, 74), (132, 128, 122), (62, 44, 32))
)
COATS = {
    3: ((56, 60, 72), (92, 58, 48), (60, 74, 62), (120, 52, 52), (96, 88, 116), (74, 66, 58)),
    4: ((70, 74, 86), (128, 76, 58), (64, 92, 104), (150, 118, 82), (112, 56, 62), (88, 92, 76)),
    5: ((92, 98, 108), (140, 60, 56), (76, 104, 88), (170, 146, 104), (72, 84, 122), (188, 176, 158)),
    6: ((62, 100, 148), (196, 84, 62), (226, 206, 160), (92, 128, 92), (150, 92, 132), (214, 214, 208)),
    7: ((52, 88, 142), (188, 58, 54), (228, 228, 222), (70, 72, 78), (92, 138, 102), (214, 156, 72)),
}  # fmt: skip


@dataclass(frozen=True)
class Coach:
    """What a coach measures: half its length and width, the foot of its sides, its waist, the top of its windows, its eaves and
    how high its roof rises over them and how squarely it is rounded, where its bogies are and how far apart their axles."""

    era: Era
    half: float
    wide: float
    foot: float
    waist: float
    light: float
    eaves: float
    rise: float
    square: float
    pivots: float
    base: float
    r: float


@dataclass(frozen=True)
class Livery:
    """The paint of a coach: below the waist, between the windows, over them, its roof, its lines and letters and the frames of its
    windows."""

    lower: Paint
    upper: Paint
    top: Paint
    roof: Paint
    line: Paint
    ink: Paint
    frame: Paint
    wood: bool = False


Opening = tuple[str, float, float]
"""What there is along a side: a "light", a "tall" light with a pane over it, a "small" one, a "frosted" one, a "door" or a
"blank" door, and where it begins and ends along the side."""


def oval(
    wide: float, eaves: float, rise: float, square: float, n: int = 18
) -> list[tuple[float, float]]:
    """A coach's roof from its left eave to its right: rounder at 2, squarer over that."""
    line = []
    for k in range(n + 1):
        a = math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        line.append(
            (
                math.copysign(wide * abs(c) ** (2 / square), c),
                eaves + rise * max(0.0, s) ** (2 / square),
            )
        )
    return line


def shell_roof(
    t: Train, c: Coach, paint: Paint, lip: float = 0.03, step: float = 1.3, ribs: bool = False
) -> None:
    """The roof in sheets with a seam over each joint, and a gutter along its eaves."""
    line = oval(c.wide + lip, c.eaves, c.rise, c.square)
    n = max(2, round(2 * c.half / step))
    cuts = [-c.half - 0.02 + (2 * c.half + 0.04) * k / n for k in range(n + 1)]
    with t.tinted(patches(0.7, 0.1, 4.0)):
        for a, b in pairwise(cuts):
            for (y0, z0), (y1, z1) in pairwise(line):
                t.face(
                    [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)],
                    paint,
                    (0, (y0 + y1) / 2, (z0 + z1) / 2 - c.eaves + 0.3),
                )
    for u in cuts[1:-1]:
        half = 0.02 if not ribs else 0.035
        up = [(y * 1.008, z + 0.012) for y, z in line]
        for (p, q), (pu, qu) in zip(pairwise(line), pairwise(up), strict=True):
            out = (0, p[0] + q[0], (p[1] + q[1]) / 2 - c.eaves + 0.3)
            t.face(
                [(u - half, *pu), (u + half, *pu), (u + half, *qu), (u - half, *qu)],
                paint.shaded(0.94),
                out,
            )
    with t.both_sides():
        t.box(
            (-c.half - 0.02, c.half + 0.02),
            (c.wide - 0.01, c.wide + lip + 0.025),
            (c.eaves - 0.03, c.eaves + 0.012),
            paint.shaded(0.8),
            0.006,
        )
    for w in (-1, 1):
        u = w * (c.half + 0.02)
        for (y0, z0), (y1, z1) in pairwise(line):
            t.face(
                [(u, y0, c.eaves - 0.02), (u, y1, c.eaves - 0.02), (u, y1, z1), (u, y0, z0)],
                paint.shaded(0.86),
                (w, 0, 0),
            )


def clerestory(
    t: Train, c: Coach, paint: Paint, half: float, tall: float = 0.34, wide: float = 0.52
) -> None:
    """The raised deck along the middle of an older coach's roof, with a row of small lights down each side of it."""
    foot = c.eaves + c.rise - 0.1
    top = oval(wide + 0.05, foot + tall, 0.12, 2.0, 8)
    with t.both_sides():
        t.wall(
            "left", wide, (-half, half), (foot, foot + tall), Paint((120, 74, 42)), (), (1.2, 0.5)
        )
        n = round(2 * half / 0.56)
        for k in range(n):
            u = -half + 2 * half * (k + 0.5) / n
            if k % 4 == 3:
                continue
            t.box(
                (u - 0.2, u + 0.2),
                (wide, wide + 0.006),
                (foot + 0.12, foot + tall - 0.06),
                Paint((206, 178, 112), "glass"),
            )
            t.box(
                (u - 0.22, u + 0.22),
                (wide, wide + 0.012),
                (foot + 0.095, foot + 0.12),
                Paint((92, 54, 32)),
            )
    for (y0, z0), (y1, z1) in pairwise(top):
        t.face(
            [
                (-half - 0.06, y0, z0),
                (half + 0.06, y0, z0),
                (half + 0.06, y1, z1),
                (-half - 0.06, y1, z1),
            ],
            paint,
            (0, y0 + y1, 1),
        )
    for w in (-1, 1):
        t.box(
            tuple(sorted((w * half, w * (half - 0.03)))),
            (-wide, wide),
            (foot, foot + tall + 0.1),
            paint.shaded(0.86),
        )


def windows_of(openings: Sequence[Opening], c: Coach) -> list[tuple[float, float, float, float]]:
    """The holes in a side for all that has glass in it."""
    holes = []
    for kind, a, b in openings:
        if kind == "blank":
            continue
        if kind == "door":
            m = (a + b) / 2
            holes.append((m - 0.23, m + 0.23, c.waist + 0.06, c.light))
        elif kind == "frosted":
            holes.append((a, b, c.waist + 0.28 * (c.light - c.waist), c.light))
        else:
            holes.append((a, b, c.waist + 0.03, c.light))
    return holes


def sides(
    t: Train,
    c: Coach,
    p: Livery,
    openings: Sequence[Opening],
    panels: bool = False,
    seed: float = 2.0,
) -> None:
    """Both sides: bands of paint, windows cut through them in their frames, doors with their hinges and handles, and on wooden
    coaches beading round every panel."""
    holes = windows_of(openings, c)
    at = c.wide
    tint = grain((0, 0, 1), 0.24, seed) if p.wood else patches(0.8, 0.06, seed)
    with t.both_sides():
        with t.tinted(tint):
            fine = (0.34, 0.24) if p.wood else (1.1, 0.5)
            t.wall("left", at, (-c.half, c.half), (c.foot, c.waist), p.lower, (), fine)
            t.wall("left", at, (-c.half, c.half), (c.waist, c.light + 0.06), p.upper, holes, fine)
            t.wall("left", at, (-c.half, c.half), (c.light + 0.06, c.eaves), p.top, (), fine)
        for (u0, u1, v0, v1), (kind, _, _) in zip(
            holes, [o for o in openings if o[0] != "blank"], strict=True
        ):
            pane = Paint((214, 220, 214), "glass") if kind == "frosted" else WINDOW
            t.face(
                [
                    (u0, at - 0.035, v0),
                    (u1, at - 0.035, v0),
                    (u1, at - 0.035, v1),
                    (u0, at - 0.035, v1),
                ],
                pane,
                (0, 1, 0),
            )
            rim, out = 0.035, 0.012
            for x, z in (
                ((u0 - rim, u1 + rim), (v0 - rim, v0)),
                ((u0 - rim, u1 + rim), (v1, v1 + rim)),
                ((u0 - rim, u0), (v0, v1)),
                ((u1, u1 + rim), (v0, v1)),
            ):
                t.box(x, (at - 0.04, at + out), z, p.frame, 0.005)
            if kind == "tall":
                v = v1 - 0.27 * (v1 - v0)
                t.box((u0, u1), (at - 0.04, at + 0.004), (v - 0.02, v + 0.02), p.frame)
                if u1 - u0 > 0.9:
                    m = (u0 + u1) / 2
                    t.box((m - 0.014, m + 0.014), (at - 0.04, at + 0.002), (v, v1), p.frame)
        for kind, a, b in openings:
            if kind not in ("door", "blank"):
                continue
            for u in (a, b):
                t.box(
                    (u - 0.007, u + 0.007),
                    (at - 0.002, at + 0.003),
                    (c.foot + 0.02, c.eaves - 0.12),
                    SOOTY,
                )
            with t.fine():
                for v in (c.foot + 0.25, c.waist + 0.02, c.light - 0.02):
                    t.box(
                        (a - 0.03, a + 0.03),
                        (at, at + 0.022),
                        (v - 0.035, v + 0.035),
                        p.frame,
                        0.004,
                    )
                t.tube(
                    (b - 0.09, at, c.waist - 0.14),
                    (b - 0.09, at + 0.05, c.waist - 0.14),
                    0.012,
                    BRASS,
                    6,
                )
                t.box(
                    (b - 0.13, b - 0.05),
                    (at + 0.04, at + 0.056),
                    (c.waist - 0.155, c.waist - 0.125),
                    BRASS,
                    0.004,
                )
            grab(
                t,
                (b + 0.1, at, c.waist - 0.42),
                (b + 0.1, at, c.waist + 0.24),
                (0, 1, 0),
                BRASS if p.wood else CHROME,
                0.013,
            )
        if panels:
            beading(t, c, p, openings)


def beading(t: Train, c: Coach, p: Livery, openings: Sequence[Opening]) -> None:
    """The half round mouldings between the panels of a wooden coach."""
    at, thin = c.wide, 0.014
    for v in (c.foot + 0.04, c.waist - 0.02, c.waist - 0.16, c.light + 0.05, c.eaves - 0.05):
        t.box((-c.half, c.half), (at, at + thin), (v - 0.014, v + 0.014), p.line, 0.004)
    marks = sorted({round(u, 3) for _, a, b in openings for u in (a - 0.07, b + 0.07)})
    for u in marks:
        t.box(
            (u - 0.014, u + 0.014), (at, at + thin), (c.foot + 0.04, c.eaves - 0.05), p.line, 0.004
        )


def band(
    t: Train,
    c: Coach,
    z: tuple[float, float],
    paint: Paint,
    x: tuple[float, float] | None = None,
    proud: float = 0.004,
) -> None:
    """A stripe along both sides."""
    a, b = x or (-c.half, c.half)
    with t.both_sides():
        n = max(1, round((b - a) / 3))
        for k in range(n):
            u, v = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            t.face(
                [
                    (u, c.wide + proud, z[0]),
                    (v, c.wide + proud, z[0]),
                    (v, c.wide + proud, z[1]),
                    (u, c.wide + proud, z[1]),
                ],
                paint,
                (0, 1, 0),
            )


def end_walls(t: Train, c: Coach, p: Livery, passage: bool = True, deep: float = 0.32) -> None:
    """The ends under the roof, with bellows round the way through to the next coach."""
    for w in (-1, 1):
        u = w * c.half
        name = "back" if w < 0 else "front"
        for low, high, tone in (
            (c.foot, c.waist, p.lower),
            (c.waist, c.eaves - 0.02, p.upper if p.wood else p.lower),
        ):
            t.wall(name, u, (-c.wide, c.wide), (low, high), tone.shaded(0.92), (), (0.7, 0.5))
        if passage:
            half, top = 0.5, min(c.eaves + 0.3, c.foot + 2.32)
            folds = 5
            ring = [
                (-half, c.foot + 0.12),
                (half, c.foot + 0.12),
                (half, top - 0.16),
                (half - 0.14, top),
                (-half + 0.14, top),
                (-half, top - 0.16),
            ]
            small = [(y * 0.93, z - 0.04 if z > 2 else z + 0.02) for y, z in ring]
            rows = []
            for k in range(folds + 1):
                rows.append([(u + w * deep * k / folds, *q) for q in ring])
                if k < folds:
                    rows.append([(u + w * deep * (k + 0.5) / folds, *q) for q in small])
            t.loft(rows, RUBBER.shaded(1.25))
            t.box(
                tuple(sorted((u + w * deep, u + w * (deep + 0.03)))),
                (-half + 0.06, half - 0.06),
                (c.foot + 0.16, top - 0.1),
                Paint((96, 78, 62)),
            )
        else:
            for y in (-0.72, 0.0, 0.72):
                t.box(
                    tuple(sorted((u, u + w * 0.02))),
                    (y - 0.025, y + 0.025),
                    (c.foot, c.eaves),
                    p.frame,
                    0.004,
                )
        for y in (-c.wide + 0.2, c.wide - 0.2):
            grab(t, (u, y, c.foot + 0.5), (u, y, c.foot + 1.1), (w, 0, 0), p.frame.shaded(1.2))


# Under the floor --------------------------------------------------------------------------------


def coach_bogie(t: Train, x: float, c: Coach, style: str, paint: Paint = BLACK) -> None:
    """A coach's bogie about x: "leaf" springs over its boxes as the older had, "swing" hangers with coils as American ones, or a
    welded "frame" on coils with dampers."""
    r, a = c.r, c.base / 2
    with t.moved(x=x):
        for u in (-a, a):
            disc_wheels(t, u, r, sides=26)
        with t.both_sides():
            y = (0.94, 1.03)
            if style == "leaf":
                outline = [
                    (-a - 0.62, r + 0.12),
                    (-a - 0.24, r + 0.12),
                    (-a - 0.16, r - 0.12),
                    (-a + 0.16, r - 0.12),
                    (-a + 0.3, r + 0.1),
                    (a - 0.3, r + 0.1),
                    (a - 0.16, r - 0.12),
                    (a + 0.16, r - 0.12),
                    (a + 0.24, r + 0.12),
                    (a + 0.62, r + 0.12),
                    (a + 0.62, r + 0.3),
                    (-a - 0.62, r + 0.3),
                ]
                t.sheet("side", outline, y, paint, bevel=0.008)
                for u in (-a, a):
                    laminated(t, u, (1.04, 1.12), r + 0.13, 0.46, 0.06)
            elif style == "swing":
                outline = [
                    (-a - 0.5, r + 0.22),
                    (-a - 0.34, r + 0.02),
                    (-a + 0.34, r + 0.02),
                    (-0.42, r - 0.12),
                    (0.42, r - 0.12),
                    (a - 0.34, r + 0.02),
                    (a + 0.34, r + 0.02),
                    (a + 0.5, r + 0.22),
                    (a + 0.2, r + 0.36),
                    (0.5, r + 0.3),
                    (-0.5, r + 0.3),
                    (-a - 0.2, r + 0.36),
                ]
                t.sheet("side", outline, y, paint, bevel=0.012)
                for u in (-0.3, 0.3):
                    t.turned(
                        (u, 1.08, r - 0.1),
                        (u, 1.08, 3),
                        [(0, 0.12), (0.3, 0.12)],
                        IRONWORK,
                        12,
                        caps=False,
                    )
                    with t.fine():
                        t.turned(
                            (u, 1.08, r - 0.1),
                            (u, 1.08, 3),
                            [
                                (
                                    0.05 * (k // 2) + (0.02 if k % 2 else 0),
                                    0.132 if k % 2 else 0.121,
                                )
                                for k in range(12)
                            ],
                            IRONWORK.shaded(1.25),
                            12,
                            caps=False,
                        )
            else:
                outline = [
                    (-a - 0.42, r + 0.2),
                    (-a - 0.42, r + 0.08),
                    (-a + 0.42, r + 0.08),
                    (-0.4, r - 0.06),
                    (0.4, r - 0.06),
                    (a - 0.42, r + 0.08),
                    (a + 0.42, r + 0.08),
                    (a + 0.42, r + 0.2),
                    (0.6, r + 0.26),
                    (-0.6, r + 0.26),
                ]
                t.sheet("side", outline, y, paint, bevel=0.01)
                for u in (-a - 0.24, -a + 0.24, a - 0.24, a + 0.24):
                    t.turned(
                        (u, 0.99, r - 0.12),
                        (u, 0.99, 3),
                        [(0, 0.085), (0.24, 0.085)],
                        IRONWORK,
                        12,
                        caps=False,
                    )
                for u in (-0.32, 0.32):
                    t.turned(
                        (u, 1.06, r - 0.02),
                        (u, 1.06, 3),
                        [(0, 0.13), (0.42, 0.13)],
                        IRONWORK,
                        12,
                        caps=False,
                    )
                t.tube(
                    (0.7, 1.1, r + 0.2),
                    (1.5 if a > 1.25 else 1.3, 1.1, r + 0.3),
                    0.035,
                    Paint((206, 170, 60)),
                    8,
                )
            for u in (-a, a):
                t.box(
                    (u - 0.13, u + 0.13),
                    (0.96, 1.12),
                    (r - 0.13, r + 0.12),
                    paint.shaded(1.15),
                    0.02,
                )
                t.turned(
                    (u, 1.11, r),
                    (u, 2, r),
                    [(0, 0.1), (0.04, 0.094), (0.05, 0.05), (0.052, 0)],
                    CAST,
                    14,
                    caps=False,
                )
            t.box((-0.24, 0.24), (0.5, 1.02), (r + 0.16, r + 0.32), paint, 0.01)
        t.box((-0.22, 0.22), (-0.8, 0.8), (r + 0.16, c.foot - 0.02), SOOTY)


def under_coach(
    t: Train,
    c: Coach,
    trussed: bool,
    boxes: Sequence[tuple[float, float, int]],
    steel: Paint = BLACK,
) -> None:
    """The sills with their trussing, and what hangs between the bogies: batteries, gas, brakes and coolers, each (from, to, side)."""
    low = c.foot - 0.14
    with t.both_sides():
        t.box(
            (-c.half + 0.04, c.half - 0.04),
            (c.wide - 0.18, c.wide - 0.1),
            (low, c.foot + 0.02),
            steel,
            0.01,
        )
        if trussed:
            a, b = c.pivots - c.base / 2 - 0.75, 0.3 * c.pivots
            y = c.wide - 0.2
            for p, q in (((-a, low), (-b, 0.5)), ((-b, 0.5), (b, 0.5)), ((b, 0.5), (a, low))):
                t.bar([(p[0], y, p[1]), (q[0], y, q[1])], 0.06, 0.05, steel, (0, 0, 1))
            for u in (-b, b):
                t.box((u - 0.03, u + 0.03), (y - 0.03, y + 0.03), (0.5, low), steel)
    t.box((-c.half + 0.1, c.half - 0.1), (-0.5, 0.5), (low + 0.02, c.foot), SOOTY)
    for a, b, s in boxes:
        y = sorted((s * 0.35, s * (c.wide - 0.24)))
        t.box((a, b), tuple(y), (0.44, low + 0.02), steel.shaded(1.12), 0.03)
        with t.fine():
            n = max(1, round((b - a) / 0.6))
            for k in range(n):
                u = a + (b - a) * (k + 0.5) / n
                t.box(
                    (u - 0.22, u + 0.22),
                    tuple(sorted((s * (c.wide - 0.24), s * (c.wide - 0.228)))),
                    (0.5, low - 0.06),
                    steel.shaded(0.8),
                    0.004,
                )
    t.turned(
        (-0.6, -0.62, 0.66),
        (1, -0.62, 0.66),
        [(0, 0), (0, 0.17), (0.04, 0.19), (0.8, 0.19), (0.84, 0.17), (0.84, 0)],
        steel.shaded(1.1),
        16,
        caps=False,
    )


def buffers_and_hooks(t: Train, c: Coach) -> None:
    """Buffers and couplings at both ends."""
    from car_parts import buffer

    for w in (-1, 1):
        t.box(
            tuple(sorted((w * (c.half - 0.1), w * c.half))),
            (-c.wide + 0.12, c.wide - 0.12),
            (0.88, c.foot + 0.02),
            BLACK,
            0.01,
        )
        with t.both_sides():
            buffer(t, w * c.half, w, c.era, BLACK, ribbed=c.era.n < 5)
        coupling(t, w * c.half, w, c.era)


def steps_under(t: Train, c: Coach, xs: Sequence[float], paint: Paint = BLACK) -> None:
    with t.both_sides():
        for x in xs:
            for z in (0.42, 0.76):
                t.box((x - 0.34, x + 0.34), (c.wide - 0.24, c.wide - 0.0), (z, z + 0.03), paint)
            for u in (-0.32, 0.32):
                t.box(
                    (x + u - 0.012, x + u + 0.012),
                    (c.wide - 0.05, c.wide - 0.03),
                    (0.42, c.foot),
                    paint,
                )


# Inside -------------------------------------------------------------------------------------------


def rider(
    t: Train, x: float, y: float, seat: float, way: int, coat: Paint, rng: random.Random
) -> None:
    """Somebody on a seat, seen from the chest up through a window."""
    skin, hair = rng.choice(SKINS), rng.choice(HAIRS)
    lean = rng.uniform(-0.03, 0.03)
    with t.fine():
        rows = [(0.0, 0.13, 0.17), (0.3, 0.12, 0.19), (0.5, 0.1, 0.21), (0.6, 0.06, 0.1)]
        turns = [math.tau * k / 8 for k in range(8)]
        t.loft(
            [
                [
                    (x + a * math.cos(u) - way * 0.02, y + lean + b * math.sin(u), seat + z)
                    for u in turns
                ]
                for z, a, b in rows
            ],
            coat,
        )
        t.ball((x + way * 0.015, y + lean, seat + 0.74), 0.1, skin, 8, 1.18)
        t.ball((x - way * 0.022, y + lean, seat + 0.775), 0.104, hair, 8, 1.05)
        if rng.random() < 0.22:
            t.turned(
                (x, y + lean, seat + 0.82),
                (x, y + lean, 9),
                [(0, 0.15), (0.015, 0.15), (0.015, 0.1), (0.09, 0.09), (0.095, 0)],
                coat.shaded(0.7),
                10,
                caps=False,
            )


def saloon(
    t: Train,
    c: Coach,
    x: tuple[float, float],
    pitch: float,
    cloth: Paint,
    full: bool,
    rng: random.Random,
    walls: bool,
    tables: bool = False,
) -> None:
    """The floor and the seats along a coach, back to back, with a wall behind each pair where it has `walls`; people at the windows
    where it is `full`."""
    floor = c.foot + 0.12
    t.box(
        (-c.half + 0.05, c.half - 0.05),
        (-c.wide + 0.05, c.wide - 0.05),
        (floor - 0.06, floor),
        Paint((86, 74, 64), "matte"),
    )
    n = max(1, round((x[1] - x[0]) / pitch))
    pitch = (x[1] - x[0]) / n
    seat = floor + 0.44
    coats = [Paint(k, "matte") for k in COATS[c.era.n]]
    wood = Paint((124, 82, 50))
    for k in range(n + 1):
        u = min(c.half - 0.14, max(0.14 - c.half, x[0] + pitch * k))
        for s in (-1, 1):
            y = sorted((s * 0.3, s * (c.wide - 0.09)))
            t.box((u - 0.09, u + 0.09), tuple(y), (seat, seat + 0.72), cloth.shaded(0.9), 0.03)
            for w in (-1, 1):
                if not x[0] < u + w * 0.3 < x[1]:
                    continue
                t.box(
                    tuple(sorted((u + w * 0.08, u + w * 0.54))),
                    tuple(y),
                    (seat - 0.12, seat + 0.02),
                    cloth,
                    0.03,
                )
                if full and rng.random() < 0.78:
                    rider(t, u + w * 0.24, s * (c.wide - 0.36), seat, w, rng.choice(coats), rng)
                if full and rng.random() < 0.3:
                    rider(t, u + w * 0.24, s * (c.wide - 0.84), seat, w, rng.choice(coats), rng)
        if walls and 0 < k < n:
            t.box((u - 0.02, u + 0.02), (-c.wide + 0.06, c.wide - 0.06), (floor, c.eaves), wood)
        if tables and k < n:
            for s in (-1, 1):
                table(t, u + pitch / 2, s, c, floor)


def table(t: Train, x: float, s: int, c: Coach, floor: float) -> None:
    """A table laid with a white cloth, a lamp under a shade, plates and a bottle."""
    y0, y1 = sorted((s * 0.42, s * (c.wide - 0.1)))
    top = floor + 0.74
    t.box((x - 0.34, x + 0.34), (y0, y1), (top - 0.14, top), Paint((232, 230, 220), "matte"), 0.01)
    y = s * (c.wide - 0.22)
    t.turned((x, y, top), (x, y, 9), [(0, 0.05), (0.02, 0.02), (0.16, 0.015)], BRASS, 8, caps=False)
    t.turned(
        (x, y, top + 0.15),
        (x, y, 9),
        [(0, 0.09), (0.12, 0.045), (0.12, 0)],
        Paint((222, 148, 96), "matte"),
        10,
        caps=False,
    )
    with t.fine():
        for u in (-0.2, 0.2):
            for v in (0.5, 0.86):
                t.turned(
                    (x + u, s * (c.wide - v), top),
                    (x + u, s * (c.wide - v), 9),
                    [(0, 0.1), (0.014, 0.11), (0.012, 0.06), (0.012, 0)],
                    Paint((240, 240, 236), "gloss"),
                    10,
                    caps=False,
                )
        t.turned(
            (x + 0.05, s * (c.wide - 0.52), top),
            (x + 0.05, s * (c.wide - 0.52), 9),
            [(0, 0.035), (0.14, 0.035), (0.18, 0.013), (0.26, 0.013), (0.26, 0)],
            Paint((44, 74, 48), "glass"),
            8,
            caps=False,
        )


def title(
    t: Train,
    words: str,
    c: Coach,
    x: float,
    z: float,
    tall: float,
    ink: Paint,
    font: str = "roman",
    most: float | None = None,
) -> None:
    written(t, words, c.wide + 0.004, x, z, tall, ink, font, most=most)
