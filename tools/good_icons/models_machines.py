"""Machines, vehicles and modern goods as small models on the layout."""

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
    flat,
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
from models import axis, group, maprange, math_node, mixc, torus
from models_minerals import shiny_world


def cut(obj, cutter, operation="DIFFERENCE"):
    mod = obj.modifiers.new("cut", "BOOLEAN")
    mod.operation = operation
    mod.object = cutter
    mod.solver = "EXACT"
    keep = [m for m in obj.modifiers if m.name != "cut"]
    for m in keep:
        obj.modifiers.remove(m)
    apply_mods(obj)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return obj


def extrude(name, points, depth, y=0.0):
    """A solid in the XZ plane from its outline, `depth` thick along Y."""
    bm = bmesh.new()
    verts = [bm.verts.new((x, y - depth / 2, z)) for x, z in points]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def steel(name="steel", color=(176, 180, 186), rough=0.28):
    m = material(name, color, rough=rough, spec=0.5, metal=1.0)
    n = node(m, "ShaderNodeTexNoise", Scale=12.0, Detail=4.0)
    wire(m, coords(m), n.inputs["Vector"])
    wire(
        m,
        ramp(
            m,
            n.outputs["Fac"],
            [(0.3, (rough * 0.8 * 255,) * 3), (0.7, (min(255, rough * 1.5 * 255),) * 3)],
        ),
        bsdf(m).inputs["Roughness"],
    )
    return m


def paint(name, color, rough=0.45, coat=0.0, dirt=0.0, dirt_color=(90, 80, 60)):
    m = material(name, color, rough=rough, spec=0.4, coat=coat)
    n = node(m, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0, Roughness=0.6)
    wire(m, coords(m), n.inputs["Vector"])
    lo = tuple(max(0, c * 0.88) for c in color)
    hi = tuple(min(255, c * 1.08) for c in color)
    col = ramp(m, n.outputs["Fac"], [(0.3, lo), (0.7, hi)])
    if dirt:
        low = maprange(m, axis(m, "Z"), 0.45, 0.05)
        col = mixc(m, math_node(m, "MULTIPLY", low, dirt), col, dirt_color)
    wire(m, col, bsdf(m).inputs["Base Color"])
    return m


def walnut(name="walnut", color=(118, 70, 40), scale=(1, 8, 8)):
    m = material(name, color, rough=0.4, spec=0.4, coat=0.5)
    wave = node(
        m,
        "ShaderNodeTexWave",
        _wave_type="RINGS",
        _rings_direction="X",
        Scale=1.4,
        Distortion=4.0,
        Detail=3.0,
    )
    wire(m, coords(m, scale=scale), wave.inputs["Vector"])
    r, g, b = color
    wire(
        m,
        ramp(
            m,
            wave.outputs["Fac"],
            [
                (0.0, (min(255, r * 1.25), min(255, g * 1.25), min(255, b * 1.25))),
                (0.55, color),
                (1.0, (r * 0.62, g * 0.6, b * 0.6)),
            ],
        ),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, wave.outputs["Fac"], strength=0.05, distance=0.01)
    return m


def wood(name, color, stretch=(1, 22, 22), contrast=0.22, rough=0.55, coat=0.0):
    m = material(name, color, rough=rough, spec=0.35, coat=coat)
    n = node(m, "ShaderNodeTexNoise", Scale=2.2, Detail=9.0, Roughness=0.62, Distortion=1.2)
    wire(m, coords(m, scale=stretch), n.inputs["Vector"])
    r, g, b = color
    lo = (r * (1 - contrast), g * (1 - contrast * 1.05), b * (1 - contrast * 1.1))
    hi = (
        min(255, r * (1 + contrast * 0.6)),
        min(255, g * (1 + contrast * 0.6)),
        min(255, b * (1 + contrast * 0.6)),
    )
    wire(
        m,
        ramp(m, n.outputs["Fac"], [(0.25, lo), (0.5, color), (0.75, hi)]),
        bsdf(m).inputs["Base Color"],
    )
    bump(m, n.outputs["Fac"], strength=0.08, distance=0.01)
    return m


def bake(obj):
    """Moves an object's placement into its mesh, so object coordinates are world ones."""
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    return obj


def extrude_xy(name, points, thickness, z=0.0):
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z)) for x, y in points]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(
        bm,
        vec=(0, 0, thickness),
        verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)],
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def jaw_outline(cx, r, w, angle, steps=40, depth=0.02):
    """An open-end spanner head round (cx, 0): a disc with a slot of half-width w opening at `angle`."""
    off = math.asin(w / r)
    pts = []
    for k in range(steps + 1):
        a = angle + off + k / steps * (math.tau - 2 * off)
        pts.append((cx + r * math.cos(a), r * math.sin(a)))
    ux, uy = math.cos(angle), math.sin(angle)
    px, py = -uy, ux
    for k in range(11):
        psi = -math.pi / 2 + k / 10 * math.pi
        pts.append(
            (
                cx + ux * depth + w * (px * math.sin(psi) - ux * math.cos(psi)),
                uy * depth + w * (py * math.sin(psi) - uy * math.cos(psi)),
            )
        )
    return pts


# ---------------------------------------------------------------- tools


def spanner():
    from lib import join

    t = 0.045
    shaft = extrude_xy("shaft", [(-0.55, -0.065), (0.5, -0.06), (0.5, 0.06), (-0.55, 0.065)], t)
    jaw = extrude_xy("jaw", jaw_outline(-0.66, 0.2, 0.075, math.pi + math.radians(15)), t)
    ring = cylinder("ring", 0.16, t, (0.62, 0, t / 2), segments=48)
    hole = cylinder("hole", 0.085, 0.2, (0.62, 0, t / 2), segments=12)
    cut(ring, hole)
    for o in (shaft, jaw, ring):
        apply_mods(o)
    return join([shaft, jaw, ring], "spanner")


def tools():
    stage(azimuth=0, elevation=62)
    chrome = steel("chrome", (198, 202, 208), rough=0.2)
    s = spanner()
    bevel(s, 0.012, 2)
    give(s, chrome)
    s.rotation_euler = (0, 0, math.radians(-38))
    s.location = (0, 0, 0.0)
    ash = wood("ash", (206, 156, 96), stretch=(26, 26, 1), contrast=0.18, rough=0.4, coat=0.4)
    handle = cylinder(
        "handle", 0.065, 1.35, (0, 0, 0), rotation=(0, math.pi / 2, 0), segments=40, radius2=0.048
    )
    handle.location = (0.05, 0, 0.0)
    smooth(handle)
    give(handle, ash)
    head_m = steel("head", (92, 96, 104), rough=0.35)
    face_m = steel("face", (196, 198, 204), rough=0.18)
    head = box("head", (0.2, 0.42, 0.2), (-0.66, 0.0, 0.0))
    bevel(head, 0.03, 3)
    give(head, head_m)
    face = cylinder(
        "face", 0.115, 0.14, (-0.66, -0.27, 0.0), rotation=(math.pi / 2, 0, 0), segments=40
    )
    bevel(face, 0.025, 3)
    give(face, face_m)
    peen = sphere("peen", (-0.66, 0.27, 0.0), 0.12, scale=(1, 0.9, 1))
    give(peen, face_m)
    neck = cylinder(
        "neck",
        0.08,
        0.12,
        (-0.66, 0.2, 0.0),
        rotation=(math.pi / 2, 0, 0),
        segments=40,
        radius2=0.095,
    )
    give(neck, head_m)
    hammer = [handle, head, face, peen, neck]
    root = bpy.data.objects.new("hammer", None)
    bpy.context.scene.collection.objects.link(root)
    for o in hammer:
        o.parent = root
    root.rotation_euler = (math.radians(-1.0), 0, math.radians(40))
    root.location = (0.08, 0.06, 0.1)
    return [s, *hammer]


# ---------------------------------------------------------------- machinery


def gear(name, teeth, module, thickness, holes=5, phase=0.0):
    pitch = teeth * module / 2
    tip, root = pitch + module, pitch - 1.2 * module
    p = math.tau / teeth
    pts = []
    for k in range(teeth):
        a = k * p + phase
        for f, r in (
            (0.0, root),
            (0.1, root + 0.35 * module),
            (0.17, tip),
            (0.43, tip),
            (0.5, root + 0.35 * module),
            (0.6, root),
        ):
            pts.append((r * math.cos(a + f * p), r * math.sin(a + f * p)))
        pts.append((root * math.cos(a + 0.8 * p), root * math.sin(a + 0.8 * p)))
    g = extrude(name, pts, thickness)
    if holes:
        for k in range(holes):
            a = k * math.tau / holes + phase
            rr = root * 0.55 + 0.22 * pitch * 0.5
            c = cylinder(
                "hole",
                root * 0.22,
                thickness * 3,
                (rr * math.cos(a), 0, rr * math.sin(a)),
                rotation=(math.pi / 2, 0, 0),
                segments=32,
            )
            cut(g, c)
    hub = cylinder(
        "axle", pitch * 0.12, thickness * 2.6, (0, 0, 0), rotation=(math.pi / 2, 0, 0), segments=32
    )
    cut(g, hub)
    return g, pitch, tip


def machinery():
    stage(azimuth=-24, elevation=20)
    m1 = steel("gear1", (168, 172, 178), rough=0.3)
    m2 = steel("gear2", (120, 124, 132), rough=0.34)
    brass = material("brass", (196, 150, 70), rough=0.3, spec=0.6, metal=1.0)
    module = 0.1
    n1, n2 = 20, 12
    big, pitch1, tip1 = gear("big", n1, module, 0.26, holes=5)
    small, pitch2, tip2 = gear("small", n2, module, 0.26, holes=0)
    dist = pitch1 + pitch2
    c1 = Vector((-0.55, 0, tip1))
    dz = tip2 - tip1
    dx = math.sqrt(dist * dist - dz * dz)
    c2 = Vector((c1.x + dx, 0, tip2))
    theta = math.atan2(dz, dx)
    p1, p2 = math.tau / n1, math.tau / n2
    big.rotation_euler = (0, 0.8 * p1 - theta, 0)
    small.rotation_euler = (0, 0.3 * p2 - theta - math.pi, 0)
    big.location, small.location = c1, c2
    for g in (big, small):
        bevel(g, 0.012, 2)
        flat(g)
    give(big, m1)
    give(small, m2)
    objs = [big, small]
    for c, pitch, m in ((c1, pitch1, m2), (c2, pitch2, m1)):
        boss = cylinder("boss", pitch * 0.26, 0.34, c, rotation=(math.pi / 2, 0, 0), segments=40)
        bevel(boss, 0.015, 2)
        objs.append(give(boss, m))
        shaft = cylinder(
            "shaft",
            pitch * 0.12,
            0.6,
            c + Vector((0, -0.05, 0)),
            rotation=(math.pi / 2, 0, 0),
            segments=32,
        )
        bevel(shaft, 0.01, 2)
        objs.append(give(shaft, brass))
    return objs


# ---------------------------------------------------------------- electronics


def arch(half, low, rise, steps=24, base=0.0):
    pts = [(-half, base), (half, base), (half, low)]
    for k in range(1, steps):
        t = k / steps * math.pi
        pts.append((half * math.cos(t), low + rise * math.sin(t)))
    pts.append((-half, low))
    return pts


def radio(
    cabinet=(122, 74, 42),
    plinth=(76, 46, 26),
    cloth_dark=(178, 150, 104),
    cloth_light=(230, 210, 164),
    bars=(92, 54, 30),
):
    """A valve radio with an arched cabinet over its cloth grille, a dial and two knobs."""
    cab_m = wood("cabinet", cabinet, stretch=(18, 18, 1.4), contrast=0.3, rough=0.35, coat=0.6)
    cab = extrude("cabinet", arch(0.48, 0.62, 0.48, base=0.05), 0.5)
    bevel(cab, 0.035, 3)
    give(cab, cab_m)
    objs = [cab]
    base = box("plinth", (1.04, 0.56, 0.07), (0, 0, 0.035))
    bevel(base, 0.02, 2)
    objs.append(
        give(
            base,
            wood("plinth", plinth, stretch=(1, 18, 18), contrast=0.25, rough=0.35, coat=0.6),
        )
    )
    cloth = material("cloth", cloth_light, rough=0.9, sheen=0.5)
    weave = node(cloth, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=60.0)
    wire(cloth, coords(cloth), weave.inputs["Vector"])
    weave2 = node(cloth, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="Z", Scale=60.0)
    wire(cloth, coords(cloth), weave2.inputs["Vector"])
    w = math_node(cloth, "MULTIPLY", weave.outputs["Fac"], weave2.outputs["Fac"])
    wire(
        cloth,
        ramp(cloth, w, [(0.0, cloth_dark), (1.0, cloth_light)]),
        bsdf(cloth).inputs["Base Color"],
    )
    grille = extrude("grille", arch(0.32, 0.72, 0.32, base=0.42), 0.02, y=-0.25)
    objs.append(give(grille, cloth))
    bar_m = wood("bars", bars, stretch=(18, 18, 1), contrast=0.2, rough=0.35, coat=0.6)
    for x in (-0.16, 0.0, 0.16):
        top = 0.72 + 0.32 * math.sqrt(max(0.0, 1 - (x / 0.32) ** 2)) - 0.02
        b = box("bar", (0.045, 0.04, top - 0.42), (x, -0.265, (top + 0.42) / 2))
        bevel(b, 0.01, 2)
        objs.append(give(b, bar_m))
    rim = material("rim", (206, 164, 80), rough=0.25, spec=0.6, metal=1.0)
    dial_face = material("dial", (240, 226, 184), rough=0.3, spec=0.5, coat=0.6)
    objs.append(
        give(
            cylinder(
                "dial", 0.1, 0.03, (0, -0.255, 0.25), rotation=(math.pi / 2, 0, 0), segments=48
            ),
            dial_face,
        )
    )
    objs.append(
        give(torus("dialrim", (0, -0.27, 0.25), 0.1, 0.015, rotation=(math.pi / 2, 0, 0)), rim)
    )
    objs.append(
        tube(
            "needle",
            [(0, -0.275, 0.25), (0.05, -0.275, 0.32)],
            0.006,
            material("needle", (150, 30, 26), rough=0.4),
        )
    )
    bakelite = material("knob", (40, 26, 18), rough=0.3, spec=0.5, coat=0.5)
    for x in (-0.3, 0.3):
        k = cylinder(
            "knob",
            0.055,
            0.07,
            (x, -0.28, 0.2),
            rotation=(math.pi / 2, 0, 0),
            segments=32,
            radius2=0.048,
        )
        bevel(k, 0.012, 2)
        objs.append(give(k, bakelite))
    return objs


def electronics():
    """A chip: a teal package with its die glowing through the middle, legs on every side."""
    stage(azimuth=-28, elevation=34)
    package = material("package", (30, 86, 92), rough=0.38, spec=0.45, coat=0.3)
    n = node(package, "ShaderNodeTexNoise", Scale=90.0, Detail=2.0)
    wire(package, coords(package), n.inputs["Vector"])
    bump(package, n.outputs["Fac"], strength=0.05, distance=0.004)
    body = box("package", (1.0, 1.0, 0.16), (0, 0, 0.14))
    bevel(body, 0.03, 3)
    objs = [give(body, package)]
    seat = box("seat", (0.62, 0.62, 0.03), (0, 0, 0.23))
    bevel(seat, 0.012, 2)
    objs.append(give(seat, material("seat", (44, 128, 132), rough=0.3, spec=0.5, coat=0.6)))
    die = material("die", (92, 224, 232), rough=0.15, spec=0.6, coat=1.0)
    b = bsdf(die)
    b.inputs["Emission Color"].default_value = (*lin((92, 224, 232)), 1)
    b.inputs["Emission Strength"].default_value = 0.35
    window = box("die", (0.36, 0.36, 0.03), (0, 0, 0.255))
    bevel(window, 0.008, 2)
    objs.append(give(window, die))
    dot = material("dot", (214, 220, 224), rough=0.4, spec=0.4)
    objs.append(give(cylinder("mark", 0.035, 0.01, (-0.39, -0.39, 0.225), segments=24), dot))
    legs = steel("legs", (196, 200, 206), rough=0.2)
    for side in range(4):
        angle = side * math.pi / 2
        c, s = math.cos(angle), math.sin(angle)
        for k in range(4):
            t = -0.33 + k * 0.22
            pts = [(0.48, t, 0.14), (0.58, t, 0.14), (0.63, t, 0.03), (0.71, t, 0.02)]
            pts = [(x * c - y * s, x * s + y * c, z) for x, y, z in pts]
            objs.append(tube("leg", pts, 0.022, legs))
    return objs


# ---------------------------------------------------------------- appliances


def fridge():
    """A rounded enamel refrigerator of the 1950s: a freezer door over the big one, chrome
    handles and a grille at its foot."""
    enamel = material("enamel", (236, 240, 242), rough=0.2, spec=0.55, coat=0.7)
    body = box("fridge", (0.66, 0.62, 1.42), (0, 0, 0.75))
    bevel(body, 0.12, 8)
    smooth(body)
    objs = [give(body, enamel)]
    seam = material("seam", (120, 126, 132), rough=0.4)
    objs.append(give(box("seam", (0.6, 0.02, 0.016), (0, -0.312, 1.1)), seam))
    chrome = steel("chrome", (214, 218, 224), rough=0.12)
    for z0, z1 in ((1.18, 1.36), (0.6, 1.0)):
        objs.append(
            tube(
                "handle",
                [
                    (0.22, -0.32, z0),
                    (0.22, -0.37, z0 + 0.03),
                    (0.22, -0.37, z1 - 0.03),
                    (0.22, -0.32, z1),
                ],
                0.022,
                chrome,
            )
        )
    badge = material("badge", (52, 104, 168), rough=0.2, spec=0.6, coat=0.8)
    objs.append(give(box("badge", (0.16, 0.02, 0.04), (-0.12, -0.315, 0.98)), badge))
    grille = material("grille", (64, 66, 70), rough=0.5)
    objs.append(give(box("grille", (0.5, 0.02, 0.07), (0, -0.312, 0.12)), grille))
    return objs


def computer():
    """A beige desktop computer: its case, a deep monitor on it glowing blue and a keyboard."""
    beige = material("beige", (216, 206, 182), rough=0.45, spec=0.4)
    shade = material("shade", (196, 186, 162), rough=0.5, spec=0.35)
    case = box("case", (0.86, 0.66, 0.2), (0, 0.04, 0.1))
    bevel(case, 0.03, 3)
    objs = [give(case, beige)]
    slot = material("slot", (60, 58, 54), rough=0.6)
    objs.append(give(box("slot", (0.24, 0.02, 0.025), (0.2, -0.29, 0.12)), slot))
    led = material("led", (96, 210, 90), rough=0.3)
    bled = bsdf(led)
    bled.inputs["Emission Color"].default_value = (*lin((96, 210, 90)), 1)
    bled.inputs["Emission Strength"].default_value = 1.0
    objs.append(give(box("led", (0.03, 0.02, 0.02), (-0.32, -0.29, 0.1)), led))
    back = box("tube", (0.46, 0.36, 0.4), (0, 0.24, 0.43))
    bevel(back, 0.06, 4)
    objs.append(give(back, shade))
    front = box("monitor", (0.68, 0.18, 0.58), (0, -0.05, 0.5))
    bevel(front, 0.04, 3)
    objs.append(give(front, beige))
    screen = material("screen", (40, 88, 160), rough=0.08, spec=0.7, coat=1.0)
    sb = bsdf(screen)
    sb.inputs["Emission Color"].default_value = (*lin((52, 120, 200)), 1)
    sb.inputs["Emission Strength"].default_value = 0.45
    glass_face = box("screen", (0.54, 0.03, 0.43), (0, -0.14, 0.52))
    bevel(glass_face, 0.03, 4)
    objs.append(give(glass_face, screen))
    text = material("text", (150, 220, 240), rough=0.3)
    tb = bsdf(text)
    tb.inputs["Emission Color"].default_value = (*lin((150, 220, 240)), 1)
    tb.inputs["Emission Strength"].default_value = 1.0
    for k, w in enumerate((0.34, 0.24, 0.3)):
        objs.append(
            give(box("line", (w, 0.01, 0.03), (-0.2 + w / 2, -0.158, 0.64 - k * 0.08)), text)
        )
    keys = box("keyboard", (0.82, 0.3, 0.05), (0, -0.56, 0.04), (0.08, 0, 0))
    bevel(keys, 0.02, 2)
    objs.append(give(keys, beige))
    for row in range(3):
        bar = box(
            "keys",
            (0.72 - row * 0.04, 0.06, 0.03),
            (0, -0.66 + row * 0.08, 0.065 + row * 0.006),
            (0.08, 0, 0),
        )
        objs.append(give(bar, shade))
    return objs


def appliances():
    """A refrigerator, a desktop computer and a brown valve radio: what a home buys for its
    kitchen and its parlour."""
    stage(azimuth=-24, elevation=18)
    shiny_world()
    cool = group(fridge(), location=(-0.42, 0.34, 0.0))
    pc = group(computer(), location=(0.38, -0.02, 0.0))
    wireless = radio()
    group(wireless, location=(-0.5, -0.5, 0.0))
    wireless[0].parent.scale = (0.58, 0.58, 0.58)
    return [*cool, *pc, *wireless]


# ---------------------------------------------------------------- cars


MAROON = (200, 44, 66)


def car_paint():
    m = material("carpaint", MAROON, rough=0.3, spec=0.5, coat=1.0)
    z, x = axis(m, "Z"), axis(m, "X")
    geo = node(m, "ShaderNodeNewGeometry")
    sep = node(m, "ShaderNodeSeparateXYZ")
    wire(m, geo.outputs["Normal"], sep.inputs[0])
    band = math_node(m, "MULTIPLY", maprange(m, z, 0.98, 1.0), maprange(m, z, 1.3, 1.28))
    back = math_node(
        m, "SUBTRACT", 0.98, math_node(m, "MULTIPLY", math_node(m, "SUBTRACT", z, 0.98), 1.1)
    )
    xs = maprange(m, math_node(m, "SUBTRACT", back, x), 0.0, 0.02)
    ny = math_node(m, "ABSOLUTE", sep.outputs["Y"])
    nx = math_node(m, "ABSOLUTE", sep.outputs["X"])
    flat_face = math_node(m, "MAXIMUM", maprange(m, ny, 0.86, 0.92), maprange(m, nx, 0.7, 0.78))
    pillar = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", x, 0.24)), 0.035, 0.05)
    glass = math_node(
        m,
        "MULTIPLY",
        math_node(m, "MULTIPLY", band, xs),
        math_node(m, "MULTIPLY", flat_face, pillar),
    )
    col = mixc(m, glass, MAROON, (40, 50, 62))
    wire(m, col, bsdf(m).inputs["Base Color"])
    wire(m, ramp(m, glass, [(0.0, (76, 76, 76)), (1.0, (12, 12, 12))]), bsdf(m).inputs["Roughness"])
    return m


def fender(name, x, side, length, height, axle):
    s = sphere(name, (0, 0, 0), 1.0, segments=48, rings=24)
    bm = bmesh.new()
    bm.from_mesh(s.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context="VERTS")
    bm.to_mesh(s.data)
    bm.free()
    s.scale = (length, 0.16, height)
    s.location = (x, side * 0.47, axle - 0.02)
    s.modifiers.new("thick", "SOLIDIFY").thickness = 0.04
    return s


def cars():
    stage(azimuth=-50, elevation=20)
    lower = extrude(
        "lower",
        [
            (-0.66, 0.4),
            (1.22, 0.4),
            (1.42, 0.5),
            (1.46, 0.66),
            (1.36, 0.8),
            (1.1, 0.92),
            (-0.66, 0.92),
        ],
        0.9,
    )
    bonnet = extrude(
        "bonnet", [(-1.42, 0.42), (-0.55, 0.42), (-0.55, 0.94), (-1.0, 0.92), (-1.4, 0.86)], 0.64
    )
    cabin = extrude(
        "cabin",
        [(-0.64, 0.86), (-0.46, 1.36), (0.55, 1.4), (0.86, 1.3), (1.12, 0.98), (1.2, 0.86)],
        0.86,
    )
    body = blend([lower, bonnet, cabin], "body", voxel=0.016, smooth_iters=16, factor=0.8)
    bake(body)
    give(body, car_paint())
    objs = [body]
    black = material("fender", (22, 22, 24), rough=0.25, spec=0.5, coat=0.9)
    axle = 0.33
    for side in (-1, 1):
        objs.append(give(fender("ffront", -0.95, side, 0.52, 0.44, axle), black))
        objs.append(give(fender("frear", 0.88, side, 0.5, 0.44, axle), black))
        rb = box("board", (1.0, 0.18, 0.04), (-0.04, side * 0.5, 0.33))
        bevel(rb, 0.012, 2)
        objs.append(give(rb, black))
    tyre = material("tyre", (30, 30, 32), rough=0.7, spec=0.3)
    disc = material("disc", (232, 222, 196), rough=0.35, spec=0.5, coat=0.6)
    chrome = steel("chrome", (214, 216, 222), rough=0.12)
    for x in (-0.95, 0.88):
        for side in (-1, 1):
            objs.append(
                give(
                    torus(
                        "tyre", (x, side * 0.45, axle), 0.235, 0.095, rotation=(math.pi / 2, 0, 0)
                    ),
                    tyre,
                )
            )
            objs.append(
                give(
                    cylinder(
                        "disc",
                        0.22,
                        0.12,
                        (x, side * 0.45, axle),
                        rotation=(math.pi / 2, 0, 0),
                        segments=32,
                    ),
                    disc,
                )
            )
            objs.append(
                give(sphere("hub", (x, side * 0.51, axle), 0.09, scale=(1, 0.5, 1)), chrome)
            )
    gm = material("grille", (210, 212, 218), rough=0.2, spec=0.6, metal=1.0)
    bars = node(gm, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="Y", Scale=18.0)
    wire(gm, coords(gm), bars.inputs["Vector"])
    wire(
        gm,
        ramp(
            gm,
            bars.outputs["Fac"],
            [
                (0.0, (36, 36, 40)),
                (0.45, (36, 36, 40)),
                (0.6, (214, 216, 222)),
                (1.0, (214, 216, 222)),
            ],
        ),
        bsdf(gm).inputs["Base Color"],
    )
    grille = box("grille", (0.06, 0.46, 0.4), (-1.42, 0, 0.66))
    bevel(grille, 0.025, 3)
    objs.append(give(grille, gm))
    frame = box("gframe", (0.05, 0.52, 0.46), (-1.4, 0, 0.66))
    bevel(frame, 0.03, 3)
    objs.append(give(frame, chrome))
    objs.append(give(sphere("cap", (-1.38, 0, 0.9), 0.035), chrome))
    lens = material("lens", (246, 238, 206), rough=0.1, spec=0.8, coat=1.0)
    for side in (-1, 1):
        lamp = sphere("lamp", (-1.24, side * 0.38, 0.8), 0.1, scale=(0.9, 1, 1))
        objs.append(give(lamp, chrome))
        objs.append(give(sphere("lens", (-1.32, side * 0.38, 0.8), 0.085, scale=(0.3, 1, 1)), lens))
        objs.append(
            tube("stalk", [(-1.22, side * 0.38, 0.7), (-1.2, side * 0.4, 0.6)], 0.018, chrome)
        )
    for x in (-1.56, 1.52):
        bumper = box("bumper", (0.07, 1.06, 0.08), (x, 0, 0.36))
        bevel(bumper, 0.03, 3)
        objs.append(give(bumper, chrome))
        for side in (-1, 1):
            br = box(
                "bracket", (0.14, 0.04, 0.04), (x + (0.07 if x < 0 else -0.07), side * 0.3, 0.38)
            )
            objs.append(give(br, chrome))
    return objs


# ---------------------------------------------------------------- guns


def guns():
    stage(azimuth=0, elevation=64)
    stock_m = walnut("stock", (128, 72, 36), scale=(1, 14, 14))
    stock = extrude(
        "stock",
        [
            (1.1, 0.07),
            (1.13, -0.25),
            (0.92, -0.2),
            (0.62, -0.1),
            (0.46, -0.1),
            (0.4, -0.05),
            (0.18, -0.055),
            (-0.72, -0.04),
            (-0.8, -0.005),
            (-0.76, 0.03),
            (0.12, 0.035),
            (0.36, 0.02),
            (0.56, 0.05),
        ],
        0.09,
    )
    bevel(stock, 0.025, 3)
    give(stock, stock_m)
    blued = material("blued", (52, 56, 64), rough=0.3, spec=0.6, metal=0.8)
    objs = [stock]
    objs.append(
        give(
            cylinder(
                "barrel", 0.026, 1.28, (-0.5, 0, 0.055), rotation=(0, math.pi / 2, 0), segments=24
            ),
            blued,
        )
    )
    rec = cylinder(
        "receiver", 0.042, 0.36, (0.16, 0, 0.06), rotation=(0, math.pi / 2, 0), segments=24
    )
    bevel(rec, 0.01, 2)
    objs.append(give(rec, blued))
    objs.append(
        tube("bolt", [(0.3, 0.0, 0.08), (0.31, -0.08, 0.06), (0.32, -0.15, 0.0)], 0.014, blued)
    )
    objs.append(give(sphere("knob", (0.32, -0.16, -0.01), 0.035), blued))
    objs.append(
        tube(
            "guard",
            [(0.13, 0, -0.04), (0.16, 0, -0.12), (0.26, 0, -0.13), (0.33, 0, -0.06)],
            0.012,
            blued,
        )
    )
    objs.append(tube("trigger", [(0.24, 0, -0.04), (0.23, 0, -0.1)], 0.01, blued))
    for x in (-0.38, -0.68):
        band = cylinder("band", 0.05, 0.03, (x, 0, 0.02), rotation=(0, math.pi / 2, 0), segments=24)
        objs.append(give(band, blued))
    objs.append(give(box("sight", (0.03, 0.012, 0.05), (-1.12, 0, 0.09)), blued))
    objs.append(
        give(box("butt", (0.03, 0.1, 0.33), (1.125, 0, -0.09), rotation=(0, -0.09, 0)), blued)
    )
    leather = material("sling", (102, 66, 36), rough=0.6, spec=0.3)
    sling = tube(
        "sling",
        [
            (-0.68, 0.0, -0.03),
            (-0.4, 0.0, -0.13),
            (0.2, 0.0, -0.2),
            (0.62, 0.0, -0.19),
            (0.86, 0.0, -0.15),
        ],
        0.02,
        leather,
    )
    sling.data.bevel_depth = 0.0
    sling.data.extrude = 0.022
    sling.data.bevel_depth = 0.006
    objs.append(sling)
    root = group(objs, rotation=(-math.pi / 2, 0, math.radians(-44)), location=(0, 0, 0.08))
    bpy.data.objects["root"].scale = (0.86, 1.0, 1.2)
    return root


# ---------------------------------------------------------------- tanks


def stadium(half, low, high, front_rise=0.0, steps=10):
    r = (high - low) / 2
    pts = []
    cz = low + r
    for k in range(steps + 1):
        a = -math.pi / 2 + k / steps * math.pi
        pts.append((half - r + r * math.cos(a), cz + r * math.sin(a)))
    for k in range(steps + 1):
        a = math.pi / 2 + k / steps * math.pi
        pts.append(
            (
                -half + r + (r + front_rise * 0.3) * math.cos(a),
                cz + front_rise * 0.5 + (r + front_rise * 0.5) * math.sin(a),
            )
        )
    return pts


def tanks():
    stage(azimuth=-48, elevation=24)
    olive = paint("olive", (92, 98, 56), rough=0.6, dirt=0.6, dirt_color=(110, 94, 70))
    dark = material("track", (54, 50, 46), rough=0.6, spec=0.4, metal=0.4)
    links = node(dark, "ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=26.0)
    wire(dark, coords(dark), links.inputs["Vector"])
    wire(
        dark,
        ramp(
            dark,
            links.outputs["Fac"],
            [(0.0, (30, 28, 26)), (0.5, (70, 64, 56)), (1.0, (96, 90, 80))],
        ),
        bsdf(dark).inputs["Base Color"],
    )
    bump(dark, links.outputs["Fac"], strength=0.6, distance=0.02)
    objs = []
    for side in (-1, 1):
        t = extrude("track", stadium(1.22, 0.0, 0.56, front_rise=0.12), 0.3, y=side * 0.58)
        bevel(t, 0.03, 2)
        objs.append(give(t, dark))
        for _k, x in enumerate((-0.72, -0.36, 0.0, 0.36, 0.72)):
            w = cylinder(
                "wheel",
                0.17,
                0.08,
                (x, side * 0.75, 0.2),
                rotation=(math.pi / 2, 0, 0),
                segments=32,
            )
            bevel(w, 0.02, 2)
            objs.append(give(w, olive))
            objs.append(
                give(
                    cylinder(
                        "hubcap",
                        0.06,
                        0.1,
                        (x, side * 0.77, 0.2),
                        rotation=(math.pi / 2, 0, 0),
                        segments=24,
                    ),
                    dark,
                )
            )
        sp = cylinder(
            "sprocket",
            0.19,
            0.1,
            (-1.0, side * 0.75, 0.36),
            rotation=(math.pi / 2, 0, 0),
            segments=32,
        )
        bevel(sp, 0.02, 2)
        objs.append(give(sp, olive))
        idl = cylinder(
            "idler", 0.16, 0.1, (1.02, side * 0.75, 0.3), rotation=(math.pi / 2, 0, 0), segments=32
        )
        objs.append(give(idl, olive))
    hull = extrude(
        "hull", [(-1.3, 0.34), (-0.7, 0.86), (1.1, 0.86), (1.26, 0.72), (1.26, 0.34)], 1.5
    )
    bevel(hull, 0.04, 2)
    objs.append(give(hull, olive))
    turret = lathe(
        "turret",
        [
            (0.0, 0.84),
            (0.52, 0.84),
            (0.55, 0.92),
            (0.52, 1.12),
            (0.42, 1.24),
            (0.2, 1.3),
            (0.0, 1.31),
        ],
        steps=48,
    )
    turret.scale = (1.2, 1.0, 1.0)
    turret.location = (0.1, 0, 0)
    objs.append(give(smooth(turret, subdiv=1), olive))
    mantlet = box("mantlet", (0.18, 0.5, 0.26), (-0.55, 0, 1.06))
    bevel(mantlet, 0.06, 3)
    objs.append(give(mantlet, olive))
    gun = cylinder(
        "gun",
        0.055,
        1.25,
        (-1.2, 0, 1.06),
        rotation=(0, math.pi / 2, 0),
        segments=32,
        radius2=0.065,
    )
    objs.append(give(gun, olive))
    objs.append(
        give(
            cylinder(
                "muzzle", 0.075, 0.14, (-1.8, 0, 1.06), rotation=(0, math.pi / 2, 0), segments=32
            ),
            olive,
        )
    )
    hatch = cylinder("hatch", 0.17, 0.06, (0.32, 0.12, 1.32), segments=32)
    bevel(hatch, 0.02, 2)
    objs.append(give(hatch, olive))
    return objs


# ---------------------------------------------------------------- planes


def planes():
    stage(azimuth=-38, elevation=24)
    red = material("blue", (56, 95, 139), rough=0.3, spec=0.5, coat=0.8)
    grey = material("grey", (122, 128, 136), rough=0.3, spec=0.5, coat=0.8)
    alu = steel("alu", (196, 200, 206), rough=0.25)
    prof = [
        (0.0, 0.0),
        (0.1, 0.02),
        (0.2, 0.1),
        (0.24, 0.3),
        (0.25, 0.55),
        (0.24, 0.9),
        (0.2, 1.3),
        (0.13, 1.8),
        (0.07, 2.2),
        (0.03, 2.38),
        (0.0, 2.4),
    ]
    body = lathe("fuselage", prof, steps=48)
    body.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    body.data.transform(Matrix.Diagonal((1, 0.92, 1.05, 1)))
    body.data.transform(Matrix.Translation((-1.2, 0, 0)))
    smooth(body, subdiv=1)
    m = material("body", (204, 212, 222), rough=0.3, spec=0.5, coat=0.8)
    x = axis(m, "X")
    nose = maprange(m, x, -0.78, -0.82)
    wire(m, mixc(m, nose, (204, 212, 222), (112, 118, 124)), bsdf(m).inputs["Base Color"])
    wire(
        m,
        mixc(m, nose, (0.3, 0.3, 0.3) and (77, 77, 77), (140, 140, 140)),
        bsdf(m).inputs["Metallic"],
    ) if False else None
    give(body, m)
    objs = [body]
    wing = sphere("wing", (-0.3, 0, -0.1), 1.0, scale=(0.42, 1.7, 0.05), segments=64, rings=24)
    objs.append(give(wing, grey))
    tail = sphere("tailplane", (1.0, 0, 0.04), 1.0, scale=(0.2, 0.55, 0.025))
    objs.append(give(tail, red))
    fin = extrude("fin", [(0.82, 0.08), (1.08, 0.46), (1.2, 0.48), (1.22, 0.06)], 0.03)
    bevel(fin, 0.012, 2)
    objs.append(give(fin, red))
    glass = material("canopy", (48, 64, 82), rough=0.05, spec=0.8, coat=1.0)
    objs.append(give(sphere("canopy", (0.05, 0, 0.2), 1.0, scale=(0.32, 0.13, 0.14)), glass))
    spinner = lathe(
        "spinner", [(0.0, 0.0), (0.06, 0.03), (0.11, 0.1), (0.12, 0.16), (0.0, 0.16)], steps=32
    )
    spinner.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    spinner.location = (-1.34, 0, 0)
    objs.append(give(smooth(spinner, subdiv=1), alu))
    prop = material("prop", (40, 34, 30), rough=0.4)
    for k in range(3):
        a = k * math.tau / 3 + 0.3
        blade = box("blade", (0.03, 0.08, 0.5), (0, 0, 0))
        bevel(blade, 0.02, 2)
        blade.rotation_euler = (a, 0.25, 0)
        blade.location = (-1.24, -math.sin(a) * 0.27, math.cos(a) * 0.27)
        objs.append(give(blade, prop))
    return group(objs, rotation=(math.radians(14), math.radians(-5), 0), location=(0, 0, 1.1))


# ---------------------------------------------------------------- goods


def goods():
    stage(azimuth=-32, elevation=24)
    wood_fn = globals()["wood"]
    wood = material("crate", (84, 124, 214), rough=0.7, spec=0.25)
    geo = node(wood, "ShaderNodeNewGeometry")
    sep = node(wood, "ShaderNodeSeparateXYZ")
    wire(wood, geo.outputs["Normal"], sep.inputs[0])
    top = math_node(wood, "GREATER_THAN", math_node(wood, "ABSOLUTE", sep.outputs["Z"]), 0.5)
    z, y = axis(wood, "Z"), axis(wood, "Y")
    u = math_node(
        wood,
        "ADD",
        math_node(wood, "MULTIPLY", z, math_node(wood, "SUBTRACT", 1.0, top)),
        math_node(wood, "MULTIPLY", y, top),
    )
    f = math_node(wood, "FRACT", math_node(wood, "MULTIPLY", u, 4.2))
    seam = maprange(
        wood, math_node(wood, "ABSOLUTE", math_node(wood, "SUBTRACT", f, 0.5)), 0.47, 0.5
    )
    board = math_node(wood, "FLOOR", math_node(wood, "MULTIPLY", u, 4.2))
    shade = node(wood, "ShaderNodeTexWhiteNoise", _noise_dimensions="1D")
    wire(wood, board, shade.inputs["W"])
    grain = node(wood, "ShaderNodeTexNoise", Scale=2.2, Detail=9.0, Roughness=0.62, Distortion=1.2)
    wire(wood, coords(wood, scale=(1, 1, 22)), grain.inputs["Vector"])
    col = ramp(
        wood,
        grain.outputs["Fac"],
        [(0.25, (70, 104, 184)), (0.5, (84, 124, 214)), (0.75, (110, 150, 228))],
    )
    col = mixc(wood, math_node(wood, "MULTIPLY", shade.outputs["Value"], 0.35), col, (52, 80, 140))
    col = mixc(wood, seam, col, (34, 50, 92))
    wire(wood, col, bsdf(wood).inputs["Base Color"])
    bump(wood, math_node(wood, "MULTIPLY", seam, -1.0), strength=0.4, distance=0.02)
    core = box("core", (0.94, 0.94, 0.94), (0, 0, 0.5))
    bevel(core, 0.01, 1)
    objs = [give(core, wood)]
    frame = wood_fn("frame", (59, 87, 146), stretch=(1, 1, 22), contrast=0.22, rough=0.7)
    post_m = wood_fn("post", (59, 87, 146), stretch=(22, 22, 1), contrast=0.22, rough=0.7)
    w, h = 0.13, 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = box("post", (w, w, 1.0), (sx * (h - w / 2 + 0.02), sy * (h - w / 2 + 0.02), 0.5))
            bevel(b, 0.012, 2)
            objs.append(give(b, post_m))
    for sz in (0.035, 0.965):
        for sy in (-1, 1):
            b = box(
                "rail",
                (1.0, w, w),
                (0, sy * (h - w / 2 + 0.02), sz + (w / 2 - 0.035) * (1 if sz < 0.5 else -1) * 0),
            )
            b.location.z = w / 2 if sz < 0.5 else 1.0 - w / 2
            bevel(b, 0.012, 2)
            objs.append(give(b, frame))
        for sx in (-1, 1):
            b = box(
                "rail",
                (w, 1.0, w),
                (sx * (h - w / 2 + 0.02), 0, w / 2 if sz < 0.5 else 1.0 - w / 2),
            )
            bevel(b, 0.012, 2)
            objs.append(give(b, frame))
    d = math.hypot(0.94 - 2 * w, 0.94 - 2 * w)
    for face_x, _face_y, _rot in (
        (0, -0.5, (0, math.radians(45), 0)),
        (-0.5, 0, (math.radians(-45), 0, 0)),
    ):
        if face_x == 0:
            b = box("brace", (d, 0.05, w * 0.9), (0, -0.5, 0.5), rotation=(0, math.radians(45), 0))
        else:
            b = box("brace", (0.05, d, w * 0.9), (-0.5, 0, 0.5), rotation=(math.radians(-45), 0, 0))
        bevel(b, 0.01, 2)
        objs.append(give(b, frame))
    iron = material("iron", (58, 56, 54), rough=0.45, spec=0.5, metal=0.7)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (0, 1):
                c = box("corner", (0.17, 0.17, 0.17), (sx * 0.47, sy * 0.47, 0.06 + sz * 0.88))
                bevel(c, 0.015, 2)
                objs.append(give(c, iron))
    return objs


# ---------------------------------------------------------------- rubber


def rubber():
    stage(azimuth=-30, elevation=16)
    m = material("rubber", (34, 34, 36), rough=0.62, spec=0.35)
    gr = node(m, "ShaderNodeTexGradient", _gradient_type="RADIAL")
    wire(m, coords(m, "Object"), gr.inputs["Vector"])
    math_node(m, "FRACT", math_node(m, "MULTIPLY", gr.outputs["Fac"], 36.0))
    zz = axis(m, "Z")
    zig = math_node(
        m,
        "FRACT",
        math_node(
            m,
            "ADD",
            math_node(m, "MULTIPLY", gr.outputs["Fac"], 36.0),
            math_node(m, "MULTIPLY", math_node(m, "ABSOLUTE", zz), 2.2),
        ),
    )
    groove = maprange(m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", zig, 0.5)), 0.38, 0.46)
    r = node(m, "ShaderNodeVectorMath", _operation="LENGTH")
    sepn = node(m, "ShaderNodeSeparateXYZ")
    comb = node(m, "ShaderNodeCombineXYZ")
    tc = node(m, "ShaderNodeTexCoord")
    wire(m, tc.outputs["Object"], sepn.inputs[0])
    wire(m, sepn.outputs["X"], comb.inputs["X"])
    wire(m, sepn.outputs["Y"], comb.inputs["Y"])
    wire(m, comb.outputs[0], r.inputs[0])
    tread = maprange(m, r.outputs["Value"], 0.74, 0.78)
    mid = maprange(m, math_node(m, "ABSOLUTE", zz), 0.035, 0.05)
    g = math_node(m, "MULTIPLY", math_node(m, "MULTIPLY", groove, tread), 1.0)
    g = math_node(
        m, "MAXIMUM", g, math_node(m, "MULTIPLY", math_node(m, "SUBTRACT", 1.0, mid), tread)
    )
    wire(m, mixc(m, g, (40, 40, 42), (14, 14, 15)), bsdf(m).inputs["Base Color"])
    bump(m, math_node(m, "MULTIPLY", g, -1.0), strength=0.8, distance=0.03)
    maprange(
        m, math_node(m, "ABSOLUTE", math_node(m, "SUBTRACT", r.outputs["Value"], 0.6)), 0.012, 0.004
    )
    prof = [
        (0.44, -0.2),
        (0.56, -0.24),
        (0.7, -0.25),
        (0.79, -0.22),
        (0.82, -0.16),
        (0.83, 0.0),
        (0.82, 0.16),
        (0.79, 0.22),
        (0.7, 0.25),
        (0.56, 0.24),
        (0.44, 0.2),
        (0.43, 0.0),
        (0.44, -0.2),
    ]
    t = lathe("tyre", prof, steps=96)
    smooth(t, subdiv=1)
    give(t, m)
    material("hub", (150, 150, 150), rough=0.4, spec=0.5, metal=0.8)
    t.rotation_euler = (math.pi / 2, 0, math.radians(14))
    t.location = (0, 0, 0.83)
    return [t]


# ---------------------------------------------------------------- plastics


def plastics():
    stage(azimuth=-28, elevation=26)
    blue = material("bucket", (28, 112, 206), rough=0.22, spec=0.5, coat=0.4)
    prof = [
        (0.0, 0.0),
        (0.36, 0.0),
        (0.38, 0.02),
        (0.47, 0.86),
        (0.5, 0.88),
        (0.51, 0.92),
        (0.49, 0.94),
    ]
    b = lathe("bucket", prof, steps=72, close=False)
    b.modifiers.new("thick", "SOLIDIFY").thickness = 0.025
    smooth(b, subdiv=1)
    give(b, blue)
    objs = [b]
    for z in (0.3, 0.6):
        r = 0.38 + (0.47 - 0.38) * z / 0.86 + 0.008
        objs.append(give(torus("rib", (0, 0, z), r, 0.012), blue))
    white = material("handle", (236, 236, 232), rough=0.3, spec=0.5)
    objs.append(
        tube(
            "handle",
            [
                (-0.5, 0, 0.8),
                (-0.5, -0.05, 1.05),
                (-0.25, -0.12, 1.3),
                (0.25, -0.12, 1.3),
                (0.5, -0.05, 1.05),
                (0.5, 0, 0.8),
            ],
            0.018,
            white,
        )
    )
    for side in (-1, 1):
        objs.append(give(sphere("lug", (side * 0.5, 0, 0.82), 0.04), blue))
    rnd = random.Random(3)
    colours = [(222, 46, 40), (250, 200, 40), (64, 170, 80), (240, 240, 236), (236, 112, 30)]
    mats = [
        material(f"pellet{k}", c, rough=0.25, spec=0.5, coat=0.4) for k, c in enumerate(colours)
    ]
    bm_by = [bmesh.new() for _ in mats]
    for k in range(260):
        a = rnd.uniform(0, math.tau)
        rr = 0.44 * math.sqrt(rnd.uniform(0, 1))
        z = 0.86 + 0.14 * (1 - (rr / 0.46) ** 2) + rnd.uniform(-0.02, 0.02)
        bmesh.ops.create_uvsphere(
            bm_by[k % len(mats)],
            u_segments=10,
            v_segments=6,
            radius=0.035,
            matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), z))
            @ Matrix.Diagonal((1, 1, 0.7, 1)),
        )
    for k in range(6):
        a = rnd.uniform(-2.4, -0.9)
        rr = rnd.uniform(0.52, 0.66)
        bmesh.ops.create_uvsphere(
            bm_by[k % len(mats)],
            u_segments=10,
            v_segments=6,
            radius=0.035,
            matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), 0.025))
            @ Matrix.Diagonal((1, 1, 0.7, 1)),
        )
    for k, (bm, mat) in enumerate(zip(bm_by, mats, strict=False)):
        o = mesh_object(f"pellets{k}", bm)
        objs.append(give(smooth(o), mat))
    return objs


MODELS = {
    "tools": tools,
    "machinery": machinery,
    "electronics": electronics,
    "appliances": appliances,
    "cars": cars,
    "guns": guns,
    "tanks": tanks,
    "planes": planes,
    "goods": goods,
    "rubber": rubber,
    "plastics": plastics,
}
