"""The goods as small models on the layout, one function a good."""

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
    flat,
    give,
    lathe,
    lin,
    material,
    mesh_object,
    node,
    ramp,
    rock,
    smooth,
    sphere,
    stage,
    tube,
    wire,
)
from mathutils import Matrix, Vector


def mixc(m, fac, a, b):
    n = m.node_tree.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    fac_in = next(i for i in n.inputs if i.name == "Factor" and i.type == "VALUE")
    a_in, b_in = [i for i in n.inputs if i.type == "RGBA"][:2]
    for sock, val in ((fac_in, fac), (a_in, a), (b_in, b)):
        if isinstance(val, bpy.types.NodeSocket):
            wire(m, val, sock)
        elif isinstance(val, tuple):
            sock.default_value = (*lin(val), 1)
        else:
            sock.default_value = val
    return next(o for o in n.outputs if o.type == "RGBA")


def math_node(m, op, a, b=0.0, clamp=False):
    n = node(m, "ShaderNodeMath", _operation=op, _use_clamp=clamp)
    for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
        if isinstance(val, bpy.types.NodeSocket):
            wire(m, val, sock)
        else:
            sock.default_value = val
    return n.outputs[0]


def maprange(m, value, lo, hi, to_lo=0.0, to_hi=1.0):
    n = node(m, "ShaderNodeMapRange", _interpolation_type="SMOOTHSTEP")
    wire(m, value, n.inputs["Value"])
    n.inputs["From Min"].default_value = lo
    n.inputs["From Max"].default_value = hi
    n.inputs["To Min"].default_value = to_lo
    n.inputs["To Max"].default_value = to_hi
    return n.outputs["Result"]


def axis(m, which, space="Object"):
    tc = node(m, "ShaderNodeTexCoord")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, tc.outputs[space], sep.inputs[0])
    return sep.outputs[which]


def leaf_mesh(name, length, width, fold=0.25, curl=0.35):
    bm = bmesh.new()
    rows, cols = 14, 6
    grid = []
    for i in range(rows + 1):
        t = i / rows
        half = width * math.sin(math.pi * t) ** 0.8 * (1 - 0.15 * t)
        row = []
        for j in range(cols + 1):
            s = j / cols * 2 - 1
            y = s * half
            z = fold * abs(y) - curl * length * (t - 0.35) ** 2
            row.append(bm.verts.new((length * t, y, z)))
        grid.append(row)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    obj = mesh_object(name, bm)
    mod = obj.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = 0.012
    return smooth(obj)


def torus(name, loc, major, minor, rotation=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major,
        minor_radius=minor,
        major_segments=48,
        minor_segments=16,
        location=loc,
        rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    return smooth(obj)


# ---------------------------------------------------------------- apple


def apple():
    stage(azimuth=-18, elevation=20)
    prof = [
        (0.0, 0.11),
        (0.08, 0.08),
        (0.2, 0.03),
        (0.34, 0.05),
        (0.45, 0.14),
        (0.51, 0.28),
        (0.535, 0.44),
        (0.52, 0.6),
        (0.47, 0.73),
        (0.38, 0.83),
        (0.26, 0.88),
        (0.15, 0.86),
        (0.07, 0.8),
        (0.025, 0.75),
        (0.0, 0.73),
    ]
    body = smooth(lathe("apple", prof, steps=72), subdiv=2)
    body.scale = (1.03, 1.0, 1.0)
    m = material("apple", (170, 24, 22), rough=0.3, spec=0.55, coat=0.35)
    noise = node(m, "ShaderNodeTexNoise", Scale=1.0, Detail=5.0, Roughness=0.62)
    wire(m, coords(m, scale=(7, 7, 0.9)), noise.inputs["Vector"])
    red = ramp(
        m, noise.outputs["Fac"], [(0.3, (120, 10, 16)), (0.5, (178, 22, 22)), (0.68, (214, 52, 30))]
    )
    top = maprange(m, axis(m, "Z"), 0.66, 0.9)
    warm = mixc(m, math_node(m, "MULTIPLY", top, 0.5), red, (196, 150, 52))
    wire(m, warm, bsdf(m).inputs["Base Color"])
    speck = node(m, "ShaderNodeTexVoronoi", Scale=60.0)
    wire(m, coords(m), speck.inputs["Vector"])
    bump(m, speck.outputs["Distance"], strength=0.05, distance=0.01)
    give(body, m)
    stem = tube(
        "stem",
        [(0, 0, 0.72), (0.01, 0, 0.84), (0.04, 0.0, 0.96), (0.08, 0, 1.02)],
        0.024,
        material("stem", (92, 62, 36), rough=0.8),
        taper=(1.2, 0.8),
    )
    leaf = leaf_mesh("leaf", 0.5, 0.17)
    leaf.location = (0.03, 0.0, 0.92)
    leaf.rotation_euler = (0.35, -0.3, math.radians(215))
    lm = material("leaf", (72, 128, 40), rough=0.45, spec=0.4, sheen=0.2)
    v = math_node(lm, "ABSOLUTE", axis(lm, "Y"))
    v2 = math_node(lm, "LESS_THAN", v, 0.01)
    col = mixc(lm, v2, (70, 126, 40), (150, 180, 92))
    wire(lm, col, bsdf(lm).inputs["Base Color"])
    give(leaf, lm)
    return [body, stem, leaf]


# ---------------------------------------------------------------- coal


def coal():
    stage(azimuth=-24, elevation=30)
    rnd = random.Random(5)
    m = material("coal", (34, 35, 40), rough=0.22, spec=1.0, metal=0.3)
    vor = node(m, "ShaderNodeTexVoronoi", Scale=5.0)
    wire(m, coords(m), vor.inputs["Vector"])
    wire(
        m,
        ramp(m, vor.outputs["Distance"], [(0.0, (46, 46, 46)), (1.0, (130, 130, 130))]),
        bsdf(m).inputs["Roughness"],
    )
    lumps = []
    for k in range(7):
        a = k / 7 * math.tau + 0.2
        lumps.append((math.cos(a) * 0.5, math.sin(a) * 0.42, 0.17, 0.25))
    for k in range(4):
        a = k / 4 * math.tau + 0.8
        lumps.append((math.cos(a) * 0.24, math.sin(a) * 0.2, 0.42, 0.25))
    lumps += [(0.02, 0.0, 0.66, 0.24), (0.0, 0.0, 0.2, 0.25)]
    objs = []
    for k, (x, y, z, r) in enumerate(lumps):
        o = rock(f"lump{k}", (x, y, z), r * rnd.uniform(0.9, 1.12), seed=k * 17 + 3)
        o.rotation_euler = (
            rnd.uniform(-0.6, 0.6),
            rnd.uniform(-0.6, 0.6),
            rnd.uniform(0, math.tau),
        )
        flat(o)
        bevel(o, 0.018, 2)
        objs.append(give(o, m))
    return objs


# ---------------------------------------------------------------- planks


def pine(name, offset):
    m = material(name, (214, 166, 104), rough=0.62, spec=0.3)
    vec = coords(m, scale=(1, 7, 7))
    vec.node.inputs["Location"].default_value = offset
    wave = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="RINGS",
        _rings_direction="X",
        Scale=1.2,
        Distortion=3.0,
        Detail=3.0,
    )
    wire(m, vec, wave.inputs["Vector"])
    grain = ramp(
        m,
        wave.outputs["Fac"],
        [(0.0, (232, 190, 128)), (0.55, (218, 166, 102)), (1.0, (182, 124, 68))],
    )
    geo = node(m, "ShaderNodeNewGeometry")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, geo.outputs["Normal"], sep.inputs[0])
    end = math_node(m, "GREATER_THAN", math_node(m, "ABSOLUTE", sep.outputs["X"]), 0.7)
    col = mixc(m, math_node(m, "MULTIPLY", end, 0.3), grain, (160, 104, 56))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, wave.outputs["Fac"], strength=0.08, distance=0.01)
    return m


def planks():
    stage(azimuth=-48, elevation=26)
    length, width, thick, gap = 2.0, 0.34, 0.13, 0.035
    sticker = material("sticker", (150, 104, 62), rough=0.8)
    objs = []
    z = 0.0
    k = 0
    for level in range(3):
        for j in range(3):
            y = (j - 1) * (width + gap)
            dx = ((j * 7 + level * 3) % 5 - 2) * 0.025
            o = box(f"plank{k}", (length, width, thick), (dx, y, z + thick / 2))
            bevel(o, 0.012, 2)
            objs.append(give(o, pine(f"pine{k}", (k * 0.37, 0.12 + k * 0.05, -0.3 - k * 0.07))))
            k += 1
        z += thick
        if level < 2:
            for x in (-0.65, 0.65):
                s = box("sticker", (0.07, 3 * width + 2 * gap + 0.04, 0.06), (x, 0, z + 0.03))
                bevel(s, 0.008, 1)
                objs.append(give(s, sticker))
            z += 0.06
    return objs


# ---------------------------------------------------------------- cattle


def _leg(name, x, y, top, radius, lean=0.0):
    return cylinder(name, radius, top, (x, y, top / 2), (0, lean, 0), 24, radius2=radius * 0.62)


def cattle():
    stage(azimuth=-30, elevation=16)
    parts = [
        sphere("body", (0, 0, 1.0), 1.0, scale=(0.86, 0.43, 0.4)),
        sphere("rump", (-0.6, 0, 1.03), 0.42, scale=(1.0, 0.98, 1.0)),
        sphere("hips", (-0.66, 0, 1.18), 0.3, scale=(1.0, 1.3, 0.55)),
        sphere("chest", (0.5, 0, 0.98), 0.42, scale=(1.0, 0.94, 1.05)),
        sphere("belly", (-0.05, 0, 0.8), 0.42, scale=(1.3, 0.98, 0.7)),
        sphere("haunch_l", (-0.6, 0.18, 0.8), 0.2, scale=(1.1, 0.7, 1.4)),
        sphere("haunch_r", (-0.6, -0.18, 0.8), 0.2, scale=(1.1, 0.7, 1.4)),
        sphere("neck", (0.86, 0, 1.13), 0.29, scale=(1.25, 0.82, 1.05), rotation=(0, -0.45, 0)),
        sphere("dewlap", (0.86, 0, 0.9), 0.16, scale=(1.2, 0.6, 1.4)),
        sphere("head", (1.2, 0, 1.1), 0.25, scale=(1.75, 0.74, 0.8), rotation=(0, 1.05, 0)),
        sphere("brow", (1.12, 0, 1.33), 0.17, scale=(0.9, 1.15, 0.75)),
        sphere("jaw", (1.25, 0, 1.0), 0.15, scale=(1.3, 0.9, 0.8), rotation=(0, 0.6, 0)),
        _leg("leg1", 0.52, 0.2, 0.95, 0.135),
        _leg("leg2", 0.52, -0.2, 0.95, 0.135),
        _leg("leg3", -0.6, 0.2, 0.85, 0.14, 0.06),
        _leg("leg4", -0.6, -0.2, 0.85, 0.14, 0.06),
    ]
    body = blend(parts, "cow", voxel=0.016, smooth_iters=10, factor=0.7)
    m = material("hide", (238, 234, 226), rough=0.75, spec=0.25, sheen=0.35)
    noise = node(m, "ShaderNodeTexNoise", Scale=1.5, Detail=1.5, Roughness=0.45, Distortion=0.35)
    vec = coords(m, scale=(1.0, 1.0, 1.15))
    vec.node.inputs["Location"].default_value = (0.4, 1.7, 0.2)
    wire(m, vec, noise.inputs["Vector"])
    hide = ramp(
        m,
        noise.outputs["Fac"],
        [
            (0.0, (242, 238, 230)),
            (0.52, (242, 238, 230)),
            (0.55, (34, 32, 32)),
            (1.0, (34, 32, 32)),
        ],
        constant=True,
    )
    wire(m, hide, bsdf(m).inputs["Base Color"])
    give(body, m)
    pink = material("pink", (226, 162, 152), rough=0.5, spec=0.35, sss=0.3)
    horn = material("horn", (236, 226, 200), rough=0.4, spec=0.4)
    dark = material("hoof", (46, 40, 36), rough=0.5)
    eye = material("eye", (18, 16, 16), rough=0.15, spec=0.8)
    objs = [body]
    nose = material("nose", (204, 150, 146), rough=0.4, spec=0.45, sss=0.2)
    objs.append(
        give(
            sphere("muzzle", (1.37, 0, 0.83), 0.13, scale=(0.85, 1.3, 0.75), rotation=(0, 0.75, 0)),
            nose,
        )
    )
    for side in (-1, 1):
        objs.append(
            give(sphere("nostril", (1.45, side * 0.065, 0.84), 0.024, scale=(1, 1, 0.7)), dark)
        )
    objs.append(give(sphere("udder", (-0.34, 0, 0.66), 0.19, scale=(1.1, 1.05, 0.8)), pink))
    for dx in (-0.07, 0.07):
        for dy in (-0.07, 0.07):
            objs.append(
                give(cylinder("teat", 0.025, 0.11, (-0.34 + dx, dy, 0.52), segments=12), pink)
            )
    for x, y in ((0.52, 0.2), (0.52, -0.2), (-0.57, 0.2), (-0.57, -0.2)):
        objs.append(
            give(cylinder("hoof", 0.09, 0.1, (x, y, 0.05), segments=24, radius2=0.085), dark)
        )
    for side in (1, -1):
        ear = sphere(
            "ear",
            (1.06, side * 0.3, 1.32),
            0.12,
            scale=(0.55, 1.5, 0.3),
            rotation=(side * 0.35, 0, 0.2 * side),
        )
        objs.append(give(ear, m))
        objs.append(
            tube(
                "horn",
                [(1.12, side * 0.12, 1.42), (1.12, side * 0.26, 1.5), (1.17, side * 0.3, 1.63)],
                0.04,
                horn,
                taper=(1.0, 0.3),
            )
        )
        objs.append(give(sphere("eye", (1.18, side * 0.16, 1.24), 0.038), eye))
    tail = material("tail", (242, 238, 230), rough=0.8)
    objs.append(
        tube(
            "tail",
            [(-0.98, 0, 1.22), (-1.04, 0, 1.0), (-1.02, 0, 0.58)],
            0.03,
            tail,
            taper=(1.0, 0.8),
        )
    )
    objs.append(
        give(
            sphere("tuft", (-1.02, 0, 0.5), 0.07, scale=(0.8, 0.8, 1.6)),
            material("tuft", (40, 36, 34), rough=0.9),
        )
    )
    return group(objs, rotation=(0, 0, math.pi))


# ---------------------------------------------------------------- passengers


SKIN = (238, 192, 160)


def passengers():
    stage(azimuth=-12, elevation=12)
    skin = material("skin", SKIN, rough=0.55, sss=0.2)
    hair = material("hair", (96, 60, 36), rough=0.7)
    eye = material("eye", (30, 24, 22), rough=0.3)
    objs = []
    wx = -0.3
    dress_m = material("dress", (96, 178, 150), rough=0.7, sheen=0.4)
    trim_m = material("trim", (240, 230, 208), rough=0.7, sheen=0.3)
    ribbon = material("ribbon", (58, 130, 108), rough=0.5)
    skirt_prof = [
        (0.0, 0.0),
        (0.44, 0.0),
        (0.45, 0.05),
        (0.42, 0.1),
        (0.43, 0.15),
        (0.39, 0.3),
        (0.395, 0.36),
        (0.33, 0.5),
        (0.335, 0.56),
        (0.25, 0.72),
        (0.18, 0.86),
        (0.135, 0.94),
        (0.0, 0.95),
    ]
    objs.append(
        give(
            smooth(
                lathe("skirt", skirt_prof, steps=64, loc=(wx, 0, 0), scale=(1, 0.85, 1)), subdiv=1
            ),
            dress_m,
        )
    )
    bodice = lathe(
        "bodice",
        [
            (0.0, 0.9),
            (0.13, 0.9),
            (0.115, 1.02),
            (0.14, 1.2),
            (0.15, 1.3),
            (0.1, 1.38),
            (0.045, 1.42),
            (0, 1.43),
        ],
        steps=48,
        loc=(wx, 0, 0),
        scale=(1, 0.72, 1),
    )
    objs.append(give(smooth(bodice, subdiv=1), dress_m))
    objs.append(give(cylinder("collar", 0.05, 0.05, (wx, 0, 1.43), segments=24), trim_m))
    objs.append(give(sphere("whead", (wx, 0, 1.55), 0.1, scale=(0.92, 0.95, 1.05)), skin))
    objs.append(give(sphere("whair", (wx, 0.015, 1.575), 0.101, scale=(0.95, 0.95, 0.92)), hair))
    objs.append(give(sphere("bun", (wx, 0.09, 1.57), 0.06), hair))
    bonnet = sphere("bonnet", (wx, 0.035, 1.6), 0.125, scale=(1.05, 1.05, 1.0))
    bm = bmesh.new()
    bm.from_mesh(bonnet.data)
    bmesh.ops.delete(
        bm, geom=[f for f in bm.faces if f.calc_center_median().y < -0.02], context="FACES"
    )
    bm.to_mesh(bonnet.data)
    bm.free()
    bonnet.modifiers.new("thick", "SOLIDIFY").thickness = 0.015
    objs.append(give(bonnet, trim_m))
    objs.append(
        give(
            torus(
                "brim",
                (wx, -0.0, 1.59),
                0.14,
                0.022,
                rotation=(math.radians(80), 0, 0),
                scale=(1.0, 1.0, 1.15),
            ),
            trim_m,
        )
    )
    objs.append(
        tube(
            "ribbon",
            [(wx - 0.1, -0.01, 1.5), (wx, -0.075, 1.455), (wx + 0.1, -0.01, 1.5)],
            0.01,
            ribbon,
        )
    )
    objs.append(give(sphere("bow", (wx + 0.07, -0.05, 1.47), 0.02, scale=(1.5, 0.8, 1.0)), ribbon))
    for side in (-1, 1):
        objs.append(give(sphere("weye", (wx + side * 0.035, -0.09, 1.56), 0.011), eye))
        objs.append(
            tube(
                "warm",
                [
                    (wx + side * 0.13, 0, 1.36),
                    (wx + side * 0.17, -0.02, 1.15),
                    (wx + side * 0.07, -0.13, 1.0),
                ],
                0.042,
                dress_m,
                taper=(1.1, 0.85),
            )
        )
    objs.append(give(sphere("whands", (wx, -0.15, 0.99), 0.045, scale=(1.4, 1, 0.9)), skin))
    mx = 0.3
    coat_m = material("coat", (58, 130, 108), rough=0.72, sheen=0.35)
    trousers = material("trousers", (74, 66, 60), rough=0.8)
    shoe = material("shoe", (30, 28, 28), rough=0.35, spec=0.6)
    black = material("hat", (32, 30, 32), rough=0.4, spec=0.5, sheen=0.3)
    shirt = material("shirt", (244, 240, 230), rough=0.6)
    for side in (-1, 1):
        objs.append(
            give(
                cylinder(
                    "mleg", 0.068, 0.6, (mx + side * 0.085, 0, 0.32), segments=24, radius2=0.06
                ),
                trousers,
            )
        )
        objs.append(
            give(
                sphere("mshoe", (mx + side * 0.09, -0.04, 0.03), 0.06, scale=(0.9, 1.6, 0.6)), shoe
            )
        )
    coat = lathe(
        "coat",
        [
            (0.0, 0.5),
            (0.2, 0.5),
            (0.2, 0.62),
            (0.18, 0.82),
            (0.165, 0.98),
            (0.18, 1.2),
            (0.2, 1.34),
            (0.17, 1.42),
            (0.08, 1.47),
            (0, 1.47),
        ],
        steps=48,
        loc=(mx, 0, 0),
        scale=(1, 0.7, 1),
    )
    objs.append(give(smooth(coat, subdiv=1), coat_m))
    objs.append(give(sphere("shirtfront", (mx, -0.105, 1.38), 0.06, scale=(0.8, 0.4, 1.3)), shirt))
    for side in (-1, 1):
        objs.append(
            give(
                sphere("tie", (mx + side * 0.022, -0.135, 1.43), 0.022, scale=(1.2, 0.6, 0.8)),
                black,
            )
        )
    objs.append(give(cylinder("mneck", 0.045, 0.08, (mx, 0, 1.49), segments=24), skin))
    objs.append(give(sphere("mhead", (mx, 0, 1.6), 0.1, scale=(0.92, 0.95, 1.05)), skin))
    objs.append(give(sphere("mhair", (mx, 0.025, 1.625), 0.1, scale=(0.95, 0.92, 0.85)), hair))
    for side in (-1, 1):
        objs.append(give(sphere("meye", (mx + side * 0.035, -0.09, 1.61), 0.011), eye))
        objs.append(
            give(
                sphere("sideburn", (mx + side * 0.088, -0.01, 1.57), 0.03, scale=(0.5, 0.8, 1.4)),
                hair,
            )
        )
    objs.append(give(cylinder("brim", 0.155, 0.015, (mx, 0, 1.685), segments=48), black))
    objs.append(
        give(cylinder("crown", 0.098, 0.26, (mx, 0, 1.82), segments=48, radius2=0.105), black)
    )
    objs.append(give(cylinder("band", 0.1, 0.035, (mx, 0, 1.71), segments=48), ribbon))
    for side in (-1, 1):
        objs.append(
            tube(
                "marm",
                [
                    (mx + side * 0.19, 0, 1.36),
                    (mx + side * 0.23, -0.01, 1.12),
                    (mx + side * 0.22, -0.04, 0.92),
                ],
                0.045,
                coat_m,
                taper=(1.1, 0.9),
            )
        )
        objs.append(give(sphere("mhand", (mx + side * 0.22, -0.05, 0.88), 0.04), skin))
    return objs


def group(objs, rotation=(0, 0, 0), location=(0, 0, 0)):
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
    root.rotation_euler = rotation
    root.location = location
    return objs


def ellipsoid(bm, center, direction, radius, elong, segments=10, rings=6):
    rot = Vector(direction).to_track_quat("Z", "Y").to_matrix().to_4x4()
    mat = Matrix.Translation(center) @ rot @ Matrix.Diagonal((1, 1, elong, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius, matrix=mat)


def flat_shape(name, points, y=0.0, thickness=0.03):
    """A flat piece in the XZ plane, given its outline."""
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z)) for x, z in points]
    bm.faces.new(verts)
    obj = mesh_object(name, bm)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0
    return obj


# ---------------------------------------------------------------- logs


def logs():
    stage(azimuth=-52, elevation=24)
    bark = material("bark", (106, 76, 50), rough=0.85, spec=0.2)
    noise = node(bark, "ShaderNodeTexNoise", Scale=1.0, Detail=6.0, Roughness=0.6)
    wire(bark, coords(bark, scale=(14, 14, 2.2)), noise.inputs["Vector"])
    wire(
        bark,
        ramp(
            bark,
            noise.outputs["Fac"],
            [(0.35, (66, 46, 30)), (0.55, (110, 78, 50)), (0.72, (146, 112, 76))],
        ),
        bsdf(bark).inputs["Base Color"],
    )
    bump(bark, noise.outputs["Fac"], strength=0.7, distance=0.03)
    objs = []
    r = 0.24
    rows = [(-0.5, 0.0), (0.0, 0.0), (0.5, 0.0), (-0.25, 1), (0.25, 1), (0.0, 2)]
    for k, (y, level) in enumerate(rows):
        end = material(f"end{k}", (226, 186, 128), rough=0.75, spec=0.25)
        vec = coords(end, scale=(9, 9, 1))
        vec.node.inputs["Location"].default_value = (0.02 * (k % 3), -0.03 * (k % 2), 0)
        wave = node(
            end,
            "ShaderNodeTexWave",
            _wave_type="RINGS",
            _rings_direction="Z",
            Scale=0.9,
            Distortion=1.2,
            Detail=2.0,
        )
        wire(end, vec, wave.inputs["Vector"])
        rings = ramp(
            end,
            wave.outputs["Fac"],
            [(0.0, (234, 198, 140)), (0.6, (218, 176, 116)), (1.0, (178, 126, 72))],
        )
        math_node(end, "LENGTH", 0) if False else None
        tc = node(end, "ShaderNodeTexCoord")
        ln = node(end, "ShaderNodeVectorMath", _operation="LENGTH")
        sep = node(end, "ShaderNodeSeparateXYZ")
        comb = node(end, "ShaderNodeCombineXYZ")
        wire(end, tc.outputs["Object"], sep.inputs[0])
        wire(end, sep.outputs["X"], comb.inputs["X"])
        wire(end, sep.outputs["Y"], comb.inputs["Y"])
        wire(end, comb.outputs[0], ln.inputs[0])
        rim = math_node(end, "GREATER_THAN", ln.outputs["Value"], r * 0.9)
        wire(end, mixc(end, rim, rings, (120, 84, 52)), bsdf(end).inputs["Base Color"])
        z = r + level * r * math.sqrt(3) * 1.0
        length = 1.7 - level * 0.12 + (k % 2) * 0.08
        o = cylinder(f"log{k}", r * (1 - 0.04 * (k % 3)), length, segments=48)
        for p in o.data.polygons:
            p.material_index = 1 if abs(p.normal.z) > 0.9 else 0
        o.data.materials.append(bark)
        o.data.materials.append(end)
        o.rotation_euler = (0, math.pi / 2, 0)
        o.location = ((k % 3 - 1) * 0.06, y, z)
        bevel(o, 0.02, 2)
        objs.append(o)
    return objs


# ---------------------------------------------------------------- fish


def fish():
    stage(azimuth=-6, elevation=10)
    prof = [
        (0.0, 0.0),
        (0.07, 0.015),
        (0.16, 0.08),
        (0.24, 0.22),
        (0.29, 0.42),
        (0.3, 0.66),
        (0.27, 0.96),
        (0.2, 1.28),
        (0.12, 1.56),
        (0.07, 1.72),
        (0.055, 1.8),
        (0.0, 1.82),
    ]
    body = lathe("fish", prof, steps=48)
    body.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Y"))
    body.data.transform(Matrix.Diagonal((1, 0.46, 1, 1)))
    body.data.transform(Matrix.Translation((0.9, 0, 0)))
    smooth(body, subdiv=1)
    m = material("scales", (180, 194, 204), rough=0.26, spec=0.7, metal=0.55)
    z = axis(m, "Z")
    back = maprange(m, z, -0.02, 0.16)
    belly = maprange(m, z, -0.1, -0.24)
    col = mixc(m, back, (190, 202, 210), (56, 88, 116))
    col = mixc(m, belly, col, (236, 236, 230))
    wire(m, col, bsdf(m).inputs["Base Color"])
    vor = node(m, "ShaderNodeTexVoronoi", Scale=34.0)
    wire(m, coords(m, scale=(1, 1.6, 1.6)), vor.inputs["Vector"])
    bump(m, vor.outputs["Distance"], strength=0.12, distance=0.01)
    give(body, m)
    fin = material("fin", (108, 132, 156), rough=0.4, spec=0.5, metal=0.2)
    objs = [body]
    objs.append(
        give(
            flat_shape(
                "tail",
                [
                    (-0.86, 0.05),
                    (-1.3, 0.4),
                    (-1.38, 0.34),
                    (-1.14, 0.0),
                    (-1.38, -0.34),
                    (-1.3, -0.4),
                    (-0.86, -0.05),
                ],
                thickness=0.03,
            ),
            fin,
        )
    )
    objs.append(
        give(
            flat_shape(
                "dorsal", [(0.2, 0.27), (0.02, 0.52), (-0.36, 0.44), (-0.46, 0.18)], thickness=0.025
            ),
            fin,
        )
    )
    objs.append(
        give(
            flat_shape("anal", [(-0.3, -0.2), (-0.52, -0.36), (-0.66, -0.16)], thickness=0.02), fin
        )
    )
    pect = flat_shape(
        "pectoral", [(0.42, -0.06), (0.1, -0.2), (0.16, -0.02)], y=-0.135, thickness=0.02
    )
    objs.append(give(pect, fin))
    white = material("eyewhite", (238, 232, 214), rough=0.2, spec=0.6)
    black = material("pupil", (16, 16, 18), rough=0.1, spec=0.9)
    objs.append(give(sphere("eye", (0.72, -0.105, 0.06), 0.058, scale=(1, 0.5, 1)), white))
    objs.append(give(sphere("pupil", (0.725, -0.13, 0.06), 0.034, scale=(1, 0.5, 1)), black))
    objs.append(
        tube(
            "gill",
            [(0.5, -0.13, 0.19), (0.44, -0.145, 0.0), (0.5, -0.13, -0.17)],
            0.009,
            material("gill", (70, 96, 120), rough=0.5),
        )
    )
    return group(objs, rotation=(0, -0.12, 0), location=(0, 0, 0.6))


# ---------------------------------------------------------------- bread


def crust(name):
    m = material(name, (186, 116, 52), rough=0.62, spec=0.3)
    z = axis(m, "Z")
    noise = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=4.0)
    wire(m, coords(m), noise.inputs["Vector"])
    base = ramp(
        m,
        noise.outputs["Fac"],
        [(0.3, (150, 84, 34)), (0.55, (182, 112, 48)), (0.75, (204, 140, 66))],
    )
    low = maprange(m, z, 0.18, 0.02)
    base = mixc(m, low, base, (222, 168, 98))
    sep_x, sep_y = axis(m, "X"), axis(m, "Y")
    u = math_node(
        m, "ADD", math_node(m, "MULTIPLY", sep_x, 3.0), math_node(m, "MULTIPLY", sep_y, 1.6)
    )
    f = math_node(m, "FRACT", u)
    dist = math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", f, 0.5))
    cut = maprange(m, dist, 0.12, 0.05)
    high = maprange(m, z, 0.28, 0.38)
    inner = maprange(m, axis(m, "X"), 0.5, 0.38)
    outer = maprange(m, axis(m, "X"), -0.5, -0.38)
    slash = math_node(
        m, "MULTIPLY", math_node(m, "MULTIPLY", cut, high), math_node(m, "MULTIPLY", inner, outer)
    )
    col = mixc(m, slash, base, (240, 206, 146))
    flour = node(m, "ShaderNodeTexNoise", Scale=40.0, Detail=1.0)
    wire(m, coords(m), flour.inputs["Vector"])
    dust = math_node(
        m,
        "MULTIPLY",
        maprange(m, flour.outputs["Fac"], 0.55, 0.7),
        math_node(m, "MULTIPLY", high, 0.55),
    )
    col = mixc(m, dust, col, (246, 238, 222))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MULTIPLY", slash, -1.0), strength=0.5, distance=0.03)
    return m


def loaf(name, loc=(0, 0, 0), size=1.0, rotation=(0, 0, 0)):
    prof = [
        (0.0, 0.0),
        (0.44, 0.0),
        (0.51, 0.04),
        (0.55, 0.12),
        (0.535, 0.24),
        (0.47, 0.35),
        (0.35, 0.44),
        (0.19, 0.49),
        (0.0, 0.51),
    ]
    o = smooth(lathe(name, prof, steps=56), subdiv=2)
    o.data.transform(Matrix.Diagonal((1.55, 1, 1, 1)))
    o.scale = (size, size, size)
    o.location = loc
    o.rotation_euler = rotation
    return o


def bread():
    stage(azimuth=-30, elevation=26)
    o = loaf("loaf")
    m = crust("crust")
    return [give(o, m)]


# ---------------------------------------------------------------- milk


def milk():
    stage(azimuth=-20, elevation=12)
    prof = [
        (0.0, 0.0),
        (0.29, 0.0),
        (0.32, 0.03),
        (0.325, 0.6),
        (0.31, 0.7),
        (0.24, 0.84),
        (0.165, 0.97),
        (0.135, 1.08),
        (0.14, 1.14),
        (0.15, 1.18),
        (0.14, 1.21),
        (0.0, 1.21),
    ]
    body = smooth(lathe("bottle", prof, steps=64), subdiv=1)
    m = material("milk", (246, 244, 238), rough=0.12, spec=0.6, coat=1.0, sss=0.25)
    give(body, m)
    blue = material("cap", (50, 96, 178), rough=0.3, spec=0.6, metal=0.6)
    objs = [body]
    cap = smooth(
        lathe(
            "cap", [(0.0, 1.17), (0.155, 1.17), (0.165, 1.2), (0.16, 1.25), (0.0, 1.26)], steps=48
        ),
        subdiv=1,
    )
    objs.append(give(cap, blue))
    band = material("band", (64, 112, 184), rough=0.35, spec=0.5)
    objs.append(give(cylinder("label", 0.328, 0.2, (0, 0, 0.36), segments=64), band))
    objs.append(
        give(
            cylinder("stripe", 0.33, 0.035, (0, 0, 0.36), segments=64),
            material("stripe", (240, 236, 226), rough=0.4),
        )
    )
    return objs


# ---------------------------------------------------------------- mail


def mail():
    stage(azimuth=-22, elevation=18)
    paper = material("paper", (224, 216, 240), rough=0.8, sheen=0.2)
    fib = node(paper, "ShaderNodeTexNoise", Scale=60.0, Detail=3.0)
    wire(paper, coords(paper), fib.inputs["Vector"])
    bump(paper, fib.outputs["Fac"], strength=0.05, distance=0.005)
    flap_m = material("flap", (210, 198, 232), rough=0.8, sheen=0.2)
    line = material("line", (150, 128, 190), rough=0.7)
    objs = []
    env = box("envelope", (1.5, 0.05, 1.0), (0, 0, 0.5))
    bevel(env, 0.012, 2)
    objs.append(give(env, paper))
    flap = flat_shape("flap", [(-0.74, 0.99), (0.74, 0.99), (0.0, 0.38)], y=-0.035, thickness=0.012)
    bevel(flap, 0.004, 1)
    objs.append(give(flap, flap_m))
    objs.append(tube("crease1", [(-0.74, -0.03, 0.01), (-0.12, -0.03, 0.42)], 0.006, line))
    objs.append(tube("crease2", [(0.74, -0.03, 0.01), (0.12, -0.03, 0.42)], 0.006, line))
    wax = material("wax", (170, 38, 34), rough=0.3, spec=0.6, coat=0.4)
    seal = lathe(
        "seal",
        [
            (0.0, 0.0),
            (0.12, 0.0),
            (0.135, 0.02),
            (0.125, 0.045),
            (0.09, 0.055),
            (0.05, 0.045),
            (0.0, 0.05),
        ],
        steps=40,
    )
    seal.rotation_euler = (math.pi / 2, 0, 0)
    seal.location = (0, -0.04, 0.44)
    objs.append(give(smooth(seal, subdiv=1), wax))
    return group(objs, rotation=(0, math.radians(-7), 0), location=(0, 0, 0.1))


# ---------------------------------------------------------------- general food


def apple_mat(name):
    m = material(name, (176, 26, 22), rough=0.3, spec=0.55, coat=0.35)
    noise = node(m, "ShaderNodeTexNoise", Scale=1.0, Detail=5.0, Roughness=0.62)
    wire(m, coords(m, scale=(7, 7, 0.9)), noise.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            noise.outputs["Fac"],
            [(0.3, (120, 10, 16)), (0.5, (178, 22, 22)), (0.68, (214, 52, 30))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    return m


def small_apple(name, loc, size):
    prof = [
        (0.0, 0.11),
        (0.2, 0.03),
        (0.45, 0.14),
        (0.535, 0.44),
        (0.47, 0.73),
        (0.26, 0.88),
        (0.07, 0.8),
        (0.0, 0.73),
    ]
    o = smooth(lathe(name, prof, steps=48), subdiv=2)
    o.scale = (size, size, size)
    o.location = loc
    return o


def general_food():
    stage(azimuth=-20, elevation=24)
    wick = material("wicker", (184, 134, 76), rough=0.75, spec=0.25)
    w1 = node(
        wick,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=9.0,
        Distortion=0.0,
    )
    wire(wick, coords(wick, "Object"), w1.inputs["Vector"])
    node(wick, "ShaderNodeTexWave", _wave_type="RINGS", _rings_direction="Z", Scale=0.0)
    gradient = node(wick, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(wick, coords(wick, "Object"), gradient.inputs["Vector"])
    ang = math_node(wick, "FRACT", math_node(wick, "MULTIPLY", gradient.outputs["Fac"], 28.0))
    weave = math_node(
        wick,
        "MULTIPLY",
        w1.outputs["Fac"],
        math_node(
            wick,
            "ADD",
            math_node(
                wick,
                "MULTIPLY",
                math_node(wick, "ABSOLUTE", math_node(wick, "SUBTRACT", ang, 0.5)),
                1.2,
            ),
            0.4,
        ),
    )
    wire(
        wick,
        ramp(wick, weave, [(0.0, (120, 80, 40)), (0.45, (178, 128, 70)), (0.8, (214, 168, 104))]),
        bsdf(wick).inputs["Base Color"],
    )
    bump(wick, weave, strength=0.6, distance=0.02)
    basket = lathe(
        "basket", [(0.0, 0.0), (0.46, 0.0), (0.52, 0.04), (0.6, 0.36), (0.62, 0.42)], steps=64
    )
    basket.data.transform(Matrix.Diagonal((1.3, 1, 1, 1)))
    basket.modifiers.new("thick", "SOLIDIFY").thickness = 0.04
    objs = [give(smooth(basket), wick)]
    objs.append(give(torus("rim", (0, 0, 0.42), 0.62, 0.045, scale=(1.3, 1.0, 1.0)), wick))
    objs.append(
        tube(
            "handle",
            [(0, -0.6, 0.42), (0, -0.5, 0.86), (0, 0.0, 1.08), (0, 0.5, 0.86), (0, 0.6, 0.42)],
            0.04,
            wick,
        )
    )
    objs.append(give(loaf("bun", (-0.34, 0.1, 0.24), 0.62, (0, -0.25, 0.5)), crust("crust")))
    am = apple_mat("apple")
    objs.append(give(small_apple("a1", (0.3, -0.18, 0.28), 0.42), am))
    objs.append(give(small_apple("a2", (0.52, 0.12, 0.26), 0.4), am))
    cheese = material("cheese", (240, 198, 84), rough=0.5, spec=0.35)
    wedge = flat_shape("cheese", [(0.0, 0.0), (0.42, 0.0), (0.0, 0.22)], y=0.0, thickness=0.26)
    wedge.location = (0.0, 0.22, 0.32)
    wedge.rotation_euler = (0.15, -0.35, 0.6)
    bevel(wedge, 0.012, 2)
    objs.append(give(wedge, cheese))
    greens = material("greens", (86, 140, 52), rough=0.55, sheen=0.3)
    for k, (x, y, z) in enumerate(((-0.05, -0.28, 0.36), (0.12, -0.32, 0.34))):
        objs.append(give(sphere(f"leafy{k}", (x, y, z), 0.13, scale=(1.2, 0.9, 0.9)), greens))
    return objs


MODELS = {
    "apples": apple,
    "coal": coal,
    "logs": logs,
    "planks": planks,
    "fish": fish,
    "bread": bread,
    "milk": milk,
    "cattle": cattle,
    "mail": mail,
    "passengers": passengers,
    "general food": general_food,
}
