"""The small oil refinery, built as a lit model in metres (railroads.ui.pixel.art.lit_scene): a
lamp oil works of the 1860s to 1880s, of the days of the first ones in Galicia, at Klęczany by Nowy
Sącz and at Chorkówka, laid out after Standard Oil's first works in Cleveland as photographed in
1889.

Five iron stills lie side by side in a bench of brick over their fires, each with a thin black
stack of its own. Their vapour goes over in thick bent pipes to wooden tanks of cold water on a
trestle, where it runs together into oil, and the oil settles in open tubs, the darker the heavier
it is, from black crude to straw. The crude waits in a squat black tank under a pale roof, and what
is made leaves in blue barrels on a dray.

u runs along the front of the works and v out from it towards the viewer, from the middle of the
hex."""

import itertools
import math
import random

from railroads.ui.pixel.art.harbour import (
    DARK_OAK,
    IRON,
    OAK,
    TARRED,
    WEATHERED,
    Wall,
    dray,
    handcart,
    person,
)
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.oil_parts import (
    AMBER,
    BLACK,
    BLACK_PLATES,
    BRASS,
    BROWN_OIL,
    CRUDE,
    RUSTY,
    SMOKE,
    STEAM,
    STRAW,
    Metal,
    Plume,
    Worn,
    barrel_stack,
    cone,
    iron_stack,
    ladder,
    oil,
    oil_barrel,
    pipe,
    ring_rail,
    riveted_tank,
    spot,
    standing_barrel,
    tank_stair,
    trestle,
    turned,
    valve,
)
from railroads.ui.pixel.art.station_parts import Sash, gabled, lantern, lay, opening, walls, window

BENCH_BRICK = Paint((150, 78, 58), Stuff.BRICK)
BENCH_TOP = Paint((124, 92, 74), Stuff.BRICK)
FIRE_BRICK = Paint((196, 140, 92), Stuff.BRICK)
STONE = Paint((168, 158, 142), Stuff.ASHLAR)
GLOW = Paint((216, 88, 26))
EMBER = Paint((252, 164, 62))
SOOT = Paint((36, 30, 30))
PALE_ROOF = Metal(Paint((206, 194, 166), Stuff.PLASTER), 0.0)
STAVES = Paint((158, 126, 86), Stuff.BOARDS, 0.28)
TUB_STAVES = Paint((146, 112, 76), Stuff.BOARDS, 0.24)
BOX_BOARDS = Paint((150, 124, 92), Stuff.PLANKS, 0.3)
DECK = Paint((150, 130, 102), Stuff.PLANKS, 0.28)
TREAD = Paint((150, 126, 94), Stuff.PLANKS, 0.2)
SHED_BOARDS = Paint((126, 98, 72), Stuff.BOARDS, 0.26)
SHINGLES = Paint((122, 106, 88), Stuff.SHINGLES)
WHITE_SASH = Sash(Paint((236, 232, 220)), (3, 2), sill=Paint((214, 206, 188)))
BLUE_DOOR = Paint((52, 92, 150), Stuff.BOARDS, 0.2)
COLD_WATER = Paint((98, 126, 124), Stuff.POOL, 0.5)
AMBER_PIPE = Metal(Paint((214, 148, 58)), 0.5)
COAL = Paint((42, 40, 44), Stuff.COAL)

EARTH = Paint((136, 112, 82), Stuff.EARTH)
CINDERS = Paint((92, 82, 74), Stuff.GRAVEL)
STAIN = Paint((44, 35, 30), Stuff.ASPHALT)

# The stills: the middle of each along u, how far out along v the bench and they reach, how high
# their middles lie and how thick they are.
STILLS = (-1.8, 3.1, 8.0, 12.9, 17.8)
PITCH = 4.9
BENCH: Flat = (-7.4, 2.0)
STILL_HIGH, STILL = 3.5, 1.75
BENCH_HIGH = 3.25
# How high the vapour pipes cross over, and where the condensers stand.
CROSSING = 9.2
CONDENSERS: Flat = (-18.0, -12.2)
DECK_HIGH, WATER_HIGH = 5.6, 7.9
# The crude tank and the tubs.
CRUDE_AT: Flat = (-18.4, -1.0)
CRUDE_OUT, CRUDE_HIGH = 8.0, 7.4
TUBS = ((-5.4, CRUDE, 0.74), (1.2, BROWN_OIL, 0.80), (7.8, AMBER, 0.86), (14.4, STRAW, 0.86))
TUBS_AT = 12.4


def _bench(s: Scene) -> None:
    """The brick bench the stills lie in: a front of fire doors, its top sloping up between the
    stills, buttresses between them and an iron rail along its head."""
    u0, u1 = STILLS[0] - PITCH / 2 - 0.5, STILLS[-1] + PITCH / 2 + 1.1
    v0, v1 = BENCH
    s.thing()
    s.box((u0 - 0.3, u1 + 0.3), (v0 - 0.3, v1 + 0.3), (0.0, 0.5), STONE)
    s.box((u0, u1), (v0, v1), (0.5, BENCH_HIGH), BENCH_BRICK, BENCH_TOP)
    front = Wall(s, (u0, v1), (u1, v1))
    for k, u in enumerate(STILLS):
        at = u - u0
        lay(front, opening(at, 0.5, 2.0, 1.5, 0.5, 0.24), FIRE_BRICK, 0.05)
        lay(front, opening(at, 0.5, 2.0, 1.5, 0.5), SOOT, 0.08)
        lay(front, opening(at, 0.62, 1.5, 1.1, 0.4), GLOW if k != 2 else IRON, 0.1)
        if k != 2:
            lay(front, opening(at, 0.7, 0.9, 0.7, 0.3), EMBER, 0.12)
        for side in (-0.78, 0.78):
            front.patch((at + side - 0.1, at + side + 0.1), (0.55, 1.7), IRON, 0.13)
        if k:
            pier = at - PITCH / 2
            front.block((pier - 0.42, pier + 0.42), (0.0, BENCH_HIGH + 0.2), 0.45, BENCH_BRICK)
            front.block(
                (pier - 0.5, pier + 0.5), (BENCH_HIGH + 0.2, BENCH_HIGH + 0.42), 0.55, STONE
            )


def _still(s: Scene, u: float) -> None:
    """One still: a long riveted boiler lying along v with a domed head, its front end bolted on
    round a manhole, and the dome its vapour rises from."""
    s.thing()
    v0, v1 = BENCH[0] + 0.5, BENCH[1] + 0.42
    pipe(s, [(u, v0, STILL_HIGH), (u, v1, STILL_HIGH)], STILL, BLACK, sides=28, ends=False)
    for v in (v0 + 1.6, v0 + 3.9, v0 + 6.2, v1 - 0.18):
        pipe(
            s,
            [(u, v - 0.13, STILL_HIGH), (u, v + 0.13, STILL_HIGH)],
            STILL + 0.07,
            BLACK.toned(1.25),
            sides=28,
        )
    ring = [(math.cos(2 * math.pi * k / 28), math.sin(2 * math.pi * k / 28)) for k in range(28)]
    for reach, out, paint in (
        (STILL + 0.04, 0.0, Paint((74, 69, 68))),
        (STILL * 0.82, 0.05, Paint((52, 48, 49))),
    ):
        s.face(_disc(u, STILL_HIGH, reach, v1 + out), paint, (0, 1, 0), (1, 0, 0))
    for wide, out, paint in ((0.98, 0.09, Paint((84, 78, 75))), (0.86, 0.13, Paint((58, 54, 54)))):
        s.face(_disc(u, STILL_HIGH, wide, v1 + out), paint, (0, 1, 0), (1, 0, 0))
    for z in (STILL_HIGH - 0.4, STILL_HIGH + 0.4):
        s.box((u - 1.3, u + 0.35), (v1 + 0.1, v1 + 0.2), (z - 0.07, z + 0.07), Paint((98, 90, 85)))
    s.face(_disc(u, STILL_HIGH, 0.2, v1 + 0.2), BRASS.paint, (0, 1, 0), (1, 0, 0))
    with s.thin():
        for c, n in ring[::2]:
            at_u, at_z = u + STILL * 0.91 * c, STILL_HIGH + STILL * 0.91 * n
            bolt = Paint((132, 124, 116))
            s.box((at_u - 0.07, at_u + 0.07), (v1, v1 + 0.1), (at_z - 0.07, at_z + 0.07), bolt)
    turned(
        s, [(STILL_HIGH + STILL * 0.8, 0.78), (6.3, 0.78), (6.55, 0.62)], BLACK, (u, -1.6), 16, IRON
    )


def _disc(u: float, z: float, wide: float, v: float, tall: float = 1.0) -> list[Vec]:
    """A round plate facing the viewer's side, `wide` from its middle to its rim along u and `tall`
    times that up."""
    turns = [2 * math.pi * k / 28 for k in range(28)]
    return [(u + wide * math.cos(t), v, z + wide * tall * math.sin(t)) for t in turns]


def _vapour_pipe(s: Scene, u: float) -> None:
    """The thick pipe carrying a still's vapour over to its condenser."""
    spots = [
        (u, -1.6, 6.3),
        (u, -1.6, CROSSING),
        (u, -14.6, CROSSING - 0.3),
        (u, -14.6, WATER_HIGH - 0.6),
    ]
    pipe(s, spots, 0.46, BLACK, bend=1.5, sides=14, flanges=(1.1, 5.4, 10.2), ends=False)


def _stacks(s: Scene) -> None:
    """The stills' stacks, one behind each, stayed with wires."""
    for k, u in enumerate(STILLS):
        with s.placed(u + PITCH / 2, -8.6, 0.0):
            s.box((-0.95, 0.95), (-0.95, 0.95), (0.0, 3.6), BENCH_BRICK)
            s.box((-1.05, 1.05), (-1.05, 1.05), (3.6, 3.85), STONE)
            iron_stack(s, 22.0 if k != 2 else 24.5, 0.56, BLACK, 3, 3.85)


def _condensers(s: Scene) -> None:
    """The condensers: an open wooden tank of cold water for each still, strapped with iron, in a
    row on a trestle of timber."""
    u0, u1 = STILLS[0] - 2.3, STILLS[-1] + 2.3
    v0, v1 = CONDENSERS
    s.thing()
    s.box((u0 - 0.6, u1 + 0.6), (v0 - 0.5, v1 + 1.5), (DECK_HIGH - 0.25, DECK_HIGH), DECK)
    posts = [u0 - 0.2 + (u1 - u0 + 0.4) * k / 8 for k in range(9)]
    for v in (v0, v1 + 1.2):
        s.box((u0 - 0.6, u1 + 0.6), (v - 0.16, v + 0.16), (DECK_HIGH - 0.65, DECK_HIGH - 0.25), OAK)
        for u in posts:
            s.box((u - 0.17, u + 0.17), (v - 0.17, v + 0.17), (0.0, DECK_HIGH - 0.65), OAK)
        for k, (a, b) in enumerate(itertools.pairwise(posts)):
            low, high = (0.6, DECK_HIGH - 0.9) if k % 2 else (DECK_HIGH - 0.9, 0.6)
            s.bar((a, v, low), (b, v, high), 0.16, OAK)
    for u in (u1 + 0.4,):
        s.bar((u, v0, 0.6), (u, v1 + 1.2, DECK_HIGH - 0.9), 0.16, OAK)
        s.bar((u, v1 + 1.2, 0.6), (u, v0, DECK_HIGH - 0.9), 0.16, OAK)
    for u in STILLS:
        s.thing()
        a, b = u - 2.05, u + 2.05
        top = WATER_HIGH + 0.45
        for wall_u, wall_v in (
            ((a, b), (v1 - 0.16, v1)),
            ((a, b), (v0, v0 + 0.16)),
            ((a, a + 0.16), (v0, v1)),
            ((b - 0.16, b), (v0, v1)),
        ):
            s.box(wall_u, wall_v, (DECK_HIGH, top), BOX_BOARDS)
        for at in (a + 0.45, u, b - 0.45):
            s.box((at - 0.1, at + 0.1), (v1, v1 + 0.12), (DECK_HIGH, top + 0.1), DARK_OAK)
        for z in (DECK_HIGH + 0.5, top - 0.5):
            s.box((a - 0.02, b + 0.02), (v1, v1 + 0.06), (z - 0.06, z + 0.06), IRON)
        for at in (v0 + 0.8, (v0 + v1) / 2, v1 - 0.8):
            s.box((b, b + 0.12), (at - 0.1, at + 0.1), (DECK_HIGH, top + 0.1), DARK_OAK)
        s.face(
            [
                (a + 0.1, v0 + 0.1, WATER_HIGH),
                (b - 0.1, v0 + 0.1, WATER_HIGH),
                (b - 0.1, v1 - 0.1, WATER_HIGH),
                (a + 0.1, v1 - 0.1, WATER_HIGH),
            ],
            COLD_WATER,
            (0, 0, 1),
            (1, 0, 0),
        )
    with s.thin():
        for a, b in itertools.pairwise(posts):
            for up in (0.55, 1.05):
                s.bar(
                    (a, v1 + 1.35, DECK_HIGH + up), (b, v1 + 1.35, DECK_HIGH + up), 0.1, WEATHERED
                )
        for u in posts:
            s.bar((u, v1 + 1.35, DECK_HIGH), (u, v1 + 1.35, DECK_HIGH + 1.1), 0.12, WEATHERED)


def _crude_tank(s: Scene) -> None:
    """The crude tank: squat and black, streaked with what ran over, under a low pale roof with a
    vent at its peak, a stair of planks winding up it."""
    with s.placed(*CRUDE_AT):
        riveted_tank(s, CRUDE_OUT, CRUDE_HIGH, BLACK_PLATES, PALE_ROOF, 2.0, sides=64, foot=STONE)
        turned(s, [(CRUDE_HIGH + 1.8, 0.75), (CRUDE_HIGH + 2.9, 0.75)], BLACK, sides=12)
        cone(s, 1.15, (CRUDE_HIGH + 2.9, CRUDE_HIGH + 3.5), BLACK.toned(1.3), 12)
        tank_stair(s, CRUDE_OUT + 0.05, (0.2, CRUDE_HIGH), (6.0, 84.0), TREAD, WEATHERED)
        with s.placed(
            CRUDE_OUT * 0.55 * math.cos(1.2), CRUDE_OUT * 0.55 * math.sin(1.2), CRUDE_HIGH + 0.9
        ):
            s.box((-0.5, 0.5), (-0.5, 0.5), (0.0, 0.5), IRON)


def _wash_tower(s: Scene) -> None:
    """The tower the lamp oil is washed in with acid and lye: a tall narrow tank of iron on posts,
    its foot a cone, a gallery round its head under a pointed roof."""
    with s.placed(-9.6, -18.6):
        r, low, high = 2.5, 4.4, 12.4
        for k in range(8):
            t = math.pi * (k + 0.5) / 4
            s.box(
                (2.3 * math.cos(t) - 0.17, 2.3 * math.cos(t) + 0.17),
                (2.3 * math.sin(t) - 0.17, 2.3 * math.sin(t) + 0.17),
                (0.0, low + 0.6),
                OAK,
            )
        turned(s, [(2.2, 0.35), (low, r)], RUSTY, sides=24)
        turned(
            s,
            [(low, r), (high, r)],
            Metal(Paint((92, 84, 80), Stuff.PLATES, 0.0, 1.6), 0.42),
            sides=24,
        )
        s.lathe([(high - 1.5, r + 1.1), (high - 1.3, r + 1.1)], DECK, DECK, sides=24)
        ring_rail(s, r + 1.0, high - 1.3, WEATHERED)
        s.thing()
        s.lathe([(high, r + 0.5), (high + 2.6, 0.0)], SHINGLES, sides=16)
        ladder(s, (r + 0.35, 0.0), (0.0, high - 1.3), 0.0, WEATHERED)


def _tub(s: Scene, u: float, colour: tuple[int, int, int], own: float) -> None:
    """One open tub of staves the oil settles in, full nearly to its rim."""
    with s.placed(u, TUBS_AT):
        r, high, level = 2.75, 1.5, 1.28
        s.lathe([(0.0, r), (high, r * 0.96)], TUB_STAVES, sides=32)
        for z in (0.28, 1.12):
            s.lathe([(z - 0.07, r * 0.99 + 0.05), (z + 0.07, r * 0.99 + 0.05)], IRON, sides=32)
        ring = [(math.cos(2 * math.pi * k / 32), math.sin(2 * math.pi * k / 32)) for k in range(32)]
        rim, inner = r * 0.96, r * 0.96 - 0.16
        for (a, b), (c, d) in zip(ring, [*ring[1:], ring[0]], strict=True):
            s.face(
                [
                    (rim * a, rim * b, high),
                    (rim * c, rim * d, high),
                    (inner * c, inner * d, high),
                    (inner * a, inner * b, high),
                ],
                TUB_STAVES.toned(1.12),
                (0, 0, 1),
            )
            s.face(
                [
                    (inner * a, inner * b, level),
                    (inner * c, inner * d, level),
                    (inner * c, inner * d, high),
                    (inner * a, inner * b, high),
                ],
                TUB_STAVES.toned(0.6),
                (-a, -b, 0.0),
            )
        s.face(
            [(inner * a, inner * b, level) for a, b in ring], oil(colour, own), (0, 0, 1), (1, 0, 0)
        )


def _tubs(s: Scene) -> None:
    """The row of tubs, a gangway of planks along behind them and the amber pipe that fills them,
    with a brass spout over each."""
    for u, colour, own in TUBS:
        _tub(s, u, colour, own)
    v = TUBS_AT - 3.5
    u0, u1 = TUBS[0][0] - 2.4, TUBS[-1][0] + 5.4
    s.box((u0, u1), (v - 0.6, v + 0.5), (1.12, 1.28), DECK)
    count = 10
    for k in range(count + 1):
        at = u0 + (u1 - u0) * k / count
        s.box((at - 0.1, at + 0.1), (v - 0.5, v + 0.4), (0.0, 1.12), OAK)
    pipe(
        s,
        [(u0 + 0.3, v - 0.85, 1.75), (u1, v - 0.85, 1.75), (u1, -9.0, 1.75), (u1, -9.0, 4.4)],
        0.2,
        AMBER_PIPE,
        sides=10,
        flanges=(3.0, 9.6, 16.2, 22.8),
    )
    for at in (u0 + 1.0, (u0 + u1) / 2 - 3.4, (u0 + u1) / 2 + 3.2, u1 - 2.0):
        trestle(s, (at, v - 0.85), 1.55, 0.5, 0.0)
    for u, _, _ in TUBS[1:]:
        pipe(
            s,
            [(u, v - 0.85, 1.75), (u, v - 0.2, 2.5), (u, v + 1.0, 2.3), (u, v + 1.3, 1.6)],
            0.15,
            BRASS,
            sides=8,
        )


def _crude_pipes(s: Scene) -> None:
    """The black pipe bringing crude from its tank to the stills, along over their heads, with a
    branch and a red valve for each."""
    z, v = 6.1, 0.9
    start = CRUDE_AT[0] + CRUDE_OUT - 0.2
    last = STILLS[-1] + 0.9
    spots = [
        (start, v, 0.95),
        (-6.6, v, 0.95),
        (-6.6, v, z),
        (last, v, z),
        (last, v, STILL_HIGH + STILL - 0.4),
    ]
    pipe(s, spots, 0.28, BLACK, bend=0.9, sides=12, flanges=(1.2, 3.0, 9.0, 13.4, 18.6, 23.0))
    valve(s, (-8.0, v, 0.95), 0.28)
    for u in STILLS[:-1]:
        pipe(s, [(u + 0.9, v, z), (u + 0.9, v, STILL_HIGH + STILL - 0.4)], 0.18, BLACK, sides=8)
        valve(s, (u + 0.9, v, z + 0.05), 0.2, 0.36)


def _receiving_house(s: Scene) -> None:
    """The receiving house, where the still man watches the oil come through glass: boards under
    shingles, a long window along its front and an amber pipe into it from the condensers."""
    s.thing()
    u, v = (21.6, 26.6), (-9.6, -4.4)
    s.box(u, v, (0.0, 0.45), STONE)
    s.box(u, v, (0.45, 3.7), SHED_BOARDS)
    front, end, _, _ = walls(s, u, v)
    window(front, 2.5, 1.35, 3.6, 1.5, WHITE_SASH)
    end.patch((1.0, 2.3), (0.45, 2.75), BLUE_DOOR, 0.06)
    window(end, 3.8, 1.35, 1.2, 1.3, Sash(Paint((236, 232, 220)), (2, 2)))
    gabled(s, u, v, (3.7, 5.9), SHINGLES, SHED_BOARDS, 0.5, 0.4, OAK, Paint((226, 220, 204)), 0.22)


def _barrels(s: Scene) -> None:
    """Barrels of lamp oil everywhere: stacked by the tubs, standing to be filled and going off on
    a dray."""
    with s.placed(23.6, 10.2, 0.02, 90):
        barrel_stack(s, 6, 4, 2)
    with s.placed(14.6, 21.4, 0.02, 90):
        barrel_stack(s, 5, 3, 2)
    rng = random.Random(4)
    for u, v in (
        (19.6, 15.6),
        (20.8, 16.2),
        (19.9, 16.9),
        (21.1, 17.4),
        (9.6, 18.6),
        (8.5, 19.2),
        (9.8, 19.9),
        (-9.4, 10.2),
        (-10.4, 11.2),
    ):
        with s.placed(u + rng.uniform(-0.1, 0.1), v + rng.uniform(-0.1, 0.1), 0.02):
            standing_barrel(s)

    def load(scene: Scene) -> None:
        for at in (-1.25, -0.1, 1.05):
            for side in (-0.42, 0.42):
                with scene.placed(at, side, 0.05, 0):
                    oil_barrel(scene, 1.05)
            with scene.placed(at + 0.1, 0.0, 0.62, 0):
                oil_barrel(scene, 1.05)

    with s.placed(-3.6, 19.8, 0.02, 34):
        dray(s, 0, load)


def _life(s: Scene) -> None:
    """The people of the works: stokers at the fires, a cooper rolling a barrel, a man with a rake
    by the tubs, and the coal they burn."""
    with s.placed(-6.6, 5.2):
        s.box((-1.7, 1.7), (-1.5, -1.32), (0.0, 1.3), OAK)
        for side in (-1.7, 1.7):
            s.box((side - 0.09, side + 0.09), (-1.5, 1.2), (0.0, 1.1), OAK)
        s.face(
            [(-1.6, -1.3, 1.25), (1.6, -1.3, 1.25), (1.5, 1.3, 0.05), (-1.5, 1.3, 0.05)],
            COAL,
            (0, 1.2, 2.6),
        )
    for u, v, turn, look in (
        (3.4, 4.6, -100, 0),
        (12.4, 4.4, -80, 1),
        (9.4, 5.4, 200, 2),
        (-2.4, 15.9, 30, 3),
        (17.6, 18.6, 150, 4),
        (21.2, 4.6, 120, 5),
        (4.6, 22.9, 190, 0),
        (-13.6, 10.6, 60, 2),
    ):
        with s.placed(u, v, 0.02, turn):
            person(s, look, look == 4)
    with s.placed(16.0, 5.0, 0.02, 200):
        handcart(s, lambda c: _coal_load(c))
    for u, v in ((-11.4, 7.6), (18.6, 8.4)):
        with s.placed(u, v):
            lantern(s, 4.2)


def _coal_load(s: Scene) -> None:
    s.lathe([(0.0, 0.62), (0.3, 0.45), (0.5, 0.0)], COAL, sides=8)


def _sump(s: Scene) -> None:
    """A pit of crude by its tank, black as a mirror, in a kerb of timber."""
    with s.placed(-17.0, 12.4, 0.0, 8):
        u, v, edge = 2.6, 1.7, 0.3
        for a, b in (
            ((-u - edge, u + edge), (v, v + edge)),
            ((-u - edge, u + edge), (-v - edge, -v)),
            ((-u - edge, -u), (-v, v)),
            ((u, u + edge), (-v, v)),
        ):
            s.box(a, b, (0.0, 0.42), TARRED)
        s.face(
            [(-u, -v, 0.24), (u, -v, 0.24), (u, v, 0.24), (-u, v, 0.24)],
            oil(CRUDE, 0.62),
            (0, 0, 1),
            (1, 0, 0),
        )
    pipe(s, [(-17.6, 7.2, 0.9), (-17.4, 10.6, 0.9), (-17.3, 11.6, 0.6)], 0.2, BLACK, sides=10)


def stills(s: Scene) -> None:
    """The small refinery."""
    _crude_tank(s)
    _wash_tower(s)
    _condensers(s)
    _stacks(s)
    _bench(s)
    for u in STILLS:
        _still(s, u)
        _vapour_pipe(s, u)
    _crude_pipes(s)
    _receiving_house(s)
    _tubs(s)
    _sump(s)
    _barrels(s)
    _life(s)


PLUMES = (
    Plume((STILLS[0] + PITCH / 2, -8.6, 22.2), SMOKE, 7.5, 4.8, (0.55, 2.3), 0.92),
    Plume((STILLS[2] + PITCH / 2, -8.6, 24.7), SMOKE, 8.5, 4.6, (0.55, 2.4), 0.88),
    Plume((STILLS[3] + PITCH / 2, -8.6, 22.2), SMOKE, 6.0, 4.2, (0.5, 1.9), 0.7),
    *(Plume((u + 0.5, -15.4, WATER_HIGH + 0.3), STEAM, 1.7, 3.4, (0.6, 1.1), 0.42) for u in STILLS),
)

GROUND = (
    Worn(
        EARTH,
        (
            (-20.0, 6.0, 16.0, 8.0, 8.5),
            (-12.0, 19.0, 15.0, 20.5, 5.0),
            (-2.0, -13.0, 22.0, -12.0, 6.0),
            (22.0, -4.0, 22.0, 12.0, 4.5),
            spot(*CRUDE_AT, 9.6),
            spot(-9.6, -18.6, 4.4),
        ),
        1.9,
    ),
    Worn(CINDERS, ((-7.0, 4.6, 20.0, 4.8, 3.2), (-2.0, -9.0, 20.0, -9.0, 2.6)), 1.5, 0.9),
    Worn(
        STAIN,
        (
            spot(-12.0, 6.4, 1.5),
            spot(-17.0, 12.4, 3.0),
            spot(-21.0, 9.6, 1.3),
            spot(-3.4, 16.4, 1.2),
            spot(3.0, 16.6, 0.9),
            spot(8.6, 6.4, 1.0),
        ),
        0.9,
        0.82,
    ),
)
