"""The wheat farm of the Godot trial, after the game's own (`railroads.ui.pixel.art.wheat_farm`), in metres: a red barn trimmed in
white under a gambrel roof, its loft full of straw, a pair of silos of staves and hoops, and a wagon bringing in the sheaves.

The barn is drawn with its gable to the viewer, -y, and then turned to look along -x, into the sun.
"""

import math
import random
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from itertools import pairwise

from building_kit import WHITE, cuts
from farm_kit import (
    ASH,
    BAY,
    CEDAR,
    CEDAR_CAP,
    DOOR_RED,
    FEATHER,
    FIELDSTONE,
    HOOP,
    POINTS,
    RED,
    SHADE,
    STALK,
    STAVE,
    STRAW,
    WAGON_BLUE,
    WHEEL_RED,
    Farm,
    offset,
)
from mathutils import Vector, noise
from train_kit import Outline, Paint, patches
from train_people import LEG, LINEN, SKIRT, Look, person
from train_people import STRAW as HAT

HALF, LONG, WALL = 4.5, 5.0, 3.9
GAMBREL = ((HALF + 0.5, 3.5), (HALF, 4.2), (2.85, 7.5), (0.0, 9.4))
"""The barn's roof from its eaves, kicked out, over the knee to its ridge: how far out from the middle and how high."""
RIDGE = GAMBREL[-1][1]
FRONT, BACK = -LONG - 0.4, LONG + 0.3
SAG = 0.07
SHADED_RED = Paint((178, 52, 36), "matte")
"""The barn's red on the side that never sees the sun, as light there as the game draws it."""

BARN_AT = 0.0, 2.6
SILOS = ((8.9, -1.0, 1.75, 8.2), (12.9, 0.2, 1.75, 9.2))
"""Where each silo stands, its radius and how high its staves reach."""
WAGON_AT = -11.6, 1.7, -36.0
DRESS = Paint((58, 76, 108), "matte")
TANNED = Paint((206, 140, 96), "matte")
STEEL = Paint((168, 174, 178), "matte")
HAZEL = Paint((84, 118, 34), "matte")
BED = 1.06
"""How high the bed of the wagon lies."""
MOWER, WHETTER, BEARER = (1.2, -0.95, 4.0), (5.0, -1.9, -128.0), (-5.3, -2.3, -112.0)
"""Where the reapers stand from the foot of the standing wheat, which runs along x, and which way they look."""


# The barn


def barn(b: Farm) -> None:
    """The red barn: painted boards trimmed in white on a foot of fieldstone, a pair of braced doors, the loft over them open on
    its straw, and a row of small windows down its side."""
    gable = [(-HALF, 0.4), (HALF, 0.4)]
    gable += [(u, z - 0.05) for u, z in GAMBREL[1:]]
    gable += [(-u, z - 0.05) for u, z in GAMBREL[2:0:-1]]
    leaf, tall = 1.9, 3.1
    with b.on_wall(0, LONG):
        holes = [(-leaf - 0.1, leaf + 0.1, 0.1, tall + 0.1), (-1.35, 1.35, 4.9, 8.0)]
        holes += [b.barn_window(way * 2.32, 4.9, 0.85, 3 + way) for way in (-1, 1)]
        b.barn_boards(gable, RED, holes, 5)
        b.braced_door((-leaf, -0.02), (0.1, tall), DOOR_RED, WHITE, 11)
        b.braced_door((0.02, leaf), (0.1, tall), DOOR_RED, WHITE, 12)
        for way in (-1, 1):
            post = way * (leaf + 0.09)
            b.lath((post, 0.1), (post, tall), 0.18, 0.066, WHITE)
            for z in (0.62, 2.55):
                b.strap_hinge(way * (leaf + 0.02), z, -way * 0.72, 0.086)
            with b.fine():
                b.box((way * 0.11 - 0.02, way * 0.11 + 0.02), (-0.12, -0.08), (1.25, 1.55), HOOP)
            b.lath((way * (HALF - 0.12), 0.4), (way * (HALF - 0.12), 4.1), 0.24, 0.05, WHITE)
        b.lath((-leaf - 0.18, tall + 0.1), (leaf + 0.18, tall + 0.1), 0.2, 0.074, WHITE)
        with b.slight():
            b.box((-leaf - 0.2, leaf + 0.2), (-0.34, 0.1), (0.0, 0.1), FIELDSTONE.shaded(1.1))
        _loft(b, (4.9, 8.0), 1.35)
        ends, gap = (-HALF - 0.08, HALF + 0.08), (-leaf - 0.2, leaf + 0.2)
        b.fieldstone(ends, (0, 0.45), FIELDSTONE, 21, gaps=[gap])
    side = [(-LONG, 0.4), (LONG, 0.4), (LONG, WALL + 0.22), (-LONG, WALL + 0.22)]
    with b.on_wall(90, HALF):
        holes = [b.barn_window(-LONG + 1.5 + 1.75 * k, 2.0, 0.75, 30 + k) for k in range(5)]
        b.barn_boards(side, SHADED_RED, holes, 6)
        for at in (-LONG + 0.12, LONG - 0.12):
            b.lath((at, 0.4), (at, WALL + 0.1), 0.24, 0.05, WHITE)
        b.fieldstone((-LONG - 0.08, LONG + 0.08), (0, 0.45), FIELDSTONE.shaded(1.15), 22)
    for turn, out, outline in ((180, LONG, gable), (270, HALF, side)):
        with b.on_wall(turn, out):
            b.upright_boards(outline, RED, (), 8, 0.28, 0.08)
    _roof(b)
    _ventilator(b)


def _loft(b: Farm, z: tuple[float, float], half: float) -> None:
    """The door of the loft high in the gable, open on the dark and on straw piled up towards its lintel and falling over its
    sill."""
    (low, high), rng = z, random.Random(8)
    for way in (-1, 1):
        post = way * (half + 0.08)
        b.lath((post, low - 0.16), (post, high + 0.16), 0.16, 0.05, WHITE)
        cheek = [(way * half, -0.05, low), (way * half, 0.16, low), (way * half, 0.16, high)]
        b.face([*cheek, (way * half, -0.05, high)], WHITE.shaded(0.7), (-way, 0, 0))
    for at in (low - 0.08, high + 0.08):
        b.lath((-half, at), (half, at), 0.16, 0.052, WHITE)
    lintel = [(-half, -0.05, high), (half, -0.05, high), (half, 0.16, high), (-half, 0.16, high)]
    b.face(lintel, WHITE.shaded(0.5), (0, 0, -1))
    deep, wide, side = 3.9, 2.4, 7.7
    with b.even(), b.slight():
        wall = [(-wide, low), (wide, low), (wide, side), (0, 9.2), (-wide, side)]
        b.face([(u, deep, v) for u, v in wall], SHADE, (0, -1, 0))
        for way in (-1, 1):
            wall = [(way * wide, 0.05, low), (way * wide, deep, low), (way * wide, deep, side)]
            b.face([*wall, (way * wide, 0.05, side)], SHADE.shaded(1.3), (-way, 0, 0))
        floor = [(-half, -0.05, low), (half, -0.05, low), (wide, 0.16, low), (wide, deep, low)]
        b.face([*floor, (-wide, deep, low), (-wide, 0.16, low)], STRAW.shaded(0.3), (0, 0, 1))

    line = [(-0.16, -0.42), (-0.25, -0.14), (-0.17, 0.14), (-0.02, 0.5), (0.3, 0.95)]
    line += [(1.0, 1.3), (2.2, 1.5), (3.9, 1.6)]

    def heap(u: float, t: float) -> Vector:
        """The top of the straw, from where it hangs over the sill, t = 0, back into the loft; u runs from -1 to 1 across."""
        at = t * (len(line) - 1)
        i = min(len(line) - 2, int(at))
        (y0, z0), (y1, z1) = line[i], line[i + 1]
        y, up = y0 + (y1 - y0) * (at - i), z0 + (z1 - z0) * (at - i)
        rough = noise.noise(Vector((u * 2.1, at * 1.2, 2.0)))
        hem = 0.34 * noise.noise(Vector((u * 2.6, 5.0, 1.0))) * max(0.0, 1.0 - at)
        across = half - 0.02 + (wide - half) * max(0.0, min(1.0, (y - 0.17) * 3))
        return Vector((u * across, y - 0.1 * rough, low + up + 0.18 * rough + hem))

    def dim(p: Vector) -> float:
        straw = 1.0 + 0.28 * noise.noise(p * 3.1) + 0.2 * noise.noise(p * 8.0)
        return straw * (1.0 - 0.62 * max(0.0, min(1.0, (p.y - 0.2) / 2.4)))

    n, m = 14, 21
    with b.tinted(dim), b.slight():
        for i in range(n):
            for j in range(m):
                u0, u1, t0, t1 = 2 * i / n - 1, 2 * (i + 1) / n - 1, j / m, (j + 1) / m
                ring = [heap(u0, t0), heap(u1, t0), heap(u1, t1), heap(u0, t1)]
                b.face(ring, STRAW.shaded(0.84), (0, -1, 1))

    def fallen(long: tuple[float, float], lift: float) -> tuple[Vector, Vector]:
        u, t = rng.uniform(-0.97, 0.97), rng.uniform(0.0, 0.72)
        out = Vector((0, -0.8, 0.6)).normalized()
        turn, run = rng.gauss(-math.pi / 2, 0.9), rng.uniform(*long)
        foot = heap(u, t)
        lower = heap(u, max(0.0, t - 0.22 * run * abs(math.sin(turn))))
        end = Vector((foot.x + run * math.cos(turn), lower.y, lower.z))
        if end.y < 0.2:
            end.x = max(-half - 0.05, min(half + 0.05, end.x))
        end.z += rng.uniform(-0.14, 0.12)
        return foot + out * lift, end + out * (lift + rng.uniform(0.0, 0.08))

    with b.slight():
        few = [fallen((0.3, 0.65), 0.04) for _ in range(130)]
        b.stalks(few, rng, 0.042, STALK.shaded(0.86), (0, -1, 0.7), 0.26)
        with b.fine():
            many = [fallen((0.3, 0.75), 0.06) for _ in range(760)]
            b.stalks(many, rng, 0.015, STALK, (0, -1, 0.7), 0.26)


def _roof(b: Farm) -> None:
    """The barn's roof of cedar shingles, bent halfway up and kicked out at its eaves, white boards along its edges."""
    run = BACK - FRONT

    def settled(p: Vector) -> Vector:
        """An old roof: down a little between its gables, the more the higher, and not quite even."""
        along = max(0.0, min(1.0, (p.y - FRONT) / run))
        high = max(0.0, (p.z - 4.0) / (RIDGE - 4.0))
        waver = 0.022 * noise.noise(Vector((p.x * 0.5, p.y * 0.8, p.z * 0.5)))
        return p + Vector((0, 0, (waver - SAG * high) * 4 * along * (1 - along)))

    with b.bent(settled), b.toned(patches(1.7, 0.07, 3)):
        for k, ((a, z0), (c, z1)) in enumerate(pairwise(GAMBREL)):
            slant, pitch = math.hypot(a - c, z1 - z0), (z1 - z0) / (a - c)
            outline = [(0.0, 0.0), (run, 0.0), (run, slant), (0.0, slant)]
            course = slant / round(slant / 0.29)
            for y0, y1 in pairwise(cuts(FRONT + 0.03, BACK - 0.03, 1.2)):
                for way in (-1, 1):
                    under = [(way * a, y0, z0), (way * a, y1, z0), (way * c, y1, z1)]
                    under = [(x, y, z - 0.06) for x, y, z in (*under, (way * c, y0, z1))]
                    b.face(under, CEDAR.shaded(0.75 if way > 0 else 0.95), (way, 0, 1))
            with b.on_slope((a, FRONT, z0), 90, pitch):
                b.shingles(outline, CEDAR, 40 + k, course, 0.03, 0.16, (0.15, 0.31))
        with b.on_slope((-a, BACK, z0), 270, pitch), b.fine():
            b.shingles(outline, CEDAR, 43, course, 0.03, 0.16, (0.15, 0.31))
        b.saddle((0, FRONT, RIDGE + 0.02), (0, BACK, RIDGE + 0.02), CEDAR_CAP, 0.667, 9, 0.2)
    out, low = GAMBREL[0]
    for turn, ends in ((90, (FRONT, BACK)), (270, (-BACK, -FRONT))):
        with b.moved(turn=turn):
            edge = (ends[0] + 0.02, low - 0.11), (ends[1] - 0.02, low - 0.11)
            b.lath(*edge, 0.2, out - 0.03, WHITE, out - 0.09)
    line = [(-u, z + 0.045) for u, z in GAMBREL] + [(u, z + 0.045) for u, z in GAMBREL[2::-1]]
    b.verge(line, 0.27, FRONT - 0.04, WHITE)
    with b.moved(turn=180):
        b.verge([(u, z - 0.12) for u, z in line], 0.2, -BACK - 0.04, WHITE)


def _ventilator(b: Farm) -> None:
    """The little louvred box on the ridge that lets the barn breathe."""
    low, high, half, deep = RIDGE - 0.45, RIDGE + 0.72, 0.5, 0.7
    slats, first = 6, low + 0.5
    each = (high - 0.11 - first) / slats
    with b.moved(y=0.6, z=-SAG):
        for turn, out, wide in (
            (0, deep, half),
            (90, half, deep),
            (180, deep, half),
            (270, half, deep),
        ):
            with b.on_wall(turn, out), b.slight():
                back = [
                    (-wide, 0.05, low),
                    (wide, 0.05, low),
                    (wide, 0.05, high),
                    (-wide, 0.05, high),
                ]
                b.face(back, WHITE.shaded(0.4), (0, -1, 0))
                for at in (-wide + 0.05, wide - 0.05):
                    b.lath((at, low), (at, high), 0.1, 0.014, WHITE, -0.05)
                b.lath(
                    (-wide + 0.1, high - 0.05), (wide - 0.1, high - 0.05), 0.12, 0.012, WHITE, -0.05
                )
                b.lath((-wide + 0.1, low + 0.25), (wide - 0.1, low + 0.25), 0.5, 0.01, WHITE, -0.05)
                for k in range(slats):
                    z0, u = first + each * k, wide - 0.1
                    slat = [
                        (-u, -0.008, z0),
                        (u, -0.008, z0),
                        (u, 0.045, z0 + each),
                        (-u, 0.045, z0 + each),
                    ]
                    b.face(slat, WHITE._replace(tints=(1.0, 1.0, 0.6, 0.6)), (0, -1, 1))
        out, back, rise, keep = half + 0.2, deep + 0.2, 0.52, 0.24
        for facing, far, wide in (
            (90, out, back),
            (270, out, back),
            (0, back, out),
            (180, back, out),
        ):
            ends = keep if facing in (90, 270) else 0.0
            reach = far if ends else far - keep
            slant, turn = math.hypot(reach, rise), math.radians(facing)
            ahead = Vector((math.sin(turn), -math.cos(turn), 0))
            eave = ahead * far - Vector((0, 0, 1)).cross(ahead) * wide + Vector((0, 0, high))
            with b.on_slope(eave, facing, rise / reach):
                outline = [(0.0, 0.0), (2 * wide, 0.0), (wide + ends, slant)]
                outline += [(wide - ends, slant)] if ends else []
                b.shingles(
                    outline, CEDAR.shaded(1.04), 60 + facing, slant / 4, 0.022, 0.15, (0.12, 0.24)
                )
        with b.slight():
            b.box(
                (-0.07, 0.07),
                (-0.32, 0.32),
                (high + rise - 0.03, high + rise + 0.045),
                CEDAR_CAP,
                0.02,
            )


# The silos


def silo(b: Farm, r: float, high: float, seed: int) -> None:
    """A silo of upright staves held by iron hoops, closer together the lower they are, on a ring of fieldstone under a low cone
    of cedar shingles; its ladder runs up in a red boarded shaft to a hatch in the roof."""
    rng = random.Random(seed)
    with b.round(r + 0.05):
        reach = math.pi * (r + 0.05)
        b.fieldstone((-reach, reach), (0.0, 0.5), FIELDSTONE, seed, 0.1, ends=(False, False))
    b.staves(r, (0.5, high), STAVE, seed + 3)
    z, apart = 0.75, 0.42
    while z < high - 0.25:
        b.hoop(r, z, HOOP, STAVE, rng.choice((200, 232, 250, 285, 300)) + rng.uniform(-9, 9))
        z, apart = z + apart, min(0.95, apart * 1.09)
    b.shingled_cone((r + 0.32, high - 0.08), (0.2, high + 1.5), CEDAR, seed + 5)
    with b.slight():
        rim = [(0.0, r), (0.0, r + 0.3), (0.09, r + 0.33)]
        b.turned((0, 0, high - 0.16), (0, 0, high), rim, CEDAR.shaded(0.5), 40, caps=False)
        cap = [(0.0, 0.27), (0.08, 0.29), (0.12, 0.25), (0.4, 0.2), (0.46, 0.24), (0.5, 0.2)]
        b.turned((0, 0, high + 1.42), (0, 0, high + 3), [*cap, (0.62, 0.0)], WHITE, 16, caps=False)
    with b.moved(turn=-90):
        _shaft(b, r, high, seed)


def _shaft(b: Farm, r: float, high: float, seed: int) -> None:
    """The boarded shaft up a silo's side, drawn with its front to the viewer, and the hatch it ends in under a gable of its own."""
    front, half, foot, top = r + 0.55, 0.42, 0.6, high - 0.3
    with b.on_wall(0, front):
        outline = [(-half, foot), (half, foot), (half, top), (-half, top)]
        b.barn_boards(outline, RED, (), seed + 7, 0.17, 0.07)
        for at in (-half + 0.05, half - 0.05):
            b.lath((at, foot), (at, top), 0.12, 0.03, WHITE, -0.03, at)
    for turn, red in ((90, SHADED_RED), (270, RED)):
        with b.on_wall(turn, half):
            a, c = (-front, -r + 0.12) if turn == 90 else (r - 0.12, front)
            b.barn_boards(
                [(a, foot), (c, foot), (c, top), (a, top)], red, (), seed + turn, 0.2, 0.06
            )
            at = a + 0.05 if turn == 90 else c - 0.05
            b.lath((at, foot), (at, top), 0.12, 0.03, WHITE, 0.0, at)
    wide, out, eave, peak = 0.52, r + 0.36, high + 0.72, high + 1.2
    with b.slight():
        b.box((-half, half), (-front, -r + 0.1), (foot - 0.06, foot), RED.shaded(0.6))
        lid = [(-half - 0.06, -front - 0.07, top), (half + 0.06, -front - 0.07, top)]
        lid += [(half + 0.06, -out + 0.02, top + 0.2), (-half - 0.06, -out + 0.02, top + 0.2)]
        b.face(lid, CEDAR, (0, -1, 1))
        b.face(
            [lid[0], lid[1], *(p - Vector((0, 0, 0.05)) for p in map(Vector, lid[1::-1]))],
            CEDAR.shaded(0.6),
            (0, -1, 0),
        )
        for way in (-1, 1):
            u = way * (half + 0.06)
            ring = [
                (u, -front - 0.07, top - 0.05),
                (u, -front - 0.07, top),
                (u, -out, top + 0.2),
                (u, -out, top - 0.05),
            ]
            b.face(ring, RED.shaded(0.8), (way, 0, 0))
    low = top - 0.02
    with b.on_wall(0, out):
        outline = [(-wide, low), (wide, low), (wide, eave), (0, peak), (-wide, eave)]
        b.barn_boards(outline, RED, (), seed + 9, 0.17, 0.07)
        door = (-0.3, 0.3, low + 0.3, eave - 0.02)
        for a, c in (
            ((door[0], door[2]), (door[0], door[3])),
            ((door[1], door[2]), (door[1], door[3])),
        ):
            b.lath(a, c, 0.07, 0.022, WHITE)
        for z in door[2:]:
            b.lath((door[0] - 0.035, z), (door[1] + 0.035, z), 0.07, 0.024, WHITE)
        for z in (door[2] + 0.17, door[3] - 0.17):
            b.strap_hinge(door[0], z, 0.36, 0.03)
    for turn, red in ((90, SHADED_RED), (270, RED)):
        with b.on_wall(turn, wide):
            a, c = (-out, -out + 1.1) if turn == 90 else (out - 1.1, out)
            b.barn_boards(
                [(a, low), (c, low), (c, eave), (a, eave)], red, (), seed + turn + 1, 0.2, 0.06
            )
    over, long, pitch = 0.12, 1.6, (peak - eave) / wide
    slant = (wide + over) * math.hypot(1.0, pitch)
    for facing, side in ((90, 1), (270, -1)):
        lip = side * (wide + over), -out - 0.1 + (0.0 if side > 0 else long), eave - over * pitch
        with b.on_slope(lip, facing, pitch):
            outline = [(0, 0), (long, 0), (long, slant), (0, slant)]
            b.shingles(outline, CEDAR, seed + facing, slant / 3, 0.022, 0.15, (0.13, 0.26))
    ridge = (0, -out - 0.1, peak + 0.015), (0, -out - 0.1 + long, peak + 0.015)
    b.saddle(*ridge, CEDAR_CAP, pitch, seed, 0.12)


# The wagon, the people and the yard


def wagon(b: Farm) -> None:
    """A harvest wagon, its body blue on red wheels and its rails bowed up over the hind ones, and the horse drawing it, along
    x."""
    rng, blue = random.Random(4), WAGON_BLUE
    for k in range(8):
        y = -0.85 + 1.7 * (k + 0.5) / 8
        b.timber(
            (-2.1, 1.9),
            (y - 0.1, y + 0.1),
            (0.98, 1.06),
            blue.varied(rng, 0.1),
            0.008,
            0.12,
            k,
            0.6,
        )
    rail = [(-2.2, 1.45), (-1.8, 1.72), (-1.2, 1.84), (-0.6, 1.66), (0.2, 1.42), (2.0, 1.5)]
    with b.slight():
        for y in (-0.86, 0.86):
            b.box(
                (-2.12, 1.92),
                (y - 0.05, y + 0.05),
                (0.86, 1.1),
                blue.shaded(0.9),
                0.014,
                blue.shaded(1.3),
            )
        for y in (-0.36, 0.36):
            b.box((-2.0, 1.8), (y - 0.06, y + 0.06), (0.8, 0.98), blue.shaded(0.75), 0.012)
        for k in range(3):
            z = 1.12 + 0.17 * k
            b.box(
                (-2.2, -2.12),
                (-0.88, 0.88),
                (z, z + 0.13),
                blue.varied(rng, 0.08),
                0.012,
                blue.shaded(1.35),
            )
        for y in (-0.8, 0.0, 0.8):
            b.box(
                (-2.25, -2.19),
                (y - 0.04, y + 0.04),
                (0.9, 1.62),
                blue.shaded(0.8),
                0.01,
                blue.shaded(1.2),
            )
        for side in (-1, 1):
            b.bar(
                [(u, side * 1.04, z) for u, z in rail], 0.06, 0.12, blue.shaded(1.15), (0, side, 0)
            )
            for u, top in ((-1.9, 1.64), (-0.45, 1.6), (0.5, 1.42), (1.7, 1.47)):
                stake = [(u, side * 0.9, 1.0), (u, side * 1.03, top)]
                b.bar(stake, 0.05, 0.06, blue.shaded(0.85), (0, side, 0))
        for u, r in ((-1.25, 0.76), (1.2, 0.6)):
            b.tube((u, -0.92, r), (u, 0.92, r), 0.05, HOOP, 8)
            b.box((u - 0.09, u + 0.09), (-0.8, 0.8), (r, 0.84), blue.shaded(0.7), 0.012)
            for side in (-1, 1):
                with b.moved(u, side * 0.98, 0, 0 if side < 0 else 180):
                    b.spoked_wheel(
                        r, 12 if u < 0 else 10, WHEEL_RED, 0.075, 0.12, turn=rng.uniform(0, 30)
                    )
        for side in (-0.42, 0.42):
            shaft = [
                (1.7, side, 0.78),
                (2.6, side * 1.08, 0.92),
                (3.9, side * 1.08, 1.1),
                (4.75, side * 0.92, 1.16),
            ]
            b.pipe(shaft, 0.042, ASH, 8, 0.3)
    with b.moved(3.75):
        b.horse(BAY, POINTS, FEATHER, 3)
    with b.fine():
        for side in (-1, 1):
            rein = [
                (5.02, side * 0.12, 1.66),
                (4.2, side * 0.2, 1.6),
                (2.9, side * 0.2, 1.6),
                (1.95, side * 0.3, 1.52),
            ]
            b.pipe(rein, 0.012, POINTS, 5, 0.3)


def load(b: Farm) -> None:
    """The bulk of the sheaves on the wagon, which throws their shade. What is seen of them is a picture, `wheat_field.py`'s."""
    rows = [(-0.84, 0.0), (-0.94, 0.3), (-0.96, 0.7), (-1.08, 0.86), (-0.86, 1.42), (-0.45, 1.66)]
    rows += [(-v, z) for v, z in reversed(rows)]
    n = 9

    def at(k: int, v: float, z: float) -> Vector:
        u = (2 * k / n - 1) * (1.98 - 0.16 * z)
        p = Vector((u, v, BED + z))
        return p + Vector((0, 0.09, 0.09)) * noise.noise(p * 2.3) * min(1.0, 3 * z)

    with b.even(), b.slight():
        for (v0, z0), (v1, z1) in pairwise(rows):
            for k in range(n):
                ring = [at(k, v0, z0), at(k + 1, v0, z0), at(k + 1, v1, z1), at(k, v1, z1)]
                middle = sum(ring, Vector()) / 4
                b.face(ring, STRAW.shaded(0.5), middle - Vector((middle.x, 0, BED + 0.6)))
        for k, way in ((0, -1), (n, 1)):
            ring = [at(k, v, z) for v, z in rows]
            b.face(ring, STRAW.shaded(0.5), (way, 0, 0))


@contextmanager
def seen_from_afar(b: Farm) -> Iterator[None]:
    """Somebody drawn in here shows from afar too, but for the smallest things about them."""
    start = len(b.faces)
    yield
    b.faces[start:] = [
        (ring, paint._replace(finish="matte"), _wide(ring) < 0.004)
        for ring, paint, _ in b.faces[start:]
    ]


def farmer(b: Farm) -> None:
    """A woman of the farm in a blue dress, a linen apron and a straw hat, a hand over her eyes to watch the wagon come in."""
    look = Look(DRESS, "straw", HAT, trim=LINEN, lady=True, skin=TANNED)
    with seen_from_afar(b):
        person(b, look, True, ((0.17, 0.03, 0.74), (0.12, 0.2, 0.06)), 12)
        apron(b)


def apron(b: Farm) -> None:
    """A linen apron over the front of the skirt of somebody on their feet, lying close to its folds."""
    rows = -0.66, *(z for z, *_ in SKIRT[1:-1]), 0.16
    turns = [math.tau * k / 14 for k in range(-2, 3)]

    def cloth(z: float, turn: float) -> tuple[float, float, float]:
        low, high = next(legs for legs in pairwise(SKIRT) if z <= legs[1][0])
        share = (z - low[0]) / (high[0] - low[0])
        x, deep, wide = (p + (q - p) * share for p, q in zip(low[1:], high[1:], strict=True))
        return x + (deep + 0.012) * math.cos(turn), (wide + 0.012) * math.sin(turn), z + LEG

    for z0, z1 in pairwise(rows):
        for k, (t0, t1) in enumerate(pairwise(turns)):
            ring = [cloth(z0, t0), cloth(z0, t1), cloth(z1, t1), cloth(z1, t0)]
            b.face(ring, LINEN.shaded(0.94 if k % 2 else 1.0), (1, 0, 0.1))


def _wide(ring: list[Vector]) -> float:
    """How big a face is, in square metres."""
    return sum((q - ring[0]).cross(r - ring[0]).length / 2 for q, r in pairwise(ring[1:]))


# The harvest


def _stooped(by: float, stride: float) -> Callable[[Vector], Vector]:
    """Somebody on their feet bent forward from the hips by so many degrees, one foot before the other."""

    def bend(p: Vector) -> Vector:
        high = p.z - LEG
        if high <= 0:
            return p + Vector((math.copysign(stride, p.y) * high / LEG, 0, 0))
        t = math.radians(by) * min(1.0, high / 0.15)
        c, s = math.cos(t), math.sin(t)
        return Vector((p.x * c + high * s, p.y, LEG + high * c - p.x * s))

    return bend


def scythe(b: Farm, butt: Vector, neck: Vector, way: Vector) -> None:
    """A scythe from the end of its shaft to its neck, the blade going off that `way`, as long as an arm and a half."""
    shaft = (neck - butt).normalized()
    b.tube(butt, neck, 0.019, ASH, 6)
    aside = shaft.cross(way).normalized()
    for share in (0.3, 0.62):
        at = butt.lerp(neck, share)
        b.tube(at, at - aside * 0.13 + shaft * 0.02, 0.017, ASH.shaded(0.85), 6)
    way, edge = way.normalized(), -shaft
    rib = [
        (0.0, 0.0, 0.05),
        (0.22, 0.035, 0.075),
        (0.48, 0.03, 0.07),
        (0.7, -0.03, 0.05),
        (0.86, -0.12, 0.004),
    ]
    for (u0, v0, w0), (u1, v1, w1) in pairwise(rib):
        spine = neck + way * u0 - edge * v0, neck + way * u1 - edge * v1
        ring = [spine[0], spine[1], spine[1] + edge * w1, spine[0] + edge * w0]
        b.face(ring, STEEL)
        b.face(ring[::-1], STEEL)


def mowers(b: Farm) -> None:
    """Two at the edge of the standing wheat, one mowing along it and one whetting his scythe. The wheat just mown and the
    sheaves are pictures, `wheat_field.py`'s."""
    shirt = Look(LINEN, "straw", HAT, trim=TANNED, skin=TANNED, legs=Paint((92, 84, 72), "matte"))
    x, y, turn = MOWER
    with b.moved(x, y, 0, turn), seen_from_afar(b):
        right, left = Vector((0.56, -0.16, 0.8)), Vector((0.34, 0.22, 1.12))
        with b.bent(_stooped(38, 0.24)):
            person(b, shirt, True, (_unbent(right, 38), _unbent(left, 38)), 6, 10)
        along = (right - left).normalized()
        scythe(b, left - along * 0.16, right + along * 1.2, Vector((0.72, 0.7, 0)))
    blue = shirt._replace(
        coat=Paint((118, 132, 150), "matte"), legs=Paint((70, 58, 48), "matte"), beard=True
    )
    x, y, turn = WHETTER
    with b.moved(x, y, 0, turn), seen_from_afar(b):
        person(b, blue, True, ((0.34, -0.06, 0.5), (0.27, 0.16, 0.56)), 4, 14)
        butt, neck = Vector((0.24, 0.42, 0.02)), Vector((0.29, 0.14, 1.52))
        scythe(b, butt, neck, Vector((0.18, -1.0, -0.12)))
        b.tube((0.34, -0.06, LEG + 0.5), (0.33, 0.1, LEG + 0.55), 0.016, STEEL.shaded(0.7), 5)


def bearer(b: Farm) -> None:
    """A woman carrying a sheaf in her arms to the stooks. The sheaf is a picture too."""
    madder = Look(Paint((150, 62, 48), "matte"), "straw", HAT, trim=LINEN, lady=True, skin=TANNED)
    x, y, turn = BEARER
    with b.moved(x, y, 0, turn), seen_from_afar(b):
        person(b, madder, True, ((0.44, -0.2, 0.2), (0.45, 0.14, 0.44)), -10)
        apron(b)


def reaping(b: Farm) -> None:
    mowers(b)
    bearer(b)


def reapers() -> None:
    b = Farm()
    reaping(b)
    b.save("reapers")


def _unbent(p: Vector, by: float) -> tuple[float, float, float]:
    """Where from the hips a hand has to be for it to come to a spot once its owner is bent."""
    c, s, high = math.cos(math.radians(by)), math.sin(math.radians(by)), p.z - LEG
    return p.x * c - high * s, p.y, p.x * s + high * c


# The farmstead


def _yard(b: Farm) -> None:
    """The ground trodden bare before the barn's doors and under the wagon, worn thin along the barn's side to the silos and round
    the foot of every wall, and the ruts of the wagon, which came round from the field."""
    crowded = [(-13.4, 2.6), (-9.6, 0.2), (-6.6, -2.3)], [(-6.6, 4.2), (-6.8, -1.6)]
    path = [(-6.4, -3.0), (-1.0, -3.5), (6.0, -3.9), (8.2, -3.6)]
    came = [(-32.0, -8.6), (-27.5, -3.6), (-22.5, 1.6), (-18.0, 4.6), (-14.6, 3.9), (-10.0, 0.55)]
    half, long = HALF, LONG + 0.4

    def off(u: float, v: float, line: Outline) -> float:
        spot, least = Vector((u, v)), 99.0
        for a, c in pairwise([Vector(p) for p in line]):
            t = max(0.0, min(1.0, (spot - a).dot(c - a) / (c - a).length_squared))
            least = min(least, (spot - a.lerp(c, t)).length)
        return least

    def bare(u: float, v: float) -> float:
        busy = min(off(u, v, line) for line in crowded)
        walls = math.hypot(
            max(0.0, abs(u - BARN_AT[0]) - long), max(0.0, abs(v - BARN_AT[1]) - half)
        )
        walls = min(walls, *(math.hypot(u - x, v - y) - r for x, y, r, _ in SILOS))
        return max(1 - (busy - 0.9) / 3.4, 0.55 - off(u, v, path) / 3.6, 0.3 - walls / 5.0)

    way = _rounded(came, 9)
    b.trodden(bare, (-19, 19), (-10, 12), 6, [offset(way, by) for by in (0.92, -0.92)])


def _rounded(line: Outline, steps: int) -> Outline:
    """A smooth line through some points."""
    spots = [Vector(p) for p in line]
    spots = [2 * spots[0] - spots[1], *spots, 2 * spots[-1] - spots[-2]]
    out = []
    for i in range(1, len(spots) - 2):
        a, b, c, d = spots[i - 1 : i + 3]
        for t in (k / steps for k in range(steps)):
            bend = (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3
            out.append(tuple((2 * b + (c - a) * t + bend) / 2))
    return [*out, tuple(spots[-2])]


def farmstead_wheat() -> None:
    b = Farm()
    with b.moved(*BARN_AT, 0, -90):
        barn(b)
    for k, (x, y, r, high) in enumerate(SILOS):
        with b.moved(x, y):
            silo(b, r, high, 70 + 10 * k)
    x, y, turn = WAGON_AT
    with b.moved(x, y, 0, turn):
        wagon(b)
        load(b)
    with b.moved(-7.0, -2.6, 0, 158):
        farmer(b)
    b.litter((-10.6, 0.4), (2.0, 0.95), 300, 2)
    b.litter((-6.6, 2.4), (0.8, 1.5), 130, 5)
    with b.moved(-6.4, 7.4):
        b.shrub(1.7, 3, HAZEL)
    with b.moved(16.4, 2.6):
        b.shrub(2.1, 5, HAZEL.shaded(0.92))
    _yard(b)
    b.drop_unseen()
    b.save("farmstead_wheat")


BUILDS = {"farmstead_wheat": farmstead_wheat, "reapers": reapers}
