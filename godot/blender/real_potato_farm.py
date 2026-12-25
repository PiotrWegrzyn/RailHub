"""The farmstead of a potato farm, after the potato cellar from Jerutki in the open-air museum at Olsztynek, in Masuria, in metres: a
store with walls of boulders sunk into the ground under a steep roof of reed, its doors open on the potatoes, and beside it two
clamps, long heaps of potatoes put up for the winter under straw and earth.

It stands in the corner at the back of its cell: the store along the side that runs to the lower left of the picture, its gable to
the front, -y, in the sun, and the clamps along the one that runs to the right. The field begins past `HEADLAND`.
"""

import math
import random
from itertools import pairwise

from building_kit import cuts
from mathutils import Vector, noise
from real_kit import (
    COVERS,
    DARK,
    GREY_TIMBER,
    IRON_GREY,
    SKIN,
    TIMBER,
    Place,
    both,
    like,
    off_box,
    off_line,
    weathered,
)
from train_kit import Paint
from train_people import FAIR_HAIR, GREY_HAIR, STRAW, Look

REED = like((188, 154, 108), "thatch")
"""The brown of a potato's skin, for the roof to tell from above what is grown here."""
CUT = like((158, 126, 84))
RIDGE = like((146, 114, 76), "thatch")
STICK = like((130, 104, 78))
BOULDER = like((176, 164, 150), "fieldstone")
GABLE = like((186, 146, 102), "boards")
FRAME = like((150, 112, 76))
DOOR = like((112, 134, 96))
"""A touch of the green that common goods, such as potatoes, have everywhere in the game."""
SPUDS = like((188, 142, 98), "potatoes")
SPUD = like((192, 148, 104))
EARTH = like((134, 106, 78), "earth")
MOULD = like((118, 88, 62), "sand")
STRAWY = like((208, 172, 116), "thatch")
SACK = like((206, 186, 148))
WICKER = like((176, 132, 82))
TROD = like((160, 134, 102), "earth")

CORNER = Vector((-9.95, 5.75, 0))
SIDE = Vector((0.8660254, 0.5, 0))
INTO = Vector((0.5, -0.8660254, 0))
"""The corner of the cell, the way of its side that runs off to the right, and square into the yard from that."""
HEADLAND = 10.2

HALF, LONG = 3.8, 14.0
STORE = (-1.9, -3.1)
WALL, EAVE, PITCH = 1.7, 1.95, 1.22
OVER = 0.72
TOP = EAVE + (HALF + OVER) * PITCH


def potato_farm() -> None:
    b = Place()
    with b.moved(*STORE):
        store(b)
    clamp(b, CORNER + INTO * 5.6 + SIDE * 14.0, 10.6, 3, 0.0)
    clamp(b, CORNER + INTO * 9.9 + SIDE * 12.4, 11.5, 4, 3.4)
    straw(b, 3.7, 7.9)
    yard(b)
    ground(b)
    b.drop_far_sides()
    b.save("potato_farm")


# The store


def store(b: Place) -> None:
    half = LONG / 2
    boulders(b)
    with b.on_wall(0, half):
        gable(b)
    with b.on_wall(180, half):
        b.wall(
            [(-HALF, 0), (HALF, 0), (HALF, WALL), (0, TOP - 0.5), (-HALF, WALL)],
            GABLE,
            (),
            5.0,
            2.5,
        )
    thatch(b)
    inside(b)


def boulders(b: Place) -> None:
    """Walls of stones gathered off the fields, leaning in a little, their tops hidden under the eaves."""
    half = LONG / 2
    old = weathered(3.0, 0.08, 0.05, 1.4)
    for turn, long, out in ((90, half, HALF), (270, half, HALF)):
        with (
            b.on_wall(turn, out),
            b.tinted(both(old, lambda p: 1.0 - 0.2 * max(0.0, 1.0 - p.z / 0.5))),
        ):
            hole = (-2.9, -1.8, 0.55, 1.35) if turn == 90 else None
            for u, v in pairwise(cuts(-long, long, 1.2, [hole[0], hole[1]] if hole else ())):
                for c, d in pairwise(cuts(0.0, WALL, 0.8, [hole[2], hole[3]] if hole else ())):
                    if (
                        hole
                        and hole[0] - 0.01 < u < hole[1] - 0.01
                        and hole[2] - 0.01 < c < hole[3] - 0.01
                    ):
                        continue
                    lean = [-0.16 + 0.12 * c / WALL, -0.16 + 0.12 * d / WALL]
                    b.face(
                        [(u, lean[0], c), (v, lean[0], c), (v, lean[1], d), (u, lean[1], d)],
                        BOULDER,
                        (0, -1, 0),
                    )
    # the chute in the side: a board let down and what has come out over it
    with b.on_wall(90, HALF):
        u0, u1, c, d = -2.9, -1.8, 0.55, 1.35
        b.face([(u0, 0.35, c), (u1, 0.35, c), (u1, 0.35, d), (u0, 0.35, d)], DARK, (0, -1, 0))
        for x0, x1, z0, z1 in (
            (u0 - 0.1, u0, c - 0.1, d + 0.1),
            (u1, u1 + 0.1, c - 0.1, d + 0.1),
            (u0, u1, d, d + 0.12),
            (u0, u1, c - 0.1, c),
        ):
            b.box((x0, x1), (-0.24, 0.1), (z0, z1), FRAME)
        b.bar(
            [((u0 + u1) / 2, -0.2, c + 0.02), ((u0 + u1) / 2, -0.95, 0.42)],
            u1 - u0 - 0.1,
            0.05,
            TIMBER,
            (0, -0.5, 1),
        )
        b.heap(
            ((u0 + u1) / 2, -1.45, -0.02),
            (0.95, 0.8),
            0.55,
            SPUDS,
            12,
            rings=4,
            sides=12,
            rough=0.08,
        )


def gable(b: Place) -> None:
    """The gable to the yard: boards on end over a foot of boulders, tall double doors standing open, a hatch over them, and two
    boards crossed over its peak."""
    door, high = 1.42, 3.05
    foot = 1.05
    with b.tinted(weathered(6.0, 0.08, 0.05, 1.2)):
        for u, v in ((-HALF - 0.1, -door - 0.14), (door + 0.14, HALF + 0.1)):
            for a, c in pairwise(cuts(u, v, 1.2)):
                b.face(
                    [(a, -0.16, 0), (c, -0.16, 0), (c, -0.1, foot), (a, -0.1, foot)],
                    BOULDER,
                    (0, -1, 0),
                )
                b.face(
                    [
                        (a, -0.1, foot),
                        (c, -0.1, foot),
                        (c, 0.05, foot + 0.05),
                        (a, 0.05, foot + 0.05),
                    ],
                    BOULDER.as_("matte"),
                    (0, 0, 1),
                )
            for edge, way in ((u, -1), (v, 1)):
                b.face(
                    [(edge, -0.16, 0), (edge, 0.3, 0), (edge, 0.3, foot), (edge, -0.1, foot)],
                    BOULDER,
                    (way, 0, 0),
                )
    hole = (-door, door, 0.0, high)
    hatch = (-0.42, 0.42, 4.55, 5.35)
    top = TOP - 0.42
    outline = [
        (-HALF, foot),
        (HALF, foot),
        (HALF, top - HALF * PITCH),
        (0, top),
        (-HALF, top - HALF * PITCH),
    ]
    beam = (top - 3.95) / PITCH
    old = weathered(7.0, 0.07, 0.05, 1.3)

    def aged(p: Vector) -> float:
        # greyer and darker under the eaves, bleached low down
        return old(p) * (1.06 - 0.20 * max(0.0, (p.z - 3.0) / 4.0))

    with b.tinted(aged):
        b.panel(outline, GABLE, (hole, hatch), 0.9)
    for x0, x1, z0, z1 in (
        (-door - 0.15, -door, 0.0, high + 0.15),
        (door, door + 0.15, 0.0, high + 0.15),
        (-door, door, high, high + 0.16),
        (-beam, beam, 3.72, 3.86),
    ):
        b.box((x0, x1), (-0.07, 0.02), (z0, z1), FRAME, 0.012, FRAME.shaded(1.15))
    b.face(
        [
            (hatch[0], 0.12, hatch[2]),
            (hatch[1], 0.12, hatch[2]),
            (hatch[1], 0.12, hatch[3]),
            (hatch[0], 0.12, hatch[3]),
        ],
        DARK,
        (0, -1, 0),
    )
    for x0, x1, z0, z1 in (
        (hatch[0] - 0.09, hatch[0], hatch[2] - 0.09, hatch[3] + 0.09),
        (hatch[1], hatch[1] + 0.09, hatch[2] - 0.09, hatch[3] + 0.09),
        (hatch[0], hatch[1], hatch[3], hatch[3] + 0.09),
        (hatch[0], hatch[1], hatch[2] - 0.09, hatch[2]),
    ):
        b.box((x0, x1), (-0.06, 0.05), (z0, z1), FRAME)
    for side, lean in ((-1, 118), (1, 104)):
        with b.moved(side * (door + 0.02), -0.09, 0, side * lean):
            run = (0.0, door - 0.03) if side < 0 else (0.03 - door, 0.0)
            for turn in (0, 180):
                leaf = run if turn == 0 else (-run[1], -run[0])
                with b.moved(turn=turn), b.moved(0, -0.03):
                    b.barn_boards(
                        [
                            (leaf[0], 0.12),
                            (leaf[1], 0.12),
                            (leaf[1], high - 0.04),
                            (leaf[0], high - 0.04),
                        ],
                        DOOR,
                        (),
                        7 + side,
                        0.2,
                        0.09,
                        worn=0.7,
                    )
                    for v in (0.42, 2.6):
                        b.lath(
                            (leaf[0] + 0.02, v),
                            (leaf[1] - 0.02, v),
                            0.18,
                            0.045,
                            DOOR.shaded(0.84),
                            0.0,
                            v,
                        )
                    b.lath(
                        (leaf[0] + 0.1, 0.55),
                        (leaf[1] - 0.1, 2.48),
                        0.15,
                        0.04,
                        DOOR.shaded(0.88),
                        0.0,
                        2.0,
                    )
            for u in run:
                b.box((u - 0.01, u + 0.01), (-0.03, 0.03), (0.12, high - 0.04), DOOR.shaded(0.7))
            b.box(run, (-0.03, 0.03), (high - 0.06, high - 0.04), DOOR.shaded(1.1))
    # boards along the edges of the thatch, crossed over the peak and cut to a horse's head
    y = -0.62
    for side in (-1, 1):
        low = Vector((side * (HALF + OVER - 0.12), 0, EAVE - 0.18))
        high_ = Vector((-side * 0.62, 0, TOP + 0.62 * PITCH - 0.05))
        b.bar(
            [(low.x, y - 0.03 * side, low.z), (high_.x, y - 0.03 * side, high_.z)],
            0.06,
            0.24,
            FRAME.shaded(1.05),
            (0.6 * side, 0, 1),
        )
        way = (high_ - low).normalized()
        up = Vector((-way.z, 0, way.x)) * (-side)
        if up.z < 0:
            up = -up
        head = [
            high_ - way * 0.05 - up * 0.12,
            high_ + way * 0.26 - up * 0.2,
            high_ + way * 0.34 - up * 0.05,
            high_ + way * 0.12 + up * 0.16,
            high_ - way * 0.05 + up * 0.12,
        ]
        b.sheet("side", [(p.x, p.z) for p in head], (y - 0.06, y), FRAME.shaded(1.05))


def thatch(b: Place) -> None:
    """The reed roof: thick, a little sunk between its ends, darker low down where it stays wet, its ridge packed with straw that
    pairs of crossed sticks hold down."""
    end = LONG / 2 + 0.6
    old = weathered(9.0, 0.10, 0.08, 1.8)

    def aged(p: Vector) -> float:
        return old(p) * (0.86 + 0.20 * max(0.0, min(1.0, (p.z - EAVE) / (TOP - EAVE))))

    out = HALF + OVER
    for way, seed in ((1, 61.0), (-1, 62.0)):
        eave = [(way * out, -end, EAVE), (way * out, end, EAVE)]
        ridge = [(0.0, -end, TOP), (0.0, end, TOP)]
        if way < 0:
            eave, ridge = eave[::-1], ridge[::-1]
        b.slope(tuple(eave), tuple(ridge), REED, seed, 0.36, 0.9, aged, CUT, 0.16)
    n = 18
    with b.soft(), b.tinted(weathered(12.0, 0.14, 0.08, 0.9)):
        shape = [
            (-0.62, -0.62),
            (-0.36, -0.22),
            (-0.14, 0.06),
            (0.14, 0.06),
            (0.36, -0.22),
            (0.62, -0.62),
        ]
        for k in range(n):
            y0, y1 = -end - 0.02 + 2 * end * k / n, -end - 0.02 + 2 * end * (k + 1) / n

            def at(y: float, u: float, w: float) -> Vector:
                s = (y + end) / (2 * end)
                return Vector(
                    (
                        u * 1.02,
                        y,
                        TOP
                        + 0.06
                        + w * PITCH * 1.0
                        - 0.16 * 4 * s * (1 - s)
                        + 0.03 * noise.noise(Vector((y * 1.7, u * 3, 4))),
                    )
                )

            for (u0, w0), (u1, w1) in pairwise(shape):
                b.face(
                    [at(y0, u0, w0), at(y1, u0, w0), at(y1, u1, w1), at(y0, u1, w1)],
                    RIDGE,
                    (u0 + u1, 0, 1),
                )
    rng = random.Random(3)
    with b.slight():
        for k in range(13):
            y = -end + 0.55 + (2 * end - 1.1) * k / 12
            s = (y + end) / (2 * end)
            z = TOP - 0.16 * 4 * s * (1 - s)
            for side in (-1, 1):
                tilt = rng.uniform(-0.05, 0.05)
                b.bar(
                    [
                        (side * 0.86, y + tilt, z - 0.86 * PITCH + 0.14),
                        (-side * 0.26, y - tilt + 0.05 * side, z + 0.26 * PITCH + 0.2),
                    ],
                    0.075,
                    0.075,
                    STICK.varied(rng, 0.14),
                )


def inside(b: Place) -> None:
    """Behind the doors: potatoes to the roof of the cellar behind a few boards, the light falling on the first of them."""
    half = LONG / 2

    def dusk(p: Vector) -> float:
        return max(0.24, 1.0 - 0.17 * max(0.0, p.y + half - 0.4))

    rng = random.Random(8)
    with b.even(), b.tinted(dusk):
        wall = Paint((120, 88, 58), "matte")
        for turn, a in ((1, -HALF + 0.3), (-1, HALF - 0.3)):
            for c, d in pairwise(cuts(-half + 0.05, half - 4, 1.6)):
                b.face(
                    [(a, c, 0), (a, d, 0), (a, d, WALL + 0.4), (a, c, WALL + 0.4)],
                    wall,
                    (turn, 0, 0),
                )
        for u, v in pairwise(cuts(-HALF + 0.3, HALF - 0.3, 1.3)):
            b.face(
                [
                    (u, -half + 0.02, 0.06),
                    (v, -half + 0.02, 0.06),
                    (v, -half + 2.2, 0.06),
                    (u, -half + 2.2, 0.06),
                ],
                EARTH,
                (0, 0, 1),
            )
        for k in range(2):
            b.box(
                (-HALF + 0.3, HALF - 0.3),
                (-half + 1.05, -half + 1.13),
                (0.06 + 0.24 * k, 0.28 + 0.24 * k),
                GREY_TIMBER.varied(rng, 0.15),
            )
        n = 9
        with b.soft():

            def at(i: int, k: int) -> Vector:
                u, t = -HALF + 0.3 + (2 * HALF - 0.6) * i / n, k / 5
                return Vector(
                    (
                        u,
                        -half + 1.13 + 3.6 * t,
                        0.46 + 1.9 * t**0.8 + 0.12 * noise.noise(Vector((u, t * 3, 5))),
                    )
                )

            for i in range(n):
                for k in range(5):
                    b.face(
                        [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)],
                        SPUDS,
                        (0, -0.6, 1),
                    )


# The clamps


def clamp(b: Place, start: Vector, long: float, seed: int, opened: float) -> None:
    """Potatoes heaped in a long ridge, straw over them and earth over that, beaten smooth with the spade, wisps of straw standing out
    of its top to let it breathe. The first metres of it may be `opened`, the straw pulled back from what is left there."""
    rng = random.Random(seed)
    across = Vector((0.5, -0.8660254, 0))
    n = round(long / 0.62)
    shape = [
        (1.0, 0.0),
        (0.86, 0.36),
        (0.56, 0.74),
        (0.22, 0.97),
        (0.0, 1.0),
        (-0.22, 0.97),
        (-0.56, 0.74),
        (-0.86, 0.36),
        (-1.0, 0.0),
    ]

    def spot(s: float, k: int, wide: float, high: float, rough: float) -> Vector:
        u, w = shape[k]
        ends = min(1.0, (min(s, long - s) + 0.05) / 1.1)
        full = math.sqrt(max(0.0, 1.0 - (1.0 - ends) ** 2))
        p = start + SIDE * s
        wob = 1.0 + rough * noise.noise(Vector((s * 0.7, k * 0.9, seed * 3.0)))
        q = (
            p
            + across * (u * wide * (0.45 + 0.55 * full) * wob)
            + Vector((0, 0, w * high * full * wob))
        )
        return q

    def skin(
        s0: float,
        s1: float,
        wide: float,
        high: float,
        paint: Paint,
        rough: float,
        steps: int,
        ragged: float = 0.0,
    ) -> None:
        long_, up = COVERS[paint.finish][:2]
        round_ = [0.0]
        for (u, w), (u_, w_) in pairwise(shape):
            round_.append(round_[-1] + math.hypot((u_ - u) * wide, (w_ - w) * high))
        with b.soft(), b.tinted(weathered(seed * 2.0, 0.12, 0.10, 0.9)):
            for i in range(steps):
                for k in range(len(shape) - 1):
                    ring, spots = [], []
                    for j, m in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)):
                        s = s0 + (s1 - s0) * j / steps
                        if j == 0 and ragged:
                            s += ragged * noise.noise(Vector((m * 0.9, seed, 7.0)))
                        ring.append(spot(s, m, wide, high, rough))
                        spots.append((s / long_, round_[m] / up))
                    out = sum(ring, Vector()) / 4 - (
                        start + SIDE * (s0 + (s1 - s0) * (i + 0.5) / steps)
                    )
                    b.facing(ring, paint, out, spots)

    wide, high = 1.35, 1.42
    if opened:
        middle = start + SIDE * (opened - 0.8)
        with b.moved(middle.x, middle.y, 0, 30):
            b.heap(
                (0, 0, 0),
                (2.3, 1.2),
                1.2,
                SPUDS,
                seed + 6,
                rings=7,
                sides=22,
                rough=0.10,
                flat=0.42,
            )
        skin(opened - 0.5, opened + 0.9, wide * 0.92, high * 0.95, STRAWY, 0.10, 3, 0.5)
        torn = []
        for _ in range(90):
            k = rng.randrange(1, len(shape) - 2)
            root = spot(opened + rng.uniform(-0.5, 0.0), k, wide * 0.94, high * 0.97, 0.1).lerp(
                spot(opened - 0.2, k + 1, wide * 0.94, high * 0.97, 0.1), rng.random()
            )
            torn.append(
                (
                    root,
                    root
                    - SIDE * rng.uniform(0.2, 0.55)
                    + across * rng.uniform(-0.15, 0.15)
                    - Vector((0, 0, rng.uniform(0.05, 0.3))),
                )
            )
        with b.slight():
            b.stalks(torn, rng, 0.03, STRAWY.as_("matte"), (0.5, -0.6, 0.7), 0.22, 0.05)
    skin(opened, long, wide, high, MOULD, 0.09, n, 0.6 if opened else 0.0)
    # the straw showing at its foot
    rng_ = random.Random(seed + 9)
    with b.slight():
        spots = []
        for side in (1, -1):
            for _ in range(round(long * 7)):
                s = rng_.uniform(opened, long)
                foot = spot(s, 0 if side > 0 else 8, wide, high, 0.09)
                out = across * side
                turn = rng_.uniform(-0.8, 0.8)
                spots.append(
                    (
                        foot + Vector((0, 0, 0.10)),
                        foot
                        + out * rng_.uniform(0.12, 0.3)
                        + SIDE * turn * 0.2
                        + Vector((0, 0, 0.03)),
                    )
                )
        b.stalks(spots, rng_, 0.036, STRAWY.as_("matte"), (0.5, -0.8, 0.8), 0.25, 0.1)
        # wisps along its top
        many = round((long - opened - 1.4) / 1.9)
        for k in range(many + 1):
            s = opened + 0.9 + (long - opened - 1.4) * k / many
            top = spot(s, 4, wide, high, 0.09)
            wisp = []
            for _ in range(20):
                t = rng_.uniform(0, math.tau)
                lean = Vector((math.cos(t), math.sin(t), 0)) * rng_.uniform(0.04, 0.24)
                wisp.append(
                    (
                        top - Vector((0, 0, 0.1)),
                        top + lean + Vector((0, 0, rng_.uniform(0.35, 0.62))),
                    )
                )
            b.stalks(
                wisp, rng_, 0.034, STRAWY.as_("matte").shaded(1.05), (0.6, -0.6, 0.5), 0.2, 0.05
            )
    if opened:
        spots = []
        for _ in range(34):
            s = rng.uniform(-0.9, opened + 0.1)
            spots.append(start + SIDE * s + across * rng.uniform(0.9, 1.9) + Vector((0, 0, 0.03)))
        b.clods(spots, (0.045, 0.07), SPUD, rng)


def straw(b: Place, x: float, y: float) -> None:
    """A cock of straw to cover the clamps with, combed down so that the rain runs off."""
    rng = random.Random(23)
    shape = [
        (0.0, 1.25),
        (0.35, 1.36),
        (0.8, 1.2),
        (1.3, 0.86),
        (1.75, 0.46),
        (2.05, 0.16),
        (2.12, 0.0),
    ]
    move = Vector((3.0, 8.0, 1.0))

    def lumpy(p: Vector) -> Vector:
        return Vector((p.x, p.y, 0)) * (
            1.0 + 0.16 * noise.noise(p * 0.9 + move) + 0.07 * noise.noise(p * 2.6 + move)
        ) + Vector((0, 0, p.z))

    with b.moved(x, y), b.soft(), b.tinted(weathered(23.0, 0.10, 0.10, 0.7)), b.bent(lumpy):
        b.turned((0, 0, 0), (0, 0, 1), shape, STRAWY, 15, caps=False)
    spots = []
    for _ in range(240):
        z = rng.uniform(0.1, 1.95)
        r = (
            next(
                a + (c - a) * (z - lo) / (hi - lo)
                for (lo, a), (hi, c) in pairwise(shape)
                if lo <= z <= hi
            )
            + 0.03
        )
        t = rng.uniform(0, math.tau)
        way = Vector((math.cos(t), math.sin(t), 0))
        aside = Vector((-way.y, way.x, 0)) * rng.uniform(-0.12, 0.12)
        root = Vector((x, y, z)) + way * r
        spots.append(
            (
                root,
                root
                + way * rng.uniform(0.10, 0.20)
                + aside
                - Vector((0, 0, rng.uniform(0.18, 0.36) * min(1.0, z))),
            )
        )
    with b.slight():
        b.stalks(spots, rng, 0.028, STRAWY.as_("matte"), (0.5, -0.6, 0.7), 0.22, 0.05)


# The yard


def sack(b: Place, rng: random.Random, open_: bool) -> None:
    """A sack of potatoes on its foot, tied at its neck or open, bulging with what is in it."""
    r, high = 0.27, 0.74
    shape = [
        (0.0, 0.86 * r),
        (0.08, 1.02 * r),
        (0.36 * high, 1.1 * r),
        (0.72 * high, 1.0 * r),
        (0.92 * high, 0.72 * r),
    ]
    shape += (
        [(high, 0.74 * r)]
        if open_
        else [(high, 0.30 * r), (high + 0.07, 0.24 * r), (high + 0.18, 0.46 * r), (high + 0.2, 0.0)]
    )
    cloth = SACK.varied(rng, 0.1)
    with (
        b.soft(),
        b.bent(
            lambda p: (
                Vector((p.x * 1.12, p.y * 0.94, p.z)) + Vector((0.02 * math.sin(9 * p.z), 0, 0))
            )
        ),
    ):
        b.turned((0, 0, 0), (0, 0, 1), shape, cloth, 9, caps=False)
    if open_:
        b.turned(
            (0, 0, 0),
            (0, 0, 1),
            [(high - 0.04, 0.7 * r), (high + 0.05, 0.4 * r), (high + 0.07, 0.0)],
            SPUDS,
            9,
            caps=False,
        )


def basket(b: Place, rng: random.Random) -> None:
    """A round wicker basket heaped with potatoes, its handle up."""
    for k, (one, two) in enumerate(
        (((0.0, 0.19), (0.14, 0.25)), ((0.14, 0.25), (0.29, 0.28)), ((0.29, 0.30), (0.33, 0.30)))
    ):
        b.turned((0, 0, 0), (0, 0, 1), [one, two], WICKER.shaded(0.84 + 0.1 * k), 10, caps=False)
    b.turned((0, 0, 0), (0, 0, 1), [(0.28, 0.29), (0.38, 0.19), (0.42, 0.0)], SPUDS, 9, caps=False)
    with b.fine():
        hoop = [
            (0.29 * math.cos(t), 0, 0.31 + 0.3 * math.sin(t))
            for t in (math.pi * k / 7 for k in range(8))
        ]
        b.pipe(hoop, 0.017, WICKER.shaded(0.7), 5, 0.0)
        b.clods(
            [
                (0.17 * math.cos(t), 0.17 * math.sin(t), 0.39)
                for t in (math.tau * k / 7 for k in range(7))
            ],
            (0.045, 0.06),
            SPUD,
            rng,
            fine=True,
        )


def yard(b: Place) -> None:
    rng = random.Random(17)
    x, y = STORE[0], STORE[1] - LONG / 2
    b.heap(
        (x - 0.5, y - 2.3, -0.02),
        (1.65, 1.25),
        1.0,
        SPUDS,
        9,
        rings=5,
        sides=18,
        rough=0.08,
        flat=0.08,
    )
    spots = []
    for _ in range(54):
        t, r = rng.uniform(0, math.tau), rng.uniform(0.9, 1.5)
        spots.append((x - 0.5 + 1.6 * r * math.cos(t), y - 2.3 + 1.2 * r * math.sin(t), 0.035))
    b.clods(spots, (0.045, 0.07), SPUD, rng)
    with b.moved(6.1, -3.6, 0, 236):
        b.wagon(SPUDS, SPUD, 6, like((98, 122, 92)))
    for k in range(10):
        with b.moved(
            2.75 + 0.62 * (k % 2) + rng.uniform(-0.05, 0.05),
            -8.9 + 0.62 * (k // 2) + rng.uniform(-0.06, 0.06),
            0,
            rng.uniform(0, 360),
        ):
            sack(b, rng, k in (0, 3, 5))
    for u, v in ((-4.6, -11.6), (-4.2, -12.3), (0.5, -13.5), (6.0, 1.0), (6.9, 1.2), (3.9, -1.2)):
        with b.moved(u, v, 0, rng.uniform(0, 180)):
            basket(b, rng)
    people(b, x, y)


def fork(b: Place, a: Vector, c: Vector) -> None:
    way = (c - a).normalized()
    b.tube(a, c, 0.018, TIMBER.shaded(1.3), 5)
    side = way.cross(Vector((0, 0, 1))).normalized()
    for k in range(-2, 3):
        b.tube(
            c + side * 0.06 * k, c + side * 0.06 * k + way * 0.34, 0.012, IRON_GREY.shaded(1.3), 4
        )
    b.tube(c - side * 0.13, c + side * 0.13, 0.014, IRON_GREY, 4)


def people(b: Place, x: float, y: float) -> None:
    kerchief = like((196, 84, 70))
    woman = Look(
        like((112, 120, 152)),
        "bonnet",
        kerchief,
        trim=like((232, 224, 208)),
        lady=True,
        skin=SKIN,
        hair=FAIR_HAIR,
    )
    man = Look(
        like((206, 196, 172)),
        "straw",
        STRAW,
        trim=SKIN,
        skin=SKIN,
        hair=GREY_HAIR,
        beard=True,
        legs=like((98, 86, 74)),
    )
    with b.somebody(x - 2.4, y - 2.3, -8):
        b.worker(woman, ((0.42, -0.2, 0.78), (0.42, 0.2, 0.78)), 34, 0.0, 0, 6)
    with b.somebody(x + 1.9, y - 2.6, 172):
        b.worker(man, ((0.55, -0.16, 0.86), (0.26, 0.2, 0.92)), 28, 0.22, 0, 6)
        fork(b, Vector((0.05, 0.34, 0.98)), Vector((1.0, -0.42, 0.62)))
    with b.somebody(5.1, 0.6, 20):
        b.worker(
            man._replace(coat=like((124, 134, 112)), beard=False),
            ((0.55, -0.14, 0.82), (0.26, 0.2, 0.9)),
            30,
            0.22,
            0,
            6,
        )
        fork(b, Vector((0.05, 0.34, 0.98)), Vector((1.0, -0.36, 0.56)))
    with b.somebody(4.2, -0.2, 292):
        b.worker(
            woman._replace(coat=like((150, 92, 78)), hat_paint=like((226, 214, 186))),
            ((0.3, -0.24, 0.92), (0.3, 0.24, 0.92)),
            6,
            0.0,
            0,
            6,
        )
        with b.moved(0.34, 0, 0.78):
            basket(b, random.Random(5))


def ground(b: Place) -> None:
    """Earth trodden bare before the doors and along the clamps, straw and earth strewn on it, running out into the grass."""
    x, y = STORE[0], STORE[1]
    one, two = CORNER + INTO * 7.7 + SIDE * 12.0, CORNER + INTO * 7.7 + SIDE * 27.0
    busy = [
        [(x, y - 7.5), (x + 0.4, y - 10.4)],
        [(3.0, -12.6), (4.6, -6), (5.4, -1.0), (one.x, one.y), (two.x, two.y)],
        [(-3.6, -14.2), (1.6, -13.2)],
    ]

    def bare(u: float, v: float) -> float:
        path = min(off_line(u, v, line) for line in busy)
        walls = off_box(u, v, (x - HALF, x + HALF), (y - LONG / 2, y + LONG / 2))
        return max(1.12 - max(0.0, path - 1.5) / 2.3, 0.72 - walls / 1.5)

    b.lay(bare, (-9.0, 20.0), (-20.0, 17.0), TROD, 11, 0.9, tint=weathered(11.0, 0.12, 0.08, 1.7))
    b.litter((x + 0.4, y - 9.0), (1.4, 0.8), 70, 3)
    b.litter((5.6, 1.6), (1.6, 1.3), 90, 4)
