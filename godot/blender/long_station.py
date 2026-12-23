"""The trial's fourth station, after the one at Jackson, Michigan: two square pavilions of orange brick, two floors high, under low
roofs of slate with wide white eaves, joined by a long low wing whose roof runs on as a canopy over the platform. A covered
footbridge stands at one end of its platforms and a hall of iron and glass over the tracks at the other."""

import math
import random
from itertools import pairwise

from building_kit import GERANIUM, MARIGOLD, Paint
from carriages import growler
from footbridges import Covered, covered_bridge
from masonry_kit import AHEAD, EDGE, FLOOR, Masonry, Opening
from station_kit import between
from train_people import Look
from train_sheds import Shed, train_shed

BRICK = Paint((204, 96, 64), "brick")
STONE = Paint((228, 206, 162), "matte")
BASE = Paint((176, 166, 146), "matte")
SLATE = Paint((73, 77, 87), "matte")
WHITE_WOOD = Paint((236, 236, 230), "matte")
FRAME = Paint((230, 226, 208), "matte")
DOORS = Paint((44, 78, 62), "matte")
POSTS = Paint((126, 90, 64), "matte")
BOARD = Paint((244, 242, 232), "matte")
INK = Paint((38, 36, 40), "matte")
FLAGS = Paint((166, 161, 150), "matte")
KERB = Paint((214, 208, 190), "matte")
PLATFORM_WALL = Paint((158, 150, 136), "matte")
SETTS = Paint((150, 144, 136), "brick")
LAMP_IRON = Paint((58, 60, 66), "matte")
BENCH = Paint((92, 66, 48), "matte")
LEAVES = Paint((80, 122, 44), "matte")
BARK = Paint((112, 82, 56), "matte")
PINK = Paint((226, 96, 110), "matte")
BRIDGE = Covered(
    Paint((70, 108, 90), "matte"), WHITE_WOOD, Paint((146, 116, 82), "matte"), SLATE, STONE, BRICK
)
HALL = Shed(
    Paint((74, 104, 90), "matte"),
    Paint((238, 232, 210), "matte"),
    Paint((142, 150, 158), "matte"),
    Paint((176, 206, 216), "window"),
)

WING = ((-15.4, 15.4), (0.0, 8.4))
EAVES, TOP = FLOOR + 5.6, FLOOR + 8.7
WIDE, DEEP = (15.4, 26.2), (-1.4, 10.2)
"""Where the pavilions stand, the right one's x and the left one's its mirror."""
HIGH = FLOOR + 9.0
OVER = 1.1
"""How far the roof of a pavilion stands out over its walls."""
CANOPY = (3.6, FLOOR + 5.0, FLOOR + 4.15)
"""How far the canopy reaches out from the wing's wall and how high it is there and at its edge."""


def long_station(quick: bool) -> None:
    b = Masonry()
    rng = random.Random(1873)
    wing(b, rng)
    canopy(b)
    for side in (-1, 1):
        pavilion(b, rng, side)
    stones = {"row": 0.7, "long": (1.0, 1.8)}
    look = (PLATFORM_WALL, FLAGS, KERB)
    b.stone_platform((-50.0, 63.0), (EDGE, 0.0), FLOOR, 31, *look, **stones)
    island = (EDGE - 11.2, EDGE - 8.2)
    b.stone_platform((-48.0, 63.0), island, FLOOR, 41, *look, far_rim=0.55, **stones)
    covered_bridge(b, -35.6, BRIDGE)
    train_shed(b, (32.0, 62.0), (-16.1, -3.5), 5.7, 4.0, HALL, 7)
    platform_life(b, rng)
    forecourt(b, rng)
    if not quick:
        b.drop_hidden()
    b.save("station_l4")


# The pavilions


def walled(b, half, eaves, holes, seed, seen):
    """A wall of brick on a base of stone. One that nobody sees has its base in one piece."""
    foot = FLOOR + 0.4
    b.panel([(-half, foot), (half, foot), (half, eaves), (-half, eaves)], BRICK, holes, step=1.3)
    out = half + 0.06
    base = [(-out, -0.2), (out, -0.2), (out, foot - 0.05), (-out, foot - 0.05)]
    if seen:
        b.ashlar(base, BASE, seed, 0.38, holes=holes, y=-0.06)
    else:
        with b.moved(0, -0.06, 0):
            b.panel(base, BASE, [], step=1.6)
    line = [(0.06, foot - 0.05), (0.09, foot - 0.05), (0.09, foot), (0.0, foot + 0.04)]
    for u0, u1 in between(-half, half, [h[:2] for h in holes if h[2] < foot]):
        b.moulding((u0, u1), line, STONE, (int(u0 <= -half), int(u1 >= half)))


def pavilion(b: Masonry, rng: random.Random, side: int) -> None:
    """A pavilion of two floors under a low hipped roof, its wide white eaves on brackets."""
    x = WIDE if side > 0 else (-WIDE[1], -WIDE[0])
    outer = 90 if side > 0 else 270
    paints = (FRAME, BRICK, STONE)
    for turn in (0, 90, 180, 270):
        with b.side(x, DEEP, turn) as half:
            apart = 3.07 if turn % 180 == 0 else 3.33
            low, high = FLOOR + 1.1, FLOOR + 5.35
            seen = turn == 0 or turn == outer == 270
            if seen:
                holes = b.lights(
                    (-apart, apart), (low, 1.2, 2.7, 0.6), rng, paints, 100 + turn, 0.2
                )
                holes += b.lights(
                    (-apart, apart), (high, 1.15, 2.35, 0.575), rng, paints, 120 + turn, 0.2
                )
                holes += b.lights(
                    (-0.64, 0.64), (high, 1.0, 2.35, 0.5), rng, paints, 140 + turn, 0.18
                )
                if turn:
                    holes += b.lights((-0.64, 0.64), (low, 1.0, 2.7, 0.5), rng, paints, 160, 0.18)
                else:
                    at = Opening(0.0, FLOOR, 1.95, 3.7, 0.975)
                    holes.append(b.arched_door(at, DOORS, FRAME, BRICK, light=1.05, leaves=2))
                    b.ring(at, 0.24, STONE, 180, 0.05, 0.36, foot=0.3, spread=0.035)
            elif turn == 270:
                holes = b.lights((4.45,), (FLOOR + 5.9, 1.05, 1.95, 0.525), rng, paints, 190, 0.18)
            else:
                holes = []
                spots = () if turn == 90 and side < 0 else (-apart, -0.64, 0.64, apart)
                for u in spots:
                    b.blind_light(Opening(u, low, 1.1, 2.7, 0.55), FRAME, STONE)
                    b.blind_light(Opening(u, high, 1.05, 2.35, 0.525), FRAME, STONE)
            walled(b, half, HIGH - 0.3, holes, 40 + turn + side, seen)
            b.string_course((-half, half), (FLOOR + 4.55, FLOOR + 4.8), STONE, 0.08, holes)
            eaves(b, half)
    middle, roof = sum(x) / 2, HIGH + 0.02
    wide, deep = (x[1] - x[0]) / 2 + OVER, (DEEP[1] - DEEP[0]) / 2 + OVER
    with b.moved(middle, sum(DEEP) / 2):
        b.box(
            (-wide, wide),
            (-deep, deep),
            (HIGH - 0.46, HIGH),
            WHITE_WOOD,
            0.03,
            WHITE_WOOD.shaded(1.04),
        )
        b.box(
            (-wide - 0.06, wide + 0.06),
            (-deep - 0.06, deep + 0.06),
            (HIGH - 0.08, roof),
            WHITE_WOOD,
        )
        crown = roof + 0.44 * wide
        levels = [(roof, wide + 0.1, deep + 0.1), (crown, 0.02, deep - wide + 0.02)]
        b.steep_roof(levels, SLATE, 200 + 50 * side, 0.08, 0.27, 0.36, 3)
        ridge = deep - wide
        b.capping(
            (0, -ridge, crown + 0.02), (0, ridge, crown + 0.02), SLATE.shaded(0.72), 9, 0.11, 0.5
        )
        for end in (-ridge, ridge):
            b.finial((0.0, end, crown), 1.0, LAMP_IRON, 0.06)
        for u in (-2.4, 2.4):
            b.stack((u, 0.3), (1.2, 1.0), (crown - 1.6, crown + 1.9), BRICK, STONE)
    corner = x[0] if side > 0 else x[1]
    pipe = [
        (corner - side * 0.12, DEEP[0] - 0.1, HIGH - 0.4),
        (corner - side * 0.12, DEEP[0] - 0.1, FLOOR),
    ]
    b.downpipe(pipe, LAMP_IRON)


def eaves(b: Masonry, half: float) -> None:
    """A white frieze under the roof with a bracket every metre or so."""
    b.box(
        (-half, half),
        (-0.12, 0.0),
        (HIGH - 1.35, HIGH - 0.4),
        WHITE_WOOD,
        0.02,
        WHITE_WOOD.shaded(1.03),
    )
    n = round(2 * half / 1.12)
    with b.slight():
        for k in range(n + 1):
            u = -half + 0.12 + (2 * half - 0.24) * k / n
            line = [(-0.12, HIGH - 1.34), (-0.42, HIGH - 1.24), (-0.8, HIGH - 1.04)]
            line += [(-0.86, HIGH - 0.44), (-0.12, HIGH - 0.44)]
            for way in (-1, 1):
                cheek = [(u + way * 0.1, v, w) for v, w in line]
                b.face(cheek, WHITE_WOOD.shaded(0.94), (way, 0, 0))
            for (v0, w0), (v1, w1) in pairwise(line[:4]):
                front = [(u - 0.1, v0, w0), (u + 0.1, v0, w0), (u + 0.1, v1, w1), (u - 0.1, v1, w1)]
                b.face(front, WHITE_WOOD, (0, -1, -0.5))


# The wing between them


def wing(b: Masonry, rng: random.Random) -> None:
    x, y = WING
    for turn in (0, 180):
        with b.side(x, y, turn) as half:
            for k in range(12):
                u = -half + 2 * half * (k + 0.5) / 12
                if k in (2, 5, 6, 9):
                    b.blind_light(Opening(u, FLOOR, 1.5, 3.7, 0.75), DOORS)
                else:
                    b.blind_light(Opening(u, FLOOR + 1.1, 1.2, 2.6, 0.6), FRAME, STONE)
            walled(b, half, EAVES, [], 50 + turn, False)
    middle, half = sum(y) / 2, (y[1] - y[0]) / 2
    pitch = (TOP - EAVES) / half
    over = 0.72
    low, top, hyp = EAVES - over * pitch + 0.08, TOP + 0.08, math.hypot(1.0, pitch)
    long = (half + over) * hyp
    shape = [(0.0, 0.0), (x[1] - x[0], 0.0), (x[1] - x[0], long), (0.0, long)]
    with b.on_slope((x[0], -over, low), 0, pitch):
        b.slates(shape, SLATE, 61, 0.27, 0.36, run=4)
    with b.on_slope((x[1], y[1] + over, low), 180, pitch):
        b.slates(shape, SLATE, 62, 0.27, 0.36, run=8, plain=True)
    b.capping(
        (x[0], middle, top + 0.02), (x[1], middle, top + 0.02), SLATE.shaded(0.72), 63, 0.12, 0.5
    )
    b.board([(x[0], -over, low - 0.01), (x[1], -over, low - 0.01)], 0.22, WHITE_WOOD, AHEAD, 0.05)
    b.gutter((x[0], -over - 0.06, low - 0.04), (x[1], -over - 0.06, low - 0.04), AHEAD, LAMP_IRON)
    for u in (-8.6, 0.0, 8.6):
        b.stack((u, middle + 1.3), (1.1, 0.9), (TOP - 1.4, TOP + 1.7), BRICK, STONE)


def canopy(b: Masonry) -> None:
    """The roof of slates over the platform, on timber posts with curved braces, the station's name on its edge."""
    out, high, low = CANOPY
    (x0, x1), pitch = WING[0], (high - low) / out
    hyp = math.hypot(1.0, pitch)
    with b.on_slope((x0, -out, low), 0, pitch):
        shape = [(0.0, 0.0), (x1 - x0, 0.0), (x1 - x0, out * hyp), (0.0, out * hyp)]
        b.slates(shape, SLATE, 65, 0.27, 0.36, run=3)
    b.board([(x0, -out - 0.02, low + 0.02), (x1, -out - 0.02, low + 0.02)], 0.2, POSTS, AHEAD, 0.07)
    b.gutter((x0, -out - 0.12, low - 0.01), (x1, -out - 0.12, low - 0.01), AHEAD, LAMP_IRON)
    for u, way in ((x0, -1), (x1, 1)):
        end = [
            (u, -out, low - 0.18),
            (u, -1.4, low - 0.18),
            (u, -1.4, high - 1.4 * pitch),
            (u, -out, low),
        ]
        b.face(end, POSTS, (way, 0, 0))
    row, light = -out + 0.4, POSTS.shaded(1.18)
    b.box(
        (x0 + 0.1, x1 - 0.1), (row - 0.1, row + 0.1), (low - 0.36, low - 0.06), POSTS, 0.015, light
    )
    for k in range(9):
        u = x0 + 0.5 + (x1 - x0 - 1.0) * k / 8
        b.box(
            (u - 0.12, u + 0.12), (row - 0.12, row + 0.12), (FLOOR, low - 0.3), POSTS, 0.03, light
        )
        b.box(
            (u - 0.2, u + 0.2),
            (row - 0.2, row + 0.2),
            (FLOOR - 0.01, FLOOR + 0.42),
            POSTS.shaded(0.86),
            0.03,
            light,
        )
        b.box(
            (u - 0.17, u + 0.17),
            (row - 0.17, row + 0.17),
            (low - 1.5, low - 1.38),
            POSTS,
            0.02,
            light,
        )
        turns = [math.pi / 2 * i / 5 for i in range(6)]
        for way in (-1, 1):
            if x0 + 1 < u + way * 1.2 < x1 - 1 or 0 < k < 8:
                curve = [
                    (u + way * (1.05 - 0.95 * math.cos(t)), row, low - 1.38 + 1.05 * math.sin(t))
                    for t in turns
                ]
                b.bar(curve, 0.11, 0.13, POSTS, up=(0, 1, 0))
        back = [
            (u, row + 1.05 - 0.95 * math.cos(t), low - 1.38 + 1.15 * math.sin(t)) for t in turns
        ]
        b.bar(back, 0.11, 0.13, POSTS, up=(1, 0, 0))
    with b.on_wall(0, out + 0.16):
        long, deep, foot = 6.9, 0.8, low - 0.24
        b.box(
            (-long / 2 - 0.08, long / 2 + 0.08),
            (-0.02, 0.05),
            (foot - 0.07, foot + deep + 0.07),
            POSTS,
        )
        b.framed_words("KRAKOW GLOWNY", long, deep, foot, BOARD, INK, POSTS)


# What stands about


def clock_post(b: Masonry, high: float = 3.5) -> None:
    """A station clock on an iron post, a dial to each side under a little roof."""
    shaft = [
        (0.0, 0.2),
        (0.3, 0.2),
        (0.36, 0.12),
        (0.5, 0.14),
        (0.58, 0.07),
        (high - 0.1, 0.055),
        (high, 0.16),
    ]
    b.turned((0, 0, 0), (0, 0, 1), shaft, LAMP_IRON, 10)
    r = 0.4
    b.box((-r, r), (-r, r), (high, high + 2 * r), LAMP_IRON, 0.03, LAMP_IRON.shaded(1.5))
    for turn in (0, 90, 180, 270):
        with b.on_wall(turn, r), b.moved(0, 0, high + r):
            if turn in (0, 270):
                b.clock(0.85 * r, Paint((196, 156, 72), "matte"), Paint((250, 248, 238), "matte"))
    top = high + 2 * r
    roof = [(0.0, 0.66), (0.05, 0.66), (0.4, 0.06), (0.5, 0.09), (0.62, 0.0)]
    b.turned((0, 0, top), (0, 0, 99), roof, LAMP_IRON.shaded(1.2), 4, start=45)


def platform_life(b: Masonry, rng: random.Random) -> None:
    z = FLOOR
    for x in (-44.6, -28.4, 17.0, 29.4):
        with b.moved(x, -5.2, z):
            b.lantern(3.8, LAMP_IRON, sides=8)
    for x in (-41.0, -21.0, 0.0, 21.0):
        with b.moved(x, -16.8, z):
            b.lantern(3.8, LAMP_IRON, sides=8)
    with b.moved(-17.0, -4.6, z):
        clock_post(b)
    for x in (-12.9, -5.6, 5.6, 12.9):
        with b.moved(x, -1.5, z):
            b.seat(2.2, BENCH, rng, chamfer=0)
    for x in (-26.0,):
        with b.moved(x, -16.6, z, 180):
            b.seat(2.2, BENCH, rng, chamfer=0)
    leather = [
        Paint(rgb, "matte") for rgb in ((150, 72, 30), (188, 140, 80), (132, 28, 32), (46, 64, 112))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[2], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[3], (1.02, 0.6, 0.56)),
        (-0.1, 0.1, 10, leather[1], (0.78, 0.5, 0.46)),
        (-0.7, 0.1, 13, leather[0], (0.8, 0.46, 0.4)),
    ]
    for x, y, turn in ((9.4, -4.7, 183), (-23.4, -3.9, 6)):
        with b.moved(x, y, z, turn):
            b.trolley(rng, DOORS, loads if x > 0 else [loads[1], loads[0], loads[2]], 12)
    with b.about(-2.0, -4.7, z, -75):
        b.stationmaster()
    navy, cloth = Paint((44, 58, 104), "matte"), Paint((196, 186, 160), "matte")
    with b.about(6.4, -4.6, z, 0):
        b.gentleman(Look(navy, "cap", Paint((178, 40, 34), "matte"), legs=navy.shaded(0.8)))
    with b.moved(6.4, -4.72, z + 1.42, 12):
        b.sack(rng, 0.8, cloth)
    straw, black = Paint((226, 190, 112), "matte"), Paint((46, 46, 54), "matte")
    people = (
        (-13.6, -4.6, -60, Look(black, "top"), leather[0]),
        (
            13.0,
            -4.7,
            -110,
            Look(
                Paint((104, 60, 140), "matte"), "bonnet", Paint((112, 70, 44), "matte"), lady=True
            ),
            None,
        ),
        (22.8, -3.9, -80, Look(Paint((164, 36, 52), "matte"), "bonnet", black, lady=True), None),
        (25.0, -3.6, -120, Look(Paint((216, 190, 132), "matte"), "straw", straw, lady=True), None),
        (-27.4, -3.2, -40, Look(Paint((74, 60, 48), "matte"), "straw", straw), leather[1]),
        (-9.0, -15.6, 70, Look(Paint((96, 74, 50), "matte"), "top"), leather[2]),
        (17.4, -15.4, 110, Look(Paint((62, 84, 128), "matte"), "bonnet", straw, lady=True), None),
    )
    for x, y, turn, look, bag in people:
        with b.about(x, y, z, turn):
            b.gentleman(look, bag)
    blue = Look(Paint((70, 116, 170), "matte"), "bonnet", straw, lady=True)
    with b.about(-12.6, -4.3, z, -120):
        b.lady_with_parasol(blue, Paint((140, 96, 176), "matte"), Paint((226, 214, 236), "matte"))
    for x, flower in ((-24.9, MARIGOLD), (-16.7, MARIGOLD), (16.7, PINK), (24.9, PINK)):
        with b.moved(x, -2.0, z):
            b.planter(flower, rng, 0.42, 0.5)
    with b.moved(-12.0, -16.7, z):
        b.name_board("KRAKOW GLOWNY", 5.6, BOARD, INK, POSTS, 0.6, 1.6)


def forecourt(b: Masonry, rng: random.Random) -> None:
    """The setts before the station's end, where the cabs wait."""
    (x0, x1), (y0, y1) = (-47.0, -27.6), (0.7, 10.6)
    b.paved((x0, x1), (y0, y1), 0.06, 91, SETTS)
    for (a, c), (d, e) in (((x0 - 0.3, x1), (y1, y1 + 0.3)), ((x0 - 0.3, x0), (y0, y1))):
        b.box((a, c), (d, e), (-0.1, 0.16), KERB, 0.03)
    for k in range(4):
        b.box(
            (-31.2, -28.8),
            (0.0, 1.4 - 0.32 * k),
            (0.0, 0.22 * (k + 1)),
            KERB.shaded(0.96 + 0.02 * k),
        )
    for a, c in ((-49.6, -31.5), (-28.5, -26.4)):
        b.railings((a, 0.0), (c, 0.0), FLOOR, 1.1, LAMP_IRON)
    with b.moved(-43.6, 8.2):
        b.box((-0.8, 0.8), (-0.8, 0.8), (0.0, 0.2), KERB, 0.04)
        b.broadleaf(7.6, 5.2, 8, LEAVES, BARK, 0.32)
    with b.moved(-33.4, 5.3, 0.06, 184):
        growler(
            b,
            Paint((118, 34, 36), "matte"),
            Paint((62, 50, 44), "matte"),
            Paint((34, 28, 26), "matte"),
            Paint((206, 160, 64), "matte"),
            leather := Paint((142, 86, 44), "matte"),
        )
    with b.moved(-29.2, 8.4):
        b.bed((-1.0, 1.0), (-1.4, 1.4), GERANIUM, 31, KERB, z=0.06)
    with b.about(-30.2, 3.2, 0.06, 150):
        b.gentleman(Look(Paint((60, 64, 76), "matte"), "top"), leather)
    grass = [(rng.uniform(-48, 62), EDGE - rng.uniform(0.0, 0.2)) for _ in range(90)]
    grass += [(rng.uniform(-46, 62), -17.2 - rng.uniform(0.02, 0.25)) for _ in range(90)]
    b.tufts(grass, 13)
