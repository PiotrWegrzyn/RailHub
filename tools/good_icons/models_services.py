"""What churches, venues, works and builders hand out or take: faith, entertainment, work and
building materials."""

import itertools
import math
import random

import bmesh
import bpy
from lib import (
    bevel,
    box,
    bsdf,
    cylinder,
    give,
    lathe,
    lin,
    material,
    mesh_object,
    smooth,
    sphere,
    stage,
    tube,
)
from mathutils import Matrix
from models import pine
from models_minerals import extruded, sack_shape, shiny_world

# ---------------------------------------------------------------- faith


def faith():
    """A gilt altar cross on three steps of pale stone."""
    stage(azimuth=-30, elevation=18)
    stone = material("stone", (214, 206, 190), rough=0.8, spec=0.25)
    gold = material("gilt", (222, 176, 74), rough=0.22, spec=0.7, metal=1.0)
    objs = []
    z = 0.0
    for size, high in ((1.0, 0.14), (0.76, 0.13), (0.52, 0.12)):
        step = box("step", (size, size, high), (0, 0, z + high / 2))
        bevel(step, 0.02, 2)
        objs.append(give(step, stone))
        z += high
    shaft = box("shaft", (0.14, 0.14, 1.2), (0, 0, z + 0.6))
    left = box("left arm", (0.26, 0.14, 0.14), (-0.2, 0, z + 0.86))
    right = box("right arm", (0.26, 0.14, 0.14), (0.2, 0, z + 0.86))
    for piece in (shaft, left, right):
        bevel(piece, 0.02, 2)
        objs.append(give(piece, gold))
    for x, y, zz in ((0.0, 0.0, z + 1.24), (-0.36, 0.0, z + 0.86), (0.36, 0.0, z + 0.86)):
        knob = smooth(cylinder("knob", 0.06, 0.06, (x, y, zz), (0, math.pi / 2, 0)), subdiv=1)
        objs.append(give(knob, gold))
    return objs


# ---------------------------------------------------------------- entertainment


def _glowing(name, colour, strength=2.0):
    m = material(name, colour, rough=0.4, spec=0.4)
    bsdf(m).inputs["Emission Color"].default_value = (*lin(colour), 1)
    bsdf(m).inputs["Emission Strength"].default_value = strength
    return m


def _almond(cx, cz, half_w, half_h, tilt, steps=18):
    """The outline of an eye hole: a pointed oval round (cx, cz), turned by `tilt`."""
    points = []
    for k in range(steps):
        t = math.tau * k / steps
        x, z = half_w * math.cos(t), half_h * math.sin(t) * abs(math.sin(t)) ** 0.3
        points.append(
            (
                cx + x * math.cos(tilt) - z * math.sin(tilt),
                cz + x * math.sin(tilt) + z * math.cos(tilt),
            )
        )
    return points


def _mouth(cz, half_w, sad, steps=12):
    """The outline of a mouth hole: a crescent bending up at its ends for a smile, down for
    a frown."""
    bend = -1 if sad else 1
    upper = [
        (x, cz + bend * 0.05 * (x / half_w) ** 2)
        for x in (half_w * (2 * k / steps - 1) for k in range(steps + 1))
    ]
    lower = [
        (x, cz - bend * 0.11 * (1 - (x / half_w) ** 2) + bend * 0.05 * (x / half_w) ** 2)
        for x in (half_w * (1 - 2 * k / steps) for k in range(1, steps))
    ]
    return upper + lower


def _mask(name, metal, sad):
    """A theatre mask: a thin shell of a face with eye and mouth holes cut through it."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=36, radius=1.0)
    bmesh.ops.scale(bm, vec=(0.42, 0.22, 0.56), verts=bm.verts)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.x *= 1 - 0.34 * (-v.co.z / 0.56)
        elif v.co.z > 0.3:
            v.co.z = 0.3 + (v.co.z - 0.3) * 0.45
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, 0),
        plane_no=(0, 1, 0),
        clear_outer=True,
    )
    face = smooth(mesh_object(name, bm))
    face.modifiers.new("shell", "SOLIDIFY").thickness = 0.035
    tilt = -0.3 if sad else 0.3
    holes = [
        _almond(-0.15, 0.1, 0.12, 0.075, tilt),
        _almond(0.15, 0.1, 0.12, 0.075, -tilt),
        _mouth(-0.2 if sad else -0.16, 0.22, sad),
    ]
    for k, outline in enumerate(holes):
        cutter = extruded(f"{name} hole {k}", outline, 1.0)
        cut = face.modifiers.new(f"hole {k}", "BOOLEAN")
        cut.operation = "DIFFERENCE"
        cut.object = cutter
        cutter.parent = face
        cutter.hide_render = True
        cutter.hide_viewport = True
    return give(face, metal)


def _ribbon(name, start, out, colour):
    """A ribbon tied at `start`, curling up and out to the side `out` (-1 left, 1 right)."""
    points = []
    for k in range(32):
        t = k / 31
        angle = 2.2 * math.tau * t
        points.append(
            (
                start[0] + out * (0.45 * t + 0.1 * math.sin(angle)),
                start[1],
                start[2] + 0.55 * t + 0.09 * math.cos(angle) - 0.09,
            )
        )
    return tube(name, points, 0.02, material(name, colour, rough=0.35, spec=0.5, sheen=0.4))


def entertainment():
    """A gilt comedy mask before a silver tragedy mask, both on ribbons, and fireworks bursting
    over them."""
    stage(azimuth=-22, elevation=12)
    shiny_world()
    gold = material("gold", (226, 182, 70), rough=0.25, spec=0.7, metal=1.0)
    silver = material("silver", (198, 200, 204), rough=0.25, spec=0.7, metal=1.0)
    sad = _mask("tragedy", silver, sad=True)
    sad.location, sad.rotation_euler = (0.34, 0.25, 0.72), (0.15, 0.2, 0.32)
    happy = _mask("comedy", gold, sad=False)
    happy.location, happy.rotation_euler = (-0.22, -0.1, 0.62), (0.1, -0.15, -0.2)
    objs = [sad, happy]
    objs.append(_ribbon("red ribbon", (-0.55, -0.1, 0.92), -1, (200, 30, 40)))
    objs.append(_ribbon("black ribbon", (0.72, 0.25, 1.02), 1, (40, 36, 36)))
    rnd = random.Random(7)
    for (cx, cy, cz), colour in (
        ((0.62, 0.9, 1.5), (255, 92, 80)),
        ((-0.5, 1.0, 1.55), (255, 206, 90)),
        ((0.08, 1.3, 1.78), (120, 186, 255)),
    ):
        glow = _glowing(f"spark {colour}", colour)
        for k in range(12):
            angle = math.tau * k / 12 + rnd.uniform(-0.1, 0.1)
            near, far = 0.06, rnd.uniform(0.2, 0.26)
            a = (cx + near * math.cos(angle), cy, cz + near * math.sin(angle))
            b = (cx + far * math.cos(angle), cy, cz + far * math.sin(angle))
            objs.append(tube(f"ray {colour} {k}", [a, b], 0.016, glow, taper=(0.4, 1.0)))
            objs.append(give(sphere(f"star {colour} {k}", b, 0.035), glow))
    return objs


# ---------------------------------------------------------------- work


def _hard_hat():
    """A yellow hard hat at the origin, its peak towards the front, with three ridges over it."""
    shell = material("shell", (246, 186, 28), rough=0.32, spec=0.5, coat=0.35)
    long, high = 1.16, 0.68
    turn = [math.pi / 2 * k / 20 for k in range(21)]
    crown = [(0.5, 0.0)] + [(0.5 * math.cos(t) ** 0.85, 0.06 + high * math.sin(t)) for t in turn]
    crown[-1] = (0.0, crown[-1][1])
    rim = [(0.4, 0.0), (0.59, -0.035), (0.61, -0.01), (0.59, 0.02), (0.5, 0.06), (0.4, 0.06)]
    brim = lathe("brim", rim, steps=72, scale=(1, long, 1))
    for v in brim.data.vertices:
        ahead = max(-v.co.y, 0.0) / 0.61
        out = ahead**2 * (v.co.xy.length - 0.4) / 0.21
        v.co.y -= 0.2 * out
        v.co.z -= 0.05 * out
    objs = [
        give(smooth(lathe("crown", crown, steps=72, scale=(1, long, 1))), shell),
        give(smooth(brim), shell),
    ]
    for x, size in ((0.0, 0.062), (-0.19, 0.04), (0.19, 0.04)):
        points = []
        lift = math.sqrt(1 - (x / 0.5) ** 2)
        for k in range(25):
            t = math.pi * (0.1 + 0.8 * k / 24)
            points.append((x, -0.5 * long * lift * math.cos(t), 0.06 + high * lift * math.sin(t)))
        objs.append(tube(f"ridge {x}", points, size, shell))
    for obj in objs:
        obj.location.z += 0.09
    return objs


def _grip(name, profile, long, mat):
    """A turned grip standing at the origin, from its radii along a length of one."""
    body = [(0.0, 0.0)] + [(radius, at * long) for at, radius in profile] + [(0.0, long)]
    return give(smooth(lathe(name, body, steps=40)), mat)


def _sickle(wood, steel):
    """A sickle standing on its grip: a crescent of blade on a brass ring."""
    bm = bmesh.new()
    rows = []
    for k in range(73):
        t = k / 72
        back, edge = math.radians(136 - 224 * t), math.radians(123.5 - 201 * t)
        a = (0.586 * math.cos(back), 1.113 + 0.586 * math.sin(back))
        b = (-0.138 + 0.513 * math.cos(edge), 1.092 + 0.513 * math.sin(edge))
        mid = (0.62 * a[0] + 0.38 * b[0], 0.62 * a[1] + 0.38 * b[1])
        thick = 0.045 * min(1.0, 0.25 + 3 * t)
        outline = (
            (a[0], -thick, a[1]),
            (mid[0], -1.2 * thick, mid[1]),
            (b[0], 0.0, b[1]),
            (mid[0], thick, mid[1]),
            (a[0], thick, a[1]),
        )
        rows.append([bm.verts.new(v) for v in outline])
    for row, after in itertools.pairwise(rows):
        for n in range(5):
            bm.faces.new((row[n], row[(n + 1) % 5], after[(n + 1) % 5], after[n]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    blade = give(mesh_object("blade", bm), steel)
    turned = [(0.0, 0.085), (0.08, 0.115), (0.2, 0.095), (0.5, 0.11), (0.8, 0.085), (0.96, 0.085)]
    grip = _grip("sickle grip", turned, 0.6, wood)
    brass = material("ring", (206, 160, 70), rough=0.3, metal=1.0)
    ring = give(smooth(cylinder("ring", 0.095, 0.07, (0, 0, 0.563))), brass)
    return [blade, grip, ring]


def _hammer(wood, steel):
    """A sledge hammer standing on its grip."""
    turned = [(0.02, 0.075), (0.12, 0.092), (0.4, 0.088), (0.7, 0.068), (1.0, 0.062)]
    dark = material("dark steel", (112, 118, 128), rough=0.4, spec=0.5, metal=0.7)
    head = bevel(box("head", (0.64, 0.25, 0.25), (0, 0, 1.077)), 0.035, 3)
    objs = [_grip("hammer grip", turned, 1.077, wood), give(head, dark)]
    for x in (-0.3, 0.3):
        face = bevel(box("face", (0.1, 0.29, 0.29), (x, 0, 1.077)), 0.03, 3)
        objs.append(give(face, steel))
    return objs


def _laid(objs, at, turn, size):
    """Things standing at the origin laid on their backs at a place, turned and grown."""
    bpy.context.view_layer.update()
    move = (
        Matrix.Translation(at)
        @ Matrix.Rotation(turn, 4, "Z")
        @ Matrix.Rotation(-math.pi / 2, 4, "X")
        @ Matrix.Scale(size, 4)
    )
    for obj in objs:
        obj.matrix_world = move @ obj.matrix_world
    return objs


def work():
    """A yellow hard hat with a hammer and a sickle lying before it, their grips meeting under its
    middle."""
    stage(azimuth=0, elevation=44)
    shiny_world()
    wood = material("wood", (168, 104, 52), rough=0.5, spec=0.35, coat=0.25)
    steel = material("steel", (222, 228, 236), rough=0.36, spec=0.6, metal=0.75)
    hat = _hard_hat()
    for obj in hat:
        obj.scale = tuple(1.2 * v for v in obj.scale)
        obj.location = (0.54, 0.76, 1.2 * obj.location.z)
    sickle = _laid(_sickle(wood, steel), (0.34, -1.3, 0.13), -0.58, 0.95)
    hammer = _laid(_hammer(wood, steel), (0.5, -1.05, 0.2), 1.0, 1.1)
    return [*hat, *sickle, *hammer]


# ---------------------------------------------------------------- building materials


def building_materials():
    """A builder's pallet with a stack of red bricks and a sack of cement, and limestone blocks
    before it."""
    stage(azimuth=-32, elevation=26)
    brick = material("brick", (170, 70, 48), rough=0.88, spec=0.25)
    paper = material("sack", (196, 174, 138), rough=0.82, spec=0.25, sheen=0.2)
    objs = []
    for k, y in enumerate((-0.45, 0.0, 0.45)):
        board = box("board", (1.6, 0.34, 0.06), (0, y, 0.15))
        bevel(board, 0.01, 1)
        objs.append(give(board, pine(f"pallet{k}", (k * 0.3, 0.2, -0.4))))
    for k, y in enumerate((-0.4, 0.4)):
        bearer = box("bearer", (1.6, 0.12, 0.12), (0, y, 0.06))
        objs.append(give(bearer, pine(f"bearer{k}", (0.5 + k, 0.1, 0.2))))
    rnd = random.Random(5)
    L, W, H, gap = 0.42, 0.2, 0.13, 0.012
    for level in range(3):
        z = 0.18 + level * (H + gap) + H / 2
        for i in range(2):
            for j in range(3):
                x = -0.42 + (i - 0.5) * (L + gap)
                y = (j - 1) * (W + gap)
                b = box("brick", (L, W, H), (x, y + rnd.uniform(-0.01, 0.01), z))
                bevel(b, 0.012, 2)
                objs.append(give(b, brick))
    sack = sack_shape("cement", 0.9, 0.58, 0.3, seed=4)
    sack.location = (0.4, 0.0, 0.33)
    sack.rotation_euler = (0, 0, 1.5)
    objs.append(give(sack, paper))
    stone = material("limestone", (222, 212, 190), rough=0.92, spec=0.2)
    for x, z in ((-0.62, 0.11), (-0.08, 0.11), (0.46, 0.11), (-0.35, 0.335)):
        block = box("block", (0.5, 0.26, 0.21), (x, -0.82 + rnd.uniform(-0.02, 0.02), z))
        block.rotation_euler = (0, 0, rnd.uniform(-0.06, 0.06))
        bevel(block, 0.02, 2)
        objs.append(give(block, stone))
    return objs


MODELS = {
    "faith": faith,
    "entertainment": entertainment,
    "work": work,
    "building materials": building_materials,
}
