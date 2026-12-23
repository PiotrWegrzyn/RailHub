"""The concrete bridge of the trial's double line, in metres, after the viaduct at Langwies of 1914: slender pairs of arched ribs
with thin posts on them that carry the deck. It is measured and placed as `bridges.py` says.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import pairwise
from typing import NamedTuple

from bridges import DECK, FOOT, HALF, SUNK, Bridge, deck, rise
from building_kit import Paint, cuts
from train_kit import patches

CONCRETE = Paint((210, 193, 162), "matte")
FAIR = Paint((218, 204, 176), "matte")
"""The parapets and their caps, rubbed smooth."""
LEDGE = Paint((188, 164, 126), "matte")
"""The tops of what lies in the shade of the deck, which only the blue sky lights."""
SEAM = 0.88
"""How dark the marks of the boards are that it was cast between."""
BAY = 2.4
RIB = (3.85, 4.75)
"""Between which distances from the middle each rib stands."""
SLAB = DECK - 0.42
"""The underside of the deck over the line of the track."""


class Rib(NamedTuple):
    """An arch: its middle, half its span, how high it springs and how thick it is at its crown and at its feet."""

    x: float
    half: float
    spring: float
    crown: float
    foot: float

    def at(self, t: float) -> tuple[float, float, float]:
        """Its middle line and thickness `t` of the way from the crown, -1 to 1. It touches the deck, sloping or not, at its
        crown."""
        x = self.x + t * self.half
        top = rise(x) + SLAB - 0.1 - self.crown / 2
        thick = self.crown + (self.foot - self.crown) * t * t
        return x, top - (top - self.spring) * abs(t) ** 2.1, thick

    def over(self, x: float) -> float:
        """The top of the rib there."""
        _, z, thick = self.at((x - self.x) / self.half)
        near, far = (
            self.at((x - 0.05 - self.x) / self.half),
            self.at((x + 0.05 - self.x) / self.half),
        )
        steep = (far[1] - near[1]) / 0.1
        return z + thick / 2 * math.hypot(1.0, steep)


RIBS = (
    Rib(0.0, 21.6, 1.0, 0.8, 1.3),
    Rib(34.8, 10.9, 0.7, 0.62, 0.95),
    Rib(57.1, 9.1, 0.4, 0.55, 0.8),
)
PIERS = ((22.8, 1.5), (46.8, 1.3))
ABUTMENT = 67.2


def concrete_bridge(quick: bool = False) -> None:
    b = Bridge()
    for way in (1, -1):
        for k, rib in enumerate(RIBS):
            if k or way > 0:
                arch(b, rib._replace(x=way * rib.x))
        for x, thick in PIERS:
            pier(b, way * x, thick)
        abutment(b, way)
    edge(b)
    b.bed((-FOOT + 0.2, FOOT - 0.2))
    if not quick:
        b.drop_hidden()
    b.save("bridge_concrete")


@contextmanager
def cast(b: Bridge, seed: float) -> Iterator[None]:
    """What is drawn in here is a little lighter and darker from place to place, as concrete dries."""
    with b.tinted(patches(2.2, 0.09, seed)):
        yield


def arch(b: Bridge, rib: Rib) -> None:
    n = max(16, round(2 * rib.half / 1.3))
    line = [rib.at(2 * i / n - 1) for i in range(n + 1)]
    ways = []
    for i in range(n + 1):
        (u, v, _), (s, t, _) = line[max(0, i - 1)], line[min(n, i + 1)]
        long = math.hypot(s - u, t - v)
        ways.append(((v - t) / long, (s - u) / long))
    marks = [x for x in grid(rib.x - rib.half + 0.7, rib.x + rib.half - 0.7)]
    for side in (-1, 1):
        y0, y1 = sorted(side * y for y in RIB)
        sections = [
            [
                (x + sign * h[0] * thick / 2, y, z + sign * h[1] * thick / 2)
                for sign, y in ((-1, y0), (-1, y1), (1, y1), (1, y0))
            ]
            for (x, z, thick), h in zip(line, ways, strict=True)
        ]
        with cast(b, 3.0 + side), b.ledged(LEDGE):
            b.loft(sections, CONCRETE)
        with cast(b, 9.0 + side):
            for x in marks:
                foot, head = rib.over(x) - 0.12, rise(x) + SLAB
                if head - foot > 0.6:
                    post(b, x, (y0 + 0.17, y1 - 0.17), foot, head)
            for (u, _, _), (s, _, _) in pairwise(line):
                for a, c in pairwise(cuts(u, s, 0.7)):
                    if rise((a + c) / 2) + SLAB - rib.over((a + c) / 2) < 0.62:
                        web(b, rib, (a, c), (y0 + 0.1, y1 - 0.1))
        with b.fine():
            for share in (-0.17, 0.17):
                for (p, q), (g, h) in zip(pairwise(line), pairwise(ways), strict=True):
                    spots = []
                    for (x, z, thick), v, more in (
                        (p, g, 0.0),
                        (q, h, 0.0),
                        (q, h, 0.045),
                        (p, g, 0.045),
                    ):
                        off = share * thick + more
                        spots.append((x + v[0] * off, y0 - 0.002, z + v[1] * off))
                    b.face(spots, CONCRETE.shaded(SEAM), (0, -1, 0))
    for k, x in enumerate(marks):
        head = rise(x) + SLAB
        if head - rib.over(x) > 0.6:
            b.box((x - 0.16, x + 0.16), (-RIB[0] + 0.1, RIB[0] - 0.1), (head - 0.5, head), CONCRETE)
        if k % 2 == 0:
            _, z, thick = rib.at((x - rib.x) / rib.half)
            b.box(
                (x - 0.25, x + 0.25),
                (-RIB[0] - 0.1, RIB[0] + 0.1),
                (z - 0.3 * thick, z + 0.3 * thick),
                CONCRETE,
            )


def upright(
    b: Bridge, x: tuple[float, float], y: tuple[float, float], z: tuple[float, float], paint: Paint
) -> None:
    """A post or a flat buttress, cut into lengths so that only its ends lie in the shade of what they meet."""
    rows = [
        [(x[0], y[0], h), (x[1], y[0], h), (x[1], y[1], h), (x[0], y[1], h)] for h in cuts(*z, 0.9)
    ]
    b.loft(rows, paint, caps=False)


def grid(low: float, high: float) -> list[float]:
    """The bays of the bridge between two places: a post, a console and a pillar of the parapet stand at each."""
    return [BAY * k for k in range(math.ceil(low / BAY), math.floor(high / BAY) + 1)]


def post(b: Bridge, x: float, y: tuple[float, float], foot: float, head: float) -> None:
    """A thin post on a rib, spread at its head under the deck."""
    upright(b, (x - 0.2, x + 0.2), y, (foot, head), CONCRETE)
    for side in (-1, 1):
        wing = [(x + side * 0.2, head - 0.5), (x + side * 0.5, head), (x + side * 0.2, head)]
        b.sheet("side", wing if side > 0 else wing[::-1], y, CONCRETE)


def web(b: Bridge, rib: Rib, x: tuple[float, float], y: tuple[float, float]) -> None:
    """The wall between a rib and the deck about its crown, where there is no room for posts."""
    (a, c), (y0, y1) = x, y
    for v, way in ((y0, -1), (y1, 1)):
        wall = [
            (a, v, rib.over(a) - 0.1),
            (c, v, rib.over(c) - 0.1),
            (c, v, rise(c) + SLAB),
            (a, v, rise(a) + SLAB),
        ]
        b.face(wall, CONCRETE, (0, way, 0))


def pier(b: Bridge, x: float, thick: float) -> None:
    """A wall across the track where two arches meet, on a block that takes their thrust, with a refuge for the gang at its
    head."""
    out, top = HALF - 0.35, deck(x) - 0.45
    with cast(b, x):
        for low, high in pairwise(cuts(0.6, top, 1.6)):
            lean = [0.028 * (top - z) for z in (low, high)]
            rows = [
                [
                    (x + s * (thick / 2 + e), t * (out + e), z)
                    for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                ]
                for z, e in zip((low, high), lean, strict=True)
            ]
            b.loft(rows, CONCRETE, caps=False)
            with b.fine():
                for e, z in ((lean[1], high),):
                    y = -out - e - 0.003
                    b.face(
                        [
                            (x - thick / 2 - e, y, z - 0.05),
                            (x + thick / 2 + e, y, z - 0.05),
                            (x + thick / 2 + e, y, z),
                            (x - thick / 2 - e, y, z),
                        ],
                        CONCRETE.shaded(SEAM),
                        (0, -1, 0),
                    )
                    u = x - thick / 2 - e - 0.003
                    b.face(
                        [
                            (u, -out - e, z - 0.05),
                            (u, out + e, z - 0.05),
                            (u, out + e, z),
                            (u, -out - e, z),
                        ],
                        CONCRETE.shaded(SEAM),
                        (-1, 0, 0),
                    )
        wide = thick / 2 + 1.35
        with b.ledged(LEDGE):
            for z, step in (((SUNK, 0.95), 0.0), ((0.95, 1.45), 0.4)):
                across = (x - wide + 1.2 * step, x + wide - 1.2 * step)
                along = (-out - 0.75 + step, out + 0.75 - step)
                b.box(across, along, z, CONCRETE)
        for face in (-1, 1):
            strip = tuple(sorted((face * (out - 0.1), face * (out + 0.2))))
            upright(b, (x - 0.42, x + 0.42), strip, (1.4, top), FAIR)
    for face in (-1, 1):
        with b.moved(x, 0, 0, 0 if face < 0 else 180), b.even():
            refuge(b, deck(x))
    rng = random.Random(round(x * 10))
    spots = [(x - wide - rng.uniform(0.02, 0.3), rng.uniform(-5.6, 5.6)) for _ in range(16)]
    spots += [(x + rng.uniform(-wide, wide), -out - 0.8 - rng.uniform(0, 0.25)) for _ in range(6)]
    b.grass(spots, round(x * 7))


def refuge(b: Bridge, z: float) -> None:
    """A bay in the parapet over a pier, on two steps of corbels, where a man stands aside while a train passes."""
    for k, (out, half) in enumerate(((0.35, 1.0), (0.75, 1.3))):
        low = z - 1.0 + 0.34 * k
        b.box((-half, half), (-HALF - out, -HALF + 0.3), (low, low + 0.36), CONCRETE, 0.03, FAIR)
    b.box((-1.6, 1.6), (-HALF - 1.1, -HALF + 0.3), (z - 0.32, z + 0.02), FAIR, 0.04, FAIR)
    for a, c, y0, y1 in (
        (-1.5, 1.5, -HALF - 1.0, -HALF - 0.76),
        (-1.5, -1.26, -HALF - 0.76, -HALF + 0.05),
        (1.26, 1.5, -HALF - 0.76, -HALF + 0.05),
    ):
        b.box((a, c), (y0, y1), (z + 0.02, z + 1.1), CONCRETE)
        b.box((a - 0.06, c + 0.06), (y0 - 0.06, y1 + 0.06), (z + 1.1, z + 1.24), FAIR, 0.03)


def edge(b: Bridge) -> None:
    """The edge of the deck from one foot to the other: a cornice on consoles and a low parapet of panels between pillars."""
    ends = (-FOOT + 0.9, FOOT - 0.9)
    marks = [ends[0], *grid(ends[0] + 0.8, ends[1] - 0.8), ends[1]]
    piers = [s * x for x, _ in PIERS for s in (-1, 1)]
    line = [(-0.62, -0.42), (0.0, -0.42), (0.06, -0.34), (0.2, -0.3), (0.2, -0.1), (0.0, -0.04)]
    with b.both_sides(), cast(b, 5.0), b.following(), b.moved(0, -HALF, DECK):
        with b.ledged(LEDGE):
            for run in pairwise(marks):
                b.moulding(run, line, FAIR, (0, 0), 1.3)
        for a, c in pairwise(marks):
            middle = (a + c) / 2
            if any(abs(middle - x) < 1.3 for x in piers):
                continue
            b.box((a, c), (0.0, 0.26), (-0.06, 0.95), CONCRETE)
            b.box((a, c), (-0.05, 0.31), (0.95, 1.08), FAIR, 0.025)
            with b.slight():
                for z in (0.12, 0.8):
                    b.box((a + 0.15, c - 0.15), (-0.045, 0.0), (z, z + 0.07), FAIR)
        for x in marks[1:-1]:
            if any(abs(x - at) < 1.5 for at in piers):
                continue
            b.box((x - 0.16, x + 0.16), (-0.07, 0.3), (-0.05, 1.0), FAIR, 0.02)
            if abs(x) < ABUTMENT:
                bracket = [
                    (0.6, -0.95),
                    (0.6, -0.42),
                    (-0.02, -0.42),
                    (-0.02, -0.52),
                    (0.3, -0.68),
                ]
                b.sheet("front", bracket, (x - 0.13, x + 0.13), CONCRETE)
        for a, c in pairwise(marks):
            b.box((a, c), (0.26, 0.62), (0.0, 0.3), CONCRETE)
    for side in (-1, 1):
        with b.moved(0, 0, 0, 0 if side < 0 else 180):
            for way in (-1, 1):
                with b.moved(way * (FOOT - 0.6), -HALF + 0.12, 0):
                    b.box((-0.55, 0.55), (-0.5, 0.5), (-0.3, 1.75), CONCRETE, 0.04, FAIR)
                    b.box((-0.66, 0.66), (-0.61, 0.61), (1.75, 1.95), FAIR, 0.05)


def abutment(b: Bridge, way: int) -> None:
    """The solid end of a ramp: a wall with shallow panels in it from the last arch down to the foot."""
    end = FOOT - 0.9
    face, y = way * ABUTMENT, -HALF + 0.12
    x0, x1 = sorted((face, way * end))
    with b.both_sides(), cast(b, 40 + way):
        for a, c in pairwise(cuts(x0, x1, BAY)):
            wall = [
                (a, y, SUNK),
                (c, y, SUNK),
                (c, y, rise(c) + SLAB + 0.1),
                (a, y, rise(a) + SLAB + 0.1),
            ]
            b.face(wall, CONCRETE, (0, -1, 0))
        for x in grid(x0 + 0.6, x1 - 0.6):
            top = rise(x) + SLAB
            if top > 0.5:
                b.box((x - 0.2, x + 0.2), (y - 0.1, y), (SUNK, top), FAIR, 0.02)
        with b.fine():
            for z in (0.8, 1.6, 2.4):
                run = [x for x in cuts(x0, x1, 0.6) if rise(x) + SLAB > z]
                for a, c in pairwise(run):
                    strip = [
                        (a, y - 0.002, z),
                        (c, y - 0.002, z),
                        (c, y - 0.002, z + 0.05),
                        (a, y - 0.002, z + 0.05),
                    ]
                    b.face(strip, CONCRETE.shaded(SEAM), (0, -1, 0))
        rng = random.Random(800 + way)
        foot = [(rng.uniform(x0, x1), y - rng.uniform(0.1, 0.5)) for _ in range(40)]
        b.grass(foot, 810 + way)
    with b.moved(face, 0, 0, -90 * way), cast(b, 50 + way):
        top = deck(ABUTMENT) - 0.4
        for a, c in pairwise(cuts(-HALF + 0.12, HALF - 0.12, 2.2)):
            b.face([(a, 0, SUNK), (c, 0, SUNK), (c, 0, top), (a, 0, top)], CONCRETE, (0, -1, 0))
        with b.ledged(LEDGE):
            b.box((-HALF - 0.1, HALF + 0.1), (-1.1, 0), (SUNK, 0.75), CONCRETE)


BUILDS = {"bridge_concrete": concrete_bridge}
