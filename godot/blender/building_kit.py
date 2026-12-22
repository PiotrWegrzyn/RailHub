"""What the trial's buildings are made of: walls, windows, doors, timber frames, roofs laid tile by tile, gutters, chimneys,
flowers and what stands about a house, in metres.

A `Building` is a `train_kit.Train`, so it gathers faces painted in the game's colours, 0-255, and saves them as two
meshes: `body`, what shows at every zoom, and `fine`, what is drawn only up close (`with building.fine():`).

A wall is drawn as if it faced the viewer: x runs along it from its middle to the right, y into it from its face at 0, so
what stands proud of it has y below nothing, and z up from the ground. `on_wall` then stands it where it belongs. A slope
of a roof is drawn flat: x along its eave, y up the slope and z out of it, and `on_slope` lays it in place.

Besides `train_kit`'s finishes there is `brick`: a paint such as `RED_BRICK` laid in courses, every brick a shade of its own,
from the one picture of brickwork in `godot/textures` that all models share.
"""

from __future__ import annotations

import json
import math
import random
import struct
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from functools import wraps
from itertools import pairwise
from pathlib import Path

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal
from train_kit import FINISHES, OUT, Outline, Paint, Point, Tint, Train, arc, grain, ribbon

type Hole = tuple[float, float, float, float]
"""An oblong opening in a wall: x from and to, z from and to."""

FINISHES["brick"] = (0.95, 0.0)
BRICKWORK = 4.0
"""How many metres of wall, both ways, the picture of brickwork covers before it comes again."""
BRICKS = "../textures/brick.png"
"""Where that picture lies, seen from a saved model. `build_textures.py` draws it."""

# The scene's sun and its tone curve make every paint paler and its shaded side bluer, so these are deeper and warmer than
# what they are to look like: a lit wall, roof or board comes out as the game draws it.
WHITE = Paint((255, 250, 236), "matte")
OAK = Paint((82, 48, 26), "matte")
STONE = Paint((160, 146, 128), "matte")
STEP = Paint((214, 202, 184), "matte")
ZINC = Paint((116, 120, 124), "matte")
IRON = Paint((40, 40, 44), "matte")
BRASS = Paint((232, 186, 70), "matte")
BRICK = Paint((166, 72, 38), "matte")
RED_BRICK = Paint((216, 78, 46), "brick")
MORTAR = Paint((186, 168, 140), "matte")
CLAY = Paint((190, 88, 40), "matte")
SOOT = Paint((40, 32, 28), "matte")
SOIL = Paint((66, 50, 34), "matte")
LOG = Paint((186, 132, 74), "matte")
LADDER = Paint((92, 96, 100), "matte")
GLASS = Paint((44, 58, 82), "glass")
FOLIAGE = Paint((50, 108, 32), "matte")
GERANIUM = Paint((216, 16, 26), "matte")
PETUNIA = Paint((232, 96, 170), "matte")
MARIGOLD = Paint((246, 166, 14), "matte")
LACE = Paint((236, 230, 214), "glass")
LINEN = Paint((228, 206, 166), "glass")
CRETONNE = Paint((186, 62, 50), "glass")


def beside(shape: Outline, a: tuple[float, float], b: tuple[float, float]) -> Outline:
    """What of a convex shape lies to the left of the line from a to b."""
    sides = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for x, y in shape]
    kept: Outline = []
    for i, (p, here) in enumerate(zip(shape, sides, strict=True)):
        q, there = shape[(i + 1) % len(shape)], sides[(i + 1) % len(shape)]
        if here >= -1e-9:
            kept.append(p)
        if (here > 1e-9 and there < -1e-9) or (here < -1e-9 and there > 1e-9):
            t = here / (here - there)
            kept.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return kept if len(kept) > 2 and max(map(abs, sides)) > 1e-7 else []


def edges(outline: Outline) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """The sides of an outline, each from its first corner to its next."""
    return list(zip(outline, [*outline[1:], outline[0]], strict=True))


def clipped(shape: Outline, outline: Outline) -> Outline:
    """What of a convex shape lies inside a convex outline, both anticlockwise."""
    for a, b in edges(outline):
        shape = beside(shape, a, b)
    return shape


def cuts(low: float, high: float, step: float, at: Sequence[float] = ()) -> list[float]:
    """Where to cut a run into pieces of at most a step, and always at some places."""
    marks = sorted({low, high, *(m for m in at if low + 1e-6 < m < high - 1e-6)})
    found = [low]
    for a, b in pairwise(marks):
        n = max(1, math.ceil((b - a) / step - 0.01))
        found += [a + (b - a) * i / n for i in range(1, n + 1)]
    return found


def plaster(seed: float, foot: float = 0.45, strength: float = 0.05) -> Tint:
    """Limewash laid by hand: broad lighter and darker patches, a little darker where rain splashes up from the ground."""
    move = Vector((seed * 3.7, seed * 1.3, seed * 7.1))

    def tint(p: Vector) -> float:
        cloud = noise.noise(p / 1.3 + move) + 0.6 * noise.noise(p / 0.5 + move)
        return 1.0 + strength * cloud - 0.13 * max(0.0, 1.0 - (p.z - foot) / 0.7)

    return tint


class Slight(Paint):
    """The paint of something too small to keep the sky off the wall behind it."""

    __slots__ = ()


class Even(Paint):
    """The paint of something so long that the shade at its ends must not run along all of it."""

    __slots__ = ()


class SlightEven(Slight, Even):
    """The paint of something that is both."""

    __slots__ = ()


def small[**P, R](draw: Callable[P, R]) -> Callable[P, R]:
    """Makes what a method of `Building` draws too small to darken what stands round it."""

    @wraps(draw)
    def drawn(self: Building, *args: P.args, **kwargs: P.kwargs) -> R:
        with self.slight():
            return draw(self, *args, **kwargs)

    return drawn


class Building(Train):
    """One building, gathered face by face."""

    def __init__(self) -> None:
        super().__init__()
        self._tree: BVHTree | None = None
        self._seen: dict[tuple[float, ...], float] = {}

    # Where things stand

    @contextmanager
    def on_wall(
        self, turn: float, out: float, along: float = 0.0, up: float = 0.0
    ) -> Iterator[None]:
        """What is drawn in here as on a wall that faces the viewer stands on the one turned so far round, anticlockwise from
        above, `out` metres from the building's middle."""
        with self.moved(turn=turn), self.moved(along, -out, up):
            yield

    @contextmanager
    def on_slope(self, eave: Point, facing: float, pitch: float) -> Iterator[None]:
        """What is drawn in here flat lies on the slope of a roof: x along its eave from the point `eave`, y up the slope and
        z out of it. `facing` is the wall it looks over, turned as in `on_wall`, and `pitch` how many metres it climbs
        for each metre in."""
        turn = math.radians(facing)
        ahead = Vector((math.sin(turn), -math.cos(turn), 0.0))
        long = math.hypot(1.0, pitch)
        up = (Vector((0, 0, pitch)) - ahead) / long
        along = Vector((0, 0, 1)).cross(ahead)
        out = along.cross(up)
        foot = Vector(eave)
        with self.bent(lambda p: foot + along * p.x + up * p.y + out * p.z):
            yield

    @contextmanager
    def slight(self) -> Iterator[None]:
        """What is drawn in here, such as a sill or a flower box, is too small to darken what stands round it."""
        yield from self._painted_as(Slight)

    @contextmanager
    def even(self) -> Iterator[None]:
        """What is drawn in here is as light all along, however little sky its corners see."""
        yield from self._painted_as(Even)

    def _painted_as(self, kind: type[Paint]) -> Iterator[None]:
        start = len(self.faces)
        yield
        for i, (points, paint, fine) in enumerate(self.faces[start:], start):
            if not isinstance(paint, kind):
                paint = (kind if type(paint) is Paint else SlightEven)(*paint)
                self.faces[i] = (points, paint, fine)

    # Walls

    def panel(
        self,
        outline: Outline,
        paint: Paint,
        holes: Sequence[Hole] = (),
        step: float = 0.8,
        y: float = 0.0,
        tint: Tint | None = None,
        rim: float = 0.5,
    ) -> None:
        """A wall's face to a convex outline (x, z), anticlockwise, with openings in it, cut into pieces so that its tints
        show, and along a line `rim` below its slopes, so that the shade under a verge is as wide all the way up."""
        rakes = []
        for a, b in edges(outline):
            along = Vector(b) - Vector(a)
            if min(abs(along.x), abs(along.y)) > 1e-6:
                inward = Vector((-along.y, along.x)).normalized() * rim
                rakes.append((tuple(Vector(a) + inward), tuple(Vector(b) + inward)))
        xs = cuts(
            min(p[0] for p in outline),
            max(p[0] for p in outline),
            step,
            [m for hole in holes for m in hole[:2]],
        )
        zs = cuts(
            min(p[1] for p in outline),
            max(p[1] for p in outline),
            step,
            [m for hole in holes for m in hole[2:]],
        )
        for x0, x1 in pairwise(xs):
            for z0, z1 in pairwise(zs):
                x, z = (x0 + x1) / 2, (z0 + z1) / 2
                if any(h[0] < x < h[1] and h[2] < z < h[3] for h in holes):
                    continue
                pieces = [clipped([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], outline)]
                for a, b in rakes:
                    pieces = [
                        part
                        for piece in pieces
                        for part in (beside(piece, a, b), beside(piece, b, a))
                    ]
                for piece in filter(None, pieces):
                    corners = [Vector((u, y, v)) for u, v in piece]
                    tints = tuple(tint(p) for p in corners) if tint else ()
                    self.face(corners, paint._replace(tints=tints), (0, -1, 0))

    @small
    def beam(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        rng: random.Random,
        wide: float = 0.17,
        proud: float = 0.035,
        paint: Paint = OAK,
        step: float = 1.2,
        pegs: bool = True,
    ) -> None:
        """A timber of a frame from a to b, each (x, z), its face a hand's breadth proud of the plaster between, with the grain
        running along it and, up close, the lit edge, the shakes and the pegs of its joints."""
        start, end = Vector(a), Vector(b)
        long = (end - start).length
        way = (end - start) / long
        over = Vector((-way.y, way.x)) * wide / 2
        if over.y < 0 or (abs(over.y) < 1e-6 and over.x > 0):
            over = -over
        wood = paint.varied(rng, 0.1)
        n = max(1, round(long / step))

        def spot(p: Vector, y: float = -proud) -> Vector:
            return Vector((p.x, y, p.y))

        with self.tinted(grain((way.x, 0, way.y), 0.2, rng.uniform(0, 90))):
            for i in range(n):
                p, q = start.lerp(end, i / n), start.lerp(end, (i + 1) / n)
                self.face(
                    [spot(c) for c in (p - over, q - over, q + over, p + over)], wood, (0, -1, 0)
                )
        with self.even():
            for side in (1, -1):
                p, q = start + over * side, end + over * side
                corners = [spot(p), spot(q), spot(q, 0.0), spot(p, 0.0)]
                self.face(corners, wood.shaded(0.9), (over.x * side, 0, over.y * side))
        with self.fine():
            rim = over * (1 - 0.018 / wide)
            corners = [start + rim, end + rim, end + over, start + over]
            self.face([spot(c, -proud - 0.001) for c in corners], wood.shaded(1.3), (0, -1, 0))
            for _ in range(max(1, round(long / 1.1))):
                run = min(0.5, 0.6 * long) * rng.uniform(0.5, 1.0)
                p = (
                    start
                    + way * rng.uniform(0.04, long - run - 0.04)
                    + over * rng.uniform(-0.6, 0.5)
                )
                thin = over.normalized() * 0.004
                tip = p + way * run + thin * rng.uniform(-1.5, 1.5)
                middle = p.lerp(tip, 0.45)
                corners = [p, middle - thin, tip, middle + thin]
                self.face(
                    [spot(c, -proud - 0.0012) for c in corners], wood.shaded(0.42), (0, -1, 0)
                )
            for at in (start + way * 0.09, end - way * 0.09) if pegs and long > 0.7 else ():
                for side in (-0.4, 0.4):
                    self._stud(spot(at + over * side, -proud - 0.0014), 0.013, wood.shaded(0.55))

    def _stud(self, at: Point, r: float, paint: Paint, sides: int = 6) -> None:
        """A flat round spot on a wall: a peg's end or a nail's head."""
        x, y, z = at
        self.face(
            [(x + u, y, z + v) for u, v in arc(0, 0, r, 0, 360, sides)[:-1]], paint, (0, -1, 0)
        )

    def plinth(
        self,
        long: float,
        high: float,
        paint: Paint,
        seed: int,
        proud: float = 0.06,
        gaps: Sequence[tuple[float, float]] = (),
    ) -> None:
        """The foot of a wall: blocks of stone in two courses, each its own shade, under a sloping lighter weathering, but for
        its `gaps`, (x from, to), where a gate or a door comes down to the ground."""
        rng = random.Random(seed)
        reach = long / 2 + proud
        ends = [-reach, *(x for gap in sorted(gaps) for x in gap), reach]
        for start, stop in zip(ends[::2], ends[1::2], strict=True):
            self._footing(start, stop, high, paint, rng, proud)

    def _footing(
        self, start: float, stop: float, high: float, paint: Paint, rng: random.Random, proud: float
    ) -> None:
        lap = 0.07
        rows = [(-0.25, high * 0.45), (high * 0.45, high - lap)]
        for row, (z0, z1) in enumerate(rows):
            x = start
            while x < stop - 1e-6:
                end = min(stop, x + rng.uniform(0.6, 1.05) * (0.5 if row and x == start else 1.0))
                end = stop if stop - end < 0.3 else end
                block = paint.varied(rng, 0.09)
                corners = [(x, -proud, z0), (end, -proud, z0), (end, -proud, z1), (x, -proud, z1)]
                self.face(corners, block, (0, -1, 0))
                with self.fine():
                    joint = block.shaded(0.62)
                    y = -proud - 0.001
                    self._strip((x + 0.004, max(0.0, z0)), (x + 0.004, z1), 0.012, joint, y)
                    self._strip((x, z1 - 0.004), (end, z1 - 0.004), 0.012, joint, y)
                x = end
        cap = paint.shaded(1.12)
        for x0, x1 in pairwise(cuts(start, stop, 1.4)):
            lip = proud + 0.015
            stone = cap.varied(rng, 0.04)
            front = [(x0, -lip, high - lap), (x1, -lip, high - lap)]
            self.face(
                [*front, (x1, -lip, high - 0.025), (x0, -lip, high - 0.025)], stone, (0, -1, 0)
            )
            top = [
                (x0, -lip, high - 0.025),
                (x1, -lip, high - 0.025),
                (x1, 0.0, high),
                (x0, 0.0, high),
            ]
            self.face(top, stone.shaded(1.06), (0, -0.2, 1))

    def _strip(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        wide: float,
        paint: Paint,
        y: float = -0.001,
    ) -> None:
        """A flat line on a wall from a to b, each (x, z)."""
        start, end = Vector(a), Vector(b)
        way = (end - start).normalized()
        over = Vector((-way.y, way.x)) * wide / 2
        corners = [start - over, end - over, end + over, start + over]
        self.face([(c.x, y, c.y) for c in corners], paint, (0, -1, 0))

    def bricks(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        seed: int,
        y: float = 0.0,
        mortar: Paint = MORTAR,
        spread: float = 0.12,
    ) -> None:
        """Brickwork over an oblong of wall: a plain face from afar and, up close, every brick in its own shade."""
        rng = random.Random(seed)
        outline = [(x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1])]
        self.panel(outline, paint, y=y, tint=lambda p: 1 + 0.08 * noise.noise(p * 2.3))
        with self.fine():
            corners = [(x[0], y - 0.002, z[0]), (x[1], y - 0.002, z[0])]
            corners += [(x[1], y - 0.002, z[1]), (x[0], y - 0.002, z[1])]
            self.face(corners, mortar, (0, -1, 0))
            rows = max(1, round((z[1] - z[0]) / 0.075))
            tall = (z[1] - z[0]) / rows
            for row in range(rows):
                low = z[0] + row * tall
                edge = x[0] - (0.125 if row % 2 else 0.0)
                while edge < x[1] - 0.01:
                    a, b = max(edge, x[0]) + 0.005, min(edge + 0.25, x[1]) - 0.005
                    edge += 0.25
                    if b - a < 0.03:
                        continue
                    brick = paint.varied(rng, spread)
                    if rng.random() < 0.12:
                        brick = brick.shaded(0.72)
                    corners = [(a, y - 0.004, low + 0.005), (b, y - 0.004, low + 0.005)]
                    corners += [
                        (b, y - 0.004, low + tall - 0.005),
                        (a, y - 0.004, low + tall - 0.005),
                    ]
                    self.face(corners, brick, (0, -1, 0))

    # Windows and doors

    def window(
        self,
        x: float,
        z: tuple[float, float],
        wide: float,
        wall: Paint,
        frame: Paint = WHITE,
        deep: float = 0.1,
        ring: float = 0.075,
        rail: float = 0.68,
        sill: Paint | None = WHITE,
        out: float = 0.14,
        curtain: Paint | None = None,
        upright: bool = True,
    ) -> Hole:
        """A casement window in an opening centred at x: its reveal, a frame set `deep` into the wall, two sashes under a
        transom, the sky in the glass, curtains drawn back behind it and a sill to throw the rain off. Gives back the
        opening for `panel`."""
        x0, x1, (z0, z1) = x - wide / 2, x + wide / 2, z
        for side, way in ((x0, 1), (x1, -1)):
            corners = [(side, 0, z0), (side, deep, z0), (side, deep, z1), (side, 0, z1)]
            self.face(corners, wall.shaded(0.86), (way, 0, 0))
        a0, a1, c0, c1 = x0 + ring, x1 - ring, z0 + ring, z1 - ring
        glass = deep + 0.05
        for outer, inner, way in (
            (((x0, z0), (x1, z0)), ((a0, c0), (a1, c0)), (0, 0, 1)),
            (((x0, z1), (x1, z1)), ((a0, c1), (a1, c1)), (0, 0, -1)),
            (((x0, z0), (x0, z1)), ((a0, c0), (a0, c1)), (1, 0, 0)),
            (((x1, z0), (x1, z1)), ((a1, c0), (a1, c1)), (-1, 0, 0)),
        ):
            (p, q), (r, s) = outer, inner
            corners = [
                (p[0], deep, p[1]),
                (q[0], deep, q[1]),
                (s[0], deep, s[1]),
                (r[0], deep, r[1]),
            ]
            self.face(corners, frame, (0, -1, 0))
            corners = [
                (r[0], deep, r[1]),
                (s[0], deep, s[1]),
                (s[0], glass, s[1]),
                (r[0], glass, r[1]),
            ]
            self.face(corners, frame.shaded(0.88), way)
        self._pane((a0, a1), (c0, c1), glass, curtain)
        middle, cross = (a0 + a1) / 2, c0 + (c1 - c0) * rail
        with self.faint(GLASS.as_(frame.finish), 0.35):
            if upright:
                self.box((middle - 0.032, middle + 0.032), (deep + 0.006, glass), (c0, c1), frame)
            self.box((a0, a1), (deep + 0.01, glass), (cross - 0.03, cross + 0.03), frame)
        with self.fine():
            halves = ((a0, middle - 0.032), (middle + 0.032, a1)) if upright else ((a0, a1),)
            for u0, u1 in halves:
                for v0, v1 in ((c0, cross - 0.03), (cross + 0.03, c1)):
                    self._sash((u0, u1), (v0, v1), deep + 0.02, glass, frame)
        if sill is not None:
            self.sill((x0 - 0.08, x1 + 0.08), z0 + 0.012, out, sill, back=deep)
        return x0, x1, z0, z1

    def _sash(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        y: float,
        glass: float,
        paint: Paint,
        wide: float = 0.028,
    ) -> None:
        """The thin frame of one pane."""
        (x0, x1), (z0, z1) = x, z
        edge = paint.shaded(0.94)
        self.box((x0, x0 + wide), (y, glass), (z0, z1), edge)
        self.box((x1 - wide, x1), (y, glass), (z0, z1), edge)
        self.box((x0 + wide, x1 - wide), (y, glass), (z0, z0 + wide), edge)
        self.box((x0 + wide, x1 - wide), (y, glass), (z1 - wide, z1), edge)

    def _pane(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        y: float,
        curtain: Paint | None,
        sky: float = 1.75,
    ) -> None:
        """A window's glass, the sky caught across its upper corner, and the curtains drawn back behind it."""
        (x0, x1), (z0, z1) = x, z
        wide, tall = x1 - x0, z1 - z0
        slant = [(x0 + 0.66 * wide, z1), (x0, z1 - 0.72 * tall)]
        dark = [(x0, z0), (x1, z0), (x1, z1), *slant]
        light = [slant[0], (x0, z1), slant[1]]
        for shape, paint in ((dark, GLASS), (light, GLASS.shaded(sky))):
            self.face([(u, y, v) for u, v in shape], paint, (0, -1, 0))
        if curtain is None:
            return
        for edge, way in ((x0, 1), (x1, -1)):
            for k, tone in enumerate((1.0, 0.82, 1.04, 0.86)):
                a, b = 0.33 * k / 4, 0.33 * (k + 1) / 4
                fall = [(a, z1), (b, z1), (0.52 * b, z0 + 0.3 * tall), (0.6 * b, z0)]
                fall += [(0.6 * a, z0), (0.52 * a, z0 + 0.3 * tall)]
                corners = [(edge + way * wide * u, y - 0.002, v) for u, v in fall]
                self.face(corners, curtain.shaded(tone), (0, -1, 0))
        for k in range(6):
            a, b = x0 + wide * k / 6, x0 + wide * (k + 1) / 6
            drop = [(a, z1), (b, z1), (b, z1 - 0.1 * tall), ((a + b) / 2, z1 - 0.15 * tall)]
            drop.append((a, z1 - 0.1 * tall))
            tone = curtain.shaded(0.9 if k % 2 else 1.02)
            self.face([(u, y - 0.003, v) for u, v in drop], tone, (0, -1, 0))

    @small
    def sill(
        self,
        x: tuple[float, float],
        z: float,
        out: float,
        paint: Paint,
        back: float = 0.0,
        thick: float = 0.07,
    ) -> None:
        """A board or a slab under a window, its top falling a little away from the wall."""
        (x0, x1), low = x, z - thick
        lip = z - 0.02
        self.face(
            [(x0, -out, lip), (x1, -out, lip), (x1, back, z), (x0, back, z)], paint, (0, 0, 1)
        )
        front = [(x0, -out, low), (x1, -out, low), (x1, -out, lip), (x0, -out, lip)]
        self.face(front, paint.shaded(0.93), (0, -1, 0))
        for edge, way in ((x0, -1), (x1, 1)):
            end = [(edge, -out, low), (edge, 0.0, low), (edge, 0.0, z), (edge, -out, lip)]
            self.face(end, paint.shaded(0.9), (way, 0, 0))

    @small
    def shutters(
        self, x: float, z: tuple[float, float], wide: float, paint: Paint, gap: float = 0.02
    ) -> None:
        """A pair of louvred shutters folded back on the wall beside a window, each as wide as its half, with the slats and
        the ironwork up close."""
        leaf, proud = wide / 2, 0.045
        z0, z1 = z
        tall = z1 - z0
        for side in (-1, 1):
            near = x + side * (wide / 2 + gap)
            a, b = sorted((near, near + side * leaf))
            self.box((a, b), (-proud, 0.0), (z0, z1), paint)
            fields = ((z0 + 0.09, z0 + 0.4 * tall - 0.035), (z0 + 0.4 * tall + 0.035, z1 - 0.09))
            for c0, c1 in fields:
                field = [(a + 0.075, c0), (b - 0.075, c0), (b - 0.075, c1), (a + 0.075, c1)]
                corners = [(u, -proud - 0.0008, v) for u, v in field]
                self.face(corners, paint.shaded(0.66), (0, -1, 0))
                with self.fine():
                    n = round((c1 - c0) / 0.06)
                    for k in range(n):
                        low, high = c0 + (c1 - c0) * k / n, c0 + (c1 - c0) * (k + 0.8) / n
                        slat = [(a + 0.075, -proud - 0.016, low), (b - 0.075, -proud - 0.016, low)]
                        slat += [
                            (b - 0.075, -proud - 0.002, high),
                            (a + 0.075, -proud - 0.002, high),
                        ]
                        self.face(slat, paint.shaded(1.1), (0, -1, 0.4))
            with self.fine():
                for v in (z0 + 0.16, z1 - 0.16):
                    hinge = (near - side * 0.03, near + side * 0.17)
                    self.box(hinge, (-proud - 0.006, -proud), (v - 0.014, v + 0.014), IRON)
                hook = near + side * (leaf - 0.1)
                self.box((hook - 0.012, hook + 0.012), (-0.07, 0.0), (z0 - 0.09, z0 + 0.03), IRON)

    def plank_door(
        self,
        x: float,
        z: float,
        wide: float,
        tall: float,
        paint: Paint,
        frame: Paint,
        rng: random.Random,
        wall: Paint,
        deep: float = 0.09,
    ) -> Hole:
        """A door of upright planks on two strap hinges in a frame of posts and a head, its brass knob on the right."""
        x0, x1 = x - wide / 2, x + wide / 2
        self._door_frame((x0, x1), (z, z + tall), frame, wall, deep)
        n = 6
        for k in range(n):
            a, b = x0 + wide * k / n, x0 + wide * (k + 1) / n
            plank = paint.varied(rng, 0.13)
            with self.tinted(grain((0, 0, 1), 0.2, rng.uniform(0, 90))):
                for c, d in pairwise(cuts(z, z + tall, 0.45)):
                    corners = [(a, deep, c), (b, deep, c), (b, deep, d), (a, deep, d)]
                    self.face(corners, plank, (0, -1, 0))
            if k:
                with self.fine():
                    self._strip((a, z), (a, z + tall), 0.012, paint.shaded(0.35), deep - 0.001)
        for v in (z + 0.32, z + tall - 0.36):
            strap = ribbon(
                [(x0 + 0.01, v), (x0 + 0.5 * wide, v), (x0 + 0.78 * wide, v)], [0.075, 0.05, 0.02]
            )
            corners = [(u, deep - 0.008, w) for u, w in strap]
            self.face(corners, IRON, (0, -1, 0))
            with self.fine():
                for u in (0.08, 0.26, 0.46):
                    self._stud((x0 + u * wide, deep - 0.012, v), 0.012, IRON.shaded(1.6))
        self._knob(x1 - 0.1, deep, z + 0.47 * tall)
        return x0 - 0.075, x1 + 0.075, z, z + tall + 0.075

    def panel_door(
        self,
        x: float,
        z: float,
        wide: float,
        tall: float,
        paint: Paint,
        frame: Paint,
        wall: Paint,
        deep: float = 0.1,
        glazed: bool = False,
    ) -> Hole:
        """A joiner's door of four panels, or two under a pane of glass, in a painted frame."""
        x0, x1 = x - wide / 2, x + wide / 2
        self._door_frame((x0, x1), (z, z + tall), frame, wall, deep)
        self.face(
            [(x0, deep, z), (x1, deep, z), (x1, deep, z + tall), (x0, deep, z + tall)],
            paint,
            (0, -1, 0),
        )
        rows = ((z + 0.2, z + 0.44 * tall), (z + 0.44 * tall + 0.13, z + tall - 0.14))
        for row, (c, d) in enumerate(rows):
            if glazed and row:
                self._pane((x0 + 0.13, x1 - 0.13), (c, d), deep - 0.002, LACE)
                with self.fine():
                    self.box((x - 0.018, x + 0.018), (deep - 0.012, deep), (c, d), paint)
                continue
            for a, b in ((x0 + 0.12, x - 0.05), (x + 0.05, x1 - 0.12)):
                sunk = [
                    (a, deep - 0.001, c),
                    (b, deep - 0.001, c),
                    (b, deep - 0.001, d),
                    (a, deep - 0.001, d),
                ]
                self.face(sunk, paint.shaded(0.7), (0, -1, 0))
                with self.fine():
                    g = 0.035
                    raised = [(a + g, c + g), (b - g, c + g), (b - g, d - g), (a + g, d - g)]
                    corners = [(u, deep - 0.012, w) for u, w in raised]
                    self.face(corners, paint.shaded(1.08), (0, -1, 0))
                    for (p, q), light in zip(edges(raised), (1.25, 0.8, 0.6, 1.1), strict=True):
                        self._strip(p, q, 0.012, paint.shaded(light), deep - 0.013)
        self._knob(x1 - 0.07, deep, z + 0.47 * tall)
        return x0 - 0.075, x1 + 0.075, z, z + tall + 0.075

    def _door_frame(
        self, x: tuple[float, float], z: tuple[float, float], frame: Paint, wall: Paint, deep: float
    ) -> None:
        (x0, x1), (z0, z1) = x, z
        w = 0.075
        for a, b, way in ((x0 - w, x0, 1), (x1, x1 + w, -1)):
            self.face([(a, 0.0, z0), (b, 0.0, z0), (b, 0.0, z1), (a, 0.0, z1)], frame, (0, -1, 0))
            edge = b if way > 0 else a
            cheek = [(edge, 0.0, z0), (edge, deep, z0), (edge, deep, z1), (edge, 0.0, z1)]
            self.face(cheek, frame.shaded(0.85), (way, 0, 0))
        head = [(x0 - w, 0.0, z1), (x1 + w, 0.0, z1), (x1 + w, 0.0, z1 + w), (x0 - w, 0.0, z1 + w)]
        self.face(head, frame, (0, -1, 0))
        self.face(
            [(x0, 0.0, z0), (x1, 0.0, z0), (x1, deep, z0), (x0, deep, z0)],
            STEP.shaded(0.8),
            (0, 0, 1),
        )

    def _knob(self, x: float, y: float, z: float) -> None:
        self.box((x - 0.02, x + 0.02), (y - 0.006, y), (z - 0.09, z + 0.06), BRASS.shaded(0.75))
        with self.fine():
            self.turned(
                (x, y, z),
                (x, y - 1, z),
                [(0.0, 0.012), (0.035, 0.012), (0.045, 0.03), (0.07, 0.024), (0.076, 0.0)],
                BRASS,
                8,
            )

    # Before a door

    def steps(
        self,
        x: float,
        wide: float,
        rise: float,
        depth: float,
        rng: random.Random,
        n: int = 2,
        paint: Paint = STEP,
    ) -> None:
        """Steps of cut stone up to a door, each worn a little and of its own shade."""
        for k in range(n):
            out, top = depth * (n - k) / n, rise * (k + 1) / n
            spread = 0.0 if k else 0.1
            a, b = x - wide / 2 - spread, x + wide / 2 + spread
            stone = paint.varied(rng, 0.05)
            with self.tinted(lambda p, s=k: 1 + 0.07 * noise.noise(p * 3 + Vector((s, 4, 9)))):
                self.box((a, b), (-out, 0.0), (-0.2, top), stone, 0.018, stone.shaded(1.12))

    @small
    def hood(
        self,
        x: float,
        z: float,
        tiles: Paint,
        wood: Paint,
        seed: int,
        half: float = 0.82,
        out: float = 0.78,
        rise: float = 0.36,
    ) -> None:
        """A lean-to of tiles over a door on two brackets, its front edge at z and its back higher by `rise`."""
        pitch = rise / out
        long = math.hypot(out, rise)
        with self.on_slope((x, -out, z), 0.0, pitch):
            box = [(-half, 0.0), (half, 0.0), (half, long), (-half, long)]
            self.tiles(box, tiles, seed, course=0.2, width=0.2)
        for side in (-1, 1):
            edge = x + side * half
            low = [(edge, -out, z - 0.09), (edge, 0.0, z + rise - 0.09)]
            high = [(edge, 0.0, z + rise + 0.01), (edge, -out, z + 0.01)]
            self.face(low + high, wood.shaded(0.95), (side, 0, 0))
        front = [
            (x - half, -out, z - 0.09),
            (x + half, -out, z - 0.09),
            (x + half, -out, z),
            (x - half, -out, z),
        ]
        self.face(front, wood, (0, -1, 0))
        for side in (-1, 1):
            u = x + side * (half - 0.12)
            tip = -out + 0.07
            under = z - 0.1
            knee = [(0.0, z + rise - 0.1), (tip, under + 0.03), (tip, under - 0.04)]
            for k in range(1, 7):
                t = k / 7
                y = tip * (1 - t) ** 2 + 2 * t * (1 - t) * -0.13 - 0.07 * t**2
                w = (under - 0.04) * (1 - t) ** 2 + 2 * t * (1 - t) * (z - 0.12) + (z - 0.6) * t**2
                knee.append((y, w))
            knee += [(-0.07, z - 0.62), (0.0, z - 0.62)]
            self.sheet("front", knee, (u - 0.035, u + 0.035), wood.shaded(0.97))

    # Roofs

    def tiles(
        self,
        outline: Outline,
        paint: Paint,
        seed: int,
        course: float = 0.26,
        width: float = 0.3,
        lift: float = 0.024,
        spread: float = 0.09,
        origin: float = 0.0,
        bond: float = 0.5,
        pattern: Callable[[int, float], Paint | None] = lambda row, a: None,
    ) -> None:
        """Courses of plain tiles or slates laid over a slope to a convex outline, every course lapping the one below it and
        lying `bond` of a tile along from it.

        From afar they are runs of a few tiles, each in its own shade and darker up its slope, where the next course
        shades it, so that the courses show with no line to break into dots. Up close come tiles of odd shades and the
        joints between them and under every course, each a shade that deepens towards the joint for the same reason.
        `origin` is where the first course starts up the slope. A `pattern` picks out tiles of another colour, by which course
        a tile lies in and how far along its middle is.
        """
        rng = random.Random(seed)
        soft = 0.16 * width
        a_low, a_high = min(p[0] for p in outline), max(p[0] for p in outline)
        b_high = max(p[1] for p in outline)
        rows = math.ceil((b_high - origin) / course - 1e-6)
        for row in range(rows):
            b0, b1 = origin + row * course, origin + (row + 1) * course
            start = a_low - (bond * width if row % 2 else 0.0)
            count = math.ceil((a_high - start) / width - 1e-6)
            whole = clipped([(a_low, b0), (a_high, b0), (a_high, b1), (a_low, b1)], outline)
            if not whole:
                continue
            foot = sorted(a for a, b in whole if b < b0 + 1e-6)
            if len(foot) > 1:
                ends = [(foot[0], 0.0), (foot[-1], 0.0), (foot[-1], lift), (foot[0], lift)]
                with self.even():
                    self.face([(a, b0, h) for a, h in ends], paint.shaded(0.8), (0, -1, 0))
            glazes = [pattern(row, start + (i + 0.5) * width) for i in range(count)]
            k = 0
            while k < count:
                run = rng.choice((1, 2, 2, 3, 4))
                alike = (i for i in range(1, run) if k + i < count and glazes[k + i] != glazes[k])
                run = next(alike, run)
                a0, a1 = start + k * width, start + min(count, k + run) * width
                tone = 1.0 + rng.uniform(-spread, spread)
                piece = clipped([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], outline)
                self._course(piece, b0, course, lift, glazes[k] or paint, lambda a, b, t=tone: t)
                k += run
            with self.fine(), self.even():
                for i in range(count):
                    a = start + i * width
                    if rng.random() < 0.42:
                        tone = 1.0 + rng.choice((-1, 1)) * rng.uniform(0.5, 1.8) * spread
                        odd = [(a, b0), (a + width, b0), (a + width, b1), (a, b1)]
                        self._course(
                            clipped(odd, outline),
                            b0,
                            course,
                            lift,
                            glazes[i] or paint,
                            lambda a, b, t=tone: t,
                            0.001,
                        )
                    seam = [(a, b0), (a + soft, b0), (a + soft, b1), (a, b1)]

                    def deepen(u: float, v: float, a: float = a) -> float:
                        return 0.36 + 0.6 * min(1.0, (u - a) / soft)

                    self._course(clipped(seam, outline), b0, course, lift, paint, deepen, 0.002)
                under = clipped(
                    [(a_low, b0 - 0.06), (a_high, b0 - 0.06), (a_high, b0), (a_low, b0)], outline
                )
                if under and row:
                    corners = [(a, b, 0.004 + lift * (b0 - b) / course) for a, b in under]
                    tints = tuple(0.8 - 0.46 * (1 - (b0 - b) / 0.06) for _, b in under)
                    self.face(corners, paint._replace(tints=tints), (0, 0, 1))

    def _course(
        self,
        piece: Outline,
        b0: float,
        course: float,
        lift: float,
        paint: Paint,
        tone: Callable[[float, float], float],
        over: float = 0.0,
    ) -> None:
        """The face of a tile or of a run of them, tilted by the course under it."""
        if piece:
            climb = [(b - b0) / course for _, b in piece]
            tints = tuple(
                tone(a, b) * (1.1 - 0.34 * c) for (a, b), c in zip(piece, climb, strict=True)
            )
            corners = [
                (a, b, lift * (1 - c) + over) for (a, b), c in zip(piece, climb, strict=True)
            ]
            self.face(corners, paint._replace(tints=tints))

    def capping(
        self, a: Point, b: Point, paint: Paint, seed: int, r: float = 0.13, long: float = 0.36
    ) -> None:
        """Half-round tiles along a ridge or down a hip from its top a to its foot b, each lapping the next."""
        rng = random.Random(seed)
        start, end = Vector(a), Vector(b)
        n = max(1, round((end - start).length / long))
        for k in range(n):
            p, q = start.lerp(end, k / n), start.lerp(end, (k + 1) / n)
            tile = paint.varied(rng, 0.06)
            run = (q - p).length
            self.turned(
                p, q, [(0.0, 0.93 * r), (run, 1.04 * r)], tile, 6, caps=False, start=-100, sweep=200
            )
            with self.fine():
                self.turned(
                    p,
                    q,
                    [(run - 0.012, 1.05 * r), (run + 0.002, 1.05 * r)],
                    tile.shaded(0.45),
                    6,
                    caps=False,
                    start=-100,
                    sweep=200,
                )
        along = (end - start).normalized()
        out = along.cross(Vector((0, 0, 1)).cross(along)).normalized()
        side = along.cross(out)
        for spot, way, wide in ((start, -along, 0.93 * r), (end, along, 1.04 * r)):
            rim = [spot + side * wide * u + out * wide * v for u, v in arc(0, 0, 1, -10, 190, 6)]
            self.face(rim, paint.shaded(0.8), way)

    def board(
        self, line: Sequence[Point], deep: float, paint: Paint, outward: Point, thick: float = 0.05
    ) -> None:
        """A bargeboard or a fascia hanging under a line, its outer face looking `outward`."""
        out = Vector(outward).normalized()
        down = Vector((0, 0, -deep))
        for p, q in pairwise([Vector(p) for p in line]):
            self.face([p, q, q + down, p + down], paint, out)
            self.face([p, q, q - out * thick, p - out * thick], paint.shaded(1.1), (0, 0, 1))
            self.face(
                [p + down, q + down, q + down - out * thick, p + down - out * thick],
                paint.shaded(0.7),
                (0, 0, -1),
            )

    @small
    def gutter(
        self, a: Point, b: Point, outward: Point, paint: Paint = ZINC, r: float = 0.075
    ) -> None:
        """A half-round gutter along an eave from a to b, open to the sky, on iron brackets up close."""
        start, end, out = Vector(a), Vector(b), Vector(outward).normalized()
        turns = [math.radians(180 * i / 5) for i in range(6)]
        rows = [out * r * math.cos(t) + Vector((0, 0, -r * math.sin(t))) for t in turns]
        for p, q in pairwise(rows[:4]):
            self.face([start + p, end + p, end + q, start + q], paint, (p + q) / 2)
        rim = rows[0]
        with self.even():
            self.face(
                [start + rim, end + rim, end - rim, start - rim], paint.shaded(0.8), (0, 0, 1)
            )
        for spot, way in ((start, start - end), (end, end - start)):
            self.face([spot + p for p in rows], paint.shaded(0.9), way)
        with self.fine():
            inside = [start + rim * 0.6, end + rim * 0.6, end - rim * 0.8, start - rim * 0.8]
            with self.even():
                self.face([p + Vector((0, 0, 0.002)) for p in inside], paint.shaded(0.5), (0, 0, 1))
            n = max(2, round((end - start).length / 0.8))
            for i in range(n + 1):
                at = start.lerp(end, (i + 0.02) / (n + 0.04))
                along = (end - start).normalized() * 0.014
                for p, q in pairwise(rows[:4]):
                    corners = [at - along + p * 1.05, at + along + p * 1.05]
                    corners += [at + along + q * 1.05, at - along + q * 1.05]
                    self.face(corners, paint.shaded(0.6), (p + q) / 2)

    @small
    def downpipe(self, line: Sequence[Point], paint: Paint = ZINC, r: float = 0.05) -> None:
        """A round pipe from a gutter down a wall, with its collars up close."""
        self.pipe(line, r, paint, 5, bend=0.0)
        spots = [Vector(p) for p in line]
        long = max(pairwise(spots), key=lambda two: (two[1] - two[0]).length)
        with self.fine():
            for i in range(1, 4):
                at = long[0].lerp(long[1], i / 4)
                self.tube(
                    at + Vector((0, 0, 0.02)),
                    at - Vector((0, 0, 0.02)),
                    r * 1.18,
                    paint.shaded(0.72),
                    8,
                )

    # Chimneys

    def brick_stack(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        seed: int,
        pots: int = 2,
        paint: Paint = BRICK,
    ) -> None:
        """A chimney of brick with a corbelled head, a weathered capping and clay pots."""
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        middle, wide, deep = ((x0 + x1) / 2, (y0 + y1) / 2), x1 - x0, y1 - y0
        neck = z1 - 0.4
        rings = [
            (z0, neck, 0.0),
            (neck, neck + 0.075, 0.035),
            (neck + 0.075, neck + 0.3, 0.07),
            (neck + 0.3, z1, 0.03),
        ]
        for i, (low, high, out) in enumerate(rings):
            with self.moved(*middle, 0.0):
                for k, (long, reach) in enumerate(
                    ((wide, deep), (deep, wide), (wide, deep), (deep, wide))
                ):
                    with self.on_wall(90.0 * k, reach / 2 + out):
                        half = long / 2 + out
                        self.bricks(
                            (-half, half),
                            (low, high),
                            paint.shaded(0.94 if i == 2 else 1.0),
                            seed + 7 * i + k,
                        )
                if i:
                    top = [
                        (-wide / 2 - out, -deep / 2 - out, high),
                        (wide / 2 + out, -deep / 2 - out, high),
                    ]
                    top += [
                        (wide / 2 + out, deep / 2 + out, high),
                        (-wide / 2 - out, deep / 2 + out, high),
                    ]
                    self.face(top, paint.shaded(0.8) if i < 3 else MORTAR.shaded(0.72), (0, 0, 1))
        for k in range(pots):
            at = x0 + wide * (k + 0.5) / pots
            if deep > wide:
                spot = (middle[0], y0 + deep * (k + 0.5) / pots)
            else:
                spot = (at, middle[1])
            self.pot(spot, z1, 0.12, 0.42)

    def pot(
        self,
        at: tuple[float, float],
        z: float,
        r: float,
        tall: float,
        paint: Paint = CLAY,
        sides: int = 10,
    ) -> None:
        """A chimney pot, sooty inside."""
        foot, top = (*at, z), (*at, z + 1)
        profile = [
            (0.0, 1.12 * r),
            (0.05, 1.12 * r),
            (0.07, r),
            (tall - 0.09, 0.86 * r),
            (tall - 0.07, 1.04 * r),
            (tall, 1.04 * r),
        ]
        self.turned(foot, top, profile, paint, sides, caps=False)
        self.turned(
            foot,
            top,
            [(tall, 1.04 * r), (tall - 0.002, 0.7 * r)],
            paint.shaded(0.8),
            sides,
            caps=False,
        )
        self.turned(
            foot, top, [(tall - 0.03, 0.72 * r), (tall - 0.031, 0.0)], SOOT, sides, caps=False
        )

    def plaster_stack(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        cap: Paint,
        seed: int,
    ) -> None:
        """A limewashed chimney under a slab raised on four little piers, black between them with soot."""
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        with self.tinted(plaster(seed, z0 - 5, 0.06)):
            self.box(x, y, (z0, z1 - 0.12), paint)
        self.box(
            (x0 - 0.05, x1 + 0.05),
            (y0 - 0.05, y1 + 0.05),
            (z1 - 0.12, z1),
            paint.shaded(0.96),
            0.012,
            paint.shaded(1.05),
        )
        self.box((x0 + 0.06, x1 - 0.06), (y0 + 0.06, y1 - 0.06), (z1, z1 + 0.13), SOOT)
        for u in (x0, x1 - 0.16):
            for v in (y0, y1 - 0.16):
                self.box((u, u + 0.16), (v, v + 0.16), (z1, z1 + 0.16), paint.shaded(0.94))
        slab = ((x0 - 0.12, x1 + 0.12), (y0 - 0.12, y1 + 0.12), (z1 + 0.16, z1 + 0.27))
        self.box(*slab, cap, 0.02, cap.shaded(1.25))

    # Flowers

    def head(
        self, at: Point, r: float, paint: Paint, rng: random.Random, spread: float = 0.2
    ) -> None:
        """A round head of blossom or a clump of leaves: twenty flat sides, each a shade of its own."""
        start = len(self.faces)
        self.lump(at, r, paint, rng)
        self.faces[start:] = [
            (
                points,
                paint.shaded(
                    (1.12 if normal(points).z > 0 else 0.7) * rng.uniform(1 - spread, 1 + spread)
                ),
                fine,
            )
            for points, paint, fine in self.faces[start:]
        ]

    def leaf(self, at: Point, r: float, way: Point, paint: Paint, rng: random.Random) -> None:
        """One leaf or petal: a flat scrap facing about one way, with a crease down its middle."""
        out = (
            Vector(way).normalized() + Vector([rng.uniform(-0.55, 0.55) for _ in range(3)])
        ).normalized()
        first = out.cross(
            Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        ).normalized()
        side = out.cross(first)
        spot = Vector(at)
        tip, stem = spot + first * r, spot - first * r
        for way_, light in ((1, 1.12), (-1, 0.88)):
            edge = spot + side * way_ * 0.72 * r + out * 0.25 * r
            self.face([stem, tip, edge], paint.shaded(light * rng.uniform(0.86, 1.14)), out)

    @small
    def flowers(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: float,
        flower: Paint,
        rng: random.Random,
        leaves: Paint = FOLIAGE,
    ) -> None:
        """Leaves and round heads of blossom heaped along a box or over a pot whose rim is at z, trailing over its front."""
        (x0, x1), (y0, y1) = x, y
        long = x1 - x0
        middle = (y0 + y1) / 2
        n = max(2, round(long / 0.21))
        for k in range(n):
            u = x0 + long * (k + 0.5) / n
            at = (u, middle + rng.uniform(-0.02, 0.02), z + rng.uniform(0.0, 0.04))
            self.head(at, rng.uniform(0.115, 0.14), leaves.shaded(0.9), rng, 0.16)
        count = max(3, round(long / 0.15))
        for k in range(count):
            u = x0 + long * (k + rng.uniform(0.2, 0.8)) / count
            front = k % 3 == 1
            v = y0 - 0.05 if front else rng.uniform(y0 + 0.01, y1 - 0.03)
            at = (u, v, z + (rng.uniform(-0.03, 0.05) if front else rng.uniform(0.11, 0.17)))
            self.head(at, rng.uniform(0.05, 0.066), flower.varied(rng, 0.08), rng)
        with self.fine():
            for _ in range(round(long * 70)):
                u, lean = rng.uniform(x0 - 0.04, x1 + 0.04), rng.uniform(-1.2, 1.2)
                v = middle + 0.13 * math.sin(lean)
                at = (u, v, z + 0.02 + 0.13 * math.cos(lean) * rng.uniform(0.7, 1.05))
                self.leaf(
                    at, rng.uniform(0.028, 0.045), (0, math.sin(lean), math.cos(lean)), leaves, rng
                )
            for _ in range(round(long * 26)):
                at = (
                    rng.uniform(x0 - 0.03, x1 + 0.03),
                    y0 - rng.uniform(0.03, 0.06),
                    z - rng.uniform(0.0, 0.13),
                )
                self.leaf(at, rng.uniform(0.024, 0.04), (0, -1, 0.5), leaves, rng)
            for _ in range(round(long * 34)):
                u, lean = rng.uniform(x0 - 0.02, x1 + 0.02), rng.uniform(-1.3, 0.8)
                v = middle + 0.15 * math.sin(lean)
                at = (u, v, z + 0.05 + 0.13 * math.cos(lean))
                self.leaf(
                    at,
                    rng.uniform(0.018, 0.028),
                    (0, math.sin(lean), math.cos(lean)),
                    flower.varied(rng, 0.2),
                    rng,
                )

    @small
    def flower_box(
        self,
        x: float,
        z: float,
        wide: float,
        flower: Paint,
        rng: random.Random,
        paint: Paint = CLAY,
    ) -> None:
        """A box of flowers hung under a window, its rim at z."""
        x0, x1, y0, y1 = x - wide / 2, x + wide / 2, -0.235, -0.02
        self.box((x0, x1), (y0, y1), (z - 0.2, z - 0.03), paint.shaded(0.92))
        self.box((x0 - 0.012, x1 + 0.012), (y0 - 0.012, y1), (z - 0.03, z), paint)
        self.flowers((x0 + 0.04, x1 - 0.04), (y0 + 0.02, y1), z, flower, rng)

    def flower_pot(
        self,
        at: tuple[float, float],
        flower: Paint,
        rng: random.Random,
        r: float = 0.17,
        tall: float = 0.32,
    ) -> None:
        """A clay pot of flowers standing on the ground."""
        foot = (*at, 0.0)
        profile = [
            (0.0, 0.68 * r),
            (tall - 0.07, 0.95 * r),
            (tall - 0.065, 1.1 * r),
            (tall, 1.12 * r),
        ]
        self.turned(foot, (*at, 1.0), profile, CLAY.varied(rng, 0.08), 10, caps=False)
        self.turned(foot, (*at, 1.0), [(tall - 0.02, r), (tall - 0.021, 0.0)], SOIL, 10, caps=False)
        x, y = at
        self.flowers((x - 0.16, x + 0.16), (y - 0.13, y + 0.13), tall + 0.03, flower, rng)

    # What stands about

    def bench(
        self, x: tuple[float, float], paint: Paint, rng: random.Random, back: bool = False
    ) -> None:
        """A wooden bench against a wall."""
        (x0, x1) = x
        for v0, v1 in ((-0.56, -0.43), (-0.415, -0.285), (-0.27, -0.14)):
            self.box(
                (x0, x1), (v0, v1), (0.4, 0.455), paint.varied(rng, 0.1), 0.008, paint.shaded(1.2)
            )
        for u in (x0 + 0.12, x1 - 0.12):
            for v in (-0.5, -0.19):
                self.box(
                    (u - 0.035, u + 0.035), (v - 0.035, v + 0.035), (-0.05, 0.4), paint.shaded(0.62)
                )
            self.box((u - 0.03, u + 0.03), (-0.54, -0.16), (0.33, 0.4), paint.shaded(0.62))
        if back:
            for w in (0.6, 0.8):
                self.box(
                    (x0, x1),
                    (-0.12, -0.085),
                    (w - 0.05, w + 0.05),
                    paint.varied(rng, 0.1),
                    0.008,
                    paint.shaded(1.2),
                )
            for u in (x0 + 0.12, x1 - 0.12):
                self.box((u - 0.03, u + 0.03), (-0.085, -0.045), (-0.05, 0.86), paint.shaded(0.62))

    def kennel(self, wood: Paint, felt: Paint, rng: random.Random) -> None:
        """A dog's kennel of boards under a felt roof, its round door towards the viewer, standing about the origin."""
        half, deep, high, rise = 0.43, 0.5, 0.6, 0.42
        for k in range(4):
            a, b = -half + 2 * half * k / 4, -half + 2 * half * (k + 1) / 4
            top = [high + rise * (1 - abs(u) / half) for u in (a, b)]
            board = wood.varied(rng, 0.12)
            for v, way in ((-deep, -1), (deep, 1)):
                self.face(
                    [(a, v, 0.05), (b, v, 0.05), (b, v, top[1]), (a, v, top[0])], board, (0, way, 0)
                )
        for side in (-1, 1):
            for k in range(3):
                low, up = 0.05 + (high - 0.05) * k / 3, 0.05 + (high - 0.05) * (k + 1) / 3
                corners = [
                    (side * half, -deep, low),
                    (side * half, deep, low),
                    (side * half, deep, up),
                    (side * half, -deep, up),
                ]
                self.face(corners, wood.varied(rng, 0.12), (side, 0, 0))
        door = [(-0.2, 0.06), (0.2, 0.06), *[(u, v) for u, v in arc(0.0, 0.34, 0.2, 0, 180, 8)]]
        self.face(
            [(u, -deep - 0.002, v) for u, v in door], Paint((34, 26, 22), "matte"), (0, -1, 0)
        )
        pitch = rise / half
        over = 0.09
        for side in (-1, 1):
            eave = (half + over, high - over * pitch + 0.02)
            corners = [
                (side * eave[0], -deep - 0.08, eave[1]),
                (side * eave[0], deep + 0.08, eave[1]),
            ]
            corners += [
                (0.0, deep + 0.08, high + rise + 0.03),
                (0.0, -deep - 0.08, high + rise + 0.03),
            ]
            self.face(corners, felt.shaded(1.0 if side < 0 else 0.9), (side, 0, 1))
            self.board([corners[0], corners[3]], 0.07, wood.shaded(0.8), (0, -1, 0), 0.02)
            self.board([corners[1], corners[2]], 0.07, wood.shaded(0.8), (0, 1, 0), 0.02)
            self.board([corners[0], corners[1]], 0.04, felt.shaded(0.7), (side, 0, 0), 0.02)

    def woodpile(self, long: float, high: float, rng: random.Random, paint: Paint = LOG) -> None:
        """Split logs stacked against a wall, their sawn ends out, under a lean-to of boards."""
        self.box((-long / 2, long / 2), (-0.55, 0.0), (0.0, high), paint.shaded(0.34))
        rows = round(high / 0.15)
        for row in range(rows):
            n = round(long / 0.17) - row % 2
            for k in range(n):
                u = -long / 2 + long * (k + 0.5 + 0.5 * (row % 2)) / round(long / 0.17)
                r = rng.uniform(0.07, 0.088)
                shade = paint.varied(rng, 0.12)
                at = (u, -0.55 - rng.uniform(0.01, 0.05), high * (row + 0.5) / rows)
                self._stud(at, r, shade, 7)
                with self.fine():
                    self._stud((at[0], at[1] - 0.001, at[2]), 0.45 * r, shade.shaded(0.8), 7)
        for k in range(4):
            a, b = (
                -long / 2 - 0.08 + (long + 0.16) * k / 4,
                -long / 2 - 0.08 + (long + 0.16) * (k + 1) / 4,
            )
            board = Paint((120, 96, 70), "matte").varied(rng, 0.12)
            corners = [
                (a, -0.8, high + 0.1),
                (b, -0.8, high + 0.1),
                (b, 0.0, high + 0.42),
                (a, 0.0, high + 0.42),
            ]
            self.face(corners, board, (0, -0.3, 1))
            self.face(
                [(a, -0.8, high + 0.06), (b, -0.8, high + 0.06), corners[1], corners[0]],
                board.shaded(0.7),
                (0, -1, 0),
            )
        for u in (-long / 2, long / 2):
            self.box((u - 0.04, u + 0.04), (-0.72, -0.64), (-0.1, high + 0.1), OAK.shaded(1.2))

    def ladder(self, a: float, b: tuple[float, float], paint: Paint = LADDER) -> None:
        """A sweep's iron ladder lying up a slope a hand clear of its tiles, drawn flat as the slope is, only up close."""
        with self.fine():
            for side in (-0.2, 0.2):
                self.box((a + side - 0.02, a + side + 0.02), b, (0.08, 0.12), paint)
            n = round((b[1] - b[0]) / 0.3)
            for k in range(n):
                v = b[0] + (b[1] - b[0]) * (k + 0.5) / n
                self.box(
                    (a - 0.2, a + 0.2), (v - 0.015, v + 0.015), (0.09, 0.115), paint.shaded(1.3)
                )

    # Light that gets in nowhere

    def _open(self, p: Vector, way: Vector) -> float:
        """How light a point is by how much sky it sees: a little darker under eaves, in corners and at a wall's foot."""
        key = (*(round(c, 2) for c in p), *(round(c, 1) for c in way))
        if key not in self._seen:
            first = Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))
            side = way.cross(first).normalized()
            up = side.cross(way)
            start = p + way * 0.07
            shut = 0.0
            for lean, turn in SKY_WAYS:
                ray = way * math.cos(lean) + (
                    side * math.cos(turn) + up * math.sin(turn)
                ) * math.sin(lean)
                hit = self._tree.ray_cast(start, ray, 2.5) if self._tree else (None,)
                if hit[0] is not None:
                    shut += 1.0 - hit[3] / 2.5
                elif ray.z < 0 and start.z < 2.5 * -ray.z:
                    shut += 0.45 * (1.0 - max(0.0, start.z / -ray.z) / 2.5)
            self._seen[key] = 1.0 - 0.6 * shut / len(SKY_WAYS)
        return self._seen[key]

    def _mesh(self, name: str, faces: list[tuple[list[Vector], Paint, bool]]) -> None:
        points, polys = [], []
        for corners, paint, fine in self.faces:
            if (name == "fine" or not fine) and not isinstance(paint, Slight):
                polys.append(range(len(points), len(points) + len(corners)))
                points += corners
        self._tree = BVHTree.FromPolygons(points, polys)
        self._seen.clear()
        lit = []
        for corners, paint, fine in faces:
            if not isinstance(paint, Even):
                way = normal(corners)
                tints = paint.tints or (1.0,) * len(corners)
                tints = tuple(t * self._open(p, way) for p, t in zip(corners, tints, strict=True))
                paint = paint._replace(tints=tints)
            lit.append((corners, paint, fine))
        super()._mesh(name, lit)
        if any(paint.finish == "brick" for _, paint, _ in faces):
            _lay_bricks(bpy.data.objects[name].data)

    def save(self, name: str) -> None:
        super().save(name)
        if any(paint.finish == "brick" for _, paint, _ in self.faces):
            _share_bricks(OUT / f"{name}.glb")


def _lay_bricks(mesh: bpy.types.Mesh) -> None:
    """Lays the picture of brickwork over a mesh: its courses level from the ground up, along whichever way a wall runs."""
    spots = mesh.uv_layers.new(name="bricks").data
    brick = next(i for i, m in enumerate(mesh.materials) if m.name.endswith("brick"))
    for face in mesh.polygons:
        if face.material_index != brick:
            continue
        out = face.normal
        flat = abs(out.z) > 0.7
        along = Vector((1, 0, 0)) if flat else Vector((-out.y, out.x, 0.0)).normalized()
        up = Vector((0, 1, 0)) if flat else Vector((0, 0, 1))
        for corner in face.loop_indices:
            p = mesh.vertices[mesh.loops[corner].vertex_index].co
            spots[corner].uv = (p.dot(along) / BRICKWORK, p.dot(up) / BRICKWORK)


def _share_bricks(path: Path) -> None:
    """Points the brick finish of a saved model at the one picture of brickwork, instead of a copy of it in every model."""
    data = path.read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    model, rest = json.loads(data[20 : 20 + long]), data[20 + long :]
    model["images"] = [{"uri": BRICKS}]
    model["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    model["textures"] = [{"source": 0, "sampler": 0}]
    for material in model["materials"]:
        if material["name"].endswith("brick"):
            material["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}
    head = json.dumps(model, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    size = 20 + len(head) + len(rest)
    path.write_bytes(data[:8] + struct.pack("<II", size, len(head)) + data[16:20] + head + rest)


def _sky_ways(n: int = 20) -> list[tuple[float, float]]:
    """Ways off a face as light comes to it, most of them near straight on: how far each leans and which way."""
    golden = math.pi * (3 - math.sqrt(5))
    return [(math.asin(math.sqrt((i + 0.5) / n)), i * golden) for i in range(n)]


SKY_WAYS = _sky_ways()
