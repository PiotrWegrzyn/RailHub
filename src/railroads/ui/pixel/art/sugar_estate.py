"""The farmstead of a sugar estate in the Caribbean about 1850, built as a lit model in metres
(railroads.ui.pixel.art.lit_farmsteads): the stone windmill that crushes the cane, its sails of open
lattice turned into the wind, the boiling house with its chimney, and the planter's white house with
its galleries, turquoise shutters and bougainvillea."""

import itertools
import math
import random

from railroads.ui.pixel.art.harbour import Wall, ball, barrel, person, wheel
from railroads.ui.pixel.art.lit_farmsteads import LEFT, RIGHT, by_left, by_right, farmstead
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    Sash,
    door,
    gabled,
    hipped,
    lay,
    opening,
    quoins,
    walls,
    window,
)

CORAL = Paint((248, 224, 168), Stuff.RUBBLE)
DRESSED = Paint((246, 232, 194), Stuff.ASHLAR)
GOLDEN_SHAKES = Paint((188, 150, 88), Stuff.SHINGLES)
RED_TILES = Paint((184, 88, 64), Stuff.TILES)
LIMEWASH = Paint((246, 242, 230), Stuff.PLASTER)
WHITE = Paint((246, 243, 234))
WHITE_BOARDS = Paint((244, 241, 230), Stuff.CLAPBOARD, 0.26)
TURQUOISE = Paint((46, 152, 150), Stuff.PLANKS, 0.13)
TURQUOISE_DOOR = Paint((40, 138, 138), Stuff.BOARDS, 0.22)
DECK = Paint((176, 150, 112), Stuff.PLANKS, 0.2)
STOCK = Paint((156, 136, 92), Stuff.TIMBER)
LATHS = Paint((222, 206, 156))
BEAMS = Paint((112, 88, 60), Stuff.TIMBER)
SHADE = Paint((54, 44, 38))
GLOW = Paint((238, 132, 48))
COPPER = Paint((206, 122, 72))
BRICK = Paint((182, 92, 66), Stuff.BRICK)
CANE = Paint((190, 188, 104))
CANE_LEAF = Paint((126, 168, 72))
WAGON = Paint((170, 74, 52), Stuff.PLANKS, 0.2)
SUGAR = Paint((252, 250, 246))
LEAVES = (84, 124, 58)
BOUGAINVILLEA = (214, 52, 104)
HUSK = Paint((150, 118, 76))
FROND = Paint((112, 148, 60))

SHUTTERED = Sash(WHITE, (2, 3), sill=WHITE)


# The windmill.


def _windmill(s: Scene) -> None:
    """A round tower of coral stone, a turquoise door at its foot, under a cap of golden shakes
    turned so that its wind shaft and sails face along u."""
    foot, head, high = 3.15, 2.75, 9.6
    s.lathe([(0.0, foot + 0.12), (0.7, foot + 0.08)], CORAL.toned(0.9), sides=28)
    s.lathe([(0.7, foot), (high * 0.5, (foot + head) / 2), (high, head)], CORAL, sides=28)
    s.lathe([(high - 0.1, head + 0.16), (high + 0.35, head + 0.16)], BEAMS, BEAMS, sides=20)
    _cap(s, high + 0.35)
    with s.placed(3.95, 0.0, high - 0.12, lean=7):
        _sails(s, 7.2)
    for side in (-1.0, 1.0):
        s.bar((-2.6, side * 1.5, high + 0.3), (-4.3, side * 0.35, 0.0), 0.2, BEAMS)
    s.bar((-2.9, 0.0, high + 0.2), (-5.0, 0.0, high + 1.5), 0.24, BEAMS)


def _cap(s: Scene, z: float) -> None:
    """The mill's cap: a short ridge along u, its end over the sails steep, its other end and its
    corners hipped, over a frame of beams."""
    eaves = [
        (3.2, 2.1), (3.2, -2.1), (2.2, -3.2), (-2.0, -3.2),
        (-3.5, -1.7), (-3.5, 1.7), (-2.0, 3.2), (2.2, 3.2),
    ]  # fmt: skip
    front, back, top = (1.7, 0.0), (-0.5, 0.0), z + 2.9
    peaks = [(front,), (front,), (back, front), (back,), (back,), (back,), (front, back), (front,)]
    for (a, b), peak in zip(itertools.pairwise([*eaves, eaves[0]]), peaks, strict=True):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        out = math.hypot(*mid)
        corners = [(*a, z), (*b, z), *((*p, top) for p in peak)]
        s.face(corners, GOLDEN_SHAKES, (mid[0] / out, mid[1] / out, 0.9))
        low = [(*a, z - 0.18), (*b, z - 0.18), (*b, z), (*a, z)]
        s.face(low, BEAMS.toned(1.2), (mid[0], mid[1], 0.0))
    s.bar((*front, top + 0.05), (*back, top + 0.05), 0.26, GOLDEN_SHAKES.toned(0.8))


def _sails(s: Scene, long: float) -> None:
    """The wind shaft's end and the four sails on it, facing along u: two long stocks crossed
    through the shaft, and along each arm an open frame of laths, braced."""
    with s.placed(lean=90):
        s.lathe([(-2.6, 0.44), (0.5, 0.44)], STOCK.toned(0.86), LATHS.toned(0.9), sides=12)
    for k in range(4):
        turn = math.radians(24 + 90 * k)
        out, side = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))

        def at(r: float, wide: float, u: float = 0.0, out: Flat = out, side: Flat = side) -> Vec:
            return u + 0.10 * wide, out[0] * r + side[0] * wide, out[1] * r + side[1] * wide

        s.bar(at(0.0, 0.0), at(long, 0.0), 0.34, STOCK)

        def rail(r: float) -> float:
            return 0.95 + 0.62 * min(1.0, (r - 1.3) / 3.4)

        with s.thin():
            ends = (1.3, 4.7, long - 0.1)
            for a, b in itertools.pairwise(ends):
                s.bar(at(a, rail(a)), at(b, rail(b)), 0.15, LATHS)
                s.bar(at(a, rail(a) / 2), at(b, rail(b) / 2), 0.09, LATHS.toned(0.94))
            steps = 11
            for j in range(steps + 1):
                r = ends[0] + (ends[-1] - ends[0]) * j / steps
                s.bar(at(r, 0.0), at(r, rail(r)), 0.12, LATHS.toned(0.96 + 0.06 * (j % 2)))
            for a, b in ((1.3, 3.0), (4.6, 3.0), (4.6, 6.3)):
                s.bar(at(a, 0.0, 0.05), at(b, rail(b), 0.05), 0.11, LATHS.toned(0.9))


def _mill_openings(s: Scene, heading: float) -> None:
    """The door at the foot of the mill's tower and its windows, set into the round of its wall,
    each facing its own way round from `heading`, as the tower does not turn with its cap."""
    for turn, low, wide, high, reach, shut in (
        (72, 0.0, 1.5, 2.2, 3.26, True),
        (112, 1.0, 1.05, 1.15, 3.20, True),
        (84, 6.4, 0.75, 0.8, 2.98, False),
    ):
        a = math.radians(turn - heading)
        with s.placed(reach * math.cos(a), reach * math.sin(a), 0.0, turn - heading + 90):
            # Along u the opening runs across the wall and its front is at -v.
            s.box(
                (-wide / 2 - 0.2, wide / 2 + 0.2), (-0.12, 0.5), (low, low + high + 0.26), DRESSED
            )
            wall = Wall(s, (wide / 2, -0.12), (-wide / 2, -0.12))
            paint = TURQUOISE_DOOR if shut else SHADE
            wall.patch((0.0, wide), (low + 0.02, low + high), paint, 0.03)
            if shut and low == 0.0:
                wall.patch((wide / 2 - 0.03, wide / 2 + 0.03), (low, low + high), SHADE, 0.05)


# The boiling house.


def _boiling_house(s: Scene, long: float, deep: float) -> None:
    """The boiling house, low and long, of coral stone with dressed corners and round arches open on
    the fires under its copper pans, a louvred vent along its ridge letting out the steam."""
    hu, hv, eaves, ridge = long / 2, deep / 2, 2.9, 5.0
    s.box((-hu, hu), (-hv, hv), (0.0, eaves), CORAL)
    front, end, _, _ = walls(s, (-hu, hu), (-hv, hv))
    for wall in (front, end):
        quoins(wall, (0.0, eaves), DRESSED)
    count = 3
    for k in range(count):
        at = long * (k + 0.5) / count
        lay(front, opening(at, 0.0, 1.45, 2.35, 0.72, 0.2), DRESSED, 0.05)
        lay(front, opening(at, 0.0, 1.45, 2.35, 0.72), SHADE, 0.08)
        front.patch((at - 0.6, at + 0.6), (0.0, 0.42), GLOW, 0.1)
        front.patch((at - 0.66, at + 0.66), (0.42, 1.0), CORAL.toned(0.7), 0.1)
        front.patch((at - 0.52, at + 0.52), (1.0, 1.28), COPPER, 0.12)
    window(end, deep / 2, 1.2, 0.9, 1.1, SHUTTERED)
    size = (-hu, hu), (-hv, hv), (eaves, ridge)
    gabled(s, *size, GOLDEN_SHAKES, CORAL, 0.35, 0.3, GOLDEN_SHAKES.toned(0.8), WHITE, 0.2)
    vent = (-hu * 0.55, hu * 0.55), (-0.5, 0.5)
    louvres = Paint((226, 218, 198), Stuff.PLANKS, 0.16)
    s.box(*vent, (ridge - 0.5, ridge + 0.5), louvres)
    gabled(s, *vent, (ridge + 0.5, ridge + 0.95), GOLDEN_SHAKES, louvres, 0.22, 0.2)


CHIMNEY = 10.6


def _chimney(s: Scene) -> None:
    """The boiling house's tall square chimney, coral stone below, brick above, tapering to its
    cap."""
    rings = ((0.0, 1.05), (1.4, 1.02), (1.4, 0.9), (7.4, 0.7))
    upper = ((7.4, 0.70), (CHIMNEY - 0.7, 0.58))
    cap = ((CHIMNEY - 0.7, 0.8), (CHIMNEY - 0.25, 0.84), (CHIMNEY - 0.25, 0.66), (CHIMNEY, 0.62))
    for part, paint in ((rings, CORAL), (upper, BRICK), (cap, DRESSED)):
        for (z0, a), (z1, b) in itertools.pairwise(part):
            if z1 - z0 < 1e-6:
                s.box((-a, a), (-a, a), (z0 - 0.05, z0), paint)
                continue
            low = [(-a, a), (a, a), (a, -a), (-a, -a)]
            up = [(-b, b), (b, b), (b, -b), (-b, -b)]
            for k, way in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):
                n = (k + 1) % 4
                corners = [(*low[k], z0), (*low[n], z0), (*up[n], z1), (*up[k], z1)]
                s.face(corners, paint, (*way, (a - b) / (z1 - z0)))
    s.box((-0.62, 0.62), (-0.62, 0.62), (CHIMNEY - 0.02, CHIMNEY), SHADE)


# The planter's house.


def _great_house(s: Scene, long: float, deep: float, gallery: float) -> None:
    """The planter's house, white and two storeys high on a footing of coral stone: a gallery
    `gallery` metres deep along its front on both floors between slim white posts, tall windows with
    turquoise shutters behind it, under a hipped roof of red tiles with a white lantern on its
    ridge."""
    hu, hv = long / 2, deep / 2
    wall_v, base, floor, eaves, ridge = hv - gallery, 0.6, 3.0, 5.45, 7.9
    s.box((-hu - 0.05, hu + 0.05), (-hv, hv), (0.0, base), CORAL)
    s.box((-hu, hu), (-hv, wall_v), (base, eaves), WHITE_BOARDS)
    front, end, _, _ = walls(s, (-hu, hu), (-hv, wall_v))
    bays = 5
    for low, tall in ((base, 1.95), (floor + 0.15, 1.85)):
        for k in range(bays):
            at = long * (k + 0.5) / bays
            if k == bays // 2:
                door(front, at, low, 1.25, tall + 0.1, TURQUOISE_DOOR, Sash(WHITE), 0.35, 2)
                continue
            window(front, at, low + 0.25, 0.85, tall - 0.35, SHUTTERED)
            for side in (-1, 1):
                a = at + side * 0.69
                front.patch((a - 0.24, a + 0.24), (low + 0.2, low + tall - 0.05), TURQUOISE, 0.1)
        for at in (end.long * 0.3, end.long * 0.72):
            window(end, at, low + 0.45, 0.85, tall - 0.6, SHUTTERED)
            for side in (-1, 1):
                a = at + side * 0.69
                end.patch((a - 0.24, a + 0.24), (low + 0.4, low + tall - 0.1), TURQUOISE, 0.1)
    for wall in (front, end):
        for at in (0.0, wall.long - 0.22):
            wall.patch((at, at + 0.22), (base, eaves), WHITE, 0.05)
    _gallery(s, hu, (wall_v, hv), (base, floor, eaves))
    hipped(s, (-hu, hu), (-hv, hv), (eaves, ridge), RED_TILES, 0.5, RED_TILES.toned(1.15))
    _belvedere(s, ridge)
    for step in range(3):
        z = base * (1 - step / 3)
        s.box((-1.25, 1.25), (hv + 0.36 * step, hv + 0.36 * (step + 1)), (0.0, z), DRESSED)


def _gallery(s: Scene, hu: float, v: Flat, z: tuple[float, float, float]) -> None:
    """The gallery along the front of the house: its floors, posts, arched valances and rails."""
    (back, out), (base, floor, eaves) = v, z
    s.box((-hu, hu), (back, out), (base, base + 0.06), DECK)
    s.box((-hu - 0.06, hu + 0.06), (back, out + 0.06), (floor - 0.12, floor + 0.1), WHITE)
    s.box((-hu, hu), (back, out - 0.05), (floor + 0.1, floor + 0.14), DECK)
    bays = 5
    posts = [-hu + 0.12 + (2 * hu - 0.24) * k / bays for k in range(bays + 1)]
    line = out - 0.14
    for low, high in ((base, floor - 0.12), (floor + 0.1, eaves)):
        for u in posts:
            s.box((u - 0.1, u + 0.1), (line - 0.1, line + 0.1), (low, high), WHITE)
        s.box((posts[0], posts[-1]), (line - 0.08, line + 0.08), (high - 0.2, high), WHITE)
        for n, (a, b) in enumerate(itertools.pairwise(posts)):
            _valance(s, (a + 0.1, b - 0.1), line + 0.05, high - 0.2)
            if low == base and n == bays // 2:
                continue
            with s.thin():
                for rail in (0.2, 0.82):
                    s.box(
                        (a, b), (line - 0.04, line + 0.04), (low + rail, low + rail + 0.09), WHITE
                    )
                count = round((b - a) / 0.26)
                for k in range(1, count):
                    u = a + (b - a) * k / count
                    span = (low + 0.2, low + 0.86)
                    s.box((u - 0.035, u + 0.035), (line - 0.03, line + 0.03), span, WHITE)
    for a, b in ((back, line),):
        for u in (hu - 0.1,):
            with s.thin():
                for rail in (0.2, 0.82):
                    low = floor + 0.1 + rail
                    s.box((u - 0.04, u + 0.04), (a, b), (low, low + 0.09), WHITE)


def _valance(s: Scene, u: Flat, v: float, top: float) -> None:
    """The fretted corners under a gallery's beam, curved like an arch, between two posts."""
    a, b = u
    r = min(0.62, (b - a) / 2)
    turns = [math.pi / 2 * k / 5 for k in range(6)]
    for corner, way in ((a, 1.0), (b, -1.0)):
        curve = [(corner + way * r * (1 - math.sin(t)), top - r * (1 - math.cos(t))) for t in turns]
        for p, q in itertools.pairwise(curve):
            points = [(corner, v, top), (p[0], v, p[1]), (q[0], v, q[1])]
            s.face(points, TURQUOISE.toned(1.06), (0, 1, 0), (1, 0, 0))


def _belvedere(s: Scene, ridge: float) -> None:
    """The little white lantern on the house's ridge, louvred in turquoise under its own roof."""
    half, low, high = 0.85, ridge - 0.75, ridge + 0.75
    s.box((-half, half), (-half, half), (low, high), WHITE_BOARDS)
    for wall in walls(s, (-half, half), (-half, half))[:2]:
        wall.patch((0.28, 2 * half - 0.28), (high - 0.95, high - 0.12), TURQUOISE, 0.04)
    s.hip((-half, half), (-half, half), (high, high + 0.85), RED_TILES, 0.24)
    s.lathe([(high + 0.8, 0.07), (high + 1.5, 0.03)], WHITE, sides=6)
    ball(s, 0.0, 0.0, high + 1.5, 0.12, WHITE, 8)


# What grows and stands about the yard.


def _bougainvillea(s: Scene, size: float, seed: int) -> None:
    """A bush of bougainvillea heaped with flowers."""
    rng = random.Random(seed)
    for _ in range(9):
        a, out = rng.uniform(0, math.tau), size * rng.uniform(0.2, 0.75)
        r = size * rng.uniform(0.34, 0.5)
        z = size * rng.uniform(0.3, 1.0)
        green = rng.random() < 0.3
        paint = Paint(LEAVES, Stuff.LEAVES) if green else Paint(BOUGAINVILLEA, Stuff.FLOWERS)
        ball(s, out * math.cos(a), out * math.sin(a), z, r, paint.toned(rng.uniform(0.9, 1.1)), 10)
    ball(s, 0.0, 0.0, size * 0.5, size * 0.62, Paint(LEAVES, Stuff.LEAVES).toned(0.9), 10)


def _palm(s: Scene, high: float, seed: int) -> None:
    """A coconut palm: a slim trunk leaning out and curving up, and fronds arching from its head
    over a cluster of nuts."""
    rng = random.Random(seed)
    lean, way = high * 0.16, rng.uniform(0, math.tau)
    bends = [(lean * math.sin(t * math.pi / 2), high * t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    for k, ((a, z0), (b, z1)) in enumerate(itertools.pairwise(bends)):
        low = (a * math.cos(way), a * math.sin(way), z0)
        up = (b * math.cos(way), b * math.sin(way), z1)
        s.bar(low, up, 0.46 - 0.05 * k, HUSK.toned(1.1 if k % 2 else 0.98))
    top = (lean * math.cos(way), lean * math.sin(way), high)
    for k in range(5):
        a = math.tau * k / 5
        ball(s, top[0] + 0.3 * math.cos(a), top[1] + 0.3 * math.sin(a), high - 0.3, 0.22, HUSK, 8)
    count = 17
    for k in range(count):
        a = math.tau * k / count + rng.uniform(-0.12, 0.12)
        lift = rng.choice((0.2, 0.9, 1.7))
        _frond(s, top, a, rng.uniform(3.4, 4.3), lift, FROND.toned(rng.uniform(0.84, 1.16)))


def _frond(s: Scene, top: Vec, way: float, long: float, lift: float, paint: Paint) -> None:
    """A frond arching out from `top` the way `way`, its narrow leaflets hanging either side of its
    rib."""
    c, n = math.cos(way), math.sin(way)

    def rib(t: float) -> Vec:
        out = long * (t - 0.14 * t * t)
        return top[0] + out * c, top[1] + out * n, top[2] + 3.6 * lift * t * (1 - t) - 2.5 * t * t

    with s.thin():
        for a, b in itertools.pairwise([rib(k / 6) for k in range(7)]):
            s.bar(a, b, 0.08, paint.toned(1.22))
        count = 19
        for k in range(count):
            t = 0.10 + 0.88 * k / (count - 1)
            reach = 0.25 + 0.85 * math.sin(math.pi * min(0.95, 0.2 + 0.78 * t))
            a, b = rib(t - 0.022), rib(t + 0.022)
            for side in (-1.0, 1.0):
                tip = (
                    b[0] + reach * (0.55 * c - side * 0.75 * n),
                    b[1] + reach * (0.55 * n + side * 0.75 * c),
                    b[2] - reach * 0.55,
                )
                s.face([a, b, tip], paint.toned(1.1 if side > 0 else 0.88))


def _cane_wain(s: Scene) -> None:
    """A two-wheeled cart heaped with cut cane, its stalks hanging over its tail with their
    leaves."""
    s.box((-1.7, 1.5), (-0.85, 0.85), (0.8, 0.95), WAGON)
    for side in (-0.85, 0.85):
        s.box((-1.7, 1.5), (side - 0.05, side + 0.05), (0.95, 1.45), WAGON)
        wheel(s, -0.1, side * 1.16, 0.78, 10, Paint((214, 168, 84)))
        s.bar((1.5, side * 0.6, 0.85), (3.9, side * 0.6, 0.55), 0.11, STOCK)
    rng = random.Random(5)
    for row in range(4):
        for k in range(9 - row):
            v, z = (k - (8 - row) / 2) * 0.19, 1.05 + 0.2 * row
            end = -2.4 - rng.uniform(0.0, 0.7)
            s.bar((1.5, v, z), (end, v * 1.15, z + 0.05), 0.17, CANE.toned(rng.uniform(0.86, 1.12)))
            if k % 2 == row % 2:
                tip = (end - 0.9, v * 1.4 + rng.uniform(-0.2, 0.2), z - rng.uniform(0.1, 0.6))
                s.bar((end, v * 1.15, z + 0.05), tip, 0.24, CANE_LEAF, 0.05)


def sugar_loaves(s: Scene) -> None:
    """White cones of sugar set out on a table to dry."""
    s.box((-1.5, 1.5), (-0.55, 0.55), (0.72, 0.82), DECK)
    for u in (-1.3, 1.3):
        for v in (-0.42, 0.42):
            s.box((u - 0.06, u + 0.06), (v - 0.06, v + 0.06), (0.0, 0.72), BEAMS)
    for k in range(5):
        for v in (-0.25, 0.25):
            s.lathe(
                [(0.82, 0.22), (1.3, 0.12), (1.48, 0.0)], SUGAR, at=(-1.16 + 0.58 * k, v), sides=10
            )


# The farmstead: where each thing stands, as how far down its edge and how far in from it, and where
# the ground is trodden bare, in rounds (x, y, radius).

MILL_AT = 11.6, 3.5
MILL_FACES = 132.0
BOILING, BOILING_AT = (6.6, 4.5), (3.7, 2.25)
CHIMNEY_AT = 0.4, 1.3
HOUSE, HOUSE_AT = (10.6, 7.0, 1.9), (12.2, 3.5)
TRODDEN = (
    (-6.0, 7.6, 2.6), (-2.4, 6.2, 2.8), (0.6, 4.6, 2.4), (1.8, 7.6, 2.6), (4.6, 8.0, 2.4),
    (-4.2, 4.0, 2.2), (-9.4, 8.2, 1.8), (-1.0, 8.4, 2.2),
)  # fmt: skip


def _estate(s: Scene) -> None:
    x, y = by_left(*MILL_AT)
    with s.placed(x, y, 0.0, MILL_FACES):
        _windmill(s)
        _mill_openings(s, MILL_FACES)
    with s.placed(x + 3.9, y + 1.6):
        _bougainvillea(s, 1.9, 4)
    with s.placed(*by_left(*BOILING_AT), 0.0, LEFT):
        _boiling_house(s, *BOILING)
    with s.placed(*by_left(*CHIMNEY_AT), 0.0, LEFT):
        _chimney(s)
    with s.placed(*by_right(*HOUSE_AT), 0.0, RIGHT):
        _great_house(s, *HOUSE)
        for u, size in ((-4.6, 1.15), (4.7, 1.3)):
            with s.placed(u, 4.5):
                _bougainvillea(s, size, int(u * 7))
    with s.placed(*by_right(18.6, 1.6)):
        _palm(s, 8.8, 3)
    with s.placed(-2.6, 7.4, 0.0, 158):
        _cane_wain(s)
    with s.placed(-0.4, 3.9, 0.0, -30):
        sugar_loaves(s)
    for u, v, size in ((2.0, 2.3, 1.7), (2.9, 3.0, 1.6), (1.9, 3.5, 1.6)):
        with s.placed(u, v):
            barrel(s, size)
    with s.placed(0.8, 7.0, 0.0, 200):
        person(s, 1)
    with s.placed(-5.4, 6.4, 0.0, 20):
        person(s, 4)


def sugar_estate() -> Sprite:
    """The farmstead of a sugar estate, with the smoke of the boiling house's fires."""
    return farmstead(_estate, TRODDEN, [(*by_left(*CHIMNEY_AT), CHIMNEY)])
