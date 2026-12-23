"""The wheat fields of the Godot trial: real wheat, stalk by stalk, drawn by Cycles as the scene's camera sees it.

The camera never turns and the sun stands still, so a field can be a picture. The wheat is sown here at its true size, lit as
the scene is lit and seen from where the scene is seen, and the pictures are laid on sheets at the height of its ears: the inside
of the field on one that repeats, its rim on strips along its edges, where the stalks stand free against the meadow. That is as
dense and fine as a real field from up close, costs a few triangles and cannot break into dots from afar.

What a picture holds is how much of the light falling on level ground it gives back, so the scene lights it and throws its
shadows on it like on anything else. Everything is in metres in the farmsteads' frame, x along the field to the upper right of
the picture and y back towards its farmstead, the field's back left corner at nothing.

Sheaves are bound of the same stalks. The stooks on the stubble, what lies about the reapers and the load of the wagon are pictures
too, each on an upright sheet before what it shows. What in the scene stands before some of a sheaf is cut out of its picture.

    blender -b --factory-startup --python godot/blender/wheat_field.py -- OUT [--spp=48] [pictures…]
"""

from __future__ import annotations

import math
import sys
import time
from collections.abc import Callable
from functools import partial
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))

from farm_kit import Farm
from wheat_farm import BEARER, BED, WAGON_AT, bearer, reaping, wagon

VIEW = Vector((-1, -1, 1)).normalized()
SUN = Vector((-0.679, 0.198, 0.8)).normalized()
SUNLIGHT = 1.6 * np.array((1.0, 0.96, 0.9))
SKYLIGHT = np.array((0.31, 0.40, 0.52))
"""The scene's sun and what comes from its sky, so that what lies in shade here is as dark as there."""

EARS = 1.2
"""How high the sheet with the picture of the field lies."""
LAND = 4.25
TILE = 4 * LAND
"""The strip a man sows at a time, a furrow between it and the next, and how many metres the picture of the inside repeats after."""
FIELD = 68.0, 10 * LAND
WIND = math.radians(-24)
COMBED = math.radians(30)
"""Which way the wheat leans, from x round to y, and which way its wisps are drawn out on the ground: both run up the picture
and to its right."""

Wave = Callable[[np.ndarray, np.ndarray], np.ndarray]


def linear(rgb: tuple[int, int, int]) -> np.ndarray:
    c = np.asarray(rgb, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def waves(
    seed: int,
    low: float,
    high: float,
    many: int = 14,
    along: float | None = None,
    drawn: float = 2.4,
    period: float = TILE,
) -> Wave:
    """Soft uneven ground: a sum of waves between two lengths in metres that repeats every `period`, about one either way. With
    a direction `along`, in radians, its swells are drawn out that way to `drawn` times their width."""
    rng = np.random.default_rng(seed)
    runs = []
    while len(runs) < many:
        k = rng.integers(-round(period / low), round(period / low) + 1, 2)
        u, v = k / period
        if along is not None:
            c, d = math.cos(along), math.sin(along)
            u, v = drawn * (u * c + v * d), v * c - u * d
        if 1 / high <= math.hypot(u, v) <= 1 / low:
            runs.append((*(math.tau * k / period), rng.uniform(0, math.tau)))

    def wave(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return sum(np.sin(a * x + b * y + c) for a, b, c in runs) / math.sqrt(many / 2)

    return wave


# What grows


FILM = 1.5
"""How much lighter the scene lays the pictures than they are, as its film pales what is bright and yellow."""
STUFFS = {
    "straw": ((244, 194, 30), (178, 136, 30), 0.3),
    "ear": ((255, 211, 28), None, 0.25),
    "awn": ((255, 228, 48), None, 0.4),
    "leaf": ((230, 184, 32), (178, 136, 30), 0.4),
    "green": ((127, 151, 69), (96, 116, 50), 0.35),
    "poppy": ((226, 26, 10), None, 0.35),
    "cornflower": ((48, 80, 215), None, 0.3),
    "daisy": ((215, 213, 205), None, 0.3),
    "eye": ((215, 150, 20), None, 0.1),
    "stub": ((255, 234, 122), (218, 180, 80), 0.25),
    "cane": ((255, 212, 86), None, 0.3),
    "husk": ((236, 192, 62), None, 0.4),
    "clod": ((106, 91, 58), None, 0.0),
    "stone": ((150, 146, 138), None, 0.0),
    "soil": ((106, 91, 58), None, 0.0),
    "chaff": ((166, 146, 86), None, 0.0),
    "yard": ((100, 97, 48), None, 0.0),
    "hay": ((196, 176, 84), (140, 134, 62), 0.35),
}
"""Each stuff's colour, its colour near the ground and how much light comes through it. They are deeper than the true ones, so
that they come out right on the scene's film."""


EARTHS = "soil", "chaff", "yard"
"""Bare ground under wheat, under stubble and in a farmyard."""


def stuff(name: str) -> bpy.types.Material:
    """Matt stuff, every plant a shade of its own."""
    colour, low, glow = STUFFS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, both = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader")
    front, through = n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeBsdfTranslucent")
    own, tone = n.new("ShaderNodeObjectInfo"), n.new("ShaderNodeHueSaturation")
    spread = n.new("ShaderNodeMapRange")
    spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = 0.8, 1.15
    link(own.outputs["Random"], spread.inputs["Value"])
    set_tone, times = n.new("ShaderNodeAttribute"), n.new("ShaderNodeMath")
    set_tone.attribute_name = "tone"
    if name not in EARTHS:
        set_tone.attribute_type = "INSTANCER"
    times.operation = "MULTIPLY"
    link(spread.outputs["Result"], times.inputs[0])
    link(set_tone.outputs["Fac"], times.inputs[1])
    link(times.outputs[0], tone.inputs["Value"])
    tone.inputs["Color"].default_value = (*linear(colour), 1)
    last = tone.outputs["Color"]
    if low:
        spot, split = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
        high, blend = n.new("ShaderNodeMapRange"), n.new("ShaderNodeMix")
        link(spot.outputs["Position"], split.inputs[0])
        link(split.outputs["Z"], high.inputs["Value"])
        reach = 0.1 if name == "stub" else 0.9
        high.inputs["From Min"].default_value, high.inputs["From Max"].default_value = 0.03, reach
        blend.data_type = "RGBA"
        link(high.outputs["Result"], blend.inputs["Factor"])
        blend.inputs[6].default_value = (*linear(low), 1)
        link(last, blend.inputs[7])
        last = blend.outputs[2]
    for shade in (front, through):
        link(last, shade.inputs["Color"])
    both.inputs[0].default_value = glow
    link(front.outputs[0], both.inputs[1])
    link(through.outputs[0], both.inputs[2])
    link(both.outputs[0], out.inputs[0])
    return m


class Plant:
    """One plant about the origin, its faces each of a stuff."""

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)
        self.points: list[np.ndarray] = []
        self.faces: list[tuple[int, ...]] = []
        self.stuffs: list[int] = []

    def add(self, points: list, faces: list, name: str) -> None:
        first = len(self.points)
        self.points += [np.asarray(p, float) for p in points]
        self.faces += [tuple(first + i for i in face) for face in faces]
        self.stuffs += [list(STUFFS).index(name)] * len(faces)

    def stem(self, line: list[np.ndarray], r: float, name: str) -> None:
        around = [(1.0, 0.0, 0.0), (-0.5, 0.87, 0.0), (-0.5, -0.87, 0.0)]
        rings = [p + r * np.array(a) for p in line for a in around]
        sides = [(i, (i + 1) % 3, (i + 1) % 3 + 3, i + 3) for i in range(3)]
        steps = range(0, 3 * (len(line) - 1), 3)
        self.add(rings, [tuple(k + s for k in side) for s in steps for side in sides], name)

    def blade(self, foot: np.ndarray, long: float, wide: float, up: float, name: str) -> None:
        """A leaf that leaves its stalk at an angle `up` and hangs over."""
        turn = self.rng.uniform(0, math.tau)
        out, side = np.array((math.cos(turn), math.sin(turn), 0)), None
        side = np.array((-out[1], out[0], 0))
        spot, rib, n = np.array(foot, float), [], 5
        for i in range(n + 1):
            half, twist = wide * (1 - 0.9 * (i / n) ** 2), self.rng.uniform(-0.5, 0.5)
            across = side * math.cos(twist) + np.array((0, 0, math.sin(twist)))
            rib += [spot - across * half, spot + across * half]
            spot = spot + (out * math.cos(up) + np.array((0, 0, math.sin(up)))) * long / n
            up -= math.radians(self.rng.uniform(16, 38))
        self.add(rib, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], name)

    def mesh(self, name: str) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in self.points], [], self.faces)
        for each in STUFFS:
            mesh.materials.append(bpy.data.materials[each])
        mesh.polygons.foreach_set("material_index", self.stuffs)
        return bpy.data.objects.new(name, mesh)


def stalk(seed: int, cut: int = 0) -> Plant:
    """A stalk of ripe bearded wheat, 1.3 metres tall with its ear, which nods along x, or what is cut of it above so many
    twelfths of its height."""
    p, (stem, leaf) = Plant(seed), ("cane", "husk") if cut else ("straw", "leaf")
    r = p.rng
    nod, bow, n = math.radians(r.uniform(30, 95)), r.uniform(-0.02, 0.02), 12
    line, spot = [], np.zeros(3)
    for i in range(n + 1):
        line.append(spot.copy())
        t = i / n
        lean = math.radians(3) * t + 0.75 * nod * max(0.0, (t - 0.72) / 0.28) ** 2
        spot = spot + np.array((math.sin(lean), bow * math.sin(3 * t), math.cos(lean))) * 1.16 / n
    line = [point - line[cut] for point in line]
    p.stem([line[i] for i in (0, 1, 4, 5, 8, 9, 10, 11, 12) if i >= cut], 0.0021, stem)
    for low, high in ((0.25, 0.4), (0.45, 0.65), (0.7, 0.9)):
        foot = line[int(r.uniform(low, high) * n)]
        if foot[2] < 0:
            continue
        up = math.radians(r.uniform(35, 70))
        p.blade(foot, r.uniform(0.12, 0.24), r.uniform(0.0035, 0.006), up, leaf)
    gem = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    at, lean, long, rows = line[-1], 0.75 * nod, r.uniform(0.09, 0.11), 9
    for i in range(rows):
        way = np.array((math.sin(lean), 0, math.cos(lean)))
        flat = np.cross(way, (0, 1, 0))
        for side in (-1, 1):
            out = 0.72 * side * np.array((0, 1, 0)) + 0.7 * way
            out = out / np.linalg.norm(out)
            big = (0.0165 if 0 < i < rows - 1 else 0.013) * r.uniform(0.9, 1.1)
            wide = np.cross(out, flat)
            wide, deep = wide / np.linalg.norm(wide) * 0.006, flat * 0.006
            middle, tip = at + out * big * 0.45, at + out * big * 1.25
            belly = [middle + wide, middle + deep, middle - wide, middle - deep]
            p.add([at - out * big * 0.1, *belly, tip], gem, "ear")
            beard = 0.92 * way + side * np.array((0, r.uniform(0.18, 0.42), 0))
            beard = beard + flat * r.uniform(-0.25, 0.25)
            beard = beard / np.linalg.norm(beard)
            thin = np.cross(beard, r.normal(size=3))
            thin = thin / np.linalg.norm(thin) * 0.0011
            end = tip + beard * r.uniform(0.05, 0.085)
            p.add([tip - thin, tip + thin, end], [(0, 1, 2)], "awn")
        at = at + way * long / rows
        lean += math.radians(r.uniform(1, 4))
    return p


def flower(seed: int, kind: str) -> Plant:
    """A flower of the cornfields as tall as the wheat: a red poppy, a blue cornflower or a white daisy with a yellow eye."""
    p = Plant(seed)
    r = p.rng
    tall, lean = r.uniform(0.95, 1.12), r.uniform(-0.12, 0.12, 2)
    line = [np.array((*(lean * t * t), tall * t)) for t in (0.0, 0.35, 0.7, 1.0)]
    p.stem(line, 0.0025, "green")
    for t in r.uniform(0.15, 0.7, 5):
        p.blade(np.array((*(lean * t * t), tall * t)), r.uniform(0.08, 0.16), 0.006, 0.9, "green")
    top = line[-1]
    petals, reach, cup = {"poppy": (4, 0.055, 0.5), "cornflower": (9, 0.034, 0.5)}.get(
        kind, (13, 0.036, 0.1)
    )
    tip = np.array((*r.uniform(-0.35, 0.35, 2), 1.0))
    tip = tip / np.linalg.norm(tip)
    one = np.cross(tip, (1.0, 0.2, 0.0))
    one = one / np.linalg.norm(one)
    two = np.cross(tip, one)
    for k in range(petals):
        turn = math.tau * (k + r.uniform(-0.15, 0.15)) / petals
        out = one * math.cos(turn) + two * math.sin(turn)
        side = np.cross(tip, out)
        far = reach * r.uniform(0.85, 1.15)
        half = (0.95 if kind == "poppy" else 2.6 / petals) * far
        ring = [top, top + out * far * 0.6 + side * half + tip * far * cup * 0.7]
        ring += [top + out * far + side * half * 0.6 + tip * far * cup]
        ring += [top + out * far - side * half * 0.6 + tip * far * cup]
        ring += [top + out * far * 0.6 - side * half + tip * far * cup * 0.7]
        p.add(ring, [(0, 1, 2, 3, 4)], kind)
    if kind != "cornflower":
        r_eye, eye = (0.012, "eye") if kind == "daisy" else (0.008, "soil")
        turns = [math.tau * k / 6 for k in range(6)]
        rim = [top + r_eye * (one * math.cos(t) + two * math.sin(t)) + tip * 0.006 for t in turns]
        p.add([*rim, top + tip * 0.014], [(k, (k + 1) % 6, 6) for k in range(6)], eye)
    return p


def tuft(seed: int, name: str = "green") -> Plant:
    """A tuft of the meadow's grass."""
    p = Plant(seed)
    for _ in range(22):
        foot = np.array((*p.rng.normal(0, 0.05, 2), 0))
        p.blade(foot, p.rng.uniform(0.15, 0.45), 0.004, p.rng.uniform(1.0, 1.5), name)
    return p


def stubs(seed: int) -> Plant:
    """A hand's breadth of a reaped row: the stalks cut off a hand above the ground."""
    p = Plant(seed)
    for _ in range(12):
        foot = np.array((*(p.rng.normal(0, 1, 2) * (0.035, 0.014)), 0))
        tall, lean = p.rng.uniform(0.08, 0.15), p.rng.normal(0, 0.14, 2)
        p.stem([foot, foot + np.array((*(lean * tall), tall))], 0.003, "stub")
    return p


def cane(seed: int) -> Plant:
    """The lower half metre of a cut stalk with what is left of its leaves."""
    p = Plant(seed)
    bow = p.rng.uniform(-0.008, 0.008, 2)
    line = [np.array((*(bow * math.sin(math.pi * t)), 0.5 * t)) for t in (0.0, 0.5, 1.0)]
    p.stem(line, 0.0026, "cane")
    for _ in range(2):
        foot = np.array((0, 0, p.rng.uniform(0.1, 0.45)))
        p.blade(foot, p.rng.uniform(0.1, 0.2), 0.004, p.rng.uniform(0.8, 1.4), "husk")
    return p


def band(seed: int) -> Plant:
    """What ties a sheaf: a rope of twisted straw round z, its knot at one side."""
    p = Plant(seed)
    for k in range(16):
        start, line = p.rng.uniform(0, math.tau), []
        for i in range(9):
            turn = start + i * 0.32
            twist = 9 * turn + k * math.tau / 16
            r = TIE + 0.012 + 0.014 * math.cos(twist)
            line.append(np.array((r * math.cos(turn), r * math.sin(turn), 0.02 * math.sin(twist))))
        p.stem(line, 0.0045, "husk")
    for _ in range(14):
        foot = np.array((TIE + 0.02, p.rng.normal(0, 0.012), p.rng.normal(0, 0.012)))
        p.stem([foot, foot + p.rng.normal(0, 1, 3) * (0.05, 0.09, 0.05)], 0.003, "husk")
    return p


def strew(seed: int) -> Plant:
    """A few straws that fell and lie about, along x more or less."""
    p = Plant(seed)
    for _ in range(3):
        turn, long = p.rng.normal(0, 0.6), p.rng.uniform(0.15, 0.5)
        way = np.array((math.cos(turn), math.sin(turn), 0))
        foot = np.array((*p.rng.normal(0, 0.12, 2), p.rng.uniform(0.01, 0.05)))
        middle = foot + way * long / 2 + np.array((0, 0, p.rng.uniform(0, 0.03)))
        p.stem([foot, middle, foot + way * long], 0.0028, "stub")
    return p


def lump(seed: int, name: str) -> Plant:
    """A clod of earth or a pebble, a decimetre across before it is sized."""
    p = Plant(seed)
    rows, turns = 3, 7
    points = [np.array((0, 0, 0.035))]
    for i in range(1, rows + 1):
        up = math.pi / 2 * (1 - i / rows)
        for k in range(turns):
            t, r = math.tau * (k + 0.5 * (i % 2)) / turns, 0.05 * p.rng.uniform(0.8, 1.2)
            points.append(
                r
                * np.array(
                    (math.cos(t) * math.cos(up), math.sin(t) * math.cos(up), 0.7 * math.sin(up))
                )
            )
    faces = [(0, 1 + k, 1 + (k + 1) % turns) for k in range(turns)]
    for i in range(rows - 1):
        a, b = 1 + i * turns, 1 + (i + 1) * turns
        faces += [(a + k, b + k, b + (k + 1) % turns, a + (k + 1) % turns) for k in range(turns)]
    p.add(points, faces, name)
    return p


TIE = 0.115
"""The radius of a sheaf where it is tied."""
SHAPES = {
    "stalk": (14, stalk),
    "poppy": (4, lambda seed: flower(seed, "poppy")),
    "cornflower": (4, lambda seed: flower(seed, "cornflower")),
    "daisy": (4, lambda seed: flower(seed, "daisy")),
    "tuft": (6, tuft),
    "stubs": (8, stubs),
    "strew": (6, strew),
    "cane": (6, cane),
    "top": (12, lambda seed: stalk(seed, 5)),
    "mown": (8, lambda seed: stalk(seed, 1)),
    "band": (3, band),
    "clod": (5, lambda seed: lump(seed, "clod")),
    "stone": (4, lambda seed: lump(seed, "stone")),
    "hay": (6, lambda seed: tuft(seed, "hay")),
}
"""How many different ones there are of each plant, and what draws one."""


def kinds(rng: np.random.Generator, name: str, many: int) -> np.ndarray:
    """So many plants of a kind, each one of its different ones."""
    names = list(SHAPES)
    first = sum(SHAPES[each][0] for each in names[: names.index(name)])
    return first + rng.integers(0, SHAPES[name][0], many)


# Sowing


class Sown(NamedTuple):
    """Plants where they stand: their feet, their size, which way and how far they lean, in radians along x and y, their kind, a
    number of their own to tell them apart by and how light they are."""

    x: np.ndarray
    y: np.ndarray
    size: np.ndarray
    lean: np.ndarray
    kind: np.ndarray
    luck: np.ndarray
    tone: np.ndarray

    def only(self, keep: np.ndarray) -> Sown:
        return Sown(*(part[keep] for part in self))


def tile(seed: int = 5, apart: float = 0.1, stalks: int = 4) -> Sown:
    """The wheat on one repeating piece of field, four lands deep, in wisps of a few stalks that lean alike, as the wind left
    them. Each land stands highest at its front, in a step down to the next with a thin dark furrow at its foot."""
    rng = np.random.default_rng(seed)
    n = round(TILE / apart)
    x, y = (g.ravel() * TILE / n for g in np.meshgrid(np.arange(n), np.arange(n)))
    x = (x + rng.uniform(0, 1, x.size) * TILE / n) % TILE
    y = (y + rng.uniform(0, 1, x.size) * TILE / n) % TILE
    back = (y + 0.045 * waves(1, 2, 9)(x, 0 * y)) / LAND % 1
    rough = 0.02 * waves(2, 1.2, 5)(x, y) + rng.normal(0, 0.035, x.size)
    size = 1.02 + rough - 0.13 * back**0.7
    way = WIND + 0.12 * waves(4, 3, 12)(x, y) + rng.normal(0, 0.12, x.size)
    wind = np.radians(12 + 2 * waves(3, 2.5, 9)(x, y) + rng.normal(0, 2, x.size))
    tone = 0.78 + 0.28 * np.clip(back / 0.5, 0, 1) ** 0.75
    combed = waves(6, 0.16, 0.4, 200, COMBED, 3.0)(x, y)
    tone *= np.clip(1 + 0.14 * combed, 0.6, 1.4)
    size += 0.035 * combed

    def each(wisp: np.ndarray, by: float) -> np.ndarray:
        return np.repeat(wisp, stalks) + rng.normal(0, by, wisp.size * stalks)

    along, across = rng.normal(0, 0.08, x.size * stalks), rng.normal(0, 0.015, x.size * stalks)
    foot = each(x, 0) + along * math.cos(COMBED) - across * math.sin(COMBED)
    deep = each(y, 0) + along * math.sin(COMBED) + across * math.cos(COMBED)
    lean = np.stack([each(wind * np.cos(way), 0.08), each(wind * np.sin(way), 0.08)], 1)
    step = np.minimum(back, 1 - back) * LAND
    keep = rng.random(foot.size) > 0.45 * np.exp(-((each(step, 0) / 0.15) ** 2))
    kind, luck = kinds(rng, "stalk", foot.size), rng.random(foot.size)
    return Sown(foot, deep, each(size, 0.02), lean, kind, luck, each(tone, 0.04)).only(keep)


THIN, ROUND = 1.9, 2.5
"""Over how many metres the wheat thins out towards the meadow and how round the corners of a field are."""


class Plot(NamedTuple):
    """A field: how far it runs from its back left corner, x to the right and y, below nothing, to the front, and whether its
    front is cut, as the reapers left it, or as it grew."""

    long: float
    deep: float
    cut: bool

    def depth(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """How far in from where it meets the meadow a spot lies. A cut front meets no meadow."""
        half, front = self.long / 2, (self.deep + 20 * self.cut) / 2
        u, v = np.abs(x - half) - half + ROUND, np.abs(y + front) - front + ROUND
        corner = np.hypot(np.maximum(u, 0), np.maximum(v, 0))
        return ROUND - corner - np.minimum(np.maximum(u, v), 0) - verge(x, y)

    def outward(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Which way the meadow is nearest."""
        e = 0.05
        gone = [
            self.depth(x + e, y) - self.depth(x - e, y),
            self.depth(x, y + e) - self.depth(x, y - e),
        ]
        way = -np.stack(gone, 1)
        return way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6)


WHOLE, REAPED = Plot(*FIELD, False), Plot(FIELD[0], FIELD[1] - 4 * LAND, True)
"""A field as it grew and one with four lands of it reaped."""


def verge(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How far inside its plot the wheat begins: the edge wanders."""
    return np.clip(0.2 + 0.2 * waves(10, 1.4, 8, 24)(x, y), 0, 0.55)


Area = tuple[float, float, float, float]


def within(sown: Sown, area: Area) -> Sown:
    x0, x1, y0, y1 = area
    return sown.only((sown.x > x0) & (sown.x < x1) & (sown.y > y0) & (sown.y < y1))


def spread(base: Sown, area: Area, period: float = TILE) -> Sown:
    """A repeating piece of ground laid over an area, x from and to and y from and to."""
    x0, x1, y0, y1 = area
    parts = []
    for i in range(math.floor(x0 / period), math.ceil(x1 / period)):
        for j in range(math.floor(y0 / period), math.ceil(y1 / period)):
            moved = base._replace(x=base.x + i * period, y=base.y + j * period)
            parts.append(within(moved, area))
    return together(parts)


def together(parts: list[Sown]) -> Sown:
    return Sown(*(np.concatenate(some) for some in zip(*parts, strict=True)))


def rimmed(sown: Sown, plot: Plot) -> Sown:
    """The wheat of a field with its edges: there it thins out into the meadow in clumps, stands lower and leans out into the
    light, but a cut front stands as straight as a wall."""
    x, y, size, lean = sown.x, sown.y, sown.size.copy(), sown.lean.copy()
    deep = plot.depth(x, y)
    clumps = 0.4 * waves(21, 0.35, 1.6, 40)(x, y)
    keep = sown.luck < np.clip((deep + clumps * np.exp(-np.maximum(deep, 0))) / THIN, 0, 1) ** 1.4
    own, near = 7.3 * sown.luck % 1, np.exp(-np.maximum(deep, 0) / 0.7)
    size *= 1 - near * (0.05 + 0.3 * own)
    lean += (near * np.radians(3 + 20 * own))[:, None] * plot.outward(x, y)
    if plot.cut:
        wall = y + plot.deep
        keep &= wall > 0.03 * waves(20, 0.5, 3)(x, 0 * x)
        fallen = np.exp(-np.maximum(wall, 0) / 0.05) * (own > 0.86)
        lean += np.outer(np.radians(60) * fallen * (own - 0.6), (0, -1))
    return sown._replace(size=size, lean=lean).only(keep & (deep > 0))


FLOWERS = "poppy", "cornflower", "daisy"


def fringe(rng: np.random.Generator, long: float) -> Sown:
    """What grows wild along so many metres of a field's edge, x along it and y inwards: flowers in drifts, most of a drift alike,
    and tufts of the meadow's grass, more of them dry the further in they stand."""
    many = rng.integers(2, 13, round(long / 1.5))
    n = many.sum()
    at = np.repeat(rng.uniform(0, long, many.size), many) + rng.normal(0, 0.35, n)
    like = np.repeat(rng.choice(3, many.size, p=(0.36, 0.36, 0.28)), many)
    like = np.where(rng.random(n) < 0.85, like, rng.integers(0, 3, n))
    kind = np.choose(like, [kinds(rng, name, n) for name in FLOWERS])
    deep = np.repeat(rng.normal(0.55, 0.45, many.size), many) + rng.normal(0, 0.28, n)
    size = rng.uniform(0.7, 1.05, n) - 0.25 * np.exp(-np.maximum(deep, 0) / 0.4)
    blooms = Sown(at, deep, size, rng.normal(0, 0.12, (n, 2)), kind, rng.random(n), np.ones(n))
    n = round(long * 70)
    at, deep = rng.uniform(0, long, n), np.clip(rng.normal(0.1, 0.62, n), -1.15, 1.8)
    full = waves(22, 0.4, 2.5, 40)(at, deep) + rng.normal(0, 0.6, n) > -0.1
    dry = rng.random(n) < np.clip(0.45 + 0.35 * deep, 0.08, 0.85)
    kind = np.where(dry, kinds(rng, "hay", n), kinds(rng, "tuft", n))
    size = rng.uniform(0.35, 0.95, n) * np.clip(0.75 + 0.25 * deep, 0.4, 1)
    tone, lean = rng.uniform(0.8, 1.2, n), rng.normal(0, 0.14, (n, 2))
    grass = Sown(at, deep, size, lean, kind, rng.random(n), tone).only(full)
    return together([blooms, grass])


def wild(plot: Plot) -> Sown:
    """The flowers and the grass all round a field but along a cut front, round its corners too. Fields of any depth have the same
    ones at the same distance from their back."""
    parts, (long, deep) = [], FIELD
    for k, side in enumerate(("left", "right", "back", "front")):
        if side == "front" and plot.cut:
            continue
        run = deep if side in ("left", "right") else long
        some = fringe(np.random.default_rng(30 + k), run)
        ends = np.clip(ROUND - np.minimum(some.x, run - some.x), 0, ROUND)
        inner = some.y + ROUND - np.sqrt(ROUND**2 - ends**2)
        x, y = {
            "left": (inner, -some.x),
            "right": (long - inner, -some.x),
            "back": (some.x, -inner),
            "front": (some.x, inner - plot.deep),
        }[side]
        parts.append(some._replace(x=x, y=y))
    every = together(parts)
    return every.only(every.y > -plot.deep - (0.3 if plot.cut else 2.0))


HALF = FIELD[0] / 2


def margin() -> Sown:
    """The flowers and the grass the reapers leave along the edge of their stubble, a piece that repeats every half field."""
    some = fringe(np.random.default_rng(37), HALF)
    some = some._replace(x=some.x % HALF, y=some.y - FIELD[1])
    return together([some._replace(x=some.x + k * HALF) for k in (-1, 0, 1)])


STUBBLE = 2 * LAND
"""How many metres the pictures of the stubble and of the trodden earth repeat after."""


def strewn(rng: np.random.Generator, name: str, each: float, low: float, high: float) -> Sown:
    """So many of a kind on every square metre of a repeating piece of ground, every which way and of any size between two."""
    n = round(each * STUBBLE**2)
    lean = np.outer(np.full(n, 1e-3), (1, 0)) if name == "strew" else rng.normal(0, 0.1, (n, 2))
    spots, luck = rng.uniform(0, STUBBLE, (2, n)), rng.random(n)
    return Sown(
        *spots,
        rng.uniform(low, high, n),
        lean,
        kinds(rng, name, n),
        luck,
        rng.uniform(0.75, 1.25, n),
    )


def mown(seed: int = 8) -> Sown:
    """Stubble: rows of cut stalks a quarter of a metre apart, straws and clods between them."""
    rng = np.random.default_rng(seed)
    rows = round(STUBBLE / 0.25)
    n = rows * round(STUBBLE / 0.05)
    x = rng.uniform(0, STUBBLE, n)
    y = (np.arange(n) % rows + 0.5) * STUBBLE / rows + rng.normal(0, 0.012, n)
    y += 0.03 * waves(50, 1.5, 6, period=STUBBLE)(x, 0 * x)
    size, tone = rng.uniform(0.8, 1.15, n), rng.uniform(0.85, 1.15, n)
    row = Sown(x, y, size, rng.normal(0, 0.06, (n, 2)), kinds(rng, "stubs", n), rng.random(n), tone)
    return together([row, strewn(rng, "strew", 34, 0.6, 1.2), strewn(rng, "clod", 24, 0.1, 0.4)])


def trodden(seed: int = 9) -> Sown:
    """The earth of a farmyard: small clods and pebbles, a straw here and there and short grass worn thin all over."""
    rng = np.random.default_rng(seed)
    parts = [strewn(rng, "tuft", 34, 0.08, 0.2), strewn(rng, "hay", 30, 0.08, 0.22)]
    parts += [strewn(rng, "clod", 160, 0.05, 0.26), strewn(rng, "stone", 12, 0.05, 0.26)]
    return together([*parts, strewn(rng, "strew", 2.5, 0.5, 1.0)])


# Sheaves


def turned(turn: float, axis: str) -> np.ndarray:
    return np.array(Matrix.Rotation(math.radians(turn), 3, axis))


class Heap(NamedTuple):
    """Plants anywhere: where they begin, which way their x, y and z run, their size, their kind and how light they are."""

    at: np.ndarray
    way: np.ndarray
    size: np.ndarray
    kind: np.ndarray
    tone: np.ndarray

    def moved(self, at: tuple[float, float, float], *turns: np.ndarray) -> Heap:
        """Turned by one after another, then moved."""
        spots, way = self.at, self.way
        for turn in turns:
            spots, way = spots @ turn.T, turn @ way
        return self._replace(at=spots + np.array(at), way=way)


def pile(parts: list[Heap]) -> Heap:
    return Heap(*(np.concatenate(some) for some in zip(*parts, strict=True)))


def along(way: np.ndarray, nod: np.ndarray) -> np.ndarray:
    """Turns whose z runs each its own way, their x as near to `nod` as it can."""
    z = way / np.linalg.norm(way, axis=1, keepdims=True)
    x = nod - (nod * z).sum(1, keepdims=True) * z
    x = x / np.linalg.norm(x, axis=1, keepdims=True)
    return np.stack([x, np.cross(z, x), z], 2)


def sheaf(seed: int, many: int = 460) -> Heap:
    """A sheaf standing on its butts about the origin: stalks cut to one length, drawn in half a metre up by a band of straw and
    spread again to their ears, which hang out all round."""
    rng = np.random.default_rng(seed)
    turn, far = rng.uniform(0, math.tau, many), np.sqrt(rng.random(many))
    out = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
    twisted = np.stack([np.cos(turn - 0.3), np.sin(turn - 0.3), 0 * turn], 1)
    foot = twisted * (0.21 * far + rng.normal(0, 0.012, many))[:, None]
    foot[:, 2] = np.abs(rng.normal(0, 0.02, many))
    waist = out * (TIE * far)[:, None] + np.array((0, 0, 0.5))
    head = out * (0.31 * far + rng.normal(0, 0.05, many))[:, None] + np.array((0, 0, 1.2))
    loose, own = rng.normal(0, 0.6, (many, 3)), rng.uniform(0.9, 1.08)

    def half(at: np.ndarray, way: np.ndarray, nod: np.ndarray, size: np.ndarray, name: str) -> Heap:
        return Heap(at, along(way, nod), size, kinds(rng, name, many), rng.normal(own, 0.11, many))

    long = np.linalg.norm(waist - foot, axis=1) / 0.5
    tie = turned(rng.uniform(0, 360), "Z")[None], np.ones(1), kinds(rng, "band", 1), np.full(1, 0.8)
    return pile(
        [
            half(foot, waist - foot, loose, long, "cane"),
            half(waist, head - waist, out + loose, rng.normal(1, 0.06, many), "top"),
            Heap(np.array([(0, 0, 0.5)]), *tie),
        ]
    )


def stook(seed: int) -> Heap:
    """Half a dozen sheaves set up to dry in two rows that lean on each other, their ears together."""
    rng = np.random.default_rng(seed)
    feet = [(-0.52, -0.27), (0.02, -0.31), (0.55, -0.27), (-0.36, 0.28), (0.2, 0.31), (0.7, 0.24)]
    parts = []
    for k, (x, y) in enumerate(feet[: 5 + seed % 2]):
        x, y = x + rng.normal(0, 0.04), y + rng.normal(0, 0.03)
        lean = turned(38 * y + rng.normal(0, 2), "X"), turned(-14 * x + rng.normal(0, 2), "Y")
        parts.append(sheaf(10 * seed + k).moved((x, y, 0), *lean))
    return pile(parts).moved((0, 0, 0), turned(rng.uniform(-14, 14) + 180 * (seed % 2), "Z"))


def harvest() -> Heap:
    """What lies about the reapers, along the foot of the standing wheat at y nothing: the swath of the last strokes and sheaves
    not yet gathered."""
    rng = np.random.default_rng(3)
    lying = ((-2.3, -1.75, 14), (-1.1, -2.2, -24), (3.0, -1.55, 6), (7.0, -1.25, -14))
    parts = [
        sheaf(90 + k).moved((x, y, 0.2), turned(-86, "X"), turned(turn, "Z"))
        for k, (x, y, turn) in enumerate(lying)
    ]
    n = 900
    x, y, z = rng.uniform(-3.8, 1.5, n), rng.normal(-0.95, 0.15, n), rng.normal(0.03, 0.06, n)
    turn = rng.normal(1.42, 0.24, n)
    way = np.stack([np.cos(turn), np.sin(turn), rng.normal(0.02, 0.05, n)], 1)
    way = along(way, rng.normal(0, 1, (n, 3)))
    size, tone = rng.uniform(0.7, 0.85, n), rng.normal(1, 0.1, n)
    parts.append(Heap(np.stack([x, y, np.abs(z)], 1), way, size, kinds(rng, "mown", n), tone))
    return pile(parts)


def held() -> Heap:
    """The sheaf in the arms of the woman, across her with its ears at her left shoulder."""
    x, y, turn = BEARER
    across = sheaf(95).moved((0.34, -0.55, 0.78), turned(-50, "X"))
    return across.moved((x, y, 0), turned(turn, "Z"))


def load() -> Heap:
    """Sheaves laid across the wagon with their butts out, each row in the hollows of the one under it, and the top ones along
    it."""
    rng, rows = np.random.default_rng(3), 4
    parts = []
    for row in range(rows):
        many = 9 - row % 2
        for k in range(many):
            for side in (-1, 1):
                x = 0.44 * (k - (many - 1) / 2) + rng.normal(0, 0.03)
                y = side * (1.25 - 0.06 * row + rng.normal(0, 0.05))
                lie = turned(side * rng.uniform(82, 94), "X"), turned(rng.normal(0, 5), "Z")
                z = 0.2 + 0.35 * row + rng.normal(0, 0.02)
                parts.append(sheaf(len(parts) + 200, 330).moved((x, y, z), *lie))
    for k in range(9):
        ahead = k < 6
        x, y = 0.4 * k - (2.0 if ahead else 1.1), rng.uniform(-0.55, 0.55)
        lie = (
            turned(rng.uniform(78, 90) * (1 if ahead else -1), "Y"),
            turned(rng.normal(0, 16), "Z"),
        )
        z = 0.2 + 0.35 * rows + rng.uniform(-0.05, 0.08)
        parts.append(sheaf(300 + k).moved((x, y, z), *lie))
    x, y, turn = WAGON_AT
    return pile(parts).moved((x, y, BED), turned(turn, "Z"))


def drawn_wagon(b: Farm) -> None:
    x, y, turn = WAGON_AT
    with b.moved(x, y, 0, turn):
        wagon(b)


# Drawing


class Studio:
    """An empty scene lit as the game's, seen as the game is seen."""

    def __init__(self, spp: int) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        for name in STUFFS:
            stuff(name)
        self.plants = bpy.data.collections.new("plants")
        k = 0
        for name, (many, make) in SHAPES.items():
            for seed in range(many):
                self.plants.objects.link(make(100 * (1 + k) + seed).mesh(f"plant{k:03d} {name}"))
                k += 1
        self._light()
        self._cycles(spp)
        self.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        self.camera.data.type, self.camera.data.clip_end = "ORTHO", 200
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        self.props: list[bpy.types.Object] = []

    def _light(self) -> None:
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy, sun.angle = math.pi * SUNLIGHT[0], math.radians(0.8)
        sun.color = SUNLIGHT / SUNLIGHT[0]
        lamp = bpy.data.objects.new("sun", sun)
        lamp.rotation_mode, lamp.rotation_quaternion = "QUATERNION", SUN.to_track_quat("Z", "Y")
        self.scene.collection.objects.link(lamp)
        sky = bpy.data.worlds.new("sky")
        sky.use_nodes = True
        sky.node_tree.nodes["Background"].inputs[0].default_value = (*SKYLIGHT, 1)
        self.scene.world = sky

    def _cycles(self, spp: int) -> None:
        self.scene.render.engine = "CYCLES"
        devices = bpy.context.preferences.addons["cycles"].preferences
        devices.compute_device_type = "METAL"
        devices.get_devices()
        for device in devices.devices:
            device.use = device.type == "METAL"
        cycles, render = self.scene.cycles, self.scene.render
        cycles.device, cycles.samples, cycles.use_denoising = "GPU", spp, False
        cycles.max_bounces, cycles.use_adaptive_sampling, cycles.filter_width = 5, False, 1.1
        render.film_transparent, render.resolution_percentage = True, 100
        self.scene.view_settings.view_transform = "Raw"
        picture = render.image_settings
        picture.file_format, picture.color_depth, picture.color_mode = "OPEN_EXR", "32", "RGBA"

    def clear(self) -> None:
        for thing in self.props:
            bpy.data.objects.remove(thing, do_unlink=True)
        self.props = []

    def put(self, thing: bpy.types.Object) -> None:
        self.scene.collection.objects.link(thing)
        self.props.append(thing)

    def soil(
        self, area: Area, plot: Plot | None = None, period: float = TILE, name: str = EARTHS[0]
    ) -> None:
        """Bare earth, lighter and darker, under the whole of an area or under the wheat of a field, as ragged at the edge."""
        step = 0.06
        (i0, i1), (j0, j1) = (
            (math.floor(p / step), math.ceil(q / step)) for p, q in (area[:2], area[2:])
        )
        n, m = i1 - i0 + 1, j1 - j0 + 1
        x, y = (g.ravel() * step for g in np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1)))
        bare = np.ones(x.size, bool)
        if plot:
            bare = plot.depth(x, y) > 1.0 + 0.4 * waves(60, 0.12, 0.9, 40)(x, y)
            bare &= (y > -plot.deep) | (not plot.cut)
        first = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)).ravel()
        ring = np.stack([first, first + 1, first + n + 1, first + n], 1)
        mesh = bpy.data.meshes.new("soil")
        mesh.from_pydata(np.stack([x, y, 0 * x], 1).tolist(), [], ring[bare[first]].tolist())
        mesh.materials.append(bpy.data.materials[name])
        tone = 1 + 0.13 * waves(61, 0.13, 1.2, 40, period=period)(x, y)
        mesh.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", tone)
        self.put(bpy.data.objects.new("soil", mesh))

    def meadow(self, area: Area) -> None:
        """Level ground of which only the shade on it is drawn."""
        mesh = bpy.data.meshes.new("meadow")
        x0, x1, y0, y1 = area
        ring = [(x0, y0, -0.01), (x1, y0, -0.01), (x1, y1, -0.01), (x0, y1, -0.01)]
        mesh.from_pydata(ring, [], [(0, 1, 2, 3)])
        mesh.materials.append(bpy.data.materials["green"])
        thing = bpy.data.objects.new("meadow", mesh)
        thing.is_shadow_catcher = True
        self.put(thing)

    def hide(self, draw: Callable[[Farm], None], shade: bool) -> None:
        """Something that stands in the scene and is not drawn here: it hides what is behind it and throws its shade or none."""
        b = Farm()
        draw(b)
        rings = [ring for ring, *_ in b.faces]
        ends = np.cumsum([0, *map(len, rings)]).tolist()
        mesh = bpy.data.meshes.new("scene")
        mesh.from_pydata(
            [p for ring in rings for p in ring], [], [range(*e) for e in pairwise(ends)]
        )
        mesh.materials.append(bpy.data.materials["soil"])
        thing = bpy.data.objects.new("scene", mesh)
        thing.is_holdout, thing.visible_shadow = True, shade
        self.put(thing)

    def plant(self, sown: Sown) -> None:
        """Stands a copy of its plant at every spot."""
        n = sown.x.size
        tilt = np.minimum(np.hypot(*sown.lean.T), 1.2)
        turn = np.arctan2(sown.lean[:, 1], sown.lean[:, 0])
        turns = np.stack([np.zeros(n), tilt, turn], 1)
        self._copies(
            np.stack([sown.x, sown.y, np.zeros(n)], 1), turns, sown.size, sown.kind, sown.tone
        )

    def pile(self, heap: Heap) -> None:
        """Lays a copy of its plant at every place of a heap."""
        w = heap.way
        roll, rise = np.arctan2(w[:, 2, 1], w[:, 2, 2]), -np.arcsin(np.clip(w[:, 2, 0], -1, 1))
        turns = np.stack([roll, rise, np.arctan2(w[:, 1, 0], w[:, 0, 0])], 1)
        self._copies(heap.at, turns, heap.size, heap.kind, heap.tone)

    def _copies(
        self,
        at: np.ndarray,
        turns: np.ndarray,
        size: np.ndarray,
        kind: np.ndarray,
        tone: np.ndarray,
    ) -> None:
        spots = bpy.data.meshes.new("spots")
        spots.vertices.add(len(at))
        spots.vertices.foreach_set("co", at.astype(np.float32).ravel())
        for name, sort, part, data in (
            ("turn", "FLOAT_VECTOR", "vector", turns),
            ("size", "FLOAT", "value", size),
            ("kind", "INT", "value", kind),
            ("tone", "FLOAT", "value", tone),
        ):
            spots.attributes.new(name, sort, "POINT").data.foreach_set(part, data.ravel())
        thing = bpy.data.objects.new("sown", spots)
        thing.modifiers.new("sow", "NODES").node_group = self._sowing()
        self.put(thing)

    def _sowing(self) -> bpy.types.NodeTree:
        if "sow" in bpy.data.node_groups:
            return bpy.data.node_groups["sow"]
        tree = bpy.data.node_groups.new("sow", "GeometryNodeTree")
        for way in ("INPUT", "OUTPUT"):
            tree.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
        n, link = tree.nodes, tree.links.new
        first, last = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
        spots, copies = n.new("GeometryNodeMeshToPoints"), n.new("GeometryNodeInstanceOnPoints")
        plants = n.new("GeometryNodeCollectionInfo")
        plants.inputs["Collection"].default_value = self.plants
        plants.inputs["Separate Children"].default_value = True
        plants.inputs["Reset Children"].default_value = True
        copies.inputs["Pick Instance"].default_value = True
        link(first.outputs[0], spots.inputs["Mesh"])
        link(spots.outputs["Points"], copies.inputs["Points"])
        link(plants.outputs[0], copies.inputs["Instance"])
        for name, kind, into in (
            ("kind", "INT", "Instance Index"),
            ("turn", "FLOAT_VECTOR", "Rotation"),
            ("size", "FLOAT", "Scale"),
        ):
            read = n.new("GeometryNodeInputNamedAttribute")
            read.data_type, read.inputs["Name"].default_value = kind, name
            link(
                next(s for s in read.outputs if s.name == "Attribute" and s.enabled),
                copies.inputs[into],
            )
        link(copies.outputs[0], last.inputs[0])
        return tree

    def draw(self, origin: Vector, a: Vector, b: Vector, px: float) -> np.ndarray:
        """What the camera sees through a slanted window, its corner at `origin` and its sides a and b: so many pixels to a metre
        along both, colour and cover, the first row at `origin`."""
        back = VIEW
        right = (a - back * a.dot(back)).normalized()
        up = back.cross(right)
        corners = [origin, origin + a, origin + b, origin + a + b]
        spots = np.array([(c.dot(right), c.dot(up)) for c in corners])
        low, high = spots.min(0) - 0.05, spots.max(0) + 0.05
        fine = 1.12 * px
        wide, tall = (math.ceil(v * fine) for v in high - low)
        turned = Matrix((right, up, back)).transposed().to_4x4()
        middle = (low + high) / 2
        turned.translation = right * middle[0] + up * middle[1] + back * 60
        self.camera.matrix_world = turned
        self.camera.data.ortho_scale = max(wide, tall) / fine
        render = self.scene.render
        render.resolution_x, render.resolution_y = wide, tall
        render.filepath = f"{bpy.app.tempdir}window.exr"
        start = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"FIELD drew {wide} x {tall} in {time.time() - start:.0f} s", flush=True)
        image = bpy.data.images.load(render.filepath)
        seen = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(seen)
        bpy.data.images.remove(image)
        seen = seen.reshape(tall, wide, 4)
        seen[..., :3] /= SUNLIGHT * SUN.z + SKYLIGHT
        n, m = round(a.length * px), round(b.length * px)
        s, t = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(m) + 0.5) / m)
        spot = (
            spots[0] + s[..., None] * (spots[1] - spots[0]) + t[..., None] * (spots[2] - spots[0])
        )
        across = (spot - middle) * fine + np.array((wide, tall)) / 2 - 0.5
        return sampled(seen, across[..., 0], across[..., 1])


def sampled(picture: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """A picture read between its pixels, smoothly."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)

    def shares(t: np.ndarray) -> list[np.ndarray]:
        t = t.astype(np.float32)[..., None]
        ends = -0.5 * t + t**2 - 0.5 * t**3, -0.5 * t**2 + 0.5 * t**3
        return [ends[0], 1 - 2.5 * t**2 + 1.5 * t**3, 0.5 * t + 2 * t**2 - 1.5 * t**3, ends[1]]

    total = 0.0
    for dj, v in zip(range(-1, 3), shares(y - j), strict=True):
        row = 0.0
        for di, u in zip(range(-1, 3), shares(x - i), strict=True):
            at = np.clip(j + dj, 0, picture.shape[0] - 1), np.clip(i + di, 0, picture.shape[1] - 1)
            row = row + u * picture[at]
        total = total + v * row
    return np.maximum(total, 0)


def around(origin: Vector, a: Vector, b: Vector, by: float = 2.6) -> Area:
    """The ground whose plants may show in a window or shade what does."""
    corners = [origin, origin + a, origin + b, origin + a + b]
    feet = [p + VIEW * ((z - p.z) / VIEW.z) for p in corners for z in (0, EARS)]
    xs, ys = [p.x for p in feet], [p.y for p in feet]
    return min(xs) - by, max(xs) + by, min(ys) - by, max(ys) + by


def inside(studio: Studio, px: float, size: float = TILE) -> np.ndarray:
    """The repeating picture of the inside of a field, laid at the height of its ears, its corner at nothing."""
    window = Vector((0, 0, EARS)), Vector((size, 0, 0)), Vector((0, size, 0))
    area = around(*window)
    studio.clear()
    studio.soil(area)
    studio.plant(spread(tile(), area))
    return studio.draw(*window, px)


def floor(studio: Studio, base: Sown, earth: str, px: float, level: bool = False) -> np.ndarray:
    """The repeating picture of a piece of bare ground. In place of cover it holds the share of the ground that stands lower than
    each spot: where the ground thins out at its edges, the lowest go first, or on `level` ground crumb by crumb."""
    window = Vector(), Vector((STUBBLE, 0, 0)), Vector((0, STUBBLE, 0))
    area = around(*window, by=0.6)
    some = spread(base, area, STUBBLE)
    studio.clear()
    studio.plant(some)
    standing = studio.draw(*window, px)[..., 3]
    studio.soil(area, None, STUBBLE, earth)
    picture = studio.draw(*window, px)
    n = standing.shape[0]
    x, y = np.meshgrid((np.arange(n) + 0.5) / px, (np.arange(n) + 0.5) / px)
    high = waves(52, 0.08, 0.7, 60, period=STUBBLE)(x, y) + 2.2 * standing
    if level:
        high = waves(53, 0.035, 0.3, 160, period=STUBBLE)(x, y)
    picture[..., 3] = np.argsort(np.argsort(high, None)).reshape(high.shape) / high.size
    return picture


def standing(
    studio: Studio, plot: Plot | None, origin: Vector, a: Vector, b: Vector, px: float
) -> np.ndarray:
    """What a window shows of a field standing alone in a meadow, of which only the shade on it is drawn, or with no field of the
    edge of its stubble."""
    area = around(origin, a, b)
    studio.clear()
    studio.meadow(area)
    if plot:
        studio.soil(area, plot)
        studio.plant(rimmed(spread(tile(), area), plot))
    studio.plant(within(wild(plot) if plot else margin(), area))
    return studio.draw(origin, a, b, px)


def look(studio: Studio, plot: Plot | None, at: Vector, metres: float, px: float) -> np.ndarray:
    """A plain view of a field from the scene's camera, so many metres wide."""
    right, up = Vector((1, -1, 0)).normalized(), Vector((1, 1, 2)).normalized()
    a, b = right * metres, up * metres * 0.62
    return standing(studio, plot, at - (a + b) / 2, a, b, px)


# The pictures and the sheets they lie on


OUT, IN = 1.2, 2.5
CUT_OUT, CUT_IN = 0.35, 1.2
"""How far before the wheat the upright sheets of its rim stand and how far into the field its rim reaches: where it meets the
meadow and where it is cut."""
FAR = 0.45
"""How far past the wheat the level sheets of its far rims reach."""


def upright(out: float, deep: float) -> Vector:
    """The way up such a sheet. A metre up an upright one looks the same as a metre back on a level one, so the two meet where the
    rim ends."""
    return Vector((0, 0, EARS + deep + out))


class Strip(NamedTuple):
    """A long picture of a field's rim and the sheet it lies on: a corner, the way along it and the way across."""

    plot: Plot | None
    origin: Vector
    along: Vector
    across: Vector
    dense: bool
    """Whether it begins, across, in the wheat and ends in the meadow, or the other way round."""


def strips() -> dict[str, Strip]:
    long, deep = FIELD
    along, tall = Vector((long + 2 * OUT, 0, 0)), upright(OUT, IN)
    front, cut = Vector((-OUT, -deep - OUT, 0)), Vector((-OUT, -REAPED.deep - CUT_OUT, 0))
    down, right = Vector((0, -deep - 2 * OUT, 0)), Vector((long - IN, -IN, EARS))
    inner, past = Vector((long + FAR - IN, 0, 0)), Vector((0, IN + FAR, 0))
    edge, wide = Vector((0, -deep - 1.6, 0.035)), Vector((0, 4.4, 0))
    return {
        "front": Strip(WHOLE, front, along, tall, False),
        "cut": Strip(REAPED, cut, along, upright(CUT_OUT, CUT_IN), False),
        "left": Strip(WHOLE, Vector((-OUT, OUT, 0)), down, tall, False),
        "back": Strip(WHOLE, Vector((IN, -IN, EARS)), inner, past, True),
        "right": Strip(WHOLE, right, Vector((0, 2 * IN - deep, 0)), Vector((IN + FAR, 0, 0)), True),
        "margin": Strip(None, edge, Vector((HALF, 0, 0)), wide, False),
    }


RIM_PX, WIDE, PAD = 100.0, 4096, 8
"""Pixels a metre of the rims' picture, its width and how many pixels past a strip's edge it goes on."""


class Shelf(NamedTuple):
    """A length of a strip in the rims' picture: its pixels along the strip, the picture's lines it takes and whether it lies
    upside down, so that wheat lies beside wheat there and meadow beside meadow."""

    strip: str
    start: int
    stop: int
    top: int
    tall: int
    turned: bool


def shelves() -> list[Shelf]:
    rows, top = [], 0
    for name, strip in strips().items():
        n, tall = round(strip.along.length * RIM_PX), round(strip.across.length * RIM_PX)
        for start in range(0, n, WIDE - 2 * PAD):
            stop = min(n, start + WIDE - 2 * PAD)
            rows.append(Shelf(name, start, stop, top, tall, strip.dense == (len(rows) % 2 == 0)))
            top += tall + 2 * PAD
    return rows


def rims(studio: Studio, names: list[str] | None = None) -> np.ndarray:
    """All the strips in one picture, its first line at the top."""
    rows = shelves()
    tall = math.ceil((rows[-1].top + rows[-1].tall + 2 * PAD) / 4) * 4
    sheet = np.zeros((tall, WIDE, 4), np.float32)
    for name, strip in strips().items():
        if names and name not in names:
            continue
        along, across = strip.along.normalized() / RIM_PX, strip.across.normalized() / RIM_PX
        for row in (r for r in rows if r.strip == name):
            first, last = row.start - PAD, row.stop + PAD
            cuts = [*range(first, last, 1024), last]
            wide = across * (row.tall + 2 * PAD)
            corner = strip.origin - across * PAD
            parts = [
                standing(studio, strip.plot, corner + along * i, along * (j - i), wide, RIM_PX)
                for i, j in pairwise(cuts)
            ]
            picture = np.concatenate(parts, 1)
            lines = slice(row.top, row.top + row.tall + 2 * PAD)
            sheet[lines, : picture.shape[1]] = picture[::-1] if row.turned else picture
    return sheet


Quad = tuple[list[Vector], list[tuple[float, float]]]


def piece(strip: str, low: float, high: float) -> list[Quad]:
    """The part of a strip between two distances along it, as quads with their places in the rims' picture."""
    rows = shelves()
    tall = math.ceil((rows[-1].top + rows[-1].tall + 2 * PAD) / 4) * 4
    where, quads = strips()[strip], []
    along = where.along.normalized()
    for row in rows:
        i, j = max(row.start, low * RIM_PX), min(row.stop, high * RIM_PX)
        if row.strip != strip or j <= i:
            continue
        a, b = where.origin + along * (i / RIM_PX), where.origin + along * (j / RIM_PX)
        lines = [row.top + PAD, row.top + PAD + row.tall]
        if row.turned:
            lines.reverse()
        u, v = [(PAD + k - row.start) / WIDE for k in (i, j)], [1 - k / tall for k in lines]
        ring = [a, b, b + where.across, a + where.across]
        quads.append((ring, [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]))
    return quads


def rim(plot: Plot) -> list[Quad]:
    """The strips round a field. The far ones of a reaped field are the same as a whole one's, only shorter, and the end of its left
    one fills what the lower strip of its cut front leaves open."""
    long = plot.long + 2 * OUT
    if not plot.cut:
        return [q for side in ("front", "back", "left", "right") for q in piece(side, 0, long)]
    ends = OUT + plot.deep + CUT_OUT
    quads = piece("cut", 0, long) + piece("back", 0, long) + piece("left", 0, ends)
    low, high = upright(CUT_OUT, CUT_IN).z, upright(OUT, IN).z
    ((ring, seen),) = piece("left", ends, ends + high - low)
    up = low / high
    foot = ring[0].lerp(ring[3], up), (seen[0][0], seen[0][1] + (seen[3][1] - seen[0][1]) * up)
    quads.append(([foot[0], ring[2], ring[3]], [foot[1], seen[2], seen[3]]))
    return quads + piece("right", 0, plot.deep - IN - CUT_IN)


def hedge() -> list[Quad]:
    """The flowers and grass along the edges of the stubble: before it, and along its sides with right and back changed about, as
    the view is the same both ways."""
    (one,) = piece("margin", 0, HALF)
    (half,) = piece("margin", 1.5, STUBBLE * 2)
    deep = FIELD[1]
    quads = [([p + Vector((k * HALF, 0, 0)) for p in one[0]], one[1]) for k in range(2)]
    for x in (0, FIELD[0] - 0.4):
        quads.append(([Vector((x + p.y + deep, p.x - deep, p.z)) for p in half[0]], half[1]))
    return quads


def floor_sheet(plot: Plot, past: float = 2.0) -> list[Quad]:
    """The ground of a field, some way past its edges, where the meadow dries towards it. Its places are how far from the back the
    stubble begins, and nothing else: `patch.gdshader` works out the rest from where a spot lies."""
    low, high, first = -past, FIELD[0] + past, plot.deep if plot.cut else 99.0
    ring = [(low, -FIELD[1] - past), (high, -FIELD[1] - past), (high, past), (low, past)]
    return [([Vector((*p, 0.02)) for p in ring], [(first, 0.0)] * 4)]


class Card(NamedTuple):
    """Something made of sheaves and the upright sheet its picture lies on: a corner of that, the way along it and the way up,
    and what else in the scene stands there, if anything."""

    heap: Callable[[], Heap]
    origin: Vector
    along: Vector
    up: Vector
    before: Callable[[Farm], None] | None = None
    shades: bool = True
    """Whether its shade on the ground is in its picture."""


STOOKS = 6
"""How many different stooks there are."""


def cards() -> dict[str, Card]:
    near, aside = Vector((-1, -1, 0)).normalized(), Vector((1, -1, 0)).normalized()
    corner, wide, tall = near * 0.94 - aside * 0.95, aside * 2.9, Vector((0, 0, 2.62))
    stooks = {f"stook{k}": Card(partial(stook, k), corner, wide, tall) for k in range(STOOKS)}
    corner = Vector((*WAGON_AT[:2], 1.65)) + near * 2.4 - aside * 2.5
    ahead = Vector((-7.6, -3.3, 0)), Vector((13.4, 0, 0)), Vector((0, 0, 4.4))
    arms = Vector((*BEARER[:2], 1.05)) + near * 1.2 - aside * 0.9
    return {
        **stooks,
        "load": Card(load, corner, aside * 5, Vector((0, 0, 4.3)), drawn_wagon, False),
        "held": Card(held, arms, aside * 2, Vector((0, 0, 2.0)), bearer, False),
        "harvest": Card(harvest, *ahead, reaping),
    }


Place = tuple[int, int, int, int]


def places() -> tuple[dict[str, Place], int, int]:
    """Where each card's picture lies in the one picture of them all, its left and top, how wide and how tall it is, and how wide
    and tall that is: the stooks in one row and the rest in the next."""
    left, top, tallest, wide, spots = 0, 0, 0, 0, {}
    for name, card in cards().items():
        if name == "load":
            left, top = 0, tallest
        n, m = round(card.along.length * RIM_PX), round(card.up.length * RIM_PX)
        spots[name] = left + PAD, top + PAD, n, m
        left, tallest = left + n + 2 * PAD, max(tallest, top + m + 2 * PAD)
        wide = max(wide, left)
    return spots, math.ceil(wide / 4) * 4, math.ceil(tallest / 4) * 4


def sheaves(studio: Studio) -> np.ndarray:
    """All the cards in one picture, its first line at the top."""
    spots, wide, tall = places()
    sheet = np.zeros((tall, wide, 4), np.float32)
    for name, card in cards().items():
        u, v = card.along.normalized() / RIM_PX, card.up.normalized() / RIM_PX
        left, top, n, m = spots[name]
        window = card.origin - (u + v) * PAD, u * (n + 2 * PAD), v * (m + 2 * PAD)
        studio.clear()
        if card.shades:
            studio.meadow(around(*window))
        if card.before:
            studio.hide(card.before, not card.shades)
        studio.pile(card.heap())
        seen = studio.draw(*window, RIM_PX)[::-1]
        rim = np.concatenate([seen[0], seen[-1], seen[:, 0], seen[:, -1]])[:, 3]
        if rim.max() > 0.25:
            print(f"FIELD {name} reaches past its sheet", flush=True)
        sheet[top - PAD : top + m + PAD, left - PAD : left + n + PAD] = seen
    return sheet


def standees() -> dict[str, list[Quad]]:
    """The sheet of every card with its place in their picture."""
    spots, wide, tall = places()
    parts = {}
    for name, card in cards().items():
        left, top, n, m = spots[name]
        a, b, c = card.origin, card.along, card.up
        u, v = (left / wide, (left + n) / wide), (1 - (top + m) / tall, 1 - top / tall)
        ring = [a, a + b, a + b + c, a + c]
        parts[name] = [(ring, [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])])]
    return parts


def sheets(name: str, parts: dict[str, list[Quad]], out: Path) -> None:
    """Writes sheets as one model, a mesh for each part."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for part, quads in parts.items():
        mesh = bpy.data.meshes.new(part)
        points = [p for ring, _ in quads for p in ring]
        ends = np.cumsum([0, *(len(ring) for ring, _ in quads)]).tolist()
        mesh.from_pydata(points, [], [tuple(range(*e)) for e in pairwise(ends)])
        places = mesh.uv_layers.new(name="UVMap").data
        for k, place in enumerate(place for _, four in quads for place in four):
            places[k].uv = place
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(part, mesh))
    bpy.ops.export_scene.gltf(
        filepath=str(out / f"{name}.glb"), export_format="GLB", export_yup=True
    )


def field(plot: Plot) -> dict[str, list[Quad]]:
    """The sheets of a field: its inside, reaching a little under its rim, its rim and what is reaped of it."""
    front = CUT_IN if plot.cut else IN
    x, y = (IN - 0.3, plot.long - IN + 0.3), (front - 0.3 - plot.deep, 0.3 - IN)
    ring = [Vector((*p, EARS)) for p in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))]
    parts = {"top": [(ring, [(p.x / TILE, p.y / TILE) for p in ring])], "rim": rim(plot)}
    parts["ground"] = floor_sheet(plot)
    if plot.cut:
        parts["rim"] += hedge()
    return parts


WHITEST = 1.3
"""How much of the light a picture's lightest point gives back."""


def save(picture: np.ndarray, path: Path) -> None:
    """Writes a picture whose first line lies at the top, its colours already as faint as its cover."""
    colour = np.clip(picture[..., :3] / WHITEST, 0, 1)
    colour = np.where(colour <= 0.0031308, colour * 12.92, 1.055 * colour ** (1 / 2.4) - 0.055)
    whole = np.concatenate([colour, np.clip(picture[..., 3:], 0, 1)], 2)[::-1].astype(np.float32)
    tall, wide = whole.shape[:2]
    image = bpy.data.images.new(path.stem, wide, tall, alpha=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(whole.ravel())
    image.filepath_raw, image.file_format = str(path), "WEBP"
    image.save(quality=90)
    bpy.data.images.remove(image)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    flags = dict(a[2:].split("=") for a in argv if a.startswith("--"))
    folder, *names = [a for a in argv if not a.startswith("--")]
    out, share = Path(folder), float(flags.get("share", 1))
    pictures = {
        "wheat_top": lambda studio: inside(studio, share * 2048 / TILE)[::-1],
        "wheat_rim": rims,
        "sheaves": sheaves,
        "stubble": lambda studio: floor(studio, mown(), "chaff", share * 1024 / STUBBLE)[::-1],
        "earth": lambda s: floor(s, trodden(), "yard", share * 1024 / STUBBLE, True)[::-1],
    }
    for name in names or [*pictures, "sheets"]:
        if name == "sheets":
            sheets("field_wheat", field(WHOLE), out)
            sheets("field_wheat_cut", field(REAPED), out)
            sheets("sheaves", standees(), out)
            continue
        picture = pictures[name](Studio(int(flags.get("spp", 48))))
        np.save(out / f"{name}.npy", picture)
        save(picture, out / f"{name}.webp")
        light = np.percentile(picture[..., :3], 99.5)
        print(
            f"FIELD {name} {picture.shape[1]} x {picture.shape[0]}, lightest {light:.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
