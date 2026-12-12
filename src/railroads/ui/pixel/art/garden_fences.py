"""The fences, hedges and walls round the gardens of villages and towns as lit models in metres
(railroads.ui.pixel.art.lit_scene): white pickets, woven wattle, clipped hedges, walls of dry stone
and posts with rails, by the length (LENGTH), and the same with a gate in the middle.

A length lies along v round its own middle, u running out of the garden."""

import itertools
import math
import random

from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.street_parts import loft

# How long a length of a fence is, so that five of them run along a side of a cell, and how wide the
# gate in one is.
LENGTH = 6.9
GATE = 2.1

WHITE = Paint((238, 235, 225))
HAZEL = Paint((150, 122, 88))
GREY_OAK = Paint((154, 138, 114), Stuff.TIMBER)
LEAVES = Paint((82, 118, 58), Stuff.LEAVES)
STONES = Paint((168, 160, 144), Stuff.RUBBLE)
HALF = LENGTH / 2 + 0.03


def _sides(gate: bool, wide: float = GATE) -> tuple[Flat, ...]:
    """The stretches of a length that are fenced: all of it, or all but a gate so `wide` in its
    middle."""
    return ((-HALF, -wide / 2), (wide / 2, HALF)) if gate else ((-HALF, HALF),)


def pickets(s: Scene, look: int = 0, gate: bool = False) -> None:
    """A white picket fence."""
    high, every = 1.25, 0.36
    with s.thin():
        for low, up in _sides(gate):
            for z in (0.36, 0.92):
                s.box((-0.07, -0.02), (low, up), (z, z + 0.11), WHITE.toned(0.9))
            count = round((up - low) / every)
            for k in range(count + 1):
                v = low + (up - low) * k / count
                _picket(s, v, high if k % 6 else high + 0.14, 0.09 if k % 6 else 0.12)
        if gate:
            for v in (-GATE / 2, GATE / 2):
                s.box((-0.12, 0.1), (v - 0.11, v + 0.11), (0, 1.6), WHITE)
                ball(s, -0.01, v, 1.7, 0.13, WHITE, 8)
            with s.placed(0, -GATE / 2 + 0.1, 0, -62):
                for z in (0.34, 0.9):
                    s.box((-0.05, -0.01), (0, GATE - 0.2), (z, z + 0.1), WHITE.toned(0.9))
                for k in range(6):
                    _picket(s, 0.12 + 0.33 * k, 1.0 + 0.1 * math.sin(math.pi * k / 5), 0.085)


def _picket(s: Scene, v: float, high: float, half: float) -> None:
    for u, way in ((0.035, 1.0), (-0.01, -1.0)):
        corners = [(u, v - half, 0.05), (u, v + half, 0.05), (u, v + half, high - 0.12)]
        corners += [(u, v, high), (u, v - half, high - 0.12)]
        s.face(corners, WHITE if way > 0 else WHITE.toned(0.94), (way, 0, 0))


def pickets_gate(s: Scene, look: int = 0) -> None:
    pickets(s, look, True)


def wattle(s: Scene, look: int = 0, gate: bool = False) -> None:
    """Hazel woven between stakes."""
    rng = random.Random(4 + look)
    with s.thin():
        for low, up in _sides(gate):
            stakes = max(2, round((up - low) / 0.62))
            spots = [low + (up - low) * k / stakes for k in range(stakes + 1)]
            for v in spots:
                s.bar((0, v, 0), (0, v, 1.2 + rng.uniform(-0.05, 0.1)), 0.08, HAZEL.toned(0.8))
            for row in range(9):
                z = 0.1 + 0.115 * row
                tone = HAZEL.toned(rng.uniform(0.86, 1.18))
                for k in range(stakes):
                    side = 0.055 if (k + row) % 2 else -0.055
                    a, b = (0.0, spots[k], z), (0.0, spots[k + 1], z)
                    middle = (
                        side * 1.6,
                        (spots[k] + spots[k + 1]) / 2,
                        z + rng.uniform(-0.01, 0.01),
                    )
                    s.bar(a, middle, 0.075, tone, 0.1)
                    s.bar(middle, b, 0.075, tone, 0.1)
        if gate:
            with s.placed(0, -GATE / 2 + 0.05, 0, -58):
                for k in range(4):
                    s.bar((0, 0.0, 0.2 + 0.25 * k), (0, GATE - 0.1, 0.2 + 0.25 * k), 0.06, HAZEL)
                for k in range(5):
                    v = 0.04 + (GATE - 0.2) * k / 4
                    s.bar((0, v, 0.05), (0, v, 1.1), 0.06, HAZEL.toned(0.85))


def wattle_gate(s: Scene, look: int = 0) -> None:
    wattle(s, look, True)


def hedge(s: Scene, look: int = 0, gate: bool = False) -> None:
    """A clipped hedge, its top a little rounded."""
    rng = random.Random(12 + look)
    for low, up in _sides(gate):
        steps = max(2, round((up - low) / 0.85))
        sections = []
        for k in range(steps + 1):
            v = low + (up - low) * k / steps
            fat = 1 + rng.uniform(-0.07, 0.07) if 0 < k < steps else 1.0
            profile = ((0.42, 0.0), (0.5, 0.55), (0.46, 1.1), (0.24, 1.32), (-0.24, 1.32))
            profile += ((-0.46, 1.1), (-0.5, 0.55), (-0.42, 0.0))
            sections.append([(u * fat, v, z * fat) for u, z in profile])
        ends: tuple[Paint | None, Paint | None] = (LEAVES, LEAVES) if gate else (None, None)
        loft(s, sections, _leafy, ends)
    if gate:
        for v in (-GATE / 2, GATE / 2):
            s.box((-0.1, 0.1), (v - 0.1, v + 0.1), (0, 1.45), GREY_OAK)
        _barred_gate(s, 1.05, WHITE)


def _leafy(_i: int, _j: int, way: Vec) -> Paint:
    return LEAVES.toned(1.0 + 0.16 * max(way[2], 0.0))


def hedge_gate(s: Scene, look: int = 0) -> None:
    hedge(s, look, True)


def _barred_gate(s: Scene, high: float, paint: Paint) -> None:
    """A gate of bars standing ajar."""
    with s.thin(), s.placed(0, -GATE / 2 + 0.1, 0, -55):
        long = GATE - 0.2
        for k in range(4):
            z = 0.16 + (high - 0.22) * k / 3
            s.bar((0, 0, z), (0, long, z), 0.05, paint, 0.1)
        for v in (0.03, long / 2, long - 0.03):
            s.bar((0, v, 0.08), (0, v, high), 0.07, paint)
        s.bar((0, 0.03, 0.16), (0, long, high - 0.08), 0.05, paint)


def dry_wall(s: Scene, look: int = 0, gate: bool = False) -> None:
    """A wall of dry stone under coping stones set on edge, moss on some of them."""
    rng = random.Random(27 + look)
    for low, up in _sides(gate):
        s.box((-0.28, 0.28), (low, up), (0, 0.92), STONES, STONES.toned(1.1))
        v = low
        while v < up - 0.05:
            long = min(rng.uniform(0.2, 0.36), up - v)
            tone = rng.uniform(0.84, 1.14)
            paint = Paint((132, 138, 104)) if rng.random() < 0.18 else Paint((176, 168, 152))
            high = rng.uniform(1.08, 1.22)
            s.box((-0.31, 0.31), (v, v + long - 0.03), (0.9, high), paint.toned(tone))
            v += long
    if gate:
        for v in (-GATE / 2 - 0.12, GATE / 2 + 0.12):
            s.box((-0.3, 0.3), (v - 0.3, v + 0.3), (0, 1.4), STONES)
            s.box((-0.37, 0.37), (v - 0.37, v + 0.37), (1.4, 1.54), Paint((196, 188, 170)))
        _barred_gate(s, 1.1, GREY_OAK)


def dry_wall_gate(s: Scene, look: int = 0) -> None:
    dry_wall(s, look, True)


def rails(s: Scene, look: int = 0, gate: bool = False) -> None:
    """Split rails let into oak posts."""
    rng = random.Random(33 + look)
    for low, up in _sides(gate):
        posts = max(1, round((up - low) / 2.3))
        for k in range(posts + 1):
            v = low + (up - low) * k / posts
            s.box((-0.1, 0.1), (v - 0.11, v + 0.11), (0, 1.32), GREY_OAK, GREY_OAK.toned(1.15))
        for z in (0.34, 0.68, 1.02):
            for k in range(posts):
                a, b = low + (up - low) * k / posts, low + (up - low) * (k + 1) / posts
                sag = rng.uniform(-0.03, 0.03)
                s.bar(
                    (0, a, z + sag),
                    (0, b, z - sag),
                    0.09,
                    GREY_OAK.toned(rng.uniform(0.9, 1.1)),
                    0.15,
                )
    if gate:
        _barred_gate(s, 1.15, GREY_OAK)


def rails_gate(s: Scene, look: int = 0) -> None:
    rails(s, look, True)


def chains(s: Scene, look: int = 0, gate: bool = False) -> None:
    """Cast-iron posts along a square with chains hanging between them."""
    iron = Paint((56, 62, 60))
    every = LENGTH / 3
    for k in (-1, 0, 1) if not gate else (-1, -0.5, 0.5, 1):
        v = every * k
        s.lathe(
            [
                (0, 0.16),
                (0.12, 0.16),
                (0.2, 0.1),
                (0.95, 0.085),
                (1.02, 0.14),
                (1.12, 0.12),
                (1.28, 0.02),
            ],
            iron,
            at=(0.0, v),
            sides=8,
        )
    spans = (
        ((-1.5, -1), (-1, 0), (0, 1), (1, 1.5))
        if not gate
        else ((-1.5, -1), (-1, -0.5), (0.5, 1), (1, 1.5))
    )
    with s.thin():
        for a, b in spans:
            # A chain hangs lowest halfway between posts, so the half ones at the ends run on into
            # those of the next length.
            points = []
            for n in range(7):
                at = a + (b - a) * n / 6
                share = at - math.floor(at)
                low = (
                    0.36 * 4 * share * (1 - share) if b - a == 1 or 1.5 in (abs(a), abs(b)) else 0.1
                )
                points.append((0.0, at * every, 0.98 - low))
            for one, two in itertools.pairwise(points):
                s.bar(one, two, 0.055, iron)


def chains_gate(s: Scene, look: int = 0) -> None:
    chains(s, look, True)


def railings(s: Scene, look: int = 0, gate: bool = False) -> None:
    """Iron railings on a low plinth of stone, spiked, with a gilt-topped post now and then, and
    stone piers with lamps either side of a gate."""
    iron, stone = Paint((44, 52, 50)), Paint((190, 182, 166), Stuff.ASHLAR)
    for low, up in _sides(gate, 3.2):
        s.box((-0.16, 0.16), (low, up), (0, 0.34), stone, stone.toned(1.1))
        with s.thin():
            for z in (0.5, 1.36):
                s.box((-0.03, 0.03), (low, up), (z, z + 0.06), iron)
            count = round((up - low) / 0.3)
            for k in range(count + 1):
                v = low + (up - low) * k / count
                tall = k % 8 == 4
                s.bar((0, v, 0.34), (0, v, 1.72 if tall else 1.56), 0.075 if tall else 0.042, iron)
                s.lathe(
                    [
                        (1.72 if tall else 1.56, 0.06 if tall else 0.045),
                        (1.92 if tall else 1.7, 0.004),
                    ],
                    Paint((206, 168, 84)) if tall else iron,
                    at=(0, v),
                    sides=5,
                )
    if gate:
        for v in (-1.85, 1.85):
            s.box((-0.3, 0.3), (v - 0.3, v + 0.3), (0, 2.0), stone)
            s.box((-0.38, 0.38), (v - 0.38, v + 0.38), (2.0, 2.16), Paint((206, 200, 184)))
            s.lathe([(2.16, 0.08), (2.34, 0.06)], iron, at=(0, v), sides=6)
            ball(s, 0, v, 2.52, 0.2, Paint((250, 234, 184)), 9)
            turn = -70 if v < 0 else 70
            with s.thin(), s.placed(0, v * 0.86, 0, turn):
                way = 1 if v < 0 else -1
                for z in (0.2, 1.36):
                    s.bar((0, 0, z), (0, 1.5 * way, z), 0.05, iron)
                for k in range(6):
                    s.bar((0, 0.28 * k * way, 0.1), (0, 0.28 * k * way, 1.5 + 0.06 * k), 0.04, iron)


def railings_gate(s: Scene, look: int = 0) -> None:
    railings(s, look, True)
