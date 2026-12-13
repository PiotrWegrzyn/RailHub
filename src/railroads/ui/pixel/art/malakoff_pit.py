"""A colliery of the 1860s in Lower Silesia, built as a lit model in metres
(railroads.ui.pixel.art.lit_scene) after the Julia pit in Wałbrzych: over the shaft a Malakoff tower,
as massive as the fort its kind is named after, cream with round arches and a frieze under its
eaves, and on its roof a cage of dark steel with two red winding wheels in it, the black and green
flag of the miners over them; beside it the hall of the winding engine, its gable to the front; and
the sorting house, cream panels in a dark frame on legs over the siding.

u runs along the front of the pit and v out from it towards the viewer, from the middle of its half
of the hex."""

import itertools
import math
from functools import partial

from railroads.ui.pixel.art.harbour import Wall, logs
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.mirror_works import ring_of
from railroads.ui.pixel.art.oil_parts import SMOKE, Plume, Worn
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
    chimney,
    door,
    gabled,
    hipped,
    lantern,
    lay,
    opening,
    walls,
    window,
)

CREAM = Paint((242, 222, 166), Stuff.PLASTER)
PALE = Paint((250, 238, 204))
DRESSED = Paint((196, 180, 148), Stuff.ASHLAR)
SLATES = Paint((86, 94, 108), Stuff.SLATES)
LEAD = Paint((124, 132, 142))
STEEL = Paint((74, 88, 88))
PANEL = Paint((232, 210, 156), Stuff.PLASTER)
TIN = Paint((178, 184, 186), Stuff.SEAMED)
GREEN_DOOR = Paint((62, 104, 76), Stuff.BOARDS, 0.24)
FLAG_BLACK, FLAG_GREEN = Paint((36, 36, 38)), Paint((60, 142, 78))
BRICK = Paint((168, 90, 68), Stuff.BRICK)
GRATING = Paint((104, 110, 106), Stuff.PLANKS, 0.4)
SHADE = Paint((36, 34, 36))
CONCRETE = Paint((176, 168, 152), Stuff.RUBBLE)
IRON = Paint((58, 58, 62))

ARCHED = Sash(Paint((70, 84, 84)), (2, 4), sill=PALE, hood=PALE, hood_wide=0.2, rise=0.5)
PLAIN = Sash(Paint((70, 84, 84)), (3, 2), sill=PALE)

# The shaft, with its tower round it, and how far off along the ropes the engine's hall begins: nearer
# where the pit stands beside track, with less room.
SHAFT: Flat = (0.6, -3.5)
HALF = 5.9
EAVES, PEAK = 16.0, 18.0
HALL_LONG, HALL_DEEP, HALL_EAVES, HALL_RIDGE = 10.4, 11.0, 8.6, 12.4
HALL_LONG_STANDING = 7.6
OFF = 9.4
# The cage on the tower's roof, half its width and its height, and the wheels in it.
CAGE, CAGE_TOP = 3.3, 27.4
WHEELS_HIGH, WHEEL, APART = 22.4, 2.45, 0.85
SORTING_U, SORTING_V = (8.4, 19.6), (-5.6, 1.6)
SORTING_LOW, SORTING_EAVES, SORTING_RIDGE = 4.2, 9.4, 11.6
TRACK, FAR_TRACK = 4.3, 8.6
# How far it is moved on its half of the hex so that its whole yard lies inside it, along u and out:
# lying, and standing beside track.
MOVED: dict[bool, Flat] = {False: (0.2, 0.1), True: (-0.6, -1.2)}


def _frieze(wall: Wall, z: float, every: float = 0.82) -> None:
    """A row of small round arches under a cornice, the plaster in their shade."""
    count = max(3, round((wall.long - 0.6) / every))
    step = (wall.long - 0.6) / count
    wall.block((0.0, wall.long), (z + 0.62, z + 0.86), 0.2, PALE)
    for k in range(count):
        at = 0.3 + step * (k + 0.5)
        lay(wall, opening(at, z, step * 0.66, 0.62, step * 0.33), CREAM.toned(0.66), 0.04)


def _tower(s: Scene) -> None:
    """The tower: three walls' thickness of masonry stepping in as it rises, arched windows in fives
    under the frieze, slits over it, and a wide arched door."""
    s.thing()
    s.box((-HALF - 0.3, HALF + 0.3), (-HALF - 0.3, HALF + 0.3), (0.0, 1.2), DRESSED)
    s.box((-HALF, HALF), (-HALF, HALF), (1.2, EAVES), CREAM)
    sides = walls(s, (-HALF, HALF), (-HALF, HALF))
    band(sides, (4.9, 5.2), 0.16, PALE)
    band(sides, (9.5, 9.75), 0.14, PALE)
    for wall in sides:
        for at in (0.5, wall.long - 0.5):
            wall.block((at - 0.5, at + 0.5), (1.2, EAVES), 0.16, CREAM.toned(1.04))
        for k in range(5):
            at = wall.long / 2 + (k - 2) * 1.75
            window(wall, at, 10.6, 0.95, 2.2, ARCHED)
        for k in range(9):
            at = wall.long / 2 + (k - 4) * 1.16
            wall.patch((at - 0.13, at + 0.13), (14.9, 15.6), SHADE, 0.05)
        _frieze(wall, 13.4)
        for k in range(3):
            at = wall.long / 2 + (k - 1) * 3.1
            window(wall, at, 5.9, 1.1, 2.6, ARCHED)
    for wall in (sides[0], sides[1], sides[3]):
        door(wall, wall.long / 2, 0.2, 2.5, 3.9, GREEN_DOOR, ARCHED, 0.0, 2)
        for side in (-3.1, 3.1):
            window(wall, wall.long / 2 + side, 1.9, 1.1, 2.1, ARCHED)
    band(sides, (EAVES - 0.2, EAVES), 0.3, PALE)
    span = (-HALF, HALF), (-HALF, HALF), (EAVES, PEAK + 1.6)
    hipped(s, *span, SLATES, 0.55, LEAD)


def _cage(s: Scene) -> None:
    """The cage of steel on the tower's roof, floored, railed and roofed, its wheels seen between its
    posts, and the miners' flag over it."""
    low, floor = EAVES + 0.4, 19.6
    near, far = STEEL.toned(1.12), STEEL.toned(0.84)
    rails = (18.0, floor, 25.4, CAGE_TOP - 0.2)
    for dv, tone in ((-CAGE, far), (CAGE, near)):
        for du in (-CAGE, CAGE):
            s.bar((du, dv, low), (du, dv, CAGE_TOP), 0.34, tone)
        for z in rails:
            s.bar((-CAGE, dv, z), (CAGE, dv, z), 0.24, tone)
        for way in (-1, 1):
            s.bar((-way * CAGE, dv, low), (way * CAGE, dv, floor), 0.2, tone)
    for du, tone in ((-CAGE, far), (CAGE, near)):
        for z in rails:
            s.bar((du, -CAGE, z), (du, CAGE, z), 0.24, tone)
        s.bar((du, 0.0, floor), (du, 0.0, CAGE_TOP), 0.22, tone)
        for way in (-1, 1):
            s.bar((du, -way * CAGE, low), (du, way * CAGE, floor), 0.2, tone)
    s.thing()
    out = CAGE + 0.5
    s.box((-out, out), (-out, out), (floor - 0.08, floor + 0.1), GRATING, STEEL)
    edge = [(-out, -out), (-out, out), (out, out), (out, -out), (-out, -out)]
    railing(s, [(u * 0.98, v * 0.98) for u, v in edge], floor + 0.1, STEEL.toned(1.2), 1.8)
    wheels(s, floor + 0.1, WHEELS_HIGH, WHEEL, APART, near)
    roof = CAGE + 0.2
    size = (-roof, roof), (-roof, roof), (CAGE_TOP, CAGE_TOP + 0.7)
    s.gable(*size, TIN, STEEL, 0.1, 0.1)
    pole = CAGE_TOP + 4.2
    s.post(roof - 0.6, -roof + 0.6, (CAGE_TOP, pole), 0.07, LEAD, sides=6)
    with s.thin(), s.shadeless():
        for k, paint in enumerate((FLAG_GREEN, FLAG_BLACK)):
            z0, z1 = pole - 1.7 + 0.85 * k, pole - 0.85 + 0.85 * k
            u, v = roof - 0.55, -roof + 0.6
            waves = [(u + 0.62 * n, v + 0.22 * math.sin(1.5 * n)) for n in range(5)]
            for (a, b), (c, d) in itertools.pairwise(waves):
                s.face([(a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1)], paint)


def _hall(s: Scene, off: float, long: float) -> None:
    """The hall of the winding engine: tall arched windows between pilasters, a round one in its
    gable, and a slot for the ropes in its roof."""
    u, v = (-off - long, -off), (-HALL_DEEP / 2, HALL_DEEP / 2)
    s.thing()
    s.box((u[0] - 0.14, u[1] + 0.14), (v[0] - 0.14, v[1] + 0.14), (0.0, 0.9), DRESSED)
    s.box(u, v, (0.9, HALL_EAVES), CREAM)
    sides = walls(s, u, v)
    front, right, _, left = sides
    for wall in sides:
        bays = 3
        for k in range(bays + 1):
            at = min(wall.long - 0.36, max(0.36, wall.long * k / bays))
            wall.block((at - 0.36, at + 0.36), (0.9, HALL_EAVES), 0.15, CREAM.toned(1.04))
        for k in range(bays):
            if wall is front and k == 1:
                continue
            window(wall, wall.long * (k + 0.5) / bays, 2.2, 1.5, 4.6, ARCHED)
    door(front, front.long / 2, 0.3, 2.2, 4.6, GREEN_DOOR, ARCHED, 0.0, 2)
    band((right, left), (HALL_EAVES - 0.4, HALL_EAVES), 0.2, PALE)
    band((front,), (HALL_EAVES - 0.3, HALL_EAVES), 0.2, PALE)
    with s.placed((u[0] + u[1]) / 2, 0.0, 0.0, 90):
        half_u, half_v = HALL_DEEP / 2, long / 2
        size = (-half_u, half_u), (-half_v, half_v), (HALL_EAVES, HALL_RIDGE)
        gabled(s, *size, SLATES, CREAM, 0.45, 0.3, LEAD, PALE, 0.3)
    middle = front.long / 2
    for grow, paint, out in (
        (0.22, PALE, 0.05),
        (0.0, Paint((70, 84, 84), Stuff.WINDOW, 3, 3), 0.09),
    ):
        lay(front, ring_of(middle, HALL_EAVES + 1.5, 0.78 + grow, 0.78 + grow), paint, out)
    # The hood over the slot the ropes leave by, on the slope towards the shaft.
    at = -off - long * 0.22
    s.box((at - 0.9, at + 0.9), (-1.5, 1.5), (9.0, 11.3), STEEL)
    s.box((at - 1.0, at + 1.0), (-1.65, 1.65), (11.3, 11.5), LEAD)
    for side in (-APART, APART):
        mouth = Wall(s, (at + 0.9, side + 0.36), (at + 0.9, side - 0.36))
        mouth.patch((0.0, 0.72), (10.2, 11.1), SHADE, 0.05)


def _winding(s: Scene, off: float, long: float) -> None:
    """The ropes, from the hall's roof over the wheels and down the shaft."""
    start = -off - long * 0.22 + 0.95, 10.7
    ropes(s, start, WHEELS_HIGH, WHEEL, APART, (1.7, 19.7))


def _sorting(s: Scene) -> None:
    """The sorting house: panels of cream plaster in a dark frame, under slates, on steel legs over
    the siding, its spouts down to the wagons, and the bridge the coal comes across from the tower."""
    (u0, u1), (v0, v1) = SORTING_U, SORTING_V
    for v in (v0 + 0.25, v1 - 0.25):
        for k in range(4):
            u = u0 + 0.3 + (u1 - u0 - 0.6) * k / 3
            s.box((u - 0.19, u + 0.19), (v - 0.19, v + 0.19), (0.0, SORTING_LOW), STEEL)
            s.box((u - 0.42, u + 0.42), (v - 0.42, v + 0.42), (0.0, 0.35), DRESSED)
            if k < 3:
                far = u + (u1 - u0 - 0.6) / 3
                s.bar((u, v, 1.0), (far, v, SORTING_LOW - 0.2), 0.16, STEEL)
                s.bar((far, v, 1.0), (u, v, SORTING_LOW - 0.2), 0.16, STEEL)
    s.thing()
    s.box(SORTING_U, SORTING_V, (SORTING_LOW, SORTING_EAVES), PANEL)
    sides = walls(s, SORTING_U, SORTING_V)
    front, end, _, _ = sides
    for wall, bays in ((front, 4), (end, 3)):
        for k in range(bays + 1):
            at = min(wall.long - 0.15, max(0.15, wall.long * k / bays))
            wall.block((at - 0.15, at + 0.15), (SORTING_LOW, SORTING_EAVES), 0.07, STEEL)
        for z in (SORTING_LOW + 0.15, 6.5, SORTING_EAVES - 0.15):
            wall.block((0.0, wall.long), (z - 0.14, z + 0.14), 0.08, STEEL)
        for k in range(bays):
            window(wall, wall.long * (k + 0.5) / bays, 7.0, 1.7, 1.5, PLAIN)
    size = SORTING_U, SORTING_V, (SORTING_EAVES, SORTING_RIDGE)
    gabled(s, *size, SLATES, PANEL, 0.45, 0.35, LEAD, STEEL, 0.24)
    for k in range(3):
        at = u0 + (u1 - u0) * (k + 0.5) / 3
        spout(s, at, (v1 + 0.02, TRACK - 0.5), (SORTING_LOW + 0.8, 3.3), 1.7, IRON)
    a, b, middle, half = SHAFT[0] + HALF - 0.1, u0 + 0.1, -2.4, 1.3
    s.box((a, b), (middle - half, middle + half), (6.2, 8.8), PANEL)
    side = Wall(s, (a, middle + half), (b, middle + half))
    for z in (6.32, 8.7):
        side.block((0.0, side.long), (z - 0.13, z + 0.13), 0.07, STEEL)
    s.gable((a, b), (middle - half, middle + half), (8.8, 9.7), SLATES, PANEL, 0.25, 0.0)


def _wagons(s: Scene, standing: bool) -> None:
    """Wagons under the sorting house and loaded ones on the farther siding."""
    start = 1.4 if standing else -12.6
    end = partial(rails_end, standing=standing, moved=MOVED[standing])
    siding(s, (start + 0.4, end(TRACK)), TRACK)
    stop_block(s, start, TRACK)
    for k, u in enumerate((17.4, 10.6, 4.9) if standing else (16.6, 9.8, -1.6, -8.4)):
        with s.placed(u, TRACK, 0.14):
            open_wagon(s, (0.24, 0.5, 0.55, 0.5)[k], k)
    if standing:
        return
    siding(s, (-3.6, end(FAR_TRACK)), FAR_TRACK)
    stop_block(s, -4.0, FAR_TRACK)
    for k, u in enumerate((0.8, 7.6)):
        with s.placed(u, FAR_TRACK, 0.14):
            open_wagon(s, 0.55, 4 - k)


def _life(s: Scene, standing: bool) -> None:
    """The people of the pit, its lamps, its coal and its props."""
    people = [(6.6, 2.9, 60, ""), (13.2, 6.5, 190, "")]
    lamps = [(6.9, 3.2)]
    if not standing:
        people += [(-11.0, 8.2, 170, "shovel"), (-5.0, 6.4, 20, "")]
        lamps.append((-6.8, 7.0))
        s.box((-19.6, -12.8), (3.4, 3.65), (0.0, 1.9), CONCRETE)
        s.box((-13.05, -12.8), (3.4, 7.8), (0.0, 1.4), CONCRETE)
        banked(s, (-19.2, -13.05), (3.65, 8.6), 1.9, seed=15)
        with s.placed(11.4, 11.6, 0.0, 4):
            logs(s, 5.2, 4, 0.19, 9)
    pitmen(s, people)
    for u, v in lamps:
        with s.placed(u, v):
            lantern(s, 5.0)


CHIMNEY_AT, CHIMNEY_AT_STANDING = (-19.6, -6.6), (-12.6, 5.6)
CHIMNEY_HIGH = 17.6


def build(s: Scene, standing: bool = False) -> None:
    """The colliery; `standing` with its long front down the picture, beside track, its engine's hall
    stands to one side of the shaft rather than behind it, so its wheels still show round."""
    long = HALL_LONG_STANDING if standing else HALL_LONG
    off = HALF + 1.2 if standing else OFF
    with s.placed(*SHAFT, 0.0, -90.0 if standing else 0.0):
        _hall(s, off, long)
        _winding(s, off, long)
        _cage(s)
    with s.placed(*SHAFT):
        _tower(s)
    _sorting(s)
    _wagons(s, standing)
    _life(s, standing)
    u, v = CHIMNEY_AT_STANDING if standing else CHIMNEY_AT
    s.box((u - 1.3, u + 1.3), (v - 1.3, v + 1.3), (0.0, 4.2), BRICK)
    chimney(s, u, v, (4.2, CHIMNEY_HIGH), (0.95, 0.95), BRICK, DRESSED, 0)


def plumes(standing: bool) -> tuple[Plume, ...]:
    """The smoke of its boilers."""
    u, v = CHIMNEY_AT_STANDING if standing else CHIMNEY_AT
    return (Plume((u, v, CHIMNEY_HIGH + 0.2), SMOKE, 10.0, 6.0, (0.85, 2.9), 1.0),)


def ground(standing: bool) -> tuple[Worn, ...]:
    """The ground its work has worn bare and blackened."""
    if standing:
        return (
            Worn(EARTH, ((-8.0, 3.3, 17.0, 2.3, 8.4), (-4.0, -4.7, 18.0, -3.7, 5.4)), 1.9),
            Worn(DUST, ((2.0, TRACK, 24.0, TRACK, 2.2),), 1.1, 0.95),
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
            ((-12.0, TRACK, 24.0, TRACK, 2.2), (-3.0, FAR_TRACK, 20.0, FAR_TRACK, 2.0)),
            1.1,
            0.95,
        ),
        Worn(BLACK_DUST, ((-18.4, 6.4, -13.6, 6.4, 2.8), (9.0, 1.4, 19.0, 1.4, 2.0)), 1.1, 0.85),
    )
