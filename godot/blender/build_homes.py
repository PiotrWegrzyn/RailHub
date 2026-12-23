"""Builds the trial's three homes in true metres: a village house of 1850, a Krakow tenement of
about 1890 and a slender Art Deco skyscraper of the 1920s.

Run: blender -b --factory-startup --python godot/blender/build_homes.py -- OUT_DIR

Same conventions as build_models.py: the front faces -y, z is up, the origin is the middle of the
footprint on the ground.
"""

import math
import random
import sys
from contextlib import contextmanager
from functools import partial
from itertools import pairwise
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import OUT, clear, export, material, srgb
from building_kit import (
    CRETONNE,
    GERANIUM,
    LACE,
    LINEN,
    MARIGOLD,
    OAK,
    PETUNIA,
    RED_BRICK,
    STEP,
    WHITE,
    Building,
    Paint,
    plaster,
)
from building_kit import (
    STONE as FOOT_STONE,
)
from town_kit import GILT, SHOP_GLASS, Townhouse, arched, lattice, segmental, square
from train_kit import arc

QUICK = "--quick" in sys.argv
"""Leaves the faces nobody can see where they are, which takes most of the time: only to look at a model being drawn."""


def lamp(name, hex_colour, strength):
    mat = material(name, srgb(hex_colour), 0.4)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*srgb(hex_colour), 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


class Build:
    """Collects boxes, prisms and cylinders per material and turns them into one object each."""

    def __init__(self):
        self.parts: dict = {}
        self.tf = Matrix.Identity(4)

    @contextmanager
    def spun(self, degrees):
        before = self.tf
        self.tf = Matrix.Rotation(math.radians(degrees), 4, "Z") @ before
        try:
            yield
        finally:
            self.tf = before

    def _add(self, mat, verts, faces):
        vs, fs = self.parts.setdefault(mat, ([], []))
        base = len(vs)
        vs.extend(self.tf @ Vector(v) for v in verts)
        fs.extend(tuple(base + i for i in f) for f in faces)

    def box(self, size, at, mat, rot=(0, 0, 0)):
        sx, sy, sz = (s / 2 for s in size)
        local = [(x * sx, y * sy, z * sz) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        m = (
            Matrix.Translation(at)
            @ Matrix.Rotation(rot[2], 4, "Z")
            @ Matrix.Rotation(rot[1], 4, "Y")
        )
        m = m @ Matrix.Rotation(rot[0], 4, "X")
        verts = [m @ Vector(v) for v in local]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self._add(mat, verts, faces)

    def extrude(self, pts3_front, delta, mat):
        n = len(pts3_front)
        verts = list(pts3_front) + [tuple(Vector(p) + Vector(delta)) for p in pts3_front]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self._add(mat, verts, faces)

    def poly_z(self, pts, z0, z1, mat):
        self.extrude([(x, y, z0) for x, y in pts], (0, 0, z1 - z0), mat)

    def prof_x(self, pts_yz, x0, x1, mat):
        self.extrude([(x0, y, z) for y, z in pts_yz], (x1 - x0, 0, 0), mat)

    def prof_y(self, pts_xz, y0, y1, mat):
        self.extrude([(x, y0, z) for x, z in pts_xz], (0, y1 - y0, 0), mat)

    def cyl(self, radius, depth, at, mat, axis="z", n=16, radius2=None):
        radius2 = radius if radius2 is None else radius2
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        verts = [(c * radius, s * radius, -depth / 2) for c, s in ring]
        verts += [(c * radius2, s * radius2, depth / 2) for c, s in ring]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        turn = {
            "z": Matrix.Identity(3),
            "y": Matrix.Rotation(math.pi / 2, 3, "X"),
            "x": Matrix.Rotation(math.pi / 2, 3, "Y"),
        }
        verts = [turn[axis] @ Vector(v) + Vector(at) for v in verts]
        self._add(mat, verts, faces)

    def finish(self, name):
        objs = []
        for mat, (vs, fs) in self.parts.items():
            mesh = bpy.data.meshes.new(name)
            bm = bmesh.new()
            bv = [bm.verts.new(v) for v in vs]
            for f in fs:
                bm.faces.new([bv[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(mat)
            objs.append(obj)
        return objs


# Materials shared by the homes.
WHITEWASH = material("home_whitewash", srgb("E4DCC8"), 0.95)
DAMP = material("home_damp", srgb("B9B1A0"), 0.98)
STONE = material("home_stone", srgb("7C766B"), 0.95)
GREY_ROOF = material("home_roof_grey", srgb("6A6E72"), 0.9)
GREY_ROOF_DARK = material("home_roof_grey_dark", srgb("585C60"), 0.9)
BRICK = material("home_brick", srgb("8E4B36"), 0.95)
SOOT = material("home_soot", srgb("5A4238"), 0.95)
WOOD_GREEN = material("home_shutter", srgb("3C5A3E"), 0.7)
WOOD_BROWN = material("home_door", srgb("5A3A24"), 0.7)
WOOD_DARK = material("home_wood_dark", srgb("3A2718"), 0.75)
FRAME = material("home_frame", srgb("EFEAE0"), 0.7)
GLASS = material("home_glass", srgb("27343C"), 0.2)
IRON = material("home_iron", srgb("26262A"), 0.5, 0.5)
GLASS_LIT = lamp("home_glass_lit", "F2B45A", 1.1)


def roof_slopes(b, width, depth, eave, pitch, ov_x, ov_y, thick, mat, course_mat=None, course=0.4):
    """Two slopes over a ridge along x, with an overhang past the gables and the eaves."""
    p = math.radians(pitch)
    up = (depth / 2) / math.cos(p)
    down = ov_y / math.cos(p)
    length = width + 2 * ov_x
    for s in (-1, 1):
        eave_pt = Vector((0, s * depth / 2, eave))
        t = Vector((0, -s * math.cos(p), math.sin(p)))
        n = Vector((0, s * math.sin(p), math.cos(p)))
        centre = eave_pt + t * ((up - down) / 2) + n * thick / 2
        b.box((length, up + down, thick), centre, mat, rot=(-s * p, 0, 0))
        if course_mat:
            k = -down + course
            while k < up - 0.1:
                at = eave_pt + t * k + n * (thick + 0.012)
                b.box((length, 0.05, 0.025), at, course_mat, rot=(-s * p, 0, 0))
                k += course
    top = eave + depth / 2 * math.tan(p)
    b.box((length, 0.34, 0.14), (0, 0, top + 0.02), course_mat or mat, rot=(0, 0, 0))
    return top


def gabled_walls(b, width, depth, eave, pitch, mat):
    top = eave + depth / 2 * math.tan(math.radians(pitch))
    profile = [(-depth / 2, 0), (depth / 2, 0), (depth / 2, eave), (0, top), (-depth / 2, eave)]
    b.prof_x(profile, -width / 2, width / 2, mat)
    return top


def chimney(b, x, y, z0, z1, w, d, mat, cap_mat):
    b.box((w, d, z1 - z0), (x, y, (z0 + z1) / 2), mat)
    b.box((w + 0.16, d + 0.16, 0.14), (x, y, z1 + 0.04), cap_mat)
    b.box((w + 0.08, d + 0.08, 0.12), (x, y, z1 - 0.3), cap_mat)
    for dx in (-w / 4, w / 4):
        b.cyl(0.11, 0.35, (x + dx, y, z1 + 0.28), SOOT, n=8)


# ------------------------------------------------------------------------------------------------
# The village houses, after house_2, house_7 and house_14 of the game (art/homes.py), measured as they are

HALF = 4.0
"""From a house's middle to its walls: every house is 8 by 8 m."""
WALL = 5.33
RIDGE = 10.67
PITCH = 1.271
"""How many metres a roof climbs for each metre in."""
EAVE = 0.28
VERGE = 0.3
FLOOR = 0.45
LIFT = 0.024
"""How far the foot of a course of tiles stands off the roof."""
BEAM_AT = (FLOOR + 0.1, 2.95, WALL - 0.1)
"""How high the beams of a timber frame lie: the sill, the upper floor's and the plate."""

LIME = Paint((255, 225, 174), "matte")
SALMON = Paint((255, 166, 122), "matte")
CREAM = Paint((255, 246, 224), "matte")
SLATE = Paint((43, 46, 56), "matte")
GREEN_TILE = Paint((50, 94, 72), "matte")
GREEN_WOOD = Paint((44, 98, 60), "matte")
CAP_STONE = Paint((82, 74, 70), "matte")
BENCH_WOOD = Paint((168, 106, 52), "matte")
PLANK_DOOR = Paint((126, 58, 24), "matte")


def roof_at(x):
    """How high a house's roof stands over a point so far from its middle."""
    return RIDGE - PITCH * abs(x)


def gable_wall(top=RIDGE):
    """The outline of a gable end up to the roof, or up to a half hip that cuts it off."""
    low = roof_at(HALF) - 0.02
    if top >= RIDGE:
        return [(-HALF, FLOOR), (HALF, FLOOR), (HALF, low), (0.0, RIDGE - 0.02), (-HALF, low)]
    cut = (RIDGE - top) / PITCH
    return [(-HALF, FLOOR), (HALF, FLOOR), (HALF, low), (cut, top), (-cut, top), (-HALF, low)]


def frame_of(b, rng, axes, door=None):
    """The oak frame of a wall: a sill, a beam under the upper floor and a plate, posts at the corners and beside every
    window, a rail under each window and a brace in each bay at the corners. A door stands in it from the ground."""
    proud = 0.045
    storeys = ((BEAM_AT[0], BEAM_AT[1]), (BEAM_AT[1], BEAM_AT[2]))
    for z in BEAM_AT:
        ends = [-HALF - proud, HALF + proud]
        if door is not None and z == BEAM_AT[0]:
            ends = [ends[0], door - 0.53, door + 0.53, ends[1]]
        for low, high in zip(ends[::2], ends[1::2], strict=True):
            b.beam((low, z), (high, z), rng, 0.18, proud)
    corner = HALF + 0.036 - 0.1
    posts = sorted([-corner, corner] + [x + s for x in axes for s in (-0.62, 0.62)])
    for low, high in storeys:
        for x in posts:
            wide = 0.2 if abs(x) == corner else 0.17
            b.beam((x, low + 0.09), (x, high - 0.09), rng, wide, 0.036)
        for side in (-1, 1):
            a, c = sorted(
                (side * corner, side * max(abs(x) for x in posts if abs(x) != corner)), key=abs
            )
            foot, head = (a + side * -0.02, high - 0.12), (c - side * 0.02, low + 0.12)
            b.beam(head, foot, rng, 0.15, 0.028, pegs=False)
    for x in axes:
        if x != door:
            b.beam((x - 0.535, 0.92), (x + 0.535, 0.92), rng, 0.14, 0.03, pegs=False)
        b.beam((x - 0.535, 3.12), (x + 0.535, 3.12), rng, 0.13, 0.03, pegs=False)


def gable_frame(b, rng, window):
    """The timbers of a gable: a tie, a collar, a king post, a strut and a brace to each side and the rafters. A window in
    the middle, (z from, to), breaks the king post."""
    b.beam((-HALF + 0.05, WALL + 0.075), (HALF - 0.05, WALL + 0.075), rng, 0.17, 0.036)
    collar = WALL + (RIDGE - WALL) * 0.48
    reach = (RIDGE - collar) / PITCH - 0.1
    b.beam((-reach, collar), (reach, collar), rng, 0.16, 0.034)
    runs = [(WALL + 0.2, collar - 0.08), (collar + 0.08, RIDGE - 0.3)]
    if window:
        runs = [(WALL + 0.2, window[0] - 0.08), (window[1] + 0.02, collar - 0.08), runs[1]]
    for low, high in runs:
        if high - low > 0.15:
            b.beam((0.0, low), (0.0, high), rng, 0.17, 0.036, pegs=False)
    for side in (-1, 1):
        b.beam((side * 1.9, WALL + 0.2), (side * 1.9, roof_at(1.9) - 0.2), rng, 0.15, 0.036)
        b.beam((side * 0.06, 6.08), (side * 1.82, WALL + 0.24), rng, 0.13, 0.027, pegs=False)
        b.beam(
            (side * (HALF - 0.1), roof_at(HALF - 0.1) - 0.15),
            (side * 0.04, RIDGE - 0.2),
            rng,
            0.16,
            0.046,
            pegs=False,
        )


def eaves_and_verges(b, board, hipped=None):
    """What closes a house's roof along its edges: the tiles' ends, bargeboards and a gutter with its downpipes. `hipped` is
    how high a half hip cuts the gables off."""
    foot, over = HALF + EAVE, HALF + VERGE
    low = roof_at(foot)
    top = (0.0, RIDGE) if hipped is None else ((RIDGE - hipped) / PITCH, hipped)
    for way in (-1, 1):
        y = way * over
        for side in (-1, 1):
            a, c = Vector((side * foot, y, low)), Vector((side * top[0], y, top[1]))
            out = Vector((side * PITCH, 0, 1)).normalized()
            with b.even():
                b.face(
                    [a + out * LIFT, c + out * LIFT, c - out * 0.07, a - out * 0.07],
                    board.shaded(0.8),
                    (0, way, 0),
                )
            down = Vector((0, -way * 0.05, -0.075))
            b.board([a + down, c + down], 0.2, board, (0, way, 0))
        if hipped is not None:
            a, c = Vector((-top[0], y, hipped)), Vector((top[0], y, hipped))
            b.board([a, c], 0.16, board, (0, way, 0))
    for side in (-1, 1):
        x = side * (foot + 0.05)
        b.gutter((x, -over + 0.02, low - 0.05), (x, over - 0.02, low - 0.05), (side, 0, 0))
        y = -side * (HALF - 0.3)
        line = [(x, y, low - 0.1), (x, y, low - 0.2), (side * (HALF + 0.1), y, low - 0.5)]
        b.downpipe([*line, (side * (HALF + 0.1), y, 0.2), (side * (HALF + 0.22), y, 0.06)])


def slopes(b, paint, seed, course=0.26, width=0.3, hipped=None):
    """The two slopes of a house's roof and the tiles along its ridge, or with `hipped` its half hips too."""
    foot, over = HALF + EAVE, HALF + VERGE
    long = math.hypot(1.0, PITCH)
    top = foot * long
    cut = (RIDGE - hipped) / PITCH if hipped else 0.0
    ridge = over - 1.7 if hipped else over
    outline = [
        (-over, 0.0),
        (over, 0.0),
        (over, (foot - cut) * long),
        (ridge, top),
        (-ridge, top),
        (-over, (foot - cut) * long),
    ]
    for turn in (90, 270):
        side = 1 if turn == 90 else -1
        with b.on_slope((side * foot, 0.0, roof_at(foot)), turn, PITCH):
            b.tiles(
                outline if hipped else [*outline[:2], (over, top), (-over, top)],
                paint,
                seed + turn,
                course,
                width,
            )
    crest = paint.shaded(1.22)
    b.capping((0, -ridge, RIDGE + 0.01), (0, ridge, RIDGE + 0.01), crest, seed + 1)
    if not hipped:
        return
    pitch = (RIDGE - hipped) / 1.7
    for turn in (0, 180):
        way = -1 if turn == 0 else 1
        with b.on_slope((0.0, way * over, hipped), turn, pitch):
            peak = 1.7 * math.hypot(1.0, pitch)
            b.tiles([(-cut, 0.0), (cut, 0.0), (0.0, peak)], paint, seed + 5 + turn, course, width)
        for side in (-1, 1):
            tip, end = (0, way * ridge, RIDGE + 0.01), (side * cut, way * over, hipped + 0.01)
            b.capping(tip, end, crest, seed + 9 + turn + side)
        b.ball((0, way * ridge, RIDGE + 0.02), 0.155, crest.shaded(1.04), 10, 0.8)


def timbered_house(name="home_house"):
    """A half-timbered house with its gable to the street: limewash between dark oak, a slate roof, geraniums under the
    windows, a plank door under a slated hood, a bench by it and a kennel behind."""
    b = Building()
    rng = random.Random(214)
    pane = {"wall": LIME, "frame": CREAM, "deep": 0.03, "out": 0.12}
    for turn in (0, 90, 180, 270):
        gabled = turn in (0, 180)
        axes = (-2.5, 0.0, 2.5) if turn == 0 else (-1.7, 1.7)
        with b.on_wall(turn, HALF):
            holes = []
            for x in axes:
                if turn or x:
                    curtain = {
                        (0, -2.5): CRETONNE,
                        (0, 2.5): LACE,
                        (90, 1.7): LINEN,
                        (180, -1.7): CRETONNE,
                    }.get((turn, x))
                    holes.append(b.window(x, (1.0, 2.4), 1.07, curtain=curtain, **pane))
                    if turn != 180 or x < 0:
                        b.flower_box(x, 0.955, 1.0, GERANIUM, rng)
                span = (3.27, 4.55) if gabled else (3.27, 4.4)
                holes.append(
                    b.window(
                        x, span, 1.07, curtain=LACE if x < 0 else (LINEN if turn else None), **pane
                    )
                )
            if turn == 0:
                holes.append(b.plank_door(0.0, FLOOR, 0.92, 2.12, PLANK_DOOR, CREAM, rng, LIME))
                loft = None
                for x in (-0.7, 0.7):
                    holes.append(b.window(x, (6.2, 7.2), 0.68, curtain=LACE, rail=0.62, **pane))
            elif gabled:
                loft = (6.3, 7.25)
                holes.append(b.window(0.0, loft, 0.78, rail=0.62, **pane))
            outline = (
                gable_wall()
                if gabled
                else [(-HALF, FLOOR), (HALF, FLOOR), (HALF, WALL + 0.2), (-HALF, WALL + 0.2)]
            )
            b.panel(outline, LIME, holes, tint=plaster(turn / 90 + 3))
            frame_of(b, rng, axes, None if turn else 0.0)
            if gabled:
                gable_frame(b, rng, loft)
            b.plinth(2 * HALF, FLOOR, FOOT_STONE, turn + 5)
    slopes(b, SLATE, 40)
    eaves_and_verges(b, OAK.shaded(0.85))
    b.plaster_stack((-0.4, 0.4), (1.1, 1.74), (9.7, 11.25), LIME, CAP_STONE, 8)
    with b.on_wall(0, HALF):
        b.steps(0.0, 1.36, FLOOR, 0.8, rng)
        b.hood(0.0, 2.95, SLATE, OAK.shaded(1.15), 77)
        b.bench((1.55, 3.05), BENCH_WOOD, rng)
    with b.on_wall(180, HALF + 0.75, along=2.3):
        b.kennel(Paint((176, 114, 58), "matte"), Paint((40, 78, 52), "matte"), rng)
    b.drop_hidden()
    b.save(name)


def salmon_house(name="home_house_2"):
    """A plastered house in salmon under a half-hipped roof of green tiles, its gable to the street: green shutters, a long
    dormer on either slope, a panelled door under a hood of the same tiles, a brick chimney with two pots and the sweep's
    ladder up to it, flower pots and a bench by the door."""
    b = Building()
    rng = random.Random(707)
    cut = WALL + (RIDGE - WALL) * 0.6
    wall_top = cut + VERGE * (RIDGE - cut) / 1.7 - 0.02
    pane = {"wall": SALMON, "deep": 0.1}
    for turn in (0, 90, 180, 270):
        gabled = turn in (0, 180)
        axes = (-2.5, 0.0, 2.5) if turn == 0 else (-1.7, 1.7)
        with b.on_wall(turn, HALF):
            holes = []
            for x in axes:
                if turn or x:
                    curtain = {
                        (0, 2.5): CRETONNE,
                        (0, -2.5): LACE,
                        (90, -1.7): LACE,
                        (180, 1.7): CRETONNE,
                    }.get((turn, x))
                    holes.append(b.window(x, (1.0, 2.4), 1.0, curtain=curtain, **pane))
                    b.shutters(x, (1.0, 2.4), 1.0, GREEN_WOOD)
                span = (3.25, 4.55) if gabled else (3.25, 4.4)
                holes.append(b.window(x, span, 1.0, curtain=LACE if x else None, **pane))
            if turn == 0:
                holes.append(
                    b.panel_door(
                        0.0, FLOOR, 0.96, 2.14, Paint((104, 54, 28), "matte"), WHITE, SALMON
                    )
                )
            if gabled:
                holes.append(b.window(0.0, (6.3, 7.3), 0.76, curtain=LACE, rail=0.62, **pane))
            outline = (
                gable_wall(wall_top)
                if gabled
                else [(-HALF, FLOOR), (HALF, FLOOR), (HALF, WALL + 0.2), (-HALF, WALL + 0.2)]
            )
            b.panel(outline, SALMON, holes, tint=plaster(turn / 90 + 11))
            b.plinth(2 * HALF, FLOOR, FOOT_STONE, turn + 25)
    slopes(b, GREEN_TILE, 60, hipped=cut)
    eaves_and_verges(b, GREEN_TILE.shaded(0.8), hipped=cut)
    for turn in (90, 270):
        shed_dormer(b, turn, rng)
    b.brick_stack((-0.4, 0.4), (1.66, 2.3), (9.6, 11.35), 31)
    with b.on_slope((HALF + EAVE, 0.0, roof_at(HALF + EAVE)), 90, PITCH):
        b.ladder(1.98, (0.35, 6.2))
    with b.on_wall(0, HALF):
        b.steps(0.0, 1.36, FLOOR, 0.8, rng)
        b.hood(0.0, 2.95, GREEN_TILE, WHITE, 78)
        b.bench((1.75, 3.25), BENCH_WOOD, rng, back=True)
        for x, y, flower in (
            (-1.15, -0.34, GERANIUM),
            (-1.6, -0.42, PETUNIA),
            (-2.05, -0.3, MARIGOLD),
        ):
            b.flower_pot((x, y), flower, rng)
    b.drop_hidden()
    b.save(name)


def shed_dormer(b, turn, rng):
    """A long low dormer of two windows on a slope, under tiles that run back into it."""
    wide, front = 2.7, HALF - 0.55
    base = roof_at(front)
    top, lean, over = base + 1.3, 0.25, 0.16
    eave = top + 0.08
    reach = (eave - base + PITCH * over) / (PITCH - lean)
    with b.on_wall(turn, front):
        holes = [
            b.window(
                x,
                (base + 0.12, top - 0.14),
                0.86,
                SALMON,
                deep=0.06,
                out=0.1,
                curtain=LACE,
                rail=0.62,
            )
            for x in (-0.62, 0.62)
        ]
        half = wide / 2
        face = [(-half, base - 0.3), (half, base - 0.3), (half, top + 0.05), (-half, top + 0.05)]
        b.panel(face, SALMON, holes, tint=plaster(turn / 45 + 2, -9))
        for side in (-1, 1):
            back = over - reach
            cheek = [(side * half, 0.0, base - 0.3), (side * half, 0.0, eave - 0.02)]
            cheek += [(side * half, -back, eave + lean * reach - 0.05)]
            b.face(cheek, SALMON.shaded(0.97), (side, 0, 0))
        with b.on_slope((0.0, -over, eave), 0, lean):
            long = reach * math.hypot(1.0, lean)
            edge = half + over
            b.tiles(
                [(-edge, 0.0), (edge, 0.0), (edge, long), (-edge, long)],
                GREEN_TILE.shaded(1.05),
                90 + turn,
            )
        b.board(
            [(-edge, -over, eave - 0.005), (edge, -over, eave - 0.005)],
            0.13,
            GREEN_TILE.shaded(0.8),
            (0, -1, 0),
        )
        for side in (-1, 1):
            line = [
                (side * edge, -over, eave - 0.005),
                (side * edge, reach - over, eave + lean * reach - 0.005),
            ]
            b.board(line, 0.13, GREEN_TILE.shaded(0.8), (side, 0, 0))


# ------------------------------------------------------------------------------------------------
# The tenements, each on two plots along its street

LONG, DEEP = 8.5, 4.9
"""From a tenement's middle to its ends and to its front and back."""
GROUND, STOREY = 4.15, 3.3
"""Where the ground floor ends, and how high each floor over it is."""
FLOORS = tuple(GROUND + k * STOREY for k in range(4))
CORNICE = FLOORS[-1] + 3.18
"""How high the eaves are: 17.2 metres, over half as high again as a house's ridge."""
OVER = 0.32
"""How far a tenement's roof reaches out over its walls."""

GRANITE = Paint((112, 113, 115), "matte")
ROOF_BLUE = Paint((22, 20, 80), "matte")

# The first, after the Art Nouveau one of the game (look 5 of its tenements)
IVORY = Paint((250, 232, 196), "matte")
IVORY_STONE = Paint((228, 208, 172), "matte")
DRESSING = Paint((255, 252, 240), "matte")
MAJOLICA = (
    Paint((73, 56, 143), "matte"),
    Paint((104, 78, 184), "matte"),
    Paint((52, 26, 114), "matte"),
)
OCHRE = Paint((170, 134, 20), "matte")
SHOP_GREEN = Paint((14, 90, 70), "matte")
PLUM = Paint((102, 18, 70), "matte")
CANVAS = Paint((255, 250, 236), "matte")
GATE_WOOD = Paint((86, 52, 24), "matte")
NAMES = ("FLORIST", "CHOCOLATE", "GROCER", "BOOKS")
"""What the shops of the two tenements are called, from the left."""


def shop(b, x, words, goods, dress, rng, paint, stripes, wall, length=None):
    """A shop along an oblong of the ground floor: a door between two windows under striped awnings, and its name."""
    x0, x1 = x
    middle, foot, top = (x0 + x1) / 2, 0.3, 3.0
    door = 0.62
    windows = ((x0 + 0.16, middle - door - 0.12), (middle + door + 0.12, x1 - 0.16))
    holes = [(x0, x1, foot, top)]
    for u0, u1 in windows:
        b.shop_window((u0, u1), (foot, top), paint, goods, rng, dress=dress)
        b.awning((u0 - 0.1, u1 + 0.1), top + 0.02, 1.12, 0.52, stripes)
    for u in (x0 + 0.08, middle - door - 0.06, middle + door + 0.06, x1 - 0.08):
        wide = 0.08 if u in (x0 + 0.08, x1 - 0.08) else 0.06
        b.box((u - wide, u + wide), (-0.09, 0.1), (foot, top), paint)
    b.panel_door(middle, foot, 2 * door - 0.15, 2.16, paint.shaded(0.92), paint, wall, 0.1, True)
    light = [(middle - door, 2.6), (middle + door, 2.6), (middle + door, top), (middle - door, top)]
    b._sky(light, 0.09, SHOP_GLASS)
    b.box((middle - door, middle + door), (0.0, 0.1), (2.52, 2.62), paint)
    b.fascia((x0, x1), (top, top + 0.6), paint, words, length=length)
    b.steps(middle, 1.34, foot, 0.4, rng, 1, GRANITE)
    return holes


def hipped_roof(b, paint, seed, rise, ends, pattern=None, crest=None):
    """A tenement's hipped roof of tiles over its cornice, its ridge ending `ends` in from the end walls, capped along its
    ridge and hips. Gives back its pitch towards the street."""
    foot = CORNICE + 0.05
    half, deep, ridge = LONG + OVER, DEEP + OVER, LONG - ends
    tiled = {"bond": 0.0, "pattern": pattern, "course": 0.28, "width": 0.32} if pattern else {}
    front, side = rise / deep, rise / (half - ridge)
    for turn in (0, 180):
        up = math.hypot(deep, rise)
        with b.on_slope((0, -deep if turn == 0 else deep, foot), turn, front):
            b.tiles([(-half, 0), (half, 0), (ridge, up), (-ridge, up)], paint, seed + turn, **tiled)
    for turn in (90, 270):
        up = math.hypot(half - ridge, rise)
        with b.on_slope((half if turn == 90 else -half, 0, foot), turn, side):
            b.tiles([(-deep, 0), (deep, 0), (0, up)], paint, seed + turn, **tiled)
    crest = crest or paint.shaded(1.2)
    top = foot + rise + 0.01
    b.capping((-ridge, 0, top), (ridge, 0, top), crest, seed + 3, long=0.7)
    for x in (-1, 1):
        for y in (-1, 1):
            hip = (x * ridge, 0, top), (x * half, y * deep, foot + 0.02)
            b.capping(*hip, crest, seed + 5 + x + 2 * y, long=0.7)
    return front


def gutters(b, paint, pipes=()):
    """Gutters along a tenement's eaves on all its sides, and pipes down its walls: each the wall it runs down, turned as in
    `on_wall`, and how far along."""
    z, out = CORNICE + 0.02, OVER + 0.07
    for turn in (0, 90, 180, 270):
        long, deep = (LONG, DEEP) if turn in (0, 180) else (DEEP, LONG)
        with b.on_wall(turn, deep):
            b.gutter((-long - out, -out, z), (long + out, -out, z), (0, -1, 0), paint)
    for turn, x in pipes:
        with b.on_wall(turn, DEEP if turn in (0, 180) else LONG):
            line = [(x, -out, z - 0.05), (x, -out, z - 0.14), (x, -0.2, z - 0.75), (x, -0.2, 0.34)]
            b.downpipe([*line, (x, -0.34, 0.12)], r=0.055)


def art_nouveau_tenement(name="home_tenement"):
    """An Art Nouveau house after the game's own: ivory walls set with strips of violet majolica that end in gilt flowers, a
    frieze of sunflowers under the eaves, a gateway under a horseshoe arch between two green shops, bowed balconies of
    whiplash ironwork, a curved gable round a great window under gilt rays, and grey-blue tiles in a net of ochre."""
    b = Townhouse()
    rng = random.Random(1904)
    look = {"wall": IVORY, "surround": DRESSING}
    drapes = (LACE, None, LINEN, None, LACE, LINEN, None, LACE)
    curtains = iter(drapes * 12)
    outer, strips = (4.05, 6.75), (2.42, 5.4)
    rise = 5.6
    for turn in (0, 90, 180, 270):
        long, out = (LONG, DEEP) if turn in (0, 180) else (DEEP, LONG)
        tint = plaster(turn / 45 + 5, -9, 0.035)
        with b.on_wall(turn, out):
            holes, low = [], []
            window = partial(b.arched_window, tint=tint, n=6 if turn else 8, **look)
            if turn == 180:
                axes = [s * x for x in outer for s in (-1, 1)]
            else:
                axes = [s * x for x in outer for s in (-1, 1)] if turn == 0 else [-3.05, 0.0, 3.05]
            for x in axes:
                for z in FLOORS[:-1]:
                    holes.append(window(x, (z + 0.6, z + 2.7), 1.1, 0.3, curtain=next(curtains)))
                    if turn != 180:
                        b.apron(x, (z + 0.02, z + 0.46), 1.2, DRESSING, MAJOLICA, rng)
                holes.append(
                    window(
                        x, (FLOORS[-1] + 0.45, FLOORS[-1] + 2.0), 1.0, 0.5, curtain=next(curtains)
                    )
                )
                if turn:
                    low.append(
                        b.arched_window(
                            x,
                            (1.2, 3.2),
                            0.95,
                            0.47,
                            IVORY_STONE,
                            DRESSING,
                            curtain=next(curtains),
                            n=6,
                        )
                    )
            if turn == 0:
                for z in FLOORS[:-1]:
                    holes.append(
                        window(
                            0.0,
                            (z + 0.03, z + 2.75),
                            1.2,
                            0.34,
                            sill=0.0,
                            curtain=LACE,
                            architrave=0.13,
                        )
                    )
                    for x in (-1.2, 1.2):
                        holes.append(
                            window(
                                x,
                                (z + 0.75, z + 2.6),
                                0.62,
                                0.2,
                                upright=False,
                                fan=False,
                                architrave=0.13,
                                n=6,
                            )
                        )
                for x, wide in ((-1.2, 0.62), (0.0, 1.0), (1.2, 0.62)):
                    holes.append(
                        window(
                            x,
                            (FLOORS[-1] + 0.45, FLOORS[-1] + 1.5 + wide / 2),
                            wide,
                            wide / 2,
                            upright=x == 0,
                            fan=x == 0,
                            architrave=0.13,
                            n=8 if x == 0 else 6,
                        )
                    )
                low.append(
                    b.gateway(
                        0.0,
                        2.3,
                        1.15,
                        IVORY_STONE,
                        [(0.3, 0.05, MAJOLICA[0]), (0.1, 0.08, DRESSING)],
                        GATE_WOOD,
                        rng,
                    )
                )
                stripes = (PLUM, CANVAS)
                low += shop(
                    b,
                    (-8.08, -1.86),
                    NAMES[0],
                    FLOWERS,
                    "flowers",
                    rng,
                    SHOP_GREEN,
                    stripes,
                    IVORY_STONE,
                )
                low += shop(
                    b,
                    (1.86, 8.08),
                    NAMES[1],
                    SWEETS,
                    "boxes",
                    rng,
                    SHOP_GREEN,
                    stripes,
                    IVORY_STONE,
                )
            elif turn == 180:
                holes.append(stair_window(b, 0.0, (5.5, CORNICE - 1.63), 1.3, tint))
                for x in (-2.35, 2.35):
                    for k, z in enumerate(FLOORS[:-1]):
                        door = window(x, (z + 0.03, z + 2.7), 1.0, 0.3, sill=0.0, curtain=LINEN)
                        holes.append(door)
                        ledge = [(x - 0.85, 0.0), (x - 0.85, 0.8), (x + 0.85, 0.8), (x + 0.85, 0.0)]
                        flower = (GERANIUM, MARIGOLD)[(x > 0) == (k % 2 == 1)]
                        b.balcony(
                            ledge,
                            z,
                            DRESSING,
                            rng,
                            flower,
                            0.16,
                            brackets=(x - 0.6, x + 0.6),
                            scrolls=False,
                        )
                    span = (FLOORS[-1] + 0.45, FLOORS[-1] + 2.0)
                    holes.append(window(x, span, 1.0, 0.5, curtain=next(curtains)))
                low.append(
                    b.gateway(
                        0.0,
                        2.1,
                        1.0,
                        IVORY_STONE,
                        [(0.16, 0.05, DRESSING)],
                        GATE_WOOD,
                        rng,
                        shape=lambda x, z, r: arched(x, (0.0, z + r), 2 * r, r),
                    )
                )
            b.panel(
                [(-long, GROUND), (long, GROUND), (long, CORNICE), (-long, CORNICE)],
                IVORY,
                holes,
                2.6,
                tint=tint,
            )
            b.ashlar((-long, long), (0.28, GROUND), IVORY_STONE, turn + 1, low)
            gaps = [(-1.12, 1.12)] if turn == 0 else ([(-1.05, 1.05)] if turn == 180 else [])
            b.plinth(2 * long, 0.3, GRANITE, turn + 2, gaps=gaps)
            if turn != 180:
                for x in [s * x for x in strips for s in (-1, 1)] if turn == 0 else (-1.52, 1.52):
                    b.tile_strip(x, (4.5, CORNICE - 1.78), MAJOLICA, DRESSING, rng)
            b.flower_frieze(2 * long, (CORNICE - 0.93, CORNICE - 0.33), MAJOLICA)
            if turn == 0:
                bow = [
                    (-1.85 * math.cos(math.pi * k / 12), 0.95 * math.sin(math.pi * k / 12))
                    for k in range(13)
                ]
                for z in FLOORS[:-1]:
                    b.balcony(bow, z, DRESSING, rng, PETUNIA, brackets=(-1.42, 1.42))
    half = (LONG, DEEP)
    b.girdle(
        half,
        [(0.0, 4.02), (0.1, 4.04), (0.16, 4.12), (0.16, 4.21), (0.1, 4.26), (0.0, 4.28)],
        DRESSING,
    )
    for z in FLOORS[1:]:
        b.girdle(
            half, [(0.0, z - 0.05), (0.08, z - 0.03), (0.08, z + 0.04), (0.0, z + 0.06)], DRESSING
        )
    under = lambda line: [(out, CORNICE + z) for out, z in line]
    b.girdle(half, under([(0.02, -0.97), (0.02, -0.31)]), MAJOLICA[0])
    b.girdle(half, under([(0.0, -1.03), (0.07, -1.02), (0.07, -0.95), (0.02, -0.93)]), DRESSING)
    eaves = [(0.02, -0.33), (0.08, -0.31), (0.1, -0.24), (0.2, -0.18), (0.28, -0.14)]
    b.girdle(half, under([*eaves, (0.31, -0.06), (0.31, 0.06)]), DRESSING)
    pitch = hipped_roof(
        b, ROOF_BLUE, 50, rise, 2.9, lattice(OCHRE, width=0.32), MAJOLICA[2].towards(ROOF_BLUE, 0.4)
    )
    gutters(b, DRESSING.shaded(0.93), ((0, 8.28), (0, -8.28), (180, 8.28), (180, -8.28)))
    curved_gable(b, pitch)
    for x in (-4.5, 4.5):
        z = (CORNICE + 3.07, CORNICE + 6.57)
        b.plaster_stack((x - 0.62, x + 0.62), (0.75, 1.35), z, IVORY, MAJOLICA[2], 8)
    for side in (-1, 1):
        at = (side * (LONG - 2.9), 0.0)
        b.pipe([(*at, CORNICE + 5.67), (*at, CORNICE + 6.42)], 0.03, GILT, 5)
        b.ball((*at, CORNICE + 6.12), 0.15, GILT, 8)
    if not QUICK:
        b.drop_hidden()
    b.save(name)


def stair_window(b, x, z, wide, tint):
    """The tall window that lights a staircase from the yard, glazed in colours."""
    hole = b.arched_window(
        x, z, wide, wide / 2, IVORY, DRESSING, tint=tint, fan=False, curtain=None
    )
    x0, x1 = x - wide / 2 + 0.075, x + wide / 2 - 0.075
    low, high = z[0] + 0.075, z[1] - wide / 2
    rows = round((high - low) / 0.5)
    tones = (MAJOLICA[1], OCHRE.shaded(1.3), Paint((60, 140, 104), "glass"))
    for row in range(rows):
        c, d = low + (high - low) * row / rows, low + (high - low) * (row + 1) / rows
        for k, (a, e) in enumerate(((x0, x0 + 0.24), (x1 - 0.24, x1))):
            pane = [(a, 0.17, c), (e, 0.17, c), (e, 0.17, d), (a, 0.17, d)]
            b.face(pane, tones[(row + k) % 3].as_("glass"), (0, -1, 0))
        with b.fine():
            b._strip((x0, d), (x1, d), 0.03, DRESSING, 0.165)
    with b.fine():
        for u in (x0 + 0.24, x1 - 0.24):
            b._strip((u, low), (u, high), 0.03, DRESSING, 0.165)
    return hole


def curved_gable(b, pitch):
    """The gable over the middle of the Art Nouveau front, its great window, the rays over it, the sun on its top and the
    roof that runs back from it into the main one."""
    h = CORNICE
    side = [
        (2.9, h - 0.02),
        (2.9, h + 1.35),
        (3.2, h + 1.6),
        (3.15, h + 1.95),
        (2.85, h + 2.02),
        (2.55, h + 2.4),
        (2.25, h + 2.9),
        (2.1, h + 3.3),
    ]
    top = arc(0.0, h + 3.3, 2.1, 0, 90, 8)[1:]
    right = side + top
    line = [(-x, z) for x, z in right] + right[::-1][1:]
    middle, wide = h + 2.45, 1.9
    span = (h + 0.62, middle + wide / 2)
    with b.on_wall(0, DEEP):
        hole = arched(0.0, span, wide, wide / 2)
        b.gable(line, (0.0, 0.4), IVORY, DRESSING, MAJOLICA[0], hole)
        with b.even():
            ring = arched(0.0, (h + 0.36, span[1]), wide, wide / 2, 0.31)
            inner = arched(0.0, (h + 0.36, span[1]), wide, wide / 2, 0.15)
            b.band(
                [*ring[1:], ring[0]], 0.16, (-0.03, 0.0), MAJOLICA[1], inner=[*inner[1:], inner[0]]
            )
            b.face(
                [
                    (-1.26, -0.03, h + 0.36),
                    (1.26, -0.03, h + 0.36),
                    (1.26, -0.03, h + 0.6),
                    (-1.26, -0.03, h + 0.6),
                ],
                MAJOLICA[1],
                (0, -1, 0),
            )
        b.arched_window(0.0, span, wide, wide / 2, IVORY, DRESSING, curtain=LACE)
        for k in range(9):
            t = math.pi * (k + 0.5) / 9
            way = Vector((math.cos(t), math.sin(t)))
            foot = Vector((0.0, middle)) + way * 1.38
            tip = Vector((0.0, h + 3.3)) + way * 1.78
            over = Vector((-way.y, way.x))
            ray = [foot - over * 0.025, foot + over * 0.025, tip + over * 0.055, tip - over * 0.055]
            with b.even(), b.slight():
                b.face([(p.x, -0.02, p.y) for p in ray], GILT, (0, -1, 0))
        peak = h + 5.4
        b.pipe([(0.0, 0.2, peak), (0.0, 0.2, peak + 1.0)], 0.035, GILT, 5)
        b.ball((0.0, 0.2, peak + 0.5), 0.25, GILT, 10)
        with b.fine():
            for k in range(12):
                t = math.tau * (k + 0.5) / 12
                way = Vector((math.cos(t), 0.0, math.sin(t)))
                over = Vector((-way.z, 0.0, way.x)) * 0.05
                at = Vector((0.0, 0.2, peak + 0.5))
                b.face(
                    [at + way * 0.2 - over, at + way * 0.2 + over, at + way * 0.42],
                    GILT,
                    (0, -1, 0),
                )
    half, eave, ridge = 2.5, h + 1.42, h + 4.5
    lean = (ridge - eave) / half
    up = math.hypot(half, ridge - eave)
    foot = h + 0.05

    def back(z):
        return (z - foot) / pitch - OVER - 0.38

    for turn in (90, 270):
        way = 1 if turn == 90 else -1
        with b.on_slope((way * half, -DEEP + 0.38, eave), turn, lean):
            slope = [(0.0, 0.0), (way * back(eave), 0.0), (way * back(ridge), up), (0.0, up)]
            slope = slope if way > 0 else slope[::-1]
            b.tiles(slope, ROOF_BLUE, 61 + turn, bond=0.0, pattern=lattice(OCHRE))
        cheek = [
            (way * half, -DEEP + 0.38, h),
            (way * half, -DEEP + 0.38, eave),
            (way * half, -DEEP + 0.38 + back(eave), eave),
        ]
        b.face(cheek, IVORY, (way, 0, 0))
    b.capping(
        (0, -DEEP + 0.4, ridge + 0.01),
        (0, -DEEP + 0.38 + back(ridge), ridge + 0.01),
        MAJOLICA[2].towards(ROOF_BLUE, 0.4),
        71,
    )


FLOWERS = (
    PETUNIA,
    GERANIUM,
    MARIGOLD,
    Paint((250, 240, 226), "matte"),
    Paint((150, 90, 190), "matte"),
)
SWEETS = (
    Paint((226, 186, 84), "matte"),
    Paint((190, 96, 140), "matte"),
    Paint((240, 228, 204), "matte"),
    Paint((70, 128, 116), "matte"),
    Paint((96, 52, 34), "matte"),
)


# The second, after the Victorian one of the game (look 6 of its tenements)
BUFF = Paint((250, 206, 132), "matte")
BAY = Paint((255, 250, 232), "matte")
BOTTLE = Paint((8, 58, 38), "matte")
AWNING_GREEN = Paint((0, 84, 34), "matte")
RIDGE_TILE = Paint((116, 40, 14), "matte")
BLUE_SLATE = Paint((46, 59, 94), "matte")
PALE_BLUE_SLATE = Paint((82, 96, 124), "matte")
NAVY = Paint((16, 30, 92), "matte")
CAST_IRON = Paint((14, 44, 30), "matte")
LEAD = Paint((98, 104, 112), "matte")

RISE = 5.6
"""How high both tenements' ridges stand over their eaves."""
BAYS = (-4.75, 4.75)
"""Where the brick one's two bays stand along its front."""
WITHIN = LONG - 0.38
"""How far its slates reach along it, up to the gables at its ends."""


def slates_from(z):
    """How far out from the middle of the house the slates over its front are where they are so high."""
    return DEEP + OVER - (z - CORNICE - 0.05) * (DEEP + OVER) / RISE


def brick_tenement(name="home_tenement_2"):
    """A Victorian house of red brick after the game's own: two white bays rising past every floor to gables of their own,
    bands, quoins and arches of buff brick, a grocer's and a bookshop under long green awnings, slates between gables of
    brick, tall stacks crowded with pots, and galleries of white timber over the yard."""
    b = Townhouse()
    rng = random.Random(1887)
    curtains = iter((LACE, CRETONNE, None, LINEN, LACE, None, CRETONNE) * 20)
    look = {"head": segmental, "n": 4, "rail": 0.5, "architrave": 0.0, "fan": False}

    def sash(x, z, wide=1.0, key=None, rise=0.14, arch=True):
        if arch:
            b.gauged(x, z[1], wide, rise, BUFF, key=key)
        more = {"curtain": next(curtains), "upright": wide > 0.8, **look}
        return b.arched_window(x, z, wide, rise, RED_BRICK, STEP, **more)

    storeys = [(z + 0.72, z + 2.75) for z in FLOORS[:-1]]
    storeys.append((FLOORS[-1] + 0.68, FLOORS[-1] + 2.2))
    bands = [(4.02, 4.28), *((z - 0.11, z + 0.09) for z in FLOORS[1:])]
    top, apex = CORNICE + 0.4, CORNICE + RISE + 0.42
    for turn in (0, 180):
        with b.on_wall(turn, DEEP):
            if turn:
                holes = yard_wall(b, rng, sash)
            else:
                holes = [
                    sash(x, z, key=DRESSING) for z in storeys for x in (-7.32, -1.5, 1.5, 7.32)
                ]
                for x in BAYS:
                    canted_bay(b, x, curtains)
                holes += side_door_shop(b, -1, NAMES[2], FRUIT, "boxes", rng)
                holes += side_door_shop(b, 1, NAMES[3], BINDINGS, "books", rng)
                holes += street_door(b)
            wall = [(-LONG, 0.28), (LONG, 0.28), (LONG, CORNICE), (-LONG, CORNICE)]
            b.panel(wall, RED_BRICK, holes, 2.0)
            b.plinth(2 * LONG, 0.3, GRANITE, turn + 2, gaps=[(-0.5, 0.5)] if turn else [])
            eaves = [(0.0, -0.53), (0.07, -0.51), (0.07, -0.33), (0.16, -0.29), (0.2, -0.21)]
            eaves += [(0.31, -0.17), (0.31, 0.01), (0.0, 0.05)]
            b.cornice((-LONG, LONG), [(out, CORNICE + z) for out, z in eaves], DRESSING)
            with b.fine(), b.slight():
                for k in range(29):
                    x = -LONG + 0.3 + (2 * LONG - 0.6) * k / 28
                    z = (CORNICE - 0.47, CORNICE - 0.21)
                    b.box((x - 0.06, x + 0.06), (-0.26, -0.07), z, DRESSING.shaded(0.96))
    for turn in (90, 270):
        with b.on_wall(turn, LONG):
            holes = [sash(x, z) for z in ((1.3, 3.1), *storeys) for x in (-3.1, 3.1)]
            holes += [sash(x, (CORNICE + 1.12, CORNICE + 2.37), 0.7) for x in (-1.95, 1.95)]
            wall = [(-DEEP, 0.28), (DEEP, 0.28), (DEEP, top), (0.0, apex), (-DEEP, top)]
            b.panel(wall, RED_BRICK, holes, 2.0, rim=0.35)
            b.plinth(2 * DEEP, 0.3, GRANITE, turn + 2)
            z = (0.28, CORNICE + 8.27)
            b.tall_stack(2.2, (-0.3, 0.62), z, CORNICE + 0.07, RED_BRICK, BUFF, rng)
            breast = [(-1.1, 0.0), (-1.1, -0.3), (1.1, -0.3), (1.1, 0.0)]
            for low, high in (*bands, (CORNICE - 0.13, CORNICE + 0.07)):
                b.moulded(breast, [(0.0, low), (0.045, low), (0.045, high), (0.0, high)], BUFF)
    half = (LONG, DEEP)
    for low, high in bands:
        b.girdle(half, [(0.0, low), (0.045, low), (0.045, high), (0.0, high)], BUFF)
    b.quoins(half, (0.3, CORNICE), BUFF, 12)
    slated_roof(b, top, apex, rng)
    for x in BAYS:
        z = (CORNICE + 0.07, CORNICE + 0.37)
        gablet(b, x, DEEP + 0.74, 1.5, z, 1.45, RED_BRICK, 90 + round(x))
    gablet(b, 0.0, 4.25, 0.72, (CORNICE + 0.97, CORNICE + 2.42), 0.95, BAY, 97)
    if not QUICK:
        b.drop_hidden()
    b.save(name)


def slated_roof(b, top, apex, rng):
    """The brick tenement's slates in bands of two shades between its end gables, a crest along the ridge, gutters and pipes."""

    def banded(row, a):
        plain = row in (8, 10, 18, 20) or (row in (9, 19) and math.floor(a / 0.3) % 2)
        return PALE_BLUE_SLATE if plain else None

    deep, foot = DEEP + OVER, CORNICE + 0.05
    up = math.hypot(deep, RISE)
    for turn in (0, 180):
        with b.on_slope((0, -deep if turn == 0 else deep, foot), turn, RISE / deep):
            slope = [(-WITHIN, 0), (WITHIN, 0), (WITHIN, up), (-WITHIN, up)]
            b.tiles(slope, BLUE_SLATE, 80 + turn, pattern=banded)
        with b.on_wall(turn, DEEP):
            out, z = OVER + 0.07, CORNICE + 0.02
            b.gutter((-WITHIN, -out, z), (WITHIN, -out, z), (0, -1, 0), BAY)
            for x in (-2.75, 2.75) if turn == 0 else (-7.35, 7.35):
                line = [
                    (x, -out, z - 0.05),
                    (x, -out, z - 0.2),
                    (x, -0.12, z - 0.75),
                    (x, -0.12, 3.8),
                ]
                b.downpipe(line if turn == 0 else [*line[:3], (x, -0.12, 0.2)], CAST_IRON, 0.055)
    ridge = foot + RISE
    b.capping((-WITHIN, 0, ridge + 0.01), (WITHIN, 0, ridge + 0.01), RIDGE_TILE, 83, 0.15, 0.5)
    with b.fine():
        n = round(2 * WITHIN / 0.34)
        for k in range(n):
            x = -WITHIN + 2 * WITHIN * (k + 0.5) / n
            crest = [(x + u, 0.0, ridge + 0.13 + v) for u, v in CREST]
            b.face(crest, RIDGE_TILE.varied(rng, 0.1), (0, -1, 0))
    for side in (-1, 1):
        near, far = side * WITHIN, side * (LONG + 0.06)
        for y in (-1, 1):
            inner = [(near, y * deep, foot - 0.1), (near, 0.0, ridge - 0.1), (near, 0.0, apex)]
            b.face([*inner, (near, y * DEEP, top)], RED_BRICK, (-side, 0, 0))
            knee = [(-0.05, -0.33), (0.36, 0.09), (0.36, 0.39), (-0.05, 0.72)]
            knee = [(y * (DEEP + out), CORNICE + z) for out, z in knee]
            b.sheet("front", knee, (near - side * 0.05, far), BUFF)
        lean = (apex - top) / DEEP
        rake = [(-DEEP - 0.2, top - 0.2 * lean), (0.0, apex), (DEEP + 0.2, top - 0.2 * lean)]
        coping = [*rake, *((y, z + 0.14) for y, z in rake[::-1])]
        b.sheet("front", coping, (near - side * 0.05, far), BUFF)


CREST = (
    (-0.13, 0.0),
    (0.13, 0.0),
    (0.11, 0.07),
    (0.04, 0.1),
    (0.075, 0.2),
    (0.0, 0.31),
    (-0.075, 0.2),
    (-0.04, 0.1),
    (-0.11, 0.07),
)
"""One tile of the brick tenement's ridge crest."""


def gablet(b, x, front, half, z, lean, wall, seed):
    """A small gable standing `front` out from the middle of the brick tenement and rising from z[0], its slopes starting at
    z[1]: a round-headed window, carved white bargeboards under a finial, and slates that run back into the main roof."""
    foot, top = z
    over, start = 0.22, -front - 0.24
    eave, ridge = top - over * lean, top + half * lean
    reach = half + over
    with b.on_wall(0, front):
        wide = 0.62 if wall is RED_BRICK else 0.9
        sill = foot + (0.5 if wall is RED_BRICK else 0.3)
        crown = sill + (1.05 if wall is RED_BRICK else 1.3)
        dress = {"architrave": 0.12, "fan": False, "rail": 0.5, "ring": 0.055}
        dress["upright"] = wall is not RED_BRICK
        surround = BUFF if wall is RED_BRICK else BAY
        hole = b.arched_window(x, (sill, crown), wide, wide / 2, wall, surround, **dress)
        outline = [(x - half, foot), (x + half, foot), (x + half, top), (x, ridge), (x - half, top)]
        b.panel(outline, wall, [hole], 2.0, rim=0.2)
    for way in (-1, 1):
        edge = x + way * half
        cheek = [(edge, -front, foot), (edge, -min(front, slates_from(foot)), foot)]
        cheek += [(edge, -slates_from(top), top), (edge, -front, top)]
        b.face(cheek, wall, (way, 0, 0))
        up = math.hypot(reach, ridge - eave)
        with b.on_slope((x + way * reach, start, eave), 90 * way, lean):
            far = [(way * (-slates_from(v) - start), w) for v, w in ((eave, 0.0), (ridge, up))]
            slope = [(0.0, 0.0), *far, (0.0, up)]
            b.tiles(slope if way > 0 else slope[::-1], BLUE_SLATE, seed + way, 0.24, 0.26)
    b.capping(
        (x, start + 0.02, ridge + 0.01),
        (x, -slates_from(ridge), ridge + 0.01),
        RIDGE_TILE,
        seed,
        0.11,
        0.5,
    )
    verge = [(x - reach, start, eave), (x, start, ridge), (x + reach, start, eave)]
    b.board(verge, 0.25, BAY, (0, -1, 0))
    with b.on_wall(0, -start):
        with b.fine(), b.slight():
            for (u0, _, v0), (u1, _, v1) in pairwise(verge):
                n = max(3, round(math.hypot(u1 - u0, v1 - v0) / 0.2))
                for k in range(n):
                    u, v = u0 + (u1 - u0) * (k + 0.5) / n, v0 + (v1 - v0) * (k + 0.5) / n
                    b._stud((u, -0.002, v - 0.11), 0.045, BAY.shaded(0.42), 6)
                    b._stud((u, 0.004, v - 0.25), 0.075, BAY.shaded(0.97), 8)
        b.box((x - 0.05, x + 0.05), (-0.04, 0.06), (ridge - 0.3, ridge + 0.55), BAY)
        b.ball((x, 0.01, ridge + 0.62), 0.09, BAY, 8)


def canted_bay(b, x, curtains):
    """A white bay of three sides over a shop, standing on a moulded corbel and rising past every floor, a sash window in each
    side over a sunk panel and a moulding round it at every floor, under a square entablature on brackets."""
    half, cheek, out = 1.5, 0.58, 0.72
    plan = [(x - half, 0.0), (x - half + cheek, -out), (x + half - cheek, -out), (x + half, 0.0)]
    corbel = [(-0.6, 3.74), (-0.5, 3.86), (-0.32, 3.95), (-0.18, 3.98), (-0.1, 4.08), (0.07, 4.12)]
    b.moulded(plan, [*corbel, (0.07, 4.24), (0.0, 4.29)], BAY)
    for z in FLOORS:
        last = z == FLOORS[-1]
        high = 2.8 if last else STOREY - 0.14
        crown = z + (2.3 if last else STOREY - 0.5)
        for p, q in pairwise(plan):
            long = math.dist(p, q)
            with b.facet(p, q):
                dress = {"head": square, "rail": 0.5, "architrave": 0.0, "sill": 0.0, "fan": False}
                dress |= {"deep": 0.07, "curtain": next(curtains), "upright": long > 1.2}
                wide = long - 0.34
                hole = b.arched_window(0.0, (z + 0.88, crown), wide, 0.0, BAY, BAY, **dress)
                face = [
                    (-long / 2, z + 0.1),
                    (long / 2, z + 0.1),
                    (long / 2, z + high),
                    (-long / 2, z + high),
                ]
                b.panel(face, BAY, [hole], 2.0)
                a, c, d = long / 2 - 0.15, z + 0.24, z + 0.7
                b.face(
                    [(-a, -0.002, c), (a, -0.002, c), (a, -0.002, d), (-a, -0.002, d)],
                    BAY.shaded(0.8),
                    (0, -1, 0),
                )
                with b.fine():
                    a, c, d = a - 0.05, c + 0.05, d - 0.05
                    b.face(
                        [(-a, -0.02, c), (a, -0.02, c), (a, -0.02, d), (-a, -0.02, d)],
                        BAY,
                        (0, -1, 0),
                    )
        b.moulded(plan, [(0.0, z + 0.76), (0.07, z + 0.78), (0.07, z + 0.85), (0.0, z + 0.89)], BAY)
        if not last:
            over = z + STOREY
            ledge = [(0.0, over - 0.16), (0.09, over - 0.08), (0.11, over + 0.06)]
            b.moulded(plan, [*ledge, (0.0, over + 0.13)], BAY)
    box = [(x - half - 0.04, 0.0), (x - half - 0.04, -out - 0.02), (x + half + 0.04, -out - 0.02)]
    box.append((x + half + 0.04, 0.0))
    frieze = [(0.0, -0.4), (0.05, -0.38), (0.05, -0.28), (0.0, -0.25), (0.0, -0.13), (0.1, -0.05)]
    frieze += [(0.12, 0.07), (0.0, 0.09)]
    b.moulded(box, [(out, CORNICE + z) for out, z in frieze], BAY)
    for side in (-1, 1):
        u = x + side * (half - 0.08)
        bracket = [(-out - 0.02, -0.38), (-out - 0.02, -0.53), (-out + 0.2, -0.83)]
        bracket += [(-0.28, -1.03), (-0.18, -0.38)]
        b.sheet("front", [(y, CORNICE + z) for y, z in bracket], (u - 0.07, u + 0.07), BAY)


def side_door_shop(b, side, words, goods, dress, rng):
    """A shop on one side of the brick tenement's street door: a door beside a long window under one awning, its name and a
    stand of what it sells before it. Gives back the openings its wall is to leave."""

    def at(near, far):
        return tuple(sorted((side * near, side * far)))

    foot, top = 0.3, 3.0
    b.shop_window(at(3.06, 7.9), (foot, top), BOTTLE, goods, rng, bars=5, dress=dress)
    b.awning(at(2.96, 8.0), top + 0.02, 1.12, 0.52, (AWNING_GREEN, CANVAS))
    for u in (1.72, 3.0, 7.96):
        b.box(at(u - 0.08, u + 0.08), (-0.09, 0.1), (foot, top), BOTTLE)
    door = side * 2.36
    b.panel_door(door, foot, 0.98, 2.16, BOTTLE.shaded(1.3), BOTTLE, RED_BRICK, 0.1, True)
    light = at(1.8, 2.92)
    pane = [(light[0], 2.6), (light[1], 2.6), (light[1], top), (light[0], top)]
    b._sky(pane, 0.09, SHOP_GLASS)
    b.box(light, (0.0, 0.1), (2.52, 2.62), BOTTLE)
    b.fascia(at(1.64, 8.04), (top, top + 0.6), BOTTLE, words)
    b.steps(door, 1.24, foot, 0.4, rng, 1, GRANITE)
    b.stand(
        at(3.4, 7.2) if dress != "books" else at(4.2, 6.6), goods, rng, BOTTLE, dress == "books"
    )
    return [(*at(1.64, 8.04), foot, top)]


def street_door(b):
    """The door to the flats between the two shops, navy blue under a fanlight, in a white frame of pilasters with the
    house's name over it."""
    holes = [b.panel_door(0.0, 0.3, 1.0, 2.2, NAVY, BAY, RED_BRICK, 0.16)]
    light = {"architrave": 0.0, "sill": 0.0, "upright": False, "deep": 0.16, "ring": 0.05}
    holes.append(b.arched_window(0.0, (2.57, 3.15), 1.15, 0.57, BAY, BAY, **light))
    for u in (-0.84, 0.84):
        b.box((u - 0.13, u + 0.13), (-0.1, 0.0), (0.3, 3.26), BAY)
        b.box((u - 0.16, u + 0.16), (-0.14, 0.0), (0.3, 0.56), BAY.shaded(0.95))
        b.box((u - 0.17, u + 0.17), (-0.15, 0.0), (3.14, 3.28), BAY)
    b.box((-1.04, 1.04), (-0.13, 0.0), (3.28, 3.46), BAY)
    b.box((-1.14, 1.14), (-0.28, 0.0), (3.46, 3.55), BAY.shaded(1.02))
    b.box((-1.0, 1.0), (-0.05, 0.0), (3.6, 3.97), BUFF)
    with b.fine():
        b.lettering("OAK HOUSE", "right", -0.053, (0.0, 3.785), 0.2, BUFF.shaded(0.3), "roman", 1.5)
    b.steps(0.0, 2.1, 0.3, 0.44, random.Random(4), 1, GRANITE)
    return holes


def yard_wall(b, rng, sash):
    """The brick tenement's back: doors and windows behind galleries of white timber on every floor, with posts and braces,
    flower boxes and washing hung out, and a roof of lead over the top one. Gives back the openings its wall is to leave."""
    half, out = 6.95, 1.2
    holes = [sash(x, (1.15, 2.95)) for x in (-5.6, -2.9, 2.9, 5.6)]
    holes.append(b.panel_door(0.0, 0.0, 1.0, 2.3, BOTTLE, BAY, RED_BRICK, 0.12))
    posts = [-half + 0.07 + (2 * half - 0.14) * k / 4 for k in range(5)]
    eave, wall = CORNICE - 0.97, CORNICE - 0.59
    for z in FLOORS:
        crown = z + (2.15 if z == FLOORS[-1] else 2.65)
        holes += [sash(x, (z + 0.72, crown), arch=False) for x in (-5.6, -1.3, 1.3, 5.6)]
        holes += [
            b.panel_door(x, z, 0.95, 2.1, BOTTLE, BAY, RED_BRICK, 0.12, True) for x in (-3.5, 3.5)
        ]
        b.box((-half, half), (-out, 0.0), (z - 0.16, z), BAY.shaded(0.86))
        b.box((-half - 0.04, half + 0.04), (-out - 0.05, -out + 0.05), (z - 0.26, z + 0.03), BAY)
        sides = [
            ((-half, -out), (half, -out)),
            ((half, -out), (half, 0.0)),
            ((-half, 0.0), (-half, -out)),
        ]
        for p, q in sides:
            long = math.dist(p, q)
            with b.facet(p, q):
                b.box((-long / 2, long / 2), (-0.02, 0.03), (z + 0.1, z + 0.93), BAY)
                b.box(
                    (-long / 2 - 0.02, long / 2 + 0.02),
                    (-0.06, 0.07),
                    (z + 0.93, z + 1.0),
                    BAY.shaded(1.04),
                )
                with b.fine():
                    n = round(long / 0.16)
                    for k in range(n):
                        u = long * ((k + 0.5) / n - 0.5)
                        b._strip((u, z + 0.18), (u, z + 0.85), 0.045, BAY.shaded(0.36), -0.021)
    for x in posts:
        b.box((x - 0.07, x + 0.07), (-out - 0.03, -out + 0.11), (0.0, eave + 0.04), BAY)
        b.box((x - 0.13, x + 0.13), (-out - 0.09, -out + 0.17), (-0.2, 0.32), GRANITE)
        with b.fine(), b.moved(0.0, -out, 0.0):
            for head in (*(z - 0.26 for z in FLOORS), eave):
                for side in (-1, 1):
                    if abs(x + side * 0.5) > half:
                        continue
                    bow = [
                        (
                            x + side * (0.07 + 0.55 * (1 - math.cos(t))),
                            head - 0.55 * (1 - math.sin(t)),
                        )
                        for t in BEND
                    ]
                    brace = [
                        *bow,
                        (x + side * 0.62, head),
                        (x + side * 0.07, head),
                        (x + side * 0.07, head - 0.55),
                    ]
                    b.sheet("side", brace, (0.0, 0.05), BAY.shaded(0.97))
    edge, far = half + 0.15, -out - 0.18
    lid = [(-edge, far, eave), (edge, far, eave), (edge, 0.0, wall), (-edge, 0.0, wall)]
    b.face(lid, LEAD, (0, -0.3, 1))
    b.box((-edge, edge), (far, -out - 0.12), (eave - 0.12, eave), BAY)
    for side in (-1, 1):
        u = side * edge
        cheek = [(u, far, eave - 0.12), (u, 0.0, wall - 0.12), (u, 0.0, wall), (u, far, eave)]
        b.face(cheek, BAY, (side, 0, 0))
    with b.fine():
        for k in range(24):
            u = -half + 2 * half * k / 23
            seam = [(u - 0.02, far, eave + 0.012), (u + 0.02, far, eave + 0.012)]
            seam += [(u + 0.02, 0.0, wall + 0.012), (u - 0.02, 0.0, wall + 0.012)]
            b.face(seam, LEAD.shaded(1.25), (0, -0.3, 1))
    b.washing((posts[0] + 0.15, posts[1] - 0.15), -out - 0.06, FLOORS[1] + 2.0, WASHING, rng)
    b.washing((posts[3] + 0.15, posts[4] - 0.15), -out - 0.06, FLOORS[0] + 2.0, WASHING, rng)
    boxes = (
        (-1.7, 0, GERANIUM),
        (1.7, 1, MARIGOLD),
        (5.2, 2, GERANIUM),
        (-5.2, 2, PETUNIA),
        (5.2, 0, PETUNIA),
        (-1.7, 3, MARIGOLD),
        (4.6, 3, PETUNIA),
    )
    with b.moved(0.0, -out - 0.04, 0.0):
        for x, floor, flower in boxes:
            b.flower_box(x, FLOORS[floor] + 0.99, 1.5, flower, rng)
    return holes


BEND = [math.radians(a) for a in (0, 18, 36, 54, 72, 90)]
FRUIT = (
    Paint((214, 30, 22), "matte"),
    Paint((244, 134, 10), "matte"),
    Paint((110, 158, 34), "matte"),
    Paint((246, 200, 30), "matte"),
    Paint((92, 30, 92), "matte"),
    Paint((190, 214, 120), "matte"),
    Paint((150, 96, 48), "matte"),
)
BINDINGS = (
    Paint((132, 28, 26), "matte"),
    Paint((24, 60, 108), "matte"),
    Paint((26, 84, 54), "matte"),
    Paint((196, 146, 62), "matte"),
    Paint((92, 54, 32), "matte"),
    Paint((226, 212, 180), "matte"),
)
WASHING = (
    Paint((255, 252, 244), "matte"),
    Paint((255, 252, 244), "matte"),
    Paint((120, 160, 214), "matte"),
    Paint((214, 74, 66), "matte"),
    Paint((240, 212, 140), "matte"),
)


# ------------------------------------------------------------------------------------------------
# The Art Deco skyscraper

BLACK_BRICK = material("deco_brick", srgb("4A3F3A"), 0.9)
BRICK_PIER = material("deco_pier", srgb("655850"), 0.9)
DECO_GRANITE = material("deco_granite", srgb("2E2A29"), 0.45)
DECO_GILT = material("deco_gilt", srgb("D9A93C"), 0.35, 0.75)
GILT_DEEP = material("deco_gilt_deep", srgb("A87A28"), 0.4, 0.7)
GILT_GLOW = lamp("deco_gilt_glow", "FFB65A", 2.4)
DECK = material("deco_deck", srgb("6C6862"), 0.95)
GLASS_DARK = material("deco_glass", srgb("2D3840"), 0.2)
GLASS_WARM = lamp("deco_glass_lit", "F2B45A", 1.1)

# (half width, bottom, top, cut corner, floors)
TIERS = [
    (11.2, 14.0, 52.0, 1.6, 10),
    (9.0, 52.0, 84.0, 1.4, 8),
    (6.8, 84.0, 108.0, 1.2, 6),
]


def octagon(h, c):
    return [
        (-h + c, -h),
        (h - c, -h),
        (h, -h + c),
        (h, h - c),
        (h - c, h),
        (-h + c, h),
        (-h, h - c),
        (-h, -h + c),
    ]


def gilt_cap(b, x, y, z, size, high):
    for wide, lo, hi, mat in (
        (1.0, 0.0, 0.5, DECO_GILT),
        (0.72, 0.5, 0.82, GILT_DEEP),
        (0.42, 0.82, 1.0, DECO_GILT),
    ):
        b.box((size * wide, size * wide, (hi - lo) * high), (x, y, z + (lo + hi) / 2 * high), mat)


def deco_tier(b, rng, h, z0, z1, cut, floors, last):
    b.poly_z(octagon(h, cut), z0, z1, BLACK_BRICK)
    b.poly_z(octagon(h - 0.1, cut), z1, z1 + 0.14, DECK)
    storey = (z1 - z0) / floors
    span = 2 * (h - cut)
    bays = max(3, round(span / 3.1))
    pitch = span / bays
    for k in range(4):
        with b.spun(k * 90):
            f = -h
            for i in range(bays):
                u = -span / 2 + (i + 0.5) * pitch
                for fl in range(floors):
                    zb = z0 + fl * storey
                    lit = rng.random() < 0.32
                    b.box(
                        (pitch - 1.3, 0.14, storey - 1.6),
                        (u, f - 0.02, zb + 0.9 + (storey - 1.6) / 2),
                        GLASS_WARM if lit else GLASS_DARK,
                    )
                    b.box((pitch - 1.0, 0.06, 0.12), (u, f - 0.05, zb + 0.82), BRICK_PIER)
            for i in range(bays + 1):
                u = -span / 2 + i * pitch
                width = 0.9 if 0 < i < bays else 0.5
                b.box(
                    (width, 0.7, z1 - z0 + 0.5),
                    (
                        u - (0.25 if i == bays else -0.25 if i == 0 else 0),
                        f - 0.15,
                        (z0 + z1) / 2 + 0.25,
                    ),
                    BRICK_PIER,
                )
                if not last:
                    gilt_cap(b, u, f - 0.15, z1 + 0.5, 0.95, 1.2)
            b.box((span + 1.8, 0.9, 0.5), (0, f - 0.2, z1 - 0.1), DECO_GILT)
            b.box((span + 1.6, 0.5, 0.25), (0, f - 0.1, z1 - 1.1), GILT_DEEP)
        with b.spun(k * 90 + 45):
            dist = (2 * h - cut) / math.sqrt(2)
            length = cut * math.sqrt(2)
            b.box((length + 0.4, 0.5, 0.5), (0, -dist - 0.1, z1 - 0.1), DECO_GILT)
            b.box((0.7, 0.5, z1 - z0 + 0.3), (0, -dist - 0.1, (z0 + z1) / 2 + 0.15), BRICK_PIER)


def skyscraper():
    """A slender Art Deco tower of black brick and gilt, 25 by 25 m at its foot and about 140 m high:
    a granite foot with arched lit doorways, three setbacks of piers between narrow windows with a
    gilt parapet on each, an arched top and a gilt crown with four turrets and a spire."""
    rng = random.Random(1924)
    b = Build()
    foot_h, foot = 12.5, 14.0
    b.poly_z(octagon(foot_h, 1.0), 0, foot, DECO_GRANITE)
    for k in range(4):
        with b.spun(k * 90):
            f = -foot_h
            span = 2 * foot_h - 2.0
            for i in range(3):
                u = (i - 1) * 7.0
                b.box((4.6, 0.3, 9.2), (u, f - 0.1, 4.6), GILT_DEEP)
                b.cyl(2.3, 0.3, (u, f - 0.1, 9.2), GILT_DEEP, axis="y", n=24)
                b.box((4.0, 0.3, 8.9), (u, f - 0.25, 4.45), GLASS_WARM)
                b.cyl(2.0, 0.3, (u, f - 0.25, 8.9), GLASS_WARM, axis="y", n=24)
                for m in (-1.0, 0.0, 1.0):
                    b.box((0.1, 0.34, 9.0), (u + m, f - 0.3, 4.5), DECO_GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 3.5), DECO_GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 6.3), DECO_GILT)
                b.box((5.2, 0.5, 0.8), (u, f - 0.15, 0.4), DECO_GRANITE)
            for u in (-10.5, -3.5, 3.5, 10.5):
                b.box((0.9, 0.6, foot - 0.6), (u, f - 0.15, (foot - 0.6) / 2), BRICK_PIER)
            for i in range(-3, 4):
                for z in (10.2, 11.7):
                    lit = rng.random() < 0.4
                    b.box(
                        (1.6, 0.12, 1.0),
                        (i * 3.0, f - 0.03, z + 0.5),
                        GLASS_WARM if lit else GLASS_DARK,
                    ) if abs(i * 3.0) < span / 2 - 1 else None
            b.box((span + 2, 1.0, 0.7), (0, f - 0.25, foot - 0.45), DECO_GILT)
            b.box((span + 1.6, 0.5, 0.3), (0, f - 0.1, foot - 1.4), GILT_DEEP)
        b.box((7.0, 3.0, 0.3), (0, -foot_h - 1.5, 0.15), STONE) if k == 0 else None
    b.box((6.2, 1.0, 0.18), (0, -foot_h - 0.5, 0.45), STONE)
    b.box((7.2, 1.6, 0.18), (0, -foot_h - 1.1, 0.09), STONE)
    for h, z0, z1, cut, floors in TIERS:
        deco_tier(b, rng, h, z0, z1, cut, floors, False)
    # arched top
    h, z0, z1, cut = 4.6, 108.0, 120.0, 1.0
    b.poly_z(octagon(h, cut), z0, z1, BLACK_BRICK)
    b.poly_z(octagon(h - 0.1, cut), z1, z1 + 0.14, DECK)
    for k in range(4):
        with b.spun(k * 90):
            f = -h
            span = 2 * (h - cut)
            for i in range(3):
                u = -span / 2 + (i + 0.5) * span / 3
                b.box((1.5, 0.2, 7.0), (u, f - 0.04, z0 + 4.0), GILT_GLOW)
                b.cyl(0.75, 0.2, (u, f - 0.04, z0 + 7.5), GILT_GLOW, axis="y", n=16)
            for i in range(4):
                u = -span / 2 + i * span / 3
                b.box((0.5, 0.6, 12.5), (u, f - 0.15, z0 + 6.25), BRICK_PIER)
                gilt_cap(b, u, f - 0.15, z1 + 0.4, 0.8, 1.3)
            b.box((span + 1.2, 0.8, 0.5), (0, f - 0.2, z1 - 0.1), DECO_GILT)
    # crown
    z = z1 + 0.14
    for u in (-3.5, 3.5):
        for v in (-3.5, 3.5):
            b.box((1.0, 1.0, 2.6), (u, v, z + 1.3), BRICK_PIER)
            b.box((1.3, 1.3, 0.4), (u, v, z + 2.8), DECO_GILT)
            gilt_cap(b, u, v, z + 3.0, 1.0, 1.6)
    b.poly_z(octagon(3.0, 1.0), z, z + 6.4, DECO_GILT)
    for k in range(4):
        with b.spun(k * 90):
            for u in (-1.5, 0.0, 1.5):
                b.box((0.8, 0.15, 4.0), (u, -3.05, z + 3.3), GILT_GLOW)
                b.cyl(0.3, 0.15, (u, -3.05, z + 5.3), GILT_GLOW, axis="y", n=12)
            b.box((7.4, 1.0, 0.4), (0, -3.0, z + 6.2), GILT_DEEP)
    top = z + 6.4
    b.poly_z(octagon(2.4, 0.8), top, top + 1.6, GILT_DEEP)
    b.poly_z(octagon(1.5, 0.5), top + 1.6, top + 2.8, DECO_GILT)
    b.cyl(0.55, 4.0, (0, 0, top + 4.8), DECO_GILT, radius2=0.1, n=12)
    b.cyl(0.07, 5.0, (0, 0, top + 9.5), DECO_GILT, n=6)
    export("home_skyscraper", b.finish("home_skyscraper"))


def matte(*rgb):
    return Paint(rgb, "matte")


SUITS = {
    "home_house_blue": (
        timbered_house,
        {
            "LIME": matte(176, 208, 226),
            "PLANK_DOOR": matte(44, 84, 66),
            "CREAM": matte(255, 250, 236),
        },
    ),
    "home_house_ochre": (
        timbered_house,
        {"LIME": matte(246, 186, 92), "SLATE": matte(46, 86, 66), "PLANK_DOOR": matte(92, 40, 24)},
    ),
    "home_house_white": (
        salmon_house,
        {
            "SALMON": matte(255, 240, 212),
            "GREEN_TILE": matte(58, 62, 72),
            "GREEN_WOOD": matte(46, 84, 140),
        },
    ),
    "home_house_yellow": (
        salmon_house,
        {
            "SALMON": matte(252, 204, 108),
            "GREEN_TILE": matte(56, 98, 70),
            "GREEN_WOOD": matte(126, 58, 34),
        },
    ),
    "home_tenement_green": (
        art_nouveau_tenement,
        {
            "IVORY": matte(196, 222, 190),
            "IVORY_STONE": matte(214, 206, 176),
            "MAJOLICA": (matte(26, 118, 120), matte(52, 152, 146), matte(12, 78, 92)),
            "SHOP_GREEN": matte(98, 26, 34),
            "PLUM": matte(24, 92, 84),
            "NAMES": ("FLOWERS", "TEA SHOP", "", ""),
        },
    ),
    "home_tenement_rose": (
        art_nouveau_tenement,
        {
            "IVORY": matte(246, 180, 154),
            "IVORY_STONE": matte(226, 196, 170),
            "MAJOLICA": (matte(34, 74, 140), matte(62, 108, 178), matte(18, 42, 104)),
            "SHOP_GREEN": matte(24, 48, 98),
            "PLUM": matte(168, 40, 34),
            "NAMES": ("ROSES", "SWEETS", "", ""),
        },
    ),
    "home_tenement_buff": (
        brick_tenement,
        {
            "RED_BRICK": Paint((238, 178, 98), "brick"),
            "BUFF": matte(188, 74, 46),
            "BOTTLE": matte(74, 30, 20),
            "AWNING_GREEN": matte(156, 34, 28),
            "NAMES": ("", "", "FRUIT", "PRINTS"),
        },
    ),
    "home_tenement_brown": (
        brick_tenement,
        {
            "RED_BRICK": Paint((156, 70, 50), "brick"),
            "BUFF": matte(240, 224, 190),
            "BOTTLE": matte(20, 40, 82),
            "AWNING_GREEN": matte(30, 60, 128),
            "NAMES": ("", "", "GREENS", "PAPER"),
        },
    ),
}
"""The same homes in other colours, so that a street of them is not one house over and over: what each is and its paints."""


def suited(name):
    """Builds a home in its other colours."""
    build, paints = SUITS[name]
    mine = globals()
    before = {key: mine[key] for key in paints}
    mine.update(paints)
    build(name)
    mine.update(before)


BUILDS = {
    "home_house": timbered_house,
    "home_house_2": salmon_house,
    "home_tenement": art_nouveau_tenement,
    "home_tenement_2": brick_tenement,
    "home_skyscraper": skyscraper,
    **{name: partial(suited, name) for name in SUITS},
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    names = [a for a in sys.argv[sys.argv.index("--") + 2 :] if a != "--quick"]
    for name in names or BUILDS:
        BUILDS[name]()


if __name__ == "__main__":
    main()
