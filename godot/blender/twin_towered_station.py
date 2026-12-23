"""The trial's fifth station, after the one at Debrecen of 1902: a hall of red brick and white stone behind a giant arched window,
a stepped white gable and a steep crested roof over it, between two tall towers under bell domes of old copper, with arcaded
wings, a pavilion under a mansard at either end and a hall of iron and glass over the tracks."""

import math
import random
from functools import wraps
from itertools import pairwise

from building_kit import GERANIUM, GLASS, MARIGOLD, Paint
from footbridges import Covered, covered_bridge
from masonry_kit import AHEAD, EDGE, FLOOR, Masonry, Opening
from mathutils import Vector
from station_kit import LAMPGLASS, between
from train_kit import arc
from train_people import Look
from train_sheds import Shed, train_shed

BRICK = Paint((196, 58, 44), "brick")
STONE = Paint((252, 246, 228), "matte")
BASE = Paint((206, 200, 184), "matte")
SLATE = Paint((64, 70, 77), "matte")
COPPER = Paint((170, 128, 64), "matte")
GILT = Paint((255, 196, 62), "matte")
FRAME = Paint((214, 208, 190), "matte")
PORTAL = Paint((110, 84, 64), "matte")
RIBS = Paint((66, 78, 84), "matte")
ROYAL = Paint((34, 62, 122), "matte")
LETTERS = Paint((248, 244, 226), "matte")
CRIMSON = Paint((142, 34, 38), "matte")
FLAGS = Paint((168, 163, 148), "matte")
KERB = Paint((226, 220, 204), "matte")
PLATFORM_WALL = Paint((166, 160, 146), "matte")
LAMP_IRON = Paint((52, 56, 62), "matte")
BENCH = Paint((62, 100, 80), "matte")
LEAVES = Paint((86, 134, 58), "matte")
TRUNK = Paint((132, 104, 72), "matte")
TUB = Paint((104, 68, 46), "matte")
BRIDGE = Covered(
    Paint((226, 220, 200), "matte"),
    Paint((62, 88, 116), "matte"),
    Paint((146, 116, 82), "matte"),
    SLATE,
    STONE,
    BRICK,
)
SHED = Shed(
    Paint((70, 96, 122), "matte"),
    Paint((244, 240, 226), "matte"),
    Paint((138, 146, 156), "matte"),
    Paint((176, 206, 220), "window"),
)

HALL = ((-9.6, 9.6), (-1.5, 14.6))
EAVES = FLOOR + 14.0
"""Of the hall, where its gable begins too."""
TOWER = (9.55, 15.05)
WING = (15.05, 22.2)
PAVILION = (22.2, 27.4)
TERRACE = FLOOR + 6.0
"""The floor over the arcade of a wing."""
SPAN = ((39.0, 75.0), (-16.3, -3.3))
"""Where the hall of iron and glass stands."""


def mirrored(x: tuple[float, float], side: int) -> tuple[float, float]:
    return x if side > 0 else (-x[1], -x[0])


def twin_towered_station(quick: bool) -> None:
    b = Masonry()
    rng = random.Random(1902)
    hall(b)
    gable(b)
    marquise(b)
    for side in (-1, 1):
        tower(b, rng, side)
        back_tower(b, rng, side)
        wing(b, rng, side)
        pavilion(b, rng, side)
    stones = {"row": 0.9, "long": (1.4, 2.4), "block": (1.3, 2.2)}
    look = (PLATFORM_WALL, FLAGS, KERB)
    b.stone_platform((-75.0, 77.0), (EDGE, 0.0), FLOOR, 31, *look, **stones)
    island = (EDGE - 11.2, EDGE - 8.2)
    b.stone_platform((-73.0, 77.0), island, FLOOR, 41, *look, far_rim=0.55, **stones)
    covered_bridge(b, -52.0, BRIDGE)
    train_shed(b, *SPAN, 6.6, 5.2, SHED, 5, 6.0)
    platform_life(b, rng)
    if not quick:
        b.drop_hidden()
    b.save("station_l5")


def slightly(draw):
    """What `draw` stands on a wall is too small to darken it."""

    @wraps(draw)
    def drawn(b, *args, **kwargs):
        with b.slight():
            draw(b, *args, **kwargs)

    return drawn


# What the walls share


def wall(b, half, z, holes, seed, seen, base=True) -> None:
    """A wall of red brick from z to z, on a base of white stone if it stands on the ground."""
    foot = FLOOR + 0.8 if base else z[0]
    b.panel([(-half, foot), (half, foot), (half, z[1]), (-half, z[1])], BRICK, holes, step=2.4)
    if not base:
        return
    out = half + 0.07
    shape = [(-out, -0.2), (out, -0.2), (out, foot), (-out, foot)]
    if seen:
        b.ashlar(shape, BASE, seed, 0.42, (0.7, 1.3), holes, y=-0.07)
    else:
        with b.moved(0, -0.07, 0):
            b.panel(shape, BASE, holes, step=2.0)
    for u0, u1 in between(-half, half, [h[:2] for h in holes if h[2] < foot]):
        ends = (int(u0 <= -half), int(u1 >= half))
        b.moulding((u0, u1), [(0.07, foot), (0.0, foot + 0.06)], BASE, ends)


def cornice(b, half, z, out, mitre=(1, 1), blocks=True) -> None:
    """The white cornice under a roof, stepping out on a row of small blocks."""
    low, high = z
    deep = high - low
    line = [(0.0, low), (0.32 * out, low), (0.4 * out, low + 0.4 * deep)]
    line += [(out, low + 0.62 * deep), (out, high - 0.02), (0.0, high)]
    b.moulding((-half, half), line, STONE, mitre, 5.0)
    if blocks:
        b.dentils((-half, half), (low - 0.22, low), 0.3 * out, STONE, 0.7, thin=True)


@slightly
def little_gable(b, x, z, half=0.9, rise=0.44, out=0.17) -> None:
    """The white pediment over a window."""
    a, c, top = (x - half, z), (x + half, z), (x, z + rise)
    b.face([(u, -out, v) for u, v in (a, c, top)], STONE, AHEAD)
    b.face(
        [(a[0], -out, z), (c[0], -out, z), (c[0], 0, z), (a[0], 0, z)],
        STONE.shaded(0.7),
        (0, 0, -1),
    )
    for (u0, v0), (u1, v1), way in ((a, top, -1), (c, top, 1)):
        slope = [(u0, -out, v0), (u1, -out, v1), (u1, 0, v1), (u0, 0, v0)]
        b.face(slope, STONE.shaded(1.03), (way * rise, 0, half))
    with b.fine():
        sunk = [(x - 0.62 * half, z + 0.06), (x + 0.62 * half, z + 0.06), (x, z + 0.68 * rise)]
        b.face([(u, -out - 0.002, v) for u, v in sunk], STONE.shaded(0.8), AHEAD)


def corners(b, half, z, seed, high=0.52, long=(0.86, 0.48)) -> None:
    """White stones up both ends of a wall."""
    for end, way in ((-half, 1), (half, -1)):
        first = 0 if way > 0 else 1
        b.quoins(end, way, z, STONE, seed + way, first, high, long, 0.05, thin=True)


def windows(b, rng, spots, size, seed, seen, gables=False) -> list:
    """Tall windows under round heads in white surrounds, flat ones where nobody sees them well."""
    z, wide, tall = size
    if gables:
        for x in spots:
            little_gable(b, x, z + tall + 0.4)
    if seen:
        deep = tall - wide / 2
        return b.lights(
            spots,
            (z, wide, tall, wide / 2),
            rng,
            (FRAME, BRICK, STONE),
            seed,
            0.3,
            foot=deep,
            block=(0.32, 0.9),
        )
    for x in spots:
        at = Opening(x, z, wide, tall, wide / 2)
        b.face(
            [
                (u, -0.03, v)
                for u, v in Opening(x, z, wide + 0.5, tall + 0.25, wide / 2 + 0.25).outline(0, 6)
            ],
            STONE,
            AHEAD,
        )
        with b.moved(0, -0.03, 0):
            b.blind_light(at, FRAME, STONE)
    return []


def balustrade(b, a, c, z, high=1.0, piers=True) -> None:
    """A white balustrade from a to c, its balusters turned up close."""
    long = math.dist(a, c)
    turn = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
    with b.moved(a[0], a[1], z, turn):
        b.box((0.0, long), (-0.19, 0.19), (0.0, 0.18), STONE)
        b.box((0.0, long), (-0.2, 0.2), (high - 0.17, high), STONE)
        n = max(1, round(long / 3.0))
        for k in range(n + 1) if piers else range(1, n):
            u = long * k / n
            b.box((u - 0.25, u + 0.25), (-0.25, 0.25), (0.0, high + 0.12), STONE)
        n = round(long / 0.44)
        with b.slight():
            for k in range(n):
                u = long * (k + 0.5) / n
                for way, across in ((-1, 0.065), (1, 0.065)):
                    front = [(u - 0.065, way * across, 0.18), (u + 0.065, way * across, 0.18)]
                    front += [
                        (u + 0.065, way * across, high - 0.17),
                        (u - 0.065, way * across, high - 0.17),
                    ]
                    b.face(front, STONE.shaded(0.92), (0, way, 0))
                    side = [(u + way * across, -0.065, 0.18), (u + way * across, 0.065, 0.18)]
                    side += [
                        (u + way * across, 0.065, high - 0.17),
                        (u + way * across, -0.065, high - 0.17),
                    ]
                    b.face(side, STONE.shaded(0.92), (way, 0, 0))
                with b.fine():
                    tall = high - 0.35
                    line = [(0.0, 0.11), (0.12 * tall, 0.09), (0.36 * tall, 0.135)]
                    line += [(0.72 * tall, 0.095), (0.86 * tall, 0.1), (tall, 0.12)]
                    b.turned((u, 0, 0.18), (u, 0, 1), line, STONE.shaded(0.96), 6, caps=False)


def urn(b, x, y, z, high=1.6) -> None:
    """A stone pinnacle on a pier."""
    line = [
        (0.0, 0.27),
        (0.14, 0.27),
        (0.3, 0.14),
        (0.45, 0.3),
        (0.62, 0.26),
        (0.7, 0.15),
        (1.0, 0.02),
    ]
    line = [(t * high if t > 0.14 else t, r * (0.75 + high / 6)) for t, r in line]
    b.turned((x, y, z), (x, y, z + 1), line, STONE, 6, start=30)


# The hall


def hall(b: Masonry) -> None:
    for turn in (0, 90, 180, 270):
        with b.side(*HALL, turn) as half:
            holes = []
            if turn == 0:
                at = Opening(0.0, FLOOR + 0.05, 10.8, 11.95, 5.4)
                holes = [giant_window(b, at)]
                with b.moved(0, -0.14, FLOOR + 8.7):
                    b.clock(1.2, GILT, Paint((252, 250, 240), "matte"))
            elif turn == 180:
                shape = Opening(0.0, FLOOR, 13.4, 13.2, 6.7).outline(0, 16)
                b.face([(u, -0.1, v) for u, v in shape], STONE, AHEAD)
                with b.moved(0, -0.1, 0):
                    b.blind_light(Opening(0.0, FLOOR, 10.8, 11.9, 5.4), RIBS)
            wall(b, half, (0.0, EAVES - 0.9), holes, 60 + turn, turn == 270)
            if turn == 0:
                for u in (-8.7, -7.45, 7.45, 8.7):
                    pilaster(b, u)
                cornice(b, half, (EAVES - 0.9, EAVES), 0.55)
            elif turn == 180:
                cornice(b, 6.45, (EAVES - 0.9, EAVES), 0.55, (0, 0))
            else:
                run = (-half, 6.1) if turn == 90 else (-6.1, half)
                b.string_course(run, (EAVES - 0.6, EAVES), STONE, 0.3)
    middle, crown = 6.95, EAVES + 7.0
    with b.moved(0, middle):
        levels = [(EAVES, 9.85, 8.5), (EAVES + 1.0, 9.05, 7.45), (EAVES + 6.6, 5.7, 4.55)]
        b.steep_roof([*levels, (crown, 5.7, 4.55)], SLATE, 300, 0.09, 0.3, 0.42, 4, seen=(0, 270))
        top = [(-5.8, 0.0), (5.8, 0.0), (5.8, 9.3), (-5.8, 9.3)]
        with b.moved(0, -4.65, crown + 0.02):
            b.slates(top, SLATE.shaded(1.06), 340, 0.42, 0.6, run=3)
        b.box((-5.85, 5.85), (-4.7, 4.7), (crown - 0.16, crown), SLATE.shaded(0.86))
        ring = [(-5.6, -4.45), (5.6, -4.45), (5.6, 4.45), (-5.6, 4.45)]
        for a, c in pairwise([*ring, ring[0]]):
            b.cresting((*a, crown), (*c, crown), 1.0, 0.5, LAMP_IRON)
    flag(b, (0.0, middle, crown))


def pilaster(b: Masonry, u: float) -> None:
    low, high = FLOOR + 0.8, EAVES - 1.5
    b.box((u - 0.36, u + 0.36), (-0.24, 0.0), (low, high), STONE.shaded(0.98))
    b.box((u - 0.5, u + 0.5), (-0.36, 0.0), (low - 0.1, low + 0.4), STONE)
    b.box((u - 0.44, u + 0.44), (-0.32, 0.0), (high, high + 0.16), STONE)
    b.box((u - 0.5, u + 0.5), (-0.4, 0.0), (high + 0.16, EAVES - 0.86), STONE)
    with b.fine():
        for k in (-1, 0, 1):
            groove = [(u + 0.18 * k - 0.04, low + 0.6), (u + 0.18 * k + 0.04, low + 0.6)]
            groove += [(u + 0.18 * k + 0.04, high - 0.2), (u + 0.18 * k - 0.04, high - 0.2)]
            b.face([(p, -0.242, q) for p, q in groove], STONE.shaded(0.72), AHEAD)


def giant_window(b: Masonry, at: Opening) -> tuple:
    """The window as wide as the hall: a fan of iron and glass within wedges of white stone, five doors at its foot."""
    rng = random.Random(66)
    r, deep = at.wide / 2, 0.55
    b._reveal(at, deep, STONE.shaded(0.84), 0.0, 24)
    b.spandrels(at, BRICK, 24)
    b.ring(at, 1.3, STONE, 500, 0.16, 0.95, foot=at.spring - at.z, spread=0.025)
    low, spring = at.z, at.spring

    def pane(shape, tone) -> None:
        tints = tuple(tone * (0.8 + 0.5 * (v - low) / (at.top - low)) for _, v in shape)
        b.face([(u, deep, v) for u, v in shape], GLASS._replace(tints=tints), AHEAD)

    def tone() -> float:
        return 1.45 * (1 + rng.gauss(0, 0.16)) * (1.5 if rng.random() < 0.12 else 1.0)

    columns = [-r + 2 * r * k / 8 for k in range(9)]
    rows = [low + (spring - low) * k / 5 for k in range(6)]
    for u0, u1 in pairwise(columns):
        for v0, v1 in pairwise(rows):
            pane([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tone())
    shares, n = (0.0, 0.36, 0.68, 1.0), 12

    def spot(share: float, k: float) -> tuple[float, float]:
        turn = math.pi * k / n
        return share * r * math.cos(turn), spring + share * r * math.sin(turn)

    for s, t in pairwise(shares):
        for k in range(n):
            shape = [spot(s, k), spot(t, k), spot(t, k + 1), spot(s, k + 1)]
            pane(shape if s else shape[1:], tone())
    y = deep - 0.05
    with b.slight():
        for u in columns[1:-1]:
            b.box((u - 0.055, u + 0.055), (y - 0.05, deep), (low, spring), RIBS)
        for v in rows[1:]:
            wide = 0.12 if v > spring - 0.01 else 0.05
            b.box((-r, r), (y - 0.08 if wide > 0.1 else y, deep), (v - wide, v + wide), RIBS)
        for k in range(1, n):
            b._strip(spot(0.36, k), spot(1.0, k), 0.1, RIBS, y)
        for share, wide in ((0.36, 0.12), (0.68, 0.1), (0.985, 0.14)):
            for k in range(2 * n):
                b._strip(spot(share, k / 2), spot(share, k / 2 + 0.5), wide, RIBS, y - 0.01)
        for u in (-4.05, -2.03, 0.0, 2.03, 4.05):
            door(b, u, low, y - 0.1)
    return at.hole


def door(b: Masonry, u: float, z: float, y: float) -> None:
    """One of the hall's double doors, glazed over a panel."""
    wood = Paint((132, 84, 58), "matte")
    b.box((u - 0.86, u + 0.86), (y, y + 0.12), (z, z + 3.2), wood.shaded(0.8))
    for way in (-1, 1):
        a, c = sorted((u + way * 0.05, u + way * 0.76))
        b.face(
            [
                (a, y - 0.01, z + 0.05),
                (c, y - 0.01, z + 0.05),
                (c, y - 0.01, z + 1.0),
                (a, y - 0.01, z + 1.0),
            ],
            wood,
            AHEAD,
        )
        glass = [(a + 0.08, y - 0.01, z + 1.1), (c - 0.08, y - 0.01, z + 1.1)]
        glass += [(c - 0.08, y - 0.01, z + 2.9), (a + 0.08, y - 0.01, z + 2.9)]
        b.face(glass, GLASS.shaded(1.5), AHEAD)


def gable(b: Masonry) -> None:
    """The stepped white gable over the giant window, scrolls down its sides and a winged wheel in a round frame."""
    face = HALL[1][0]
    y = (face - 0.28, face + 0.85)
    steps = ((6.4, 0.0, 0.8), (4.4, 0.8, 1.9), (2.5, 1.9, 4.3))
    for half, z0, z1 in steps:
        low, high = EAVES + z0, EAVES + z1 - 0.2
        b.box((-half, half), y, (low, high), STONE.shaded(0.97))
        with b.moved(0, y[0] - 0.012, 0):
            b.ashlar(
                [(-half, low), (half, low), (half, high), (-half, high)],
                STONE,
                round(60 + half),
                0.4,
                (0.7, 1.2),
                spread=0.03,
                joint=0.66,
            )
        reach = half + 0.2
        for run in ((-reach, reach),) if half > 3 else ((-reach, -1.42), (1.42, reach)):
            b.box(run, (y[0] - 0.16, y[1] + 0.1), (high, high + 0.22), STONE, 0.04, STONE)
    for way in (-1, 1):
        for centre, r, z in ((5.25, 0.78, 0.82), (3.3, 0.84, 1.92)):
            scroll(b, way * centre, y, EAVES + z, r, way)
        urn(b, way * 6.15, face + 0.25, EAVES + 0.8, 1.9)
        urn(b, way * 4.15, face + 0.25, EAVES + 1.9, 1.7)
    top = EAVES + 4.3
    round_head = [(2.35, top), *arc(0, top, 2.35, 0, 180, 14)[1:-1], (-2.35, top)]
    b.sheet("side", [(-2.35, top - 0.2), (2.35, top - 0.2), *round_head], y, STONE.shaded(0.97))
    with b.even():
        front = [(2.3, top - 0.2), *arc(0, top, 2.3, 0, 180, 14), (-2.3, top - 0.2)]
        b.face([(u, y[0] - 0.012, v) for u, v in front], STONE, AHEAD)
    rim = [
        (2.42 * math.cos(math.pi * k / 14), sum(y) / 2, top + 2.42 * math.sin(math.pi * k / 14))
        for k in range(15)
    ]
    for p, q in pairwise(rim):
        p, q = Vector(p), Vector(q)
        out = Vector(((p.x + q.x) / 2, 0, (p.z + q.z) / 2 - top)).normalized()
        with b.moved(0, 0, 0):
            front, back = y[0] - 0.14, y[1] + 0.08
            low0, low1 = p - out * 0.24, q - out * 0.24
            b.face(
                [(p.x, front, p.z), (q.x, front, q.z), (q.x, back, q.z), (p.x, back, p.z)],
                STONE.shaded(1.03),
                out,
            )
            b.face(
                [
                    (low0.x, front, low0.z),
                    (low1.x, front, low1.z),
                    (q.x, front, q.z),
                    (p.x, front, p.z),
                ],
                STONE,
                AHEAD,
            )
            b.face(
                [
                    (low0.x, front, low0.z),
                    (low1.x, front, low1.z),
                    (low1.x, y[0], low1.z),
                    (low0.x, y[0], low0.z),
                ],
                STONE.shaded(0.74),
                -out,
            )
    urn(b, 0.0, sum(y) / 2, top + 2.3, 2.0)
    with b.moved(0, y[0] - 0.01, EAVES + 3.95):
        crest(b, 1.36)


def scroll(b: Masonry, x: float, y: tuple[float, float], z: float, r: float, way: int) -> None:
    """A stone scroll in the corner of a step: a sweep down from it that ends in a curl."""
    near, far = y[0] + 0.04, y[0] + 0.52
    shape = [(x + way * r, z), (x - way * r, z)]
    for t in (0, 0.12, 0.25, 0.4, 0.6, 0.8, 1):
        up = 1.3 * r * (1 - math.sin(math.pi / 2 * t)) ** 1.15 + 0.14
        shape.append((x - way * r + way * 2 * r * t, z + up))
    b.sheet("side", shape, (near, far), STONE.shaded(0.95), edge=STONE.shaded(1.02))
    for u, v, size in ((0.66, 0.36, 0.36), (-0.74, 1.12, 0.26)):
        spot = Vector((x + way * u * r, far, z + v * r))
        line = [(0.0, size * r), (0.56, size * r), (0.6, 0.8 * size * r)]
        b.turned(spot, spot + Vector((0, -1, 0)), line, STONE, 10)
        with b.fine():
            eye = spot + Vector((0, -0.59, 0))
            line = [(0.0, 0.55 * size * r), (0.04, 0.45 * size * r), (0.05, 0.0)]
            b.turned(eye, eye + Vector((0, -1, 0)), line, STONE.shaded(0.8), 8)


def crest(b: Masonry, r: float) -> None:
    """The railway's sign: a gilt wheel with wings on a crimson field."""
    b.turned(
        (0, 0, 0),
        (0, -1, 0),
        [(0.0, r), (0.1, r), (0.14, 0.94 * r), (0.1, 0.84 * r), (0.03, 0.84 * r)],
        GILT,
        20,
        caps=False,
    )
    b.face([(u, -0.03, v) for u, v in arc(0, 0, 0.85 * r, 0, 360, 20)[:-1]], CRIMSON, AHEAD)
    with b.slight():
        wheel, low = 0.3 * r, -0.26 * r
        with b.moved(0, 0, low):
            line = [(0.03, wheel), (0.1, wheel), (0.1, 0.72 * wheel), (0.03, 0.72 * wheel)]
            b.turned((0, 0, 0), (0, -1, 0), line, GILT, 14, caps=False)
            for k in range(3):
                a = (
                    Vector((math.cos(math.pi * k / 3 + 0.5), math.sin(math.pi * k / 3 + 0.5)))
                    * 0.8
                    * wheel
                )
                b._strip(tuple(-a), tuple(a), 0.2 * wheel, GILT, -0.08)
        for way in (-1, 1):
            for k in range(4):
                foot = (way * (0.1 + 0.05 * k) * r, (0.02 + 0.07 * k) * r)
                tip = (way * (0.5 + 0.07 * k) * r, (0.12 + 0.14 * k) * r)
                b._strip(
                    foot, tip, 0.115 * r, GILT.shaded(1.0 if k % 2 else 0.86), -0.07 - 0.008 * k
                )


def flag(b: Masonry, at: tuple[float, float, float]) -> None:
    """The railway's flag, blue and gold, on a white pole."""
    x, y, z = at
    b.turned((x, y, z), (x, y, 99), [(0.0, 0.2), (0.3, 0.2), (0.34, 0.11), (6.4, 0.06)], STONE, 8)
    b.ball((x, y, z + 6.5), 0.14, GILT, 8)
    long, deep, n = 3.4, 1.9, 9

    def cloth(share: float, up: float) -> Vector:
        wave = 0.24 * math.sin(6.4 * share - 0.9 * up) * share**0.7
        return Vector((x + 0.07 + long * share, y - wave, z + 4.3 + deep * up - 0.32 * share**1.6))

    for k in range(n):
        s, t = k / n, (k + 1) / n
        for low, high, paint in ((0.0, 1 / 3, ROYAL), (1 / 3, 2 / 3, GILT), (2 / 3, 1.0, ROYAL)):
            shape = [cloth(s, low), cloth(t, low), cloth(t, high), cloth(s, high)]
            light = 1.0 + 0.22 * math.cos(6.4 * (s + t) / 2 - 0.45)
            for way in (-1, 1):
                b.face(shape, paint.shaded(light), (0, way, 0))


def marquise(b: Masonry) -> None:
    """The canopy of iron and glass over the hall's doors, hung from its wall on gilt rods, the station's name on its edge."""
    face, out = HALL[1][0], 3.0
    high, low = FLOOR + 4.5, FLOOR + 3.75
    half, wide = 5.9, 6.3
    glass = Paint((150, 188, 210), "window")
    n = 14
    for k in range(n):
        s, t = -1 + 2 * k / n, -1 + 2 * (k + 1) / n
        for a, c in pairwise((0.0, 0.5, 1.0)):

            def at(share, down):
                return (
                    share * (half + (wide - half) * down),
                    face - out * down,
                    high + (low - high) * down,
                )

            b.face([at(s, c), at(t, c), at(t, a), at(s, a)], glass, (0, -0.3, 1))
    for k in range(n + 1):
        s = -1 + 2 * k / n
        ends = [(s * half, face, high + 0.03), (s * wide, face - out, low + 0.03)]
        b.bar(ends, 0.075 if k % 7 else 0.12, 0.09, RIBS)
    middle = [
        (-(half + wide) / 2, face - out / 2, (high + low) / 2 + 0.03),
        ((half + wide) / 2, face - out / 2, (high + low) / 2 + 0.03),
    ]
    b.bar(middle, 0.07, 0.07, RIBS)
    b.box((-half, half), (face - 0.12, face), (high - 0.1, high + 0.12), RIBS)
    edge = face - out
    b.box(
        (-wide - 0.06, wide + 0.06),
        (edge - 0.1, edge + 0.06),
        (low - 0.24, low + 0.06),
        RIBS,
        0.02,
        RIBS.shaded(1.3),
    )
    for way in (-1, 1):
        side = [
            (way * half, face, high - 0.05),
            (way * wide, edge, low - 0.05),
            (way * wide, edge, low - 0.24),
            (way * half, face, high - 0.3),
        ]
        b.face(side, RIBS, (way, 0, 0))
    with b.fine():
        pitch = 0.3
        n = round(2 * wide / pitch)
        for k in range(n):
            u = -wide + 2 * wide * (k + 0.5) / n
            drop = [
                (u - 0.13, low - 0.24),
                (u - 0.06, low - 0.4),
                (u, low - 0.47),
                (u + 0.06, low - 0.4),
                (u + 0.13, low - 0.24),
            ]
            b.face([(p, edge - 0.02, q) for p, q in drop], RIBS.shaded(1.1), AHEAD)
    for u in (-5.3, -1.8, 1.8, 5.3):
        b.tube((u * 0.98, face - 0.16, FLOOR + 6.9), (u, edge + 0.15, low + 0.1), 0.045, GILT, 5)
        b.ball((u * 0.98, face - 0.2, FLOOR + 6.9), 0.13, GILT, 8)
    with b.on_wall(0, -edge + 0.16):
        long, deep, foot = 5.6, 0.86, low - 0.42
        b.box(
            (-long / 2 - 0.07, long / 2 + 0.07),
            (-0.02, 0.07),
            (foot - 0.06, foot + deep + 0.06),
            GILT.shaded(0.8),
        )
        b.framed_words("KRAKOW", long, deep, foot, ROYAL, LETTERS, GILT, share=0.7)


# The towers


def tower(b: Masonry, rng: random.Random, side: int) -> None:
    """One of the two towers beside the hall: four floors of brick and white stone, a balustrade and a dome of old copper."""
    x, y = mirrored(TOWER, side), (-2.25, 3.25)
    top = FLOOR + 20.4
    for turn in (0, 90, 180, 270):
        with b.side(x, y, turn) as half:
            seen = turn in (0, 270)
            holes = []
            if turn == 0:
                holes += windows(b, rng, (0.0,), (FLOOR + 1.6, 1.0, 2.7), 700, True)
            if turn == 0 or (seen and side < 0):
                holes += windows(b, rng, (0.0,), (FLOOR + 7.0, 1.5, 3.8), 710, True)
                balcony(b, FLOOR + 6.62)
            holes += windows(b, rng, (-0.76, 0.76), (FLOOR + 16.55, 0.86, 2.25), 720 + turn, seen)
            wall(b, half, (0.0, top - 0.9), holes, 70 + turn, turn == 0)
            if turn == 0 or side < 0 or turn == 90:
                with b.moved(0, 0, FLOOR + 13.7):
                    roundel(b)
            for z, high, out in ((5.55, 0.5, 0.18), (11.6, 0.45, 0.16), (15.6, 0.4, 0.15)):
                b.string_course((-half, half), (FLOOR + z, FLOOR + z + high), STONE, out)
            corners(b, half, (FLOOR + 0.9, top - 0.9), 730 + turn, 0.56, (0.98, 0.54))
            cornice(b, half, (top - 0.9, top + 0.02), 0.5)
    u, v = sum(x) / 2, sum(y) / 2
    reach = 2.75 + 0.22
    with b.moved(u, v, top):
        b.box((-3.25, 3.25), (-3.25, 3.25), (0.0, 0.16), STONE, 0.03, STONE)
        ring = [(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach)]
        for a, c in pairwise([*ring, ring[0]]):
            balustrade(b, a, c, 0.16, 0.95)
        for a in ring:
            urn(b, *a, 1.2, 1.7)
        drum = 2.1 / math.cos(math.pi / 8)
        line = [
            (0.1, drum),
            (1.3, drum),
            (1.32, drum + 0.16),
            (1.5, drum + 0.16),
            (1.55, drum - 0.1),
        ]
        b.turned((0, 0, 0), (0, 0, 1), line, STONE, 8, start=22.5)
        dome(b, 1.5, 2.3, 9.2, 740 + side)
        b.finial((0, 0, 10.6), 2.2, GILT, 0.11, 8)


@slightly
def balcony(b: Masonry, z: float) -> None:
    b.box((-1.25, 1.25), (-0.72, 0.0), (z, z + 0.26), STONE, 0.04, STONE)
    for u in (-0.9, 0.9):
        shape = [
            (0.0, z),
            (-0.6, z),
            (-0.5, z - 0.2),
            (-0.2, z - 0.36),
            (-0.12, z - 0.62),
            (0.0, z - 0.68),
        ]
        for way in (-1, 1):
            b.face([(u + way * 0.13, v, w) for v, w in shape], STONE.shaded(0.94), (way, 0, 0))
        for (v0, w0), (v1, w1) in pairwise(shape[1:]):
            b.face(
                [(u - 0.13, v0, w0), (u + 0.13, v0, w0), (u + 0.13, v1, w1), (u - 0.13, v1, w1)],
                STONE,
                (0, -1, -0.6),
            )


@slightly
def roundel(b: Masonry) -> None:
    """A round window in a wide white ring."""
    line = [(0.0, 1.05), (0.09, 1.05), (0.14, 0.98), (0.14, 0.78), (0.06, 0.7), (0.0, 0.7)]
    b.turned((0, 0, 0), (0, -1, 0), line, STONE, 14, caps=False)
    b.face([(u, -0.012, v) for u, v in arc(0, 0, 0.74, 0, 360, 14)[:-1]], GLASS.shaded(1.35), AHEAD)
    with b.slight():
        for a, c in (((-0.7, 0), (0.7, 0)), ((0, -0.7), (0, 0.7))):
            b._strip(a, c, 0.06, FRAME, -0.03)


DOME = (
    (0.0, 1.0),
    (0.03, 1.07),
    (0.08, 1.07),
    (0.16, 1.02),
    (0.3, 0.92),
    (0.45, 0.8),
    (0.57, 0.73),
    (0.585, 0.85),
    (0.64, 0.87),
    (0.7, 0.85),
    (0.77, 0.75),
    (0.83, 0.6),
    (0.88, 0.42),
    (0.93, 0.2),
    (1.0, 0.05),
)
"""How wide a dome is at each share of its height: a bell that swells out once more into a cap."""


def dome(b: Masonry, z: float, r: float, high: float, seed: int) -> None:
    """A bell of eight sides in sheets of old copper, with a rib up each corner."""
    rng = random.Random(seed)
    wide = r / math.cos(math.pi / 8)

    def spot(k: float, level: tuple[float, float], out: float = 0.0) -> Vector:
        turn = math.pi * (k + 0.5) / 4
        share, size = level
        return Vector(
            (
                (wide * size + out) * math.cos(turn),
                (wide * size + out) * math.sin(turn),
                z + high * share,
            )
        )

    for k in range(8):
        for low, top in pairwise(DOME):
            a, c, d, e = spot(k, low), spot(k + 1, low), spot(k + 1, top), spot(k, top)
            out = (a + c + d + e) / 4
            out.z = 0.0
            tone = COPPER.varied(rng, 0.06)
            shade = (0.84, 0.84, 1.06, 1.06) if top[1] < low[1] else (0.7, 0.7, 0.9, 0.9)
            b.face(
                [a, c, d, e],
                tone._replace(tints=shade),
                out + Vector((0, 0, 0.4 if top[1] < low[1] else -0.3)),
            )
            with b.fine():
                for s in (1 / 3, 2 / 3):
                    p, q = a.lerp(c, s), e.lerp(d, s)
                    way = out.normalized() * 0.03
                    side = (c - a).normalized() * 0.02
                    b.face(
                        [p - side + way, p + side + way, q + side + way, q - side + way],
                        tone.shaded(1.16),
                        out,
                    )
                lip = [a + out.normalized() * 0.02, c + out.normalized() * 0.02]
                up = Vector((0, 0, 0.05))
                b.face([lip[0], lip[1], lip[1] + up, lip[0] + up], tone.shaded(0.66), out)
        way = math.pi * (k + 0.5) / 4
        side = Vector((-math.sin(way), math.cos(way), 0)) * 0.1
        for low, top in pairwise(DOME[1:-1]):
            p, q, pp, qq = (
                spot(k, low, -0.02),
                spot(k, top, -0.02),
                spot(k, low, 0.09),
                spot(k, top, 0.09),
            )
            for turn in (-1, 1):
                out = side * turn + Vector((math.cos(way), math.sin(way), 0)) * 0.08
                b.face(
                    [p + side * turn, pp, qq, q + side * turn],
                    COPPER.shaded(1.14 if turn < 0 else 1.0),
                    out,
                )


def back_tower(b: Masonry, rng: random.Random, side: int) -> None:
    """One of the slimmer towers behind the hall, under a pointed roof of slates."""
    x, y, top = (side * 8.2 - 1.7, side * 8.2 + 1.7), (12.7, 16.1), FLOOR + 18.6
    for turn in (0, 90, 180, 270):
        with b.side(x, y, turn) as half:
            seen = turn in (0, 270)
            holes = windows(b, rng, (0.0,), (top - 3.7, 1.0, 2.2), 800 + turn, seen)
            wall(b, half, (0.0, top - 0.5), holes, 80 + turn, False)
            corners(b, half, (FLOOR + 5.0, top - 0.55), 810 + turn, 0.52, (0.62, 0.38))
            b.string_course((-half, half), (top - 4.35, top - 4.1), STONE, 0.1)
            cornice(b, half, (top - 0.55, top), 0.32, blocks=False)
    with b.moved(side * 8.2, 14.4):
        levels = [(top, 1.98, 1.98), (top + 1.7, 1.28, 1.28), (top + 4.2, 0.4, 0.4)]
        b.steep_roof(levels, SLATE, 820 + side, 0.07, 0.27, 0.34, 3, seen=(0, 270))
        cap = [(4.15, 0.62), (4.4, 0.72), (5.3, 0.06)]
        b.turned((0, 0, top), (0, 0, 99), cap, SLATE.shaded(0.9), 4, start=45)
        b.finial((0, 0, top + 5.2), 1.7, LAMP_IRON, 0.08)


# The wings


def wing(b: Masonry, rng: random.Random, side: int) -> None:
    """An arcade to the platform, over it a terrace behind a balustrade and a floor of white-framed windows under slates."""
    x = mirrored(WING, side)
    bays = (-2.33, 0.0, 2.33)
    for turn in (0, 180):
        with b.side(x, (0.0, 9.6), turn) as half:
            holes = []
            for k, u in enumerate(bays):
                at = Opening(u, FLOOR, 1.95, 4.6, 0.975)
                if turn:
                    b.blind_light(at, PORTAL)
                    continue
                holes.append(
                    b.arched_window(
                        at,
                        rng,
                        PORTAL,
                        STONE.shaded(0.9),
                        (1, 1),
                        0.3,
                        0.1,
                        None,
                        blind=None,
                        meet=0.62,
                        bar=0.07,
                        glass=GLASS.shaded(1.2),
                    )
                )
                b.ring(at, 0.19, STONE, 850 + k, 0.09, 0.4, foot=at.spring - at.z, spread=0.03)
            wall(b, half, (0.0, TERRACE - 0.6), holes, 90 + turn, turn == 0)
            cornice(b, half, (TERRACE - 0.6, TERRACE), 0.3, (0, 0))
            if turn == 0:
                for u in (-1.165, 1.165):
                    b.box((u - 0.21, u + 0.21), (-0.1, 0.02), (FLOOR, FLOOR + 3.7), STONE)
                    b.box((u - 0.28, u + 0.28), (-0.17, 0.02), (FLOOR + 3.3, FLOOR + 3.55), STONE)
                b.face(
                    [
                        (u, v, FLOOR + 0.02)
                        for u, v in ((-3.5, 0), (3.5, 0), (3.5, 0.4), (-3.5, 0.4))
                    ],
                    BASE,
                    (0, 0, 1),
                )
    with b.moved(x[0], 0.0, TERRACE + 0.01):
        shape = [(0.0, 0.0), (x[1] - x[0], 0.0), (x[1] - x[0], 2.6), (0.0, 2.6)]
        b.face([(u, v, 0.0) for u, v in shape], FLAGS, (0, 0, 1))
    balustrade(b, (x[0] + 0.25, 0.08), (x[1] - 0.25, 0.08), TERRACE, 1.0)
    eaves = FLOOR + 10.6
    for turn in (0, 180):
        with b.side(x, (2.6, 9.6), turn) as half:
            holes = windows(
                b, rng, bays, (TERRACE + 0.85, 1.3, 2.75), 870 + turn, turn == 0, gables=turn == 0
            )
            wall(b, half, (TERRACE, eaves - 0.5), holes, 95, turn == 0, base=False)
            cornice(b, half, (eaves - 0.55, eaves), 0.34, (0, 0), blocks=turn == 0)
    long, middle, deep = x[1] - x[0], 6.1, 3.5
    levels = [(eaves, deep + 0.42), (eaves + 2.5, deep - 1.1), (eaves + 3.5, 0.0)]
    for k, ((z0, d0), (z1, d1)) in enumerate(pairwise(levels)):
        run = math.hypot(d0 - d1, z1 - z0)
        shape = [(0.0, 0.0), (long, 0.0), (long, run), (0.0, run)]
        with b.on_slope((x[0], middle - d0, z0), 0, (z1 - z0) / (d0 - d1)):
            b.slates(shape, SLATE, 880 + k + side, 0.28, 0.38, run=4)
        with b.on_slope((x[1], middle + d0, z0), 180, (z1 - z0) / (d0 - d1)):
            b.slates(shape, SLATE, 890 + k, 0.28, 0.38, run=6, plain=True)
    for u, way in ((x[0], -1), (x[1], 1)):
        end = [(middle - d, z) for z, d in levels] + [(middle + d, z) for z, d in levels[1::-1]]
        b.face([(u, v, w) for v, w in end], BRICK, (way, 0, 0))
    b.capping(
        (x[0], middle, eaves + 3.52), (x[1], middle, eaves + 3.52), SLATE.shaded(0.75), 9, 0.11, 0.6
    )
    for share in (0.33, 0.67):
        b.stack(
            (x[0] + long * share, middle + 1.2),
            (1.1, 0.86),
            (eaves + 2.2, eaves + 5.0),
            BRICK,
            STONE,
        )


def pavilion(b: Masonry, rng: random.Random, side: int) -> None:
    """The pavilion at a wing's end, two tall floors under a mansard with a crested top."""
    x, y = mirrored(PAVILION, side), (-0.5, 10.2)
    eaves = FLOOR + 11.8
    for turn in (0, 90, 180, 270):
        with b.side(x, y, turn) as half:
            front = turn % 180 == 0
            spots = (-1.02, 1.02) if front else (-3.17, 0.0, 3.17)
            seen = turn == 0 or (turn == 270 and side < 0)
            low, high = (FLOOR + 1.2, 1.3, 3.15), (FLOOR + 6.8, 1.25, 2.85)
            holes = []
            if turn == 270 and side > 0:
                holes += windows(b, rng, (3.17,), high, 900, True)
            else:
                holes += windows(b, rng, spots, low, 910 + turn, seen)
                holes += windows(b, rng, spots, high, 920 + turn, seen, gables=seen)
            wall(b, half, (0.0, eaves - 0.7), holes, 98 + turn, seen)
            b.string_course((-half, half), (FLOOR + 5.45, FLOOR + 6.0), STONE, 0.18)
            corners(b, half, (FLOOR + 0.9, FLOOR + 5.4), 930 + turn, 0.5, (0.76, 0.44))
            corners(b, half, (FLOOR + 6.0, eaves - 0.7), 940 + turn, 0.5, (0.76, 0.44))
            cornice(b, half, (eaves - 0.7, eaves), 0.42, blocks=seen)
    wide, deep = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    with b.moved(sum(x) / 2, sum(y) / 2):
        levels = [(eaves, wide + 0.46, deep + 0.46), (eaves + 0.9, wide - 0.05, deep - 0.05)]
        levels += [(eaves + 3.7, wide - 0.95, deep - 0.95), (eaves + 4.0, wide - 0.95, deep - 0.95)]
        b.steep_roof(levels, SLATE, 950 + side, 0.08, 0.28, 0.38, 4, seen=(0, 270))
        crown, u, v = eaves + 4.0, wide - 0.95, deep - 0.95
        b.box(
            (-u - 0.12, u + 0.12), (-v - 0.12, v + 0.12), (crown - 0.14, crown), SLATE.shaded(0.86)
        )
        with b.moved(-u, -v, crown + 0.01):
            b.slates(
                [(0.0, 0.0), (2 * u, 0.0), (2 * u, 2 * v), (0.0, 2 * v)],
                SLATE.shaded(1.06),
                970,
                0.42,
                0.6,
                run=2,
            )
        ring = [(-u, -v), (u, -v), (u, v), (-u, v)]
        for a, c in pairwise([*ring, ring[0]]):
            b.cresting((*a, crown), (*c, crown), 0.75, 0.42, LAMP_IRON)
        for w in (-2.5, 2.5):
            b.stack((0.0, w), (1.25, 0.95), (crown - 0.5, crown + 2.2), BRICK, STONE)


# What stands about


def palm(b: Masonry, high: float, seed: int) -> None:
    """A palm in a tub of staves."""
    rng = random.Random(seed)
    b.turned(
        (0, 0, 0),
        (0, 0, 1),
        [(0.0, 0.42), (0.78, 0.55), (0.82, 0.55), (0.82, 0.47), (0.74, 0.46)],
        TUB,
        10,
        caps=False,
    )
    b.turned(
        (0, 0, 0.72),
        (0, 0, 1),
        [(0.0, 0.0), (0.02, 0.47)],
        Paint((74, 58, 44), "matte"),
        10,
        caps=False,
    )
    with b.fine():
        for z, r in ((0.2, 0.46), (0.6, 0.53)):
            b.turned(
                (0, 0, z), (0, 0, z + 1), [(0.0, r), (0.07, r + 0.012)], LAMP_IRON, 10, caps=False
            )
    b.turned(
        (0, 0, 0.7),
        (0, 0, 1),
        [(0.0, 0.2), (0.3, 0.14), (high - 0.8, 0.1), (high - 0.62, 0.15), (high - 0.5, 0.05)],
        TRUNK,
        7,
    )
    for k in range(11):
        turn = math.tau * k / 11 + rng.uniform(-0.15, 0.15)
        reach, lift = rng.uniform(1.35, 1.75), rng.uniform(0.25, 0.95)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        side = Vector((-way.y, way.x, 0))
        points = []
        for i in range(4):
            t = i / 3
            points.append(
                way * reach * t
                + Vector((0, 0, high + lift * math.sin(math.pi * 0.72 * t) - 0.75 * t**2.4))
            )
        green = LEAVES.varied(rng, 0.16)
        for i, (p, q) in enumerate(pairwise(points)):
            w0, w1 = (0.06, 0.2, 0.18, 0.02)[i : i + 2]
            for hand in (-1, 1):
                drop = Vector((0, 0, -0.45))
                a, c = p + hand * w0 * side + drop * w0, q + hand * w1 * side + drop * w1
                for up in (1, -1):
                    b.face(
                        [p, a, c, q],
                        green.shaded(1.06 if hand > 0 else 0.9),
                        (side * hand * 0.4 + Vector((0, 0, 1))) * up,
                    )
                with b.fine():
                    for s in (0.2, 0.6):
                        m, e = p.lerp(q, s), p.lerp(q, s + 0.35)
                        tip = (
                            p.lerp(q, s + 0.5)
                            + hand * side * (0.16 + 0.2 * math.sin(math.pi * (i + s) / 3))
                            + Vector((0, 0, -0.1))
                        )
                        for up in (1, -1):
                            b.face([m, tip, e], green.shaded(1.12), Vector((0, 0, up)))


def candelabra(b: Masonry, high: float) -> None:
    """A tall lamp of cast iron with four globes round a fifth."""
    line = [(0.0, 0.26), (0.16, 0.26), (0.22, 0.17), (0.6, 0.15), (0.72, 0.19), (0.8, 0.08)]
    line += [(high - 0.62, 0.05), (high - 0.54, 0.1), (high - 0.44, 0.045), (high, 0.04)]
    b.turned((0, 0, 0), (0, 0, 1), line, LAMP_IRON, 6)
    globes = [Vector((0, 0, high + 0.22))]
    for k in range(4):
        turn = math.pi / 4 + math.pi / 2 * k
        way = Vector((math.cos(turn), math.sin(turn), 0))
        foot = Vector((0, 0, high - 0.5))
        curve = [
            foot,
            foot + way * 0.4 + Vector((0, 0, -0.1)),
            foot + way * 0.66 + Vector((0, 0, 0.18)),
        ]
        b.bar(curve, 0.05, 0.05, LAMP_IRON, tuple(Vector((-way.y, way.x, 0))))
        globes.append(foot + way * 0.66 + Vector((0, 0, 0.36)))
    for spot in globes:
        b.ball(spot, 0.215, LAMPGLASS, 6)
        with b.fine():
            b.ball(spot, 0.235, LAMPGLASS, 14)
            b.turned(
                spot + Vector((0, 0, 0.22)),
                spot + Vector((0, 0, 1)),
                [(0.0, 0.07), (0.1, 0.0)],
                LAMP_IRON,
                7,
            )


def platform_life(b: Masonry, rng: random.Random) -> None:
    z = FLOOR
    for x in (-30.2, -15.2, 15.2, 30.2):
        with b.moved(x, -5.1, z):
            candelabra(b, 4.6)
    for x in (-34.0, -8.0, 18.0):
        with b.moved(x, -16.75, z):
            candelabra(b, 4.4)
    for x, y in ((-8.0, -2.55), (8.0, -2.55), (-22.6, -1.55), (22.6, -1.55)):
        with b.moved(x, y, z):
            palm(b, 3.5, round(3 * x))
    for x in (-25.4, -18.7, 18.7, 25.4):
        with b.moved(x, -1.05, z):
            b.seat(2.2, BENCH, rng, chamfer=0)
    for k, x in enumerate((-20.2, -17.0, 17.0, 20.2)):
        with b.moved(x, -2.75, z):
            b.bed(
                (-1.3, 1.3),
                (-0.62, 0.62),
                GERANIUM if k in (0, 3) else MARIGOLD,
                960 + k,
                KERB,
                many=11,
                grain=0.3,
            )
    leather = [
        Paint(rgb, "matte") for rgb in ((150, 72, 30), (188, 140, 80), (132, 28, 32), (46, 64, 112))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[2], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[3], (1.02, 0.6, 0.56)),
        (-0.1, 0.1, 10, leather[1], (0.78, 0.5, 0.46)),
        (-0.7, 0.1, 13, leather[0], (0.8, 0.46, 0.4)),
    ]
    with b.moved(-11.6, -4.6, z, 5):
        b.trolley(rng, BENCH, [loads[1], loads[0], loads[2]], 10, 6)
    with b.moved(12.4, -4.5, z, 8):
        for x, y, turn, paint, size in loads:
            low = 0.0 if x in (0.35, -0.78) else 0.5
            with b.moved(1.2 * x, y, low, turn):
                b.trunk(size, paint)
    black = Paint((46, 46, 54), "matte")
    with b.passing(1.6, -4.9, z, -70, Look(black, "top", black, hair=black)):
        b.stationmaster()
    navy, cloth = Paint((44, 58, 104), "matte"), Paint((196, 186, 160), "matte")
    porter = Look(navy, "cap", Paint((178, 40, 34), "matte"), legs=navy.shaded(0.8))
    with b.passing(-14.2, -4.3, z, 10, porter):
        b.gentleman(porter)
    with b.moved(-14.2, -4.42, z + 1.42, 12):
        b.sack(rng, 0.8, cloth)
    straw = Paint((226, 190, 112), "matte")
    people = (
        (-26.6, -3.9, -60, Look(Paint((52, 84, 66), "matte"), "top"), None),
        (-19.4, -4.4, -110, Look(Paint((112, 62, 146), "matte"), "bonnet", black, lady=True), None),
        (-18.4, -4.2, -70, Look(Paint((110, 88, 60), "matte"), "straw", straw), leather[1]),
        (-5.6, -4.4, -80, Look(Paint((178, 40, 58), "matte"), "bonnet", black, lady=True), None),
        (5.4, -5.0, -100, Look(Paint((216, 190, 132), "matte"), "straw", straw, lady=True), None),
        (9.6, -4.4, -60, Look(Paint((58, 112, 86), "matte"), "straw", straw, lady=True), None),
        (18.4, -4.3, -90, Look(navy, "top"), leather[0]),
        (22.0, -4.4, -70, Look(Paint((78, 70, 60), "matte"), "top"), leather[2]),
        (-4.0, -15.6, 70, Look(Paint((62, 84, 128), "matte"), "bonnet", straw, lady=True), None),
    )
    for x, y, turn, look, bag in people:
        with b.passing(x, y, z, turn, look, bag):
            b.gentleman(look, bag)
    violet, pale = Paint((140, 96, 176), "matte"), Paint((226, 214, 236), "matte")
    blue = Look(Paint((70, 116, 170), "matte"), "bonnet", straw, lady=True)
    for x, turn in ((-28.0, -110), (20.6, -60)):
        with b.passing(x, -4.0, z, turn, blue):
            b.lady_with_parasol(blue, violet, pale)
        with b.moved(x, -4.0, z, turn), b.slight():
            top = Vector((0.08, -0.12, 2.0))
            for k in range(8):
                a, c = (
                    top + Vector((0.5 * math.cos(t), 0.5 * math.sin(t), -0.19))
                    for t in (math.tau * k / 8, math.tau * (k + 1) / 8)
                )
                b.face([top, a, c], violet if k % 2 else pale, (0, 0, 1))
    for x, y in ((-37.5, -0.8), (-21.0, -16.7)):
        with b.moved(x, y, z):
            b.name_board("KRAKOW", 4.0, ROYAL, LETTERS, LAMP_IRON, 0.7, 1.7)
