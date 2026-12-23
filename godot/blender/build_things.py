"""What stands and moves about the villages and towns of the Godot trial: the game's own lit models as meshes.

The gardens, squares, markets and streets of the game are laid out with models in metres (`railroads.ui.pixel.art`), which its
sprites are drawn of. Here the same models are written out as they are, face by face, so a stall, a carriage or a lady with a
parasol stands in the trial as it does in the game, only solid and in the scene's own light.

A plain face has its colour in its corners. One of boards, tiles, windows, letters or anything else with a look of its own is
painted by the game's own painter onto a patch of one picture for all of them. So everything has one material, and as many of a
kind as a town needs are drawn at once. What is round is smoothed. The frame is Godot's: x is where a thing faces or goes, y is up
and z to its right.

    uv run python godot/blender/build_things.py OUT [kinds…] [--of=godot/districts.json,godot/orchards.json] [--keep=FOLDER]

Only the kinds named are built, or what a layout has of them, or all. What was built before is read back from the folder it was kept
in: empty that when the game's own models change.
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import math
import pickle
import struct
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
from typing import NamedTuple
from unittest.mock import patch as replaced

import numpy as np
from estate_things import ESTATE_THINGS
from PIL import Image

from railroads.ui.pixel.art import deco_towers, garden_fences, lit_scene, market_things, tower_parts
from railroads.ui.pixel.art.lit_scene import CLEAR, LYING, UNSEEN, Paint, Scene, Stuff
from railroads.ui.pixel.art.plot_things import PLOT_THINGS
from railroads.ui.pixel.art.street_life import LIGHTS, PASSERS, built
from railroads.ui.pixel.art.street_parts import facing

PATCH_PX, SHEET = 44.0, 4096
"""Pixels a metre of a patch and the width of the picture they lie in."""
TOWER_PX = 22.0
"""Pixels a metre of a skyscraper's patches, which nobody comes as near to."""
TOWERS = {
    "tower_radiator": ("deco_towers.radiator_building", 103.0),
    "tower_city_hall": ("deco_towers.city_hall", 121.0),
    "tower_rose": ("slim_towers.rose_hill", 127.0),
    "tower_fifth": ("slim_towers.fifth_avenue", 136.0),
    "tower_park": ("slim_towers.park_avenue", 152.0),
    "tower_broad": ("slim_towers.broad_street", 151.0),
}
"""The game's slender skyscrapers and how many metres high each stands. The game has to fit them into half a hex, so its own have storeys
of a metre and a half and end at some 60 metres, less than half as high as they are beside its houses. Here the first two stand as high as
the real ones, whose floors they have, and the rest, which have fewer floors than theirs, as high as so many floors of 3.5 to 4 metres
are. They have a front, looking where a home's does, and a side on its right, and no others: the scene is only ever seen from there."""
CREASE = math.cos(math.radians(50))
"""Faces that meet at less than this are smoothed into one another."""
PAVED = 0.05
"""Setts that lie lower than this under a thing are left out: the ground is the district's to pave."""
LAID = 0.03
"""How far what a thing lies or stands on, such as a picnic's cloth or the straw of a pen, is lifted over the sheet the ground is painted
on. Straw strewn thin round a thing stays under it: a mesh cannot fray out as the game's does."""
LEAF = 0.05
"""How big a leaf of a clipped hedge is, in metres."""
FENCE = 4.5
"""How long a length of fence is, half a plot."""
SELLER, GRINDER = 1.15, 1.2
"""How many times life size who sells from a stall or plays on a bandstand is built, and the organ grinder with his organ. The game has
them as much too big as the stall they stand at, which shows as soon as others walk beside them."""
garden_fences.LENGTH, garden_fences.HALF = FENCE, FENCE / 2 + 0.03

Points = np.ndarray


class Mesh(NamedTuple):
    """Triangles: three corners each, with their normals, their colours and their places in the picture."""

    at: np.ndarray
    normal: np.ndarray
    colour: np.ndarray
    place: np.ndarray


class Patch(NamedTuple):
    """A piece of the picture, its first line at the top, and what of a mesh it covers."""

    picture: np.ndarray
    corners: slice
    s: np.ndarray
    t: np.ndarray


def ropes(s: Scene) -> None:
    """Ropes, wires and thin rails as three-sided bars: the game turns a flat strip to its viewer."""
    frames, s._frames = s._frames, [lit_scene._HERE]
    for a, b, wide, paint in list(s._strips):
        way = np.subtract(b, a)
        if (long := float(np.linalg.norm(way))) < 1e-6:
            continue
        way = way / long
        side = np.cross(way, (0, 0, 1) if abs(way[2]) < 0.9 else (1, 0, 0))
        side = side / np.linalg.norm(side)
        up, r = np.cross(side, way), max(wide, 0.02) * 0.6
        ring = [r * (math.cos(t) * side + math.sin(t) * up) for t in (0.5, 2.6, 4.7)]
        for k in range(3):
            p, q = ring[k], ring[(k + 1) % 3]
            face = [np.add(a, p), np.add(b, p), np.add(b, q), np.add(a, q)]
            s.face([tuple(map(float, c)) for c in face], paint, tuple(map(float, p + q)))
    s._strips.clear()
    s._frames = frames


def smoothed(at: Points, normal: Points, thing: np.ndarray) -> Points:
    """Each corner's normal: that of its face and of all that meet it there in the same thing, unless across a crease."""
    key = np.concatenate([np.round(at * 2000), thing[:, None]], 1).astype(np.int64)
    _, same = np.unique(key, axis=0, return_inverse=True)
    order = np.argsort(same, kind="stable")
    ends = np.flatnonzero(np.diff(same[order], prepend=-1, append=-1))
    out = normal.copy()
    for first, last in itertools.pairwise(ends):
        some = order[first:last]
        if len(some) > 1:
            ways = normal[some]
            near = ways @ ways.T > CREASE
            out[some] = near @ ways
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def cut(ring: Points, way: Points) -> list[int]:
    """The corners of the triangles a flat face with some corners falls into, though it may bend inwards."""
    first = np.cross(way, (0.0, 0.0, 1.0) if abs(way[2]) < 0.9 else (1.0, 0.0, 0.0))
    first /= np.linalg.norm(first)
    flat = np.stack([ring @ first, ring @ np.cross(way, first)], 1)
    left, out = list(range(len(ring))), []

    def turn(a: int, b: int, c: int) -> float:
        p, q = flat[b] - flat[a], flat[c] - flat[a]
        return float(p[0] * q[1] - p[1] * q[0])

    while len(left) > 3:
        for k in range(len(left)):
            a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
            if turn(a, b, c) <= 1e-12:
                continue
            within = (p for p in left if p not in (a, b, c))
            if any(
                turn(a, b, p) >= 0 and turn(b, c, p) >= 0 and turn(c, a, p) >= 0 for p in within
            ):
                continue
            out += [a, b, c]
            left.remove(b)
            break
        else:
            return out + [
                i for j in range(1, len(left) - 1) for i in (left[0], left[j], left[j + 1])
            ]
    return out + left


def shown(colour: np.ndarray) -> np.ndarray:
    """Colours a picture can hold: what glows brighter than white keeps its hue."""
    most = np.maximum(colour.max(-1, keepdims=True), 255.0)
    return np.clip(colour * (255.0 / most), 0, 255).astype(np.uint8)


def leafage(tone: Points, s: Points, t: Points, face: int) -> Points:
    """Clipped box, leaf by leaf: the outer ones in the light, dark gaps between them and here and there a young shoot. The game's own
    leaves are as coarse as its pixels."""
    clump = lit_scene.noise(s + face * 0.37, t + face * 0.71, 0.4, 241)
    row = np.floor(t / LEAF).astype(np.int64)
    cell = np.floor(s / LEAF + 0.5 * (row % 2)).astype(np.int64)
    leaf = lit_scene.table_hash(cell + 31 * face, row, 242)
    young = lit_scene.table_hash(cell + 17 * face, row, 243) > 0.9
    light = 0.5 + 0.5 * clump + 0.6 * leaf + 0.25 * young
    return tone * light[:, None] * np.where(young[:, None], (1.2, 1.12, 0.6), (1.1, 1.06, 0.62))


def straw(tone: Points, spots: Points) -> Points:
    """Loose hay or straw, stalk over stalk: hanging down where it is stacked, lying every way where it is strewn. The game's own runs in
    whorls when it is looked at this near."""
    x, y, z = spots.T
    lit = np.zeros(len(x))
    for k in range(5):
        c, d = math.cos(0.3 + 0.63 * k), math.sin(0.3 + 0.63 * k)
        across, down = c * x + d * y, z + 0.9 * (c * y - d * x)
        stalk = lit_scene.noise(30.0 * across + 2.5 * down, 3.0 * down, 1.0, 251 + k)
        lit = np.maximum(lit, (1.0 - 0.05 * k) * stalk)
    armful = lit_scene.noise(x + 0.55 * y, z + 0.8 * y, 0.5, 250)
    return tone * (1.06, 1.0, 0.82) * (0.98 * lit + 0.34 * armful + 0.02)[:, None]


def brought_down(kind: str) -> Callable[[Scene, int], None]:
    """One of the game's models whose people, the last it builds, are brought down to about the size of all others with what they hold."""
    module, name = kind.split(".")
    place = import_module(f"railroads.ui.pixel.art.{module}")

    def build(s: Scene, look: int) -> None:
        people: list[tuple[int, int, lit_scene._Frame]] = []

        def noted(draw: Callable[..., object]) -> Callable[..., object]:
            def drawn(scene: Scene, who: object) -> object:
                people.append((len(scene.corners), len(scene._strips), scene._frames[-1]))
                return draw(scene, who)

            return drawn

        size = float(np.linalg.norm(s._frames[-1].m[2]))
        with replaced.multiple(place, man=noted(place.man), woman=noted(place.woman)):
            getattr(place, name)(s, look)
        people.append((len(s.corners), len(s._strips), s._frames[-1]))
        for (first, line, frame), (last, end, _) in itertools.pairwise(people):
            foot, k = np.array(frame.point((0.0, 0.0, 0.0))), SELLER / size
            near = lambda p, foot=foot, k=k: tuple(map(float, foot + k * (np.array(p) - foot)))
            s.corners[first:last] = map(near, s.corners[first:last])
            s._strips[line:end] = [
                (near(a), near(b), k * wide, paint) for a, b, wide, paint in s._strips[line:end]
            ]

    return build


def bandstand(s: Scene, look: int) -> None:
    """The game's bandstand with the gap under its lantern shut, which the sun of the scene would shine through."""
    brought_down("park_things.bandstand")(s, look)
    roof = Paint(((106, 138, 120), (172, 78, 62))[look % 2])
    s.lathe([(5.07, 0.44), (5.11, 0.34)], roof, sides=8)


def market_hall(s: Scene, look: int) -> None:
    """The game's market hall, its plain floor laid with slabs of stone inside a rim, and its studs ending under the tiles, not in them."""
    built("market_things.market_hall")(s, look)
    eaves, first = s._frames[-1].point((0.0, 0.0, 4.75))[2], 0
    for many, paint in zip(s.counts, s.paints, strict=True):
        some = slice(first, first := first + many)
        if paint.stuff == Stuff.TIMBER:
            s.corners[some] = [
                (x, y, z - 0.12 * (abs(z - eaves) < 0.01)) for x, y, z in s.corners[some]
            ]
    a, b = (half - 0.1 for half in market_things.HALL)
    floor = [(-a, -b, 0.165), (a, -b, 0.165), (a, b, 0.165), (-a, b, 0.165)]
    s.face(floor, Paint((176, 166, 146), Stuff.ASHLAR), (0, 0, 1))


def city_hall(s: Scene) -> None:
    """The game's city hall, with steps up to its columns that a person can climb, and its panes before the walls they stand in: the game
    paints them over those, in the same plane."""
    size = s._frames[-1].m[2][2]

    def portico(s: Scene, half: float, back: float, high: float) -> None:
        out, u, step = back + 1.5, (-half - 0.15, half + 0.15), 0.16 / size
        many = round(0.45 / step)
        for k in range(many):
            reach = (back, out + 0.12 + (many - k) * 0.32 / size)
            s.box((-half - 0.3, half + 0.3), reach, (step * k, step * (k + 1)), deco_towers.STEPS)
        lit = tower_parts.glow((232, 160, 84), 0.9)
        s.box((-half, half), (back - 0.2, back + 0.1), (0.4, high), lit)
        hall, bronze = tower_parts.Side(s, (-half, back + 0.1)), Paint((96, 72, 50))
        head = 0.45 + 2.7 / size
        hall.patch((0.0, 2 * half), (head, head + 0.3 / size), bronze, 0.03)
        for at in tower_parts.marks(2 * half, 24):
            hall.patch((at - 0.05 / size, at + 0.05 / size), (0.45, head), bronze, 0.02)
        for at in tower_parts.marks(2 * half - 0.7, 7):
            s.post(at - half + 0.35, out - 0.35, (0.45, high), 0.2, deco_towers.SANDSTONE_PIER)
        s.box(
            u, (back - 0.2, out), (high, high + 1.1), deco_towers.SANDSTONE, deco_towers.HALL_ROOF
        )
        front, long = tower_parts.Side(s, (u[0], out)), u[1] - u[0]
        front.patch((0.0, long), (high + 0.25, high + 0.75), deco_towers.TILE_YELLOW, 0.03)
        band = (high + 0.28, high + 0.72)
        deco_towers._zigzag(front, long, band, 14, deco_towers.TILE_RED, 0.05)

    grid = dataclasses.replace(deco_towers.HALL_GRID, deep=0.17)
    with replaced.multiple(deco_towers, _portico=portico, HALL_GRID=grid):
        deco_towers.city_hall(s)


MENDED: dict[str, Callable[..., None]] = {
    "deco_towers.city_hall": city_hall,
    "park_things.bandstand": bandstand,
    **{kind: brought_down(kind) for kind in ("market_things.stall", "square_things.flower_seller")},
    "market_things.market_hall": market_hall,
    **{kind: build for kind, (build, _, _) in ESTATE_THINGS.items()},
}


def patch(faces: lit_scene._Faces, face: int, points: Points, corners: slice, px: float) -> Patch:
    """What the game paints on one face, as a picture."""
    origin, along, up = faces.origin[face], faces.along[face], faces.up[face]
    s, t = (points - origin) @ along, (points - origin) @ up
    wide, high = max(float(s.max()), 1e-3), max(float(t.max()), 1e-3)
    n, m = (max(3, min(1400, math.ceil(v * px))) for v in (wide, high))
    u, v = np.meshgrid((np.arange(n) + 0.5) / n * wide, (np.arange(m) + 0.5) / m * high)
    spots = origin + u.ravel()[:, None] * along + v.ravel()[:, None] * up
    if faces.stuff[face] == Stuff.LEAVES:
        colour = leafage(faces.colour[face], u.ravel(), v.ravel(), face)
    elif faces.stuff[face] == Stuff.HAY:
        colour = straw(faces.colour[face], spots)
    else:
        which = np.full(n * m, face)
        colour, _ = lit_scene._painted(
            faces, which, *(spots[:, k].astype(np.float32) for k in range(3))
        )
    picture = shown(colour.reshape(m, n, 3))[::-1]
    return Patch(picture, corners, s / wide, 1 - t / high)


def showing(faces: lit_scene._Faces, px: float = 6.0) -> set[int]:
    """Which faces of a skyscraper show from where the scene looks at it, its front to the lower left and its side to the lower right.
    The rest, at its back and within it behind its windows, only keep the sun out."""
    across, up, back = np.array(((1, -1, 0), (-1, -1, 2), (1, 1, 1))) / np.sqrt(((2,), (6,), (3,)))
    flat = np.stack([faces.points @ across, faces.points @ up], 1) * px
    low = np.floor(flat.min(0))
    wide, high = np.ceil(flat.max(0) - low).astype(int) + 1
    flat, deep = flat - low, faces.points @ back
    nearest, which = np.full((high, wide), -np.inf), np.full((high, wide), -1)
    for k, (start, count) in enumerate(zip(faces.starts, faces.counts, strict=True)):
        ring = slice(start, start + count)
        if faces.flags[k] & UNSEEN or (faces.sided[k] and faces.normal[k] @ back < 0.01):
            continue
        for a, b, c in np.array(cut(faces.points[ring], faces.normal[k])).reshape(-1, 3) + start:
            three = flat[[a, b, c]]
            (x0, y0), (x1, y1) = three.min(0).astype(int), three.max(0).astype(int) + 1
            box = slice(y0, y1), slice(x0, x1)
            y, x = np.mgrid[box] + 0.5
            (p, q), (r, s) = flat[b] - flat[a], flat[c] - flat[a]
            if abs(area := p * s - q * r) < 1e-9:
                continue
            u = ((x - flat[a, 0]) * s - (y - flat[a, 1]) * r) / area
            v = ((y - flat[a, 1]) * p - (x - flat[a, 0]) * q) / area
            z = deep[a] + u * (deep[b] - deep[a]) + v * (deep[c] - deep[a])
            new = (u >= 0) & (v >= 0) & (u + v <= 1) & (z > nearest[box])
            nearest[box] = np.where(new, z, nearest[box])
            which[box] = np.where(new, k, which[box])
    return set(np.unique(which).tolist())


def meshed(
    build: Callable[[Scene], None], size: float = 1.0, px: float = PATCH_PX, whole: bool = True
) -> tuple[Mesh, list[Patch]]:
    """One of the game's models as triangles, `size` times its size, and the patches its faces wear, all of them or only those that show
    where it stands."""
    s = Scene()
    facing(135.0)
    with s.placed(scale=size):
        build(s)
    ropes(s)
    faces = lit_scene._turned(s, 0.0, False)
    dressed = set(range(len(faces.starts))) if whole else showing(faces)
    at, normal, colour, thing, patches = [], [], [], [], []
    many = 0
    for k, (start, count) in enumerate(zip(faces.starts, faces.counts, strict=True)):
        if faces.flags[k] & UNSEEN:
            continue
        ring, way = faces.points[start : start + count], faces.normal[k]
        kind = Stuff(int(faces.stuff[k]))
        if kind == Stuff.SETTS and ring[:, 2].max() < PAVED:
            continue
        if faces.flags[k] & LYING and kind != Stuff.YARD and ring[:, 2].min() > 0.01:
            ring = ring + (0.0, 0.0, LAID)
        bend = sum(np.cross(ring[i] - ring[0], ring[i + 1] - ring[0]) for i in range(1, count - 1))
        if bend @ way < 0:
            ring = ring[::-1]
        fan = cut(ring, way)
        sides = [(ring[fan], way)]
        # The game's lofts turn a flat ring, such as a basin's rim, down as often as up.
        if not faces.sided[k] or way[2] < -0.9999:
            sides.append((ring[fan][::-1], -way))
        plain = kind == Stuff.PLAIN or faces.flags[k] & CLEAR or k not in dressed
        for points, out in sides:
            corners = slice(many, many + len(points))
            tone = faces.colour[k] if plain else np.full(3, 255.0)
            if faces.flags[k] & CLEAR:
                tone = np.array((158.0, 182.0, 190.0))
            at.append(points)
            normal.append(np.tile(out, (len(points), 1)))
            colour.append(np.tile(tone, (len(points), 1)))
            thing.append(np.full(len(points), faces.thing[k]))
            if not plain:
                patches.append(patch(faces, k, points, corners, px))
            many = corners.stop
    where, way = np.concatenate(at), np.concatenate(normal)
    way = smoothed(where, way, np.concatenate(thing))
    turned = lambda p: p[:, [0, 2, 1]].astype(np.float32)
    tones = shown(np.concatenate(colour))
    # Mirroring y into z turns every triangle inside out, so each is read backwards.
    back = np.arange(many).reshape(-1, 3)[:, ::-1].ravel()
    return Mesh(
        turned(where)[back], turned(way)[back], tones[back], np.zeros((many, 2), np.float32)
    ), patches


def packed(meshes: dict[str, tuple[Mesh, list[Patch]]]) -> np.ndarray:
    """Lays all patches in one picture, tallest first, and tells every corner its place there. A corner of white is all a plain
    face needs."""
    every = [(name, p) for name, (_, some) in meshes.items() for p in some]
    every.sort(key=lambda one: -one[1].picture.shape[0])
    pad, x, y, tall = 2, 8, 0, 8
    spots, rows = [], []
    for _, p in every:
        m, n = p.picture.shape[0] + 2 * pad, p.picture.shape[1] + 2 * pad
        if x + n > SHEET:
            x, y, tall = 0, y + tall, 0
        spots.append((x, y))
        x, tall = x + n, max(tall, m)
        rows.append(y + m)
    high = 2 ** math.ceil(math.log2(max(rows, default=8)))
    sheet = np.full((high, SHEET, 3), 255, np.uint8)
    for (name, p), (x, y) in zip(every, spots, strict=True):
        m, n = p.picture.shape[:2]
        framed = np.pad(p.picture, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        sheet[y : y + m + 2 * pad, x : x + n + 2 * pad] = framed
        place = np.stack([(x + pad + p.s * n) / SHEET, (y + pad + p.t * m) / high], 1)
        meshes[name][0].place[p.corners] = place.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
    white = 4 / SHEET, 4 / high
    for mesh, some in meshes.values():
        bare = np.ones(len(mesh.at), bool)
        for p in some:
            bare[p.corners] = False
        mesh.place[bare] = white
    return sheet


def welded(mesh: Mesh) -> tuple[Mesh, np.ndarray]:
    """The mesh with corners that are alike kept once."""
    key = np.concatenate(
        [
            np.round(mesh.at * 5000),
            np.round(mesh.normal * 200),
            mesh.colour,
            np.round(mesh.place * 65536),
        ],
        1,
    ).astype(np.int64)
    _, first, same = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return Mesh(*(part[first] for part in mesh)), same.astype(np.uint32)


def write(path: Path, meshes: dict[str, Mesh]) -> None:
    """A binary glTF with a node and a mesh for each, without a material: the scene gives them one."""
    chunks, views, accessors, nodes, parts = [], [], [], [], []
    size = 0

    def add(
        data: np.ndarray, kind: str, component: int, target: int, normalized: bool = False
    ) -> int:
        nonlocal size
        raw = data.tobytes()
        raw += b"\0" * (-len(raw) % 4)
        views.append({"buffer": 0, "byteOffset": size, "byteLength": len(raw), "target": target})
        size += len(raw)
        chunks.append(raw)
        one = {
            "bufferView": len(views) - 1,
            "componentType": component,
            "count": len(data),
            "type": kind,
        }
        if kind == "VEC3" and component == 5126:
            one |= {"min": data.min(0).tolist(), "max": data.max(0).tolist()}
        accessors.append(one | ({"normalized": True} if normalized else {}))
        return len(accessors) - 1

    for name, mesh in meshes.items():
        some, order = welded(mesh)
        solid = np.concatenate([some.colour, np.full((len(some.colour), 1), 255, np.uint8)], 1)
        held = {
            "POSITION": add(some.at.astype("<f4"), "VEC3", 5126, 34962),
            "NORMAL": add(some.normal.astype("<f4"), "VEC3", 5126, 34962),
            "COLOR_0": add(solid, "VEC4", 5121, 34962, True),
            "TEXCOORD_0": add(some.place.astype("<f4"), "VEC2", 5126, 34962),
        }
        order = add(order.astype("<u4"), "SCALAR", 5125, 34963)
        parts.append({"name": name, "primitives": [{"attributes": held, "indices": order}]})
        nodes.append({"name": name, "mesh": len(parts) - 1})
    root = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": parts,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": size}],
    }
    head = json.dumps(root).encode()
    head += b" " * (-len(head) % 4)
    whole = 12 + 8 + len(head) + 8 + size
    with path.open("wb") as file:
        file.write(struct.pack("<III", 0x46546C67, 2, whole))
        file.write(struct.pack("<II", len(head), 0x4E4F534A) + head)
        file.write(struct.pack("<II", size, 0x004E4942) + b"".join(chunks))


class Thing(NamedTuple):
    """What builds one of the game's models, in which of its looks, or in its only one, and how many times its true size, or how many
    metres high where the game has it too low."""

    build: str
    look: int | None
    size: float = 1.0
    px: float = PATCH_PX
    high: float = 0.0


def things() -> dict[str, Thing]:
    """All there is: everything on plots but what lies flat, all who pass, what an estate has of its own, the lamps along the streets and
    the skyscrapers."""
    found = {}
    for kind, one in PLOT_THINGS.items():
        if not one.flat:
            size = GRINDER if kind == "organ_grinder" else one.size
            found |= {f"{kind}_{look}": Thing(one.build, look, size) for look in range(one.looks)}
    for kind, one in PASSERS.items():
        found |= {f"{kind}_{look}": Thing(one.build, look) for look in range(one.looks)}
    for kind, (_, looks, size) in ESTATE_THINGS.items():
        found |= {f"{kind}_{look}": Thing(kind, look, size) for look in range(looks)}
    lamps = {"gas": "street_lamps.gas_lamp", **LIGHTS}
    found |= {f"lamp_{kind}_0": Thing(build, None) for kind, build in lamps.items()}
    towers = TOWERS.items()
    return found | {
        f"{kind}_0": Thing(build, None, 1.0, TOWER_PX, z) for kind, (build, z) in towers
    }


def height(build: Callable[[Scene], None]) -> float:
    """How high the game has one of its models."""
    s = Scene()
    build(s)
    ropes(s)
    return max(z for _, _, z in s.corners)


def model(thing: Thing, kept: Path | None = None) -> tuple[Mesh, list[Patch]]:
    if kept and kept.exists():
        return pickle.loads(kept.read_bytes())
    build = MENDED.get(thing.build) or built(thing.build)
    size = thing.high / height(build) if thing.high else thing.size
    made = meshed(
        build if thing.look is None else lambda s: build(s, thing.look),
        size,
        thing.px,
        not thing.high,
    )
    if kept:
        kept.write_bytes(pickle.dumps(made))
    return made


def main() -> None:
    flags = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
    folder, *kinds = [a for a in sys.argv[1:] if not a.startswith("--")]
    out, every = Path(folder), things()
    if "of" in flags:
        laid = [json.loads(Path(path).read_text())["districts"] for path in flags["of"].split(",")]
        names = sorted({thing[0] for some in laid for one in some for thing in one["things"]})
    else:
        names = [name for name in every if not kinds or name.rpartition("_")[0] in kinds]
    with ProcessPoolExecutor(4) as pool:
        kept = [
            Path(flags["keep"]) / f"{name}.pickle" if "keep" in flags else None for name in names
        ]
        meshes = dict(
            zip(
                names,
                pool.map(model, [every[name] for name in names], kept, chunksize=2),
                strict=True,
            )
        )
    sheet = packed(meshes)
    Image.fromarray(sheet).save(out / "things.webp", quality=92, method=4)
    write(out / "things.glb", {name: mesh for name, (mesh, _) in meshes.items()})
    count = {name: len(mesh.at) // 3 for name, (mesh, _) in meshes.items()}
    dear = sorted(count.items(), key=lambda one: -one[1])[:14]
    print(
        len(meshes),
        "things,",
        sum(count.values()),
        "triangles, picture",
        sheet.shape[1],
        "x",
        sheet.shape[0],
    )
    print("dearest", dear)


if __name__ == "__main__":
    main()
