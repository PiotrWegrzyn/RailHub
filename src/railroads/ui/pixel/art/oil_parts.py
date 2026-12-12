"""What the oil refineries (railroads.ui.pixel.art.oil_refinery) and the oil well
(railroads.ui.pixel.art.oil_field) are built of, in metres as lit models
(railroads.ui.pixel.art.lit_scene): round pipes bent through any points, riveted tanks,
thin iron stacks, barrels of oil painted blue with white heads, as Standard Oil's were, and the
ground their works stand on, worn bare by feet and wheels and stained with oil.

Each thing builds round its own middle on the ground and is set down by Scene.placed. Round iron is
painted facet by facet by the way each one faces (Metal), so it shows the streak of light, the
darker band beside it and the pale rim that tell a pipe from a flat strip."""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache

import numpy as np
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.harbour import IRON, OAK, WEATHERED, WIRE, Wall
from railroads.ui.pixel.art.lit_scene import (
    _LOOKS,
    _VIEW,
    CELL_METRES,
    SUN,
    Flat,
    Floats,
    Paint,
    Scene,
    Stuff,
    Vec,
    _Spots,
)
from railroads.ui.pixel.art.mirror_works import heading
from railroads.ui.pixel.art.painter import Sprite, fineness
from railroads.ui.pixel.noise import noise


@dataclass(frozen=True, slots=True)
class Metal:
    """What a round thing is made of: its paint and how much it shines, from 0 for rust to 1 for
    polished metal."""

    paint: Paint
    shine: float = 0.4

    def toned(self, factor: float) -> Metal:
        return Metal(self.paint.toned(factor), self.shine)


BLACK = Metal(Paint((50, 48, 50)), 0.5)
BLACK_PLATES = Metal(Paint((56, 53, 53), Stuff.PLATES, 0.0, 1.5), 0.42)
RUSTY = Metal(Paint((116, 74, 54)), 0.2)
BRASS = Metal(Paint((206, 160, 74)), 0.7)
VALVE_RED = Paint((190, 52, 42))
SKY_GLINT = (232, 238, 244)
# From how shiny a tower of bare metal shows streaks of dirt down it.
STREAKED = 0.6

# Barrels of oil: staves in the blue of the rare tier (railroads.sim.ports.TIER_COLOURS), which
# what the refineries take and make is of, darkened, and white heads.
BLUE_STAVES = Paint((52, 98, 168))
WHITE_HEAD = Paint((240, 238, 230))
HOOP = Paint((52, 48, 48))

CRUDE = (30, 25, 24)
BROWN_OIL = (112, 60, 28)
AMBER = (198, 120, 32)
STRAW = (224, 178, 78)


def oil(colour: tuple[int, int, int], own: float = 0.72) -> Paint:
    """The still surface of oil in a tank or a pan, keeping `own` of its colour where it gives back
    the sky and what stands round it."""
    return Paint(colour, Stuff.POOL, own)


# How round metal shines.


@cache
def _lights(turn: float) -> tuple[Vec, Vec]:
    """Which way the sun stands, and the way half between it and the viewer, where metal shines
    brightest, in the metres of a scene whose u runs `turn` degrees on the map."""
    towards = _VIEW[2]
    half = SUN + towards
    half = half / np.linalg.norm(half)
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def in_scene(way: Sequence[float]) -> Vec:
        x, y, z = (float(a) for a in way)
        return x * c + y * n, y * c - x * n, z

    return in_scene(SUN), in_scene(half)


def _less_along(way: Vec, axis: Vec) -> Vec:
    """What of a way lies across an axis, of length one."""
    along = sum(a * b for a, b in zip(way, axis, strict=True))
    rest = [a - along * b for a, b in zip(way, axis, strict=True)]
    size = math.sqrt(sum(a * a for a in rest)) or 1.0
    return rest[0] / size, rest[1] / size, rest[2] / size


def gleaming(s: Scene, metal: Metal, normal: Vec, axis: Vec) -> Paint:
    """The paint of a facet of round metal lying along `axis` that looks `normal`: brightest half
    way between the sun and the viewer, darker past that on the side away from the sun, and pale
    again along that side's rim, where it gives back the sky."""
    if metal.shine <= 0:
        return metal.paint
    frame = s._frames[-1]
    sun, half = _lights(heading())
    along = frame.way(axis)
    across = _less_along(half, along)
    sunward = _less_along(_less_along(sun, along), across)
    n = frame.way(normal)
    to_half = sum(a * b for a, b in zip(n, across, strict=True))
    to_sun = sum(a * b for a, b in zip(n, sunward, strict=True))
    turn = math.degrees(math.atan2(to_sun, to_half))

    def near(at: float, wide: float) -> float:
        return math.exp(-(((turn - at) / wide) ** 2))

    glint = 0.62 * near(0.0, 11.0) + 0.20 * near(4.0, 34.0) + 0.24 * near(-84.0, 16.0)
    dark = 0.50 * near(-40.0, 22.0) + 0.22 * near(58.0, 20.0)
    colour = [
        min(255, round(c * (1 - metal.shine * dark) + (sky - c) * metal.shine * glint))
        for c, sky in zip(metal.paint.colour, SKY_GLINT, strict=True)
    ]
    paint = metal.paint
    return Paint((colour[0], colour[1], colour[2]), paint.stuff, paint.wide, paint.high)


def turned(
    s: Scene,
    profile: Sequence[Flat],
    metal: Metal,
    at: Flat = (0.0, 0.0),
    sides: int = 24,
    cap: Paint | None = None,
) -> None:
    """A round thing on an upright axis, as Scene.lathe makes it: `profile` gives how far out it
    reaches at each height, (z, r). Riveted plates run on round it from facet to facet."""
    cu, cv = at
    ring = [
        (math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides)
    ]
    for (z0, r0), (z1, r1) in itertools.pairwise(profile):
        lift = (r0 - r1) / (z1 - z0) if abs(z1 - z0) > 1e-9 else math.copysign(1e6, r0 - r1)
        facet = 2 * max(r0, r1) * math.sin(math.pi / sides)
        for k in range(sides):
            (c0, n0), (c1, n1) = ring[k], ring[(k + 1) % sides]
            mid_c, mid_n = (c0 + c1) / 2, (n0 + n1) / 2
            corners = [
                (cu + r0 * c0, cv + r0 * n0, z0),
                (cu + r0 * c1, cv + r0 * n1, z0),
                (cu + r1 * c1, cv + r1 * n1, z1),
                (cu + r1 * c0, cv + r1 * n0, z1),
            ]
            if r1 < 1e-6:
                corners = corners[:3]
            elif r0 < 1e-6:
                corners = [corners[0], corners[2], corners[3]]
            paint = gleaming(s, metal, (mid_c, mid_n, 0.0), (0.0, 0.0, 1.0))
            if metal.shine >= STREAKED:
                paint = paint.toned(0.95 + 0.09 * ((k * 13) % 7) / 6)
            if paint.stuff is Stuff.PLATES:
                paint = Paint(paint.colour, paint.stuff, k * facet, paint.high)
            normal = (mid_c, mid_n, lift)
            s.face(corners, paint, normal, (-mid_n, mid_c, 0.0))
    if cap is not None:
        z, r = profile[-1]
        s.face([(cu + r * c, cv + r * n, z) for c, n in ring], cap, (0, 0, 1), (1, 0, 0))


# Pipes.


def _bent(points: Sequence[Sequence[float]], bend: float, steps: int = 4) -> list[Vec]:
    """A path through `points` with each of its corners rounded off from `bend` metres before it
    to `bend` metres past it, or less where the way between two corners is too short."""
    path: list[Vec] = [_vec(points[0])]
    for before, corner, after in zip(points, points[1:], points[2:], strict=False):
        into, out = math.dist(before, corner), math.dist(corner, after)
        reach = min(bend, into * 0.5, out * 0.5)
        a = [c + (b - c) * reach / into for b, c in zip(before, corner, strict=True)]
        b = [c + (d - c) * reach / out for d, c in zip(after, corner, strict=True)]
        for k in range(steps + 1):
            t = k / steps
            spot = [
                (1 - t) ** 2 * p + 2 * t * (1 - t) * c + t**2 * q
                for p, c, q in zip(a, corner, b, strict=True)
            ]
            if math.dist(spot, path[-1]) > 1e-4:
                path.append(_vec(spot))
    if math.dist(points[-1], path[-1]) > 1e-4:
        path.append(_vec(points[-1]))
    return path


def _vec(point: Sequence[float]) -> Vec:
    x, y, z = point
    return x, y, z


def _towards(a: Sequence[float], b: Sequence[float]) -> Vec:
    long = math.dist(a, b) or 1.0
    x, y, z = ((q - p) / long for p, q in zip(a, b, strict=True))
    return x, y, z


def _cross(a: Vec, b: Vec) -> Vec:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def pipe(
    s: Scene,
    points: Sequence[Sequence[float]],
    radius: float,
    metal: Metal = BLACK,
    bend: float | None = None,
    sides: int = 12,
    flanges: Sequence[float] = (),
    ends: bool = True,
) -> None:
    """A round pipe `radius` thick from its middle through `points`, bent smoothly at each of its
    corners `bend` metres either way, with flanges `flanges` metres along it."""
    path = _bent(points, 2.6 * radius if bend is None else bend)
    ways = [_towards(a, b) for a, b in itertools.pairwise(path)]
    along = [
        ways[0],
        *(
            _towards((0, 0, 0), [a + b for a, b in zip(p, q, strict=True)])
            for p, q in itertools.pairwise(ways)
        ),
        ways[-1],
    ]
    side = _cross(along[0], (0.0, 0.0, 1.0) if abs(along[0][2]) < 0.9 else (1.0, 0.0, 0.0))
    rings: list[tuple[list[Vec], list[Vec]]] = []
    for middle, way in zip(path, along, strict=True):
        side = _less_along(side, way)
        up = _cross(side, way)
        out = []
        for k in range(sides):
            t = 2 * math.pi * (k + 0.5) / sides
            c, n = math.cos(t), math.sin(t)
            out.append(_vec([c * a + n * b for a, b in zip(side, up, strict=True)]))
        rings.append(
            (
                [
                    _vec([m + radius * o for m, o in zip(middle, way_out, strict=True)])
                    for way_out in out
                ],
                out,
            )
        )
    for j, ((one, out_one), (two, out_two)) in enumerate(itertools.pairwise(rings)):
        axis = ways[j]
        for k in range(sides):
            n = (k + 1) % sides
            normal = _towards(
                (0, 0, 0),
                [
                    a + b + c + d
                    for a, b, c, d in zip(
                        out_one[k], out_one[n], out_two[k], out_two[n], strict=True
                    )
                ],
            )
            paint = gleaming(s, metal, normal, axis)
            s.face([one[k], two[k], two[n], one[n]], paint, normal, axis)
    if ends:
        for (ring, _), way in ((rings[0], [-a for a in ways[0]]), (rings[-1], ways[-1])):
            s.face(ring, metal.paint.toned(0.62), way)
    for far in flanges:
        _flange(s, path, far, radius * 1.42, metal.toned(0.86), sides)


def _flange(
    s: Scene, path: Sequence[Vec], far: float, radius: float, metal: Metal, sides: int
) -> None:
    """The bolted collar where two lengths of a pipe meet, `far` metres along its path."""
    for a, b in itertools.pairwise(path):
        long = math.dist(a, b)
        if far <= long:
            way = _towards(a, b)
            at = [p + d * far for p, d in zip(a, way, strict=True)]
            half = 0.10 + 0.05 * radius
            foot, head = ([p + d * e for p, d in zip(at, way, strict=True)] for e in (-half, half))
            pipe(s, [foot, head], radius, metal, sides=sides)
            return
        far -= long


def valve(s: Scene, at: Sequence[float], radius: float, size: float = 0.42) -> None:
    """A valve on a pipe running past `at`, `radius` thick, with a red wheel over it."""
    u, v, z = at
    turned(
        s,
        [(z - radius * 1.2, radius * 1.5), (z + radius * 1.3, radius * 1.3)],
        BLACK,
        (u, v),
        8,
        IRON,
    )
    s.post(u, v, (z + radius, z + radius + 0.7), 0.07, IRON, sides=6)
    top = z + radius + 0.7
    turned(s, [(top, size), (top + 0.09, size)], Metal(VALVE_RED, 0.2), (u, v), 10, VALVE_RED)


def trestle(
    s: Scene, at: Flat, z: float, wide: float, way: float = 0.0, paint: Paint = WEATHERED
) -> None:
    """Two posts and a cross beam carrying pipes `z` metres up, `wide` across, over a line running
    `way` degrees from u."""
    with s.placed(*at, 0.0, way):
        for side in (-wide / 2, wide / 2):
            s.box((-0.11, 0.11), (side - 0.11, side + 0.11), (0.0, z), paint)
        s.box((-0.13, 0.13), (-wide / 2 - 0.25, wide / 2 + 0.25), (z - 0.22, z), paint)


# Tanks and stacks.


def ladder(s: Scene, at: Flat, z: Flat, way: float, paint: Paint = IRON) -> None:
    """A ladder up the side of something round, its rungs across, its back `way` degrees from u."""
    c, n = math.cos(math.radians(way)), math.sin(math.radians(way))
    with s.thin():
        rails = [(at[0] - n * side, at[1] + c * side) for side in (-0.28, 0.28)]
        for u, v in rails:
            s.bar((u, v, z[0]), (u, v, z[1]), 0.1, paint)
        count = max(1, round((z[1] - z[0]) / 0.55))
        for k in range(count):
            high = z[0] + (z[1] - z[0]) * (k + 0.5) / count
            s.bar((*rails[0], high), (*rails[1], high), 0.08, paint)


def ring_rail(
    s: Scene,
    radius: float,
    z: float,
    paint: Paint,
    span: Flat = (0.0, 360.0),
    high: float = 1.1,
    at: Flat = (0.0, 0.0),
    every: float = 1.5,
) -> None:
    """A handrail round something `radius` from its middle, over the turn `span` in degrees from
    u towards v."""
    turn = math.radians(span[1] - span[0])
    count = max(2, round(abs(turn) * radius / every))
    spots = []
    for k in range(count + 1):
        t = math.radians(span[0]) + turn * k / count
        spots.append((at[0] + radius * math.cos(t), at[1] + radius * math.sin(t)))
    with s.thin():
        for u, v in spots:
            s.bar((u, v, z), (u, v, z + high), 0.09, paint)
        for (a, b), (c, d) in itertools.pairwise(spots):
            for up in (high, high * 0.52):
                s.bar((a, b, z + up), (c, d, z + up), 0.09, paint)


def tank_stair(
    s: Scene, radius: float, z: Flat, span: Flat, tread: Paint, rail: Paint, wide: float = 0.95
) -> None:
    """A stair winding up the outside of a tank from `z[0]` to `z[1]` over the turn `span`, in
    degrees from u towards v."""
    long = abs(math.radians(span[1] - span[0])) * (radius + wide / 2)
    steps = max(4, round(max(long / 0.42, (z[1] - z[0]) / 0.3)))
    out = radius + wide
    rails: list[Vec] = []
    for k in range(steps):
        t0, t1 = (math.radians(span[0] + (span[1] - span[0]) * (k + e) / steps) for e in (0.0, 1.0))
        high = z[0] + (z[1] - z[0]) * (k + 1) / steps
        corners = [
            (r * math.cos(t), r * math.sin(t))
            for r, t in ((radius, t0), (out, t0), (out, t1), (radius, t1))
        ]
        s.prism(corners, (high - 0.12, high), tread)
        mid = (t0 + t1) / 2
        rails.append((out * math.cos(mid), out * math.sin(mid), high + 1.05))
    with s.thin():
        for a, b in itertools.pairwise(rails):
            s.bar(a, b, 0.1, rail)
            s.bar((*a[:2], a[2] - 0.5), (*b[:2], b[2] - 0.5), 0.07, rail)
        for a in rails[:: max(1, steps // 9)]:
            s.bar((*a[:2], a[2] - 1.05), a, 0.08, rail)


def riveted_tank(
    s: Scene,
    radius: float,
    high: float,
    metal: Metal,
    roof: Metal,
    rise: float,
    sides: int = 40,
    over: float = 0.28,
    foot: Paint | None = None,
) -> None:
    """An iron tank of riveted plates under a low cone, on a ring of stone if given one."""
    low = 0.0
    if foot is not None:
        s.lathe([(0.0, radius + 0.55), (0.35, radius + 0.55)], foot, foot.toned(1.06), sides=sides)
        low = 0.35
    turned(s, [(low, radius), (high, radius)], metal, sides=sides)
    turned(s, [(high - 0.22, radius + 0.1), (high, radius + 0.1)], metal.toned(0.9), sides=sides)
    s.thing()
    cone(s, radius + over, (high, high + rise), roof, sides)


def cone(s: Scene, radius: float, z: Flat, metal: Metal, sides: int = 40, top: float = 0.0) -> None:
    """A low cone for a roof, laid in wedges each a little its own shade, over a thin edge, `top`
    across from its middle where it is cut off."""
    (low, peak), edge = z, metal.paint.toned(0.62)
    for k in range(sides):
        t0, t1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        a, b = ((radius * math.cos(t), radius * math.sin(t)) for t in (t0, t1))
        c, d = ((top * math.cos(t), top * math.sin(t)) for t in (t1, t0))
        mid = (t0 + t1) / 2
        rise = (radius - top) / (peak - low)
        shade = 0.94 + 0.10 * ((k * 7) % 5) / 4
        corners = [(*a, low), (*b, low), (*c, peak)] + ([(*d, peak)] if top > 0 else [])
        paint = metal.paint.toned(shade)
        s.face(
            corners, paint, (math.cos(mid), math.sin(mid), rise), (-math.sin(mid), math.cos(mid), 0)
        )
        skirt = [(*a, low - 0.16), (*b, low - 0.16), (*b, low), (*a, low)]
        s.face(skirt, edge, (math.cos(mid), math.sin(mid), 0.0))


def iron_stack(
    s: Scene, high: float, radius: float, metal: Metal = BLACK, bands: int = 3, foot: float = 0.0
) -> None:
    """A thin stack of sheet iron from `foot` up, a little thinner at its head, banded, with a
    flared crown."""
    head = radius * 0.80
    turned(
        s,
        [(foot, radius * 1.5), (foot + 0.5, radius * 1.45), (foot + 0.9, radius)],
        metal,
        sides=14,
    )
    turned(s, [(foot + 0.9, radius), (high - 0.9, head)], metal, sides=14)
    for k in range(bands):
        z = foot + (high - foot) * (k + 1) / (bands + 1)
        wide = radius + (head - radius) * (z - foot) / (high - foot) + 0.07
        turned(s, [(z, wide), (z + 0.22, wide)], metal.toned(1.2), sides=14)
    crown = [(high - 0.9, head), (high - 0.35, head * 1.5), (high, head * 1.55)]
    turned(s, crown, metal.toned(1.1), sides=14, cap=Paint((22, 20, 20)))


def guys(s: Scene, z: float, reach: float, feet: Sequence[float], spread: float = 0.5) -> None:
    """The wires staying a stack from `z` up it to the ground `reach` metres off, one at each turn
    in `feet`, in degrees from u towards v."""
    for turn in feet:
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.rope((spread * c, spread * n, z), (reach * c, reach * n, 0.1), 0.07, WIRE)


def ring_floor(
    s: Scene,
    radii: Flat,
    z: float,
    span: Flat,
    paint: Paint,
    at: Flat = (0.0, 0.0),
    thick: float = 0.16,
) -> None:
    """The floor of a gallery round something, from `radii[0]` to `radii[1]` from its middle and
    over the turn `span` in degrees from u towards v, its top at `z`."""
    count = max(3, round(abs(span[1] - span[0]) / 15))
    for k in range(count):
        t0, t1 = (math.radians(span[0] + (span[1] - span[0]) * (k + e) / count) for e in (0.0, 1.0))
        spots = [
            (at[0] + r * math.cos(t), at[1] + r * math.sin(t))
            for r, t in ((radii[0], t0), (radii[1], t0), (radii[1], t1), (radii[0], t1))
        ]
        s.prism(spots, (z - thick, z), paint)


def gallery(
    s: Scene,
    radius: float,
    z: float,
    span: Flat,
    floor: Paint,
    rail: Paint,
    at: Flat = (0.0, 0.0),
    out: float = 1.15,
) -> None:
    """A gallery round a column `radius` thick, railed along its outside and across its ends."""
    ring_floor(s, (radius, radius + out), z, span, floor, at)
    ring_rail(s, radius + out - 0.05, z, rail, span, at=at, every=1.2)
    if abs(span[1] - span[0]) < 359:
        with s.thin():
            for turn in span:
                c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                for up in (0.57, 1.1):
                    a, b = (
                        (at[0] + r * c, at[1] + r * n, z + up)
                        for r in (radius, radius + out - 0.05)
                    )
                    s.bar(a, b, 0.09, rail)


def shiny_ball(s: Scene, radius: float, z: float, metal: Metal, sides: int = 36) -> None:
    """A ball of painted metal with its middle `z` up, shining where it faces half way between the
    sun and the viewer."""
    frame = s._frames[-1]
    _, half = _lights(heading())
    steps = sides // 2
    for j in range(steps):
        low, top = (math.pi * (j + e) / steps - math.pi / 2 for e in (0.0, 1.0))
        for k in range(sides):
            t0, t1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
            spots = [(a, t) for a, t in ((low, t0), (low, t1), (top, t1), (top, t0))]
            corners = [
                _vec(
                    (
                        radius * math.cos(a) * math.cos(t),
                        radius * math.cos(a) * math.sin(t),
                        z + radius * math.sin(a),
                    )
                )
                for a, t in spots
            ]
            corners = corners[1:] if j == 0 else corners[:3] if j == steps - 1 else corners
            mid, t = (low + top) / 2, (t0 + t1) / 2
            normal = (math.cos(mid) * math.cos(t), math.cos(mid) * math.sin(t), math.sin(mid))
            s.face(
                corners,
                _spotlit(metal, frame.way(normal), half),
                normal,
                (-math.sin(t), math.cos(t), 0.0),
            )


def _spotlit(metal: Metal, normal: Vec, half: Vec) -> Paint:
    """The paint of a facet of a shiny dome or ball looking `normal` in the scene, brightest round
    the way `half` between the sun and the viewer."""
    off = math.degrees(
        math.acos(max(-1.0, min(1.0, sum(a * b for a, b in zip(normal, half, strict=True)))))
    )
    glint = 0.70 * math.exp(-((off / 13.0) ** 2)) + 0.22 * math.exp(-((off / 42.0) ** 2))
    colour = [
        min(255, round(c + (sky - c) * metal.shine * glint))
        for c, sky in zip(metal.paint.colour, SKY_GLINT, strict=True)
    ]
    return Paint(
        (colour[0], colour[1], colour[2]), metal.paint.stuff, metal.paint.wide, metal.paint.high
    )


def ribbed_dome(s: Scene, radius: float, z: Flat, metal: Metal, rib: Paint, rings: int = 5) -> None:
    """A wide low dome of three-sided panes between ribs, as aluminium ones over crude tanks are,
    from its rim at `z[0]` to its crown at `z[1]`."""
    low, rise = z[0], z[1] - z[0]
    bow = (radius * radius + rise * rise) / (2 * rise)
    frame = s._frames[-1]
    _, half = _lights(heading())

    def at(ring: int, k: float) -> Vec:
        if ring == 0:
            return 0.0, 0.0, low + rise
        out = radius * ring / rings
        turn = 2 * math.pi * k / (6 * ring)
        return (
            out * math.cos(turn),
            out * math.sin(turn),
            low + math.sqrt(bow * bow - out * out) - bow + rise,
        )

    middle = (0.0, 0.0, low + rise - bow)
    number = 0
    for ring in range(1, rings + 1):
        for side in range(6):
            for j in range(ring):
                k, inner = side * ring + j, side * (ring - 1) + j
                panes = [[at(ring, k), at(ring, k + 1), at(ring - 1, inner)]]
                if j < ring - 1:
                    panes.append([at(ring, k + 1), at(ring - 1, inner + 1), at(ring - 1, inner)])
                for pane in panes:
                    number += 1
                    normal = _towards(middle, [sum(p[i] for p in pane) / 3 for i in range(3)])
                    tone = 0.93 + 0.10 * ((number * 7) % 6) / 5
                    s.face(pane, _spotlit(metal.toned(tone), frame.way(normal), half), normal)
                    with s.thin():
                        for a, b in itertools.pairwise(pane):
                            s.bar(a, b, 0.11, rib)


# Barrels.


def oil_barrel(s: Scene, size: float = 1.3, staves: Paint = BLUE_STAVES) -> None:
    """A barrel of oil lying along u, its staves blue between dark hoops and its heads white."""
    long, belly, end = 0.86 * size, 0.33 * size, 0.27 * size
    ring = [(math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)) for k in range(-1, 8)]
    stations = (
        (0.0, end),
        (0.10, end + 0.02),
        (0.28, belly - 0.02),
        (0.5, belly),
        (0.72, belly - 0.02),
        (0.90, end + 0.02),
        (1.0, end),
    )
    sections = [[(long * (t - 0.5), r * c, belly + r * n) for c, n in ring] for t, r in stations]
    with s.thin():
        for j, (one, two) in enumerate(itertools.pairwise(sections)):
            paint = HOOP if j in (1, 4) else staves
            s.skin([one, two], paint, (0.0, belly))
        for section, way in ((sections[0], -1.0), (sections[-1], 1.0)):
            s.face(
                [(u + way * 0.01, v, z) for u, v, z in section], WHITE_HEAD, (way, 0, 0), (0, 1, 0)
            )


def standing_barrel(s: Scene, size: float = 1.3, staves: Paint = BLUE_STAVES) -> None:
    """The same barrel stood on its end."""
    high, belly, end = 0.86 * size, 0.33 * size, 0.27 * size
    with s.thin():
        s.lathe(
            [(0.0, end), (high * 0.3, belly), (high * 0.7, belly), (high, end)],
            staves,
            WHITE_HEAD,
            sides=12,
        )
        for at in (0.22, 0.70):
            s.lathe(
                [(high * at, belly + 0.015), (high * (at + 0.09), belly + 0.015)], HOOP, sides=12
            )


def barrel_stack(s: Scene, count: int, rows: int, deep: int = 1, size: float = 1.3) -> None:
    """Barrels of oil laid along u in rows across v, `count` in the lowest and one fewer in each
    over it, `deep` of them end to end."""
    wide, long = 0.68 * size, 0.90 * size
    for row in range(rows):
        for k in range(count - row):
            for j in range(deep):
                at = (
                    (j - (deep - 1) / 2) * long,
                    (k - (count - row - 1) / 2) * wide,
                    row * wide * 0.87,
                )
                with s.placed(*at):
                    oil_barrel(s, size)
    for side in (-1.0, 1.0):
        s.box(
            (-long * deep / 2, long * deep / 2),
            (side * count * wide / 2 - 0.08, side * count * wide / 2 + 0.08),
            (0.0, 0.16),
            OAK,
        )


# The strokes of the letters a works' name is painted in, each from one spot to the next in a box
# of one by one.
LETTERS: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "N": ((0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 1.0, 0.0), (1.0, 0.0, 1.0, 1.0)),
    "A": ((0.0, 0.0, 0.5, 1.0), (0.5, 1.0, 1.0, 0.0), (0.2, 0.36, 0.8, 0.36)),
    "F": ((0.08, 0.0, 0.08, 1.0), (0.0, 1.0, 0.95, 1.0), (0.08, 0.52, 0.75, 0.52)),
    "T": ((0.5, 0.0, 0.5, 1.0), (0.0, 1.0, 1.0, 1.0)),
}


def written(
    wall: Wall, word: str, at: float, z: float, size: Flat, gap: float, paint: Paint, out: float
) -> None:
    """A word painted on a wall, its middle `at` along it and its foot at `z`, each letter `size`
    wide and high and `gap` from the next."""
    wide, high = size
    start = at - (len(word) * (wide + gap) - gap) / 2
    for k, letter in enumerate(word):
        a = start + k * (wide + gap)
        for x0, z0, x1, z1 in LETTERS[letter]:
            foot, head = (a + x0 * wide, z + z0 * high), (a + x1 * wide, z + z1 * high)
            wall.slant(foot, head, 0.21 * high, paint, out)


# The ground.


@dataclass(frozen=True, slots=True)
class Worn:
    """Ground worn by work: what it is made of, the ways and the spots it is worn along, each as
    two ends and how far either side of the line between them it reaches (u0, v0, u1, v1, reach) in
    metres, and how raggedly the grass breaks it up."""

    paint: Paint
    along: tuple[tuple[float, float, float, float, float], ...]
    frayed: float = 1.5
    solid: float = 1.0


def spot(u: float, v: float, reach: float) -> tuple[float, float, float, float, float]:
    return u, v, u, v, reach


def worn_ground(
    layers: Sequence[Worn], room: Callable[[Floats, Floats], Floats], seed: int = 5
) -> Sprite:
    """The ground of a works, drawn apart to lie under its model: each of `layers` laid over those
    before it and frayed into what is under it, all fading out as `room` does."""
    k = fineness() * PIXEL_CELL_WIDTH / CELL_METRES
    reach = CELL_METRES / 2 / math.cos(math.pi / 6)
    half_x, half_y = math.ceil(reach * k), math.ceil(reach * TILT * k)
    x, y = np.meshgrid(
        (np.arange(-half_x, half_x, dtype=np.float32) + np.float32(0.5)) / np.float32(k),
        (np.arange(-half_y, half_y, dtype=np.float32) + np.float32(0.5)) / np.float32(k * TILT),
    )
    shape, x, y = x.shape, x.ravel(), y.ravel()
    c, n = math.cos(math.radians(heading())), math.sin(math.radians(heading()))
    u, v = x * np.float32(c) + y * np.float32(n), y * np.float32(c) - x * np.float32(n)
    kept = room(u, v)
    colour = np.zeros((len(x), 3), dtype=np.float32)
    alpha = np.zeros(len(x), dtype=np.float32)
    for number, worn in enumerate(layers):
        inside = np.full(len(x), -np.inf, dtype=np.float32)
        for u0, v0, u1, v1, far in worn.along:
            du, dv = u1 - u0, v1 - v0
            long = du * du + dv * dv
            t = np.clip(((u - u0) * du + (v - v0) * dv) / long, 0, 1) if long > 0 else 0.0
            inside = np.maximum(inside, far - np.hypot(u - u0 - t * du, v - v0 - t * dv))
        tufts = 0.55 * noise(x, y, 2.3, seed + 7 * number) + 0.30 * noise(
            x, y, 0.8, seed + 1 + 7 * number
        )
        tufts += 0.15 * noise(x, y, 0.3, seed + 2 + 7 * number)
        share = (
            np.clip((inside + worn.frayed * 2.4 * (tufts - 0.52)) / 0.35, 0, 1) * worn.solid * kept
        )
        at = np.flatnonzero(share > 0.004)
        if not len(at):
            continue
        nothing = np.zeros(len(at), dtype=np.float32)
        flat = np.broadcast_to(np.array(worn.paint.colour, dtype=np.float32), (len(at), 3))
        face = np.zeros(len(at), dtype=np.int64)
        size = np.zeros((len(at), 2), dtype=np.float32)
        looks = _LOOKS[worn.paint.stuff](
            _Spots(x[at], y[at], x[at], y[at], nothing, size, size, face, flat)
        )
        over = share[at]
        total = over + alpha[at] * (1 - over)
        mixed = looks * over[:, None] + colour[at] * (alpha[at] * (1 - over))[:, None]
        colour[at] = mixed / np.maximum(total, 1e-6)[:, None]
        alpha[at] = total
    out = np.zeros((len(x), 4), dtype=np.uint8)
    out[:, :3] = np.clip(np.rint(colour), 0, 255)
    out[:, 3] = np.rint(alpha * 255)
    return Sprite(Image.fromarray(out.reshape(*shape, 4)), (half_x, half_y))


# What drifts on the wind.


@dataclass(frozen=True, slots=True)
class Plume:
    """Smoke or steam leaving `at`, (u, v, z): its colour, how far across the picture the wind
    carries it and how far it rises over that, in metres, how thick it starts and ends, and how
    solid it is where it starts."""

    at: Vec
    colour: tuple[int, int, int]
    drift: float = 8.0
    rise: float = 4.5
    thick: Flat = (0.45, 1.9)
    solid: float = 0.5


SMOKE = (138, 133, 130)
STEAM = (238, 240, 242)


def on_picture(at: Vec) -> Flat:
    """Where a point of a works shows on its picture, in metres across and down it."""
    c, n = math.cos(math.radians(heading())), math.sin(math.radians(heading()))
    u, v, z = at
    x, y = u * c - v * n, u * n + v * c
    return x, y * TILT - z * math.sqrt(1 - TILT**2)


def haze(plumes: Sequence[Plume], seed: int = 3) -> Sprite:
    """What drifts over a works, drawn apart to lie over its model: each plume a row of soft puffs
    growing and thinning as the wind takes it, broken up by the air."""
    k = fineness() * PIXEL_CELL_WIDTH / CELL_METRES
    starts = [on_picture(plume.at) for plume in plumes]
    room = 3.5
    left = min(x for x, _ in starts) - room
    right = max(x + plume.drift for (x, _), plume in zip(starts, plumes, strict=True)) + room
    top = min(y - plume.rise for (_, y), plume in zip(starts, plumes, strict=True)) - room
    foot = max(max(y for _, y in starts) + room, 1.0)
    ax, ay = math.ceil(-min(left, 0.0) * k), math.ceil(-min(top, 0.0) * k)
    wide, high = ax + math.ceil(max(right, 0.0) * k) + 1, ay + math.ceil(foot * k) + 1
    colour = np.zeros((high, wide, 3), dtype=np.float32)
    alpha = np.zeros((high, wide), dtype=np.float32)
    for number, ((x0, y0), plume) in enumerate(zip(starts, plumes, strict=True)):
        puffs = 26
        thick = np.zeros((high, wide), dtype=np.float32)
        for j in range(puffs):
            t = j / (puffs - 1)
            x = x0 + plume.drift * t**1.25 + 0.25 * math.sin(5.1 * t + number)
            y = y0 - plume.rise * t**0.72 + 0.22 * math.sin(7.3 * t + 2 * number)
            reach = plume.thick[0] + (plume.thick[1] - plume.thick[0]) * t**0.8
            share = (1 - t) ** 1.35 * 0.55
            c0, c1 = (max(0, min(wide, round(ax + (x + e * 2.4 * reach) * k))) for e in (-1, 1))
            r0, r1 = (max(0, min(high, round(ay + (y + e * 2.4 * reach) * k))) for e in (-1, 1))
            px = (np.arange(c0, c1, dtype=np.float32) + 0.5 - ax) / np.float32(k) - np.float32(x)
            py = (np.arange(r0, r1, dtype=np.float32) + 0.5 - ay) / np.float32(k) - np.float32(y)
            away = (px[None, :] ** 2 + py[:, None] ** 2) / np.float32(reach * reach)
            thick[r0:r1, c0:c1] += np.float32(share) * np.exp(-1.6 * away)
        rows, cols = np.nonzero(thick > 0.004)
        x, y = (cols - ax) / np.float32(k), (rows - ay) / np.float32(k)
        torn = 0.6 * noise(x, y, 1.5, seed + number) + 0.4 * noise(x, y, 0.6, seed + 40 + number)
        solid = plume.solid * (1 - np.exp(-1.7 * thick[rows, cols] * (0.35 + 1.3 * torn)))
        # Darker where it leaves the stack, paler as it thins, lit along its upper left.
        gone = np.clip((x - np.float32(x0)) / np.float32(max(plume.drift, 0.1)), 0, 1)
        lit = (
            0.70
            + 0.30 * np.sqrt(gone)
            + 0.24 * (noise(x + 0.3, y + 0.35, 1.5, seed + number) - 0.5)
        )
        own = alpha[rows, cols]
        total = solid + own * (1 - solid)
        paint = np.array(plume.colour, dtype=np.float32) * lit[:, None].astype(np.float32)
        mixed = paint * solid[:, None] + colour[rows, cols] * (own * (1 - solid))[:, None]
        colour[rows, cols] = mixed / np.maximum(total, 1e-6)[:, None]
        alpha[rows, cols] = total
    out = np.zeros((high, wide, 4), dtype=np.uint8)
    out[..., :3] = np.clip(np.rint(colour), 0, 255)
    out[..., 3] = np.rint(alpha * 255)
    return Sprite(Image.fromarray(out), (ax, ay))


@dataclass(frozen=True, slots=True)
class Flame:
    """A flame burning off gas at `at`, (u, v, z), `long` metres from its root to its tip and
    leaning with the wind."""

    at: Vec
    long: float = 8.0
    thick: float = 1.3


# How a flame's colour runs from its edge to its heart, and how solid it is there.
FLAME = (
    (0.00, (150, 56, 30), 0.0),
    (0.16, (208, 84, 30), 0.60),
    (0.40, (242, 132, 38), 0.90),
    (0.68, (253, 188, 76), 0.97),
    (1.00, (255, 240, 180), 1.0),
)


def burning(flame: Flame, seed: int = 16) -> Sprite:
    """A flame's picture, drawn apart to lie over its works: a tongue torn by the wind along its
    edges, pale at its root's heart and dark orange where it breaks up."""
    k = fineness() * PIXEL_CELL_WIDTH / CELL_METRES
    x0, y0 = on_picture(flame.at)
    left, right = x0 - 2.0 * flame.thick - 1, x0 + 0.8 * flame.long + flame.thick + 1
    top, foot = y0 - 1.1 * flame.long, y0 + 1.0
    ax, ay = math.ceil(-min(left, 0.0) * k), math.ceil(-min(top, 0.0) * k)
    wide, high = ax + math.ceil(max(right, 0.0) * k) + 1, ay + math.ceil(max(foot, 1.0) * k) + 1
    rows, cols = np.mgrid[0:high, 0:wide]
    x = ((cols + 0.5 - ax) / k - x0).astype(np.float32).ravel()
    y = (y0 - (rows + 0.5 - ay) / k).astype(np.float32).ravel()
    # Along the flame and across it, its line bending over with the wind as it rises.
    lean = 0.50
    up = math.sqrt(1 - lean * lean)
    t = (x * np.float32(lean) + y * np.float32(up)) / np.float32(flame.long)
    rise = np.clip(t, 0, 1)
    bow = np.float32(0.13 * flame.long) * np.sin(rise * np.float32(math.pi))
    sway = noise(rise * 3.2, np.full_like(rise, 0.5), 1.0, seed) - np.float32(0.5)
    across = (
        x * np.float32(up)
        - y * np.float32(lean)
        + bow
        + sway * rise * np.float32(1.1 * flame.thick)
    )
    body = np.clip(np.sin(rise**0.66 * np.float32(math.pi)), 0, 1) ** 0.80
    reach = np.maximum(body * (1.15 - 0.35 * rise) * np.float32(flame.thick), 1e-3)
    # The air tears it into tongues along its length, the more the higher.
    tongue = 0.62 * noise(across * 1.25, t * flame.long * 0.42, 0.62, seed + 1)
    tongue += 0.38 * noise(across * 1.4, t * flame.long * 0.6, 0.30, seed + 2)
    heart = 1.20 - (np.abs(across) / reach) ** 1.35 - (0.30 + 1.25 * rise) * (0.92 - tongue)
    heart = np.where((t > 0) & (t < 1), np.clip(heart, 0, 1), 0)
    stops = [stop for stop, _, _ in FLAME]
    out = np.zeros((len(x), 4), dtype=np.uint8)
    for channel in range(3):
        out[:, channel] = np.rint(
            np.interp(heart, stops, [colour[channel] for _, colour, _ in FLAME])
        )
    out[:, 3] = np.rint(255 * np.interp(heart, stops, [solid for _, _, solid in FLAME]))
    return Sprite(Image.fromarray(out.reshape(high, wide, 4)), (ax, ay))


def hex_room(edge: float, fade: float = 1.6) -> Callable[[Floats, Floats], Floats]:
    """How solid a works' ground may be at spots round its middle: all of it inside the hex whose
    sides lie `edge` metres off, fading to nothing over the last `fade` of them."""

    def room(u: Floats, v: Floats) -> Floats:
        out = np.full(len(u), -np.inf, dtype=np.float32)
        for k in range(6):
            turn = math.radians(60 * k + 30)
            out = np.maximum(out, u * np.float32(math.cos(turn)) + v * np.float32(math.sin(turn)))
        return np.clip((np.float32(edge) - out) / np.float32(fade), 0, 1)

    return room
