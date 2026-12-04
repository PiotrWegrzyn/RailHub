"""Ports (railroads.sim.ports) built as small lit models (railroads.ui.pixel.art.built) at the
works' scale, filling their cell with their own ground and only their piers reaching out of it
over the water beside it: a port is a timber wharf with a siding, goods sheds and a pier out
to a head with a hand crane and a sailing barge, a big port a walled yard of gravel with a brick
warehouse, a harbour office, cranes and a stone pier, and a mega port a fenced container terminal
with a long warehouse and stacks of ribbed containers by two concrete piers, each with a gantry
crane over the water. A way runs from each out to the land at its cell's far edge, and trees and
bushes stand round it, so it sits among the land beside it. Each is drawn turned towards each way
the water can lie beside its cell (PORT_HEADINGS), its piers running out along u.

Models are in the works' cells: u and v across the ground, z up, the cell's middle at the
origin."""

import itertools
import math
import random
from collections.abc import Callable
from functools import cache

from railroads.ui.pixel.art.built import (
    WORN,
    cone,
    dome,
    gable_roof,
    modelled,
    spot,
    stretched,
    upright,
    walls,
    window,
)
from railroads.ui.pixel.art.harbour import (
    GLASS,
    SAIL,
    TRUCK_BLUE,
    TRUCK_YELLOW,
    WOOD,
    box_wagon,
    container_lorry,
    container_ship,
    dump_truck,
    flat_wagon,
    horse_cart,
    open_wagon,
    placed,
    rowing_boat,
    steamer,
)
from railroads.ui.pixel.art.painter import BRICK, RGB, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, SCALE
from railroads.ui.pixel.models import Face, Model

PILES: RGB = (88, 64, 46)
SLATE: RGB = (80, 86, 98)
QUAY: RGB = (150, 146, 136)
CONCRETE: RGB = (188, 186, 178)
EDGE: RGB = (226, 192, 40)
BOLLARD: RGB = (52, 50, 54)
DOORWAY: RGB = (52, 42, 36)
BARREL: RGB = (126, 82, 50)
CRATE: RGB = (156, 108, 62)
CRANE: RGB = (214, 168, 40)
GANTRY: RGB = (196, 74, 52)
CABIN: RGB = (232, 230, 222)
CABLE: RGB = (60, 58, 56)
HALL: RGB = (150, 166, 178)
HALL_ROOF: RGB = (112, 126, 138)
GRAVEL: RGB = (150, 142, 124)
COBBLES: RGB = (164, 158, 148)
QUAY_WALL: RGB = (112, 108, 100)
STONE_WALL: RGB = (196, 188, 172)
ASPHALT: RGB = (92, 94, 98)
LAMP: RGB = (250, 230, 160)
SACK: RGB = (204, 186, 146)
DARK_TIMBER: RGB = (122, 96, 70)
LOGS: RGB = (140, 102, 66)
RUT: RGB = (84, 70, 52)
COAL: RGB = (40, 40, 44)
SAND: RGB = (214, 190, 132)
WHITE_LINE: RGB = (226, 226, 220)
FLAG_RED: RGB = (176, 48, 42)
WHITEWASH: RGB = (236, 232, 218)
LEAVES: RGB = (78, 124, 50)
TRUNK: RGB = (92, 70, 50)
FENCE: RGB = (176, 146, 104)
STEEL_POST: RGB = (150, 154, 158)
OLD_TIMBER: RGB = (146, 128, 104)
TAR: RGB = (56, 48, 42)
SHED_BOARDS: RGB = (118, 94, 70)
FRAMING: RGB = (74, 56, 42)
DOOR_BOARDS: RGB = (104, 78, 54)
BOARDS: RGB = (156, 124, 88)
CLAY_TILES: RGB = (172, 86, 60)
FIELDSTONE: RGB = (146, 140, 128)
ROPE: RGB = (132, 114, 86)
CANVAS: RGB = (204, 194, 166)
ROOF_FELT: RGB = (78, 74, 72)
SHINGLES: RGB = (128, 100, 74)
EARTH: RGB = (176, 154, 116)
LOG_ENDS: RGB = (196, 160, 112)
CONTAINERS: tuple[RGB, ...] = (
    (176, 64, 52),
    (52, 104, 156),
    (64, 132, 84),
    (204, 150, 48),
    (130, 130, 136),
)

# The ways a port is drawn turned, its piers running that way on the map, in degrees from the
# map's x axis: every way a cell beside it lies on hexes.
PORT_HEADINGS = tuple(range(0, 360, 60))

# A container's length, width and height, in cells.
CONTAINER = (0.075, 0.028, 0.028)
# How much bigger the small port's horse and cart is drawn than its model, to the house's scale.
CART_SCALE = 1.6


def _deck(
    m: Model,
    u: tuple[float, float],
    half: float,
    v: float,
    height: float,
    deck: RGB,
    piles: RGB | None,
    every: float,
) -> None:
    """A pier along u from `u[0]` to `u[1]`, `half` either side of `v`, its deck `height` up:
    on piles every `every` if `piles` are given, else built solid, with planks or slabs across it
    up close and bollards along its sides."""
    v0, v1 = v - half, v + half
    if piles is None:
        m.box(u, (v0, v1), (0.0, height), deck)
    else:
        m.box(u, (v0, v1), (height - 0.006, height), deck)
        count = max(1, round((u[1] - u[0]) / every))
        for k in range(count + 1):
            at = u[0] + (u[1] - u[0]) * k / count
            for side in (v0 + 0.004, v1 - 0.004):
                m.box((at - 0.004, at + 0.004), (side - 0.004, side + 0.004), (0.0, height), piles)
    with m.fine():
        slats = max(2, round((u[1] - u[0]) / 0.02))
        for k in range(1, slats):
            at = u[0] + (u[1] - u[0]) * k / slats
            m.box((at - 0.0008, at + 0.0008), (v0, v1), (height, height + 0.0006), shade(deck, 0.8))
        for k in range(1, 5):
            at = u[0] + (u[1] - u[0]) * k / 5
            for side in (v0 + 0.005, v1 - 0.005):
                upright(m, at, side, 0.0035, (height, height + 0.01), BOLLARD)


def _crate(m: Model, u: float, v: float, z: float = 0.0, half: float = 0.012) -> None:
    m.box((u - half, u + half), (v - half, v + half), (z, z + 2 * half), CRATE)


def _barrel(m: Model, u: float, v: float, z: float = 0.0) -> None:
    upright(m, u, v, 0.008, (z, z + 0.022), BARREL)


def _container(m: Model, u: float, v: float, z: float, color: RGB, along_u: bool = True) -> None:
    """A shipping container standing at (u, v) on `z`: a long ribbed steel box with doors at one
    end up close."""
    length, width, height = CONTAINER
    du, dv = (length / 2, width / 2) if along_u else (width / 2, length / 2)
    m.box((u - du, u + du), (v - dv, v + dv), (z, z + height), color)
    with m.fine():
        ribs = 7
        for k in range(1, ribs):
            if along_u:
                at = u - du + 2 * du * k / ribs
                for side in (v - dv - 0.0005, v + dv + 0.0005):
                    m.box(
                        (at - 0.0012, at + 0.0012),
                        (side - 0.0003, side + 0.0003),
                        (z + 0.002, z + height - 0.002),
                        shade(color, 0.72),
                    )
            else:
                at = v - dv + 2 * dv * k / ribs
                for side in (u - du - 0.0005, u + du + 0.0005):
                    m.box(
                        (side - 0.0003, side + 0.0003),
                        (at - 0.0012, at + 0.0012),
                        (z + 0.002, z + height - 0.002),
                        shade(color, 0.72),
                    )
        m.box(
            (u - du, u + du),
            (v - dv, v + dv),
            (z + height, z + height + 0.0008),
            shade(color, 1.15),
        )


def _stack(
    m: Model, u: float, v: float, rows: int, tiers: tuple[int, ...], seed: int, along_u: bool
) -> None:
    """Containers in `rows` rows across from (u, v), each row `tiers[row]` high."""
    _, width, height = CONTAINER
    for row in range(rows):
        for tier in range(tiers[row % len(tiers)]):
            color = CONTAINERS[(seed + row * 3 + tier * 2) % len(CONTAINERS)]
            if along_u:
                _container(m, u, v + row * (width + 0.004), tier * height, color, True)
            else:
                _container(m, u + row * (width + 0.004), v, tier * height, color, False)


def crane(reach: float, high: float, load: RGB) -> Model:
    """A slewing crane on a portal of four legs, its lattice tower rising to a cabin under a
    long jib reaching `reach` out along u, a counterweight behind and a load on its hook."""
    m = Model()
    for lu in (-0.022, 0.022):
        for lv in (-0.022, 0.022):
            m.box((lu - 0.004, lu + 0.004), (lv - 0.004, lv + 0.004), (0.0, 0.05), CRANE)
    m.box((-0.028, 0.028), (-0.028, 0.028), (0.05, 0.062), shade(CRANE, 0.8))
    m.box((-0.01, 0.01), (-0.01, 0.01), (0.062, high), CRANE)
    with m.fine():
        rungs = 10
        for k in range(rungs):
            z = 0.062 + (high - 0.062) * k / rungs
            m.box((-0.0108, 0.0108), (-0.0108, 0.0108), (z, z + 0.002), shade(CRANE, 0.65))
    m.box((-0.02, 0.022), (-0.016, 0.016), (high - 0.04, high - 0.008), CABIN)
    with m.fine():
        m.panel((0.0, 0.018), (high - 0.034, high - 0.016), 0.0166, GLASS)
    m.box((-0.1, reach), (-0.006, 0.006), (high, high + 0.012), CRANE)
    with m.fine():
        bays = max(2, round(reach / 0.03))
        for k in range(bays):
            at = reach * k / bays
            m.box(
                (at, at + 0.002), (-0.0064, 0.0064), (high + 0.012, high + 0.016), shade(CRANE, 0.6)
            )
    m.box((-0.002, 0.002), (-0.002, 0.002), (high, high + 0.06), CRANE)
    for side in (-0.0015, 0.0015):
        m.slope(
            (0.0, high + 0.06), (reach * 0.8, high + 0.012), (side - 0.0008, side + 0.0008), CABLE
        )
    m.box((-0.11, -0.07), (-0.016, 0.016), (high - 0.02, high + 0.008), shade(CRANE, 0.45))
    hook = reach - 0.015
    m.box((hook - 0.0015, hook + 0.0015), (-0.0015, 0.0015), (0.09, high), CABLE)
    m.box((hook - 0.016, hook + 0.016), (-0.016, 0.016), (0.06, 0.09), load)
    return m


def gantry(reach: float, high: float, half: float) -> Model:
    """A container gantry crane on four legs `half` either side of the u axis, its boom reaching
    `reach` out along u over the water, with its machinery house, a trolley and a container
    hanging under it."""
    m = Model()
    for lu in (-0.04, 0.04):
        for lv in (-half, half):
            m.box((lu - 0.006, lu + 0.006), (lv - 0.006, lv + 0.006), (0.0, high), GANTRY)
        m.box(
            (lu - 0.008, lu + 0.008), (-half - 0.008, half + 0.008), (0.0, 0.01), shade(GANTRY, 0.5)
        )
    for z in (high * 0.35, high * 0.7):
        for lv in (-half, half):
            m.box((-0.04, 0.04), (lv - 0.004, lv + 0.004), (z, z + 0.008), shade(GANTRY, 0.8))
    for lv in (-half, half):
        m.box((-0.16, reach), (lv - 0.005, lv + 0.005), (high, high + 0.016), GANTRY)
        with m.fine():
            bays = max(2, round((reach + 0.16) / 0.035))
            for k in range(bays):
                at = -0.16 + (reach + 0.16) * k / bays
                m.box(
                    (at, at + 0.003),
                    (lv - 0.0054, lv + 0.0054),
                    (high + 0.016, high + 0.03),
                    shade(GANTRY, 0.7),
                )
    m.box((-0.16, reach), (-half, half), (high + 0.016, high + 0.02), shade(GANTRY, 0.75))
    m.box((-0.16, -0.07), (-half, half), (high + 0.02, high + 0.05), CABIN)
    m.box((-0.02, 0.03), (-0.008, 0.008), (high + 0.02, high + 0.09), GANTRY)
    trolley = reach * 0.7
    m.box((trolley - 0.018, trolley + 0.018), (-0.018, 0.018), (high - 0.014, high), CABIN)
    for side in (-0.01, 0.01):
        m.box(
            (trolley - 0.0012, trolley + 0.0012),
            (side - 0.0012, side + 0.0012),
            (0.1, high - 0.014),
            CABLE,
        )
    _container(m, trolley, 0.0, 0.07, CONTAINERS[1], True)
    return m


def _apothem() -> float:
    """How far the middle of a port's cell lies from its edges in the model's units: half a cell,
    as the model is drawn at the ports' scale (railroads.ui.pixel.art.registry.PORT_SCALE)."""
    from railroads.ui.pixel.art.registry import PORT_SCALE

    return 0.5 / PORT_SCALE


def _across(u: float, apothem: float) -> float:
    """How far either side of the u axis the cell reaches `u` along it: the cell's hexagon has an
    edge across the u axis at each end, which faces the water."""
    return max(apothem - abs(u) / 2, 0.0) * 2 / math.sqrt(3)


def _slab(m: Model, points: list[tuple[float, float]], z: float, color: RGB, side: RGB) -> None:
    """A flat slab `z` high over the ground through `points` round it, with its sides; a patch
    lying on the ground where `z` is next to nothing."""
    m.faces.append(Face([(u, v, z) for u, v in points], color, (0.0, 0.0, 1.0)))
    if z < 0.002:
        return
    for (u0, v0), (u1, v1) in zip(points, points[1:] + points[:1], strict=True):
        length = math.hypot(u1 - u0, v1 - v0) or 1.0
        normal = ((v1 - v0) / length, -(u1 - u0) / length, 0.0)
        m.faces.append(Face([(u0, v0, 0.0), (u1, v1, 0.0), (u1, v1, z), (u0, v0, z)], side, normal))


def _rect(u: tuple[float, float], v: tuple[float, float]) -> list[tuple[float, float]]:
    (u0, u1), (v0, v1) = u, v
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def _ellipse(
    u: float, v: float, ru: float, rv: float, sides: int = 12
) -> list[tuple[float, float]]:
    return [
        (u + ru * math.cos(2 * math.pi * k / sides), v + rv * math.sin(2 * math.pi * k / sides))
        for k in range(sides)
    ]


def _yard(m: Model, u: tuple[float, float], v: tuple[float, float], surface: RGB) -> None:
    """A rectangular yard lying on the ground, its edge worn into the grass round it as the
    other works' yards are (railroads.ui.pixel.art.built.worn)."""
    (u0, u1), (v0, v1) = u, v
    rim = 0.035
    _slab(m, _rect((u0 - rim, u1 + rim), (v0 - rim, v1 + rim)), 0.0004, WORN, WORN)
    _slab(m, _rect(u, v), 0.0007, surface, surface)


def _ruts(m: Model, points: list[tuple[float, float]]) -> None:
    """Two wheel ruts along the ground through `points`, a little apart."""
    for side in (-0.012, 0.012):
        for (ua, va), (ub, vb) in itertools.pairwise(points):
            length = math.hypot(ub - ua, vb - va) or 1.0
            nu, nv = -(vb - va) / length, (ub - ua) / length
            off_u, off_v = nu * side, nv * side
            width = 0.0035
            m.faces.append(
                Face(
                    [
                        (ua + off_u + nu * width, va + off_v + nv * width, 0.0009),
                        (ub + off_u + nu * width, vb + off_v + nv * width, 0.0009),
                        (ub + off_u - nu * width, vb + off_v - nv * width, 0.0009),
                        (ua + off_u - nu * width, va + off_v - nv * width, 0.0009),
                    ],
                    RUT,
                    (0.0, 0.0, 1.0),
                )
            )


def _gravel(m: Model, u: tuple[float, float], v: tuple[float, float], seed: int) -> None:
    """A yard of gravel, up close strewn with bigger stones."""
    _yard(m, u, v, GRAVEL)
    (u0, u1), (v0, v1) = u, v
    rng = random.Random(seed)
    with m.fine():
        for _ in range(int((u1 - u0) * (v1 - v0) * 320)):
            pu, pv = rng.uniform(u0 + 0.01, u1 - 0.01), rng.uniform(v0 + 0.01, v1 - 0.01)
            tone = shade(GRAVEL, rng.choice((0.82, 0.9, 1.12)))
            _slab(m, _ellipse(pu, pv, 0.003, 0.0025, 5), 0.0012, tone, tone)


def _quay(m: Model, start: float, half: float, top: RGB, wall: RGB) -> float:
    """A paved quay from `start` along u to the shore at the cell's edge, `half` either side, with
    its wall facing the water and, up close, rows of slabs; returns where its edge stands."""
    edge = _apothem() * 0.97
    _slab(m, _rect((start, edge), (-half, half)), 0.012, top, wall)
    with m.fine():
        rows = 6
        for k in range(1, rows):
            at = start + (edge - start) * k / rows
            m.box((at - 0.0006, at + 0.0006), (-half, half), (0.012, 0.0124), shade(top, 0.85))
        for k in range(1, 12):
            at = -half + 2 * half * k / 12
            m.box((start, edge), (at - 0.0005, at + 0.0005), (0.012, 0.0123), shade(top, 0.9))
    return edge


def _rails(m: Model, u: float, v: tuple[float, float], z: float = 0.0) -> None:
    """A siding along v at u: sleepers on ballast and, up close, two rails."""
    m.box((u - 0.016, u + 0.016), v, (z, z + 0.002), (78, 72, 66))
    with m.fine():
        for side in (u - 0.006, u + 0.006):
            m.box((side - 0.0015, side + 0.0015), v, (z + 0.002, z + 0.0045), (150, 146, 140))


def _lamp(m: Model, u: float, v: float, high: float = 0.09) -> None:
    upright(m, u, v, 0.0025, (0.0, high), (52, 48, 46))
    with m.fine():
        m.box((u - 0.005, u + 0.005), (v - 0.005, v + 0.005), (high - 0.002, high + 0.008), LAMP)


def _sacks(m: Model, u: float, v: float) -> None:
    for k, (du, dv) in enumerate(((0.0, 0.0), (0.014, 0.004), (0.006, 0.014))):
        m.box(
            (u + du - 0.007, u + du + 0.007),
            (v + dv - 0.005, v + dv + 0.005),
            (0.0, 0.012 + 0.002 * (k % 2)),
            SACK,
        )


def _moved(m: Model, at: tuple[float, float], build: Callable[[Model], None]) -> None:
    """A building built round the model's middle, as windows and doors on both its long walls
    need, and moved to stand at `at`."""
    faces, footprints = len(m.faces), len(m.footprints)
    build(m)
    m.move(faces, *at)
    du, dv = at
    m.footprints[footprints:] = [
        ((u0 + du, u1 + du), (v0 + dv, v1 + dv)) for (u0, u1), (v0, v1) in m.footprints[footprints:]
    ]


def _warehouse(m: Model) -> None:
    u, v, high = (-0.14, 0.14), (-0.15, 0.15), 0.1
    walls(m, u, v, high, BRICK, shade(BRICK, 0.62))
    gable_roof(m, u, v, (high, high + 0.055), SLATE, BRICK)
    for at in ((-0.12, -0.07), (0.07, 0.12)):
        window(m, at, (0.05, 0.08), v[1], (58, 70, 92))
    m.panel((-0.035, 0.035), (0.0, 0.07), v[1] + 0.0006, DOORWAY)


def _office(m: Model) -> None:
    u, v, high = (-0.07, 0.07), (-0.07, 0.07), 0.07
    walls(m, u, v, high, STONE_WALL, shade(STONE_WALL, 0.7))
    gable_roof(m, u, v, (high, high + 0.04), SLATE, STONE_WALL)
    window(m, (-0.04, -0.01), (0.03, 0.05), v[1], (58, 70, 92))
    m.panel((0.015, 0.045), (0.0, 0.05), v[1] + 0.0006, DOORWAY)


def _woodpile(m: Model, u: float, v: float, along: float, across: float, high: float) -> None:
    m.box((u - along, u + along), (v - across, v + across), (0.0, high), LOGS)
    with m.fine():
        for k in range(1, 4):
            z = high * k / 4
            m.box(
                (u - along - 0.001, u + along + 0.001),
                (v - across, v + across),
                (z - 0.0008, z + 0.0008),
                shade(LOGS, 0.7),
            )


def _inside(u: float, v: float, room: float = 0.97) -> tuple[float, float]:
    """The point (u, v) drawn in towards the cell's middle until it lies `room` of the way out
    to the cell's edge at most, so nothing laid on the ground sticks out of the hexagon."""
    apothem = _apothem()
    out = max(abs(u), abs(u) / 2 + abs(v) * math.sqrt(3) / 2) / apothem
    if out <= room:
        return u, v
    return u * room / out, v * room / out


def _strip(m: Model, points: list[tuple[float, float]], half: float, z: float, color: RGB) -> None:
    """A way `half` either side of the line through `points` lying on the ground: a track, a
    road, rounded at its bends."""
    for (ua, va), (ub, vb) in itertools.pairwise(points):
        length = math.hypot(ub - ua, vb - va) or 1.0
        nu, nv = -(vb - va) / length * half, (ub - ua) / length * half
        corners = [(ua + nu, va + nv), (ub + nu, vb + nv), (ub - nu, vb - nv), (ua - nu, va - nv)]
        m.faces.append(Face([(u, v, z) for u, v in corners], color, (0.0, 0.0, 1.0)))
    for u, v in points[1:-1]:
        _slab(m, _ellipse(u, v, half, half, 10), z, color, color)


def _beam(
    m: Model,
    a: tuple[float, float],
    b: tuple[float, float],
    z: tuple[float, float],
    half: float,
    color: RGB,
) -> None:
    """A long thin block from `a` to `b` on the ground, `half` either side of the line, from
    `z[0]` to `z[1]`: a fence rail, a wall."""
    (ua, va), (ub, vb) = a, b
    length = math.hypot(ub - ua, vb - va) or 1.0
    du, dv = (ub - ua) / length, (vb - va) / length
    nu, nv = -dv, du
    z0, z1 = z
    p = [
        (ua + nu * half, va + nv * half),
        (ub + nu * half, vb + nv * half),
        (ub - nu * half, vb - nv * half),
        (ua - nu * half, va - nv * half),
    ]
    m.faces.append(Face([(u, v, z1) for u, v in p], color, (0.0, 0.0, 1.0)))
    for (u0, v0), (u1, v1), normal in (
        (p[0], p[1], (nu, nv, 0.0)),
        (p[2], p[3], (-nu, -nv, 0.0)),
        (p[1], p[2], (du, dv, 0.0)),
        (p[3], p[0], (-du, -dv, 0.0)),
    ):
        m.faces.append(
            Face([(u0, v0, z0), (u1, v1, z0), (u1, v1, z1), (u0, v0, z1)], color, normal)
        )


def _fence(
    m: Model, points: list[tuple[float, float]], high: float = 0.03, color: RGB = FENCE
) -> None:
    """A post-and-rail fence along the ground through `points`."""
    for a, b in itertools.pairwise(points):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        posts = max(1, round(length / 0.045))
        for k in range(posts + 1):
            t = k / posts
            u, v = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.box(
                (u - 0.0025, u + 0.0025), (v - 0.0025, v + 0.0025), (0.0, high), shade(color, 0.7)
            )
        for rail in (high * 0.45, high * 0.9):
            _beam(m, a, b, (rail - 0.003, rail), 0.0012, color)


def _wall(m: Model, points: list[tuple[float, float]], high: float, color: RGB) -> None:
    """A low wall of stone along the ground through `points`, coped along its top."""
    for a, b in itertools.pairwise(points):
        _beam(m, a, b, (0.0, high), 0.008, color)
        _beam(m, a, b, (high, high + 0.004), 0.01, shade(color, 0.85))


def _lumps(
    m: Model, u: float, v: float, z: float, radius: float, color: RGB, seed: int, count: int
) -> None:
    """A heap of leaves `radius` round over (u, v) from `z`: rounded lumps of foliage of a few
    shades, the lower ones out round its rim and one on top."""
    rng = random.Random(seed)
    for k in range(count):
        a = 2 * math.pi * k / count + rng.uniform(-0.3, 0.3)
        out = radius * rng.uniform(0.45, 0.6)
        size = radius * rng.uniform(0.5, 0.65)
        lu, lv = u + out * math.cos(a), v + out * math.sin(a)
        low = z + rng.uniform(0.0, radius * 0.3)
        dome(m, lu, lv, size, (low, low + size * 1.3), shade(color, rng.uniform(0.82, 1.08)))
    top = z + radius * 0.35
    dome(m, u, v, radius * 0.6, (top, top + radius * 1.1), shade(color, 1.12))


def _bush(m: Model, u: float, v: float, radius: float, color: RGB = LEAVES) -> None:
    _lumps(m, u, v, 0.0, radius, shade(color, 0.92), int(u * 1000 + v * 77), 5)


def _tree(m: Model, u: float, v: float, radius: float, color: RGB = LEAVES) -> None:
    """A leafy tree: a trunk forking under a crown of lumps of leaves."""
    trunk = radius * 1.2
    upright(m, u, v, radius * 0.12, (0.0, trunk + radius * 0.5), TRUNK)
    seed = int(u * 1000 + v * 77)
    _lumps(m, u, v, trunk, radius, shade(color, 0.9), seed, 7)
    _lumps(
        m,
        u - radius * 0.1,
        v + radius * 0.1,
        trunk + radius * 0.7,
        radius * 0.75,
        color,
        seed + 1,
        5,
    )


def _road_out(
    m: Model, points: list[tuple[float, float]], half: float, color: RGB, rim: RGB = WORN
) -> None:
    """A way from the port out to the cell's landward edge through `points`, its first point on
    that edge, so it runs on into the land beyond, worn into the grass along its sides."""
    _strip(m, points, half + 0.014, 0.0005, rim)
    _strip(m, points, half, 0.0009, color)


def _chain_link(m: Model, points: list[tuple[float, float]], high: float = 0.04) -> None:
    """A wire fence on steel posts along the ground through `points`."""
    for a, b in itertools.pairwise(points):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        posts = max(1, round(length / 0.06))
        for k in range(posts + 1):
            t = k / posts
            u, v = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            upright(m, u, v, 0.0022, (0.0, high), STEEL_POST)
        for wire in (high * 0.35, high * 0.68, high):
            _beam(m, a, b, (wire - 0.0016, wire), 0.0008, STEEL_POST)


def _greenery(m: Model, seed: int) -> None:
    """Trees and bushes in the corners of the cell either side of a port's yard, where its
    cell reaches furthest out along v, so the port stands among the land round it."""
    rng = random.Random(seed)
    for side in (-1, 1):
        for u, v, kind in (
            (-0.16, 0.6, "tree"),
            (0.06, 0.62, "tree"),
            (-0.34, 0.56, "bush"),
            (-0.04, 0.72, "bush"),
            (0.2, 0.58, "bush"),
            (-0.08, 0.53, "bush"),
        ):
            u, v = _inside(u + rng.uniform(-0.03, 0.03), side * (v + rng.uniform(-0.03, 0.02)), 0.9)
            if kind == "tree":
                _tree(m, u, v, rng.uniform(0.05, 0.065), shade(LEAVES, rng.uniform(0.9, 1.1)))
            else:
                _bush(m, u, v, rng.uniform(0.022, 0.032))


def _turned(m: Model, at: tuple[float, float], build: Callable[[Model], None]) -> None:
    """A building built round the model's middle along u, turned to stand along v at `at`, its
    long walls facing the water and the land."""
    part = Model()
    build(part)
    placed(m, part, at, 90)


@cache
def _metre() -> float:
    """How long a metre is in a port's model: as long on the map as in a house
    (railroads.ui.pixel.art.parts.METRE), though ports are drawn at a scale of their own."""
    from railroads.ui.pixel.art.registry import PORT_SCALE

    return math.hypot(*spot(METRE, METRE / 2)) * SCALE / PORT_SCALE


def _strut(
    m: Model,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    half: float,
    color: RGB,
) -> None:
    """A square beam `half` either side of the line from `a` to `b`, which may lean any way: a
    jib, a brace, a rope."""
    d = tuple(bi - ai for ai, bi in zip(a, b, strict=True))
    length = math.sqrt(sum(x * x for x in d)) or 1.0
    d = tuple(x / length for x in d)
    up = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
    p = (d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0])
    size = math.sqrt(sum(x * x for x in p))
    p = tuple(x / size for x in p)
    q = (d[1] * p[2] - d[2] * p[1], d[2] * p[0] - d[0] * p[2], d[0] * p[1] - d[1] * p[0])
    signs = ((1, 1), (1, -1), (-1, -1), (-1, 1))

    def corner(end: tuple[float, float, float], s: tuple[int, int]) -> tuple[float, float, float]:
        return tuple(
            e + (s[0] * pi + s[1] * qi) * half for e, pi, qi in zip(end, p, q, strict=True)
        )

    for s0, s1 in itertools.pairwise((*signs, signs[0])):
        normal = tuple(
            (s0[0] + s1[0]) / 2 * pi + (s0[1] + s1[1]) / 2 * qi for pi, qi in zip(p, q, strict=True)
        )
        m.faces.append(
            Face([corner(a, s0), corner(b, s0), corner(b, s1), corner(a, s1)], color, normal)
        )
    m.faces.append(Face([corner(b, s) for s in signs], color, d))
    m.faces.append(Face([corner(a, s) for s in reversed(signs)], color, tuple(-x for x in d)))


def _brace(
    m: Model, a: tuple[float, float], b: tuple[float, float], v: float, half: float, color: RGB
) -> None:
    """A timber laid slantwise on both long walls `v` out, from `a` to `b`, each a (u, z) point:
    the braces of a timber frame."""
    (au, az), (bu, bz) = a, b
    length = math.hypot(bu - au, bz - az) or 1.0
    nu, nz = -(bz - az) / length * half, (bu - au) / length * half
    points = [(au + nu, az + nz), (bu + nu, bz + nz), (bu - nu, bz - nz), (au - nu, az - nz)]
    m.faces.append(Face([(u, v, z) for u, z in points], color, (0.0, 1.0, 0.0)))
    m.faces.append(Face([(u, -v, z) for u, z in reversed(points)], color, (0.0, -1.0, 0.0)))


def _keg(m: Model, u: float, v: float, z: float = 0.0) -> None:
    """A barrel standing on its end, in metres, its hoops dark up close."""
    upright(m, u, v, 0.3, (z, z + 0.85), BARREL)
    with m.fine():
        for at in (0.16, 0.69):
            upright(m, u, v, 0.315, (z + at, z + at + 0.05), shade(BARREL, 0.55))
        dome(m, u, v, 0.29, (z + 0.85, z + 0.88), shade(BARREL, 0.82))


def _kegs_lying(m: Model, u: float, v: tuple[float, float], count: int, z: float = 0.0) -> None:
    """Barrels lying on their sides along v, `count` in a row from `u` and fewer on each row
    over them, in metres."""
    radius = 0.31
    for row in range(count):
        for k in range(count - row):
            at = u + (k + row / 2) * 2 * radius
            high = z + radius + row * radius * 1.72
            m.cylinder_across(at, radius, high, v, BARREL, shade(BARREL, 0.8))
            with m.fine():
                for hoop in (v[0] + 0.14, v[1] - 0.18):
                    m.cylinder_across(
                        at, radius + 0.012, high, (hoop, hoop + 0.04), shade(BARREL, 0.55), BARREL
                    )


def _box(m: Model, u: float, v: float, z: float, size: float, tone: float = 1.0) -> None:
    """A wooden crate `size` metres across, its battens dark up close."""
    color = shade(CRATE, tone)
    half = size / 2
    m.box((u - half, u + half), (v - half, v + half), (z, z + size), color)
    with m.fine():
        for band in (z + 0.06, z + size - 0.12):
            m.box(
                (u - half - 0.015, u + half + 0.015),
                (v - half - 0.015, v + half + 0.015),
                (band, band + 0.06),
                shade(color, 0.7),
            )


def _sack_heap(m: Model, u: float, v: float, z: float, count: int) -> None:
    """Sacks of grain heaped two deep, in metres."""
    spots = ((0.0, 0.0), (0.0, 0.66), (0.0, -0.66), (0.95, 0.33), (0.95, -0.33), (0.45, 0.0))
    for k, (du, dv) in enumerate(spots[:count]):
        low = z + (0.34 if k == 5 else 0.0)
        m.body(
            (u + du - 0.45, u + du + 0.45),
            (v + dv - 0.3, v + dv + 0.3),
            (low, low + 0.36),
            SACK,
            0.12,
        )


def _timber_quay(m: Model, edge: float, half: float) -> None:
    """A quay of timber along the shore, in metres, `half` either side: a deck of weathered
    planks laid along the shore, its face a palisade of round tarred piles under a capping
    beam out to the cell's edge, and mooring posts along it."""
    start, deck = edge - 6.0, 0.8
    m.box((start, edge), (-half, half), (0.0, deck), OLD_TIMBER)
    with m.fine():
        for k in range(1, 20):
            at = start + (edge - start) * k / 20
            m.box(
                (at - 0.02, at + 0.02), (-half, half), (deck, deck + 0.01), shade(OLD_TIMBER, 0.78)
            )
    m.box((edge, edge + 0.32), (-half, half), (0.0, 0.9), TAR)
    with m.fine():
        piles = round(2 * half / 0.4)
        for k in range(piles + 1):
            upright(m, edge + 0.18, -half + 2 * half * k / piles, 0.19, (0.0, 0.92), PILES)
    m.box((edge - 0.2, edge + 0.36), (-half - 0.1, half + 0.1), (deck, deck + 0.2), FRAMING)
    for k in range(6):
        at = -half + 1.2 + (2 * half - 2.4) * k / 5
        upright(m, edge - 0.5, at, 0.2, (deck + 0.2, deck + 0.85), FRAMING)
        dome(m, edge - 0.5, at, 0.24, (deck + 0.85, deck + 0.95), shade(FRAMING, 0.8))


def _jetty(m: Model, u: tuple[float, float], v: float, half: float) -> None:
    """A narrow timber jetty out over the water along u, in metres: a deck of planks across it
    on pairs of piles, and a dolphin of three piles bound together off its end."""
    (u0, u1), deck = u, 0.8
    m.box((u0, u1), (v - half, v + half), (deck - 0.2, deck), OLD_TIMBER)
    with m.fine():
        for k in range(1, round((u1 - u0) / 0.3)):
            at = u0 + 0.3 * k
            m.box(
                (at - 0.02, at + 0.02),
                (v - half, v + half),
                (deck, deck + 0.01),
                shade(OLD_TIMBER, 0.78),
            )
    bays = round((u1 - u0) / 3.0)
    for k in range(1, bays + 1):
        at = u0 + (u1 - u0) * k / bays - 0.2
        m.box(
            (at - 0.12, at + 0.12),
            (v - half - 0.1, v + half + 0.1),
            (deck - 0.4, deck - 0.2),
            FRAMING,
        )
        for side in (v - half + 0.15, v + half - 0.15):
            upright(m, at, side, 0.16, (0.0, deck + 0.3), PILES)
    for du, dv in ((0.0, 0.0), (0.36, 0.2), (0.36, -0.2)):
        upright(m, u1 + 1.6 + du, v + dv, 0.2, (0.0, 2.0), PILES)
    upright(m, u1 + 1.78, v, 0.5, (1.55, 1.72), ROPE)


def _crane(deck: float) -> Model:
    """A wooden harbour crane standing on a deck `deck` up, in metres, its jib reaching out along
    u: a square mast stayed by two struts behind, a jib leaning out from its foot held by a
    rope from its top, a load of sacks on the hook and a hand winch at its foot."""
    m = Model()
    z = deck
    m.box((-3.2, 0.5), (-0.2, 0.2), (z, z + 0.3), FRAMING)
    m.box((-0.5, 0.5), (-1.6, 1.6), (z, z + 0.3), FRAMING)
    m.box((-0.2, 0.2), (-0.2, 0.2), (z + 0.3, z + 8.2), DARK_TIMBER)
    m.box((-0.3, 0.3), (-0.3, 0.3), (z + 8.2, z + 8.45), FRAMING)
    for side in (-1.0, 1.0):
        m.box((-3.0, -2.5), (side * 1.3 - 0.25, side * 1.3 + 0.25), (z, z + 0.3), FRAMING)
        _strut(m, (-0.1, side * 0.1, z + 5.4), (-2.75, side * 1.3, z + 0.3), 0.12, DARK_TIMBER)
    tip = (6.6, 0.0, z + 6.4)
    _strut(m, (0.3, 0.0, z + 1.3), tip, 0.17, DARK_TIMBER)
    _strut(m, (0.0, 0.0, z + 8.35), (6.5, 0.0, z + 6.55), 0.035, ROPE)
    m.box((6.45, 6.8), (-0.13, 0.13), (z + 5.95, z + 6.35), FRAMING)
    _strut(m, (6.62, 0.0, z + 5.95), (6.62, 0.0, z + 3.35), 0.03, ROPE)
    m.body((6.1, 7.1), (-0.5, 0.5), (z + 2.35, z + 3.2), SACK, 0.2)
    with m.fine():
        for side in (-0.35, 0.35):
            _strut(m, (6.62, 0.0, z + 3.35), (6.6 + side, side, z + 3.1), 0.02, ROPE)
    for side in (-0.6, 0.6):
        m.box((-1.7, -0.8), (side - 0.07, side + 0.07), (z + 0.3, z + 1.5), FRAMING)
        m.box((-1.3, -1.2), (side * 1.25 - 0.04, side * 1.25 + 0.04), (z + 1.1, z + 1.55), FRAMING)
    m.cylinder_across(-1.25, 0.28, z + 1.15, (-0.53, 0.53), ROPE, DARK_TIMBER)
    return m


def _granary() -> Model:
    """A granary of two storeys by the quay, in metres, its ridge along u and its front at +v:
    whitewashed panels in a frame of dark oak on a fieldstone plinth under a steep roof of red
    clay tiles, double doors below a loading door on both long walls and over the front one a
    hoist dormer with its beam, rope and a sack on the hook."""
    m = Model()
    lu, lv, eaves, ridge = 6.0, 4.0, 6.0, 11.4
    m.footprints.append(((-lu, lu), (-lv, lv)))
    m.box((-lu - 0.15, lu + 0.15), (-lv - 0.15, lv + 0.15), (0.0, 0.6), FIELDSTONE)
    m.box((-lu, lu), (-lv, lv), (0.6, eaves), WHITEWASH)
    face = lv + 0.03
    rails = ((0.6, 0.85), (3.1, 3.35), (eaves - 0.25, eaves))
    for low, high in rails:
        m.panel((-lu, lu), (low, high), face, FRAMING)
        for end in (-1.0, 1.0):
            m.box((end * lu - 0.03, end * lu + 0.03), (-lv, lv), (low, high), FRAMING)
    for at in (-4.1, -2.2, 2.2, 4.1):
        m.panel((at - 0.13, at + 0.13), (0.85, eaves - 0.25), face, FRAMING)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            m.box(
                (su * lu - 0.16, su * lu + 0.16),
                (sv * lv - 0.16, sv * lv + 0.16),
                (0.6, eaves),
                FRAMING,
            )
    for low, high in ((0.85, 3.1), (3.35, eaves - 0.25)):
        for end in (-1.0, 1.0):
            _brace(m, (end * (lu - 0.16), low), (end * 4.1, high), face, 0.12, FRAMING)
        for end in (-1.0, 1.0):
            for side in (-1.0, 1.0):
                m.box(
                    (end * lu - 0.03, end * lu + 0.03),
                    (side * 1.6 - 0.12, side * 1.6 + 0.12),
                    (low, high),
                    FRAMING,
                )
    for low in (1.6, 4.15):
        for at in (-3.15, 3.15):
            m.panel((at - 0.38, at + 0.38), (low, low + 0.75), face + 0.01, DOORWAY)
            with m.fine():
                m.panel((at - 0.04, at + 0.04), (low, low + 0.75), face + 0.02, FRAMING)
        for end in (-1.0, 1.0):
            m.box((end * lu - 0.04, end * lu + 0.04), (-0.38, 0.38), (low, low + 0.75), DOORWAY)
    m.panel((-1.45, 1.45), (0.6, 3.1), face + 0.01, FRAMING)
    m.panel((-1.25, 1.25), (0.6, 2.95), face + 0.02, DOOR_BOARDS)
    m.panel((-0.95, 0.95), (3.35, 5.6), face + 0.01, FRAMING)
    m.panel((-0.8, 0.8), (3.45, 5.5), face + 0.02, DOOR_BOARDS)
    with m.fine():
        m.panel((-0.03, 0.03), (0.6, 2.95), face + 0.03, shade(DOOR_BOARDS, 0.6))
        for at in (-1.0, -0.6, -0.3, 0.3, 0.6, 1.0):
            m.panel((at - 0.015, at + 0.015), (0.6, 2.95), face + 0.03, shade(DOOR_BOARDS, 0.8))
        for low in (1.0, 2.4):
            m.panel((-1.2, 1.2), (low, low + 0.1), face + 0.03, shade(DOOR_BOARDS, 0.7))
    out = (-lu - 0.35, lu + 0.35), (-lv - 0.6, lv + 0.6)
    m.roof(*out, (eaves - 0.35, ridge), CLAY_TILES, BOARDS)
    with m.fine():
        rows = 14
        for k in range(1, rows):
            t = k / rows
            for edge in out[1]:
                v = edge * (1 - t)
                high = eaves - 0.35 + (ridge - eaves + 0.35) * t
                m.box(out[0], (v - 0.04, v + 0.04), (high, high + 0.05), shade(CLAY_TILES, 0.74))
        m.box(out[0], (-0.18, 0.18), (ridge - 0.08, ridge + 0.14), shade(CLAY_TILES, 0.8))
        for end in out[0]:
            for k in range(1, 14):
                at = -lv - 0.6 + (2 * lv + 1.2) * k / 14
                high = ridge - (ridge - eaves + 0.35) * abs(at) / (lv + 0.6)
                m.box(
                    (end - 0.02, end + 0.02),
                    (at - 0.025, at + 0.025),
                    (eaves - 0.35, high),
                    shade(BOARDS, 0.75),
                )
    placed(m, _hoist(), (0.0, lv), 90)
    return m


def _hoist() -> Model:
    """A hoist dormer, in metres, standing out of a roof along u: walls of boards under a gable
    of tiles, a loading hatch in its end, its beam out over the yard and a sack on the rope."""
    m = Model()
    m.box((-2.4, 0.7), (-1.1, 1.1), (5.6, 7.7), BOARDS)
    m.roof((-2.4, 0.95), (-1.4, 1.4), (7.5, 8.9), CLAY_TILES, BOARDS)
    m.box((0.7, 0.74), (-0.6, 0.6), (5.9, 7.3), DOORWAY)
    m.box((0.5, 2.1), (-0.12, 0.12), (8.0, 8.25), FRAMING)
    m.box((1.86, 1.92), (-0.03, 0.03), (5.3, 8.0), ROPE)
    m.body((1.55, 2.25), (-0.32, 0.32), (4.5, 5.3), SACK, 0.15)
    return m


def _lean_to() -> Model:
    """An open shed of weathered boards, in metres, open along +v under a roof sloping down to it,
    barrels stored in it."""
    m = Model()
    lu, lv = 2.8, 1.9
    m.box((-lu, lu), (-lv, -lv + 0.15), (0.0, 3.0), SHED_BOARDS)
    for end in (-1.0, 1.0):
        m.box((end * lu - 0.08, end * lu + 0.08), (-lv, lv - 0.9), (0.0, 2.85), SHED_BOARDS)
    for at in (-lu, 0.0, lu):
        m.box((at - 0.1, at + 0.1), (lv - 0.2, lv), (0.0, 2.55), FRAMING)
    high, low, over = 3.15, 2.6, 0.3
    rise = high - low
    across = 2 * (lv + over)
    slant = math.hypot(rise, across)
    corners = [
        (-lu - over, -lv - over, high),
        (lu + over, -lv - over, high),
        (lu + over, lv + over, low),
        (-lu - over, lv + over, low),
    ]
    m.faces.append(Face(corners, SHINGLES, (0.0, rise / slant, across / slant)))
    with m.fine():
        for k in range(1, 9):
            t = k / 9
            v = -lv - over + across * t
            high_at = high - rise * t
            m.box(
                (-lu - over, lu + over),
                (v - 0.03, v + 0.03),
                (high_at, high_at + 0.04),
                shade(SHINGLES, 0.75),
            )
    m.box((-lu - over, lu + over), (lv + over - 0.08, lv + over), (low - 0.15, low), FRAMING)
    for at in (-2.0, -1.35, -0.7):
        _keg(m, at, -0.9)
        _keg(m, at + 0.32, -0.3)
    _kegs_lying(m, 0.3, (-1.5, -0.6), 3)
    _box(m, 2.3, -0.9, 0.0, 0.9)
    _box(m, 2.3, -0.9, 0.9, 0.7, 1.1)
    return m


def _store() -> Model:
    """A small storehouse of upright boards, in metres, its ridge along u under shingles, double
    doors in both long walls."""
    m = Model()
    lu, lv, eaves, ridge = 3.6, 2.6, 3.2, 5.8
    m.footprints.append(((-lu, lu), (-lv, lv)))
    m.box((-lu, lu), (-lv, lv), (0.0, eaves), BOARDS)
    with m.fine():
        for k in range(1, 24):
            at = -lu + 2 * lu * k / 24
            m.panel((at - 0.03, at + 0.03), (0.0, eaves), lv + 0.01, shade(BOARDS, 0.78))
    for end in (-1.0, 1.0):
        m.panel((end * lu - 0.15, end * lu + 0.15), (0.0, eaves), lv + 0.02, FRAMING)
    m.panel((-1.2, 1.2), (0.0, 2.5), lv + 0.02, FRAMING)
    m.panel((-1.05, 1.05), (0.0, 2.4), lv + 0.03, DOOR_BOARDS)
    with m.fine():
        m.panel((-0.03, 0.03), (0.0, 2.4), lv + 0.04, shade(DOOR_BOARDS, 0.6))
        for low in (0.5, 1.7):
            m.panel((-1.0, 1.0), (low, low + 0.1), lv + 0.04, shade(DOOR_BOARDS, 0.7))
    out = (-lu - 0.3, lu + 0.3), (-lv - 0.45, lv + 0.45)
    m.roof(*out, (eaves - 0.2, ridge), SHINGLES, BOARDS)
    with m.fine():
        rows = 9
        for k in range(1, rows):
            t = k / rows
            for edge in out[1]:
                v = edge * (1 - t)
                high = eaves - 0.2 + (ridge - eaves + 0.2) * t
                m.box(out[0], (v - 0.04, v + 0.04), (high, high + 0.05), shade(SHINGLES, 0.74))
        m.box(out[0], (-0.15, 0.15), (ridge - 0.06, ridge + 0.12), shade(SHINGLES, 0.8))
    return m


def _barge() -> Model:
    """A wooden river barge, in metres, its bow at +u: a long tarred hull rising at both ends,
    a crew's hut with a curved roof at the stern, its cargo under a lashed canvas, barrels and
    sacks in its open hold forward, a mast with its square sail furled on the yard and a long
    steering oar over the stern."""
    m = Model()

    def section(half: float, bottom: float, top: float) -> list[tuple[float, float]]:
        points = [
            (-half, top),
            (-half * 0.92, (bottom + top) / 2),
            (-half * 0.7, bottom),
            (half * 0.7, bottom),
            (half * 0.92, (bottom + top) / 2),
            (half, top),
        ]
        return [*points, points[0]]

    sections = [
        (-9.0, section(1.1, 0.9, 2.0)),
        (-7.8, section(1.75, 0.3, 1.45)),
        (-6.2, section(2.1, 0.0, 1.15)),
        (5.2, section(2.1, 0.0, 1.15)),
        (7.4, section(1.7, 0.3, 1.5)),
        (9.0, section(0.8, 0.95, 2.05)),
    ]
    m.loft(sections, TAR)
    first_u, first = sections[0]
    m.faces.append(Face([(first_u, a, b) for a, b in reversed(first)], TAR, (-1.0, 0.0, 0.0)))
    for side in (-1.0, 1.0):
        m.box((-6.2, 5.2), (side * 2.1 - 0.09, side * 2.1 + 0.09), (1.15, 1.4), WOOD)
    with m.fine():
        for side in (-2.11, 2.11):
            m.box((-6.2, 5.2), (side - 0.01, side + 0.01), (0.85, 0.95), shade(WOOD, 1.15))
    m.box((-7.3, -4.7), (-1.6, 1.6), (1.15, 2.3), BOARDS)
    m.vault((-7.45, -4.55), 1.75, (2.3, 2.95), ROOF_FELT)
    with m.fine():
        m.panel((-5.6, -5.0), (1.2, 2.1), 1.61, DOORWAY)
    m.roof((-4.2, 1.6), (-1.85, 1.85), (1.2, 2.35), CANVAS, CANVAS)
    with m.fine():
        for at in (-3.2, -1.3, 0.6):
            m.box((at - 0.04, at + 0.04), (-1.9, 1.9), (1.2, 2.38), ROPE)
    for at in ((2.9, -1.2), (2.9, -0.55), (2.9, 0.1), (3.55, -0.85), (3.55, -0.2)):
        _keg(m, *at, 1.15)
    _sack_heap(m, 4.5, 0.6, 1.15, 6)
    _sack_heap(m, 4.4, -1.2, 1.15, 3)
    upright(m, 2.2, 0.0, 0.13, (1.15, 10.6), WOOD)
    m.box((2.05, 2.35), (-3.0, 3.0), (9.45, 9.65), WOOD)
    m.body((1.9, 2.5), (-2.8, 2.8), (9.0, 9.48), SAIL, 0.2)
    _strut(m, (2.2, 0.0, 10.5), (8.8, 0.0, 2.0), 0.025, ROPE)
    _strut(m, (2.2, 0.0, 10.5), (-8.8, 0.0, 2.0), 0.025, ROPE)
    for side in (-1.0, 1.0):
        _strut(m, (2.2, 0.0, 9.0), (2.2, side * 2.05, 1.4), 0.02, ROPE)
    m.box((2.3, 3.5), (-0.02, 0.02), (10.3, 10.55), WHITEWASH)
    m.box((2.3, 3.5), (-0.02, 0.02), (10.05, 10.3), FLAG_RED)
    _strut(m, (-8.6, 0.0, 2.15), (-14.0, 0.5, 0.2), 0.1, WOOD)
    m.box((-14.6, -12.6), (0.35, 0.65), (0.05, 0.6), WOOD)
    m.box((-8.8, -8.4), (-0.1, 0.1), (2.0, 2.6), FRAMING)
    return m


def _log_pile() -> Model:
    """Logs floated down the river and stacked to dry, in metres, lying along u."""
    m = Model()
    radius = 0.26
    for row, count in enumerate((5, 4, 2)):
        for k in range(count):
            v = (k - (count - 1) / 2) * 2 * radius
            begin = len(m.faces)
            m.cylinder_along((-3.2, 3.2), radius, radius + row * radius * 1.72, LOGS, LOG_ENDS)
            m.move(begin, (k % 2) * 0.3, v)
    return m


def _blob(u: float, v: float, ru: float, rv: float, sides: int = 28) -> list[tuple[float, float]]:
    """A rounded oblong round (u, v) reaching `ru` and `rv` out, nearly square at its sides."""
    points = []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        c, s = math.cos(a), math.sin(a)
        points.append(
            (u + ru * math.copysign(abs(c) ** 0.5, c), v + rv * math.copysign(abs(s) ** 0.5, s))
        )
    return points


def port() -> Model:
    """An early river harbour of timber, built in metres by the house: a quay of weathered
    planks along the shore on a palisade of tarred piles with mooring posts, a narrow jetty out
    over the water, a wooden barge moored alongside it with its cargo under canvas, a wooden
    crane on the quay lifting sacks out of her hold, two rowing boats at the quay, a granary of
    two storeys, half-timbered under red tiles, with a hoist over its doors, an open shed of
    barrels and a storehouse of boards in a yard of trodden earth with crates, sacks, barrels,
    logs floated down the river stacked to dry and a horse and cart coming in on the track from
    the land, a fence round it and trees round about."""
    metre = _metre()
    edge = _apothem() * 0.97 / metre
    w = Model()
    _timber_quay(w, edge, 18.5)
    _jetty(w, (edge, edge + 15.0), -8.2, 1.5)
    placed(w, _barge(), (edge + 9.6, -12.2), 180)
    placed(w, _crane(0.8), (edge - 2.4, -12.2), 0)
    placed(w, _granary(), (17.5, 8.5), -90)
    placed(w, _lean_to(), (19.5, -15.0), -90)
    placed(w, _store(), (2.0, 13.0), 0)
    for du, dv in ((-3.0, -5.0), (-3.0, -4.35), (-2.35, -4.7), (-3.65, -4.7), (-2.35, -4.05)):
        _keg(w, edge + du, dv, 0.8)
    _sack_heap(w, edge - 4.4, -10.4, 0.8, 6)
    _box(w, edge - 4.4, 3.0, 0.8, 1.1)
    _box(w, edge - 4.4, 3.0, 1.9, 0.9, 1.12)
    _box(w, edge - 4.3, 4.3, 0.8, 1.0, 0.9)
    _box(w, edge - 3.1, 5.4, 0.8, 0.8, 1.05)
    for at, size, tone in ((2.6, 1.1, 1.0), (3.8, 1.1, 0.88), (5.0, 1.0, 1.08)):
        _box(w, 23.1, at, 0.0, size, tone)
    _box(w, 23.1, 3.2, 1.1, 1.0, 1.12)
    _sack_heap(w, 22.9, 13.2, 0.0, 6)
    for at, size, tone in ((-1.5, 1.0, 0.92), (-0.3, 1.1, 1.06), (5.0, 0.9, 1.0)):
        _box(w, at, 9.3, 0.0, size, tone)
    _kegs_lying(w, 23.4, (-18.6, -17.7), 3)
    _kegs_lying(w, 10.5, (-10.6, -9.7), 4)
    for du, dv in ((0.0, 0.0), (0.65, 0.3), (0.1, 0.66), (-0.55, 0.35)):
        _keg(w, 13.5 + du, -12.0 + dv)
    for at, angle in (((1.0, -12.0), 5), ((-0.5, -18.0), -4), ((8.5, -19.0), 2)):
        placed(w, _log_pile(), at, angle)
    m = stretched(w, metre, metre)
    ground = Model()
    for ru, rv, z, color in ((17.0, 21.5, 0.0004, WORN), (15.5, 20.0, 0.0007, EARTH)):
        points = [(u * metre, v * metre) for u, v in _blob(16.0, 0.0, ru, rv)]
        _slab(ground, points, z, color, color)
    for pu, pv, ru, rv, tone in (
        (10.0, 6.0, 3.0, 2.0, 0.92),
        (16.0, -6.0, 3.0, 2.0, 0.9),
        (26.0, 1.0, 2.5, 4.0, 0.93),
        (8.0, -11.0, 3.0, 2.0, 1.06),
        (14.0, 17.0, 3.0, 2.0, 1.05),
    ):
        points = [(u * metre, v * metre) for u, v in _blob(pu, pv, ru, rv, 16)]
        _slab(ground, points, 0.0008, shade(EARTH, tone), shade(EARTH, tone))
    track = [
        (-_apothem(), 1.0 * metre),
        (-20 * metre, 1.5 * metre),
        (-6 * metre, 2.5 * metre),
        (4 * metre, 2.2 * metre),
    ]
    _road_out(ground, track, 1.7 * metre, EARTH)
    _ruts(ground, [*track[1:], (10 * metre, 2.0 * metre), (28 * metre, 0.0)])
    _ruts(ground, [(10 * metre, 2.0 * metre), (20 * metre, 5.0 * metre), (24 * metre, 8.0 * metre)])
    m.faces[:0] = ground.faces
    for points in (
        [(24.0, -22.0), (-9.5, -22.0), (-9.5, -0.8)],
        [(-9.5, 4.8), (-9.5, 22.0), (24.0, 22.0)],
    ):
        _fence(m, [(u * metre, v * metre) for u, v in points], 0.024, DARK_TIMBER)
    placed(m, stretched(horse_cart(), CART_SCALE, CART_SCALE), (7.0 * metre, 2.2 * metre), 4)
    for at, angle in ((9.0, 90), (14.5, 96)):
        placed(m, stretched(rowing_boat(WOOD), 1.4, 1.4), ((edge + 1.2) * metre, at * metre), angle)
    _lamp(m, (edge - 1.2) * metre, -6.2 * metre, 0.075)
    for tu, tv, r in (
        (-17.0, -17.0, 0.06),
        (-26.0, -6.0, 0.055),
        (-18.0, 16.0, 0.06),
        (-27.0, 9.0, 0.055),
        (-14.0, -28.0, 0.05),
        (-12.0, 28.0, 0.05),
        (28.0, 22.5, 0.045),
        (29.0, -21.0, 0.042),
    ):
        _tree(m, *_inside(tu * metre, tv * metre, 0.9), r)
    for bu, bv, r in (
        (-22.0, -12.0, 0.026),
        (-31.0, 3.0, 0.024),
        (-12.0, 20.0, 0.024),
        (-12.0, -21.0, 0.026),
        (-23.0, -24.0, 0.028),
        (-14.0, 8.0, 0.024),
        (-23.0, 22.0, 0.026),
        (12.0, -27.0, 0.022),
        (12.0, 25.5, 0.022),
    ):
        _bush(m, *_inside(bu * metre, bv * metre, 0.92), r)
    return m


def big_port() -> Model:
    """A merchant harbour filling its cell: a cobbled quay along the shore with a siding of
    wagons along it, a brick warehouse and a stone harbour office on gravel behind, heaps of coal
    and sand with dump trucks taking them, timber stacked, two cranes, one on the quay and one on
    the stone pier lifting cargo out of a steamer moored alongside, crates, barrels, sacks and
    lamps."""
    m = Model()
    _gravel(m, (-0.48, 0.27), (-0.46, 0.48), 2)
    edge = _quay(m, 0.26, 0.42, COBBLES, QUAY_WALL)
    _ruts(m, [(-0.4, 0.02), (-0.1, 0.1), (0.2, 0.06)])
    _rails(m, 0.34, (-0.42, 0.42), 0.012)
    for at, part in ((-0.36, open_wagon(COAL)), (-0.24, open_wagon(COAL)), (-0.08, box_wagon())):
        placed(m, part, (0.34, at), 90)
    _moved(m, (-0.3, -0.24), _warehouse)
    _moved(m, (-0.3, 0.26), _office)
    cone(m, 0.0, -0.38, 0.08, 0.055, COAL)
    cone(m, 0.1, 0.36, 0.08, 0.05, SAND)
    placed(m, dump_truck(TRUCK_YELLOW, COAL), (0.1, -0.3), 100)
    placed(m, dump_truck(TRUCK_BLUE, SAND), (-0.02, 0.24), -60)
    _woodpile(m, -0.1, 0.42, 0.06, 0.03, 0.04)
    _woodpile(m, -0.22, 0.42, 0.05, 0.03, 0.03)
    _deck(m, (edge, edge + 0.8), 0.05, 0.18, 0.014, QUAY, None, 0.1)
    placed(m, steamer(), (edge + 0.42, 0.18 + 0.05 + 0.05), 0)
    placed(m, crane(0.3, 0.4, CRATE), (edge - 0.1, -0.1), 0)
    placed(m, crane(0.18, 0.36, (120, 96, 70)), (edge + 0.32, 0.18), 90)
    for cu, cv in ((0.5, 0.02), (0.53, 0.04), (0.51, 0.06), (0.56, 0.02)):
        _crate(m, cu, cv, 0.012)
    _barrel(m, 0.6, 0.22, 0.012)
    _barrel(m, 0.62, 0.25, 0.012)
    _sacks(m, 0.48, 0.3)
    for side in (-1, 1):
        _lamp(m, edge - 0.1, side * _across(edge, _apothem()) * 0.6)
    _road_out(m, [(-_apothem(), 0.03), (-0.6, 0.03), (-0.46, 0.035)], 0.045, COBBLES)
    _wall(m, [(0.24, -0.49), (-0.5, -0.49), (-0.5, -0.02)], 0.03, STONE_WALL)
    _wall(m, [(-0.5, 0.09), (-0.5, 0.49), (0.24, 0.49)], 0.03, STONE_WALL)
    for gate in (-0.02, 0.09):
        m.box((-0.512, -0.488), (gate - 0.012, gate + 0.012), (0.0, 0.05), shade(STONE_WALL, 0.9))
        _lamp(m, -0.53, gate + (0.03 if gate > 0 else -0.03), 0.08)
    _greenery(m, 6)
    return m


def mega_port() -> Model:
    """A container terminal filling its cell: a broad concrete quay along the shore with yellow
    edges and a siding of container wagons, its yard of asphalt marked in lanes and stacked
    with blocks of ribbed containers in many colours, lorries carrying containers, a long steel
    warehouse, tall lamp masts, and two concrete piers with a container ship moored between
    them, their two gantry cranes reaching over it."""
    m = Model()
    _yard(m, (-0.54, 0.3), (-0.45, 0.45), ASPHALT)
    with m.fine():
        for lane in (-0.28, 0.06):
            m.box((lane - 0.002, lane + 0.002), (-0.44, 0.44), (0.0007, 0.0013), WHITE_LINE)
        for lane in (-0.22, 0.38):
            for k in range(8):
                at = -0.5 + k * 0.1
                m.box((at, at + 0.05), (lane - 0.002, lane + 0.002), (0.0007, 0.0013), WHITE_LINE)
    edge = _quay(m, 0.3, 0.42, CONCRETE, shade(CONCRETE, 0.7))
    with m.fine():
        m.box((edge - 0.012, edge), (-0.42, 0.42), (0.012, 0.0128), EDGE)
    _rails(m, 0.2, (-0.45, 0.45))
    for k, at in enumerate((-0.42, -0.3, -0.18, 0.3, 0.42)):
        placed(m, flat_wagon(CONTAINERS[k % len(CONTAINERS)]), (0.2, at), 90)
    u, v, high = (-0.52, -0.36), (-0.43, -0.02), 0.1
    walls(m, u, v, high, HALL, shade(HALL, 0.6))
    gable_roof(m, u, v, (high, high + 0.025), HALL_ROOF, HALL, 0.008)
    with m.fine():
        for k in range(1, 12):
            at = v[0] + (v[1] - v[0]) * k / 12
            m.box(
                (u[1] - 0.0004, u[1] + 0.0012),
                (at - 0.0012, at + 0.0012),
                (0.004, high - 0.004),
                shade(HALL, 0.75),
            )
    for at in (-0.38, -0.24, -0.1):
        m.box((u[1] - 0.0002, u[1] + 0.0016), (at - 0.03, at + 0.03), (0.0, 0.07), DOORWAY)
    for k, (su, sv) in enumerate(
        (
            (-0.46, 0.06),
            (-0.36, 0.06),
            (-0.26, 0.06),
            (-0.16, 0.06),
            (-0.46, 0.24),
            (-0.36, 0.24),
            (-0.26, 0.24),
            (-0.2, -0.44),
            (-0.1, -0.44),
        )
    ):
        _stack(m, su, sv, 5 if sv > 0 else 4, (3, 2, 4, 1, 3), k, True)
    placed(m, container_lorry(CONTAINERS[3]), (-0.02, -0.12), 90)
    placed(m, container_lorry(CONTAINERS[0]), (0.08, 0.3), -90)
    placed(m, container_lorry(CONTAINERS[2]), (-0.12, 0.42), 0)
    for lamp in ((-0.3, -0.42), (-0.06, 0.43), (0.05, -0.32), (0.05, 0.12)):
        _lamp(m, *lamp, 0.22)
    for middle in (-0.24, 0.24):
        _deck(m, (edge, edge + 0.86), 0.065, middle, 0.012, CONCRETE, None, 0.1)
        with m.fine():
            for side in (middle - 0.063, middle + 0.063):
                m.box((edge, edge + 0.86), (side - 0.002, side + 0.002), (0.012, 0.0128), EDGE)
    placed(m, container_ship(CONTAINERS), (edge + 0.45, 0.0), 0)
    placed(m, gantry(0.36, 0.46, 0.04), (edge + 0.3, -0.24), 90)
    placed(m, gantry(0.36, 0.46, 0.04), (edge + 0.6, 0.24), -90)
    _road_out(m, [(-_apothem(), 0.02), (-0.53, 0.02)], 0.04, ASPHALT)
    with m.fine():
        for at in (-0.69, -0.62):
            m.box((at, at + 0.035), (0.018, 0.022), (0.0009, 0.0014), WHITE_LINE)
    _chain_link(m, [(0.28, -0.48), (-0.56, -0.48), (-0.56, -0.03)])
    _chain_link(m, [(-0.56, 0.07), (-0.56, 0.48), (0.28, 0.48)])
    walls(m, (-0.62, -0.58), (-0.08, -0.04), 0.04, CABIN)
    m.box((-0.625, -0.575), (-0.085, -0.035), (0.04, 0.046), HALL_ROOF)
    with m.fine():
        m.panel((-0.615, -0.59), (0.02, 0.034), -0.0394, GLASS)
    for k in range(6):
        at = -0.03 + 0.016 * k
        _beam(m, (-0.6, at), (-0.6, at + 0.016), (0.026, 0.031), 0.0018, GANTRY if k % 2 else CABIN)
    _greenery(m, 7)
    return m


def port_sprite(kind: str, heading: int) -> str:
    """The sprite of a port of a kind ("port", "big_port" or "mega_port") whose piers run
    `heading` degrees on the map."""
    return f"{kind}_{heading}"


_MODELS: dict[str, Callable[[], Model]] = {
    "port": port,
    "big_port": big_port,
    "mega_port": mega_port,
}

PORTS: dict[str, Callable[[], Sprite]] = {
    **{
        name: modelled(build, shadow=0.0, heading=math.radians(PORT_HEADINGS[1]))
        for name, build in _MODELS.items()
    },
    **{
        port_sprite(name, heading): modelled(build, shadow=0.0, heading=math.radians(heading))
        for name, build in _MODELS.items()
        for heading in PORT_HEADINGS
    },
}
