"""The houses of a brewery, in metres as lit models (railroads.ui.pixel.art.lit_scene), after the
brick tower breweries of England, such as Harveys of Lewes: the louvred floor the beer cools on and
the lantern over it, the malt tower with its hoist, the engine house under its steep roof, the
cooper's shed and the terrace great kettles stand on over their fires.

Each is set by where it stands, from where to where along u, the front, and v, out from it."""

import itertools
from collections.abc import Sequence

from railroads.ui.pixel.art.brew_parts import (
    BLACK_TIMBER,
    EMBERS,
    FIRE,
    FLAGS,
    GILT,
    HOP_BOARD,
    HOP_GREEN,
    LEAD,
    LOUVRES,
    RED_BRICK,
    SASH,
    SLATES,
    STONE_TRIM,
    WHITE_BOARD,
    Side,
    brick_walls,
    flat_roof,
    gablet,
    hoist,
    louvred,
    slanted,
    tapered,
)
from railroads.ui.pixel.art.brew_yard import casks
from railroads.ui.pixel.art.harbour import Wall, barrel
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.oil_parts import BRASS
from railroads.ui.pixel.art.pit_parts import SOOT, railing
from railroads.ui.pixel.art.station_parts import (
    band,
    door,
    gabled,
    hipped,
    lay,
    opening,
    ridge,
    walls,
    window,
)
from railroads.ui.pixel.art.street_parts import lettered

BOARDED = Paint((122, 96, 70), Stuff.BOARDS, 0.26)


def cooling_floor(
    s: Scene, u: Flat, v: Flat, z: Flat, bays: tuple[int, int], inset: float = 0.75
) -> tuple[Flat, Flat]:
    """The floor the beer cools on, over a block `u` by `v`: white louvres leaning in all round, so
    many `bays` of them along its front and its side. Gives back the block it ends in."""
    within = (u[0] + inset, u[1] - inset), (v[0] + inset, v[1] - inset)
    grown = (u[0] - 0.3, u[1] + 0.3), (v[0] - 0.3, v[1] + 0.3)
    sides = tapered(s, grown, within, z, BLACK_TIMBER)
    for side, count in zip(sides, (*bays, *bays), strict=True):
        louvred(s, side, count)
    return within


def upper_storeys(
    s: Scene, u: Flat, v: Flat, z: Flat, rows: Sequence[float], bays: tuple[int, int]
) -> None:
    """The storeys of a brewery that rise over its hall, a block of brick `u` by `v` standing from
    `z[0]` to `z[1]` with a row of windows at each height of `rows`, so many `bays` along its front
    and its side, and over them a cooling floor, slates and a lantern."""
    low, eaves = z
    s.thing()
    s.box(u, v, (low, eaves), RED_BRICK)
    sides = walls(s, u, v)
    for row in rows:
        for wall in sides:
            wall.patch((0.0, wall.long), (row - 0.42, row - 0.16), STONE_TRIM, 0.03)
        for wall, count in zip(sides[:2], bays, strict=True):
            for k in range(count):
                window(wall, wall.long * (k + 0.5) / count, row, 1.25, 1.75, SASH)
    band(sides, (eaves - 0.32, eaves), 0.2, STONE_TRIM)
    along, deep = u[1] - u[0], v[1] - v[0]
    within = cooling_floor(s, u, v, (eaves, eaves + 1.6), (2 * bays[0], round(deep / 1.3)), 0.65)
    (a, b), (c, d) = within
    top_u, top_v = (a + 0.16 * along, b - 0.16 * along), (c + 0.22 * deep, d - 0.30 * deep)
    top = eaves + 1.6 + 0.26 * deep
    tapered(s, within, (top_u, top_v), (eaves + 1.6, top), SLATES)
    lantern(s, top_u, top_v, (top - 0.3, top + 1.15))


def lantern(s: Scene, u: Flat, v: Flat, z: Flat, rise: float = 1.1) -> None:
    """A louvred lantern on a roof under a little roof of its own."""
    _, top = z
    s.box(u, v, z, BLACK_TIMBER)
    for wall in (Wall(s, (u[0], v[1]), (u[1], v[1])), Wall(s, (u[1], v[1]), (u[1], v[0]))):
        count = max(1, round(wall.long))
        for k in range(count):
            a, b = wall.long * (k + 0.1) / count, wall.long * (k + 0.9) / count
            wall.patch((a, b), (top - 1.1, top - 0.15), LOUVRES, 0.05)
    hipped(s, u, v, (top, top + rise), SLATES, 0.45, LEAD, flare=0.35)


def malt_tower(s: Scene, u: Flat, v: Flat, high: float, lift: bool = True) -> None:
    """The tower over the malt loft: a floor of white boards between black timbers under a flat
    topped roof with its flag, and up its front the hoist over the loading door, or windows where
    what stands before it leaves no way to the hoist."""
    lows = [3.7 + 2.9 * k for k in range(int((high - 4.2) / 2.9))]
    front, end, _, _ = brick_walls(s, u, v, high, [low - 0.42 for low in lows[1::2]])
    for low in lows:
        window(end, end.long / 2, low, 1.1, 1.75, SASH)
    grow, top = 0.12, high + 1.5
    s.box((u[0] - grow, u[1] + grow), (v[0] - grow, v[1] + grow), (high, top), WHITE_BOARD)
    for wall in (
        Wall(s, (u[0] - grow, v[1] + grow), (u[1] + grow, v[1] + grow)),
        Wall(s, (u[1] + grow, v[1] + grow), (u[1] + grow, v[0] - grow)),
    ):
        for z0, z1 in ((high - 0.1, high + 0.14), (top - 0.16, top)):
            wall.patch((0.0, wall.long), (z0, z1), BLACK_TIMBER, 0.06)
        bays = max(3, round(wall.long / 0.75))
        for k in range(bays + 1):
            at = wall.long * k / bays
            post = max(0.0, at - 0.08), min(wall.long, at + 0.08)
            wall.patch(post, (high, top), BLACK_TIMBER, 0.06)
    flat_roof(s, u, v, (top, top + 1.7), 0.6, 0.95)
    middle = (u[0] + u[1]) / 2
    _flag(s, (middle, (v[0] + v[1]) / 2), (top + 1.7, top + 4.8), 1.7)
    if not lift:
        for low in lows:
            for at in (0.3, 0.7):
                window(front, front.long * at, low, 1.1, 1.75, SASH)
        return
    with s.placed(middle, v[1]):
        hoist(s, 1.9, 1.25, (4.4, high - 2.0), 2 * max(1, round((high - 6.4) / 2.4)))
        for side in (-0.85, 0.85):
            s.bar((side, 1.15, 0.0), (side, 1.15, 4.4), 0.16, BLACK_TIMBER)
        s.box((-1.5, 1.5), (0.0, 1.5), (3.5, 3.66), BLACK_TIMBER)
        rail = Wall(s, (-1.5, 1.5), (1.5, 1.5))
        rail.patch((0.0, 3.0), (3.66, 4.4), WHITE_BOARD, 0.0)
        for k in range(7):
            rail.patch((0.46 * k + 0.02, 0.46 * k + 0.1), (3.66, 4.4), BLACK_TIMBER, 0.02)
    door(front, front.long / 2, 0.0, 2.0, 2.9, HOP_GREEN, SASH, 0.0, 2)


def name_board(s: Scene, u: Flat, v: float, z: Flat, word: str = "BREWERY") -> None:
    """The brewery's name in gilt on a board of hop green between `u` along `v`."""
    s.box(u, (v - 0.14, v), z, HOP_BOARD)
    middle, high = (u[0] + u[1]) / 2, z[1] - z[0]
    wide = (u[1] - u[0]) / (1.28 * len(word) + 0.74)
    lettered(
        s, word, (middle, v, sum(z) / 2), (1, 0, 0), (0, 0, 1), (wide, 0.62 * high), GILT, 0.03
    )


def engine_house(s: Scene, u: Flat, v: Flat, eaves: float) -> None:
    """The house of the steam engine: one tall storey with windows in pairs under a steep hipped roof
    of slate, a gablet in each slope and a louvred lantern on top."""
    front, end, _, _ = sides = brick_walls(s, u, v, eaves)
    band(sides, (eaves - 0.3, eaves), 0.18, STONE_TRIM)
    for wall in (front, end):
        bays = max(1, round(wall.long / 3.2))
        for k in range(bays):
            at = wall.long * (k + 0.5) / bays
            if wall is front and k == bays // 2 and bays > 2:
                door(wall, at, 0.0, 1.9, 3.3, HOP_GREEN, SASH, 0.6, 2)
                continue
            for side in (-0.62, 0.62):
                window(wall, at + side, 1.0, 0.95, eaves - 2.1, SASH)
    (u0, u1), (v0, v1) = u, v
    deep = min(u1 - u0, v1 - v0)
    rise = 0.42 * deep + 0.6
    inset = 0.36 * deep
    flare = eaves + 0.25
    slanted(s, u, v, (eaves - 0.02, flare), 0.6, 0.1, SLATES)
    slanted(s, u, v, (flare, eaves + rise), 0.1, -inset, SLATES)
    share = 0.36
    out = v1 + 0.1 - (inset + 0.1) * share
    gablet(s, ((u0 + u1) / 2, out, flare + (eaves + rise - flare) * share), 1.9, 1.5, 1.8, 90)
    out = u1 + 0.1 - (inset + 0.1) * share
    gablet(s, (out, (v0 + v1) / 2, flare + (eaves + rise - flare) * share), 1.9, 1.5, 1.8, 0)
    top_u, top_v = (u0 + inset, u1 - inset), (v0 + inset, v1 - inset)
    stage = eaves + rise - 0.1
    lantern(s, top_u, top_v, (stage, stage + 1.3), 1.0)


def cooperage(s: Scene, u: Flat, v: Flat, eaves: float) -> None:
    """The cooper's shed, open to the yard between posts: a slate roof on weathered boards, casks
    waiting inside for their hoops and one over the fire."""
    (u0, u1), (v0, v1) = u, v
    s.thing()
    s.box((u0, u1), (v0, v0 + 0.2), (0.0, eaves), BOARDED)
    s.box((u0, u0 + 0.2), (v0, v1), (0.0, eaves), BOARDED)
    s.box((u1 - 0.2, u1), (v0, v1 - 2.2), (0.0, eaves), BOARDED)
    posts = max(2, round((u1 - u0) / 2.6))
    for k in range(posts + 1):
        at = u0 + 0.12 + (u1 - u0 - 0.24) * k / posts
        s.box((at - 0.12, at + 0.12), (v1 - 0.24, v1), (0.0, eaves), BLACK_TIMBER)
    s.box((u0, u1), (v1 - 0.24, v1), (eaves - 0.3, eaves), BLACK_TIMBER)
    gabled(s, u, v, (eaves, eaves + 1.9), SLATES, BOARDED, 0.45, 0.35, LEAD, BLACK_TIMBER, 0.2)
    with s.placed((u0 + u1) / 2, v0 + 1.2):
        casks(s, (max(2, int((u1 - u0 - 1.2) / 0.86)), 3))
    for k in range(3):
        with s.placed(u0 + 1.0 + 1.5 * k, v1 - 1.1):
            barrel(s, 1.05)
    with s.placed(u1 + 1.0, v1 - 0.4):
        barrel(s, 1.1)
        s.lathe([(0.9, 0.22), (1.25, 0.1), (1.5, 0.0)], EMBERS, sides=8)


def lean_to(s: Scene, u: Flat, v: Flat, z: Flat, foot: float) -> Side:
    """A roof of slates over a bay of a hall `u` by `v`, up from its front, `z[0]` high, to `z[1]` at
    its back, and the brick wall showing at its right over what stands `foot` high beside it. Gives
    back its slope, as tapered does."""
    (u0, u1), (v0, v1), (low, high) = u, v, z
    s.thing()
    end = [(u1, v1, foot), (u1, v0, foot), (u1, v0, high), (u1, v1, low)]
    s.face(end, RED_BRICK, (1, 0, 0), (0, -1, 0))
    drop = 0.45 * (high - low) / (v1 - v0)
    slope = (
        (u0 - 0.1, v1 + 0.45, low - drop),
        (u1 + 0.18, v1 + 0.45, low - drop),
        (u1 + 0.18, v0, high),
        (u0 - 0.1, v0, high),
    )
    s.thing()
    s.face(slope, SLATES, (0.0, high - low, v1 - v0))
    ridge(s, slope[1], slope[2], STONE_TRIM, 0.26)
    return slope


def great_tower(s: Scene, u: Flat, v: Flat, z: Flat) -> None:
    """The tower of the greatest brewery, rising out of the roofs of its brewhouse from `z[0]`: a
    storey of windows, the name over them, louvres all round and a flat topped roof with its flag."""
    low, high = z
    s.thing()
    s.box(u, v, (low, high), RED_BRICK)
    sides = walls(s, u, v)
    front, end = sides[:2]
    board = high - 2.5
    for wall, bays in ((front, 5), (end, 4)):
        for k in range(bays):
            window(wall, wall.long * (k + 0.5) / bays, board - 2.7, 1.2, 2.0, SASH)
    band(sides, (board - 0.35, board - 0.1), 0.18, STONE_TRIM)
    band(sides, (high - 0.3, high), 0.22, STONE_TRIM)
    name_board(s, (u[0] + 0.6, u[1] - 0.6), v[1] + 0.2, (board, high - 0.4))
    floor = slanted(s, u, v, (high, high + 2.0), 0.35, -0.6, BLACK_TIMBER)
    for side, count in zip(floor, (10, 8, 10, 8), strict=True):
        louvred(s, side, count)
    inner_u, inner_v = (u[0] + 0.6, u[1] - 0.6), (v[0] + 0.6, v[1] - 0.6)
    top = high + 2.0
    flat_roof(s, inner_u, inner_v, (top, top + 2.2), 0.7, 1.5)
    _flag(s, ((u[0] + u[1]) / 2, (v[0] + v[1]) / 2), (top + 2.2, top + 6.4), 2.4)


def _flag(s: Scene, at: Flat, z: Flat, long: float) -> None:
    """A gilt pennant on a white pole."""
    (u, v), (foot, top) = at, z
    s.bar((u, v, foot), (u, v, top), 0.1, WHITE_BOARD)
    tip = (u + long, v, top - 0.3 * long)
    s.face([(u + 0.05, v, top - 0.05), tip, (u + 0.05, v, top - 0.56 * long)], GILT)


def hearth(s: Scene, u: Flat, v: Flat, high: float, holes: Sequence[float]) -> None:
    """The terrace great kettles stand on over their fires: brick under a pale coping, an arched
    stoke hole glowing at each of `holes` along its front, and a rail of brass round its floor."""
    s.thing()
    s.box((u[0] - 0.1, u[1] + 0.1), (v[0], v[1] + 0.1), (0.0, 0.35), STONE_TRIM)
    s.box(u, v, (0.35, high - 0.25), RED_BRICK)
    s.box((u[0] - 0.15, u[1] + 0.15), (v[0], v[1] + 0.15), (high - 0.25, high), STONE_TRIM, FLAGS)
    front, end, _, _ = walls(s, u, v)
    for at in holes:
        along = at - u[0]
        for grow, colour, out in ((0.3, STONE_TRIM, 0.05), (0.0, SOOT, 0.07)):
            lay(front, opening(along, 0.35, 1.5, 1.65, 0.75, grow), colour, out)
        lay(front, opening(along, 0.42, 1.2, 1.4, 0.6), EMBERS, 0.09)
        lay(front, opening(along, 0.42, 0.84, 0.95, 0.42), FIRE, 0.11)
        for side in (-1.0, 1.0):
            leaf = along + side * 1.02
            front.patch((leaf - 0.22, leaf + 0.22), (0.45, 1.5), SOOT.toned(1.6), 0.1)
    between = [(a + b) / 2 - u[0] for a, b in itertools.pairwise(holes)]
    for along in (0.35, *between, front.long - 0.35):
        front.block((along - 0.35, along + 0.35), (0.35, high - 0.25), 0.14, RED_BRICK.toned(0.94))
    for along in (0.35, end.long / 2, end.long - 0.35):
        end.block((along - 0.35, along + 0.35), (0.35, high - 0.25), 0.14, RED_BRICK.toned(0.94))
    corners = [(u[0] + 0.1, v[1] - 0.1), (u[1] - 0.1, v[1] - 0.1), (u[1] - 0.1, v[0] + 0.4)]
    railing(s, corners, high, BRASS.paint, 2.0)


def stone_stair(s: Scene, long: float, wide: float, high: float, steps: int = 8) -> None:
    """A stair of stone along u from `high` up at u = 0 down to the ground `long` metres on."""
    s.thing()
    for k in range(steps):
        far, top = long * (k + 1) / steps, high * (steps - k) / (steps + 1)
        s.box((far - long / steps, far), (-wide / 2, wide / 2), (0.0, top), STONE_TRIM, FLAGS)
    for side in (-wide / 2, wide / 2):
        with s.thin():
            foot, head = (long, side, 1.0), (0.0, side, high + 0.95)
            s.bar(foot, head, 0.08, BRASS.paint)
            for k in range(4):
                at, up = long * k / 3, high * (1 - k / 3)
                s.bar((at, side, up), (at, side, up + 0.97), 0.07, BRASS.paint)
