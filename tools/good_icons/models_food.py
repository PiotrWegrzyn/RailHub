"""Food, drink and ceramics as small models on the layout, one function a good."""

import math
import random

import bmesh
import bpy
from lib import (
    apply_mods,
    bevel,
    blend,
    box,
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
from mathutils import Matrix, Vector
from models import axis, flat_shape, group, maprange, math_node, mixc, torus

# ---------------------------------------------------------------- helpers


def sharp(obj, degrees=35):
    """Smooth shading with the edges sharper than `degrees` kept crisp."""
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.set_sharp_from_angle(angle=math.radians(degrees))
    return obj


def bake(obj):
    """Moves the object's transform into its mesh, so its own coordinates are the world's."""
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    return obj


def see_through(*objs):
    """Glass lets the sun through to what is inside it (Cycles draws no caustics)."""
    for o in objs:
        o.visible_shadow = False
    return objs[0]


def glass(name, tint=(236, 242, 242), rough=0.03, ior=1.5):
    m = material(name, tint, rough=rough, spec=0.5)
    bsdf(m).inputs["Transmission Weight"].default_value = 1.0
    bsdf(m).inputs["IOR"].default_value = ior
    return m


def liquid(name, color, transmission=0.5, sss=0.0, rough=0.05, radius=(1.0, 0.45, 0.12), scale=0.2):
    m = material(name, color, rough=rough, spec=0.5)
    b = bsdf(m)
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = 1.33
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = radius
        b.inputs["Subsurface Scale"].default_value = scale
    return m


def vessel(name, outer, inner, steps=96, loc=(0, 0, 0)):
    """A hollow body of revolution: `outer` from the bottom middle up to the rim, `inner` from
    the rim down to the middle of the floor."""
    return sharp(lathe(name, outer + inner, steps=steps, loc=loc), 40)


def cut(obj, cutter, mat, operation="DIFFERENCE"):
    """Cuts `cutter` out of `obj` (or keeps only where they meet); the new faces take `mat`."""
    give(cutter, mat)
    mod = obj.modifiers.new("cut", "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.material_mode = "TRANSFER"
    mod.object = cutter
    apply_mods(obj)
    bpy.data.objects.remove(cutter)
    return obj


def wedge(name, start, end, radius=3.0, low=-1.0, high=3.0):
    """A prism from the Z axis out between two angles, for cutting wedges."""
    bm = bmesh.new()
    for z in (low, high):
        bm.verts.new((0, 0, z))
        steps = 8
        for k in range(steps + 1):
            a = start + (end - start) * k / steps
            bm.verts.new((radius * math.cos(a), radius * math.sin(a), z))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    return mesh_object(name, bm)


def capsule_curve(name, points, radii, mat, resolution=16):
    """A bevelled NURBS curve through points with a radius at each."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 8
    cu.use_fill_caps = True
    cu.resolution_u = resolution
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co, r in zip(sp.points, points, radii, strict=False):
        p.co = (*co, 1)
        p.radius = r
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))
    obj = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(obj)
    cu.materials.append(mat)
    return obj


def radial(m, scale=(1, 1, 1), location=(0, 0, 0)):
    """The distance from the object's Z axis (or a point) in its own coordinates."""
    tc = node(m, "ShaderNodeTexCoord")
    mp = node(m, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Location"].default_value = location
    wire(m, tc.outputs["Object"], mp.inputs["Vector"])
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, mp.outputs["Vector"], sep.inputs[0])
    comb = node(m, "ShaderNodeCombineXYZ")
    wire(m, sep.outputs["X"], comb.inputs["X"])
    wire(m, sep.outputs["Y"], comb.inputs["Y"])
    ln = node(m, "ShaderNodeVectorMath", _operation="LENGTH")
    wire(m, comb.outputs[0], ln.inputs[0])
    return ln.outputs["Value"]


def band(m, value, low, high):
    """1 where low < value < high."""
    return math_node(
        m,
        "MULTIPLY",
        math_node(m, "GREATER_THAN", value, low),
        math_node(m, "LESS_THAN", value, high),
    )


def noisy(m, scale, stops, detail=3.0, space="Object"):
    n = node(m, "ShaderNodeTexNoise", Scale=scale, Detail=detail)
    wire(m, coords(m, space), n.inputs["Vector"])
    return ramp(m, n.outputs["Fac"], stops), n.outputs["Fac"]


def wood(name, color=(196, 150, 98), dark=(150, 104, 62), scale=(1, 8, 8), direction="X"):
    m = material(name, color, rough=0.62, spec=0.3)
    wave = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="RINGS",
        _rings_direction=direction,
        Scale=1.0,
        Distortion=3.0,
        Detail=3.0,
    )
    wire(m, coords(m, scale=scale), wave.inputs["Vector"])
    light = tuple(min(255, c + 22) for c in color)
    wire(
        m,
        ramp(m, wave.outputs["Fac"], [(0.0, light), (0.55, color), (1.0, dark)]),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, wave.outputs["Fac"], strength=0.06, distance=0.01)
    return m


def displace_rim(obj, below, amount, waves, seed=1):
    """Ripples the vertices under height `below` outwards and down like a cloth hem."""
    rnd = random.Random(seed)
    phase = rnd.uniform(0, math.tau)
    for v in obj.data.vertices:
        if v.co.z < below:
            t = below - v.co.z
            a = math.atan2(v.co.y, v.co.x)
            w = math.sin(a * waves + phase) + 0.35 * math.sin(a * waves * 2.3 + phase * 1.7)
            r = Vector((v.co.x, v.co.y, 0))
            if r.length > 1e-6:
                v.co += r.normalized() * w * amount * t * 4
            v.co.z += -abs(w) * amount * t * 2
    return obj


# ---------------------------------------------------------------- honey


def honey():
    stage(azimuth=-24, elevation=16)
    outer = [
        (0.0, 0.0),
        (0.34, 0.0),
        (0.39, 0.02),
        (0.415, 0.07),
        (0.42, 0.14),
        (0.42, 0.6),
        (0.41, 0.67),
        (0.38, 0.72),
        (0.33, 0.76),
        (0.3, 0.78),
        (0.3, 0.9),
    ]
    inner = [
        (0.27, 0.9),
        (0.27, 0.79),
        (0.3, 0.765),
        (0.36, 0.72),
        (0.39, 0.66),
        (0.395, 0.6),
        (0.395, 0.14),
        (0.39, 0.08),
        (0.36, 0.05),
        (0.0, 0.045),
    ]
    jar = vessel("jar", outer, inner)
    see_through(give(jar, glass("jar_glass", (240, 236, 226))))
    hm = liquid(
        "honey",
        (232, 150, 26),
        transmission=0.0,
        sss=0.6,
        rough=0.1,
        radius=(1.0, 0.5, 0.1),
        scale=0.06,
    )
    bsdf(hm).inputs["Coat Weight"].default_value = 0.5
    gold, _ = noisy(hm, 3.0, [(0.3, (212, 122, 12)), (0.7, (246, 178, 44))])
    wire(hm, gold, bsdf(hm).inputs["Base Color"])
    fill = sharp(
        lathe(
            "fill",
            [
                (0.0, 0.05),
                (0.355, 0.05),
                (0.385, 0.08),
                (0.39, 0.14),
                (0.39, 0.6),
                (0.385, 0.65),
                (0.36, 0.69),
                (0.0, 0.7),
            ],
            steps=96,
        ),
        50,
    )
    give(fill, hm)
    cloth_prof = [
        (0.0, 0.975),
        (0.2, 0.975),
        (0.29, 0.965),
        (0.325, 0.94),
        (0.318, 0.9),
        (0.31, 0.88),
        (0.34, 0.85),
        (0.39, 0.81),
        (0.45, 0.77),
    ]
    cloth = lathe("cloth", cloth_prof, steps=128)
    displace_rim(cloth, 0.89, 0.018, 7)
    cloth.modifiers.new("thick", "SOLIDIFY").thickness = 0.012
    smooth(cloth, subdiv=1)
    cm = material("gingham", (240, 234, 222), rough=0.8, sheen=0.4)
    k = 9.0
    sx = math_node(
        cm, "GREATER_THAN", math_node(cm, "FRACT", math_node(cm, "MULTIPLY", axis(cm, "X"), k)), 0.5
    )
    sy = math_node(
        cm, "GREATER_THAN", math_node(cm, "FRACT", math_node(cm, "MULTIPLY", axis(cm, "Y"), k)), 0.5
    )
    checks = ramp(
        cm,
        math_node(cm, "MULTIPLY", math_node(cm, "ADD", sx, sy), 0.5),
        [(0.0, (242, 236, 224)), (0.5, (220, 120, 108)), (1.0, (180, 36, 34))],
        constant=True,
    )
    wire(cm, checks, bsdf(cm).inputs["Base Color"])
    give(cloth, cm)
    string = torus("string", (0, 0, 0.885), 0.318, 0.014)
    give(string, material("string", (204, 176, 120), rough=0.8))
    return [jar, fill, cloth, string]


# ---------------------------------------------------------------- cans


def tin(name, label, stripe):
    m = material(name, (208, 210, 214), rough=0.25, spec=0.6, metal=1.0)
    z = axis(m, "Z")
    on = band(m, z, 0.075, 0.345)
    mid = band(m, z, 0.18, 0.25)
    lines = math_node(m, "ADD", band(m, z, 0.165, 0.172), band(m, z, 0.258, 0.265))
    col = mixc(m, mid, label, stripe)
    col = mixc(m, lines, col, (214, 176, 84))
    col = mixc(m, on, (208, 210, 214), col)
    wire(m, col, bsdf(m).inputs["Base Color"])
    wire(m, math_node(m, "SUBTRACT", 1.0, on), bsdf(m).inputs["Metallic"])
    wire(
        m,
        math_node(m, "ADD", 0.25, math_node(m, "MULTIPLY", on, 0.25)),
        bsdf(m).inputs["Roughness"],
    )
    wave = node(
        m, "ShaderNodeTexWave", _wave_type="RINGS", _rings_direction="Z", Scale=7.0, Distortion=0.0
    )
    wire(m, coords(m), wave.inputs["Vector"])
    bump(
        m,
        math_node(m, "MULTIPLY", wave.outputs["Fac"], math_node(m, "GREATER_THAN", z, 0.41)),
        strength=0.25,
        distance=0.01,
    )
    return m


def can(name, loc, mat, rotation=0.0):
    prof = [
        (0.0, 0.0),
        (0.27, 0.0),
        (0.29, 0.008),
        (0.3, 0.025),
        (0.296, 0.04),
        (0.3, 0.055),
        (0.3, 0.365),
        (0.296, 0.38),
        (0.3, 0.395),
        (0.302, 0.412),
        (0.29, 0.42),
        (0.275, 0.412),
        (0.272, 0.405),
        (0.0, 0.405),
    ]
    o = sharp(lathe(name, prof, steps=72), 50)
    o.location = loc
    o.rotation_euler = (0, 0, rotation)
    return give(o, mat)


def cans():
    stage(azimuth=-26, elevation=18)
    m = tin("tin", (190, 42, 34), (240, 226, 186))
    return [
        can("can1", (-0.31, 0, 0), m, 0.3),
        can("can2", (0.31, 0, 0), m, 1.4),
        can("can3", (0.0, 0, 0.42), m, 2.2),
    ]


# ---------------------------------------------------------------- dairy products


def rind():
    m = material("rind", (232, 178, 50), rough=0.45, spec=0.4, coat=0.2)
    col, _ = noisy(m, 5.0, [(0.3, (218, 156, 38)), (0.7, (238, 188, 62))])
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def paste():
    m = material("paste", (248, 220, 128), rough=0.55, spec=0.3, sss=0.2)
    vor = node(m, "ShaderNodeTexVoronoi", Scale=5.0)
    wire(m, coords(m), vor.inputs["Vector"])
    hole = maprange(m, vor.outputs["Distance"], 0.16, 0.1)
    wire(m, mixc(m, hole, (248, 220, 128), (214, 172, 78)), bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MULTIPLY", hole, -1.0), strength=0.6, distance=0.04)
    return m


def wheel(name):
    prof = [
        (0.0, 0.0),
        (0.62, 0.0),
        (0.68, 0.025),
        (0.705, 0.08),
        (0.715, 0.2),
        (0.705, 0.32),
        (0.68, 0.375),
        (0.62, 0.4),
        (0.0, 0.4),
    ]
    return lathe(name, prof, steps=96)


def dairy_products():
    stage(azimuth=-26, elevation=28)
    gap = math.atan2(-0.9, -0.45)
    half = math.radians(28)
    body = give(wheel("cheese"), rind())
    cut(body, wedge("cutter", gap - half, gap + half), paste())
    sharp(body, 35)
    piece = give(wheel("wedge"), rind())
    cut(
        piece,
        wedge("keep", gap - half + 0.03, gap + half - 0.03, radius=0.69, low=0.004, high=0.396),
        paste(),
        "INTERSECT",
    )
    sharp(piece, 35)
    d = Vector((math.cos(gap), math.sin(gap), 0))
    piece.location = d * 0.5 + Vector((0.32, -0.05, 0))
    piece.rotation_euler = (0, 0, 0.0)
    return [body, piece]


# ---------------------------------------------------------------- sausages


def sausages():
    stage(azimuth=-22, elevation=42)
    skin = material("skin", (170, 76, 50), rough=0.32, spec=0.5, coat=0.35, sss=0.15)
    col, _fac = noisy(
        skin, 9.0, [(0.3, (138, 54, 36)), (0.55, (172, 80, 52)), (0.8, (198, 112, 74))]
    )
    wire(skin, col, bsdf(skin).inputs["Base Color"])
    wr = node(
        skin,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Y",
        Scale=6.0,
        Distortion=6.0,
        Detail=2.0,
    )
    wire(skin, coords(skin), wr.inputs["Vector"])
    bump(skin, wr.outputs["Fac"], strength=0.12, distance=0.01)
    twine = material("twine", (226, 204, 160), rough=0.85)
    r = 0.17

    def path(t):
        a = math.radians(200) - t * math.tau * 1.08
        lift = max(0.0, t - 0.93) / 0.07 * 0.2 if t > 0.93 else 0.0
        return Vector((0.68 * math.cos(a), 0.55 * math.sin(a), r + lift))

    n = 6
    objs = []
    for k in range(n):
        t0, t1 = k / n + 0.01, (k + 1) / n - 0.01
        pts = [path(t0 + (t1 - t0) * s)[:] for s in (0, 0.08, 0.3, 0.5, 0.7, 0.92, 1)]
        radii = [0.3, 0.82, 1.0, 1.04, 1.0, 0.82, 0.3]
        objs.append(capsule_curve(f"sausage{k}", pts, [x * r for x in radii], skin))
        if k < n - 1:
            a, b = path((k + 1) / n - 0.018), path((k + 1) / n + 0.018)
            objs.append(
                tube(
                    f"tie{k}", [a[:], ((a + b) / 2 + Vector((0, 0, 0.015)))[:], b[:]], 0.035, twine
                )
            )
    return objs


# ---------------------------------------------------------------- meat


def meat():
    stage(azimuth=-30, elevation=24)
    parts = [
        sphere("ham", (0.25, 0, 0.44), 0.5, scale=(1.15, 0.92, 0.88)),
        sphere("mid", (-0.25, 0, 0.36), 0.36, scale=(1.2, 0.85, 0.85)),
        sphere("shank", (-0.62, 0, 0.3), 0.2, scale=(1.4, 0.9, 0.95)),
    ]
    body = bake(blend(parts, "ham", voxel=0.014, smooth_iters=10, factor=0.7))
    skin = material("glaze", (186, 98, 46), rough=0.35, spec=0.45, coat=0.4)
    x, z = axis(skin, "X"), axis(skin, "Z")
    u = math_node(skin, "FRACT", math_node(skin, "MULTIPLY", math_node(skin, "ADD", x, z), 5.0))
    v = math_node(
        skin, "FRACT", math_node(skin, "MULTIPLY", math_node(skin, "SUBTRACT", x, z), 5.0)
    )
    lu = maprange(
        skin, math_node(skin, "ABSOLUTE", math_node(skin, "SUBTRACT", u, 0.5)), 0.44, 0.49
    )
    lv = maprange(
        skin, math_node(skin, "ABSOLUTE", math_node(skin, "SUBTRACT", v, 0.5)), 0.44, 0.49
    )
    score = math_node(skin, "MAXIMUM", lu, lv)
    col, _ = noisy(skin, 6.0, [(0.3, (160, 76, 34)), (0.55, (190, 102, 48)), (0.8, (214, 136, 70))])
    col = mixc(skin, score, col, (118, 52, 24))
    wire(skin, col, bsdf(skin).inputs["Base Color"])
    bump(skin, math_node(skin, "MULTIPLY", score, -1.0), strength=0.4, distance=0.02)
    give(body, skin)
    face_x = 0.62
    cutter = box("cutter", (2, 3, 3), (face_x + 1, 0, 0.4))
    cut(body, cutter, material("tmp", (255, 0, 0)))
    ys = [v.co.y for v in body.data.vertices if abs(v.co.x - face_x) < 2e-3]
    zs = [v.co.z for v in body.data.vertices if abs(v.co.x - face_x) < 2e-3]
    ry, rz, zc = (max(ys) - min(ys)) / 2, (max(zs) - min(zs)) / 2, (max(zs) + min(zs)) / 2
    fm = material("cutface", (222, 116, 104), rough=0.5, spec=0.35, sss=0.25)
    tc = node(fm, "ShaderNodeTexCoord")
    mp = node(fm, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1, 1 / ry, 1 / rz)
    mp.inputs["Location"].default_value = (0, 0, -zc / rz)
    wire(fm, tc.outputs["Object"], mp.inputs["Vector"])
    sep = node(fm, "ShaderNodeSeparateXYZ")
    wire(fm, mp.outputs["Vector"], sep.inputs[0])
    comb = node(fm, "ShaderNodeCombineXYZ")
    wire(fm, sep.outputs["Y"], comb.inputs["Y"])
    wire(fm, sep.outputs["Z"], comb.inputs["Z"])
    ln = node(fm, "ShaderNodeVectorMath", _operation="LENGTH")
    wire(fm, comb.outputs[0], ln.inputs[0])
    d = ln.outputs["Value"]
    pink, _ = noisy(
        fm, 7.0, [(0.3, (206, 98, 90)), (0.6, (226, 122, 110)), (0.85, (236, 150, 136))]
    )
    col = mixc(fm, maprange(fm, d, 0.74, 0.79), pink, (246, 230, 214))
    col = mixc(fm, maprange(fm, d, 0.9, 0.95), col, (176, 90, 44))
    wire(fm, col, bsdf(fm).inputs["Base Color"])
    body.data.materials[1] = fm
    sharp(body, 40)
    bone = material("bone", (240, 232, 214), rough=0.45, spec=0.35)
    objs = [body]
    objs.append(
        give(cylinder("bone", 0.075, 0.42, (-0.92, 0, 0.32), (0, math.pi / 2 + 0.12, 0), 32), bone)
    )
    objs.append(give(sphere("knob1", (-1.12, 0.05, 0.35), 0.075), bone))
    objs.append(give(sphere("knob2", (-1.12, -0.05, 0.35), 0.075), bone))
    return group(objs, rotation=(0, 0, math.pi + math.radians(32)))


# ---------------------------------------------------------------- juice


def juice():
    stage(azimuth=-24, elevation=16)
    outer = [(0.0, 0.0), (0.28, 0.0), (0.3, 0.015), (0.305, 0.06), (0.36, 0.95)]
    inner = [(0.345, 0.95), (0.29, 0.09), (0.0, 0.085)]
    objs = [see_through(give(vessel("tumbler", outer, inner), glass("glass")))]
    jm = liquid(
        "juice",
        (246, 140, 16),
        transmission=0.0,
        sss=0.6,
        rough=0.08,
        radius=(1.0, 0.45, 0.1),
        scale=0.06,
    )
    col, _ = noisy(jm, 14.0, [(0.3, (242, 128, 12)), (0.7, (250, 160, 34))])
    wire(jm, col, bsdf(jm).inputs["Base Color"])
    fill = sharp(
        lathe("fill", [(0.0, 0.09), (0.288, 0.09), (0.337, 0.8), (0.0, 0.8)], steps=96), 50
    )
    objs.append(give(fill, jm))
    sm = material("slice", (250, 170, 40), rough=0.4, spec=0.4, sss=0.4)
    rr = radial(sm, scale=(1 / 0.25, 1 / 0.25, 1))
    grad = node(sm, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(sm, coords(sm), grad.inputs["Vector"])
    seg = math_node(sm, "FRACT", math_node(sm, "MULTIPLY", grad.outputs["Fac"], 10.0))
    membrane = maprange(
        sm, math_node(sm, "ABSOLUTE", math_node(sm, "SUBTRACT", seg, 0.5)), 0.42, 0.47
    )
    pulp = mixc(sm, membrane, (250, 164, 34), (252, 226, 170))
    col = mixc(sm, maprange(sm, rr, 0.72, 0.76), pulp, (250, 236, 206))
    col = mixc(sm, maprange(sm, rr, 0.86, 0.89), col, (236, 120, 18))
    col = mixc(sm, maprange(sm, rr, 0.0, 0.12), (250, 236, 206), col)
    wire(sm, col, bsdf(sm).inputs["Base Color"])
    sl = cylinder("slice", 0.25, 0.05, (0.38, 0.0, 0.93), (math.pi / 2, 0, 0), 64)
    bevel(sl, 0.012, 2)
    objs.append(give(sl, sm))
    return objs


# ---------------------------------------------------------------- cola


def cola():
    stage(azimuth=-22, elevation=12)
    outer = [
        (0.0, 0.0),
        (0.19, 0.0),
        (0.215, 0.02),
        (0.225, 0.07),
        (0.225, 0.3),
        (0.205, 0.4),
        (0.2, 0.46),
        (0.215, 0.56),
        (0.215, 0.66),
        (0.19, 0.76),
        (0.14, 0.88),
        (0.1, 0.98),
        (0.085, 1.08),
        (0.088, 1.12),
        (0.1, 1.135),
        (0.1, 1.16),
        (0.088, 1.17),
    ]
    inner = [
        (0.075, 1.17),
        (0.073, 1.08),
        (0.087, 0.98),
        (0.127, 0.88),
        (0.177, 0.76),
        (0.202, 0.66),
        (0.202, 0.56),
        (0.187, 0.46),
        (0.192, 0.4),
        (0.212, 0.3),
        (0.212, 0.07),
        (0.0, 0.05),
    ]
    objs = [see_through(give(vessel("bottle", outer, inner), glass("glass", (226, 240, 232))))]
    cm = liquid("cola", (58, 20, 8), transmission=0.55, rough=0.04)
    fill_prof = [
        (0.0, 0.055),
        (0.209, 0.055),
        (0.209, 0.3),
        (0.189, 0.4),
        (0.184, 0.46),
        (0.199, 0.56),
        (0.199, 0.66),
        (0.174, 0.76),
        (0.124, 0.88),
        (0.084, 0.98),
        (0.0, 0.985),
    ]
    objs.append(give(sharp(lathe("fill", fill_prof, steps=96), 50), cm))
    label = material("label", (196, 32, 30), rough=0.45, spec=0.4)
    z = axis(label, "Z")
    lines = math_node(label, "ADD", band(label, z, 0.27, 0.285), band(label, z, 0.455, 0.47))
    wire(
        label, mixc(label, lines, (196, 32, 30), (244, 236, 222)), bsdf(label).inputs["Base Color"]
    )
    lab = lathe(
        "label",
        [
            (0.0, 0.25),
            (0.229, 0.25),
            (0.229, 0.3),
            (0.209, 0.4),
            (0.204, 0.46),
            (0.219, 0.5),
            (0.0, 0.5),
        ],
        steps=96,
    )
    objs.append(give(sharp(lab, 50), label))
    cap = material("cap", (200, 36, 32), rough=0.3, spec=0.6, metal=0.5)
    crown = cylinder("crown", 0.108, 0.05, (0, 0, 1.165), segments=21)
    for v in crown.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        if v.co.z < 0:
            f = 1.0 + 0.08 * math.cos(a * 21)
            v.co.x *= f
            v.co.y *= f
    bevel(crown, 0.008, 2)
    objs.append(give(crown, cap))
    gx, gy = 0.36, -0.24
    gl = vessel(
        "tall",
        [(0.0, 0.0), (0.14, 0.0), (0.15, 0.02), (0.17, 0.62)],
        [(0.155, 0.62), (0.138, 0.07), (0.0, 0.06)],
        loc=(gx, gy, 0),
    )
    objs.append(see_through(give(gl, glass("tallglass"))))
    objs.append(
        give(
            sharp(
                lathe(
                    "tallfill",
                    [(0.0, 0.065), (0.136, 0.07), (0.158, 0.52), (0.0, 0.52)],
                    steps=96,
                    loc=(gx, gy, 0),
                ),
                50,
            ),
            cm,
        )
    )
    ice = glass("ice", (236, 244, 248), rough=0.12, ior=1.31)
    for k, (dx, dy, rz) in enumerate(((-0.05, 0.03, 0.4), (0.05, -0.04, 1.1))):
        cube = box(f"ice{k}", (0.11, 0.11, 0.11), (gx + dx, gy + dy, 0.53), rotation=(0.3, 0.2, rz))
        bevel(cube, 0.015, 2)
        objs.append(give(cube, ice))
    straw = material("straw", (244, 240, 232), rough=0.4, spec=0.4)
    sz = axis(straw, "Z")
    stripe = math_node(
        straw, "GREATER_THAN", math_node(straw, "FRACT", math_node(straw, "MULTIPLY", sz, 9.0)), 0.5
    )
    wire(
        straw, mixc(straw, stripe, (244, 240, 232), (206, 36, 34)), bsdf(straw).inputs["Base Color"]
    )
    objs.append(
        tube(
            "straw",
            [(gx - 0.02, gy + 0.04, 0.12), (gx + 0.06, gy + 0.02, 0.62), (gx + 0.12, gy, 0.86)],
            0.018,
            straw,
        )
    )
    return objs


# ---------------------------------------------------------------- beer


def beer():
    stage(azimuth=-26, elevation=14)
    outer = [(0.0, 0.0), (0.32, 0.0), (0.34, 0.02), (0.345, 0.06), (0.345, 0.9)]
    inner = [(0.305, 0.9), (0.305, 0.12), (0.0, 0.11)]
    mug = lathe("mug", outer + inner, steps=14)
    sharp(mug, 20)
    gm = glass("glass", (240, 242, 232))
    objs = [see_through(give(mug, gm))]
    bm = liquid(
        "beer",
        (242, 186, 40),
        transmission=0.2,
        sss=0.6,
        rough=0.05,
        radius=(1.0, 0.7, 0.15),
        scale=0.08,
    )
    objs.append(
        give(
            sharp(
                lathe("fill", [(0.0, 0.115), (0.3, 0.115), (0.3, 0.78), (0.0, 0.78)], steps=14), 20
            ),
            bm,
        )
    )
    foam = material("foam", (248, 244, 230), rough=0.85, spec=0.2, sss=0.3)
    fp = [
        (0.0, 0.76),
        (0.302, 0.76),
        (0.305, 0.86),
        (0.33, 0.9),
        (0.36, 0.92),
        (0.365, 0.95),
        (0.34, 0.99),
        (0.26, 1.03),
        (0.12, 1.05),
        (0.0, 1.055),
    ]
    f = smooth(lathe("foam", fp, steps=64), subdiv=1)
    disp = f.modifiers.new("lumps", "DISPLACE")
    tex = bpy.data.textures.new("lumps", "CLOUDS")
    tex.noise_scale = 0.12
    disp.texture = tex
    disp.strength = 0.03
    disp.mid_level = 0.5
    n = node(foam, "ShaderNodeTexVoronoi", Scale=40.0)
    wire(foam, coords(foam), n.inputs["Vector"])
    bump(foam, n.outputs["Distance"], strength=0.3, distance=0.01)
    objs.append(give(f, foam))
    objs.append(
        see_through(
            tube(
                "handle",
                [(0.3, 0, 0.78), (0.56, 0, 0.76), (0.62, 0, 0.5), (0.56, 0, 0.24), (0.3, 0, 0.2)],
                0.06,
                gm,
            )
        )
    )
    return group(objs, rotation=(0, 0, 0.0))


# ---------------------------------------------------------------- wine


def stemmed_glass(name, loc, wine_mat, level=0.5, size=1.0):
    outer = [
        (0.0, 0.0),
        (0.15, 0.0),
        (0.155, 0.01),
        (0.12, 0.022),
        (0.03, 0.04),
        (0.018, 0.08),
        (0.018, 0.3),
        (0.04, 0.34),
        (0.11, 0.39),
        (0.15, 0.46),
        (0.165, 0.56),
        (0.16, 0.66),
        (0.145, 0.75),
    ]
    inner = [
        (0.135, 0.75),
        (0.15, 0.66),
        (0.154, 0.56),
        (0.14, 0.46),
        (0.1, 0.395),
        (0.035, 0.355),
        (0.0, 0.35),
    ]
    g = see_through(give(vessel(name, outer, inner, loc=loc), glass(name + "_glass")))
    prof = [
        (0.0, 0.358),
        (0.035, 0.362),
        (0.098, 0.4),
        (0.138, 0.465),
        (0.149, 0.53),
        (0.15, level),
        (0.0, level),
    ]
    w = give(
        sharp(
            lathe(
                name + "_wine", [p for p in prof if p[1] <= level or p[0] == 0.0], steps=96, loc=loc
            ),
            50,
        ),
        wine_mat,
    )
    g.scale = w.scale = (size, size, size)
    return [g, w]


def wine():
    stage(azimuth=-24, elevation=12)
    prof = [
        (0.0, 0.0),
        (0.19, 0.0),
        (0.205, 0.02),
        (0.212, 0.06),
        (0.212, 0.7),
        (0.2, 0.77),
        (0.16, 0.83),
        (0.11, 0.87),
        (0.088, 0.91),
        (0.08, 1.12),
        (0.0, 1.12),
    ]
    bottle = sharp(lathe("bottle", prof, steps=96), 50)
    gm = material("darkglass", (34, 70, 38), rough=0.06, spec=0.7, coat=1.0)
    bsdf(gm).inputs["Transmission Weight"].default_value = 0.25
    objs = [give(bottle, gm)]
    foil = material("foil", (122, 22, 44), rough=0.3, spec=0.6, metal=0.6)
    objs.append(
        give(
            sharp(
                lathe(
                    "capsule",
                    [
                        (0.0, 0.98),
                        (0.086, 0.98),
                        (0.086, 1.12),
                        (0.09, 1.13),
                        (0.088, 1.15),
                        (0.0, 1.15),
                    ],
                    steps=64,
                ),
                50,
            ),
            foil,
        )
    )
    label = material("label", (238, 226, 196), rough=0.6, spec=0.3)
    z = axis(label, "Z")
    lines = math_node(label, "ADD", band(label, z, 0.3, 0.31), band(label, z, 0.49, 0.5))
    mid = band(label, z, 0.37, 0.43)
    col = mixc(label, lines, (238, 226, 196), (122, 22, 44))
    col = mixc(label, mid, col, (150, 40, 54))
    wire(label, col, bsdf(label).inputs["Base Color"])
    objs.append(
        give(
            sharp(
                lathe("label", [(0.0, 0.26), (0.215, 0.26), (0.215, 0.54), (0.0, 0.54)], steps=96),
                50,
            ),
            label,
        )
    )
    red = liquid("red", (128, 10, 32), transmission=0.4, rough=0.04)
    objs += stemmed_glass("wineglass", (0.42, -0.3, 0), red, level=0.54, size=1.3)
    return objs


# ---------------------------------------------------------------- vodka


def vodka():
    stage(azimuth=-22, elevation=12)
    outer = [
        (0.0, 0.0),
        (0.16, 0.0),
        (0.178, 0.02),
        (0.185, 0.06),
        (0.185, 0.8),
        (0.17, 0.88),
        (0.12, 0.96),
        (0.08, 1.02),
        (0.068, 1.08),
        (0.068, 1.2),
    ]
    inner = [
        (0.056, 1.2),
        (0.056, 1.08),
        (0.068, 1.02),
        (0.108, 0.96),
        (0.158, 0.88),
        (0.173, 0.8),
        (0.173, 0.06),
        (0.0, 0.045),
    ]
    objs = [see_through(give(vessel("bottle", outer, inner), glass("glass", (224, 238, 246))))]
    clear = liquid("spirit", (238, 246, 250), transmission=1.0, rough=0.02)
    objs.append(
        give(
            sharp(
                lathe(
                    "fill",
                    [
                        (0.0, 0.05),
                        (0.171, 0.05),
                        (0.171, 0.8),
                        (0.156, 0.88),
                        (0.106, 0.96),
                        (0.0, 0.965),
                    ],
                    steps=96,
                ),
                50,
            ),
            clear,
        )
    )
    label = material("label", (244, 242, 236), rough=0.5, spec=0.3)
    z = axis(label, "Z")
    col = mixc(label, band(label, z, 0.4, 0.5), (244, 242, 236), (200, 30, 42))
    col = mixc(
        label,
        math_node(label, "ADD", band(label, z, 0.375, 0.385), band(label, z, 0.515, 0.525)),
        col,
        (172, 176, 182),
    )
    wire(label, col, bsdf(label).inputs["Base Color"])
    objs.append(
        give(
            sharp(
                lathe("label", [(0.0, 0.28), (0.188, 0.28), (0.188, 0.62), (0.0, 0.62)], steps=96),
                50,
            ),
            label,
        )
    )
    cap = material("cap", (206, 210, 216), rough=0.22, spec=0.6, metal=1.0)
    node(cap, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=0.0)
    grad = node(cap, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(cap, coords(cap), grad.inputs["Vector"])
    bump(
        cap,
        math_node(cap, "FRACT", math_node(cap, "MULTIPLY", grad.outputs["Fac"], 40.0)),
        strength=0.3,
        distance=0.005,
    )
    c = cylinder("cap", 0.078, 0.14, (0, 0, 1.25), segments=64)
    bevel(c, 0.012, 2)
    objs.append(give(c, cap))
    sx, sy = 0.32, -0.24
    shot = vessel(
        "shot",
        [(0.0, 0.0), (0.08, 0.0), (0.09, 0.02), (0.1, 0.22)],
        [(0.088, 0.22), (0.078, 0.07), (0.0, 0.06)],
        loc=(sx, sy, 0),
    )
    objs.append(see_through(give(shot, glass("shotglass", (224, 238, 246)))))
    objs.append(
        give(
            sharp(
                lathe(
                    "shotfill",
                    [(0.0, 0.065), (0.076, 0.07), (0.084, 0.17), (0.0, 0.17)],
                    steps=64,
                    loc=(sx, sy, 0),
                ),
                50,
            ),
            clear,
        )
    )
    for o in objs[-2:]:
        o.scale = (1.35, 1.35, 1.35)
    return objs


# ---------------------------------------------------------------- sake


def glaze(name, white=(242, 236, 222), dark=(104, 58, 32), low=0.6, high=0.66):
    m = material(name, white, rough=0.18, spec=0.5, coat=0.6)
    z = axis(m, "Z")
    n = node(m, "ShaderNodeTexNoise", Scale=4.0, Detail=2.0)
    wire(m, coords(m), n.inputs["Vector"])
    drip = math_node(m, "ADD", z, math_node(m, "MULTIPLY", n.outputs["Fac"], 0.09))
    top = maprange(m, drip, low, high)
    col = mixc(m, top, white, dark)
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def sake():
    stage(azimuth=-24, elevation=16)
    prof = [
        (0.0, 0.0),
        (0.15, 0.0),
        (0.17, 0.012),
        (0.2, 0.05),
        (0.27, 0.16),
        (0.3, 0.28),
        (0.29, 0.4),
        (0.24, 0.5),
        (0.16, 0.6),
        (0.105, 0.68),
        (0.085, 0.77),
        (0.085, 0.86),
        (0.1, 0.92),
        (0.125, 0.96),
        (0.12, 0.975),
        (0.09, 0.96),
        (0.07, 0.93),
        (0.0, 0.92),
    ]
    flask = smooth(lathe("tokkuri", prof, steps=96), subdiv=1)
    objs = [give(flask, glaze("tokkuri_glaze", low=0.6, high=0.615))]
    cup_prof = [
        (0.0, 0.0),
        (0.06, 0.0),
        (0.065, 0.025),
        (0.1, 0.05),
        (0.14, 0.11),
        (0.155, 0.17),
        (0.145, 0.175),
        (0.13, 0.12),
        (0.09, 0.07),
        (0.0, 0.065),
    ]
    cup = smooth(lathe("ochoko", cup_prof, steps=72, loc=(0.4, -0.24, 0)), subdiv=1)
    objs.append(give(cup, glaze("cup_glaze", low=0.175, high=0.185)))
    clear = liquid("sake", (246, 240, 220), transmission=0.9, rough=0.02)
    objs.append(
        give(
            lathe(
                "drink",
                [(0.0, 0.07), (0.09, 0.075), (0.125, 0.12), (0.0, 0.12)],
                steps=72,
                loc=(0.4, -0.24, 0),
            ),
            clear,
        )
    )
    return objs


# ---------------------------------------------------------------- soy sauce


def soy_sauce():
    stage(azimuth=-24, elevation=22)
    outer = [
        (0.0, 0.0),
        (0.22, 0.0),
        (0.27, 0.03),
        (0.3, 0.1),
        (0.31, 0.2),
        (0.3, 0.32),
        (0.26, 0.42),
        (0.18, 0.5),
        (0.11, 0.55),
        (0.09, 0.6),
        (0.09, 0.7),
    ]
    inner = [
        (0.075, 0.7),
        (0.075, 0.6),
        (0.095, 0.545),
        (0.165, 0.49),
        (0.245, 0.415),
        (0.285, 0.32),
        (0.295, 0.2),
        (0.285, 0.1),
        (0.255, 0.045),
        (0.0, 0.03),
    ]
    objs = [
        see_through(
            give(vessel("bottle", outer, inner), glass("glass", (236, 236, 226), rough=0.1))
        )
    ]
    soy = liquid("soy", (40, 14, 6), transmission=0.0, rough=0.3)
    objs.append(
        give(
            sharp(
                lathe(
                    "fill",
                    [
                        (0.0, 0.035),
                        (0.25, 0.05),
                        (0.28, 0.1),
                        (0.292, 0.2),
                        (0.283, 0.32),
                        (0.245, 0.41),
                        (0.0, 0.415),
                    ],
                    steps=96,
                ),
                50,
            ),
            soy,
        )
    )
    cork = material("cork", (184, 140, 92), rough=0.8)
    cn, _ = noisy(cork, 30.0, [(0.3, (160, 114, 70)), (0.7, (204, 162, 112))])
    wire(cork, cn, bsdf(cork).inputs["Base Color"])
    c = cylinder("cork", 0.085, 0.14, (0, 0, 0.72), segments=48, radius2=0.095)
    bevel(c, 0.01, 2)
    objs.append(give(c, cork))
    dish = material("dish", (244, 242, 236), rough=0.15, spec=0.5, coat=0.6)
    d = smooth(
        lathe(
            "dish",
            [
                (0.0, 0.0),
                (0.1, 0.0),
                (0.12, 0.015),
                (0.2, 0.04),
                (0.23, 0.06),
                (0.22, 0.065),
                (0.18, 0.045),
                (0.0, 0.025),
            ],
            steps=72,
            loc=(0.5, -0.3, 0),
        ),
        subdiv=1,
    )
    objs.append(give(d, dish))
    objs.append(
        give(
            lathe(
                "puddle", [(0.0, 0.026), (0.16, 0.04), (0.0, 0.042)], steps=72, loc=(0.5, -0.3, 0)
            ),
            soy,
        )
    )
    return objs


# ---------------------------------------------------------------- tofu


def tofu():
    stage(azimuth=-28, elevation=30)
    tm = material("tofu", (246, 242, 226), rough=0.7, spec=0.3, sss=0.35)
    cloth = node(
        tm,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="X",
        Scale=30.0,
        Distortion=0.5,
    )
    wire(tm, coords(tm), cloth.inputs["Vector"])
    pores = node(tm, "ShaderNodeTexNoise", Scale=60.0, Detail=2.0)
    wire(tm, coords(tm), pores.inputs["Vector"])
    bump(
        tm,
        math_node(
            tm, "ADD", math_node(tm, "MULTIPLY", cloth.outputs["Fac"], 0.3), pores.outputs["Fac"]
        ),
        strength=0.15,
        distance=0.01,
    )
    board = box("board", (1.3, 0.85, 0.08), (0.05, 0.05, 0.04))
    bevel(board, 0.02, 3)
    objs = [give(board, wood("board", (206, 162, 106), (168, 120, 72), scale=(1.2, 9, 9)))]
    block = box("block", (0.62, 0.52, 0.36), (-0.12, 0.08, 0.26))
    bevel(block, 0.04, 4)
    objs.append(give(block, tm))
    sl = box("slice", (0.16, 0.5, 0.34), (0.38, -0.02, 0.25), rotation=(0, 0.28, -0.12))
    bevel(sl, 0.03, 4)
    objs.append(give(sl, tm))
    return objs


# ---------------------------------------------------------------- miso


def miso():
    stage(azimuth=-26, elevation=32)
    staves = material("staves", (196, 146, 92), rough=0.65, spec=0.3)
    grad = node(staves, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(staves, coords(staves), grad.inputs["Vector"])
    f = math_node(staves, "FRACT", math_node(staves, "MULTIPLY", grad.outputs["Fac"], 22.0))
    joint = maprange(
        staves, math_node(staves, "ABSOLUTE", math_node(staves, "SUBTRACT", f, 0.5)), 0.44, 0.49
    )
    grain = node(
        staves,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=3.0,
        Distortion=8.0,
        Detail=3.0,
    )
    wire(staves, coords(staves, scale=(6, 6, 0.6)), grain.inputs["Vector"])
    col = ramp(
        staves,
        grain.outputs["Fac"],
        [(0.0, (214, 168, 110)), (0.6, (194, 144, 90)), (1.0, (164, 116, 70))],
    )
    col = mixc(staves, joint, col, (112, 74, 42))
    wire(staves, col, bsdf(staves).inputs["Base Color"])
    bump(staves, math_node(staves, "MULTIPLY", joint, -1.0), strength=0.4, distance=0.01)
    outer = [(0.0, 0.0), (0.5, 0.0), (0.52, 0.02), (0.55, 0.46)]
    inner = [(0.5, 0.46), (0.47, 0.06), (0.0, 0.06)]
    tub = vessel("tub", outer, inner)
    objs = [give(tub, staves)]
    hoop = material("hoop", (176, 150, 92), rough=0.6, spec=0.3)
    node(hoop, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=0.0)
    gr2 = node(hoop, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(hoop, coords(hoop), gr2.inputs["Vector"])
    bump(
        hoop,
        math_node(hoop, "FRACT", math_node(hoop, "MULTIPLY", gr2.outputs["Fac"], 90.0)),
        strength=0.4,
        distance=0.01,
    )
    for z, r in ((0.1, 0.527), (0.36, 0.545)):
        objs.append(give(torus("hoop", (0, 0, z), r, 0.026, scale=(1, 1, 1.4)), hoop))
    paste = material("miso", (154, 96, 48), rough=0.75, spec=0.25)
    pn, pf = noisy(
        paste,
        12.0,
        [(0.3, (126, 74, 34)), (0.55, (156, 98, 50)), (0.8, (182, 124, 70))],
        detail=5.0,
    )
    wire(paste, pn, bsdf(paste).inputs["Base Color"])
    bump(paste, pf, strength=0.5, distance=0.02)
    mound = smooth(
        lathe(
            "mound",
            [
                (0.0, 0.06),
                (0.49, 0.06),
                (0.52, 0.43),
                (0.44, 0.5),
                (0.3, 0.55),
                (0.12, 0.58),
                (0.0, 0.585),
            ],
            steps=96,
        ),
        subdiv=2,
    )
    disp = mound.modifiers.new("lumps", "DISPLACE")
    tex = bpy.data.textures.new("lumps", "CLOUDS")
    tex.noise_scale = 0.18
    disp.texture = tex
    disp.strength = 0.05
    objs.append(give(mound, paste))
    return objs


# ---------------------------------------------------------------- dried fish


def dried_body(name, tail, angle, lift=0.0):
    """A dried roach lying on its side, its tail at `tail`, turned `angle` round Z."""
    prof = [
        (0.0, 0.0),
        (0.08, 0.02),
        (0.17, 0.09),
        (0.25, 0.22),
        (0.31, 0.42),
        (0.33, 0.66),
        (0.3, 0.96),
        (0.22, 1.28),
        (0.13, 1.56),
        (0.08, 1.7),
        (0.06, 1.78),
        (0.0, 1.8),
    ]
    body = lathe(name, prof, steps=48)
    body.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Y"))
    body.data.transform(Matrix.Diagonal((1, 0.4, 1, 1)))
    body.data.transform(Matrix.Translation((0.9, 0, 0)))
    for v in body.data.vertices:
        v.co.z += 0.04 * (v.co.x - 0.9) ** 2 * 0.3
    smooth(body, subdiv=1)
    m = material(name, (200, 132, 58), rough=0.4, spec=0.45, coat=0.5)
    z = axis(m, "Z")
    back = maprange(m, z, 0.02, 0.22)
    belly = maprange(m, z, -0.08, -0.26)
    col = mixc(m, back, (214, 150, 70), (112, 64, 30))
    col = mixc(m, belly, col, (238, 196, 118))
    vor = node(m, "ShaderNodeTexVoronoi", Scale=22.0)
    wire(m, coords(m, scale=(1, 1.4, 1.4)), vor.inputs["Vector"])
    scales = maprange(m, vor.outputs["Distance"], 0.25, 0.45)
    col = mixc(m, math_node(m, "MULTIPLY", scales, 0.12), col, (120, 70, 30))
    wire(m, col, bsdf(m).inputs["Base Color"])
    bump(m, vor.outputs["Distance"], strength=0.25, distance=0.01)
    give(body, m)
    fin = material(name + "fin", (146, 88, 42), rough=0.5, spec=0.4)
    parts = [body]
    parts.append(
        give(
            flat_shape(
                name + "tail",
                [
                    (-0.86, 0.06),
                    (-1.3, 0.42),
                    (-1.38, 0.36),
                    (-1.16, 0.0),
                    (-1.38, -0.36),
                    (-1.3, -0.42),
                    (-0.86, -0.06),
                ],
                thickness=0.03,
            ),
            fin,
        )
    )
    parts.append(
        give(
            flat_shape(
                name + "dorsal",
                [(0.22, 0.3), (0.04, 0.6), (-0.32, 0.5), (-0.44, 0.2)],
                thickness=0.025,
            ),
            fin,
        )
    )
    parts.append(
        give(
            flat_shape(
                name + "anal", [(-0.26, -0.24), (-0.5, -0.42), (-0.64, -0.2)], thickness=0.02
            ),
            fin,
        )
    )
    parts.append(
        give(
            flat_shape(
                name + "pelvic", [(0.18, -0.28), (-0.02, -0.46), (-0.06, -0.26)], thickness=0.02
            ),
            fin,
        )
    )
    eye = sphere(name + "eye", (0.66, -0.118, 0.06), 0.052, scale=(1, 0.45, 1))
    parts.append(give(eye, material(name + "eye", (168, 140, 96), rough=0.25, spec=0.6)))
    pupil = sphere(name + "pupil", (0.665, -0.134, 0.06), 0.03, scale=(1, 0.45, 1))
    parts.append(give(pupil, material(name + "pupil", (30, 22, 16), rough=0.15, spec=0.8)))
    parts.append(
        tube(
            name + "gill", [(0.46, -0.13, 0.22), (0.4, -0.15, 0.0), (0.46, -0.13, -0.2)], 0.012, fin
        )
    )
    root = bpy.data.objects.new(name + "root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in parts:
        o.parent = root
        o.location.x += 0.86
    root.location = (tail[0], tail[1], tail[2] + 0.135 + lift)
    root.rotation_euler = (-math.pi / 2, 0, angle)
    return parts


def dried_fish():
    stage(azimuth=-20, elevation=50)
    tail = Vector((-0.75, 0.0, 0.0))
    objs = dried_body("fish1", tail[:], math.radians(14))
    objs += dried_body("fish2", tail[:], math.radians(-12), lift=0.1)
    twine = material("twine", (226, 204, 160), rough=0.85)
    tie = torus(
        "tie",
        (tail + Vector((0.06, 0, 0.22)))[:],
        0.13,
        0.024,
        rotation=(0, math.pi / 2, 0),
        scale=(1.0, 0.9, 1.25),
    )
    objs.append(give(tie, twine))
    return objs


# ---------------------------------------------------------------- refined sugar


def refined_sugar():
    stage(azimuth=-28, elevation=28)
    sm = material("sugar", (250, 250, 246), rough=0.45, spec=0.5, sss=0.3)
    vor = node(sm, "ShaderNodeTexVoronoi", Scale=70.0)
    wire(sm, coords(sm), vor.inputs["Vector"])
    bump(sm, vor.outputs["Distance"], strength=0.45, distance=0.01)
    a = 0.36
    rnd = random.Random(3)
    spots = [(-0.19, 0.19, 0), (0.19, 0.19, 0), (-0.19, -0.19, 0), (0.19, -0.19, 0), (0.0, 0.05, 1)]
    objs = []
    for k, (x, y, level) in enumerate(spots):
        o = box(
            f"cube{k}",
            (a, a, a),
            (x + rnd.uniform(-0.015, 0.015), y + rnd.uniform(-0.015, 0.015), a / 2 + level * a),
            rotation=(0, 0, rnd.uniform(-0.12, 0.12)),
        )
        bevel(o, 0.025, 3)
        objs.append(give(o, sm))
    o = box("cube_front", (a, a, a), (0.12, -0.56, a / 2 * 0.98), rotation=(0, 0, 0.5))
    bevel(o, 0.025, 3)
    objs.append(give(o, sm))
    return objs


# ---------------------------------------------------------------- food


def plate(name, loc=(0, 0, 0), radius=0.8, rim=(52, 110, 70)):
    m = material(name, (246, 244, 236), rough=0.15, spec=0.5, coat=0.6)
    rr = radial(m)
    line = band(m, rr, radius * 0.8, radius * 0.83)
    wire(m, mixc(m, line, (246, 244, 236), rim), bsdf(m).inputs["Base Color"])
    prof = [
        (0.0, 0.0),
        (radius * 0.45, 0.0),
        (radius * 0.48, 0.02),
        (radius * 0.6, 0.035),
        (radius * 0.75, 0.05),
        (radius, 0.09),
        (radius * 1.01, 0.1),
        (radius * 0.99, 0.11),
        (radius * 0.74, 0.07),
        (radius * 0.58, 0.055),
        (0.0, 0.05),
    ]
    return give(smooth(lathe(name, prof, steps=96, loc=loc), subdiv=1), m)


def food():
    stage(azimuth=-24, elevation=40)
    objs = [plate("plate")]
    roast = material("roast", (150, 80, 50), rough=0.5, spec=0.35)
    rn, rf = noisy(
        roast, 10.0, [(0.3, (120, 60, 36)), (0.6, (156, 86, 54)), (0.85, (196, 124, 86))]
    )
    wire(roast, rn, bsdf(roast).inputs["Base Color"])
    bump(roast, rf, strength=0.3, distance=0.01)
    for k in range(2):
        sl = box(
            f"slice{k}",
            (0.5, 0.36, 0.07),
            (-0.12 + k * 0.08, 0.2 - k * 0.08, 0.1 + k * 0.05),
            rotation=(0.1 + k * 0.1, -0.12, 0.3 + k * 0.15),
        )
        bevel(sl, 0.03, 3)
        objs.append(give(sl, roast))
    spud = material("potato", (222, 170, 82), rough=0.45, spec=0.4, coat=0.3)
    pn, _pf = noisy(
        spud, 7.0, [(0.3, (190, 128, 50)), (0.6, (226, 172, 86)), (0.85, (242, 204, 128))]
    )
    wire(spud, pn, bsdf(spud).inputs["Base Color"])
    for k, (x, y) in enumerate(((0.34, 0.12), (0.42, -0.14), (0.16, -0.28))):
        o = smooth(
            sphere(f"spud{k}", (x, y, 0.13), 0.13, scale=(1.25, 1.0, 0.85), rotation=(0, 0, k)),
            subdiv=0,
        )
        objs.append(give(o, spud))
    pea = material("pea", (104, 170, 58), rough=0.35, spec=0.45, sss=0.2)
    rnd = random.Random(7)
    bm = bmesh.new()
    for _ in range(46):
        a = rnd.uniform(0, math.tau)
        r = math.sqrt(rnd.random()) * 0.2
        x, y = -0.2 + r * math.cos(a), -0.3 + r * math.sin(a) * 0.9
        z = 0.1 + (0.2 - r) * 0.5 + rnd.uniform(0, 0.02)
        mat = Matrix.Translation((x, y, z))
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.045, matrix=mat)
    objs.append(give(smooth(mesh_object("peas", bm)), pea))
    carrot = material("carrot", (236, 120, 30), rough=0.4, spec=0.4, sss=0.2)
    for k, (x, y) in enumerate(((0.02, -0.08), (0.12, -0.02))):
        o = cylinder(f"carrot{k}", 0.07, 0.04, (x, y, 0.1), rotation=(0.2, 0.1, 0), segments=32)
        bevel(o, 0.01, 2)
        objs.append(give(o, carrot))
    return objs


# ---------------------------------------------------------------- general processed food


def crate(name, size=(1.1, 0.72, 0.4)):
    w, d, h = size
    m = wood(name, (204, 160, 104), (160, 114, 68), scale=(1.0, 8, 8))
    objs = [give(box(name + "floor", (w, d, 0.04), (0, 0, 0.02)), m)]
    slats = 2
    for side in (-1, 1):
        for k in range(slats):
            z = 0.06 + k * (h - 0.06) / slats + (h - 0.06) / slats / 2
            for o in (
                box(
                    f"{name}fs{side}{k}",
                    (w, 0.04, (h - 0.06) / slats - 0.03),
                    (0, side * (d / 2 - 0.02), z),
                ),
                box(
                    f"{name}ss{side}{k}",
                    (0.04, d - 0.08, (h - 0.06) / slats - 0.03),
                    (side * (w / 2 - 0.02), 0, z),
                ),
            ):
                bevel(o, 0.008, 1)
                objs.append(give(o, m))
        for x in (-w / 2 + 0.04, w / 2 - 0.04):
            post = box(f"{name}post{side}{x}", (0.07, 0.07, h), (x, side * (d / 2 - 0.035), h / 2))
            bevel(post, 0.008, 1)
            objs.append(give(post, m))
    return objs


def jar(name, loc, fill_color, lid=(206, 168, 64), height=0.46, radius=0.17):
    x, y, z0 = loc
    outer = [
        (0.0, 0.0),
        (radius - 0.02, 0.0),
        (radius, 0.03),
        (radius, height - 0.08),
        (radius - 0.03, height - 0.05),
        (radius - 0.03, height),
    ]
    inner = [
        (radius - 0.045, height),
        (radius - 0.045, height - 0.06),
        (radius - 0.015, height - 0.09),
        (radius - 0.015, 0.04),
        (0.0, 0.03),
    ]
    g = see_through(give(vessel(name, outer, inner, loc=loc), glass(name + "glass")))
    fm = liquid(name + "fill", fill_color, transmission=0.0, sss=0.5, rough=0.2, scale=0.04)
    f = give(
        sharp(
            lathe(
                name + "fill",
                [
                    (0.0, 0.035),
                    (radius - 0.018, 0.04),
                    (radius - 0.018, height - 0.1),
                    (0.0, height - 0.1),
                ],
                steps=64,
                loc=loc,
            ),
            50,
        ),
        fm,
    )
    lm = material(name + "lid", lid, rough=0.3, spec=0.6, metal=0.8)
    cap = cylinder(name + "lid", radius - 0.015, 0.07, (x, y, z0 + height + 0.025), segments=48)
    bevel(cap, 0.012, 2)
    return [g, f, give(cap, lm)]


def general_processed_food():
    stage(azimuth=-26, elevation=34)
    objs = crate("crate")
    red = tin("tinred", (190, 42, 34), (240, 226, 186))
    green = tin("tingreen", (62, 120, 70), (240, 226, 186))
    objs += jar("jam", (-0.3, 0.15, 0.04), (170, 24, 40), height=0.56, radius=0.16)
    objs += jar(
        "pickles", (0.02, 0.17, 0.04), (150, 160, 60), lid=(190, 194, 200), height=0.5, radius=0.15
    )
    objs += jar("peaches", (0.32, 0.15, 0.04), (240, 160, 50), height=0.54, radius=0.16)
    for k, (x, mat) in enumerate(((-0.33, red), (0.0, green), (0.32, red))):
        for level in range(2):
            o = can(f"tin{k}{level}", (x, -0.17, 0.04 + level * 0.235), mat, k + level * 0.7)
            o.scale = (0.55, 0.55, 0.56)
            objs.append(o)
    return objs


# ---------------------------------------------------------------- hot drinks


def cup_and_saucer(cup_color=(246, 242, 232), band_color=(196, 160, 70)):
    m = material("china", cup_color, rough=0.12, spec=0.5, coat=0.7)
    z = axis(m, "Z")
    rim = band(m, z, 0.505, 0.6)
    wire(m, mixc(m, rim, cup_color, band_color), bsdf(m).inputs["Base Color"])
    saucer = smooth(
        lathe(
            "saucer",
            [
                (0.0, 0.0),
                (0.2, 0.0),
                (0.22, 0.02),
                (0.36, 0.05),
                (0.52, 0.09),
                (0.53, 0.1),
                (0.51, 0.105),
                (0.35, 0.07),
                (0.21, 0.055),
                (0.0, 0.05),
            ],
            steps=96,
        ),
        subdiv=1,
    )
    sm = material("saucer", cup_color, rough=0.12, spec=0.5, coat=0.7)
    rr = radial(sm)
    wire(
        sm, mixc(sm, band(sm, rr, 0.47, 0.53), cup_color, band_color), bsdf(sm).inputs["Base Color"]
    )
    objs = [give(saucer, sm)]
    cup = smooth(
        lathe(
            "cup",
            [
                (0.0, 0.055),
                (0.13, 0.055),
                (0.15, 0.07),
                (0.15, 0.09),
                (0.22, 0.14),
                (0.3, 0.3),
                (0.33, 0.45),
                (0.34, 0.52),
                (0.32, 0.525),
                (0.31, 0.45),
                (0.28, 0.3),
                (0.2, 0.17),
                (0.0, 0.15),
            ],
            steps=96,
        ),
        subdiv=1,
    )
    objs.append(give(cup, m))
    handle = torus(
        "handle", (0.37, 0, 0.36), 0.1, 0.028, rotation=(math.pi / 2, 0, 0), scale=(1.0, 1.25, 1.0)
    )
    objs.append(give(handle, m))
    return objs


def hot_drinks():
    stage(azimuth=-24, elevation=24)
    objs = cup_and_saucer()
    coffee = material("coffee", (70, 38, 20), rough=0.15, spec=0.5)
    rr = radial(coffee)
    wire(
        coffee,
        mixc(coffee, maprange(coffee, rr, 0.2, 0.3), (82, 46, 24), (150, 100, 58)),
        bsdf(coffee).inputs["Base Color"],
    )
    objs.append(give(lathe("coffee", [(0.0, 0.46), (0.315, 0.46), (0.0, 0.461)], steps=96), coffee))
    steam = material("steam", (252, 252, 252), rough=1.0, spec=0.1, sss=0.6)
    bsdf(steam).inputs["Alpha"].default_value = 0.85
    for k, (x, y, sway) in enumerate(((-0.1, 0.04, 1), (0.08, -0.02, -1), (0.0, 0.12, 1))):
        pts = []
        for j in range(7):
            t = j / 6
            pts.append(
                (x + sway * 0.07 * math.sin(t * 5 + k), y, 0.5 + 0.12 + t * (0.75 - k * 0.12))
            )
        objs.append(
            capsule_curve(f"steam{k}", pts, [0.02, 0.045, 0.05, 0.045, 0.035, 0.022, 0.008], steam)
        )
    return objs


# ---------------------------------------------------------------- alcohol


def alcohol():
    stage(azimuth=-24, elevation=16)
    outer = [
        (0.0, 0.0),
        (0.24, 0.0),
        (0.26, 0.02),
        (0.265, 0.06),
        (0.265, 0.56),
        (0.23, 0.64),
        (0.14, 0.7),
        (0.075, 0.74),
        (0.07, 0.84),
        (0.09, 0.86),
        (0.09, 0.88),
    ]
    inner = [
        (0.06, 0.88),
        (0.055, 0.74),
        (0.12, 0.69),
        (0.215, 0.63),
        (0.248, 0.56),
        (0.248, 0.08),
        (0.0, 0.06),
    ]
    dec = lathe("decanter", outer + inner, steps=8)
    dec.rotation_euler = (0, 0, math.pi / 8)
    sharp(dec, 20)
    gm = glass("glass", (240, 240, 236), ior=1.2)
    bsdf(gm).inputs["Specular IOR Level"].default_value = 0.2
    objs = [see_through(give(dec, gm))]
    amber = liquid("whisky", (128, 56, 10), transmission=0.0, rough=0.08)
    bsdf(amber).inputs["Coat Weight"].default_value = 1.0
    fill = lathe("fill", [(0.0, 0.065), (0.244, 0.065), (0.244, 0.48), (0.0, 0.48)], steps=8)
    fill.rotation_euler = (0, 0, math.pi / 8)
    objs.append(give(sharp(fill, 20), amber))
    stopper = sphere("stopper", (0, 0, 0.97), 0.11, segments=10, rings=6)
    for p in stopper.data.polygons:
        p.use_smooth = False
    objs.append(see_through(give(stopper, gm)))
    objs.append(see_through(give(cylinder("plug", 0.055, 0.1, (0, 0, 0.87), segments=24), gm)))
    tx, ty = 0.42, -0.26
    tum = lathe(
        "tumbler",
        [
            (0.0, 0.0),
            (0.17, 0.0),
            (0.18, 0.04),
            (0.18, 0.3),
            (0.16, 0.3),
            (0.16, 0.07),
            (0.0, 0.06),
        ],
        steps=10,
        loc=(tx, ty, 0),
    )
    sharp(tum, 20)
    objs.append(see_through(give(tum, gm)))
    tf = lathe(
        "tfill",
        [(0.0, 0.065), (0.157, 0.07), (0.157, 0.17), (0.0, 0.17)],
        steps=10,
        loc=(tx, ty, 0),
    )
    objs.append(give(sharp(tf, 20), amber))
    return objs


# ---------------------------------------------------------------- porcelain


def porcelain():
    stage(azimuth=-24, elevation=16)
    white, blue = (246, 246, 242), (30, 58, 146)
    m = material("porcelain", white, rough=0.1, spec=0.5, coat=1.0)
    z = axis(m, "Z")
    grad = node(m, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(m, coords(m), grad.inputs["Vector"])
    ang = grad.outputs["Fac"]
    body = band(m, z, 0.14, 0.7)
    lid = math_node(m, "GREATER_THAN", z, 0.84)
    field = math_node(m, "MAXIMUM", body, lid)
    crack = node(m, "ShaderNodeTexVoronoi", Scale=13.0, _feature="DISTANCE_TO_EDGE")
    wire(m, coords(m), crack.inputs["Vector"])
    lines = maprange(m, crack.outputs["Distance"], 0.028, 0.014)
    bloom = node(m, "ShaderNodeTexVoronoi", Scale=4.5, Randomness=0.7)
    wire(m, coords(m, scale=(1, 1, 1.1)), bloom.inputs["Vector"])
    flower = maprange(m, bloom.outputs["Distance"], 0.2, 0.18)
    heart = maprange(m, bloom.outputs["Distance"], 0.06, 0.05)
    white_marks = math_node(m, "MINIMUM", math_node(m, "ADD", lines, flower), 1.0)
    paint = math_node(m, "MULTIPLY", field, math_node(m, "SUBTRACT", 1.0, white_marks))
    paint = math_node(m, "MAXIMUM", paint, math_node(m, "MULTIPLY", field, heart))
    rims = math_node(m, "ADD", band(m, z, 0.06, 0.08), band(m, z, 0.74, 0.76))
    lappet = math_node(m, "FRACT", math_node(m, "MULTIPLY", ang, 14.0))
    tooth = math_node(
        m,
        "LESS_THAN",
        math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", lappet, 0.5)),
        math_node(m, "MULTIPLY", math_node(m, "SUBTRACT", 0.84, z), 5.0),
    )
    collar = math_node(m, "MULTIPLY", band(m, z, 0.76, 0.84), tooth)
    paint = math_node(
        m, "MINIMUM", math_node(m, "ADD", paint, math_node(m, "ADD", rims, collar)), 1.0
    )
    wire(m, mixc(m, paint, white, blue), bsdf(m).inputs["Base Color"])
    prof = [
        (0.0, 0.0),
        (0.2, 0.0),
        (0.22, 0.01),
        (0.23, 0.04),
        (0.26, 0.1),
        (0.34, 0.25),
        (0.39, 0.4),
        (0.4, 0.52),
        (0.37, 0.64),
        (0.3, 0.73),
        (0.22, 0.79),
        (0.2, 0.8),
        (0.2, 0.83),
        (0.0, 0.83),
    ]
    jar_body = smooth(lathe("ginger", prof, steps=96), subdiv=1)
    lid_obj = smooth(
        lathe(
            "lid",
            [
                (0.0, 0.82),
                (0.225, 0.82),
                (0.23, 0.85),
                (0.2, 0.9),
                (0.13, 0.95),
                (0.07, 0.97),
                (0.06, 1.01),
                (0.075, 1.04),
                (0.05, 1.07),
                (0.0, 1.075),
            ],
            steps=96,
        ),
        subdiv=1,
    )
    return [give(jar_body, m), give(lid_obj, m)]


# ---------------------------------------------------------------- pots


def pots():
    stage(azimuth=-24, elevation=22)
    clay = material("terracotta", (188, 96, 56), rough=0.75, spec=0.25)
    cn, cf = noisy(clay, 8.0, [(0.3, (166, 80, 44)), (0.6, (192, 100, 60)), (0.85, (212, 124, 80))])
    z = axis(clay, "Z")
    soot = maprange(clay, z, 0.16, 0.02)
    wire(
        clay,
        mixc(clay, math_node(clay, "MULTIPLY", soot, 0.5), cn, (90, 52, 36)),
        bsdf(clay).inputs["Base Color"],
    )
    node(clay, "ShaderNodeTexWave", _wave_type="RINGS", _rings_direction="Z", Scale=0.0)
    wr = node(
        clay,
        "ShaderNodeTexWave",
        _wave_type="BANDS",
        _bands_direction="Z",
        Scale=12.0,
        Distortion=0.6,
    )
    wire(clay, coords(clay), wr.inputs["Vector"])
    bump(clay, math_node(clay, "ADD", wr.outputs["Fac"], cf), strength=0.12, distance=0.01)
    prof = [
        (0.0, 0.0),
        (0.26, 0.0),
        (0.3, 0.02),
        (0.38, 0.1),
        (0.45, 0.24),
        (0.47, 0.36),
        (0.44, 0.5),
        (0.38, 0.58),
        (0.34, 0.6),
        (0.35, 0.64),
        (0.33, 0.66),
        (0.3, 0.655),
        (0.29, 0.62),
        (0.0, 0.6),
    ]
    body = smooth(lathe("pot", prof, steps=96), subdiv=1)
    objs = [give(body, clay)]
    lid = smooth(
        lathe(
            "lid",
            [
                (0.0, 0.615),
                (0.3, 0.615),
                (0.31, 0.64),
                (0.27, 0.7),
                (0.17, 0.75),
                (0.07, 0.77),
                (0.065, 0.8),
                (0.09, 0.84),
                (0.07, 0.87),
                (0.0, 0.875),
            ],
            steps=96,
        ),
        subdiv=1,
    )
    objs.append(give(lid, clay))
    for side in (-1, 1):
        lug = torus(
            "lug",
            (side * 0.46, 0, 0.44),
            0.075,
            0.03,
            rotation=(math.pi / 2, 0, 0),
            scale=(1.0, 0.7, 1.0),
        )
        objs.append(give(lug, clay))
    return objs


# ---------------------------------------------------------------- stove tiles


def tile_height(u, v):
    """The relief of an ornamental stove tile at (u, v) in -1..1: a raised frame, a sunken field,
    a rosette in the middle and leaves in the corners."""
    edge = max(abs(u), abs(v))
    if edge > 0.86:
        return 1.0 - max(0.0, edge - 0.95) * 4
    if edge > 0.8:
        return 0.75 - (0.86 - edge) * 3
    h = 0.35
    r = math.hypot(u, v)
    a = math.atan2(v, u)
    petal = 0.42 * (0.62 + 0.38 * abs(math.cos(a * 4)))
    if r < petal:
        h = max(h, 0.35 + 0.45 * math.sqrt(max(0.0, 1 - (r / petal) ** 2)))
    if r < 0.12:
        h = max(h, 0.75 + 0.25 * math.sqrt(max(0.0, 1 - (r / 0.12) ** 2)))
    for cu in (-0.6, 0.6):
        for cv in (-0.6, 0.6):
            d = math.hypot(u - cu, v - cv)
            if d < 0.14:
                h = max(h, 0.35 + 0.4 * math.sqrt(max(0.0, 1 - (d / 0.14) ** 2)))
    ring = abs(r - 0.58)
    if ring < 0.03 and edge < 0.78:
        h = max(h, 0.5)
    return h


def stove_tile(name, size=0.9, depth=0.07, n=90):
    bm = bmesh.new()
    shade = bm.verts.layers.float.new("shade")
    grid = []
    heights = [
        [tile_height(i / n * 2 - 1, j / n * 2 - 1) for j in range(n + 1)] for i in range(n + 1)
    ]
    for i in range(n + 1):
        row = []
        for j in range(n + 1):
            u, v = i / n * 2 - 1, j / n * 2 - 1
            vert = bm.verts.new((u * size / 2, -heights[i][j] * depth, v * size / 2))
            around = [
                heights[min(n, max(0, i + di))][min(n, max(0, j + dj))]
                for di in (-2, 0, 2)
                for dj in (-2, 0, 2)
            ]
            hollow = max(0.0, sum(around) / len(around) - heights[i][j])
            vert[shade] = max(0.0, min(1.0, 0.25 + heights[i][j] * 0.75 - hollow * 4))
            row.append(vert)
        grid.append(row)
    for i in range(n):
        for j in range(n):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm)
    for p in obj.data.polygons:
        p.use_smooth = True
    if obj.data.polygons[0].normal.y > 0:
        obj.data.flip_normals()
    back = box(name + "back", (size, 0.12, size), (0, 0.06, 0))
    bevel(back, 0.01, 2)
    return obj, back


def stove_tiles():
    stage(azimuth=-30, elevation=18)
    m = material("glaze", (52, 120, 76), rough=0.12, spec=0.55, coat=0.8)
    shade = node(m, "ShaderNodeAttribute", _attribute_name="shade")
    col = ramp(
        m, shade.outputs["Fac"], [(0.0, (14, 52, 32)), (0.45, (36, 104, 64)), (1.0, (96, 170, 112))]
    )
    wire(m, col, bsdf(m).inputs["Base Color"])
    face, back = stove_tile("tile")
    clay = material("tileclay", (196, 150, 110), rough=0.85)
    give(face, m)
    give(back, clay)
    for o in (face, back):
        o.location.z += 0.45
    return group([face, back], rotation=(0, 0, math.radians(-8)))


MODELS = {
    "honey": honey,
    "cans": cans,
    "dairy products": dairy_products,
    "sausages": sausages,
    "meat": meat,
    "juice": juice,
    "cola": cola,
    "beer": beer,
    "wine": wine,
    "vodka": vodka,
    "sake": sake,
    "soy sauce": soy_sauce,
    "tofu": tofu,
    "miso": miso,
    "dried fish": dried_fish,
    "refined sugar": refined_sugar,
    "food": food,
    "general processed food": general_processed_food,
    "hot drinks": hot_drinks,
    "alcohol": alcohol,
    "porcelain": porcelain,
    "pots": pots,
    "stove tiles": stove_tiles,
}
