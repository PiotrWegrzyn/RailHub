"""What churches, venues and builders hand out or take: faith, entertainment and building
materials."""

import math
import random

import bmesh
from lib import (
    bevel,
    box,
    bsdf,
    cylinder,
    give,
    lin,
    material,
    mesh_object,
    smooth,
    sphere,
    stage,
    tube,
)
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
    "building materials": building_materials,
}
