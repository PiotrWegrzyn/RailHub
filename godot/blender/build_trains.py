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
GEN_RED = material("general_red", srgb("9C2B22"), 0.55)
GEN_CAB = material("general_cab", srgb("6E3B20"), 0.6)
GEN_TENDER = material("general_tender", srgb("8E2A22"), 0.6)
LNWR_BLACK = material("lnwr_black", srgb("232325"), 0.55)
LNWR_RED = material("lnwr_red", srgb("A8342A"), 0.6)
MET_OLIVE = material("met_olive", srgb("56652B"), 0.55)
MIDLAND_RED = material("midland_red", srgb("7D1D26"), 0.5)
CONS_BLACK = material("cons_black", srgb("1F1D1B"), 0.6)
CONS_WALNUT = material("cons_walnut", srgb("5C3A24"), 0.6)
GNR_GREEN = material("gnr_green", srgb("6F9B3F"), 0.5)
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


def ring(x, z, ro, ri, y0, w, mat, n=40):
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
        hx(r + 0.015, x - w / 2, x + w / 2, 0, z, mat, v=40)


def finish_model(name, flip=False):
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
            hy(r, -ylen / 2, ylen / 2, x, z, mat, v=8)
            hy(r * 0.8, -ylen / 2 - 0.004, -ylen / 2 + 0.002, x, z, end, v=8)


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
    """The Western & Atlantic's General, a Rogers 4-4-0 with outside cylinders and a balloon stack; 8.3 m."""
    red, cab, gold = GEN_RED, GEN_CAB, GOLD
    fz = 1.5
    # footplate, frames and pilot
    B((7.55, 2.0, 0.1), (0.3 - 0.15, 0, fz - 0.05), IRON)
    for s in (-1, 1):
        B((6.4, 0.06, 0.4), (0.45, s * 0.58, 1.2), BLACK)
        B((6.5, 0.04, 0.05), (0.45, s * 1.0, fz - 0.02), gold)
    B((0.22, 1.95, 0.32), (3.28, 0, 1.2), red)
    for s in (-1, 1):
        B((0.1, 0.08, 0.2), (3.42, s * 0.8, 1.2), BLACK)
    for k in range(7):
        t = k / 6
        xk = 4.2 - 0.75 * t
        wk = 0.05 + 1.9 * t
        B((0.045, wk, 0.05), (xk, 0, 0.5 + 0.38 * t), WOOD_DARK)
    for s in (-1, 1):
        tube((4.2, 0, 0.5), (3.42, s * 0.92, 0.9), 0.04, BLACK, v=8)
    B((0.1, 0.2, 0.2), (3.75, 0, 0.75), BLACK)
    # bogie and drivers
    bogie_wheels([3.0, 1.55], 0.38, red)
    for s in (-1, 1):
        B((1.9, 0.06, 0.16), (2.27, s * 0.6, 0.9), BLACK)
    B((0.2, 1.2, 0.2), (2.27, 0, 0.95), BLACK)
    p1 = wheelset(-0.2, 0.76, red, spokes=14, cr=0.28, phase=-0.55, cw=True, boss=0.14)
    p2 = wheelset(-2.2, 0.76, red, spokes=14, cr=0.28, phase=-0.55, cw=True, boss=0.14)
    coupling_rods([p1, p2])
    outside_cylinder([p1], 1.08, 0.72, BLACK, 1.95)
    # saddle and smokebox
    B((0.9, 1.1, 0.4), (2.7, 0, fz + 0.05), BLACK)
    cz, r = 2.1, 0.52
    hx(0.6, 2.45, 3.3, 0, cz, SMOKE, v=40)
    hx(0.62, 3.26, 3.34, 0, cz, SMOKE, v=40)
    smokebox_door(3.32, cz, 0.58)
    # boiler, lagging bands, firebox
    hx(r, -1.0, 2.45, 0, cz, red, v=40, r2=r)
    hx(r + 0.0, -1.0, 2.45, 0, cz, red, v=40)
    boiler_bands([2.35, 1.5, 0.6, -0.3], cz, r, BRASS, 0.07)
    hx(0.66, -2.0, -0.95, 0, cz + 0.05, red, v=40)
    boiler_bands([-1.0, -1.95], cz + 0.05, 0.66, BRASS, 0.07)
    for s in (-1, 1):
        B((1.05, 0.04, 0.22), (-1.45, s * 0.68, cz + 0.05), gold)
    # domes, sand box and valves
    vz(0.3, cz + r - 0.1, cz + r + 0.55, -0.35, 0, BRASS, v=24, r2=0.26)
    sph(0.27, (-0.35, 0, cz + r + 0.55), BRASS, (1, 1, 0.8))
    vz(0.19, cz + r - 0.08, cz + r + 0.35, 1.25, 0, BLACK, v=18, r2=0.16)
    sph(0.17, (1.25, 0, cz + r + 0.35), BLACK, (1, 1, 0.7), seg=14)
    safety_valves(-1.45, cz + 0.05 + 0.62)
    # balloon stack
    sx = 2.7
    vz(0.24, cz + r - 0.05, cz + r + 0.2, sx, 0, BLACK, v=24, r2=0.2)
    vz(0.2, cz + r + 0.2, cz + r + 1.05, sx, 0, BLACK, v=24, r2=0.12)
    vz(0.12, cz + r + 1.05, cz + r + 1.5, sx, 0, BLACK, v=24, r2=0.46)
    vz(0.46, cz + r + 1.5, cz + r + 1.62, sx, 0, BLACK, v=28)
    vz(0.5, cz + r + 1.62, cz + r + 1.66, sx, 0, IRON, v=28)
    vz(0.12, cz + r + 1.66, cz + r + 1.75, sx, 0, BLACK, v=16, r2=0.02)
    # headlamp and bell
    B((0.08, 0.2, 0.1), (3.12, 0, cz + r + 0.02), BLACK)
    B((0.3, 0.3, 0.34), (3.12, 0, cz + r + 0.24), BLACK)
    B((0.02, 0.2, 0.22), (3.28, 0, cz + r + 0.25), GLASS)
    B((0.34, 0.34, 0.04), (3.12, 0, cz + r + 0.43), gold)
    vz(0.05, cz + r + 0.43, cz + r + 0.55, 3.12, 0, BLACK, v=10)
    bell(1.7, cz + r - 0.05)
    # splasher over the front driver
    for s in (-1, 1):
        arcband(-0.2, 0.76, 0.8, 0.84, 0, math.pi, s * 0.92 - 0.02, 0.04, red)
        arcband(-0.2, 0.76, 0.8, 0.86, 0.15, math.pi - 0.15, s * 0.72, 0.2, red)
    # the cab: wooden, with a curved roof, windows and a gilt frieze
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
    roof_arc(x0, x1, 1.0, 3.28, 0.3, 0.06, GEN_CAB, overhang=0.1)
    B((x1 - x0, 1.92, 0.04), ((x0 + x1) / 2, 0, fz + 0.02), WOOD_DARK)
    B((0.08, 0.9, 0.5), (x0 + 0.05, 0, fz + 0.3), cab)
    B((0.14, 0.4, 0.14), (-4.15, 0, fz - 0.15), BLACK)
    lamp_iron(-4.05, fz + 0.3)
    finish_model("eng_general")


def tender_general():
    """A four-wheeled wood tender, 5.1 m, with a rack of cordwood; red with gilt lettering."""
    zf = 0.95
    B((4.7, 0.1, 0.12), (0, -0.62, zf), BLACK)
    B((4.7, 0.1, 0.12), (0, 0.62, zf), BLACK)
    B((0.14, 2.0, 0.18), (2.45, 0, zf + 0.04), WOOD_DARK)
    B((0.14, 2.0, 0.18), (-2.45, 0, zf + 0.04), WOOD_DARK)
    B((4.9, 2.3, 0.1), (0, 0, zf + 0.12), WOOD_DARK)
    for s in (-1, 1):
        B((4.9, 0.08, 0.8), (0, s * 1.1, zf + 0.57), GEN_TENDER)
        B((4.9, 0.1, 0.06), (0, s * 1.12, zf + 0.97), GOLD)
        B((3.6, 0.02, 0.1), (0, s * 1.15, zf + 0.57), GOLD)
    B((0.08, 2.3, 0.8), (2.4, 0, zf + 0.57), GEN_TENDER)
    B((0.08, 2.3, 0.8), (-2.4, 0, zf + 0.57), GEN_TENDER)
    B((4.7, 2.1, 0.06), (0, 0, zf + 0.97), WOOD_DARK)
    cordwood(-2.2, 2.2, zf + 0.97, 5, 2.0)
    for x in (-2.35, 2.35):
        for s in (-1, 1):
            B((0.08, 0.08, 1.0), (x, s * 1.05, zf + 1.45), WOOD_DARK)
    for x in (-1.3, 1.3):
        for s in (-1, 1):
            B((0.12, 0.04, 0.12), (x, s * 1.16, 0.6), BLACK)
    B((0.28, 0.2, 0.2), (2.6, 0, zf - 0.02), BLACK)
    B((0.3, 0.2, 0.2), (-2.6, 0, zf - 0.02), BLACK)
    wheelset(1.3, 0.46, GEN_RED, spokes=10, boss=0.09)
    wheelset(-1.3, 0.46, GEN_RED, spokes=10, boss=0.09)
    for s in (-1, 1):
        B((0.6, 0.03, 0.04), (1.3, s * 1.0, zf - 0.06), BLACK)
    vz(0.02, zf + 1.8, zf + 2.3, -2.3, 1.0, BLACK, v=8)
    finish_model("tnd_general")


# ---------------------------------------------------------------- 2. LNWR DX Goods 0-6-0, 1858


def splasher_outside(x, R, zbase, y_in, y_out, mat, gap=0.04):
    """A half-round splasher over a wheel of radius R at x: curved top and an outer wall."""
    arcband(x, R, R + gap, R + gap + 0.04, 0, math.pi, y_in, y_out - y_in, mat)
    disc_segment(x, R, R + gap + 0.04, y_out - 0.03, 0.03, mat)


def dx_goods():
    """LNWR DX Goods: 0-6-0 of 1858 with inside cylinders, 5 ft 2 in wheels, a half cab; 8.4 m."""
    fz, cz, rb = 1.35, 2.1, 0.62
    B((7.6, 2.3, 0.08), (0.0, 0, fz - 0.04), LNWR_BLACK)
    for s in (-1, 1):
        B((7.6, 0.05, 0.3), (0, s * 1.15, fz - 0.15), LNWR_BLACK)
        B((6.2, 0.05, 0.4), (0.2, s * 0.56, 1.0), BLACK)
    buffers(4.2, 1, 1.05, LNWR_RED)
    buffers(-4.2, -1, 1.05, LNWR_RED)
    # wheels, six coupled
    pins = [wheelset(x, 0.79, BLACK, spokes=14, cr=0.3, phase=-0.5, cw=True, boss=0.13) for x in (1.95, -0.39, -2.83)]
    coupling_rods(pins)
    for x in (1.95, -0.39, -2.83):
        splasher_outside(x, 0.79, fz, 0.62, 1.0, LNWR_BLACK)
        B((0.5, 0.05, 0.12), (x, -1.0, 1.05), LNWR_BLACK)
    for s in (-1, 1):
        B((0.03, 0.02, 0.55), (-0.39, s * 1.0, 1.0), GOLD)
    # smokebox, boiler and firebox
    hx(0.64, 2.9, 3.75, 0, cz, SMOKE, v=40)
    smokebox_door(3.75, cz, 0.6)
    hx(rb, -0.35, 2.9, 0, cz, LNWR_BLACK, v=40)
    boiler_bands([2.8, 1.5, 0.3], cz, rb, BRASS, 0.05)
    hx(0.68, -2.25, -0.35, 0, cz + 0.04, LNWR_BLACK, v=40)
    B((1.9, 1.5, 0.45), (-1.3, 0, fz + 0.28), LNWR_BLACK)
    boiler_bands([-0.4], cz + 0.04, 0.68, BRASS, 0.05)
    # chimney, dome and valves
    vz(0.2, cz + rb - 0.04, cz + rb + 0.35, 3.35, 0, LNWR_BLACK, v=24, r2=0.17)
    vz(0.17, cz + rb + 0.35, cz + rb + 1.0, 3.35, 0, LNWR_BLACK, v=24, r2=0.2)
    vz(0.24, cz + rb + 1.0, cz + rb + 1.08, 3.35, 0, COPPER, v=28)
    vz(0.3, cz + rb - 0.1, cz + rb + 0.45, 0.9, 0, BRASS, v=28, r2=0.27)
    sph(0.28, (0.9, 0, cz + rb + 0.45), BRASS, (1, 1, 0.7))
    safety_valves(-1.0, cz + 0.04 + 0.66)
    # weatherboard and cab roof
    B((0.07, 2.1, 1.9), (-2.35, 0, fz + 0.95), LNWR_BLACK)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.4, s * 0.55, fz + 1.2), GLASS)
        B((0.04, 0.56, 0.06), (-2.4, s * 0.55, fz + 1.5), BRASS)
    for s in (-1, 1):
        B((1.55, 0.05, 1.1), (-3.1, s * 1.0, fz + 0.65), LNWR_BLACK)
        B((0.06, 0.06, 1.55), (-3.85, s * 1.0, fz + 0.9), LNWR_BLACK)
    roof_arc(-3.95, -2.3, 1.05, fz + 1.7, 0.2, 0.06, LNWR_BLACK, overhang=0.0)
    B((1.2, 1.5, 0.35), (-3.3, 0, fz + 0.18), LNWR_BLACK)
    B((0.5, 0.06, 0.35), (-2.4, -0.8, fz + 0.9), BRASS)
    # inside gear hints: the cylinders' covers and the sandboxes under the boiler
    for s in (-1, 1):
        B((0.5, 0.1, 0.35), (2.55, s * 0.62, 1.05), LNWR_BLACK)
    B((0.6, 1.3, 0.3), (2.7, 0, 1.25), LNWR_BLACK)
    for s in (-1, 1):
        B((0.35, 0.1, 0.45), (-1.3, s * 0.95, 0.6), LNWR_BLACK)
    finish_model("eng_dx_goods")


def tender_dx():
    """A six-wheeled LNWR tender, 6.3 m, with a coal load and coal rails."""
    zf = 0.95
    for s in (-1, 1):
        B((5.9, 0.08, 0.3), (0, s * 0.66, zf), BLACK)
    B((5.9, 2.2, 0.1), (0, 0, zf + 0.1), LNWR_BLACK)
    B((5.4, 2.3, 1.25), (0, 0, zf + 0.78), LNWR_BLACK)
    B((5.45, 2.35, 0.05), (0, 0, zf + 1.42), BRASS)
    B((2.4, 1.3, 0.08), (-1.5, 0, zf + 1.43), LNWR_BLACK)
    B((0.07, 2.3, 0.5), (-2.65, 0, zf + 1.65), LNWR_BLACK)
    B((0.07, 2.3, 0.5), (2.65, 0, zf + 1.65), LNWR_BLACK)
    for s in (-1, 1):
        B((5.3, 0.06, 0.5), (0, s * 1.15, zf + 1.65), LNWR_BLACK)
        B((1.3, 0.55, 0.5), (2.0, s * 0.82, zf + 1.65), LNWR_BLACK)
    coal_heap(-2.5, 2.6, 1.05, zf + 1.8, 0.35, 11)
    B((0.8, 0.7, 0.04), (1.8, 0, zf + 1.46), IRON)
    vz(0.03, zf + 1.4, zf + 2.2, 2.55, 0.95, IRON, v=8)
    B((0.3, 0.02, 0.3), (2.55, 0.95, zf + 2.25), IRON)
    buffers(3.15, 1, zf + 0.0, LNWR_RED)
    buffers(-3.15, -1, zf + 0.0, LNWR_RED)
    for x in (-2.13, 0, 2.13):
        wheelset(x, 0.61, BLACK, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), BLACK)
    for s in (-1, 1):
        B((4.3, 0.05, 0.05), (0, s * 0.88, 0.5), IRON)
    finish_model("tnd_dx_goods")


# ---------------------------------------------------------------- 3. Metropolitan A class 4-4-0T, 1864


def met_a():
    """Metropolitan Railway A class: Beyer Peacock 4-4-0 condensing tank, 5 ft 9 in wheels; 10.0 m."""
    fz, cz, rb = 1.25, 2.0, 0.6
    B((9.0, 2.35, 0.08), (0, 0, fz - 0.04), MET_OLIVE)
    for s in (-1, 1):
        B((9.0, 0.05, 0.28), (0, s * 1.17, fz - 0.14), MET_OLIVE)
        B((7.8, 0.05, 0.4), (0.2, s * 0.56, 0.95), BLACK)
    buffers(5.0, 1, 1.05, BEAM_RED)
    buffers(-5.0, -1, 1.05, BEAM_RED)
    bogie_wheels([3.4, 1.9], 0.46, BLACK)
    for s in (-1, 1):
        B((1.9, 0.06, 0.16), (2.65, s * 0.62, 0.85), BLACK)
    pins = [wheelset(x, 0.875, BLACK, spokes=14, cr=0.28, phase=-0.5, cw=True, boss=0.14) for x in (0.0, -2.45)]
    coupling_rods(pins)
    for x in (0.0, -2.45):
        splasher_outside(x, 0.875, fz, 0.8, 1.05, MET_OLIVE, gap=0.03)
        B((0.7, 0.04, 0.2), (x, -1.07, 1.35), GOLD)
    # smokebox, boiler, firebox
    hx(0.62, 2.45, 3.4, 0, cz, SMOKE, v=40)
    smokebox_door(3.4, cz, 0.58)
    hx(rb, -1.0, 2.45, 0, cz, MET_OLIVE, v=40)
    boiler_bands([2.3, 1.3, 0.3, -0.7], cz, rb, BRASS, 0.05)
    hx(0.66, -2.2, -1.0, 0, cz + 0.04, MET_OLIVE, v=40)
    B((1.5, 1.3, 0.9), (-1.6, 0, fz + 0.5), MET_OLIVE)
    # chimney, dome, valves
    vz(0.19, cz + rb - 0.04, cz + rb + 0.3, 3.0, 0, BLACK, v=24, r2=0.15)
    vz(0.15, cz + rb + 0.3, cz + rb + 0.75, 3.0, 0, BLACK, v=24, r2=0.19)
    vz(0.23, cz + rb + 0.75, cz + rb + 0.82, 3.0, 0, COPPER, v=28)
    vz(0.28, cz + rb - 0.1, cz + rb + 0.38, 0.6, 0, BRASS, v=28, r2=0.24)
    sph(0.25, (0.6, 0, cz + rb + 0.38), BRASS, (1, 1, 0.7))
    safety_valves(-1.6, cz + 0.04 + 0.66)
    # side tanks with sloping tops and the condensing pipes
    for s in (-1, 1):
        y = s * 0.9
        B((3.6, 0.07, 1.0), (0.25, s * 1.05, fz + 0.55), MET_OLIVE)
        B((3.6, 0.9, 0.06), (0.25, s * 0.62, fz + 1.07), MET_OLIVE)
        B((0.07, 0.9, 1.0), (2.05, y - s * 0.3, fz + 0.55), MET_OLIVE)
        B((0.07, 0.9, 1.0), (-1.55, y - s * 0.3, fz + 0.55), MET_OLIVE)
        B((3.65, 0.1, 0.05), (0.25, s * 1.05, fz + 1.05), BRASS)
        B((0.75, 0.02, 0.4), (0.25, s * 1.095, fz + 0.58), GOLD)
        tube((2.9, s * 0.62, cz - 0.05), (2.6, s * 0.85, fz + 1.25), 0.08, IRON)
        tube((2.6, s * 0.85, fz + 1.25), (2.2, s * 0.85, fz + 1.12), 0.08, IRON)
        sph(0.09, (2.6, s * 0.85, fz + 1.25), IRON, seg=10)
        B((0.35, 0.14, 0.1), (2.05, s * 0.85, fz + 1.12), BRASS)
        hx(0.12, 2.05, 2.4, s * 0.62, cz + rb + 0.06, IRON, v=12)
    # cab with a rear bunker
    B((0.07, 2.2, 2.1), (-2.2, 0, fz + 1.05), MET_OLIVE)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.24, s * 0.58, fz + 1.35), GLASS)
        B((1.9, 0.05, 1.3), (-3.2, s * 1.05, fz + 0.7), MET_OLIVE)
        B((0.05, 0.4, 0.55), (-3.2, s * 1.09, fz + 1.35), GLASS)
        B((0.07, 0.07, 1.8), (-4.15, s * 1.05, fz + 0.95), MET_OLIVE)
    B((0.07, 2.2, 1.0), (-4.15, 0, fz + 0.55), MET_OLIVE)
    roof_arc(-4.2, -2.15, 1.1, fz + 1.8, 0.22, 0.06, MET_OLIVE, overhang=0.0)
    B((1.5, 1.6, 0.9), (-3.4, 0, fz + 0.5), COAL)
    finish_model("eng_met_a")


# ---------------------------------------------------------------- 4. Midland 158A (Kirtley 2-4-0, 1866)


def midland_158a():
    """Midland Railway No. 158A: Kirtley 2-4-0 with 6 ft 2.5 in wheels and deep outside frames; 8.5 m."""
    fz, cz, rb = 1.42, 2.08, 0.64
    red = MIDLAND_RED
    B((7.6, 2.2, 0.08), (0, 0, fz - 0.04), red)
    for s in (-1, 1):
        B((7.6, 0.05, 0.18), (0, s * 1.1, fz - 0.1), red)
        B((6.4, 0.04, 0.5), (0.0, s * 0.9, 1.0), IRON)
    buffers(4.25, 1, 1.05, BEAM_RED)
    buffers(-4.25, -1, 1.05, BEAM_RED)
    wheelset(2.05, 0.635, red, spokes=12, boss=0.1)
    pins = [wheelset(x, 0.945, red, spokes=16, cr=0.3, phase=-0.5, cw=True, boss=0.15) for x in (0.1, -2.4)]
    coupling_rods(pins)
    for x in (0.1, -2.4):
        splasher_outside(x, 0.945, fz, 0.64, 1.0, red, gap=0.035)
        for s in (-1, 1):
            B((0.8, 0.02, 0.2), (x, s * 1.015, fz + 0.3), GOLD)
    # smokebox, boiler, firebox
    hx(0.66, 2.95, 3.8, 0, cz, SMOKE, v=40)
    smokebox_door(3.8, cz, 0.62)
    hx(rb, -0.5, 2.95, 0, cz, red, v=40)
    boiler_bands([2.85, 1.7, 0.6, -0.4], cz, rb, BRASS, 0.05)
    hx(0.7, -2.4, -0.5, 0, cz + 0.05, red, v=40)
    B((1.8, 1.5, 0.45), (-1.45, 0, fz + 0.25), red)
    # chimney: slender, flared at the foot, brass-capped
    vz(0.21, cz + rb - 0.04, cz + rb + 0.3, 3.45, 0, SMOKE, v=24, r2=0.14)
    vz(0.14, cz + rb + 0.3, cz + rb + 0.95, 3.45, 0, SMOKE, v=24, r2=0.17)
    vz(0.21, cz + rb + 0.95, cz + rb + 1.03, 3.45, 0, BRASS, v=28)
    # a low brass dome and the tall Salter-valve column on the firebox
    vz(0.34, cz + rb - 0.12, cz + rb + 0.3, 0.9, 0, BRASS, v=28, r2=0.3)
    sph(0.31, (0.9, 0, cz + rb + 0.3), BRASS, (1, 1, 0.55))
    vz(0.12, cz + 0.05 + 0.66, cz + 0.05 + 1.0, -1.7, 0, BRASS, v=20, r2=0.1)
    sph(0.11, (-1.7, 0, cz + 0.05 + 1.0), BRASS, seg=14)
    B((0.55, 0.05, 0.03), (-1.7, 0, cz + 0.05 + 0.75), STEEL)
    # cab: spectacle plate, side sheets and a roof
    B((0.07, 2.1, 1.9), (-2.45, 0, fz + 0.95), red)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.5, s * 0.55, fz + 1.2), GLASS)
        B((1.5, 0.05, 1.1), (-3.2, s * 1.0, fz + 0.55), red)
        B((1.5, 0.05, 0.04), (-3.2, s * 1.03, fz + 1.1), GOLD)
    roof_arc(-3.95, -2.42, 1.05, fz + 1.75, 0.2, 0.06, red)
    B((0.07, 2.05, 0.7), (-3.9, 0, fz + 0.35), red)
    # inside gear under the boiler
    B((0.7, 1.4, 0.3), (2.7, 0, 1.3), BLACK)
    for s in (-1, 1):
        B((0.5, 0.1, 0.4), (2.65, s * 0.62, 0.9), BLACK)
    finish_model("eng_midland_158a")


def tender_midland():
    """A six-wheeled Midland tender in crimson lake, 6.2 m, with toolboxes and a coal load."""
    zf = 0.95
    red = MIDLAND_RED
    for s in (-1, 1):
        B((5.8, 0.08, 0.3), (0, s * 0.66, zf), BLACK)
    B((5.8, 2.2, 0.1), (0, 0, zf + 0.1), BLACK)
    B((5.3, 2.28, 1.2), (0, 0, zf + 0.75), red)
    B((5.35, 2.33, 0.05), (0, 0, zf + 1.38), BRASS)
    for s in (-1, 1):
        B((3.4, 0.02, 0.5), (0.0, s * 1.15, zf + 0.78), GOLD)
        B((3.3, 0.02, 0.4), (0.0, s * 1.155, zf + 0.78), red)
    B((5.2, 2.2, 0.08), (0, 0, zf + 1.4), red)
    B((0.07, 2.28, 0.5), (-2.6, 0, zf + 1.62), red)
    for s in (-1, 1):
        B((5.2, 0.06, 0.45), (0, s * 1.12, zf + 1.6), red)
        B((1.0, 0.75, 0.45), (2.15, s * 0.72, zf + 1.62), red)
    B((0.07, 2.28, 0.5), (2.6, 0, zf + 1.62), red)
    coal_heap(-2.5, 1.5, 1.05, zf + 1.65, 0.38, 5)
    vz(0.2, zf + 1.4, zf + 1.5, 0.4, 0.2, BRASS, v=20)
    for x in (-2.1, 0.1):
        B((1.0, 0.55, 0.06), (x, 0, zf + 1.43), IRON)
    vz(0.03, zf + 1.4, zf + 2.1, -2.5, 0.98, IRON, v=8)
    hx(0.14, -2.5 - 0.08, -2.5 + 0.08, 0.98, zf + 2.15, IRON, v=14)
    buffers(3.1, 1, zf, BEAM_RED)
    buffers(-3.1, -1, zf, BEAM_RED)
    for x in (-2.0, 0, 2.0):
        wheelset(x, 0.635, red, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), BLACK)
    finish_model("tnd_midland_158a")


# ---------------------------------------------------------------- 5. Lehigh Valley Consolidation 2-8-0, 1866


def consolidation():
    """Lehigh Valley No. 63, a Baldwin Consolidation 2-8-0: outside cylinders, a straight stack, a wooden cab; 10.6 m."""
    fz, cz, rb = 1.45, 2.15, 0.7
    blk = CONS_BLACK
    # footplate, frames and pilot
    B((9.2, 2.2, 0.1), (-0.15, 0, fz - 0.05), IRON)
    for s in (-1, 1):
        B((8.4, 0.07, 0.5), (0.0, s * 0.55, 1.1), BLACK)
        B((9.3, 0.04, 0.05), (-0.1, s * 1.1, fz - 0.02), BRASS)
    B((0.24, 2.0, 0.34), (4.1, 0, 1.1), CONS_WALNUT)
    for k in range(8):
        t = k / 7
        B((0.045, 0.05 + 2.0 * t, 0.05), (5.3 - 1.2 * t, 0, 0.45 + 0.5 * t), WOOD_DARK)
    for s in (-1, 1):
        tube((5.3, 0, 0.45), (4.1, s * 1.0, 0.95), 0.045, BLACK, v=8)
    B((0.2, 0.3, 0.2), (4.35, 0, 1.0), BLACK)
    # pony truck and four coupled axles
    wheelset(3.4, 0.36, BLACK, spokes=8, boss=0.07)
    B((0.2, 1.3, 0.2), (3.4, 0, 0.95), BLACK)
    xs = (1.35, -0.12, -1.59, -3.06)
    pins = [wheelset(x, 0.635, BLACK, spokes=12, cr=0.3, phase=-0.5, cw=True, boss=0.11) for x in xs]
    coupling_rods(pins)
    outside_cylinder([pins[0]], 1.1, 0.8, blk, 2.3)
    for x in xs[:3]:
        for s in (-1, 1):
            B((0.6, 0.03, 0.04), (x, s * 0.95, 1.15), IRON)
    # smokebox and boiler
    hx(0.72, 3.4, 4.3, 0, cz, SMOKE, v=40)
    smokebox_door(4.3, cz, 0.68)
    hx(rb, -2.2, 3.4, 0, cz, blk, v=40, r2=rb - 0.03)
    boiler_bands([3.3, 2.2, 1.0, -0.2, -1.4], cz, rb, BRASS, 0.07)
    hx(0.84, -4.1, -2.2, 0, cz + 0.05, blk, v=40)
    boiler_bands([-2.3, -4.0], cz + 0.05, 0.84, BRASS, 0.07)
    # tall straight stack
    sx = 3.85
    vz(0.3, cz + rb - 0.05, cz + rb + 0.15, sx, 0, BLACK, v=24, r2=0.21)
    vz(0.2, cz + rb + 0.15, cz + rb + 1.7, sx, 0, BLACK, v=24)
    vz(0.26, cz + rb + 1.7, cz + rb + 1.8, sx, 0, BLACK, v=28)
    vz(0.22, cz + rb + 1.8, cz + rb + 1.84, sx, 0, SMOKE, v=24)
    # domes, bell, lamp
    vz(0.34, cz + rb - 0.12, cz + rb + 0.5, 0.4, 0, BRASS, v=28, r2=0.3)
    sph(0.31, (0.4, 0, cz + rb + 0.5), BRASS, (1, 1, 0.7))
    vz(0.2, cz + rb - 0.1, cz + rb + 0.4, 2.0, 0, BLACK, v=20, r2=0.17)
    sph(0.18, (2.0, 0, cz + rb + 0.4), BLACK, (1, 1, 0.7), seg=14)
    vz(0.2, cz + 0.05 + 0.84 - 0.1, cz + 0.05 + 0.84 + 0.2, -3.0, 0, BRASS, v=20, r2=0.18)
    safety_valves(-2.7, cz + 0.05 + 0.84)
    bell(1.3, cz + rb - 0.05)
    B((0.4, 0.4, 0.5), (3.4, 0, cz + rb + 0.4), BRASS)
    B((0.02, 0.28, 0.32), (3.61, 0, cz + rb + 0.42), GLASS)
    add(bm.cylinder(0.3, 0.2, (3.4, 0, cz + rb + 0.75), BLACK, vertices=4, radius2=0.14))
    vz(0.02, cz + rb, cz + rb + 0.15, 3.4, 0, BLACK, v=8)
    # wooden cab
    x0, x1 = -5.3, -3.2
    for s in (-1, 1):
        y = s * 1.0
        B((x1 - x0, 0.06, 0.5), ((x0 + x1) / 2, y, fz + 0.3), CONS_WALNUT)
        B((x1 - x0, 0.06, 0.4), ((x0 + x1) / 2, y, 3.1), CONS_WALNUT)
        for x in (x0 + 0.04, x1 - 0.04, (x0 + x1) / 2):
            B((0.1, 0.07, 1.6), (x, y, fz + 1.1), CONS_WALNUT)
        for x in (x0 + 0.5, x1 - 0.5):
            B((0.55, 0.03, 0.75), (x, y, 2.45), GLASS)
        B((x1 - x0, 0.03, 0.04), ((x0 + x1) / 2, y - s * 0.035, 3.0), BRASS)
    B((0.07, 2.0, 1.6), (x1, 0, fz + 0.85), CONS_WALNUT)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (x1 + 0.04, s * 0.55, 2.45), GLASS)
    roof_arc(x0, x1, 1.05, 3.28, 0.26, 0.06, CONS_WALNUT, overhang=0.12)
    B((0.9, 0.9, 0.06), (-4.2, 0, 3.58), CONS_WALNUT)
    B((0.9, 0.04, 0.22), (-4.2, 0, 3.66), CONS_WALNUT)
    B((x1 - x0, 2.0, 0.04), ((x0 + x1) / 2, 0, fz + 0.02), WOOD_DARK)
    B((0.14, 0.4, 0.14), (-5.4, 0, fz - 0.15), BLACK)
    finish_model("eng_consolidation")


def tender_consolidation():
    """An eight-wheeled tender on two bogies, 7.2 m, with a coal pile and a water hatch."""
    zf = 1.0
    B((6.4, 2.3, 0.12), (0, 0, zf), IRON)
    B((6.8, 2.3, 0.12), (0, 0, zf - 0.06), BLACK)
    B((6.2, 2.4, 1.1), (0, 0, zf + 0.68), CONS_BLACK)
    B((6.3, 2.45, 0.06), (0, 0, zf + 1.26), BRASS)
    B((6.0, 2.2, 0.08), (0, 0, zf + 1.28), CONS_BLACK)
    B((0.07, 2.4, 0.55), (-3.0, 0, zf + 1.55), CONS_BLACK)
    for s in (-1, 1):
        B((6.1, 0.07, 0.5), (0.2, s * 1.18, zf + 1.55), CONS_BLACK)
    B((0.07, 2.4, 0.9), (3.0, 0, zf + 1.45), CONS_BLACK)
    coal_heap(-2.9, 2.8, 1.1, zf + 1.4, 0.55, 9, n=110)
    vz(0.3, zf + 1.28, zf + 1.34, 2.0, 0, IRON, v=20)
    vz(0.02, zf + 1.3, zf + 1.4, 2.2, 0.0, BRASS, v=8)
    for s in (-1, 1):
        B((0.04, 0.02, 0.6), (-2.2, s * 1.2, zf + 0.7), BRASS)
    B((0.5, 0.24, 0.3), (3.45, 0, zf - 0.05), BLACK)
    B((0.5, 0.24, 0.3), (-3.45, 0, zf - 0.05), BLACK)
    B((0.14, 0.3, 0.18), (-3.55, 0, zf - 0.1), IRON)
    for cx in (1.9, -1.9):
        B((2.4, 1.5, 0.14), (cx, 0, 0.75), BLACK)
        for dx in (-0.55, 0.55):
            wheelset(cx + dx, 0.42, BLACK, spokes=10, boss=0.08)
        for s in (-1, 1):
            B((1.2, 0.05, 0.3), (cx, s * 0.55, 0.65), BLACK)
    finish_model("tnd_consolidation")


# ---------------------------------------------------------------- 6. GNR Stirling Single 4-2-2, 1870


def stirling():
    """Great Northern Stirling Single: a 4-2-2 with one 8 ft 1 in driving wheel, domeless boiler, apple green; 8.6 m."""
    fz, cz, rb = 1.4, 2.2, 0.66
    gr = GNR_GREEN
    B((7.7, 2.15, 0.08), (0, 0, fz - 0.04), gr)
    for s in (-1, 1):
        B((7.7, 0.05, 0.22), (0, s * 1.075, fz - 0.11), gr)
        B((6.8, 0.05, 0.45), (0.0, s * 0.56, 1.0), BLACK)
    buffers(4.3, 1, 1.05, BEAM_RED)
    buffers(-4.3, -1, 1.05, BEAM_RED)
    bogie_wheels([2.95, 1.0], 0.58, BLACK)
    for s in (-1, 1):
        B((2.3, 0.06, 0.2), (1.98, s * 0.62, 0.85), BLACK)
    wheelset(-0.55, 1.232, gr, spokes=20, cw=True, boss=0.2, cr=0.0, phase=-0.5)
    wheelset(-3.1, 0.61, BLACK, spokes=12, boss=0.1)
    # the huge splasher over the driving wheel, with its brass beading
    for s in (-1, 1):
        y_in, y_out = (0.64, 0.98) if s > 0 else (-0.98, -0.64)
        arcband(-0.55, 1.232, 1.28, 1.32, 0.0, math.pi, y_in, y_out - y_in, gr)
        disc_segment(-0.55, 1.232, 1.32, (y_out - 0.03) if s > 0 else y_in, 0.03, gr)
        arcband(-0.55, 1.232, 1.3, 1.34, 0.02, math.pi - 0.02, (y_out - 0.01) if s > 0 else y_in - 0.01, 0.02, BRASS)
        B((0.9, 0.02, 0.28), (-0.55, s * 1.005, 1.9), GOLD)
    # smokebox, domeless boiler, firebox
    hx(0.69, 3.0, 3.9, 0, cz, SMOKE, v=40)
    smokebox_door(3.9, cz, 0.65)
    hx(rb, -1.6, 3.0, 0, cz, gr, v=40)
    boiler_bands([2.9, 1.9, 0.7, -0.5], cz, rb, BRASS, 0.05)
    hx(0.72, -2.7, -1.6, 0, cz + 0.05, gr, v=40)
    B((1.8, 1.55, 0.3), (-2.0, 0, fz + 0.15), gr)
    # chimney and the polished safety-valve cover
    cx = 3.55
    vz(0.2, cz + rb - 0.04, cz + rb + 0.3, cx, 0, SMOKE, v=24, r2=0.15)
    vz(0.15, cz + rb + 0.3, cz + rb + 0.85, cx, 0, SMOKE, v=24, r2=0.17)
    vz(0.2, cz + rb + 0.85, cz + rb + 0.95, cx, 0, COPPER, v=28)
    vz(0.28, cz + 0.05 + 0.7 - 0.1, cz + 0.05 + 0.75, -1.9, 0, BRASS, v=28)
    sph(0.28, (-1.9, 0, cz + 0.05 + 0.75), BRASS, (1, 1, 0.7))
    vz(0.04, cz + 0.05 + 0.75, cz + 0.05 + 1.0, -1.9, 0, BRASS, v=8)
    # cab with a rounded roof
    B((0.07, 2.0, 1.85), (-2.9, 0, fz + 0.92), gr)
    for s in (-1, 1):
        B((0.04, 0.5, 0.55), (-2.95, s * 0.5, fz + 1.2), GLASS)
        B((0.04, 0.56, 0.06), (-2.95, s * 0.5, fz + 1.5), BRASS)
        B((1.45, 0.05, 1.0), (-3.62, s * 0.98, fz + 0.5), gr)
        B((1.45, 0.03, 0.04), (-3.62, s * 1.0, fz + 1.0), BRASS)
        B((0.07, 0.07, 1.55), (-4.3, s * 0.98, fz + 0.78), gr)
    roof_arc(-4.35, -2.88, 1.02, fz + 1.7, 0.2, 0.06, gr, overhang=0.0)
    B((0.07, 2.0, 0.8), (-4.3, 0, fz + 0.4), gr)
    # inside cylinders, sandboxes, ashpan hints
    for s in (-1, 1):
        B((0.7, 0.1, 0.4), (3.0, s * 0.62, 1.05), BLACK)
    B((0.6, 1.3, 0.3), (3.1, 0, 1.25), BLACK)
    finish_model("eng_stirling")


def tender_stirling():
    """A six-wheeled GNR tender, 6.4 m, with coal rails and a heaped load; apple green with a black frame."""
    zf = 0.95
    gr = GNR_GREEN
    for s in (-1, 1):
        B((6.0, 0.08, 0.3), (0, s * 0.66, zf), BLACK)
    B((6.0, 2.2, 0.1), (0, 0, zf + 0.1), BLACK)
    B((5.5, 2.28, 1.2), (0, 0, zf + 0.75), gr)
    B((5.55, 2.33, 0.05), (0, 0, zf + 1.37), GNR_DARK)
    for s in (-1, 1):
        B((3.5, 0.02, 0.45), (0, s * 1.15, zf + 0.78), GNR_DARK)
        B((3.3, 0.02, 0.3), (0, s * 1.16, zf + 0.78), gr)
        B((3.0, 0.02, 0.05), (0, s * 1.165, zf + 0.78), GOLD)
    B((5.4, 2.2, 0.08), (0, 0, zf + 1.4), gr)
    B((0.07, 2.28, 0.5), (-2.7, 0, zf + 1.62), gr)
    B((0.07, 2.28, 0.5), (2.7, 0, zf + 1.62), gr)
    for s in (-1, 1):
        B((5.4, 0.06, 0.45), (0, s * 1.12, zf + 1.6), gr)
        for x in (-1.35, 0, 1.35):
            B((0.04, 0.05, 0.4), (x, s * 1.12, zf + 1.65), GNR_DARK)
    coal_heap(-2.6, 1.8, 1.05, zf + 1.65, 0.4, 21)
    B((0.9, 0.55, 0.05), (2.2, 0, zf + 1.43), IRON)
    vz(0.2, zf + 1.4, zf + 1.48, 0.9, 0.25, BRASS, v=20)
    vz(0.03, zf + 1.4, zf + 2.1, 2.62, 1.0, IRON, v=8)
    hx(0.13, 2.62 - 0.07, 2.62 + 0.07, 1.0, zf + 2.15, IRON, v=14)
    buffers(3.2, 1, zf, BEAM_RED)
    buffers(-3.2, -1, zf, BEAM_RED)
    for x in (-2.1, 0, 2.1):
        wheelset(x, 0.61, gr, spokes=10, boss=0.1)
        for s in (-1, 1):
            B((0.4, 0.04, 0.5), (x, s * 0.9, 0.95), BLACK)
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
