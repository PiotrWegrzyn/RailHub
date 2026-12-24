"""The bodies of the goods wagons from the 1870s on: open ones for what may get wet, vans of boards and of steel, cold ones,
airy ones, pens, tanks, hoppers and containers, one function a body, each looking its generation's.

A load shows only where it does on a real wagon. Whatever rides behind doors or under lids is told by the wagon's colour, the
name painted on it and a picture.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

from car_parts import (
    BLACK,
    CHALK,
    CREAM,
    IRONWORK,
    LEAD,
    RUSTY,
    SOOTY,
    Era,
    bent_roof,
    grab,
    medal,
    on_side,
    patch,
    planks,
    plate,
    sign_board,
    small_print,
    wheel_of_brake,
    width_of,
    written,
)
from mathutils import Vector
from train_kit import FACES, PLANES, Paint, Train, arc, patches, ribbon
from wagon_kit import Bed


@dataclass(frozen=True)
class Look:
    """How a good's wagons are painted: the good as its picture is called, the name on them, the body's paint, the letters'
    and that of the board they stand on, if any, the wagon's number, and what the lie of its boards and its wear go by, the
    good itself or what several share."""

    good: str
    name: str
    paint: Paint
    ink: Paint
    board: Paint | None
    number: int
    grain: str = ""

    def dice(self, more: str = "") -> random.Random:
        return random.Random((self.grain or self.good) + more)

    @property
    def dark(self) -> Paint:
        return self.paint.shaded(0.62)

    @property
    def light(self) -> bool:
        return sum(self.paint.rgb) > 400

    @property
    def print(self) -> Paint:
        return Paint((44, 38, 34), "matte") if self.light else CHALK

    @property
    def rim(self) -> Paint:
        """What goes round its picture: its letters' colour, or a dark one where those are as pale as the picture."""
        ink = self.board or self.ink
        return ink if sum(ink.rgb) < 480 else self.dark


FONT = {3: "clarendon", 4: "block", 5: "gill", 6: "block", 7: "block"}


def marks_of(
    t: Train, e: Era, look: Look, at: float, x: float, z: float, brief: bool = False
) -> None:
    """The number and, unless there is room only for that, the small print of a wagon at the left end of its sides."""
    if brief:
        small_print(t, (str(look.number),), at, x, z, 0.1, look.print, "slab" if e.n == 3 else "narrow")  # fmt: skip
    elif e.n == 3:
        small_print(t, (str(look.number),), at, x, z, 0.12, look.print, "slab")
        small_print(
            t, ("TO CARRY 8 TONS", "TARE 5.6.2"), at, x, z - 0.17, 0.045, look.print, "slab"
        )
    elif e.n == 4:
        small_print(t, (f"No {look.number}",), at, x, z, 0.1, look.print)
        small_print(t, ("LOAD 15 TONS", "TARE 8.4.0", "14.2.21"), at, x, z - 0.15, 0.05, look.print)
    elif e.n == 5:
        small_print(t, (f"{look.number // 10}-{look.number % 10}{look.number % 7}", "LOAD 20,0 t", "TARE 10,6 t", "REV 12.4.38"), at, x, z, 0.065, look.print)  # fmt: skip
    else:
        kind = "31 51" if e.n == 7 else "21 51"
        small_print(t, (kind, f"{look.number // 10} {look.number % 1000:03d}-{look.number % 10}", "TARE 22 400 kg", "LOAD C 56,0 t"), at, x, z, 0.075, look.print)  # fmt: skip


def named(
    t: Train,
    look: Look,
    e: Era,
    at: float,
    x: tuple[float, float],
    z: float,
    tall: float,
    board: bool = True,
    font: str = "",
    fill: float = 0.86,
    shade: bool = False,
) -> None:
    """The name of the good, as big as fits between two places along a side, on its board if it has one."""
    font = font or FONT[e.n]
    most = (x[1] - x[0]) * fill
    wide = min(most, width_of(look.name, font, tall))
    tall = min(tall, tall * max(0.72, wide / width_of(look.name, font, tall)))
    middle = (x[0] + x[1]) / 2
    if board and look.board:
        half = min((x[1] - x[0]) / 2, wide / 2 + 0.5 * tall)
        sign_board(t, at, (middle - half, middle + half), (z - 0.82 * tall, z + 0.82 * tall), look.board, look.ink, 0.018, 0.03)  # fmt: skip
        at += 0.018
    behind = look.dark if shade and not (board and look.board) else None
    written(t, look.name, at, middle, z, tall, look.ink, font, wide, behind)


# Roofs and ends --------------------------------------------------------------------------------


def roof(
    t: Train,
    e: Era,
    paint: Paint,
    x: tuple[float, float] | None = None,
    lip: float = 0.05,
    seams: float = 0.0,
    ribs: bool = False,
    wide: float | None = None,
    eaves: float | None = None,
    rise: float | None = None,
    seed: float = 5.0,
) -> list[tuple[float, float]]:
    """An arched roof over a body, a little wider and longer than it, in sheets with a seam between each two of them, or ribbed
    across. Gives its line from eave to eave."""
    x0, x1 = x or (-e.half, e.half)
    wide, eaves, rise = wide or e.wide, eaves or e.eaves, rise or e.rise
    line = bent_roof(wide + lip, eaves - 0.01, rise, 14)
    under = [(y * 0.985, z - 0.035) for y, z in line]
    n = max(1, round((x1 - x0) / (seams or 1.0)))
    cuts = [x0 - lip + (x1 - x0 + 2 * lip) * i / n for i in range(n + 1)]
    with t.tinted(patches(0.5, 0.12, seed)):
        for a, b in pairwise(cuts):
            for (y0, z0), (y1, z1) in pairwise(line):
                t.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], paint, (0, (y0 + y1) / 2, 1.0))  # fmt: skip
    for (y, z), (yu, zu), s in ((line[0], under[0], -1), (line[-1], under[-1], 1)):
        t.face([(cuts[0], y, z), (cuts[-1], y, z), (cuts[-1], yu, zu), (cuts[0], yu, zu)], paint.shaded(0.8), (0, s, 0))  # fmt: skip
        t.face([(cuts[0], yu, zu), (cuts[-1], yu, zu), (cuts[-1], y * 0.9, zu), (cuts[0], y * 0.9, zu)], paint.shaded(0.5), (0, 0, -1))  # fmt: skip
    for w, u in ((-1, cuts[0]), (1, cuts[-1])):
        for (p, q), (pu, qu) in zip(pairwise(line), pairwise(under), strict=True):
            t.face([(u, *p), (u, *q), (u, *qu), (u, *pu)], paint.shaded(0.85), (w, 0, 0))
    if seams or ribs:
        spots = cuts[1:-1] if not ribs else [x0 + (x1 - x0) * i / (2 * n) for i in range(1, 2 * n)]
        high = 0.02 if ribs else 0.014
        half = 0.03 if ribs else 0.016
        for u in spots:
            up = [(y * (1 + high / wide), z + high) for y, z in line]
            for (p, q), (pu, qu) in zip(pairwise(line), pairwise(up), strict=True):
                t.face([(u - half, *pu), (u + half, *pu), (u + half, *qu), (u - half, *qu)], paint.shaded(1.04), (0, p[0] + q[0], 1.0))  # fmt: skip
                for v, w in ((u - half, -1), (u + half, 1)):
                    t.face([(v, *p), (v, *q), (v, *qu), (v, *pu)], paint.shaded(0.8), (w, 0, 0))
    return line


def end_line(e: Era, foot: float, wide: float | None = None, eaves: float | None = None, rise: float | None = None) -> list[tuple[float, float]]:  # fmt: skip
    """The outline of a van's end, from its right foot round."""
    wide, eaves, rise = wide or e.wide, eaves or e.eaves, rise or e.rise
    line = bent_roof(wide, eaves - 0.02, rise, 14)
    return [(-wide, foot), (wide, foot), *reversed(line)]


def end_wall(t: Train, e: Era, w: int, at: float, paint: Paint, foot: float, wide: float = 0.0, eaves: float = 0.0, rise: float = 0.0) -> None:  # fmt: skip
    """A smooth end under an arched roof, its outer face at `at`, cut into pieces so that dust lies evenly on it."""
    wide, eaves, rise = wide or e.wide, eaves or e.eaves, rise or e.rise
    top = eaves - 0.12
    t.wall("back" if w < 0 else "front", at, (-wide, wide), (foot, top), paint, (), (0.5, 0.4))
    line = [(y, z) for y, z in bent_roof(wide, eaves - 0.02, rise, 14)]
    for (y0, z0), (y1, z1) in pairwise(line):
        t.face([(at, y0, top), (at, y1, top), (at, y1, z1), (at, y0, z0)], paint, (w, 0, 0))


def boarded_ends(t: Train, e: Era, paint: Paint, frame: Paint, foot: float, seed: int, n: int = 0, steel: bool = False) -> None:  # fmt: skip
    """The ends of a van: boards up to its eaves under the arch, held by posts."""
    outline = end_line(e, e.eaves - 0.03)
    n = n or round((e.eaves - foot) / 0.19)
    for w, name in ((-1, "back"), (1, "front")):
        at = w * e.half
        planks(t, name, at, (-e.wide, e.wide), (foot, e.eaves - 0.03), n, paint, seed + w + 3)
        t.sheet(
            "front", outline, tuple(sorted((at - w * 0.02, at - w * 0.004))), paint.shaded(0.94)
        )
        top = lambda y: e.eaves - 0.04 + e.rise * (1 - (y / e.wide) ** 2)
        for y in (-0.42, 0.42) if e.n < 5 else (-0.45, 0.45):
            t.box(tuple(sorted((at, at + w * 0.07))), (y - 0.045, y + 0.045), (foot - 0.1, top(y)), frame, 0.008)  # fmt: skip
        for y in (-e.wide + 0.045, e.wide - 0.045):
            t.box(tuple(sorted((at, at + w * 0.03))), (y - 0.045, y + 0.045), (foot, e.eaves - 0.03), frame, 0.006)  # fmt: skip
        with t.fine():
            for y in (-0.42, 0.42):
                t.bolts([(at + w * 0.07, y, foot + 0.12 + 0.4 * k) for k in range(5)], (w, 0, 0), IRONWORK, 0.016)  # fmt: skip
        if steel:
            t.box(tuple(sorted((at, at + w * 0.05))), (-e.wide + 0.05, e.wide - 0.05), (e.eaves - 0.09, e.eaves - 0.02), frame, 0.006)  # fmt: skip


def door_gear(t: Train, x: tuple[float, float], z: tuple[float, float], at: float, slide: float, paint: Paint) -> None:  # fmt: skip
    """What a sliding door on the left side runs in: a rail over it that reaches as far as it slides, a rail at its foot, its
    hangers and its latch."""
    t.box(
        (x[0] - 0.06, x[1] + slide),
        (at - 0.01, at + 0.06),
        (z[1] - 0.02, z[1] + 0.045),
        paint,
        0.006,
    )
    t.box(
        (x[0] - 0.06, x[1] + slide),
        (at - 0.03, at + 0.035),
        (z[0] - 0.06, z[0] - 0.015),
        paint,
        0.006,
    )
    for u in (x[0] + 0.2, x[1] - 0.2):
        t.box(
            (u - 0.035, u + 0.035),
            (at + 0.03, at + 0.066),
            (z[1] - 0.14, z[1] + 0.03),
            paint,
            0.005,
        )
    with t.fine():
        t.tube((x[0] + 0.07, at + 0.055, z[0] + 0.75), (x[0] + 0.07, at + 0.055, z[0] + 1.2), 0.014, paint, 6)  # fmt: skip
        t.box(
            (x[0] - 0.06, x[0] + 0.14),
            (at + 0.03, at + 0.05),
            (z[0] + 0.92, z[0] + 0.98),
            paint,
            0.004,
        )


def vents(t: Train, x: tuple[float, float], z: tuple[float, float], at: float, paint: Paint, n: int = 6) -> None:  # fmt: skip
    """A louvred opening in the left side."""
    t.box(x, (at - 0.03, at - 0.012), z, SOOTY)
    for u in (x[0] - 0.02, x[1] - 0.02):
        t.box((u, u + 0.04), (at - 0.02, at + 0.02), (z[0] - 0.03, z[1] + 0.03), paint, 0.004)
    for v in (z[0] - 0.03, z[1] - 0.01):
        t.box((x[0], x[1]), (at - 0.02, at + 0.02), (v, v + 0.04), paint, 0.004)
    step = (z[1] - z[0]) / n
    for k in range(n):
        v = z[0] + step * (k + 0.5)
        t.sheet("front", [(at - 0.018, v + 0.3 * step), (at - 0.012, v + 0.36 * step), (at + 0.014, v - 0.3 * step), (at + 0.008, v - 0.36 * step)], (x[0] + 0.02, x[1] - 0.02), paint.shaded(1.05))  # fmt: skip


def ladder(t: Train, x: float, y: float, z: tuple[float, float], way: int, paint: Paint, wide: float = 0.34, rungs: int = 6, over: float = 0.0) -> None:  # fmt: skip
    """A ladder up an end at x, `over` the edge of the roof."""
    out = x + way * 0.09
    for w in (-1, 1):
        t.box(
            tuple(sorted((out - 0.008, out + 0.008))),
            (y + w * wide / 2 - 0.02, y + w * wide / 2 + 0.02),
            z,
            paint,
        )
        with t.fine():
            for v in (z[0] + 0.1, z[1] - 0.15):
                t.box(tuple(sorted((x, out))), (y + w * wide / 2 - 0.02, y + w * wide / 2 + 0.02), (v, v + 0.012), paint)  # fmt: skip
        if over:
            t.pipe([(out, y + w * wide / 2, z[1]), (out, y + w * wide / 2, z[1] + 0.14), (out - way * over, y + w * wide / 2, z[1] + 0.2)], 0.013, paint, 6, 0.08)  # fmt: skip
    for k in range(rungs):
        v = z[0] + 0.12 + (z[1] - z[0] - 0.2) * k / (rungs - 1)
        t.tube((out, y - wide / 2, v), (out, y + wide / 2, v), 0.011, paint, 6)


# Vans --------------------------------------------------------------------------------------------


def wooden_van(t: Train, e: Era, look: Look, cab: bool = False, roofing: Paint = LEAD, picture: bool = True) -> None:  # fmt: skip
    """A covered van of the 1870s to the 1920s: boards inside a frame of timber or, from the 1900s on, of steel sections, a door
    that slides on each side, the name left of it and the picture right of it."""
    rng = look.dice()
    seed = rng.randrange(99)
    frame = look.dark if e.timber else BLACK.towards(look.paint, 0.35)
    foot, top = e.floor - 0.03, e.eaves
    x1, d = e.half, 0.8 if e.n == 3 else 0.86
    n = round((top - foot) / (0.19 if e.n == 3 else 0.165))
    at = e.wide - 0.045
    with t.both_sides():
        for a, b in ((-x1, -d), (d, x1)):
            planks(t, "left", at, (a, b), (foot, top), n, look.paint, seed)
        t.box((-x1, x1), (at - 0.03, e.wide), (foot - 0.05, foot + 0.06), frame, 0.008)
        t.box((-x1, x1), (at - 0.03, e.wide), (top - 0.09, top), frame, 0.008)
        posts = [-x1 + 0.05, -d - 0.05, d + 0.05, x1 - 0.05]
        for u in posts:
            t.box((u - 0.05, u + 0.05), (at - 0.02, e.wide), (foot, top - 0.02), frame, 0.008)
        for a, b in ((posts[0], posts[1]), (posts[3], posts[2])):
            low, high = foot + 0.08, foot + 0.62 if e.n == 3 else foot + 0.7
            t.sheet(
                "side", ribbon([(a, high), (b, low)], [0.09, 0.09]), (at, e.wide - 0.006), frame
            )
        dy = e.wide + 0.02
        planks(
            t, "left", dy, (-d, d), (foot + 0.03, top - 0.12), n, look.paint, seed + 40, spread=0.05
        )
        for u in (-d + 0.05, 0.0, d - 0.05):
            t.box(
                (u - 0.045, u + 0.045),
                (dy - 0.03, dy + 0.02),
                (foot + 0.03, top - 0.12),
                frame,
                0.007,
            )
        for v in (foot + 0.08, top - 0.18):
            t.box((-d, d), (dy - 0.03, dy + 0.018), (v - 0.05, v + 0.05), frame, 0.007)
        for u in (-1, 1):
            t.sheet(
                "side",
                ribbon([(u * (d - 0.08), foot + 0.14), (u * 0.06, top - 0.24)], [0.07, 0.07]),
                (dy, dy + 0.014),
                frame,
            )
        door_gear(t, (-d, d), (foot + 0.03, top - 0.1), dy, 1.45, IRONWORK)
        grab(t, (-x1 + 0.12, e.wide, 1.5), (-x1 + 0.12, e.wide, 2.0), (0, 1, 0), IRONWORK)
        with t.fine():
            for u in posts:
                t.bolts([(u, e.wide, foot + 0.1 + 0.42 * k) for k in range(5)], (0, 1, 0), IRONWORK, 0.015)  # fmt: skip
    for s in (-1, 1):
        with on_side(t, s):
            vents(t, (-x1 + 0.2, -x1 + 0.72), (top - 0.35, top - 0.15), e.wide - 0.02, frame, 5)
    boarded_ends(t, e, look.paint, frame, foot, seed)
    roof(t, e, roofing, seams=0.95 if e.n > 3 else 1.9, seed=seed)
    for w in (-1, 1):
        for y in (-0.95, 0.95):
            grab(t, (w * x1, y, 1.45), (w * x1, y, 2.0), (w, 0, 0), IRONWORK)
    if e.n == 4:
        for u in (-1.6, 1.6):
            t.turned((u, 0, e.eaves + e.rise - 0.03), (u, 0, 9), [(0, 0.12), (0.06, 0.1), (0.1, 0.17), (0.15, 0.15), (0.19, 0.0)], roofing.shaded(0.8), 14, caps=False)  # fmt: skip
    left, right = (-x1 + 0.12, -d - 0.12), (d + 0.12, x1 - 0.1)
    named(t, look, e, at, left, top - 0.62, 0.42, shade=True)
    marks_of(t, e, look, at, left[0] + 0.02, top - 0.95)
    if picture:
        r = min(0.56, (right[1] - right[0]) / 2, (top - 0.38 - foot - 0.22) / 2)
        medal(t, look.good, e.wide - 0.004, (right[0] + right[1]) / 2 - 0.02, top - 0.42 - r, r, look.rim)  # fmt: skip
    if cab:
        brake_cab(t, e, look, roofing)


def brake_cab(t: Train, e: Era, look: Look, roofing: Paint, x: float | None = None) -> None:
    """A brakeman's cab at the back end, looking over the roof, with steps up to its door."""
    x0 = x if x is not None else -e.half
    wide, low, high, deep = 0.62, 2.1, e.eaves + e.rise + 0.45, 0.62
    a, b = x0 - 0.04, x0 + deep
    paint = look.dark
    for y in (-wide, wide):
        t.box(
            (a, b), tuple(sorted((y, y - math.copysign(0.03, y)))), (low, high - 0.12), paint, 0.006
        )
    for u in (a, b - 0.03):
        t.box((u, u + 0.03), (-wide, wide), (low, high - 0.12), paint, 0.006)
    for u, w in ((a, -1), (b, 1)):
        t.box(tuple(sorted((u, u + w * 0.012))), (-0.3, 0.3), (high - 0.62, high - 0.26), SOOTY)
    line = bent_roof(wide + 0.06, high - 0.13, 0.16, 8)
    outline = [*line, (line[-1][0], line[-1][1] - 0.03), (line[0][0], line[0][1] - 0.03)]
    t.sheet("front", outline, (a - 0.07, b + 0.07), roofing)
    with t.both_sides():
        t.box((a + 0.1, b - 0.1), (wide, wide + 0.012), (high - 0.62, high - 0.26), SOOTY)
        for u in (a + 0.12, a + 0.48):
            t.box((u - 0.014, u + 0.014), (wide + 0.02, wide + 0.034), (0.95, low + 0.7), IRONWORK)
        for k in range(5):
            v = 1.15 + 0.3 * k
            t.box((a + 0.1, a + 0.5), (wide - 0.02, wide + 0.1), (v, v + 0.024), IRONWORK)


def steel_van(t: Train, e: Era, look: Look, roofing: Paint = LEAD) -> None:
    """A van of the 1930s to the 1960s: sides of ribbed steel or of boards between pressed posts, and a wide sliding door."""
    rng = look.dice()
    seed = rng.randrange(99)
    foot, top, x1, at = e.floor - 0.02, e.eaves, e.half, e.wide - 0.05
    d = 0.95 if e.n == 5 else 1.35
    ribbed = e.n == 6
    frame = look.paint.shaded(0.86)
    with t.both_sides():
        for a, b in ((-x1, -d), (d, x1)):
            if ribbed:
                plate(t, "left", at, (a, b), (foot, top), look.paint, seed + a)
            else:
                planks(
                    t,
                    "left",
                    at,
                    (a, b),
                    (foot, top),
                    13,
                    look.paint,
                    seed,
                    spread=0.04,
                    share=0.12,
                )
            many = 4 if e.n == 5 else 5
            for k in range(many + 1):
                u = a + 0.05 + (b - a - 0.1) * k / many
                t.sheet("top", [(u - 0.055, at - 0.004), (u + 0.055, at - 0.004), (u + 0.028, e.wide), (u - 0.028, e.wide)], (foot, top - 0.03), frame)  # fmt: skip
        if e.n == 5:
            for a, b in ((-x1 + 0.05, -d - 0.05), (x1 - 0.05, d + 0.05)):
                t.sheet("side", ribbon([(a, top - 0.12), (a + (b - a) / 2, foot + 0.1)], [0.08, 0.08]), (at, e.wide - 0.012), frame)  # fmt: skip
        t.box((-x1, x1), (at - 0.02, e.wide + 0.01), (foot - 0.06, foot + 0.05), frame, 0.008)
        t.box((-x1, x1), (at - 0.02, e.wide + 0.01), (top - 0.08, top), frame, 0.008)
        dy = e.wide + 0.03
        plate(t, "left", dy, (-d, d), (foot + 0.04, top - 0.12), look.paint.shaded(0.97), seed + 9)
        for v in (foot + 0.06, foot + 0.72, foot + 1.36, top - 0.14):
            t.box((-d, d), (dy - 0.03, dy + 0.022), (v - 0.03, v + 0.03), frame, 0.008)
        for u in (-d + 0.03, d - 0.03, *(() if e.n == 5 else (0.0,))):
            t.box(
                (u - 0.03, u + 0.03),
                (dy - 0.03, dy + 0.026),
                (foot + 0.04, top - 0.12),
                frame,
                0.008,
            )
        door_gear(t, (-d, d), (foot + 0.04, top - 0.1), dy, 2 * d - 0.2, BLACK)
        for w in (-1, 1):
            vents(t, tuple(sorted((w * (x1 - 0.95), w * (x1 - 0.3)))), (top - 0.42, top - 0.16), e.wide - 0.02, frame)  # fmt: skip
        grab(t, (-x1 + 0.14, e.wide, 1.45), (-x1 + 0.14, e.wide, 2.05), (0, 1, 0), CHALK)
        t.box((-x1 + 0.02, -x1 + 0.5), (e.wide - 0.1, e.wide + 0.02), (0.55, 0.58), BLACK)
    pressed_ends(t, e, look.paint, foot)
    roof(t, e, roofing, seams=1.15, ribs=ribbed, seed=seed)
    left, right = (-x1 + 0.16, -d - 0.16), (d + 0.16, x1 - 0.16)
    pale = sum(look.ink.rgb) > 380
    plain = look if look.board else replace(look, board=look.paint.shaded(0.72 if pale else 1.22))
    named(t, plain, e, e.wide + 0.002, left, top - 0.87, 0.5 if e.n == 5 else 0.62)
    marks_of(t, e, look, at, left[0] + 0.04, foot + 0.78)
    r = min(0.66 if e.n == 5 else 0.8, (right[1] - right[0]) / 2 - 0.04)
    medal(t, look.good, e.wide, (right[0] + right[1]) / 2, foot + 0.98, r, look.rim)


def pressed_ends(t: Train, e: Era, paint: Paint, foot: float, wide: float | None = None) -> None:
    """Steel ends with ribs pressed across them, a ladder and a brake wheel."""
    wide = wide or e.wide
    for w in (-1, 1):
        at = w * e.half
        end_wall(t, e, w, at - w * 0.03, paint.shaded(0.94), foot, wide)
        n = 9
        for k in range(n):
            v = foot + 0.12 + (e.eaves - foot - 0.1) * k / (n - 1)
            t.sheet("side", [(at - w * 0.035, v - 0.07), (at, v - 0.03), (at, v + 0.03), (at - w * 0.035, v + 0.07)], (-wide + 0.14, wide - 0.14), paint)  # fmt: skip
        for y in (-wide + 0.04, wide - 0.04):
            t.box(tuple(sorted((at - w * 0.05, at + w * 0.004))), (y - 0.04, y + 0.04), (foot, e.eaves - 0.02), paint.shaded(0.86), 0.006)  # fmt: skip
        ladder(t, at, -w * (wide - 0.35), (foot - 0.3, e.eaves + 0.1), w, BLACK, over=0.25)
    wheel_of_brake(t, e.half, 0.45, 2.1, 1)


def cold_van(t: Train, e: Era, look: Look, tinted: bool = False) -> None:
    """A van with thick walls: hatches for ice in its roof, or a cooling engine at one end from the 1970s on, heavy hinged doors,
    a band, the good's name and a picture. It is white, or `tinted` in the good's own colour under a white roof."""
    rng = look.dice()
    seed = rng.randrange(99)
    white = look.paint if tinted else Paint((226, 224, 214))
    foot, top, x1, at = e.floor - 0.04, e.eaves, e.half, e.wide - 0.03
    trim = look.ink if tinted or sum(look.ink.rgb) < 420 else look.dark
    d = 0.62 if e.n < 6 else 0.9
    with t.both_sides():
        if e.n < 5:
            planks(t, "left", at, (-x1, x1), (foot, top), round(2 * x1 / 0.125), white, seed, True, 0.7, 0.025, 0.006, 0.1, 0.06)  # fmt: skip
        else:
            plate(t, "left", at, (-x1, x1), (foot, top), white, seed, 0.6, 0.05, 0.1)
            for k in range(1, 2 * round(x1)):
                u = -x1 + 2 * x1 * k / (2 * round(x1))
                if abs(u) > d + 0.1:
                    t.box((u - 0.02, u + 0.02), (at - 0.01, at + 0.012), (foot, top - 0.03), white.shaded(0.94), 0.004)  # fmt: skip
        for u in (-x1 + 0.035, x1 - 0.035):
            t.box((u - 0.035, u + 0.035), (at - 0.03, e.wide), (foot, top), trim if e.n < 5 else white.shaded(0.9), 0.006)  # fmt: skip
        t.box((-x1, x1), (at - 0.03, e.wide), (foot - 0.05, foot + 0.05), trim, 0.006)
        t.box((-x1, x1), (at - 0.03, e.wide), (top - 0.07, top), trim if e.n < 5 else white.shaded(0.9), 0.006)  # fmt: skip
        for a, b in ((-d, 0.0), (0.0, d)):
            t.box((a + 0.012, b - 0.012), (at, at + 0.05), (foot + 0.1, top - 0.16), white.shaded(0.985), 0.016)  # fmt: skip
        for v in (foot + 0.38, (foot + top) / 2, top - 0.42):
            for w in (-1, 1):
                t.box(tuple(sorted((w * (d + 0.14), w * 0.2))), (at + 0.05, at + 0.064), (v - 0.03, v + 0.03), BLACK, 0.004)  # fmt: skip
        with t.fine():
            t.tube((0.07, at + 0.09, foot + 0.3), (0.07, at + 0.09, top - 0.3), 0.017, BLACK, 6)
            t.box((-0.12, 0.12), (at + 0.06, at + 0.11), (foot + 0.96, foot + 1.02), BLACK, 0.006)
    for w in (-1, 1):
        u = w * x1
        end_wall(t, e, w, u - w * 0.012, white.shaded(0.96), foot)
        for y in (-0.44, 0.44):
            t.box(tuple(sorted((u - w * 0.012, u + w * 0.05))), (y - 0.04, y + 0.04), (foot, top + 0.1), trim if e.n < 5 else white.shaded(0.88), 0.006)  # fmt: skip
        ladder(t, u, w * (e.wide - 0.3), (foot - 0.25, top + 0.08), w, BLACK, over=0.25)
    pale = Paint((206, 206, 200), "matte")
    line = roof(t, e, pale, seams=1.2, ribs=e.n == 6, seed=seed)
    if e.n < 7:
        for u in (-x1 + 0.55, x1 - 0.55):
            for y in (-0.52, 0.52):
                z = next(z0 + (z1 - z0) * (y - y0) / (y1 - y0) for (y0, z0), (y1, z1) in pairwise(line) if y1 <= y <= y0)  # fmt: skip
                lean = math.copysign(0.2, -y)
                with t.moved(u, y, z + 0.015, math.degrees(lean) * 1.0, "X"):
                    t.box((-0.33, 0.33), (-0.27, 0.27), (-0.03, 0.07), pale.shaded(0.86), 0.014)
                    with t.fine():
                        t.box((-0.36, -0.3), (-0.05, 0.05), (0.05, 0.09), BLACK, 0.004)
                        t.tube((-0.2, 0.2, 0.1), (0.2, 0.2, 0.1), 0.012, BLACK, 6)
        t.box((-x1 + 0.1, x1 - 0.1), (-0.13, 0.13), (e.eaves + e.rise + 0.03, e.eaves + e.rise + 0.055), Paint((150, 140, 124), "matte"))  # fmt: skip
    else:
        cooler(t, e, white)
    band = foot + 0.33
    patch(t, at, (-x1 + 0.08, -d - 0.02), (band - 0.09, band + 0.09), trim, 0.0035)
    patch(t, at, (d + 0.02, x1 - 0.08), (band - 0.09, band + 0.09), trim, 0.0035)
    left, right = (-x1 + 0.14, -d - 0.2), (d + 0.2, x1 - 0.14)
    ink = Look(look.good, look.name, look.paint, trim, None, look.number)
    named(t, ink, e, at + 0.013 if e.n > 4 else at, left, top - 0.7, 0.46 if e.n < 6 else 0.7, False, "roman" if e.n == 3 else "")  # fmt: skip
    marks = Look(look.good, "", white, trim, None, look.number)
    marks_of(t, e, marks, at + (0.013 if e.n > 4 else 0), left[0], band - 0.18 if e.n == 3 else band + 0.5, e.n == 3)  # fmt: skip
    r = min(0.62 if e.n < 6 else 0.85, (right[1] - right[0]) / 2, (top - 0.1 - band - 0.2) / 2)
    medal(t, look.good, at + (0.013 if e.n > 4 else 0), (right[0] + right[1]) / 2, band + 0.2 + r, r, look.rim if tinted else trim)  # fmt: skip


def cooler(t: Train, e: Era, paint: Paint) -> None:
    """The engine that cools a van, in its casing on the front end."""
    u = e.half
    t.box((u, u + 0.32), (-0.8, 0.8), (e.floor + 0.9, e.eaves - 0.1), paint.shaded(0.93), 0.02)
    for k in range(9):
        v = e.floor + 1.05 + 0.1 * k
        t.box((u + 0.32, u + 0.332), (-0.62, 0.62), (v, v + 0.045), SOOTY)
    t.turned((u + 0.32, 0.0, e.eaves - 0.42), (9, 0, e.eaves - 0.42), [(0, 0.3), (0.03, 0.3), (0.03, 0.26), (0.006, 0.25), (0.006, 0)], BLACK, 20, caps=False)  # fmt: skip


def airy_van(t: Train, e: Era, look: Look, roofing: Paint = LEAD) -> None:
    """A van for fruit: boards below, slats with air between them above, a name along the boards and a picture on its door."""
    rng = look.dice()
    seed = rng.randrange(99)
    foot, top, x1, at = e.floor - 0.03, e.eaves, e.half, e.wide - 0.04
    frame = look.dark if e.timber else BLACK.towards(look.paint, 0.35)
    middle, d = foot + 0.92, 0.72
    with t.both_sides():
        for a, b in ((-x1, -d), (d, x1)):
            planks(t, "left", at, (a, b), (foot, middle), 5, look.paint, seed)
            t.box((a, b), (at - 0.17, at - 0.15), (middle, top), SOOTY)
            n = 6
            step = (top - middle - 0.1) / n
            for k in range(n):
                v = middle + 0.07 + step * k
                t.box((a, b), (at - 0.028, at - 0.004), (v, v + 0.56 * step), look.paint.varied(rng, 0.06), 0.004)  # fmt: skip
        posts = [-x1 + 0.05, -(x1 + d) / 2, -d - 0.05, d + 0.05, (x1 + d) / 2, x1 - 0.05]
        for u in posts:
            low = foot if abs(u) != (x1 + d) / 2 else middle
            t.box((u - 0.045, u + 0.045), (at - 0.06, e.wide), (low, top - 0.02), frame, 0.008)
        for v, h in ((foot - 0.01, 0.06), (middle, 0.045), (top - 0.05, 0.045)):
            t.box((-x1, x1), (at - 0.05, e.wide), (v - h, v + h), frame, 0.008)
        dy = e.wide + 0.004
        planks(t, "left", dy, (-d, d), (foot + 0.05, top - 0.1), 13, look.paint.shaded(1.04), seed + 7, True, spread=0.05)  # fmt: skip
        for v in (foot + 0.2, top - 0.24):
            t.box((-d, d), (dy - 0.02, dy + 0.018), (v - 0.05, v + 0.05), frame, 0.006)
        for u in (-d + 0.03, d - 0.03):
            t.box(
                (u - 0.03, u + 0.03),
                (dy - 0.02, dy + 0.018),
                (foot + 0.05, top - 0.1),
                frame,
                0.006,
            )
        door_gear(t, (-d, d), (foot + 0.05, top - 0.08), dy, 1.3, IRONWORK)
    boarded_ends(t, e, look.paint, frame, foot, seed)
    roof(t, e, roofing, seams=0.95 if e.n > 3 else 1.9, seed=seed)
    left, right = (-x1 + 0.1, -d - 0.1), (d + 0.1, x1 - 0.1)
    named(t, look, e, at, left, foot + 0.5, 0.36, shade=True)
    named(t, look, e, at, right, foot + 0.5, 0.36, shade=True)
    marks_of(t, e, look, at, left[0] + 0.02, foot + 0.17, True)
    r = min(0.56, (top - foot - 0.7) / 2)
    medal(t, look.good, dy, 0.0, foot + 0.32 + r, r, look.rim)


def strong_van(t: Train, e: Era, look: Look) -> None:
    """A van of riveted plates for treasure: no window but one with bars at a guard's seat, bands of the good's metal, three bolts
    across its door and a crest with the picture."""
    metal = look.ink
    paint = Paint(tuple(min(74, c) for c in look.paint.rgb), "paint")
    foot, top, x1, at = e.floor - 0.03, e.eaves - 0.1, e.half, e.wide - 0.03
    d = 0.6
    with t.both_sides():
        plate(t, "left", at, (-x1, x1), (foot, top), paint, 3.0, 0.5, 0.1, 0.08)
        n = 2 * round(x1 / 0.75)
        for k in range(n + 1):
            u = -x1 + 0.04 + (2 * x1 - 0.08) * k / n
            if abs(u) > d:
                t.box((u - 0.04, u + 0.04), (at - 0.01, at + 0.012), (foot, top), paint.shaded(1.25), 0.004)  # fmt: skip
                with t.fine():
                    t.rivets([(u, at + 0.012, foot + 0.1 + 0.16 * j) for j in range(int((top - foot - 0.1) / 0.16))], (0, 1, 0), paint.shaded(1.4), 0.013)  # fmt: skip
        for v in (foot + 0.06, top - 0.06):
            t.box((-x1, x1), (at - 0.01, at + 0.02), (v - 0.045, v + 0.045), metal, 0.006)
        t.box((-d, d), (at, at + 0.06), (foot + 0.14, top - 0.14), paint.shaded(1.12), 0.02)
        for v in (foot + 0.4, (foot + top) / 2, top - 0.4):
            t.box(
                (-d - 0.1, d + 0.1), (at + 0.06, at + 0.085), (v - 0.035, v + 0.035), metal, 0.006
            )
            for u in (-d - 0.05, d + 0.05):
                t.box(
                    (u - 0.06, u + 0.06),
                    (at, at + 0.095),
                    (v - 0.06, v + 0.06),
                    paint.shaded(1.3),
                    0.01,
                )
    for s in (-1, 1):
        with on_side(t, s):
            w0, w1 = -x1 + 0.28, -x1 + 0.62
            t.box(
                (w0, w1), (at + 0.002, at + 0.008), (top - 0.5, top - 0.18), Paint((190, 150, 70))
            )
            for k in range(5):
                u = w0 + (w1 - w0) * k / 4
                t.tube((u, at + 0.03, top - 0.52), (u, at + 0.03, top - 0.16), 0.013, metal, 6)
    for w in (-1, 1):
        u = w * x1
        end_wall(t, e, w, u - w * 0.004, paint, foot, eaves=top + 0.02)
        for y in (-0.7, 0.0, 0.7):
            t.box(tuple(sorted((u, u + w * 0.016))), (y - 0.04, y + 0.04), (foot, top), paint.shaded(1.25), 0.004)  # fmt: skip
        ladder(t, u, -w * (e.wide - 0.3), (foot - 0.2, top + 0.05), w, BLACK)
    roof(t, e, Paint((92, 94, 98), "matte"), seams=0.9, eaves=top, seed=2)
    left, right = (-x1 + 0.2, -d - 0.25), (d + 0.25, x1 - 0.2)
    gilt = Look(look.good, look.name, paint, metal, None, look.number)
    named(t, gilt, e, at + 0.013, left, top - 0.62, 0.36, False, "roman")
    marks_of(
        t, e, Look(look.good, "", paint, metal, None, look.number), at + 0.013, left[0], top - 1.0
    )
    r = min(0.5, (right[1] - right[0]) / 2 - 0.02, (top - 0.62 - foot - 0.14) / 2)
    medal(t, look.good, at + 0.012, (right[0] + right[1]) / 2, foot + 0.14 + r, r, metal)


# Open wagons -------------------------------------------------------------------------------------


def open_wagon(t: Train, e: Era, look: Look, high: float, full: bool, picture: bool = False, door: bool = True, named: bool = True) -> Bed:  # fmt: skip
    """An open wagon of boards with a capping of iron, a door let down in the middle of each side, straps and knees, the name in big
    letters spread along it. Gives where its load lies."""
    rng = look.dice()
    seed = rng.randrange(99)
    foot, top, x1, at = e.floor - 0.04, high, e.half, e.wide
    n = max(2, round((top - foot) / (0.2 if e.n == 3 else 0.17)))
    d = 0.74
    thick = 0.07
    iron = IRONWORK if e.timber else BLACK
    with t.both_sides():
        planks(t, "left", at, (-x1, x1), (foot, top), n, look.paint, seed)
        planks(
            t,
            "right",
            at - thick,
            (-x1, x1),
            (foot, top),
            n,
            look.paint.shaded(0.62),
            seed + 5,
            step=1.2,
        )
        t.box((-x1, x1), (at - thick, at), (top - 0.004, top + 0.012), iron)
        for u in (-x1 + 0.06, x1 - 0.06):
            t.box((u - 0.06, u + 0.06), (at, at + 0.012), (foot, top), iron)
        for u in (-1.62, 1.62) if e.n == 3 else (-2.0, 2.0):
            t.box((u - 0.04, u + 0.04), (at, at + 0.014), (foot - 0.12, top - 0.02), iron)
        if door:
            for u in (-d, d):
                t.box((u - 0.04, u + 0.04), (at, at + 0.014), (foot - 0.12, top - 0.01), iron)
                t.box((u - 0.006, u + 0.006), (at - 0.003, at + 0.001), (foot, top), SOOTY)
            for u in (-0.4, 0.4):
                t.box((u - 0.035, u + 0.035), (at, at + 0.013), (foot - 0.1, top - 0.03), iron)
                t.tube(
                    (u - 0.07, at + 0.02, foot - 0.02),
                    (u + 0.07, at + 0.02, foot - 0.02),
                    0.024,
                    iron,
                    8,
                )
        for w in (-1, 1):
            a, b = (w * (x1 - 0.14), foot + 0.04), (w * (d + 0.1), top - 0.08)
            t.sheet("side", ribbon([a, b], [0.05, 0.05]), (at, at + 0.012), iron)
        with t.fine():
            for u in (-x1 + 0.03, -x1 + 0.09, x1 - 0.09, x1 - 0.03):
                t.bolts([(u, at + 0.012, foot + (top - foot) * (k + 0.5) / n) for k in range(n)], (0, 1, 0), iron, 0.013)  # fmt: skip
            for u in (-d, d, -0.4, 0.4):
                t.bolts([(u, at + 0.013, foot + (top - foot) * (k + 0.5) / n) for k in range(n)], (0, 1, 0), iron, 0.012)  # fmt: skip
    for w, name in ((-1, "back"), (1, "front")):
        u = w * x1
        planks(t, name, u, (-at, at), (foot, top), n, look.paint, seed + 9 + w)
        planks(t, "front" if w < 0 else "back", u - w * thick, (-at + thick, at - thick), (foot, top), n, look.paint.shaded(0.62), seed + 7)  # fmt: skip
        t.box(tuple(sorted((u - w * thick, u))), (-at, at), (top - 0.004, top + 0.012), iron)
        for y in (-0.5, 0.5):
            t.box(tuple(sorted((u, u + w * 0.07))), (y - 0.05, y + 0.05), (foot - 0.14, top - 0.02), look.dark if e.timber else iron, 0.008)  # fmt: skip
        for y in (-at + 0.05, at - 0.05):
            t.box(tuple(sorted((u, u + w * 0.012))), (y - 0.05, y + 0.05), (foot, top), iron)
    t.box((-x1 + 0.05, x1 - 0.05), (-at + 0.05, at - 0.05), (e.floor - 0.03, e.floor), Paint((96, 78, 60), "matte"))  # fmt: skip
    if named:
        spread_name(t, look, e, at, x1, (foot + top) / 2 + 0.08, min(0.62, 0.52 * (top - foot)))
    marks_of(
        t,
        e,
        look,
        at + 0.002,
        -x1 / 3 - 0.62 if len(look.name) % 2 == 0 else -x1 / 2 - 0.3,
        foot + 0.27,
    )
    if picture:
        medal(t, look.good, at, x1 - 0.62, (foot + top) / 2, 0.42, look.rim)
    return Bed(x1 - thick - 0.02, at - thick - 0.02, top if full else e.floor, e.floor)


def chaldron(t: Train, e: Era, look: Look) -> Bed:
    """A hopper of the first colliery lines: boards leaning in towards a bottom that drops open, strapped with iron, on two beams
    across the frame, the name on its sides. Gives where its load lies."""
    seed = look.dice().randrange(99)
    foot, top, x1, y1 = e.floor + 0.04, 2.1, e.half - 0.05, e.wide + 0.03
    x0, y0, thick = 0.62 * x1, 0.6 * y1, 0.06

    def lean(p: Vector) -> tuple[float, float, float]:
        k = (p.z - foot) / (top - foot)
        return (p.x * (x0 + (x1 - x0) * k) / x1, p.y * (y0 + (y1 - y0) * k) / y1, p.z)

    with t.bent(lean):
        with t.both_sides():
            planks(t, "left", y1, (-x1, x1), (foot, top), 6, look.paint, seed)
            planks(t, "right", y1 - thick, (-x1, x1), (foot, top), 6, look.paint.shaded(0.62), seed + 5, step=1.2)  # fmt: skip
            t.box((-x1, x1), (y1 - thick, y1 + 0.004), (top - 0.004, top + 0.014), IRONWORK)
            for u in (-x1 + 0.05, -0.36 * x1, 0.36 * x1, x1 - 0.05):
                t.box((u - 0.045, u + 0.045), (y1, y1 + 0.014), (foot - 0.03, top - 0.01), IRONWORK)
                with t.fine():
                    t.bolts([(u, y1 + 0.014, foot + (top - foot) * (k + 0.5) / 6) for k in range(6)], (0, 1, 0), IRONWORK, 0.014)  # fmt: skip
        for w, name in ((-1, "back"), (1, "front")):
            u = w * x1
            planks(t, name, u, (-y1, y1), (foot, top), 6, look.paint, seed + 9 + w)
            planks(t, "front" if w < 0 else "back", u - w * thick, (-y1 + thick, y1 - thick), (foot, top), 6, look.paint.shaded(0.62), seed + 7)  # fmt: skip
            t.box(tuple(sorted((u - w * thick, u + w * 0.004))), (-y1, y1), (top - 0.004, top + 0.014), IRONWORK)  # fmt: skip
            for y in (-y1 + 0.05, 0.0, y1 - 0.05):
                t.box(tuple(sorted((u, u + w * 0.014))), (y - 0.045, y + 0.045), (foot - 0.03, top - 0.01), IRONWORK)  # fmt: skip
        written(
            t, look.name, y1 + 0.016, 0.0, top - 0.42, 0.34, look.ink, FONT[e.n], most=0.66 * x1
        )
        small_print(t, (f"No {look.number}", "53 CWT"), y1 + 0.004, 0.42 * x1, top - 0.3, 0.08, look.print, "slab")  # fmt: skip
    t.box((-x0, x0), (-y0, y0), (foot - 0.05, foot + 0.01), look.dark)
    for w in (-1, 1):
        t.timber((w * x0 - 0.09, w * x0 + 0.09), (-e.wide + 0.08, e.wide - 0.08), (e.sill[1] - 0.02, foot + 0.05), look.dark, 0.01, 0.2, seed + w, 0.4)  # fmt: skip
        with t.fine():
            t.pipe([(w * 0.4, -0.95, 0.98), (w * 0.4, 0.95, 0.98)], 0.02, IRONWORK, 6, 0.05)
    return Bed(x1 - thick - 0.03, y1 - thick - 0.03, top, foot)


def spread_name(t: Train, look: Look, e: Era, at: float, half: float, z: float, tall: float, font: str = "") -> None:  # fmt: skip
    """The name's letters spread along the whole of a side, one to a place, as coal merchants had them."""
    n = len(look.name)
    font = font or FONT[e.n]
    reach = half - 0.42
    for k, letter in enumerate(look.name):
        x = reach * (2 * k / (n - 1) - 1) if n > 1 else 0.0
        written(t, letter, at + 0.012, x, z, tall, look.ink, font, None, look.dark if e.n < 5 else None, depth=0.005)  # fmt: skip


def steel_open(t: Train, e: Era, look: Look, high: float, full: bool, slope: float = 0.0) -> Bed:
    """An open wagon of ribbed steel: a door in each side, a white line across one end of it where it tips, the name in big
    letters. From the 1960s on it is a long one on bogies, and with a `slope` its ends lean over and it lets its load out below."""
    seed = look.dice().randrange(99)
    foot, top, x1, at = e.floor - 0.02, high, e.half, e.wide - 0.07
    n = 6 if e.n == 5 else 10 if e.n == 6 else 9
    rib = look.paint.shaded(0.9)
    foot -= 0.16 if e.bogies and slope else 0.0
    xs = [-x1 + 0.05 + (2 * x1 - 0.1) * k / n for k in range(n + 1)]
    with t.both_sides():
        plate(t, "left", at, (-x1, x1), (foot, top), look.paint, seed, 0.42, 0.13, 0.3)
        plate(
            t, "right", at - 0.012, (-x1, x1), (foot, top), RUSTY.shaded(0.8), seed, 0.9, 0.2, 0.5
        )
        for u in xs:
            t.sheet("top", [(u - 0.06, at - 0.003), (u + 0.06, at - 0.003), (u + 0.035, e.wide), (u - 0.035, e.wide)], (foot, top - 0.02), rib)  # fmt: skip
        t.box((-x1, x1), (at - 0.03, e.wide + 0.004), (top - 0.09, top), rib, 0.012)
        t.box((-x1, x1), (at - 0.03, e.wide + 0.004), (foot - 0.04, foot + 0.05), rib, 0.008)
        if e.n == 5:
            d = 0.78
            t.box((-d, d), (at, at + 0.03), (foot + 0.06, foot + 0.78), look.paint, 0.01)
            for v in (foot + 0.2, foot + 0.62):
                t.box(
                    (-d - 0.08, d + 0.08),
                    (at + 0.03, at + 0.055),
                    (v - 0.035, v + 0.035),
                    rib,
                    0.006,
                )
            for u in (-0.5, 0.5):
                t.box(
                    (u - 0.04, u + 0.04),
                    (at + 0.03, at + 0.06),
                    (foot + 0.04, foot + 0.78),
                    rib,
                    0.006,
                )
        elif not slope:
            for a, b in ((xs[3], xs[4]), (xs[n - 4], xs[n - 3])):
                for u in (a, b):
                    t.box((u - 0.03, u + 0.03), (e.wide - 0.004, e.wide + 0.02), (foot + 0.1, foot + 1.5), BLACK, 0.004)  # fmt: skip
                t.box(
                    (a, b),
                    (e.wide - 0.006, e.wide + 0.016),
                    (foot + 0.62, foot + 0.7),
                    BLACK,
                    0.004,
                )
        if slope:
            for k in range(3):
                a, b = -x1 + slope + (2 * x1 - 2 * slope) * k / 3 + 0.15, -x1 + slope + (2 * x1 - 2 * slope) * (k + 1) / 3 - 0.15  # fmt: skip
                t.face([(a, at, foot), (b, at, foot), (b - 0.25, 0.62, 0.5), (a + 0.25, 0.62, 0.5)], look.paint.shaded(0.7), (0, 1, -0.4))  # fmt: skip
                t.box((a + 0.2, b - 0.2), (0.6, 0.66), (0.46, 0.54), BLACK, 0.006)
    for w in (-1, 1):
        u = w * x1
        inner = u - w * slope
        ends_ = [(u, top), (inner, foot)] if slope else [(u, top), (u, foot)]
        (xa, za), (xb, zb) = ends_
        for deep, tone in ((0.0, look.paint), (0.02, RUSTY.shaded(0.8))):
            t.face([(xa - w * deep, -at, za), (xa - w * deep, at, za), (xb - w * deep, at, zb), (xb - w * deep, -at, zb)], tone, (w if not deep else -w, 0, -0.3 if not deep else 0.3))  # fmt: skip
        t.box(
            tuple(sorted((u - w * 0.03, u + w * 0.05))),
            (-e.wide, e.wide),
            (top - 0.1, top),
            rib,
            0.012,
        )
        for y in (-0.9, -0.32, 0.32, 0.9):
            if slope:
                t.bar([(u + w * 0.02, y, top - 0.08), (inner + w * 0.04, y, foot + 0.05)], 0.08, 0.05, rib, (1, 0, 0))  # fmt: skip
                if abs(y) > 0.5:
                    t.box(tuple(sorted((u - w * 0.05, u + w * 0.03))), (y - 0.05, y + 0.05), (e.sill[1], top - 0.05), rib, 0.008)  # fmt: skip
            else:
                t.sheet("top", [(u - w * 0.004, y - 0.06), (u - w * 0.004, y + 0.06), (u + w * 0.05, y + 0.035), (u + w * 0.05, y - 0.035)], (foot, top - 0.05), rib)  # fmt: skip
        if not slope:
            for v in (foot + (top - foot) * 0.36, foot + (top - foot) * 0.68):
                t.box(
                    tuple(sorted((u, u + w * 0.045))), (-at, at), (v - 0.04, v + 0.04), rib, 0.012
                )
        ladder(t, u + w * 0.05, w * (e.wide - 0.3), (foot - 0.2, top - 0.02), w, BLACK, rungs=5)
    if slope:
        t.box((-x1 + 0.1, x1 - 0.1), (-at, at), (e.sill[1] - 0.02, e.sill[1]), SOOTY)
    else:
        t.box(
            (-x1 + 0.03, x1 - 0.03),
            (-at + 0.02, at - 0.02),
            (e.floor - 0.03, e.floor),
            RUSTY.shaded(0.7),
        )
    wide = x1 - (0.9 if e.n == 5 else 0.7)
    z = top - 0.35 if e.n == 5 else (foot + top) / 2 + 0.1
    tall = 0.4 if e.n == 5 else 0.74 if not slope else 0.7
    spread_between(t, look, e, at + 0.0, xs, wide, z, tall)
    marks_of(t, e, look, at, xs[0] + 0.1, foot + (0.56 if e.n == 5 else 0.62))
    if e.n == 5:
        for way in (-1, 1):
            u0, u1 = x1 - 0.95, x1 - 0.12
            line = ribbon([(-way * u0, foot + 0.1), (-way * u1, top - 0.14)], [0.1, 0.1])
            t.sheet("side", line, tuple(sorted((way * (at + 0.0005), way * (at + 0.006)))), CHALK)
    return Bed(x1 - 0.06, at - 0.05, top if full else e.floor, e.floor)


def spread_between(t: Train, look: Look, e: Era, at: float, ribs: Sequence[float], half: float, z: float, tall: float) -> None:  # fmt: skip
    """The name's letters, each in a panel between two ribs, as many panels apart as fit."""
    panels = [(a + b) / 2 for a, b in pairwise(ribs)]
    n = len(look.name)
    if n > len(panels):
        return named(t, look, e, at, (-half, half), z, tall, False)
    start = (len(panels) - n) // 2
    gap = 2 if len(panels) >= 2 * n - 1 else 1
    start = (len(panels) - (gap * (n - 1) + 1)) // 2
    room = ribs[1] - ribs[0] - 0.16
    for k, letter in enumerate(look.name):
        wide = min(room, width_of(letter, FONT[e.n], tall))
        written(t, letter, at, panels[start + gap * k], z, tall, look.ink, FONT[e.n], wide, depth=0.005)  # fmt: skip
    return None


def lidded(t: Train, e: Era, look: Look, high: float) -> None:
    """A wagon for what must stay dry and is tipped loose, such as salt and lime: a low open body under a ridge of iron lids."""
    open_wagon(t, e, look, high, False)
    x1, at, n = e.half, e.wide, 4 if e.n == 3 else 5
    peak = high + 0.62
    lead = Paint((118, 118, 118), "matte").towards(look.paint, 0.3)
    for s in (-1, 1):
        for k in range(n):
            a, b = -x1 + 2 * x1 * k / n + 0.015, -x1 + 2 * x1 * (k + 1) / n - 0.015
            line = [(at + 0.05, high + 0.02), (at * 0.62, high + 0.36), (0.05, peak)]
            with t.tinted(patches(0.4, 0.14, k + 3.0 * s)):
                for (y0, z0), (y1, z1) in pairwise(line):
                    t.face([(a, s * y0, z0), (b, s * y0, z0), (b, s * y1, z1), (a, s * y1, z1)], lead, (0, s, 1))  # fmt: skip
            for u in (a + 0.04, (a + b) / 2, b - 0.04):
                up = [(y + 0.008, z + 0.02) for y, z in line]
                for (y0, z0), (y1, z1) in pairwise(up):
                    t.face([(u - 0.025, s * y0, z0), (u + 0.025, s * y0, z0), (u + 0.025, s * y1, z1), (u - 0.025, s * y1, z1)], lead.shaded(1.12), (0, s, 1))  # fmt: skip
            with t.fine():
                m = (a + b) / 2
                t.pipe([(m - 0.16, s * (at - 0.12), high + 0.15), (m - 0.16, s * (at + 0.02), high + 0.2), (m + 0.16, s * (at + 0.02), high + 0.2), (m + 0.16, s * (at - 0.12), high + 0.15)], 0.013, IRONWORK, 6, 0.03)  # fmt: skip
    t.box(
        (-x1 - 0.02, x1 + 0.02), (-0.07, 0.07), (peak - 0.02, peak + 0.035), lead.shaded(0.8), 0.01
    )
    for w in (-1, 1):
        gable = [
            (-at, high),
            (at, high),
            (at * 0.62, high + 0.34),
            (0.0, peak - 0.02),
            (-at * 0.62, high + 0.34),
        ]
        t.sheet(
            "front",
            gable,
            tuple(sorted((w * (x1 - 0.05), w * (x1 - 0.01)))),
            look.paint.shaded(0.9),
        )
        t.box(tuple(sorted((w * x1, w * (x1 + 0.03)))), (-0.05, 0.05), (high - 0.1, peak + 0.02), IRONWORK, 0.006)  # fmt: skip


# Tanks --------------------------------------------------------------------------------------------


def tank(
    t: Train, e: Era, look: Look, shell: Paint, band: Paint, ink: Paint, picture: bool = True
) -> None:
    """A tank lying on its saddles: riveted and tied down over timber cradles at first, welded later, with a dome, a ladder and a
    walkway, a band round its middle with the name on it and a picture beside that."""
    seed = look.dice().randrange(99)
    r = {3: 0.86, 4: 0.94, 5: 1.05, 6: 1.2, 7: 1.32}[e.n]
    deck = e.sill[1] + 0.02
    z = deck + r + {3: 0.16, 4: 0.14, 5: 0.1, 6: 0.06, 7: 0.02}[e.n]
    x1 = e.half - {3: 0.16, 4: 0.18, 5: 0.24, 6: 0.36, 7: 0.42}[e.n]
    dish = {3: 0.1, 4: 0.14, 5: 0.22, 6: 0.28, 7: 0.34}[e.n]
    sides = 44
    n = {3: 4, 4: 5, 5: 5, 6: 6, 7: 7}[e.n]
    cuts = [-x1 + 2 * x1 * k / n for k in range(n + 1)]
    with t.tinted(patches(0.6, 0.1, seed)):
        for a, b in pairwise(cuts):
            t.turned(
                (0, 0, z), (1, 0, z), [(a, r), ((a + b) / 2, r), (b, r)], shell, sides, caps=False
            )
    end = [(x1, r), (x1 + 0.35 * dish, 0.95 * r), (x1 + 0.72 * dish, 0.72 * r), (x1 + dish, 0.36 * r), (x1 + 1.06 * dish, 0.0)]  # fmt: skip
    for w in (-1, 1):
        t.turned((0, 0, z), (w, 0, z), end, shell.shaded(0.96), sides, caps=False)
    seam = shell.shaded(0.84)
    for u in cuts:
        t.turned((0, 0, z), (1, 0, z), [(u - 0.035, r), (u - 0.035, r + 0.007), (u + 0.035, r + 0.007), (u + 0.035, r)], seam, sides, caps=False)  # fmt: skip
        if e.n < 5:
            with t.fine():
                ring = [(u, (r + 0.007) * math.sin(math.tau * i / 40), z + (r + 0.007) * math.cos(math.tau * i / 40)) for i in range(40)]  # fmt: skip
                t.rivets(ring, lambda p: (0, p.y, p.z - z), seam, 0.012)
    timber = Paint((104, 78, 56), "matte")
    wood = timber.shaded(0.85) if e.n < 6 else SOOTY
    t.box((-e.half + 0.03, e.half - 0.03), (-e.wide + 0.14, e.wide - 0.14), (deck - 0.05, deck - 0.004), wood)  # fmt: skip
    if e.n < 6:
        planks(t, "top", deck + 0.004, (-e.half + 0.03, e.half - 0.03), (-e.wide + 0.14, e.wide - 0.14), round(e.half * 2 / 0.23), wood, seed, True, 1.2, 0.12)  # fmt: skip
    if e.n == 3:
        for w in (-1, 1):
            u = w * (e.half - 0.05)
            t.timber(tuple(sorted((u, u - w * 0.12))), (-e.wide + 0.1, e.wide - 0.1), (deck, deck + 0.52), timber, 0.01)  # fmt: skip
            for y in (-0.62, 0.62):
                t.timber(tuple(sorted((u, u - w * 0.12))), (y - 0.07, y + 0.07), (deck + 0.5, z + 0.2), timber, 0.01)  # fmt: skip
        with t.fine():
            for s in (-1, 1):
                for a, b in ((-1, 1), (1, -1)):
                    t.tube((a * (e.half - 0.1), s * 0.95, z + 0.22 - 0.1), (b * 0.2, s * (r + 0.02), z - 0.1), 0.014, IRONWORK, 6)  # fmt: skip
    cradle = (-0.72 * x1, -0.24 * x1, 0.24 * x1, 0.72 * x1) if e.n < 6 else (e.axles[0], e.axles[1])
    half = 0.07 if e.n < 6 else 0.2
    for u in cradle:
        line = arc(0, z, r + 0.004, 215, 325, 12)
        outline = [(-0.95 * r, deck), *line, (0.95 * r, deck)]
        t.sheet("front", outline, (u - half, u + half), timber if e.n < 5 else BLACK)
        if e.n < 7:
            t.turned((0, 0, z), (1, 0, z), [(u - 0.03, r), (u - 0.03, r + 0.012), (u + 0.03, r + 0.012), (u + 0.03, r)], IRONWORK, sides, caps=False)  # fmt: skip
    dome(t, e, r, z, x1, shell)
    wide = {3: 1.15, 4: 1.3, 5: 1.55, 6: 2.1, 7: 2.4}[e.n]
    t.turned((0, 0, z), (1, 0, z), [(-wide / 2, r), (-wide / 2, r + 0.009), (wide / 2, r + 0.009), (wide / 2, r)], band, sides, caps=False)  # fmt: skip
    tall = {3: 0.36, 4: 0.4, 5: 0.46, 6: 0.6, 7: 0.7}[e.n]
    up = 0.3 * r
    round_words(
        t,
        look.name,
        0.0,
        z,
        r + 0.013,
        tall,
        ink,
        "slab" if e.n < 5 else "block",
        0.86 * wide,
        up=up,
    )
    if picture:
        s = {3: 0.4, 4: 0.44, 5: 0.52, 6: 0.62, 7: 0.7}[e.n]
        round_medal(t, look.good, (x1 + wide / 2) / 2 - 0.02, z, r + 0.008, s, look.rim if sum(shell.rgb) > 300 else CREAM, up)  # fmt: skip
    pale = CHALK if sum(shell.rgb) < 330 else Paint((44, 38, 34), "matte")
    left = -(x1 + wide / 2) / 2
    round_words(t, str(look.number), left, z, r + 0.009, 0.2, pale, "block", None, True, up + 0.1)
    round_words(t, "CAPACITY 32 000 l" if e.n > 4 else "10 TONS", left, z, r + 0.009, 0.07, pale, "narrow", None, True, up - 0.12)  # fmt: skip


def bent_to(t: Train, start: int, z: float, r: float) -> None:
    """Lays what was drawn since `start` flat on a side, `r` out, round a tank's middle at a height z: heights become arcs."""
    done = []
    for points, paint, fine in t.faces[start:]:
        moved = []
        for p in points:
            s = 1 if p.y > 0 else -1
            turn, out = (p.z - z) / r, abs(p.y)
            moved.append(Vector((p.x, s * out * math.cos(turn), z + out * math.sin(turn))))
        done.append((moved, paint, fine))
    t.faces[start:] = done


def cut_flat(t: Train, start: int, most: float) -> None:
    """Cuts the faces drawn since `start` into strips at most so high, for `bent_to` to bend."""
    _cut(t, start, most, 2)


def cut_across(t: Train, start: int, most: float) -> None:
    """The same with faces lying on top of something: strips at most so far across the wagon."""
    _cut(t, start, most, 1)


Corner = tuple[Vector, tuple[float, ...]]


def clipped(piece: list[Corner], axis: int, level: float, keep: int) -> list[Corner]:
    """What of a face lies over (`keep` 1) or under a level along an axis, each corner with its place on a picture."""
    cut = []
    for (p, sp), (q, sq) in zip(piece, piece[1:] + piece[:1], strict=True):
        dp, dq = keep * (p[axis] - level), keep * (q[axis] - level)
        if dp >= -1e-9:
            cut.append((p, sp))
        if dp * dq < -1e-14:
            m = dp / (dp - dq)
            cut.append((p.lerp(q, m), tuple(u + (v - u) * m for u, v in zip(sp, sq, strict=True))))
    return cut


def _cut(t: Train, start: int, most: float, axis: int) -> None:
    out = []
    for points, paint, fine in t.faces[start:]:
        low, high = min(p[axis] for p in points), max(p[axis] for p in points)
        n = max(1, math.ceil((high - low) / most))
        if n == 1:
            out.append((points, paint, fine))
            continue
        spots = paint.spots or ((0.0, 0.0),) * len(points)
        for k in range(n):
            a, b = low + (high - low) * k / n, low + (high - low) * (k + 1) / n
            piece = clipped(list(zip(points, spots, strict=True)), axis, a, 1)
            piece = clipped(piece, axis, b, -1) if len(piece) > 2 else []
            if len(piece) > 2:
                spot = tuple(s for _, s in piece) if paint.spots else ()
                out.append(([p for p, _ in piece], paint._replace(spots=spot), fine))
    t.faces[start:] = out


def round_words(t: Train, words: str, x: float, z: float, r: float, tall: float, ink: Paint, font: str, most: float | None, fine: bool = False, up: float = 0.0) -> None:  # fmt: skip
    """Words on the flanks of a tank, `up` its round from its middle's height."""
    start = len(t.faces)
    written(t, words, r, x, z + up, tall, ink, font, most=most, fine=fine)
    cut_flat(t, start, 0.16)
    bent_to(t, start, z, r)


def round_medal(t: Train, good: str, x: float, z: float, r: float, size: float, rim: Paint, up: float = 0.0) -> None:  # fmt: skip
    """A good's picture painted on the flanks of a tank."""
    start = len(t.faces)
    medal(t, good, r, x, z + up, size, rim, 0.004)
    cut_flat(t, start, 0.16)
    bent_to(t, start, z, r)


def dome(t: Train, e: Era, r: float, z: float, x1: float, shell: Paint) -> None:
    """The dome over a tank's middle, or its manhole, with a walkway round it and a ladder up to that."""
    size, high = (0.42, 0.34) if e.n < 5 else (0.4, 0.2)
    t.seated(0, (z, r), [(0.0, size), (high, size), (high + 0.05, size * 0.94), (high + 0.09, size * 0.5), (high + 0.1, 0.0)], shell.shaded(0.94), 0.05, 28)  # fmt: skip
    top = z + r + high + 0.1
    with t.fine():
        t.box((-0.03, 0.03), (-size - 0.03, size + 0.03), (top - 0.02, top + 0.02), IRONWORK, 0.004)
        t.tube((0.16, 0, top - 0.03), (0.16, 0, top + 0.16), 0.045, IRONWORK, 10)
    deck = e.sill[1] + 0.02
    if e.n < 5:
        rail = 0.0 if e.n == 3 else 0.02
        for s in (-1, 1):
            y = s * (r + 0.05)
            line = [(0.5 + rail, s * (e.wide - 0.1), deck), (0.5 + rail, y, z), (0.5 + rail, s * 0.62 * r, z + 0.86 * r)]  # fmt: skip
            for w in (0.0, 0.32):
                t.pipe([(p[0] + w, p[1], p[2]) for p in line], 0.016, IRONWORK, 6, 0.3)
            for k in range(6):
                a = 0.12 + 0.76 * k / 5
                p = Vector(line[0]).lerp(Vector(line[1]), a * 1.6) if a < 0.62 else Vector(line[1]).lerp(Vector(line[2]), (a - 0.62) * 2.6)  # fmt: skip
                t.tube((p.x, p.y, p.z), (p.x + 0.32, p.y, p.z), 0.012, IRONWORK, 6)
        return
    walk = z + r + (0.1 if e.n == 5 else -0.06)
    long = 1.0 if e.n == 5 else 0.42 * x1
    grey = Paint((96, 94, 92), "iron")
    for s in (-1, 1):
        y = s * 0.55
        t.box((-long, long), tuple(sorted((y, y + s * 0.24))), (walk - 0.02, walk), grey)
        for u in (-long + 0.1, 0.0, long - 0.1):
            t.box(
                (u - 0.02, u + 0.02),
                tuple(sorted((y, y + s * 0.24))),
                (walk - 0.16, walk - 0.02),
                grey,
            )
        if e.n >= 6:
            far = y + s * 0.24
            for v in (walk + 0.26, walk + 0.5):
                t.tube((-long, far, v), (long, far, v), 0.014, grey, 6)
            for k in range(5):
                u = -long + 2 * long * k / 4
                t.tube((u, far, walk), (u, far, walk + 0.5), 0.014, grey, 6)
    for s in (-1, 1):
        x = -s * (0.95 if e.n == 5 else 1.45)
        base, over = s * (e.wide - 0.06), s * 0.8
        for w in (-0.17, 0.17):
            t.pipe([(x + w, base, deck - 0.1), (x + w, s * (r + 0.09), z - 0.1), (x + w, s * (r + 0.05), z + 0.3 * r), (x + w, over, walk)], 0.017, grey, 6, 0.25)  # fmt: skip
        for k in range(9):
            v = deck + (walk - deck) * (k + 0.4) / 9
            y = r + 0.08 if v < z + 0.3 * r else (r + 0.05) + (0.8 - r - 0.05) * (v - z - 0.3 * r) / (walk - z - 0.3 * r)  # fmt: skip
            y = (e.wide - 0.06) + (y - e.wide + 0.06) * min(1.0, (v - deck + 0.1) / (z - deck))
            t.tube((x - 0.17, s * y, v), (x + 0.17, s * y, v), 0.012, grey, 6)


# Containers --------------------------------------------------------------------------------------


def corrugated(t: Train, name: str, at: float, u: tuple[float, float], v: tuple[float, float], paint: Paint, deep: float = 0.036, step: float = 0.278, seed: float = 1.0) -> list[tuple[float, float]]:  # fmt: skip
    """A wall of a container pressed into upright waves. Gives its line (along, out of the wall) for pictures to follow."""
    plane, way = FACES[name]
    place = PLANES[plane]
    n = max(1, round((u[1] - u[0]) / step))
    step = (u[1] - u[0]) / n
    line = [(u[0], 0.0)]
    for k in range(n):
        a = u[0] + step * k
        line += [
            (a + 0.26 * step, 0.0),
            (a + 0.5 * step, -deep),
            (a + 0.76 * step, -deep),
            (a + step, 0.0),
        ]
    tint = patches(0.7, 0.1, seed)
    out = place(0, 0, way) - place(0, 0, 0)
    with t.tinted(tint):
        for (a, da), (b, db) in pairwise(line):
            t.face([place(a, v[0], at + way * da), place(b, v[0], at + way * db), place(b, v[1], at + way * db), place(a, v[1], at + way * da)], paint.shaded(1.0 if da == db else 0.93), out)  # fmt: skip
    return line


def draped(t: Train, start: int, line: Sequence[tuple[float, float]]) -> None:
    """Lays what was drawn on both sides since `start` on the waves of a container's wall, cut where they turn."""
    marks = [a for a, _ in line]

    def deep(x: float) -> float:
        for (a, da), (b, db) in pairwise(line):
            if a <= x <= b:
                return da + (db - da) * (x - a) / max(1e-9, b - a)
        return 0.0

    out = []
    for points, paint, fine in t.faces[start:]:
        s = 1 if points[0].y > 0 else -1
        low, high = min(p.x for p in points), max(p.x for p in points)
        cuts = [low, *(m for m in marks if low + 1e-6 < m < high - 1e-6), high]
        spots = paint.spots or ((0.0, 0.0),) * len(points)
        for a, b in pairwise(cuts):
            piece = clipped(list(zip(points, spots, strict=True)), 0, a, 1)
            piece = clipped(piece, 0, b, -1) if len(piece) > 2 else []
            if len(piece) > 2:
                moved = [Vector((p.x, p.y + s * deep(p.x), p.z)) for p, _ in piece]
                spot = tuple(c for _, c in piece) if paint.spots else ()
                out.append((moved, paint._replace(spots=spot), fine))
    t.faces[start:] = out


def container(t: Train, look: Look, x: tuple[float, float], foot: float, wide: float = 1.219, high: float = 2.59, big: bool = True, code: str = "RHBU") -> None:  # fmt: skip
    """A steel container in the good's colour, its name in big letters across the waves of its sides and its picture beside it."""
    paint, frame = look.paint, look.paint.shaded(0.82)
    seed = look.dice(f"{x[0]:.1f}").uniform(0, 60)
    x0, x1 = x
    z0, z1 = foot, foot + high
    post = 0.13
    at = wide - 0.012
    with t.both_sides():
        line = corrugated(
            t, "left", at, (x0 + post, x1 - post), (z0 + 0.15, z1 - 0.1), paint, seed=seed
        )
        t.box((x0, x1), (wide - 0.1, wide), (z0, z0 + 0.155), frame, 0.008)
        t.box((x0, x1), (wide - 0.07, wide), (z1 - 0.1, z1 - 0.01), frame, 0.008)
        for a in (x0, x1 - post):
            t.box((a, a + post), (wide - 0.14, wide), (z0, z1), frame, 0.01)
            for v in (z0, z1 - 0.118):
                t.box((a - 0.004, a + 0.178) if a == x0 else (a + post - 0.178, a + post + 0.004), (wide - 0.16, wide + 0.004), (v - 0.002, v + 0.12), BLACK, 0.012)  # fmt: skip
        for m in (-0.95, 0.95) if x1 - x0 > 5 else ():
            u = (x0 + x1) / 2 + m
            t.box(
                (u - 0.18, u + 0.18), (wide - 0.002, wide + 0.003), (z0 + 0.02, z0 + 0.135), SOOTY
            )
    corrugated(t, "top", z1 - 0.02, (x0 + 0.1, x1 - 0.1), (-wide + 0.06, wide - 0.06), paint.shaded(0.94), 0.02, 0.209, seed + 5)  # fmt: skip
    for w, u in ((-1, x0), (1, x1)):
        name = "back" if w < 0 else "front"
        t.box(
            tuple(sorted((u - w * 0.1, u))),
            (-wide + 0.1, wide - 0.1),
            (z0, z0 + 0.15),
            frame,
            0.008,
        )
        t.box(
            tuple(sorted((u - w * 0.1, u))),
            (-wide + 0.1, wide - 0.1),
            (z1 - 0.12, z1),
            frame,
            0.008,
        )
        if w > 0:
            corrugated(
                t,
                name,
                u - 0.02,
                (-wide + 0.13, wide - 0.13),
                (z0 + 0.14, z1 - 0.11),
                paint,
                0.045,
                0.25,
            )
            continue
        for y in (-0.55, 0.55):
            t.box((u + 0.03, u + 0.06), (y - 0.535, y + 0.535), (z0 + 0.13, z1 - 0.1), paint.shaded(0.97), 0.01)  # fmt: skip
            for v in (-0.3, 0.24):
                t.tube((u + 0.0, y + v, z0 + 0.05), (u + 0.0, y + v, z1 - 0.06), 0.018, Paint((176, 176, 172), "metal"), 8)  # fmt: skip
                with t.fine():
                    t.box((u - 0.02, u + 0.01), (y + v, y + v + 0.26), (z0 + 1.0, z0 + 1.03), Paint((176, 176, 172), "metal"))  # fmt: skip
        small = ((f"{code} {look.number:04d}21 {look.number % 9}", 0.1), ("MAX GROSS 30 480 kg", 0.05), ("TARE 3 780 kg", 0.05))  # fmt: skip
        for k, (words, tall) in enumerate(small):
            with t.fine():
                t.lettering(words, "back", u + 0.026, (-0.55, z1 - 0.36 - 0.13 * k), tall, look.print, "narrow", curves=1)  # fmt: skip
    middle, long = (x0 + x1) / 2, x1 - x0
    r = 0.78 if big else 0.6
    tall = 0.86 if big else 0.52
    start = len(t.faces)
    ink = Look(look.good, look.name, look.paint, look.ink, None, look.number)
    lean = Era(7, 0, 0, 0, 0, (0, 0), 0, (0, 0), 0, 0)
    if long > 5:
        zone = (x0 + 0.5, x1 - 2 * r - 0.75)
        if look.board:
            patch(t, at, (x0 + 0.42, x1 - 0.42), (z0 + high / 2 - 0.72, z0 + high / 2 + 0.72), look.board, 0.003)  # fmt: skip
        named(t, ink, lean, at + 0.004, zone, z0 + high / 2, tall, False, "block", 0.94)
        medal(
            t, look.good, at + 0.004, x1 - 0.55 - r, z0 + high / 2 + 0.02, r, look.rim, 0.004, 0.08
        )
    else:
        named(t, ink, lean, at + 0.002, (x0 + 0.3, x1 - 0.3), z1 - 0.62, tall, False, "block", 0.9)
        medal(t, look.good, at + 0.002, middle, z0 + 0.3 + r, r, look.rim, 0.004, 0.08)
    small_print(t, (f"{code} {look.number:04d}21 {look.number % 9}", "22G1" if long < 7 else "42G1"), at + 0.004, x1 - 1.5, z1 - 0.26, 0.085, look.print)  # fmt: skip
    draped(t, start, line)


def container_flat(t: Train, e: Era, look: Look, twins: bool) -> None:
    """A bogie flat with one long container or two short ones locked on it."""
    deck = e.sill[1]
    x1 = e.half
    steel = Paint((112, 60, 46), "matte") if e.n == 7 else BLACK
    with t.both_sides():
        t.box((-x1 + 0.04, x1 - 0.04), (e.wide - 0.24, e.wide - 0.1), (deck - 0.02, deck + 0.05), steel, 0.01)  # fmt: skip
    for k in range(-5, 6):
        u = k * x1 / 5.6
        t.box(
            (u - 0.07, u + 0.07),
            (-e.wide + 0.12, e.wide - 0.12),
            (deck - 0.06, deck + 0.03),
            steel,
            0.006,
        )
    foot = deck + 0.07
    if twins:
        long = min(6.058, x1 - 0.12)
        for w in (-1, 1):
            container(
                t, look, tuple(sorted((w * 0.06, w * (0.06 + long - 0.05)))), foot, big=e.n == 7
            )
    else:
        container(t, look, (-6.096, 6.096), foot)
    for w in (-1, 1):
        t.box(tuple(sorted((w * (x1 - 0.3), w * x1))), (-e.wide + 0.1, e.wide - 0.1), (deck - 0.02, deck + 0.02), steel)  # fmt: skip


# Sliding walls and hoppers of the later years -----------------------------------------------------


def sliding_van(t: Train, e: Era, look: Look) -> None:
    """A van whose sides are two walls of smooth aluminium that slide past each other, painted all over with the good."""
    paint = look.paint
    foot, top, x1, at = e.floor - 0.06, e.eaves, e.half, e.wide - 0.02
    silver = Paint((186, 188, 190), "metal")
    seed = look.dice().uniform(0, 50)
    for s in (-1, 1):
        with on_side(t, s):
            for a, b, y in ((-x1 + 0.1, 0.02, at + 0.03), (-0.02, x1 - 0.1, at)):
                with t.tinted(patches(0.9, 0.06, seed)):
                    t.wall("left", y, (a, b), (foot, top - 0.14), paint, (), (0.8, 0.8))
                for u in (a + 0.03, b - 0.03):
                    t.box((u - 0.03, u + 0.03), (y - 0.03, y + 0.012), (foot, top - 0.14), silver, 0.006)  # fmt: skip
                n = 4
                for k in range(1, n):
                    u = a + (b - a) * k / n
                    t.box((u - 0.012, u + 0.012), (y - 0.01, y + 0.005), (foot, top - 0.14), paint.shaded(0.86))  # fmt: skip
                for v in (foot + 0.05, top - 0.19):
                    t.box((a, b), (y - 0.01, y + 0.014), (v - 0.04, v + 0.04), silver, 0.006)
                with t.fine():
                    t.box(((a + b) / 2 - 0.08, (a + b) / 2 + 0.08), (y, y + 0.05), (foot + 0.12, foot + 0.36), BLACK, 0.01)  # fmt: skip
    with t.both_sides():
        t.box((-x1, x1), (at - 0.12, e.wide + 0.03), (top - 0.12, top), silver, 0.012)
        t.box((-x1, x1), (at - 0.12, e.wide + 0.03), (foot - 0.09, foot - 0.02), BLACK, 0.01)
    for w in (-1, 1):
        u = w * x1
        end_wall(t, e, w, u - w * 0.02, paint.shaded(0.8), foot - 0.05)
        for y in (-0.95, -0.35, 0.35, 0.95):
            t.box(tuple(sorted((u - w * 0.02, u + w * 0.03))), (y - 0.05, y + 0.05), (foot, top + 0.05), paint.shaded(0.72), 0.01)  # fmt: skip
        ladder(t, u, w * (e.wide - 0.35), (foot - 0.3, 2.6), w, Paint((214, 186, 60)))
    roof(t, e, Paint((176, 178, 180), "matte"), seams=1.6, ribs=True, seed=seed)
    r = 0.98
    left, right = (-x1 + 0.35, -0.3), (0.3, x1 - 0.3)
    if look.board:
        patch(t, at, (-x1 + 0.2, -0.1), ((foot + top) / 2 - 0.7, (foot + top) / 2 + 0.74), look.board, 0.004)  # fmt: skip
    ink = Look(look.good, look.name, look.paint, look.ink, None, look.number)
    named(t, ink, e, at + 0.004, left, (foot + top) / 2 + 0.02, 0.95, False, "block", 0.92)
    medal(t, look.good, at + 0.034, (right[0] + right[1]) / 2 + 0.7, (foot + top) / 2 - 0.02, r, look.rim, 0.006, 0.07)  # fmt: skip
    marks_of(t, e, look, at + 0.002, left[0], foot + 0.4)


def covered_hopper(t: Train, e: Era, look: Look) -> None:
    """A hopper under a roof for grain and powders: sides bent in towards the outlets under it, a walkway and round or long hatches on
    top, the name and a picture on its side."""
    paint = look.paint
    seed = look.dice().uniform(0, 50)
    x1, wide = e.half, e.wide
    slope = 0.9 if e.n == 5 else 1.45 if e.n == 6 else 1.7
    knee, top = 1.72 if e.n > 5 else 1.62, e.eaves + (0.05 if e.n == 5 else 0.2)
    crown = top + 0.36
    out = e.sill[1] + 0.02
    at = wide - 0.03
    inner = 0.62
    bays = 2 if e.n == 5 else 3
    upper = [
        (-at, top),
        (-0.62 * at, crown - 0.06),
        (0.0, crown),
        (0.62 * at, crown - 0.06),
        (at, top),
    ]
    ribs = paint.shaded(0.88)
    reach = lambda z: x1 - 0.08 - slope * max(0.0, (top - 0.25 - z) / (top - 0.25 - out))
    with t.both_sides(), t.tinted(patches(0.6, 0.09, seed)):
        n = 8 if e.n == 5 else 12
        for z0, z1 in ((knee, (knee + top - 0.25) / 2), ((knee + top - 0.25) / 2, top - 0.25), (top - 0.25, top)):  # fmt: skip
            a0, a1 = reach(z0), reach(z1)
            for k in range(n):
                f, g = 2 * k / n - 1, 2 * (k + 1) / n - 1
                t.face([(a0 * f, at, z0), (a0 * g, at, z0), (a1 * g, at, z1), (a1 * f, at, z1)], paint, (0, 1, 0))  # fmt: skip
        a = reach(knee)
        t.face([(-a, at, knee), (a, at, knee), (a - 0.25, inner, out), (-a + 0.25, inner, out)], paint.shaded(0.8), (0, 1, -0.6))  # fmt: skip
    with t.both_sides():
        if e.n < 7:
            for k in range(1, n):
                u = (x1 - 0.1) * (2 * k / n - 1)
                foot = knee if abs(u) < reach(knee) else top - 0.25 - (x1 - 0.08 - abs(u)) * (top - 0.25 - out) / slope  # fmt: skip
                t.sheet("top", [(u - 0.045, at - 0.004), (u + 0.045, at - 0.004), (u + 0.02, wide + 0.01), (u - 0.02, wide + 0.01)], (max(knee, foot), top - 0.03), ribs)  # fmt: skip
        t.box(
            (-x1 + 0.06, x1 - 0.06), (at - 0.05, wide + 0.014), (top - 0.07, top + 0.02), ribs, 0.01
        )
        for w in (-1, 1):
            t.box(
                tuple(sorted((w * (x1 - 0.14), w * (x1 - 0.04)))),
                (at - 0.1, at),
                (out, top),
                ribs,
                0.01,
            )
    for w in (-1, 1):
        za, zb = top, out
        t.face([(w * (x1 - 0.08), -at, za), (w * (x1 - 0.08), at, za), (w * (x1 - 0.08), at, za - 0.25), (w * (x1 - 0.08), -at, za - 0.25)], paint, (w, 0, 0))  # fmt: skip
        t.face([(w * (x1 - 0.08), -at, za - 0.25), (w * (x1 - 0.08), at, za - 0.25), (w * reach(zb), at, zb), (w * reach(zb), -at, zb)], paint.shaded(0.75), (w, 0, -0.6))  # fmt: skip
        gable = [*upper]
        t.sheet(
            "front", gable, tuple(sorted((w * (x1 - 0.1), w * (x1 - 0.07)))), paint.shaded(0.92)
        )
        t.box(tuple(sorted((w * (x1 - 0.12), w * (x1 - 0.02)))), (-wide + 0.05, wide - 0.05), (out - 0.02, out + 0.05), ribs, 0.008)  # fmt: skip
        ladder(
            t,
            w * (x1 - 0.04),
            w * (wide - 0.35),
            (out - 0.3, top + 0.2),
            w,
            IRONWORK,
            over=0.2,
            rungs=8,
        )
    with t.tinted(patches(0.6, 0.1, seed + 3)):
        n = 8
        for k in range(n):
            a, b = (
                (-x1 + 0.05) + (2 * x1 - 0.1) * k / n,
                (-x1 + 0.05) + (2 * x1 - 0.1) * (k + 1) / n,
            )
            for (y0, z0), (y1, z1) in pairwise(upper):
                t.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], paint.shaded(0.96), (0, y0 + y1, 2))  # fmt: skip
    grey = Paint((112, 110, 106), "iron")
    for s in (-1, 1):
        y = s * (0.52 if e.n > 5 else 0.62)
        t.box((-x1 + 0.12, x1 - 0.12), tuple(sorted((y, y + s * 0.3))), (crown + 0.03, crown + 0.05), grey)  # fmt: skip
        for k in range(7):
            u = (x1 - 0.3) * (2 * k / 6 - 1)
            t.box(
                (u - 0.02, u + 0.02),
                tuple(sorted((y, y + s * 0.3))),
                (crown - 0.12, crown + 0.03),
                grey,
            )
    if e.n == 6:
        t.box(
            (-x1 + 0.4, x1 - 0.4),
            (-0.3, 0.3),
            (crown - 0.01, crown + 0.07),
            paint.shaded(0.86),
            0.02,
        )
        for k in range(8):
            u = (x1 - 0.7) * (2 * k / 7 - 1)
            t.box((u - 0.04, u + 0.04), (-0.38, 0.38), (crown + 0.06, crown + 0.1), IRONWORK, 0.006)
    else:
        for k in range(4 if e.n == 7 else 3):
            u = (x1 - 1.0) * (2 * k / (3 if e.n == 7 else 2) - 1)
            t.turned((u, 0, crown - 0.03), (u, 0, 9), [(0, 0.3), (0.1, 0.3), (0.1, 0.34), (0.13, 0.33), (0.17, 0.16), (0.18, 0.0)], paint.shaded(0.84), 20, caps=False)  # fmt: skip
            with t.fine():
                t.tube((u - 0.36, 0, crown + 0.13), (u + 0.36, 0, crown + 0.13), 0.016, IRONWORK, 6)
    span = reach(out) - 0.1
    for k in range(bays):
        a, b = -span + 2 * span * k / bays + 0.12, -span + 2 * span * (k + 1) / bays - 0.12
        m = (a + b) / 2
        for s in (-1, 1):
            t.face([(a, s * inner, out), (b, s * inner, out), (m + 0.28, s * 0.36, 0.42), (m - 0.28, s * 0.36, 0.42)], paint.shaded(0.66), (0, s, -0.5))  # fmt: skip
        for w, u in ((-1, a), (1, b)):
            t.face([(u, -inner, out), (u, inner, out), (m + w * 0.28, 0.36, 0.42), (m + w * 0.28, -0.36, 0.42)], paint.shaded(0.6), (w, 0, -0.5))  # fmt: skip
        t.box((m - 0.32, m + 0.32), (-0.42, 0.42), (0.36, 0.44), BLACK, 0.008)
        with t.fine():
            t.tube((m, -0.6, 0.4), (m, 0.6, 0.4), 0.02, IRONWORK, 8)
    face = wide + 0.012 if e.n < 7 else at
    r = 0.56 if e.n == 5 else 0.68
    room = reach(knee + 0.3) - 0.1
    z = (knee + top) / 2
    if look.board:
        half = room - 0.1
        sign_board(t, face - 0.01, (-half, half - 2 * r - 0.15), (z - 0.36, z + 0.36), look.board, look.ink, 0.014, 0.03)  # fmt: skip
        ink = Look(look.good, look.name, look.paint, look.ink, None, look.number)
        named(
            t,
            ink,
            e,
            face + 0.004,
            (-half, half - 2 * r - 0.15),
            z,
            0.46 if e.n == 5 else 0.52,
            False,
        )
    else:
        named(t, look, e, face if e.n < 7 else at, (-room + 0.1, room - 2 * r - 0.2), z, 0.5 if e.n == 5 else 0.72)  # fmt: skip
    medal(t, look.good, face, room - r - 0.05, z, r, look.rim, 0.012)
    marks_of(t, e, look, at, -room + 0.05, top - 0.24)
