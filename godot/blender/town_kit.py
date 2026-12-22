"""What the trial's town houses are made of on top of `building_kit`: arched windows, mouldings run round a whole house, cut
stone, glazed tiles and gilt flowers, shop windows under striped awnings, gateways, balconies of wrought iron and gables
cut to a curve, in metres.

A wall is drawn as in `building_kit`: x along it, y into it from its face at 0, z up from the ground. Glazes are three
paints of one colour: the tile most of a panel is of, a lighter one and a darker.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from itertools import pairwise

from building_kit import (
    CLAY,
    FOLIAGE,
    GLASS,
    IRON,
    LACE,
    LOG,
    WHITE,
    Building,
    Hole,
    beside,
    cuts,
    edges,
    small,
)
from mathutils import Vector
from train_kit import Outline, Paint, Point, Tint, arc, ribbon

type Glaze = tuple[Paint, Paint, Paint]
type Plan = Sequence[tuple[float, float]]
"""A line on the ground before a wall, such as a balcony's edge: x along the wall and how far out."""

GILT = Paint((244, 184, 44), "matte")
HEART = Paint((138, 78, 20), "matte")
SHOP_GLASS = Paint((56, 71, 94), "glass")


def arched(
    x: float, z: tuple[float, float], wide: float, rise: float, grow: float = 0.0, n: int = 8
) -> Outline:
    """The outline of an opening under an arch that rises so far to its crown, anticlockwise from its lower left corner,
    `grow` bigger all round but at its foot."""
    half, spring = wide / 2 + grow, z[1] - rise
    turns = [math.pi * i / n for i in range(n + 1)]
    head = [(x + half * math.cos(t), spring + (rise + grow) * math.sin(t)) for t in turns]
    return [(x - half, z[0]), (x + half, z[0]), *head]


def segmental(
    x: float, z: tuple[float, float], wide: float, rise: float, grow: float = 0.0, n: int = 4
) -> Outline:
    """As `arched`, under a low arch that is part of a circle and meets its sides at an angle."""
    half = wide / 2
    r = (half * half + rise * rise) / (2 * rise)
    middle, reach = z[1] - r, r + grow
    lean = math.asin((half + grow) / reach)
    turns = [lean - 2 * lean * i / n for i in range(n + 1)]
    head = [(x + reach * math.sin(t), middle + reach * math.cos(t)) for t in turns]
    return [(x - half - grow, z[0]), (x + half + grow, z[0]), *head]


def square(
    x: float, z: tuple[float, float], wide: float, rise: float = 0.0, grow: float = 0.0, n: int = 1
) -> Outline:
    """As `arched`, under a level head."""
    half = wide / 2 + grow
    return [(x - half, z[0]), (x + half, z[0]), (x + half, z[1] + grow), (x - half, z[1] + grow)]


def horseshoe(x: float, z: float, r: float, foot: float = 0.0, n: int = 14) -> Outline:
    """The outline of a gateway under a horseshoe arch about a middle at z, drawn in below it, down to `foot`."""
    low = 180.0 / 7
    ring = arc(x, z, r, -low, 180.0 + low, n)
    return [(ring[-1][0], foot), (ring[0][0], foot), *ring]


def inset(line: Outline, by: float) -> Outline:
    """A line, open at its ends, moved to its left by so much, mitred at its corners."""
    spots = [Vector(p) for p in line]
    ways = [(q - p).normalized() for p, q in pairwise(spots)]
    out = []
    for i, p in enumerate(spots):
        before, after = ways[max(0, i - 1)], ways[min(i, len(ways) - 1)]
        lean = (before + after).normalized()
        over = Vector((-lean.y, lean.x)) / max(0.5, lean.dot(after))
        out.append(tuple(p + over * by))
    return out


def skirted(plan: Outline, out: float) -> Outline:
    """The ground line of something that stands out from a wall, from where it leaves the wall to where it comes back to it,
    `out` metres bigger all round, its ends still on the wall."""
    line = [Vector(p) for p in inset(plan, -out)]
    for end, before in ((0, 1), (-1, -2)):
        way = line[end] - line[before]
        if abs(way.y) > 1e-6:
            line[end] -= way * (line[end].y / way.y)
    return [tuple(p) for p in line]


def lattice(paint: Paint, across: int = 9, width: float = 0.3) -> Callable[[int, float], Paint]:
    """A net of diamonds in another paint for `Building.tiles`, so many tiles wide and as many courses high."""

    def picked(row: int, a: float) -> Paint | None:
        col = math.floor(a / width)
        return paint if (col + row) % across == 0 or (col - row) % across == 0 else None

    return picked


def free(low: float, high: float, z: float, holes: Sequence[Hole]) -> Iterator[tuple[float, float]]:
    """What of a level line along a wall crosses no opening."""
    for x0, x1, z0, z1 in sorted(holes):
        if z0 < z < z1 and x1 > low and x0 < high:
            if x0 - low > 0.02:
                yield low, x0
            low = max(low, x1)
    if high - low > 0.02:
        yield low, high


class Townhouse(Building):
    """One house of a town's street, gathered face by face."""

    # Walls and mouldings

    def girdle(
        self,
        half: tuple[float, float],
        section: Outline,
        paint: Paint,
        turns: Sequence[float] = (0, 90, 180, 270),
    ) -> None:
        """A moulding round a house `half` as long and deep, mitred at its corners: how far out and how high it goes, from the
        bottom up."""
        with self.even(), self.slight():
            for turn in turns:
                long, out = half if turn in (0, 180) else half[::-1]
                with self.on_wall(turn, out):
                    for (o0, z0), (o1, z1) in pairwise(section):
                        corners = [(-long - o0, -o0, z0), (long + o0, -o0, z0)]
                        corners += [(long + o1, -o1, z1), (-long - o1, -o1, z1)]
                        self.face(corners, paint, (0, z0 - z1, o0 - o1))

    def cornice(self, x: tuple[float, float], section: Outline, paint: Paint) -> None:
        """A moulding along part of a wall, its ends closed: how far out and how high it goes, from the bottom up."""
        with self.even(), self.slight():
            for (o0, z0), (o1, z1) in pairwise(section):
                corners = [(x[0], -o0, z0), (x[1], -o0, z0), (x[1], -o1, z1), (x[0], -o1, z1)]
                self.face(corners, paint, (0, z0 - z1, o0 - o1))
            back = [(0.0, section[-1][1]), (0.0, section[0][1])]
            for u, way in zip(x, (-1, 1), strict=True):
                self.face(
                    [(u, -o, z) for o, z in (*section, *back)], paint.shaded(0.95), (way, 0, 0)
                )

    def moulded(self, plan: Outline, section: Outline, paint: Paint) -> None:
        """A moulding round something that stands out from a wall, such as a bay, along its ground line: how far out of it and
        how high it goes, from the bottom up."""
        with self.even():
            for (o0, z0), (o1, z1) in pairwise(section):
                low, high = skirted(plan, o0), skirted(plan, o1)
                for (p, q), (r, s) in zip(pairwise(low), pairwise(high), strict=True):
                    way = Vector((q[1] - p[1], p[0] - q[0])).normalized() * (z1 - z0)
                    corners = [(*p, z0), (*q, z0), (*s, z1), (*r, z1)]
                    self.face(corners, paint, (way.x, way.y, o0 - o1))

    @contextmanager
    def facet(self, a: tuple[float, float], b: tuple[float, float]) -> Iterator[None]:
        """What is drawn in here as on a wall stands on the one from a to b, two spots on the ground, a on its left as it is
        seen from outside."""
        turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        with self.moved((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0, turn):
            yield

    def quoins(
        self,
        half: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        seed: int,
        high: float = 0.38,
        long: tuple[float, float] = (0.6, 0.34),
        proud: float = 0.03,
    ) -> None:
        """Blocks of stone up the four corners of a house `half` as long and deep, long and short by turns."""
        rng = random.Random(seed)
        rows = round((z[1] - z[0]) / high)
        tall = (z[1] - z[0]) / rows
        with self.even(), self.slight():
            for turn in (0, 90, 180, 270):
                reach, out = half if turn in (0, 180) else half[::-1]
                with self.on_wall(turn, out):
                    for side in (-1, 1):
                        for row in range(rows):
                            deep = long[(row + (turn in (90, 270))) % 2]
                            low, top = z[0] + row * tall, z[0] + (row + 1) * tall
                            near, far = side * (reach - deep), side * (reach + proud)
                            stone = paint.varied(rng, 0.05)
                            block = [(near, -proud, low), (far, -proud, low)]
                            block += [(far, -proud, top), (near, -proud, top)]
                            self.face(block, stone, (0, -1, 0))
                            with self.fine():
                                end = [(near, -proud, low), (near, 0, low), (near, 0, top)]
                                end.append((near, -proud, top))
                                self.face(end, stone.shaded(0.8), (-side, 0, 0))
                                joint = ((near, top - 0.006), (far, top - 0.006))
                                self._strip(*joint, 0.014, stone.shaded(0.62), -proud - 0.001)

    def gauged(
        self,
        x: float,
        z: float,
        wide: float,
        rise: float,
        paint: Paint,
        high: float = 0.27,
        key: Paint | None = None,
        out: float = 0.014,
        n: int = 11,
    ) -> None:
        """A low arch of rubbed bricks over an opening whose crown is at z, its joints fanning out from one middle, and a
        keystone standing out of it."""
        half = wide / 2 + 0.03
        r = (half * half + rise * rise) / (2 * rise)
        lean = math.asin(half / r)

        def spot(turn: float, up: float) -> tuple[float, float]:
            return x + (r + up) * math.sin(turn), z - r + (r + up) * math.cos(turn)

        with self.even(), self.slight():
            turns = [-lean + 2 * lean * i / 4 for i in range(5)]
            for s, t in pairwise(turns):
                corners = [spot(s, 0.0), spot(t, 0.0), spot(t, high), spot(s, high)]
                self.face([(u, -out, v) for u, v in corners], paint, (0, -1, 0))
            if key:
                wedge = [spot(-0.6 * lean / n, -0.02), spot(0.6 * lean / n, -0.02)]
                wedge += [spot(1.3 * lean / n, high + 0.06), spot(-1.3 * lean / n, high + 0.06)]
                self.sheet("side", wedge, (-0.05, 0.0), key)
            with self.fine():
                for i in range(1, n):
                    turn = -lean + 2 * lean * i / n
                    ends = (spot(turn, 0.0), spot(turn, high))
                    self._strip(*ends, 0.012, paint.shaded(0.66), -out - 0.001)

    def ashlar(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        seed: int,
        holes: Sequence[Hole] = (),
        course: float = 0.42,
    ) -> None:
        """Cut stone in courses over an oblong of wall, each a little darker towards its foot, so that the courses show from
        afar with no line to break into dots. Up close come the joints."""
        rng = random.Random(seed)
        rows = max(1, round((z[1] - z[0]) / course))
        high = (z[1] - z[0]) / rows
        for row in range(rows):
            low, top = z[0] + row * high, z[0] + (row + 1) * high
            stone = paint.varied(rng, 0.018)
            outline = [(x[0], low), (x[1], low), (x[1], top), (x[0], top)]
            self.panel(
                outline, stone, holes, 1.7, tint=lambda p, z0=low: 0.9 + 0.15 * (p.z - z0) / high
            )
            with self.fine(), self.even():
                joint = paint.shaded(0.58)
                for a, b in free(*x, low + 0.02, holes):
                    self._strip((a, low + 0.015), (b, low + 0.015), 0.03, joint)
                    n = max(1, round((b - a) / 0.86))
                    for k in range(1, n):
                        u = a + (b - a) * (k + (0.25 if row % 2 else -0.25)) / n
                        if not any(
                            h[0] < u < h[1] and h[2] < top - 0.05 and h[3] > low for h in holes
                        ):
                            self._strip((u, low + 0.03), (u, top), 0.02, joint)

    def filled(
        self,
        opening: Outline,
        hole: Hole,
        widest: float,
        paint: Paint,
        tint: Tint | None = None,
        y: float = 0.0,
    ) -> None:
        """What of a wall is left between a round-headed opening, at its `widest` so high up, and the oblong hole that `panel`
        leaves for it."""
        x0, x1, z0, z1 = hole
        for p, q in edges(opening):
            at = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            corner = (x0 if at[0] < (x0 + x1) / 2 else x1, z0 if at[1] < widest else z1)
            if abs((q[0] - p[0]) * (corner[1] - p[1]) - (q[1] - p[1]) * (corner[0] - p[0])) < 1e-5:
                continue
            corners = [Vector((u, y, v)) for u, v in (p, q, corner)]
            tints = tuple(tint(c) for c in corners) if tint else ()
            self.face(corners, paint._replace(tints=tints), (0, -1, 0))

    def band(
        self,
        line: Outline,
        wide: float,
        y: tuple[float, float],
        paint: Paint,
        inner: Outline | None = None,
        edges: tuple[bool, bool] = (True, True),
    ) -> None:
        """A flat moulding along a line on a wall, lying to its left, from its face at y[0] back to y[1], such as round a
        window or up a gable. Up close its two `edges` show, the one along the line and the other."""
        front, back = y
        other = inner or inset(line, wide)
        pieces = list(zip(pairwise(line), pairwise(other), strict=True))
        for (p, q), (r, s) in pieces:
            self.face([(u, front, v) for u, v in (p, q, s, r)], paint, (0, -1, 0))
        with self.fine():
            for (p, q), (r, s) in pieces:
                sides = ((p, q), r), ((r, s), p)
                for ((a, b), c), shown in zip(sides, edges, strict=True):
                    if shown:
                        away = Vector(a) - Vector(c)
                        corners = [(*a, front), (*b, front), (*b, back), (*a, back)]
                        corners = [(u, w, v) for u, v, w in corners]
                        self.face(corners, paint.shaded(0.94), (away.x, 0, away.y))

    # Windows

    def arched_window(
        self,
        x: float,
        z: tuple[float, float],
        wide: float,
        rise: float,
        wall: Paint,
        surround: Paint,
        frame: Paint = WHITE,
        tint: Tint | None = None,
        deep: float = 0.13,
        architrave: float = 0.15,
        ring: float = 0.075,
        sill: float = 0.14,
        curtain: Paint | None = None,
        upright: bool = True,
        fan: bool = True,
        n: int = 8,
        head: Callable[..., Outline] = arched,
        rail: float | None = None,
    ) -> Hole:
        """A tall window under a `head` of some shape: a flat moulding round it, its reveal, a painted frame with a transom
        where its arch begins or a `rail` some way up it, the sky in the glass, curtains behind it and a sill. Gives back the
        oblong hole `panel` is to leave."""
        opening = head(x, z, wide, rise, n=n)
        half, spring = wide / 2, z[1] - rise
        hole = (x - half, x + half, *z)
        self.filled(opening, hole, spring, wall, tint)
        round_line = [*opening[1:], opening[0]]
        proud = 0.0
        if architrave:
            proud = 0.045
            outer = head(x, z, wide, rise, architrave, n)
            line = [*outer[1:], outer[0]]
            self.band(line, architrave, (-proud, 0.0), surround, round_line, (True, False))
        centre = Vector((x, spring))
        for p, q in pairwise(round_line):
            corners = [(p[0], -proud, p[1]), (q[0], -proud, q[1]), (q[0], deep, q[1])]
            corners.append((p[0], deep, p[1]))
            way = centre - (Vector(p) + Vector(q)) / 2
            self.face(corners, wall.shaded(0.86), (way.x, 0, way.y))
        low, high = z[0] + ring, z[1] - ring
        inside = head(x, (low, high), wide - 2 * ring, max(0.03, rise - ring), n=n)
        for (p, q), (r, s) in zip(edges(opening), edges(inside), strict=True):
            self.face([(u, deep, v) for u, v in (p, q, s, r)], frame, (0, -1, 0))
        glass = deep + 0.045
        a0, a1 = x - half + ring, x + half - ring
        self._sky(inside, glass)
        with self.fine():
            for p, q in edges(inside):
                corners = [(p[0], deep, p[1]), (q[0], deep, q[1])]
                corners += [(q[0], glass, q[1]), (p[0], glass, p[1])]
                way = centre - (Vector(p) + Vector(q)) / 2
                self.face(corners, frame.shaded(0.88), (way.x, 0, way.y))
        if curtain:
            self._drapes((a0, a1), (low, min(spring, high)), glass, curtain)
        cross = z[0] + rail * (z[1] - z[0]) if rail else spring
        self._glazing_bar((a0, a1), (cross - 0.03, cross + 0.03), deep + 0.01, frame)
        if upright:
            self._glazing_bar(
                (x - 0.032, x + 0.032), (low, high if fan else cross), deep + 0.006, frame
            )
        with self.fine():
            for u0, u1 in ((a0, x - 0.032), (x + 0.032, a1)) if upright else ((a0, a1),):
                if cross - low < 0.2:
                    continue
                self._sash((u0, u1), (low, cross - 0.03), deep + 0.02, glass, frame)
                if rail:
                    self._sash((u0, u1), (cross + 0.03, spring), deep + 0.012, glass, frame)
                elif upright:
                    v = low + 0.62 * (cross - low)
                    self.box((u0, u1), (deep + 0.02, glass), (v - 0.014, v + 0.014), frame)
            if fan and rise > 0.2:
                for side in (-1, 1):
                    tip = (x + side * 0.62 * (a1 - x), spring + 0.8 * (rise - ring))
                    self._strip((x, cross), tip, 0.035, frame, deep + 0.012)
        if sill:
            self.sill((x - half - 0.12, x + half + 0.12), z[0] + 0.012, sill, surround, back=deep)
        else:
            foot = [(x - half, 0.0, z[0]), (x + half, 0.0, z[0])]
            foot += [(x + half, deep, z[0]), (x - half, deep, z[0])]
            self.face(foot, wall, (0, 0, 1))
        return hole

    def _glazing_bar(
        self, x: tuple[float, float], z: tuple[float, float], y: float, paint: Paint
    ) -> None:
        """A bar of a window: its face, and up close its sides."""
        (x0, x1), (z0, z1) = x, z
        self.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], paint, (0, -1, 0))
        with self.fine():
            lying = x1 - x0 > z1 - z0
            for side in (0, 1):
                a, b = ((x0, z[side]), (x1, z[side])) if lying else ((x[side], z0), (x[side], z1))
                corners = [
                    (a[0], y, a[1]),
                    (b[0], y, b[1]),
                    (b[0], y + 0.035, b[1]),
                    (a[0], y + 0.035, a[1]),
                ]
                way = (0, 0, 2 * side - 1) if lying else (2 * side - 1, 0, 0)
                self.face(corners, paint.shaded(0.88), way)

    def _sky(self, pane: Outline, y: float, paint: Paint = GLASS, light: float = 1.75) -> None:
        """A window's glass to a convex outline, the sky caught across its upper left corner."""
        x0, x1 = min(p[0] for p in pane), max(p[0] for p in pane)
        z0, z1 = min(p[1] for p in pane), max(p[1] for p in pane)
        a = (x0, z1 - 0.62 * (z1 - z0))
        b = (x0 + 0.72 * (x1 - x0), z1)
        for shape, tone in ((beside(pane, a, b), light), (beside(pane, b, a), 1.0)):
            if shape:
                self.face([(u, y, v) for u, v in shape], paint.shaded(tone), (0, -1, 0))

    def _drapes(
        self, x: tuple[float, float], z: tuple[float, float], y: float, paint: Paint
    ) -> None:
        """Curtains drawn back to both sides behind a window's glass, in more folds and under a pelmet up close."""
        (x0, x1), (z0, z1) = x, z
        wide, tall = x1 - x0, z1 - z0

        def fold(edge: float, way: int, a: float, b: float, off: float, tone: float) -> None:
            fall = [(a, z1), (b, z1), (0.55 * b, z0 + 0.32 * tall), (0.62 * b, z0)]
            fall += [(0.62 * a, z0), (0.55 * a, z0 + 0.32 * tall)]
            corners = [(edge + way * wide * u, y - off, v) for u, v in fall]
            self.face(corners, paint.shaded(tone), (0, -1, 0))

        for edge, way in ((x0, 1), (x1, -1)):
            fold(edge, way, 0.0, 0.33, 0.002, 0.94)
            with self.fine():
                fold(edge, way, 0.08, 0.15, 0.003, 0.76)
                fold(edge, way, 0.24, 0.33, 0.003, 0.8)
        with self.fine():
            for k in range(5):
                a, b = x0 + wide * k / 5, x0 + wide * (k + 1) / 5
                drop = [(a, z1), (b, z1), (b, z1 - 0.1 * tall), ((a + b) / 2, z1 - 0.15 * tall)]
                drop.append((a, z1 - 0.1 * tall))
                tone = paint.shaded(0.9 if k % 2 else 1.02)
                self.face([(u, y - 0.004, v) for u, v in drop], tone, (0, -1, 0))

    @small
    def apron(
        self,
        x: float,
        z: tuple[float, float],
        wide: float,
        paint: Paint,
        glaze: Glaze,
        rng: random.Random,
    ) -> None:
        """A flat panel under a window's sill with a row of glazed tiles let into it."""
        (z0, z1), half = z, wide / 2
        front = [
            (x - half, -0.03, z0),
            (x + half, -0.03, z0),
            (x + half, -0.03, z1),
            (x - half, -0.03, z1),
        ]
        self.face(front, paint.shaded(0.97), (0, -1, 0))
        with self.fine():
            self.box((x - half, x + half), (-0.028, 0.0), (z0, z1), paint.shaded(0.9))
        self.tiling(
            (x - half + 0.14, x + half - 0.14),
            (z0 + 0.09, z1 - 0.09),
            0.031,
            glaze[1:] + glaze[1:2],
            rng,
        )

    # Glazed tiles

    def tiling(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        out: float,
        glaze: Glaze,
        rng: random.Random,
        size: float = 0.18,
    ) -> None:
        """Square glazed tiles over an oblong of wall, `out` from its face: a few big fields from afar, and up close every tile
        of a shade of its own in its joints."""
        (x0, x1), (z0, z1) = x, z
        cols, rows = max(1, round((x1 - x0) / size)), max(1, round((z1 - z0) / size))
        wide, high = (x1 - x0) / cols, (z1 - z0) / rows

        def field(a: float, b: float, c: float, d: float, over: float, paint: Paint) -> None:
            y = -out - over
            self.face([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], paint, (0, -1, 0))

        for a, b in pairwise(cuts(x0, x1, 1.2)):
            for c, d in pairwise(cuts(z0, z1, 1.2)):
                field(a, b, c, d, 0.0, glaze[0].varied(rng, 0.05))
        with self.fine():
            field(x0, x1, z0, z1, 0.002, glaze[0].towards(WHITE, 0.62))
            for row in range(rows):
                for col in range(cols):
                    tile = (glaze[0] if (row + col) % 2 else glaze[1]).varied(rng, 0.09)
                    a, c = x0 + col * wide, z0 + row * high
                    field(a + 0.007, a + wide - 0.007, c + 0.007, c + high - 0.007, 0.004, tile)

    @small
    def tile_strip(
        self,
        x: float,
        z: tuple[float, float],
        glaze: Glaze,
        frame: Paint,
        rng: random.Random,
        wide: float = 0.36,
        proud: float = 0.1,
    ) -> None:
        """An upright strip of glazed tiles in a frame between two windows, a gilt flower on a stem growing out of its top."""
        half = wide / 2 + 0.06
        with self.even():
            self.box((x - half, x + half), (-proud, 0.0), (z[0] - 0.06, z[1] + 0.06), frame)
        self.tiling((x - wide / 2, x + wide / 2), z, proud + 0.001, glaze, rng)
        top = z[1] + 0.06
        with self.fine():
            self.box((x - 0.022, x + 0.022), (-0.045, 0.0), (top, top + 0.46), glaze[2])
            for side in (-1, 1):
                leaf = ribbon(
                    [(x, top + 0.1), (x + side * 0.13, top + 0.2), (x + side * 0.2, top + 0.38)],
                    [0.05, 0.07, 0.01],
                )
                self.sheet("side", leaf, (-0.05, 0.0), glaze[2].shaded(1.15))
        self.sunflower(x, top + 0.56, 0.16, -0.05)

    @small
    def sunflower(self, x: float, z: float, r: float, y: float = -0.03, petals: int = 12) -> None:
        """A gilt flower lying on a wall: a round from afar, its petals up close."""
        self._stud((x, y, z), r, GILT, 8)
        self._stud((x, y - 0.006, z), 0.46 * r, HEART, 6)
        with self.fine():
            self._stud((x, y - 0.012, z), 0.42 * r, HEART.shaded(0.72), 8)
            for k in range(petals):
                t = math.tau * k / petals
                way, over = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t)))
                points = [
                    0.42 * way,
                    0.78 * way - 0.17 * over,
                    1.16 * way,
                    0.78 * way + 0.17 * over,
                ]
                corners = [(x + r * p.x, y - 0.003 - 0.002 * (k % 2), z + r * p.y) for p in points]
                self.face(corners, GILT.shaded(1.1 if k % 2 else 0.86), (0, -1, 0))

    def flower_frieze(
        self,
        long: float,
        z: tuple[float, float],
        glaze: Glaze,
        step: float = 0.8,
        out: float = 0.02,
    ) -> None:
        """What lies on a band of glazed tiles under a cornice, along a wall so long: gilt flowers on curling stems."""
        n = round(long / step)
        middle, high = (z[0] + z[1]) / 2, z[1] - z[0]
        for k in range(n):
            x = long * ((k + 0.5) / n - 0.5)
            self.sunflower(x, middle, 0.31 * high, -out - 0.012)
            with self.fine(), self.slight():
                pitch = long / n
                for side in (-1, 1):
                    stem = [(x + side * u * pitch, middle + side * v * high) for u, v in CURL]
                    self.face(
                        [(u, -out - 0.004, v) for u, v in ribbon(stem, CURL_WIDE)],
                        glaze[1],
                        (0, -1, 0),
                    )
                self._strip(
                    (x + pitch / 2, z[0]), (x + pitch / 2, z[1]), 0.014, glaze[2], -out - 0.003
                )

    # Shops

    def shop_window(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        goods: Sequence[Paint],
        rng: random.Random,
        riser: float = 0.52,
        bars: int = 3,
        dress: str = "boxes",
    ) -> Hole:
        """A shop's window in a painted frame over a panelled riser, dressed with goods on two shelves."""
        (x0, x1), (z0, z1) = x, z
        low = z0 + riser
        self.box((x0, x1), (-0.05, 0.1), (z0, low), paint.shaded(0.86))
        n = max(1, round((x1 - x0) / 1.1))
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n + 0.1, x0 + (x1 - x0) * (k + 1) / n - 0.1
            field = [
                (a, -0.052, z0 + 0.1),
                (b, -0.052, z0 + 0.1),
                (b, -0.052, low - 0.09),
                (a, -0.052, low - 0.09),
            ]
            self.face(field, paint.shaded(0.56), (0, -1, 0))
            with self.fine():
                g = 0.05
                raised = [(a + g, -0.062, z0 + 0.1 + g), (b - g, -0.062, z0 + 0.1 + g)]
                raised += [(b - g, -0.062, low - 0.09 - g), (a + g, -0.062, low - 0.09 - g)]
                self.face(raised, paint.shaded(0.95), (0, -1, 0))
        self.box((x0 - 0.03, x1 + 0.03), (-0.13, 0.1), (low, low + 0.07), paint.shaded(1.25))
        for side, way in ((x0, 1), (x1, -1)):
            a, b = sorted((side, side + way * 0.09))
            self.box((a, b), (-0.05, 0.1), (low + 0.07, z1), paint)
        glass, foot = 0.1, low + 0.07
        self._sky([(x0, foot), (x1, foot), (x1, z1), (x0, z1)], glass, SHOP_GLASS, 1.45)
        self._dressed((x0 + 0.12, x1 - 0.12), foot, glass - 0.004, goods, rng, dress)
        cross = z1 - 0.42
        self.box((x0, x1), (0.02, glass), (cross - 0.03, cross + 0.03), paint)
        for k in range(1, bars):
            u = x0 + (x1 - x0) * k / bars
            self.box((u - 0.03, u + 0.03), (0.0, glass), (foot, z1), paint)
        return x0, x1, z0, z1

    def _dressed(
        self,
        x: tuple[float, float],
        z: float,
        y: float,
        goods: Sequence[Paint],
        rng: random.Random,
        dress: str,
    ) -> None:
        """What stands in a shop's window, flat just before its glass, as behind it: boxes and jars, flowers in vases or rows of
        books."""
        for shelf, (low, tall) in enumerate(((z + 0.01, 0.42), (z + 0.62, 0.36))):
            if shelf:
                self.face(
                    [
                        (x[0], y, low - 0.035),
                        (x[1], y, low - 0.035),
                        (x[1], y, low),
                        (x[0], y, low),
                    ],
                    LACE.shaded(0.9),
                    (0, -1, 0),
                )
            if dress == "books":
                self._spines(x, low, tall, y, goods, rng)
                continue
            u = x[0] + rng.uniform(0.0, 0.1)
            while u < x[1] - 0.16:
                wide = rng.uniform(0.17, 0.3)
                high = tall * rng.uniform(0.55, 1.0)
                paint = rng.choice(goods).as_("glass").varied(rng, 0.12)
                b = min(x[1], u + wide)
                if dress == "flowers":
                    self._bunch(((u + b) / 2, y, low), b - u, high, paint, rng)
                else:
                    corners = [(u, y, low), (b, y, low), (b, y, low + high), (u, y, low + high)]
                    self.face(corners, paint, (0, -1, 0))
                    with self.fine():
                        tie = paint.shaded(0.55 if rng.random() < 0.5 else 1.5)
                        middle = (u + b) / 2
                        self._strip((middle, low), (middle, low + high), 0.03, tie, y - 0.001)
                        lid = low + high * rng.uniform(0.7, 0.85)
                        self._strip((u, lid), (b, lid), 0.02, tie, y - 0.001)
                u = b + rng.uniform(0.03, 0.1)

    def _spines(
        self,
        x: tuple[float, float],
        z: float,
        tall: float,
        y: float,
        goods: Sequence[Paint],
        rng: random.Random,
    ) -> None:
        """A shelf of books: sets of one binding from afar, every spine with its gilt title up close."""
        u = x[0]
        while u < x[1] - 0.1:
            b = min(x[1], u + rng.uniform(0.25, 0.5))
            paint = rng.choice(goods).as_("glass").varied(rng, 0.1)
            high = tall * rng.uniform(0.62, 0.95)
            corners = [(u, y, z), (b, y, z), (b, y, z + high), (u, y, z + high)]
            self.face(corners, paint, (0, -1, 0))
            with self.fine():
                n = max(2, round((b - u) / 0.065))
                for k in range(n):
                    c, d = u + (b - u) * k / n, u + (b - u) * (k + 1) / n
                    top = z + high * rng.uniform(0.92, 1.06)
                    spine = [(c, z), (d - 0.008, z), (d - 0.008, top), (c, top)]
                    tone = paint.varied(rng, 0.28)
                    self.face([(p, y - 0.001, q) for p, q in spine], tone, (0, -1, 0))
                    title = z + 0.72 * high
                    ends = (c + 0.012, title), (d - 0.02, title)
                    self._strip(*ends, 0.03, GILT.as_("glass"), y - 0.002)
            u = b + rng.choice((0.0, 0.0, 0.05))

    def _bunch(
        self,
        at: tuple[float, float, float],
        wide: float,
        high: float,
        paint: Paint,
        rng: random.Random,
    ) -> None:
        """Flowers in a vase, drawn flat."""
        x, y, z = at
        vase = [
            (x - 0.05, z),
            (x + 0.05, z),
            (x + 0.07, z + 0.4 * high),
            (x - 0.07, z + 0.4 * high),
        ]
        self.face([(u, y, v) for u, v in vase], CLAY.as_("glass").shaded(0.9), (0, -1, 0))
        r = 0.5 * wide
        self._stud((x, y - 0.001, z + 0.62 * high), r, FOLIAGE.as_("glass").shaded(0.8), 7)
        for _ in range(3):
            u, v = rng.uniform(-0.6, 0.6) * r, rng.uniform(-0.45, 0.75) * r
            self._stud(
                (x + u, y - 0.002, z + 0.64 * high + v), 0.42 * r, paint.varied(rng, 0.15), 6
            )
        with self.fine():
            for _ in range(7):
                u, v = rng.uniform(-0.8, 0.8) * r, rng.uniform(-0.6, 1.0) * r
                tone = paint.shaded(rng.uniform(0.75, 1.35))
                self._stud((x + u, y - 0.003, z + 0.64 * high + v), 0.2 * r, tone, 5)

    def fascia(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        words: str,
        font: str = "engraved",
        height: float = 0.33,
        length: float | None = None,
        out: float = 0.14,
    ) -> None:
        """The board over a shop with its name in gilt letters, between two brackets under a ledge."""
        (x0, x1), (z0, z1) = x, z
        self.box((x0, x1), (-out, 0.0), (z0, z1), paint)
        with self.fine():
            rim = [
                (x0 + 0.1, z0 + 0.07),
                (x1 - 0.1, z0 + 0.07),
                (x1 - 0.1, z1 - 0.07),
                (x0 + 0.1, z1 - 0.07),
            ]
            for p, q in edges(rim):
                self._strip(p, q, 0.016, GILT.shaded(0.8), -out - 0.002)
            middle = ((x0 + x1) / 2, (z0 + z1) / 2)
            self.lettering(
                words,
                "right",
                -out - 0.003,
                middle,
                height,
                GILT,
                font,
                length,
                paint.shaded(0.4),
                curves=2,
            )
        self.box((x0 - 0.06, x1 + 0.06), (-out - 0.07, 0.0), (z1, z1 + 0.06), paint.shaded(1.15))
        self.box(
            (x0 - 0.1, x1 + 0.1), (-out - 0.14, 0.0), (z1 + 0.06, z1 + 0.12), paint.shaded(1.35)
        )
        for u in (x0 + 0.02, x1 - 0.02):
            self.box((u - 0.08, u + 0.08), (-out - 0.05, 0.0), (z0 - 0.06, z1), paint.shaded(1.2))

    def awning(
        self,
        x: tuple[float, float],
        z: float,
        out: float,
        drop: float,
        stripes: tuple[Paint, Paint],
        wide: float = 0.32,
        valance: float = 0.27,
    ) -> None:
        """A striped canvas awning hung from a wall at z over a shop's window, falling by `drop` to its scalloped edge, on two
        iron arms up close."""
        x0, x1 = x
        n = max(3, 2 * round(((x1 - x0) / wide - 1) / 2) + 1)
        edge = z - drop
        with self.even():
            for k in range(n):
                a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                paint = stripes[k % 2]
                self.face(
                    [(a, 0, z), (a, -out, edge), (b, -out, edge), (b, 0, z)], paint, (0, -drop, out)
                )
                lobe = [(b, edge), (a, edge), (a, edge - 0.72 * valance)]
                lobe += [((3 * a + b) / 4, edge - 0.94 * valance), ((a + b) / 2, edge - valance)]
                lobe += [((a + 3 * b) / 4, edge - 0.94 * valance), (b, edge - 0.72 * valance)]
                self.face([(u, -out, v) for u, v in lobe], paint.shaded(0.94), (0, -1, 0))
            for u, way in ((x0, -1), (x1, 1)):
                self.face(
                    [(u, 0, z), (u, -out, edge), (u, 0, edge)], stripes[0].shaded(0.9), (way, 0, 0)
                )
                side = [
                    (u, 0, edge),
                    (u, -out, edge),
                    (u, -out, edge - 0.72 * valance),
                    (u, 0, edge - 0.72 * valance),
                ]
                self.face(side, stripes[1].shaded(0.9), (way, 0, 0))
        with self.fine():
            for u in (x0 + 0.05, x1 - 0.05):
                self.pipe([(u, 0, edge - 0.5), (u, -out + 0.02, edge - 0.02)], 0.014, IRON, 4)
            self.pipe([(x0, -out, edge), (x1, -out, edge)], 0.018, stripes[0].shaded(0.6), 4)

    def stand(
        self,
        x: tuple[float, float],
        goods: Sequence[Paint],
        rng: random.Random,
        cloth: Paint,
        books: bool = False,
        y: tuple[float, float] = (-0.92, -0.24),
        z: tuple[float, float] = (0.66, 0.96),
    ) -> None:
        """Crates tilted on a stand before a shop's window, each heaped with fruit of one kind or packed with books."""
        (x0, x1), (front, back), (low, high) = x, y, z
        long, lean = math.hypot(back - front, high - low), (high - low) / (back - front)
        self.box((x0 + 0.04, x1 - 0.04), (front + 0.05, back), (0.0, low - 0.02), cloth)
        n = round((x1 - x0) / 0.6)
        wide = (x1 - x0) / n
        with self.fine():
            for k in range(n):
                a, b = x0 + k * wide + 0.09, x0 + (k + 1) * wide - 0.09
                panel = [(a, 0.1), (b, 0.1), (b, low - 0.12), (a, low - 0.12)]
                self.face([(u, front + 0.047, v) for u, v in panel], cloth.shaded(1.5), (0, -1, 0))
        for k in range(n):
            crate = LOG.varied(rng, 0.12)
            fill = goods[k % len(goods)]
            with self.on_slope((x0 + (k + 0.5) * wide, front, low), 0.0, lean):
                reach = wide / 2 - 0.02
                for side in (-1, 1):
                    a, b = sorted((side * reach, side * (reach - 0.025)))
                    self.box((a, b), (0.0, long), (-0.02, 0.16), crate)
                for end in (0.0, long - 0.025):
                    self.box((-reach, reach), (end, end + 0.025), (-0.02, 0.16), crate.shaded(0.94))
                inside = (reach - 0.025, 0.025, long - 0.025)
                if books:
                    self._packed(inside, goods, rng)
                else:
                    self._heaped(inside, fill, rng)

    def _heaped(self, inside: tuple[float, float, float], fruit: Paint, rng: random.Random) -> None:
        """Fruit heaped in a crate, drawn flat: a bulging top from afar, every one of it up close."""
        reach, b0, b1 = inside
        middle = (0.0, (b0 + b1) / 2, 0.21)
        rim = [(-reach, b0), (0.0, b0), (reach, b0), (reach, middle[1])]
        rim += [(reach, b1), (0.0, b1), (-reach, b1), (-reach, middle[1])]
        for p, q in edges(rim):
            self.face([(*p, 0.12), (*q, 0.12), middle], fruit.varied(rng, 0.12), (0, 0, 1))
        with self.fine():
            cols, rows = round(2 * reach / 0.11), round((b1 - b0) / 0.095)
            for row in range(rows):
                for col in range(cols - row % 2):
                    a = reach * ((2 * col + 1 + row % 2) / cols - 1)
                    b = b0 + (b1 - b0) * (row + 0.5) / rows
                    swell = (1 - (a / reach) ** 2) * (1 - (2 * (b - b0) / (b1 - b0) - 1) ** 2)
                    at = Vector((a, b, 0.13 + 0.09 * swell + rng.uniform(-0.008, 0.01)))
                    self._fruit(at, rng.uniform(0.056, 0.064), fruit.varied(rng, 0.16), rng)

    def _fruit(self, at: Vector, r: float, paint: Paint, rng: random.Random) -> None:
        """The upper half of an apple or an orange, of six sides."""
        turn = rng.uniform(0, math.pi / 3)
        ways = [turn + k * math.pi / 3 for k in range(6)]
        low, high = (
            [at + Vector((math.cos(w) * wide * r, math.sin(w) * wide * r, up * r)) for w in ways]
            for wide, up in ((1.0, 0.0), (0.72, 0.68))
        )
        for k in range(6):
            corners = [low[k], low[(k + 1) % 6], high[(k + 1) % 6], high[k]]
            self.face(corners, paint, sum(corners, Vector()) / 4 - at)
        self.face(high, paint.shaded(1.05), (0, 0, 1))

    def _packed(
        self, inside: tuple[float, float, float], goods: Sequence[Paint], rng: random.Random
    ) -> None:
        """Books standing in a crate, drawn flat."""
        reach, b0, b1 = inside
        for row in range(2):
            c = b0 + (b1 - b0) * row / 2 + 0.03
            a = -reach + 0.01
            while a < reach - 0.05:
                b = min(reach - 0.01, a + rng.uniform(0.05, 0.12))
                tone = rng.choice(goods).varied(rng, 0.15)
                self.box((a, b - 0.006), (c, c + 0.24), (0.02, rng.uniform(0.2, 0.27)), tone)
                a = b

    # A gateway

    def gateway(
        self,
        x: float,
        z: float,
        r: float,
        wall: Paint,
        rings: Sequence[tuple[float, float, Paint]],
        wood: Paint,
        rng: random.Random,
        tint: Tint | None = None,
        deep: float = 0.32,
        shape: Callable[..., Outline] = horseshoe,
    ) -> Hole:
        """A carriage gateway under a round arch about a middle at z: flat rings round it, each so wide, so proud and of its
        paint, the outer one first, then the reveal and two leaves of panelled wood under a fan of wrought iron."""
        opening = shape(x, z, r)
        grown = r + sum(ring[0] for ring in rings)
        hole = (x - r, x + r, 0.0, z + r)
        self.filled(opening, hole, z, wall, tint)
        for wide, proud, paint in rings:
            outer, inner = shape(x, z, grown), shape(x, z, grown - wide)
            line = [*outer[1:], outer[0]]
            within = [*inner[1:], inner[0]]
            self.band(line, wide, (-proud, 0.0), paint, within)
            with self.fine(), self.slight():
                for p, q in zip(line, within, strict=True):
                    self._strip(p, q, 0.014, paint.shaded(0.72), -proud - 0.001)
            grown -= wide
        lip = max((proud for _, proud, _ in rings), default=0.0)
        line = [*opening[1:], opening[0]]
        for p, q in pairwise(line):
            corners = [
                (p[0], -lip, p[1]),
                (q[0], -lip, q[1]),
                (q[0], deep, q[1]),
                (p[0], deep, p[1]),
            ]
            way = Vector((x, z)) - (Vector(p) + Vector(q)) / 2
            self.face(corners, wall.shaded(0.8), (way.x, 0, way.y))
        foot = max(p[0] for p in opening if p[1] < 0.01) - x
        self.box((x - foot, x + foot), (-lip, deep), (-0.1, 0.17), IRON.towards(WHITE, 0.4))
        head = z + 0.05 * r
        reach = math.sqrt(r * r - (head - z) ** 2)
        for side in (-1, 1):
            jamb = sorted(
                (p for p in opening if (p[0] - x) * side > 1e-6 and p[1] < head), key=lambda p: p[1]
            )
            leaf = [(x, 0.0), *jamb, (x + side * reach, head), (x, head)]
            self.face([(u, deep, v) for u, v in leaf], wood.varied(rng, 0.05), (0, -1, 0))
            a, b = sorted((x + side * 0.09 * r, x + side * 0.8 * r))
            for low, high in (
                (0.12 * head, 0.34 * head),
                (0.4 * head, 0.62 * head),
                (0.68 * head, 0.93 * head),
            ):
                field = [(a, low), (b, low), (b, high), (a, high)]
                self.face([(u, deep - 0.002, v) for u, v in field], wood.shaded(0.62), (0, -1, 0))
                with self.fine():
                    raised = [
                        (a + 0.05, low + 0.05),
                        (b - 0.05, low + 0.05),
                        (b - 0.05, high - 0.05),
                        (a + 0.05, high - 0.05),
                    ]
                    self.face(
                        [(u, deep - 0.02, v) for u, v in raised], wood.shaded(1.12), (0, -1, 0)
                    )
                    for (p, q), light in zip(edges(raised), (1.3, 0.8, 0.6, 1.1), strict=True):
                        self._strip(p, q, 0.014, wood.shaded(light), deep - 0.021)
        with self.fine():
            self._strip((x, 0.0), (x, head), 0.02, wood.shaded(0.3), deep - 0.003)
        dome = [(x - reach, head), (x + reach, head), *(p for p in opening if p[1] > head)]
        self._sky(dome, deep + 0.02)
        self.box(
            (x - r, x + r), (deep - 0.05, deep + 0.02), (head - 0.05, head + 0.05), wood.shaded(0.8)
        )
        with self.fine():
            for k in range(1, 8):
                t = math.pi * k / 8
                foot = (x + 0.2 * r * math.cos(t), deep, head + 0.2 * r * math.sin(t))
                tip = (x + 0.98 * r * math.cos(t), deep, max(head, z + 0.98 * r * math.sin(t)))
                self.pipe([foot, tip], 0.014, IRON, 4)
            for share in (0.2, 0.58):
                bow = arc(x, head, share * r, 0, 180, 10)
                self.pipe([(u, deep, v) for u, v in bow], 0.014, IRON, 4, bend=0.0)
        return hole

    # Wrought iron

    def balcony(
        self,
        plan: Plan,
        z: float,
        paint: Paint,
        rng: random.Random,
        flower: Paint | None = None,
        thick: float = 0.2,
        high: float = 0.98,
        brackets: Sequence[float] = (),
        scrolls: bool = True,
        iron: Paint = IRON,
    ) -> None:
        """A balcony on a wall, its floor at z, to a line on the ground from the wall out and back to it: a moulded slab on
        curved brackets, a railing of wrought iron curling in whiplash scrolls between its bars, and flowers along it."""
        line = [Vector((u, -v, 0.0)) for u, v in plan]
        for level, way in ((z, 1), (z - thick, -1)):
            self.face(
                [p + Vector((0, 0, level)) for p in line],
                paint.shaded(1.0 if way > 0 else 0.8),
                (0, 0, way),
            )
        lip = 0.05
        for p, q in pairwise(line):
            out = Vector(((q - p).y, -(q - p).x, 0.0)).normalized()
            for low, top, proud, tone in (
                (z - thick, z - 0.4 * thick, 0.0, 0.95),
                (z - 0.4 * thick, z, lip, 1.02),
            ):
                corners = [
                    p + out * proud + Vector((0, 0, low)),
                    q + out * proud + Vector((0, 0, low)),
                ]
                corners += [
                    q + out * proud + Vector((0, 0, top)),
                    p + out * proud + Vector((0, 0, top)),
                ]
                self.face(corners, paint.shaded(tone), out)
            corners = [
                p + Vector((0, 0, z)),
                q + Vector((0, 0, z)),
                q + out * lip + Vector((0, 0, z)),
                p + out * lip + Vector((0, 0, z)),
            ]
            self.face(corners, paint.shaded(1.04), (0, 0, 1))
        for x in brackets:
            reach = max(v for _, v in plan) * 0.86
            under = z - thick
            scroll = [
                (0.0, under),
                (-reach, under),
                (-reach, under - 0.1),
                (-0.8 * reach, under - 0.17),
            ]
            scroll += [
                (-0.45 * reach, under - 0.24),
                (-0.22 * reach, under - 0.42),
                (-0.17 * reach, under - 0.7),
                (0.0, under - 0.78),
            ]
            self.sheet("front", scroll, (x - 0.09, x + 0.09), paint.shaded(0.94))
        self.railing(line, z, high, iron, scrolls)
        if flower:
            self.garland(line, z + high, flower, rng)

    @small
    def garland(
        self,
        line: Sequence[Vector],
        z: float,
        flower: Paint,
        rng: random.Random,
        step: float = 0.4,
    ) -> None:
        """Flowers in boxes hung along a railing whose top is at z, heaped over it and trailing down its front."""
        long = [0.0]
        for p, q in pairwise(line):
            long.append(long[-1] + (q - p).length)
        n = max(2, round((long[-1] - 0.3) / step))
        up = Vector((0, 0, 1))
        for k in range(n):
            at = 0.15 + (long[-1] - 0.3) * (k + 0.5) / n
            i = max(i for i in range(len(line) - 1) if long[i] <= at)
            way = (line[i + 1] - line[i]).normalized()
            out = Vector((way.y, -way.x, 0.0))
            spot = line[i] + way * (at - long[i]) + out * 0.05 + up * z
            fall = rng.uniform(0.24, 0.42)
            tufts = [(spot - up * 0.05, rng.uniform(0.15, 0.18), FOLIAGE)]
            tufts.append((spot + out * 0.07 - up * fall, rng.uniform(0.09, 0.12), FOLIAGE))
            for over in (rng.uniform(0.09, 0.15), rng.uniform(-0.12, 0.0), -fall):
                side = way * rng.uniform(-0.14, 0.14) + out * (0.05 if over > 0.05 else 0.15)
                paint = flower.varied(rng, 0.1)
                tufts.append((spot + side + up * over, rng.uniform(0.055, 0.075), paint))
            for j, (middle, r, paint) in enumerate(tufts):
                green = paint is FOLIAGE
                with self.fine() if j in (1, 4) else nullcontext():
                    if green:
                        self.head(middle, r, paint.shaded(rng.uniform(0.8, 0.95)), rng, 0.12)
                    else:
                        self.bloom(middle, r, paint, rng)
                with self.fine():
                    for _ in range(12 if green else 7):
                        turn = rng.uniform(-0.6, math.pi + 0.6)
                        face = way * math.cos(turn) + out * math.sin(turn)
                        face = (face + up * rng.uniform(-0.5, 1.1)).normalized()
                        size = rng.uniform(0.03, 0.05) if green else rng.uniform(0.028, 0.04)
                        shade = paint.varied(rng, 0.2 if green else 0.12)
                        self.leaf(
                            middle + face * r * rng.uniform(0.86, 1.1), size, face, shade, rng
                        )

    def bloom(self, at: Point, r: float, paint: Paint, rng: random.Random) -> None:
        """A round tuft of blossom of eight flat sides."""
        spot = Vector(at)
        turn = rng.uniform(0, math.pi / 2)
        ring = [
            spot
            + Vector((math.cos(turn + k * math.pi / 2), math.sin(turn + k * math.pi / 2), 0)) * r
            for k in range(4)
        ]
        for tip, light in ((spot + Vector((0, 0, r)), 1.12), (spot - Vector((0, 0, r)), 0.78)):
            for k in range(4):
                corners = [ring[k], ring[(k + 1) % 4], tip]
                shade = paint.shaded(light * rng.uniform(0.84, 1.16))
                self.face(corners, shade, sum(corners, Vector()) / 3 - spot)

    def railing(
        self,
        line: Sequence[Vector],
        z: float,
        high: float,
        iron: Paint = IRON,
        scrolls: bool = True,
        step: float = 0.3,
    ) -> None:
        """A railing of wrought iron along a line on the ground, standing at z: rails, bars and a scroll in every bay. From
        afar only its posts are left, as the rest is thinner than a pixel there."""
        long = [0.0]
        for p, q in pairwise(line):
            long.append(long[-1] + (q - p).length)

        def spot(at: float, up: float) -> Vector:
            i = max(i for i in range(len(line) - 1) if long[i] <= at + 1e-9)
            t = (at - long[i]) / max(1e-6, long[i + 1] - long[i])
            return line[i].lerp(line[i + 1], t) + Vector((0, 0, z + up))

        posts = max(2, round(long[-1] / 0.85))
        for k in range(posts + 1):
            x, y, foot = spot(long[-1] * k / posts, 0.0)
            self.box((x - 0.03, x + 0.03), (y - 0.03, y + 0.03), (foot, foot + high), iron)
        n = max(2, round(long[-1] / step))
        marks = sorted({*long, *(long[-1] * k / n for k in range(n + 1))})
        with self.fine():
            for up, r in ((high, 0.026), (0.1, 0.016), (0.8 * high, 0.012)):
                self.pipe([spot(m, up) for m in marks], r, iron, 4, bend=0.0)
            for k in range(n + 1):
                self.pipe(
                    [spot(long[-1] * k / n, 0.0), spot(long[-1] * k / n, high)], 0.013, iron, 4
                )
            for k in range(n):
                a, b = long[-1] * k / n, long[-1] * (k + 1) / n
                if not scrolls:
                    self.pipe(
                        [spot((a + b) / 2, 0.1), spot((a + b) / 2, 0.8 * high)], 0.01, iron, 3
                    )
                    continue
                way = 1 if k % 2 else -1
                curl = [
                    spot((a + b) / 2 + way * u * (b - a), 0.1 + (0.8 * high - 0.1) * v)
                    for u, v in WHIPLASH
                ]
                self.pipe(curl, 0.012, iron, 3, bend=0.0)

    # Chimneys and washing

    def tall_stack(
        self,
        wide: float,
        y: tuple[float, float],
        z: tuple[float, float],
        leaves: float,
        paint: Paint,
        band: Paint,
        rng: random.Random,
        pots: int = 5,
    ) -> None:
        """A chimney breast standing `y[0]` out from an end wall from its foot up, which goes on above where it `leaves` the
        wall as a stack reaching `y[1]` back: a band of another brick round its neck, a corbelled head and a row of pots, each
        its own height."""
        (front, back), (foot, top), half = y, z, wide / 2
        outline = [(-half, foot), (half, foot), (half, top), (-half, top)]
        self.panel(outline, paint, (), 2.4, front)
        for side in (-1, 1):
            for low, high, deep in ((foot, leaves, 0.0), (leaves, top, back)):
                for c, d in pairwise(cuts(low, high, 2.4)):
                    corners = [(side * half, front, c), (side * half, deep, c)]
                    corners += [(side * half, deep, d), (side * half, front, d)]
                    self.face(corners, paint, (side, 0, 0))
        for c, d in pairwise(cuts(leaves, top, 2.4)):
            corners = [(-half, back, c), (half, back, c), (half, back, d), (-half, back, d)]
            self.face(corners, paint, (0, 1, 0))
        reach = (half, (back - front) / 2)
        with self.moved(0.0, (front + back) / 2):
            neck = [(0.0, top - 1.75), (0.04, top - 1.74), (0.04, top - 1.52), (0.0, top - 1.5)]
            self.girdle(reach, neck, band)
            head = [(0.0, top - 0.8), (0.05, top - 0.78), (0.05, top - 0.64), (0.11, top - 0.62)]
            head += [(0.11, top - 0.48), (0.17, top - 0.46), (0.17, top - 0.2), (0.06, top - 0.16)]
            self.girdle(reach, [*head, (0.06, top)], paint)
            x, v = reach[0] + 0.06, reach[1] + 0.06
            slab = [(-x, -v, top), (x, -v, top), (x, v, top), (-x, v, top)]
            self.face(slab, paint.as_("matte").shaded(0.45), (0, 0, 1))
            for k in range(pots):
                u = wide * ((k + 0.5) / pots - 0.5) * 0.92
                tall, clay = rng.uniform(0.62, 0.9), CLAY.varied(rng, 0.12)
                self.pot((u, 0.0), top, 0.155, tall, clay, 7)

    @small
    def washing(
        self,
        x: tuple[float, float],
        y: float,
        z: float,
        cloths: Sequence[Paint],
        rng: random.Random,
    ) -> None:
        """Sheets, shirts and towels pegged to a line, each hanging a little askew."""
        with self.fine():
            self.pipe([(x[0], y, z + 0.02), (x[1], y, z + 0.02)], 0.008, WHITE, 3)
        u = x[0] + 0.12
        while u < x[1] - 0.3:
            wide, tall = rng.choice(((0.8, 1.0), (0.45, 0.62), (0.34, 0.75), (0.6, 0.55)))
            b = min(x[1] - 0.05, u + wide)
            paint = rng.choice(cloths).varied(rng, 0.05)
            n = 3
            for k in range(n):
                c, d = u + (b - u) * k / n, u + (b - u) * (k + 1) / n
                bulge = [0.05 * math.sin(math.pi * (p - u) / (b - u) * 1.5) for p in (c, d)]
                corners = [(c, y, z), (d, y, z), (d, y - bulge[1], z - tall)]
                corners.append((c, y - bulge[0], z - tall))
                self.face(corners, paint.shaded((1.0, 0.9, 1.04)[k]), (0, -1, 0))
            with self.fine():
                for p in (u + 0.04, b - 0.04):
                    self.box(
                        (p - 0.008, p + 0.008), (y - 0.012, y + 0.012), (z - 0.03, z + 0.05), LOG
                    )
            u = b + rng.uniform(0.06, 0.2)

    # Gables

    def gable(
        self,
        line: Outline,
        y: tuple[float, float],
        paint: Paint,
        coping: Paint,
        rim: Paint,
        window: Outline | None = None,
        edge: float = 0.2,
    ) -> None:
        """A gable cut to a line that runs from its left foot over its top to its right one, with a hole for a window: its two
        faces, its coping and, along the edge of its front, a band of another paint."""
        front, back = y
        with self.even():
            self.sheet("side", line[::-1], (front, back), paint, [window] if window else [], coping)
            self.band(line[::-1], edge, (front - 0.05, front), rim)


CURL = ((0.2, -0.1), (0.3, -0.02), (0.4, 0.12), (0.46, 0.28), (0.42, 0.36), (0.36, 0.3))
CURL_WIDE = (0.05, 0.05, 0.045, 0.04, 0.03, 0.02)
"""Half of the stem that joins one flower of a frieze to the next, from the flower's middle, and how wide it is."""
WHIPLASH = (
    (-0.42, 0.0),
    (-0.36, 0.24),
    (-0.1, 0.42),
    (0.24, 0.56),
    (0.4, 0.76),
    (0.22, 0.95),
    (-0.02, 0.86),
    (0.04, 0.7),
)
"""A scroll between two bars of a railing, across and up."""
