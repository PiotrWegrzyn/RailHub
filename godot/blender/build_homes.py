"""Builds the trial's three homes in true metres: a village house of 1850, a Krakow tenement of
about 1890 and a slender Art Deco skyscraper of the 1920s.

Run: blender -b --factory-startup --python godot/blender/build_homes.py -- OUT_DIR

Same conventions as build_models.py: the front faces -y, z is up, the origin is the middle of the
footprint on the ground.
"""

import math
import random
import sys
from contextlib import contextmanager
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import clear, export, material, srgb  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1])


def lamp(name, hex_colour, strength):
    mat = material(name, srgb(hex_colour), 0.4)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*srgb(hex_colour), 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


class Build:
    """Collects boxes, prisms and cylinders per material and turns them into one object each."""

    def __init__(self):
        self.parts: dict = {}
        self.tf = Matrix.Identity(4)

    @contextmanager
    def spun(self, degrees):
        before = self.tf
        self.tf = Matrix.Rotation(math.radians(degrees), 4, "Z") @ before
        try:
            yield
        finally:
            self.tf = before

    def _add(self, mat, verts, faces):
        vs, fs = self.parts.setdefault(mat, ([], []))
        base = len(vs)
        vs.extend(self.tf @ Vector(v) for v in verts)
        fs.extend(tuple(base + i for i in f) for f in faces)

    def box(self, size, at, mat, rot=(0, 0, 0)):
        sx, sy, sz = (s / 2 for s in size)
        local = [(x * sx, y * sy, z * sz) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        m = Matrix.Translation(at) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y")
        m = m @ Matrix.Rotation(rot[0], 4, "X")
        verts = [m @ Vector(v) for v in local]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self._add(mat, verts, faces)

    def extrude(self, pts3_front, delta, mat):
        n = len(pts3_front)
        verts = list(pts3_front) + [tuple(Vector(p) + Vector(delta)) for p in pts3_front]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self._add(mat, verts, faces)

    def poly_z(self, pts, z0, z1, mat):
        self.extrude([(x, y, z0) for x, y in pts], (0, 0, z1 - z0), mat)

    def prof_x(self, pts_yz, x0, x1, mat):
        self.extrude([(x0, y, z) for y, z in pts_yz], (x1 - x0, 0, 0), mat)

    def prof_y(self, pts_xz, y0, y1, mat):
        self.extrude([(x, y0, z) for x, z in pts_xz], (0, y1 - y0, 0), mat)

    def cyl(self, radius, depth, at, mat, axis="z", n=16, radius2=None):
        radius2 = radius if radius2 is None else radius2
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        verts = [(c * radius, s * radius, -depth / 2) for c, s in ring]
        verts += [(c * radius2, s * radius2, depth / 2) for c, s in ring]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        turn = {"z": Matrix.Identity(3), "y": Matrix.Rotation(math.pi / 2, 3, "X"), "x": Matrix.Rotation(math.pi / 2, 3, "Y")}
        verts = [turn[axis] @ Vector(v) + Vector(at) for v in verts]
        self._add(mat, verts, faces)

    def finish(self, name):
        objs = []
        for mat, (vs, fs) in self.parts.items():
            mesh = bpy.data.meshes.new(name)
            bm = bmesh.new()
            bv = [bm.verts.new(v) for v in vs]
            for f in fs:
                bm.faces.new([bv[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(mat)
            objs.append(obj)
        return objs


# Materials shared by the homes.
WHITEWASH = material("home_whitewash", srgb("E4DCC8"), 0.95)
DAMP = material("home_damp", srgb("B9B1A0"), 0.98)
STONE = material("home_stone", srgb("7C766B"), 0.95)
GREY_ROOF = material("home_roof_grey", srgb("6A6E72"), 0.9)
GREY_ROOF_DARK = material("home_roof_grey_dark", srgb("585C60"), 0.9)
BRICK = material("home_brick", srgb("8E4B36"), 0.95)
SOOT = material("home_soot", srgb("5A4238"), 0.95)
WOOD_GREEN = material("home_shutter", srgb("3C5A3E"), 0.7)
WOOD_BROWN = material("home_door", srgb("5A3A24"), 0.7)
WOOD_DARK = material("home_wood_dark", srgb("3A2718"), 0.75)
FRAME = material("home_frame", srgb("EFEAE0"), 0.7)
GLASS = material("home_glass", srgb("27343C"), 0.2)
IRON = material("home_iron", srgb("26262A"), 0.5, 0.5)
GLASS_LIT = lamp("home_glass_lit", "F2B45A", 1.1)


def roof_slopes(b, width, depth, eave, pitch, ov_x, ov_y, thick, mat, course_mat=None, course=0.4):
    """Two slopes over a ridge along x, with an overhang past the gables and the eaves."""
    p = math.radians(pitch)
    up = (depth / 2) / math.cos(p)
    down = ov_y / math.cos(p)
    length = width + 2 * ov_x
    for s in (-1, 1):
        eave_pt = Vector((0, s * depth / 2, eave))
        t = Vector((0, -s * math.cos(p), math.sin(p)))
        n = Vector((0, s * math.sin(p), math.cos(p)))
        centre = eave_pt + t * ((up - down) / 2) + n * thick / 2
        b.box((length, up + down, thick), centre, mat, rot=(-s * p, 0, 0))
        if course_mat:
            k = -down + course
            while k < up - 0.1:
                at = eave_pt + t * k + n * (thick + 0.012)
                b.box((length, 0.05, 0.025), at, course_mat, rot=(-s * p, 0, 0))
                k += course
    top = eave + depth / 2 * math.tan(p)
    b.box((length, 0.34, 0.14), (0, 0, top + 0.02), course_mat or mat, rot=(0, 0, 0))
    return top


def gabled_walls(b, width, depth, eave, pitch, mat):
    top = eave + depth / 2 * math.tan(math.radians(pitch))
    profile = [(-depth / 2, 0), (depth / 2, 0), (depth / 2, eave), (0, top), (-depth / 2, eave)]
    b.prof_x(profile, -width / 2, width / 2, mat)
    return top


def chimney(b, x, y, z0, z1, w, d, mat, cap_mat):
    b.box((w, d, z1 - z0), (x, y, (z0 + z1) / 2), mat)
    b.box((w + 0.16, d + 0.16, 0.14), (x, y, z1 + 0.04), cap_mat)
    b.box((w + 0.08, d + 0.08, 0.12), (x, y, z1 - 0.3), cap_mat)
    for dx in (-w / 4, w / 4):
        b.cyl(0.11, 0.35, (x + dx, y, z1 + 0.28), SOOT, n=8)


def house():
    """A whitewashed village house of 1850, 9 by 7 m: one storey under a tall grey roof with an
    attic, a chimney on the ridge, shuttered windows and a door with two steps."""
    w, d, eave, pitch = 9.0, 7.0, 3.1, 50
    b = Build()
    top = gabled_walls(b, w, d, eave, pitch, WHITEWASH)
    b.box((w + 0.08, d + 0.08, 0.5), (0, 0, 0.25), STONE)
    b.box((w + 0.04, d + 0.04, 0.5), (0, 0, 0.75), DAMP)
    roof_slopes(b, w, d, eave, pitch, 0.35, 0.45, 0.14, GREY_ROOF, GREY_ROOF_DARK, 0.38)
    chimney(b, 2.6, 0.0, top - 1.2, top + 1.2, 0.85, 0.85, BRICK, STONE)
    front = -d / 2

    def casement(x, zc, w_, h_, y0, shutters):
        b.box((w_ + 0.24, 0.1, h_ + 0.24), (x, y0 - 0.03, zc), FRAME)
        b.box((w_, 0.05, h_), (x, y0 - 0.1, zc), GLASS)
        b.box((w_, 0.06, 0.04), (x, y0 - 0.12, zc), FRAME)
        b.box((0.04, 0.06, h_), (x, y0 - 0.12, zc), FRAME)
        b.box((w_ + 0.34, 0.2, 0.07), (x, y0 - 0.1, zc - h_ / 2 - 0.15), STONE)
        if shutters:
            for sx in (-1, 1):
                sx_at = x + sx * (w_ / 2 + 0.12 + 0.25)
                b.box((0.5, 0.04, h_ + 0.12), (sx_at, y0 - 0.06, zc), WOOD_GREEN)
                for k in (-0.3, 0, 0.3):
                    b.box((0.4, 0.045, 0.03), (sx_at, y0 - 0.075, zc + k * h_), WOOD_DARK)

    for x in (-2.9, 2.9):
        casement(x, 1.95, 0.9, 1.2, front, True)
    b.box((1.0, 0.1, 2.15), (0, front - 0.02, 0.5 + 1.075), WOOD_BROWN)
    for k in (-0.25, 0.25):
        b.box((0.03, 0.12, 2.0), (k, front - 0.04, 1.6), WOOD_DARK)
    b.box((1.3, 0.14, 0.14), (0, front - 0.04, 2.8), FRAME)
    for sx in (-1, 1):
        b.box((0.14, 0.12, 2.3), (sx * 0.62, front - 0.04, 1.65), FRAME)
    b.box((1.5, 0.5, 0.2), (0, front - 0.25, 0.4), STONE)
    b.box((1.8, 0.9, 0.2), (0, front - 0.6, 0.2), STONE)
    b.box((1.5, 0.6, 0.06), (0, front - 0.45, 3.0), GREY_ROOF_DARK, rot=(math.radians(14), 0, 0))
    for sx in (-1, 1):
        b.box((0.07, 0.6, 0.07), (sx * 0.7, front - 0.35, 2.85), WOOD_DARK)
    with b.spun(180):
        for x in (-2.4, 0.0, 2.4):
            casement(x, 1.95, 0.9, 1.2, front, x != 0.0)
    for k in (90, 270):
        with b.spun(k):
            casement(0, eave + 0.95, 0.75, 0.95, -w / 2, False)
    for k in (90, 270):
        with b.spun(k):
            casement(-1.8, 1.95, 0.9, 1.2, -w / 2, True)
    export("home_house", b.finish("home_house"))


# ------------------------------------------------------------------------------------------------
# The Krakow tenement

PLASTER = material("kam_plaster", srgb("E1C58C"), 0.95)
PLASTER_G = material("kam_ground", srgb("BBA583"), 0.95)
TRIM = material("kam_trim", srgb("F0E8D6"), 0.9)
TRIM_SHADOW = material("kam_trim_dark", srgb("D2C6AE"), 0.9)
BLUE_ROOF = material("kam_roof", srgb("5C6C80"), 0.85)
BLUE_ROOF_DARK = material("kam_roof_dark", srgb("4C5B6D"), 0.85)
FASCIA_GREEN = material("kam_fascia_green", srgb("2F4B3A"), 0.7)
FASCIA_RED = material("kam_fascia_red", srgb("7E2E28"), 0.7)
FASCIA_BLUE = material("kam_fascia_blue", srgb("2D3F5C"), 0.7)
AWNING_STRIPE = material("kam_awning", srgb("A8453A"), 0.85)
GLASS_SHOP = lamp("kam_shop_glass", "F2C47C", 0.9)


def tenement():
    """A Krakow kamienica of about 1890, 14 by 12 m: a ground floor of shops either side of an
    arched gate, three floors of windows under cornices, a balcony over the gate, a deep cornice
    and a blue-grey roof with three dormers."""
    w, d = 14.0, 12.0
    floors = [(4.2, 3.7), (7.9, 3.6), (11.5, 3.4)]
    eave, pitch = 15.0, 32
    b = Build()
    top = gabled_walls(b, w, d, eave, pitch, PLASTER)
    b.box((w + 0.04, d + 0.04, 4.2), (0, 0, 2.1), PLASTER_G)
    b.box((w + 0.12, d + 0.12, 0.6), (0, 0, 0.3), STONE)
    roof_slopes(b, w, d, eave, pitch, 0.15, 0.12, 0.16, BLUE_ROOF, BLUE_ROOF_DARK, 0.45)
    for x in (-4.6, 4.6):
        chimney(b, x, 0.0, top - 1.5, top + 1.5, 1.0, 1.0, BRICK, STONE)

    def window(x, zc, w_, h_, d_, style):
        """A window of two sashes with a transom, sunk behind a plaster surround."""
        b.box((w_ - 0.1, 0.05, h_ - 0.1), (x, -d_ - 0.06, zc), GLASS)
        b.box((w_, 0.06, 0.06), (x, -d_ - 0.1, zc + h_ * 0.2), TRIM)
        b.box((0.05, 0.06, h_), (x, -d_ - 0.1, zc), TRIM)
        b.box((w_, 0.06, 0.05), (x, -d_ - 0.1, zc - h_ / 2 + 0.02), TRIM)
        for sx in (-1, 1):
            b.box((0.16, 0.15, h_ + 0.1), (x + sx * (w_ / 2 + 0.08), -d_ - 0.06, zc), TRIM)
        b.box((w_ + 0.34, 0.2, 0.12), (x, -d_ - 0.12, zc - h_ / 2 - 0.1), TRIM)
        zt = zc + h_ / 2
        if style == "triangle":
            b.box((w_ + 0.5, 0.24, 0.16), (x, -d_ - 0.1, zt + 0.15), TRIM)
            b.prof_y([(-w_ / 2 - 0.35, 0), (w_ / 2 + 0.35, 0), (0, 0.5)], -d_ - 0.2, -d_ - 0.01, TRIM)
        elif style == "hood":
            b.box((w_ + 0.6, 0.3, 0.14), (x, -d_ - 0.15, zt + 0.2), TRIM)
            b.box((w_ + 0.4, 0.22, 0.2), (x, -d_ - 0.1, zt + 0.07), TRIM_SHADOW)
            for sx in (-1, 1):
                b.box((0.14, 0.2, 0.3), (x + sx * (w_ / 2 + 0.12), -d_ - 0.12, zt - 0.1), TRIM)
        else:
            b.box((w_ + 0.5, 0.2, 0.22), (x, -d_ - 0.08, zt + 0.15), TRIM)
            b.box((0.22, 0.24, 0.3), (x, -d_ - 0.1, zt + 0.2), TRIM_SHADOW)

    styles = {0: "triangle", 1: "hood", 2: "plain"}
    axes = [-5.4, -2.7, 0.0, 2.7, 5.4]
    f = -d / 2
    for i, (z_f, h_f) in enumerate(floors):
        for j, x in enumerate(axes):
            st = styles[i]
            if i == 0 and j % 2:
                st = "hood"
            tall = i == 0 and j in (1, 2, 3)
            if i == 1 and j == 2:
                tall = True
            if tall:
                window(x, z_f + 1.35, 1.2, 2.4, -f, st)
            else:
                window(x, z_f + 0.9 + 0.825, 1.2, 1.65, -f, st)
    for z in (4.2, 7.9, 11.5):
        b.box((w + 0.3, 0.4, 0.32), (0, f - 0.1, z - 0.1), TRIM)
        b.box((w + 0.3, 0.12, 0.12), (0, f - 0.25, z + 0.1), TRIM_SHADOW)
    for sx in (-1, 1):
        b.box((0.55, 0.14, 15.0 - 4.2), (sx * 6.75, f - 0.04, 4.2 + (15.0 - 4.2) / 2), TRIM)
        for z in range(5, 15, 2):
            b.box((0.62, 0.17, 0.9), (sx * 6.75, f - 0.05, z), TRIM_SHADOW)
    # rustication of the ground floor between the openings
    for z in [0.6 + 0.55 * k for k in range(6)]:
        for lo, hi in ((-6.95, -6.0), (-4.45, -3.65), (-1.75, -1.3 - 0.1), (1.4, 1.75), (3.65, 4.45), (6.0, 6.95)):
            if hi - lo > 0.2:
                b.box((hi - lo, 0.06, 0.05), ((lo + hi) / 2, f - 0.01, z), TRIM_SHADOW)
    # the arched gate
    b.box((3.0, 0.12, 2.0), (0, f - 0.04, 0.6 + 1.0), TRIM)
    b.cyl(1.5, 0.12, (0, f - 0.04, 2.6), TRIM, axis="y", n=24)
    b.box((2.5, 0.12, 2.05), (0, f - 0.1, 0.6 + 1.025), WOOD_BROWN)
    b.cyl(1.25, 0.12, (0, f - 0.1, 2.65), WOOD_BROWN, axis="y", n=24)
    for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        b.box((0.04, 0.14, 2.4 if abs(k) < 0.9 else 1.9), (k, f - 0.12, 1.8 if abs(k) < 0.9 else 1.55), WOOD_DARK)
    b.box((0.4, 0.2, 0.5), (0, f - 0.1, 3.95), TRIM_SHADOW)
    b.box((3.4, 0.1, 0.25), (0, f - 0.06, 0.62), STONE)
    # shop fronts and doors
    for sx in (-1, 1):
        x = sx * 2.7
        b.box((2.4, 0.12, 3.0), (x, f - 0.04, 0.6 + 1.5), TRIM)
        b.box((2.0, 0.06, 2.4), (x, f - 0.1, 2.1), GLASS_SHOP)
        for k in (-0.5, 0.5):
            b.box((0.05, 0.08, 2.4), (x + k, f - 0.12, 2.1), FRAME)
        b.box((2.0, 0.08, 0.05), (x, f - 0.12, 2.5), FRAME)
        b.box((2.0, 0.1, 0.9), (x, f - 0.08, 1.05), WOOD_DARK)
        b.box((2.5, 0.14, 0.55), (x, f - 0.12, 3.5), FASCIA_GREEN if sx < 0 else FASCIA_RED)
        b.box((2.6, 0.9, 0.06), (x, f - 0.55, 3.3), AWNING_STRIPE, rot=(math.radians(-28), 0, 0))
        for k in range(-2, 3):
            b.box((0.02, 0.9, 0.07), (x + k * 0.5, f - 0.55, 3.31), TRIM, rot=(math.radians(-28), 0, 0))
        door_x = sx * 5.4
        b.box((1.5, 0.12, 3.0), (door_x, f - 0.04, 2.1), TRIM)
        b.box((1.1, 0.08, 2.3), (door_x, f - 0.1, 0.6 + 1.15), FASCIA_BLUE if sx > 0 else WOOD_BROWN)
        b.box((0.7, 0.05, 1.0), (door_x, f - 0.15, 2.0), GLASS)
        b.box((1.1, 0.06, 0.5), (door_x, f - 0.11, 3.1), GLASS_SHOP)
        b.box((1.5, 0.14, 0.4), (door_x, f - 0.12, 3.75), FASCIA_BLUE if sx < 0 else FASCIA_GREEN)
        b.box((1.5, 0.3, 0.14), (door_x, f - 0.15, 0.68), STONE)
    # balconies with iron rails
    def balcony(width, deep, z, bars):
        b.box((width, deep, 0.16), (0, f - deep / 2 - 0.05, z - 0.08), TRIM)
        for k in range(3):
            b.box((0.18, deep * 0.8, 0.5), (-width / 2 + 0.4 + k * (width - 0.8) / 2, f - deep * 0.45, z - 0.4), TRIM_SHADOW)
        y = f - deep - 0.02
        b.box((width, 0.06, 0.06), (0, y, z + 0.95), IRON)
        b.box((width, 0.04, 0.05), (0, y, z + 0.1), IRON)
        n = int(width / 0.15)
        for k in range(n + 1):
            b.box((0.025, 0.025, 0.9), (-width / 2 + k * width / n, y, z + 0.5), IRON)
        for sx in (-1, 1):
            x = sx * (width / 2 - 0.02)
            b.box((0.06, deep, 0.06), (x, f - deep / 2 - 0.03, z + 0.95), IRON)
            for k in range(1, int(deep / 0.15)):
                b.box((0.025, 0.025, 0.9), (x, f - 0.05 - k * 0.15, z + 0.5), IRON)

    balcony(5.4, 1.0, 4.2, True)
    balcony(1.9, 0.8, 7.9, True)
    # cornice
    b.box((w + 1.2, 0.8, 0.34), (0, f - 0.3, 14.78), TRIM)
    b.box((w + 0.5, 0.5, 0.22), (0, f - 0.15, 14.4), TRIM_SHADOW)
    b.box((w + 0.2, 0.2, 0.7), (0, f - 0.08, 14.0), TRIM)
    for k in range(int(w / 0.45)):
        b.box((0.24, 0.3, 0.2), (-w / 2 + 0.3 + k * 0.45, f - 0.4, 14.5), TRIM)
    for sx in (-1, 1):
        b.box((0.8, d + 0.6, 0.34), (sx * (w / 2 + 0.2), 0, 14.78), TRIM)
        b.box((0.5, d, 0.22), (sx * (w / 2 + 0.05), 0, 14.4), TRIM_SHADOW)
    b.box((w + 1.2, 0.8, 0.34), (0, -f + 0.3, 14.78), TRIM)
    # rear and sides
    with b.spun(180):
        for i, (z_f, h_f) in enumerate(floors):
            for x in axes:
                window(x, z_f + 0.9 + 0.825, 1.2, 1.65, d / 2, "plain" if i != 1 else "hood")
        for x in (-5.4, 0, 5.4):
            window(x, 2.2, 1.2, 1.6, d / 2, "plain")
    for k in (90, 270):
        with b.spun(k):
            for i, (z_f, h_f) in enumerate(floors):
                for x in (-3.6, 0.0, 3.6):
                    window(x, z_f + 0.9 + 0.825, 1.2, 1.65, w / 2, "plain")
            for x in (-3.6, 3.6):
                window(x, 2.2, 1.2, 1.6, w / 2, "plain")
    # dormers
    p = math.radians(pitch)
    for x in (-2.7, 0.0, 2.7):
        y_front = -3.9
        z_surface = eave + (d / 2 + y_front) * math.tan(p)
        b.box((1.7, 2.2, 1.7), (x, y_front + 1.1, z_surface + 0.5), PLASTER)
        b.prof_y(
            [(x - 1.0, z_surface + 1.35), (x + 1.0, z_surface + 1.35), (x, z_surface + 2.2)], y_front - 0.25, y_front + 2.0, BLUE_ROOF
        )
        zc = z_surface + 0.55
        b.box((1.2, 0.08, 1.2), (x, y_front - 0.02, zc), TRIM)
        b.box((1.0, 0.05, 1.0), (x, y_front - 0.06, zc), GLASS)
        b.box((1.0, 0.06, 0.05), (x, y_front - 0.08, zc), TRIM)
        b.box((0.05, 0.06, 1.0), (x, y_front - 0.08, zc), TRIM)
    export("home_tenement", b.finish("home_tenement"))


# ------------------------------------------------------------------------------------------------
# The Art Deco skyscraper

BLACK_BRICK = material("deco_brick", srgb("4A3F3A"), 0.9)
BRICK_PIER = material("deco_pier", srgb("655850"), 0.9)
GRANITE = material("deco_granite", srgb("2E2A29"), 0.45)
GILT = material("deco_gilt", srgb("D9A93C"), 0.35, 0.75)
GILT_DEEP = material("deco_gilt_deep", srgb("A87A28"), 0.4, 0.7)
GILT_GLOW = lamp("deco_gilt_glow", "FFB65A", 2.4)
DECK = material("deco_deck", srgb("6C6862"), 0.95)
GLASS_DARK = material("deco_glass", srgb("2D3840"), 0.2)
GLASS_WARM = lamp("deco_glass_lit", "F2B45A", 1.1)

# (half width, bottom, top, cut corner, floors)
TIERS = [
    (11.2, 14.0, 52.0, 1.6, 10),
    (9.0, 52.0, 84.0, 1.4, 8),
    (6.8, 84.0, 108.0, 1.2, 6),
]


def octagon(h, c):
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]


def gilt_cap(b, x, y, z, size, high):
    for wide, lo, hi, mat in ((1.0, 0.0, 0.5, GILT), (0.72, 0.5, 0.82, GILT_DEEP), (0.42, 0.82, 1.0, GILT)):
        b.box((size * wide, size * wide, (hi - lo) * high), (x, y, z + (lo + hi) / 2 * high), mat)


def deco_tier(b, rng, h, z0, z1, cut, floors, last):
    b.poly_z(octagon(h, cut), z0, z1, BLACK_BRICK)
    b.poly_z(octagon(h - 0.1, cut), z1, z1 + 0.14, DECK)
    storey = (z1 - z0) / floors
    span = 2 * (h - cut)
    bays = max(3, round(span / 3.1))
    pitch = span / bays
    for k in range(4):
        with b.spun(k * 90):
            f = -h
            for i in range(bays):
                u = -span / 2 + (i + 0.5) * pitch
                for fl in range(floors):
                    zb = z0 + fl * storey
                    lit = rng.random() < 0.32
                    b.box((pitch - 1.3, 0.14, storey - 1.6), (u, f - 0.02, zb + 0.9 + (storey - 1.6) / 2), GLASS_WARM if lit else GLASS_DARK)
                    b.box((pitch - 1.0, 0.06, 0.12), (u, f - 0.05, zb + 0.82), BRICK_PIER)
            for i in range(bays + 1):
                u = -span / 2 + i * pitch
                width = 0.9 if 0 < i < bays else 0.5
                b.box((width, 0.7, z1 - z0 + 0.5), (u - (0.25 if i == bays else -0.25 if i == 0 else 0), f - 0.15, (z0 + z1) / 2 + 0.25), BRICK_PIER)
                if not last:
                    gilt_cap(b, u, f - 0.15, z1 + 0.5, 0.95, 1.2)
            b.box((span + 1.8, 0.9, 0.5), (0, f - 0.2, z1 - 0.1), GILT)
            b.box((span + 1.6, 0.5, 0.25), (0, f - 0.1, z1 - 1.1), GILT_DEEP)
        with b.spun(k * 90 + 45):
            dist = (2 * h - cut) / math.sqrt(2)
            length = cut * math.sqrt(2)
            b.box((length + 0.4, 0.5, 0.5), (0, -dist - 0.1, z1 - 0.1), GILT)
            b.box((0.7, 0.5, z1 - z0 + 0.3), (0, -dist - 0.1, (z0 + z1) / 2 + 0.15), BRICK_PIER)


def skyscraper():
    """A slender Art Deco tower of black brick and gilt, 25 by 25 m at its foot and about 140 m high:
    a granite foot with arched lit doorways, three setbacks of piers between narrow windows with a
    gilt parapet on each, an arched top and a gilt crown with four turrets and a spire."""
    rng = random.Random(1924)
    b = Build()
    foot_h, foot = 12.5, 14.0
    b.poly_z(octagon(foot_h, 1.0), 0, foot, GRANITE)
    for k in range(4):
        with b.spun(k * 90):
            f = -foot_h
            span = 2 * foot_h - 2.0
            for i in range(3):
                u = (i - 1) * 7.0
                b.box((4.6, 0.3, 9.2), (u, f - 0.1, 4.6), GILT_DEEP)
                b.cyl(2.3, 0.3, (u, f - 0.1, 9.2), GILT_DEEP, axis="y", n=24)
                b.box((4.0, 0.3, 8.9), (u, f - 0.25, 4.45), GLASS_WARM)
                b.cyl(2.0, 0.3, (u, f - 0.25, 8.9), GLASS_WARM, axis="y", n=24)
                for m in (-1.0, 0.0, 1.0):
                    b.box((0.1, 0.34, 9.0), (u + m, f - 0.3, 4.5), GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 3.5), GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 6.3), GILT)
                b.box((5.2, 0.5, 0.8), (u, f - 0.15, 0.4), GRANITE)
            for u in (-10.5, -3.5, 3.5, 10.5):
                b.box((0.9, 0.6, foot - 0.6), (u, f - 0.15, (foot - 0.6) / 2), BRICK_PIER)
            for i in range(-3, 4):
                for z in (10.2, 11.7):
                    lit = rng.random() < 0.4
                    b.box((1.6, 0.12, 1.0), (i * 3.0, f - 0.03, z + 0.5), GLASS_WARM if lit else GLASS_DARK) if abs(i * 3.0) < span / 2 - 1 else None
            b.box((span + 2, 1.0, 0.7), (0, f - 0.25, foot - 0.45), GILT)
            b.box((span + 1.6, 0.5, 0.3), (0, f - 0.1, foot - 1.4), GILT_DEEP)
        b.box((7.0, 3.0, 0.3), (0, -foot_h - 1.5, 0.15), STONE) if k == 0 else None
    b.box((6.2, 1.0, 0.18), (0, -foot_h - 0.5, 0.45), STONE)
    b.box((7.2, 1.6, 0.18), (0, -foot_h - 1.1, 0.09), STONE)
    for i, (h, z0, z1, cut, floors) in enumerate(TIERS):
        deco_tier(b, rng, h, z0, z1, cut, floors, False)
    # arched top
    h, z0, z1, cut = 4.6, 108.0, 120.0, 1.0
    b.poly_z(octagon(h, cut), z0, z1, BLACK_BRICK)
    b.poly_z(octagon(h - 0.1, cut), z1, z1 + 0.14, DECK)
    for k in range(4):
        with b.spun(k * 90):
            f = -h
            span = 2 * (h - cut)
            for i in range(3):
                u = -span / 2 + (i + 0.5) * span / 3
                b.box((1.5, 0.2, 7.0), (u, f - 0.04, z0 + 4.0), GILT_GLOW)
                b.cyl(0.75, 0.2, (u, f - 0.04, z0 + 7.5), GILT_GLOW, axis="y", n=16)
            for i in range(4):
                u = -span / 2 + i * span / 3
                b.box((0.5, 0.6, 12.5), (u, f - 0.15, z0 + 6.25), BRICK_PIER)
                gilt_cap(b, u, f - 0.15, z1 + 0.4, 0.8, 1.3)
            b.box((span + 1.2, 0.8, 0.5), (0, f - 0.2, z1 - 0.1), GILT)
    # crown
    z = z1 + 0.14
    for u in (-3.5, 3.5):
        for v in (-3.5, 3.5):
            b.box((1.0, 1.0, 2.6), (u, v, z + 1.3), BRICK_PIER)
            b.box((1.3, 1.3, 0.4), (u, v, z + 2.8), GILT)
            gilt_cap(b, u, v, z + 3.0, 1.0, 1.6)
    b.poly_z(octagon(3.0, 1.0), z, z + 6.4, GILT)
    for k in range(4):
        with b.spun(k * 90):
            for u in (-1.5, 0.0, 1.5):
                b.box((0.8, 0.15, 4.0), (u, -3.05, z + 3.3), GILT_GLOW)
                b.cyl(0.3, 0.15, (u, -3.05, z + 5.3), GILT_GLOW, axis="y", n=12)
            b.box((7.4, 1.0, 0.4), (0, -3.0, z + 6.2), GILT_DEEP)
    top = z + 6.4
    b.poly_z(octagon(2.4, 0.8), top, top + 1.6, GILT_DEEP)
    b.poly_z(octagon(1.5, 0.5), top + 1.6, top + 2.8, GILT)
    b.cyl(0.55, 4.0, (0, 0, top + 4.8), GILT, radius2=0.1, n=12)
    b.cyl(0.07, 5.0, (0, 0, top + 9.5), GILT, n=6)
    export("home_skyscraper", b.finish("home_skyscraper"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    house()
    tenement()
    skyscraper()


if __name__ == "__main__":
    main()
