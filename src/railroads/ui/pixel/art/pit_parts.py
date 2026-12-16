"""What collieries (railroads.ui.pixel.art.coal_mines) are built of, in metres as lit models
(railroads.ui.pixel.art.lit_scene): the two red wheels every one of them is told by and the ropes
over them, sidings and the wagons their coal leaves in, the tubs it comes up in, coal heaped as it
lies, floors on timber legs, stairs and boilers in their bricks, the men and the blackened ground.

Each thing builds round its own middle on the ground and is set down by Scene.placed."""

import itertools
import math
from collections.abc import Sequence

import numpy as np

from railroads.ui.pixel.art.figures import Man, man, tool
from railroads.ui.pixel.art.harbour import IRON, Wall
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.mirror_works import LYING_ROOM, SLANT, STANDING_ROOM
from railroads.ui.pixel.art.oil_parts import BLACK, pipe, turned
from railroads.ui.pixel.noise import noise

COAL = Paint((46, 45, 50), Stuff.COAL)
WAGON = Paint((58, 55, 56), Stuff.PLANKS, 0.24)
WAGON_RIM = Paint((104, 98, 94), Stuff.TIMBER)
WAGON_IRON = Paint((40, 38, 40))
TUB_WOOD = Paint((112, 92, 72), Stuff.PLANKS, 0.22)
SLEEPER = Paint((86, 68, 52), Stuff.TIMBER)
RAIL = Paint((92, 80, 72), Stuff.STEEL)
WHEEL_RED = Paint((208, 62, 48))
ROPE = Paint((52, 50, 50))
EARTH = Paint((144, 128, 106), Stuff.EARTH)
DUST = Paint((100, 94, 88), Stuff.GRAVEL)
BLACK_DUST = Paint((64, 61, 61), Stuff.GRAVEL)
RAIL_HEAD = Paint((158, 152, 146))
WHEEL_IRON = Paint((52, 50, 54))
OXIDE_BAULK = Paint((176, 92, 74), Stuff.TIMBER)
GAUGE, HALF_SLEEPER = 1.435, 1.25


# Wheels.


def wheels(
    s: Scene, floor: float, high: float, radius: float, apart: float, stand: Paint, spokes: int = 8
) -> None:
    """The two winding wheels over a shaft, `apart` metres either side of its middle along v, their
    axles `high` up on trestles standing on the floor at `floor`."""
    for side in (-2 * apart, 0.0, 2 * apart):
        reach = 0.56 * radius
        s.box((-reach - 1.4, reach + 1.4), (side - 0.15, side + 0.15), (floor, floor + 0.3), stand)
        for u in (-reach, reach):
            s.bar((u, side, floor + 0.2), (0.0, side, high), 0.26, stand)
    for side in (-apart, apart):
        with s.placed(0.0, side, high):
            _wheel(s, radius, spokes)


def ropes(
    s: Scene, start: Flat, high: float, radius: float, apart: float, down: Flat, turn: float = 126.0
) -> None:
    """The ropes of two winding wheels (wheels): from the engine at `start`, (u, z), up over them,
    meeting their rims `turn` degrees round, and down the shaft to `down`, (u, z)."""
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for side in (-apart, apart):
        s.rope((start[0], side, start[1]), (radius * c, side, high + radius * n), 0.12, ROPE)
        s.rope((radius, side, high), (down[0], side, down[1]), 0.12, ROPE)


def _wheel(s: Scene, radius: float, spokes: int) -> None:
    """A winding wheel standing along u about its axle at the middle: a grooved rim of iron on thin
    round spokes, painted red."""
    steps, deep, half = 40, 0.15 * radius, 0.17
    ring = [(math.cos(math.tau * k / steps), math.sin(math.tau * k / steps)) for k in range(steps)]
    s.thing()
    for (c0, n0), (c1, n1) in zip(ring, [*ring[1:], ring[0]], strict=True):
        for r, way in ((radius, 1.0), (radius - deep, -1.0)):
            corners = [(r * c0, v, r * n0) for v in (-half, half)]
            corners += [(r * c1, v, r * n1) for v in (half, -half)]
            normal = (way * (c0 + c1), 0.0, way * (n0 + n1))
            s.face(corners, WHEEL_RED.toned(0.85), normal)
        for side in (-1.0, 1.0):
            corners = [(radius * c, side * half, radius * n) for c, n in ((c0, n0), (c1, n1))]
            corners += [
                ((radius - deep) * c, side * half, (radius - deep) * n)
                for c, n in ((c1, n1), (c0, n0))
            ]
            s.face(corners, WHEEL_RED, (0.0, side, 0.0))
    with s.thin():
        for k in range(spokes):
            at = math.tau * (k + 0.5) / spokes
            c, n, far = math.cos(at), math.sin(at), radius - deep / 2
            s.bar((0.2 * c, 0.0, 0.2 * n), (far * c, 0.0, far * n), 0.11, WHEEL_RED.toned(0.86))
    pipe(s, ((0.0, -0.42, 0.0), (0.0, 0.42, 0.0)), 0.26, BLACK, sides=12)


def truck_wheels(s: Scene, base: float, radius: float, gauge: float = GAUGE) -> None:
    """Two pairs of small cast wheels under a wagon, `base` apart along u."""
    for u in (-base / 2, base / 2):
        for side in (-1.0, 1.0):
            v = side * (gauge / 2 + 0.05)
            with s.placed(u, v, radius):
                _cast_wheel(s, radius)
        s.box((u - 0.05, u + 0.05), (-gauge / 2, gauge / 2), (radius - 0.05, radius + 0.05), IRON)


def _cast_wheel(s: Scene, radius: float) -> None:
    ring = [(math.cos(math.tau * k / 16), math.sin(math.tau * k / 16)) for k in range(16)]
    for side in (-1.0, 1.0):
        s.face([(radius * c, side * 0.06, radius * n) for c, n in ring], WHEEL_IRON, (0, side, 0))
        hub = [(0.36 * radius * c, side * 0.075, 0.36 * radius * n) for c, n in ring]
        s.face(hub, WHEEL_IRON.toned(1.9), (0, side, 0))
    for (c0, n0), (c1, n1) in zip(ring, [*ring[1:], ring[0]], strict=True):
        corners = [(radius * c0, v, radius * n0) for v in (-0.06, 0.06)]
        corners += [(radius * c1, v, radius * n1) for v in (0.06, -0.06)]
        s.face(corners, WHEEL_IRON.toned(1.5), (c0 + c1, 0.0, n0 + n1))


# Coal.


def heaped(
    s: Scene, u: Flat, v: Flat, low: float, high: float, paint: Paint = COAL, seed: int = 1
) -> None:
    """Coal heaped over `u` by `v` from `low` at its edges to about `high` in its middle, its
    lumps catching the light."""
    (u0, u1), (v0, v1) = u, v
    across = max(4, round((u1 - u0) / 0.42))
    deep = max(4, round((v1 - v0) / 0.42))
    us, vs = np.linspace(u0, u1, across + 1), np.linspace(v0, v1, deep + 1)
    grid_u, grid_v = np.meshgrid(us, vs, indexing="ij")
    a = np.abs(2 * (grid_u - u0) / (u1 - u0) - 1)
    b = np.abs(2 * (grid_v - v0) / (v1 - v0) - 1)
    dome = np.clip(1 - a**3.0, 0, 1) * np.clip(1 - b**2.4, 0, 1)
    lumps = noise(
        (grid_u * 2.3 + seed).ravel().astype(np.float32),
        (grid_v * 2.3).ravel().astype(np.float32),
        1.0,
        seed,
    ).reshape(grid_u.shape)
    z = low + (high - low) * dome * (0.72 + 0.56 * lumps)
    _lumpy(s, grid_u, grid_v, z, paint, seed)


def banked(
    s: Scene, u: Flat, v: Flat, high: float, paint: Paint = COAL, seed: int = 1, toe: float = 1.4
) -> None:
    """Coal lying against a wall along its far side, v[0], sloping down towards v[1] at its angle
    of rest and round at both ends."""
    (u0, u1), (v0, v1) = u, v
    across, deep = max(5, round((u1 - u0) / 0.5)), max(5, round((v1 - v0) / 0.5))
    us, vs = np.linspace(u0, u1, across + 1), np.linspace(v0, v1, deep + 1)
    grid_u, grid_v = np.meshgrid(us, vs, indexing="ij")
    edge = np.clip(np.minimum(grid_u - u0, u1 - grid_u) / toe, 0, 1)
    slope = np.clip((v1 - grid_v) / (v1 - v0), 0, 1)
    lumps = noise(
        (grid_u * 1.9 + seed).ravel().astype(np.float32),
        (grid_v * 1.9).ravel().astype(np.float32),
        1.0,
        seed,
    ).reshape(grid_u.shape)
    z = high * np.minimum(slope * 1.12, 1) * (0.35 + 0.65 * edge) * (0.84 + 0.32 * lumps)
    _lumpy(s, grid_u, grid_v, np.where(slope <= 0, 0.02, z), paint, seed)


def _lumpy(s: Scene, u: np.ndarray, v: np.ndarray, z: np.ndarray, paint: Paint, seed: int) -> None:
    """A rough surface over a grid, each of its facets a shade of its own."""
    rows, cols = u.shape
    for i in range(rows - 1):
        for j in range(cols - 1):
            corners = [
                (float(u[a, b]), float(v[a, b]), float(z[a, b]))
                for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            ]
            tone = 0.82 + 0.40 * (((i * 7 + j * 13 + seed * 5) % 11) / 10)
            for part in ((0, 1, 2), (0, 2, 3)):
                a, b, c = (corners[k] for k in part)
                du = [q - p for p, q in zip(a, b, strict=True)]
                dv = [q - p for p, q in zip(a, c, strict=True)]
                up = (
                    du[1] * dv[2] - du[2] * dv[1],
                    du[2] * dv[0] - du[0] * dv[2],
                    du[0] * dv[1] - du[1] * dv[0],
                )
                normal = up if up[2] > 0 else tuple(-x for x in up)
                s.face((a, b, c), paint.toned(tone), normal, (1.0, 0.0, 0.0))


# The railway.


# How far before its open end a siding begins to vanish under the dust it runs on through, and the
# colour of that dust.
BURIED = 4.2
BURYING = (96, 86, 76)


def _dusty(paint: Paint, share: float) -> Paint:
    """A paint with dust lying over `share` of it."""
    r, g, b = (
        round(own + (dust - own) * share) for own, dust in zip(paint.colour, BURYING, strict=True)
    )
    return Paint((r, g, b), paint.stuff, paint.wide, paint.high)


def siding(s: Scene, u: Flat, v: float) -> None:
    """A railway track along u: two rails on sleepers half sunk in the ground. Towards its open end,
    u[1], it vanishes under the dust of the yard, so that it seems to run on."""

    def buried(at: float) -> float:
        return min(1.0, max(0.0, (at - u[1] + BURIED) / BURIED))

    count = max(2, round((u[1] - u[0]) / 0.85))
    for k in range(count):
        at = u[0] + (u[1] - u[0]) * (k + 0.5) / count
        gone = buried(at)
        wood = _dusty(SLEEPER.toned(0.86 + 0.28 * (((k * 7) % 5) / 4)), gone)
        half, high = HALF_SLEEPER * (1 - 0.3 * gone), 0.08 * (1 - 0.8 * gone)
        with s.thin():
            s.box((at - 0.13, at + 0.13), (v - half, v + half), (0.0, high), wood)
    level = u[1] - BURIED
    spans = [
        (u[0], level),
        *((level + BURIED * k / 6, level + BURIED * (k + 1) / 6) for k in range(6)),
    ]
    with s.thin():
        for side in (-1.0, 1.0):
            rail = v + side * GAUGE / 2
            for a, b in spans:
                gone = buried((a + b) / 2)
                top = 0.23 - 0.16 * gone
                head = _dusty(RAIL_HEAD, gone)
                s.box((a, b), (rail - 0.06, rail + 0.06), (0.0, top), _dusty(RAIL, gone), head)


def rails_end(v: float, standing: bool, moved: Flat) -> float:
    """How far along u a siding `v` out from the middle of a colliery runs before it would leave the
    half of the hex the colliery stands on, moved there by `moved`."""
    _, reach = STANDING_ROOM if standing else LYING_ROOM
    return reach - SLANT * (abs(v + moved[1]) + HALF_SLEEPER) - moved[0]


def stop_block(s: Scene, u: float, v: float, way: float = 1.0) -> None:
    """The end of a siding: a baulk across the rails on two posts, propped from behind, `way` the
    side wagons come from, 1 for +u."""
    for side in (-0.62, 0.62):
        s.box((u - 0.16, u + 0.16), (v + side - 0.16, v + side + 0.16), (0.0, 1.25), SLEEPER)
        s.bar(
            (u - way * 1.3, v + side, 0.1), (u - way * 0.1, v + side, 1.0), 0.2, SLEEPER.toned(0.9)
        )
    s.box(
        (u - 0.14 + way * 0.26, u + 0.14 + way * 0.26), (v - 1.1, v + 1.1), (0.82, 1.2), OXIDE_BAULK
    )


def chaldron(s: Scene, load: float = 0.42, seed: int = 1, tone: float = 1.0) -> None:
    """A chaldron, the black hopper wagon coal went to the sea in: a body of planks narrowing to
    the door in its floor, strapped with iron, on four small wheels, heaped `load` metres over its
    rim, or empty."""
    truck_wheels(s, 1.5, 0.44)
    for side in (-0.52, 0.52):
        s.box((-1.72, 1.72), (side - 0.11, side + 0.11), (0.72, 0.98), WAGON_IRON.toned(1.5))
    for u in (-1.6, 1.6):
        s.box((u - 0.1, u + 0.1), (-0.95, 0.95), (0.70, 0.98), WAGON.toned(1.25))
    foot, head = ((0.78, 0.62), 0.92), ((1.52, 1.06), 2.02)
    body = WAGON.toned(tone)
    s.thing()
    (fu, fv), low = foot
    (hu, hv), high = head
    for side in (-1.0, 1.0):
        s.face(
            [(-fu, side * fv, low), (fu, side * fv, low), (hu, side * hv, high)]
            + [(-hu, side * hv, high)],
            body,
            (0.0, side * (high - low), -(hv - fv)),
        )
        s.face(
            [(side * fu, -fv, low), (side * fu, fv, low), (side * hu, hv, high)]
            + [(side * hu, -hv, high)],
            body.toned(0.9),
            (side * (high - low), 0.0, -(hu - fu)),
        )
        for at in (-0.62, 0.0, 0.62):
            a = (at * fu, side * (fv + 0.03), low)
            b = (at * hu, side * (hv + 0.03), high)
            s.bar(a, b, 0.09, WAGON_IRON.toned(1.9), 0.05)
    top = high + 0.20
    for side in (-1.0, 1.0):
        s.box((-hu, hu), (side * hv - 0.05, side * hv + 0.05), (high, top), body.toned(1.15))
        s.box((side * hu - 0.05, side * hu + 0.05), (-hv, hv), (high, top), body.toned(1.1))
        rim = (top, top + 0.06)
        s.box((-hu - 0.06, hu + 0.06), (side * hv - 0.08, side * hv + 0.08), rim, WAGON_RIM)
        s.box((side * hu - 0.08, side * hu + 0.08), (-hv - 0.06, hv + 0.06), rim, WAGON_RIM)
    if load > 0:
        heaped(s, (0.06 - hu, hu - 0.06), (0.06 - hv, hv - 0.06), top - 0.08, top + load, seed=seed)
    else:
        floor = [(-hu, -hv, high - 0.7), (hu, -hv, high - 0.7), (hu, hv, high - 0.7)]
        s.face([*floor, (-hu, hv, high - 0.7)], WAGON.toned(0.5), (0, 0, 1))


OPEN_WAGONS = (
    Paint((132, 74, 56), Stuff.PLANKS, 0.23),
    Paint((112, 106, 100), Stuff.PLANKS, 0.23),
    Paint((118, 68, 54), Stuff.PLANKS, 0.23),
)


# How far from its middle a wagon's frame reaches along u, and how high over the ground its floor is.
WAGON_HALF, WAGON_FLOOR = 3.0, 1.12


def wagon_frame(s: Scene) -> None:
    """What a wagon on four wheels stands on: its wheels, the black frame over them and the buffers
    at its ends."""
    truck_wheels(s, 3.1, 0.5)
    for side in (-0.95, 0.95):
        s.box(
            (-WAGON_HALF, WAGON_HALF),
            (side - 0.09, side + 0.09),
            (0.82, WAGON_FLOOR),
            WAGON_IRON.toned(1.3),
        )
    for way in (-1.0, 1.0):
        end = way * WAGON_HALF
        s.box((end - 0.08, end + 0.08), (-1.2, 1.2), (0.80, WAGON_FLOOR), WAGON_IRON)
        for side in (-0.88, 0.88):
            buffer = ((end, side, 0.98), (end + way * 0.42, side, 0.98))
            pipe(s, buffer, 0.09, BLACK, sides=8)
            face = [(end + way * 0.43, side + 0.2 * c, 0.98 + 0.2 * n) for c, n in _disc(12)]
            s.face(face, WAGON_IRON.toned(1.7), (way, 0, 0))


def open_wagon(s: Scene, load: float = 0.5, look: int = 0) -> None:
    """An open wagon for coal, its sides of planks between posts of iron on a black frame, heaped
    `load` metres over its rim, with buffers at its ends."""
    half_u, half_v, floor, high = WAGON_HALF, 1.25, WAGON_FLOOR, 2.32
    body = OPEN_WAGONS[look % len(OPEN_WAGONS)]
    wagon_frame(s)
    s.thing()
    s.box((-half_u, half_u), (-half_v, half_v), (floor, high), body, WAGON.toned(0.6))
    posts = [-half_u + 0.06, -1.55, -0.55, 0.55, 1.55, half_u - 0.06]
    for side in (-1.0, 1.0):
        v = side * (half_v + 0.03)
        for u in posts:
            s.box(
                (u - 0.06, u + 0.06), (v - 0.04, v + 0.04), (floor - 0.1, high + 0.02), WAGON_IRON
            )
        rim = (high, high + 0.07)
        s.box(
            (-half_u - 0.03, half_u + 0.03),
            (side * half_v - 0.06, side * half_v + 0.06),
            rim,
            WAGON_RIM,
        )
        s.box((side * half_u - 0.06, side * half_u + 0.06), (-half_v, half_v), rim, WAGON_RIM)
    if load > 0:
        inner = (0.08 - half_u, half_u - 0.08), (0.08 - half_v, half_v - 0.08)
        heaped(s, *inner, high - 0.06, high + load, seed=5 + look)


def _disc(sides: int) -> list[Flat]:
    return [(math.cos(math.tau * k / sides), math.sin(math.tau * k / sides)) for k in range(sides)]


def tub(s: Scene, load: bool = True, seed: int = 1) -> None:
    """A pit tub: a box of planks bound with iron on four small wheels, as coal came up the shaft
    in."""
    truck_wheels(s, 0.62, 0.17, 0.62)
    s.thing()
    half_u, half_v, low, high = 0.66, 0.44, 0.28, 0.98
    s.box((-half_u, half_u), (-half_v, half_v), (low, high), TUB_WOOD, WAGON.toned(0.6))
    for u in (-half_u + 0.06, half_u - 0.06):
        s.box((u - 0.06, u + 0.06), (-half_v - 0.03, half_v + 0.03), (low, high), WAGON_IRON)
    for side in (-1.0, 1.0):
        v = side * half_v
        s.box((-half_u, half_u), (v - 0.04, v + 0.04), (high - 0.08, high), WAGON_IRON.toned(1.6))
    if load:
        heaped(s, (-half_u, half_u), (-half_v, half_v), high - 0.04, high + 0.34, seed=seed)


# Timber work.


def legs(
    s: Scene,
    us: Sequence[float],
    vs: Sequence[float],
    high: float,
    paint: Paint,
    thick: float = 0.34,
    braced: bool = True,
) -> None:
    """The timber legs a floor `high` up stands on, at every one of `us` along every one of `vs`,
    under beams both ways, braced to the beams by short struts along u."""
    for v in vs:
        s.box((us[0] - 0.3, us[-1] + 0.3), (v - 0.17, v + 0.17), (high - 0.34, high), paint)
        for k, u in enumerate(us):
            half = thick / 2
            s.box((u - half, u + half), (v - half, v + half), (0.0, high - 0.34), paint)
            s.box(
                (u - half - 0.1, u + half + 0.1), (v - half - 0.1, v + half + 0.1), (0, 0.22), STONE
            )
            if not braced:
                continue
            for way in (-1, 1):
                if 0 <= k + way < len(us):
                    reach = min(1.15, abs(us[k + way] - u) * 0.42)
                    s.bar(
                        (u, v, high - 0.34 - reach),
                        (u + way * reach, v, high - 0.34),
                        0.17,
                        paint.toned(0.92),
                    )
    for u in us:
        s.box((u - 0.15, u + 0.15), (vs[0], vs[-1]), (high - 0.62, high - 0.34), paint.toned(0.85))


STONE = Paint((168, 156, 134), Stuff.ASHLAR)


def stair(
    s: Scene, top: Vec, foot: Vec, wide: float, tread: Paint, rail: Paint, steps: int
) -> None:
    """A timber stair along u from `top` down to `foot`, each the middle of its width, with a
    handrail either side."""
    (u0, v0, z0), (u1, v1, z1) = top, foot
    for side in (-1.0, 1.0):
        off = side * wide / 2
        s.bar((u0, v0 + off, z0 - 0.14), (u1, v1 + off, z1 + 0.02), 0.09, rail, 0.34)
    for k in range(steps):
        t = (k + 0.5) / steps
        u, v, z = (a + (b - a) * t for a, b in ((u0, u1), (v0, v1), (z0, z1)))
        s.box((u - 0.17, u + 0.17), (v - wide / 2, v + wide / 2), (z - 0.06, z + 0.02), tread)
    with s.thin():
        for side in (-1.0, 1.0):
            off = side * wide / 2
            for up in (0.55, 1.05):
                s.bar((u0, v0 + off, z0 + up), (u1, v1 + off, z1 + up), 0.08, rail)
            for k in range(5):
                t = k / 4
                u, v, z = (a + (b - a) * t for a, b in ((u0, u1), (v0 + off, v1 + off), (z0, z1)))
                s.bar((u, v, z), (u, v, z + 1.05), 0.09, rail)


def railing(s: Scene, spots: Sequence[Flat], z: float, paint: Paint, every: float = 1.5) -> None:
    """A timber handrail round a floor, `z` up, through `spots`."""
    with s.thin():
        for a, b in itertools.pairwise(spots):
            for up in (0.55, 1.05):
                s.bar((*a, z + up), (*b, z + up), 0.08, paint)
            count = max(1, round(math.dist(a, b) / every))
            for k in range(count + 1):
                u, v = (p + (q - p) * k / count for p, q in zip(a, b, strict=True))
                s.bar((u, v, z), (u, v, z + 1.05), 0.09, paint)


def spout(s: Scene, at: float, v: Flat, z: Flat, wide: float, paint: Paint) -> None:
    """An iron chute coal runs down into a wagon, its middle `at` along u, from `v[0]`, `z[0]`
    up to its lip at `v[1]`, `z[1]`."""
    half = wide / 2
    (v0, v1), (z0, z1) = v, z
    floor = [(at - half, v0, z0), (at + half, v0, z0), (at + half * 0.8, v1, z1)]
    s.face([*floor, (at - half * 0.8, v1, z1)], COAL.toned(1.1), (0.0, z0 - z1, v1 - v0))
    for side in (-1.0, 1.0):
        a, b = at + side * half, at + side * half * 0.8
        s.face(
            [(a, v0, z0 - 0.06), (b, v1, z1 - 0.06), (b, v1, z1 + 0.3), (a, v0, z0 + 0.3)], paint
        )
    s.face(
        [(at - half * 0.8, v1, z1 - 0.08), (at + half * 0.8, v1, z1 - 0.08)]
        + [(at + half * 0.8, v1, z1 + 0.05), (at - half * 0.8, v1, z1 + 0.05)],
        paint.toned(1.3),
        (0, 1, 0),
    )


# Boilers.

SETTING = Paint((158, 88, 66), Stuff.BRICK)
SOOT = Paint((34, 30, 30))
GLOW = Paint((226, 96, 30))
EMBER = Paint((252, 176, 74))


def boiler(s: Scene, long: float, radius: float = 1.0) -> None:
    """An egg-ended boiler along v in a setting of brick, its fire at the end towards the viewer,
    with a steam dome and a safety valve."""
    half, wide, bed = long / 2, radius + 0.42, 1.25
    s.box((-wide, wide), (-half, half), (0.0, bed + 0.35), SETTING)
    s.box((-wide - 0.08, wide + 0.08), (-half - 0.08, half + 0.08), (bed + 0.35, bed + 0.5), STONE)
    front = Wall(s, (-wide, half), (wide, half))
    for grow, paint, out in ((0.16, WAGON_IRON.toned(1.5), 0.04), (0.0, SOOT, 0.08)):
        front.patch((wide - 0.5 - grow, wide + 0.5 + grow), (0.35 - grow, 1.1 + grow), paint, out)
    front.patch((wide - 0.42, wide + 0.42), (0.40, 0.82), GLOW, 0.1)
    front.patch((wide - 0.25, wide + 0.25), (0.42, 0.64), EMBER, 0.12)
    middle = bed + 0.35 + radius * 0.55
    pipe(
        s, [(0, -half + 0.5, middle), (0, half - 0.5, middle)], radius, BLACK, sides=26, ends=False
    )
    for way in (-1.0, 1.0):
        rings = [(0.0, 1.0), (0.22, 0.93), (0.40, 0.76), (0.52, 0.48), (0.58, 0.0)]
        for (o0, r0), (o1, r1) in itertools.pairwise(rings):
            for k in range(20):
                t0, t1 = math.tau * k / 20, math.tau * (k + 1) / 20
                corners = [
                    (
                        radius * r * math.cos(t),
                        way * (half - 0.5 + o),
                        middle + radius * r * math.sin(t),
                    )
                    for t, r, o in ((t0, r0, o0), (t1, r0, o0), (t1, r1, o1), (t0, r1, o1))
                ]
                corners = corners if r1 > 0 else corners[:3]
                t = (t0 + t1) / 2
                normal = (math.cos(t) * (o1 - o0), way * (r0 - r1), math.sin(t) * (o1 - o0))
                s.face(corners, BLACK.paint.toned(1.15), normal)
    for at in (-half * 0.45, half * 0.15, half * 0.6):
        pipe(
            s,
            [(0, at - 0.05, middle), (0, at + 0.05, middle)],
            radius + 0.05,
            BLACK.toned(1.3),
            sides=26,
        )
    turned(
        s,
        [(middle + radius * 0.9, 0.34), (middle + radius + 0.5, 0.34)],
        BLACK,
        (0, -0.4),
        12,
        IRON,
    )


# The men.

PITMEN = (
    Man(coat=(66, 64, 66), trousers=(58, 54, 54), hat="cap"),
    Man(coat=(110, 92, 70), trousers=(62, 60, 64), hat="cap"),
    Man(coat=(58, 68, 82), trousers=(66, 60, 54), hat="cap"),
)


def pitmen(s: Scene, spots: Sequence[tuple[float, float, float, str]]) -> None:
    """Men about the yard: where each stands, (u, v), which way he faces, in degrees from u, and the
    tool over his shoulder, if any."""
    for k, (u, v, turn, held) in enumerate(spots):
        with s.placed(u, v, 0.0, turn):
            hands = man(s, PITMEN[k % len(PITMEN)])
            if held:
                tool(s, hands["right"], held)
