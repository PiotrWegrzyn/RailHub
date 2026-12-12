"""The carts and wagons of villages and towns as lit models in metres
(railroads.ui.pixel.art.carriage_parts) after real ones: hay wagons and farm carts, drays, the
carts of the milkman, the baker and the coalman, barrows, living wagons and riders.

Each stands on the middle of its whole length, horses and all, facing along u, v running to its
right, at its true size: whoever sets it down draws it DRAWN times that, and what people push
FOLK times."""

import itertools
import math
import random
from collections.abc import Callable

from railroads.ui.pixel.art.carriage_parts import (
    ASH,
    BOARDS,
    GILT,
    HAY,
    IRONWORK,
    OAK,
    axle,
    cabin_side,
    carriage_lamp,
    cushion,
    first,
    pair,
    pole,
    reins,
    shafts,
    single,
    spring,
    wrapped,
)
from railroads.ui.pixel.art.figures import (
    HIP,
    Man,
    Woman,
    from_the_hips,
    from_the_waist,
    man,
    sack_on,
    woman,
)
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.horses import horse
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import RGB
from railroads.ui.pixel.art.street_parts import (
    barrel,
    egg,
    lettered,
    limb,
    loft,
    oval,
    panel,
    sheen,
    spoked,
    unit,
)


def wagon_of_hay(s: Scene, look: int = 0) -> None:
    """A farm wagon with ladder sides, as drawn over half of Europe, piled with hay, the farmer up
    on the load with the reins and a fork stuck in it."""
    names = (("chestnut", "dun"), ("bay", "grey"), ("black", "chestnut"))[look % 3]
    with s.placed(-1.05):
        wheel = Paint((150, 108, 70))
        axle(s, -1.35, 0.58, 1.40, wheel, 12)
        axle(s, 1.25, 0.48, 1.32, wheel, 10)
        s.bar((-1.75, 0.0, 0.62), (1.75, 0.0, 0.60), 0.14, OAK)
        for u, z in ((-1.35, 0.74), (1.25, 0.70)):
            s.box((u - 0.09, u + 0.09), (-0.62, 0.62), (z - 0.06, z + 0.08), OAK)
            for side in (-1.0, 1.0):
                s.bar((u, side * 0.52, z), (u, side * 1.02, 1.62), 0.08, OAK)
        s.box((-1.95, 1.75), (-0.50, 0.50), (0.80, 0.86), BOARDS)
        for side in (-1.0, 1.0):
            foot, head = (side * 0.52, 0.86), (side * 1.00, 1.56)
            for v, z in (foot, head):
                s.bar((-2.05, v, z), (1.85, v, z), 0.07, ASH)
            for k in range(16):
                u = -1.95 + 0.245 * k
                s.bar((u, *foot), (u, *head), 0.035, ASH)
        rng = random.Random(5 + look)
        rings = []
        for u, wide, low, high in (
            (-2.42, 0.30, 1.10, 1.55),
            (-2.22, 0.78, 1.00, 2.10),
            (-1.60, 1.05, 0.98, 2.52),
            (-0.60, 1.13, 0.96, 2.72),
            (0.40, 1.13, 0.96, 2.62),
            (1.25, 1.02, 0.98, 2.30),
            (1.82, 0.70, 1.05, 1.95),
            (2.02, 0.28, 1.20, 1.60),
        ):
            middle, tall = (low + high) / 2, (high - low) / 2
            rings.append(
                [
                    (
                        u + rng.uniform(-0.05, 0.05),
                        wide
                        * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a))
                        * rng.uniform(0.94, 1.06),
                        middle
                        + tall
                        * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a))
                        * rng.uniform(0.95, 1.05),
                    )
                    for a in (2 * math.pi * (k + 0.5) / 14 for k in range(14))
                ]
            )
        loft(s, rings, lambda i, j, n: HAY.toned(0.94 + 0.05 * ((i * 7 + j * 5) % 4)), (HAY, HAY))
        with s.thin():
            for _ in range(34):
                u, side = rng.uniform(-2.2, 1.7), rng.choice((-1.0, 1.0))
                v, z = side * rng.uniform(0.95, 1.16), rng.uniform(1.0, 1.9)
                s.bar(
                    (u, v, z),
                    (u + rng.uniform(-0.16, 0.16), v + side * 0.10, z - rng.uniform(0.16, 0.34)),
                    0.026,
                    Paint((224, 200, 124)),
                )
        s.bar((-0.9, 0.35, 2.4), (-1.15, 0.55, 3.45), 0.035, ASH)
        for k in (-1, 0, 1):
            s.bar(
                (-1.15 + 0.06 * k, 0.55, 3.40),
                (-1.20 + 0.10 * k, 0.60, 3.72),
                0.022,
                Paint((150, 152, 158)),
            )
        with s.placed(0.92, -0.1, 2.36):
            man(
                s,
                Man(
                    (212, 200, 172),
                    (92, 80, 66),
                    "straw",
                    (226, 200, 136),
                    waistcoat=None,
                    hair="brown",
                    scarf=(170, 46, 42),
                    right=(0.30, -0.04, -0.30),
                    left=(0.30, -0.06, -0.32),
                    seated=True,
                ),
            )
        pole(s, (1.45, 4.35), (0.66, 1.06), OAK)
        reins(s, (1.22, -0.1, 2.70), pair(s, 3.12, names))


def farm_cart(s: Scene, look: int = 0) -> None:
    """A two-wheeled farm cart and its horse, loaded with sacks, with milk churns or with firewood,
    its driver walking at the horse's head or sitting on the shaft board."""
    k = look % 3
    paint = Paint(((62, 108, 150), (188, 92, 58), (92, 128, 78))[k])
    with s.placed(-1.05):
        axle(s, 0.0, 0.62, 1.42, Paint(((214, 96, 60), (232, 196, 104), (206, 168, 110))[k]), 12)
        s.box((-1.05, 0.98), (-0.56, 0.56), (0.72, 0.80), BOARDS)
        for side in (-1.0, 1.0):
            s.box((-1.05, 0.98), (side * 0.56 - 0.03, side * 0.56 + 0.03), (0.76, 1.16), paint)
            for u in (-0.7, 0.0, 0.7):
                s.bar((u, side * 0.60, 0.74), (u, side * 0.62, 1.20), 0.05, paint.toned(0.8))
        s.box((-1.08, -1.02), (-0.56, 0.56), (0.76, 1.12), paint)
        s.box((0.95, 1.01), (-0.56, 0.56), (0.76, 1.22), paint)
        if k == 0:
            sack = Paint((216, 196, 152), Stuff.CANVAS)
            for n, (u, v) in enumerate(
                (
                    (-0.72, -0.28),
                    (-0.70, 0.28),
                    (-0.20, -0.26),
                    (-0.22, 0.30),
                    (0.32, -0.28),
                    (0.34, 0.28),
                )
            ):
                tall = 0.62 + 0.06 * (n % 3)
                oval(
                    s,
                    [
                        (0.80, u, 0.19, 0.22),
                        (0.80 + tall * 0.5, u, 0.215, 0.24),
                        (0.80 + tall * 0.88, u, 0.13, 0.15),
                        (0.80 + tall, u, 0.06, 0.07),
                    ],
                    sack.toned(0.94 + 0.05 * (n % 3)),
                    9,
                    (None, sack),
                    aside=v,
                )
        elif k == 1:
            churn = Paint((204, 206, 208))
            for n in range(8):
                u, v = -0.78 + 0.46 * (n // 2), (-0.27, 0.27)[n % 2]
                s.lathe(
                    [
                        (0.80, 0.17),
                        (1.30, 0.17),
                        (1.43, 0.10),
                        (1.52, 0.10),
                        (1.54, 0.13),
                        (1.59, 0.13),
                    ],
                    churn,
                    churn.toned(1.1),
                    (u, v),
                    10,
                )
        else:
            bark = Paint((150, 114, 80), Stuff.TIMBER)
            for row, many in enumerate((4, 3, 2)):
                for n in range(many):
                    v = (n - (many - 1) / 2) * 0.26
                    z = 0.94 + 0.22 * row
                    ring = [
                        (math.cos(2 * math.pi * a / 8), math.sin(2 * math.pi * a / 8))
                        for a in range(8)
                    ]
                    ends = [
                        [(u, v + 0.125 * c, z + 0.125 * h) for c, h in ring]
                        for u in (-1.25 - 0.1 * ((n + row) % 2), 1.15)
                    ]
                    loft(
                        s,
                        ends,
                        bark.toned(0.94 + 0.06 * ((n * 2 + row) % 3)),
                        (Paint((226, 192, 140)),) * 2,
                    )
        shafts(s, (0.95, 3.0), 0.36, (0.86, 1.14), paint.toned(0.95))
        bits = single(s, 2.30, ("dun", "bay", "piebald")[k])
        if k == 1:
            s.box((0.98, 1.28), (-0.46, 0.46), (0.86, 0.92), BOARDS)
            with s.placed(1.04, 0.0, 0.94):
                man(
                    s,
                    Man(
                        (104, 122, 92),
                        (96, 84, 68),
                        "cap",
                        (110, 98, 84),
                        sleeves=(230, 222, 204),
                        hair="black",
                        right=(0.32, -0.04, -0.28),
                        left=(0.32, -0.06, -0.32),
                        seated=True,
                    ),
                )
            reins(s, (1.36, 0.0, 1.30), bits)
        else:
            with s.placed(2.75, -0.74):
                man(
                    s,
                    Man(
                        ((128, 92, 66), (0, 0, 0), (84, 104, 136))[k],
                        (92, 84, 72),
                        ("straw", "", "cap")[k],
                        ((226, 200, 136), BLACK_HAT, (96, 84, 72))[k],
                        sleeves=((232, 224, 206), None, (196, 72, 58))[k],
                        hair="brown",
                        beard=k == 2,
                        right=(0.28, 0.12, 0.02),
                        left=(-0.12, 0.03, -0.50),
                        stride=0.2,
                    ),
                )


BLACK_HAT: RGB = (46, 44, 52)


def cask(s: Scene, at: Vec, radius: float, long: float, staves: Paint, turn: float = 90.0) -> None:
    """A barrel on its side, its heads looking along the way it is turned."""
    u, v, z = at
    with s.placed(u, v, z, turn):
        rings = []
        for share, out in ((-0.5, 0.82), (-0.28, 0.96), (0.0, 1.0), (0.28, 0.96), (0.5, 0.82)):
            rings.append(
                [
                    (long * share, radius * out * math.cos(a), radius * out * math.sin(a))
                    for a in (2 * math.pi * (k + 0.5) / 12 for k in range(12))
                ]
            )
        hoops = Paint((70, 62, 58))
        head = staves.toned(1.22)
        loft(s, rings, lambda i, j, n: staves.toned(0.93 + 0.05 * (j % 3)), (head, head))
        with s.thin():
            for share, out in ((-0.46, 0.86), (-0.24, 0.985), (0.24, 0.985), (0.46, 0.86)):
                band = [
                    [
                        (
                            long * share + e,
                            radius * (out + 0.02) * math.cos(a),
                            radius * (out + 0.02) * math.sin(a),
                        )
                        for a in (2 * math.pi * (k + 0.5) / 12 for k in range(12))
                    ]
                    for e in (-0.025, 0.025)
                ]
                loft(s, band, hoops)


def dray(s: Scene, look: int = 0) -> None:
    """A brewer's dray and pair, after photographs of Miller's and Molson's: barrels two deep on a
    long flat bed, more slung beneath it, and the drayman up in front in his apron."""
    k = look % 2
    paint = ((190, 54, 44), (48, 108, 88))[k]
    names = (("shire", "shire"), ("roan", "shire"))[k]
    with s.placed(-1.30):
        wheel = Paint(((240, 194, 82), (226, 76, 58))[k])
        bed = Paint(paint)
        axle(s, -1.75, 0.56, 1.62, wheel, 12)
        axle(s, 1.30, 0.46, 1.50, wheel, 10)
        for side in (-1.0, 1.0):
            spring(s, -1.75, side * 0.62, 0.70, 0.9)
            spring(s, 1.30, side * 0.58, 0.64, 0.8)
            s.bar((-2.55, side * 0.42, 0.90), (2.05, side * 0.42, 0.90), 0.12, OAK)
        s.box((-2.65, 1.72), (-0.92, 0.92), (0.96, 1.04), BOARDS, ends=bed)
        for side in (-1.0, 1.0):
            s.box((-2.65, 1.72), (side * 0.92 - 0.035, side * 0.92 + 0.035), (0.90, 1.12), bed)
            lettered(
                s, "BEER", (-0.4, side * 0.955, 1.01), (side, 0, 0), (0, 0, 1), (0.26, 0.16), GILT
            )
            for u in (-2.45, -1.45, -0.45, 0.55, 1.50):
                s.bar((u, side * 0.90, 1.04), (u, side * 1.00, 1.52), 0.05, bed)
            s.rope((-2.45, side * 0.99, 1.46), (1.50, side * 0.99, 1.46), 0.03, IRONWORK)
        staves = Paint((194, 138, 84), Stuff.BOARDS, 0.12)
        for n in range(6):
            cask(
                s,
                (-2.22 + 0.68 * n, 0.0, 1.38),
                0.33,
                1.10,
                staves.toned(0.95 + 0.04 * (n % 3)),
                90,
            )
        for n in range(5):
            cask(
                s, (-1.88 + 0.68 * n, 0.0, 1.94), 0.33, 1.10, staves.toned(1.0 + 0.04 * (n % 2)), 90
            )
        for u in (-0.75, 0.15):
            cask(s, (u, 0.0, 0.58), 0.26, 0.86, staves.toned(0.9), 90)
        s.box((1.62, 1.74), (-0.60, 0.60), (1.04, 1.86), bed)
        s.box((1.72, 2.20), (-0.62, 0.62), (1.02, 1.08), BOARDS)
        cushion(s, (1.60, 2.02), (-0.56, 0.56), (1.82, 1.92), Paint((92, 62, 46)))
        s.bar((2.20, -0.60, 1.05), (2.44, -0.60, 1.48), 0.05, bed)
        s.bar((2.20, 0.60, 1.05), (2.44, 0.60, 1.48), 0.05, bed)
        panel(
            s,
            [(2.20, -0.62, 1.05), (2.20, 0.62, 1.05), (2.44, 0.62, 1.48), (2.44, -0.62, 1.48)],
            bed.toned(0.9),
            (-1, 0, 1),
        )
        panel(
            s,
            [(2.21, -0.62, 1.05), (2.21, 0.62, 1.05), (2.45, 0.62, 1.48), (2.45, -0.62, 1.48)],
            bed,
            (1, 0, -1),
        )
        with s.placed(1.82, 0.0, 1.92):
            man(
                s,
                Man(
                    ((86, 70, 60), (60, 66, 80))[k],
                    (74, 68, 64),
                    "bowler",
                    (44, 40, 42),
                    apron=(150, 112, 72),
                    sleeves=(228, 220, 204),
                    hair="black",
                    beard=True,
                    right=(0.30, -0.02, -0.28),
                    left=(0.32, -0.06, -0.32),
                    stout=1.2,
                    seated=True,
                ),
            )
        pole(s, (1.75, 4.80), (0.70, 1.10), wheel)
        reins(s, (2.14, 0.0, 2.32), pair(s, 3.72, names, heavy=True, apart=0.52))


def costers_barrow(s: Scene, look: int = 0) -> None:
    """A costermonger's barrow heaped with fruit or flowers, its seller behind it."""
    k = look % 3
    with s.placed(0.35):
        wood = Paint(((58, 108, 84), (168, 62, 46), (70, 96, 140))[k])
        for side in (-1.0, 1.0):
            spoked(s, (0.10, side * 0.56, 0.42), 0.42, Paint((216, 176, 88)), 10)
            s.bar((-0.95, side * 0.40, 0.70), (0.90, side * 0.40, 0.74), 0.06, wood)
        s.box((-0.62, 0.90), (-0.52, 0.52), (0.78, 0.84), BOARDS)
        for side in (-1.0, 1.0):
            s.box((-0.62, 0.90), (side * 0.52 - 0.025, side * 0.52 + 0.025), (0.84, 1.02), wood)
        s.box((-0.64, -0.59), (-0.52, 0.52), (0.84, 1.02), wood)
        s.box((0.87, 0.92), (-0.52, 0.52), (0.84, 1.02), wood)
        s.bar((-0.60, 0.36, 0.78), (-0.60, 0.36, 0.0), 0.05, wood)
        s.bar((-0.60, -0.36, 0.78), (-0.60, -0.36, 0.0), 0.05, wood)
        goods: tuple[tuple[RGB, ...], ...] = (
            ((196, 48, 38), (222, 140, 44), (136, 164, 62), (226, 196, 72)),
            ((232, 120, 140), (240, 236, 226), (232, 190, 70), (150, 92, 168)),
            ((224, 138, 42), (236, 204, 84), (190, 54, 42), (110, 148, 62)),
        )
        rng = random.Random(3 + k)
        for i in range(4):
            for j in range(3):
                colour = Paint(goods[k][(i + j) % 4])
                for _ in range(5):
                    ball(
                        s,
                        -0.42 + 0.36 * i + rng.uniform(-0.12, 0.12),
                        -0.32 + 0.32 * j + rng.uniform(-0.1, 0.1),
                        0.94 + rng.uniform(0.0, 0.10),
                        0.085,
                        colour.toned(rng.uniform(0.9, 1.12)),
                        7,
                    )
    with s.placed(-0.95, 0.0, 0.0):
        if k == 1:
            woman(
                s,
                Woman(
                    (96, 84, 110),
                    "plain",
                    None,
                    "bonnet",
                    (206, 186, 150),
                    bodice=(150, 130, 110),
                    apron=(228, 222, 206),
                    shawl=(166, 70, 58),
                    right=(0.40, 0.0, -0.46),
                    left=(0.40, 0.0, -0.46),
                    stride=0.08,
                ),
            )
        else:
            man(
                s,
                Man(
                    (96, 78, 62),
                    (80, 78, 76),
                    "cap",
                    (98, 92, 80),
                    sleeves=(224, 216, 198),
                    scarf=(196, 60, 44),
                    hair="brown",
                    right=(0.40, 0.0, -0.46),
                    left=(0.40, 0.0, -0.46),
                    stride=0.16,
                ),
            )


def handcart(s: Scene, look: int = 0, load: Callable[[Scene], None] | None = None) -> None:
    """A two-wheeled handcart pushed by its man, with sacks and a crate."""
    with s.placed(0.45):
        for side in (-1.0, 1.0):
            spoked(s, (0.0, side * 0.50, 0.46), 0.46, Paint((150, 108, 70)), 10)
            s.bar((-1.05, side * 0.34, 0.78), (0.85, side * 0.34, 0.74), 0.06, OAK)
        s.box((-0.70, 0.85), (-0.46, 0.46), (0.78, 0.84), BOARDS)
        for side in (-1.0, 1.0):
            s.box((-0.70, 0.85), (side * 0.46 - 0.025, side * 0.46 + 0.025), (0.84, 1.04), OAK)
        sack = Paint((206, 188, 146), Stuff.CANVAS)
        for u, v, r in ((-0.38, -0.18, 0.2), (-0.36, 0.22, 0.2), (0.08, -0.02, 0.22)):
            oval(
                s,
                [
                    (0.84, u, r * 0.9, r),
                    (1.04, u, r, r * 1.05),
                    (1.26, u, r * 0.7, r * 0.75),
                    (1.34, u, 0.05, 0.06),
                ],
                sack,
                9,
                (None, sack),
                aside=v,
            )
        s.box((0.36, 0.80), (-0.34, 0.34), (0.84, 1.20), Paint((178, 140, 92), Stuff.PLANKS, 0.18))
        if load is not None:
            load(s)
    with s.placed(-0.95):
        man(
            s,
            Man(
                (112, 84, 62),
                (78, 76, 80),
                "cap",
                (84, 78, 74),
                sleeves=(222, 214, 196),
                apron=(168, 146, 110),
                hair="black",
                right=(0.42, -0.04, -0.46),
                left=(0.42, -0.04, -0.46),
                stride=0.24,
            ),
        )


def milk_float(s: Scene, look: int = 0) -> None:
    """A milk float and pony: a low tub between two tall wheels that the milkman steps in and out
    of from behind, his churns with their brass taps before him."""
    k = look % 2
    paint, wheels, name = (
        ((238, 230, 206), (66, 108, 168), "dun"),
        ((82, 132, 176), (240, 206, 110), "bay"),
    )[k]
    with s.placed(-1.15):
        wheel, gloss = Paint(wheels), sheen(s, paint, 0.6)
        axle(s, -0.06, 0.66, 1.56, wheel, 14)
        profile = [
            (-0.78, 0.46),
            (0.66, 0.46),
            (0.82, 0.96),
            (0.72, 1.20),
            (0.30, 1.02),
            (-0.30, 0.92),
        ]
        flank = [profile[:3] + profile[4:], [profile[2], profile[3], profile[4]]]
        for side in (-1.0, 1.0):
            for outline in flank:
                face = [(u, side * 0.60, z) for u, z in outline]
                panel(s, face, first(gloss, (0, side, 0)), (0, side, 0))
                panel(
                    s,
                    [(u, side * 0.575, z) for u, _, z in face],
                    Paint(paint).toned(0.82),
                    (0, -side, 0),
                )
            ink = Paint((58, 92, 148) if k == 0 else (244, 238, 220))
            lettered(
                s,
                "MILK",
                (0.02, side * 0.61, 0.76),
                (side, 0, 0),
                (0, 0, 1),
                (0.17, 0.22),
                ink,
                0.006,
            )
            with s.thin():
                for a, b in itertools.pairwise(
                    [(-0.78, 0.46), (-0.30, 0.92), (0.30, 1.02), (0.72, 1.20)]
                ):
                    s.bar((a[0], side * 0.605, a[1]), (b[0], side * 0.605, b[1]), 0.04, wheel)
        wrapped(s, [(0.72, 1.20), (0.82, 0.96), (0.66, 0.46)], 0.60, gloss)
        s.box((-0.80, 0.66), (-0.59, 0.59), (0.42, 0.48), BOARDS)
        s.box((-1.02, -0.80), (-0.34, 0.34), (0.30, 0.34), IRONWORK)
        tin, brass = Paint((204, 206, 208)), Paint((222, 182, 92))
        for v in (-0.27, 0.27):
            s.lathe(
                [(0.48, 0.23), (1.14, 0.23), (1.30, 0.13), (1.40, 0.13)], tin, None, (0.34, v), 12
            )
            s.lathe([(1.40, 0.17), (1.46, 0.15)], brass, brass, (0.34, v), 12)
            s.lathe([(0.62, 0.236), (0.68, 0.236)], brass, None, (0.34, v), 12)
        with s.placed(-0.36, 0.0, 0.48):
            man(
                s,
                Man(
                    ((86, 112, 156), (238, 234, 222))[k],
                    (82, 80, 86),
                    ("straw", "cap")[k],
                    ((228, 204, 146), (70, 84, 120))[k],
                    apron=((240, 236, 224), (70, 104, 158))[k],
                    sleeves=(240, 236, 226),
                    hair=("fair", "brown")[k],
                    right=(0.34, -0.02, -0.20),
                    left=(0.34, -0.06, -0.26),
                    stride=0.05,
                ),
            )
        shafts(s, (0.70, 2.70), 0.36, (0.62, 1.12), wheel)
        reins(s, (0.0, 0.0, 1.68), single(s, 2.06, name))


VANS: tuple[tuple[RGB, RGB, RGB, str, str], ...] = (
    ((236, 224, 190), (150, 66, 46), (204, 84, 58), "BREAD", "chestnut"),
    ((70, 112, 84), (238, 206, 118), (238, 198, 88), "GROCER", "black"),
    ((96, 132, 176), (244, 238, 222), (238, 232, 214), "LAUNDRY", "grey"),
)


def tradesmans_van(s: Scene, look: int = 0) -> None:
    """A tradesman's van and horse: a tall box with a bowed roof that shelters its driver too, the
    trade on its sides."""
    k = look % len(VANS)
    paint, ink, wheels, word, name = VANS[k]
    half = 0.66
    with s.placed(-1.25):
        wheel, gloss = Paint(wheels), sheen(s, paint, 0.6)
        axle(s, -0.92, 0.60, 1.58, wheel, 14)
        axle(s, 0.98, 0.46, 1.46, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -0.92, side * 0.60, 0.74, 0.9)
            spring(s, 0.98, side * 0.54, 0.62, 0.8)
        outline = [(-1.42, 0.86), (0.70, 0.86), (0.70, 2.14), (-1.42, 2.14)]
        cabin_side(s, outline, half, gloss)
        wrapped(s, [(-1.42, 0.86), (-1.42, 2.14)], half, gloss)
        wrapped(s, [(0.70, 2.14), (0.70, 0.86)], half, Paint(paint).toned(0.7))
        roof = [
            [
                (u, v * (half + 0.07), z)
                for v, z in ((-1, 2.12), (-0.75, 2.26), (0, 2.34), (0.75, 2.26), (1, 2.12))
            ]
            for u in (-1.48, 1.26)
        ]
        loft(s, roof, Paint((232, 226, 208)), (Paint(paint),) * 2, closed=False)
        under = [(u, v, z - 0.02) for u, v, z in roof[0]], [(u, v, z - 0.02) for u, v, z in roof[1]]
        for a, b in itertools.pairwise(range(5)):
            strip = [under[0][a], under[1][a], under[1][b], under[0][b]]
            panel(s, strip, Paint((150, 142, 126)), (0, 0, -1))
        trim = Paint(ink)
        for side in (-1.0, 1.0):
            out = side * (half + 0.008)
            lettered(
                s,
                word,
                (-0.36, out, 1.62),
                (side, 0, 0),
                (0, 0, 1),
                (1.70 / len(word) / 1.28, 0.36),
                trim,
                0.006,
            )
            with s.thin():
                for z in (0.90, 1.22, 2.08):
                    s.bar((-1.42, out, z), (0.70, out, z), 0.03, trim)
                s.bar((1.20, side * 0.68, 2.14), (1.02, side * 0.62, 1.36), 0.035, trim)
            carriage_lamp(s, 0.78, side * (half + 0.08), 1.44)
        panel(
            s,
            [(-1.43, -0.02, 0.92), (-1.43, 0.02, 0.92), (-1.43, 0.02, 2.10), (-1.43, -0.02, 2.10)],
            trim,
            (-1, 0, 0),
        )
        s.box((0.70, 1.10), (-0.60, 0.60), (0.80, 1.20), Paint(paint).toned(0.9))
        cushion(s, (0.72, 1.06), (-0.50, 0.50), (1.20, 1.30), Paint((104, 66, 52)))
        dash = [
            [(u, v, z) for v in (-0.54, 0.54)] + [(u + 0.04, v, z) for v in (0.54, -0.54)]
            for u, z in ((1.06, 0.80), (1.36, 0.82), (1.50, 1.04), (1.54, 1.34))
        ]
        loft(s, dash, Paint(paint).toned(0.92))
        with s.placed(0.90, 0.0, 1.30):
            man(
                s,
                Man(
                    ((232, 226, 212), (124, 92, 66), (86, 96, 124))[k],
                    (86, 82, 84),
                    ("cap", "bowler", "peaked")[k],
                    ((236, 232, 220), (72, 60, 54), (60, 76, 116))[k],
                    apron=((238, 234, 224), (82, 124, 92), None)[k],
                    hair=("red", "grey", "brown")[k],
                    beard=k == 1,
                    right=(0.32, -0.03, -0.26),
                    left=(0.32, -0.06, -0.32),
                    seated=True,
                ),
            )
        shafts(s, (1.20, 3.12), 0.36, (0.76, 1.14), wheel)
        reins(s, (1.22, 0.0, 1.70), single(s, 2.46, name))


def coal_cart(s: Scene, look: int = 0) -> None:
    """A coalman's trolley and horse, the sacks standing in rows and one on his back."""
    k = look % 2
    with s.placed(-1.20):
        paint = Paint(((76, 112, 92), (160, 62, 50))[k])
        wheel = Paint(((220, 96, 62), (236, 196, 98))[k])
        axle(s, -1.20, 0.48, 1.56, wheel, 12)
        axle(s, 1.00, 0.44, 1.48, wheel, 12)
        for side in (-1.0, 1.0):
            spring(s, -1.20, side * 0.58, 0.62, 0.9)
            spring(s, 1.00, side * 0.56, 0.58, 0.8)
        s.box((-1.80, 1.56), (-0.80, 0.80), (0.78, 0.86), BOARDS, ends=paint)
        for side in (-1.0, 1.0):
            s.box((-1.80, 1.56), (side * 0.80 - 0.03, side * 0.80 + 0.03), (0.74, 0.94), paint)
            s.bar((1.46, side * 0.74, 0.90), (1.46, side * 0.74, 1.90), 0.05, paint)
        s.box(
            (1.43, 1.49),
            (-0.78, 0.78),
            (1.62, 1.94),
            Paint((236, 226, 200)),
            ends=Paint((236, 226, 200)),
        )
        for way in (-1.0, 1.0):
            at: Vec = (1.46 + way * 0.034, 0.0, 1.78)
            lettered(
                s, "COAL", at, (0, -way, 0), (0, 0, 1), (0.22, 0.22), Paint((60, 56, 58)), 0.006
            )
        jute, coal = Paint((122, 104, 80), Stuff.CANVAS), Paint((44, 42, 46), Stuff.COAL)
        for row in range(5):
            for place in range(3):
                if row == 0 and place == 2:
                    continue
                u, v, tall = (
                    -1.50 + 0.52 * row,
                    -0.50 + 0.50 * place,
                    0.64 + 0.05 * ((row + place) % 3),
                )
                oval(
                    s,
                    [
                        (0.86, u, 0.18, 0.20),
                        (0.86 + tall * 0.5, u, 0.20, 0.215),
                        (0.86 + tall, u, 0.17, 0.18),
                    ],
                    jute.toned(0.92 + 0.06 * ((row * 2 + place) % 3)),
                    9,
                    (None, coal),
                    aside=v,
                    squared=0.3,
                )
                egg(s, (u, v, 0.86 + tall), (0.14, 0.15, 0.06), coal, 8, 4)
        names = ("shire", "roan")
        shafts(s, (1.30, 3.36), 0.40, (0.78, 1.14), OAK)
        single(s, 2.66, names[k], heavy=True)
    with s.placed(-1.55, 1.22, turn=4):
        soot: RGB = (84, 78, 78)
        man(
            s,
            Man(
                soot,
                (70, 66, 68),
                "cap",
                (58, 54, 54),
                skin=1,
                hair="black",
                sleeves=(170, 160, 146),
                scarf=(176, 58, 50),
                right=(0.10, -0.06, 0.22),
                left=HIP,
                stride=0.2,
            ),
        )
        sack_on(s, (112, 96, 74))


def living_wagon(s: Scene, look: int = 0) -> None:
    """A showman's living wagon on its way to the next fair, after the Reading wagons of the
    1880s: walls leaning out to the eaves, a bowed roof with a stove pipe, shutters and gilding."""
    k = look % 2
    paint, trim, roof_colour, name = (
        ((60, 124, 92), (240, 200, 96), (206, 84, 62), "piebald"),
        ((178, 56, 52), (244, 214, 130), (84, 128, 116), "dun"),
    )[k]
    with s.placed(-1.40):
        wheel, gilt, gloss = Paint(trim), Paint(trim), sheen(s, paint, 0.55)
        axle(s, -1.05, 0.64, 1.60, wheel, 14)
        axle(s, 1.02, 0.50, 1.46, wheel, 12)
        low, high, narrow, wide = 0.88, 2.16, 0.62, 0.92
        for side in (-1.0, 1.0):
            spring(s, -1.05, side * 0.56, 0.78, 0.9)
            wall = [
                (-1.50, side * narrow, low),
                (1.28, side * narrow, low),
                (1.28, side * wide, high),
                (-1.50, side * wide, high),
            ]
            way = (0.0, side * (high - low), -(wide - narrow))
            panel(s, wall, first(gloss, unit(way)), way)

            def spot(u: float, z: float, off: float, side: float = side) -> Vec:
                share = (z - low) / (high - low)
                return u, side * (narrow + (wide - narrow) * share + off), z

            with s.thin():
                for n in range(8):
                    u = -1.50 + 2.78 * n / 7
                    s.bar(spot(u, low, 0.012), spot(u, high, 0.012), 0.032, gilt)
                for z in (low + 0.02, 1.32, high - 0.03):
                    s.bar(spot(-1.50, z, 0.014), spot(1.28, z, 0.014), 0.036, gilt)
            for a in (-0.66, 0.42):
                window = [
                    spot(a, 1.44, 0.016),
                    spot(a + 0.42, 1.44, 0.016),
                    spot(a + 0.42, 1.96, 0.016),
                    spot(a, 1.96, 0.016),
                ]
                panel(s, window, Paint((206, 222, 226)), way)
                for leaf in (a - 0.20, a + 0.42):
                    shut = [
                        spot(leaf, 1.42, 0.03),
                        spot(leaf + 0.20, 1.42, 0.03),
                        spot(leaf + 0.20, 1.98, 0.03),
                        spot(leaf, 1.98, 0.03),
                    ]
                    panel(s, shut, Paint(roof_colour), way)
        for u, way in ((-1.50, -1.0), (1.28, 1.0)):
            end = [(u, -narrow, low), (u, narrow, low), (u, wide, high), (u, -wide, high)]
            panel(s, end, first(gloss, (way, 0, 0)), (way, 0, 0))
            bow = [
                (u, wide * v, z)
                for v, z in (
                    (-1, high),
                    (-0.7, high + 0.24),
                    (0, high + 0.36),
                    (0.7, high + 0.24),
                    (1, high),
                )
            ]
            panel(s, bow, gilt, (way, 0, 0))
        panel(
            s,
            [(1.29, -0.30, low), (1.29, 0.30, low), (1.29, 0.30, 2.06), (1.29, -0.30, 2.06)],
            Paint(roof_colour),
            (1, 0, 0),
        )
        panel(
            s,
            [(-1.51, -0.28, 1.40), (-1.51, 0.28, 1.40), (-1.51, 0.28, 1.96), (-1.51, -0.28, 1.96)],
            Paint((206, 222, 226)),
            (-1, 0, 0),
        )
        roof = [
            [
                (u, (wide + 0.10) * v, z)
                for v, z in (
                    (-1, high - 0.02),
                    (-0.72, high + 0.28),
                    (0, high + 0.41),
                    (0.72, high + 0.28),
                    (1, high - 0.02),
                )
            ]
            for u in (-1.66, 1.70)
        ]
        loft(s, roof, Paint(roof_colour).toned(0.95), closed=False)
        under = [[(u, v * 0.99, z - 0.04) for u, v, z in rib] for rib in roof]
        for a, b in itertools.pairwise(range(5)):
            strip = [under[0][a], under[1][a], under[1][b], under[0][b]]
            panel(s, strip, Paint(roof_colour).toned(0.55), (0, 0, -1))
        s.lathe(
            [(high + 0.30, 0.06), (high + 0.80, 0.06), (high + 0.82, 0.10), (high + 0.90, 0.03)],
            IRONWORK,
            None,
            (-0.40, 0.42),
            8,
        )
        # The porch, its steps stowed and the driver sitting on it.
        s.box((1.28, 1.72), (-0.56, 0.56), (0.82, 0.90), BOARDS)
        for side in (-1.0, 1.0):
            s.bar((1.64, side * 0.56, 0.90), (1.64, side * 0.88, high), 0.045, gilt)
        with s.placed(1.42, 0.24, 0.96):
            man(
                s,
                Man(
                    (88, 82, 92),
                    (104, 90, 72),
                    "straw" if k else "bowler",
                    (214, 188, 128) if k else (74, 60, 54),
                    waistcoat=(206, 80, 62),
                    sleeves=(236, 228, 208),
                    scarf=(232, 184, 72),
                    hair="black",
                    right=(0.32, -0.03, -0.26),
                    left=(0.32, -0.06, -0.32),
                    seated=True,
                ),
            )
        s.lathe([(0.34, 0.15), (0.62, 0.17)], Paint((196, 198, 200)), None, (-0.1, 0.0), 10)
        shafts(s, (1.20, 3.40), 0.38, (0.80, 1.14), OAK)
        reins(s, (1.76, 0.24, 1.40), single(s, 2.72, name, heavy=True))


def on_horseback(s: Scene, look: int = 0) -> None:
    """Someone out on horseback: a gentleman, a farmer on his way to market or a lady riding
    side-saddle in her habit."""
    k = look % 3
    horse(s, ("chestnut", "dun", "grey")[k], walking=True)
    strap = Paint((62, 44, 36))
    with s.thin():
        saddle = barrel(
            ((-0.22, 1.20, 0.30, 0.33), (0.06, 1.18, 0.295, 0.325), (0.20, 1.20, 0.29, 0.335))
        )
        loft(s, saddle, Paint((116, 70, 46)))
        for side in (-1.0, 1.0):
            s.bar((0.98, side * 0.09, 2.06), (1.30, side * 0.066, 1.60), 0.022, strap)
            s.rope((1.28, side * 0.07, 1.64), (0.40, side * 0.08, 1.98), 0.02, strap)
        band = barrel(((1.215, 1.735, 0.078, 0.112), (1.245, 1.70, 0.074, 0.106)), -46)
        loft(s, band, strap)
        if k == 2:
            habit = Paint((74, 92, 140))
            folds = [
                (0.78, 0.20, 0.17, 0.10),
                (1.20, 0.18, 0.24, 0.13),
                (1.56, 0.06, 0.24, 0.22),
                (1.72, -0.02, 0.10, 0.125),
            ]
            oval(s, folds, habit, 12, (habit.toned(0.6), None), aside=-0.22)
        else:
            cloth = Paint(((232, 224, 204), (112, 100, 78))[k])
            boot = Paint((70, 50, 42))
            for side in (-1.0, 1.0):
                hip, knee = (-0.04, side * 0.16, 1.58), (0.26, side * 0.36, 1.30)
                limb(s, (hip, knee), (0.115, 0.085), cloth, 8, ends=True)
                limb(s, (knee, (0.14, side * 0.38, 0.86)), (0.078, 0.055), boot, 8, ends=True)
                egg(s, (0.22, side * 0.38, 0.82), (0.14, 0.05, 0.05), boot, 8, 4)
    with s.placed(-0.04, 0.0, 0.66):
        hold: Vec = (0.36, -0.06, -0.14)
        if k == 2:
            from_the_waist(
                s,
                Woman(
                    (74, 92, 140),
                    "waist",
                    hat="top",
                    hat_colour=(58, 60, 72),
                    ribbon=(232, 226, 214),
                    hair="red",
                    collar=(236, 230, 216),
                    right=hold,
                    left=hold,
                ),
            )
        else:
            from_the_hips(
                s,
                Man(
                    ((148, 58, 54), (124, 104, 76))[k],
                    cloth.colour,
                    ("top", "straw")[k],
                    ((50, 48, 56), (222, 196, 132))[k],
                    waistcoat=((238, 232, 218), (166, 76, 56))[k],
                    skirts=0.2,
                    flare=0.05,
                    hair=("brown", "grey")[k],
                    beard=k == 1,
                    right=hold,
                    left=hold,
                ),
            )
