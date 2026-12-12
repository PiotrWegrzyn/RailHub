"""What stands and lies in town parks as lit models in metres (railroads.ui.pixel.art.lit_scene):
gravel walks, a bandstand with its band playing, statues, rose beds, swans on their pond, picnics
and croquet on the grass, gardeners and a palm house.

Each stands round its own middle facing along u, v running to its right, at its true size."""

import itertools
import math
import random
from dataclasses import replace

from railroads.ui.pixel.art.figures import (
    CLASPED,
    HANGING,
    Man,
    Woman,
    bent,
    child,
    kneeling,
    man,
    woman,
)
from railroads.ui.pixel.art.garden_beds import PETALS, SOIL
from railroads.ui.pixel.art.garden_folk import GARDENERS
from railroads.ui.pixel.art.harbour import ball
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff
from railroads.ui.pixel.art.plot_benches import GENTLEMAN, LADY
from railroads.ui.pixel.art.street_parts import egg, limb, loft, oval, ring, sheet

GRAVEL = Paint((204, 190, 160), Stuff.GRAVEL)
EDGING = Paint((150, 138, 108))
WHITE = Paint((238, 235, 225))
PALE = Paint((212, 206, 190))
STONE = Paint((204, 196, 178), Stuff.ASHLAR)
IRON = Paint((52, 58, 56))
BRASS = Paint((222, 182, 88))
WOOD = Paint((206, 170, 116))

# How far from the middle of a park its round walk runs, how wide the walks are, and how far one in
# from a gate runs.
ROUND, WALK, GATE_WALK = 12.6, 2.3, 16.6


def round_walk(s: Scene, look: int = 0) -> None:
    """The gravel walk round the middle of a park."""
    with s.lying():
        for far, half, z, paint in (
            (ROUND, WALK / 2 + 0.14, 0.002, EDGING),
            (ROUND, WALK / 2, 0.005, GRAVEL),
        ):
            outer, inner = (
                ring((0, 0, z), (far + half,) * 2, 48),
                ring((0, 0, z), (far - half,) * 2, 48),
            )
            for k in range(48):
                n = (k + 1) % 48
                s.face([outer[k], outer[n], inner[n], inner[k]], paint, (0, 0, 1), (1, 0, 0))


def gate_walk(s: Scene, look: int = 0) -> None:
    """A gravel walk along u from a gate to the round one."""
    _strip(s, GATE_WALK / 2, WALK / 2)


def _strip(s: Scene, a: float, b: float) -> None:
    with s.lying():
        for grown, z, paint in ((0.14, 0.003, EDGING), (0.0, 0.006, GRAVEL)):
            s.face(
                [(-a, -b - grown, z), (a, -b - grown, z), (a, b + grown, z), (-a, b + grown, z)],
                paint,
                (0, 0, 1),
            )


def gravel_place(s: Scene, look: int = 0) -> None:
    """A round place of gravel for something to stand on."""
    with s.lying():
        s.face(ring((0, 0, 0.003), (4.14, 4.14), 36), EDGING, (0, 0, 1), (1, 0, 0))
        s.face(ring((0, 0, 0.006), (4.0, 4.0), 36), GRAVEL, (0, 0, 1), (1, 0, 0))


BANDSMAN = Man(
    (44, 58, 100),
    (42, 46, 66),
    hat="peaked",
    hat_colour=(44, 58, 100),
    belt=(232, 226, 210),
    right=(0.30, -0.02, -0.10),
    left=(0.30, -0.02, -0.14),
    stride=0.04,
)


def bandstand(s: Scene, look: int = 0) -> None:
    """A bandstand, eight slender posts with lace between them under a tent of a roof, and its band
    playing."""
    roof = Paint(
        ((106, 138, 120), (172, 78, 62))[look % 2], (Stuff.COPPER, Stuff.SHINGLES)[look % 2]
    )
    radius, floor, eaves = 2.5, 0.85, 3.6
    s.lathe([(0, radius + 0.16), (floor - 0.1, radius + 0.1)], STONE, sides=8)
    s.lathe(
        [(floor - 0.1, radius + 0.24), (floor, radius + 0.24)],
        PALE,
        Paint((186, 150, 106), Stuff.PLANKS, 0.2),
        sides=8,
    )
    corners = [
        (radius * math.cos(math.tau * k / 8), radius * math.sin(math.tau * k / 8)) for k in range(8)
    ]
    green = Paint((64, 104, 84))
    for k, (u, v) in enumerate(corners):
        s.lathe(
            [(floor, 0.1), (floor + 0.3, 0.1), (floor + 0.36, 0.055), (eaves, 0.05)],
            WHITE,
            at=(u, v),
            sides=7,
        )
        x, y = corners[(k + 1) % 8]
        if k != 0:
            for z in (floor + 0.22, floor + 0.86):
                s.bar((u, v, z), (x, y, z), 0.05, green)
            for n in range(1, 8):
                t = n / 8
                s.bar(
                    (u + (x - u) * t, v + (y - v) * t, floor + 0.22),
                    (u + (x - u) * t, v + (y - v) * t, floor + 0.86),
                    0.028,
                    WHITE,
                )
        for n in range(5):
            # Lace hanging from the eaves in an arch between the posts.
            t0, t1 = n / 5, (n + 1) / 5
            drop = [0.14 + 0.42 * abs(2 * t - 1) ** 2.2 for t in (t0, t1)]
            a, b = (u + (x - u) * t0, v + (y - v) * t0), (u + (x - u) * t1, v + (y - v) * t1)
            sheet(
                s, [(*a, eaves), (*b, eaves), (*b, eaves - drop[1]), (*a, eaves - drop[0])], WHITE
            )
    s.lathe([(eaves, radius + 0.5), (eaves + 0.14, radius + 0.5)], WHITE, sides=8)
    profile = [
        (eaves + 0.14, radius + 0.46),
        (eaves + 0.5, radius * 0.74),
        (eaves + 1.1, radius * 0.4),
        (eaves + 1.5, 0.42),
    ]
    s.lathe(profile, roof, sides=8)
    s.lathe(
        [
            (eaves + 1.5, 0.36),
            (eaves + 1.95, 0.34),
            (eaves + 2.0, 0.5),
            (eaves + 2.35, 0.14),
            (eaves + 2.8, 0.03),
        ],
        roof.toned(1.05),
        sides=8,
    )
    ball(s, 0, 0, eaves + 2.86, 0.1, BRASS, 7)
    for k in range(3):
        s.box(
            (radius + 0.1 + 0.28 * k, radius + 0.4 + 0.28 * k),
            (0.45, 1.45),
            (0, floor - 0.28 * (k + 1)),
            STONE,
        )
    for k in range(6):
        a = math.tau * (k + 0.5) / 6 + 0.3
        with s.placed(1.35 * math.cos(a), 1.35 * math.sin(a), floor, math.degrees(a) + 180):
            hands = man(s, BANDSMAN)
            u, v, z = hands["right"]
            with s.thin():
                if k % 3 == 0:
                    limb(s, ((0.1, 0, 1.56), (u + 0.2, 0, z + 0.05)), (0.02, 0.03), BRASS, 6)
                    s.lathe(
                        [(z - 0.02, 0.05), (z + 0.34, 0.15)],
                        BRASS,
                        BRASS.toned(0.6),
                        at=(u + 0.12, 0.1),
                        sides=9,
                    )
                elif k % 3 == 1:
                    s.lathe(
                        [(1.0, 0.24), (1.3, 0.24)],
                        Paint((190, 56, 50)),
                        WHITE,
                        at=(0.36, 0),
                        sides=12,
                    )
                else:
                    limb(
                        s,
                        ((0.1, 0, 1.54), (0.4, 0, 1.3), (0.62, 0, 1.36)),
                        (0.018, 0.03, 0.09),
                        BRASS,
                        7,
                        True,
                    )
    with s.placed(0, 0, floor, 20):
        man(s, replace(BANDSMAN, right=(0.2, 0.2, 0.2), left=(0.3, 0.16, 0.06)))


def statue(s: Scene, look: int = 0) -> None:
    """A marble nymph with a jar, or a poet in bronze, on a pedestal among flowers."""
    marble = (Paint((226, 222, 212)), Paint((98, 128, 108), Stuff.COPPER))[look % 2]
    rng = random.Random(400 + look)
    s.lathe([(0, 1.25), (0.14, 1.2)], SOIL, SOIL, sides=18)
    for k in range(26):
        a = math.tau * k / 26
        far = 1.05 if k % 2 else 0.84
        ball(
            s,
            far * math.cos(a),
            far * math.sin(a),
            0.24,
            0.15,
            Paint((90, 130, 62)).toned(rng.uniform(0.85, 1.1)),
            6,
        )
        bloom = Paint(PETALS[(look * 2 + k % 2) % 6])
        for _ in range(2):
            ball(
                s,
                far * math.cos(a) + rng.uniform(-0.08, 0.08),
                far * math.sin(a) + rng.uniform(-0.08, 0.08),
                0.38,
                0.06,
                bloom,
                5,
            )
    s.box((-0.55, 0.55), (-0.55, 0.55), (0.1, 0.32), PALE)
    s.box((-0.42, 0.42), (-0.42, 0.42), (0.32, 1.35), STONE)
    s.box((-0.52, 0.52), (-0.52, 0.52), (1.35, 1.48), PALE)
    with s.placed(0, 0, 1.48, scale=1.12):
        if look % 2:
            man(
                s,
                Man(
                    marble.colour,
                    marble.colour,
                    skirts=0.5,
                    right=(0.24, 0.06, -0.06),
                    left=(-0.1, 0.06, -0.48),
                    stride=0.12,
                    shoes=marble.colour,
                ),
            )
        else:
            oval(
                s,
                [
                    (0.02, -0.02, 0.24, 0.24),
                    (0.5, -0.02, 0.18, 0.2),
                    (0.92, 0, 0.15, 0.17),
                    (1.1, 0, 0.11, 0.13),
                    (1.3, 0.01, 0.12, 0.16),
                    (1.42, 0, 0.08, 0.14),
                    (1.48, 0, 0.05, 0.06),
                ],
                marble,
                12,
                (marble, marble),
            )
            egg(s, (0.02, 0, 1.62), (0.09, 0.08, 0.115), marble, 9, 6)
            egg(s, (-0.08, 0, 1.66), (0.06, 0.06, 0.06), marble.toned(0.94), 7, 4)
            limb(
                s,
                ((0, 0.16, 1.4), (0.02, 0.32, 1.56), (0.0, 0.2, 1.84)),
                (0.05, 0.042, 0.036),
                marble,
                7,
                True,
            )
            limb(
                s,
                ((0, -0.16, 1.4), (0.1, -0.26, 1.16), (0.2, -0.16, 1.02)),
                (0.05, 0.042, 0.036),
                marble,
                7,
                True,
            )
            s.lathe(
                [(1.74, 0.06), (1.9, 0.14), (2.06, 0.07), (2.12, 0.1)],
                marble,
                marble.toned(0.7),
                at=(-0.02, 0.2),
                sides=9,
            )


def rose_bed(s: Scene, look: int = 0) -> None:
    """A long bed of standard roses over a carpet of low flowers, edged with clipped box."""
    rng = random.Random(420 + look)
    a, b = 0.85, 3.1
    s.box((-a, a), (-b, b), (0, 0.1), Paint((86, 66, 48)), SOIL)
    box = Paint((62, 98, 52), Stuff.LEAVES)
    for u0, u1, v0, v1 in (
        (-a, a, -b, -b + 0.2),
        (-a, a, b - 0.2, b),
        (-a, -a + 0.2, -b, b),
        (a - 0.2, a, -b, b),
    ):
        s.box((u0, u1), (v0, v1), (0.0, 0.3), box, box.toned(1.15))
    green = Paint((86, 124, 62))
    low = Paint(PETALS[(look + 1) % 6])
    with s.thin():
        for i, j in itertools.product(range(4), range(16)):
            u, v = -a + 0.36 + 0.32 * i, -b + 0.38 + 0.36 * j
            ball(s, u, v, 0.18, 0.15, green.toned(rng.uniform(0.85, 1.1)), 6)
            for _ in range(2):
                ball(
                    s,
                    u + rng.uniform(-0.12, 0.12),
                    v + rng.uniform(-0.12, 0.12),
                    0.32,
                    0.055,
                    low.toned(rng.uniform(0.92, 1.08)),
                    5,
                )
        for k in range(6):
            v = -b + 0.62 + 1.0 * k
            s.bar((0, v, 0), (0, v, 1.1), 0.05, Paint((112, 88, 62)))
            egg(s, (0, v, 1.3), (0.34, 0.34, 0.3), green, 10, 6)
            bloom = Paint(PETALS[(look + k % 2 * 3) % 6])
            for n in range(17):
                t, z = 2.4 * n, 1 - 2 * (n + 0.5) / 17
                far = math.sqrt(max(0, 1 - z * z))
                ball(
                    s,
                    0.33 * far * math.cos(t),
                    v + 0.33 * far * math.sin(t),
                    1.3 + 0.29 * z,
                    0.07,
                    bloom.toned(rng.uniform(0.9, 1.08)),
                    6,
                )


def swans(s: Scene, look: int = 0) -> None:
    """A pair of swans on the water, grey cygnets after them."""
    white = Paint((246, 244, 236))
    for u, v, turn in ((0.0, -0.5, 12), (-0.6, 1.0, -8)):
        with s.placed(u, v, 0, turn):
            with s.lying(), s.shadeless():
                rim, low = (
                    ring((0, 0, 0.003), (0.78, 0.6), 18),
                    ring((0, 0, 0.003), (0.73, 0.55), 18),
                )
                loft(s, [rim, low], Paint((170, 192, 192)))
            with s.thin():
                egg(s, (0, 0, 0.14), (0.48, 0.25, 0.2), white, 12, 7)
                for side in (-1, 1):
                    egg(s, (-0.12, side * 0.13, 0.28), (0.36, 0.1, 0.16), white.toned(0.97), 9, 5)
                egg(s, (-0.46, 0, 0.26), (0.14, 0.09, 0.07), white, 7, 4)
                neck = (
                    (0.34, 0, 0.2),
                    (0.5, 0, 0.42),
                    (0.42, 0, 0.68),
                    (0.46, 0, 0.86),
                    (0.56, 0, 0.9),
                )
                limb(s, neck, (0.1, 0.068, 0.055, 0.052, 0.05), white, 8, True)
                egg(s, (0.58, 0, 0.9), (0.085, 0.055, 0.058), white, 8, 5)
                s.bar((0.64, 0, 0.89), (0.78, 0, 0.83), 0.05, Paint((222, 124, 46)), 0.03)
                ball(s, 0.65, 0, 0.92, 0.026, IRON, 5)
    for k in range(3):
        with s.placed(-1.35 - 0.42 * k, 0.1 + 0.3 * (k % 2), 0, 10), s.thin():
            grey = Paint((166, 160, 152))
            egg(s, (0, 0, 0.07), (0.17, 0.1, 0.09), grey, 8, 4)
            limb(s, ((0.12, 0, 0.1), (0.17, 0, 0.26)), (0.04, 0.032), grey, 6, True)
            egg(s, (0.19, 0, 0.28), (0.05, 0.035, 0.035), grey, 6, 4)


def picnic(s: Scene, look: int = 0) -> None:
    """A picnic on a checked cloth: a basket, a pie and bottles, and two people and a child round
    it."""
    one, two = (((208, 74, 66), (240, 234, 220)), ((82, 112, 164), (240, 234, 220)))[look % 2]
    with s.lying():
        for i, j in itertools.product(range(6), range(6)):
            u, v = -0.9 + 0.3 * i, -0.9 + 0.3 * j
            s.face(
                [(u, v, 0.02), (u + 0.3, v, 0.02), (u + 0.3, v + 0.3, 0.02), (u, v + 0.3, 0.02)],
                Paint((one, two)[(i + j) % 2]),
                (0, 0, 1),
            )
    wicker = Paint((188, 148, 92), Stuff.PLANKS, 0.07)
    s.box((-0.32, 0.08), (-0.6, -0.2), (0.02, 0.3), wicker)
    s.box((-0.34, 0.1), (-0.62, -0.18), (0.3, 0.35), wicker.toned(0.85))
    s.lathe([(0.02, 0.18), (0.1, 0.2)], WHITE, Paint((212, 156, 88)), at=(0.35, 0.1), sides=11)
    with s.thin():
        for u, v, colour in ((0.1, 0.45, (72, 96, 62)), (0.24, 0.52, (124, 58, 52))):
            s.lathe(
                [(0.02, 0.05), (0.24, 0.05), (0.32, 0.02), (0.4, 0.02)],
                Paint(colour),
                at=(u, v),
                sides=7,
            )
        for k in range(5):
            ball(
                s, -0.3 + 0.08 * (k % 3), 0.3 + 0.08 * (k // 3), 0.08, 0.05, Paint((204, 48, 40)), 6
            )
    lady = replace(
        LADY,
        seated=False,
        dress=((128, 156, 196), (214, 150, 160))[look % 2],
        cut="plain",
        hat="straw",
        hat_colour=(228, 204, 146),
    )
    with s.placed(-0.2, 1.35, 0, -84):
        kneeling(s, lady, 12)
    with s.placed(0.1, -1.4, 0, 88):
        kneeling(
            s,
            replace(
                GENTLEMAN,
                seated=False,
                coat=((150, 132, 104), (96, 112, 92))[look % 2],
                hat="straw",
                hat_colour=(222, 196, 134),
                right=(0.34, 0, -0.3),
            ),
            8,
        )
    with s.placed(1.5, 0.1, 0, 186):
        girl = Woman(
            (238, 206, 130),
            "full",
            hair="fair",
            locks="plaits",
            stockings=(240, 236, 226),
            right=CLASPED,
            left=HANGING,
        )
        child(s, lambda one_: woman(one_, girl), 0.62)


def croquet(s: Scene, look: int = 0) -> None:
    """Croquet: hoops and coloured balls on the lawn, a lady at the stroke and a gentleman
    watching."""
    with s.thin():
        for u, v, turn in ((1.6, -1.1, 0), (0.4, 1.7, 60), (-1.5, -0.4, 20)):
            with s.placed(u, v, 0, turn):
                for side in (-0.17, 0.17):
                    s.bar((0, side, 0), (0, side, 0.4), 0.035, WHITE)
                s.bar((0, -0.185, 0.4), (0, 0.185, 0.4), 0.035, WHITE)
        s.bar((2.2, 0.8, 0), (2.2, 0.8, 0.9), 0.06, WHITE)
        for k, colour in enumerate(((204, 52, 48), (58, 98, 158), (240, 200, 70), (44, 44, 48))):
            s.bar((2.2, 0.8, 0.42 + 0.11 * k), (2.2, 0.8, 0.5 + 0.11 * k), 0.068, Paint(colour))
        for u, v, colour in (
            (0.75, -0.1, (204, 52, 48)),
            (1.35, -0.8, (58, 98, 158)),
            (-0.8, 0.9, (240, 200, 70)),
            (1.9, 0.5, (44, 44, 48)),
        ):
            ball(s, u, v, 0.09, 0.09, Paint(colour), 8)
    player = replace(
        LADY,
        seated=False,
        dress=((150, 182, 206), (226, 190, 130))[look % 2],
        cut="bell",
        hat="straw",
        hat_colour=(230, 208, 150),
        right=(0.30, -0.06, -0.36),
        left=(0.32, -0.08, -0.26),
    )
    with s.placed(0.0, -0.1, 0, 0):
        hands = bent(s, player, 14)
        _mallet(s, hands["right"], (0.52, 0.0, 0.1))
    with s.placed(-0.6, 1.9, 0, -50):
        hands = man(
            s,
            replace(
                GENTLEMAN,
                seated=False,
                coat=(196, 184, 156),
                hat="straw",
                hat_colour=(230, 208, 150),
                right=(0.14, 0.12, -0.46),
                left=HANGING,
            ),
        )
        u, v, z = hands["right"]
        _mallet(s, (u, v, z), (u + 0.06, v + 0.02, 0.08))


def _mallet(s: Scene, hand: tuple[float, float, float], head: tuple[float, float, float]) -> None:
    with s.thin():
        s.bar(hand, head, 0.03, WOOD)
        s.bar(
            (head[0] - 0.13, head[1], head[2]),
            (head[0] + 0.13, head[1], head[2]),
            0.09,
            Paint((146, 96, 60)),
        )


def mowing(s: Scene, look: int = 0) -> None:
    """A park gardener pushing a mower, clippings flying into its box."""
    who = replace(
        GARDENERS[look % 3], right=(0.42, -0.04, -0.34), left=(0.42, -0.04, -0.34), stride=0.24
    )
    hands = bent(s, who, 12)
    green, steel = Paint((64, 104, 72)), Paint((158, 164, 170))
    u, v, z = hands["right"]
    with s.thin():
        for side in (-1, 1):
            s.bar((u, v * side, z), (1.25, 0.24 * side, 0.26), 0.035, Paint((178, 138, 90)))
        s.bar((u, -v, z), (u, v, z), 0.04, Paint((178, 138, 90)))
    for side in (-0.34, 0.34):
        turns = [
            (
                1.32 + 0.22 * math.cos(math.tau * k / 14),
                side,
                0.22 + 0.22 * math.sin(math.tau * k / 14),
            )
            for k in range(14)
        ]
        s.face(turns, green, (0, side, 0))
        s.face(turns, green, (0, -side, 0))
    limb(s, ((1.32, -0.32, 0.2), (1.32, 0.32, 0.2)), (0.15, 0.15), steel, 9, True)
    s.box((1.55, 2.05), (-0.36, 0.36), (0.08, 0.4), green, Paint((132, 168, 84)))


def palm_house(s: Scene, look: int = 0) -> None:
    """A small palm house of white iron and glass, a dome over its middle, palms inside."""
    glass, frame = Paint((236, 238, 232), Stuff.GLAZED, 0.55, 0.6), WHITE
    a, b, eaves = 2.3, 4.6, 2.3
    s.box((-a - 0.12, a + 0.12), (-b - 0.12, b + 0.12), (0, 0.5), STONE)
    s.box((-a, a), (-b, b), (0.5, eaves), glass)
    for v0, v1 in ((-b, -1.6), (1.6, b)):
        with s.placed(turn=90):
            s.gable((v0, v1), (-a, a), (eaves, eaves + 1.35), glass, glass, 0.08, 0.06, 0.05)
    s.box((-a - 0.3, a + 0.3), (-1.75, 1.75), (0.5, eaves + 0.7), glass)
    s.box((-a - 0.4, a + 0.4), (-1.85, 1.85), (eaves + 0.7, eaves + 0.84), frame)
    profile = [
        (eaves + 0.84, 2.25),
        (eaves + 1.5, 2.05),
        (eaves + 2.2, 1.55),
        (eaves + 2.75, 0.85),
        (eaves + 2.95, 0.3),
    ]
    s.lathe(profile, glass, frame, sides=16)
    s.lathe([(eaves + 2.95, 0.3), (eaves + 3.25, 0.26), (eaves + 3.6, 0.03)], frame, sides=10)
    for k in range(16):
        t = math.tau * k / 16
        for (z0, r0), (z1, r1) in itertools.pairwise(profile):
            s.bar(
                (r0 * math.cos(t), r0 * math.sin(t), z0),
                (r1 * math.cos(t), r1 * math.sin(t), z1),
                0.06,
                frame,
            )
    s.box((a + 0.3, a + 0.36), (-0.6, 0.6), (0.1, 2.2), frame)
    s.box((a + 0.36, a + 0.38), (-0.5, 0.5), (0.3, 2.05), Paint((120, 146, 148)))
    for k in range(2):
        s.box((a + 0.3, a + 1.0 - 0.3 * k), (-0.9, 0.9), (0, 0.16 * (k + 1)), STONE)


# By the water.


def rowing_boat(s: Scene, look: int = 0) -> None:
    """A rowing boat drawn up on the bank, its oars across the thwarts."""
    outside = Paint(((62, 104, 142), (168, 64, 52), (76, 112, 80))[look % 3], Stuff.PLANKS, 0.16)
    inside = Paint((206, 172, 120), Stuff.PLANKS, 0.14)
    stations = (
        (-1.5, 0.42, 0.34),
        (-0.9, 0.56, 0.32),
        (0.0, 0.62, 0.32),
        (0.9, 0.46, 0.36),
        (1.5, 0.2, 0.44),
        (1.75, 0.02, 0.52),
    )
    with s.placed(0, 0, 0.02, 0, roll=9):
        hull = [
            [(u, -w, z), (u, -w * 0.72, 0.1), (u, 0, 0.0), (u, w * 0.72, 0.1), (u, w, z)]
            for u, w, z in stations
        ]
        for one, two in itertools.pairwise(hull):
            for k in range(4):
                corners = [one[k], two[k], two[k + 1], one[k + 1]]
                out = (0, (k - 1.5), -0.8)
                s.face(corners, outside, out)
                s.face(
                    [(u, v * 0.94, z + 0.03) for u, v, z in corners], inside, (0, (1.5 - k), 0.8)
                )
        s.face(hull[0], outside, (-1, 0, 0))
        for side in (0, 4):
            for one, two in itertools.pairwise(hull):
                s.bar(one[side], two[side], 0.06, inside.toned(0.8))
        for u, half in ((-0.95, 0.5), (0.05, 0.56), (0.85, 0.44)):
            s.box((u - 0.13, u + 0.13), (-half, half), (0.24, 0.28), inside)
        for v in (-0.16, 0.14):
            s.bar((-1.4, v, 0.34), (1.2, v * 1.6, 0.36), 0.045, WOOD)
            s.box((-1.75, -1.35), (v - 0.06, v + 0.06), (0.32, 0.35), WOOD)


def angler(s: Scene, look: int = 0) -> None:
    """Someone fishing from a stool, the rod out over the water and a basket beside."""
    who = (
        Man(
            (104, 110, 78),
            (96, 84, 68),
            hat="straw",
            hat_colour=(214, 188, 128),
            seated=True,
            beard=True,
            hair="grey",
            right=(0.34, -0.06, -0.26),
            left=(0.34, -0.06, -0.3),
        ),
        Man(
            (86, 104, 132),
            (110, 98, 84),
            hat="cap",
            hat_colour=(96, 84, 72),
            seated=True,
            hair="fair",
            right=(0.34, -0.06, -0.26),
            left=(0.34, -0.06, -0.3),
        ),
    )[look % 2]
    s.box((-0.2, 0.2), (-0.2, 0.2), (0.36, 0.42), WOOD)
    for u, v in itertools.product((-0.16, 0.16), (-0.16, 0.16)):
        s.bar((u, v, 0), (u, v, 0.38), 0.04, WOOD.toned(0.85))
    with s.placed(0, 0, 0.42):
        man(s, who)
    with s.thin():
        limb(
            s,
            ((0.2, 0, 0.82), (1.5, 0, 1.5), (3.0, 0, 1.86)),
            (0.02, 0.014, 0.006),
            Paint((176, 136, 84)),
            5,
        )
        s.bar((3.0, 0, 1.86), (3.2, 0, 0.02), 0.008, Paint((226, 226, 220)))
        ball(s, 3.2, 0, 0.04, 0.05, Paint((214, 60, 50)), 6)
    wicker = Paint((188, 148, 92), Stuff.PLANKS, 0.07)
    oval(
        s,
        [(0, 0.1, 0.2, 0.16), (0.3, 0.1, 0.22, 0.18)],
        wicker,
        10,
        (None, wicker.toned(0.7)),
        aside=0.62,
    )


def at_the_wash(s: Scene, look: int = 0) -> None:
    """Two women washing linen on a board at the water's edge, baskets behind them."""
    for k, (v, dress) in enumerate(((-0.55, (112, 132, 166)), (0.6, (168, 100, 84)))):
        who = Woman(
            dress,
            "plain",
            hat="scarf",
            hat_colour=((236, 230, 214), (226, 190, 110))[k],
            hair=("brown", "black")[(k + look) % 2],
            right=(0.40, -0.04, -0.40),
            left=(0.40, -0.04, -0.44),
        )
        with s.placed(0, v):
            kneeling(s, who, 34)
            s.box((0.4, 1.0), (-0.28, 0.28), (0.02, 0.08), WOOD)
            egg(
                s,
                (0.72, 0.02, 0.14),
                (0.2, 0.16, 0.08),
                Paint(((240, 236, 226), (196, 212, 226))[k]),
                8,
                4,
            )
    wicker = Paint((188, 148, 92), Stuff.PLANKS, 0.07)
    for v in (-1.35, 1.4):
        oval(
            s,
            [(0, -0.2, 0.22, 0.28), (0.24, -0.2, 0.28, 0.34)],
            wicker,
            10,
            (None, wicker),
            aside=v,
        )
        egg(s, (-0.2, v, 0.28), (0.2, 0.26, 0.13), Paint((240, 236, 226)), 8, 4)
