"""What the works and pits drawn anew after real places are made of, besides the trial's own kits, in metres: walls and roofs covered
with the pictures all buildings share, windows of cast iron, heaps, loose ground that runs out into the grass, and people at work.

A `Place` is a farm and a town house in one, so walls, slopes, doors, barrels and horses are drawn as in `farm_kit` and `town_kit`:
the front, -y, looks to the lower left of the picture and is in the sun, the right end, +x, to the lower right and in the shade.
It saves up to three meshes: `body`, what shows at every zoom and throws the shade, `fine`, small things only drawn up close, and
`ground`, what its yard is laid with.

A paint is what it is painted with, as in the other kits; `like` gives the one that looks, in the sun, as said.
"""

from __future__ import annotations

import json
import math
import random
import struct
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise
from typing import NamedTuple

import numpy as np
from build_old import COVERS, GLOW, in_glow, painted
from building_kit import Even, Hole, Slight, cuts, small
from farm_kit import Farm, _seen
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal, tessellate_polygon
from town_kit import Townhouse, segmental
from train_kit import FINISHES, OUT, Outline, Paint, Point, Tint, _linear
from train_people import LEG, Look, person

COVERS |= {
    "thatch": (4.0, 4.0, 0.80),
    "fieldstone": (4.0, 4.0, 0.73),
    "plaster": (6.0, 6.0, 0.93),
    "sandface": (8.0, 8.0, 0.82),
    "clayface": (8.0, 8.0, 0.77),
    "sand": (6.0, 6.0, 0.89),
    "turf": (6.0, 6.0, 0.56),
    "sheet": (4.0, 4.0, 0.84),
    "potatoes": (2.4, 2.4, 0.66),
}
COVERS["slates"] = (3.0, 3.0, 0.82)
"""The pictures of `build_textures.py` and `real_textures.py`: how many metres each covers and how light it is. A slate of these is 30
by 21 cm, as real ones show."""
ROOFING = {"tiles", "pantiles", "slates", "seams", "shingles", "thatch"}
SMOOTH = {
    "matte": (0.95, 0.0),
    "paint": (0.55, 0.0),
    "gloss": (0.35, 0.0),
    "metal": (0.38, 0.75),
    "iron": (0.6, 0.35),
    "glass": (0.1, 0.0),
    "water": (0.06, 0.0),
    "copper": (0.34, 0.55),
    "pane": (0.05, 0.0),
}
SEE_THROUGH = {"pane": 0.25}
for _finish in COVERS:
    FINISHES.setdefault(_finish, (0.95, 0.0))
for _finish, _how in SMOOTH.items():
    FINISHES.setdefault(_finish, _how)
FINISHES["glow"] = FINISHES["lamplit"] = (1.0, 0.0)
"""Molten metal and fire, in the colours of `build_old.HOT`, and whatever is lit by lamps where the sun does not come."""
SHINING = ("glow", "lamplit")

RIGHT = Vector((1, -1, 1)).normalized()
LEFT = Vector((-1, -1, 1)).normalized()
"""The way to the viewer from a model as it is drawn, and from one turned a quarter to stand beside track."""
SUN = Vector((-0.198, -0.679, 0.8)).normalized()
SUN_TURNED = Vector((-0.679, 0.198, 0.8)).normalized()

IRON_GREY = Paint((74, 74, 78), "iron")
SOOTY = Paint((44, 41, 40), "matte")
DARK = Paint((20, 17, 15), "matte")
TIMBER = Paint((116, 84, 56), "matte")
GREY_TIMBER = Paint((126, 112, 96), "matte")
SKIN = Paint((206, 140, 96), "matte")
BAY = Paint((132, 70, 22), "matte")
MANE = Paint((34, 25, 20), "matte")
OLD_GLASS = Paint((40, 50, 62), "glass")


def like(rgb: tuple[float, float, float], finish: str = "matte") -> Paint:
    """The paint that looks like a colour where the sun falls on it."""
    light = COVERS[finish][2] if finish in COVERS else 1.0
    return Paint(tuple(min(255.0, c / light) for c in painted(rgb)), finish)


CART = like((86, 108, 130))
WHEEL = like((150, 70, 52))


def weathered(seed: float, broad: float = 0.09, small_: float = 0.05, size: float = 2.4) -> Tint:
    """Lighter and darker patches a few metres wide with smaller ones in them, as a wall or a roof has that is no longer new."""
    move = Vector((seed * 3.7, seed * 1.9, seed * 5.3))

    def tint(p: Vector) -> float:
        return 1.0 + broad * noise.noise(p / size + move) + small_ * noise.noise(p * 1.7 + move)

    return tint


def both(*tints: Tint) -> Tint:
    """Some tints one on top of the other."""
    return lambda p: math.prod(tint(p) for tint in tints)


def off_line(u: float, v: float, line: Sequence[tuple[float, float]]) -> float:
    """How far a spot on the ground lies from a bent line."""
    spot, least = Vector((u, v)), 1e9
    for a, c in pairwise([Vector(p) for p in line]):
        t = max(0.0, min(1.0, (spot - a).dot(c - a) / max(1e-9, (c - a).length_squared)))
        least = min(least, (spot - a.lerp(c, t)).length)
    return least


def off_box(
    u: float, v: float, x: tuple[float, float], y: tuple[float, float], round_: float = 0.0
) -> float:
    """How far a spot lies outside an oblong with rounded corners, less than nothing inside it."""
    du = abs(u - sum(x) / 2) - (x[1] - x[0]) / 2 + round_
    dv = abs(v - sum(y) / 2) - (y[1] - y[0]) / 2 + round_
    return math.hypot(max(0.0, du), max(0.0, dv)) + min(0.0, max(du, dv)) - round_


class Shown(NamedTuple):
    """A face as it goes into a file: at each of its corners where it is, its colour, where that lies on its picture, which way it
    looks and, on loose ground, how much of the land under it it hides."""

    at: list[Vector]
    finish: str
    rgb: list[tuple[float, ...]]
    spots: list[tuple[float, float]]
    ways: list[Vector]
    bare: list[float] | None = None


DEEP, OVER = 0.02, 0.24
"""How little deeper than its rim a hole lies in a model for every metre it is deep, and how high over the ground its rim."""


class Place(Farm, Townhouse):
    """One place of work, gathered face by face."""

    def __init__(self, turns: bool = False) -> None:
        super().__init__()
        self.turns = turns
        """Whether the map may turn it a quarter, so that its left side has to show as well."""
        self.grounds: list[tuple[list[Vector], Paint, tuple[float, ...]]] = []
        self._dropped: set[int] = set()
        self._sunken: list[Shown] = []

    # Walls

    def wall(
        self,
        outline: Outline,
        paint: Paint,
        holes: Sequence[Hole] = (),
        seed: float = 1.0,
        step: float = 1.1,
        foot: float = 0.12,
        y: float = 0.0,
    ) -> None:
        """A wall's face, its paint a little uneven all over and darker where the rain splashes up at its foot."""
        low = min(p[1] for p in outline)
        old = weathered(seed)

        def tint(p: Vector) -> float:
            return old(p) * (1.0 - foot * max(0.0, 1.0 - (p.z - low) / 0.9))

        self.panel(outline, paint, holes, step, y, tint)

    def pier(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        proud: float = 0.12,
        seed: float = 1.0,
    ) -> None:
        """A flat pier standing a little out of a wall, under a sloping top."""
        old = weathered(seed)
        top = z[1] - proud * 1.3
        with self.tinted(old):
            for c, d in pairwise(cuts(z[0], top, 1.4)):
                self.face(
                    [(x[0], -proud, c), (x[1], -proud, c), (x[1], -proud, d), (x[0], -proud, d)],
                    paint,
                    (0, -1, 0),
                )
                for u, way in zip(x, (-1, 1), strict=True):
                    self.face(
                        [(u, -proud, c), (u, 0, c), (u, 0, d), (u, -proud, d)], paint, (way, 0, 0)
                    )
            self.face(
                [(x[0], -proud, top), (x[1], -proud, top), (x[1], 0, z[1]), (x[0], 0, z[1])],
                paint.shaded(1.1),
                (0, -1, 1),
            )
            for u, way in zip(x, (-1, 1), strict=True):
                self.face([(u, -proud, top), (u, 0, top), (u, 0, z[1])], paint, (way, 0, 0))

    def iron_window(
        self,
        x: float,
        z: tuple[float, float],
        wide: float,
        rise: float,
        wall: Paint,
        frame: Paint,
        seed: int,
        panes: tuple[int, int] = (5, 7),
        deep: float = 0.2,
        glass: Paint = OLD_GLASS,
        warm: float = 0.0,
        sill: Paint | None = None,
        head: Paint | None = None,
        bar: float = 0.04,
        tint: Tint | None = None,
    ) -> Hole:
        """A works' window: a cast frame of small panes under a low arch, set deep into the wall, every pane of another shade as
        old glass is, a few dark and a few white with the sky. `warm` panes to one glow with the fire inside. Gives back the hole
        `wall` is to leave."""
        rng = random.Random(seed)
        opening = segmental(x, z, wide, rise, n=6)
        half, spring = wide / 2, z[1] - rise
        hole = (x - half, x + half, *z)
        self.filled(opening, hole, spring, wall, tint)
        middle = Vector((x, sum(z) / 2))
        for p, q in zip(opening, [*opening[1:], opening[0]], strict=True):
            way = middle - (Vector(p) + Vector(q)) / 2
            ring = [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], deep, q[1]), (p[0], deep, p[1])]
            self.face(ring, wall.shaded(0.84), (way.x, 0, way.y))
        across, up = panes
        w, h = wide / across, (z[1] - z[0]) / up
        inside = [(min(max(u, x - half), x + half), v) for u, v in opening]
        for i in range(across):
            for k in range(up):
                box = [
                    (x - half + i * w, z[0] + k * h), (x - half + (i + 1) * w, z[0] + k * h),
                    (x - half + (i + 1) * w, z[0] + (k + 1) * h), (x - half + i * w, z[0] + (k + 1) * h),
                ]  # fmt: skip
                piece = clipped(box, inside)
                if len(piece) < 3:
                    continue
                tone = rng.choice((0.7, 0.85, 1.0, 1.0, 1.15, 1.4, 1.9)) * (0.8 + 0.55 * k / up)
                paint = glass.shaded(tone)
                if rng.random() < warm:
                    paint = paint.towards(Paint((255, 138, 46), "glass"), rng.uniform(0.25, 0.6))
                lean = [rng.uniform(-0.007, 0.007) for _ in range(3)]
                self.face(
                    [
                        (u, deep + 0.02 + lean[0] + lean[1] * (u - x) + lean[2] * (v - z[0]), v)
                        for u, v in piece
                    ],
                    paint,
                    (0, -1, 0),
                )
        y = deep - 0.012
        with self.even(), self.slight():
            for i in range(across + 1):
                u = x - half + i * w
                thick = bar * (1.5 if i in (0, across) else 1.0)
                top = top_at(inside, min(max(u, x - half + 0.01), x + half - 0.01))
                a, b = max(x - half, u - thick / 2), min(x + half, u + thick / 2)
                self.face([(a, y, z[0]), (b, y, z[0]), (b, y, top), (a, y, top)], frame, (0, -1, 0))
            for k in range(up + 1):
                v = z[0] + k * h
                run = clipped([(x - half, v - bar / 2), (x + half, v - bar / 2), (x + half, v + bar / 2), (x - half, v + bar / 2)], inside)  # fmt: skip
                if len(run) > 2:
                    self.face([(u, y - 0.004, w_) for u, w_ in run], frame, (0, -1, 0))
            arch = inside[1:]
            for p, q in pairwise(arch):
                a, b = Vector(p), Vector(q)
                if abs(a.x - b.x) < 1e-6:
                    continue
                down = Vector((0, -bar * 1.3))
                self.face(
                    [(u.x, y - 0.006, u.y) for u in (a + down, b + down, b, a)], frame, (0, -1, 0)
                )
        if sill:
            self.sill((x - half - 0.1, x + half + 0.1), z[0] + 0.01, 0.1, sill, deep, 0.13)
        if head:
            self.gauged(x, z[1], wide, rise, head, 0.32, out=0.02, n=13)
        return hole

    # Roofs

    def slope(
        self,
        eave: tuple[Point, Point],
        ridge: tuple[Point, Point],
        paint: Paint,
        seed: float,
        thick: float = 0.12,
        step: float = 1.1,
        old: Tint | None = None,
        edge: Paint | None = None,
        sag: float = 0.05,
        ends: tuple[bool, bool] = (True, True),
    ) -> None:
        """One slope of a roof from its eave to its ridge, each by its two ends, left to right as seen from outside: covered with
        a picture, uneven in shade, sagging a little between its ends, and as thick as its battens at its edges."""
        a, b = (Vector(p) for p in eave)
        d, c = (Vector(p) for p in ridge)
        long, high = (b - a).length, (d - a).length
        out = normal([a, b, c, d])
        tint = old or weathered(seed, 0.13, 0.07, 2.0)
        nx, ny = max(1, round(long / step)), max(1, round(high / step))

        def at(s: float, t: float) -> Vector:
            p = a.lerp(b, s).lerp(d.lerp(c, s), t)
            waver = 0.022 * noise.noise(Vector((p.x * 0.6, p.y * 0.6, seed)))
            return p - Vector((0, 0, (sag - waver) * 4 * s * (1 - s) * (0.35 + 0.65 * t)))

        with self.tinted(tint):
            for i in range(nx):
                for k in range(ny):
                    ring = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
                    self.face([at(u / nx, v / ny) for u, v in ring], paint, out)
        rim = edge or paint.as_("matte").shaded(0.62)
        down = -out * thick
        with self.even():
            for i in range(nx):
                p, q = at(i / nx, 0), at((i + 1) / nx, 0)
                self.face([p, q, q + down, p + down], rim, (a - d) + Vector((0, 0, -0.01)))
            for s, shown, way in ((0.0, ends[0], a - b), (1.0, ends[1], b - a)):
                if shown:
                    for k in range(ny):
                        p, q = at(s, k / ny), at(s, (k + 1) / ny)
                        self.face([p, q, q + down, p + down], rim, way)

    def ridging(self, a: Point, b: Point, paint: Paint, seed: int, r: float = 0.14) -> None:
        """Ridge tiles from a to b, in runs of a few from afar."""
        start, end = Vector(a), Vector(b)
        rng = random.Random(seed)
        n = max(1, round((end - start).length / 0.9))
        for k in range(n):
            p, q = start.lerp(end, k / n), start.lerp(end, (k + 1) / n)
            sag = 0.05 * 4 * ((k + 0.5) / n) * (1 - (k + 0.5) / n)
            drop = Vector((0, 0, -sag))
            self.turned(
                p + drop, q + drop, [(0.0, r), ((q - p).length, 1.05 * r)], paint.varied(rng, 0.12), 6,
                caps=True, start=-100, sweep=200,
            )  # fmt: skip

    # Loose things

    def facing(
        self,
        ring: Sequence[Vector],
        paint: Paint,
        way: Point,
        spots: Sequence[tuple[float, float]] = (),
        tints: Sequence[float] = (),
    ) -> None:
        """A face turned to look some way, and with it what is said of each of its corners: where that lies on its picture, so that
        one face goes over into the next, and how light it is."""
        corners, bare = list(ring), paint.bare
        if normal(corners).dot(Vector(way)) < 0:
            corners, spots, tints, bare = corners[::-1], spots[::-1], tints[::-1], bare[::-1]
        self.face(corners, paint._replace(spots=tuple(spots), tints=tuple(tints), bare=bare))

    def heap(
        self,
        at: Point,
        reach: tuple[float, float],
        high: float,
        paint: Paint,
        seed: int,
        turn: float = 0.0,
        rings: int = 6,
        sides: int = 22,
        rough: float = 0.12,
        flat: float = 0.12,
        cut: Callable[[float, float], float] | None = None,
    ) -> None:
        """Something loose tipped in a heap: it lies as steep as it will, runs out at its foot and has slipped here and there.
        `cut` may hold it back at a spot, such as by the boards of a bay: the most it may be high there."""
        foot = Vector(at)
        move = Vector((seed * 2.3, seed * 0.7, seed * 1.1))

        def spot(ring: int, k: int) -> Vector:
            share = ring / rings
            t = math.tau * k / sides + math.radians(turn)
            way = Vector((math.cos(t), math.sin(t), 0))
            ragged = (
                1.0 + 0.16 * noise.noise(way * 1.4 + move) + 0.08 * noise.noise(way * 3.7 + move)
            )
            r = share * ragged
            u, v = way.x * r * reach[0], way.y * r * reach[1]
            up = high * max(0.0, 1.0 - max(0.0, share - flat) / (1.0 - flat)) ** (
                1.0 if share < 0.8 else 1.35
            )
            up += (
                rough
                * high
                * noise.noise(Vector((u, v, 0)) * (2.6 / max(0.6, high)) + move)
                * math.sin(math.pi * min(1.0, share + 0.12))
            )
            up = max(0.0, up)
            if cut:
                up = min(up, cut(u, v))
            return foot + Vector((u, v, up))

        with self.soft():
            for ring in range(rings):
                for k in range(sides):
                    j = (k + 1) % sides
                    if ring == 0:
                        self.face([spot(0, 0), spot(1, k), spot(1, j)], paint, (0, 0, 1))
                    else:
                        corners = [
                            spot(ring, k),
                            spot(ring + 1, k),
                            spot(ring + 1, j),
                            spot(ring, j),
                        ]
                        self.face(corners, paint, (0, 0, 1))

    @small
    def clods(
        self,
        spots: Iterable[Point],
        size: tuple[float, float],
        paint: Paint,
        rng: random.Random,
        spread: float = 0.18,
        fine: bool = False,
    ) -> None:
        """Lumps lying about: stones, coke, clay, potatoes, each a rough block of its own shade."""
        for p in spots:
            r = rng.uniform(*size)
            self._clod(Vector(p), r, paint.varied(rng, spread), rng, fine)

    def _clod(self, at: Vector, r: float, paint: Paint, rng: random.Random, fine: bool) -> None:
        turn = rng.uniform(0, math.tau)
        n = 5
        low = [at + Vector((math.cos(turn + math.tau * k / n) * r * rng.uniform(0.75, 1.15), math.sin(turn + math.tau * k / n) * r * rng.uniform(0.75, 1.15), -0.25 * r)) for k in range(n)]  # fmt: skip
        top = [
            at.lerp(p, 0.55) + Vector((0, 0, r * rng.uniform(0.55, 0.85) + 0.14 * r)) for p in low
        ]
        faces = [[low[k], low[(k + 1) % n], top[(k + 1) % n], top[k]] for k in range(n)]
        before, self._fine = self._fine, self._fine or fine
        for k, ring in enumerate(faces):
            out = (ring[0] + ring[1]) / 2 - at
            self.face(ring, paint.shaded(0.92 + 0.08 * (k % 2)), (out.x, out.y, 0.3))
        self.face(top, paint.shaded(1.08), (0, 0, 1))
        self._fine = before

    def boards_box(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        rng: random.Random,
        wide: float = 0.24,
        chamfer: float = 0.0,
    ) -> None:
        """A partition of planks one on the other, each a shade of its own."""
        n = max(1, round((z[1] - z[0]) / wide))
        for k in range(n):
            c, d = z[0] + (z[1] - z[0]) * k / n, z[0] + (z[1] - z[0]) * (k + 1) / n
            self.box(x, y, (c, d - 0.012), paint.varied(rng, 0.14), chamfer)

    def wagon(self, load: Paint, lumps: Paint | None, seed: int, body: Paint = CART) -> None:
        """A farm wagon, heaped, behind a bay horse; its middle at the origin, going along x. `lumps` lie loose on its load up close."""
        rng = random.Random(seed)
        long, half, bed, high = 1.75, 0.72, 0.92, 0.55
        self.box((-long, long), (-half, half), (bed - 0.1, bed), GREY_TIMBER)
        for side in (-1, 1):
            lean = 0.16
            for k in range(3):
                c, d = high * k / 3, high * (k + 1) / 3 - 0.012
                y0, y1 = side * (half + lean * c / high), side * (half + lean * d / high)
                board = body.varied(rng, 0.09)
                self.face(
                    [
                        (-long, y0, bed + c),
                        (long, y0, bed + c),
                        (long, y1, bed + d),
                        (-long, y1, bed + d),
                    ],
                    board,
                    (0, side, 0),
                )
                self.face(
                    [
                        (-long, y0 - side * 0.03, bed + c),
                        (long, y0 - side * 0.03, bed + c),
                        (long, y1 - side * 0.03, bed + d),
                        (-long, y1 - side * 0.03, bed + d),
                    ],
                    board.shaded(0.7),
                    (0, -side, 0),
                )
            self.box(
                (-long, long),
                (side * (half + lean) - 0.035, side * (half + lean) + 0.035),
                (bed + high - 0.02, bed + high + 0.03),
                body.shaded(0.8),
            )
            for u in (-1.5, -0.5, 0.5, 1.5):
                self.bar(
                    [
                        (u, side * (half + 0.03), bed - 0.12),
                        (u, side * (half + lean + 0.03), bed + high),
                    ],
                    0.06,
                    0.05,
                    body.shaded(0.72),
                    (0, side, 0),
                )
        for u in (-long, long):
            self.box(
                (u - 0.02, u + 0.02),
                (-half - 0.02, half + 0.02),
                (bed, bed + high),
                body.varied(rng, 0.1),
            )
        with self.soft():
            n, m = 10, 5

            def top(i: int, k: int) -> Vector:
                u, v = (
                    -long + 0.04 + (2 * long - 0.08) * i / n,
                    -half - 0.1 + (2 * half + 0.2) * k / m,
                )
                up = 0.46 * math.cos(1.45 * v / (half + 0.1)) * (
                    1 - 0.45 * (abs(u) / long) ** 3
                ) + 0.05 * math.sin(3.1 * u + 2 * v)
                return Vector((u, v, bed + high - 0.12 + up))

            for i in range(n):
                for k in range(m):
                    self.face(
                        [top(i, k), top(i + 1, k), top(i + 1, k + 1), top(i, k + 1)],
                        load,
                        (0, 0, 1),
                    )
        if lumps:
            self.clods(
                [
                    (
                        rng.uniform(-1.5, 1.5),
                        v := rng.uniform(-0.55, 0.55),
                        bed + high + 0.32 * math.cos(1.45 * v / 0.82),
                    )
                    for _ in range(60)
                ],
                (0.045, 0.07),
                lumps,
                rng,
                fine=True,
            )
        for x, r in ((-1.15, 0.5), (1.2, 0.42)):
            self.tube((x, -0.92, r), (x, 0.92, r), 0.04, IRON_GREY, 6)
            self.box((x - 0.09, x + 0.09), (-0.62, 0.62), (r, bed - 0.08), GREY_TIMBER.shaded(0.7))
            for side in (-1, 1):
                with self.moved(x, side * 0.9, 0, 180 if side > 0 else 0):
                    self.spoked_wheel(r, 10, WHEEL, 0.07, 0.09, turn=rng.uniform(0, 30), sides=14)
        for side in (-1, 1):
            self.pipe(
                [(1.5, side * 0.42, 0.7), (2.4, side * 0.44, 0.86), (4.3, side * 0.4, 1.14)],
                0.035,
                GREY_TIMBER,
                6,
                0,
            )
        with self.moved(3.55, 0, 0):
            self.horse(BAY, MANE, Paint((210, 200, 180), "matte"), 4)

    def studs(
        self,
        spots: Iterable[Vector],
        way: Callable[[Vector], Point],
        paint: Paint,
        r: float,
        sides: int = 5,
    ) -> None:
        """Heads of rivets, each only a low peak, up close only."""
        with self.fine(), self.slight(), self.even():
            for p in spots:
                out = Vector(way(p)).normalized()
                first = out.cross(Vector((0, 0, 1))).normalized() * r
                second = out.cross(first)
                rim = [
                    p + first * math.cos(t) + second * math.sin(t)
                    for t in (math.tau * k / sides for k in range(sides))
                ]
                for a, c in zip(rim, [*rim[1:], rim[0]], strict=True):
                    self.face([a, c, p + out * 0.6 * r], paint, out)

    # People

    @contextmanager
    def somebody(self, x: float, y: float, turn: float, z: float = 0.0) -> Iterator[None]:
        """Somebody drawn in here, about the origin and looking along x, stands at a spot looking `turn` degrees round from
        there. They show from afar too, but for the smallest things about them."""
        start = len(self.faces)
        with self.moved(x, y, z, turn), self.slight():
            yield
        for i, (ring, paint, _) in enumerate(self.faces[start:], start):
            wide = sum((q - ring[0]).cross(r - ring[0]).length / 2 for q, r in pairwise(ring[1:]))
            self.faces[i] = (ring, paint._replace(finish="matte"), wide < 0.006)

    def worker(
        self,
        look: Look,
        hands: tuple[Point, Point],
        stoop: float = 0.0,
        stride: float = 0.0,
        gaze: float = 0.0,
        nod: float = 0.0,
    ) -> None:
        """Somebody at work on their feet: where their hands are over the ground, how far they bend and how wide they step."""

        def bend(p: Vector) -> Vector:
            high = p.z - LEG
            if high <= 0:
                return p + Vector((math.copysign(stride, p.y) * high / LEG, 0, 0))
            t = math.radians(stoop) * min(1.0, high / 0.15)
            c, s = math.cos(t), math.sin(t)
            return Vector((p.x * c + high * s, p.y, LEG + high * c - p.x * s))

        def unbent(p: Point) -> tuple[float, float, float]:
            t, high = math.radians(stoop), p[2] - LEG
            c, s = math.cos(t), math.sin(t)
            return p[0] * c - high * s, p[1], p[0] * s + high * c

        with self.bent(bend):
            person(self, look, True, (unbent(hands[0]), unbent(hands[1])), gaze, nod)

    # Ground

    def lay(
        self,
        bare: Callable[[float, float], float],
        x: tuple[float, float],
        y: tuple[float, float],
        paint: Paint,
        seed: int,
        step: float = 0.7,
        z: float = 0.042,
        tint: Tint | None = None,
        wander: float = 0.8,
        most: float = 1.0,
    ) -> None:
        """Loose ground over the land round it: how much of that it hides at a spot, from nothing to one, by `bare`, whose edge
        it lets wander. It lies in a mesh of its own that lets the grass show through."""
        rng = random.Random(seed)
        move = Vector((seed * 1.7, seed * 3.1, 0.0))
        tone = tint or weathered(seed, 0.12, 0.08, 1.7)

        def cover(u: float, v: float) -> float:
            p = Vector((u, v, 0.0)) + move
            aside = wander * (0.75 * noise.noise(p * 0.45) + 0.45 * noise.noise(p * 1.3))
            return most * max(0.0, min(1.0, bare(u, v) + aside * 0.45))

        nx, ny = math.ceil((x[1] - x[0]) / step), math.ceil((y[1] - y[0]) / step)
        spots = {}
        for i in range(nx + 1):
            for k in range(ny + 1):
                u = x[0] + step * (i + rng.uniform(-0.28, 0.28))
                v = y[0] + step * (k + rng.uniform(-0.28, 0.28))
                rim = i in (0, nx) or k in (0, ny)
                spots[i, k] = Vector((u, v, z)), 0.0 if rim else cover(u, v)
        for i in range(nx):
            for k in range(ny):
                ring = [spots[i, k], spots[i + 1, k], spots[i + 1, k + 1], spots[i, k + 1]]
                if max(a for _, a in ring) > 0.02:
                    points = [p for p, _ in ring]
                    shade = paint._replace(tints=tuple(tone(p) for p in points))
                    self.grounds.append((points, shade, tuple(a for _, a in ring)))

    # Into a file

    def drop_far_sides(self) -> None:
        """Leaves out what neither the viewer nor the sun can see, however the map turns it. The light in its corners still knows
        of it. Call it last before `save`."""
        trees = {}
        for fine in (False, True):
            points, polys = [], []
            for corners, paint, is_fine in self.faces:
                if (fine or not is_fine) and paint.finish != "pane":
                    polys.append(range(len(points), len(points) + len(corners)))
                    points += corners
            trees[fine] = BVHTree.FromPolygons(points, polys)
        eyes = (RIGHT, LEFT) if self.turns else (RIGHT,)
        suns = (SUN, SUN_TURNED) if self.turns else (SUN,)
        for corners, paint, fine in self.faces:
            ways = eyes if fine or paint.finish in (*SHINING, "pane") else (*eyes, *suns)
            if paint.soft:
                # bent across its corners it may show where its middle is hidden, but never from behind
                if not all(_from_behind(corners, way) for way in ways):
                    continue
            elif any(_seen(corners, trees[fine], way) for way in ways):
                continue
            self._dropped.add(id(corners))

    def save(self, name: str) -> None:
        """Writes the model as `NAME.glb` and says how big it came out."""
        solid = [
            (corners, paint)
            for corners, paint, _ in self.faces
            if not isinstance(paint, Slight) and paint.finish not in ("pane", "glow", "lamplit")
        ]
        points, polys = [], []
        for corners, _ in solid:
            polys.append(range(len(points), len(points) + len(corners)))
            points += corners
        self._tree = BVHTree.FromPolygons(points, polys)
        self._seen.clear()
        parts = {
            "body": [(c, p, None) for c, p, fine in self.faces if not fine],
            "fine": [(c, p, None) for c, p, fine in self.faces if fine],
            "ground": self.grounds,
        }
        file = File()
        counts = []
        for part, faces in parts.items():
            kept = [face for face in faces if id(face[0]) not in self._dropped]
            if kept:
                counts.append(f"{part} {sum(len(c) - 2 for c, *_ in kept):,}")
                self._write(file, part, kept)
        size = file.write(OUT / f"{name}.glb")
        spots = [p for corners, *_ in self.faces for p in corners]
        spots += [p for corners, *_ in self.grounds for p in corners]
        reach = "  ".join(
            f"{axis} {min(p[i] for p in spots):.1f} to {max(p[i] for p in spots):.1f}"
            for i, axis in enumerate("xyz")
        )
        print(f"REAL {name}: {reach}, triangles {', '.join(counts)}, {size / 1000:.0f} kB")

    def _faces(self, faces: list) -> list[Shown]:
        """Some faces as they go into a file, darker where little of the sky gets in and round where they bend."""
        found = []
        for (corners, paint, bare), ways in zip(faces, _bending(faces), strict=True):
            if ways is None:
                continue
            out = normal(corners)
            colours = self.shown(corners, paint)
            if bare is None and not isinstance(paint, Even) and paint.finish not in SHINING:
                lit = [self._open(p, out) for p in corners]
                colours = [tuple(c * by for c in rgb) for rgb, by in zip(colours, lit, strict=True)]
            found.append(
                Shown(
                    corners, paint.finish, colours, _spots(corners, out, paint, colours), ways, bare
                )
            )
        return found

    @contextmanager
    def sunk(self, rim: Outline, sun: Vector = SUN) -> Iterator[None]:
        """What is drawn in here lies in a hole in the ground, below nothing, inside a `rim` that bends in nowhere and runs
        anticlockwise. The map's ground has no holes, but it is only ever seen from one way: so all that shows of the hole
        is brought up along that way to just over the ground, where nobody can tell, and the light that falls into it is
        painted on. It must hold its own walls all round, and what sticks out over the ground has to be drawn elsewhere."""
        start = len(self.faces)
        yield
        drawn = [(corners, paint, None) for corners, paint, _ in self.faces[start:]]
        del self.faces[start:]
        points, polys = [], []
        for corners, paint, _ in drawn:
            if not isinstance(paint, Slight):
                polys.append(range(len(points), len(points) + len(corners)))
                points += corners
        tree = BVHTree.FromPolygons(points, polys)
        lit: dict[tuple, tuple[float, float]] = {}
        first = sun.cross(Vector((0, 0, 1))).normalized() * 0.05
        second = sun.cross(first)
        aims = [
            (sun + first * a + second * c).normalized()
            for a, c in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
        ]

        def light(p: Vector, way: Vector) -> tuple[float, float]:
            """How much of the sky and of the sun a spot sees."""
            key = (*(round(c, 2) for c in p), *(round(c, 1) for c in way))
            if key not in lit:
                start = p + way * 0.04
                side = way.cross(
                    Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))
                ).normalized()
                up = side.cross(way)
                shut = 0.0
                for lean, turn in WIDE_WAYS:
                    ray = way * math.cos(lean) + (
                        side * math.cos(turn) + up * math.sin(turn)
                    ) * math.sin(lean)
                    hit = tree.ray_cast(start, ray, 14.0)
                    if hit[0] is not None:
                        shut += 1.0 - 0.35 * hit[3] / 14.0
                    elif ray.z < 0:
                        shut += 0.8
                sunny = sum(tree.ray_cast(start, aim)[0] is None for aim in aims) / len(aims)
                lit[key] = 1.0 - shut / len(WIDE_WAYS), sunny
            return lit[key]

        for (corners, paint, _), ways in zip(drawn, _bending(drawn), strict=True):
            if ways is None:
                continue
            out = normal(corners)
            if out.dot(RIGHT) < 0.005:
                continue
            seen = [light(p, out) for p in corners]
            colours = [
                tuple(c * (0.42 + 0.62 * sky) for c in rgb)
                for rgb, (sky, _) in zip(self.shown(corners, paint), seen, strict=True)
            ]
            turned = []
            for way, (_, sunny) in zip(ways, seen, strict=True):
                # what lies in the shade is turned just away from the sun
                into = max(0.0, way.dot(sun))
                turned.append((way - sun * into * (1.0 - sunny)).normalized())
            face = Shown(
                corners, paint.finish, colours, _spots(corners, out, paint, colours), turned
            )
            for piece in _over_rim(face, rim):
                self._sunken.append(piece)

    def _write(self, file: File, part: str, faces: list) -> None:
        by_finish: dict[str, list] = {}
        shown = self._faces(faces) + (self._sunken if part == "ground" else [])
        for face in shown:
            rows = []
            for i, p in enumerate(face.at):
                rgb = [_linear(min(255.0, max(0.0, c))) for c in face.rgb[i]]
                way = face.ways[i]
                cover = face.bare[i] if face.bare is not None else 1.0
                rows.append((p.x, p.z, -p.y, way.x, way.z, -way.y, *face.spots[i], *rgb, cover))
            finish = face.finish + ("_fading" if face.bare is not None else "")
            by_finish.setdefault(finish, []).append((rows, _cut(face.at, normal(face.at))))
        file.part(part, by_finish)


def _wide_ways(n: int = 28) -> list[tuple[float, float]]:
    golden = math.pi * (3 - math.sqrt(5))
    return [(math.asin(math.sqrt((i + 0.5) / n)), i * golden) for i in range(n)]


WIDE_WAYS = _wide_ways()


def _bending(faces: list) -> list[list[Vector] | None]:
    """Which way each corner of some faces looks: what is round shows no sides from a dozen of them up, and what is soft none at
    all. Nothing for a face that is no face."""
    normals = [normal(corners) for corners, *_ in faces]
    shared: dict[tuple, list[tuple[Vector, float]]] = {}
    for (corners, *_), out in zip(faces, normals, strict=True):
        for p in corners:
            shared.setdefault(_key(p), []).append((out, _area(corners)))
    found = []
    for (corners, paint, _), out in zip(faces, normals, strict=True):
        if out.length < 0.5:
            found.append(None)
            continue
        bend = 0.17 if paint.soft else 0.82
        ways = []
        for p in corners:
            way = Vector()
            for other, wide in shared[_key(p)]:
                if other.dot(out) > bend:
                    way += other * wide
            ways.append(way.normalized() if way.length > 1e-9 else out)
        found.append(ways)
    return found


def _from_behind(corners: list[Vector], way: Vector) -> bool:
    """Whether all of a face, bent or not, turns its back to somebody looking against `way`."""
    return all(
        (corners[j] - corners[i]).cross(corners[k] - corners[i]).dot(way) < 0
        for i, j, k in _cut(corners, normal(corners))
    )


def _spots(
    corners: list[Vector], out: Vector, paint: Paint, colours: list
) -> list[tuple[float, float]]:
    if paint.finish == "glow":
        return [(u, 1.0 - v) for u, v in map(in_glow, colours)]
    if paint.finish == "lamplit":
        return [_in_cube(colours)] * len(corners)
    return list(paint.spots) or _lie(corners, out, paint.finish)


def _over_rim(face: Shown, rim: Outline) -> Iterator[Shown]:
    """What shows of a face in a hole through its rim, brought up along the way it is seen."""
    corners = []
    for p, rgb, spot, way in zip(face.at, face.rgb, face.spots, face.ways, strict=True):
        corners.append((p.x - p.z, p.y + p.z, p.z, *rgb, *spot, *way))
    for (ax, ay), (bx, by) in zip(rim, [*rim[1:], rim[0]], strict=True):
        kept = []
        for one, two in zip(corners, [*corners[1:], *corners[:1]], strict=True):
            here = (bx - ax) * (one[1] - ay) - (by - ay) * (one[0] - ax)
            there = (bx - ax) * (two[1] - ay) - (by - ay) * (two[0] - ax)
            if here >= -1e-9:
                kept.append(one)
            if (here > 1e-9 and there < -1e-9) or (here < -1e-9 and there > 1e-9):
                t = here / (here - there)
                kept.append(tuple(u + (v - u) * t for u, v in zip(one, two, strict=True)))
        corners = kept
        if len(corners) < 3:
            return
    at = []
    for x, y, z, *_ in corners:
        high = OVER + DEEP * z
        at.append(Vector((x + high, y - high, high)))
    if _area(at) < 1e-5:
        return
    yield Shown(
        at,
        face.finish,
        [c[3:6] for c in corners],
        [c[6:8] for c in corners],
        [Vector(c[8:11]).normalized() for c in corners],
    )


def _in_cube(colours: list[tuple[float, ...]]) -> tuple[float, float]:
    """Where in `lamplit.png` the mean of some colours lies."""
    r, g, b = (
        round(min(255.0, max(0.0, sum(c[i] for c in colours) / len(colours))) / 17)
        for i in range(3)
    )
    return (r + 16 * (b % 4) + 0.5) / 64, (g + 16 * (b // 4) + 0.5) / 64


def _key(p: Vector) -> tuple[int, int, int]:
    return round(p.x * 500), round(p.y * 500), round(p.z * 500)


def _area(ring: Sequence[Vector]) -> float:
    return sum((q - ring[0]).cross(r - ring[0]).length / 2 for q, r in pairwise(ring[1:])) + 1e-9


def _cut(corners: list[Vector], out: Vector) -> list[tuple[int, int, int]]:
    """A face in triangles."""
    if len(corners) == 3:
        return [(0, 1, 2)]
    if len(corners) == 4:
        a, b, c, d = corners
        one = (b - a).cross(c - a).dot(out), (c - a).cross(d - a).dot(out)
        other = (b - a).cross(d - a).dot(out), (c - b).cross(d - b).dot(out)
        if min(one) >= 0 and ((a - c).length <= (b - d).length or min(other) < 0):
            return [(0, 1, 2), (0, 2, 3)]
        if min(other) >= 0:
            return [(0, 1, 3), (1, 2, 3)]
    found = []
    for i, j, k in tessellate_polygon([corners]):
        way = (corners[j] - corners[i]).cross(corners[k] - corners[i]).dot(out)
        found.append((i, j, k) if way > 0 else (i, k, j))
    return found


def _lie(corners: list[Vector], out: Vector, finish: str) -> list[tuple[float, float]]:
    """How a picture lies over a face: level from the ground up on a wall, along whichever way that runs, up the slope on a roof
    and flat on the ground."""
    if finish not in COVERS:
        return [(0.0, 0.0)] * len(corners)
    wide, high, _ = COVERS[finish]
    if finish in ROOFING or 0.2 < abs(out.z) <= 0.8:
        along = Vector((0, 0, 1)).cross(out)
        along = along.normalized() if along.length > 1e-4 else Vector((1, 0, 0))
        up = out.cross(along)
    elif abs(out.z) > 0.8:
        along, up = Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        along, up = Vector((-out.y, out.x, 0.0)).normalized(), Vector((0, 0, 1))
    # a picture's own top is where its v is nothing
    return [(p.dot(along) / wide, -p.dot(up) / high) for p in corners]


def clipped(shape: Outline, outline: Outline) -> Outline:
    """What of a convex shape lies inside a convex outline that runs anticlockwise."""
    for (ax, ay), (bx, by) in zip(outline, [*outline[1:], outline[0]], strict=True):
        if abs(ax - bx) + abs(ay - by) < 1e-9:
            continue
        kept: Outline = []
        for (px, py), (qx, qy) in zip(shape, [*shape[1:], *shape[:1]], strict=True):
            here = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
            there = (bx - ax) * (qy - ay) - (by - ay) * (qx - ax)
            if here >= -1e-9:
                kept.append((px, py))
            if (here > 1e-9 and there < -1e-9) or (here < -1e-9 and there > 1e-9):
                t = here / (here - there)
                kept.append((px + (qx - px) * t, py + (qy - py) * t))
        shape = kept
        if len(shape) < 3:
            return []
    return shape


def top_at(outline: Outline, x: float) -> float:
    """How high an outline reaches over a place along its foot."""
    found = -1e9
    for (ax, ay), (bx, by) in zip(outline, [*outline[1:], outline[0]], strict=True):
        if min(ax, bx) - 1e-9 <= x <= max(ax, bx) + 1e-9 and abs(ax - bx) > 1e-9:
            found = max(found, ay + (by - ay) * (x - ax) / (bx - ax))
    return found


class File:
    """A model written straight into a binary glTF file, every picture it is covered with only pointed at."""

    def __init__(self) -> None:
        self.model: dict = {
            "asset": {"version": "2.0", "generator": "RailHub real_kit"},
            "scene": 0,
            "scenes": [{"nodes": []}],
            "nodes": [],
            "meshes": [],
            "materials": [],
            "accessors": [],
            "bufferViews": [],
        }
        self.packed = b""
        self.known: dict[str, int] = {}

    def _material(self, finish: str) -> int:
        if finish in self.known:
            return self.known[finish]
        plain = finish.removesuffix("_fading")
        rough, metal = SMOOTH.get(plain, (0.95, 0.0))
        surface = {"roughnessFactor": rough, "metallicFactor": metal}
        made: dict = {"name": f"real_{finish}", "pbrMetallicRoughness": surface}
        if plain in COVERS:
            surface["baseColorTexture"] = {"index": self._picture(plain)}
        if finish != plain:
            made["alphaMode"] = "BLEND"
        if plain in SEE_THROUGH:
            made["alphaMode"] = "BLEND"
            surface["baseColorFactor"] = [1.0, 1.0, 1.0, SEE_THROUGH[plain]]
        if plain in SHINING:
            made["emissiveTexture"] = {"index": self._picture(plain)}
            made["emissiveFactor"] = [1.0, 1.0, 1.0]
            surface["baseColorFactor"] = [0.0, 0.0, 0.0, 1.0]
            strong = GLOW if plain == "glow" else 0.9
            made["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": strong}}
            self.model["extensionsUsed"] = ["KHR_materials_emissive_strength"]
        self.model["materials"].append(made)
        self.known[finish] = len(self.model["materials"]) - 1
        return self.known[finish]

    def _picture(self, name: str) -> int:
        images = self.model.setdefault("images", [])
        uri = f"../textures/{name}.png"
        for k, image in enumerate(images):
            if image["uri"] == uri:
                return k
        images.append({"uri": uri})
        self.model["samplers"] = [
            {"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}
        ]
        self.model.setdefault("textures", []).append({"source": len(images) - 1, "sampler": 0})
        return len(images) - 1

    def _numbers(self, got: np.ndarray, kind: str, target: int, of: int, ends: bool = False) -> int:
        self.packed += b"\0" * (-len(self.packed) % 4)
        raw = got.tobytes()
        self.model["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(self.packed), "byteLength": len(raw), "target": target}
        )
        one = {
            "bufferView": len(self.model["bufferViews"]) - 1,
            "componentType": of,
            "count": len(got),
            "type": kind,
        }
        if of == 5121:
            one["normalized"] = True
        if ends:
            one |= {"min": got.min(axis=0).tolist(), "max": got.max(axis=0).tolist()}
        self.model["accessors"].append(one)
        self.packed += raw
        return len(self.model["accessors"]) - 1

    def part(self, name: str, by_finish: dict[str, list]) -> None:
        pieces = []
        for finish, faces in sorted(by_finish.items()):
            rows = np.array([row for ring, _ in faces for row in ring], np.float64)
            index, first = [], 0
            for ring, cut in faces:
                index += [first + i for three in cut for i in three]
                first += len(ring)
            rows[:, :3] = np.round(rows[:, :3] * 1024) / 1024
            rows[:, 3:6] = np.round(rows[:, 3:6] * 127) / 127
            rows[:, 6:8] = np.round(rows[:, 6:8] * 4096) / 4096
            rows[:, 8:] = np.clip(np.round(rows[:, 8:] * 255), 0, 255)
            kept, where = np.unique(rows, axis=0, return_inverse=True)
            index = where.reshape(-1)[np.array(index)]
            small_ = len(kept) < 65536
            ways = kept[:, 3:6]
            ways = ways / np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)
            attributes = {
                "POSITION": self._numbers(kept[:, :3].astype("<f4"), "VEC3", 34962, 5126, True),
                "NORMAL": self._numbers(ways.astype("<f4"), "VEC3", 34962, 5126),
                "COLOR_0": self._numbers(kept[:, 8:].astype("u1"), "VEC4", 34962, 5121),
            }
            if finish.removesuffix("_fading") in (*COVERS, *SHINING):
                attributes["TEXCOORD_0"] = self._numbers(
                    kept[:, 6:8].astype("<f4"), "VEC2", 34962, 5126
                )
            count = self._numbers(
                index.astype("<u2" if small_ else "<u4"), "SCALAR", 34963, 5123 if small_ else 5125
            )
            pieces.append(
                {"attributes": attributes, "indices": count, "material": self._material(finish)}
            )
        self.model["meshes"].append({"name": name, "primitives": pieces})
        self.model["nodes"].append({"name": name, "mesh": len(self.model["meshes"]) - 1})
        self.model["scenes"][0]["nodes"].append(len(self.model["nodes"]) - 1)

    def write(self, path) -> int:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.packed += b"\0" * (-len(self.packed) % 4)
        self.model["buffers"] = [{"byteLength": len(self.packed)}]
        head = json.dumps(self.model, separators=(",", ":")).encode()
        head += b" " * (-len(head) % 4)
        size = 28 + len(head) + len(self.packed)
        path.write_bytes(
            struct.pack("<4sII", b"glTF", 2, size)
            + struct.pack("<I4s", len(head), b"JSON")
            + head
            + struct.pack("<I4s", len(self.packed), b"BIN\0")
            + self.packed
        )
        return size
