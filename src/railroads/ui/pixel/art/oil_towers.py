"""The big oil refinery, built as a lit model in metres (railroads.ui.pixel.art.lit_scene): a
refinery of the 1930s, its limewashed halls under dark roofs and its long house of cooling water
after the Vacuum Oil Company's at Czechowice in Silesia, its row of black towers after the pipe
stills of Baton Rouge, each with its vapour pipe swinging over in an arc, in a frame painted white
like the one at Tulsa.

The crude is heated in a furnace of brick under a tall thin stack of black iron and parted in the
towers; the vapours run down the arcs into the cooling house, and what comes of them into a row of
drums, each banded in the colour of its oil. Tank lorries take it away under an arched canopy.

u runs along the front of the works and v out from it towards the viewer, from the middle of the
hex."""

import itertools
import math

from railroads.ui.pixel.art.harbour import IRON, Wall, person
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.oil_parts import (
    AMBER,
    BLACK,
    BLACK_PLATES,
    BROWN_OIL,
    CRUDE,
    SMOKE,
    STEAM,
    STRAW,
    Metal,
    Plume,
    Worn,
    barrel_stack,
    cone,
    guys,
    iron_stack,
    ladder,
    pipe,
    ring_rail,
    riveted_tank,
    spot,
    standing_barrel,
    tank_stair,
    turned,
    valve,
    written,
)
from railroads.ui.pixel.art.station_parts import Sash, gabled, lay, opening, walls, window

LIME = Paint((232, 224, 204), Stuff.PLASTER)
LIME_TRIM = Paint((244, 238, 222))
PLINTH = Paint((150, 96, 74), Stuff.BRICK)
FURNACE_BRICK = Paint((158, 84, 60), Stuff.BRICK)
TAR_ROOF = Paint((78, 80, 86), Stuff.SEAMED, 0.9)
WHITE_STEEL = Paint((226, 228, 226))
GRATING = Paint((120, 124, 126), Stuff.PLANKS, 0.25)
SILVER = Metal(Paint((176, 182, 188)), 0.7)
SILVER_PLATES = Metal(Paint((184, 188, 190), Stuff.PLATES, 0.0, 1.5), 0.5)
TANK_SIDE = Paint((196, 190, 176), Stuff.PLASTER)
TANK_RIB = Paint((150, 142, 130))
PALE_ROOF = Metal(Paint((206, 194, 166), Stuff.PLASTER), 0.0)
BLUE = Paint((52, 98, 168))
BLUE_DOOR = Paint((48, 90, 154), Stuff.BOARDS, 0.22)
STEEL_SASH = Sash(Paint((60, 70, 84)), (4, 5), sill=LIME_TRIM)
GLOW = Paint((216, 88, 26))
EMBER = Paint((252, 164, 62))
SOOT = Paint((36, 30, 30))
COLD_WATER = Paint((98, 126, 124), Stuff.POOL, 0.45)
AMBER_PIPE = Metal(Paint((214, 148, 58)), 0.5)
LAGGED = Metal(Paint((214, 214, 208)), 0.35)
CONCRETE = Paint((176, 170, 158), Stuff.PLASTER)
CANOPY = Paint((196, 194, 184))
LORRY_BLUE = Paint((44, 76, 122))
LORRY_AMBER = Paint((198, 132, 52))
SLATS = Paint((148, 122, 90), Stuff.PLANKS, 0.42)
SLAT_POST = Paint((112, 88, 64), Stuff.TIMBER)

EARTH = Paint((136, 112, 82), Stuff.EARTH)
CINDERS = Paint((104, 96, 88), Stuff.GRAVEL)
YARD = Paint((158, 146, 124), Stuff.GRAVEL)
STAIN = Paint((44, 35, 30), Stuff.ASPHALT)

# The towers: the middle of each along u, their line across v, how thick and how high they are.
TOWERS = ((-9.6, 27.0), (-1.6, 30.0), (6.4, 27.5), (14.4, 25.0))
TOWER_LINE, TOWER = -17.4, 1.85
BAY = 8.0
FRAME: Flat = (-20.6, -14.4)
LEVELS = (9.4, 16.4)
# The cooling house, its brick foot and how high its water stands.
COOLING_U: Flat = (-12.6, 17.6)
COOLING_V: Flat = (-10.4, -4.6)
COOLING_FOOT, COOLING_HIGH = 3.6, 8.6


def _frame(s: Scene) -> None:
    """The steel frame round the towers, painted white: posts, braces, two floors of grating with
    rails round them, and a stair in flights up its end."""
    s.thing()
    v0, v1 = FRAME
    posts = [TOWERS[0][0] - BAY / 2 + BAY * k for k in range(5)]
    for v in FRAME:
        for u in posts:
            s.box((u - 0.17, u + 0.17), (v - 0.17, v + 0.17), (0.0, LEVELS[1] + 0.1), WHITE_STEEL)
        for z in LEVELS:
            s.box((posts[0], posts[-1]), (v - 0.14, v + 0.14), (z - 0.4, z), WHITE_STEEL)
        with s.thin():
            for k, (a, b) in enumerate(itertools.pairwise(posts)):
                for low, high in ((2.0, LEVELS[0] - 0.4), (LEVELS[0], LEVELS[1] - 0.4)):
                    up = (low, high) if k % 2 else (high, low)
                    s.bar((a, v, up[0]), (b, v, up[1]), 0.17, WHITE_STEEL)
    for u in posts:
        for z in LEVELS:
            s.box((u - 0.12, u + 0.12), (v0, v1), (z - 0.35, z), WHITE_STEEL)
    for z in LEVELS:
        s.box((posts[0], posts[-1]), (v0, v1), (z, z + 0.1), GRATING)
        with s.thin():
            corners = [
                (posts[0], v1),
                (posts[-1], v1),
                (posts[-1], v0),
                (posts[0], v0),
                (posts[0], v1),
            ]
            for (a, b), (c, d) in itertools.pairwise(corners):
                for up in (0.6, 1.15):
                    s.bar((a, b, z + up), (c, d, z + up), 0.1, WHITE_STEEL)
                long = math.dist((a, b), (c, d))
                count = max(1, round(long / 2))
                for k in range(count):
                    p, q = a + (c - a) * k / count, b + (d - b) * k / count
                    s.bar((p, q, z), (p, q, z + 1.15), 0.1, WHITE_STEEL)
    _flights(s, posts[-1] + 0.2, (v1 - 0.4, v0 + 1.2), LEVELS)
    for u in posts[1:4]:
        for v, z, long in ((v1 - 1.1, LEVELS[0] + 1.15, 2.1), (v1 - 1.0, 2.4, 2.4)):
            pipe(s, [(u - long, v, z), (u + long, v, z)], 0.85, SILVER, sides=18)
            for end in (-0.62, 0.62):
                pipe(
                    s,
                    [(u + end * long - 0.07, v, z), (u + end * long + 0.07, v, z)],
                    0.93,
                    SILVER.toned(0.7),
                    sides=18,
                )
            s.box(
                (u - long * 0.7, u - long * 0.5), (v - 0.5, v + 0.5), (z - 1.15, z - 0.6), CONCRETE
            )
            s.box(
                (u + long * 0.5, u + long * 0.7), (v - 0.5, v + 0.5), (z - 1.15, z - 0.6), CONCRETE
            )
        with s.placed(u, v1 - 1.3, LEVELS[1] + 0.1):
            turned(s, [(0.2, 0.72), (2.4, 0.72), (2.85, 0.42)], SILVER, sides=18, cap=SILVER.paint)
        pipe(
            s,
            [
                (u, v1 - 1.3, LEVELS[1] + 2.8),
                (u, v1 - 1.3, LEVELS[1] + 4.0),
                (u + 1.9, TOWER_LINE, LEVELS[1] + 4.0),
            ],
            0.22,
            LAGGED,
            sides=10,
        )
    for z, r, metal in (
        (LEVELS[0] - 1.1, 0.34, LAGGED),
        (LEVELS[0] - 2.0, 0.26, AMBER_PIPE),
        (LEVELS[1] - 1.2, 0.30, BLACK),
    ):
        pipe(
            s,
            [(posts[0] - 0.6, v1 + 0.6, z), (posts[-1] - 1.0, v1 + 0.6, z)],
            r,
            metal,
            sides=12,
            flanges=(5.0, 13.0, 21.0, 29.0),
        )


def _flights(s: Scene, u: float, v: Flat, levels: tuple[float, ...]) -> None:
    """A steel stair against the end of a frame, a flight between every floor and half way, its
    treads along v."""
    a, b = v
    z = 0.0
    flip = False
    for level in levels:
        for half in (0.5, 1.0):
            before = 0.0 if level == levels[0] else levels[levels.index(level) - 1]
            top = before + (level - before) * half
            start, end = (b, a) if flip else (a, b)
            steps = max(4, round((top - z) / 0.42))
            for k in range(steps):
                at = start + (end - start) * (k + 0.5) / steps
                high = z + (top - z) * (k + 1) / steps
                s.box((u, u + 1.1), (at - 0.2, at + 0.2), (high - 0.1, high), GRATING)
            with s.thin():
                for side in (u, u + 1.1):
                    s.bar((side, start, z + 0.05), (side, end, top + 0.05), 0.18, WHITE_STEEL)
                    s.bar((side, start, z + 1.1), (side, end, top + 1.1), 0.1, WHITE_STEEL)
            s.box(
                (u, u + 1.1),
                (
                    min(end, end + (0.9 if end > start else -0.9)),
                    max(end, end + (0.9 if end > start else -0.9)),
                ),
                (top - 0.12, top),
                GRATING,
            )
            z, flip = top, not flip


def _tower(s: Scene, u: float, high: float) -> None:
    """One tower: a tall black column with a domed head, banded at its seams, ringed by galleries
    with white rails, and the thick pipe that leaves its head and swings over to the cooling
    house."""
    s.thing()
    with s.placed(u, TOWER_LINE):
        shape = [(0.0, TOWER + 0.35), (2.2, TOWER + 0.35), (2.4, TOWER), (high, TOWER)]
        turned(s, shape, BLACK, sides=28)
        head = [
            (high + 1.7 * math.sin(t), TOWER * math.cos(t))
            for t in (math.pi / 2 * k / 5 for k in range(6))
        ]
        turned(s, head, BLACK, sides=28)
        for k in range(1, 8):
            z = high * k / 8
            turned(s, [(z, TOWER + 0.06), (z + 0.18, TOWER + 0.06)], BLACK.toned(1.5), sides=28)
        for z in (high - 5.2, high - 0.5):
            s.lathe([(z - 0.12, TOWER + 1.15), (z, TOWER + 1.15)], GRATING, GRATING, sides=24)
            ring_rail(s, TOWER + 1.1, z, WHITE_STEEL, high=1.15)
        ladder(s, (TOWER + 0.25, 0.0), (LEVELS[1], high - 0.5), 0.0, WHITE_STEEL)
    v = TOWER_LINE
    over, down = high + 3.4, COOLING_V[0] + 1.6
    spots = [
        (u, v, high + 1.2),
        (u, v, over),
        (u, down, over),
        (u, down, 15.0),
        (u, down + 2.2, 11.6),
        (u, down + 2.2, COOLING_HIGH - 0.4),
    ]
    pipe(s, spots, 0.58, BLACK, bend=2.6, sides=16, flanges=(9.0, 17.0), ends=False)


def _cooling_house(s: Scene) -> None:
    """The long house of cooling water: a foot of brick with doors in it, on that a tank of iron
    sides stained with lime and rust between its ribs, open above over the coils."""
    s.thing()
    u, v = COOLING_U, COOLING_V
    s.box(u, v, (0.0, COOLING_FOOT), PLINTH)
    s.box(
        (u[0] - 0.25, u[1] + 0.25),
        (v[0] - 0.25, v[1] + 0.25),
        (COOLING_FOOT, COOLING_FOOT + 0.35),
        LIME_TRIM,
    )
    inner = 0.3
    top = COOLING_HIGH + 0.6
    for wall_u, wall_v in (
        (u, (v[1] - inner, v[1])),
        (u, (v[0], v[0] + inner)),
        ((u[0], u[0] + inner), v),
        ((u[1] - inner, u[1]), v),
    ):
        s.box(wall_u, wall_v, (COOLING_FOOT + 0.35, top), TANK_SIDE)
    s.face(
        [
            (u[0], v[0], COOLING_HIGH),
            (u[1], v[0], COOLING_HIGH),
            (u[1], v[1], COOLING_HIGH),
            (u[0], v[1], COOLING_HIGH),
        ],
        COLD_WATER,
        (0, 0, 1),
        (1, 0, 0),
    )
    front, end, _, _ = walls(s, u, v)
    for wall in (front, end):
        count = round(wall.long / 2.1)
        for k in range(count + 1):
            at = min(max(wall.long * k / count, 0.1), wall.long - 0.1)
            wall.block((at - 0.1, at + 0.1), (COOLING_FOOT + 0.35, top + 0.05), 0.22, TANK_RIB)
        wall.block((-0.05, wall.long + 0.05), (top - 0.12, top + 0.06), 0.26, TANK_RIB.toned(1.1))
    for k in range(6):
        at = front.long * (k + 0.5) / 6
        if k % 2:
            lay(front, opening(at, 0.0, 1.9, 2.7, 0.0, 0.14), LIME_TRIM, 0.04)
            lay(front, opening(at, 0.0, 1.9, 2.7), BLUE_DOOR, 0.07)
        else:
            window(front, at, 1.2, 2.4, 1.5, Sash(Paint((232, 228, 214)), (4, 2)))
    with s.thin():
        for k in range(9):
            at = u[0] + 1.6 + (u[1] - u[0] - 3.2) * k / 8
            s.bar(
                (at, v[0] + 0.5, COOLING_HIGH + 0.06),
                (at, v[1] - 0.5, COOLING_HIGH + 0.06),
                0.2,
                TANK_RIB,
            )


def _furnace(s: Scene) -> None:
    """The furnace the crude is heated in: brick held by posts of iron, fires glowing in its
    doors, the tall thin stack of black iron rising from its roof."""
    s.thing()
    u, v, high = (-25.0, -16.6), (-13.4, -5.4), 6.6
    s.box(u, v, (0.0, 0.5), CONCRETE)
    s.box(u, v, (0.5, high), FURNACE_BRICK, Paint((112, 92, 80), Stuff.BRICK))
    front, end, _, _ = walls(s, u, v)
    for wall, doors in ((front, 4), (end, 3)):
        for k in range(doors + 1):
            at = min(max(wall.long * k / doors, 0.15), wall.long - 0.15)
            wall.block((at - 0.13, at + 0.13), (0.3, high + 0.3), 0.28, IRON)
        for z in (2.6, high - 0.5):
            wall.block((0.0, wall.long), (z, z + 0.2), 0.16, IRON)
        for k in range(doors):
            at = wall.long * (k + 0.5) / doors
            lay(wall, opening(at, 0.8, 1.15, 1.3, 0.35), SOOT, 0.06)
            lay(wall, opening(at, 0.95, 0.85, 0.95, 0.3), GLOW, 0.09)
            lay(wall, opening(at, 1.0, 0.5, 0.6, 0.2), EMBER, 0.11)
            lay(wall, opening(at, 3.6, 0.9, 0.9, 0.0), IRON, 0.08)
    with s.placed(-21.4, -9.6, 0.0):
        s.box((-1.5, 1.5), (-1.5, 1.5), (high, high + 1.2), IRON)
        iron_stack(s, 39.0, 0.82, BLACK, 4, high + 1.0)
        turned(s, [(31.0, 0.78), (33.6, 0.76)], Metal(Paint((232, 230, 222)), 0.3), sides=14)
        guys(s, 29.0, 8.0, (30.0, 150.0, 270.0), 0.8)
        ladder(s, (0.95, 0.0), (high + 2.0, 36.4), 0.0, WHITE_STEEL)
        s.lathe([(36.3, 1.75), (36.45, 1.75)], GRATING, GRATING, sides=16)
        ring_rail(s, 1.7, 36.45, WHITE_STEEL)
    pipe(
        s,
        [(-16.8, -10.6, 4.6), (-14.0, -10.6, 4.6), (-14.0, -16.8, 4.6), (-11.0, -17.4, 4.6)],
        0.5,
        LAGGED,
        sides=14,
        flanges=(1.4, 5.0),
    )


def _hall(s: Scene) -> None:
    """The engine hall: limewashed walls between flat piers, tall arched windows, a gable to the
    yard with the works' blue door and its name, under a dark roof with a lantern along its
    ridge."""
    s.thing()
    u, v = (-24.4, -13.2), (-0.4, 14.8)
    eaves, ridge = 6.4, 10.2
    s.box(u, v, (0.0, 0.9), PLINTH)
    s.box(u, v, (0.9, eaves), LIME)
    front, end, _back, side = walls(s, u, v)
    for wall, bays in ((end, 5), (side, 5)):
        for k in range(bays + 1):
            at = min(max(wall.long * k / bays, 0.35), wall.long - 0.35)
            wall.block((at - 0.35, at + 0.35), (0.9, eaves), 0.18, LIME_TRIM)
        for k in range(bays):
            window(
                wall,
                wall.long * (k + 0.5) / bays,
                1.9,
                1.7,
                3.3,
                Sash(Paint((60, 70, 84)), (3, 5), sill=LIME_TRIM, rise=0.5),
            )
        wall.block((0.0, wall.long), (eaves - 0.5, eaves), 0.26, LIME_TRIM)
    for at in (0.35, front.long - 0.35):
        front.block((at - 0.35, at + 0.35), (0.9, eaves + 0.2), 0.18, LIME_TRIM)
    middle = front.long / 2
    lay(front, opening(middle, 0.0, 3.0, 4.1, 1.0, 0.24), LIME_TRIM, 0.05)
    lay(front, opening(middle, 0.0, 3.0, 4.1, 1.0), BLUE_DOOR, 0.08)
    for aside in (-3.6, 3.6):
        window(
            front,
            middle + aside,
            1.9,
            1.6,
            3.0,
            Sash(Paint((60, 70, 84)), (3, 5), sill=LIME_TRIM, rise=0.5),
        )
    half = (u[1] - u[0]) / 2
    mid = (u[0] + u[1]) / 2
    with s.placed(mid, 0.0, 0.0, 90):
        gabled(
            s, v, (-half, half), (eaves, ridge), TAR_ROOF, LIME, 0.55, 0.45, None, LIME_TRIM, 0.34
        )
        s.box(
            (v[0] + 2.4, v[1] - 2.4),
            (-1.25, 1.25),
            (ridge - 0.9, ridge + 0.7),
            Paint((206, 214, 216), Stuff.WINDOW, 10, 1),
        )
        gabled(
            s,
            (v[0] + 2.4, v[1] - 2.4),
            (-1.25, 1.25),
            (ridge + 0.7, ridge + 1.5),
            TAR_ROOF,
            LIME_TRIM,
            0.3,
            0.3,
        )
    board = Wall(s, (u[0] + 1.6, v[1] + 0.5), (u[1] - 1.6, v[1] + 0.5))
    board.block((0.0, board.long), (5.2, 6.5), 0.12, BLUE)
    written(board, "NAFTA", board.long / 2, 5.45, (0.82, 0.82), 0.55, LIME_TRIM, 0.14)


def _cooling_tower(s: Scene) -> None:
    """The cooling tower the water goes back to: a tall box of slats leaning in a little, held by
    posts and braces, open along its head where the steam comes off."""
    s.thing()
    with s.placed(22.6, -8.2):
        a, b, high = 3.0, 3.6, 10.4
        s.box((-a - 0.4, a + 0.4), (-b - 0.4, b + 0.4), (0.0, 0.9), CONCRETE)
        s.face(
            [(-a, -b, 0.92), (a, -b, 0.92), (a, b, 0.92), (-a, b, 0.92)],
            COLD_WATER,
            (0, 0, 1),
            (1, 0, 0),
        )
        lean = 0.5
        for low, top, shade in ((1.5, 5.4, 1.0), (5.5, high, 1.06)):
            i, j = (lean * z / high for z in (low, top))
            corners = [
                ((-a + i, b - i), (a - i, b - i), (a - j, b - j), (-a + j, b - j)),
                ((a - i, b - i), (a - i, -b + i), (a - j, -b + j), (a - j, b - j)),
            ]
            for (p, q, r, t), way in zip(corners, ((0, 1, 0.05), (1, 0, 0.05)), strict=True):
                s.face([(*p, low), (*q, low), (*r, top), (*t, top)], SLATS.toned(shade), way)
        for u, v in ((-a, b), (0.0, b), (a, b), (a, 0.0), (a, -b), (-a, -b)):
            s.bar(
                (u, v, 0.9), (u * (1 - lean / a), v * (1 - lean / b), high + 0.3), 0.26, SLAT_POST
            )
        for z in (5.45, high):
            i = lean * z / high
            s.box(
                (-a + i - 0.1, a - i + 0.1),
                (b - i - 0.1, b - i + 0.14),
                (z - 0.16, z + 0.16),
                SLAT_POST,
            )
            s.box(
                (a - i - 0.1, a - i + 0.14),
                (-b + i - 0.1, b - i + 0.1),
                (z - 0.16, z + 0.16),
                SLAT_POST,
            )
        s.face(
            [
                (-a + lean, -b + lean, high - 0.5),
                (a - lean, -b + lean, high - 0.5),
                (a - lean, b - lean, high - 0.5),
                (-a + lean, b - lean, high - 0.5),
            ],
            Paint((74, 66, 56)),
            (0, 0, 1),
        )
        pipe(
            s,
            [(-a - 1.0, 0.6, 0.6), (-a - 1.0, 0.6, high - 1.4), (-a + 1.4, 0.6, high - 1.4)],
            0.36,
            LAGGED,
            sides=12,
            flanges=(4.0,),
        )


def _crude_tank(s: Scene) -> None:
    """The crude tank: squat and black under a low pale dome, railed round its roof, a steel stair
    winding up it."""
    with s.placed(19.4, 6.0):
        r, high = 7.6, 7.8
        riveted_tank(s, r, high, BLACK_PLATES, PALE_ROOF, 1.9, sides=64, foot=CONCRETE)
        turned(s, [(high + 1.7, 0.7), (high + 2.6, 0.7)], BLACK, sides=12)
        cone(s, 1.05, (high + 2.6, high + 3.1), BLACK.toned(1.3), 12)
        ring_rail(s, r - 0.1, high + 0.15, WHITE_STEEL, high=1.0)
        tank_stair(s, r + 0.05, (0.2, high), (20.0, 100.0), GRATING, WHITE_STEEL)
        turned(s, [(5.1, r + 0.05), (5.9, r + 0.05)], Metal(BLUE, 0.25), sides=64)


def _drums(s: Scene) -> None:
    """The row of drums what comes out of the cooling house runs into: silver, each with a band in
    the colour of its oil, a gauge glass and a valve."""
    colours = (CRUDE, BROWN_OIL, (170, 92, 30), AMBER, STRAW)
    for k, colour in enumerate(colours):
        u = -9.6 + 4.3 * k
        with s.placed(u, 0.4):
            turned(s, [(0.0, 1.75), (0.3, 1.75)], Metal(CONCRETE, 0.0), sides=24, cap=CONCRETE)
            turned(s, [(0.3, 1.55), (5.0, 1.55)], SILVER, sides=28)
            turned(s, [(2.1, 1.6), (3.5, 1.6)], Metal(Paint(colour), 0.35), sides=28)
            cone(s, 1.65, (5.0, 5.75), Metal(Paint((168, 172, 176)), 0.0), 28)
            turned(s, [(5.6, 0.2), (6.2, 0.2)], BLACK, sides=8)
        pipe(
            s,
            [
                (u, COOLING_V[1] - 0.2, 4.6),
                (u, COOLING_V[1] + 1.6, 4.6),
                (u, 0.4, 6.3),
                (u, 0.4, 5.6),
            ],
            0.2,
            BLACK if k < 2 else AMBER_PIPE,
            bend=0.8,
            sides=10,
        )
        valve(s, (u + 0.9, 2.5, 0.8), 0.2, 0.36)
    pipe(
        s,
        [(-11.6, 2.5, 0.8), (9.4, 2.5, 0.8), (9.4, 11.2, 0.8), (9.4, 11.2, 4.6), (1.4, 11.2, 4.9)],
        0.24,
        AMBER_PIPE,
        sides=12,
        flanges=(4.0, 12.0, 20.0, 26.0),
    )


def lorry(s: Scene, tank: Paint, cab: Paint) -> None:
    """A tank lorry of the 1930s, its bonnet towards u: a long oval tank in three parts behind an
    upright cab, round wings over its wheels."""
    with s.placed(scale=1.15):
        dark = Paint((46, 46, 50))
        s.box((-4.2, 3.0), (-0.5, 0.5), (0.62, 0.86), dark)
        for at in (-2.9, 2.1):
            for side in (-0.92, 0.92):
                with s.placed(at, side, 0.55, roll=-90):
                    s.lathe(
                        [(-0.16, 0.55), (0.16, 0.55)],
                        Paint((38, 36, 38)),
                        Paint((58, 54, 54)),
                        sides=14,
                    )
                    s.lathe(
                        [(0.16, 0.26), (0.19, 0.26)],
                        Paint((196, 60, 46)),
                        Paint((196, 60, 46)),
                        sides=10,
                    )
        ring = [(math.cos(2 * math.pi * k / 20), math.sin(2 * math.pi * k / 20)) for k in range(21)]
        sections = [
            [(at, 1.02 * wide * c, 1.72 + 0.74 * wide * n) for c, n in ring]
            for at, wide in ((-4.4, 0.72), (-4.25, 0.94), (-4.0, 1.0), (0.35, 1.0), (0.55, 0.92))
        ]
        s.skin(sections, tank, (0.0, 1.72))
        s.face(
            [(u - 0.01, v, z) for u, v, z in sections[0][:-1]],
            tank.toned(0.86),
            (-1, 0, 0),
            (0, 1, 0),
        )
        for at in (-2.9, -1.4):
            band = [[(at + d, 1.05 * c, 1.72 + 0.77 * n) for c, n in ring] for d in (-0.06, 0.06)]
            s.skin(band, Paint((232, 230, 220)), (0.0, 1.72))
        for at in (-3.4, -2.1, -0.6):
            s.lathe([(2.4, 0.26), (2.62, 0.26)], dark, dark, at=(at, 0.0), sides=10)
        s.box((0.75, 2.05), (-0.95, 0.95), (0.8, 1.5), cab)
        s.box((0.75, 1.85), (-0.9, 0.9), (1.5, 2.3), Paint((206, 222, 230), Stuff.WINDOW, 1, 1))
        s.box((0.65, 2.0), (-1.0, 1.0), (2.3, 2.44), cab.toned(1.05))
        s.box((2.05, 3.45), (-0.5, 0.5), (0.8, 1.55), cab, cab.toned(1.12))
        s.box((3.45, 3.53), (-0.48, 0.48), (0.82, 1.55), Paint((196, 200, 204)))
        for side in (-0.95, 0.95):
            s.box((1.4, 2.9), (side - 0.22, side + 0.22), (1.06, 1.2), cab.toned(0.8))
            s.lathe(
                [(1.2, 0.15), (1.46, 0.15)], Paint((240, 226, 170)), at=(3.3, side * 0.72), sides=8
            )


def _canopy(s: Scene) -> None:
    """The filling stand: an arched canopy on white posts with swinging arms under it, and two
    lorries being filled."""
    u0, u1, v0, v1 = -8.8, 6.6, 9.4, 15.0
    for u in (u0 + 0.6, (u0 + u1) / 2, u1 - 0.6):
        for v in (v0 + 0.4,):
            s.box((u - 0.16, u + 0.16), (v - 0.16, v + 0.16), (0.0, 5.2), WHITE_STEEL)
    s.thing()
    steps = 8
    arch = [
        (v0 + (v1 - v0) * k / steps, 5.2 + 1.2 * math.sin(math.pi * k / steps))
        for k in range(steps + 1)
    ]
    for (a, za), (b, zb) in itertools.pairwise(arch):
        rise, run = zb - za, b - a
        s.face([(u0, a, za), (u1, a, za), (u1, b, zb), (u0, b, zb)], CANOPY, (0, -rise, run))
        with s.thin():
            for k in range(1, 8):
                at = u0 + (u1 - u0) * k / 8
                s.bar((at, a, za + 0.04), (at, b, zb + 0.04), 0.12, CANOPY.toned(0.84))
    for u, way in ((u0, -1.0), (u1, 1.0)):
        s.face([(u, a, z) for a, z in arch], BLUE, (way, 0, 0))
    s.box((u0, u1), (v1 - 0.12, v1 + 0.12), (4.95, 5.3), BLUE)
    s.box((u0, u1), (v0 - 0.12, v0 + 0.12), (4.95, 5.3), BLUE)


def _yard(s: Scene) -> None:
    """The lorries, the drums and barrels waiting for them, and the people of the works."""
    with s.placed(-3.4, 13.2, 0.04, 0):
        lorry(s, LORRY_AMBER, LORRY_BLUE)
    with s.placed(2.4, 20.4, 0.04, 0):
        lorry(s, LORRY_AMBER, LORRY_BLUE)
    with s.placed(-8.6, 21.6, 0.04, 62):
        lorry(s, Paint((190, 192, 190)), LORRY_BLUE)
    with s.placed(12.6, 20.6, 0.02, 90):
        barrel_stack(s, 6, 3, 2)
    for u, v in ((8.6, 23.4), (9.5, 24.2), (8.5, 24.8), (17.0, 17.0), (17.8, 16.2)):
        with s.placed(u, v, 0.02):
            standing_barrel(s)
    for u, v, turn, look in (
        (3.4, 16.6, 200, 0),
        (-11.4, 15.6, 20, 1),
        (7.4, 17.8, 120, 3),
        (-2.0, 23.4, 260, 2),
        (11.4, 5.4, 60, 4),
        (-11.6, 3.8, 90, 1),
        (13.6, 24.4, 220, 0),
    ):
        with s.placed(u, v, 0.04, turn):
            person(s, look)


def towers(s: Scene) -> None:
    """The big refinery."""
    _furnace(s)
    _frame(s)
    for u, high in TOWERS:
        _tower(s, u, high)
    _cooling_house(s)
    _hall(s)
    _drums(s)
    _cooling_tower(s)
    _crude_tank(s)
    _canopy(s)
    _yard(s)


PLUMES = (
    Plume((-21.4, -9.6, 39.2), SMOKE, 9.5, 4.8, (0.7, 2.8), 0.92),
    Plume((21.6, -8.8, 10.6), STEAM, 1.9, 4.6, (1.5, 2.1), 0.6),
    Plume((22.8, -7.4, 10.4), STEAM, 1.0, 3.2, (1.2, 1.7), 0.45),
)

GROUND = (
    Worn(
        EARTH,
        (
            (-12.4, 18.6, 14.0, 20.0, 7.0),
            (-10.0, 3.0, 12.0, 3.0, 5.0),
            (-12.0, -18.0, 16.0, -17.0, 5.5),
            (-21.0, -8.0, -19.0, 6.0, 8.5),
            spot(19.4, 6.0, 9.4),
            spot(22.6, -8.2, 5.8),
        ),
        1.8,
    ),
    Worn(
        CINDERS,
        ((-12.0, -2.0, 16.0, -2.0, 4.0), (-14.0, -16.6, 17.0, -16.6, 4.0), spot(-20.8, -9.4, 6.0)),
        1.4,
    ),
    Worn(
        YARD,
        (
            (-9.0, 13.6, 8.0, 13.6, 2.8),
            (-11.0, 20.0, 9.0, 20.6, 2.8),
            (-6.0, 21.0, -1.0, 28.6, 2.2),
            (8.0, 14.0, 10.0, 20.0, 2.4),
        ),
        1.0,
        0.94,
    ),
    Worn(
        STAIN,
        (
            spot(-3.0, 12.6, 1.2),
            spot(4.6, 20.4, 1.0),
            spot(12.0, 2.8, 1.3),
            spot(-11.0, 3.4, 1.2),
            spot(10.2, 10.6, 1.4),
        ),
        0.8,
        0.7,
    ),
)
