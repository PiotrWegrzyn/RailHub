"""A colliery of the Durham coalfield as it stood in 1855, built as a lit model in metres
(railroads.ui.pixel.art.lit_scene) after the one at Beamish: a tall house of sandstone for the
engine that winds the shaft, its ropes running out of its gable and over two wheels in a headgear of
pitch pine, whose long stays lean back against the house; the heapstead round the shaft, boarded and
painted with red oxide, on timber legs; and the screens beside it, where the coal is sorted and falls
down spouts into black chaldrons waiting on the siding below.

u runs along the front of the pit and v out from it towards the viewer, from the middle of its half
of the hex."""

from functools import partial

from railroads.ui.pixel.art.carts import coal_cart
from railroads.ui.pixel.art.harbour import IRON, logs
from railroads.ui.pixel.art.horses import harness, horse
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.oil_parts import SMOKE, STEAM, Plume, Worn, iron_stack, pipe, spot
from railroads.ui.pixel.art.pit_parts import (
    BLACK_DUST,
    DUST,
    EARTH,
    ROPE,
    SETTING,
    banked,
    boiler,
    chaldron,
    legs,
    pitmen,
    railing,
    rails_end,
    ropes,
    siding,
    spout,
    stair,
    stop_block,
    tub,
    wheels,
)
from railroads.ui.pixel.art.station_parts import (
    Sash,
    band,
    door,
    gabled,
    lay,
    opening,
    quoins,
    walls,
    window,
)

OXIDE = Paint((170, 98, 84), Stuff.PAINTED, 0.24, 0.10)
OXIDE_TIMBER = Paint((158, 80, 66), Stuff.TIMBER)
TARRED_BOARDS = Paint((70, 64, 62), Stuff.BOARDS, 0.26)
SANDSTONE = Paint((190, 170, 134), Stuff.RUBBLE)
DRESSED = Paint((212, 194, 154), Stuff.ASHLAR)
SLATES = Paint((96, 98, 104), Stuff.SLATES)
LEAD = Paint((126, 130, 138))
DECK = Paint((146, 124, 98), Stuff.PLANKS, 0.42)
SHADE = Paint((36, 30, 28))
GREEN = Paint((74, 122, 78), Stuff.BOARDS, 0.2)
GREEN_SASH = Paint((86, 136, 88))

ARCHED = Sash(GREEN_SASH, (3, 4), sill=DRESSED, hood=DRESSED, hood_wide=0.26, rise=0.5)
SMALL = Sash(GREEN_SASH, (2, 2), sill=DRESSED, hood=DRESSED, hood_wide=0.2, rise=0.22)
LIGHTS = Sash(Paint((120, 74, 64)), (4, 2), casing=OXIDE_TIMBER, casing_wide=0.1)

# The shaft, which everything stands round, and, in metres from it, the house of its engine and the
# wheels over it: how high their floor lies, their axles and how far they reach.
SHAFT: Flat = (-2.4, -3.4)
HOUSE_U, HOUSE_V = (-15.8, -8.2), (-3.5, 3.5)
EAVES, RIDGE = 11.4, 14.0
GALLERY = 8.45
TOP, WHEELS_HIGH, WHEEL = 15.0, 17.9, 2.75
APART = 0.9
# The floor the coal is landed on and sorted on, and what stands on it.
FLOOR = 3.9
HEAPSTEAD_U, HEAPSTEAD_V = (-7.6, 3.4), (-8.6, 1.8)
SCREENS_U, SCREENS_V = (3.4, 16.2), (-6.9, 0.9)
TRACK, FAR_TRACK = 3.1, 7.3
# How far it is moved on its half of the hex so that its whole yard lies inside it, along u and out:
# lying, and standing beside track.
MOVED: dict[bool, Flat] = {False: (1.0, 0.1), True: (-2.1, -1.65)}
STACK_HIGH = 15.5


def _engine_house(s: Scene) -> None:
    """The house of the winding engine, which stands upright in it and so needs its height: rough
    sandstone with dressed corners, arched windows, a door, and in its gable the slots its ropes
    leave by over a gallery the stays of the headgear rest on."""
    (u0, u1), (v0, v1) = HOUSE_U, HOUSE_V
    s.thing()
    s.box((u0 - 0.14, u1 + 0.14), (v0 - 0.14, v1 + 0.14), (0.0, 0.7), DRESSED)
    s.box(HOUSE_U, HOUSE_V, (0.7, EAVES), SANDSTONE)
    sides = walls(s, HOUSE_U, HOUSE_V)
    front, gable = sides[:2]
    for wall in sides:
        quoins(wall, (0.7, EAVES), DRESSED, 0.5)
    band(sides, (EAVES - 0.28, EAVES), 0.14, DRESSED)
    for wall in (front, sides[3]):
        for share in (0.28, 0.72):
            window(wall, wall.long * share, 5.2, 1.5, 3.6, ARCHED)
        window(wall, wall.long * 0.28, 1.7, 1.2, 1.9, SMALL)
        door(wall, wall.long * 0.72, 0.7, 1.3, 2.4, GREEN, SMALL)
    gabled(s, HOUSE_U, HOUSE_V, (EAVES, RIDGE), SLATES, SANDSTONE, 0.35, 0.28, LEAD, DRESSED, 0.22)
    for side in (-APART, APART):
        slot = gable.long / 2 + side
        lay(gable, opening(slot, 9.6, 0.62, 1.5, 0.2, 0.14), DRESSED, 0.05)
        lay(gable, opening(slot, 9.6, 0.62, 1.5, 0.2), SHADE, 0.08)
    window(gable, gable.long * 0.2, 5.6, 1.0, 1.9, SMALL)
    low = GALLERY - 0.25
    s.box((u1, u1 + 1.35), (-2.9, 2.9), (low, GALLERY), DECK, OXIDE_TIMBER)
    for v in (-2.6, 0.0, 2.6):
        s.bar((u1 + 0.05, v, low - 1.3), (u1 + 1.2, v, low), 0.2, OXIDE_TIMBER)
    edge = [(u1 + 0.05, -2.9), (u1 + 1.3, -2.9), (u1 + 1.3, 2.9), (u1 + 0.05, 2.9)]
    railing(s, edge, GALLERY, OXIDE_TIMBER)


def _headgear(s: Scene) -> None:
    """The headgear over the shaft: a tower of four leaning legs braced in crosses, two winding
    wheels side by side on its top, and a pair of long stays leaning back to the engine house
    against the pull of the ropes."""

    def leg(du: float, dv: float, z: float) -> Vec:
        share = (z - FLOOR) / (TOP - FLOOR)
        return du * (3.1 - 1.0 * share), dv * (2.5 - 0.55 * share), z

    low, high = 11.3, TOP - 0.2
    far, near = OXIDE_TIMBER.toned(0.84), OXIDE_TIMBER.toned(1.1)
    for dv, tone in ((-1, far), (1, near)):
        for du in (-1, 1):
            s.bar(leg(du, dv, FLOOR), leg(du, dv, TOP), 0.44, tone)
            s.bar(leg(du, dv, low), leg(-du, dv, high), 0.22, tone.toned(0.94))
        s.bar(leg(-1, dv, low), leg(1, dv, low), 0.3, tone)
    for du, tone in ((-1, far), (1, near)):
        for dv in (-1, 1):
            s.bar(leg(du, dv, low), leg(du, -dv, high), 0.2, tone)
        s.bar(leg(du, -1, low), leg(du, 1, low), 0.3, tone)
    head, foot = (-2.3, TOP - 0.1), (HOUSE_U[1] + 0.9, GALLERY)
    for side in (-1.95, 1.95):
        tone = near if side > 0 else far
        s.bar((head[0], side, head[1]), (foot[0], side, foot[1]), 0.42, tone)
    for share in (0.2, 0.46, 0.72):
        u, z = (a + (b - a) * share for a, b in zip(head, foot, strict=True))
        s.bar((u, -1.95, z), (u, 1.95, z), 0.26, OXIDE_TIMBER)
    # The boarded shaft the air drawn up the pit leaves by, through the roof.
    s.box((-2.1, 2.1), (-1.7, 1.7), (8.6, 12.5), TARRED_BOARDS)
    s.box((-2.25, 2.25), (-1.85, 1.85), (12.5, 12.65), LEAD.toned(0.8))
    s.thing()
    floor = TOP + 0.2
    s.box((-3.4, 3.4), (-2.7, 2.7), (TOP, floor), DECK, OXIDE_TIMBER)
    edge = [(-3.3, -2.6), (-3.3, 2.6), (3.3, 2.6), (3.3, -2.6), (-3.3, -2.6)]
    railing(s, edge, floor, OXIDE_TIMBER)
    wheels(s, floor, WHEELS_HIGH, WHEEL, APART, near, 10)
    ropes(s, (HOUSE_U[1] - 0.05, 10.4), WHEELS_HIGH, WHEEL, APART, (2.2, 12.6), 122)


def _heapstead(s: Scene) -> None:
    """The heapstead, round the shaft's mouth one floor up, where the tubs are run out of the cage,
    and the screens built on to it, both of upright boards under slates on timber legs."""
    timber = OXIDE_TIMBER.toned(0.92)
    hu, hv = HEAPSTEAD_U, HEAPSTEAD_V
    legs(s, [hu[0] + 0.3, -4.0, -0.4, 3.2], [hv[0] + 0.4, -3.4, hv[1] - 0.3], FLOOR, timber)
    s.thing()
    s.box(hu, hv, (FLOOR, 8.7), OXIDE)
    front, end, _, _ = walls(s, hu, hv)
    for wall in (front, end):
        wall.block((0.0, wall.long), (FLOOR - 0.05, FLOOR + 0.24), 0.08, timber)
        for at in (0.12, wall.long - 0.12):
            wall.patch((at - 0.14, at + 0.14), (FLOOR, 8.7), timber, 0.05)
    for at in (2.4, 5.5, 8.6):
        window(front, at, 6.0, 1.7, 1.25, LIGHTS)
    size = hu, hv, (8.7, 11.6)
    gabled(s, *size, SLATES, OXIDE, 0.4, 0.3, LEAD, timber, 0.24)
    tu, tv = SCREENS_U, SCREENS_V
    legs(s, [6.2, 9.4, 12.6, tu[1] - 0.25], [tv[0] + 0.3, -3.2, tv[1] - 0.3], FLOOR, timber)
    s.thing()
    s.box(tu, tv, (FLOOR, 7.4), OXIDE)
    front, end, _, _ = walls(s, tu, tv)
    for wall in (front, end):
        wall.block((0.0, wall.long), (FLOOR - 0.05, FLOOR + 0.24), 0.08, timber)
        wall.patch((wall.long - 0.26, wall.long + 0.0), (FLOOR, 7.4), timber, 0.05)
    end.patch((0.0, 0.26), (FLOOR, 7.4), timber, 0.05)
    for at in (2.2, 5.2, 8.2, 11.0):
        window(front, at, 5.35, 1.7, 1.15, LIGHTS)
    door(end, end.long * 0.5, FLOOR + 0.24, 1.15, 2.15, GREEN, Sash(OXIDE_TIMBER))
    gabled(s, tu, tv, (7.4, 9.7), SLATES, OXIDE, 0.4, 0.35, LEAD, timber, 0.24)
    for at in (5.2, 8.5, 11.8):
        spout(s, at, (tv[1] + 0.02, 2.4), (FLOOR + 0.1, 3.0), 1.5, IRON.toned(1.35))
    stair(
        s,
        (tu[1] + 1.1, -3.0, FLOOR),
        (tu[1] + 5.9, -3.0, 0.1),
        1.25,
        DECK,
        OXIDE_TIMBER,
        13,
    )
    s.box((tu[1], tu[1] + 1.2), (-3.75, -2.25), (FLOOR - 0.16, FLOOR), DECK, timber)
    for v in (-3.65, -2.35):
        s.box((tu[1] + 0.95, tu[1] + 1.15), (v - 0.1, v + 0.1), (0.0, FLOOR - 0.16), timber)


def _gantry(s: Scene) -> None:
    """The gantry tubs are pushed along from the heapstead to the landsale, where the coal sold by
    the cart load is tipped into a bay of old sleepers."""
    v, wide = 1.35, 2.2
    u0, u1 = -19.6, HEAPSTEAD_U[0] + 0.05
    timber = Paint((128, 106, 82), Stuff.TIMBER)
    count = 4
    us = [u0 + 0.4 + (u1 - u0 - 1.2) * k / (count - 1) for k in range(count)]
    legs(s, us, [v - wide / 2 + 0.2, v + wide / 2 - 0.2], FLOOR - 0.12, timber, 0.28)
    s.box((u0, u1), (v - wide / 2, v + wide / 2), (FLOOR - 0.12, FLOOR), DECK, timber)
    for side in (-0.31, 0.31):
        s.box(
            (u0 + 0.4, u1),
            (v + side - 0.04, v + side + 0.04),
            (FLOOR, FLOOR + 0.1),
            IRON.toned(1.7),
        )
    railing(s, [(u0 + 0.1, v + wide / 2), (u1, v + wide / 2)], FLOOR, timber)
    for k, u in enumerate((-9.6, -11.3, -13.0)):
        with s.placed(u, v, FLOOR + 0.08):
            tub(s, True, 3 + k)


def _wagons(s: Scene, standing: bool) -> None:
    """Chaldrons under the screens' spouts and full ones on the far siding, with the horse that draws
    them; nearer the pit only where its engine house leaves them room (`standing`)."""
    start = 2.4 if standing else -10.2
    end = partial(rails_end, standing=standing, moved=MOVED[standing])
    siding(s, (start + 0.4, end(TRACK)), TRACK)
    stop_block(s, start, TRACK)
    under = [(5.2, 0.46), (8.65, 0.40), (12.1, 0.16)]
    if not standing:
        under += [(-4.4, 0.45), (-7.85, 0.44)]
    for k, (u, load) in enumerate(under):
        with s.placed(u, TRACK, 0.14):
            chaldron(s, load, 2 + k, (1.0, 1.08, 0.94, 1.04, 0.98)[k])
    first = 4.6 if standing else -3.4
    siding(s, (first - 2.6, end(FAR_TRACK)), FAR_TRACK)
    stop_block(s, first - 3.0, FAR_TRACK)
    for k in range(3):
        with s.placed(first + 3.45 * k, FAR_TRACK, 0.14):
            chaldron(s, 0.46, 9 + k, (1.05, 0.96, 1.1)[k])
    ahead = first + 11.6
    with s.placed(ahead, FAR_TRACK, 0.1):
        horse(s, "grey", heavy=True)
        harness(s, heavy=True)
    for side in (-0.24, 0.24):
        s.rope(
            (ahead - 2.9, FAR_TRACK + side, 0.95),
            (ahead + 0.4, FAR_TRACK + 1.6 * side, 1.2),
            0.07,
            ROPE,
        )


def _landsale(s: Scene) -> None:
    """The bay of coal for carts, walled with old sleepers stood on end."""
    u0, u1, back = -19.2, -11.4, 5.4
    old = Paint((104, 84, 66), Stuff.BOARDS, 0.27)
    s.box((u0, u1), (back - 0.2, back), (0.0, 1.9), old)
    s.box((u1 - 0.2, u1), (back, back + 2.6), (0.0, 1.5), old)
    banked(s, (u0 + 0.6, u1 - 0.2), (back, back + 3.9), 1.75, seed=4)


def _stack(s: Scene, at: Flat) -> None:
    """The iron stack of the boiler's fire."""
    with s.placed(*at):
        s.box((-0.9, 0.9), (-0.9, 0.9), (0.0, 1.9), SETTING)
        iron_stack(s, STACK_HIGH, 0.46, bands=3, foot=1.9)


def _boiler(s: Scene) -> None:
    """The boiler that feeds the engine, out of doors in its bricks beside the house."""
    with s.placed(-20.5, -3.0):
        boiler(s, 6.4, 1.0)
    pipe(s, [(-20.5, -3.4, 3.2), (-20.5, -3.4, 4.6), (-18.0, -3.4, 4.6)], 0.16, sides=10)


def _life(s: Scene, standing: bool) -> None:
    """The people of the pit, its props of pine from the sawmill and the coalman at the bay."""
    people = [
        (2.6, 5.2, 150, ""),
        (10.4, 5.3, 200, "shovel"),
        (18.2 if standing else 10.2, 7.4, 180, ""),
    ]
    if not standing:
        people += [(-9.2, 6.0, 70, ""), (-15.0, 9.8, -60, "shovel")]
        with s.placed(-8.6, 10.2, 0.0, 176):
            coal_cart(s, 1)
    pitmen(s, people)
    with s.placed(*((11.4, -8.1) if standing else (11.2, 10.9)), 0.0, 0 if standing else 4):
        logs(s, 5.6, 5, 0.17, 5)


def build(s: Scene, standing: bool = False) -> None:
    """The colliery; `standing` with its long front down the picture, beside track, its engine house
    stands to one side of the shaft rather than behind it, so its wheels still show round."""
    with s.placed(*SHAFT, 0.0, -90.0 if standing else 0.0):
        _engine_house(s)
        _headgear(s)
    _heapstead(s)
    _wagons(s, standing)
    _life(s, standing)
    if standing:
        _stack(s, (-9.8, 5.0))
        return
    _stack(s, (-20.2, -8.2))
    _boiler(s)
    _gantry(s)
    _landsale(s)


def plumes(standing: bool) -> tuple[Plume, ...]:
    """The smoke of its boiler and the steam of its engine."""
    if standing:
        return (Plume((-9.8, 5.0, STACK_HIGH + 0.2), SMOKE, 10.5, 6.2, (0.7, 2.9), 1.0),)
    return (
        Plume((-20.2, -8.2, STACK_HIGH + 0.2), SMOKE, 10.5, 6.2, (0.7, 2.9), 1.0),
        Plume((-16.6, -4.6, 14.2), STEAM, 3.2, 3.2, (0.4, 1.3), 0.6),
    )


def ground(standing: bool) -> tuple[Worn, ...]:
    """The ground its work has worn bare and blackened."""
    if standing:
        return (
            Worn(EARTH, ((-6.0, 4.5, 17.0, 3.5, 7.4), (-4.0, -4.5, 17.0, -3.5, 5.4)), 1.9),
            Worn(
                DUST,
                ((3.0, TRACK, 24.0, TRACK, 2.1), (3.0, FAR_TRACK, 22.0, FAR_TRACK, 1.9)),
                1.1,
                0.95,
            ),
            Worn(BLACK_DUST, ((4.0, 1.6, 14.0, 1.8, 2.0),), 1.1, 0.85),
        )
    return (
        Worn(
            EARTH,
            (
                (-17.0, 6.0, 14.0, 6.0, 7.2),
                (-15.0, -3.0, 18.0, -2.0, 6.6),
                (-8.0, 10.0, 12.0, 10.0, 3.4),
            ),
            1.9,
        ),
        Worn(
            DUST,
            ((-9.0, TRACK, 24.0, TRACK, 2.1), (-5.5, FAR_TRACK, 22.0, FAR_TRACK, 1.9)),
            1.1,
            0.95,
        ),
        Worn(
            BLACK_DUST,
            ((4.0, 1.6, 14.0, 1.8, 2.0), (-18.0, 7.4, -12.0, 7.4, 2.6), spot(-20.5, 1.6, 1.6)),
            1.1,
            0.85,
        ),
    )
