"""What churches, venues and builders hand out or take: faith, entertainment and building
materials."""

import math
import random

from lib import bevel, box, cylinder, give, material, smooth, stage, tube
from models import pine
from models_minerals import sack_shape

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


def entertainment():
    """A soldier's drum of red lacquer with gilt hoops and a zigzag of cord, two sticks crossed on
    its head."""
    stage(azimuth=-26, elevation=26)
    red = material("lacquer", (178, 34, 44), rough=0.25, spec=0.6, coat=0.6)
    gold = material("hoop", (214, 170, 72), rough=0.28, spec=0.6, metal=1.0)
    skin = material("skin", (242, 234, 214), rough=0.7, spec=0.25)
    cord = material("cord", (236, 226, 196), rough=0.8, spec=0.2)
    wood = material("sticks", (156, 104, 58), rough=0.5, spec=0.4)
    radius, high = 0.55, 0.52
    objs = [give(cylinder("shell", radius, high, (0, 0, high / 2 + 0.04), segments=64), red)]
    for z in (0.04, high + 0.04):
        hoop = cylinder("hoop", radius + 0.03, 0.08, (0, 0, z), segments=64)
        objs.append(give(smooth(hoop), gold))
    head = cylinder("head", radius - 0.01, 0.012, (0, 0, high + 0.085), segments=64)
    objs.append(give(head, skin))
    points = []
    for k in range(25):
        angle = math.tau * k / 24
        z = high if k % 2 == 0 else 0.1
        points.append((math.cos(angle) * (radius + 0.015), math.sin(angle) * (radius + 0.015), z))
    objs.append(tube("cord", points, 0.012, cord))
    rnd = random.Random(3)
    for angle in (0.5, -0.35):
        dx, dy = math.cos(angle) * 0.55, math.sin(angle) * 0.55
        z = high + 0.13 + rnd.uniform(0, 0.02)
        stick = tube("stick", [(-dx, -dy, z), (dx, dy, z + 0.03)], 0.028, wood, taper=(1.0, 0.7))
        tip = smooth(cylinder("tip", 0.04, 0.05, (dx, dy, z + 0.03), (0, math.pi / 2, angle)), 1)
        objs.extend([stick, give(tip, wood)])
    return objs


# ---------------------------------------------------------------- building materials


def building_materials():
    """A builder's pallet: a stack of red bricks, a sack of cement and a few planks."""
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
    for k in range(3):
        plank = box("plank", (1.9, 0.22, 0.07), (0.05, -0.78 + k * 0.03, 0.04 + k * 0.075))
        plank.rotation_euler = (0, 0, 0.08 - k * 0.05)
        bevel(plank, 0.01, 1)
        objs.append(give(plank, pine(f"plank{k}", (k * 0.41, 0.3, 0.1))))
    return objs


MODELS = {
    "faith": faith,
    "entertainment": entertainment,
    "building materials": building_materials,
}
