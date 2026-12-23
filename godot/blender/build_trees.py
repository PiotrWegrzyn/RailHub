"""The trees and bushes of the Godot trial's gardens, parks, squares and orchards, as pictures on upright sheets.

The camera never turns and the sun never moves, so a tree is modelled leaf by leaf, drawn once as the scene shows it and stood up as
a picture on a sheet through its trunk. It grows as real ones do: a crown is a cloud of places the boughs reach for, and every
branch is as thick as what it carries. The shade it throws comes from a rough mesh of its boughs, which is not seen itself.

The kinds and their greens are the game's (`railroads.ui.pixel.art.groves` and `plot_trees`), their sizes real ones.

    blender -b --factory-startup --python-exit-code 1 --python godot/blender/build_trees.py -- OUT [names…] [--spp=64] [--part=2/4]
"""

from __future__ import annotations

import itertools
import json
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))

import wheat_field
from wheat_field import WHITEST, Heap, Plant, Studio, linear, pile

RGB = tuple[int, int, int]
Points = np.ndarray

GREENS: dict[str, tuple[RGB, RGB, RGB]] = {
    "apple": ((44, 70, 24), (88, 120, 40), (148, 172, 74)),
    "pear": ((40, 68, 28), (84, 118, 44), (146, 172, 76)),
    "plum": ((48, 76, 28), (92, 126, 44), (150, 176, 76)),
    "cherry": ((40, 68, 24), (82, 118, 38), (148, 174, 68)),
    "willow": ((66, 88, 36), (116, 142, 62), (176, 190, 100)),
    "birch": ((56, 82, 28), (106, 138, 48), (174, 194, 86)),
    "poplar": ((38, 62, 26), (78, 110, 42), (136, 164, 70)),
    "copper": ((50, 22, 24), (98, 46, 42), (150, 88, 70)),
    "chestnut": ((34, 60, 20), (68, 104, 34), (122, 154, 58)),
    "lime": ((46, 74, 24), (92, 128, 42), (154, 182, 72)),
    "oak": ((42, 64, 22), (82, 108, 36), (138, 158, 62)),
    "lilac": ((46, 72, 30), (86, 118, 48), (140, 164, 76)),
    "hazel": ((48, 76, 26), (94, 126, 44), (150, 174, 72)),
    "box": ((34, 58, 22), (66, 98, 34), (112, 142, 54)),
}
"""Leaves deep in the crown, in its middle and on the tips."""
COLOURS: dict[str, tuple[RGB, float]] = {
    "red": ((206, 34, 20), 0.25),
    "russet": ((214, 104, 36), 0.25),
    "yellow": ((222, 196, 74), 0.25),
    "blue": ((92, 44, 108), 0.3),
    "crimson": ((176, 18, 34), 0.3),
    "white": ((244, 238, 224), 0.0),
    "purple": ((168, 126, 196), 0.0),
    "bark": ((104, 88, 70), 0.0),
    "grey_bark": ((122, 114, 98), 0.0),
    "white_bark": ((224, 219, 206), 0.0),
    "stem": ((92, 98, 46), 0.0),
    "turf": ((96, 118, 52), 0.0),
}
"""Fruit, blossom and bark, and how glossy each is."""


def leaf_stuff(name: str, greens: tuple[RGB, RGB, RGB]) -> None:
    """Leaves of three greens by how far out they grow, each a little its own, that let light through and shine a little."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, whole, both = (
        n.new(f"ShaderNode{k}") for k in ("OutputMaterial", "MixShader", "MixShader")
    )
    front, through, shine = (
        n.new(f"ShaderNodeBsdf{k}") for k in ("Diffuse", "Translucent", "Glossy")
    )
    far, ramp, own, tone = (
        n.new(f"ShaderNode{k}") for k in ("Attribute", "ValToRGB", "ObjectInfo", "HueSaturation")
    )
    far.attribute_type, far.attribute_name = "INSTANCER", "tone"
    link(far.outputs["Fac"], ramp.inputs[0])
    stops = ramp.color_ramp.elements
    stops[0].position, stops[1].position = 0.0, 1.0
    stops.new(0.5)
    for stop, green in zip(stops, greens, strict=True):
        stop.color = (*linear(green), 1)
    for into, low, high in (("Hue", 0.482, 0.514), ("Value", 0.82, 1.2)):
        spread = n.new("ShaderNodeMapRange")
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = low, high
        link(own.outputs["Random"], spread.inputs["Value"])
        link(spread.outputs["Result"], tone.inputs[into])
    link(ramp.outputs[0], tone.inputs["Color"])
    for shade in (front, through):
        link(tone.outputs[0], shade.inputs["Color"])
    both.inputs[0].default_value, whole.inputs[0].default_value = 0.4, 0.05
    shine.inputs["Roughness"].default_value = 0.42
    link(front.outputs[0], both.inputs[1])
    link(through.outputs[0], both.inputs[2])
    link(both.outputs[0], whole.inputs[1])
    link(shine.outputs[0], whole.inputs[2])
    link(whole.outputs[0], out.inputs[0])


def plain_stuff(name: str, colour: RGB, gloss: float) -> None:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    look = n["Principled BSDF"]
    look.inputs["Roughness"].default_value = 0.35 if gloss else 0.95
    look.inputs["Specular IOR Level"].default_value = gloss
    look.inputs["Base Color"].default_value = (*linear(colour), 1)
    if name.endswith("bark"):
        spot, grain, ramp = (
            n.new(f"ShaderNode{k}") for k in ("NewGeometry", "TexNoise", "ValToRGB")
        )
        stretch = n.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = (7, 7, 26) if name == "white_bark" else (26, 26, 5)
        link(spot.outputs["Position"], stretch.inputs[0])
        link(stretch.outputs[0], grain.inputs["Vector"])
        link(grain.outputs[0], ramp.inputs[0])
        low, high = ramp.color_ramp.elements
        dark = (62, 56, 50) if name == "white_bark" else tuple(round(0.55 * c) for c in colour)
        low.position, high.position = (0.36, 0.44) if name == "white_bark" else (0.32, 0.62)
        low.color, high.color = (*linear(dark), 1), (*linear(colour), 1)
        link(ramp.outputs[0], look.inputs["Base Color"])


def leaf(
    p: Plant, foot: Points, way: Points, up: Points, long: float, wide: float, stuff: str
) -> None:
    """One leaf, folded along its rib and bent down at its tip."""
    side = np.cross(up, way)
    side /= np.linalg.norm(side)
    top = np.cross(way, side)
    mid, tip = foot + way * 0.5 * long, foot + way * long - top * 0.16 * long
    left, right = (mid + s * side * wide / 2 + top * 0.18 * wide for s in (1, -1))
    p.add([foot, right, tip, left, mid], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], stuff)


def spray(
    seed: int, stuff: str, long: float, wide: float, many: int, reach: float, droop: float = 0.1
) -> Plant:
    """The end of a twig with its leaves on both sides, along x, their faces up."""
    p = Plant(seed)
    line = [np.array((reach * t, 0, -droop * reach * t * t)) for t in np.linspace(0, 1, 4)]
    p.stem(line, 0.003, "stem")
    for k in range(many):
        t = (k + 0.6) / many
        foot = np.array((reach * t, 0, -droop * reach * t * t))
        aside = (1 if k % 2 else -1) * p.rng.uniform(0.5, 1.3) * (1 if k < many - 1 else 0.1)
        way = np.array((math.cos(aside), math.sin(aside), p.rng.uniform(-0.35, 0.25)))
        up = np.array((p.rng.normal(0, 0.35), p.rng.normal(0, 0.35), 1.0))
        leaf(
            p,
            foot,
            way / np.linalg.norm(way),
            up,
            long * p.rng.uniform(0.75, 1.15),
            wide * p.rng.uniform(0.8, 1.1),
            stuff,
        )
    return p


def fan(seed: int, stuff: str) -> Plant:
    """A chestnut's leaf, seven fingers from one stalk, and one beside it."""
    p = Plant(seed)
    for base in (0.0, 0.16):
        turn = p.rng.uniform(0, math.tau)
        for k in range(7):
            a = turn + (k - 3) * 0.72
            way = np.array((math.cos(a), math.sin(a), -0.28))
            size = 0.2 * (1 - 0.09 * abs(k - 3))
            foot = np.array((base, 0.05 * math.sin(turn), 0))
            leaf(p, foot, way / np.linalg.norm(way), np.array((0, 0, 1.0)), size, 0.075, stuff)
    return p


def ball(p: Plant, at: Points, r: float, stuff: str, tall: float = 1.0) -> None:
    """A small round fruit."""
    rows, around = 4, 7
    points = [at + np.array((0, 0, r * tall))]
    for i in range(1, rows):
        a = math.pi * i / rows
        points += [
            at
            + r
            * np.array((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), tall * math.cos(a)))
            for b in np.arange(around) * math.tau / around
        ]
    points.append(at - np.array((0, 0, r * tall)))
    faces = [(0, 1 + k, 1 + (k + 1) % around) for k in range(around)]
    for i in range(rows - 2):
        a, b = 1 + i * around, 1 + (i + 1) * around
        faces += [(a + k, b + k, b + (k + 1) % around, a + (k + 1) % around) for k in range(around)]
    last = len(points) - 1
    faces += [(last, last - around + (k + 1) % around, last - around + k) for k in range(around)]
    p.add(points, faces, stuff)


def fruit(seed: int, stuff: str, r: float, tall: float = 1.0, many: int = 1) -> Plant:
    p = Plant(seed)
    for _ in range(many):
        ball(
            p,
            np.append(p.rng.normal(0, 0.9 * r * (many > 1), 2), -r - 0.03 - p.rng.uniform(0, r)),
            r,
            stuff,
            tall,
        )
    return p


def plume(seed: int, stuff: str, high: float, wide: float) -> Plant:
    """A candle of a chestnut or a lilac's bloom: small petals round a cone, along z."""
    p = Plant(seed)
    for _ in range(46):
        t, a = p.rng.uniform(0, 1) ** 1.3, p.rng.uniform(0, math.tau)
        r = wide / 2 * (1 - t) ** 0.7 * p.rng.uniform(0.7, 1.0)
        at = np.array((r * math.cos(a), r * math.sin(a), high * t))
        out = np.array((math.cos(a), math.sin(a), 0.6)) / 1.17
        leaf(p, at, out, p.rng.normal(0, 1, 3) + np.array((0, 0, 0.6)), 0.05, 0.05, stuff)
    return p


def _sprays(
    name: str, long: float, wide: float, many: int, reach: float, droop: float = 0.1
) -> tuple:
    return 5, lambda seed: spray(seed, name, long, wide, many, reach, droop)


SHAPES: dict[str, tuple[int, Callable[[int], Plant]]] = {
    "apple": _sprays("apple", 0.095, 0.058, 8, 0.22),
    "pear": _sprays("pear", 0.09, 0.05, 8, 0.21),
    "plum": _sprays("plum", 0.085, 0.045, 8, 0.2),
    "cherry": _sprays("cherry", 0.12, 0.055, 7, 0.24, 0.35),
    "willow": _sprays("willow", 0.13, 0.02, 9, 0.3, 0.1),
    "birch": _sprays("birch", 0.062, 0.044, 9, 0.24, 0.3),
    "poplar": _sprays("poplar", 0.075, 0.066, 8, 0.2),
    "copper": _sprays("copper", 0.09, 0.056, 9, 0.24),
    "chestnut": (5, lambda seed: fan(seed, "chestnut")),
    "lime": _sprays("lime", 0.09, 0.076, 8, 0.24, 0.2),
    "oak": _sprays("oak", 0.115, 0.066, 8, 0.22),
    "lilac": _sprays("lilac", 0.095, 0.07, 7, 0.2),
    "hazel": _sprays("hazel", 0.1, 0.078, 7, 0.2),
    "box": _sprays("box", 0.04, 0.026, 12, 0.12),
    "red": (3, lambda seed: fruit(seed, "red", 0.082)),
    "russet": (3, lambda seed: fruit(seed, "russet", 0.078)),
    "yellow": (3, lambda seed: fruit(seed, "yellow", 0.07, 1.3)),
    "blue": (3, lambda seed: fruit(seed, "blue", 0.062, 1.15, 3)),
    "crimson": (3, lambda seed: fruit(seed, "crimson", 0.042, 1.0, 5)),
    "candle": (3, lambda seed: plume(seed, "white", 0.32, 0.17)),
    "purple": (3, lambda seed: plume(seed, "purple", 0.26, 0.15)),
    "white": (3, lambda seed: plume(seed, "white", 0.26, 0.15)),
}


class Nursery(Studio):
    """The wheat's studio with the shapes and the stuffs of trees."""

    def __init__(self, spp: int) -> None:
        wheat_field.STUFFS.clear()
        wheat_field.STUFFS.update(dict.fromkeys([*GREENS, *COLOURS]))
        wheat_field.SHAPES.clear()
        wheat_field.SHAPES.update(SHAPES)
        wheat_field.stuff = lambda name: (
            leaf_stuff(name, GREENS[name]) if name in GREENS else plain_stuff(name, *COLOURS[name])
        )
        super().__init__(spp)
        self.scene.cycles.max_bounces, self.scene.cycles.transmission_bounces = 8, 8

    def lawn(self) -> None:
        """The ground as what throws green light up under the crown, not drawn itself."""
        mesh = bpy.data.meshes.new("lawn")
        ring = [(-14, -14, 0), (14, -14, 0), (14, 14, 0), (-14, 14, 0)]
        mesh.from_pydata(ring, [], [(0, 1, 2, 3)])
        mesh.materials.append(bpy.data.materials["turf"])
        thing = bpy.data.objects.new("lawn", mesh)
        thing.is_holdout = True
        self.put(thing)

    def timber(self, tubes: list[tuple[Points, Points, float, float]], bark: str) -> None:
        """Trunk, limbs and twigs, each a length between two spots with its two radii."""
        points, faces = [], []
        for a, b, ra, rb in tubes:
            way = b - a
            n = 9 if ra > 0.05 else 5 if ra > 0.012 else 3
            side = np.cross(way, (0.31, 0.95, 0.05))
            side /= np.linalg.norm(side)
            up = np.cross(side, way / np.linalg.norm(way))
            first = len(points)
            for spot, r in ((a, ra), (b, rb)):
                points += [
                    spot + r * (math.cos(t) * side + math.sin(t) * up)
                    for t in np.arange(n) * math.tau / n
                ]
            faces += [
                (first + k, first + (k + 1) % n, first + n + (k + 1) % n, first + n + k)
                for k in range(n)
            ]
        mesh = bpy.data.meshes.new("timber")
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        mesh.materials.append(bpy.data.materials[bark])
        mesh.shade_smooth()
        self.put(bpy.data.objects.new("timber", mesh))


# How they grow


class Grown(NamedTuple):
    """The nodes of a tree's branches: where each is, the one below it and how thick it is there."""

    at: Points
    below: np.ndarray
    thick: np.ndarray


def reach_out(
    rng: np.random.Generator, places: Points, trunk: Points, step: float, kill: float, lift: float
) -> Grown:
    """Branches grown from a trunk to every one of some places, always from the nearest branch there is."""
    at, below = [*trunk], [*range(-1, len(trunk) - 1)]
    far = np.linalg.norm(places[:, None] - np.asarray(at)[None], axis=2)
    nearest, away = far.argmin(1), far.min(1)
    wanted = np.ones(len(places), bool)
    for _ in range(260):
        drawing = np.unique(nearest[wanted])
        if not drawing.size:
            break
        fresh = []
        for node in drawing:
            mine = places[wanted & (nearest == node)] - at[node]
            way = (mine / np.linalg.norm(mine, axis=1, keepdims=True)).mean(0)
            way = way / max(np.linalg.norm(way), 1e-6) + rng.normal(0, 0.16, 3) + (0, 0, lift)
            before = at[node] - at[below[node]] if below[node] >= 0 else np.array((0, 0, step))
            way = way + 0.55 * before / max(np.linalg.norm(before), 1e-6)
            fresh.append((at[node] + step * way / np.linalg.norm(way), node))
        first = len(at)
        at += [spot for spot, _ in fresh]
        below += [node for _, node in fresh]
        far = np.linalg.norm(places[:, None] - np.asarray(at[first:])[None], axis=2)
        nearer = far.min(1) < away - 1e-4
        stuck = wanted & ~nearer & np.isin(nearest, drawing)
        nearest = np.where(nearer, first + far.argmin(1), nearest)
        away = np.minimum(away, far.min(1))
        wanted &= away > kill
        wanted &= ~(stuck & (rng.uniform(size=len(places)) < 0.5))
    spots, under = np.asarray(at), np.asarray(below)
    load = np.zeros(len(spots))
    leaves = np.ones(len(spots), bool)
    leaves[under[under >= 0]] = False
    load[leaves] = 1.0
    for k in range(len(spots) - 1, 0, -1):
        load[under[k]] += load[k]
    return Grown(spots, under, load)


class Tree(NamedTuple):
    """A kind of tree: its size, how its crown is filled and what grows on it. Lengths in metres."""

    high: float
    wide: float
    foot: float
    """How high above the ground its crown begins."""
    leaves: str
    bark: str = "bark"
    girth: float = 0.16
    """The radius of its trunk above the root."""
    boughs: int = 26
    loose: float = 0.5
    """How far the places of a bough scatter."""
    dense: int = 2
    """Sprays of leaves at every node."""
    bears: str = ""
    many: int = 0
    shape: str = "round"
    seed: int = 1
    leaf: float = 1.0


BOUGH = 130
"""How many places a bough reaches for."""


def crown(rng: np.random.Generator, tree: Tree) -> Points:
    """The places a crown reaches for: clouds of them, one to a bough, all round and thicker towards the outside."""
    half, tall = tree.wide / 2, (tree.high - tree.foot) / 2
    middle = np.array((0, 0, tree.foot + tall))
    if tree.shape == "clipped":
        ways = rng.normal(0, 1, (1500, 3))
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        return middle + ways * (half * rng.uniform(0.3, 1.0, 1500) ** 0.45)[:, None] * (
            1,
            1,
            tall / half,
        )
    parts = []
    for k in range(tree.boughs):
        rise = 1 - 2 * (k + 0.5) / tree.boughs
        rise = rise * 0.93 if rise > 0 else rise * 0.86
        turn = 2.4 * k + rng.uniform(-0.5, 0.5)
        flat = math.sqrt(1 - rise * rise)
        out = rng.uniform(0.62, 0.94)
        if tree.shape == "column":
            flat, rise = (
                0.78 * (1 - max(rise, 0) ** 1.4 * 0.86 - max(-rise, 0) ** 3 * 0.45),
                rise * 1.02,
            )
        elif tree.shape == "dome":
            flat = max(flat, 0.72) if rise < 0 else flat
        spot = (
            middle
            + np.array((flat * math.cos(turn) * half, flat * math.sin(turn) * half, rise * tall))
            * out
        )
        size = tree.loose * rng.uniform(0.75, 1.2)
        parts.append(spot + rng.normal(0, 1, (BOUGH, 3)) * (size, size, 0.6 * size) * 0.62)
    parts.append(middle + rng.normal(0, 0.32, (90, 3)) * (half, half, tall))
    places = np.concatenate(parts)
    return places[places[:, 2] > 0.75 * tree.foot]


def framed(ways: Points, up: Points) -> np.ndarray:
    """Turns that lay x along each way and z as near as can be to `up`."""
    x = ways / np.linalg.norm(ways, axis=1, keepdims=True)
    y = np.cross(up, x)
    y /= np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-6)
    return np.stack([x, y, np.cross(x, y)], 2)


def leaved(
    rng: np.random.Generator,
    name: str,
    at: Points,
    ways: Points,
    out: Points,
    size: float,
    droop: float = 0.0,
) -> Heap:
    """Sprays at some spots. How far out each grows, from nothing to one, tells its green."""
    n = len(at)
    up = np.array((0, 0, 1.0)) + rng.normal(0, 0.42, (n, 3)) + 0.5 * ways
    turn = framed(ways + rng.normal(0, 0.5, (n, 3)) - (0, 0, droop), up)
    tone = np.clip(out + rng.normal(0, 0.16, n), 0, 1)
    return Heap(at, turn, size * rng.uniform(0.8, 1.2, n), wheat_field.kinds(rng, name, n), tone)


def grow(tree: Tree) -> tuple[Heap, list, Points]:
    """A tree's leaves and what it bears, its timber, and where its leaves are."""
    rng = np.random.default_rng(tree.seed)
    top = tree.foot * (0.9 if tree.shape != "column" else 1.0)
    lean = rng.normal(0, 0.05, 2) * tree.foot
    steps = max(4, round(top / 0.2))
    t = np.linspace(0, 1, steps + 1)
    trunk = np.stack([lean[0] * t**1.6, lean[1] * t**1.6, top * t], 1)
    if tree.shape == "column":
        t = np.linspace(0, 1, round(0.9 * tree.high / 0.22))
        trunk = np.stack(
            [0.06 * np.sin(4 * t), 0.05 * np.cos(5 * t) - 0.05, 0.9 * tree.high * t], 1
        )
    if tree.shape == "bush":
        trunk = trunk[:3]
    places = crown(rng, tree)
    step = 0.13 if tree.wide < 3 else 0.15 if tree.wide < 7 else 0.2
    lift = {"column": 0.3, "clipped": 0.1, "bush": 0.15}.get(tree.shape, 0.08)
    grown = reach_out(rng, places, trunk, step, 1.05 * step, lift)
    load = grown.thick / grown.thick[0]
    thick = np.maximum(tree.girth * load ** (0.58 if tree.shape == "weeping" else 0.46), 0.004)
    tubes = [
        (grown.at[b], grown.at[k], min(thick[b], 1.35 * thick[k]), thick[k])
        for k, b in enumerate(grown.below)
        if b >= 0
    ]
    if tree.shape != "bush":
        swell = [(0.0, 1.75), (0.35, 1.35), (0.8, 1.12), (1.6, 1.0), (2.6, 0.9)]
        for (za, ra), (zb, rb) in itertools.pairwise(swell):
            a, b = (np.array((0, 0, z * 1.6 * tree.girth - 0.04)) for z in (za, zb))
            tubes.append((a, b, ra * tree.girth, rb * tree.girth))
    middle = np.array((0, 0, (tree.foot + tree.high) / 2))
    scale = np.array((tree.wide / 2, tree.wide / 2, (tree.high - tree.foot) / 2))
    twigs = np.flatnonzero(
        (grown.thick <= 6) & (np.arange(len(thick)) > steps) & (grown.at[:, 2] > 0.7 * tree.foot)
    )
    spots = np.repeat(twigs, tree.dense)
    at = grown.at[spots] + rng.normal(0, 0.6 * step, (len(spots), 3))
    ways = grown.at[spots] - grown.at[grown.below[spots]]
    ways = ways / np.linalg.norm(ways, axis=1, keepdims=True)
    away = (at - middle) / scale
    out = np.linalg.norm(away, axis=1)
    if tree.shape == "clipped":
        keep = out < 1.0
        at, ways, out, away = at[keep], ways[keep], out[keep], away[keep]
    ways = ways + 0.8 * away / np.maximum(out, 0.2)[:, None]
    green = np.clip((out - 0.45) / 0.65, 0, 1) * 0.75 + 0.25 * np.clip(away[:, 2], 0, 1)
    parts = [leaved(rng, tree.leaves, at, ways, green, tree.leaf)]
    if tree.shape in ("weeping", "drooping"):
        strands, more = _strands(rng, tree, grown, thick, at, away)
        tubes += strands
        parts.append(more)
    if tree.many:
        parts.append(_borne(rng, tree, at, out))
    return pile(parts), tubes, np.concatenate([p.at for p in parts])


def _strands(
    rng: np.random.Generator, tree: Tree, grown: Grown, thick: np.ndarray, at: Points, away: Points
) -> tuple:
    """The long hanging twigs of a willow, down to near the ground, or the short ones of a birch, and their leaves."""
    long = tree.shape == "weeping"
    out = np.linalg.norm(away[:, :2], axis=1)
    from_ = rng.choice(len(at), 1000 if long else 640, p=(p := (0.3 + out) ** 1.6) / p.sum())
    tubes, spots, ways, greens = [], [], [], []
    for k in from_:
        spot = at[k].copy()
        aside = away[k, :2] / max(np.linalg.norm(away[k, :2]), 0.2)
        length = rng.uniform(0.45, 0.95) * (spot[2] - 0.35) if long else rng.uniform(0.4, 1.1)
        n = max(2, round(length / 0.17))
        speed = 0.55 * rng.uniform(0.5, 1.3)
        for _i in range(n):
            way = np.array((*(aside * speed), -1.0)) + rng.normal(0, 0.05, 3)
            way /= np.linalg.norm(way)
            after = spot + way * length / n
            tubes.append((spot, after, 0.005, 0.004))
            spots += [after] * 2
            ways += [way] * 2
            greens += [0.35 + 0.6 * rng.uniform() * (0.5 + 0.5 * min(1, out[k]))] * 2
            spot, speed = after, speed * 0.72
    where = np.asarray(spots) + rng.normal(0, 0.035, (len(spots), 3))
    n = len(where)
    turn = framed(np.asarray(ways) + rng.normal(0, 0.28, (n, 3)), rng.normal(0, 1, (n, 3)))
    sizes = tree.leaf * rng.uniform(0.75, 1.15, n)
    return tubes, Heap(
        where, turn, sizes, wheat_field.kinds(rng, tree.leaves, n), np.asarray(greens)
    )


def _borne(rng: np.random.Generator, tree: Tree, at: Points, out: np.ndarray) -> Heap:
    """Fruit hanging among the outer leaves, or blossom standing on them."""
    blossom = tree.bears in ("candle", "purple", "white")
    outer = np.flatnonzero(out > (0.86 if blossom else 0.8))
    if blossom:
        outer = outer[at[outer, 2] > tree.foot + 0.3 * (tree.high - tree.foot)]
    some = at[rng.choice(outer, min(tree.many, len(outer)), replace=False)]
    n = len(some)
    way = np.tile(np.eye(3), (n, 1, 1))
    away = some * (1, 1, 0) / np.maximum(np.linalg.norm(some[:, :2], axis=1), 0.2)[:, None]
    some = some + (0.05 * away + (0, 0, 0.08) if blossom else 0.12 * away)
    return Heap(
        some, way, rng.uniform(0.85, 1.15, n), wheat_field.kinds(rng, tree.bears, n), np.ones(n)
    )


APPLE = Tree(
    4.9, 5.2, 1.35, "apple", girth=0.13, boughs=28, dense=5, bears="red", many=430, shape="dome"
)
CLIPPED = Tree(6.6, 4.6, 2.3, "lime", "grey_bark", 0.13, dense=5, shape="clipped")
BUSH = Tree(2.9, 3.2, 0.2, "lilac", "grey_bark", 0.04, 22, 0.4, 5, shape="bush")
TREES: dict[str, Tree] = {
    "apple_1": APPLE._replace(seed=11),
    "apple_2": APPLE._replace(high=4.5, wide=5.0, bears="russet", seed=12),
    "apple_3": APPLE._replace(high=4.2, wide=4.4, boughs=24, many=360, seed=13),
    "pear": Tree(
        6.2, 4.0, 1.5, "pear", girth=0.13, boughs=30, dense=5, bears="yellow", many=340, seed=21
    ),
    "plum": Tree(
        4.6,
        4.3,
        1.3,
        "plum",
        girth=0.11,
        boughs=26,
        dense=5,
        bears="blue",
        many=260,
        shape="dome",
        seed=31,
    ),
    "cherry": Tree(
        5.4, 5.6, 1.5, "cherry", girth=0.14, boughs=30, dense=5, bears="crimson", many=420, seed=41
    ),
    "willow": Tree(
        8.6, 7.6, 2.3, "willow", girth=0.3, boughs=38, loose=0.6, dense=5, shape="weeping", seed=51
    ),
    "birch": Tree(
        9.6, 4.8, 2.4, "birch", "white_bark", 0.14, 40, 0.46, 4, shape="drooping", seed=61
    ),
    "poplar": Tree(
        14.0, 3.0, 1.2, "poplar", "grey_bark", 0.2, 74, 0.36, 4, shape="column", seed=71
    ),
    "copper_beech": Tree(10.2, 9.4, 2.0, "copper", "grey_bark", 0.34, 52, 0.8, 5, seed=81),
    "chestnut": Tree(
        9.6,
        8.6,
        2.2,
        "chestnut",
        girth=0.32,
        boughs=50,
        loose=0.72,
        dense=3,
        bears="candle",
        many=230,
        seed=91,
    ),
    "lime_1": CLIPPED._replace(seed=101),
    "lime_2": CLIPPED._replace(high=6.3, wide=4.3, seed=102),
    "lime_tall": Tree(10.4, 7.4, 2.4, "lime", "grey_bark", 0.27, 52, 0.66, 5, seed=103),
    "oak": Tree(
        11.0, 12.4, 2.6, "oak", girth=0.46, boughs=64, loose=0.84, dense=5, shape="dome", seed=111
    ),
    "maple": Tree(
        9.0, 7.8, 2.2, "hazel", girth=0.26, boughs=46, loose=0.64, dense=5, seed=112, leaf=1.1
    ),
    "lilac": BUSH._replace(bears="purple", many=170, seed=121),
    "lilac_white": BUSH._replace(high=2.6, wide=2.9, bears="white", many=160, seed=122),
    "hazel": BUSH._replace(high=3.0, wide=3.6, leaves="hazel", seed=123),
    "shrub": Tree(
        1.5,
        2.0,
        0.1,
        "hazel",
        girth=0.03,
        boughs=16,
        loose=0.3,
        dense=5,
        shape="bush",
        seed=124,
        leaf=0.85,
    ),
    "box_ball": Tree(
        1.25, 1.2, 0.05, "box", girth=0.03, dense=7, shape="clipped", seed=125, leaf=1.1
    ),
}


# Their pictures

PAD, WIDE = 6, 4096
UP, ASIDE, NEAR = (
    Vector((0, 0, 1)),
    Vector((1, -1, 0)).normalized(),
    Vector((-1, -1, 0)).normalized(),
)
LOWER = 1 / math.sqrt(2)
"""How far down a sheet something is seen for every metre it stands before it."""


def sharp(tree: Tree) -> float:
    """Pixels a metre of a tree's picture: small ones are looked at closer."""
    return 100.0 if tree.high < 7 else 76.0


class Sheet(NamedTuple):
    """Where a tree's sheet stands: how far before its trunk, and how far it reaches aside, up and down on it."""

    before: float
    left: float
    right: float
    low: float
    high: float


def sheet_of(tree: Tree, at: Points) -> Sheet:
    """The sheet that shows all of a tree. A bush's stands before it, and a willow's, so that none of it is seen under the ground."""
    before = (0.42 if tree.foot < 0.5 else 0.5 if tree.shape == "weeping" else 0.12) * tree.wide
    aside, near = at @ np.array(ASIDE), at @ np.array(NEAR)
    seen = at[:, 2] - (near - before) * LOWER
    return Sheet(
        before, aside.min() - 0.3, aside.max() + 0.3, min(seen.min() - 0.3, 0.0), seen.max() + 0.35
    )


def picture(studio: Nursery, tree: Tree) -> tuple[np.ndarray, Sheet, Points]:
    heap, tubes, at = grow(tree)
    stand = sheet_of(tree, at)
    studio.clear()
    studio.lawn()
    studio.timber(tubes, tree.bark)
    studio.pile(heap)
    px = sharp(tree)
    n, m = (math.ceil(v * px / 4) * 4 for v in (stand.right - stand.left, stand.high - stand.low))
    stand = stand._replace(right=stand.left + n / px, high=stand.low + m / px)
    corner = NEAR * stand.before + ASIDE * stand.left + UP * stand.low
    seen = studio.draw(corner, ASIDE * (n / px), UP * (m / px), px)[::-1]
    print(f"TREE leaves {len(at)}, sheet {n} x {m}", flush=True)
    return seen, stand, at


class Hedge(NamedTuple):
    """A clipped hedge along x or along y: its picture runs on from one length to the next, and its sheet stands along its front."""

    way: str
    long: float = 4.5
    high: float = 1.25
    deep: float = 0.8


HEDGES = {"hedge_x": Hedge("x"), "hedge_y": Hedge("y")}


def hedged(studio: Nursery, hedge: Hedge, px: float = 100.0) -> tuple[np.ndarray, Sheet]:
    """The picture of a length of hedge: seen on an upright sheet along its front foot, what lies behind that stands higher on it."""
    rng = np.random.default_rng(131)
    n, half = 5200, hedge.deep / 2
    a = rng.uniform(0, hedge.long, n)
    face = rng.uniform(size=n)
    b, z = rng.uniform(-half, half, n), rng.uniform(0.02, hedge.high, n)
    out = np.zeros((n, 2))
    top, front = face < 0.42, (face >= 0.42) & (face < 0.78)
    back = face >= 0.78
    z[top], out[top, 1] = hedge.high - rng.uniform(0, 0.09, top.sum()), 1
    b[front], out[front, 0] = -half + rng.uniform(0, 0.1, front.sum()), -1
    b[back], out[back, 0] = half - rng.uniform(0, 0.1, back.sum()), 1
    b *= 1 - 0.12 * (z / hedge.high) ** 2
    swell = 0.035 * np.sin(math.tau * (2 * a / hedge.long + 0.2)) + 0.025 * np.sin(
        math.tau * (5 * a / hedge.long + 0.7)
    )
    z = z + swell * (z / hedge.high)
    core = rng.uniform(size=n) < 0.18
    green = np.clip(0.5 + 0.4 * top + rng.normal(0, 0.18, n) - 0.35 * core, 0, 1)
    parts = []
    for shift in (-1, 0, 1):
        along = a + shift * hedge.long
        at = np.stack([along, b, z], 1)
        ways = np.stack(
            [
                rng.normal(0, 0.8, n),
                out[:, 0] + rng.normal(0, 0.3, n),
                out[:, 1] + rng.normal(0, 0.3, n),
            ],
            1,
        )
        if hedge.way == "y":
            # Its front looks to -x, so what was along x runs along -y.
            at = np.stack([b, -at[:, 0], z], 1)
            ways = np.stack([ways[:, 1], -ways[:, 0], ways[:, 2]], 1)
        parts.append(leaved(rng, "box", at, ways, green, 1.25))
        rng = np.random.default_rng(132)
    studio.clear()
    studio.lawn()
    studio.pile(pile(parts))
    # On a sheet along the front what lies behind it is seen as much higher as it lies further back.
    tall = hedge.high + hedge.deep + 0.1
    corner = (
        Vector((0, -half - 0.06, -0.12)) if hedge.way == "x" else Vector((-half - 0.06, 0, -0.12))
    )
    along = Vector((1, 0, 0)) if hedge.way == "x" else Vector((0, -1, 0))
    n, m = round(hedge.long * px), math.ceil((tall + 0.3) * px / 4) * 4
    seen = studio.draw(corner, along * hedge.long, UP * (m / px), px)[::-1]
    return seen, Sheet(half + 0.06, 0.0, hedge.long, -0.12, m / px - 0.12)


def shade(tree: Tree, at: Points, many: int = 640) -> tuple[list, list]:
    """A rough mesh of a tree's boughs that throws its shade: leaning squares where its leaves are and a trunk."""
    rng = np.random.default_rng(tree.seed + 500)
    points, faces = [], []
    size = 0.044 * tree.wide * (1.0 if tree.shape != "clipped" else 0.9)
    for spot in at[rng.choice(len(at), min(many, len(at)), replace=False)]:
        a, b = rng.normal(0, 1, (2, 3))
        a[2] *= 0.5
        b[2] *= 0.5
        a /= np.linalg.norm(a)
        b -= a * (a @ b)
        b /= np.linalg.norm(b)
        r = size * rng.uniform(0.75, 1.25)
        first = len(points)
        points += [spot + r * (s * a + t * b) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces.append((first, first + 1, first + 2, first + 3))
    if tree.shape != "bush":
        first, r = len(points), tree.girth
        for z in (0.0, 0.62 * tree.high):
            points += [
                np.array((r * math.cos(t), r * math.sin(t), z)) for t in np.arange(5) * math.tau / 5
            ]
        faces += [
            (first + k, first + (k + 1) % 5, first + 5 + (k + 1) % 5, first + 5 + k)
            for k in range(5)
        ]
    return points, faces


def laid(sizes: dict[str, tuple[int, int]]) -> tuple[dict[str, tuple[int, int]], int]:
    """Where each picture lies in the one of them all, the tallest first in rows, and how tall that is."""
    spots, x, y, row = {}, 0, 0, 0
    for name, (n, m) in sorted(sizes.items(), key=lambda one: -one[1][1]):
        if x + n + 2 * PAD > WIDE:
            x, y, row = 0, y + row, 0
        spots[name] = x + PAD, y + PAD
        x, row = x + n + 2 * PAD, max(row, m + 2 * PAD)
    return spots, math.ceil((y + row) / 4) * 4


def save(whole: np.ndarray, path: Path) -> None:
    """Writes the sheet with its colours as they are where it is solid: the scene's import makes them as faint as their cover."""
    colour = whole[..., :3] / np.maximum(whole[..., 3:], 1 / 255) / WHITEST
    colour = np.clip(colour, 0, 1) * (whole[..., 3:] > 0.004)
    colour = np.where(colour <= 0.0031308, colour * 12.92, 1.055 * colour ** (1 / 2.4) - 0.055)
    solid = np.concatenate([colour, np.clip(whole[..., 3:], 0, 1)], 2)[::-1].astype(np.float32)
    image = bpy.data.images.new(path.stem, whole.shape[1], whole.shape[0], alpha=True)
    image.pixels.foreach_set(solid.ravel())
    image.filepath_raw, image.file_format = str(path), "WEBP"
    image.save(quality=92)


def gathered(out: Path) -> None:
    """All pictures on one sheet, a table of where each lies and how its sheet stands, and the meshes that throw their shade."""
    every = [*TREES, *HEDGES]
    known = {name: json.loads((out / f"tree_{name}.json").read_text()) for name in every}
    seen = {name: np.load(out / f"tree_{name}.npy") for name in every}
    spots, tall = laid({name: (p.shape[1], p.shape[0]) for name, p in seen.items()})
    whole = np.zeros((tall, WIDE, 4), np.float32)
    for name, p in seen.items():
        x, y = spots[name]
        whole[y : y + p.shape[0], x : x + p.shape[1]] = p
        known[name]["place"] = [x / WIDE, y / tall, p.shape[1] / WIDE, p.shape[0] / tall]
    save(whole, out / "trees.webp")
    (out / "trees.json").write_text(json.dumps(known, indent=1))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, tree in TREES.items():
        mesh = bpy.data.meshes.new(name)
        points, faces = shade(tree, np.load(out / f"tree_{name}_at.npy"))
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    bpy.ops.export_scene.gltf(filepath=str(out / "trees.glb"), export_format="GLB", export_yup=True)
    print(f"TREE sheet {WIDE} x {tall}", flush=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    flags = dict(a[2:].split("=") for a in argv if a.startswith("--"))
    folder, *names = [a for a in argv if not a.startswith("--")]
    out = Path(folder)
    if names == ["sheet"]:
        gathered(out)
        return
    names = names or [*TREES, *HEDGES]
    if "part" in flags:
        k, of = map(int, flags["part"].split("/"))
        names = names[k - 1 :: of]
    studio = Nursery(int(flags.get("spp", 64)))
    for name in names:
        if name in HEDGES:
            seen, stand = hedged(studio, HEDGES[name])
            np.save(out / f"tree_{name}.npy", seen.astype(np.float32))
            (out / f"tree_{name}.json").write_text(
                json.dumps({k: round(float(v), 4) for k, v in stand._asdict().items()})
            )
            continue
        tree = TREES[name]
        seen, stand, at = picture(studio, tree)
        np.save(out / f"tree_{name}.npy", seen.astype(np.float32))
        np.save(out / f"tree_{name}_at.npy", at.astype(np.float32))
        told = {**stand._asdict(), "wide": tree.wide, "tall": tree.high}
        (out / f"tree_{name}.json").write_text(
            json.dumps({k: round(float(v), 4) for k, v in told.items()})
        )


if __name__ == "__main__":
    main()
