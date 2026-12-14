"""The breweries, lit models in metres (railroads.ui.pixel.art.lit_scene) after the brick tower
breweries of England, such as Harveys of Lewes, with what beer is brewed in seen first: low, wide
kettles of red copper in a hall that is nearly all window, the sun on them and their flues out
through its roof. One kettle at the small brewery, three at the big one and five at the mega one,
and before each hops on their poles.

u runs along the front of each and v out from it towards the viewer, from the middle of its place.
A kettle shows in its window to the right of where it stands, as the viewer looks in from the right,
so each stands left of its window's middle."""

import itertools
from collections.abc import Sequence
from dataclasses import dataclass, replace

from railroads.ui.pixel.art.brew_hall import Window, great_wall, inside
from railroads.ui.pixel.art.brew_houses import (
    cooling_floor,
    cooperage,
    engine_house,
    great_tower,
    hearth,
    lantern,
    lean_to,
    malt_tower,
    name_board,
    stone_stair,
    upper_storeys,
)
from railroads.ui.pixel.art.brew_parts import (
    GLOWING_SETTS,
    HOP_GREEN,
    SASH,
    SETTS,
    SLATES,
    brick_stack,
    flashed,
    kettle,
    round_room,
    skylight,
    tapered,
)
from railroads.ui.pixel.art.brew_yard import (
    BREWER,
    DRAYMAN,
    beer_van,
    cask_wagon,
    casks,
    hop_row,
    hop_sacks,
    loading_bank,
    men,
    standing_casks,
    stokers,
    street_rails,
)
from railroads.ui.pixel.art.carts import dray
from railroads.ui.pixel.art.coal_mines import half_room
from railroads.ui.pixel.art.harbour import Wall
from railroads.ui.pixel.art.hop_farm import bine
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS
from railroads.ui.pixel.art.lit_farmsteads import _over
from railroads.ui.pixel.art.lit_scene import Flat, Part, Scene, Vec, drawn, lit
from railroads.ui.pixel.art.mirror_works import LYING_ROOM, STANDING_ROOM, heading, kept_in
from railroads.ui.pixel.art.oil_parts import (
    SMOKE,
    STEAM,
    Plume,
    Worn,
    haze,
    hex_room,
    spot,
    worn_ground,
)
from railroads.ui.pixel.art.oil_refinery import CORNER, EDGE
from railroads.ui.pixel.art.painter import Sprite, ground_turn
from railroads.ui.pixel.art.pit_parts import heaped, stop_block
from railroads.ui.pixel.art.station_parts import door


@dataclass(frozen=True)
class Kettle:
    """A kettle of a brewery: where along its hall it stands and how far out, how wide it is from its
    middle to its side and how high its flue reaches."""

    u: float
    v: float
    radius: float
    flue: float


def _bines(s: Scene, piers: Sequence[Flat], seed: int) -> None:
    """Hops climbing the piers between the windows of a wall along u, each as far along it as the
    first of its two numbers says and as high as the second."""
    wall = Wall(s, (0.0, 0.0), (1.0, 0.0))
    for k, (along, high) in enumerate(piers):
        bine(wall, [(along, 0.0), (along, high)], seed + k)


def _steam(kettles: Sequence[Kettle], thick: float) -> tuple[Plume, ...]:
    """The steam over the flues of `kettles`, as `thick` as it gets."""
    return tuple(
        Plume((one.u, one.v, one.flue + 0.9), STEAM, 4.2, 4.6, (0.45, thick), 0.8)
        for one in kettles
    )


# The small brewery.


def one_kettle(s: Scene) -> tuple[Plume, ...]:
    """The small brewery: one kettle in its glazed hall under the cooling floor, the malt tower with
    its hoist beside it and a short row of hops before its corner. Gives back its smoke and steam."""
    u, v, floor, eaves = (-6.7, 2.7), (-3.2, 4.2), 1.0, 8.5
    one = Kettle(-3.6, 0.8, 2.85, 14.4)
    with s.placed(-5.0, -5.0):
        brick_stack(s, 1.25, 16.0)
    glass = (1.25, 7.55)
    with s.placed(u[0], v[1]):
        great_wall(s, 9.4, (0.0, eaves), (Window((0.8, 8.6), glass, (4, 4)),), (4.7,))
        _bines(s, [(0.45, eaves - 0.5), (8.95, eaves - 0.5)], 7)
    with s.placed(u[1], v[1], 0.0, -90):
        great_wall(s, 7.4, (0.0, eaves), (Window((0.8, 3.4), glass, (2, 4)),))
        door(Wall(s, (0.0, 0.0), (7.4, 0.0)), 4.8, 0.0, 1.3, 2.5, HOP_GREEN, SASH, 0.4)
    inside(s, u, v, floor, eaves)
    with s.placed(one.u, one.v):
        kettle(s, one.radius, floor + 0.2, eaves + 1.7, one.flue)
    within = cooling_floor(s, u, v, (eaves, eaves + 1.7), (8, 6))
    top_u, top_v, rise = (-4.6, 0.6), (-1.9, -0.4), (eaves + 1.7, eaves + 3.6)
    tapered(s, within, (top_u, top_v), rise, SLATES)
    lantern(s, top_u, top_v, (rise[1] - 0.3, rise[1] + 1.1), 1.0)
    _through_slates(s, (one,), (within[1][1], top_v[1]), rise)
    malt_tower(s, (2.7, 6.3), (-5.8, -2.2), 11.0)
    name_board(s, (-4.2, 0.2), 4.6, (eaves + 0.1, eaves + 1.5), "BEER")
    with s.placed(-7.0, 5.2, 0.0, 38):
        hop_row(s, 2.8, 3, 4.6)
    with s.placed(5.0, 3.6):
        casks(s, (3, 2, 1))
    with s.placed(5.6, 0.6, 0.0, 10):
        hop_sacks(s, 3)
    men(s, ((2.8, 5.6, 120, DRAYMAN), (-2.4, 6.4, 200, BREWER)))
    return (
        Plume((-5.0, -5.0, 16.1), SMOKE, 6.0, 4.6, (0.5, 2.0), 0.75),
        Plume((one.u, one.v, one.flue + 1.0), STEAM, 3.6, 4.2, (0.45, 1.4), 0.9),
    )


def brewery() -> Sprite:
    """The small brewery, on the sixth of a hex it takes."""
    s = Scene()
    plumes = one_kettle(s)
    yard = worn_ground((Worn(SETTS, ((-4.0, 2.6, 4.6, 2.4, 5.0),), 0.8),), round_room(8.9))
    return _over([yard, drawn(lit(s, heading()), Part.WHOLE), haze(plumes)])


# The big brewery.


def _through_slates(s: Scene, kettles: Sequence[Kettle], out: Flat, z: Flat) -> None:
    """The lead round the flues of `kettles` where they come out through slates rising from `z[0]`,
    `out[0]` metres out, to `z[1]`, `out[1]` metres out."""
    for one in kettles:
        share = (out[0] - one.v) / (out[0] - out[1])
        with s.placed(one.u, one.v):
            flashed(s, z[0] + (z[1] - z[0]) * share, one.radius)


def _over_hall(
    s: Scene,
    hall: tuple[Flat, Flat],
    over: tuple[Flat, Flat],
    eaves: float,
    kettles: Sequence[Kettle],
    lights: Sequence[float],
) -> None:
    """What lies over the `hall` of a big brewery from its eaves up: the cooling floor, slates with a
    skylight at each of `lights` along them and the flues of its kettles out through them, and the
    storeys `over` it."""
    within = cooling_floor(s, *hall, (eaves, eaves + 1.8), (20, 10))
    rise = (eaves + 1.8, eaves + 3.8)
    front = tapered(s, within, over, rise, SLATES)[0]
    for at in lights:
        skylight(s, front, at, 2.8, (0.2, 0.8))
    _through_slates(s, kettles, (within[1][1], over[1][1]), rise)
    upper_storeys(s, *over, (rise[1] - 0.4, eaves + 7.4), (eaves + 4.9,), (7, 3))


def three_kettles(s: Scene) -> tuple[Plume, ...]:
    """The big brewery lying along its half: the hall with its three kettles, each in a window of
    its own, the engine house on its left behind two rows of hops, the malt tower on its right, and
    the yard with its casks and drays before it. Gives back its smoke and steam."""
    u, v, floor, eaves = (-15.2, 11.2), (-8.4, 5.0), 1.3, 9.6
    kettles = [Kettle(at, 1.1, 3.0, 16.6) for at in (-11.2, -3.25, 4.7)]
    with s.placed(-17.8, -9.4):
        brick_stack(s, 1.9, 27.0)
    engine_house(s, (-21.0, -15.4), (-6.6, 1.0), 5.0)
    glass = (1.6, 8.6)
    with s.placed(u[0], v[1]):
        windows = [Window((at, at + 7.0), glass, (4, 4)) for at in (2.55, 10.5, 18.45)]
        great_wall(s, 26.4, (0.0, eaves), windows, (6.05, 14.0, 21.95))
        door(Wall(s, (0.0, 0.0), (26.4, 0.0)), 1.25, 0.0, 1.4, 2.7, HOP_GREEN, SASH, 0.45)
        _bines(s, [(at, eaves - 0.5) for at in (2.25, 10.02, 17.98, 25.92)], 11)
    with s.placed(u[1], v[1], 0.0, -90):
        great_wall(s, 13.4, (0.0, eaves), (Window((0.95, 5.2), glass, (4, 4)),))
    inside(s, u, v, floor, eaves)
    for one in kettles:
        with s.placed(one.u, one.v):
            kettle(s, one.radius, floor + 0.2, eaves + 1.8, one.flue)
    _over_hall(s, (u, v), ((-11.6, 7.4), (-7.4, -0.8)), eaves, kettles, (-7.2, 0.7))
    malt_tower(s, (11.2, 16.6), (-8.4, -3.0), 17.8)
    name_board(s, (-8.0, 4.8), 5.42, (eaves + 0.1, eaves + 2.4))
    for k, (at, out) in enumerate(((-18.6, 3.6), (-18.0, 6.0))):
        with s.placed(at, out):
            hop_row(s, 5.0, 5, 4.8, 1 + k)
    with s.placed(15.8, 3.4):
        casks(s, (8, 7, 6, 5))
    with s.placed(16.6, -0.4):
        casks(s, (5, 4, 3))
    with s.placed(-8.2, 10.6, 0.0, 178):
        dray(s, 0)
    with s.placed(6.0, 11.2, 0.0, -2):
        dray(s, 1)
    with s.placed(-0.4, 8.2):
        standing_casks(s, 5, 2)
    with s.placed(-13.4, 6.4):
        hop_sacks(s, 4)
    men(
        s,
        (
            (3.4, 8.0, 120, DRAYMAN),
            (-4.6, 7.6, 200, BREWER),
            (4.4, 9.2, 40, BREWER),
            (11.6, 8.0, 150, DRAYMAN),
            (-15.0, 9.2, 80, BREWER),
            (11.0, 9.2, 330, DRAYMAN),
        ),
    )
    smoke = Plume((-17.8, -9.4, 27.2), SMOKE, 9.0, 6.0, (0.8, 2.8), 0.9)
    return (smoke, *_steam(kettles, 1.5))


def three_kettles_beside_track(s: Scene) -> tuple[Plume, ...]:
    """The big brewery standing on its half, beside track: its hall turned to the viewer, so that
    each kettle stands right behind its window, the stack and the malt tower behind it and the yard
    running down towards the viewer. Gives back its smoke and steam."""
    u, v, floor, eaves = (-10.8, 10.8), (-7.6, 4.4), 1.3, 9.2
    kettles = [Kettle(at, 1.0, 2.55, 15.6) for at in (-6.9, 0.0, 6.9)]
    with s.placed(-7.6, -11.4):
        brick_stack(s, 1.9, 27.0)
    malt_tower(s, (4.8, 10.2), (-13.4, -8.0), 20.6, lift=False)
    with s.placed(u[0], v[1]):
        windows = [Window((at, at + 6.0), (1.6, 8.2), (4, 4)) for at in (0.9, 7.8, 14.7)]
        great_wall(s, 21.6, (0.0, eaves), windows, (3.9, 10.8, 17.7))
        _bines(s, [(at, eaves - 0.5) for at in (0.45, 7.35, 14.25, 21.15)], 21)
    with s.placed(u[1], v[1], 0.0, -90):
        great_wall(s, 12.0, (0.0, eaves), ())
    inside(s, u, v, floor, eaves)
    for one in kettles:
        with s.placed(one.u, one.v):
            kettle(s, one.radius, floor + 0.2, eaves + 1.8, one.flue, door=90.0)
    _over_hall(s, (u, v), ((-8.6, 4.4), (-6.8, -0.8)), eaves, kettles, (-3.45, 3.45))
    name_board(s, (-4.6, 4.6), 4.82, (eaves + 0.1, eaves + 1.9))
    for k, out in enumerate((10.8, 13.0)):
        with s.placed(-7.0, out):
            hop_row(s, 5.2, 5, 4.6, 1 + k)
    with s.placed(7.0, 7.4):
        casks(s, (8, 7, 6))
    with s.placed(3.6, 11.8, 0.0, 4):
        dray(s, 1)
    with s.placed(-5.8, 7.6):
        hop_sacks(s, 4)
    with s.placed(0.6, 7.4):
        standing_casks(s, 3, 2)
    men(
        s,
        (
            (-1.6, 8.2, 120, DRAYMAN),
            (2.6, 8.4, 200, BREWER),
            (-2.6, 12.0, 10, BREWER),
            (7.6, 10.2, 160, DRAYMAN),
        ),
    )
    smoke = Plume((-7.6, -11.4, 27.2), SMOKE, 9.0, 6.0, (0.8, 2.8), 0.9)
    return (smoke, *_steam(kettles, 1.5))


# The ground of a works standing beside track: short of the fence before it, which is drawn under
# the track its end lies on and so would lie under the works too.
BESIDE_TRACK = STANDING_ROOM[0], STANDING_ROOM[1] - 2.6


def _turned(at: Vec) -> Vec:
    """Where a spot of a works turned to face the viewer lies, whose half stands beside track."""
    u, v, z = at
    return v, -u, z


def three_on_half(standing: bool) -> tuple[Scene, tuple[Plume, ...]]:
    """The big brewery's model, lying on its half of the hex or standing on it beside track, with its
    smoke and steam."""
    s = Scene()
    if not standing:
        return s, three_kettles(s)
    with s.placed(turn=-90.0):
        plumes = three_kettles_beside_track(s)
    return s, tuple(replace(plume, at=_turned(plume.at)) for plume in plumes)


def big_brewery() -> Sprite:
    """The big brewery, lying along its half of the hex or standing on it beside track."""
    standing = ground_turn() == LAYOUT_TURNS["standing"]
    scene, plumes = three_on_half(standing)
    if standing:
        room, ways = BESIDE_TRACK, ((-8.0, 0.0, 13.0, 0.0, 10.4),)
    else:
        room = LYING_ROOM
        ways = ((-13.0, 5.4, 13.0, 5.4, 8.0), (-12.0, -3.0, 14.0, -3.0, 7.0))
    model = kept_in(drawn(lit(scene, heading()), Part.WHOLE), room)
    yard = worn_ground((Worn(SETTS, ways, 1.1),), half_room(room))
    return _over([yard, model, haze(plumes)])


# The mega brewery.


@dataclass(frozen=True)
class Bay:
    """A bay of the mega brewery's hall: from where to where it runs and from where to where its
    window, how high over the terrace its eaves are, how many panes across and up the window has, and
    the kettle that shows in it."""

    along: Flat
    window: Flat
    eaves: float
    panes: tuple[int, int]
    kettle: Kettle


# The bays, the highest and its kettle the greatest in the middle.
BAYS = (
    Bay((-24.8, -15.0), (-22.2, -15.5), 8.2, (4, 4), Kettle(-21.0, 0.8, 2.9, 16.8)),
    Bay((-15.0, -5.7), (-14.5, -6.2), 9.8, (4, 4), Kettle(-12.9, 0.1, 3.6, 18.8)),
    Bay((-5.7, 5.7), (-5.2, 5.2), 11.9, (6, 5), Kettle(-3.1, -0.8, 4.5, 21.6)),
    Bay((5.7, 15.0), (6.2, 14.5), 9.8, (4, 4), Kettle(7.8, 0.1, 3.6, 18.8)),
    Bay((15.0, 23.2), (15.5, 22.2), 8.2, (4, 4), Kettle(16.7, 0.8, 2.9, 16.8)),
)
# How high the terrace the hall stands on is, how far out its brow and the front and the back of the
# hall are, and how much its roofs rise from front to back.
TERRACE, BROW, FRONT, BACK, RISE = 2.8, 6.2, 4.6, -6.4, 2.6
STOKE_HOLES = (-20.6, -17.0, -12.6, -8.2, -2.8, 2.8, 8.2, 12.6, 17.0, 20.6)
# How far out the siding along the yard runs, and how high the bank beside it stands.
SIDING, BANK = 25.4, 1.1


def _great_houses(s: Scene) -> None:
    """What stands round the hall of the great kettles: the engine house and its stacks, the
    storeys of the brewhouse with its tower, and the malt tower."""
    for u, v, size, high in ((-26.1, -9.5, 2.3, 32.0), (-21.8, -13.4, 2.1, 28.5)):
        with s.placed(u, v):
            brick_stack(s, size, high)
    engine_house(s, (-30.2, -25.8), (-5.0, 4.4), 5.4)
    upper_storeys(s, (-17.6, 14.4), (-18.2, -6.6), (0.0, 18.6), (12.2, 15.6), (13, 4))
    great_tower(s, (-7.2, 4.0), (-17.4, -8.0), (18.4, 29.0))
    malt_tower(s, (14.4, 20.2), (-15.6, -7.8), 21.4)


def _great_hall(s: Scene) -> None:
    """The terrace with its hearths and the hall on it, its bays and their windows rising towards the
    middle like the pipes of an organ, with the five kettles behind their glass."""
    first, last = BAYS[0], BAYS[-1]
    hearth(s, (-25.6, 24.0), (BACK, BROW), TERRACE, STOKE_HOLES)
    inside(s, (first.along[0], last.along[1]), (BACK, FRONT), TERRACE + 0.02, TERRACE + 8.0)
    for bay in BAYS:
        with s.placed(bay.kettle.u, bay.kettle.v):
            kettle(s, bay.kettle.radius, TERRACE + 0.3, TERRACE + bay.eaves, bay.kettle.flue)
    for bay, beside in zip(BAYS, (*BAYS[1:], last), strict=True):
        left, right = bay.along
        glass = bay.window[0] - left, bay.window[1] - left
        with s.placed(left, FRONT, TERRACE):
            window = Window(glass, (0.5, bay.eaves - 1.0), bay.panes)
            great_wall(s, right - left, (0.0, bay.eaves), (window,))
        low = TERRACE + bay.eaves
        foot = TERRACE + min(bay.eaves, beside.eaves)
        slope = lean_to(s, bay.along, (BACK, FRONT), (low, low + RISE), foot)
        skylight(s, slope, left + 0.68 * (right - left), 2.8, (0.18, 0.62))
    with s.placed(0.0, FRONT, TERRACE):
        between = [
            (bay.along[1], min(bay.eaves, beside.eaves) - 0.6)
            for bay, beside in itertools.pairwise(BAYS)
        ]
        _bines(s, [(-22.6, first.eaves - 0.6), *between, (22.7, last.eaves - 0.6)], 31)
    with s.placed(last.along[1], FRONT, TERRACE, -90):
        ends = [Window((at, at + 4.0), (0.5, last.eaves - 1.0), (2, 4)) for at in (1.0, 5.9)]
        great_wall(s, FRONT - BACK, (0.0, last.eaves), ends)
    for bay in BAYS:
        low = TERRACE + bay.eaves
        _through_slates(s, (bay.kettle,), (FRONT, BACK), (low, low + RISE))


def _great_yard(s: Scene) -> None:
    """The yard before the great hall, with its hops, the drays, the cooper's shed, the siding and
    the bank the casks are loaded from."""
    with s.placed(24.0, 4.2):
        stone_stair(s, 3.4, 2.4, TERRACE)
    cooperage(s, (25.0, 29.8), (-6.0, -1.0), 3.2)
    for k, (u, v) in enumerate(((-24.4, 8.6), (-23.2, 11.0), (-21.8, 13.4))):
        with s.placed(u, v):
            hop_row(s, 5.6, 5, 4.8, 1 + k)
    for u, v, turn, look in ((-9.8, 12.2, 176, 0), (4.6, 13.2, -4, 1), (15.4, 11.8, 182, 0)):
        with s.placed(u, v, 0.0, turn):
            dray(s, look)
    street_rails(s, (-18.0, 17.6), SIDING)
    stop_block(s, -17.25, SIDING)
    for k, build in enumerate((cask_wagon, cask_wagon, beer_van, cask_wagon)):
        with s.placed(-13.2 + 6.95 * k, SIDING):
            build(s)
    loading_bank(s, (-15.6, 8.0), (20.0, 23.0), BANK)
    for u, rows in ((-12.4, (5, 4, 3)), (-3.0, (6, 5))):
        with s.placed(u, 21.0, BANK):
            casks(s, rows)
    with s.placed(4.4, 21.2, BANK):
        standing_casks(s, 4, 2)
    for u, v, rows in (
        (14.0, 20.2, (8, 7, 6, 5)),
        (13.6, 17.8, (6, 5, 4)),
        (23.4, 9.2, (6, 5, 4, 3)),
    ):
        with s.placed(u, v):
            casks(s, rows)
    with s.placed(-15.6, 15.6, 0.0, 20):
        hop_sacks(s, 5)
    for u, seed in ((-14.8, 1), (-5.5, 2), (5.5, 3), (14.8, 4)):
        with s.placed(u, BROW + 1.0):
            heaped(s, (-1.3, 1.3), (-0.7, 0.9), 0.0, 0.95, seed=seed)
    stokers(s, ((-13.0, 7.8, 250), (-3.9, 8.0, 290), (7.1, 7.8, 260), (16.8, 7.8, 280)))
    men(
        s,
        (
            (-5.0, 14.2, 160, DRAYMAN),
            (-0.2, 15.8, 60, BREWER),
            (9.8, 10.0, 200, BREWER),
            (10.8, 10.4, 20, DRAYMAN),
            (12.0, 15.0, 300, DRAYMAN),
            (19.6, 10.0, 130, BREWER),
            (-18.4, 15.4, 30, DRAYMAN),
        ),
    )
    men(s, ((-8.8, 21.4, 90, DRAYMAN), (0.6, 21.0, 200, BREWER), (7.2, 21.6, 60, DRAYMAN)), BANK)
    men(s, ((-13.6, 5.5, 80, BREWER), (6.4, 5.4, 130, BREWER), (15.1, 5.5, 60, BREWER)), TERRACE)


def five_kettles(s: Scene) -> tuple[Plume, ...]:
    """The mega brewery: five kettles behind five great windows on a terrace of glowing hearths,
    under a brewhouse with its tower, and a siding along its yard. Gives back its smoke and steam."""
    _great_houses(s)
    _great_hall(s)
    _great_yard(s)
    return (
        Plume((-26.1, -9.5, 32.2), SMOKE, 10.0, 6.4, (0.9, 3.0), 0.9),
        Plume((-21.8, -13.4, 28.7), SMOKE, 9.0, 6.0, (0.8, 2.8), 0.85),
        *_steam([bay.kettle for bay in BAYS], 1.6),
    )


def mega_brewery() -> Sprite:
    """The mega brewery, filling its hex."""
    s = Scene()
    plumes = five_kettles(s)
    model = kept_in(drawn(lit(s, heading()), Part.WHOLE), (EDGE, CORNER))
    wide, near = (tuple(spot(u, BROW + 0.4, far) for u in STOKE_HOLES) for far in (2.0, 1.2))
    ground = (
        Worn(SETTS, ((-20.0, 4.0, 20.0, 4.0, 13.0), (-11.0, 17.0, 11.0, 17.0, 13.0)), 1.1),
        Worn(GLOWING_SETTS, wide, 0.6, 0.22),
        Worn(GLOWING_SETTS, near, 0.4, 0.34),
    )
    return _over([worn_ground(ground, hex_room(EDGE)), model, haze(plumes)])
