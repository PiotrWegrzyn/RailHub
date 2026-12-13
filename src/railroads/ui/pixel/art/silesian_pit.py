"""A colliery of Upper Silesia, built as a lit model in metres (railroads.ui.pixel.art.lit_scene)
after the Maciej shaft in Zabrze: a tall hall of red brick set in a frame of green steel round the
shaft, the miners' crossed hammers in its gable; over it a headframe of the same green steel with red
railings and two red winding wheels, its raking legs reaching back over the roof to feet of concrete;
the brick house of the winding engine its ropes run down to; and a bunker on steel legs filling
wagons on the siding, joined to the hall by a covered bridge.

u runs along the front of the pit and v out from it towards the viewer, from the middle of its half
of the hex."""

import itertools
import math
from functools import partial

from railroads.ui.pixel.art.harbour import Wall, logs
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.oil_parts import STEAM, Plume, Worn
from railroads.ui.pixel.art.pit_parts import (
    BLACK_DUST,
    DUST,
    EARTH,
    banked,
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
from railroads.ui.pixel.art.station_parts import (
    Sash,
    band,
    dentils,
    door,
    gabled,
    lantern,
    lay,
    opening,
    walls,
    window,
)

BRICK = Paint((204, 106, 78), Stuff.BRICK)
PALE_BRICK = Paint((226, 146, 108), Stuff.BRICK)
STEEL = Paint((108, 154, 118))
DARK_STEEL = Paint((78, 114, 90))
SIGNAL = Paint((186, 60, 50))
GRATING = Paint((92, 104, 98), Stuff.PLANKS, 0.4)
FELT = Paint((116, 117, 122), Stuff.SEAMED)
FLASHING = Paint((150, 152, 154))
CONCRETE = Paint((186, 180, 168), Stuff.CONCRETE)
SOCLE = Paint((168, 158, 142), Stuff.ASHLAR)
SHEETS = Paint((130, 162, 138), Stuff.RIBBED)
GREEN_DOOR = Paint((74, 112, 84), Stuff.BOARDS, 0.24)
CREAM = Paint((238, 228, 204))
SHADE = Paint((34, 32, 34))

FACTORY = Sash(STEEL, (4, 3), sill=PALE_BRICK)
SHEETED = Sash(STEEL, (4, 2), casing=STEEL, casing_wide=0.1)
TALL = Sash(STEEL, (3, 5), sill=PALE_BRICK, hood=PALE_BRICK, hood_wide=0.22, rise=0.16)
PLAIN = Sash(STEEL, (2, 2), sill=PALE_BRICK, hood=PALE_BRICK, hood_wide=0.18, rise=0.16)

# The hall and the shaft in it, and, in metres from the shaft, how far off the engine's house begins
# and the raking legs stand: nearer where the pit stands beside track, with less room.
HALL_U, HALL_V = (-4.2, 9.6), (-9.4, 2.4)
HALL_EAVES, HALL_RIDGE = 10.6, 12.7
SHAFT: Flat = (2.2, -4.4)
HOUSE_LONG, HOUSE_DEEP, HOUSE_EAVES, HOUSE_RIDGE = 8.6, 8.4, 7.2, 9.0
HOUSE_LONG_STANDING = 7.1
OFF, RAKE = 12.6, 10.6
OFF_STANDING, RAKE_STANDING = 9.4, 8.0
# The headframe: half its width, its two floors, its wheels.
HALF = 1.75
LOWER, UPPER = 15.4, 20.0
WHEELS_HIGH, WHEEL, APART = 22.7, 2.45, 0.85
# The bunker and the sidings.
BUNKER_U, BUNKER_V = (13.6, 20.4), (-4.6, 2.2)
BUNKER_LOW, BUNKER_EAVES, BUNKER_RIDGE = 4.6, 9.0, 10.4
TRACK, FAR_TRACK = 4.7, 9.0
# How far it is moved on its half of the hex so that its whole yard lies inside it, along u and out:
# lying, and standing beside track.
MOVED: dict[bool, Flat] = {False: (0.0, 0.0), True: (-1.0, -1.4)}


def _framed(wall: Wall, bays: int, levels: tuple[float, ...], top: float) -> None:
    """The steel frame of a wall, its posts and rails showing between panels of brick."""
    for k in range(bays + 1):
        at = wall.long * k / bays
        wall.block((max(0.0, at - 0.16), min(wall.long, at + 0.16)), (0.5, top), 0.07, STEEL)
    for z in levels:
        wall.block((0.0, wall.long), (z - 0.14, z + 0.14), 0.08, STEEL)


def _braced(wall: Wall, along: Flat, z: Flat) -> None:
    """A cross of steel over one panel of a wall."""
    (a, b), (low, top) = along, z
    for foot, head in (((a, low), (b, top)), ((b, low), (a, top))):
        wall.slant(foot, head, 0.18, STEEL, 0.1)


def _hall(s: Scene) -> None:
    """The hall round the shaft's mouth, three floors of brick in steel with a wide gable to the
    front, great windows under its eaves and the miners' hammers over them."""
    (u0, u1), (v0, v1) = HALL_U, HALL_V
    s.thing()
    s.box((u0 - 0.1, u1 + 0.1), (v0 - 0.1, v1 + 0.1), (0.0, 0.6), SOCLE)
    s.box(HALL_U, HALL_V, (0.6, HALL_EAVES), BRICK)
    front, end, _, left = walls(s, HALL_U, HALL_V)
    with s.placed((u0 + u1) / 2, (v0 + v1) / 2, 0.0, 90):
        half_u, half_v = (v1 - v0) / 2, (u1 - u0) / 2
        size = (-half_u, half_u), (-half_v, half_v), (HALL_EAVES, HALL_RIDGE)
        gabled(s, *size, FELT, BRICK, 0.5, 0.35, FLASHING, DARK_STEEL, 0.26)
    levels = (3.9, 7.2, HALL_EAVES - 0.1)
    for wall, bays in ((front, 3), (end, 3), (left, 3)):
        _framed(wall, bays, levels, HALL_EAVES)
        bay = wall.long / bays
        for k in range(bays):
            at = bay * (k + 0.5)
            window(wall, at, 7.9, bay * 0.74, 1.95, FACTORY)
            if k != 1:
                _braced(wall, (bay * k + 0.2, bay * (k + 1) - 0.2), (4.1, 7.0))
            for side in (-0.95, 0.95) if k == 1 else ():
                window(wall, at + side, 4.8, 1.15, 1.6, PLAIN)
    bay = front.long / 3
    door(front, bay * 1.5, 0.6, 2.6, 2.9, GREEN_DOOR, Sash(STEEL), leaves=2)
    for at in (bay * 0.5, bay * 2.5):
        window(front, at, 1.5, 2.2, 1.7, PLAIN)
    for at in (end.long * 0.3, end.long * 0.72):
        window(end, at, 1.5, 2.0, 1.7, PLAIN)
    _hammers(front, front.long / 2, HALL_EAVES + 0.95, 0.72)


def _hammers(wall: Wall, at: float, z: float, size: float) -> None:
    """The miners' sign: a hammer and a pick crossed, in cream on a green disc."""
    ring = [(math.cos(math.tau * k / 20), math.sin(math.tau * k / 20)) for k in range(20)]
    lay(wall, [(at + size * 1.16 * c, z + size * 1.16 * n) for c, n in ring], CREAM, 0.06)
    lay(wall, [(at + size * c, z + size * n) for c, n in ring], DARK_STEEL, 0.08)
    reach = size * 0.62
    for side in (-1.0, 1.0):
        foot, head = (at - side * reach, z - reach), (at + side * reach, z + reach)
        wall.slant(foot, head, size * 0.2, CREAM, 0.1)
        across = size * 0.34
        tip = (at + side * reach * 0.9, z + reach * 0.9)
        wall.slant(
            (tip[0] - side * across, tip[1] + across),
            (tip[0] + side * across, tip[1] - across),
            size * (0.36 if side > 0 else 0.22),
            CREAM,
            0.11,
        )


def _headframe(s: Scene, rake: float) -> None:
    """The headframe over the shaft: an upright tower of steel with two railed floors, two wheels
    over the upper one, and a pair of raking legs down to feet of concrete `rake` metres off, on the
    side the ropes pull."""
    low = 9.6
    near, far = STEEL.toned(1.06), STEEL.toned(0.82)
    levels = (low, 12.8, LOWER, 17.8, UPPER)
    for dv, tone in ((-HALF, far), (HALF, near)):
        for du in (-HALF, HALF):
            s.bar((du, dv, low), (du, dv, UPPER), 0.36, tone)
        for k, (a, b) in enumerate(itertools.pairwise(levels)):
            s.bar((-HALF, dv, b), (HALF, dv, b), 0.28, tone)
            way = 1 if k % 2 else -1
            s.bar((-HALF * way, dv, a), (HALF * way, dv, b), 0.2, tone)
    for du, tone in ((-HALF, far), (HALF, near)):
        for k, (a, b) in enumerate(itertools.pairwise(levels)):
            s.bar((du, -HALF, b), (du, HALF, b), 0.28, tone)
            way = 1 if k % 2 else -1
            s.bar((du, -HALF * way, a), (du, HALF * way, b), 0.2, tone)
    # The raking legs, splayed, tied across and braced.
    top, spread, foot = UPPER - 0.2, (HALF, 3.1), 1.3

    def leg(side: float, share: float) -> Vec:
        return (
            -HALF + (HALF - rake) * share,
            side * (spread[0] + (spread[1] - spread[0]) * share),
            top + (foot - top) * share,
        )

    for side, tone in ((-1.0, far), (1.0, near)):
        s.bar(leg(side, 0.0), leg(side, 1.0), 0.46, tone, 0.62)
        u, v, _ = leg(side, 1.0)
        corners = [
            (u - 1.2, v - 0.95),
            (u + 0.9, v - 0.95),
            (u + 0.9, v + 0.95),
            (u - 1.2, v + 0.95),
        ]
        s.prism(corners, (0.0, 1.1), CONCRETE)
        s.box((u - 0.75, u + 0.5), (v - 0.6, v + 0.6), (1.1, 1.5), CONCRETE.toned(1.05))
    shares = (0.0, 0.2, 0.42, 0.66, 0.9)
    for k, (a, b) in enumerate(itertools.pairwise(shares)):
        s.bar(leg(-1, b), leg(1, b), 0.26, STEEL)
        way = 1 if k % 2 else -1
        s.bar(leg(-way, a), leg(way, b), 0.18, STEEL)
    for z, out in ((LOWER, 1.15), (UPPER, 1.5)):
        reach = HALF + out
        s.thing()
        s.box((-reach, reach), (-reach, reach), (z, z + 0.16), GRATING, STEEL)
        edge = [
            (-reach, -reach),
            (-reach, reach),
            (reach, reach),
            (reach, -reach),
            (-reach, -reach),
        ]
        inner = [(u * 0.97, v * 0.97) for u, v in edge]
        railing(s, inner, z + 0.16, SIGNAL, 1.6)
    floor = UPPER + 0.16
    wheels(s, floor, WHEELS_HIGH, WHEEL, APART, near)
    # The stair up from floor to floor, in red like the railings.
    with s.thin():
        for a, b, side in ((low + 1.6, LOWER, 1.0), (LOWER, UPPER, -1.0)):
            v = HALF + 0.55
            for rail in (-0.32, 0.32):
                s.bar((-1.5 * side, v + rail, a), (1.5 * side, v + rail, b), 0.12, SIGNAL, 0.2)
                s.bar(
                    (-1.5 * side, v + rail, a + 1.0), (1.5 * side, v + rail, b + 1.0), 0.08, SIGNAL
                )


def _winding(s: Scene, off: float) -> None:
    """The ropes, from the slot in the engine house's roof over the wheels and down the shaft."""
    start, down = (-off - 0.1, HOUSE_EAVES + 0.6), (1.5, HALL_RIDGE - 0.6)
    ropes(s, start, WHEELS_HIGH, WHEEL, APART, down, 128)


def _engine_house(s: Scene, off: float, long: float) -> None:
    """The house of the winding engine, `long` metres, its gable `off` metres from the shaft: brick in
    tall panels between pilasters under a corbelled cornice, high windows and green doors."""
    u, v = (-off - long, -off), (-HOUSE_DEEP / 2, HOUSE_DEEP / 2)
    s.thing()
    s.box((u[0] - 0.12, u[1] + 0.12), (v[0] - 0.12, v[1] + 0.12), (0.0, 0.8), SOCLE)
    s.box(u, v, (0.8, HOUSE_EAVES), BRICK)
    sides = walls(s, u, v)
    front, gable, _, far = sides
    for wall in sides:
        bays = 3
        for k in range(bays + 1):
            at = wall.long * k / bays
            wall.block(
                (max(0.0, at - 0.34), min(wall.long, at + 0.34)),
                (0.8, HOUSE_EAVES - 0.5),
                0.14,
                BRICK,
            )
        dentils(wall, (HOUSE_EAVES - 0.78, HOUSE_EAVES - 0.5), 0.16, PALE_BRICK, 0.55)
    band(sides, (HOUSE_EAVES - 0.5, HOUSE_EAVES), 0.18, PALE_BRICK)
    for wall in (front, far):
        for k in range(3):
            at = wall.long * (k + 0.5) / 3
            if wall is front and k == 1:
                door(wall, at, 0.8, 1.7, 3.3, GREEN_DOOR, TALL, 0.7, 2)
            else:
                window(wall, at, 1.9, 1.35, 3.6, TALL)
    for k in (0, 2):
        window(gable, gable.long * (k + 0.5) / 3, 1.9, 1.35, 3.0, TALL)
    size = u, v, (HOUSE_EAVES, HOUSE_RIDGE)
    gabled(s, *size, FELT, BRICK, 0.45, 0.35, FLASHING, DARK_STEEL, 0.24)
    for side in (-APART, APART):
        slot = gable.long / 2 + side
        lay(gable, opening(slot, HOUSE_EAVES + 0.05, 0.7, 1.0, 0.0, 0.14), CREAM, 0.05)
        lay(gable, opening(slot, HOUSE_EAVES + 0.05, 0.7, 1.0), SHADE, 0.08)


def _bunker(s: Scene) -> None:
    """The bunker the sorted coal waits in, boxed in green sheets over a frame on steel legs, with
    spouts over the siding, and the covered bridge bringing the coal across from the hall."""
    (u0, u1), (v0, v1) = BUNKER_U, BUNKER_V
    us, vs = (u0 + 0.25, (u0 + u1) / 2, u1 - 0.25), (v0 + 0.25, v1 - 0.25)
    for v in vs:
        for u in us:
            s.box((u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (0.0, BUNKER_LOW), DARK_STEEL)
            s.box((u - 0.42, u + 0.42), (v - 0.42, v + 0.42), (0.0, 0.35), CONCRETE)
        for a, b in itertools.pairwise(us):
            s.bar((a, v, 1.0), (b, v, BUNKER_LOW - 0.2), 0.18, DARK_STEEL)
            s.bar((b, v, 1.0), (a, v, BUNKER_LOW - 0.2), 0.18, DARK_STEEL)
    s.thing()
    s.box(BUNKER_U, BUNKER_V, (BUNKER_LOW, BUNKER_EAVES), SHEETS)
    front, end, _, _ = walls(s, BUNKER_U, BUNKER_V)
    for wall in (front, end):
        for z in (BUNKER_LOW + 0.14, BUNKER_EAVES - 0.14):
            wall.block((0.0, wall.long), (z - 0.16, z + 0.16), 0.08, STEEL)
        for k in range(3):
            at = wall.long * k / 2
            wall.block(
                (max(0.0, at - 0.16), min(wall.long, at + 0.16)),
                (BUNKER_LOW, BUNKER_EAVES),
                0.07,
                STEEL,
            )
        for k in range(2):
            window(wall, wall.long * (k + 0.5) / 2, BUNKER_EAVES - 1.75, 1.9, 1.05, SHEETED)
    size = BUNKER_U, BUNKER_V, (BUNKER_EAVES, BUNKER_RIDGE)
    gabled(s, *size, FELT, SHEETS, 0.4, 0.3, FLASHING, DARK_STEEL, 0.22)
    for at in (u0 + 1.8, u1 - 1.8):
        spout(s, at, (v1 + 0.02, TRACK - 0.5), (BUNKER_LOW + 0.9, 3.35), 1.7, DARK_STEEL)
    # The bridge.
    low, high, half = 6.2, 8.6, 1.25
    middle = -1.6
    a, b = HALL_U[1] - 0.1, u0 + 0.1
    s.thing()
    s.box((a, b), (middle - half, middle + half), (low, high), SHEETS.toned(1.06))
    side = Wall(s, (a, middle + half), (b, middle + half))
    for z in (low + 0.12, high - 0.1):
        side.block((0.0, side.long), (z - 0.13, z + 0.13), 0.07, STEEL)
    for k in range(2):
        window(side, side.long * (k + 0.5) / 2, low + 0.8, 1.3, 0.95, SHEETED)
    s.gable((a, b), (middle - half, middle + half), (high, high + 0.6), FELT, SHEETS, 0.2, 0.0)


def _wagons(s: Scene, standing: bool) -> None:
    """Wagons under the bunker and loaded ones standing on the farther siding."""
    start = 0.6 if standing else -10.8
    end = partial(rails_end, standing=standing, moved=MOVED[standing])
    siding(s, (start + 0.4, end(TRACK)), TRACK)
    stop_block(s, start, TRACK)
    for k, u in enumerate((17.2, 10.4) if standing else (17.2, 10.4, -6.6)):
        with s.placed(u, TRACK, 0.14):
            open_wagon(s, (0.2, 0.55, 0.5)[k], k)
    if standing:
        return
    siding(s, (-5.6, end(FAR_TRACK)), FAR_TRACK)
    stop_block(s, -6.0, FAR_TRACK)
    for k, u in enumerate((-1.2, 5.6)):
        with s.placed(u, FAR_TRACK, 0.14):
            open_wagon(s, 0.55, 3 + k)


def _stock(s: Scene) -> None:
    """The stock of coal in its yard of concrete walls, and the timber for the workings."""
    u0, u1, back = -20.6, -12.2, 2.0
    s.box((u0, u1), (back - 0.25, back), (0.0, 2.2), CONCRETE)
    s.box((u1 - 0.25, u1), (back, back + 4.6), (0.0, 1.6), CONCRETE)
    banked(s, (u0 + 0.4, u1 - 0.25), (back, back + 5.4), 2.3, seed=8)


def _life(s: Scene, standing: bool) -> None:
    """The people of the pit, its lamps and its props."""
    people = [(2.4, 4.9, 20, ""), (12.6, 6.9, 190, "")]
    if not standing:
        people += [(-10.6, 8.6, 150, "shovel"), (3.4, 6.8, 80, ""), (-6.2, 1.2, 60, "")]
        with s.placed(11.6, 11.4, 0.0, 4):
            logs(s, 5.2, 4, 0.19, 5)
    pitmen(s, people)
    for u, v in ((11.4, 2.7),) if standing else ((11.4, 2.7), (-9.4, 7.0)):
        with s.placed(u, v):
            lantern(s, 5.2)


def build(s: Scene, standing: bool = False) -> None:
    """The colliery; `standing` with its long front down the picture, beside track, its engine house
    stands to one side of the shaft rather than behind it, so its wheels still show round."""
    off, rake = (OFF_STANDING, RAKE_STANDING) if standing else (OFF, RAKE)
    with s.placed(*SHAFT, 0.0, -90.0 if standing else 0.0):
        _engine_house(s, off, HOUSE_LONG_STANDING if standing else HOUSE_LONG)
        _headframe(s, rake)
        _winding(s, off)
    _hall(s)
    _bunker(s)
    _wagons(s, standing)
    _life(s, standing)
    if not standing:
        _stock(s)


def plumes(standing: bool) -> tuple[Plume, ...]:
    """The steam of its engine."""
    at = (-6.0, 10.0, 9.4) if standing else (-17.4, -6.4, 9.2)
    return (Plume(at, STEAM, 5.6, 5.4, (0.6, 2.2), 0.8),)


def ground(standing: bool) -> tuple[Worn, ...]:
    """The ground its work has worn bare and blackened."""
    if standing:
        return (
            Worn(EARTH, ((-8.0, 3.4, 17.0, 2.4, 8.4), (-4.0, -4.6, 18.0, -3.6, 5.4)), 1.9),
            Worn(DUST, ((1.4, TRACK, 24.0, TRACK, 2.2),), 1.1, 0.95),
        )
    return (
        Worn(
            EARTH,
            (
                (-18.0, 4.0, 18.0, 4.0, 7.0),
                (-16.0, -4.0, 18.0, -2.0, 6.0),
                (-9.0, 10.0, 12.0, 10.0, 3.4),
            ),
            1.9,
        ),
        Worn(
            DUST,
            ((-10.0, TRACK, 24.0, TRACK, 2.2), (-5.0, FAR_TRACK, 20.0, FAR_TRACK, 2.0)),
            1.1,
            0.95,
        ),
        Worn(BLACK_DUST, ((-19.0, 5.2, -13.0, 5.2, 3.2), (14.6, 1.8, 19.6, 1.8, 2.0)), 1.1, 0.85),
    )
