"""Crops and farm animals: the goods of the fields, orchards and pens."""

import itertools
import math
import random

import bmesh
import bpy
from lib import (
    bevel,
    blend,
    bsdf,
    bump,
    coords,
    cylinder,
    give,
    lathe,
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
from mathutils import Vector
from models import axis, group, leaf_mesh, maprange, math_node, mixc, torus


def sweep(name, points, radius, sides=12, profile=None, samples=40):
    """A tube along a smooth path through `points`, `radius(t)` wide at t from 0 to 1 and
    `profile(angle)` shaping its ring, capped at both ends."""
    pts = [Vector(p) for p in points]
    n = len(pts) - 1

    def at(t):
        f = t * n
        i = min(int(f), n - 1)
        u = f - i
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]
        return 0.5 * (
            2 * p1
            + (p2 - p0) * u
            + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
            + (3 * p1 - p0 - 3 * p2 + p3) * u * u * u
        )

    path = [at(k / samples) for k in range(samples + 1)]
    bm = bmesh.new()
    rings = []
    normal = None
    for k, c in enumerate(path):
        tan = (path[min(k + 1, samples)] - path[max(k - 1, 0)]).normalized()
        ref = (
            normal
            if normal is not None
            else (Vector((0, 0, 1)) if abs(tan.z) < 0.9 else Vector((1, 0, 0)))
        )
        normal = (ref - tan * ref.dot(tan)).normalized()
        side = tan.cross(normal)
        r = radius(k / samples)
        ring = []
        for j in range(sides):
            a = j / sides * math.tau
            s = profile(a) if profile else 1.0
            ring.append(bm.verts.new(c + (normal * math.cos(a) + side * math.sin(a)) * r * s))
        rings.append(ring)
    for a, b in itertools.pairwise(rings):
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    for ring, c in ((rings[0], path[0]), (rings[-1], path[-1])):
        mid = bm.verts.new(c)
        for j in range(sides):
            bm.faces.new((ring[j], ring[(j + 1) % sides], mid))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return smooth(mesh_object(name, bm))


def egg_profile(radius, height, wide=0.12, steps=24):
    out = []
    for k in range(steps + 1):
        a = k / steps * math.pi
        out.append(
            (radius * math.sin(a) * (1 + wide * math.cos(a)), height / 2 * (1 - math.cos(a)))
        )
    return out


def lumpy(obj, scale, strength, seed=0):
    tex = bpy.data.textures.new(f"{obj.name}_lumps", "CLOUDS")
    tex.noise_scale = scale
    tex.noise_depth = 2
    mod = obj.modifiers.new("lumps", "DISPLACE")
    mod.texture = tex
    mod.strength = strength
    mod.mid_level = 0.5
    mod.texture_coords = "OBJECT" if False else "LOCAL"
    if seed:
        for v in obj.data.vertices:
            v.co.x += seed * 0.0
    return obj


def speckled(m, base_stops, scale=4.0, detail=4.0, space="Object"):
    noise = node(m, "ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=0.6)
    wire(m, coords(m, space), noise.inputs["Vector"])
    col = ramp(m, noise.outputs["Fac"], base_stops)
    wire(m, col, bsdf(m).inputs["Base Color"])
    return noise, col


def eye(name, loc, radius):
    return give(sphere(name, loc, radius), material("eye", (18, 16, 16), rough=0.12, spec=0.9))


# ---------------------------------------------------------------- oranges


def orange_skin(name):
    m = material(name, (236, 128, 24), rough=0.42, spec=0.45, coat=0.15)
    noise = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=3.0)
    wire(m, coords(m), noise.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            noise.outputs["Fac"],
            [(0.3, (222, 106, 16)), (0.6, (240, 138, 28)), (0.8, (248, 160, 44))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    pores = node(m, "ShaderNodeTexVoronoi", Scale=70.0)
    wire(m, coords(m), pores.inputs["Vector"])
    bump(m, pores.outputs["Distance"], strength=0.18, distance=0.01)
    return m


def flesh(name):
    """A cut orange's face: juicy segments round a pale middle, white pith at the rim."""
    m = material(name, (246, 150, 40), rough=0.25, spec=0.6, sss=0.3)
    tc = node(m, "ShaderNodeTexCoord")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, tc.outputs["Object"], sep.inputs[0])
    ang = node(m, "ShaderNodeMath", _operation="ARCTAN2")
    wire(m, sep.outputs["Y"], ang.inputs[0])
    wire(m, sep.outputs["X"], ang.inputs[1])
    seg = math_node(m, "FRACT", math_node(m, "MULTIPLY", ang.outputs[0], 10 / math.tau))
    edge = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", seg, 0.5)), 0.42, 0.48)
    ln = node(m, "ShaderNodeVectorMath", _operation="LENGTH")
    comb = node(m, "ShaderNodeCombineXYZ")
    wire(m, sep.outputs["X"], comb.inputs["X"])
    wire(m, sep.outputs["Y"], comb.inputs["Y"])
    wire(m, comb.outputs[0], ln.inputs[0])
    r = ln.outputs["Value"]
    pith = maprange(m, r, 0.43, 0.47)
    core = maprange(m, r, 0.08, 0.04)
    juice = node(m, "ShaderNodeTexNoise", Scale=30.0, Detail=2.0)
    wire(m, coords(m, scale=(1, 1, 1)), juice.inputs["Vector"])
    col = ramp(m, juice.outputs["Fac"], [(0.3, (240, 132, 30)), (0.7, (252, 172, 60))])
    white = (250, 238, 214)
    col = mixc(m, math_node(m, "MAXIMUM", math_node(m, "MAXIMUM", edge, pith), core), col, white)
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MAXIMUM", edge, pith), strength=0.3, distance=0.02)
    return m


def oranges():
    stage(azimuth=-24, elevation=22)
    whole = smooth(lathe("orange", egg_profile(0.5, 0.92, wide=0.0), steps=64), subdiv=1)
    whole.location = (0.25, 0.25, 0)
    give(whole, orange_skin("skin"))
    objs = [whole]
    calyx = material("calyx", (96, 112, 48), rough=0.6)
    objs.append(give(sphere("calyx", (0.25, 0.25, 0.915), 0.06, scale=(1, 1, 0.4)), calyx))
    objs.append(
        tube(
            "stem",
            [(0.25, 0.25, 0.92), (0.26, 0.25, 1.0), (0.3, 0.26, 1.05)],
            0.018,
            material("stem", (92, 82, 40), rough=0.7),
        )
    )
    leaf = leaf_mesh("leaf", 0.55, 0.2, fold=0.3, curl=0.3)
    leaf.location = (0.28, 0.25, 0.99)
    leaf.rotation_euler = (0.2, -0.25, math.radians(150))
    lm = material("leaf", (52, 112, 40), rough=0.3, spec=0.5, coat=0.3)
    give(leaf, lm)
    objs.append(leaf)
    half = lathe(
        "half",
        [(0.0, 0.0)] + [p for p in egg_profile(0.48, 0.92, wide=0.0)[:13]] + [(0.0, 0.46)],
        steps=64,
    )
    smooth(half)
    half.data.materials.append(orange_skin("halfskin"))
    half.data.materials.append(flesh("flesh"))
    for p in half.data.polygons:
        p.material_index = 1 if p.normal.z > 0.95 and p.center.z > 0.4 else 0
    half.rotation_euler = (math.radians(64), 0, math.radians(-24))
    half.location = (-0.4, -0.45, 0.42)
    objs.append(half)
    return objs


# ---------------------------------------------------------------- bananas


def banana_mat(name):
    m = material(name, (238, 202, 60), rough=0.42, spec=0.4)
    tc = node(m, "ShaderNodeTexCoord")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, tc.outputs["Generated"], sep.inputs[0])
    x = sep.outputs["X"]
    speck = node(m, "ShaderNodeTexNoise", Scale=22.0, Detail=2.0)
    wire(m, coords(m), speck.inputs["Vector"])
    base = ramp(
        m,
        speck.outputs["Fac"],
        [
            (0.3, (232, 190, 46)),
            (0.62, (244, 210, 72)),
            (0.7, (150, 110, 40)),
            (0.72, (240, 204, 64)),
        ],
    )
    green = maprange(m, x, 0.22, 0.08)
    base = mixc(m, green, base, (150, 164, 52))
    tip = maprange(m, x, 0.93, 0.98)
    base = mixc(m, tip, base, (70, 50, 30))
    stem = maprange(m, x, 0.07, 0.04)
    base = mixc(m, stem, base, (104, 96, 48))
    wire(m, base, bsdf(m).inputs["Base Color"])
    return m


def banana(name, length=1.25, thick=0.13, bend=0.28):
    def radius(t):
        if t < 0.1:
            return thick * (0.32 + 0.1 * t / 0.1)
        if t < 0.24:
            u = (t - 0.1) / 0.14
            return thick * (0.42 + 0.58 * math.sin(u * math.pi / 2))
        if t > 0.86:
            u = (t - 0.86) / 0.14
            return thick * max(0.12, math.cos(u * math.pi / 2)) ** 0.8
        return thick

    pts = [
        (0, 0, 0),
        (length * 0.28, 0, -bend * 0.3),
        (length * 0.6, 0, -bend * 0.32),
        (length * 0.88, 0, -bend * 0.02),
        (length, 0, bend * 0.35),
    ]
    return sweep(
        name, pts, radius, sides=10, profile=lambda a: 1 - 0.06 * math.cos(5 * a), samples=48
    )


def bananas():
    stage(azimuth=-20, elevation=26)
    objs = []
    crown = material("crown", (96, 80, 44), rough=0.7)
    for k, (fan, lift) in enumerate(((-0.62, 0.0), (-0.22, 0.1), (0.2, 0.12), (0.6, 0.02))):
        b = banana(f"banana{k}", length=1.35 - abs(fan) * 0.18, thick=0.13, bend=0.5)
        b.rotation_euler = (0.0, -0.12 - lift * 0.6, fan)
        b.location = (-0.62, fan * 0.08, 0.36 + lift)
        objs.append(give(b, banana_mat(f"banana{k}")))
    objs.append(
        give(
            cylinder(
                "stalk",
                0.075,
                0.26,
                (-0.74, 0.0, 0.42),
                rotation=(0, math.pi / 2 + 0.3, 0),
                segments=16,
                radius2=0.055,
            ),
            crown,
        )
    )
    return group(objs, rotation=(0, 0, math.radians(-8)), location=(0, 0, 0))


# ---------------------------------------------------------------- grapes


def grape_mat(name):
    m = material(name, (72, 34, 86), rough=0.32, spec=0.55, sheen=0.9, coat=0.2, sss=0.15)
    b = bsdf(m)
    b.inputs["Sheen Tint"].default_value = (0.75, 0.72, 0.85, 1)
    b.inputs["Sheen Roughness"].default_value = 0.35
    noise = node(m, "ShaderNodeTexNoise", Scale=2.5, Detail=2.0)
    wire(m, coords(m, "Generated"), noise.inputs["Vector"])
    wire(
        m,
        ramp(m, noise.outputs["Fac"], [(0.35, (58, 24, 70)), (0.65, (96, 48, 108))]),
        b.inputs["Base Color"],
    )
    return m


def grapes():
    stage(azimuth=-14, elevation=18)
    rnd = random.Random(7)
    m = grape_mat("grape")
    objs = []
    rows = [
        (1.32, 5, 0.34),
        (1.14, 7, 0.36),
        (0.96, 7, 0.32),
        (0.78, 6, 0.27),
        (0.6, 5, 0.21),
        (0.43, 4, 0.14),
        (0.27, 2, 0.08),
        (0.13, 1, 0.0),
    ]
    for k, (z, count, ring) in enumerate(rows):
        for j in range(count):
            a = j / count * math.tau + k * 0.7
            r = 0.11 + rnd.uniform(-0.008, 0.008)
            loc = (
                math.cos(a) * ring,
                math.sin(a) * ring * 0.75 - 0.02,
                z + rnd.uniform(-0.03, 0.03),
            )
            objs.append(
                give(sphere(f"g{k}_{j}", loc, r, scale=(1, 1, 1.12), segments=24, rings=12), m)
            )
        if count > 2:
            objs.append(
                give(
                    sphere(
                        f"gfront{k}",
                        (rnd.uniform(-0.06, 0.06), -ring * 0.3 - 0.1, z + 0.04),
                        0.105,
                        scale=(1, 1, 1.1),
                        segments=24,
                        rings=12,
                    ),
                    m,
                )
            )
    stem = material("stem", (110, 88, 52), rough=0.7)
    objs.append(
        tube(
            "stem",
            [(0.0, 0.0, 1.3), (0.02, 0.0, 1.5), (0.1, 0.02, 1.62), (0.2, 0.02, 1.66)],
            0.03,
            stem,
            taper=(1.0, 0.7),
        )
    )
    leaf = vine_leaf("leaf")
    leaf.location = (0.12, 0.08, 1.5)
    leaf.rotation_euler = (math.radians(-70), 0.0, math.radians(-25))
    objs.append(leaf)
    return objs


def vine_leaf(name, size=0.55):
    """A five-lobed vine leaf, slightly cupped."""
    bm = bmesh.new()
    pts = []
    for k in range(60):
        a = k / 60 * math.tau
        lobes = 0.78 + 0.22 * math.cos(5 * (a - math.pi / 2)) ** 2
        notch = 1.0 - 0.35 * max(0.0, math.cos(a + math.pi / 2)) ** 12
        r = size * lobes * notch
        pts.append((math.cos(a) * r, math.sin(a) * r + size * 0.55))
    centre = bm.verts.new((0, 0, size * 0.55))
    ring = [bm.verts.new((x, 0.0, y + 0.0)) for x, y in pts]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=False):
        bm.faces.new((centre, a, b))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        d = (Vector((v.co.x, v.co.z - size * 0.55))).length
        v.co.y = 0.25 * d * d / size
    leaf = mesh_object(name, bm)
    leaf.modifiers.new("thick", "SOLIDIFY").thickness = 0.012
    smooth(leaf)
    m = material(name, (70, 120, 42), rough=0.45, spec=0.35, sheen=0.2)
    noise = node(m, "ShaderNodeTexNoise", Scale=4.0, Detail=3.0)
    wire(m, coords(m), noise.inputs["Vector"])
    wire(
        m,
        ramp(m, noise.outputs["Fac"], [(0.35, (58, 104, 34)), (0.65, (96, 142, 52))]),
        bsdf(m).inputs["Base Color"],
    )
    return give(leaf, m)


# ---------------------------------------------------------------- potatoes


def potato_mat(name):
    m = material(name, (196, 156, 104), rough=0.78, spec=0.25)
    noise = node(m, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0, Roughness=0.65)
    wire(m, coords(m), noise.inputs["Vector"])
    col = ramp(
        m,
        noise.outputs["Fac"],
        [(0.3, (160, 118, 72)), (0.5, (198, 160, 106)), (0.7, (216, 182, 128))],
    )
    eyes = node(m, "ShaderNodeTexVoronoi", Scale=3.2, _feature="F1")
    wire(m, coords(m), eyes.inputs["Vector"])
    pit = maprange(m, eyes.outputs["Distance"], 0.08, 0.02)
    col = mixc(m, pit, col, (118, 84, 50))
    dirt = node(m, "ShaderNodeTexNoise", Scale=14.0, Detail=2.0)
    wire(m, coords(m), dirt.inputs["Vector"])
    col = mixc(m, maprange(m, dirt.outputs["Fac"], 0.6, 0.72), col, (130, 98, 64))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "SUBTRACT", noise.outputs["Fac"], pit), strength=0.35, distance=0.03)
    return m


def potato(name, loc, size, seed, rotation=(0, 0, 0)):
    o = sphere(name, (0, 0, 0), 1.0, scale=(1, 1, 1), segments=48, rings=24)
    rnd = random.Random(seed)
    a, b, c = rnd.uniform(0.9, 1.1), rnd.uniform(0.62, 0.72), rnd.uniform(0.52, 0.6)
    for v in o.data.vertices:
        p = v.co
        wob = (
            1
            + 0.07 * math.sin(3 * p.x + seed) * math.cos(2 * p.y + seed * 0.5)
            + 0.05 * math.sin(5 * p.z + seed * 1.7)
        )
        v.co = Vector((p.x * a, p.y * b, p.z * c)) * wob * size
    o.location = loc
    o.rotation_euler = rotation
    return o


def potatoes():
    stage(azimuth=-22, elevation=26)
    objs = []
    for k, (loc, size, rot) in enumerate(
        (
            ((-0.38, 0.18, 0.3), 0.5, (0.1, 0.0, 0.4)),
            ((0.42, 0.25, 0.28), 0.46, (0.0, 0.15, -0.5)),
            ((0.02, -0.32, 0.27), 0.44, (0.0, -0.1, 0.15)),
        )
    ):
        objs.append(give(potato(f"potato{k}", loc, size, k * 5 + 2, rot), potato_mat(f"potato{k}")))
    return objs


# ---------------------------------------------------------------- pigs


PIG = (240, 178, 168)


def pig_mat(name):
    m = material(name, PIG, rough=0.6, spec=0.3, sss=0.25, sheen=0.25)
    noise = node(m, "ShaderNodeTexNoise", Scale=2.5, Detail=3.0)
    wire(m, coords(m), noise.inputs["Vector"])
    col = ramp(m, noise.outputs["Fac"], [(0.35, (226, 158, 150)), (0.65, (246, 190, 178))])
    z = axis(m, "Z")
    col = mixc(m, maprange(m, z, 0.5, 0.25), col, (210, 140, 132))
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def pig_parts(dx=0.0, dy=0.0, s=1.0):
    def P(x, y, z):
        return (dx + x * s, dy + y * s, (z - 0.07 if z > 0.1 else z) * s)

    def leg(name, x, y):
        return cylinder(
            name,
            0.1 * s,
            0.42 * s,
            (dx + x * s, dy + y * s, 0.21 * s),
            segments=20,
            radius2=0.08 * s,
        )

    return [
        sphere("body", P(0.05, 0, 0.62), 0.8 * s, scale=(1.0, 0.56, 0.54)),
        sphere("rump", P(0.5, 0, 0.6), 0.42 * s, scale=(1.0, 0.98, 1.0)),
        sphere("ham_l", P(0.48, 0.18, 0.48), 0.24 * s, scale=(1.0, 0.8, 1.2)),
        sphere("ham_r", P(0.48, -0.18, 0.48), 0.24 * s, scale=(1.0, 0.8, 1.2)),
        sphere("shoulder", P(-0.42, 0, 0.62), 0.4 * s, scale=(1.0, 0.98, 1.0)),
        sphere("head", P(-0.78, 0, 0.66), 0.27 * s, scale=(1.15, 0.95, 0.95)),
        sphere("jowl", P(-0.76, 0, 0.53), 0.2 * s, scale=(1.1, 1.1, 0.9)),
        cylinder(
            "snout",
            0.12 * s,
            0.22 * s,
            P(-1.02, 0, 0.6),
            rotation=(0, math.pi / 2, 0),
            segments=24,
            radius2=0.1 * s,
        ),
        leg("leg1", -0.42, 0.2),
        leg("leg2", -0.42, -0.2),
        leg("leg3", 0.46, 0.2),
        leg("leg4", 0.46, -0.2),
    ]


def pig_details(dx=0.0, dy=0.0, s=1.0):
    def P(x, y, z):
        return (dx + x * s, dy + y * s, (z - 0.07 if z > 0.1 else z) * s)

    m = pig_mat("pigdetail")
    disc = material("snoutdisc", (222, 140, 136), rough=0.45, spec=0.35, sss=0.2)
    dark = material("nostril", (120, 60, 60), rough=0.5)
    hoof = material("trotter", (110, 84, 80), rough=0.5)
    objs = []
    objs.append(
        give(
            cylinder(
                "disc",
                0.1 * s,
                0.03 * s,
                P(-1.13, 0, 0.6),
                rotation=(0, math.pi / 2, 0),
                segments=32,
            ),
            disc,
        )
    )
    for side in (-1, 1):
        objs.append(
            give(
                sphere("nostril", P(-1.146, side * 0.04, 0.6), 0.022 * s, scale=(0.4, 0.8, 1.2)),
                dark,
            )
        )
        ear = sphere(
            "ear",
            P(-0.84, side * 0.17, 0.9),
            0.18 * s,
            scale=(1.0, 0.75, 0.2),
            rotation=(side * 0.5, 0.75, side * 0.35),
        )
        objs.append(give(ear, m))
        objs.append(eye("eye", P(-0.95, side * 0.15, 0.76), 0.036 * s))
    for x in (-0.42, 0.46):
        for y in (0.2, -0.2):
            objs.append(
                give(cylinder("trotter", 0.09 * s, 0.07 * s, P(x, y, 0.035), segments=20), hoof)
            )
    curl = [
        P(0.88, 0, 0.82),
        P(0.98, 0, 0.88),
        P(1.04, 0.05, 0.8),
        P(0.98, 0.06, 0.74),
        P(0.94, 0.0, 0.8),
        P(1.0, -0.03, 0.86),
    ]
    objs.append(tube("tail", curl, 0.022 * s, m))
    return objs


def pig(dx=0.0, dy=0.0, s=1.0):
    body = blend(pig_parts(dx, dy, s), "pig", voxel=0.016 * s, smooth_iters=24, factor=0.8)
    give(body, pig_mat("pig"))
    return [body] + pig_details(dx, dy, s)


def pigs():
    stage(azimuth=-30, elevation=16)
    return pig()


# ---------------------------------------------------------------- chickens


def hen_mat(name):
    m = material(name, (240, 236, 226), rough=0.7, spec=0.3, sheen=0.5)
    feathers = node(m, "ShaderNodeTexVoronoi", Scale=14.0)
    wire(m, coords(m, scale=(1, 1.4, 1.4)), feathers.inputs["Vector"])
    col = ramp(
        m,
        feathers.outputs["Distance"],
        [(0.0, (248, 246, 238)), (0.6, (230, 226, 214)), (1.0, (196, 190, 178))],
    )
    z = axis(m, "Z")
    x = axis(m, "X")
    neck = math_node(m, "MULTIPLY", maprange(m, z, 0.78, 0.98), maprange(m, x, -0.05, -0.25))
    col = mixc(m, neck, col, (252, 250, 244))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, feathers.outputs["Distance"], strength=0.25, distance=0.02)
    return m


def hen(dx=0.0, dy=0.0, s=1.0):
    def P(x, y, z):
        return (dx + x * s, dy + y * s, z * s)

    parts = [
        sphere("body", P(0.02, 0, 0.62), 0.42 * s, scale=(1.18, 0.86, 0.86)),
        sphere("breast", P(-0.22, 0, 0.6), 0.3 * s, scale=(1.0, 0.95, 1.05)),
        sphere("back", P(0.3, 0, 0.78), 0.26 * s, scale=(1.1, 0.8, 0.9), rotation=(0, -0.6, 0)),
        sphere("tail", P(0.48, 0, 0.98), 0.2 * s, scale=(0.55, 0.42, 1.3), rotation=(0, -0.45, 0)),
        sphere("neck", P(-0.32, 0, 0.92), 0.17 * s, scale=(1.0, 0.95, 1.4), rotation=(0, -0.3, 0)),
        sphere("head", P(-0.38, 0, 1.12), 0.135 * s, scale=(1.1, 0.95, 1.0)),
    ]
    body = blend(parts, "hen", voxel=0.012 * s, smooth_iters=10, factor=0.7)
    give(body, hen_mat("hen"))
    red = material("comb", (206, 36, 30), rough=0.45, spec=0.4, sss=0.2)
    yellow = material("beak", (230, 176, 60), rough=0.45, spec=0.4)
    dark = material("tailfeather", (74, 44, 26), rough=0.45, spec=0.5, sheen=0.5)
    objs = [body]
    for k, (x, z, r) in enumerate(
        ((-0.48, 1.24, 0.05), (-0.41, 1.28, 0.058), (-0.33, 1.27, 0.052), (-0.27, 1.22, 0.042))
    ):
        objs.append(give(sphere(f"comb{k}", P(x, 0, z), r * s, scale=(0.9, 0.5, 1.2)), red))
    objs.append(give(sphere("wattle", P(-0.49, 0, 1.0), 0.05 * s, scale=(0.8, 0.6, 1.3)), red))
    objs.append(
        give(
            cylinder(
                "beak",
                0.045 * s,
                0.12 * s,
                P(-0.535, 0, 1.1),
                rotation=(0, -math.pi / 2 - 0.25, 0),
                segments=16,
                radius2=0.004 * s,
            ),
            yellow,
        )
    )
    for side in (-1, 1):
        objs.append(
            give(
                sphere("ring", P(-0.44, side * 0.1, 1.15), 0.028 * s, scale=(0.6, 0.5, 1.0)), yellow
            )
        )
        objs.append(eye("eye", P(-0.446, side * 0.112, 1.15), 0.018 * s))
        objs.append(
            give(
                sphere(
                    "wing",
                    P(0.05, side * 0.3, 0.68),
                    0.28 * s,
                    scale=(1.2, 0.25, 0.7),
                    rotation=(0, -0.25, 0),
                ),
                hen_mat("wing"),
            )
        )
        leg = [P(0.02, side * 0.12, 0.32), P(0.0, side * 0.12, 0.16), P(-0.02, side * 0.12, 0.02)]
        objs.append(tube("leg", leg, 0.028 * s, yellow))
        for toe in (-0.5, 0.0, 0.5):
            objs.append(
                tube(
                    "toe",
                    [
                        P(-0.02, side * 0.12, 0.015),
                        P(-0.02 - 0.11 * math.cos(toe), side * 0.12 + 0.11 * math.sin(toe), 0.01),
                    ],
                    0.015 * s,
                    yellow,
                )
            )
    flat = lambda a: 1 / math.sqrt(math.cos(a) ** 2 + (math.sin(a) / 0.22) ** 2)
    for k, (y, rise, reach) in enumerate(
        ((-0.06, 0.32, 0.26), (0.06, 0.38, 0.3), (0.0, 0.44, 0.22))
    ):
        pts = [
            P(0.42, y, 0.92),
            P(0.5 + reach * 0.4, y, 0.98 + rise),
            P(0.56 + reach, y, 1.0 + rise * 0.8),
        ]
        f = sweep(
            f"plume{k}",
            pts,
            lambda t: 0.075 * s * math.sin(math.pi * min(0.999, 0.15 + t * 0.85)) ** 0.6,
            sides=12,
            profile=flat,
            samples=24,
        )
        objs.append(give(f, dark))
    return objs


def chickens():
    stage(azimuth=-30, elevation=14)
    return hen()


# ---------------------------------------------------------------- sheep


def fleece_mat(name):
    m = material(name, (236, 230, 214), rough=0.9, spec=0.2, sheen=1.0)
    bsdf(m).inputs["Sheen Roughness"].default_value = 0.6
    curls = node(m, "ShaderNodeTexVoronoi", Scale=16.0, _feature="SMOOTH_F1")
    wire(m, coords(m), curls.inputs["Vector"])
    col = ramp(
        m,
        curls.outputs["Distance"],
        [(0.0, (244, 240, 228)), (0.7, (222, 212, 192)), (1.0, (196, 184, 160))],
    )
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, curls.outputs["Distance"], strength=0.6, distance=0.03)
    return m


def sheep_body(dx=0.0, dy=0.0, s=1.0):
    def P(x, y, z):
        return (dx + x * s, dy + y * s, z * s)

    parts = [
        sphere("fleece", P(0.05, 0, 0.8), 0.64 * s, scale=(1.18, 0.84, 0.72)),
        sphere("rump", P(0.5, 0, 0.8), 0.4 * s),
        sphere("chest", P(-0.44, 0, 0.82), 0.4 * s),
        sphere("crown", P(-0.64, 0, 1.08), 0.21 * s),
    ]
    body = blend(parts, "sheep", voxel=0.018 * s, smooth_iters=6, factor=0.6)
    tex = bpy.data.textures.new("tufts", "VORONOI")
    tex.noise_scale = 0.09 * s
    mod = body.modifiers.new("tufts", "DISPLACE")
    mod.texture = tex
    mod.strength = -0.05 * s
    mod.texture_coords = "LOCAL"
    give(body, fleece_mat("fleece"))
    face = material("face", (44, 38, 36), rough=0.55, spec=0.35, sheen=0.4)
    hoof = material("hoof", (26, 24, 24), rough=0.4, spec=0.5)
    objs = [body]
    head = blend(
        [
            sphere("skull", P(-0.8, 0, 1.04), 0.2 * s, scale=(1.15, 0.82, 0.95)),
            sphere(
                "muzzle", P(-1.0, 0, 0.88), 0.13 * s, scale=(1.55, 0.7, 0.8), rotation=(0, 0.8, 0)
            ),
            sphere("cheek", P(-0.86, 0, 0.95), 0.15 * s, scale=(1.0, 0.85, 0.9)),
        ],
        "head",
        voxel=0.01 * s,
        smooth_iters=8,
        factor=0.7,
    )
    objs.append(give(head, face))
    objs.append(
        give(
            sphere("topknot", P(-0.74, 0, 1.2), 0.12 * s, scale=(1.1, 1.0, 0.7)),
            body.data.materials[0],
        )
    )
    iris = material("sheepeye", (196, 176, 128), rough=0.2, spec=0.7)
    for side in (-1, 1):
        ear = sphere(
            "ear",
            P(-0.74, side * 0.24, 1.06),
            0.12 * s,
            scale=(0.42, 1.5, 0.22),
            rotation=(side * 0.55, 0, side * 0.3),
        )
        objs.append(give(ear, face))
        objs.append(give(sphere("eye", P(-0.93, side * 0.125, 1.04), 0.026 * s), iris))
        objs.append(eye("pupil", P(-0.945, side * 0.135, 1.04), 0.014 * s))
        for x in (-0.4, 0.42):
            leg = cylinder(
                "leg", 0.062 * s, 0.42 * s, P(x, side * 0.2, 0.27), segments=16, radius2=0.042 * s
            )
            objs.append(give(leg, face))
            objs.append(
                give(sphere("knee", P(x, side * 0.2, 0.22), 0.05 * s, scale=(1, 1, 1.3)), face)
            )
            objs.append(
                give(
                    cylinder(
                        "hoof", 0.05 * s, 0.07 * s, P(x - 0.01, side * 0.2, 0.035), segments=16
                    ),
                    hoof,
                )
            )
    return objs


def sheep():
    stage(azimuth=-30, elevation=16)
    return sheep_body()


# ---------------------------------------------------------------- eggs


def egg_mat(name, color):
    m = material(name, color, rough=0.5, spec=0.35, sss=0.05)
    speck = node(m, "ShaderNodeTexNoise", Scale=40.0, Detail=2.0)
    wire(m, coords(m), speck.inputs["Vector"])
    dark = tuple(int(c * 0.86) for c in color)
    wire(
        m,
        ramp(m, speck.outputs["Fac"], [(0.45, color), (0.68, color), (0.72, dark)]),
        bsdf(m).inputs["Base Color"],
    )
    return m


def straw_mat(name):
    m = material(name, (196, 158, 92), rough=0.8, spec=0.2)
    wave = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="X",
        Scale=30.0,
        Distortion=8.0,
        Detail=3.0,
    )
    wire(m, coords(m), wave.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            wave.outputs["Fac"],
            [(0.0, (140, 104, 56)), (0.5, (204, 166, 98)), (1.0, (232, 202, 136))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, wave.outputs["Fac"], strength=0.6, distance=0.02)
    return m


def twig_mat(name, color):
    m = material(name, color, rough=0.75, spec=0.25)
    noise = node(m, "ShaderNodeTexNoise", Scale=30.0, Detail=2.0)
    wire(m, coords(m), noise.inputs["Vector"])
    dark = tuple(int(c * 0.7) for c in color)
    wire(
        m, ramp(m, noise.outputs["Fac"], [(0.3, dark), (0.7, color)]), bsdf(m).inputs["Base Color"]
    )
    return m


def eggs():
    stage(azimuth=-20, elevation=30)
    objs = []
    base = torus("nest", (0, 0, 0.17), 0.6, 0.19, scale=(1.0, 1.0, 0.85))
    objs.append(give(base, twig_mat("nestbase", (110, 80, 46))))
    objs.append(
        give(sphere("bed", (0, 0, 0.1), 0.62, scale=(1, 1, 0.16)), twig_mat("bed", (150, 112, 62)))
    )
    mats = [
        twig_mat(f"twig{k}", c)
        for k, c in enumerate(((196, 160, 96), (150, 108, 60), (214, 184, 120), (120, 86, 50)))
    ]
    rnd = random.Random(3)
    for k in range(150):
        a = rnd.uniform(0, math.tau)
        b = rnd.uniform(-1.3, 2.4)
        R, r = 0.6, 0.2
        c = Vector(
            (
                math.cos(a) * (R + r * math.cos(b)),
                math.sin(a) * (R + r * math.cos(b)) * 1.0,
                0.17 + r * math.sin(b) * 0.85,
            )
        )
        t = Vector((-math.sin(a), math.cos(a), rnd.uniform(-0.25, 0.25))).normalized()
        n = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))).normalized()
        half = rnd.uniform(0.16, 0.3)
        pts = [(c - t * half + n * 0.01)[:], (c + n * 0.03)[:], (c + t * half + n * 0.01)[:]]
        objs.append(tube(f"twig{k}", pts, rnd.uniform(0.011, 0.017), mats[k % 4]))
    for k, (loc, color, rot) in enumerate(
        (
            ((-0.18, 0.12, 0.12), (204, 146, 98), (0.3, -0.5, 0.3)),
            ((0.22, 0.14, 0.12), (244, 236, 222), (-0.2, 0.55, -0.2)),
            ((0.0, -0.16, 0.12), (220, 170, 120), (0.0, -0.15, 0.0)),
        )
    ):
        e = smooth(lathe(f"egg{k}", egg_profile(0.2, 0.56, wide=0.14), steps=48), subdiv=1)
        e.location = loc
        e.rotation_euler = rot
        objs.append(give(e, egg_mat(f"egg{k}", color)))
    return objs


# ---------------------------------------------------------------- wheat


def wheat_ear(grains_bm, chaff, top, d, size, rows=9, rnd=None):
    side = d.cross(Vector((0, 1, 0)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    depth = d.cross(side).normalized()
    for j in range(rows):
        base = top + d * (j * size * 1.25)
        k = size * (1 - 0.05 * j)
        for sgn in (-1, 1):
            off = side * sgn * k * 0.85 + d * (0.4 * k if sgn > 0 else 0)
            for dep in (-0.45, 0.45):
                c = base + off + depth * dep * k
                ellipsoid_into(
                    grains_bm, c, (d * 1.0 + side * sgn * 0.45).normalized(), k * 0.62, 1.7
                )
                if rnd is not None and rnd.random() < 0.5:
                    tip = c + (d + side * sgn * 0.3).normalized() * size * 3.2
                    sp = chaff.splines.new("POLY")
                    sp.points.add(1)
                    sp.points[0].co = (*c, 1)
                    sp.points[1].co = (*tip, 1)
    ellipsoid_into(grains_bm, top + d * (rows * size * 1.25), d, size * 0.55, 1.6)


def ellipsoid_into(bm, center, direction, radius, elong):
    from mathutils import Matrix

    rot = Vector(direction).to_track_quat("Z", "Y").to_matrix().to_4x4()
    mat = Matrix.Translation(center) @ rot @ Matrix.Diagonal((1, 1, elong, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=radius, matrix=mat)


def wheat():
    stage(azimuth=-10, elevation=12)
    rnd = random.Random(11)
    straw = material("straw", (222, 186, 108), rough=0.5, spec=0.35)
    gm = material("grain", (224, 166, 70), rough=0.42, spec=0.45)
    noise = node(gm, "ShaderNodeTexNoise", Scale=4.0, Detail=2.0)
    wire(gm, coords(gm), noise.inputs["Vector"])
    wire(
        gm,
        ramp(gm, noise.outputs["Fac"], [(0.3, (206, 146, 52)), (0.7, (238, 190, 92))]),
        bsdf(gm).inputs["Base Color"],
    )
    awns_m = material("awn", (230, 200, 130), rough=0.5)
    objs = []
    grains = bmesh.new()
    awns = bpy.data.curves.new("awns", "CURVE")
    awns.dimensions = "3D"
    awns.bevel_depth = 0.004
    awns.materials.append(awns_m)
    n = 13
    for k in range(n):
        spread = (k - (n - 1) / 2) / ((n - 1) / 2)
        y = rnd.uniform(-0.06, 0.06)
        top = Vector(
            (
                spread * 0.5 + rnd.uniform(-0.03, 0.03),
                y * 2.0,
                1.12 - spread * spread * 0.2 + rnd.uniform(-0.05, 0.05),
            )
        )
        mid = Vector((spread * 0.06, y, 0.45))
        bottom = Vector((spread * 0.2, y * 2, 0.0))
        objs.append(
            tube(
                f"stalk{k}",
                [bottom[:], mid[:], ((mid + top) / 2 + Vector((spread * 0.04, 0, 0)))[:], top[:]],
                0.017,
                straw,
            )
        )
        d = (top - (mid + top) / 2).normalized()
        wheat_ear(grains, awns, top, d, 0.045, rows=8, rnd=rnd)
    g = mesh_object("grains", grains)
    objs.append(give(smooth(g), gm))
    awn_obj = bpy.data.objects.new("awns", awns)
    bpy.context.scene.collection.objects.link(awn_obj)
    objs.append(awn_obj)
    objs.append(
        give(
            torus("band", (0, 0, 0.42), 0.1, 0.04, scale=(1.0, 0.9, 1.3)),
            material("twine", (150, 60, 40), rough=0.7),
        )
    )
    return objs


# ---------------------------------------------------------------- cotton


def boll(name, loc, size):
    lobes = []
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        lobes.append(
            sphere(
                f"{name}l{k}",
                (
                    loc[0] + math.cos(a) * 0.17 * size,
                    loc[1] + math.sin(a) * 0.17 * size,
                    loc[2] + 0.12 * size,
                ),
                0.22 * size,
            )
        )
    lobes.append(sphere(f"{name}top", (loc[0], loc[1], loc[2] + 0.26 * size), 0.2 * size))
    fluff = blend(lobes, name, voxel=0.012 * size, smooth_iters=6, factor=0.6)
    lumpy(fluff, 0.05 * size, 0.05 * size)
    m = material(name, (246, 244, 238), rough=0.95, spec=0.15, sheen=1.0, sss=0.2)
    noise = node(m, "ShaderNodeTexNoise", Scale=12.0, Detail=6.0)
    wire(m, coords(m), noise.inputs["Vector"])
    wire(
        m,
        ramp(m, noise.outputs["Fac"], [(0.35, (226, 222, 212)), (0.65, (250, 248, 244))]),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, noise.outputs["Fac"], strength=0.5, distance=0.02)
    give(fluff, m)
    bract = material(f"{name}bract", (84, 56, 34), rough=0.6, spec=0.4)
    objs = [fluff]
    for k in range(5):
        a = k / 5 * math.tau
        sep = sphere(
            f"{name}s{k}",
            (
                loc[0] + math.cos(a) * 0.26 * size,
                loc[1] + math.sin(a) * 0.26 * size,
                loc[2] - 0.04 * size,
            ),
            0.2 * size,
            scale=(1.5, 0.6, 0.16),
            rotation=(0, -0.7, a),
        )
        objs.append(give(sep, bract))
    return objs


def cotton():
    stage(azimuth=-18, elevation=20)
    twig = material("twig", (92, 64, 40), rough=0.75)
    objs = []
    objs.append(
        tube(
            "branch",
            [(-0.7, 0.1, 0.0), (-0.3, 0.05, 0.3), (0.05, 0.0, 0.52), (0.35, 0.05, 0.62)],
            0.035,
            twig,
            taper=(1.2, 0.7),
        )
    )
    objs.append(
        tube("twig1", [(-0.3, 0.05, 0.3), (-0.45, 0.1, 0.62), (-0.48, 0.12, 0.8)], 0.025, twig)
    )
    objs += boll("boll1", (0.32, 0.0, 0.62), 1.6)
    objs += boll("boll2", (-0.5, 0.15, 0.82), 1.1)
    for k, (loc, rot) in enumerate(
        (((-0.05, -0.1, 0.48), (0.4, 0.2, 2.2)), ((-0.25, 0.15, 0.3), (-0.3, 0.3, 3.9)))
    ):
        lf = leaf_mesh(f"leaf{k}", 0.4, 0.17)
        lf.location = loc
        lf.rotation_euler = rot
        objs.append(give(lf, material("cleaf", (82, 118, 52), rough=0.5, sheen=0.2)))
    return objs


# ---------------------------------------------------------------- flax


def flower(name, loc, size, petal, centre, facing=(0.0, -0.6, 1.0)):
    """Five petals round a middle, opening towards `facing`."""
    n = Vector(facing).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    base = Vector(loc)
    objs = []
    for k in range(5):
        a = k / 5 * math.tau
        d = u * math.cos(a) + w * math.sin(a)
        c = base + d * size * 0.5 + n * size * 0.08
        p = sphere(
            f"{name}p{k}", (0, 0, 0), size * 0.5, scale=(1.0, 0.72, 0.16), segments=16, rings=8
        )
        d.to_track_quat("X", "Z").to_matrix()
        tilt = d.cross(n).normalized()
        from mathutils import Matrix

        rot = Matrix.Rotation(-0.25, 3, tilt) @ _basis(d, n)
        p.matrix_world = (
            Matrix.Translation(c) @ rot.to_4x4() @ Matrix.Diagonal((1.0, 0.72, 0.16, 1.0))
        )
        p.scale = (1.0, 0.72, 0.16)
        objs.append(give(p, petal))
    objs.append(
        give(
            sphere(f"{name}c", (base + n * size * 0.12)[:], size * 0.2, segments=12, rings=6),
            centre,
        )
    )
    return objs


def _basis(x, z):
    """A rotation taking X to `x` and Z to `z` (made square)."""
    from mathutils import Matrix

    x = x.normalized()
    y = z.cross(x).normalized()
    z2 = x.cross(y)
    return Matrix((x, y, z2)).transposed()


def flax():
    stage(azimuth=-10, elevation=14)
    rnd = random.Random(21)
    stalk = material("flaxstalk", (150, 160, 84), rough=0.55)
    petal = material("petal", (92, 132, 222), rough=0.45, spec=0.3, sss=0.3)
    centre = material("pcentre", (240, 220, 140), rough=0.5)
    bolls = material("capsule", (204, 170, 86), rough=0.45, spec=0.4)
    objs = []
    n = 17
    for k in range(n):
        spread = (k - (n - 1) / 2) / ((n - 1) / 2)
        y = rnd.uniform(-0.08, 0.08)
        top = Vector(
            (
                spread * 0.55 + rnd.uniform(-0.04, 0.04),
                y * 2.5,
                1.3 - spread * spread * 0.25 + rnd.uniform(-0.06, 0.06),
            )
        )
        mid = Vector((spread * 0.05, y, 0.5))
        objs.append(
            tube(
                f"stalk{k}",
                [(spread * 0.18, y * 2, 0.0), mid[:], ((mid + top) / 2)[:], top[:]],
                0.012,
                stalk,
            )
        )
        if k % 3 == 1:
            objs.append(
                give(
                    sphere(f"cap{k}", top[:], 0.05, scale=(1, 1, 1.1), segments=16, rings=8), bolls
                )
            )
        else:
            objs += flower(f"fl{k}", top[:], 0.2, petal, centre, facing=(spread * 0.8, -0.7, 1.0))
    objs.append(
        give(
            torus("band", (0, 0, 0.42), 0.1, 0.035, scale=(1.0, 0.9, 1.3)),
            material("tie", (168, 124, 64), rough=0.7),
        )
    )
    return objs


# ---------------------------------------------------------------- hops


def hop_cone(name, loc, size, m):
    objs = []
    rows = 9
    for r in range(rows):
        t = r / (rows - 1)
        z = loc[2] - t * size * 1.4
        ring = size * (0.32 + 0.42 * math.sin(math.pi * min(1.0, 0.18 + t * 0.9)))
        for j in range(6):
            a = j / 6 * math.tau + r * 0.52
            c = (loc[0] + math.cos(a) * ring * 0.62, loc[1] + math.sin(a) * ring * 0.62, z)
            scale = (0.95, 0.7, 0.28)
            bract = sphere(
                f"{name}{r}_{j}",
                c,
                ring * 0.62,
                scale=scale,
                rotation=(0, 0, 0),
                segments=16,
                rings=8,
            )
            bract.rotation_euler = (0.0, math.radians(58), a)
            objs.append(give(bract, m))
    objs.append(
        give(
            sphere(
                f"{name}core", (loc[0], loc[1], loc[2] - size * 0.7), size * 0.32, scale=(1, 1, 2.2)
            ),
            m,
        )
    )
    return objs


def hops():
    stage(azimuth=-16, elevation=18)
    m = material("hop", (176, 204, 104), rough=0.5, spec=0.35, sheen=0.4, sss=0.15)
    noise = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=2.0)
    wire(m, coords(m), noise.inputs["Vector"])
    wire(
        m,
        ramp(m, noise.outputs["Fac"], [(0.3, (150, 184, 84)), (0.7, (196, 220, 124))]),
        bsdf(m).inputs["Base Color"],
    )
    bine = material("bine", (92, 112, 52), rough=0.6)
    objs = []
    objs.append(
        tube(
            "bine",
            [(-0.9, 0.05, 1.45), (-0.3, 0.0, 1.5), (0.3, 0.0, 1.42), (0.9, 0.05, 1.5)],
            0.03,
            bine,
        )
    )
    for k, (x, z, size) in enumerate(((-0.42, 1.25, 0.3), (0.05, 1.12, 0.36), (0.5, 1.28, 0.28))):
        objs.append(
            tube(f"st{k}", [(x, 0.0, 1.47), (x + 0.02, 0.0, z + 0.1), (x, 0.0, z)], 0.015, bine)
        )
        objs += hop_cone(f"cone{k}", (x, 0.0, z), size, m)
    leaf = vine_leaf("hopleaf", 0.42)
    leaf.location = (0.3, 0.18, 1.5)
    leaf.rotation_euler = (math.radians(-60), 0.0, math.radians(20))
    objs.append(leaf)
    return group(objs, location=(0, 0, -0.2))


# ---------------------------------------------------------------- maize


def maize():
    stage(azimuth=-20, elevation=24)
    kern = material("kernel", (240, 184, 46), rough=0.32, spec=0.5, sss=0.2)
    noise = node(kern, "ShaderNodeTexNoise", Scale=8.0, Detail=2.0)
    wire(kern, coords(kern), noise.inputs["Vector"])
    wire(
        kern,
        ramp(kern, noise.outputs["Fac"], [(0.3, (226, 160, 30)), (0.7, (250, 204, 70))]),
        bsdf(kern).inputs["Base Color"],
    )
    bm = bmesh.new()
    length, rows, cols = 1.5, 14, 26
    for i in range(cols):
        t = i / (cols - 1)
        x = -length / 2 + t * length
        rad = 0.26 * (1 - 0.45 * t**2.2) * (0.9 + 0.1 * math.sin(math.pi * min(1, t * 3)))
        for j in range(rows):
            a = j / rows * math.tau + (i % 2) * math.pi / rows
            c = Vector((x, math.cos(a) * rad, math.sin(a) * rad))
            ellipsoid_into(bm, c, (0, math.cos(a), math.sin(a)), rad * math.tau / rows * 0.5, 0.9)
    cob = mesh_object("kernels", bm)
    smooth(cob)
    give(cob, kern)
    core = cylinder("core", 0.2, length, rotation=(0, math.pi / 2, 0), segments=24, radius2=0.1)
    give(core, material("core", (230, 200, 120), rough=0.7))
    husk = material("husk", (188, 196, 116), rough=0.6, sheen=0.3)
    hn = node(
        husk,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="X",
        Scale=12.0,
        Distortion=1.0,
    )
    wire(husk, coords(husk), hn.inputs["Vector"])
    wire(
        husk,
        ramp(husk, hn.outputs["Fac"], [(0.0, (160, 168, 90)), (1.0, (212, 214, 150))]),
        bsdf(husk).inputs["Base Color"],
    )
    objs = [cob, core]
    for k, (rot, width) in enumerate(
        (((0.0, -0.3, 2.9), 0.3), ((1.6, -0.2, 3.3), 0.28), ((-1.4, -0.25, 3.05), 0.32))
    ):
        lf = leaf_mesh(f"husk{k}", 0.95, width, fold=0.6, curl=0.25)
        lf.location = (-0.72, 0.0, 0.0)
        lf.rotation_euler = rot
        objs.append(give(lf, husk))
    return group(
        objs,
        rotation=(math.radians(10), math.radians(-38), math.radians(-28)),
        location=(0.1, 0.0, 0.78),
    )


# ---------------------------------------------------------------- soybeans


def soybeans():
    stage(azimuth=-18, elevation=28)
    pod_m = material("pod", (176, 168, 96), rough=0.85, spec=0.2, sheen=1.0)
    bsdf(pod_m).inputs["Sheen Tint"].default_value = (0.95, 0.9, 0.75, 1)
    bean_m = material("bean", (236, 210, 140), rough=0.35, spec=0.45)
    material("hilum", (150, 120, 70), rough=0.5)
    objs = []
    for k, (loc, rot) in enumerate(
        (((-0.15, 0.2, 0.15), (0.2, 0.1, 0.5)), ((0.25, 0.3, 0.17), (-0.15, -0.05, -0.4)))
    ):
        parts = [
            sphere(f"pb{k}{j}", (j * 0.26 - 0.26, 0, 0.0), 0.15, scale=(1.05, 0.62, 0.85))
            for j in range(3)
        ]
        parts.append(sphere(f"tip{k}", (0.44, 0, 0.03), 0.05, scale=(1.6, 0.5, 0.6)))
        pod = blend(parts, f"pod{k}", voxel=0.01, smooth_iters=6, factor=0.6)
        pod.location = loc
        pod.rotation_euler = rot
        objs.append(give(pod, pod_m))
    rnd = random.Random(5)
    for k, (x, y) in enumerate(
        ((-0.35, -0.3), (-0.08, -0.38), (0.2, -0.3), (0.45, -0.18), (-0.55, -0.05), (0.05, -0.1))
    ):
        b = sphere(f"bean{k}", (x, y, 0.1), 0.11, scale=(1.08, 0.95, 0.88))
        b.rotation_euler = (
            rnd.uniform(-0.3, 0.3),
            rnd.uniform(-0.3, 0.3),
            rnd.uniform(0, math.tau),
        )
        objs.append(give(b, bean_m))
    return objs


# ---------------------------------------------------------------- rice


def rice():
    stage(azimuth=-18, elevation=26)
    wood = material("bowl", (240, 240, 236), rough=0.15, spec=0.6, coat=0.7)
    from models_food import band

    z = axis(wood, "Z")
    stripes = math_node(wood, "MAXIMUM", band(wood, z, 0.36, 0.41), band(wood, z, 0.44, 0.47))
    wire(wood, mixc(wood, stripes, (240, 240, 236), (54, 88, 168)), bsdf(wood).inputs["Base Color"])
    bowl = lathe(
        "bowl",
        [
            (0.0, 0.0),
            (0.3, 0.0),
            (0.32, 0.04),
            (0.42, 0.08),
            (0.6, 0.3),
            (0.68, 0.48),
            (0.64, 0.5),
            (0.56, 0.34),
            (0.4, 0.14),
            (0.0, 0.12),
        ],
        steps=64,
    )
    objs = [give(smooth(bowl, subdiv=1), wood)]
    rm = material("rice", (246, 242, 230), rough=0.45, spec=0.4, sss=0.3)
    vor = node(rm, "ShaderNodeTexVoronoi", Scale=36.0, _feature="SMOOTH_F1")
    wire(rm, coords(rm, scale=(1, 1.6, 1)), vor.inputs["Vector"])
    wire(
        rm,
        ramp(rm, vor.outputs["Distance"], [(0.0, (252, 250, 244)), (1.0, (214, 206, 188))]),
        bsdf(rm).inputs["Base Color"],
    )
    bump(rm, vor.outputs["Distance"], strength=0.6, distance=0.02)
    heap = sphere("heap", (0, 0, 0.42), 0.62, scale=(1, 1, 0.55))
    objs.append(give(heap, rm))
    rnd = random.Random(9)
    for k in range(26):
        a = rnd.uniform(0, math.tau)
        r = rnd.uniform(0.0, 0.55)
        z = 0.42 + 0.34 * math.sqrt(max(0.0, 1 - (r / 0.62) ** 2)) + 0.01
        g = sphere(
            f"grain{k}",
            (math.cos(a) * r, math.sin(a) * r, z),
            0.035,
            scale=(1.9, 0.9, 0.8),
            segments=12,
            rings=8,
        )
        g.rotation_euler = (0, rnd.uniform(-0.4, 0.4), rnd.uniform(0, math.tau))
        objs.append(give(g, rm))
    for k in range(9):
        g = sphere(
            f"spill{k}",
            (rnd.uniform(-0.6, 0.5), rnd.uniform(-0.85, -0.6), 0.03),
            0.035,
            scale=(1.9, 0.9, 0.8),
            segments=12,
            rings=8,
        )
        g.rotation_euler = (0, 0, rnd.uniform(0, math.tau))
        objs.append(give(g, rm))
    return objs


# ---------------------------------------------------------------- sugar cane


def cane_mat(name):
    m = material(name, (190, 196, 96), rough=0.35, spec=0.5, coat=0.3)
    tc = node(m, "ShaderNodeTexCoord")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, tc.outputs["Object"], sep.inputs[0])
    seg = math_node(m, "FRACT", math_node(m, "MULTIPLY", sep.outputs["Z"], 3.2))
    node_ring = maprange(
        m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", seg, 0.5)), 0.44, 0.49
    )
    streak = node(m, "ShaderNodeTexNoise", Scale=2.0, Detail=3.0)
    wire(m, coords(m, scale=(10, 10, 0.6)), streak.inputs["Vector"])
    col = ramp(
        m,
        streak.outputs["Fac"],
        [(0.3, (170, 178, 78)), (0.55, (204, 200, 108)), (0.75, (150, 120, 88))],
    )
    col = mixc(m, node_ring, col, (110, 92, 60))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MULTIPLY", node_ring, -1.0), strength=0.6, distance=0.03)
    return m


def sugar():
    stage(azimuth=-14, elevation=18)
    objs = []
    cut = material("cut", (232, 222, 170), rough=0.6)
    leaf = material("caneleaf", (110, 150, 60), rough=0.5, sheen=0.3)
    for k, (x, y, tilt, h) in enumerate(
        ((-0.22, 0.05, 0.14, 1.75), (0.0, -0.08, -0.02, 1.9), (0.22, 0.06, -0.16, 1.7))
    ):
        c = cylinder(f"cane{k}", 0.1, h, (0, 0, h / 2), segments=24)
        c.data.materials.append(cane_mat(f"cane{k}"))
        c.data.materials.append(cut)
        for p in c.data.polygons:
            p.material_index = 1 if abs(p.normal.z) > 0.9 else 0
        bevel(c, 0.01, 2)
        objs.append(group([c], rotation=(0, tilt, 0), location=(x, y, 0.0)))
        objs[-1] = c
    for k, (a, droop) in enumerate(((0.4, 0.6), (2.3, 0.5), (3.6, 0.7), (5.2, 0.55))):
        lf = leaf_mesh(f"cleaf{k}", 0.9, 0.09, fold=0.3, curl=1.2)
        lf.location = (0.0, -0.08, 1.85)
        lf.rotation_euler = (0, -1.2 + droop * 0.3, a)
        objs.append(give(lf, leaf))
    objs.append(
        give(
            torus("band", (0, -0.01, 0.55), 0.255, 0.04, scale=(1.0, 0.72, 1.0)),
            material("tie", (150, 60, 40), rough=0.7),
        )
    )
    return objs


# ---------------------------------------------------------------- cocoa


def cocoa():
    stage(azimuth=-18, elevation=22)
    prof = []
    for k in range(25):
        t = k / 24
        prof.append((0.36 * math.sin(math.pi * t) ** 0.75 * (1 - 0.1 * t), -0.6 + 1.25 * t))
    pod = lathe("pod", prof, steps=80)
    for v in pod.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 + 0.07 * math.cos(10 * a)
        v.co.x *= k
        v.co.y *= k
    smooth(pod, subdiv=1)
    m = material("pod", (214, 140, 40), rough=0.5, spec=0.35)
    z = axis(m, "Z")
    noise = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=4.0)
    wire(m, coords(m), noise.inputs["Vector"])
    col = ramp(
        m,
        noise.outputs["Fac"],
        [(0.3, (200, 112, 30)), (0.6, (226, 150, 44)), (0.8, (196, 90, 34))],
    )
    col = mixc(m, maprange(m, z, 0.1, 0.6), col, (172, 62, 36))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, noise.outputs["Fac"], strength=0.2, distance=0.02)
    give(pod, m)
    objs = [pod]
    stalk = material("stalk", (110, 84, 48), rough=0.7)
    objs.append(give(cylinder("stalk", 0.05, 0.18, (0, 0, 0.7), segments=16, radius2=0.04), stalk))
    pod_g = group(
        objs, rotation=(0, math.radians(-68), math.radians(18)), location=(0.1, 0.25, 0.38)
    )
    bean = material("bean", (92, 52, 34), rough=0.45, spec=0.45)
    material("pulp", (240, 234, 220), rough=0.6, sss=0.2)
    rnd = random.Random(4)
    for k, (x, y) in enumerate(((-0.42, -0.42), (-0.1, -0.52), (0.22, -0.46))):
        b = sphere(f"bean{k}", (x, y, 0.09), 0.13, scale=(1.4, 0.9, 0.62))
        b.rotation_euler = (0, 0, rnd.uniform(-0.6, 0.6))
        pod_g.append(give(b, bean))
    return pod_g


# ---------------------------------------------------------------- coffee


def coffee():
    stage(azimuth=-18, elevation=30)
    m = material("coffee", (92, 52, 30), rough=0.32, spec=0.55, coat=0.4)
    noise = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=2.0)
    wire(m, coords(m, "Generated"), noise.inputs["Vector"])
    gen = axis(m, "Y", "Generated")
    crease = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", gen, 0.5)), 0.05, 0.02)
    top = maprange(m, axis(m, "Z", "Generated"), 0.75, 0.9)
    line = math_node(m, "MULTIPLY", crease, top)
    col = ramp(m, noise.outputs["Fac"], [(0.3, (72, 38, 22)), (0.7, (112, 66, 38))])
    col = mixc(m, line, col, (40, 22, 14))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MULTIPLY", line, -1.0), strength=0.8, distance=0.03)
    rnd = random.Random(12)
    objs = []
    k = 0
    for layer, (count, ring, z) in enumerate(
        ((11, 0.62, 0.08), (8, 0.42, 0.22), (5, 0.22, 0.36), (1, 0.0, 0.47))
    ):
        for j in range(count):
            a = j / count * math.tau + layer * 0.4 + rnd.uniform(-0.15, 0.15)
            r = ring + rnd.uniform(-0.05, 0.05)
            b = sphere(
                f"bean{k}",
                (math.cos(a) * r, math.sin(a) * r * 0.85, z + rnd.uniform(-0.02, 0.02)),
                0.12,
                scale=(1.35, 1.0, 0.62),
                segments=24,
                rings=12,
            )
            b.rotation_euler = (
                rnd.uniform(-0.35, 0.35),
                rnd.uniform(-0.35, 0.35),
                rnd.uniform(0, math.tau),
            )
            objs.append(give(b, m))
            k += 1
    for j in range(6):
        a = j / 6 * math.tau + 0.2
        b = sphere(
            f"in{j}",
            (math.cos(a) * 0.28, math.sin(a) * 0.24, 0.1),
            0.12,
            scale=(1.35, 1.0, 0.62),
            segments=16,
            rings=8,
        )
        objs.append(give(b, m))
    return objs


# ---------------------------------------------------------------- tea


def tea():
    stage(azimuth=-14, elevation=18)
    stem = material("teastem", (110, 96, 56), rough=0.6)
    lm = material("tealeaf", (54, 112, 46), rough=0.3, spec=0.5, coat=0.4)
    noise = node(lm, "ShaderNodeTexNoise", Scale=5.0, Detail=2.0)
    wire(lm, coords(lm), noise.inputs["Vector"])
    wire(
        lm,
        ramp(lm, noise.outputs["Fac"], [(0.35, (40, 96, 38)), (0.65, (78, 136, 56))]),
        bsdf(lm).inputs["Base Color"],
    )
    young = material("young", (120, 170, 72), rough=0.35, spec=0.45, sheen=0.5)
    objs = [
        tube(
            "stem",
            [(0.05, 0.0, 0.0), (0.0, 0.0, 0.5), (-0.02, 0.0, 1.0), (0.02, 0.0, 1.45)],
            0.03,
            stem,
            taper=(1.3, 0.5),
        )
    ]
    for k, (z, a, length, width, mat) in enumerate(
        (
            (0.35, 0.3, 0.75, 0.27, lm),
            (0.42, 3.4, 0.7, 0.26, lm),
            (0.75, 2.6, 0.62, 0.23, lm),
            (0.82, 5.9, 0.6, 0.22, lm),
            (1.12, 1.0, 0.46, 0.17, young),
            (1.16, 4.2, 0.42, 0.16, young),
        )
    ):
        lf = leaf_mesh(f"leaf{k}", length, width, fold=0.35, curl=0.3)
        lf.location = (0.0, 0.0, z)
        lf.rotation_euler = (0.0, -0.5, a)
        objs.append(give(lf, mat))
    bud = sphere("bud", (0.02, 0.0, 1.5), 0.06, scale=(0.8, 0.8, 2.2))
    objs.append(give(bud, young))
    return objs


# ---------------------------------------------------------------- dates


def dates():
    stage(azimuth=-20, elevation=26)
    objs = []
    rnd = random.Random(8)
    for k, (loc, rot) in enumerate(
        (
            ((-0.3, 0.12, 0.17), (0.0, 0.1, 0.5)),
            ((0.28, 0.18, 0.17), (0.0, -0.1, -0.4)),
            ((0.0, -0.22, 0.17), (0.0, 0.0, 0.1)),
            ((-0.05, 0.2, 0.46), (0.25, 0.15, 1.2)),
            ((0.5, -0.25, 0.15), (0.0, 0.0, 0.9)),
        )
    ):
        d = sphere(f"date{k}", (0, 0, 0), 0.17, scale=(1.75, 1.0, 0.95))
        for v in d.data.vertices:
            v.co.z *= 1 + 0.04 * math.sin(v.co.x * 40 + k) * math.cos(v.co.y * 30)
        d.location = loc
        d.rotation_euler = rot
        m = material(f"date{k}", (122, 58, 26), rough=0.3, spec=0.55, coat=0.6, sss=0.35)
        bsdf(m).inputs["Subsurface Radius"].default_value = (0.5, 0.2, 0.08)
        wr = node(m, "ShaderNodeTexNoise", Scale=7.0, Detail=4.0, Distortion=1.5)
        wire(m, coords(m, scale=(0.6, 1.6, 1.6)), wr.inputs["Vector"])
        tone = int(rnd.uniform(-10, 10))
        wire(
            m,
            ramp(m, wr.outputs["Fac"], [(0.3, (104 + tone, 46, 20)), (0.7, (134 + tone, 64, 26))]),
            bsdf(m).inputs["Base Color"],
        )
        bump(m, wr.outputs["Fac"], strength=0.55, distance=0.04)
        objs.append(give(d, m))
        cap = sphere(f"cap{k}", (0, 0, 0), 0.05, scale=(0.6, 1, 1))
        cap.parent = d
        cap.location = (0.165, 0, 0)
        objs.append(give(cap, material("calyx", (214, 170, 92), rough=0.6)))
    return objs


# ---------------------------------------------------------------- wool


def yarn_ball(name, dark, light, centre, radius, seed=2, strands=46):
    """A ball of yarn: a core wound round with strands in every direction."""
    yarn = material(name, light, rough=0.9, spec=0.2, sheen=0.8)
    twist = node(yarn, "ShaderNodeTexNoise", Scale=50.0, Detail=2.0)
    wire(yarn, coords(yarn), twist.inputs["Vector"])
    wire(
        yarn,
        ramp(yarn, twist.outputs["Fac"], [(0.35, dark), (0.65, light)]),
        bsdf(yarn).inputs["Base Color"],
    )
    middle = Vector(centre)
    k = radius / 0.46
    objs = [give(sphere(f"{name}core", centre, radius), yarn)]
    rnd = random.Random(seed)
    for n in range(strands):
        axis_v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        u = axis_v.orthogonal().normalized()
        w = axis_v.cross(u)
        r = (0.48 + rnd.uniform(0.0, 0.03)) * k
        pts = []
        start = rnd.uniform(0, math.tau)
        for j in range(17):
            a = start + j / 16 * math.pi * 1.1
            pts.append((middle + (u * math.cos(a) + w * math.sin(a)) * r)[:])
        objs.append(tube(f"{name}strand{n}", pts, 0.026 * k, yarn, resolution=6))
    return objs, yarn


def fuzz(obj, mat, count=2400, length=0.05):
    """Short stray fibres all over a model, so its outline looks fluffy."""
    obj.data.materials.append(mat)
    mod = obj.modifiers.new("fuzz", "PARTICLE_SYSTEM")
    ps = mod.particle_system.settings
    ps.type = "HAIR"
    ps.count = count
    ps.hair_length = length
    ps.roughness_1 = 0.04
    ps.roughness_endpoint = 0.06
    ps.roughness_2 = 0.05
    ps.child_type = "INTERPOLATED"
    ps.child_percent = 4
    ps.rendered_child_count = 6
    ps.child_length = 0.9
    ps.root_radius = 0.6
    ps.tip_radius = 0.0
    ps.radius_scale = 0.01
    ps.material = len(obj.data.materials)
    return obj


def wool_ball(name, loc, radius=0.46, seed=0):
    """A ball of combed wool wound from its sliver: a round, fluffy cream bundle, the coil
    showing on its end towards the viewer."""
    m = material(name, (242, 236, 218), rough=0.95, spec=0.15, sheen=1.0)
    bsdf(m).inputs["Sheen Roughness"].default_value = 0.6
    rings = node(m, "ShaderNodeTexWave", _wave_type="RINGS", _rings_direction="Z", Scale=6.0)
    rings.inputs["Distortion"].default_value = 3.0
    rings.inputs["Detail"].default_value = 4.0
    wire(m, coords(m), rings.inputs["Vector"])
    wraps = node(m, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="DIAGONAL", Scale=4.0)
    wraps.inputs["Distortion"].default_value = 4.0
    wraps.inputs["Detail"].default_value = 4.0
    wire(m, coords(m, rotation=(0, 0, seed)), wraps.inputs["Vector"])
    fibre = node(m, "ShaderNodeTexNoise", Scale=40.0, Detail=6.0, Roughness=0.7)
    wire(m, coords(m), fibre.inputs["Vector"])
    z = math_node(m, "ABSOLUTE", axis(m, "Z"))
    end = maprange(m, z, radius * 0.55, radius * 0.75)
    groove = mixc(m, end, wraps.outputs["Fac"], rings.outputs["Fac"])
    shade = math_node(m, "MULTIPLY", math_node(m, "ADD", groove, 0.6), fibre.outputs["Fac"])
    wire(
        m,
        ramp(m, shade, [(0.15, (196, 184, 158)), (0.4, (230, 222, 200)), (0.75, (250, 246, 234))]),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, shade, strength=0.5, distance=0.03)
    prof = []
    for k in range(25):
        t = k / 24 * math.pi
        prof.append((radius * math.sin(t), -radius * 0.86 * math.cos(t)))
    prof[0] = (0.0, prof[0][1])
    prof[-1] = (0.0, prof[-1][1])
    ball = lathe(name, prof, steps=64)
    smooth(ball, subdiv=2)
    rnd = random.Random(seed)
    lump = bpy.data.textures.new(f"{name}lump", "CLOUDS")
    lump.noise_scale = 0.18
    lump.noise_depth = 3
    disp = ball.modifiers.new("lump", "DISPLACE")
    disp.texture = lump
    disp.strength = 0.05
    disp.mid_level = 0.5
    disp.texture_coords = "LOCAL"
    ball.rotation_euler = (math.pi / 2, 0, rnd.uniform(-0.3, 0.3))
    ball.location = loc
    give(ball, m)
    return fuzz(ball, m)


def wool():
    """Balls of combed wool piled up, as a spinning mill takes them in."""
    stage(azimuth=-20, elevation=20)
    return [
        wool_ball("ball0", (-0.46, 0.0, 0.42), seed=1),
        wool_ball("ball1", (0.46, -0.04, 0.42), seed=2),
        wool_ball("ball2", (0.0, 0.3, 1.1), seed=3),
    ]


# ---------------------------------------------------------------- feed


def burlap(name):
    m = material(name, (190, 158, 108), rough=0.9, spec=0.2, sheen=0.4)
    a = node(m, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="Z", Scale=40.0)
    node(m, "ShaderNodeTexWave", _wave_type="RINGS", _rings_direction="Z", Scale=0.0)
    gradient = node(m, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(m, coords(m), a.inputs["Vector"])
    wire(m, coords(m), gradient.inputs["Vector"])
    vert = math_node(m, "SINE", math_node(m, "MULTIPLY", gradient.outputs["Fac"], math.tau * 80))
    weave = math_node(
        m,
        "MULTIPLY",
        a.outputs["Fac"],
        math_node(m, "ADD", math_node(m, "MULTIPLY", vert, 0.3), 0.7),
    )
    noise = node(m, "ShaderNodeTexNoise", Scale=5.0, Detail=3.0)
    wire(m, coords(m), noise.inputs["Vector"])
    col = ramp(m, weave, [(0.0, (150, 118, 74)), (1.0, (210, 180, 128))])
    col = mixc(m, math_node(m, "MULTIPLY", noise.outputs["Fac"], 0.4), col, (160, 130, 84))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, weave, strength=0.4, distance=0.01)
    return m


def feed():
    stage(azimuth=-18, elevation=22)
    prof = [
        (0.0, 0.0),
        (0.42, 0.0),
        (0.54, 0.08),
        (0.6, 0.3),
        (0.6, 0.6),
        (0.55, 0.85),
        (0.5, 0.98),
        (0.5, 1.02),
    ]
    sack = lathe("sack", prof, steps=64)
    for v in sack.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 + 0.04 * math.sin(3 * a) * math.sin(v.co.z * 4)
        v.co.x *= k * 1.05
        v.co.y *= k * 0.9
    sack.modifiers.new("thick", "SOLIDIFY").thickness = 0.03
    smooth(sack, subdiv=1)
    objs = [give(sack, burlap("burlap"))]
    rim = torus("rim", (0, 0, 1.0), 0.53, 0.07, scale=(1.05, 0.9, 1.0))
    objs.append(give(rim, burlap("rimburlap")))
    grain = material("feed", (230, 178, 60), rough=0.45, spec=0.4)
    vor = node(grain, "ShaderNodeTexVoronoi", Scale=26.0)
    wire(grain, coords(grain), vor.inputs["Vector"])
    wire(
        grain,
        ramp(
            grain,
            vor.outputs["Distance"],
            [(0.0, (244, 198, 84)), (0.8, (206, 140, 40)), (1.0, (170, 110, 30))],
        ),
        bsdf(grain).inputs["Base Color"],
    )
    bump(grain, vor.outputs["Distance"], strength=0.7, distance=0.02)
    objs.append(give(sphere("grain", (0, 0, 0.98), 0.52, scale=(1.05, 0.9, 0.42)), grain))
    rnd = random.Random(6)
    kern = material("kern", (238, 186, 58), rough=0.35, spec=0.5)
    for k in range(10):
        g = sphere(
            f"k{k}",
            (rnd.uniform(-0.7, 0.6), rnd.uniform(-0.8, -0.55), 0.04),
            0.045,
            scale=(1.0, 0.85, 0.7),
            segments=12,
            rings=8,
        )
        objs.append(give(g, kern))
    return objs


# ---------------------------------------------------------------- fruit, animals, livestock


def fruit():
    """Two cherries on their stalks under a leaf: no good of the game, so the category is never taken
    for one, and plain enough to tell from food in the corner of another icon."""
    stage(azimuth=-12, elevation=16)
    skin = material("cherry", (186, 18, 30), rough=0.16, spec=0.6, coat=0.7, sss=0.12)
    stalk = material("stalk", (92, 122, 46), rough=0.6)
    wood = material("twig", (104, 74, 44), rough=0.8)
    top = (0.12, 0.0, 1.62)
    objs = []
    for name, (x, y), size, lean in (
        ("left", (-0.46, -0.06), 0.44, -0.3),
        ("right", (0.5, 0.06), 0.42, 0.28),
    ):
        cherry = smooth(
            lathe(
                name,
                [
                    (0.0, 0.0),
                    (0.5, 0.06),
                    (0.86, 0.32),
                    (1.0, 0.78),
                    (0.94, 1.24),
                    (0.66, 1.62),
                    (0.3, 1.72),
                    (0.1, 1.64),
                    (0.0, 1.58),
                ],
                steps=48,
                scale=(size, size, size),
            ),
            subdiv=1,
        )
        cherry.location = (x, y, 0.0)
        objs.append(give(cherry, skin))
        dip = (x, y, size * 1.6)
        bent = (x + lean * 0.35, y, 1.1)
        objs.append(tube(f"{name}stalk", [dip, bent, top], 0.035, stalk, taper=(0.8, 1.2)))
    objs.append(
        tube("twig", [(-0.06, 0.0, 1.68), top, (0.34, 0.0, 1.6)], 0.07, wood, taper=(1.0, 0.8))
    )
    leaf = leaf_mesh("leaf", 0.9, 0.3)
    give(leaf, material("leaf", (58, 128, 44), rough=0.45, spec=0.4, sss=0.1))
    leaf.location = (0.26, -0.02, 1.62)
    leaf.rotation_euler = (math.radians(58), math.radians(-4), math.radians(-8))
    objs.append(leaf)
    return objs


def fruit_bowl():
    """A china bowl with a blue band, heaped with an orange, an apple, a banana and grapes."""
    from models import apple_mat, small_apple

    bowl_m = material("bowl", (236, 230, 216), rough=0.2, spec=0.6, coat=0.5)
    bowl = lathe(
        "bowl",
        [
            (0.0, 0.0),
            (0.3, 0.0),
            (0.32, 0.05),
            (0.62, 0.24),
            (0.82, 0.4),
            (0.8, 0.43),
            (0.6, 0.3),
            (0.3, 0.12),
            (0.0, 0.12),
        ],
        steps=64,
    )
    objs = [give(smooth(bowl, subdiv=1), bowl_m)]
    blue = material("blueband", (60, 96, 160), rough=0.3, spec=0.5)
    objs.append(give(torus("band", (0, 0, 0.36), 0.735, 0.018, scale=(1, 1, 0.6)), blue))
    org = smooth(lathe("orange", egg_profile(0.3, 0.56, wide=0.0), steps=48), subdiv=1)
    org.location = (0.3, 0.05, 0.22)
    objs.append(give(org, orange_skin("oskin")))
    objs.append(give(small_apple("apple", (-0.32, -0.08, 0.2), 0.62), apple_mat("apple")))
    b = banana("banana", length=1.1, thick=0.11, bend=0.42)
    b.location = (-0.55, 0.15, 0.55)
    b.rotation_euler = (0.25, 0.1, -0.35)
    objs.append(give(b, banana_mat("banana")))
    gm = grape_mat("grape")
    for k, (x, y, z) in enumerate(
        (
            (0.05, 0.2, 0.62),
            (0.18, 0.22, 0.6),
            (0.1, 0.12, 0.48),
            (-0.02, 0.1, 0.45),
            (0.12, 0.0, 0.38),
            (0.24, 0.12, 0.47),
            (0.0, -0.02, 0.33),
            (0.12, 0.3, 0.72),
        )
    ):
        objs.append(
            give(sphere(f"g{k}", (x, y, z), 0.085, scale=(1, 1, 1.1), segments=20, rings=10), gm)
        )
    objs.append(
        give(
            sphere("apple_leaf_anchor", (-0.32, -0.08, 0.76), 0.02), material("stem", (92, 62, 36))
        )
    )
    return objs


def livestock():
    from models import cattle

    objs = cattle()
    return objs + sheep_body(dx=-0.55, dy=-0.85, s=0.78)


MODELS = {
    "oranges": oranges,
    "bananas": bananas,
    "grapes": grapes,
    "potatoes": potatoes,
    "pigs": pigs,
    "chickens": chickens,
    "sheep": sheep,
    "eggs": eggs,
    "wheat": wheat,
    "cotton": cotton,
    "flax": flax,
    "hops": hops,
    "maize": maize,
    "soybeans": soybeans,
    "rice": rice,
    "sugar": sugar,
    "cocoa": cocoa,
    "coffee": coffee,
    "tea": tea,
    "dates": dates,
    "wool": wool,
    "feed": feed,
    "fruit": fruit,
    "livestock": livestock,
}
