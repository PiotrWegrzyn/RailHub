"""Builds the five station levels in true metres: station_l1.glb to station_l5.glb.

Run: blender -b --factory-startup --python godot/blender/build_stations.py -- OUT_DIR

x runs along the track, -y towards the viewer, z up. The served track's centre line is y = -7.6, the
platform edge y = -6.0, a second track (levels 3 to 5) lies at y = -12.6 with an island platform
from y = -14.2 to -16. Platforms are 0.9 m high. The track itself is not modelled.

Levels follow the game's first look of each: 1 Wauseon (Ohio) depot, 2 Chester (Vermont), 3 Point of
Rocks (Maryland), 4 Jackson (Michigan) with a train shed, 5 Debrecen (1902) with a train shed.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from build_models import (  # noqa: E402
    BARN_RED,
    BLACK,
    BRASS,
    BRICK,
    CANOPY,
    COAL,
    COPPER,
    DOOR_GREEN,
    DOOR_RED,
    FRAME,
    GLASS,
    GOLD,
    PLINTH,
    SIGN,
    SLATE,
    STEEL,
    STONE,
    TEAK,
    TILES,
    WHITEWASH,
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
    window,
)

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
    top = [bm.verts.new(v) for v in ((-tx, -ty, z + rise), (tx, -ty, z + rise), (tx, ty, z + rise), (-tx, ty, z + rise))]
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
    parts.append(cylinder(r + 0.08, 0.08, (x, yf - 0.03, zc), frame, rot=(math.pi / 2, 0, 0), vertices=20))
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
        parts.append(cylinder(r, 0.1, (x, yf - 0.04, zc), mat, rot=(math.pi / 2, 0, 0), vertices=18))
        parts.append(cylinder(r + 0.1, 0.07, (x, yf - 0.02, zc), STONE, rot=(math.pi / 2, 0, 0), vertices=18))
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
            parts.append(box((0.04, y1 - y0 - 0.2, 0.02), (x0 + 1.5 + k * 3, (y0 + y1) / 2, PLATFORM_H + 0.005), PLINTH))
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
            box((depth, ln, 0.12), (x, (y_wall + y_front) / 2, z_top - 0.5 - 0.1), mat, rot=(-ang, 0, 0))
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
    parts.append(box((length, width, 0.16), ((x_top + x_bottom) / 2, y, z_top / 2 - 0.15), mat, rot=(0, ang, 0)))
    n = max(int(abs(dx) / 0.3), 2)
    for k in range(n):
        t = (k + 0.5) / n
        parts.append(
            box((0.3, width - 0.1, 0.05), (x_top + dx * t, y, z_top * (1 - t) - 0.05), mat)
        )
    for s in (-1, 1):
        parts.append(
            box((length, 0.06, 0.06), ((x_top + x_bottom) / 2, y + s * (width / 2 - 0.03), z_top / 2 + 0.9), rail, rot=(0, ang, 0))
        )
        for k in range(0, n + 1, 3):
            t = k / n
            parts.append(box((0.04, 0.04, 0.9), (x_top + dx * t, y + s * (width / 2 - 0.03), z_top * (1 - t) + 0.45), rail))
    return parts


def footbridge(x, y_a, y_b, deck_z, stair_a_to, stair_b_to, z_a=PLATFORM_H, z_b=0.0, roofed=False, truss=True):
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
                    box((0.05, math.hypot(1.2, span / n), 0.05), (xs, yy + span / n / 2, deck_z + 0.75), IRON_GREEN,
                        rot=((a if k % 2 else -a), 0, 0))
                )
    for yy in (y_lo + 0.5, y_hi - 0.5):
        parts.append(box((width, 0.3, 0.1), (x, yy, deck_z + 2.5), IRON_GREEN)) if roofed else None
    if roofed:
        parts.append(box((width + 0.4, span + 0.6, 0.1), (x, cy, deck_z + 2.55), SLATE))
        for s in (-1, 1):
            for yy in (y_lo + 0.1, y_hi - 0.1, cy):
                parts.append(box((0.1, 0.1, 1.3), (x + s * (width / 2 - 0.05), yy, deck_z + 1.9), IRON_GREEN))
    for yy, z_end, to in ((y_a, z_a, stair_a_to), (y_b, z_b, stair_b_to)):
        for s in (-1, 1):
            parts.append(box((0.35, 0.35, deck_z - z_end), (x + s * (width / 2 - 0.2), yy, z_end + (deck_z - z_end) / 2), IRON_GREEN))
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
    ridge_z = spring + rise + 0.3
    for off in (-half * 0.7, -half * 0.35, 0, half * 0.35, half * 0.7):
        ang = math.asin(off / radius)
        z = cz + radius * math.cos(ang) + 0.2
        parts.append(box((x1 - x0, 0.1, 0.1), ((x0 + x1) / 2, cy + off, z), IRON_GREEN))
    for y in col_ys or (y_left, y_right):
        for k in range(int((x1 - x0) / rib_step) + 1):
            xr = x0 + k * rib_step
            parts.append(box((0.3, 0.3, spring - PLATFORM_H), (xr, y, PLATFORM_H + (spring - PLATFORM_H) / 2), IRON_GREEN))
            parts.append(box((0.5, 0.5, 0.15), (xr, y, PLATFORM_H + 0.08), IRON))
        parts.append(box((x1 - x0, 0.2, 0.3), ((x0 + x1) / 2, y, spring - 0.15), IRON_GREEN))
    return parts


def platform_canopy(x0, x1, y_back, y_front, z, mat, post_step=3.5, post_y=None, thick=0.14, slope=0.0, posts_mat=TIMBER_BROWN):
    parts = lean_to(x0, x1, y_back, y_front, z, z - slope, mat, thick)
    py = y_front + 0.3 if post_y is None else post_y
    k = 0
    while x0 + k * post_step <= x1 + 1e-6:
        x = x0 + k * post_step
        parts.append(box((0.2, 0.2, z - slope - PLATFORM_H), (x, py, PLATFORM_H + (z - slope - PLATFORM_H) / 2), posts_mat))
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
        filepath=str(OUT / f"{name}.glb"), export_format="GLB", use_selection=True, export_apply=True
    )
    bpy.data.objects.remove(obj, do_unlink=True)


def small_clear():
    clear()


# Level 1: Wauseon, Ohio. A long one-storey clapboard depot with a bay by the track and a freight end.
def level1():
    parts = platform(-30, 30, y1=-0.5)
    L, D, eave = 16.0, 6.0, 3.9
    cx, cy = -2.0, 1.0
    wall, rise_top = gabled(cx, cy, L, D, eave, 30, 0.9, CLAPBOARD, SHINGLE, thick=0.14)
    parts += wall
    front = cy - D / 2
    parts.append(box((L + 0.06, D + 0.06, 1.2), (cx, cy, 0.9 + 0.6), DADO))
    parts.append(box((L + 0.12, D + 0.12, 0.12), (cx, cy, 2.12), FRAME))
    parts.append(box((L + 0.12, D + 0.12, 0.12), (cx, cy, eave - 0.05), FRAME))
    for dx in (-L / 2, L / 2):
        parts.append(box((0.14, D + 0.14, eave), (cx + dx, cy, eave / 2), FRAME))
    for x in (-8.5, -5.5, 1.5, 4.5):
        parts += window(cx + x, front, 2.5 + 0.0, 1.0, 1.5, FRAME)
    parts += door(cx - 3.0, front, 0.9, 1.1, 2.1, DOOR_GREEN)
    parts += door(cx + 5.8, front, 0.9, 1.1, 2.1, DOOR_GREEN)
    # the bay by the track with three windows, a lean roof, and the name board
    bx = cx - 0.5
    parts.append(box((3.4, 1.0, 2.9), (bx, front - 0.5, 0.9 + 1.45), CLAPBOARD))
    parts.append(box((3.5, 1.1, 0.7), (bx, front - 0.5, 0.9 + 0.35), DADO))
    for dx in (-1.0, 0.0, 1.0):
        parts += window(bx + dx, front - 1.0, 2.55, 0.7, 1.4, FRAME)
    parts += lean_to(bx - 2.0, bx + 2.0, front + 0.0, front - 1.3, 4.0, 3.55, SHINGLE, 0.1)
    parts += sign_board(bx, front - 0.05, eave + 0.05 + 0.55, 3.8, 0.55, "PODGORZE", 0.38, SIGN, FRAME)
    # eaves brackets at the gable ends
    for dx in (-L / 2, L / 2):
        for dy in (-1.8, 1.8):
            parts.append(box((0.1, 0.9, 0.1), (cx + dx + (0.45 if dx > 0 else -0.45), cy + dy, eave + 0.0), TIMBER_GREY, rot=(0, 0, 0)))
    parts += chimney(cx + 1.0, cy + 0.3, rise_top - 1.3, rise_top + 1.0, 0.8, 0.8)
    # the lower freight end with a sliding door
    fx = cx + L / 2 + 3.0
    annex, annex_top = gabled(fx, cy + 0.4, 6.0, 5.0, 3.0, 28, 0.6, CLAPBOARD, SHINGLE, thick=0.12)
    parts += annex
    parts.append(box((6.06, 5.06, 1.0), (fx, cy + 0.4, 0.9 + 0.1), DADO))
    parts += [
        box((2.8, 0.1, 2.4), (fx, cy + 0.4 - 2.5 - 0.05, 0.9 + 1.2), TIMBER_BROWN),
        box((3.0, 0.1, 0.1), (fx, cy + 0.4 - 2.5 - 0.1, 0.9 + 2.45), IRON),
        box((0.1, 0.1, 2.4), (fx - 1.4, cy + 0.4 - 2.5 - 0.1, 0.9 + 1.2), FRAME),
        box((0.1, 0.1, 2.4), (fx + 1.4, cy + 0.4 - 2.5 - 0.1, 0.9 + 1.2), FRAME),
    ]
    parts.append(box((2.9, 0.12, 0.1), (fx, cy + 0.4 - 2.55, 0.9 + 1.2), FRAME, rot=(0, 0.7, 0)))
    for k in range(3):
        parts.append(box((0.7, 0.6, 0.6), (fx + 3.9 + 0.0, -4.5 + k * 0.8, PLATFORM_H + 0.3), TEAK))
    # a porch on posts over the track-side door of the freight end
    parts += lean_to(fx - 1.8, fx + 1.8, cy + 0.4 - 2.5, cy + 0.4 - 4.0, 3.6, 3.3, SHINGLE, 0.1)
    for dx in (-1.8, 1.8):
        parts.append(box((0.14, 0.14, 2.4), (fx + dx, cy + 0.4 - 4.0 + 0.1, PLATFORM_H + 1.2), FRAME))
    parts += picket_fence(-30, -10.5, -0.9, PLATFORM_H)
    parts += picket_fence(20, 30, -0.9, PLATFORM_H)
    parts += picket_fence(-12, 18.5, 4.8, 0.0)
    parts += furniture(-27, -14, -1.4, 7.0, -5.2)
    parts += lamp_post(22, -5.2) + bench(26, -1.4)
    return parts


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
    cg, cg_top = gabled(cx, front + 0.4 - 0.1, 3.6, gw, 1.3, 40, 0.3, BRICK, SLATE, z0=eave - 1.0, quarter=True)
    parts += cg
    gy = front - 1.3
    for dx in (-1.1, 0.0, 1.1):
        parts += arch_window(cx + dx, front - 1.5, eave + 0.1, 0.8, 1.5 + (0.3 if dx == 0 else 0), DOOR_GREEN)
    # windows and doors on the front
    for dx in (-8.0, -5.2, 2.6, 5.4):
        parts += arch_window(cx + dx, front, 1.7, 1.1, 2.2, DOOR_GREEN)
    parts += door(cx - 1.7, front, PLATFORM_H, 1.5, 2.7, DOOR_GREEN, arched=True)
    parts += door(cx + 0.0 + 1.2 - 0.0 + 8.3 - 0.0, front, PLATFORM_H, 1.3, 2.5, DOOR_GREEN, arched=True)
    # the skirt canopy of brown metal with green brackets and scallops
    parts += lean_to(cx - L / 2 - 1.4, cx + L / 2 + 1.4, front + 0.05, front - 3.0, 4.05, 3.55, METAL_ROOF, 0.14)
    parts += brackets(cx - L / 2 - 1.0, cx + L / 2 + 1.0, front, front - 2.9, 3.9, 2.5, DOOR_GREEN)
    for k in range(int((L + 2) / 0.9)):
        parts.append(
            box((0.7, 0.05, 0.28), (cx - L / 2 - 1.0 + k * 0.9 + 0.45, front - 3.0, 3.35), DOOR_GREEN)
        )
    parts += sign_board(cx + 1.5, front - 3.03, 3.55 - 0.45, 5.4, 0.55, "NOWY SACZ", 0.4, MAROON, GOLD)
    # canopy over each gable end, short
    for s in (-1, 1):
        ex = cx + s * (L / 2)
        parts += lean_to(ex + s * 0.05, ex + s * 1.6, cy - D / 2 + 0.2, cy - D / 2 - 3.0, 4.05, 3.55, METAL_ROOF, 0.1)[:0]
    # a gabled dormer at the back and three chimneys
    back_dormer, _ = gabled(cx + 3.0, cy + D / 2 - 1.2, 2.4, 2.2, 1.2, 40, 0.2, BRICK, SLATE, z0=eave - 0.5, quarter=True)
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
        dm, _ = gabled(cx + dx, front - 0.05 + 1.8 - 1.8 + 0.0 + 0.0, 3.6, 3.0, 2.2, 52, 0.3, BRICK, SLATE, z0=eave - 1.0, quarter=True)
        shift(dm, 0, -0.9 + 0.0, 0)
        parts += dm
        parts += arch_window(cx + dx, front - 1.7, eave + 0.2, 0.9, 1.7, CREAM)
        parts.append(box((2.2, 0.08, 0.1), (cx + dx, front - 1.75, eave + 2.4), CREAM, rot=(0, 0.0, 0)))
    # windows: two storeys
    for dx in (-8.0, -4.6, -1.4, 1.4, 4.6, 8.0):
        parts += arch_window(cx + dx, front, 2.3, 1.0, 2.0, CREAM)
        parts += arch_window(cx + dx, front, 5.2, 0.9, 1.8, CREAM)
    parts += door(cx, front, PLATFORM_H, 1.6, 2.7, DOOR_GREEN, arched=True)
    # skirt canopy, dark
    parts += lean_to(cx - L / 2 - 0.5, cx + L / 2 + 0.5, front + 0.05, front - 3.4, 4.35, 3.8, METAL_ROOF, 0.16)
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
    parts.append(box((L + 6, 1.6, 0.04), (cx, front - 0.6, PLATFORM_H + 0.02), BRICK_PAVING)) if False else None
    # the island platform with a light canopy
    parts += platform_canopy(-30, 30, -15.9, -14.4, 4.1, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN)
    # a roofed footbridge crossing both tracks
    parts += footbridge(20.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True)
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
    front = cy - D / 2 + 0.5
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
            parts += chimney(px + cxo, cy + cyo, 8.4 + rise - 1.2, 8.4 + rise + 2.0, 0.9, 0.9, BRICK_DARK)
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
    parts += platform_canopy(-50, 30, -15.9, -14.4, 4.0, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN)
    parts += footbridge(-36.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True)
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
        flat, _ = hip(wx, cy, 22.0 - 2 * (7.0 - 3.2) / 1.0 * 0 + 0.0, D - 0.0, 9.8 + rise, 14, -0.8, SLATE, truncate=0.0)
        parts.append(flat)
        parts.append(box((22.5, 0.1, 0.5), (wx, front - 0.3, 9.9 + 0.1), SANDSTONE_PALE)) if False else None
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
            parts += chimney(wx + dx, cy + 1.0, 9.8 + rise - 1.0, 9.8 + rise + 3.0, 1.0, 1.0, BRICK_DARK)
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
    parts.append(cylinder(0.9, 0.1, (0, front - 0.14, 9.2), BRICK_DARK, rot=(math.pi / 2, 0, 0), vertices=24))
    parts.append(cylinder(0.78, 0.12, (0, front - 0.15, 9.2), CREAM, rot=(math.pi / 2, 0, 0), vertices=24))
    parts.append(box((0.05, 0.14, 0.6), (0, front - 0.2, 9.35), BLACK))
    parts.append(box((0.4, 0.14, 0.05), (0.15, front - 0.2, 9.2), BLACK))
    # baroque gable: stepped
    parts.append(prism([(-6.5, 13.4), (6.5, 13.4), (4.5, 15.2), (2.2, 16.2), (0, 16.6), (-2.2, 16.2), (-4.5, 15.2)], 1.0, front - 0.2, SANDSTONE_PALE))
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
                parts.append(box((0.5, 0.5, th), (tx + sx * (tw / 2), ty + sy * (tw / 2), th / 2), SANDSTONE_PALE))
        parts += arch_window(tx, ty - tw / 2, 6.6, 1.5, 3.0, FRAME)
        parts += arch_window(tx, ty - tw / 2, 11.4, 1.3, 2.6, FRAME)
        parts.append(cylinder(0.85, 0.12, (tx, ty - tw / 2 - 0.06, 17.4), CREAM, rot=(math.pi / 2, 0, 0), vertices=24))
        parts.append(box((0.05, 0.14, 0.6), (tx, ty - tw / 2 - 0.12, 17.5), BLACK))
        parts.append(box((0.4, 0.14, 0.05), (tx + 0.15, ty - tw / 2 - 0.12, 17.4), BLACK))
        parts.append(box((tw + 1.0, tw + 1.0, 0.5), (tx, ty, th + 0.25), SANDSTONE_PALE))
        for k in range(9):
            t = -tw / 2 - 0.4 + k * (tw + 0.8) / 8
            for a, b in ((t, -tw / 2 - 0.4), (t, tw / 2 + 0.4), (-tw / 2 - 0.4, t), (tw / 2 + 0.4, t)):
                parts.append(box((0.14, 0.14, 0.9), (tx + a, ty + b, th + 1.0), SANDSTONE_PALE))
        parts.append(box((tw + 1.0, 0.12, 0.12), (tx, ty - tw / 2 - 0.4, th + 1.5), SANDSTONE_PALE))
        parts.append(box((tw + 1.0, 0.12, 0.12), (tx, ty + tw / 2 + 0.4, th + 1.5), SANDSTONE_PALE))
        parts.append(box((0.12, tw + 1.0, 0.12), (tx - tw / 2 - 0.4, ty, th + 1.5), SANDSTONE_PALE))
        parts.append(box((0.12, tw + 1.0, 0.12), (tx + tw / 2 + 0.4, ty, th + 1.5), SANDSTONE_PALE))
        parts.append(cylinder(2.3, 0.8, (tx, ty, th + 0.9), SANDSTONE_PALE, vertices=16))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2.5, location=(tx, ty, th + 1.3), segments=24, ring_count=12)
        dome = bpy.context.active_object
        dome.scale = (1, 1, 1.45)
        parts.append(finish(dome, VERDIGRIS))
        parts.append(cylinder(0.14, 2.6, (tx, ty, th + 1.3 + 3.6 + 1.0), BRASS, vertices=8, radius2=0.04))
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
    parts += platform_canopy(-75, 36, -15.9, -14.4, 4.2, METAL_ROOF, 5.0, -15.4, slope=0.2, posts_mat=IRON_GREEN)
    parts += footbridge(-52.0, -5.0, -15.1, 5.8, 8.0, 8.0, z_a=PLATFORM_H, z_b=PLATFORM_H, roofed=True)
    return parts


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for i, build in enumerate((level1, level2, level3, level4, level5), 1):
        clear()
        export_at_origin(f"station_l{i}", build())


if __name__ == "__main__":
    main()
