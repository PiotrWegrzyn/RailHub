"""Builds the farmsteads, crop rows and farm extras in true metres.

Run: blender -b --factory-startup --python godot/blender/build_farms.py -- OUT_DIR

A farmstead fills a band 70 m (x) by 17 m (y) with its origin in the middle, fronts towards -y.
A crop row is 10 m along x, centred on the origin, meant to be laid side by side along y.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import (  # noqa: E402
    BARK,
    BARN_RED,
    BRICK,
    DOOR_GREEN,
    DOOR_RED,
    FRAME,
    GALVANISED,
    GLASS,
    PLINTH,
    SLATE,
    STEEL,
    THATCH,
    TILES,
    WHITEWASH,
    body,
    box,
    clear,
    cylinder,
    finish,
    gable_roof,
    material,
    srgb,
    window,
)

OUT = Path(sys.argv[sys.argv.index("--") + 1])

GRAVEL = material("farm_gravel", srgb("A89C84"), 1.0)
GRAVEL_DARK = material("farm_gravel_dark", srgb("9C917B"), 1.0)
STONE_DARK = material("farm_stone_dark", srgb("70695E"), 1.0)
PEBBLE = material("farm_pebble", srgb("5E5A52"), 1.0)
TIMBER_GREY = material("farm_timber_grey", srgb("857868"), 0.95)
TIMBER_TAR = material("farm_timber_tar", srgb("3A3029"), 0.9)
TIMBER_NEW = material("farm_timber_new", srgb("A98B5E"), 0.9)
TIMBER_BROWN = material("farm_timber_brown", srgb("6B4B30"), 0.9)
HAY = material("farm_hay", srgb("C2A24E"), 1.0)
HAY_DARK = material("farm_hay_dark", srgb("A28438"), 1.0)
STRAW = material("farm_straw", srgb("D2B65F"), 1.0)
EARTH = material("farm_earth", srgb("5E4630"), 1.0)
EARTH_DARK = material("farm_earth_dark", srgb("46331F"), 1.0)
DIRT = material("farm_dirt", srgb("7A6648"), 1.0)
GOLD = material("farm_wheat_gold", srgb("D1A93A"), 1.0)
GOLD_EAR = material("farm_wheat_ear", srgb("B98A22"), 1.0)
MAIZE_GREEN = material("farm_maize_green", srgb("5C7A2C"), 1.0)
MAIZE_LIGHT = material("farm_maize_light", srgb("86993A"), 1.0)
TASSEL = material("farm_tassel", srgb("C9B168"), 1.0)
COB = material("farm_cob", srgb("E3B92E"), 0.8)
COB_BRIGHT = material("farm_cob_bright", srgb("F0C230"), 0.8)
POTATO_GREEN = material("farm_potato_green", srgb("3F6A2A"), 1.0)
POTATO_LIGHT = material("farm_potato_light", srgb("587F33"), 1.0)
BEET_GREEN = material("farm_beet_green", srgb("3E7A33"), 1.0)
BEET_RED = material("farm_beet_red", srgb("7C2F3A"), 1.0)
FLAX_GREEN = material("farm_flax_green", srgb("7C9A52"), 1.0)
FLAX_BLUE = material("farm_flax_blue", srgb("5B7FD0"), 0.9)
HOP_GREEN = material("farm_hop_green", srgb("4F8A2E"), 1.0)
HOP_CONE = material("farm_hop_cone", srgb("A5BC52"), 1.0)
POLE = material("farm_pole", srgb("6F5A3E"), 1.0)
WIRE = material("farm_wire", srgb("3A3A3A"), 0.6)
OAST_BRICK = material("farm_oast_brick", srgb("B5693A"), 0.95)
OAST_ROOF = material("farm_oast_roof", srgb("3F3A36"), 0.85)
OAST_WEATHER = material("farm_oast_weather", srgb("D8CFBA"), 0.9)
AMBER = material("farm_amber", srgb("C98A2B"), 0.9)
BRICK_PALE = material("farm_brick_pale", srgb("B58161"), 0.95)
YELLOW_TRIM = material("farm_yellow_trim", srgb("D8B02A"), 0.7)
GREEN_TRIM = material("farm_green_trim", srgb("4A6B45"), 0.7)
BLUE_TRIM = material("farm_blue_trim", srgb("3F5E80"), 0.7)
ROOF_PAN = material("farm_roof_pan", srgb("A5573A"), 0.9)
ROOF_TAR = material("farm_roof_tar", srgb("34322F"), 0.9)
COOP = material("farm_coop", srgb("8C4A3A"), 0.9)
COOP_PALE = material("farm_coop_pale", srgb("C9BFA4"), 0.9)
WIRE_NET = material("farm_wire_net", srgb("9A9A94"), 0.5, 0.4)
HEN_BROWN = material("farm_hen_brown", srgb("8A4B2A"), 0.95)
HEN_WHITE = material("farm_hen_white", srgb("E8E4DA"), 0.95)
HEN_BLACK = material("farm_hen_black", srgb("2E2A28"), 0.95)
COMB = material("farm_comb", srgb("B3262A"), 0.8)
BEAK = material("farm_beak", srgb("D8A12E"), 0.7)
CROP_SACK = material("farm_sack", srgb("B8A47C"), 1.0)
APPLE_RED = material("farm_apple_red", srgb("B22A22"), 0.6)
APPLE_GREEN = material("farm_apple_green", srgb("8FA83A"), 0.6)
CRATE = material("farm_crate", srgb("A8875A"), 0.95)
LEAF_FRUIT = [material(f"farm_fruit_leaf_{i}", srgb(c), 0.95) for i, c in enumerate(("5E7E34", "4E6E2C", "6C8A3A"))]
CART_WHEEL = material("farm_cart_wheel", srgb("5C4430"), 0.9)
CART_BED = material("farm_cart_bed", srgb("7B4A2D"), 0.9)
CART_BLUE = material("farm_cart_blue", srgb("365A7A"), 0.8)
WATER = material("farm_water", srgb("4A5E64"), 0.2)
ROPE = material("farm_rope", srgb("7A6A48"), 1.0)


# ---------------------------------------------------------------- generic helpers


def place(parts, x=0.0, y=0.0, rz=0.0, z=0.0):
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z")
    for p in parts:
        p.matrix_world = m @ p.matrix_world
    bpy.context.view_layer.update()
    return parts


def export(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    bpy.ops.object.shade_flat()
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{name}.glb"), export_format="GLB", use_selection=True, export_apply=True
    )
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"{name}: {tris} triangles")
    bpy.data.objects.remove(obj, do_unlink=True)


class Mesh:
    """Faces collected by material and turned into one object; cheap for thousands of blades."""

    def __init__(self):
        self.mats: list = []
        self.verts: list = []
        self.faces: list = []
        self.face_mat: list = []

    def add(self, mat, *points):
        if mat not in self.mats:
            self.mats.append(mat)
        base = len(self.verts)
        self.verts.extend(tuple(p) for p in points)
        self.faces.append(tuple(range(base, base + len(points))))
        self.face_mat.append(self.mats.index(mat))

    def frustum(self, mat, at, r0, r1, h, n, rot=0.0, lean=(0.0, 0.0), cap=True, squash=1.0):
        x, y, z = at
        ring0 = [
            (x + r0 * math.cos(rot + math.tau * i / n), y + r0 * squash * math.sin(rot + math.tau * i / n), z)
            for i in range(n)
        ]
        ring1 = [
            (
                x + lean[0] + r1 * math.cos(rot + math.tau * i / n),
                y + lean[1] + r1 * squash * math.sin(rot + math.tau * i / n),
                z + h,
            )
            for i in range(n)
        ]
        for i in range(n):
            j = (i + 1) % n
            self.add(mat, ring0[i], ring0[j], ring1[j], ring1[i])
        if cap:
            self.add(mat, *ring1[::-1])

    def to_object(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.update()
        for poly, mi in zip(mesh.polygons, self.face_mat):
            poly.material_index = mi
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def sphere(radius, at, mat, scale=(1, 1, 1), subdiv=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=radius, subdivisions=subdiv, location=at, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat)


def lumpy(radius, at, mat, seed, squash=1.0, bumps=0.25, subdiv=2):
    rng = random.Random(seed)
    obj = sphere(radius, at, mat, subdiv=subdiv)
    phase = [rng.uniform(0, 6.28) for _ in range(6)]
    for v in obj.data.vertices:
        n = v.co.normalized()
        w = math.sin(n.x * 5 + phase[0]) * math.sin(n.y * 4 + phase[1]) * math.sin(n.z * 6 + phase[2])
        v.co = v.co * (1 + bumps * w * 0.5 + rng.uniform(-0.04, 0.04))
        v.co.z *= squash
    return obj


def rail_x(x0, x1, y, z, h, mat, t=0.1):
    return box((abs(x1 - x0), t, h), ((x0 + x1) / 2, y, z), mat)


# ---------------------------------------------------------------- buildings


def house(w, d, eave, pitch, wall, roof, shutters=None, door=DOOR_GREEN, chimneys=(0.3,), floors=2, trim=FRAME):
    """A farmhouse with its ridge along x, a door in the middle of the front and windows round it."""
    parts = [body(w, d, eave, pitch, wall)]
    parts.append(box((w + 0.12, d + 0.12, 0.4), (0, 0, 0.2), PLINTH))
    rf, rise = gable_roof(w, d, eave, pitch, 0.4, 0.16, roof)
    parts += rf
    front = -d / 2
    parts.append(box((1.2, 0.14, 2.2), (0, front - 0.04, 1.2), door))
    parts.append(box((1.55, 0.16, 0.14), (0, front - 0.06, 2.37), trim))
    parts.append(box((1.7, 0.7, 0.14), (0, front - 0.32, 0.2), STONE_DARK))
    zs = [1.75] if floors == 1 else [1.75, eave - 1.15]
    for k, z in enumerate(zs):
        for side in (-1, 1):
            for off in (0.30, 0.68) if w > 8 else (0.5,):
                if floors == 2 and k == 0 and off == 0.30 and False:
                    continue
                x = side * w * off / 1.0 * 0.5 * 1.0
                x = side * (w / 2) * off * 1.15 if w > 8 else side * (w / 2) * off * 1.1
                parts += window(x, front, z, 0.85, 1.15, trim)
                if shutters:
                    for s in (-1, 1):
                        parts.append(box((0.42, 0.06, 1.2), (x + s * 0.7, front - 0.07, z), shutters))
    for cx in chimneys:
        cxm = cx * w / 2
        parts.append(box((0.8, 0.8, 1.7 + rise), (cxm, 0.0, eave + (rise + 1.7) / 2 - 0.15), BRICK))
        parts.append(box((0.95, 0.95, 0.16), (cxm, 0.0, eave + rise + 1.45), PLINTH))
    return parts


def red_barn(w, d, eave, wall=BARN_RED, roof=SLATE, pitch=40, door_w=4.0, trim=FRAME, battens=True):
    parts = [body(w, d, eave, pitch, wall)]
    parts.append(box((w + 0.1, d + 0.1, 0.35), (0, 0, 0.17), PLINTH))
    rf, rise = gable_roof(w, d, eave, pitch, 0.5, 0.18, roof)
    parts += rf
    front = -d / 2
    dh = min(eave - 0.4, 3.6)
    parts.append(box((door_w, 0.12, dh), (0, front - 0.04, dh / 2 + 0.2), wall))
    a = math.atan2(dh, door_w)
    for s in (a, -a):
        parts.append(box((math.hypot(door_w, dh) - 0.2, 0.1, 0.16), (0, front - 0.12, dh / 2 + 0.2), trim, rot=(0, s, 0)))
    parts.append(box((door_w + 0.2, 0.12, 0.18), (0, front - 0.12, dh + 0.25), trim))
    parts.append(box((door_w + 0.2, 0.12, 0.18), (0, front - 0.12, 0.25), trim))
    for s in (-1, 1):
        parts.append(box((0.18, 0.12, dh + 0.1), (s * (door_w / 2 + 0.05), front - 0.12, dh / 2 + 0.25), trim))
    if battens:
        n = int(w / 1.1)
        for i in range(n + 1):
            x = -w / 2 + 0.3 + i * (w - 0.6) / n
            if abs(x) < door_w / 2 + 0.3:
                continue
            parts.append(box((0.1, 0.06, eave - 0.4), (x, front - 0.02, (eave + 0.35) / 2), TIMBER_TAR if wall is not BARN_RED else BEAM))
    # ridge vent
    parts.append(box((w * 0.18, 0.5, 0.4), (0, 0, eave + rise + 0.15), roof))
    return parts


BEAM = material("farm_beam", srgb("6E2A20"), 0.9)


def silo(x, y, r, h, mat=GALVANISED):
    parts = [cylinder(r, h, (x, y, h / 2), mat, vertices=24)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r + 0.04, location=(x, y, h), segments=24, ring_count=8)
    dome = bpy.context.active_object
    dome.scale = (1, 1, 0.45)
    parts.append(finish(dome, mat))
    z = 1.8
    while z < h:
        parts.append(cylinder(r + 0.04, 0.1, (x, y, z), STEEL, vertices=24))
        z += 2.2
    parts.append(cylinder(r + 0.2, 0.3, (x, y, 0.15), PLINTH, vertices=24))
    parts.append(box((0.4, 0.4, 0.4), (x, y, h + r * 0.45), STEEL))
    return parts


def haystack_parts(r=2.2, h=3.6, seed=3):
    parts = [cylinder(r * 0.95, h * 0.45, (0, 0, h * 0.225), HAY_DARK, vertices=18, radius2=r)]
    top = lumpy(r, (0, 0, h * 0.42), HAY, seed, bumps=0.2, subdiv=3)
    top.scale = (1, 1, h * 0.55 / r)
    bpy.ops.object.select_all(action="DESELECT")
    top.select_set(True)
    bpy.context.view_layer.objects.active = top
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in list(top.data.vertices):
        if v.co.z < -h * 0.05:
            v.co.z = -h * 0.05
    parts.append(top)
    parts.append(cylinder(0.06, 1.1, (0, 0, h * 0.95 + 0.2), POLE, vertices=6))
    parts.append(cylinder(r * 0.98, 0.07, (0, 0, h * 0.38), ROPE, vertices=18))
    return parts


def cart(blue=False):
    """A hay cart, 3.6 m long, with a load of hay and its shafts resting on the ground."""
    parts = []
    bed_mat = CART_BLUE if blue else CART_BED
    parts.append(box((3.2, 1.5, 0.12), (0, 0, 0.85), bed_mat))
    for s in (-1, 1):
        parts.append(box((3.2, 0.1, 0.5), (0, s * 0.72, 1.15), bed_mat))
    parts.append(box((0.1, 1.5, 0.5), (-1.55, 0, 1.15), bed_mat))
    parts.append(box((0.1, 1.5, 0.5), (1.55, 0, 1.15), bed_mat))
    for s in (-1, 1):
        parts.append(cylinder(0.8, 0.1, (-0.2, s * 0.9, 0.8), CART_WHEEL, rot=(math.pi / 2, 0, 0), vertices=16))
        parts.append(cylinder(0.12, 0.14, (-0.2, s * 0.9, 0.8), BLACK_IRON, rot=(math.pi / 2, 0, 0), vertices=8))
        parts.append(cylinder(0.8, 0.02, (-0.2, s * 0.9, 0.8), WIRE, rot=(math.pi / 2, 0, 0), vertices=16))
    parts.append(cylinder(0.06, 2.0, (-0.2, 0, 0.8), BLACK_IRON, rot=(math.pi / 2, 0, 0), vertices=6))
    for s in (-1, 1):
        parts.append(box((2.6, 0.08, 0.1), (2.6, s * 0.5, 0.45), POLE, rot=(0, math.radians(-12), 0)))
    load = lumpy(1.45, (0, 0, 1.45), HAY, 11, bumps=0.25, subdiv=1)
    load.scale = (1.15, 0.5, 0.45)
    bpy.ops.object.select_all(action="DESELECT")
    load.select_set(True)
    bpy.context.view_layer.objects.active = load
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    parts.append(load)
    return parts


BLACK_IRON = material("farm_black_iron", srgb("26241F"), 0.6)


def gravel_yard(x0, x1, y0, y1, seed=1, extra=()):
    """A flat bed of gravel with darker patches and a few stones, lying 5 cm over the ground."""
    rng = random.Random(seed)
    parts = [box((x1 - x0, y1 - y0, 0.06), ((x0 + x1) / 2, (y0 + y1) / 2, 0.03), GRAVEL)]
    for _ in range(9):
        w, dd = rng.uniform(2, 6), rng.uniform(1.2, 3)
        x = rng.uniform(x0 + w / 2, x1 - w / 2)
        y = rng.uniform(y0 + dd / 2, y1 - dd / 2)
        parts.append(box((w, dd, 0.08), (x, y, 0.04), GRAVEL_DARK, rot=(0, 0, rng.uniform(-0.2, 0.2))))
    for _ in range(14):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        parts.append(box((rng.uniform(0.15, 0.4), rng.uniform(0.15, 0.3), 0.14), (x, y, 0.08), PEBBLE, rot=(0, 0, rng.random())))
    return parts


def crates(x, y, n=3, red=True, rot=0.0):
    parts = []
    for i in range(n):
        parts.append(box((0.9, 0.6, 0.45), (i * 0.95, 0, 0.23), CRATE))
        parts.append(box((0.8, 0.5, 0.1), (i * 0.95, 0, 0.5), APPLE_RED if (red ^ (i % 2 == 1)) else APPLE_GREEN))
    if n > 1:
        parts.append(box((0.9, 0.6, 0.45), (0.45, 0, 0.7), CRATE))
        parts.append(box((0.8, 0.5, 0.1), (0.45, 0, 0.97), APPLE_RED))
    place(parts, x, y, rot)
    return parts


def sacks(x, y, n=4):
    parts = []
    rng = random.Random(n)
    for i in range(n):
        parts.append(
            sphere(0.38, (i * 0.62 + rng.uniform(-0.05, 0.05), rng.uniform(-0.1, 0.1), 0.3), CROP_SACK, (0.7, 0.55, 0.85), 1)
        )
    place(parts, x, y)
    return parts


def well(x, y):
    parts = [cylinder(0.8, 0.9, (0, 0, 0.45), STONE_DARK, vertices=14), cylinder(0.55, 0.05, (0, 0, 0.88), WATER, vertices=14)]
    for s in (-1, 1):
        parts.append(box((0.12, 0.12, 2.0), (s * 0.78, 0, 1.6), POLE))
    gp, _ = gable_roof(1.9, 1.2, 2.5, 30, 0.2, 0.08, TILES)
    parts += gp
    parts.append(box((1.7, 0.1, 0.1), (0, 0, 2.1), POLE))
    place(parts, x, y, 0)
    return parts


def fence_run(x0, x1, y0, y1, h=1.2, post_gap=2.0):
    """Posts and two rails round a rectangle, with wire mesh between."""
    parts = []
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        n = max(1, round(L / post_gap))
        ang = math.atan2(dy, dx)
        for i in range(n):
            px, py = a[0] + dx * i / n, a[1] + dy * i / n
            parts.append(box((0.12, 0.12, h), (px, py, h / 2), TIMBER_GREY))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        parts.append(box((L, 0.06, 0.08), (mx, my, h - 0.1), TIMBER_GREY, rot=(0, 0, ang)))
        parts.append(box((L, 0.03, h * 0.5), (mx, my, h * 0.45), WIRE_NET, rot=(0, 0, ang)))
    return parts


def hen(x, y, rz, mat):
    """A hen at twice its true size: about 0.8 m long."""
    parts = [sphere(0.3, (0, 0, 0.5), mat, (1.2, 0.8, 0.95), 1)]
    parts.append(sphere(0.14, (0.3, 0, 0.84), mat, (1, 0.9, 1.1), 1))
    parts.append(box((0.22, 0.05, 0.12), (0.3, 0, 0.99), COMB))
    parts.append(box((0.12, 0.05, 0.06), (0.46, 0, 0.84), BEAK, rot=(0, 0, 0)))
    parts.append(box((0.3, 0.07, 0.35), (-0.4, 0, 0.72), mat, rot=(0, -0.7, 0)))
    for s in (-1, 1):
        parts.append(box((0.04, 0.04, 0.3), (0.0, s * 0.1, 0.15), BEAK))
    place(parts, x, y, rz)
    return parts


# ---------------------------------------------------------------- farmsteads


def farmstead_wheat():
    parts = gravel_yard(-27, 20, -7.8, 0.2, 1)
    parts += gravel_yard(7.5, 10.5, -2.6, 0.5, 2)
    parts += place(red_barn(14, 8, 4.4), -17, 1.8)
    for x in (-6.0, -2.4):
        parts += silo(x, 3.2, 1.55, 9.0)
    parts += place(house(9, 6.4, 3.6, 40, WHITEWASH, TILES, shutters=GREEN_TRIM), 9, 2.2)
    parts += place(haystack_parts(2.2, 3.8, 3), 25, 3.5)
    parts += place(haystack_parts(1.7, 3.0, 5), 29.5, 1.0)
    parts += place(cart(), 19, -4.2, 0.12)
    parts += place(stook_parts(), -24, -6.0)
    parts += place(stook_parts(), 27, -5.0, 0.4)
    export("farmstead_wheat", parts)


def crib(w=9.0, d=2.6):
    """A slatted corn crib with yellow cobs showing between the slats, on stone piers."""
    parts = []
    h = 2.5
    z0 = 0.7
    parts.append(box((w - 0.3, d - 0.3, h), (0, 0, z0 + h / 2), COB_BRIGHT))
    # cobs show as small heaps of lighter yellow
    rng = random.Random(4)
    for _ in range(14):
        parts.append(box((rng.uniform(0.5, 1.1), 0.05, 0.16), (rng.uniform(-w / 2 + 0.8, w / 2 - 0.8), -d / 2 + 0.05, rng.uniform(z0 + 0.3, z0 + h - 0.3)), YELLOW_TRIM))
    n = int(h / 0.36)
    for i in range(n):
        z = z0 + 0.18 + i * (h - 0.1) / n
        parts.append(box((w, 0.07, 0.1), (0, -d / 2 - 0.02, z), TIMBER_BROWN))
        parts.append(box((w, 0.07, 0.1), (0, d / 2 + 0.02, z), TIMBER_BROWN))
        for s in (-1, 1):
            parts.append(box((0.07, d, 0.1), (s * (w / 2 + 0.02), 0, z), TIMBER_BROWN))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box((0.2, 0.2, h + 0.2), (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), z0 + h / 2), TIMBER_BROWN))
    for x in (-w / 2 + 0.6, 0, w / 2 - 0.6):
        for sy in (-1, 1):
            parts.append(box((0.4, 0.4, 0.7), (x, sy * (d / 2 - 0.2), 0.35), STONE_DARK))
    parts.append(box((w + 0.2, d + 0.2, 0.15), (0, 0, z0 + 0.02), TIMBER_BROWN))
    rf, _ = gable_roof(w, d, z0 + h, 24, 0.6, 0.12, TIMBER_TAR)
    parts += rf
    parts.append(box((1.0, 0.06, 1.9), (-w / 4, -d / 2 - 0.05, z0 + 1.0), TIMBER_BROWN))
    parts.append(box((2.4, 1.0, 0.1), (-w / 4, -d / 2 - 1.1, 0.5), TIMBER_BROWN, rot=(0.25, 0, 0)))
    return parts


def cob_pile(x, y):
    rng = random.Random(8)
    parts = []
    for i in range(7):
        parts.append(sphere(0.55, (rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.5), 0.18), COB if i % 2 else YELLOW_TRIM, (1.3, 1, 0.5), 1))
    place(parts, x, y)
    return parts


def farmstead_maize():
    parts = gravel_yard(-24, 22, -7.8, 0.4, 5)
    parts += place(crib(10.0, 2.8), -14, 1.5)
    parts += place(crib(6.0, 2.4), -2.5, 5.0)
    parts += place(red_barn(10, 6.4, 3.8, TIMBER_NEW, TILES, 38, 3.4, trim=YELLOW_TRIM, battens=False), 24, 4.0)
    parts += place(
        house(9, 6.2, 3.5, 42, WHITEWASH, TILES, shutters=YELLOW_TRIM, door=YELLOW_TRIM, chimneys=(-0.4, 0.4)), 7, 2.4
    )
    parts += cob_pile(-8, -3.6)
    parts += cob_pile(-5, -4.6)
    parts += well(16.0, -3.6)
    parts += place(cart(True), -20, -4.2, -0.15)
    export("farmstead_maize", parts)


def clamp(length=9.0, width=3.4, height=1.7):
    """A root clamp: a long earth mound over the potatoes, with a straw ridge."""
    parts = []
    rng = random.Random(6)
    for i in range(6):
        x = -length / 2 + (i + 0.5) * length / 6
        parts.append(lumpy(width / 2, (x, 0, 0), EARTH, i + 20, squash=0.5, bumps=0.15, subdiv=2))
        parts[-1].scale = (length / 6 / (width / 2) * 0.85, 1, height / (width / 2) * 0.8)
        bpy.ops.object.select_all(action="DESELECT")
        parts[-1].select_set(True)
        bpy.context.view_layer.objects.active = parts[-1]
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        for v in parts[-1].data.vertices:
            v.co.z = max(v.co.z, -0.02)
    parts.append(box((length - 0.8, 0.5, 0.2), (0, 0, height * 0.78), STRAW, rot=(0, 0, 0)))
    parts.append(box((length + 0.4, 0.3, 0.1), (0, -width / 2 - 0.05, 0.05), EARTH_DARK))
    for _ in range(8):
        parts.append(box((rng.uniform(0.2, 0.5), 0.2, 0.12), (rng.uniform(-length / 2, length / 2), rng.uniform(-width / 2 - 0.6, -width / 2 + 0.3), 0.06), PEBBLE))
    return parts


def farmstead_potato():
    parts = gravel_yard(-30, 21, -7.8, 0.5, 7)
    parts += place(red_barn(16, 8.4, 4.0, TIMBER_GREY, ROOF_PAN, 36, 3.6, trim=TIMBER_BROWN), -20, 2.6)
    parts += place(clamp(), -2.5, -1.0)
    parts += place(clamp(7.0, 3.0, 1.5), 4.5, 5.0)
    parts += place(house(8, 6.0, 3.4, 40, BRICK_PALE, ROOF_PAN, shutters=BLUE_TRIM, door=BLUE_TRIM), 15, 2.4)
    parts += sacks(-9.0, -3.5, 5)
    parts += sacks(-11.0, -5.0, 3)
    parts += place(cart(), 25, -3.5, 0.3)
    export("farmstead_potato", parts)


def kiln(r=3.0, h=6.2, roof_h=4.4):
    """A round hop kiln: brick drum, conical roof, white cowl that turns with the wind."""
    parts = [cylinder(r, h, (0, 0, h / 2), OAST_BRICK, vertices=24)]
    parts.append(cylinder(r + 0.12, 0.5, (0, 0, 0.25), PLINTH, vertices=24))
    parts.append(cylinder(r + 0.1, 0.18, (0, 0, h * 0.62), OAST_WEATHER, vertices=24))
    parts.append(cylinder(r + 0.1, 0.18, (0, 0, h - 0.1), OAST_WEATHER, vertices=24))
    for ang in (-1.57, -2.2, -0.95):
        x, y = (r - 0.02) * math.cos(ang), (r - 0.02) * math.sin(ang)
        parts.append(box((0.5, 0.2, 0.9), (x, y, h * 0.8), GLASS, rot=(0, 0, ang + math.pi / 2)))
    parts.append(cylinder(r + 0.7, roof_h, (0, 0, h + roof_h / 2), OAST_ROOF, vertices=24, radius2=0.75))
    parts.append(cylinder(0.75, 0.9, (0, 0, h + roof_h + 0.4), OAST_WEATHER, vertices=14))
    cowl = cylinder(1.05, 1.9, (0.0, 0.0, h + roof_h + 1.5), WHITEWASH, vertices=16, radius2=0.12)
    cowl.rotation_euler = (0, math.radians(32), 0)
    cowl.location = (0.25, 0, h + roof_h + 1.6)
    parts.append(cowl)
    parts.append(box((1.5, 0.05, 0.9), (-0.9, 0, h + roof_h + 2.3), WHITEWASH))
    parts.append(cylinder(0.03, 0.8, (0.3, 0, h + roof_h + 2.9), BLACK_IRON, vertices=5))
    return parts


def farmstead_hops():
    parts = gravel_yard(-30, 22, -7.8, 0.5, 9)
    parts += place(kiln(), -24, 1.8)
    parts += place(kiln(), -17, 1.8)
    parts += place(red_barn(11, 7.2, 4.0, TIMBER_BROWN, OAST_ROOF, 38, 3.0, trim=OAST_WEATHER, battens=True), -7.5, 1.3, 0)
    parts += place(house(8.5, 6.0, 3.4, 40, OAST_BRICK, ROOF_PAN, shutters=OAST_WEATHER, door=DOOR_RED), 12, 2.6)
    parts += place(pole_stack(), 25, 3.5)
    parts += sacks(0.0, -4.4, 4)
    parts += place(cart(), 21, -4.0, 0.2)
    export("farmstead_hops", parts)


def pole_stack(n=9, h=5.0):
    """Spare hop poles stood up against each other like a tent."""
    parts = []
    for i in range(n):
        a = math.tau * i / n
        c = Vector((math.cos(a), math.sin(a), 0)) * 1.1
        tilt = math.atan2(1.1, h)
        p = cylinder(0.05, h * 1.01, (c.x * 0.5, c.y * 0.5, h / 2), POLE, vertices=6)
        p.rotation_euler = (math.sin(a) * tilt, -math.cos(a) * tilt, 0)
        p.location = (c.x * 0.5, c.y * 0.5, h / 2)
        parts.append(p)
    parts.append(cylinder(0.7, 0.1, (0, 0, 2.3), ROPE, vertices=12))
    return parts


def fruit_store(w=15.0, d=7.0):
    parts = [body(w, d, 3.2, 38, BRICK_PALE)]
    parts.append(box((w + 0.1, d + 0.1, 0.4), (0, 0, 0.2), PLINTH))
    rf, rise = gable_roof(w, d, 3.2, 38, 0.45, 0.16, TILES)
    parts += rf
    front = -d / 2
    parts.append(box((2.6, 0.14, 2.6), (-2.4, front - 0.04, 1.7), TIMBER_BROWN))
    parts.append(box((0.1, 0.16, 2.6), (-2.4, front - 0.06, 1.7), FRAME))
    parts.append(box((2.9, 0.16, 0.14), (-2.4, front - 0.06, 3.05), FRAME))
    for i in range(5):
        parts.append(box((0.5, 0.05, 1.0), (1.8 + i * 1.25, front - 0.02, 1.9), TIMBER_TAR))
        for k in range(4):
            parts.append(box((0.62, 0.07, 0.07), (1.8 + i * 1.25, front - 0.05, 1.5 + k * 0.25), FRAME))
    parts.append(box((w * 0.3, 1.1, 0.5), (0, 0, 3.2 + rise + 0.2), TIMBER_TAR))
    gb, _ = gable_roof(w * 0.3, 1.1, 3.2 + rise + 0.4, 30, 0.15, 0.08, TILES)
    parts += gb
    parts.append(box((0.8, 0.8, 1.2 + rise), (w * 0.3, 0, 3.2 + (rise + 1.2) / 2 - 0.1), BRICK))
    return parts


def ladder(x, y, h=4.0, ang=0.0):
    parts = []
    for s in (-1, 1):
        r = box((0.06, 0.05, h), (s * 0.25, 0, h / 2), POLE)
        parts.append(r)
    for i in range(10):
        parts.append(box((0.5, 0.05, 0.05), (0, 0, 0.3 + i * h / 10.5), POLE))
    for p in parts:
        p.rotation_euler = (0, 0, 0)
    tilt = math.radians(14)
    m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(-tilt, 4, "X")
    for p in parts:
        p.matrix_world = m @ p.matrix_world
    return parts


def farmstead_orchard():
    parts = gravel_yard(-27, 24, -7.8, 0.5, 11)
    parts += place(fruit_store(), -15, 1.9)
    parts += crates(-4.2, -3.8, 3, True, 0.1)
    parts += crates(-1.5, -5.2, 2, False, -0.1)
    parts += place(house(9.0, 6.4, 3.8, 42, WHITEWASH, TILES, shutters=GREEN_TRIM, door=DOOR_RED, chimneys=(-0.45,)), 9, 2.4)
    parts += well(20, -2.6)
    parts += place(barrel_stack(), 18.5, 5.0)
    parts += ladder(-22.5, -1.55, 3.6)
    parts += place(cart(True), -20, -4.2, 0.35)
    export("farmstead_orchard", parts)


def barrel_stack():
    parts = []
    for i in range(3):
        parts.append(cylinder(0.45, 0.9, (i * 0.95, 0, 0.45), TIMBER_BROWN, vertices=12))
        parts.append(cylinder(0.465, 0.07, (i * 0.95, 0, 0.2), BLACK_IRON, vertices=12))
        parts.append(cylinder(0.465, 0.07, (i * 0.95, 0, 0.7), BLACK_IRON, vertices=12))
    parts.append(cylinder(0.45, 0.9, (0.48, 0, 1.3), TIMBER_BROWN, vertices=12))
    return parts


def hen_house():
    """A hen house on stilts: a plank box on four posts with a ramp, nest box and a pitched roof."""
    parts = []
    z0 = 0.9
    parts.append(box((3.6, 2.6, 2.0), (0, 0, z0 + 1.0), COOP))
    rf, rise = gable_roof(3.6, 2.6, z0 + 2.0, 26, 0.4, 0.1, ROOF_TAR)
    parts += rf
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box((0.16, 0.16, z0 + 0.1), (sx * 1.55, sy * 1.0, (z0 + 0.1) / 2), TIMBER_BROWN))
    parts.append(box((3.8, 2.8, 0.1), (0, 0, z0), TIMBER_BROWN))
    for i in range(9):
        parts.append(box((0.07, 0.04, 1.9), (-1.6 + i * 0.4, -1.32, z0 + 1.0), BEAM))
    parts.append(box((0.7, 0.05, 0.8), (0.6, -1.33, z0 + 0.75), COOP_PALE))
    parts.append(box((0.5, 0.06, 0.4), (-0.9, -1.33, z0 + 1.35), GLASS))
    ramp = box((0.5, 1.8, 0.05), (0.6, -2.1, z0 / 2 + 0.05), TIMBER_NEW, rot=(math.atan2(z0, 1.8) * -1, 0, 0))
    ramp.rotation_euler = (math.atan2(z0, 1.8) * 1.0, 0, 0)
    parts.append(ramp)
    for i in range(5):
        parts.append(box((0.5, 0.04, 0.05), (0.6, -1.5 - i * 0.32, z0 - 0.1 - i * 0.14 + 0.2), TIMBER_BROWN))
    parts.append(box((1.1, 0.8, 0.9), (2.3, 0, z0 + 1.1), COOP))
    nest, _ = gable_roof(1.1, 0.8, z0 + 1.55, 10, 0.1, 0.06, ROOF_TAR)
    parts += nest
    return parts


def farmstead_chicken():
    parts = [box((30.5, 13.2, 0.05), (-1.5, -0.4, 0.025), DIRT)]
    parts += place(hen_house(), -6.5, 1.5)
    parts += fence_run(-16.5, 13.5, -7.0, 6.2, 1.2, 2.0)
    parts += place(red_barn(7.0, 5.0, 2.6, TIMBER_GREY, ROOF_TAR, 30, 2.2, trim=TIMBER_BROWN, battens=True), -26.0, 0.0)
    parts += place(feed_shed(), 24.0, 3.0)
    rng = random.Random(14)
    spec = [HEN_BROWN, HEN_WHITE, HEN_BLACK, HEN_BROWN, HEN_WHITE, HEN_BROWN]
    for i in range(13):
        parts += hen(rng.uniform(-14, 11), rng.uniform(-6.0, 4.5), rng.uniform(0, math.tau), spec[i % len(spec)])
    parts += place(trough(), 3.0, -2.6)
    parts += place(trough(), 8.0, 1.0, 1.0)
    parts += place(cart(), 31.0, -4.5, 0.25)
    export("farmstead_chicken", parts)


def feed_shed():
    parts = [body(5.4, 4.0, 2.4, 30, TIMBER_NEW), box((5.5, 4.1, 0.2), (0, 0, 0.1), PLINTH)]
    rf, _ = gable_roof(5.4, 4.0, 2.4, 30, 0.35, 0.1, ROOF_TAR)
    parts += rf
    parts.append(box((1.1, 0.1, 1.9), (-1.0, -2.04, 1.15), TIMBER_BROWN))
    parts += window(1.3, -2.0, 1.4, 0.8, 0.8, FRAME)
    return parts


def trough():
    return [box((1.8, 0.4, 0.18), (0, 0, 0.3), TIMBER_BROWN), box((0.1, 0.1, 0.3), (-0.7, 0, 0.15), TIMBER_BROWN), box((0.1, 0.1, 0.3), (0.7, 0, 0.15), TIMBER_BROWN)]


# ---------------------------------------------------------------- crop rows


def ridge_strip(m, mat, length, half_w, base, hfn, n, ear_mat=None, ear_h=0.0, rng=None, shoulder=0.0):
    xs = [-length / 2 + length * i / n for i in range(n + 1)]
    hs = [hfn(i) for i in range(n + 1)]
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        y0 = rng.uniform(-0.06, 0.06) if rng else 0.0
        y1 = rng.uniform(-0.06, 0.06) if rng else 0.0
        a0, a1 = (x0, -half_w, base), (x1, -half_w, base)
        b0, b1 = (x1, half_w, base), (x0, half_w, base)
        r0, r1 = (x0, y0, hs[i]), (x1, y1, hs[i + 1])
        m.add(mat, a0, a1, r1, r0)
        m.add(mat, r0, r1, b0, b1)
    m.add(mat, (xs[0], -half_w, base), (xs[0], 0, hs[0]), (xs[0], half_w, base))
    m.add(mat, (xs[-1], half_w, base), (xs[-1], 0, hs[-1]), (xs[-1], -half_w, base))


def row_wheat():
    rng = random.Random(1)
    m = Mesh()
    n = 30
    ridge_strip(m, GOLD, 10.0, 0.36, 0.0, lambda i: 0.8 + 0.16 * (i % 2) + rng.uniform(-0.05, 0.08), n, rng=rng)
    for i in range(n):
        x = -5 + 10 * (i + rng.uniform(0.3, 0.7)) / n
        y = rng.uniform(-0.12, 0.12)
        z = 0.94 + rng.uniform(-0.05, 0.08)
        lean = (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04))
        m.frustum(GOLD_EAR, (x, y, z), 0.06, 0.0, 0.22, 3, rng.random(), lean, cap=False)
    export("row_wheat", [m.to_object("row_wheat")])


def row_maize():
    rng = random.Random(2)
    m = Mesh()
    n = 15
    for i in range(n):
        x = -5 + 10 * (i + 0.5) / n
        y = rng.uniform(-0.1, 0.1)
        h = 2.3 + rng.uniform(-0.2, 0.15)
        lean = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
        m.frustum(MAIZE_GREEN, (x, y, 0), 0.06, 0.035, h, 3, rng.random(), lean, cap=False)
        base_a = rng.random() * math.tau
        for k, (z, ln) in enumerate(((0.5, 0.8), (1.0, 0.9), (1.5, 0.8), (1.95, 0.6))):
            a = base_a + k * 1.9 + rng.uniform(-0.3, 0.3)
            ux, uy = math.cos(a), math.sin(a)
            px, py = -uy, ux
            w = 0.12
            s = (x + lean[0] * z / h, y + lean[1] * z / h, z)
            mid = (s[0] + ux * ln * 0.5, s[1] + uy * ln * 0.5, z + 0.2)
            tip = (s[0] + ux * ln, s[1] + uy * ln, z - 0.25)
            mat = MAIZE_LIGHT if k % 2 else MAIZE_GREEN
            m.add(mat, (s[0] - px * 0.02, s[1] - py * 0.02, s[2]), (s[0] + px * 0.02, s[1] + py * 0.02, s[2]),
                  (mid[0] + px * w, mid[1] + py * w, mid[2]), (mid[0] - px * w, mid[1] - py * w, mid[2]))
            m.add(mat, (mid[0] + px * w, mid[1] + py * w, mid[2]), (mid[0] - px * w, mid[1] - py * w, mid[2]), tip)
        top = (x + lean[0], y + lean[1], h)
        a = rng.random() * math.tau
        for da in (0, math.pi / 2):
            ux, uy = math.cos(a + da) * 0.07, math.sin(a + da) * 0.07
            m.add(TASSEL, (top[0] - ux, top[1] - uy, top[2] - 0.1), (top[0] + ux, top[1] + uy, top[2] - 0.1), (top[0], top[1], top[2] + 0.35))
        m.frustum(COB, (x + 0.07, y + 0.05, 1.25), 0.06, 0.035, 0.26, 3, 0.3, (0.0, 0.0), cap=False)
    export("row_maize", [m.to_object("row_maize")])


def row_potato():
    rng = random.Random(3)
    m = Mesh()
    L = 10.0
    prof = [(-0.42, 0.0), (-0.2, 0.26), (0.2, 0.26), (0.42, 0.0)]
    for (ya, za), (yb, zb) in zip(prof, prof[1:]):
        m.add(EARTH, (-L / 2, ya, za), (L / 2, ya, za), (L / 2, yb, zb), (-L / 2, yb, zb))
    n = 17
    for i in range(n):
        x = -5 + 10 * (i + 0.5) / n
        y = rng.uniform(-0.04, 0.04)
        r = rng.uniform(0.3, 0.38)
        mat = POTATO_GREEN if i % 3 else POTATO_LIGHT
        m.frustum(mat, (x, y, 0.22), r, r * 0.45, rng.uniform(0.3, 0.4), 5, rng.random(), (0, 0), squash=1.0)
        m.frustum(POTATO_LIGHT, (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.08, 0.08), 0.5), r * 0.5, 0.04, 0.2, 4, rng.random(), cap=False)
    export("row_potato", [m.to_object("row_potato")])


def row_hops():
    rng = random.Random(4)
    m = Mesh()
    xs = [-4.0, -2.0, 0.0, 2.0, 4.0]
    zs = [0.1, 0.8, 1.7, 2.6, 3.5, 4.3, 4.9]
    base_r = [0.3, 0.42, 0.45, 0.45, 0.43, 0.4, 0.28]
    for x in xs:
        m.frustum(POLE, (x, 0, 0), 0.06, 0.04, 5.0, 4, 0.0, cap=False)
        k = rng.random() * 6
        rings = []
        for i, (z, r) in enumerate(zip(zs, base_r)):
            rr = r * rng.uniform(0.85, 1.15)
            rot = k + i * 0.7
            cx, cy = rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)
            rings.append([(x + cx + rr * math.cos(rot + math.tau * j / 5), cy + rr * math.sin(rot + math.tau * j / 5), z) for j in range(5)])
        for i in range(len(rings) - 1):
            mat = HOP_GREEN if i % 2 == 0 else HOP_CONE if i == 3 else HOP_GREEN
            for j in range(5):
                q = (j + 1) % 5
                m.add(HOP_CONE if (i + j) % 5 == 0 else HOP_GREEN, rings[i][j], rings[i][q], rings[i + 1][q], rings[i + 1][j])
        m.add(HOP_GREEN, *rings[-1][::-1])
    for (x0, x1) in zip(xs, xs[1:]):
        m.add(WIRE, (x0, -0.02, 4.95), (x1, -0.02, 4.95), (x1, 0.02, 4.98), (x0, 0.02, 4.98))
    export("row_hops", [m.to_object("row_hops")])


def row_beet():
    rng = random.Random(5)
    m = Mesh()
    L = 10.0
    prof = [(-0.3, 0.0), (-0.15, 0.1), (0.15, 0.1), (0.3, 0.0)]
    for (ya, za), (yb, zb) in zip(prof, prof[1:]):
        m.add(EARTH, (-L / 2, ya, za), (L / 2, ya, za), (L / 2, yb, zb), (-L / 2, yb, zb))
    n = 18
    for i in range(n):
        x = -5 + 10 * (i + 0.5) / n
        y = rng.uniform(-0.04, 0.04)
        a0 = rng.random() * math.tau
        m.frustum(BEET_RED, (x, y, 0.08), 0.06, 0.04, 0.1, 4, a0, cap=False)
        for k in range(4):
            a = a0 + k * math.tau / 4 + rng.uniform(-0.3, 0.3)
            ux, uy = math.cos(a), math.sin(a)
            px, py = -uy, ux
            ln = rng.uniform(0.34, 0.45)
            w = 0.13
            b = (x + ux * 0.05, y + uy * 0.05, 0.2)
            mid = (x + ux * ln * 0.6, y + uy * ln * 0.6, 0.36)
            tip = (x + ux * ln, y + uy * ln, 0.3)
            mat = BEET_GREEN if k % 2 else POTATO_LIGHT
            m.add(mat, (b[0] - px * 0.03, b[1] - py * 0.03, b[2]), (b[0] + px * 0.03, b[1] + py * 0.03, b[2]),
                  (mid[0] + px * w, mid[1] + py * w, mid[2]), (mid[0] - px * w, mid[1] - py * w, mid[2]))
            m.add(mat, (mid[0] + px * w, mid[1] + py * w, mid[2]), (mid[0] - px * w, mid[1] - py * w, mid[2]), tip)
    export("row_beet", [m.to_object("row_beet")])


def row_flax():
    rng = random.Random(6)
    m = Mesh()
    n = 24
    ridge_strip(m, FLAX_GREEN, 10.0, 0.26, 0.0, lambda i: 0.8 + 0.06 * (i % 2) + rng.uniform(-0.03, 0.03), n, rng=rng)
    for i in range(n * 2):
        x = -5 + 10 * (i + rng.uniform(0.2, 0.8)) / (n * 2)
        y = rng.uniform(-0.14, 0.14)
        z = 0.8 + rng.uniform(-0.1, 0.08) - abs(y) * 0.7
        m.frustum(FLAX_BLUE, (x, y, z), 0.08, 0.0, 0.07, 3, rng.random(), cap=False)
    export("row_flax", [m.to_object("row_flax")])


# ---------------------------------------------------------------- extras


def stook_parts():
    rng = random.Random(7)
    parts = []
    n = 8
    for i in range(n):
        a = math.tau * i / n
        base = Vector((math.cos(a), math.sin(a), 0)) * 0.34
        sheaf = cylinder(0.17, 1.15, (0, 0, 0.55), HAY if i % 2 else STRAW, vertices=7, radius2=0.07)
        tilt = math.atan2(0.3, 1.1)
        sheaf.rotation_euler = (math.sin(a) * tilt, -math.cos(a) * tilt, 0)
        sheaf.location = (base.x * 0.85, base.y * 0.85, 0.57)
        parts.append(sheaf)
        parts.append(cylinder(0.19, 0.06, (base.x * 0.95, base.y * 0.95, 0.35), ROPE, vertices=8))
        parts[-1].location = (base.x * 0.98, base.y * 0.98, 0.34)
        ear = cylinder(0.08, 0.2, (0, 0, 0), GOLD_EAR, vertices=5, radius2=0.02)
        ear.location = (base.x * 0.35 + rng.uniform(-0.03, 0.03), base.y * 0.35, 1.1)
        parts.append(ear)
    cap = cylinder(0.62, 0.55, (0, 0, 1.2), HAY_DARK, vertices=10, radius2=0.04)
    parts.append(cap)
    return parts


def stook():
    export("stook", stook_parts())


def haystack():
    export("haystack", haystack_parts(2.2, 3.8, 3))


def fruit_tree():
    """A fruit tree about 4 m high: forked trunk, three clumps of leaf and a few red and yellow fruit."""
    rng = random.Random(9)
    parts = [cylinder(0.2, 1.5, (0, 0, 0.75), BARK, vertices=8, radius2=0.14)]
    for s in (-1, 1):
        br = cylinder(0.07, 1.4, (s * 0.35, 0, 1.9), BARK, vertices=6)
        br.rotation_euler = (0, s * 0.45, 0)
        parts.append(br)
    centre = Vector((0, 0, 2.7))
    pos = []
    for i in range(6):
        a = math.tau * i / 6 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.7, 1.1)
        off = Vector((math.cos(a) * r, math.sin(a) * r, rng.uniform(-0.4, 0.6)))
        parts.append(lumpy(rng.uniform(0.9, 1.15), centre + off, LEAF_FRUIT[i % 3], 40 + i, squash=0.8, bumps=0.3, subdiv=2))
        pos.append(off)
    parts.append(lumpy(1.1, centre + Vector((0, 0, 0.5)), LEAF_FRUIT[0], 50, squash=0.85, subdiv=2))
    for i in range(14):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(1.2, 1.7)
        z = rng.uniform(1.9, 3.5)
        parts.append(sphere(0.1, (math.cos(a) * r, math.sin(a) * r * 0.9, z), APPLE_RED if i % 3 else APPLE_GREEN, subdiv=1))
    export("fruit_tree", parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    for fn in (
        farmstead_wheat,
        farmstead_maize,
        farmstead_potato,
        farmstead_hops,
        farmstead_orchard,
        farmstead_chicken,
        row_wheat,
        row_maize,
        row_potato,
        row_hops,
        row_beet,
        row_flax,
        stook,
        haystack,
        fruit_tree,
    ):
        fn()
        clear()


if __name__ == "__main__":
    main()
