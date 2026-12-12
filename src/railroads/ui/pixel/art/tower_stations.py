"""Stations at their third level (railroads.ui.pixel.art.stations): the stations of towns, each with
a tower to be seen from afar and each after a real one:

- the one at Point of Rocks, Maryland: red brick banded with pale stone under steep slates, a tall
  tower at its end running up through a flared roof and a belfry into a spire, and a low gabled
  wing for baggage at the other;
- the one at Waterbury, Vermont: long, low and rose-red with a tower in its middle under a bell of
  slate, great panelled chimneys and a canopy on brackets all along the platform.

Each is built with the middle of the track nearest it along v = 0 and its platform at -v."""

import itertools
import math

from railroads.ui.pixel.art.harbour import Wall, barrel, crate, dray, sacks
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.station_parts import (
    EDGE_FROM_TRACK,
    FRONT,
    Platform,
    Sash,
    bench,
    bracket,
    bush,
    child,
    chimney,
    dentils,
    door,
    dormer,
    finial,
    flower_bed,
    freight_door,
    gentleman,
    hedge,
    hipped,
    lady,
    lantern,
    lay,
    name_board,
    opening,
    planter,
    platform,
    porter,
    quoins,
    ridge,
    sign,
    skirt,
    sloping,
    stacked,
    stationmaster,
    tree,
    trolley,
    trunk,
    walls,
    window,
    yard,
)

# The station with a spire.

RED_BRICK = Paint((182, 80, 56), Stuff.BRICK)
BAND_STONE = Paint((218, 204, 174), Stuff.ASHLAR)
PURPLE_SLATE = Paint((96, 92, 98), Stuff.SLATES)
CANOPY_METAL = Paint((92, 86, 84), Stuff.SEAMED, 0.6)
DARK_BROWN = Paint((84, 58, 44), Stuff.TIMBER)
CREAM_TIMBER = Paint((234, 218, 178), Stuff.TIMBER)
PLANK_DOOR = Paint((112, 84, 62), Stuff.BOARDS, 0.24)
OAK_DOOR = Paint((76, 52, 42), Stuff.BOARDS, 0.2)
PALE_BOARD = Paint((240, 234, 216), Stuff.LETTERS, 0.32)
TWIN_STACK = Paint((196, 82, 54), Stuff.BRICK)
RED_PAVING = Platform(
    Paint((146, 80, 64), Stuff.BRICK),
    Paint((204, 194, 170), Stuff.COPING),
    Paint((148, 140, 126), Stuff.ASHLAR),
    1.05,
    6.0,
    (-22.0, 22.0),
)
HOODED = Sash(Paint((226, 212, 176)), (2, 2), None, 0.1, BAND_STONE, BAND_STONE, 0.22, 0.30)


def spire_station(s: Scene) -> None:
    """The banded brick station with its tower and spire at the end along +u."""
    platform(s, RED_PAVING)
    front, floor = RED_PAVING.back, RED_PAVING.high
    yard(s, (-21.0, 22.0), (front - 14.5, front + 1.0))
    u, v = (-5.4, 7.4), (front - 9.0, front)
    eaves, top = floor + 6.9, floor + 12.6
    _banded(s, u, v, floor, eaves)
    sides = walls(s, u, v)
    track, _, street, start = sides
    for at in (1.6, 6.4, 9.6):
        window(track, at, floor + 1.15, 1.1, 2.15, HOODED)
    for at in (4.0, 11.6):
        door(track, at, floor + 0.05, 1.35, 3.1, OAK_DOOR, HOODED, 0.55)
    for at in (1.6, 4.4, 8.4, 11.2):
        window(street, at, floor + 1.15, 1.1, 2.15, HOODED)
        window(street, at, floor + 4.6, 1.0, 1.75, HOODED)
    for at in (2.4, 6.6):
        window(start, at, floor + 4.6, 1.0, 1.75, HOODED)
    s.thing()
    _clipped_roof(s, u, v, (eaves, top), 0.65, 0.55, 2.3)
    _paired_dormer(s, -2.6, front + 0.06, floor, eaves)
    _stick_dormer(s, 3.4, front + 0.06, floor, eaves)
    for at in (0.5, 1.35):
        chimney(s, at, front - 4.5, (top - 0.8, top + 2.6), (0.32, 0.42), TWIN_STACK, BAND_STONE, 1)
    _baggage_wing(s, (-14.8, -5.4), front, floor)
    _tower(s, (6.6, 12.6), front, floor)
    s.thing()
    skirt(
        s,
        (u[0], 12.6),
        (front - 1.0, front + 0.3),
        2.5,
        (floor + 3.35, floor + 4.25),
        CANOPY_METAL,
        (FRONT,),
        DARK_BROWN,
        0.22,
    )
    long = Wall(s, (u[0], front + 0.3), (12.6, front + 0.3))
    for at in (0.3, 2.8, 5.2, 7.9, 10.6, 12.6, 15.2, 17.7):
        bracket(long, at, floor + 3.3, 2.3, 1.8, DARK_BROWN, curved=True, thick=0.18)
    _spire_life(s, floor, front)


def _banded(s: Scene, u: Flat, v: Flat, floor: float, eaves: float) -> None:
    """Brick walls on a base of pale stone, banded with more of it."""
    s.box(u, v, (0.0, floor + 0.55), BAND_STONE)
    s.box(u, v, (floor + 0.55, eaves), RED_BRICK)
    for wall in walls(s, u, v):
        for z in (floor + 0.95, floor + 2.55, floor + 4.2, floor + 5.7):
            if z < eaves - 0.4:
                wall.block((-0.04, wall.long + 0.04), (z, z + 0.2), 0.06, BAND_STONE)
        wall.block((0.0, wall.long), (eaves - 0.5, eaves - 0.16), 0.14, DARK_BROWN)
        dentils(wall, (eaves - 0.72, eaves - 0.5), 0.12, BAND_STONE, 0.55)


def _clipped_roof(
    s: Scene, u: Flat, v: Flat, z: Flat, over: float, ends: float, clip: float
) -> None:
    """A steep roof with its ridge along u, the top of its gable at -u clipped back into a small
    hip, its other end running into the tower."""
    (u0, u1), (v0, v1), (eaves, top) = u, v, z
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    fall = (top - eaves) / half
    low, cut = eaves - over * fall, top - clip
    reach = clip / fall
    west = u0 - ends
    hip = west + reach * 1.1
    for side in (-1.0, 1.0):
        out = mid + side * (half + over)
        corners = [
            (west, out, low),
            (u1, out, low),
            (u1, mid, top),
            (hip, mid, top),
            (west, mid + side * reach, cut),
        ]
        s.face(corners, PURPLE_SLATE, (0.0, side * fall, 1.0), (1.0, 0.0, 0.0))
        s.face(
            [(west, out, low - 0.2), (u1, out, low - 0.2), (u1, out, low), (west, out, low)],
            DARK_BROWN,
            (0.0, side, 0.0),
        )
        verge = [
            (west, out, low - 0.35),
            (west, mid + side * reach, cut - 0.35),
            (west, mid + side * reach, cut),
            (west, out, low),
        ]
        s.face(verge, DARK_BROWN, (-1.0, 0.0, 0.0))
    sloping(s, [(west, mid - reach, cut), (west, mid + reach, cut), (hip, mid, top)], PURPLE_SLATE)
    inner = (top - cut) / fall
    s.face(
        [(u0, v0, eaves), (u0, v1, eaves), (u0, mid + inner, cut), (u0, mid - inner, cut)],
        RED_BRICK,
        (-1.0, 0.0, 0.0),
    )
    ridge(s, (hip, mid, top + 0.05), (u1, mid, top + 0.05), PURPLE_SLATE.toned(0.8))


def _paired_dormer(s: Scene, at: float, front: float, floor: float, eaves: float) -> None:
    """A dormer of two windows rising out of the wall under a steep little hip of slates."""
    s.thing()
    wide, high = 3.4, eaves + 1.25
    s.box((at - wide / 2, at + wide / 2), (front - 3.4, front), (floor + 4.4, high), RED_BRICK)
    face = Wall(s, (at - wide / 2, front), (at + wide / 2, front))
    for middle in (0.95, 2.45):
        window(face, middle, floor + 4.75, 1.0, 2.3, HOODED)
    face.block((0.0, wide), (floor + 4.4, floor + 4.6), 0.1, BAND_STONE)
    peak = (at, front - 1.6, high + 2.5)
    out = 0.35
    a = (at - wide / 2 - out, front + out, high - 0.15)
    b = (at + wide / 2 + out, front + out, high - 0.15)
    c, d = (
        (at + wide / 2 + out, front - 3.4, high - 0.15),
        (at - wide / 2 - out, front - 3.4, high - 0.15),
    )
    for corners in ((a, b, peak), (b, c, peak), (d, a, peak)):
        sloping(s, corners, PURPLE_SLATE)
    s.face([(*a[:2], a[2] - 0.22), (*b[:2], b[2] - 0.22), b, a], CREAM_TIMBER, (0, 1, 0))
    for p, q in (
        (a, (at, front + out + 0.02, high + 0.95)),
        (b, (at, front + out + 0.02, high + 0.95)),
    ):
        s.bar((p[0], p[1] + 0.04, p[2]), q, 0.2, CREAM_TIMBER, 0.2)


def _stick_dormer(s: Scene, at: float, front: float, floor: float, eaves: float) -> None:
    """A gabled dormer with an arch of cream sticks under its verges."""
    wide = 2.5
    face = dormer(
        s,
        at,
        front,
        floor + 4.4,
        (wide, eaves - floor - 4.4 + 0.75, 2.0),
        3.2,
        PURPLE_SLATE,
        RED_BRICK,
        0.5,
        CREAM_TIMBER,
    )
    window(face, wide / 2, floor + 4.75, 1.15, 2.15, HOODED)
    face.block((0.0, wide), (floor + 4.4, floor + 4.6), 0.1, BAND_STONE)
    base = eaves + 0.75
    arch = [
        (
            wide / 2 + 1.35 * math.cos(math.pi * k / 8),
            base - 0.15 + 1.15 * math.sin(math.pi * k / 8),
        )
        for k in range(9)
    ]
    for p, q in itertools.pairwise(arch):
        s.bar(face.spot(*p, 0.5), face.spot(*q, 0.5), 0.14, CREAM_TIMBER)
    s.bar(
        face.spot(wide / 2, base + 0.9, 0.5),
        face.spot(wide / 2, base + 1.9, 0.5),
        0.14,
        CREAM_TIMBER,
    )


def _baggage_wing(s: Scene, u: Flat, front: float, floor: float) -> None:
    """The low wing for baggage, its gable to the track."""
    s.thing()
    v = (front - 9.6, front + 1.2)
    eaves, top = floor + 3.9, floor + 7.5
    middle, wide = sum(u) / 2, u[1] - u[0]
    s.box(u, v, (0.0, floor + 0.55), BAND_STONE)
    face = dormer(
        s,
        middle,
        v[1],
        floor + 0.55,
        (wide, eaves - floor - 0.55, top - eaves),
        v[1] - v[0],
        PURPLE_SLATE,
        RED_BRICK,
        0.85,
        DARK_BROWN,
        0,
        PURPLE_SLATE.toned(0.8),
    )
    back = Wall(s, (u[1], v[0]), (u[0], v[0]))
    start = Wall(s, (u[0], v[0]), (u[0], v[1]))
    for wall in (face, back, start):
        for z in (floor + 0.95, floor + 2.55):
            wall.block((-0.04, wall.long + 0.04), (z, z + 0.2), 0.06, BAND_STONE)
    freight_door(face, 2.0, floor + 0.05, 2.0, 2.7, PLANK_DOOR, DARK_BROWN)
    for at in (5.1, 7.6):
        window(face, at, floor + 1.15, 1.15, 2.1, HOODED)
    for at in (2.6, 6.8):
        window(back, at, floor + 1.15, 1.15, 2.1, HOODED)
    for at in (2.2, 5.4, 8.6):
        window(start, at, floor + 1.15, 1.1, 2.1, HOODED)
    sign(face, wide / 2, (eaves + 0.55, eaves + 1.15), 3.8, PALE_BOARD, 0.1)
    # The sticks crossed in the peak, and the finial on it.
    for p, q in (
        ((wide / 2 - 1.5, top - 1.5), (wide / 2 + 1.5, top - 1.5)),
        ((wide / 2, top - 1.6), (wide / 2, top + 0.1)),
    ):
        s.bar(face.spot(*p, 0.8), face.spot(*q, 0.8), 0.16, DARK_BROWN)
    finial(s, middle, v[1] + 0.8, top, 1.5)


def _tower(s: Scene, u: Flat, front: float, floor: float) -> None:
    """The tower: three floors of brick, a flared roof of slates with a dormer on each side, a
    belfry with a quatrefoil in each face and a tall spire."""
    s.thing()
    side = u[1] - u[0]
    v = (front + 0.35 - side, front + 0.35)
    mu, mv = sum(u) / 2, sum(v) / 2
    eaves = floor + 9.0
    _banded(s, u, v, floor, eaves)
    sides = walls(s, u, v)
    for number, wall in enumerate(sides):
        wall.block((-0.04, wall.long + 0.04), (floor + 7.3, floor + 7.5), 0.06, BAND_STONE)
        if number == 3:
            continue
        mid = wall.long / 2
        for at in (mid - 0.72, mid + 0.72):
            window(wall, at, floor + 1.15, 1.2, 2.3, HOODED)
            window(wall, at, floor + 5.0, 1.1, 2.0, HOODED)
    sign(sides[1], side / 2, (floor + 4.35, floor + 4.85), 2.6, PALE_BOARD, 0.1)
    half = side / 2
    stacked(
        s,
        mu,
        mv,
        [
            (eaves - 0.12, half + 0.65, half + 0.65),
            (eaves + 0.5, half + 0.2, half + 0.2),
            (eaves + 2.2, 2.15, 2.15),
            (eaves + 4.6, 1.4, 1.4),
        ],
        PURPLE_SLATE,
    )
    for wall in walls(
        s, (mu - half - 0.65, mu + half + 0.65), (mv - half - 0.65, mv + half + 0.65)
    ):
        wall.patch((0.0, wall.long), (eaves - 0.36, eaves - 0.1), DARK_BROWN, 0.0)
    for turn in (0, 90, 180, 270):
        with s.placed(mu, mv, 0.0, turn):
            _tower_dormer(s, half - 0.35, eaves + 1.05)
    base = eaves + 4.6
    _belfry(s, mu, mv, base)
    stacked(
        s,
        mu,
        mv,
        [
            (base + 2.75, 1.95, 1.95),
            (base + 3.3, 1.35, 1.35),
            (base + 4.6, 0.95, 0.95),
            (base + 8.0, 0.0, 0.0),
        ],
        PURPLE_SLATE,
    )
    finial(s, mu, mv, base + 7.6, 2.4)
    s.bar((mu - 0.5, mv, base + 9.2), (mu + 0.5, mv, base + 9.2), 0.07, Paint((54, 54, 58)))


def _tower_dormer(s: Scene, out: float, z: float) -> None:
    """A little triangular dormer on the tower's roof, facing +u."""
    s.thing()
    half, rise, deep = 0.72, 1.35, 1.9
    s.face([(out, -half, z), (out, half, z), (out, 0.0, z + rise)], CREAM_TIMBER, (1, 0, 0))
    s.face(
        [
            (out + 0.03, -half * 0.5, z + 0.12),
            (out + 0.03, half * 0.5, z + 0.12),
            (out + 0.03, 0.0, z + rise * 0.68),
        ],
        Paint((56, 60, 74)),
        (1, 0, 0),
    )
    for side in (-1.0, 1.0):
        foot = side * (half + 0.2)
        s.face(
            [
                (out + 0.22, foot, z - 0.2),
                (out + 0.22, 0.0, z + rise + 0.2),
                (out - deep, 0.0, z + rise + 0.2),
                (out - deep, foot, z - 0.2),
            ],
            PURPLE_SLATE,
            (0.0, side * rise, half),
        )


def _belfry(s: Scene, mu: float, mv: float, z: float) -> None:
    """The square cupola on the tower, a quatrefoil of glass in a cream panel on each side."""
    half, high = 1.28, 2.35
    u, v = (mu - half, mu + half), (mv - half, mv + half)
    s.box(u, v, (z - 0.1, z + high), DARK_BROWN.toned(0.7))
    for wall in walls(s, u, v):
        mid, centre = wall.long / 2, z + 1.22
        wall.block((-0.14, wall.long + 0.14), (z - 0.1, z + 0.14), 0.16, DARK_BROWN)
        wall.patch((0.28, wall.long - 0.28), (centre - 0.95, centre + 0.95), CREAM_TIMBER, 0.04)
        for radius, paint, out in (
            (0.86, DARK_BROWN.toned(0.75), 0.06),
            (0.74, CREAM_TIMBER, 0.075),
        ):
            ring = [
                (
                    mid + radius * math.cos(2 * math.pi * k / 16),
                    centre + radius * math.sin(2 * math.pi * k / 16),
                )
                for k in range(16)
            ]
            lay(wall, ring, paint, out)
        for k in range(4):
            a, b = (
                mid + 0.36 * math.cos(math.pi * k / 2 + math.pi / 4),
                centre + 0.36 * math.sin(math.pi * k / 2 + math.pi / 4),
            )
            hole = [
                (
                    a + 0.25 * math.cos(2 * math.pi * n / 10),
                    b + 0.25 * math.sin(2 * math.pi * n / 10),
                )
                for n in range(10)
            ]
            lay(wall, hole, Paint((44, 50, 64)), 0.09)
        wall.block((-0.3, wall.long + 0.3), (z + high, z + high + 0.42), 0.34, CREAM_TIMBER)
        dentils(wall, (z + high - 0.18, z + high), 0.26, DARK_BROWN, 0.42)


def _spire_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(-0.4, edge - 1.5, floor, 62):
        stationmaster(s)
    for u in (-20.6, 20.6):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 3.8)
    for u in (-3.8, 0.6, 9.6):
        with s.placed(u, edge - 5.1, floor):
            bench(s, 2.0, DARK_BROWN)
    with s.placed(-16.6, edge - 2.2, floor, 4):
        trolley(s, 4)
    for k, (u, v) in enumerate(((-12.6, 3.6), (-11.3, 3.8), (-12.0, 2.8))):
        with s.placed(u, edge - v, floor, 10 * k):
            crate(s, 1.2 - 0.1 * k) if k != 1 else barrel(s)
    people = ((4.2, 1.9, 60), (5.4, 2.1, 130), (14.6, 2.4, 100), (15.8, 2.2, 150), (-7.2, 1.8, 50))
    for k, (u, v, turn) in enumerate(people):
        with s.placed(u, edge - v, floor, turn):
            (gentleman if k % 2 else lady)(s, k, k == 2)
    with s.placed(16.4, edge - 3.2, floor, 120):
        child(s, 2)
    with s.placed(6.2, edge - 1.6, floor, 20):
        trunk(s, 1)
    with s.placed(17.6, edge - 4.8, floor):
        name_board(s, PALE_BOARD, 3.6, posts=DARK_BROWN)
    for u, v in ((13.8, -1.6), (13.9, -5.2)):
        with s.placed(u, front + v, 0.0, 90):
            flower_bed(s, 2.8, 1.1, (222, 92, 96))
    with s.placed(-18.8, front - 7.6):
        tree(s, 12.5, 52, (82, 118, 56))
    with s.placed(17.0, front - 9.5):
        bush(s, 2.0, (92, 124, 58), 4)
    with s.placed(0.0, front - 14.2, 0.0, 184):
        dray(s, 0, lambda s: sacks(s, 3, 2, 2))


# The rose-red station with a bell-roofed tower.

ROSE = Paint((184, 100, 96), Stuff.BRICK)
ROSE_TRIM = Paint((164, 84, 82), Stuff.PLASTER)
GREEN_SLATE = Paint((116, 128, 126), Stuff.SLATES)
BOTTLE_GREEN = Paint((48, 82, 66), Stuff.BOARDS, 0.2)
CANOPY_ROOF = Paint((104, 106, 106), Stuff.SEAMED, 0.7)
ROSE_TIMBER = Paint((126, 62, 60), Stuff.TIMBER)
CREAM_SASH = Paint((240, 228, 196))
GREEN_BOARD = Paint((40, 76, 60), Stuff.LETTERS, 0.34)
DECKED = Platform(
    Paint((164, 134, 102), Stuff.PLANKS, 0.34),
    Paint((132, 102, 76), Stuff.TIMBER),
    Paint((116, 90, 68), Stuff.BOARDS, 0.4),
    1.1,
    6.2,
    (-23.5, 23.5),
    across=True,
)


def bell_tower_station(s: Scene) -> None:
    """The long rose-red station with a tower under a bell of slate in its middle."""
    platform(s, DECKED)
    front, floor = DECKED.back, DECKED.high
    yard(s, (-21.0, 22.0), (front - 14.5, front + 1.0))
    u, v = (-17.4, 17.4), (front - 8.6, front)
    eaves, top = floor + 5.5, floor + 8.3
    s.box(u, v, (0.0, floor + 0.4), Paint((150, 142, 130), Stuff.ASHLAR))
    s.box(u, v, (floor + 0.4, eaves), ROSE)
    sash = Sash(CREAM_SASH, (2, 3), None, 0.1, ROSE_TRIM, ROSE_TRIM, 0.2, 0.5)
    sides = walls(s, u, v)
    track, end, street, start = sides
    for at in (2.2, 8.4, 12.0, 22.8, 26.4, 32.6):
        window(track, at, floor + 1.15, 1.25, 2.5, sash)
        window(street, at, floor + 1.15, 1.25, 2.5, sash)
    for at in (5.3, 29.5):
        door(
            track,
            at,
            floor + 0.05,
            1.6,
            3.3,
            BOTTLE_GREEN,
            Sash(CREAM_SASH, (2, 2), None, 0.1, None, ROSE_TRIM, 0.2, 0.22),
            0.75,
            2,
        )
        door(
            street,
            at,
            floor + 0.05,
            1.6,
            3.3,
            BOTTLE_GREEN,
            Sash(CREAM_SASH, (2, 2), None, 0.1, None, ROSE_TRIM, 0.2, 0.22),
            0.75,
            2,
        )
    for wall in (end, start):
        for at in (2.3, 6.3):
            window(wall, at, floor + 1.15, 1.25, 2.5, sash)
    for wall in sides:
        _corbel_table(wall, eaves)
    s.thing()
    hipped(s, u, v, (eaves - 0.1, top), GREEN_SLATE, 0.75, GREEN_SLATE.toned(0.8))
    for at in (-9.8, 9.8):
        _panelled_chimney(s, at, front - 3.3, (eaves + 0.3, top + 2.1))
    _bell_tower(s, front, floor)
    s.thing()
    low, high, out = floor + 3.5, floor + 4.15, 3.0
    for a, b in ((u[0] - 1.6, -2.9), (2.9, u[1] + 1.6)):
        skirt(
            s,
            (a, b),
            (front - 1.0, front),
            out,
            (low, high),
            CANOPY_ROOF,
            (FRONT,),
            ROSE_TIMBER,
            0.3,
        )
    skirt(
        s,
        (-2.9, 2.9),
        (front - 1.0, front + 0.95),
        out - 0.95,
        (low, low + 0.45),
        CANOPY_ROOF,
        (FRONT,),
        ROSE_TIMBER,
        0.3,
    )
    for at in (0.4, 3.8, 6.9, 10.2, 13.7, 21.1, 24.6, 27.9, 31.0, 34.4):
        bracket(track, at, low + 0.05, out - 0.25, 1.9, ROSE_TIMBER, curved=True, thick=0.2)
    _bell_tower_life(s, floor, front)


def _corbel_table(wall: Wall, eaves: float) -> None:
    """The cornice of brick: a row of little arches on corbels under a moulding."""
    count = round(wall.long / 0.66)
    for k in range(count):
        at = wall.long * (k + 0.5) / count
        wall.patch((at - 0.2, at + 0.2), (eaves - 1.15, eaves - 0.75), ROSE.toned(0.62), 0.03)
        wall.block((at - 0.36, at - 0.2), (eaves - 1.3, eaves - 0.7), 0.16, ROSE_TRIM)
    wall.block((-0.12, wall.long + 0.12), (eaves - 0.75, eaves - 0.32), 0.24, ROSE_TRIM)
    wall.block((-0.05, wall.long + 0.05), (eaves - 1.6, eaves - 1.42), 0.08, ROSE_TRIM)


def _panelled_chimney(s: Scene, u: float, v: float, z: Flat) -> None:
    """A broad chimney with a cross-shaped panel sunk in each side and a heavy cap."""
    low, top = z
    s.thing()
    a, b = 1.05, 0.72
    s.box((u - a, u + a), (v - b, v + b), (low, top - 0.7), ROSE)
    for wall in walls(s, (u - a, u + a), (v - b, v + b)):
        mid, centre = wall.long / 2, top - 1.75
        dark = ROSE.toned(0.66)
        wall.patch((mid - 0.16, mid + 0.16), (centre - 0.75, centre + 0.75), dark, 0.03)
        wall.patch(
            (mid - wall.long * 0.32, mid + wall.long * 0.32),
            (centre - 0.02, centre + 0.32),
            dark,
            0.03,
        )
    for grow, z0, z1 in (
        (0.10, top - 0.7, top - 0.5),
        (0.24, top - 0.5, top - 0.15),
        (0.14, top - 0.15, top),
    ):
        s.box((u - a - grow, u + a + grow), (v - b - grow, v + b + grow), (z0, z1), ROSE_TRIM)


def _bell_tower(s: Scene, front: float, floor: float) -> None:
    """The tower in the middle: quoined brick, tall shuttered windows, a bracketed cornice, and a
    roof of slates sweeping in and swelling out again into a bell under an iron finial."""
    s.thing()
    half = 2.9
    v = (front + 0.95 - 2 * half, front + 0.95)
    middle = sum(v) / 2
    top = floor + 10.6
    s.box((-half, half), v, (0.0, floor + 0.4), Paint((150, 142, 130), Stuff.ASHLAR))
    s.box((-half, half), v, (floor + 0.4, top), ROSE)
    shuttered = Sash(CREAM_SASH, (1, 3), None, 0.1, ROSE_TRIM, ROSE_TRIM, 0.2, 0.5)
    for number, wall in enumerate(walls(s, (-half, half), v)):
        mid = wall.long / 2
        quoins(wall, (floor + 0.4, floor + 4.9), ROSE_TRIM, 0.46, (0.7, 0.42))
        for edge in ((0.0, 0.5), (wall.long - 0.5, wall.long)):
            wall.block(edge, (floor + 5.2, top - 1.2), 0.12, ROSE)
        wall.block((-0.1, wall.long + 0.1), (floor + 4.9, floor + 5.2), 0.2, ROSE_TRIM)
        if number != 1 and number != 3:
            for at in (mid - 0.62, mid + 0.62):
                window(wall, at, floor + 1.1, 0.72, 2.6, shuttered)
                wall.patch((at - 0.3, at + 0.3), (floor + 1.15, floor + 2.9), BOTTLE_GREEN, 0.11)
        wall.patch((mid - 1.55, mid + 1.55), (floor + 5.6, floor + 8.9), ROSE_TRIM, 0.04)
        for at in (mid - 0.62, mid + 0.62):
            window(wall, at, floor + 6.0, 0.8, 2.3, shuttered)
        for at in (0.35, 1.5, 2.9, 4.3, 5.45):
            wall.block((at - 0.15, at + 0.15), (top - 1.3, top - 0.45), 0.4, ROSE_TRIM)
        wall.block((-0.55, wall.long + 0.55), (top - 0.45, top), 0.6, ROSE_TRIM)
    rings = [
        (top, 3.55, 3.55),
        (top + 0.35, 3.05, 3.05),
        (top + 1.2, 2.4, 2.4),
        (top + 2.4, 2.02, 2.02),
        (top + 2.7, 2.2, 2.2),
    ]
    stacked(s, 0.0, middle, rings, GREEN_SLATE)
    bell = [
        (top + 2.7, 2.2, 2.2),
        (top + 3.2, 2.08, 2.08),
        (top + 3.8, 1.7, 1.7),
        (top + 4.3, 1.05, 1.05),
        (top + 4.6, 0.3, 0.3),
        (top + 4.6, 0.0, 0.0),
    ]
    stacked(s, 0.0, middle, bell, GREEN_SLATE.toned(0.94))
    face = Wall(s, (-half, front + 0.95 + 0.1), (half, front + 0.95 + 0.1))
    lay(face, opening(half, top + 0.2, 1.9, 0.95, 0.94, 0.14), ROSE_TRIM, 0.12)
    lay(
        face,
        opening(half, top + 0.22, 1.7, 0.82, 0.8),
        Paint(CREAM_SASH.colour, Stuff.WINDOW, 4, 1),
        0.15,
    )
    finial(s, 0.0, middle, top + 4.5, 2.0)
    for turn in range(4):
        with s.placed(0.0, middle, 0.0, 90 * turn), s.thin():
            s.bar((0.0, 0.0, top + 5.1), (0.5, 0.0, top + 5.5), 0.06, Paint((54, 54, 58)))


def _bell_tower_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(1.6, edge - 1.5, floor, 60):
        stationmaster(s)
    for u in (-22.2, 22.2):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 3.8)
    for u in (-10.2, -6.6, 7.4, 13.8):
        with s.placed(u, edge - 5.4, floor):
            bench(s, 2.1, BOTTLE_GREEN)
    for k, u in enumerate((-13.6, -8.4, -3.8, 3.8, 9.6, 15.8)):
        with s.placed(u, edge - 5.3, floor):
            planter(s, ((232, 120, 140), (240, 236, 224), (236, 190, 90))[k % 3], ROSE_TIMBER)
    with s.placed(12.4, edge - 2.2, floor, 186):
        trolley(s, 4)
    people = (
        (-11.8, 1.9, 70),
        (-10.6, 2.2, 140),
        (-5.4, 1.8, 50),
        (6.2, 2.0, 120),
        (17.4, 2.2, 80),
        (18.5, 2.0, 130),
    )
    for k, (u, v, turn) in enumerate(people):
        with s.placed(u, edge - v, floor, turn):
            (lady if k % 2 else gentleman)(s, k + 1, k in (0, 5))
    with s.placed(9.6, edge - 1.7, floor, 180):
        porter(s)
    with s.placed(-19.6, edge - 4.6, floor):
        name_board(s, GREEN_BOARD, 3.8, posts=BOTTLE_GREEN)
    for v in (-2.2, -6.2):
        with s.placed(18.5, front + v, 0.0, 90):
            flower_bed(s, 2.8, 1.1, (236, 150, 170))
    with s.placed(-20.4, front - 7.4):
        tree(s, 12.0, 61, (80, 114, 54))
    with s.placed(20.8, front - 6.2):
        bush(s, 1.8, (90, 122, 58), 8)
    with s.placed(-16.0, front - 12.0):
        hedge(s, 9.0)
    with s.placed(5.0, front - 13.6, 0.0, 2):
        dray(s, 2, lambda s: sacks(s, 2, 2, 2))
