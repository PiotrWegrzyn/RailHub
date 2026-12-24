"""Builds what stands on the plots of towns, goes along their streets and closes these where track crosses
them, as far as the look trial has no model of it: the Python game's own lit models, face by face, as
godot/blender/build_things.py writes those of things.glb, each under a name such as "well_0". They go into
godot/models/street_things.glb, with their picture in godot/textures/street_things.webp.

    uv run python tools/godot/street_things.py [--keep=FOLDER] [--out=FOLDER [names…]]

What was built before is read back from the folder it was kept in: empty that when the game's models or this
file change. With --out the two files go into that folder's models and textures, only the things whose
names begin as told if any are, and nothing of the project is written."""

import itertools
import json
import math
import random
import struct
import sys
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from functools import cache
from pathlib import Path
from unittest.mock import patch as replaced

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GODOT = ROOT / "godot"
sys.path[:0] = [str(ROOT / "src"), str(GODOT / "blender")]

from railroads.ui.pixel.art import garden_fences

# A length of fence as the game has it, before build_things cuts it to what its districts want.
LENGTH, HALF = garden_fences.LENGTH, garden_fences.HALF

import build_things
from build_things import GRINDER, Mesh, Patch, Thing, model, packed, write
from estate_things import ESTATE_THINGS

from railroads.ui.pixel.art import (
    lit_scene,
    motor_parts,
    park_things,
    plain_things,
    street_parts,
)
from railroads.ui.pixel.art.level_crossings import HUTS, SIDES
from railroads.ui.pixel.art.lit_scene import LYING, Paint, Scene, Stuff, noise
from railroads.ui.pixel.art.plot_things import PLOT_THINGS
from railroads.ui.pixel.art.street_life import LIGHTS, PASSERS, built

garden_fences.LENGTH, garden_fences.HALF = LENGTH, HALF

# Pixels a metre of the picture, as many as things.glb has: all of it still lies in 4096 by 4096.
PX = 44.0

type Build = Callable[..., None]
type Face = Callable[..., None]


# What things are painted with. The game's grounds, cloth and leaves are as coarse as its pixels.

# The pictures the map's streets and squares are laid with (godot/game/map/street.gdshader): their places in
# paving.webp, how far each repeats in metres, how light they lie, and how wide a mower goes.
GRAVEL, GRASS, EARTH, SMALL_SETTS = 4, 5, 6, 2
REPEATS = {GRAVEL: 6.0, GRASS: 8.4, EARTH: 8.4, SMALL_SETTS: 8.4}
LIGHT = 1.3
MOWN = 1.6


def linear(colour: np.ndarray | Sequence[float]) -> np.ndarray:
    """The light, 0 to 1, that the colours of a picture stand for."""
    part = np.asarray(colour, dtype=np.float64) / 255
    return np.where(part <= 0.04045, part / 12.92, ((part + 0.055) / 1.055) ** 2.4)


def encoded(light: np.ndarray) -> np.ndarray:
    part = np.clip(light, 0, 1)
    return 255 * np.where(part <= 0.0031308, part * 12.92, 1.055 * part ** (1 / 2.4) - 0.055)


@cache
def paving(which: int) -> np.ndarray:
    """One of the pavings as light, as many pixels to a metre as our picture has."""
    whole = Image.open(GODOT / "textures" / "paving.webp").convert("RGB")
    wide, n = whole.width, round(REPEATS[which] * PX)
    part = linear(np.asarray(whole.crop((0, which * wide, wide, (which + 1) * wide))))
    bands = [Image.fromarray(part[..., k].astype(np.float32)) for k in range(3)]
    return np.stack([np.asarray(one.resize((n, n), Image.Resampling.BOX)) for one in bands], -1)


def paved(which: int, p: lit_scene._Spots) -> np.ndarray:
    tile = paving(which)
    n, each = len(tile), len(tile) / REPEATS[which]
    broad = 0.9 + 0.2 * noise(p.x, p.y, 6.2, 11 + which)
    spots = np.floor(p.y * each).astype(int) % n, np.floor(p.x * each).astype(int) % n
    return tile[spots] * (LIGHT * broad)[:, None]


def gravel(p: lit_scene._Spots) -> np.ndarray:
    return encoded(paved(GRAVEL, p) * linear(p.colour) / linear((204, 190, 160)))


def ground(p: lit_scene._Spots) -> np.ndarray:
    """Trodden earth, or mown grass where it is green, in swaths where the game has it frayed at its edges."""
    green = p.colour[:, 1] > p.colour[:, 0]
    grass = paved(GRASS, p) * (1.66, 1.72, 2.2) * ((p.colour[:, 1] / 118) ** 2.2)[:, None]
    swath = np.clip((np.abs((p.x / (2 * MOWN)) % 1.0 * 2 - 1) - 0.5) * 2 * MOWN / 0.12, -1, 1)
    grass *= np.where(p.measure[:, 0] > 0, 1 + 0.09 * swath, 1.0)[:, None]
    bare = paved(EARTH, p) * linear(p.colour) / linear((158, 134, 98)) * (1.02, 1.0, 0.94)
    return encoded(np.where(green[:, None], grass, bare))


def wet_setts(p: lit_scene._Spots) -> np.ndarray:
    """The small setts of a square dark with water, which gives back a little of the sky."""
    sky = 0.05 * np.clip(2 * noise(p.x, p.y, 1.1, 361) - 0.6, 0, 1)
    return encoded(paved(SMALL_SETTS, p) * (0.46, 0.50, 0.53) + sky[:, None] * (0.8, 1.0, 1.1))


def still(p: lit_scene._Spots) -> np.ndarray:
    """Still water of its own colour, darker where a pond is deep, with pale patches of sky in it."""
    own, half = linear(p.colour), np.maximum(p.size / 2, 0.1)
    out = np.hypot(p.s / half[:, 0] - 1, p.t / half[:, 1] - 1)
    deep = np.clip((1.0 - out) / 0.5, 0, 1) * (p.measure[:, 0] < 0.55)
    sky = np.clip(1.6 * noise(p.x, p.y, 2.6, 363) + 0.5 * noise(p.x, p.y, 0.8, 364) - 0.9, 0, 1)
    dark = own * (1 - 0.45 * deep)[:, None]
    return encoded(dark + (np.array((0.30, 0.38, 0.42)) - dark) * (0.45 * sky)[:, None])


def canvas(p: lit_scene._Spots) -> np.ndarray:
    """Cloth in soft folds that run on from one face into the next."""
    x, y = p.x + 0.6 * p.y, p.y - 0.4 * p.x
    fold = 0.7 * noise(0.5 * x, 2.0 * p.z + 0.7 * y, 0.8, 211) + 0.3 * noise(x, y + p.z, 0.35, 213)
    return p.colour * (0.84 + 0.28 * fold)[:, None]


def slab(p: lit_scene._Spots) -> np.ndarray:
    """Concrete or stone, a little lighter here and darker there."""
    broad = noise(p.x, p.y + p.z, 0.9, 131) + 0.6 * noise(p.x, p.y + p.z, 0.22, 133)
    return p.colour * (0.86 + 0.16 * broad)[:, None]


lit_scene._LOOKS |= {
    Stuff.GRAVEL: gravel,
    Stuff.EARTH: ground,
    Stuff.YARD: ground,
    Stuff.SETTS: wet_setts,
    Stuff.POOL: still,
    Stuff.CANVAS: canvas,
    Stuff.CONCRETE: slab,
}

# Clipped leaves, as dark as the trees of the map.
_leafage = build_things.leafage
build_things.leafage = lambda tone, s, t, face: _leafage(0.78 * tone, s, t, face)


# What the game leaves open, crooked or sunk in, as it is too small to be seen in its sprites.


@contextmanager
def faced(s: Scene, change: Callable[[Face], Face]) -> Iterator[None]:
    """Every face of what is built within is laid by what `change` makes of the way it was laid before."""
    before = s.__dict__.get("face")
    s.face = change(s.face)  # type: ignore[method-assign]
    try:
        yield
    finally:
        if before is None:
            del s.face
        else:
            s.face = before  # type: ignore[method-assign]


def framed(s: Scene) -> None:
    """Measures every face by how big it is, and glazes it with whole panes. The game goes by how big it was before
    its thing was drawn half as big again, and cuts off the panes at its edge."""
    first = 0
    for k, many in enumerate(s.counts):
        at, paint = np.array(s.corners[first : first + many]), s.paints[k]
        first += many
        s.sizes[k] = wide, high = tuple(float(np.ptp(at @ way[k])) for way in (s.along, s.up))
        if paint.stuff == Stuff.GLAZED:
            panes = max(1, round(wide / paint.wide)), max(1, round(high / paint.high))
            s.paints[k] = replace(paint, wide=wide / panes[0], high=high / panes[1])


# From how many ways round a thing is looked at for faces that show their backs, and how steeply, as the map
# shows it; how many pixels it is across then, and how many of them a back that shows takes.
WAYS, PITCH = 12, math.atan(1 / math.sqrt(2))
ACROSS, SHOWS = 520, 5


def lined(s: Scene) -> None:
    """Gives a second side to each face whose back shows, such as the inside of a crate."""
    faces = lit_scene._turned(s, 0.0, False)
    true = replace(faces, normal=lit_scene._true_normals(faces))
    every = np.flatnonzero((faces.flags & lit_scene.UNSEEN) == 0)
    each = float(np.clip(ACROSS / max(np.ptp(faces.points, axis=0).max(), 0.1), 12.0, 90.0))
    for turn in (np.arange(WAYS) + 0.5) * math.tau / WAYS:
        c, n = math.cos(turn), math.sin(turn)
        eye = np.array((c * math.cos(PITCH), n * math.cos(PITCH), math.sin(PITCH)))
        axes = np.stack([(-n, c, 0.0), np.cross(eye, (-n, c, 0.0)), eye])
        flat = faces.points @ axes[:2].T * each
        left, top = (np.floor(flat.min(0)).astype(int) - 2).tolist()
        wide, high = (np.ceil(flat.max(0)).astype(int) + 2 - (left, top)).tolist()
        sight = lit_scene._Sight(axes, each, left, top, wide, high)
        front, _ = lit_scene._seen(true, every, sight, both_sides=False)
        near, which = lit_scene._seen(true, every, sight, both_sides=True)
        behind = which[(near > front + 0.004) & (which >= 0)]
        many = np.bincount(behind, minlength=len(true.counts))
        for k in np.flatnonzero((many >= SHOWS) & (true.normal @ eye < 0)).tolist():
            s.sided[k] = False


_ropes = build_things.ropes


def finished(s: Scene) -> None:
    _ropes(s)
    framed(s)
    lined(s)


build_things.ropes = finished

_limb = street_parts.limb


def limb(s: Scene, points, thick, coat, sides: int = 7, ends: bool = False) -> None:
    """The game's round limb with its sides running straight along it, where the game's turn about wherever it
    comes to stand upright, and closed where it is a hoop."""
    unit, cross = street_parts.unit, street_parts.cross
    hoop = len(points) > 2 and math.dist(points[0], points[-1]) < 1e-6
    ways = [np.array(unit(np.subtract(b, a))) for a, b in itertools.pairwise(points)]
    rings, side = [], None
    for k, (point, out) in enumerate(zip(points, thick, strict=True)):
        before = ways[k - 1] if k or hoop else ways[0]
        after = ways[k % len(ways)] if k < len(ways) or hoop else ways[-1]
        way = np.array(unit(before + after))
        if side is None:
            side = np.array(cross(way, (0, 0, 1) if abs(way[2]) < 0.92 else (1, 0, 0)))
        side = np.array(unit(side - side @ way * way))
        up = cross(side, way)
        turns = (math.tau * (n + 0.5) / sides for n in range(sides))
        rings.append([street_parts._moved(point, side.tolist(), up, out, a) for a in turns])
    end = coat if isinstance(coat, Paint) else coat(0, 0, (0.0, 0.0, 1.0))
    street_parts.loft(s, rings, coat, (end, end) if ends else (None, None))


for _module in list(sys.modules.values()):
    if getattr(_module, "limb", None) is _limb:
        _module.limb = limb  # type: ignore[attr-defined]

_patch = motor_parts.Skin.patch


def met(
    self: motor_parts.Skin, s: Scene, u, strip, paint, off=0.005, sides=(-1.0, 1.0), lean=(0.0, 0.0)
) -> None:
    """The game's window or lamp laid on the skin of a car, its pieces meeting where that bends."""
    pieces: list[tuple] = []
    with faced(s, lambda _: lambda *face: pieces.append(face)):
        _patch(self, s, u, strip, paint, off, sides, lean)
    feet = [np.round(np.array(corners) - off * np.array(way), 4) for corners, _, way in pieces]
    ways: dict[tuple[float, ...], np.ndarray] = {}
    for (_, _, way), some in zip(pieces, feet, strict=True):
        for foot in map(tuple, some.tolist()):
            ways[foot] = ways.get(foot, 0.0) + np.array(way)
    for (_, colour, way), some in zip(pieces, feet, strict=True):
        out = [street_parts.unit(ways[foot]) for foot in map(tuple, some.tolist())]
        s.face((some + off * np.array(out)).tolist(), colour, way)


def followed(self: motor_parts.Skin, s: Scene, points, wide: float, paint: Paint) -> None:
    """The game's line over the skin of a car, bent wherever that is, so that it never sinks into it."""
    for (u0, k0), (u1, k1) in itertools.pairwise(points):
        bends = {0.0, 1.0}
        bends |= {(u - u0) / (u1 - u0) for u in self.us if min(u0, u1) < u < max(u0, u1)}
        bends |= {(k - k0) / (k1 - k0) for k in range(1, 6) if min(k0, k1) < k < max(k0, k1)}
        bends |= {(a + b) / 2 for a, b in itertools.pairwise(sorted(bends))}
        line = [(u0 + (u1 - u0) * t, k0 + (k1 - k0) * t) for t in sorted(bends)]
        for side in (-1.0, 1.0):
            for a, b in itertools.pairwise([self.at(u, k, 0.006, side) for u, k in line]):
                s.bar(a, b, wide, paint)


motor_parts.Skin.patch, motor_parts.Skin.line = met, followed

CUT = Paint((214, 180, 128))


def sawn(build: Build) -> Build:
    """Trunks and poles closed at their ends, where pale wood shows."""
    loft = street_parts.loft

    def closed(s: Scene, sections, coat, ends=(None, None), closed=True) -> None:
        loft(s, sections, coat, (CUT, CUT) if len(sections) == 2 else ends, closed)

    def lay(s: Scene, look: int = 0) -> None:
        with replaced.object(street_parts, "loft", closed):
            build(s, look)

    return lay


def hedge(s: Scene, look: int = 0) -> None:
    """The game's clipped hedge, closed at its ends."""
    loft, leaves = garden_fences.loft, garden_fences.LEAVES
    closed = lambda s, sections, coat, ends=None: loft(s, sections, coat, (leaves, leaves))
    with replaced.object(garden_fences, "loft", closed):
        garden_fences.hedge(s, look)


def rowing_boat(s: Scene, look: int = 0) -> None:
    """The game's boat, its planks bent alike inside and outside, or the one side would come through the other."""

    def bent(put: Face) -> Face:
        def face(corners, paint, normal=None, along=None) -> None:
            if len(corners) != 4:
                put(corners, paint, normal, along)
                return
            a, b, c, d = corners
            for three in ((a, b, c), (a, c, d)):
                if max(map(abs, street_parts.across(three))) > 1e-9:
                    put(three, paint, normal, along or np.subtract(b, a).tolist())

        return face

    with faced(s, bent):
        park_things.rowing_boat(s, look)


# What lies flat.

# How high over the plain the lowest sheet of it lies, a little over the one the ground of towns is painted
# on, how much higher each that lies on that, and how far what is heaped up on the ground is lifted.
LOWEST, STEP, HEAPED = 0.045, 0.012, 0.035
# How much higher the walks that run into others lie than those, and each look of what is strewn about than the
# one before it.
OVER = {"gate_walk": 0.01, "gravel_place": 0.01}
STREWN = {"trodden": 0.01}
# What is paved with slabs.
SLABS = ("terrace", "paved_drive")
# How far apart the corners of a frayed edge are, in metres.
FRAYED = 0.12


def heights(build: Build, look: int, size: float) -> list[float]:
    """How high the level sheets of a thing lie in the game, the lowest first, in metres."""
    s = Scene()
    with s.placed(scale=size):
        build(s, look)
    found, first = set(), 0
    for many, flags in zip(s.counts, s.flags, strict=True):
        ups = [z for _, _, z in s.corners[first : first + many]]
        first += many
        if flags & LYING and max(ups) - min(ups) < 1e-6:
            found.add(round(ups[0], 5))
    return sorted(found)


def frayed(corners: Sequence[Sequence[float]], edge: float, size: float) -> list[tuple[float, ...]]:
    """The outline of an oblong of ground whose edges, `edge` metres wide, the grass breaks up as the game has it:
    going round it, as far out from its middle as it is solid all the way."""
    at = np.array(corners, dtype=np.float64)[:, :2] * size
    middle, half = (at.min(0) + at.max(0)) / 2, np.ptp(at, axis=0) / 2
    turns = np.linspace(0, math.tau, round(4 * half.sum() / FRAYED), endpoint=False)
    ways = np.stack([np.cos(turns), np.sin(turns)], 1)
    reach = np.min(half / np.maximum(np.abs(ways), 1e-9), axis=1)
    steps = np.linspace(0, 1, 160) * reach[:, None]
    x, y = (middle + (steps[..., None] * ways[:, None]).reshape(-1, 2)).astype(np.float32).T
    left, top = (middle - half).astype(np.float32)
    whole, measure = (np.full((len(x), 2), pair, np.float32) for pair in (2 * half, (edge, 0)))
    spots = lit_scene._Spots(x - left, y - top, x, y, x, whole, measure, x, x)
    solid = lit_scene._frayed(spots).reshape(steps.shape) > 0.5
    ends = np.where(solid.all(1), steps.shape[1] - 1, np.argmin(solid, axis=1))
    rim = middle + np.take_along_axis(steps, ends[:, None], 1) * ways
    return [(u / size, v / size, corners[0][2]) for u, v in rim.tolist()]


def put_down(s: Scene, put: Face, *face: object) -> None:
    """Lays a face where it is, which build_things would lift if it were told to lie on the ground."""
    flags, s._flags = s._flags, s._flags & ~LYING
    put(*face)
    s._flags = flags


def laid(kind: str, build: Build) -> Build:
    """One of the game's models of what lies on the ground, each of its sheets a step over the one it lies on, and
    cut out where the grass comes through at its edges: the game lets those fade."""
    size = PLOT_THINGS[kind].size

    def lay(s: Scene, look: int = 0) -> None:
        every = heights(build, look, size)
        over = OVER.get(kind, 0.0) + look * STREWN.get(kind, 0.0)

        def lifted(put: Face) -> Face:
            def face(corners, paint, normal=None, along=None) -> None:
                if not s._flags & LYING:
                    put(corners, paint, normal, along)
                    return
                ups, by = [z * size for _, _, z in corners], HEAPED
                if max(ups) - min(ups) < 1e-6:
                    by = LOWEST + STEP * every.index(round(ups[0], 5)) + over - ups[0]
                corners = [(u, v, z + by / size) for u, v, z in corners]
                if paint.stuff == Stuff.YARD:
                    corners = frayed(corners, paint.wide, size)
                elif paint.stuff == Stuff.HAY and paint.colour[1] > paint.colour[0]:
                    paint = Paint(paint.colour, Stuff.YARD)
                elif paint.stuff == Stuff.PLAIN and kind in SLABS:
                    paint = Paint(paint.colour, Stuff.CONCRETE)
                put_down(s, put, corners, paint, normal, along)

            return face

        with faced(s, lifted):
            build(s, look)

    return lay


def gravel_place(s: Scene, look: int = 0) -> None:
    """The game's round place of gravel, a little higher in its middle, so that two side by side meet in a line."""
    rim = [(math.cos(math.tau * k / 36), math.sin(math.tau * k / 36)) for k in range(37)]
    high = LOWEST + STEP + OVER["gravel_place"]
    edge = [(4.14 * c, 4.14 * n, LOWEST) for c, n in rim[:-1]]
    s.face(edge, park_things.EDGING, (0, 0, 1), (1, 0, 0))
    for k in range(0, 36, 3):
        part = [(0.0, 0.0, high + 0.02), *((4.0 * c, 4.0 * n, high) for c, n in rim[k : k + 4])]
        s.face(part, park_things.GRAVEL, (0, 0, 1), (1, 0, 0))


def dug_patch(s: Scene, look: int = 0) -> None:
    """The game's dug ground with the ends of its ridges closed."""

    def closed(put: Face) -> Face:
        def face(corners, paint, normal=None, along=None) -> None:
            put(corners, paint, normal, along)
            if paint.stuff == Stuff.EARTH and normal[0] > 0:
                (u, a, top), (_, b, _), (foot, d, _), (_, c, _) = corners
                for v, end, way in ((a, c, -1.0), (b, d, 1.0)):
                    ridge = [(u, v, top), (2 * u - foot, end, 0.0), (foot, end, 0.0)]
                    put(ridge, paint, (0, way, 0.3))

        return face

    with faced(s, closed):
        plain_things.dug_patch(s, look)


def loose_straw(s: Scene, look: int = 0) -> None:
    """Straw trodden into the stones, armfuls of it lying flat and stalks all round, where the game has a sheet that
    fades towards its edges."""
    rng = random.Random(610 + look)
    a, b = ((2.2, 2.8), (3.0, 2.0))[look % 2]
    straw = Paint((214, 184, 112), Stuff.HAY)

    def spot(most: float) -> tuple[float, float]:
        far, turn = most * math.sqrt(rng.random()), rng.uniform(0, math.tau)
        return a * far * math.cos(turn), b * far * math.sin(turn)

    for n in range(26):
        (u, v), size, rim = spot(0.8), rng.uniform(0.18, 0.46), []
        for k in range(11):
            turn, far = math.tau * (k + rng.uniform(-0.3, 0.3)) / 11, size * rng.uniform(0.62, 1.15)
            rim.append(
                (u + far * math.cos(turn), v + 0.8 * far * math.sin(turn), LOWEST + 0.001 * n)
            )
        s.face(rim, straw.toned(rng.uniform(0.9, 1.06)), (0, 0, 1))
    for _ in range(330):
        (u, v), turn, long = spot(1.05), rng.uniform(0, math.pi), rng.uniform(0.1, 0.24)
        c, n, z = math.cos(turn), math.sin(turn), rng.uniform(0.072, 0.09)
        stalk = [
            (u + x * long * c - y * n, v + x * long * n + y * c, z + 0.3 * (y + 0.016))
            for x, y in ((-1, -0.016), (1, -0.016), (1, 0.016), (-1, 0.016))
        ]
        s.face(stalk, Paint(straw.colour).toned(rng.uniform(0.82, 1.14)), (0, 0, 1))


def wet_stones(s: Scene, look: int = 0) -> None:
    """The game's wet paving, reaching as far as the splashes do."""
    rng = random.Random(620)
    waves = [(3 + 2 * k, rng.uniform(0, math.tau), 0.16 / (k + 2)) for k in range(5)]
    rim = []
    for a in (math.tau * k / 72 for k in range(72)):
        far = 3.45 + sum(by * math.sin(many * a + shift) for many, shift, by in waves)
        rim.append((far * math.cos(a), far * math.sin(a), build_things.PAVED + 0.002))
    s.face(rim, Paint((116, 128, 134), Stuff.SETTS), (0, 0, 1), (1, 0, 0))


def closing(build: Build) -> Build:
    """What closes a road at a crossing, the line painted before it lying over the road."""

    def stand(s: Scene) -> None:
        def lifted(put: Face) -> Face:
            def face(corners, *more: object) -> None:
                if s._flags & LYING:
                    corners = [(u, v, z + LOWEST) for u, v, z in corners]
                put_down(s, put, corners, *more)

            return face

        with faced(s, lifted):
            build(s)

    return stand


BUILT: dict[str, Build] = {
    "loose_straw": loose_straw,
    "wet_stones": wet_stones,
    "hedge": hedge,
    "rowing_boat": rowing_boat,
    "stump": sawn(plain_things.stump),
    "timber": sawn(plain_things.timber),
    "gravel_place": gravel_place,
    "dug_patch": laid("dug_patch", dug_patch),
}
BUILT |= {
    kind: laid(kind, built(one.build))
    for kind, one in PLOT_THINGS.items()
    if (one.flat or kind == "chicken_run") and kind not in BUILT
}
build_things.MENDED |= {PLOT_THINGS[kind].build: build for kind, build in BUILT.items()}
build_things.MENDED |= {f"level_crossings.{look}": closing(build) for look, build in SIDES.items()}
build_things.MENDED |= {f"huts.{look}": build for look, build in HUTS.items()}


# What there is to build.


# What a gardener's wheelbarrow is called: a coster's on the roads is a barrow too.
CALLED = {"barrow": "garden_barrow"}


def asked_for() -> dict[str, Thing]:
    """All that the game sets down on plots, along streets and at crossings."""
    found = {}
    for kind, one in PLOT_THINGS.items():
        size, name = GRINDER if kind == "organ_grinder" else one.size, CALLED.get(kind, kind)
        found |= {f"{name}_{look}": Thing(one.build, look, size, PX) for look in range(one.looks)}
    for kind, one in PASSERS.items():
        found |= {f"{kind}_{look}": Thing(one.build, look, 1.0, PX) for look in range(one.looks)}
    single = {f"lamp_{kind}": build for kind, build in LIGHTS.items()}
    single |= {"lamp_gas": "street_lamps.gas_lamp"}
    single |= {f"crossing_{look}": f"level_crossings.{look}" for look in SIDES}
    single |= {f"hut_{look}": f"huts.{look}" for look in HUTS}
    return found | {f"{kind}_0": Thing(build, None, 1.0, PX) for kind, build in single.items()}


def lacking(things: dict[str, Thing], there: set[str]) -> list[str]:
    """What the trial has none of. Its housing estate has other things under some of these names, its lengths of fence
    are shorter than those the game sets round its plots, and its boat is open at the stern."""
    unlike = {name for name in there if name.rpartition("_")[0] in (*ESTATE_THINGS, "rowing_boat")}
    unlike |= {name for name, one in things.items() if one.build.startswith("garden_fences.")}
    return [name for name in things if name not in there or name in unlike]


def held(path: Path) -> set[str]:
    """The names of the things in a file."""
    with path.open("rb") as file:
        told = json.loads(file.read(struct.unpack("<5I", file.read(20))[3]))
    return {node["name"] for node in told["nodes"]}


def main() -> None:
    flags = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
    begins = tuple(a for a in sys.argv[1:] if not a.startswith("--"))
    if begins and "out" not in flags:
        sys.exit("Only some of the things would be written over all of them: say --out=FOLDER.")
    out, keep = Path(flags.get("out", GODOT)), Path(flags.get("keep", "."))
    things = asked_for()
    names = [
        name
        for name in lacking(things, held(GODOT / "models" / "things.glb"))
        if name.startswith(begins or "")
    ]
    kept = [keep / f"{name}.pickle" if "keep" in flags else None for name in names]
    with ProcessPoolExecutor(3) as pool:
        made = pool.map(model, [things[name] for name in names], kept, chunksize=2)
        meshes: dict[str, tuple[Mesh, list[Patch]]] = dict(zip(names, made, strict=True))
    sheet = packed(meshes)
    Image.fromarray(sheet).save(out / "textures" / "street_things.webp", quality=92, method=4)
    write(out / "models" / "street_things.glb", {name: mesh for name, (mesh, _) in meshes.items()})
    count = {name: len(mesh.at) // 3 for name, (mesh, _) in meshes.items()}
    print(len(count), "things,", sum(count.values()), "triangles, picture", sheet.shape[1::-1])
    print("dearest", sorted(count.items(), key=lambda one: -one[1])[:14])


if __name__ == "__main__":
    main()
