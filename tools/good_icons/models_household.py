"""Textiles, paper and household goods as small models on the layout."""

import itertools
import math
import random

import bmesh
import bpy
from lib import (
    bevel,
    blend,
    box,
    bsdf,
    bump,
    coords,
    cylinder,
    give,
    lathe,
    lin,
    material,
    mesh_object,
    node,
    ramp,
    smooth,
    sphere,
    stage,
    tube,
    wire,
)
from mathutils import Matrix, Vector
from models import axis, flat_shape, group, maprange, math_node, mixc, torus


def wood(name, base, dark, light, scale=(10, 10, 1.2), rough=0.55, coat=0.0):
    """Wood whose grain runs along the axis scaled least."""
    m = material(name, base, rough=rough, spec=0.35, coat=coat)
    noise = node(m, "ShaderNodeTexNoise", Scale=2.0, Detail=6.0, Roughness=0.62, Distortion=0.5)
    wire(m, coords(m, scale=scale), noise.inputs["Vector"])
    col = ramp(m, noise.outputs["Fac"], [(0.3, dark), (0.5, base), (0.72, light)])
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, noise.outputs["Fac"], strength=0.08, distance=0.01)
    return m


def assign(obj, mats, pick):
    """Gives each face the material `pick(face)` chooses by its index in `mats`."""
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    for p in obj.data.polygons:
        p.material_index = pick(p)
    return obj


def curved_slab(name, width, height, thick, bend, loc=(0, 0, 0), steps=16):
    """A board along X bent back in Y by `bend` at its ends."""
    bm = bmesh.new()
    rings = []
    for i in range(steps + 1):
        x = -width / 2 + width * i / steps
        y = bend * (2 * x / width) ** 2
        rings.append(
            [
                bm.verts.new((x, y + dy, dz))
                for dy, dz in (
                    (-thick / 2, -height / 2),
                    (thick / 2, -height / 2),
                    (thick / 2, height / 2),
                    (-thick / 2, height / 2),
                )
            ]
        )
    for a, b in itertools.pairwise(rings):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    obj.location = loc
    return obj


def brass(name="brass"):
    return material(name, (206, 164, 76), rough=0.28, spec=0.6, metal=0.85)


# ---------------------------------------------------------------- barrels


def barrels():
    stage(azimuth=-26, elevation=22)
    h, r0, r1, n = 1.3, 0.44, 0.53, 18

    def radius(z):
        return r0 + (r1 - r0) * math.sin(math.pi * z / h)

    prof = [(0.0, 0.0), (r0 - 0.02, 0.0)]
    prof += [(radius(h * i / 14), h * i / 14) for i in range(15)]
    prof += [(r0 - 0.04, h), (r0 - 0.045, h - 0.05), (0.0, h - 0.05)]
    body = smooth(lathe("barrel", prof, steps=96))
    side = wood("staves", (168, 112, 60), (116, 72, 36), (204, 152, 92), scale=(9, 9, 1.0))
    grad = node(side, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(side, coords(side), grad.inputs["Vector"])
    turn = math_node(side, "MULTIPLY", grad.outputs["Fac"], float(n))
    seam = maprange(
        side,
        math_node(
            side, "ABSOLUTE", math_node(side, "SUBTRACT", math_node(side, "FRACT", turn), 0.5)
        ),
        0.43,
        0.5,
    )
    shade = node(side, "ShaderNodeTexWhiteNoise", _noise_dimensions="1D")
    wire(side, math_node(side, "FLOOR", turn), shade.inputs["W"])
    grain = bsdf(side).inputs["Base Color"].links[0].from_socket
    tone = mixc(
        side, math_node(side, "MULTIPLY", shade.outputs["Value"], 0.35), grain, (122, 78, 40)
    )
    col = mixc(side, seam, tone, (70, 44, 24))
    wire(side, col, bsdf(side).inputs["Base Color"])
    bump(side, math_node(side, "MULTIPLY", seam, -1.0), strength=0.4, distance=0.01)
    lid = wood("lid", (176, 120, 66), (126, 80, 40), (210, 160, 98), scale=(1.2, 9, 9))
    seam2 = maprange(
        lid,
        math_node(
            lid,
            "ABSOLUTE",
            math_node(
                lid,
                "SUBTRACT",
                math_node(lid, "FRACT", math_node(lid, "MULTIPLY", axis(lid, "Y"), 3.6)),
                0.5,
            ),
        ),
        0.44,
        0.5,
    )
    lcol = mixc(lid, seam2, bsdf(lid).inputs["Base Color"].links[0].from_socket, (80, 50, 26))
    wire(lid, lcol, bsdf(lid).inputs["Base Color"])
    assign(body, [side, lid], lambda p: 1 if p.normal.z > 0.9 and p.center.z > h - 0.2 else 0)
    iron = material("iron", (62, 58, 56), rough=0.45, spec=0.5, metal=0.6)
    objs = [body]
    for z in (0.1, 0.36, h - 0.36, h - 0.1):
        objs.append(
            give(torus("hoop", (0, 0, z), radius(z) + 0.004, 0.024, scale=(1, 1, 1.7)), iron)
        )
    return objs


# ---------------------------------------------------------------- wax


def wax():
    stage(azimuth=-24, elevation=20)
    b = brass()
    dish = lathe(
        "dish",
        [
            (0.0, 0.0),
            (0.36, 0.0),
            (0.45, 0.03),
            (0.5, 0.09),
            (0.5, 0.115),
            (0.47, 0.11),
            (0.42, 0.07),
            (0.2, 0.05),
            (0.13, 0.06),
            (0.12, 0.1),
            (0.125, 0.2),
            (0.15, 0.23),
            (0.15, 0.26),
            (0.0, 0.26),
        ],
        steps=72,
    )
    objs = [give(smooth(dish, subdiv=1), b)]
    objs.append(give(torus("handle", (0.55, 0, 0.1), 0.1, 0.024, rotation=(math.pi / 2, 0, 0)), b))
    w = material("candle", (240, 228, 196), rough=0.45, spec=0.3, sss=0.5)
    candle = lathe(
        "candle",
        [
            (0.0, 0.22),
            (0.17, 0.22),
            (0.17, 1.08),
            (0.155, 1.11),
            (0.11, 1.1),
            (0.04, 1.085),
            (0.0, 1.085),
        ],
        steps=64,
    )
    objs.append(give(smooth(candle, subdiv=1), w))
    for a, low in ((-2.1, 0.86), (-1.5, 0.95), (-2.6, 0.98)):
        x, y = math.cos(a) * 0.17, math.sin(a) * 0.17
        objs.append(
            tube(
                "drip",
                [(x, y, 1.1), (x * 1.08, y * 1.08, 1.04), (x * 1.06, y * 1.06, low)],
                0.028,
                w,
                taper=(1.0, 1.3),
            )
        )
    objs.append(
        tube(
            "wick",
            [(0, 0, 1.08), (0.0, 0.0, 1.13), (0.01, 0, 1.17)],
            0.008,
            material("wick", (34, 28, 24), rough=0.8),
        )
    )
    flame = lathe(
        "flame",
        [(0.0, 1.13), (0.04, 1.16), (0.055, 1.21), (0.045, 1.28), (0.02, 1.34), (0.0, 1.38)],
        steps=32,
    )
    fm = material("flame", (255, 220, 120))
    em = node(fm, "ShaderNodeEmission", Strength=5.0)
    wire(
        fm,
        ramp(
            fm,
            maprange(fm, axis(fm, "Z"), 1.13, 1.38),
            [(0.0, (255, 160, 60)), (0.35, (255, 236, 170)), (1.0, (255, 150, 40))],
        ),
        em.inputs["Color"],
    )
    wire(fm, em.outputs[0], fm.node_tree.nodes["Material Output"].inputs["Surface"])
    objs.append(give(smooth(flame, subdiv=1), fm))
    return objs


# ---------------------------------------------------------------- paper


def sheet_material(name):
    m = material(name, (248, 246, 240), rough=0.75, sheen=0.2)
    geo = node(m, "ShaderNodeNewGeometry")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, geo.outputs["Normal"], sep.inputs[0])
    edge = math_node(m, "LESS_THAN", math_node(m, "ABSOLUTE", sep.outputs["Z"]), 0.5)
    lines = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=60.0,
        Distortion=1.0,
        Detail=1.0,
    )
    wire(m, coords(m), lines.inputs["Vector"])
    leaves = ramp(
        m,
        lines.outputs["Fac"],
        [(0.0, (214, 210, 200)), (0.5, (246, 244, 238)), (1.0, (236, 232, 224))],
    )
    col = mixc(m, edge, (248, 246, 240), leaves)
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def paper():
    stage(azimuth=-30, elevation=30)
    objs = []
    stack = box("ream", (1.2, 0.86, 0.4), (0, 0, 0.2))
    bevel(stack, 0.008, 1)
    objs.append(give(stack, sheet_material("leaves")))
    kraft = material("kraft", (178, 134, 84), rough=0.8, sheen=0.2)
    fib = node(kraft, "ShaderNodeTexNoise", Scale=30.0, Detail=4.0)
    wire(kraft, coords(kraft), fib.inputs["Vector"])
    wire(
        kraft,
        ramp(kraft, fib.outputs["Fac"], [(0.3, (162, 118, 70)), (0.7, (192, 150, 98))]),
        bsdf(kraft).inputs["Base Color"],
    )
    band = box("band", (0.42, 0.875, 0.412), (0.12, 0, 0.206))
    bevel(band, 0.006, 1)
    objs.append(give(band, kraft))
    white = material("sheet", (250, 249, 245), rough=0.7, sheen=0.25)
    for k, (dx, dy, turn) in enumerate(
        ((-0.02, 0.01, 0.05), (0.03, -0.02, -0.07), (-0.05, 0.03, 0.13))
    ):
        bm = bmesh.new()
        w, d = 1.12, 0.8
        grid = []
        for i in range(17):
            row = []
            for j in range(13):
                x, y = -w / 2 + w * i / 16, -d / 2 + d * j / 12
                curl = (
                    max(0.0, (-x - 0.2) / (w / 2 - 0.2)) * max(0.0, (-y - 0.05) / (d / 2 - 0.05))
                    if k == 2
                    else 0.0
                )
                row.append(bm.verts.new((x, y, 0.16 * curl**2)))
            grid.append(row)
        for i in range(16):
            for j in range(12):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        o = mesh_object(f"sheet{k}", bm)
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.005
        smooth(o)
        o.location = (dx, dy, 0.414 + k * 0.007)
        o.rotation_euler = (0, 0, turn)
        objs.append(give(o, white))
    return objs


# ---------------------------------------------------------------- furniture


def chair():
    """A spindle-back oak chair."""
    along = wood(
        "oak_x", (164, 106, 56), (112, 66, 32), (200, 146, 86), scale=(1.2, 10, 10), coat=0.25
    )
    up = wood(
        "oak_z", (164, 106, 56), (112, 66, 32), (200, 146, 86), scale=(10, 10, 1.2), coat=0.25
    )
    objs = []
    seat = box("seat", (0.74, 0.68, 0.07), (0, 0, 0.8))
    bevel(seat, 0.025, 3)
    objs.append(give(seat, along))
    leg = [
        (0.0, 0.0),
        (0.042, 0.0),
        (0.046, 0.06),
        (0.038, 0.2),
        (0.054, 0.3),
        (0.058, 0.34),
        (0.044, 0.4),
        (0.042, 0.62),
        (0.052, 0.7),
        (0.052, 0.77),
        (0.0, 0.77),
    ]
    for x in (-0.31, 0.31):
        objs.append(give(smooth(lathe("leg", leg, steps=32, loc=(x, -0.28, 0))), up))
    tilt = math.atan2(0.1, 1.7)
    for x in (-0.31, 0.31):
        post = cylinder("post", 0.046, 1.72, (x, 0.3, 0.86), rotation=(-tilt, 0, 0), segments=32)
        objs.append(give(post, up))
        objs.append(give(sphere("finial", (x, 0.3 + 0.05, 1.73), 0.045, scale=(1, 1, 1.2)), up))
    for z, h in ((1.5, 0.17), (1.12, 0.08)):
        y = 0.3 + (z - 0.86) / 1.72 * 0.1 + 0.02
        rail = curved_slab("rail", 0.62, h, 0.045, 0.06, (0, y - 0.04, z))
        bevel(rail, 0.012, 2)
        objs.append(give(rail, along))
    for x in (-0.15, 0.0, 0.15):
        y = 0.33 + 0.06 * (2 * x / 0.62) ** 2 - 0.04
        objs.append(
            give(cylinder("spindle", 0.022, 0.32, (x, y, 1.3), segments=20, radius2=0.018), up)
        )
    for x in (-0.31, 0.31):
        objs.append(
            give(
                cylinder(
                    "stretcher",
                    0.02,
                    0.58,
                    (x, 0.01, 0.24),
                    rotation=(math.pi / 2, 0, 0),
                    segments=20,
                ),
                along,
            )
        )
    objs.append(
        give(
            cylinder(
                "front", 0.02, 0.62, (0, -0.28, 0.3), rotation=(0, math.pi / 2, 0), segments=20
            ),
            along,
        )
    )
    return objs


def furniture():
    stage(azimuth=-30, elevation=20)
    return chair()


# ---------------------------------------------------------------- fibre


def spool(dark=(176, 160, 128), mid=(244, 236, 214), light=(228, 216, 186)):
    """A beech spool wound with thread, its loose end trailing on the ground."""
    beech = wood(
        "beech",
        (204, 160, 108),
        (176, 130, 82),
        (222, 182, 130),
        scale=(1.0, 14, 14),
        rough=0.5,
        coat=0.2,
    )
    spool = lathe(
        "spool",
        [
            (0.0, 0.0),
            (0.42, 0.0),
            (0.45, 0.025),
            (0.45, 0.085),
            (0.42, 0.11),
            (0.3, 0.12),
            (0.26, 0.14),
            (0.26, 0.96),
            (0.3, 0.98),
            (0.42, 0.99),
            (0.45, 1.015),
            (0.45, 1.075),
            (0.42, 1.1),
            (0.12, 1.1),
            (0.1, 1.08),
            (0.1, 1.02),
            (0.0, 1.02),
        ],
        steps=72,
    )
    objs = [give(smooth(spool, subdiv=1), beech)]
    thread = material("thread", mid, rough=0.6, sheen=0.6)
    bands = node(
        thread,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=38.0,
        Distortion=0.6,
        Detail=0.0,
    )
    wire(thread, coords(thread, rotation=(0.04, 0, 0)), bands.inputs["Vector"])
    wire(
        thread,
        ramp(
            thread,
            bands.outputs["Fac"],
            [(0.0, dark), (0.45, mid), (1.0, light)],
        ),
        bsdf(thread).inputs["Base Color"],
    )
    bump(thread, bands.outputs["Fac"], strength=0.8, distance=0.01)
    wound = lathe(
        "wound",
        [
            (0.0, 0.12),
            (0.37, 0.12),
            (0.385, 0.16),
            (0.375, 0.55),
            (0.385, 0.94),
            (0.37, 0.98),
            (0.0, 0.98),
        ],
        steps=72,
    )
    objs.append(give(smooth(wound, subdiv=1), thread))
    a = math.radians(-105)
    x, y = math.cos(a) * 0.385, math.sin(a) * 0.385
    objs.append(
        tube(
            "end",
            [
                (x, y, 0.5),
                (x - 0.05, y - 0.12, 0.3),
                (x - 0.12, y - 0.24, 0.02),
                (x + 0.1, y - 0.38, 0.012),
                (x + 0.38, y - 0.3, 0.012),
            ],
            0.018,
            thread,
        )
    )
    return objs


def fibre():
    stage(azimuth=-26, elevation=22)
    return spool()


# ---------------------------------------------------------------- general common goods


GARMENTS = {
    "shirt": [
        (0.0, 0.0),
        (0.08, 0.02),
        (0.22, -0.03),
        (0.27, -0.1),
        (0.28, -0.8),
        (0.2, -0.86),
        (0.0, -0.83),
    ],
    "sweater": [
        (0.0, 0.0),
        (0.08, 0.02),
        (0.22, -0.03),
        (0.28, -0.1),
        (0.29, -0.66),
        (0.0, -0.68),
    ],
    "dress": [
        (0.0, 0.0),
        (0.1, 0.01),
        (0.2, -0.04),
        (0.19, -0.35),
        (0.17, -0.45),
        (0.32, -1.05),
        (0.2, -1.1),
        (0.0, -1.08),
    ],
    "jacket": [
        (0.0, 0.0),
        (0.1, 0.02),
        (0.27, -0.02),
        (0.3, -0.08),
        (0.29, -0.72),
        (0.2, -0.77),
        (0.0, -0.74),
    ],
    "trousers": [
        (0.0, -0.04),
        (0.22, -0.04),
        (0.25, -0.3),
        (0.25, -1.12),
        (0.04, -1.12),
        (0.0, -0.52),
    ],
}


def cloth(name, colour):
    m = material(name, colour, rough=0.75, sheen=0.6)
    n = node(m, "ShaderNodeTexNoise", Scale=120.0, Detail=2.0)
    wire(m, coords(m), n.inputs["Vector"])
    bump(m, n.outputs["Fac"], strength=0.08, distance=0.004)
    return m


def garment(name, kind, colour):
    """A garment hanging from its wooden hanger, drawn in XY with its top at the origin and its
    front towards +Z: a soft slab with folds falling from the shoulders, sleeves down its sides."""
    m = cloth(name, colour)
    outline = mirrored(GARMENTS[kind])
    body = outline_slab(name, outline, 0.09, voxel=0.012, iters=6)
    low = min(y for _, y in outline)
    for v in body.data.vertices:
        x, y = v.co.x, v.co.y
        fall = max(0.0, min(1.0, y / low))
        v.co.z += 0.035 * fall * math.sin(17 * x + 3 * len(name)) - 0.25 * x * x
    objs = [give(body, m)]
    if kind in ("shirt", "sweater", "jacket"):
        cuff_y = {"shirt": -0.7, "sweater": -0.6, "jacket": -0.66}[kind]
        for side in (-1, 1):
            objs.append(
                tube(
                    f"{name} sleeve",
                    [
                        (side * 0.23, -0.07, 0.08),
                        (side * 0.27, -0.3, 0.09),
                        (side * 0.28, cuff_y, 0.08),
                    ],
                    0.055,
                    m,
                    taper=(1.1, 0.85),
                )
            )
    if kind == "shirt":
        collar = cloth(f"{name} collar", tuple(min(255, c + 18) for c in colour))
        for side in (-1, 1):
            tip = flat_shape("point", [(0.0, 0.0), (0.12, 0.02), (0.05, -0.12)], thickness=0.02)
            tip.rotation_euler = (-math.pi / 2 + 0.2, 0, 0)
            tip.scale = (side, 1, 1)
            tip.location = (side * 0.01, -0.01, 0.12)
            objs.append(give(tip, collar))
        button = material(f"{name} button", (246, 240, 236), rough=0.3, spec=0.5)
        for k in range(5):
            objs.append(
                give(
                    cylinder("button", 0.016, 0.01, (0.0, -0.18 - k * 0.13, 0.1), segments=16),
                    button,
                )
            )
    if kind == "jacket":
        linen = material(f"{name} shirt front", (244, 240, 232), rough=0.6, sheen=0.4)
        front = flat_shape("front", [(-0.08, -0.02), (0.08, -0.02), (0.0, -0.34)], thickness=0.02)
        front.rotation_euler = (-math.pi / 2, 0, 0)
        front.location = (0.0, 0.0, 0.1)
        objs.append(give(front, linen))
        tie = flat_shape(
            "tie",
            [(-0.02, -0.04), (0.02, -0.04), (0.03, -0.26), (0.0, -0.3), (-0.03, -0.26)],
            thickness=0.012,
        )
        tie.rotation_euler = (-math.pi / 2, 0, 0)
        tie.location = (0.0, 0.0, 0.112)
        objs.append(give(tie, material(f"{name} tie", (150, 32, 44), rough=0.4, sheen=0.5)))
        lapel = cloth(f"{name} lapel", tuple(max(0, c - 12) for c in colour))
        for side in (-1, 1):
            flap = flat_shape(
                "lapel",
                [(side * 0.08, -0.02), (side * 0.15, -0.04), (side * 0.04, -0.36), (0.0, -0.34)],
                thickness=0.02,
            )
            flap.rotation_euler = (-math.pi / 2, 0, 0)
            flap.location = (0.0, 0.0, 0.118)
            objs.append(give(flap, lapel))
        horn = material(f"{name} button", (40, 32, 28), rough=0.3, spec=0.5)
        for k in range(2):
            objs.append(
                give(
                    cylinder("button", 0.02, 0.01, (0.0, -0.42 - k * 0.12, 0.1), segments=16),
                    horn,
                )
            )
    beech = wood(
        "hanger", (196, 146, 92), (160, 112, 64), (220, 174, 118), scale=(1.0, 10, 10), coat=0.4
    )
    if kind != "trousers":
        arm = [
            (x, -0.05 + 0.2 * (0.25 - abs(x)) * 0.4, -0.01) for x in (-0.25, -0.12, 0.0, 0.12, 0.25)
        ]
        objs.append(tube(f"{name} hanger", arm, 0.022, beech))
    else:
        objs.append(give(box(f"{name} bar", (0.5, 0.04, 0.04), (0.0, -0.02, 0.02)), beech))
    hook = material("hook", (196, 156, 76), rough=0.25, spec=0.6, metal=1.0)
    objs.append(
        tube(
            f"{name} hook",
            [(0.0, -0.02, 0.0), (0.0, 0.08, 0.0), (0.0, 0.13, 0.04), (0.0, 0.13, 0.08)],
            0.012,
            hook,
        )
    )
    return objs


def wardrobe(open_angle=2.2):
    """An old walnut wardrobe, its two panelled doors swung open on clothes hanging from a brass
    rail: a pink shirt, a sweater, a dark suit and pink trousers."""
    along = wood(
        "walnut x", (122, 78, 46), (88, 54, 30), (150, 102, 62), scale=(1.2, 10, 10), coat=0.4
    )
    up = wood(
        "walnut z", (122, 78, 46), (88, 54, 30), (150, 102, 62), scale=(10, 10, 1.2), coat=0.4
    )
    inside = wood("walnut inside", (92, 58, 34), (66, 40, 22), (112, 74, 44), scale=(10, 10, 1.2))
    w, d, h, base = 1.3, 0.56, 1.72, 0.14
    objs = []
    for name, size, loc, mat in (
        ("back", (w, 0.04, h), (0, d / 2 - 0.02, base + h / 2), inside),
        ("left side", (0.05, d, h), (-w / 2 + 0.025, 0, base + h / 2), up),
        ("right side", (0.05, d, h), (w / 2 - 0.025, 0, base + h / 2), up),
        ("floor", (w, d, 0.04), (0, 0, base + 0.02), inside),
        ("top", (w, d, 0.05), (0, 0, base + h - 0.025), along),
        ("plinth", (w + 0.08, d + 0.06, base), (0, 0, base / 2), along),
        ("cornice", (w + 0.14, d + 0.1, 0.07), (0, 0, base + h + 0.035), along),
        ("crown", (w + 0.06, d + 0.04, 0.06), (0, 0, base + h + 0.1), along),
    ):
        part = box(name, size, loc)
        bevel(part, 0.012, 2)
        objs.append(give(part, mat))
    brass = material("brass", (196, 156, 76), rough=0.25, spec=0.6, metal=1.0)
    rail = cylinder(
        "rail", 0.018, w - 0.1, (0, 0.04, base + h - 0.16), rotation=(0, math.pi / 2, 0)
    )
    objs.append(give(rail, brass))
    door_w = w / 2 - 0.02
    for side in (-1, 1):
        leaf = []
        door = box("door", (door_w, 0.035, h - 0.06), (-side * door_w / 2, 0, 0))
        bevel(door, 0.01, 2)
        leaf.append(give(door, up))
        for z0, ph in ((0.28, 0.62), (-0.42, 0.62)):
            panel = box("panel", (door_w - 0.16, 0.02, ph), (-side * door_w / 2, -0.025, z0))
            bevel(panel, 0.015, 2)
            leaf.append(give(panel, along))
        leaf.append(give(sphere("knob", (-side * (door_w - 0.06), -0.05, 0.0), 0.028), brass))
        group(
            leaf,
            rotation=(0, 0, side * open_angle),
            location=(side * (w / 2 - 0.01), -d / 2 - 0.02, base + h / 2),
        )
        objs.append(leaf[0].parent)
    hung = (
        ("shirt", (236, 150, 190), -0.36),
        ("sweater", (198, 60, 110), -0.12),
        ("jacket", (62, 64, 80), 0.12),
        ("trousers", (240, 186, 204), 0.36),
    )
    for k, (kind, colour, x) in enumerate(hung):
        piece = garment(f"{kind}{k}", kind, colour)
        group(piece, rotation=(math.pi / 2, 0, 0), location=(x, -0.02 - k * 0.02, base + h - 0.29))
        piece[0].parent.scale = (0.8, 0.8, 0.8)
        objs.append(piece[0].parent)
    return objs


def common_goods():
    """Common goods: an open wardrobe of clothes with brown boots, a chair and a cast-iron
    cauldron before it, what every home needs and the general car for them carries."""
    from models_minerals import cauldron, shiny_world

    stage(azimuth=-24, elevation=20)
    shiny_world()
    closet = group(wardrobe(), location=(0.0, 0.4, 0.0))
    pot = group(cauldron(), location=(-0.72, -0.56, 0.0))
    pot[0].parent.scale = (0.7, 0.7, 0.7)
    seat = group(chair(), rotation=(0, 0, 0.3), location=(0.78, -0.4, 0.0))
    seat[0].parent.scale = (0.68, 0.68, 0.68)
    shoes = []
    for x, y, turn in ((-0.1, -0.3, 0.45), (0.06, -0.44, 0.6)):
        one = group(shoe(), rotation=(0, 0, turn), location=(x, y, 0.055))
        one[0].parent.scale = (0.44, 0.44, 0.44)
        shoes.extend(one)
    return [*closet, *pot, *seat, *shoes]


def outline_slab(name, points, thickness, voxel=0.012, iters=6):
    """A soft flat piece lying on the ground, from its outline in XY."""
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, 0.0)) for x, y in points]
    bm.faces.new(verts)
    obj = mesh_object(name, bm)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    return blend([obj], name, voxel=voxel, smooth_iters=iters, factor=0.6)


def mirrored(half):
    """A closed outline from its right half (x >= 0), listed from top to bottom."""
    return half + [(-x, y) for x, y in reversed(half) if x > 1e-6]


def edge_distance(obj, points):
    """Stores each vertex's distance to the outline in a colour attribute 'edge'."""
    segs = list(zip(points, points[1:] + points[:1], strict=False))
    attr = obj.data.color_attributes.new("edge", "FLOAT_COLOR", "POINT")
    for v in obj.data.vertices:
        px, py = v.co.x, v.co.y
        best = 9.0
        for (ax, ay), (bx, by) in segs:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-12)))
            best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
        attr.data[v.index].color = (best, best, best, 1.0)
    return obj


def edge_input(m):
    a = node(m, "ShaderNodeVertexColor", _layer_name="edge")
    return a.outputs["Color"]


# ---------------------------------------------------------------- newspapers


def newspapers():
    stage(azimuth=-22, elevation=50)
    w, d = 1.0, 1.36
    ink = (54, 52, 50)
    page = material("newsprint", (232, 228, 214), rough=0.85, sheen=0.15)
    x, y = axis(page, "X"), axis(page, "Y")

    def inside(lo, hi, v):
        return math_node(
            page,
            "MULTIPLY",
            math_node(page, "GREATER_THAN", v, lo),
            math_node(page, "LESS_THAN", v, hi),
        )

    page.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]
    base = (232, 228, 214)
    mast = math_node(page, "MULTIPLY", inside(0.46, 0.6, y), inside(-0.42, 0.42, x))
    blocks = math_node(
        page, "LESS_THAN", math_node(page, "FRACT", math_node(page, "MULTIPLY", x, 11.0)), 0.72
    )
    mast = math_node(page, "MULTIPLY", mast, blocks)
    rule = math_node(
        page,
        "MULTIPLY",
        math_node(page, "ADD", inside(0.425, 0.44, y), inside(0.61, 0.625, y)),
        inside(-0.45, 0.45, x),
    )
    head = math_node(
        page,
        "MULTIPLY",
        math_node(page, "MULTIPLY", inside(0.33, 0.4, y), inside(-0.45, 0.3, x)),
        math_node(
            page, "LESS_THAN", math_node(page, "FRACT", math_node(page, "MULTIPLY", x, 16.0)), 0.8
        ),
    )
    pic = math_node(page, "MULTIPLY", inside(-0.1, 0.28, y), inside(-0.45, 0.02, x))
    cols = math_node(
        page,
        "LESS_THAN",
        math_node(
            page, "FRACT", math_node(page, "MULTIPLY", math_node(page, "ADD", x, 0.45), 1 / 0.3)
        ),
        0.9,
    )
    lines = math_node(
        page, "LESS_THAN", math_node(page, "FRACT", math_node(page, "MULTIPLY", y, 34.0)), 0.5
    )
    body = math_node(
        page,
        "MULTIPLY",
        math_node(page, "MULTIPLY", inside(-0.6, 0.3, y), inside(-0.45, 0.45, x)),
        math_node(page, "MULTIPLY", cols, lines),
    )
    body = math_node(
        page,
        "MULTIPLY",
        body,
        math_node(page, "SUBTRACT", 1.0, inside(-0.13, 0.31, y) if False else pic),
    )
    noise = node(page, "ShaderNodeTexNoise", Scale=9.0, Detail=3.0)
    wire(page, coords(page), noise.inputs["Vector"])
    photo = ramp(
        page,
        noise.outputs["Fac"],
        [(0.3, (96, 94, 90)), (0.5, (150, 146, 138)), (0.7, (190, 186, 176))],
    )
    c = mixc(page, math_node(page, "MULTIPLY", body, 0.55), base, ink)
    c = mixc(page, head, c, ink)
    c = mixc(page, rule, c, ink)
    c = mixc(page, mast, c, (30, 28, 28))
    c = mixc(page, pic, c, photo)
    wire(page, c, bsdf(page).inputs["Base Color"])
    edge = material("edges", (214, 208, 192), rough=0.85)
    objs = []
    for k in range(4):
        bm = bmesh.new()
        grid = []
        for i in range(13):
            row = []
            for j in range(9):
                px, py = -w / 2 + w * i / 12, -d / 2 + d * j / 8
                bow = 0.05 * ((px + w / 2) / w) ** 2 + 0.02 * math.sin(py * 2.0)
                row.append(bm.verts.new((px + k * 0.006, py - k * 0.004, bow + k * 0.008)))
            grid.append(row)
        for i in range(12):
            for j in range(8):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        o = mesh_object(f"leaf{k}", bm)
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
        smooth(o)
        objs.append(give(o, page if k == 3 else edge))
    fold = cylinder(
        "fold", 0.016, d, (-w / 2 + 0.005, 0, 0.014), rotation=(math.pi / 2, 0, 0), segments=24
    )
    objs.append(give(fold, edge))
    return group(objs, rotation=(0, 0, math.radians(-8)), location=(0, 0, 0.01))


# ---------------------------------------------------------------- shoes


def slab_from_loop(name, pts, z0, z1, grow=0.0):
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    bm = bmesh.new()
    vs = []
    for p in pts[::3]:
        d = Vector((p.x - cx, p.y - cy, 0))
        q = Vector((p.x, p.y, 0)) + d.normalized() * grow
        vs.append(bm.verts.new((q.x, q.y, z0)))
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0:
        f.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [v for v in res["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def shoe():
    """A brown calf-leather lace-up shoe: a round toe, laces over the instep, a dark sole and
    heel."""
    leather = material("calf", (118, 64, 34), rough=0.3, spec=0.5, coat=0.7)
    grain = node(leather, "ShaderNodeTexNoise", Scale=4.0, Detail=3.0)
    wire(leather, coords(leather), grain.inputs["Vector"])
    wire(
        leather,
        ramp(
            leather,
            grain.outputs["Fac"],
            [(0.3, (92, 48, 24)), (0.55, (120, 66, 34)), (0.75, (146, 86, 46))],
        ),
        bsdf(leather).inputs["Base Color"],
    )
    parts = [
        sphere("foot", (0.0, 0, 0.12), 1.0, scale=(0.5, 0.19, 0.16)),
        sphere("toe", (-0.3, 0, 0.1), 0.17, scale=(1.25, 1.12, 0.7)),
        sphere("heel", (0.33, 0, 0.15), 0.16, scale=(0.95, 0.95, 1.1)),
        sphere("instep", (0.02, 0, 0.18), 0.2, scale=(1.35, 0.92, 0.78)),
    ]
    upper = blend(parts, "upper", voxel=0.008, smooth_iters=30, factor=0.8)
    upper.data.transform(upper.matrix_world)
    upper.matrix_world = Matrix.Identity(4)
    bm = bmesh.new()
    bm.from_mesh(upper.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, 0.05),
        plane_no=(0, 0, 1),
        clear_inner=True,
    )
    for v in bm.verts:
        if v.co.x > 0.06:
            v.co.z = min(v.co.z, 0.27 + 0.12 * (v.co.x - 0.06))
    bm.to_mesh(upper.data)
    bm.free()
    give(upper, leather)
    objs = [upper]
    bm = bmesh.new()
    bm.from_mesh(upper.data)
    bm.verts.ensure_lookup_table()
    edges = [e for e in bm.edges if e.is_boundary and e.verts[0].co.z < 0.06]
    nxt = {}
    for e in edges:
        a, b = e.verts[0].index, e.verts[1].index
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    start = edges[0].verts[0].index
    loop, prev, cur = [start], None, start
    while True:
        options = [v for v in nxt[cur] if v != prev]
        if not options or options[0] == start:
            break
        prev, cur = cur, options[0]
        loop.append(cur)
    pts = [bm.verts[i].co.copy() for i in loop]
    bm.free()
    sole_m = material("sole", (44, 30, 22), rough=0.5, spec=0.4)
    sole = slab_from_loop("sole", pts, 0.0, 0.055, grow=0.02)
    bevel(sole, 0.01, 2)
    objs.append(give(sole, sole_m))
    heel = box("heel block", (0.2, 0.3, 0.05), (0.34, 0, -0.025))
    bevel(heel, 0.012, 2)
    objs.append(give(heel, sole_m))
    lining = material("lining", (52, 32, 20), rough=0.8)
    opening = cylinder("opening", 0.15, 0.01, (0.27, 0, 0.3), rotation=(0, -0.12, 0), segments=48)
    opening.scale = (1.15, 0.72, 1)
    objs.append(give(opening, lining))
    lace = material("lace", (214, 184, 132), rough=0.7)
    metal = material("eyelet", (196, 172, 116), rough=0.3, metal=0.9)

    def surface(x, y):
        hit, loc, normal, *_ = upper.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)))
        return (loc + normal * 0.006) if hit else None

    rows = [(-0.12, 0.07), (-0.04, 0.075), (0.04, 0.08)]
    holes = [(surface(x, -w), surface(x, w)) for x, w in rows]
    for left, right in holes:
        for p_ in (left, right):
            if p_ is not None:
                objs.append(give(sphere("eyelet", p_[:], 0.016), metal))
    for (l0, r0), (l1, r1) in itertools.pairwise(holes):
        if None not in (l0, r1):
            objs.append(tube("lace", [l0[:], r1[:]], 0.009, lace))
        if None not in (r0, l1):
            objs.append(tube("lace", [r0[:], l1[:]], 0.009, lace))
    top_l, top_r = holes[-1]
    if None not in (top_l, top_r):
        mid = (top_l + top_r) / 2 + Vector((0.02, 0, 0.03))
        for end in (top_l, top_r):
            objs.append(
                tube(
                    "bow",
                    [end[:], mid[:], (mid + (end - mid) * 1.4 + Vector((0.06, 0, -0.02)))[:]],
                    0.009,
                    lace,
                )
            )
    return objs


def shoes():
    """A pair of brown leather lace-up shoes."""
    stage(azimuth=-30, elevation=24)
    near = group(shoe(), rotation=(0, 0, 0.25), location=(0.12, -0.24, 0.055))
    far = group(shoe(), rotation=(0, 0, 0.05), location=(-0.05, 0.22, 0.055))
    return [*near, *far]


# ---------------------------------------------------------------- leather


HIDE = mirrored(
    [
        (0.0, 1.0),
        (0.12, 0.98),
        (0.2, 0.86),
        (0.36, 0.84),
        (0.6, 1.02),
        (0.72, 0.96),
        (0.56, 0.7),
        (0.5, 0.42),
        (0.54, 0.0),
        (0.5, -0.4),
        (0.58, -0.66),
        (0.74, -0.92),
        (0.62, -0.98),
        (0.38, -0.82),
        (0.18, -0.88),
        (0.08, -1.04),
        (0.0, -1.06),
    ]
)


def leather():
    stage(azimuth=-24, elevation=48)
    pts = [(x * 0.95 + 0.02 * math.sin(7 * y), y) for x, y in HIDE]
    hide = outline_slab("hide", pts, 0.035, voxel=0.012, iters=4)
    for v in hide.data.vertices:
        x, y = v.co.x, v.co.y
        v.co.z += (
            0.05 * math.sin(2.6 * x + 1.0) * math.sin(2.2 * y + 0.4)
            + 0.12 * max(0.0, abs(x) - 0.45)
            + 0.08 * max(0.0, abs(y) - 0.75)
        )
    low = min(v.co.z for v in hide.data.vertices)
    for v in hide.data.vertices:
        v.co.z -= low
    edge_distance(hide, pts)
    m = material("tan", (168, 104, 54), rough=0.5, spec=0.4, coat=0.25)
    e = maprange(m, node(m, "ShaderNodeSeparateColor").outputs[0], 0.0, 0.07)
    sep = e.node.inputs["Value"].links[0].from_node
    wire(m, edge_input(m), sep.inputs[0])
    noise = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=4.0)
    wire(m, coords(m), noise.inputs["Vector"])
    tone = ramp(
        m,
        noise.outputs["Fac"],
        [(0.3, (156, 92, 44)), (0.55, (182, 116, 60)), (0.75, (202, 138, 76))],
    )
    col = mixc(m, math_node(m, "SUBTRACT", 1.0, e), tone, (96, 50, 24))
    wire(m, col, bsdf(m).inputs["Base Color"])
    pores = node(m, "ShaderNodeTexVoronoi", Scale=90.0)
    wire(m, coords(m), pores.inputs["Vector"])
    bump(m, pores.outputs["Distance"], strength=0.08, distance=0.005)
    give(hide, m)
    return group([hide], rotation=(0, 0, math.radians(-62)))


# ---------------------------------------------------------------- silk


def silk_material(name, along):
    """Satin silk: glossy ivory that brightens where it turns from the light."""
    m = material(name, (248, 245, 238), rough=0.14, spec=0.7, sheen=0.5, coat=0.6)
    bsdf(m).inputs["Sheen Tint"].default_value = (*lin((255, 250, 238)), 1)
    bsdf(m).inputs["Anisotropic"].default_value = 0.6
    lw = node(m, "ShaderNodeLayerWeight", Blend=0.3)
    col = mixc(m, maprange(m, lw.outputs["Facing"], 0.1, 0.8), (226, 220, 208), (252, 250, 245))
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def cocoon(name, loc, turn, seed):
    """A silkworm's cocoon: a white oval wound of fine thread."""
    m = material(name, (246, 244, 236), rough=0.95, spec=0.15, sheen=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=90.0, Detail=6.0, Roughness=0.7)
    wire(m, coords(m), n.inputs["Vector"])
    bump(m, n.outputs["Fac"], strength=1.0, distance=0.012)
    o = sphere(name, loc, 0.14, scale=(1.5, 0.95, 0.9), rotation=(0, 0, turn))
    o.location.z += 0.12
    tex = bpy.data.textures.new(f"{name}waist", "CLOUDS")
    tex.noise_scale = 0.08
    d = o.modifiers.new("lumps", "DISPLACE")
    d.texture = tex
    d.strength = 0.012
    give(o, m)
    return smooth(o, subdiv=1)


def silk():
    """A bolt of glossy silk with a length of it unrolled in folds, and cocoons beside it."""
    from models_minerals import shiny_world

    stage(azimuth=-26, elevation=24)
    shiny_world(strength=1.2)
    r, length = 0.34, 1.3
    roll = cylinder("roll", r, length, (0, 0.2, r), rotation=(0, math.pi / 2, 0), segments=96)
    bevel(roll, 0.025, 3)
    ends = material("ends", (230, 224, 212), rough=0.5, spec=0.2, sheen=0.4)
    rings = node(
        ends,
        "ShaderNodeTexWave",
        _wave_type="RINGS",
        _rings_direction="Z",
        Scale=12.0,
        Distortion=0.4,
    )
    wire(ends, coords(ends), rings.inputs["Vector"])
    wire(
        ends,
        ramp(
            ends,
            rings.outputs["Fac"],
            [(0.0, (206, 198, 182)), (0.5, (250, 247, 240)), (1.0, (232, 226, 214))],
        ),
        bsdf(ends).inputs["Base Color"],
    )
    assign(
        roll, [silk_material("silk_roll", "Z"), ends], lambda p: 1 if abs(p.normal.z) > 0.95 else 0
    )
    objs = [roll]
    core = material("core", (196, 160, 112), rough=0.8)
    objs.append(
        give(
            cylinder(
                "core", 0.07, length + 0.03, (0, 0.2, r), rotation=(0, math.pi / 2, 0), segments=32
            ),
            core,
        )
    )
    objs.append(
        give(
            cylinder(
                "hole", 0.045, length + 0.04, (0, 0.2, r), rotation=(0, math.pi / 2, 0), segments=32
            ),
            material("hole", (60, 44, 30), rough=0.9),
        )
    )
    bm = bmesh.new()
    nx, ny = 30, 60
    grid = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            u = i / nx
            t = j / ny
            x = -length / 2 + 0.02 + (length - 0.04) * u
            a = t * math.pi * 1.9
            y = 0.2 - 0.36 * math.sin(min(a, math.pi / 2)) - max(0.0, t - 0.26) * 1.25
            z = r - r * math.sin(min(a, math.pi / 2) + math.pi / 2) if a < math.pi / 2 else 0.0
            z = max(z, 0.0)
            wave = (
                0.34
                * max(0.0, math.sin(t * 7 - u * 3.6)) ** 2
                * min(1.0, max(0.0, (t - 0.3) * 4))
                * (1.15 - 0.5 * t)
            )
            y += 0.06 * math.sin(u * 6.0 + t * 4) * max(0.0, t - 0.4)
            row.append(bm.verts.new((x, y, z + 0.007 + wave)))
        grid.append(row)
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    cloth = mesh_object("cloth", bm)
    cloth.modifiers.new("thick", "SOLIDIFY").thickness = 0.008
    objs.append(give(smooth(cloth, subdiv=1), silk_material("silk_cloth", "X")))
    objs.append(
        tube(
            "lip",
            [
                (-length / 2 + 0.03, 0.2 - 0.02, 0.012),
                (0, 0.2 - 0.025, 0.012),
                (length / 2 - 0.03, 0.2 - 0.02, 0.012),
            ],
            0.012,
            silk_material("silk_lip", "X"),
        )
    )
    rnd = random.Random(5)
    for k, (x, y) in enumerate(
        ((0.42, -0.86), (0.62, -0.74), (0.55, -1.0), (0.78, -0.92), (0.7, -0.62))
    ):
        objs.append(cocoon(f"cocoon{k}", (x, y, 0.0), rnd.uniform(-0.8, 0.8), k))
    return group(objs, rotation=(0, 0, math.radians(-12)))


# ---------------------------------------------------------------- clothes


SHIRT = mirrored(
    [
        (0.0, 0.6),
        (0.13, 0.62),
        (0.42, 0.56),
        (0.62, 0.36),
        (0.9, 0.02),
        (0.76, -0.08),
        (0.5, 0.2),
        (0.4, 0.26),
        (0.41, -0.6),
        (0.22, -0.66),
        (0.0, -0.62),
    ]
)


def shirt():
    """A pink striped shirt lying flat, its collar and buttons white."""
    m = material("shirt", (222, 122, 178), rough=0.7, sheen=0.5)
    stripes = node(
        m, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=26.0, Distortion=0.0
    )
    wire(m, coords(m), stripes.inputs["Vector"])
    stripe = maprange(m, stripes.outputs["Fac"], 0.86, 0.95)
    wire(m, mixc(m, stripe, (216, 112, 170), (248, 220, 234)), bsdf(m).inputs["Base Color"])
    body = outline_slab("shirt", SHIRT, 0.05, voxel=0.012, iters=6)
    for v in body.data.vertices:
        x, y = v.co.x, v.co.y
        v.co.z += 0.025 * math.sin(5 * x + 2 * y) * math.sin(3 * y) + 0.02
    low = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= low
    give(body, m)
    objs = [body]
    white = material("collar", (244, 242, 236), rough=0.6, sheen=0.4)
    ring = [
        (math.cos(a) * 0.15, 0.6 + math.sin(a) * 0.07, 0.1)
        for a in [math.radians(t) for t in range(-20, 201, 20)]
    ]
    band = tube("band", ring, 0.035, white)
    band.scale = (1, 1, 1.2)
    objs.append(band)
    for side in (-1, 1):
        tip = flat_shape("point", [(0.0, 0.0), (0.17, 0.03), (0.07, -0.17)], y=0.0, thickness=0.02)
        tip.rotation_euler = (math.pi / 2 - 0.25, 0, 0)
        tip.scale = (side, 1, 1)
        tip.location = (side * 0.015, 0.55, 0.11)
        bevel(tip, 0.006, 1)
        objs.append(give(tip, white))
    placket = box("placket", (0.07, 1.06, 0.02), (0.0, -0.06, 0.07))
    bevel(placket, 0.008, 1)
    objs.append(give(placket, m))
    button = material("button", (238, 234, 226), rough=0.3, spec=0.5)
    for k in range(6):
        objs.append(
            give(
                cylinder("button", 0.022, 0.012, (0.0, 0.42 - k * 0.19, 0.085), segments=20), button
            )
        )
    return objs


def clothes():
    stage(azimuth=-14, elevation=58)
    return shirt()


# ---------------------------------------------------------------- furs


PELT = mirrored(
    [
        (0.0, 1.08),
        (0.06, 1.02),
        (0.11, 0.9),
        (0.15, 0.94),
        (0.21, 1.08),
        (0.25, 0.86),
        (0.2, 0.72),
        (0.34, 0.62),
        (0.5, 0.5),
        (0.52, 0.42),
        (0.36, 0.44),
        (0.25, 0.38),
        (0.26, 0.0),
        (0.25, -0.34),
        (0.38, -0.42),
        (0.52, -0.6),
        (0.5, -0.68),
        (0.32, -0.6),
        (0.2, -0.62),
        (0.11, -0.7),
        (0.0, -0.72),
    ]
)


def fox_colour(m):
    x, y = axis(m, "X"), axis(m, "Y")
    side = math_node(m, "ABSOLUTE", x)
    noise = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=4.0)
    wire(m, coords(m), noise.inputs["Vector"])
    russet = ramp(
        m,
        noise.outputs["Fac"],
        [(0.3, (112, 78, 52)), (0.55, (150, 106, 72)), (0.75, (178, 134, 96))],
    )
    back = mixc(m, maprange(m, side, 0.12, 0.0), russet, (91, 65, 43))
    legs = maprange(m, side, 0.32, 0.42)
    col = mixc(m, legs, back, (52, 34, 26))
    cheek = math_node(m, "MULTIPLY", maprange(m, y, 0.82, 0.92), maprange(m, side, 0.07, 0.11))
    col = mixc(m, math_node(m, "MULTIPLY", cheek, 0.8), col, (236, 226, 208))
    tip = maprange(m, y, -1.28, -1.42)
    return mixc(m, tip, col, (240, 234, 222))


def furs():
    stage(azimuth=-24, elevation=58)
    skin = outline_slab("pelt", PELT, 0.06, voxel=0.012, iters=8)
    tail = sphere("tail", (0.0, -1.06, 0.03), 1.0, scale=(0.15, 0.46, 0.07))
    body = blend([skin, tail], "pelt", voxel=0.012, smooth_iters=8, factor=0.6)
    for v in body.data.vertices:
        v.co.z += 0.03 * math.sin(3 * v.co.y) * math.cos(2 * v.co.x)
    low = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= low
    m = material("pelt", (150, 106, 72), rough=0.8, sheen=1.0)
    wire(m, fox_colour(m), bsdf(m).inputs["Base Color"])
    give(body, m)
    body.modifiers.new("hair", "PARTICLE_SYSTEM")
    st = body.particle_systems[0].settings
    st.type = "HAIR"
    st.count = 14000
    st.hair_length = 0.06
    st.use_advanced_hair = False
    st.child_type = "INTERPOLATED"
    st.child_percent = 6
    st.rendered_child_count = 14
    st.child_length = 0.9
    st.clump_factor = 0.25
    st.roughness_1 = 0.02
    st.roughness_endpoint = 0.01
    st.root_radius = 1.0
    st.tip_radius = 0.0
    st.radius_scale = 0.006
    st.display_step = st.render_step = 4
    hm = bpy.data.materials.new("fur")
    hm.use_nodes = True
    nodes = hm.node_tree.nodes
    hair = nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.parametrization = "COLOR"
    hair.inputs["Roughness"].default_value = 0.5
    hair.inputs["Radial Roughness"].default_value = 0.6
    col = fox_colour(hm)
    info = nodes.new("ShaderNodeHairInfo")
    lift = mixc(
        hm, math_node(hm, "MULTIPLY", info.outputs["Intercept"], 0.35), col, (214, 184, 146)
    )
    wire(hm, lift, hair.inputs["Color"])
    wire(hm, hair.outputs[0], nodes["Material Output"].inputs["Surface"])
    body.data.materials.append(hm)
    st.material = 2
    return group([body], rotation=(0, 0, math.radians(28)))


# ---------------------------------------------------------------- incense


def incense():
    stage(azimuth=-24, elevation=24)
    b = brass()
    bowl = lathe(
        "bowl",
        [
            (0.0, 0.0),
            (0.2, 0.0),
            (0.21, 0.04),
            (0.16, 0.07),
            (0.24, 0.1),
            (0.36, 0.17),
            (0.44, 0.27),
            (0.47, 0.34),
            (0.455, 0.36),
            (0.43, 0.33),
            (0.4, 0.29),
            (0.0, 0.29),
        ],
        steps=72,
    )
    objs = [give(smooth(bowl, subdiv=1), b)]
    ash = material("ash", (164, 160, 152), rough=0.95)
    grit = node(ash, "ShaderNodeTexNoise", Scale=40.0, Detail=3.0)
    wire(ash, coords(ash), grit.inputs["Vector"])
    wire(
        ash,
        ramp(ash, grit.outputs["Fac"], [(0.3, (138, 134, 128)), (0.7, (186, 182, 174))]),
        bsdf(ash).inputs["Base Color"],
    )
    bump(ash, grit.outputs["Fac"], strength=0.3, distance=0.01)
    objs.append(give(cylinder("ash", 0.405, 0.02, (0, 0, 0.3), segments=64), ash))
    stick = material("stick", (124, 52, 38), rough=0.8)
    bamboo = material("bamboo", (200, 160, 104), rough=0.6)
    glow = material("glow", (255, 120, 40))
    em = node(glow, "ShaderNodeEmission", Strength=6.0)
    em.inputs["Color"].default_value = (*lin((255, 110, 36)), 1)
    wire(glow, em.outputs[0], glow.node_tree.nodes["Material Output"].inputs["Surface"])
    smoke = material("smoke", (206, 210, 220), rough=1.0)
    bsdf(smoke).inputs["Alpha"].default_value = 0.55
    for k, (x, y, lean_x, lean_y, h) in enumerate(
        (
            (-0.1, 0.04, -0.12, 0.02, 0.86),
            (0.04, -0.05, 0.04, -0.06, 0.95),
            (0.13, 0.07, 0.16, 0.04, 0.8),
        )
    ):
        base = Vector((x, y, 0.3))
        top = base + Vector((lean_x, lean_y, h - 0.3)).normalized() * (h - 0.3)
        d = (top - base).normalized()
        mid = base + d * 0.12
        objs.append(tube("bamboo", [base[:], mid[:]], 0.014, bamboo))
        objs.append(tube("stick", [mid[:], (top - d * 0.03)[:]], 0.024, stick))
        objs.append(give(sphere("ember", top[:], 0.026, scale=(1, 1, 1.3)), glow))
        pts = [top + Vector((0, 0, 0.03))]
        for j in range(1, 7):
            pts.append(
                top
                + Vector(
                    (0.045 * math.sin(j * 1.2 + k * 2.1), 0.025 * math.cos(j * 0.9 + k), 0.075 * j)
                )
            )
        objs.append(tube("smoke", [p[:] for p in pts], 0.009, smoke, taper=(1.0, 0.25)))
    return objs


# ---------------------------------------------------------------- luxury goods


def catmull(path, per=20):
    dense = []
    for k in range(len(path) - 1):
        p0 = path[max(k - 1, 0)]
        p1, p2 = path[k], path[k + 1]
        p3 = path[min(k + 2, len(path) - 1)]
        for j in range(per):
            t = j / per
            dense.append(
                0.5
                * (
                    (2 * p1)
                    + (-p0 + p2) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3
                )
            )
    return dense


def luxury_goods():
    stage(azimuth=-26, elevation=30)
    mahogany = wood(
        "mahogany",
        (110, 50, 110),
        (76, 30, 80),
        (142, 74, 142),
        scale=(1.2, 10, 10),
        rough=0.3,
        coat=0.8,
    )
    velvet = material("velvet", (92, 30, 98), rough=0.85, sheen=0.8)
    gold = material("gold", (220, 172, 70), rough=0.22, spec=0.7, metal=1.0)
    w, d, h = 0.92, 0.58, 0.32
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.inset_region(bm, faces=top, thickness=0.05, depth=0.0)
    bmesh.ops.translate(bm, vec=(0, 0, -0.1), verts=list({v for f in top for v in f.verts}))
    body = mesh_object("casket", bm)
    assign(
        body,
        [mahogany, velvet],
        lambda p: (
            1
            if abs(p.center.x) < w / 2 - 0.045
            and abs(p.center.y) < d / 2 - 0.045
            and p.center.z > 0.1
            else 0
        ),
    )
    bevel(body, 0.008, 2)
    objs = [body]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, d, 0.12), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, -d / 2, 0.06), verts=bm.verts)
    lid = mesh_object("lid", bm)
    assign(lid, [mahogany, velvet], lambda p: 1 if p.normal.z < -0.9 else 0)
    bevel(lid, 0.012, 2)
    lid.location = (0, d / 2, h)
    lid.rotation_euler = (math.radians(-104), 0, 0)
    objs.append(lid)
    for z in (0.015, h - 0.012):
        for sy in (-1, 1):
            objs.append(
                give(box("trim", (w + 0.014, 0.022, 0.024), (0, sy * (d / 2 - 0.004), z)), gold)
            )
        for sx in (-1, 1):
            objs.append(
                give(box("trim", (0.022, d + 0.014, 0.024), (sx * (w / 2 - 0.004), 0, z)), gold)
            )
    objs.append(give(box("plate", (0.12, 0.02, 0.1), (0, -d / 2 - 0.005, h - 0.07)), gold))
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(
                give(sphere("foot", (sx * (w / 2 - 0.06), sy * (d / 2 - 0.06), 0.0), 0.04), gold)
            )
    pearl = material("pearl", (242, 236, 226), rough=0.12, spec=0.6, coat=1.0, sheen=0.4)
    lw = node(pearl, "ShaderNodeLayerWeight", Blend=0.4)
    wire(
        pearl,
        mixc(pearl, lw.outputs["Facing"], (244, 238, 228), (226, 206, 214)),
        bsdf(pearl).inputs["Base Color"],
    )
    path = [
        Vector(p)
        for p in (
            (-0.28, 0.1, 0.24),
            (-0.1, 0.16, 0.24),
            (0.1, 0.12, 0.24),
            (0.2, -0.05, 0.25),
            (0.1, -0.24, 0.3),
            (0.0, -0.3, 0.33),
            (-0.04, -0.32, 0.22),
            (0.06, -0.33, 0.1),
            (0.2, -0.32, 0.14),
            (0.26, -0.3, 0.3),
            (0.24, -0.24, 0.31),
            (0.3, -0.05, 0.25),
            (0.34, 0.12, 0.24),
        )
    ]
    last = None
    for p in catmull(path):
        if last is None or (p - last).length >= 0.058:
            objs.append(give(sphere("pearl", p[:], 0.028, segments=16, rings=8), pearl))
            last = p
    objs.append(
        give(torus("ring", (-0.22, -0.08, 0.245), 0.06, 0.014, rotation=(0.25, 0.3, 0)), gold)
    )
    ruby = material("ruby", (190, 20, 40), rough=0.05, spec=0.9, coat=1.0)
    objs.append(give(sphere("stone", (-0.22, -0.145, 0.27), 0.03, scale=(1, 1, 0.8)), ruby))
    return objs


# ---------------------------------------------------------------- common goods


MODELS = {
    "barrels": barrels,
    "wax": wax,
    "paper": paper,
    "furniture": furniture,
    "fibre": fibre,
    "newspapers": newspapers,
    "shoes": shoes,
    "leather": leather,
    "silk": silk,
    "clothes": clothes,
    "furs": furs,
    "incense": incense,
    "luxury goods": luxury_goods,
    "common goods": common_goods,
}
