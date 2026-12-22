"""The plain things of gardens, parks, squares and yards as lit models in metres
(railroads.ui.pixel.art.lit_scene): dug ground, hay drying in rows, currant bushes, young trees on
their stakes, wild flowers, stacks of timber, an empty cart, boxes of flowers, low hedges, trestles
left standing after a market, and lawns, terraces and drives.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random

from railroads.ui.pixel.art.garden_things import HAY
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.horses import HORSES, horse
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff
from railroads.ui.pixel.art.market_things import DEEP, OAK, PINE, PLANKS, STRAW, TABLE, WIDE
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import hen
from railroads.ui.pixel.art.street_parts import egg, limb, loft, oval, spoked

SOIL = Paint((112, 86, 62), Stuff.EARTH)
GREEN = Paint((92, 132, 64))
IRON = Paint((58, 60, 62))
STONE = Paint((190, 183, 168))
BOX = Paint((68, 104, 54), Stuff.LEAVES)
BLOOMS: tuple[RGB, ...] = (
    (214, 60, 58),
    (246, 206, 84),
    (240, 236, 228),
    (92, 112, 196),
    (232, 132, 160),
    (170, 108, 188),
)


# Ground that is worked.


def dug_patch(s: Scene, look: int = 0) -> None:
    """A patch of ground dug over in ridges: bare, with the first green in rows, or strewn with
    straw."""
    rng = random.Random(500 + look)
    half, rows, every = 3.8, 7, 0.62
    with s.lying():
        for k in range(rows):
            u = (k - (rows - 1) / 2) * every
            a, b = half + rng.uniform(-0.3, 0.3), half + rng.uniform(-0.3, 0.3)
            top = 0.13
            for side in (-1, 1):
                slope = [(u, -a, top), (u, b, top), (u + side * every / 2, b + 0.08, 0.0)]
                slope.append((u + side * every / 2, -a - 0.08, 0.0))
                s.face(slope, SOIL.toned(rng.uniform(0.94, 1.06)), (side * 0.4, 0, 1))
            if look % 3 == 1:
                for n in range(18):
                    v = -a + 0.3 + n * (a + b - 0.6) / 17
                    ball(s, u, v, top + 0.05, 0.085, GREEN.toned(rng.uniform(0.9, 1.25)), 5)
            elif look % 3 == 2:
                for _ in range(16):
                    v, turn = rng.uniform(-a, b), rng.uniform(0, math.pi)
                    c, n = 0.2 * math.cos(turn), 0.2 * math.sin(turn)
                    s.bar((u - c, v - n, top + 0.03), (u + c, v + n, top + 0.05), 0.04, STRAW)


def hay_rows(s: Scene, look: int = 0) -> None:
    """Hay mown and raked into rows to dry."""
    rng = random.Random(510 + look)
    with s.lying():
        for k in range(4):
            u = (k - 1.5) * 1.9
            sections = []
            for n in range(12):
                v = -5.2 + 10.4 * n / 11
                wide, high = 0.42 + rng.uniform(-0.08, 0.1), 0.22 + rng.uniform(-0.05, 0.07)
                wide *= min(1.0, 0.35 + min(n, 11 - n) * 0.5)
                bow = [math.pi * j / 6 for j in range(7)]
                sway = 0.12 * math.sin(n * 0.9 + k)
                ring = [(u + sway + wide * math.cos(a), v, high * math.sin(a)) for a in bow]
                sections.append(ring)
            loft(s, sections, HAY.toned(rng.uniform(0.94, 1.08)), closed=False)


def hay_cock(s: Scene, look: int = 0) -> None:
    """Hay heaped as high as someone's shoulder to finish drying."""
    size = 1.0 + 0.1 * (look % 2)
    levels = [(0, 0.95), (0.35, 1.02), (0.85, 0.8), (1.25, 0.45), (1.5, 0.12)]
    oval(s, [(z * size, 0.0, r * size, r * size) for z, r in levels], HAY, 14, (None, HAY))


def compost(s: Scene, look: int = 0) -> None:
    """A heap of leaves and cuttings between boards."""
    rng = random.Random(520 + look)
    board = Paint((128, 104, 78), Stuff.PLANKS, 0.2)
    s.box((-0.85, -0.79), (-1.0, 1.0), (0, 0.85), board)
    for v in (-1.0, 0.94):
        s.box((-0.85, 0.75), (v, v + 0.06), (0, 0.72), board)
    levels = [(0, -0.1, 0.72, 0.92), (0.45, -0.18, 0.6, 0.78), (0.78, -0.26, 0.3, 0.44)]
    heap = Paint((104, 84, 58), Stuff.HAY)
    oval(s, levels, heap, 12, (None, heap))
    for _ in range(26):
        a, z = rng.uniform(0, math.tau), rng.uniform(0.1, 0.8)
        far = 0.72 - 0.55 * z
        colour = rng.choice(((120, 150, 72), (150, 116, 66), (92, 122, 60), (196, 160, 84)))
        ball(s, -0.14 + far * math.cos(a), far * 1.2 * math.sin(a), z, 0.08, Paint(colour), 5)


# What grows.


def currants(s: Scene, look: int = 0) -> None:
    """Currant bushes in a row, red, black or white."""
    rng = random.Random(530 + look)
    berry = Paint(((206, 40, 44), (52, 40, 58), (226, 214, 150))[look % 3])
    for k in range(5):
        v = (k - 2) * 1.35 + rng.uniform(-0.08, 0.08)
        with s.thin():
            for n in range(7):
                a = math.tau * n / 7
                far = 0.26 if n else 0.0
                at = (far * math.cos(a), v + far * math.sin(a), 0.42 + 0.12 * (n % 2))
                ball(s, *at, 0.3, Paint((84, 124, 60)).toned(rng.uniform(0.84, 1.16)), 7)
            for _ in range(9):
                a = rng.uniform(0, math.tau)
                at = (0.46 * math.cos(a), v + 0.46 * math.sin(a), rng.uniform(0.3, 0.7))
                ball(s, *at, 0.055, berry, 5)


def sapling(s: Scene, look: int = 0) -> None:
    """A young tree tied to its stake."""
    rng = random.Random(540 + look)
    high = 2.5 + 0.35 * (look % 3)
    s.bar((0, 0, 0), (0, 0, high * 0.62), 0.06, Paint((124, 98, 72)))
    s.bar((0.16, 0.05, 0), (0.14, 0.04, 1.35), 0.07, OAK)
    with s.thin():
        for k in range(12):
            a, up = 2.4 * k, k / 11
            far = 0.5 * math.sin(math.pi * (0.2 + 0.7 * up))
            at = (far * math.cos(a), far * math.sin(a), high * (0.5 + 0.48 * up))
            leaf = Paint((110, 150, 72)).toned(rng.uniform(0.84, 1.18))
            ball(s, *at, 0.32 - 0.12 * up, leaf, 7)


def wild_flowers(s: Scene, look: int = 0) -> None:
    """A drift of tall wild flowers in the grass: poppies, ox-eye daisies, cornflowers or
    foxgloves."""
    rng = random.Random(550 + look)
    kinds: tuple[tuple[RGB, RGB], ...] = (
        ((216, 58, 48), (90, 104, 190)),
        ((244, 242, 234), (246, 206, 84)),
        ((92, 108, 200), (244, 242, 234)),
        ((206, 110, 170), (232, 170, 200)),
    )
    one, two = kinds[look % 4]
    with s.thin():
        for _ in range(46):
            a, far = rng.uniform(0, math.tau), 1.5 * math.sqrt(rng.random())
            u, v = far * 0.8 * math.cos(a), far * 1.25 * math.sin(a)
            high = rng.uniform(0.3, 0.75)
            stem = Paint((112, 146, 70)).toned(rng.uniform(0.8, 1.15))
            tip = (u + rng.uniform(-0.08, 0.08), v + rng.uniform(-0.08, 0.08), high)
            s.bar((u, v, 0), tip, 0.03, stem)
            if rng.random() < 0.72:
                bloom = Paint(one if rng.random() < 0.68 else two)
                if look % 4 == 3:
                    limb(s, ((*tip[:2], high * 0.6), tip), (0.05, 0.02), bloom, 5, True)
                else:
                    ball(s, *tip, 0.065, bloom.toned(rng.uniform(0.92, 1.08)), 5)


# What a town plants out for the summer, from the edge in: an edging, two colours of flowers, and
# whether something taller stands in the middle.
BEDDING: tuple[tuple[RGB, RGB, RGB, bool], ...] = (
    ((230, 228, 218), (186, 50, 48), (186, 50, 48), True),
    ((98, 106, 176), (230, 184, 66), (230, 184, 66), False),
    ((168, 182, 162), (214, 122, 150), (230, 224, 216), True),
    ((98, 138, 70), (230, 190, 78), (182, 48, 46), False),
    ((230, 226, 214), (132, 92, 164), (222, 188, 92), False),
    ((168, 182, 162), (212, 114, 54), (186, 50, 48), True),
)


def flower_bed(s: Scene, look: int = 0) -> None:
    """A round bed cut in a lawn and planted out in rings of one colour each."""
    rng = random.Random(560 + look)
    edging, one, two, tall = BEDDING[look % 6]
    s.lathe([(0.0, 1.4), (0.08, 1.36), (0.18, 0.8), (0.22, 0.0)], BOX, sides=28)
    with s.thin():
        for ring in range(8):
            far = 1.3 - 0.165 * ring
            colour = edging if ring == 0 else one if ring < 5 else two
            count = max(1, round(math.tau * far / 0.165))
            for k in range(count):
                a = math.tau * (k + 0.5 * (ring % 2)) / count
                at = (far * math.cos(a), far * math.sin(a))
                _bloom(s, rng, at, 0.13 + 0.12 * (1.3 - far) / 1.3, colour)
    if tall:
        for k in range(9):
            a = math.tau * k / 9
            tip = (0.4 * math.cos(a), 0.4 * math.sin(a), 0.56 + 0.18 * (k % 2))
            limb(s, ((0, 0, 0.2), tip), (0.09, 0.02), GREEN.toned(0.8 + 0.1 * (k % 3)), 4, True)
        limb(s, ((0, 0, 0.5), (0, 0, 0.92)), (0.08, 0.04), Paint(one), 6, True)


def long_bed(s: Scene, look: int = 0) -> None:
    """A long bed cut in a strip of grass, its rows of one colour each."""
    rng = random.Random(580 + look)
    edging, one, two, _ = BEDDING[(look + 1) % 6]
    across = [math.pi * (k / 12 - 0.5) for k in range(13)]
    side = [(0.62 * math.sin(a), 1.7 + 0.5 * math.cos(a), 0.1) for a in across]
    s.face([*side, *((u, -v, z) for u, v, z in reversed(side))], BOX, (0, 0, 1))
    with s.thin():
        for row in range(7):
            u = 0.54 - 0.18 * row
            half = 1.6 + 0.5 * math.sqrt(1 - (u / 0.62) ** 2)
            colour = edging if row in (0, 6) else one if row in (1, 5) else two
            count = round(2 * half / 0.165)
            for k in range(count):
                _bloom(s, rng, (u, 2 * half * (k / (count - 1) - 0.5)), 0.16, colour)


def _bloom(s: Scene, rng: random.Random, at: tuple[float, float], z: float, colour: RGB) -> None:
    """A flower of a bed at about that spot, or now and then the leaves of one still in bud."""
    u, v = (one + rng.uniform(-0.035, 0.035) for one in at)
    paint = GREEN.toned(0.9) if rng.random() < 0.13 else Paint(colour)
    ball(s, u, v, z, rng.uniform(0.062, 0.088), paint.toned(rng.uniform(0.84, 1.08)), 5)


def low_hedge(s: Scene, look: int = 0) -> None:
    """A length of clipped box, knee high, with a ball at either end."""
    half = 2.3
    s.box((-0.26, 0.26), (-half, half), (0, 0.55), BOX, BOX.toned(1.16))
    for v in (-half, half):
        ball(s, 0, v, 0.66, 0.42, BOX.toned(1.05), 10)


def planter(s: Scene, look: int = 0) -> None:
    """A long stone box of flowers."""
    rng = random.Random(560 + look)
    s.box((-0.36, 0.36), (-1.15, 1.15), (0.08, 0.56), STONE, Paint((92, 72, 52)))
    for v in (-0.8, 0.8):
        s.box((-0.28, 0.28), (v - 0.12, v + 0.12), (0, 0.08), STONE.toned(0.85))
    one, two = Paint(BLOOMS[look % 6]), Paint(BLOOMS[(look * 2 + 2) % 6])
    with s.thin():
        for i, j in itertools.product(range(3), range(10)):
            u, v = -0.22 + 0.22 * i, -1.0 + 0.222 * j
            ball(s, u, v, 0.62, 0.13, GREEN.toned(rng.uniform(0.85, 1.12)), 6)
            for _ in range(2):
                at = (u + rng.uniform(-0.08, 0.08), v + rng.uniform(-0.08, 0.08), 0.76)
                ball(s, *at, 0.055, one if j % 4 < 2 else two, 5)


# What is left lying and standing.


def stump(s: Scene, look: int = 0) -> None:
    """A felled trunk beside its stump, or a few field stones."""
    if look % 2:
        rng = random.Random(570 + look)
        for k in range(6):
            a, far = 2.4 * k, 0.32 * math.sqrt(k)
            size = rng.uniform(0.2, 0.42)
            at = (far * math.cos(a), far * 1.4 * math.sin(a), size * 0.3)
            tone = rng.uniform(0.86, 1.08)
            egg(s, at, (size, size * 1.2, size * 0.7), Paint((160, 156, 146)).toned(tone), 9, 5)
        return
    bark, cut = Paint((106, 82, 60)), Paint((214, 180, 128))
    s.lathe([(0, 0.42), (0.12, 0.34), (0.42, 0.31)], bark, cut, at=(-0.9, -0.6), sides=11)
    limb(s, ((-0.6, 0.2, 0.26), (1.7, 0.75, 0.24)), (0.27, 0.22), bark, 10)
    egg(s, (-0.62, 0.195, 0.26), (0.03, 0.26, 0.26), cut, 9, 5)
    limb(s, ((0.5, 0.46, 0.35), (0.75, 0.2, 0.85)), (0.09, 0.05), bark, 6, True)


def timber(s: Scene, look: int = 0) -> None:
    """A stack of planks, of poles or of bricks and roof tiles."""
    rng = random.Random(580 + look)
    if look % 3 == 0:
        for row in range(5):
            for k in range(4):
                v = -0.62 + 0.32 * k
                long = 1.8 + rng.uniform(-0.12, 0.12)
                z = 0.14 + 0.13 * row
                tone = PINE.toned(rng.uniform(0.86, 1.12))
                s.box((-long, long), (v, v + 0.29), (z, z + 0.08), tone)
        for u in (-1.2, 0.0, 1.2):
            s.box((u - 0.06, u + 0.06), (-0.7, 0.72), (0, 0.13), OAK)
    elif look % 3 == 1:
        for row, count in enumerate((6, 5, 4, 3)):
            for k in range(count):
                v = (k - (count - 1) / 2) * 0.25
                z = 0.12 + 0.2 * row
                bark = Paint((134, 108, 80)).toned(rng.uniform(0.84, 1.14))
                a, b = -1.9 + rng.uniform(-0.15, 0.15), 1.9 + rng.uniform(-0.15, 0.15)
                limb(s, ((a, v, z), (b, v, z)), (0.12, 0.1), bark, 7, True)
    else:
        brick = Paint((178, 92, 68), Stuff.BRICK)
        s.box((-0.9, 0.1), (-0.8, 0.6), (0, 0.95), brick, brick.toned(1.12))
        s.box((0.35, 1.0), (-0.75, 0.35), (0, 0.5), brick, brick.toned(1.12))
        tile = Paint((186, 102, 72))
        for k in range(12):
            s.box(
                (0.4 + 0.05 * k, 0.43 + 0.05 * k),
                (0.55, 0.95),
                (0, 0.4),
                tile.toned(0.9 + 0.02 * k),
            )


def empty_cart(s: Scene, look: int = 0) -> None:
    """A two-wheeled cart standing empty on its shafts."""
    colour: RGB = ((146, 118, 86), (96, 124, 102), (166, 88, 66))[look % 3]
    body = Paint(colour, Stuff.PLANKS, 0.2)
    with s.placed(0, 0, 0.62, 0, lean=-9):
        s.box((-1.15, 0.95), (-0.62, 0.62), (0.0, 0.06), PLANKS)
        for v in (-0.66, 0.66):
            s.bar((-1.2, v, 0.42), (1.0, v, 0.42), 0.07, body)
            for u in (-1.1, -0.45, 0.2, 0.9):
                s.bar((u, v * 0.95, 0.0), (u, v, 0.45), 0.05, body.toned(0.85))
            s.box((-1.15, 0.95), (v - 0.02, v + 0.02), (0.06, 0.32), body)
            s.bar((0.9, v * 0.76, 0.0), (2.55, v * 0.62, 0.02), 0.06, body.toned(0.85))
        s.box((-1.18, -1.12), (-0.62, 0.62), (0.06, 0.38), body)
    for v in (-0.78, 0.78):
        spoked(s, (-0.1, v, 0.56), 0.56, body.toned(0.9), 10)
    s.bar((-0.1, -0.78, 0.56), (-0.1, 0.78, 0.56), 0.08, IRON)


def chicken_run(s: Scene, look: int = 0) -> None:
    """Hens in a run of netting on a frame."""
    a, b, high = 1.3, 2.4, 1.1
    rng = random.Random(590 + look)
    with s.lying():
        corners = [(-a, -b), (a, -b), (a, b), (-a, b)]
        s.face(
            [(u, v, 0.004) for u, v in corners], Paint((158, 136, 100), Stuff.YARD, 0.5), (0, 0, 1)
        )
    wire = Paint((176, 182, 180))
    with s.thin():
        for (u0, v0), (u1, v1) in itertools.pairwise([*corners, corners[0]]):
            for z in (0.05, high):
                s.bar((u0, v0, z), (u1, v1, z), 0.05, OAK)
            count = round(math.dist((u0, v0), (u1, v1)) / 0.24)
            for k in range(count):
                t = k / count
                u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
                s.bar(
                    (u, v, 0.05),
                    (u, v, high),
                    0.05 if k % 5 == 0 else 0.012,
                    OAK if k % 5 == 0 else wire,
                )
            for z in (0.35, 0.7):
                s.bar((u0, v0, z), (u1, v1, z), 0.012, wire)
    colours: tuple[RGB, ...] = ((176, 100, 54), (240, 234, 220), (66, 60, 64))
    for k in range(5):
        with s.placed(rng.uniform(-0.8, 0.8), (k - 2) * 0.8, 0, rng.uniform(0, 360)):
            hen(s, colours[(k + look) % 3], k % 2 == 0)


def horse_at_grass(s: Scene, look: int = 0) -> None:
    """A horse out of harness in its paddock."""
    names = list(HORSES)
    horse(s, names[look % len(names)], walking=False)


def trestles(s: Scene, look: int = 0) -> None:
    """A market table left empty, its boards bare, or only the frame of a stall."""
    s.box((-DEEP, DEEP), (-WIDE, WIDE), (TABLE - 0.05, TABLE), PLANKS)
    for v in (-WIDE + 0.25, WIDE - 0.25):
        for u in (-DEEP + 0.06, DEEP - 0.06):
            s.bar((u * 1.15, v, 0), (u * 0.5, v, TABLE - 0.05), 0.05, OAK)
    if look % 2:
        for u, high in ((-0.88, 2.42), (0.62, 2.02)):
            for v in (-WIDE - 0.06, WIDE + 0.06):
                s.bar((u, v, 0), (u, v, high), 0.06, OAK)
            s.bar((u, -WIDE - 0.1, high), (u, WIDE + 0.1, high), 0.05, OAK)
        for v in (-WIDE - 0.06, WIDE + 0.06):
            s.bar((-0.88, v, 2.42), (0.62, v, 2.02), 0.05, OAK)
    else:
        s.box(
            (-0.2, 0.25),
            (-0.9, -0.35),
            (TABLE, TABLE + 0.26),
            Paint((184, 146, 98), Stuff.PLANKS, 0.13),
        )
        s.box(
            (-0.3, 0.2),
            (WIDE + 0.3, WIDE + 0.85),
            (0, 0.3),
            Paint((170, 132, 88), Stuff.PLANKS, 0.11),
        )


def loose_straw(s: Scene, look: int = 0) -> None:
    """Straw trodden into the stones where a stall or a pen stood."""
    a, b = ((2.2, 2.8), (3.0, 2.0))[look % 2]
    with s.lying():
        straw = Paint((204, 178, 116), Stuff.YARD, 1.5)
        s.face([(-a, -b, 0.004), (a, -b, 0.004), (a, b, 0.004), (-a, b, 0.004)], straw, (0, 0, 1))


# Ground laid for something to stand on.

TURF = Paint((88, 118, 56), Stuff.HAY)
EDGE = Paint((196, 188, 170))
SLAB = Paint((190, 184, 170))


def green(s: Scene, look: int = 0) -> None:
    """A lawn in the paving of a square, wider outwards as its sixth of the cell is, its corners
    rounded, within a low edging of stone."""
    near, far = -5.2, 5.0
    lean = math.radians(28)
    c, n = math.cos(lean), math.sin(lean)

    def side(u: float) -> float:
        return 9.2 + u * n / c

    def corner(u: float, r: float, turns: tuple[float, float]) -> list[tuple[float, float]]:
        middle = side(u) - r / c
        steps = (turns[0] + (turns[1] - turns[0]) * k / 8 for k in range(9))
        return [(u + r * math.sin(a), middle + r * math.cos(a)) for a in steps]

    rows = corner(near + 1.6, 1.6, (-math.pi / 2, -lean))
    rows += corner(far - 2.2, 2.2, (-lean, math.pi / 2))
    _edged(s, rows)


def small_green(s: Scene, look: int = 0) -> None:
    """A little lawn in the paving, two of which lie side by side with a way between them."""
    _edged(s, _rounded(3.6, 4.4, 1.2))


def verge(s: Scene, look: int = 0) -> None:
    """A strip of grass along the road of a square."""
    _edged(s, _rounded(1.7, 12.0, 1.7))


def _rounded(a: float, b: float, r: float) -> list[tuple[float, float]]:
    """The rows of a lawn reaching `a` metres along u and `b` along v from its middle, its corners
    rounded by `r`."""
    turns = [math.pi / 2 * k / 8 for k in range(9)]
    near = [(r - a - r * math.cos(t), b - r + r * math.sin(t)) for t in turns]
    return near + [(-u, half) for u, half in reversed(near)]


def round_green(s: Scene, look: int = 0) -> None:
    """A round lawn for the middle of a square, within an edging of stone."""
    turns = (math.pi * (k / 24 - 0.5) for k in range(25))
    _edged(s, [(5.4 * math.sin(a), 5.4 * math.cos(a)) for a in turns])


def _edged(s: Scene, rows: list[tuple[float, float]]) -> None:
    _turf(s, rows, 0.05)
    outline = [(u, half) for u, half in rows] + [(u, -half) for u, half in reversed(rows)]
    for (u0, v0), (u1, v1) in itertools.pairwise([*outline, outline[0]]):
        s.bar((u0, v0, 0.06), (u1, v1, 0.06), 0.26, EDGE, 0.12)


def _turf(s: Scene, rows: list[tuple[float, float]], z: float) -> None:
    """Mown grass, `rows` of it so far along u and so far out along v to either side, in stripes a
    little lighter and darker."""
    wide, half = 1.7, max(half for _, half in rows)
    with s.lying():
        for k in range(math.ceil(2 * half / wide)):
            a = -half + wide * k
            b = min(half, a + wide)
            tone = TURF.toned(1.03 if k % 2 else 0.95)
            for (u0, half0), (u1, half1) in itertools.pairwise(rows):
                a0, a1 = (min(max(a, -far), far) for far in (half0, half1))
                b0, b1 = (min(max(b, -far), far) for far in (half0, half1))
                if b0 - a0 + b1 - a1 > 0.01:
                    corners = [(u0, a0, z), (u1, a1, z), (u1, b1, z), (u0, b0, z)]
                    s.face(corners, tone, (0, 0, 1), (1, 0, 0))


def mown_lawn(s: Scene, look: int = 0) -> None:
    """A lawn kept short behind a house, a few daisies in it."""
    rng = random.Random(620 + look)
    a, b = ((5.6, 6.6), (4.4, 7.4))[look % 2]
    with s.lying():
        turf = Paint((97, 126, 60), Stuff.YARD, 1.6)
        s.face([(-a, -b, 0.01), (a, -b, 0.01), (a, b, 0.01), (-a, b, 0.01)], turf, (0, 0, 1))
    with s.thin():
        for _ in range(34):
            at = (rng.uniform(1 - a, a - 1), rng.uniform(1 - b, b - 1), 0.05)
            ball(s, *at, 0.05, Paint((244, 242, 232)), 4)


def terrace(s: Scene, look: int = 0) -> None:
    """A terrace of stone slabs, or of brick laid flat."""
    rng = random.Random(630 + look)
    a, b, size = 2.4, 3.0, 0.6
    slab = (SLAB, Paint((184, 118, 88)))[look % 2]
    with s.lying():
        s.face(
            [(-a, -b, 0.02), (a, -b, 0.02), (a, b, 0.02), (-a, b, 0.02)], slab.toned(0.7), (0, 0, 1)
        )
        for i, j in itertools.product(range(round(2 * a / size)), range(round(2 * b / size))):
            u, v = -a + size * i, -b + size * j
            corners = [(u + 0.03, v + 0.03), (u + size - 0.03, v + 0.03)]
            corners += [(u + size - 0.03, v + size - 0.03), (u + 0.03, v + size - 0.03)]
            tone = slab.toned(rng.uniform(0.92, 1.06))
            s.face([(*at, 0.03) for at in corners], tone, (0, 0, 1))


def gravel_drive(s: Scene, look: int = 0) -> None:
    """A drive of gravel in from the road along u."""
    with s.lying():
        for half, z, paint in (
            (1.45, 0.006, Paint((150, 138, 112), Stuff.EARTH)),
            (1.35, 0.01, Paint((204, 190, 162), Stuff.GRAVEL)),
        ):
            s.face([(-6, -half, z), (6, -half, z), (6, half, z), (-6, half, z)], paint, (0, 0, 1))


def paved_drive(s: Scene, look: int = 0) -> None:
    """Two strips of concrete slabs for the wheels of a car, grass between them."""
    rng = random.Random(640)
    with s.lying():
        for side, k in itertools.product((-1, 1), range(15)):
            u = -6 + 0.8 * k
            tone = SLAB.toned(rng.uniform(0.9, 1.04))
            v0, v1 = side * 0.72 - 0.32, side * 0.72 + 0.32
            corners = [(u + 0.02, v0), (u + 0.78, v0), (u + 0.78, v1), (u + 0.02, v1)]
            s.face([(*at, 0.02) for at in corners], tone, (0, 0, 1))


def bays(s: Scene, look: int = 0) -> None:
    """White lines painted between cars parked side by side along u."""
    line = Paint((226, 224, 214))
    with s.lying():
        for k in range(6):
            u = (k - 2.5) * 2.5
            s.face(
                [
                    (u - 0.06, -2.5, 0.01),
                    (u + 0.06, -2.5, 0.01),
                    (u + 0.06, 2.5, 0.01),
                    (u - 0.06, 2.5, 0.01),
                ],
                line,
                (0, 0, 1),
            )
