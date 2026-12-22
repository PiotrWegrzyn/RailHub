"""Turns the faces game_faces.py wrote into glTF models: the game's own engines, as they are, in 3D.

Run: blender -b --factory-startup --python godot/blender/from_game.py -- FACES_DIR OUT_DIR [NAME ...]

`load(path)` gives one of them as a mesh, to lay a new model over and to take its colours, lettering and places
from. Paint, matte paint and polished metal are three materials, coloured by the corners.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy

ROUGHNESS = {"paint": (0.5, 0.0), "matte": (0.95, 0.0), "metal": (0.3, 0.75)}


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def coloured(kind):
    """A material painted by the mesh's corners."""
    name = f"train_{kind}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    paint = nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Color"
    links.new(paint.outputs["Color"], bsdf.inputs["Base Color"])
    rough, metal = ROUGHNESS[kind]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def kind_of(face):
    return "metal" if face["polish"] > 0.1 else "matte" if face["polish"] < 0 else "paint"


def load(path):
    """One mesh of a train model's faces, each turned to face the way the game says it faces."""
    faces = json.loads(Path(path).read_text())
    points, polys, colours, kinds = [], [], [], []
    for f in faces:
        at = f["at"]
        n = [0.0, 0.0, 0.0]
        for a, b in zip(at, at[1:] + at[:1], strict=True):
            n[0] += (a[1] - b[1]) * (a[2] + b[2])
            n[1] += (a[2] - b[2]) * (a[0] + b[0])
            n[2] += (a[0] - b[0]) * (a[1] + b[1])
        if sum(p * q for p, q in zip(n, f["normal"], strict=True)) < 0:
            at = at[::-1]
        start = len(points)
        points += at
        polys.append(range(start, start + len(at)))
        colours.append([lin(c) for c in f["color"]])
        kinds.append(kind_of(f))
    mesh = bpy.data.meshes.new(Path(path).stem)
    mesh.from_pydata(points, [], polys)
    names = sorted(set(kinds))
    for kind in names:
        mesh.materials.append(coloured(kind))
    paint = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for poly, colour, kind in zip(mesh.polygons, colours, kinds, strict=True):
        poly.material_index = names.index(kind)
        for i in poly.loop_indices:
            paint.data[i].color = (*colour, 1.0)
    together = bmesh.new()
    together.from_mesh(mesh)
    bmesh.ops.remove_doubles(together, verts=together.verts, dist=0.0002)
    together.to_mesh(mesh)
    together.free()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(35))
    obj = bpy.data.objects.new(Path(path).stem, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def main():
    rest = sys.argv[sys.argv.index("--") + 1 :]
    source, out, names = Path(rest[0]), Path(rest[1]), rest[2:]
    for path in sorted(source.glob("*.json")):
        if names and path.stem not in names:
            continue
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        obj = load(path)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(
            filepath=str(out / f"game_{path.stem}.glb"), use_selection=True, export_apply=True
        )


if __name__ == "__main__":
    main()
