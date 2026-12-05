"""Stations at each level, and the house of a platform added to one, built as small models
(railroads.ui.pixel.art.built) like the other modelled buildings and at the houses' own scale
(METRE): lit, outlined and standing on their paved platform, with window frames, roof tiles,
lamps, benches and luggage once drawn big enough to show them. Each level is a station of its
own era and size, not the one before it grown:

1. a timber country halt: a board-and-batten booking office under a shingled roof with a bay
   window and a little canopy on brackets over its door, a lamp hut, oil lamps, a bench, milk
   churns, flower tubs and a name board on a gravelled platform fenced with white pickets;
2. a red brick station of the 1880s: a two-storey station master's house with its gable and a
   clock towards the platform, a waiting room with arched windows under a canopy on iron
   brackets, and a timber goods shed on a loading dock with a hand crane, crates and sacks; gas
   lamps, benches, a luggage trolley and a water crane at the platform's end;
3. a rendered town station: a tall middle pavilion with a clock in its gable, wings of waiting
   rooms and a buffet, end pavilions under red tiles, a long canopy glazed in strips on cast-iron
   columns with a fretted valance, a newspaper kiosk and a signal box at the platform's end;
4. a city station of red brick and stone: a high entrance hall with a great arched window and a
   clock between two towers under copper domes, a louvred lantern on its ridge, wings under
   mansard roofs with dormers, and train sheds of iron and glass on lattice columns along the
   platform;
5. a grand central station of pale stone: a concourse behind a giant arched window, a clock tower
   with a copper spire, wings of arches ending in domed pavilions, and great arched train sheds
   of iron and glass along the platform either side of the concourse.

On the platform of every level stands its station master, facing the track: drawn twice his true
size, as farm animals are, as at his true size he could not be read from the middle zooms.

Nothing reaches over the track: trains are drawn over all the scenery, so a station stops at the
edge of its platform. On hexes each is drawn turned along the track through it; on squares
turned as the other buildings are.

Models are built in metres, u along the track, v across it towards the track and z up, and drawn
in cells (_in_cells)."""

import itertools
import math
from collections.abc import Callable
from dataclasses import replace
from functools import cache, partial

import numpy as np
import numpy.typing as npt

from railroads.ui.pixel.art.built import HEADING, PROJECTION, lathe, modelled, stretched
from railroads.ui.pixel.art.painter import NAME_BOARD, RGB, VERDIGRIS, Sprite, shade
from railroads.ui.pixel.art.parts import METRE as PAINTED_METRE
from railroads.ui.pixel.art.parts import SCALE
from railroads.ui.pixel.models import HEIGHT_PER_WIDTH, Face, Model
from railroads.ui.pixel.track_art import BANK, SET_BACK

# The station houses on hexes, drawn turned along the track through them: for each way track
# runs on the screen, the heading the house's length lies along, chosen so its front, with the
# platform canopy, faces the track. The house stands behind track running across or slanting and
# to the left of track running up and down (railroads.ui.pixel.track_art.station_side).
TURNED_LINES = {"across": 0.0, "falling": 60.0, "rising": 300.0, "upright": 270.0}

TIMBER: RGB = (200, 178, 134)
TIMBER_TRIM: RGB = (104, 66, 44)
SHINGLE: RGB = (98, 78, 66)
STONE: RGB = (196, 188, 172)
CREAM: RGB = (230, 220, 196)
OCHRE: RGB = (228, 192, 116)
TILE: RGB = (156, 68, 46)
STATION_BRICK: RGB = (172, 90, 62)
YELLOW_BRICK: RGB = (220, 190, 128)
ASHLAR: RGB = (216, 206, 184)
ROOF_SLATE: RGB = (92, 96, 110)
IRON: RGB = (62, 68, 78)
RAILWAY_GREEN: RGB = (58, 98, 72)
GLASS: RGB = (176, 204, 218)
CANOPY: RGB = (118, 112, 110)
VALANCE: RGB = (236, 230, 214)
CLOCK: RGB = (246, 242, 230)
PANE: RGB = (64, 78, 100)
FRAME: RGB = (238, 236, 228)
DOOR: RGB = (96, 64, 44)
STEP: RGB = (206, 200, 188)
LAMP_LIGHT: RGB = (252, 228, 150)
SEAT: RGB = (150, 98, 58)
CHURN: RGB = (202, 206, 210)
CRATE: RGB = (170, 124, 74)
SACK: RGB = (214, 196, 156)
GILT: RGB = (214, 176, 80)
LETTER: RGB = (240, 242, 250)
POSTERS: tuple[RGB, ...] = ((206, 70, 54), (236, 196, 76), (70, 120, 180), (236, 232, 220))
TRUNKS: tuple[RGB, ...] = ((120, 70, 44), (60, 74, 110), (150, 130, 96), (110, 44, 40))
FLOWERS: tuple[RGB, ...] = ((214, 60, 64), (240, 200, 70), (226, 120, 170))
LEAVES: RGB = (76, 120, 58)
# The station master's dress and face, painted as a layout's model figure is.
COAT: RGB = (40, 38, 44)
WAISTCOAT: RGB = (222, 206, 164)
SHIRT: RGB = (240, 238, 230)
TIE: RGB = (58, 46, 56)
TROUSERS: RGB = (138, 138, 144)
BOOTS: RGB = (30, 28, 30)
SKIN: RGB = (226, 184, 152)
WHISKERS: RGB = (128, 116, 104)
HAT: RGB = (32, 31, 36)
HAT_BAND: RGB = (58, 56, 64)
# How many times his true size the station master is drawn, so he reads from the middle zooms.
STATIONMASTER_SCALE = 2.0
# The paving of a platform and its forecourt, lighter than the track art's platform
# (railroads.ui.pixel.art.painter.PLATFORM) as lying low it is drawn in the shade of the ground.
PAVING: RGB = (236, 230, 216)
GRAVEL: RGB = (226, 214, 188)
# How wide a station's shadow is beside its footprint: its long low wings cast less than a tall
# building's.
SHADOW = 0.45
# How high over the ground a station's paving and the joints between its slabs lie, in metres.
PAVING_HIGH = 0.015
# How much of the platform's edge by the track shows in front of a station house standing on
# its platform, in cells of the picture's width.
PLATFORM_EDGE = 0.01
# How far from the middle of a hex its edges lie, in cells, and which ways they face.
APOTHEM = 0.5
HEX_EDGES = np.array(
    [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 60)]
)
# How much smaller a station house is tried again when it does not fit inside its hex.
FIT_STEP = 0.98


def _cell() -> float:
    """How many pixels wide a cell is in the picture."""
    return float(np.hypot(*PROJECTION.matrix[:, 0]))


# How many cells a metre takes along the ground and up: what a painted building's metre takes in
# the picture (railroads.ui.pixel.art.parts.METRE at SCALE), the house's 8 m wall running across
# it as a model's wall turned the buildings' way (HEADING) does, so a station stands at the
# houses' scale.
METRE = PAINTED_METRE * SCALE / (_cell() * math.cos(HEADING))
METRE_UP = PAINTED_METRE * SCALE / (_cell() * HEIGHT_PER_WIDTH)


def _in_cells(m: Model) -> Model:
    """A model built in metres, in cells."""
    return stretched(m, METRE, METRE_UP)


# A wall: whether it stands square to u (0) or v (1), where, and which way it faces (1 or -1).
type Wall = tuple[int, float, float]


def _on(
    m: Model, wall: Wall, points: list[tuple[float, float]], color: RGB, out: float = 0.03
) -> None:
    """A flat patch on `wall` through `points`, each along the wall and up, `out` in front of it."""
    if m.skipping:
        return
    axis, at, facing = wall
    level = at + facing * out
    if axis == 1:
        corners = [(a, level, z) for a, z in points]
        normal = (0.0, facing, 0.0)
    else:
        corners = [(level, a, z) for a, z in points]
        normal = (facing, 0.0, 0.0)
    m.faces.append(Face(corners, color, normal))


def _rect(
    m: Model,
    wall: Wall,
    a: tuple[float, float],
    z: tuple[float, float],
    color: RGB,
    out: float = 0.03,
) -> None:
    (a0, a1), (z0, z1) = a, z
    _on(m, wall, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], color, out)


def _ledge(
    m: Model,
    wall: Wall,
    a: tuple[float, float],
    z: tuple[float, float],
    depth: float,
    color: RGB,
) -> None:
    """A block standing `depth` out of `wall`: a sill, a step, a sign."""
    axis, at, facing = wall
    span = (at, at + depth) if facing > 0 else (at - depth, at)
    if axis == 1:
        m.box(a, span, z, color)
    else:
        m.box(span, a, z, color)


def _arched(
    a: tuple[float, float], z: tuple[float, float], steps: int = 8
) -> list[tuple[float, float]]:
    """The outline of a round-headed opening `a` wide from `z[0]` up to its crown at `z[1]`."""
    (a0, a1), (z0, z1) = a, z
    half = (a1 - a0) / 2
    spring = max(z0, z1 - half)
    middle = (a0 + a1) / 2
    arc = [
        (
            middle + half * math.cos(math.pi * k / steps),
            spring + half * math.sin(math.pi * k / steps),
        )
        for k in range(steps + 1)
    ]
    return [(a0, z0), (a1, z0), *arc]


def _ring(
    m: Model,
    wall: Wall,
    middle: float,
    spring: float,
    radius: float,
    width: float,
    color: RGB,
    out: float = 0.05,
) -> None:
    """A half ring over an arch: its inner edge `radius` round (`middle`, `spring`)."""
    steps = 8
    for k in range(steps):
        t0, t1 = math.pi * k / steps, math.pi * (k + 1) / steps
        _on(
            m,
            wall,
            [
                (middle + radius * math.cos(t0), spring + radius * math.sin(t0)),
                (
                    middle + (radius + width) * math.cos(t0),
                    spring + (radius + width) * math.sin(t0),
                ),
                (
                    middle + (radius + width) * math.cos(t1),
                    spring + (radius + width) * math.sin(t1),
                ),
                (middle + radius * math.cos(t1), spring + radius * math.sin(t1)),
            ],
            color,
            out,
        )


def _window(
    m: Model,
    wall: Wall,
    at: float,
    half: float,
    z: tuple[float, float],
    glass: RGB = PANE,
    arched: bool = False,
    frame: RGB = FRAME,
    sill: RGB = STEP,
) -> None:
    """A window `half` either side of `at` on `wall`, square or round-headed, with its frame,
    glazing bars and a sill up close."""
    a = (at - half, at + half)
    z0, z1 = z
    _on(m, wall, _arched(a, z) if arched else _square(a, z), glass)
    with m.fine():
        w = min(0.08, half * 0.25)
        spring = max(z0, z1 - half) if arched else z1
        for edge in ((a[0] - w, a[0]), (a[1], a[1] + w)):
            _rect(m, wall, edge, (z0, spring), frame, 0.05)
        if arched:
            _ring(m, wall, at, spring, half, w, frame)
        else:
            _rect(m, wall, (a[0] - w, a[1] + w), (z1, z1 + w), frame, 0.05)
        _rect(
            m,
            wall,
            (at - w * 0.4, at + w * 0.4),
            (z0, z1 - (0.0 if not arched else 0.02)),
            frame,
            0.05,
        )
        cross = spring if arched else z0 + (z1 - z0) * 0.62
        _rect(m, wall, a, (cross - w * 0.4, cross + w * 0.4), frame, 0.05)
        _ledge(m, wall, (a[0] - 0.1, a[1] + 0.1), (z0 - 0.1, z0), 0.1, sill)


def _square(a: tuple[float, float], z: tuple[float, float]) -> list[tuple[float, float]]:
    (a0, a1), (z0, z1) = a, z
    return [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]


def _door(
    m: Model,
    wall: Wall,
    at: float,
    half: float,
    high: float,
    color: RGB = DOOR,
    arched: bool = False,
    low: float = 0.0,
) -> None:
    """A pair of doors `half` either side of `at` on `wall`, from `low` up to `high`, with a
    frame, panels and a doorstep up close."""
    a = (at - half, at + half)
    z = (low, high)
    _on(m, wall, _arched(a, z) if arched else _square(a, z), color)
    with m.fine():
        spring = max(low, high - half) if arched else high
        for edge in ((a[0] - 0.08, a[0]), (a[1], a[1] + 0.08)):
            _rect(m, wall, edge, (low, spring), FRAME, 0.05)
        if arched:
            _ring(m, wall, at, spring, half, 0.08, FRAME)
            _on(m, wall, _arched(a, (spring - 0.05, high)), shade(PANE, 1.1), 0.045)
        else:
            _rect(m, wall, (a[0] - 0.08, a[1] + 0.08), (high, high + 0.08), FRAME, 0.05)
        _rect(m, wall, (at - 0.03, at + 0.03), (low, spring), shade(color, 0.7), 0.05)
        top = spring - 0.1
        for leaf in ((a[0] + 0.1, at - 0.1), (at + 0.1, a[1] - 0.1)):
            if leaf[1] - leaf[0] < 0.1:
                continue
            for z0, z1 in ((low + 0.2, low + (top - low) * 0.45), (low + (top - low) * 0.55, top)):
                _rect(m, wall, leaf, (z0, z1), shade(color, 0.82), 0.05)
        if low < 0.2:
            _ledge(m, wall, (a[0] - 0.25, a[1] + 0.25), (0.0, 0.15), 0.45, STEP)


def _walls(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    color: RGB,
    plinth: RGB = STONE,
    plinth_high: float = 0.5,
) -> None:
    """Walls round `u` by `v` up to `high` on a plinth standing out a little."""
    m.footprints.append((u, v))
    (u0, u1), (v0, v1) = u, v
    m.box(u, v, (0.0, high), color)
    m.box((u0 - 0.06, u1 + 0.06), (v0 - 0.06, v1 + 0.06), (0.0, plinth_high), plinth)


def _band(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    color: RGB,
    high: float = 0.22,
    out: float = 0.07,
) -> None:
    """A string course or cornice round a block at `z`, standing `out` of its walls."""
    (u0, u1), (v0, v1) = u, v
    m.box((u0 - out, u1 + out), (v0 - out, v1 + out), (z, z + high), color)


def _quoins(
    m: Model, u: tuple[float, float], v: tuple[float, float], z: tuple[float, float], color: RGB
) -> None:
    """Dressed stones up the corners of a block, long and short in turn, up close."""
    (u0, u1), (v0, v1) = u, v
    with m.fine():
        count = max(2, round((z[1] - z[0]) / 0.6))
        step = (z[1] - z[0]) / count
        for k in range(count):
            low = z[0] + k * step + 0.04
            long = 0.55 if k % 2 else 0.3
            for cu, su in ((u0, 1.0), (u1, -1.0)):
                for cv, sv in ((v0, 1.0), (v1, -1.0)):
                    m.box(
                        (min(cu - 0.04 * su, cu + long * su), max(cu - 0.04 * su, cu + long * su)),
                        (min(cv - 0.04 * sv, cv + 0.3 * sv), max(cv - 0.04 * sv, cv + 0.3 * sv)),
                        (low, low + step - 0.08),
                        color,
                    )


def _battens(
    m: Model, u: tuple[float, float], v: tuple[float, float], high: float, color: RGB
) -> None:
    """Upright battens over the joints of boarded walls, up close."""
    (u0, u1), (v0, v1) = u, v
    with m.fine():
        dark = shade(color, 0.78)
        count = max(1, round((u1 - u0) / 0.45))
        for k in range(1, count):
            at = u0 + k * (u1 - u0) / count
            for wall in ((1, v1, 1.0), (1, v0, -1.0)):
                _rect(m, wall, (at - 0.035, at + 0.035), (0.5, high), dark, 0.02)
        count = max(1, round((v1 - v0) / 0.45))
        for k in range(1, count):
            at = v0 + k * (v1 - v0) / count
            for wall in ((0, u1, 1.0), (0, u0, -1.0)):
                _rect(m, wall, (at - 0.035, at + 0.035), (0.5, high), dark, 0.02)


def _slope(rise: float, run: float, way: tuple[float, float]) -> tuple[float, float, float]:
    """The way out of a roof face rising `rise` over `run`, sloping down towards `way` (u, v)."""
    length = math.hypot(rise, run) or 1.0
    return (way[0] * rise / length, way[1] * rise / length, run / length)


def _gable(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    color: RGB,
    ends: RGB,
    over: float = 0.4,
    barge: RGB | None = None,
) -> None:
    """A pitched roof over walls `u` by `v` standing `high`, its ridge along u `rise` above
    them, its eaves and verges out by `over`, with gables of `ends` and up close rows of tiles,
    a ridge and boards along the verges."""
    (u0, u1), (v0, v1) = u, v
    half = (v1 - v0) / 2
    middle, ridge = (v0 + v1) / 2, high + rise
    low = high - rise * over / half
    out_u, out_v = (u0 - over, u1 + over), (v0 - over, v1 + over)
    m.faces += [
        Face(
            [
                (out_u[0], out_v[1], low),
                (out_u[1], out_v[1], low),
                (out_u[1], middle, ridge),
                (out_u[0], middle, ridge),
            ],
            color,
            _slope(rise, half, (0.0, 1.0)),
        ),
        Face(
            [
                (out_u[1], out_v[0], low),
                (out_u[0], out_v[0], low),
                (out_u[0], middle, ridge),
                (out_u[1], middle, ridge),
            ],
            color,
            _slope(rise, half, (0.0, -1.0)),
        ),
        Face([(u1, v0, high), (u1, v1, high), (u1, middle, ridge)], ends, (1.0, 0.0, 0.0)),
        Face([(u0, v1, high), (u0, v0, high), (u0, middle, ridge)], ends, (-1.0, 0.0, 0.0)),
    ]
    with m.fine():
        rows = max(2, round(rise / 0.45))
        for k in range(1, rows):
            t = k / rows
            z = low + (ridge - low) * t
            for edge in out_v:
                at = edge + (middle - edge) * t
                m.box(out_u, (at - 0.05, at + 0.05), (z, z + 0.05), shade(color, 0.74))
        m.box(
            out_u, (middle - 0.14, middle + 0.14), (ridge - 0.06, ridge + 0.12), shade(color, 0.8)
        )
        board = barge or shade(ends, 0.9)
        for end, facing in ((out_u[0], -1.0), (out_u[1], 1.0)):
            for edge in out_v:
                m.faces.append(
                    Face(
                        [
                            (end, edge, low - 0.2),
                            (end, edge, low),
                            (end, middle, ridge),
                            (end, middle, ridge - 0.2),
                        ],
                        board,
                        (facing, 0.0, 0.0),
                    )
                )


def _gable_across(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    color: RGB,
    ends: RGB,
    over: float = 0.4,
) -> None:
    """A pitched roof like _gable with its ridge across, along v, so its gables face the track
    and the back."""
    part = Model()
    (u0, u1), (v0, v1) = u, v
    _gable(part, (v0, v1), (-u1, -u0), high, rise, color, ends, over)
    _placed(m, part, math.pi / 2, 0.0, 0.0)


def _hip(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    rise: float,
    color: RGB,
    over: float = 0.4,
) -> None:
    """A roof hipped at both ends over walls `u` by `v` standing `high`, its ridge along the
    longer way `rise` above them, its eaves out by `over`, with rows of tiles and a ridge up
    close."""
    (u0, u1), (v0, v1) = u, v
    if v1 - v0 > u1 - u0:
        part = Model()
        _hip(part, (v0, v1), (-u1, -u0), high, rise, color, over)
        _placed(m, part, math.pi / 2, 0.0, 0.0)
        return
    half = (v1 - v0) / 2
    low = high - rise * over / half
    (u0, u1), (v0, v1) = (u0 - over, u1 + over), (v0 - over, v1 + over)
    half = (v1 - v0) / 2
    rise, ridge = high + rise - low, high + rise
    hip = min(half, (u1 - u0) / 2)
    middle = (v0 + v1) / 2
    m.faces += [
        Face(
            [(u0, v1, low), (u1, v1, low), (u1 - hip, middle, ridge), (u0 + hip, middle, ridge)],
            color,
            _slope(rise, half, (0.0, 1.0)),
        ),
        Face(
            [(u1, v0, low), (u0, v0, low), (u0 + hip, middle, ridge), (u1 - hip, middle, ridge)],
            color,
            _slope(rise, half, (0.0, -1.0)),
        ),
        Face(
            [(u1, v1, low), (u1, v0, low), (u1 - hip, middle, ridge)],
            shade(color, 0.97),
            _slope(rise, hip, (1.0, 0.0)),
        ),
        Face(
            [(u0, v0, low), (u0, v1, low), (u0 + hip, middle, ridge)],
            shade(color, 0.97),
            _slope(rise, hip, (-1.0, 0.0)),
        ),
    ]
    with m.fine():
        rows = max(2, round(rise / 0.45))
        for k in range(1, rows):
            t = k / rows
            z = low + rise * t
            ends = (u0 + hip * t + 0.05, u1 - hip * t - 0.05)
            for edge in (v0, v1):
                at = edge + (middle - edge) * t
                m.box(ends, (at - 0.05, at + 0.05), (z, z + 0.05), shade(color, 0.74))
        if u1 - u0 > 2 * hip + 0.1:
            m.box(
                (u0 + hip, u1 - hip),
                (middle - 0.14, middle + 0.14),
                (ridge - 0.06, ridge + 0.12),
                shade(color, 0.8),
            )


def _mansard(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    high: float,
    steep: float,
    top: float,
    color: RGB,
    inset: float = 1.2,
) -> None:
    """A mansard roof over walls `u` by `v` standing `high`: steep slopes `steep` high going in
    by `inset`, under a low hipped roof `top` high."""
    (u0, u1), (v0, v1) = (u[0] - 0.25, u[1] + 0.25), (v[0] - 0.25, v[1] + 0.25)
    (i0, i1), (j0, j1) = (u0 + inset, u1 - inset), (v0 + inset, v1 - inset)
    z0, z1 = high, high + steep
    m.faces += [
        Face(
            [(u0, v1, z0), (u1, v1, z0), (i1, j1, z1), (i0, j1, z1)],
            color,
            _slope(steep, inset, (0.0, 1.0)),
        ),
        Face(
            [(u1, v0, z0), (u0, v0, z0), (i0, j0, z1), (i1, j0, z1)],
            color,
            _slope(steep, inset, (0.0, -1.0)),
        ),
        Face(
            [(u1, v1, z0), (u1, v0, z0), (i1, j0, z1), (i1, j1, z1)],
            color,
            _slope(steep, inset, (1.0, 0.0)),
        ),
        Face(
            [(u0, v0, z0), (u0, v1, z0), (i0, j1, z1), (i0, j0, z1)],
            color,
            _slope(steep, inset, (-1.0, 0.0)),
        ),
    ]
    with m.fine():
        rows = max(2, round(steep / 0.45))
        for k in range(1, rows):
            t = k / rows
            z = z0 + steep * t
            du, dv = inset * t, inset * t
            m.box(
                (u0 + du, u1 - du),
                (v1 - dv - 0.05, v1 - dv + 0.05),
                (z, z + 0.05),
                shade(color, 0.74),
            )
        m.box(
            (u0 - 0.05, u1 + 0.05),
            (v0 - 0.05, v1 + 0.05),
            (z0 - 0.15, z0 + 0.05),
            shade(color, 1.25),
        )
    _hip(m, (i0, i1), (j0, j1), z1, top, shade(color, 0.92), 0.05)


def _pyramid(m: Model, u: float, v: float, half: float, z: tuple[float, float], color: RGB) -> None:
    """A four-sided pointed roof over a square `half` either way of (u, v)."""
    start = len(m.faces)
    m.spire(u, half, z, color)
    m.move(start, 0.0, v)


def _dome(m: Model, u: float, v: float, radius: float, z: tuple[float, float], color: RGB) -> None:
    """A round dome `radius` round on (u, v) from `z[0]` up to `z[1]`, with ribs up close."""
    start = len(m.faces)
    m.cap(u, radius, z, color)
    m.move(start, 0.0, v)
    with m.fine():
        lathe(
            m,
            u,
            v,
            [(z[0] - 0.25, radius + 0.12), (z[0], radius + 0.12)],
            shade(color, 0.8),
            sides=16,
        )


def _finial(m: Model, u: float, v: float, z: float, high: float = 1.6, color: RGB = GILT) -> None:
    """A slender finial with a knob, `high` tall, standing on (u, v, z)."""
    lathe(
        m,
        u,
        v,
        [
            (z, 0.08),
            (z + high * 0.6, 0.05),
            (z + high * 0.62, 0.16),
            (z + high * 0.72, 0.16),
            (z + high * 0.74, 0.04),
            (z + high, 0.0),
        ],
        color,
        sides=8,
    )


def _chimney(
    m: Model, u: float, v: float, z: tuple[float, float], color: RGB, half: float = 0.4
) -> None:
    """A chimney stack from `z[0]` up to `z[1]`, with a cap and up close two pots."""
    base, top = z
    m.box((u - half, u + half), (v - half * 0.7, v + half * 0.7), (base, top), color)
    m.box(
        (u - half - 0.08, u + half + 0.08),
        (v - half * 0.7 - 0.08, v + half * 0.7 + 0.08),
        (top, top + 0.18),
        shade(color, 0.7),
    )
    with m.fine():
        for at in (u - half * 0.45, u + half * 0.45):
            lathe(m, at, v, [(top + 0.18, 0.14), (top + 0.5, 0.12)], (150, 84, 58), sides=8)


def _placed(m: Model, part: Model, angle: float, du: float, dv: float) -> None:
    """Adds `part`, turned `angle` radians about its origin and moved to (du, dv), to `m`."""
    c, s = math.cos(angle), math.sin(angle)
    for face in part.faces:
        corners = [(u * c - v * s + du, u * s + v * c + dv, z) for u, v, z in face.corners]
        nu, nv, nz = face.normal
        m.faces.append(
            replace(face, corners=corners, normal=(nu * c - nv * s, nu * s + nv * c, nz))
        )
    for (u0, u1), (v0, v1) in part.footprints:
        points = [(u * c - v * s + du, u * s + v * c + dv) for u in (u0, u1) for v in (v0, v1)]
        us, vs = zip(*points, strict=True)
        m.footprints.append(((min(us), max(us)), (min(vs), max(vs))))


def _post(m: Model, u: float, v: float, z: tuple[float, float], radius: float, color: RGB) -> None:
    """A round post standing on (u, v) from `z[0]` to `z[1]`."""
    start = len(m.faces)
    m.cylinder_up(u, radius, z, color)
    m.move(start, 0.0, v)


def _paving(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    color: RGB = PAVING,
    joints: float = 1.2,
) -> None:
    """Paving lying on the ground over `u` by `v`, its slabs' joints up close."""
    (u0, u1), (v0, v1) = u, v
    m.faces.append(
        Face(
            [(u0, v0, 0.01), (u1, v0, 0.01), (u1, v1, 0.01), (u0, v1, 0.01)], color, (0.0, 0.0, 1.0)
        )
    )
    with m.fine():
        dark = shade(color, 0.9)
        k = 1
        while u0 + k * joints < u1:
            at = u0 + k * joints
            m.faces.append(
                Face(
                    [
                        (at - 0.02, v0, 0.015),
                        (at + 0.02, v0, 0.015),
                        (at + 0.02, v1, 0.015),
                        (at - 0.02, v1, 0.015),
                    ],
                    dark,
                    (0.0, 0.0, 1.0),
                )
            )
            k += 1
        k = 1
        while v0 + k * joints < v1:
            at = v0 + k * joints
            m.faces.append(
                Face(
                    [
                        (u0, at - 0.02, 0.015),
                        (u1, at - 0.02, 0.015),
                        (u1, at + 0.02, 0.015),
                        (u0, at + 0.02, 0.015),
                    ],
                    dark,
                    (0.0, 0.0, 1.0),
                )
            )
            k += 1


def _lamp(
    m: Model,
    u: float,
    v: float,
    high: float = 3.2,
    post: RGB = RAILWAY_GREEN,
    light: RGB = LAMP_LIGHT,
) -> None:
    """A lamp post: a fluted foot, a slender post with a ladder bar and a glazed lantern under a
    pointed cap."""
    m.box((u - 0.16, u + 0.16), (v - 0.16, v + 0.16), (0.0, 0.5), post)
    _post(m, u, v, (0.5, high), 0.07, post)
    m.box((u - 0.2, u + 0.2), (v - 0.2, v + 0.2), (high, high + 0.5), light)
    _pyramid(m, u, v, 0.28, (high + 0.5, high + 0.8), shade(post, 0.8))
    with m.fine():
        m.box((u - 0.32, u + 0.32), (v - 0.03, v + 0.03), (high - 0.3, high - 0.24), post)
        for du, dv in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
            m.box(
                (u + du - 0.03, u + du + 0.03),
                (v + dv - 0.03, v + dv + 0.03),
                (high, high + 0.5),
                post,
            )
        _post(m, u, v, (high + 0.8, high + 0.95), 0.05, post)


def _bench(m: Model, u: float, v: float, facing: float = 1.0, length: float = 1.8) -> None:
    """A platform bench of slats on cast-iron ends, its back away from `facing`."""
    u0, u1 = u - length / 2, u + length / 2
    m.box((u0, u1), (v - 0.22, v + 0.22), (0.42, 0.5), SEAT)
    back = v - facing * 0.24
    m.box((u0, u1), (back - 0.04, back + 0.04), (0.55, 0.95), SEAT)
    for end in (u0 + 0.1, u1 - 0.1):
        m.box((end - 0.04, end + 0.04), (v - 0.26, v + 0.24), (0.0, 0.42), IRON)
        m.box((end - 0.04, end + 0.04), (back - 0.05, back + 0.05), (0.42, 1.0), IRON)


def _trolley(m: Model, u: float, v: float, loads: int = 3) -> None:
    """A four-wheeled luggage trolley with a handle, trunks and cases piled on it."""
    m.box((u - 1.1, u + 1.1), (v - 0.5, v + 0.5), (0.4, 0.52), SEAT)
    for du in (-0.8, 0.8):
        for dv in (-0.5, 0.5):
            m.cylinder_across(
                u + du, 0.2, 0.2, (v + dv - 0.06, v + dv + 0.06), IRON, shade(IRON, 1.3)
            )
    m.box((u - 1.2, u - 1.1), (v - 0.45, v + 0.45), (0.52, 1.1), IRON)
    for k in range(loads):
        color = TRUNKS[k % len(TRUNKS)]
        start = u - 0.9 + k * 0.62
        high = 0.52 + (0.45 if k % 2 == 0 else 0.3)
        m.box((start, start + 0.55), (v - 0.38, v + 0.3), (0.52, high), color)
        with m.fine():
            m.box(
                (start - 0.01, start + 0.56),
                (v - 0.39, v + 0.31),
                (high - 0.1, high - 0.06),
                shade(color, 0.6),
            )
    if loads > 2:
        m.box((u - 0.85, u - 0.25), (v - 0.3, v + 0.2), (0.97, 1.25), TRUNKS[3])


def _name_board(m: Model, u: float, v: float, half: float = 1.7, high: float = 2.4) -> None:
    """The station's name board on two posts, its white letters facing the track and the back."""
    for at in (u - half + 0.25, u + half - 0.25):
        m.box((at - 0.06, at + 0.06), (v - 0.06, v + 0.06), (0.0, high), FRAME)
    m.box((u - half, u + half), (v - 0.06, v + 0.06), (high - 0.75, high), NAME_BOARD)
    with m.fine():
        m.box(
            (u - half - 0.04, u + half + 0.04),
            (v - 0.07, v + 0.07),
            (high - 0.04, high + 0.02),
            FRAME,
        )
        count = max(3, round(half * 2.2))
        for k in range(count):
            at = u - half + 0.35 + k * (2 * half - 0.7) / max(1, count - 1)
            for wall in ((1, v + 0.06, 1.0), (1, v - 0.06, -1.0)):
                _rect(m, wall, (at - 0.11, at + 0.11), (high - 0.55, high - 0.2), LETTER, 0.01)


def _churns(m: Model, u: float, v: float, count: int = 3) -> None:
    """Milk churns standing in a row along the platform."""
    for k in range(count):
        at = u + k * 0.5
        lathe(
            m, at, v, [(0.0, 0.2), (0.5, 0.2), (0.62, 0.12), (0.72, 0.12)], CHURN, CHURN, sides=10
        )


def _crates(m: Model, u: float, v: float, count: int = 3) -> None:
    """Wooden crates stacked by a goods shed, slatted up close."""
    for k in range(count):
        du, dv, dz = ((0.0, 0.0, 0.0), (0.75, 0.1, 0.0), (0.35, 0.05, 0.7))[k % 3]
        u0, v0, z0 = u + du, v + dv, dz
        m.box((u0, u0 + 0.7), (v0, v0 + 0.7), (z0, z0 + 0.7), CRATE)
        with m.fine():
            for z in (z0 + 0.22, z0 + 0.46):
                m.box(
                    (u0 - 0.01, u0 + 0.71), (v0 - 0.01, v0 + 0.71), (z, z + 0.04), shade(CRATE, 0.7)
                )


def _sacks(m: Model, u: float, v: float, count: int = 4) -> None:
    """Full sacks standing in a row."""
    for k in range(count):
        at = u + k * 0.45
        lathe(m, at, v, [(0.0, 0.18), (0.45, 0.22), (0.7, 0.16), (0.8, 0.06)], SACK, sides=8)


def _flowers(m: Model, u: float, v: float, k: int = 0) -> None:
    """A tub of flowers."""
    m.box((u - 0.3, u + 0.3), (v - 0.3, v + 0.3), (0.0, 0.45), shade(SEAT, 0.9))
    lathe(m, u, v, [(0.45, 0.32), (0.75, 0.3), (0.9, 0.0)], LEAVES, sides=8)
    with m.fine():
        for j in range(3):
            a = 2 * math.pi * (j + k * 0.3) / 3
            color = FLOWERS[(j + k) % len(FLOWERS)]
            lathe(
                m,
                u + 0.16 * math.cos(a),
                v + 0.16 * math.sin(a),
                [(0.72, 0.1), (0.9, 0.0)],
                color,
                sides=6,
            )


def _pickets(m: Model, u: tuple[float, float], v: float, high: float = 1.0) -> None:
    """A white picket fence along u, its posts every two metres and its pickets up close."""
    u0, u1 = u
    color = FRAME
    posts = max(1, round((u1 - u0) / 2.0))
    for k in range(posts + 1):
        at = u0 + k * (u1 - u0) / posts
        m.box((at - 0.06, at + 0.06), (v - 0.06, v + 0.06), (0.0, high + 0.1), color)
    for z in (0.3, high - 0.25):
        m.box((u0, u1), (v - 0.03, v + 0.03), (z, z + 0.08), color)
    with m.fine():
        count = round((u1 - u0) / 0.18)
        for k in range(count):
            at = u0 + (k + 0.5) * (u1 - u0) / count
            m.box((at - 0.035, at + 0.035), (v + 0.03, v + 0.06), (0.08, high), color)


def _posters(m: Model, wall: Wall, at: float, z: float, count: int = 2) -> None:
    """Bills pasted on a wall, in a frame of timber."""
    width = 0.75
    _rect(
        m,
        wall,
        (at - 0.05, at + count * (width + 0.1) - 0.05),
        (z - 0.05, z + 1.05),
        TIMBER_TRIM,
        0.03,
    )
    for k in range(count):
        a0 = at + k * (width + 0.1)
        _rect(m, wall, (a0, a0 + width), (z, z + 1.0), POSTERS[k % len(POSTERS)], 0.05)
        with m.fine():
            for line in range(3):
                low = z + 0.25 + line * 0.22
                _rect(
                    m,
                    wall,
                    (a0 + 0.12, a0 + width - 0.12),
                    (low, low + 0.07),
                    shade(POSTERS[k % len(POSTERS)], 0.6),
                    0.06,
                )


def _clock_face(m: Model, wall: Wall, at: float, z: float, radius: float, rim: RGB = IRON) -> None:
    """A round clock face on `wall` with its hands, `radius` round (at, z)."""
    steps = 16
    ring = [
        (
            at + radius * math.cos(2 * math.pi * k / steps),
            z + radius * math.sin(2 * math.pi * k / steps),
        )
        for k in range(steps)
    ]
    rim_ring = [
        (
            at + (radius + 0.12) * math.cos(2 * math.pi * k / steps),
            z + (radius + 0.12) * math.sin(2 * math.pi * k / steps),
        )
        for k in range(steps)
    ]
    _on(m, wall, rim_ring, rim, 0.05)
    _on(m, wall, ring, CLOCK, 0.08)
    with m.fine():
        _on(
            m,
            wall,
            [
                (at - 0.04, z),
                (at + 0.04, z),
                (at + 0.04, z + radius * 0.75),
                (at - 0.04, z + radius * 0.75),
            ],
            IRON,
            0.1,
        )
        _on(
            m,
            wall,
            [
                (at, z - 0.04),
                (at + radius * 0.55, z - 0.04),
                (at + radius * 0.55, z + 0.04),
                (at, z + 0.04),
            ],
            IRON,
            0.1,
        )
        for k in range(12):
            angle = 2 * math.pi * k / 12
            ca, sa = math.cos(angle), math.sin(angle)
            r0, r1 = radius * 0.82, radius * 0.95
            _on(
                m,
                wall,
                [
                    (at + r0 * ca - 0.02, z + r0 * sa),
                    (at + r1 * ca - 0.02, z + r1 * sa),
                    (at + r1 * ca + 0.02, z + r1 * sa),
                    (at + r0 * ca + 0.02, z + r0 * sa),
                ],
                IRON,
                0.1,
            )


def _canopy(
    m: Model,
    u: tuple[float, float],
    wall: float,
    reach: float,
    z: tuple[float, float],
    roof: RGB,
    valance: RGB = VALANCE,
    columns: RGB | None = None,
    spacing: float = 4.0,
    glazed: bool = False,
) -> None:
    """A platform canopy leaning from the wall at `wall` out over the platform by `reach`: its
    roof falling from `z[1]` at the wall to `z[0]` at its edge, a fretted valance of `valance`
    along that edge, held up by a row of cast-iron `columns` under it or else by brackets on the
    wall, glazed in strips along it if `glazed`."""
    (u0, u1), (low, high) = u, z
    edge = wall + reach
    m.faces.append(
        Face(
            [(u0, wall, high), (u1, wall, high), (u1, edge, low), (u0, edge, low)],
            roof,
            _slope(high - low, reach, (0.0, 1.0)),
        )
    )
    drop = 0.55
    m.box((u0, u1), (edge - 0.05, edge), (low - drop, low), valance)
    for end, out in ((u0, -1.0), (u1, 1.0)):
        m.faces.append(
            Face(
                [(end, wall, high), (end, edge, low), (end, edge, low - drop), (end, wall, low)],
                valance,
                (out, 0.0, 0.0),
            )
        )
    with m.fine():
        teeth = round((u1 - u0) / 0.22)
        for k in range(teeth):
            at = u0 + (k + 0.5) * (u1 - u0) / teeth
            m.faces.append(
                Face(
                    [
                        (at - 0.09, edge + 0.002, low - drop),
                        (at + 0.09, edge + 0.002, low - drop),
                        (at, edge + 0.002, low - drop - 0.22),
                    ],
                    valance,
                    (0.0, 1.0, 0.0),
                )
            )
        if glazed:
            strips = max(1, round((u1 - u0) / 2.2))
            for k in range(strips):
                a0 = u0 + (k + 0.2) * (u1 - u0) / strips
                a1 = u0 + (k + 0.8) * (u1 - u0) / strips
                t0, t1 = 0.12, 0.85
                m.faces.append(
                    Face(
                        [
                            (a0, wall + reach * t0, high - (high - low) * t0 + 0.03),
                            (a1, wall + reach * t0, high - (high - low) * t0 + 0.03),
                            (a1, wall + reach * t1, high - (high - low) * t1 + 0.03),
                            (a0, wall + reach * t1, high - (high - low) * t1 + 0.03),
                        ],
                        GLASS,
                        _slope(high - low, reach, (0.0, 1.0)),
                    )
                )
        else:
            rows = max(2, round(reach / 0.5))
            for k in range(1, rows):
                t = k / rows
                at = wall + reach * t
                zt = high - (high - low) * t
                m.box((u0, u1), (at - 0.03, at + 0.03), (zt, zt + 0.04), shade(roof, 0.8))
    count = max(1, round((u1 - u0) / spacing))
    for k in range(count + 1):
        at = u0 + 0.3 + k * (u1 - u0 - 0.6) / count
        if columns is not None:
            foot = edge - 0.6
            m.box((at - 0.18, at + 0.18), (foot - 0.18, foot + 0.18), (0.0, 0.4), columns)
            _post(m, at, foot, (0.4, low - drop), 0.1, columns)
            m.box(
                (at - 0.16, at + 0.16),
                (foot - 0.16, foot + 0.16),
                (low - drop - 0.25, low - drop),
                columns,
            )
            with m.fine():
                for side in (-1.0, 1.0):
                    m.faces.append(
                        Face(
                            [
                                (at, foot, low - drop - 0.25),
                                (at, foot, low - drop),
                                (at + side * 0.9, foot, low - drop),
                            ],
                            columns,
                            (0.0, 1.0, 0.0),
                        )
                    )
            continue
        with m.fine():
            brace = [
                (at, wall, low - 1.4),
                (at, wall, low - 1.1),
                (at, edge - 0.4, low - 0.02),
                (at, edge - 0.7, low - 0.02),
            ]
            m.faces.append(Face(brace, shade(roof, 0.7), (1.0, 0.0, 0.0)))
            m.faces.append(Face(brace[::-1], shade(roof, 0.7), (-1.0, 0.0, 0.0)))


def _water_crane(m: Model, u: float, v: float) -> None:
    """A water crane for engines: a column with a swinging arm and a leather hose hanging."""
    m.box((u - 0.4, u + 0.4), (v - 0.4, v + 0.4), (0.0, 0.3), STONE)
    _post(m, u, v, (0.3, 3.2), 0.18, IRON)
    m.box((u - 0.25, u + 0.25), (v - 0.25, v + 0.25), (3.0, 3.4), IRON)
    m.box((u - 0.15, u + 2.6), (v - 0.1, v + 0.1), (3.15, 3.35), IRON)
    _post(m, u + 2.5, v, (1.6, 3.15), 0.1, (60, 46, 36))
    with m.fine():
        lathe(m, u, v, [(3.4, 0.12), (3.9, 0.0)], IRON, sides=8)


def _kiosk(m: Model, u: float, v: float) -> None:
    """A newspaper kiosk: a little hexagonal booth of green timber with a shuttered window,
    papers on its counter and a domed roof."""
    lathe(m, u, v, [(0.0, 0.85), (2.4, 0.85)], RAILWAY_GREEN, sides=6)
    lathe(m, u, v, [(1.0, 0.9), (1.08, 0.9)], VALANCE, sides=6)
    lathe(m, u, v, [(2.4, 1.05), (2.55, 1.05), (3.1, 0.3), (3.3, 0.0)], VERDIGRIS, sides=6)
    with m.fine():
        _rect(m, (1, v + 0.74, 1.0), (u - 0.4, u + 0.4), (1.1, 2.0), LAMP_LIGHT, 0.02)
        for k, color in enumerate(POSTERS):
            a0 = u - 0.42 + k * 0.21
            _rect(m, (1, v + 0.74, 1.0), (a0, a0 + 0.18), (0.4, 0.95), color, 0.03)
        _finial(m, u, v, 3.3, 0.6)


def _signal_box(m: Model, u: float, v: float) -> None:
    """A signal box: a brick base with a locking-room window, a glazed cabin of white-framed panes
    on it under a hipped slate roof, a stove pipe and a stair up its end."""
    w, d = (u - 2.2, u + 2.2), (v - 1.6, v + 1.6)
    _walls(m, w, d, 3.0, STATION_BRICK)
    for wall in ((1, d[1], 1.0), (1, d[0], -1.0)):
        for at in (u - 1.1, u + 1.1):
            _window(m, wall, at, 0.4, (1.2, 2.3), PANE, arched=True)
    m.box((w[0] - 0.1, w[1] + 0.1), (d[0] - 0.1, d[1] + 0.1), (3.0, 3.25), STONE)
    m.box(w, d, (3.25, 4.3), TIMBER)
    m.box(w, d, (4.3, 5.9), shade(GLASS, 0.75))
    with m.fine():
        for wall, a0, a1 in (
            ((1, d[1], 1.0), *w),
            ((1, d[0], -1.0), *w),
            ((0, w[1], 1.0), *d),
            ((0, w[0], -1.0), *d),
        ):
            panes = max(2, round((a1 - a0) / 0.7))
            for k in range(panes + 1):
                at = a0 + k * (a1 - a0) / panes
                _rect(m, wall, (at - 0.05, at + 0.05), (4.3, 5.9), FRAME, 0.02)
            _rect(m, wall, (a0, a1), (5.05, 5.12), FRAME, 0.02)
    _hip(m, w, d, 5.9, 1.4, ROOF_SLATE, 0.5)
    _post(m, u + 1.2, v - 0.6, (6.4, 7.6), 0.1, IRON)
    m.box((w[0] - 1.1, w[0]), (d[1] - 1.0, d[1]), (0.0, 4.3), TIMBER_TRIM)


def _turned(
    m: Model,
    u: float,
    v: float,
    profile: list[tuple[float, float]],
    paint: Callable[[float, float], RGB],
    depth: float = 1.0,
    sides: int = 24,
) -> None:
    """A round body on an upright axis at (u, v), `depth` times as deep across the track as it
    is wide, its radius at each height from its foot up in `profile`, painted like a model figure:
    each face in `paint(off, z)` by how far round from its front, towards the track, it faces and
    how high its middle is."""
    if m.skipping:
        return
    for (z0, r0), (z1, r1) in itertools.pairwise(profile):
        slope = math.atan2(r0 - r1, z1 - z0)
        for k in range(sides):
            a0 = math.pi / 2 + 2 * math.pi * (k - 0.5) / sides
            a1 = a0 + 2 * math.pi / sides
            mid = (a0 + a1) / 2
            nu = math.cos(mid) * math.cos(slope)
            nv = math.sin(mid) * math.cos(slope) / depth
            nz = math.sin(slope)
            length = math.sqrt(nu * nu + nv * nv + nz * nz)
            corners = [
                (u + r0 * math.cos(a0), v + r0 * depth * math.sin(a0), z0),
                (u + r0 * math.cos(a1), v + r0 * depth * math.sin(a1), z0),
                (u + r1 * math.cos(a1), v + r1 * depth * math.sin(a1), z1),
                (u + r1 * math.cos(a0), v + r1 * depth * math.sin(a0), z1),
            ]
            if r1 < 1e-6:
                corners = corners[:3]
            off = abs(math.remainder(mid - math.pi / 2, 2 * math.pi))
            m.faces.append(
                Face(corners, paint(off, (z0 + z1) / 2), (nu / length, nv / length, nz / length))
            )


def _limb(
    m: Model,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    radius: float,
    color: RGB,
    sides: int = 8,
) -> None:
    """A round limb from `a` to `b`, like an arm in its sleeve."""
    if m.skipping:
        return
    axis = np.subtract(b, a)
    axis = axis / np.linalg.norm(axis)
    side = np.cross(axis, (0.0, 0.0, 1.0))
    if np.linalg.norm(side) < 1e-6:
        side = np.array((1.0, 0.0, 0.0))
    side = side / np.linalg.norm(side)
    other = np.cross(axis, side)
    for k in range(sides):
        t0, t1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        ways = [side * math.cos(t) + other * math.sin(t) for t in (t0, t1)]
        corners = [
            tuple(float(c) for c in np.add(end, way * radius))
            for end, way in ((a, ways[0]), (a, ways[1]), (b, ways[1]), (b, ways[0]))
        ]
        normal = side * math.cos((t0 + t1) / 2) + other * math.sin((t0 + t1) / 2)
        m.faces.append(Face(corners, color, (float(normal[0]), float(normal[1]), float(normal[2]))))


def _stationmaster(m: Model, u: float, v: float) -> None:
    """The station master standing on the platform at (u, v), facing the track: a stout
    Victorian gentleman STATIONMASTER_SCALE times his size, as a painted model figure of a
    layout, in a silk top hat, a black frock coat buttoned at the waist over a buff waistcoat, a
    white collar and a dark tie, grey trousers and black boots, with greying side whiskers."""

    def body(off: float, z: float) -> RGB:
        if z > 1.36 and off < 0.3:
            return TIE if off < 0.14 and z < 1.42 else SHIRT
        if 0.98 < z < 1.36 and off < (0.3 if z > 1.12 else 0.14):
            return WAISTCOAT
        if z < 0.8 and off < 0.14:
            return TROUSERS
        return COAT

    def head(off: float, z: float) -> RGB:
        if off > 2.0 or (off > 1.1 and z < 1.66):
            return WHISKERS
        return SKIN

    def hat(off: float, z: float) -> RGB:
        return HAT_BAND if z < 1.75 else HAT

    start = len(m.faces)
    with m.fine():
        for side in (-1.0, 1.0):
            m.box(
                (u + side * 0.1 - 0.055, u + side * 0.1 + 0.055),
                (v - 0.05, v + 0.14),
                (0.0, 0.09),
                BOOTS,
            )
            lathe(m, u + side * 0.1, v, [(0.06, 0.08), (0.6, 0.088)], TROUSERS, sides=8)
        _turned(
            m,
            u,
            v,
            [
                (0.52, 0.215),
                (0.62, 0.21),
                (0.85, 0.215),
                (1.0, 0.245),
                (1.12, 0.25),
                (1.25, 0.235),
                (1.36, 0.215),
                (1.41, 0.2),
                (1.44, 0.14),
                (1.47, 0.06),
            ],
            body,
            0.78,
        )
        for side in (-1.0, 1.0):
            shoulder = (u + side * 0.18, v - 0.01, 1.34)
            wrist = (u + side * 0.28, v + 0.03, 0.86)
            _limb(m, shoulder, wrist, 0.065, COAT)
            lathe(m, u + side * 0.18, v - 0.01, [(1.3, 0.072), (1.37, 0.06), (1.41, 0.0)], COAT)
            m.box(
                (wrist[0] - 0.04, wrist[0] + 0.04),
                (wrist[1] - 0.04, wrist[1] + 0.05),
                (0.76, 0.87),
                SKIN,
            )
        _turned(
            m,
            u,
            v + 0.01,
            [(1.47, 0.06), (1.51, 0.085), (1.57, 0.1), (1.64, 0.1), (1.69, 0.088), (1.72, 0.06)],
            head,
            0.92,
            12,
        )
        _turned(m, u, v + 0.01, [(1.69, 0.17), (1.71, 0.17), (1.71, 0.0)], lambda *_: HAT, 0.86, 16)
        _turned(
            m,
            u,
            v + 0.01,
            [(1.71, 0.105), (1.8, 0.1), (1.9, 0.108), (1.9, 0.0)],
            hat,
            0.88,
            12,
        )
    k = STATIONMASTER_SCALE
    m.faces[start:] = [
        replace(
            face, corners=[(u + (a - u) * k, v + (b - v) * k, c * k) for a, b, c in face.corners]
        )
        for face in m.faces[start:]
    ]


def _dormer(
    m: Model, u: float, v: float, z: float, roof: RGB, wall: RGB, glass: RGB = PANE
) -> None:
    """A dormer window standing at (u, v) on a roof slope facing the track, its sill at `z`,
    under a little pitched roof of its own."""
    du, dv = (u - 0.8, u + 0.8), (v - 1.6, v)
    m.box(du, dv, (z - 0.4, z + 1.7), wall)
    _window(m, (1, v, 1.0), u, 0.45, (z, z + 1.4), glass)
    part = Model()
    _gable(part, (-v, 1.6 - v), (u - 0.8, u + 0.8), z + 1.7, 0.9, roof, wall, 0.15)
    _placed(m, part, -math.pi / 2, 0.0, 0.0)


def _arcade(
    m: Model,
    wall: Wall,
    a: tuple[float, float],
    count: int,
    z: tuple[float, float],
    opening: RGB,
    dressing: RGB,
) -> None:
    """A row of `count` round-headed openings along `wall` from `a[0]` to `a[1]`, each ringed
    in `dressing`, on piers between them."""
    step = (a[1] - a[0]) / count
    half = step * 0.32
    for k in range(count):
        at = a[0] + (k + 0.5) * step
        _on(m, wall, _arched((at - half, at + half), z), opening)
        with m.fine():
            spring = z[1] - half
            _ring(m, wall, at, spring, half, 0.22, dressing)
            _rect(m, wall, (at - half - 0.12, at - half), (z[0], spring), dressing, 0.05)
            _rect(m, wall, (at + half, at + half + 0.12), (z[0], spring), dressing, 0.05)


def _arc_lamp(m: Model, u: float, v: float, high: float = 5.5) -> None:
    """An electric lamp of the 1900s: a tall fluted iron standard with a bracket either way, each
    hung with a glass globe."""
    m.box((u - 0.22, u + 0.22), (v - 0.22, v + 0.22), (0.0, 0.8), IRON)
    _post(m, u, v, (0.8, high), 0.09, IRON)
    m.box((u - 1.0, u + 1.0), (v - 0.05, v + 0.05), (high - 0.15, high), IRON)
    for side in (-0.9, 0.9):
        lathe(
            m,
            u + side,
            v,
            [
                (high - 0.9, 0.0),
                (high - 0.85, 0.22),
                (high - 0.6, 0.28),
                (high - 0.35, 0.22),
                (high - 0.3, 0.0),
            ],
            LAMP_LIGHT,
            sides=10,
        )
    _finial(m, u, v, high, 0.6, IRON)


def _lantern(m: Model, u: float, v: float, z: float) -> None:
    """A louvred lantern on a ridge letting the smoke out, under a pointed roof and a finial."""
    m.box((u - 1.0, u + 1.0), (v - 1.0, v + 1.0), (z, z + 1.8), shade(IRON, 1.4))
    with m.fine():
        for wall in ((1, v + 1.0, 1.0), (1, v - 1.0, -1.0), (0, u + 1.0, 1.0), (0, u - 1.0, -1.0)):
            along = u if wall[0] == 1 else v
            for k in range(4):
                low = z + 0.4 + k * 0.32
                _rect(m, wall, (along - 0.75, along + 0.75), (low, low + 0.14), IRON, 0.03)
    _pyramid(m, u, v, 1.3, (z + 1.8, z + 3.0), ROOF_SLATE)
    _finial(m, u, v, z + 3.0, 1.2)


def _lattice(m: Model, u: float, v: float, high: float, color: RGB = IRON) -> None:
    """A lattice column of riveted iron: two flanges braced up close, on a stone foot."""
    m.box((u - 0.35, u + 0.35), (v - 0.35, v + 0.35), (0.0, 0.5), STONE)
    m.box((u - 0.22, u + 0.22), (v - 0.18, v + 0.18), (0.5, high), color)
    with m.fine():
        rungs = max(2, round(high / 0.6))
        for k in range(rungs):
            z = 0.7 + k * (high - 0.9) / rungs
            for wall in ((1, v + 0.18, 1.0), (1, v - 0.18, -1.0)):
                _on(
                    m,
                    wall,
                    [(u - 0.18, z), (u - 0.12, z), (u + 0.18, z + 0.3), (u + 0.12, z + 0.3)],
                    shade(color, 1.35),
                    0.01,
                )
        m.box((u - 0.32, u + 0.32), (v - 0.28, v + 0.28), (high - 0.3, high), color)


def _arched_shed(
    m: Model,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    bays: float = 3.0,
) -> None:
    """A train shed arched over the platform from `v[0]` to `v[1]`: a vault of glass on iron ribs
    from its eaves `z[0]` to its crown `z[1]`, its arched ends glazed behind an iron fringe,
    standing on lattice columns along the platform's edge."""
    (u0, u1), (v0, v1), (eaves, crown) = u, v, z
    half, middle = (v1 - v0) / 2, (v0 + v1) / 2
    start = len(m.faces)
    m.vault(u, half, z, GLASS)
    m.move(start, 0.0, middle)
    start = len(m.faces)
    count = max(2, round((u1 - u0) / bays))
    for k in range(count + 1):
        at = u0 + k * (u1 - u0) / count
        m.vault((at - 0.12, at + 0.12), half + 0.06, (eaves, crown + 0.06), IRON)
    m.vault((u0 - 0.15, u0 + 0.05), half + 0.12, (eaves - 0.6, crown + 0.12), shade(VALANCE, 0.9))
    m.vault((u1 - 0.05, u1 + 0.15), half + 0.12, (eaves - 0.6, crown + 0.12), shade(VALANCE, 0.9))
    m.move(start, 0.0, middle)
    m.box((u0, u1), (v1 - 0.3, v1 + 0.05), (eaves - 0.8, eaves), IRON)
    with m.fine():
        for end, facing in ((u0 - 0.16, -1.0), (u1 + 0.16, 1.0)):
            for k in range(1, 6):
                at = v0 + k * (v1 - v0) / 6
                rise = math.sqrt(max(0.0, 1 - ((at - middle) / half) ** 2)) * (crown - eaves)
                _rect(
                    m,
                    (0, end, facing),
                    (at - 0.05, at + 0.05),
                    (eaves - 0.6, eaves + rise),
                    IRON,
                    0.0,
                )
            _rect(
                m,
                (0, end, facing),
                (v0, v1),
                (eaves + (crown - eaves) * 0.45, eaves + (crown - eaves) * 0.45 + 0.1),
                IRON,
                0.0,
            )
    count = max(1, round((u1 - u0) / 6.0))
    for k in range(count + 1):
        at = u0 + 0.4 + k * (u1 - u0 - 0.8) / count
        _lattice(m, at, v1 - 0.5, eaves - 0.8)


def _pitched_shed(
    m: Model, u: tuple[float, float], v: tuple[float, float], z: tuple[float, float]
) -> None:
    """A train shed over the platform from `v[0]` to `v[1]`: a pitched roof glazed in long strips
    between iron bars, a louvred lantern along its ridge, its gables glazed, on lattice columns
    along the platform's edge."""
    (u0, u1), (v0, v1), (eaves, ridge) = u, v, z
    middle = (v0 + v1) / 2
    _gable(m, u, v, eaves, ridge - eaves, shade(GLASS, 0.92), shade(GLASS, 0.8), 0.3, IRON)
    lantern = (middle - 0.9, middle + 0.9)
    m.box((u0 + 0.5, u1 - 0.5), lantern, (ridge - 0.4, ridge + 0.6), shade(IRON, 1.3))
    _gable(m, (u0 + 0.5, u1 - 0.5), lantern, ridge + 0.6, 0.6, ROOF_SLATE, IRON, 0.25)
    with m.fine():
        bars = max(2, round((u1 - u0) / 1.5))
        for k in range(bars + 1):
            at = u0 + k * (u1 - u0) / bars
            for edge in (v0 - 0.3, v1 + 0.3):
                m.faces.append(
                    Face(
                        [
                            (at - 0.06, edge, eaves - 0.08),
                            (at + 0.06, edge, eaves - 0.08),
                            (at + 0.06, middle, ridge + 0.02),
                            (at - 0.06, middle, ridge + 0.02),
                        ],
                        IRON,
                        _slope(ridge - eaves, (v1 - v0) / 2, (0.0, 1.0 if edge > middle else -1.0)),
                    )
                )
        for end, facing in ((u0, -1.0), (u1, 1.0)):
            for k in range(1, 5):
                at = v0 + k * (v1 - v0) / 5
                top = eaves + (ridge - eaves) * (1 - abs(at - middle) / ((v1 - v0) / 2))
                _rect(m, (0, end, facing), (at - 0.05, at + 0.05), (eaves - 0.5, top), IRON, 0.02)
    m.box((u0 - 0.3, u1 + 0.3), (v1 - 0.25, v1 + 0.05), (eaves - 0.7, eaves), IRON)
    count = max(1, round((u1 - u0) / 6.0))
    for k in range(count + 1):
        at = u0 + 0.4 + k * (u1 - u0 - 0.8) / count
        _lattice(m, at, v1 - 0.5, eaves - 0.7)


def _bay(m: Model, front: float, at: float, half: float, depth: float, high: float) -> None:
    """A bay window standing `depth` out of the front wall at `front`, `half` either side of
    `at`, glazed on its three sides up to `high` under a little hipped roof of its own."""
    u, v = (at - half, at + half), (front, front + depth)
    m.box(u, v, (0.0, high + 0.4), TIMBER)
    m.box((u[0] - 0.06, u[1] + 0.06), (v[0], v[1] + 0.06), (0.0, 0.45), STONE)
    _window(m, (1, v[1], 1.0), at, half - 0.4, (1.0, high))
    for side in ((0, u[0], -1.0), (0, u[1], 1.0)):
        _window(m, side, front + depth / 2, depth / 2 - 0.2, (1.0, high))
    _hip(m, u, (front - depth, front + depth), high + 0.4, 0.8, SHINGLE, 0.2)


def wooden_halt() -> Model:
    """A country halt: a timber booking office 11 m long, boarded and battened, under a shingled
    roof with a bay window for the station master to watch the line, a little canopy on brackets
    over its door, a brick chimney, a lamp hut, an oil lamp either end, a bench, milk churns,
    flower tubs, a name board and a white picket fence behind the gravelled platform."""
    m = Model()
    front = -3.8
    _paving(m, (-11.5, 16.5), (front - 0.6, 0.0), GRAVEL, 1.5)
    u, v, high = (-6.0, 5.0), (front - 5.6, front), 4.0
    _walls(m, u, v, high, TIMBER, STONE, 0.45)
    _battens(m, u, v, high, TIMBER)
    platform = (1, front, 1.0)
    _window(m, platform, -4.6, 0.55, (1.1, 2.7))
    _door(m, platform, -2.4, 0.75, 2.6, RAILWAY_GREEN)
    _bay(m, front, 0.4, 1.3, 0.9, 2.8)
    _window(m, platform, 3.4, 0.55, (1.1, 2.7))
    _bench(m, 3.4, front + 0.4, length=1.5)
    back = (1, v[0], -1.0)
    _door(m, back, -2.4, 0.6, 2.4, RAILWAY_GREEN)
    for at in (-4.6, 0.4, 3.4):
        _window(m, back, at, 0.55, (1.1, 2.7))
    for end in ((0, u[0], -1.0), (0, u[1], 1.0)):
        _window(m, end, front - 2.8, 0.55, (1.1, 2.7))
    _gable(m, u, v, high, 2.0, SHINGLE, TIMBER, 0.55, TIMBER_TRIM)
    _chimney(m, -1.2, front - 2.8, (high + 1.0, high + 3.0), (150, 80, 58), 0.35)
    _canopy(m, (-3.7, -1.1), front, 1.8, (3.35, 3.8), shade(SHINGLE, 1.15), VALANCE)
    shed_u, shed_v = (6.6, 9.0), (front - 2.6, front - 0.3)
    _walls(m, shed_u, shed_v, 2.5, shade(TIMBER, 0.88), STONE, 0.3)
    _battens(m, shed_u, shed_v, 2.5, shade(TIMBER, 0.88))
    _door(m, (1, shed_v[1], 1.0), 7.8, 0.45, 2.0, TIMBER_TRIM)
    _gable(m, shed_u, shed_v, 2.5, 1.1, SHINGLE, shade(TIMBER, 0.88), 0.3, TIMBER_TRIM)
    _posters(m, (0, shed_u[1], 1.0), front - 2.2, 0.8, 1)
    _churns(m, 10.0, front + 0.1, 3)
    _lamp(m, -7.8, -1.2)
    _lamp(m, 15.0, -1.2)
    _name_board(m, -9.8, front + 0.1, 1.8)
    _flowers(m, -6.8, front + 0.3, 0)
    _flowers(m, 5.7, front + 0.3, 1)
    _pickets(m, (-11.5, -6.5), front - 0.4)
    _pickets(m, (9.4, 16.5), front - 0.4)
    _stationmaster(m, -1.0, -1.2)
    return _in_cells(m)


def brick_station() -> Model:
    """A red brick station of the 1880s: a two-storey station master's house with yellow brick
    bands, its gable to the platform with a clock in it, a waiting room with tall arched windows
    under a canopy on iron brackets, and a timber goods shed on a brick loading dock with a hand
    crane, crates and sacks; gas lamps, benches, a luggage trolley, a name board and a water crane
    at the platform's end."""
    m = Model()
    front = -4.6
    _paving(m, (-22.0, 22.0), (front - 0.8, 0.0), PAVING)
    wu, wv, wh = (-11.0, 1.0), (front - 6.4, front), 4.8
    _walls(m, wu, wv, wh, STATION_BRICK, STONE, 0.6)
    _band(m, wu, wv, 3.6, YELLOW_BRICK, 0.2, 0.02)
    _band(m, wu, wv, wh - 0.35, YELLOW_BRICK, 0.35, 0.1)
    platform = (1, front, 1.0)
    for at in (-9.0, -6.6, -1.6):
        _window(m, platform, at, 0.65, (1.0, 3.3), arched=True, sill=YELLOW_BRICK)
    _door(m, platform, -4.1, 0.8, 3.1, RAILWAY_GREEN, arched=True)
    _posters(m, platform, -0.2, 1.0, 1)
    for at in (-9.0, -5.0, -1.0):
        _window(m, (1, wv[0], -1.0), at, 0.65, (1.0, 3.3), arched=True)
    _window(m, (0, wu[0], -1.0), front - 3.2, 0.65, (1.0, 3.3), arched=True)
    _gable(m, wu, wv, wh, 2.3, ROOF_SLATE, STATION_BRICK, 0.45)
    _chimney(m, -6.0, front - 3.2, (wh + 1.0, wh + 3.2), STATION_BRICK)
    _canopy(m, (-11.4, 1.0), front, 2.5, (4.2, 4.7), CANOPY, VALANCE)
    _bench(m, -7.8, front + 0.4)
    _bench(m, -2.9, front + 0.4)
    hu, hv, hh = (1.0, 9.8), (front - 9.0, front + 0.6), 7.8
    _walls(m, hu, hv, hh, STATION_BRICK, STONE, 0.6)
    _band(m, hu, hv, 3.9, YELLOW_BRICK, 0.28, 0.08)
    _band(m, hu, hv, hh - 0.35, YELLOW_BRICK, 0.35, 0.12)
    _quoins(m, hu, hv, (0.6, hh), YELLOW_BRICK)
    gable_wall = (1, hv[1], 1.0)
    _door(m, gable_wall, 3.2, 0.75, 3.0, RAILWAY_GREEN, arched=True)
    for at in (5.6, 7.8):
        _window(m, gable_wall, at, 0.6, (1.0, 3.0), arched=True, sill=YELLOW_BRICK)
    for at in (3.2, 5.6, 7.8):
        _window(m, gable_wall, at, 0.6, (4.8, 6.7), sill=YELLOW_BRICK)
    for at in (3.2, 7.6):
        for z in ((1.0, 3.0), (4.8, 6.7)):
            _window(m, (1, hv[0], -1.0), at, 0.6, z)
    for wall in ((0, hu[1], 1.0), (0, hu[0], -1.0)):
        for at in (front - 2.4, front - 6.4):
            for z in ((1.0, 3.0), (4.8, 6.7)):
                _window(m, wall, at, 0.6, z, sill=YELLOW_BRICK)
    _gable_across(m, hu, hv, hh, 3.4, ROOF_SLATE, STATION_BRICK, 0.45)
    _clock_face(m, gable_wall, 5.4, hh + 1.3, 0.7, YELLOW_BRICK)
    for at in (2.6, 8.2):
        _chimney(m, at, front - 4.2, (hh + 1.5, hh + 3.9), STATION_BRICK)
    du, dv = (11.4, 21.4), (front - 1.0, front + 1.8)
    m.box(du, dv, (0.0, 1.1), STATION_BRICK)
    with m.fine():
        m.box((du[0], du[1]), (dv[1] - 0.25, dv[1] + 0.02), (0.95, 1.15), TIMBER_TRIM)
    gu, gv, gh = (12.0, 21.0), (front - 7.6, front - 1.0), 5.4
    _walls(m, gu, gv, gh, shade(TIMBER, 0.82), STATION_BRICK, 1.1)
    _battens(m, gu, gv, gh, shade(TIMBER, 0.82))
    dock = (1, gv[1], 1.0)
    for at in (14.3, 18.7):
        _door(m, dock, at, 1.25, 4.0, TIMBER_TRIM, low=1.1)
    with m.fine():
        _ledge(m, dock, (13.0, 20.0), (4.2, 4.3), 0.12, IRON)
    _window(m, (0, gu[1], 1.0), front - 4.3, 0.5, (2.4, 3.6))
    _gable(m, gu, gv, gh, 2.2, ROOF_SLATE, shade(TIMBER, 0.82), 0.4)
    _canopy(m, (11.6, 21.4), gv[1], 2.5, (4.6, 5.2), CANOPY, VALANCE)
    start = len(m.faces)
    _crates(m, 0.0, 0.0, 3)
    _sacks(m, 2.0, 0.35, 3)
    for k in range(start, len(m.faces)):
        face = m.faces[k]
        m.faces[k] = replace(
            face, corners=[(a + 15.6, b + front + 0.2, c + 1.1) for a, b, c in face.corners]
        )
    _post(m, 20.6, front + 1.0, (1.1, 4.0), 0.12, IRON)
    m.box((18.8, 20.7), (front + 0.92, front + 1.08), (3.7, 3.9), IRON)
    with m.fine():
        _post(m, 18.9, front + 1.0, (2.6, 3.7), 0.03, IRON)
    _lamp(m, -14.0, -1.2)
    _lamp(m, -3.8, -1.2)
    _lamp(m, 10.6, -1.2)
    _name_board(m, -17.2, front + 0.1, 2.0)
    _trolley(m, 10.4, front + 2.0)
    _water_crane(m, -21.0, -1.6)
    _flowers(m, -12.3, front + 0.4, 2)
    _stationmaster(m, 4.2, -1.3)
    return _in_cells(m)


def town_station() -> Model:
    """A town station of ochre render and cream dressings: a tall middle pavilion with a clock in
    its gable over three arched doors, wings of waiting rooms and a buffet with arched windows,
    two-storey end pavilions under red tiles, a long canopy on green cast-iron columns with a
    fretted valance, a newspaper kiosk, gas lamps, benches, trolleys, name boards and a signal
    box at the platform's end."""
    m = Model()
    front = -6.0
    _paving(m, (-30.5, 30.5), (front - 1.0, 0.0), PAVING)
    cu, cv, ch = (-5.5, 5.5), (front - 11.0, front + 0.8), 10.0
    _walls(m, cu, cv, ch, OCHRE, STONE, 0.6)
    _band(m, cu, cv, 4.4, CREAM, 0.3, 0.08)
    _band(m, cu, cv, ch - 0.45, CREAM, 0.45, 0.14)
    _quoins(m, cu, cv, (0.6, ch), CREAM)
    middle = (1, cv[1], 1.0)
    _door(m, middle, 0.0, 1.0, 3.8, RAILWAY_GREEN, arched=True)
    for at in (-3.2, 3.2):
        _door(m, middle, at, 0.8, 3.6, RAILWAY_GREEN, arched=True)
    for at in (-3.2, 0.0, 3.2):
        _window(m, middle, at, 0.65, (5.3, 7.9), sill=CREAM)
        with m.fine():
            _ledge(m, middle, (at - 0.85, at + 0.85), (8.05, 8.3), 0.15, CREAM)
    for at in (-3.2, 0.0, 3.2):
        for z in ((1.0, 3.4), (5.3, 7.9)):
            _window(m, (1, cv[0], -1.0), at, 0.65, z)
    for wall in ((0, cu[1], 1.0), (0, cu[0], -1.0)):
        for at in (front - 9.0, front - 5.0):
            _window(m, wall, at, 0.65, (5.3, 7.9), sill=CREAM)
    _hip(m, cu, cv, ch, 3.6, TILE, 0.5)
    _gable_across(m, (-3.9, 3.9), (cv[1] - 6.0, cv[1]), ch, 3.7, TILE, OCHRE, 0.4)
    _clock_face(m, (1, cv[1], 1.0), 0.0, ch + 1.6, 1.0, GILT)
    _finial(m, 0.0, cv[1] + 0.3, ch + 3.7, 1.8)
    for sign in (-1.0, 1.0):
        wu = (5.5, 19.0) if sign > 0 else (-19.0, -5.5)
        wv, wh = (front - 8.0, front), 5.4
        _walls(m, wu, wv, wh, OCHRE, STONE, 0.6)
        _band(m, wu, wv, wh - 0.4, CREAM, 0.4, 0.12)
        _arcade(m, (1, front, 1.0), wu, 4, (0.6, 3.9), PANE, CREAM)
        for k in range(4):
            at = wu[0] + (k + 0.5) * (wu[1] - wu[0]) / 4
            _window(m, (1, wv[0], -1.0), at, 0.65, (1.0, 3.6), arched=True)
        _hip(m, wu, wv, wh, 2.3, TILE, 0.45)
        _canopy(m, wu, front, 4.4, (4.3, 5.1), CANOPY, VALANCE, RAILWAY_GREEN, 4.6, glazed=True)
        _chimney(m, sign * 12.0, front - 4.0, (wh + 1.2, wh + 3.0), shade(OCHRE, 0.85))
        pu = (19.0, 25.5) if sign > 0 else (-25.5, -19.0)
        pv, ph = (front - 9.0, front + 0.4), 8.8
        _walls(m, pu, pv, ph, OCHRE, STONE, 0.6)
        _band(m, pu, pv, 4.2, CREAM, 0.3, 0.08)
        _band(m, pu, pv, ph - 0.45, CREAM, 0.45, 0.14)
        _quoins(m, pu, pv, (0.6, ph), CREAM)
        end = (1, pv[1], 1.0)
        for at in (pu[0] + 1.8, pu[1] - 1.8):
            _window(m, end, at, 0.65, (1.1, 3.4), arched=True, sill=CREAM)
            _window(m, end, at, 0.65, (5.0, 7.4), sill=CREAM)
        outer = (0, pu[1] if sign > 0 else pu[0], sign)
        for at in (front - 2.4, front - 6.4):
            _window(m, outer, at, 0.65, (1.1, 3.4), arched=True, sill=CREAM)
            _window(m, outer, at, 0.65, (5.0, 7.4), sill=CREAM)
        _hip(m, pu, pv, ph, 3.4, TILE, 0.5)
        _chimney(m, sum(pu) / 2, front - 6.0, (ph + 1.6, ph + 4.0), shade(OCHRE, 0.85))
        _lamp(m, sign * 27.5, -1.2, 3.6)
        _bench(m, sign * 22.2, front + 0.8)
    _kiosk(m, 21.8, front + 3.2)
    _trolley(m, -22.6, front + 3.0)
    _name_board(m, -28.2, front + 0.3, 1.8)
    _signal_box(m, 27.6, front - 2.0)
    _stationmaster(m, 1.6, -1.4)
    return _in_cells(m)


def city_station() -> Model:
    """A city station of red brick dressed in pale stone: a high entrance hall with a great arched
    window and a clock in its gable over three doors, between two towers under copper domes,
    two-storey wings under mansard roofs with dormers, and a train shed of iron and glass on
    lattice columns along the platform either side of the hall; electric lamps, a kiosk, benches,
    trolleys and name boards on the platform before the hall."""
    m = Model()
    front = -7.0
    _paving(m, (-31.0, 31.0), (front - 1.0, 0.0), PAVING)
    hu, hv, hh = (-7.0, 7.0), (front - 15.0, front + 1.0), 12.5
    _walls(m, hu, hv, hh, STATION_BRICK, ASHLAR, 0.9)
    _band(m, hu, hv, 3.9, ASHLAR, 0.35, 0.08)
    _band(m, hu, hv, hh - 0.5, ASHLAR, 0.5, 0.18)
    _quoins(m, hu, hv, (0.9, hh), ASHLAR)
    hall = (1, hv[1], 1.0)
    _on(m, hall, _arched((-4.7, 4.7), (4.4, 12.0)), ASHLAR, 0.02)
    _on(m, hall, _arched((-4.2, 4.2), (4.6, 11.6)), GLASS, 0.04)
    with m.fine():
        for k in range(1, 6):
            at = -4.2 + k * 8.4 / 6
            top = 7.4 + math.sqrt(max(0.0, 4.2**2 - at**2))
            _rect(m, hall, (at - 0.07, at + 0.07), (4.6, top), IRON, 0.06)
        for z in (6.2, 7.4):
            _rect(m, hall, (-4.2, 4.2), (z - 0.06, z + 0.06), IRON, 0.06)
    for at in (-3.0, 0.0, 3.0):
        _door(m, hall, at, 0.9, 3.4, DOOR, arched=True)
    _gable_across(m, hu, hv, hh, 5.0, ROOF_SLATE, STATION_BRICK, 0.5)
    _clock_face(m, hall, 0.0, hh + 1.9, 1.1, ASHLAR)
    _finial(m, 0.0, hv[1] + 0.3, hh + 5.0, 2.0)
    _lantern(m, 0.0, sum(hv) / 2, hh + 4.2)
    for sign in (-1.0, 1.0):
        tu = (7.0, 12.4) if sign > 0 else (-12.4, -7.0)
        tv, th = (front - 4.4, front + 1.4), 20.0
        _walls(m, tu, tv, th, STATION_BRICK, ASHLAR, 0.9)
        for z in (3.9, 9.0, 14.5):
            _band(m, tu, tv, z, ASHLAR, 0.35, 0.1)
        _band(m, tu, tv, th - 0.6, ASHLAR, 0.6, 0.2)
        _quoins(m, tu, tv, (0.9, th), ASHLAR)
        mid = sum(tu) / 2
        towards = (1, tv[1], 1.0)
        _window(m, towards, mid, 0.7, (1.2, 3.4), arched=True, sill=ASHLAR)
        _window(m, towards, mid, 0.7, (5.0, 8.0), arched=True, sill=ASHLAR)
        _window(m, towards, mid, 0.6, (10.5, 13.2), arched=True, sill=ASHLAR)
        outer = (0, tu[1] if sign > 0 else tu[0], sign)
        for z in ((5.0, 8.0), (10.5, 13.2)):
            _window(m, outer, front - 1.5, 0.7, z, arched=True, sill=ASHLAR)
        for wall, at in ((towards, mid), (outer, front - 1.5)):
            _arcade(m, wall, (at - 2.0, at + 2.0), 2, (15.6, 18.6), PANE, ASHLAR)
        m.box((tu[0] - 0.3, tu[1] + 0.3), (tv[0] - 0.3, tv[1] + 0.3), (th, th + 0.5), ASHLAR)
        _dome(m, mid, sum(tv) / 2, 2.9, (th + 0.5, th + 4.6), VERDIGRIS)
        lathe(
            m,
            mid,
            sum(tv) / 2,
            [(th + 4.4, 0.7), (th + 5.6, 0.7), (th + 5.7, 0.9), (th + 6.0, 0.0)],
            VERDIGRIS,
            sides=8,
        )
        _finial(m, mid, sum(tv) / 2, th + 6.0, 2.0)
        wu = (12.4, 30.5) if sign > 0 else (-30.5, -12.4)
        wv, wh = (front - 9.5, front), 9.2
        _walls(m, wu, wv, wh, STATION_BRICK, ASHLAR, 0.9)
        _band(m, wu, wv, 4.5, ASHLAR, 0.3, 0.08)
        _band(m, wu, wv, wh - 0.4, ASHLAR, 0.4, 0.15)
        _quoins(m, wu, wv, (0.9, wh), ASHLAR)
        count = 5
        for k in range(count):
            at = wu[0] + (k + 0.5) * (wu[1] - wu[0]) / count
            _window(m, (1, front, 1.0), at, 0.75, (5.4, 7.9), sill=ASHLAR)
            _window(m, (1, wv[0], -1.0), at, 0.75, (1.2, 3.6), arched=True)
            _window(m, (1, wv[0], -1.0), at, 0.75, (5.4, 7.9))
        outer = (0, wu[1] if sign > 0 else wu[0], sign)
        for at in (front - 2.6, front - 6.8):
            _window(m, outer, at, 0.75, (1.2, 3.6), arched=True, sill=ASHLAR)
            _window(m, outer, at, 0.75, (5.4, 7.9), sill=ASHLAR)
        _mansard(m, wu, wv, wh, 2.8, 1.1, ROOF_SLATE, 1.4)
        for k in range(count):
            at = wu[0] + (k + 0.5) * (wu[1] - wu[0]) / count
            _dormer(m, at, front - 0.6, wh + 0.6, ROOF_SLATE, ASHLAR)
        _chimney(m, sum(wu) / 2, front - 6.0, (wh + 3.0, wh + 5.0), STATION_BRICK)
        _pitched_shed(m, (wu[0] + 0.3, wu[1] - 0.3), (front, -0.3), (6.0, 8.6))
        _arc_lamp(m, sign * 5.2, -1.4)
        _bench(m, sign * 3.4, hv[1] + 0.8)
    _kiosk(m, -2.4, -3.6)
    _trolley(m, 2.6, -3.3, 4)
    _name_board(m, 0.0, -1.6, 1.6)
    _stationmaster(m, 7.6, -1.3)
    return _in_cells(m)


def grand_central() -> Model:
    """A grand central station of pale stone: a concourse under a copper barrel vault behind a
    giant arched window between paired columns crowned with statues, a clock tower with clocks on
    three sides, a belfry and an octagonal copper spire, two-storey wings of arches under mansard
    roofs ending in pavilions under copper domes, and great arched train sheds of iron and glass
    along the platform either side of the concourse; electric lamps, kiosks, benches, trolleys and
    name boards before the concourse."""
    m = Model()
    front = -8.0
    _paving(m, (-31.5, 31.5), (front - 1.0, 0.0), PAVING)
    cu, cv, ch = (-8.0, 8.0), (front - 14.0, front + 1.2), 14.0
    _walls(m, cu, cv, ch, ASHLAR, STONE, 1.0)
    _band(m, cu, cv, 4.2, CREAM, 0.4, 0.1)
    _band(m, cu, cv, ch - 0.6, CREAM, 0.6, 0.22)
    concourse = (1, cv[1], 1.0)
    part = Model()
    part.vault((cv[0] - 0.3, cv[1] + 0.3), 8.3, (ch, ch + 7.0), VERDIGRIS)
    with part.fine():
        for k in range(1, 7):
            at = cv[0] + k * (cv[1] - cv[0]) / 7
            part.vault((at - 0.1, at + 0.1), 8.4, (ch, ch + 7.1), shade(VERDIGRIS, 0.8))
    _placed(m, part, math.pi / 2, 0.0, 0.0)
    _on(m, concourse, _arched((-8.3, 8.3), (ch, ch + 7.0), 12), CREAM, 0.33)
    _on(m, concourse, _arched((-6.0, 6.0), (4.6, ch + 5.2), 12), shade(CREAM, 0.9), 0.35)
    _on(m, concourse, _arched((-5.4, 5.4), (4.9, ch + 4.6), 12), GLASS, 0.37)
    with m.fine():
        for k in range(1, 8):
            at = -5.4 + k * 10.8 / 8
            top = ch + 4.6 - 5.4 + math.sqrt(max(0.0, 5.4**2 - at**2))
            _rect(m, concourse, (at - 0.08, at + 0.08), (4.9, top), IRON, 0.4)
        for z in (7.6, 10.4, ch - 0.8):
            _rect(m, concourse, (-5.4, 5.4), (z - 0.08, z + 0.08), IRON, 0.4)
    for at in (-3.4, 0.0, 3.4):
        _door(m, concourse, at, 1.0, 3.8, DOOR, arched=True)
    for at in (-7.2, 7.2):
        m.box((at - 0.6, at + 0.6), (cv[1], cv[1] + 0.8), (1.0, ch + 0.4), CREAM)
        _finial(m, at, cv[1] + 0.4, ch + 0.4, 2.6, ASHLAR)
    tu, tv, th = (-14.6, -8.6), (front - 5.0, front + 1.0), 30.0
    _walls(m, tu, tv, th, ASHLAR, STONE, 1.0)
    for z in (4.2, 11.0, 18.0):
        _band(m, tu, tv, z, CREAM, 0.4, 0.1)
    _band(m, tu, tv, th - 0.7, CREAM, 0.7, 0.25)
    _quoins(m, tu, tv, (1.0, th), CREAM)
    mid_u, mid_v = sum(tu) / 2, sum(tv) / 2
    sides = ((1, tv[1], 1.0, mid_u), (0, tu[0], -1.0, mid_v), (0, tu[1], 1.0, mid_v))
    for axis, at, facing, along in sides:
        wall = (axis, at, facing)
        _window(m, wall, along, 0.7, (6.0, 9.4), arched=True)
        _window(m, wall, along, 0.7, (12.6, 16.4), arched=True)
        _clock_face(m, wall, along, 21.4, 1.6, GILT)
        _arcade(m, wall, (along - 2.4, along + 2.4), 2, (24.0, 28.4), PANE, CREAM)
    m.box((tu[0] - 0.4, tu[1] + 0.4), (tv[0] - 0.4, tv[1] + 0.4), (th, th + 0.6), CREAM)
    for du in (tu[0] - 0.1, tu[1] + 0.1):
        for dv in (tv[0] - 0.1, tv[1] + 0.1):
            _finial(m, du, dv, th + 0.6, 1.6, CREAM)
    lathe(m, mid_u, mid_v, [(th + 0.6, 3.0), (th + 2.0, 2.6), (th + 12.0, 0.0)], VERDIGRIS, sides=8)
    _finial(m, mid_u, mid_v, th + 11.6, 2.4)
    for sign in (-1.0, 1.0):
        wu = (8.0, 24.5) if sign > 0 else (-24.5, -14.6)
        wv, wh = (front - 9.0, front), 11.0
        _walls(m, wu, wv, wh, ASHLAR, STONE, 1.0)
        _band(m, wu, wv, 5.4, CREAM, 0.35, 0.1)
        _band(m, wu, wv, wh - 0.5, CREAM, 0.5, 0.18)
        count = max(2, round((wu[1] - wu[0]) / 3.2))
        _arcade(m, (1, front, 1.0), wu, count, (1.0, 4.8), PANE, CREAM)
        for k in range(count):
            at = wu[0] + (k + 0.5) * (wu[1] - wu[0]) / count
            _window(m, (1, front, 1.0), at, 0.7, (6.4, 9.2), sill=CREAM)
            _window(m, (1, wv[0], -1.0), at, 0.7, (1.4, 4.2), arched=True)
            _window(m, (1, wv[0], -1.0), at, 0.7, (6.4, 9.2))
        _mansard(m, wu, wv, wh, 3.0, 1.2, ROOF_SLATE, 1.5)
        for k in range(count):
            at = wu[0] + (k + 0.5) * (wu[1] - wu[0]) / count
            _dormer(m, at, front - 0.6, wh + 0.6, ROOF_SLATE, CREAM)
        _arched_shed(m, (wu[0] + 0.2, wu[1] - 0.2), (front, -0.3), (6.0, 10.2))
        pu = (24.5, 31.0) if sign > 0 else (-31.0, -24.5)
        pv, ph = (front - 10.0, front + 0.6), 14.0
        _walls(m, pu, pv, ph, ASHLAR, STONE, 1.0)
        _band(m, pu, pv, 5.4, CREAM, 0.35, 0.1)
        _band(m, pu, pv, ph - 0.6, CREAM, 0.6, 0.22)
        _quoins(m, pu, pv, (1.0, ph), CREAM)
        mid = sum(pu) / 2
        for wall, at in (
            ((1, pv[1], 1.0), mid),
            ((0, pu[1] if sign > 0 else pu[0], sign), front - 4.7),
        ):
            _window(m, wall, at, 0.9, (1.4, 4.6), arched=True, sill=CREAM)
            _window(m, wall, at, 0.8, (6.4, 9.4), sill=CREAM)
            _window(m, wall, at, 0.8, (10.4, 12.6), arched=True, sill=CREAM)
        m.box((pu[0] - 0.3, pu[1] + 0.3), (pv[0] - 0.3, pv[1] + 0.3), (ph, ph + 1.0), CREAM)
        _dome(m, mid, sum(pv) / 2, 3.4, (ph + 1.0, ph + 6.0), VERDIGRIS)
        _finial(m, mid, sum(pv) / 2, ph + 5.8, 2.0)
        _arc_lamp(m, sign * 6.0, -1.4, 6.0)
        _bench(m, sign * 2.6, cv[1] + 1.0)
    _kiosk(m, -3.6, -3.4)
    _trolley(m, 3.4, -3.0, 4)
    _name_board(m, 0.4, -1.9, 1.6)
    _stationmaster(m, -7.6, -1.3)
    return _in_cells(m)


def platform_house() -> Model:
    """The house of a platform added to a station: a waiting hall of red brick dressed in stone
    under a hipped slate roof, with tall arched windows, a canopy on cast-iron columns along its
    front, lamps, benches, a trolley and a name board."""
    m = Model()
    front = -4.6
    _paving(m, (-15.0, 15.0), (front - 0.8, 0.0), PAVING)
    u, v, high = (-7.0, 7.0), (front - 5.4, front), 5.2
    _walls(m, u, v, high, STATION_BRICK, ASHLAR, 0.7)
    _band(m, u, v, high - 0.4, ASHLAR, 0.4, 0.12)
    _quoins(m, u, v, (0.7, high), ASHLAR)
    for at in (-5.0, -2.5, 2.5, 5.0):
        _window(m, (1, front, 1.0), at, 0.6, (1.0, 3.6), arched=True, sill=ASHLAR)
        _window(m, (1, v[0], -1.0), at, 0.6, (1.0, 3.6), arched=True)
    _door(m, (1, front, 1.0), 0.0, 0.8, 3.4, DOOR, arched=True)
    for wall in ((0, u[0], -1.0), (0, u[1], 1.0)):
        _window(m, wall, front - 2.7, 0.6, (1.0, 3.6), arched=True, sill=ASHLAR)
    _hip(m, u, v, high, 2.6, ROOF_SLATE, 0.45)
    _chimney(m, 3.0, front - 2.7, (high + 1.4, high + 3.0), STATION_BRICK)
    _canopy(
        m, (-7.4, 7.4), front, 3.4, (4.4, 5.0), CANOPY, VALANCE, RAILWAY_GREEN, 4.0, glazed=True
    )
    for at in (-11.0, 11.0):
        _lamp(m, at, -1.2, 3.6)
    _bench(m, -9.2, front + 0.5)
    _trolley(m, 9.4, front + 2.0)
    _name_board(m, -12.6, front + 0.2, 1.7)
    return _in_cells(m)


# Each station's model.
LEVELS: dict[str, Callable[[], Model]] = {
    "station": wooden_halt,
    "station_2": brick_station,
    "station_3": town_station,
    "station_4": city_station,
    "station_5": grand_central,
    "platform": platform_house,
}


def by_platform(build: Callable[[], Model], heading: float) -> Model:
    """The station built by `build`, turned `heading`, standing on its platform inside its own
    hex: what reaches furthest towards the track, a canopy, wall or train shed, by the edge of the
    platform along the track with that edge showing in front of it, its middle by the middle of
    the hex along the track, and as big as it can be (_fit) so that whichever way its track runs,
    none of it reaches past the hex's edges. Its paving is left out of the picture: the track
    art lays the platform each level is built with (railroads.ui.pixel.track_art.PLATFORM_LOOKS)
    under it, and the paving only marks how far towards the track the platform reaches."""
    m = build()
    m.faces = [face for face in m.faces if not _paving_face(face)]
    scale, front = _fit(build)
    m = stretched(m, scale, scale)
    slide, shift = _centred(heading), _front_at(heading) - front * scale
    m.move(0, slide, shift)
    m.footprints = [
        ((u[0] + slide, u[1] + slide), (v[0] + shift, v[1] + shift)) for u, v in m.footprints
    ]
    return m


def _paving_face(face: Face) -> bool:
    """Whether a face is a piece of a station's paving (_paving), lying flat just over the
    ground."""
    return face.normal[2] > 0.99 and max(corner[2] for corner in face.corners) <= PAVING_HIGH


def _plan(build: Callable[[], Model]) -> npt.NDArray[np.float64]:
    """Where the corners of a model's faces drawn at every zoom lie on the ground, u by v."""
    return np.array([c[:2] for face in build().faces if not face.fine for c in face.corners])


@cache
def _fit(build: Callable[[], Model]) -> tuple[float, float]:
    """How big a station house is drawn, at most its full size, so that standing on its
    platform (by_platform) its plan lies inside its hex whichever way its track runs, and how far
    towards the track from where it stands it reaches at full size: by its faces drawn at every
    zoom, so it is the same size at all of them."""
    plan = _plan(build)
    front = float(plan[:, 1].max())
    scale = 1.0
    while scale > FIT_STEP**100 and not all(
        _inside(plan, scale, front, math.radians(heading)) for heading in TURNED_LINES.values()
    ):
        scale *= FIT_STEP
    return scale, front


def _inside(plan: npt.NDArray[np.float64], scale: float, front: float, heading: float) -> bool:
    """Whether a house's plan, drawn `scale` times its size and turned `heading` by its
    platform, lies inside its hex."""
    u = plan[:, 0] * scale + _centred(heading)
    v = plan[:, 1] * scale + _front_at(heading) - front * scale
    cos, sin = math.cos(heading), math.sin(heading)
    x, y = _stands_at(heading)
    ground = np.stack([x + u * cos - v * sin, y + u * sin + v * cos], axis=1)
    return bool((ground @ HEX_EDGES.T).max() <= APOTHEM + 1e-9)


def _centred(heading: float) -> float:
    """How far along its track, in cells, a house turned `heading` moves to stand by the middle
    of its hex: set back square to the track across the picture (_stands_at), it stands off the
    middle along track slanting across the map."""
    return -float(_stands_at(heading) @ (math.cos(heading), math.sin(heading)))


def _front_at(heading: float) -> float:
    """How far across from where a house turned `heading` stands, in cells, the edge of its
    platform by the track lies, less PLATFORM_EDGE (railroads.ui.pixel.track_art, which needs
    this module's package first): the cells across the track fill more or less of the picture
    by the way it runs."""
    gap = SET_BACK - BANK / 2 - PLATFORM_EDGE
    return gap * _cell() / _reach(heading)


def _towards(heading: float) -> tuple[npt.NDArray[np.float64], float]:
    """Which way across the picture, square to track turned `heading`, a house's front faces,
    and how many pixels a cell across that track takes that way."""
    plane = PROJECTION.matrix
    along = plane @ (math.cos(heading), math.sin(heading))
    across = plane @ (-math.sin(heading), math.cos(heading))
    square = np.array([-along[1], along[0]]) / float(np.hypot(*along))
    reach = float(across @ square)
    return (square if reach > 0 else -square), abs(reach)


def _reach(heading: float) -> float:
    return _towards(heading)[1]


def _stands_at(heading: float) -> npt.NDArray[np.float64]:
    """Where a house turned `heading` stands from the middle of its hex, in cells: SET_BACK cells
    of the picture's width from its track square across the picture, away from the track
    (railroads.ui.pixel.scenery)."""
    facing, _ = _towards(heading)
    return np.linalg.solve(PROJECTION.matrix, -facing * SET_BACK * _cell())


def turned(build: Callable[[], Model], heading: float) -> Callable[[], Sprite]:
    """The sprite of a station built by `build`, turned `heading` radians and standing on its
    platform."""
    return modelled(
        partial(by_platform, build, heading), shadow=SHADOW, heading=heading, paved=True
    )


SQUARE_STATIONS = {name: turned(build, HEADING) for name, build in LEVELS.items()}

TURNED_STATIONS = {
    f"{name}_{line}": turned(build, math.radians(heading))
    for name, build in LEVELS.items()
    for line, heading in TURNED_LINES.items()
}
