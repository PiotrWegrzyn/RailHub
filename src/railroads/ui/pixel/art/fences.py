"""The railings round the sixths of a cell a works stands on: black iron on a low stone plinth,
inside the road along the cell's edge, with a gate on the edge nearest the viewer whose ironwork
and finials are painted in the colour of the works' rarity (railroads.sim.rarity), so a works
shows its rarity at its gate and nowhere else.

A railing runs along one edge of a hex. Opposite edges run the same way, so three drawings cover
all six: FENCE_SIDES, the edges a railing of each faces (railroads.sim.grids.HexGrid.corners),
each anchored on the middle of its edge."""

import math
from functools import partial

from railroads.sim.grids import HEX_RADIUS
from railroads.sim.ports import TIER_COLOURS, Tier
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.painter import Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, SCALE, _bar
from railroads.ui.pixel.projection import RGB, Point

FENCE_SIDES = (0, 1, 2)
# How far in from the edge of its cell a railing stands, in cells: past the road along it
# (railroads.ui.pixel.ground_palette.ROAD_HALF) and its kerb.
FENCE_INSET = 0.085
# How many metres a cell is across at the scale of the buildings.
CELL_METRES = PIXEL_CELL_WIDTH / SCALE / METRE

PLINTH = 0.45
RAILING = 1.7
PIER = 2.3
GATE_PIER = 2.9
FINIAL = 0.55
BAR_EVERY = 0.32
POST_EVERY = 8
GATE_SHARE = 0.11

# How brightly the plinth of a railing along each of FENCE_SIDES is lit, facing the light from
# the upper left or away from it.
FACE_LIGHT = (0.9, 0.78, 1.0)

IRON: RGB = (38, 42, 40)
STONE: RGB = (178, 172, 160)
COPING: RGB = (206, 200, 188)


def fence_name(side: int, tier: Tier | None = None) -> str:
    """The sprite of the railing along `side` of a cell, with a gate in `tier`'s colour if given."""
    side %= 3
    return f"fence_{side}" if tier is None else f"fence_{side}_{tier.value}"


def edge_ends(side: int) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """Where a railing along `side` of a cell starts, ends and has its middle, on the plane in
    cells from the cell's centre."""
    out = (0.5 - FENCE_INSET) / math.cos(math.pi / 6)
    middle = 0.5 - FENCE_INSET
    turn = math.radians(60 * side)
    a = (out * math.cos(turn - math.pi / 6), out * math.sin(turn - math.pi / 6))
    b = (out * math.cos(turn + math.pi / 6), out * math.sin(turn + math.pi / 6))
    return a, b, (middle * math.cos(turn), middle * math.sin(turn))


def _units(x: float, y: float) -> Point:
    return x * PIXEL_CELL_WIDTH / SCALE, y * PIXEL_CELL_WIDTH * TILT / SCALE


def railing(side: int, tier: Tier | None = None) -> Sprite:
    """The railing along `side` of a cell, a stone pier at either end, with a gate in the middle
    in `tier`'s colour if given, anchored on the middle of its foot."""
    a, b, middle = edge_ends(side)
    start = _units(a[0] - middle[0], a[1] - middle[1])
    end = _units(b[0] - middle[0], b[1] - middle[1])
    length = HEX_RADIUS * (1 - FENCE_INSET / 0.5) * CELL_METRES
    width = abs(end[0] - start[0]) + 12
    height = abs(end[1] - start[1]) + (GATE_PIER + FINIAL + 1) * METRE + 6
    p = Painter(width, height, (width / 2, height - abs(end[1] - start[1]) / 2 - 3))
    if start[1] > end[1]:
        start, end = end, start
    _draw(p, start, end, length, tier, FACE_LIGHT[side % 3])
    return p.sprite()


def _along(a: Point, b: Point, t: float, up: float = 0.0) -> Point:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - up * METRE


def _draw(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    face = shade(STONE, light)
    p.polygon([a, b, _along(a, b, 1, PLINTH), _along(a, b, 0, PLINTH)], face)
    _bar(p, _along(a, b, 0, PLINTH), _along(a, b, 1, PLINTH), 0.12 * m, COPING)
    gate = (0.5 - GATE_SHARE / 2, 0.5 + GATE_SHARE / 2) if tier is not None else (2.0, 2.0)
    paint = TIER_COLOURS[tier] if tier is not None else IRON
    bars = max(2, round(length / BAR_EVERY))
    for k in range(bars + 1):
        t = k / bars
        inside = gate[0] <= t <= gate[1]
        thick = 0.16 if k % POST_EVERY == 0 and not inside else 0.07
        colour = shade(paint, 0.85) if inside else IRON
        _bar(p, _along(a, b, t, PLINTH), _along(a, b, t, PLINTH + RAILING), thick * m, colour)
    for lift in (PLINTH + 0.25, PLINTH + RAILING - 0.12):
        for t0, t1, colour in ((0.0, gate[0], IRON), (gate[1], 1.0, IRON), (*gate, paint)):
            if t1 > t0 and t0 < 1:
                _bar(p, _along(a, b, t0, lift), _along(a, b, min(t1, 1.0), lift), 0.1 * m, colour)
    for t in (0.0, 1.0):
        _pier(p, _along(a, b, t), PIER, None)
    if tier is not None:
        for t in gate:
            _pier(p, _along(a, b, t), GATE_PIER, paint)


def _pier(p: Painter, foot: Point, high: float, finial: RGB | None) -> None:
    m = METRE
    x, y = foot
    half = 0.32 * m
    p.polygon(
        [(x - half, y), (x, y + half / 2), (x, y + half / 2 - high * m), (x - half, y - high * m)],
        STONE,
    )
    p.polygon(
        [(x, y + half / 2), (x + half, y), (x + half, y - high * m), (x, y + half / 2 - high * m)],
        shade(STONE, 0.78),
    )
    top = y - high * m
    p.polygon(
        [
            (x - half * 1.2, top),
            (x, top - half * 0.6),
            (x + half * 1.2, top),
            (x, top + half * 0.6),
        ],
        COPING,
    )
    if finial is not None:
        r = FINIAL * m / 2
        p.blob(x - r, top - 2 * r - half * 0.3, x + r, top - half * 0.3, finial)
        p.blob(
            x - r * 0.45,
            top - 1.8 * r - half * 0.3,
            x - r * 0.05,
            top - 1.3 * r - half * 0.3,
            shade(finial, 1.35),
        )


FENCES = {
    fence_name(side, tier): partial(railing, side, tier)
    for side in FENCE_SIDES
    for tier in (None, *Tier)
}
