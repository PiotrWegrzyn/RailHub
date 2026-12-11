"""The farmstead of a farm growing sugar beet in mild lands about 1850, built as a lit model in
metres (railroads.ui.pixel.art.lit_farmsteads): a whitewashed farmhouse with turquoise shutters
under a half-hipped roof of tiles, hollyhocks along its wall and storks nesting on its chimney, and
the little brick sugar house with its round chimney, where the beets heaped in the yard are boiled
down to sugar."""

import math
import random

from railroads.ui.pixel.art.harbour import Wall, ball, barrel, dray, person
from railroads.ui.pixel.art.lit_farmsteads import LEFT, RIGHT, by_left, by_right, farmstead
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    Sash,
    band,
    bench,
    door,
    gabled,
    lay,
    opening,
    ridge,
    tree,
    walls,
    window,
)
from railroads.ui.pixel.art.sugar_estate import (
    LIMEWASH,
    SHADE,
    SHUTTERED,
    TURQUOISE,
    TURQUOISE_DOOR,
    WHITE,
    sugar_loaves,
)

TILES = Paint((172, 90, 62), Stuff.TILES)
OLD_TILES = Paint((150, 88, 66), Stuff.TILES)
BRICK = Paint((190, 98, 70), Stuff.BRICK)
DARK_BRICK = Paint((150, 76, 58), Stuff.BRICK)
TARRED = Paint((74, 70, 68), Stuff.PLASTER)
STEP = Paint((186, 178, 160), Stuff.ASHLAR)
ROOTS = (242, 226, 190)
LEAFY = Paint((112, 150, 66))
TWIGS = Paint((116, 92, 66), Stuff.TIMBER)
FEATHERS = Paint((246, 244, 238))
BLACK_FEATHERS = Paint((44, 42, 46))
BILL = Paint((206, 70, 44))
LINDEN = (104, 136, 62)
HOLLYHOCKS = ((226, 92, 138), (240, 214, 120), (246, 238, 236), (188, 52, 84), (232, 140, 92))


# The farmhouse.


def _farmhouse(s: Scene, long: float, deep: float) -> None:
    hu, hv, eaves, top = long / 2, deep / 2, 3.15, 6.9
    s.box((-hu, hu), (-hv, hv), (0.0, eaves), LIMEWASH)
    front, end, _, _ = walls(s, (-hu, hu), (-hv, hv))
    for wall in (front, end):
        wall.patch((0.0, wall.long), (0.0, 0.42), TARRED, 0.04)
    door(front, hu, 0.16, 1.15, 2.05, TURQUOISE_DOOR, Sash(WHITE, casing=WHITE), 0.35)
    front.block((hu - 0.9, hu + 0.9), (0.0, 0.16), 0.7, STEP)
    for wall, spots in ((front, (1.75, 3.9, long - 3.9, long - 1.75)), (end, (1.7, deep - 1.7))):
        for at in spots:
            window(wall, at, 0.95, 0.95, 1.25, SHUTTERED)
            for side in (-1, 1):
                a = at + side * 0.75
                wall.patch((a - 0.25, a + 0.25), (0.92, 2.24), TURQUOISE, 0.1)
    _half_hipped(s, (hu, hv), (eaves, top))
    gable = Wall(s, (hu, 0.5), (hu, -0.5))
    window(gable, 0.5, eaves + 0.55, 0.8, 0.95, SHUTTERED)
    s.box((-2.5, -1.5), (-0.48, 0.48), (top - 0.7, top + 1.1), LIMEWASH)
    s.box((-2.6, -1.4), (-0.58, 0.58), (top + 0.85, top + 1.1), DARK_BRICK)
    with s.placed(-2.0, 0.0, top + 1.1):
        _storks(s)
    for a, b in ((0.3, 1.0), (2.6, 3.1), (long - 3.1, long - 2.6), (long - 1.0, long - 0.3)):
        _hollyhocks(front, (a, b), int(a * 10))
    with s.placed(-hu + 3.9, hv + 0.45):
        bench(s, 1.5)


def _half_hipped(s: Scene, half: Flat, z: Flat, over: float = 0.5, ends: float = 0.35) -> None:
    """A roof of tiles over a block `half` its length and its depth either way, from its eaves up to
    its ridge along u, its gables cut off to a small hip over their upper part."""
    (hu, hv), (eaves, top) = half, z
    fall = (top - eaves) / hv
    cut = eaves + (top - eaves) * 0.56
    inner = hv - (cut - eaves) / fall
    run = (top - cut) / 1.5
    low, out, far = eaves - over * fall, hv + over, hu + ends
    for side in (-1.0, 1.0):
        slope = [
            (-far, side * out, low),
            (far, side * out, low),
            (far, side * inner, cut),
            (far - run, 0.0, top),
            (-far + run, 0.0, top),
            (-far, side * inner, cut),
        ]
        s.face(slope, TILES, (0.0, side * fall, 1.0))
        edge = [(-far, side * out, low - 0.16), (far, side * out, low - 0.16)]
        s.face([*edge, (far, side * out, low), (-far, side * out, low)], WHITE, (0, side, 0))
    for way in (-1.0, 1.0):
        wall = [(-hv, eaves), (hv, eaves), (inner, cut), (-inner, cut)]
        s.face([(way * hu, v, z) for v, z in wall], LIMEWASH, (way, 0, 0))
        hip = [(way * far, -inner, cut), (way * far, inner, cut), (way * (far - run), 0.0, top)]
        s.face(hip, TILES, (way * 1.5, 0.0, 1.0))
        for side in (-1.0, 1.0):
            foot, head = (
                (way * (far + 0.02), side * out, low - 0.1),
                (way * (far + 0.02), side * inner, cut),
            )
            s.bar(foot, head, 0.08, WHITE, 0.24)
        ridge(s, (way * far, -inner, cut), (way * (far - run), 0.0, top), TILES.toned(1.12), 0.2)
        ridge(s, (way * far, inner, cut), (way * (far - run), 0.0, top), TILES.toned(1.12), 0.2)
    ridge(s, (-far + run, 0.0, top + 0.03), (far - run, 0.0, top + 0.03), TILES.toned(1.12))


def _hollyhocks(wall: Wall, along: Flat, seed: int) -> None:
    """Hollyhocks flowering along the foot of a wall."""
    rng = random.Random(seed)
    at = along[0]
    while at < along[1]:
        u, v, _ = wall.spot(at, 0.0, rng.uniform(0.3, 0.5))
        tall = rng.uniform(0.9, 1.9)
        bloom = Paint(rng.choice(HOLLYHOCKS), Stuff.FLOWERS)
        ball(wall.s, u, v, 0.25, 0.3, Paint((92, 132, 58), Stuff.LEAVES), 8)
        for k in range(5):
            z = 0.45 + (tall - 0.45) * k / 4
            ball(wall.s, u, v, z, 0.21 - 0.02 * k, bloom, 6)
        at += rng.uniform(0.34, 0.6)


def _storks(s: Scene) -> None:
    """A nest of twigs built broad and high, and the two storks whose it is."""
    s.lathe([(0.0, 0.6), (0.35, 1.0), (0.62, 1.05)], TWIGS, TWIGS.toned(0.7), sides=14)
    rng = random.Random(4)
    with s.thin():
        for _ in range(26):
            a, z = rng.uniform(0, math.tau), rng.uniform(0.2, 0.6)
            c, n = math.cos(a), math.sin(a)
            out = 1.0 + rng.uniform(0.05, 0.4)
            tip = (out * c - 0.5 * n, out * n + 0.5 * c, z + rng.uniform(-0.1, 0.12))
            s.bar(
                (0.85 * c + 0.2 * n, 0.85 * n - 0.2 * c, z),
                tip,
                0.07,
                TWIGS.toned(rng.uniform(0.9, 1.4)),
            )
    with s.placed(0.2, 0.25, 0.6, 24):
        _stork(s, 0.0)
    with s.placed(-0.45, -0.3, 0.6, 200):
        _stork(s, 0.35)


def _stork(s: Scene, bent: float) -> None:
    """A stork standing with its head towards u, nearly twice its size so it can be seen, its neck
    bent down by `bent`."""
    with s.placed(scale=1.7), s.thin():
        for side in (-0.05, 0.05):
            s.bar((0.0, side, 0.0), (0.0, side, 0.42), 0.035, BILL)
        ring = [(math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)) for k in range(9)]
        rings = [(-0.42, 0.5, 0.02), (-0.2, 0.55, 0.12), (0.06, 0.6, 0.14), (0.22, 0.68, 0.08)]
        body = [[(u, r * c, z + r * h) for c, h in ring] for u, z, r in rings]
        s.skin(body, lambda i, _: BLACK_FEATHERS if i == 0 else FEATHERS, (0.0, 0.58))
        head = (0.38, 0.0, 1.04 - bent)
        s.bar((0.18, 0.0, 0.66), head, 0.08, FEATHERS)
        ball(s, *head, 0.07, FEATHERS, 6)
        s.bar(head, (0.74, 0.0, 0.94 - 1.5 * bent), 0.045, BILL)


# The sugar house.


def _sugar_house(s: Scene, long: float, deep: float) -> None:
    """The sugar house: brick, its round-headed windows and its wide door framed in white, with
    steam let out through the vent along its ridge."""
    hu, hv, eaves, top = long / 2, deep / 2, 3.5, 5.9
    s.box((-hu, hu), (-hv, hv), (0.0, eaves), BRICK)
    front, end, _, _ = walls(s, (-hu, hu), (-hv, hv))
    band((front, end), (0.0, 0.4), 0.06, DARK_BRICK)
    band((front, end), (eaves - 0.3, eaves - 0.1), 0.1, WHITE)
    arched = Sash(WHITE, (2, 3), casing=WHITE, casing_wide=0.18, sill=WHITE, rise=0.5)
    for at in (1.3, 3.0, long - 1.3):
        window(front, at, 1.0, 1.0, 1.85, arched)
    at = long - 3.3
    lay(front, opening(at, 0.0, 1.7, 2.65, 0.85, 0.18), WHITE, 0.06)
    lay(front, opening(at, 0.0, 1.7, 2.65, 0.85), SHADE, 0.08)
    front.patch((at - 0.5, at + 0.5), (0.0, 0.7), Paint((240, 140, 54)), 0.1)
    window(end, deep / 2, 1.0, 1.0, 1.85, arched)
    size = (-hu, hu), (-hv, hv), (eaves, top)
    gabled(s, *size, OLD_TILES, BRICK, 0.35, 0.3, OLD_TILES.toned(1.15), WHITE, 0.22)
    vent = (-hu * 0.5, hu * 0.5), (-0.5, 0.5)
    louvres = Paint((232, 228, 214), Stuff.PLANKS, 0.16)
    s.box(*vent, (top - 0.5, top + 0.5), louvres)
    gabled(s, *vent, (top + 0.5, top + 0.95), OLD_TILES, louvres, 0.22, 0.2)


CHIMNEY = 11.4


def _chimney(s: Scene) -> None:
    """The sugar house's round chimney of brick on a square foot, a white band round it near its
    top."""
    s.box((-1.0, 1.0), (-1.0, 1.0), (0.0, 1.7), DARK_BRICK)
    s.box((-1.1, 1.1), (-1.1, 1.1), (1.7, 1.95), STEP)
    s.lathe([(1.95, 0.78), (CHIMNEY - 1.5, 0.53)], BRICK, sides=18)
    s.lathe([(CHIMNEY - 1.5, 0.56), (CHIMNEY - 0.9, 0.54)], WHITE, sides=18)
    s.lathe([(CHIMNEY - 0.9, 0.52), (CHIMNEY - 0.4, 0.5)], BRICK, sides=18)
    s.lathe([(CHIMNEY - 0.4, 0.66), (CHIMNEY, 0.7)], DARK_BRICK, SHADE, sides=18)


# The yard.


def _beets(s: Scene, long: float, wide: float, high: float, many: int, seed: int) -> None:
    """Beets heaped `long` by `wide`, lying every way."""
    rng = random.Random(seed)
    a, b = long / 2, wide / 2
    core = Paint(ROOTS).toned(0.5)
    s.gable((-a * 0.8, a * 0.8), (-b * 0.8, b * 0.8), (0.02, high * 0.8), core, core, 0.0, 0.0)
    for _ in range(many):
        u, v = rng.uniform(-a, a), rng.uniform(-b, b)
        slope = max(abs(u) / a * 0.9, abs(v) / b)
        z = max(0.1, high * (1 - slope) + rng.uniform(-0.05, 0.12))
        with s.placed(u, v, z, rng.uniform(0, 360), lean=rng.uniform(-30, 50)):
            _beet(s, rng.uniform(0.85, 1.15), rng.uniform(0.9, 1.06))


def _beet(s: Scene, size: float, tone: float) -> None:
    """A sugar beet lying along u, its tail towards u, with what is left of its leaves; half as big
    again as life so it can be told from a potato."""
    rings = ((-0.2, 0.12), (-0.1, 0.2), (0.08, 0.18), (0.34, 0.04))
    turns = [math.tau * k / 7 for k in range(8)]
    sections = [
        [(u * size, r * size * math.cos(t), r * size * math.sin(t)) for t in turns]
        for u, r in rings
    ]
    s.skin(sections, Paint(ROOTS).toned(tone), (0.0, 0.0))
    s.face(sections[0][:-1], LEAFY.toned(tone), (-1, 0, 0), (0, 1, 0))


# The farmstead: where each thing stands, as how far down its edge and how far in from it, and where
# the ground is trodden bare, in rounds (x, y, radius).

HOUSE, HOUSE_AT = (11.4, 6.2), (13.4, 3.1)
SUGAR_HOUSE, SUGAR_HOUSE_AT = (8.2, 5.2), (4.7, 2.6)
CHIMNEY_AT = 10.6, 1.7
TRODDEN = (
    (-2.0, 3.6, 2.4), (-5.0, 5.6, 2.6), (-1.4, 6.6, 2.8), (2.0, 7.8, 2.2), (-7.8, 8.0, 2.2),
    (-3.8, 8.4, 2.2), (5.2, 8.6, 1.8), (1.0, 4.4, 1.8),
)  # fmt: skip


def _farm(s: Scene) -> None:
    with s.placed(*by_right(*HOUSE_AT), 0.0, RIGHT):
        _farmhouse(s, *HOUSE)
    with s.placed(*by_left(*SUGAR_HOUSE_AT), 0.0, LEFT):
        _sugar_house(s, *SUGAR_HOUSE)
    with s.placed(*by_left(*CHIMNEY_AT), 0.0, LEFT):
        _chimney(s)
    with s.placed(*by_left(16.4, 3.2)):
        tree(s, 8.4, 5, LINDEN)
    with s.placed(-9.2, 7.6, 0.0, -24):
        _beets(s, 4.8, 2.9, 1.8, 230, 1)
    with s.placed(-2.4, 7.4, 0.0, 6):
        dray(s, 0, lambda load: _beets(load, 2.9, 1.5, 0.85, 80, 2))
    with s.placed(-3.2, 2.9, 0.0, LEFT):
        sugar_loaves(s)
    for u, v, size in ((0.9, 2.2, 1.6), (1.8, 2.7, 1.5)):
        with s.placed(u, v):
            barrel(s, size)
    for x, y, turn, look in ((-6.4, 6.4, 170, 1), (-5.6, 8.6, 30, 4), (2.6, 6.2, 200, 2)):
        with s.placed(x, y, 0.0, turn):
            person(s, look)


def beet_farm() -> Sprite:
    """The farmstead of a farm growing sugar beet, with the smoke of its sugar house."""
    return farmstead(_farm, TRODDEN, [(*by_left(*CHIMNEY_AT), CHIMNEY)])
