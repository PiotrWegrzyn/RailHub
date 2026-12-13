"""A colliery of the Pennsylvania anthracite field, built as a lit model in metres
(railroads.ui.pixel.art.lit_scene) after one near Scranton photographed in 1905: the breaker, a
giant of weathered boards where the coal is carried up to the top of a tower and falls through
crushers and screens down aisle under aisle, rows of small white windows under each of their long
slanting roofs, to the pockets wagons are filled from; the timber headframe over the shaft with its
raking legs and two wheels; and the hoist house with its boilers' iron stacks.

u runs along the front of the pit and v out from it towards the viewer, from the middle of its half
of the hex."""

import itertools
from functools import partial

from railroads.ui.pixel.art.carts import coal_cart
from railroads.ui.pixel.art.harbour import Wall, logs
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.oil_parts import SMOKE, STEAM, Plume, Worn, iron_stack
from railroads.ui.pixel.art.pit_parts import (
    BLACK_DUST,
    DUST,
    EARTH,
    banked,
    legs,
    open_wagon,
    pitmen,
    railing,
    rails_end,
    ropes,
    siding,
    spout,
    stop_block,
    wheels,
)
from railroads.ui.pixel.art.station_parts import Sash, door, gabled, lay, opening, walls, window

BOARDS = Paint((160, 140, 118), Stuff.BOARDS, 0.3)
OLD_BOARDS = Paint((138, 122, 106), Stuff.BOARDS, 0.3)
TIN = Paint((158, 118, 94), Stuff.RIBBED, 0.5)
OLD_TIN = Paint((140, 114, 98), Stuff.RIBBED, 0.5)
TIMBER = Paint((146, 122, 96), Stuff.TIMBER)
DARK_TIMBER = Paint((92, 78, 66), Stuff.TIMBER)
TRIM = Paint((170, 154, 134), Stuff.TIMBER)
WHITE = Paint((232, 228, 216))
DECK = Paint((140, 122, 100), Stuff.PLANKS, 0.42)
SHADE = Paint((32, 29, 28))
GREEN_DOOR = Paint((76, 112, 80), Stuff.BOARDS, 0.24)
IRON = Paint((58, 56, 60))

PANES = Sash(WHITE, (2, 3), casing=WHITE, casing_wide=0.1)

# The shaft, and, in metres from it, the hoist house and the feet of the raking legs: nearer where
# the pit stands beside track, with less room.
SHAFT: Flat = (-8.4, -4.0)
HOUSE_LONG, HOUSE_DEEP, HOUSE_EAVES, HOUSE_RIDGE = 7.4, 7.2, 5.4, 8.0
OFF, OFF_STANDING = 6.6, 5.6
TOP, WHEELS_HIGH, WHEEL, APART = 15.2, 17.8, 2.4, 0.85
# The breaker: its tower, and its aisles, each from where to where across v and how high it stands at
# the lower end of its slanting roof and at the tower.
LOW_END, TOWER_U = -3.4, (8.6, 15.4)
TOWER_V, TOWER_EAVES, TOWER_RIDGE = (-7.4, 1.0), 20.4, 22.8
AISLES: tuple[tuple[Flat, Flat], ...] = (
    ((-8.6, -4.6), (9.6, 18.2)),
    ((-4.6, -0.4), (7.8, 15.4)),
    ((-0.4, 3.8), (5.4, 11.8)),
)
TRACK, FAR_TRACK = 6.1, 10.2
# How far it is moved on its half of the hex so that its whole yard lies inside it, along u and out:
# lying, and standing beside track.
MOVED: dict[bool, Flat] = {False: (1.5, 0.0), True: (0.0, -0.6)}


def _height(aisle: int, u: float) -> float:
    low, high = AISLES[aisle][1]
    return low + (high - low) * (u - LOW_END) / (TOWER_U[0] - LOW_END)


def _aisle(s: Scene, number: int) -> None:
    """One aisle of the breaker, boarded all round under a roof slanting down from the tower."""
    (v0, v1), (low, high) = AISLES[number]
    u0, u1 = LOW_END, TOWER_U[0]
    paint = (OLD_BOARDS, BOARDS, BOARDS.toned(1.05))[number]
    foot = 0.0 if number < 2 else 3.4
    s.thing()
    s.face([(u0, v1, foot), (u1, v1, foot), (u1, v1, high), (u0, v1, low)], paint, (0, 1, 0))
    s.face([(u0, v0, 0), (u1, v0, 0), (u1, v0, high), (u0, v0, low)], paint, (0, -1, 0))
    s.face([(u0, v0, foot), (u0, v1, foot), (u0, v1, low), (u0, v0, low)], paint, (-1, 0, 0))
    s.face([(u1, v1, foot), (u1, v0, foot), (u1, v0, high), (u1, v1, high)], paint, (1, 0, 0))
    fall = (high - low) / (u1 - u0)
    over, thick = 0.4, 0.2
    a, b = u0 - over, u1
    near, far = v1 + over, v0 - 0.1
    za, zb = low - over * fall + 0.1, high + 0.1
    top = [(a, far, za), (b, far, zb), (b, near, zb), (a, near, za)]
    s.face(top, TIN if number % 2 else OLD_TIN, (-fall, 0, 1), (0, 1, 0))
    s.face(
        [(a, near, za - thick), (b, near, zb - thick), (b, near, zb), (a, near, za)],
        TRIM,
        (0, 1, 0),
    )
    s.face(
        [(a, far, za - thick), (a, near, za - thick), (a, near, za), (a, far, za)], TRIM, (-1, 0, 0)
    )
    wall = Wall(s, (u0, v1), (u1, v1))
    count = 6
    for k in range(count):
        at = wall.long * (k + 0.62) / count
        head = _height(number, u0 + at)
        below = _height(number + 1, u0 + at) + 0.1 if number < 2 else foot
        if head - below < 2.0:
            continue
        window(wall, at, head - 1.75, 1.15, 1.1, PANES)
    if number == 2:
        for k in (3, 4, 5):
            window(wall, wall.long * (k + 0.5) / count, 5.0, 1.2, 1.4, PANES)
    end = Wall(s, (u0, v0), (u0, v1))
    window(end, end.long / 2, low - 2.2, 1.2, 1.2, PANES)


def _tower(s: Scene) -> None:
    """The breaker's tower, the coal carried up to its top, with a lantern of windows along its roof
    and two small boxes hung out over its side."""
    (u0, u1), (v0, v1) = TOWER_U, TOWER_V
    s.thing()
    s.box(TOWER_U, TOWER_V, (0.0, TOWER_EAVES), BOARDS)
    front, end, _, left = walls(s, TOWER_U, TOWER_V)
    for wall in (front, end):
        for at in (0.13, wall.long - 0.13):
            wall.patch((at - 0.13, at + 0.13), (0.0, TOWER_EAVES), TRIM, 0.05)
        wall.block((0.0, wall.long), (16.4, 16.62), 0.12, TRIM)
    for at in (0.2, 0.5, 0.8):
        window(front, front.long * at, 17.4, 1.2, 1.8, PANES)
    for at in (0.3, 0.7):
        window(front, front.long * at, 13.4, 1.2, 1.8, PANES)
    for z in (4.4, 8.6, 13.4):
        window(end, end.long * 0.17, z, 1.2, 1.8, PANES)
    for at in (0.14, 0.38, 0.62, 0.86):
        window(end, end.long * at, 17.4, 1.2, 1.8, PANES)
    for at in (0.3, 0.7):
        window(left, left.long * at, TOWER_EAVES - 1.75, 1.2, 1.2, PANES)
    size = TOWER_U, TOWER_V, (TOWER_EAVES, TOWER_RIDGE)
    with s.placed((u0 + u1) / 2, (v0 + v1) / 2, 0.0, 90):
        half_u, half_v = (v1 - v0) / 2, (u1 - u0) / 2
        size = (-half_u, half_u), (-half_v, half_v), (TOWER_EAVES, TOWER_RIDGE)
        gabled(s, *size, TIN, BOARDS, 0.45, 0.35, TRIM, TRIM, 0.26)
    for at, low, high in ((0.62, 11.6, 14.3), (0.62, 5.4, 8.0)):
        middle = end.long * at
        end.block((middle - 1.1, middle + 1.1), (low, high), 1.5, OLD_BOARDS)
        with s.placed(u1 + 0.75, v1 - middle, 0.0):
            s.face(
                [
                    (-0.8, -1.3, high + 0.5),
                    (-0.8, 1.3, high + 0.5),
                    (1.0, 1.3, high),
                    (1.0, -1.3, high),
                ],
                OLD_TIN,
                (0.28, 0, 1),
                (0, 1, 0),
            )
            for side in (-0.9, 0.9):
                s.bar((-0.7, side, low - 1.3), (0.6, side, low), 0.16, DARK_TIMBER)
            box = Wall(s, (0.75, 1.1), (0.75, -1.1))
            window(box, 1.1, low + 0.9, 1.0, 1.1, PANES)


def _pockets(s: Scene) -> None:
    """The pockets at the breaker's foot, a lean-to on legs over the siding, its spouts down to the
    wagons."""
    u0, u1, v0, v1, low = LOW_END + 2.0, TOWER_U[0] + 5.4, 3.8, 5.0, 4.2
    us = [u0 + 0.2 + (u1 - u0 - 0.4) * k / 4 for k in range(5)]
    legs(s, us, [v1 - 0.2], low, DARK_TIMBER, 0.32)
    s.thing()
    s.box((u0, u1), (v0, v1), (low, 6.3), OLD_BOARDS)
    over = [
        (u0 - 0.3, v0, 7.3),
        (u1 + 0.3, v0, 7.3),
        (u1 + 0.3, v1 + 0.5, 6.1),
        (u0 - 0.3, v1 + 0.5, 6.1),
    ]
    s.face(over, TIN.toned(1.05), (0, 1, 1), (1, 0, 0))
    for k in range(4):
        spout(s, (us[k] + us[k + 1]) / 2, (v1 + 0.02, 5.9), (low + 0.9, 3.45), 1.5, IRON)


def _hoist_house(s: Scene, off: float) -> None:
    """The house of the hoisting engine, its gable `off` metres from the shaft: boards under tin, a
    wide door and white windows, the slots for its ropes in the gable."""
    u, v = (-off - HOUSE_LONG, -off), (-HOUSE_DEEP / 2, HOUSE_DEEP / 2)
    s.thing()
    s.box(u, v, (0.0, 0.5), Paint((160, 148, 130), Stuff.RUBBLE))
    s.box(u, v, (0.5, HOUSE_EAVES), BOARDS.toned(1.08))
    sides = walls(s, u, v)
    front, gable, _, far = sides
    for wall in sides:
        for at in (0.13, wall.long - 0.13):
            wall.patch((at - 0.13, at + 0.13), (0.5, HOUSE_EAVES), TRIM, 0.05)
    for wall in (front, far):
        door(wall, wall.long * 0.34, 0.5, 2.0, 2.9, GREEN_DOOR, Sash(TRIM), leaves=2)
        for at in (0.62, 0.84):
            window(wall, wall.long * at, 1.7, 1.15, 1.9, PANES)
    size = u, v, (HOUSE_EAVES, HOUSE_RIDGE)
    gabled(s, *size, TIN, BOARDS.toned(1.08), 0.45, 0.35, TRIM, TRIM, 0.24)
    for side in (-APART, APART):
        slot = gable.long / 2 + side
        lay(gable, opening(slot, HOUSE_EAVES - 0.2, 0.6, 1.3, 0.0, 0.12), TRIM, 0.05)
        lay(gable, opening(slot, HOUSE_EAVES - 0.2, 0.6, 1.3), SHADE, 0.08)


def _headframe(s: Scene, rake: float) -> None:
    """The headframe: four splayed legs of heavy timber braced in crosses, two long raking legs down
    to the ground `rake` metres off on the side the ropes pull, and two wheels on its top."""

    def leg(du: float, dv: float, z: float) -> Vec:
        share = z / TOP
        return du * (3.3 - 1.4 * share), dv * (3.1 - 1.2 * share), z

    levels = (0.4, 5.4, 10.4, TOP - 0.2)
    near, far = TIMBER.toned(1.12), TIMBER.toned(0.8)
    for a, b, tone in (
        ((-1, -1), (1, -1), far),
        ((-1, -1), (-1, 1), far),
        ((-1, 1), (1, 1), near),
        ((1, -1), (1, 1), near),
    ):
        for low, high in itertools.pairwise(levels):
            s.bar(leg(*a, high), leg(*b, high), 0.3, tone)
            s.bar(leg(*a, low), leg(*b, high), 0.22, tone.toned(0.95))
            s.bar(leg(*b, low), leg(*a, high), 0.22, tone.toned(0.95))
    for du in (-1, 1):
        for dv in (-1, 1):
            s.bar(leg(du, dv, 0.0), leg(du, dv, TOP), 0.46, near if dv > 0 else far)
    for side in (-1.0, 1.0):
        tone = near if side > 0 else far
        s.bar((-1.9, side * 1.9, TOP - 0.1), (-rake, side * 2.3, 0.2), 0.46, tone)
    for share in (0.25, 0.5, 0.75):
        u, z = -1.9 + (1.9 - rake) * share, TOP - 0.1 + (0.3 - TOP) * share
        s.bar((u, -2.0, z), (u, 2.0, z), 0.26, TIMBER)
    floor = TOP + 0.18
    s.thing()
    s.box((-3.1, 3.1), (-2.9, 2.9), (TOP, floor), DECK, TIMBER)
    edge = [(-3.0, -2.8), (-3.0, 2.8), (3.0, 2.8), (3.0, -2.8), (-3.0, -2.8)]
    railing(s, edge, floor, TRIM)
    wheels(s, floor, WHEELS_HIGH, WHEEL, APART, near)


def _winding(s: Scene, off: float) -> None:
    """The ropes, from the hoist house over the wheels and down the shaft."""
    start = -off - 0.1, HOUSE_EAVES + 0.5
    ropes(s, start, WHEELS_HIGH, WHEEL, APART, (1.2, 5.4), 132)


def _landing(s: Scene) -> None:
    """The shed over the shaft's mouth, where the cars are run off the cage, and the covered way they
    are hauled up to the breaker."""
    u, v, low, eaves = (-2.2, 2.6), (-2.4, 2.4), 2.6, 4.9
    s.box(u, v, (0.0, eaves), OLD_BOARDS.toned(0.94))
    gabled(
        s, u, v, (eaves, eaves + 1.4), OLD_TIN, OLD_BOARDS.toned(0.94), 0.35, 0.25, TRIM, TRIM, 0.2
    )
    end = LOW_END - SHAFT[0]
    half = 1.35
    for side, normal in ((-half, -1.0), (half, 1.0)):
        corners = [(u[1], side, low), (end + 0.3, side, low + 2.4), (end + 0.3, side, low + 4.8)]
        s.face([*corners, (u[1], side, low + 2.4)], BOARDS, (0, normal, 0))
    top = [(u[1], half + 0.25, low + 2.5), (end + 0.3, half + 0.25, low + 4.9)]
    s.face(
        [*top, (end + 0.3, -half - 0.25, low + 4.9), (u[1], -half - 0.25, low + 2.5)],
        TIN,
        (-0.6, 0, 1),
        (0, 1, 0),
    )


def _stacks(s: Scene, spots: tuple[Flat, ...]) -> None:
    for at in spots:
        with s.placed(*at):
            s.box((-0.8, 0.8), (-0.8, 0.8), (0.0, 1.4), Paint((150, 86, 66), Stuff.BRICK))
            iron_stack(s, STACK_HIGH, 0.42, bands=3, foot=1.4)


STACK_HIGH = 14.0


def _wagons(s: Scene, standing: bool) -> None:
    """Wagons under the pockets and loaded ones on the farther siding."""
    start = -4.4 if standing else -13.6
    end = partial(rails_end, standing=standing, moved=MOVED[standing])
    siding(s, (start + 0.4, end(TRACK)), TRACK)
    stop_block(s, start, TRACK)
    for k, u in enumerate((10.6, 3.8) if standing else (10.6, 3.8, -3.0, -9.8)):
        with s.placed(u, TRACK, 0.14):
            open_wagon(s, (0.3, 0.55, 0.5, 0.55)[k], k + 1)
    if standing:
        return
    siding(s, (-2.6, end(FAR_TRACK)), FAR_TRACK)
    stop_block(s, -3.0, FAR_TRACK)
    with s.placed(1.8, FAR_TRACK, 0.14):
        open_wagon(s, 0.5, 0)


def _life(s: Scene, standing: bool) -> None:
    """The people of the pit, its timber and the coal sold by the cart load."""
    people = [(15.2, 7.9, 200, ""), (7.2, 8.0, 60, "")]
    if not standing:
        people += [(-12.4, 9.0, 190, "shovel"), (-17.0, 1.8, 80, "")]
        s.box((-18.8, -12.4), (6.6, 6.85), (0.0, 1.6), DARK_TIMBER)
        banked(s, (-18.4, -12.6), (6.85, 10.2), 1.5, seed=12)
        with s.placed(-7.6, 11.2, 0.0, 178):
            coal_cart(s, 1)
        with s.placed(9.8, 12.2, 0.0, 4):
            logs(s, 5.2, 4, 0.18, 7)
    pitmen(s, people)


def build(s: Scene, standing: bool = False) -> None:
    """The colliery; `standing` with its long front down the picture, beside track, its hoist house
    stands to one side of the shaft rather than behind it, so its wheels still show round."""
    off = OFF_STANDING if standing else OFF
    with s.placed(*SHAFT, 0.0, -90.0 if standing else 0.0):
        _hoist_house(s, off)
        _headframe(s, off - 0.9)
        _winding(s, off)
    with s.placed(*SHAFT):
        _landing(s)
    for number in range(len(AISLES)):
        _aisle(s, number)
    _tower(s)
    _pockets(s)
    _wagons(s, standing)
    _life(s, standing)
    _stacks(s, ((-13.4, 4.2),) if standing else ((-19.6, -8.4), (-16.8, -8.8)))


def plumes(standing: bool) -> tuple[Plume, ...]:
    """The smoke of its boilers and the steam of its engine."""
    top = STACK_HIGH + 0.2
    if standing:
        return (Plume((-13.4, 4.2, top), SMOKE, 9.6, 5.8, (0.6, 2.6), 1.0),)
    return (
        Plume((-19.6, -8.4, top), SMOKE, 9.6, 5.8, (0.6, 2.6), 1.0),
        Plume((-16.8, -8.8, top), SMOKE, 10.0, 5.6, (0.6, 2.6), 0.95),
        Plume((-19.2, -3.0, 8.2), STEAM, 2.8, 2.6, (0.3, 1.0), 0.5),
    )


def ground(standing: bool) -> tuple[Worn, ...]:
    """The ground its work has worn bare and blackened."""
    if standing:
        return (
            Worn(EARTH, ((-10.0, 1.6, 17.0, 1.6, 8.6), (-8.0, -4.4, 16.0, -4.4, 5.4)), 1.9),
            Worn(DUST, ((-4.0, TRACK, 24.0, TRACK, 2.2),), 1.1, 0.95),
        )
    return (
        Worn(
            EARTH,
            (
                (-18.0, 5.0, 16.0, 5.0, 7.4),
                (-17.0, -4.0, 16.0, -3.0, 6.0),
                (-10.0, 10.6, 12.0, 10.6, 3.2),
            ),
            1.9,
        ),
        Worn(
            DUST,
            ((-13.0, TRACK, 23.0, TRACK, 2.2), (-2.4, FAR_TRACK, 19.0, FAR_TRACK, 1.9)),
            1.1,
            0.95,
        ),
        Worn(BLACK_DUST, ((-17.8, 8.6, -13.0, 8.6, 2.2), (0.0, 4.6, 13.0, 4.6, 1.8)), 1.1, 0.85),
    )
