"""What grows and lies about the hot, cold and dry lands of the Godot game, as pictures on upright sheets.

Grown leaf by leaf and photographed as the trees of gardens are (`build_trees.py`), onto a sheet of their own: the trees and
palms of the jungle, the savanna's acacias and termite mounds, the bushes, palms and boulders of deserts and dry steppes, and
the spruces of the taiga, of mountains and of mild woods.
Their kinds and colours are the Python game's (`railroads.ui.pixel.art.nature` and `drylands`), their sizes real ones.

    blender -b --factory-startup --python-exit-code 1 --python godot/blender/build_wilds.py -- OUT [names…] [--spp=64] [--part=2/4]
    … -- OUT sheet      puts them together: wilds.webp and wilds.json
"""

from __future__ import annotations

import json
import math
import sys
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).parent))

import build_trees as trees
import wheat_field
from build_trees import ASIDE, NEAR, PAD, RGB, UP, Nursery, Points, Sheet, Tree, _sprays, leaf
from wheat_field import Heap, Plant, linear, pile

WIDE = 4096
trees.GREENS.update(
    {
        "jungle": ((20, 44, 22), (46, 88, 38), (100, 142, 60)),
        "jungle_pale": ((34, 56, 22), (76, 112, 42), (134, 162, 70)),
        "acacia": ((42, 60, 26), (82, 108, 44), (138, 158, 74)),
        "palm": ((38, 68, 28), (78, 116, 46), (138, 166, 74)),
        "date_palm": ((56, 74, 44), (98, 118, 70), (154, 168, 108)),
        "tamarisk": ((56, 76, 50), (100, 122, 80), (152, 166, 116)),
        "salt": ((74, 80, 54), (126, 130, 90), (178, 176, 130)),
        "salt_dry": ((88, 78, 48), (146, 130, 82), (194, 178, 122)),
        "thorn": ((78, 82, 44), (122, 126, 68), (164, 164, 98)),
        "spruce": ((22, 40, 32), (44, 70, 50), (88, 118, 78)),
    }
)
trees.COLOURS.update(
    {
        "palm_bark": ((116, 100, 80), 0.0),
        "dates": ((196, 112, 40), 0.2),
        "sandstone": ((186, 146, 106), 0.0),
        "termite": ((142, 104, 80), 0.0),
        "sand": ((214, 182, 130), 0.0),
    }
)


def frond(seed: int, stuff: str, long: float, droop: float) -> Plant:
    """A palm's leaf along x: a bowed rib with narrow leaflets down both its sides."""
    p, pairs = Plant(seed), 40
    t = np.linspace(0, 1, 9)
    rib = np.stack([long * (t - 0.12 * t**2), 0 * t, -droop * long * t**2.2], 1)
    p.stem(list(rib), 0.018, "stem")
    for k in range(pairs):
        at = 0.12 + 0.88 * k / (pairs - 1)
        foot = np.array([np.interp(at, t, rib[:, n]) for n in range(3)])
        ahead = np.array([np.interp(min(at + 0.04, 1), t, rib[:, n]) for n in range(3)]) - foot
        ahead = (
            ahead / max(np.linalg.norm(ahead), 1e-6) if k < pairs - 1 else np.array((1, 0, -0.6))
        )
        size = 0.62 * math.sin(math.pi * (0.16 + 0.78 * at)) ** 0.7
        for side in (-1, 1):
            way = 0.75 * ahead + (0, side * 0.85, -0.16 - 0.35 * at)
            way = way + p.rng.normal(0, 0.09, 3)
            leaf(
                p,
                foot,
                way / np.linalg.norm(way),
                np.array((0, 0, 1.0)),
                size * p.rng.uniform(0.85, 1.1),
                0.06,
                stuff,
            )
    return p


def needled(seed: int, stuff: str) -> Plant:
    """The end of a spruce's bough along x: twigs on both its sides and some over it, each a brush of needles."""
    p = Plant(seed)
    p.stem(
        [np.array((0, 0, 0)), np.array((0.3, 0, -0.01)), np.array((0.58, 0, 0.0))], 0.007, "stem"
    )
    for k in range(17):
        t = (k + 0.5) / 17
        for side in (-1, 1, 0):
            if side == 0 and k % 2:
                continue
            aside = side * math.radians(p.rng.uniform(42, 62)) * (1 - 0.35 * t)
            rise = p.rng.uniform(-0.34, 0.02) if side else p.rng.uniform(0.15, 0.5)
            way = np.array((math.cos(aside), math.sin(aside), rise))
            long = (0.30 * (1 - 0.62 * t) if side else 0.13) * p.rng.uniform(0.8, 1.15)
            up = np.array((p.rng.normal(0, 0.4), p.rng.normal(0, 0.4), 1.0))
            leaf(p, np.array((0.58 * t, 0, 0)), way / np.linalg.norm(way), up, long, 0.055, stuff)
    return p


def bunch(seed: int) -> Plant:
    """A bunch of dates hanging from its stalk."""
    p = Plant(seed)
    p.stem(
        [np.array((0, 0, 0)), np.array((0.1, 0, -0.2)), np.array((0.14, 0, -0.5))], 0.02, "dates"
    )
    for _ in range(46):
        at = np.array((0.14, 0, -0.75)) + p.rng.normal(0, 1, 3) * (0.11, 0.11, 0.17)
        trees.ball(p, at, 0.045, "dates", 1.4)
    return p


trees.SHAPES.update(
    {
        "jungle": _sprays("jungle", 0.17, 0.085, 7, 0.28, 0.2),
        "jungle_pale": _sprays("jungle_pale", 0.15, 0.09, 7, 0.28, 0.2),
        "acacia": _sprays("acacia", 0.06, 0.026, 14, 0.26, 0.05),
        "tamarisk": _sprays("tamarisk", 0.1, 0.014, 16, 0.36, 0.25),
        "salt": _sprays("salt", 0.045, 0.028, 10, 0.13),
        "salt_dry": _sprays("salt_dry", 0.045, 0.026, 9, 0.13),
        "thorn": _sprays("thorn", 0.034, 0.02, 5, 0.17),
        "palm": (4, lambda seed: frond(seed, "palm", 3.1, 0.34)),
        "date_palm": (4, lambda seed: frond(seed, "date_palm", 2.9, 0.22)),
        "dates": (2, bunch),
        "spruce": (6, lambda seed: needled(seed, "spruce")),
    }
)


class Palm(NamedTuple):
    """A palm: how high its trunk is, its fronds, how thick it stands and how far it leans. Lengths in metres."""

    high: float
    leaves: str
    girth: float
    lean: float
    fronds: int = 24
    bunches: int = 0
    seed: int = 1


class Spruce(NamedTuple):
    """A spruce: how high it stands and how far its lowest boughs reach, in metres."""

    high: float
    reach: float
    seed: int = 1


class Small(NamedTuple):
    """A low bush, grown as a big one so that it is as thick with leaves, and how much smaller it stands."""

    tree: Tree
    by: float


class Lump(NamedTuple):
    """Something without leaves, a few boulders or a termites' mound: its stuff, how wide and how high it is."""

    stuff: str
    wide: float
    high: float
    more: int = 0
    seed: int = 1


JUNGLE = Tree(11.4, 8.4, 3.4, "jungle", "grey_bark", 0.3, 46, 0.8, 4, shape="dome", seed=201)
ACACIA = Tree(
    6.8, 9.6, 2.1, "acacia", "grey_bark", 0.22, 64, 0.6, 10, shape="umbrella", seed=211, leaf=1.3
)
SALTBUSH = Small(
    Tree(2.9, 5.2, 0.15, "salt", "grey_bark", 0.05, 40, 0.5, 6, shape="bush", seed=231), 0.62
)
THORN = Small(
    Tree(4.2, 5.8, 0.2, "thorn", "grey_bark", 0.06, 44, 0.42, 4, shape="bush", seed=241), 0.66
)
TAMARISK = Tree(
    3.6, 4.2, 0.2, "tamarisk", girth=0.07, boughs=26, loose=0.45, dense=5, shape="bush", seed=221
)
WILDS: dict[str, Tree | Palm | Spruce | Small | Lump] = {
    "spruce_1": Spruce(10.0, 2.35, seed=291),
    "spruce_2": Spruce(10.6, 2.1, seed=292),
    "spruce_3": Spruce(9.4, 2.5, seed=293),
    "jungle_1": JUNGLE,
    "jungle_2": JUNGLE._replace(
        high=9.8, wide=7.4, foot=2.6, bark="bark", shape="round", dense=5, seed=202
    ),
    "jungle_3": JUNGLE._replace(high=9.0, wide=6.8, foot=2.4, leaves="jungle_pale", seed=203),
    "palm_1": Palm(9.0, "palm", 0.16, 0.9, 30, seed=251),
    "palm_2": Palm(7.6, "palm", 0.15, -1.3, 28, seed=252),
    "palm_3": Palm(10.2, "palm", 0.17, 0.4, 32, seed=253),
    "date_palm_1": Palm(9.6, "date_palm", 0.23, 0.5, 38, 7, seed=261),
    "date_palm_2": Palm(7.4, "date_palm", 0.23, -0.6, 36, 6, seed=262),
    "acacia_1": ACACIA,
    "acacia_2": ACACIA._replace(high=5.6, wide=7.8, foot=1.7, boughs=50, seed=212),
    "tamarisk_1": TAMARISK,
    "tamarisk_2": TAMARISK._replace(high=2.9, wide=3.6, seed=222),
    "saltbush_1": SALTBUSH,
    "saltbush_2": Small(SALTBUSH.tree._replace(high=3.2, wide=5.8, seed=232), 0.72),
    "saltbush_3": Small(
        SALTBUSH.tree._replace(high=2.7, wide=4.8, leaves="salt_dry", seed=233), 0.56
    ),
    "saltbush_4": Small(SALTBUSH.tree._replace(wide=5.6, leaves="salt_dry", seed=234), 0.66),
    "thorn_bush_1": THORN,
    "thorn_bush_2": Small(THORN.tree._replace(high=4.6, wide=5.6, seed=242), 0.74),
    "thorn_bush_3": Small(THORN.tree._replace(high=3.8, seed=243), 0.58),
    "boulders_1": Lump("sandstone", 2.6, 1.5, 0, seed=271),
    "boulders_2": Lump("sandstone", 3.0, 1.7, 1, seed=272),
    "boulders_3": Lump("sandstone", 2.4, 1.3, 2, seed=273),
    "mound_1": Lump("termite", 2.6, 5.2, 2, seed=281),
    "mound_2": Lump("termite", 2.1, 3.9, 1, seed=282),
    "mound_3": Lump("termite", 3.2, 4.4, 3, seed=283),
}

_round = trees.crown


def crown(rng: np.random.Generator, tree: Tree) -> Points:
    """The places a crown reaches for, those of an acacia in a wide flat umbrella."""
    if tree.shape != "umbrella":
        return _round(rng, tree)
    parts, half = [], tree.wide / 2
    for k in range(tree.boughs):
        out, turn = math.sqrt((k + 0.5) / tree.boughs), 2.4 * k + rng.uniform(-0.4, 0.4)
        rise = tree.high - 0.45 - 0.35 * out**2 + rng.normal(0, 0.08)
        spot = np.array(
            (0.88 * half * out * math.cos(turn), 0.88 * half * out * math.sin(turn), rise)
        )
        size = tree.loose * rng.uniform(0.75, 1.2)
        parts.append(spot + rng.normal(0, 1, (110, 3)) * (0.7 * size, 0.7 * size, 0.17 * size))
    return np.concatenate(parts)


trees.crown = crown


def palm(one: Palm) -> tuple[Heap, list, Points]:
    """A palm's fronds and dates, its trunk, and spots as far out as any of it reaches."""
    rng = np.random.default_rng(one.seed)
    t = np.linspace(0, 1, 30)
    line = np.stack([one.lean * t**1.8, 0.35 * one.lean * t**1.6, one.high * t - 0.05], 1)
    girth = one.girth * (1.0 - 0.25 * t + 0.5 * np.exp(-12 * t))
    # the rings its old leaves left
    tubes = [
        (line[k], line[k + 1], girth[k] * 1.07, girth[k + 1] * 0.94) for k in range(len(line) - 1)
    ]
    n, top = one.fronds, line[-1]
    rise = np.radians(np.linspace(78, -38, n) + rng.normal(0, 5, n))
    turn = np.arange(n) * 2.399963 + rng.normal(0, 0.2, n)
    ways = np.stack([np.cos(rise) * np.cos(turn), np.cos(rise) * np.sin(turn), np.sin(rise)], 1)
    at = top + 0.12 * ways * (1, 1, 0.4)
    size = rng.uniform(0.88, 1.08, n) * np.interp(
        np.linspace(0, 1, n), (0, 0.2, 1), (0.72, 1.0, 0.92)
    )
    tone = np.clip(np.linspace(0.95, 0.25, n) + rng.normal(0, 0.08, n), 0, 1)
    up = np.array((0, 0, 1.0)) + 0.2 * rng.normal(0, 1, (n, 3))
    heaps = [Heap(at, trees.framed(ways, up), size, wheat_field.kinds(rng, one.leaves, n), tone)]
    if one.bunches:
        m = one.bunches
        turn = np.arange(m) * math.tau / m + rng.normal(0, 0.2, m)
        out = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
        heaps.append(
            Heap(
                top + 0.2 * out - (0, 0, 0.1),
                trees.framed(out, np.tile((0, 0, 1.0), (m, 1))),
                rng.uniform(0.9, 1.15, m),
                wheat_field.kinds(rng, "dates", m),
                np.ones(m),
            )
        )
    tips = np.concatenate(
        [at + s * ways * size[:, None] * 2.9 - (0, 0, 0.3 * s * s * 2.9) for s in (0.5, 1.0)]
    )
    return pile(heaps), tubes, np.concatenate([line, tips])


def spruce(one: Spruce) -> tuple[Heap, list, Points]:
    """A spruce's boughs, whorl on whorl of them drooping round a straight trunk and turned up again at their tips."""
    rng = np.random.default_rng(one.seed)
    thick = lambda z: 0.15 * (1 - z / one.high) ** 0.8 + 0.012
    line = [np.array((0, 0, z)) for z in np.linspace(-0.05, one.high - 0.1, 24)]
    tubes = [(a, b, thick(max(a[2], 0)), thick(b[2])) for a, b in pairwise(line)]
    at, ways, sizes, tones = [], [], [], []
    z = 0.9
    while z < one.high - 0.3:
        up = z / one.high
        many = max(4, round(9 - 4 * up))
        begin = rng.uniform(0, math.tau)
        for k in range(many):
            turn = begin + math.tau * (k + rng.uniform(-0.25, 0.25)) / many
            out = np.array((math.cos(turn), math.sin(turn), 0))
            long = (one.reach * (1 - up) ** 0.86 + 0.06) * rng.uniform(0.78, 1.08)
            # the lowest hang, those at the top still stand up
            fall = np.interp(up, (0, 0.6, 1), (0.44, 0.22, -0.8))
            t = np.linspace(0, 1, max(3, round(long / 0.17)))
            down = -fall * t + 0.20 * t**3
            bough = (
                np.array((0, 0, z)) + out * (long * t)[:, None] + np.outer(long * down, (0, 0, 1))
            )
            for a, b in pairwise(bough):
                tubes.append((a, b, 0.018 * (1 - up) + 0.005, 0.014 * (1 - up) + 0.004))
            aside = np.array((-out[1], out[0], 0))
            for j in range(1, len(t)):
                along = bough[j] - bough[j - 1]
                along /= np.linalg.norm(along)
                left = long * (1 - t[j])
                for side in (-1, 1):
                    way = (
                        along
                        + side * aside * rng.uniform(0.6, 1.0)
                        + (0, 0, rng.uniform(-0.22, 0.02))
                    )
                    at.append(bough[j])
                    ways.append(way)
                    sizes.append(np.clip(0.55 * (1 - up) ** 0.4 + 0.55 * left, 0.2, 1.15))
                    tones.append(0.2 + 0.62 * t[j])
                if j == len(t) - 1:
                    at.append(bough[j])
                    ways.append(along)
                    sizes.append(0.25 + 0.55 * (1 - up) ** 0.5)
                    tones.append(0.95)
        z += np.interp(up, (0, 1), (0.36, 0.24)) * rng.uniform(0.9, 1.1)
    for k in range(4):
        at.append(np.array((0, 0, one.high - 0.72 + 0.13 * k)))
        ways.append(np.array((*rng.normal(0, 0.05, 2), 1)))
        sizes.append(0.62 - 0.05 * k)
        tones.append(0.9)
    n = len(at)
    at, ways = np.array(at), np.array(ways)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    turn = trees.framed(ways, np.array((0, 0, 1.0)) + 0.25 * rng.normal(0, 1, (n, 3)))
    tone = np.clip(np.array(tones) + rng.normal(0, 0.09, n), 0, 1)
    heap = Heap(
        at,
        turn,
        np.array(sizes) * rng.uniform(0.9, 1.1, n),
        wheat_field.kinds(rng, "spruce", n),
        tone,
    )
    return heap, tubes, np.concatenate([at + 0.55 * ways * np.array(sizes)[:, None], [[0, 0, 0]]])


def _facets(rng: np.random.Generator, points: Points, many: int, flat: float) -> Points:
    """A round lump cut into flat faces."""
    cuts = rng.normal(0, 1, (many, 3))
    cuts /= np.linalg.norm(cuts, axis=1, keepdims=True)
    for cut in cuts:
        over = points @ cut - rng.uniform(flat, 0.86)
        points = points - np.maximum(over, 0)[:, None] * cut
    return points


def _ball(fine: int) -> tuple[Points, list]:
    mesh = bpy.data.meshes.new("ball")
    made = bmesh.new()
    bmesh.ops.create_icosphere(made, subdivisions=fine, radius=1.0)
    made.to_mesh(mesh)
    made.free()
    points = np.array([v.co for v in mesh.vertices])
    faces = [tuple(f.vertices) for f in mesh.polygons]
    bpy.data.meshes.remove(mesh)
    return points, faces


def lump(studio: Nursery, one: Lump) -> Points:
    """Stands the boulders or the mound in the studio; gives spots all over them."""
    rng = np.random.default_rng(one.seed)
    ball, faces = _ball(5)
    parts = []
    if one.stuff == "sandstone":
        for k in range(one.more + 1):
            r = one.wide / 2 * (1.0 if k == 0 else rng.uniform(0.36, 0.55))
            side = 0.0 if k == 0 else (1 if k % 2 else -1) * (one.wide / 2 + 0.55 * r)
            stone = _facets(
                rng, ball * (1, rng.uniform(0.75, 0.95), one.high / one.wide * 1.25), 30, 0.56
            )
            bumps = np.array(
                [noise.fractal(Vector(p * 2.6 + 9.0 * k + one.seed), 0.9, 2.1, 5) for p in ball]
            )
            stone = stone * r * (1 + 0.045 * bumps)[:, None]
            at = np.array((0.7 * side, -0.7 * side, 0.02 * r)) + (0.4 * r * (k > 0)) * np.array(
                (-1, -1, 0)
            )
            parts.append(stone + at)
    else:
        for k in range(one.more + 1):
            high = one.high * (1.0 if k == 0 else rng.uniform(0.4, 0.7))
            r = one.wide / 2 * (1.0 if k == 0 else rng.uniform(0.42, 0.6))
            turn = 2.4 * k + one.seed
            at = np.array((math.cos(turn), math.sin(turn), 0)) * (
                0 if k == 0 else 0.55 * one.wide / 2
            )
            t = np.clip((ball[:, 2] + 1) / 2, 0, 1)
            ring = np.linalg.norm(ball[:, :2], axis=1, keepdims=True)
            out = ball[:, :2] / np.maximum(ring, 1e-6)
            wide = r * np.clip(1 - t, 0, 1) ** 0.62 * (1 + 0.35 * np.exp(-9 * t))
            lumps = np.array(
                [
                    noise.fractal(
                        Vector((*(q[:2] * 2.6), q[2] * 1.1 + one.seed + 5 * k)), 0.7, 2.1, 6
                    )
                    for q in ball
                ]
            )
            mound = np.column_stack(
                [
                    out
                    * np.minimum(wide, 3 * r * ring[:, 0])[:, None]
                    * (1 + 0.34 * lumps)[:, None],
                    high * t,
                ]
            )
            parts.append(mound + at + np.append(rng.normal(0, 0.05, 2), -0.05))
    points = np.concatenate(parts)
    every = [tuple(i + k * len(ball) for i in face) for k in range(len(parts)) for face in faces]
    mesh = bpy.data.meshes.new("lump")
    mesh.from_pydata(points.tolist(), [], every)
    mesh.materials.append(_stone(one.stuff))
    if one.stuff == "termite":
        mesh.shade_smooth()
    studio.put(bpy.data.objects.new("lump", mesh))
    return points[points[:, 2] > -0.05]


def _stone(name: str) -> bpy.types.Material:
    """Weathered stone in layers, or lumpy earth: lighter and darker in patches, and grained."""
    if f"{name} lump" in bpy.data.materials:
        return bpy.data.materials[f"{name} lump"]
    colour: RGB = trees.COLOURS[name][0]
    m = bpy.data.materials.new(f"{name} lump")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    look = n["Principled BSDF"]
    look.inputs["Roughness"].default_value, look.inputs["Specular IOR Level"].default_value = (
        1.0,
        0.0,
    )
    spot, stretch, broad, fine, ramp, mix, bump = (
        n.new(f"ShaderNode{k}")
        for k in ("NewGeometry", "VectorMath", "TexNoise", "TexNoise", "ValToRGB", "Mix", "Bump")
    )
    stretch.operation, stretch.inputs[1].default_value = (
        "MULTIPLY",
        (0.6, 0.6, 4.5) if name == "sandstone" else (1.6, 1.6, 1.2),
    )
    link(spot.outputs["Position"], stretch.inputs[0])
    link(stretch.outputs[0], broad.inputs["Vector"])
    link(spot.outputs["Position"], fine.inputs["Vector"])
    broad.inputs["Scale"].default_value, broad.inputs["Detail"].default_value = 1.6, 5
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 22, 6
    link(broad.outputs[0], ramp.inputs[0])
    low, high = ramp.color_ramp.elements
    low.position, high.position = 0.34, 0.66
    low.color = (*linear(tuple(round(0.74 * c) for c in colour)), 1)
    high.color = (*linear(tuple(min(255, round(1.14 * c)) for c in colour)), 1)
    mix.data_type, mix.blend_type, mix.inputs[0].default_value = "RGBA", "OVERLAY", 0.35
    link(ramp.outputs[0], mix.inputs[6])
    link(fine.outputs[0], mix.inputs[7])
    link(mix.outputs[2], look.inputs["Base Color"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.05
    link(fine.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], look.inputs["Normal"])
    return m


def sharp(high: float) -> float:
    """Pixels a metre of a picture: small things are looked at closer."""
    return 66.0 if high > 4 else 92.0


def photograph(
    studio: Nursery, one: Tree | Palm | Spruce | Small | Lump
) -> tuple[np.ndarray, Sheet, float, float]:
    studio.clear()
    by = 1.0
    if isinstance(one, Small):
        one, by = one
    ground = (
        "turf"
        if isinstance(one, Palm | Tree) and one.leaves.startswith(("jungle", "palm"))
        else "sand"
    )
    studio.lawn()
    lawn = next(o for o in studio.props if o.name.startswith("lawn"))
    lawn.data.materials[0] = bpy.data.materials[ground]
    if isinstance(one, Lump):
        at = lump(studio, one)
        wide, high, before = one.wide, one.high, 0.5 * one.wide
    elif isinstance(one, Palm):
        heap, tubes, at = palm(one)
        studio.timber(tubes, "palm_bark")
        studio.pile(heap)
        wide, high, before = 4.6, one.high + 1.0, 0.3
    elif isinstance(one, Spruce):
        heap, tubes, at = spruce(one)
        studio.timber(tubes, "bark")
        studio.pile(heap)
        wide, high, before = 2 * one.reach, one.high, 0.25 * one.reach
    else:
        heap, tubes, at = trees.grow(one)
        if one.shape == "umbrella":
            # its leaves are all in the umbrella and none on the boughs under it
            keep = heap.at[:, 2] > one.high - 1.35
            heap, at = Heap(*(part[keep] for part in heap)), at[keep]
            at = np.concatenate([at, [[0, 0, 0]]])
        studio.timber([(a * by, b * by, ra * by, rb * by) for a, b, ra, rb in tubes], one.bark)
        studio.pile(heap._replace(at=heap.at * by, size=heap.size * by))
        wide, high = one.wide * by, one.high * by
        before, at = trees.sheet_of(one, at).before * by, at * by
    aside, near = at @ np.array(ASIDE), at @ np.array(NEAR)
    seen = at[:, 2] - (near - before) * trees.LOWER
    room = 0.12 if isinstance(one, Lump) else 0.3
    stand = Sheet(
        before,
        aside.min() - room,
        aside.max() + room,
        min(seen.min() - room, 0.0),
        seen.max() + room,
    )
    px = sharp(high)
    n, m = (math.ceil(v * px / 4) * 4 for v in (stand.right - stand.left, stand.high - stand.low))
    stand = stand._replace(right=stand.left + n / px, high=stand.low + m / px)
    corner = NEAR * stand.before + ASIDE * stand.left + UP * stand.low
    drawn = studio.draw(corner, ASIDE * (n / px), UP * (m / px), px)[::-1]
    print(f"WILD {n} x {m}", flush=True)
    return drawn, stand, wide, high


def gathered(out: Path) -> None:
    known = {name: json.loads((out / f"{name}.json").read_text()) for name in WILDS}
    seen = {name: np.load(out / f"{name}.npy") for name in WILDS}
    spots, tall = trees.laid({name: (p.shape[1], p.shape[0]) for name, p in seen.items()})
    whole = np.zeros((tall, WIDE, 4), np.float32)
    for name, p in seen.items():
        x, y = spots[name]
        whole[y : y + p.shape[0], x : x + p.shape[1]] = p
        known[name]["place"] = [x / WIDE, y / tall, p.shape[1] / WIDE, p.shape[0] / tall]
    trees.save(whole, out / "wilds.webp")
    (out / "wilds.json").write_text(json.dumps(known, indent=1) + "\n")
    print(f"WILD sheet {WIDE} x {tall}, {PAD} apart", flush=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    flags = dict(a[2:].split("=") for a in argv if a.startswith("--"))
    folder, *names = [a for a in argv if not a.startswith("--")]
    out = Path(folder)
    if names == ["sheet"]:
        gathered(out)
        return
    names = names or [*WILDS]
    if "part" in flags:
        k, of = map(int, flags["part"].split("/"))
        names = names[k - 1 :: of]
    studio = Nursery(int(flags.get("spp", 64)))
    for name in names:
        drawn, stand, wide, high = photograph(studio, WILDS[name])
        np.save(out / f"{name}.npy", drawn.astype(np.float32))
        one = WILDS[name]
        share = (
            0.62
            if isinstance(one, Palm)
            else 0.72
            if getattr(one, "shape", "") == "umbrella"
            else 0.3
            if name.startswith("jungle")
            else 0.0
        )
        # how high its crown begins and what shape it has, for the shade it throws
        told = {**stand._asdict(), "wide": wide, "tall": high, "from": share * high}
        shape = (
            "fronds"
            if isinstance(one, Palm)
            else "round"
            if name.startswith(("jungle", "spruce"))
            else "lumpy"
        )
        (out / f"{name}.json").write_text(
            json.dumps({k: round(float(v), 4) for k, v in told.items()} | {"shade": shape})
        )


if __name__ == "__main__":
    main()
