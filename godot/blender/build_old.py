"""Makes models of what `old_art.py` took the Python game's drawings of buildings apart into.

    blender -b --factory-startup --python godot/blender/build_old.py -- FACES_DIR OUT_DIR NAME ...

A model has up to three meshes: `body`, what shows at every zoom and casts shade, and `fine`, what is drawn only up close, as
those of `building_kit`, and `ground`, what its yard is laid with. Roofs, brick and the ground of yards are covered with the textures of `build_textures.py`, which all models
share, and the rest is painted by the mesh's corners. Every paint is changed for the one that looks, in the new game's light,
as the old one did in the picture (`old_paints.json`), and corners that see less of the sky are darker, as in
`building_kit`.
"""

from __future__ import annotations

import json
import math
import random
import struct
import sys
import time
from itertools import pairwise
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = Path(__file__).resolve().parent
TEXTURES = "../textures/{}.png"

# How many metres each picture covers across and up before it comes again (`build_textures.py`), and how light it is.
COVERS = {
    "brick": (4.0, 4.0, 0.93),
    "tiles": (4.2, 4.2, 0.82),
    "pantiles": (4.32, 4.2, 0.80),
    "slates": (4.2, 4.2, 0.82),
    "seams": (4.2, 4.2, 0.88),
    "shingles": (4.2, 4.2, 0.80),
    "boards": (4.0, 4.0, 0.84),
    "clapboard": (4.0, 4.0, 0.84),
    "planks": (4.0, 4.0, 0.84),
    "ashlar": (4.0, 4.0, 0.88),
    "rubble": (4.0, 4.0, 0.78),
    "ribbed": (3.2, 3.2, 0.86),
    "concrete": (8.0, 8.0, 0.90),
    "setts": (6.0, 6.0, 0.77),
    "flags": (6.0, 6.0, 0.82),
    "asphalt": (8.0, 8.0, 0.80),
    "gravel": (6.0, 6.0, 0.75),
    "earth": (8.0, 8.0, 0.80),
    "cinders": (6.0, 6.0, 0.72),
    "leaves": (4.0, 4.0, 0.74),
    "coal": (4.0, 4.0, 0.72),
}
ROUGH = {
    "matte": (0.95, 0.0),
    "paint": (0.5, 0.0),
    "metal": (0.35, 0.8),
    "glass": (0.08, 0.0),
    "mirror": (0.06, 0.95),
    "pane": (0.05, 0.0),
}
SEE_THROUGH = {"pane": 0.22}
GLOW = 1.25
"""How many times brighter than its paint what glows of itself is: molten metal, a fire, a lamp."""
HOT = ((38, 8, 4), (118, 26, 12), (186, 58, 30), (240, 122, 34), (255, 206, 92), (255, 246, 214))
BLUE = (
    (6, 14, 44),
    (16, 50, 130),
    (44, 108, 226),
    (92, 160, 250),
    (164, 212, 255),
    (238, 248, 255),
)
"""The colours of fire and of burning gas from dim to bright, as they lie along `glow.png`, one above the other."""
FADING = "_fading"
"""After the name of what covers loose ground where the grass shows through it: at its rim, and all over where it is only trodden."""
ROOFS = {
    "plain": "tiles",
    "pantile": "pantiles",
    "slate": "slates",
    "heather": "slates",
    "seam": "seams",
}
# What each surface of a yard is covered with, and its colour.
SURFACES = {
    "earth": ("earth", (148, 122, 86)),
    "gravel": ("gravel", (156, 148, 132)),
    "setts": ("setts", (132, 128, 120)),
    "flagstones": ("flags", (180, 172, 154)),
    "asphalt": ("asphalt", (92, 92, 94)),
    "concrete": ("concrete", (178, 174, 164)),
    "sand": ("earth", (206, 184, 138)),
    "cinders": ("cinders", (74, 70, 68)),
    "mud": ("earth", (112, 88, 62)),
}


def normal(at: list[Vector]) -> Vector:
    """The way a flat outline faces, however it bends (Newell)."""
    n = Vector((0.0, 0.0, 0.0))
    for p, q in zip(at, at[1:] + at[:1], strict=True):
        n.x += (p.y - q.y) * (p.z + q.z)
        n.y += (p.z - q.z) * (p.x + q.x)
        n.z += (p.x - q.x) * (p.y + q.y)
    return n.normalized()


_table = json.loads((HERE / "old_paints.json").read_text())


def painted(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """The paint that looks in the new light like a colour of the old picture."""
    steps, n = _table["steps"], len(_table["steps"])
    low, part = [], []
    for c in rgb:
        c = min(254.99, max(0.0, c))
        k = next(i for i in range(n - 1) if c < steps[i + 1])
        low.append(k)
        part.append((c - steps[k]) / (steps[k + 1] - steps[k]))
    found = [0.0, 0.0, 0.0]
    for corner in range(8):
        share, at = 1.0, []
        for i in range(3):
            up = corner >> i & 1
            share *= part[i] if up else 1 - part[i]
            at.append(low[i] + up)
        paint = _table["paints"][(at[0] * n + at[1]) * n + at[2]]
        for i in range(3):
            found[i] += share * paint[i]
    return tuple(found)


_paints: dict[tuple, tuple[float, float, float]] = {}


def paint_of(rgb: tuple, finish: str) -> tuple[float, float, float]:
    key = (*rgb, finish)
    if key not in _paints:
        light = (
            COVERS[finish.removesuffix(FADING)][2] if finish.removesuffix(FADING) in COVERS else 1.0
        )
        _paints[key] = tuple(linear(min(255.0, c / light)) for c in painted(rgb))
    return _paints[key]


def linear(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


class Face:
    __slots__ = ("at", "bare", "fine", "finish", "ground", "rgb", "shades", "soft", "uv", "whole")

    def __init__(
        self, at, rgb, finish="matte", fine=False, soft=False, uv=None, shades=True
    ) -> None:
        self.at = [Vector(p) for p in at]
        self.rgb, self.finish, self.fine, self.soft = tuple(rgb), finish, fine, soft
        self.uv = uv
        self.shades = shades
        """Whether it keeps the sky off what stands round it."""
        self.ground = False
        self.bare = [1.0] * len(self.at)
        """How much of the grass it hides at each corner."""
        self.whole = False
        """Whether it belongs to a yard that fills its cell and keeps to it, wherever its works stands."""


def by_place(at: list[Vector], finish: str) -> list[tuple[float, float]]:
    """How a picture lies over a face by where that stands: level from the ground up on a wall, along whichever way it runs."""
    wide, high, _ = COVERS[finish.removesuffix(FADING)]
    out = normal(at)
    flat = abs(out.z) > 0.7
    along = Vector((1, 0, 0)) if flat else Vector((-out.y, out.x, 0.0)).normalized()
    up = Vector((0, 1, 0)) if flat else Vector((0, 0, 1))
    return [(p.dot(along) / wide, p.dot(up) / high) for p in at]


def on_roof(at: list[Vector], finish: str) -> list[tuple[float, float]]:
    """How a picture lies over a slope: its courses level, from the eave up."""
    wide, high, _ = COVERS[finish]
    out = normal(at)
    along = Vector((0, 0, 1)).cross(out)
    along = along.normalized() if along.length > 1e-4 else Vector((1, 0, 0))
    up = out.cross(along)
    foot = min(at, key=lambda p: p.dot(up))
    return [((p - foot).dot(along) / wide, (p - foot).dot(up) / high) for p in at]


def shaded(rgb: tuple, k: float) -> tuple:
    return tuple(min(255.0, c * k) for c in rgb)


def in_glow(rgb: tuple) -> tuple[float, float]:
    """Where in `glow.png` a colour that glows of itself lies."""
    best = None
    for row, ramp in enumerate((HOT, BLUE)):
        for k, (a, b) in enumerate(pairwise(ramp)):
            way = [q - p for p, q in zip(a, b, strict=True)]
            t = sum((c - p) * w for c, p, w in zip(rgb, a, way, strict=True)) / sum(
                w * w for w in way
            )
            t = min(1.0, max(0.0, t))
            off = sum((c - p - w * t) ** 2 for c, p, w in zip(rgb, a, way, strict=True))
            if best is None or off < best[0]:
                best = off, (k + t) / (len(ramp) - 1), 0.75 - 0.5 * row
    return best[1] * 0.99 + 0.005, best[2]


OVER_GROUND = 0.06
"""How high everything stands, so that a yard lies over the paving of a town and what lies in the yard over that."""


def fills_cell(at: list[Vector]) -> bool:
    """Whether a yard reaches out to all six sides of its cell, which it then keeps to, wherever its works stands."""
    ways = [
        Vector((math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k)), 0))
        for k in range(6)
    ]
    return min(max(p.dot(way) for p in at) for way in ways) > 24.0


def faces_of(old: dict) -> list[Face]:
    found = _faces_of(old)
    x, y = old.get("shift", (0.0, 0.0))
    move, still = Vector((x, y, 0.0)), Vector((0.0, 0.0, 0.0))
    for face in found:
        by = still if face.whole else move
        up = Vector((0.0, 0.0, 0.0 if face.ground else OVER_GROUND))
        face.at = [p + by + up for p in face.at]
        if face.uv and face.ground:
            face.uv = by_place(face.at, face.finish)
    return found


def _faces_of(old: dict) -> list[Face]:
    found = []
    for f in old["faces"]:
        finish = f["finish"]
        face = Face(f["at"], f["rgb"], finish, f["fine"], f["soft"], f["uv"])
        if finish in COVERS and face.uv is None:
            face.uv = (on_roof if finish in ROOFS.values() else by_place)(face.at, finish)
        if finish == "glow":
            face.uv = [in_glow(face.rgb)] * len(face.at)
        size = max((p - face.at[0]).length for p in face.at)
        face.shades = size > 0.5 and not f["fine"]
        found.append(face)
    for laid in old["laid"]:
        found += roof(laid) if laid["op"] == "tiles" else caps(laid)
    for number, ground in enumerate(old["ground"]):
        found += yard(ground, number)
    return found


def roof(laid: dict) -> list[Face]:
    finish = ROOFS.get(laid["cover"], "slates")
    at = [Vector(p) for p in laid["at"]]
    keep = [p for p, q in zip(at, at[1:] + at[:1], strict=True) if (p - q).length > 1e-3]
    if len(keep) < 3:
        return []
    out = normal(keep)
    if out.z < 0:
        keep.reverse()
        out = -out
    return [Face(keep, laid["rgb"], finish, uv=on_roof(keep, finish))]


def caps(laid: dict) -> list[Face]:
    """Half-round tiles along a ridge or down a hip."""
    a, b = Vector(laid["a"]), Vector(laid["b"])
    along = b - a
    if along.length < 0.05:
        return []
    along.normalize()
    side = along.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(along)
    turns = [math.pi * k / 5 for k in range(6)]
    arc = [side * 0.17 * math.cos(t) + up * (0.15 * math.sin(t) + 0.01) for t in turns]
    found = []
    for p, q in pairwise(arc):
        quad = [a + p, b + p, b + q, a + q]
        if normal(quad).dot(p + q) < 0:
            quad.reverse()
        found.append(Face(quad, shaded(laid["rgb"], 0.96), soft=True))
    for end, way in ((a, -along), (b, along)):
        rim = [end + p for p in arc]
        if normal(rim).dot(way) < 0:
            rim.reverse()
        found.append(Face(rim, shaded(laid["rgb"], 0.7)))
    return found


def yard(ground: dict, number: int) -> list[Face]:
    """The ground of a yard, which goes into a mesh of its own. What is loose, or laid without a kerb, runs out into the grass."""
    finish, colour = SURFACES.get(ground["surface"], SURFACES["earth"])
    finish, colour = ground.get("finish", finish), ground.get("rgb", colour)
    at = [Vector(p) for p in ground["at"]]
    if normal(at).z < 0:
        at.reverse()
    high = 0.042 + 0.0012 * min(number, 14)
    whole = fills_cell(at)
    found = []

    def lay(points: list[Vector], bare: list[float]) -> None:
        for piece in uncrossed(points) if len(points) > 4 else [points]:
            spots = [Vector((p.x, p.y, high)) for p in piece]
            seen = min(bare) < 1.0
            face = Face(
                spots, colour, finish + FADING * seen, uv=by_place(spots, finish), shades=False
            )
            face.ground, face.whole = True, whole
            face.bare = bare if len(piece) == len(bare) else [bare[0]] * len(piece)
            found.append(face)

    if ground.get("kerb"):
        lay(at, [1.0] * len(at))
        return found
    bare = ground.get("bare", 1.0)
    inner, outer = rims(
        at, number, 0.35 if finish in ("setts", "flags", "concrete", "asphalt") else 0.8
    )
    lay(inner, [bare] * len(inner))
    for k in range(len(inner)):
        n = (k + 1) % len(inner)
        lay([outer[k], outer[n], inner[n], inner[k]], [0.0, 0.0, bare, bare])
    return found


def rims(
    at: list[Vector], seed: int, wide: float, step: float = 0.9
) -> tuple[list[Vector], list[Vector]]:
    """Where ground begins to thin out inside its outline, and where the last of it lies outside, each a ragged line."""
    rng = random.Random(seed)
    edges = [(p, q) for p, q in zip(at, at[1:] + at[:1], strict=True) if (p - q).length > 1e-6]
    round_ = sum((q - p).length for p, q in edges)
    area = abs(sum(p.x * q.y - q.x * p.y for p, q in edges)) / 2
    wide = min(wide, 0.8 * area / round_)
    outs = [Vector((q.y - p.y, p.x - q.x, 0.0)).normalized() for p, q in edges]
    inner, outer = [], []
    for k, (p, q) in enumerate(edges):
        many = max(1, round((q - p).length / step))
        for j in range(many):
            out = outs[k] if j else (outs[k - 1] + outs[k]).normalized() * 1.1
            spot = p.lerp(q, j / many)
            inner.append(spot - out * wide * rng.uniform(0.6, 1.0))
            outer.append(spot + out * wide * rng.uniform(0.3, 1.0))
    return inner, outer


def uncrossed(at: list[Vector]) -> list[list[Vector]]:
    """An outline as it is, or in triangles if it runs across itself, which would turn a part of it upside down."""

    def across(a, b, c, d) -> bool:
        def side(p, q, r) -> float:
            return (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)

        return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0

    n = len(at)
    edges = [(at[k], at[(k + 1) % n]) for k in range(n)]
    if not any(across(*edges[i], *edges[j]) for i in range(n) for j in range(i + 2, n)):
        return [at]
    high = sum(p.z for p in at) / n
    flat = [Vector((p.x, p.y)) for p in at]
    verts, _, faces, *_ = delaunay_2d_cdt(flat, [], [list(range(n))], 1, 1e-4)
    return [[Vector((verts[k].x, verts[k].y, high)) for k in face] for face in faces]


# Light that gets in nowhere -------------------------------------------------------------------------


def _sky_ways(n: int = 16) -> list[tuple[float, float]]:
    golden = math.pi * (3 - math.sqrt(5))
    return [(math.asin(math.sqrt((i + 0.5) / n)), i * golden) for i in range(n)]


SKY_WAYS = _sky_ways()
REACH = 2.5
SHUT = 1.4
"""How much darker what sees less of the sky is; the game's own shading of corners comes on top."""


class Sky:
    """How much of the sky every corner sees."""

    def __init__(self, faces: list[Face]) -> None:
        points, polys = [], []
        for face in faces:
            if face.shades:
                polys.append(range(len(points), len(points) + len(face.at)))
                points += face.at
        self.tree = BVHTree.FromPolygons(points, polys) if polys else None
        self.seen: dict[tuple, float] = {}

    def open(self, p: Vector, way: Vector) -> float:
        key = (*(round(c, 1) for c in p), *(round(c, 1) for c in way))
        if key not in self.seen:
            first = Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))
            side = way.cross(first).normalized()
            up = side.cross(way)
            start = p + way * 0.09
            shut = 0.0
            for lean, turn in SKY_WAYS:
                ray = way * math.cos(lean) + (
                    side * math.cos(turn) + up * math.sin(turn)
                ) * math.sin(lean)
                hit = self.tree.ray_cast(start, ray, REACH) if self.tree else (None,)
                if hit[0] is not None:
                    shut += 1.0 - hit[3] / REACH
                elif ray.z < 0 and start.z < REACH * -ray.z:
                    shut += 0.45 * (1.0 - max(0.0, start.z / -ray.z) / REACH)
            self.seen[key] = 1.0 - 0.6 * shut / len(SKY_WAYS)
        return self.seen[key]


def cut_up(faces: list[Face], step: float = 3.0) -> list[Face]:
    """Big walls in pieces, so that the shade at their feet and under their eaves stays there."""
    found = []
    for face in faces:
        long = max((p - q).length for p, q in zip(face.at, face.at[1:] + face.at[:1], strict=True))
        if len(face.at) != 4 or face.fine or long < 1.4:
            found.append(face)
            continue
        a, b, c, d = face.at
        wide, high = max((b - a).length, (c - d).length), max((d - a).length, (c - b).length)
        thin = min(wide, high) < 0.5 and not face.soft
        """A post or a rail, whose ends lie in the shade of what they hold and whose middle does not."""
        if long < 1.6 * step and not thin:
            found.append(face)
            continue

        def stops(size: float, thin: bool = thin) -> list[float]:
            """Where it is cut along a side: evenly, but for a long rail only a metre from either end."""
            if thin and size > 3.0:
                return [0.0, 1.0 / size, 1.0 - 1.0 / size, 1.0]
            many = max(1, round(size / (1.0 if thin else step)))
            return [k / many for k in range(many + 1)]

        across, up = [0.0, 1.0] if face.soft else stops(wide), stops(high)

        def at(s: float, t: float, a=a, b=b, c=c, d=d) -> Vector:
            return a.lerp(b, s).lerp(d.lerp(c, s), t)

        uv = [Vector((*q, 0)) for q in face.uv] if face.uv else None
        for s0, s1 in pairwise(across):
            for t0, t1 in pairwise(up):
                spots = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
                piece = Face(
                    [at(s, t) for s, t in spots],
                    face.rgb,
                    face.finish,
                    soft=face.soft,
                    shades=face.shades,
                )
                if uv:
                    piece.uv = [tuple(at(s, t, *uv))[:2] for s, t in spots]
                found.append(piece)
    return found


# Into a file ---------------------------------------------------------------------------------------


def material(finish: str) -> bpy.types.Material:
    name = f"old_{finish}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    nodes = made.node_tree.nodes
    surface = nodes["Principled BSDF"]
    colour = nodes.new("ShaderNodeVertexColor")
    colour.layer_name = "Color"
    made.node_tree.links.new(colour.outputs["Color"], surface.inputs["Base Color"])
    rough, metal = ROUGH.get(finish, ROUGH["matte"])
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Metallic"].default_value = metal
    surface.inputs["Alpha"].default_value = SEE_THROUGH.get(finish, 1.0)
    return made


def mesh_of(name: str, faces: list[Face], sky: Sky) -> None:
    finishes = sorted({face.finish for face in faces})
    mesh = bpy.data.meshes.new(name)
    points, polys, colours, uvs = [], [], [], []
    for face in faces:
        polys.append(range(len(points), len(points) + len(face.at)))
        points += face.at
        way = normal(face.at)
        rgb = paint_of(face.rgb, face.finish)
        middle = sum(face.at, Vector()) / len(face.at)
        for k, p in enumerate(face.at):
            light = 1.0
            if not face.ground:
                # looked at from a little inside the face: its very corner may lie in a pilaster or another wall
                far = (middle - p).length
                light = sky.open(p.lerp(middle, min(0.4, 0.35 / far) if far else 0.0), way) ** SHUT
            colours += [c * light for c in rgb] + [face.bare[k]]
            uvs += face.uv[k] if face.uv else (0.0, 0.0)
    mesh.from_pydata(points, [], polys)
    for finish in finishes:
        mesh.materials.append(material(finish))
    mesh.polygons.foreach_set("material_index", [finishes.index(f.finish) for f in faces])
    mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER").data.foreach_set("color", colours)
    if any(face.uv for face in faces):
        mesh.uv_layers.new(name="cover").data.foreach_set("uv", uvs)
    mesh.attributes.new("soft", "INT", "FACE").data.foreach_set(
        "value", [int(f.soft) for f in faces]
    )
    joined = bmesh.new()
    joined.from_mesh(mesh)
    bmesh.ops.remove_doubles(joined, verts=joined.verts, dist=0.0004)
    soft = joined.faces.layers.int["soft"]
    for edge in joined.edges:
        edge.smooth = (
            len(edge.link_faces) == 2
            and all(face[soft] for face in edge.link_faces)
            and edge.calc_face_angle(math.pi) < math.radians(80)
        )
    for face in joined.faces:
        face.smooth = True
    joined.to_mesh(mesh)
    joined.free()
    mesh.attributes.remove(mesh.attributes["soft"])
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def cover_of(m: dict) -> str:
    return m["name"].removeprefix("old_").removesuffix(FADING)


def share_textures(model: dict) -> None:
    """Points every covered finish at the picture all models share."""
    pictured = {*COVERS, "glow"}
    used = [m for m in model.get("materials", []) if cover_of(m) in pictured]
    if not used:
        return
    model["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    model["images"] = [{"uri": TEXTURES.format(cover_of(m))} for m in used]
    model["textures"] = [{"source": k, "sampler": 0} for k in range(len(used))]
    for k, m in enumerate(used):
        m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": k}
        if m["name"].endswith(FADING):
            m["alphaMode"] = "BLEND"
        if m["name"] == "old_glow":
            m["emissiveTexture"] = m["pbrMetallicRoughness"].pop("baseColorTexture")
            m["emissiveFactor"] = [1.0, 1.0, 1.0]
            m["pbrMetallicRoughness"]["baseColorFactor"] = [0.0, 0.0, 0.0, 1.0]
            m["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": GLOW}}
            model.setdefault("extensionsUsed", []).append("KHR_materials_emissive_strength")


FLOAT, BYTE = 5126, 5121


def slimmed(model: dict, rest: bytes) -> bytes:
    """The model's numbers with nothing in them that nobody sees, so that its file packs small: places to a millimetre, colours
    in a byte each, as the game keeps them anyway, and where a picture lies only on what has one."""
    pictured = {
        k
        for k, m in enumerate(model["materials"])
        if "baseColorTexture" in str(m) or "emissiveTexture" in m
    }
    colours = set()
    for mesh in model["meshes"]:
        for piece in mesh["primitives"]:
            if piece["material"] not in pictured:
                piece["attributes"].pop("TEXCOORD_0", None)
            colours.add(piece["attributes"]["COLOR_0"])
    used = {
        n
        for mesh in model["meshes"]
        for q in mesh["primitives"]
        for n in (*q["attributes"].values(), q["indices"])
    }
    accessors, views, packed, moved = [], [], b"", {}
    for n in sorted(used):
        one = model["accessors"][n]
        view = model["bufferViews"][one["bufferView"]]
        start = view.get("byteOffset", 0) + one.get("byteOffset", 0)
        parts = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[one["type"]]
        size = np.dtype({FLOAT: "<f4", 5125: "<u4", 5123: "<u2", BYTE: "u1"}[one["componentType"]])
        got = np.frombuffer(rest, size, one["count"] * parts, start).reshape(-1, parts)
        if one["componentType"] == FLOAT:
            got = np.round(got * 1024) / 1024
        if n in colours:
            got = got / {FLOAT: 1.0, 5123: 65535.0, BYTE: 255.0}[one["componentType"]]
            if parts == 3:
                got = np.c_[got, np.ones(len(got))]
            got = np.clip(np.round(got * 255), 0, 255).astype("u1")
            one |= {"type": "VEC4", "componentType": BYTE, "normalized": True}
        elif one["componentType"] == FLOAT:
            got = got.astype("<f4")
        if "min" in one:
            one["min"], one["max"] = got.min(axis=0).tolist(), got.max(axis=0).tolist()
        moved[n] = len(accessors)
        accessors.append(
            {k: v for k, v in one.items() if k != "byteOffset"} | {"bufferView": len(views)}
        )
        raw = got.tobytes()
        views.append(
            {
                "buffer": 0,
                "byteOffset": len(packed),
                "byteLength": len(raw),
                "target": view.get("target", 34962),
            }
        )
        packed += raw + b"\0" * (-len(raw) % 4)
    for mesh in model["meshes"]:
        for piece in mesh["primitives"]:
            piece["attributes"] = {k: moved[n] for k, n in piece["attributes"].items()}
            piece["indices"] = moved[piece["indices"]]
    model["accessors"], model["bufferViews"], model["buffers"] = (
        accessors,
        views,
        [{"byteLength": len(packed)}],
    )
    return packed


def finish_file(path: Path) -> None:
    data = path.read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    model, rest = json.loads(data[20 : 20 + long]), data[28 + long :]
    share_textures(model)
    rest = slimmed(model, rest)
    head = json.dumps(model, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    size = 28 + len(head) + len(rest)
    parts = [
        data[:8],
        struct.pack("<II", size, len(head)),
        b"JSON",
        head,
        struct.pack("<I", len(rest)),
        b"BIN\0",
        rest,
    ]
    path.write_bytes(b"".join(parts))


def save(faces: list[Face], path: Path) -> str:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    faces = cut_up(faces)
    sky = Sky(faces)
    counts = []
    parts = {
        "body": [f for f in faces if not f.fine and not f.ground],
        "fine": [f for f in faces if f.fine],
        "ground": [f for f in faces if f.ground],
    }
    for part, some in parts.items():
        if some:
            counts.append(f"{part} {sum(len(f.at) - 2 for f in some):,}")
            mesh_of(part, some, sky)
    bpy.ops.object.select_all(action="SELECT")
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_vertex_color="ACTIVE",
    )
    finish_file(path)
    spots = [p for face in faces for p in face.at]
    size = " x ".join(
        f"{max(p[i] for p in spots) - min(p[i] for p in spots):.1f}" for i in range(3)
    )
    return f"{size} m, triangles {', '.join(counts)}"


def main() -> None:
    source, out, *names = sys.argv[sys.argv.index("--") + 1 :]
    for name in names:
        began = time.time()
        old = json.loads((Path(source) / f"{name}.json").read_text())
        print(
            f"OLD {name}: {save(faces_of(old), Path(out) / f'{name}.glb')}, {time.time() - began:.1f} s",
            flush=True,
        )


if __name__ == "__main__":
    main()
