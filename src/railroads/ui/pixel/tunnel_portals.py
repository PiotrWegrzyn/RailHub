"""The mouth of a tunnel (railroads.ui.pixel.track_art): a portal of dressed stone at the foot of
the rock, built after that of the tunnel at Łupków in the Carpathians, of 1874: pale ashlar round an
arch of heavy voussoirs under a coping that steps up in the middle, with wing walls of rough darker
stone holding back the slope on either side. Four tracks run in through two arches beside each
other. A maglev guideway runs in high over the rails through a mouth of its own, a hood of concrete
reaching out of the rock as at the tunnels of fast railways.

A portal is a model in metres, u into the rock from the mouth, v across the track and z up from the
ground, drawn as flat shapes back to front (Face), each lit by the sun that lights the stations
(railroads.ui.pixel.track_ends). Through its arch shows the track running on into the dark."""

import itertools
import math
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel import track_ribbons
from railroads.ui.pixel.projection import RGB
from railroads.ui.pixel.track_ends import RISE, TO_VIEWER, Floats, lit

type Spot = tuple[float, float, float]
type Span = tuple[float, float]

# How far a portal on track running straight across the picture is turned towards the viewer, in
# degrees, so that its arch shows; portals on other track stand square to it.
TURNED = 24.0
# How far in front of where the rock starts the front of a portal stands and how thick it is.
FRONT, THICK = 0.7, 1.7
BACK = THICK - FRONT
# How wide the ring of voussoirs round an arch is and how many each arch has; how high the wall
# stands over the crown of its arches and how much higher its middle, as wide a share of it.
RING, VOUSSOIRS = 0.85, 13
OVER_CROWN = 2.2
ATTIC, ATTIC_WIDE = 0.8, 0.42
PARAPET = 1.9
# How thick the coping on the walls is and how far it stands out.
COPING, COPING_OUT = 0.34, 0.22
# How high the courses of the front and of the wings are and how long their stones, and how wide
# the joints between them.
ASHLAR = (0.62, 1.35)
RUBBLE = (0.55, 1.05)
JOINT = 0.035
# How far the wings run out to either side, and how high they stand there.
WING, WING_LOW = 6.2, 1.5
# How far on from a portal seen from behind the rock over its tunnel hides a train in it: past what
# shows before the portal of a car running through it.
ROCK_OVER = 9.0
# How far into the tunnel its track shows before it is lost in the dark, in how many steps that
# closes in on it, and where the track drawn outside ends, from the middle of the mouth.
SEEN_IN, DUSK_STEPS = 6.5, 14
ENDS = -0.2
SHAPE = track_ribbons.SHAPE

STONE: RGB = (190, 183, 166)
VOUSSOIR: RGB = (204, 197, 180)
STONE_JOINT: RGB = (116, 110, 99)
ROUGH: RGB = (146, 136, 120)
ROUGH_JOINT: RGB = (78, 72, 64)
CAPPED: RGB = (172, 167, 155)
DARK: RGB = (19, 17, 17)
REVEAL: RGB = (112, 106, 97)
CONCRETE: RGB = (184, 181, 172)
COLLAR: RGB = (206, 203, 194)
CONCRETE_JOINT: RGB = (148, 145, 136)


class Ribbon(NamedTuple):
    """What a strip of track is made of and where on it each of its corners lies (Face)."""

    material: int
    spots: tuple[Span, ...]


class Face(NamedTuple):
    """A flat shape of a portal: its corners in order round it, its colour, the way it faces, whether
    it is of loose stones, whether its colour is already that of its light and how solid it is; of
    the track's own strips (railroads.ui.pixel.track_ribbons) what it is made of and how many
    sleepers along the track and how many metres to its left each corner lies, its colour left to the
    graphics card; and whether it is drawn only where no graphics card draws those."""

    corners: tuple[Spot, ...]
    paint: RGB
    way: Spot
    stones: bool = False
    shaded: bool = False
    solid: float = 1.0
    ribbon: Ribbon | None = None
    flat: bool = False


OUT: Spot = (-1.0, 0.0, 0.0)
IN: Spot = (1.0, 0.0, 0.0)
UP: Spot = (0.0, 0.0, 1.0)


class Arch(NamedTuple):
    """One arch of a portal: how far from the middle of it the arch's own middle lies, half how wide
    it is, how high its crown stands and how high over where it springs."""

    middle: float
    half: float
    crown: float
    high: float

    @property
    def spring(self) -> float:
        return self.crown - self.high

    def ring(self, out: float, count: int) -> list[Span]:
        """Points of the arch `out` round it from its left to its right, v and z."""
        turns = [math.pi * (1 - k / count) for k in range(count + 1)]
        wide, high = self.half + out, self.high + out
        return [
            (self.middle + wide * math.cos(turn), self.spring + high * math.sin(turn))
            for turn in turns
        ]

    def outline(self, foot: float = SHAPE.bank_high, out: float = 0.0) -> list[Span]:
        """The whole opening, from its foot on its left, the bed of the track, to that on its right,
        or a line `out` round it."""
        ring = self.ring(out, 16)
        return [(ring[0][0], foot), *ring, (ring[-1][0], foot)]

    def wall_from(self, z: float) -> float:
        """How far from its middle the stones of the wall beside it start at this height, under the
        ring round it."""
        wide, high = self.half + RING / 2, self.high + RING / 2
        over = max(0.0, z - self.spring) / high
        return wide * math.sqrt(max(0.0, 1 - over**2))

    def stretched(self, by: float) -> Arch:
        """The arch as wide again as a portal standing askew to the track cuts it."""
        return self._replace(middle=self.middle * by, half=self.half * by)


# The arches for one, two and four tracks, how far apart tracks beside each other run through them,
# and how much wall stands beside the outer ones.
APART = 5.0
ARCHES: dict[int, tuple[tuple[Arch, ...], float]] = {
    1: ((Arch(0.0, 2.8, 6.7, 2.8),), 2.2),
    2: ((Arch(0.0, 4.9, 7.6, 4.9),), 2.7),
    4: ((Arch(-5.0, 4.45, 7.6, 4.45), Arch(5.0, 4.45, 7.6, 4.45)), 2.7),
}


class Guided(NamedTuple):
    """The beams of a maglev guideway running into a tunnel: how far right of its middle each lies,
    how high over the ground their tops are, how deep they are, half how wide and how wide their dark
    rims and the groove down their middle are; and the colours of their tops, their rims, their
    grooves and their sides."""

    lanes: tuple[float, ...]
    top: float
    depth: float
    half: float
    rim: float
    groove: float
    paints: tuple[RGB, RGB, RGB, RGB]


# The mouths for one and two beams: half how wide each is, and how high its crown stands over them
# and over where it springs; and how much concrete there is beside and over it.
HOODS: dict[int, tuple[float, float, float]] = {1: (3.4, 6.0, 3.1), 2: (5.9, 6.4, 4.2)}
HOOD_WALL, HOOD_OVER = 1.3, 1.1
# How high the rock over a tunnel rises for each metre into it, facing the viewer and seen from
# behind (railroads.ui.pixel.relief.CLIFF, SHOULDER), and how far into it a hood seen from behind
# reaches; how high a pour of its concrete is and how wide the collar round its mouth.
ROCK, ROCK_BEHIND = 3.0, 1.4
HOOD_LONG = 9.0
POUR, COLLAR_WIDE = 2.4, 0.55


def room(tracks: int) -> float:
    """How far the middle of the outermost of these tracks lies from the side of its arch."""
    arches, _ = ARCHES[tracks]
    return arches[0].half - (APART / 2 if tracks > 1 else 0.0)


def _tone(paint: RGB, *place: int) -> RGB:
    """A stone's own shade of a colour, by its place."""
    key = 7
    for number in place:
        key = (key * 1000003 + number * 73856093) & 0x7FFFFFFF
    share = ((key >> 7) & 0xFFFF) / 0xFFFF
    factor = 0.87 + 0.22 * share
    warm = ((key >> 3) & 0xFF) / 0xFF - 0.5
    r, g, b = paint
    return (
        min(255, round(r * factor * (1 + 0.04 * warm))),
        min(255, round(g * factor)),
        min(255, round(b * factor * (1 - 0.06 * warm))),
    )


def _plate(points: Iterable[Span], paint: RGB, u: float = -FRONT, way: Spot = OUT) -> Face:
    """A shape on the front of the portal, or where else along the track its `u` says, its corners v
    and z."""
    return Face(tuple((u, v, z) for v, z in points), paint, way)


def _laid(
    rows: Iterable[tuple[int, float, float, float, float, float, float]], made: tuple[float, RGB]
) -> Iterator[Face]:
    """The stones of courses, each its number, its foot and its head and where it starts and ends
    along each, as long as `made` says and of its colour."""
    long, paint = made
    for row, foot, head, a0, b0, a1, b1 in rows:
        count = max(1, round((b0 - a0) / long))
        edges = [0.0]
        for k in range(count - 1):
            wander = ((row * 37 + k * 91) % 17 / 17 - 0.5) * 0.5
            edges.append((k + 1 + wander + 0.25 * (row % 2) - 0.125) / count)
        edges.append(1.0)
        for k in range(count):
            p, q = edges[k], edges[k + 1]
            low = (a0 + (b0 - a0) * p + JOINT, a0 + (b0 - a0) * q - JOINT)
            high = (a1 + (b1 - a1) * p + JOINT, a1 + (b1 - a1) * q - JOINT)
            if low[1] <= low[0] and high[1] <= high[0]:
                continue
            points = [
                (low[0], foot + JOINT),
                (low[1], foot + JOINT),
                (high[1], head - JOINT),
                (high[0], head - JOINT),
            ]
            yield _plate(points, _tone(paint, row, k, round(a0 * 10)))


def _clear_of(arches: tuple[Arch, ...], half: float, z: float) -> list[Span]:
    """Where along the front at this height there is wall between and beside the arches."""
    spans, start = [], -half
    for arch in arches:
        reach = arch.wall_from(z)
        spans.append((start, arch.middle - reach))
        start = arch.middle + reach
    return [*spans, (start, half)]


def _front(arches: tuple[Arch, ...], half: float, attic: float) -> Iterator[Face]:
    """The wall of dressed stone round the arches, with its voussoirs, and the coping on it, stepping
    up over the `attic` metres either side of its middle."""
    top = arches[0].crown + OVER_CROWN
    high, long = ASHLAR
    count = round(top / high)
    for side in _sides(arches, half, (0.0, top)):
        yield _plate(side, STONE_JOINT)
    for row in range(count):
        foot, head = top * row / count, top * (row + 1) / count
        # Beside each arch the stones run up to the ring of voussoirs, which hides their ends.
        low, up = _clear_of(arches, half, foot), _clear_of(arches, half, head)
        rows = [
            (row, foot, head, a0, b0, a1, b1) for (a0, b0), (a1, b1) in zip(low, up, strict=True)
        ]
        yield from _laid(rows, (long, STONE))
    if attic:
        yield _plate(_square((-attic, attic), (top, top + ATTIC)), STONE_JOINT)
        yield from _laid([(count, top, top + ATTIC, -attic, attic, -attic, attic)], (long, STONE))
    for arch in arches:
        inner, outer = arch.ring(0.0, VOUSSOIRS), arch.ring(RING, VOUSSOIRS)
        near, far = arch.ring(0.0, 24), arch.ring(RING + 0.05, 24)
        for k in range(24):
            yield _plate((near[k], near[k + 1], far[k + 1], far[k]), STONE_JOINT)
        for k in range(VOUSSOIRS):
            key = k == VOUSSOIRS // 2
            a, b, c, d = inner[k], inner[k + 1], outer[k + 1], outer[k]
            if key:
                c, d = ((v + (v - arch.middle) * 0.1, z + 0.45) for v, z in (c, d))
            middle = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            stone = [_towards(point, middle, JOINT * 1.6) for point in (a, b, c, d)]
            yield _plate(stone, _tone(VOUSSOIR, k, 5), -FRONT - 0.1)
        for side in (-1.0, 1.0):
            jambs = max(2, round(arch.spring / 0.8))
            for k in range(jambs):
                foot, head = arch.spring * k / jambs, arch.spring * (k + 1) / jambs
                near = arch.middle + side * arch.half
                far = near + side * (RING + (0.25 if k % 2 else -0.1))
                a, b = sorted((near, far))
                points = [
                    (a + JOINT, foot + JOINT),
                    (b - JOINT, foot + JOINT),
                    (b - JOINT, head - JOINT),
                    (a + JOINT, head - JOINT),
                ]
                yield _plate(points, _tone(VOUSSOIR, k, round(side), 3), -FRONT - 0.1)
    yield from _ends(-half, half, arches[0].crown, top, STONE)
    if not attic:
        yield from _coping((-half - COPING_OUT, top), (half + COPING_OUT, top))
        return
    yield from _ends(-attic, attic, top, top + ATTIC, STONE)
    for v0, v1, z in ((-half, -attic, top), (attic, half, top), (-attic, attic, top + ATTIC)):
        yield from _coping(
            (v0 - (COPING_OUT if v0 != attic else 0), z),
            (v1 + (COPING_OUT if v1 != -attic else 0), z),
        )


def _ends(v0: float, v1: float, foot: float, head: float, paint: RGB) -> Iterator[Face]:
    """The two ends of a wall from `v0` to `v1`, as far as they stand free of what is beside them."""
    for v, way in ((v0, -1.0), (v1, 1.0)):
        corners = tuple((u, v, z) for u, z in _square((-FRONT, BACK), (foot, head)))
        yield Face(corners, paint, (0.0, way, 0.0))


def _square(across: Span, up: Span) -> list[Span]:
    (a, b), (low, high) = across, up
    return [(a, low), (b, low), (b, high), (a, high)]


def _back(arches: tuple[Arch, ...], half: float, attic: float) -> Iterator[Face]:
    """The front from behind, as it shows over the rock of a tunnel running in towards the viewer:
    rough stone, and the parapet over the arches dressed as on its face."""
    top = arches[0].crown + OVER_CROWN
    walls = [
        (0, half, 0.0, top - PARAPET, (RUBBLE, ROUGH, ROUGH_JOINT)),
        (30, half, top - PARAPET, top, (ASHLAR, STONE, STONE_JOINT)),
    ]
    if attic:
        walls.append((40, attic, top, top + ATTIC, (ASHLAR, STONE, STONE_JOINT)))
    for first, wide, foot, head, ((course, long), paint, joint) in walls:
        yield _plate(_square((-wide, wide), (foot, head)), joint, BACK, IN)
        count = max(1, round((head - foot) / course))
        edges = [foot + (head - foot) * k / count for k in range(count + 1)]
        rows = [
            (first + k, low, up, -wide, wide, -wide, wide)
            for k, (low, up) in enumerate(itertools.pairwise(edges))
        ]
        for face in _laid(rows, (long, paint)):
            yield _plate([(v, z) for _, v, z in face.corners], face.paint, BACK, IN)


def _covered(
    arches: tuple[Arch, ...], half: float, attic: float, high: float
) -> Iterator[list[Spot]]:
    """What the walls cover as seen from behind: from their foot on that side up to the far edge of
    the coping on them, the front, its middle and the wings; and the rock over the tunnel."""
    top = arches[0].crown + OVER_CROWN
    far, near = half - 0.5 + WING, half - 0.5
    under = BACK + ROCK_OVER
    yield [(BACK, -half, 0.0), (BACK, half, 0.0), (under, half, 0.0), (under, -half, 0.0)]
    for (a, b), (low, up) in (
        ((-half, half), (top, top)),
        ((-attic, attic), (top + ATTIC, top + ATTIC)),
        ((-far, -near), (WING_LOW, high)),
        ((near, far), (high, WING_LOW)),
    ):
        over = -FRONT - COPING_OUT
        yield [
            (BACK, a, 0.0),
            (BACK, b, 0.0),
            (over, b, up + COPING),
            (over, a, low + COPING),
        ]


def _towards(point: Span, middle: Span, by: float) -> Span:
    dv, dz = middle[0] - point[0], middle[1] - point[1]
    far = math.hypot(dv, dz) or 1.0
    return point[0] + dv / far * by, point[1] + dz / far * by


def _sides(arches: tuple[Arch, ...], half: float, up: Span) -> list[list[Span]]:
    """A front from its foot `up` to its top without its arches, in shapes with no holes: what stands
    beside each arch, and what stands over it in strips from one point of its ring to the next."""
    foot, top = up
    shapes, start = [], -half
    for k, arch in enumerate(arches):
        ring = arch.ring(0.0, 16)
        stop = half if k == len(arches) - 1 else (arch.middle + arches[k + 1].middle) / 2
        shapes.append(
            [
                (start, foot),
                (arch.middle - arch.half, foot),
                (arch.middle - arch.half, top),
                (start, top),
            ]
        )
        shapes.append(
            [
                (arch.middle + arch.half, foot),
                (stop, foot),
                (stop, top),
                (arch.middle + arch.half, top),
            ]
        )
        shapes += [[a, b, (b[0], top), (a[0], top)] for a, b in itertools.pairwise(ring)]
        start = stop
    return shapes


def _coping(a: Span, b: Span) -> Iterator[Face]:
    """A coping along the top of a wall between two points of it, v and z: the shade under it, its
    top and its front."""
    u0, u1 = -FRONT - COPING_OUT, BACK + COPING_OUT
    (av, az), (bv, bz) = a, b
    yield _plate([(av, az - 0.3), (bv, bz - 0.3), (bv, bz), (av, az)], _shade(STONE, 0.66))
    over = (
        (u0, av, az + COPING),
        (u0, bv, bz + COPING),
        (u1, bv, bz + COPING),
        (u1, av, az + COPING),
    )
    length = math.hypot(bv - av, bz - az)
    count = max(1, round(length / 1.6))
    yield Face(over, _shade(CAPPED, 0.7), (0.0, (az - bz) / length, (bv - av) / length))
    yield Face(
        ((u0, av, az), (u0, bv, bz), (u0, bv, bz + COPING), (u0, av, az + COPING)),
        _shade(CAPPED, 0.7),
        OUT,
    )
    behind = ((u1, av, az), (u1, bv, bz), (u1, bv, bz + COPING), (u1, av, az + COPING))
    yield Face(behind, CAPPED, IN)
    for k in range(count):
        p, q = k / count + JOINT / length, (k + 1) / count - JOINT / length
        (pv, pz), (qv, qz) = ((av + (bv - av) * t, az + (bz - az) * t + COPING) for t in (p, q))
        paint = _tone(CAPPED, k, round(av * 10), 9)
        top = ((u0, pv, pz), (u0, qv, qz), (u1, qv, qz), (u1, pv, pz))
        yield Face(top, _shade(paint, 1.12), (0.0, (az - bz) / length, (bv - av) / length))
        front = ((u0, pv, pz - COPING), (u0, qv, qz - COPING), (u0, qv, qz), (u0, pv, pz))
        yield Face(front, paint, OUT)


def _shade(paint: RGB, by: float) -> RGB:
    r, g, b = (min(255, round(c * by)) for c in paint)
    return r, g, b


def _wings(half: float, high: float, u: float, way: Spot) -> Iterator[Face]:
    """The walls of rough stone on either side, sloping down away from the front, seen on their face
    at `u` along the track that looks this way."""
    course, long = RUBBLE
    count = round(high / course)
    for side in (-1, 1):
        near, far = side * (half - 0.5), side * (half - 0.5 + WING)

        def ends(z: float, near: float = near, far: float = far) -> Span:
            """Where the wall starts and ends at this height."""
            low, up = sorted((near, near + (far - near) * min(1.0, (high - z) / (high - WING_LOW))))
            return low, up

        yield _plate([(near, 0.0), (far, 0.0), (far, WING_LOW), (near, high)], ROUGH_JOINT, u, way)
        edges = [high * k / count for k in range(count + 1)]
        rows = [
            (k + 40 * (side + 2), foot, head, *ends(foot), *ends(head))
            for k, (foot, head) in enumerate(itertools.pairwise(edges))
        ]
        for face in _laid(rows, (long, ROUGH)):
            yield _plate([(v, z) for _, v, z in face.corners], face.paint, u, way)
        yield from _ends(far, far, 0.0, WING_LOW, ROUGH)
        yield from _coping(*sorted(((near, high), (far, WING_LOW))))


def _inside(ring: list[Span]) -> Iterator[Face]:
    """The dark behind an opening of this outline, and its sides and its vault as far as light
    falls."""
    yield _plate(ring, DARK)
    for depth, (u0, u1) in enumerate(((-FRONT, 0.5), (0.5, 1.7), (1.7, 3.0))):
        paint = _shade(REVEAL, (0.8, 0.5, 0.3)[depth])
        for (av, az), (bv, bz) in itertools.pairwise(ring):
            far = math.hypot(bv - av, bz - az) or 1.0
            way = (0.0, (bz - az) / far, -(bv - av) / far)
            yield Face(((u0, av, az), (u0, bv, bz), (u1, bv, bz), (u1, av, az)), paint, way)


class Plane(NamedTuple):
    """Where the front of a portal cuts track running into it: how far along the track on the middle
    of it, and how much further for each metre across."""

    at: float
    lean: float

    def along(self, v: float) -> float:
        return self.at + self.lean * v


def _run(
    across: Span,
    up: Span,
    plane: Plane,
    inside: bool,
    made: tuple[RGB, float, bool],
    way: Spot = UP,
) -> Iterator[Face]:
    """A flat strip of what runs into a tunnel, between two lines along it each so far across and so
    high: from where it ends outside to the front of the portal, or on from there `inside` into the
    dark; `made` of a colour, as bright as that says, and whether of loose stones."""
    paint, bright, stones = made
    (v0, v1), (z0, z1) = across, up
    ends = plane.along(v0), plane.along(v1)
    if not inside:
        if max(ends) > ENDS:
            corners = (ENDS, v0, z0), (ENDS, v1, z1), (max(ends), v1, z1), (max(ends), v0, z0)
            yield Face(corners, _dim(paint, 1.0), way, stones)
        return
    steps = 8
    for k in range(steps):
        (a0, a1), (b0, b1) = ([end + SEEN_IN * at / steps for end in ends] for at in (k, k + 1))
        corners = (a0, v0, z0), (a1, v1, z1), (b1, v1, z1), (b0, v0, z0)
        yield Face(corners, _dim(paint, bright * (1 - (k + 0.5) / steps) ** 1.7), way, stones)


def _strip(
    across: Span, up: Span, spots: Span, plane: Plane, inside: bool, material: int
) -> Iterator[Face]:
    """A strip of the track's own between two lines along it each so far across and so high, which
    lie as far to the left of it as `spots` says, as _run lays it: the graphics card draws it just
    as it does the track running up to it, so the two are one."""
    (v0, v1), (z0, z1), (s0, s1) = across, up, spots
    ends = plane.along(v0), plane.along(v1)
    first, last = (ends, [end + SEEN_IN for end in ends]) if inside else ((0.0, 0.0), ends)
    if max(last) <= max(first):
        return
    starts, stops = first, [max(a, b) for a, b in zip(first, last, strict=True)]
    corners = (starts[0], v0, z0), (starts[1], v1, z1), (stops[1], v1, z1), (stops[0], v0, z0)
    sides = s0, s1, s1, s0
    at = tuple((u / track_ribbons.APART, s) for (u, _, _), s in zip(corners, sides, strict=True))
    yield Face(corners, DARK, UP, shaded=True, ribbon=Ribbon(material, at))


def _ribbons(
    lanes: tuple[float, ...], arches: tuple[Arch, ...], plane: Plane, inside: bool
) -> Iterator[Face]:
    """The track of these lanes as the graphics card draws it, its ballast filling the arches
    `inside` and lying there in a dark that closes in on it."""
    made, bed = track_ribbons, SHAPE.bank_high
    reach, level = SHAPE.bank_top, (bed, bed)
    if inside:
        # Plain ballast, as between the rails and the ends of the sleepers.
        for arch in arches:
            wide = arch.middle - arch.half, arch.middle + arch.half
            yield from _strip(wide, level, (1.0, 1.4), plane, inside, made.BED)
    else:
        for v, side in ((lanes[0], -1.0), (lanes[-1], 1.0)):
            for (a, b), up in (
                ((reach, SHAPE.bank_foot), (bed, 0.0)),
                ((SHAPE.bank_foot, SHAPE.apron), (0.0, 0.0)),
            ):
                spots = side * a, side * b
                yield from _strip((v + spots[0], v + spots[1]), up, spots, plane, inside, made.BANK)
        for a, b in itertools.pairwise(lanes):
            gap = a + reach - 0.1, b - reach + 0.1
            spots = reach, reach + gap[1] - gap[0]
            yield from _strip(gap, level, spots, plane, inside, made.BED)
    for material, wide in (
        (made.BED, reach),
        (made.SLEEPERS, made.SLEEPERS_REACH),
        (made.RAIL_SHADE, made.RAILS_REACH),
        (made.RAILS, made.RAILS_REACH),
    ):
        for v in lanes:
            yield from _strip((v - wide, v + wide), level, (-wide, wide), plane, inside, material)
    if not inside:
        return
    for arch in arches:
        v0, v1 = arch.middle - arch.half, arch.middle + arch.half
        for k in range(DUSK_STEPS):
            (a0, a1), (b0, b1) = (
                [plane.along(v) + SEEN_IN * at / DUSK_STEPS for v in (v0, v1)] for at in (k, k + 1)
            )
            corners = (a0, v0, bed), (a1, v1, bed), (b1, v1, bed), (b0, v0, bed)
            dark = 1 - (1 - (k + 0.5) / DUSK_STEPS) ** 1.7
            yield Face(corners, DARK, UP, shaded=True, solid=dark)


def _track(lanes: tuple[float, ...], plane: Plane, inside: bool) -> Iterator[Face]:
    """The track of these lanes in flat shapes, outside its tunnel or `inside` (_run)."""
    bed, top = SHAPE.bank_high, SHAPE.bank_high + SHAPE.sleeper_high
    colours = track_ribbons.COLOURS
    for half, z, bright in ((SHAPE.bank_foot, 0.1, 0.7), (SHAPE.bank_top, bed, 0.8)):
        for v in lanes:
            made = colours.ballast, bright, True
            yield from _run((v - half, v + half), (z, z), plane, inside, made)
    furthest = max(plane.along(v) for v in lanes) + SEEN_IN
    long, half = SHAPE.sleeper_long / 2, SHAPE.sleeper_wide / 2
    for k in range(int((furthest - ENDS) / track_ribbons.APART)):
        u = ENDS + (k + 0.5) * track_ribbons.APART
        for v in lanes:
            behind = (u - plane.along(v)) / SEEN_IN
            if not (0 <= behind < 1 if inside else behind < 0.1):
                continue
            light = 0.85 * (1 - behind) ** 1.7 if inside else 1.0
            corners = (u - half, v - long, top), (u - half, v + long, top)
            corners += (u + half, v + long, top), (u + half, v - long, top)
            yield Face(corners, _dim(colours.sleeper, light), UP)
    rail = top + SHAPE.rail_high
    for wide, paint in ((SHAPE.rail_foot, colours.rust), (SHAPE.rail_head, colours.shine)):
        for v in lanes:
            for middle in (v - SHAPE.gauge / 2, v + SHAPE.gauge / 2):
                across = middle - wide / 2, middle + wide / 2
                yield from _run(across, (rail, rail), plane, inside, (paint, 0.8, False))


def _laid_track(
    lanes: tuple[float, ...], arches: tuple[Arch, ...], plane: Plane, inside: bool
) -> Iterator[Face]:
    """The track of these lanes both as flat shapes and as the graphics card draws it."""
    for face in _track(lanes, plane, inside):
        yield face._replace(flat=True)
    yield from _ribbons(lanes, arches, plane, inside)


def _beams(guided: Guided, plane: Plane, inside: bool) -> Iterator[Face]:
    """The beams of a maglev guideway, outside its tunnel or `inside` (_run)."""
    top, rim, groove, side = guided.paints
    foot = guided.top - guided.depth
    for v in guided.lanes:
        strips = [
            ((v - half, v + half), (guided.top, guided.top), paint, UP)
            for half, paint in (
                (guided.half, rim),
                (guided.half - guided.rim, top),
                (guided.groove / 2, groove),
            )
        ]
        for way in (-1.0, 1.0):
            edge = v + way * guided.half
            strips.insert(0, ((edge, edge), (foot, guided.top), side, (0.0, way, 0.0)))
        for across, up, paint, way in strips:
            for face in _run(across, up, plane, inside, (paint, 0.8, False), way):
                yield face._replace(shaded=True)


@dataclass(frozen=True)
class _Hood:
    """The concrete mouth of a guideway's tunnel: the arch of its opening and how high the foot of
    that and of its walls is, half how wide it is and how high, how far into the rock it reaches and
    how high that rises there for each metre."""

    arch: Arch
    floor: float
    foot: float
    half: float
    head: float
    long: float
    rock: float

    @classmethod
    def over(cls, guided: Guided, foot: float, stretch: float, behind: bool) -> _Hood:
        """The hood for these beams, its walls standing on what is `foot` metres high, facing the
        viewer or seen from `behind`."""
        half, crown, high = HOODS[len(guided.lanes)]
        arch = Arch(0.0, half, guided.top + crown, high).stretched(stretch)
        head = arch.crown + HOOD_OVER
        long, rock = (HOOD_LONG, ROCK_BEHIND) if behind else (head / ROCK, ROCK)
        floor = guided.top - guided.depth
        return cls(arch, floor, foot, arch.half + HOOD_WALL, head, long, rock)

    def opening(self) -> list[Span]:
        return self.arch.outline(self.floor)

    def walls(self) -> Iterator[Face]:
        """Its front round the opening, poured course by course, its two sides and its back as far as
        they stand out of the rock, and its roof."""
        half, head, long = self.half, self.head, self.long
        low = min(head, long * self.rock)
        for side, way in ((-half, -1.0), (half, 1.0)):
            corners = (-FRONT, side, self.foot), (self.foot / self.rock, side, self.foot)
            corners += (long, side, low), (long, side, head), (-FRONT, side, head)
            yield Face(corners, CONCRETE, (0.0, way, 0.0))
        yield _plate(_square((-half, half), (0.0, head)), CONCRETE, long, IN)
        for shape in _sides((self.arch,), half, (self.foot, head)):
            yield _plate(shape, CONCRETE)
        if self.floor > self.foot:
            under = _square((-self.arch.half, self.arch.half), (self.foot, self.floor))
            yield _plate(under, CONCRETE)
        for k in range(1, math.ceil((head - self.foot) / POUR)):
            z = self.foot + k * POUR
            beside = _clear_of((self.arch,), half, z) if z > self.floor else [(-half, half)]
            for across in beside:
                yield _plate(_square(across, (z - JOINT, z + JOINT)), CONCRETE_JOINT)
        yield from self._roof()

    def collar(self) -> Iterator[Face]:
        """The smooth rim round its opening."""
        inner = self.opening()
        outer = self.arch.outline(self.floor, COLLAR_WIDE)
        for (a, b), (c, d) in zip(
            itertools.pairwise(inner), itertools.pairwise(outer), strict=True
        ):
            yield _plate((a, b, d, c), COLLAR, -FRONT - 0.15)

    def _roof(self) -> Iterator[Face]:
        out, top, wide = -FRONT - COPING_OUT, self.head + COPING, self.half + COPING_OUT
        shade = _square((-self.half, self.half), (self.head - 0.3, self.head))
        yield _plate(shade, _shade(CONCRETE, 0.7))
        yield _plate(_square((-wide, wide), (self.head, top)), COLLAR, out)
        yield _plate(_square((-wide, wide), (self.head, top)), COLLAR, self.long, IN)
        for side, way in ((-wide, -1.0), (wide, 1.0)):
            corners = tuple((u, side, z) for u, z in _square((out, self.long), (self.head, top)))
            yield Face(corners, COLLAR, (0.0, way, 0.0))
        for k in range(count := max(1, round((self.long - out) / POUR))):
            u0, u1 = (out + (self.long - out) * at / count for at in (k, k + 1))
            corners = (u0, -wide, top), (u0, wide, top), (u1, wide, top), (u1, -wide, top)
            yield Face(corners, _shade(CONCRETE_JOINT, 0.9), UP)
            u1 -= 2 * JOINT
            corners = (u0, -wide, top), (u0, wide, top), (u1, wide, top), (u1, -wide, top)
            yield Face(corners, _shade(_tone(CONCRETE, k, 11), 0.9), UP)

    def covered(self) -> Iterator[list[Spot]]:
        """What it covers as seen from behind: its front from the foot of the mouth up, its roof and
        its back, and its sides between them."""
        out, top, wide = -FRONT - COPING_OUT, self.head + COPING, self.half + COPING_OUT
        for u in (out, self.long):
            yield [(u, -wide, 0.0), (u, wide, 0.0), (u, wide, top), (u, -wide, top)]
        yield [(self.long, -wide, top), (self.long, wide, top), (out, wide, top), (out, -wide, top)]
        for side in (-wide, wide):
            yield [
                (self.long, side, 0.0),
                (self.long, side, top),
                (out, side, top),
                (out, side, 0.0),
            ]


def _dim(paint: RGB, share: float) -> RGB:
    r, g, b = (round(d + (c - d) * share) for c, d in zip(paint, DARK, strict=True))
    return r, g, b


class Shape(NamedTuple):
    """A shape of a portal as drawn (Face): the places of its corners (Drawn), its colour and how
    solid it is, whether it is of loose stones, what it is made of if it is a strip of track, and
    whether it is drawn only where no graphics card draws those."""

    places: range
    colour: tuple[int, int, int, int]
    stones: bool
    material: int | None
    flat: bool


@dataclass(frozen=True, eq=False)
class Drawn:
    """Shapes of a portal as the viewer sees them, in metres on the picture from the middle of its
    foot: their corners, a row each, x and y and, on strips of track, where on it they lie
    (Ribbon); and the shapes themselves, back to front."""

    corners: Floats
    shapes: tuple[Shape, ...]


@dataclass(frozen=True, eq=False)
class Stood:
    """A portal seen from the viewer: the mouth of its track, and the hood over that of a maglev
    guideway; how far down the picture its foot runs for each metre across; and, of one seen from
    behind, the shapes its walls cover, four corners each, for trains running into it to be drawn
    behind them."""

    track: Drawn
    hood: Drawn
    slope: float
    hiding: tuple[tuple[Span, ...], ...] = ()


def facing(gx: float, gy: float) -> tuple[float, float]:
    """The way into the rock a portal stands facing, for track running in the way (`gx`, `gy`) over
    the ground, x across the picture and y towards the viewer: the track's own, TURNED towards the
    viewer where that runs straight across the picture."""
    if abs(gy) > 0.3:
        return gx, gy
    turn = math.radians(TURNED)
    return math.copysign(math.cos(turn), gx), -math.sin(turn)


def plane(gx: float, gy: float) -> Plane:
    """Where the front of the portal cuts track running in the way (`gx`, `gy`)."""
    into = facing(gx, gy)
    square = gx * into[0] + gy * into[1]
    return Plane(-FRONT / square, (gy * into[0] - gx * into[1]) / square)


def shows_until(v: float, high: float, tracks: int, way: Span) -> float:
    """How many metres past the middle of the mouth what runs in this `way` beside `tracks`, so far
    right of their middle and so `high`, still shows: up to the front of the portal, or as far as
    the coping on one seen from behind covers it."""
    gx, gy = way
    until = plane(gx, gy).along(v)
    if facing(gx, gy)[1] <= 0:
        return until
    arches, beside = ARCHES[tracks]
    half = arches[-1].middle + arches[-1].half + beside
    top = arches[0].crown + OVER_CROWN + COPING
    # Where it goes down behind the coping in the picture is further along that than right over it.
    per_metre = RISE * gy / TILT
    covered = max(0.0, top - high) * per_metre
    if abs(v + covered * gx / gy) < half * ATTIC_WIDE:
        covered += ATTIC * per_metre
    # Up onto the edge of the coping, so that no gap shows before it.
    return until - covered + 2 * COPING


# Faces of a portal with the way the u of their corners runs, and the openings they show through, if
# only there.
type Part = tuple[Span, Iterable[Face], list[list[Span]] | None]


@lru_cache(64)
def stood(lanes: tuple[float, ...], gx: float, gy: float, guided: Guided | None = None) -> Stood:
    """The mouth of a tunnel whose tracks lie `lanes` metres right of its middle and run in the way
    (`gx`, `gy`), none if only a maglev guideway runs in, `guided`."""
    into = facing(gx, gy)
    square = gx * into[0] + gy * into[1]
    front = plane(gx, gy)
    behind = into[1] > 0
    parts: list[Part] = []
    over: list[Part] = []
    hiding: list[list[Spot]] = []
    foot = 0.0
    if lanes:
        arches, beside = ARCHES[min((count for count in ARCHES if count >= len(lanes)), default=4)]
        arches = tuple(arch.stretched(1 / square) for arch in arches)
        half = arches[-1].middle + arches[-1].half + beside
        attic = 0.0 if guided else half * ATTIC_WIDE
        high = arches[0].crown + 0.2
        wall = _front(arches, half, attic)
        if behind:
            hiding += _covered(arches, half, attic, high)
            parts.append((into, [*_wings(half, high, BACK, IN), *_back(arches, half, attic)], None))
            parts.append((into, wall, None))
        else:
            parts.append(((gx, gy), _laid_track(lanes, arches, front, inside=False), None))
            for arch in arches:
                # Through each arch only what runs in by it and its own walls.
                ring = arch.outline()
                seen = [_placed([(-FRONT, v, z) for v, z in ring], into)]
                own = tuple(v for v in lanes if abs(v - arch.middle) < arch.half)
                parts.append((into, _inside(ring), seen))
                parts.append(((gx, gy), _laid_track(own, (arch,), front, inside=True), seen))
            parts.append((into, [*_wings(half, high, -FRONT + 0.25, OUT), *wall], None))
        foot = arches[0].crown + OVER_CROWN + COPING
    if guided is not None:
        hood = _Hood.over(guided, foot, 1 / square, behind)
        over.append((into, hood.walls(), None))
        if behind:
            hiding += hood.covered()
        else:
            opening = hood.opening()
            seen = [_placed([(-FRONT, v, z) for v, z in opening], into)]
            over.append((into, _inside(opening), seen))
            over.append(((gx, gy), _beams(guided, front, inside=True), seen))
            over.append((into, hood.collar(), None))
            over.append(((gx, gy), _beams(guided, front, inside=False), None))
    covered = tuple(tuple(_placed(shape, into)) for shape in hiding)
    return Stood(_drawn(parts), _drawn(over), -into[0] / into[1] * TILT, covered)


def _drawn(parts: Iterable[Part]) -> Drawn:
    """What of these parts of a portal the viewer sees, lit."""
    rows: list[Floats] = [np.zeros((0, 4))]
    drawn: list[Shape] = []
    count = 0
    for way, made, windows in parts:
        group = list(made)
        if not group:
            continue
        ways = np.array([face.way for face in group]) @ _turned(way)
        paints = lit(np.array([face.paint for face in group], dtype=np.float64), ways).tolist()
        for face, towards, paint in zip(group, ways @ TO_VIEWER, paints, strict=True):
            if towards <= 1e-3:
                continue
            spots = face.ribbon.spots if face.ribbon else ((0.0, 0.0),) * len(face.corners)
            shape = [(*at, *on) for at, on in zip(_placed(face.corners, way), spots, strict=True)]
            for window in (None,) if windows is None else windows:
                part = shape if window is None else _clipped(shape, window)
                if len(part) < 3:
                    continue
                rows.append(np.array(part))
                r, g, b = face.paint if face.shaded else paint
                colour = r, g, b, round(255 * face.solid)
                material = face.ribbon.material if face.ribbon else None
                places = range(count, count + len(part))
                drawn.append(Shape(places, colour, face.stones, material, face.flat))
                count += len(part)
    return Drawn(np.concatenate(rows), tuple(drawn))


def _turned(way: Span) -> Floats:
    c, s = way
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def _placed(corners: Iterable[Spot], way: Span) -> list[Span]:
    """Where corners of a portal standing this way lie on the picture."""
    x, y, z = (np.array(list(corners)) @ _turned(way)).T
    return list(zip(x.tolist(), (y * TILT - z * RISE).tolist(), strict=True))


def _clipped(shape: list[tuple[float, ...]], window: list[Span]) -> list[tuple[float, ...]]:
    """The part of a shape that shows through a convex window, its corners in order round it, each x
    and y and whatever else runs evenly across it."""
    turn = sum(ax * by - bx * ay for (ax, ay), (bx, by) in itertools.pairwise([*window, window[0]]))
    for (ax, ay), (bx, by) in itertools.pairwise([*window, window[0]]):
        within = [((bx - ax) * (y - ay) - (by - ay) * (x - ax)) * turn for x, y, *_ in shape]
        kept = []
        for k, corner in enumerate(shape):
            before, here = within[k - 1], within[k]
            if (before < 0) != (here < 0):
                t = before / (before - here)
                kept.append(
                    tuple(a + (b - a) * t for a, b in zip(shape[k - 1], corner, strict=True))
                )
            if here >= 0:
                kept.append(corner)
        shape = kept
        if not shape:
            break
    return shape
