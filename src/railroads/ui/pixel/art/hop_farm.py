"""The farmstead of a hop farm in Kent about 1850, built as a lit model in metres
(railroads.ui.pixel.art.lit_farmsteads) in the colours of beer: the oast house with its round kilns
of amber brick under brown cones and white cowls like the head on a glass, its stowage where the
dried hops are pressed into pockets, and the farmer's house with hops grown up round its door."""

import itertools
import math
import random

from railroads.ui.pixel.art.harbour import Wall, ball, barrel, person, wheel
from railroads.ui.pixel.art.lit_farmsteads import LEFT, RIGHT, by_left, by_right, farmstead
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    Sash,
    band,
    chimney,
    door,
    gabled,
    lay,
    opening,
    walls,
    window,
)

AMBER = Paint((226, 156, 66), Stuff.BRICK)
DARK_AMBER = Paint((196, 124, 52), Stuff.BRICK)
HUNG_TILES = Paint((196, 128, 66), Stuff.SHINGLES)
BROWN_TILES = Paint((132, 80, 50), Stuff.TILES)
HONEY_BOARDS = Paint((214, 170, 104), Stuff.CLAPBOARD, 0.26)
FOOTING = Paint((170, 150, 122), Stuff.RUBBLE)
CREAM = Paint((248, 242, 226))
COWL = Paint((252, 250, 242))
BROWN_DOOR = Paint((110, 66, 40), Stuff.BOARDS, 0.22)
SHADE = Paint((50, 38, 32))
OAK = Paint((134, 100, 66), Stuff.TIMBER)
POLE = Paint((172, 142, 100), Stuff.TIMBER)
POCKET = Paint((224, 204, 158), Stuff.CANVAS)
STENCIL = Paint((104, 62, 38))
SACKING = Paint((206, 184, 140), Stuff.CANVAS)
HOPS = (170, 196, 92)
BINE = (92, 128, 54)
WAGON = Paint((150, 64, 46), Stuff.PLANKS, 0.2)
WHEELS = Paint((222, 170, 78))

CASEMENTS = Sash(CREAM, (2, 3), sill=CREAM, hood=DARK_AMBER, hood_wide=0.16)


# The oast house.


def _kiln(s: Scene, seed: int) -> None:
    """A round kiln 5 m across: a wall of amber brick on a footing of stone, with a course of bricks
    set on edge under its eaves, a steep cone of brown tiles over it, and on its peak the white cowl
    turned with its back to the wind, its vane sticking out behind it."""
    r, wall, peak = 2.45, 4.7, 9.5
    s.lathe([(0.0, r + 0.14), (0.45, r + 0.1)], FOOTING, sides=28)
    s.lathe([(0.45, r), (wall, r)], AMBER, sides=28)
    s.lathe([(wall - 0.5, r + 0.1), (wall, r + 0.16)], DARK_AMBER, sides=28)
    s.lathe([(wall, r + 0.34), (wall + 0.5, r - 0.04), (peak, 0.46)], BROWN_TILES, sides=24)
    for turn, low, wide, high in (
        (96, 0.0, 1.0, 1.95),
        (38, 1.3, 0.8, 0.95),
        (150, 1.3, 0.8, 0.95),
    ):
        a = math.radians(turn - RIGHT)
        with s.placed(r * math.cos(a), r * math.sin(a), 0.0, turn - RIGHT + 90):
            s.box((-wide / 2 - 0.14, wide / 2 + 0.14), (-0.1, 0.4), (low, low + high + 0.2), CREAM)
            face = Wall(s, (wide / 2, -0.1), (-wide / 2, -0.1))
            leaf = BROWN_DOOR if low == 0.0 else Paint(CREAM.colour, Stuff.WINDOW, 2, 2)
            face.patch((0.0, wide), (low + 0.02, low + high), leaf, 0.03)
    with s.placed(0.0, 0.0, peak - 0.1, 24 + 10 * seed):
        _cowl(s)


def _cowl(s: Scene) -> None:
    """A wooden cowl, white as foam: a leaning cone open down one side, along -u, and its vane."""
    ring = [math.tau * k / 18 for k in range(19)]
    top = (0.42, 0.0, 2.3)
    for a, b in itertools.pairwise(ring):
        middle = (a + b) / 2
        out = math.cos(middle), math.sin(middle)
        low = [(0.68 * math.cos(t), 0.68 * math.sin(t), 0.0) for t in (a, b)]
        up = [(0.12 * math.cos(t) + top[0], 0.12 * math.sin(t), top[2]) for t in (b, a)]
        s.face([*low, *up], COWL if out[0] > -0.7 else SHADE, (*out, 0.3))
    s.lathe([(-0.14, 0.74), (0.12, 0.72)], COWL.toned(0.86), sides=18)
    ball(s, *top, 0.16, COWL, 8)
    s.bar((0.3, 0.0, 1.2), (2.2, 0.0, 1.55), 0.13, CREAM)
    s.face([(1.75, 0.0, 1.05), (2.45, 0.0, 1.18), (2.45, 0.0, 2.05), (1.75, 0.0, 1.9)], CREAM)


def _stowage(s: Scene, long: float, deep: float) -> None:
    """The stowage, where the hops cool and are pressed: amber brick below and honey-coloured boards
    above under brown tiles, with a loading door over the wide one in its middle and a full pocket
    going up to it on the hoist."""
    hu, hv, floor, eaves, ridge = long / 2, deep / 2, 2.35, 4.6, 7.5
    s.box((-hu - 0.08, hu + 0.08), (-hv - 0.08, hv + 0.08), (0.0, 0.4), FOOTING)
    s.box((-hu, hu), (-hv, hv), (0.4, floor), AMBER)
    s.box((-hu - 0.04, hu + 0.04), (-hv - 0.04, hv + 0.04), (floor, eaves), HONEY_BOARDS)
    front, end, _, _ = walls(s, (-hu, hu), (-hv, hv))
    band((front, end), (floor - 0.06, floor + 0.12), 0.1, CREAM)
    lay(front, opening(hu, 0.0, 2.0, 2.1, 0.0, 0.12), CREAM, 0.06)
    for side in (-0.5, 0.5):
        front.patch((hu + side - 0.46, hu + side + 0.46), (0.02, 2.06), BROWN_DOOR, 0.09)
    front.patch((hu - 0.72, hu + 0.72), (floor + 0.3, eaves - 0.12), CREAM, 0.08)
    front.patch((hu - 0.6, hu + 0.6), (floor + 0.32, eaves - 0.24), SHADE, 0.1)
    for at in (hu - 2.5, hu + 2.5):
        window(front, at, 0.95, 0.95, 1.05, CASEMENTS)
        window(front, at, floor + 0.65, 0.95, 1.0, Sash(CREAM, (2, 2), sill=CREAM))
    size = (-hu, hu), (-hv, hv), (eaves, ridge)
    gabled(s, *size, BROWN_TILES, HONEY_BOARDS, 0.4, 0.35, BROWN_TILES.toned(0.85), CREAM, 0.24)
    s.bar((0.0, hv - 0.6, eaves + 0.65), (0.0, hv + 1.35, eaves + 0.65), 0.2, OAK, 0.26)
    s.rope((0.0, hv + 1.2, eaves + 0.55), (0.0, hv + 1.2, 3.9), 0.08, POLE)
    with s.placed(0.0, hv + 1.2, 2.0):
        _pocket(s)


# The farmer's house.


def _farmhouse(s: Scene, long: float, deep: float) -> None:
    """The farmer's house: amber brick below and tiles the colour of brown ale hung above, cream
    casements, a panelled door under a little hood, brown tiles and a stack on its roof, and hops
    trained up round its door and along under its upper windows."""
    hu, hv, floor, eaves, ridge = long / 2, deep / 2, 2.5, 4.85, 7.9
    s.box((-hu - 0.08, hu + 0.08), (-hv - 0.08, hv + 0.08), (0.0, 0.4), FOOTING)
    s.box((-hu, hu), (-hv, hv), (0.4, floor), AMBER)
    s.box((-hu - 0.07, hu + 0.07), (-hv - 0.07, hv + 0.07), (floor, eaves), HUNG_TILES)
    front, _, _, end = walls(s, (-hu, hu), (-hv, hv))
    band((front, end), (floor - 0.1, floor + 0.04), 0.1, CREAM)
    door(front, hu, 0.1, 1.1, 2.0, BROWN_DOOR, CASEMENTS, 0.35)
    front.block((hu - 0.8, hu + 0.8), (0.0, 0.14), 0.6, FOOTING)
    front.block((hu - 0.95, hu + 0.95), (2.28, 2.42), 0.75, BROWN_TILES)
    above = Sash(CREAM, (2, 2), sill=CREAM)
    for at in (hu - 2.55, hu + 2.55):
        window(front, at, 0.95, 1.15, 1.2, CASEMENTS)
    for at in (hu - 2.55, hu, hu + 2.55):
        window(front, at, floor + 0.75, 1.1, 1.15, above)
    for at in (end.long * 0.28, end.long * 0.72):
        window(end, at, 0.95, 1.0, 1.2, CASEMENTS)
        window(end, at, floor + 0.75, 1.0, 1.15, above)
    size = (-hu, hu), (-hv, hv), (eaves, ridge)
    gabled(s, *size, BROWN_TILES, HUNG_TILES, 0.4, 0.3, BROWN_TILES.toned(0.85), CREAM, 0.24)
    chimney(s, hu - 1.0, 0.0, (ridge - 0.8, ridge + 1.6), (0.5, 0.42), DARK_AMBER, FOOTING, 2)
    _bine(
        front,
        [(hu - 1.05, 0.0), (hu - 1.1, 2.55), (hu, 2.85), (hu + 1.1, 2.55), (hu + 1.05, 0.0)],
        3,
    )
    _bine(front, [(hu - 1.1, 2.6), (hu - 2.6, 2.75), (0.4, 2.7)], 5)


def _bine(wall: Wall, way: list[Flat], seed: int) -> None:
    """Hops trained along `way`, points along a wall and up it: leaves, and bunches of pale
    cones."""
    rng = random.Random(seed)
    for (a, z0), (b, z1) in itertools.pairwise(way):
        count = max(2, round(math.dist((a, z0), (b, z1)) / 0.15))
        for k in range(count):
            t = (k + rng.random()) / count
            spot = wall.spot(a + (b - a) * t + rng.uniform(-0.1, 0.1), z0 + (z1 - z0) * t, 0.12)
            cone = rng.random() < 0.4 and spot[2] > 0.7
            paint = Paint(HOPS, Stuff.LEAVES) if cone else Paint(BINE, Stuff.LEAVES)
            size = rng.uniform(0.13, 0.17) if cone else rng.uniform(0.19, 0.28)
            ball(wall.s, *spot, size, paint.toned(rng.uniform(0.9, 1.15)), 6)


# What stands about the yard.


def _pocket(s: Scene) -> None:
    """A hop pocket, the long sack the dried hops are pressed into, stood on its end and stencilled
    with the grower's mark."""
    s.lathe(
        [(0.0, 0.30), (0.2, 0.42), (1.7, 0.42), (1.9, 0.26)], POCKET, POCKET.toned(0.9), sides=12
    )
    for side in (-0.3, 0.3):
        s.bar((side, 0.0, 1.85), (side * 1.25, 0.0, 2.1), 0.16, POCKET)
    mark = Wall(s, (-0.22, 0.42), (0.22, 0.42))
    mark.patch((0.04, 0.40), (0.75, 1.25), STENCIL, 0.02)


def _bin(s: Scene) -> None:
    """A hop bin: a cradle of sacking slung in a frame of poles, heaped with picked hops."""
    for u in (-1.5, 1.5):
        s.bar((u, -0.75, 0.0), (u, 0.55, 1.25), 0.12, POLE)
        s.bar((u, 0.75, 0.0), (u, -0.55, 1.25), 0.12, POLE)
    for side in (-0.5, 0.5):
        s.bar((-1.75, side, 1.12), (1.75, side, 1.12), 0.11, POLE)
        s.face(
            [(-1.4, side, 1.1), (1.4, side, 1.1), (1.25, 0.0, 0.35), (-1.25, 0.0, 0.35)], SACKING
        )
    rng = random.Random(2)
    for _ in range(18):
        u, v = rng.uniform(-1.25, 1.25), rng.uniform(-0.32, 0.32)
        ball(s, u, v, 1.08, 0.24, Paint(HOPS, Stuff.LEAVES).toned(rng.uniform(0.95, 1.2)), 8)


def _poles(s: Scene) -> None:
    """Spare hop poles stood up together in a tall cone."""
    rng = random.Random(8)
    for k in range(13):
        a = math.tau * k / 13
        foot = (0.95 * math.cos(a), 0.95 * math.sin(a), 0.0)
        tip = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(5.6, 6.6))
        s.bar(foot, tip, 0.13, POLE.toned(rng.uniform(0.85, 1.12)))


def _wain(s: Scene) -> None:
    """A wagon loaded with hop pockets lying side by side, its shafts down."""
    s.box((-2.1, 1.6), (-0.95, 0.95), (0.85, 1.0), WAGON)
    for side in (-0.95, 0.95):
        s.box((-2.1, 1.6), (side - 0.05, side + 0.05), (1.0, 1.35), WAGON)
        for u, r in ((-1.4, 0.72), (0.9, 0.58)):
            wheel(s, u, side * 1.14, r, 10, WHEELS)
        s.bar((1.6, side * 0.55, 0.85), (3.9, side * 0.55, 0.3), 0.11, OAK)
    for k, (v, z) in enumerate(((-0.55, 1.42), (0.35, 1.42), (-0.1, 2.12))):
        with s.placed(-1.15 + 0.1 * k, v, z, lean=-90):
            s.lathe(
                [(-1.1, 0.26), (-0.85, 0.42), (0.85, 0.42), (1.1, 0.26)], POCKET, POCKET, sides=12
            )


# The farmstead: where each thing stands, as how far down its edge and how far in from it, and where
# the ground is trodden bare, in rounds (x, y, radius).

HOUSE, HOUSE_AT = (8.6, 5.6), (13.2, 2.8)
STOWAGE, STOWAGE_AT = (8.0, 5.8), (4.6, 2.9)
KILNS_AT = ((11.5, 3.0), (16.9, 3.0))
TRODDEN = (
    (-1.4, 5.0, 2.6), (1.4, 4.4, 2.4), (4.0, 6.4, 2.4), (-4.0, 7.6, 2.4), (0.4, 7.8, 2.6),
    (6.8, 8.0, 2.0), (-6.6, 8.2, 1.8), (3.2, 8.4, 2.2),
)  # fmt: skip


def _farm(s: Scene) -> None:
    with s.placed(*by_left(*HOUSE_AT), 0.0, LEFT):
        _farmhouse(s, *HOUSE)
    with s.placed(*by_right(*STOWAGE_AT), 0.0, RIGHT):
        _stowage(s, *STOWAGE)
    for k, spot in enumerate(KILNS_AT):
        with s.placed(*by_right(*spot), 0.0, RIGHT):
            _kiln(s, k)
    with s.placed(*by_left(20.0, 2.2)):
        _poles(s)
    with s.placed(5.2, 8.2, 0.0, 12):
        _wain(s)
    with s.placed(-3.4, 8.0, 0.0, -24):
        _bin(s)
    for x, y in ((-0.2, 2.2), (0.7, 2.5), (-0.9, 2.9)):
        with s.placed(x, y, 0.0, 30):
            _pocket(s)
    for x, y in ((8.9, 7.2), (9.9, 7.7)):
        with s.placed(x, y):
            barrel(s, 1.6)
    for x, y, turn, look in ((-5.2, 7.0, -10, 4), (-1.6, 8.6, 200, 2), (2.2, 6.0, 60, 1)):
        with s.placed(x, y, 0.0, turn):
            person(s, look)


def hop_farm() -> Sprite:
    """The farmstead of a hop farm, at the head of its hop garden."""
    return farmstead(_farm, TRODDEN)
