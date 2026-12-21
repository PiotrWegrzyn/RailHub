"""Six steam engines with their tenders and four cars of their era, in true metres.

Run: blender -b --factory-startup --python godot/blender/build_trains.py -- OUT_DIR

Length along x with the front (chimney end) at +x, -y towards the viewer, z up, rail top at z = 0,
the origin in the middle of the vehicle over its buffers.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import build_models as bm  # noqa: E402
from build_models import BEAM_RED, BLACK, BRASS, COAL, COPPER, GLASS, GOLD, STEEL, TEAK, material, srgb  # noqa: E402

OUT = bm.OUT
G = 0.7175  # half the distance between the wheel centres
ROD_Y = 0.93  # the plane of outside rods and cylinders

SMOKE = material("smoke_black", srgb("1E1E1F"), 0.75)
IRON = material("iron_grey", srgb("3A3B3D"), 0.6, 0.3)
WOOD_DARK = material("wood_dark", srgb("5A3A22"), 0.7)
LOG = material("log", srgb("8A6A44"), 0.9)
LOG_END = material("log_end", srgb("B79A6B"), 0.9)
GEN_RED = material("general_red", srgb("B22E22"), 0.5)
GEN_CAB = material("general_cab", srgb("B02C1E"), 0.5)
GEN_TENDER = material("general_tender", srgb("1D1D1F"), 0.4)
GEN_BLACK = material("general_black", srgb("19191B"), 0.32)
GEN_PLATE = material("general_plate", srgb("4A2A1A"), 0.5)
LNWR_BLACK = material("lnwr_black", srgb("232325"), 0.55)
LNWR_GREEN = material("lnwr_green", srgb("2B5E38"), 0.5)
LNWR_RED = material("lnwr_red", srgb("A8342A"), 0.6)
MET_OLIVE = material("met_olive", srgb("56652B"), 0.55)
MIDLAND_RED = material("midland_red", srgb("7D1D26"), 0.5)
MIDLAND_VERM = material("midland_vermilion", srgb("D9501E"), 0.55)
CONS_BLACK = material("cons_black", srgb("1F1D1B"), 0.6)
CONS_WALNUT = material("cons_walnut", srgb("5C3A24"), 0.6)
CONS_SILVER = material("cons_silver", srgb("A6A9AB"), 0.35, 0.5)
CONS_MAROON = material("cons_maroon", srgb("6A1E2A"), 0.7)
CONS_PLATE = material("cons_plate", srgb("2E2A27"), 0.6)
CONS_RED = material("cons_red", srgb("C4381F"), 0.5)
GNR_GREEN = material("gnr_green", srgb("669628"), 0.45)
GNR_BROWN = material("gnr_brown", srgb("4E2A1E"), 0.6)
GNR_VERM = material("gnr_vermilion", srgb("C9401F"), 0.55)
GNR_DARK = material("gnr_dark", srgb("2F4A2A"), 0.6)
COACH_YELLOW = material("coach_yellow", srgb("C8963A"), 0.6)
COACH_ROOF = material("coach_roof", srgb("6A665E"), 0.9)
COACH_BROWN = material("coach_brown", srgb("5A3A24"), 0.6)
WAGON_BROWN = material("wagon_brown", srgb("6F5A46"), 0.95)
WAGON_GREY = material("wagon_grey", srgb("7A766E"), 0.95)
VAN_RED = material("van_red", srgb("8A4A38"), 0.95)
PLANK = material("plank", srgb("8A7660"), 0.95)
BRAKE_GREY = material("brake_grey", srgb("6C6C66"), 0.95)
WHITE = material("white_lettering", srgb("E4DCC8"), 0.7)

PARTS: list = []


def text(body, size, at, mat, rot=(math.pi / 2, 0, 0)):
    """Lettering as a low-poly mesh (bm.text with its curves cut to two segments)."""
    bpy.ops.object.text_add(location=at, rotation=rot)
    obj = bpy.context.active_object
    obj.data.body = body
    obj.data.size = size
    obj.data.extrude = 0.012
    obj.data.resolution_u = 2
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    bpy.ops.object.convert(target="MESH")
    return bm.finish(bpy.context.active_object, mat)


def letters(body, size, x, z, y_face, mat, sides=(-1, 1)):
    """Real lettering on a flat side: reads left to right on both sides of the vehicle."""
    for s in sides:
        o = text(body, size, (x, s * (abs(y_face) + 0.012), z), mat, rot=(math.pi / 2, 0, 0 if s < 0 else math.pi))
        PARTS.append(o)


def ends(body, size, x, z, mat, sign=1):
    """Lettering on a face looking along x (an end plate), centred across."""
    o = text(body, size, (x, 0, z), mat, rot=(math.pi / 2, 0, sign * math.pi / 2))
    PARTS.append(o)


def add(obj):
    PARTS.append(obj)
    return obj


def B(size, at, mat, rot=(0, 0, 0)):
    return add(bm.box(size, at, mat, rot))


def hx(r, x0, x1, y, z, mat, v=36, r2=None):
    """A cylinder along x from x0 to x1; r2, if given, is the radius at x1."""
    return add(bm.cylinder(r, x1 - x0, ((x0 + x1) / 2, y, z), mat, rot=(0, math.pi / 2, 0), vertices=v, radius2=r2))


def hy(r, y0, y1, x, z, mat, v=24):
    return add(bm.cylinder(r, y1 - y0, (x, (y0 + y1) / 2, z), mat, rot=(math.pi / 2, 0, 0), vertices=v))


def vz(r, z0, z1, x, y, mat, v=24, r2=None):
    return add(bm.cylinder(r, z1 - z0, (x, y, (z0 + z1) / 2), mat, vertices=v, radius2=r2))


def sph(r, at, mat, scale=(1, 1, 1), seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=at, segments=seg, ring_count=max(8, seg // 2))
    o = bpy.context.active_object
    o.scale = scale
    return add(bm.finish(o, mat))


def tube(p1, p2, r, mat, v=12):
    a, b = Vector(p1), Vector(p2)
    d = b - a
    o = bm.cylinder(r, d.length, tuple((a + b) / 2), mat, vertices=v)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    return add(o)


def rod(p1, p2, y, mat, h=0.07, t=0.035):
    """A flat rod between two (x, z) points in the plane y."""
    dx, dz = p2[0] - p1[0], p2[1] - p1[1]
    return B((math.hypot(dx, dz) + h, t, h), ((p1[0] + p2[0]) / 2, y, (p1[1] + p2[1]) / 2), mat, rot=(0, -math.atan2(dz, dx), 0))


def _mesh_obj(bmesh_, mat, name="part"):
    bmesh.ops.recalc_face_normals(bmesh_, faces=bmesh_.faces[:])
    mesh = bpy.data.meshes.new(name)
    bmesh_.to_mesh(mesh)
    bmesh_.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return add(bm.finish(obj, mat))


def extrude(pts, axis, off, depth, mat):
    """A polygon of (u, v) points pushed along its third axis; axis "y" takes (x, z), "x" takes (y, z)."""
    b = bmesh.new()

    def at(u, v, w):
        return (u, w, v) if axis == "y" else (w, u, v)

    f = [b.verts.new(at(u, v, off)) for u, v in pts]
    k = [b.verts.new(at(u, v, off + depth)) for u, v in pts]
    n = len(pts)
    b.faces.new(f)
    b.faces.new(k)
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((f[i], f[j], k[j], k[i]))
    return _mesh_obj(b, mat)


def ring(x, z, ro, ri, y0, w, mat, n=24):
    """An annulus in the xz plane about (x, z), spanning y0 to y0 + w."""
    b = bmesh.new()
    rows = []
    for y in (y0, y0 + w):
        outer = [b.verts.new((x + ro * math.cos(a), y, z + ro * math.sin(a))) for a in [i * math.tau / n for i in range(n)]]
        inner = [b.verts.new((x + ri * math.cos(a), y, z + ri * math.sin(a))) for a in [i * math.tau / n for i in range(n)]]
        rows.append((outer, inner))
    (o0, i0), (o1, i1) = rows
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((o0[i], o0[j], o1[j], o1[i]))
        b.faces.new((i0[i], i0[j], i1[j], i1[i]))
        b.faces.new((o0[i], o0[j], i0[j], i0[i]))
        b.faces.new((o1[i], o1[j], i1[j], i1[i]))
    return _mesh_obj(b, mat, "ring")


def arc_pts(cx, cz, r, a0, a1, n=16):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def arcband(cx, cz, r_in, r_out, a0, a1, y0, depth, mat, n=16):
    pts = arc_pts(cx, cz, r_out, a0, a1, n) + arc_pts(cx, cz, r_in, a1, a0, n)
    return extrude(pts, "y", y0, depth, mat)


def disc_segment(cx, cz, r, y0, depth, mat, a0=0.0, a1=math.pi, n=18):
    return extrude(arc_pts(cx, cz, r, a0, a1, n), "y", y0, depth, mat)


def roof_arc(x0, x1, half_w, z0, rise, thick, mat, overhang=0.0):
    """A curved roof running along x, springing from z0 at +-half_w, rising by rise."""
    n = 14
    outer = [(half_w * math.cos(math.pi * i / n), z0 + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inner = [((half_w - 0.02) * math.cos(math.pi * i / n), z0 - thick + (rise) * math.sin(math.pi * i / n)) for i in range(n, -1, -1)]
    return extrude(outer + inner, "x", x0 - overhang, x1 - x0 + 2 * overhang, mat)


def wheelset(x, R, mat, spokes=12, cr=0.0, phase=0.0, cw=False, tyre=STEEL, boss=None, flange=True):
    """Both wheels and the axle at x; returns the crank pin positions {-1: (x, z), 1: (x, z)}."""
    pins = {}
    boss = boss or max(0.08, R * 0.14)
    for s in (-1, 1):
        y = s * G
        ring(x, R, R, R - 0.075, y - 0.065, 0.13, tyre)
        if flange:
            y_in = y - s * 0.065
            ring(x, R, R + 0.03, R - 0.03, min(y_in, y_in - s * 0.03), 0.03, tyre)
        ring(x, R, R - 0.075, R - 0.105, y - 0.04, 0.08, mat)
        for k in range(spokes // 2):
            a = k * math.pi / (spokes // 2) + 0.2
            B((0.05, 0.065, 2 * (R - 0.09)), (x, y, R), mat, rot=(0, a, 0))
        hy(boss, y - 0.1, y + 0.1, x, R, mat, v=16)
        a_pin = phase + (0 if s < 0 else math.pi / 2)
        if cw:
            arcband(x, R, R * 0.3, R - 0.1, a_pin + math.pi - 0.85, a_pin + math.pi + 0.85, y - 0.035, 0.07, mat)
        if cr:
            px, pz = x + cr * math.cos(a_pin), R + cr * math.sin(a_pin)
            pins[s] = (px, pz)
            hy(0.045, y, s * ROD_Y + s * 0.03, px, pz, STEEL, v=10)
    hy(min(0.07, R * 0.12), -G, G, x, R, STEEL, v=12)
    return pins


def coupling_rods(pin_sets, mat=STEEL):
    for s in (-1, 1):
        pts = [p[s] for p in pin_sets]
        for a, b in zip(pts, pts[1:]):
            rod(a, b, s * ROD_Y, mat, h=0.075, t=0.035)
        for px, pz in pts:
            hy(0.06, s * ROD_Y - 0.03, s * ROD_Y + 0.03, px, pz, mat, v=12)


def outside_cylinder(pin_sets, zc, length, mat, rod_len, chest=True):
    """Outside cylinders ahead of the leading coupled wheel's pin, with slide bars and the connecting rod."""
    for s in (-1, 1):
        px, pz = pin_sets[0][s]
        xc = px + math.sqrt(rod_len**2 - (pz - zc) ** 2)
        rod((px, pz), (xc, zc), s * ROD_Y, STEEL, h=0.085, t=0.04)
        B((0.16, 0.08, 0.16), (xc, s * ROD_Y, zc), STEEL)
        for dz in (-0.07, 0.07):
            B((0.7, 0.025, 0.03), (xc + 0.2, s * ROD_Y, zc + dz), STEEL)
        hx(0.03, xc, xc + 0.5, s * ROD_Y, zc, STEEL, v=10)
        x0, x1 = xc + 0.5, xc + 0.5 + length
        hx(0.17, x0, x1, s * ROD_Y, zc, mat, v=24)
        for xx in (x0, x1 - 0.03):
            hx(0.19, xx, xx + 0.03, s * ROD_Y, zc, mat, v=24)
        if chest:
            B((length * 0.8, 0.2, 0.2), ((x0 + x1) / 2, s * ROD_Y, zc + 0.26), mat)
            hx(0.1, x0 + 0.06, x1 - 0.06, s * ROD_Y, zc + 0.26, mat, v=16)


def buffers(tip, d, z, beam_mat, w=2.2, spacing=0.865, beam_h=0.3, beam_t=0.2, hook=True):
    """A buffer beam with two sprung buffers whose faces reach tip; d is +1 at the front and -1 behind."""
    bx = tip - d * (beam_t / 2 + 0.5)
    B((beam_t, w, beam_h), (bx, 0, z), beam_mat)
    for s in (-1, 1):
        a, b = bx + d * beam_t / 2, bx + d * (beam_t / 2 + 0.44)
        hx(0.085, min(a, b), max(a, b), s * spacing, z, IRON, v=14)
        c = bx + d * (beam_t / 2 + 0.44)
        hx(0.135, min(c, c + d * 0.06), max(c, c + d * 0.06), s * spacing, z, STEEL, v=20)
    if hook:
        B((0.3, 0.07, 0.07), (bx + d * 0.24, 0, z - 0.02), IRON)
        hy(0.07, -0.025, 0.025, bx + d * 0.4, z - 0.02, IRON, v=12)


def smokebox_door(x, z, r, d=1, mat=SMOKE):
    """A domed door with a ring, hinge straps and a central handle on a smokebox front at x."""
    add(bm.cylinder(r * 0.98, 0.07, (x + d * 0.02, 0, z), mat, rot=(0, d * math.pi / 2, 0), vertices=36, radius2=r * 0.72))
    hx(r * 1.01, min(x - 0.02, x - 0.02 + d * 0.0), x + 0.03, 0, z, mat)
    for dz in (-0.28 * r, 0.28 * r):
        B((0.04, r * 1.6, 0.05), (x + d * 0.06, 0, z + dz), IRON)
    hx(0.035, x + d * 0.05, x + d * 0.14, 0, z, STEEL, v=10)
    B((0.04, 0.3, 0.04), (x + d * 0.14, 0, z), STEEL)


def lamp_iron(x, z, d=1):
    B((0.06, 0.08, 0.12), (x, 0, z), IRON)


def boiler_bands(xs, z, r, mat, w=0.06):
    for x in xs:
        hx(r + 0.015, x - w / 2, x + w / 2, 0, z, mat, v=28)


def finish_model(name, flip=False):
    bpy.context.view_layer.update()
    xs = [(o.matrix_world @ Vector(c)).x for o in PARTS for c in o.bound_box]
    mid = (min(xs) + max(xs)) / 2
    for o in PARTS:
        o.location.x -= mid
    bpy.context.view_layer.update()
    bm.export(name, list(PARTS))
    PARTS.clear()
    return name


def safety_valves(x, z, base_mat=BRASS):
    vz(0.15, z, z + 0.18, x, 0, base_mat, v=24)
    for dy in (-0.09, 0.09):
        vz(0.045, z + 0.18, z + 0.42, x, dy, base_mat, v=14)
        sph(0.06, (x, dy, z + 0.43), base_mat, seg=12)
    B((0.75, 0.04, 0.03), (x, 0, z + 0.3), STEEL)


def bell(x, z, mat=BRASS):
    vz(0.02, z, z + 0.3, x, -0.1, IRON, v=8)
    vz(0.02, z, z + 0.3, x, 0.1, IRON, v=8)
    B((0.04, 0.26, 0.04), (x, 0, z + 0.3), IRON)
    add(bm.cylinder(0.16, 0.24, (x, 0, z + 0.17), mat, vertices=18, radius2=0.07))


def cordwood(x0, x1, z0, rows, ylen, mat=LOG, end=LOG_END, r=0.075):
    """Split logs lying along y in ranks, their ends towards the viewer."""
    dx = r * 2.02
    n = int((x1 - x0) / dx)
    for row in range(rows):
        off = r if row % 2 else 0
        for i in range(n - (1 if row % 2 else 0)):
            x = x0 + r + off + i * dx
            z = z0 + r + row * dx * 0.88
            hy(r, -ylen / 2, ylen / 2, x, z, mat, v=6)
            hy(r * 0.8, -ylen / 2 - 0.004, -ylen / 2 + 0.002, x, z, end, v=6)


def coal_heap(x0, x1, y_half, z_base, height, seed, n=70):
    import random

    rng = random.Random(seed)
    for _ in range(n):
        x = rng.uniform(x0, x1)
        y = rng.uniform(-y_half, y_half)
        fx = 1 - abs((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2
        fy = 1 - abs(y / y_half) ** 2
        top = z_base + height * max(0.0, min(fx, fy)) ** 0.6
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rng.uniform(0.08, 0.17), subdivisions=1, location=(x, y, top))
        add(bm.finish(bpy.context.active_object, COAL))
    B(((x1 - x0), 2 * y_half, 0.1), ((x0 + x1) / 2, 0, z_base - 0.04), COAL)


def window(x, y, z, w, h, d=1, axis="y"):
    """A dark glass pane in a wall, on the face at y (axis y) or x (axis x)."""
    if axis == "y":
        B((w, 0.03, h), (x, y, z), GLASS)
        B((w + 0.1, 0.02, 0.05), (x, y - 0.005 * d, z + h / 2 + 0.02), IRON)
    else:
        B((0.03, w, h), (x, y, z), GLASS)


def bogie_wheels(x_list, R, mat):
    for x in x_list:
        wheelset(x, R, mat, spokes=10, boss=0.07)


# ---------------------------------------------------------------- 1. The General (W&A 4-4-0, 1855)


def general():
    """The Western & Atlantic's General, a Rogers 4-4-0 as at Kennesaw, 9.8 m with her pilot.

    Measured from the game's approved drawing (runda-4: seven photos solved, 15.3 m with the tender, 5 ft drivers
    2.083 m apart, engine wheelbase 6.25 m): black boiler and smokebox, red cab, roof, pilot and wheels, a funnel stack,
    a headlight box with a gilt 3, brass domes, a bell and the GENERAL plate.
    """
    blk, cab, gold, red = GEN_BLACK, GEN_CAB, GOLD, GEN_RED
    fz = 1.5
    xd1, xd2 = -0.2, -0.2 - 2.083
    # footplate, frames and the red slatted pilot
    B((8.9, 2.0, 0.1), (0.1, 0, fz - 0.05), IRON)
    for s in (-1, 1):
        B((6.8, 0.06, 0.4), (0.9, s * 0.58, 1.2), BLACK)
        B((8.9, 0.04, 0.05), (0.1, s * 1.0, fz - 0.02), gold)
    B((0.24, 2.0, 0.34), (4.45, 0, 1.2), red)
    for s in (-1, 1):
        B((0.1, 0.08, 0.2), (4.6, s * 0.8, 1.2), BLACK)
    for k in range(-5, 6):
        y1 = k * 0.17
        tube((5.35, y1 * 0.12, 0.5), (4.5, y1, 1.0), 0.035, red, v=8)
    B((0.05, 0.3, 0.06), (5.1, 0, 0.62), red)
    B((0.06, 1.2, 0.07), (4.85, 0, 0.78), red)
    B((0.06, 1.9, 0.07), (4.62, 0, 0.98), red)
    B((0.1, 0.2, 0.2), (4.75, 0, 0.75), BLACK)
    # bogie and drivers
    bogie_wheels([3.97, 2.7], 0.38, blk)
    for s in (-1, 1):
        B((1.5, 0.06, 0.16), (3.33, s * 0.6, 0.9), BLACK)
    B((0.2, 1.2, 0.2), (3.33, 0, 0.95), BLACK)
    p1 = wheelset(xd1, 0.76, red, spokes=14, cr=0.28, phase=-0.55, cw=True, boss=0.14)
    p2 = wheelset(xd2, 0.76, red, spokes=14, cr=0.28, phase=-0.55, cw=True, boss=0.14)
    coupling_rods([p1, p2])
    outside_cylinder([p1], 1.08, 0.72, BLACK, 2.0)
    # saddle and smokebox
    B((0.9, 1.1, 0.5), (3.0, 0, fz + 0.1), BLACK)
    cz, r = 1.98, 0.54
    hx(0.6, 2.45, 3.62, 0, cz, SMOKE, v=40)
    hx(0.62, 3.56, 3.65, 0, cz, SMOKE, v=40)
    smokebox_door(3.63, cz, 0.56)
    vz(0.2, cz + 0.02, cz + 0.1, 3.7, 0, gold, v=24)
    hx(0.19, 3.7, 3.73, 0, cz, WHITE, v=24)
    ends("3", 0.26, 3.745, cz - 0.02, BLACK)
    # boiler in black with brass bands and a gilt-edged plate, firebox
    hx(r, -1.0, 2.45, 0, cz, blk, v=40)
    boiler_bands([2.35, 1.5, 0.6, -0.3], cz, r, BRASS, 0.05)
    hx(0.66, -2.0, -0.95, 0, cz + 0.05, blk, v=40)
    boiler_bands([-1.0, -1.95], cz + 0.05, 0.66, BRASS, 0.05)
    for s in (-1, 1):
        B((1.25, 0.03, 0.24), (-0.55, s * 0.5, cz + 0.2), GEN_PLATE)
        B((1.3, 0.025, 0.02), (-0.55, s * 0.512, cz + 0.33), gold)
        B((1.3, 0.025, 0.02), (-0.55, s * 0.512, cz + 0.07), gold)
    letters("GENERAL", 0.17, -0.55, cz + 0.2, 0.5, gold)
    # handrails
    for s in (-1, 1):
        hx(0.014, -0.9, 3.2, s * 0.62, cz + 0.42, BRASS, v=6)
        for x in (-0.9, 0.7, 2.3, 3.2):
            vz(0.012, cz + 0.2, cz + 0.42, x, s * 0.62, BRASS, v=6)
    # domes: the big brass steam dome and a black sand dome with a brass cap
    vz(0.3, cz + r - 0.1, cz + r + 0.5, -0.35, 0, BRASS, v=24, r2=0.26)
    sph(0.27, (-0.35, 0, cz + r + 0.5), BRASS, (1, 1, 0.8))
    vz(0.02, cz + r + 0.6, cz + r + 0.85, -0.35, 0, BRASS, v=8)
    sph(0.05, (-0.35, 0, cz + r + 0.87), BRASS, seg=10)
    vz(0.19, cz + r - 0.08, cz + r + 0.35, 1.25, 0, BLACK, v=18, r2=0.16)
    sph(0.17, (1.25, 0, cz + r + 0.35), BRASS, (1, 1, 0.7), seg=14)
    safety_valves(-1.45, cz + 0.05 + 0.62)
    # the funnel stack, 3.9 m over the rail, with a saw-toothed rim
    sx = 3.0
    top = cz + r
    vz(0.24, top - 0.05, top + 0.2, sx, 0, BLACK, v=24, r2=0.2)
    vz(0.2, top + 0.2, top + 0.7, sx, 0, BLACK, v=24, r2=0.12)
    vz(0.12, top + 0.7, top + 1.15, sx, 0, BLACK, v=28, r2=0.44)
    vz(0.44, top + 1.15, top + 1.25, sx, 0, BLACK, v=28)
    vz(0.46, top + 1.25, top + 1.27, sx, 0, IRON, v=28)
    for k in range(16):
        a = k * math.tau / 16
        B((0.05, 0.06, 0.08), (sx + 0.45 * math.cos(a), 0.45 * math.sin(a), top + 1.3), BLACK, rot=(0, 0, a))
    # headlight box on its bracket, a bell and the whistle
    B((0.5, 0.1, 0.1), (3.35, 0, top + 0.02), BLACK)
    B((0.5, 0.5, 0.78), (3.4, 0, top + 0.45), BLACK)
    B((0.02, 0.42, 0.62), (3.66, 0, top + 0.45), WHITE)
    ends("3", 0.3, 3.675, top + 0.43, BLACK)
    B((0.56, 0.56, 0.04), (3.4, 0, top + 0.86), gold)
    vz(0.05, top + 0.86, top + 1.0, 3.4, 0, BLACK, v=10)
    bell(1.7, cz + r - 0.05)
    vz(0.03, cz + r, cz + r + 0.3, 0.95, 0, BRASS, v=8)
    # splashers over the drivers
    for s in (-1, 1):
        for xd in (xd1, xd2):
            arcband(xd, 0.76, 0.8, 0.84, 0, math.pi, s * 0.92 - 0.02, 0.04, blk)
    # the cab: red wooden panels, windows, a deep-eaved roof reaching over the tender
    x0, x1 = -4.05, -1.95
    for s in (-1, 1):
        y = s * 0.95
        B((x1 - x0, 0.06, 0.5), ((x0 + x1) / 2, y, fz + 0.3), cab)
        B((x1 - x0, 0.06, 0.4), ((x0 + x1) / 2, y, 3.1), cab)
        for x in (x0 + 0.04, x1 - 0.04, (x0 + x1) / 2):
            B((0.1, 0.07, 1.6), (x, y, fz + 1.05 + 0.05), cab)
        for x in (x0 + 0.55, x1 - 0.55):
            B((0.6, 0.03, 0.75), (x, y + s * 0.0, 2.45), GLASS)
        B((x1 - x0, 0.03, 0.04), ((x0 + x1) / 2, y - s * 0.035, 3.0), gold)
    B((0.07, 1.9, 1.6), (x1, 0, fz + 0.85), cab)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (x1 + 0.04, s * 0.55, 2.45), GLASS)
    roof_arc(x0, x1, 1.0, 3.28, 0.2, 0.06, cab, overhang=0.25)
    B((x1 - x0, 1.92, 0.04), ((x0 + x1) / 2, 0, fz + 0.02), WOOD_DARK)
    B((0.08, 0.9, 0.5), (x0 + 0.05, 0, fz + 0.3), cab)
    B((0.14, 0.4, 0.14), (-4.25, 0, fz - 0.15), BLACK)
    lamp_iron(-4.05, fz + 0.3)
    finish_model("eng_general")


def tender_general():
    """A black wood tender on two four-wheel trucks, 5.0 m, gilt-lined, P&P.W on its side, with a rack of cordwood."""
    zf = 0.95
    B((4.6, 0.1, 0.12), (0, -0.62, zf), BLACK)
    B((4.6, 0.1, 0.12), (0, 0.62, zf), BLACK)
    B((0.14, 2.0, 0.18), (2.45, 0, zf + 0.04), WOOD_DARK)
    B((0.14, 2.0, 0.18), (-2.45, 0, zf + 0.04), WOOD_DARK)
    B((4.9, 2.3, 0.1), (0, 0, zf + 0.12), BLACK)
    for s in (-1, 1):
        B((4.9, 0.08, 0.95), (0, s * 1.1, zf + 0.65), GEN_TENDER)
        B((4.9, 0.1, 0.05), (0, s * 1.12, zf + 1.14), GOLD)
        for dz in (-0.28, 0.28):
            B((4.4, 0.02, 0.025), (0, s * 1.15, zf + 0.65 + dz), GOLD)
        for dx in (-2.2, 2.2):
            B((0.025, 0.02, 0.56), (dx, s * 1.15, zf + 0.65), GOLD)
    letters("P&P.W", 0.34, 0, zf + 0.62, 1.14, GOLD)
    B((0.08, 2.3, 0.95), (2.45, 0, zf + 0.65), GEN_TENDER)
    B((0.08, 2.3, 0.95), (-2.45, 0, zf + 0.65), GEN_TENDER)
    B((4.7, 2.1, 0.06), (0, 0, zf + 1.1), BLACK)
    cordwood(-2.2, 2.2, zf + 1.1, 5, 2.0)
    for x in (-2.3, 2.3):
        for s in (-1, 1):
            B((0.08, 0.08, 1.0), (x, s * 1.05, zf + 1.6), WOOD_DARK)
    B((0.28, 0.2, 0.2), (2.65, 0, zf - 0.02), BLACK)
    B((0.3, 0.2, 0.2), (-2.65, 0, zf - 0.02), BLACK)
    for cx in (1.55, -1.55):
        B((1.3, 1.4, 0.12), (cx, 0, 0.78), BLACK)
        for dx in (-0.5, 0.5):
            wheelset(cx + dx, 0.42, GEN_RED, spokes=10, boss=0.08)
        for s in (-1, 1):
            B((1.2, 0.05, 0.12), (cx, s * 0.6, 0.7), BLACK)
    vz(0.02, zf + 1.9, zf + 2.4, -2.3, 1.0, BLACK, v=8)
    finish_model("tnd_general")


# ---------------------------------------------------------------- 2. LNWR DX Goods 0-6-0, 1858


def splasher_outside(x, R, zbase, y_in, y_out, mat, gap=0.04):
    """A half-round splasher over a wheel of radius R at x: curved top and an outer wall."""
    arcband(x, R, R + gap, R + gap + 0.04, 0, math.pi, y_in, y_out - y_in, mat)
    disc_segment(x, R, R + gap + 0.04, y_out - 0.03, 0.03, mat)


def dx_goods():
    """LNWR DX Goods No. 578: 0-6-0 of 1858 in Crewe green, inside cylinders, 5 ft 2 in wheels 7 ft 3 in + 8 ft 3 in apart.

    Measured from the game's approved drawing and the photos of No. 578 (runda-4): 14.1 m over the buffers with her
    tender, wheels of 1.575 m, a tall plain chimney, a bell-shaped dome, Ramsbottom valves on the firebox, a half cab.
    """
    fz, cz, rb = 1.35, 2.08, 0.62
    G1 = LNWR_GREEN
    xs = (1.8, -0.41, -2.92)
    B((7.9, 2.3, 0.08), (0.1, 0, fz - 0.04), BLACK)
    for s in (-1, 1):
        B((7.9, 0.05, 0.1), (0.1, s * 1.15, fz - 0.05), BLACK)
        B((6.4, 0.05, 0.4), (0.2, s * 0.56, 1.0), BLACK)
    buffers(4.1, 1, 1.05, LNWR_RED)
    pins = [wheelset(x, 0.79, G1, spokes=14, cr=0.3, phase=-0.5, cw=True, boss=0.13) for x in xs]
    coupling_rods(pins)
    for x in xs:
        splasher_outside(x, 0.79, fz, 0.62, 1.0, G1)
        B((0.5, 0.05, 0.12), (x, -1.0, 1.05), G1)
    for s in (-1, 1):
        B((0.9, 0.03, 0.04), (-0.41 + 0.0, s * 1.0, 2.0 - 0.0), BLACK)
    # the brass plate across the middle splasher and the number on the cab
    arcband(-0.41, 0.79, 0.88, 0.99, 0.25, math.pi - 0.25, -1.045, 0.04, BRASS)
    letters("CREWE", 0.11, -0.41, 1.72, 1.04, BLACK)
    # smokebox, boiler and firebox
    hx(0.64, 2.55, 3.4, 0, cz, SMOKE, v=28)
    smokebox_door(3.4, cz, 0.6)
    hx(rb, -0.3, 2.55, 0, cz, G1, v=28)
    boiler_bands([2.45, 1.4, 0.3], cz, rb, BLACK, 0.06)
    hx(0.68, -2.3, -0.3, 0, cz + 0.04, G1, v=28)
    B((1.9, 1.5, 0.45), (-1.3, 0, fz + 0.28), G1)
    boiler_bands([-0.4], cz + 0.04, 0.68, BLACK, 0.06)
    # tall plain chimney with a thin rim, bell dome, Ramsbottom valves
    cx = 3.0
    vz(0.2, cz + rb - 0.04, cz + rb + 0.35, cx, 0, SMOKE, v=24, r2=0.17)
    vz(0.17, cz + rb + 0.35, cz + rb + 1.05, cx, 0, SMOKE, v=24, r2=0.2)
    vz(0.23, cz + rb + 1.05, cz + rb + 1.13, cx, 0, SMOKE, v=28)
    vz(0.3, cz + rb - 0.1, cz + rb + 0.45, 0.85, 0, G1, v=28, r2=0.27)
    sph(0.28, (0.85, 0, cz + rb + 0.45), G1, (1, 1, 0.7))
    safety_valves(-1.0, cz + 0.04 + 0.66)
    # weatherboard and half cab
    B((0.07, 2.1, 1.9), (-2.3, 0, fz + 0.95), G1)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.35, s * 0.55, fz + 1.2), GLASS)
        B((0.04, 0.56, 0.06), (-2.35, s * 0.55, fz + 1.5), BRASS)
    for s in (-1, 1):
        B((1.5, 0.05, 1.1), (-3.05, s * 1.0, fz + 0.65), G1)
        B((0.06, 0.06, 1.55), (-3.8, s * 1.0, fz + 0.9), G1)
    letters("578", 0.3, -3.05, fz + 0.62, 1.0, GOLD)
    roof_arc(-3.9, -2.25, 1.05, fz + 1.7, 0.2, 0.06, G1)
    B((1.2, 1.5, 0.35), (-3.25, 0, fz + 0.18), G1)
    # inside gear: cylinder covers, sandboxes, reversing rod
    for s in (-1, 1):
        B((0.5, 0.1, 0.35), (2.35, s * 0.62, 1.05), BLACK)
        B((0.5, 0.2, 0.3), (1.25 if s else 0, s * 0.8, 0.9), G1)
    B((0.6, 1.3, 0.3), (2.5, 0, 1.25), BLACK)
    hx(0.015, -2.0, 0.9, 0.75, fz + 0.15, STEEL, v=6)
    finish_model("eng_dx_goods")


def tender_dx():
    """A six-wheeled LNWR tender in Crewe green, 6.0 m over the buffers, with coal rails, a coal load and L&NWR in gilt."""
    zf = 0.95
    G1 = LNWR_GREEN
    for s in (-1, 1):
        B((5.4, 0.08, 0.3), (0, s * 0.66, zf), BLACK)
    B((5.4, 2.2, 0.1), (0, 0, zf + 0.1), BLACK)
    B((4.9, 2.3, 1.25), (0, 0, zf + 0.78), G1)
    B((4.95, 2.35, 0.05), (0, 0, zf + 1.42), BLACK)
    B((2.2, 1.3, 0.08), (-1.4, 0, zf + 1.43), BLACK)
    B((0.07, 2.3, 0.5), (-2.4, 0, zf + 1.65), G1)
    B((0.07, 2.3, 0.5), (2.4, 0, zf + 1.65), G1)
    for s in (-1, 1):
        B((4.8, 0.06, 0.5), (0, s * 1.15, zf + 1.65), G1)
        B((1.2, 0.55, 0.5), (1.8, s * 0.82, zf + 1.65), G1)
        B((4.3, 0.02, 0.03), (0, s * 1.16, zf + 0.35), BLACK)
        B((4.3, 0.02, 0.03), (0, s * 1.16, zf + 1.2), BLACK)
    letters("L&NWR", 0.3, 0, zf + 0.78, 1.15, GOLD)
    coal_heap(-2.3, 2.4, 1.05, zf + 1.8, 0.35, 11)
    B((0.8, 0.7, 0.04), (1.6, 0, zf + 1.46), IRON)
    vz(0.03, zf + 1.4, zf + 2.2, 2.35, 0.95, IRON, v=8)
    B((0.3, 0.02, 0.3), (2.35, 0.95, zf + 2.25), IRON)
    buffers(2.95, 1, zf + 0.0, LNWR_RED)
    buffers(-2.95, -1, zf + 0.0, LNWR_RED)
    for x in (-1.9, 0, 1.9):
        wheelset(x, 0.61, G1, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), BLACK)
    for s in (-1, 1):
        B((3.8, 0.05, 0.05), (0, s * 0.88, 0.5), IRON)
    finish_model("tnd_dx_goods")


# ---------------------------------------------------------------- 3. Metropolitan A class 4-4-0T, 1864


def met_a():
    """Metropolitan Railway A class No. 23 of 1864: Beyer Peacock 4-4-0 condensing tank in olive green, 9.95 m, 2.5 wide.

    From the game's approved drawing laid over the photograph of No. 27 (runda-5): wheelbase 6.33 m, drivers of 5 ft 9 in
    at the back with the bogie ahead, outside cylinders above the bogie, side tanks along the boiler, a roofless cab
    with a round window before a coal bunker, a big dome and the condenser pipe along the boiler, METROPOLITAN RAILWAY
    with the shield on the tanks, a copper-capped chimney, a BAKER ST. board on the beam.
    """
    fz, cz, rb = 1.25, 2.0, 0.6
    olive = MET_OLIVE
    B((9.7, 2.3, 0.08), (-0.1, 0, fz - 0.04), olive)
    for s in (-1, 1):
        B((9.7, 0.05, 0.1), (-0.1, s * 1.15, fz - 0.05), olive)
        B((8.2, 0.05, 0.4), (0.0, s * 0.56, 0.95), BLACK)
    buffers(5.2, 1, 1.05, BEAM_RED)
    buffers(-4.75, -1, 1.05, BEAM_RED)
    bogie_wheels([3.6, 1.7], 0.5, olive)
    for s in (-1, 1):
        B((1.9, 0.06, 0.16), (2.65, s * 0.62, 0.85), BLACK)
    xd = (-0.29, -2.73)
    pins = [wheelset(x, 0.875, olive, spokes=14, cr=0.28, phase=-0.5, cw=True, boss=0.14) for x in xd]
    coupling_rods(pins)
    for x in xd:
        splasher_outside(x, 0.875, fz, 0.8, 1.05, olive, gap=0.03)
    # outside cylinders over the bogie: lagged barrels, steel covers, slide bars
    for s in (-1, 1):
        hx(0.17, 3.05, 3.95, s * 0.93, 1.1, olive, v=24)
        hx(0.19, 3.93, 3.98, s * 0.93, 1.1, STEEL, v=24)
        hx(0.19, 3.02, 3.07, s * 0.93, 1.1, GOLD, v=24)
        B((0.8, 0.03, 0.03), (2.6, s * 0.93, 1.1), STEEL)
    # smokebox, boiler, firebox
    hx(0.62, 3.45, 4.35, 0, cz, SMOKE, v=28)
    smokebox_door(4.35, cz, 0.58)
    hx(rb, -1.4, 3.45, 0, cz, olive, v=28)
    boiler_bands([3.3, 2.5, 1.5, 0.5], cz, rb, BRASS, 0.04)
    hx(0.66, -2.0, -1.4, 0, cz + 0.04, olive, v=28)
    B((1.6, 1.4, 0.9), (-2.2, 0, fz + 0.5), olive)
    # chimney with a copper cap and 23 on it, a big brass dome
    cx = 3.9
    vz(0.19, cz + rb - 0.04, cz + rb + 0.3, cx, 0, BLACK, v=24, r2=0.15)
    vz(0.15, cz + rb + 0.3, cz + rb + 0.75, cx, 0, BLACK, v=24, r2=0.19)
    vz(0.23, cz + rb + 0.75, cz + rb + 0.85, cx, 0, COPPER, v=28)
    vz(0.28, cz + rb - 0.1, cz + rb + 0.5, 2.3, 0, BRASS, v=28, r2=0.25)
    sph(0.26, (2.3, 0, cz + rb + 0.5), BRASS, (1, 1, 0.8))
    safety_valves(-1.0, cz + 0.04 + 0.66)
    # the condenser pipe along the boiler's top, down into the tanks
    hx(0.1, -0.6, 3.6, 0, cz + rb + 0.12, IRON, v=14)
    sph(0.1, (3.6, 0, cz + rb + 0.12), IRON, seg=10)
    sph(0.1, (-0.6, 0, cz + rb + 0.12), IRON, seg=10)
    for s in (-1, 1):
        vz(0.07, fz + 1.0, cz + rb + 0.1, -0.6, s * 0.18, IRON, v=10)
        vz(0.06, cz - 0.1, cz + rb, 3.5, s * 0.3, IRON, v=10)
    # side tanks with sloping tops, shield and lettering
    for s in (-1, 1):
        y = s * 0.9
        B((4.75, 0.07, 1.0), (-0.95, s * 1.1, fz + 0.55), olive)
        B((4.75, 0.9, 0.06), (-0.95, s * 0.65, fz + 1.07), olive)
        B((0.07, 0.9, 1.0), (1.4, y - s * 0.25, fz + 0.55), olive)
        B((4.8, 0.1, 0.05), (-0.95, s * 1.1, fz + 1.05), BRASS)
        B((3.6, 0.02, 0.5), (-0.95, s * 1.145, fz + 0.58), GOLD)
        B((3.5, 0.025, 0.4), (-0.95, s * 1.15, fz + 0.58), olive)
        yy = s * 1.165
        o = add(bm.cylinder(0.2, 0.02, (-0.9, yy, fz + 0.58), BEAM_RED, rot=(math.pi / 2, 0, 0), vertices=24))
        o2 = add(bm.cylinder(0.12, 0.02, (-0.9, yy + s * 0.004, fz + 0.58), WHITE, rot=(math.pi / 2, 0, 0), vertices=24))
        B((0.05, 0.02, 0.3), (-0.9, yy + s * 0.01, fz + 0.58), BEAM_RED)
        B((0.3, 0.02, 0.05), (-0.9, yy + s * 0.01, fz + 0.58), BEAM_RED)
    letters("METROPOLITAN", 0.15, -1.9, fz + 0.58, 1.15, GOLD)
    letters("RAILWAY", 0.15, 0.1, fz + 0.58, 1.15, GOLD)
    # roofless cab: spectacle plate with a round window, a short roof strip, a coal bunker behind
    B((0.07, 2.2, 1.5), (-3.3, 0, fz + 0.9), olive)
    for s in (-1, 1):
        o = add(bm.cylinder(0.14, 0.04, (-3.33, s * 0.55, fz + 1.3), GLASS, rot=(0, math.pi / 2, 0), vertices=20))
        B((1.45, 0.05, 1.0), (-4.05, s * 1.1, fz + 0.55), olive)
        B((1.4, 0.03, 0.04), (-4.05, s * 1.13, fz + 0.9), GOLD)
    letters("23", 0.28, -4.05, fz + 0.55, 1.1, GOLD)
    B((0.07, 2.2, 0.9), (-4.75, 0, fz + 0.45), olive)
    coal_heap(-4.7, -3.4, 0.95, fz + 0.9, 0.3, 4, n=40)
    # destination board on the beam
    B((0.03, 0.7, 0.2), (4.73, 0, 1.45), BLACK)
    ends("BAKER ST.", 0.1, 4.75, 1.45, WHITE)
    finish_model("eng_met_a")


# ---------------------------------------------------------------- 4. Midland 158A (Kirtley 2-4-0, 1866)


def midland_158a():
    """Midland Railway No. 158A: Kirtley 2-4-0 of 1866 in crimson lake, 7.75 m over the buffers, 2.32 wide, 3.85 high.

    From the game's approved drawing (runda-6, photos at Barrow Hill and Swanwick): drivers 1.85 m across 2.59 m apart,
    leading wheels 2.44 m ahead of them, deep outside frames, a running plate that rises over each driver, closed
    splashers rimmed in black, a big black smokebox, a crimson bell dome, a brass Salter trumpet, orange-vermilion beam
    and cranks, 158A in gold on the cab.
    """
    fz, cz, rb = 1.42, 2.12, 0.66
    red = MIDLAND_RED
    xd = (0.1, -2.49)
    B((7.2, 2.32, 0.08), (0.2, 0, fz - 0.04), red)
    for s in (-1, 1):
        B((7.2, 0.05, 0.1), (0.2, s * 1.16, fz - 0.05), red)
        B((6.4, 0.04, 0.5), (0.0, s * 0.9, 1.0), IRON)
        B((7.2, 0.02, 0.03), (0.2, s * 1.17, fz - 0.05), GOLD)
    buffers(4.0, 1, 1.05, MIDLAND_VERM)
    wheelset(2.54, 0.635, red, spokes=12, boss=0.1)
    pins = [wheelset(x, 0.925, red, spokes=16, cr=0.3, phase=-0.5, cw=True, boss=0.15) for x in xd]
    coupling_rods(pins)
    for x in xd:
        splasher_outside(x, 0.925, fz, 0.64, 1.0, red, gap=0.035)
        arcband(x, 0.925, 0.96, 1.0, 0.0, math.pi, -1.0, 0.03, BLACK)
        arcband(x, 0.925, 0.96, 1.0, 0.0, math.pi, 0.97, 0.03, BLACK)
        for s in (-1, 1):
            B((0.8, 0.02, 0.2), (x, s * 1.015, fz + 0.3), GOLD)
        for s in (-1, 1):
            B((0.18, 0.07, 0.34), (x + 0.0, s * 0.96, 1.05), MIDLAND_VERM)
    letters("158A", 0.26, -3.15, fz + 0.62, 1.0, GOLD)
    # smokebox, boiler, firebox
    hx(0.7, 2.3, 3.2, 0, cz, SMOKE, v=28)
    smokebox_door(3.2, cz, 0.66)
    hx(rb, -0.5, 2.3, 0, cz, red, v=28)
    boiler_bands([2.2, 1.7, 0.6, -0.4], cz, rb, GOLD, 0.03)
    hx(0.7, -2.4, -0.5, 0, cz + 0.05, red, v=28)
    B((1.8, 1.5, 0.45), (-1.45, 0, fz + 0.25), red)
    # chimney: slender, flared at the foot, black with a brass-lipped rim
    cx = 2.7
    vz(0.22, cz + rb - 0.04, cz + rb + 0.3, cx, 0, SMOKE, v=24, r2=0.14)
    vz(0.14, cz + rb + 0.3, cz + rb + 0.97, cx, 0, SMOKE, v=24, r2=0.17)
    vz(0.21, cz + rb + 0.97, cz + rb + 1.05, cx, 0, SMOKE, v=28)
    # the crimson bell dome and the tall brass trumpet of the Salter valves
    vz(0.36, cz + rb - 0.12, cz + rb + 0.32, 0.9, 0, red, v=28, r2=0.3)
    sph(0.31, (0.9, 0, cz + rb + 0.32), red, (1, 1, 0.6))
    vz(0.1, cz + 0.05 + 0.66, cz + 0.05 + 1.0, -1.7, 0, BRASS, v=20, r2=0.22)
    vz(0.2, cz + 0.05 + 1.0, cz + 0.05 + 1.06, -1.7, 0, BRASS, v=20)
    B((0.55, 0.05, 0.03), (-1.7, 0, cz + 0.05 + 0.75), STEEL)
    # cab: spectacle plate, side sheets and a roof
    B((0.07, 2.1, 1.9), (-2.5, 0, fz + 0.95), red)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.55, s * 0.55, fz + 1.2), GLASS)
        B((1.3, 0.05, 1.1), (-3.15, s * 1.0, fz + 0.55), red)
        B((1.3, 0.05, 0.04), (-3.15, s * 1.03, fz + 1.1), GOLD)
    roof_arc(-3.8, -2.48, 1.05, fz + 1.75, 0.2, 0.06, red)
    B((0.07, 2.05, 0.7), (-3.75, 0, fz + 0.35), red)
    # inside gear under the boiler
    B((0.7, 1.4, 0.3), (2.6, 0, 1.3), BLACK)
    for s in (-1, 1):
        B((0.5, 0.1, 0.4), (2.55, s * 0.62, 0.9), BLACK)
    finish_model("eng_midland_158a")


def tender_midland():
    """A six-wheeled Midland tender in crimson lake, 6.7 m over the buffers, with a lined panel and a coal load."""
    zf = 0.95
    red = MIDLAND_RED
    for s in (-1, 1):
        B((6.2, 0.08, 0.3), (0, s * 0.66, zf), BLACK)
    B((6.2, 2.2, 0.1), (0, 0, zf + 0.1), BLACK)
    B((5.7, 2.28, 1.2), (0, 0, zf + 0.75), red)
    B((5.75, 2.33, 0.05), (0, 0, zf + 1.38), BRASS)
    for s in (-1, 1):
        B((4.0, 0.02, 0.5), (0.0, s * 1.15, zf + 0.78), GOLD)
        B((3.9, 0.02, 0.4), (0.0, s * 1.155, zf + 0.78), red)
    B((5.6, 2.2, 0.08), (0, 0, zf + 1.4), red)
    B((0.07, 2.28, 0.5), (-2.8, 0, zf + 1.62), red)
    for s in (-1, 1):
        B((5.6, 0.06, 0.45), (0, s * 1.12, zf + 1.6), red)
        B((1.0, 0.75, 0.45), (2.3, s * 0.72, zf + 1.62), red)
    B((0.07, 2.28, 0.5), (2.8, 0, zf + 1.62), red)
    coal_heap(-2.7, 1.6, 1.05, zf + 1.65, 0.38, 5)
    vz(0.2, zf + 1.4, zf + 1.5, 0.5, 0.2, BRASS, v=20)
    for x in (-2.2, 0.1):
        B((1.0, 0.55, 0.06), (x, 0, zf + 1.43), IRON)
    vz(0.03, zf + 1.4, zf + 2.1, -2.7, 0.98, IRON, v=8)
    hx(0.14, -2.7 - 0.08, -2.7 + 0.08, 0.98, zf + 2.15, IRON, v=14)
    buffers(3.35, 1, zf, MIDLAND_VERM)
    buffers(-3.35, -1, zf, MIDLAND_VERM)
    for x in (-2.2, 0, 2.2):
        wheelset(x, 0.635, red, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), BLACK)
    finish_model("tnd_midland_158a")


# ---------------------------------------------------------------- 5. Lehigh Valley Consolidation 2-8-0, 1866


def consolidation():
    """Lehigh Valley No. 63, a Baldwin Consolidation 2-8-0 of 1866 in the black of the later 2-8-0s: 12 m.

    From the game's approved drawing (runda-5 and the repaint after the user's picture): drivers of 48 in (R 0.61 m)
    1.43 m apart, 4.28 m from the first to the last, 6.58 m from the pony truck; a long silver smokebox over the pony
    truck, a short straight stack, round-topped domes, a headlight and a red 63 on the smokebox, a wooden cab in black
    with a maroon roof and a CONSOLIDATION plate, outside cylinders, a wedge pilot.
    """
    fz, cz, rb = 1.45, 2.2, 0.7
    blk = CONS_BLACK
    xs = (0.58, -0.84, -2.27, -3.7)
    # footplate, frames, front deck and the pilot
    B((11.0, 2.2, 0.1), (0.1, 0, fz - 0.05), IRON)
    for s in (-1, 1):
        B((9.4, 0.07, 0.5), (0.4, s * 0.55, 1.1), BLACK)
        B((10.9, 0.04, 0.05), (0.1, s * 1.1, fz - 0.02), CONS_PLATE)
    B((0.24, 2.0, 0.34), (5.3, 0, 1.1), BLACK)
    for k in range(-5, 6):
        y1 = k * 0.17
        tube((6.0, y1 * 0.1, 0.45), (5.4, y1, 1.0), 0.035, BLACK, v=8)
    B((0.06, 1.2, 0.07), (5.75, 0, 0.7), BLACK)
    B((0.06, 1.9, 0.07), (5.45, 0, 0.95), BLACK)
    B((0.2, 0.3, 0.2), (5.55, 0, 1.0), BLACK)
    # pony truck and four coupled axles
    wheelset(2.88, 0.36, BLACK, spokes=8, boss=0.07)
    B((0.2, 1.3, 0.2), (2.88, 0, 0.95), BLACK)
    pins = [wheelset(x, 0.61, BLACK, spokes=12, cr=0.3, phase=-0.5, cw=True, boss=0.11) for x in xs]
    coupling_rods(pins)
    outside_cylinder([pins[0]], 1.1, 0.8, blk, 2.3)
    for x in xs[:3]:
        for s in (-1, 1):
            B((0.6, 0.03, 0.04), (x, s * 0.95, 1.15), IRON)
    # the long silver smokebox over the pony truck, the black boiler
    sb0, sb1 = 2.0, 4.6
    hx(0.73, sb0, sb1, 0, cz, CONS_SILVER, v=28)
    smokebox_door(sb1, cz, 0.69, mat=CONS_SILVER)
    hx(0.3, sb1 + 0.04, sb1 + 0.09, 0, cz, CONS_RED, v=24)
    ends("63", 0.2, sb1 + 0.1, cz - 0.02, WHITE)
    hx(rb, -2.2, sb0, 0, cz, blk, v=28)
    boiler_bands([1.9, 1.0, 0.0, -1.0, -2.0], cz, rb, BRASS, 0.05)
    hx(0.84, -4.1, -2.2, 0, cz + 0.05, blk, v=28)
    boiler_bands([-2.3, -4.0], cz + 0.05, 0.84, BRASS, 0.05)
    # short straight stack
    sx = 4.1
    vz(0.3, cz + rb - 0.05, cz + rb + 0.12, sx, 0, BLACK, v=24, r2=0.2)
    vz(0.2, cz + rb + 0.12, cz + rb + 0.85, sx, 0, BLACK, v=24)
    vz(0.25, cz + rb + 0.85, cz + rb + 0.93, sx, 0, BLACK, v=28)
    # round-topped domes, bell, headlight with a 63
    vz(0.34, cz + rb - 0.12, cz + rb + 0.5, -0.5, 0, blk, v=28, r2=0.3)
    sph(0.31, (-0.5, 0, cz + rb + 0.5), blk, (1, 1, 0.8))
    vz(0.2, cz + rb - 0.1, cz + rb + 0.4, 1.3, 0, blk, v=20, r2=0.17)
    sph(0.18, (1.3, 0, cz + rb + 0.4), blk, (1, 1, 0.8), seg=14)
    vz(0.2, cz + 0.05 + 0.84 - 0.1, cz + 0.05 + 0.84 + 0.2, -3.0, 0, BRASS, v=20, r2=0.18)
    safety_valves(-2.7, cz + 0.05 + 0.84)
    bell(0.4, cz + rb - 0.05)
    B((0.4, 0.4, 0.5), (4.4, 0, cz + rb + 0.3), blk)
    B((0.02, 0.28, 0.32), (4.61, 0, cz + rb + 0.32), GLASS)
    # wooden cab in black, maroon roof, CONSOLIDATION plate
    x0, x1 = -5.9, -3.8
    for s in (-1, 1):
        y = s * 1.0
        B((x1 - x0, 0.06, 0.5), ((x0 + x1) / 2, y, fz + 0.3), blk)
        B((x1 - x0, 0.06, 0.4), ((x0 + x1) / 2, y, 3.1), blk)
        for x in (x0 + 0.04, x1 - 0.04, (x0 + x1) / 2):
            B((0.1, 0.07, 1.6), (x, y, fz + 1.1), blk)
        for x in (x0 + 0.5, x1 - 0.5):
            B((0.55, 0.03, 0.75), (x, y, 2.45), GLASS)
        B((x1 - x0, 0.03, 0.04), ((x0 + x1) / 2, y - s * 0.035, 3.0), BRASS)
        B((1.5, 0.025, 0.2), ((x0 + x1) / 2, y + s * 0.045, fz + 0.4), BRASS)
    letters("CONSOLIDATION", 0.11, (x0 + x1) / 2, fz + 0.4, 1.05, BLACK)
    B((0.07, 2.0, 1.6), (x1, 0, fz + 0.85), blk)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (x1 + 0.04, s * 0.55, 2.45), GLASS)
    roof_arc(x0, x1, 1.05, 3.28, 0.26, 0.06, CONS_MAROON, overhang=0.12)
    B((0.9, 0.9, 0.06), (-4.8, 0, 3.58), CONS_MAROON)
    B((0.9, 0.04, 0.22), (-4.8, 0, 3.66), CONS_MAROON)
    B((x1 - x0, 2.0, 0.04), ((x0 + x1) / 2, 0, fz + 0.02), WOOD_DARK)
    B((0.14, 0.4, 0.14), (-6.0, 0, fz - 0.15), BLACK)
    finish_model("eng_consolidation")


def tender_consolidation():
    """An eight-wheeled tender on two bogies, 7.2 m, black with LEHIGH VALLEY in white in a lined panel, a coal pile and a water hatch."""
    zf = 1.0
    B((6.6, 2.3, 0.12), (0, 0, zf), IRON)
    B((7.0, 2.3, 0.12), (0, 0, zf - 0.06), BLACK)
    B((6.4, 2.4, 1.1), (0, 0, zf + 0.68), CONS_BLACK)
    B((6.5, 2.45, 0.06), (0, 0, zf + 1.26), BRASS)
    B((6.2, 2.2, 0.08), (0, 0, zf + 1.28), CONS_BLACK)
    B((0.07, 2.4, 0.55), (-3.1, 0, zf + 1.55), CONS_BLACK)
    for s in (-1, 1):
        B((6.3, 0.07, 0.5), (0.2, s * 1.18, zf + 1.55), CONS_BLACK)
        B((5.4, 0.02, 0.03), (0, s * 1.215, zf + 0.25), WHITE)
        B((5.4, 0.02, 0.03), (0, s * 1.215, zf + 1.1), WHITE)
        B((0.03, 0.02, 0.88), (-2.7, s * 1.215, zf + 0.675), WHITE)
        B((0.03, 0.02, 0.88), (2.7, s * 1.215, zf + 0.675), WHITE)
    letters("LEHIGH VALLEY", 0.3, 0, zf + 0.66, 1.2, WHITE)
    B((0.07, 2.4, 0.9), (3.1, 0, zf + 1.45), CONS_BLACK)
    coal_heap(-3.0, 2.9, 1.1, zf + 1.4, 0.55, 9, n=110)
    vz(0.3, zf + 1.28, zf + 1.34, 2.0, 0, IRON, v=20)
    vz(0.02, zf + 1.3, zf + 1.4, 2.2, 0.0, BRASS, v=8)
    B((0.5, 0.24, 0.3), (3.5, 0, zf - 0.05), BLACK)
    B((0.5, 0.24, 0.3), (-3.5, 0, zf - 0.05), BLACK)
    B((0.14, 0.3, 0.18), (-3.6, 0, zf - 0.1), IRON)
    for cx in (2.0, -2.0):
        B((2.4, 1.5, 0.14), (cx, 0, 0.75), BLACK)
        for dx in (-0.55, 0.55):
            wheelset(cx + dx, 0.42, BLACK, spokes=10, boss=0.08)
        for s in (-1, 1):
            B((1.2, 0.05, 0.3), (cx, s * 0.55, 0.65), BLACK)
    finish_model("tnd_consolidation")


# ---------------------------------------------------------------- 6. GNR Stirling Single 4-2-2, 1870


def stirling():
    """Great Northern Stirling Single No. 1 of 1870, a 4-2-2 in light green: 8.8 m, 2.37 wide, 4.07 high.

    From the game's approved drawing (runda-6; the 1870 drawing and the photos at York): one driver of 8 ft 1 in
    (R 1.232 m) with a huge splasher of eleven slots and a brass bead, bogie 1.194 m, trailing wheels 2.64 m behind
    the driver, a boiler 1.33 m across with no dome, a big brass safety-valve cover on the firebox, a smokebox that
    spreads over the cylinders, a vermilion beam, brown frames, No 1 in gold on the cab.
    """
    fz, cz, rb = 1.4, 2.28, 0.665
    gr = GNR_GREEN
    B((8.0, 2.37, 0.08), (0.1, 0, fz - 0.04), gr)
    for s in (-1, 1):
        B((8.0, 0.05, 0.12), (0.1, s * 1.185, fz - 0.06), GNR_BROWN)
        B((6.8, 0.05, 0.45), (0.0, s * 0.56, 1.0), GNR_BROWN)
    buffers(4.45, 1, 1.05, GNR_VERM)
    bogie_wheels([2.95, 1.756], 0.58, gr)
    for s in (-1, 1):
        B((1.5, 0.06, 0.2), (2.35, s * 0.62, 0.85), GNR_BROWN)
    wheelset(-0.55, 1.232, gr, spokes=20, cw=True, boss=0.2, cr=0.0, phase=-0.5)
    wheelset(-3.19, 0.61, gr, spokes=12, boss=0.1)
    # the huge splasher over the driving wheel with its brass bead and eleven slots
    for s in (-1, 1):
        y_in, y_out = (0.64, 0.98) if s > 0 else (-0.98, -0.64)
        arcband(-0.55, 1.232, 1.28, 1.32, 0.0, math.pi, y_in, y_out - y_in, gr)
        disc_segment(-0.55, 1.232, 1.32, (y_out - 0.03) if s > 0 else y_in, 0.03, gr)
        arcband(-0.55, 1.232, 1.3, 1.34, 0.02, math.pi - 0.02, (y_out - 0.01) if s > 0 else y_in - 0.01, 0.02, BRASS)
        yf = (y_out + 0.006) if s > 0 else (y_in - 0.006)
        for k in range(11):
            a = 0.22 + k * (math.pi - 0.44) / 10
            B((0.3, 0.015, 0.07), (-0.55 + 1.08 * math.cos(a), yf, 1.232 + 1.08 * math.sin(a)), GNR_DARK, rot=(0, -a, 0))
    # smokebox that spreads over the cylinders, domeless boiler, firebox
    hx(0.69, 3.0, 3.75, 0, cz, SMOKE, v=28)
    smokebox_door(3.75, cz, 0.65)
    B((0.9, 1.5, 0.7), (3.3, 0, 1.2), SMOKE)
    hx(rb, -1.6, 3.0, 0, cz, gr, v=28)
    boiler_bands([2.9, 1.9, 0.7, -0.5], cz, rb, WHITE, 0.025)
    hx(0.72, -2.8, -1.6, 0, cz + 0.05, gr, v=28)
    B((2.0, 1.55, 0.3), (-2.0, 0, fz + 0.15), gr)
    # chimney 4.07 m over the rail and the brass safety-valve cover
    cx = 3.4
    vz(0.2, cz + rb - 0.04, cz + rb + 0.3, cx, 0, SMOKE, v=24, r2=0.15)
    vz(0.15, cz + rb + 0.3, cz + rb + 1.0, cx, 0, SMOKE, v=24, r2=0.17)
    vz(0.2, cz + rb + 1.0, cz + rb + 1.12, cx, 0, SMOKE, v=28)
    vz(0.2, cz + 0.05 + 0.7 - 0.05, cz + 0.05 + 0.78, -2.0, 0, BRASS, v=28)
    vz(0.2, cz + 0.05 + 0.78, cz + 0.05 + 1.2, -2.0, 0, BRASS, v=28, r2=0.38)
    vz(0.38, cz + 0.05 + 1.2, cz + 0.05 + 1.24, -2.0, 0, BRASS, v=28)
    # cab with a rounded roof, No 1 on its side
    B((0.07, 2.0, 1.85), (-3.1, 0, fz + 0.92), gr)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-3.15, s * 0.5, fz + 1.2), GLASS)
        B((0.04, 0.56, 0.06), (-3.15, s * 0.5, fz + 1.5), BRASS)
        B((1.2, 0.05, 1.0), (-3.7, s * 0.98, fz + 0.5), gr)
        B((1.2, 0.03, 0.04), (-3.7, s * 1.0, fz + 1.0), WHITE)
        B((0.07, 0.07, 1.55), (-4.3, s * 0.98, fz + 0.78), gr)
    letters("No 1", 0.26, -3.7, fz + 0.55, 0.98, GOLD)
    roof_arc(-4.35, -3.08, 1.02, fz + 1.7, 0.2, 0.06, gr, overhang=0.0)
    B((0.07, 2.0, 0.8), (-4.3, 0, fz + 0.4), gr)
    # beam lettering, inside gear hints
    for s in (-1, 1):
        B((0.7, 0.1, 0.4), (3.0, s * 0.62, 1.05), BLACK)
    B((0.6, 1.3, 0.3), (3.1, 0, 1.25), BLACK)
    finish_model("eng_stirling")


def tender_stirling():
    """A six-wheeled GNR tender, 6.3 m over the buffers: dark green border round a light green panel, G N R in gilt, coal rails."""
    zf = 0.95
    gr = GNR_GREEN
    for s in (-1, 1):
        B((5.6, 0.08, 0.3), (0, s * 0.66, zf), GNR_BROWN)
    B((5.6, 2.2, 0.1), (0, 0, zf + 0.1), GNR_BROWN)
    B((5.1, 2.28, 1.2), (0, 0, zf + 0.75), GNR_DARK)
    B((5.15, 2.33, 0.05), (0, 0, zf + 1.37), GNR_DARK)
    for s in (-1, 1):
        B((4.4, 0.02, 0.8), (0, s * 1.15, zf + 0.78), gr)
        for dz in (-0.42, 0.42):
            B((4.5, 0.02, 0.02), (0, s * 1.16, zf + 0.78 + dz), WHITE)
        for dx in (-2.22, 2.22):
            B((0.02, 0.02, 0.86), (dx, s * 1.16, zf + 0.78), WHITE)
    for x, ch in ((-1.2, "G"), (0, "N"), (1.2, "R")):
        letters(ch, 0.46, x, zf + 0.8, 1.15, GOLD)
    B((5.0, 2.2, 0.08), (0, 0, zf + 1.4), GNR_DARK)
    B((0.07, 2.28, 0.5), (-2.5, 0, zf + 1.62), GNR_DARK)
    B((0.07, 2.28, 0.5), (2.5, 0, zf + 1.62), GNR_DARK)
    for s in (-1, 1):
        B((5.0, 0.06, 0.45), (0, s * 1.12, zf + 1.6), GNR_DARK)
        for x in (-1.3, 0, 1.3):
            B((0.04, 0.05, 0.4), (x, s * 1.12, zf + 1.65), GNR_DARK)
    coal_heap(-2.4, 1.6, 1.05, zf + 1.65, 0.4, 21)
    B((0.9, 0.55, 0.05), (2.0, 0, zf + 1.43), IRON)
    vz(0.2, zf + 1.4, zf + 1.48, 0.8, 0.25, BRASS, v=20)
    vz(0.03, zf + 1.4, zf + 2.1, 2.42, 1.0, IRON, v=8)
    hx(0.13, 2.42 - 0.07, 2.42 + 0.07, 1.0, zf + 2.15, IRON, v=14)
    buffers(3.13, 1, zf, GNR_VERM)
    buffers(-3.13, -1, zf, GNR_VERM)
    for x in (-1.95, 0, 1.95):
        wheelset(x, 0.61, gr, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), GNR_BROWN)
    finish_model("tnd_stirling")


# ---------------------------------------------------------------- the cars


def us_coach():
    """An American wooden coach of the 1850s on two four-wheel bogies, yellow with a clerestory roof; 14.2 m."""
    L, W = 12.0, 2.55
    zf = 0.95
    B((L + 1.8, 0.3, 0.2), (0, 0, zf), BLACK)
    for s in (-1, 1):
        B((L + 1.4, 0.1, 0.34), (0, s * 0.7, zf - 0.15), WOOD_DARK)
        B((L - 2.0, 0.03, 0.03), (0, s * 0.62, zf - 0.55), IRON)
    B((L, W, 0.12), (0, 0, zf + 0.1), WOOD_DARK)
    # body
    B((L, W, 0.4), (0, 0, zf + 0.36), COACH_BROWN)
    z_win0, z_win1 = zf + 1.0, zf + 2.0
    B((L, W, 0.16), (0, 0, zf + 2.17), COACH_YELLOW)
    B((L, W, 0.8), (0, 0, zf + 0.76 + 0.04), COACH_YELLOW)
    for s in (-1, 1):
        for i in range(10):
            x = -5.1 + i * 1.13
            B((0.7, 0.04, 0.95), (x, s * (W / 2 + 0.005), (z_win0 + z_win1) / 2 + 0.05), GLASS)
            B((0.82, 0.03, 0.04), (x, s * (W / 2 + 0.01), z_win1 + 0.08), COACH_BROWN)
            B((0.82, 0.03, 0.04), (x, s * (W / 2 + 0.01), z_win0 - 0.02), COACH_BROWN)
        B((L, 0.03, 0.05), (0, s * (W / 2 + 0.012), zf + 0.55), GOLD)
        B((4.0, 0.02, 0.22), (0, s * (W / 2 + 0.012), zf + 0.23), GOLD)
    B((L, W - 0.05, 0.08), (0, 0, zf + 2.28), COACH_YELLOW)
    # clerestory roof with a raised monitor
    roof_arc(-L / 2 - 0.12, L / 2 + 0.12, W / 2 + 0.1, zf + 2.3, 0.22, 0.05, COACH_ROOF)
    B((L - 1.0, 0.9, 0.34), (0, 0, zf + 2.55), COACH_ROOF)
    for s in (-1, 1):
        for i in range(8):
            B((0.5, 0.03, 0.18), (-4.2 + i * 1.2, s * 0.46, zf + 2.55), GLASS)
    roof_arc(-L / 2 + 0.5, L / 2 - 0.5, 0.5, zf + 2.64, 0.12, 0.04, COACH_ROOF)
    vz(0.07, zf + 2.62, zf + 3.15, 2.0, 0, BLACK, v=10)
    vz(0.11, zf + 3.15, zf + 3.2, 2.0, 0, BLACK, v=10)
    # end platforms with railings, doors and steps
    for d in (-1, 1):
        xe = d * (L / 2 + 0.7)
        B((1.4, W - 0.15, 0.1), (xe, 0, zf + 0.05), WOOD_DARK)
        B((0.08, W, 1.0), (d * L / 2, 0, zf + 0.6), COACH_YELLOW)
        for s in (-1, 1):
            B((1.3, 0.04, 0.04), (xe, s * (W / 2 - 0.12), zf + 0.9), BLACK)
            B((0.04, 0.04, 0.9), (xe + d * 0.6, s * (W / 2 - 0.12), zf + 0.5), BLACK)
            B((0.04, 0.04, 0.85), (d * (L / 2 + 0.05), s * (W / 2 - 0.12), zf + 0.5), BLACK)
            B((0.35, 0.18, 0.05), (xe, s * 1.1, 0.6), BLACK)
        B((0.06, 0.8, 0.04), (xe + d * 0.7, 0, zf + 0.65), BLACK)
        B((0.5, 0.1, 0.1), (xe + d * 0.95, 0, zf - 0.05), IRON)
    # two bogies
    for bx in (-4.4, 4.4):
        B((2.2, 1.55, 0.1), (bx, 0, 0.78), BLACK)
        for s in (-1, 1):
            B((2.2, 0.06, 0.16), (bx, s * 0.62, 0.7), BLACK)
        for dx in (-0.85, 0.85):
            wheelset(bx + dx, 0.42, BLACK, spokes=10, boss=0.07)
    finish_model("car_us_coach")


def open_wagon():
    """A British four-wheeled open goods wagon, 6.0 m over the buffers, with a coal load."""
    zf = 0.95
    for s in (-1, 1):
        B((4.6, 0.1, 0.22), (0, s * 0.85, zf - 0.1), BLACK)
        B((3.0, 0.04, 0.04), (0, s * 0.82, 0.6), IRON)
    B((5.2, 2.2, 0.1), (0, 0, zf + 0.04), WOOD_DARK)
    for s in (-1, 1):
        for k in range(4):
            B((4.9, 0.05, 0.24), (0, s * 1.13, zf + 0.22 + k * 0.255), WAGON_BROWN)
        B((4.9, 0.07, 0.05), (0, s * 1.15, zf + 1.13), IRON)
        for x in (-2.3, -1.15, 0, 1.15, 2.3):
            B((0.09, 0.03, 1.05), (x, s * 1.17, zf + 0.62), IRON)
        B((4.9, 0.03, 0.05), (0, s * 1.18, zf + 0.62), IRON)
    for e in (-1, 1):
        for k in range(4):
            B((0.05, 2.2, 0.24), (e * 2.5, 0, zf + 0.22 + k * 0.255), WAGON_BROWN)
        B((0.07, 2.2, 0.05), (e * 2.52, 0, zf + 1.13), IRON)
    coal_heap(-2.3, 2.3, 1.05, zf + 0.9, 0.38, 3, n=100)
    B((0.55, 0.05, 0.1), (-1.3, 1.22, zf + 0.5), IRON)
    for e in (-1, 1):
        buffers(e * 3.0, e, zf + 0.12, WAGON_BROWN, w=2.2, beam_h=0.26)
    for x in (-1.5, 1.5):
        wheelset(x, 0.45, BLACK, spokes=8, boss=0.08)
        for s in (-1, 1):
            B((0.3, 0.06, 0.4), (x, s * 0.9, 0.9), BLACK)
    for s in (-1, 1):
        B((0.04, 0.04, 0.4), (-1.5 + 0.15, s * 1.0, 0.7), BLACK)
    B((0.04, 0.5, 0.04), (1.0, -1.1, 0.75), BLACK)
    finish_model("car_open")


def van():
    """A British covered goods van, 6.0 m over the buffers, planked with a sliding door and a curved roof."""
    zf = 0.95
    for s in (-1, 1):
        B((4.6, 0.1, 0.22), (0, s * 0.85, zf - 0.1), BLACK)
        B((3.0, 0.04, 0.04), (0, s * 0.82, 0.6), IRON)
    B((5.2, 2.2, 0.1), (0, 0, zf + 0.04), WOOD_DARK)
    B((4.9, 2.2, 2.0), (0, 0, zf + 1.1), VAN_RED)
    for s in (-1, 1):
        y = s * 1.11
        for x in (-2.35, -1.2, 1.2, 2.35):
            B((0.1, 0.03, 1.95), (x, y, zf + 1.1), BRAKE_GREY)
        for z in (zf + 0.5, zf + 1.1, zf + 1.7):
            B((4.9, 0.025, 0.04), (0, y, z), PLANK)
        B((4.9, 0.03, 0.06), (0, y, zf + 0.15), BRAKE_GREY)
        B((1.3, 0.05, 1.7), (0.0, s * 1.14, zf + 1.0), WAGON_BROWN)
        B((1.4, 0.04, 0.06), (0.0, s * 1.17, zf + 1.85), IRON)
        B((0.06, 0.06, 0.06), (-0.55, s * 1.17, zf + 1.0), IRON)
        B((0.3, 0.02, 0.5), (1.7, s * 1.115, zf + 0.7), WHITE)
        B((0.5, 0.04, 0.12), (-1.7, y, zf + 1.85), BRAKE_GREY)
    roof_arc(-2.6, 2.6, 1.2, zf + 2.05, 0.28, 0.05, WAGON_GREY)
    for x in (-1.6, 1.6):
        B((0.35, 0.35, 0.1), (x, 0, zf + 2.4), IRON)
    for e in (-1, 1):
        buffers(e * 3.0, e, zf + 0.12, WAGON_BROWN, w=2.2, beam_h=0.26)
    for x in (-1.5, 1.5):
        wheelset(x, 0.45, BLACK, spokes=8, boss=0.08)
        for s in (-1, 1):
            B((0.3, 0.06, 0.4), (x, s * 0.9, 0.9), BLACK)
    finish_model("car_van")


def brake_van():
    """A British goods brake van, 6.4 m over the buffers, with a veranda, lookout ducket and a stove chimney."""
    zf = 0.95
    for s in (-1, 1):
        B((5.0, 0.1, 0.22), (0, s * 0.85, zf - 0.1), BLACK)
        B((3.3, 0.04, 0.04), (0, s * 0.82, 0.6), IRON)
    B((5.6, 2.2, 0.1), (0, 0, zf + 0.04), WOOD_DARK)
    # the cabin forward, the open veranda behind
    B((3.2, 2.1, 1.9), (0.9, 0, zf + 1.05), BRAKE_GREY)
    for s in (-1, 1):
        y = s * 1.06
        for z in (zf + 0.5, zf + 1.1, zf + 1.7):
            B((3.2, 0.02, 0.04), (0.9, y, z), PLANK)
        for x in (-0.65, 0.2, 1.1, 2.0, 2.5):
            B((0.08, 0.03, 1.85), (x, y, zf + 1.05), WAGON_BROWN)
        B((0.5, 0.03, 0.55), (1.4, y + s * 0.01, zf + 1.35), GLASS)
        B((0.5, 0.03, 0.55), (0.1, y + s * 0.01, zf + 1.35), GLASS)
        # lookout ducket
        B((0.8, 0.22, 0.9), (0.9, s * 1.17, zf + 1.35), BRAKE_GREY)
        B((0.7, 0.03, 0.55), (0.9, s * 1.285, zf + 1.4), GLASS)
        # veranda rails and corner posts
        B((2.2, 0.04, 0.04), (-1.85, s * 1.02, zf + 0.95), BLACK)
        B((2.2, 0.04, 0.04), (-1.85, s * 1.02, zf + 0.55), BLACK)
        B((0.06, 0.06, 1.6), (-2.85, s * 1.02, zf + 0.9), BLACK)
        B((0.06, 0.06, 1.6), (-0.8, s * 1.02, zf + 0.9), BLACK)
        B((0.05, 0.05, 0.4), (-1.85, s * 1.02, zf + 0.35), BLACK)
    B((0.07, 2.1, 0.55), (-2.85, 0, zf + 0.35), BRAKE_GREY)
    roof_arc(-0.75, 2.55, 1.12, zf + 1.95, 0.25, 0.05, WAGON_GREY, overhang=0.05)
    roof_arc(-2.95, -0.7, 1.05, zf + 1.75, 0.18, 0.05, WAGON_GREY)
    for s in (-1, 1):
        B((0.06, 0.06, 0.2), (-2.9, s * 1.0, zf + 1.65), BLACK)
        B((0.06, 0.06, 0.2), (-0.78, s * 1.0, zf + 1.65), BLACK)
    vz(0.07, zf + 2.2, zf + 2.75, 1.7, 0.4, BLACK, v=12)
    vz(0.1, zf + 2.75, zf + 2.8, 1.7, 0.4, BLACK, v=12)
    # the brake column and wheel in the veranda, the lever and shoes
    vz(0.025, zf + 0.1, zf + 1.2, -1.9, 0.0, IRON, v=8)
    hy(0.18, -0.01, 0.01, -1.9, zf + 1.2, IRON, v=16)
    for e in (-1, 1):
        buffers(e * 3.2, e, zf + 0.12, WAGON_BROWN, w=2.2, beam_h=0.26)
    for x in (-1.7, 1.7):
        wheelset(x, 0.45, BLACK, spokes=8, boss=0.08)
        for s in (-1, 1):
            B((0.3, 0.06, 0.4), (x, s * 0.9, 0.9), BLACK)
    for s in (-1, 1):
        B((0.07, 0.08, 0.35), (-0.0, s * 0.8, 0.65), BLACK)
    finish_model("car_brake")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bm.clear()
    for build in (
        general, tender_general,
        dx_goods, tender_dx,
        met_a,
        midland_158a, tender_midland,
        consolidation, tender_consolidation,
        stirling, tender_stirling,
        us_coach, open_wagon, van, brake_van,
    ):  # fmt: skip
        build()


if __name__ == "__main__":
    main()
