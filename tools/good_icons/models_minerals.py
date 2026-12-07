"""Minerals, fuels and building materials as small models on the layout."""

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
from models import axis, leaf_mesh, maprange, math_node, mixc, torus

# ---------------------------------------------------------------- helpers


def shiny_world(top=(255, 252, 246), horizon=(178, 186, 198), bottom=(74, 66, 60), strength=1.1):
    """Reflections and refractions see a bright sky over a dark floor, so metal and glass show a
    horizon; everything else is lit by the plain world as before."""
    w = bpy.context.scene.world
    nt = w.node_tree
    old = nt.nodes["Background"]
    out = nt.nodes["World Output"]
    tc = node(w, "ShaderNodeTexCoord")
    sep = node(w, "ShaderNodeSeparateXYZ")
    wire(w, tc.outputs["Generated"], sep.inputs[0])
    sky = ramp(
        w,
        sep.outputs["Z"],
        [(0.0, bottom), (0.47, bottom), (0.53, horizon), (0.75, top), (1.0, top)],
    )
    bg = node(w, "ShaderNodeBackground", Strength=strength)
    wire(w, sky, bg.inputs["Color"])
    path = node(w, "ShaderNodeLightPath")
    either = node(w, "ShaderNodeMath", _operation="MAXIMUM")
    wire(w, path.outputs["Is Glossy Ray"], either.inputs[0])
    wire(w, path.outputs["Is Transmission Ray"], either.inputs[1])
    mix = node(w, "ShaderNodeMixShader")
    wire(w, either.outputs[0], mix.inputs["Fac"])
    wire(w, old.outputs["Background"], mix.inputs[1])
    wire(w, bg.outputs["Background"], mix.inputs[2])
    wire(w, mix.outputs["Shader"], out.inputs["Surface"])


def lowest(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in objs:
        if o.type not in {"MESH", "CURVE"}:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        zs += [(ev.matrix_world @ v.co).z for v in me.vertices]
        ev.to_mesh_clear()
    return min(zs)


def settle(objs, z=0.0):
    """Lowers or raises everything so its lowest point stands on the ground."""
    dz = z - lowest(objs)
    for o in objs:
        if o.parent is None:
            o.location.z += dz
    return objs


def random_colour(m, stops):
    info = node(m, "ShaderNodeObjectInfo")
    return ramp(m, info.outputs["Random"], stops)


def facet_rock(name, loc, radius, seed, size=(1.0, 0.85, 0.7), points=40, bumpy=0.14, floor=-0.6):
    """A many-faceted lump: the hull of points scattered on an ellipsoid, flattened underneath."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    for _ in range(points):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        v *= rnd.uniform(1 - bumpy, 1)
        v.z = max(v.z, floor)
        bm.verts.new((v.x * radius * size[0], v.y * radius * size[1], v.z * radius * size[2]))
    hull = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(
        bm,
        geom=[g for g in hull["geom_interior"] if isinstance(g, bmesh.types.BMVert)],
        context="VERTS",
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    obj.location = loc
    return obj


def lump(
    name,
    seed,
    count=6,
    spread=(0.45, 0.3, 0.14),
    radius=(0.3, 0.45),
    squash=(0.6, 0.85),
    voxel=0.02,
    rough=0.07,
):
    """An organic nugget: a few spheres melted together and dented by noise."""
    rnd = random.Random(seed)
    parts = []
    for k in range(count):
        c = tuple(rnd.uniform(-s, s) for s in spread)
        r = rnd.uniform(*radius)
        parts.append(
            sphere(
                f"{name}{k}",
                c,
                r,
                scale=(rnd.uniform(0.9, 1.3), rnd.uniform(0.8, 1.1), rnd.uniform(*squash)),
                segments=32,
                rings=16,
            )
        )
    obj = blend(parts, name, voxel=voxel, smooth_iters=8, factor=0.6)
    tex = bpy.data.textures.new(f"{name}tex", "CLOUDS")
    tex.noise_scale = 0.22
    tex.noise_depth = 2
    d = obj.modifiers.new("dent", "DISPLACE")
    d.texture = tex
    d.strength = rough
    d.mid_level = 0.5
    return smooth(obj)


def ingot_mesh(name, length, width, height, top=(0.84, 0.74)):
    bm = bmesh.new()
    L, W = length / 2, width / 2
    tl, tw = L * top[0], W * top[1]
    vs = [
        bm.verts.new(p)
        for p in (
            (-L, -W, 0),
            (L, -W, 0),
            (L, W, 0),
            (-L, W, 0),
            (-tl, -tw, height),
            (tl, -tw, height),
            (tl, tw, height),
            (-tl, tw, height),
        )
    ]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    return bevel(obj, min(width, height) * 0.09, 3)


def gold_mat(name="gold"):
    m = material(name, (236, 178, 58), rough=0.22, spec=0.6, metal=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=9.0, Detail=4.0)
    wire(m, coords(m), n.inputs["Vector"])
    deep = maprange(m, n.outputs["Fac"], 0.42, 0.3)
    wire(m, mixc(m, deep, (240, 184, 64), (168, 108, 34)), bsdf(m).inputs["Base Color"])
    bump(m, n.outputs["Fac"], strength=0.25, distance=0.02)
    return m


def gold_nugget(loc=(0, 0, 0), size=1.0, seed=3):
    o = lump(
        "nugget",
        seed,
        count=11,
        spread=(0.62, 0.36, 0.1),
        radius=(0.18, 0.34),
        squash=(0.45, 0.65),
        rough=0.16,
    )
    o.scale = (size, size, size)
    o.location = loc
    return give(o, gold_mat())


def native_silver_mat(name="native silver"):
    """Silver as it comes out of the mine: bright metal tarnished dark in its hollows."""
    m = material(name, (214, 216, 222), rough=0.2, spec=0.6, metal=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=5.0, Roughness=0.6)
    wire(m, coords(m), n.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            n.outputs["Fac"],
            [(0.36, (104, 106, 112)), (0.5, (190, 192, 198)), (0.62, (232, 234, 238))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    wire(m, maprange(m, n.outputs["Fac"], 0.36, 0.6, 0.45, 0.16), bsdf(m).inputs["Roughness"])
    return m


def silver_nugget(loc=(0, 0, 0), size=1.0, seed=7):
    o = lump(
        "silver nugget",
        seed,
        count=12,
        spread=(0.62, 0.38, 0.12),
        radius=(0.17, 0.33),
        squash=(0.45, 0.7),
        rough=0.18,
    )
    o.scale = (size, size, size)
    o.location = loc
    return give(o, native_silver_mat())


def diamond_mesh(name, steps=16):
    prof = [(0.0, -0.9), (1.0, 0.0), (1.0, 0.05), (0.8, 0.22), (0.56, 0.36), (0.0, 0.36)]
    o = lathe(name, prof, steps=steps)
    return flat(o)


def diamond_mat(name="diamond"):
    m = material(name, (236, 246, 255), rough=0.0, spec=1.0)
    b = bsdf(m)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 2.42
    geo = node(m, "ShaderNodeNewGeometry")
    ln = node(m, "ShaderNodeVectorMath", _operation="DOT_PRODUCT")
    wire(m, geo.outputs["Normal"], ln.inputs[0])
    ln.inputs[1].default_value = (-0.5, -0.6, 0.62)
    tint = ramp(
        m,
        ln.outputs["Value"],
        [(-1.0, (150, 190, 240)), (0.2, (214, 234, 255)), (0.7, (255, 255, 255))],
    )
    wire(m, tint, b.inputs["Base Color"])
    return m


def a_diamond(loc=(0, 0, 0), size=1.0, tilt=0.35):
    o = diamond_mesh("diamond")
    o.scale = (size, size, size)
    o.rotation_euler = (tilt, -0.15, 0.2)
    o.location = loc
    return give(o, diamond_mat())


def crevice_mix(m, clean, dirty, reach=0.12, lo=0.95, hi=0.6):
    n = node(m, "ShaderNodeTexNoise", Scale=1.0 / reach, Detail=5.0)
    wire(m, coords(m), n.inputs["Vector"])
    return mixc(m, maprange(m, n.outputs["Fac"], 0.42, 0.3), clean, dirty)


def sack_shape(name, length, width, height, seed, wrinkle=0.012):
    """A filled paper sack lying flat: a soft pillow, squeezed thin where its ends are sewn."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=10, use_grid_fill=True)
    rnd = random.Random(seed)
    for v in bm.verts:
        x, y, z = v.co
        ex = abs(2 * x) ** 5
        ey = abs(2 * y) ** 6
        v.co = Vector(
            (
                x * length,
                y * width * (1 - 0.06 * ex),
                (z + 0.5) * height * (1 - 0.45 * ex) * (1 - 0.3 * ey) + height * 0.06 * (1 - ex),
            )
        )
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * wrinkle
    obj = mesh_object(name, bm)
    return smooth(obj, subdiv=2)


# ---------------------------------------------------------------- wood chips


def chip(name, length, width, thick, rnd):
    """A chip of wood: a slab cut on the slant at both ends, thinner at one edge."""
    bm = bmesh.new()
    a, b = rnd.uniform(-0.3, 0.3) * width, rnd.uniform(-0.3, 0.3) * width
    pts = [
        (-length / 2 + a, -width / 2),
        (length / 2 + b, -width / 2),
        (length / 2 - b, width / 2),
        (-length / 2 - a, width / 2),
    ]
    low = [bm.verts.new((x, y, 0)) for x, y in pts]
    high = [bm.verts.new((x, y, thick * (1.0 if y < 0 else 0.45))) for x, y in pts]
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((low[i], low[j], high[j], high[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def wood_chips():
    stage(azimuth=-26, elevation=26)
    rnd = random.Random(11)
    m = material("chip", (226, 196, 146), rough=0.72, spec=0.3)
    col = random_colour(
        m,
        [
            (0.0, (188, 140, 86)),
            (0.3, (220, 182, 126)),
            (0.7, (236, 208, 160)),
            (1.0, (246, 226, 186)),
        ],
    )
    wave = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="X",
        Scale=6.0,
        Distortion=5.0,
        Detail=2.0,
    )
    wire(m, coords(m), wave.inputs["Vector"])
    col = mixc(m, math_node(m, "MULTIPLY", wave.outputs["Fac"], 0.12), col, (176, 128, 76))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, wave.outputs["Fac"], strength=0.12, distance=0.01)
    R, H = 1.0, 0.88

    def surface(r):
        return H * max(0.0, 1 - (r / R) ** 1.5)

    core = lathe(
        "core",
        [(0.0, 0.0), (R * 0.92, 0.0)]
        + [(R * 0.92 * (1 - t), surface(R * (1 - t)) - 0.04) for t in (0.1, 0.3, 0.5, 0.7, 0.9)]
        + [(0.0, H - 0.04)],
        steps=48,
    )
    inner = material("inner", (206, 166, 112), rough=0.9)
    objs = [give(smooth(core), inner)]
    for k in range(260):
        r = R * math.sqrt(rnd.random()) * 1.02
        a = rnd.uniform(0, math.tau)
        z = surface(r) + rnd.uniform(-0.03, 0.02)
        slope = math.atan(1.5 * H / R * (r / R) ** 0.5) if r > 0 else 0
        size = rnd.uniform(0.7, 1.3)
        o = chip(f"chip{k}", 0.24 * size, 0.13 * size * rnd.uniform(0.7, 1.3), 0.032 * size, rnd)
        o.location = (math.cos(a) * r, math.sin(a) * r, max(z, 0.02))
        tilt = Matrix.Rotation(rnd.uniform(-0.5, 0.5), 3, "X") @ Matrix.Rotation(
            rnd.uniform(-0.5, 0.5), 3, "Y"
        )
        spin = Matrix.Rotation(rnd.uniform(0, math.tau), 3, "Z")
        lean = Matrix.Rotation(slope, 3, Vector((-math.sin(a), math.cos(a), 0)))
        o.rotation_euler = (lean @ spin @ tilt).to_euler()
        objs.append(give(flat(o), m))
    return objs


# ---------------------------------------------------------------- iron ore


def ore_mat(name="ore"):
    m = material(name, (124, 60, 40), rough=0.85, spec=0.3)
    n = node(m, "ShaderNodeTexNoise", Scale=2.5, Detail=6.0, Roughness=0.62)
    wire(m, coords(m), n.inputs["Vector"])
    rust = ramp(
        m,
        n.outputs["Fac"],
        [(0.3, (92, 40, 32)), (0.46, (132, 58, 38)), (0.6, (178, 90, 48)), (0.74, (204, 122, 64))],
    )
    wire(m, crevice_mix(m, rust, (60, 30, 26), reach=0.1), bsdf(m).inputs["Base Color"])
    fine = node(m, "ShaderNodeTexNoise", Scale=30.0, Detail=3.0)
    wire(m, coords(m), fine.inputs["Vector"])
    bump(
        m,
        math_node(m, "ADD", n.outputs["Fac"], math_node(m, "MULTIPLY", fine.outputs["Fac"], 0.5)),
        strength=0.35,
        distance=0.02,
    )
    return m


def hematite_mat(name="hematite"):
    m = material(name, (74, 70, 76), rough=0.22, spec=0.7, metal=0.9)
    n = node(m, "ShaderNodeTexNoise", Scale=6.0, Detail=4.0)
    wire(m, coords(m), n.inputs["Vector"])
    wire(
        m,
        ramp(m, n.outputs["Fac"], [(0.35, (58, 54, 60)), (0.65, (110, 100, 104))]),
        bsdf(m).inputs["Base Color"],
    )
    return m


def speckle_faces(obj, share, seed):
    rnd = random.Random(seed)
    for p in obj.data.polygons:
        p.material_index = 1 if rnd.random() < share else 0


def iron_ore():
    stage(azimuth=-26, elevation=24)
    shiny_world()
    m = ore_mat()
    shine = hematite_mat()
    objs = []
    for k, (loc, r, seed, size) in enumerate(
        (
            ((0.0, 0.1, 0), 0.72, 7, (1.1, 0.85, 0.78)),
            ((0.78, -0.25, 0), 0.36, 21, (1.0, 0.9, 0.8)),
            ((-0.72, -0.32, 0), 0.28, 33, (1.0, 0.85, 0.75)),
        )
    ):
        o = facet_rock(f"ore{k}", loc, r, seed, size=size, points=70, bumpy=0.28)
        o.data.materials.append(m)
        o.data.materials.append(shine)
        speckle_faces(o, 0.22, seed)
        bevel(o, 0.008, 1)
        settle([o])
        objs.append(flat(o))
    return objs


# ---------------------------------------------------------------- copper


def copper():
    stage(azimuth=-26, elevation=24)
    shiny_world()
    m = material("copper", (198, 110, 66), rough=0.3, spec=0.6, metal=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=3.5, Detail=5.0, Roughness=0.6)
    wire(m, coords(m), n.inputs["Vector"])
    spots = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=4.0)
    wire(m, coords(m), spots.inputs["Vector"])
    green = maprange(m, spots.outputs["Fac"], 0.44, 0.38)
    metal_col = ramp(
        m, n.outputs["Fac"], [(0.3, (170, 82, 48)), (0.6, (214, 124, 76)), (0.8, (232, 152, 100))]
    )
    patina = ramp(m, n.outputs["Fac"], [(0.4, (134, 82, 47)), (0.7, (176, 104, 62))])
    wire(m, mixc(m, green, metal_col, patina), bsdf(m).inputs["Base Color"])
    wire(m, math_node(m, "SUBTRACT", 1.0, green), bsdf(m).inputs["Metallic"])
    wire(m, maprange(m, green, 0.0, 1.0, 0.28, 0.85), bsdf(m).inputs["Roughness"])
    bump(m, n.outputs["Fac"], strength=0.3, distance=0.03)
    o = lump(
        "copper",
        17,
        count=14,
        spread=(0.6, 0.42, 0.18),
        radius=(0.16, 0.3),
        squash=(0.5, 0.8),
        rough=0.14,
    )
    settle([o])
    return [give(o, m)]


# ---------------------------------------------------------------- gold


def gold():
    stage(azimuth=-24, elevation=26)
    shiny_world()
    o = gold_nugget(seed=3)
    settle([o])
    return [o]


# ---------------------------------------------------------------- silver


def silver():
    """A lump of native silver, raw from the mine as gold is."""
    stage(azimuth=-24, elevation=26)
    shiny_world()
    o = silver_nugget(seed=7)
    settle([o])
    return [o]


# ---------------------------------------------------------------- diamonds


def diamonds():
    stage(azimuth=-20, elevation=20)
    shiny_world(strength=1.4)
    o = a_diamond(tilt=0.2)
    settle([o])
    return [o]


# ---------------------------------------------------------------- precious metals


def precious_metals():
    stage(azimuth=-26, elevation=24)
    shiny_world(strength=1.3)
    raw = silver_nugget((-0.42, 0.12, 0), 0.8, seed=7)
    nug = gold_nugget((0.3, 0.16, 0), 0.72, seed=3)
    settle([raw, nug])
    gem = a_diamond((0.1, -0.5, 0), 0.42, tilt=0.25)
    settle([gem])
    return [raw, nug, gem]


# ---------------------------------------------------------------- bullion


def bullion():
    stage(azimuth=-30, elevation=24)
    shiny_world()
    m = material("bullion", (238, 182, 62), rough=0.2, spec=0.6, metal=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=2.0, Detail=3.0)
    wire(m, coords(m), n.inputs["Vector"])
    wire(
        m,
        ramp(m, n.outputs["Fac"], [(0.3, (226, 168, 54)), (0.7, (244, 192, 76))]),
        bsdf(m).inputs["Base Color"],
    )
    wire(m, maprange(m, n.outputs["Fac"], 0.3, 0.7, 0.16, 0.28), bsdf(m).inputs["Roughness"])
    objs = []
    L, W, H = 1.0, 0.44, 0.24
    gap = 0.48
    for level, ys in enumerate(((-gap, 0, gap), (-gap / 2, gap / 2), (0,))):
        for y in ys:
            o = ingot_mesh("bar", L, W, H, top=(0.86, 0.76))
            o.location = (0, y, level * H * 0.98)
            objs.append(give(o, m))
    return objs


# ---------------------------------------------------------------- oil


def oil():
    stage(azimuth=-24, elevation=22)
    shiny_world()
    paint = material("drum", (32, 32, 36), rough=0.42, spec=0.5, coat=0.3)
    n = node(paint, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0)
    wire(paint, coords(paint), n.inputs["Vector"])
    worn = maprange(paint, n.outputs["Fac"], 0.66, 0.72)
    col = mixc(paint, worn, (32, 32, 36), (110, 108, 104))
    tc = node(paint, "ShaderNodeTexCoord")
    sep = node(paint, "ShaderNodeSeparateXYZ")
    wire(paint, tc.outputs["Object"], sep.inputs[0])
    angle = math_node(paint, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    streak = node(paint, "ShaderNodeTexNoise", Scale=1.0, Detail=0.0)
    comb = node(paint, "ShaderNodeCombineXYZ")
    wire(paint, math_node(paint, "MULTIPLY", angle, 2.2), comb.inputs["X"])
    wire(paint, comb.outputs[0], streak.inputs["Vector"])
    reach = maprange(paint, streak.outputs["Fac"], 0.35, 0.65, 1.1, 0.2)
    width = node(paint, "ShaderNodeTexNoise", Scale=1.0, Detail=0.0)
    comb2 = node(paint, "ShaderNodeCombineXYZ")
    wire(paint, math_node(paint, "MULTIPLY", angle, 9.0), comb2.inputs["X"])
    wire(paint, comb2.outputs[0], width.inputs["Vector"])
    lane = maprange(paint, width.outputs["Fac"], 0.44, 0.5)
    down = maprange(paint, math_node(paint, "SUBTRACT", sep.outputs["Z"], reach), -0.02, 0.02)
    front = maprange(paint, angle, -3.1, -2.8)
    front = math_node(paint, "MULTIPLY", front, maprange(paint, angle, -0.3, -0.7))
    top = maprange(paint, sep.outputs["Z"], 1.3, 1.36)
    drip = math_node(
        paint,
        "MAXIMUM",
        math_node(paint, "MULTIPLY", math_node(paint, "MULTIPLY", lane, down), front),
        math_node(paint, "MULTIPLY", top, front),
    )
    wire(paint, mixc(paint, drip, col, (12, 12, 14)), bsdf(paint).inputs["Base Color"])
    wire(paint, maprange(paint, drip, 0, 1, 0.42, 0.12), bsdf(paint).inputs["Roughness"])
    R, H = 0.5, 1.5
    body = cylinder("drum", R, H, (0, 0, H / 2), segments=64)
    bevel(body, 0.03, 3)
    objs = [give(body, paint)]
    for z in (H / 3, 2 * H / 3):
        objs.append(give(torus("hoop", (0, 0, z), R + 0.004, 0.022), paint))
    objs.append(give(torus("rim", (0, 0, H - 0.01), R - 0.01, 0.028), paint))
    objs.append(give(torus("foot", (0, 0, 0.02), R - 0.01, 0.024), paint))
    objs.append(
        give(
            cylinder("bung", 0.06, 0.04, (0.22, 0.12, H + 0.0), segments=24),
            material("bung", (150, 150, 150), rough=0.3, metal=1.0),
        )
    )
    black = material("oil", (10, 10, 12), rough=0.18, spec=0.5, coat=0.6)
    objs.append(give(cylinder("pool", R - 0.05, 0.01, (0, 0, H + 0.004), segments=48), black))
    puddle = sphere("puddle", (-0.3, -0.5, 0.0), 0.45, scale=(1.3, 0.75, 0.025))
    objs.append(give(puddle, black))
    return objs


# ---------------------------------------------------------------- gas


def gas():
    stage(azimuth=-22, elevation=16)
    shiny_world()
    paint = material("cylinder", (96, 146, 226), rough=0.4, spec=0.5, coat=0.4)
    n = node(paint, "ShaderNodeTexNoise", Scale=6.0, Detail=6.0)
    wire(paint, coords(paint), n.inputs["Vector"])
    worn = maprange(paint, n.outputs["Fac"], 0.68, 0.74)
    band = math_node(
        paint,
        "MULTIPLY",
        maprange(paint, axis(paint, "Z"), 1.3, 1.32),
        maprange(paint, axis(paint, "Z"), 1.5, 1.48),
    )
    col = mixc(paint, band, (96, 146, 226), (56, 75, 111))
    wire(paint, mixc(paint, worn, col, (130, 126, 118)), bsdf(paint).inputs["Base Color"])
    R = 0.34
    prof = [
        (0.0, 0.02),
        (R - 0.03, 0.02),
        (R, 0.08),
        (R, 1.42),
        (R - 0.03, 1.55),
        (R * 0.8, 1.66),
        (R * 0.5, 1.73),
        (0.12, 1.76),
        (0.0, 1.76),
    ]
    body = smooth(lathe("cylinder", prof, steps=64), subdiv=1)
    objs = [give(body, paint)]
    objs.append(
        give(
            cylinder("foot", R * 0.96, 0.08, (0, 0, 0.04), segments=48),
            material("foot", (60, 58, 56), rough=0.6, metal=0.6),
        )
    )
    brass = material("brass", (206, 160, 76), rough=0.22, spec=0.6, metal=1.0)
    objs.append(give(cylinder("neck", 0.085, 0.12, (0, 0, 1.8), segments=32), brass))
    objs.append(give(cylinder("valve", 0.065, 0.2, (0, 0, 1.94), segments=32), brass))
    objs.append(
        give(
            cylinder("outlet", 0.035, 0.18, (-0.1, 0, 1.92), (0, math.pi / 2, 0), segments=20),
            brass,
        )
    )
    wheel = material("wheel", (40, 40, 44), rough=0.4, metal=0.5)
    objs.append(give(torus("handwheel", (0, 0, 2.06), 0.11, 0.022), wheel))
    for a in (0, math.pi / 2):
        objs.append(give(box("spoke", (0.22, 0.025, 0.02), (0, 0, 2.06), (0, 0, a)), wheel))
    return objs


# ---------------------------------------------------------------- fuel


def fuel():
    stage(azimuth=-30, elevation=20)
    shiny_world()
    red = material("can", (214, 186, 60), rough=0.38, spec=0.5, coat=0.3)
    n = node(red, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0)
    wire(red, coords(red), n.inputs["Vector"])
    worn = maprange(red, n.outputs["Fac"], 0.7, 0.75)
    wire(red, mixc(red, worn, (214, 186, 60), (118, 103, 33)), bsdf(red).inputs["Base Color"])
    W, D, H = 0.78, 0.34, 1.0
    body = box("can", (W, D, H), (0, 0, H / 2))
    bevel(body, 0.05, 4)
    objs = [give(body, red)]
    for side in (-1, 1):
        y = side * (D / 2 + 0.008)
        for a in (0.88, -0.88):
            rib = box("rib", (0.86, 0.03, 0.07), (0, y, H * 0.47), (0, a, 0))
            bevel(rib, 0.012, 2)
            objs.append(give(rib, red))
        frame = box("frame", (W - 0.06, 0.03, H - 0.16), (0, y * 0.99, H * 0.47))
        frame.modifiers.new("hollow", "WIREFRAME").thickness = 0.06
        objs.append(give(frame, red))
    steel = material("steel", (150, 150, 152), rough=0.3, metal=1.0)
    for x in (-0.18, 0.0, 0.18):
        objs.append(
            tube(
                "handle",
                [(x, -0.12, H), (x, -0.1, H + 0.12), (x, 0.1, H + 0.12), (x, 0.12, H)],
                0.024,
                red,
            )
        )
    objs.append(
        give(
            cylinder("spout", 0.075, 0.1, (W / 2 - 0.13, 0, H + 0.04), (0, -0.4, 0), segments=32),
            red,
        )
    )
    objs.append(
        give(
            cylinder("cap", 0.085, 0.07, (W / 2 - 0.1, 0, H + 0.1), (0, -0.4, 0), segments=32),
            steel,
        )
    )
    objs.append(
        give(box("lever", (0.16, 0.04, 0.03), (W / 2 - 0.2, 0, H + 0.13), (0, -0.2, 0)), steel)
    )
    return objs


# ---------------------------------------------------------------- boiler fuel


def coal_mat(name="coalb"):
    m = material(name, (34, 35, 40), rough=0.25, spec=1.0, metal=0.3)
    return m


def boiler_fuel():
    stage(azimuth=-30, elevation=40)
    shiny_world()
    rnd = random.Random(9)
    blade_m = material("blade", (96, 96, 100), rough=0.45, spec=0.5, metal=0.8)
    n = node(blade_m, "ShaderNodeTexNoise", Scale=4.0, Detail=6.0)
    wire(blade_m, coords(blade_m), n.inputs["Vector"])
    wire(
        blade_m,
        ramp(
            blade_m,
            n.outputs["Fac"],
            [(0.3, (70, 70, 74)), (0.6, (110, 110, 114)), (0.8, (126, 92, 70))],
        ),
        bsdf(blade_m).inputs["Base Color"],
    )
    wood = material("handle", (150, 104, 62), rough=0.55, spec=0.35)
    objs = []
    BL, BW = 1.15, 0.96
    blade = box("blade", (BL, BW, 0.03), (0, 0, 0.03))
    bevel(blade, 0.01, 2)
    objs.append(give(blade, blade_m))
    for y in (-BW / 2, BW / 2):
        s = flat_wall(
            "side",
            [(-BL / 2, 0.03), (BL / 2 - 0.15, 0.03), (BL / 2 - 0.35, 0.2), (-BL / 2, 0.24)],
            y,
        )
        objs.append(give(s, blade_m))
    back = box("back", (0.03, BW, 0.24), (BL / 2 - 0.02, 0, 0.14))
    objs.append(give(back, blade_m))
    objs.append(
        give(box("socket", (0.32, 0.12, 0.1), (BL / 2 + 0.14, 0, 0.12), (0, 0.2, 0)), blade_m)
    )
    objs.append(
        tube(
            "shaft",
            [(BL / 2 + 0.25, 0, 0.1), (BL / 2 + 0.9, 0, 0.1), (BL / 2 + 1.55, 0, 0.1)],
            0.06,
            wood,
        )
    )
    objs.append(
        tube(
            "grip",
            [
                (BL / 2 + 1.55, -0.04, 0.1),
                (BL / 2 + 1.62, -0.14, 0.1),
                (BL / 2 + 1.85, -0.14, 0.1),
                (BL / 2 + 1.92, -0.04, 0.1),
            ],
            0.03,
            wood,
        )
    )
    objs.append(
        tube(
            "grip2",
            [
                (BL / 2 + 1.55, 0.04, 0.1),
                (BL / 2 + 1.62, 0.14, 0.1),
                (BL / 2 + 1.85, 0.14, 0.1),
                (BL / 2 + 1.92, 0.04, 0.1),
            ],
            0.03,
            wood,
        )
    )
    objs.append(
        tube("crossbar", [(BL / 2 + 1.9, -0.14, 0.1), (BL / 2 + 1.9, 0.14, 0.1)], 0.035, wood)
    )
    cm = coal_mat()
    glow = material("ember", (60, 30, 20), rough=0.4)
    gb = bsdf(glow)
    gb.inputs["Emission Color"].default_value = (*lin((255, 120, 30)), 1)
    gb.inputs["Emission Strength"].default_value = 6.0
    k = 0
    for layer, (count, rad, z) in enumerate(((8, 0.27, 0.12), (4, 0.13, 0.24), (1, 0.0, 0.33))):
        for j in range(count):
            a = j / max(count, 1) * math.tau + layer
            x, y = math.cos(a) * rad + 0.08, math.sin(a) * rad * 1.2
            o = rock(f"lump{k}", (x, y, z), rnd.uniform(0.11, 0.14), seed=k * 13 + 5)
            o.rotation_euler = (
                rnd.uniform(-0.6, 0.6),
                rnd.uniform(-0.6, 0.6),
                rnd.uniform(0, math.tau),
            )
            flat(o)
            bevel(o, 0.014, 2)
            hot = k in (3, 9)
            objs.append(give(o, glow if hot else cm))
            k += 1
    light = bpy.data.lights.new("embers", "POINT")
    light.energy = 12
    light.color = lin((255, 140, 60))
    lo = bpy.data.objects.new("embers", light)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = (0.0, -0.3, 0.6)
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs + [lo]:
        o.parent = root
    root.rotation_euler = (0, 0, 0.75)
    return objs


def flat_wall(name, points, y, thickness=0.03):
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z)) for x, z in points]
    bm.faces.new(verts)
    obj = mesh_object(name, bm)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0
    return obj


# ---------------------------------------------------------------- heating


def stove():
    """A cast-iron pot-bellied stove glowing through its door."""
    iron = material("iron", (60, 58, 60), rough=0.5, spec=0.45, metal=0.6)
    n = node(iron, "ShaderNodeTexNoise", Scale=14.0, Detail=4.0)
    wire(iron, coords(iron), n.inputs["Vector"])
    bump(iron, n.outputs["Fac"], strength=0.15, distance=0.01)
    nickel = material("nickel", (210, 210, 214), rough=0.18, spec=0.6, metal=1.0)
    objs = []
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        objs.append(
            tube(
                f"leg{k}",
                [
                    (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.32),
                    (math.cos(a) * 0.4, math.sin(a) * 0.4, 0.12),
                    (math.cos(a) * 0.46, math.sin(a) * 0.46, 0.0),
                ],
                0.04,
                iron,
                taper=(1.2, 0.8),
            )
        )
    base = cylinder("base", 0.42, 0.06, (0, 0, 0.33), segments=48)
    bevel(base, 0.02, 2)
    objs.append(give(base, nickel))
    prof = [
        (0.0, 0.36),
        (0.34, 0.36),
        (0.4, 0.5),
        (0.48, 0.78),
        (0.47, 1.0),
        (0.38, 1.18),
        (0.3, 1.25),
        (0.0, 1.25),
    ]
    body = smooth(lathe("belly", prof, steps=64), subdiv=1)
    objs.append(give(body, iron))
    objs.append(give(torus("ring", (0, 0, 0.8), 0.48, 0.025), nickel))
    collar = cylinder("collar", 0.34, 0.08, (0, 0, 1.29), segments=48)
    bevel(collar, 0.015, 2)
    objs.append(give(collar, nickel))
    top = cylinder("top", 0.29, 0.14, (0, 0, 1.4), segments=48, radius2=0.22)
    objs.append(give(top, iron))
    objs.append(give(cylinder("pipe", 0.1, 0.42, (0.05, 0.05, 1.66), segments=40), iron))
    objs.append(give(torus("pipe ring", (0.05, 0.05, 1.52), 0.105, 0.018), nickel))
    glow = material("glow", (255, 140, 40), rough=0.5)
    gb = bsdf(glow)
    gb.inputs["Emission Color"].default_value = (*lin((255, 128, 32)), 1)
    gb.inputs["Emission Strength"].default_value = 5.0
    door_at = Vector((-0.36, -0.33, 0.62))
    face = math.atan2(door_at.y, door_at.x)
    door = box("door", (0.04, 0.3, 0.26), door_at, (0, 0, face))
    bevel(door, 0.015, 2)
    objs.append(give(door, iron))
    for k, dz in enumerate((-0.07, 0.0, 0.07)):
        slot = box(
            f"slot{k}",
            (0.03, 0.2, 0.035),
            door_at + Vector((math.cos(face) * 0.012, math.sin(face) * 0.012, dz)),
            (0, 0, face),
        )
        objs.append(give(slot, glow))
    objs.append(
        give(
            sphere(
                "knob",
                door_at
                + Vector((math.cos(face) * 0.04, math.sin(face) * 0.04, 0))
                + Vector((-math.sin(face), math.cos(face), 0)) * 0.12,
                0.025,
            ),
            nickel,
        )
    )
    light = bpy.data.lights.new("fire", "POINT")
    light.energy = 18
    light.color = lin((255, 140, 60))
    light.shadow_soft_size = 0.1
    lo = bpy.data.objects.new("fire", light)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = door_at * 1.5 + Vector((0, 0, -0.1))
    return objs


def heating():
    stage(azimuth=-24, elevation=16)
    shiny_world()
    return stove()


# ---------------------------------------------------------------- clay


def clay():
    """A mound of dug clay with a spade stuck in it and two cut lumps before it."""
    stage(azimuth=-28, elevation=24)
    m = material("clay", (196, 108, 62), rough=0.35, spec=0.45, coat=0.3)
    n = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=5.0)
    wire(m, coords(m), n.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            n.outputs["Fac"],
            [(0.3, (170, 86, 48)), (0.55, (198, 110, 64)), (0.8, (220, 136, 86))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    drag = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=6.0,
        Distortion=2.0,
        Detail=2.0,
    )
    wire(m, coords(m), drag.inputs["Vector"])
    bump(
        m,
        math_node(m, "ADD", math_node(m, "MULTIPLY", drag.outputs["Fac"], 0.4), n.outputs["Fac"]),
        strength=0.3,
        distance=0.03,
    )
    mound = heap("clay mound", 0.78, 0.66, 3, power=1.25, rough=0.1, squash=(1.1, 0.95))
    objs = [give(mound, m)]
    for k, (x, y, turn) in enumerate(((-0.7, -0.6, 0.3), (-0.3, -0.78, -0.2))):
        cut_lump = box(f"cut{k}", (0.32, 0.24, 0.2), (x, y, 0.1), (0, 0, turn))
        bevel(cut_lump, 0.06, 4)
        tex = bpy.data.textures.new(f"cut{k}", "CLOUDS")
        tex.noise_scale = 0.3
        d = cut_lump.modifiers.new("slap", "DISPLACE")
        d.texture = tex
        d.strength = 0.03
        objs.append(give(smooth(cut_lump, subdiv=1), m))
    ash = material("ash", (170, 128, 82), rough=0.55, spec=0.3)
    blade_m = material("blade", (120, 122, 128), rough=0.35, spec=0.5, metal=0.8)
    lean = Vector((0.3, 0.12, 1.0)).normalized()
    foot = Vector((0.16, -0.06, 0.66))
    top = foot + lean * 1.05
    objs.append(tube("shaft", [foot[:], top[:]], 0.035, ash))
    grip = cylinder("grip", 0.03, 0.26, top[:], rotation=(0, math.pi / 2, 0.3), segments=20)
    objs.append(give(grip, ash))
    blade = box("blade", (0.3, 0.03, 0.34), (0, 0, 0))
    bevel(blade, 0.02, 2)
    blade.rotation_euler = (math.atan2(lean.y, lean.z), -math.atan2(lean.x, lean.z), 0.3)
    blade.location = (foot - lean * 0.12)[:]
    objs.append(give(blade, blade_m))
    return objs


# ---------------------------------------------------------------- limestone


def limestone():
    """A pile of rough limestone lumps, pale and pitted, as the quarry breaks it."""
    stage(azimuth=-30, elevation=26)
    m = material("limestone", (222, 216, 200), rough=0.9, spec=0.2)
    n = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=6.0, Roughness=0.65)
    wire(m, coords(m), n.inputs["Vector"])
    col = ramp(
        m,
        n.outputs["Fac"],
        [
            (0.3, (168, 160, 142)),
            (0.45, (204, 196, 178)),
            (0.6, (224, 218, 202)),
            (0.75, (236, 232, 220)),
        ],
    )
    pits = node(m, "ShaderNodeTexVoronoi", Scale=24.0)
    wire(m, coords(m), pits.inputs["Vector"])
    pit = maprange(m, pits.outputs["Distance"], 0.12, 0.04)
    col = mixc(m, math_node(m, "MULTIPLY", pit, 0.6), col, (140, 126, 100))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(
        m,
        math_node(m, "ADD", n.outputs["Fac"], math_node(m, "MULTIPLY", pit, -0.6)),
        strength=0.5,
        distance=0.03,
    )
    objs = []
    rnd = random.Random(4)
    for k, (x, y, z, r) in enumerate(
        (
            (-0.5, 0.05, 0.0, 0.36),
            (0.18, 0.12, 0.0, 0.4),
            (0.72, -0.05, 0.0, 0.3),
            (-0.18, -0.42, 0.0, 0.3),
            (0.42, -0.45, 0.0, 0.26),
            (-0.15, 0.12, 0.34, 0.34),
            (0.45, 0.08, 0.3, 0.28),
            (0.12, 0.1, 0.62, 0.26),
            (-0.75, -0.55, 0.0, 0.13),
            (0.85, -0.6, 0.0, 0.1),
        )
    ):
        o = facet_rock(f"lump{k}", (x, y, 0), r, seed=k * 11 + 3, points=26, bumpy=0.2)
        o.rotation_euler = (
            rnd.uniform(-0.2, 0.2),
            rnd.uniform(-0.2, 0.2),
            rnd.uniform(0, math.tau),
        )
        settle([o], z)
        objs.append(give(flat(o), m))
    return objs


# ---------------------------------------------------------------- sand


def heap_profile(R, H, power=1.6, steps=12):
    pts = [(0.0, 0.0), (R, 0.0)]
    for k in range(1, steps):
        t = k / steps
        r = R * (1 - t)
        pts.append((r, H * (1 - (r / R) ** power)))
    pts.append((0.0, H))
    return pts


def heap(name, R, H, seed, power=1.6, rough=0.06, squash=(1.0, 0.9)):
    o = lathe(name, heap_profile(R, H, power, 16), steps=64)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)
    bm.to_mesh(o.data)
    bm.free()
    o.scale = (*squash, 1)
    tex = bpy.data.textures.new(f"{name}tex", "CLOUDS")
    tex.noise_scale = 0.4
    d = o.modifiers.new("lumpy", "DISPLACE")
    d.texture = tex
    d.strength = rough
    d.direction = "Z"
    return smooth(o, subdiv=1)


def sand():
    stage(azimuth=-26, elevation=24)
    m = material("sand", (226, 190, 126), rough=0.9, spec=0.25)
    n = node(m, "ShaderNodeTexNoise", Scale=2.0, Detail=4.0)
    wire(m, coords(m), n.inputs["Vector"])
    col = ramp(
        m,
        n.outputs["Fac"],
        [(0.35, (206, 166, 100)), (0.55, (228, 192, 128)), (0.75, (240, 212, 156))],
    )
    grain = node(m, "ShaderNodeTexNoise", Scale=180.0, Detail=1.0)
    wire(m, coords(m), grain.inputs["Vector"])
    col = mixc(
        m,
        math_node(m, "MULTIPLY", maprange(m, grain.outputs["Fac"], 0.5, 0.75), 0.35),
        col,
        (150, 112, 64),
    )
    wire(m, col, bsdf(m).inputs["Base Color"])
    ripple = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="RINGS",
        _rings_direction="Z",
        Scale=5.0,
        Distortion=2.0,
        Detail=2.0,
    )
    wire(m, coords(m), ripple.inputs["Vector"])
    bump(
        m,
        math_node(
            m, "ADD", grain.outputs["Fac"], math_node(m, "MULTIPLY", ripple.outputs["Fac"], 0.4)
        ),
        strength=0.25,
        distance=0.01,
    )
    o = heap("sand", 1.0, 0.72, 3, power=1.35, rough=0.05, squash=(1.0, 0.86))
    return [give(o, m)]


# ---------------------------------------------------------------- electricity


def glowing(name, color, strength):
    m = material(name, color, rough=0.4)
    bsdf(m).inputs["Emission Color"].default_value = (*lin(color), 1)
    bsdf(m).inputs["Emission Strength"].default_value = strength
    return m


def extruded(name, outline, depth):
    """A flat shape of (x, z) points, stood upright and thickened `depth` along Y."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, -depth / 2, z)) for x, z in outline])
    made = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in made["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def electricity():
    """A bolt of lightning, glowing yellow, its point on the ground."""
    stage(azimuth=-24, elevation=14)
    shiny_world()
    outline = [
        (-0.1, 1.6),
        (0.44, 1.6),
        (0.12, 0.98),
        (0.46, 0.98),
        (-0.3, 0.0),
        (-0.02, 0.68),
        (-0.36, 0.68),
    ]
    bolt = extruded("bolt", outline, 0.16)
    bevel(bolt, 0.03, 3)
    m = material("bolt", (255, 206, 48), rough=0.3, spec=0.6, coat=0.4)
    bsdf(m).inputs["Emission Color"].default_value = (*lin((255, 214, 90)), 1)
    bsdf(m).inputs["Emission Strength"].default_value = 0.35
    give(bolt, m)
    bolt.rotation_euler = (0, 0, -0.35)
    return [bolt]


# ---------------------------------------------------------------- salt


def salt():
    stage(azimuth=-26, elevation=24)
    rnd = random.Random(8)
    base = material("saltbed", (236, 238, 240), rough=0.55, spec=0.4, sss=0.1)
    n = node(base, "ShaderNodeTexNoise", Scale=60.0, Detail=2.0)
    wire(base, coords(base), n.inputs["Vector"])
    wire(
        base,
        ramp(base, n.outputs["Fac"], [(0.3, (214, 220, 226)), (0.6, (244, 246, 248))]),
        bsdf(base).inputs["Base Color"],
    )
    bump(base, n.outputs["Fac"], strength=0.4, distance=0.01)
    o = heap("salt", 1.0, 0.9, 5, power=1.25, rough=0.04, squash=(1.0, 0.86))
    objs = [give(o, base)]
    crystal = material("crystal", (246, 248, 252), rough=0.12, spec=0.8, sss=0.15)
    wire(
        crystal,
        random_colour(crystal, [(0.0, (222, 230, 238)), (1.0, (255, 255, 255))]),
        bsdf(crystal).inputs["Base Color"],
    )
    R, H = 1.0, 0.9
    for k in range(230):
        r = R * math.sqrt(rnd.random()) * 0.98
        a = rnd.uniform(0, math.tau)
        z = H * (1 - (r / R) ** 1.25)
        s = rnd.uniform(0.045, 0.085)
        c = box(
            f"cube{k}",
            (s, s, s),
            (math.cos(a) * r, math.sin(a) * r * 0.86, z + s * 0.2),
            (rnd.uniform(0, 1.5), rnd.uniform(0, 1.5), rnd.uniform(0, 1.5)),
        )
        bevel(c, s * 0.08, 1)
        objs.append(give(flat(c), crystal))
    return objs


# ---------------------------------------------------------------- bricks


def bricks():
    stage(azimuth=-34, elevation=26)
    rnd = random.Random(6)
    m = material("brick", (170, 68, 46), rough=0.88, spec=0.25)
    col = random_colour(
        m, [(0.0, (146, 54, 36)), (0.4, (172, 70, 46)), (0.8, (190, 90, 58)), (1.0, (160, 80, 56))]
    )
    n = node(m, "ShaderNodeTexNoise", Scale=12.0, Detail=5.0)
    wire(m, coords(m), n.inputs["Vector"])
    col = mixc(
        m, math_node(m, "MULTIPLY", maprange(m, n.outputs["Fac"], 0.5, 0.7), 0.4), col, (96, 40, 30)
    )
    speck = node(m, "ShaderNodeTexVoronoi", Scale=40.0)
    wire(m, coords(m), speck.inputs["Vector"])
    col = mixc(
        m,
        math_node(m, "MULTIPLY", maprange(m, speck.outputs["Distance"], 0.08, 0.02), 0.5),
        col,
        (220, 190, 150),
    )
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, n.outputs["Fac"], strength=0.3, distance=0.01)
    L, W, H = 0.5, 0.24, 0.15
    gap = 0.012
    objs = []
    for level in range(4):
        z = level * (H + gap) + H / 2
        if level % 2 == 0:
            spots = [
                ((i - 0.5) * (L + gap), (j - 0.5) * (W + gap), (L, W, H))
                for i in range(2)
                for j in range(2)
            ]
        else:
            spots = [((k - 1.5) * (W + gap), 0.0, (W, L, H)) for k in range(4)]
        for x, y, size in spots:
            o = box(
                "brick",
                size,
                (x + rnd.uniform(-0.01, 0.01), y + rnd.uniform(-0.01, 0.01), z),
                (0, 0, rnd.uniform(-0.02, 0.02)),
            )
            bevel(o, 0.014, 2)
            objs.append(give(o, m))
    loose = box("loose", (L, W, H), (-0.35, -0.72, H / 2), (0, 0, 0.35))
    bevel(loose, 0.014, 2)
    objs.append(give(loose, m))
    return objs


# ---------------------------------------------------------------- cement


def cement():
    """Two paper sacks of cement, one laid across the other, with a heap of the grey powder and
    a mason's trowel in it."""
    stage(azimuth=-28, elevation=30)
    paper = material("sack", (176, 176, 172), rough=0.82, spec=0.25, sheen=0.2)
    x = axis(paper, "X")
    band = math_node(
        paper, "MULTIPLY", maprange(paper, x, -0.22, -0.18), maprange(paper, x, 0.22, 0.18)
    )
    col = mixc(paper, band, (184, 184, 180), (91, 92, 94))
    dust = node(paper, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0)
    wire(paper, coords(paper), dust.inputs["Vector"])
    col = mixc(
        paper,
        math_node(paper, "MULTIPLY", maprange(paper, dust.outputs["Fac"], 0.55, 0.7), 0.6),
        col,
        (196, 198, 200),
    )
    wire(paper, col, bsdf(paper).inputs["Base Color"])
    fib = node(paper, "ShaderNodeTexNoise", Scale=80.0, Detail=3.0)
    wire(paper, coords(paper), fib.inputs["Vector"])
    bump(paper, fib.outputs["Fac"], strength=0.08, distance=0.005)
    low = sack_shape("cement", 1.5, 0.95, 0.42, seed=2)
    low.rotation_euler = (0, 0, 0.12)
    low.location = (0.1, 0.25, 0.0)
    high = sack_shape("cement2", 1.4, 0.9, 0.38, seed=5)
    high.rotation_euler = (0, 0, -0.08)
    high.location = (0.12, 0.26, 0.34)
    objs = [give(low, paper), give(high, paper)]
    grey = material("powder", (172, 172, 170), rough=0.95, spec=0.2)
    n = node(grey, "ShaderNodeTexNoise", Scale=30.0, Detail=3.0)
    wire(grey, coords(grey), n.inputs["Vector"])
    bump(grey, n.outputs["Fac"], strength=0.3, distance=0.01)
    pile = heap("powder", 0.46, 0.34, 7, power=1.3, rough=0.03, squash=(1.1, 0.9))
    pile.location = (-0.78, -0.5, 0)
    objs.append(give(pile, grey))
    steel_m = material("trowel", (150, 154, 160), rough=0.3, spec=0.55, metal=0.9)
    beech = material("handle", (170, 120, 70), rough=0.5, spec=0.3, coat=0.3)
    blade = mesh_object(
        "trowel",
        _diamond_blade(0.56, 0.32),
    )
    blade.rotation_euler = (0.5, 0.0, -0.6)
    blade.location = (-0.66, -0.64, 0.3)
    objs.append(give(blade, steel_m))
    turn = blade.rotation_euler.to_matrix()
    heel = Vector(blade.location) + turn @ Vector((0.0, 0.0, 0.006))
    back = turn @ Vector((0.0, -1.0, 0.0))
    neck = heel + back * 0.08 + Vector((0, 0, 0.08))
    objs.append(tube("trowel neck", [heel[:], neck[:]], 0.012, steel_m))
    objs.append(tube("trowel handle", [neck[:], (neck + back * 0.24)[:]], 0.035, beech))
    return objs


def _diamond_blade(length, width):
    bm = bmesh.new()
    pts = [(0.0, 0.0), (width / 2, length * 0.35), (0.0, length), (-width / 2, length * 0.35)]
    verts = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, 0.012), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------- glass


def glass_mat(name="glass", tint=(186, 226, 208)):
    m = material(name, tint, rough=0.02, spec=0.6)
    b = bsdf(m)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.5
    return m


def pane_glass(name, low=(122, 186, 210), high=(208, 238, 247)):
    """Sheet glass as an icon shows it: pale sky reflected brighter towards its top and two white
    glints across it."""
    m = material(name, high, rough=0.04, spec=0.8, coat=1.0)
    x, z = axis(m, "X"), axis(m, "Z")
    u = math_node(m, "ADD", x, z)
    first = maprange(m, math_node(m, "ABSOLUTE", u), 0.075, 0.05)
    second = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", u, 0.22)), 0.035, 0.02)
    middle = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", x, z)), 0.42, 0.3)
    glint = math_node(m, "MULTIPLY", math_node(m, "MAXIMUM", first, second), middle)
    sky = mixc(m, maprange(m, u, -0.8, 0.8), low, high)
    wire(m, mixc(m, glint, sky, (252, 255, 255)), bsdf(m).inputs["Base Color"])
    b = bsdf(m)
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    wire(m, math_node(m, "MULTIPLY", glint, 0.5), b.inputs["Emission Strength"])
    return m


def glass():
    """Two sheets of glass standing in a timber sill, their green edges showing."""
    stage(azimuth=-30, elevation=20)
    shiny_world(strength=1.3)
    face = pane_glass("glass")
    edge = material("edge", (52, 150, 128), rough=0.08, spec=0.7, coat=1.0)
    rack = material("rack", (128, 88, 54), rough=0.6, spec=0.3)
    n = node(rack, "ShaderNodeTexNoise", Scale=2.0, Detail=6.0)
    wire(rack, coords(rack, scale=(1, 12, 12)), n.inputs["Vector"])
    wire(
        rack,
        ramp(
            rack,
            n.outputs["Fac"],
            [(0.35, (98, 64, 38)), (0.5, (128, 88, 54)), (0.7, (156, 112, 72))],
        ),
        bsdf(rack).inputs["Base Color"],
    )
    objs = [give(box("sill", (1.5, 0.36, 0.12), (0.06, 0.1, 0.06)), rack)]
    for k, (x, y, z, w, h) in enumerate(
        ((0.2, 0.2, 0.2, 1.18, 1.2), (-0.06, 0.0, 0.08, 1.24, 1.06))
    ):
        lean = 0.1
        pane = box(
            f"pane{k}",
            (w, 0.06, h),
            (x, y + math.sin(lean) * h / 2, z + math.cos(lean) * h / 2),
            (-lean, 0, 0),
        )
        pane.data.materials.append(face)
        pane.data.materials.append(edge)
        for poly in pane.data.polygons:
            poly.material_index = 0 if abs(poly.normal.y) > 0.9 else 1
        objs.append(pane)
    return objs


# ---------------------------------------------------------------- steel


def i_beam(name, length, height=0.56, flange=0.44, tf=0.07, tw=0.06):
    bm = bmesh.new()
    h, f, a, b = height / 2, flange / 2, tf, tw / 2
    outline = [
        (-f, -h),
        (f, -h),
        (f, -h + a),
        (b, -h + a),
        (b, h - a),
        (f, h - a),
        (f, h),
        (-f, h),
        (-f, h - a),
        (-b, h - a),
        (-b, -h + a),
        (-f, -h + a),
    ]
    verts = [bm.verts.new((-length / 2, y, z)) for y, z in outline]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(length, 0, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    return bevel(obj, 0.012, 2)


def steel():
    stage(azimuth=-38, elevation=24)
    shiny_world()
    m = material("steel", (118, 130, 146), rough=0.38, spec=0.5, metal=0.85)
    n = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=6.0)
    wire(m, coords(m), n.inputs["Vector"])
    col = ramp(
        m, n.outputs["Fac"], [(0.3, (72, 80, 96)), (0.5, (118, 130, 146)), (0.7, (150, 160, 172))]
    )
    geo = node(m, "ShaderNodeNewGeometry")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, geo.outputs["Normal"], sep.inputs[0])
    end = math_node(m, "GREATER_THAN", math_node(m, "ABSOLUTE", sep.outputs["X"]), 0.9)
    col = mixc(m, end, col, (196, 200, 206))
    wire(m, col, bsdf(m).inputs["Base Color"])
    wire(m, maprange(m, end, 0, 1, 0.4, 0.2), bsdf(m).inputs["Roughness"])
    objs = []
    for k, (y, z, dx) in enumerate(((-0.25, 0.28, 0.0), (0.25, 0.28, 0.12), (0.0, 0.84, -0.08))):
        o = i_beam(f"beam{k}", 1.9, height=0.56, flange=0.46)
        o.location = (dx, y, z)
        objs.append(give(o, m))
    return objs


# ---------------------------------------------------------------- castings


def cauldron():
    """A big cast-iron cauldron on three short legs with its iron bail over it."""
    m = material("iron pot", (56, 56, 60), rough=0.45, spec=0.5, metal=0.7, coat=0.2)
    n = node(m, "ShaderNodeTexNoise", Scale=30.0, Detail=3.0)
    wire(m, coords(m), n.inputs["Vector"])
    bump(m, n.outputs["Fac"], strength=0.25, distance=0.008)
    big = node(m, "ShaderNodeTexNoise", Scale=3.0, Detail=4.0)
    wire(m, coords(m), big.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            big.outputs["Fac"],
            [(0.35, (40, 40, 44)), (0.55, (60, 60, 64)), (0.75, (84, 82, 80))],
        ),
        bsdf(m).inputs["Base Color"],
    )
    body = lathe(
        "cauldron",
        [
            (0.0, 0.14),
            (0.22, 0.15),
            (0.4, 0.22),
            (0.5, 0.36),
            (0.52, 0.5),
            (0.48, 0.66),
            (0.44, 0.72),
            (0.47, 0.75),
            (0.48, 0.79),
            (0.44, 0.8),
            (0.4, 0.74),
            (0.0, 0.72),
        ],
        steps=72,
    )
    objs = [give(smooth(body, subdiv=1), m)]
    for k in range(3):
        a = k * math.tau / 3 + math.pi / 6
        x, y = math.cos(a), math.sin(a)
        objs.append(
            tube(
                f"leg{k}",
                [(x * 0.3, y * 0.3, 0.2), (x * 0.36, y * 0.36, 0.0)],
                0.05,
                m,
                taper=(1.2, 0.8),
            )
        )
    for side in (-1, 1):
        lug = torus(f"lug{side}", (side * 0.49, 0, 0.71), 0.05, 0.02, rotation=(math.pi / 2, 0, 0))
        objs.append(give(lug, m))
    bail = [
        (-0.49 * math.cos(k / 12 * math.pi), 0.0, 0.72 + 0.5 * math.sin(k / 12 * math.pi))
        for k in range(13)
    ]
    objs.append(tube("bail", bail, 0.022, m))
    return objs


def molten(name, strength=6.0):
    """Molten iron: glowing yellow-orange, hottest in its middle."""
    m = material(name, (255, 170, 60), rough=0.3, spec=0.4)
    b = bsdf(m)
    n = node(m, "ShaderNodeTexNoise", Scale=8.0, Detail=3.0)
    wire(m, coords(m), n.inputs["Vector"])
    glow = ramp(
        m, n.outputs["Fac"], [(0.35, (255, 96, 20)), (0.6, (255, 170, 50)), (0.8, (255, 230, 140))]
    )
    wire(m, glow, b.inputs["Base Color"])
    wire(m, glow, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    return m


def castings():
    """A foundry's moulding box of black sand, its cogwheel-shaped hollow full of glowing iron
    poured from a ladle above it."""
    from models_machines import gear

    stage(azimuth=-26, elevation=34)
    iron = material("flask", (70, 72, 78), rough=0.55, spec=0.45, metal=0.6)
    n = node(iron, "ShaderNodeTexNoise", Scale=30.0, Detail=3.0)
    wire(iron, coords(iron), n.inputs["Vector"])
    bump(iron, n.outputs["Fac"], strength=0.3, distance=0.008)
    sand = material("moulding sand", (58, 50, 44), rough=0.95, spec=0.1)
    grit = node(sand, "ShaderNodeTexNoise", Scale=60.0, Detail=4.0)
    wire(sand, coords(sand), grit.inputs["Vector"])
    bump(sand, grit.outputs["Fac"], strength=0.4, distance=0.006)
    hot = molten("molten iron")
    objs = []
    w, d, h, t = 1.5, 1.1, 0.36, 0.07
    for name, size, loc in (
        ("front", (w, t, h), (0, -d / 2 + t / 2, h / 2)),
        ("back", (w, t, h), (0, d / 2 - t / 2, h / 2)),
        ("left", (t, d, h), (-w / 2 + t / 2, 0, h / 2)),
        ("right", (t, d, h), (w / 2 - t / 2, 0, h / 2)),
    ):
        side = box(name, size, loc)
        bevel(side, 0.012, 2)
        objs.append(give(side, iron))
    for x in (-w / 2 - 0.05, w / 2 + 0.05):
        lug = box("lug", (0.1, 0.18, 0.08), (x, 0, h * 0.6))
        bevel(lug, 0.02, 2)
        objs.append(give(lug, iron))
    fill = box("sand", (w - 2 * t, d - 2 * t, h - 0.04), (0, 0, (h - 0.04) / 2))
    objs.append(give(fill, sand))
    cog, _, _ = gear("cast cog", 12, 0.075, 0.03, holes=4)
    cog.rotation_euler = (math.pi / 2, 0, 0.2)
    cog.location = (-0.12, -0.02, h - 0.035)
    objs.append(give(cog, hot))
    sprue = cylinder("sprue", 0.07, 0.03, (0.52, 0.3, h - 0.03), segments=32)
    objs.append(give(sprue, hot))
    objs.append(tube("runner", [(0.52, 0.3, h - 0.03), (0.3, 0.2, h - 0.03)], 0.03, hot))
    ladle_m = material("ladle", (60, 58, 58), rough=0.5, spec=0.4, metal=0.6)
    cup = lathe(
        "ladle",
        [(0.0, 0.0), (0.2, 0.0), (0.26, 0.08), (0.28, 0.3), (0.25, 0.3), (0.23, 0.1), (0.0, 0.06)],
        steps=48,
    )
    cup.rotation_euler = (0, -0.95, 0)
    cup.location = (0.95, 0.3, 0.86)
    objs.append(give(smooth(cup), ladle_m))
    melt = cylinder("melt", 0.23, 0.01, (0, 0, 0.22), segments=40)
    melt.parent = cup
    objs.append(give(melt, hot))
    objs.append(tube("ladle handle", [(1.12, 0.3, 0.84), (1.58, 0.3, 1.06)], 0.035, ladle_m))
    objs.append(
        tube(
            "pour",
            [(0.54, 0.3, 0.8), (0.52, 0.3, 0.62), (0.52, 0.3, 0.46), (0.52, 0.3, h)],
            0.03,
            hot,
            taper=(1.3, 0.8),
        )
    )
    light = bpy.data.lights.new("glow", "POINT")
    light.energy = 60
    light.color = lin((255, 150, 60))
    light.shadow_soft_size = 0.3
    lamp = bpy.data.objects.new("glow", light)
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location = (0.0, -0.1, h + 0.35)
    return objs


# ---------------------------------------------------------------- chemicals


def chemicals():
    stage(azimuth=-20, elevation=16)
    shiny_world(strength=1.3)
    g = glass_mat("flask", (236, 246, 244))
    prof = [
        (0.0, 0.0),
        (0.5, 0.0),
        (0.54, 0.05),
        (0.52, 0.14),
        (0.2, 0.8),
        (0.14, 0.88),
        (0.13, 1.18),
        (0.16, 1.21),
        (0.16, 1.24),
        (0.12, 1.24),
    ]
    body = lathe("flask", prof, steps=64)
    body.modifiers.new("wall", "SOLIDIFY").thickness = 0.025
    objs = [give(smooth(body, subdiv=1), g)]
    liquid = material("liquid", (60, 190, 80), rough=0.05, spec=0.5)
    lb = bsdf(liquid)
    lb.inputs["Transmission Weight"].default_value = 0.85
    lb.inputs["IOR"].default_value = 1.33
    lb.inputs["Emission Color"].default_value = (*lin((80, 220, 90)), 1)
    lb.inputs["Emission Strength"].default_value = 0.4
    lp = [(0.0, 0.03), (0.47, 0.03), (0.5, 0.08), (0.49, 0.15), (0.34, 0.5), (0.0, 0.5)]
    objs.append(give(smooth(lathe("liquid", lp, steps=64), subdiv=1), liquid))
    cork = material("cork", (186, 140, 90), rough=0.8)
    objs.append(give(cylinder("cork", 0.125, 0.16, (0, 0, 1.25), segments=32, radius2=0.14), cork))
    bubble = glass_mat("bubble", (220, 255, 220))
    rnd = random.Random(3)
    for k in range(6):
        z = rnd.uniform(0.12, 0.42)
        rr = (0.44 - (z - 0.15) * 0.4) * rnd.uniform(0.2, 0.8)
        a = rnd.uniform(-2.6, -0.6)
        objs.append(
            give(
                sphere(
                    f"bubble{k}", (math.cos(a) * rr, math.sin(a) * rr, z), rnd.uniform(0.02, 0.04)
                ),
                bubble,
            )
        )
    return objs


# ---------------------------------------------------------------- fertiliser


def ellipse_mask(m, cx, cz, rx, rz, angle):
    x = math_node(m, "SUBTRACT", axis(m, "X"), cx)
    z = math_node(m, "SUBTRACT", axis(m, "Z"), cz)
    c, s = math.cos(angle), math.sin(angle)
    u = math_node(m, "ADD", math_node(m, "MULTIPLY", x, c), math_node(m, "MULTIPLY", z, s))
    v = math_node(m, "SUBTRACT", math_node(m, "MULTIPLY", z, c), math_node(m, "MULTIPLY", x, s))
    d = math_node(
        m,
        "ADD",
        math_node(m, "POWER", math_node(m, "DIVIDE", u, rx), 2.0),
        math_node(m, "POWER", math_node(m, "DIVIDE", v, rz), 2.0),
    )
    return maprange(m, d, 1.0, 0.85)


def fertiliser():
    stage(azimuth=-24, elevation=20)
    rnd = random.Random(5)
    m = material("sack", (203, 181, 138), rough=0.8, spec=0.25, sheen=0.3)
    weave = node(m, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=60.0)
    wire(m, coords(m), weave.inputs["Vector"])
    weave2 = node(m, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="Z", Scale=60.0)
    wire(m, coords(m), weave2.inputs["Vector"])
    bump(
        m,
        math_node(m, "MULTIPLY", weave.outputs["Fac"], weave2.outputs["Fac"]),
        strength=0.15,
        distance=0.005,
    )
    front = maprange(m, axis(m, "Y"), -0.05, -0.2)
    z = axis(m, "Z")
    band = math_node(m, "MULTIPLY", maprange(m, z, 0.18, 0.2), maprange(m, z, 0.32, 0.3))
    leaf1 = ellipse_mask(m, -0.07, 0.62, 0.17, 0.07, 0.9)
    leaf2 = ellipse_mask(m, 0.09, 0.66, 0.15, 0.06, -0.7)
    stem = math_node(
        m,
        "MULTIPLY",
        maprange(m, math_node(m, "ABSOLUTE", axis(m, "X")), 0.025, 0.015),
        math_node(m, "MULTIPLY", maprange(m, z, 0.38, 0.4), maprange(m, z, 0.62, 0.6)),
    )
    mark = math_node(
        m, "MULTIPLY", math_node(m, "MAXIMUM", math_node(m, "MAXIMUM", leaf1, leaf2), stem), front
    )
    green = math_node(m, "MAXIMUM", band, mark)
    wire(m, mixc(m, green, (203, 181, 138), (64, 140, 64)), bsdf(m).inputs["Base Color"])
    prof = [
        (0.0, 0.0),
        (0.36, 0.0),
        (0.44, 0.06),
        (0.48, 0.3),
        (0.47, 0.62),
        (0.42, 0.85),
        (0.28, 0.98),
        (0.13, 1.05),
        (0.11, 1.1),
        (0.2, 1.22),
        (0.16, 1.28),
        (0.0, 1.24),
    ]
    sack = lathe("sack", prof, steps=48, scale=(1.0, 0.72, 1.0))
    for v in sack.data.vertices:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.012
    objs = [give(smooth(sack, subdiv=2), m)]
    twine = material("twine", (170, 130, 80), rough=0.8)
    objs.append(give(torus("tie", (0, 0, 1.07), 0.12, 0.025, scale=(1.0, 0.75, 1.0)), twine))
    soil = material("soil", (92, 64, 44), rough=0.95)
    n = node(soil, "ShaderNodeTexNoise", Scale=20.0, Detail=4.0)
    wire(soil, coords(soil), n.inputs["Vector"])
    bump(soil, n.outputs["Fac"], strength=0.5, distance=0.02)
    mound = heap("soil", 0.32, 0.14, 2, power=1.5, rough=0.02)
    mound.location = (0.62, -0.38, 0)
    objs.append(give(mound, soil))
    sprout = material("sprout", (80, 150, 56), rough=0.5, sheen=0.3)
    base = Vector((0.62, -0.38, 0.12))
    objs.append(
        tube(
            "stem",
            [base[:], (base + Vector((0.0, 0, 0.18)))[:], (base + Vector((-0.02, 0, 0.34)))[:]],
            0.018,
            sprout,
        )
    )
    for _side, rot in ((1, 0.0), (-1, math.pi)):
        leaf = leaf_mesh("leaf", 0.26, 0.11, fold=0.2, curl=0.25)
        leaf.location = base + Vector((-0.02, 0, 0.33))
        leaf.rotation_euler = (0, -0.5, rot + 0.3)
        objs.append(give(leaf, sprout))
    pellet = material("pellet", (226, 228, 232), rough=0.4, spec=0.5)
    for k in range(14):
        a = rnd.uniform(-2.8, -1.0)
        r = rnd.uniform(0.45, 0.75)
        objs.append(
            give(
                sphere(
                    f"pellet{k}",
                    (math.cos(a) * r, math.sin(a) * r * 0.8, 0.025),
                    0.03,
                    segments=12,
                    rings=8,
                ),
                pellet,
            )
        )
    return objs


MODELS = {
    "wood chips": wood_chips,
    "iron ore": iron_ore,
    "copper": copper,
    "gold": gold,
    "silver": silver,
    "diamonds": diamonds,
    "precious metals": precious_metals,
    "bullion": bullion,
    "oil": oil,
    "electricity": electricity,
    "gas": gas,
    "fuel": fuel,
    "boiler fuel": boiler_fuel,
    "heating": heating,
    "clay": clay,
    "limestone": limestone,
    "sand": sand,
    "salt": salt,
    "bricks": bricks,
    "cement": cement,
    "glass": glass,
    "steel": steel,
    "castings": castings,
    "chemicals": chemicals,
    "fertiliser": fertiliser,
}
