"""Builds the 1850 town's works in true metres: church, sugar refinery, barrel maker, sausage maker,
potter, fish dryer and big bakery.

Run: blender -b --factory-startup --python godot/blender/build_works.py -- OUT_DIR

Same conventions as build_models.py: the front faces -y, z is up, the origin is the middle of the
footprint on the ground.
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import (  # noqa: E402
    AWNING,
    BRICK,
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
    TILES,
    WHITEWASH,
    box,
    clear,
    cylinder,
    finish,
    material,
    prism,
    srgb,
    text,
)

OUT = Path(sys.argv[sys.argv.index("--") + 1])

PLASTER_PINK = material("works_plaster_pink", srgb("D9B9A0"), 0.95)
PLASTER_CREAM = material("works_plaster_cream", srgb("E2D3AE"), 0.95)
TIMBER = material("works_timber", srgb("6E5136"), 0.95)
TIMBER_DARK = material("works_timber_dark", srgb("4A3624"), 0.95)
TIMBER_PALE = material("works_timber_pale", srgb("A58B65"), 0.95)
OAK = material("works_oak", srgb("8A6A42"), 0.9)
HOOP = material("works_hoop", srgb("3A3836"), 0.5, 0.7)
CLAY = material("works_clay", srgb("B4663E"), 0.95)
CLAY_DARK = material("works_clay_dark", srgb("8A4A2E"), 0.95)
SOOTY_BRICK = material("works_sooty_brick", srgb("6E4538"), 0.95)
BRICK_PALE = material("works_brick_pale", srgb("A8604A"), 0.95)
VERDIGRIS = material("works_verdigris", srgb("5E8272"), 0.6, 0.3)
SHINGLE = material("works_shingle", srgb("5A4C42"), 0.95)
THATCH_GREY = material("works_thatch", srgb("8B7A55"), 1.0)
FISH = material("works_fish", srgb("B9A98A"), 0.6)
FISH_DARK = material("works_fish_dark", srgb("8E7A58"), 0.6)
SUGAR_WHITE = material("works_sugar_white", srgb("EDE8DC"), 0.9)
SAUSAGE = material("works_sausage", srgb("8A3A2C"), 0.7)
WARM_SIGN = material("works_warm_sign", srgb("4A2E1E"), 0.6)
STRAW = material("works_straw", srgb("C9A85A"), 0.95)
PAVING = material("works_paving", srgb("8D877C"), 0.95)


def export(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_flat()
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    corners = [obj.matrix_world @ __import__("mathutils").Vector(c) for c in obj.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"WORKS {name}: x {lo[0]:.1f}..{hi[0]:.1f} y {lo[1]:.1f}..{hi[1]:.1f} h {hi[2]:.1f} tris {tris}")
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{name}.glb"), export_format="GLB", use_selection=True, export_apply=True
    )
    bpy.data.objects.remove(obj, do_unlink=True)


def win(face, pos, z, w, h, at, frame=FRAME, arch=False):
    """A window on the front (face 'f', at y = at, pos is x) or the left wall (face 'l', at x = at, pos is y)."""
    parts = []
    if face == "f":
        parts.append(box((w + 0.2, 0.1, h + 0.2), (pos, at - 0.04, z), frame))
        parts.append(box((w, 0.1, h), (pos, at - 0.07, z), GLASS))
        parts.append(box((0.05, 0.1, h), (pos, at - 0.1, z), frame))
        parts.append(box((w, 0.1, 0.05), (pos, at - 0.1, z + h * 0.1), frame))
        parts.append(box((w + 0.3, 0.2, 0.08), (pos, at - 0.1, z - h / 2 - 0.1), frame))
    else:
        parts.append(box((0.1, w + 0.2, h + 0.2), (at - 0.04, pos, z), frame))
        parts.append(box((0.1, w, h), (at - 0.07, pos, z), GLASS))
        parts.append(box((0.1, 0.05, h), (at - 0.1, pos, z), frame))
        parts.append(box((0.1, w, 0.05), (at - 0.1, pos, z + h * 0.1), frame))
        parts.append(box((0.2, w + 0.3, 0.08), (at - 0.1, pos, z - h / 2 - 0.1), frame))
    return parts


def gable_y(x0, x1, y0, y1, eave, pitch, over, thick, roof_mat, wall_mat, base=0.0):
    """Walls and roof of a gabled block with its ridge along y (gables front and back)."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    rise = w / 2 * math.tan(math.radians(pitch))
    parts = [prism([(x0, base), (x1, base), (x1, eave), (cx, eave + rise), (x0, eave)], y1 - y0, y0, wall_mat)]
    run = w / 2 + over
    slope = run / math.cos(math.radians(pitch))
    length = y1 - y0 + 2 * over
    cy = (y0 + y1) / 2
    for side in (-1, 1):
        a = math.radians(pitch)
        mid_x = cx + side * run / 2
        mid_z = eave + (w / 2 - over) * math.tan(a) / 2
        normal = (side * math.sin(a), math.cos(a))
        parts.append(
            box(
                (slope, length, thick),
                (mid_x + normal[0] * thick / 2, cy, mid_z + normal[1] * thick / 2),
                roof_mat,
                rot=(0, side * a, 0),
            )
        )
    parts.append(box((0.3, length, 0.12), (cx, cy, eave + rise + thick * 0.6), roof_mat))
    return parts, rise


def gable_x(x0, x1, y0, y1, eave, pitch, over, thick, roof_mat, wall_mat, base=0.0):
    """The same with the ridge along x (long side to the front)."""
    d = y1 - y0
    cy = (y0 + y1) / 2
    rise = d / 2 * math.tan(math.radians(pitch))
    parts = []
    wall = prism([(y0, base), (y1, base), (y1, eave), (cy, eave + rise), (y0, eave)], x1 - x0, x0, wall_mat)
    wall.rotation_euler = (0, 0, 0)
    # the prism extrudes along y, so build the wall as a box plus two gable triangles instead
    bpy.data.objects.remove(wall, do_unlink=True)
    parts.append(box((x1 - x0, d, eave - base), ((x0 + x1) / 2, cy, (eave + base) / 2), wall_mat))
    for x in (x0, x1):
        tri = prism([(y0, eave), (y1, eave), (cy, eave + rise)], 0.01, 0, wall_mat)
        tri.rotation_euler = (0, 0, math.pi / 2)
        tri.location = (x + 0.005, 0, 0)
        # bake into mesh coordinates through a transform
        bpy.context.view_layer.objects.active = tri
        tri.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
        parts.append(tri)
    a = math.radians(pitch)
    run = d / 2 + over
    slope = run / math.cos(a)
    length = x1 - x0 + 2 * over
    cx = (x0 + x1) / 2
    for side in (-1, 1):
        mid_y = cy + side * run / 2
        mid_z = eave + (d / 2 - over) * math.tan(a) / 2
        normal = (side * math.sin(a), math.cos(a))
        parts.append(
            box(
                (length, slope, thick),
                (cx, mid_y + normal[0] * thick / 2, mid_z + normal[1] * thick / 2),
                roof_mat,
                rot=(-side * a, 0, 0),
            )
        )
    parts.append(box((length, 0.3, 0.12), (cx, cy, eave + rise + thick * 0.6), roof_mat))
    return parts, rise


def chimney(x, y, z0, z1, w, d, mat=BRICK, cap=PLINTH, taper=0.0):
    parts = [box((w, d, z1 - z0), (x, y, (z0 + z1) / 2), mat)]
    parts.append(box((w + 0.25, d + 0.25, 0.25), (x, y, z1 + 0.1), cap))
    parts.append(box((w + 0.12, d + 0.12, 0.2), (x, y, z1 - 0.5), cap))
    return parts


def barrel(x, y, z, lying=None, r=0.38, h=0.9, mat=OAK):
    """A barrel: staves, a belly and iron hoops. lying is 'x', 'y' or None for upright."""
    rot = {None: (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[lying]
    parts = [
        cylinder(r * 0.84, h, (x, y, z), mat, rot=rot, vertices=14),
        cylinder(r, h * 0.55, (x, y, z), mat, rot=rot, vertices=14),
    ]
    off = {None: (0, 0, 1), "x": (1, 0, 0), "y": (0, 1, 0)}[lying]
    for k in (-0.36, 0.36):
        rr = r * 0.9 if abs(k) > 0.3 else r
        parts.append(
            cylinder(
                rr * 1.01,
                0.05,
                (x + off[0] * k * h, y + off[1] * k * h, z + off[2] * k * h),
                HOOP,
                rot=rot,
                vertices=14,
            )
        )
    return parts


# ---------------------------------------------------------------------------------------------


def church():
    """A village church of about 1850: whitewashed, 8 by 12 m nave under a steep shingle roof,
    a 5 m west tower with a verdigris spire, 16 m overall footprint."""
    parts = []
    nx0, nx1, ny0, ny1 = -4.2, 4.2, -3.0, 5.0
    eave = 6.2
    nave, rise = gable_y(nx0, nx1, ny0, ny1, eave, 52, 0.45, 0.14, SHINGLE, WHITEWASH, base=0.0)
    parts += nave
    parts.append(box((8.8, 8.6, 0.5), (0, 1.0, 0.25), STONE))
    # chancel, narrower, at the east end
    chan, _ = gable_y(-2.6, 2.6, 5.0, 8.0, 5.0, 52, 0.35, 0.12, SHINGLE, WHITEWASH)
    parts += chan
    parts.append(box((5.6, 3.8, 0.45), (0, 6.5, 0.22), STONE))
    # west tower, in front of the nave
    tx, ty0, ty1 = 0.0, -9.0, -4.0
    th = 13.0
    parts.append(box((5.4, 5.2, th), (0, -5.1, th / 2), WHITEWASH))
    parts.append(box((5.8, 5.6, 0.6), (0, -5.1, 0.3), STONE))
    parts.append(box((5.6, 5.4, 0.25), (0, -5.1, th), STONE))
    # belfry openings on four sides
    for z0 in (th - 3.2,):
        for sx in (-1, 1):
            parts.append(box((0.1, 1.0, 2.2), (sx * 2.72, -5.1, z0), GLASS))
            parts.append(box((0.1, 1.5, 0.15), (sx * 2.73, -5.1, z0 + 1.2), FRAME))
        parts.append(box((1.0, 0.1, 2.2), (0, -7.72, z0), GLASS))
        parts.append(box((1.5, 0.1, 0.15), (0, -7.73, z0 + 1.2), FRAME))
    # clock face
    parts.append(cylinder(0.65, 0.08, (0, -7.77, th - 6.0), FRAME, rot=(math.pi / 2, 0, 0), vertices=20))
    parts.append(box((0.06, 0.1, 0.45), (0, -7.83, th - 5.85), STEEL))
    parts.append(box((0.3, 0.1, 0.06), (0.12, -7.83, th - 6.0), STEEL))
    # spire: eight-sided, with a little lantern step and a gilt ball and cross
    parts.append(cylinder(3.5, 4.2, (0, -5.1, th + 2.1 + 0.1), SHINGLE, vertices=8, radius2=1.0, rot=(0, 0, math.pi / 8)))
    parts.append(cylinder(1.1, 7.5, (0, -5.1, th + 4.4 + 3.75), VERDIGRIS, vertices=8, radius2=0.12, rot=(0, 0, math.pi / 8)))
    sp_top = th + 4.4 + 7.5
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(0, -5.1, sp_top + 0.1), segments=12, ring_count=8)
    parts.append(finish(bpy.context.active_object, GOLD))
    parts.append(box((0.1, 0.1, 1.2), (0, -5.1, sp_top + 0.9), GOLD))
    parts.append(box((0.6, 0.1, 0.1), (0, -5.1, sp_top + 1.15), GOLD))
    # west door with a stone surround and steps
    parts.append(box((2.2, 0.18, 3.3), (0, -7.8, 1.9), STONE))
    parts.append(box((1.5, 0.2, 2.7), (0, -7.84, 1.65), DOOR_GREEN))
    parts.append(box((1.5, 0.2, 0.35), (0, -7.86, 3.1), DOOR_GREEN))
    parts.append(box((3.2, 0.9, 0.2), (0, -8.2, 0.1), STONE))
    # tall arched windows along the nave, both sides, with buttresses between
    for y in (-0.5, 1.6, 3.8):
        for sx in (-1, 1):
            x = sx * 4.2
            parts.append(box((0.12, 1.0, 3.0), (x + sx * 0.03, y, 3.4), GLASS))
            parts.append(box((0.14, 1.4, 0.18), (x + sx * 0.04, y, 4.95), STONE))
            parts.append(box((0.14, 1.4, 0.18), (x + sx * 0.04, y, 1.85), STONE))
    for y in (-1.6, 0.55, 2.7, 4.8):
        for sx in (-1, 1):
            parts.append(box((0.6, 0.6, 4.2), (sx * 4.5, y, 2.1), WHITEWASH))
            parts.append(box((0.7, 0.7, 0.2), (sx * 4.5, y, 0.1), STONE))
            parts.append(box((0.6, 0.6, 0.12), (sx * 4.5, y, 4.3), STONE))
    # vestry lean-to on the right of the chancel
    parts.append(box((2.6, 3.0, 3.2), (3.9, 6.8, 1.6), WHITEWASH))
    parts.append(box((2.9, 3.3, 0.14), (3.9, 6.8, 3.3), SHINGLE))
    # east gable cross
    parts.append(box((0.1, 0.1, 1.0), (0, 8.0, 5.0 + 2.6 * math.tan(math.radians(52)) + 0.5), GOLD))
    parts.append(box((0.5, 0.1, 0.1), (0, 8.0, 5.0 + 2.6 * math.tan(math.radians(52)) + 0.7), GOLD))
    # lych gate wall stub and gravestones
    for x, y in ((-6.5, -2.0), (-7.0, 1.0), (6.8, -3.0), (6.3, 0.5), (-6.4, 4.5)):
        parts.append(box((0.5, 0.12, 0.9), (x, y, 0.45), STONE))
    export("church", parts)


def sugar_refinery():
    """A brick block of five storeys, 14 by 10 m, 17 m to the eaves, a roof hoist and a 30 m chimney."""
    w, d, floors, fh = 14.0, 10.0, 5, 3.5
    eave = floors * fh
    parts = [box((w, d, eave), (0, 0, eave / 2), BRICK)]
    parts.append(box((w + 0.3, d + 0.3, 0.8), (0, 0, 0.4), PLINTH))
    for z in range(1, floors):
        parts.append(box((w + 0.12, d + 0.12, 0.14), (0, 0, z * fh), BRICK_PALE))
    parts.append(box((w + 0.5, d + 0.5, 0.4), (0, 0, eave + 0.1), STONE))
    parts.append(box((w + 0.3, 0.45, 1.3), (0, -d / 2 + 0.1, eave + 0.65), BRICK))
    parts.append(box((w + 0.3, 0.45, 1.3), (0, d / 2 - 0.1, eave + 0.65), BRICK))
    roof, rise = gable_y(-w / 2 + 0.2, w / 2 - 0.2, -d / 2 + 0.2, d / 2 - 0.2, eave + 0.3, 12, 0.3, 0.15, SLATE, BRICK)
    parts += roof[1:]
    # pale gable ends over the flat roof: just the gable triangles from the prism body
    parts.append(roof[0])
    xs = [-5.4 + k * 2.7 for k in range(5)]
    front, left = -d / 2, -w / 2
    for fl in range(floors):
        z = 0.8 + fl * fh + 1.9
        if fl == 0:
            z = 2.7
        for i, x in enumerate(xs):
            if (fl == 0 or fl == floors - 1) and i == 2:
                continue
            parts += win("f", x, z, 1.0, 1.5, front)
        for y in (-3.0, 0.0, 3.0):
            parts += win("l", y, z, 1.0, 1.5, left)
    # loading door with a gantry hoist at the top
    parts.append(box((2.2, 0.2, 3.0), (0, front - 0.05, 1.6), DOOR_RED))
    parts.append(box((3.0, 0.18, 0.25), (0, front - 0.06, 3.3), STONE))
    zt = eave - 1.8
    parts.append(box((1.3, 0.2, 2.0), (0, front - 0.1, zt), DOOR_RED))
    parts.append(box((0.3, 0.3, 0.3), (0, front - 0.2, eave + 0.3), TIMBER_DARK))
    parts.append(box((0.2, 1.7, 0.2), (0, front - 0.75, eave + 0.2), TIMBER_DARK))
    parts.append(box((0.06, 0.06, 4.6), (0, front - 1.5, eave - 2.1), HOOP))
    parts.append(box((0.6, 0.5, 0.7), (0, front - 1.5, eave - 4.6), SUGAR_WHITE))
    parts.append(box((8.2, 0.12, 0.95), (0, front - 0.06, eave + 0.65), SUGAR_WHITE))
    parts.append(text("SUGAR WORKS", 0.52, (0, front - 0.14, eave + 0.65), WARM_SIGN))
    # tall brick chimney at the back right, tapering, with a small boiler house
    cx, cy = w / 2 + 1.6, d / 2 - 2.2
    parts.append(box((3.4, 3.4, 5.4), (cx, cy, 2.7), BRICK))
    parts.append(box((3.8, 3.8, 0.3), (cx, cy, 5.5), SLATE))
    parts.append(box((3.0, 3.0, 1.0), (cx, cy, 5.9), BRICK_PALE))
    parts.append(
        cylinder(1.5, 26.0, (cx, cy, 5.8 + 13.0), SOOTY_BRICK, vertices=4, radius2=0.85, rot=(0, 0, math.pi / 4))
    )
    parts.append(
        cylinder(1.02, 0.7, (cx, cy, 5.8 + 26.35), STONE, vertices=4, radius2=1.12, rot=(0, 0, math.pi / 4))
    )
    parts.append(
        cylinder(1.14, 0.4, (cx, cy, 5.8 + 25.0), STONE, vertices=4, radius2=1.14, rot=(0, 0, math.pi / 4))
    )
    export("sugar_refinery", parts)


def barrel_maker():
    """A timber cooperage, 11 by 8 m, with barrels stacked in its yard in front."""
    parts = []
    x0, x1, y0, y1 = -5.5, 5.5, 1.0, 8.5
    eave = 3.8
    shed, rise = gable_x(x0, x1, y0, y1, eave, 36, 0.5, 0.12, THATCH_GREY, TIMBER, base=0.0)
    parts += shed
    parts.append(box((11.2, 7.7, 0.4), (0, 4.75, 0.2), PLINTH))
    # board and batten
    for x in [x0 + 0.5 + k * 0.9 for k in range(12)]:
        parts.append(box((0.07, 0.07, eave - 0.4), (x, y0 - 0.04, 0.4 + (eave - 0.4) / 2), TIMBER_DARK))
    for y in [y0 + 0.5 + k * 0.9 for k in range(8)]:
        parts.append(box((0.07, 0.07, eave - 0.4), (x0 - 0.04, y, 0.4 + (eave - 0.4) / 2), TIMBER_DARK))
    parts.append(box((11.1, 0.1, 0.12), (0, y0 - 0.06, 1.6), TIMBER_DARK))
    # wide double door and a window
    parts.append(box((2.6, 0.14, 2.8), (-1.0, y0 - 0.1, 1.8), TIMBER_PALE))
    parts.append(box((0.08, 0.16, 2.8), (-1.0, y0 - 0.12, 1.8), TIMBER_DARK))
    parts += win("f", 3.2, 2.0, 1.1, 1.0, y0, frame=TIMBER_PALE)
    parts += win("f", -4.0, 2.0, 0.9, 0.9, y0, frame=TIMBER_PALE)
    parts += win("l", 3.5, 2.2, 1.0, 0.9, x0, frame=TIMBER_PALE)
    parts += win("l", 6.5, 2.2, 1.0, 0.9, x0, frame=TIMBER_PALE)
    parts.append(box((0.9, 0.9, 2.6), (3.6, 7.2, eave + rise - 0.2), BRICK))
    parts.append(box((1.1, 1.1, 0.15), (3.6, 7.2, eave + rise + 1.15), PLINTH))
    # board over the door: a hoop-and-barrel sign
    parts.append(box((2.4, 0.08, 0.5), (-1.0, y0 - 0.2, 3.5), SIGN))
    parts.append(text("COOPER", 0.3, (-1.0, y0 - 0.26, 3.5), GOLD))
    # yard: pyramids of lying barrels, upright ones in a row, loose staves, a hooping stand
    parts.append(box((15.0, 8.0, 0.08), (0, -3.5, 0.04), PAVING))

    def pyramid(cx, cy, rows):
        for r in range(rows):
            for i in range(rows - r):
                parts.extend(barrel(cx + (i - (rows - r - 1) / 2) * 0.82, cy, 0.38 + r * 0.7, lying="y"))

    pyramid(-5.8, -1.2, 4)
    pyramid(-5.8, -2.3, 3)
    pyramid(5.8, -1.2, 4)
    pyramid(5.8, -2.3, 3)
    for i in range(3):
        for j in range(3):
            parts.extend(barrel(-1.6 + i * 0.85, -4.6 - j * 0.85, 0.5, h=1.0))
    for i in range(4):
        parts.extend(barrel(3.0 + i * 0.85, -5.2, 0.5, h=1.0))
    for i in range(3):
        parts.extend(barrel(3.4 + i * 0.85, -5.2, 1.5, h=1.0))
    # a large vat and a stack of staves
    parts.append(cylinder(1.0, 1.4, (2.6, -2.0, 0.7), OAK, vertices=18))
    parts.append(cylinder(1.04, 0.07, (2.6, -2.0, 0.35), HOOP, vertices=18))
    parts.append(cylinder(1.04, 0.07, (2.6, -2.0, 1.1), HOOP, vertices=18))
    for k in range(6):
        parts.append(box((0.9, 0.12, 0.08), (-3.2, -2.0, 0.12 + k * 0.1), TIMBER_PALE, rot=(0, 0, 0)))
    for k in range(7):
        parts.append(box((0.07, 0.07, 1.1), (-0.2 + k * 0.1, -1.3, 0.55), TIMBER_PALE, rot=(0.3, 0, 0)))
    export("barrel_maker", parts)


def sausage_maker():
    """A shop house of two storeys, 9 by 7 m, with a brick smokehouse behind it, 16 m deep."""
    parts = []
    x0, x1, y0, y1 = -4.5, 4.5, -8.0, -1.0
    eave = 6.0
    shop, rise = gable_x(x0, x1, y0, y1, eave, 38, 0.35, 0.14, TILES, PLASTER_PINK)
    parts += shop
    parts.append(box((9.1, 7.1, 0.5), (0, -4.5, 0.25), PLINTH))
    front = y0
    # shop front: window with hanging sausages, door, awning, sign
    parts.append(box((4.6, 0.14, 2.4), (-1.5, front - 0.04, 1.85), FRAME))
    parts.append(box((4.3, 0.12, 2.1), (-1.5, front - 0.08, 1.85), GLASS))
    for x in (-3.0, -1.5, 0.0):
        parts.append(box((0.07, 0.14, 2.1), (x, front - 0.1, 1.85), FRAME))
    parts.append(box((4.3, 0.06, 0.08), (-1.5, front - 0.14, 2.6), HOOP))
    for k in range(15):
        x = -3.5 + k * 0.28
        parts.append(cylinder(0.05, 0.5, (x, front - 0.16, 2.35), SAUSAGE, vertices=6))
    parts.append(box((1.1, 0.14, 2.5), (2.9, front - 0.06, 1.75), DOOR_GREEN))
    parts.append(box((6.4, 1.3, 0.06), (-0.4, front - 0.7, 3.25), AWNING, rot=(-0.38, 0, 0)))
    for k in range(5):
        parts.append(box((0.45, 1.34, 0.065), (-3.0 + k * 1.3 * 0.9, front - 0.7, 3.255), WHITEWASH, rot=(-0.38, 0, 0)))
    parts.append(box((6.0, 0.12, 0.65), (-0.4, front - 0.06, 3.9), WARM_SIGN))
    parts.append(text("SAUSAGES", 0.45, (-0.4, front - 0.13, 3.9), GOLD))
    for x in (-2.8, 0.0, 2.8):
        parts += win("f", x, 5.1, 0.95, 1.2, front)
    for y in (-6.4, -3.2):
        parts += win("l", y, 1.9, 0.95, 1.3, x0)
        parts += win("l", y, 5.1, 0.95, 1.2, x0)
    # smokehouse behind: brick, tall, with a louvred vent cupola, sooty at the top
    sx0, sx1, sy0, sy1 = -2.6, 2.6, -1.0, 4.6
    parts.append(box((sx1 - sx0, sy1 - sy0, 8.5), (0, (sy0 + sy1) / 2, 4.25), BRICK))
    parts.append(box((sx1 - sx0 + 0.15, sy1 - sy0 + 0.15, 0.5), (0, (sy0 + sy1) / 2, 0.25), PLINTH))
    sm, srise = gable_x(sx0, sx1, sy0, sy1, 8.5, 30, 0.3, 0.12, SLATE, SOOTY_BRICK)
    parts += sm[1:]
    parts.append(box((1.4, 1.4, 0.9), (0, 1.8, 8.5 + srise + 0.35), TIMBER_DARK))
    for k in range(3):
        parts.append(box((1.5, 0.05, 0.12), (0, 1.8 - 0.72, 8.5 + srise + 0.1 + k * 0.28), TIMBER_PALE))
    parts.append(box((1.7, 1.7, 0.1), (0, 1.8, 8.5 + srise + 0.85), SLATE))
    parts.append(box((1.6, 1.6, 0.8), (0, 1.8, 8.5 + srise + 1.35), SLATE, rot=(0, 0, 0)))
    parts.append(cylinder(0.9, 1.0, (0, 1.8, 8.5 + srise + 1.9), SLATE, vertices=4, radius2=0.12, rot=(0, 0, math.pi / 4)))
    parts += win("l", 1.8, 4.3, 0.5, 0.5, sx0, frame=TIMBER_DARK)
    parts.append(box((1.0, 0.12, 1.9), (-1.4, sy0 + 0.0, 1.2), DOOR_RED))
    parts.append(box((1.4, 0.12, 2.0), (1.0, sy1 + 0.04, 1.0), TIMBER_DARK))
    # woodpile and a sausage hanging stand
    for k in range(4):
        parts.append(cylinder(0.14, 1.4, (3.9, 1.0 + k * 0.0, 0.16 + k * 0.0), TIMBER_PALE, rot=(math.pi / 2, 0, 0), vertices=8))
    parts.append(box((1.6, 0.8, 0.9), (3.9, 3.6, 0.45), TIMBER_DARK))
    export("sausage_maker", parts)


def potter():
    """A small workshop 6 by 4.5 m with a bottle kiln beside it and pots drying in front, 9 by 9 m."""
    parts = []
    x0, x1, y0, y1 = -4.4, 0.8, -0.5, 3.8
    eave = 2.8
    shop, rise = gable_x(x0, x1, y0, y1, eave, 34, 0.35, 0.1, TILES, PLASTER_CREAM)
    parts += shop
    parts.append(box((5.3, 4.4, 0.3), (-1.8, 1.65, 0.15), PLINTH))
    parts.append(box((1.0, 0.1, 2.0), (-2.6, y0 - 0.04, 1.2), DOOR_GREEN))
    parts += win("f", -0.5, 1.7, 1.2, 1.0, y0)
    parts += win("l", 1.7, 1.8, 0.9, 0.9, x0)
    parts.append(box((6.4, 0.7, 0.1), (-1.3, y0 - 0.5, 2.4), TIMBER_DARK, rot=(-0.3, 0, 0)))
    parts.append(box((2.2, 0.1, 0.45), (-0.9, y0 - 0.1, 2.3), WARM_SIGN))
    parts.append(text("POTTER", 0.3, (-0.9, y0 - 0.16, 2.3), GOLD))
    # bottle kiln: a brick bottle with bands and a flared mouth
    kx, ky = 3.0, 2.0
    parts.append(cylinder(1.7, 2.4, (kx, ky, 1.2), BRICK_PALE, vertices=24, radius2=1.75))
    parts.append(cylinder(1.75, 2.6, (kx, ky, 3.7), SOOTY_BRICK, vertices=24, radius2=1.1))
    parts.append(cylinder(1.1, 1.8, (kx, ky, 5.9), SOOTY_BRICK, vertices=24, radius2=0.8))
    parts.append(cylinder(0.95, 0.35, (kx, ky, 7.0), STONE, vertices=24, radius2=0.9))
    for z in (1.4, 3.0, 4.6):
        parts.append(cylinder(1.8 - (z - 1.4) * 0.24, 0.1, (kx, ky, z), HOOP, vertices=24))
    for a in (-0.9, 0.0, 0.9, 2.2):
        parts.append(box((0.8, 0.6, 1.0), (kx + math.sin(a) * 1.7, ky - math.cos(a) * 1.65, 0.7), BRICK_PALE, rot=(0, 0, a)))
    parts.append(box((0.7, 0.1, 1.0), (kx - 0.0, ky - 1.82, 0.55), SOOT := material("works_soot", srgb("1E1A18"), 0.9)))
    # pots drying on boards, jars and a wheel stand
    parts.append(box((4.0, 0.9, 0.5), (-1.6, -3.3, 0.25), TIMBER_PALE))
    parts.append(box((4.0, 0.9, 0.5), (-1.6, -4.6, 0.25), TIMBER_PALE))
    for row, y in enumerate((-3.3, -4.6)):
        for k in range(6):
            x = -3.2 + k * 0.62
            parts.append(cylinder(0.24, 0.5, (x, y, 0.75), CLAY if (k + row) % 2 else CLAY_DARK, vertices=10, radius2=0.14))
    for k, (x, y) in enumerate(((3.2, -2.6), (3.9, -3.2), (2.6, -3.6), (3.4, -4.2))):
        parts.append(cylinder(0.35, 0.8, (x, y, 0.4), CLAY, vertices=12, radius2=0.28))
        parts.append(cylinder(0.2, 0.16, (x, y, 0.85), CLAY_DARK, vertices=12))
    export("potter", parts)


def fish_dryer():
    """Three timber racks with fish hanging and a small shed, in 9 by 9 m."""
    parts = []
    for rx, ry, length, rot in ((-1.5, -2.5, 7.0, 0), (-1.5, -0.2, 7.0, 0), (-1.5, 2.1, 7.0, 0)):
        h = 2.6
        posts = [rx - length / 2 + k * length / 3 for k in range(4)]
        for p in posts:
            for dy in (-0.45, 0.45):
                parts.append(box((0.12, 0.12, h), (p, ry + dy, h / 2), TIMBER))
        for z in (h - 0.1, h - 1.0, h - 1.9):
            for dy in (-0.45, 0.45):
                parts.append(box((length + 0.2, 0.07, 0.07), (rx, ry + dy, z), TIMBER_DARK))
        for dy in (-0.45, 0.45):
            for z in (h - 0.1, h - 1.0):
                n = int(length / 0.34)
                for k in range(n):
                    x = rx - length / 2 + 0.2 + k * 0.34
                    f = FISH if k % 3 else FISH_DARK
                    parts.append(box((0.2, 0.06, 0.62), (x, ry + dy, z - 0.36), f))
                    parts.append(box((0.14, 0.05, 0.14), (x, ry + dy, z - 0.7), f))
    # small shed on the right
    parts.append(box((2.4, 3.0, 2.2), (3.2, 2.9, 1.1), TIMBER))
    parts.append(box((2.8, 3.4, 0.14), (3.2, 2.9, 2.3), THATCH_GREY, rot=(0, 0.12, 0)))
    parts.append(box((0.8, 0.1, 1.7), (3.2, 1.35, 0.9), TIMBER_DARK))
    parts.append(box((0.1, 0.9, 0.7), (2.0, 2.9, 1.4), GLASS))
    for k in range(7):
        parts.append(box((0.05, 0.05, 2.2), (2.2 + k * 0.4, 1.38, 1.1), TIMBER_DARK))
    # smoking barrel and a box of fish
    parts.extend(barrel(3.4, -0.5, 0.5, h=1.0))
    parts.append(box((0.9, 0.6, 0.35), (3.0, -2.2, 0.18), TIMBER_PALE))
    parts.append(box((0.8, 0.5, 0.08), (3.0, -2.2, 0.38), FISH))
    export("fish_dryer", parts)


def big_bakery():
    """A bakery of two brick storeys, 17 by 12 m, two oven chimneys and a flour store with a hoist, 25 m wide."""
    parts = []
    x0, x1, y0, y1 = -12.5, 4.5, -8.0, 4.0
    eave = 7.0
    main, rise = gable_x(x0, x1, y0, y1, eave, 38, 0.4, 0.16, TILES, BRICK)
    parts += main
    parts.append(box((17.2, 12.2, 0.5), ((x0 + x1) / 2, -2, 0.25), PLINTH))
    parts.append(box((17.2, 12.2, 0.14), ((x0 + x1) / 2, -2, 3.8), BRICK_PALE))
    front = y0
    # shop front: large glazed window with arched fanlights, a sign band, an awning
    parts.append(box((8.4, 0.16, 2.8), (-8.0, front - 0.05, 2.0), FRAME))
    parts.append(box((8.0, 0.12, 2.4), (-8.0, front - 0.09, 2.0), GLASS))
    for k in range(5):
        parts.append(box((0.07, 0.15, 2.4), (-11.0 + k * 1.5, front - 0.12, 2.0), FRAME))
    parts.append(box((8.0, 0.15, 0.07), (-8.0, front - 0.12, 2.9), FRAME))
    for k in range(7):
        parts.append(cylinder(0.14, 0.1, (-11.0 + k * 1.0, front - 0.18, 1.65), STRAW, vertices=10, radius2=0.1))
    parts.append(box((1.3, 0.16, 2.9), (-3.0, front - 0.06, 1.7), DOOR_GREEN))
    parts.append(box((1.7, 0.2, 0.25), (-3.0, front - 0.1, 3.3), STONE))
    parts.append(box((10.0, 1.5, 0.07), (-7.0, front - 0.8, 3.95), AWNING, rot=(-0.4, 0, 0)))
    for k in range(10):
        parts.append(box((0.5, 1.54, 0.075), (-11.2 + k * 1.0, front - 0.8, 3.955), WHITEWASH, rot=(-0.4, 0, 0)))
    parts.append(box((10.0, 0.14, 0.9), (-7.5, front - 0.07, 4.9), WARM_SIGN))
    parts.append(text("BAKERY", 0.72, (-7.5, front - 0.15, 4.9), GOLD))
    for x in (-10.5, -7.0, -3.5, 0.0, 3.0):
        parts += win("f", x, 6.15 if x < -1 else 5.4, 1.1, 1.1 if x < -1 else 1.4, front)
    parts += win("f", 0.6, 1.9, 1.3, 1.6, front)
    parts.append(box((1.2, 0.14, 2.4), (3.3, front - 0.06, 1.5), DOOR_RED))
    for y in (-5.5, -1.5, 2.0):
        parts += win("l", y, 1.9, 1.0, 1.5, x0)
        parts += win("l", y, 5.4, 1.0, 1.4, x0)
    # two oven chimneys on the ridge
    for x in (-6.5, -1.5):
        parts += chimney(x, -2.0 + 1.6, eave + rise - 0.8, eave + rise + 3.2, 1.0, 1.0)
    parts.append(box((1.0, 1.0, 0.3), (-6.5, -0.4, eave + rise + 3.6), PLINTH))
    # flour store to the right: three storeys, taller, gable to the front, with a hoist
    fx0, fx1, fy0, fy1 = 4.5, 12.5, -6.0, 4.0
    feave = 9.5
    store, frise = gable_y(fx0, fx1, fy0, fy1, feave, 40, 0.4, 0.16, SLATE, PLASTER_CREAM)
    parts += store
    parts.append(box((8.2, 10.2, 0.6), (8.5, -1.0, 0.3), PLINTH))
    for z in (1.9, 5.3, 8.4):
        parts += win("f", 7.0, z, 0.9, 1.3, fy0)
        parts += win("f", 10.0, z, 0.9, 1.3, fy0)
    parts.append(box((1.8, 0.15, 2.6), (8.5, fy0 - 0.06, 1.5), DOOR_GREEN)) if False else None
    parts.append(box((1.6, 0.16, 2.3), (8.5, fy0 - 0.06, 1.2), TIMBER_DARK))
    parts.append(box((1.3, 0.18, 1.7), (8.5, fy0 - 0.08, 6.0), TIMBER_DARK))
    parts.append(box((0.1, 0.1, 0.9), (8.5, fy0 - 0.2, 6.0), TIMBER_PALE))
    # hoist beam over the loft door with a rope and sack
    parts.append(box((0.22, 1.9, 0.22), (8.5, fy0 - 0.9, feave + frise - 1.6), TIMBER_DARK))
    parts.append(box((0.18, 0.18, 1.0), (8.5, fy0 - 0.15, feave + frise - 2.2), TIMBER_DARK, rot=(0.0, 0, 0)))
    parts.append(box((0.04, 0.04, 3.0), (8.5, fy0 - 1.7, feave + frise - 3.1), HOOP))
    parts.append(box((0.5, 0.35, 0.7), (8.5, fy0 - 1.7, feave + frise - 4.8), SUGAR_WHITE))
    parts += win("l", 0.0, 6.0, 0.9, 1.2, fx1 + 0.0 - 8.0 + 0.0) if False else []
    # sacks by the loading door
    for k in range(4):
        parts.append(box((0.5, 0.35, 0.8), (6.2 + k * 0.5, fy0 - 0.7, 0.4), SUGAR_WHITE))
    export("big_bakery", parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    church()
    sugar_refinery()
    barrel_maker()
    sausage_maker()
    potter()
    fish_dryer()
    big_bakery()


if __name__ == "__main__":
    main()
