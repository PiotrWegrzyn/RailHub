"""The farmstead of a wheat farm, built as a lit model in metres
(railroads.ui.pixel.art.lit_farmsteads) after a farm on the prairie: a barn painted red and trimmed
in white under a gambrel roof, its loft full of straw, a pair of silos of upright staves and iron
hoops, as the first tower silos were built, and a wagon bringing in the sheaves."""

import itertools
import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art.harbour import Wall, wheel
from railroads.ui.pixel.art.lit_farmsteads import RIGHT, by_right, farmstead
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import lady, lay, ridge, stacked

RED = Paint((176, 52, 42), Stuff.PAINTED, 0.28, 0.14)
DOOR_RED = Paint((164, 46, 38), Stuff.PAINTED, 0.24, 0.08)
TRIM = Paint((242, 238, 228), Stuff.PAINTED, 3.0, 0.06)
PANES = Paint((242, 238, 228), Stuff.WINDOW, 2, 2)
CEDAR = Paint((152, 148, 144), Stuff.SHINGLES)
CEDAR_CAP = Paint((128, 124, 120), Stuff.TIMBER)
FIELDSTONE = Paint((176, 168, 152), Stuff.RUBBLE)
STAVES = Paint((222, 184, 134), Stuff.PAINTED, 0.16)
HOOPS = Paint((74, 68, 64))
ASH = Paint((168, 130, 88), Stuff.TIMBER)
LEATHER = Paint((66, 46, 34))
LOUVRES = Paint((224, 218, 204), Stuff.PLANKS, 0.18)
SHADE = Paint((46, 36, 30))
STRAW = Paint((212, 172, 104), Stuff.STRAW, 0.0, 1.0)
STALK = Paint((222, 186, 112))
SHEAF, EARS = Paint((230, 188, 106)), Paint((240, 196, 96))
# The cut ends of a sheaf's stalks.
BUTTS = Paint((226, 182, 102), Stuff.COAL)
TIE = Paint((150, 112, 62))
WAGON_BLUE = Paint((82, 108, 140), Stuff.PLANKS, 0.2)
WHEEL_RED = Paint((164, 66, 48))
BAY, POINTS, FEATHER = Paint((142, 90, 56)), Paint((52, 40, 34)), Paint((226, 216, 198))

# How many sides what is round is drawn with: so many that no lines show between them.
ROUND, BROAD = 13, 28


# The barn, its ridge running straight back from the field: half its width and its length, how high
# its walls stand, and its roof's outline from the eaves up to the ridge, as how far out from the
# middle and how high.

WIDE, LONG, WALL = 4.5, 5.0, 3.9
GAMBREL = ((WIDE + 0.5, 3.5), (WIDE, 4.2), (2.85, 7.5), (0.0, 9.4))
RIDGE = GAMBREL[-1][1]


def _barn(s: Scene) -> None:
    """The red barn, its gable to the field: painted boards trimmed in white on a foot of
    fieldstone, a pair of braced doors, the loft over them open on its straw, and a row of small
    windows down its side."""
    front = Wall(s, (-WIDE, LONG), (WIDE, LONG))
    side = Wall(s, (WIDE, LONG), (WIDE, -LONG))
    back, far = Wall(s, (WIDE, -LONG), (-WIDE, -LONG)), Wall(s, (-WIDE, -LONG), (-WIDE, LONG))
    up = [(WIDE + u, z) for u, z in GAMBREL[1:]]
    down = [(WIDE - u, z) for u, z in GAMBREL[2:0:-1]]
    lay(front, [(0.0, 0.4), (front.long, 0.4), *up, *down], RED, 0.0)
    for wall in (side, back, far):
        wall.patch((0.0, wall.long), (0.4, WALL + 0.3), RED, 0.0)
    for wall in (front, side):
        wall.block((-0.06, wall.long + 0.06), (0.0, 0.45), 0.08, FIELDSTONE)
        for at in (0.12, wall.long - 0.12):
            wall.patch((at - 0.12, at + 0.12), (0.4, WALL + 0.1), TRIM, 0.05)
    _braced_doors(front, WIDE, 3.8, 3.1)
    _loft(front, WIDE, (4.9, 8.0), 2.7)
    for at in (WIDE - 2.75, WIDE + 2.75):
        _small_window(front, at, 4.9, 0.85)
    for k in range(5):
        _small_window(side, 1.5 + 1.75 * k, 2.0, 0.75)
    _gambrel_roof(s, -LONG - 0.3, LONG + 0.45)
    _ventilator(s, 0.0, -0.6)


def _gambrel_roof(s: Scene, back: float, front: float) -> None:
    """The barn's roof of cedar shingles from `back` to `front`, bent halfway up and kicked out at
    its eaves, white boards along its edges and its underside showing past the gable."""
    for way in (-1.0, 1.0):
        for (a, z0), (b, z1) in itertools.pairwise(GAMBREL):
            u0, u1 = way * a, way * b
            slope = (way * (z1 - z0), 0.0, a - b)
            s.face([(u0, back, z0), (u0, front, z0), (u1, front, z1), (u1, back, z1)], CEDAR, slope)
            low, high = z0 - 0.12, z1 - 0.12
            under = [(u0, LONG, low), (u0, front, low), (u1, front, high), (u1, LONG, high)]
            s.face(under, RED.toned(0.8), (-slope[0], 0.0, -slope[2]))
            s.bar((u0, front, z0 - 0.1), (u1, front, z1 - 0.1), 0.08, TRIM, 0.28)
        out, low = way * GAMBREL[0][0], GAMBREL[0][1]
        s.box((out - 0.04, out + 0.04), (back, front), (low - 0.2, low - 0.01), TRIM)
    ridge(s, (0.0, back, RIDGE + 0.03), (0.0, front, RIDGE + 0.03), CEDAR_CAP, 0.3)


def _braced_doors(wall: Wall, at: float, wide: float, high: float) -> None:
    """A pair of tall red doors, framed and cross-braced in white."""
    low, half = 0.1, wide / 2
    wall.patch((at - half - 0.18, at + half + 0.18), (low, high + 0.2), TRIM, 0.05)
    for a, b in ((at - half, at - 0.03), (at + 0.03, at + half)):
        wall.patch((a, b), (low, high), DOOR_RED, 0.08)
        for foot, head in ((low + 0.2, high - 0.2), (high - 0.2, low + 0.2)):
            wall.slant((a + 0.16, foot), (b - 0.16, head), 0.17, TRIM, 0.11)
        for z in (low + 0.12, high - 0.12):
            wall.patch((a, b), (z - 0.1, z + 0.1), TRIM, 0.12)
        for edge in (a + 0.1, b - 0.1):
            wall.patch((edge - 0.1, edge + 0.1), (low, high), TRIM, 0.12)


def _loft(wall: Wall, at: float, z: Flat, wide: float) -> None:
    """The door of the loft high in the gable, open, loose straw hanging over its sill."""
    (low, high), half = z, wide / 2
    wall.patch((at - half - 0.16, at + half + 0.16), (low - 0.16, high + 0.16), TRIM, 0.05)
    wall.patch((at - half, at + half), (low, high), SHADE, 0.08)
    wall.patch((at - half, at + half), (low, low + 1.5), STRAW.toned(0.82), 0.1)
    rng = random.Random(8)
    for _ in range(230):
        a, top = at + rng.uniform(0.05 - half, half - 0.05), low + rng.uniform(0.0, 1.75)
        turn, long = rng.gauss(-math.pi / 2, 0.75), rng.uniform(0.3, 0.75)
        end = max(at - half - 0.1, min(at + half + 0.1, a + long * math.cos(turn)))
        out, fallen = rng.uniform(0.12, 0.34), max(low - 0.55, top + long * math.sin(turn))
        stalk = STALK.toned(rng.uniform(0.62, 1.12))
        wall.s.rope(wall.spot(a, top, out), wall.spot(end, fallen, out + 0.05), 0.08, stalk)


def _small_window(wall: Wall, at: float, low: float, wide: float) -> None:
    half = wide / 2
    wall.patch((at - half - 0.12, at + half + 0.12), (low - 0.12, low + wide + 0.12), TRIM, 0.05)
    wall.patch((at - half, at + half), (low, low + wide), PANES, 0.08)


def _ventilator(s: Scene, u: float, v: float) -> None:
    """The little louvred box on the ridge that lets the barn breathe."""
    s.box((u - 0.5, u + 0.5), (v - 0.7, v + 0.7), (RIDGE - 0.4, RIDGE + 0.75), LOUVRES)
    stacked(s, u, v, ((RIDGE + 0.75, 0.72, 0.92), (RIDGE + 1.2, 0.0, 0.3)), CEDAR)


# The silos.


def _silo(s: Scene, radius: float, high: float, ladder: float) -> None:
    """A silo of upright staves held by iron hoops, closer together the lower they are, on a ring of
    fieldstone under a low cone of cedar shingles; its ladder runs up in a red boarded shaft to a
    hatch in the roof, `ladder` degrees round from u."""
    s.lathe([(0.0, radius + 0.16), (0.5, radius + 0.12)], FIELDSTONE, FIELDSTONE, sides=BROAD)
    s.lathe([(0.5, radius), (high, radius)], STAVES, sides=BROAD)
    z, apart = 0.75, 0.42
    while z < high - 0.2:
        s.lathe([(z, radius + 0.03), (z + 0.075, radius + 0.03)], HOOPS, sides=BROAD)
        z, apart = z + apart, min(0.95, apart * 1.09)
    cone = [(high - 0.12, radius + 0.3), (high, radius + 0.32), (high + 1.5, 0.22)]
    s.lathe(cone, CEDAR, sides=BROAD)
    s.lathe([(high + 1.45, 0.24), (high + 1.8, 0.2), (high + 2.0, 0.0)], TRIM, sides=ROUND)
    with s.placed(turn=ladder):
        s.box((radius - 0.05, radius + 0.55), (-0.42, 0.42), (0.6, high - 0.3), RED)
        for side in (-0.42, 0.42):
            edge = (radius + 0.47, radius + 0.58), (side - 0.06, side + 0.06)
            s.box(*edge, (0.6, high - 0.3), TRIM)
        s.box((radius - 0.7, radius + 0.3), (-0.5, 0.5), (high - 0.3, high + 0.75), RED)
        hatch = (radius - 1.2, radius + 0.35), (-0.5, 0.5), (high + 0.75, high + 1.2)
        s.gable(*hatch, CEDAR, RED, 0.12, 0.1)


# The wagon and its load, the horse and the straw about the yard.


def _sheaf(s: Scene, rng: random.Random, tone: float = 1.0) -> None:
    """A sheaf of wheat stood on its butts, tied round its middle, wisp by wisp, each wisp of its
    own tone, its ears ragged over it."""
    for k in range(ROUND):
        a, b = math.tau * k / ROUND, math.tau * (k + 1) / ROUND
        middle, wisp = (a + b) / 2, tone * rng.uniform(0.70, 1.16)
        tip = rng.uniform(1.2, 1.46)
        rings = [(0.0, 0.26), (0.46, 0.17), (0.56, 0.17), (0.94, 0.25), (tip, 0.35)]
        for (z0, r0), (z1, r1) in itertools.pairwise(rings):
            corners = [
                (r * math.cos(t), r * math.sin(t), z)
                for r, t, z in ((r0, a, z0), (r0, b, z0), (r1, b, z1), (r1, a, z1))
            ]
            straw = TIE if z0 == 0.46 else (EARS if z0 > 0.9 else SHEAF).toned(wisp)
            s.face(corners, straw, (math.cos(middle), math.sin(middle), (r0 - r1) / (z1 - z0)))
    turns = [math.tau * k / 9 for k in range(9)]
    for z, r, way in ((0.0, 0.26, -1.0), (1.16, 0.3, 1.0)):
        ring = [(r * math.cos(t), r * math.sin(t), z) for t in turns]
        s.face(ring, BUTTS.toned(tone * rng.uniform(0.84, 1.04)), (0.0, 0.0, way))


def _load(s: Scene, long: float, rows: int, seed: int) -> None:
    """Sheaves laid across a wagon with their butts out, row on row, the top ones along it, stalks
    sticking out of them."""
    rng = random.Random(seed)
    for row in range(rows):
        reach = long * (1.0 - 0.07 * row)
        count = round(reach / 0.5)
        for k, side in itertools.product(range(count), (-1.0, 1.0)):
            u = reach * ((k + 0.5) / count - 0.5) + rng.uniform(-0.05, 0.05)
            out = 1.28 - 0.10 * row + rng.uniform(-0.06, 0.06)
            turn, roll = rng.uniform(-6, 6), side * rng.uniform(80, 92)
            with s.placed(u, side * out, 0.22 + 0.4 * row, turn, roll=roll):
                _sheaf(s, rng, rng.uniform(0.9, 1.1))
    for k in range(5):
        u, v = long * (0.2 * k - 0.38), rng.uniform(-0.25, 0.25)
        with s.placed(u, v, 0.2 + 0.4 * rows, rng.uniform(-25, 25), lean=rng.uniform(70, 95)):
            _sheaf(s, rng, rng.uniform(0.95, 1.12))
    for _ in range(60):
        side, high = rng.choice((-1.0, 1.0)), rng.uniform(0.1, 0.4 * rows + 0.3)
        u, v = rng.uniform(-long / 2, long / 2), side * (1.3 - 0.25 * high)
        out, fallen = v + side * rng.uniform(0.05, 0.3), high - rng.uniform(0, 0.4)
        tip = u + rng.uniform(-0.3, 0.3), out, fallen
        s.rope((u, v - 0.3 * side, high), tip, 0.06, STALK.toned(rng.uniform(0.75, 1.12)))


def _wagon(s: Scene) -> None:
    """A harvest wagon loaded high with sheaves, its body blue on red wheels and its rails bowed up
    over the hind ones, and the horse drawing it, towards u."""
    with s.placed(scale=1.1):
        for side in (-0.42, 0.42):
            s.bar((1.9, side, 0.86), (4.7, side, 1.14), 0.09, ASH)
        with s.placed(3.75, 0.0, scale=1.12):
            _horse(s)
        s.box((-2.1, 1.9), (-0.85, 0.85), (0.92, 1.06), WAGON_BLUE)
        s.box((-2.18, -2.08), (-0.85, 0.85), (0.92, 1.5), WAGON_BLUE)
        rail = [(-2.2, 1.45), (-1.8, 1.72), (-1.2, 1.84), (-0.6, 1.66), (0.2, 1.42), (2.0, 1.5)]
        for side in (-1.0, 1.0):
            for (a, z0), (b, z1) in itertools.pairwise(rail):
                s.bar((a, side * 1.02, z0), (b, side * 1.02, z1), 0.12, WAGON_BLUE.toned(1.15))
            wheel(s, -1.25, side, 0.76, 12, WHEEL_RED)
            wheel(s, 1.2, side, 0.6, 10, WHEEL_RED)
        with s.placed(z=1.06):
            _load(s, 4.0, 4, 3)


def _litter(s: Scene, at: Flat, reach: Flat, many: int, seed: int) -> None:
    """Straw dropped about the ground round `at`."""
    rng = random.Random(seed)
    for _ in range(many):
        u, v = at[0] + rng.gauss(0, reach[0]), at[1] + rng.gauss(0, reach[1])
        turn, long = rng.uniform(0, math.pi), rng.uniform(0.2, 0.5)
        c, n = long * math.cos(turn), long * math.sin(turn)
        s.rope((u - c, v - n, 0.03), (u + c, v + n, 0.05), 0.07, STALK.toned(rng.uniform(0.8, 1.1)))


def _limb(s: Scene, way: Sequence[tuple[float, float, float, float]], paint: Paint) -> None:
    """Something round and tapering along the points (u, z, half its width, half its depth) of
    `way`, which lie in the plane v = 0."""
    turns = [math.tau * j / ROUND for j in range(ROUND + 1)]
    rings = []
    for k, (u, z, wide, deep) in enumerate(way):
        (a, c, *_), (b, d, *_) = way[max(0, k - 1)], way[min(len(way) - 1, k + 1)]
        long = math.hypot(b - a, d - c)
        du, dz = deep * (b - a) / long, deep * (d - c) / long
        rings.append(
            [(u - dz * math.sin(t), wide * math.cos(t), z + du * math.sin(t)) for t in turns]
        )
    s.skin(rings, paint)
    for ring in (rings[0], rings[-1]):
        s.face(ring[:-1], paint)


def _horse(s: Scene) -> None:
    """A bay cart horse in its collar, its head towards u, its mane, tail and legs black and its
    fetlocks feathered white."""
    trunk = (
        (-0.99, 1.30, 0.08, 0.12), (-0.90, 1.31, 0.22, 0.26), (-0.72, 1.28, 0.30, 0.35),
        (-0.42, 1.22, 0.33, 0.37), (-0.05, 1.17, 0.34, 0.37), (0.28, 1.18, 0.32, 0.38),
        (0.52, 1.23, 0.28, 0.38), (0.70, 1.28, 0.20, 0.31), (0.80, 1.31, 0.09, 0.16),
    )  # fmt: skip
    neck = (
        (0.46, 1.36, 0.18, 0.34), (0.70, 1.62, 0.14, 0.27),
        (0.90, 1.86, 0.11, 0.20), (1.02, 2.06, 0.10, 0.16),
    )  # fmt: skip
    head = (
        (0.94, 2.12, 0.08, 0.12), (1.08, 2.04, 0.11, 0.16), (1.24, 1.88, 0.09, 0.12),
        (1.40, 1.71, 0.07, 0.09), (1.46, 1.64, 0.05, 0.07),
    )  # fmt: skip
    mane = (
        (0.44, 1.74, 0.05, 0.06), (0.62, 1.92, 0.06, 0.10),
        (0.82, 2.10, 0.06, 0.10), (0.98, 2.24, 0.04, 0.06),
    )  # fmt: skip
    tail = (
        (-0.96, 1.46, 0.05, 0.05), (-1.08, 1.30, 0.07, 0.07),
        (-1.13, 0.95, 0.09, 0.09), (-1.10, 0.55, 0.04, 0.04),
    )  # fmt: skip
    collar = ((0.46, 1.26, 0.32, 0.43), (0.60, 1.34, 0.31, 0.42))
    looks = (
        (trunk, BAY),
        (neck, BAY),
        (head, BAY),
        (mane, POINTS),
        (tail, POINTS),
        (collar, LEATHER),
    )
    for part, paint in looks:
        _limb(s, part, paint)
    for side in (-0.05, 0.05):
        s.bar((0.99, side, 2.16), (1.0, side * 1.4, 2.32), 0.05, BAY)
    fore = ((0.46, 1.12, 0.12, 0.15), (0.47, 0.82, 0.09, 0.10), (0.47, 0.56, 0.07, 0.07))
    hind = ((-0.70, 1.16, 0.15, 0.22), (-0.66, 0.86, 0.11, 0.14), (-0.78, 0.58, 0.07, 0.08))
    for upper, reach in ((fore, 0.02), (hind, 0.06)):
        u, z, *_ = upper[-1]
        for side, step in ((-0.16, 0.0), (0.16, reach)):
            with s.placed(step, side):
                _limb(s, upper, BAY)
                _limb(s, ((u, z, 0.07, 0.07), (u + 0.02, 0.26, 0.055, 0.06)), POINTS)
                _limb(s, ((u + 0.02, 0.28, 0.07, 0.07), (u + 0.04, 0.08, 0.11, 0.12)), FEATHER)
                s.lathe([(0.0, 0.11), (0.1, 0.1)], POINTS, at=(u + 0.05, 0.0), sides=ROUND)


# The farmstead: where each thing stands, as how far down its edge and how far in from it, and where
# the ground is trodden bare, in rounds (x, y, radius).

BARN_AT = 5.0, LONG
# The silos: where each stands, its radius and how high its staves reach.
SILOS = ((12.4, 4.4, 1.75, 8.2), (16.2, 3.4, 1.75, 9.2))
TRODDEN = ((-9.4, 8.2, 2.0), (-6.8, 8.2, 2.2), (-4.2, 7.6, 2.4), (-1.8, 8.0, 2.4), (0.8, 8.8, 1.8))


def _farm(s: Scene) -> None:
    with s.placed(*by_right(*BARN_AT), 0.0, RIGHT):
        _barn(s)
    for along, deep, radius, high in SILOS:
        with s.placed(*by_right(along, deep), 0.0, RIGHT):
            _silo(s, radius, high, 100)
    with s.placed(-8.6, 7.6, 0.0, -10):
        _wagon(s)
    _litter(s, (-8.6, 8.4), (2.6, 0.6), 50, 2)
    with s.placed(-1.6, 8.9, 0.0, 190):
        lady(s, 1)


def wheat_farm() -> Sprite:
    """The farmstead of a wheat farm, at the head of its field."""
    return farmstead(_farm, TRODDEN)
