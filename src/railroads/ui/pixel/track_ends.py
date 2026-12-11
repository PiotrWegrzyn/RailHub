"""What stands at the end of track that nothing joins (railroads.ui.pixel.track_art): a buffer stop
on rails, of one of two kinds after real ones, and an end stop on a maglev guideway (STOPS).

Each is a small model built of convex blocks (Block) in metres, u along the track towards its end,
v across it and z up from the sleepers, with the end of the rails at u = 0. A metre is as long as
the gauge of the track as it is drawn makes it, so a stop fits the rails it stands on at every zoom.
It is drawn as the track is, as flat shapes laid over the ground, so it lies in the track's own
perspective whichever way that runs: turned to the track (stood), its blocks put in order back to
front (_in_order), each face lit by the sun that lights the stations
(railroads.ui.pixel.art.lit_scene), and its shadow cast on the ground beside it (_shadow)."""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache, lru_cache
from typing import NamedTuple

import numpy as np
import numpy.typing as npt

from railroads.ui.iso_camera import TILT
from railroads.ui.pixel.projection import RGB

type Floats = npt.NDArray[np.float64]
type Bools = npt.NDArray[np.bool_]
type Spot = tuple[float, float, float]
type Flat = tuple[float, float]

# How far up the picture a point moves for each metre it stands high, and the way to the viewer
# from a point over the ground, x across the picture, y towards the viewer and z up.
RISE = math.sqrt(1 - TILT**2)
TO_VIEWER = np.array([0.0, RISE, TILT])


def _unit(*way: float) -> Floats:
    return np.array(way) / math.hypot(*way)


# The light of railroads.ui.pixel.art.lit_scene: a warm sun from the upper left and what fills the
# shade, cool, off the sky and the ground.
SUN = _unit(-0.62, 0.34, 0.80)
FILL = _unit(0.45, 0.75, 0.48)
AMBIENT, AMBIENT_UP, AMBIENT_FILL, SUNLIGHT = 0.585, 0.075, 0.115, 0.55
SUN_TINT = np.array((1.035, 1.0, 0.94))
SHADE_TINT = np.array((0.955, 0.985, 1.05))
# How wide the dark line round the blocks of a stop is, in metres; how dark its shadow is, from 0
# to 255; and how many strips across the picture that is cut into.
OUTLINED = 0.055
SHADOW = 84
SHADOW_STRIPS = 14


# What stops are made of.
OUTLINE: RGB = (30, 25, 22)
SLEEPER: RGB = (104, 78, 60)
SLEEPER_END: RGB = (122, 92, 70)
INSIDE: RGB = (34, 25, 20)
GRAVEL: RGB = (180, 171, 154)
IRON: RGB = (66, 56, 52)
RUST: RGB = (112, 70, 48)
WHITE: RGB = (236, 232, 220)
RED: RGB = (186, 38, 34)
BLACK: RGB = (44, 42, 44)
LAMPLIGHT: RGB = (255, 206, 84)
STEEL: RGB = (206, 208, 210)
PLATE: RGB = (150, 150, 148)
RAM: RGB = (186, 190, 196)


def _toned(paint: RGB, factor: float) -> RGB:
    r, g, b = (min(255, round(c * factor)) for c in paint)
    return r, g, b


class Block(NamedTuple):
    """A convex block: its corners; its faces, each the places of its corners among them in order
    round it; the colour of each face; and whether it is of loose stones."""

    corners: tuple[Spot, ...]
    faces: tuple[tuple[int, ...], ...]
    paints: tuple[RGB, ...]
    stones: bool = False


def _lofted(
    one: Sequence[Spot], other: Sequence[Spot], paint: RGB, ends: RGB | None = None
) -> Block:
    """A block between two outlines of as many corners each, the faces they make in the paint of
    its `ends` if given."""
    count = len(one)
    sides = [(k, (k + 1) % count, (k + 1) % count + count, k + count) for k in range(count)]
    faces = (tuple(range(count)), tuple(range(count, 2 * count)), *sides)
    return Block((*one, *other), faces, (ends or paint,) * 2 + (paint,) * count)


def _box(u: Flat, v: Flat, z: Flat, paint: RGB, top: RGB | None = None) -> Block:
    """A block over `u` by `v` from `z[0]` to `z[1]`, its top in a paint of its own if given."""
    foot, head = ([(u[i], v[j], at) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))] for at in z)
    made = _lofted(foot, head, paint)
    return made if top is None else made._replace(paints=(paint, top, *made.paints[2:]))


def _bar(a: Flat, b: Flat, v: Flat, thick: float, paint: RGB) -> Block:
    """A beam `v` across the track running from `a` to `b` along and up it, (u, z) each."""
    length = math.dist(a, b)
    du, dz = (a[1] - b[1]) / length * thick / 2, (b[0] - a[0]) / length * thick / 2
    outline = [
        (a[0] + du, a[1] + dz),
        (b[0] + du, b[1] + dz),
        (b[0] - du, b[1] - dz),
        (a[0] - du, a[1] - dz),
    ]
    one, other = ([(along, side, up) for along, up in outline] for side in v)
    return _lofted(one, other, paint)


DRUM_SIDES = 10


def _drum(u: Flat, v: float, z: float, radius: float, paint: RGB, ends: RGB | None = None) -> Block:
    """A round bar along the track, its ends in a paint of their own if given."""
    turns = [2 * math.pi * k / DRUM_SIDES for k in range(DRUM_SIDES)]
    ring = [(v + radius * math.cos(turn), z + radius * math.sin(turn)) for turn in turns]
    one, other = ([(at, *point) for point in ring] for at in u)
    return _lofted(one, other, paint, ends)


def _banded(u: Flat, z: Flat, bands: Sequence[tuple[float, RGB]]) -> list[Block]:
    """A beam across the track painted in bands, each how wide it is and its colour."""
    edges = itertools.accumulate((wide for wide, _ in bands), initial=0.0)
    half = sum(wide for wide, _ in bands) / 2
    return [
        _box(u, (start - half, start - half + wide), z, paint)
        for start, (wide, paint) in zip(edges, bands, strict=False)
    ]


def _upright(u: Flat, v: Flat, high: float, tone: float) -> Block:
    """An old sleeper stood on its end, its own shade of brown."""
    return _box(u, v, (0.0, high), _toned(SLEEPER, tone), _toned(SLEEPER_END, tone))


def _lantern(u: float, z: float) -> list[Block]:
    """A lamp standing on top of a stop, its yellow light towards the trains barred with red."""
    half = 0.2
    front = u - half
    return [
        _box((u - 0.07, u + 0.07), (-0.07, 0.07), (z, z + 0.1), BLACK),
        _box((front, u + half), (-half, half), (z + 0.1, z + 0.56), BLACK),
        _drum((front - 0.05, front), 0.0, z + 0.33, 0.16, BLACK, LAMPLIGHT),
        _box((front - 0.07, front - 0.05), (-0.15, 0.15), (z + 0.30, z + 0.37), RED),
        _box((u - 0.09, u + 0.09), (-0.09, 0.09), (z + 0.56, z + 0.68), BLACK),
    ]


# How high the sleepers of the box stand, in pairs from its front to its back, and how much lighter
# or darker and taller each sleeper of a row is than the rest, in turn.
BOX_STEPS = (1.52, 1.52, 1.52, 1.40, 1.26, 1.08, 0.88, 0.68)
WORN = (
    *((1.08, 0.03), (0.86, -0.02), (1.00, 0.04), (0.93, -0.04), (1.14, 0.01), (0.81, 0.02)),
    *((1.03, -0.03), (0.90, 0.05), (1.10, 0.0), (0.84, -0.05), (0.97, 0.03), (1.06, -0.01)),
    *((0.88, 0.04), (1.12, -0.03), (0.95, 0.02), (0.82, 0.0)),
)


def sleeper_built() -> list[Block]:
    """Old sleepers stood on end side by side round three sides of a box filled with gravel, in
    steps down towards its back, with a hole in its front over the rails, a white beam banded red
    across it and a lantern on top."""
    long, half, wall = 4.1, 1.32, 0.16
    blocks = []
    count = 2 * len(BOX_STEPS)
    wide = long / count
    for side in (-1, 1):
        v = (-half, wall - half) if side < 0 else (half - wall, half)
        for k in range(count):
            tone, tall = WORN[k * side % len(WORN)]
            start = k * wide - long
            blocks.append(_upright((start, start + wide), v, BOX_STEPS[k // 2] + tall, tone))
    front = (-long, wall - long)
    inner = half - wall
    count = 9
    wide = 2 * inner / count
    for k in range(count):
        tone, tall = WORN[k * 5 % len(WORN)]
        start = k * wide - inner
        blocks.append(_upright(front, (start, start + wide), BOX_STEPS[0] + tall, tone))
    dark = (front[0] - 0.02, front[0])
    blocks.append(_box(dark, (-0.40, 0.40), (0.34, 0.84), INSIDE))
    blocks += [_box(dark, (at - 0.17, at + 0.17), (0.0, 0.26), INSIDE) for at in (-0.72, 0.72)]
    heap = [(front[1], 1.36), (-2.50, 1.40), (-1.75, 1.18), (-0.95, 0.88), (0.0, 0.44)]
    rows = [
        [(u, -inner, 0.0), (u, -inner, z), (u, 0.0, z + 0.20), (u, inner, z), (u, inner, 0.0)]
        for u, z in heap
    ]
    for one, other in itertools.pairwise(rows):
        blocks.append(_lofted(one, other, GRAVEL)._replace(stones=True))
    bands = [(0.52, WHITE), (0.36, RED), (1.12, WHITE), (0.36, RED), (0.52, WHITE)]
    blocks += _banded((front[0] - 0.26, front[0]), (0.94, 1.32), bands)
    return blocks + _lantern(front[1] + 0.06, 1.52)


def rail_built() -> list[Block]:
    """Two old rails bent up over the track and down again behind, each held up by a post, with a
    white beam banded red across them at the height of the buffers and two buffers on it."""
    bent = [
        (-3.45, 0.07),
        (-2.98, 0.10),
        (-2.68, 0.30),
        (-2.40, 0.74),
        (-2.14, 1.04),
        (-1.86, 1.16),
        (-1.58, 1.06),
        (-1.28, 0.80),
        (-0.42, 0.07),
    ]
    blocks = []
    for side in (-1.0, 1.0):
        v = (side * 0.72 - 0.08, side * 0.72 + 0.08)
        for a, b in itertools.pairwise(bent):
            blocks.append(_bar(a, b, v, 0.17, RUST if b[0] < -2.5 else IRON))
        blocks.append(_box((-1.96, -1.76), v, (0.0, 1.44), _toned(IRON, 1.1)))
        blocks.append(_bar((-1.30, 0.05), (-1.78, 0.62), v, 0.12, IRON))
        out = side * 0.88
        blocks.append(_drum((-2.56, -2.24), out, 1.08, 0.11, RUST))
        blocks.append(_drum((-2.64, -2.56), out, 1.08, 0.25, _toned(RUST, 0.85), RUST))
    bands = [(0.96, WHITE), (0.72, RED), (0.96, WHITE)]
    return blocks + _banded((-2.24, -1.96), (0.88, 1.27), bands)


def guideway_stop() -> list[Block]:
    """An end stop on the deck of a maglev guideway: a frame of white steel bolted down on it,
    propped from behind, with a beam banded red and white across it, two hydraulic rams towards
    the trains and a red lamp on top."""
    blocks = [_box((-2.1, -0.15), (-1.15, 1.15), (0.0, 0.14), PLATE)]
    for side in (-1.0, 1.0):
        out = side * 0.78
        v = (out - 0.11, out + 0.11)
        blocks.append(_bar((-0.35, 0.20), (-1.15, 1.06), v, 0.2, _toned(STEEL, 0.92)))
        blocks.append(_box((-1.32, -1.10), v, (0.14, 1.34), STEEL))
        blocks.append(_drum((-2.35, -1.58), out, 0.92, 0.15, RAM))
        blocks.append(_drum((-2.47, -2.35), out, 0.92, 0.27, BLACK, _toned(BLACK, 1.5)))
    bands = [(0.58, RED), (0.58, WHITE), (0.58, RED), (0.58, WHITE), (0.58, RED)]
    blocks += _banded((-1.58, -1.32), (0.66, 1.20), bands)
    return [*blocks, _box((-1.52, -1.38), (-0.16, 0.16), (1.20, 1.46), RED)]


# The kinds of stop: on rails a box of old sleepers filled with gravel, which railways built first
# and never stopped building, and one of bent rails with buffers of its own; and the one on a
# guideway. How far the longest of them reaches back along the track and how tall the tallest
# stands, in metres.
STOPS: dict[str, Callable[[], list[Block]]] = {
    "sleepers": sleeper_built,
    "rails": rail_built,
    "guideway": guideway_stop,
}
LONGEST = 4.4
TALLEST = 2.25


@dataclass(frozen=True, eq=False)
class _Model:
    """A stop's blocks put together: all their corners, a row each, and where each block's start
    among them; every face of them all as the places of its corners, where each block's start
    among those, the way each is turned, its colour and whether it is of stones; and whether each
    block lies all on the outer side of each face, a row for each face."""

    corners: Floats
    blocks: npt.NDArray[np.intp]
    faces: list[tuple[int, ...]]
    owned: npt.NDArray[np.intp]
    ways: Floats
    paints: Floats
    stones: list[bool]
    outside: Bools


@cache
def _model(kind: str) -> _Model:
    blocks = STOPS[kind]()
    corners = np.array([corner for block in blocks for corner in block.corners])
    starts = np.array([0, *(len(block.corners) for block in blocks[:-1])], dtype=np.intp).cumsum()
    owned = np.array([0, *(len(block.faces) for block in blocks[:-1])], dtype=np.intp).cumsum()
    faces = [
        tuple(start + at for at in face)
        for start, block in zip(starts.tolist(), blocks, strict=True)
        for face in block.faces
    ]
    middles = np.add.reduceat(corners, starts) / [[len(block.corners)] for block in blocks]
    of = np.repeat(np.arange(len(blocks)), [len(block.faces) for block in blocks])
    first, second, third = (corners[[face[k] for face in faces]] for k in range(3))
    ways = np.cross(second - first, third - first)
    ways /= np.sqrt((ways**2).sum(axis=1))[:, None]
    ways *= np.sign(((first - middles[of]) * ways).sum(axis=1))[:, None]
    nearest = np.minimum.reduceat(ways @ corners.T, starts, axis=1)
    return _Model(
        corners,
        starts,
        faces,
        owned,
        ways,
        np.array([paint for block in blocks for paint in block.paints], dtype=np.float64),
        [block.stones for block in blocks for _ in block.faces],
        nearest >= (ways * first).sum(axis=1)[:, None] - 1e-6,
    )


class Face(NamedTuple):
    """A flat shape of a stop on the picture: the places of its corners among those of all of it,
    its colour and whether it is of loose stones."""

    corners: tuple[int, ...]
    paint: RGB
    stones: bool


@dataclass(frozen=True, eq=False)
class Stood:
    """A stop seen running one way, in metres on the picture from the end of the rails: the corners
    of its shapes, a row each, x and y on the picture and how far along the track each lies; its
    faces back to front, the outline round them first; and the strips of its shadow on the
    ground."""

    corners: Floats
    faces: tuple[Face, ...]
    shadow: tuple[tuple[int, ...], ...]


# How finely the ways stops are turned are told apart, in degrees, and how many are kept.
TURNED_TO = 0.5
STOOD_KEPT = 256


def stood(kind: str, gx: float, gy: float) -> Stood:
    """A stop on track running the way (`gx`, `gy`) over the ground towards its end, x across the
    picture and y towards the viewer, kept for each way."""
    return _stood(kind, round(math.degrees(math.atan2(gy, gx)) / TURNED_TO))


@lru_cache(STOOD_KEPT)
def _stood(kind: str, steps: int) -> Stood:
    model = _model(kind)
    turn = math.radians(steps * TURNED_TO)
    c, s = math.cos(turn), math.sin(turn)
    turned = np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
    placed, ways = model.corners @ turned, model.ways @ turned
    x, y, z = placed.T
    on_picture = np.column_stack([x, y * TILT - z * RISE, model.corners[:, 0]])
    cast = placed[:, :2] - SUN[:2] / SUN[2] * z[:, None]
    on_ground = np.column_stack([cast[:, 0], cast[:, 1] * TILT, cast @ (c, s)])
    rims = [_grown(ring) for ring in _rings(on_picture, model.blocks)]
    strips = _shadow(_rings(on_ground, model.blocks), (c, s / TILT))
    rows = [on_picture, *map(np.array, rims), *map(np.array, strips)]
    starts = itertools.accumulate((len(row) for row in rows), initial=0)
    places = [tuple(range(at, at + len(row))) for at, row in zip(starts, rows, strict=False)][1:]
    seen = ways @ TO_VIEWER
    paints = _lit(model.paints, ways).tolist()
    faces = [Face(place, OUTLINE, False) for place in places[: len(rims)]]
    ends = [*model.owned[1:].tolist(), len(model.faces)]
    for block in _in_order(model, seen, placed @ TO_VIEWER):
        for at in range(int(model.owned[block]), ends[block]):
            if seen[at] > 1e-3:
                r, g, b = paints[at]
                faces.append(Face(model.faces[at], (r, g, b), model.stones[at]))
    return Stood(np.concatenate(rows), tuple(faces), tuple(places[len(rims) :]))


def _lit(paints: Floats, ways: Floats) -> npt.NDArray[np.int64]:
    """The colours of faces turned these ways in the light."""
    shade = AMBIENT + AMBIENT_UP * ways[:, 2] + AMBIENT_FILL * np.maximum(ways @ FILL, 0.0)
    sun = SUNLIGHT * np.maximum(ways @ SUN, 0.0)
    light = shade[:, None] * SHADE_TINT + sun[:, None] * SUN_TINT
    return np.minimum(np.rint(paints * light), 255).astype(np.int64)


def _in_order(model: _Model, seen: Floats, near: Floats) -> list[int]:
    """The blocks back to front, given how much each face is turned to the viewer and how near
    each corner is: one is drawn after another wherever a face of either parts the two with it on
    the viewer's side, as then nothing of it is hidden behind that one."""
    towards, away = (
        np.logical_or.reduceat(model.outside & side[:, None], model.owned).T
        for side in (seen > 1e-6, seen < -1e-6)
    )
    # Whether each block lies before the other by some face of either of them and not behind it
    # by any, where neither hides the other.
    before = (towards | away.T) & ~(away | towards.T)
    counts = np.diff(np.append(model.blocks, len(near)))
    depths = (np.add.reduceat(near, model.blocks) / counts).tolist()
    waits = before.sum(axis=1)
    left = set(range(len(depths)))
    order = []
    while left:
        ready = [k for k in left if waits[k] == 0] or left
        furthest = min(ready, key=lambda k: (depths[k], k))
        left.remove(furthest)
        order.append(furthest)
        waits = waits - before[:, furthest]
    return order


type Row = tuple[float, float, float]


def _rings(points: Floats, starts: npt.NDArray[np.intp]) -> list[list[Row]]:
    """The convex outline on the picture round the points of each block, its corners in order
    round it, each with how far along the track it lies."""
    rows = [(x, y, along) for x, y, along in points.tolist()]
    edges = [*starts.tolist(), len(rows)]
    return [_hull(sorted(rows[a:b])) for a, b in itertools.pairwise(edges)]


def _hull(points: list[Row]) -> list[Row]:
    """The points of the convex outline round these, sorted from the left, in order round it."""
    ring: list[Row] = []
    for side in (points, points[::-1]):
        kept: list[Row] = []
        for point in side:
            while len(kept) > 1:
                (ax, ay, _), (bx, by, _) = kept[-2], kept[-1]
                if (bx - ax) * (point[1] - ay) - (by - ay) * (point[0] - ax) > 1e-12:
                    break
                kept.pop()
            kept.append(point)
        ring += kept[:-1]
    return ring


def _grown(ring: list[Row]) -> list[Row]:
    """An outline moved OUTLINED out from its middle."""
    mx, my = (sum(point[k] for point in ring) / len(ring) for k in (0, 1))
    grown = []
    for x, y, along in ring:
        far = math.hypot(x - mx, y - my) or 1.0
        grown.append((x + (x - mx) / far * OUTLINED, y + (y - my) / far * OUTLINED, along))
    return grown


def _shadow(rings: list[list[Row]], back: Flat) -> list[list[Row]]:
    """What these outlines on the ground cover together, cut into strips across the picture that
    nowhere lie over one another, so a shadow of it is as dark all over; `back` is how much
    further along the track a point lies for each metre across and down the picture."""
    ax, ay = np.array([point[:2] for ring in rings for point in ring]).T
    bx, by = np.array([point[:2] for ring in rings for point in (*ring[1:], ring[0])]).T
    owners = np.array([0, *(len(ring) for ring in rings[:-1])], dtype=np.intp).cumsum()
    edges = np.linspace(ay.min(), ay.max(), SHADOW_STRIPS + 1)
    # From where to where each outline reaches across the picture, a little inside the top and the
    # bottom of each strip.
    inset = (edges[1] - edges[0]) * 1e-3
    rows = np.stack([edges[:-1] + inset, edges[1:] - inset], axis=-1)
    share = (rows[..., None] - ay) / np.where(ay == by, 1.0, by - ay)
    crossed = (ay != by) & (share >= 0.0) & (share <= 1.0)
    at = ax + (bx - ax) * share
    lows = np.minimum.reduceat(np.where(crossed, at, np.inf), owners, axis=-1)
    highs = np.maximum.reduceat(np.where(crossed, at, -np.inf), owners, axis=-1)
    # One that ends within a strip is taken to run straight up and down there.
    lows, highs = (np.where(np.isfinite(each), each, each[:, ::-1]) for each in (lows, highs))
    strips: list[list[Row]] = []
    for (top, bottom), low, high in zip(
        itertools.pairwise(edges.tolist()), lows, highs, strict=True
    ):
        reached = np.flatnonzero(np.isfinite(low).all(axis=0))
        joined: list[tuple[float, float, float, float]] = []
        for a, d, b, e in sorted(np.concatenate([low, high]).T[reached].tolist()):
            # One that meets the last at the top or the bottom of the strip is made one with it,
            # which may then meet the one before.
            while joined and (a <= joined[-1][2] or d <= joined[-1][3]):
                pa, pd, pb, pe = joined.pop()
                a, d, b, e = min(pa, a), min(pd, d), max(pb, b), max(pe, e)
            joined.append((a, d, b, e))
        for a, d, b, e in joined:
            corners = [(a, top), (b, top), (e, bottom), (d, bottom)]
            strips.append([(x, y, x * back[0] + y * back[1]) for x, y in corners])
    return strips
