"""What the trial's brick and stone stations are built of besides `station_kit`: openings under arches, mouldings, boards cut
into scallops, roofs of slate and of sheet metal, platforms of flagstones, ironwork and beds of flowers, in metres.

A `Masonry` is a `Station`, so its walls are drawn the same way, each as if it faced the viewer.
"""

from __future__ import annotations

import math
import os
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from itertools import pairwise
from typing import NamedTuple

from building_kit import (
    FOLIAGE,
    GLASS,
    IRON,
    STEP,
    Hole,
    beside,
    clipped,
    cuts,
    edges,
    small,
)
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from station_kit import BLIND, Station, between
from train_kit import SEE_THROUGH, Outline, Paint, Point, _in_sight, _lookouts, arc
from train_people import Look

FLOOR = 0.9
"""How high a platform stands over the ground."""
EDGE = -6.0
"""Where the edge of the platform by the house lies: the middle of its track is 1.6 m further out."""
AHEAD = (0, -1, 0)
"""The way the face of a wall looks while it is drawn."""

FLAG = Paint((152, 139, 114), "matte")
COPING = Paint((208, 190, 152), "matte")
LEAD = Paint((96, 100, 108), "matte")
DARK = Paint((60, 72, 84), "matte")
"""What a thin bar before a window melts into from afar."""


Oblong = tuple[float, float, float, float]
"""From where to where across and from where to where up, or back."""


class Opening(NamedTuple):
    """A window or a doorway: its middle, its foot, how wide it is and how high up to its crown, and how much of that its arch
    rises: nothing under a flat lintel, half its width when round and more when pointed."""

    x: float
    z: float
    wide: float
    tall: float
    rise: float = 0.0

    @property
    def top(self) -> float:
        return self.z + self.tall

    @property
    def spring(self) -> float:
        """Where its arch starts."""
        return self.top - self.rise

    @property
    def hole(self) -> Hole:
        """The oblong round it, for `panel`."""
        return self.x - self.wide / 2, self.x + self.wide / 2, self.z, self.top

    def head(self, out: float = 0.0, n: int = 8) -> Outline:
        """The line of its arch from left to right in n pieces, `out` metres outside it or, below nothing, inside it."""
        half = self.wide / 2
        if self.rise <= 0:
            return [(self.x - half - out, self.top + out), (self.x + half + out, self.top + out)]
        if self.rise <= half + 1e-6:
            r = (half**2 + self.rise**2) / (2 * self.rise)
            reach = half / r if out >= 0 else (half + out) / (r + out)
            lean = math.asin(min(1.0, reach))
            turns = [lean * (2 * i / n - 1) for i in range(n + 1)]
            low = self.top - r
            return [
                (self.x + (r + out) * math.sin(t), low + (r + out) * math.cos(t)) for t in turns
            ]
        r = (half**2 + self.rise**2) / (2 * half)
        off, k = r - half, max(1, n // 2)
        lean = math.acos(off / (r + out))
        side = [
            (
                off - (r + out) * math.cos(lean * i / k),
                self.spring + (r + out) * math.sin(lean * i / k),
            )
            for i in range(k + 1)
        ]
        return [(self.x + u, v) for u, v in side] + [(self.x - u, v) for u, v in side[-2::-1]]

    def outline(self, inset: float = 0.0, n: int = 8) -> Outline:
        """All round it, anticlockwise from its lower left corner, drawn in by so much on every side."""
        low, half = self.z + inset, self.wide / 2 - inset
        return [
            (self.x - half, low),
            (self.x + half, low),
            *reversed(self.head(-inset, n)),
        ]

    def crown(self, x: float, inset: float = 0.0) -> float:
        """How high it reaches at x."""
        for (a, b), (c, d) in pairwise(self.head(-inset, 24)):
            if a - 1e-6 <= x <= c + 1e-6:
                return b + (d - b) * (x - a) / max(1e-9, c - a)
        return self.spring


class Masonry(Station):
    """A station of brick or stone."""

    def drop_hidden(self, low: float = 20.0, hands: int = 4) -> None:
        """As the station's own, but from no lower than the scene's camera ever looks, and shared out among a few processes,
        since it is most of the work of a build."""
        lookouts, trees = _lookouts(low), {}
        for fine in (False, True):
            points, polys = [], []
            for corners, paint, up_close in self.faces:
                if paint.finish not in SEE_THROUGH and (fine or not up_close):
                    polys.append(range(len(points), len(points) + len(corners)))
                    points += corners
            trees[fine] = BVHTree.FromPolygons(points, polys)
        sheets = {id(paint) for paint in self._sheets}
        works = []
        for hand in range(hands):
            out, in_ = os.pipe()
            child = os.fork()
            if not child:
                os.close(out)
                seen = bytes(
                    id(paint) in sheets or _in_sight(corners, trees[fine], lookouts)
                    for corners, paint, fine in self.faces[hand::hands]
                )
                with os.fdopen(in_, "wb") as pipe:
                    pipe.write(seen)
                os._exit(0)
            os.close(in_)
            works.append((child, out))
        kept = [False] * len(self.faces)
        for hand, (child, out) in enumerate(works):
            with os.fdopen(out, "rb") as pipe:
                seen = pipe.read()
            os.waitpid(child, 0)
            if len(seen) != len(self.faces[hand::hands]):
                raise RuntimeError("a process that looks for hidden faces stopped early")
            kept[hand::hands] = [bool(byte) for byte in seen]
        self.faces = [face for face, seen in zip(self.faces, kept, strict=True) if seen]

    @contextmanager
    def side(self, x: tuple[float, float], y: tuple[float, float], turn: float) -> Iterator[float]:
        """What is drawn in here stands on one wall of a house from x to x and y to y, turned as in `on_wall`, about the wall's
        middle. Gives half the wall's length."""
        wide, deep = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
        out, half = (deep, wide) if turn % 180 == 0 else (wide, deep)
        with self.moved((x[0] + x[1]) / 2, (y[0] + y[1]) / 2), self.on_wall(turn, out):
            yield half

    # Walls

    def ashlar(
        self,
        outline: Outline,
        paint: Paint,
        seed: int,
        course: float = 0.34,
        long: tuple[float, float] = (0.5, 1.1),
        holes: Sequence[Hole] = (),
        y: float = 0.0,
        spread: float = 0.07,
        joint: float = 0.5,
    ) -> None:
        """Squared stones in level courses to a convex outline (x, z), each a shade of its own and a little darker at its foot,
        with the joints between them up close."""
        rng = random.Random(seed)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        soft = 0.024

        def lay(shape: Outline, stone: Paint, tone: Callable[[float, float], float], out: float):
            piece = clipped(shape, outline)
            if piece:
                tints = tuple(tone(u, v) for u, v in piece)
                self.face([(u, y - out, v) for u, v in piece], stone._replace(tints=tints), AHEAD)

        for z0, z1 in pairwise(cuts(low, high, course)):
            near = [h for h in holes if h[2] < z1 - 1e-6 and h[3] > z0 + 1e-6]
            x = left - rng.uniform(0.0, long[0])
            while x < right - 1e-6:
                end = x + rng.uniform(*long)
                stone = paint.varied(rng, spread)
                a0, b0 = max(x, left), min(end, right)
                x = end
                if b0 - a0 < 1e-6:
                    continue
                marks = [m for h in near for m in h[2:]]
                for c, d in pairwise(cuts(z0, z1, 9.0, marks)):
                    gaps = [h[:2] for h in near if h[2] < (c + d) / 2 < h[3]]
                    for a, b in between(a0, b0, gaps):
                        shape = [(a, c), (b, c), (b, d), (a, d)]
                        lay(
                            shape,
                            stone,
                            lambda u, v, z0=z0, z1=z1: 1.04 - 0.15 * (1 - (v - z0) / (z1 - z0)),
                            0.0,
                        )
                        with self.fine(), self.even():
                            if c == z0:
                                foot = [(a, c), (b, c), (b, c + soft), (a, c + soft)]
                                lay(
                                    foot,
                                    stone,
                                    lambda u, v, c=c: joint + (0.9 - joint) * (v - c) / soft,
                                    0.0014,
                                )
                            if a == a0 and a > left:
                                edge = [(a, c), (a + soft, c), (a + soft, d), (a, d)]
                                lay(
                                    edge,
                                    stone,
                                    lambda u, v, a=a: joint + (0.96 - joint) * (u - a) / soft,
                                    0.0022,
                                )

    @small
    def quoins(
        self,
        x: float,
        way: int,
        z: tuple[float, float],
        paint: Paint,
        seed: int,
        first: int = 0,
        high: float = 0.34,
        long: tuple[float, float] = (0.56, 0.3),
        proud: float = 0.035,
        thin: bool = False,
    ) -> None:
        """Dressed stones up the end of a wall at x, long and short by turns, running from it along `way`. The wall round the
        corner takes the other `first`. The sides of `thin` ones show only up close."""
        rng = random.Random(seed)
        for k, (z0, z1) in enumerate(pairwise(cuts(*z, high))):
            stone = paint.varied(rng, 0.05)
            far = x + way * long[(k + first) % 2]
            a, b = sorted((x - way * proud, far))
            front = [(a, -proud, z0), (b, -proud, z0), (b, -proud, z1), (a, -proud, z1)]
            self.face(front, stone._replace(tints=(0.9, 0.9, 1.04, 1.04)), AHEAD)
            with self.fine() if thin else nullcontext():
                side = [(far, -proud, z0), (far, 0.0, z0), (far, 0.0, z1), (far, -proud, z1)]
                self.face(side, stone.shaded(0.86), (way, 0, 0))
                for v, light, up in ((z0, 0.7, -1), (z1, 1.05, 1)):
                    rim = [(a, -proud, v), (b, -proud, v), (b, 0.0, v), (a, 0.0, v)]
                    self.face(rim, stone.shaded(light), (0, 0, up))
            with self.fine():
                self._strip(
                    (a, z0 + 0.006), (b, z0 + 0.006), 0.012, stone.shaded(0.5), -proud - 0.001
                )

    @small
    def moulding(
        self,
        x: tuple[float, float],
        profile: Sequence[tuple[float, float]],
        paint: Paint,
        mitre: tuple[int, int] = (1, 1),
        step: float = 2.4,
    ) -> None:
        """A moulding along a wall from x to x through points (how far out, how high) from its foot up. A `mitre` of 1 carries
        an end round an outer corner, -1 into an inner one, and 0 leaves it square and closed."""
        (x0, x1), (m0, m1) = x, mitre
        shares = [i / n for n in [max(1, round((x1 - x0) / step))] for i in range(n + 1)]
        for (o0, z0), (o1, z1) in pairwise(profile):
            for s, t in pairwise(shares):
                corners = [
                    (x0 - m0 * o + (x1 + m1 * o - x0 + m0 * o) * share, -o, z)
                    for share, o, z in ((s, o0, z0), (t, o0, z0), (t, o1, z1), (s, o1, z1))
                ]
                self.face(corners, paint, (0, z0 - z1, o0 - o1))
        for end, mitred, way in ((x0, m0, -1), (x1, m1, 1)):
            if not mitred:
                rim = [(end, -o, z) for o, z in profile]
                rim += [(end, 0.0, profile[-1][1]), (end, 0.0, profile[0][1])]
                self.face(rim, paint.shaded(0.94), (way, 0, 0))

    def string_course(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        out: float = 0.05,
        holes: Sequence[Hole] = (),
        mitre: tuple[int, int] = (1, 1),
    ) -> None:
        """A band of stone along a wall, stopping at the openings it meets."""
        gaps = [h[:2] for h in holes if h[2] < z[1] and h[3] > z[0]]
        for a, b in between(*x, gaps):
            ends = (mitre[0] if a <= x[0] + 1e-6 else 0, mitre[1] if b >= x[1] - 1e-6 else 0)
            line = [(0.0, z[0]), (out, z[0]), (out, z[1] - 0.02), (0.0, z[1])]
            self.moulding((a, b), line, paint, ends)

    @small
    def dentils(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        out: float,
        paint: Paint,
        every: float = 0.5,
        holes: Sequence[Hole] = (),
        thin: bool = False,
    ) -> None:
        """Small blocks in a row under a cornice, half as wide as they stand apart. The sides of `thin` ones show only up close."""
        n = max(1, round((x[1] - x[0]) / every))
        step = (x[1] - x[0]) / n
        for k in range(n):
            a, b = x[0] + (k + 0.25) * step, x[0] + (k + 0.75) * step
            if any(h[0] < b and h[1] > a and h[2] < z[1] and h[3] > z[0] for h in holes):
                continue
            (c, d) = z
            self.face([(a, -out, c), (b, -out, c), (b, -out, d), (a, -out, d)], paint, AHEAD)
            self.face(
                [(a, -out, c), (b, -out, c), (b, 0, c), (a, 0, c)], paint.shaded(0.7), (0, 0, -1)
            )
            with self.fine() if thin else nullcontext():
                for u, way in ((a, -1), (b, 1)):
                    self.face(
                        [(u, -out, c), (u, 0, c), (u, 0, d), (u, -out, d)],
                        paint.shaded(0.88),
                        (way, 0, 0),
                    )

    # Openings under arches

    def spandrels(self, at: Opening, paint: Paint, n: int = 8, y: float = 0.0) -> None:
        """The wall between an arch and the oblong round it."""
        for (a, b), (c, d) in pairwise(at.head(n=n)):
            shape = [(a, b), (c, d), (c, at.top), (a, at.top)]
            corners = [p for i, p in enumerate(shape) if p != shape[i - 1]]
            if len(corners) > 2 and abs(b - at.top) + abs(d - at.top) > 1e-6:
                self.face([(u, y, v) for u, v in corners], paint, AHEAD)

    def ring(
        self,
        at: Opening,
        deep: float,
        paint: Paint,
        seed: int,
        proud: float = 0.02,
        stone: float = 0.16,
        key: Paint | None = None,
        foot: float = 0.0,
        spread: float = 0.09,
        off: float = 0.0,
        y: float = 0.0,
        course: float = 0.3,
    ) -> None:
        """The arch over an opening, stone by stone or brick by brick, `off` metres outside it, with its joints up close.
        `foot` carries it so far down both sides, in courses so high, and `key` is the paint of a bigger stone at its crown."""
        rng = random.Random(seed)
        around = at.head(off + deep / 2, 24)
        run = sum(math.dist(p, q) for p, q in pairwise(around))
        n = max(3, round(run / stone))
        n += (n % 2 == 0) if key or at.rise <= at.wide / 2 + 1e-6 else (n % 2)
        inner, outer = at.head(off, n), at.head(off + deep, n)
        blocks = [
            [inner[k], inner[k + 1], outer[k + 1], outer[k]] for k in range(min(n, len(inner) - 1))
        ]
        middle = len(blocks) // 2
        if foot:
            m = max(1, round(foot / course))
            for (u, v), (p, _) in ((inner[0], outer[0]), (inner[-1], outer[-1])):
                for z0, z1 in pairwise(cuts(v - foot, v, foot / m + 1e-6)):
                    blocks.append([(u, z1), (u, z0), (p, z0), (p, z1)])
        with self.slight():
            for k, block in enumerate(blocks):
                big = key is not None and k == middle
                tone = (key if big else paint).varied(rng, 0.02 if big else spread)
                out = proud + (0.03 if big else 0.0)
                if big:
                    a, b, c, d = (Vector(p) for p in block)
                    crown = (d + c) / 2 - (a + b) / 2
                    wide = (c - d) * 0.14
                    block = [
                        tuple(p) for p in (a, b, c + crown * 0.22 + wide, d + crown * 0.22 - wide)
                    ]
                front = [(u, y - out, v) for u, v in block]
                self.face(front, tone, AHEAD)
                centre = sum((Vector(p) for p in block), Vector((0, 0))) / 4
                for i, ((a, b), (c, d)) in enumerate(edges(block)):
                    if i in (1, 3) and not big:
                        continue
                    way = Vector((d - b, 0, a - c))
                    if way.dot(Vector(((a + c) / 2 - centre.x, 0, (b + d) / 2 - centre.y))) < 0:
                        way = -way
                    rim = [(a, y - out, b), (c, y - out, d), (c, y, d), (a, y, b)]
                    self.face(rim, tone.shaded(1.08 if way.z > 0 else 0.72), way)
                with self.fine():
                    if big:
                        continue
                    if stone < 0.25:
                        self._strip(block[0], block[3], 0.012, tone.shaded(0.5), y - out - 0.0012)
                    else:
                        self._joint(block[0], block[3], tone, y - out - 0.0012)

    def _joint(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        paint: Paint,
        y: float,
        wide: float = 0.044,
        dark: float = 0.62,
    ) -> None:
        """The joint between two stones of a wall from a to b, each (x, z): a V of shade, as a line too thin for the screen
        breaks into dots."""
        start, end = Vector(a), Vector(b)
        way = (end - start).normalized()
        left = Vector((-way.y, way.x)) * wide / 2
        shade = paint._replace(tints=(dark, dark, 1.0, 1.0))
        for p, q, out in ((start, end, left), (end, start, -left)):
            corners = [p, q, q + out, p + out]
            self.face([(c.x, y, c.y) for c in corners], shade, AHEAD)

    def _reveal(self, at: Opening, deep: float, paint: Paint, proud: float, n: int) -> None:
        """The sides and the underside of the hole an opening leaves in its wall."""
        for (a, b), (c, d) in edges(at.outline(n=n))[1:]:
            corners = [(a, -proud, b), (c, -proud, d), (c, deep, d), (a, deep, b)]
            self.face(corners, paint, (b - d, 0, c - a))

    def _band(
        self, outer: Outline, inner: Outline, y: float, paint: Paint, back: float = 0.0
    ) -> None:
        """A flat frame between two lines of as many points each, its inner edge going back to `back` up close."""
        for i in range(len(outer)):
            j = (i + 1) % len(outer)
            corners = [outer[i], outer[j], inner[j], inner[i]]
            self.face([(u, y, v) for u, v in corners], paint, AHEAD)
            if back:
                (a, b), (c, d) = inner[i], inner[j]
                with self.fine():
                    rim = [(a, y, b), (c, y, d), (c, back, d), (a, back, b)]
                    self.face(rim, paint.shaded(0.8), (b - d, 0, c - a))

    def _sky(self, shape: Outline, y: float, glass: Paint = GLASS, sky: float = 1.75) -> None:
        """A pane to a convex outline with the sky caught across its upper left corner."""
        x0, x1 = min(p[0] for p in shape), max(p[0] for p in shape)
        z0, z1 = min(p[1] for p in shape), max(p[1] for p in shape)
        a, b = (x0 + 0.66 * (x1 - x0), z1), (x0, z1 - 0.72 * (z1 - z0))
        for part, tone in ((beside(shape, a, b), glass), (beside(shape, b, a), glass.shaded(sky))):
            if part:
                self.face([(u, y, v) for u, v in part], tone, AHEAD)

    def arched_window(
        self,
        at: Opening,
        rng: random.Random,
        frame: Paint,
        wall: Paint,
        bars: tuple[int, int] = (1, 1),
        deep: float = 0.13,
        ring: float = 0.075,
        sill: Paint | None = STEP,
        out: float = 0.11,
        blind: Paint | None = BLIND,
        proud: float = 0.0,
        n: int = 8,
        meet: float | None = 0.5,
        bar: float = 0.032,
        glass: Paint = GLASS,
    ) -> Hole:
        """A window of any head: the hole in its wall with the wall round its arch, a frame set `deep` into it, two sashes
        that meet at `meet` of its height, `bars` up and across each, a roller blind left where somebody left it and a sill
        of stone. Gives back the oblong for the wall round it."""
        self._reveal(at, deep, wall.shaded(0.82), proud, n)
        if at.rise > 0:
            self.spandrels(at, wall, n)
        inner = at.outline(ring, n)
        back = deep + 0.045
        self._band(at.outline(0.0, n), inner, deep, frame, back)
        self._sky(inner, back, glass)
        x0, x1, z0, z1 = inner[0][0], inner[1][0], inner[0][1], at.top - ring
        if blind is not None:
            foot = z1 - (z1 - z0) * rng.choice((0.0, 0.16, 0.22, 0.3, 0.38, 0.46))
            drawn = beside(inner, (x0, foot), (x1, foot)) if foot < z1 else []
            if drawn:
                self.face([(u, back - 0.004, v) for u, v in drawn], blind, AHEAD)
                with self.fine():
                    self._strip(
                        (x0, foot + 0.02), (x1, foot + 0.02), 0.04, blind.shaded(0.8), back - 0.005
                    )
        ups, overs = bars
        halves = ((z0, z1),)
        with self.slight(), self.faint(DARK, 0.3):
            if meet is not None:
                half = z0 + meet * (z1 - z0)
                halves = ((z0, half), (half, z1))
                self.box((x0, x1), (deep + 0.004, back), (half - 0.03, half + 0.03), frame)
            for k in range(ups):
                u = x0 + (x1 - x0) * (k + 1) / (ups + 1)
                self.box(
                    (u - bar / 2, u + bar / 2), (deep + 0.01, back), (z0, at.crown(u, ring)), frame
                )
            for c, d in halves:
                for k in range(overs):
                    v = c + (d - c) * (k + 1) / (overs + 1)
                    if v < at.spring + 0.02:
                        self.box((x0, x1), (deep + 0.014, back), (v - bar / 2, v + bar / 2), frame)
        if sill is not None:
            self.sill(
                (at.x - at.wide / 2 - 0.1, at.x + at.wide / 2 + 0.1),
                at.z + 0.01,
                proud + out,
                sill,
                back=deep,
                thick=0.1,
            )
        return at.hole

    def arched_door(
        self,
        at: Opening,
        paint: Paint,
        frame: Paint,
        wall: Paint,
        light: float = 0.5,
        leaves: int = 1,
        deep: float = 0.16,
        ring: float = 0.08,
        proud: float = 0.0,
        n: int = 8,
        glazed: bool = False,
        step: Paint | None = STEP,
        glass: Paint = GLASS,
    ) -> Hole:
        """A panelled door of one leaf or two under a light `light` high, in a doorway of any head."""
        self._reveal(at, deep, wall.shaded(0.82), proud, n)
        if at.rise > 0:
            self.spandrels(at, wall, n)
        inner = at.outline(ring, n)
        self._band(at.outline(0.0, n), inner, deep, frame, deep + 0.04)
        x0, x1, back = inner[0][0], inner[1][0], deep + 0.04
        head = at.top - light
        if light:
            over = beside(inner, (x0, head), (x1, head))
            self._sky(over, back, glass)
            with self.slight():
                self.box((x0, x1), (deep - 0.02, back), (head - 0.05, head + 0.05), frame)
                with self.faint(DARK, 0.3):
                    for k in range(1, 2 * leaves):
                        u = x0 + (x1 - x0) * k / (2 * leaves)
                        self.box(
                            (u - 0.016, u + 0.016),
                            (deep + 0.01, back),
                            (head + 0.05, at.crown(u, ring)),
                            frame,
                        )
        high = head - at.z
        for a, b in pairwise(cuts(x0, x1, (x1 - x0) / leaves + 1e-6)):
            leaf = [(a, back, at.z), (b, back, at.z), (b, back, head), (a, back, head)]
            self.face(leaf, paint, AHEAD)
            rows = ((at.z + 0.2, at.z + 0.42 * high), (at.z + 0.42 * high + 0.13, head - 0.16))
            middle = (a + b) / 2
            for row, (c, d) in enumerate(rows):
                if glazed and row:
                    self._pane((a + 0.12, b - 0.12), (c, d), back - 0.002, None)
                    continue
                for u0, u1 in ((a + 0.1, middle - 0.035), (middle + 0.035, b - 0.1)):
                    sunk = [(u0, c), (u1, c), (u1, d), (u0, d)]
                    self.face([(u, back - 0.001, v) for u, v in sunk], paint.shaded(0.68), AHEAD)
                    with self.fine():
                        g = 0.03
                        self.box(
                            (u0 + g, u1 - g),
                            (back - 0.014, back),
                            (c + g, d - g),
                            paint.shaded(1.06),
                            0.01,
                            paint.shaded(1.3),
                        )
            if a > x0 + 1e-6:
                with self.slight():
                    self.box(
                        (a - 0.02, a + 0.02), (back - 0.02, back), (at.z, head), paint.shaded(0.8)
                    )
            self._knob(b - 0.07 if a <= x0 + 1e-6 else a + 0.07, back, at.z + 0.46 * high)
        if step is not None:
            sole = [(x0 - ring, -0.05), (x1 + ring, -0.05), (x1 + ring, back), (x0 - ring, back)]
            self.face([(u, v, at.z + 0.012) for u, v in sole], step.shaded(0.85), (0, 0, 1))
        return at.hole

    def lights(
        self,
        spots: Sequence[float],
        size: tuple[float, float, float, float],
        rng: random.Random,
        paints: tuple[Paint, Paint, Paint],
        seed: int,
        hood: float = 0.24,
        bars: tuple[int, int] = (1, 1),
        key: Paint | None = None,
        foot: float = 0.26,
        proud: float = 0.05,
        sill: Paint | None = None,
        block: tuple[float, float] = (0.34, 0.3),
    ) -> list[Hole]:
        """Windows of one size (foot, width, height and rise of the arch) along a wall under hoods of stone, in the paints of
        their frames, their wall and that stone, which comes in blocks so long round the arch and so high beside it. Gives
        back their oblongs."""
        z, wide, tall, rise = size
        frame, wall, stone = paints
        holes = []
        for k, x in enumerate(spots):
            at = Opening(x, z, wide, tall, rise)
            holes.append(self.arched_window(at, rng, frame, wall, bars, sill=sill or stone))
            self.ring(at, hood, stone, seed + k, proud, block[0], key, foot, 0.035, course=block[1])
        return holes

    @small
    def blind_light(self, at: Opening, frame: Paint, sill: Paint | None = None) -> None:
        """A window on a side that nobody sees well: dark glass in a frame, both flat on the wall."""
        for inset, y, paint in ((-0.02, -0.006, frame), (0.08, -0.012, GLASS)):
            self.face([(u, y, v) for u, v in at.outline(inset, 6)], paint, AHEAD)
        if sill:
            half = at.wide / 2 + 0.1
            self.box((at.x - half, at.x + half), (-0.1, 0.0), (at.z - 0.1, at.z), sill)

    # Boards sawn to a pattern, and what holds roofs up

    @small
    def scallops(
        self,
        a: Point,
        b: Point,
        n: int,
        deep: float,
        drop: float,
        paint: Paint,
        outward: Point,
        thick: float = 0.06,
        hole: float = 0.0,
        round_: int = 6,
    ) -> None:
        """A board along a line from a to b, its outer face looking `outward`, whose lower edge is sawn into n rounds hanging
        `drop` below its `deep` straight part, each bored through with a `hole` that shows up close."""
        start, end, out = Vector(a), Vector(b), Vector(outward).normalized()
        along = (end - start).normalized()
        down = out.cross(along)
        down = -down if down.z > 0 else down
        long = (end - start).length / n
        turns = [math.pi * i / round_ for i in range(round_ + 1)]
        for k in range(n):
            foot = start + along * long * k
            rim = [
                foot + along * long * (1 - math.cos(t)) / 2 + down * (deep + drop * math.sin(t))
                for t in turns
            ]
            self.face([foot + along * long, foot, *rim], paint, out)
            for p, q in pairwise(rim):
                way = down + along * (0.8 if (p + q).dot(along) / 2 > (foot.dot(along)) else -0.8)
                self.face([p, q, q - out * thick, p - out * thick], paint.shaded(0.72), way)
            if hole:
                middle = foot + along * long / 2 + down * (deep + 0.25 * drop) + out * 0.0012
                spots = [middle + along * u + down * v for u, v in arc(0, 0, hole, 0, 360, 8)[:-1]]
                with self.fine():
                    self.face(spots, paint.shaded(0.35), out)
        top = [start, end, end - out * thick, start - out * thick]
        self.face(top, paint.shaded(1.08), -down)

    @small
    def curved_bracket(
        self, out: float, drop: float, paint: Paint, thick: float = 0.12, wide: float = 0.15
    ) -> None:
        """A bracket on a wall at the origin holding up what stands `out` from it: a post and an arm of squared timber and a
        curved brace sweeping from the foot of one to the tip of the other, a turned drop under its post."""
        t, light = thick / 2, paint.shaded(1.2)
        self.box((-t, t), (-thick, 0.0), (-drop, 0.0), paint, 0.012, light)
        self.box((-t, t), (-out, -thick), (-thick, 0.0), paint, 0.012, light)
        o, d = out - 0.05, drop - 0.12
        turns = [math.pi / 2 * i / 7 for i in range(8)]
        outer = [(-o + (o - 0.02) * math.cos(s), -d + (d - 0.02) * math.sin(s)) for s in turns]
        inner = [
            (-o + (o - 0.02 - wide) * math.cos(s), -d + (d - 0.02 - wide) * math.sin(s))
            for s in turns
        ]
        for (p, q), (r, s) in zip(pairwise(outer), pairwise(inner), strict=True):
            for side in (-1, 1):
                corners = [(side * 0.8 * t, u, v) for u, v in (p, q, s, r)]
                self.face(corners, paint.shaded(0.96), (side, 0, 0))
            under = [(-0.8 * t, *r), (0.8 * t, *r), (0.8 * t, *s), (-0.8 * t, *s)]
            self.face(under, paint.shaded(0.8), (0, -1, -1))
        profile = [(0.0, 0.7 * t), (0.05, 1.05 * t), (0.1, 0.9 * t), (0.16, 0.3 * t), (0.19, 0.0)]
        self.turned((0, -t, -drop), (0, -t, -9), profile, paint, 6)

    # Roofs

    def slates(
        self,
        outline: Outline,
        paint: Paint,
        seed: int,
        course: float = 0.24,
        width: float = 0.3,
        spread: float = 0.12,
        run: int = 1,
        lift: float = 0.018,
        gaps: Sequence[Oblong] = (),
        rows: Callable[[int], Paint] | None = None,
        plain: bool = False,
    ) -> None:
        """Slates over a slope drawn flat to a convex outline, no two of the same shade and one here and there much paler. `gaps`
        are oblongs left open for what comes up through the slope, and `rows` gives a course from the eave up a paint of its
        own.

        From afar they lie flat, in runs of up to `run`, each darker up its slope, where the next course shades it, so that no
        edge a fraction of a pixel high breaks into dots. Up close every one lies tilted on the course below, with the shade
        of its foot and of the joint beside it, unless the slope is `plain`, one that nobody sees. A sheet of their colour
        under them stops the light in any crack.
        """
        rng = random.Random(seed)
        move = Vector((seed * 1.9, seed * 0.7, seed * 3.3))
        self._backed(outline, paint.shaded(0.62), gaps)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        high = max(p[1] for p in outline)

        def tone(u: float, v: float) -> float:
            by = rng.gauss(0.0, 0.6) * spread
            if rng.random() < 0.05:
                by += rng.uniform(1.6, 2.8) * spread
            cloud = 0.08 * noise.noise(Vector((u * 0.4, v * 0.9, 0.0)) + move)
            return 1.0 + cloud + max(-2.2 * spread, min(3.2 * spread, by))

        def fade(v: float, low: float) -> float:
            return 1.12 - 0.4 * (v - low) / course

        for row in range(math.ceil(high / course - 1e-6)):
            b0, b1 = row * course, (row + 1) * course
            stone = rows(row) if rows else paint
            shut = [g[:2] for g in gaps if g[2] < (b0 + b1) / 2 < g[3]]
            at = left - width * (0.5 * (row % 2) + rng.uniform(0.0, 0.12))
            while at < right - 1e-6:
                n = rng.randint((run + 1) // 2, run)
                shade = tone(at, b0)
                for c, d in between(at, at + n * width, shut):
                    piece = clipped([(c, b0), (d, b0), (d, b1), (c, b1)], outline)
                    if piece:
                        tints = tuple(shade * fade(v, b0) for _, v in piece)
                        corners = [(u, v, 0.0) for u, v in piece]
                        self.face(corners, stone._replace(tints=tints), (0, 0, 1))
                for k in range(0 if plain else n):
                    one = shade if n == 1 else shade * rng.uniform(1 - spread, 1 + spread)
                    u = at + k * width
                    with self.fine():
                        for c, d in between(u, u + width, shut):
                            self._slate(c, b0, d - c, course, lift, stone, outline, one)
                at += n * width

    def _slate(
        self,
        a: float,
        b: float,
        width: float,
        course: float,
        lift: float,
        paint: Paint,
        outline: Outline,
        tone: float,
    ) -> None:
        """One slate as it shows up close: its face, the edge of its foot and the shade of the joint on its left."""
        soft = 0.018

        def lay(shape: Outline, light: Callable[[float, float], float], over: float) -> None:
            piece = clipped(shape, outline)
            if piece:
                corners = [(u, v, lift * (1 - (v - b) / course) + over) for u, v in piece]
                tints = tuple(tone * light(u, v) for u, v in piece)
                self.face(corners, paint._replace(tints=tints), (0, 0, 1))

        end, top = a + width, b + course
        lay(
            [(a, b), (end, b), (end, top), (a, top)],
            lambda u, v: 1.12 - 0.34 * (v - b) / course,
            0.002,
        )
        lay(
            [(a, b), (a + soft, b), (a + soft, top), (a, top)],
            lambda u, v: 0.42 + 0.55 * (u - a) / soft,
            0.0032,
        )
        foot = clipped([(a, b), (end, b), (end, b + 1e-3), (a, b + 1e-3)], outline)
        if foot:
            u0, u1 = min(u for u, _ in foot), max(u for u, _ in foot)
            edge = [(u0, b, 0.0), (u1, b, 0.0), (u1, b, lift + 0.002), (u0, b, lift + 0.002)]
            self.face(edge, paint.shaded(0.62 * tone), (0, -1, 0))

    def _backed(self, outline: Outline, paint: Paint, gaps: Sequence[Oblong] = ()) -> None:
        """A coarse sheet two centimetres under a slope."""
        under = Paint(*paint)
        self._sheets.append(under)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        marks = [m for g in gaps for m in g[:2]]
        for a, b in pairwise(
            cuts(min(p[0] for p in outline), max(p[0] for p in outline), 2.0, marks)
        ):
            for c, d in between(low, high, [g[2:] for g in gaps if g[0] < (a + b) / 2 < g[1]]):
                piece = clipped([(a, c), (b, c), (b, d), (a, d)], outline)
                if piece:
                    self.face([(u, v, -0.02) for u, v in piece], under, (0, 0, 1))

    def soffit(self, outline: Outline, z: float, paint: Paint) -> None:
        """The boards under an eave, level, which also keep the light out of the gaps behind its gutter."""
        under = paint.shaded(1.0)
        self._sheets.append(under)
        self.face([(u, v, z) for u, v in outline], under, (0, 0, -1))

    def seamed(
        self,
        outline: Outline,
        paint: Paint,
        seed: int,
        sheet: float = 0.52,
        spread: float = 0.05,
        fold: float = 0.04,
        shade: float = 0.62,
        lit: float = 1.12,
    ) -> None:
        """Sheets of metal up a slope drawn flat to a convex outline, folded together in standing seams: from afar a soft shade
        beside each, up close the fold itself."""
        rng = random.Random(seed)
        self._backed(outline, paint.shaded(0.7))
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        n = max(1, round((right - left) / sheet))
        wide = (right - left) / n
        soft, glint = 0.32 * wide, 0.14 * wide
        for k in range(n):
            a = left + k * wide
            tone = paint.varied(rng, spread)
            for u0, u1, t0, t1 in (
                (a, a + soft, shade, 1.0),
                (a + soft, a + wide - glint, 1.0, 1.0),
                (a + wide - glint, a + wide, 1.0, lit),
            ):
                for v0, v1 in pairwise(cuts(low, high, 1.2)):
                    piece = clipped([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], outline)
                    if piece:
                        tints = tuple(t0 + (t1 - t0) * (u - u0) / (u1 - u0) for u, _ in piece)
                        corners = [(u, v, 0.0) for u, v in piece]
                        self.face(corners, tone._replace(tints=tints), (0, 0, 1))
            seam = clipped(
                [(a - 1e-3, low), (a + 1e-3, low), (a + 1e-3, high), (a - 1e-3, high)], outline
            )
            if k and seam:
                run = (min(v for _, v in seam), max(v for _, v in seam))
                with self.fine():
                    self.box((a - 0.012, a + 0.012), run, (0.0, fold), tone.shaded(1.08))

    def cross_roof(
        self,
        at: float,
        half: float,
        front: float,
        eaves: float,
        pitch: float,
        main: tuple[float, float, float],
        paint: Paint,
        seed: int,
        over: float = 0.3,
        out: float = 0.3,
        thick: float = 0.08,
        cap: float = 0.09,
        flashing: Paint = LEAD,
        clip: float = 0.0,
    ) -> tuple[float, float, float]:
        """The two slopes of a small gable whose ridge runs back along y into a long roof, `main` being a point (y, z) of that
        roof's slope and its pitch. `clip` cuts the top of the gable back into a small hip, so many metres down from its
        ridge. Gives back how far to each side it reaches, and how high its verge starts and ends."""
        y_main, z_main, climb = main
        reach, y0 = half + over, front - out
        low, top = eaves - over * pitch + thick, eaves + half * pitch + thick
        hyp = math.hypot(1.0, pitch)

        def meets(z: float) -> float:
            return y_main + (z - z_main) / climb

        back, near = meets(top) + 0.06, meets(low) + 0.06
        long, short, set_ = reach * hyp, (reach - clip / pitch) * hyp, 0.85 * clip / pitch
        end = [(back - y0, 0.0), (back - y0, short), (back - y0 - set_, long)][: 3 if clip else 2]
        with self.on_slope((at - reach, back, low), 270, pitch):
            self.slates([(back - near, 0.0), *end, (0.0, long)], paint, seed)
        end = [(0.0, short), (0.0, 0.0)] if clip else [(0.0, 0.0)]
        with self.on_slope((at + reach, y0, low), 90, pitch):
            shape = [*end, (near - y0, 0.0), (back - y0, long), (set_, long)]
            self.slates(shape, paint, seed + 1)
        if clip:
            wide, steep = clip / pitch, clip / set_
            with self.on_slope((at, y0, top - clip), 0, steep):
                shape = [(-wide, 0.0), (wide, 0.0), (0.0, math.hypot(set_, clip))]
                self.slates(shape, paint, seed + 3)
        if cap:
            ridge = ((at, y0 + set_ - 0.03, top + 0.01), (at, back, top + 0.01))
            self.capping(*ridge, paint.shaded(0.8), seed + 2, cap, 0.5)
            for way in (-1, 1) if clip else ():
                foot = (at + way * clip / pitch, y0, top - clip + 0.01)
                self.tube(ridge[0], foot, 0.6 * cap, paint.shaded(0.8), 6)
        for way in (-1, 1):
            foot, head = Vector((at + way * reach, near, low)), Vector((at, back, top))
            lift = Vector((0, 0, 0.05))
            for c, d in pairwise(cuts(0.0, 1.0, 0.25)):
                u, v = foot.lerp(head, c) + lift, foot.lerp(head, d) + lift
                for side in (Vector((way * 0.12, 0, 0)), Vector((0, -0.12, 0))):
                    self.face([u, u + side, v + side, v], flashing, (0, 0, 1))
        return reach, low, top

    def steep_roof(
        self,
        levels: Sequence[tuple[float, float, float]],
        paint: Paint,
        seed: int,
        roll: float = 0.07,
        course: float = 0.24,
        width: float = 0.3,
        run: int = 1,
        rows: Callable[[int], Paint] | None = None,
        hips: Paint | None = None,
        seen: Sequence[float] = (0, 90, 180, 270),
    ) -> None:
        """Slates up the four sides of a tower's roof about the origin through `levels` from its foot up, each how high, half
        how wide and half how deep, with rolls up its corners. The sides not `seen` are left plain."""
        hips = hips or paint.shaded(0.8)
        for k, ((z0, w0, d0), (z1, w1, d1)) in enumerate(pairwise(levels)):
            for turn in (0, 90, 180, 270):
                (o0, h0), (o1, h1) = (
                    ((d0, w0), (d1, w1)) if turn % 180 == 0 else ((w0, d0), (w1, d1))
                )
                way = math.radians(turn)
                eave = (math.sin(way) * o0, -math.cos(way) * o0, z0)
                long = math.hypot(o0 - o1, z1 - z0)
                shape = [(-h0, 0.0), (h0, 0.0), (h1, long), (-h1, long)][: 4 if h1 > 1e-6 else 3]
                with self.on_slope(eave, turn, (z1 - z0) / max(1e-4, o0 - o1)):
                    self.slates(
                        shape,
                        paint,
                        seed + 10 * k + turn,
                        course,
                        width,
                        run=run if turn in seen else 4,
                        rows=rows,
                        plain=turn not in seen,
                    )
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a, b = (i * w0, j * d0, z0 + 0.01), (i * w1, j * d1, z1 + 0.01)
                self.tube(a, b, roll, hips, 6)

    def cresting(
        self, a: Point, b: Point, high: float = 0.42, every: float = 0.36, paint: Paint = IRON
    ) -> None:
        """Cast iron along a ridge or the rim of a flat roof from a to b: two rails on uprights, each with a spear's head."""
        start, end = Vector(a), Vector(b)
        long = (end - start).length
        turn = math.degrees(math.atan2(end.y - start.y, end.x - start.x))
        with self.slight(), self.moved(*start, turn):
            for z in (0.09, 0.62 * high):
                self.box((0.0, long), (-0.022, 0.022), (z, z + 0.045), paint)
            n = max(1, round(long / every))
            for k in range(n + 1):
                u = long * k / n
                if k % 3 == 0:
                    self.box((u - 0.026, u + 0.026), (-0.026, 0.026), (0.0, high), paint)
                with self.fine():
                    if k % 3:
                        self.box((u - 0.012, u + 0.012), (-0.012, 0.012), (0.0, 0.8 * high), paint)
                    tip = [
                        (u, 0.0, 0.76 * high),
                        (u + 0.05, 0.0, 0.88 * high),
                        (u, 0.0, 1.16 * high),
                    ]
                    tip.append((u - 0.05, 0.0, 0.88 * high))
                    self.face(tip, paint, AHEAD)
                    self.face(tip, paint, (0, 1, 0))
                    if k < n:
                        loop = [
                            (
                                u + long / n * (0.5 + 0.4 * math.cos(t)),
                                0.0,
                                0.36 * high + 0.1 * math.sin(t),
                            )
                            for t in [math.tau * i / 8 for i in range(8)]
                        ]
                        self.pipe(loop, 0.012, paint, 4, 0, closed=True)

    def stack(
        self,
        at: tuple[float, float],
        size: tuple[float, float],
        z: tuple[float, float],
        brick: Paint,
        stone: Paint,
        pots: int = 2,
    ) -> None:
        """A chimney about a spot of the plan: a shaft of bricks stepping out under a slab of stone, with pots in a row on it."""
        (x, y), (wide, deep), (foot, top) = at, size, z

        def block(out: float, low: float, high: float, paint: Paint, chamfer: float = 0.0) -> None:
            across = (x - wide / 2 - out, x + wide / 2 + out)
            self.box(across, (y - deep / 2 - out, y + deep / 2 + out), (low, high), paint, chamfer)

        block(0.0, foot, top - 0.5, brick)
        block(0.05, top - 1.15, top - 1.0, stone)
        for k in range(3):
            block(0.05 + 0.05 * k, top - 0.5 + 0.12 * k, top - 0.38 + 0.12 * k, brick)
        block(0.22, top - 0.14, top, stone, 0.03)
        for k in range(pots):
            u = x + (k - (pots - 1) / 2) * wide / max(2, pots)
            self.pot((u, y), top, 0.15, 0.52)

    def finial(self, at: Point, high: float, paint: Paint, r: float = 0.05, sides: int = 8) -> None:
        """A turned spike with two beads on a ridge's end or a spire's tip."""
        profile = [
            (0.0, 1.5 * r),
            (0.1 * high, 1.2 * r),
            (0.16 * high, 2.2 * r),
            (0.24 * high, 2.3 * r),
            (0.32 * high, 1.0 * r),
            (0.5 * high, 0.7 * r),
            (0.55 * high, 1.4 * r),
            (0.61 * high, 1.4 * r),
            (0.66 * high, 0.6 * r),
            (high, 0.0),
        ]
        with self.slight():
            self.turned(at, Vector(at) + Vector((0, 0, 1)), profile, paint, sides)

    # Floors

    def flags(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: float,
        seed: int,
        paint: Paint = FLAG,
        row: float = 0.62,
        long: tuple[float, float] = (0.8, 1.5),
        spread: float = 0.075,
        joint: float = 0.52,
        gaps: Sequence[Oblong] = (),
    ) -> None:
        """A floor of flagstones laid in rows along x, each a shade of its own, their joints worn round up close. `gaps` are
        oblongs (x, x, y, y) left open in it."""
        rng = random.Random(seed)
        move = Vector((seed * 2.3, seed * 1.1, 0.0))
        for v0, v1 in pairwise(cuts(*y, row)):
            x0 = x[0] - rng.uniform(0.0, long[0])
            while x0 < x[1] - 1e-6:
                end = x0 + rng.uniform(*long)
                a, b = max(x0, x[0]), min(end, x[1])
                x0 = end
                if b - a < 0.05 or any(
                    g[0] < (a + b) / 2 < g[1] and g[2] < (v0 + v1) / 2 < g[3] for g in gaps
                ):
                    continue
                spot = Vector((a, v0, 0.0))
                stone = paint.varied(rng, spread).shaded(1 + 0.07 * noise.noise(spot * 0.35 + move))
                corners = [(a, v0, z), (b, v0, z), (b, v1, z), (a, v1, z)]
                self.face(corners, stone, (0, 0, 1))
                soft = 0.045
                with self.fine(), self.even():
                    for shape, tints in (
                        (
                            [(a, v0), (b, v0), (b, v0 + soft), (a, v0 + soft)],
                            (joint, joint, 0.97, 0.97),
                        ),
                        (
                            [(a, v0), (a + soft, v0), (a + soft, v1), (a, v1)],
                            (joint, 0.97, 0.97, joint),
                        ),
                    ):
                        flat = [(u, v, z + 0.0014) for u, v in shape]
                        self.face(flat, stone._replace(tints=tints), (0, 0, 1))

    def paved(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: float,
        seed: int,
        paint: Paint,
        gaps: Sequence[Oblong] = (),
        step: float = 1.1,
    ) -> None:
        """A floor of bricks laid on their edges, in a `brick` paint, a little lighter where most feet go."""
        move = Vector((seed * 2.3, seed * 1.1, 0.0))

        def light(u: float, v: float) -> float:
            spot = Vector((u, v, 0.0)) + move
            return 1.0 + 0.09 * noise.noise(spot * 0.45) + 0.06 * noise.noise(spot * 1.7)

        xs = cuts(*x, step, [m for g in gaps for m in g[:2]])
        ys = cuts(*y, step, [m for g in gaps for m in g[2:]])
        for a, b in pairwise(xs):
            for c, d in pairwise(ys):
                if any(g[0] < (a + b) / 2 < g[1] and g[2] < (c + d) / 2 < g[3] for g in gaps):
                    continue
                spots = [(a, c), (b, c), (b, d), (a, d)]
                tints = tuple(light(u, v) for u, v in spots)
                self.face([(u, v, z) for u, v in spots], paint._replace(tints=tints), (0, 0, 1))

    def coping(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        seed: int,
        paint: Paint = COPING,
        long: tuple[float, float] = (1.2, 1.9),
        chamfer: float = 0.03,
        soft: tuple[bool, bool] = (True, True),
    ) -> None:
        """Dressed stones along the edge of a platform or the top of a wall, each a shade of its own. Which of their two long
        upper edges is taken off says `soft`: one that a floor runs up to must not be, or a crack shows there."""
        rng = random.Random(seed)
        at = x[0]
        while at < x[1] - 1e-6:
            end = at + rng.uniform(*long)
            end = x[1] if x[1] - end < 0.6 * long[0] else end
            stone = paint.varied(rng, 0.045)
            self._coped((at, end), y, z, stone, chamfer, (at <= x[0], end >= x[1]), soft)
            with self.fine():
                if at > x[0]:
                    joint = [
                        (at - 0.008, y[0]),
                        (at + 0.008, y[0]),
                        (at + 0.008, y[1]),
                        (at - 0.008, y[1]),
                    ]
                    self.face(
                        [(u, v, z[1] + 0.001) for u, v in joint], stone.shaded(0.5), (0, 0, 1)
                    )
            at = end

    def _coped(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        stone: Paint,
        chamfer: float,
        ends: tuple[bool, bool],
        soft: tuple[bool, bool],
    ) -> None:
        """One stone of a coping, its `soft` long upper edges taken off, closed only at the `ends` of the whole."""
        (y0, y1), (z0, z1), c = y, z, chamfer
        line = [(y0, z0)]
        line += [(y0, z1 - c), (y0 + c, z1)] if soft[0] else [(y0, z1)]
        line += [(y1 - c, z1), (y1, z1 - c)] if soft[1] else [(y1, z1)]
        line.append((y1, z0))
        for (v0, w0), (v1, w1) in pairwise(line):
            way = (0, w0 - w1, v1 - v0)
            shade = stone.shaded(1.06) if abs(abs(v1 - v0) - abs(w1 - w0)) < 1e-6 else stone
            corners = [(x[0], v0, w0), (x[1], v0, w0), (x[1], v1, w1), (x[0], v1, w1)]
            self.face(corners, shade, way)
        for u, way, shut in zip(x, (-1, 1), ends, strict=True):
            if shut:
                self.face([(u, v, w) for v, w in line], stone, (way, 0, 0))

    def stone_platform(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        high: float,
        seed: int,
        wall: Paint,
        flag: Paint = FLAG,
        edge: Paint = COPING,
        ramp: float = 2.2,
        rim: float = 0.55,
        gaps: Sequence[Oblong] = (),
        far_rim: float = 0.0,
        row: float = 0.62,
        long: tuple[float, float] = (0.8, 1.5),
        block: tuple[float, float] = (0.8, 1.3),
    ) -> None:
        """A platform from x to x along the track, y from its edge to its back: flagstones, or bricks if `flag` is a paint for
        those, behind a pale coping over a wall of bricks or of squared stones, sloping down to the ground at both ends. An
        island platform has its `far_rim` too."""

        def floor_of(run: tuple[float, float], seed: int) -> None:
            if flag.finish == "brick":
                self.paved(run, floor, high, seed, flag, gaps)
            else:
                self.flags(run, floor, high, seed, flag, row, long, gaps=gaps)

        (x0, x1), (y0, y1) = x, y
        a, b = x0 + ramp, x1 - ramp
        thick = 0.17
        floor = (y0 + rim, y1 - far_rim)
        floor_of((a, b), seed)
        rims = [(y0, y0 + rim)] + ([(y1 - far_rim, y1)] if far_rim else [])
        for k, side in enumerate(rims):
            soft = (k == 0, k == 1)
            top = (high - thick, high + 0.004)
            self.coping((a, b), side, top, seed + 1 + 7 * k, edge, (1.5, 2.3), soft=soft)
        for k, (foot, top) in enumerate(((x0, a), (x1, b))) if ramp else ():

            def slope(p: Vector, foot: float = foot, top: float = top) -> Point:
                share = max(0.0, min(1.0, (p.x - foot) / (top - foot)))
                return p.x, p.y, p.z + (share - 1) * (high - 0.05)

            with self.bent(slope):
                run = (min(foot, top), max(foot, top))
                floor_of(run, seed + 3 + k)
                for i, side in enumerate(rims):
                    self.coping(
                        run,
                        side,
                        (high - thick, high + 0.004),
                        seed + 5 + k + 7 * i,
                        edge,
                        (0.9, 1.3),
                        soft=(i == 0, i == 1),
                    )
        shape = [
            (x0, -0.2),
            (x1, -0.2),
            (x1, 0.0),
            (b, high - thick + 0.01),
            (a, high - thick + 0.01),
        ]
        shape.append((x0, 0.0))
        for turn, out in ((0.0, -y0 - 0.05), (180.0, y1 - (0.05 if far_rim else 0.0))):
            line = shape if turn == 0.0 else [(-u, v) for u, v in shape][::-1]
            with self.on_wall(turn, out):
                if wall.finish == "brick":
                    self.panel(line, wall, step=1.6)
                elif turn:
                    self.face([(u, 0.0, v) for u, v in line], wall, AHEAD)
                else:
                    self.ashlar(line, wall, seed + 9, 0.31, block)

    # Ironwork

    @small
    def lattice(
        self,
        at: Callable[[float, float], Point],
        long: float,
        high: float,
        every: float,
        paint: Paint,
        side: Point,
        wide: float = 0.05,
        lean: float = 0.95,
    ) -> None:
        """Flat iron bars crossing each other between two rails `high` apart and `long`, seen from both sides: `at` puts a spot
        (along, up) in its place and `side` is the way one face looks. Every other bar shows only up close."""
        out = Vector(side).normalized()
        run = high * lean
        steep = math.hypot(run, high) / high * wide / 2
        box = [(0.0, 0.0), (long, 0.0), (long, high), (0.0, high)]
        n = math.ceil((long + run) / every)
        for k in range(n + 1):
            foot = k * every - run
            for way in (1, -1):
                a, b = (foot, foot + run) if way > 0 else (foot + run, foot)
                strip = [(a - steep, 0.0), (a + steep, 0.0), (b + steep, high), (b - steep, high)]
                piece = clipped(strip, box)
                if not piece:
                    continue
                corners = [Vector(at(u, v)) + out * 0.008 * way for u, v in piece]

                def draw(corners: list[Vector] = corners) -> None:
                    self.face(corners, paint, out)
                    self.face(corners, paint.shaded(0.92), -out)

                if k % 2:
                    with self.fine():
                        draw()
                else:
                    draw()

    def railings(
        self, a: tuple[float, float], b: tuple[float, float], z: float, high: float, paint: Paint
    ) -> None:
        """Iron railings from a to b on posts with round heads, their bars showing only up close."""
        start, end = Vector((*a, z)), Vector((*b, z))
        long = (end - start).length
        turn = math.degrees(math.atan2(end.y - start.y, end.x - start.x))
        with self.slight(), self.moved(*start, turn):
            for low in (0.14, high - 0.16):
                self.box((0.0, long), (-0.025, 0.025), (low, low + 0.055), paint)
            n = max(1, round(long / 2.0))
            for k in range(n + 1):
                u = long * k / n
                self.box((u - 0.045, u + 0.045), (-0.045, 0.045), (0.0, high), paint)
                self.ball((u, 0.0, high + 0.05), 0.075, paint, 6)
            with self.fine():
                m = max(1, round(long / 0.14))
                for k in range(m + 1):
                    u = long * k / m
                    bar = [(u - 0.012, 0.0, 0.05), (u + 0.012, 0.0, 0.05)]
                    bar += [(u + 0.012, 0.0, high - 0.04), (u, 0.0, high + 0.06)]
                    bar.append((u - 0.012, 0.0, high - 0.04))
                    self.face(bar, paint, AHEAD)

    # Who and what stands about

    @contextmanager
    def passing(
        self, x: float, y: float, z: float, turn: float, look: Look, bag: Paint | None = None
    ) -> Iterator[None]:
        """Somebody of a crowd, drawn in here as they are up close. From afar a plain figure in the paints of their `look`, a
        little slimmer than they are, stands for them with their `bag`."""
        start = len(self.faces)
        with self.moved(x, y, z, turn), self.slight():
            with self.fine():
                yield
            self._figure(look, bag)
        self.faces[start:] = [
            (points, paint._replace(finish="matte") if paint.finish == "gloss" else paint, fine)
            for points, paint, fine in self.faces[start:]
        ]

    def _figure(self, look: Look, bag: Paint | None) -> None:
        def body(rows: Sequence[tuple[float, ...]], paint: Paint, n: int = 6) -> None:
            turns = [math.tau * (k + 0.5) / n for k in range(n)]
            self.loft(
                [[(x + a * math.cos(t), b * math.sin(t), z) for t in turns] for z, x, a, b in rows],
                paint,
            )

        if look.lady:
            skirt = ((0.02, 0.0, 0.4, 0.42), (0.36, 0.0, 0.34, 0.36), (0.7, 0.0, 0.25, 0.27))
            waist = ((1.0, 0.0, 0.11, 0.15), (1.3, 0.0, 0.1, 0.19), (1.44, -0.01, 0.05, 0.08))
            body((*skirt, *waist), look.coat, 8)
        else:
            for side in (-1, 1):
                self.box(
                    (-0.05, 0.06), (side * 0.085 - 0.05, side * 0.085 + 0.05), (0.0, 0.9), look.legs
                )
            coat = ((0.84, 0.02, 0.11, 0.16), (1.1, 0.0, 0.095, 0.14), (1.32, 0.0, 0.1, 0.18))
            body((*coat, (1.44, -0.01, 0.05, 0.08)), look.coat)
            for side in (-1, 1):
                arm = [(0.0, side * 0.19, 1.34), (0.03, side * 0.23, 0.84)]
                self.bar(arm, 0.07, 0.07, look.coat, (1, 0, 0))
        body(
            ((1.5, 0.02, 0.05, 0.045), (1.62, 0.0, 0.085, 0.065), (1.74, 0.0, 0.07, 0.06)),
            look.skin,
        )
        hair = ((1.52, -0.05, 0.05, 0.05), (1.64, -0.035, 0.075, 0.069), (1.74, -0.02, 0.07, 0.065))
        body(hair, look.hair if look.hat != "bonnet" else look.hat_paint)
        brim = {"top": 0.13, "straw": 0.145, "cap": 0.095, "bonnet": 0.1}.get(look.hat)
        if brim:
            high = {"top": 0.125, "straw": 0.06, "cap": 0.06, "bonnet": 0.04}[look.hat]
            line = [(0.0, brim), (0.012, brim), (0.014, 0.085), (high, 0.085)]
            self.turned((-0.012, 0, 1.69), (-0.03, 0, 9), line, look.hat_paint, 7)
        if bag:
            self.box((-0.17, 0.17), (0.22, 0.34), (0.44, 0.66), bag)

    def bed(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        flower: Paint,
        seed: int,
        edge: Paint = COPING,
        high: float = 0.14,
        z: float = 0.0,
        leaves: Paint = FOLIAGE,
        many: float = 15.0,
        grain: float = 0.17,
    ) -> None:
        """A bed of flowers within a low edging of stone: a bumpy mat of leaves with so `many` heads of blossom a square metre."""
        rng = random.Random(seed)
        (x0, x1), (y0, y1), w = x, y, 0.13
        for k, side in enumerate(((y0, y0 + w), (y1 - w, y1))):
            self.coping((x0, x1), side, (z - 0.1, z + high), seed + k, edge, (0.6, 0.9), 0.02)
        for a, b in ((x0, x0 + w), (x1 - w, x1)):
            self.box((a, b), (y0 + w, y1 - w), (z - 0.1, z + high), edge.varied(rng, 0.04))
        us, vs = cuts(x0 + w, x1 - w, grain), cuts(y0 + w, y1 - w, grain)

        def mound(i: int, j: int) -> Vector:
            rim = i in (0, len(us) - 1) or j in (0, len(vs) - 1)
            off = (0.0, 0.0) if rim else (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
            up = high - 0.03 + (0.0 if rim else rng.uniform(0.07, 0.2))
            return Vector((us[i] + off[0], vs[j] + off[1], z + up))

        spots = {(i, j): mound(i, j) for i in range(len(us)) for j in range(len(vs))}
        with self.slight():
            for i in range(len(us) - 1):
                for j in range(len(vs) - 1):
                    a, b = spots[i, j], spots[i + 1, j]
                    c, d = spots[i + 1, j + 1], spots[i, j + 1]
                    for three in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                        self.face(three, leaves.shaded(rng.uniform(0.62, 1.2)), (0, 0, 1))
            for _ in range(round((x1 - x0) * (y1 - y0) * many)):
                at = (rng.uniform(x0 + 0.2, x1 - 0.2), rng.uniform(y0 + 0.2, y1 - 0.2))
                self._bloom((*at, z + high + rng.uniform(0.08, 0.2)), flower, rng)
            with self.fine():
                for _ in range(round((x1 - x0) * (y1 - y0) * 70)):
                    at = (rng.uniform(x0 + 0.14, x1 - 0.14), rng.uniform(y0 + 0.14, y1 - 0.14))
                    way = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1.0)
                    spot = (*at, z + high + rng.uniform(0.02, 0.17))
                    self.leaf(spot, rng.uniform(0.04, 0.065), way, leaves.varied(rng, 0.2), rng)

    def _bloom(self, at: Point, paint: Paint, rng: random.Random, r: float = 0.075) -> None:
        """A head of blossom: eight flat sides, the upper ones lighter."""
        r *= rng.uniform(0.75, 1.25)
        middle, turn = Vector(at), rng.uniform(0, math.tau)
        rim = [
            middle
            + Vector((math.cos(turn + math.tau * k / 4), math.sin(turn + math.tau * k / 4), 0.0))
            * r
            for k in range(4)
        ]
        shade = paint.varied(rng, 0.07)
        for k in range(4):
            p, q = rim[k], rim[(k + 1) % 4]
            for way, light in ((1, 1.0), (-1, 0.72)):
                tip = middle + Vector((0, 0, way * 0.75 * r))
                self.face(
                    [p, q, tip], shade.shaded(light), (p + q) / 2 - middle + Vector((0, 0, way * r))
                )

    @small
    def bollard(self, high: float, paint: Paint, wide: float = 0.24) -> None:
        """A squared post with a weathered top."""
        h = wide / 2
        self.box((-h, h), (-h, h), (-0.1, high - 0.09), paint, 0.02, paint.shaded(1.12))
        rim = [(-h, -h), (h, -h), (h, h), (-h, h)]
        for (a, b), (c, d) in edges(rim):
            corners = [(a, b, high - 0.09), (c, d, high - 0.09), (0.0, 0.0, high)]
            self.face(corners, paint.shaded(1.1), (a + c, b + d, 0.6))

    def quatrefoil(
        self, r: float, rim: Paint, stone: Paint, glass: Paint = GLASS, n: int = 24
    ) -> None:
        """A round window on a wall about the origin: four lobes of glass cut through a disc within a moulded rim."""
        with self.slight():
            line = [
                (0.0, 1.0 * r),
                (0.05, 1.0 * r),
                (0.075, 0.94 * r),
                (0.05, 0.86 * r),
                (0.01, 0.86 * r),
            ]
            self.turned((0, 0, 0), (0, -1, 0), line, rim, n, caps=False)
            self.face(
                [(u, -0.012, v) for u, v in arc(0, 0, 0.87 * r, 0, 360, n)[:-1]], stone, AHEAD
            )
            for k in range(4):
                a = math.pi * (0.25 + k / 2)
                u, v = 0.42 * r * math.cos(a), 0.42 * r * math.sin(a)
                lobe = arc(u, v, 0.3 * r, 0, 360, 12)[:-1]
                self.face(
                    [(p, -0.016, q) for p, q in lobe], glass.shaded(1.5 if k == 1 else 1.0), AHEAD
                )
                with self.fine():
                    self.turned(
                        (u, -0.01, v),
                        (u, -1, v),
                        [(0.0, 0.33 * r), (0.03, 0.33 * r), (0.03, 0.29 * r)],
                        stone.shaded(1.06),
                        12,
                        caps=False,
                    )

    def clock(
        self,
        r: float,
        rim: Paint,
        face: Paint,
        hands: Paint = IRON,
        time: tuple[int, int] = (10, 9),
    ) -> None:
        """A clock on a wall about the origin: a moulded rim round a white face with its hours and two hands."""
        with self.slight():
            self.turned(
                (0, 0, 0),
                (0, -1, 0),
                [(0.0, 1.16 * r), (0.09, 1.16 * r), (0.12, 1.1 * r), (0.09, r), (0.04, r)],
                rim,
                20,
                caps=False,
            )
            self.face([(u, -0.045, v) for u, v in arc(0, 0, r, 0, 360, 20)[:-1]], face, AHEAD)
            for k in range(12):
                turn = math.tau * k / 12
                a = Vector((math.sin(turn), math.cos(turn)))
                self._strip(tuple(a * 0.72 * r), tuple(a * 0.92 * r), 0.07 * r, hands, -0.047)
            hour, minute = time
            for turn, long, wide in (
                (math.tau * (hour + minute / 60) / 12, 0.52 * r, 0.1 * r),
                (math.tau * minute / 60, 0.8 * r, 0.07 * r),
            ):
                a = Vector((math.sin(turn), math.cos(turn)))
                self._strip(tuple(-a * 0.14 * r), tuple(a * long), wide, hands, -0.05)
