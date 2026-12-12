"""What grows in the gardens of villages and towns as lit models in metres
(railroads.ui.pixel.art.lit_scene): beds of vegetables in straight rows, each plant its own, beans
climbing their poles, and the flowers along a fence.

A bed lies along v round its own middle, u running across its rows, at its true size."""

import math
import random
from collections.abc import Callable

from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import egg, limb, oval, panel

# How long a bed of vegetables is, how wide, and how high its soil is heaped.
BED = (6.6, 1.7, 0.13)
SOIL = Paint((96, 72, 52), Stuff.EARTH)
POLE = Paint((186, 150, 104))
STRAW_MULCH = Paint((214, 186, 120), Stuff.HAY)

type Plant = Callable[[Scene, random.Random], None]


def _leaf(s: Scene, foot: Vec, turn: float, reach: float, rise: float, wide: float, paint: Paint):
    """A leaf from `foot` out `reach` metres the way `turn` says, its tip `rise` metres higher."""
    c, n = math.cos(turn), math.sin(turn)
    u, v, z = foot
    middle = (u + c * reach * 0.55, v + n * reach * 0.55, z + rise * 0.8)
    tip = (u + c * reach, v + n * reach, z + rise)
    left = (middle[0] - n * wide, middle[1] + c * wide, middle[2])
    right = (middle[0] + n * wide, middle[1] - c * wide, middle[2])
    panel(s, [foot, left, tip, right], paint, (0, 0, 1))


def _rosette(
    s: Scene,
    rng: random.Random,
    leaves: int,
    reach: float,
    rise: float,
    paint: Paint,
    wide: float = 0.5,
) -> None:
    start = rng.uniform(0, math.tau)
    for k in range(leaves):
        turn = start + math.tau * k / leaves
        tone = paint.toned(rng.uniform(0.88, 1.1))
        _leaf(s, (0, 0, 0.03), turn, reach, rise * rng.uniform(0.7, 1.1), reach * wide, tone)


def _cabbage(s: Scene, rng: random.Random) -> None:
    grown = rng.uniform(0.86, 1.1)
    with s.placed(scale=grown):
        _rosette(s, rng, 6, 0.34, 0.13, Paint((98, 138, 106)), 0.62)
        _rosette(s, rng, 5, 0.23, 0.2, Paint((136, 170, 122)), 0.7)
        ball(s, 0, 0, 0.17, 0.145, Paint((178, 204, 146)), 8)


def _red_cabbage(s: Scene, rng: random.Random) -> None:
    with s.placed(scale=rng.uniform(0.86, 1.1)):
        _rosette(s, rng, 6, 0.33, 0.13, Paint((104, 110, 122)), 0.62)
        ball(s, 0, 0, 0.17, 0.15, Paint((134, 82, 116)), 8)


def _lettuce(s: Scene, rng: random.Random) -> None:
    leaf = rng.choice(((158, 192, 84), (158, 192, 84), (142, 180, 76)))
    _rosette(s, rng, 7, 0.24, 0.15, Paint(leaf), 0.6)
    ball(s, 0, 0, 0.11, 0.1, Paint((192, 214, 122)), 7)


def _feathers(s: Scene, rng: random.Random, colour: RGB, high: float, blades: int = 6) -> None:
    """A tuft of thin leaves, such as a carrot's."""
    paint = Paint(colour)
    start = rng.uniform(0, math.tau)
    for k in range(blades):
        turn = start + math.tau * k / blades
        out = high * rng.uniform(0.35, 0.62)
        _leaf(s, (0, 0, 0), turn, out, high * rng.uniform(0.75, 1.0), 0.06, paint.toned(0.9))
    _leaf(s, (0, 0, 0), start, 0.05, high * 1.05, 0.07, paint.toned(1.12))


def _carrot(s: Scene, rng: random.Random) -> None:
    ball(s, 0, 0, 0.03, 0.06, Paint((226, 122, 50)), 6)
    _feathers(s, rng, (112, 160, 64), 0.36)


def _beetroot(s: Scene, rng: random.Random) -> None:
    ball(s, 0, 0, 0.05, 0.09, Paint((124, 40, 66)), 6)
    _feathers(s, rng, (96, 122, 62), 0.34, 5)
    _leaf(s, (0, 0, 0), rng.uniform(0, 6), 0.1, 0.36, 0.05, Paint((150, 56, 72)))


def _onion(s: Scene, rng: random.Random) -> None:
    ball(s, 0, 0, 0.05, 0.08, Paint((216, 170, 100)), 6)
    for _ in range(4):
        tip = (rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(0.32, 0.46))
        s.bar((0, 0, 0.05), tip, 0.035, Paint((122, 164, 112)))


def _leek(s: Scene, rng: random.Random) -> None:
    s.bar((0, 0, 0), (0, 0, 0.22), 0.07, Paint((226, 230, 206)))
    for k in range(6):
        side = 1 if k % 2 else -1
        _leaf(
            s,
            (0, 0, 0.12 + 0.02 * k),
            (math.pi / 2) * side + rng.uniform(-0.3, 0.3),
            rng.uniform(0.2, 0.3),
            rng.uniform(0.18, 0.4),
            0.05,
            Paint((92, 134, 116)).toned(rng.uniform(0.9, 1.15)),
        )


def _potato(s: Scene, rng: random.Random) -> None:
    green = Paint((74, 110, 58))
    for k in range(5):
        a = math.tau * k / 5 + rng.uniform(-0.3, 0.3)
        tone = green.toned(rng.uniform(0.86, 1.14))
        ball(s, 0.13 * math.cos(a), 0.13 * math.sin(a), 0.16 + 0.03 * (k % 2), 0.13, tone, 7)
    ball(s, 0, 0, 0.29, 0.12, green.toned(1.16), 7)
    for _ in range(3):
        u, v = rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14)
        ball(s, u, v, 0.4, 0.045, Paint((240, 232, 240)), 5)


def _strawberry(s: Scene, rng: random.Random) -> None:
    _rosette(s, rng, 6, 0.21, 0.14, Paint((84, 130, 60)), 0.62)
    _rosette(s, rng, 4, 0.12, 0.19, Paint((108, 152, 74)), 0.7)
    for _ in range(3):
        a = rng.uniform(0, math.tau)
        ball(s, 0.22 * math.cos(a), 0.22 * math.sin(a), 0.07, 0.05, Paint((206, 40, 38)), 6)


def _pumpkin(s: Scene, rng: random.Random) -> None:
    for _ in range(6):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.25, 0.5)
        foot = (far * 0.6 * math.cos(a), far * 0.6 * math.sin(a), 0.05)
        tone = Paint((90, 130, 64)).toned(rng.uniform(0.85, 1.12))
        _leaf(s, foot, a, 0.34, rng.uniform(0.18, 0.3), 0.2, tone)
    size = rng.uniform(0.25, 0.33)
    skin = Paint(rng.choice(((226, 128, 44), (232, 142, 52), (214, 112, 40))))

    def ribbed(_i: int, j: int, _way: Vec) -> Paint:
        return skin.toned(0.9 if j % 2 else 1.06)

    egg(s, (0.06, 0.04, size * 0.72), (size, size, size * 0.74), ribbed, 14, 6)
    s.bar((0.06, 0.04, size * 1.36), (0.1, 0.07, size * 1.6), 0.05, Paint((108, 122, 62)))


def _tomato(s: Scene, rng: random.Random) -> None:
    s.bar((0, 0, 0), (0, 0, 1.15), 0.035, POLE)
    green = Paint((82, 122, 58))
    for k in range(6):
        a, z = 2.4 * k, 0.2 + 0.15 * k
        tone = green.toned(rng.uniform(0.86, 1.14))
        ball(s, 0.1 * math.cos(a), 0.1 * math.sin(a), z, 0.14 - 0.008 * k, tone, 7)
    for _ in range(5):
        a, z = rng.uniform(0, math.tau), rng.uniform(0.2, 0.85)
        ball(s, 0.18 * math.cos(a), 0.18 * math.sin(a), z, 0.055, Paint((212, 48, 36)), 6)


def _beans(s: Scene, rng: random.Random) -> None:
    """Runner beans on two rows of poles leaning together over a ridge pole."""
    half = BED[0] / 2 - 0.35
    high = 2.15
    with s.thin():
        s.bar((0, -half - 0.1, high - 0.12), (0, half + 0.1, high - 0.12), 0.05, POLE)
        count = 9
        for k in range(count):
            v = -half + 2 * half * k / (count - 1)
            for side in (-1, 1):
                foot, top = (0.52 * side, v, 0.0), (-0.07 * side, v, high + 0.12)
                s.bar(foot, top, 0.045, POLE.toned(rng.uniform(0.9, 1.1)))
                reach = rng.uniform(0.82, 1.0)
                for n in range(9):
                    t = (n + 0.5) / 9
                    if t > reach:
                        break
                    u = foot[0] + (top[0] - foot[0]) * t
                    tone = Paint((86, 132, 60)).toned(rng.uniform(0.82, 1.18))
                    size = 0.15 * (1.1 - 0.35 * t)
                    at = (u + rng.uniform(-0.05, 0.05), v + rng.uniform(-0.09, 0.09), high * t)
                    ball(s, *at, size, tone, 6)
                    if rng.random() < 0.32:
                        red = Paint(rng.choice(((216, 62, 44), (216, 62, 44), (240, 222, 210))))
                        ball(s, at[0] + 0.1 * side, at[1], at[2] + 0.05, 0.05, red, 5)


# What grows in the beds: the plants of each of its rows, how many rows there are and how far
# apart its plants stand, and whether its soil is strewn with straw.
ROWS: dict[str, tuple[tuple[Plant, ...], float, bool]] = {
    "cabbages": ((_cabbage, _cabbage), 0.74, False),
    "red_cabbages": ((_red_cabbage, _cabbage), 0.74, False),
    "lettuces": ((_lettuce, _lettuce, _lettuce), 0.5, False),
    "carrots": ((_carrot, _carrot, _beetroot, _beetroot), 0.4, False),
    "onions": ((_onion, _onion, _carrot, _carrot), 0.4, False),
    "leeks": ((_leek, _leek, _leek), 0.36, False),
    "potatoes": ((_potato, _potato), 0.56, False),
    "strawberries": ((_strawberry, _strawberry, _strawberry), 0.5, True),
    "pumpkins": ((_pumpkin,), 0.98, False),
    "tomatoes": ((_tomato, _tomato), 0.66, False),
}
BEDS = (*ROWS, "beans")


def bed(s: Scene, look: int = 0) -> None:
    """A bed of one of BEDS, its soil heaped between the paths."""
    crop = BEDS[look % len(BEDS)]
    rng = random.Random(41 + 17 * look)
    long, wide, high = BED
    _soil(s, long, wide, high)
    if crop == "beans":
        _beans(s, rng)
        return
    rows, apart, strewn = ROWS[crop]
    if strewn:
        mulch = [(-wide / 2 + 0.2, -long / 2 + 0.2), (wide / 2 - 0.2, -long / 2 + 0.2)]
        corners = [*mulch, (wide / 2 - 0.2, long / 2 - 0.2), (-wide / 2 + 0.2, long / 2 - 0.2)]
        s.face([(u, v, high + 0.012) for u, v in corners], STRAW_MULCH, (0, 0, 1))
    count = int((long - 0.5) / apart) + 1
    with s.thin():
        for row, plant in enumerate(rows):
            u = (row - (len(rows) - 1) / 2) * (wide - 0.35) / max(len(rows), 2)
            for k in range(count):
                v = (k - (count - 1) / 2) * apart + rng.uniform(-0.04, 0.04)
                with s.placed(u + rng.uniform(-0.03, 0.03), v, high - 0.02):
                    plant(s, rng)


def _soil(s: Scene, long: float, wide: float, high: float) -> None:
    """Soil heaped into a low bed with sloping sides."""
    a, b, rim = wide / 2, long / 2, 0.16
    foot = [(-a, -b), (a, -b), (a, b), (-a, b)]
    top = [(-a + rim, -b + rim), (a - rim, -b + rim), (a - rim, b - rim), (-a + rim, b - rim)]
    s.face([(u, v, high) for u, v in top], SOIL, (0, 0, 1))
    for k, way in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
        n = (k + 1) % 4
        corners = [(*foot[k], 0.0), (*foot[n], 0.0), (*top[n], high), (*top[k], high)]
        s.face(corners, SOIL.toned(0.94), way)


# Flowers.

PETALS: tuple[RGB, ...] = (
    (222, 84, 96),
    (240, 226, 214),
    (236, 152, 176),
    (204, 48, 62),
    (246, 206, 92),
    (166, 92, 168),
)


def _hollyhock(s: Scene, rng: random.Random) -> None:
    high = rng.uniform(1.6, 2.2)
    bloom = Paint(rng.choice(PETALS[:4]))
    s.bar((0, 0, 0), (0, 0, high), 0.045, Paint((96, 126, 70)))
    _rosette(s, rng, 5, 0.34, 0.16, Paint((92, 128, 66)), 0.6)
    for k in range(8):
        z = high * (0.34 + 0.085 * k)
        a = 2.4 * k
        size = 0.115 - 0.009 * k
        tone = bloom.toned(rng.uniform(0.9, 1.1))
        ball(s, 0.07 * math.cos(a), 0.07 * math.sin(a), z, size, tone, 7)


def sunflower(s: Scene, rng: random.Random) -> None:
    high = rng.uniform(1.7, 2.2)
    s.bar((0, 0, 0), (0, 0, high), 0.05, Paint((104, 136, 70)))
    for k in range(5):
        a = 2.4 * k + rng.uniform(-0.4, 0.4)
        _leaf(s, (0, 0, high * (0.25 + 0.12 * k)), a, 0.34, 0.05, 0.13, Paint((98, 138, 66)))
    with s.placed(0.06, 0, high, rng.uniform(-25, 25), lean=-62):
        rim = [(math.tau * k / 12) for k in range(12)]
        gold, seeds = Paint((240, 188, 48)), Paint((104, 66, 36))
        s.face([(0.24 * math.cos(a), 0.24 * math.sin(a), 0.0) for a in rim], gold, (0, 0, 1))
        s.face([(0.24 * math.cos(a), 0.24 * math.sin(a), 0.0) for a in rim], gold, (0, 0, -1))
        s.lathe([(0.0, 0.12), (0.04, 0.1)], seeds, seeds, sides=10)


def _delphinium(s: Scene, rng: random.Random) -> None:
    high = rng.uniform(1.1, 1.5)
    bloom = Paint(rng.choice(((92, 104, 190), (120, 132, 214), (142, 96, 186))))
    _rosette(s, rng, 5, 0.26, 0.3, Paint((98, 136, 78)), 0.45)
    s.lathe([(0.3, 0.03), (0.45, 0.1), (high * 0.8, 0.075), (high, 0.01)], bloom, sides=7)


def _daisies(s: Scene, rng: random.Random) -> None:
    green = Paint((92, 132, 66))
    ball(s, 0, 0, 0.16, 0.24, green, 8)
    white = Paint(rng.choice(((244, 240, 230), (246, 208, 84), (232, 130, 160))))
    for k in range(9):
        a, far = 2.4 * k, 0.07 * math.sqrt(k)
        u, v = far * math.cos(a), far * math.sin(a)
        ball(s, u, v, 0.4 - far * 0.5 + rng.uniform(-0.03, 0.03), 0.052, white, 5)


def _rose(s: Scene, rng: random.Random) -> None:
    green = Paint((72, 106, 56))
    for k in range(5):
        a = math.tau * k / 5
        tone = green.toned(rng.uniform(0.85, 1.12))
        ball(s, 0.17 * math.cos(a), 0.17 * math.sin(a), 0.34 + 0.1 * (k % 2), 0.2, tone, 7)
    ball(s, 0, 0, 0.62, 0.2, green.toned(1.12), 7)
    bloom = Paint(rng.choice(PETALS[:5]))
    for k in range(9):
        a = 2.4 * k
        z = 0.3 + 0.055 * k
        far = 0.3 - 0.018 * k
        ball(s, far * math.cos(a), far * math.sin(a), z, 0.068, bloom.toned(1.02), 6)


def _lavender(s: Scene, rng: random.Random) -> None:
    for _ in range(14):
        a, far = rng.uniform(0, math.tau), rng.uniform(0.05, 0.3)
        tip = (far * math.cos(a), far * math.sin(a), rng.uniform(0.42, 0.6))
        s.bar(
            (far * 0.3 * math.cos(a), far * 0.3 * math.sin(a), 0), tip, 0.03, Paint((132, 148, 118))
        )
        ball(s, *tip, 0.05, Paint((142, 116, 190)), 5)


BORDERS: tuple[tuple[Plant, ...], ...] = (
    (_hollyhock, _hollyhock, _delphinium),
    (sunflower, sunflower, _daisies),
    (_rose, _lavender, _rose),
    (_delphinium, _daisies, _hollyhock),
)
BORDER = 6.4


def border(s: Scene, look: int = 0) -> None:
    """Flowers along a fence: tall ones behind and low ones before them, facing along u."""
    rng = random.Random(77 + 13 * look)
    tall = BORDERS[look % len(BORDERS)]
    _soil(s, BORDER, 1.1, 0.07)
    with s.thin():
        for k in range(9):
            v = (k - 4) * 0.72 + rng.uniform(-0.1, 0.1)
            with s.placed(-0.24, v, 0.04, rng.uniform(0, 360) if tall[0] is not sunflower else 0):
                tall[rng.randrange(len(tall))](s, rng)
        for k in range(11):
            v = (k - 5) * 0.58 + rng.uniform(-0.08, 0.08)
            with s.placed(0.3, v, 0.03, scale=rng.uniform(0.75, 0.95)):
                (_daisies, _lavender, _daisies)[rng.randrange(3)](s, rng)


def round_bed(s: Scene, look: int = 0) -> None:
    """A round bed of flowers edged with stones, rings of two colours round a tall middle."""
    rng = random.Random(5 + look)
    stone = Paint((190, 184, 168))
    for k in range(18):
        a = math.tau * k / 18
        ball(
            s,
            1.28 * math.cos(a),
            1.28 * math.sin(a),
            0.06,
            0.15,
            stone.toned(rng.uniform(0.9, 1.1)),
            6,
        )
    s.lathe([(0.0, 1.2), (0.16, 1.05)], SOIL, SOIL, sides=18)
    green = Paint((86, 126, 60))
    one, two = (Paint(PETALS[k]) for k in ((0, 1), (4, 3), (5, 1))[look % 3])
    for ring, (far, count, bloom) in enumerate(((0.9, 17, one), (0.55, 11, two), (0.2, 4, one))):
        for k in range(count):
            a = math.tau * (k + ring * 0.5) / count
            u, v, z = far * math.cos(a), far * math.sin(a), 0.2 + 0.07 * ring
            ball(s, u, v, z, 0.16, green.toned(rng.uniform(0.85, 1.1)), 6)
            for _ in range(3):
                du, dv = rng.uniform(-0.11, 0.11), rng.uniform(-0.11, 0.11)
                ball(s, u + du, v + dv, z + 0.15, 0.06, bloom.toned(rng.uniform(0.92, 1.08)), 5)
    with s.thin():
        _rose(s, rng)


def reeds(s: Scene, look: int = 0) -> None:
    """A clump of reeds and bulrushes at the edge of water."""
    rng = random.Random(21 + look)
    with s.thin():
        for k in range(26):
            a, far = rng.uniform(0, math.tau), 0.55 * math.sqrt(rng.random())
            foot = (far * 0.7 * math.cos(a), far * math.sin(a) * 1.2, 0.0)
            high = rng.uniform(0.9, 1.6)
            lean = rng.uniform(0.05, 0.32)
            tip = (foot[0] * 1.3 + lean * math.cos(a), foot[1] * 1.3 + lean * math.sin(a), high)
            green = Paint((128, 152, 82)).toned(rng.uniform(0.8, 1.15))
            s.bar(foot, tip, 0.04, green)
            if k % 5 == 0:
                head = (foot[0], foot[1], high * 1.05)
                s.bar(foot, head, 0.03, green)
                limb(
                    s,
                    ((*head[:2], high * 0.9), (*head[:2], high * 1.12)),
                    (0.06, 0.06),
                    Paint((96, 62, 40)),
                    6,
                    True,
                )


def lily_pads(s: Scene, at: Flat, rng: random.Random) -> None:
    """Water lilies lying on a pond."""
    for _ in range(6):
        u, v = at[0] + rng.uniform(-0.8, 0.8), at[1] + rng.uniform(-0.8, 0.8)
        r = rng.uniform(0.16, 0.26)
        pad = [
            (u + r * math.cos(a), v + r * math.sin(a), 0.02)
            for a in (0.4 + 0.7 * k for k in range(9))
        ]
        s.face(pad, Paint((104, 144, 78)).toned(rng.uniform(0.85, 1.1)), (0, 0, 1))
        if rng.random() < 0.4:
            ball(s, u, v, 0.07, 0.08, Paint((246, 232, 236)), 6)


def hedge_ball(s: Scene, size: float, paint: Paint) -> None:
    """A bush clipped round."""
    oval(
        s,
        [
            (0.0, 0, size * 0.5, size * 0.5),
            (size * 0.7, 0, size, size),
            (size * 1.5, 0, size * 0.75, size * 0.75),
            (size * 1.8, 0, size * 0.2, size * 0.2),
        ],
        paint,
        12,
        (None, paint),
    )
