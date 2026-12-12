"""The big mirror works, built as a lit model in metres (railroads.ui.pixel.art.lit_scene) after
the royal works at La Granja in Spain, which made the mirrors of its palaces in the 18th century:
two tall pavilions under eight-sided domes, curved gables to their fronts, and a long low hall
between them with a row of round windows over its roof and chimneys along its ridge.

The pavilions' fronts hold mirrors nearly as high as they are, in gilt frames, and the domes are
glazed between gilt ribs, as the small mirror maker's and the mega one's are. u runs along the
front of the works and v out from it towards the viewer; its end along +u is as fine a front,
as that is the one it shows standing beside track."""

import itertools
import math
from collections.abc import Sequence

import numpy as np
from PIL import Image

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH, TILT
from railroads.ui.pixel.art.grand_stations import urn
from railroads.ui.pixel.art.harbour import (
    FIGURE,
    GOLD,
    IRON,
    OAK,
    SKIN,
    Wall,
    ball,
    dray,
)
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS
from railroads.ui.pixel.art.lit_scene import (
    CELL_METRES,
    SUN,
    Flat,
    Paint,
    Part,
    Scene,
    Stuff,
    drawn,
    lit,
)
from railroads.ui.pixel.art.painter import Sprite, fineness, ground_turn
from railroads.ui.pixel.art.station_parts import (
    band,
    chimney,
    gabled,
    gentleman,
    lady,
    lantern,
    lay,
    opening,
    stacked,
    walls,
)

CREAM = Paint((252, 236, 198), Stuff.PLASTER)
DRESSED = Paint((255, 247, 226), Stuff.ASHLAR, 0.0, 0.25)
SMOOTH = Paint((254, 245, 222))
STONE = Paint((184, 176, 160), Stuff.ASHLAR)
SLATES = Paint((88, 96, 118), Stuff.SLATES)
LEAD = Paint((126, 136, 152))
FLAGS = Paint((206, 197, 176), Stuff.ASHLAR, 0.0, 0.8)
KERB = Paint((226, 218, 198), Stuff.COPING)
SILVER = Paint((122, 182, 234), Stuff.MIRROR)
PANES = Paint((146, 198, 238), Stuff.MIRROR, 0.62, 0.74)
# The colour of luxury goods' tier (railroads.sim.ports.TIER_COLOURS), darkened.
PLUM = Paint((104, 62, 138), Stuff.BOARDS, 0.24)
GILT_SASH = Paint((234, 200, 110))
SOOTY_BRICK = Paint((172, 112, 86), Stuff.BRICK)
BOX_WHITE = Paint((240, 238, 230))
ORANGE_LEAVES = Paint((84, 124, 60), Stuff.LEAVES)
ORANGES = Paint((236, 140, 44))
GLASS_EDGE = Paint((150, 196, 196))
APRON = Paint((238, 236, 228))
SHIRT = Paint((216, 210, 196))
CAPS = (Paint((104, 62, 138)), Paint((74, 66, 60)))

# The works' ground plan in metres round its anchor: from where to where along u its two
# pavilions and the hall between them run, and from where to where across v.
WEST: Flat = (-18.2, -9.4)
HALL: Flat = (-9.4, 7.6)
EAST: Flat = (7.6, 16.4)
DEEP: Flat = (-8.6, 4.5)
HALL_DEEP: Flat = (-7.6, 3.0)
RAISED: Flat = (-4.4, 0.3)
# The middle of both domes across v, and how high the pavilions' walls stand.
DOMES_AT = -2.05
WALL_HIGH = 9.0
# How far out the forecourt reaches, and the terrace round the works' end along +u.
COURT_FRONT = 9.3
TERRACE = 20.2

# How much light the pale flagstones of the forecourt throw back up on the walls
# (railroads.ui.pixel.art.lit_scene.Scene.bounce).
BOUNCE = 0.13


# The mirrors.


def great_mirror(
    wall: Wall, at: float, low: float, wide: float, high: float, frame: float = 1.0
) -> None:
    """A round-headed mirror as high as the wall it stands on, in a moulded gilt frame on a sill
    of stone, a gilt shell at its crown; `frame` times as broad a frame as most."""
    rise = wide / 2
    lay(wall, opening(at, low - 0.1, wide, high + 0.1, rise, 0.56 * frame), SMOOTH, 0.08)
    lay(wall, opening(at, low - 0.1, wide, high + 0.1, rise, 0.40 * frame), GOLD, 0.12)
    lay(wall, opening(at, low, wide, high, rise, 0.17 * frame), GOLD.toned(0.72), 0.14)
    lay(wall, opening(at, low, wide, high, rise, 0.10 * frame), GOLD.toned(1.06), 0.16)
    lay(wall, opening(at, low + 0.04, wide, high - 0.04, rise), SILVER, 0.18)
    sill = rise + 0.62 * frame
    wall.block((at - sill, at + sill), (low - 0.42, low - 0.06), 0.36, DRESSED)
    crown = low + high
    shell = [(math.cos(math.pi * k / 8), math.sin(math.pi * k / 8)) for k in range(9)]
    for reach, paint, out in ((0.52 * frame, GOLD, 0.22), (0.30 * frame, GOLD.toned(0.74), 0.25)):
        points = [(at + reach * c, crown + 0.06 + reach * 1.15 * z) for c, z in shell]
        lay(wall, points, paint, out)


def ring_of(at: float, z: float, wide: float, high: float, count: int = 20) -> list[Flat]:
    """An oval on a wall round (`at`, `z`), `wide` and `high` from its middle to its rim."""
    turns = [2 * math.pi * k / count for k in range(count)]
    return [(at + wide * math.cos(t), z + high * math.sin(t)) for t in turns]


def round_mirror(wall: Wall, at: float, z: float, wide: float, high: float | None = None) -> None:
    """A round or oval window of mirror glass in a gilt ring."""
    high = wide if high is None else high
    lay(wall, ring_of(at, z, wide + 0.30, high + 0.30), SMOOTH, 0.06)
    lay(wall, ring_of(at, z, wide + 0.17, high + 0.17), GOLD, 0.10)
    lay(wall, ring_of(at, z, wide, high), SILVER, 0.14)


def crest(wall: Wall, at: float, z: float) -> None:
    """The works' sign in a gable: an oval mirror in a scrolled gilt frame under a crown."""
    for side in (-1.0, 1.0):
        for du, dz, reach in ((0.92, 0.30, 0.30), (0.96, -0.26, 0.26), (0.62, -0.78, 0.24)):
            lay(wall, ring_of(at + side * du, z + dz, reach, reach, 12), GOLD.toned(0.92), 0.12)
            small = ring_of(at + side * du, z + dz, reach * 0.45, reach * 0.45, 10)
            lay(wall, small, GOLD.toned(0.64), 0.14)
    lay(wall, ring_of(at, z, 0.92, 1.10), GOLD, 0.16)
    lay(wall, ring_of(at, z, 0.74, 0.92), GOLD.toned(0.70), 0.18)
    lay(wall, ring_of(at, z, 0.64, 0.82), SILVER, 0.20)
    foot = z + 1.02
    wall.patch((at - 0.52, at + 0.52), (foot, foot + 0.20), GOLD.toned(1.05), 0.22)
    for side in (-0.40, 0.0, 0.40):
        tip = [(at + side - 0.15, foot + 0.2), (at + side + 0.15, foot + 0.2)]
        lay(wall, [*tip, (at + side * 1.25, foot + (0.66 if side == 0 else 0.54))], GOLD, 0.22)


def heading() -> float:
    """Which way u runs on the map, in degrees from its x axis towards the viewer."""
    return 45 + ground_turn()


def sparkle(s: Scene, at: Sequence[float], size: float) -> None:
    """The sun flashing off glass: a small white star, its arms up and down and straight across
    the picture."""
    u, v, z = at
    across = math.radians(-heading())
    du, dv = math.cos(across), math.sin(across)
    white = Paint((255, 255, 255), Stuff.MIRROR)
    for long, wide in ((size, 0.13), (size * 0.55, 0.30)):
        s.rope((u, v, z - long), (u, v, z + long), wide, white)
        a, b = 0.8 * long * du, 0.8 * long * dv
        s.rope((u - a, v - b, z), (u + a, v + b, z), wide, white)


def flash_on(s: Scene, u: float, v: float, z: float, radius: float) -> None:
    """The sun flashing where a round thing gives it back to the viewer: half way between the
    ways to the two of them."""
    way = SUN + np.array([0.0, math.sqrt(1 - TILT**2), TILT])
    x, y, up = (float(a) for a in way / np.linalg.norm(way) * radius)
    c, n = math.cos(math.radians(heading())), math.sin(math.radians(heading()))
    sparkle(s, (u + x * c + y * n, v + y * c - x * n, z + up), 1.7)


# The pavilions.


def gable_line(long: float, tall: float = 1.0) -> list[Flat]:
    """The outline of a curved gable over a wall `long` across, along it and up from its top: flat
    shoulders, a scroll sweeping up either side and a round head between them, `tall` times as
    high as over a pavilion."""
    quarter = [math.pi / 2 * k / 8 for k in range(9)]
    scroll = [(0.09 + 0.17 * math.sin(t), tall * 1.4 * (1 - math.cos(t))) for t in quarter]
    head = [(0.5 - 0.24 * math.cos(t), tall * (1.4 + 1.55 * math.sin(t))) for t in quarter[1:]]
    half = [(0.0, 0.0), *scroll, *head]
    line = half + [(1 - a, z) for a, z in reversed(half[:-1])]
    return [(a * long, z) for a, z in line]


def curved_gable(
    s: Scene, wall: Wall, z: float, urns: Sequence[float] = (0.0, 1.0), tall: float = 1.0
) -> None:
    """A curved gable standing over a wall, coped in dressed stone, an urn on each of its
    shoulders named, 0 for the left one and 1 for the right."""
    s.thing()
    thick = 0.55
    line = gable_line(wall.long, tall)
    back = Wall(s, wall.spot(0.0, 0.0, -thick)[:2], wall.spot(wall.long, 0.0, -thick)[:2])
    for (a, high), (b, higher) in itertools.pairwise(line):
        if b - a < 1e-6:
            continue
        corners = [(a, z), (b, z), (b, z + higher), (a, z + high)]
        lay(wall, corners, SMOOTH, 0.0)
        s.face([back.spot(p, q) for p, q in corners], SMOOTH, (-wall.out[0], -wall.out[1], 0.0))
    coping(wall, [(a, z + high) for a, high in line], thick)
    for side in urns:
        u, v, _ = wall.spot(0.42 + side * (wall.long - 0.84), 0.0, -0.42)
        s.box((u - 0.36, u + 0.36), (v - 0.36, v + 0.36), (z, z + 0.62), DRESSED)
        urn(s, u, v, z + 0.62, GOLD, 1.35)


def coping(wall: Wall, line: Sequence[Flat], thick: float) -> None:
    """Stones along the top of a curved wall `thick` metres through, its outline `line`, standing
    out a little from both its faces."""
    out, high = 0.17, 0.24
    over = []
    for k, (a, z) in enumerate(line):
        (a0, z0), (a1, z1) = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
        long = math.hypot(a1 - a0, z1 - z0)
        over.append((a - (z1 - z0) / long * high, z + (a1 - a0) / long * high))
    du, dv = wall.way
    for p, q, r, t in zip(line, line[1:], over[1:], over, strict=False):
        lay(wall, [p, q, r, t], SMOOTH, out)
        rise, run = r[1] - t[1], r[0] - t[0]
        near = [wall.spot(*at, out) for at in (t, r)]
        far = [wall.spot(*at, -thick - out) for at in (r, t)]
        wall.s.face([*near, *far], SMOOTH, (-rise * du, -rise * dv, run))


def pilaster(wall: Wall, at: float, z: Flat, wide: float = 0.62) -> None:
    """A flat pillar of dressed stone on a wall, gilt at its head."""
    (low, top), half = z, wide / 2
    wall.block((at - half, at + half), (low, top), 0.20, SMOOTH)
    wall.block((at - half - 0.1, at + half + 0.1), (low, low + 0.42), 0.30, SMOOTH)
    wall.block((at - half - 0.08, at + half + 0.08), (top - 0.62, top - 0.14), 0.30, GOLD)
    wall.block((at - half - 0.18, at + half + 0.18), (top - 0.14, top), 0.38, SMOOTH)


def entablature(sides: Sequence[Wall], z: float) -> None:
    """The mouldings a pavilion's roof or gable stands on, a gilt band under its cornice."""
    band(sides, (z - 1.0, z - 0.62), 0.12, DRESSED)
    band(sides, (z - 0.62, z - 0.46), 0.18, GOLD)
    band(sides, (z - 0.46, z - 0.22), 0.34, DRESSED)
    band(sides, (z - 0.22, z), 0.52, DRESSED.toned(1.02))


def mirror_window(wall: Wall, at: float, low: float, wide: float, high: float) -> None:
    """A round-headed window glazed with mirror glass, its frame and bars gilt."""
    rise = wide / 2
    lay(wall, opening(at, low - 0.02, wide, high, rise, 0.30), SMOOTH, 0.05)
    lay(wall, opening(at, low, wide, high, rise, 0.13), GOLD, 0.08)
    lay(wall, opening(at, low + 0.02, wide, high - 0.02, rise), SILVER, 0.11)
    with wall.s.thin():
        spring = low + high - rise
        for share in (1 / 3, 2 / 3):
            a = at - rise + wide * share
            wall.patch((a - 0.035, a + 0.035), (low, spring + rise * 0.9), GILT_SASH, 0.13)
        count = max(1, round((spring - low) / 0.62))
        for k in range(1, count + 1):
            z = low + (spring - low) * k / count
            wall.patch((at - rise, at + rise), (z - 0.035, z + 0.035), GILT_SASH, 0.13)
    wall.block((at - rise - 0.34, at + rise + 0.34), (low - 0.24, low), 0.24, DRESSED)


def dome(s: Scene, u: float, v: float, z: float) -> None:
    """A dome on an eight-sided drum, a round-headed window in each side: glass between gilt
    ribs, a lantern with a gilt cap on top and a gilt vane over that."""
    half, corner = 3.35, 3.35 / math.cos(math.pi / 8)
    top = z + 2.9
    with s.placed(u, v, 0.0, 22.5):
        s.lathe([(z - 1.4, corner), (top, corner)], CREAM, sides=8)
        s.lathe([(z, corner + 0.16), (z + 0.36, corner + 0.16)], DRESSED, sides=8)
        for low, high, out, paint in (
            (top - 0.62, top - 0.44, 0.14, GOLD),
            (top - 0.44, top - 0.22, 0.30, DRESSED),
            (top - 0.22, top, 0.46, DRESSED.toned(1.02)),
        ):
            s.lathe([(low, corner + out), (high, corner + out)], paint, paint, sides=8)
    for k in range(8):
        with s.placed(u, v, 0.0, 45 * k):
            side = corner * math.sin(math.pi / 8)
            wall = Wall(s, (half, side), (half, -side))
            mirror_window(wall, side, z + 0.62, 1.15, 1.55)
            for at in (0.0, 2 * side):
                wall.patch((at - 0.18, at + 0.18), (z + 0.36, top - 0.62), DRESSED, 0.05)
    s.thing()
    shape = (
        (0.0, 1.0),
        (0.16, 1.015),
        (0.34, 0.965),
        (0.52, 0.86),
        (0.68, 0.71),
        (0.81, 0.53),
        (0.91, 0.36),
    )
    high = 4.5
    with s.placed(u, v, 0.0, 22.5):
        s.lathe([(top, corner + 0.05), (top + 0.2, corner + 0.02)], LEAD, sides=8)
        for (t0, r0), (t1, r1) in itertools.pairwise(shape):
            paler = Paint((116 + round(84 * t0), 178 + round(52 * t0), 236), Stuff.MIRROR, 0.9, 5.0)
            s.lathe(
                [(top + 0.2 + high * t0, corner * r0), (top + 0.2 + high * t1, corner * r1)],
                paler,
                sides=8,
            )
        with s.thin():
            for k in range(8):
                c, n = math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)
                for (t0, r0), (t1, r1) in itertools.pairwise(shape):
                    a, b = corner * r0 + 0.06, corner * r1 + 0.06
                    s.bar(
                        (a * c, a * n, top + 0.2 + high * t0),
                        (b * c, b * n, top + 0.2 + high * t1),
                        0.24,
                        GOLD,
                        0.2,
                    )
            for t, r in (shape[2], shape[4]):
                reach = corner * r + 0.05
                s.lathe(
                    [(top + 0.14 + high * t, reach), (top + 0.26 + high * t, reach)], GOLD, sides=8
                )
        crown = top + 0.2 + high * shape[-1][0]
        s.lathe([(crown - 0.05, 1.5), (crown + 0.22, 1.5)], GOLD, GOLD.toned(0.9), sides=8)
        s.lathe([(crown + 0.22, 0.92), (crown + 1.75, 0.88)], PANES, sides=8)
        with s.thin():
            for k in range(8):
                c, n = 0.94 * math.cos(math.pi * k / 4), 0.94 * math.sin(math.pi * k / 4)
                s.bar((c, n, crown + 0.22), (c, n, crown + 1.75), 0.17, SMOOTH)
        cap = crown + 1.75
        s.lathe(
            [
                (cap, 1.22),
                (cap + 0.2, 1.18),
                (cap + 0.55, 0.92),
                (cap + 0.95, 0.42),
                (cap + 1.25, 0.14),
            ],
            GOLD,
            sides=8,
        )
    vane(s, u, v, cap + 1.2)
    flash_on(s, u, v, top + 0.9, corner + 0.7)


def vane(s: Scene, u: float, v: float, z: float) -> None:
    """A gilt ball and a weathervane turning over it."""
    ball(s, u, v, z + 0.3, 0.34, GOLD, 10)
    s.lathe([(z + 0.5, 0.07), (z + 2.5, 0.04)], GOLD, at=(u, v), sides=6)
    with s.placed(u, v, z + 1.5, 24), s.thin():
        s.bar((-0.95, 0.0, 0.0), (0.8, 0.0, 0.0), 0.12, GOLD)
        for side in (-0.03, 0.03):
            for points in (
                [(0.7, side, -0.28), (1.25, side, 0.0), (0.7, side, 0.28)],
                [(-1.15, side, -0.3), (-0.6, side, -0.05), (-0.6, side, 0.05), (-1.15, side, 0.3)],
            ):
                s.face(points, GOLD, (0, side, 0))


def pavilion(s: Scene, u: Flat, v: Flat, high: float, second_front: bool) -> None:
    """A pavilion of the works over `u` by `v`: cream walls `high` on a plinth of stone, a great
    mirror to its front between pilasters and under a curved gable holding the works' sign, and
    its dome over slates. The one at the works' end along +u shows a second, wider front there
    (`second_front`)."""
    s.thing()
    s.box(u, v, (0.0, 0.95), STONE)
    s.box(u, v, (0.95, high), CREAM)
    sides = walls(s, u, v)
    for wall in sides:
        wall.block((-0.1, wall.long + 0.1), (0.95, 1.12), 0.12, DRESSED)
    entablature(sides, high)
    front, end = sides[:2]
    mirror_front(front, high, 2.75)
    middle = (sum(u) / 2, sum(v) / 2)
    half_u, half_v = (u[1] - u[0]) / 2, (v[1] - v[0]) / 2
    slates = [(high, half_u - 0.3, half_v - 0.3), (high + 1.7, 3.3, 3.3), (high + 1.7, 0.0, 0.0)]
    stacked(s, *middle, slates, SLATES)
    curved_gable(s, front, high)
    crest(front, front.long / 2, high + 1.42)
    if second_front:
        end_front(end, high)
        curved_gable(s, end, high, (1.0,))
        crest(end, end.long / 2, high + 1.42)
    else:
        pilaster(end, 0.42, (0.95, high - 1.0))
    dome(s, *middle, high + 1.5)


def mirror_front(wall: Wall, high: float, wide: float) -> None:
    """A front of a pavilion `high`: a great mirror `wide` across in its middle and two pilasters
    either side of it."""
    middle, top = wall.long / 2, high - 1.0
    for side in (-1.0, 1.0):
        for at in (wide / 2 + 0.95, middle - 0.45):
            pilaster(wall, middle + side * at, (0.95, top))
    great_mirror(wall, middle, 1.5, wide, top - 2.25)


def end_front(wall: Wall, high: float) -> None:
    """The wide front at the works' end: the greatest mirror, and either side of it, between the
    pilasters, a door under a round window."""
    wide, middle = 3.5, wall.long / 2
    mirror_front(wall, high, wide)
    for side in (-1.0, 1.0):
        at = middle + side * (wide / 2 + middle + 0.5) / 2
        plum_door(wall, at, 0.12, 1.45, 3.0)
        round_mirror(wall, at, 5.75, 0.56)


def plum_door(wall: Wall, at: float, low: float, wide: float, high: float) -> None:
    """A round-headed double door of plum boards with gilt panels, in a surround of stone."""
    rise = wide / 2
    lay(wall, opening(at, low, wide, high, rise, 0.30), DRESSED, 0.24)
    lay(wall, opening(at, low, wide, high, rise, 0.10), GOLD.toned(0.9), 0.27)
    lay(wall, opening(at, low, wide, high, rise), PLUM, 0.30)
    with wall.s.thin():
        for side in (-1.0, 1.0):
            a, b = sorted((at + side * wide * 0.10, at + side * wide * 0.40))
            for z0, z1 in ((0.10, 0.36), (0.44, 0.74)):
                span = (low + high * z0, low + high * z1)
                wall.patch((a, b), span, GOLD.toned(0.86), 0.32)
                wall.patch((a + 0.07, b - 0.07), (span[0] + 0.07, span[1] - 0.07), PLUM, 0.33)
        wall.patch((at - 0.03, at + 0.03), (low, low + high * 0.97), PLUM.toned(0.5), 0.33)


# The hall.


def _hall(s: Scene) -> None:
    """The long hall where plates are ground, polished and silvered: a low aisle to the front
    with round-headed windows and a gate, slates over it with lights of glass let into them, a
    row of round windows above and chimneys along the ridge."""
    s.thing()
    u, (back, front), (behind, before) = HALL, HALL_DEEP, RAISED
    aisle, spring, eaves, ridge = 4.1, 6.5, 8.75, 11.0
    s.box(u, (back, front), (0.0, 0.95), STONE)
    s.box(u, (back, front), (0.95, aisle), CREAM)
    s.box(u, (behind, before), (aisle, eaves), CREAM)
    long = u[1] - u[0]
    for v0, v1, way in ((before, front, 1.0), (behind, back, -1.0)):
        out = v1 + way * 0.42
        low = aisle - 0.1
        slope = (0.0, way * (spring - low), abs(out - v0))
        s.face(
            [(u[0], out, low), (u[1], out, low), (u[1], v0, spring), (u[0], v0, spring)],
            SLATES,
            slope,
        )
        edge = (0.0, way, 0.0)
        for drop, high, paint in ((0.0, 0.16, LEAD), (0.16, 0.42, SMOOTH)):
            corners = [(u[0], out, low - high), (u[1], out, low - high)]
            corners += [(u[1], out, low - drop), (u[0], out, low - drop)]
            s.face(corners, paint, edge)
    street = walls(s, u, (back, front))[0]
    street.block((0.0, long), (0.95, 1.12), 0.12, DRESSED)
    bays = 7
    for k in range(bays):
        at = long * (k + 0.5) / bays
        if k != bays // 2:
            mirror_window(street, at, 1.42, 1.32, 2.3)
    for k in range(1, bays):
        street.block(
            (long * k / bays - 0.17, long * k / bays + 0.17), (1.12, aisle - 0.4), 0.14, DRESSED
        )
    raised = walls(s, u, (behind, before))[0]
    raised.block((0.0, long), (eaves - 0.5, eaves - 0.34), 0.14, GOLD)
    raised.block((0.0, long), (eaves - 0.34, eaves), 0.28, DRESSED)
    for k in range(bays):
        round_mirror(raised, long * (k + 0.5) / bays, (spring + eaves) / 2 - 0.16, 0.62)
    _lights(s, (before, front + 0.42), (aisle - 0.1, spring))
    s.thing()
    gabled(
        s, (u[0] - 1.2, u[1] + 1.2), (behind, before), (eaves, ridge), SLATES, CREAM, 0.4, 0.0, LEAD
    )
    middle = (behind + before) / 2
    for k in range(4):
        at = u[0] + long * (k + 0.5) / 4
        chimney(s, at, middle, (ridge - 0.5, ridge + 1.75), (0.52, 0.42), SOOTY_BRICK, DRESSED, 2)
    _gate(s, u[0] + long / 2, front)


def _lights(s: Scene, v: Flat, z: Flat) -> None:
    """Panes of glass let into the slates of the hall's front aisle, over the polishing
    benches."""
    (v0, v1), (low, high) = v, z
    bays, long = 7, HALL[1] - HALL[0]
    fall = (high - low) / (v1 - v0)
    normal = (0.0, fall, 1.0)

    def spot(u: float, share: float, lift: float) -> tuple[float, float, float]:
        out = v1 + (v0 - v1) * share
        return u, out + lift * fall, low + (high - low) * share + lift

    for k in range(bays):
        if k == bays // 2:
            continue
        at = HALL[0] + long * (k + 0.5) / bays
        for half, a, b, lift, paint in (
            (0.74, 0.24, 0.80, 0.07, SMOOTH),
            (0.62, 0.28, 0.76, 0.11, PANES),
        ):
            corners = [(at - half, a), (at + half, a), (at + half, b), (at - half, b)]
            s.face([spot(x, share, lift) for x, share in corners], paint, normal)


def _gate(s: Scene, at: float, front: float) -> None:
    """The gate carts are loaded at, in a little gabled bay breaking through the aisle's eaves,
    an oval mirror in its gable."""
    s.thing()
    half, out, eaves, top = 1.75, front + 0.65, 4.7, 6.3
    s.box((at - half, at + half), (front - 2.6, out), (0.0, 0.95), STONE)
    s.box((at - half, at + half), (front - 2.6, out), (0.95, eaves), CREAM)
    wall = Wall(s, (at - half, out), (at + half, out))
    with s.placed(at, 0.0, 0.0, 90):
        gabled(
            s,
            (front - 3.4, out),
            (-half, half),
            (eaves, top),
            SLATES,
            SMOOTH,
            0.28,
            0.22,
            LEAD,
            DRESSED,
            0.30,
        )
    for edge in (0.26, 2 * half - 0.26):
        wall.block((edge - 0.24, edge + 0.24), (0.95, eaves - 0.1), 0.14, DRESSED)
        wall.block((edge - 0.3, edge + 0.3), (eaves - 0.46, eaves - 0.1), 0.2, GOLD)
    plum_door(wall, half, 0.04, 2.2, 3.7)
    round_mirror(wall, half, eaves + 0.42, 0.30, 0.36)


# The forecourt and what stands on it.


def _court(s: Scene) -> None:
    """The forecourt and the terrace round the works' end, its corners cut off as the hex's are,
    of flagstones within a kerb."""
    west, east = WEST[0] + 0.7, EAST[1] + 0.5
    end, reach, cut = EAST[1], TERRACE, 3.05
    half = (DEEP[1] - DEEP[0]) / 2
    for out, paint, z in ((0.0, KERB, 0.02), (0.4, FLAGS, 0.03)):
        a, b, front = west + out, east - out, COURT_FRONT - out
        corners = [(a, 0.0), (b, 0.0), (b, front), (a, front)]
        turned = [(end - 1.0, DOMES_AT - half + out), (reach - 2.0 - out, DOMES_AT - half + out)]
        turned += [(reach - out, DOMES_AT - cut), (reach - out, DOMES_AT + cut)]
        turned += [(reach - 2.0 - out, DOMES_AT + half - out), (end - 1.0, DOMES_AT + half - out)]
        with s.lying():
            for points in (corners, turned):
                s.face([(u, v, z) for u, v in points], paint, (0, 0, 1), (1, 0, 0))


def orange_tree(s: Scene) -> None:
    """An orange tree clipped round in a white box on feet, as in a palace's garden."""
    s.box((-0.52, 0.52), (-0.52, 0.52), (0.12, 1.0), BOX_WHITE)
    for a in (-0.5, 0.5):
        for b in (-0.5, 0.5):
            s.box((a - 0.1, a + 0.1), (b - 0.1, b + 0.1), (0.0, 1.14), BOX_WHITE.toned(0.94))
            ball(s, a, b, 1.22, 0.11, GOLD, 6)
    s.lathe([(0.95, 0.10), (1.75, 0.08)], OAK, sides=6)
    ball(s, 0.0, 0.0, 2.45, 0.88, ORANGE_LEAVES, 12)
    for k in range(9):
        turn, up = 2.4 * k, 0.42 * math.sin(1.7 * k)
        reach = 0.90 * math.cos(up)
        spot = (reach * math.cos(turn), reach * math.sin(turn), 2.45 + 0.90 * math.sin(up))
        ball(s, *spot, 0.15, ORANGES, 6)


def standing_mirror(s: Scene, wide: float, high: float) -> None:
    """A round-headed mirror in a broad gilt frame leaning back on its stand, its face to +u."""
    for side in (-1.0, 1.0):
        v = side * wide * 0.3
        s.bar((-1.15, v, 0.0), (-0.12, v, high * 0.8), 0.14, OAK)
    middle, rise, thick = wide / 2 + 0.3, wide * 0.4, 0.12
    with s.placed(lean=-7.0):
        face = Wall(s, (0.0, middle), (0.0, -middle))
        frame = opening(middle, 0.25, wide, high, rise, 0.30)
        for points, paint, out in (
            (frame, GOLD, 0.0),
            (opening(middle, 0.5, wide, high - 0.25, rise, 0.08), GOLD.toned(0.7), 0.03),
            (opening(middle, 0.55, wide, high - 0.3, rise), SILVER, 0.06),
            (ring_of(middle, high + 0.59, 0.42, 0.34, 12), GOLD.toned(1.05), 0.05),
        ):
            lay(face, points, paint, out)
        s.face([face.spot(a, z, -thick) for a, z in frame], OAK, (-1, 0, 0))
        for (a, z0), (b, z1) in itertools.pairwise([*frame, frame[0]]):
            edge = [face.spot(a, z0), face.spot(b, z1), face.spot(b, z1, -thick)]
            s.face([*edge, face.spot(a, z0, -thick)], GOLD.toned(0.8))


def plates(s: Scene, long: float, count: int) -> None:
    """Plates of mirror glass standing in a rack of oak along v, leaning back, their faces to
    +u."""
    half = long / 2
    for v in (-half, half):
        s.bar((0.5, v, 0.0), (-0.35, v, 2.1), 0.14, OAK)
        s.bar((-0.9, v, 0.0), (-0.35, v, 2.1), 0.14, OAK)
    s.box((-0.4, 0.62), (-half - 0.15, half + 0.15), (0.22, 0.38), OAK)
    s.bar((-0.35, -half - 0.2, 2.1), (-0.35, half + 0.2, 2.1), 0.13, OAK)
    each = long / count
    for k in range(count):
        wide, high = each * 0.86, (1.9, 2.25, 1.7, 2.05)[k % 4]
        at = -half + each * (k + 0.5)
        with s.placed(0.42, at, 0.38, lean=-17.0):
            for n in range(3):
                back, shift, lift = -0.11 * n, 0.05 * n, 0.06 * n
                corners = [
                    (back, wide / 2 - shift, 0.0),
                    (back, -wide / 2 - shift, 0.0),
                    (back, -wide / 2 - shift, high + lift),
                    (back, wide / 2 - shift, high + lift),
                ]
                s.face(corners, SILVER if n == 0 else GLASS_EDGE, (1, 0, 0))


def glazier(s: Scene, cap: Paint) -> None:
    """A man of the works in shirt sleeves and a long white apron, facing along u, his arms out
    in front of him."""
    with s.placed(scale=FIGURE):
        for side in (-0.1, 0.1):
            step = 0.10 if side > 0 else -0.08
            s.box((step - 0.08, step + 0.10), (side - 0.075, side + 0.075), (0.0, 0.8), IRON)
        s.box((-0.13, 0.13), (-0.21, 0.21), (0.78, 1.42), SHIRT)
        s.box((0.10, 0.19), (-0.21, 0.21), (0.36, 1.28), APRON)
        for side in (-0.27, 0.27):
            s.bar((0.0, side, 1.34), (0.34, side * 0.8, 1.06), 0.12, SHIRT)
        s.lathe([(1.42, 0.09), (1.5, 0.13), (1.64, 0.13), (1.7, 0.08)], SKIN, SKIN, sides=8)
        s.lathe([(1.62, 0.16), (1.68, 0.16), (1.78, 0.10)], cap, cap, sides=8)


def carried_mirror(s: Scene) -> None:
    """Two men carrying a gilt-framed mirror as tall as they are between them, along u, its face
    to -v."""
    for at, turn, cap in ((-1.95, 0.0, CAPS[1]), (1.95, 180.0, CAPS[0])):
        with s.placed(at, 0.0, 0.0, turn):
            glazier(s, cap)
    face, back = Wall(s, (1.5, 0.0), (-1.5, 0.0)), Wall(s, (-1.5, 0.06), (1.5, 0.06))
    for wall, paint in ((face, SILVER), (back, OAK)):
        wall.patch((0.0, wall.long), (0.75, 2.85), GOLD, 0.0)
        wall.patch((0.16, wall.long - 0.16), (0.91, 2.69), paint)


def dray_load(s: Scene) -> None:
    """Plates of mirror glass roped to a frame on a dray, leaning together either side of it."""
    long, high = 3.3, 1.95
    for side in (-1.0, 1.0):
        foot, head = side * 0.72, side * 0.16
        normal = (0.0, side, 0.3)
        for k in range(2):
            a, b = -long / 2 + k * long / 2 + 0.06, -long / 2 + (k + 1) * long / 2 - 0.06
            top = high - 0.22 * k
            slope = head + (foot - head) * (high - top) / high
            s.face(
                [(a, foot, 0.1), (b, foot, 0.1), (b, slope, top), (a, slope, top)], SILVER, normal
            )
    for u in (-long / 2 - 0.05, 0.0, long / 2 + 0.05):
        for side in (-1.0, 1.0):
            s.bar((u, side * 0.8, 0.02), (u, 0.0, high + 0.25), 0.12, OAK)
    s.bar((-long / 2 - 0.1, 0.0, high + 0.22), (long / 2 + 0.1, 0.0, high + 0.22), 0.12, OAK)


def facing(turn: float) -> float:
    """Towards the viewer, half way between how the works shows lying and standing, so what is
    turned so shows its face both ways; `turn` degrees further round."""
    return 30.0 + turn


def _life(s: Scene) -> None:
    """Who and what is about the forecourt: mirrors out in the light, one being carried, a dray
    loaded for the railway, a couple come to buy, orange trees and lamps."""
    with s.placed(-14.4, 6.9, 0.03, facing(8.0)):
        standing_mirror(s, 2.1, 3.3)
    with s.placed(-12.0, 8.0, 0.03, 168):
        lady(s, 3)
    with s.placed(-11.2, 7.1, 0.03, 186):
        gentleman(s, 0)
    with s.placed(-5.2, 6.0, 0.03, facing(4.0)):
        plates(s, 4.4, 4)
    with s.placed(0.4, 6.6, 0.03, facing(90.0)):
        carried_mirror(s)
    with s.placed(9.8, 7.5, 0.03, 2):
        dray(s, 0, dray_load)
    for u, v in ((-16.8, 5.5), (-10.7, 5.5), (8.7, 5.5), (15.1, 5.5)):
        with s.placed(u, v, 0.03):
            orange_tree(s)
    for v in (-2.75, 2.75):
        with s.placed(18.5, DOMES_AT + v, 0.03):
            orange_tree(s)
    for u, v in ((-8.6, 8.5), (16.0, 8.5)):
        with s.placed(u, v, 0.03):
            lantern(s, 3.9)


# The works whole.


def works(s: Scene) -> None:
    """The big mirror works."""
    _court(s)
    _hall(s)
    pavilion(s, WEST, DEEP, WALL_HIGH, False)
    pavilion(s, EAST, DEEP, WALL_HIGH, True)
    _life(s)


# How far from the works' middle its shadow may fall, in metres, so it stays on its half of the
# hex: across v, and along u at v = 0, SLANT less for every metre across v, as the hex's sides run.
# Standing beside track the works keeps further from the middle of the hex, and nearer its road.
# Its shadow fades out over the last FADE metres.
LYING_ROOM: Flat = (14.6, 25.3)
STANDING_ROOM: Flat = (10.9, 23.2)
SLANT, FADE = math.tan(math.pi / 6), 3.0


def big_mirror_maker() -> Sprite:
    """The big mirror works (works), lit, its shadow kept on its half of the hex."""
    s = Scene()
    s.bounce = BOUNCE
    works(s)
    room = STANDING_ROOM if ground_turn() == LAYOUT_TURNS["standing"] else LYING_ROOM
    return kept_in(drawn(lit(s, heading()), Part.WHOLE), room)


def kept_in(sprite: Sprite, room: Flat) -> Sprite:
    """The sprite with its shadow fading out before the edge of the ground it may take."""
    pixels = np.asarray(sprite.image).copy()
    shadow = (pixels[..., 3] > 0) & (pixels[..., 3] < 255) & (pixels[..., :3].max(axis=2) < 8)
    rows, cols = np.nonzero(shadow)
    k = fineness() * PIXEL_CELL_WIDTH / CELL_METRES
    x = (cols + 0.5 - sprite.anchor[0]) / k
    y = (rows + 0.5 - sprite.anchor[1]) / k / TILT
    c, n = math.cos(math.radians(heading())), math.sin(math.radians(heading()))
    along, across = np.abs(x * c + y * n), np.abs(y * c - x * n)
    aside = (room[1] - SLANT * across - along) * math.cos(math.pi / 6)
    kept = np.clip(np.minimum(room[0] - across, aside) / FADE, 0, 1)
    pixels[rows, cols, 3] = np.rint(pixels[rows, cols, 3] * kept).astype(np.uint8)
    return Sprite(Image.fromarray(pixels), sprite.anchor)
