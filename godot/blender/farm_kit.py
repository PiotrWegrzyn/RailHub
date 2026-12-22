"""What the trial's farms are built of besides `building_kit` and `station_kit`: fieldstone, barn boards and braced doors, silos
of staves, straw, bushes and ground trodden bare, in metres.

A `Farm` is a `Station`, so walls and slopes are drawn the same way. Farmsteads always stand the same way round, their front, -y,
to the lower right of the picture and their -x end to the lower left, in the sun: `drop_unseen` leaves out what neither the
viewer nor the sun sees.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from itertools import pairwise

import bpy
from building_kit import IRON, WHITE, Hole, clipped, cuts, edges, small
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal
from station_kit import Station
from train_kit import FINISHES, Outline, Paint, Point, Tint, _material, grain, patches

FINISHES["earth"] = (1.0, 0.0)
"""Ground that thins out into the grass round it: it lets through as much of that as `trodden` says."""

RED = Paint((142, 4, 0), "matte")
DOOR_RED = Paint((122, 0, 0), "matte")
BARE = Paint((150, 118, 92), "matte")
"""Boards where the paint has flaked off."""
CEDAR = Paint((112, 109, 108), "matte")
CEDAR_CAP = Paint((92, 90, 90), "matte")
FIELDSTONE = Paint((122, 114, 98), "matte")
STAVE = Paint((190, 156, 112), "matte")
HOOP = Paint((38, 31, 25), "matte")
SHADE = Paint((26, 18, 12), "matte")
STRAW = Paint((200, 154, 58), "matte")
STALK = Paint((250, 200, 78), "matte")
WAGON_BLUE = Paint((52, 78, 124), "matte")
WHEEL_RED = Paint((138, 26, 4), "matte")
ASH = Paint((160, 112, 58), "matte")
BAY = Paint((132, 70, 22), "matte")
POINTS = Paint((34, 25, 20), "matte")
FEATHER = Paint((232, 214, 184), "matte")
EARTH = Paint((128, 106, 56), "earth")

VIEWER = Vector((-1, -1, 1)).normalized()
"""The way to the viewer from anywhere in a farmstead."""
SUN = Vector((-0.679, 0.198, 0.8)).normalized()


def offset(line: Outline, by: float) -> Outline:
    """A bent line moved to its right by some metres, its corners mitred."""
    spots = [Vector(p) for p in line]
    ways = [(q - p).normalized() for p, q in pairwise(spots)]
    out = []
    for i, p in enumerate(spots):
        a, b = ways[max(0, i - 1)], ways[min(len(ways) - 1, i)]
        one, other = Vector((a.y, -a.x)), Vector((b.y, -b.x))
        both = (one + other).normalized()
        out.append(tuple(p + both * by / max(0.3, both.dot(one))))
    return out


class Farm(Station):
    """A farm: its barns, its yard and what stands in it."""

    def __init__(self) -> None:
        super().__init__()
        self._bare: Callable[[float, float], float] | None = None
        self._leave: set[int] = set()

    @contextmanager
    def round(self, r: float) -> Iterator[None]:
        """What is drawn in here as on a wall that faces the viewer is bent round an upright cylinder about the origin."""

        def wrap(p: Vector) -> Point:
            turn, out = p.x / r, r - p.y
            return (out * math.sin(turn), -out * math.cos(turn), p.z)

        with self.bent(wrap):
            yield

    @contextmanager
    def toned(self, by: Tint) -> Iterator[None]:
        """As `tinted`, but on top of whatever shades what is drawn in here already."""
        start = len(self.faces)
        yield
        for i, (points, paint, fine) in enumerate(self.faces[start:], start):
            tints = paint.tints or (1.0,) * len(points)
            tints = tuple(t * by(p) for t, p in zip(tints, points, strict=True))
            self.faces[i] = (points, paint._replace(tints=tints), fine)

    # Stone

    def fieldstone(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        seed: int,
        proud: float = 0.08,
        gaps: Sequence[tuple[float, float]] = (),
        size: float = 0.34,
        ends: tuple[bool, bool] = (True, True),
    ) -> None:
        """A wall's foot of stones gathered off the fields, no two of a size, in dark joints, under a level top that throws the
        rain off, but for its `gaps`."""
        rng = random.Random(seed)
        stops = [x[0], *(e for gap in sorted(gaps) for e in gap), x[1]]
        rows = max(1, round((z[1] - z[0]) / (0.62 * size)))
        rise = (z[1] - z[0]) / rows

        def level(row: int, u: float) -> float:
            uneven = 0.3 * size * noise.noise(Vector((u * 2.2, row * 3.1, seed)))
            return z[0] + rise * row + (uneven if 0 < row < rows else 0.0)

        for n, (start, stop) in enumerate(zip(stops[::2], stops[1::2], strict=True)):
            count = max(1, round((stop - start) / size))
            for row in range(rows):
                seams = [(start, 0.0)]
                for k in range(count):
                    share = (k + 0.5 + 0.5 * (row % 2) + rng.uniform(-0.2, 0.2)) / count
                    at = start + (stop - start) * share
                    if seams[-1][0] + 0.12 < at < stop - 0.12:
                        seams.append((at, rng.uniform(-0.035, 0.035)))
                for (a, skew), (b, lean) in pairwise([*seams, (stop, 0.0)]):
                    m = (a + b) / 2
                    foot = [
                        (a - skew, level(row, a)),
                        (m, level(row, m)),
                        (b - lean, level(row, b)),
                    ]
                    top = [(b + lean, level(row + 1, b)), (m, level(row + 1, m))]
                    outline = [*foot, *top, (a + skew, level(row + 1, a))]
                    self._stone(outline, proud, paint.varied(rng, 0.17), rng)
            for a, b in pairwise(cuts(start, stop, 0.8)):
                joints = [(a, z[0]), (b, z[0]), (b, z[1]), (a, z[1])]
                self.face([(u, 0.006 - proud, v) for u, v in joints], paint.shaded(0.4), (0, -1, 0))
                ledge = [(a, -proud), (b, -proud), (b, 0.12), (a, 0.12)]
                self.face([(u, w, z[1]) for u, w in ledge], paint.shaded(0.86), (0, 0, 1))
            for edge, way, drawn in ((start, -1, ends[0] or n), (stop, 1, ends[1] or n)):
                if drawn:
                    end = [(edge, -proud, z[0]), (edge, 0, z[0]), (edge, 0, z[1])]
                    self.face([*end, (edge, -proud, z[1])], paint.shaded(0.94), (way, 0, 0))

    def _stone(self, outline: Outline, proud: float, paint: Paint, rng: random.Random) -> None:
        """One stone in a wall: flat from afar, a cushion in a dark joint up close."""
        self.face([(u, -proud, v) for u, v in outline], paint, (0, -1, 0))
        middle = sum((Vector(p) for p in outline), Vector((0, 0))) / len(outline)
        rims = []
        for by, out in ((0.0, 0.002), (0.017, 0.012), (0.05, 0.026)):
            ring = []
            for p in outline:
                spot = Vector(p)
                run = (middle - spot).length
                ring.append(spot.lerp(middle, min(0.75, by / run)))
            rims.append([(p.x, -proud - out, p.y) for p in ring])
        with self.fine():
            for k, (one, two) in enumerate(pairwise(rims)):
                for i in range(len(outline)):
                    j = (i + 1) % len(outline)
                    dark, light = ((0.32, 0.8), (0.8, 1.0))[k]
                    way = Vector((outline[i][0] + outline[j][0], 0, outline[i][1] + outline[j][1]))
                    way = way / 2 - Vector((middle.x, 0, middle.y))
                    shade = paint._replace(tints=(dark, dark, light, light))
                    corners = [one[i], one[j], two[j], two[i]]
                    if normal([Vector(c) for c in corners]).dot(Vector((0, -1, 0)) + way) < 0:
                        corners.reverse()
                        shade = paint._replace(tints=(light, light, dark, dark))
                    self.face(corners, shade)
            self.face(rims[-1], paint.varied(rng, 0.05), (0, -1, 0))

    # Boards

    def barn_boards(
        self,
        outline: Outline,
        paint: Paint,
        holes: Sequence[Hole] = (),
        seed: int = 1,
        wide: float = 0.28,
        spread: float = 0.085,
        worn: float = 0.5,
    ) -> None:
        """Upright painted boards as on a barn: each a shade of its own and weathered paler down its length, a V of shade
        between them up close, their paint flaked off here and there, `worn` flakes to a square metre."""
        rng = random.Random(seed)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        with self.toned(grain((0, 0, 1), 0.1, seed * 3.3)):
            self.upright_boards(outline, paint, holes, seed, wide, spread, groove=0.3)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        n = max(1, round((right - left) / wide))
        with self.fine():
            for _ in range(round(worn * (right - left) * (high - low))):
                k = rng.randrange(n)
                u = left + (right - left) * (k + rng.uniform(0.14, 0.86)) / n
                v = low + (high - low) * rng.random() ** 1.7
                long, half = rng.uniform(0.08, 0.34), rng.uniform(0.006, 0.019)
                skew = [rng.uniform(0.6, 1.2) for _ in range(6)]
                flake = [
                    (u, v),
                    (u + half * skew[0], v + 0.2 * long * skew[1]),
                    (u + half * skew[2], v + 0.7 * long),
                    (u + half * 0.2, v + long),
                    (u - half * skew[3], v + 0.75 * long * skew[4]),
                    (u - half * skew[5], v + 0.25 * long),
                ]
                if len(clipped(flake, outline)) < 6 or any(
                    h[0] - 0.05 < u < h[1] + 0.05 and h[2] - long < v < h[3] for h in holes
                ):
                    continue
                bare = paint.towards(BARE, rng.uniform(0.35, 0.8))
                self.face([(a, -0.0028, b) for a, b in flake], bare, (0, -1, 0))

    @small
    def lath(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        wide: float,
        proud: float,
        paint: Paint,
        back: float = 0.0,
        seed: float = 0.0,
        step: float = 0.9,
    ) -> None:
        """A painted board nailed over others on a wall from a to b, each (x, z), square at its ends, its edges lit up close."""
        start, end = Vector(a), Vector(b)
        way = (end - start).normalized()
        over = Vector((-way.y, way.x)) * wide / 2
        if over.y < 0 or (abs(over.y) < 1e-6 and over.x > 0):
            over = -over
        n = max(1, round((end - start).length / step))

        def spot(p: Vector, y: float) -> Vector:
            return Vector((p.x, y, p.y))

        with self.tinted(grain((way.x, 0, way.y), 0.05, seed)):
            for i in range(n):
                p, q = start.lerp(end, i / n), start.lerp(end, (i + 1) / n)
                ring = [spot(c, -proud) for c in (p - over, q - over, q + over, p + over)]
                self.face(ring, paint, (0, -1, 0))
        with self.even():
            for side, tone in ((1, 1.0), (-1, 0.72)):
                p, q = start + over * side, end + over * side
                ring = [spot(p, -proud), spot(q, -proud), spot(q, -back), spot(p, -back)]
                self.face(ring, paint.shaded(tone), (over.x * side, 0, over.y * side))
            for p, facing in ((start, -way), (end, way)):
                ring = [spot(p - over, -proud), spot(p + over, -proud)]
                ring += [spot(p + over, -back), spot(p - over, -back)]
                self.face(ring, paint.shaded(0.85), (facing.x, 0, facing.y))
        with self.fine(), self.even():
            shade = [start - over, end - over, end - over * 1.0, start - over * 1.0]
            drop = Vector((0, -0.02)) if abs(way.x) > 0.3 else Vector((0.02, 0))
            shade = [shade[0], shade[1], shade[1] + drop, shade[0] + drop]
            tints = (0.45, 0.45, 0.95, 0.95)
            if back == 0.0:
                corners = [spot(c, -0.0036) for c in shade]
                if normal(corners).y > 0:
                    corners.reverse()
                    tints = tints[::-1]
                self.face(corners, RED._replace(tints=tints))

    def braced_door(
        self, x: tuple[float, float], z: tuple[float, float], paint: Paint, trim: Paint, seed: int
    ) -> None:
        """One leaf of a barn's doors: upright boards in a white frame, braced corner to corner."""
        (x0, x1), (z0, z1) = x, z
        with self.moved(y=-0.03):
            self.barn_boards([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], paint, (), seed, 0.21, 0.06)
        half = 0.09
        inside = (x0 + 0.19, x1 - 0.19, z0 + 0.2, z1 - 0.2)
        self.lath(
            (inside[0], inside[3]), (inside[1], inside[2]), 0.16, 0.062, trim, 0.03, seed + 0.5
        )
        self.lath(
            (inside[0], inside[2]), (inside[1], inside[3]), 0.16, 0.072, trim, 0.03, seed + 1.5
        )
        for at in (x0 + half, x1 - half):
            self.lath((at, z0), (at, z1), 2 * half, 0.082, trim, 0.03, seed + at)
        for at in (z0 + 0.1, z1 - 0.1):
            self.lath((x0 + 0.18, at), (x1 - 0.18, at), 0.2, 0.08, trim, 0.03, seed + at)

    def strap_hinge(self, x: float, z: float, long: float, proud: float) -> None:
        """An iron strap across a door from its edge at x, thinning to a round end; `long` below nothing runs it to the left."""
        way = math.copysign(1.0, long)
        shape = [(0.0, 0.036), (0.7 * abs(long), 0.024), (0.86 * abs(long), 0.02)]
        ring = [(u, w) for u, w in shape] + [(abs(long), 0.034), (1.06 * abs(long), 0.0)]
        outline = ring + [(u, -w) for u, w in ring[-2::-1]]
        with self.fine():
            corners = [(x + way * u, -proud, z + w) for u, w in outline]
            self.face(corners, IRON, (0, -1, 0))
            for u in (0.12, 0.45, 0.78):
                self._stud((x + way * u * abs(long), -proud - 0.004, z), 0.011, IRON.shaded(2.2), 5)

    def barn_window(self, x: float, z: float, wide: float, seed: int) -> Hole:
        """A small square window of two panes by two in a broad white casing, close under the boards' face."""
        half, casing = wide / 2, 0.12
        rng = random.Random(seed)
        for side in (-1, 1):
            at = x + side * (half + casing / 2)
            self.lath(
                (at, z - casing), (at, z + wide + casing), casing, 0.05, WHITE, 0.0, rng.random()
            )
        for at in (z - casing / 2, z + wide + casing / 2):
            self.lath((x - half, at), (x + half, at), casing, 0.048, WHITE, 0.0, rng.random())
        self.sill((x - half - 0.17, x + half + 0.17), z - 0.005, 0.12, WHITE, 0.03, 0.055)
        glass = 0.055
        for side, way in ((x - half, 1), (x + half, -1)):
            cheek = [(side, -0.05, z), (side, glass, z), (side, glass, z + wide)]
            self.face([*cheek, (side, -0.05, z + wide)], WHITE.shaded(0.72), (way, 0, 0))
        lintel = [(x - half, -0.05, z + wide), (x + half, -0.05, z + wide)]
        lintel += [(x + half, glass, z + wide), (x - half, glass, z + wide)]
        self.face(lintel, WHITE.shaded(0.6), (0, 0, -1))
        self._pane((x - half, x + half), (z, z + wide), glass, None, 1.5)
        with self.slight():
            for a, b in ((x - half, x - half + 0.055), (x + half - 0.055, x + half)):
                self.box((a, b), (0.012, glass), (z, z + wide), WHITE.shaded(0.96))
            for a, b in ((z, z + 0.06), (z + wide - 0.05, z + wide)):
                self.box(
                    (x - half + 0.055, x + half - 0.055), (0.012, glass), (a, b), WHITE.shaded(0.94)
                )
            self.box((x - 0.022, x + 0.022), (0.02, glass), (z + 0.06, z + wide - 0.05), WHITE)
            at = z + wide / 2
            self.box(
                (x - half + 0.055, x + half - 0.055),
                (0.024, glass),
                (at - 0.022, at + 0.022),
                WHITE,
            )
        return x - half, x + half, z, z + wide

    def verge(
        self, line: Outline, wide: float, y: float, paint: Paint, thick: float = 0.07, seed: int = 1
    ) -> None:
        """The painted boards along the edge of a roof over a gable, its line (x, z) from the left eave to the right one, their
        outer face at y."""
        inner = offset(line, wide)
        rng = random.Random(seed)
        for (p, q), (r, s) in zip(pairwise(line), pairwise(inner), strict=True):
            board = paint.varied(rng, 0.03)
            run = (Vector(q) - Vector(p)).length
            with self.tinted(grain((q[0] - p[0], 0, q[1] - p[1]), 0.05, rng.uniform(0, 9))):
                for a, b in pairwise(cuts(0.0, 1.0, 0.8 / run)):
                    top = [Vector(p).lerp(Vector(q), t) for t in (a, b)]
                    low = [Vector(r).lerp(Vector(s), t) for t in (a, b)]
                    face = [low[0], low[1], top[1], top[0]]
                    self.face([(u, y, v) for u, v in face], board, (0, -1, 0))
                    edge = [(top[0], y), (top[1], y), (top[1], y + thick), (top[0], y + thick)]
                    up = Vector((p[1] - q[1], 0, q[0] - p[0]))
                    self.face(
                        [(*u, w) for u, w in edge] and [(u.x, w, u.y) for u, w in edge], board, up
                    )
                    edge = [(low[0], y), (low[1], y), (low[1], y + thick), (low[0], y + thick)]
                    self.face([(u.x, w, u.y) for u, w in edge], board.shaded(0.6), -up)

    # Roofs

    def shingled_cone(
        self,
        foot: tuple[float, float],
        top: tuple[float, float],
        paint: Paint,
        seed: int,
        course: float = 0.3,
        wide: float = 0.24,
        lift: float = 0.03,
        spread: float = 0.15,
    ) -> None:
        """A round roof of shingles about the z axis from its eave to its peak, each (radius, height)."""
        rng = random.Random(seed)
        (r0, z0), (r1, z1) = foot, top
        slant = math.hypot(r0 - r1, z1 - z0)
        out, up = (z1 - z0) / slant, (r0 - r1) / slant
        rows = round(slant / course)

        def spot(share: float, turn: float, off: float) -> Vector:
            r = r0 + (r1 - r0) * share + out * off
            return Vector(
                (r * math.cos(turn), r * math.sin(turn), z0 + (z1 - z0) * share + up * off)
            )

        for row in range(rows):
            a, b = row / rows, (row + 1) / rows
            n = max(7, round(math.tau * (r0 + (r1 - r0) * a) / wide))
            marks = [
                math.tau * (k + 0.5 * (row % 2) + rng.uniform(-0.2, 0.2)) / n for k in range(n)
            ]
            tone = 1.0
            for k in range(n):
                t0, t1 = marks[k], marks[(k + 1) % n] + (math.tau if k == n - 1 else 0.0)
                if rng.random() < 0.6 or not k:
                    tone = 1.0 + max(-0.36, min(0.33, rng.gauss(0.0, 0.62) * spread))
                own = tone * rng.uniform(0.95, 1.05)
                ring = [spot(a, t0, lift), spot(a, t1, lift), spot(b, t1, 0.0), spot(b, t0, 0.0)]
                shade = tuple(own * t for t in (1.1, 1.1, 0.76, 0.76))
                m = (t0 + t1) / 2
                facing = Vector((math.cos(m) * out, math.sin(m) * out, up))
                self.face(ring, paint._replace(tints=shade))
                if normal(ring).dot(facing) < 0:
                    self.faces[-1][0].reverse()
                    self.faces[-1] = (ring[::-1], paint._replace(tints=shade[::-1]), self._fine)
                butt = [
                    spot(a, t0, lift),
                    spot(a, t1, lift),
                    spot(a, t1, -0.02),
                    spot(a, t0, -0.02),
                ]
                self.face(butt, paint.shaded(0.55), (math.cos(m), math.sin(m), -0.4))
                with self.fine():
                    soft = min(0.3 * (t1 - t0), 0.035 / max(0.3, r0 + (r1 - r0) * a))
                    gap = [
                        spot(a, t0, lift + 0.002),
                        spot(a, t0 + soft, lift + 0.002),
                        spot(b, t0 + soft, 0.002),
                        spot(b, t0, 0.002),
                    ]
                    tints = (0.4, 0.98 * own * 1.1, 0.74 * own, 0.3)
                    if normal(gap).dot(facing) < 0:
                        gap.reverse()
                        tints = tints[::-1]
                    self.face(gap, paint._replace(tints=tints))
                    if row:
                        s = 0.05 / slant
                        low = lift * 0.05 / course + 0.002
                        under = [
                            spot(a - s, t0, low), spot(a - s, t1, low), spot(a, t1, 0.004), spot(a, t0, 0.004)
                        ]  # fmt: skip
                        tints = (0.78, 0.78, 0.34, 0.34)
                        if normal(under).dot(facing) < 0:
                            under.reverse()
                            tints = tints[::-1]
                        self.face(under, paint._replace(tints=tints))

    # Staves and hoops

    def staves(
        self, r: float, z: tuple[float, float], paint: Paint, seed: int, wide: float = 0.16
    ) -> None:
        """The round wall of a wooden silo about the z axis: upright staves, each a shade of its own, butted at any height."""
        rng = random.Random(seed)
        n = round(math.tau * r / wide)
        each = math.tau * r / n
        with self.round(r), self.toned(grain((0, 0, 1), 0.12, seed * 2.1)):
            for k in range(n):
                a, b = each * k, each * (k + 1)
                butt = rng.uniform(z[0] + 1.0, z[1] - 0.8)
                tones = [paint.varied(rng, 0.12), paint.varied(rng, 0.12)]
                for c, d in pairwise(cuts(*z, 1.15, [butt])):
                    ring = [(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)]
                    self.face(ring, tones[c >= butt - 1e-6], (0, -1, 0))
                    with self.fine():
                        for edge, way in ((a, 1), (b, -1)):
                            soft = edge + way * 0.02
                            strip = [
                                (edge, -0.0015, c),
                                (soft, -0.0015, c),
                                (soft, -0.0015, d),
                                (edge, -0.0015, d),
                            ]
                            tints = (0.4, 0.96, 0.96, 0.4)
                            if way < 0:
                                strip.reverse()
                            self.face(strip, tones[c >= butt - 1e-6]._replace(tints=tints))
                with self.fine():
                    ring = [(a, -0.002, butt - 0.008), (b, -0.002, butt - 0.008)]
                    ring += [(b, -0.002, butt + 0.008), (a, -0.002, butt + 0.008)]
                    self.face(ring, paint.shaded(0.42), (0, -1, 0))

    def hoop(self, r: float, z: float, paint: Paint, wood: Paint, lug: float) -> None:
        """A flat iron band round a silo, drawn tight by a lug with its nuts `lug` degrees round."""
        n = 40
        band, deep = 0.075, 0.03
        shape = [(0.0, r), (0.0, r + deep), (band, r + deep), (band, r)]
        with self.slight(), self.even():
            self.turned((0, 0, z), (0, 0, z + 1), shape, paint, n, caps=False)
            with self.fine():
                for a, b, dark, light in (
                    (z - 0.05, z, 0.45, 0.95),
                    (z + band, z + band + 0.025, 0.75, 0.97),
                ):
                    ends = [(a, light if a < z else dark), (b, dark if a < z else light)]
                    for k in range(n):
                        t0, t1 = math.tau * k / n, math.tau * (k + 1) / n
                        ring, tints = [], []
                        for (h, tone), turns in zip(ends, ((t0, t1), (t1, t0)), strict=True):
                            for t in turns:
                                ring.append(
                                    ((r + 0.003) * math.cos(t), (r + 0.003) * math.sin(t), h)
                                )
                                tints.append(tone)
                        self.face(ring, wood._replace(tints=tuple(tints)))
                with self.moved(turn=lug):
                    x = r + deep
                    self.box(
                        (x - 0.01, x + 0.045), (-0.05, 0.05), (z - 0.02, z + band + 0.02), paint
                    )
                    for way in (-1, 1):
                        nut = (x + 0.02, way * 0.05, z + band / 2)
                        end = (x + 0.02, way * 0.12, z + band / 2)
                        self.tube(nut, end, 0.022, paint.shaded(1.5), 6)

    # Straw

    def stalks(
        self,
        spots: Sequence[tuple[Point, Point]],
        rng: random.Random,
        wide: float,
        paint: Paint,
        out: Point = (0, 0, 1),
        spread: float = 0.2,
        sag: float = 0.12,
    ) -> None:
        """Loose stalks, each from one point to another, a little bent, their flat side turned to the way `out`."""
        facing = Vector(out).normalized()
        for a, b in spots:
            p, q = Vector(a), Vector(b)
            way = (q - p).normalized()
            across = way.cross(facing)
            if across.length < 0.1:
                across = way.cross(Vector((0.3, 0.9, 0.2)))
            across = across.normalized() * wide / 2
            middle = p.lerp(q, rng.uniform(0.35, 0.65))
            middle += facing * rng.uniform(-0.2, 1.0) * sag * (q - p).length
            straw = paint.shaded(rng.uniform(1 - spread, 1 + spread))
            for one, two, thin in ((p, middle, 1.0), (middle, q, 0.6)):
                corners = [one - across, two - across * thin, two + across * thin, one + across]
                self.face(corners, straw, facing)

    def leafage(
        self,
        clumps: Sequence[tuple[Point, float]],
        paint: Paint,
        seed: int,
        leaf: float = 0.08,
        thick: float = 0.62,
        heart: float = 0.74,
    ) -> None:
        """Clumps of leaves, each a spot and a radius: lumpy hearts with sprigs standing off them, and up close single leaves,
        every which way and lighter towards the sky. None grows inside another clump."""
        rng = random.Random(seed)
        spots = [(Vector(at), r) for at, r in clumps]
        low = min(at.z - r for at, r in spots)
        high = max(at.z + r for at, r in spots)

        def light(z: float) -> float:
            return 0.72 + 0.44 * (z - low) / (high - low)

        for at, r in spots:
            turns, rows, move = 8, 5, Vector((rng.uniform(0, 99), 0, 0))

            def out_to(way: Vector, by: float, r: float = r, move: Vector = move) -> Vector:
                return way * r * (by + 0.16 * noise.noise(way * 2.1 + move))

            skin = []
            for i in range(rows + 1):
                up = math.pi * (i / rows - 0.5)
                ring = []
                for k in range(turns):
                    t = math.tau * (k + 0.5 * (i % 2)) / turns
                    flat = math.cos(up)
                    out = Vector((math.cos(t) * flat, math.sin(t) * flat, math.sin(up)))
                    ring.append(at + out_to(out, 0.88))
                skin.append(ring)
            for i in range(rows):
                for k in range(turns):
                    j = (k + 1) % turns
                    ring = [skin[i][k], skin[i][j], skin[i + 1][j], skin[i + 1][k]]
                    own = tuple(heart * light(p.z) * rng.uniform(0.93, 1.07) for p in ring)
                    self.face(ring, paint._replace(tints=own), sum(ring, Vector()) / 4 - at)
            with self.slight():
                for long, cover, off, near in (
                    (3 * leaf, 0.55 * thick, 0.06, False),
                    (leaf, thick, 0.13, True),
                ):
                    many = round(cover * 4 * math.pi * r * r / (0.32 * long * long))
                    with self.fine() if near else nullcontext():
                        for k in range(many):
                            z = 1 - 2 * (k + 0.5) / many
                            if z < -0.55:
                                continue
                            t, flat = 2.39996 * k + rng.uniform(-0.4, 0.4), math.sqrt(1 - z * z)
                            out = Vector((flat * math.cos(t), flat * math.sin(t), z))
                            foot = at + out_to(out, 0.95 - 0.04 * (not near) + rng.uniform(0, off))
                            if any((foot - o).length < 0.97 * q for o, q in spots if o is not at):
                                continue
                            self._leaf(foot, out, long, paint, light(foot.z), rng)

    def _leaf(
        self, foot: Vector, out: Vector, long: float, paint: Paint, light: float, rng: random.Random
    ) -> None:
        """A leaf that faces about outwards and hangs a little."""
        facing = (out + Vector([rng.gauss(0, 0.45) for _ in range(3)])).normalized()
        way = facing.cross(Vector([rng.gauss(0, 1) for _ in range(3)])).normalized()
        way = (way - Vector((0, 0, 0.35))).normalized() * long * rng.uniform(0.75, 1.25)
        side = facing.cross(way).normalized() * way.length * 0.3
        own = light * rng.uniform(0.74, 1.34)
        ring = [foot, foot + way * 0.45 - side, foot + way, foot + way * 0.45 + side]
        self.face(ring, paint._replace(tints=(own * 0.86, own, own * 1.1, own)), facing)

    def shrub(self, size: float, seed: int, paint: Paint) -> None:
        """A round bush about the origin, `size` high, broader than it is tall."""
        rng = random.Random(seed)
        clumps: list[tuple[Point, float]] = [((0.0, 0.0, 0.52 * size), 0.42 * size)]
        for k in range(8):
            turn = math.tau * k / 8 + rng.uniform(-0.3, 0.3)
            out, r = rng.uniform(0.34, 0.56) * size, rng.uniform(0.22, 0.33) * size
            up = rng.uniform(0.2, 0.62) * size
            clumps.append(((out * math.cos(turn), out * math.sin(turn), up), r))
        self.leafage(clumps, paint, seed)

    def litter(
        self, at: tuple[float, float], reach: tuple[float, float], many: int, seed: int
    ) -> None:
        """Straw dropped about the ground round a spot: a few wisps that show from afar and single stalks up close."""
        rng = random.Random(seed)

        def lying(long: float, z: float) -> tuple[Point, Point]:
            u, v = at[0] + rng.gauss(0, reach[0]), at[1] + rng.gauss(0, reach[1])
            turn = rng.uniform(0, math.tau)
            c, s = long * math.cos(turn) / 2, long * math.sin(turn) / 2
            return (u - c, v - s, z), (u + c, v + s, z + 0.02)

        with self.slight():
            few = [lying(rng.uniform(0.25, 0.5), 0.05) for _ in range(many // 6)]
            self.stalks(few, rng, 0.024, STALK.shaded(0.94), sag=0.04)
            with self.fine():
                more = [lying(rng.uniform(0.2, 0.55), 0.045) for _ in range(many)]
                self.stalks(more, rng, 0.015, STALK, sag=0.05)

    # Ground

    def trodden(
        self,
        inside: Callable[[float, float], float],
        x: tuple[float, float],
        y: tuple[float, float],
        seed: int,
        ruts: Sequence[Outline] = (),
        z: float = 0.03,
    ) -> None:
        """Ground trodden bare where `inside` gives more than nothing at a spot, the metres in from its edge, thinning out into
        whatever lies round it, and along `ruts`, which wheels pressed and which fade away towards their beginnings. Its earth is
        a picture, `wheat_field.py`'s. Nothing may move it afterwards."""
        rng, step, half = random.Random(seed), 0.5, 0.24
        move = Vector((seed * 1.7, seed * 3.1, 0.0))
        long = [sum((Vector(q) - Vector(p)).length for p, q in pairwise(rut)) for rut in ruts]

        def bare(u: float, v: float) -> float:
            p = Vector((u, v, 0.0))
            rough = 0.9 * noise.noise((p + move) * 0.42) + 0.7 * noise.noise((p + move) * 1.15)
            share = max(0.0, min(1.0, (inside(u, v) + rough + 0.6) / 2.4))
            share = share * share * (3 - 2 * share)
            for rut, whole in zip(ruts, long, strict=True):
                gone = 0.0
                for a, c in pairwise(rut):
                    start, run = Vector((*a, 0.0)), Vector((*c, 0.0)) - Vector((*a, 0.0))
                    t = max(0.0, min(1.0, (p - start).dot(run) / run.length_squared))
                    off = (p - start - run * t).length
                    worn = 0.8 * min(1.0, 1.4 * (gone + t * run.length) / whole)
                    share = max(share, worn * (1.0 - off / half))
                    gone += run.length
            return share

        self._bare = bare
        nx, ny = math.ceil((x[1] - x[0]) / step), math.ceil((y[1] - y[0]) / step)
        spots = {
            (i, j): (
                x[0] + step * (i + rng.uniform(-0.3, 0.3)),
                y[0] + step * (j + rng.uniform(-0.3, 0.3)),
            )
            for i in range(nx + 1)
            for j in range(ny + 1)
        }
        rings = [
            [spots[i, j], spots[i + 1, j], spots[i + 1, j + 1], spots[i, j + 1]]
            for i in range(nx)
            for j in range(ny)
        ]
        for rut in ruts:
            sides = [offset(rut, by) for by in (half, 0.0, -half)]
            for right, left in pairwise(sides):
                strip = zip(pairwise(right), pairwise(left), strict=True)
                rings += [[a, c, d, b] for (a, c), (b, d) in strip]
        with self.slight():
            for ring in rings:
                if max(bare(*p) for p in ring) > 0.02:
                    self.face([(*p, z) for p in ring], EARTH, (0, 0, 1))

    def drop_unseen(self) -> None:
        """Leaves out what neither the viewer nor the sun can see of a farmstead, as it always stands the same way round, and of
        what is drawn only up close all that the viewer can't. The light in its corners still knows of it. Call it last before
        `save`."""
        trees = {}
        for fine in (False, True):
            points, polys = [], []
            for corners, _, is_fine in self.faces:
                if fine or not is_fine:
                    polys.append(range(len(points), len(points) + len(corners)))
                    points += corners
            trees[fine] = BVHTree.FromPolygons(points, polys)
        for i, (corners, paint, fine) in enumerate(self.faces):
            ways = (VIEWER,) if fine or paint.finish == "earth" else (VIEWER, SUN)
            if not any(_seen(corners, trees[fine], way) for way in ways):
                self._leave.add(id(self.faces[i][0]))

    def _mesh(self, name: str, faces: list[tuple[list[Vector], Paint, bool]]) -> None:
        kept = [face for face in faces if id(face[0]) not in self._leave]
        yard = [face for face in kept if face[1].finish == "earth"]
        solid = [face for face in kept if face[1].finish != "earth"]
        for part, some in ((name, solid), ("yard", yard)):
            if some:
                print(f"KIT {part}: {sum(len(f[0]) - 2 for f in some):,} triangles left")
                super()._mesh(part, some)
        if yard:
            self._thin_out(bpy.data.objects["yard"].data)

    def _thin_out(self, mesh: bpy.types.Mesh) -> None:
        """Lets the grass show through trodden ground by how bare it is."""
        colours = mesh.color_attributes["Color"].data
        for loop in mesh.loops:
            p = mesh.vertices[loop.vertex_index].co
            colours[loop.index].color[3] = self._bare(p.x, p.y)
        material = _material("earth")
        nodes = material.node_tree
        colour = next(n for n in nodes.nodes if n.type == "VERTEX_COLOR")
        nodes.links.new(colour.outputs["Alpha"], nodes.nodes["Principled BSDF"].inputs["Alpha"])
        material.surface_render_method = "BLENDED"


def _seen(corners: Sequence[Vector], tree: BVHTree, way: Vector) -> bool:
    """Whether any of a face that looks towards `way` is open to it."""
    out = normal(corners)
    if out.dot(way) < 0.01:
        return False
    middle = sum(corners, Vector()) / len(corners)
    spots = [middle]
    for p, q in edges(corners):
        inside = p + (middle - p) * min(0.3, 0.003 / max(1e-6, (middle - p).length))
        after = q + (middle - q) * min(0.3, 0.003 / max(1e-6, (middle - q).length))
        n = min(9, max(1, math.ceil((q - p).length / 0.07)))
        for i in range(n):
            at = inside.lerp(after, i / n)
            spots += [at, (at + middle) / 2]
    return any(tree.ray_cast(spot + out * 0.0004, way)[0] is None for spot in spots)


__all__ = ["Farm", "patches"]
