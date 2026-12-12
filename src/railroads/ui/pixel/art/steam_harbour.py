"""What stands and floats in a big port (railroads.ui.pixel.art.ports), a harbour of the age of
steam built in metres as lit models (railroads.ui.pixel.art.lit_scene) after real ones: warehouses
of brick with hoists up their fronts like those of Hamburg, slewing cranes on portals over the
railway, a steam coaster, a lighter and a tug, a dock office with a clock and a time ball, a
harbour light, wagons, coal in bays and cargo under tarpaulins.

Each builds round its own middle on the ground, its length along u, and is set down by
Scene.placed. Ships float with their waterline at z = 0."""

import itertools
import math
import random
from collections.abc import Callable, Sequence

from railroads.ui.pixel.art.harbour import (
    DARK_OAK,
    DECK,
    GOLD,
    IRON,
    LAMPLIGHT,
    OAK,
    SACKING,
    TARPAULIN,
    TARRED,
    TARRED_ROPE,
    WIRE,
    Hull,
    Wall,
    ball,
    blue_peter,
    mast,
    walls_of,
)
from railroads.ui.pixel.art.lit_scene import Paint, Scene, Stuff

BRICK = Paint((166, 80, 60), Stuff.BRICK)
DARK_BRICK = Paint((128, 62, 50), Stuff.BRICK)
BANDS = Paint((206, 188, 152), Stuff.ASHLAR)
GRANITE = Paint((146, 142, 134), Stuff.ASHLAR)
VERDIGRIS = Paint((112, 162, 142), Stuff.COPPER)
SLATE = Paint((92, 98, 110), Stuff.SLATES)
LOADING_DOORS = Paint((58, 92, 92), Stuff.BOARDS, 0.22)
ARCHED = Paint((214, 210, 198), Stuff.WINDOW, 2, 3)
CRANE_STEEL = Paint((108, 130, 138), Stuff.STEEL)
CRANE_DARK = Paint((72, 88, 96), Stuff.STEEL)
CABIN = Paint((238, 228, 200), Stuff.BOARDS, 0.3)
RUST_RED = Paint((146, 58, 44), Stuff.HULL)
BLACK_HULL = Paint((48, 48, 52), Stuff.HULL)
BUFF = Paint((216, 178, 112))
WHITE = Paint((236, 232, 222), Stuff.STEEL)
TEAK = Paint((158, 100, 58), Stuff.BOARDS, 0.2)
COAL = Paint((52, 52, 56), Stuff.COAL)
RAIL = Paint((176, 172, 166))
GROOVE = Paint((66, 60, 54))


# Tracks and wagons.


def rails(s: Scene, long: float, gauge: float = 1.5) -> None:
    """A track set in the paving along u, its rails worn bright beside their grooves."""
    with s.lying(), s.shadeless():
        for side in (-gauge / 2, gauge / 2):
            for v0, v1, paint, z in (
                (side - 0.17, side + 0.17, GROOVE, 0.012),
                (side - 0.07, side + 0.07, RAIL, 0.02),
            ):
                s.face(
                    [(-long / 2, v0, z), (long / 2, v0, z), (long / 2, v1, z), (-long / 2, v1, z)],
                    paint,
                    (0, 0, 1),
                )


def buffer_stop(s: Scene) -> None:
    """A stop of old rails and a red beam at the end of a track, facing along u."""
    for side in (-0.75, 0.75):
        s.bar((0.0, side, 0.0), (0.0, side, 1.15), 0.16, IRON)
        s.bar((-1.4, side, 0.0), (0.0, side, 1.05), 0.14, IRON)
    s.box((0.0, 0.3), (-1.2, 1.2), (0.8, 1.2), Paint((178, 56, 44), Stuff.TIMBER))


def wagon(s: Scene, kind: str, load: Callable[[Scene], None] | None = None) -> None:
    """A four-wheeled wagon: an "open" one of planks with `load` in it, a "van" or a "flat"."""
    half, wide = 3.3, 1.22
    s.box((-half, half), (-wide + 0.1, wide - 0.1), (0.82, 1.06), Paint((58, 52, 48), Stuff.STEEL))
    for u in (-1.85, 1.85):
        for side in (-0.82, 0.82):
            with s.placed(u, side, 0.5):
                _wheel(s, 0.48)
            s.box(
                (u - 0.32, u + 0.32), (side * 1.16 - 0.06, side * 1.16 + 0.06), (0.44, 0.86), IRON
            )
    for end in (-half, half):
        for side in (-0.86, 0.86):
            way = 0.5 if end > 0 else -0.5
            s.bar((end, side, 0.95), (end + way, side, 0.95), 0.2, IRON)
            s.bar((end + way * 0.9, side, 0.95), (end + way, side, 0.95), 0.4, IRON)
    if kind == "van":
        body = Paint((150, 76, 56), Stuff.BOARDS, 0.26)
        s.box((-half, half), (-wide, wide), (1.06, 3.15), body)
        for side in (-1.0, 1.0):
            for at in (-half, -1.15, 1.15, half):
                s.box(
                    (at - 0.07, at + 0.07),
                    (side * wide - 0.05, side * wide + 0.05),
                    (1.06, 3.15),
                    DARK_OAK,
                )
            s.face(
                [
                    (-1.05, side * (wide + 0.04), 1.15),
                    (1.05, side * (wide + 0.04), 1.15),
                    (1.05, side * (wide + 0.04), 3.0),
                    (-1.05, side * (wide + 0.04), 3.0),
                ],
                body.toned(0.82),
                (0, side, 0),
            )
        _arched_roof(
            s,
            (-half - 0.12, half + 0.12),
            wide + 0.1,
            (3.15, 3.6),
            Paint((112, 110, 108), Stuff.CANVAS),
        )
        return
    if kind == "open":
        planks = Paint((122, 92, 68), Stuff.PLANKS, 0.28)
        for side in (-1.0, 1.0):
            s.box((-half, half), (side * wide - 0.06, side * wide + 0.06), (1.06, 2.15), planks)
            for at in (-half + 0.1, -0.7, 0.7, half - 0.1):
                s.box(
                    (at - 0.06, at + 0.06),
                    (side * (wide + 0.08) - 0.03, side * (wide + 0.08) + 0.03),
                    (0.95, 2.2),
                    IRON,
                )
        for end in (-half, half):
            s.box((end - 0.06, end + 0.06), (-wide, wide), (1.06, 2.15), planks)
        s.face(
            [(-half, -wide, 1.3), (half, -wide, 1.3), (half, wide, 1.3), (-half, wide, 1.3)],
            Paint((84, 66, 52)),
            (0, 0, 1),
        )
    if load is not None:
        with s.placed(0.0, 0.0, 1.06):
            load(s)


def _wheel(s: Scene, radius: float) -> None:
    ring = [(math.cos(2 * math.pi * k / 14), math.sin(2 * math.pi * k / 14)) for k in range(14)]
    for side in (-0.07, 0.07):
        s.face([(radius * c, side, radius * z) for c, z in ring], IRON.toned(1.2), (0, side, 0))
    for (c0, z0), (c1, z1) in itertools.pairwise([*ring, ring[0]]):
        s.face(
            [
                (radius * c0, -0.07, radius * z0),
                (radius * c1, -0.07, radius * z1),
                (radius * c1, 0.07, radius * z1),
                (radius * c0, 0.07, radius * z0),
            ],
            IRON,
            (c0 + c1, 0, z0 + z1),
        )


def _arched_roof(
    s: Scene, u: tuple[float, float], half: float, z: tuple[float, float], paint: Paint
) -> None:
    """A low arched roof along `u`."""
    steps = 8
    arc = [
        (
            -half * math.cos(math.pi * k / steps),
            z[0] + (z[1] - z[0]) * math.sin(math.pi * k / steps),
        )
        for k in range(steps + 1)
    ]
    for (v0, z0), (v1, z1) in itertools.pairwise(arc):
        s.face(
            [(u[0], v0, z0), (u[1], v0, z0), (u[1], v1, z1), (u[0], v1, z1)],
            paint,
            ((0, z0 - z1, v1 - v0)),
        )
    for end, way in ((u[0], -1.0), (u[1], 1.0)):
        s.face([(end, v, h) for v, h in arc], paint.toned(0.75), (way, 0, 0))


def coal_load(s: Scene) -> None:
    """Coal heaped in an open wagon."""
    heap(s, 3.1, 1.1, 0.9, 0.7, COAL, 5)


def heap(
    s: Scene, half_u: float, half_v: float, low: float, high: float, paint: Paint, seed: int
) -> None:
    """A heap of something loose within walls, `low` up at its edges and `high` more at its crest,
    uneven."""
    rng = random.Random(seed)
    nu, nv = max(4, round(half_u * 1.6)), max(3, round(half_v * 2.2))
    top = [
        [
            (
                -half_u + 2 * half_u * i / nu,
                -half_v + 2 * half_v * j / nv,
                low
                + high
                * min(1.0, 2.4 * min(i, nu - i) / nu)
                * math.sin(math.pi * j / nv) ** 0.8
                * rng.uniform(0.78, 1.12),
            )
            for j in range(nv + 1)
        ]
        for i in range(nu + 1)
    ]
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]
            for corners in ((a, b, c), (a, c, d)):
                p = [corners[1][k] - corners[0][k] for k in range(3)]
                q = [corners[2][k] - corners[0][k] for k in range(3)]
                n = (
                    p[1] * q[2] - p[2] * q[1],
                    p[2] * q[0] - p[0] * q[2],
                    p[0] * q[1] - p[1] * q[0],
                )
                if n[2] < 0:
                    n = (-n[0], -n[1], -n[2])
                s.face(corners, paint, n)


def coal_bay(s: Scene, long: float = 7.0, deep: float = 5.0, paint: Paint = COAL) -> None:
    """A bay of old sleepers on end holding coal, open along +v."""
    hu, hv = long / 2, deep / 2
    wood = Paint((104, 82, 62), Stuff.BOARDS, 0.28)
    s.box((-hu - 0.2, hu + 0.2), (-hv - 0.2, -hv), (0.0, 2.3), wood)
    for side in (-1.0, 1.0):
        s.box(tuple(sorted((side * hu, side * (hu + 0.2)))), (-hv, hv), (0.0, 2.0), wood)  # type: ignore[arg-type]
    rng = random.Random(int(long * 10))
    nu, nv = 9, 7
    top = []
    for i in range(nu + 1):
        row = []
        for j in range(nv + 1):
            t = j / nv
            high = 1.95 * (1 - t) ** 0.8 * (1 - 0.28 * abs(2 * i / nu - 1) ** 3)
            row.append(
                (
                    -hu + long * i / nu,
                    -hv + (deep + 0.6) * t,
                    max(0.0, high * rng.uniform(0.84, 1.1)) if j < nv else 0.0,
                )
            )
        top.append(row)
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]
            for corners in ((a, b, c), (a, c, d)):
                p = [corners[1][k] - corners[0][k] for k in range(3)]
                q = [corners[2][k] - corners[0][k] for k in range(3)]
                n = (
                    p[1] * q[2] - p[2] * q[1],
                    p[2] * q[0] - p[0] * q[2],
                    p[0] * q[1] - p[1] * q[0],
                )
                if n[2] < 0:
                    n = (-n[0], -n[1], -n[2])
                s.face(corners, paint, n)


# Cargo.


def bales(s: Scene, across: int, deep: int, tiers: int, seed: int = 2) -> None:
    """Pressed bales of cotton in sacking, bound with iron bands."""
    rng = random.Random(seed)
    for tier in range(tiers):
        for i in range(across - tier // 2):
            for j in range(deep):
                u, v = (i - (across - tier // 2 - 1) / 2) * 1.36, (j - (deep - 1) / 2) * 0.86
                with s.placed(u + rng.uniform(-0.04, 0.04), v, tier * 0.78, rng.uniform(-3, 3)):
                    paint = Paint((214, 202, 172), Stuff.CANVAS).toned(rng.uniform(0.86, 1.05))
                    s.box((-0.62, 0.62), (-0.39, 0.39), (0.0, 0.74), paint)
                    for at in (-0.3, 0.0, 0.3):
                        s.box((at - 0.03, at + 0.03), (-0.4, 0.4), (0.0, 0.75), SACKING.toned(0.6))


def covered(s: Scene, long: float, wide: float, high: float, paint: Paint = TARPAULIN) -> None:
    """Cargo stacked under a lashed tarpaulin."""
    hu, hv = long / 2, wide / 2
    top = [
        (-hu + 0.35, -hv + 0.3),
        (hu - 0.35, -hv + 0.3),
        (hu - 0.35, hv - 0.3),
        (-hu + 0.35, hv - 0.3),
    ]
    low = [(-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv)]
    s.face([(u, v, high) for u, v in top], paint, (0, 0, 1))
    for k, way in enumerate(((0, -1, 0.3), (1, 0, 0.3), (0, 1, 0.3), (-1, 0, 0.3))):
        n = (k + 1) % 4
        s.face([(*low[k], 0.0), (*low[n], 0.0), (*top[n], high), (*top[k], high)], paint, way)
    for at in (-0.5, 0.0, 0.5):
        u = at * long * 0.8
        s.rope((u, -hv - 0.02, 0.1), (u, -hv + 0.28, high + 0.03), 0.06, SACKING)
        s.rope((u, -hv + 0.28, high + 0.03), (u, hv - 0.28, high + 0.03), 0.06, SACKING)
        s.rope((u, hv - 0.28, high + 0.03), (u, hv + 0.02, 0.1), 0.06, SACKING)


# Buildings.


def brick_warehouse(s: Scene, long: float = 27.0, deep: float = 12.0, floors: int = 5) -> None:
    """A warehouse of brick like those of Hamburg's old free port, its ridge along u: `floors` of
    arched windows between bands of pale stone, and up each long side bays of loading doors that
    rise over the eaves into stepped gables, each with its hoist under a hood, under a steep roof
    of green copper."""
    hu, hv, storey = long / 2, deep / 2, 2.95
    base, eaves = 1.0, 1.0 + floors * storey + 0.35
    ridge = eaves + 5.2
    s.box((-hu - 0.15, hu + 0.15), (-hv - 0.15, hv + 0.15), (0.0, base), GRANITE)
    s.box((-hu, hu), (-hv, hv), (base, eaves), BRICK)
    bays = max(1, round(long / 13.0))
    for number, wall in enumerate(walls_of(s, hu, hv)):
        length, long_side = wall.long, number % 2 == 0
        for floor in range(1, floors + 1):
            z = base + floor * storey
            if floor in (1, floors):
                wall.block((0.0, length), (z - 0.14, z + 0.12), 0.1, BANDS)
        wall.block((-0.12, length + 0.12), (eaves - 0.5, eaves - 0.02), 0.24, DARK_BRICK)
        _corbels(wall, length, eaves - 0.9, 0.4)
        for at in (0.0, length):
            a, b = max(0.0, at - 0.55), min(length, at + 0.55)
            wall.block((a, b), (base, eaves - 0.5), 0.14, BRICK)
        if long_side:
            middles = [length * (k + 0.5) / bays for k in range(bays)]
            for k in range(round(length / 1.95)):
                at = length * (k + 0.5) / round(length / 1.95)
                if (
                    min(abs(at - middle) for middle in middles) < 2.6
                    or at < 1.0
                    or at > length - 1.0
                ):
                    continue
                for floor in range(floors):
                    _arched_window(wall, at, base + floor * storey + 0.75, 1.05, 1.55)
            for middle in middles:
                _hoist_bay(s, wall, middle, base, eaves, storey, floors)
        else:
            for at in (length * 0.12, length * 0.27, length * 0.73, length * 0.88):
                for floor in range(floors):
                    _arched_window(wall, at, base + floor * storey + 0.75, 1.05, 1.55)
            _end_doors(wall, length / 2, base, eaves, storey, floors)
    s.thing()
    s.gable((-hu + 0.4, hu - 0.4), (-hv, hv), (eaves, ridge), VERDIGRIS, BRICK, 0.3, 0.0)
    for end, way in ((-hu, -1.0), (hu, 1.0)):
        _stepped_gable(s, end, way, hv, eaves, ridge)
    for at in (-hu * 0.45, hu * 0.45):
        s.lathe(
            [(ridge - 0.3, 0.42), (ridge + 1.0, 0.36), (ridge + 1.15, 0.62), (ridge + 1.5, 0.1)],
            VERDIGRIS,
            at=(at, 0.0),
            sides=10,
        )


def _end_doors(
    wall: Wall, middle: float, base: float, eaves: float, storey: float, floors: int
) -> None:
    """The loading doors up the end of a warehouse, a pair to each floor in a frame of pale stone,
    under a beam with its hoist."""
    for floor in range(floors):
        z = base + floor * storey + 0.12
        wall.patch((middle - 1.15, middle + 1.15), (z - 0.12, z + 2.4), BANDS, 0.05)
        wall.patch((middle - 0.95, middle + 0.95), (z, z + 2.2), LOADING_DOORS, 0.08)
        wall.patch((middle - 0.04, middle + 0.04), (z, z + 2.2), IRON, 0.1)
        for a, b in ((middle - 0.88, middle - 0.12), (middle + 0.12, middle + 0.88)):
            panes = Paint((206, 202, 190), Stuff.WINDOW, 2, 1)
            wall.patch((a, b), (z + 1.4, z + 2.0), panes, 0.1)
        if floor:
            wall.block((middle - 1.1, middle + 1.1), (z - 0.16, z), 0.5, IRON)
    top = eaves + 0.7
    wall.block((middle - 0.16, middle + 0.16), (top, top + 0.34), 1.5, DARK_OAK)
    wall.s.rope(wall.spot(middle, top, 1.35), wall.spot(middle, 6.3, 1.35), 0.07, WIRE)
    at = wall.spot(middle, 0.0, 1.35)
    with wall.s.placed(at[0], at[1], 5.2):
        bales(wall.s, 1, 2, 1)


def _corbels(wall: Wall, length: float, z: float, high: float) -> None:
    """The row of little brick corbels a cornice rests on."""
    count = round(length / 0.7)
    for k in range(count):
        at = length * (k + 0.5) / count
        wall.patch((at - 0.17, at + 0.17), (z, z + high), DARK_BRICK.toned(0.8), 0.08)


def _arched_window(wall: Wall, middle: float, low: float, wide: float, high: float) -> None:
    """A window under a segmental arch of darker brick, on a sill of pale stone."""
    half = wide / 2
    rise = 0.26

    def arch(grow: float, foot: float, out: float, paint: Paint) -> None:
        h = half + grow
        points = [wall.spot(middle - h, low - foot, out), wall.spot(middle + h, low - foot, out)]
        for k in range(7):
            t = math.pi * k / 6
            points.append(
                wall.spot(
                    middle + h * math.cos(t), low + high - rise + (rise + grow) * math.sin(t), out
                )
            )
        wall.s.face(points, paint, (*wall.out, 0.0))

    arch(0.15, -high * 0.55, 0.035, DARK_BRICK)
    arch(0.0, 0.0, 0.05, ARCHED)
    wall.block((middle - half - 0.1, middle + half + 0.1), (low - 0.13, low), 0.14, BANDS)


def _hoist_bay(
    s: Scene, wall: Wall, middle: float, base: float, eaves: float, storey: float, floors: int
) -> None:
    """A bay of loading doors standing out of a warehouse's wall, a pair to each floor in a tall
    recess, up into a stepped gable with a hoist under a hood and its rope down to a load."""
    half, out = 1.95, 0.55
    s.thing()
    wall.block((middle - half, middle + half), (0.0, eaves + 1.7), out, BRICK)
    for grow, low, high in ((-0.55, eaves + 1.7, eaves + 2.7), (-1.15, eaves + 2.7, eaves + 3.5)):
        wall.block((middle - half - grow, middle + half + grow), (low, high), out, BRICK)
        wall.block(
            (middle - half - grow - 0.06, middle + half + grow + 0.06),
            (high, high + 0.16),
            out + 0.08,
            BANDS,
        )
    for side in (-1.0, 1.0):
        edge = middle + side * (half - 0.28)
        wall.block((edge - 0.34, edge + 0.34), (eaves + 1.7, eaves + 1.86), out + 0.08, BANDS)
    # The bay runs back under the roof, so it stands on no thin screen.
    recess = out + 0.02
    top = eaves + 0.9
    points = [wall.spot(middle - 1.28, base, recess), wall.spot(middle + 1.28, base, recess)]
    for k in range(9):
        t = math.pi * k / 8
        points.append(
            wall.spot(middle + 1.28 * math.cos(t), top - 1.2 + 1.28 * math.sin(t), recess)
        )
    s.face(points, DARK_BRICK.toned(0.72), (*wall.out, 0.0))
    for floor in range(floors):
        z = base + floor * storey + 0.12
        wall.patch((middle - 1.08, middle + 1.08), (z, z + 2.15), LOADING_DOORS, recess + 0.03)
        wall.patch((middle - 0.04, middle + 0.04), (z, z + 2.15), IRON, recess + 0.05)
        wall.patch(
            (middle - 1.0, middle - 0.12),
            (z + 1.35, z + 1.95),
            Paint((206, 202, 190), Stuff.WINDOW, 2, 1),
            recess + 0.05,
        )
        wall.patch(
            (middle + 0.12, middle + 1.0),
            (z + 1.35, z + 1.95),
            Paint((206, 202, 190), Stuff.WINDOW, 2, 1),
            recess + 0.05,
        )
        if floor:
            wall.block((middle - 1.2, middle + 1.2), (z - 0.16, z), recess + 0.42, IRON)
    hood = eaves + 2.0
    wall.block((middle - 0.5, middle + 0.5), (hood, hood + 0.75), out + 1.35, VERDIGRIS)
    wall.block(
        (middle - 0.62, middle + 0.62), (hood + 0.75, hood + 0.9), out + 1.5, VERDIGRIS.toned(0.85)
    )
    at = wall.spot(middle, hood, out + 1.1)
    with_load = round(middle) % 2 == 0
    low = 4.2 if with_load else 9.4
    s.rope(at, (at[0], at[1], low), 0.07, WIRE)
    with s.placed(at[0], at[1], low - 1.1):
        bales(s, 1, 2, 1)


def _stepped_gable(
    s: Scene, end: float, way: float, half: float, eaves: float, ridge: float
) -> None:
    """The gable at the end of a roof, its brick rising past the roof in steps with pale
    copings."""
    steps = 4
    thick = 0.5
    a, b = sorted((end, end + way * 0.16 - way * thick))
    s.thing()
    for k in range(steps):
        wide = half * (1 - k / steps) + 0.18
        low = eaves - 0.3 + (ridge - eaves) * k / steps
        high = eaves + (ridge - eaves) * (k + 1) / steps + 0.35
        s.box((a, b), (-wide, wide), (low, high), BRICK)
        s.box((a - 0.06, b + 0.06), (-wide - 0.06, wide + 0.06), (high, high + 0.15), BANDS)
    at = end + way * 0.2
    for z, rows in ((eaves + 0.5, (-1.5, 1.5)), (eaves + 2.4, (0.0,))):
        for middle in rows:
            points = [(at, middle - 0.5, z), (at, middle + 0.5, z)]
            for k in range(7):
                t = math.pi * k / 6
                points.append((at, middle + 0.5 * math.cos(t), z + 0.9 + 0.5 * math.sin(t)))
            s.face(points, ARCHED, (way, 0, 0))


def dock_office(s: Scene) -> None:
    """The dock office: two floors of brick with quoins of pale stone under a hipped roof of
    slate, and at its corner a tower with a clock on each face, a green copper spire and the time
    ball ships set their chronometers by. Its front faces +v."""
    hu, hv, eaves = 5.4, 4.2, 7.0
    s.box((-hu - 0.1, hu + 0.1), (-hv - 0.1, hv + 0.1), (0.0, 0.8), GRANITE)
    s.box((-hu, hu), (-hv, hv), (0.8, eaves), BRICK)
    for number, wall in enumerate(walls_of(s, hu, hv)):
        length = wall.long
        wall.block((0.0, length), (3.75, 4.0), 0.1, BANDS)
        wall.block((-0.1, length + 0.1), (eaves - 0.4, eaves), 0.22, BANDS)
        for at in (0.0, length):
            for k in range(8):
                wide = 0.62 if k % 2 else 0.42
                a, b = (0.0, wide) if at == 0.0 else (length - wide, length)
                wall.patch((a, b), (0.8 + k * 0.74, 0.8 + k * 0.74 + 0.6), BANDS, 0.06)
        count = 4 if number % 2 == 0 else 3
        for k in range(count):
            at = length * (k + 0.5) / count
            if number == 0 and k == 1:
                wall.block((at - 0.95, at + 0.95), (0.0, 0.5), 1.0, GRANITE)
                wall.patch((at - 0.8, at + 0.8), (0.6, 3.4), BANDS, 0.08)
                wall.patch(
                    (at - 0.58, at + 0.58), (0.6, 3.1), Paint((84, 52, 40), Stuff.BOARDS, 0.2), 0.11
                )
            else:
                wall.patch((at - 0.66, at + 0.66), (1.35, 3.35), BANDS, 0.02)
                wall.window(at, 1.5, 0.95, 1.7, ARCHED, None, BANDS)
            wall.patch((at - 0.62, at + 0.62), (4.5, 6.35), BANDS, 0.02)
            wall.window(at, 4.65, 0.9, 1.55, ARCHED, None, BANDS)
    s.thing()
    s.hip((-hu, hu), (-hv, hv), (eaves, eaves + 3.4), SLATE, 0.4)
    for at in (-1.6, 3.6):
        s.box((at - 0.45, at + 0.45), (-0.45, 0.45), (eaves + 1.8, eaves + 4.6), BRICK)
        s.box((at - 0.55, at + 0.55), (-0.55, 0.55), (eaves + 4.6, eaves + 4.85), BANDS)
    with s.placed(-hu - 0.7, hv - 1.5):
        _clock_tower(s)


def _clock_tower(s: Scene) -> None:
    half, top = 2.05, 15.2
    s.thing()
    s.box((-half - 0.15, half + 0.15), (-half - 0.15, half + 0.15), (0.0, 1.2), GRANITE)
    s.box((-half, half), (-half, half), (1.2, top), BRICK)
    for wall in walls_of(s, half, half):
        length = wall.long
        for z in (4.0, 7.2, 11.0):
            wall.block((-0.08, length + 0.08), (z, z + 0.24), 0.1, BANDS)
        wall.block((-0.2, length + 0.2), (top - 0.45, top), 0.28, BANDS)
        for at in (0.0, length):
            a, b = (0.0, 0.46) if at == 0.0 else (length - 0.46, length)
            wall.patch((a, b), (1.2, top - 0.45), BANDS, 0.05)
        for z in (2.0, 5.0, 8.2):
            wall.window(length / 2, z, 0.7, 1.5, ARCHED, None, BANDS)
        ring = [(math.cos(2 * math.pi * k / 16), math.sin(2 * math.pi * k / 16)) for k in range(16)]
        mid, z = length / 2, 12.9
        for radius, paint, out in (
            (1.42, BANDS, 0.07),
            (1.24, Paint((52, 50, 52)), 0.09),
            (1.12, Paint((246, 242, 226)), 0.11),
        ):
            s.face(
                [wall.spot(mid + radius * c, z + radius * h, out) for c, h in ring],
                paint,
                (*wall.out, 0.0),
            )
        for k in range(12):
            c, h = math.cos(math.radians(30 * k)), math.sin(math.radians(30 * k))
            wall.slant(
                (mid + 0.86 * c, z + 0.86 * h), (mid + 1.02 * c, z + 1.02 * h), 0.09, IRON, 0.13
            )
        wall.slant((mid, z), (mid - 0.38, z + 0.46), 0.13, IRON, 0.14)
        wall.slant((mid, z), (mid + 0.22, z + 0.88), 0.10, IRON, 0.14)
    s.thing()
    corners = [
        (-half - 0.3, -half - 0.3),
        (half + 0.3, -half - 0.3),
        (half + 0.3, half + 0.3),
        (-half - 0.3, half + 0.3),
    ]
    s.prism(corners, (top, top + 0.2), VERDIGRIS.toned(0.8))
    peak, waist = top + 4.4, 0.72
    inner = [(u * waist / (half + 0.3), v * waist / (half + 0.3)) for u, v in corners]
    for k, way in enumerate(((0, -1, 0.6), (1, 0, 0.6), (0, 1, 0.6), (-1, 0, 0.6))):
        n = (k + 1) % 4
        s.face(
            [
                (*corners[k], top + 0.2),
                (*corners[n], top + 0.2),
                (*inner[n], peak),
                (*inner[k], peak),
            ],
            VERDIGRIS,
            way,
        )
    s.face([(*corner, peak) for corner in inner], VERDIGRIS.toned(0.8), (0, 0, 1))
    s.lathe([(peak, 0.10), (peak + 3.6, 0.06)], WHITE, sides=6)
    ball(s, 0.0, 0.0, peak + 2.1, 0.62, Paint((186, 54, 42)), 12)
    ball(s, 0.0, 0.0, peak + 3.7, 0.16, GOLD, 8)


def harbour_light(s: Scene) -> None:
    """A small lighthouse of cast iron at the end of a quay, white with a red band, its lantern
    lit under a red dome."""
    white, red = Paint((238, 234, 224), Stuff.STEEL), Paint((190, 54, 44), Stuff.STEEL)
    s.lathe([(0.0, 2.0), (0.7, 1.9)], GRANITE, GRANITE, sides=12)
    s.lathe([(0.7, 1.35), (3.0, 1.18)], white, sides=14)
    s.lathe([(3.0, 1.18), (5.2, 1.02)], red, sides=14)
    s.lathe([(5.2, 1.02), (7.4, 0.88), (7.7, 1.35)], white, sides=14)
    s.lathe([(7.7, 1.5), (7.88, 1.5)], IRON, IRON, sides=14)
    for k in range(10):
        a = 2 * math.pi * k / 10
        u, v = 1.42 * math.cos(a), 1.42 * math.sin(a)
        b = 2 * math.pi * (k + 1) / 10
        s.rope((u, v, 7.88), (u, v, 8.75), 0.06, IRON)
        for z in (8.32, 8.75):
            s.rope((u, v, z), (1.42 * math.cos(b), 1.42 * math.sin(b), z), 0.05, IRON)
    s.lathe([(7.88, 0.78), (8.3, 0.78)], white, sides=10)
    s.lathe([(8.3, 0.72), (9.7, 0.72)], LAMPLIGHT, sides=10)
    for k in range(10):
        a = 2 * math.pi * k / 10
        s.bar(
            (0.76 * math.cos(a), 0.76 * math.sin(a), 8.3),
            (0.76 * math.cos(a), 0.76 * math.sin(a), 9.7),
            0.06,
            IRON,
        )
    s.lathe([(9.7, 0.98), (9.9, 0.94), (10.5, 0.46), (10.7, 0.12)], red, sides=12)
    s.lathe([(10.7, 0.08), (11.6, 0.03)], IRON, sides=6)
    with s.placed(turn=100):
        s.box((1.28, 1.42), (-0.42, 0.42), (0.7, 2.6), Paint((62, 92, 84), Stuff.BOARDS, 0.2))


# Cranes.


def portal_crane(
    s: Scene,
    slew: float,
    luff: float = 56.0,
    load: Callable[[Scene], None] | None = None,
    hook: float = 5.0,
    gauge: float = 5.6,
    long: float = 19.0,
) -> None:
    """A slewing crane on a portal astride the railway, its rails along v `gauge` apart: four
    braced legs, a turntable, a boarded machinery house with windows and a counterweight, and a
    lattice jib `long` metres long raised `luff` degrees and turned `slew` from u, held by stays
    from a frame on the roof, its wire down to `hook`."""
    hg, hv, top = gauge / 2, 2.7, 6.6
    for u in (-hg, hg):
        s.box((u - 0.28, u + 0.28), (-hv - 1.0, hv + 1.0), (0.45, 1.0), CRANE_DARK)
        for v in (-hv - 0.55, -hv + 0.45, hv - 0.45, hv + 0.55):
            with s.placed(u, v, 0.34, 90):
                _wheel(s, 0.33)
        for v in (-hv, hv):
            s.bar((u, v, 0.9), (u * 0.74, v * 0.72, top), 0.5, CRANE_STEEL)
        s.bar((u * 0.98, -hv * 0.95, 1.6), (u * 0.8, hv * 0.78, top - 0.8), 0.16, CRANE_STEEL)
        s.bar((u * 0.98, hv * 0.95, 1.6), (u * 0.8, -hv * 0.78, top - 0.8), 0.16, CRANE_STEEL)
    for v in (-hv, hv):
        s.bar(
            (-hg * 0.80, v * 0.79, top - 1.5), (hg * 0.80, v * 0.79, top - 1.5), 0.34, CRANE_STEEL
        )
        for u in (-hg, hg):
            s.bar((u * 0.85, v * 0.83, top - 2.6), (u * 0.2, v * 0.79, top - 1.6), 0.2, CRANE_STEEL)
    s.box((-hg * 0.86, hg * 0.86), (-hv * 0.86, hv * 0.86), (top - 0.1, top + 0.3), CRANE_DARK)
    _railing(
        s,
        [
            (-hg * 0.86, -hv * 0.86),
            (hg * 0.86, -hv * 0.86),
            (hg * 0.86, hv * 0.86),
            (-hg * 0.86, hv * 0.86),
        ],
        top + 0.3,
        0.9,
    )
    s.lathe([(top + 0.3, 1.5), (top + 0.75, 1.5)], CRANE_DARK, CRANE_DARK, sides=16)
    with s.placed(0.0, 0.0, top + 0.75, slew):
        s.box((-3.1, 1.9), (-1.5, 1.5), (0.0, 0.3), CRANE_DARK)
        s.thing()
        s.box((-2.9, 1.7), (-1.42, 1.42), (0.3, 2.95), CABIN)
        for side in (-1.0, 1.0):
            at = side * 1.46
            s.face(
                [(0.1, at, 1.2), (1.5, at, 1.2), (1.5, at, 2.4), (0.1, at, 2.4)],
                Paint((118, 92, 62), Stuff.WINDOW, 3, 2),
                (0, side, 0),
            )
            s.face(
                [(-2.4, at, 0.45), (-1.6, at, 0.45), (-1.6, at, 2.4), (-2.4, at, 2.4)],
                CABIN.toned(0.7),
                (0, side, 0),
            )
        s.face(
            [(1.74, -1.1, 1.2), (1.74, 1.1, 1.2), (1.74, 1.1, 2.4), (1.74, -1.1, 2.4)],
            Paint((118, 92, 62), Stuff.WINDOW, 4, 2),
            (1, 0, 0),
        )
        _arched_roof(s, (-3.05, 1.85), 1.6, (2.95, 3.55), Paint((146, 62, 50), Stuff.RIBBED))
        s.box((-4.0, -2.95), (-1.2, 1.2), (0.35, 1.9), Paint((92, 88, 84), Stuff.CONCRETE, 3.0))
        head = (-0.9, 0.0, 6.6)
        for side in (-0.95, 0.95):
            s.bar((0.9, side, 3.1), (head[0], side * 0.4, head[2]), 0.2, CRANE_STEEL)
            s.bar((-2.6, side, 3.1), (head[0], side * 0.4, head[2]), 0.2, CRANE_STEEL)
        foot = (1.6, 0.0, 1.0)
        c, z = math.cos(math.radians(luff)), math.sin(math.radians(luff))
        tip = (foot[0] + long * c, 0.0, foot[2] + long * z)
        _lattice(s, foot, tip, (1.0, 0.32), (0.5, 1.15, 0.36), CRANE_STEEL, 13)
        middle = [foot[i] + (tip[i] - foot[i]) * 0.97 for i in range(3)]
        for side in (-0.3, 0.3):
            s.rope((head[0], side, head[2]), (middle[0], side * 0.8, middle[2]), 0.09, WIRE)
        s.rope((head[0], 0.0, head[2] + 0.1), (tip[0] - 0.2, 0.0, tip[2] + 0.35), 0.06, WIRE)
        with s.placed(tip[0], 0.0, tip[2]):
            s.box((-0.3, 0.45), (-0.22, 0.22), (-0.3, 0.3), CRANE_DARK)
        end = hook - top - 0.75
        s.rope((tip[0] + 0.3, 0.0, tip[2]), (tip[0] + 0.3, 0.0, end + 0.9), 0.08, WIRE)
        ball(s, tip[0] + 0.3, 0.0, end + 0.75, 0.24, IRON, 8)
        if load is not None:
            with s.placed(tip[0] + 0.3, 0.0, end - 1.0):
                load(s)
                for du, dv in ((-0.6, -0.4), (0.6, 0.4), (-0.6, 0.4), (0.6, -0.4)):
                    s.rope((0.0, 0.0, 1.55), (du, dv, 0.7), 0.05, WIRE)


def _lattice(
    s: Scene,
    a: Sequence[float],
    b: Sequence[float],
    wide: tuple[float, float],
    deep: tuple[float, float, float],
    paint: Paint,
    bays: int,
) -> None:
    """A lattice girder from `a` to `b`, four long members laced across on every side: `wide`
    across at its ends and `deep` at its foot, its middle and its tip."""
    d = [q - p for p, q in zip(a, b, strict=True)]
    length = math.sqrt(sum(x * x for x in d))
    d = [x / length for x in d]
    up = [-d[2], 0.0, d[0]] if abs(d[1]) < 1e-9 else [0.0, 0.0, 1.0]

    def ring(t: float) -> list[tuple[float, float, float]]:
        w = wide[0] + (wide[1] - wide[0]) * t
        h = (
            deep[0] + (deep[1] - deep[0]) * t / 0.35
            if t < 0.35
            else deep[1] + (deep[2] - deep[1]) * (t - 0.35) / 0.65
        )
        at = [p + x * length * t for p, x in zip(a, d, strict=True)]
        return [
            (at[0] + up[0] * h * j / 2, at[1] + w * i / 2, at[2] + up[2] * h * j / 2)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    rings = [ring(k / bays) for k in range(bays + 1)]
    with s.thin():
        for k in range(bays):
            for n in range(4):
                s.bar(rings[k][n], rings[k + 1][n], 0.19, paint)
                m = (n + 1) % 4
                one, two = (
                    (rings[k][n], rings[k + 1][m])
                    if (k + n) % 2
                    else (rings[k][m], rings[k + 1][n])
                )
                s.rope(one, two, 0.12, paint)
        for k in range(bays + 1):
            for n in range(4):
                s.rope(rings[k][n], rings[k][(n + 1) % 4], 0.09, paint)


def _railing(
    s: Scene, points: Sequence[tuple[float, float]], z: float, high: float, closed: bool = True
) -> None:
    """A thin railing through `points` at `z`."""
    ends = [*points, points[0]] if closed else list(points)
    for (u0, v0), (u1, v1) in itertools.pairwise(ends):
        length = math.hypot(u1 - u0, v1 - v0)
        posts = max(1, round(length / 1.2))
        for k in range(posts + 1):
            t = k / posts
            u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
            s.rope((u, v, z), (u, v, z + high), 0.06, IRON)
        for share in (0.55, 1.0):
            s.rope((u0, v0, z + high * share), (u1, v1, z + high * share), 0.05, IRON)


# Ships.


def steam_coaster(s: Scene) -> None:
    """A cargo steamer 40 m long, after the coaster Robin of 1890, a little shorter: a black iron hull over a red
    bottom with a straight stem and a counter stern, two holds with their hatches open, masts
    with derricks, a bridge of varnished teak, a tall red funnel with a black top, ventilators
    and boats in davits."""
    hull = Hull(40.4, 7.6, 2.5, (0.7, 1.25), 0.85, (2.0, 0.35), (0.5, 0.17, 2.0), (0.22, 1.9), 0.95)
    hull.sides(
        s,
        [
            (0.0, 0.22, RUST_RED),
            (0.22, 0.93, BLACK_HULL),
            (0.93, 1.0, Paint((232, 226, 208))),
        ],
        Paint((206, 170, 112)),
    )
    hull.decked(s, DECK)
    deck = hull.deck
    for u0, u1, stowed in ((3.4, 9.8, True), (-13.6, -9.2, False)):
        s.box(
            (u0 - 0.16, u1 + 0.16),
            (-1.9, 1.9),
            (deck, deck + 0.9),
            Paint((118, 70, 52), Stuff.STEEL),
        )
        if stowed:
            s.face(
                [
                    (u0, -1.75, deck + 0.91),
                    (u1, -1.75, deck + 0.91),
                    (u1, 1.75, deck + 0.91),
                    (u0, 1.75, deck + 0.91),
                ],
                Paint((40, 34, 32)),
                (0, 0, 1),
            )
            with s.placed((u0 + u1) / 2 - 1.1, 0.0, deck + 0.35):
                bales(s, 2, 4, 1, 4)
            with s.placed(u1 - 1.0, 0.2, deck + 0.35):
                _cases(s)
        else:
            covered_hatch = Paint((92, 96, 88), Stuff.CANVAS)
            s.box((u0, u1), (-1.8, 1.8), (deck + 0.9, deck + 1.1), covered_hatch)
            for at in (u0 + 1.2, (u0 + u1) / 2, u1 - 1.2):
                s.box((at - 0.05, at + 0.05), (-1.95, 1.95), (deck + 0.9, deck + 1.14), IRON)
    # The bridge and the boiler casing behind it.
    s.box((-7.6, 1.4), (-2.6, 2.6), (deck, deck + 2.3), WHITE)
    s.box((-7.9, 1.7), (-3.2, 3.2), (deck + 2.3, deck + 2.45), DECK)
    for side in (-1.0, 1.0):
        at = side * 2.63
        for u in (-6.8, -5.4, -4.0, -2.6, -1.2, 0.2):
            ring = [
                (
                    u + 0.24 * math.cos(math.pi * k / 5),
                    at,
                    deck + 1.45 + 0.24 * math.sin(math.pi * k / 5),
                )
                for k in range(10)
            ]
            s.face(ring, Paint((58, 72, 88)), (0, side, 0))
    s.box((-1.5, 1.2), (-1.9, 1.9), (deck + 2.45, deck + 4.7), TEAK)
    for side, way in ((1.23, 1.0), (-1.53, -1.0)):
        s.face(
            [
                (side, -1.7, deck + 3.5),
                (side, 1.7, deck + 3.5),
                (side, 1.7, deck + 4.4),
                (side, -1.7, deck + 4.4),
            ],
            Paint((232, 220, 190), Stuff.WINDOW, 5, 1),
            (way, 0, 0),
        )
    for side in (-1.0, 1.0):
        at = side * 1.93
        s.face(
            [
                (-1.3, at, deck + 3.5),
                (1.0, at, deck + 3.5),
                (1.0, at, deck + 4.4),
                (-1.3, at, deck + 4.4),
            ],
            Paint((232, 220, 190), Stuff.WINDOW, 4, 1),
            (0, side, 0),
        )
    s.box((-1.8, 1.5), (-2.2, 2.2), (deck + 4.7, deck + 4.85), Paint((226, 220, 204)))
    _railing(s, [(-1.8, -3.1), (1.6, -3.1), (1.6, 3.1), (-1.8, 3.1)], deck + 2.45, 1.0)
    with s.placed(-4.4, 0.0, deck + 2.45, lean=3):
        s.lathe(
            [(0.0, 1.02), (0.5, 0.92), (5.0, 0.88)], Paint((186, 52, 42), Stuff.STEEL), sides=16
        )
        s.lathe(
            [(5.0, 0.90), (6.7, 0.88)],
            Paint((40, 38, 40), Stuff.STEEL),
            Paint((24, 22, 22)),
            sides=16,
        )
        s.lathe([(0.2, 0.12), (6.4, 0.10)], BUFF, at=(1.1, 0.0), sides=6)
    for u, v in ((-2.5, 1.5), (-2.5, -1.5), (-6.6, 1.4), (-6.6, -1.4)):
        _ventilator(s, u, v, deck + 2.45)
    for side in (-1.0, 1.0):
        with s.placed(-5.6, side * 2.9, deck + 2.9):
            _ships_boat(s)
        for u in (-7.2, -4.0):
            s.bar((u, side * 2.5, deck + 2.45), (u, side * 2.6, deck + 4.3), 0.12, WHITE)
            s.bar((u, side * 2.6, deck + 4.3), (u, side * 3.2, deck + 4.4), 0.1, WHITE)
    s.box((-17.7, -14.8), (-1.9, 1.9), (deck + 0.2, deck + 2.3), WHITE)
    s.box((-17.9, -14.6), (-2.1, 2.1), (deck + 2.3, deck + 2.45), DECK)
    for u in (12.0, -8.4):
        mast(s, u, (deck, 18.5 if u > 0 else 16.8), 0.26, Paint((204, 158, 92), Stuff.TIMBER))
        top = 18.5 if u > 0 else 16.8
        ball(s, u, 0.0, top + 0.06, 0.16, GOLD, 8)
        half = hull.wide / 2 - 0.1
        for side in (-1.0, 1.0):
            for du in (-0.8, 0.5):
                s.rope(
                    (u, 0.0, top - 2.6), (u + du - 0.6, side * half, deck + 0.85), 0.05, TARRED_ROPE
                )
    with s.thin():
        _derrick(s, 11.6, deck + 1.6, (5.6, 1.2), 12.6, 15.0)
        _derrick(s, -8.8, deck + 2.8, (-13.4, -0.9), 11.0, 13.6)
    for a, b in (
        ((12.0, 0.0, 18.2), (19.9, 0.0, 4.8)),
        ((12.0, 0.0, 18.2), (-8.4, 0.0, 16.6)),
        ((-8.4, 0.0, 16.6), (-19.4, 0.0, 4.2)),
    ):
        s.rope(a, b, 0.05, TARRED_ROPE)
    for u in (14.2, 1.9):
        s.box(
            (u - 0.5, u + 0.5),
            (-0.8, 0.8),
            (hull.sheer_at(0.5 + u / hull.long), hull.sheer_at(0.5 + u / hull.long) + 0.9),
            IRON,
        )
        s.bar(
            (u, -1.1, hull.sheer_at(0.5 + u / hull.long) + 0.6),
            (u, 1.1, hull.sheer_at(0.5 + u / hull.long) + 0.6),
            0.5,
            IRON,
        )
    s.box((16.0, 17.2), (-0.6, 0.6), (hull.sheer_at(0.9), hull.sheer_at(0.9) + 0.8), IRON)
    blue_peter(s, (12.0, 0.0, 18.3), -2.1)
    with s.placed(-19.5, 0.0, hull.sheer_at(0.02) + 0.4):
        s.bar((0.0, 0.0, 0.0), (-1.3, 0.0, 3.0), 0.1, WHITE)


def _cases(s: Scene) -> None:
    from railroads.ui.pixel.art.harbour import crate

    for du, dv, size in ((0.0, -0.9, 1.1), (0.0, 0.4, 1.2), (0.1, 1.4, 0.8)):
        with s.placed(du, dv):
            crate(s, size)


def _derrick(
    s: Scene, u: float, foot: float, tip: tuple[float, float], height: float, stay: float
) -> None:
    """A ship's derrick boom from its mast at `u` out to `tip`, its wire and its topping lift."""
    s.bar((u, 0.0, foot), (tip[0], tip[1], height), 0.2, BUFF)
    s.rope((u, 0.0, stay), (tip[0], tip[1], height), 0.06, WIRE)
    s.rope((tip[0], tip[1], height), (tip[0], tip[1], 4.6), 0.06, WIRE)


def _ventilator(s: Scene, u: float, v: float, z: float) -> None:
    """A cowl ventilator, its mouth red."""
    s.lathe([(z, 0.2), (z + 1.2, 0.2)], WHITE, at=(u, v), sides=8)
    ball(s, u, v, z + 1.45, 0.36, WHITE, 8)
    ring = [
        (u + 0.36, v + 0.28 * math.cos(math.pi * k / 4), z + 1.5 + 0.28 * math.sin(math.pi * k / 4))
        for k in range(8)
    ]
    s.face(ring, Paint((186, 52, 42)), (1, 0, 0))


def _ships_boat(s: Scene) -> None:
    """A lifeboat under its cover."""
    boat = Hull(4.4, 1.5, 0.6, (0.12, 0.2), 0.16, (0.2, 0.25), (0.15, 0.4, 2.0), (0.42, 1.8), 0.6)
    boat.sides(s, [(0.0, 1.0, WHITE)], WHITE)
    sections = []
    for t in boat.stations[::2]:
        u, half, z = boat.point(t, 1.0)
        sections.append([(u, -half, z), (u, 0.0, z + 0.22), (u, half, z)])
    s.skin(sections, Paint((206, 196, 168), Stuff.CANVAS))


def lighter(s: Scene, load: str = "coal") -> None:
    """A dumb barge 17 m long with an open hold, towed and poled about a harbour."""
    hull = Hull(17.0, 4.6, 0.9, (0.25, 0.3), 0.22, (0.7, 0.8), (0.72, 0.14, 2.0), (0.16, 2.0), 0.94)
    hull.sides(
        s,
        [(0.0, 0.25, RUST_RED), (0.25, 1.0, Paint((62, 58, 58), Stuff.HULL))],
        Paint((122, 88, 60)),
    )
    hull.decked(s, DECK.toned(0.85))
    s.box((-5.8, 5.4), (-1.75, 1.75), (0.9, 1.35), DARK_OAK)
    s.face(
        [(-5.6, -1.6, 1.36), (5.2, -1.6, 1.36), (5.2, 1.6, 1.36), (-5.6, 1.6, 1.36)],
        Paint((40, 34, 32)),
        (0, 0, 1),
    )
    with s.placed(-0.2, 0.0, 0.0):
        if load == "coal":
            heap(s, 5.2, 1.55, 1.2, 0.95, COAL, 9)
        else:
            with s.placed(0.0, 0.0, 1.0):
                covered(s, 9.6, 3.0, 1.5)
    for u in (-7.1, 6.8):
        for side in (-0.9, 0.9):
            s.post(u, side, (0.9, 1.6), 0.13, IRON, sides=6)
    s.bar((-8.2, 0.3, 1.5), (-11.2, 0.5, 0.2), 0.14, OAK)


def tug(s: Scene) -> None:
    """A small harbour tug with a tall funnel and fenders of rope."""
    hull = Hull(15.0, 4.4, 1.0, (0.2, 0.75), 0.5, (0.9, 0.25), (0.62, 0.3, 2.0), (0.34, 1.9), 0.88)
    hull.sides(
        s,
        [
            (0.0, 0.22, RUST_RED),
            (0.22, 0.9, Paint((46, 66, 62), Stuff.HULL)),
            (0.9, 1.0, Paint((226, 190, 92))),
        ],
        Paint((196, 160, 104)),
    )
    hull.decked(s, DECK)
    s.box((-3.6, 1.2), (-1.2, 1.2), (1.0, 2.4), TEAK)
    s.box((-3.8, 1.4), (-1.35, 1.35), (2.4, 2.55), Paint((214, 206, 186)))
    s.box((0.0, 2.4), (-1.1, 1.1), (1.1, 4.1), TEAK)
    for way, at in ((1.0, 2.43), (-1.0, -0.03)):
        s.face(
            [(at, -0.95, 2.9), (at, 0.95, 2.9), (at, 0.95, 3.8), (at, -0.95, 3.8)],
            Paint((232, 220, 190), Stuff.WINDOW, 3, 1),
            (way, 0, 0),
        )
    for side in (-1.0, 1.0):
        s.face(
            [
                (0.2, side * 1.13, 2.9),
                (2.2, side * 1.13, 2.9),
                (2.2, side * 1.13, 3.8),
                (0.2, side * 1.13, 3.8),
            ],
            Paint((232, 220, 190), Stuff.WINDOW, 3, 1),
            (0, side, 0),
        )
    s.box((-0.3, 2.7), (-1.35, 1.35), (4.1, 4.25), Paint((214, 206, 186)))
    with s.placed(-1.9, 0.0, 2.55, lean=3):
        s.lathe([(0.0, 0.56), (2.9, 0.5)], BUFF, sides=12)
        s.lathe([(2.9, 0.52), (4.0, 0.5)], Paint((40, 38, 40)), Paint((24, 22, 22)), sides=12)
    mast(s, 2.9, (1.6, 8.2), 0.11, Paint((204, 158, 92), Stuff.TIMBER))
    s.box((-5.6, -5.1), (-0.5, 0.5), (1.0, 1.7), IRON)
    for t in (0.3, 0.45, 0.6, 0.74):
        for side in (-1.0, 1.0):
            u, v, z = hull.point(t, 0.8)
            ball(s, u, side * (v + 0.16), z - 0.2, 0.24, TARRED, 8)
    ball(s, 7.5, 0.0, 1.9, 0.42, Paint((132, 112, 80)), 8)
