"""Builds the five station levels in true metres: station_l1.glb to station_l5.glb.

Run: blender -b --factory-startup --python godot/blender/build_stations.py -- OUT_DIR [NAME ...]

x runs along the track, -y towards the viewer, z up. The served track's centre line is y = -7.6, the
platform edge y = -6.0, a second track (levels 3 to 5) lies at y = -12.6 with an island platform
from y = -14.2 to -16. Platforms are 0.9 m high. The track itself is not modelled.

Levels follow the game's first look of each: 1 Wauseon (Ohio) depot, 2 Chester (Vermont), 3 Point of
Rocks (Maryland), 4 Jackson (Michigan) with a train shed, 5 Debrecen (1902) with a train shed.
"""

import math
import random
import sys
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
from build_models import (
    BLACK,
    BRASS,
    BRICK,
    DOOR_GREEN,
    FRAME,
    GLASS,
    GOLD,
    PLINTH,
    SIGN,
    SLATE,
    STONE,
    body,
    box,
    clear,
    cylinder,
    finish,
    gable_roof,
    material,
    prism,
    srgb,
    text,
)
from building_kit import GERANIUM, MARIGOLD, WHITE, Paint, cuts
from mathutils import Vector, noise
from station_kit import Station, between, off_line
from train_people import Look

OUT = Path(sys.argv[sys.argv.index("--") + 1])

CLAPBOARD = material("clapboard", srgb("D9D1B8"), 0.95)
DADO = material("dado", srgb("A89C80"), 0.95)
SHINGLE = material("shingle", srgb("6B665D"), 0.95)
BRICK_ORANGE = material("brick_orange", srgb("B0583A"), 0.95)
BRICK_DARK = material("brick_dark", srgb("7A3A2C"), 0.95)
BRICK_PAVING = material("brick_paving", srgb("A8654A"), 0.95)
CREAM = material("cream", srgb("E4D9BE"), 0.9)
SANDSTONE = material("sandstone", srgb("C9B993"), 0.95)
SANDSTONE_PALE = material("sandstone_pale", srgb("D8CCAE"), 0.95)
PLATFORM = material("platform", srgb("8E877A"), 0.98)
GRAVEL = material("gravel", srgb("8A8071"), 1.0)
PAVED = material("paved", srgb("7F7467"), 1.0)
TIMBER_BROWN = material("timber_brown", srgb("5A4030"), 0.85)
TIMBER_GREY = material("timber_grey", srgb("8A8272"), 0.9)
METAL_ROOF = material("metal_roof", srgb("6F5A47"), 0.6, 0.3)
SILVER_ROOF = material("silver_roof", srgb("B9BDBB"), 0.5, 0.5)
IRON = material("iron", srgb("2E3330"), 0.6, 0.5)
IRON_GREEN = material("iron_green", srgb("34473A"), 0.6, 0.5)
SHED_GLASS = material("shed_glass", srgb("7F9690"), 0.2)
VERDIGRIS = material("verdigris", srgb("5E8F7A"), 0.55, 0.4)
MAROON = material("maroon", srgb("5E2A2E"), 0.7)
LAMP = material("lamp", srgb("EAD9A0"), 0.5)

PLATFORM_H = 0.9
TRACK_Y = -7.6
EDGE_Y = -6.0
TRACK2_Y = -12.6


def shift(parts, dx=0.0, dy=0.0, dz=0.0):
    for p in parts:
        p.location.x += dx
        p.location.y += dy
        p.location.z += dz
    return parts


def turn(parts):
    """Turns parts a quarter round the z axis about the origin."""
    for p in parts:
        loc = p.location.copy()
        p.location.x = -loc.y
        p.location.y = loc.x
        p.rotation_euler.z += math.pi / 2
    return parts


def mesh_object(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat)


def hip(cx, cy, w, d, z, pitch, over, mat, truncate=0.0):
    """A hipped roof solid over a w by d plan; a pyramid when square, truncated by `truncate` of run."""
    hx, hy = w / 2 + over, d / 2 + over
    run = min(hx, hy) - truncate
    rise = run * math.tan(math.radians(pitch))
    tx, ty = hx - run, hy - run
    bm = bmesh.new()
    low = [bm.verts.new(v) for v in ((-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z))]
    top = [
        bm.verts.new(v)
        for v in (
            (-tx, -ty, z + rise),
            (tx, -ty, z + rise),
            (tx, ty, z + rise),
            (-tx, ty, z + rise),
        )
    ]
    bm.faces.new(low[::-1])
    for i in range(4):
        j = (i + 1) % 4
        quad = [low[i], low[j], top[j], top[i]]
        uniq = []
        for v in quad:
            if v not in uniq and not any((v.co - u.co).length < 1e-6 for u in uniq):
                uniq.append(v)
        if len(uniq) >= 3:
            bm.faces.new(uniq)
    t = []
    for v in top:
        if not any((v.co - u.co).length < 1e-6 for u in t):
            t.append(v)
    if len(t) >= 3:
        bm.faces.new(t)
    obj = mesh_object("hip", bm, mat)
    obj.location = (cx, cy, 0)
    return obj, rise


def prism_x(points_yz, x0, length, mat):
    """An extrusion along x of a profile given in (y, z)."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in points_yz]
    b = [bm.verts.new((x0 + length, y, z)) for y, z in points_yz]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    n = len(points_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return mesh_object("prism_x", bm, mat)


def gabled(x, y, length, depth, eave, pitch, over, wall, roof, z0=0.0, quarter=False, thick=0.18):
    """Walls with gable ends and a slab roof; the ridge runs along x, or along y when `quarter`."""
    parts = [body(length, depth, eave, pitch, wall)]
    slabs, rise = gable_roof(length, depth, eave, pitch, over, thick, roof)
    parts += slabs
    if quarter:
        turn(parts)
    shift(parts, x, y, z0)
    return parts, z0 + eave + rise


def arch_window(x, yf, zb, w, h, frame=FRAME, glass=GLASS, bars=True):
    """A round-headed window on a wall facing -y whose outer face is at yf; zb is its sill height."""
    r = w / 2
    zc = zb + h - r
    parts = [box((w + 0.16, 0.08, zc - zb), (x, yf - 0.03, (zb + zc) / 2), frame)]
    parts.append(
        cylinder(r + 0.08, 0.08, (x, yf - 0.03, zc), frame, rot=(math.pi / 2, 0, 0), vertices=20)
    )
    parts.append(box((w, 0.06, zc - zb), (x, yf - 0.07, (zb + zc) / 2), glass))
    parts.append(cylinder(r, 0.06, (x, yf - 0.07, zc), glass, rot=(math.pi / 2, 0, 0), vertices=20))
    if bars:
        parts.append(box((0.05, 0.08, h), (x, yf - 0.1, zb + h / 2 - r / 2 + r / 2 - 0.0), frame))
        parts.append(box((w, 0.08, 0.05), (x, yf - 0.1, zb + (zc - zb) * 0.55), frame))
    parts.append(box((w + 0.3, 0.2, 0.08), (x, yf - 0.1, zb - 0.04), frame))
    return parts


def door(x, yf, zb, w, h, mat, arched=False):
    if arched:
        r = w / 2
        zc = zb + h - r
        parts = [box((w, 0.1, zc - zb), (x, yf - 0.04, (zb + zc) / 2), mat)]
        parts.append(
            cylinder(r, 0.1, (x, yf - 0.04, zc), mat, rot=(math.pi / 2, 0, 0), vertices=18)
        )
        parts.append(
            cylinder(r + 0.1, 0.07, (x, yf - 0.02, zc), STONE, rot=(math.pi / 2, 0, 0), vertices=18)
        )
        return parts
    parts = [box((w + 0.2, 0.08, h + 0.1), (x, yf - 0.02, zb + h / 2 + 0.03), FRAME)]
    parts.append(box((w, 0.1, h), (x, yf - 0.05, zb + h / 2), mat))
    return parts


def platform(x0, x1, y0=EDGE_Y, y1=-0.5, extra=True):
    length = x1 - x0
    cx = (x0 + x1) / 2
    parts = [box((length, y1 - y0, PLATFORM_H), (cx, (y0 + y1) / 2, PLATFORM_H / 2), PLATFORM)]
    parts.append(box((length, 0.4, 0.06), (cx, y0 + 0.2, PLATFORM_H + 0.01), FRAME))
    if extra:
        for k in range(int(length // 3)):
            parts.append(
                box(
                    (0.04, y1 - y0 - 0.2, 0.02),
                    (x0 + 1.5 + k * 3, (y0 + y1) / 2, PLATFORM_H + 0.005),
                    PLINTH,
                )
            )
    return parts


def island(x0, x1):
    length = x1 - x0
    cx = (x0 + x1) / 2
    parts = [box((length, 1.8, PLATFORM_H), (cx, -15.1, PLATFORM_H / 2), PLATFORM)]
    parts.append(box((length, 0.3, 0.06), (cx, -14.35, PLATFORM_H + 0.01), FRAME))
    return parts


def ground(x0, x1, y0, y1, mat=GRAVEL):
    return [box((x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), mat)]


def picket_fence(x0, x1, y, z0=0.0, h=0.95, mat=FRAME):
    parts = [box((x1 - x0, 0.05, 0.07), ((x0 + x1) / 2, y, z0 + h * 0.3), mat)]
    parts.append(box((x1 - x0, 0.05, 0.07), ((x0 + x1) / 2, y, z0 + h * 0.8), mat))
    n = int((x1 - x0) / 0.22)
    for k in range(n + 1):
        px = x0 + k * (x1 - x0) / max(n, 1)
        parts.append(box((0.07, 0.04, h), (px, y, z0 + h / 2), mat))
    for k in range(int((x1 - x0) / 2.4) + 1):
        parts.append(box((0.12, 0.12, h + 0.12), (x0 + k * 2.4, y, z0 + h / 2 + 0.05), mat))
    return parts


def bench(x, y, z0=PLATFORM_H, along_x=True):
    parts = [box((1.6, 0.4, 0.06), (x, y, z0 + 0.45), TIMBER_BROWN)]
    parts.append(box((1.6, 0.06, 0.4), (x, y + 0.2, z0 + 0.7), TIMBER_BROWN))
    for dx in (-0.7, 0.7):
        parts.append(box((0.06, 0.38, 0.45), (x + dx, y, z0 + 0.22), IRON))
    return parts


def lamp_post(x, y, z0=PLATFORM_H, h=3.6):
    parts = [cylinder(0.05, h, (x, y, z0 + h / 2), IRON, vertices=8)]
    parts.append(cylinder(0.12, 0.1, (x, y, z0 + 0.05), IRON, vertices=8))
    parts.append(box((0.3, 0.3, 0.4), (x, y, z0 + h + 0.2), LAMP))
    parts.append(box((0.4, 0.4, 0.06), (x, y, z0 + h + 0.43), IRON))
    return parts


def furniture(x0, x1, y_bench, step, y_lamp):
    parts = []
    x = x0
    while x <= x1:
        parts += bench(x, y_bench)
        parts += lamp_post(x + step / 2, y_lamp)
        x += step
    return parts


def lean_to(x0, x1, y_back, y_front, z_back, z_front, mat, thick=0.14):
    """A canopy plate sloping from the wall down to its front edge."""
    run = y_back - y_front
    drop = z_back - z_front
    ang = math.atan2(drop, run)
    length = math.hypot(run, drop)
    return [
        box(
            (x1 - x0, length, thick),
            ((x0 + x1) / 2, (y_back + y_front) / 2, (z_back + z_front) / 2),
            mat,
            rot=(ang, 0, 0),
        )
    ]


def brackets(x0, x1, y_wall, y_front, z_top, step, mat, depth=0.14):
    """Angled stays from the wall to the canopy front, under it."""
    parts = []
    run = y_wall - y_front
    drop = 1.0
    ang = math.atan2(drop, run)
    ln = math.hypot(run, drop)
    x = x0
    while x <= x1 + 1e-6:
        parts.append(
            box(
                (depth, ln, 0.12),
                (x, (y_wall + y_front) / 2, z_top - 0.5 - 0.1),
                mat,
                rot=(-ang, 0, 0),
            )
        )
        x += step
    return parts


def chimney(x, y, z_base, z_top, w=0.8, d=0.8, mat=BRICK, cap=STONE):
    parts = [box((w, d, z_top - z_base), (x, y, (z_base + z_top) / 2), mat)]
    parts.append(box((w + 0.16, d + 0.16, 0.16), (x, y, z_top + 0.04), cap))
    parts.append(box((w + 0.08, d + 0.08, 0.12), (x, y, z_top - 0.4), cap))
    return parts


def sign_board(x, yf, z, w, h, label, size, board=SIGN, ink=FRAME):
    parts = [box((w, 0.1, h), (x, yf - 0.04, z), board)]
    parts.append(text(label, size, (x, yf - 0.1, z), ink))
    return parts


def stairs_x(x_top, z_top, x_bottom, y, width, mat=TIMBER_GREY, rail=IRON, covered=False):
    """A straight stair run along x from the deck level at x_top down to the ground at x_bottom."""
    dx = x_bottom - x_top
    dz = z_top
    length = math.hypot(dx, dz)
    ang = math.atan2(dz, dx)
    parts = []
    parts.append(
        box(
            (length, width, 0.16),
            ((x_top + x_bottom) / 2, y, z_top / 2 - 0.15),
            mat,
            rot=(0, ang, 0),
        )
    )
    n = max(int(abs(dx) / 0.3), 2)
    for k in range(n):
        t = (k + 0.5) / n
        parts.append(
            box((0.3, width - 0.1, 0.05), (x_top + dx * t, y, z_top * (1 - t) - 0.05), mat)
        )
    for s in (-1, 1):
        parts.append(
            box(
                (length, 0.06, 0.06),
                ((x_top + x_bottom) / 2, y + s * (width / 2 - 0.03), z_top / 2 + 0.9),
                rail,
                rot=(0, ang, 0),
            )
        )
        for k in range(0, n + 1, 3):
            t = k / n
            parts.append(
                box(
                    (0.04, 0.04, 0.9),
                    (x_top + dx * t, y + s * (width / 2 - 0.03), z_top * (1 - t) + 0.45),
                    rail,
                )
            )
    return parts


def footbridge(
    x, y_a, y_b, deck_z, stair_a_to, stair_b_to, z_a=PLATFORM_H, z_b=0.0, roofed=False, truss=True
):
    """A lattice footbridge across the track along y between y_a (viewer-far) and y_b, deck at deck_z.

    The stairs at each end run along x: to x + stair_a_to at y_a and x + stair_b_to at y_b.
    """
    y_hi, y_lo = max(y_a, y_b), min(y_a, y_b)
    span = y_hi - y_lo
    cy = (y_hi + y_lo) / 2
    width = 2.2
    parts = [box((width, span + 0.4, 0.22), (x, cy, deck_z - 0.11), IRON_GREEN)]
    parts.append(box((width - 0.2, span, 0.04), (x, cy, deck_z + 0.02), TIMBER_GREY))
    for s in (-1, 1):
        xs = x + s * (width / 2 - 0.05)
        parts.append(box((0.08, span + 0.4, 0.12), (xs, cy, deck_z + 1.35), IRON_GREEN))
        parts.append(box((0.08, span + 0.4, 0.1), (xs, cy, deck_z + 0.1), IRON_GREEN))
        n = int(span / 0.9)
        for k in range(n + 1):
            yy = y_lo + k * span / n
            parts.append(box((0.06, 0.06, 1.3), (xs, yy, deck_z + 0.75), IRON_GREEN))
            if truss and k < n:
                a = math.atan2(1.2, span / n)
                parts.append(
                    box(
                        (0.05, math.hypot(1.2, span / n), 0.05),
                        (xs, yy + span / n / 2, deck_z + 0.75),
                        IRON_GREEN,
                        rot=((a if k % 2 else -a), 0, 0),
                    )
                )
    for yy in (y_lo + 0.5, y_hi - 0.5):
        parts.append(box((width, 0.3, 0.1), (x, yy, deck_z + 2.5), IRON_GREEN)) if roofed else None
    if roofed:
        parts.append(box((width + 0.4, span + 0.6, 0.1), (x, cy, deck_z + 2.55), SLATE))
        for s in (-1, 1):
            for yy in (y_lo + 0.1, y_hi - 0.1, cy):
                parts.append(
                    box((0.1, 0.1, 1.3), (x + s * (width / 2 - 0.05), yy, deck_z + 1.9), IRON_GREEN)
                )
    for yy, z_end, to in ((y_a, z_a, stair_a_to), (y_b, z_b, stair_b_to)):
        for s in (-1, 1):
            parts.append(
                box(
                    (0.35, 0.35, deck_z - z_end),
                    (x + s * (width / 2 - 0.2), yy, z_end + (deck_z - z_end) / 2),
                    IRON_GREEN,
                )
            )
        sx = 1 if to > 0 else -1
        parts += stairs_x(x + sx * (width / 2), deck_z, x + to, yy, 1.4)
        parts[-1].location.z += z_end * 0
    return parts


def shed(x0, x1, y_left, y_right, spring, rise, rib_step=5.0, col_ys=None):
    """A train shed: an arched glazed roof on iron ribs over both platforms and tracks, open at its ends."""
    span = y_right - y_left
    cy = (y_left + y_right) / 2
    half = span / 2
    radius = (half**2 + rise**2) / (2 * rise)
    cz = spring + rise - radius

    def arc(t_off, steps=20):
        r = radius + t_off
        a_end = math.asin(half / radius)
        pts = []
        for i in range(steps + 1):
            a = -a_end + 2 * a_end * i / steps
            pts.append((cy + r * math.sin(a), cz + r * math.cos(a)))
        return pts

    outer = arc(0.12)
    inner = arc(0.0)
    parts = [prism_x(outer + inner[::-1], x0, x1 - x0, SHED_GLASS)]
    for k in range(int((x1 - x0) / rib_step) + 1):
        xr = x0 + k * rib_step
        o = arc(0.28)
        i = arc(0.0)
        parts.append(prism_x(o + i[::-1], xr - 0.1, 0.2, IRON_GREEN))
        parts.append(box((0.14, span, 0.14), (xr, cy, spring - 0.05), IRON_GREEN))
        for yy in (y_left + span * 0.25, cy, y_left + span * 0.75):
            parts.append(box((0.06, 0.06, 0.9), (xr, yy, spring + 0.4), IRON_GREEN))
    spring + rise + 0.3
    for off in (-half * 0.7, -half * 0.35, 0, half * 0.35, half * 0.7):
        ang = math.asin(off / radius)
        z = cz + radius * math.cos(ang) + 0.2
        parts.append(box((x1 - x0, 0.1, 0.1), ((x0 + x1) / 2, cy + off, z), IRON_GREEN))
    for y in col_ys or (y_left, y_right):
        for k in range(int((x1 - x0) / rib_step) + 1):
            xr = x0 + k * rib_step
            parts.append(
                box(
                    (0.3, 0.3, spring - PLATFORM_H),
                    (xr, y, PLATFORM_H + (spring - PLATFORM_H) / 2),
                    IRON_GREEN,
                )
            )
            parts.append(box((0.5, 0.5, 0.15), (xr, y, PLATFORM_H + 0.08), IRON))
        parts.append(box((x1 - x0, 0.2, 0.3), ((x0 + x1) / 2, y, spring - 0.15), IRON_GREEN))
    return parts


def platform_canopy(
    x0,
    x1,
    y_back,
    y_front,
    z,
    mat,
    post_step=3.5,
    post_y=None,
    thick=0.14,
    slope=0.0,
    posts_mat=TIMBER_BROWN,
):
    parts = lean_to(x0, x1, y_back, y_front, z, z - slope, mat, thick)
    py = y_front + 0.3 if post_y is None else post_y
    k = 0
    while x0 + k * post_step <= x1 + 1e-6:
        x = x0 + k * post_step
        parts.append(
            box(
                (0.2, 0.2, z - slope - PLATFORM_H),
                (x, py, PLATFORM_H + (z - slope - PLATFORM_H) / 2),
                posts_mat,
            )
        )
        k += 1
    return parts


def export_at_origin(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.data.transform(obj.matrix_world)
    obj.matrix_world.identity()
    bpy.ops.object.shade_flat()
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{name}.glb"),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
    bpy.data.objects.remove(obj, do_unlink=True)


def small_clear():
    clear()


# Level 1: a country depot of cream weatherboards over a green wainscot, after the one at Wauseon, Ohio: a long shingled
# roof on wooden brackets, a bay for the agent to watch the line from, a lower freight end, a platform of planks.

CREAM_BOARDS = Paint((252, 220, 132), "matte")
GREEN = Paint((46, 88, 56), "matte")
WAINSCOT = Paint((50, 84, 60), "matte")
DOOR = Paint((40, 74, 52), "matte")
DEPOT_SHINGLES = Paint((92, 74, 60), "matte")
FREIGHT_BOARDS = Paint((244, 218, 150), "matte")
FOOT = Paint((168, 154, 124), "matte")
BOARD = Paint((255, 248, 226), "matte")
INK = Paint((30, 28, 30), "matte")
OLD_BRICK = Paint((150, 66, 42), "brick")
FLASHING = Paint((74, 64, 58), "matte")
LEAVES = Paint((74, 122, 34), "matte")
BARK = Paint((112, 82, 56), "matte")


def timber_depot():
    b = Station()
    rng = random.Random(1851)
    b.wooden_platform((-20.0, 17.5), (EDGE_Y, -1.5), PLATFORM_H, 11)
    with b.moved(-1.4, 1.7):
        depot_house(b, rng)
    with b.moved(9.3, 1.3):
        freight_end(b, rng)
    depot_platform_life(b, rng)
    depot_yard(b, rng)
    if "--quick" not in sys.argv:
        b.drop_hidden()
    b.save("station_l1")


def depot_house(b, rng):
    """The long part, 15.6 by 6.4 m, about its own middle, its front to the track."""
    floor, eaves, top = PLATFORM_H, PLATFORM_H + 3.95, PLATFORM_H + 5.85
    foot, belt, half, deep = floor + 0.2, floor + 1.12, 7.8, 3.2
    sash, tall = floor + 1.32, 1.75
    walls = (
        (0, deep, half, (-6.2, -4.3, 3.8, 5.8), -2.2),
        (90, half, deep, (-1.3, 1.3), None),
        (180, deep, half, (-5.4, -2.8, 2.8, 5.4), 0.0),
        (270, half, deep, (-1.3, 1.3), None),
    )
    for turn, out, reach, windows, door in walls:
        with b.on_wall(turn, out):
            holes = [b.sash_window(x, sash, 0.95, tall, rng) for x in windows]
            if door is not None:
                holes.append(b.depot_door(door, floor, 1.12, 2.75, 0.5, DOOR))
            b.plinth(2 * reach, foot, FOOT, 31 + turn, proud=0.05)
            oblong = [(-reach, foot), (reach, foot), (reach, belt), (-reach, belt)]
            b.upright_boards(oblong, WAINSCOT, holes, 41 + turn)
            boards = [(-reach, belt), (reach, belt), (reach, eaves), (-reach, eaves)]
            if turn % 180:
                boards.insert(3, (0.0, top))
            b.weatherboards(boards, CREAM_BOARDS, holes, 51 + turn)
            for u0, u1 in between(-reach, reach, [h[:2] for h in holes if h[2] <= belt]):
                b.trim((u0, u1), (belt, belt + 0.12), GREEN, 0.085)
            b.trim((-reach, reach), (eaves - 0.3, eaves), WHITE, 0.055)
            for u0, u1 in ((-reach - 0.05, 0.2 - reach), (reach - 0.2, reach + 0.05)):
                b.trim((u0, u1), (belt + 0.12, eaves), WHITE, 0.05)
                b.trim((u0, u1), (foot, belt), GREEN, 0.05)
    pitch = (top - eaves) / deep
    at, wide = 0.4, 1.55
    notch = (at - wide - 0.02, at + wide + 0.02, 5)
    ends = (-half - 0.95, half + 0.95)
    depot_roof(b, ends, deep, 1.1, eaves, pitch, DEPOT_SHINGLES, 61, notch=notch)
    bay(b, rng, at, wide, deep, floor, belt, sash, tall)
    bay_gable(
        b, at, wide, deep + 0.95, floor + 3.92, lambda y: eaves + 0.1 + (y + deep) * pitch, pitch
    )
    for turn, spots in (
        (0, (-7.55, -5.25, -3.2, 2.6, 4.8, 7.55)),
        (180, (-7.5, -4.1, 1.4, 4.1, 7.5)),
    ):
        for x in spots:
            with b.on_wall(turn, deep, x, eaves - 0.92 * pitch):
                b.stick_bracket(0.92, 1.0, GREEN)
    for turn in (90, 270):
        for y, z, drop in (
            (-3.0, eaves - 0.12, 1.0),
            (0.0, top - 0.3, 0.86),
            (3.0, eaves - 0.12, 1.0),
        ):
            with b.on_wall(turn, half, y, z):
                b.stick_bracket(0.88, drop, GREEN)
    with b.on_wall(270, half + 0.93):
        gable_name(b, "PODGORZE", eaves + 0.1, top - 0.14, 2.68)
    stack = top + 1.6
    b.chimney((-3.25, -2.35), (-0.45, 0.45), (top - 0.7, stack), OLD_BRICK, FOOT)
    b.pot((-2.8, 0.0), stack + 0.12, 0.14, 0.5)


def gable_name(b, words, z, ridge, tie):
    """The station's name out in the light, on a tie between the two boards of a gable's verge that reaches `tie` to each side,
    a post over it up to the `ridge`."""
    half, deep = 1.6, 0.6
    b.box((-tie, tie), (0.0, 0.11), (z - 0.13, z), GREEN, 0.012, GREEN.shaded(1.25))
    b.box((-0.06, 0.06), (0.0, 0.11), (z + deep, ridge), GREEN, 0.012, GREEN.shaded(1.25))
    b.box((-half, half), (-0.029, 0.03), (z, z + deep), GREEN.shaded(0.9))
    b.framed_words(words, 2 * half, deep, z, BOARD, INK, GREEN)


def bay(b, rng, at, half, wall, floor, belt, sash, tall):
    """The agent's bay, windows on its three sides and the station's name over them, rising through the eaves into a gable."""
    out, under = 0.95, floor + 3.92
    front, side = wall + out, at + half
    pitch = 0.62
    with b.on_wall(0, front, at):
        holes = [
            b.sash_window(x, sash, 0.74, tall, rng, casing=0.13, apron=False)
            for x in (-1.0, 0.0, 1.0)
        ]
        peak = [(half, under), (0.0, under + pitch * half), (-half, under)]
        bay_wall(b, [(-half, belt), (half, belt), *peak], floor, holes, 81)
        for u0, u1 in ((-half - 0.03, 0.18 - half), (half - 0.18, half + 0.03)):
            b.trim((u0, u1), (floor, under), WHITE, 0.03)
    for turn, off, x0 in ((90, side, -front), (270, half - at, wall)):
        with b.on_wall(turn, off):
            middle = x0 + out / 2
            holes = [
                b.sash_window(middle, sash, 0.56, tall, rng, bars=(0, 0), casing=0.1, apron=False)
            ]
            sides = [(x0, belt), (x0 + out, belt), (x0 + out, under), (x0, under)]
            bay_wall(b, sides, floor, holes, 85 + turn)


def bay_gable(b, at, half, front, eaves, roof, slope):
    """The roof of the small gable over the bay, running back into the long one, whose top lies at `roof(y)` and climbs by
    `slope` for each metre in."""
    pitch, over, out, thick = 0.62, 0.3, 0.34, 0.08
    reach, y0 = half + over, -front - out
    low, top = eaves - over * pitch + thick, eaves + half * pitch + thick

    def meets(z):
        return (z - roof(0.0)) / slope

    back, near = meets(top) + 0.06, meets(low) + 0.06
    long = reach * math.hypot(1.0, pitch)
    with b.bent(settled(61)):
        with b.on_slope((at - reach, back, low), 270, pitch):
            b.shingles(
                [(back - near, 0.0), (back - y0, 0.0), (back - y0, long), (0.0, long)],
                DEPOT_SHINGLES,
                63,
            )
        with b.on_slope((at + reach, y0, low), 90, pitch):
            b.shingles(
                [(0.0, 0.0), (near - y0, 0.0), (back - y0, long), (0.0, long)], DEPOT_SHINGLES, 64
            )
        b.saddle(
            (at, y0 - 0.03, top + 0.02),
            (at, back, top + 0.02),
            DEPOT_SHINGLES.shaded(0.82),
            pitch,
            65,
        )
        for way in (-1, 1):
            foot, head = Vector((at + way * reach, meets(low), low)), Vector((at, meets(top), top))
            lift, outer, inner = (
                Vector((0, 0, 0.055)),
                Vector((way * 0.12, 0, 0)),
                Vector((0, -0.12, 0)),
            )
            for c, d in pairwise(cuts(0.0, 1.0, 0.2)):
                u, v = foot.lerp(head, c) + lift, foot.lerp(head, d) + lift
                b.face([u, u + outer, v + outer, v], FLASHING, (0, 0, 1))
                b.face([u, u + inner, v + inner, v], FLASHING, (0, 0, 1))
            verge = [(at + way * reach, y0, low - 0.01), (at + way * reach, near, low - 0.01)]
            b.board(verge, 0.13, GREEN, (way, 0, 0), 0.035)
        rake = [(at - reach, y0, low - 0.01), (at, y0, top - 0.01), (at + reach, y0, low - 0.01)]
        b.board(rake, 0.2, GREEN, (0, -1, 0), 0.045)
    with b.on_wall(0, front + out + 0.08, at):
        b.box((-1.66, 1.66), (-0.029, 0.03), (eaves - 0.46, eaves + 0.1), GREEN.shaded(0.9))
        b.framed_words("PODGORZE", 3.32, 0.56, eaves - 0.46, BOARD, INK, GREEN)
        for x in (-1.3, 1.3):
            b.box((x - 0.05, x + 0.05), (0.03, out + 0.08), (eaves - 0.34, eaves - 0.24), GREEN)


def bay_wall(b, boards, floor, holes, seed):
    """A side of the bay: weatherboards to an outline that starts with its foot, over a green wainscot down to the platform."""
    (x0, belt), (x1, _) = boards[:2]
    b.upright_boards([(x0, floor), (x1, floor), (x1, belt), (x0, belt)], WAINSCOT, holes, seed)
    b.weatherboards(boards, CREAM_BOARDS, holes, seed + 1)
    b.trim((x0, x1), (belt, belt + 0.1), GREEN, 0.07)


def settled(seed):
    """An old roof's lines: a few centimetres out of true from place to place."""

    def by(p):
        return p + Vector((0, 0, 0.028 * noise.noise(Vector((p.x * 0.4, p.y * 0.4, seed)))))

    return by


def depot_roof(b, x, half, over, eaves, pitch, shingle, seed, ends=(True, True), notch=None):
    """A shingled roof with its ridge along x over walls `half` to each side, out by `over` at its eaves, with green boards
    along its eaves and verges. A `notch` (x, x, courses) leaves room in its front eaves for a gable."""
    thick = 0.1
    (x0, x1), reach = x, half + over
    low, top = eaves - over * pitch + thick, eaves + half * pitch + thick
    long = reach * math.hypot(1.0, pitch) + 0.05
    with b.bent(settled(seed)):
        for facing, corner in ((0, (x0, -reach, low)), (180, (x1, reach, low))):
            gap = (notch[0] - x0, notch[1] - x0, notch[2]) if notch and facing == 0 else None
            with b.on_slope(corner, facing, pitch):
                area = [(-0.05, 0.0), (x1 - x0 + 0.05, 0.0), (x1 - x0 + 0.05, long), (-0.05, long)]
                b.shingles(area, shingle, seed + facing, notch=gap)
            way = -1 if facing == 0 else 1
            for u0, u1 in between(x0, x1, [notch[:2]] if gap else []):
                eave = [(u, way * reach, low - 0.01) for u in cuts(u0, u1, 2.5)]
                b.board(eave, 0.15, GREEN, (0, way, 0), 0.04)
        for end, way, shown in ((x0, -1, ends[0]), (x1, 1, ends[1])):
            if shown:
                rake = [(end, -reach, low - 0.01), (end, 0.0, top - 0.01), (end, reach, low - 0.01)]
                b.board(rake, 0.27, GREEN, (way, 0, 0), 0.05)
        b.saddle(
            (x0 - 0.05, 0, top + 0.02),
            (x1 + 0.05, 0, top + 0.02),
            shingle.shaded(0.82),
            pitch,
            seed,
        )


def freight_end(b, rng):
    """The lower freight room at the depot's far end, 5.8 by 5.6 m, its sliding doors to the track and to the yard."""
    floor, eaves, top = PLATFORM_H, PLATFORM_H + 3.15, PLATFORM_H + 4.65
    foot, half, deep = floor + 0.2, 2.9, 2.8
    pitch = (top - eaves) / deep
    for turn, out, reach, door in (
        (0, deep, half, -0.2),
        (90, half, deep, None),
        (180, deep, half, 0.0),
    ):
        with b.on_wall(turn, out):
            holes = []
            if door is None:
                holes = [
                    b.sash_window(
                        0.0, floor + 1.5, 0.9, 0.95, rng, bars=(1, 0), casing=0.12, blind=None
                    )
                ]
            b.plinth(2 * reach, foot, FOOT, 131 + turn, proud=0.05)
            shape = [(-reach, foot), (reach, foot), (reach, eaves), (-reach, eaves)]
            if turn == 90:
                shape.insert(3, (0.0, top))
            b.upright_boards(
                shape, FREIGHT_BOARDS, holes, 141 + turn, 0.29, 0.05, FREIGHT_BOARDS.shaded(1.04)
            )
            for u0, u1 in ((-reach - 0.05, 0.17 - reach), (reach - 0.17, reach + 0.05)):
                b.trim((u0, u1), (foot, eaves), WHITE, 0.05)
            b.trim((-reach, reach), (foot, foot + 0.14), GREEN, 0.045)
            if door is not None:
                b.trim((-reach, reach), (eaves - 0.2, eaves), WHITE, 0.055)
                b.sliding_door(door, floor + 0.04, 2.2, 2.45, WAINSCOT, WHITE, 151 + turn)
                for x in (-2.3, 2.3):
                    with b.moved(x, 0, eaves - 0.7 * pitch):
                        b.stick_bracket(0.68, 0.8, GREEN, 0.11)
    depot_roof(
        b,
        (-half, half + 0.6),
        deep,
        0.8,
        eaves,
        pitch,
        DEPOT_SHINGLES.shaded(0.96),
        161,
        (False, True),
    )


def depot_platform_life(b, rng):
    """What stands about on the depot's platform, and who."""
    z = PLATFORM_H
    with b.moved(-7.0, -2.0, z):
        b.seat(2.2, Paint((74, 112, 70), "matte"), rng)
    with b.moved(-13.4, -2.9, z, -45):
        b.name_board("PODGORZE", 3.4, BOARD, INK, GREEN)
    for x in (-17.3, 14.9):
        with b.moved(x, -5.3, z):
            b.lantern(3.1, GREEN)
    leather = [
        Paint(rgb, "matte") for rgb in ((122, 58, 24), (156, 108, 58), (104, 30, 26), (44, 56, 76))
    ]
    loads = [
        (-0.78, 0.08, 4, leather[0], (1.0, 0.56, 0.5)),
        (0.35, -0.12, -6, leather[2], (1.02, 0.6, 0.56)),
        (-0.76, 0.1, 13, leather[1], (0.8, 0.46, 0.4)),
        (0.98, 0.2, 80, leather[3], (0.86, 0.46, 0.42)),
    ]
    with b.moved(10.6, -3.7, z, -8):
        b.trolley(rng, GREEN, loads)
    for x, y in ((4.6, -2.3), (5.35, -2.12), (5.02, -2.85)):
        with b.moved(x, y, z, rng.uniform(0, 90)):
            b.churn()
    with b.moved(13.4, -2.6, z, -12):
        b.crate((1.0, 1.0, 0.95), rng)
    with b.moved(13.5, -2.65, z + 0.95, 6):
        b.crate((0.78, 0.72, 0.6), rng)
    with b.moved(14.6, -2.4, z):
        b.barrel(rng)
    for x, y, flower in ((-3.0, -1.95, GERANIUM), (7.0, -1.95, MARIGOLD)):
        with b.moved(x, y, z):
            b.planter(flower, rng)
    with b.moved(-8.6, -4.4, z, -10):
        b.trunk((1.0, 0.55, 0.5), leather[0])
    with b.about(2.2, -4.5, z, -60):
        b.stationmaster()
    with b.about(-9.6, -4.15, z, -75):
        dress = Paint((172, 34, 40), "matte")
        look = Look(dress, "bonnet", Paint((238, 214, 160), "matte"), lady=True)
        b.lady_with_parasol(look, Paint((255, 238, 190), "matte"), Paint((236, 206, 146), "matte"))
    with b.about(-10.9, -3.85, z, -40):
        b.gentleman(Look(Paint((46, 54, 82), "matte"), "top"), leather[0])


def depot_yard(b, rng):
    """The gravelled yard behind the depot, where its goods come and go by road, and what grows round it."""
    road = [(-21.0, 9.4), (-10.0, 9.2), (2.0, 9.0), (10.0, 10.6), (18.5, 15.0)]

    def inside(x, y):
        spot = Vector((x, y))
        along = min(off_line(spot, Vector(p), Vector(q)) for p, q in pairwise(road))
        by_road = 2.1 - along - 0.5 * max(0.0, abs(x) - 10.0)
        by_ruts = 0.62 - abs(along - 0.85) - 0.16 * max(0.0, abs(x) - 13.5)
        by_house = (1.0 - math.hypot((x + 1.0) / 13.6, (y - 4.6) / 7.6)) * 7.6
        return min(max(by_road, by_ruts, by_house), y + 1.9)

    ruts = [([(x, y + off) for x, y in road], 0.32) for off in (-0.85, 0.85)]
    b.yard(inside, (-20.0, 17.5), (-1.7, 15.2), 7, worn=ruts)
    b.pickets((-19.2, -1.25), (-9.7, -1.25), 0.0, 9)
    with b.moved(-1.4, 4.9, 0.0, 180):
        b.steps(0.0, 1.5, PLATFORM_H - 0.02, 1.1, rng, 4, Paint((150, 112, 66), "matte"))
    with b.moved(0.6, 9.0, 0.0, 172):
        b.dray(Paint((122, 60, 26), "matte"), Paint((46, 30, 24), "matte"), rng)
    with b.moved(13.6, 8.0):
        b.telegraph_pole(8.2)
    for x, y, size, seed in ((-10.9, 0.0, 1.15, 3), (-11.9, 3.3, 0.95, 4), (14.1, -0.3, 1.0, 5)):
        with b.moved(x, y):
            b.bush(size, seed)
    with b.moved(16.4, 3.9):
        b.broadleaf(9.0, 6.6, 6, LEAVES, BARK)
    grass = [(rng.uniform(-19.5, -9.8), rng.uniform(-1.2, -0.8)) for _ in range(40)]
    grass += [(-9.3 + rng.uniform(-0.25, -0.02), rng.uniform(-1.4, 4.9)) for _ in range(20)]
    grass += [(rng.uniform(-19.8, 17.2), EDGE_Y - rng.uniform(0.0, 0.25)) for _ in range(70)]
    b.tufts(grass, 13)


# Level 2: Chester, Vermont. One and a half storeys of red brick under slate, a skirt canopy all round,
# a cross gable with a triple window, and a lattice footbridge as at Cromford.
def level2():
    parts = platform(-40, 40, y1=-0.5)
    L, D, eave = 20.0, 7.5, 5.2
    cx, cy = -6.0, 1.5
    front = cy - D / 2
    wall, ridge_z = gabled(cx, cy, L, D, eave, 40, 0.6, BRICK, SLATE)
    parts += wall
    parts.append(box((L + 0.12, D + 0.12, 0.9 + 0.35), (cx, cy, (0.9 + 0.35) / 2), PLINTH))
    parts.append(box((L + 0.1, D + 0.1, 0.18), (cx, cy, 4.4), SANDSTONE_PALE))
    parts.append(box((L + 0.1, D + 0.1, 0.12), (cx, cy, 1.35), SANDSTONE_PALE))
    for dx in (-L / 2, L / 2):
        parts.append(box((0.24, D + 0.24, eave), (cx + dx, cy, eave / 2), BRICK_DARK))
    # cross gable
    gw = 5.2
    cg, _cg_top = gabled(
        cx, front + 0.4 - 0.1, 3.6, gw, 1.3, 40, 0.3, BRICK, SLATE, z0=eave - 1.0, quarter=True
    )
    parts += cg
    front - 1.3
    for dx in (-1.1, 0.0, 1.1):
        parts += arch_window(
            cx + dx, front - 1.5, eave + 0.1, 0.8, 1.5 + (0.3 if dx == 0 else 0), DOOR_GREEN
        )
    # windows and doors on the front
    for dx in (-8.0, -5.2, 2.6, 5.4):
        parts += arch_window(cx + dx, front, 1.7, 1.1, 2.2, DOOR_GREEN)
    parts += door(cx - 1.7, front, PLATFORM_H, 1.5, 2.7, DOOR_GREEN, arched=True)
    parts += door(
        cx + 0.0 + 1.2 - 0.0 + 8.3 - 0.0, front, PLATFORM_H, 1.3, 2.5, DOOR_GREEN, arched=True
    )
    # the skirt canopy of brown metal with green brackets and scallops
    parts += lean_to(
        cx - L / 2 - 1.4, cx + L / 2 + 1.4, front + 0.05, front - 3.0, 4.05, 3.55, METAL_ROOF, 0.14
    )
    parts += brackets(cx - L / 2 - 1.0, cx + L / 2 + 1.0, front, front - 2.9, 3.9, 2.5, DOOR_GREEN)
    for k in range(int((L + 2) / 0.9)):
        parts.append(
            box(
                (0.7, 0.05, 0.28),
                (cx - L / 2 - 1.0 + k * 0.9 + 0.45, front - 3.0, 3.35),
                DOOR_GREEN,
            )
        )
    parts += sign_board(
        cx + 1.5, front - 3.03, 3.55 - 0.45, 5.4, 0.55, "NOWY SACZ", 0.4, MAROON, GOLD
    )
    # canopy over each gable end, short
    for s in (-1, 1):
        ex = cx + s * (L / 2)
        parts += lean_to(
            ex + s * 0.05,
            ex + s * 1.6,
            cy - D / 2 + 0.2,
            cy - D / 2 - 3.0,
            4.05,
            3.55,
            METAL_ROOF,
            0.1,
        )[:0]
    # a gabled dormer at the back and three chimneys
    back_dormer, _ = gabled(
        cx + 3.0,
        cy + D / 2 - 1.2,
        2.4,
        2.2,
        1.2,
        40,
        0.2,
        BRICK,
        SLATE,
        z0=eave - 0.5,
        quarter=True,
    )
    parts += back_dormer
    for dx in (-7.5, -1.0, 7.0):
        parts += chimney(cx + dx, cy + 0.2, ridge_z - 1.4, ridge_z + 1.1, 0.8, 0.8, BRICK_DARK)
    # footbridge over the track
    parts += footbridge(24.0, -5.0, -10.4, 5.6, 7.5, -8.0, z_a=PLATFORM_H, z_b=0.0)
    parts.append(box((4.0, 3.2, 0.12), (24.0 + 0.0, -12.3 + 0.0, 0.0), GRAVEL)) if False else None
    parts += picket_fence(-40, -14.0, -0.9, PLATFORM_H)
    parts += picket_fence(8.0, 40, -0.9, PLATFORM_H)
    parts += picket_fence(-17, 11, 5.8, 0.0)
    parts += furniture(-36, -17, -1.4, 7.0, -5.2)
    parts += furniture(14, 36, -1.4, 7.0, -5.2)
    return parts


# Level 3: Point of Rocks, Maryland. Gothic red brick with stone bands, a flared-roof tower with a cupola
# and a spire at one end, a gabled baggage wing at the other, canopy, island platform and a covered bridge.
def level3():
    parts = platform(-50, 50, y1=-0.5)
    parts += island(-42, 42)
    L, D, eave = 22.0, 8.0, 7.8
    cx, cy = 3.0, 2.0
    front = cy - D / 2
    wall, ridge_z = gabled(cx, cy, L, D, eave, 52, 0.6, BRICK, SLATE)
    parts += wall
    parts.append(box((L + 0.12, D + 0.12, 1.1), (cx, cy, 0.55), PLINTH))
    for z in (1.1, 4.4, 7.65):
        parts.append(box((L + 0.12, D + 0.12, 0.2), (cx, cy, z), SANDSTONE_PALE))
    for dx in (-L / 2, L / 2):
        parts.append(box((0.3, D + 0.3, eave), (cx + dx, cy, eave / 2), BRICK_DARK))
    # wall dormers on the front with stick-work gables
    for dx in (-5.0, 4.5):
        dm, _ = gabled(
            cx + dx,
            front - 0.05 + 1.8 - 1.8 + 0.0 + 0.0,
            3.6,
            3.0,
            2.2,
            52,
            0.3,
            BRICK,
            SLATE,
            z0=eave - 1.0,
            quarter=True,
        )
        shift(dm, 0, -0.9 + 0.0, 0)
        parts += dm
        parts += arch_window(cx + dx, front - 1.7, eave + 0.2, 0.9, 1.7, CREAM)
        parts.append(
            box((2.2, 0.08, 0.1), (cx + dx, front - 1.75, eave + 2.4), CREAM, rot=(0, 0.0, 0))
        )
    # windows: two storeys
    for dx in (-8.0, -4.6, -1.4, 1.4, 4.6, 8.0):
        parts += arch_window(cx + dx, front, 2.3, 1.0, 2.0, CREAM)
        parts += arch_window(cx + dx, front, 5.2, 0.9, 1.8, CREAM)
    parts += door(cx, front, PLATFORM_H, 1.6, 2.7, DOOR_GREEN, arched=True)
    # skirt canopy, dark
    parts += lean_to(
        cx - L / 2 - 0.5, cx + L / 2 + 0.5, front + 0.05, front - 3.4, 4.35, 3.8, METAL_ROOF, 0.16
    )
    parts += brackets(cx - L / 2, cx + L / 2, front, front - 3.3, 4.2, 2.2, TIMBER_BROWN)
    parts += sign_board(cx, front - 3.38, 3.4, 5.0, 0.55, "TARNOW", 0.42, SIGN, GOLD)
    for dx in (-7.0, 0.0, 7.0):
        parts.append(box((0.22, 0.22, 3.0), (cx + dx, front - 3.2, PLATFORM_H + 1.5), TIMBER_BROWN))
    for dx in (-5.0, 7.5):
        parts += chimney(cx + dx, cy + 1.2, ridge_z - 1.8, ridge_z + 1.5, 0.9, 0.9, BRICK_DARK)
    # tower at the left end
    tx, ty, tw = cx - L / 2 - 2.3, cy - 0.5, 4.6
    th = 11.0
    parts.append(box((tw, tw, th), (tx, ty, th / 2), BRICK))
    parts.append(box((tw + 0.2, tw + 0.2, 1.1), (tx, ty, 0.55), PLINTH))
    for z in (4.4, 7.65):
        parts.append(box((tw + 0.14, tw + 0.14, 0.2), (tx, ty, z), SANDSTONE_PALE))
    parts.append(box((tw + 0.5, tw + 0.5, 0.35), (tx, ty, th + 0.1), SANDSTONE_PALE))
    pyr, prise = hip(tx, ty, tw, tw, th + 0.27, 62, 0.45, SLATE)
    parts.append(pyr)
    cup_z = th + 0.27 + prise
    parts.append(box((1.5, 1.5, 1.4), (tx, ty, cup_z + 0.6), CREAM))
    parts.append(box((1.7, 1.7, 0.15), (tx, ty, cup_z - 0.05), IRON))
    sp, sprise = hip(tx, ty, 1.5, 1.5, cup_z + 1.3, 74, 0.1, SLATE)
    parts.append(sp)
    parts.append(cylinder(0.04, 1.2, (tx, ty, cup_z + 1.3 + sprise + 0.5), IRON, vertices=6))
    for s in (-1, 1):
        parts += arch_window(tx + s * 1.0, ty - tw / 2, 2.4, 0.9, 2.0, CREAM)
        parts += arch_window(tx + s * 1.0, ty - tw / 2, 6.0, 0.8, 1.8, CREAM)
    parts += arch_window(tx, ty - tw / 2, 8.8, 1.2, 1.7, CREAM)
    parts.append(box((1.2, 1.2, 1.2), (tx, ty - tw / 2 - 0.0, th + 1.0), SLATE)) if False else None
    # the baggage wing at the right end
    wx = cx + L / 2 + 4.0
    wing, wing_top = gabled(wx, cy - 0.5, 7.0, 5.6, 3.6, 38, 0.5, BRICK, SLATE)
    parts += wing
    parts.append(box((7.1, 5.7, 1.1), (wx, cy - 0.5, 0.55), PLINTH))
    wf = cy - 0.5 - 2.8
    parts += [
        box((2.2, 0.12, 2.5), (wx - 0.8, wf - 0.06, PLATFORM_H + 1.25), TIMBER_BROWN),
        box((0.1, 0.14, 2.5), (wx - 0.8, wf - 0.1, PLATFORM_H + 1.25), IRON),
    ]
    parts += arch_window(wx + 2.2, wf, 2.2, 0.9, 1.5, CREAM)
    parts += chimney(wx + 2.6, cy - 0.5 + 1.2, wing_top - 1.4, wing_top + 0.9, 0.7, 0.7, BRICK_DARK)
    parts += platform_canopy(wx - 3.5, wx + 3.5, wf, wf - 2.0, 3.9, METAL_ROOF, 3.5, wf - 1.8)
    # brick paving by the building
    parts.append(
        box((L + 6, 1.6, 0.04), (cx, front - 0.6, PLATFORM_H + 0.02), BRICK_PAVING)
    ) if False else None
    # the island platform with a light canopy
    parts += platform_canopy(
        -30, 30, -15.9, -14.4, 4.1, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN
    )
    # a roofed footbridge crossing both tracks
    parts += footbridge(
        20.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True
    )
    parts += furniture(-46, -14, -1.4, 7.0, -5.2)
    parts += furniture(30, 46, -1.4, 7.0, -5.2)
    for k in range(7):
        parts += bench(-30 + k * 10, -15.5)
    parts += picket_fence(-50, -17, -0.9, PLATFORM_H)
    parts += picket_fence(27, 50, -0.9, PLATFORM_H)
    parts += picket_fence(-14, 20, 6.8, 0.0)
    return parts


# Level 4: Jackson, Michigan. A long one-storey wing between two-storey hipped pavilions with wide pale
# eaves, a timber-post canopy all along the track, and a train shed over both tracks.
def level4():
    parts = platform(-50, 64, y1=-0.5)
    parts += island(-50, 64)
    cy = 2.5
    D = 9.0
    cy - D / 2 + 0.5
    # long wing
    wing, _ = gabled(0, cy + 0.5, 46.0, 7.0, 5.2, 24, 1.0, BRICK_ORANGE, SLATE, thick=0.2)
    parts += wing
    parts.append(box((46.1, 7.1, 1.1), (0, cy + 0.5, 0.55), PLINTH))
    parts.append(box((46.1, 7.1, 0.2), (0, cy + 0.5, 1.1), SANDSTONE_PALE))
    wf = cy + 0.5 - 3.5
    for k in range(10):
        x = -19.5 + k * 4.33
        parts += arch_window(x, wf, 2.2, 1.2, 2.6, CREAM)
        parts.append(box((1.7, 0.12, 0.22), (x, wf - 0.12, 5.1), CREAM))
    for x in (-8.0, 8.0):
        parts += door(x, wf, PLATFORM_H, 1.6, 2.8, DOOR_GREEN, arched=True)
    # the two pavilions
    for s in (-1, 1):
        px = s * 26.0
        pav = box((9.0, 9.0, 8.4), (px, cy, 4.2), BRICK_ORANGE)
        parts.append(pav)
        parts.append(box((9.12, 9.12, 1.1), (px, cy, 0.55), PLINTH))
        parts.append(box((9.1, 9.1, 0.2), (px, cy, 1.1), SANDSTONE_PALE))
        parts.append(box((9.1, 9.1, 0.2), (px, cy, 4.8), SANDSTONE_PALE))
        parts.append(box((9.5, 9.5, 0.4), (px, cy, 8.4), CREAM))
        roof, rise = hip(px, cy, 9.0, 9.0, 8.6, 24, 1.6, SLATE, truncate=0.0)
        parts.append(roof)
        parts.append(box((9.3, 9.3, 0.3), (px, cy, 8.55), CREAM)) if False else None
        pf = cy - 4.5
        for dx in (-2.8, 0.0, 2.8):
            parts += arch_window(px + dx, pf, 2.2, 1.2, 2.5, CREAM)
            parts += arch_window(px + dx, pf, 5.6, 1.1, 2.3, CREAM)
            parts.append(box((1.6, 0.14, 0.24), (px + dx, pf - 0.14, 8.0), CREAM))
        for dy in (-3.0, 0.0, 3.0):
            parts += [box((0.1, 1.2, 2.4), (px + s * 4.55, cy + dy, 3.0), GLASS)]
        for cxo, cyo in ((-2.2, 1.5), (2.2, 1.5)):
            parts += chimney(
                px + cxo, cy + cyo, 8.4 + rise - 1.2, 8.4 + rise + 2.0, 0.9, 0.9, BRICK_DARK
            )
    # timber-post canopy all along the track
    parts += lean_to(-31, 31, -2.0, -5.0, 4.5, 3.95, METAL_ROOF, 0.16)
    k = 0
    while -31 + k * 3.5 <= 31 + 1e-6:
        x = -31 + k * 3.5
        parts.append(box((0.24, 0.24, 3.05), (x, -4.7, PLATFORM_H + 1.52), TIMBER_BROWN))
        parts.append(box((0.12, 1.2, 0.12), (x, -4.0, 3.55), TIMBER_BROWN, rot=(0.5, 0, 0)))
        k += 1
    parts += sign_board(0, -5.05, 4.2, 6.5, 0.6, "KRAKOW GLOWNY", 0.42, MAROON, GOLD)
    # the train shed
    parts += shed(32, 62, -16.5, -3.5, 6.2, 4.3, 5.0, col_ys=(-15.4, -3.9))
    parts += furniture(-48, -33, -1.4, 7.0, -5.2)
    parts += furniture(34, 60, -1.4, 7.0, -5.2)
    for k in range(5):
        parts += bench(-40 + k * 14, -15.5)
    for k in range(4):
        parts += bench(-18 + k * 14, -15.5)
    parts += platform_canopy(
        -50, 30, -15.9, -14.4, 4.0, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN
    )
    parts += footbridge(
        -36.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True
    )
    return parts


# Level 5: Debrecen, 1902. A red brick headhouse with a giant arched hall window under a baroque gable,
# two copper-domed towers, arcaded wings with mansard roofs, and a great train shed.
def level5():
    parts = platform(-75, 77, y1=-0.5)
    parts += island(-75, 77)
    cy = 5.0
    D = 14.0
    front = cy - D / 2
    # the wings
    for s in (-1, 1):
        wx = s * 25.0
        parts.append(box((22.0, D, 9.4), (wx, cy, 4.7), BRICK_ORANGE))
        parts.append(box((22.2, D + 0.2, 1.1), (wx, cy, 0.55), SANDSTONE_PALE))
        parts.append(box((22.2, D + 0.2, 0.3), (wx, cy, 5.55), SANDSTONE_PALE))
        parts.append(box((22.5, D + 0.5, 0.5), (wx, cy, 9.6), SANDSTONE_PALE))
        roof, rise = hip(wx, cy, 22.0, D, 9.8, 62, 0.2, SLATE, truncate=3.2)
        parts.append(roof)
        flat, _ = hip(
            wx,
            cy,
            22.0 - 2 * (7.0 - 3.2) / 1.0 * 0 + 0.0,
            D - 0.0,
            9.8 + rise,
            14,
            -0.8,
            SLATE,
            truncate=0.0,
        )
        parts.append(flat)
        parts.append(
            box((22.5, 0.1, 0.5), (wx, front - 0.3, 9.9 + 0.1), SANDSTONE_PALE)
        ) if False else None
        wf = front
        for k in range(6):
            x = wx + (k - 2.5) * 3.5
            parts += arch_window(x, wf, 1.1, 2.0, 4.2, FRAME, bars=True)
            parts += arch_window(x, wf, 6.1, 1.4, 2.6, FRAME)
            parts.append(box((2.0, 0.2, 0.3), (x, wf - 0.14, 8.9), SANDSTONE_PALE))
        parts.append(box((22.0, 0.8, 0.4), (wx, wf - 0.4, 5.3), SANDSTONE_PALE)) if False else None
        # terrace balustrade
        parts.append(box((22.0, 0.3, 0.12), (wx, wf - 1.6, 5.5), SANDSTONE_PALE)) if False else None
        # chimneys
        for dx in (-7.0, 7.0):
            parts += chimney(
                wx + dx, cy + 1.0, 9.8 + rise - 1.0, 9.8 + rise + 3.0, 1.0, 1.0, BRICK_DARK
            )
    # the centre hall with the giant window and the baroque gable
    hx, hw = 0.0, 18.0
    parts.append(box((hw, D, 13.0), (hx, cy, 6.5), BRICK_ORANGE))
    parts.append(box((hw + 0.2, D + 0.2, 1.1), (hx, cy, 0.55), SANDSTONE_PALE))
    parts.append(box((hw + 0.4, D + 0.4, 0.5), (hx, cy, 13.15), SANDSTONE_PALE))
    for dx in (-hw / 2, hw / 2):
        parts.append(box((0.8, D + 0.8, 13.0), (hx + dx, cy, 6.5), SANDSTONE_PALE))
    # giant arched window
    parts += arch_window(0, front, 1.3 + PLATFORM_H, 7.0, 10.2, FRAME, SHED_GLASS)
    for dx in (-2.4, -1.2, 1.2, 2.4):
        parts.append(box((0.08, 0.1, 6.0), (dx, front - 0.12, 2.2 + PLATFORM_H + 2.8), IRON))
    parts.append(
        cylinder(0.9, 0.1, (0, front - 0.14, 9.2), BRICK_DARK, rot=(math.pi / 2, 0, 0), vertices=24)
    )
    parts.append(
        cylinder(0.78, 0.12, (0, front - 0.15, 9.2), CREAM, rot=(math.pi / 2, 0, 0), vertices=24)
    )
    parts.append(box((0.05, 0.14, 0.6), (0, front - 0.2, 9.35), BLACK))
    parts.append(box((0.4, 0.14, 0.05), (0.15, front - 0.2, 9.2), BLACK))
    # baroque gable: stepped
    parts.append(
        prism(
            [
                (-6.5, 13.4),
                (6.5, 13.4),
                (4.5, 15.2),
                (2.2, 16.2),
                (0, 16.6),
                (-2.2, 16.2),
                (-4.5, 15.2),
            ],
            1.0,
            front - 0.2,
            SANDSTONE_PALE,
        )
    )
    parts.append(box((4.8, 0.14, 0.6), (0, front - 0.32, 14.3), SIGN))
    parts.append(text("KRAKOW", 0.5, (0, front - 0.42, 14.3), GOLD))
    parts.append(cylinder(0.18, 1.6, (0, front + 0.3, 17.2), STONE, vertices=8))
    # hall mansard roof
    mans, mr = hip(hx, cy, hw, D, 13.4, 60, 0.6, SLATE, truncate=3.8)
    parts.append(mans)
    top, tr = hip(hx, cy, hw - 4.0, D - 4.0, 13.4 + mr, 18, 0.0, SLATE, truncate=0.0)
    parts.append(top)
    parts.append(box((hw - 6.0, 0.15, 0.5), (hx, cy, 13.4 + mr + tr + 0.1), IRON))
    # towers
    for s in (-1, 1):
        tx, ty, tw = s * 14.0, front + 2.8, 5.6
        th = 20.0
        parts.append(box((tw, tw, th), (tx, ty, th / 2), BRICK_ORANGE))
        parts.append(box((tw + 0.2, tw + 0.2, 1.1), (tx, ty, 0.55), SANDSTONE_PALE))
        for z in (5.55, 9.8, 15.0):
            parts.append(box((tw + 0.25, tw + 0.25, 0.3), (tx, ty, z), SANDSTONE_PALE))
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(
                    box(
                        (0.5, 0.5, th),
                        (tx + sx * (tw / 2), ty + sy * (tw / 2), th / 2),
                        SANDSTONE_PALE,
                    )
                )
        parts += arch_window(tx, ty - tw / 2, 6.6, 1.5, 3.0, FRAME)
        parts += arch_window(tx, ty - tw / 2, 11.4, 1.3, 2.6, FRAME)
        parts.append(
            cylinder(
                0.85,
                0.12,
                (tx, ty - tw / 2 - 0.06, 17.4),
                CREAM,
                rot=(math.pi / 2, 0, 0),
                vertices=24,
            )
        )
        parts.append(box((0.05, 0.14, 0.6), (tx, ty - tw / 2 - 0.12, 17.5), BLACK))
        parts.append(box((0.4, 0.14, 0.05), (tx + 0.15, ty - tw / 2 - 0.12, 17.4), BLACK))
        parts.append(box((tw + 1.0, tw + 1.0, 0.5), (tx, ty, th + 0.25), SANDSTONE_PALE))
        for k in range(9):
            t = -tw / 2 - 0.4 + k * (tw + 0.8) / 8
            for a, b in (
                (t, -tw / 2 - 0.4),
                (t, tw / 2 + 0.4),
                (-tw / 2 - 0.4, t),
                (tw / 2 + 0.4, t),
            ):
                parts.append(box((0.14, 0.14, 0.9), (tx + a, ty + b, th + 1.0), SANDSTONE_PALE))
        parts.append(box((tw + 1.0, 0.12, 0.12), (tx, ty - tw / 2 - 0.4, th + 1.5), SANDSTONE_PALE))
        parts.append(box((tw + 1.0, 0.12, 0.12), (tx, ty + tw / 2 + 0.4, th + 1.5), SANDSTONE_PALE))
        parts.append(box((0.12, tw + 1.0, 0.12), (tx - tw / 2 - 0.4, ty, th + 1.5), SANDSTONE_PALE))
        parts.append(box((0.12, tw + 1.0, 0.12), (tx + tw / 2 + 0.4, ty, th + 1.5), SANDSTONE_PALE))
        parts.append(cylinder(2.3, 0.8, (tx, ty, th + 0.9), SANDSTONE_PALE, vertices=16))
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=2.5, location=(tx, ty, th + 1.3), segments=24, ring_count=12
        )
        dome = bpy.context.active_object
        dome.scale = (1, 1, 1.45)
        parts.append(finish(dome, VERDIGRIS))
        parts.append(
            cylinder(0.14, 2.6, (tx, ty, th + 1.3 + 3.6 + 1.0), BRASS, vertices=8, radius2=0.04)
        )
        parts.append(cylinder(0.3, 0.3, (tx, ty, th + 1.3 + 3.6 + 0.2), BRASS, vertices=10))
    # the platform canopy before the headhouse on steel posts
    parts += lean_to(-37, 37, front, front - 2.4, 6.0, 5.6, METAL_ROOF, 0.16)
    k = 0
    while -37 + k * 4.0 <= 37 + 1e-6:
        x = -37 + k * 4.0
        parts.append(box((0.26, 0.26, 4.6), (x, front - 2.2, PLATFORM_H + 2.3), IRON_GREEN))
        k += 1
    # entrance steps and terrace
    parts.append(box((12.0, 1.6, 0.4), (0, front - 0.9, 0.2), SANDSTONE_PALE)) if False else None
    # train shed behind, over both tracks
    parts += shed(38, 76, -16.8, -3.2, 7.0, 5.2, 5.0, col_ys=(-15.5, -3.5))
    parts += furniture(-72, -40, -1.4, 7.0, -5.2)
    parts += furniture(40, 72, -1.4, 7.0, -5.2)
    for k in range(7):
        parts += bench(-70 + k * 14, -15.5)
    parts += platform_canopy(
        -75, 36, -15.9, -14.4, 4.2, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN
    )
    parts += footbridge(
        -52.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True
    )
    return parts


def plain(level, parts):
    clear()
    export_at_origin(f"station_l{level}", parts())


BUILDS = {
    "station_l1": timber_depot,
    "station_l2": lambda: plain(2, level2),
    "station_l3": lambda: plain(3, level3),
    "station_l4": lambda: plain(4, level4),
    "station_l5": lambda: plain(5, level5),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = [name for name in sys.argv[sys.argv.index("--") + 2 :] if not name.startswith("--")]
    for name in names or BUILDS:
        BUILDS[name]()


if __name__ == "__main__":
    main()
