"""Stations at their second level (railroads.ui.pixel.art.stations): the brick and stone depots of
small towns, each after a real one:

- the one at Chester, Vermont: red brick under slate, a skirt of brown metal on curved green
  brackets all round it and scalloped green boards up its gables;
- the one at Apex, North Carolina: red brick under a wide hipped roof of silver metal on white
  brackets, with a brick dormer and tall chimneys;
- the one at Cromford, Derbyshire: buff stone under a steep slate roof running up into a spire over
  its door, with tall chimneys, leaded windows and a lattice footbridge over the line.

Each is built with the middle of the track nearest it along v = 0 and its platform at -v."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.harbour import Wall, ball, barrel, crate, dray, handcart, sacks
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.station_parts import (
    EDGE_FROM_TRACK,
    LEAD,
    STONE,
    WHITE,
    WHITE_TIMBER,
    Platform,
    Sash,
    bench,
    bracket,
    bush,
    child,
    chimney,
    clock_face,
    door,
    dormer,
    finial,
    flower_bed,
    freight_door,
    gabled,
    gentleman,
    hipped,
    lady,
    lantern,
    lay,
    name_board,
    opening,
    planter,
    platform,
    porter,
    ridge,
    sign,
    skirt,
    stationmaster,
    tree,
    trolley,
    trunk,
    walls,
    window,
    yard,
)

# The station with a skirt of metal all round it.

ROSE_BRICK = Paint((184, 74, 60), Stuff.BRICK)
SAGE = Paint((112, 148, 130), Stuff.TIMBER)
SAGE_DARK = Paint((74, 104, 92), Stuff.TIMBER)
SAGE_DOOR = Paint((66, 92, 82), Stuff.BOARDS, 0.2)
BROWN_METAL = Paint((134, 108, 94), Stuff.SEAMED, 0.62)
DARK_SLATE = Paint((86, 88, 96), Stuff.SLATES)
GILT_BOARD = Paint((232, 196, 96), Stuff.LETTERS, 0.36)
FLAGS = Platform(
    Paint((150, 145, 134), Stuff.ASHLAR),
    Paint((190, 184, 170), Stuff.COPING),
    Paint((150, 72, 56), Stuff.BRICK),
    1.0,
    5.6,
    (-18.0, 20.0),
)


def skirted_station(s: Scene) -> None:
    """The brick station with a metal skirt on brackets all round it and scalloped gables."""
    platform(s, FLAGS)
    front, floor = FLAGS.back, FLAGS.high
    yard(s, (-20.0, 22.0), (front - 16.0, front + 1.0))
    u, v = (-11.4, 10.0), (front - 8.6, front)
    eaves, top = floor + 6.1, floor + 8.9
    s.box(u, v, (0.0, floor + 0.35), STONE)
    s.box(u, v, (floor + 0.35, eaves), ROSE_BRICK)
    sides = walls(s, u, v)
    track, end, street, start = sides
    sash = Sash(SAGE, (2, 2), SAGE_DARK, 0.1, STONE, Paint((206, 110, 84)), 0.2, 0.16)
    for wall, spots in (
        (track, (1.7, 4.1, 8.9, 12.6, 17.4, 19.7)),
        (street, (2.0, 5.0, 10.7, 16.4, 19.4)),
    ):
        for at in spots:
            window(wall, at, floor + 1.05, 1.05, 2.15, sash)
    for at in (6.5, 14.9):
        door(track, at, floor + 0.1, 1.3, 2.95, SAGE_DOOR, sash, 0.5)
    for at in (7.8, 13.6):
        door(street, at, floor + 0.1, 1.3, 2.95, SAGE_DOOR, sash, 0.5)
    for wall in (end, start):
        for at in (2.2, 6.4):
            window(wall, at, floor + 1.05, 1.05, 2.15, sash)
        _triple_window(wall, 4.3, eaves + 0.15, sash)
    for wall in sides:
        for k in range(round(wall.long / 0.62)):
            at = wall.long * (k + 0.5) / round(wall.long / 0.62)
            lay(
                wall,
                [
                    (at - 0.24, eaves - 0.62),
                    (at + 0.24, eaves - 0.62),
                    *_arc(at, eaves - 0.98, 0.24),
                ],
                SAGE,
                0.05,
            )
        wall.block((-0.1, wall.long + 0.1), (eaves - 0.64, eaves - 0.5), 0.12, SAGE)
        wall.block((0.0, wall.long), (eaves - 0.5, eaves - 0.2), 0.2, SAGE.toned(0.94))
    s.thing()
    gabled(
        s,
        u,
        v,
        (eaves, top),
        DARK_SLATE,
        ROSE_BRICK,
        0.75,
        0.85,
        DARK_SLATE.toned(0.8),
        SAGE,
        0.42,
        9,
    )
    for wall in (end, start):
        _cornice_returns(wall, eaves)
    middle = sum(u) / 2
    wing = dormer(
        s,
        middle,
        front + 0.5,
        eaves - 0.5,
        (4.4, 0.9, 2.0),
        3.6,
        DARK_SLATE,
        ROSE_BRICK,
        0.35,
        SAGE,
        5,
        DARK_SLATE.toned(0.8),
    )
    window(
        wing, 2.2, eaves + 0.0, 0.8, 1.35, Sash(SAGE, (2, 2), SAGE_DARK, 0.1, None, None, 0.2, 0.5)
    )
    for at in (-7.6, 6.2):
        chimney(s, at, front - 4.3, (top - 0.6, top + 1.5), (0.5, 0.45), ROSE_BRICK)
    s.thing()
    out, low, high = 2.1, floor + 3.35, floor + 4.1
    skirt(s, u, v, out, (low, high), BROWN_METAL, edge=SAGE, thick=0.24)
    for wall, spots in (
        (track, (0.3, 2.9, 5.3, 7.7, 10.7, 13.7, 16.1, 18.6, 21.1)),
        (street, (0.3, 3.5, 6.4, 9.2, 12.2, 15.0, 18.0, 21.1)),
        (end, (0.3, 4.3, 8.3)),
        (start, (0.3, 4.3, 8.3)),
    ):
        for at in spots:
            bracket(wall, at, low + 0.05, out - 0.2, 1.75, SAGE, curved=True, thick=0.17)
    eave = walls(s, (u[0] - out, u[1] + out), (v[0] - out, v[1] + out))
    sign(eave[1], 2.1 + 4.3, (low - 0.28, low + 0.34), 3.1, GILT_BOARD, 0.06)
    sign(eave[3], 2.1 + 4.3, (low - 0.28, low + 0.34), 3.1, GILT_BOARD, 0.06)
    sign(eave[0], 2.1 + 14.9, (low - 0.28, low + 0.34), 3.1, GILT_BOARD, 0.06)
    _skirted_life(s, floor, front)


def _arc(at: float, z: float, radius: float) -> list[Flat]:
    """The lower half of a round scallop, from its right to its left."""
    turns = [-math.pi * k / 6 for k in range(7)]
    return [(at + radius * math.cos(t), z + 0.16 + radius * math.sin(t)) for t in turns]


def _triple_window(wall: Wall, at: float, low: float, sash: Sash) -> None:
    """Three round-headed windows side by side in a gable, the middle one taller, in one surround."""
    round_ = Sash(sash.frame, (1, 2), None, rise=0.5)
    for middle, high in ((at, 1.75), (at - 0.78, 1.25), (at + 0.78, 1.25)):
        lay(wall, opening(middle, low - 0.02, 0.66, high, 0.33, 0.13), sash.frame.toned(1.1), 0.05)
        window(wall, middle, low, 0.6, high, round_)
    wall.block((at - 1.25, at + 1.25), (low - 0.16, low), 0.18, sash.frame)


def _cornice_returns(wall: Wall, eaves: float) -> None:
    """The short ends of the eaves' cornice, turned round the corners of a gable."""
    for span in ((-0.75, 0.85), (wall.long - 0.85, wall.long + 0.75)):
        wall.block(span, (eaves - 0.5, eaves - 0.05), 0.85, SAGE)
        wall.block(span, (eaves - 0.05, eaves + 0.04), 0.92, DARK_SLATE)


def _skirted_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(2.0, edge - 1.5, floor, 62):
        stationmaster(s)
    for u in (-17.0, 18.6):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 3.7, SAGE_DARK)
    for u in (-9.0, 7.4):
        with s.placed(u, edge - 5.0, floor):
            bench(s, 2.2, SAGE_DARK)
    with s.placed(-12.6, edge - 2.1, floor, 12):
        trolley(s, 4)
    for k, (u, v, turn) in enumerate(((6.4, 1.9, 120), (7.6, 2.2, 160), (-5.2, 2.0, 60))):
        with s.placed(u, edge - v, floor, turn):
            (gentleman if k % 2 else lady)(s, k + 1)
    with s.placed(8.2, edge - 1.6, floor, 30):
        trunk(s, 3)
    # Posts with a rail at the corner, and beds of white flowers against the end wall.
    for k in range(4):
        with s.placed(13.2 + 1.5 * k, front - 0.2):
            s.box(
                (-0.12, 0.12),
                (-0.12, 0.12),
                (0.0, floor + 1.0),
                Paint((150, 148, 140), Stuff.TIMBER),
            )
    for v in (front - 2.0, front - 6.2):
        with s.placed(10.9, v, 0.0, 90):
            flower_bed(s, 2.6, 1.1, (240, 240, 232), Paint((176, 160, 132), Stuff.TIMBER))
        with s.placed(10.8, v + 0.9, 0.3):
            bush(s, 0.9, (110, 132, 66), round(v))
    with s.placed(-15.6, front - 6.6):
        tree(s, 10.0, 21, (86, 120, 60))
    with s.placed(2.0, front - 13.2, 0.0, 184):
        dray(s, 0, lambda s: sacks(s, 3, 2, 2))


# The station under a wide roof of silver metal.

DEEP_BRICK = Paint((162, 70, 54), Stuff.BRICK)
SILVER = Paint((182, 188, 192), Stuff.SEAMED, 0.72)
PALE_STONE = Paint((214, 204, 182), Stuff.ASHLAR)
WHITE_DOOR = Paint((238, 236, 228), Stuff.BOARDS, 0.24)
WHITE_BOARD = Paint((242, 240, 232), Stuff.LETTERS, 0.38)
PAVERS = Platform(
    Paint((142, 86, 70), Stuff.BRICK),
    Paint((200, 192, 174), Stuff.COPING),
    Paint((150, 142, 128), Stuff.ASHLAR),
    1.0,
    5.6,
    (-19.0, 20.0),
)


def silver_roofed_station(s: Scene) -> None:
    """The brick station under a wide hipped roof of silver metal on white brackets."""
    platform(s, PAVERS)
    front, floor = PAVERS.back, PAVERS.high
    yard(s, (-21.0, 22.0), (front - 16.0, front + 1.0))
    u, v = (-12.6, 11.0), (front - 8.4, front)
    eaves, top = floor + 4.45, floor + 7.9
    s.box(u, v, (0.0, floor + 0.3), PALE_STONE.toned(0.9))
    s.box(u, v, (floor + 0.3, eaves), DEEP_BRICK)
    sash = Sash(WHITE, (2, 2), WHITE_TIMBER, 0.1, PALE_STONE, PALE_STONE, 0.12, 0.10)
    sides = walls(s, u, v)
    track, end, street, start = sides
    for wall in sides:
        wall.block((0.0, wall.long), (floor + 1.02, floor + 1.2), 0.07, PALE_STONE)
        wall.block((0.0, wall.long), (eaves - 0.5, eaves), 0.09, WHITE_TIMBER)
    pairs = {0: (2.1, 5.2, 18.8), 1: (2.2, 6.2), 2: (3.0, 8.4, 13.4, 20.6), 3: (2.2, 6.2)}
    for number, wall in enumerate(sides):
        for at in pairs[number]:
            for side in (-0.56, 0.56):
                window(wall, at + side, floor + 1.35, 0.92, 2.1, sash)
    for at in (8.0, 15.8):
        door(track, at, floor + 0.05, 1.35, 3.2, WHITE_DOOR, sash, 0.7, 2)
    freight_door(track, 21.5, floor + 0.05, 2.3, 2.9, WHITE_DOOR, WHITE_TIMBER.toned(0.85))
    for at in (5.8, 17.0):
        door(street, at, floor + 0.05, 1.35, 3.2, WHITE_DOOR, sash, 0.7, 2)
    _brick_bay(s, 11.8 + u[0], front, floor, eaves, sash)
    s.thing()
    over = 1.55
    hipped(s, u, v, (eaves - 0.25, top), SILVER, over, SILVER.toned(0.86), flare=0.1)
    for wall, spots in (
        (track, (0.3, 3.7, 6.6, 9.4, 14.3, 17.3, 20.2, 23.3)),
        (street, (0.3, 5.6, 11.0, 15.2, 19.2, 23.3)),
        (end, (0.3, 4.2, 8.1)),
        (start, (0.3, 4.2, 8.1)),
    ):
        for at in spots:
            bracket(wall, at, eaves - 0.36, over - 0.15, 1.15, WHITE_TIMBER, thick=0.17)
    _wide_dormer(s, 11.8 + u[0], front - 0.9, eaves)
    for at, back, height in ((-8.6, 4.2, 2.6), (-2.2, 5.4, 2.3), (7.2, 4.2, 2.8)):
        chimney(
            s,
            at,
            front - back,
            (top - 1.6, top + height - 0.6),
            (0.62, 0.5),
            DEEP_BRICK,
            PALE_STONE,
            2,
        )
    eave = walls(s, (u[0] - over, u[1] + over), (v[0] - over, v[1] + over))
    sign(eave[1], 5.75, (eaves - 0.42, eaves + 0.18), 2.9, WHITE_BOARD, 0.06)
    _silver_life(s, floor, front)


def _brick_bay(s: Scene, at: float, front: float, floor: float, eaves: float, sash: Sash) -> None:
    """The agent's bay by the track, with slanted sides, up under the eaves."""
    s.thing()
    half, deep = 1.75, 1.15
    feet = [
        (at - half, front),
        (at - half + 0.75, front + deep),
        (at + half - 0.75, front + deep),
        (at + half, front),
    ]
    s.prism(
        [*feet, (at + half, front - 0.2), (at - half, front - 0.2)],
        (floor, eaves - 0.2),
        DEEP_BRICK,
    )
    for a, b in itertools.pairwise(feet):
        wall = Wall(s, a, b)
        wall.block((0.0, wall.long), (floor + 1.02, floor + 1.2), 0.07, PALE_STONE)
        if wall.long > 1.6:
            for share in (0.27, 0.73):
                window(wall, wall.long * share, floor + 1.35, 0.78, 2.1, sash)
        else:
            window(wall, wall.long / 2, floor + 1.35, 0.78, 2.1, sash)


def _wide_dormer(s: Scene, at: float, front: float, eaves: float) -> None:
    """The low brick dormer on the roof, its three windows in white frames under a hip of its
    own."""
    s.thing()
    u, v = (at - 2.9, at + 2.9), (front - 4.0, front)
    low, high = eaves + 0.3, eaves + 2.15
    s.box(u, v, (low, high), DEEP_BRICK)
    face = walls(s, u, v)[0]
    for middle in (1.1, 2.9, 4.7):
        window(face, middle, low + 0.62, 1.15, 0.95, Sash(WHITE, (2, 1), WHITE_TIMBER, 0.12))
    face.block((0.0, face.long), (high - 0.2, high), 0.08, WHITE_TIMBER)
    hipped(s, u, v, (high, high + 1.35), SILVER, 0.45, SILVER.toned(0.86))


def _silver_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(-2.6, edge - 1.5, floor, 60):
        stationmaster(s)
    for u in (-18.0, 18.6):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 3.7)
    for u in (-10.0, 5.3):
        with s.placed(u, edge - 5.0, floor):
            bench(s, 2.2)
    with s.placed(9.8, edge - 2.2, floor, 184):
        trolley(s, 4)
    for k, (u, v) in enumerate(((13.6, 4.3), (14.8, 4.5), (14.2, 3.4))):
        with s.placed(u, edge - v, floor, 9 * k):
            crate(s, 1.1) if k else barrel(s)
    with s.placed(-15.2, edge - 4.6, floor):
        name_board(s, WHITE_BOARD, 3.4)
    for k, (u, v, turn) in enumerate(((-8.2, 2.0, 70), (-7.0, 2.2, 130), (3.2, 1.9, 60))):
        with s.placed(u, edge - v, floor, turn):
            (lady if k % 2 else gentleman)(s, k)
    with s.placed(-7.7, edge - 2.9, floor, 90):
        child(s, 3)
    for u, v, size in ((12.3, 1.4, 1.5), (12.6, 4.6, 1.8), (12.2, 7.6, 1.4)):
        with s.placed(u + 0.6, front - v):
            bush(s, size, (88, 118, 58), round(v))
    with s.placed(-16.8, front - 7.0):
        tree(s, 12.0, 33, (78, 116, 54))
    with s.placed(0.0, front - 13.6, 0.0, 3):
        dray(s, 1, lambda s: sacks(s, 2, 2, 2))


# The stone station with a spire over its door.

BUFF_STONE = Paint((206, 184, 140), Stuff.ASHLAR)
DARK_STONE = Paint((168, 146, 108), Stuff.ASHLAR)
GREY_SLATE = Paint((120, 123, 128), Stuff.SLATES)
MAROON = Paint((126, 34, 44), Stuff.BOARDS, 0.2)
MAROON_IRON = Paint((116, 32, 42), Stuff.STEEL)
CREAM_IRON = Paint((236, 228, 198))
ROUGH = Platform(
    Paint((178, 166, 140), Stuff.GRAVEL),
    Paint((190, 176, 146), Stuff.COPING),
    Paint((146, 130, 102), Stuff.ASHLAR),
    1.1,
    5.2,
    (-18.0, 17.5),
)


def spired_station(s: Scene) -> None:
    """The stone station under steep slates with a spire over its door."""
    platform(s, ROUGH, edge=0.6)
    front, floor = ROUGH.back, ROUGH.high
    yard(s, (-18.0, 20.0), (front - 14.5, front + 1.0))
    u, v = (-8.6, 8.2), (front - 6.6, front)
    eaves, top = floor + 3.7, floor + 8.7
    s.box(u, v, (0.0, eaves), BUFF_STONE)
    sides = walls(s, u, v)
    track, end, street, start = sides
    leaded = Sash(
        Paint((238, 230, 204)),
        (1, 1),
        BUFF_STONE.toned(1.12),
        0.16,
        DARK_STONE,
        glass=Stuff.LATTICE,
    )
    for wall in sides:
        wall.block((0.0, wall.long), (0.0, floor + 0.35), 0.12, DARK_STONE)
        wall.block((-0.05, wall.long + 0.05), (eaves - 0.28, eaves), 0.12, DARK_STONE)
        for edge in ((0.0, 0.5), (wall.long - 0.5, wall.long)):
            wall.patch(edge, (floor + 0.35, eaves - 0.28), DARK_STONE, 0.05)
    for wall, spots in (
        (track, (2.0, 4.6, 12.2, 14.8)),
        (street, (2.0, 4.6, 8.4, 12.2, 14.8)),
        (end, (2.0, 4.6)),
        (start, (2.0, 4.6)),
    ):
        for at in spots:
            for side in (-0.44, 0.44):
                window(wall, at + side, floor + 1.1, 0.7, 1.75, leaded)
    s.thing()
    hipped(s, u, v, (eaves, top), GREY_SLATE, 0.75, LEAD, flare=0.75)
    ridge(
        s, (u[0] + 3.3, front - 3.3, top + 0.06), (u[1] - 3.3, front - 3.3, top + 0.06), LEAD, 0.34
    )
    _spired_door(s, -0.2, front, floor, eaves)
    for at in (u[0] + 0.7, u[1] - 0.7):
        _tall_chimney(s, at, front - 3.3, (eaves - 0.5, top + 1.5))
    _landing(s, CROSSING, PIER, HALF_DECK, floor, SPRING, -1.0)
    _spired_life(s, floor, front)


def _spired_door(s: Scene, at: float, front: float, floor: float, eaves: float) -> None:
    """The door's bay, standing out from the wall under a gable with a clock, and the steep spire
    of slates running up behind it."""
    s.thing()
    half, out = 1.65, 0.8
    peak = eaves + 2.5
    s.box((at - half, at + half), (front - 2.0, front + out), (0.0, eaves), BUFF_STONE)
    face = Wall(s, (at - half, front + out), (at + half, front + out))
    lay(face, [(0.0, eaves), (2 * half, eaves), (half, peak)], BUFF_STONE, 0.0)
    for edge in ((0.0, 0.42), (2 * half - 0.42, 2 * half)):
        face.patch(edge, (0.0, eaves), DARK_STONE, 0.05)
    lay(face, opening(half, floor, 1.5, 2.95, 0.75, 0.3), DARK_STONE, 0.06)
    lay(face, opening(half, floor, 1.5, 2.95, 0.75), MAROON, 0.09)
    face.patch((half - 0.03, half + 0.03), (floor, floor + 2.85), MAROON.toned(0.6), 0.1)
    clock_face(face, half, eaves + 0.72, 0.56, MAROON)
    # The gable's roof runs back into the spire.
    for side in (-1.0, 1.0):
        foot, crown = at + side * (half + 0.3), eaves - 0.3
        s.face(
            [
                (foot, front + out + 0.3, crown),
                (foot, front - 2.4, crown),
                (at, front - 2.4, peak + 0.15),
                (at, front + out + 0.3, peak + 0.15),
            ],
            GREY_SLATE,
            (side * (peak - eaves), 0.0, half),
        )
        s.face(
            [
                (foot, front + out + 0.32, crown - 0.3),
                (at, front + out + 0.32, peak - 0.2),
                (at, front + out + 0.32, peak + 0.15),
                (foot, front + out + 0.32, crown),
            ],
            MAROON,
            (0, 1, 0),
        )
    base, wide, tip = eaves + 1.4, 1.5, eaves + 9.6
    mid = front - 0.85
    feet = [
        (at - wide, mid + wide, base),
        (at + wide, mid + wide, base),
        (at + wide, mid - wide, base),
        (at - wide, mid - wide, base),
    ]
    for k, way in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):
        a, b = feet[k], feet[(k + 1) % 4]
        s.face([a, b, (at, mid, tip)], GREY_SLATE, (way[0] * 4, way[1] * 4, 1))
        ridge(s, a, (at, mid, tip), LEAD, 0.16)
    finial(s, at, mid, tip - 0.2, 1.1, LEAD)


def _tall_chimney(s: Scene, u: float, v: float, z: Flat) -> None:
    """A tall chimney of dressed stone under a little pyramid."""
    low, top = z
    s.thing()
    s.box((u - 0.62, u + 0.62), (v - 0.75, v + 0.75), (low, top - 1.0), BUFF_STONE)
    s.box((u - 0.78, u + 0.78), (v - 0.92, v + 0.92), (top - 1.0, top - 0.65), DARK_STONE)
    s.box((u - 0.9, u + 0.9), (v - 1.04, v + 1.04), (top - 0.65, top - 0.45), BUFF_STONE)
    corners = [(u - 0.9, v + 1.04), (u + 0.9, v + 1.04), (u + 0.9, v - 1.04), (u - 0.9, v - 1.04)]
    for k, way in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):
        a, b = corners[k], corners[(k + 1) % 4]
        s.face([(*a, top - 0.45), (*b, top - 0.45), (u, v, top + 0.35)], DARK_STONE, (*way, 0.9))


def _spired_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(2.6, edge - 1.5, floor, 60):
        stationmaster(s)
    for u, size, bloom in (
        (-6.9, 0.9, None),
        (-5.6, 1.1, None),
        (3.4, 1.2, None),
        (5.2, 0.9, (214, 90, 110)),
        (7.4, 1.2, (236, 210, 120)),
    ):
        with s.placed(u, front + 0.75, floor):
            if bloom is None:
                bush(s, size, (84, 112, 60), round(u))
            else:
                planter(s, bloom, Paint((150, 84, 58)))
    # A rose climbing the end of the house.
    for k, (v, z, r) in enumerate(
        ((-0.8, 1.6, 0.75), (-1.2, 2.5, 0.6), (-0.6, 3.1, 0.5), (-5.6, 1.7, 0.7), (-5.9, 2.6, 0.5))
    ):
        ball(
            s,
            8.35,
            front + v,
            z,
            r,
            Paint((196, 82, 96) if k % 2 else (92, 124, 62), Stuff.FLOWERS),
            9,
        )
    with s.placed(-3.6, edge - 4.4, floor):
        bench(s, 2.0, MAROON)
    with s.placed(11.6, edge - 4.0, floor):
        name_board(s, Paint((118, 36, 44), Stuff.LETTERS, 0.36), 3.2, posts=Paint((236, 228, 198)))
    for u, v in ((-5.0, 0.75), (15.6, 1.0)):
        with s.placed(u, edge - v, floor):
            lantern(s, 3.6, MAROON_IRON)
    for k, (u, v, turn) in enumerate(((-3.6, 2.3, 60), (-2.4, 2.5, 120), (8.4, 2.1, 80))):
        with s.placed(u, edge - v, floor, turn):
            (gentleman if k % 2 else lady)(s, k + 2, k == 0)
    with s.placed(12.4, edge - 1.8, floor, 186):
        porter(s)
    with s.placed(-14.4, front - 9.0):
        tree(s, 12.0, 41, (74, 108, 54))
    with s.placed(13.0, front - 6.0, 0.0, 70):
        handcart(s, lambda s: sacks(s, 1, 1, 2))


# Where along the track the stone station's footbridge crosses it, half its width, how far from
# the track the pier on the platform stands and how high the bridge springs from it.
CROSSING, HALF_DECK = -13.4, 0.95
PIER, SPRING = -EDGE_FROM_TRACK - 1.5, 5.4
# Half the depth of the landings on its piers, where its stairs turn off along the track, half the
# width of those stairs, and how long and how high their steps are.
LANDING, HALF_STAIR = 0.72, 0.72
TREAD, RISER = 0.32, 0.21
STEP_STONE = Paint((206, 192, 158), Stuff.COPING)
# How wide each cross of the lattice along its sides is.
CROSS_WIDE = 0.35


def footbridge(s: Scene, far: float) -> None:
    """The stone station's footbridge over the track: an arch of maroon iron with cream lattice
    along its sides, from the landing over the stairs on its platform to another over stairs of
    its own, `far` metres past the middle of the nearest track."""
    u, half, spring = CROSSING, HALF_DECK, SPRING
    near, far_end = PIER + LANDING, far - LANDING
    rise = 0.7 + 0.03 * (far_end - near)
    steps = max(6, round((far_end - near) / 1.05))

    def deck(t: float) -> tuple[float, float]:
        return near + (far_end - near) * t, spring + rise * 4 * t * (1 - t)

    _landing(s, u, far, half, 0.0, spring, 1.0)
    plank = Paint((150, 126, 98), Stuff.PLANKS, 0.3)
    for k in range(steps):
        (v0, z0), (v1, z1) = deck(k / steps), deck((k + 1) / steps)
        s.face(
            [(u - half, v0, z0), (u - half, v1, z1), (u + half, v1, z1), (u + half, v0, z0)],
            plank,
            (0.0, z0 - z1, v1 - v0),
            (1, 0, 0),
        )
        for side in (-half, half):
            _lattice(s, (u + side, v0, z0), (u + side, v1, z1), k % 2 == 0 or k == steps - 1)


def _lattice(s: Scene, a: Sequence[float], b: Sequence[float], post: bool = True) -> None:
    """A length of a footbridge's side between two points of its deck: a beam, a rail over cream
    lattice and, where wanted, a post at its start."""
    (u0, v0, z0), (u1, v1, z1) = a, b
    crosses = max(1, round(math.dist(a, b) / CROSS_WIDE))
    s.bar((u0, v0, z0 - 0.18), (u1, v1, z1 - 0.18), 0.12, MAROON_IRON, 0.5)
    s.bar((u0, v0, z0 + 1.2), (u1, v1, z1 + 1.2), 0.11, MAROON_IRON, 0.14)

    def between(t: float, up: float) -> tuple[float, float, float]:
        return u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, z0 + (z1 - z0) * t + up

    with s.thin():
        for n in range(crosses):
            start, end = n / crosses, (n + 1) / crosses
            s.bar(between(start, 0.08), between(end, 1.14), 0.07, CREAM_IRON)
            s.bar(between(start, 1.14), between(end, 0.08), 0.07, CREAM_IRON)
    if post:
        s.box((u0 - 0.08, u0 + 0.08), (v0 - 0.08, v0 + 0.08), (z0 - 0.2, z0 + 1.34), MAROON_IRON)


def _landing(
    s: Scene, u: float, v: float, half: float, foot: float, top: float, outward: float
) -> None:
    """One end of a footbridge: the stone pier it springs from, a landing on it railed where it
    looks away from the bridge, `outward` along v, and from the stairs, and the stone stairs down
    from it along the track, towards the station's house."""
    out, deep = half + 0.35, LANDING
    s.box((u - out, u + out), (v - deep + 0.1, v + deep - 0.1), (foot, top - 0.25), BUFF_STONE)
    for z in ((top - 0.25, top), (foot, foot + 0.4)):
        s.box((u - out - 0.1, u + out + 0.1), (v - deep, v + deep), z, DARK_STONE)
    back = v + outward * (deep - 0.12)
    _lattice(s, (u - half, back, top), (u + half, back, top))
    _lattice(s, (u - half, v - outward * deep, top), (u - half, back, top), post=False)
    _stairs(s, u + out, v, foot, top)


def _stairs(s: Scene, u: float, v: float, foot: float, top: float) -> None:
    """A flight of stone steps between iron rails down along the track from `u`, as wide as a
    footbridge's stairs, solid to the ground."""
    count, half = round((top - foot) / RISER), HALF_STAIR
    drop = (top - foot) / count
    for side in (-1.0, 1.0):
        s.face(
            [
                (u, v + side * half, foot),
                (u + TREAD * (count - 1), v + side * half, foot),
                (u, v + side * half, top - drop),
            ],
            BUFF_STONE,
            (0.0, side, 0.0),
        )
    for k in range(count - 1):
        a, z = u + TREAD * k, top - drop * (k + 1)
        s.box((a, a + TREAD), (v - half - 0.05, v + half + 0.05), (z - drop, z), STEP_STONE)
    end = u + TREAD * count
    for side in (-half, half):
        for up, wide in ((1.05, 0.11), (0.58, 0.06)):
            s.bar((u, v + side, top + up), (end, v + side, foot + up), wide, MAROON_IRON)
        for k in range(0, count + 1, 4):
            a, z = u + TREAD * k, top - drop * k
            s.box(
                (a - 0.05, a + 0.05),
                (v + side - 0.05, v + side + 0.05),
                (z - drop, z + 1.1),
                MAROON_IRON,
            )
