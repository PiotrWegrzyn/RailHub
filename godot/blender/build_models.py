"""Builds the trial's models in true metres and exports each as a glTF binary.

Run: blender -b --factory-startup --python godot/blender/build_models.py -- OUT_DIR

Blender's x runs across, -y towards the viewer and z up; glTF turns that into Godot's x across,
+z towards the viewer and y up, so every front faces the camera.
"""

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(sys.argv[sys.argv.index("--") + 1])

_materials: dict[str, bpy.types.Material] = {}


def material(name, rgb, rough=0.85, metal=0.0):
    if name in _materials:
        return _materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    _materials[name] = mat
    return mat


def srgb(hex_colour):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(lin(int(hex_colour[i : i + 2], 16)) for i in (0, 2, 4))


WHITEWASH = material("whitewash", srgb("E9E2D2"), 0.95)
BRICK = material("brick", srgb("9A4E38"), 0.95)
PLINTH = material("plinth", srgb("6B655C"), 0.95)
SLATE = material("slate", srgb("4C5257"), 0.8)
TILES = material("tiles", srgb("9C5A3C"), 0.9)
THATCH = material("thatch", srgb("A88C5A"), 1.0)
FRAME = material("frame", srgb("F1EEE6"), 0.7)
GLASS = material("glass", srgb("1F2A30"), 0.25)
DOOR_GREEN = material("door_green", srgb("2F4A35"), 0.6)
DOOR_RED = material("door_red", srgb("7A2E25"), 0.6)
BARK = material("bark", srgb("4A3A2C"), 1.0)
LEAVES = [material(f"leaves_{i}", srgb(c), 0.95) for i, c in enumerate(("4E6B2E", "5A7533", "44612B"))]
NEEDLES = material("needles", srgb("2F4A30"), 0.95)
ENGINE_GREEN = material("engine_green", srgb("2E5A3A"), 0.45)
BLACK = material("black", srgb("1C1C1C"), 0.6)
SMOKEBOX = material("smokebox", srgb("2A2A2A"), 0.7)
BRASS = material("brass", srgb("B8913E"), 0.35, 0.8)
COPPER = material("copper", srgb("A85E36"), 0.35, 0.8)
BEAM_RED = material("beam_red", srgb("8E2B22"), 0.6)
STEEL = material("steel", srgb("6E6E6E"), 0.4, 0.9)
TEAK = material("teak", srgb("7A4A26"), 0.45)
ROOF_GREY = material("roof_grey", srgb("8C8A84"), 0.9)
COAL = material("coal", srgb("1A1A1A"), 0.9)
STONE = material("stone", srgb("A49C8C"), 0.95)
CANOPY = material("canopy", srgb("6E7E70"), 0.8)


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)


def finish(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def box(size, at, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat)


def cylinder(radius, depth, at, mat, rot=(0, 0, 0), vertices=24, radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=at, rotation=rot, vertices=vertices)
    else:
        bpy.ops.mesh.primitive_cone_add(
            radius1=radius, radius2=radius2, depth=depth, location=at, rotation=rot, vertices=vertices
        )
    return finish(bpy.context.active_object, mat)


def prism(points, depth_y, y0, mat):
    """An extrusion along y of a profile given in (x, z)."""
    mesh = bpy.data.meshes.new("prism")
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in points]
    back = [bm.verts.new((x, y0 + depth_y, z)) for x, z in points]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    n = len(points)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("prism", mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat)


def gable_roof(width, depth, eave, pitch_deg, overhang, thickness, mat):
    """Two roof slabs over a ridge running along x, as wide as the house plus the overhang."""
    tan = math.tan(math.radians(pitch_deg))
    run = depth / 2 + overhang
    slope = run / math.cos(math.radians(pitch_deg))
    length = width + 2 * overhang
    parts = []
    for side in (-1, 1):
        mid_y = side * run / 2
        mid_z = eave + (depth / 2 - overhang) * tan / 2
        normal = Vector((0, side * math.sin(math.radians(pitch_deg)), math.cos(math.radians(pitch_deg))))
        centre = Vector((0, mid_y, mid_z)) + normal * thickness / 2
        parts.append(box((length, slope, thickness), centre, mat, rot=(-side * math.radians(pitch_deg), 0, 0)))
    return parts, depth / 2 * tan


def body(width, depth, eave, pitch_deg, mat):
    """Walls and both gables as one solid, ridge along x."""
    top = eave + depth / 2 * math.tan(math.radians(pitch_deg))
    profile = [(-depth / 2, 0), (depth / 2, 0), (depth / 2, eave), (0, top), (-depth / 2, eave)]
    mesh = bpy.data.meshes.new("body")
    bm = bmesh.new()
    left = [bm.verts.new((-width / 2, y, z)) for y, z in profile]
    right = [bm.verts.new((width / 2, y, z)) for y, z in profile]
    bm.faces.new(left)
    bm.faces.new(right[::-1])
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[j], left[i], right[i], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("body", mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat)


def window(x, y_face, z, w, h, frame=FRAME, sash=True):
    parts = [box((w + 0.16, 0.08, h + 0.16), (x, y_face - 0.03, z), frame)]
    parts.append(box((w, 0.06, h), (x, y_face - 0.06, z), GLASS))
    if sash:
        parts.append(box((w, 0.08, 0.05), (x, y_face - 0.08, z), frame))
        parts.append(box((0.05, 0.08, h), (x, y_face - 0.08, z), frame))
    parts.append(box((w + 0.25, 0.18, 0.07), (x, y_face - 0.09, z - h / 2 - 0.08), frame))
    return parts


def export(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_flat()
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{name}.glb"), export_format="GLB", use_selection=True, export_apply=True
    )
    bpy.data.objects.remove(obj, do_unlink=True)


def cottage():
    """A whitewashed cottage, 8 by 5.5 m, eaves at 3 m, a slate roof at 45 degrees."""
    w, d, eave = 8.0, 5.5, 3.0
    parts = [body(w, d, eave, 45, WHITEWASH)]
    parts.append(box((w + 0.1, d + 0.1, 0.35), (0, 0, 0.175), PLINTH))
    roof, rise = gable_roof(w, d, eave, 45, 0.35, 0.18, SLATE)
    parts += roof
    parts.append(box((0.7, 0.7, 2.4), (w / 2 - 0.6, 0.3, eave + rise - 0.2), BRICK))
    parts.append(box((0.8, 0.8, 0.12), (w / 2 - 0.6, 0.3, eave + rise + 1.0), PLINTH))
    front = -d / 2
    parts.append(box((1.0, 0.1, 2.1), (-0.6, front - 0.03, 1.2), DOOR_GREEN))
    parts.append(box((1.2, 0.12, 0.12), (-0.6, front - 0.05, 2.3), FRAME))
    for x in (-2.7, 1.4, 2.9):
        parts += window(x, front, 1.65, 0.9, 1.1)
    for x in (-2.0, 2.0):
        parts += window(x, d / 2 + 0.12, 1.65, 0.9, 1.1)
    export("cottage", parts)



def townhouse():
    """A red-brick house of two storeys, 7 by 6 m, eaves at 5.8 m, a tiled roof at 40 degrees."""
    w, d, eave = 7.0, 6.0, 5.8
    parts = [body(w, d, eave, 40, BRICK)]
    parts.append(box((w + 0.1, d + 0.1, 0.4), (0, 0, 0.2), PLINTH))
    parts.append(box((w + 0.06, d + 0.06, 0.15), (0, 0, 2.95), STONE))
    roof, rise = gable_roof(w, d, eave, 40, 0.3, 0.18, TILES)
    parts += roof
    for side in (-1, 1):
        parts.append(box((0.8, 1.2, 1.6), (side * (w / 2 - 0.3), 0, eave + rise + 0.2), BRICK))
        parts.append(box((0.9, 1.3, 0.12), (side * (w / 2 - 0.3), 0, eave + rise + 1.0), STONE))
    front = -d / 2
    parts.append(box((1.0, 0.1, 2.2), (0, front - 0.03, 1.5), DOOR_RED))
    parts.append(box((1.2, 0.1, 0.5), (0, front - 0.03, 2.9), GLASS))
    for x in (-2.2, 2.2):
        parts += window(x, front, 1.9, 1.0, 1.5)
    for x in (-2.2, 0, 2.2):
        parts += window(x, front, 4.4, 1.0, 1.4)
    for x in (-1.8, 1.8):
        parts += window(x, d / 2 + 0.12, 4.4, 1.0, 1.4)
    export("townhouse", parts)


def displaced_blob(radius, at, mat, seed, bumps=0.35):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=radius, subdivisions=2, location=at)
    obj = bpy.context.active_object
    rng = random.Random(seed)
    phase = [rng.uniform(0, 6.28) for _ in range(9)]
    for v in obj.data.vertices:
        n = v.co.normalized()
        wobble = (
            math.sin(n.x * 5 + phase[0]) * math.sin(n.y * 4 + phase[1]) * math.sin(n.z * 6 + phase[2])
            + 0.5 * math.sin(n.x * 11 + phase[3]) * math.sin(n.y * 13 + phase[4])
            + 0.3 * math.sin(n.z * 17 + phase[5]) * math.sin(n.x * 15 + phase[6])
        )
        v.co = v.co * (1 + bumps * wobble * 0.5 + rng.uniform(-0.05, 0.05))
    return finish(obj, mat)


def broadleaf(seed, height):
    """A broadleaved tree about as high as a house: a short trunk under a lumpy crown of clumps."""
    rng = random.Random(seed)
    trunk_h = height * 0.38
    parts = [cylinder(0.32, trunk_h + 1.0, (0, 0, (trunk_h + 1.0) / 2), BARK, radius2=0.2, vertices=10)]
    crown_r = height * 0.33
    centre = Vector((0, 0, trunk_h + crown_r * 0.9))
    for i in range(7):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.2, 0.75) * crown_r
        off = Vector((math.cos(a) * r, math.sin(a) * r, rng.uniform(-0.45, 0.6) * crown_r))
        parts.append(displaced_blob(crown_r * rng.uniform(0.5, 0.72), centre + off, LEAVES[seed % 3], seed * 31 + i))
    export(f"broadleaf_{seed}", parts)


def spruce(seed, height):
    """A spruce a third higher than a house: a slim stack of ragged tiers on a straight trunk."""
    rng = random.Random(seed)
    parts = [cylinder(0.22, height * 0.3, (0, 0, height * 0.15), BARK, vertices=8)]
    tiers = 9
    base_r = height * 0.22
    for i in range(tiers):
        t = i / tiers
        z = height * (0.14 + 0.8 * t)
        r = base_r * (1 - t) ** 0.9 + 0.25
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.05, depth=height * 0.2, location=(0, 0, z), vertices=14)
        cone = bpy.context.active_object
        for v in cone.data.vertices:
            if v.co.z < 0:
                k = 1 + rng.uniform(-0.22, 0.18)
                v.co.x *= k
                v.co.y *= k
                v.co.z += rng.uniform(-0.25, 0.15)
        parts.append(finish(cone, NEEDLES))
    export(f"spruce_{seed}", parts)


def wheel(x, y, radius, mat=BLACK):
    parts = [cylinder(radius, 0.12, (x, y, radius), mat, rot=(math.pi / 2, 0, 0), vertices=28)]
    parts.append(cylinder(radius * 0.86, 0.14, (x, y, radius), mat, rot=(math.pi / 2, 0, 0), vertices=28))
    for k in range(10 if radius > 0.7 else 7):
        a = k * math.tau / (10 if radius > 0.7 else 7)
        parts.append(
            box((0.05, 0.05, radius * 1.7), (x, y + (0.02 if y > 0 else -0.02), radius), mat, rot=(0, a, 0))
        )
    parts.append(cylinder(radius * 0.18, 0.18, (x, y, radius), mat, rot=(math.pi / 2, 0, 0), vertices=12))
    return parts


def engine():
    """A 2-2-2 single of about 1850, 7.4 m over the buffers, standard gauge, in green with brass."""
    gauge = 1.435 / 2 + 0.06
    parts = []
    parts.append(box((6.6, 2.3, 0.08), (0, 0, 1.25), BLACK))
    for side in (-1, 1):
        parts.append(box((6.4, 0.08, 0.5), (0, side * 1.0, 1.0), ENGINE_GREEN))
    parts.append(box((0.25, 2.6, 0.45), (3.35, 0, 1.05), BEAM_RED))
    parts.append(box((0.25, 2.6, 0.45), (-3.35, 0, 1.05), BEAM_RED))
    for side in (-1, 1):
        parts.append(cylinder(0.17, 0.45, (3.6, side * 0.9, 1.05), BLACK, rot=(0, math.pi / 2, 0), vertices=12))
        parts.append(cylinder(0.04, 0.05, (3.83, side * 0.9, 1.05), STEEL, rot=(0, math.pi / 2, 0), vertices=12))
    boiler_z = 2.0
    parts.append(cylinder(0.62, 3.4, (0.6, 0, boiler_z), ENGINE_GREEN, rot=(0, math.pi / 2, 0), vertices=32))
    for x in (-0.6, 0.6, 1.8):
        parts.append(cylinder(0.635, 0.06, (x, 0, boiler_z), BRASS, rot=(0, math.pi / 2, 0), vertices=32))
    parts.append(cylinder(0.68, 0.9, (2.7, 0, boiler_z), SMOKEBOX, rot=(0, math.pi / 2, 0), vertices=32))
    parts.append(cylinder(0.7, 0.06, (3.16, 0, boiler_z), SMOKEBOX, rot=(0, math.pi / 2, 0), vertices=32))
    parts.append(cylinder(0.2, 1.6, (2.75, 0, boiler_z + 1.3), BLACK, vertices=18, radius2=0.17))
    parts.append(cylinder(0.27, 0.22, (2.75, 0, boiler_z + 2.15), COPPER, vertices=18, radius2=0.2))
    parts.append(cylinder(0.3, 0.55, (0.6, 0, boiler_z + 0.75), BRASS, vertices=20, radius2=0.22))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, location=(0.6, 0, boiler_z + 1.02), segments=20, ring_count=10)
    parts.append(finish(bpy.context.active_object, BRASS))
    parts.append(box((1.3, 1.5, 1.6), (-1.6, 0, boiler_z + 0.05), ENGINE_GREEN))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.76, location=(-1.6, 0, boiler_z + 0.62), segments=24, ring_count=12)
    dome = bpy.context.active_object
    dome.scale = (0.86, 0.98, 0.55)
    parts.append(finish(dome, BRASS))
    parts.append(box((0.08, 2.2, 1.5), (-2.3, 0, 3.05), ENGINE_GREEN))
    parts.append(box((0.1, 2.3, 0.08), (-2.3, 0, 3.82), BRASS))
    for y in (-0.55, 0.55):
        parts.append(box((0.1, 0.5, 0.5), (-2.33, y, 3.2), GLASS))
    parts.append(box((1.1, 2.3, 0.08), (-2.85, 0, 1.32), BLACK))
    for side in (-1, 1):
        parts.append(cylinder(0.2, 1.4, (2.3, side * 0.62, 1.15), ENGINE_GREEN, rot=(0, math.pi / 2, 0), vertices=16))
        parts.append(box((1.5, 0.06, 0.08), (1.0, side * 1.1, 0.95), STEEL))
    for side in (-1, 1):
        y = side * gauge
        parts += wheel(0.3, y, 0.95, ENGINE_GREEN)
        parts += wheel(2.55, y, 0.55, BLACK)
        parts += wheel(-1.9, y, 0.55, BLACK)
        parts.append(box((0.5, 0.06, 0.06), (0.3, y * 1.1, 0.95), STEEL))
    export("engine_1850", parts)


def tender():
    """A four-wheeled tender, 4.6 m over the buffers, with coal heaped in its well."""
    gauge = 1.435 / 2 + 0.06
    parts = [box((4.2, 2.3, 0.1), (0, 0, 1.2), BLACK)]
    parts.append(box((4.0, 2.2, 1.0), (0, 0, 1.75), ENGINE_GREEN))
    parts.append(box((4.06, 2.26, 0.08), (0, 0, 2.27), BRASS))
    rng = random.Random(4)
    for i in range(40):
        x = rng.uniform(-1.5, 1.4)
        y = rng.uniform(-0.85, 0.85)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rng.uniform(0.12, 0.22), subdivisions=1, location=(x, y, 2.28))
        parts.append(finish(bpy.context.active_object, COAL))
    for side in (-1, 1):
        parts.append(box((0.22, 2.5, 0.4), (side * 2.15, 0, 1.0), BEAM_RED))
        for x in (-1.3, 1.3):
            parts += wheel(x, side * gauge, 0.55, BLACK)
        parts.append(box((3.6, 0.08, 0.35), (0, side * 1.0, 0.85), BLACK))
    export("tender_1850", parts)


def coach():
    """A four-wheeled first-class coach in varnished teak, 6.6 m over the buffers."""
    gauge = 1.435 / 2 + 0.06
    length, width = 6.0, 2.5
    parts = [box((length, width, 0.15), (0, 0, 1.15), BLACK)]
    parts.append(box((length, width, 1.9), (0, 0, 2.2), TEAK))
    bpy.ops.mesh.primitive_cylinder_add(radius=2.2, depth=length + 0.1, location=(0, 0, 1.2), rotation=(0, math.pi / 2, 0), vertices=48)
    roof = bpy.context.active_object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    roof.scale = (1, 0.6, 0.12)
    roof.location = (0, 0, 3.12)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    parts.append(finish(roof, ROOF_GREY))
    for k in range(3):
        x = -2.0 + k * 2.0
        parts.append(box((0.9, 0.08, 1.4), (x, -width / 2 - 0.02, 2.25), FRAME))
        parts.append(box((0.7, 0.08, 1.2), (x - 0.0, -width / 2 - 0.05, 2.25), TEAK))
        parts.append(box((0.55, 0.06, 0.55), (x, -width / 2 - 0.08, 2.55), GLASS))
        for xx in (x - 0.7, x + 0.7):
            parts.append(box((0.35, 0.06, 0.55), (xx, -width / 2 - 0.05, 2.55), GLASS))
        parts.append(box((0.9, 0.08, 1.4), (x, width / 2 + 0.02, 2.25), FRAME))
        parts.append(box((0.55, 0.06, 0.55), (x, width / 2 + 0.08, 2.55), GLASS))
    for side in (-1, 1):
        parts.append(box((length, 0.06, 0.06), (0, side * (width / 2 + 0.04), 1.3), BRASS))
        for x in (-1.8, 1.8):
            parts += wheel(x, side * gauge, 0.5, BLACK)
        parts.append(box((0.2, width, 0.35), (side * 3.05, 0, 1.0), BLACK))
        for y in (-0.9, 0.9):
            parts.append(cylinder(0.16, 0.4, (side * 3.25, y, 1.0), BLACK, rot=(0, math.pi / 2, 0), vertices=12))
    export("coach_1850", parts)


def station():
    """A small brick station of the 1850s, 14 by 6 m, with a timber canopy over a stone platform."""
    parts = [body(14.0, 6.0, 4.2, 38, BRICK)]
    parts[0].location.y = 1.0
    parts.append(box((14.1, 6.1, 0.35), (0, 1.0, 0.18), PLINTH))
    roof, rise = gable_roof(14.0, 6.0, 4.2, 38, 0.4, 0.18, SLATE)
    for p in roof:
        p.location.y += 1.0
    parts += roof
    parts.append(box((0.8, 0.8, 2.0), (4.5, 1.0, 4.2 + rise), BRICK))
    front = -2.0
    for x in (-5.0, -2.5, 2.5, 5.0):
        parts += window(x, front, 2.0, 1.0, 1.6)
    parts.append(box((1.4, 0.1, 2.6), (0, front - 0.03, 1.6), DOOR_GREEN))
    parts.append(box((22.0, 4.0, 0.9), (0, -4.0, 0.45), STONE))
    parts.append(box((22.0, 0.35, 0.1), (0, -5.85, 0.93), FRAME))
    parts.append(box((16.0, 3.6, 0.12), (0, -3.9, 3.9), CANOPY, rot=(-0.12, 0, 0)))
    for x in (-7.0, -3.5, 0.0, 3.5, 7.0):
        parts.append(cylinder(0.09, 3.0, (x, -5.3, 2.4), CANOPY, vertices=10))
    parts.append(box((2.6, 0.08, 0.6), (0, -5.4, 3.45), FRAME))
    export("station_1850", parts)


BARN_RED = material("barn_red", srgb("8E3A2A"), 0.9)
GALVANISED = material("galvanised", srgb("A7ADB0"), 0.45, 0.6)
AWNING = material("awning", srgb("B5463A"), 0.8)
GOLD = material("gold", srgb("C9A14A"), 0.4, 0.7)
SIGN = material("sign", srgb("2E3B2F"), 0.6)


def text(body, size, at, mat, rot=(math.pi / 2, 0, 0)):
    bpy.ops.object.text_add(location=at, rotation=rot)
    obj = bpy.context.active_object
    obj.data.body = body
    obj.data.size = size
    obj.data.extrude = 0.02
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    bpy.ops.object.convert(target="MESH")
    return finish(bpy.context.active_object, mat)


def bakery():
    """A baker's shop of two storeys, 10 by 8 m, with a shop window, an awning and the oven's chimney."""
    w, d, eave = 10.0, 8.0, 6.4
    parts = [body(w, d, eave, 40, BRICK)]
    parts.append(box((w + 0.1, d + 0.1, 0.4), (0, 0, 0.2), PLINTH))
    roof, rise = gable_roof(w, d, eave, 40, 0.3, 0.18, TILES)
    parts += roof
    front = -d / 2
    parts.append(box((5.4, 0.12, 2.3), (-1.6, front - 0.04, 1.75), FRAME))
    parts.append(box((5.0, 0.1, 2.0), (-1.6, front - 0.08, 1.75), GLASS))
    for x in (-3.0, -1.6, -0.2):
        parts.append(box((0.08, 0.12, 2.0), (x, front - 0.1, 1.75), FRAME))
    parts.append(box((1.1, 0.12, 2.3), (3.1, front - 0.04, 1.55), DOOR_GREEN))
    parts.append(box((7.4, 0.12, 0.7), (0, front - 0.06, 3.35), SIGN))
    parts.append(text("BAKERY", 0.55, (0, front - 0.14, 3.33), GOLD))
    parts.append(box((6.0, 1.4, 0.06), (-1.6, front - 0.75, 3.05), AWNING, rot=(-0.35, 0, 0)))
    for x in (-3.3, 0, 3.3):
        parts += window(x, front, 4.9, 1.0, 1.3)
    parts.append(box((1.2, 1.2, 4.0), (3.4, 2.4, eave + rise - 0.5), BRICK))
    parts.append(box((1.3, 1.3, 0.15), (3.4, 2.4, eave + rise + 1.5), PLINTH))
    export("bakery", parts)


def factory():
    """A brick works hall, 40 by 20 m, under a north-light sawtooth roof, with a 30 m chimney."""
    w, d, eave = 40.0, 20.0, 7.0
    parts = [box((w, d, eave), (0, 0, eave / 2), BRICK)]
    parts.append(box((w + 0.2, d + 0.2, 0.5), (0, 0, 0.25), PLINTH))
    parts.append(box((w + 0.3, d + 0.3, 0.3), (0, 0, eave), STONE))
    teeth = 5
    span = w / teeth
    for k in range(teeth):
        x0 = -w / 2 + k * span
        parts.append(prism([(x0, eave), (x0 + span, eave), (x0 + span, eave + 3.2)], d, -d / 2, SLATE))
        parts.append(box((0.1, d - 0.6, 2.6), (x0 + span - 0.06, 0, eave + 1.6), GLASS))
    front = -d / 2
    for k in range(12):
        x = -w / 2 + 2.2 + k * 3.25
        parts.append(box((1.6, 0.12, 3.6), (x, front - 0.04, 3.4), FRAME))
        parts.append(box((1.4, 0.1, 3.4), (x, front - 0.08, 3.4), GLASS))
        parts.append(box((1.9, 0.2, 0.3), (x, front - 0.1, 5.4), STONE))
    parts.append(box((4.0, 0.15, 4.5), (w / 2 - 5, front - 0.05, 2.25), DOOR_RED))
    parts.append(box((8.0, 8.0, 5.0), (w / 2 + 4.0, d / 2 - 4.0, 2.5), BRICK))
    roof, _ = gable_roof(8.0, 8.0, 5.0, 30, 0.3, 0.15, SLATE)
    for p in roof:
        p.location.x += w / 2 + 4.0
        p.location.y += d / 2 - 4.0
    parts += roof
    parts.append(cylinder(1.4, 30.0, (w / 2 + 4.0, d / 2 - 1.5, 15.0), BRICK, vertices=20, radius2=0.9))
    parts.append(cylinder(1.05, 0.6, (w / 2 + 4.0, d / 2 - 1.5, 30.2), PLINTH, vertices=20))
    parts.append(box((w * 0.5, 0.12, 0.9), (-w / 4, front - 0.12, 6.0), SIGN))
    parts.append(text("IRON WORKS", 0.7, (-w / 4, front - 0.2, 5.98), FRAME))
    export("factory", parts)


def barn():
    """A red barn of a wheat farm, 18 by 10 m, with a pair of silos beside it."""
    w, d, eave = 18.0, 10.0, 4.5
    parts = [body(w, d, eave, 48, BARN_RED)]
    parts.append(box((w + 0.1, d + 0.1, 0.35), (0, 0, 0.17), PLINTH))
    roof, rise = gable_roof(w, d, eave, 48, 0.4, 0.2, SLATE)
    parts += roof
    front = -d / 2
    parts.append(box((4.0, 0.12, 4.0), (0, front - 0.04, 2.0), BARN_RED))
    for a in (0.785, -0.785):
        parts.append(box((5.4, 0.1, 0.18), (0, front - 0.12, 2.0), FRAME, rot=(0, a, 0)))
    parts.append(box((4.2, 0.12, 0.18), (0, front - 0.12, 4.05), FRAME))
    parts.append(box((4.2, 0.12, 0.18), (0, front - 0.12, 0.05), FRAME))
    for side in (-1, 1):
        parts.append(box((0.18, 0.12, 4.1), (side * 2.05, front - 0.12, 2.05), FRAME))
    for x in (w / 2 + 3.4, w / 2 + 9.0):
        parts.append(cylinder(2.5, 12.0, (x, 1.5, 6.0), GALVANISED, vertices=28))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2.55, location=(x, 1.5, 12.0), segments=28, ring_count=14)
        dome = bpy.context.active_object
        dome.scale = (1, 1, 0.45)
        parts.append(finish(dome, GALVANISED))
        for z in (2.0, 5.0, 8.0, 11.0):
            parts.append(cylinder(2.54, 0.12, (x, 1.5, z), STEEL, vertices=28))
    export("barn", parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    cottage()
    townhouse()
    for seed, h in ((1, 9.0), (2, 10.5), (3, 8.0)):
        broadleaf(seed, h)
    for seed, h in ((1, 12.0), (2, 13.5)):
        spruce(seed, h)
    engine()
    tender()
    coach()
    station()
    bakery()
    factory()
    barn()


if __name__ == "__main__":
    main()
