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
    WHITE,
    Building,
    Paint,
    plaster,
)
from building_kit import (
    STONE as FOOT_STONE,
)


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


def timbered_house():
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
                holes.append(
                    b.plank_door(
                        0.0, FLOOR, 0.92, 2.12, Paint((126, 58, 24), "matte"), CREAM, rng, LIME
                    )
                )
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
    b.save("home_house")


def salmon_house():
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
    b.save("home_house_2")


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
# The Krakow tenement

PLASTER = material("kam_plaster", srgb("E1C58C"), 0.95)
PLASTER_G = material("kam_ground", srgb("BBA583"), 0.95)
TRIM = material("kam_trim", srgb("F0E8D6"), 0.9)
TRIM_SHADOW = material("kam_trim_dark", srgb("D2C6AE"), 0.9)
BLUE_ROOF = material("kam_roof", srgb("5C6C80"), 0.85)
BLUE_ROOF_DARK = material("kam_roof_dark", srgb("4C5B6D"), 0.85)
FASCIA_GREEN = material("kam_fascia_green", srgb("2F4B3A"), 0.7)
FASCIA_RED = material("kam_fascia_red", srgb("7E2E28"), 0.7)
FASCIA_BLUE = material("kam_fascia_blue", srgb("2D3F5C"), 0.7)
AWNING_STRIPE = material("kam_awning", srgb("A8453A"), 0.85)
GLASS_SHOP = lamp("kam_shop_glass", "F2C47C", 0.9)


def tenement():
    """A Krakow kamienica of about 1890, 14 by 12 m: a ground floor of shops either side of an
    arched gate, three floors of windows under cornices, a balcony over the gate, a deep cornice
    and a blue-grey roof with three dormers."""
    w, d = 14.0, 12.0
    floors = [(4.2, 3.7), (7.9, 3.6), (11.5, 3.4)]
    eave, pitch = 15.0, 32
    b = Build()
    top = gabled_walls(b, w, d, eave, pitch, PLASTER)
    b.box((w + 0.04, d + 0.04, 4.2), (0, 0, 2.1), PLASTER_G)
    b.box((w + 0.12, d + 0.12, 0.6), (0, 0, 0.3), STONE)
    roof_slopes(b, w, d, eave, pitch, 0.15, 0.12, 0.16, BLUE_ROOF, BLUE_ROOF_DARK, 0.45)
    for x in (-4.6, 4.6):
        chimney(b, x, 0.0, top - 1.5, top + 1.5, 1.0, 1.0, BRICK, STONE)

    def window(x, zc, w_, h_, d_, style):
        """A window of two sashes with a transom, sunk behind a plaster surround."""
        b.box((w_ - 0.1, 0.05, h_ - 0.1), (x, -d_ - 0.06, zc), GLASS)
        b.box((w_, 0.06, 0.06), (x, -d_ - 0.1, zc + h_ * 0.2), TRIM)
        b.box((0.05, 0.06, h_), (x, -d_ - 0.1, zc), TRIM)
        b.box((w_, 0.06, 0.05), (x, -d_ - 0.1, zc - h_ / 2 + 0.02), TRIM)
        for sx in (-1, 1):
            b.box((0.16, 0.15, h_ + 0.1), (x + sx * (w_ / 2 + 0.08), -d_ - 0.06, zc), TRIM)
        b.box((w_ + 0.34, 0.2, 0.12), (x, -d_ - 0.12, zc - h_ / 2 - 0.1), TRIM)
        zt = zc + h_ / 2
        if style == "triangle":
            b.box((w_ + 0.5, 0.24, 0.16), (x, -d_ - 0.1, zt + 0.15), TRIM)
            b.prof_y(
                [(-w_ / 2 - 0.35, 0), (w_ / 2 + 0.35, 0), (0, 0.5)], -d_ - 0.2, -d_ - 0.01, TRIM
            )
        elif style == "hood":
            b.box((w_ + 0.6, 0.3, 0.14), (x, -d_ - 0.15, zt + 0.2), TRIM)
            b.box((w_ + 0.4, 0.22, 0.2), (x, -d_ - 0.1, zt + 0.07), TRIM_SHADOW)
            for sx in (-1, 1):
                b.box((0.14, 0.2, 0.3), (x + sx * (w_ / 2 + 0.12), -d_ - 0.12, zt - 0.1), TRIM)
        else:
            b.box((w_ + 0.5, 0.2, 0.22), (x, -d_ - 0.08, zt + 0.15), TRIM)
            b.box((0.22, 0.24, 0.3), (x, -d_ - 0.1, zt + 0.2), TRIM_SHADOW)

    styles = {0: "triangle", 1: "hood", 2: "plain"}
    axes = [-5.4, -2.7, 0.0, 2.7, 5.4]
    f = -d / 2
    for i, (z_f, h_f) in enumerate(floors):
        for j, x in enumerate(axes):
            st = styles[i]
            if i == 0 and j % 2:
                st = "hood"
            tall = i == 0 and j in (1, 2, 3)
            if i == 1 and j == 2:
                tall = True
            if tall:
                window(x, z_f + 1.35, 1.2, 2.4, -f, st)
            else:
                window(x, z_f + 0.9 + 0.825, 1.2, 1.65, -f, st)
    for z in (4.2, 7.9, 11.5):
        b.box((w + 0.3, 0.4, 0.32), (0, f - 0.1, z - 0.1), TRIM)
        b.box((w + 0.3, 0.12, 0.12), (0, f - 0.25, z + 0.1), TRIM_SHADOW)
    for sx in (-1, 1):
        b.box((0.55, 0.14, 15.0 - 4.2), (sx * 6.75, f - 0.04, 4.2 + (15.0 - 4.2) / 2), TRIM)
        for z in range(5, 15, 2):
            b.box((0.62, 0.17, 0.9), (sx * 6.75, f - 0.05, z), TRIM_SHADOW)
    # rustication of the ground floor between the openings
    for z in [0.6 + 0.55 * k for k in range(6)]:
        for lo, hi in (
            (-6.95, -6.0),
            (-4.45, -3.65),
            (-1.75, -1.3 - 0.1),
            (1.4, 1.75),
            (3.65, 4.45),
            (6.0, 6.95),
        ):
            if hi - lo > 0.2:
                b.box((hi - lo, 0.06, 0.05), ((lo + hi) / 2, f - 0.01, z), TRIM_SHADOW)
    # the arched gate
    b.box((3.0, 0.12, 2.0), (0, f - 0.04, 0.6 + 1.0), TRIM)
    b.cyl(1.5, 0.12, (0, f - 0.04, 2.6), TRIM, axis="y", n=24)
    b.box((2.5, 0.12, 2.05), (0, f - 0.1, 0.6 + 1.025), WOOD_BROWN)
    b.cyl(1.25, 0.12, (0, f - 0.1, 2.65), WOOD_BROWN, axis="y", n=24)
    for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        b.box(
            (0.04, 0.14, 2.4 if abs(k) < 0.9 else 1.9),
            (k, f - 0.12, 1.8 if abs(k) < 0.9 else 1.55),
            WOOD_DARK,
        )
    b.box((0.4, 0.2, 0.5), (0, f - 0.1, 3.95), TRIM_SHADOW)
    b.box((3.4, 0.1, 0.25), (0, f - 0.06, 0.62), STONE)
    # shop fronts and doors
    for sx in (-1, 1):
        x = sx * 2.7
        b.box((2.4, 0.12, 3.0), (x, f - 0.04, 0.6 + 1.5), TRIM)
        b.box((2.0, 0.06, 2.4), (x, f - 0.1, 2.1), GLASS_SHOP)
        for k in (-0.5, 0.5):
            b.box((0.05, 0.08, 2.4), (x + k, f - 0.12, 2.1), FRAME)
        b.box((2.0, 0.08, 0.05), (x, f - 0.12, 2.5), FRAME)
        b.box((2.0, 0.1, 0.9), (x, f - 0.08, 1.05), WOOD_DARK)
        b.box((2.5, 0.14, 0.55), (x, f - 0.12, 3.5), FASCIA_GREEN if sx < 0 else FASCIA_RED)
        b.box((2.6, 0.9, 0.06), (x, f - 0.55, 3.3), AWNING_STRIPE, rot=(math.radians(-28), 0, 0))
        for k in range(-2, 3):
            b.box(
                (0.02, 0.9, 0.07),
                (x + k * 0.5, f - 0.55, 3.31),
                TRIM,
                rot=(math.radians(-28), 0, 0),
            )
        door_x = sx * 5.4
        b.box((1.5, 0.12, 3.0), (door_x, f - 0.04, 2.1), TRIM)
        b.box(
            (1.1, 0.08, 2.3), (door_x, f - 0.1, 0.6 + 1.15), FASCIA_BLUE if sx > 0 else WOOD_BROWN
        )
        b.box((0.7, 0.05, 1.0), (door_x, f - 0.15, 2.0), GLASS)
        b.box((1.1, 0.06, 0.5), (door_x, f - 0.11, 3.1), GLASS_SHOP)
        b.box((1.5, 0.14, 0.4), (door_x, f - 0.12, 3.75), FASCIA_BLUE if sx < 0 else FASCIA_GREEN)
        b.box((1.5, 0.3, 0.14), (door_x, f - 0.15, 0.68), STONE)

    # balconies with iron rails
    def balcony(width, deep, z, bars):
        b.box((width, deep, 0.16), (0, f - deep / 2 - 0.05, z - 0.08), TRIM)
        for k in range(3):
            b.box(
                (0.18, deep * 0.8, 0.5),
                (-width / 2 + 0.4 + k * (width - 0.8) / 2, f - deep * 0.45, z - 0.4),
                TRIM_SHADOW,
            )
        y = f - deep - 0.02
        b.box((width, 0.06, 0.06), (0, y, z + 0.95), IRON)
        b.box((width, 0.04, 0.05), (0, y, z + 0.1), IRON)
        n = int(width / 0.15)
        for k in range(n + 1):
            b.box((0.025, 0.025, 0.9), (-width / 2 + k * width / n, y, z + 0.5), IRON)
        for sx in (-1, 1):
            x = sx * (width / 2 - 0.02)
            b.box((0.06, deep, 0.06), (x, f - deep / 2 - 0.03, z + 0.95), IRON)
            for k in range(1, int(deep / 0.15)):
                b.box((0.025, 0.025, 0.9), (x, f - 0.05 - k * 0.15, z + 0.5), IRON)

    balcony(5.4, 1.0, 4.2, True)
    balcony(1.9, 0.8, 7.9, True)
    # cornice
    b.box((w + 1.2, 0.8, 0.34), (0, f - 0.3, 14.78), TRIM)
    b.box((w + 0.5, 0.5, 0.22), (0, f - 0.15, 14.4), TRIM_SHADOW)
    b.box((w + 0.2, 0.2, 0.7), (0, f - 0.08, 14.0), TRIM)
    for k in range(int(w / 0.45)):
        b.box((0.24, 0.3, 0.2), (-w / 2 + 0.3 + k * 0.45, f - 0.4, 14.5), TRIM)
    for sx in (-1, 1):
        b.box((0.8, d + 0.6, 0.34), (sx * (w / 2 + 0.2), 0, 14.78), TRIM)
        b.box((0.5, d, 0.22), (sx * (w / 2 + 0.05), 0, 14.4), TRIM_SHADOW)
    b.box((w + 1.2, 0.8, 0.34), (0, -f + 0.3, 14.78), TRIM)
    # rear and sides
    with b.spun(180):
        for i, (z_f, h_f) in enumerate(floors):
            for x in axes:
                window(x, z_f + 0.9 + 0.825, 1.2, 1.65, d / 2, "plain" if i != 1 else "hood")
        for x in (-5.4, 0, 5.4):
            window(x, 2.2, 1.2, 1.6, d / 2, "plain")
    for k in (90, 270):
        with b.spun(k):
            for i, (z_f, h_f) in enumerate(floors):
                for x in (-3.6, 0.0, 3.6):
                    window(x, z_f + 0.9 + 0.825, 1.2, 1.65, w / 2, "plain")
            for x in (-3.6, 3.6):
                window(x, 2.2, 1.2, 1.6, w / 2, "plain")
    # dormers
    p = math.radians(pitch)
    for x in (-2.7, 0.0, 2.7):
        y_front = -3.9
        z_surface = eave + (d / 2 + y_front) * math.tan(p)
        b.box((1.7, 2.2, 1.7), (x, y_front + 1.1, z_surface + 0.5), PLASTER)
        b.prof_y(
            [(x - 1.0, z_surface + 1.35), (x + 1.0, z_surface + 1.35), (x, z_surface + 2.2)],
            y_front - 0.25,
            y_front + 2.0,
            BLUE_ROOF,
        )
        zc = z_surface + 0.55
        b.box((1.2, 0.08, 1.2), (x, y_front - 0.02, zc), TRIM)
        b.box((1.0, 0.05, 1.0), (x, y_front - 0.06, zc), GLASS)
        b.box((1.0, 0.06, 0.05), (x, y_front - 0.08, zc), TRIM)
        b.box((0.05, 0.06, 1.0), (x, y_front - 0.08, zc), TRIM)
    export("home_tenement", b.finish("home_tenement"))


# ------------------------------------------------------------------------------------------------
# The Art Deco skyscraper

BLACK_BRICK = material("deco_brick", srgb("4A3F3A"), 0.9)
BRICK_PIER = material("deco_pier", srgb("655850"), 0.9)
GRANITE = material("deco_granite", srgb("2E2A29"), 0.45)
GILT = material("deco_gilt", srgb("D9A93C"), 0.35, 0.75)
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
        (1.0, 0.0, 0.5, GILT),
        (0.72, 0.5, 0.82, GILT_DEEP),
        (0.42, 0.82, 1.0, GILT),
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
            b.box((span + 1.8, 0.9, 0.5), (0, f - 0.2, z1 - 0.1), GILT)
            b.box((span + 1.6, 0.5, 0.25), (0, f - 0.1, z1 - 1.1), GILT_DEEP)
        with b.spun(k * 90 + 45):
            dist = (2 * h - cut) / math.sqrt(2)
            length = cut * math.sqrt(2)
            b.box((length + 0.4, 0.5, 0.5), (0, -dist - 0.1, z1 - 0.1), GILT)
            b.box((0.7, 0.5, z1 - z0 + 0.3), (0, -dist - 0.1, (z0 + z1) / 2 + 0.15), BRICK_PIER)


def skyscraper():
    """A slender Art Deco tower of black brick and gilt, 25 by 25 m at its foot and about 140 m high:
    a granite foot with arched lit doorways, three setbacks of piers between narrow windows with a
    gilt parapet on each, an arched top and a gilt crown with four turrets and a spire."""
    rng = random.Random(1924)
    b = Build()
    foot_h, foot = 12.5, 14.0
    b.poly_z(octagon(foot_h, 1.0), 0, foot, GRANITE)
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
                    b.box((0.1, 0.34, 9.0), (u + m, f - 0.3, 4.5), GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 3.5), GILT)
                b.box((4.0, 0.34, 0.12), (u, f - 0.3, 6.3), GILT)
                b.box((5.2, 0.5, 0.8), (u, f - 0.15, 0.4), GRANITE)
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
            b.box((span + 2, 1.0, 0.7), (0, f - 0.25, foot - 0.45), GILT)
            b.box((span + 1.6, 0.5, 0.3), (0, f - 0.1, foot - 1.4), GILT_DEEP)
        b.box((7.0, 3.0, 0.3), (0, -foot_h - 1.5, 0.15), STONE) if k == 0 else None
    b.box((6.2, 1.0, 0.18), (0, -foot_h - 0.5, 0.45), STONE)
    b.box((7.2, 1.6, 0.18), (0, -foot_h - 1.1, 0.09), STONE)
    for i, (h, z0, z1, cut, floors) in enumerate(TIERS):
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
            b.box((span + 1.2, 0.8, 0.5), (0, f - 0.2, z1 - 0.1), GILT)
    # crown
    z = z1 + 0.14
    for u in (-3.5, 3.5):
        for v in (-3.5, 3.5):
            b.box((1.0, 1.0, 2.6), (u, v, z + 1.3), BRICK_PIER)
            b.box((1.3, 1.3, 0.4), (u, v, z + 2.8), GILT)
            gilt_cap(b, u, v, z + 3.0, 1.0, 1.6)
    b.poly_z(octagon(3.0, 1.0), z, z + 6.4, GILT)
    for k in range(4):
        with b.spun(k * 90):
            for u in (-1.5, 0.0, 1.5):
                b.box((0.8, 0.15, 4.0), (u, -3.05, z + 3.3), GILT_GLOW)
                b.cyl(0.3, 0.15, (u, -3.05, z + 5.3), GILT_GLOW, axis="y", n=12)
            b.box((7.4, 1.0, 0.4), (0, -3.0, z + 6.2), GILT_DEEP)
    top = z + 6.4
    b.poly_z(octagon(2.4, 0.8), top, top + 1.6, GILT_DEEP)
    b.poly_z(octagon(1.5, 0.5), top + 1.6, top + 2.8, GILT)
    b.cyl(0.55, 4.0, (0, 0, top + 4.8), GILT, radius2=0.1, n=12)
    b.cyl(0.07, 5.0, (0, 0, top + 9.5), GILT, n=6)
    export("home_skyscraper", b.finish("home_skyscraper"))


BUILDS = {
    "home_house": timbered_house,
    "home_house_2": salmon_house,
    "home_tenement": tenement,
    "home_skyscraper": skyscraper,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    clear()
    for name in sys.argv[sys.argv.index("--") + 2 :] or BUILDS:
        BUILDS[name]()


if __name__ == "__main__":
    main()
