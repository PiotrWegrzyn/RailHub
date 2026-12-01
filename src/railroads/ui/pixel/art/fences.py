"""The fences round the sixths of a cell a building stands on, inside the road along the cell's
edge, with a gate on the edge nearest the viewer painted in the colour of the building's rarity
(railroads.sim.rarity), so every building shows its rarity at its gate and nowhere else.

Each kind of building has the fence that suits it (FENCE_STYLES): black iron railings on a low
stone plinth round works, shops and churches, a white picket fence round a house, a low brick wall
with a railing round a tenement, a clipped hedge round a block of flats, a steel balustrade round
a skyscraper, and a timber post-and-rail fence with a field gate round what grows from the land:
painted white round a cattle ranch and red round a pig farm, and a dry-stone wall with a timber
gate round a sheep farm, so the
fences and walls parting their fields inside (railroads.ui.pixel.art.herds) run on into the same
fence round them.

A fence runs along one edge of a hex, one drawing of each style for each of the six
(FENCE_SIDES, railroads.sim.grids.HexGrid.corners). Each is anchored on the middle of its edge
rounded to whole art pixels from the cell's middle (FENCE_ANCHORS) and drawn from there to the
edge's very corners, so the fences of a cell share its grid of pixels at every zoom and meet at
its corners."""

import math
import random
from collections.abc import Callable
from functools import cache, partial

from railroads.sim.grids import HEX_RADIUS
from railroads.sim.ports import TIER_COLOURS, Tier
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.painter import Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, SCALE, _bar
from railroads.ui.pixel.projection import RGB, Point

FENCE_SIDES = tuple(range(6))
# How far in from the edge of its cell a fence stands, in cells: past the road along it
# (railroads.ui.pixel.ground_palette.ROAD_HALF) and its kerb.
FENCE_INSET = 0.085
# How far out from the middle of its cell a building's foot may reach, as a share of the way to
# each edge: no further than its railing inside the road, FOOT_ROOM cells short of it.
FOOT_ROOM = 0.015
FOOT_REACH = 1 - 2 * (FENCE_INSET + FOOT_ROOM)
# How many metres a cell is across at the scale of the buildings.
CELL_METRES = PIXEL_CELL_WIDTH / SCALE / METRE
# How much of a fence's length its gate takes, in the middle.
GATE_SHARE = 0.11
# How tall the tallest fence stands with its gate, in metres, which sizes every fence's sprite.
TALLEST = 4.0

# How brightly the face of a fence along each of FENCE_SIDES is lit, facing the light from the
# upper left or away from it.
FACE_LIGHT = (0.9, 0.78, 1.0)

IRON: RGB = (38, 42, 40)
STONE: RGB = (178, 172, 160)
COPING: RGB = (206, 200, 188)
PICKET: RGB = (236, 234, 224)
BRICK: RGB = (150, 74, 54)
MORTAR: RGB = (186, 170, 150)
HEDGE: RGB = (44, 78, 34)
HEDGE_TOP: RGB = (128, 162, 70)
STEEL: RGB = (150, 156, 162)
CONCRETE: RGB = (176, 176, 170)
TIMBER: RGB = (150, 126, 96)
RED_RAIL: RGB = (156, 58, 46)
WHITE_RAIL: RGB = (226, 222, 206)

# The iron railing: its plinth, railing and piers, in metres, a bar every BAR_EVERY metres and a
# thicker post every POST_EVERY bars.
PLINTH = 0.45
RAILING = 1.7
PIER = 2.3
GATE_PIER = 2.9
FINIAL = 0.55
BAR_EVERY = 0.32
POST_EVERY = 8


def fence_name(style: str, side: int, tier: Tier | None = None) -> str:
    """The sprite of a fence of `style` along `side` of a cell, with a gate in `tier`'s colour if
    given."""
    side %= len(FENCE_SIDES)
    name = f"fence_{style}_{side}"
    return name if tier is None else f"{name}_{tier.value}"


@cache
def edge_ends(side: int) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """Where a fence along `side` of a cell starts, ends and has its middle, on the plane in cells
    from the cell's centre."""
    out = (0.5 - FENCE_INSET) / math.cos(math.pi / 6)
    middle = 0.5 - FENCE_INSET
    turn = math.radians(60 * side)
    a = (out * math.cos(turn - math.pi / 6), out * math.sin(turn - math.pi / 6))
    b = (out * math.cos(turn + math.pi / 6), out * math.sin(turn + math.pi / 6))
    return a, b, (middle * math.cos(turn), middle * math.sin(turn))


# Where each side's fence is anchored, in art pixels across and down from its cell's middle: the
# pixel the middle of the edge it runs along lies in, so a fence seen end on still covers it.
FENCE_ANCHORS: dict[int, tuple[int, int]] = {
    side: (
        math.floor(edge_ends(side)[2][0] * PIXEL_CELL_WIDTH),
        math.floor(edge_ends(side)[2][1] * PIXEL_CELL_WIDTH * TILT),
    )
    for side in FENCE_SIDES
}


def _units(x: float, y: float) -> Point:
    return x * PIXEL_CELL_WIDTH / SCALE, y * PIXEL_CELL_WIDTH * TILT / SCALE


def _along(a: Point, b: Point, t: float, up: float = 0.0) -> Point:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - up * METRE


def _wall(
    p: Painter, a: Point, b: Point, t0: float, t1: float, z0: float, z1: float, c: RGB
) -> None:
    """A flat face standing along the fence from `t0` to `t1` of its length, `z0` to `z1` metres
    up."""
    p.polygon(
        [_along(a, b, t0, z0), _along(a, b, t1, z0), _along(a, b, t1, z1), _along(a, b, t0, z1)], c
    )


def _post(p: Painter, foot: Point, high: float, half: float, colour: RGB, cap: RGB | None) -> None:
    """A square post `high` metres tall and `half` metres either side of its middle, lit on the
    left, with a cap of `cap` on top."""
    m = METRE
    x, y = foot
    w = half * m
    p.polygon(
        [(x - w, y), (x, y + w / 2), (x, y + w / 2 - high * m), (x - w, y - high * m)], colour
    )
    p.polygon(
        [(x, y + w / 2), (x + w, y), (x + w, y - high * m), (x, y + w / 2 - high * m)],
        shade(colour, 0.78),
    )
    top = y - high * m
    p.polygon(
        [(x - w * 1.2, top), (x, top - w * 0.6), (x + w * 1.2, top), (x, top + w * 0.6)],
        shade(colour, 1.12),
    )
    if cap is not None:
        r = 0.27 * m
        p.blob(x - r, top - 2 * r - w * 0.3, x + r, top - w * 0.3, cap)
        p.blob(
            x - r * 0.45,
            top - 1.8 * r - w * 0.3,
            x - r * 0.05,
            top - 1.3 * r - w * 0.3,
            shade(cap, 1.35),
        )


def _gate(tier: Tier | None) -> tuple[float, float]:
    return (0.5 - GATE_SHARE / 2, 0.5 + GATE_SHARE / 2) if tier is not None else (2.0, 2.0)


def _iron(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    _wall(p, a, b, 0, 1, 0, PLINTH, shade(STONE, light))
    _bar(p, _along(a, b, 0, PLINTH), _along(a, b, 1, PLINTH), 0.12 * m, COPING)
    gate = _gate(tier)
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
        _post(p, _along(a, b, t), PIER, 0.32, STONE, None)
    if tier is not None:
        for t in gate:
            _post(p, _along(a, b, t), GATE_PIER, 0.32, STONE, paint)


def _picket(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    gate = _gate(tier)
    paint = TIER_COLOURS[tier] if tier is not None else PICKET
    rng = random.Random(7)
    for lift in (0.3, 0.8):
        _bar(p, _along(a, b, 0, lift), _along(a, b, 1, lift), 0.07 * m, shade(PICKET, 0.82 * light))
    pickets = max(2, round(length / 0.34))
    for k in range(pickets + 1):
        t = k / pickets
        inside = gate[0] < t < gate[1]
        colour = shade(paint if inside else PICKET, light * rng.uniform(0.94, 1.04))
        x, y = _along(a, b, t)
        tall = 1.05 if inside else 0.95
        p.polygon(
            [
                (x - 0.055 * m, y),
                (x + 0.055 * m, y),
                (x + 0.055 * m, y - tall * m),
                (x, y - (tall + 0.12) * m),
                (x - 0.055 * m, y - tall * m),
            ],
            colour,
        )
    for t in range(11):
        foot = _along(a, b, t / 10)
        _post(p, foot, 1.1, 0.09, shade(PICKET, light), None)
    if tier is not None:
        for t in gate:
            _post(p, _along(a, b, t), 1.4, 0.13, PICKET, paint)


def _brick(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    gate = _gate(tier)
    paint = TIER_COLOURS[tier] if tier is not None else IRON
    for t0, t1 in ((0.0, min(gate[0], 1.0)), (min(gate[1], 1.0), 1.0)):
        if t1 <= t0:
            continue
        _wall(p, a, b, t0, t1, 0, 0.9, shade(BRICK, light))
        courses = 6
        for c in range(1, courses):
            z = 0.9 * c / courses
            _bar(p, _along(a, b, t0, z), _along(a, b, t1, z), 0.025 * m, shade(MORTAR, light * 0.9))
        _bar(p, _along(a, b, t0, 0.9), _along(a, b, t1, 0.9), 0.14 * m, COPING)
        bars = max(2, round(length * (t1 - t0) / 0.3))
        for k in range(bars + 1):
            t = t0 + (t1 - t0) * k / bars
            _bar(p, _along(a, b, t, 0.9), _along(a, b, t, 1.5), 0.06 * m, IRON)
        _bar(p, _along(a, b, t0, 1.45), _along(a, b, t1, 1.45), 0.07 * m, IRON)
    if tier is not None:
        bars = 6
        for k in range(bars + 1):
            t = gate[0] + (gate[1] - gate[0]) * k / bars
            _bar(p, _along(a, b, t, 0.05), _along(a, b, t, 1.6), 0.07 * m, shade(paint, 0.85))
        for lift in (0.4, 1.5):
            _bar(p, _along(a, b, gate[0], lift), _along(a, b, gate[1], lift), 0.08 * m, paint)
    for t in (0.0, 1.0, *([t for t in gate] if tier is not None else [])):
        _post(
            p, _along(a, b, t), 1.8, 0.28, BRICK, paint if tier is not None and 0 < t < 1 else None
        )


def _hedge(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    gate = _gate(tier)
    paint = TIER_COLOURS[tier] if tier is not None else IRON
    rng = random.Random(11)
    for t0, t1 in ((0.0, min(gate[0], 1.0)), (min(gate[1], 1.0), 1.0)):
        if t1 <= t0:
            continue
        _bar(p, _along(a, b, t0, 0.0), _along(a, b, t1, 0.0), 0.5 * m, (24, 34, 22))
        _wall(p, a, b, t0, t1, 0, 1.5, shade(HEDGE, light))
        _bar(p, _along(a, b, t0, 1.5), _along(a, b, t1, 1.5), 0.7 * m, shade(HEDGE_TOP, light))
        bumps = max(2, round(length * (t1 - t0) / 0.4))
        for k in range(bumps):
            t = t0 + (t1 - t0) * (k + rng.random()) / bumps
            x, y = _along(a, b, t, rng.uniform(0.25, 1.4))
            r = rng.uniform(0.12, 0.22) * m
            leaf = shade(HEDGE_TOP if rng.random() < 0.5 else HEDGE, light * rng.uniform(0.9, 1.15))
            p.blob(x - r, y - r / 2, x + r, y + r / 2, leaf)
    if tier is not None:
        bars = 6
        for k in range(bars + 1):
            t = gate[0] + (gate[1] - gate[0]) * k / bars
            _bar(p, _along(a, b, t, 0.05), _along(a, b, t, 1.35), 0.07 * m, shade(paint, 0.85))
        for lift in (0.35, 1.3):
            _bar(p, _along(a, b, gate[0], lift), _along(a, b, gate[1], lift), 0.08 * m, paint)
        for t in gate:
            _post(p, _along(a, b, t), 1.7, 0.26, STONE, paint)


def _steel(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    m = METRE
    gate = _gate(tier)
    paint = TIER_COLOURS[tier] if tier is not None else STEEL
    _wall(p, a, b, 0, 1, 0, 0.25, shade(CONCRETE, light))
    posts = max(2, round(length / 1.6))
    for k in range(posts + 1):
        t = k / posts
        if gate[0] < t < gate[1]:
            continue
        _bar(p, _along(a, b, t, 0.25), _along(a, b, t, 1.35), 0.09 * m, shade(STEEL, 0.8))
    for t0, t1 in ((0.0, min(gate[0], 1.0)), (min(gate[1], 1.0), 1.0)):
        if t1 <= t0:
            continue
        p.glaze(
            [
                _along(a, b, t0, 0.3),
                _along(a, b, t1, 0.3),
                _along(a, b, t1, 1.25),
                _along(a, b, t0, 1.25),
            ],
            (170, 200, 214),
            0.35,
        )
        _bar(p, _along(a, b, t0, 1.35), _along(a, b, t1, 1.35), 0.08 * m, shade(STEEL, 1.15))
    if tier is not None:
        _wall(p, a, b, gate[0], gate[1], 0.25, 1.4, shade(paint, light))
        for lift in (0.6, 1.0):
            _bar(
                p,
                _along(a, b, gate[0], lift),
                _along(a, b, gate[1], lift),
                0.05 * m,
                shade(paint, 0.7),
            )
        for t in gate:
            _post(p, _along(a, b, t), 1.9, 0.2, shade(STEEL, 0.9), None)


def _rail(
    p: Painter,
    a: Point,
    b: Point,
    length: float,
    tier: Tier | None,
    light: float,
    wood: RGB = TIMBER,
) -> None:
    m = METRE
    gate = _gate(tier)
    paint = TIER_COLOURS[tier] if tier is not None else wood
    rng = random.Random(5)
    for t0, t1 in ((0.0, min(gate[0], 1.0)), (min(gate[1], 1.0), 1.0)):
        if t1 <= t0:
            continue
        for lift in (0.55, 1.05):
            _bar(
                p,
                _along(a, b, t0, lift),
                _along(a, b, t1, lift),
                0.16 * m,
                shade(wood, light * 1.1),
            )
    posts = max(2, round(length / 2.6))
    for k in range(posts + 1):
        t = k / posts
        if gate[0] < t < gate[1]:
            continue
        _post(
            p,
            _along(a, b, t),
            1.25 * rng.uniform(0.94, 1.04),
            0.14,
            shade(wood, light * 0.9),
            None,
        )
    if tier is not None:
        for lift in (0.25, 0.5, 0.75, 1.0, 1.2):
            _bar(p, _along(a, b, gate[0], lift), _along(a, b, gate[1], lift), 0.07 * m, paint)
        _bar(
            p, _along(a, b, gate[0], 0.25), _along(a, b, gate[1], 1.2), 0.07 * m, shade(paint, 0.85)
        )
        for t in gate:
            _post(p, _along(a, b, t), 1.45, 0.13, wood, paint)


def _stone(p: Painter, a: Point, b: Point, length: float, tier: Tier | None, light: float) -> None:
    """A dry-stone wall the like of those parting a sheep farm's fields (sheep_farm.SheepWall),
    with a timber field gate in the middle painted in the colour of the building's rarity."""
    from railroads.ui.pixel.art.sheep_farm import SheepWall

    m = METRE
    gate = _gate(tier)
    f = Frame(0, 0)

    def ground(point: Point) -> tuple[float, float]:
        return (point[0] / m + 2 * point[1] / m) / 2, (point[0] / m - 2 * point[1] / m) / 2

    ends = ground(a), ground(b)
    long = math.dist(*ends)
    gap = (long * gate[0], long * gate[1]) if tier is not None else (2 * long, 2 * long)
    wall = SheepWall(list(ends), random.Random(9), (gap,), high=1.2)
    wall.cast(p, f)
    for _, draw in sorted(wall.items(p, f), key=lambda item: item[0]):
        draw()
    if tier is not None:
        paint = TIER_COLOURS[tier]
        for lift in (0.25, 0.5, 0.75, 1.0):
            _bar(p, _along(a, b, gate[0], lift), _along(a, b, gate[1], lift), 0.08 * m, paint)
        _bar(
            p, _along(a, b, gate[0], 0.25), _along(a, b, gate[1], 1.0), 0.08 * m, shade(paint, 0.85)
        )
        for t in gate:
            _post(p, _along(a, b, t), 1.35, 0.14, TIMBER, paint)


STYLES: dict[str, Callable[[Painter, Point, Point, float, Tier | None, float], None]] = {
    "iron": _iron,
    "picket": _picket,
    "brick": _brick,
    "hedge": _hedge,
    "steel": _steel,
    "rail": _rail,
    "red": partial(_rail, wood=RED_RAIL),
    "white": partial(_rail, wood=WHITE_RAIL),
    "stone": _stone,
}


def fence(style: str, side: int, tier: Tier | None = None) -> Sprite:
    """The fence of `style` along `side` of a cell, with a gate in the middle in `tier`'s colour if
    given, anchored at FENCE_ANCHORS[side]."""
    a, b, _ = edge_ends(side)
    ax, ay = FENCE_ANCHORS[side]
    x0, y0 = ax / PIXEL_CELL_WIDTH, ay / (PIXEL_CELL_WIDTH * TILT)
    start = _units(a[0] - x0, a[1] - y0)
    end = _units(b[0] - x0, b[1] - y0)
    length = HEX_RADIUS * (1 - FENCE_INSET / 0.5) * CELL_METRES
    left = min(start[0], end[0]) - 6
    top = min(start[1], end[1]) - TALLEST * METRE - 3
    right = max(start[0], end[0]) + 6
    bottom = max(start[1], end[1]) + 3
    p = Painter(right - left, bottom - top, (-left, -top))
    if start[1] > end[1]:
        start, end = end, start
    STYLES[style](p, start, end, length, tier, FACE_LIGHT[side % 3])
    return p.sprite()


FENCES = {
    fence_name(style, side, tier): partial(fence, style, side, tier)
    for style in STYLES
    for side in FENCE_SIDES
    for tier in (None, *Tier)
}
