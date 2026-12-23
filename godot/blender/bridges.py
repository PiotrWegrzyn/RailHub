"""What every bridge of the trial's double line is measured by, and the stone viaduct, in metres.

A bridge runs from the foot of one ramp to the foot of the other, so that its deck hides the cut ends of the track's bank.
x runs along the track from the middle of the bridge, -y towards the viewer and z up from level ground. The track climbs
`HIGH` metres over each `RAMP` on the game's own slope and runs level between them; `rise` gives its height and has to agree
with `main.gd`. Under the sleepers a deck lies `DECK` over that. The middles of the two tracks are `ASIDE` off the bridge's
own.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise
from typing import NamedTuple

from building_kit import Outline, Paint, beside, cuts
from masonry_kit import AHEAD, Masonry, Opening
from mathutils import Vector
from mathutils.geometry import normal

RAMP, LEVEL, HIGH = 72.0, 39.6, 10.0
FOOT = RAMP + LEVEL / 2
DECK = 0.17
ASIDE = 2.5
HALF = 5.3
"""How far the face of a stone or concrete bridge stands from its middle: room for a train, a man beside it and a parapet."""

SANDSTONE = Paint((214, 182, 130), "matte")
DRESSED = Paint((230, 201, 150), "matte")
COPING = Paint((226, 206, 164), "matte")
LEDGE = Paint((198, 162, 108), "matte")
"""The tops of ledges under a parapet, which only the blue sky lights."""
RUBBLE = Paint((178, 152, 112), "matte")
FILL = Paint((92, 80, 64), "matte")
GRASS = Paint((104, 134, 60), "matte")
"""What grows in the shade of the bridge, as light as the meadow there."""
INSCRIBED = Paint((70, 58, 44), "matte")


def eased(u: float) -> float:
    """The height a ramp has reached `u` of its way up, as the game has it: bent at its foot and at its head, straight between."""
    e = 1.0 / 6.0
    steep = 1.0 / (1.0 - e)
    u = min(1.0, max(0.0, u))
    if u < e:
        return steep * u * u / (2.0 * e)
    if u > 1.0 - e:
        return 1.0 - steep * (1.0 - u) ** 2 / (2.0 * e)
    return steep * (u - e / 2.0)


def rise(x: float) -> float:
    """How high over the ground the line lies."""
    return HIGH * eased((FOOT - abs(x)) / RAMP)


def deck(x: float) -> float:
    """How high the top of the deck lies there."""
    return rise(x) + DECK


class Arch(NamedTuple):
    """A round arch: its middle, where it springs from, how wide it is half across and how deep its ring of stones."""

    x: float
    spring: float
    r: float
    ring: float

    def outside(self, shape: Outline) -> Outline:
        """What of a stone lies outside the arch, its cut edge hidden under the ring."""
        u = sum(p[0] for p in shape) / len(shape) - self.x
        v = sum(p[1] for p in shape) / len(shape) - self.spring
        if v < 0:
            jamb = self.x + math.copysign(self.r, u)
            return beside(shape, (jamb, float(u > 0)), (jamb, float(u < 0)))
        r = self.r + self.ring / 2
        away = [math.hypot(p[0] - self.x, p[1] - self.spring) for p in shape]
        if min(away) >= r and (v > r or abs(u) > r):
            return shape
        long = math.hypot(u, v)
        w = (u / long, v / long)
        at = (self.x + w[0] * r, self.spring + w[1] * r)
        return beside(shape, at, (at[0] + w[1], at[1] - w[0]))


class Bridge(Masonry):
    """A bridge under the hand: what it is built of besides `Masonry`'s parts."""

    @contextmanager
    def following(self) -> Iterator[None]:
        """What is drawn in here along a level line runs up and down with the track."""
        with self.bent(lambda p: (p.x, p.y, p.z + rise(p.x))):
            yield

    @contextmanager
    def ledged(self, paint: Paint = LEDGE) -> Iterator[None]:
        """What is drawn in here has the tops of its ledges in a paint of their own."""
        start = len(self.faces)
        yield
        for i, (points, old, fine) in enumerate(self.faces[start:], start):
            if normal(points).z > 0.6:
                self.faces[i] = (points, type(old)(paint.rgb, old.finish, old.tints), fine)

    def grass(self, spots: Sequence[tuple[float, float]], seed: int, tall: float = 0.26) -> None:
        """Tufts of grass at the foot of a pier or a wall, in the shade of the bridge."""
        with self.even():
            self.tufts(spots, seed, tall, GRASS)

    def rubble(
        self,
        spots: Sequence[tuple[float, float]],
        seed: int,
        z: float = 0.1,
        size: tuple[float, float] = (0.2, 0.45),
        paint: Paint = RUBBLE,
    ) -> None:
        """Broken stone tipped round a pier so that the stream does not wash its footing out."""
        rng = random.Random(seed)
        for x, y in spots:
            r = rng.uniform(*size)
            at = (
                x + rng.uniform(-0.2, 0.2),
                y + rng.uniform(-0.2, 0.2),
                z + rng.uniform(-0.4, 0.3) * r,
            )
            self.lump(at, r, paint.varied(rng, 0.16), rng)

    def block(self, shape: Outline, stone: Paint, pillow: float = 0.028, y: float = 0.0) -> None:
        """One stone of a wall: flat from afar, and up close dressed a little proud of its joints."""
        low = min(p[1] for p in shape)
        high = max(p[1] for p in shape)
        tints = tuple(0.93 + 0.1 * (v - low) / max(0.05, high - low) for _, v in shape)
        self.face([(u, y, v) for u, v in shape], stone._replace(tints=tints), AHEAD)
        if not pillow or high - low < 0.12:
            return
        inner = inset(shape, 0.035)
        if not inner:
            return
        with self.fine(), self.slight():
            self.face([(u, y - pillow, v) for u, v in inner], stone.shaded(1.02), AHEAD)
            for i in range(len(shape)):
                j = (i + 1) % len(shape)
                (a, c), (d, e), (f, g), (h, k) = shape[i], shape[j], inner[j], inner[i]
                rim = [(a, y - 0.001, c), (d, y - 0.001, e), (f, y - pillow, g), (h, y - pillow, k)]
                lit = 1.08 if c > (low + high) / 2 and e > (low + high) / 2 else 0.9
                self.face(rim, stone._replace(tints=(0.45, 0.45, lit, lit)), (0, -1, 0))

    def laid(
        self,
        x: tuple[float, float],
        foot: float,
        over: Callable[[float], float],
        paint: Paint,
        seed: int,
        course: float = 0.44,
        long: tuple[float, float] = (0.75, 1.5),
        arch: Arch | None = None,
        at: Sequence[float] = (),
        spread: float = 0.075,
        pillow: float = 0.028,
        y: float = 0.0,
    ) -> None:
        """A wall of squared stones in level courses from x to x, up from its foot to a line that `over` gives, round an arch
        if there is one in it. Its courses also part `at` some heights."""
        rng = random.Random(seed)
        high = max(over(x[0]), over(x[1]), over(sum(x) / 2))
        for low, up in pairwise(cuts(foot, high, course, at)):
            u = x[0] - rng.uniform(0.0, long[0])
            while u < x[1] - 1e-6:
                end = u + rng.uniform(*long)
                a, c = max(u, x[0]), min(end, x[1])
                u = end
                if c - a < 0.02:
                    continue
                shape = [(a, low), (c, low), (c, up), (a, up)]
                shape = beside(shape, (c, over(c)), (a, over(a)))
                if shape and arch:
                    shape = arch.outside(shape)
                if shape:
                    self.block(shape, paint.varied(rng, spread), pillow, y)

    def shaft(
        self,
        x: float,
        z: tuple[float, float],
        thick: float,
        wide: float,
        paint: Paint,
        cap: Paint,
        seed: int,
        batter: float = 0.04,
        course: float = 0.48,
        long: tuple[float, float] = (0.7, 1.4),
    ) -> None:
        """A pier with rounded ends under a cap stone, `thick` along the track and `wide` across it at its top and spreading
        by `batter` for each metre down, laid in level courses."""
        rng = random.Random(seed)
        n = 6

        def ring(level: float, out: float = 0.0) -> list[tuple[float, float]]:
            r, y = thick / 2 + max(0.0, z[1] - level) * batter + out, (wide - thick) / 2
            turns = [math.pi * i / n for i in range(n + 1)]
            return [(x - r * math.cos(t), -y - r * math.sin(t)) for t in turns] + [
                (x + r * math.cos(t), y + r * math.sin(t)) for t in turns
            ]

        def spot(line: Sequence[tuple[float, float]], at: float) -> tuple[float, float]:
            k = int(at)
            (u, v), (s, t) = line[k % len(line)], line[(k + 1) % len(line)]
            return u + (s - u) * (at - k), v + (t - v) * (at - k)

        for j, (low, high) in enumerate(pairwise(cuts(*z, course))):
            under, over = ring(low), ring(high)
            joint, proud = ring(high - 0.025, 0.003), ring(high, 0.003)
            stones = []
            for nose in (0, n + 1):
                ends = [0, 2, 4, 6] if j % 2 else [0, 1, 3, 5, 6]
                stones += [(nose + a, nose + c) for a, c in pairwise(ends)]
                run = math.dist(under[n], under[n + 1])
                at = nose + n - rng.uniform(0.0, long[0]) / run
                while at < nose + n + 1 - 1e-6:
                    end = at + rng.uniform(*long) / run
                    a, c = max(at, nose + n), min(end, nose + n + 1)
                    if c - a > 0.04 / run:
                        stones.append((a, c))
                    at = end
            for a, c in stones:
                stone = paint.varied(rng, 0.07)
                marks = [a, *range(math.floor(a) + 1, math.ceil(c)), c]
                for p, q in pairwise(marks):
                    here, there = spot(under, p), spot(under, q - 1e-9)
                    up, on = spot(over, q - 1e-9), spot(over, p)
                    way = (there[1] - here[1], here[0] - there[0], 0)
                    self.face([(*here, low), (*there, low), (*up, high), (*on, high)], stone, way)
                    with self.fine():
                        line = [
                            (*spot(joint, p), high - 0.025),
                            (*spot(joint, q - 1e-9), high - 0.025),
                            (*spot(proud, q - 1e-9), high),
                            (*spot(proud, p), high),
                        ]
                        self.face(line, stone.shaded(0.5), way)
        rows = [(0.0, 0.0), (0.16, 0.05), (0.16, 0.36), (0.1, 0.42)]
        for (o0, h0), (o1, h1) in pairwise(rows):
            a, c = ring(z[1], o0), ring(z[1], o1)
            for i in range(len(a)):
                k = (i + 1) % len(a)
                way = (a[k][1] - a[i][1], a[i][0] - a[k][0], 0.2 if o1 < o0 else 0)
                face = [
                    (*a[i], z[1] + h0),
                    (*a[k], z[1] + h0),
                    (*c[k], z[1] + h1),
                    (*c[i], z[1] + h1),
                ]
                self.face(face, cap.varied(rng, 0.03), way)
        self.face([(*p, z[1] + rows[-1][1]) for p in ring(z[1], rows[-1][0])], cap, (0, 0, 1))

    def handrail(
        self,
        x: tuple[float, float],
        y: float,
        foot: float,
        paint: Paint,
        high: float = 1.05,
        every: float = 2.4,
    ) -> None:
        """An iron railing beside the track that follows it, `foot` over the line. Its lower bars show only up close."""
        n = max(1, round((x[1] - x[0]) / every))
        posts = [x[0] + (x[1] - x[0]) * i / n for i in range(n + 1)]
        with self.following(), self.slight():
            for u in posts:
                self.box(
                    (u - 0.05, u + 0.05), (y - 0.05, y + 0.05), (foot, foot + high + 0.06), paint
                )
            for a, c in pairwise(posts):
                self.box(
                    (a, c), (y - 0.05, y + 0.05), (foot + high - 0.07, foot + high + 0.04), paint
                )
                with self.fine():
                    for z in (0.32, 0.66):
                        self.box(
                            (a, c), (y - 0.022, y + 0.022), (foot + z, foot + z + 0.045), paint
                        )

    def walk(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        paint: Paint,
        seed: int,
        up: float = 0.27,
        board: float = 0.25,
    ) -> None:
        """Boards to walk on beside the track, laid along it `up` over the line, each a shade of its own, with the gaps between
        them up close."""
        rng = random.Random(seed)
        n = max(1, round((y[1] - y[0]) / board))
        marks = [y[0] + (y[1] - y[0]) * k / n for k in range(n + 1)]
        with self.following():
            for low, high in pairwise(marks):
                at = x[0] - rng.uniform(0.0, 3.0)
                while at < x[1] - 1e-6:
                    end = at + rng.uniform(3.2, 4.6)
                    a, c = max(at, x[0]), min(end, x[1])
                    at = end
                    if c - a < 0.05:
                        continue
                    wood = paint.varied(rng, 0.13)
                    for u, v in pairwise(cuts(a, c, 1.6)):
                        flat = [(u, low, up), (v, low, up), (v, high, up), (u, high, up)]
                        self.face(flat, wood, (0, 0, 1))
                    with self.fine():
                        gap = [(c - 0.02, low), (c + 0.02, low), (c + 0.02, high), (c - 0.02, high)]
                        self.face([(*p, up + 0.004) for p in gap], paint.shaded(0.6), (0, 0, 1))
            for a, c in pairwise(cuts(*x, 1.6)):
                with self.fine():
                    for v in marks[1:-1]:
                        gap = [(a, v - 0.02), (c, v - 0.02), (c, v + 0.02), (a, v + 0.02)]
                        self.face([(*p, up + 0.003) for p in gap], paint.shaded(0.66), (0, 0, 1))
                for v, way in ((y[0], -1), (y[1], 1)):
                    edge = [(a, v, up - 0.1), (c, v, up - 0.1), (c, v, up), (a, v, up)]
                    self.face(edge, paint.shaded(0.7), (0, way, 0))

    def low_walls(
        self,
        way: int,
        start: float,
        paint: Paint,
        dressed: Paint,
        cap: Paint,
        seed: int,
        iron: Paint | None = None,
    ) -> None:
        """The end of a ramp on solid ground: an abutment `start` metres from the bridge's middle, the walls that hold its fill
        down to the foot, coped, and a railing on them if there is `iron` for one."""
        end = FOOT - 0.6
        x0, x1 = sorted((way * start, way * end))
        with self.both_sides():
            with self.moved(0, -HALF, 0):
                self.laid((x0, x1), SUNK, lambda x: deck(x) - 0.1, paint, seed + way)
                with self.following():
                    self.coping(
                        (x0, x1), (-0.1, 0.5), (DECK - 0.1, DECK + 0.22), seed + 2 + way, cap
                    )
            with self.moved(way * (FOOT - 0.7), -HALF + 0.2, 0):
                self.box((-0.6, 0.6), (-0.6, 0.6), (-0.3, 1.5), dressed, 0.05, cap)
                self.box((-0.7, 0.7), (-0.7, 0.7), (1.5, 1.72), cap, 0.05, cap)
            if iron:
                self.handrail((x0, x1), -HALF + 0.2, DECK + 0.2, iron)
            rng = random.Random(seed + 9 + way)
            foot = [(rng.uniform(x0, x1), -HALF - rng.uniform(0.05, 0.5)) for _ in range(40)]
            self.grass(foot, seed + 12 + way)
        with self.moved(way * start, 0, 0, -90 * way):
            self.laid((-HALF, HALF), SUNK, lambda _: deck(start) - 0.1, paint, seed + 6 + way)
        self.bed((x0, x1))

    def bed(self, x: tuple[float, float]) -> None:
        """The fill between parapets or walls, which `main.gd` strews with the track's own ballast."""
        with self.following():
            for a, c in pairwise(cuts(*x, 1.8)):
                y = HALF - 0.5
                self.face(
                    [(a, -y, 0.06), (c, -y, 0.06), (c, y, 0.06), (a, y, 0.06)], FILL, (0, 0, 1)
                )


def inset(shape: Outline, by: float) -> Outline:
    """A convex shape drawn in by so much along every side with its corners in the same order, or nothing if it is too small."""
    n, lines = len(shape), []
    for i in range(n):
        a, b = Vector(shape[i]), Vector(shape[(i + 1) % n])
        way = b - a
        if way.length < 2.2 * by:
            return []
        way.normalize()
        lines.append((a + Vector((-way.y, way.x)) * by, way))
    out = []
    for i in range(n):
        (p, d), (q, e) = lines[i - 1], lines[i]
        turn = d.x * e.y - d.y * e.x
        if abs(turn) < 0.05:
            return []
        t = ((q.x - p.x) * e.y - (q.y - p.y) * e.x) / turn
        out.append((p.x + d.x * t, p.y + d.y * t))
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1], strict=True))
    return out if area > 0.01 else []


PIERS = ((6.6, 2.4), (19.8, 2.6), (32.4, 2.3), (43.8, 2.1), (53.6, 1.9), (61.6, 1.7), (68.0, 1.6))
"""Where the piers of the stone viaduct stand on either side of its middle, and how thick each is where its arches spring."""
RINGS = (0.8, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55)
SUNK = -0.7


def arches() -> list[Arch]:
    """The arches from the middle out to one side: the three over the river are equal, then they shrink as the deck comes down."""
    found = [Arch(0.0, 0.0, PIERS[0][0] - PIERS[0][1] / 2, RINGS[0])]
    for ((a, s), (c, t)), ring in zip(pairwise(PIERS), RINGS[1:], strict=True):
        low, high = a + s / 2, c - t / 2
        found.append(Arch((low + high) / 2, 0.0, (high - low) / 2, ring))
    out = []
    for arch in found:
        steep = rise(arch.x + 0.5) - rise(arch.x - 0.5)
        crown = (arch.r + arch.ring + 0.38) * math.hypot(1.0, steep)
        out.append(arch._replace(spring=deck(arch.x) - crown))
    return out


def stone_viaduct(quick: bool = False) -> None:
    """A viaduct of pale sandstone after the one at Boleslawiec, of 1846: round arches between pilasters under a cornice and a
    parapet, 13 of them here, the three over the river the widest."""
    b = Bridge()
    ours = arches()
    with b.both_sides():
        for way in (1, -1):
            for k, arch in enumerate(ours):
                if k or way > 0:
                    bay(b, arch._replace(x=arch.x * way), k, way)
            for k, (x, thick) in enumerate(PIERS):
                pilaster(b, x * way, thick, k, way, ours)
            approach(b, way)
        crowning(b)
    for way in (1, -1):
        for k, arch in enumerate(ours):
            if k or way > 0:
                barrel(b, arch._replace(x=arch.x * way), k, way)
        for k, (x, thick) in enumerate(PIERS):
            pier(b, x * way, thick, k, way, ours)
    b.bed((-FOOT + 0.2, FOOT - 0.2))
    tablet(b)
    growth(b)
    if not quick:
        b.drop_hidden()
    b.save("bridge_stone")


def sides(k: int) -> tuple[float, float]:
    """Between which middles of piers the arch `k` away from the middle of the bridge stands."""
    return (-PIERS[0][0], PIERS[0][0]) if k == 0 else (PIERS[k - 1][0], PIERS[k][0])


def bay(b: Bridge, arch: Arch, k: int, way: int) -> None:
    """The wall from the middle of one pier to the middle of the next, with the ring of the arch in it."""
    x0, x1 = sorted(way * x for x in sides(k))
    seed = 40 + 2 * k + (way > 0)
    with b.moved(0, -HALF, 0):
        b.laid(
            (x0, x1),
            SUNK,
            lambda x: deck(x) - 0.3,
            SANDSTONE,
            seed,
            arch=arch,
            at=(arch.spring,),
        )
        opening = Opening(arch.x, SUNK, 2 * arch.r, arch.spring - SUNK + arch.r, arch.r)
        b.ring(opening, arch.ring, DRESSED, seed, 0.07, 0.46, COPING, spread=0.06)


def barrel(b: Bridge, arch: Arch, k: int, way: int) -> None:
    """The inside of an arch: the walls of its two piers and the stones of its vault, plain where nobody can see them."""
    rng = random.Random(90 + 2 * k + (way > 0))
    for side in (-1, 1):
        with b.moved(arch.x + side * arch.r, 0, 0, -90 * side):
            b.laid(
                (-HALF, HALF),
                SUNK,
                lambda _: arch.spring,
                SANDSTONE.shaded(0.97),
                rng.randrange(999),
                pillow=0.018,
            )
    n = max(12, round(math.pi * arch.r / 0.5))
    for i in range(n):
        turns = [math.pi * i / n, math.pi * (i + 1) / n]
        spots = [(arch.x - arch.r * math.cos(t), arch.spring + arch.r * math.sin(t)) for t in turns]
        inward = (math.cos(sum(turns) / 2), 0, -math.sin(sum(turns) / 2))
        deep = min(turns[1], math.pi - turns[0]) < math.radians(62)
        y = -HALF - 0.07
        while y < HALF + 0.07 - 1e-6:
            end = min(y + (rng.uniform(0.8, 1.5) if deep else 20.0), HALF + 0.07)
            (a, c), (d, e) = spots
            stone = SANDSTONE.shaded(0.95).varied(rng, 0.07)
            b.face([(a, y, c), (a, end, c), (d, end, e), (d, y, e)], stone, inward)
            y = end


def springs(k: int, ours: Sequence[Arch]) -> list[float]:
    """How high the arches on the inner and the outer side of a pier spring; the last pier has one only."""
    return [arch.spring for arch in ours[k : k + 2]]


def pier(b: Bridge, x: float, thick: float, k: int, way: int, ours: Sequence[Arch]) -> None:
    """What stands out from a pier: a band where its arches spring, a plinth at its foot, and in the river its cutwaters."""
    out = HALF + 0.1
    for side, spring in zip((-1, 1), springs(k, ours), strict=False):
        a, c = sorted((x, x + side * way * (thick / 2 + 0.1)))
        with b.ledged():
            b.box((a, c), (-out, out), (spring - 0.32, spring - 0.05), DRESSED, 0.05, COPING)
    if k == 0:
        for face in (-1, 1):
            with b.moved(x, face * HALF, 0, 0 if face < 0 else 180):
                cutwater(b, thick / 2 + 0.16, k + (way > 0))
        nose = [math.radians(a) for a in range(178, 364, 9)]
        ring = [(x + 1.62 * math.cos(a), -HALF + 1.74 * math.sin(a)) for a in nose]
        side = [(x - 1.42, -4.9 + 0.55 * i) for i in range(19)]
        b.rubble(ring + side, 31 + way, 0.04, (0.16, 0.42))
        return
    foot = 0.62 if k < 4 else 0.4
    wide = thick / 2 + 0.16
    span = (x - wide, x + wide) if k < 6 else tuple(sorted((x - way * wide, x)))
    with b.ledged():
        b.box(span, (-HALF - 0.16, HALF + 0.16), (SUNK, foot), DRESSED.shaded(0.94), 0.07, COPING)
    rng = random.Random(300 + k + 10 * way)
    front = [(rng.uniform(*span), -HALF - rng.uniform(0.2, 0.42)) for _ in range(5)]
    side = [(span[0] - rng.uniform(0.04, 0.25), rng.uniform(-HALF, HALF)) for _ in range(9)]
    b.grass(front + side, 330 + k + 10 * way)


def cutwater(b: Bridge, r: float, seed: int) -> None:
    """The round nose of a pier that parts the stream, coped with a half cone, from -y."""
    rng = random.Random(60 + seed)
    n, top = 9, 2.7
    turns = [math.pi * i / n for i in range(n + 1)]
    ways = [(-math.cos(t), -math.sin(t)) for t in turns]
    for j, (low, high) in enumerate(pairwise(cuts(SUNK, top, 0.45))):
        for i in range(n):
            (u, v), (s, t) = ways[i], ways[i + 1]
            wet = 0.72 if high < 0.6 else 1.0
            stone = SANDSTONE.varied(rng, 0.05).shaded(wet)
            if (i + j) % 2:
                stone = SANDSTONE.shaded(0.985 * wet)
            face = [
                (u * r, v * r, low),
                (s * r, t * r, low),
                (s * r, t * r, high),
                (u * r, v * r, high),
            ]
            b.face(face, stone, (u + s, v + t, 0))
            with b.fine():
                line = [
                    (u * r * 1.003, v * r * 1.003, high - 0.025),
                    (s * r * 1.003, t * r * 1.003, high - 0.025),
                    (s * r * 1.003, t * r * 1.003, high),
                    (u * r * 1.003, v * r * 1.003, high),
                ]
                b.face(line, stone.shaded(0.6), (u + s, v + t, 0))
    lip = r + 0.12
    slope = [(lip, top + 0.2), (0.62 * lip, top + 0.6), (0.6 * lip, top + 0.59), (0.05, top + 1.25)]
    for (r0, z0), (r1, z1) in pairwise([(r, top), (lip, top + 0.04), *slope]):
        for i in range(n):
            (u, v), (s, t) = ways[i], ways[i + 1]
            stone = LEDGE.varied(rng, 0.09) if z1 > top + 0.3 else DRESSED.varied(rng, 0.05)
            face = [
                (u * r0, v * r0, z0),
                (s * r0, t * r0, z0),
                (s * r1, t * r1, z1),
                (u * r1, v * r1, z1),
            ]
            b.face(face, stone, (u + s, v + t, 1.0 if z1 > top + 0.3 else -0.4 if r1 > r0 else 0))


def pilaster(b: Bridge, x: float, thick: float, k: int, way: int, ours: Sequence[Arch]) -> None:
    """A flat buttress up the face of a pier to the cornice, where the parapet stands out over it."""
    half = max(0.52, thick * 0.3)
    foot = 2.9 if k == 0 else 0.5 if k < 4 else 0.3
    buttress(b, x, half, foot, 0.3, 20 + 2 * k + (way > 0))


def buttress(b: Bridge, x: float, half: float, foot: float, out: float, seed: int) -> None:
    rng = random.Random(seed)
    top = deck(x) - 0.42
    with b.moved(x, -HALF, 0):
        for j, (low, high) in enumerate(pairwise(cuts(foot, top, 0.44))):
            stone = DRESSED.varied(rng, 0.055)
            parts = [(-half, half)] if j % 2 else [(-half, rng.uniform(-0.15, 0.15)), (None, half)]
            if len(parts) == 2:
                parts[1] = (parts[0][1], half)
            for a, c in parts:
                stone = DRESSED.varied(rng, 0.055)
                b.block([(a, low), (c, low), (c, high), (a, high)], stone, y=-out)
            for side in (-1, 1):
                u = side * half
                edge = [(u, -out, low), (u, 0, low), (u, 0, high), (u, -out, high)]
                b.face(edge, stone.shaded(0.97), (side, 0, 0))
        die = half + 0.12
        base = min(deck(x - die), deck(x + die)) - 0.46
        high = deck(x) + 1.24
        with b.ledged():
            b.box((-die, die), (-out - 0.12, 0.7), (base, base + 0.3), DRESSED, 0.05, COPING)
        b.box(
            (-die + 0.06, die - 0.06),
            (-out - 0.04, 0.64),
            (base + 0.3, high),
            DRESSED,
            0.03,
            COPING,
        )
        cap(b, die + 0.05, (-out - 0.14, 0.74), high)


def cap(b: Bridge, half: float, y: tuple[float, float], z: float) -> None:
    """A slab on a pillar of the parapet, its top hipped to shed the rain."""
    b.box((-half, half), y, (z, z + 0.15), COPING, 0.03, COPING.shaded(1.05))
    middle = (y[0] + y[1]) / 2
    peak = [(0.0, y[0] + half, z + 0.36), (0.0, y[1] - half, z + 0.36)]
    if peak[0][1] > peak[1][1]:
        peak = [(0.0, middle, z + 0.36)] * 2
    h, (y0, y1), t = half - 0.03, (y[0] + 0.03, y[1] - 0.03), z + 0.15
    b.face([(-h, y0, t), (h, y0, t), peak[0]], COPING, (0, -1, 0.5))
    b.face([(h, y1, t), (-h, y1, t), peak[1]], COPING, (0, 1, 0.5))
    for side in (-1, 1):
        corners = [(side * h, y0, t), (side * h, y1, t), peak[1], peak[0]]
        corners = corners[:3] if peak[0] == peak[1] else corners
        b.face(corners, COPING, (side, 0, 0.5))


def approach(b: Bridge, way: int) -> None:
    """The solid wall of a ramp's foot, from the last arch to the ground, with a pillar at its end."""
    end = FOOT - 0.4
    x0, x1 = sorted((way * PIERS[-1][0], way * end))
    with b.moved(0, -HALF, 0):
        b.laid((x0, x1), SUNK, lambda x: deck(x) - 0.3, SANDSTONE, 70 + way)
    for k, x in enumerate((75.8, 83.6)):
        buttress(b, way * x, 0.5, 0.0, 0.24, 80 + 2 * k + (way > 0))
    rng = random.Random(400 + way)
    foot = [(rng.uniform(x0, x1), -HALF - rng.uniform(0.05, 0.5)) for _ in range(46)]
    b.grass(foot, 410 + way)
    with b.moved(way * (FOOT - 0.75), -HALF + 0.25, 0):
        b.box((-0.75, 0.75), (-0.75, 0.75), (-0.3, 0.42), DRESSED, 0.05, COPING)
        b.box((-0.62, 0.62), (-0.62, 0.62), (0.42, 1.95), DRESSED, 0.04, COPING)
        cap(b, 0.76, (-0.76, 0.76), 1.95)


def crowning(b: Bridge) -> None:
    """The cornice on its blocks and the parapet with its coping, up one ramp and down the other, between the pillars."""
    stops = [x * side for x, _ in PIERS for side in (-1, 1)] + [
        x * s for x in (75.8, 83.6) for s in (-1, 1)
    ]
    ends = [-FOOT + 0.7, *sorted(stops), FOOT - 0.7]
    line = [
        (0.0, -0.56),
        (0.1, -0.52),
        (0.13, -0.38),
        (0.3, -0.3),
        (0.34, -0.26),
        (0.34, -0.12),
        (0.0, -0.06),
    ]
    with b.following():
        for k, run in enumerate(pairwise(ends)):
            with b.moved(0, -HALF, DECK):
                with b.ledged():
                    b.moulding(run, line, DRESSED, (0, 0), 1.8)
                b.dentils(run, (-0.66, -0.36), 0.2, DRESSED, 0.62)
                b.laid(run, -0.12, lambda _: 1.08, SANDSTONE, 120 + k, 0.62, (1.0, 1.6), y=0.04)
                b.coping(run, (-0.04, 0.66), (1.06, 1.27), 150 + k, COPING, (1.1, 1.8), 0.04)
                with b.moved(0, 0.58, 0, 180):
                    back = (-run[1], -run[0])
                    b.laid(back, -0.12, lambda _: 1.08, SANDSTONE, 180 + k, 0.62, (1.0, 1.6))


def growth(b: Bridge) -> None:
    """Bushes come up by the walls of the ramps, where nobody mows."""
    for k, (x, y, size) in enumerate(
        (
            (-72.4, -7.0, 1.5),
            (-70.7, -6.5, 0.9),
            (-81.0, -6.6, 1.0),
            (-58.2, -6.9, 1.2),
            (-37.2, 3.0, 1.4),
            (38.6, -6.4, 1.2),
            (71.6, -6.9, 1.6),
            (74.2, -6.6, 1.0),
            (86.4, -6.7, 0.9),
        )
    ):
        with b.moved(x, y):
            b.bush(size, 500 + k)


def tablet(b: Bridge) -> None:
    """The year the line was opened, on the parapet over the middle of the river."""
    z = deck(0)
    with b.both_sides():
        b.box(
            (-1.75, 1.75), (-HALF - 0.12, -HALF + 0.7), (z - 0.1, z + 1.42), DRESSED, 0.04, COPING
        )
        b.box((-1.95, 1.95), (-HALF - 0.24, -HALF + 0.8), (z + 1.42, z + 1.6), COPING, 0.05, COPING)
        b.box((-1.5, 1.5), (-HALF - 0.15, -HALF - 0.1), (z + 0.16, z + 1.2), COPING, 0.02)
    for side, at in (("right", -HALF - 0.15), ("left", HALF + 0.15)):
        b.lettering("1847", side, at, (0.0, z + 0.68), 0.6, INSCRIBED, "roman", depth=0.006)


BUILDS = {"bridge_stone": stone_viaduct}
