"""Stations at their fourth level (railroads.ui.pixel.art.stations): the stations of cities, each
after a real one:

- the one at Jackson, Michigan: orange brick, two pavilions of two floors under wide white eaves
  joined by a long low wing with a canopy on timber posts the whole way along it;
- a station in the Tudor manner: stone below, brick and half-timbering above, steep gables to the
  track and tall clustered chimneys;
- the Grand Central Depot of 1871 in New York: three floors of dark red brick dressed in white,
  its pavilions under great swelling domes of slate with flags over them.

Each is built with the middle of the track nearest it along v = 0 and its platform at -v."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.harbour import GOLD, IRON, Wall, ball, crate, dray, flag, sacks
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.station_parts import (
    EDGE_FROM_TRACK,
    FRONT,
    LEAD,
    Platform,
    Sash,
    band,
    bench,
    bracket,
    bush,
    candelabra,
    child,
    chimney,
    clock_face,
    dentils,
    door,
    dormer,
    finial,
    flower_bed,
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
    quoins,
    sign,
    skirt,
    stacked,
    stationmaster,
    tree,
    trolley,
    walls,
    window,
    yard,
)


def row(
    wall: Wall, spots: Sequence[float], low: float, wide: float, high: float, look: Sash
) -> None:
    """A window at each of the spots along a wall."""
    for at in spots:
        window(wall, at, low, wide, high, look)


def spaced(long: float, count: int, margin: float = 0.0) -> list[float]:
    """The middles of `count` bays along `long` metres, `margin` in from its ends."""
    return [margin + (long - 2 * margin) * (k + 0.5) / count for k in range(count)]


def awning(
    s: Scene,
    u: Flat,
    front: float,
    out: float,
    z: Flat,
    roof: Paint,
    posts: int,
    made: Paint,
    floor: float,
    thick: float = 0.2,
) -> None:
    """A canopy along a station's front on `posts` with curved braces, its roof falling towards
    the track."""
    s.thing()
    skirt(s, u, (front - 1.0, front), out, z, roof, (FRONT,), made, 0.3)
    at_edge = front + out - 0.45
    s.box(
        (u[0] + 0.2, u[1] - 0.2), (at_edge - 0.1, at_edge + 0.1), (z[0] - 0.36, z[0] - 0.04), made
    )
    for k in range(posts):
        a = u[0] + 0.6 + (u[1] - u[0] - 1.2) * k / (posts - 1)
        s.box(
            (a - thick / 2, a + thick / 2),
            (at_edge - thick / 2, at_edge + thick / 2),
            (floor, z[0] - 0.1),
            made,
        )
        s.box(
            (a - 0.2, a + 0.2),
            (at_edge - 0.2, at_edge + 0.2),
            (floor, floor + 0.4),
            made.toned(0.85),
        )
        for way in (-1.0, 1.0):
            s.bar((a, at_edge, z[0] - 1.1), (a + way * 0.85, at_edge, z[0] - 0.2), 0.13, made)
        s.bar((a, at_edge, z[0] - 1.1), (a, at_edge - 1.0, z[0] - 0.1), 0.13, made)


def crowd(
    s: Scene, floor: float, spots: Sequence[tuple[float, float, float]], first: int = 0
) -> None:
    """People waiting on the platform, each `spots` metres along it, back from its edge and turned
    some way."""
    for k, (u, back, turn) in enumerate(spots):
        with s.placed(u, -EDGE_FROM_TRACK - back, floor, turn):
            n = k + first
            if n % 7 == 6:
                child(s, n)
            elif n % 2:
                lady(s, n, n % 5 == 1)
            else:
                gentleman(s, n, n % 3 == 0)


# The long station with two pavilions.

ORANGE_BRICK = Paint((190, 88, 58), Stuff.BRICK)
EAVES_WHITE = Paint((228, 230, 228), Stuff.TIMBER)
HOOD_CREAM = Paint((230, 208, 162), Stuff.ASHLAR)
NIGHT_SLATE = Paint((84, 86, 92), Stuff.SLATES)
POST_BROWN = Paint((112, 82, 60), Stuff.TIMBER)
GREEN_LEAF = Paint((56, 82, 68), Stuff.BOARDS, 0.2)
CITY_BOARD = Paint((236, 236, 230), Stuff.LETTERS, 0.36)
CITY_FLAGS = Platform(
    Paint((158, 152, 140), Stuff.ASHLAR),
    Paint((206, 200, 184), Stuff.COPING),
    Paint((146, 138, 124), Stuff.ASHLAR),
    1.3,
    7.0,
    (-30.0, 30.0),
)
HOODS = Sash(Paint((222, 218, 200)), (2, 2), None, 0.1, HOOD_CREAM, HOOD_CREAM, 0.24, 0.5)


def long_station(s: Scene) -> None:
    """The long brick station, a pavilion of two floors at either end of its wing."""
    platform(s, CITY_FLAGS)
    front, floor = CITY_FLAGS.back, CITY_FLAGS.high
    yard(s, (-23.0, 23.0), (front - 14.0, front + 1.0))
    u, v = (-15.4, 15.4), (front - 8.4, front)
    eaves, top = floor + 5.6, floor + 8.6
    s.box(u, v, (0.0, floor + 0.4), Paint((164, 154, 136), Stuff.ASHLAR))
    s.box(u, v, (floor + 0.4, eaves), ORANGE_BRICK)
    track, _, street, _ = walls(s, u, v)
    leaf = Sash(HOODS.frame, (2, 2), None, 0.1, None, HOOD_CREAM, 0.24, 0.5)
    for wall in (track, street):
        for k, at in enumerate(spaced(30.8, 12)):
            if k in (2, 5, 6, 9):
                door(wall, at, floor + 0.05, 1.5, 3.7, GREEN_LEAF, leaf, 1.1, 2)
            else:
                window(wall, at, floor + 1.15, 1.2, 2.6, HOODS)
        wall.block((0.0, wall.long), (eaves - 0.55, eaves - 0.2), 0.16, EAVES_WHITE)
    s.thing()
    gabled(s, u, v, (eaves, top), NIGHT_SLATE, ORANGE_BRICK, 0.7, 0.0, NIGHT_SLATE.toned(0.8))
    for at in (-8.5, 0.0, 8.5):
        chimney(
            s, at, front - 5.6, (top - 1.6, top + 1.4), (0.55, 0.45), ORANGE_BRICK, HOOD_CREAM, 2
        )
    awning(s, u, front, 4.2, (floor + 3.9, floor + 4.9), NIGHT_SLATE, 9, POST_BROWN, floor, 0.24)
    for a, b in ((-26.2, -15.4), (15.4, 26.2)):
        _pavilion(s, (a, b), front, floor)
    sign(
        Wall(s, (-15.4, front + 4.24), (15.4, front + 4.24)),
        15.4,
        (floor + 3.55, floor + 4.25),
        5.0,
        CITY_BOARD,
        0.06,
    )
    _long_station_life(s, floor, front)


def _pavilion(s: Scene, u: Flat, front: float, floor: float) -> None:
    """A square pavilion of two floors under a low hipped roof with wide white bracketed eaves."""
    s.thing()
    v = (front - 10.2, front + 1.4)
    eaves, top = floor + 9.0, floor + 11.6
    s.box(u, v, (0.0, floor + 0.4), Paint((164, 154, 136), Stuff.ASHLAR))
    s.box(u, v, (floor + 0.4, eaves), ORANGE_BRICK)
    sides = walls(s, u, v)
    band(sides, (floor + 4.6, floor + 4.82), 0.08, HOOD_CREAM)
    for number, wall in enumerate(sides):
        long = wall.long
        outer = spaced(long, 3, 0.8)
        for k, at in enumerate(outer):
            if k == 1:
                window(wall, at - 0.62, floor + 5.4, 1.0, 2.3, HOODS)
                window(wall, at + 0.62, floor + 5.4, 1.0, 2.3, HOODS)
                if number in (0, 2):
                    door(
                        wall,
                        at,
                        floor + 0.05,
                        1.9,
                        3.6,
                        GREEN_LEAF,
                        Sash(HOODS.frame, (2, 2), None, 0.1, None, HOOD_CREAM, 0.26, 0.5),
                        0.95,
                        2,
                    )
                else:
                    window(wall, at - 0.62, floor + 1.15, 1.0, 2.6, HOODS)
                    window(wall, at + 0.62, floor + 1.15, 1.0, 2.6, HOODS)
            else:
                window(wall, at, floor + 1.15, 1.2, 2.6, HOODS)
                window(wall, at, floor + 5.4, 1.15, 2.3, HOODS)
        wall.block((0.0, long), (eaves - 1.05, eaves - 0.35), 0.14, EAVES_WHITE)
        for k in range(round(long / 1.0) + 1):
            at = long * k / round(long / 1.0)
            wall.block((at - 0.11, at + 0.11), (eaves - 0.95, eaves - 0.3), 0.75, EAVES_WHITE)
    s.thing()
    over = 1.15
    out_u, out_v = (u[0] - over, u[1] + over), (v[0] - over, v[1] + over)
    s.box(out_u, out_v, (eaves - 0.34, eaves), EAVES_WHITE)
    hipped(s, u, v, (eaves, top), NIGHT_SLATE, over - 0.05, NIGHT_SLATE.toned(0.8))
    middle = sum(u) / 2
    for at in (middle - 2.4, middle + 2.4):
        chimney(s, at, sum(v) / 2, (top - 1.0, top + 2.0), (0.6, 0.5), ORANGE_BRICK, HOOD_CREAM, 2)


def _long_station_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(-2.0, edge - 1.5, floor, 60):
        stationmaster(s)
    for u in (-28.6, -18.4, 18.4, 28.6):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 4.0)
    for u in (-13.0, -6.0, 6.0, 13.0):
        with s.placed(u, edge - 6.2, floor):
            bench(s, 2.2)
    with s.placed(8.6, edge - 1.9, floor, 184):
        trolley(s, 4)
    with s.placed(5.8, edge - 1.7, floor, 4):
        porter(s)
    with s.placed(-21.6, edge - 3.0, floor, 6):
        trolley(s, 3)
    crowd(
        s,
        floor,
        (
            (-15.4, 1.6, 60),
            (-14.2, 1.9, 130),
            (-9.6, 1.5, 70),
            (12.2, 1.7, 110),
            (13.4, 1.9, 60),
            (21.8, 2.6, 80),
            (14.2, 2.6, 100),
            (24.4, 2.4, 140),
            (-26.6, 2.8, 40),
        ),
    )
    for u in (-22.9, -18.7, 18.7, 22.9):
        with s.placed(u, edge - 5.2, floor):
            planter(s, (236, 190, 90) if u < 0 else (222, 96, 108))
    with s.placed(27.4, front - 2.6, 0.0, 90):
        flower_bed(s, 3.4, 1.2, (240, 236, 226))
    with s.placed(-19.6, front - 12.4):
        tree(s, 11.5, 71, (82, 116, 56))
    for u, look in ((-6.0, 0), (7.0, 1)):
        with s.placed(u, front - 13.0, 0.0, 182):
            dray(s, look, lambda s: sacks(s, 3, 2, 2))


# The station in the Tudor manner.

LIMESTONE = Paint((218, 200, 158), Stuff.ASHLAR)
TUDOR_BRICK = Paint((152, 72, 54), Stuff.BRICK)
CREAM_PLASTER = Paint((238, 226, 196), Stuff.PLASTER)
BLACK_OAK = Paint((72, 52, 40), Stuff.TIMBER)
TUDOR_SLATE = Paint((104, 106, 110), Stuff.SLATES)
LEADED = Sash(
    Paint((92, 74, 58)),
    (2, 1),
    Paint((218, 208, 182), Stuff.ASHLAR),
    0.16,
    Paint((218, 208, 182), Stuff.ASHLAR),
    glass=Stuff.LATTICE,
)
TUDOR_BOARD = Paint((58, 42, 34), Stuff.LETTERS, 0.34)
YORK_STONE = Platform(
    Paint((164, 154, 134), Stuff.ASHLAR),
    Paint((198, 190, 168), Stuff.COPING),
    Paint((150, 140, 120), Stuff.ASHLAR),
    1.3,
    7.0,
    (-29.0, 30.0),
)


def mullioned(
    wall: Wall, at: float, low: float, lights: int, high: float, look: Sash = LEADED
) -> None:
    """A window of several tall leaded lights side by side between posts of stone."""
    wide = 0.72
    span = lights * wide
    stone = look.casing or look.frame
    wall.patch(
        (at - span / 2 - 0.2, at + span / 2 + 0.2), (low - 0.12, low + high + 0.2), stone, 0.05
    )
    for k in range(lights):
        a = at - span / 2 + (k + 0.5) * wide
        panes = Paint((104, 88, 72), Stuff.LATTICE, 0.28)
        wall.patch((a - wide / 2 + 0.07, a + wide / 2 - 0.07), (low, low + high), panes, 0.08)
    wall.patch(
        (at - span / 2, at + span / 2), (low + high * 0.62, low + high * 0.62 + 0.1), stone, 0.1
    )
    wall.block((at - span / 2 - 0.3, at + span / 2 + 0.3), (low - 0.28, low - 0.1), 0.16, stone)


def half_timbered(wall: Wall, z: Flat, bays: int, braces: bool = True) -> None:
    """Oak posts, rails and braces on the plaster of a wall."""
    low, high = z
    long = wall.long
    for at in (low, high - 0.24, (low + high) / 2 - 0.1):
        wall.patch((0.0, long), (at, at + 0.24), BLACK_OAK, 0.06)
    for k in range(bays + 1):
        at = long * k / bays
        wall.patch((max(0.0, at - 0.12), min(long, at + 0.12)), (low, high), BLACK_OAK, 0.06)
    if braces:
        step = long / bays
        for at, way in ((step * 0.1, 1.0), (long - step * 0.1, -1.0)):
            wall.slant((at, low + 0.2), (at + way * step * 0.85, (low + high) / 2), 0.2, BLACK_OAK)


def timbered_gable(wall: Wall, eaves: float, top: float, posts: int = 6) -> None:
    """Oak laid over the plaster of a gable: a collar, posts and curved braces under its slopes."""
    long = wall.long
    half, rise = long / 2, top - eaves
    wall.patch((0.0, long), (eaves - 0.12, eaves + 0.16), BLACK_OAK, 0.07)
    for share in (0.36, 0.68):
        a = half * share
        wall.patch(
            (a, long - a), (eaves + rise * share - 0.1, eaves + rise * share + 0.1), BLACK_OAK, 0.07
        )
    for k in range(1, posts):
        at = long * k / posts
        reach = rise * (1 - abs(at - half) / half)
        if reach > 0.5:
            wall.patch((at - 0.09, at + 0.09), (eaves, eaves + reach - 0.1), BLACK_OAK, 0.065)
    for way in (-1.0, 1.0):
        wall.slant(
            (half + way * half * 0.72, eaves + 0.15),
            (half + way * half * 0.30, eaves + rise * 0.36),
            0.18,
            BLACK_OAK,
            0.07,
        )


def tudor_station(s: Scene) -> None:
    """The half-timbered station, three steep gables to the track and a great one at its end."""
    platform(s, YORK_STONE)
    front, floor = YORK_STONE.back, YORK_STONE.high
    yard(s, (-23.0, 23.0), (front - 14.0, front + 1.0))
    u, v = (-21.8, 22.6), (front - 10.4, front)
    storey, eaves, top = floor + 4.5, floor + 8.6, floor + 14.8
    s.box(u, v, (0.0, storey), LIMESTONE)
    s.box(u, v, (storey, eaves), TUDOR_BRICK)
    track, end, street, start = walls(s, u, v)
    for wall in (track, street):
        wall.block(
            (0.0, wall.long),
            (storey - 0.12, storey + 0.14),
            0.12,
            Paint((218, 208, 182), Stuff.ASHLAR),
        )
        for at in (3.4, 17.8, 28.2, 42.6):
            mullioned(wall, at, floor + 1.2, 4, 2.2)
        for at in (12.4, 33.6):
            mullioned(wall, at, storey + 1.2, 3, 1.9)
            mullioned(wall, at, floor + 1.2, 3, 2.2)
    for at in (7.6, 23.0, 38.4):
        _tudor_door(track, at, floor)
    for wall in (end, start):
        long = wall.long
        wall.block(
            (0.0, long), (storey - 0.12, storey + 0.14), 0.12, Paint((218, 208, 182), Stuff.ASHLAR)
        )
        for at in (2.8, 7.6):
            mullioned(wall, at, floor + 1.2, 4, 2.3)
        wall.patch((0.0, long), (storey + 0.14, eaves), CREAM_PLASTER, 0.03)
        half_timbered(wall, (storey + 0.14, eaves), 8)
        mullioned(wall, long / 2, storey + 1.1, 5, 2.1)
    s.thing()
    gabled(s, u, v, (eaves, top), TUDOR_SLATE, CREAM_PLASTER, 0.6, 0.55, LEAD, BLACK_OAK, 0.4)
    for wall in (end, start):
        timbered_gable(wall, eaves, top, 8)
        mullioned(wall, wall.long / 2, eaves + 1.0, 3, 1.5)
    for at, wide in ((-15.4, 9.4), (0.0, 10.4), (15.4, 9.4)):
        _tudor_gable(s, at, wide, front, storey, eaves, top)
    for at in (-7.8, 7.8):
        _clustered_chimney(s, at, front - 5.2, (top - 1.2, top + 4.4))
    _clustered_chimney(s, 19.4, front - 8.2, (top - 4.2, top + 3.2))
    for a, b in ((-23.4, -5.6), (-5.6, 5.6), (5.6, 23.4)):
        awning(
            s,
            (a, b),
            front + 0.9,
            3.6,
            (floor + 3.7, floor + 5.0),
            TUDOR_SLATE,
            4 if b - a < 12 else 5,
            BLACK_OAK,
            floor,
            0.3,
        )
    sign(
        Wall(s, (-5.6, front + 4.55), (5.6, front + 4.55)),
        5.6,
        (floor + 3.35, floor + 4.05),
        4.6,
        TUDOR_BOARD,
        0.06,
    )
    _tudor_life(s, floor, front)


def _tudor_door(wall: Wall, at: float, floor: float) -> None:
    stone = Paint((218, 208, 182), Stuff.ASHLAR)
    lay(wall, opening(at, floor, 2.0, 3.2, 0.55, 0.3), stone, 0.06)
    lay(wall, opening(at, floor, 2.0, 3.2, 0.55), Paint((88, 58, 42), Stuff.BOARDS, 0.22), 0.09)
    wall.patch((at - 0.04, at + 0.04), (floor, floor + 3.0), BLACK_OAK, 0.1)


def _tudor_gable(
    s: Scene, at: float, wide: float, front: float, storey: float, eaves: float, top: float
) -> None:
    """A cross wing with its half-timbered gable to the track, jettied out over the stone."""
    s.thing()
    out, peak = front + 0.95, top - 0.2
    face = dormer(
        s,
        at,
        out,
        storey - 0.1,
        (wide, eaves - storey + 0.1, peak - eaves),
        5.4,
        TUDOR_SLATE,
        CREAM_PLASTER,
        0.55,
        BLACK_OAK,
        0,
        LEAD,
    )
    half_timbered(face, (storey - 0.1, eaves), 6)
    timbered_gable(face, eaves, peak, 6)
    mullioned(face, wide / 2, storey + 1.0, 4, 2.0)
    mullioned(face, wide / 2, eaves + 0.9, 3, 1.5)
    face.block((-0.1, wide + 0.1), (storey - 0.3, storey - 0.02), 0.12, BLACK_OAK)
    for k in (0.4, wide - 0.4):
        bracket(
            Wall(s, (at - wide / 2, front), (at + wide / 2, front)),
            k,
            storey - 0.2,
            0.9,
            1.1,
            BLACK_OAK,
            curved=True,
            thick=0.22,
        )
    finial(s, at, out + 0.5, peak - 0.1, 1.1, BLACK_OAK)


def _clustered_chimney(s: Scene, u: float, v: float, z: Flat) -> None:
    """A tall stack of brick parted into three shafts with moulded heads and pots."""
    low, top = z
    s.thing()
    s.box((u - 1.15, u + 1.15), (v - 0.62, v + 0.62), (low, top - 3.4), TUDOR_BRICK)
    s.box((u - 1.28, u + 1.28), (v - 0.75, v + 0.75), (top - 3.6, top - 3.3), LIMESTONE)
    for k in (-1, 0, 1):
        at = u + 0.76 * k
        with s.placed(at, v, 0.0, 45):
            s.box((-0.3, 0.3), (-0.3, 0.3), (top - 3.3, top - 0.5), TUDOR_BRICK)
    s.box((u - 1.2, u + 1.2), (v - 0.5, v + 0.5), (top - 0.5, top - 0.28), TUDOR_BRICK.toned(0.9))
    s.box((u - 1.34, u + 1.34), (v - 0.62, v + 0.62), (top - 0.28, top), TUDOR_BRICK)
    for k in (-1, 0, 1):
        s.lathe(
            [(top, 0.22), (top + 0.75, 0.16), (top + 0.78, 0.2)],
            Paint((186, 108, 72)),
            Paint((60, 44, 38)),
            (u + 0.76 * k, v),
            8,
        )


def _tudor_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(2.4, edge - 1.4, floor, 60):
        stationmaster(s)
    for u in (-27.4, 28.4):
        with s.placed(u, edge - 1.0, floor):
            lantern(s, 4.0, Paint((66, 50, 42)))
    for u in (-18.5, -10.4, 10.4, 18.5):
        with s.placed(u, edge - 6.0, floor):
            bench(s, 2.2, BLACK_OAK)
    with s.placed(-13.4, edge - 1.8, floor, 4):
        trolley(s, 4)
    with s.placed(-16.2, edge - 1.6, floor, 182):
        porter(s)
    crowd(
        s,
        floor,
        (
            (-21.6, 1.7, 60),
            (-20.4, 1.9, 130),
            (-5.4, 1.5, 70),
            (7.4, 1.6, 100),
            (8.6, 1.9, 60),
            (14.6, 1.5, 120),
            (9.2, 2.6, 90),
            (19.6, 1.7, 80),
            (24.8, 2.0, 140),
        ),
        2,
    )
    for k, v in enumerate((-1.2, -4.0)):
        with s.placed(24.6, front + v):
            bush(s, 1.4 + 0.2 * k, (176, 108, 52) if k else (96, 122, 60), k)
    for k, (u, v, high, leaves) in enumerate(
        (
            (-24.6, 6.4, 11.5, (196, 122, 46)),
            (-16.5, 13.2, 11.0, (206, 146, 58)),
            (11.0, 13.8, 10.5, (188, 98, 42)),
        )
    ):
        with s.placed(u, front - v):
            tree(s, high, 81 + k, leaves)
    with s.placed(25.8, edge - 4.4, floor):
        name_board(s, TUDOR_BOARD, 3.6, posts=BLACK_OAK)
    with s.placed(0.0, front - 14.0, 0.0, 182):
        dray(s, 1, lambda s: sacks(s, 2, 2, 2))


# The depot under swelling domes.

DARK_RED = Paint((138, 56, 48), Stuff.BRICK)
DRESSING = Paint((232, 226, 208), Stuff.ASHLAR)
DOME_SLATE = Paint((90, 94, 100), Stuff.SLATES)
GLASS_ROOF = Paint((62, 76, 72), Stuff.GLAZED, 0.62, 1.5)
DEPOT_GREEN = Paint((48, 66, 60), Stuff.STEEL)
DRESSED = Sash(Paint((206, 200, 184)), (2, 2), None, 0.1, DRESSING, DRESSING, 0.22, 0.14)
ARCADE = Sash(Paint((206, 200, 184)), (2, 3), None, 0.1, DRESSING, DRESSING, 0.28, 0.5)
DEPOT_BOARD = Paint((118, 48, 42), Stuff.LETTERS, 0.36)
GREY_FLAGS = Platform(
    Paint((154, 150, 142), Stuff.ASHLAR),
    Paint((212, 208, 196), Stuff.COPING),
    Paint((140, 136, 126), Stuff.ASHLAR),
    1.4,
    7.4,
    (-30.4, 30.4),
)


def domed_station(s: Scene) -> None:
    """The great brick depot, a pavilion under a dome at either end and the greatest in the
    middle."""
    platform(s, GREY_FLAGS)
    front, floor = GREY_FLAGS.back, GREY_FLAGS.high
    yard(s, (-23.0, 23.0), (front - 14.0, front + 1.0))
    eaves = floor + 12.6
    for a, b in ((-18.0, -6.4), (6.4, 18.0)):
        _depot_wing(s, (a, b), front, floor, eaves)
    for a, b, wide in ((-27.0, -18.0, 0), (18.0, 27.0, 0), (-6.4, 6.4, 1)):
        _domed_pavilion(s, (a, b), front, floor, eaves + 1.6 * wide, bool(wide))
    for a, b, posts in ((-27.2, -6.6, 7), (6.6, 27.2, 7)):
        awning(
            s,
            (a, b),
            front + 0.9,
            4.1,
            (floor + 4.0, floor + 5.0),
            GLASS_ROOF,
            posts,
            DEPOT_GREEN,
            floor,
            0.2,
        )
    awning(
        s,
        (-6.6, 6.6),
        front + 1.6,
        3.6,
        (floor + 4.5, floor + 5.5),
        GLASS_ROOF,
        4,
        DEPOT_GREEN,
        floor,
        0.2,
    )
    sign(
        Wall(s, (-6.6, front + 5.26), (6.6, front + 5.26)),
        6.6,
        (floor + 4.15, floor + 4.95),
        6.0,
        DEPOT_BOARD,
        0.06,
    )
    _depot_life(s, floor, front)


def _depot_wing(s: Scene, u: Flat, front: float, floor: float, eaves: float) -> None:
    """Three floors between two pavilions: an arcade below, windows in white dressings above, and a
    mansard with dormers."""
    v = (front - 10.0, front)
    s.box(u, v, (0.0, floor + 0.6), DRESSING.toned(0.86))
    s.box(u, v, (floor + 0.6, eaves), DARK_RED)
    track, _, street, _ = walls(s, u, v)
    long = u[1] - u[0]
    for wall in (track, street):
        for z in (floor + 4.6, floor + 8.6):
            wall.block((0.0, long), (z, z + 0.3), 0.12, DRESSING)
        wall.block((0.0, long), (eaves - 0.8, eaves - 0.1), 0.3, DRESSING)
        dentils(wall, (eaves - 1.05, eaves - 0.8), 0.22, DRESSING, 0.6)
        bays = spaced(long, 5, 0.3)
        row(wall, bays, floor + 0.9, 1.5, 3.2, ARCADE)
        row(wall, bays, floor + 5.4, 1.15, 2.4, DRESSED)
        row(wall, bays, floor + 9.3, 1.1, 1.9, DRESSED)
        for at in [0.0, *(k * long / 5 for k in range(1, 5)), long]:
            wall.block(
                (max(0.0, at - 0.2), min(long, at + 0.2)),
                (floor + 0.6, eaves - 0.8),
                0.1,
                DARK_RED.toned(1.08),
            )
    s.thing()
    mid = sum(v) / 2
    stacked(
        s,
        sum(u) / 2,
        mid,
        [
            (eaves - 0.1, long / 2, 5.25),
            (eaves + 2.2, long / 2, 4.4),
            (eaves + 3.0, long / 2, 3.4),
            (eaves + 3.4, long / 2, 0.0),
        ],
        DOME_SLATE,
    )
    for at in spaced(long, 3, 0.8):
        face = dormer(
            s,
            u[0] + at,
            front + 0.05,
            eaves + 0.25,
            (1.5, 1.35, 0.75),
            2.0,
            DOME_SLATE,
            DRESSING,
            0.18,
            DRESSING,
        )
        window(face, 0.75, eaves + 0.5, 0.85, 1.1, Sash(Paint((206, 200, 184)), (2, 2)))


def _domed_pavilion(
    s: Scene, u: Flat, front: float, floor: float, eaves: float, great: bool
) -> None:
    """A pavilion with white quoins under a convex mansard dome, with a round-headed dormer in each
    side, a clock in the greatest, iron cresting and a flag."""
    s.thing()
    out = 1.6 if great else 0.9
    wide = u[1] - u[0]
    v = (front + out - (wide if not great else 12.4), front + out)
    mu, mv = sum(u) / 2, sum(v) / 2
    s.box(u, v, (0.0, floor + 0.6), DRESSING.toned(0.86))
    s.box(u, v, (floor + 0.6, eaves), DARK_RED)
    sides = walls(s, u, v)
    for wall in sides:
        long = wall.long
        for z in (floor + 4.6, floor + 8.6):
            wall.block((-0.1, long + 0.1), (z, z + 0.34), 0.16, DRESSING)
        if great:
            wall.block((-0.1, long + 0.1), (floor + 12.2, floor + 12.5), 0.16, DRESSING)
        wall.block((-0.4, long + 0.4), (eaves - 0.9, eaves), 0.45, DRESSING)
        dentils(wall, (eaves - 1.2, eaves - 0.9), 0.32, DRESSING, 0.62)
        quoins(wall, (floor + 0.6, eaves - 0.9), DRESSING, 0.52, (0.85, 0.5))
        bays = spaced(long, 3, 1.0)
        row(wall, bays, floor + 0.9, 1.6, 3.2, ARCADE)
        for at in bays:
            window(wall, at, floor + 5.4, 1.2, 2.5, ARCADE)
            lay(
                wall,
                [(at - 0.95, floor + 8.14), (at + 0.95, floor + 8.14), (at, floor + 8.55)],
                DRESSING,
                0.1,
            )
            window(wall, at, floor + 9.3, 1.15, 2.1, ARCADE)
    half_u, half_v = wide / 2, (v[1] - v[0]) / 2
    swell = 8.2 if great else 6.6
    rings = [
        (eaves + swell * t, half_u * shape + 0.12, half_v * shape + 0.12)
        for t, shape in (
            (0.0, 0.97),
            (0.14, 0.99),
            (0.30, 0.96),
            (0.46, 0.88),
            (0.62, 0.75),
            (0.76, 0.59),
            (0.88, 0.43),
            (0.94, 0.33),
        )
    ]
    stacked(s, mu, mv, rings, DOME_SLATE)
    crown, (_, cu, cv) = eaves + swell * 0.94, rings[-1]
    s.box(
        (mu - cu - 0.25, mu + cu + 0.25),
        (mv - cv - 0.25, mv + cv + 0.25),
        (crown, crown + 0.35),
        DRESSING,
    )
    with s.thin():
        for wall in walls(s, (mu - cu, mu + cu), (mv - cv, mv + cv)):
            for k in range(9):
                at = wall.long * k / 8
                s.bar(wall.spot(at, crown + 0.35), wall.spot(at, crown + 1.15), 0.07, IRON)
            s.bar(wall.spot(0.0, crown + 0.9), wall.spot(wall.long, crown + 0.9), 0.07, IRON)
    for number, (turn, reach) in enumerate(
        ((90, half_v), (0, half_u), (270, half_v), (180, half_u))
    ):
        with s.placed(mu, mv, 0.0, turn):
            _dome_dormer(s, reach * 0.99 + 0.15, eaves + 0.5, great, number)
    for a in (-1.0, 1.0):
        for b in (-1.0, 1.0):
            with s.placed(mu + a * (half_u + 0.1), mv + b * (half_v + 0.1), 0.0):
                s.lathe(
                    [
                        (eaves, 0.34),
                        (eaves + 0.6, 0.22),
                        (eaves + 0.9, 0.36),
                        (eaves + 1.3, 0.1),
                        (eaves + 1.7, 0.02),
                    ],
                    DRESSING,
                    sides=8,
                )
    high = crown + (7.5 if great else 5.5)
    s.lathe([(crown + 0.3, 0.12), (high, 0.05)], Paint((236, 232, 222)), at=(mu, mv), sides=6)
    if great:
        ball(s, mu, mv, high + 0.2, 0.3, GOLD, 8)
        for way in (-1.0, 1.0):
            s.bar((mu, mv, high + 0.3), (mu + way * 1.1, mv, high + 0.95), 0.2, GOLD)
    else:
        ball(s, mu, mv, high + 0.1, 0.16, GOLD, 8)
        flag(
            s,
            (mu + 0.08, mv, high - 0.1),
            2.6,
            1.5,
            (Paint((36, 58, 92)), Paint((222, 182, 84)), Paint((36, 58, 92))),
        )


def _dome_dormer(s: Scene, out: float, z: float, great: bool, number: int) -> None:
    """A round-headed dormer of white stone on the side of a dome, facing +u: a window, or a clock
    in the greatest dome."""
    s.thing()
    half, high = (1.5, 2.3) if great else (1.15, 1.9)
    s.box((out - 2.4, out), (-half, half), (z, z + high), DRESSING)
    face = Wall(s, (out, half), (out, -half))
    lay(
        face,
        [
            (0.0, z + high),
            (2 * half, z + high),
            *(
                (half + half * math.cos(t), z + high + half * 0.62 * math.sin(t))
                for t in (math.pi * k / 8 for k in range(9))
            ),
        ],
        DRESSING,
        0.0,
    )
    roof = [
        (half + (half + 0.15) * math.cos(t), z + high + (half * 0.62 + 0.15) * math.sin(t))
        for t in (math.pi * k / 8 for k in range(9))
    ]
    for (a, z0), (b, z1) in itertools.pairwise(roof):
        p, q = face.spot(a, z0, 0.2), face.spot(b, z1, 0.2)
        r, t = face.spot(b, z1, -2.4), face.spot(a, z0, -2.4)
        s.face(
            [p, q, r, t],
            DOME_SLATE.toned(0.9),
            (0.0, -((a + b) / 2 - half) * 0.62, 1.0) if abs((a + b) / 2 - half) < half else None,
        )
    if great and number != 2:
        clock_face(face, half, z + high * 0.72, 1.05, Paint((70, 60, 54)))
    else:
        window(
            face,
            half,
            z + 0.4,
            half * 1.1,
            high * 0.92,
            Sash(Paint((206, 200, 184)), (2, 2), rise=0.5),
        )


def _depot_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(-1.6, edge - 1.3, floor, 60):
        stationmaster(s)
    for u in (-29.2, 29.2):
        with s.placed(u, edge - 1.2, floor):
            candelabra(s)
    for u in (-24.4, -16.0, -10.0, 10.0, 16.0, 24.4):
        with s.placed(u, edge - 6.2, floor):
            bench(s, 2.2, Paint((92, 112, 96), Stuff.TIMBER))
    with s.placed(12.6, edge - 1.7, floor, 184):
        trolley(s, 4)
    with s.placed(-20.2, edge - 1.8, floor, 4):
        trolley(s, 4)
    with s.placed(9.8, edge - 1.6, floor, 4):
        porter(s)
    with s.placed(-17.2, edge - 1.5, floor, 180):
        porter(s)
    crowd(
        s,
        floor,
        (
            (-27.0, 1.5, 60),
            (-25.8, 1.7, 130),
            (-13.6, 1.4, 70),
            (-12.4, 1.8, 110),
            (-7.0, 1.4, 60),
            (2.4, 1.6, 90),
            (3.6, 1.8, 140),
            (17.4, 1.5, 70),
            (18.6, 1.8, 120),
            (25.4, 1.5, 60),
            (26.6, 1.9, 130),
        ),
        1,
    )
    for k, (u, v) in enumerate(((20.6, 2.9), (21.8, 3.0))):
        with s.placed(u, edge - v, floor, 8 * k):
            crate(s, 1.1)
