"""Stations at their fifth and last level (railroads.ui.pixel.art.stations): the great stations of
their countries, each after a real one:

- the one built at Debrecen, Hungary, in 1902: red brick dressed in white stone, its hall behind a
  giant arched window under a steep slate roof, between two towers with tall domes of copper, its
  wings over arcades with terraces and balustrades;
- the one built at Cologne in 1894: pale stone, a hall behind a round window ringed with small
  lights under a great dome of glass, train sheds of iron and glass, and a clock tower ending in
  a copper dome and a golden crown.

Each is built with the middle of the track nearest it along v = 0 and its platform at -v."""

import itertools
import math
from collections.abc import Sequence

from railroads.ui.pixel.art.city_stations import crowd, spaced
from railroads.ui.pixel.art.harbour import GOLD, IRON, Wall, ball, flag
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff
from railroads.ui.pixel.art.station_parts import (
    EDGE_FROM_TRACK,
    FRONT,
    GRASS_GREEN,
    Platform,
    Sash,
    band,
    bench,
    bush,
    candelabra,
    chimney,
    clock_face,
    dentils,
    door,
    finial,
    flower_bed,
    lay,
    name_board,
    opening,
    platform,
    porter,
    quoins,
    sign,
    skirt,
    stacked,
    stationmaster,
    trolley,
    walls,
    window,
    yard,
)

GLASS = Paint((70, 84, 80), Stuff.GLAZED, 0.66, 1.5)
RIB = Paint((62, 70, 70), Stuff.STEEL)
FLAG = (Paint((36, 58, 92)), Paint((222, 182, 84)), Paint((36, 58, 92)))


def arc(middle: float, z: float, radius: float, steps: int = 16) -> list[Flat]:
    """The upper half of a ring round (`middle`, `z`), from its right to its left."""
    return [
        (
            middle + radius * math.cos(math.pi * k / steps),
            z + radius * math.sin(math.pi * k / steps),
        )
        for k in range(steps + 1)
    ]


def giant_window(
    wall: Wall, middle: float, low: float, spring: float, radius: float, stone: Paint, thick: float
) -> None:
    """A great arched window of iron and glass, from `low` up to its crown, in a surround of stone
    `thick` across laid in wedges."""
    out = radius + thick
    lay(wall, [(middle - out, low), (middle + out, low), *arc(middle, spring, out)], stone, 0.14)
    s = wall.s
    with s.thin():
        for k in range(1, 16):
            t = math.pi * k / 16
            a, b = radius + 0.1, out - 0.05
            wall.slant(
                (middle + a * math.cos(t), spring + a * math.sin(t)),
                (middle + b * math.cos(t), spring + b * math.sin(t)),
                0.07,
                stone.toned(0.62),
                0.16,
            )
    panes = Paint((66, 76, 82), Stuff.GLAZED, radius / 5, 0.95)
    lay(
        wall,
        [(middle - radius, low), (middle + radius, low), *arc(middle, spring, radius)],
        panes,
        0.15,
    )
    with s.thin():
        for k in range(1, 12):
            t = math.pi * k / 12
            wall.slant(
                (middle + 0.22 * radius * math.cos(t), spring + 0.22 * radius * math.sin(t)),
                (middle + radius * math.cos(t), spring + radius * math.sin(t)),
                0.11,
                RIB,
                0.18,
            )
        for share in (0.36, 0.68, 0.985):
            ring = arc(middle, spring, radius * share)
            for p, q in itertools.pairwise(ring):
                wall.slant(p, q, 0.12, RIB, 0.18)
        count = 8
        for k in range(1, count):
            at = middle - radius + 2 * radius * k / count
            wall.patch((at - 0.06, at + 0.06), (low, spring), RIB, 0.18)
        steps = max(1, round((spring - low) / 1.3))
        for k in range(steps + 1):
            z = low + (spring - low) * k / steps
            wall.patch((middle - radius, middle + radius), (z - 0.06, z + 0.06), RIB, 0.18)


def balustrade(s: Scene, a: Flat, b: Flat, z: float, stone: Paint, high: float = 1.0) -> None:
    """A balustrade of stone from `a` to `b` standing at `z`, with piers along it."""
    long = math.dist(a, b)
    turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    with s.placed(a[0], a[1], z, turn):
        s.box((0.0, long), (-0.2, 0.2), (0.0, 0.2), stone)
        s.box((0.0, long), (-0.18, 0.18), (high - 0.18, high), stone)
        piers = max(1, round(long / 3.0))
        for k in range(piers + 1):
            at = long * k / piers
            s.box((at - 0.26, at + 0.26), (-0.26, 0.26), (0.0, high + 0.14), stone)
        with s.thin():
            count = round(long / 0.46)
            for k in range(count):
                at = long * (k + 0.5) / count
                s.box((at - 0.09, at + 0.09), (-0.09, 0.09), (0.2, high - 0.18), stone.toned(0.9))


def urn(s: Scene, u: float, v: float, z: float, stone: Paint, high: float = 1.5) -> None:
    """A stone pinnacle on a parapet."""
    s.lathe(
        [
            (z, 0.26),
            (z + high * 0.3, 0.18),
            (z + high * 0.45, 0.32),
            (z + high * 0.6, 0.2),
            (z + high, 0.02),
        ],
        stone,
        at=(u, v),
        sides=8,
    )


def vault(
    s: Scene, u: Flat, v: Flat, spring: float, rise: float, paint: Paint, ends: Sequence[float] = ()
) -> None:
    """A barrel roof along u over the span `v`, its glass between ribs, with a glazed screen at each
    of the `ends`, +1 for the one at +u."""
    (u0, u1), (v0, v1) = u, v
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    ring = [
        (mid + half * math.cos(math.pi * k / 14), spring + rise * math.sin(math.pi * k / 14))
        for k in range(15)
    ]
    for (a, z0), (b, z1) in itertools.pairwise(ring):
        n = (0.0, ((a + b) / 2 - mid) / half**2, ((z0 + z1) / 2 - spring) / rise**2 + 1e-6)
        s.face([(u0, a, z0), (u1, a, z0), (u1, b, z1), (u0, b, z1)], paint, n, (1, 0, 0))
    with s.thin():
        count = max(2, round((u1 - u0) / 4.2))
        for k in range(count + 1):
            at = u0 + (u1 - u0) * k / count
            for (a, z0), (b, z1) in itertools.pairwise(ring):
                s.bar((at, a, z0 + 0.04), (at, b, z1 + 0.04), 0.24, RIB, 0.16)
        s.box(
            (u0, u1),
            (mid - 0.7, mid + 0.7),
            (spring + rise - 0.05, spring + rise + 0.45),
            RIB.toned(1.3),
        )
    for way in ends:
        at = u1 if way > 0 else u0
        s.face([(at, a, z) for a, z in ring], Paint((112, 140, 148)), (way, 0, 0))
        wall = Wall(s, (at, v1), (at, v0)) if way > 0 else Wall(s, (at, v0), (at, v1))
        with s.thin():
            for share in (0.45, 0.75, 1.0):
                part = [
                    (
                        half + half * share * math.cos(math.pi * k / 14),
                        spring + rise * share * math.sin(math.pi * k / 14),
                    )
                    for k in range(15)
                ]
                for p, q in itertools.pairwise(part):
                    wall.slant(p, q, 0.2 if share == 1.0 else 0.12, RIB, 0.06)
            for k in range(1, 10):
                a = 2 * half * k / 10
                reach = rise * math.sqrt(max(0.0, 1 - ((a - half) / half) ** 2))
                wall.patch((a - 0.06, a + 0.06), (spring, spring + reach), RIB, 0.05)


def bell_dome(
    s: Scene, u: float, v: float, z: float, radius: float, high: float, paint: Paint
) -> None:
    """A tall bell-shaped dome on eight ribs, swelling out again near its top into a cap."""
    shape = (
        (0.0, 1.0),
        (0.04, 1.07),
        (0.14, 1.03),
        (0.30, 0.92),
        (0.46, 0.80),
        (0.58, 0.73),
        (0.60, 0.84),
        (0.70, 0.83),
        (0.80, 0.68),
        (0.88, 0.42),
        (0.94, 0.15),
        (1.0, 0.04),
    )
    with s.placed(u, v, 0.0, 22.5):
        s.lathe(
            [(z + high * t, radius * r / math.cos(math.pi / 8)) for t, r in shape], paint, sides=8
        )
        with s.thin():
            for k in range(8):
                t = 2 * math.pi * k / 8
                ring = [
                    (radius * r / math.cos(math.pi / 8) + 0.05, z + high * h)
                    for h, r in shape[1:-1]
                ]
                for (a, z0), (b, z1) in itertools.pairwise(ring):
                    s.bar(
                        (a * math.cos(t), a * math.sin(t), z0),
                        (b * math.cos(t), b * math.sin(t), z1),
                        0.13,
                        paint.toned(1.16),
                    )


def palm(s: Scene, high: float = 3.4, seed: int = 0) -> None:
    """A palm in a tub."""
    s.lathe([(0.0, 0.5), (0.75, 0.6)], Paint((96, 66, 48), Stuff.BOARDS, 0.14), sides=8)
    s.lathe([(0.7, 0.16), (high, 0.11)], Paint((126, 102, 72), Stuff.TIMBER), sides=6)
    leaf = Paint((84, 124, 62))
    with s.thin():
        for k in range(11):
            t = 2 * math.pi * k / 11 + seed
            reach = 1.5 + 0.25 * ((k * 7 + seed) % 3)
            tip = high + 0.55 - 0.45 * ((k + seed) % 3)
            c, n = math.cos(t), math.sin(t)
            mid = (0.6 * reach * c, 0.6 * reach * n, high + 0.75)
            s.bar((0.0, 0.0, high), mid, 0.16, leaf.toned(0.9 + 0.05 * (k % 4)), 0.05)
            s.bar(mid, (reach * c, reach * n, tip), 0.12, leaf.toned(0.8 + 0.05 * (k % 4)), 0.05)


# The station of two copper-domed towers.

MAV_BRICK = Paint((176, 66, 52), Stuff.BRICK)
WHITE_STONE = Paint((240, 232, 210), Stuff.ASHLAR, 0.0, 0.55)
HALL_SLATE = Paint((82, 88, 90), Stuff.SLATES)
OLD_COPPER = Paint((146, 118, 70), Stuff.COPPER)
ORNATE = Sash(Paint((198, 190, 170)), (2, 3), None, 0.1, WHITE_STONE, WHITE_STONE, 0.34, 0.5)
PORTAL = Sash(Paint((90, 70, 56)), (2, 3), None, 0.1, None, WHITE_STONE, 0.42, 0.5)
ROYAL_BOARD = Paint((38, 60, 96), Stuff.LETTERS, 0.36)
MARBLE = Platform(
    Paint((182, 174, 156), Stuff.ASHLAR),
    Paint((224, 218, 202), Stuff.COPING),
    Paint((160, 152, 134), Stuff.ASHLAR),
    1.5,
    7.6,
    (-30.5, 30.5),
    Paint((240, 238, 230)),
)


def twin_towered_station(s: Scene) -> None:
    """The red and white station, its hall between two tall domed towers."""
    platform(s, MARBLE)
    front, floor = MARBLE.back, MARBLE.high
    yard(s, (-22.5, 22.5), (front - 16.0, front + 1.0), Paint((176, 164, 138), Stuff.YARD, 4.0))
    for way in (-1.0, 1.0):
        a, b = sorted((way * 15.0, way * 22.2))
        _arcaded_wing(s, (a, b), front, floor)
        a, b = sorted((way * 22.2, way * 27.4))
        _end_pavilion(s, (a, b), front, floor)
        with s.placed(way * 8.2, front - 14.4):
            _small_tower(s, floor)
    _hall(s, front, floor)
    for at in (-12.3, 12.3):
        _domed_tower(s, at, front - 1.4, floor)
    _twin_towered_life(s, floor, front)


def _arcaded_wing(s: Scene, u: Flat, front: float, floor: float) -> None:
    """A wing: an arcade to the platform, over it a terrace behind a balustrade and a floor of
    windows in white surrounds under slates."""
    s.thing()
    v = (front - 9.6, front)
    long = u[1] - u[0]
    terrace, back = floor + 6.0, front - 2.6
    s.box(u, v, (0.0, floor + 0.7), WHITE_STONE.toned(0.9))
    s.box(u, v, (floor + 0.7, terrace), MAV_BRICK, WHITE_STONE.toned(0.86))
    track, _, street, _ = walls(s, u, v)
    count = 3
    bays = spaced(long, count, 0.1)
    for wall in (track, street):
        for at in bays:
            lay(wall, opening(at, floor, 1.95, 4.5, 0.97, 0.36), WHITE_STONE, 0.04)
            window(wall, at, floor + 0.05, 1.75, 4.35, PORTAL)
        for z in (floor + 1.5, floor + 2.9):
            for at in [0.0, *(long * k / count for k in range(1, count)), long]:
                wall.patch(
                    (max(0.0, at - 0.34), min(long, at + 0.34)), (z, z + 0.3), WHITE_STONE, 0.06
                )
        wall.block((0.0, long), (terrace - 0.55, terrace), 0.3, WHITE_STONE)
    balustrade(s, (u[0], front - 0.05), (u[1], front - 0.05), terrace, WHITE_STONE)
    upper = (v[0], back)
    eaves = floor + 10.6
    s.box(u, upper, (terrace, eaves), MAV_BRICK)
    for wall in walls(s, u, upper)[::2]:
        for at in bays:
            window(wall, at, terrace + 0.9, 1.35, 2.7, ORNATE)
            lay(
                wall,
                [(at - 1.05, terrace + 3.72), (at + 1.05, terrace + 3.72), (at, terrace + 4.2)],
                WHITE_STONE,
                0.14,
            )
        wall.block((0.0, long), (eaves - 0.6, eaves), 0.35, WHITE_STONE)
        dentils(wall, (eaves - 0.85, eaves - 0.6), 0.25, WHITE_STONE, 0.6)
    s.thing()
    mid = sum(upper) / 2
    deep = (upper[1] - upper[0]) / 2
    stacked(
        s,
        sum(u) / 2,
        mid,
        [
            (eaves, long / 2, deep + 0.35),
            (eaves + 2.4, long / 2, deep - 1.1),
            (eaves + 3.4, long / 2, 0.0),
        ],
        HALL_SLATE,
    )
    for at in (u[0] + long * 0.33, u[0] + long * 0.67):
        chimney(
            s, at, mid - 1.0, (eaves + 2.2, eaves + 4.9), (0.55, 0.42), MAV_BRICK, WHITE_STONE, 2
        )


def _end_pavilion(s: Scene, u: Flat, front: float, floor: float) -> None:
    """The pavilion at a wing's end, under a mansard of slates with cresting."""
    s.thing()
    v = (front - 10.2, front + 0.5)
    eaves = floor + 11.8
    s.box(u, v, (0.0, floor + 0.7), WHITE_STONE.toned(0.9))
    s.box(u, v, (floor + 0.7, eaves), MAV_BRICK)
    sides = walls(s, u, v)
    band(sides, (floor + 5.45, floor + 6.0), 0.2, WHITE_STONE)
    band(sides, (eaves - 0.7, eaves), 0.4, WHITE_STONE)
    for wall in sides:
        quoins(wall, (floor + 0.7, eaves - 0.7), WHITE_STONE, 0.5, (0.8, 0.46))
        count = 2 if wall.long < 8 else 3
        for at in spaced(wall.long, count, 0.6):
            window(wall, at, floor + 1.2, 1.35, 3.1, ORNATE)
            window(wall, at, floor + 6.8, 1.3, 2.8, ORNATE)
            lay(
                wall,
                [(at - 1.0, floor + 9.95), (at + 1.0, floor + 9.95), (at, floor + 10.4)],
                WHITE_STONE,
                0.12,
            )
    half_u, half_v = (u[1] - u[0]) / 2, (v[1] - v[0]) / 2
    mu, mv = sum(u) / 2, sum(v) / 2
    s.thing()
    stacked(
        s,
        mu,
        mv,
        [
            (eaves, half_u + 0.3, half_v + 0.3),
            (eaves + 0.9, half_u - 0.1, half_v - 0.1),
            (eaves + 3.6, half_u - 1.0, half_v - 1.0),
            (eaves + 4.0, half_u - 1.0, half_v - 1.0),
            (eaves + 4.0, 0.0, 0.0),
        ],
        HALL_SLATE,
    )
    _cresting(
        s,
        (mu - half_u + 1.0, mu + half_u - 1.0),
        (mv - half_v + 1.0, mv + half_v - 1.0),
        eaves + 4.0,
    )
    for b in (-2.6, 2.6):
        chimney(s, mu, mv + b, (eaves + 3.0, eaves + 6.0), (0.6, 0.45), MAV_BRICK, WHITE_STONE, 2)


def _cresting(s: Scene, u: Flat, v: Flat, z: float, high: float = 0.8) -> None:
    """Iron cresting round the flat top of a roof."""
    with s.thin():
        for wall in walls(s, u, v):
            count = max(2, round(wall.long / 0.5))
            for k in range(count + 1):
                at = wall.long * k / count
                s.bar(
                    wall.spot(at, z), wall.spot(at, z + high * (1.0 if k % 2 else 0.7)), 0.07, IRON
                )
            s.bar(wall.spot(0.0, z + high * 0.5), wall.spot(wall.long, z + high * 0.5), 0.07, IRON)


def _small_tower(s: Scene, floor: float) -> None:
    """One of the low towers behind the hall, under a pointed roof."""
    s.thing()
    half, top = 1.7, floor + 18.6
    s.box((-half, half), (-half, half), (0.0, top), MAV_BRICK)
    for wall in walls(s, (-half, half), (-half, half)):
        quoins(wall, (floor + 8.0, top - 0.6), WHITE_STONE, 0.5, (0.6, 0.36))
        window(wall, half, top - 3.6, 1.0, 2.1, ORNATE)
        wall.block((-0.25, wall.long + 0.25), (top - 0.6, top), 0.3, WHITE_STONE)
    stacked(
        s,
        0.0,
        0.0,
        [
            (top, half + 0.15, half + 0.15),
            (top + 1.6, 1.25, 1.25),
            (top + 4.0, 0.4, 0.4),
            (top + 4.4, 0.5, 0.5),
            (top + 5.2, 0.0, 0.0),
        ],
        HALL_SLATE,
    )
    finial(s, 0.0, 0.0, top + 5.0, 1.4)


def _hall(s: Scene, front: float, floor: float) -> None:
    """The hall: the giant window under a baroque gable, and a steep roof with a flat crested
    top."""
    s.thing()
    u, v = (-9.6, 9.6), (front - 14.6, front + 1.5)
    eaves = floor + 14.0
    s.box(u, v, (0.0, floor + 0.9), WHITE_STONE.toned(0.9))
    s.box(u, v, (floor + 0.9, eaves), MAV_BRICK)
    track, _, street, _ = walls(s, u, v)
    for wall in (track, street):
        mid = wall.long / 2
        giant_window(wall, mid, floor + 0.1, floor + 6.6, 5.4, WHITE_STONE, 1.35)
        for at in (0.95, 2.1, 17.1, 18.25):
            wall.block((at - 0.34, at + 0.34), (floor + 0.9, eaves - 1.4), 0.3, WHITE_STONE)
            wall.block((at - 0.46, at + 0.46), (eaves - 1.4, eaves - 1.0), 0.42, WHITE_STONE)
        wall.block((0.0, wall.long), (eaves - 1.0, eaves), 0.55, WHITE_STONE)
        dentils(wall, (eaves - 1.3, eaves - 1.0), 0.4, WHITE_STONE, 0.6)
        clock_face(wall, mid, floor + 8.7, 1.25, GOLD, 0.12)
    for at in (-4.0, -2.0, 0.0, 2.0, 4.0):
        door(
            track,
            9.6 + at,
            floor + 0.05,
            1.5,
            3.1,
            Paint((98, 60, 44), Stuff.BOARDS, 0.2),
            Sash(Paint((214, 196, 160)), (2, 1)),
            0.8,
        )
    _baroque_gable(s, front + 1.5, eaves)
    s.thing()
    mid, deep = sum(v) / 2 - 0.4, (v[1] - v[0]) / 2
    stacked(
        s,
        0.0,
        mid,
        [
            (eaves, 9.7, deep + 0.1),
            (eaves + 1.0, 9.0, deep - 0.6),
            (eaves + 6.6, 5.6, deep - 3.6),
            (eaves + 7.0, 5.6, deep - 3.6),
            (eaves + 7.0, 0.0, 0.0),
        ],
        HALL_SLATE,
    )
    _cresting(s, (-5.6, 5.6), (mid - deep + 3.6, mid + deep - 3.6), eaves + 7.0, 1.1)
    s.lathe(
        [(eaves + 7.0, 0.14), (eaves + 13.0, 0.05)], Paint((236, 232, 222)), at=(0.0, mid), sides=6
    )
    flag(s, (0.08, mid, eaves + 12.9), 3.0, 1.7, FLAG)
    _marquise(s, front + 1.5, floor)


def _baroque_gable(s: Scene, face: float, eaves: float) -> None:
    """The stepped white gable over the hall's window, scrolls down its sides and a crest in a
    round-headed frame at its top."""
    s.thing()
    v = (face - 0.9, face + 0.25)
    for half, z0, z1 in ((6.4, 0.0, 0.8), (4.4, 0.8, 1.9), (2.5, 1.9, 4.3)):
        s.box((-half, half), v, (eaves + z0, eaves + z1), WHITE_STONE)
        s.box(
            (-half - 0.2, half + 0.2),
            (v[0] - 0.1, v[1] + 0.15),
            (eaves + z1 - 0.22, eaves + z1),
            WHITE_STONE.toned(1.04),
        )
    for way in (-1.0, 1.0):
        for centre, radius, z in ((5.3, 0.9, 0.8), (3.35, 0.95, 1.9)):
            ring = [
                (
                    way * centre + radius * math.cos(math.pi * k / 8),
                    eaves + z + radius * 0.9 * math.sin(math.pi * k / 8),
                )
                for k in range(9)
            ]
            s.face([(a, v[1] + 0.02, z_) for a, z_ in ring], WHITE_STONE.toned(0.95), (0, 1, 0))
        urn(s, way * 6.2, face - 0.3, eaves + 0.8, WHITE_STONE, 1.9)
        urn(s, way * 4.2, face - 0.3, eaves + 1.9, WHITE_STONE, 1.6)
    wall = Wall(s, (-2.5, face + 0.25), (2.5, face + 0.25))
    lay(
        wall,
        [(0.2, eaves + 4.3), (4.8, eaves + 4.3), *arc(2.5, eaves + 4.3, 2.3, 8)],
        WHITE_STONE,
        0.0,
    )
    s.box((-2.3, 2.3), (face - 0.8, face + 0.2), (eaves + 4.2, eaves + 4.4), WHITE_STONE)
    circle = [
        (
            2.5 + 1.35 * math.cos(2 * math.pi * k / 16),
            eaves + 3.75 + 1.35 * math.sin(2 * math.pi * k / 16),
        )
        for k in range(16)
    ]
    lay(wall, circle, GOLD.toned(0.85), 0.08)
    inner = [
        (
            2.5 + 1.1 * math.cos(2 * math.pi * k / 16),
            eaves + 3.75 + 1.1 * math.sin(2 * math.pi * k / 16),
        )
        for k in range(16)
    ]
    lay(wall, inner, Paint((120, 46, 44)), 0.11)
    with s.thin():
        wall.slant((2.5, eaves + 2.9), (2.5, eaves + 4.6), 0.2, GOLD, 0.14)
        for way in (-1.0, 1.0):
            wall.slant((2.5, eaves + 3.7), (2.5 + way * 0.85, eaves + 4.3), 0.2, GOLD, 0.14)
    urn(s, 0.0, face - 0.3, eaves + 6.5, WHITE_STONE, 2.0)


def _marquise(s: Scene, face: float, floor: float) -> None:
    """The canopy of iron and glass over the hall's doors, hung from the wall on rods."""
    s.thing()
    skirt(
        s,
        (-6.0, 6.0),
        (face - 1.0, face),
        3.0,
        (floor + 3.75, floor + 4.45),
        GLASS,
        (FRONT,),
        RIB,
        0.3,
    )
    with s.thin():
        for at in (-5.4, -1.8, 1.8, 5.4):
            s.bar((at, face + 0.1, floor + 6.8), (at, face + 2.7, floor + 3.95), 0.08, GOLD)
    sign(
        Wall(s, (-6.0, face + 3.04), (6.0, face + 3.04)),
        6.0,
        (floor + 3.3, floor + 4.05),
        5.4,
        ROYAL_BOARD,
        0.06,
    )


def _domed_tower(s: Scene, at: float, middle: float, floor: float) -> None:
    """One of the hall's two towers: four floors of brick and white stone, a balustrade with
    pinnacles and a tall dome of old copper."""
    s.thing()
    half, top = 2.75, floor + 20.4
    u, v = (at - half, at + half), (middle - half + 0.9, middle + half + 0.9)
    mv = sum(v) / 2
    s.box(u, v, (0.0, floor + 0.9), WHITE_STONE.toned(0.9))
    s.box(u, v, (floor + 0.9, top), MAV_BRICK)
    sides = walls(s, u, v)
    for z, high, out in (
        (floor + 5.6, 0.5, 0.2),
        (floor + 11.6, 0.45, 0.18),
        (floor + 15.6, 0.4, 0.16),
        (top - 0.9, 0.9, 0.5),
    ):
        band(sides, (z, z + high), out, WHITE_STONE)
    for wall in sides:
        mid = wall.long / 2
        quoins(wall, (floor + 0.9, top - 0.9), WHITE_STONE, 0.56, (1.0, 0.56))
        window(
            wall,
            mid,
            floor + 1.7,
            1.0,
            2.6,
            Sash(Paint((198, 190, 170)), (2, 2), None, 0.1, WHITE_STONE, WHITE_STONE, 0.3, 0.2),
        )
        window(wall, mid, floor + 7.0, 1.5, 3.7, ORNATE)
        wall.block((mid - 1.2, mid + 1.2), (floor + 6.6, floor + 6.9), 0.7, WHITE_STONE)
        ring = [(math.cos(2 * math.pi * k / 14), math.sin(2 * math.pi * k / 14)) for k in range(14)]
        for radius, paint, out in ((1.0, WHITE_STONE, 0.1), (0.68, Paint((58, 70, 86)), 0.13)):
            lay(wall, [(mid + radius * c, floor + 13.7 + radius * n) for c, n in ring], paint, out)
        window(wall, mid - 0.75, floor + 16.5, 0.85, 2.2, ORNATE)
        window(wall, mid + 0.75, floor + 16.5, 0.85, 2.2, ORNATE)
    s.box((u[0] - 0.5, u[1] + 0.5), (v[0] - 0.5, v[1] + 0.5), (top, top + 0.25), WHITE_STONE)
    corners = [
        (u[0] - 0.2, v[1] + 0.2),
        (u[1] + 0.2, v[1] + 0.2),
        (u[1] + 0.2, v[0] - 0.2),
        (u[0] - 0.2, v[0] - 0.2),
    ]
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        balustrade(s, a, b, top + 0.25, WHITE_STONE, 0.95)
        urn(s, a[0], a[1], top + 1.3, WHITE_STONE, 1.6)
    s.prism(
        [
            (
                at + 2.1 * math.cos(math.pi * (k + 0.5) / 4),
                mv + 2.1 * math.sin(math.pi * (k + 0.5) / 4),
            )
            for k in range(8)
        ],
        (top, top + 1.5),
        WHITE_STONE,
    )
    bell_dome(s, at, mv, top + 1.5, 2.25, 9.2, OLD_COPPER)
    finial(s, at, mv, top + 10.6, 2.0, GOLD)


def _twin_towered_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(1.8, edge - 1.4, floor, 60):
        stationmaster(s)
    for u in (-29.2, -15.0, 15.0, 29.2):
        with s.placed(u, edge - 1.5, floor):
            candelabra(s, 5.2, 4)
    for k, u in enumerate((-8.2, 8.2, -22.6, 22.6)):
        with s.placed(u, edge - (4.6 if k < 2 else 6.0), floor):
            palm(s, 3.2, k)
    for u in (-25.6, -18.9, 18.9, 25.6):
        with s.placed(u, edge - 6.5, floor):
            bench(s, 2.2, Paint((84, 108, 92), Stuff.TIMBER))
    for k, u in enumerate((-20.6, -17.2, 17.2, 20.6)):
        with s.placed(u, edge - 4.9, floor):
            flower_bed(
                s,
                2.6,
                1.3,
                (206, 54, 66) if k % 2 else (240, 210, 96),
                Paint((206, 198, 180), Stuff.COPING),
            )
    with s.placed(-10.8, edge - 1.8, floor, 6):
        trolley(s, 4)
    with s.placed(12.6, edge - 1.7, floor, 182):
        trolley(s, 4)
    with s.placed(-13.8, edge - 1.6, floor, 182):
        porter(s)
    crowd(
        s,
        floor,
        (
            (-26.4, 2.4, 60),
            (-25.0, 2.1, 130),
            (-20.4, 1.8, 70),
            (-18.8, 2.0, 120),
            (-6.2, 2.0, 50),
            (-4.8, 2.3, 110),
            (4.6, 1.9, 130),
            (6.0, 2.2, 60),
            (9.2, 2.4, 100),
            (17.4, 2.0, 140),
            (19.4, 2.2, 60),
            (21.0, 1.8, 120),
            (25.0, 2.3, 80),
            (26.6, 2.0, 150),
        ),
        1,
    )
    with s.placed(28.3, front - 2.6, 0.0, 90):
        flower_bed(s, 3.2, 1.2, (206, 54, 66), Paint((206, 198, 180), Stuff.COPING))


# The station of glass and stone with a crowned clock tower.

SANDSTONE = Paint((238, 216, 168), Stuff.ASHLAR, 0.0, 0.6)
SAND_TRIM = Paint((248, 232, 194), Stuff.ASHLAR, 0.0, 0.5)
RHINE_GLASS = Paint((84, 112, 100), Stuff.GLAZED, 0.7, 1.6)
GREEN_COPPER = Paint((122, 158, 142), Stuff.COPPER)
PLAIN = Sash(Paint((178, 168, 144)), (2, 2), None, 0.1, SAND_TRIM, SAND_TRIM, 0.26, 0.5)
LOFTY = Sash(Paint((178, 168, 144)), (3, 4), None, 0.1, SAND_TRIM, SAND_TRIM, 0.34, 0.5)
RHINE_BOARD = Paint((52, 78, 70), Stuff.LETTERS, 0.36)
BASALT = Platform(
    Paint((170, 166, 156), Stuff.ASHLAR),
    Paint((226, 220, 204), Stuff.COPING),
    Paint((150, 144, 130), Stuff.ASHLAR),
    1.5,
    7.6,
    (-30.5, 30.5),
    Paint((240, 238, 230)),
)


def crowned_tower_station(s: Scene) -> None:
    """The pale station of glass roofs, a crowned clock tower at its end along +u."""
    platform(s, BASALT)
    front, floor = BASALT.back, BASALT.high
    yard(s, (-22.5, 22.5), (front - 16.0, front + 1.0), Paint((176, 164, 138), Stuff.YARD, 4.0))
    _long_range(s, (-22.4, -9.8), front, floor, 4)
    _long_range(s, (9.8, 20.6), front, floor, 3)
    for a, b in ((-16.5, -6.0), (6.0, 16.5)):
        s.thing()
        _shed(s, (a, b), front, floor)
    _glass_hall(s, front, floor)
    _low_pavilion(s, (-27.4, -22.0), front, floor)
    _clock_tower(s, 23.8, front - 3.2, floor)
    _crowned_tower_life(s, floor, front)


def _long_range(s: Scene, u: Flat, front: float, floor: float, bays: int) -> None:
    """A range of great arched windows to the platform with small ones in pairs over them, under a
    long roof of glass."""
    s.thing()
    v = (front - 8.6, front)
    long, eaves = u[1] - u[0], floor + 9.6
    s.box(u, v, (0.0, floor + 0.7), SANDSTONE.toned(0.84))
    s.box(u, v, (floor + 0.7, eaves), SANDSTONE)
    track, _, street, _ = walls(s, u, v)
    for wall in (track, street):
        spots = spaced(long, bays, 0.2)
        for at in spots:
            window(wall, at, floor + 0.6, 2.2, 5.0, LOFTY)
            for side in (-0.72, 0.72):
                window(wall, at + side, floor + 6.9, 0.95, 1.6, PLAIN)
        for k in range(bays + 1):
            at = 0.2 + (long - 0.4) * k / bays
            wall.block(
                (max(0.0, at - 0.3), min(long, at + 0.3)),
                (floor + 0.7, eaves - 0.7),
                0.22,
                SAND_TRIM,
            )
        wall.block((0.0, long), (floor + 6.1, floor + 6.45), 0.16, SAND_TRIM)
        wall.block((0.0, long), (eaves - 0.7, eaves), 0.42, SAND_TRIM)
        dentils(wall, (eaves - 0.95, eaves - 0.7), 0.3, SAND_TRIM, 0.6)
    balustrade(s, (u[0], front + 0.1), (u[1], front + 0.1), eaves, SAND_TRIM, 0.8)
    s.thing()
    mid = sum(v) / 2
    stacked(s, sum(u) / 2, mid, [(eaves, long / 2, 4.0), (eaves + 2.6, long / 2, 1.2)], RHINE_GLASS)
    s.box(u, (mid - 1.25, mid + 1.25), (eaves + 2.55, eaves + 3.1), GREEN_COPPER)


def _shed(s: Scene, u: Flat, front: float, floor: float) -> None:
    """A great train shed behind the range: a vault of iron and glass on walls of stone, its ends
    screens of glass."""
    v = (front - 18.0, front - 8.6)
    spring = floor + 9.0
    s.box(u, v, (0.0, spring), SANDSTONE.toned(0.94))
    vault(s, u, v, spring, 8.0, RHINE_GLASS, (-1.0, 1.0))
    for end in walls(s, u, v)[1::2]:
        for at in spaced(end.long, 3, 0.5):
            window(end, at, floor + 1.0, 1.9, 5.6, LOFTY)
        end.block((0.0, end.long), (spring - 0.5, spring), 0.3, SAND_TRIM)


def _glass_hall(s: Scene, front: float, floor: float) -> None:
    """The hall: a gable round a broad arched window ringed with small round lights, between two
    domed turrets, and behind it a great dome of glass with a lantern."""
    s.thing()
    out = front + 1.4
    u, v = (-9.8, 9.8), (front - 14.0, out)
    eaves = floor + 11.0
    s.box(u, v, (0.0, floor + 0.9), SANDSTONE.toned(0.84))
    s.box(u, v, (floor + 0.9, eaves), SANDSTONE)
    track = walls(s, u, v)[0]
    mid, spring = 9.8, floor + 7.4
    # The gable follows the arch up over the walls.
    s.thing()
    over = [
        (mid + 8.6 * math.cos(math.pi * k / 16), spring + 8.3 * math.sin(math.pi * k / 16))
        for k in range(17)
    ]
    for depth in (0.0, -1.1):
        lay(
            track,
            [(mid - 8.6, spring), (mid + 8.6, spring), *over],
            SAND_TRIM if depth == 0.0 else SANDSTONE,
            depth,
        )
    for (a, z0), (b, z1) in itertools.pairwise(over):
        p, q = track.spot(a, z0, 0.35), track.spot(b, z1, 0.35)
        r, t = track.spot(b, z1, -1.2), track.spot(a, z0, -1.2)
        s.face([p, q, r, t], GREEN_COPPER, ((a + b) / 2 - mid, 0.0, (z0 + z1) / 2 - spring + 0.5))
    giant_window(track, mid, floor + 4.6, spring, 5.0, SAND_TRIM, 0.5)
    ring = [(math.cos(2 * math.pi * k / 12), math.sin(2 * math.pi * k / 12)) for k in range(12)]
    for k in range(13):
        t = math.pi * k / 12
        a, z = mid + 6.75 * math.cos(t), spring + 6.75 * math.sin(t)
        for radius, paint, lift in (
            (0.72, SANDSTONE.toned(0.9), 0.1),
            (0.52, Paint((60, 76, 92)), 0.13),
        ):
            lay(track, [(a + radius * c, z + radius * n) for c, n in ring], paint, lift)
    for at in (-4.2, -2.1, 0.0, 2.1, 4.2):
        door(
            track,
            mid + at,
            floor + 0.05,
            1.55,
            3.7,
            Paint((86, 64, 50), Stuff.BOARDS, 0.2),
            PLAIN,
            1.0,
        )
    track.block((mid - 5.8, mid + 5.8), (floor + 4.2, floor + 4.6), 0.5, SAND_TRIM)
    clock_face(track, mid, spring + 1.4, 1.2, GOLD, 0.12)
    crest = floor + 16.2
    s.box((-1.5, 1.5), (out - 0.9, out + 0.3), (crest - 0.7, crest + 1.0), SAND_TRIM)
    s.lathe(
        [(crest + 1.0, 1.3), (crest + 1.5, 1.05), (crest + 2.0, 0.3), (crest + 2.8, 0.05)],
        SAND_TRIM,
        at=(0.0, out - 0.3),
        sides=10,
    )
    for at in (-9.0, 9.0):
        _turret(s, at, out - 0.5, floor)
    _glass_dome(s, 0.0, front - 7.4, eaves)
    _rhine_marquise(s, out, floor)


def _turret(s: Scene, u: float, v: float, floor: float) -> None:
    """A slim round turret at a corner of the hall under a little dome."""
    s.thing()
    top = floor + 15.4
    s.lathe([(0.0, 1.55), (floor + 0.9, 1.5), (top, 1.4)], SANDSTONE, at=(u, v), sides=12)
    for z in (floor + 4.4, floor + 8.8, floor + 11.8):
        s.lathe([(z, 1.62), (z + 0.36, 1.62)], SAND_TRIM, at=(u, v), sides=12)
    for k in range(6):
        with s.placed(u, v, 0.0, 60 * k + 30):
            s.face(
                [
                    (1.5, -0.3, floor + 12.6),
                    (1.5, 0.3, floor + 12.6),
                    (1.5, 0.3, floor + 14.6),
                    (1.5, -0.3, floor + 14.6),
                ],
                Paint((58, 72, 88)),
                (1, 0, 0),
            )
    s.lathe(
        [
            (top, 1.8),
            (top + 0.45, 1.8),
            (top + 0.45, 1.5),
            (top + 1.3, 1.42),
            (top + 2.2, 0.95),
            (top + 2.7, 0.3),
            (top + 3.0, 0.1),
        ],
        GREEN_COPPER,
        at=(u, v),
        sides=12,
    )
    finial(s, u, v, top + 2.8, 1.8, GOLD)


def _glass_dome(s: Scene, u: float, v: float, z: float) -> None:
    """The great dome over the hall, eight sides of glass between ribs rising to a lantern."""
    s.thing()
    radius = 7.6 / math.cos(math.pi / 8)
    shape = [
        (0.0, 1.0),
        (1.2, 1.0),
        (3.6, 0.94),
        (5.8, 0.82),
        (7.6, 0.66),
        (9.0, 0.46),
        (9.8, 0.28),
    ]
    with s.placed(u, v, 0.0, 22.5):
        s.lathe([(z - 0.3, radius), (z + 1.2, radius)], SANDSTONE, sides=8)
        for (h0, r0), (h1, r1) in itertools.pairwise(shape[1:]):
            s.lathe([(z + h0, radius * r0), (z + h1, radius * r1)], RHINE_GLASS, sides=8)
        with s.thin():
            for k in range(8):
                t = 2 * math.pi * k / 8
                for (h0, r0), (h1, r1) in itertools.pairwise(shape[1:]):
                    a, b = radius * r0 + 0.06, radius * r1 + 0.06
                    s.bar(
                        (a * math.cos(t), a * math.sin(t), z + h0),
                        (b * math.cos(t), b * math.sin(t), z + h1),
                        0.3,
                        GREEN_COPPER.toned(0.8),
                        0.2,
                    )
        top = z + 9.8
        s.lathe(
            [(top - 0.1, 2.6), (top + 0.3, 2.6), (top + 0.3, 1.7), (top + 2.2, 1.6)],
            Paint((96, 120, 112), Stuff.STEEL),
            sides=8,
        )
        s.lathe(
            [
                (top + 2.2, 2.0),
                (top + 2.6, 1.9),
                (top + 3.5, 1.2),
                (top + 4.2, 0.3),
                (top + 4.6, 0.12),
            ],
            GREEN_COPPER,
            sides=8,
        )
    s.lathe([(top + 4.4, 0.16), (top + 8.4, 0.05)], GOLD, at=(u, v), sides=6)
    ball(s, u, v, top + 6.2, 0.34, GOLD, 8)


def _rhine_marquise(s: Scene, face: float, floor: float) -> None:
    s.thing()
    skirt(
        s,
        (-5.8, 5.8),
        (face - 1.0, face),
        2.7,
        (floor + 3.7, floor + 4.3),
        RHINE_GLASS,
        (FRONT,),
        RIB,
        0.3,
    )
    sign(
        Wall(s, (-5.8, face + 2.74), (5.8, face + 2.74)),
        5.8,
        (floor + 3.25, floor + 4.0),
        5.0,
        RHINE_BOARD,
        0.06,
    )


def _low_pavilion(s: Scene, u: Flat, front: float, floor: float) -> None:
    """The small domed pavilion at the far end of the range."""
    s.thing()
    v = (front - 8.8, front + 0.6)
    eaves = floor + 10.6
    s.box(u, v, (0.0, eaves), SANDSTONE)
    sides = walls(s, u, v)
    band(sides, (floor + 6.1, floor + 6.5), 0.18, SAND_TRIM)
    band(sides, (eaves - 0.7, eaves), 0.42, SAND_TRIM)
    for wall in sides:
        quoins(wall, (floor + 0.7, eaves - 0.7), SAND_TRIM, 0.5, (0.7, 0.42))
        for at in spaced(wall.long, 2 if wall.long > 7 else 1, 0.5):
            window(wall, at, floor + 0.8, 2.0, 4.6, LOFTY)
            window(wall, at, floor + 7.2, 1.3, 2.1, PLAIN)
    mu, mv = sum(u) / 2, sum(v) / 2
    a, b = (u[1] - u[0]) / 2, (v[1] - v[0]) / 2
    stacked(
        s,
        mu,
        mv,
        [
            (eaves, a + 0.1, b + 0.1),
            (eaves + 1.4, a - 0.1, b - 0.1),
            (eaves + 3.0, a * 0.74, b * 0.74),
            (eaves + 4.2, a * 0.36, b * 0.36),
            (eaves + 4.5, 0.4, 0.4),
            (eaves + 4.5, 0.0, 0.0),
        ],
        GREEN_COPPER,
    )
    finial(s, mu, mv, eaves + 4.4, 2.0, GOLD)


def _clock_tower(s: Scene, at: float, middle: float, floor: float) -> None:
    """The clock tower: a tall square shaft of stone, an eight-sided belfry with a clock to each
    side over a balcony, a dome of green copper and a golden crown."""
    s.thing()
    half, shaft = 3.6, floor + 24.0
    u, v = (at - half, at + half), (middle - half + 0.6, middle + half + 0.6)
    mv = sum(v) / 2
    s.box(
        (u[0] - 0.3, u[1] + 0.3),
        (v[0] - 0.3, v[1] + 0.3),
        (0.0, floor + 5.6),
        SANDSTONE.toned(0.94),
    )
    s.box(u, v, (floor + 5.6, shaft), SANDSTONE)
    low = walls(s, (u[0] - 0.3, u[1] + 0.3), (v[0] - 0.3, v[1] + 0.3))
    for wall in low:
        mid = wall.long / 2
        for z in (floor + 0.8, floor + 1.7, floor + 2.6, floor + 3.5, floor + 4.4):
            wall.patch((0.0, wall.long), (z, z + 0.09), SANDSTONE.toned(0.66), 0.02)
        lay(wall, opening(mid, floor, 2.2, 4.4, 1.1, 0.42), SAND_TRIM, 0.08)
        window(wall, mid, floor + 0.1, 2.0, 4.2, LOFTY)
    band(low, (floor + 5.3, floor + 5.8), 0.3, SAND_TRIM)
    sides = walls(s, u, v)
    for z, high, out in (
        (floor + 11.0, 0.4, 0.16),
        (floor + 17.0, 0.4, 0.16),
        (shaft - 0.8, 0.8, 0.5),
    ):
        band(sides, (z, z + high), out, SAND_TRIM)
    for wall in sides:
        mid = wall.long / 2
        quoins(wall, (floor + 5.8, shaft - 0.8), SAND_TRIM, 0.6, (1.2, 0.7))
        for a in (mid - 0.95, mid + 0.95):
            window(wall, a, floor + 6.9, 1.2, 3.2, PLAIN)
            window(wall, a, floor + 18.2, 1.2, 3.6, PLAIN)
        window(wall, mid, floor + 12.4, 1.1, 3.0, PLAIN)
        dentils(wall, (shaft - 1.25, shaft - 0.8), 0.4, SAND_TRIM, 0.72)
    s.box((u[0] - 0.8, u[1] + 0.8), (v[0] - 0.8, v[1] + 0.8), (shaft, shaft + 0.3), SAND_TRIM)
    corners = [
        (u[0] - 0.55, v[1] + 0.55),
        (u[1] + 0.55, v[1] + 0.55),
        (u[1] + 0.55, v[0] - 0.55),
        (u[0] - 0.55, v[0] - 0.55),
    ]
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        balustrade(s, a, b, shaft + 0.3, SAND_TRIM, 1.0)
        urn(s, a[0], a[1], shaft + 1.4, SAND_TRIM, 2.2)
    _belfry_and_crown(s, at, mv, shaft + 0.3)


def _belfry_and_crown(s: Scene, u: float, v: float, z: float) -> None:
    s.thing()
    reach = 3.05
    radius = reach / math.cos(math.pi / 8)
    belfry = z + 8.4
    with s.placed(u, v, 0.0, 22.5):
        s.lathe([(z, radius + 0.15), (z + 0.6, radius)], SAND_TRIM, sides=8)
        s.lathe([(z + 0.6, radius), (belfry, radius)], SANDSTONE, sides=8)
        for low, high, out in ((z + 3.6, 0.35, 0.2), (belfry - 0.7, 0.7, 0.55)):
            s.lathe(
                [(low, radius + out), (low + high, radius + out)], SAND_TRIM, SAND_TRIM, sides=8
            )
    side = 2 * reach * math.tan(math.pi / 8)
    for k in range(8):
        with s.placed(u, v, 0.0, 45 * k):
            wall = Wall(s, (reach, side / 2), (reach, -side / 2))
            window(wall, side / 2, z + 1.0, 1.1, 2.4, PLAIN)
            if k % 2 == 0:
                clock_face(wall, side / 2, z + 5.8, 1.28, Paint((70, 62, 54)))
            else:
                window(wall, side / 2, z + 4.5, 1.0, 2.7, PLAIN)
    shape = (
        (0.0, 1.02),
        (0.5, 1.06),
        (1.6, 0.98),
        (2.8, 0.78),
        (3.7, 0.52),
        (4.2, 0.34),
        (4.6, 0.32),
    )
    with s.placed(u, v, 0.0, 22.5):
        s.lathe([(belfry + h, radius * r) for h, r in shape], GREEN_COPPER, sides=8)
        with s.thin():
            for k in range(8):
                t = 2 * math.pi * k / 8
                for (h0, r0), (h1, r1) in itertools.pairwise(shape):
                    a, b = radius * r0 + 0.05, radius * r1 + 0.05
                    s.bar(
                        (a * math.cos(t), a * math.sin(t), belfry + h0),
                        (b * math.cos(t), b * math.sin(t), belfry + h1),
                        0.2,
                        GREEN_COPPER.toned(0.8),
                    )
    _crown(s, u, v, belfry + 4.6)


def _crown(s: Scene, u: float, v: float, z: float) -> None:
    """A golden crown: a jewelled circlet, eight arches meeting under an orb."""
    circlet = [(z, 1.2), (z + 0.2, 1.32), (z + 0.75, 1.32)]
    s.lathe(circlet, GOLD, GOLD.toned(0.5), (u, v), 16)
    for k in range(8):
        t = 2 * math.pi * k / 8
        c, n = math.cos(t), math.sin(t)
        ball(s, u + 1.32 * c, v + 1.32 * n, z + 1.0, 0.2, GOLD.toned(1.1), 6)
        ribs = [(1.28, 0.75), (1.55, 1.6), (1.35, 2.4), (0.75, 2.85), (0.1, 2.7)]
        for (a, z0), (b, z1) in itertools.pairwise(ribs):
            s.bar((u + a * c, v + a * n, z + z0), (u + b * c, v + b * n, z + z1), 0.2, GOLD)
    ball(s, u, v, z + 3.1, 0.42, GOLD, 10)
    s.box((u - 0.07, u + 0.07), (v - 0.07, v + 0.07), (z + 3.4, z + 4.4), GOLD)
    s.box((u - 0.32, u + 0.32), (v - 0.06, v + 0.06), (z + 3.95, z + 4.1), GOLD)


def _crowned_tower_life(s: Scene, floor: float, front: float) -> None:
    edge = -EDGE_FROM_TRACK
    with s.placed(2.4, edge - 1.4, floor, 60):
        stationmaster(s)
    for u in (-29.2, -14.0, 14.0, 29.2):
        with s.placed(u, edge - 1.5, floor):
            candelabra(s, 5.4, 4)
    for u in (-25.2, -19.6, -11.6, 12.4, 18.2):
        with s.placed(u, edge - 6.5, floor):
            bench(s, 2.2, Paint((84, 108, 92), Stuff.TIMBER))
    for k, u in enumerate((-16.0, -8.0, 8.0, 16.0)):
        with s.placed(u, edge - 5.2, floor):
            if k in (1, 2):
                palm(s, 3.0, k + 3)
            else:
                flower_bed(s, 2.8, 1.3, (222, 92, 120), Paint((206, 198, 180), Stuff.COPING))
    with s.placed(-12.0, edge - 1.8, floor, 4):
        trolley(s, 4)
    with s.placed(11.2, edge - 1.7, floor, 184):
        trolley(s, 4)
    with s.placed(8.4, edge - 1.5, floor, 4):
        porter(s)
    with s.placed(-22.4, edge - 4.6, floor):
        name_board(s, RHINE_BOARD, 4.0, posts=Paint((70, 84, 78), Stuff.STEEL))
    crowd(
        s,
        floor,
        (
            (-26.6, 2.0, 70),
            (-25.2, 2.3, 130),
            (-19.6, 1.9, 60),
            (-18.2, 2.2, 120),
            (-6.4, 2.0, 70),
            (-5.0, 2.3, 130),
            (-2.4, 2.6, 80),
            (5.0, 2.0, 120),
            (6.4, 2.3, 60),
            (16.6, 1.9, 80),
            (18.2, 2.2, 140),
            (22.6, 2.2, 60),
            (24.0, 2.0, 120),
            (26.6, 2.6, 100),
        ),
        2,
    )
    with s.placed(28.5, front - 1.4):
        bush(s, 1.2, GRASS_GREEN, 0)
