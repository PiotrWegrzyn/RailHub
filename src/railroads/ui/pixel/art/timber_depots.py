"""Stations at their first level (railroads.ui.pixel.art.stations): the timber depots of country
places, after American ones of the last century but one, each on a low platform with a yard of
gravel behind it:

- a long depot of cream weatherboards over green wainscot, after the one at Wauseon, Ohio: a
  shingled roof on brackets, a bay for the agent to watch the line from, a lower freight end;
- a depot with a round end, after the Flint & Pere Marquette's at Marlette, Michigan: half an
  octagon of windows over barn-red boards under a steep roof of weathered shingles;
- a freight depot of worn white boards with a porch on posts over its sliding door.

Each is built with the middle of the track nearest it along v = 0 and its platform at -v."""

import itertools
import math

from railroads.ui.pixel.art.harbour import Wall, barrel, crate, dray, sacks
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.station_parts import (
    EDGE_FROM_TRACK,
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
    churn,
    door,
    finial,
    flower_bed,
    freight_door,
    gabled,
    gentleman,
    lady,
    lantern,
    name_board,
    pickets,
    planter,
    platform,
    porter,
    rail_fence,
    ridge,
    sign,
    sloping,
    stationmaster,
    strut,
    telegraph_pole,
    tree,
    trolley,
    trunk,
    walls,
    window,
    yard,
)

CREAM = Paint((246, 226, 172), Stuff.CLAPBOARD, 0.26)
GREEN_BOARDS = Paint((78, 104, 80), Stuff.BOARDS, 0.24)
GREEN = Paint((62, 88, 66), Stuff.TIMBER)
SHINGLES = Paint((128, 110, 94), Stuff.SHINGLES)
DECK = Paint((178, 150, 114), Stuff.PLANKS, 0.32)
DECK_EDGE = Paint((142, 114, 84), Stuff.TIMBER)
DECK_WALL = Paint((112, 88, 66), Stuff.BOARDS, 0.4)
BLACK_LETTERS = Paint((240, 238, 226), Stuff.LETTERS, 0.36)

WOODEN = Platform(DECK, DECK_EDGE, DECK_WALL, 0.85, 4.5, (-16.5, 17.5), across=True)


def long_depot(s: Scene) -> None:
    """The long depot with a bay and a freight end."""
    platform(s, WOODEN)
    front, floor = WOODEN.back, WOODEN.high
    yard(s, (-19.0, 20.0), (front - 15.0, front + 1.0))
    u, v = (-9.2, 6.4), (front - 6.4, front)
    eaves, top = floor + 3.95, floor + 5.85
    s.box(u, v, (0.0, floor + 0.2), STONE)
    s.box(u, v, (floor + 0.2, eaves), CREAM)
    sash = Sash(WHITE, (2, 2), WHITE_TIMBER, 0.15, WHITE_TIMBER)
    sides = walls(s, u, v)
    for wall in sides:
        long = wall.long
        wall.patch((0.0, long), (floor + 0.2, floor + 1.15), GREEN_BOARDS, 0.04)
        wall.block((0.0, long), (floor + 1.12, floor + 1.24), 0.09, GREEN)
        wall.block((0.0, long), (eaves - 0.3, eaves), 0.07, WHITE_TIMBER)
        for a, b in ((0.0, 0.24), (long - 0.24, long)):
            wall.patch((a, b), (floor + 0.2, eaves), WHITE_TIMBER, 0.06)
    track, end, street, start = sides
    for at in (1.6, 3.5):
        window(track, at, floor + 1.32, 0.95, 1.75, sash)
    door(track, 5.6, floor, 1.1, 2.75, GREEN_BOARDS.toned(0.9), sash, 0.5)
    for at in (11.6, 13.6):
        window(track, at, floor + 1.32, 0.95, 1.75, sash)
    for at in (2.4, 5.0, 10.6, 13.2):
        window(street, at, floor + 1.32, 0.95, 1.75, sash)
    door(street, 7.8, floor, 1.2, 2.75, GREEN_BOARDS.toned(0.9), sash, 0.5)
    for wall in (end, start):
        for at in (1.9, 4.5):
            window(wall, at, floor + 1.32, 0.95, 1.75, sash)
    _bay(s, -1.0, front, floor, eaves, sash)
    s.thing()
    gabled(s, u, v, (eaves, top), SHINGLES, CREAM, 1.1, 0.95, SHINGLES.toned(0.82), GREEN, 0.26)
    for wall, spots in (
        (track, (0.25, 2.55, 4.6, 10.4, 12.6, 15.3)),
        (street, (0.3, 3.7, 9.2, 15.3)),
    ):
        for at in spots:
            bracket(wall, at, eaves - 0.42, 0.92, 1.0, GREEN)
    for wall in (end, start):
        for at in (0.2, 3.2, 6.2):
            rise = 1.25 if at == 3.2 else 0.0
            bracket(wall, at, eaves - 0.15 + rise, 0.85, 1.0, GREEN)
        sign(wall, 3.2, (eaves + 0.1, eaves + 0.62), 2.7, BLACK_LETTERS, 0.12)
    sign(
        walls(s, u, (v[0], front + 1.12))[0], 8.2, (eaves - 0.58, eaves + 0.02), 3.3, BLACK_LETTERS
    )
    chimney(s, -4.2, front - 3.2, (top - 0.6, top + 1.75), (0.45, 0.45))
    _freight_end(s, (6.4, 12.2), front, floor)
    _platform_life(s, floor)
    _street_side(s, front)


def _bay(s: Scene, at: float, front: float, floor: float, eaves: float, sash: Sash) -> None:
    """The agent's bay by the track, windows on its three sides."""
    s.thing()
    u, v = (at - 1.55, at + 1.55), (front - 0.1, front + 0.95)
    s.box(u, v, (floor, eaves - 0.1), CREAM)
    for number, wall in enumerate(walls(s, u, v)):
        if number == 2:
            continue
        long = wall.long
        wall.patch((0.0, long), (floor, floor + 1.15), GREEN_BOARDS, 0.04)
        wall.block((0.0, long), (floor + 1.12, floor + 1.24), 0.07, GREEN)
        if number == 0:
            for middle in (0.55, 1.55, 2.55):
                window(wall, middle, floor + 1.32, 0.74, 1.75, sash)
        else:
            window(wall, long / 2, floor + 1.32, 0.6, 1.75, Sash(WHITE, (1, 2), WHITE_TIMBER, 0.1))


def _freight_end(s: Scene, u: tuple[float, float], front: float, floor: float) -> None:
    """The lower freight room at a depot's end, its sliding door to the track."""
    s.thing()
    v = (front - 5.6, front)
    eaves, top = floor + 3.15, floor + 4.65
    boards = Paint((222, 208, 170), Stuff.BOARDS, 0.3)
    s.box(u, v, (0.0, floor + 0.2), STONE)
    s.box(u, v, (floor + 0.2, eaves), boards)
    track, end, street, _ = walls(s, u, v)
    freight_door(track, 2.7, floor + 0.05, 2.2, 2.45, GREEN_BOARDS, WHITE_TIMBER)
    freight_door(street, 2.9, floor + 0.05, 2.2, 2.45, GREEN_BOARDS, WHITE_TIMBER)
    window(end, 2.8, floor + 1.5, 0.9, 0.95, Sash(WHITE, (2, 1), WHITE_TIMBER, 0.12))
    for wall in (track, end, street):
        wall.patch((wall.long - 0.2, wall.long), (floor + 0.2, eaves), WHITE_TIMBER, 0.05)
    for wall in (end, street):
        wall.patch((0.0, 0.2), (floor + 0.2, eaves), WHITE_TIMBER, 0.05)
    s.thing()
    over = SHINGLES.toned(0.95)
    gabled(s, u, v, (eaves, top), over, boards, 0.8, 0.6, SHINGLES.toned(0.8), GREEN, 0.22)
    for at in (0.6, 5.2):
        bracket(track, at, eaves - 0.35, 0.68, 0.8, GREEN, thick=0.13)


def _platform_life(s: Scene, floor: float) -> None:
    """What stands about on the long depot's platform, and who."""
    edge = -EDGE_FROM_TRACK
    with s.placed(-7.0, edge - 3.9, floor):
        bench(s, 2.2, Paint((96, 120, 92), Stuff.TIMBER))
    with s.placed(-13.4, edge - 3.2, floor):
        name_board(s, BLACK_LETTERS, 3.4, posts=GREEN)
    for u in (-15.0, 15.2):
        with s.placed(u, edge - 1.0 if u > 0 else edge - 0.9, floor):
            lantern(s, 3.4, GREEN)
    with s.placed(10.6, edge - 2.3, floor, 8):
        trolley(s, 4)
    for k, (u, v) in enumerate(((4.6, 3.7), (5.4, 3.85), (5.0, 3.1))):
        with s.placed(u, edge - v, floor):
            churn(s) if k < 3 else None
    with s.placed(13.4, edge - 3.4, floor, 12):
        crate(s, 1.0)
    with s.placed(13.5, edge - 3.35, floor + 1.0, -6):
        crate(s, 0.75, 1.1)
    with s.placed(14.6, edge - 3.6, floor):
        barrel(s, 1.0)
    with s.placed(2.2, edge - 1.5, floor, 60):
        stationmaster(s)
    with s.placed(-9.6, edge - 1.9, floor, 75):
        lady(s, 0, True)
    with s.placed(-10.9, edge - 2.1, floor, 40):
        gentleman(s, 0, True)
    with s.placed(-8.6, edge - 1.6, floor, 10):
        trunk(s, 0)
    for u, bloom in ((-3.0, (206, 78, 92)), (7.0, (236, 196, 84))):
        with s.placed(u, edge - 4.1, floor):
            planter(s, bloom)


def _street_side(s: Scene, front: float) -> None:
    """The yard behind the long depot, by the road."""
    with s.placed(16.4, front - 5.4):
        tree(s, 9.0, 4, (104, 136, 62))
    pickets(s, (-17.5, front - 0.2), (-9.6, front - 0.2))
    with s.placed(0.5, front - 10.6, 0.0, 186):
        dray(s, 0, lambda s: sacks(s, 2, 2, 2))
    with s.placed(13.6, front - 10.0):
        telegraph_pole(s)
    for u, v, size in ((-10.9, 1.4, 1.1), (-11.9, 4.8, 0.9), (14.1, 1.2, 1.0)):
        with s.placed(u, front - v):
            bush(s, size, seed=round(u))


# The depot with a round end.

BARN_RED = Paint((146, 58, 46), Stuff.BOARDS, 0.26)
BEIGE = Paint((222, 200, 156), Stuff.CLAPBOARD, 0.26)
BROWN = Paint((92, 64, 48), Stuff.TIMBER)
WEATHERED_SHINGLES = Paint((138, 124, 106), Stuff.SHINGLES)
GREY_TIMBER = Paint((146, 138, 124), Stuff.TIMBER)
STONES = Platform(
    Paint((182, 168, 138), Stuff.GRAVEL),
    Paint((128, 104, 78), Stuff.TIMBER),
    Paint((104, 84, 64), Stuff.PLANKS, 0.4),
    0.85,
    5.0,
    (-16.0, 17.0),
)
MARKER = Paint((38, 92, 62), Stuff.LETTERS, 0.26)


def round_ended_depot(s: Scene) -> None:
    """The depot with half an octagon of windows at its end, along +u."""
    platform(s, STONES, edge=0.4)
    front, floor = STONES.back, STONES.high
    yard(s, (-18.0, 19.0), (front - 15.0, front + 1.0))
    half, middle, centre = 3.3, front - 3.3, 4.6
    over, eaves = 1.25, floor + 3.55
    top = eaves + (half + over) * 0.82
    radius = half / math.cos(math.radians(22.5))
    ring = [
        (centre + radius * math.cos(math.radians(a)), middle + radius * math.sin(math.radians(a)))
        for a in (67.5, 22.5, -22.5, -67.5)
    ]
    west = -8.4
    outline = [(west, front), *ring, (west, front - 2 * half)]
    s.prism(outline, (0.0, floor + 0.2), STONE)
    s.prism(outline, (floor + 0.2, eaves), BEIGE)
    sash = Sash(Paint((240, 230, 202)), (2, 3), Paint((232, 220, 188), Stuff.TIMBER), 0.13)
    corners = [*outline, outline[0]]
    for number, (a, b) in enumerate(itertools.pairwise(corners)):
        # Each wall from its left end to its right, as seen from outside.
        wall = Wall(s, a, b)
        long = wall.long
        wall.patch((0.0, long), (floor + 0.2, floor + 1.15), BARN_RED, 0.04)
        wall.block((0.0, long), (floor + 1.1, floor + 1.26), 0.1, BROWN)
        wall.block((0.0, long), (eaves - 0.42, eaves), 0.08, BROWN)
        for edge in ((0.0, 0.16), (long - 0.16, long)):
            wall.patch(edge, (floor + 1.2, eaves), BROWN, 0.06)
        low = floor + 1.3
        if number in (1, 2, 3):
            for share in (0.27, 0.73):
                window(wall, long * share, low, 0.92, 1.72, sash)
        elif number == 0:
            for at in (9.2, 10.4, 11.9, 13.1):
                window(wall, at, low, 0.92, 1.72, sash)
            door(wall, 7.4, floor, 1.15, 2.95, BARN_RED.toned(0.8), sash, 0.5)
            freight_door(wall, 2.9, floor + 0.05, 2.3, 2.7, BARN_RED, BROWN)
            window(wall, 5.5, low, 0.92, 1.72, sash)
        elif number == 4:
            for at in (1.4, 2.6, 5.0, 6.2, 11.6):
                window(wall, at, low, 0.92, 1.72, sash)
            door(wall, 8.6, floor, 1.15, 2.95, BARN_RED.toned(0.8), sash, 0.5)
        else:
            for at in (1.9, 4.7):
                window(wall, at, low, 0.92, 1.72, sash)
    _round_roof(s, (west, centre), middle, half, over, (eaves, top))
    for (u, v), angle in zip(ring, (45.0, 0.0, 0.0, -45.0), strict=True):
        turn = math.radians({45.0: 56.0, -45.0: -56.0}.get(angle, math.copysign(18.0, v - middle)))
        strut(s, (u, v), (math.cos(turn), math.sin(turn)), eaves - 0.1, 1.05, 1.5, BROWN)
    for u in (west + 0.1, -4.4, -0.2):
        for v, way in ((front, 1.0), (front - 2 * half, -1.0)):
            strut(s, (u, v), (0.0, way), eaves - 0.1, 1.0, 1.4, BROWN)
    for v in (front - 0.1, front - 2 * half + 0.1):
        strut(s, (west, v), (-1.0, 0.0), eaves - 0.1, 1.0, 1.4, BROWN)
    chimney(s, 2.5, middle, (top - 0.7, top + 1.9), (0.5, 0.5))
    _monitor(s, (-4.6, 0.2), middle, top)
    finial(s, west + half + 0.4, middle, top, 1.2)
    _round_end_life(s, floor)
    _garden(s, front)


def _round_roof(s: Scene, u: Flat, middle: float, half: float, over: float, z: Flat) -> None:
    """The depot's roof: hipped at its square end and running round the other in a half
    octagon, capped along every fold."""
    s.thing()
    (west, centre), (eaves, top) = u, z
    reach = half + over
    radius = reach / math.cos(math.radians(22.5))
    rim = [
        (
            centre + radius * math.cos(math.radians(a)),
            middle + radius * math.sin(math.radians(a)),
            eaves,
        )
        for a in (67.5, 22.5, -22.5, -67.5)
    ]
    peak, hip = (centre, middle, top), (west - over + reach, middle, top)
    near, far = (west - over, middle + reach, eaves), (west - over, middle - reach, eaves)
    sloping(s, [near, rim[0], peak, hip], WEATHERED_SHINGLES)
    sloping(s, [rim[3], far, hip, peak], WEATHERED_SHINGLES)
    sloping(s, [far, near, hip], WEATHERED_SHINGLES)
    for a, b in itertools.pairwise(rim):
        sloping(s, [a, b, peak], WEATHERED_SHINGLES)
    for a, b in itertools.pairwise([near, *rim, far, near]):
        nu, nv = b[1] - a[1], a[0] - b[0]
        low = [(a[0], a[1], eaves - 0.2), (b[0], b[1], eaves - 0.2)]
        s.face([*low, b, a], BROWN, (-nu, -nv, 0.0))
    cap = WEATHERED_SHINGLES.toned(0.8)
    ridge(s, hip, peak, cap)
    for corner, end in ((near, hip), (far, hip), *((p, peak) for p in rim)):
        ridge(s, corner, end, cap, 0.2)


def _monitor(s: Scene, u: Flat, middle: float, top: float) -> None:
    """The little gabled clerestory that lets light and smoke out along a depot's ridge."""
    s.thing()
    v = (middle - 0.85, middle + 0.85)
    s.box(u, v, (top - 0.9, top + 0.62), BEIGE)
    for wall in walls(s, u, v)[::2]:
        for k in range(3):
            at = wall.long * (k + 0.5) / 3
            wall.patch(
                (at - 0.5, at + 0.5),
                (top + 0.08, top + 0.5),
                Paint((236, 226, 198), Stuff.WINDOW, 3, 1),
                0.04,
            )
    gabled(
        s, u, v, (top + 0.62, top + 1.2), WEATHERED_SHINGLES, BEIGE, 0.35, 0.3, None, BROWN, 0.18
    )


def _round_end_life(s: Scene, floor: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(1.4, edge - 1.5, floor, 60):
        stationmaster(s)
    with s.placed(-7.6, edge - 2.4, floor, 172):
        trolley(s, 3)
    for k, (u, v) in enumerate(((-11.6, 3.9), (-12.6, 3.7), (-12.0, 3.0))):
        with s.placed(u, edge - v, floor, 7 * k):
            barrel(s) if k else crate(s, 1.1)
    with s.placed(5.6, edge - 4.2, floor):
        bench(s, 2.0, GREY_TIMBER)
    with s.placed(9.0, edge - 1.9, floor, 110):
        gentleman(s, 1)
    with s.placed(10.1, edge - 2.1, floor, 150):
        lady(s, 1)
    with s.placed(9.6, edge - 3.1, floor, 80):
        child(s, 1)
    for u in (-14.2, 14.4):
        with s.placed(u, edge - 0.95, floor):
            lantern(s, 3.4, BROWN)


def _garden(s: Scene, front: float) -> None:
    """The garden by a depot's round end: a bed of flowers round the board telling its name, a
    grey rail fence along it and a little tree in blossom."""
    rail_fence(s, (9.0, front - 0.25), (18.0, front - 0.25), paint=GREY_TIMBER)
    with s.placed(13.4, front - 3.4):
        flower_bed(s, 5.2, 1.7, (226, 150, 170))
        for u, size in ((-1.9, 0.9), (1.9, 1.0)):
            with s.placed(u, 0.0, 0.3):
                bush(s, size, (92, 128, 60), round(3 * u))
        with s.placed(0.0, 0.1, 0.2):
            name_board(s, MARKER, 2.7, 1.5, 0.7)
    with s.placed(-13.4, front - 6.0):
        tree(s, 7.0, 9, (150, 84, 74))
    with s.placed(-3.0, front - 10.8, 0.0, 4):
        dray(s, 2, lambda s: None)
    for u, v, size in ((-10.2, 1.6, 1.0), (-10.0, 5.6, 1.2)):
        with s.placed(u, front - v):
            bush(s, size, seed=round(2 * v))


# The freight depot.

WORN_WHITE = Paint((238, 236, 226), Stuff.CLAPBOARD, 0.26, 0.40)
WHITE_POST = Paint((232, 230, 220), Stuff.TIMBER)
GREY_SHINGLES = Paint((132, 130, 126), Stuff.SHINGLES)
WORN_DOOR = Paint((226, 224, 212), Stuff.BOARDS, 0.3)
SLABS = Platform(
    Paint((172, 166, 152), Stuff.CONCRETE, 2.6),
    Paint((186, 180, 166), Stuff.COPING),
    Paint((140, 134, 122), Stuff.ASHLAR),
    0.85,
    4.6,
    (-15.0, 18.5),
)


def freight_depot(s: Scene) -> None:
    """The white freight depot, the porch over its sliding door at the end along +u."""
    platform(s, SLABS)
    front, floor = SLABS.back, SLABS.high
    yard(s, (-17.0, 20.0), (front - 14.5, front + 1.0), Paint((170, 154, 122), Stuff.YARD, 5.5))
    u, v = (-9.0, 5.6), (front - 7.0, front)
    eaves, top = floor + 3.75, floor + 6.0
    s.box(u, v, (0.0, floor + 0.15), STONE.toned(0.9))
    s.box(u, v, (floor + 0.15, eaves), WORN_WHITE)
    sash = Sash(WHITE, (2, 2), WHITE_POST, 0.14, WHITE_POST)
    track, end, street, start = walls(s, u, v)
    for wall in (track, end, street, start):
        for edge in ((0.0, 0.22), (wall.long - 0.22, wall.long)):
            wall.patch(edge, (floor + 0.15, eaves), WHITE_POST, 0.05)
        wall.block((0.0, wall.long), (eaves - 0.26, eaves), 0.06, WHITE_POST)
    for at in (1.6, 4.2):
        window(track, at, floor + 1.25, 0.95, 1.7, sash)
    door(track, 6.6, floor, 1.1, 2.7, Paint((96, 88, 84), Stuff.BOARDS, 0.2), sash, 0.45)
    freight_door(track, 10.2, floor + 0.05, 2.6, 2.75, WORN_DOOR, WHITE_POST.toned(0.8))
    window(track, 13.3, floor + 1.25, 0.95, 1.7, sash)
    freight_door(end, 2.9, floor + 0.05, 2.9, 2.9, WORN_DOOR, WHITE_POST.toned(0.8))
    door(end, 5.9, floor, 1.0, 2.5, Paint((78, 76, 78), Stuff.BOARDS, 0.2), sash)
    freight_door(street, 5.0, floor + 0.05, 2.6, 2.75, WORN_DOOR, WHITE_POST.toned(0.8))
    for at in (9.4, 12.2):
        window(street, at, floor + 1.25, 0.95, 1.7, sash)
    for at in (1.9, 5.1):
        window(start, at, floor + 1.25, 0.95, 1.7, sash)
    s.thing()
    gabled(
        s,
        u,
        v,
        (eaves, top),
        GREY_SHINGLES,
        WORN_WHITE,
        1.0,
        0.6,
        GREY_SHINGLES.toned(0.8),
        WHITE_POST,
        0.28,
    )
    for wall in (track, street):
        for at in (0.3, 4.9, 9.7, 14.3):
            bracket(wall, at, eaves - 0.36, 0.84, 0.95, WHITE_POST)
    sign(start, 3.5, (eaves + 0.15, eaves + 0.65), 2.6, BLACK_LETTERS, 0.1)
    chimney(s, -4.6, front - 3.5, (top - 0.6, top + 1.5), (0.4, 0.4))
    _porch(s, 5.6, front, floor)
    _freight_life(s, floor, front)
    with s.placed(-14.6, front - 7.5):
        tree(s, 11.0, 12, (142, 164, 66))
    with s.placed(-2.0, front - 11.0, 0.0, 182):
        dray(s, 1, lambda s: sacks(s, 2, 1, 2))
    for k, (a, b, size) in enumerate(
        ((-10.6, 1.0, 1.1), (-10.4, 4.6, 0.9), (-7.4, 8.2, 1.0), (7.5, 8.0, 1.2))
    ):
        with s.placed(a, front - b):
            bush(s, size, (118, 138, 70), k)


def _porch(s: Scene, u: float, front: float, floor: float) -> None:
    """The open porch at a depot's end: a lower gabled roof on braced posts, sacks, casks and
    crates waiting under it."""
    s.thing()
    deep, half, middle = 4.6, 2.7, front - 3.2
    eaves, top = floor + 3.0, floor + 4.35
    with s.lying():
        s.box(
            (u, u + deep + 0.4), (middle - half - 0.3, front), (0.0, floor), SLABS.wall, SLABS.top
        )
    for v in (middle - half, middle + half):
        for a in (u + 0.2, u + deep - 0.1):
            s.box((a - 0.13, a + 0.13), (v - 0.13, v + 0.13), (floor, eaves), WHITE_POST)
        s.box((u, u + deep), (v - 0.11, v + 0.11), (eaves - 0.24, eaves), WHITE_POST)
        s.bar((u + deep - 0.1, v, eaves - 1.3), (u + deep - 1.3, v, eaves - 0.2), 0.13, WHITE_POST)
        way = 1.0 if v < middle else -1.0
        s.bar(
            (u + deep - 0.1, v, eaves - 1.3),
            (u + deep - 0.1, v + way * 1.2, eaves - 0.2),
            0.13,
            WHITE_POST,
        )
    s.box(
        (u + deep - 0.2, u + deep),
        (middle - half, middle + half),
        (eaves - 0.24, eaves),
        WHITE_POST,
    )
    s.bar((u + deep - 0.1, middle, eaves), (u + deep - 0.1, middle, top), 0.14, WHITE_POST)
    with s.placed(0.0, 0.0):
        roof = GREY_SHINGLES.toned(0.96)
        s.gable(
            (u, u + deep),
            (middle - half, middle + half),
            (eaves, top),
            roof,
            WORN_WHITE.toned(0.9),
            0.55,
            0.45,
        )
        ridge(s, (u, middle, top + 0.04), (u + deep + 0.45, middle, top + 0.04), roof.toned(0.8))
    with s.placed(u + 1.6, middle - 1.4, floor, 5):
        sacks(s, 2, 2, 2, 5)
    for k, (a, b) in enumerate(((3.6, -1.5), (3.8, -0.4), (3.0, 1.6))):
        with s.placed(u + a, middle + b, floor, 11 * k):
            barrel(s) if k < 2 else crate(s, 1.2)


def _freight_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(-2.2, edge - 1.6, floor, 70):
        stationmaster(s)
    with s.placed(3.6, edge - 2.2, floor, 6):
        trolley(s, 2)
    with s.placed(7.4, edge - 1.4, floor, 190):
        porter(s)
    for k, (u, v, size) in enumerate(((12.4, 3.7, 1.2), (13.7, 3.6, 1.0), (12.9, 2.7, 0.9))):
        with s.placed(u, edge - v, floor, 9 * k):
            crate(s, size, 1.0 - 0.08 * k)
    with s.placed(12.6, edge - 3.6, floor + 1.2, 14):
        crate(s, 0.8, 1.12)
    with s.placed(-12.3, edge - 3.6, floor):
        name_board(s, BLACK_LETTERS, 3.0)
    with s.placed(-7.4, edge - 4.1, floor):
        bench(s, 2.0)
    with s.placed(-7.9, edge - 2.9, floor, 70):
        gentleman(s, 2, True)
    for u in (-13.6, 16.4):
        with s.placed(u, edge - 0.95, floor):
            lantern(s, 3.3)
