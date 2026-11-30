"""Dirt tracks, the kerbs and pavements of streets, and asphalt (railroads.ui.pixel.road_surfaces)
as the CPU works them out at every pixel of the picture, as the graphics card does in
railroads.ui.pixel.ground_glsl (DRESS): which road each point belongs to, how far it lies from the
roads and from the line of its own, and the colour of the track, kerb, pavement or asphalt there
and how fully it covers what lies under it. A street's setts are laid with the other setts
(railroads.ui.pixel.ground.road_cover), its kerbs and pavements over them.

The textures are measured in metres on the plane (ROAD_METRES to a cell), the ruts, lines,
kerbs and flagstones across and along each road from where it starts. A pixel covers part of a
line by how much of the line its width across the road takes, so lines stay smooth at every
zoom."""

import numpy as np
import numpy.typing as npt

from railroads.sim.grids import FloatArray
from railroads.ui.pixel.ground_palette import (
    ASPHALT,
    ASPHALT_HALF,
    DASH,
    DASH_EVERY,
    EDGE_LINE,
    FLAG,
    GRASS_MIDDLE,
    GUTTER,
    KERB_STONE,
    KERB_WIDE,
    LINE_HALF,
    LINE_LEAST,
    PATCH,
    PAVEMENT,
    PAVING,
    PAVING_JOINT,
    ROAD_HALF,
    ROAD_METRES,
    ROAD_PAINT,
    ROAD_SOFT,
    ROAD_WAVER,
    ROAD_WAVER_SIZE,
    RUT_FROM_MIDDLE,
    RUT_WIDE,
    STREET_SETTS,
    TRACK_DRY,
    TRACK_EARTH,
    TRACK_FRAY,
    TRACK_HALF,
    TRACK_PUDDLE,
    TRACK_RUT,
)
from railroads.ui.pixel.noise import noise, table_hash
from railroads.ui.pixel.road_surfaces import ASPHALT as PAVED
from railroads.ui.pixel.road_surfaces import DIRT, STREET

type Floats = npt.NDArray[np.float32]

# How far from its line each kind of road reaches, in cells: a track, and streets and asphalt
# with their pavements.
OUTER = {
    DIRT: TRACK_HALF + TRACK_FRAY,
    STREET: ASPHALT_HALF + PAVEMENT,
    PAVED: ASPHALT_HALF + PAVEMENT,
}
# How far past where a road reaches a point is still looked at, in cells.
FINE_MARGIN = 0.03
# Where each road's table row keeps its surface and whether roads meet it at its two ends
# (railroads.ui.pixel.ground.Ground.road_table).
KIND, JOIN_START, JOIN_END = 4, 5, 6


def nearest_roads(
    x: FloatArray, y: FloatArray, table: FloatArray, reach: float
) -> tuple[FloatArray, FloatArray, FloatArray, npt.NDArray[np.int64]]:
    """For each plane point: how far it lies from the nearest road in `table` (rows of x0, y0,
    x1, y1 and more), how far across that road's line it lies (to the right of it going from its
    start positive), how far along from its start, and which row it is; points further than
    `reach` from every road keep an infinite distance and row 0."""
    distance = np.full(x.shape, np.inf)
    across = np.zeros(x.shape)
    along = np.zeros(x.shape)
    which = np.zeros(x.shape, dtype=np.int64)
    for row, (x0, y0, x1, y1) in enumerate(table[:, :4].tolist()):
        near = (x > min(x0, x1) - reach) & (x < max(x0, x1) + reach)
        near &= (y > min(y0, y1) - reach) & (y < max(y0, y1) + reach)
        at = np.nonzero(near)
        if not at[0].size:
            continue
        px, py = x[at] - x0, y[at] - y0
        dx, dy = x1 - x0, y1 - y0
        length = float(np.hypot(dx, dy))
        t = np.clip((px * dx + py * dy) / (length * length), 0, 1)
        d = np.hypot(px - t * dx, py - t * dy)
        closer = d < distance[at]
        hit = tuple(index[closer] for index in at)
        distance[hit] = d[closer]
        across[hit] = ((px * dy - py * dx) / length)[closer]
        along[hit] = (t * length)[closer]
        which[hit] = row
    return distance, across, along, which


def _ink(offset: FloatArray, half: float, foot: FloatArray) -> FloatArray:
    """How much of a pixel `foot` metres across a line `half` metres either side of its middle
    covers, `offset` metres from that middle; never thinner than LINE_LEAST of a pixel."""
    wide = np.maximum(half, LINE_LEAST * foot)
    return np.clip((wide - np.abs(offset)) / foot + 0.5, 0, 1)


def _mix(colour: FloatArray, towards: npt.ArrayLike, share: FloatArray) -> FloatArray:
    return colour + (np.asarray(towards, dtype=np.float32) - colour) * share[..., None]


def _toned(colour: npt.ArrayLike, tone: FloatArray) -> FloatArray:
    return np.asarray(colour, dtype=np.float32) * tone[..., None]


def _smooth(edge0: float, edge1: float, value: FloatArray) -> FloatArray:
    t = np.clip((value - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def track(
    x: FloatArray, y: FloatArray, distance: FloatArray, across: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """The colour (0 to 255) of a dirt track at plane points and how fully it covers the grass:
    trodden earth in dry and damp patches, two ruts with the odd puddle, grass down the middle
    and tufts along its frayed edges."""
    mx, my = (x * ROAD_METRES).astype(np.float32), (y * ROAD_METRES).astype(np.float32)
    wide = np.abs(across * ROAD_METRES)
    tone = 1 + (noise(mx, my, 3.2, 140) - 0.5) * 0.3
    tone += (table_hash(np.floor(mx / 0.3), np.floor(my / 0.3), 141) - 0.5) * 0.12
    colour = _toned(TRACK_EARTH, tone)
    colour = _mix(colour, TRACK_DRY, np.clip((noise(mx, my, 2.2, 142) - 0.5) * 2.2, 0, 0.7))
    from_rut = np.abs(wide - RUT_FROM_MIDDLE)
    colour = _mix(colour, TRACK_RUT, 0.75 * np.exp(-((from_rut / RUT_WIDE) ** 2)))
    wet = noise(mx, my, 3.4, 143) * (noise(mx, my, 14.0, 144) > 0.55)
    puddle = (wet > 0.74) & (from_rut < 0.5 + (wet - 0.74) * 5)
    rim = (wet > 0.69) & ~puddle & (from_rut < 0.75)
    colour[rim] *= 0.72
    colour[puddle] = TRACK_PUDDLE
    fx, fy = x.astype(np.float32), y.astype(np.float32)
    waver = (noise(fx, fy, ROAD_WAVER_SIZE, 95) - 0.5) * ROAD_WAVER * 1.6
    fray = (noise(mx, my, 0.9, 145) - 0.5) * TRACK_FRAY
    fray += (table_hash(np.floor(mx / 0.5), np.floor(my / 0.5), 146) - 0.5) * TRACK_FRAY / 2
    cover = np.clip((TRACK_HALF + waver + fray - distance) / (ROAD_SOFT * 1.5), 0, 1)
    middle = 1 - _smooth(*GRASS_MIDDLE, wide)
    cover *= 1 - 0.85 * middle * np.clip(noise(mx, my, 1.4, 147) * 1.4 - 0.1, 0, 1)
    tufts = (noise(mx, my, 0.6, 148) > 0.6) & (distance > TRACK_HALF - 0.008)
    cover[tufts] *= 0.25
    return colour, cover.astype(np.float32)


def asphalt(
    x: FloatArray,
    y: FloatArray,
    distance: FloatArray,
    across: FloatArray,
    along: FloatArray,
    feet: tuple[FloatArray, FloatArray],
    dashed: npt.NDArray[np.bool_],
) -> tuple[FloatArray, FloatArray]:
    """The colour (0 to 255) of asphalt at plane points and how fully it covers the grass: the
    carriageway patched in places with its white lines, the kerb and its gutter, and the
    pavement beyond; `feet` is how many metres each pixel covers across and along the road and
    `dashed` where the middle line is painted."""
    mx, my = (x * ROAD_METRES).astype(np.float32), (y * ROAD_METRES).astype(np.float32)
    u, v = along * ROAD_METRES, across * ROAD_METRES
    out = distance * ROAD_METRES
    across_foot, _ = feet
    tone = 1 + (table_hash(np.floor(mx / 0.25), np.floor(my / 0.25), 150) - 0.5) * 0.14
    tone += (noise(mx, my, 4.0, 151) - 0.5) * 0.16
    tone *= np.where(
        table_hash(np.floor(u / PATCH[0]), np.floor(v / PATCH[1]), 152) > 0.86, 0.86, 1.0
    )
    colour = _toned(ASPHALT, tone)
    lines = _ink(out - (KERB - EDGE_LINE), LINE_HALF, across_foot)
    lines = np.maximum(lines, _ink(np.abs(v), LINE_HALF, across_foot) * dashed)
    colour = _kerbed(_mix(colour, ROAD_PAINT, lines), out, u, v, feet)
    return colour, _paved_cover(x, y, distance)


def street(
    x: FloatArray,
    y: FloatArray,
    distance: FloatArray,
    across: FloatArray,
    along: FloatArray,
    feet: tuple[FloatArray, FloatArray],
) -> tuple[FloatArray, FloatArray]:
    """The colour (0 to 255) of a street's kerb and pavement at plane points and how fully they
    cover its setts and the grass: from where its kerb starts out, as on asphalt."""
    out = distance * ROAD_METRES
    colour = _kerbed(
        _toned(STREET_SETTS, np.ones(out.shape)),
        out,
        along * ROAD_METRES,
        across * ROAD_METRES,
        feet,
    )
    kerbed = np.clip((out - KERB) / feet[0] + 0.5, 0, 1)
    return colour, (_paved_cover(x, y, distance) * kerbed).astype(np.float32)


# Where the kerb of a street or asphalt starts, in metres from the road's line.
KERB = ASPHALT_HALF * ROAD_METRES - KERB_WIDE


def _kerbed(
    colour: FloatArray,
    out: FloatArray,
    u: FloatArray,
    v: FloatArray,
    feet: tuple[FloatArray, FloatArray],
) -> FloatArray:
    """`colour` of a carriageway with the kerb, its gutter and the flagged pavement beyond laid
    over it, `out` metres from the road's line, `u` along and `v` across it."""
    across_foot, along_foot = feet
    stone = _ink(out - (KERB + KERB_WIDE / 2), KERB_WIDE / 2, across_foot)
    colour = _mix(colour, KERB_STONE, stone)
    colour = _mix(
        colour, GUTTER, _ink(out - (KERB + KERB_WIDE * 0.2), KERB_WIDE * 0.2, across_foot)
    )
    paved = np.clip((out - (KERB + KERB_WIDE)) / across_foot + 0.5, 0, 1)
    flag_u, flag_v = u / FLAG[0], v / FLAG[1]
    flags = _toned(PAVING, 0.9 + 0.16 * table_hash(np.floor(flag_u), np.floor(flag_v), 153))
    joint = np.maximum(
        _ink((flag_u - np.round(flag_u)) * FLAG[0], 0.04, along_foot),
        _ink((flag_v - np.round(flag_v)) * FLAG[1], 0.04, across_foot),
    )
    flags = _mix(flags, PAVING_JOINT, joint * 0.8)
    return colour + (flags - colour) * paved[..., None]


def _paved_cover(x: FloatArray, y: FloatArray, distance: FloatArray) -> FloatArray:
    """How fully a street or asphalt with its pavements covers the grass at plane points."""
    fx, fy = x.astype(np.float32), y.astype(np.float32)
    waver = (noise(fx, fy, ROAD_WAVER_SIZE, 95) - 0.5) * ROAD_WAVER * 0.3
    return np.clip((OUTER[PAVED] + waver - distance) / (ROAD_SOFT * 0.6), 0, 1).astype(np.float32)


def dashes(
    along: FloatArray,
    length: FloatArray,
    starts: npt.NDArray[np.bool_],
    ends: npt.NDArray[np.bool_],
) -> npt.NDArray[np.bool_]:
    """Where the dashed middle line of asphalt is painted, `along` cells from the start of a
    road `length` long: DASH metres of every DASH_EVERY, stopping short of the ends other roads
    meet."""
    metres = along * ROAD_METRES
    clear = ASPHALT_HALF * ROAD_METRES + 1.0
    painted = np.mod(metres, DASH_EVERY) < DASH
    painted &= ~starts | (metres > clear)
    painted &= ~ends | (metres < length * ROAD_METRES - clear)
    return painted


def feet_of(
    table: FloatArray, which: npt.NDArray[np.int64], to_plane: FloatArray, pixels: float
) -> tuple[FloatArray, FloatArray]:
    """How many metres a pixel covers across and along the road of each point (row `which` of
    `table`), `pixels` pixels to an art pixel, with `to_plane` taking art pixels to the plane."""
    x0, y0, x1, y1 = (table[which, n] for n in range(4))
    length = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    (a, b), (c, d) = to_plane
    across = (np.abs(-uy * a + ux * c) + np.abs(-uy * b + ux * d)) / pixels * ROAD_METRES
    along = (np.abs(ux * a + uy * c) + np.abs(ux * b + uy * d)) / pixels * ROAD_METRES
    return across, along


# The widest any road reaches from its line, in cells, setts included.
WIDEST = max(*OUTER.values(), ROAD_HALF + ROAD_SOFT)
