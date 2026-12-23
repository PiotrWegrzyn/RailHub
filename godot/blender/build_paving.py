"""What the streets, squares, walks and lawns of the Godot trial's towns are laid with, as pictures that repeat.

Every stone is modelled, worn round at its edges, set a little askew and in a shade of its own, and the ground is drawn once from
where the scene is seen and in its light. The setts of a street lie in courses across it, so there is a picture for streets either
way.

    blender -b --factory-startup --python-exit-code 1 --python godot/blender/build_paving.py -- OUT [names…] [--spp=48]
    blender -b --factory-startup --python-exit-code 1 --python godot/blender/build_paving.py -- OUT sheet

The second gathers them into one tall picture, `paving.webp`, which the scene takes for a pile of as many. The alpha of each tells
its stones apart: the higher a stone's, the sooner it goes missing where the paving ends.
"""

from __future__ import annotations

import math
import sys
from collections.abc import Callable
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))

import wheat_field
from build_trees import framed
from wheat_field import Heap, Plant, Studio, around, linear, lump, pile, save, waves

RGB = tuple[int, int, int]

STUFFS: dict[str, tuple[RGB, RGB]] = {
    "granite": ((112, 110, 106), (168, 163, 154)),
    "flag": ((150, 141, 124), (196, 186, 164)),
    "pebble": ((166, 146, 112), (216, 200, 166)),
    "blade": ((84, 114, 40), (140, 166, 70)),
    "joint": ((92, 82, 64), (92, 82, 64)),
    "sand": ((186, 166, 128), (186, 166, 128)),
    "turf": ((66, 84, 34), (66, 84, 34)),
    "dirt": ((146, 118, 84), (146, 118, 84)),
    "clod": ((112, 87, 59), (172, 143, 106)),
    "grit": ((112, 106, 96), (178, 168, 150)),
    "tar": ((104, 103, 101), (104, 103, 101)),
    "chip": ((92, 92, 92), (150, 147, 141)),
}
"""Each stuff's darkest and lightest shade."""


def shaded(name: str) -> bpy.types.Material:
    """Matt stuff, every stone or blade of a shade between two."""
    dark, light = STUFFS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    look = n["Principled BSDF"]
    look.inputs["Roughness"].default_value = 0.8 if name in ("granite", "flag") else 1.0
    look.inputs["Specular IOR Level"].default_value = 0.25 if name in ("granite", "flag") else 0.0
    own, ramp = n.new("ShaderNodeAttribute"), n.new("ShaderNodeValToRGB")
    own.attribute_type, own.attribute_name = "INSTANCER", "tone"
    low, high = ramp.color_ramp.elements
    low.color, high.color = (*linear(dark), 1), (*linear(light), 1)
    if name == "granite":
        warm = ramp.color_ramp.elements.new(0.93)
        warm.color = (*linear((160, 155, 146)), 1)
        high.color = (*linear((152, 130, 112)), 1)
    link(own.outputs["Fac"], ramp.inputs[0])
    if name in ("granite", "flag"):
        spot, grain = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeTexNoise")
        mix = n.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.35
        grain.inputs["Scale"].default_value = 34 if name == "granite" else 9
        grain.inputs["Detail"].default_value = 6
        link(spot.outputs["Position"], grain.inputs["Vector"])
        link(ramp.outputs[0], mix.inputs[6])
        link(grain.outputs[0], mix.inputs[7])
        bright = n.new("ShaderNodeBrightContrast")
        bright.inputs["Bright"].default_value = 0.06
        link(mix.outputs[2], bright.inputs[0])
        link(bright.outputs[0], look.inputs["Base Color"])
    else:
        link(ramp.outputs[0], look.inputs["Base Color"])
    if name in ("joint", "sand", "turf", "dirt", "tar"):
        own.attribute_type = "GEOMETRY"
        link(own.outputs["Fac"], ramp.inputs[0])
        spot, grain = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeHueSaturation")
        grain.inputs["Color"].default_value = (*linear(light), 1)
        link(own.outputs["Fac"], grain.inputs["Value"])
        link(grain.outputs[0], look.inputs["Base Color"])
    return m


def block(
    seed: int,
    stuff: str,
    long: float,
    wide: float,
    high: float,
    round_: float,
    bow: float,
    askew: float = 0.05,
) -> Plant:
    """A stone about the origin, its top at `high`, worn round along its edges by `round_` and bowed up in the middle."""
    p = Plant(seed)
    n = 7
    ts = np.array((0, 0.09, 0.26, 0.5, 0.74, 0.91, 1))
    points, faces = [], []
    skew = p.rng.uniform(-askew, askew, 4)
    for v in ts:
        for u in ts:
            x, y = (u - 0.5) * long, (v - 0.5) * wide
            x += skew[0] * wide * (v - 0.5) + skew[2] * long * (u - 0.5)
            y += skew[1] * long * (u - 0.5) + skew[3] * wide * (v - 0.5)
            edge = min(min(u, 1 - u) * long, min(v, 1 - v) * wide)
            fall = max(0.0, 1 - edge / round_)
            z = (
                high
                - round_ * (1 - math.sqrt(max(0.0, 1 - fall * fall)))
                - bow * ((2 * u - 1) ** 2 + (2 * v - 1) ** 2) / 2
            )
            points.append((x, y, z + p.rng.normal(0, 0.03 * round_)))
    faces += [
        (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
        for j in range(n - 1)
        for i in range(n - 1)
    ]
    rim = [
        *range(n),
        *range(2 * n - 1, n * n, n),
        *range(n * n - 2, n * n - n - 1, -1),
        *range(n * n - 2 * n, 0, -n),
    ]
    first = len(points)
    points += [(*points[k][:2], 0.0) for k in rim]
    faces += [
        (rim[(k + 1) % len(rim)], rim[k], first + k, first + (k + 1) % len(rim))
        for k in range(len(rim))
    ]
    p.add(points, faces, stuff)
    return p


def pebble(seed: int) -> Plant:
    p = Plant(seed)
    r = np.array((0.016, 0.012, 0.009)) * p.rng.uniform(0.8, 1.2, 3)
    rows, around_ = 3, 6
    points = [(0, 0, r[2] * 1.6)]
    for i in (1, 2):
        a = math.pi * i / rows
        points += [
            (
                r[0] * math.sin(a) * math.cos(b),
                r[1] * math.sin(a) * math.sin(b),
                r[2] * (0.6 + math.cos(a)),
            )
            for b in np.arange(around_) * math.tau / around_
        ]
    faces = [(0, 1 + k, 1 + (k + 1) % around_) for k in range(around_)]
    faces += [(1 + k, 7 + k, 7 + (k + 1) % around_, 1 + (k + 1) % around_) for k in range(around_)]
    p.add(points, faces, "pebble")
    return p


def turf(seed: int) -> Plant:
    """A hand of mown grass."""
    p = Plant(seed)
    for _ in range(34):
        foot = np.append(p.rng.normal(0, 0.055, 2), 0)
        p.blade(
            foot, p.rng.uniform(0.03, 0.055), 0.0028, math.radians(p.rng.uniform(55, 90)), "blade"
        )
    return p


def wisp(seed: int) -> Plant:
    """A few blades of grass that wheels and feet left."""
    p = Plant(seed)
    for _ in range(9):
        foot = np.append(p.rng.normal(0, 0.03, 2), 0)
        p.blade(
            foot, p.rng.uniform(0.03, 0.08), 0.0032, math.radians(p.rng.uniform(25, 80)), "blade"
        )
    return p


SHAPES: dict[str, tuple[int, Callable[[int], Plant]]] = {
    "sett": (10, lambda seed: block(seed, "granite", 0.2, 0.128, 0.05, 0.026, 0.006)),
    "cube": (10, lambda seed: block(seed, "granite", 0.1, 0.1, 0.05, 0.022, 0.005)),
    "slab": (8, lambda seed: block(seed, "flag", 0.888, 0.588, 0.05, 0.014, 0.001, 0.004)),
    "pebble": (8, pebble),
    "turf": (8, turf),
    "wisp": (6, wisp),
    "clod": (6, lambda seed: lump(seed, "clod")),
    "grit": (5, lambda seed: lump(seed, "grit")),
    "chip": (5, lambda seed: lump(seed, "chip")),
}


class Yard(Studio):
    """The wheat's studio with stones and grass."""

    def __init__(self, spp: int) -> None:
        wheat_field.STUFFS.clear()
        wheat_field.STUFFS.update(dict.fromkeys(STUFFS))
        wheat_field.SHAPES.clear()
        wheat_field.SHAPES.update(SHAPES)
        wheat_field.stuff = shaded
        super().__init__(spp)


def level(
    rng: np.random.Generator,
    x: np.ndarray,
    y: np.ndarray,
    turn: np.ndarray,
    kind: str,
    tilt: float,
    sink: float,
) -> Heap:
    """Stones lying at some spots, turned, a little askew and some sunk a little."""
    n = x.size
    up = np.stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), np.ones(n)], 1)
    ways = np.stack([np.cos(turn), np.sin(turn), np.zeros(n)], 1)
    at = np.stack([x, y, -np.abs(rng.normal(0, sink, n))], 1)
    tone = np.clip(rng.normal(0.5, 0.24, n), 0, 1)
    return Heap(
        at,
        framed(ways - (ways * up).sum(1, keepdims=True) * up, up),
        rng.uniform(0.97, 1.03, n),
        wheat_field.kinds(rng, kind, n),
        tone,
    )


def courses(
    period: tuple[float, float],
    stone: tuple[float, float],
    kind: str,
    tilt: float,
    sink: float,
    broken: float = 0.0,
) -> Heap:
    """Stones in courses along x, each course shifted against the last, over one length of the pattern."""
    rng = np.random.default_rng(7)
    rows, each = round(period[1] / stone[1]), round(period[0] / stone[0])
    x, y = [], []
    for row in range(rows):
        shift = (0.5 if row % 2 else 0.0) + (rng.uniform(-0.18, 0.18) if broken else 0.0)
        x.append(((np.arange(each) + shift) * stone[0] + rng.normal(0, broken, each)) % period[0])
        y.append(np.full(each, (row + 0.5) * stone[1]) + rng.normal(0, 0.4 * broken, each))
    x, y = np.concatenate(x), np.concatenate(y)
    return level(rng, x, y, rng.normal(0, 2.5 * broken, x.size), kind, tilt, sink)


def turned(heap: Heap) -> Heap:
    """A quarter round, for streets the other way."""
    swap = np.array(((0, -1, 0), (1, 0, 0), (0, 0, 1.0)))
    return heap._replace(at=heap.at @ swap.T, way=swap @ heap.way)


def arcs(size: float) -> Heap:
    """Small setts laid in arches, each springing from the crown of the two before it, as on a square."""
    rng = np.random.default_rng(9)
    wide = size / 6
    r, step = wide / math.sqrt(2) * 1.02, 0.104
    rise = size / round(size / step)
    x, y, turn = [], [], []
    for k in range(6):
        for j in range(round(size / rise)):
            angles = np.arange(-math.pi / 4, math.pi / 4 - 1e-6, step / r) + 0.5 * step / r
            x.append(((k + 0.5) * wide + r * np.sin(angles)) % size)
            y.append((j * rise + r * np.cos(angles) * 1.0 + (0.5 * rise if k % 2 else 0)) % size)
            turn.append(-angles)
    x, y, turn = map(np.concatenate, (x, y, turn))
    return level(rng, x, y, turn, "cube", 0.05, 0.004)


def scattered(size: float, kind: str, each: float, sink: float) -> Heap:
    rng = np.random.default_rng(11)
    n = round(each * size * size)
    heap = level(rng, *rng.uniform(0, size, (2, n)), rng.uniform(0, math.tau, n), kind, 0.25, sink)
    lush = waves(12, 0.4, 2.4, 30, period=size)(heap.at[:, 0], heap.at[:, 1])
    return heap._replace(size=rng.uniform(0.7, 1.35, n), tone=np.clip(heap.tone + 0.1 * lush, 0, 1))


def strewn(size: float, *parts: tuple[str, float, float, float]) -> Heap:
    """Small stuff of several kinds, so many of each on a square metre and any size between two."""
    rng = np.random.default_rng(13)
    heaps = []
    for kind, each, small, great in parts:
        n = round(each * size * size)
        heap = level(
            rng, *rng.uniform(0, size, (2, n)), rng.uniform(0, math.tau, n), kind, 0.15, 0.001
        )
        heaps.append(heap._replace(size=small + (great - small) * rng.uniform(0, 1, n) ** 2))
    return pile(heaps)


def repeated(heap: Heap, size: float, by: float = 0.9) -> Heap:
    """The pattern laid on past its edges, so that what stands there throws its shade in."""
    parts = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            at = heap.at + (i * size, j * size, 0)
            near = (at[:, :2] > -by).all(1) & (at[:, :2] < size + by).all(1)
            parts.append(Heap(*(part[near] for part in heap._replace(at=at))))
    return pile(parts)


PAVINGS: dict[str, tuple[float, Callable[[float], Heap], str, float]] = {
    "setts_y": (
        8.4,
        lambda size: courses((size, size), (0.21, 0.14), "sett", 0.035, 0.004, 0.006),
        "joint",
        0.028,
    ),
    "setts_x": (
        8.4,
        lambda size: turned(courses((size, size), (0.21, 0.14), "sett", 0.035, 0.004, 0.006)),
        "joint",
        0.028,
    ),
    "arches": (8.4, arcs, "joint", 0.03),
    "flags": (
        7.2,
        lambda size: courses((size, size), (0.9, 0.6), "slab", 0.004, 0.0012),
        "joint",
        0.04,
    ),
    "gravel": (6.0, lambda size: scattered(size, "pebble", 2600, 0.004), "sand", 0.0),
    "lawn": (8.4, lambda size: scattered(size, "turf", 330, 0.004), "turf", 0.0),
    "dirt": (
        8.4,
        lambda size: strewn(
            size, ("clod", 330, 0.05, 0.26), ("grit", 46, 0.06, 0.34), ("wisp", 5, 0.5, 1.1)
        ),
        "dirt",
        0.0,
    ),
    "asphalt": (6.0, lambda size: strewn(size, ("chip", 2600, 0.05, 0.13)), "tar", 0.002),
}
"""How far each repeats, what is laid, on what and how high that comes between it."""
PIXELS = 1024


BUMPS = {
    "dirt": ((0.3, 2.6, 0.075), (0.09, 0.3, 0.05)),
    "asphalt": ((0.7, 3.0, 0.035), (0.08, 0.2, 0.012)),
}
"""How a bare ground goes lighter and darker: from how small to how great a patch and by how much."""


def bed(studio: Yard, name: str, size: float, stuff: str) -> None:
    """Bare ground under a repeating piece of paving and round it, in fine steps, uneven underfoot as well as in its colour."""
    step = size / round(size / 0.028)
    n = round((size + 1.0) / step) + 1
    x, y = (g.ravel() * step - 0.5 for g in np.meshgrid(np.arange(n), np.arange(n)))
    parts = [
        by * waves(60 + k, low, high, 60, period=size)(x, y)
        for k, (low, high, by) in enumerate(BUMPS[name])
    ]
    first = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
    mesh = bpy.data.meshes.new("bed")
    mesh.vertices.add(n * n)
    mesh.vertices.foreach_set("co", np.stack([x, y, 0.11 * parts[1]], 1).astype(np.float32).ravel())
    mesh.loops.add(4 * first.size)
    mesh.loops.foreach_set(
        "vertex_index", np.stack([first, first + 1, first + n + 1, first + n], 1).ravel()
    )
    mesh.polygons.add(first.size)
    mesh.polygons.foreach_set("loop_start", np.arange(0, 4 * first.size, 4))
    mesh.update()
    mesh.materials.append(bpy.data.materials[stuff])
    mesh.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", 1 + sum(parts))
    studio.put(bpy.data.objects.new("bed", mesh))


def ranks(heap: Heap, size: float, stone: tuple[float, float] | None) -> np.ndarray:
    """How soon each stone goes missing at a ragged edge, from nothing to one, its rim a little before its middle."""
    rng = np.random.default_rng(3)
    if stone is None:
        spots = np.stack(np.meshgrid(*[(np.arange(PIXELS) + 0.5) / PIXELS * size] * 2), -1)
        coarse = waves(5, 0.12, 0.9, 40, period=size)(spots[..., 0], spots[..., 1])
        return np.clip(0.5 + 0.3 * coarse, 0, 1)
    out = np.full((PIXELS, PIXELS), 0.9)
    each, reach = PIXELS / size, math.hypot(*stone) / 2
    for at, way, rank in zip(heap.at, heap.way, rng.uniform(0, 0.7, len(heap.at)), strict=True):
        i0, i1 = (math.floor((at[0] + s * reach) * each) for s in (-1, 1))
        j0, j1 = (math.floor((at[1] + s * reach) * each) for s in (-1, 1))
        i, j = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
        x, y = (i + 0.5) / each - at[0], (j + 0.5) / each - at[1]
        u, v = (
            abs(x * way[0, 0] + y * way[1, 0]) / stone[0],
            abs(x * way[0, 1] + y * way[1, 1]) / stone[1],
        )
        far = np.maximum(u, v) * 2
        on = far < 1.04
        out[j[on] % PIXELS, i[on] % PIXELS] = rank + 0.3 * far[on] ** 3
    return out


STONES = {
    "setts_y": (0.21, 0.14),
    "setts_x": (0.21, 0.14),
    "arches": (0.105, 0.105),
    "flags": (0.9, 0.6),
}


def paved(studio: Yard, name: str) -> np.ndarray:
    """A repeating piece of paving, its corner at nothing."""
    size, laid, under, high = PAVINGS[name]
    window = Vector((0, 0, 0.045)), Vector((size, 0, 0)), Vector((0, size, 0))
    studio.clear()
    if name in BUMPS:
        bed(studio, name, size, under)
    else:
        studio.soil(around(*window, by=0.5), None, size, under)
        studio.props[-1].location.z = high
    heap = laid(size)
    studio.pile(repeated(heap, size))
    picture = studio.draw(*window, PIXELS / size)
    picture[..., 3] = ranks(heap, size, STONES.get(name))
    return picture[::-1]


def gathered(out: Path) -> None:
    """All pavings under one another in one picture, the first on top."""
    save(np.concatenate([np.load(out / f"{name}.npy") for name in PAVINGS]), out / "paving.webp")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :]
    flags = dict(a[2:].split("=") for a in argv if a.startswith("--"))
    folder, *names = [a for a in argv if not a.startswith("--")]
    out = Path(folder)
    if names == ["sheet"]:
        gathered(out)
        return
    studio = Yard(int(flags.get("spp", 48)))
    for name in names or PAVINGS:
        picture = paved(studio, name)
        np.save(out / f"{name}.npy", picture.astype(np.float32))
        mean = picture[..., :3].mean((0, 1))
        print(
            f"PAVED {name} {picture.shape[1]} x {picture.shape[0]}, mean {mean.round(3)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
