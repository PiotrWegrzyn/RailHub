"""What the trial's trains are built of: boilers, wheels, rods, pipes, rivets, lettering and loads, in metres.

x runs forward, y to the left and z up from the rail tops, so a train facing right turns its right side, -y, to the
viewer. Angles are in degrees. Colours are the game's, 0-255.

A `Train` gathers faces and saves them as one glTF model of two meshes: `body`, what shows at every zoom, and
`fine`, what is drawn only up close (`with train.fine():`), such as rivets, bolts, gauges and thin pipes.
"""

from __future__ import annotations

import json
import math
import random
import struct
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from itertools import combinations, pairwise
from pathlib import Path
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal, tessellate_polygon

type Point = Sequence[float]
type Outline = list[tuple[float, float]]
type Tint = Callable[[Vector], float]

REST = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
OUT = Path(REST[0]) if REST else Path(__file__).resolve().parents[1] / "models"

RAIL = 0.7535
"""From the middle of the track to the middle of a rail's head."""
WHEEL_BACK = 0.68
"""From the middle of the track to the back of a wheel: 1.36 m between a pair."""
TYRE = 0.135
"""How wide a tyre is, from its flange to its outer face."""

FINISHES = {
    "gloss": (0.35, 0.0),
    "paint": (0.5, 0.0),
    "matte": (0.95, 0.0),
    "metal": (0.3, 0.8),
    "iron": (0.5, 0.5),
    "polish": (0.26, 0.95),
    "glass": (0.08, 0.0),
    "window": (0.06, 0.0),
}
"""Roughness and metalness of each finish. A model draws once for every finish it uses, so there are only these.
Polish is for big bright copper, brass and steel, such as a dome, which mirror the sky and the ground. Glass can't be seen
through, for small panes such as a lamp's; a window can, so what is behind it has to be there."""
SEE_THROUGH = {"window": 0.36}
"""How much of what lies behind them the finishes that let light through cover."""
PICTURE = "picture:"
"""How the finish of a face with a picture on it begins; what follows is the picture's name."""
PICTURED = (0.6, 0.0)
PICTURES = "../textures/goods/"
"""Where the pictures lie, as seen from a model. Every model points at the same ones, so none is stored twice."""

FONTS = {
    "block": "Arial Bold.ttf",
    "narrow": "DIN Condensed Bold.ttf",
    "gill": "GillSans.ttc",
    "roman": "Times New Roman Bold.ttf",
    "slab": "Rockwell.ttc",
    "clarendon": "SuperClarendon.ttc",
    "engraved": "Copperplate.ttc",
    "flared": "../Optima.ttc",
}
"""The Mac's own fonts, by the look of their letters. They stand in for free ones until anything is given out."""
FONT_FOLDER = Path("/System/Library/Fonts/Supplemental")


class Paint(NamedTuple):
    rgb: tuple[float, float, float]
    finish: str = "paint"
    tints: tuple[float, ...] = ()
    """How much lighter or darker than the rest each corner of a face is, as `Train.tinted` lays it on."""
    under: tuple[float, float, float] | None = None
    bare: tuple[float, ...] = ()
    """The colour of what the paint lies on, and how much of it shows at each corner of a face, as `Train.worn` has it."""
    soft: bool = False
    """Whether a face runs smoothly into the soft ones beside it, however few of them go round, as in `Train.soft`."""
    spots: tuple[tuple[float, float], ...] = ()
    """Where on its picture each corner of a face lies, (0, 0) the picture's lower left, as `Train.picture` lays it on."""

    def shaded(self, by: float) -> Paint:
        """The same paint lighter (over 1) or darker."""
        return Paint(tuple(min(255.0, c * by) for c in self.rgb), self.finish)

    def varied(self, rng: random.Random, spread: float = 0.08) -> Paint:
        """A board, a log or a lump of it, a little lighter or darker than its neighbours."""
        return self.shaded(1.0 + rng.uniform(-spread, spread))

    def as_(self, finish: str) -> Paint:
        return Paint(self.rgb, finish)

    def towards(self, other: Paint, share: float) -> Paint:
        """The same finish with its colour some of the way to another's."""
        mixed = tuple(a + (b - a) * share for a, b in zip(self.rgb, other.rgb, strict=True))
        return self._replace(rgb=mixed)


STEEL = Paint((168, 170, 174), "metal")
IRON = Paint((62, 63, 66), "iron")
BLACK = Paint((30, 30, 32))
SMOKEBOX = Paint((38, 38, 40), "matte")
BRASS = Paint((196, 156, 74), "metal")
COPPER = Paint((190, 106, 64), "metal")
POLISHED_COPPER = Paint((218, 134, 98), "polish")
GLASS = Paint((28, 38, 44), "glass")
WHITE = Paint((226, 220, 206))
COAL = Paint((34, 34, 37), "matte")
OAK = Paint((132, 98, 66), "matte")
BILLET = Paint((202, 150, 98), "matte")
BARK = Paint((134, 90, 66), "matte")
LEATHER = Paint((156, 84, 54))
DUST = (104, 92, 76)
SOOT = (30, 29, 30)

GOLDEN = (1 + math.sqrt(5)) / 2
TIPS = [
    Vector(p) for a in (-1, 1) for b in (-GOLDEN, GOLDEN) for p in ((a, b, 0), (0, a, b), (b, 0, a))
]
TWENTY = [
    three
    for three in combinations(range(12), 3)
    if all(abs((TIPS[i] - TIPS[j]).length - 2.0) < 0.01 for i, j in combinations(three, 2))
]
"""The corners and sides of a twenty-sided lump."""


def arc(cu: float, cv: float, r: float, start: float, end: float, n: int = 12) -> Outline:
    turns = [math.radians(start + (end - start) * i / n) for i in range(n + 1)]
    return [(cu + r * math.cos(a), cv + r * math.sin(a)) for a in turns]


def circle(cu: float, cv: float, r: float, n: int = 32) -> Outline:
    return arc(cu, cv, r, 0.0, 360.0, n)[:-1]


def rect(u0: float, u1: float, v0: float, v1: float, r: float = 0.0, n: int = 5) -> Outline:
    """A rectangle with corners rounded by r or, where r is below nothing, cut in as on a Victorian panel."""
    if not r:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    corners = ((u1, v0, -90.0), (u1, v1, 0.0), (u0, v1, 90.0), (u0, v0, 180.0))
    out: Outline = []
    for u, v, turn in corners:
        if r > 0:
            out += arc(
                u - r * (1 if u == u1 else -1),
                v - r * (1 if v == v1 else -1),
                r,
                turn,
                turn + 90.0,
                n,
            )
        else:
            out += arc(u, v, -r, turn + 270.0, turn + 180.0, n)
    return out


def rounded(
    points: Sequence[tuple[float, float]], r: float | Sequence[float], n: int = 5
) -> Outline:
    """An outline with its corners rounded, by one radius or one for each corner."""
    out: Outline = []
    for i, p in enumerate(points):
        radius = r if isinstance(r, int | float) else r[i]
        out += [
            (q.x, q.y) for q in _bend(points[i - 1], p, points[(i + 1) % len(points)], radius, n)
        ]
    return out


def _bend(before: Point, at: Point, after: Point, radius: float, n: int) -> list[Vector]:
    """The points a line runs through where it turns at a corner on a curve of a radius."""
    p, a, b = Vector(at), Vector(before), Vector(after)
    into, out = (p - a), (b - p)
    if radius <= 0 or not into.length or not out.length:
        return [p]
    turn = into.angle(out)
    if turn < 0.02 or turn > math.pi - 0.02:
        return [p]
    run = min(radius * math.tan(turn / 2), 0.49 * into.length, 0.49 * out.length)
    start, end = p - into.normalized() * run, p + out.normalized() * run
    steps = [i / n for i in range(n + 1)]
    return [start * (1 - t) ** 2 + p * 2 * t * (1 - t) + end * t**2 for t in steps]


def spaced(a: Point, b: Point, step: float, ends: bool = True) -> list[Vector]:
    """Points evenly along a line about a step apart, for rivets and bolts."""
    start, end = Vector(a), Vector(b)
    n = max(1, round((end - start).length / step))
    return [start.lerp(end, i / n) for i in range(0 if ends else 1, n + 1 if ends else n)]


def strung(line: Sequence[Point], step: float, closed: bool = False) -> list[Vector]:
    """Points evenly along a bent line about a step apart, both its ends among them, for the rivets round an edge."""
    spots = [Vector(p) for p in line]
    runs = list(pairwise([*spots, spots[0]] if closed else spots))
    whole = sum((b - a).length for a, b in runs)
    n = max(1, round(whole / step))
    out, passed, k = [], 0.0, 0
    for a, b in runs:
        run = (b - a).length
        while k <= n - closed and whole * k / n <= passed + run + 1e-9:
            out.append(a.lerp(b, (whole * k / n - passed) / run if run else 0.0))
            k += 1
        passed += run
    return out


def curved(points: Sequence[Point], n: int = 6) -> list[Vector]:
    """A line through some points without a corner, n steps between two of them: hoses, levers, hooks."""
    spots = [Vector(p) for p in points]
    ends = [2 * spots[0] - spots[1], *spots, 2 * spots[-1] - spots[-2]]
    out = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:], strict=False):
        for i in range(n):
            t = i / n
            out.append(
                (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t**2
                    + (3 * b - a - 3 * c + d) * t**3
                )
                / 2
            )
    return [*out, spots[-1]]


def ribbon(line: Sequence[tuple[float, float]], widths: Sequence[float]) -> Outline:
    """The outline of a bar along a line, as wide at each of its points as said: hooks, levers, brackets."""
    spots = [Vector(p) for p in line]
    one, other = [], []
    for i, (p, wide) in enumerate(zip(spots, widths, strict=True)):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        across = Vector((-way.y, way.x)) * wide / 2
        one.append(tuple(p + across))
        other.append(tuple(p - across))
    return one + other[::-1]


def half_round(width: float, proud: float, n: int = 4) -> Outline:
    """The section of a plain bead for `Train.moulding`."""
    turns = [math.pi * i / n for i in range(n + 1)]
    return [(-width / 2 * math.cos(a), proud * math.sin(a)) for a in turns]


def grain(along: Point = (1, 0, 0), strength: float = 0.2, seed: float = 0.0) -> Tint:
    """The lighter and darker streaks of wood that runs along a way, for `Train.tinted`."""
    way = Vector(along).normalized()

    def tint(p: Vector) -> float:
        run = p.dot(way)
        spot = (p - way * run) * 24 + way * run * 1.7 + Vector((seed, 2.7 * seed, 5.1 * seed))
        return 1.0 + strength * (noise.noise(spot) + 0.5 * noise.noise(spot * 2.6))

    return tint


def patches(size: float = 0.2, strength: float = 0.2, seed: float = 0.0) -> Tint:
    """Lighter and darker patches about as big as said, of worn paint, rust or scale, for `Train.tinted`."""

    def tint(p: Vector) -> float:
        spot = p / size + Vector((seed, 2.7 * seed, 5.1 * seed))
        return 1.0 + strength * (noise.noise(spot) + 0.5 * noise.noise(spot * 2.3))

    return tint


def flaking(
    along: Point = (1, 0, 0), share: float = 0.3, seed: float = 0.0, fine: float = 13.0
) -> Tint:
    """Where old paint has come off a board, in streaks along a way, about a `share` of it, for `Train.worn`."""
    way = Vector(along).normalized()
    edge = 0.62 - 1.05 * share

    def bare(p: Vector) -> float:
        run = p.dot(way)
        spot = (p - way * run) * fine + way * run * 1.3 + Vector((seed, 2.7 * seed, 5.1 * seed))
        rough = noise.noise(spot) + 0.55 * noise.noise(spot * 2.7)
        return min(1.0, max(0.0, (rough - edge) / 0.3 + 0.5))

    return bare


def around(centre: Point, axis: Point, r: float, n: int, start: float = 0.0) -> list[Vector]:
    """Points evenly round a circle about an axis, the first at the top."""
    first, second = _across(Vector(axis).normalized())
    turns = [math.radians(start + 360.0 * i / n) for i in range(n)]
    return [Vector(centre) + (first * math.cos(a) + second * math.sin(a)) * r for a in turns]


def _legs(line: Sequence[tuple[float, float]]) -> Iterator[tuple[tuple[float, float], ...]]:
    """The sides of a closed outline, each by its two ends."""
    return zip(line, [*line[1:], line[0]], strict=True)


def _turns(n: int) -> list[float]:
    return [math.tau * i / n for i in range(n)]


def _across(axis: Vector) -> tuple[Vector, Vector]:
    """Two ways across an axis, the first upwards or, along an upright one, forwards."""
    up = Vector((1, 0, 0)) if abs(axis.z) > 0.99 else Vector((0, 0, 1))
    first = (up - axis * up.dot(axis)).normalized()
    return first, axis.cross(first)


def _inset(loop: Outline, by: float) -> Outline:
    """A loop with its material on its left, drawn in from its edge."""
    out: Outline = []
    for i, p in enumerate(loop):
        at = Vector(p)
        before = (at - Vector(loop[i - 1])).normalized()
        after = (Vector(loop[(i + 1) % len(loop)]) - at).normalized()
        a, b = Vector((-before.y, before.x)), Vector((-after.y, after.x))
        out.append(tuple(at + (a + b) * by / max(0.3, 1.0 + a.dot(b))))
    return out


def _anticlockwise(outline: Sequence[tuple[float, float]]) -> Outline:
    points = list(outline)
    twice = sum(
        a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1], strict=True)
    )
    return points if twice > 0 else points[::-1]


PLANES: dict[str, Callable[[float, float, float], Vector]] = {
    "side": lambda u, v, w: Vector((u, w, v)),
    "front": lambda u, v, w: Vector((w, u, v)),
    "top": lambda u, v, w: Vector((u, v, w)),
}
"""Where an outline lies: (x, z) on a side, (y, z) across the front and (x, y) seen from above."""

FACES: dict[str, tuple[str, int]] = {
    "right": ("side", -1),
    "left": ("side", 1),
    "front": ("front", 1),
    "back": ("front", -1),
    "top": ("top", 1),
}
"""The way each face of a train turns, by the plane it lies in. The right side is the viewer's."""


class Train:
    """One vehicle, gathered face by face."""

    def __init__(self) -> None:
        self.faces: list[tuple[list[Vector], Paint, bool]] = []
        self._fine = False
        self._grime: Callable[[Vector, Vector, tuple[float, ...]], tuple[float, ...]] | None = None

    def face(self, points: Iterable[Point], paint: Paint, outward: Point | None = None) -> None:
        """A flat face, its corners anticlockwise from outside, or turned to face `outward`."""
        corners = [Vector(p) for p in points]
        if outward is not None and normal(corners).dot(Vector(outward)) < 0:
            corners.reverse()
        self.faces.append((corners, paint, self._fine))

    @contextmanager
    def fine(self) -> Iterator[None]:
        """What is drawn in here shows only up close."""
        before, self._fine = self._fine, True
        yield
        self._fine = before

    @contextmanager
    def faint(self, ground: Paint, share: float = 0.5, sink: float = 0.0015) -> Iterator[None]:
        """What is drawn in here looks as it is up close, and from afar its colour is some of the way to the `ground` it lies
        on, as a line narrower than a pixel looks. It suits lines the model would miss: hoops, beads, a gilt waist. The
        fainter copy lies `sink` deep under the true one, so that has to stand further out than that."""
        start = len(self.faces)
        yield
        near = self.faces[start:]
        self.faces[start:] = [(points, paint, True) for points, paint, _ in near]
        for points, paint, _ in near:
            down = normal(points) * sink
            self.faces.append(([p - down for p in points], paint.towards(ground, share), False))

    @contextmanager
    def both_sides(self) -> Iterator[None]:
        """What is drawn in here, on one side, stands on the other too. Lettering goes on each side by itself."""
        start = len(self.faces)
        yield
        self.faces += [
            (
                [Vector((p.x, -p.y, p.z)) for p in reversed(points)],
                paint._replace(
                    tints=paint.tints[::-1], bare=paint.bare[::-1], spots=paint.spots[::-1]
                ),
                fine,
            )
            for points, paint, fine in self.faces[start:]
        ]

    @contextmanager
    def tinted(self, by: Tint) -> Iterator[None]:
        """What is drawn in here is lighter or darker from place to place, by how much `by` gives at a point, about 1.

        `grain` and `patches` make such functions. A face shows it only between its corners, so big ones need cutting.
        """
        start = len(self.faces)
        yield
        self.faces[start:] = [
            (points, paint._replace(tints=tuple(by(p) for p in points)), fine)
            for points, paint, fine in self.faces[start:]
        ]

    @contextmanager
    def worn(self, under: Paint, by: Tint) -> Iterator[None]:
        """What is drawn in here has lost its paint from place to place: `by` gives how much of what lies `under` it shows at a
        point, from 0 to 1. `flaking` makes such a function. Like `tinted`, it shows only between a face's corners."""
        start = len(self.faces)
        yield
        self.faces[start:] = [
            (
                points,
                paint._replace(
                    under=under.rgb, bare=tuple(min(1.0, max(0.0, by(p))) for p in points)
                ),
                fine,
            )
            for points, paint, fine in self.faces[start:]
        ]

    @contextmanager
    def soft(self) -> Iterator[None]:
        """What is drawn in here is round and has no edges but sharp ones: an apple, a sack, an animal. Seven sides are enough
        for it, where a round thing drawn elsewhere shows them all under a dozen."""
        start = len(self.faces)
        yield
        self.faces[start:] = [
            (points, paint._replace(soft=True), fine) for points, paint, fine in self.faces[start:]
        ]

    @contextmanager
    def moved(
        self, x: float = 0.0, y: float = 0.0, z: float = 0.0, turn: float = 0.0, axis: str = "Z"
    ) -> Iterator[None]:
        """What is drawn in here, about the origin, stands turned about an axis and moved, as a bogie is."""
        start = len(self.faces)
        yield
        place = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, axis)
        self.faces[start:] = [
            ([place @ p for p in points], *rest) for points, *rest in self.faces[start:]
        ]

    @contextmanager
    def leaning(self, at: Point, way: Point) -> Iterator[None]:
        """What is drawn in here about the origin, up along z, stands at a spot along a way: a wheel turned by hand, a cock."""
        start, foot = len(self.faces), Vector(at)
        yield
        turn = Vector((0, 0, 1)).rotation_difference(Vector(way).normalized()).to_matrix()
        self.faces[start:] = [
            ([turn @ p + foot for p in points], *rest) for points, *rest in self.faces[start:]
        ]

    @contextmanager
    def bent(self, by: Callable[[Vector], Point]) -> Iterator[None]:
        """What is drawn in here has every corner put where `by` says: a side that turns under at its foot, a canvas that
        sags. What is to bend within one face needs cutting first."""
        start = len(self.faces)
        yield
        self.faces[start:] = [
            ([Vector(by(p)) for p in points], *rest) for points, *rest in self.faces[start:]
        ]

    # Plain shapes

    def box(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        chamfer: float = 0.0,
        edge: Paint | None = None,
    ) -> None:
        """A block. A chamfer of a few millimetres gives its edges the light a real one catches, in its own paint or
        another, such as the dark of a gap between boards."""
        middle = Vector((sum(x) / 2, sum(y) / 2, sum(z) / 2))
        ends = tuple(tuple(sorted(e)) for e in (x, y, z))
        if not chamfer:
            for axis in range(3):
                a, b = (axis + 1) % 3, (axis + 2) % 3
                for side in range(2):
                    corners = []
                    for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0.0, 0.0, 0.0]
                        p[axis], p[a], p[b] = ends[axis][side], ends[a][i], ends[b][j]
                        corners.append(Vector(p))
                    way = Vector((0, 0, 0))
                    way[axis] = 2 * side - 1
                    self.face(corners, paint, way)
            return

        def corner(which: tuple[int, int, int], flat: int) -> Vector:
            """A corner's point on the face across the flat axis, drawn in from the other two."""
            return Vector(
                [
                    ends[i][which[i]] + (0.0 if i == flat else chamfer * (1 - 2 * which[i]))
                    for i in range(3)
                ]
            )

        for axis in range(3):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            for side in range(2):
                ring = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    which = [0, 0, 0]
                    which[axis], which[a], which[b] = side, i, j
                    ring.append(tuple(which))
                way = Vector((0, 0, 0))
                way[axis] = 2 * side - 1
                self.face([corner(w, axis) for w in ring], paint, way)
            for i in range(2):
                for j in range(2):
                    low, high = [0, 0, 0], [0, 0, 0]
                    low[axis], high[axis] = 0, 1
                    low[a] = high[a] = i
                    low[b] = high[b] = j
                    line = [
                        corner(tuple(low), a),
                        corner(tuple(high), a),
                        corner(tuple(high), b),
                        corner(tuple(low), b),
                    ]
                    self.face(line, edge or paint, sum(line, Vector()) / 4 - middle)
        for i in range(8):
            which = (i & 1, i >> 1 & 1, i >> 2 & 1)
            tip = [corner(which, axis) for axis in range(3)]
            self.face(tip, edge or paint, sum(tip, Vector()) / 3 - middle)

    def turned(
        self,
        a: Point,
        b: Point,
        profile: Sequence[tuple[float, float]],
        paint: Paint,
        sides: int = 32,
        closed: bool = False,
        caps: bool = True,
        start: float = 0.0,
        sweep: float = 360.0,
    ) -> None:
        """A round body about the line from a towards b, such as a boiler, a dome, a chimney or a gauge.

        The profile is (metres from a, radius), along the line. A closed one comes back on its inside, so a ring or a
        hollow chimney is one, and it may run either way round. A sweep under 360 is a part of the round, from `start`
        degrees off the top.
        """
        if closed and sum(u * s - v * r for (u, r), (v, s) in _legs(profile)) > 0:
            profile = profile[::-1]
        foot = Vector(a)
        axis = (Vector(b) - foot).normalized()
        first, second = _across(axis)
        whole = sweep >= 359.99
        turns = [math.radians(start + sweep * i / sides) for i in range(sides + (not whole))]
        ways = [first * math.cos(t) + second * math.sin(t) for t in turns]
        rings = [[foot + axis * along + way * r for way in ways] for along, r in profile]
        steps = len(profile) if closed else len(profile) - 1
        for k in range(steps):
            here, there = rings[k], rings[(k + 1) % len(rings)]
            r0, r1 = profile[k][1], profile[(k + 1) % len(profile)][1]
            if max(r0, r1) < 1e-6:
                continue
            for i in range(sides):
                j = (i + 1) % len(ways)
                corners = [here[i], here[j], there[j], there[i]]
                if r0 < 1e-6:
                    corners = [here[i], there[j], there[i]]
                elif r1 < 1e-6:
                    corners = [here[i], here[j], there[i]]
                self.face(corners, paint)
        if caps and whole and not closed:
            for ring, r, way in (
                (rings[0], profile[0][1], -axis),
                (rings[-1], profile[-1][1], axis),
            ):
                if r > 1e-6:
                    self.face(ring, paint, way)

    def tube(self, a: Point, b: Point, r: float, paint: Paint, sides: int = 16) -> None:
        """A plain round bar from a to b."""
        self.turned(a, b, [(0.0, r), ((Vector(b) - Vector(a)).length, r)], paint, sides)

    def ball(self, at: Point, r: float, paint: Paint, sides: int = 16, squash: float = 1.0) -> None:
        rows = max(4, sides // 2)
        turns = [math.pi * i / rows for i in range(rows + 1)]
        profile = [(-r * squash * math.cos(t), r * math.sin(t)) for t in turns]
        self.turned(at, Vector(at) + Vector((0, 0, 1)), profile, paint, sides)

    def seated(
        self,
        x: float,
        boiler: tuple[float, float],
        profile: Sequence[tuple[float, float]],
        paint: Paint,
        flare: float = 0.1,
        sides: int = 40,
        caps: bool = True,
        y: float = 0.0,
    ) -> None:
        """A chimney, dome or safety valve casing upright on a boiler of a middle height and radius.

        The profile is (height over the boiler's top, radius). Its foot follows the boiler's round and levels out over
        `flare` metres, as a real casing's skirt does.
        """
        middle, r_boiler = boiler
        top = middle + r_boiler
        turns = [math.tau * i / sides for i in range(sides)]

        def ring(height: float, r: float) -> list[Vector]:
            level = min(1.0, height / flare) if flare else 1.0
            out = []
            for t in turns:
                across = y + r * math.sin(t)
                drop = r_boiler - math.sqrt(max(0.0, r_boiler**2 - across**2))
                out.append(
                    Vector((x + r * math.cos(t), across, top + height - drop * (1.0 - level)))
                )
            return out

        rings = [ring(h, r) for h, r in profile]
        for low, high in pairwise(rings):
            for i in range(sides):
                j = (i + 1) % sides
                self.face([low[i], low[j], high[j], high[i]], paint)
        if caps and profile[-1][1] > 1e-6:
            self.face(rings[-1], paint, (0, 0, 1))

    def pipe(
        self,
        points: Sequence[Point],
        r: float,
        paint: Paint,
        sides: int = 10,
        bend: float | None = None,
        closed: bool = False,
    ) -> None:
        """A round pipe, rail or wire through some points, bent at each on a radius (three times its own if not said).

        A line that is a curve already, such as a rail round a smokebox, takes a bend of 0 and keeps its points.
        """
        spots = [Vector(p) for p in points]
        radius = 3 * r if bend is None else bend
        line: list[Vector] = []
        for i, p in enumerate(spots):
            if not radius or (not closed and i in (0, len(spots) - 1)):
                line.append(p)
            else:
                line += _bend(spots[i - 1], p, spots[(i + 1) % len(spots)], radius, 4)
        self._swept(
            line,
            [
                (r * math.cos(t), r * math.sin(t))
                for t in (math.tau * i / sides for i in range(sides))
            ],
            paint,
            closed,
        )

    def bar(
        self,
        points: Sequence[Point],
        width: float,
        height: float,
        paint: Paint,
        up: Point = (0, 0, 1),
    ) -> None:
        """A flat bar through some points, `width` across and `height` along the way `up`."""
        w, h = width / 2, height / 2
        self._swept(
            [Vector(p) for p in points], [(h, -w), (h, w), (-h, w), (-h, -w)], paint, up=Vector(up)
        )

    def _swept(
        self,
        line: list[Vector],
        section: list[tuple[float, float]],
        paint: Paint,
        closed: bool = False,
        up: Vector | None = None,
    ) -> None:
        """A section carried along a line without twisting."""
        n = len(line)
        ways = []
        for i in range(n):
            before = line[i] - line[i - 1] if closed or i else line[1] - line[0]
            after = line[(i + 1) % n] - line[i] if closed or i < n - 1 else before
            ways.append((before.normalized() + after.normalized()).normalized())
        first = _across(ways[0])[0] if up is None else (up - ways[0] * up.dot(ways[0])).normalized()
        rings = []
        for i, way in enumerate(ways):
            if i:
                first = ways[i - 1].rotation_difference(way) @ first
            if up is not None:
                first = (up - way * up.dot(way)).normalized()
            second = way.cross(first)
            rings.append([line[i] + first * a + second * b for a, b in section])
        for i in range(n if closed else n - 1):
            here, there = rings[i], rings[(i + 1) % n]
            middle = (line[i] + line[(i + 1) % n]) / 2
            for k in range(len(section)):
                j = (k + 1) % len(section)
                corners = [here[k], here[j], there[j], there[k]]
                self.face(corners, paint, sum(corners, Vector()) / 4 - middle)
        if not closed:
            self.face(rings[0], paint, -ways[0])
            self.face(rings[-1], paint, ways[-1])

    def sheet(
        self,
        plane: str,
        outline: Sequence[tuple[float, float]],
        across: tuple[float, float],
        paint: Paint,
        holes: Sequence[Sequence[tuple[float, float]]] = (),
        edge: Paint | None = None,
        bevel: float = 0.0,
    ) -> None:
        """A plate cut to an outline, with holes right through it: frames, splashers, cab sides, rods.

        It lies on the "side" (x, z), across the "front" (y, z) or on "top" (x, y), from one end to the other across.
        A bevel of a few millimetres round both its faces catches the light, as on a forging.
        """
        place = PLANES[plane]
        low, high = sorted(across)
        origin = place(0, 0, 0)
        axis = place(0, 0, 1) - origin
        loops = [_anticlockwise(outline)] + [_anticlockwise(hole)[::-1] for hole in holes]
        faces = [_inset(loop, bevel) for loop in loops] if bevel else loops
        for w, way in ((low, -axis), (high, axis)):
            if holes:
                flat = [p for loop in faces for p in loop]
                for tri in tessellate_polygon(
                    [[Vector((u, v, 0.0)) for u, v in loop] for loop in faces]
                ):
                    self.face([place(*flat[i], w) for i in tri], paint, way)
            else:
                self.face([place(u, v, w) for u, v in faces[0]], paint, way)
        if bevel:
            for loop, small in zip(loops, faces, strict=True):
                for i in range(len(loop)):
                    j = (i + 1) % len(loop)
                    out = place(loop[j][1] - loop[i][1], loop[i][0] - loop[j][0], 0) - origin
                    for face, side in ((low, 1), (high, -1)):
                        corners = [
                            place(*small[i], face),
                            place(*small[j], face),
                            place(*loop[j], face + side * bevel),
                            place(*loop[i], face + side * bevel),
                        ]
                        self.face(corners, edge or paint, out.normalized() - axis * side)
            low, high = low + bevel, high - bevel
        for loop in loops:
            for (u0, v0), (u1, v1) in zip(loop, loop[1:] + loop[:1], strict=True):
                corners = [
                    place(u0, v0, low),
                    place(u1, v1, low),
                    place(u1, v1, high),
                    place(u0, v0, high),
                ]
                self.face(corners, edge or paint, place(v1 - v0, u0 - u1, 0) - origin)

    def loft(self, sections: Sequence[Sequence[Point]], paint: Paint, caps: bool = True) -> None:
        """A skin over sections of as many points each: fireboxes, saddles, tapered barrels, curved cab roofs."""
        rows = [[Vector(p) for p in section] for section in sections]
        middles = [sum(row, Vector()) / len(row) for row in rows]
        for k in range(len(rows) - 1):
            middle = (middles[k] + middles[k + 1]) / 2
            for i in range(len(rows[k])):
                j = (i + 1) % len(rows[k])
                corners = [rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]]
                self.face(corners, paint, sum(corners, Vector()) / 4 - middle)
        if caps:
            self.face(rows[0], paint, middles[0] - middles[1])
            self.face(rows[-1], paint, middles[-1] - middles[-2])

    # What holds it together

    def rivets(
        self,
        points: Iterable[Point],
        way: Point | Callable[[Vector], Point],
        paint: Paint,
        r: float = 0.014,
    ) -> None:
        """Round heads standing out of a plate, always fine. `spaced`, `strung` and `around` lay their rows.

        On a round plate `way` is a function giving which way each one points.
        """
        with self.fine():
            for p in points:
                out = Vector(way(Vector(p)) if callable(way) else way).normalized()
                self.turned(
                    p,
                    Vector(p) + out,
                    [(0.0, r), (0.55 * r, 0.8 * r), (0.8 * r, 0.0)],
                    paint,
                    6,
                    caps=False,
                )

    def bolts(
        self,
        points: Iterable[Point],
        way: Point | Callable[[Vector], Point],
        paint: Paint = IRON,
        r: float = 0.018,
    ) -> None:
        """Hexagon heads, always fine."""
        with self.fine():
            for p in points:
                out = Vector(way(Vector(p)) if callable(way) else way).normalized()
                self.turned(p, Vector(p) + out, [(0.0, r), (1.1 * r, r)], paint, 6)

    def nut(self, a: Point, b: Point, r: float, paint: Paint = IRON) -> None:
        """A hexagon nut on a pipe or a spindle, from one spot to another."""
        self.turned(a, b, [(0.0, r), ((Vector(b) - Vector(a)).length, r)], paint, 6)

    def handwheel(self, at: Point, way: Point, r: float, paint: Paint, spokes: int = 4) -> None:
        """A small wheel turned by hand, its face towards a way."""
        with self.leaning(at, way):
            rim = circle(0.0, r, 0.13 * r, 6)
            self.turned((0, 0, 0), (0, 0, 1), rim, paint, 20 if r < 0.12 else 30, closed=True)
            for k in range(spokes):
                a = math.tau * (k + 0.4) / spokes
                self.tube(
                    (0, 0, -0.1 * r), (r * math.cos(a), r * math.sin(a), 0), 0.085 * r, paint, 6
                )
            boss = [
                (-0.3 * r, 0.24 * r),
                (0.12 * r, 0.24 * r),
                (0.2 * r, 0.12 * r),
                (0.36 * r, 0.1 * r),
            ]
            self.turned((0, 0, 0), (0, 0, 1), boss, paint, 10)

    def bands(
        self, xs: Iterable[float], boiler: tuple[float, float], paint: Paint, width: float = 0.05
    ) -> None:
        """Bands round a boiler of a middle height and radius, a few millimetres proud of its cladding."""
        middle, r = boiler
        ring = [
            (0.0, r + 0.002),
            (0.004, r + 0.007),
            (width - 0.004, r + 0.007),
            (width, r + 0.002),
        ]
        for x in xs:
            self.turned((x - width / 2, 0, middle), (x + 1, 0, middle), ring, paint, 48, caps=False)

    def lagging(
        self,
        x: tuple[float, float],
        boiler: tuple[float, float],
        n: int,
        paint: Paint = OAK,
        seed: int = 1,
        spread: float = 0.12,
        gap: float = 0.004,
        step: float = 0.14,
    ) -> None:
        """The n wooden boards round a boiler of a middle height and radius, each with a colour and a grain of its own and,
        up close, a dark joint to the next. `bands` hold them."""
        middle, r = boiler
        rng = random.Random(seed)
        start, end = sorted(x)
        cuts = max(1, round((end - start) / step))
        xs = [start + (end - start) * i / cuts for i in range(cuts + 1)]
        joint = gap / 2 / r

        def at(along: float, turn: float, out: float) -> Vector:
            return Vector((along, out * math.sin(turn), middle + out * math.cos(turn)))

        for k in range(n):
            a, b = math.tau * k / n, math.tau * (k + 1) / n
            board = paint.varied(rng, spread)
            dark = board.shaded(0.3)
            rows = [(a, r), ((a + b) / 2, r + 0.0008), (b, r)]
            turn = (a + b) / 2
            outward = (0, math.sin(turn), math.cos(turn))
            with self.tinted(grain((1, 0, 0), 0.22, rng.uniform(0, 90))):
                for u, v in pairwise(xs):
                    for (t0, r0), (t1, r1) in pairwise(rows):
                        corners = [at(u, t0, r0), at(v, t0, r0), at(v, t1, r1), at(u, t1, r1)]
                        self.face(corners, board, outward)
                    with self.fine():
                        lines = [(u, a - joint), (v, a - joint), (v, a + joint), (u, a + joint)]
                        self.face([at(x, t, r + 0.0009) for x, t in lines], dark, outward)
            for end_x, way in ((start, -1), (end, 1)):
                corners = [at(end_x, t, out) for t, out in rows]
                corners += [at(end_x, b, r - 0.03), at(end_x, a, r - 0.03)]
                self.face(corners, board.shaded(0.7), (way, 0, 0))

    def coping(
        self,
        plan: Sequence[tuple[float, float]],
        shape: Callable[[float, float], Outline],
        paint: Paint,
        inside: Paint | None = None,
        thick: float = 0.008,
        closed: bool = False,
    ) -> list[list[Vector]]:
        """A sheet standing on a line seen from above, its outside on the line's right: a tender's flared rim, a hopper.

        `shape` gives at a point (x, y) of the line how far out and how high each of the sheet's own points stands, from
        its foot up. Gives back those points of its outside, a list for each point of the line, for beads and rivets.
        """
        spots, n = [Vector(p) for p in plan], len(plan)
        outer, inner = [], []
        for i, p in enumerate(spots):
            before = p - spots[i - 1] if closed or i else spots[1] - p
            after = spots[(i + 1) % n] - p if closed or i < n - 1 else before
            one, two = (Vector((d.y, -d.x)).normalized() for d in (before, after))
            out = (one + two) / max(0.3, 1.0 + one.dot(two))
            rows = shape(p.x, p.y)
            outer.append([Vector((*(p + out * o), z)) for o, z in rows])
            inner.append([Vector((*(p + out * (o - thick)), z)) for o, z in rows])
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            way = Vector((*(spots[j] - spots[i]), 0)).cross(Vector((0, 0, 1)))
            for k in range(len(outer[i]) - 1):
                skin = [outer[i][k], outer[j][k], outer[j][k + 1], outer[i][k + 1]]
                self.face(skin, paint, way)
                back = [inner[i][k], inner[j][k], inner[j][k + 1], inner[i][k + 1]]
                self.face(back, inside or paint, -way)
            for row, up in ((0, -1), (-1, 1)):
                edge = [outer[i][row], outer[j][row], inner[j][row], inner[i][row]]
                self.face(edge, paint, (0, 0, up))
        if not closed:
            for i, j in ((0, 1), (n - 1, n - 2)):
                way = Vector((*(spots[i] - spots[j]), 0))
                for k in range(len(outer[i]) - 1):
                    self.face(
                        [outer[i][k], outer[i][k + 1], inner[i][k + 1], inner[i][k]], paint, way
                    )
        return outer

    def lining(
        self,
        side: str,
        at: float,
        line: Sequence[tuple[float, float]],
        width: float,
        paint: Paint,
        closed: bool = True,
        lift: float = 0.002,
    ) -> None:
        """A painted line on a face: at is where that face stands, the line's points lie in its plane."""
        plane, way = FACES[side]
        place = PLANES[plane]
        points = [Vector(p) for p in line]
        n = len(points)
        inner, outer = [], []
        for i, p in enumerate(points):
            before = (
                (p - points[i - 1]).normalized() if closed or i else (points[1] - p).normalized()
            )
            after = (points[(i + 1) % n] - p).normalized() if closed or i < n - 1 else before
            across = Vector((-(before + after).y, (before + after).x)).normalized()
            reach = width / 2 / max(0.35, across.dot(Vector((-before.y, before.x))))
            inner.append(p - across * reach)
            outer.append(p + across * reach)
        w = at + way * lift
        out = place(0, 0, way) - place(0, 0, 0)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.face(
                [place(q.x, q.y, w) for q in (inner[i], inner[j], outer[j], outer[i])], paint, out
            )

    def moulding(
        self,
        side: str,
        at: float,
        line: Sequence[tuple[float, float]],
        section: Sequence[tuple[float, float]],
        paint: Paint | Sequence[Paint],
        closed: bool = True,
    ) -> None:
        """A moulding along a line on a face that stands at `at`: the beads, coves and window frames of coachwork.

        The section is (metres to the line's left, metres out of the face) from one edge to the other, in one paint or in
        one for each of its faces. `half_round` makes a plain bead's.
        """
        plane, way = FACES[side]
        place = PLANES[plane]
        origin = place(0, 0, 0)
        out = place(0, 0, way) - origin
        points, n = [Vector(p) for p in line], len(line)
        rows, aside = [], []
        for i, p in enumerate(points):
            before = (p - points[i - 1] if closed or i else points[1] - p).normalized()
            after = (points[(i + 1) % n] - p).normalized() if closed or i < n - 1 else before
            across = Vector((-(before + after).y, (before + after).x)).normalized()
            reach = across / max(0.35, across.dot(Vector((-before.y, before.x))))
            rows.append([place(*(p + reach * a), at + way * o) for a, o in section])
            aside.append(place(-after.y, after.x, 0) - origin)
        paints = [paint] * (len(section) - 1) if isinstance(paint, Paint) else paint
        turn = 1 if section[-1][0] >= section[0][0] else -1
        for i in range(n if closed else n - 1):
            here, there = rows[i], rows[(i + 1) % n]
            for k, colour in enumerate(paints):
                (a0, o0), (a1, o1) = section[k], section[k + 1]
                facing = (out * (a1 - a0) - aside[i] * (o1 - o0)) * turn
                self.face([here[k], there[k], there[k + 1], here[k + 1]], colour, facing)

    def wall(
        self,
        side: str,
        at: float,
        u: tuple[float, float],
        v: tuple[float, float],
        paint: Paint,
        holes: Sequence[tuple[float, float, float, float]] = (),
        step: tuple[float, float] = (0.15, 0.15),
    ) -> None:
        """A flat face cut into pieces of at most a step, for `tinted` and `bent` to show on, with oblong holes in it, each
        (u0, u1, v0, v1)."""
        plane, way = FACES[side]
        place = PLANES[plane]
        out = place(0, 0, way) - place(0, 0, 0)

        def cuts(ends: tuple[float, float], more: list[float], longest: float) -> list[float]:
            marks = sorted({*ends, *(m for m in more if ends[0] < m < ends[1])})
            found = [marks[0]]
            for a, b in pairwise(marks):
                n = max(1, math.ceil((b - a) / longest - 0.01))
                found += [a + (b - a) * i / n for i in range(1, n + 1)]
            return found

        us = cuts(u, [m for hole in holes for m in hole[:2]], step[0])
        vs = cuts(v, [m for hole in holes for m in hole[2:]], step[1])
        for a, b in pairwise(us):
            for c, d in pairwise(vs):
                mu, mv = (a + b) / 2, (c + d) / 2
                if not any(h[0] < mu < h[1] and h[2] < mv < h[3] for h in holes):
                    corners = [place(*p, at) for p in ((a, c), (b, c), (b, d), (a, d))]
                    self.face(corners, paint, out)

    def lettering(
        self,
        words: str,
        side: str,
        at: float,
        middle: tuple[float, float],
        height: float,
        paint: Paint,
        font: str = "block",
        length: float | None = None,
        shade: Paint | None = None,
        depth: float = 0.004,
        turn: float = 0.0,
        bold: float = 0.0,
        curves: int = 4,
    ) -> None:
        """Real letters on a face, about a middle in its plane, capitals of a height and, if given, words of a length.

        They read the right way round on every face. A shade stands below and beside them, as on Victorian tenders.
        `bold` thickens the strokes by that share of the letters' size on every side, and fewer `curves` do for small
        print, such as on a maker's plate.
        """
        plane, way = FACES[side]
        place = PLANES[plane]
        reading = -1 if side in ("left", "back") else 1
        flat, low, high, cap = _glyphs(words, font, bold, curves)
        tall = height / cap
        wide = length / (high - low) if length else tall
        spin = Matrix.Rotation(math.radians(turn), 2)
        out = place(0, 0, way) - place(0, 0, 0)
        copies = [(paint, (0.0, 0.0), depth)]
        if shade:
            copies.append((shade, (0.09 * height, -0.09 * height), depth / 2))
        for colour, (du, dv), proud in copies:
            for corners in flat:
                points = []
                for q in corners:
                    p = spin @ Vector(
                        ((q.x - (low + high) / 2) * wide + du, (q.y - cap / 2) * tall + dv)
                    )
                    points.append(
                        place(middle[0] + reading * p.x, middle[1] + p.y, at + way * proud)
                    )
                self.face(points, colour, out)

    def picture(
        self,
        name: str,
        side: str,
        outline: Sequence[tuple[float, float]],
        at: float | Callable[[float, float], float],
        box: tuple[float, float, float, float],
        rgb: tuple[float, float, float] = (255, 255, 255),
    ) -> None:
        """A picture painted on a face, `textures/goods/NAME.webp`, cut to an outline in the face's plane and laid over the
        `box` (u0, u1, v0, v1) there, the right way round on every side. `at` is where the face stands or, on a ribbed wall,
        a function of the place on it. A colour other than white darkens it, as years on the line do."""
        plane, way = FACES[side]
        place = PLANES[plane]
        reading = -1 if side in ("left", "back") else 1
        u0, u1, v0, v1 = box
        corners, spots = [], []
        for u, v in outline:
            deep = at(u, v) if callable(at) else at
            corners.append(place(u, v, deep))
            run = (u - u0) / (u1 - u0)
            spots.append((run if reading > 0 else 1.0 - run, (v - v0) / (v1 - v0)))
        if normal(corners).dot(place(0, 0, way) - place(0, 0, 0)) < 0:
            corners.reverse()
            spots.reverse()
        self.face(corners, Paint(rgb, f"{PICTURE}{name}", spots=tuple(spots)))

    # Wheels and motion. Every wheel, crank and rod goes through these, so that they can be made to turn one day.

    def wheels(
        self,
        x: float,
        r: float,
        paint: Paint,
        spokes: int = 12,
        tyre: Paint = STEEL,
        rim: Paint | None = None,
        spoke: tuple[float, float] = (0.075, 0.05),
        boss: float = 0.13,
        crank: float = 0.0,
        angle: float = 0.0,
        weight: tuple[float, float] | None = None,
        pin: float = 0.12,
        sides: int = 56,
        y: float = WHEEL_BACK,
        left: float = 90.0,
        skew: float = 0.0,
        web: bool = True,
        dress: Callable[[], None] | None = None,
        ferrule: float = 0.0,
        axle: bool = True,
        thick: float = 0.065,
        flare: float = 0.0,
    ) -> dict[int, tuple[float, float]]:
        """A pair of wheels on their axle, standing on the rails at x.

        `rim` paints the tyre's outer face, `spoke` is how wide each is at the boss and at the rim, and none make a
        plain disc. `crank` is the throw of the pins and `angle` where the right side's stands from straight ahead,
        up over the wheel; the left side's stands `left` degrees on, 90 where the right crank leads and -90 where the
        left one does, and the first spoke `skew` on from the crank; `weight` is how many degrees a balance weight
        takes across from it and how deep. No `web` leaves the crank's arm out. `dress` draws what else a wheel has,
        such as rings on its hub, once for both: x from the axle towards the pin, y out from the wheel's back and z a
        quarter turn on. With a `ferrule` the spokes are round iron bars, each let into the rim through a collar of
        that radius. No `axle` leaves its place to `crank_axle`. The tyre is `thick` metres through, and cast spokes
        spread by `flare` metres where they run into the rim and the boss. Gives back where the pins are, {-1: (x, z)
        on the right, 1: on the left}, for `rod` and `strap_rod`.
        """
        pins = {}
        for s in (-1, 1):
            back, out = Vector((x, s * y, r)), Vector((x, s * (y + 1), r))
            inner = r - thick
            tread = [
                (0.02, inner),
                (0.0, inner),
                (0.0, r + 0.012),
                (0.008, r + 0.028),
                (0.022, r + 0.028),
                (0.034, r + 0.006),
                (0.042, r),
            ]
            self.turned(
                back,
                out,
                [*tread, (TYRE - 0.01, r - 0.004), (TYRE, r - 0.012)],
                tyre,
                sides,
                caps=False,
            )
            face = [(TYRE, r - 0.012), (TYRE, inner), (TYRE - 0.02, inner)]
            self.turned(back, out, face, rim or tyre, sides, caps=False)
            felloe = [
                (0.02, inner - 0.05),
                (0.02, inner),
                (TYRE - 0.02, inner),
                (TYRE - 0.02, inner - 0.05),
            ]
            self.turned(back, out, felloe, paint, sides, closed=True)
            hub = min(boss, 0.4 * r)
            self.turned(
                back, out, [(-0.02, hub * 0.9), (0.14, hub), (0.155, hub * 0.85)], paint, 24
            )
            self.turned(back, out, [(0.155, 0.055), (0.165, 0.05)], STEEL, 16)
            turn = angle + (0.0 if s < 0 else left)
            if spokes:
                self._spokes(
                    x,
                    s * (y + TYRE / 2),
                    r,
                    hub * 0.9,
                    inner - 0.045,
                    spokes,
                    spoke,
                    turn + skew,
                    paint,
                    ferrule,
                    flare,
                )
            else:
                self.turned(
                    back,
                    out,
                    [(0.05, hub), (0.09, hub), (0.07, inner), (0.04, inner)],
                    paint,
                    sides,
                    closed=True,
                )
            if weight:
                self._weight(
                    x,
                    r,
                    inner - 0.04,
                    turn + 180.0,
                    *weight,
                    s * (y + 0.03),
                    s * (y + TYRE - 0.015),
                    paint,
                )
            if crank:
                away = math.radians(turn)
                at = (x + crank * math.cos(away), r + crank * math.sin(away))
                if web:
                    arm = _hull((x, r), hub * 0.95, at, 0.095)
                    self.sheet("side", arm, (s * (y + 0.06), s * (y + 0.15)), paint)
                self.tube(
                    (at[0], s * (y + 0.14), at[1]),
                    (at[0], s * (y + 0.15 + pin), at[1]),
                    0.045,
                    STEEL,
                )
                pins[s] = at
            if dress:
                start = len(self.faces)
                dress()
                c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                self.faces[start:] = [
                    (
                        [
                            Vector((x + p.x * c - p.z * d, s * (y + p.y), r + p.x * d + p.z * c))
                            for p in points[::s]
                        ],
                        *rest,
                    )
                    for points, *rest in self.faces[start:]
                ]
        if axle:
            self.tube((x, -y, r), (x, y, r), 0.08, IRON)
        return pins

    def crank_axle(
        self,
        x: float,
        r: float,
        throws: Sequence[tuple[float, float, float]],
        paint: Paint = STEEL,
        journal: float = 0.07,
        web: tuple[float, float] = (0.19, 0.075),
        y: float = WHEEL_BACK,
    ) -> dict[float, tuple[float, float]]:
        """The axle of a pair of wheels at x, r high, bent into a crank for each cylinder between the frames.

        `throws` are (y, metres, degrees), the angle counted as in `wheels`, and `web` how wide and thick a crank's arms
        are. Gives back where each pin is by its y, for `rod`.
        """
        pins, at = {}, -y
        for across, throw, angle in sorted(throws):
            turn = math.radians(angle)
            pin = (x + throw * math.cos(turn), r + throw * math.sin(turn))
            near, far = across - 0.05, across + 0.05
            self.tube((x, at, r), (x, near - web[1], r), journal, paint)
            for foot in (near - web[1], far):
                arm = _hull((x, r), web[0] / 2, pin, web[0] / 2)
                self.sheet("side", arm, (foot, foot + web[1]), paint, bevel=0.008)
            self.tube((pin[0], near, pin[1]), (pin[0], far, pin[1]), journal, paint)
            pins[across], at = pin, far + web[1]
        self.tube((x, at, r), (x, y, r), journal, paint)
        return pins

    def _spokes(
        self,
        x: float,
        y: float,
        r: float,
        low: float,
        high: float,
        n: int,
        size: tuple[float, float],
        turn: float,
        paint: Paint,
        ferrule: float,
        flare: float = 0.0,
    ) -> None:
        oval = [(math.cos(a), math.sin(a)) for a in (math.tau * i / 8 for i in range(8))]
        for k in range(n):
            a = math.radians(turn + 360.0 * k / n)
            along, across = (
                Vector((math.cos(a), 0, math.sin(a))),
                Vector((-math.sin(a), 0, math.cos(a))),
            )
            if ferrule:
                middle, (thick, thin) = Vector((x, y, r)), (d / 2 for d in size)
                bar = [(low, thick), (high - 0.04, thin), (high - 0.038, 0.8 * ferrule)]
                bar += [(high - 0.02, 0.8 * ferrule), (high - 0.018, ferrule), (high, ferrule)]
                self.turned(middle, middle + along, bar, paint, 10, caps=False)
                continue
            rings = []
            stages = [(low, size[0], 0.075), (high, size[1], 0.05)]
            if flare:
                near, far = low + 0.9 * flare, high - 0.9 * flare
                stages = [(low, size[0] + flare, 0.08), (near, size[0], 0.075)]
                stages += [(far, size[1], 0.055), (high, size[1] + flare, 0.06)]
            for reach, wide, deep in stages:
                foot = Vector((x, y, r)) + along * reach
                rings.append(
                    [foot + across * c * wide / 2 + Vector((0, d * deep / 2, 0)) for c, d in oval]
                )
            self.loft(rings, paint, caps=False)

    def _weight(
        self,
        x: float,
        r: float,
        reach: float,
        turn: float,
        wide: float,
        deep: float,
        y0: float,
        y1: float,
        paint: Paint,
    ) -> None:
        """A crescent inside the rim, across from the crank."""
        outer = arc(x, r, reach, turn - wide / 2, turn + wide / 2, 16)
        inner = []
        for i in range(17):
            share = 2 * i / 16 - 1
            a = math.radians(turn - share * wide / 2)
            near = reach - deep * (1 - share**2)
            inner.append((x + near * math.cos(a), r + near * math.sin(a)))
        self.sheet("side", outer + inner[1:-1], (y0, y1), paint)

    def rod(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        y: float,
        paint: Paint = STEEL,
        ends: tuple[float, float] = (0.085, 0.085),
        width: float = 0.08,
        thick: float = 0.05,
        flute: bool = False,
    ) -> None:
        """A coupling or connecting rod between two pins (x, z), its inner face y metres out to the side y points.

        `ends` are its bosses' radii. A fluted one is milled out along its outer face.
        """
        s = 1 if y > 0 else -1
        start, end = Vector(a), Vector(b)
        along = (end - start).normalized()
        across = Vector((-along.y, along.x))
        reach = (end - start).length
        shape: Outline = []
        for at, r, turn in ((0.0, ends[0], 0.0), (reach, ends[1], 180.0)):
            lean = math.degrees(math.asin(min(0.99, width / 2 / r)))
            shape += arc(at, 0.0, r, turn + lean, turn + 360.0 - lean, 18)

        def lay(points: Outline) -> Outline:
            return [tuple(start + along * u + across * v) for u, v in points]

        slot = rect(
            ends[0] * 1.25, reach - ends[1] * 1.25, -0.28 * width, 0.28 * width, 0.27 * width, 4
        )
        if flute:
            self.sheet("side", lay(shape), (y, y + s * (thick - 0.015)), paint)
            self.sheet(
                "side", lay(shape), (y + s * (thick - 0.015), y + s * thick), paint, [lay(slot)]
            )
        else:
            self.sheet("side", lay(shape), (y, y + s * thick), paint)
        for at in (start, end):
            foot = (at.x, y + s * thick, at.y)
            self.turned(
                foot,
                (at.x, y + s * 9, at.y),
                [(0.0, 0.05), (0.012, 0.05), (0.018, 0.043)],
                paint,
                20,
            )
            self.bolts([(at.x, y + s * (thick + 0.018), at.y)], (0, s, 0), paint, 0.024)

    def strap_rod(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        y: float,
        paint: Paint = STEEL,
        belly: float = 0.036,
        end: tuple[float, float, float] = (0.17, 0.112, 0.07),
        nut: Paint = IRON,
        cap: Paint = BRASS,
    ) -> None:
        """A coupling rod of the first years between two pins (x, z), its inner face y metres out to the side y points.

        It is round and fullest in its middle, with a square strap at each end, `end` its length, height and thickness,
        tightened by a cotter, and an oil cup standing on it.
        """
        s = 1 if y > 0 else -1
        a, b = sorted((a, b))
        start = Vector((a[0], 0.0, a[1]))
        way = Vector((b[0] - a[0], 0.0, b[1] - a[1]))
        reach = way.length
        long, high, thick = end
        lean = math.degrees(math.atan2(-way.z, way.x))
        with self.moved(start.x, 0.0, start.z, lean, "Y"):
            middle = y + s * thick / 2
            for at, out in ((0.0, -1), (reach, 1)):
                u0, u1 = at + out * 0.42 * long, at - out * 0.28 * long
                neck = at - out * 0.62 * long
                strap = [
                    (u0, 0.36 * high),
                    (u0 - out * 0.12 * high, 0.5 * high),
                    (u1, 0.5 * high),
                    (neck, 0.3 * high),
                    (neck, -0.3 * high),
                    (u1, -0.5 * high),
                    (u0 - out * 0.12 * high, -0.5 * high),
                    (u0, -0.36 * high),
                ]
                self.sheet("side", strap, (y, y + s * thick), paint, bevel=0.008)
                face = y + s * thick
                self.box(
                    (at - 0.036, at + 0.036), (face, face + s * 0.026), (-0.036, 0.036), nut, 0.006
                )
                self.turned(
                    (at, face + s * 0.024, 0), (at, s * 9, 0), [(0.0, 0.026), (0.014, 0.024)], nut
                )
                with self.fine():
                    key = at - out * 0.2 * long
                    self.box(
                        (key - 0.008, key + 0.008),
                        (middle - 0.018, middle + 0.018),
                        (-0.5 * high - 0.05, 0.5 * high + 0.045),
                        nut,
                        0.003,
                    )
                    self.ball((at - out * 0.3 * long, face, 0.0), 0.011, nut, 8)
                    self.turned(
                        (at, middle, 0.48 * high),
                        (at, middle, 9),
                        [(0.0, 0.026), (0.062, 0.024), (0.064, 0.021)],
                        paint,
                        14,
                    )
                    self.turned(
                        (at, middle, 0.48 * high + 0.064),
                        (at, middle, 9),
                        [(0.0, 0.025), (0.014, 0.025), (0.018, 0.018), (0.026, 0.012), (0.028, 0)],
                        cap,
                        14,
                    )
            run = [i / 12 for i in range(13)]
            shank = reach - 1.2 * long
            profile = [
                (0.6 * long + shank * t, 0.68 * belly + 0.32 * belly * math.sin(math.pi * t))
                for t in run
            ]
            self.turned((0, middle, 0), (1, middle, 0), profile, paint, 16)

    def cylinder(
        self,
        x: tuple[float, float],
        y: float,
        z: float,
        r: float,
        paint: Paint,
        cover: Paint = STEEL,
        studs: int = 12,
    ) -> None:
        """A steam cylinder lying along the engine: a clad barrel, a flange at each end and the front's domed cover."""
        back, front = sorted(x)
        long = front - back
        barrel = [
            (0.0, r + 0.03),
            (0.035, r + 0.03),
            (0.04, r),
            (long - 0.04, r),
            (long - 0.035, r + 0.03),
            (long, r + 0.03),
        ]
        self.turned((back, y, z), (front, y, z), barrel, paint, 32)
        dome = [
            (0.0, r + 0.022),
            (0.02, r + 0.02),
            (0.028, 0.72 * r),
            (0.055, 0.6 * r),
            (0.066, 0.25 * r),
            (0.068, 0.0),
        ]
        self.turned((front, y, z), (front + 1, y, z), dome, cover, 32)
        self.turned(
            (back, y, z),
            (back - 1, y, z),
            [(0.0, 0.6 * r), (0.05, 0.5 * r), (0.09, 0.32 * r)],
            cover,
            24,
        )
        self.bolts(
            around((front + 0.02, y, z), (1, 0, 0), 0.86 * r + 0.01, studs), (1, 0, 0), cover, 0.013
        )
        self.bolts(
            around((back, y, z), (-1, 0, 0), 0.86 * r + 0.01, studs), (-1, 0, 0), cover, 0.013
        )

    def spring(
        self,
        x: float,
        y: float,
        z: float,
        length: float,
        paint: Paint = IRON,
        leaves: int = 7,
        camber: float = 0.07,
        width: float = 0.08,
        leaf: float = 0.012,
    ) -> None:
        """A leaf spring along the train, the ends of its longest leaf at z and its middle `camber` lower.

        A camber below nothing makes it stand upside down, its middle higher, as over an engine's axlebox. The leaves lie
        close, every other one darker: a gap between them would be too thin to draw and flicker.
        """
        s = 1 if camber > 0 else -1
        for k in range(leaves):
            half = length / 2 * (1 - 0.8 * k / leaves)
            line = []
            for i in range(9):
                u = -half + 2 * half * i / 8
                line.append(
                    (x + u, y, z - camber * (1 - (2 * u / length) ** 2) - s * (k + 0.5) * leaf)
                )
            self.bar(line, width, leaf, paint.shaded(0.78 if k % 2 else 1.1))
        middle = z - camber
        self.box(
            (x - 0.05, x + 0.05),
            (y - width / 2 - 0.012, y + width / 2 + 0.012),
            (middle + s * 0.012, middle - s * (leaves * leaf + 0.012)),
            paint,
            0.005,
        )

    # Ends, rails and fittings

    def buffer(
        self,
        x: float,
        y: float,
        z: float,
        way: int,
        housing: Paint = IRON,
        reach: float = 0.45,
        head: float = 0.17,
        steel: Paint = STEEL,
    ) -> None:
        """A sprung buffer on a beam whose face stands at x, forward (way 1) or back (-1), reaching out to its head."""
        self.box((x, x + way * 0.025), (y - 0.16, y + 0.16), (z - 0.16, z + 0.16), housing, 0.006)
        self.bolts(
            [(x + way * 0.025, y + a, z + b) for a in (-0.12, 0.12) for b in (-0.12, 0.12)],
            (way, 0, 0),
            housing,
        )
        foot, ahead = (x + way * 0.02, y, z), (x + way * 9, y, z)
        stock = 0.55 * reach
        self.turned(
            foot,
            ahead,
            [
                (0.0, 0.125),
                (0.02, 0.11),
                (stock - 0.03, 0.085),
                (stock - 0.02, 0.095),
                (stock, 0.095),
            ],
            housing,
            24,
        )
        self.turned(foot, ahead, [(stock, 0.052), (reach - 0.07, 0.052)], steel, 20, caps=False)
        plate = [
            (reach - 0.09, 0.06),
            (reach - 0.06, head),
            (reach - 0.045, head),
            (reach - 0.032, 0.72 * head),
            (reach - 0.02, 0.0),
        ]
        self.turned(foot, ahead, plate, steel, 32)

    def leather_buffer(
        self,
        x: float,
        y: float,
        z: float,
        way: int,
        reach: float = 0.4,
        r: float = 0.158,
        leather: Paint = LEATHER,
        iron: Paint = BLACK,
    ) -> None:
        """A buffer of the first railways on a beam or a block whose face stands at x, forward (way 1) or back (-1).

        An iron stock and, between two iron hoops, a cushion of horsehair sewn into leather: three thin straps with
        their buckles on top, laced along its outer side, its face worn pale in the middle.
        """
        foot, ahead = Vector((x, y, z)), Vector((x + way * 9, y, z))
        out, s = Vector((way, 0, 0)), 1 if y > 0 else -1
        stock, face = 0.22 * reach, reach - 0.05
        body = [(0.0, 0.86 * r), (0.012, 0.86 * r), (0.016, 0.79 * r), (stock, 0.76 * r)]
        self.turned(foot, ahead, body, iron, 28, caps=False)
        hoop = [
            (0.0, 0.7 * r),
            (0.0, 1.05 * r),
            (0.006, 1.08 * r),
            (0.024, 1.08 * r),
            (0.03, 1.0 * r),
        ]
        self.turned(foot + out * stock, ahead, hoop, iron, 36, caps=False)
        start, long = stock + 0.028, face - stock - 0.028

        def bulge(share: float) -> float:
            return r * (0.955 + 0.045 * math.sin(math.pi * share) ** 0.7)

        with self.tinted(patches(0.12, 0.16, 7 * x + y)):
            cushion = [(start + long * i / 8, bulge(i / 8)) for i in range(9)]
            self.turned(foot, ahead, cushion, leather, 36, caps=False)
        disc = [
            (face - 0.002, r),
            (face, 1.1 * r),
            (face + 0.008, 1.13 * r),
            (face + 0.034, 1.13 * r),
        ]
        disc += [(face + 0.044, 1.09 * r), (face + 0.05, 1.0 * r), (face + 0.05, 0.62 * r)]
        self.turned(foot, ahead, disc, iron, 36, caps=False)
        head = foot + out * (face + 0.05)
        smudge = patches(0.4 * r, 0.35, 3 * x + y)

        def worn(p: Vector) -> float:
            return 1.0 + 1.9 * smudge(p) * max(0.0, 1.0 - (p - head).length / (0.62 * r)) ** 0.6

        with self.tinted(worn):
            rings = [0.0, 0.16 * r, 0.32 * r, 0.47 * r, 0.62 * r]
            self.turned(head, ahead, [(0.0, wide) for wide in rings[::-1]], iron, 36, caps=False)
        dark = leather.shaded(0.32).as_("matte")
        with self.fine():
            self.turned(
                head, ahead, [(0.002, 0.014), (0.003, 0.0)], Paint((14, 14, 15), "matte"), 10
            )
            for share in (0.1, 0.5, 0.9):
                at, near = start + long * share, bulge(share)
                band = [(at - 0.006, near), (at - 0.004, near + 0.004)]
                band += [(at + 0.004, near + 0.004), (at + 0.006, near)]
                self.turned(foot, ahead, band, dark, 36, caps=False)
                with self.moved(x + way * at, y, z, -28.0 * s, "X"):
                    self.box((-0.011, 0.011), (-0.014, 0.014), (near, near + 0.011), iron, 0.003)
                    tail = [
                        (0.003 * way, 0.012 * s, near + 0.006),
                        (0.014 * way, 0.05 * s, near + 0.002),
                    ]
                    self.bar([*tail, (0.02 * way, 0.075 * s, near + 0.004)], 0.008, 0.003, dark)
            for run in ((0.16, 0.45), (0.55, 0.84)):
                a, b = (start + long * share for share in run)
                near = bulge(0.5) - 0.004
                self.box(
                    (x + way * a, x + way * b),
                    (y + s * near, y + s * (near + 0.006)),
                    (z + 0.026, z + 0.032),
                    dark,
                )
                for p in spaced((a, 0), (b, 0), 0.026):
                    lean = 0.012 * way
                    self.pipe(
                        [
                            (x + way * p.x - lean, y + s * (near + 0.004), z + 0.002),
                            (x + way * p.x + lean, y + s * (near + 0.004), z + 0.056),
                        ],
                        0.0022,
                        dark,
                        5,
                    )
            pin = Vector((x + way * 0.05, y + s * 0.78 * r, z + 0.02))
            self.bolts([pin], (0, s, 0), iron, 0.012)

    def coil(
        self, a: Point, b: Point, r: float, turns: int, wire: float, paint: Paint = IRON
    ) -> None:
        """A coil spring from a to b, `r` from its middle to the middle of its wire."""
        foot, axis = Vector(a), Vector(b) - Vector(a)
        first, second = _across(axis.normalized())
        n = 14 * turns
        line = []
        for i in range(n + 1):
            turn = math.tau * i / 14
            line.append(
                foot + axis * i / n + (first * math.cos(turn) + second * math.sin(turn)) * r
            )
        self.pipe(line, wire, paint, 6, 0.0)

    def hook(self, x: float, z: float, way: int, paint: Paint = IRON, square: bool = True) -> None:
        """A drawhook out of a beam's plate at x, square or, as on the first engines, round."""
        if square:
            self.box((x, x + way * 0.02), (-0.11, 0.11), (z - 0.11, z + 0.11), paint, 0.005)
        else:
            plate = [(0.0, 0.11), (0.014, 0.11), (0.02, 0.102)]
            self.turned((x, 0, z), (x + way * 9, 0, z), plate, paint, 28)
        self.bolts(
            [(x + way * 0.02, a, z + b) for a in (-0.08, 0.08) for b in (-0.08, 0.08)],
            (way, 0, 0),
            paint,
            0.014,
        )
        shape = [
            (0.0, -0.035),
            (0.13, -0.035),
            (0.2, -0.075),
            (0.27, -0.045),
            (0.285, 0.02),
            (0.25, 0.075),
            (0.215, 0.07),
        ]
        shape += [(0.235, 0.015), (0.205, -0.015), (0.16, 0.0), (0.13, 0.035), (0.0, 0.035)]
        self.sheet(
            "side",
            [(x + way * u, z + v) for u, v in rounded(shape, 0.018, 3)],
            (-0.022, 0.022),
            paint,
        )

    def links(
        self,
        points: Sequence[Point],
        paint: Paint = IRON,
        length: float = 0.13,
        r: float = 0.011,
        plain: bool | None = None,
    ) -> None:
        """A chain hanging through some points, link by link, each a quarter of a turn from the last. `plain` links are square
        bars with fewer bends, as thin ones are anyway."""
        spots = [Vector(p) for p in points]
        runs = [(a, b, (b - a).length) for a, b in pairwise(spots)]
        whole = sum(run for *_, run in runs)
        n = max(1, round(whole / (length - 3 * r)))

        def at(along: float) -> Vector:
            for a, b, run in runs:
                if along <= run:
                    return a.lerp(b, along / run)
                along -= run
            return spots[-1]

        with self.fine():
            for k in range(n):
                a, b = at(whole * k / n), at(whole * (k + 1) / n)
                way = (b - a).normalized()
                first, second = _across(way)
                side = first if k % 2 else second
                middle, half, wide = (a + b) / 2, length / 2 - r, 2.2 * r
                oval = [(-half, -wide), (half, -wide), (half, wide), (-half, wide)]
                thin = r < 0.006 if plain is None else plain
                line = rounded(oval, wide, 1 if thin else 3)
                self.pipe(
                    [middle + way * u + side * v for u, v in line],
                    *(r, paint, 4 if thin else 6, 0.0),
                    closed=True,
                )

    def handrail(
        self,
        points: Sequence[Point],
        posts: Sequence[tuple[Point, Point]],
        paint: Paint = STEEL,
        r: float = 0.016,
    ) -> None:
        """A rail through some points on turned posts, each from its foot on the engine to where it meets the rail."""
        self.pipe(points, r, paint, 10, 0.06)
        with self.fine():
            for foot, head in posts:
                reach = (Vector(head) - Vector(foot)).length
                post = [
                    (0.0, 0.024),
                    (0.01, 0.022),
                    (0.02, 0.011),
                    (reach - 0.03, 0.01),
                    (reach - 0.014, 0.022),
                ]
                self.turned(
                    foot,
                    head,
                    [*post, (reach, 0.026), (reach + 0.014, 0.022), (reach + 0.026, 0.0)],
                    paint,
                    10,
                )

    def gauge(
        self, at: Point, way: Point, r: float = 0.075, case: Paint = BRASS, hand: float = 40.0
    ) -> None:
        """A steam gauge: a brass case, a white dial and its hand."""
        out = Vector(way).normalized()
        with self.fine():
            self.turned(
                at,
                Vector(at) + out,
                [(0.0, r * 0.9), (0.03, r), (0.05, r), (0.055, 0.86 * r)],
                case,
                24,
            )
            face = Vector(at) + out * 0.056
            self.turned(face, face + out, [(0.0, 0.84 * r), (0.001, 0.84 * r)], WHITE, 24)
            tip = around(face + out * 0.003, out, 0.7 * r, 1, hand)[0]
            self.tube(face + out * 0.003, tip, 0.004, BLACK, 4)

    def lamp(
        self, x: float, y: float, z: float, way: int, paint: Paint = BLACK, lens: Paint = WHITE
    ) -> None:
        """An oil lamp on its iron, its foot at z, looking forward (way 1) or back (-1)."""
        self.box((x - 0.075, x + 0.075), (y - 0.075, y + 0.075), (z + 0.02, z + 0.22), paint, 0.012)
        self.turned(
            (x, y, z + 0.215),
            (x, y, 9),
            [
                (0.0, 0.07),
                (0.03, 0.055),
                (0.035, 0.035),
                (0.075, 0.035),
                (0.08, 0.05),
                (0.095, 0.02),
            ],
            paint,
            16,
        )
        front, ahead = (x + way * 0.07, y, z + 0.12), (x + way * 9, y, z + 0.12)
        self.turned(front, ahead, [(0.0, 0.062), (0.03, 0.062), (0.035, 0.052)], BRASS, 20)
        self.turned(
            front, ahead, [(0.036, 0.05), (0.046, 0.03), (0.05, 0.0)], lens.as_("glass"), 20
        )
        with self.fine():
            self.pipe(
                [
                    (x, y - 0.08, z + 0.2),
                    (x, y - 0.08, z + 0.36),
                    (x, y + 0.08, z + 0.36),
                    (x, y + 0.08, z + 0.2),
                ],
                0.006,
                paint,
                6,
            )
            self.box(
                (x - way * 0.09, x - way * 0.075), (y - 0.02, y + 0.02), (z - 0.06, z + 0.16), IRON
            )

    # Wood, coal and loads

    def timber(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        paint: Paint = OAK,
        chamfer: float = 0.006,
        strength: float = 0.25,
        seed: float = 0.0,
        step: float = 0.16,
    ) -> None:
        """A beam of sawn wood, its grain along the longest of its ways: solebars, headstocks, footboards, posts."""
        ends = [tuple(sorted(e)) for e in (x, y, z)]
        along = max(range(3), key=lambda i: ends[i][1] - ends[i][0])
        a, b = (along + 1) % 3, (along + 2) % 3
        start, end = ends[along]
        n = max(1, round((end - start) / step))
        c = chamfer
        (a0, a1), (b0, b1) = ends[a], ends[b]
        ring = [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c)]
        ring += [(a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]
        middle = Vector(((a0 + a1) / 2, (b0 + b1) / 2))

        def at(run: float, p: tuple[float, float], by: float = 0.0) -> Vector:
            out = Vector((0, 0, 0))
            drawn = Vector(p) + (middle - Vector(p)).normalized() * by
            out[along], out[a], out[b] = run, drawn.x, drawn.y
            return out

        way = Vector((0, 0, 0))
        way[along] = 1.0
        runs = [(start, 1.4 * c), (start + c, 0.0)]
        runs += [(start + (end - start) * i / n, 0.0) for i in range(1, n)]
        runs += [(end - c, 0.0), (end, 1.4 * c)]
        with self.tinted(grain(way, strength, seed)):
            for (u, by), (v, on) in pairwise(runs):
                for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
                    corners = [at(u, p, by), at(v, p, on), at(v, q, on), at(u, q, by)]
                    self.face(corners, paint, sum(corners, Vector()) / 4 - at((u + v) / 2, middle))
            for run, facing in ((start, -way), (end, way)):
                self.face([at(run, p, 1.4 * c) for p in ring], paint.shaded(0.8), facing)

    def boards(
        self,
        plane: str,
        u: tuple[float, float],
        v: tuple[float, float],
        across: tuple[float, float],
        n: int,
        paint: Paint = OAK,
        upright: bool = False,
        seed: int = 1,
        spread: float = 0.08,
        groove: float = 0.006,
        plain: bool = False,
    ) -> None:
        """A floor, a wagon's side or a cab's wall of n boards, each a little off its neighbours' colour.

        They run along u and lie one above another in v, or the other way round when upright. If `plain`, they are one
        board from afar, where the gaps between them would break into dots.
        """
        rng = random.Random(seed)
        place = PLANES[plane]
        if plain:
            sunk = groove + 0.0005
            ends = zip(*(place(u[i], v[i], across[i]) for i in (0, 1)), strict=True)
            self.box(*((min(e) + sunk, max(e) - sunk) for e in ends), paint)
            with self.fine():
                self.boards(plane, u, v, across, n, paint, upright, seed, spread, groove)
            return
        low, high = u if upright else v
        for k in range(n):
            a, b = low + (high - low) * k / n, low + (high - low) * (k + 1) / n
            us, vs = ((a, b), v) if upright else (u, (a, b))
            p, q = place(us[0], vs[0], across[0]), place(us[1], vs[1], across[1])
            board = paint.varied(rng, spread)
            self.box((p.x, q.x), (p.y, q.y), (p.z, q.z), board, groove, board.shaded(0.4))

    def coal(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        top: Callable[[float, float], float],
        seed: int = 1,
        lump: tuple[float, float] = (0.09, 0.2),
        paint: Paint = COAL,
        spread: float = 0.8,
        loose: float = 1.0,
    ) -> None:
        """A heap of lumps over a floor of the same black, `top` giving its height at (x, y).

        Each lump lies anywhere in a cell of its own, `spread` of a middling lump across, and the nearer its middle the
        smaller `loose`: closer and evener lumps bare less of the floor. The sides of a lump that lie wholly under the
        floor are left out.
        """
        rng = random.Random(seed)
        step = sum(lump) / 2 * spread
        nx, ny = max(2, round((x[1] - x[0]) / step)), max(2, round((y[1] - y[0]) / step))

        def spot(i: float, j: float) -> tuple[float, float]:
            return x[0] + (x[1] - x[0]) * i / nx, y[0] + (y[1] - y[0]) * j / ny

        ground = [
            [Vector((*spot(i, j), top(*spot(i, j)) - lump[0] / 2)) for j in range(ny + 1)]
            for i in range(nx + 1)
        ]
        for i in range(nx):
            for j in range(ny):
                self.face(
                    [ground[i][j], ground[i + 1][j], ground[i + 1][j + 1], ground[i][j + 1]],
                    paint.shaded(0.7),
                    (0, 0, 1),
                )
                cx, cy = spot(*(n + 0.5 + loose * (rng.random() - 0.5) for n in (i, j)))
                start = len(self.faces)
                self.lump(
                    (cx, cy, top(cx, cy)), rng.uniform(*lump) / 2, paint.varied(rng, 0.3), rng
                )
                self.faces[start:] = [
                    face
                    for face in self.faces[start:]
                    if any(p.z > top(p.x, p.y) - lump[0] / 2 - 0.005 for p in face[0])
                ]

    def lump(self, at: Point, r: float, paint: Paint, rng: random.Random) -> None:
        """A broken stone or a piece of coal: twenty flat sides, no two pieces alike."""
        turn = Matrix.Rotation(
            rng.uniform(0, math.tau), 3, Vector([rng.uniform(-1, 1) for _ in range(3)]).normalized()
        )
        squash = Vector([rng.uniform(0.75, 1.2) for _ in range(3)])
        points = [
            turn @ (tip.normalized() * rng.uniform(0.8, 1.15) * r * squash) + Vector(at)
            for tip in TIPS
        ]
        for i, j, k in TWENTY:
            corners = [points[i], points[j], points[k]]
            self.face(corners, paint, sum(corners, Vector()) / 3 - Vector(at))

    def billet(
        self,
        a: Point,
        b: Point,
        r: float,
        rng: random.Random,
        wood: Paint = BILLET,
        bark: Paint = BARK,
    ) -> None:
        """A length of split firewood from a to b, about r to each side: a wedge of a trunk with bark on its back, torn along
        its grain where it was split and sawn at its ends, or now and then a slab from inside with no bark. No two alike."""
        start, end = Vector(a), Vector(b)
        way = (end - start).normalized()
        first, second = _across(way)
        roll = rng.uniform(0, math.tau)
        if rng.random() < 0.3:
            wide, high = rng.uniform(0.95, 1.15) * r, rng.uniform(0.6, 0.8) * r
            corners = [(-wide, -high), (wide, -high), (wide, high), (-wide, high)]
            corners = [(u * rng.uniform(0.85, 1.1), v * rng.uniform(0.85, 1.1)) for u, v in corners]
            split = [True] * 4
        else:
            trunk, half = 1.45 * r, rng.uniform(0.7, 1.05)
            turns = [half * (i / 1.5 - 1) for i in range(4)]
            corners = [(trunk * (math.cos(c) - 0.6), trunk * math.sin(c)) for c in turns]
            corners.append((rng.uniform(-0.75, -0.5) * trunk, rng.uniform(-0.15, 0.15) * trunk))
            split = [False, False, False, True, True]
        ring: list[tuple[Vector, Paint]] = []
        for i, p in enumerate(corners):
            here, there = Vector(p), Vector(corners[(i + 1) % len(corners)])
            out = Vector(((there - here).y, -(there - here).x)).normalized()
            for k in range(3 if split[i] else 1):
                tear = out * rng.uniform(-0.13, 0.08) * r if k else Vector((0, 0))
                tone = rng.uniform(0.8, 1.12) if split[i] else rng.uniform(0.85, 1.1)
                paint = (wood if split[i] else bark).shaded(tone)
                ring.append((here.lerp(there, k / 3) + tear, paint))
        runs = [0.0, rng.uniform(0.25, 0.4), rng.uniform(0.6, 0.75), 1.0]
        rows, bow = [], Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1))) * r
        for run in runs:
            swell, turn = rng.uniform(0.92, 1.06), roll + rng.uniform(-0.07, 0.07)
            row = []
            for p, _ in ring:
                q = (
                    p * swell
                    + bow * math.sin(math.pi * run)
                    + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))) * r
                )
                u, v = (
                    q.x * math.cos(turn) - q.y * math.sin(turn),
                    q.x * math.sin(turn) + q.y * math.cos(turn),
                )
                skew = way * rng.uniform(-0.05, 0.05) * r if run in (0.0, 1.0) else Vector()
                row.append(start.lerp(end, run) + first * u + second * v + skew)
            rows.append(row)
        with self.tinted(grain(way, 0.3, rng.uniform(0, 50))):
            for one, two in pairwise(rows):
                middle = (sum(one, Vector()) + sum(two, Vector())) / (2 * len(ring))
                for i, (_, paint) in enumerate(ring):
                    j = (i + 1) % len(ring)
                    skin = [one[i], one[j], two[j], two[i]]
                    self.face(skin, paint, sum(skin, Vector()) / 4 - middle)
        sawn = wood.towards(WHITE, 0.16).shaded(rng.uniform(0.9, 1.08))
        self.face(rows[0], sawn, -way)
        self.face(rows[-1], sawn, way)

    def grime(
        self, dust: float = 0.3, up_to: float = 1.1, soot: float = 0.0, chimney: float | None = None
    ) -> None:
        """Weathers the whole model as it is saved: road dust from the rails up, soot on what faces up near the chimney."""

        def dirty(p: Vector, way: Vector, colour: tuple[float, ...]) -> tuple[float, ...]:
            patch = 1.0 + 0.2 * noise.noise(p * 3.1)
            low = dust * patch * max(0.0, 1.0 - p.z / up_to)
            high = 0.0
            if chimney is not None:
                high = soot * patch * max(0.0, way.z) * math.exp(-(((p.x - chimney) / 2.5) ** 2))
            colour = tuple(c + (d - c) * low for c, d in zip(colour, DUST, strict=True))
            return tuple(c + (d - c) * high for c, d in zip(colour, SOOT, strict=True))

        self._grime = dirty

    def drop_hidden(self, low: float = 5.0) -> None:
        """Leaves out every face nobody can see who looks from at least `low` degrees above the ground: the feet of bolts,
        the backs of plates, what a trunk stands on. That is a fifth of a model or more, and it looks the same without it.
        Call it last before `save`.

        What is behind a window is seen through it, and what is in `body` has to be hidden by `body` alone, as `fine` goes
        away from afar.
        """
        lookouts = _lookouts(low)
        trees = {}
        for fine in (False, True):
            points, polys = [], []
            for corners, paint, is_fine in self.faces:
                if paint.finish not in SEE_THROUGH and (fine or not is_fine):
                    polys.append(range(len(points), len(points) + len(corners)))
                    points += corners
            trees[fine] = BVHTree.FromPolygons(points, polys)
        self.faces = [f for f in self.faces if _in_sight(f[0], trees[f[2]], lookouts)]

    def save(self, name: str) -> None:
        """Writes the model as `NAME.glb` and says how big it came out."""
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        counts = []
        for part, fine in (("body", False), ("fine", True)):
            faces = [face for face in self.faces if face[2] is fine]
            if faces:
                counts.append(f"{part} {sum(len(f[0]) - 2 for f in faces):,}")
                self._mesh(part, faces)
        points = [p for corners, *_ in self.faces for p in corners]
        low = [min(p[i] for p in points) for i in range(3)]
        high = [max(p[i] for p in points) for i in range(3)]
        bpy.ops.object.select_all(action="SELECT")
        OUT.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(OUT / f"{name}.glb"),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
        )
        _hang(OUT / f"{name}.glb")
        size = " x ".join(f"{b - a:.2f}" for a, b in zip(low, high, strict=True))
        print(
            f"KIT {name}: {size} m, x {low[0]:.2f} to {high[0]:.2f}, triangles {', '.join(counts)}"
        )

    def shown(self, corners: list[Vector], paint: Paint) -> list[tuple[float, ...]]:
        """The colour of a face at each of its corners as it is seen: worn, tinted and dirty."""
        way = normal(corners)
        tinted = paint.tints or [1.0] * len(corners)
        bared = paint.bare or [0.0] * len(corners)
        out = []
        for p, tint, bare in zip(corners, tinted, bared, strict=True):
            rgb = paint.rgb
            if paint.under and bare:
                rgb = tuple(c + (d - c) * bare for c, d in zip(rgb, paint.under, strict=True))
            rgb = tuple(c * tint for c in rgb)
            out.append(self._grime(p, way, rgb) if self._grime else rgb)
        return out

    def _told(self, corners: list[Vector], paint: Paint) -> list[float]:
        """What a model keeps of a face's colour at each of its corners, four numbers a corner: the colour itself."""
        return [c for rgb in self.shown(corners, paint) for c in (*(_linear(c) for c in rgb), 1.0)]

    def _mesh(self, name: str, faces: list[tuple[list[Vector], Paint, bool]]) -> None:
        finishes = sorted({paint.finish for _, paint, _ in faces})
        mesh = bpy.data.meshes.new(name)
        points, polys, tints = [], [], []
        for corners, paint, _ in faces:
            polys.append(range(len(points), len(points) + len(corners)))
            points += corners
            tints += self._told(corners, paint)
        mesh.from_pydata(points, [], polys)
        for finish in finishes:
            mesh.materials.append(_material(finish))
        mesh.polygons.foreach_set(
            "material_index", [finishes.index(paint.finish) for _, paint, _ in faces]
        )
        mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER").data.foreach_set("color", tints)
        if any(paint.spots for _, paint, _ in faces):
            lies = [
                c
                for corners, paint, _ in faces
                for spot in (paint.spots or [(0.0, 0.0)] * len(corners))
                for c in spot
            ]
            mesh.uv_layers.new(name="Picture").data.foreach_set("uv", lies)
        mesh.attributes.new("soft", "INT", "FACE").data.foreach_set(
            "value", [int(paint.soft) for _, paint, _ in faces]
        )
        joined = bmesh.new()
        joined.from_mesh(mesh)
        bmesh.ops.remove_doubles(joined, verts=joined.verts, dist=0.0002)
        soft = joined.faces.layers.int["soft"]
        joined.edges.index_update()
        rounded_off = [
            edge.index
            for edge in joined.edges
            if len(edge.link_faces) == 2
            and all(face[soft] for face in edge.link_faces)
            and edge.calc_face_angle(math.pi) < math.radians(80)
        ]
        joined.to_mesh(mesh)
        joined.free()
        mesh.attributes.remove(mesh.attributes["soft"])
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(35))
        for edge in rounded_off:
            mesh.edges[edge].use_edge_sharp = False
        bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def _lookouts(low: float) -> list[Vector]:
    """The ways a model is looked at from: all round it, from `low` degrees above the ground to straight above."""
    out = []
    for share, n in ((0, 20), (0.18, 20), (0.36, 20), (0.56, 14), (0.78, 8), (1, 1)):
        rise = math.radians(low + (90.0 - low) * share)
        for i in range(n):
            turn = math.tau * (i + 0.31) / n
            flat = Vector((math.cos(turn), math.sin(turn), 0)) * math.cos(rise)
            out.append(flat + Vector((0, 0, math.sin(rise))))
    return out


def _in_sight(corners: list[Vector], tree: BVHTree, lookouts: list[Vector]) -> bool:
    """Whether something of a face, from either side, is open to any lookout. It is tried along its edges and between them
    and its middle, at most 5 cm apart."""
    way = normal(corners)
    middle = sum(corners, Vector()) / len(corners)
    inside = [p + (middle - p) * min(0.3, 0.002 / max(1e-6, (middle - p).length)) for p in corners]
    spots = [middle]
    for p, q in zip(inside, inside[1:] + inside[:1], strict=True):
        n = min(12, max(1, math.ceil((q - p).length / 0.05)))
        for at in (p + (q - p) * i / n for i in range(n)):
            spots += [at, (at + middle) / 2] if (at - middle).length > 0.06 else [at]
    front = sorted((w for w in lookouts if w.dot(way) > 0.02), key=lambda w: -w.dot(way))
    back = [w for w in lookouts[::3] if w.dot(way) < -0.02]
    return any(
        tree.ray_cast(spot + way * lift, w)[0] is None
        for spot in spots
        for ways, lift in ((front, 0.0003), (back, -0.0003))
        for w in ways
    )


def _hull(a: tuple[float, float], ra: float, b: tuple[float, float], rb: float) -> Outline:
    """The outline round two circles, as a crank's web has."""
    along = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    lean = math.degrees(math.acos((ra - rb) / math.dist(a, b)))
    return arc(*a, ra, along + lean, along + 360.0 - lean, 20) + arc(
        *b, rb, along - lean, along + lean, 12
    )


def _linear(c: float) -> float:
    c = min(255.0, c) / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _material(finish: str) -> bpy.types.Material:
    """A finish painted by the mesh's own colours."""
    name = f"train_{finish}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    surface = nodes["Principled BSDF"]
    colour = nodes.new("ShaderNodeVertexColor")
    colour.layer_name = "Color"
    material.node_tree.links.new(colour.outputs["Color"], surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value, surface.inputs["Metallic"].default_value = (
        PICTURED if finish.startswith(PICTURE) else FINISHES[finish]
    )
    surface.inputs["Alpha"].default_value = SEE_THROUGH.get(finish, 1.0)
    return material


def _hang(path: Path) -> None:
    """Names in a written model the picture of each of its finishes that has one. A picture stays a file of its own, which
    the exporter can't leave it."""
    data = path.read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    told, rest = json.loads(data[20 : 20 + long]), data[20 + long :]
    pictured = [m for m in told.get("materials", []) if m["name"].startswith(f"train_{PICTURE}")]
    if not pictured:
        return
    told["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    told["images"] = [
        {"uri": f"{PICTURES}{m['name'].removeprefix(f'train_{PICTURE}')}.webp"} for m in pictured
    ]
    told["textures"] = [{"sampler": 0, "source": i} for i in range(len(pictured))]
    for i, material in enumerate(pictured):
        material.setdefault("pbrMetallicRoughness", {})["baseColorTexture"] = {"index": i}
    text = json.dumps(told, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    head = struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest))
    path.write_bytes(head + struct.pack("<I4s", len(text), b"JSON") + text + rest)


def _glyphs(
    words: str, font: str, bold: float, curves: int
) -> tuple[list[list[Vector]], float, float, float]:
    """The flat faces of some words set one unit big, where they begin and end, and how tall its capitals are."""
    path = str(FONT_FOLDER / FONTS[font])
    loaded = next((f for f in bpy.data.fonts if f.filepath == path), None) or bpy.data.fonts.load(
        path
    )

    def flat(text: str) -> list[list[Vector]]:
        curve = bpy.data.curves.new("words", "FONT")
        curve.body, curve.font, curve.resolution_u = text, loaded, curves
        curve.offset = bold
        obj = bpy.data.objects.new("words", curve)
        bpy.context.collection.objects.link(obj)
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        out = [[mesh.vertices[i].co.copy() for i in polygon.vertices] for polygon in mesh.polygons]
        bpy.data.objects.remove(obj, do_unlink=True)
        return out

    faces = flat(words)
    across = [p.x for face in faces for p in face]
    return faces, min(across), max(across), max(p.y for face in flat("H") for p in face)
