"""Ports (railroads.sim.ports) drawn as lit models (railroads.ui.pixel.art.lit_scene) in metres, at
the houses' scale, each filling the hexagon of its cell.

A port is put together on the map from pieces that fit whatever shore it has
(railroads.ui.pixel.scenery): its yard, paved out to the road along the edges it shares with land;
a quay along every edge water lies beyond, with its wall down to the water; and a paved corner
wherever two quays meet, for elsewhere the street runs out onto the quay there. What stands in it
is drawn apart from its ground, turned so its ships and cranes are at the quay it faces
(PORT_HEADINGS), and what stands along that quay and floats before it apart from the rest, so a
bridge across the water passes before that alone. A port facing the other way is the same model
the other way round (MIRRORED), so its tall buildings always stand behind its low ones.

Models are in metres from the middle of the cell: u out to the water the port faces, v along the
quay, towards the viewer, and z up from the quay, the water lying WATER below it."""

import math
import random
from collections.abc import Callable, Sequence
from functools import lru_cache, partial

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art import container_harbour, harbour, steam_harbour
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    Flat,
    Lighting,
    Paint,
    Part,
    Scene,
    Stuff,
    drawn,
    lit,
)
from railroads.ui.pixel.art.painter import Sprite

# The ways a port is drawn turned, its quay facing that way on the map, in degrees from the map's
# x axis: every way a cell beside it lies on hexes, and the ways the edges of a cell face.
PORT_HEADINGS = tuple(range(0, 360, 60))
# The headings drawn the other way round, so what is nearer the viewer stays so.
MIRRORED = (120, 180, 240)
# How a port facing each way is seen: its water to the side, before it or behind it.
SIDE, FRONT, BACK = "side", "front", "back"
SEEN = {0: SIDE, 180: SIDE, 60: FRONT, 120: FRONT, 240: BACK, 300: BACK}
# The edge of the cell, where the water begins, and of its yard, where the road along an edge of
# land does (railroads.ui.pixel.art.fillers.ROAD_EDGE), in metres from the cell's middle.
EDGE = CELL_METRES / 2
YARD = EDGE - 0.072 * CELL_METRES
# How far in from the water the long stones along the edge of a quay reach, and how far what
# stands by the water is drawn with the ships there (quayside): the cranes, not the buildings.
COPING, QUAYSIDE = 1.15, 12.0
WATER = -1.7
TAN30 = math.tan(math.pi / 6)

type Pixels = tuple[int, int]

SETTS = Paint((160, 154, 143), Stuff.SETTS)
WORN_SETTS = Paint((162, 154, 140), Stuff.SETTS, 0.42)
FLAGS = Paint((170, 162, 146), Stuff.ASHLAR)
GRANITE = Paint((194, 189, 176), Stuff.COPING)
QUAY_STONE = Paint((142, 136, 124), Stuff.QUAY)
SLABS = Paint((176, 174, 166), Stuff.CONCRETE, 5.0)
KERB = Paint((204, 202, 194), Stuff.COPING)
QUAY_CONCRETE = Paint((150, 148, 142), Stuff.QUAY)
ASPHALT = Paint((104, 104, 106), Stuff.ASPHALT)
YELLOW = Paint((232, 190, 56))
WHITE_LINE = Paint((232, 230, 220))
CLEAR_WATER = Paint((54, 108, 124), Stuff.WATER)
# How far out from a quay its own clear water runs, by how the quay is seen, over the grass and
# shallows the map draws along every shore: these reach a pixel of the map past the land, which is
# twice as deep as it is wide, and water lying low behind a quay is seen further out. The share of
# that over which it fades into the map's, and how many metres it fades over at a quay's ends.
CLEAR = {SIDE: 9.0, FRONT: 9.0, BACK: 18.0}
FADING, ASIDE = 0.5, 3.0


# Laying the ground.


def _hexagon(reach: float) -> list[Flat]:
    """The corners of a hexagon whose edges lie `reach` from the middle, one edge across u."""
    out = reach / math.cos(math.pi / 6)
    return [
        (out * math.cos(math.radians(60 * k + 30)), out * math.sin(math.radians(60 * k + 30)))
        for k in range(6)
    ]


def _cut(points: Sequence[Flat], nu: float, nv: float, far: float) -> list[Flat]:
    """What of a convex outline lies within `far` of the middle the way (nu, nv)."""
    out: list[Flat] = []
    for (u0, v0), (u1, v1) in zip(points, [*points[1:], points[0]], strict=True):
        a, b = u0 * nu + v0 * nv - far, u1 * nu + v1 * nv - far
        if a <= 0:
            out.append((u0, v0))
        if (a < 0 < b) or (b < 0 < a):
            t = a / (a - b)
            out.append((u0 + (u1 - u0) * t, v0 + (v1 - v0) * t))
    return out


def _within(points: Sequence[Flat], u: Flat, v: Flat) -> list[Flat]:
    """What of a convex outline lies over `u` by `v`."""
    (u0, u1), (v0, v1) = u, v
    cut = _cut(_cut(points, 1, 0, u1), -1, 0, -u0)
    return _cut(_cut(cut, 0, 1, v1), 0, -1, -v0)


def _ground(s: Scene, points: Sequence[Flat], paint: Paint, z: float = 0.0) -> None:
    """A flat piece of ground through `points`."""
    if len(points) < 3:
        return
    with s.lying(), s.shadeless():
        s.face([(u, v, z) for u, v in points], paint, (0, 0, 1), (1, 0, 0))


def _land(s: Scene, *pieces: Sequence[Flat]) -> None:
    """The land of the map round what a scene lays itself, through each of `pieces`: it hides the
    feet of what floats behind its edge."""
    with s.unseen():
        for points in pieces:
            if len(points) > 2:
                s.face([(u, v, -0.02) for u, v in points], SETTS, (0, 0, 1), (1, 0, 0))


def _open_water(s: Scene, v: Flat, clear: float, aside: float) -> None:
    """Clear water before a quay across u, from `v[0]` to `v[1]` along it, running `clear` metres
    out into the map's own and fading into it there and over `aside` metres at either end."""
    (v0, v1), out = v, EDGE + clear
    paint = Paint(CLEAR_WATER.colour, CLEAR_WATER.stuff, FADING * clear, aside)
    middle = (v0 + v1) / 2
    for end in (v0, v1):
        _ground(s, [(EDGE, end), (out, end), (out, middle), (EDGE, middle)], paint, WATER)


def _line(s: Scene, a: Flat, b: Flat, wide: float, paint: Paint, dash: float = 0.0) -> None:
    """A line painted on the ground from `a` to `b`, in dashes `dash` metres long if given."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    du, dv = (b[0] - a[0]) / long, (b[1] - a[1]) / long
    nu, nv = -dv * wide / 2, du * wide / 2
    pieces = [(0.0, long)]
    if dash:
        count = max(1, round(long / (2 * dash)))
        pieces = [(2 * dash * k, min(long, 2 * dash * k + dash)) for k in range(count)]
    for p, q in pieces:
        c, d = (a[0] + du * p, a[1] + dv * p), (a[0] + du * q, a[1] + dv * q)
        corners = [
            (c[0] - nu, c[1] - nv),
            (d[0] - nu, d[1] - nv),
            (d[0] + nu, d[1] + nv),
            (c[0] + nu, c[1] + nv),
        ]
        _ground(s, corners, paint, 0.02)


def _put(
    s: Scene,
    build: Callable[[Scene], None],
    u: float,
    v: float,
    turn: float = 0.0,
    z: float = 0.0,
    **how: float,
) -> None:
    with s.placed(u, v, z, turn, **how):
        build(s)


# An old harbour of timber and stone.


def _port(s: Scene, seen: str) -> None:
    """An old coasting harbour: a galeas at the quay under the jib of a treadwheel crane, a
    warehouse of oak frames and brick with its hoists, the harbour master's house and flag, an
    open shed of casks, fish stalls, timber stacked to dry, nets, boats on trestles and at a
    jetty, and carts, casks and sacks about the yard."""
    _ground(s, _hexagon(YARD), WORN_SETTS)
    _land(s, _hexagon(EDGE))
    ship, float_at = -3.4, EDGE + 3.7
    hold = ship - 2.4
    _put(s, harbour.galeas, float_at, ship, -90, WATER)
    # The crane turned so its jib is seen from the side, its hook over the hold.
    slew = {SIDE: 0.0, FRONT: -44.0, BACK: 36.0}[seen]
    reach = 11.0
    at = math.radians(slew)
    crane = float_at - 0.6 - reach * math.cos(at), hold - reach * math.sin(at)
    _put(s, partial(harbour.treadwheel_crane, reach=reach, load=_net_of_sacks), *crane, slew)
    _put(s, harbour.timber_warehouse, 1.0, -18.8)
    _put(s, harbour.harbour_house, -20.6, -7.6, -90)
    _put(
        s,
        partial(
            harbour.flagstaff,
            high=9.5,
            colours=(Paint((44, 84, 138)), Paint((236, 232, 222)), Paint((44, 84, 138))),
            long=2.4,
        ),
        -13.4,
        1.4,
    )
    _put(s, harbour.open_shed, -22.6, 8.8, -90)
    for k, v in enumerate((5.4, 7.2, 9.0)):
        _put(s, partial(harbour.barrels, count=3, rows=3 if k != 1 else 2), -23.4, v, 90)
    _put(s, partial(harbour.crate, size=1.2), -21.2, 11.6)
    _put(s, partial(harbour.crate, size=1.4, tone=0.9), -22.8, 11.9)
    # The timber yard.
    for u, v, turn, high in ((-14.6, 20.6, 4, 1.6), (-14.2, 23.6, 3, 1.0), (-6.2, 25.6, -2, 1.3)):
        _put(s, partial(harbour.planks, long=6.4, wide=1.9, high=high), u, v, turn)
    _put(s, partial(harbour.logs, long=6.6, count=4), -5.4, 21.2, 2)
    _put(s, partial(harbour.upturned_boat, paint=harbour.TARRED), 5.0, 24.4, -14)
    _put(s, harbour.net_rack, 12.2, 22.0, -24)
    # The fish market by the jetty.
    for k, (u, v) in enumerate(((17.6, 16.4), (21.4, 13.6), (17.0, 11.4))):
        _put(s, partial(harbour.fish_stall, stripe=k), u, v, -32)
    # Goods on their way between the ship and the warehouse.
    _put(s, partial(harbour.dray, look=0, load=_casks), 9.4, 1.0, -14)
    _put(s, partial(harbour.dray, look=2, load=_cases), -6.4, 10.8, 168)
    _put(s, partial(harbour.sacks, across=4, deep=3, tiers=3), 14.6, -11.4, 12)
    for u, v, z, size, tone in (
        (11.4, -15.6, 0.0, 1.3, 1.0),
        (11.6, -17.3, 0.0, 1.1, 0.88),
        (11.2, -15.9, 1.3, 0.9, 1.08),
        (13.0, -16.4, 0.0, 1.0, 0.95),
    ):
        _put(s, partial(harbour.crate, size=size, tone=tone), u, v, 10 * size, z)
    for du, dv in ((0.0, 0.0), (0.8, 0.2), (0.3, 0.85), (1.1, 1.0), (-0.5, 0.75)):
        _put(s, harbour.barrel, 31.0 + du, 4.4 + dv)
    _put(s, partial(harbour.barrels, count=4, rows=2), 28.6, 8.2, 90)
    for u, v, z, size, tone in (
        (25.8, 5.6, 0.0, 1.2, 1.0),
        (27.2, 5.4, 0.0, 1.0, 0.9),
        (25.9, 7.0, 0.0, 1.0, 1.1),
        (26.0, 5.7, 1.2, 0.8, 1.05),
    ):
        _put(s, partial(harbour.crate, size=size, tone=tone), u, v, 8 * size, z)
    _put(
        s,
        partial(harbour.handcart, load=partial(harbour.sacks, across=1, deep=1, tiers=1)),
        2.4,
        -8.0,
        200,
    )
    for u, v in ((31.6, 14.2), (32.4, 13.4), (31.9, 12.7), (32.6, 14.4)):
        _put(s, harbour.lobster_pot, u, v, 40 * v)
    _put(s, harbour.rope_coil, 33.4, 9.4)
    _put(s, harbour.rope_coil, 33.2, -14.6)
    for v in (-16.4, 10.8):
        _put(s, harbour.lamp, 32.4, v)
    _put(s, harbour.pump, -6.6, 1.2)
    for k, (u, v, turn) in enumerate(
        (
            (24.2, 0.6, 160),
            (32.8, 1.8, 10),
            (16.6, -8.6, 120),
            (4.6, -10.4, -80),
            (-15.4, -5.2, 20),
            (19.6, 18.4, 60),
            (-10.0, 18.6, 200),
            (29.8, 15.4, -20),
            (14.6, 13.4, 10),
            (23.4, 16.2, 150),
            (-7.6, 2.6, -40),
        )
    ):
        _put(s, partial(harbour.person, look=k, load=k in (2, 3)), u, v, turn)
    _put(s, partial(harbour.tree, high=9.0, seed=4), -10.6, -23.0)
    _put(s, partial(harbour.tree, high=7.4, seed=9, leaves=(104, 132, 62)), -26.4, -15.4)
    _put(s, partial(harbour.tree, high=7.8, seed=12, leaves=(98, 128, 60)), 13.2, -22.0)
    # The jetty with the harbour's own boats.
    with s.placed(EDGE, 13.8):
        harbour.jetty(s, 11.0, 2.2, WATER)
        with s.placed(12.4, 0.0):
            harbour.pile_cluster(s, 1.5, WATER - 0.2)
    _put(s, partial(harbour.rowing_boat, paint=Paint((66, 108, 128))), EDGE + 5.6, 16.6, 3, WATER)
    _put(s, partial(harbour.rowing_boat, paint=Paint((150, 62, 48))), EDGE + 7.4, 11.4, -176, WATER)


def _net_of_sacks(s: Scene) -> None:
    harbour.sacks(s, 2, 2, 2, 8)


def _casks(s: Scene) -> None:
    for u in (-1.2, 0.0, 1.2):
        _put(s, partial(harbour.barrels, count=2), u, 0.0)
    _put(s, harbour.barrel_lying, 0.0, 0.0, 0.0, 0.6)


def _cases(s: Scene) -> None:
    for u, v, z, size in (
        (-1.2, 0.0, 0.0, 1.2),
        (0.2, 0.1, 0.0, 1.1),
        (1.3, -0.1, 0.0, 0.9),
        (-0.5, 0.0, 1.15, 0.9),
    ):
        _put(s, partial(harbour.crate, size=size), u, v, 6 * u, z)


# A harbour of the age of steam.


def _big_port(s: Scene, seen: str) -> None:
    """A merchant harbour of the age of steam: a steam coaster at the quay with a lighter and a
    tug beside her, two slewing cranes on portals over the quay's railway, a warehouse of brick
    with its hoists and green copper roof along the back and another down the side, the dock
    office under its clock, the harbour light, wagons loading, coal in bays and cargo about."""
    _ground(s, _hexagon(YARD), SETTS)
    _land(s, _hexagon(EDGE))
    beam = EDGE + 4.6
    _put(s, steam_harbour.steam_coaster, beam, 0.0, 90, WATER)
    _put(s, steam_harbour.lighter, beam + 7.0, 8.4, 92, WATER)
    _put(s, steam_harbour.tug, beam + 8.4, -13.0, -84, WATER)
    # The railway along the quay under the cranes, and the one along the warehouse.
    track = 30.2
    _put(s, partial(steam_harbour.rails, long=33.5), track, 0.0, 90)
    _put(s, partial(steam_harbour.rails, long=36.5), -9.8, 2.4, 90)
    for v in (-17.2, 17.0):
        _put(s, steam_harbour.buffer_stop, track, v, 90 if v > 0 else -90)
    _put(s, steam_harbour.buffer_stop, -9.8, 21.0, 90)
    for rail in (track - 2.8, track + 2.8):
        _line(s, (rail, -16.0), (rail, 16.0), 0.34, steam_harbour.GROOVE)
        _line(s, (rail, -16.0), (rail, 16.0), 0.14, steam_harbour.RAIL)
    for v, kind, load in {
        SIDE: ((-4.6, "van", None), (2.8, "open", _bales_in_wagon), (13.6, "van", None)),
        FRONT: ((-12.6, "van", None), (3.0, "open", _bales_in_wagon)),
        BACK: ((-6.4, "van", None), (6.2, "open", _bales_in_wagon), (13.6, "van", None)),
    }[seen]:
        _put(s, partial(steam_harbour.wagon, kind=kind, load=load), track, v, 90)
    for v, kind, load in (
        (-9.4, "van", None),
        (-1.8, "van", None),
        (5.8, "open", _cases),
        (13.4, "open", steam_harbour.coal_load),
    ):
        _put(s, partial(steam_harbour.wagon, kind=kind, load=load), -9.8, v, 90)
    # Where the cranes stand along the quay and how they are turned, their hooks over the holds.
    (aft, aft_slew), (fore, fore_slew) = {
        SIDE: ((-12.4, 6.0), (8.4, -10.0)),
        FRONT: ((-3.8, -38.0), (9.6, -14.0)),
        BACK: ((-12.4, 10.0), (-0.4, 34.0)),
    }[seen]
    for v, slew, hook, load in (
        (aft, aft_slew, 7.6, _sling_of_bales),
        (fore, fore_slew, 9.4, _sling_of_cases),
    ):
        _put(
            s,
            partial(steam_harbour.portal_crane, slew=slew, load=load, hook=hook),
            track,
            v,
        )
    floors = 4 if seen == BACK else 5
    _put(
        s,
        partial(steam_harbour.brick_warehouse, long=27.0, deep=12.0, floors=floors),
        -20.9,
        -0.6,
        90,
    )
    _put(s, partial(steam_harbour.brick_warehouse, long=15.5, deep=9.6, floors=3), 0.6, -21.4)
    _put(s, steam_harbour.dock_office, 17.6, -16.6, 0)
    _put(s, steam_harbour.harbour_light, 33.6, 14.4)
    # Coal in its bays and what waits to be shipped.
    _put(s, partial(steam_harbour.coal_bay, long=7.0, deep=5.0), -1.4, 22.6, 0)
    _put(s, partial(steam_harbour.coal_bay, long=6.0, deep=5.0, paint=ORE), 5.8, 22.6, 0)
    _put(s, partial(steam_harbour.covered, long=6.4, wide=3.4, high=2.3), 18.0, 13.2, 62)
    _put(
        s,
        partial(
            steam_harbour.covered,
            long=5.2,
            wide=3.2,
            high=2.0,
            paint=Paint((122, 104, 78), Stuff.CANVAS),
        ),
        13.6,
        16.8,
        62,
    )
    _put(s, partial(steam_harbour.bales, across=4, deep=3, tiers=3), 21.6, 2.4, 90)
    _put(s, partial(steam_harbour.bales, across=3, deep=2, tiers=2, seed=6), 21.4, -4.4, 84)
    _put(s, partial(harbour.planks, long=7.0, wide=2.0, high=1.7), 15.4, 7.2, 88)
    for u, v, z, size, tone in (
        (25.2, 11.0, 0.0, 1.4, 1.0),
        (25.4, 12.7, 0.0, 1.2, 0.9),
        (23.6, 11.6, 0.0, 1.2, 1.08),
        (25.1, 11.3, 1.4, 1.0, 1.05),
    ):
        _put(s, partial(harbour.crate, size=size, tone=tone), u, v, 8 * size, z)
    for du, dv in ((0.0, 0.0), (0.8, 0.2), (0.3, 0.85), (1.1, 1.0), (-0.5, 0.75), (0.5, 1.7)):
        _put(s, harbour.barrel, 9.6 + du, -11.0 + dv)
    _put(s, partial(harbour.dray, look=1, load=_bales_on_dray), 7.4, 4.4, 14)
    _put(s, partial(harbour.dray, look=0, load=_casks), 2.4, 12.6, 188)
    _put(s, partial(harbour.dray, look=2, load=_cases), 9.8, -6.0, 172)
    _put(
        s,
        partial(harbour.handcart, load=partial(harbour.sacks, across=1, deep=1, tiers=1)),
        17.6,
        -3.4,
        40,
    )
    for v in (-15.4, 0.4, 19.6):
        _put(s, harbour.lamp, 24.6 if v < 19 else -3.0, v if v < 19 else 18.0)
    for k, (u, v, turn) in enumerate(
        (
            (25.6, -0.6, 160),
            (34.2, 5.4, 10),
            (18.6, -8.0, 120),
            (3.6, -13.6, -80),
            (-13.0, 8.4, 20),
            (12.4, 11.2, 60),
            (3.0, 19.0, 200),
            (34.0, -4.6, -20),
            (20.8, 8.4, 10),
            (-5.4, -4.6, 150),
            (27.6, -13.6, -40),
            (-5.8, 15.6, 80),
        )
    ):
        _put(s, partial(harbour.person, look=k, load=k in (2, 3, 8)), u, v, turn)


ORE = Paint((138, 78, 54), Stuff.COAL)


def _bales_in_wagon(s: Scene) -> None:
    _put(s, partial(steam_harbour.bales, across=4, deep=2, tiers=2, seed=3), 0.0, 0.0, 0.0, 0.2)


def _bales_on_dray(s: Scene) -> None:
    steam_harbour.bales(s, 2, 2, 2, 7)


def _sling_of_bales(s: Scene) -> None:
    steam_harbour.bales(s, 2, 2, 1, 5)


def _sling_of_cases(s: Scene) -> None:
    for u, v, z, size in ((-0.55, 0.0, 0.0, 1.0), (0.55, 0.0, 0.0, 1.0), (0.0, 0.0, 1.0, 0.8)):
        _put(s, partial(harbour.crate, size=size), u, v, 0.0, z)


# A container terminal round a dock.

# Where the mega port's dock lies in its yard, along u from its head out to the open water and
# along v: cut into the cell so a ship far longer than its quay is wide lies half within it.
DOCK_HEAD = -20.0
DOCK: Flat = (-3.0, 14.6)


def _mega_port(s: Scene, seen: str) -> None:
    """A container terminal round a dock cut into its yard: a feeder ship lying in it under two
    gantry cranes that reach over her from the far side, containers in blocks behind them and on
    the near quay, straddle carriers and lorries in painted lanes, masts of floodlights and the
    harbour's control tower at the dock's head."""
    yard = _hexagon(YARD)
    near, far = DOCK[1], DOCK[0]
    _ground(s, _within(yard, (-50.0, DOCK_HEAD), (-50.0, 50.0)), ASPHALT)
    _ground(s, _within(yard, (DOCK_HEAD, 50.0), (-50.0, far - 20.0)), ASPHALT)
    _ground(s, _within(yard, (DOCK_HEAD, 50.0), (far - 20.0, far)), SLABS)
    _ground(s, _within(yard, (DOCK_HEAD, 50.0), (near, near + 4.6)), SLABS)
    _ground(s, _within(yard, (DOCK_HEAD, 50.0), (near + 4.6, 50.0)), ASPHALT)
    _land(
        s,
        _within(_hexagon(EDGE), (-50.0, DOCK_HEAD), (-50.0, 50.0)),
        _within(_hexagon(EDGE), (DOCK_HEAD, 50.0), (-50.0, far)),
        _within(_hexagon(EDGE), (DOCK_HEAD, 50.0), (near, 50.0)),
    )
    _dock(s, seen)
    _put(s, container_harbour.feeder_ship, DOCK_HEAD + 41.2, (near + far) / 2, 0, WATER)
    # The cranes on the far side, over the ship.
    for u, trolley, hung, colour in ((-3.8, 13.0, 21.0, 3), (13.4, 5.6, 14.4, 1)):
        _put(
            s,
            partial(
                container_harbour.gantry, reach=29.0, trolley=trolley, hung=hung, colour=colour
            ),
            u,
            far - 3.0,
            90,
        )
    for rail, end in ((far - 3.0, 27.0), (far - 18.0, 22.6)):
        _line(s, (-17.0, rail), (end, rail), 0.5, steam_harbour.GROOVE)
        _line(s, (-17.0, rail), (end, rail), 0.2, steam_harbour.RAIL)
    for v, end in ((far - 6.4, 27.0), (far - 10.6, 27.0), (far - 14.8, 24.0)):
        _line(s, (-17.5, v), (end, v), 0.22, WHITE_LINE, 2.0)
    # Blocks of containers, in rows shorter the nearer the railing.
    forty, twenty = container_harbour.FORTY, container_harbour.TWENTY
    for u, v, tiers, long in (
        (-6.3, -24.9, 4, forty),
        (6.3, -24.9, 3, forty),
        (-3.2, -27.6, 3, forty),
        (6.1, -27.6, 2, twenty),
        (-0.2, -30.3, 2, twenty),
        (-13.6, 20.9, 2, forty),
        (14.6, 20.9, 2, twenty),
        (-10.2, 23.7, 2, forty),
        (2.3, 23.7, 1, forty),
        (12.0, 23.7, 1, twenty),
        (-5.4, 26.5, 1, forty),
        (4.0, 26.5, 2, twenty),
        (-0.6, 29.2, 1, twenty),
    ):
        seed = round(u * 7 + v * 13)
        _put(s, partial(container_harbour.stack, rows=(tiers,), seed=seed, long=long), u, v)
        _slot(s, u, v, long)
    _put(s, partial(container_harbour.straddle_carrier, colour=2), 1.6, 18.6, 0)
    _put(s, partial(container_harbour.straddle_carrier, colour=0), -13.4, -10.2, 180)
    _put(
        s,
        partial(container_harbour.lorry, colour=4, cab=Paint((226, 224, 214), Stuff.STEEL)),
        6.6,
        -9.4,
        180,
    )
    _put(
        s,
        partial(container_harbour.lorry, colour=8, cab=Paint((196, 60, 44), Stuff.STEEL)),
        8.4,
        -13.8,
        0,
    )
    _put(
        s,
        partial(container_harbour.lorry, colour=5, cab=Paint((52, 92, 150), Stuff.STEEL)),
        -24.4,
        4.6,
        90,
    )
    _put(s, container_harbour.control_tower, -24.2, -10.6, -90)
    _put(s, container_harbour.gatehouse, -25.2, 14.6, 90)
    _line(s, (-28.4, 2.0), (-28.4, 14.0), 0.22, WHITE_LINE, 1.6)
    _line(s, (-21.4, -4.0), (-21.4, 22.0), 0.24, YELLOW)
    for u, v in ((-21.2, 18.2), (22.6, 18.0), (-15.4, -24.0), (25.4, -17.2)):
        _put(s, container_harbour.light_mast, u, v)
    for u, v, turn, paint in (
        (-18.0, -19.4, 70, Paint((214, 172, 58), Stuff.STEEL)),
        (-17.6, -16.6, 74, Paint((228, 226, 218), Stuff.STEEL)),
        (21.6, 16.2, 170, Paint((62, 104, 156), Stuff.STEEL)),
    ):
        _put(s, partial(container_harbour.van, paint=paint), u, v, turn)
    for k in range(6):
        for v in (far - 0.9, near + 0.9):
            u = -15.0 + 9.4 * k
            if v > 0 and u > 27:
                continue
            _put(s, container_harbour.big_bollard, u, v)
    for k, (u, v, turn) in enumerate(
        ((10.4, 16.6, 60), (-4.6, -6.6, 200), (24.6, -6.0, 30), (-22.4, 2.0, 10))
    ):
        _put(s, partial(harbour.person, look=(1, 4, 1, 4)[k]), u, v, turn)


def _slot(s: Scene, u: float, v: float, long: float) -> None:
    """The white lines a container's place in the yard is marked out with."""
    half, wide = long / 2 + 0.12, container_harbour.WIDE / 2 + 0.1
    for side in (-wide, wide):
        _line(s, (u - half, v + side), (u + half, v + side), 0.12, WHITE_LINE)
    for end in (-half, half):
        _line(s, (u + end, v - wide), (u + end, v + wide), 0.12, WHITE_LINE)


def _dock(s: Scene, seen: str) -> None:
    """The mega port's dock: its water running out into the map's own past the quay, its walls
    under copings with a yellow line along them, and rubber fenders and ladders down them."""
    v0, v1 = DOCK
    _ground(s, [(DOCK_HEAD, v0), (EDGE, v0), (EDGE, v1), (DOCK_HEAD, v1)], CLEAR_WATER, WATER)
    _open_water(s, (v0, v1), CLEAR[seen], ASIDE / 2)
    with s.lying():
        s.face(
            [(DOCK_HEAD, v0, WATER), (EDGE, v0, WATER), (EDGE, v0, 0.0), (DOCK_HEAD, v0, 0.0)],
            QUAY_CONCRETE,
            (0, 1, 0),
        )
        s.face(
            [
                (DOCK_HEAD, v1, WATER),
                (DOCK_HEAD, v0, WATER),
                (DOCK_HEAD, v0, 0.0),
                (DOCK_HEAD, v1, 0.0),
            ],
            QUAY_CONCRETE,
            (1, 0, 0),
        )
        for k in range(8):
            u = DOCK_HEAD + 4.0 + 7.2 * k
            s.box(
                (u - 0.7, u + 0.7), (v0, v0 + 0.55), (WATER + 0.25, -0.12), container_harbour.TYRE
            )
        for v in (v0 + 3.6, v1 - 3.6):
            s.box(
                (DOCK_HEAD, DOCK_HEAD + 0.55),
                (v - 0.7, v + 0.7),
                (WATER + 0.25, -0.12),
                container_harbour.TYRE,
            )
    wide = 1.0
    for corners in (
        [(DOCK_HEAD - wide, v0 - wide), (EDGE, v0 - wide), (EDGE, v0), (DOCK_HEAD, v0)],
        [
            (DOCK_HEAD - wide, v0 - wide),
            (DOCK_HEAD, v0),
            (DOCK_HEAD, v1),
            (DOCK_HEAD - wide, v1 + wide),
        ],
        [(DOCK_HEAD, v1), (EDGE, v1), (EDGE, v1 + wide), (DOCK_HEAD - wide, v1 + wide)],
    ):
        _ground(s, corners, KERB, 0.012)
    edge = wide + 0.35
    _line(s, (DOCK_HEAD - edge, v0 - edge), (EDGE - 1.2, v0 - edge), 0.3, YELLOW)
    _line(s, (DOCK_HEAD - edge, v0 - edge), (DOCK_HEAD - edge, v1 + edge), 0.3, YELLOW)
    _line(s, (DOCK_HEAD - edge, v1 + edge), (EDGE - 1.2, v1 + edge), 0.3, YELLOW)


_BUILT: dict[str, Callable[[Scene, str], None]] = {
    "port": _port,
    "big_port": _big_port,
    "mega_port": _mega_port,
}


# The quays along the edges of a port's cell.

# What each kind of port paves its quays with, edges them and faces their walls with.
QUAYS = {
    "port": (FLAGS, GRANITE, QUAY_STONE),
    "big_port": (SETTS, GRANITE, QUAY_STONE),
    "mega_port": (SLABS, KERB, QUAY_CONCRETE),
}


def _quay(s: Scene, kind: str, heading: int) -> None:
    """The quay of a kind of port along the edge of its cell across u: paved between the yard and
    the water, short of the streets that run out at its ends, a coping of long stones out to the
    cell's corners, its wall and clear water at the foot of it."""
    paving, coping, wall = QUAYS[kind]
    inner, outer = YARD - 0.25, EDGE - COPING
    half = [(2 * YARD - u) * TAN30 for u in (inner, outer)]
    _ground(s, [(inner, -half[0]), (outer, -half[1]), (outer, half[1]), (inner, half[0])], paving)
    reach = [u * TAN30 for u in (outer, EDGE)]
    corners = [(outer, -reach[0]), (EDGE, -reach[1]), (EDGE, reach[1]), (outer, reach[0])]
    with s.lying(), s.shadeless():
        s.face([(u, v, 0.01) for u, v in corners], coping, (0, 0, 1), (0, 1, 0))
    _land(s, _hexagon(EDGE))
    _open_water(s, (-reach[1], reach[1]), CLEAR[SEEN[heading]], ASIDE)
    with s.lying():
        a, b = (EDGE, reach[1]), (EDGE, -reach[1])
        s.face([(*a, WATER), (*b, WATER), (*b, 0.0), (*a, 0.0)], wall, (1, 0, 0))
        _moorings(s, kind)


def _moorings(s: Scene, kind: str) -> None:
    """What a quay's edge carries: posts or bollards to moor at, timbers or rubber for ships to
    lie against, and ladders."""
    if kind == "mega_port":
        _line(s, (EDGE - 1.6, -15.0), (EDGE - 1.6, 15.0), 0.3, YELLOW)
        for k in range(4):
            _put(s, container_harbour.big_bollard, EDGE - 0.75, -13.5 + 9.0 * k)
        for k in range(6):
            v = -17.0 + 6.8 * k
            s.box(
                (EDGE, EDGE + 0.5), (v - 0.8, v + 0.8), (WATER + 0.2, -0.1), container_harbour.TYRE
            )
    elif kind == "big_port":
        for k in range(5):
            _put(s, harbour.bollard, EDGE - 0.6, -15.2 + 7.6 * k)
        for k in range(7):
            v = -18.0 + 6.0 * k
            s.box((EDGE, EDGE + 0.32), (v - 0.2, v + 0.2), (WATER, 0.0), harbour.TARRED)
    else:
        for k in range(5):
            _put(s, harbour.mooring_post, EDGE - 0.62, -15.2 + 7.6 * k)
        for k in range(9):
            v = -18.0 + 4.5 * k
            s.box((EDGE, EDGE + 0.3), (v - 0.17, v + 0.17), (WATER, 0.02), harbour.TARRED)
    for v in (-9.6, 8.6):
        for side in (-0.3, 0.3):
            s.box(
                (EDGE, EDGE + 0.12), (v + side - 0.04, v + side + 0.04), (WATER, 0.2), harbour.IRON
            )
        for rung in range(5):
            z = WATER + 0.2 + rung * 0.34
            s.box((EDGE + 0.04, EDGE + 0.12), (v - 0.3, v + 0.3), (z, z + 0.06), harbour.IRON)


def _corner(s: Scene, kind: str, heading: int) -> None:
    """The paving in the corner of a port's cell between the edge across u and the next one, where
    quays run along both, with piles guarding the corner itself, and the clear water that joins
    what each quay has before it."""
    paving = QUAYS[kind][0]
    outer = EDGE - COPING + 0.1
    side = (2 * YARD - outer) * TAN30 - 0.2
    _ground(
        s,
        [
            (YARD - 0.2, YARD * TAN30 - 0.4),
            (outer, side),
            (outer, outer * TAN30),
            _turned(outer, -side, 60),
        ],
        paving,
    )
    _land(s, _hexagon(EDGE))
    first, second = (CLEAR[SEEN[way % 360]] for way in (heading, heading + 60))
    for clear, other, turn, side in ((first, second, 0, 1), (second, first, 60, -1)):
        paint = Paint(CLEAR_WATER.colour, CLEAR_WATER.stuff, FADING * clear, ASIDE)
        out, begun = EDGE + clear, EDGE * TAN30 - 2 * ASIDE
        # Where the two quays' waters end together, out from the corner.
        meeting = (EDGE + other - out / 2) / math.cos(math.pi / 6)
        water = ((EDGE, begun), (out, begun), (out, meeting), (EDGE, EDGE * TAN30))
        corners = [(*_turned(u, v * side, turn), WATER) for u, v in water]
        with s.lying(), s.shadeless():
            s.face(corners, paint, (0, 0, 1), (*_turned(1, 0, turn), 0))
    with s.lying(), s.placed(EDGE + 0.2, (EDGE + 0.2) * TAN30):
        harbour.pile_cluster(s, 0.9, WATER)


def _end(s: Scene, kind: str, heading: int, side: int) -> None:
    """The boulders tipped round the end of a quay across u where no other quay meets it, at its
    end towards +v for a `side` of 1 and -v for -1: heaped against the foot of its wall and round
    the corner, thinning out along the bank the next cell's land begins with."""
    rng = random.Random(len(kind) * 7 + heading + side)
    corner = EDGE * TAN30
    beside = [(u + EDGE, v + side * EDGE * math.sqrt(3)) for u, v in _hexagon(EDGE)]
    _land(s, _hexagon(EDGE), beside)
    with s.lying():
        for k in range(26):
            t = rng.random() ** 1.5
            z = WATER
            if k % 3 == 0:
                u = EDGE + rng.uniform(0.4, 1.9)
                v = corner - 4.2 * t
            else:
                # Along the bank the stones climb to lie on the shelving shore.
                z = WATER * (1 - 0.8 * t)
                along, out = 9.0 * t - 0.4, rng.uniform(-1.5, 1.5) * (1 - 0.6 * t)
                u = EDGE + along * math.cos(math.pi / 6) + out * 0.5 + 0.5
                v = corner + along * 0.5 - out * math.cos(math.pi / 6)
            size = rng.uniform(0.4, 1.15) * (1.0 - 0.35 * t)
            _put(
                s,
                partial(harbour.boulder, size=size, seed=k + 40 * side),
                u,
                v * side,
                0.0,
                z,
            )


def _turned(u: float, v: float, degrees: float) -> Flat:
    c, n = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return u * c - v * n, u * n + v * c


# The sprites.

# The kinds of port, by the sprites of what stands in them.
KINDS = tuple(_BUILT)
# Where a quay's sprite and a corner's are anchored, in whole art pixels across and down from the
# pixel nearest the cell's middle, so every piece of a port shares one grid of pixels with the
# rest at every zoom: on the quay itself, by the way its edge faces.
QUAY_ANCHORS = {
    heading: (
        round(PIXEL_CELL_WIDTH * 0.46 * math.cos(math.radians(heading))),
        round(PIXEL_CELL_WIDTH * TILT * 0.46 * math.sin(math.radians(heading))),
    )
    for heading in PORT_HEADINGS
}
CORNER_ANCHORS = {
    heading: (
        round(PIXEL_CELL_WIDTH * 0.54 * math.cos(math.radians(heading + 30))),
        round(PIXEL_CELL_WIDTH * TILT * 0.54 * math.sin(math.radians(heading + 30))),
    )
    for heading in PORT_HEADINGS
}


def port_sprite(kind: str, heading: int) -> str:
    """The sprite of what stands in a port of a kind (KINDS) facing the water `heading` degrees
    on the map, but for its quayside."""
    return f"{kind}_{heading}"


def port_quayside(kind: str, heading: int) -> str:
    """The sprite of what stands along the quay such a port faces, its cranes, and of the ships
    and boats before it."""
    return f"{kind}_quayside_{heading}"


def port_yard(kind: str, heading: int) -> str:
    """The sprite of the yard of such a port, lying under it."""
    return f"{kind}_yard_{heading}"


def quay_sprite(kind: str, heading: int) -> str:
    """The sprite of such a port's quay along the edge of its cell facing `heading` degrees."""
    return f"{kind}_quay_{heading}"


def quay_end(kind: str, heading: int, side: int) -> str:
    """The sprite of such a quay's end where no other quay meets it, the one further round the
    way headings grow for a `side` of 1 and the other for -1."""
    return f"{kind}_end_{heading}_{'left' if side < 0 else 'right'}"


def quay_corner(kind: str, heading: int) -> str:
    """The sprite of the corner between such a port's quays along the edges facing `heading`
    degrees and the 60 after."""
    return f"{kind}_corner_{heading}"


@lru_cache(maxsize=2)
def _lighting(kind: str, heading: int) -> Lighting:
    """The scene of a port turned to face the water `heading` degrees on the map, kept between
    the sprites drawn of it."""
    s = Scene()
    s.water, s.parted = (EDGE, WATER), EDGE - QUAYSIDE
    _BUILT[kind](s, SEEN[heading])
    return lit(s, heading, heading in MIRRORED)


def _drawn(kind: str, heading: int, part: Part) -> Sprite:
    return drawn(_lighting(kind, heading), part)


def _piece(build: Callable[[Scene, str, int], None], kind: str, heading: int, at: Pixels) -> Sprite:
    """A piece of a port's shore, the edge of its cell facing `heading` degrees, anchored `at`."""
    s = Scene()
    s.water = (EDGE, WATER)
    build(s, kind, heading)
    return drawn(lit(s, heading), Part.GROUND, at)


def _whole(kind: str) -> Sprite:
    """The picture of a port on its own, whole, as away from any map."""
    s = Scene()
    s.water = (EDGE, WATER)
    _quay(s, kind, SHOWN)
    _BUILT[kind](s, SEEN[SHOWN])
    return drawn(lit(s, SHOWN), Part.WHOLE)


# The way a port shown away from the map faces.
SHOWN = 60

# The pieces of a port lying flat on the ground, drawn under everything that stands.
PORT_GROUNDS: dict[str, Callable[[], Sprite]] = {
    name: draw
    for kind in KINDS
    for heading in PORT_HEADINGS
    for name, draw in (
        (port_yard(kind, heading), partial(_drawn, kind, heading, Part.GROUND)),
        (quay_sprite(kind, heading), partial(_piece, _quay, kind, heading, QUAY_ANCHORS[heading])),
        (
            quay_corner(kind, heading),
            partial(_piece, _corner, kind, heading, CORNER_ANCHORS[heading]),
        ),
        *(
            (
                quay_end(kind, heading, side),
                partial(
                    _piece,
                    partial(_end, side=side),
                    kind,
                    heading,
                    CORNER_ANCHORS[heading if side > 0 else (heading - 60) % 360],
                ),
            )
            for side in (-1, 1)
        ),
    )
}

PORTS: dict[str, Callable[[], Sprite]] = {
    **{kind: partial(_whole, kind) for kind in KINDS},
    **{
        name(kind, heading): partial(_drawn, kind, heading, part)
        for kind in KINDS
        for heading in PORT_HEADINGS
        for name, part in ((port_sprite, Part.SHORT), (port_quayside, Part.PAST))
    },
    **PORT_GROUNDS,
}
