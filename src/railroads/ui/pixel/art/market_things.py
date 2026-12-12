"""What stands on market squares as lit models in metres (railroads.ui.pixel.art.lit_scene): stalls
under striped awnings with their sellers behind them, each with goods of its own, wares laid out on
the ground, pens of beasts, carts come in from the country, and the old market hall.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random
from collections.abc import Callable
from dataclasses import replace

from railroads.ui.pixel.art.figures import CLASPED, Man, Woman, man, woman
from railroads.ui.pixel.art.garden_things import bucket, pig
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_animals import hen, sheep
from railroads.ui.pixel.art.street_parts import egg, limb, loft, oval, panel, sheet, spoked

OAK = Paint((134, 102, 70), Stuff.TIMBER)
PINE = Paint((190, 154, 108), Stuff.TIMBER)
PLANKS = Paint((174, 138, 94), Stuff.PLANKS, 0.2)
WICKER = Paint((188, 148, 92), Stuff.PLANKS, 0.07)
SACKING = Paint((200, 178, 134))
IRON = Paint((54, 54, 58))
DARK = Paint((46, 40, 36))
STRAW = Paint((214, 184, 112), Stuff.HAY)

type Stripes = tuple[RGB, RGB]
CREAM: RGB = (238, 230, 210)
AWNINGS: tuple[Stripes, ...] = (
    ((190, 62, 54), CREAM),
    ((58, 92, 140), CREAM),
    ((74, 122, 86), CREAM),
    ((222, 160, 70), CREAM),
    ((226, 214, 186), (206, 190, 156)),
    ((128, 70, 104), CREAM),
    ((196, 108, 62), (240, 222, 188)),
)

SELLERS = (
    Woman(
        (118, 96, 132),
        "plain",
        hat="scarf",
        hat_colour=(228, 206, 164),
        apron=(238, 232, 218),
        right=(0.34, 0.0, -0.22),
        left=CLASPED,
    ),
    Man(
        (96, 76, 58),
        (84, 78, 72),
        hat="cap",
        hat_colour=(88, 72, 62),
        apron=(226, 218, 198),
        sleeves=(232, 226, 212),
        right=(0.36, 0.02, -0.20),
        left=CLASPED,
    ),
    Woman(
        (154, 78, 66),
        "plain",
        hat="bonnet",
        hat_colour=(240, 234, 218),
        apron=(226, 216, 190),
        hair="fair",
        right=CLASPED,
        left=(0.36, 0.02, -0.18),
    ),
    Man(
        (72, 88, 104),
        (92, 86, 78),
        hat="straw",
        hat_colour=(222, 196, 134),
        apron=(112, 130, 104),
        sleeves=(214, 204, 182),
        beard=True,
        right=CLASPED,
        left=(0.34, 0.0, -0.22),
    ),
    Woman(
        (84, 112, 94),
        "plain",
        hat="straw",
        hat_colour=(226, 202, 144),
        apron=(240, 234, 220),
        hair="red",
        right=(0.30, 0.06, -0.12),
        left=CLASPED,
    ),
)

# The size of a stall: how far its table reaches either way, how high it stands, and how high its
# cover is along the front and the back.
DEEP, WIDE, TABLE = 0.60, 1.25, 0.76
EAVES, RIDGE = 2.02, 2.42


def _crate(s: Scene, at: Flat, size: Flat, z: float, tilt: float = 0.0) -> None:
    """A shallow crate for fruit, empty."""
    u, v = at
    a, b = size
    with s.placed(u, v, z, 0, lean=-tilt):
        s.box((-a, a), (-b, b), (0, 0.04), PINE)
        for x0, x1, y0, y1 in (
            (-a, a, -b, -b + 0.03),
            (-a, a, b - 0.03, b),
            (-a, -a + 0.03, -b, b),
            (a - 0.03, a, -b, b),
        ):
            s.box((x0, x1), (y0, y1), (0.04, 0.15), PINE.toned(0.95))


type Goods = Callable[[Scene, random.Random], None]


def _heaped(colours: tuple[RGB, ...], size: float = 0.062, flat: float = 1.0) -> Goods:
    """Crates of round things in rows, a colour to a crate."""

    def lay(s: Scene, rng: random.Random) -> None:
        for k in range(5):
            v = -WIDE + 0.27 + 0.49 * k
            for row, u in enumerate((-0.22, 0.2)):
                paint = Paint(colours[(k * 2 + row * 3) % len(colours)])
                _crate(s, (u, v), (0.19, 0.22), TABLE + 0.04 + 0.07 * (1 - row), 12)
                for i, j in itertools.product(range(3), range(4)):
                    spot = (u - 0.12 + 0.12 * i, v - 0.165 + 0.11 * j)
                    high = TABLE + 0.17 + 0.07 * (1 - row) - 0.02 * i + rng.uniform(0, 0.02)
                    tone = paint.toned(rng.uniform(0.86, 1.12))
                    egg(s, (*spot, high), (size, size, size * flat), tone, 6, 4)

    return lay


def _greens(s: Scene, rng: random.Random) -> None:
    """Cabbages, carrots in bunches, leeks and cauliflowers."""
    for k in range(5):
        v = -WIDE + 0.27 + 0.49 * k
        kind = k % 4
        _crate(s, (-0.2, v), (0.2, 0.22), TABLE + 0.1, 12)
        _crate(s, (0.22, v), (0.19, 0.22), TABLE + 0.03, 12)
        for i, j in itertools.product(range(2), range(2)):
            at = (-0.28 + 0.16 * i, v - 0.1 + 0.2 * j, TABLE + 0.27)
            tone = Paint(
                ((150, 182, 116), (120, 152, 104), (196, 204, 178), (134, 84, 116))[(kind + i) % 4]
            )
            egg(s, at, (0.105, 0.105, 0.09), tone.toned(rng.uniform(0.9, 1.08)), 8, 5)
        for j in range(6):
            y = v - 0.17 + 0.068 * j
            if k % 2:
                s.bar((0.34, y, TABLE + 0.15), (0.14, y, TABLE + 0.2), 0.045, Paint((228, 124, 50)))
                s.bar((0.14, y, TABLE + 0.2), (0.05, y, TABLE + 0.24), 0.06, Paint((104, 150, 66)))
            else:
                s.bar(
                    (0.36, y, TABLE + 0.15), (0.2, y, TABLE + 0.19), 0.045, Paint((236, 236, 218))
                )
                s.bar((0.2, y, TABLE + 0.19), (0.04, y, TABLE + 0.24), 0.055, Paint((96, 140, 92)))


BLOOMS: tuple[RGB, ...] = (
    (222, 74, 92),
    (246, 206, 84),
    (238, 232, 226),
    (166, 104, 182),
    (240, 148, 170),
    (232, 120, 54),
)


def _flowers(s: Scene, rng: random.Random) -> None:
    """Cut flowers in tin buckets, the tall ones behind."""
    for row, (u, z) in enumerate(((-0.28, TABLE + 0.16), (0.1, TABLE + 0.02), (0.62, 0.0))):
        for k in range(5):
            v = -WIDE + 0.25 + 0.5 * k
            s.lathe(
                [(z, 0.1), (z + 0.2, 0.13)],
                Paint((158, 166, 170)),
                Paint((70, 96, 60)),
                at=(u, v),
                sides=9,
            )
            bloom = Paint(BLOOMS[(k * 2 + row) % len(BLOOMS)])
            ball(s, u, v, z + 0.28, 0.13, Paint((92, 134, 70)), 7)
            for n in range(11):
                a, far = 2.4 * n, 0.045 * math.sqrt(n + 0.5)
                at = (
                    u + far * math.cos(a),
                    v + far * math.sin(a),
                    z + 0.42 - far * 0.6 + rng.uniform(-0.02, 0.03),
                )
                ball(s, *at, 0.05, bloom.toned(rng.uniform(0.9, 1.1)), 5)


def _bread(s: Scene, rng: random.Random) -> None:
    """Round loaves, long ones and plaited ones on a white cloth."""
    cloth = Paint((240, 236, 224))
    s.box((-DEEP, DEEP), (-WIDE, WIDE), (TABLE, TABLE + 0.02), cloth)
    crust = Paint((196, 132, 72))
    for k in range(6):
        v = -WIDE + 0.24 + 0.4 * k
        for u in (-0.32, -0.08):
            egg(
                s,
                (u, v, TABLE + 0.09),
                (0.12, 0.15, 0.085),
                crust.toned(rng.uniform(0.82, 1.15)),
                9,
                5,
            )
        for n in range(3):
            y = v - 0.12 + 0.12 * n
            limb(
                s,
                ((0.12, y, TABLE + 0.06), (0.28, y, TABLE + 0.08), (0.44, y, TABLE + 0.06)),
                (0.03, 0.05, 0.03),
                crust.toned(rng.uniform(0.9, 1.25)),
                6,
                True,
            )


def _cheese(s: Scene, rng: random.Random) -> None:
    """Wheels of cheese stacked, one of them cut."""
    for k in range(5):
        v = -WIDE + 0.27 + 0.49 * k
        tall = 3 if k % 2 else 2
        rind = Paint(((236, 190, 84), (216, 92, 60), (240, 214, 140))[k % 3])
        for n in range(tall):
            z = TABLE + 0.13 * n
            s.lathe(
                [(z, 0.18), (z + 0.12, 0.18)],
                rind.toned(rng.uniform(0.92, 1.06)),
                rind.toned(1.08),
                at=(-0.24, v),
                sides=12,
            )
        half = [
            (0.22 + 0.17 * math.cos(a), v + 0.17 * math.sin(a))
            for a in (math.pi * n / 7 - math.pi / 2 for n in range(8))
        ]
        s.prism(half, (TABLE, TABLE + 0.13), rind, Paint((246, 224, 150)))


def _fish(s: Scene, rng: random.Random) -> None:
    """Fish laid out in rows on ice, with lobsters."""
    with s.placed(0.02, 0, TABLE + 0.06, 0, lean=-10):
        s.box((-DEEP + 0.02, DEEP), (-WIDE, WIDE), (-0.04, 0.03), Paint((226, 236, 240)))
        for row, u in enumerate((-0.3, 0.0, 0.3)):
            for k in range(9):
                v = -WIDE + 0.17 + 0.27 * k + 0.1 * (row % 2)
                if v > WIDE - 0.1:
                    continue
                silver = Paint(
                    ((168, 186, 198), (204, 208, 206), (206, 136, 112))[(row + k // 3) % 3]
                )
                long = rng.uniform(0.13, 0.17)
                limb(
                    s,
                    ((u - long, v, 0.06), (u, v, 0.075), (u + long * 0.8, v, 0.06)),
                    (0.02, 0.05, 0.03),
                    silver,
                    7,
                    True,
                )
                tail = [
                    (u - long, v, 0.06),
                    (u - long - 0.07, v - 0.05, 0.065),
                    (u - long - 0.07, v + 0.05, 0.065),
                ]
                s.face(tail, silver.toned(0.85), (0, 0, 1))


def _meat(s: Scene, rng: random.Random) -> None:
    """Hams and sausages hanging from a rail over joints on the table."""
    s.bar((-0.1, -WIDE, EAVES - 0.1), (-0.1, WIDE, EAVES - 0.1), 0.05, IRON)
    for k in range(9):
        v = -WIDE + 0.16 + 0.28 * k
        if k % 3 == 1:
            s.rope((-0.1, v, EAVES - 0.1), (-0.1, v, EAVES - 0.28), 0.02, IRON)
            egg(s, (-0.1, v, EAVES - 0.46), (0.1, 0.12, 0.2), Paint((176, 92, 74)), 8, 6)
        else:
            for n in range(5):
                z = EAVES - 0.18 - 0.11 * n
                egg(
                    s,
                    (-0.1 + 0.02 * (n % 2), v, z),
                    (0.04, 0.045, 0.06),
                    Paint((168, 72, 60)).toned(rng.uniform(0.9, 1.1)),
                    6,
                    4,
                )
    for k in range(6):
        v = -WIDE + 0.24 + 0.4 * k
        red = Paint(((188, 78, 72), (204, 112, 98), (164, 62, 58))[k % 3])
        egg(s, (0.16, v, TABLE + 0.08), (0.2, 0.14, 0.085), red, 9, 5)
        egg(s, (0.1, v + 0.04, TABLE + 0.12), (0.1, 0.07, 0.05), Paint((238, 218, 204)), 7, 4)


def _pots(s: Scene, rng: random.Random) -> None:
    """Jugs, bowls and crocks, brown, blue and white."""
    glazes: tuple[RGB, ...] = (
        (168, 98, 62),
        (72, 100, 148),
        (232, 226, 210),
        (112, 134, 100),
        (206, 160, 92),
    )
    for row, (u, z) in enumerate(((-0.34, TABLE + 0.24), (-0.02, TABLE + 0.12), (0.3, TABLE))):
        s.box((u - 0.16, u + 0.16), (-WIDE, WIDE), (TABLE - 0.02, z), PLANKS)
        for k in range(7):
            v = -WIDE + 0.2 + 0.355 * k
            glaze = Paint(glazes[(k + row * 2) % 5])
            shape = (k + row) % 3
            profile = (
                [(z, 0.07), (z + 0.1, 0.13), (z + 0.22, 0.07), (z + 0.28, 0.085)],
                [(z, 0.07), (z + 0.1, 0.14)],
                [(z, 0.09), (z + 0.16, 0.12), (z + 0.2, 0.09)],
            )[shape]
            s.lathe(
                profile,
                glaze,
                DARK if shape else glaze.toned(0.6),
                at=(u, v + rng.uniform(-0.02, 0.02)),
                sides=10,
            )


def _cloth(s: Scene, rng: random.Random) -> None:
    """Bolts of cloth lying, and lengths hanging over the front."""
    colours: tuple[RGB, ...] = (
        (176, 60, 66),
        (64, 92, 142),
        (222, 178, 88),
        (92, 130, 98),
        (150, 104, 152),
        (232, 222, 202),
    )
    for k in range(8):
        v = -WIDE + 0.16 + 0.31 * k
        for n in range(2 + k % 2):
            paint = Paint(colours[(k + n * 2) % 6])
            limb(
                s,
                ((-0.46, v, TABLE + 0.09 + 0.15 * n), (0.2, v, TABLE + 0.09 + 0.15 * n)),
                (0.085, 0.085),
                paint,
                8,
                True,
            )
        hung = Paint(colours[(k * 5 + 1) % 6])
        s.face(
            [
                (DEEP + 0.02, v - 0.14, TABLE + 0.01),
                (DEEP + 0.02, v + 0.14, TABLE + 0.01),
                (DEEP + 0.04, v + 0.14, 0.26),
                (DEEP + 0.04, v - 0.14, 0.26),
            ],
            hung,
            (1, 0, 0),
        )
        s.face(
            [
                (0.22, v - 0.14, TABLE + 0.02),
                (DEEP + 0.02, v - 0.14, TABLE + 0.02),
                (DEEP + 0.02, v + 0.14, TABLE + 0.02),
                (0.22, v + 0.14, TABLE + 0.02),
            ],
            hung,
            (0, 0, 1),
        )


def _baskets(s: Scene, rng: random.Random) -> None:
    """Baskets on the table and hanging from the awning, brooms beside them."""
    for k in range(5):
        v = -WIDE + 0.27 + 0.49 * k
        for u, z in ((-0.2, TABLE), (0.24, TABLE)):
            r = rng.uniform(0.15, 0.2)
            tone = WICKER.toned(rng.uniform(0.82, 1.12))
            oval(
                s,
                [(z, u, r * 0.75, r * 0.8), (z + 0.2, u, r, r * 1.08)],
                tone,
                10,
                (None, DARK),
                aside=v,
            )
        hung = WICKER.toned(rng.uniform(0.85, 1.15))
        oval(
            s,
            [(EAVES - 0.34, 0.5, 0.11, 0.12), (EAVES - 0.16, 0.5, 0.15, 0.16)],
            hung,
            9,
            (hung, DARK),
            aside=v,
        )
    for k in range(4):
        v = WIDE + 0.12
        s.bar((-0.3 + 0.16 * k, v, 0.0), (-0.34 + 0.16 * k, v + 0.1, 1.35), 0.03, PINE)
        ball(s, -0.34 + 0.16 * k, v + 0.1, 1.4, 0.09, STRAW, 7)


def _brass(s: Scene, rng: random.Random) -> None:
    """Copper pans, kettles and candlesticks, pans hanging in a row."""
    copper, brass = Paint((204, 122, 74)), Paint((218, 178, 88))
    for k in range(6):
        v = -WIDE + 0.24 + 0.4 * k
        with s.placed(0.1, v, EAVES - 0.34, 0, lean=90):
            s.lathe(
                [(0.0, 0.15), (0.06, 0.16)],
                copper.toned(rng.uniform(0.9, 1.15)),
                copper.toned(0.7),
                sides=12,
            )
        s.bar((0.1, v, EAVES - 0.2), (0.1, v, EAVES - 0.02), 0.025, IRON)
        s.lathe(
            [(TABLE, 0.11), (TABLE + 0.14, 0.14), (TABLE + 0.22, 0.05)],
            (copper, brass)[k % 2],
            brass,
            at=(-0.2, v),
            sides=10,
        )
        s.lathe(
            [(TABLE, 0.08), (TABLE + 0.03, 0.03), (TABLE + 0.24, 0.025), (TABLE + 0.26, 0.05)],
            brass,
            brass,
            at=(0.22, v + 0.1),
            sides=8,
        )


def _eggs_and_hens(s: Scene, rng: random.Random) -> None:
    """Baskets of eggs, jars of honey and a hen in a wicker cage."""
    for k in range(3):
        v = -WIDE + 0.3 + 0.42 * k
        oval(
            s,
            [(TABLE, -0.02, 0.17, 0.19), (TABLE + 0.14, -0.02, 0.22, 0.24)],
            WICKER,
            10,
            (None, STRAW),
            aside=v,
        )
        for n in range(14):
            a, far = 2.4 * n, 0.047 * math.sqrt(n)
            shell = Paint(((240, 226, 202), (222, 184, 146))[n % 3 == 0])
            egg(
                s,
                (-0.02 + far * math.cos(a), v + far * math.sin(a), TABLE + 0.2 - far * 0.25),
                (0.045, 0.038, 0.04),
                shell,
                6,
                4,
            )
    for k in range(6):
        s.lathe(
            [(TABLE, 0.05), (TABLE + 0.14, 0.05)],
            Paint((226, 160, 54)),
            Paint((238, 232, 214)),
            at=(0.34, -WIDE + 0.15 + 0.17 * k),
            sides=8,
        )
    with s.placed(-0.02, 0.72, TABLE):
        for k in range(9):
            a = math.tau * k / 9
            u, v = 0.3 * math.cos(a), 0.3 * math.sin(a)
            s.bar((u, v, 0), (u * 0.5, v * 0.5, 0.52), 0.025, WICKER)
        with s.placed(0, 0, 0.03, 70, scale=1.0):
            hen(s, (186, 104, 58), False)


# The stalls: their goods, the stripes of their cover (AWNINGS) and what kind of cover it is.
STALLS: tuple[tuple[Goods, int, str], ...] = (
    (_heaped(((206, 46, 40), (232, 196, 78), (150, 178, 74), (226, 120, 44)), 0.066), 0, "awning"),
    (_greens, 2, "awning"),
    (_flowers, 4, "umbrella"),
    (_bread, 3, "gable"),
    (_fish, 1, "awning"),
    (_cheese, 6, "awning"),
    (_meat, 0, "gable"),
    (_pots, 4, "awning"),
    (_cloth, 5, "gable"),
    (_baskets, 4, "gable"),
    (_heaped(((112, 54, 96), (224, 178, 90), (190, 40, 60), (98, 128, 64)), 0.056), 2, "umbrella"),
    (_eggs_and_hens, 3, "umbrella"),
    (_brass, 5, "awning"),
    (
        _heaped(((176, 128, 82), (206, 162, 104), (150, 60, 66), (236, 222, 196)), 0.062, 0.85),
        1,
        "gable",
    ),
)


def stall(s: Scene, look: int = 0) -> None:
    """A stall of one of STALLS under its cover, its seller behind it or beside it, facing along
    u."""
    goods, cover, form = STALLS[look % len(STALLS)]
    rng = random.Random(201 + look)
    s.box((-DEEP, DEEP), (-WIDE, WIDE), (TABLE - 0.05, TABLE), PLANKS)
    for u, v in itertools.product((-DEEP + 0.08, DEEP - 0.08), (-WIDE + 0.1, WIDE - 0.1)):
        s.box((u - 0.035, u + 0.035), (v - 0.035, v + 0.035), (0, TABLE - 0.05), OAK)
    skirt: RGB = ((152, 118, 82), (112, 92, 74), (128, 112, 92))[look % 3]
    boards = Paint(skirt, Stuff.PLANKS, 0.18)
    s.box((DEEP - 0.04, DEEP), (-WIDE + 0.02, WIDE - 0.02), (0.12, TABLE - 0.05), boards)
    with s.thin():
        goods(s, rng)
        {"awning": _awning, "gable": _gabled, "umbrella": _umbrella}[form](s, AWNINGS[cover])
    beside = (look % 2 == 0) and form != "umbrella"
    spot = (0.25, (WIDE + 0.5) * (1 if look % 4 else -1)) if beside else (-0.9, 0.3)
    with s.placed(*spot, 0, rng.uniform(-14, 14)):
        seller = SELLERS[(look * 2 + look // 5) % len(SELLERS)]
        man(s, seller) if isinstance(seller, Man) else woman(s, seller)


def _awning(s: Scene, stripes: Stripes) -> None:
    """A striped canvas sloping from behind the seller to over the buyers, its edge scalloped."""
    back, front = (-0.98, RIDGE), (0.80, EAVES)
    half = WIDE + 0.16
    for v in (-half + 0.08, half - 0.08):
        s.bar((-0.88, v, 0), (-0.88, v, RIDGE - 0.02), 0.06, OAK)
        s.bar((0.62, v, 0), (0.62, v, EAVES + 0.04), 0.06, OAK)
    _striped(s, stripes, [back, ((back[0] + front[0]) / 2, (back[1] + front[1]) / 2 - 0.06), front])
    _scallops(s, stripes, front, 1)


def _gabled(s: Scene, stripes: Stripes) -> None:
    """A canvas roof pitched over the stall from a ridge pole."""
    half, low, high = WIDE + 0.16, EAVES - 0.02, RIDGE + 0.16
    for v in (-half + 0.08, half - 0.08):
        for u in (-0.62, 0.62):
            s.bar((u, v, 0), (u, v, low + 0.06), 0.06, OAK)
        s.bar((-0.62, v, low), (0, v, high - 0.04), 0.05, OAK)
        s.bar((0.62, v, low), (0, v, high - 0.04), 0.05, OAK)
    _striped(s, stripes, [(-0.86, low - 0.08), (-0.42, (low + high) / 2 - 0.05), (0.0, high)])
    _striped(s, stripes, [(0.0, high), (0.42, (low + high) / 2 - 0.05), (0.86, low - 0.08)])
    _scallops(s, stripes, (0.86, low - 0.08), 1)
    _scallops(s, stripes, (-0.86, low - 0.08), -1)


def _striped(s: Scene, stripes: Stripes, slope: list[Flat], count: int = 10) -> None:
    """A canvas in stripes running down a `slope` of (u, z)."""
    half = WIDE + 0.16
    for k in range(count):
        v0, v1 = -half + 2 * half * k / count, -half + 2 * half * (k + 1) / count
        for (u0, z0), (u1, z1) in itertools.pairwise(slope):
            sheet(
                s, [(u0, v0, z0), (u0, v1, z0), (u1, v1, z1), (u1, v0, z1)], Paint(stripes[k % 2])
            )


def _scallops(s: Scene, stripes: Stripes, edge: Flat, way: int, count: int = 10) -> None:
    half, (u, z) = WIDE + 0.16, edge
    for k in range(count):
        v0, v1 = -half + 2 * half * k / count, -half + 2 * half * (k + 1) / count
        out = u + 0.02 * way
        drop = [
            (u, v0, z),
            (u, v1, z),
            (out, v1, z - 0.13),
            (out, (v0 + v1) / 2, z - 0.2),
            (out, v0, z - 0.13),
        ]
        sheet(s, drop, Paint(stripes[k % 2]).toned(0.94))


def _umbrella(s: Scene, stripes: Stripes) -> None:
    """A great umbrella over the stall, its gores in two colours."""
    s.bar((-0.62, 0, 0), (-0.28, 0, 2.5), 0.07, OAK)
    top, rim, ribs = 2.72, 2.02, 12
    for k in range(ribs):
        a, b = math.tau * k / ribs, math.tau * (k + 1) / ribs
        paint = Paint(stripes[k % 2])

        def spot(far: float, turn: float, z: float) -> tuple[float, float, float]:
            return -0.2 + far * math.cos(turn), far * 1.12 * math.sin(turn), z

        for (r0, z0), (r1, z1) in itertools.pairwise(((0.0, top), (0.78, 2.42), (1.36, rim))):
            corners = [spot(r0, a, z0), spot(r1, a, z1), spot(r1, b, z1), spot(r0, b, z0)]
            sheet(s, corners if r0 else corners[:3], paint)
        edge = [
            spot(1.36, a, rim),
            spot(1.36, b, rim),
            spot(1.37, b, rim - 0.14),
            spot(1.37, a, rim - 0.14),
        ]
        sheet(s, edge, paint.toned(0.92))
    ball(s, -0.2, 0, top + 0.04, 0.06, OAK, 6)


# Wares on the ground.


def crocks(s: Scene, look: int = 0) -> None:
    """Pots and crocks set out on straw, their seller sitting among them."""
    rng = random.Random(230 + look)
    with s.lying():
        s.face(
            [(-1.5, -1.7, 0.01), (1.5, -1.7, 0.01), (1.5, 1.7, 0.01), (-1.5, 1.7, 0.01)],
            Paint((206, 178, 112), Stuff.YARD, 0.8),
            (0, 0, 1),
        )
    glazes: tuple[RGB, ...] = (
        (170, 98, 62),
        (196, 138, 88),
        (74, 100, 146),
        (228, 220, 202),
        (112, 132, 98),
    )
    for i, j in itertools.product(range(5), range(7)):
        u, v = -0.5 + 0.42 * i, -1.4 + 0.46 * j
        if u < 0.1 and abs(v) < 0.5:
            continue
        big = rng.uniform(0.85, 1.35)
        glaze = Paint(glazes[(i * 2 + j + look) % 5])
        r = 0.155 * big
        profile = (
            [(0, r * 0.6), (r, r), (r * 1.9, r * 0.6), (r * 2.2, r * 0.72)]
            if (i + j) % 3
            else [(0, r * 0.6), (r * 0.9, r * 1.25)]
        )
        s.lathe(profile, glaze, DARK, at=(u + rng.uniform(-0.05, 0.05), v), sides=10)
    with s.placed(-0.55, 0, 0.32):
        woman(s, replace(SELLERS[(2 + look * 2) % 5 // 2 * 2], seated=True, apron=None))
    s.box((-0.8, -0.35), (-0.25, 0.25), (0, 0.32), PINE)


def poultry(s: Scene, look: int = 0) -> None:
    """Crates of hens and geese stacked, with one out on a string."""
    rng = random.Random(240 + look)
    for u, v, z in ((-0.3, -0.7, 0), (-0.3, 0.25, 0), (-0.3, -0.25, 0.5), (0.45, -0.8, 0)):
        for x, y in itertools.product((-0.3, 0.3), (-0.42, 0.42)):
            s.bar((u + x, v + y, z), (u + x, v + y, z + 0.48), 0.04, PINE)
        s.box((u - 0.32, u + 0.32), (v - 0.44, v + 0.44), (z, z + 0.04), PINE)
        for k in range(4):
            x = u - 0.3 + 0.2 * k
            s.bar((x, v - 0.44, z + 0.47), (x, v + 0.44, z + 0.47), 0.03, PINE.toned(1.05))
        for k in range(7):
            y = v - 0.36 + 0.12 * k
            s.bar((u + 0.31, y, z), (u + 0.31, y, z + 0.46), 0.022, PINE.toned(0.9))
        with s.placed(u, v, z + 0.03, rng.uniform(60, 120), scale=0.95):
            hen(s, ((240, 234, 220), (172, 98, 54), (70, 62, 64))[rng.randrange(3)], False)
    with s.placed(0.9, 0.5, 0, 30):
        hen(s, (190, 108, 60), True)


def sacks(s: Scene, look: int = 0) -> None:
    """Sacks of grain and potatoes, two of them open."""
    rng = random.Random(250 + look)
    for k, (u, v) in enumerate(
        ((-0.4, -0.5), (-0.35, 0.1), (-0.4, 0.65), (0.25, -0.3), (0.3, 0.4))
    ):
        cloth = SACKING.toned(rng.uniform(0.86, 1.1))
        levels = [
            (0, u, 0.22, 0.24),
            (0.25, u, 0.27, 0.28),
            (0.5, u, 0.23, 0.25),
            (0.6, u, 0.24, 0.26),
        ]
        if k < 3:
            oval(
                s,
                [*levels[:3], (0.64, u, 0.07, 0.08), (0.72, u, 0.12, 0.13)],
                cloth,
                10,
                (None, cloth),
                aside=v,
            )
            continue
        full = Paint(((222, 186, 104), (186, 140, 92))[k % 2])
        oval(s, levels, cloth, 10, (None, full), aside=v)
        for n in range(12):
            a, far = 2.4 * n, 0.055 * math.sqrt(n)
            ball(
                s,
                u + far * math.cos(a),
                v + far * math.sin(a),
                0.62,
                0.055,
                full.toned(rng.uniform(0.85, 1.12)),
                6,
            )


def barrels(s: Scene, look: int = 0) -> None:
    """Barrels of herring and cider, one standing open, with crates."""
    stave = Paint((152, 108, 68), Stuff.BOARDS, 0.11)
    for k, (u, v) in enumerate(((-0.35, -0.6), (-0.4, 0.15), (0.35, -0.2))):
        fill = Paint(((176, 190, 198), (134, 92, 56), (196, 60, 48))[(k + look) % 3])
        s.lathe(
            [(0, 0.24), (0.36, 0.31), (0.74, 0.25)],
            stave.toned(0.92 + 0.08 * k),
            fill if k == 2 else stave.toned(1.1),
            at=(u, v),
            sides=12,
        )
        for z, r in ((0.14, 0.275), (0.56, 0.285)):
            s.lathe([(z, r), (z + 0.05, r + 0.004)], IRON, at=(u, v), sides=12)
    s.box((0.1, 0.6), (0.35, 0.95), (0, 0.4), Paint((184, 146, 98), Stuff.PLANKS, 0.13))
    s.box((-0.1, 0.4), (0.5, 1.05), (0.4, 0.72), Paint((170, 132, 88), Stuff.PLANKS, 0.11))


def pumpkins(s: Scene, look: int = 0) -> None:
    """A heap of pumpkins and marrows on straw."""
    rng = random.Random(260 + look)
    with s.lying():
        s.face(
            [(-1.1, -1.3, 0.01), (1.1, -1.3, 0.01), (1.1, 1.3, 0.01), (-1.1, 1.3, 0.01)],
            Paint((206, 178, 112), Stuff.YARD, 0.7),
            (0, 0, 1),
        )
    for z, count, far in ((0.0, 11, 0.66), (0.3, 5, 0.34), (0.56, 1, 0.0)):
        for k in range(count):
            a = math.tau * k / count + z
            size = rng.uniform(0.2, 0.28)
            skin = Paint(
                rng.choice(((226, 124, 42), (232, 148, 56), (112, 136, 76), (236, 190, 90)))
            )

            def ribbed(_i: int, j: int, _way: object, skin: Paint = skin) -> Paint:
                return skin.toned(0.9 if j % 2 else 1.06)

            at = (
                far * (0.8 + 0.3 * (k % 2)) * math.cos(a),
                far * (1 + 0.3 * (k % 2)) * math.sin(a),
                z + size * 0.72,
            )
            egg(s, at, (size, size, size * 0.74), ribbed, 12, 5)
            s.bar(
                (at[0], at[1], at[2] + size * 0.66),
                (at[0] + 0.04, at[1], at[2] + size * 0.95),
                0.045,
                Paint((108, 122, 62)),
            )


def pen(s: Scene, look: int = 0) -> None:
    """Beasts for sale in a pen of hurdles on straw: sheep or pigs."""
    a, b, high = 1.5, 1.9, 0.95
    with s.lying():
        s.face(
            [(-a, -b, 0.01), (a, -b, 0.01), (a, b, 0.01), (-a, b, 0.01)],
            Paint((202, 174, 108), Stuff.HAY),
            (0, 0, 1),
        )
    with s.thin():
        for (u0, v0), (u1, v1) in (
            ((-a, -b), (a, -b)),
            ((a, -b), (a, b)),
            ((a, b), (-a, b)),
            ((-a, b), (-a, -b)),
        ):
            for z in (0.2, 0.45, 0.7, high):
                s.bar((u0, v0, z), (u1, v1, z), 0.035, OAK, 0.07)
            for k in range(4):
                u, v = u0 + (u1 - u0) * k / 3, v0 + (v1 - v0) * k / 3
                s.bar((u, v, 0), (u, v, high + 0.12), 0.07, OAK.toned(0.9))
    if look % 2:
        for u, v, turn, tone in (
            (-0.6, -0.9, 20, 0),
            (0.5, -0.5, 160, 1),
            (-0.3, 0.6, 80, 0),
            (0.7, 1.0, -30, 0),
        ):
            with s.placed(u, v, 0, turn, scale=0.9):
                pig(s, ((226, 172, 156), (92, 74, 70))[tone])
    else:
        for k, (u, v, turn) in enumerate(
            (
                (-0.6, -1.1, 20),
                (0.5, -0.7, 170),
                (-0.5, 0.2, 60),
                (0.55, 0.6, -20),
                (-0.4, 1.2, 200),
            )
        ):
            with s.placed(u, v, 0, turn, scale=0.9):
                sheep(s, 0, k == 3)


def market_cart(s: Scene, look: int = 0) -> None:
    """A two-wheeled cart come in from the country, resting on its shafts, its load half sold."""
    rng = random.Random(270 + look)
    colour: RGB = ((92, 124, 98), (172, 78, 58), (84, 104, 140))[look % 3]
    body = Paint(colour, Stuff.PLANKS, 0.2)
    with s.placed(0, 0, 0.62, 0, lean=-9):
        s.box((-1.15, 0.95), (-0.62, 0.62), (0.0, 0.06), PLANKS)
        for v in (-0.66, 0.66):
            s.bar((-1.2, v, 0.42), (1.0, v, 0.42), 0.07, body)
            for u in (-1.1, -0.45, 0.2, 0.9):
                s.bar((u, v * 0.95, 0.0), (u, v, 0.45), 0.05, body.toned(0.85))
            s.box((-1.15, 0.95), (v - 0.02, v + 0.02), (0.06, 0.32), body)
        s.box((-1.18, -1.12), (-0.62, 0.62), (0.06, 0.38), body)
        for v in (-0.5, 0.5):
            s.bar((0.9, v, 0.0), (2.55, v * 0.8, 0.02), 0.06, body.toned(0.85))
        with s.thin():
            if look % 3 == 0:
                for _ in range(34):
                    at = (rng.uniform(-1.0, 0.7), rng.uniform(-0.5, 0.5), rng.uniform(0.16, 0.36))
                    ball(s, *at, 0.13, Paint((146, 176, 112)).toned(rng.uniform(0.85, 1.12)), 7)
            elif look % 3 == 1:
                for k in range(8):
                    at = (-0.95 + 0.45 * (k % 4), -0.28 + 0.56 * (k // 4), 0.32)
                    egg(s, at, (0.25, 0.26, 0.27), SACKING.toned(rng.uniform(0.86, 1.08)), 9, 5)
            else:
                levels = [
                    (0.06, -0.15, 0.85, 0.55),
                    (0.55, -0.15, 0.95, 0.68),
                    (0.95, -0.15, 0.6, 0.42),
                    (1.1, -0.15, 0.2, 0.15),
                ]
                oval(
                    s,
                    levels,
                    Paint((196, 176, 96), Stuff.HAY),
                    12,
                    (None, Paint((196, 176, 96), Stuff.HAY)),
                )
    for v in (-0.78, 0.78):
        spoked(s, (-0.1, v, 0.56), 0.56, Paint((178, 92, 58)), 10)
    s.bar((-0.1, -0.78, 0.56), (-0.1, 0.78, 0.56), 0.08, IRON)


# The hall.

HALL = (3.4, 5.2)


def market_hall(s: Scene, look: int = 0) -> None:
    """An old market hall: an open ground floor on oak posts with stone feet, braced to the beams,
    a half-timbered room above it under a steep roof of tiles, and a clock turret on the ridge."""
    a, b = HALL
    stone, plaster = Paint((190, 182, 164), Stuff.ASHLAR), Paint((236, 226, 202), Stuff.PLASTER)
    timber, tiles = Paint((84, 62, 46), Stuff.TIMBER), Paint((168, 88, 62), Stuff.TILES)
    with s.lying():
        s.face(
            [
                (-a - 0.4, -b - 0.4, 0.02),
                (a + 0.4, -b - 0.4, 0.02),
                (a + 0.4, b + 0.4, 0.02),
                (-a - 0.4, b + 0.4, 0.02),
            ],
            Paint((176, 168, 152), Stuff.SETTS),
            (0, 0, 1),
        )
    s.box((-a - 0.2, a + 0.2), (-b - 0.2, b + 0.2), (0.0, 0.16), Paint((196, 188, 170)))
    floor, eaves, top = 2.75, 4.75, 8.1
    for u, v in itertools.product((-a + 0.2, 0.0, a - 0.2), (-b + 0.2, -b / 2.9, b / 2.9, b - 0.2)):
        if abs(u) < 0.1 and abs(v) < b - 0.4:
            continue
        s.box((u - 0.24, u + 0.24), (v - 0.24, v + 0.24), (0.16, 0.6), stone)
        s.box((u - 0.15, u + 0.15), (v - 0.15, v + 0.15), (0.6, floor), timber)
        for dv in (-0.62, 0.62):
            if abs(v + dv) < b:
                s.bar((u, v, floor - 0.75), (u, v + dv, floor - 0.06), 0.13, timber)
    s.box((-a - 0.12, a + 0.12), (-b - 0.12, b + 0.12), (floor - 0.05, floor + 0.22), timber)
    s.box((-a, a), (-b, b), (floor + 0.22, eaves), plaster)
    for side in (-1, 1):
        out = side * (a + 0.025)
        for k in range(9):
            v = -b + 2 * b * k / 8
            s.box((out - 0.025, out + 0.025), (v - 0.09, v + 0.09), (floor + 0.22, eaves), timber)
        s.box((out - 0.025, out + 0.025), (-b, b), (floor + 1.05, floor + 1.2), timber)
        for k in (1, 3, 4, 6):
            v = -b + 2 * b * (k + 0.5) / 8
            s.box(
                (out - 0.02, out + 0.03),
                (v - 0.42, v + 0.42),
                (floor + 1.22, eaves - 0.2),
                Paint((240, 236, 222), Stuff.WINDOW, 3, 2),
            )
        for k in (0, 2, 5, 7):
            v = -b + 2 * b * (k + 0.5) / 8
            s.bar((out, v - 0.5, floor + 0.25), (out, v + 0.5, floor + 1.05), 0.12, timber, 0.05)
        end = side * (b + 0.025)
        for k in range(7):
            u = -a + 2 * a * k / 6
            s.box((u - 0.09, u + 0.09), (end - 0.025, end + 0.025), (floor + 0.22, eaves), timber)
        s.box((-a, a), (end - 0.025, end + 0.025), (floor + 1.05, floor + 1.2), timber)
        for k in (1, 2, 3, 4):
            u = -a + 2 * a * (k + 0.5) / 6
            s.box(
                (u - 0.4, u + 0.4),
                (end - 0.02, end + 0.03),
                (floor + 1.22, eaves - 0.2),
                Paint((240, 236, 222), Stuff.WINDOW, 3, 2),
            )
    with s.placed(turn=90):
        s.gable((-b, b), (-a, a), (eaves, top), tiles, plaster, 0.45, 0.35, 0.14)
    _turret(s, top)


def _turret(s: Scene, ridge: float) -> None:
    """A small turret with a clock astride a ridge, under a pointed copper cap."""
    white, lead = Paint((232, 226, 208), Stuff.BOARDS, 0.2), Paint((112, 146, 130), Stuff.COPPER)
    half, low, high = 0.78, ridge - 1.0, ridge + 1.35
    s.box((-half, half), (-half, half), (low, high), white)
    s.box(
        (-half - 0.12, half + 0.12),
        (-half - 0.12, half + 0.12),
        (high, high + 0.14),
        white.toned(0.94),
    )
    corners = [(-half, -half), (half, -half), (half, half), (-half, half)]
    for k in range(4):
        (u0, v0), (u1, v1) = corners[k], corners[(k + 1) % 4]
        way = (v1 - v0, u0 - u1, 0.9)
        s.face(
            [
                (u0 * 1.15, v0 * 1.15, high + 0.14),
                (u1 * 1.15, v1 * 1.15, high + 0.14),
                (0, 0, high + 1.9),
            ],
            lead,
            way,
        )
    s.bar((0, 0, high + 1.8), (0, 0, high + 2.5), 0.05, Paint((214, 176, 84)))
    ball(s, 0, 0, high + 2.1, 0.12, Paint((224, 186, 92)), 8)
    z = ridge + 0.62
    for u, v, way in (
        (half + 0.01, 0, (1, 0, 0)),
        (-half - 0.01, 0, (-1, 0, 0)),
        (0, half + 0.01, (0, 1, 0)),
        (0, -half - 0.01, (0, -1, 0)),
    ):
        for r, paint, out in (
            (0.52, Paint((60, 56, 56)), 0.0),
            (0.45, Paint((242, 238, 224)), 0.012),
        ):
            rim = []
            for k in range(16):
                t = math.tau * k / 16
                x = r * math.cos(t)
                rim.append(
                    (
                        u + out * way[0] - x * way[1],
                        v + out * way[1] + x * way[0],
                        z + r * math.sin(t),
                    )
                )
            s.face(rim, paint, way)
        for t, long in ((0.6, 0.3), (2.3, 0.38)):
            tip = (
                u + 0.03 * way[0] - long * math.cos(t) * way[1],
                v + 0.03 * way[1] + long * math.cos(t) * way[0],
                z + long * math.sin(t),
            )
            s.bar((u + 0.03 * way[0], v + 0.03 * way[1], z), tip, 0.05, DARK)


def market_cross(s: Scene, look: int = 0) -> None:
    """A stone cross on steps, a seller of eggs sitting on them."""
    stone = Paint((194, 186, 168), Stuff.ASHLAR)
    for k, (r, z) in enumerate(((1.5, 0.22), (1.12, 0.44), (0.78, 0.66))):
        s.lathe([(0.22 * k, r), (z, r)], stone, stone.toned(1.08), sides=8)
    s.box((-0.3, 0.3), (-0.3, 0.3), (0.66, 1.25), stone)
    s.lathe([(1.25, 0.2), (3.0, 0.13)], stone, sides=8)
    s.lathe([(3.0, 0.13), (3.14, 0.26), (3.3, 0.22)], stone, stone, sides=8)
    s.box((-0.1, 0.1), (-0.1, 0.1), (3.3, 4.1), stone)
    s.box((-0.09, 0.09), (-0.36, 0.36), (3.6, 3.82), stone)
    with s.placed(0.96, 0.15, 0.44, 12):
        woman(s, replace(SELLERS[4], seated=True, apron=None))
    with s.placed(1.35, -0.55, 0.0):
        bucket(s)


def hawker(s: Scene, look: int = 0) -> None:
    """Someone selling from a tray hung from their neck: ribbons, pies or matches."""
    who = replace(
        SELLERS[(look * 2 + 1) % 5], right=(0.30, -0.02, -0.30), left=(0.30, -0.02, -0.30)
    )
    man(s, who) if isinstance(who, Man) else woman(s, who)
    with s.thin():
        s.box((0.16, 0.56), (-0.3, 0.3), (1.02, 1.06), PINE)
        for k in range(8):
            at = (0.24 + 0.16 * (k // 4), -0.22 + 0.145 * (k % 4), 1.1)
            ball(s, *at, 0.055, Paint(BLOOMS[(k + look) % 6] if look % 2 else (206, 150, 88)), 6)
        for v in (-0.26, 0.26):
            s.bar((0.18, v, 1.05), (0.02, v * 0.4, 1.46), 0.025, DARK)


def merry_go_round(s: Scene, look: int = 0) -> None:
    """A roundabout of wooden horses under a striped top, children riding."""
    radius, floor = 3.1, 0.3
    s.lathe(
        [(0.0, radius), (floor, radius)], Paint((178, 70, 60)), Paint((198, 160, 112)), sides=24
    )
    gold, red, cream = Paint((220, 180, 88)), Paint((190, 62, 54)), Paint(CREAM)
    s.lathe([(floor, 0.75), (3.0, 0.75)], cream, sides=12)
    for k in range(12):
        a = math.tau * k / 12
        s.bar(
            (0.77 * math.cos(a), 0.77 * math.sin(a), floor),
            (0.77 * math.cos(a), 0.77 * math.sin(a), 3.0),
            0.07,
            (red, gold)[k % 2],
        )
    count = 24
    for k in range(count):
        a, b = math.tau * k / count, math.tau * (k + 1) / count
        paint = (red, cream)[k // 2 % 2]
        outer, low, up = radius + 0.2, 2.75, 4.0
        corners = [
            (outer * math.cos(a), outer * math.sin(a), low),
            (outer * math.cos(b), outer * math.sin(b), low),
            (0, 0, up),
        ]
        panel(s, corners, paint, (math.cos(a), math.sin(a), 1))
        rim = [
            (outer * math.cos(a), outer * math.sin(a), low - 0.3),
            (outer * math.cos(b), outer * math.sin(b), low - 0.3),
            corners[1],
            corners[0],
        ]
        s.face(rim, (cream, red)[k // 2 % 2], (math.cos(a), math.sin(a), 0))
    s.bar((0, 0, up), (0, 0, up + 0.8), 0.07, gold)
    s.face([(0, 0.02, up + 0.8), (-0.7, 0.02, up + 0.62), (0, 0.02, up + 0.45)], red)
    coats: tuple[RGB, ...] = (
        (238, 234, 224),
        (82, 64, 58),
        (186, 120, 72),
        (60, 58, 66),
        (222, 190, 140),
        (172, 70, 60),
    )
    riders = (
        Man(
            (86, 108, 140),
            (110, 98, 84),
            hat="cap",
            hat_colour=(90, 84, 92),
            seated=True,
            hair="fair",
        ),
        Woman(
            (226, 178, 186),
            "full",
            hair="fair",
            locks="plaits",
            seated=True,
            stockings=(240, 236, 226),
        ),
        Woman(
            (146, 176, 206),
            "full",
            hair="brown",
            locks="long",
            seated=True,
            stockings=(240, 236, 226),
        ),
    )
    for k in range(9):
        a = math.tau * (k + 0.5) / 9
        rise = 0.14 * math.sin(2.1 * k)
        with s.placed(2.3 * math.cos(a), 2.3 * math.sin(a), floor, math.degrees(a) + 90):
            s.bar((0, 0, 0), (0, 0, 2.5), 0.045, gold)
            _wooden_horse(s, Paint(coats[k % 6]), 0.62 + rise)
            if k % 3 != 2:
                with s.placed(-0.04, 0, 0.83 + rise, scale=0.66):
                    rider = riders[k % 3]
                    man(s, rider) if isinstance(rider, Man) else woman(s, rider)


def _wooden_horse(s: Scene, paint: Paint, middle: float) -> None:
    turns = [math.tau * (n + 0.5) / 8 for n in range(8)]
    body = [
        [(u, w * math.cos(t), middle + h * math.sin(t)) for t in turns]
        for u, w, h in (
            (-0.46, 0.08, 0.1),
            (-0.3, 0.16, 0.17),
            (0.1, 0.15, 0.16),
            (0.36, 0.15, 0.18),
            (0.46, 0.08, 0.1),
        )
    ]
    loft(s, body, paint, (paint, paint))
    limb(s, ((0.36, 0, middle + 0.05), (0.56, 0, middle + 0.42)), (0.13, 0.08), paint, 8)
    limb(s, ((0.54, 0, middle + 0.44), (0.76, 0, middle + 0.28)), (0.09, 0.055), paint, 8, True)
    for u, v, reach in (
        (0.34, 0.09, 0.2),
        (0.34, -0.09, 0.28),
        (-0.34, 0.09, -0.2),
        (-0.34, -0.09, -0.12),
    ):
        limb(
            s,
            ((u, v, middle - 0.05), (u + reach, v, middle - 0.42)),
            (0.06, 0.035),
            paint.toned(0.92),
            6,
            True,
        )
    s.box((-0.16, 0.14), (-0.165, 0.165), (middle + 0.02, middle + 0.185), Paint((186, 58, 52)))
    limb(
        s, ((-0.44, 0, middle + 0.06), (-0.6, 0, middle - 0.2)), (0.05, 0.02), paint.toned(0.75), 6
    )
