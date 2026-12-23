"""Skins of welded cabs for the newer engines: a solid given by its corners whose edges are softly rounded, for `t.face`, and
what windows need cut out of it. In metres, x forward, y to the left and z up from the rails, as in the kit.
"""

import math
from collections.abc import Callable, Sequence

import bmesh
from mathutils import Vector
from train_kit import Outline, Point


def rounded_skin(
    points: Sequence[Point],
    soft: Callable[[Vector, Vector, list[Vector]], bool],
    radius: float = 0.075,
    segments: int = 4,
    flat: float = 4.0,
) -> list[tuple[list[Vector], Vector, float]]:
    """The faces of the solid round some points, each with its corners, the way it faces and its size.

    Of its edges those are rounded for which `soft` says so of their two ends and the ways the faces beside them look. Faces
    less than `flat` degrees apart count as one.
    """
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(flat), verts=bm.verts, edges=bm.edges)
    bm.normal_update()
    edges = [
        e
        for e in bm.edges
        if soft(e.verts[0].co, e.verts[1].co, [f.normal.copy() for f in e.link_faces])
    ]
    bmesh.ops.bevel(bm, geom=edges, offset=radius, segments=segments, profile=0.5, affect="EDGES")
    bm.normal_update()
    found = [([v.co.copy() for v in f.verts], f.normal.copy(), f.calc_area()) for f in bm.faces]
    bm.free()
    return found


def above(line: Outline, z: float) -> Outline:
    """What of an outline stands over a height."""
    found = []
    for k, (a, b) in enumerate(line):
        c, d = line[k - 1]
        if (b >= z) != (d >= z):
            found.append((c + (a - c) * (z - d) / (b - d), z))
        if b >= z:
            found.append((a, b))
    return found


def shrunk(line: Outline, ku: float, kv: float) -> Outline:
    """An outline drawn in about the middle of its box."""
    us, vs = [p[0] for p in line], [p[1] for p in line]
    mu, mv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    return [(mu + (u - mu) * ku, mv + (v - mv) * kv) for u, v in line]
