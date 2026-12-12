"""What stands in the gardens of villages and towns as lit models in metres
(railroads.ui.pixel.art.lit_scene): wells and pumps, beehives, washing on its line, sheds and hen
houses, firewood, ponds, haystacks, and the tools left lying.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random

from railroads.ui.pixel.art.garden_beds import SOIL, lily_pads
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import cow, sheep
from railroads.ui.pixel.art.street_parts import (
    barrel,
    egg,
    limb,
    loft,
    oval,
    panel,
    ring,
    sheet,
    spoked,
)

OAK = Paint((128, 98, 68), Stuff.TIMBER)
GREY_WOOD = Paint((158, 142, 118), Stuff.TIMBER)
BOARDING = Paint((146, 118, 86), Stuff.BOARDS, 0.17)
TARRED = Paint((70, 60, 52), Stuff.BOARDS, 0.17)
GREEN_BOARDS = Paint((92, 122, 92), Stuff.BOARDS, 0.17)
SHINGLES = Paint((136, 116, 94), Stuff.SHINGLES)
PANTILES = Paint((176, 92, 64), Stuff.TILES)
RUBBLE = Paint((166, 158, 142), Stuff.RUBBLE)
BRICK = Paint((172, 92, 68), Stuff.BRICK)
STRAW = Paint((214, 180, 104), Stuff.HAY)
HAY = Paint((190, 172, 92), Stuff.HAY)
IRON = Paint((58, 58, 62))
ZINC = Paint((164, 172, 176))
LINEN = (240, 236, 226)
DARK = Paint((44, 36, 30))
WHITE = Paint((238, 234, 224))


# Water.


def well(s: Scene, look: int = 0) -> None:
    """A draw well: a ring of stone under a little pitched roof on two posts, a windlass between
    them with its crank, and a bucket on the rim."""
    stone = (RUBBLE, BRICK)[look % 2]
    s.lathe([(0.0, 0.78), (0.78, 0.74)], stone, sides=14)
    coping = Paint((196, 188, 170))
    rim, hole = ring((0, 0, 0.86), (0.84, 0.84), 14), ring((0, 0, 0.86), (0.56, 0.56), 14)
    loft(s, [ring((0, 0, 0.76), (0.84, 0.84), 14), rim], coping)
    loft(s, [rim, hole], coping)
    s.face(ring((0, 0, 0.62), (0.56, 0.56), 14), Paint((42, 54, 60)), (0, 0, 1))
    for v in (-0.92, 0.92):
        s.box((-0.07, 0.07), (v - 0.07, v + 0.07), (0.0, 2.1), OAK)
        for u in (-0.5, 0.5):
            s.bar((0, v, 1.55), (u, v, 2.02), 0.07, OAK)
    s.bar((0, -1.0, 1.45), (0, 1.0, 1.45), 0.16, OAK.toned(1.15))
    s.bar((0, 1.0, 1.45), (0.0, 1.16, 1.45), 0.04, IRON)
    s.bar((0.0, 1.16, 1.45), (0.26, 1.16, 1.25), 0.04, IRON)
    s.bar((0.26, 1.16, 1.25), (0.26, 1.38, 1.25), 0.05, OAK)
    s.rope((0.0, 0.0, 1.4), (0.0, 0.0, 0.8), 0.04, Paint((176, 152, 108)))
    roof = (SHINGLES, PANTILES)[look % 2]
    with s.placed(turn=90):
        s.gable((-1.12, 1.12), (-0.62, 0.62), (2.05, 2.72), roof, OAK, 0.22, 0.16, 0.07)
    with s.placed(0.55, -0.3, 0.86):
        bucket(s)


def bucket(s: Scene) -> None:
    """A wooden pail with iron hoops, full."""
    stave = Paint((168, 126, 82), Stuff.BOARDS, 0.08)
    s.lathe([(0.0, 0.12), (0.28, 0.16)], stave, Paint((92, 126, 144)), sides=9)
    for z, r in ((0.06, 0.137), (0.21, 0.155)):
        s.lathe([(z, r), (z + 0.03, r + 0.003)], IRON, sides=9)
    bow = [(0.0, 0.16 * math.cos(a), 0.28 + 0.16 * math.sin(a)) for a in _half_turn(6)]
    with s.thin():
        for a, b in itertools.pairwise(bow):
            s.bar(a, b, 0.02, IRON)


def _half_turn(steps: int) -> list[float]:
    return [math.pi * k / steps for k in range(steps + 1)]


def pump(s: Scene, look: int = 0) -> None:
    """A cast-iron pump with its handle and spout over a stone trough."""
    paint = Paint(((58, 96, 74), (70, 84, 104))[look % 2])
    s.box((-0.45, 0.45), (-0.4, 0.4), (0.0, 0.1), Paint((184, 176, 160)))
    profile = [(0.1, 0.17), (0.2, 0.12), (1.25, 0.1), (1.3, 0.15), (1.42, 0.14), (1.6, 0.02)]
    s.lathe(profile, paint, sides=10)
    limb(s, ((0.1, 0, 0.95), (0.36, 0, 0.97), (0.42, 0, 0.82)), (0.05, 0.045, 0.04), paint, 7, True)
    limb(
        s,
        ((-0.08, 0, 1.28), (-0.42, 0, 1.12), (-0.62, 0, 0.72)),
        (0.03, 0.028, 0.035),
        paint,
        6,
        True,
    )
    trough(s, 0.72, 0.0, 1.1)


def trough(s: Scene, u: float, v: float, long: float) -> None:
    """A stone trough full of water, lying along v."""
    stone = Paint((176, 170, 156), Stuff.RUBBLE)
    a, b = 0.3, long / 2
    s.box((u - a, u + a), (v - b, v + b), (0.0, 0.46), stone, stone.toned(1.12))
    water = [
        (u - 0.2, v - b + 0.1),
        (u + 0.2, v - b + 0.1),
        (u + 0.2, v + b - 0.1),
        (u - 0.2, v + b - 0.1),
    ]
    s.face([(x, y, 0.465) for x, y in water], Paint((112, 142, 156)), (0, 0, 1))


def water_butt(s: Scene, look: int = 0) -> None:
    """A barrel of rain water on two bricks with a can beside it."""
    stave = Paint(((112, 84, 60), (84, 104, 88))[look % 2], Stuff.BOARDS, 0.11)
    s.box((-0.3, 0.3), (-0.3, -0.12), (0, 0.16), BRICK)
    s.box((-0.3, 0.3), (0.12, 0.3), (0, 0.16), BRICK)
    s.lathe([(0.16, 0.3), (0.6, 0.37), (1.05, 0.31)], stave, Paint((96, 128, 144)), sides=12)
    for z, r in ((0.3, 0.335), (0.86, 0.35)):
        s.lathe([(z, r), (z + 0.05, r + 0.004)], IRON, sides=12)
    with s.placed(0.55, 0.28, 0, 40):
        watering_can(s)


def watering_can(s: Scene, paint: Paint = ZINC) -> None:
    s.lathe([(0.0, 0.14), (0.3, 0.12)], paint, paint.toned(0.5), sides=10)
    limb(s, ((0.12, 0, 0.1), (0.4, 0, 0.38)), (0.028, 0.02), paint, 6, True)
    s.lathe([(0.36, 0.03), (0.42, 0.065)], paint.toned(1.1), paint, at=(0.42, 0), sides=8)
    bow = [(-0.12 + 0.12 * math.cos(a), 0.0, 0.28 + 0.14 * math.sin(a)) for a in _half_turn(6)]
    with s.thin():
        for a, b in itertools.pairwise(bow):
            s.bar(a, b, 0.022, paint.toned(0.85))


# How far a pond reaches from its middle along u and along v.
POND = (3.9, 5.2)


def pond(s: Scene, look: int = 0) -> None:
    """A village pond: still water in a hollow, its rim trodden to mud, with tufts of grass, stones
    and lilies."""
    rng = random.Random(9 + look)
    turns = [math.tau * k / 36 for k in range(36)]
    wobble = [
        1
        + 0.08 * math.sin(2 * a + look)
        + 0.05 * math.sin(3 * a + 1.3 * look)
        + 0.02 * math.sin(7 * a)
        for a in turns
    ]

    def shore(share: float, z: float) -> list[Vec]:
        return [
            (POND[0] * share * w * math.cos(a), POND[1] * share * w * math.sin(a), z)
            for a, w in zip(turns, wobble, strict=True)
        ]

    wet, mud = Paint((92, 84, 58), Stuff.EARTH), Paint((128, 114, 78), Stuff.EARTH)
    with s.lying():
        s.face(shore(0.94, 0.002), mud, (0, 0, 1))
        s.face(shore(0.91, 0.004), wet, (0, 0, 1))
        with s.shadeless():
            s.face(shore(0.88, 0.008), Paint((92, 122, 116), Stuff.POOL, 0.52), (0, 0, 1))
        lily_pads(s, (POND[0] * 0.3, -POND[1] * 0.42), rng)
        lily_pads(s, (-POND[0] * 0.38, POND[1] * 0.3), rng)
    for n in range(54):
        k = rng.randrange(36)
        share = rng.uniform(0.9, 1.0)
        u, v = (
            POND[0] * share * wobble[k] * math.cos(turns[k]),
            POND[1] * share * wobble[k] * math.sin(turns[k]),
        )
        if n < 11:
            size = rng.uniform(0.12, 0.28)
            stone = Paint((168, 162, 148)).toned(rng.uniform(0.82, 1.08))
            egg(s, (u, v, size * 0.25), (size, size * 1.2, size * 0.55), stone, 8, 4)
        else:
            _tuft(s, rng, u, v)


def _tuft(s: Scene, rng: random.Random, u: float, v: float) -> None:
    """A tuft of rough grass."""
    green = Paint((112, 142, 66))
    with s.thin():
        for _ in range(7):
            a, high = rng.uniform(0, math.tau), rng.uniform(0.22, 0.48)
            foot = (u + rng.uniform(-0.1, 0.1), v + rng.uniform(-0.1, 0.1), 0.0)
            tip = (foot[0] + 0.16 * math.cos(a), foot[1] + 0.16 * math.sin(a), high)
            s.bar(foot, tip, 0.035, green.toned(rng.uniform(0.75, 1.2)))


def jetty(s: Scene, look: int = 0) -> None:
    """A plank landing out over the water, along u."""
    for v in (-0.5, 0.5):
        for u in (0.3, 1.9):
            s.post(u, v, (-0.05, 0.42), 0.06, OAK)
    for k in range(9):
        u = -0.1 + 0.25 * k
        s.box((u, u + 0.22), (-0.6, 0.6), (0.3, 0.36), GREY_WOOD.toned(0.92 + 0.05 * (k % 3)))


DUCKS: tuple[tuple[RGB, RGB], ...] = (
    ((168, 160, 148), (42, 92, 66)),
    ((150, 116, 82), (136, 104, 74)),
    ((244, 242, 234), (244, 242, 234)),
)


def duck(s: Scene, kind: int, turn: float = 0.0) -> None:
    """A duck on the water: a drake, a brown duck or a white one."""
    body, head = (Paint(colour) for colour in DUCKS[kind % len(DUCKS)])
    with s.placed(turn=turn), s.thin():
        egg(s, (0, 0, 0.07), (0.23, 0.13, 0.11), body, 9, 5)
        egg(s, (-0.2, 0, 0.12), (0.1, 0.07, 0.05), body.toned(0.85), 7, 4)
        limb(s, ((0.14, 0, 0.12), (0.19, 0, 0.26)), (0.055, 0.045), head, 7)
        egg(s, (0.21, 0, 0.29), (0.07, 0.052, 0.055), head, 7, 5)
        s.bar((0.26, 0, 0.28), (0.35, 0, 0.265), 0.04, Paint((226, 168, 62)), 0.02)


def ducks(s: Scene, look: int = 0) -> None:
    """Ducks on a pond, a brown one with her ducklings among them, rings spreading round them."""
    rng = random.Random(70 + look)
    spots = ((0.0, 0.0), (0.9, 0.8), (-0.7, 1.0), (0.5, -1.0), (-0.9, -0.7))
    for k, (u, v) in enumerate(spots[: 4 + look % 2]):
        turn = rng.uniform(0, 360)
        with s.placed(u + rng.uniform(-0.2, 0.2), v + rng.uniform(-0.2, 0.2)):
            with s.lying(), s.shadeless():
                for far in (0.34, 0.5):
                    rim, low = (
                        ring((0, 0, 0.003), (far, far), 16),
                        ring((0, 0, 0.003), (far - 0.035, far - 0.035), 16),
                    )
                    loft(s, [rim, low], Paint((168, 190, 190)))
            duck(s, (0, 1, 2, 0, 2)[(k + look) % 5], turn)
    down = Paint((232, 208, 112))
    for k in range(4):
        with s.placed(0.35 + 0.24 * k, 0.15 + 0.07 * math.sin(2 * k), 0, 12), s.thin():
            egg(s, (0, 0, 0.04), (0.08, 0.05, 0.05), down, 6, 4)
            egg(s, (0.07, 0, 0.11), (0.035, 0.03, 0.03), down, 6, 4)


# Animals at grass.


def cow_at_grass(s: Scene, look: int = 0) -> None:
    """A cow standing in her pasture."""
    cow(s, look, walking=False)


def sheep_at_grass(s: Scene, look: int = 0) -> None:
    """A ewe grazing with her lamb, and another looking up."""
    sheep(s, 12, look % 2 == 1, grazing=True)
    with s.placed(-0.2, 1.15, 0, -38):
        sheep(s, 0, False, grazing=look % 2 == 0)
    with s.placed(0.5, -0.85, 0, 30, scale=0.55):
        sheep(s, 0, False, grazing=False)


def goat(s: Scene, look: int = 0) -> None:
    """A goat on a tether, its peg and rope before it."""
    coat = Paint(((240, 234, 220), (126, 92, 66))[look % 2])
    with s.thin():
        body = barrel(
            (
                (-0.42, 0.68, 0.08, 0.1),
                (-0.36, 0.66, 0.17, 0.2),
                (0.0, 0.64, 0.19, 0.22),
                (0.3, 0.67, 0.16, 0.2),
                (0.4, 0.72, 0.1, 0.13),
            ),
            sides=9,
        )
        loft(s, body, coat, (coat, coat))
        for u, v in itertools.product((-0.28, 0.26), (-0.11, 0.11)):
            limb(s, ((u, v, 0.5), (u + 0.01, v, 0.0)), (0.05, 0.028), coat.toned(0.9), 6)
        limb(s, ((0.34, 0, 0.74), (0.52, 0, 1.0)), (0.1, 0.07), coat, 7)
        limb(s, ((0.52, 0, 1.0), (0.72, 0, 0.9)), (0.075, 0.042), coat.toned(0.94), 7, True)
        s.bar((0.66, 0, 0.86), (0.64, 0, 0.72), 0.03, coat.toned(0.85))
        for side in (-1, 1):
            limb(
                s,
                ((0.5, side * 0.04, 1.05), (0.42, side * 0.07, 1.2), (0.32, side * 0.08, 1.24)),
                (0.025, 0.02, 0.008),
                Paint((110, 96, 82)),
                5,
                True,
            )
            limb(s, ((0.5, side * 0.06, 1.02), (0.47, side * 0.19, 1.0)), (0.03, 0.012), coat, 5)
        s.bar((-0.42, 0, 0.76), (-0.52, 0, 0.88), 0.05, coat)
        s.bar((1.5, -0.5, 0.0), (1.5, -0.5, 0.35), 0.05, OAK)
        s.rope((0.46, 0.0, 0.9), (1.1, -0.3, 0.06), 0.025, Paint((150, 130, 96)))
        s.rope((1.1, -0.3, 0.06), (1.5, -0.5, 0.2), 0.025, Paint((150, 130, 96)))


# Bees, hens and pigs.


def skeps(s: Scene, look: int = 0) -> None:
    """Straw beehives in a row on a bench against a screen of boards, facing along u."""
    rng = random.Random(3 + look)
    for v in (-1.35, 1.35):
        s.box((-0.48, -0.4), (v - 0.05, v + 0.05), (0, 1.5), OAK)
        s.box((0.2, 0.3), (v - 0.05, v + 0.05), (0, 0.42), OAK)
    s.box((-0.44, 0.4), (-1.45, 1.45), (0.42, 0.5), GREY_WOOD)
    s.box((-0.48, -0.44), (-1.42, 1.42), (0.5, 1.46), BOARDING.toned(0.9))
    roof = [(-0.62, -1.6, 1.62), (-0.1, -1.6, 1.46), (-0.1, 1.6, 1.46), (-0.62, 1.6, 1.62)]
    s.face(roof, SHINGLES, (0.28, 0, 1), (0, 1, 0))
    s.face([(u, v, z - 0.05) for u, v, z in roof], SHINGLES.toned(0.5), (-0.28, 0, -1))
    for k in range(4):
        v = -1.05 + 0.7 * k
        hive = STRAW.toned(rng.uniform(0.94, 1.08))
        profile = [(0.5, 0.27), (0.6, 0.3), (0.78, 0.28), (0.95, 0.2), (1.05, 0.1), (1.1, 0.02)]
        s.lathe(profile, hive, at=(0.02, v), sides=12)
        for z, r in ((0.66, 0.302), (0.84, 0.258)):
            s.lathe([(z, r), (z + 0.03, r)], hive.toned(0.72), at=(0.02, v), sides=12)
        s.box((0.26, 0.33), (v - 0.05, v + 0.05), (0.5, 0.57), DARK)


def hives(s: Scene, look: int = 0) -> None:
    """Two box hives of painted boards on their legs."""
    colours = ((236, 232, 220), (180, 204, 212), (226, 204, 140), (176, 200, 164))
    for k, (u, v, turn) in enumerate(((-0.1, -0.75, 6), (0.15, 0.7, -8))):
        paint = Paint(colours[(k + 2 * look) % 4], Stuff.CLAPBOARD, 0.14)
        with s.placed(u, v, 0, turn):
            for x, y in itertools.product((-0.2, 0.2), (-0.2, 0.2)):
                s.box((x - 0.03, x + 0.03), (y - 0.03, y + 0.03), (0, 0.22), OAK)
            s.box((-0.3, 0.42), (-0.28, 0.28), (0.2, 0.25), GREY_WOOD)
            s.box((-0.28, 0.28), (-0.27, 0.27), (0.25, 0.62), paint)
            s.box((-0.25, 0.25), (-0.24, 0.24), (0.62, 0.92), paint.toned(0.97))
            with s.placed(turn=90):
                s.gable((-0.3, 0.3), (-0.3, 0.3), (0.94, 1.12), ZINC, paint, 0.05, 0.05, 0.04)
            s.box((0.28, 0.3), (-0.1, 0.1), (0.27, 0.32), DARK)


def hen_house(s: Scene, look: int = 0) -> None:
    """A little house on legs for hens with a ladder up to its door."""
    paint = (GREEN_BOARDS, BOARDING, Paint((176, 84, 66), Stuff.BOARDS, 0.17))[look % 3]
    for u, v in itertools.product((-0.6, 0.6), (-0.75, 0.75)):
        s.box((u - 0.05, u + 0.05), (v - 0.05, v + 0.05), (0, 0.5), OAK)
    s.box((-0.7, 0.7), (-0.9, 0.9), (0.45, 1.3), paint)
    with s.placed(turn=90):
        s.gable((-0.9, 0.9), (-0.7, 0.7), (1.3, 1.85), SHINGLES, paint, 0.16, 0.12, 0.06)
    s.box((0.7, 0.715), (0.2, 0.52), (0.52, 0.95), DARK)
    s.box((0.7, 0.72), (-0.6, -0.1), (0.75, 1.1), WHITE)
    s.box((0.72, 0.725), (-0.55, -0.15), (0.8, 1.05), Paint((74, 92, 104)))
    foot, top = (1.5, 0.36, 0.02), (0.72, 0.36, 0.5)
    s.bar(foot, top, 0.3, GREY_WOOD, 0.04)
    for k in range(5):
        t = (k + 0.5) / 5
        u, z = foot[0] + (top[0] - foot[0]) * t, foot[2] + (top[2] - foot[2]) * t + 0.04
        s.bar((u, 0.2, z), (u, 0.52, z), 0.04, OAK)


def sty(s: Scene, look: int = 0) -> None:
    """A stone pigsty with a pantiled roof and its walled yard."""
    s.box((-1.9, -0.5), (-1.2, 1.2), (0, 1.25), RUBBLE)
    with s.placed(-1.2, 0, 0, 90):
        s.gable((-1.2, 1.2), (-0.7, 0.7), (1.25, 1.85), PANTILES, RUBBLE, 0.18, 0.12, 0.07)
    s.box((-0.5, -0.48), (-0.35, 0.35), (0, 0.85), DARK)
    with s.lying():
        yard = [(-0.5, -1.2), (1.5, -1.2), (1.5, 1.2), (-0.5, 1.2)]
        s.face([(u, v, 0.02) for u, v in yard], Paint((110, 88, 64), Stuff.EARTH), (0, 0, 1))
    top = RUBBLE.toned(1.15)
    s.box((-0.5, 1.5), (-1.36, -1.16), (0, 0.72), RUBBLE, top)
    s.box((-0.5, 1.5), (1.16, 1.36), (0, 0.72), RUBBLE, top)
    s.box((1.36, 1.56), (-1.36, -0.5), (0, 0.72), RUBBLE, top)
    s.box((1.36, 1.56), (0.5, 1.36), (0, 0.72), RUBBLE, top)
    for z in (0.18, 0.42, 0.66):
        s.box((1.42, 1.5), (-0.5, 0.5), (z, z + 0.1), GREY_WOOD)
    with s.placed(0.45, -0.35, 0, 35):
        pig(s)


def pig(s: Scene, colour: RGB = (226, 172, 156)) -> None:
    """A pig rooting about."""
    hide = Paint(colour)
    sections = []
    for u, z, wide, high in (
        (-0.52, 0.45, 0.1, 0.12),
        (-0.42, 0.44, 0.2, 0.22),
        (-0.05, 0.43, 0.24, 0.25),
        (0.28, 0.44, 0.2, 0.22),
        (0.44, 0.40, 0.14, 0.15),
        (0.6, 0.34, 0.08, 0.08),
    ):
        turns = [math.tau * (k + 0.5) / 10 for k in range(10)]
        sections.append([(u, wide * math.cos(a), z + high * math.sin(a)) for a in turns])
    with s.thin():
        loft(s, sections, hide, (hide, hide.toned(0.8)))
        for u, v in itertools.product((-0.34, 0.24), (-0.12, 0.12)):
            limb(s, ((u, v, 0.28), (u, v, 0.0)), (0.065, 0.045), hide.toned(0.92), 7)
        for side in (-1, 1):
            panel(
                s,
                [(0.4, side * 0.1, 0.52), (0.5, side * 0.16, 0.5), (0.42, side * 0.12, 0.64)],
                hide.toned(0.86),
                (1, 0, 0.4),
            )


def kennel(s: Scene, look: int = 0) -> None:
    """A dog's kennel."""
    s.box((-0.5, 0.5), (-0.38, 0.38), (0, 0.6), BOARDING)
    s.gable((-0.5, 0.5), (-0.38, 0.38), (0.6, 0.98), PANTILES, BOARDING, 0.1, 0.1, 0.05)
    arch = [
        (0.505, -0.2, 0.02),
        (0.505, 0.2, 0.02),
        (0.505, 0.2, 0.38),
        (0.505, 0.0, 0.56),
        (0.505, -0.2, 0.38),
    ]
    s.face(arch, DARK, (1, 0, 0))


# Sheds, firewood and hay.


def shed(s: Scene, look: int = 0) -> None:
    """A garden shed of boards with a door and a small window."""
    paint, roof = ((TARRED, PANTILES), (BOARDING, SHINGLES), (GREEN_BOARDS, SHINGLES))[look % 3]
    half_u, half_v, eaves, top = 1.15, 1.55, 1.85, 2.65
    s.box((-half_u, half_u), (-half_v, half_v), (0, eaves), paint)
    with s.placed(turn=90):
        s.gable((-half_v, half_v), (-half_u, half_u), (eaves, top), roof, paint, 0.22, 0.18, 0.08)
    out = half_u + 0.012
    s.box((half_u, out), (-1.15, -0.3), (0.05, 1.7), GREY_WOOD.toned(0.92))
    for z in (0.35, 1.35):
        s.box((out, out + 0.02), (-1.12, -0.33), (z, z + 0.1), OAK)
    s.box((half_u, out), (0.25, 1.05), (0.85, 1.5), WHITE)
    for v0, v1 in ((0.31, 0.62), (0.68, 0.99)):
        s.box((out, out + 0.01), (v0, v1), (0.92, 1.43), Paint((82, 100, 112)))
    for v in (1.28, 1.42):
        s.bar((half_u + 0.35, v, 0.0), (half_u + 0.05, v - 0.04, 1.5), 0.035, OAK)
    s.bar((half_u + 0.14, 1.28, 1.25), (half_u + 0.08, 1.5, 1.5), 0.05, IRON)


def privy(s: Scene, look: int = 0) -> None:
    """A privy, narrow and tall, a heart cut in its door."""
    paint = (BOARDING, GREEN_BOARDS, Paint((188, 180, 160), Stuff.BOARDS, 0.17))[look % 3]
    s.box((-0.62, 0.62), (-0.6, 0.6), (0, 2.0), paint)
    roof = [(0.82, -0.78, 1.96), (0.82, 0.78, 1.96), (-0.8, 0.78, 2.4), (-0.8, -0.78, 2.4)]
    s.face(roof, SHINGLES, (0.27, 0, 1))
    s.face([(u, v, z - 0.06) for u, v, z in roof], SHINGLES.toned(0.5), (-0.27, 0, -1))
    s.face(
        [(0.82, -0.78, 1.9), (0.82, 0.78, 1.9), (0.82, 0.78, 1.96), (0.82, -0.78, 1.96)],
        OAK,
        (1, 0, 0),
    )
    for side in (-1, 1):
        s.face(
            [(0.62, side * 0.6, 2.0), (-0.62, side * 0.6, 2.0), (-0.62, side * 0.6, 2.34)],
            paint,
            (0, side, 0),
        )
    s.box((0.62, 0.64), (-0.42, 0.42), (0.06, 1.82), GREY_WOOD)
    heart = [(0.0, 1.32), (0.12, 1.46), (0.07, 1.54), (0.0, 1.49), (-0.07, 1.54), (-0.12, 1.46)]
    for part in (heart[:4], [heart[0], *heart[3:]]):
        s.face([(0.645, v, z) for v, z in part], DARK, (1, 0, 0))
    s.box((0.64, 0.67), (0.3, 0.36), (0.9, 1.0), IRON)


def woodpile(s: Scene, look: int = 0) -> None:
    """Split logs stacked between posts under a little roof, their ends along u."""
    rng = random.Random(15 + look)
    long, deep = 1.7, 0.42
    for v in (-long - 0.1, long + 0.1):
        s.box((-deep - 0.04, -deep + 0.08), (v - 0.05, v + 0.05), (0, 1.75), OAK)
        s.box((deep - 0.08, deep + 0.04), (v - 0.05, v + 0.05), (0, 1.5), OAK)
    s.box((-deep, deep - 0.06), (-long, long), (0.0, 1.24), Paint((98, 72, 50)))
    cut = ((222, 186, 132), (206, 164, 110), (232, 200, 150), (190, 146, 98))
    for row in range(7):
        for k in range(17):
            v = -long + 0.11 + 0.2 * k + (0.1 if row % 2 else 0)
            if v > long:
                continue
            z, r = 0.1 + 0.175 * row, rng.uniform(0.078, 0.1)
            face = Paint(rng.choice(cut))
            turn = rng.uniform(0, 1)
            sides = rng.choice((5, 6, 7))
            rim = [
                (math.cos(math.tau * (n + turn) / sides), math.sin(math.tau * (n + turn) / sides))
                for n in range(sides)
            ]
            out = deep + rng.uniform(-0.03, 0.04)
            front = [(out, v + r * c, z + r * h) for c, h in rim]
            s.face(front, face, (1, 0, 0))
            loft(s, [[(deep - 0.12, y, w) for _, y, w in front], front], Paint((112, 84, 60)))
    roof = [
        (-0.7, -long - 0.3, 1.86),
        (0.72, -long - 0.3, 1.5),
        (0.72, long + 0.3, 1.5),
        (-0.7, long + 0.3, 1.86),
    ]
    s.face(roof, SHINGLES, (0.25, 0, 1), (0, 1, 0))
    s.face([(u, v, z - 0.06) for u, v, z in roof], SHINGLES.toned(0.5), (-0.25, 0, -1))
    edge = [
        (0.72, -long - 0.3, 1.44),
        (0.72, long + 0.3, 1.44),
        (0.72, long + 0.3, 1.5),
        (0.72, -long - 0.3, 1.5),
    ]
    s.face(edge, OAK, (1, 0, 0))


def chopping_block(s: Scene, look: int = 0) -> None:
    """A block with an axe in it and split logs lying round."""
    rng = random.Random(31 + look)
    bark, cut = Paint((104, 78, 56)), Paint((220, 184, 132))
    s.lathe([(0, 0.3), (0.5, 0.27)], bark, cut, sides=11)
    s.bar((0.02, 0.0, 0.5), (-0.28, 0.1, 1.05), 0.04, Paint((196, 156, 104)))
    s.bar((0.12, -0.02, 0.5), (-0.04, 0.02, 0.6), 0.05, Paint((150, 154, 160)), 0.16)
    for _ in range(9):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.5, 1.2)
        with s.placed(far * math.cos(a), far * math.sin(a), 0.07, rng.uniform(0, 180)):
            s.box(
                (-0.2, 0.2),
                (-0.07, 0.07),
                (-0.07, 0.06),
                bark,
                cut.toned(rng.uniform(0.85, 1.05)),
                cut,
            )


def haystack(s: Scene, look: int = 0) -> None:
    """A round haystack on its pole, a fork leaning against it."""
    s.bar((0, 0, 0), (0, 0, 3.35), 0.09, OAK)
    profile = [(0.0, 1.25), (0.5, 1.42), (1.2, 1.4), (1.9, 1.05), (2.6, 0.5), (3.0, 0.14)]
    levels = [(z, 0.0, r, r) for z, r in profile]
    oval(s, levels, HAY, 16, (None, HAY))
    with s.lying():
        s.face(ring((0, 0, 0.015), (1.9, 1.9), 14), HAY.toned(0.9), (0, 0, 1))
    fork = Paint((190, 152, 102))
    s.bar((1.85, 0.5, 0.0), (1.2, 0.35, 1.7), 0.045, fork)
    for k in (-1, 0, 1):
        s.bar((1.2, 0.35 + 0.02 * k, 1.7), (1.04, 0.33 + 0.09 * k, 2.08), 0.025, IRON)


# Washing.

CLOTHES: tuple[RGB, ...] = (
    (240, 236, 226),
    (214, 96, 84),
    (120, 150, 190),
    (236, 210, 150),
    (150, 178, 140),
)


def washing(s: Scene, look: int = 0) -> None:
    """Washing on a line between two posts along v, held up by a prop: sheets, shirts, trousers
    and stockings."""
    rng = random.Random(60 + look)
    half, high = 2.7, 1.95
    for v in (-half, half):
        s.box((-0.05, 0.05), (v - 0.05, v + 0.05), (0, high + 0.08), GREY_WOOD)
        s.bar((-0.3, v, high), (0.3, v, high), 0.06, GREY_WOOD)
    line = Paint((214, 206, 186))

    def sag(v: float) -> float:
        return high - 0.14 * (1 - (v / half) ** 2)

    for u in (-0.24, 0.24):
        points = [(u, half * (k / 8 - 1), sag(half * (k / 8 - 1))) for k in range(17)]
        with s.thin():
            for a, b in itertools.pairwise(points):
                s.rope(a, b, 0.025, line)
    for u, kinds in (
        (0.24, ("sheet", "shirt", "socks", "shirt")),
        (-0.24, ("trousers", "sheet", "cloth")),
    ):
        v = -half + 0.35
        order = list(kinds)
        rng.shuffle(order)
        for kind in order:
            wide = {"sheet": 1.45, "shirt": 0.72, "socks": 0.6, "trousers": 0.62, "cloth": 0.9}[
                kind
            ]
            if v + wide > half - 0.2:
                break
            _hung(s, rng, kind, (u, v, sag(v + wide / 2)), wide)
            v += wide + rng.uniform(0.14, 0.3)


def _hung(s: Scene, rng: random.Random, kind: str, at: Vec, wide: float) -> None:
    """One piece of washing hanging from the line from `at` on along v, blown a little."""
    u, v, z = at
    white = rng.random() < (0.62 if kind == "sheet" else 0.35)
    cloth = Paint(CLOTHES[0] if white else rng.choice(CLOTHES[1:]))
    if kind in ("sheet", "cloth"):
        long, folds = (1.45 if kind == "sheet" else 0.85), 7
        rows = []
        for share in (0.0, 0.5, 1.0):
            rows.append(
                [
                    (
                        u + share * (0.1 + 0.06 * math.sin(1.9 * k + wide)),
                        v + wide * k / folds,
                        z - long * share,
                    )
                    for k in range(folds + 1)
                ]
            )
        for upper, lower in itertools.pairwise(rows):
            for k in range(folds):
                tone = cloth.toned(0.94 + 0.08 * (k % 2))
                sheet(s, [upper[k], upper[k + 1], lower[k + 1], lower[k]], tone)
        return
    if kind == "shirt":
        body = [
            (u, v + 0.14, z),
            (u, v + wide - 0.14, z),
            (u + 0.08, v + wide - 0.1, z - 0.78),
            (u + 0.08, v + 0.1, z - 0.78),
        ]
        sheet(s, body, cloth)
        for side, edge in ((-1, v + 0.14), (1, v + wide - 0.14)):
            arm = [
                (u, edge, z),
                (u + 0.03, edge + side * 0.14, z - 0.08),
                (u + 0.1, edge + side * 0.12, z - 0.6),
                (u + 0.08, edge, z - 0.52),
            ]
            sheet(s, arm, cloth.toned(0.93))
        return
    if kind == "trousers":
        blue = Paint(rng.choice(((84, 100, 128), (112, 92, 72), (92, 92, 96))))
        for side in (0, 1):
            a = v + 0.06 + side * 0.26
            leg = [
                (u, a, z),
                (u, a + 0.25, z),
                (u + 0.09, a + 0.22 + 0.04 * side, z - 1.0),
                (u + 0.09, a + 0.03 + 0.04 * side, z - 1.0),
            ]
            sheet(s, leg, blue.toned(1.0 - 0.08 * side))
        return
    for k in range(4):
        a = v + 0.06 + 0.14 * k
        sock = Paint(rng.choice(((196, 70, 60), (240, 236, 226), (90, 100, 120))))
        sheet(
            s,
            [(u, a, z), (u, a + 0.09, z), (u + 0.03, a + 0.09, z - 0.42), (u + 0.03, a, z - 0.42)],
            sock,
        )


def wash_basket(s: Scene, look: int = 0) -> None:
    """A wicker basket heaped with wet linen."""
    wicker = Paint((190, 150, 94), Stuff.PLANKS, 0.07)
    oval(s, [(0, 0, 0.24, 0.34), (0.26, 0, 0.3, 0.42)], wicker, 12, (None, wicker))
    for u, v, size, tone in (
        (-0.06, -0.12, 0.2, 1.0),
        (0.08, 0.1, 0.19, 0.94),
        (-0.02, 0.2, 0.15, 1.02),
    ):
        egg(s, (u, v, 0.3), (size, size * 1.1, size * 0.7), Paint(LINEN).toned(tone), 8, 4)


# Tools and what is left lying.


def barrow(s: Scene, look: int = 0) -> None:
    """A wheelbarrow set down with a load: earth, leaves, pumpkins or logs."""
    wood = Paint(((112, 140, 108), (168, 88, 66), (160, 130, 94))[look % 3], Stuff.TIMBER)
    floor, rim = 0.34, 0.62
    low = [(-0.36, -0.22), (0.4, -0.18), (0.4, 0.18), (-0.36, 0.22)]
    high = [(-0.5, -0.34), (0.56, -0.28), (0.56, 0.28), (-0.5, 0.34)]
    for k in range(4):
        n = (k + 1) % 4
        corners = [(*low[k], floor), (*low[n], floor), (*high[n], rim), (*high[k], rim)]
        sheet(s, corners, wood)
    for v in (-0.2, 0.2):
        s.bar((-1.15, v * 1.35, 0.5), (0.8, v * 0.45, 0.27), 0.05, wood.toned(0.85))
        s.bar((-0.34, v * 1.2, 0.36), (-0.42, v * 1.3, 0.0), 0.05, wood.toned(0.8))
    spoked(s, (0.82, 0.03, 0.22), 0.22, wood.toned(0.9), 6, rim=0.04, wide=0.05, dish=0.0)
    rng = random.Random(look)
    if look % 3 == 0:
        oval(
            s,
            [(0.5, 0.02, 0.46, 0.27), (0.66, 0.02, 0.34, 0.2), (0.76, 0.0, 0.12, 0.08)],
            SOIL,
            10,
            (None, SOIL),
        )
    elif look % 3 == 1:
        for k in range(6):
            at = (-0.28 + 0.17 * k, 0.12 * (1 if k % 2 else -1), 0.62 + 0.05 * (k % 3))
            egg(s, at, (0.15, 0.15, 0.11), Paint((226, 128, 44)).toned(rng.uniform(0.9, 1.1)), 9, 4)
    else:
        for _ in range(14):
            at = (rng.uniform(-0.36, 0.42), rng.uniform(-0.2, 0.2), rng.uniform(0.56, 0.74))
            ball(s, *at, 0.12, Paint((122, 148, 72)).toned(rng.uniform(0.8, 1.2)), 6)


def scarecrow(s: Scene, look: int = 0) -> None:
    """A scarecrow in an old coat and hat, its arms straight out, a crow on one of them."""
    coat = Paint(((104, 92, 112), (130, 92, 62), (84, 104, 88))[look % 3])
    s.bar((0, 0, 0), (0, 0, 1.75), 0.06, GREY_WOOD)
    s.bar((0, -0.82, 1.4), (0, 0.82, 1.4), 0.05, GREY_WOOD)
    oval(
        s,
        [(0.62, 0, 0.2, 0.27), (1.0, 0, 0.15, 0.21), (1.45, 0, 0.1, 0.2)],
        coat,
        10,
        (coat.toned(0.6), coat),
    )
    for side in (-1, 1):
        limb(
            s,
            ((0, side * 0.16, 1.4), (0, side * 0.66, 1.36)),
            (0.09, 0.1),
            coat.toned(0.92),
            7,
            True,
        )
        for k in range(4):
            s.bar(
                (0, side * 0.66, 1.38),
                (0.05 * (k - 1.5), side * 0.86, 1.28 + 0.05 * (k % 2)),
                0.02,
                STRAW,
            )
    egg(s, (0.01, 0, 1.64), (0.13, 0.12, 0.15), Paint((222, 194, 138)), 9, 6)
    felt = Paint((92, 74, 58))
    s.lathe([(1.72, 0.25), (1.735, 0.25)], felt, felt, sides=11)
    s.lathe([(1.735, 0.14), (1.9, 0.1)], felt, felt, sides=11)
    crow = Paint((40, 40, 48))
    egg(s, (0.0, 0.66, 1.52), (0.14, 0.06, 0.075), crow, 8, 5)
    egg(s, (0.13, 0.66, 1.59), (0.05, 0.04, 0.045), crow, 7, 4)


def cold_frame(s: Scene, look: int = 0) -> None:
    """A low glazed frame against the frost, one light propped open over seedlings."""
    half = 1.25
    s.box((-0.5, 0.5), (-half, half), (0, 0.28), BRICK, SOIL)
    for k in range(3):
        v0 = -half + 0.84 * k
        if k == 1:
            with s.placed(-0.5, v0, 0.3, 0, lean=-34):
                _light(s, 0.82)
            for n in range(8):
                ball(
                    s,
                    -0.3 + 0.2 * (n % 4),
                    v0 + 0.22 + 0.36 * (n // 4),
                    0.32,
                    0.075,
                    Paint((132, 176, 84)),
                    6,
                )
        else:
            with s.placed(-0.5, v0, 0.42, 0, lean=-7):
                _light(s, 0.82)


def _light(s: Scene, wide: float) -> None:
    glass = Paint((178, 206, 210))
    s.box((0, 1.02), (0, wide), (0, 0.04), WHITE)
    for n in range(2):
        v0 = 0.06 + n * (wide / 2 - 0.02)
        panes = [(0.06, v0), (0.96, v0), (0.96, v0 + wide / 2 - 0.1), (0.06, v0 + wide / 2 - 0.1)]
        s.face([(u, v, 0.045) for u, v in panes], glass, (0, 0, 1))


def ladder(s: Scene, look: int = 0) -> None:
    """A picking ladder leaning back against the tree behind it, its foot along u, with a basket
    of fruit under it."""
    wood = Paint((198, 160, 108))
    foot, top = (0.0, 0.0), (-1.15, 3.1)
    for side in (-1, 1):
        s.bar((foot[0], side * 0.26, 0), (top[0], side * 0.17, top[1]), 0.06, wood)
    for k in range(9):
        t = (k + 0.7) / 9.4
        u, z, v = top[0] * t, top[1] * t, 0.26 - 0.09 * t
        s.bar((u, -v, z), (u, v, z), 0.045, wood)
    with s.placed(0.35, 0.62, 0):
        fruit_basket(s, look)


FRUIT: tuple[RGB, ...] = ((200, 44, 36), (226, 186, 70), (112, 52, 92), (164, 176, 70))


def fruit_basket(s: Scene, look: int = 0) -> None:
    """A round basket full of apples, pears or plums."""
    wicker = Paint((190, 150, 94), Stuff.PLANKS, 0.07)
    s.lathe([(0, 0.2), (0.26, 0.27)], wicker, sides=11)
    skin = Paint(FRUIT[look % len(FRUIT)])
    rng = random.Random(look)
    for k in range(19):
        a, far = 2.4 * k, 0.052 * math.sqrt(k) + 0.01
        at = (far * math.cos(a), far * math.sin(a), 0.33 - 0.5 * far)
        ball(s, *at, 0.062, skin.toned(rng.uniform(0.85, 1.15)), 6)


def sundial(s: Scene, look: int = 0) -> None:
    """A sundial on a stone baluster, or a bath for birds."""
    stone = Paint((204, 196, 178))
    profile = [
        (0, 0.26),
        (0.1, 0.26),
        (0.14, 0.17),
        (0.36, 0.1),
        (0.62, 0.15),
        (0.82, 0.1),
        (0.88, 0.2),
    ]
    s.lathe(profile, stone, stone, sides=12)
    if look % 2:
        s.lathe([(0.88, 0.16), (1.02, 0.36)], stone, Paint((112, 146, 160)), sides=14)
        return
    s.lathe([(0.88, 0.24), (0.94, 0.24)], stone, Paint((120, 150, 126)), sides=12)
    s.face([(-0.12, 0, 0.95), (0.16, 0, 0.95), (0.16, 0, 1.12)], Paint((196, 168, 92)))


def arch(s: Scene, look: int = 0) -> None:
    """A rose arch over a path running along u."""
    rng = random.Random(88 + look)
    bloom = Paint(((226, 92, 112), (240, 232, 220), (206, 48, 60))[look % 3])
    half, high = 0.85, 1.75
    bow = [(half * math.cos(a), high + 0.62 * math.sin(a)) for a in _half_turn(8)]
    way = [(half, 0.0), *bow, (-half, 0.0)]
    for u in (-0.32, 0.32):
        for (v0, z0), (v1, z1) in itertools.pairwise(way):
            s.bar((u, v0, z0), (u, v1, z1), 0.055, WHITE)
    for k in range(5):
        for v in (-half, half):
            s.bar((-0.32, v, 0.3 + 0.34 * k), (0.32, v, 0.3 + 0.34 * k), 0.035, WHITE)
    green = Paint((84, 122, 60))
    reach = [(v, z) for v, z in way]
    for _ in range(78):
        (v0, z0), (v1, z1) = rng.choice(list(itertools.pairwise(reach)))
        t = rng.random()
        v, z = v0 + (v1 - v0) * t, z0 + (z1 - z0) * t
        if z < 0.2 + 0.5 * rng.random():
            continue
        at = (rng.uniform(-0.38, 0.38), v + rng.uniform(-0.09, 0.09), z + rng.uniform(-0.05, 0.1))
        ball(s, *at, rng.uniform(0.11, 0.17), green.toned(rng.uniform(0.8, 1.2)), 6)
        if rng.random() < 0.6:
            side = 0.1 if at[0] > 0 else -0.1
            ball(
                s, at[0] + side, at[1], at[2] + 0.06, 0.075, bloom.toned(rng.uniform(0.92, 1.08)), 6
            )


def swing(s: Scene, look: int = 0) -> None:
    """A swing hanging from a frame of poles, its seat along v, with a child on it."""
    from railroads.ui.pixel.art import garden_folk

    for v in (-1.0, 1.0):
        for u in (-0.75, 0.75):
            s.bar((u, v, 0), (0, v * 0.86, 2.6), 0.09, OAK)
    s.bar((0, -1.05, 2.58), (0, 1.05, 2.58), 0.1, OAK)
    u, z = 0.62, 0.62
    for v in (-0.26, 0.26):
        s.bar((0, v, 2.55), (u, v, z), 0.03, Paint((190, 168, 122)))
    s.box((u - 0.13, u + 0.13), (-0.32, 0.32), (z - 0.04, z), GREY_WOOD)
    with s.placed(u, 0, z, 0, lean=10):
        garden_folk.on_a_swing(s, look)


EARTH = Paint((158, 134, 98), Stuff.YARD, 0.9)


def path(s: Scene, look: int = 0) -> None:
    """A path of trodden earth along u, ten metres of it, broken up by the grass at its edges."""
    _worn(s, (5.6, 1.25))


def trodden(s: Scene, look: int = 0) -> None:
    """Ground trodden bare."""
    _worn(
        s,
        ((2.6, 2.2), (3.6, 2.8))[look % 2],
        EARTH if look % 2 else Paint(EARTH.colour, Stuff.YARD, 1.6),
    )


def _worn(s: Scene, reach: Flat, paint: Paint = EARTH) -> None:
    a, b = reach
    with s.lying():
        s.face([(-a, -b, 0.01), (a, -b, 0.01), (a, b, 0.01), (-a, b, 0.01)], paint, (0, 0, 1))
