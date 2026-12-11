"""Fishermen's places by the shore about 1850, built as lit models in metres
(railroads.ui.pixel.art.lit_scene): a cottage or a net loft in weathered sea blue, white and silver
grey, and before it what its people live by, a clinker-built boat drawn up on the land, nets hung
on poles and fish on a rack to dry, lobster pots, buoys and casks.

Each stands on the map's own grass, trodden bare only where its people walk, and holds no water of
its own, so it looks right whichever way the shore lies. u runs along the front of the house and v
out from it towards the viewer."""

import itertools
import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial

from railroads.ui.pixel.art.farms import _laid
from railroads.ui.pixel.art.harbour import (
    CASEMENT,
    DARK_OAK,
    IRON,
    OAK,
    PINE,
    ROPE,
    SKIN,
    TARRED,
    WEATHERED,
    Wall,
    _out_of,
    ball,
    walls_of,
)
from railroads.ui.pixel.art.lit_scene import Paint, Part, Scene, Stuff, Vec, drawn, lit
from railroads.ui.pixel.art.painter import Painter, Sprite, drawn_at, fineness, ground_turn
from railroads.ui.pixel.art.parts import METRE, SCALE

SEA_BLUE = (92, 134, 158)
BLUE_BOARDS = Paint(SEA_BLUE, Stuff.PLANKS, 0.26)
BLUE_DOOR = Paint((62, 104, 136), Stuff.BOARDS, 0.22)
SILVER_SHINGLES = Paint((176, 176, 168), Stuff.SHINGLES)
TARRED_BOARDS = Paint((72, 68, 66), Stuff.BOARDS, 0.26)
TARRED_HULL = Paint((70, 66, 66), Stuff.TIMBER)
WHITE = Paint((236, 234, 226))
WHITE_BOARDS = Paint((234, 232, 222), Stuff.BOARDS, 0.22)
LIMEWASH = Paint((238, 234, 220), Stuff.PLASTER)
RUBBLE = Paint((152, 146, 134), Stuff.ASHLAR)
SLATES = Paint((92, 104, 122), Stuff.SLATES)
DARK_SLATES = Paint((80, 86, 98), Stuff.SLATES)
OLD_SHAKES = Paint((128, 124, 116), Stuff.SHINGLES)
BRICK = Paint((166, 88, 64), Stuff.BRICK)
POT = Paint((186, 104, 70))
TAN_SAIL = Paint((148, 82, 58), Stuff.CANVAS)
SPAR = Paint((198, 158, 102), Stuff.TIMBER)
BARE = Paint((184, 148, 102), Stuff.TIMBER)
NET = Paint((218, 208, 180))
CORK = Paint((226, 178, 96))
STAVES = Paint((168, 122, 78), Stuff.TIMBER)
OILSKIN = Paint((222, 176, 60))
SILVER = Paint((216, 224, 228))
FISH_BACK = Paint((128, 150, 168))
LATH = Paint((206, 178, 132), Stuff.PLANKS, 0.15)
WICKER = Paint((176, 136, 84), Stuff.PLANKS, 0.11)
BUOYS = (Paint((204, 60, 46)), Paint((236, 232, 220)), Paint((64, 112, 152)), Paint((230, 176, 64)))


# Boats.


def _along_hull(t: float, long: float, wide: float, deep: float) -> tuple[float, ...]:
    """A hull's section `t` of the way from its stern to its bow: how far along u its keel and its
    gunwale lie, its half width, and how high its keel and its gunwale run."""
    full = 1.0
    if t < 0.42:
        full = 0.66 + 0.34 * (1 - (1 - t / 0.42) ** 2)
    if t > 0.46:
        full = 1 - ((t - 0.46) / 0.54) ** 2.3
    low = -long / 2 + 0.18 + (long - 0.80) * t
    high = -long / 2 + long * t
    keel = 0.10 * deep * max(0.0, 1 - t / 0.3) ** 2 + 0.42 * deep * max(0.0, (t - 0.80) / 0.20) ** 2
    sheer = deep * (1 + 0.14 * max(0.0, 1 - t / 0.5) ** 2 + 0.40 * max(0.0, (t - 0.4) / 0.6) ** 2)
    return low, high, wide / 2 * max(full, 0.0), keel, sheer


def _clinker_boat(
    s: Scene,
    strakes: Sequence[Paint],
    long: float = 8.0,
    wide: float = 2.75,
    deep: float = 1.12,
) -> None:
    """An open boat standing on its keel, its bow towards u: planks overlapping from keel to
    gunwale in the paints of `strakes`, and within it ribs, a floor of boards and thwarts."""
    stations = [k / 22 for k in range(23)]
    rounds = len(strakes)

    def spot(t: float, g: float, inset: float = 0.0) -> Vec:
        low, high, half, keel, sheer = _along_hull(t, long, wide, deep)
        turn = g * math.pi / 2
        out = max(0.0, half * math.sin(turn) ** 0.86 - inset)
        rise = (1 - math.cos(turn)) ** 0.92
        return low + (high - low) * rise, out, keel + (sheer - keel) * rise + inset * 0.6 * (1 - g)

    for side in (-1.0, 1.0):
        for j, paint in enumerate(strakes):
            g0, g1 = j / rounds, (j + 1) / rounds
            lap = g0 + 0.26 / rounds
            for ga, gb, tone in ((g0, lap, 0.64), (lap, g1, 1.0)):
                for t0, t1 in itertools.pairwise(stations):
                    corners = [spot(t0, ga), spot(t1, ga), spot(t1, gb), spot(t0, gb)]
                    _hull_patch(s, corners, side, paint.toned(tone), 1.0)
        for n, (t0, t1) in enumerate(itertools.pairwise(stations)):
            rib = n % 3 == 1
            for g0, g1, tone in ((0.30, 0.56, 0.36), (0.56, 0.80, 0.50), (0.80, 1.0, 0.72)):
                corners = [spot(t0, g0, 0.07), spot(t1, g0, 0.07)]
                corners += [spot(t1, g1, 0.07), spot(t0, g1, 0.07)]
                _hull_patch(s, corners, side, BARE.toned(tone * (1.35 if rib else 1.0)), -1.0)
            a, b = spot(t0, 1.0, -0.06), spot(t1, 1.0, -0.06)
            c, d = spot(t1, 1.0, 0.12), spot(t0, 1.0, 0.12)
            top = [(u, side * v, z + 0.05) for u, v, z in (a, b, c, d)]
            s.face(top[:3], PINE, (0, 0, 1), (1, 0, 0))
            s.face([top[0], top[2], top[3]], PINE, (0, 0, 1), (1, 0, 0))
            foot = [(u, side * v, z - 0.09) for u, v, z in (a, b)]
            s.face([*foot, top[1], top[0]], PINE.toned(0.92), (0, side, 0))
    floor = [spot(t, 0.46, 0.04) for t in stations[:20]]
    for (u0, v0, _), (u1, v1, _) in itertools.pairwise(floor):
        z = 0.22 * deep
        s.face([(u0, -v0, z), (u1, -v1, z), (u1, v1, z), (u0, v0, z)], BARE.toned(0.30), (0, 0, 1))
    end = [spot(0.0, g) for g in (0.0, 0.25, 0.5, 0.75, 1.0)]
    transom = end + [(u, -v, z) for u, v, z in reversed(end[1:])]
    s.face(transom, strakes[-1], (-1, 0, 0), (0, 1, 0))
    s.face([(u + 0.09, v, z) for u, v, z in transom], BARE.toned(0.7), (1, 0, 0), (0, 1, 0))
    for at in (0.16, 0.36, 0.56, 0.76):
        u, v, z = spot(at, 0.82, 0.05)
        s.box((u - 0.17, u + 0.17), (-v, v), (z - 0.07, z), PINE)
    stem = [spot(1.0, g) for g in (0.0, 0.3, 0.55, 0.8, 1.0)]
    for p, q in itertools.pairwise([*stem, (stem[-1][0] + 0.02, 0.0, stem[-1][2] + 0.26)]):
        s.bar((p[0] + 0.03, 0.0, p[2]), (q[0] + 0.03, 0.0, q[2]), 0.13, PINE)
    keel = [spot(t, 0.0) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0)]
    for p, q in itertools.pairwise(keel):
        s.bar((p[0], 0.0, p[2] - 0.05), (q[0], 0.0, q[2] - 0.05), 0.13, DARK_OAK)


def _hull_patch(
    s: Scene, corners: Sequence[Vec], side: float, paint: Paint, outward: float
) -> None:
    """A patch of a hull's skin on one `side` of it, seen from outside, or from within with
    `outward` -1."""
    flat = [(u, side * v, z) for u, v, z in corners]
    for three in ((flat[0], flat[1], flat[2]), (flat[0], flat[2], flat[3])):
        normal = _out_of(*three, side * outward)
        if normal is not None:
            s.face(three, paint, normal, (1, 0, 0))


def _drawn_up(s: Scene, build: Callable[[Scene], None], heel: float) -> None:
    """A boat drawn up on the land over logs, lying over on its bilge by `heel` degrees, towards
    +v if they are below nought."""
    for at, turn in ((-2.3, 94), (0.1, 87), (2.3, 92)):
        with s.placed(at, 0.0, 0.0, turn):
            _log(s, 2.2, 0.17)
    with s.placed(0.0, 0.0, 0.34, roll=heel):
        build(s)


def _log(s: Scene, long: float, radius: float) -> None:
    """A round pole lying along u."""
    ring = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(9)]
    sections = [
        [(u, radius * c, radius + radius * h) for c, h in ring] for u in (-long / 2, long / 2)
    ]
    s.skin(sections, WEATHERED, (0.0, radius))
    for end, way in ((0, -1.0), (1, 1.0)):
        s.face(sections[end][:-1], Paint((206, 176, 130)), (way, 0, 0), (0, 1, 0))


def _oars(s: Scene, long: float) -> None:
    """Two oars lying along a boat's thwarts."""
    for side in (-0.30, 0.34):
        s.bar((-long / 2, side, 0.0), (long / 2 - 0.8, side * 0.8, 0.03), 0.08, PINE)
        s.bar((long / 2 - 0.8, side * 0.8, 0.03), (long / 2, side * 0.76, 0.04), 0.22, PINE, 0.05)


def _lug_sail(s: Scene, mast: float) -> None:
    """A mast with its tan lugsail hoisted to dry, peaked up aft along its yard and hanging slack
    in folds, its cloths each bleached their own way and one of them patched."""
    s.lathe([(0.3, 0.13), (mast, 0.07)], SPAR, SPAR, sides=8)
    throat, peak = (1.15, mast - 2.15), (-3.1, mast - 0.1)
    tack, clew = (1.25, 1.75), (-3.2, 2.15)
    s.bar(
        (throat[0] + 0.3, 0.2, throat[1] - 0.14), (peak[0] - 0.3, 0.2, peak[1] + 0.14), 0.14, SPAR
    )
    cloths, down = 12, 8

    def cloth(i: int, j: int) -> Vec:
        a, b = i / cloths, j / down
        head = [throat[k] + (peak[k] - throat[k]) * a for k in range(2)]
        foot = [tack[k] + (clew[k] - tack[k]) * a for k in range(2)]
        foot[1] += 0.34 * math.sin(math.pi * a) + 0.09 * math.sin(a * 19)
        u, z = (head[k] + (foot[k] - head[k]) * b for k in range(2))
        slack = math.sin(math.pi * a) * math.sin(math.pi * min(1.0, b * 1.1))
        return u, 0.26 + 0.55 * slack + 0.17 * math.sin(a * 15 + b * 1.5) * b, z

    with s.thin():
        for i in range(cloths):
            bleached = (1.0, 1.12, 0.92, 1.04, 0.96, 1.10)[i // 2 % 6]
            for j in range(down):
                corners = [cloth(i, j), cloth(i + 1, j), cloth(i + 1, j + 1), cloth(i, j + 1)]
                patched = (i, j) in ((4, 5), (5, 5), (4, 6), (5, 6))
                paint = TAN_SAIL.toned(1.3 if patched else bleached)
                s.face(corners[:3], paint)
                s.face([corners[0], corners[2], corners[3]], paint)
    s.rope((0.0, 0.0, mast - 0.1), (3.1, 0.0, 1.5), 0.06, ROPE)
    s.rope((clew[0], 0.26, clew[1]), (-4.1, 0.0, 1.25), 0.06, ROPE)


# Nets, fish and gear.


def _net_rack(s: Scene, long: float) -> None:
    """A net hung to dry along u between four tall poles, sagging in swags from one to the next,
    with corks strung along its head rope."""
    high, deep, bays, mesh = 3.1, 2.1, 3, 0.36
    for k in range(bays + 1):
        at = -long / 2 + long * k / bays
        s.bar((at, 0.0, 0.0), (at + 0.06 * (-1) ** k, 0.0, high + 0.4), 0.15, WEATHERED)
    rows, count = round(deep / mesh), round(long / mesh)
    step = long / count

    def knot(u: float, row: int) -> Vec:
        t, down = min(1.0, max(0.0, u / long + 0.5)), row / rows
        part = (t * bays) % 1.0
        head = high - 0.9 * (1 - (2 * part - 1) ** 2)
        out = 0.10 + 0.34 * down + 0.16 * math.sin(t * bays * 3 * math.pi) * down
        return u, out, max(0.08, head - deep * down * (1 - 0.10 * math.sin(t * 31)))

    for row in range(rows):
        for k in range(count + 1):
            u = -long / 2 + step * (k + 0.5 * (row % 2))
            for v in (u - 0.5 * step, u + 0.5 * step):
                if u <= long / 2 + 0.01 and -long / 2 - 0.01 <= v <= long / 2 + 0.01:
                    s.rope(knot(u, row), knot(v, row + 1), 0.05, NET.toned(0.94 + 0.12 * (k % 2)))
    for k in range(count):
        a, b = -long / 2 + step * k, -long / 2 + step * (k + 1)
        for row in (0, rows):
            s.rope(knot(a, row), knot(b, row), 0.10, NET.toned(0.7))
        if k % 2 == 0:
            ball(s, *knot((a + b) / 2, 0), 0.15, CORK, 6)


def _net_heap(s: Scene, long: float, wide: float, high: float) -> None:
    """A net flaked down in a low heap along u, its meshes showing over its folds and its corks
    on top."""
    across, along = 8, 9

    def spot(i: int, j: int) -> Vec:
        a, b = i / along, j / across
        full = math.sin(math.pi * (0.12 + 0.76 * a)) ** 0.6
        turn = math.pi * b
        fold = 1 + 0.10 * math.sin(i * 2.4 + j * 1.7)
        return (
            long * (a - 0.5),
            wide / 2 * full * math.cos(turn) * fold,
            high * full * math.sin(turn) ** 0.8 * fold,
        )

    s.skin([[spot(i, j) for j in range(across + 1)] for i in range(along + 1)], NET.toned(0.62))
    for i in range(along):
        for j in range(1, across - 1):
            for k in (j, j + 1):
                u, v, z = spot(i, j)
                x, y, w = spot(i + 1, k)
                s.rope((u, v, z + 0.03), (x, y, w + 0.03), 0.05, NET.toned(0.96))
    for i in range(1, along, 2):
        u, v, z = spot(i, across // 2 + (-1) ** (i // 2))
        ball(s, u, v, z + 0.05, 0.15, CORK, 6)


def _fish(s: Scene, tone: float, long: float) -> None:
    """A fish hung by its tail from z = 0, flat across u, its back darker than its belly; drawn
    half as big again as a cod, so it can be seen."""
    wide = 0.52
    profile = ((0.16, 0.07), (0.30, 0.26), (0.52, 0.50), (0.74, 0.46), (0.90, 0.28), (1.0, 0.06))
    with s.thin():
        for (d0, w0), (d1, w1) in itertools.pairwise(profile):
            z0, z1, a0, a1 = -long * d0, -long * d1, wide * w0, wide * w1
            for left, right, paint in ((-1.0, 0.25, SILVER), (0.25, 1.0, FISH_BACK)):
                s.face(
                    [
                        (left * a0, 0.0, z0),
                        (right * a0, 0.0, z0),
                        (right * a1, 0.0, z1),
                        (left * a1, 0.0, z1),
                    ],
                    paint.toned(tone),
                )
        tail = [(-wide * 0.40, 0.0, 0.04), (wide * 0.40, 0.0, 0.04), (0.0, 0.0, -long * 0.20)]
        s.face(tail, SILVER.toned(tone * 0.86))


def _fish_rack(s: Scene, long: float, seed: int) -> None:
    """A rack of poles between trestles, fish hung from them by their tails in two rows to dry
    in the wind."""
    rng = random.Random(seed)
    for at in (-long / 2, long / 2):
        for side in (-1.0, 1.0):
            s.bar((at, side * 1.0, 0.0), (at, -side * 0.14, 2.95), 0.14, WEATHERED)
        s.bar((at, -0.75, 0.75), (at, 0.75, 0.75), 0.10, WEATHERED)
    for side, high in ((-0.34, 2.66), (0.46, 2.06)):
        s.bar((-long / 2 - 0.4, side, high), (long / 2 + 0.4, side, high), 0.12, WEATHERED)
        count = round(long / 0.62)
        for k in range(count):
            u = -long / 2 + long * (k + 0.5) / count
            with s.placed(u, side + 0.09, high - 0.03, rng.uniform(-14, 14)):
                _fish(s, rng.uniform(0.94, 1.08), rng.uniform(1.35, 1.6))


def _catch(s: Scene, radius: float) -> None:
    """Silver fish heaped `radius` metres round, tails and bellies showing."""
    s.lathe([(0.0, radius), (0.2, radius * 0.3)], FISH_BACK.toned(0.8), FISH_BACK, sides=10)
    long, half = radius * 0.72, radius * 0.25
    for k in range(7):
        turn, out = 51 * k, radius * 0.45 if k else 0.0
        at = out * math.cos(math.radians(turn)), out * math.sin(math.radians(turn))
        with s.placed(*at, 0.15 if k else 0.25, turn + 62), s.thin():
            s.face(
                [(-long, 0.0, 0.0), (0.0, -half, 0.03), (long, 0.0, 0.0), (0.0, half, 0.03)],
                SILVER.toned(0.94 + 0.05 * (k % 3)),
                (0, 0, 1),
            )


def _cask(s: Scene, size: float, catch: bool = False) -> None:
    """A cask standing on its end, its lid on, or open and full of fish."""
    r, h = 0.42 * size, 1.1 * size
    s.lathe([(0.0, r * 0.84), (h / 2, r), (h, r * 0.84)], STAVES, STAVES.toned(0.86), sides=12)
    for at in (0.16, 0.84):
        s.lathe([(h * at - 0.05, r * 0.93), (h * at + 0.05, r * 0.93)], IRON, sides=12)
    if catch:
        with s.placed(0.0, 0.0, h):
            _catch(s, r * 0.8)


def _lobster_pot(s: Scene, tone: float) -> None:
    """A lobster pot of laths over three bows."""
    ring = [(math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)) for k in range(7)]
    long, half, high = 1.15, 0.40, 0.58
    ends = (-long / 2, long / 2)
    sections = [[(u, half * c, high * z) for c, z in ring] for u in ends]
    s.skin(sections, LATH.toned(tone), (0.0, 0.0))
    for section in sections:
        s.face(section, Paint((70, 62, 54)))
    for u in (-long / 2, 0.0, long / 2):
        for (c0, z0), (c1, z1) in itertools.pairwise(ring):
            s.rope(
                (u, half * 1.03 * c0, high * 1.03 * z0),
                (u, half * 1.03 * c1, high * 1.03 * z1),
                0.08,
                PINE.toned(tone * 0.9),
            )


def _pots(s: Scene, seed: int) -> None:
    """Three lobster pots side by side with two on top of them, and two buoys."""
    rng = random.Random(seed)
    for row in range(2):
        for k in range(3 - row):
            with s.placed(
                rng.uniform(-0.08, 0.08),
                (k - (2 - row) / 2) * 0.86,
                row * 0.56,
                rng.uniform(-6, 6),
            ):
                _lobster_pot(s, rng.uniform(0.9, 1.08))
    for k, v in enumerate((0.55, 0.05)):
        with s.placed(0.86, v, 0.17, 20 - 50 * k, lean=90):
            _buoy(s, BUOYS[2 * k], BUOYS[1], 1.25)


def _basket(s: Scene, size: float = 1.0) -> None:
    """A wicker basket heaped with fish."""
    with s.placed(scale=size):
        s.lathe([(0.0, 0.36), (0.5, 0.48)], WICKER, sides=12)
        with s.placed(0.0, 0.0, 0.45):
            _catch(s, 0.45)


def _buoy(s: Scene, colour: Paint, band: Paint, size: float) -> None:
    """A painted wooden buoy hung by its line from z = 0."""
    r, h = 0.17 * size, 0.62 * size
    s.lathe([(-h, 0.03), (-h * 0.82, r), (-h * 0.5, r)], band, sides=8)
    s.lathe([(-h * 0.5, r), (-h * 0.22, r * 0.9), (-h * 0.05, 0.04)], colour, sides=8)


def _anchor(s: Scene) -> None:
    """An iron anchor with a wooden stock, standing on its crown."""
    s.bar((0.0, 0.0, 0.0), (0.0, 0.0, 2.0), 0.13, IRON)
    arc = [
        (0.78 * math.sin(a), 0.62 - 0.62 * math.cos(a))
        for a in (math.radians(d) for d in (-78, -52, -26, 0, 26, 52, 78))
    ]
    for (u0, z0), (u1, z1) in itertools.pairwise(arc):
        s.bar((u0, 0.0, z0), (u1, 0.0, z1), 0.13, IRON)
    for u, z in (arc[0], arc[-1]):
        with s.placed(u, 0.0, z):
            s.bar((-0.16, 0.0, -0.12), (0.16, 0.0, 0.14), 0.24, IRON, 0.08)
    s.bar((0.0, -0.75, 1.72), (0.0, 0.75, 1.72), 0.15, OAK)
    ring = [
        (0.17 * math.cos(math.pi * k / 4), 2.15 + 0.17 * math.sin(math.pi * k / 4))
        for k in range(9)
    ]
    for (u0, z0), (u1, z1) in itertools.pairwise(ring):
        s.bar((u0, 0.0, z0), (u1, 0.0, z1), 0.07, IRON)


def _fisherman(s: Scene) -> None:
    """A fisherman in yellow oilskins, sea boots and a sou'wester, facing along u."""
    for side in (-0.12, 0.12):
        s.box((-0.09, 0.12), (side - 0.09, side + 0.09), (0.0, 0.75), TARRED)
    s.lathe([(0.62, 0.30), (1.1, 0.24), (1.5, 0.21)], OILSKIN, OILSKIN, sides=10)
    for side in (-0.29, 0.29):
        s.bar((0.0, side * 0.86, 1.44), (0.16, side * 1.06, 0.86), 0.14, OILSKIN.toned(0.9))
    s.lathe([(1.48, 0.12), (1.6, 0.15), (1.76, 0.13)], SKIN, SKIN, sides=8)
    s.lathe([(1.72, 0.28), (1.80, 0.17), (1.94, 0.08)], OILSKIN, OILSKIN, sides=10)


def _gull(s: Scene) -> None:
    """A gull standing with its head towards u, nearly twice its size so it can be seen."""
    with s.placed(scale=1.75), s.thin():
        for side in (-0.04, 0.04):
            s.bar((0.0, side, 0.0), (0.0, side, 0.10), 0.02, CORK)
        rings = [(-0.30, 0.13, 0.015), (-0.14, 0.16, 0.07), (0.04, 0.17, 0.085), (0.16, 0.20, 0.06)]
        circle = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(9)]
        body = [[(u, r * c, z + r * h) for c, h in circle] for u, z, r in rings]
        grey = Paint((168, 178, 188))
        white = Paint((244, 244, 240))
        s.skin(body, lambda i, j: grey if i < 2 and 1 <= j <= 2 else white, (0.0, 0.16))
        ball(s, 0.20, 0.0, 0.27, 0.06, white, 8)
        s.bar((0.24, 0.0, 0.265), (0.34, 0.0, 0.25), 0.03, CORK)


def _fish_vane(s: Scene) -> None:
    """A silver fish turning on a rod over a roof."""
    high = 1.2
    s.lathe([(0.0, 0.05), (high, 0.03)], IRON, sides=6)
    outline = [(-0.40, 0.0), (-0.1, 0.22), (0.30, 0.24), (0.66, 0.10), (0.80, 0.0)]
    body = outline + [(u, -z) for u, z in reversed(outline[1:-1])]
    for side in (-0.03, 0.03):
        s.face([(u, side, high + 0.12 + z) for u, z in body], Paint((226, 232, 234)), (0, side, 0))
        s.face(
            [(u, side, high + 0.12 + z) for u, z in ((-0.34, 0.0), (-0.78, 0.28), (-0.78, -0.28))],
            Paint((196, 208, 216)),
            (0, side, 0),
        )


# Houses.


def _trimmed_gable(
    s: Scene,
    half_u: float,
    half_v: float,
    eaves: float,
    ridge: float,
    roof: Paint,
    wall: Paint,
    ridge_paint: Paint,
) -> None:
    """A pitched roof along u with white bargeboards up its gables and a capped ridge."""
    over, ends = 0.38, 0.32
    s.thing()
    s.gable((-half_u, half_u), (-half_v, half_v), (eaves, ridge), roof, wall, over, ends)
    fall = (ridge - eaves) / half_v
    for end in (-1.0, 1.0):
        at = end * (half_u + ends + 0.02)
        for side in (-1.0, 1.0):
            foot = (at, side * (half_v + over), eaves - over * fall - 0.12)
            s.bar(foot, (at, 0.0, ridge - 0.10), 0.08, WHITE, 0.26)
    s.box((-half_u - ends, half_u + ends), (-0.15, 0.15), (ridge - 0.07, ridge + 0.12), ridge_paint)


def _corner_boards(walls: Sequence[Wall], low: float, eaves: float) -> None:
    """White boards up the corners of a timber house, to just under its eaves."""
    for wall in walls:
        for at in (0.0, wall.long - 0.2):
            wall.patch((at, at + 0.2), (low, eaves - 0.12), WHITE, 0.05)


def _chimney(s: Scene, u: float, ridge: float, stone: Paint) -> None:
    """A chimney standing on a ridge at `u` along it, with a capping course and a clay pot."""
    half_u, half_v, top = 0.42, 0.378, ridge + 1.15
    s.box((u - half_u, u + half_u), (-half_v, half_v), (ridge - 0.7, top), stone)
    s.box(
        (u - half_u - 0.08, u + half_u + 0.08),
        (-half_v - 0.08, half_v + 0.08),
        (top - 0.28, top - 0.10),
        stone.toned(0.92),
    )
    s.lathe([(top, 0.17), (top + 0.55, 0.13)], POT, Paint((46, 38, 36)), at=(u, 0.0), sides=8)


def _planked_door(
    wall: Wall, middle: float, low: float, wide: float, high: float, leaf: Paint, frame: Paint
) -> None:
    """A door of boards hung on two iron straps, in a painted frame."""
    wall.patch(
        (middle - wide / 2 - 0.13, middle + wide / 2 + 0.13), (low, low + high + 0.13), frame, 0.05
    )
    wall.patch((middle - wide / 2, middle + wide / 2), (low + 0.03, low + high), leaf, 0.08)
    for at in (low + 0.42, low + high - 0.42):
        wall.patch((middle - wide / 2, middle + wide * 0.22), (at, at + 0.09), IRON, 0.10)


def _leaning_oars(wall: Wall, at: float) -> None:
    """Two oars leaning on a wall, blades up."""
    for foot, head in ((at - 0.15, at + 0.12), (at + 0.35, at + 0.02)):
        low, high = wall.spot(foot, 0.0, 0.85), wall.spot(head, 2.25, 0.14)
        tip = wall.spot(head + (head - foot) * 0.24, 2.8, 0.06)
        wall.s.bar(low, high, 0.08, PINE)
        wall.s.bar(high, tip, 0.2, PINE, 0.07)


def _blue_cottage(s: Scene) -> None:
    """A cottage of weatherboards painted sea blue, faded by salt, on a footing of rubble: white
    corners, window frames and door, a slate roof with a loft window in its gable, a silver fish
    for a vane, and buoys and oars by the door."""
    hu, hv, eaves, ridge = 4.2, 2.7, 3.05, 5.7
    s.box((-hu - 0.08, hu + 0.08), (-hv - 0.08, hv + 0.08), (0.0, 0.38), RUBBLE)
    s.box((-hu, hu), (-hv, hv), (0.38, eaves), BLUE_BOARDS)
    walls = walls_of(s, hu, hv)
    _corner_boards(walls, 0.38, eaves)
    front, end = walls[0], walls[1]
    _planked_door(front, 4.55, 0.36, 1.0, 2.05, WHITE_BOARDS, BLUE_DOOR)
    front.block((3.85, 5.25), (0.0, 0.30), 0.75, RUBBLE)
    for at in (2.2, 6.7):
        front.window(at, 1.12, 1.05, 1.15, CASEMENT, BLUE_DOOR, WHITE)
    end.window(2.7, 1.12, 1.05, 1.15, CASEMENT, None, WHITE)
    _trimmed_gable(s, hu, hv, eaves, ridge, SLATES, BLUE_BOARDS, SLATES.toned(1.18))
    with s.placed(hu + 0.03, 0.0, 3.45):
        gable = Wall(s, (0.0, 0.6), (0.0, -0.6))
        gable.window(0.6, 0.0, 0.85, 0.95, CASEMENT, None, WHITE)
    _leaning_oars(front, 0.75)
    _chimney(s, -2.7, ridge, BRICK)
    with s.placed(2.9, 0.0, ridge + 0.1, -12):
        _fish_vane(s)
    for k, at in enumerate((5.55, 5.80, 5.62)):
        u, v, _ = front.spot(at, 0.0, 0.2)
        with s.placed(u, v, 2.35 - 0.36 * k):
            _buoy(s, BUOYS[(2 * k) % 4], BUOYS[1 if k != 1 else 2], 1.0)


def _lean_to(s: Scene, long: float, deep: float, high: float, low: float) -> None:
    """A tarred shed leaning on a wall at u = 0, its roof falling towards u, its front at v = 0
    with a door in it."""
    s.box((0.0, long), (-deep, 0.0), (0.0, low), TARRED_BOARDS)
    for v, way in ((0.0, 1.0), (-deep, -1.0)):
        s.face([(0.0, v, low), (long, v, low), (0.0, v, high)], TARRED_BOARDS, (0, way, 0))
    front = Wall(s, (0.0, 0.0), (long, 0.0))
    _planked_door(front, 1.15, 0.05, 0.95, 1.72, BLUE_DOOR.toned(1.1), WHITE)
    s.thing()
    fall = (high - low) / long
    out = long + 0.3
    a, b = -deep - 0.25, 0.3
    s.face(
        [
            (0.0, a, high + 0.12),
            (out, a, high + 0.12 - out * fall),
            (out, b, high + 0.12 - out * fall),
            (0.0, b, high + 0.12),
        ],
        OLD_SHAKES,
        (fall, 0, 1),
        (0, 1, 0),
    )
    s.face(
        [
            (0.0, b, high),
            (out, b, high - out * fall),
            (out, b, high + 0.12 - out * fall),
            (0.0, b, high + 0.12),
        ],
        OLD_SHAKES.toned(0.6),
        (0, 1, 0),
    )
    s.face(
        [
            (out, a, high - out * fall),
            (out, b, high - out * fall),
            (out, b, high + 0.12 - out * fall),
            (out, a, high + 0.12 - out * fall),
        ],
        OLD_SHAKES.toned(0.6),
        (1, 0, 0),
    )


def _white_cottage(s: Scene) -> None:
    """A low cottage of limewashed stone, tarred along its foot, with sea-blue door and shutters
    and raised white gables either end of a dark slate roof, a chimney on each."""
    hu, hv, eaves, ridge = 4.3, 2.6, 2.75, 5.4
    s.box((-hu, hu), (-hv, hv), (0.0, eaves), LIMEWASH)
    walls = walls_of(s, hu, hv)
    for wall in walls:
        wall.patch((0.0, wall.long), (0.0, 0.42), Paint((58, 58, 62), Stuff.PLASTER), 0.05)
    front, end = walls[0], walls[1]
    _planked_door(front, 3.6, 0.06, 1.05, 2.05, BLUE_DOOR, WHITE)
    front.block((2.95, 4.25), (0.0, 0.16), 0.6, RUBBLE)
    for at in (1.55, 6.3):
        front.window(at, 1.0, 1.0, 1.05, CASEMENT, BLUE_DOOR, RUBBLE)
    end.window(2.6, 1.0, 0.95, 1.05, CASEMENT, None, RUBBLE)
    s.gable((-hu, hu), (-hv, hv), (eaves, ridge), DARK_SLATES, LIMEWASH, 0.28, -0.22)
    for side in (-1.0, 1.0):
        u = side * (hu + 0.02)
        s.face(
            [(u, -hv, 0.42), (u, hv, 0.42), (u, hv, eaves), (u, 0.0, ridge), (u, -hv, eaves)],
            LIMEWASH,
            (side, 0, 0),
        )
    fall = (ridge - eaves) / hv
    for end_at in (-hu + 0.12, hu - 0.12):
        for side in (-1.0, 1.0):
            foot = (end_at, side * (hv + 0.22), eaves - 0.22 * fall + 0.10)
            s.bar(foot, (end_at, 0.0, ridge + 0.16), 0.42, LIMEWASH, 0.30)
    s.box((-hu + 0.3, hu - 0.3), (-0.16, 0.16), (ridge - 0.06, ridge + 0.12), LIMEWASH)
    for at in (-hu + 0.5, hu - 0.5):
        _chimney(s, at, ridge, LIMEWASH)


def _upturned_boat_shed(s: Scene) -> None:
    """A shed made of an old herring boat turned keel up and sawn across, tarred black, its bow
    away along -u and a boarded front with a sea-blue door where it was cut, at +u."""
    long, half, high = 6.4, 2.05, 2.75
    stations = [k / 12 for k in range(13)]
    arc = 10

    def rib(t: float) -> list[Vec]:
        full = 1 - max(0.0, (0.62 - t) / 0.62) ** 2.2
        up = high * (0.72 + 0.28 * min(1.0, t / 0.5))
        u = -long / 2 + long * t
        return [
            (
                u - 0.5 * (1 - full) * math.sin(math.pi * j / arc),
                half * full * math.cos(math.pi * j / arc),
                up * math.sin(math.pi * j / arc) ** 0.82,
            )
            for j in range(arc + 1)
        ]

    ribs = [rib(t) for t in stations]
    strake = Paint((104, 140, 160), Stuff.TIMBER)

    def planks(i: int, j: int) -> Paint:
        if j in (0, arc - 1):
            return strake
        return TARRED_HULL.toned(0.92 + 0.16 * (j % 2))

    s.skin(ribs, planks, (0.0, 0.3))
    for one, two in itertools.pairwise(ribs):
        for j in range(1, arc):
            s.rope(one[j], two[j], 0.07, TARRED_HULL.toned(0.5))
    keel = [(r[arc // 2][0], 0.0, r[arc // 2][2] + 0.06) for r in ribs]
    for p, q in itertools.pairwise(keel):
        s.bar(p, q, 0.16, WEATHERED, 0.2)
    front = [(u + 0.01, v, z) for u, v, z in ribs[-1]]
    s.face(front, Paint((150, 150, 142), Stuff.BOARDS, 0.26), (1, 0, 0), (0, 1, 0))
    for p, q in itertools.pairwise(ribs[-1]):
        s.bar((p[0] + 0.05, p[1], p[2]), (q[0] + 0.05, q[1], q[2]), 0.12, WHITE)
    cut = Wall(s, (long / 2 + 0.02, 1.0), (long / 2 + 0.02, -1.0))
    _planked_door(cut, 1.0, 0.04, 0.95, 1.85, BLUE_DOOR, WHITE)


def _net_loft(s: Scene) -> None:
    """A net loft of weathered silver shingles with white corners and bargeboards, its gable to
    +u: wide sea-blue doors below, a loading door above them under a hoist beam with a basket of
    fish on its rope, and buoys and oars either side."""
    hu, hv, eaves, ridge = 3.9, 2.9, 3.9, 6.9
    s.box((-hu - 0.06, hu + 0.06), (-hv - 0.06, hv + 0.06), (0.0, 0.34), RUBBLE)
    s.box((-hu, hu), (-hv, hv), (0.34, eaves), SILVER_SHINGLES)
    walls = walls_of(s, hu, hv)
    _corner_boards(walls, 0.34, eaves)
    _trimmed_gable(s, hu, hv, eaves, ridge, OLD_SHAKES, SILVER_SHINGLES, OLD_SHAKES.toned(0.8))
    front = walls[1]
    front.patch((1.35, 4.45), (0.06, 2.66), WHITE, 0.06)
    for a, b in ((1.5, 2.87), (2.93, 4.3)):
        front.patch((a, b), (0.08, 2.52), BLUE_DOOR, 0.09)
        for at in (0.55, 1.95):
            front.patch((a + 0.06, b - 0.06), (at, at + 0.14), BLUE_DOOR.toned(0.72), 0.11)
    front.patch((2.2, 3.6), (3.1, 4.98), WHITE, 0.06)
    front.patch((2.33, 3.47), (3.12, 4.85), BLUE_DOOR, 0.09)
    front.patch((2.87, 2.93), (3.12, 4.85), BLUE_DOOR.toned(0.6), 0.11)
    s.bar((hu - 0.3, 0.0, 5.75), (hu + 1.7, 0.0, 5.75), 0.18, DARK_OAK, 0.24)
    s.rope((hu + 1.5, 0.0, 5.65), (hu + 1.5, 0.0, 3.9), 0.07, ROPE)
    with s.placed(hu + 1.5, 0.0, 3.2):
        _basket(s)
    side = walls[0]
    side.window(1.6, 1.3, 1.0, 1.1, CASEMENT, None, WHITE)
    side.window(5.9, 1.3, 1.0, 1.1, CASEMENT, None, WHITE)
    for k, (at, z) in enumerate(((0.52, 2.95), (0.98, 2.7), (0.6, 2.05), (1.02, 1.8))):
        u, v, _ = front.spot(at, 0.0, 0.2)
        with s.placed(u, v, z):
            _buoy(s, BUOYS[k], BUOYS[(k + 1) % 4], 1.2)
    _leaning_oars(front, 4.95)


# The three places.

BOAT_BLUE = (TARRED, TARRED, Paint((66, 112, 150)), Paint((66, 112, 150)), Paint((238, 236, 226)))
BOAT_WHITE = (
    Paint((150, 58, 44)),
    Paint((150, 58, 44)),
    Paint((236, 234, 224)),
    Paint((236, 234, 224)),
    Paint((62, 108, 144)),
)


def _white_boat(s: Scene) -> None:
    """A white boat with a blue strake and a net heaped in her stern."""
    _clinker_boat(s, BOAT_WHITE)
    with s.placed(-2.7, 0.0, 0.5):
        _net_heap(s, 1.6, 1.8, 0.62)


def _blue_boat(s: Scene) -> None:
    """A blue boat with a white strake, her oars on her thwarts."""
    _clinker_boat(s, BOAT_BLUE, 7.0, 2.4, 1.0)
    with s.placed(0.3, 0.0, 0.92):
        _oars(s, 3.8)


def _sailing_boat(s: Scene) -> None:
    """A lugger drying her tan sail."""
    _clinker_boat(s, BOAT_BLUE, 8.4, 2.8, 1.16)
    with s.placed(1.2, 0.0):
        _lug_sail(s, 7.2)


def _by_the_blue_cottage(s: Scene) -> None:
    with s.placed(-2.4, -5.9):
        _blue_cottage(s)
    with s.placed(1.8, -3.6):
        _lean_to(s, 2.6, 4.4, 2.75, 1.75)
    with s.placed(0.2, 4.2, 0.0, -6):
        _drawn_up(s, _white_boat, -7)
    with s.placed(8.4, -0.4):
        _net_rack(s, 6.6)
    with s.placed(-7.2, 6.0):
        _fish_rack(s, 4.4, 1)
    with s.placed(6.6, 4.6, 0.0, 14):
        _pots(s, 2)
    for u, v, size, catch in (
        (-7.9, -3.2, 1.1, False),
        (-8.7, -2.5, 1.05, False),
        (-7.7, -2.1, 1.0, True),
    ):
        with s.placed(u, v):
            _cask(s, size, catch)
    with s.placed(-3.4, 8.0):
        _basket(s, 1.2)
    with s.placed(-2.0, 8.5):
        _basket(s, 1.1)
    with s.placed(-2.9, -5.9, 5.83, 150):
        _gull(s)
    with s.placed(5.2, 1.5, 0.0, 75, scale=1.15):
        _fisherman(s)


def _by_the_white_cottage(s: Scene) -> None:
    with s.placed(2.6, -6.2):
        _white_cottage(s)
    with s.placed(-6.6, -2.6, 0.0, 90):
        _upturned_boat_shed(s)
    with s.placed(2.2, 4.0, 0.0, 174):
        _drawn_up(s, _blue_boat, 7)
    with s.placed(-4.4, 7.6):
        _net_rack(s, 6.2)
    with s.placed(8.6, -0.6):
        _fish_rack(s, 4.2, 5)
    with s.placed(3.4, 8.2, 0.05, 8, roll=26):
        _anchor(s)
    with s.placed(7.8, 4.0):
        _basket(s, 1.2)
    for u, turn in ((1.9, 158), (3.9, 140)):
        with s.placed(u, -6.2, 5.52, turn):
            _gull(s)


def _by_the_net_loft(s: Scene) -> None:
    with s.placed(-4.4, -4.6, 0.0, 90):
        _net_loft(s)
    with s.placed(4.6, 1.6, 0.0, -4):
        _drawn_up(s, _sailing_boat, -7)
    with s.placed(-6.4, 6.4):
        _fish_rack(s, 4.4, 9)
    with s.placed(2.2, 7.4, 0.0, 12):
        _pots(s, 7)
    with s.placed(0.5, -1.2):
        _cask(s, 1.1)
    with s.placed(1.3, -0.4):
        _cask(s, 1.0, True)
    with s.placed(-4.4, -4.2, 7.02, 150):
        _gull(s)


@dataclass(frozen=True)
class Place:
    """A fisherman's place: what stands there, and where its ground is trodden bare, in rounds of
    earth (u, v, r) `r` metres across."""

    build: Callable[[Scene], None]
    trodden: tuple[tuple[float, float, float], ...]


PLACES = (
    Place(
        _by_the_blue_cottage,
        (
            (-2.0, -1.4, 1.6),
            (-1.6, 0.6, 1.3),
            (0.2, 4.6, 3.0),
            (-2.6, 5.4, 2.2),
            (3.0, 4.4, 2.0),
            (-6.8, 6.4, 2.0),
            (-4.6, 7.2, 1.5),
            (-5.2, 2.8, 1.2),
            (5.4, 1.2, 1.5),
            (8.0, 0.2, 1.7),
        ),
    ),
    Place(
        _by_the_white_cottage,
        (
            (2.0, -2.6, 1.6),
            (2.0, -0.4, 1.4),
            (2.2, 4.4, 2.9),
            (4.6, 4.6, 2.0),
            (-0.6, 4.4, 2.0),
            (-4.0, 2.6, 1.5),
            (-6.4, 1.4, 1.6),
            (-4.4, 7.8, 1.9),
            (4.2, 7.8, 1.5),
            (7.8, 0.4, 1.8),
        ),
    ),
    Place(
        _by_the_net_loft,
        (
            (-4.4, 0.8, 2.2),
            (-3.4, 3.4, 1.8),
            (-6.0, 6.6, 2.0),
            (-0.6, 4.0, 1.9),
            (3.8, 2.4, 2.8),
            (6.4, 2.2, 2.0),
            (2.0, 7.2, 1.5),
        ),
    ),
)


def fishery(look: int) -> Sprite:
    """One of the fishermen's places (PLACES), its model lit and laid over its trodden earth."""
    place = PLACES[look]
    s = Scene()
    place.build(s)
    heading = 45 + ground_turn()
    model = drawn(lit(s, heading), Part.WHOLE)
    with drawn_at(fineness() * SCALE):
        p = Painter(42, 34, (21, 20))
        cos, sin = math.cos(math.radians(heading)), math.sin(math.radians(heading))
        units = math.sqrt(2) * METRE
        blobs = []
        for u, v, r in place.trodden:
            x, y = (cos * u - sin * v) * units, (sin * u + cos * v) * units / 2
            blobs.append((x - r * units, y - r * units / 2, x + r * units, y + r * units / 2))
        _laid(p, blobs, "earth", 0.62, 0.5)
    ground = p.sprite()
    (left, top), (ax, ay) = ground.anchor, model.anchor
    ground.image.alpha_composite(model.image, (left - ax, top - ay))
    return ground


FISHERIES: dict[str, Callable[[], Sprite]] = {
    f"fishery_{look}": partial(fishery, look) for look in range(len(PLACES))
}
