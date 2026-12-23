"""What the trial's diesels, railcars and units are built of: bodies painted through outlines, bogies, couplers, grilles, fans, rails,
horns, lamps and pantographs, in metres.

`train_kit.py` has the shapes and the joints. A `Hull` is the skin of a body: sections or a nose laid out as a grid, which `mark` cuts
along any outline seen from the side, from the front or from above and paints anew, so that stripes, windows and doors follow its
curves.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from itertools import pairwise

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal, tessellate_polygon
from train_kit import (
    IRON,
    REST,
    STEEL,
    WHITE,
    Outline,
    Paint,
    Point,
    Train,
    _anticlockwise,
    _inset,
    circle,
    curved,
    rect,
    rounded,
)
from wagon_kit import flatten

PANE = Paint((50, 64, 80), "glass")
GLINT = Paint((86, 104, 122), "glass")
RUBBER = Paint((28, 28, 30))
GEAR = Paint((58, 58, 60), "matte")
DARK = Paint((26, 26, 28), "matte")
LENS = Paint((250, 244, 218), "glass")
TAIL = Paint((176, 26, 24), "glass")
CHROME = Paint((206, 208, 212), "metal")
BELLOWS = Paint((44, 44, 48), "matte")
CLAY = Paint((104, 58, 38), "gloss")
CLEAR = Paint((70, 84, 92), "window")

WAYS = {"side": Vector((0, 1, 0)), "front": Vector((1, 0, 0)), "top": Vector((0, 0, 1))}


def _flat(plane: str, p: Vector) -> tuple[float, float]:
    return (p.x, p.z) if plane == "side" else (p.y, p.z) if plane == "front" else (p.x, p.y)


def _solid(plane: str, u: float, v: float) -> Vector:
    if plane == "side":
        return Vector((u, 0, v))
    return Vector((0, u, v)) if plane == "front" else Vector((u, v, 0))


def _split(
    points: list[Vector], way: Vector, at: float
) -> tuple[list[Vector] | None, list[Vector] | None]:
    """A flat face's part under a plane and its part over it."""
    over = [way.dot(p) - at for p in points]
    if max(over) <= 1e-5:
        return points, None
    if min(over) >= -1e-5:
        return None, points
    low, high = [], []
    for i, p in enumerate(points):
        q, a, b = points[(i + 1) % len(points)], over[i], over[(i + 1) % len(points)]
        if a <= 1e-5:
            low.append(p)
        if a >= -1e-5:
            high.append(p)
        if (a < -1e-5 and b > 1e-5) or (a > 1e-5 and b < -1e-5):
            m = p.lerp(q, a / (a - b))
            low.append(m)
            high.append(m)
    return (low if len(low) > 2 else None), (high if len(high) > 2 else None)


def _convex(loop: Outline) -> bool:
    n = len(loop)
    for i in range(n):
        a, b, c = loop[i], loop[(i + 1) % n], loop[(i + 2) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-7:
            return False
    return True


def _pieces_of(outline: Sequence[tuple[float, float]]) -> list[Outline]:
    """Convex outlines that make up any outline."""
    loop = [
        p for p, q in zip(outline, [outline[-1], *outline], strict=False) if math.dist(p, q) > 1e-6
    ]
    loop = _anticlockwise(loop)
    if _convex(loop):
        return [loop]
    return [
        _anticlockwise([loop[i] for i in three])
        for three in tessellate_polygon([[Vector((u, v, 0)) for u, v in loop]])
    ]


class Hull:
    """The skin of a body, painted through outlines before it goes into the train with `close`."""

    def __init__(self, t: Train) -> None:
        self.t = t
        self.faces: list[tuple[list[Vector], Paint, int]] = []
        self.part = 0

    def grid(
        self, rows: Sequence[Sequence[Point]], paint: Paint, middle: Point | None = None
    ) -> None:
        """A skin through rows of as many points each, its outside away from a middle."""
        lines = [[Vector(p) for p in row] for row in rows]
        found = []
        for here, there in pairwise(lines):
            for i in range(len(here) - 1):
                corners: list[Vector] = []
                for p in (here[i], here[i + 1], there[i + 1], there[i]):
                    if all((p - q).length > 1e-4 for q in corners):
                        corners.append(p)
                if len(corners) > 2:
                    found.append(corners)
        spots = [p for line in lines for p in line]
        core = Vector(middle) if middle else sum(spots, Vector()) / len(spots)
        lean = sum(normal(c).dot(sum(c, Vector()) / len(c) - core) for c in found)
        self.faces += [(c if lean > 0 else c[::-1], paint, self.part) for c in found]

    def cap(self, points: Sequence[Point], paint: Paint, way: Point) -> None:
        corners = [Vector(p) for p in points]
        if normal(corners).dot(Vector(way)) < 0:
            corners.reverse()
        self.faces.append((corners, paint, self.part))

    def body(
        self,
        xs: Sequence[float],
        half: Outline | Callable[[float], Outline],
        paint: Paint,
        ends: tuple[bool, bool] = (False, False),
    ) -> None:
        """A body along the train over half a section, from its foot over the eave to the middle of its roof, the same all along
        or one for each x. `ends` closes it at its back and at its front."""
        rows = []
        for x in xs:
            left = half(x) if callable(half) else half
            rows.append([(x, -y, z) for y, z in left] + [(x, y, z) for y, z in left[::-1][1:]])
        self.grid(rows, paint)
        for shut, row, way in ((ends[0], rows[0], -1), (ends[1], rows[-1], 1)):
            if shut:
                self.cap(row, paint, (way, 0, 0))

    def nose(
        self,
        x0: float,
        half: Outline,
        front: Callable[[float], float],
        paint: Paint,
        square: float | Callable[[float], float] = 2.0,
        n: int = 20,
        step: float = 0.1,
        run: float = 0.0,
    ) -> None:
        """The end of a body from x0 on: `front` gives how far it reaches at each height, and `square` how square it is seen from
        above, 2 an ellipse and 6 a flat face with round corners. `half` is the body's section where it begins, `run` metres of it
        straight before that."""
        way = 1 if front(half[0][1] + 0.6) > x0 else -1
        rows = []
        for (y0, z0), (y1, z1) in pairwise(half):
            parts = max(1, math.ceil(abs(z1 - z0) / step))
            for k in range(parts + (z1 == half[-1][1] and y1 == half[-1][0])):
                y, z = y0 + (y1 - y0) * k / parts, z0 + (z1 - z0) * k / parts
                power = 2.0 / (square(z) if callable(square) else square)
                reach = way * (front(z) - x0)
                row = []
                for i in range(n + 1):
                    turn = math.pi * i / n
                    c, s = math.cos(turn), abs(math.sin(turn))
                    s = 0.0 if i in (0, n) else s
                    row.append(
                        (
                            x0 + way * reach * s**power,
                            y * math.copysign(abs(c) ** power, c),
                            z,
                        )
                    )
                if run:
                    row = [(x0 - way * run, y, z), *row, (x0 - way * run, -y, z)]
                rows.append(row)
        self.grid(rows, paint, (x0, 0, (half[0][1] + half[-1][1]) / 2))

    def _cut(
        self, plane: str, outline: Sequence, way: Vector, only: int | None = None
    ) -> tuple[list[tuple[list[Vector], Paint, int]], list[tuple[list[Vector], Paint, int]]]:
        outlines = [outline] if isinstance(outline[0][0], int | float) else outline
        regions = []
        for one in outlines:
            for loop in _pieces_of(one):
                cuts = []
                for (u0, v0), (u1, v1) in zip(loop, loop[1:] + loop[:1], strict=True):
                    out = _solid(plane, v1 - v0, u0 - u1).normalized()
                    cuts.append((out, out.dot(_solid(plane, u0, v0))))
                us, vs = zip(*loop, strict=True)
                regions.append((min(us), max(us), min(vs), max(vs), cuts))
        inside, outside = [], []
        for points, paint, part in self.faces:
            if (only is not None and part != only) or normal(points).dot(way) < 0.02:
                outside.append((points, paint, part))
                continue
            rest = [points]
            for u0, u1, v0, v1, cuts in regions:
                left = []
                for piece in rest:
                    us, vs = zip(*(_flat(plane, p) for p in piece), strict=True)
                    if max(us) <= u0 or min(us) >= u1 or max(vs) <= v0 or min(vs) >= v1:
                        left.append(piece)
                        continue
                    held: list[Vector] | None = piece
                    away = []
                    for out, at in cuts:
                        held, over = _split(held, out, at)
                        if over:
                            away.append(over)
                        if not held:
                            break
                    if held:
                        inside.append((held, paint, part))
                        left += away
                    else:
                        left.append(piece)
                rest = left
            outside += [(piece, paint, part) for piece in rest]
        return inside, outside

    def mark(
        self,
        plane: str,
        outline: Sequence,
        paint: Paint | None,
        side: int = 0,
        sink: float = 0.0,
        reveal: Paint | None = None,
        only: int | None = None,
    ) -> None:
        """Paints what lies within an outline, or several, seen from one side (1 the left or the front, -1 the right or the back) or
        both, and sinks it so far into the body. No paint leaves a hole. `only` keeps to the skins drawn while `part` had that number, as a
        cab's windscreen over a bonnet."""
        for s in (1, -1) if side == 0 and plane != "top" else (side or 1,):
            way = WAYS[plane] * s
            inside, self.faces = self._cut(plane, outline, way, only)
            if paint is not None:
                self.faces += [
                    ([p - way * sink for p in points], paint, part) for points, _, part in inside
                ]
            if sink:
                self._reveal(plane, outline, inside, way * sink, reveal)

    def layer(
        self, low: float, high: float, paint: Paint, x: tuple[float, float] = (-99.0, 99.0)
    ) -> None:
        """Paints the whole body round between two heights, and only from one x to another."""
        found = []
        for points, old, part in self.faces:
            held: list[Vector] | None = points
            for way, at in (
                (Vector((0, 0, 1)), high),
                (Vector((0, 0, -1)), -low),
                (Vector((1, 0, 0)), x[1]),
                (Vector((-1, 0, 0)), -x[0]),
            ):
                held, over = _split(held, way, at)
                if over:
                    found.append((over, old, part))
                if not held:
                    break
            if held:
                found.append((held, paint, part))
        self.faces = found

    def _reveal(
        self, plane: str, outline: Sequence, inside: list, by: Vector, paint: Paint | None
    ) -> None:
        outlines = [outline] if isinstance(outline[0][0], int | float) else outline
        edges = []
        for one in outlines:
            loop = _anticlockwise(one)
            for a, b in zip(loop, loop[1:] + loop[:1], strict=True):
                if math.dist(a, b) > 1e-6:
                    out = _solid(plane, b[1] - a[1], a[0] - b[0]).normalized()
                    edges.append((out, out.dot(_solid(plane, *a))))
        for points, old, part in inside:
            for p, q in zip(points, points[1:] + points[:1], strict=True):
                for out, at in edges:
                    if abs(out.dot(p) - at) < 2e-4 and abs(out.dot(q) - at) < 2e-4:
                        corners = [p, q, q - by, p - by]
                        if normal(corners).dot(out) > 0:
                            corners.reverse()
                        self.faces.append((corners, paint or old, part))
                        break

    def lay(
        self,
        plane: str,
        outline: Sequence,
        paint: Paint,
        side: int = 0,
        lift: float = 0.0015,
        on: Paint | None = None,
    ) -> None:
        """Lays thin paint over what is within an outline, up close only: seams, small signs, thin lines. `on` keeps it to where the body
        has that paint, as a glint to its pane."""
        for s in (1, -1) if side == 0 and plane != "top" else (side or 1,):
            inside, _ = self._cut(plane, outline, WAYS[plane] * s)
            with self.t.fine():
                for points, old, _ in inside:
                    if on is None or old == on:
                        out = normal(points) * lift
                        self.t.face([p + out for p in points], paint)

    def seam(
        self,
        plane: str,
        line: Sequence[tuple[float, float]],
        side: int = 0,
        wide: float = 0.012,
        paint: Paint = DARK,
        closed: bool = False,
    ) -> None:
        """A joint, a door's gap or a painted line along some points."""
        self.lay(plane, strip(line, wide, closed), paint, side, 0.004 if plane == "top" else 0.0015)

    def window(
        self,
        outline: Sequence[tuple[float, float]],
        side: int = 0,
        plane: str = "side",
        frame: Paint | None = RUBBER,
        wide: float = 0.03,
        sink: float = 0.02,
        glass: Paint = PANE,
        only: int | None = None,
    ) -> None:
        """A pane sunk into the body in a frame round it. A light frame shows only up close: from afar it would flicker."""
        if frame and sum(frame.rgb) < 240:
            self.mark(plane, _inset(_anticlockwise(outline), -wide), frame, side, only=only)
        elif frame:
            self.lay(plane, around_it(outline, wide), frame, side, 0.004)
        self.mark(plane, outline, glass, side, sink, RUBBER, only)
        us, vs = zip(*outline, strict=True)
        wide, tall = max(us) - min(us), max(vs) - min(vs)
        if wide > 0.25 and tall > 0.3:
            foot, run = min(us) + wide * 0.22, min(tall * 0.5, wide * 0.4)
            for a, b in ((0.0, 0.1), (0.16, 0.2)):
                a, b = foot + a * wide, foot + b * wide
                low, high = min(vs) + 0.05, max(vs) - 0.05
                glint = [(a, low), (b, low), (b + run, high), (a + run, high)]
                self.lay(plane, glint, GLINT, side, on=glass)

    def glaze(
        self,
        outline: Sequence[tuple[float, float]],
        side: int = 0,
        plane: str = "side",
        frame: Paint | None = RUBBER,
        wide: float = 0.03,
        deep: float = 0.06,
        glass: Paint = CLEAR,
        only: int | None = None,
    ) -> None:
        """A window to be seen through: a hole in the skin with a frame round it, its edges `deep` into the body, and a pane just behind
        the skin. What stands inside is up to `room`."""
        if frame and sum(frame.rgb) < 240:
            self.mark(plane, _inset(_anticlockwise(outline), -wide), frame, side, only=only)
        elif frame:
            self.lay(plane, around_it(outline, wide), frame, side, 0.006)
        for s in (1, -1) if side == 0 else (side,):
            way = WAYS[plane] * s
            inside, self.faces = self._cut(plane, outline, way, only)
            self.faces += [([p - way * 0.014 for p in points], glass, k) for points, _, k in inside]
            self._reveal(plane, outline, inside, way * deep, RUBBER)

    def door(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        side: int = 0,
        leaves: int = 1,
        r: float = 0.04,
        paint: Paint | None = None,
        wide: float = 0.014,
        handle: Paint | None = STEEL,
        out: float = 0.0,
    ) -> None:
        """A door's gap in a side, its leaves and its handle, which stands `out` from the middle of the train."""
        if paint:
            self.mark("side", rect(*x, *z), paint, side)
        self.seam("side", rect(*x, *z, r, 3), side, wide, closed=True)
        for k in range(1, leaves):
            at = x[0] + (x[1] - x[0]) * k / leaves
            self.seam("side", [(at, z[0]), (at, z[1])], side, wide)
        if handle and out:
            for s in (1, -1) if side == 0 else (side,):
                with self.t.fine():
                    at = x[0] + 0.09
                    self.t.box(
                        (at - 0.05, at + 0.05),
                        (s * out, s * (out + 0.035)),
                        (z[0] + 0.95, z[0] + 0.98),
                        handle,
                        0.006,
                    )

    def _tree(self) -> BVHTree:
        points, polys = [], []
        for corners, *_ in self.faces:
            polys.append(range(len(points), len(points) + len(corners)))
            points += corners
        return BVHTree.FromPolygons(points, polys)

    def spot(self, plane: str, u: float, v: float, side: int = 1) -> tuple[Vector, Vector]:
        """Where the body's skin lies at a place seen from one side, and which way it faces there."""
        way = WAYS[plane] * side
        found = self._tree().ray_cast(_solid(plane, u, v) + way * 40, -way)
        if found[0] is None:
            raise ValueError(f"nothing at {plane} {u} {v} {side}")
        out = found[1] if found[1].dot(way) > 0 else -found[1]
        return found[0], out

    def letter(
        self,
        words: str,
        face: str,
        middle: tuple[float, float],
        height: float,
        paint: Paint,
        font: str = "block",
        length: float | None = None,
        lift: float = 0.004,
        fine: bool = True,
        shade: Paint | None = None,
        bold: float = 0.0,
        wrap: bool = False,
    ) -> None:
        """Letters laid on the body wherever its skin runs, small ones up close only and big ones (not `fine`) from afar too, there
        nearer the paint under them so that they stay calm. `wrap` cuts them along a curved skin, as on a barrel; elsewhere their
        corners alone are laid on it."""
        plane = "side" if face in ("left", "right") else "top" if face == "top" else "front"
        way = WAYS[plane] * (1 if face in ("left", "front", "top") else -1)
        tree, start = self._tree(), len(self.t.faces)
        self.t.lettering(
            words,
            face,
            40.0 * way[way.to_tuple().index(max(way, key=abs))],
            middle,
            height,
            paint,
            font,
            length,
            shade,
            bold=bold,
        )
        laid = []
        for points, colour, _ in self.t.faces[start:]:
            rise = lift if colour == paint else lift / 2
            if wrap:
                inside, _ = self._cut(plane, [_flat(plane, p) for p in points], way)
                put = [([p + normal(piece) * rise for p in piece], old) for piece, old, _ in inside]
            else:
                hits = [tree.ray_cast(p, -way) for p in points]
                spots = [
                    (hit[0] or p - way * 40) + way * rise
                    for hit, p in zip(hits, points, strict=True)
                ]
                found = next((hit[2] for hit in hits if hit[2] is not None), None)
                put = [(spots, self.faces[found][1] if found is not None else colour)]
            for spots, ground in put:
                laid.append((spots, colour, True))
                if not fine:
                    sunk = [p - way * rise * 0.4 for p in spots]
                    laid.append((sunk, colour._replace(rgb=colour.towards(ground, 0.4).rgb), False))
        self.t.faces[start:] = laid

    def board(
        self,
        plane: str,
        at: tuple[float, float],
        side: int,
        size: tuple[float, float],
        words: str,
        paint: Paint = WHITE,
        ground: Paint = RUBBER,
        frame: Paint = CHROME,
        tall: float = 0.62,
        font: str = "block",
        proud: float = 0.03,
    ) -> None:
        """A framed board, such as a lit number's, flat on the body where its skin runs."""
        spot, out = self.spot(plane, *at, side)
        up = (Vector((0, 0, 1)) - out * out.z).normalized()
        right = (-out).cross(up)
        wide, high = size
        start = len(self.t.faces)
        self.t.box((-0.04, proud), (-wide / 2, wide / 2), (-high / 2, high / 2), frame, 0.008)
        self.t.box(
            (0, proud + 0.004),
            (-wide / 2 + 0.03, wide / 2 - 0.03),
            (-high / 2 + 0.03, high / 2 - 0.03),
            ground,
        )
        if words:
            with self.t.fine():
                self.t.lettering(words, "front", proud + 0.005, (0, 0), high * tall, paint, font)
        self.t.faces[start:] = [
            ([spot + out * p.x + right * p.y + up * p.z for p in points], *rest)
            for points, *rest in self.t.faces[start:]
        ]

    def close(self) -> None:
        self.t.faces += [(points, paint, False) for points, paint, _ in self.faces]
        self.faces = []


# Outlines


def room(
    t: Train,
    plan: Outline,
    z: tuple[float, float],
    walls: Paint,
    floor: Paint,
    side: Sequence[Outline] = (),
    front: Sequence[Outline] = (),
    back: Sequence[Outline] = (),
) -> None:
    """What is seen through the windows of a car: walls that face inwards round a plan (x, y), with holes where the windows are, and
    a floor."""
    h = Hull(t)
    loop = _anticlockwise(plan)
    middle = Vector((sum(x for x, _ in loop) / len(loop), sum(y for _, y in loop) / len(loop), 0))
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1], strict=True):
        way = middle - Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
        across = Vector((y0 - y1, x1 - x0, 0))
        h.cap(
            [(x0, y0, z[0]), (x1, y1, z[0]), (x1, y1, z[1]), (x0, y0, z[1])],
            walls,
            across if across.dot(way) > 0 else -across,
        )
    h.cap([(x, y, z[0]) for x, y in loop], floor, (0, 0, 1))
    for outline in side:
        h.mark("side", outline, None)
    for outline in front:
        h.mark("front", outline, None, -1)
    for outline in back:
        h.mark("front", outline, None, 1)
    h.close()


def bench(
    t: Train,
    x: float,
    way: int,
    y: tuple[float, float],
    floor: float,
    paint: Paint,
    high: float = 1.05,
) -> None:
    """A seat across a car whose back stands at x and which looks `way` along it."""
    a, b = sorted((x, x + way * 0.5))
    t.box((a, b), y, (floor + 0.3, floor + 0.44), paint, 0.03)
    c, d = sorted((x - way * 0.03, x + way * 0.07))
    t.box((c, d), y, (floor + 0.4, floor + high), paint.shaded(0.94), 0.03)
    t.box((a + 0.08, b - 0.08), (y[0] + 0.05, y[1] - 0.05), (floor, floor + 0.3), DARK)


def small_print(t: Train, *words: object, **how: object) -> None:
    """Lettering too small to be read from afar."""
    with t.fine():
        t.lettering(*words, **how)


def strip(line: Sequence[tuple[float, float]], wide: float, closed: bool = False) -> list[Outline]:
    """The pieces of a stripe as wide all along a line."""
    spots = [Vector(p) for p in line]
    n = len(spots)
    one, other = [], []
    for i, p in enumerate(spots):
        before = p - spots[i - 1] if closed or i else spots[1] - p
        after = spots[(i + 1) % n] - p if closed or i < n - 1 else before
        before, after = before.normalized(), after.normalized()
        across = Vector((-(before + after).y, (before + after).x)).normalized()
        reach = across * wide / 2 / max(0.4, across.dot(Vector((-before.y, before.x))))
        one.append(tuple(p + reach))
        other.append(tuple(p - reach))
    return [
        [other[i], other[(i + 1) % n], one[(i + 1) % n], one[i]]
        for i in range(n if closed else n - 1)
    ]


def between(
    low: Sequence[tuple[float, float]], high: Sequence[tuple[float, float]]
) -> list[Outline]:
    """The pieces of what lies between two lines through as many points."""
    return [[a, b, d, c] for (a, b), (c, d) in zip(pairwise(low), pairwise(high), strict=True)]


def around_it(outline: Sequence[tuple[float, float]], wide: float) -> list[Outline]:
    """The pieces of a frame round an outline."""
    loop = _anticlockwise(outline)
    big = _inset(loop, -wide)
    n = len(loop)
    return [[loop[i], big[i], big[(i + 1) % n], loop[(i + 1) % n]] for i in range(n)]


def mirrored(outline: Sequence[tuple[float, float]]) -> Outline:
    return [(-u, v) for u, v in outline][::-1]


def through(points: Sequence[tuple[float, float]], n: int = 6) -> Callable[[float], float]:
    """A function of the first of each pair through all of them: with n a curve, with 0 straight from one to the next."""
    line = [tuple(p) for p in curved([Vector(p) for p in points], n)] if n else list(points)
    line.sort()

    def at(u: float) -> float:
        if u <= line[0][0]:
            return line[0][1]
        for (a, x), (b, y) in pairwise(line):
            if u <= b:
                return x + (y - x) * (u - a) / max(b - a, 1e-9)
        return line[-1][1]

    return at


def section(
    half: float,
    foot: float,
    eave: float,
    top: float,
    round_: float = 2.0,
    hip: float | None = None,
    low: float | None = None,
    n: int = 10,
    lean: float = 0.0,
) -> Outline:
    """Half a body's section, (y, z) from its foot to the middle of its roof: a side `half` out from the middle, which draws in to
    `hip` under a height `low` and by `lean` up to the eave, and a roof that is an ellipse, or squarer with `round_` over 2."""
    out: Outline = []
    if hip is not None and low is not None:
        for k in range(4):
            turn = math.pi / 2 * k / 4
            out.append((hip + (half - hip) * math.sin(turn), low + (foot - low) * math.cos(turn)))
        out.append((half, low))
    else:
        out.append((half, foot))
    wide = half - lean
    for k in range(n + 1):
        turn = math.pi / 2 * k / n
        c, s = max(0.0, math.cos(turn)), math.sin(turn)
        out.append(
            (wide * c ** (2 / round_) if k < n else 0.0, eave + (top - eave) * s ** (2 / round_))
        )
    return out


def bulldog(h: Hull, foot: float, paint: Paint, half: float = 1.51, low: float = 1.24) -> None:
    """The bonnet in front of the cab of General Motors' passenger diesels, its foot reaching to `foot`. Measured on EMD's drawing of the
    E8: 2 m long and as round from above, its top at the foot of the windscreen."""

    def wide(z: float) -> float:
        return half if z < 2.75 else half * max(0.0, 1 - ((z - 2.75) / 0.81) ** 2.2) ** 0.5

    line = [
        (low, 0.03),
        (1.36, 0.0),
        (2.2, -0.1),
        (2.87, -0.22),
        (3.1, -0.36),
        (3.3, -0.62),
        (3.45, -1.02),
        (3.53, -1.45),
        (3.56, -1.8),
    ]
    reach = through(line)
    levels = [low + (2.75 - low) * k / 9 for k in range(9)] + [
        2.75 + 0.81 * math.sin(math.pi / 2 * k / 12) for k in range(13)
    ]
    h.part = 1
    h.nose(
        foot - 1.95,
        [(wide(z), z) for z in levels],
        lambda z: foot + reach(z),
        paint,
        2.0,
        28,
        run=0.7,
    )
    h.part = 0


# Running gear


@contextmanager
def each_side(t: Train) -> Iterator[None]:
    with t.both_sides():
        yield


def truck_frame(
    axles: Sequence[float],
    top: float,
    dip: float,
    low: float,
    end: float = 0.5,
    leg: float = 0.2,
    droop: float = 0.06,
) -> Outline:
    """The outline of a bogie's side frame, u from its middle: a beam with its upper edge at `top` and its lower at `dip`, which
    reaches `end` past the outer axles and has a leg down to `low` either side of each axlebox."""
    spots = sorted(axles)
    first, last = spots[0], spots[-1]
    upper = [
        (last + end, top - droop - 0.14),
        (last + end, top - droop),
        (last + 0.1, top),
        (first - 0.1, top),
        (first - end, top - droop),
        (first - end, top - droop - 0.14),
    ]
    lower = []
    for a in spots:
        lower += [(a - leg - 0.08, dip), (a - leg, low), (a + leg, low), (a + leg + 0.08, dip)]
    lower[0], lower[-1] = (
        (first - leg - 0.08, top - droop - 0.14),
        (last + leg + 0.08, top - droop - 0.14),
    )
    return upper + lower


def coil(
    t: Train, at: Point, low: float, high: float, r: float, paint: Paint = GEAR, turns: int = 6
) -> None:
    """An upright coil spring, up close turn by turn."""
    x, y = at[0], at[1]
    t.turned(
        (x, y, low),
        (x, y, high),
        [(0, r * 0.86), (high - low, r * 0.86)],
        paint.shaded(0.72),
        10,
        caps=False,
    )
    with t.fine():
        step = (high - low) / turns
        ring = [(0.12 * step, r * 0.8), (0.3 * step, r), (0.6 * step, r), (0.78 * step, r * 0.8)]
        for k in range(turns):
            z = low + k * step
            t.turned((x, y, z), (x, y, z + 1), ring, paint, 10, caps=False)


def axlebox(
    t: Train,
    x: float,
    z: float,
    y: float,
    r: float,
    paint: Paint,
    out: float = 0.14,
    square: bool = True,
) -> None:
    """A roller bearing's box on the left side, with its round cover and its bolts."""
    if square:
        t.box((x - r, x + r), (y, y + out * 0.7), (z - r, z + r), paint, 0.02)
    t.turned(
        (x, y, z),
        (x, y + 1, z),
        [(0, r * 0.95), (out * 0.85, r * 0.92), (out, r * 0.74), (out, 0)],
        paint,
        16,
        caps=False,
    )
    with t.fine():
        for k in range(6):
            turn = math.tau * (k + 0.5) / 6
            at = (x + r * 0.62 * math.cos(turn), y + out, z + r * 0.62 * math.sin(turn))
            t.turned(at, (at[0], at[1] + 1, at[2]), [(0, 0.016), (0.014, 0.016)], STEEL, 6)


def bogie(
    t: Train,
    x: float,
    axles: Sequence[float],
    r: float,
    frame: Outline,
    paint: Paint,
    y: float = 0.98,
    thick: float = 0.12,
    box: float = 0.15,
    out: float = 0.14,
    square: bool = True,
    wheel: Paint | None = None,
    coils: Sequence[tuple[float, float, float, float]] = (),
    plates: Sequence[Outline] = (),
    cylinders: Sequence[tuple[float, float, int]] = (),
    boxes: bool = True,
    bolster: float = 0.3,
    flip: bool = False,
) -> None:
    """A bogie about x: wheels at `axles` from its middle, a side frame cut to an outline (u from the middle, z), its axleboxes,
    upright `coils` (u, from, to, radius), thicker `plates` over the frame, brake `cylinders` (u, z, way) and the bolster across it."""
    turn = -1 if flip else 1
    for a in axles:
        t.wheels(x + turn * a, r, wheel or GEAR.shaded(0.9), spokes=0, sides=30, boss=0.16)
        with t.fine():
            for s in (-1, 1):
                for way in (-1, 1):
                    at = x + turn * a + way * (r + 0.03)
                    t.box(
                        (at - 0.03, at + 0.03), (s * 0.7, s * 0.8), (r - 0.18, r + 0.14), GEAR, 0.01
                    )
    lay = [(x + turn * u, z) for u, z in frame]
    with t.both_sides():
        t.sheet("side", lay, (y, y + thick), paint, bevel=0.012)
        for plate in plates:
            t.sheet(
                "side",
                [(x + turn * u, z) for u, z in plate],
                (y + thick - 0.01, y + thick + 0.05),
                paint,
                bevel=0.01,
            )
        if boxes:
            for a in axles:
                axlebox(t, x + turn * a, r, y + thick * 0.6, box, paint, out, square)
        for u, low, high, wide in coils:
            coil(t, (x + turn * u, y + thick * 0.75), low, high, wide, paint.shaded(0.9))
        for u, z, way in cylinders:
            at = x + turn * u
            t.turned(
                (at, y + thick, z),
                (at + way * turn, y + thick, z),
                [(0, 0.09), (0.02, 0.105), (0.2, 0.105), (0.22, 0.06), (0.24, 0.03), (0.34, 0.03)],
                paint,
                14,
            )
    if bolster:
        mean = sum(axles) / len(axles)
        t.box(
            (x + turn * mean - 0.28, x + turn * mean + 0.28), (-y, y), (r - 0.02, r + bolster), DARK
        )
    for a, b in pairwise(sorted(axles)):
        at = x + turn * (a + b) / 2
        t.box((at - (b - a) * 0.22, at + (b - a) * 0.22), (-0.5, 0.5), (0.3, r + 0.2), DARK)


MEET = 0.05
"""How far the middle between two coupled cars lies past what each reaches: the scene leaves a tenth of a metre between them."""


def half_bogie(
    t: Train,
    x: float,
    way: int,
    axle: float,
    r: float,
    paint: Paint,
    top: float = 0.82,
    dip: float = 0.5,
    low: float = 0.34,
    end: float = 0.36,
    y: float = 1.0,
    thick: float = 0.11,
    box: float = 0.13,
    air: bool = True,
) -> None:
    """Half of a bogie two cars share, about the middle between them at x, under the car that lies `way` of it: its one axle `axle` from
    there, its half of the frame, a coil spring by the axlebox and one of the air springs the car rides on."""
    whole = truck_frame((-axle, axle), top, dip, low, end)
    frame = []
    for (a, b), (c, d) in zip(whole, whole[1:] + whole[:1], strict=True):
        if a >= MEET:
            frame.append((a, b))
        if (a < MEET) != (c < MEET):
            frame.append((MEET, b + (d - b) * (MEET - a) / (c - a)))
    coils = [(axle - 0.4, low + 0.08, top - 0.04, 0.1)]
    bogie(t, x, (axle,), r, frame, paint, y, thick, box, coils=coils, bolster=0.0, flip=way < 0)
    with t.both_sides():
        t.box(sorted((x + way * MEET, x + way * 0.62)), (0.3, y), (dip - 0.06, top - 0.03), DARK)
        if air:
            at = (x + way * 0.36, y - 0.02, top - 0.03)
            shape = [(0, 0.2), (0.03, 0.27), (0.11, 0.3), (0.2, 0.27), (0.24, 0.2), (0.24, 0)]
            t.turned(at, (at[0], at[1], 9), shape, RUBBER, 18, caps=False)


BLOMBERG = [
    (1.98, 0.66), (1.98, 0.82), (1.86, 0.95), (1.62, 1.0), (0.72, 1.0), (0.6, 0.93), (-0.6, 0.93), (-0.72, 1.0), (-1.62, 1.0), (-1.86, 0.95),
    (-1.98, 0.82), (-1.98, 0.66), (-1.66, 0.62), (-1.6, 0.36), (-1.14, 0.36), (-1.06, 0.62), (-0.86, 0.56), (-0.78, 0.42), (0.78, 0.42),
    (0.86, 0.56), (1.06, 0.62), (1.14, 0.36), (1.6, 0.36), (1.66, 0.62),
]  # fmt: skip


def blomberg(t: Train, x: float, paint: Paint) -> None:
    """General Motors' two-axle bogie: its frame arched over the axleboxes, and between them the swing hanger over leaf springs."""
    bogie(t, x, (-1.372, 1.372), 0.508, BLOMBERG, paint, y=1.0, thick=0.12, box=0.17, out=0.17, coils=[(u, 0.42, 0.62, 0.1) for u in (-1.62, -1.12, 1.12, 1.62)],
          plates=[[(-0.92, 0.9), (0.92, 0.9), (0.78, 0.7), (0.5, 0.4), (-0.5, 0.4), (-0.78, 0.7)]], cylinders=[(0.95, 1.0, 1), (-0.95, 1.0, -1)])  # fmt: skip
    with t.both_sides():
        for u in (-0.7, 0.7):
            t.box(
                (x + u - 0.05, x + u + 0.05), (1.14, 1.24), (0.42, 0.98), paint.shaded(1.15), 0.01
            )
        with t.fine():
            for k in range(6):
                t.box(
                    (x - 0.44 + 0.03 * k, x + 0.44 - 0.03 * k),
                    (1.16, 1.21),
                    (0.46 + 0.035 * k, 0.485 + 0.035 * k),
                    IRON,
                )


def tank(
    t: Train,
    x: tuple[float, float],
    half: float,
    z: tuple[float, float],
    paint: Paint,
    r: float = 0.12,
    straps: int = 2,
) -> None:
    """A fuel tank or a box slung under a frame, its edges rounded, with straps, a filler and a gauge."""
    ring = rect(-half, half, *z, min(r, (z[1] - z[0]) * 0.45), 4)
    t.loft([[(at, y, h) for y, h in ring] for at in x], paint)
    with t.fine(), t.both_sides():
        for k in range(straps):
            at = x[0] + (x[1] - x[0]) * (k + 0.5) / straps
            t.box((at - 0.03, at + 0.03), (half, half + 0.008), (z[0] + r, z[1]), paint.shaded(0.8))
        at = x[0] + 0.35 * (x[1] - x[0])
        t.turned(
            (at, half - 0.01, z[1] - 0.16),
            (at, 9, z[1] - 0.16),
            [(0, 0.06), (0.05, 0.06), (0.06, 0.03), (0.06, 0)],
            IRON,
            12,
        )
        t.box((at + 0.2, at + 0.26), (half, half + 0.015), (z[0] + 0.2, z[1] - 0.08), WHITE)


# Ends


def knuckle(
    t: Train, x: float, z: float, way: int, paint: Paint = IRON, plate: Paint | None = None
) -> None:
    """An American coupler out of an end at x, with its lifting bar."""
    shape = [
        (0.0, -0.09), (0.24, -0.09), (0.33, -0.16), (0.5, -0.17), (0.54, -0.1), (0.44, -0.06), (0.41, 0.02), (0.47, 0.06),
        (0.55, 0.05), (0.57, 0.13), (0.45, 0.19), (0.3, 0.16), (0.24, 0.09), (0.0, 0.09),
    ]  # fmt: skip
    t.sheet(
        "top",
        [(x + way * u, way * v) for u, v in rounded(shape, 0.02, 2)],
        (z - 0.13, z + 0.13),
        paint,
        bevel=0.012,
    )
    t.box((x - way * 0.02, x + way * 0.03), (-0.24, 0.24), (z - 0.2, z + 0.2), plate or paint, 0.01)
    with t.fine():
        t.pipe(
            [
                (x + way * 0.06, -1.15, z + 0.02),
                (x + way * 0.06, -1.0, z + 0.2),
                (x + way * 0.1, 0.05, z + 0.24),
                (x + way * 0.42, 0.06, z + 0.15),
            ],
            0.014,
            paint,
            6,
        )


def hoses(
    t: Train,
    x: float,
    z: float,
    way: int,
    ys: Sequence[float],
    drop: float = 0.42,
    paint: Paint = RUBBER,
) -> None:
    """Brake hoses hanging from an end."""
    with t.fine():
        for y in ys:
            line = [
                (x, y, z),
                (x + way * 0.1, y, z - 0.02),
                (x + way * 0.17, y * 0.98, z - drop * 0.55),
                (x + way * 0.12, y * 0.94, z - drop),
            ]
            t.pipe(curved(line, 4), 0.022, paint, 8, 0.0)
            t.tube(
                (x + way * 0.12, y * 0.94, z - drop),
                (x + way * 0.12, y * 0.94, z - drop - 0.07),
                0.034,
                IRON,
                8,
            )


def lamp(
    t: Train,
    at: Point,
    way: Point,
    r: float,
    case: Paint = CHROME,
    lens: Paint = LENS,
    deep: float = 0.05,
    proud: float = 0.03,
) -> None:
    """A headlight or a tail light: its rim, a bright bowl behind it and a lens."""
    foot, out = Vector(at), Vector(way).normalized()
    t.turned(
        foot,
        foot + out,
        [(-deep, r * 1.14), (proud, r * 1.14), (proud + 0.012, r * 1.04), (proud, r * 0.97)],
        case,
        20,
        caps=False,
    )
    t.turned(
        foot,
        foot + out,
        [(proud - 0.012, r * 0.98), (proud + 0.006, r * 0.6), (proud + 0.012, 0)],
        lens,
        20,
        caps=False,
    )


def big_lamp(
    t: Train,
    at: Point,
    way: Point,
    r: float,
    case: Paint,
    rim: Paint = CHROME,
    deep: float = 0.2,
    red: bool = True,
) -> None:
    """A headlight in a drum: `at` is the middle of its rim. Up close one sees its catches, the bowl, the bulb and, in a corner of it,
    the red lamp for the back of a train."""
    face, out = Vector(at), Vector(way).normalized()
    up = Vector((0, 0, 1))
    across = up.cross(out).normalized()
    t.turned(
        face,
        face + out,
        [(-deep, r * 0.9), (-deep * 0.8, r * 1.08), (-0.02, r * 1.08), (-0.012, r)],
        case,
        28,
        caps=False,
    )
    t.turned(
        face,
        face + out,
        [(-0.03, r * 1.02), (0.0, r * 1.02), (0.01, r * 0.96), (0.0, r * 0.84)],
        rim,
        28,
        caps=False,
    )
    t.turned(
        face,
        face + out,
        [(0.0, r * 0.85), (-0.05, r * 0.68), (-0.1, r * 0.4), (-0.12, 0.0)],
        CHROME,
        24,
        caps=False,
    )
    t.ball(face - out * 0.05 + up * r * 0.12, r * 0.17, LENS, 10)
    if red:
        foot = face - out * 0.06 - up * r * 0.42
        t.turned(
            foot,
            foot + out,
            [(0.0, r * 0.24), (0.05, r * 0.24), (0.065, r * 0.14), (0.07, 0.0)],
            TAIL,
            14,
            caps=False,
        )
    with t.fine():
        for turn in (45, 135, 225, 315):
            u, v = math.cos(math.radians(turn)) * r * 1.09, math.sin(math.radians(turn)) * r * 1.09
            spot = face + across * u + up * v
            t.tube(spot - out * 0.04, spot + out * 0.012, 0.012, IRON, 6)


def plate_buffer(
    t: Train,
    x: float,
    y: float,
    z: float,
    way: int,
    paint: Paint = IRON,
    reach: float = 0.62,
    half: tuple[float, float] = (0.225, 0.175),
) -> None:
    """A buffer with an oblong head, as newer stock has: its foot with four bolts, the sleeve, the plunger and the head."""
    t.box(sorted((x, x + way * 0.04)), (y - 0.2, y + 0.2), (z - 0.2, z + 0.2), paint, 0.02)
    t.turned(
        (x, y, z),
        (x + way, y, z),
        [
            (0.03, 0.17),
            (0.1, 0.15),
            (reach * 0.62, 0.14),
            (reach * 0.62, 0.105),
            (reach - 0.04, 0.105),
        ],
        paint,
        24,
        caps=False,
    )
    head = rounded(
        [
            (y - half[0], z - half[1]),
            (y + half[0], z - half[1]),
            (y + half[0], z + half[1]),
            (y - half[0], z + half[1]),
        ],
        0.07,
        4,
    )
    t.sheet("front", head, sorted((x + way * (reach - 0.05), x + way * reach)), paint, bevel=0.012)
    with t.fine():
        for u in (-0.16, 0.16):
            for v in (-0.16, 0.16):
                t.tube(
                    (x + way * 0.03, y + u, z + v), (x + way * 0.062, y + u, z + v), 0.02, STEEL, 6
                )


def horn(
    t: Train, at: Point, way: Point, long: float = 0.45, r: float = 0.075, paint: Paint = CHROME
) -> None:
    foot, out = Vector(at), Vector(way).normalized()
    shape = [
        (0, 0.03),
        (0.06, 0.03),
        (0.07, 0.015),
        (long * 0.6, r * 0.42),
        (long * 0.9, r * 0.75),
        (long, r),
        (long - 0.004, r * 0.86),
        (long * 0.7, r * 0.3),
    ]
    t.turned(foot, foot + out, shape, paint, 12, caps=False)


def bell(t: Train, at: Point, r: float = 0.14, paint: Paint | None = None) -> None:
    x, y, z = at
    brass = paint or Paint((196, 156, 74), "metal")
    t.turned(
        (x, y, z),
        (x, y, z + 1),
        [(0, r), (0.03, r * 0.86), (r * 0.9, r * 0.62), (r * 1.35, r * 0.4), (r * 1.5, 0)],
        brass,
        16,
    )


def stack(
    t: Train, x: float, y: float, z: float, tall: float, r: float, paint: Paint, long: float = 0.0
) -> None:
    """An exhaust: a round pipe, or an oblong one `long` along the train."""
    if long:
        ring = rect(x - long / 2, x + long / 2, y - r, y + r, r * 0.6, 3)
        t.sheet("top", ring, (z, z + tall), paint, [_inset(_anticlockwise(ring), 0.025)], bevel=0.0)
        t.sheet("top", ring, (z, z + tall * 0.4), DARK)
        return
    t.turned(
        (x, y, z),
        (x, y, z + 1),
        [(0, r), (tall, r), (tall, r * 0.8), (tall * 0.4, r * 0.8), (tall * 0.4, 0)],
        paint,
        18,
        caps=False,
    )


def fan(
    t: Train,
    x: float,
    y: float,
    z: float,
    r: float,
    paint: Paint,
    tall: float = 0.08,
    blades: int = 8,
    rings: int = 3,
    blade: Paint | None = None,
) -> None:
    """A cooling fan in the roof: its ring, its blades in the dark and, up close, the guard over them."""
    up = (x, y, z + 1)
    t.turned(
        (x, y, z),
        up,
        [
            (-0.02, r * 1.06),
            (tall, r * 1.06),
            (tall + 0.008, r * 1.02),
            (tall, r * 0.97),
            (tall * 0.3, r * 0.97),
        ],
        paint,
        28,
        caps=False,
    )
    t.turned((x, y, z), up, [(tall * 0.3, r * 0.98), (tall * 0.3 + 0.001, 0)], DARK, 28, caps=False)
    colour = blade or paint.towards(DARK, 0.45)
    for k in range(blades):
        a, b = math.tau * k / blades, math.tau * (k + 0.55) / blades
        low, high = z + tall * 0.42, z + tall * 0.68
        corners = [
            (x + 0.2 * r * math.cos(a), y + 0.2 * r * math.sin(a), low),
            (x + 0.93 * r * math.cos(a), y + 0.93 * r * math.sin(a), low),
            (x + 0.93 * r * math.cos(b), y + 0.93 * r * math.sin(b), high),
            (x + 0.2 * r * math.cos(b), y + 0.2 * r * math.sin(b), high),
        ]
        t.face(corners, colour, (0, 0, 1))
    t.turned(
        (x, y, z),
        up,
        [(tall * 0.4, r * 0.24), (tall * 0.95, r * 0.24), (tall, 0)],
        paint,
        14,
        caps=False,
    )
    with t.fine():
        for k in range(1, rings + 1):
            ring = 0.24 * r + (0.97 - 0.24) * r * k / (rings + 1)
            t.turned(
                (x, y, z + tall),
                (x, y, z + tall + 1),
                circle(0.0, ring, 0.007, 4),
                paint,
                24,
                closed=True,
            )
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            t.tube(
                (x + 0.2 * r * math.cos(a), y + 0.2 * r * math.sin(a), z + tall),
                (x + r * math.cos(a), y + r * math.sin(a), z + tall),
                0.007,
                paint,
                4,
            )


# Fittings


def louvre(
    t: Train,
    face: str,
    at: float,
    u: tuple[float, float],
    v: tuple[float, float],
    paint: Paint,
    n: int = 8,
    upright: bool = False,
    frame: Paint | None = None,
    behind: Paint = DARK,
    share: float = 0.5,
    deep: float = 0.03,
) -> None:
    """A grille on a flat face ("left", "right", "front", "back" or "top") that stands at `at`: slats over the dark, up close one by
    one and from afar all in one tone, `share` of the slats' paint."""
    plane = "side" if face in ("left", "right") else "top" if face == "top" else "front"
    way = 1 if face in ("left", "front", "top") else -1

    def put(a: float, b: float, w: float) -> Vector:
        return _solid(plane, a, b) + WAYS[plane] * (at + way * w)

    out = WAYS[plane] * way
    ring = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]
    t.face([put(*p, 0.002) for p in ring], paint.towards(behind, 1 - share), out)
    with t.fine():
        t.face([put(*p, 0.004) for p in ring], behind, out)
        run = u if upright else v
        step = (run[1] - run[0]) / n
        lip, slat = min(deep, 0.3 * step + 0.004), paint.shaded(0.88)
        for k in range(n):
            a, b = run[0] + (k + 0.1) * step, run[0] + (k + 0.62) * step
            for (p, w0), (q, w1) in (((a, 0.004), (a, lip)), ((a, lip), (b, 0.008))):
                line = [(p, w0), (q, w1)]
                corners = []
                for (c, w), ends in zip(
                    line, (v if upright else u, (v if upright else u)[::-1]), strict=True
                ):
                    corners += [put(c, e, w) if upright else put(e, c, w) for e in ends]
                t.face(
                    corners,
                    slat,
                    out
                    if w1 < w0
                    else out + (_solid(plane, -1, 0) if upright else _solid(plane, 0, -1)) * 3,
                )
        if frame:
            plate = _anticlockwise(ring)
            low, high = sorted((at + way * 0.0, at + way * (deep + 0.012)))
            t.sheet(plane, _inset(plate, -0.035), (low, high), frame, [plate], bevel=0.0)


def up_shield(h: Hull, face: str, at: tuple[float, float], tall: float) -> None:
    """The Union Pacific's shield on a side: its name on blue over red and white stripes."""
    u, v = at
    s = 1 if face in ("left", "front") else -1
    half = tall * 0.42
    shape = [
        (-1, 0.34),
        (-0.92, 0.46),
        (-0.55, 0.42),
        (-0.28, 0.5),
        (0.28, 0.5),
        (0.55, 0.42),
        (0.92, 0.46),
        (1, 0.34),
        (0.94, 0.1),
        (1, -0.18),
        (0.82, -0.38),
        (0.4, -0.46),
        (0, -0.54),
        (-0.4, -0.46),
        (-0.82, -0.38),
        (-1, -0.18),
        (-0.94, 0.1),
    ]
    lay = [(u + a * half, v + b * tall) for a, b in shape]
    plane = "side" if face in ("left", "right") else "front"
    big = _inset(_anticlockwise(lay), -tall * 0.03)
    h.mark(plane, big, Paint((236, 238, 240)), s)
    h.mark(plane, lay, Paint((236, 238, 240)), s)
    for k in range(6):
        a = u - half * 0.86 + k * half * 0.315
        foot = v - tall * (0.5 - 0.16 * abs((k - 2.5) / 2.5) ** 1.5)
        h.lay(
            plane,
            [
                (a, foot),
                (a + half * 0.17, foot),
                (a + half * 0.17, v + 0.06 * tall),
                (a, v + 0.06 * tall),
            ],
            Paint((206, 40, 38)),
            s,
            0.002,
        )
    top = [p for p in lay if p[1] > v + 0.06 * tall]
    top = [
        (u - half * 0.955, v + 0.07 * tall),
        *sorted(top, key=lambda p: p[0]),
        (u + half * 0.955, v + 0.07 * tall),
    ]
    h.mark(plane, top, Paint((36, 92, 168)), s)
    for words, up in (("UNION", 0.34), ("PACIFIC", 0.24), ("RAILROAD", 0.14)):
        h.letter(
            words,
            face,
            (u, v + up * tall),
            tall * 0.065,
            WHITE,
            "narrow",
            half * (1.0 if words == "UNION" else 1.5),
            0.004,
        )


def flutes(
    t: Train,
    s: int,
    y: float,
    spans: Sequence[tuple[float, float]],
    z: tuple[float, float],
    n: int,
    paint: Paint,
    deep: float = 0.014,
) -> None:
    """The ribs along a stainless steel side, up close, from one x to another of each span."""
    step = (z[1] - z[0]) / n
    with t.fine():
        for a, b in spans:
            for k in range(n):
                low, mid, high = (
                    z[0] + (k + 0.1) * step,
                    z[0] + (k + 0.5) * step,
                    z[0] + (k + 0.9) * step,
                )
                for (h0, w0), (h1, w1) in (
                    ((low, 0.001), (mid, deep)),
                    ((mid, deep), (high, 0.001)),
                ):
                    t.face(
                        [
                            (a, s * (y + w0), h0),
                            (b, s * (y + w0), h0),
                            (b, s * (y + w1), h1),
                            (a, s * (y + w1), h1),
                        ],
                        paint,
                        (0, s, 0),
                    )


def rail(
    t: Train,
    points: Sequence[Point],
    paint: Paint,
    posts: Sequence[tuple[Point, Point]] = (),
    r: float = 0.018,
    bend: float | None = None,
) -> None:
    """A handrail or a railing up close: a pipe through some points on straight posts."""
    with t.fine():
        t.pipe(points, r, paint, 8, 0.08 if bend is None else bend)
        for foot, head in posts:
            t.tube(foot, head, r * 0.95, paint, 6)


def railing(
    t: Train,
    line: Sequence[tuple[float, float]],
    z: float,
    tall: float,
    paint: Paint,
    apart: float = 1.5,
    r: float = 0.019,
    middle: bool = False,
    ends: bool = True,
) -> None:
    """A deck's railing over a line of (x, y) points: a rail `tall` over the deck at z on posts, with a second one halfway up if said,
    bent down to the deck at both ends."""
    spots = [Vector((*p, z)) for p in line]
    with t.fine():
        top = [p + Vector((0, 0, tall)) for p in spots]
        t.pipe([spots[0], *top, spots[-1]] if ends else top, r, paint, 8, 0.1)
        if middle:
            t.pipe([p + Vector((0, 0, tall * 0.52)) for p in spots], r * 0.8, paint, 6, 0.06)
        for a, b in pairwise(spots):
            n = max(1, round((b - a).length / apart))
            for k in range(1 if ends else 0, n):
                p = a.lerp(b, k / n)
                t.tube(p, p + Vector((0, 0, tall)), r * 0.95, paint, 6)
        for p in spots[1:-1]:
            t.tube(p, p + Vector((0, 0, tall)), r * 0.95, paint, 6)


def hood_doors(
    h: Hull,
    y: float,
    xs: Sequence[float],
    z: tuple[float, float],
    handle: Paint = IRON,
    side: int = 0,
) -> None:
    """A row of engine room doors from one x to the next along a hood whose sides stand y out: gaps, hinges and latches."""
    for a, b in pairwise(xs):
        h.seam("side", rect(a + 0.012, b - 0.012, *z, 0.025, 2), side, 0.012, closed=True)
        for s in (1, -1) if side == 0 else (side,):
            with h.t.fine():
                latch = (sum(z) / 2 - 0.08, sum(z) / 2 + 0.08)
                h.t.box((b - 0.07, b - 0.04), sorted((s * y, s * (y + 0.03))), latch, handle)
                for v in (z[0] + 0.16, z[1] - 0.16):
                    h.t.box(
                        (a, a + 0.05),
                        sorted((s * y, s * (y + 0.018))),
                        (v - 0.03, v + 0.03),
                        handle,
                    )


def pilot(
    t: Train,
    x: float,
    way: int,
    half: float,
    z: tuple[float, float],
    paint: Paint,
    plough: bool = True,
) -> None:
    """An American diesel's end plate at x with its coupler's pocket, and a plough under it."""
    t.box(sorted((x, x - way * 0.07)), (-half, half), z, paint, 0.01)
    if plough:
        h = Hull(t)
        rows = []
        for v, reach in ((0.12, 0.3), (0.35, 0.2), (0.66, 0.05)):
            row = [
                (0.02, -0.96),
                (reach * 0.6, -0.5),
                (reach, 0.0),
                (reach * 0.6, 0.5),
                (0.02, 0.96),
            ]
            rows.append([(x + way * u, half * w, v) for u, w in row])
        h.grid(rows, paint, (x - way, 0, 0.4))
        h.close()


def grab(
    t: Train,
    x: float,
    y: float,
    z: tuple[float, float],
    paint: Paint,
    out: float = 0.06,
    r: float = 0.014,
) -> None:
    """An upright grab rail beside a door, on the side y lies on."""
    s = 1 if y > 0 else -1
    rail(
        t,
        [(x, y, z[0]), (x, y + s * out, z[0]), (x, y + s * out, z[1]), (x, y, z[1])],
        paint,
        r=r,
        bend=0.04,
    )


def steps(
    t: Train,
    x: float,
    y: float,
    zs: Sequence[float],
    paint: Paint,
    long: float = 0.5,
    deep: float = 0.2,
    hung: float | None = None,
) -> None:
    """Steps one under another on the side y lies on, `deep` into it, hung from a height by two straps."""
    s = 1 if y > 0 else -1
    for z in zs:
        t.box((x - long / 2, x + long / 2), (y - s * deep, y), (z - 0.03, z), paint, 0.006)
    if hung is not None:
        for at in (x - long / 2 - 0.012, x + long / 2):
            t.box((at, at + 0.012), (y - s * deep, y), (min(zs) - 0.03, hung), paint)


def wiper(t: Train, foot: Point, tip: Point, out: Point, paint: Paint = RUBBER) -> None:
    lift = Vector(out).normalized() * 0.03
    a, b = Vector(foot) + lift, Vector(tip) + lift
    with t.fine():
        t.tube(Vector(foot), a, 0.014, paint, 6)
        t.tube(a, b, 0.008, paint, 5)
        way = (b - a).normalized().cross(Vector(out)).normalized() * 0.24
        t.tube(b - way, b + way, 0.009, paint, 5)


def roof_box(
    t: Train,
    x: tuple[float, float],
    y: tuple[float, float],
    z: tuple[float, float],
    paint: Paint,
    slope: float = 0.08,
) -> None:
    """A low housing on a roof, its sides leaning in."""
    low = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0])]
    high = [
        (x[0] + slope, y[0] + slope, z[1]),
        (x[1] - slope, y[0] + slope, z[1]),
        (x[1] - slope, y[1] - slope, z[1]),
        (x[0] + slope, y[1] - slope, z[1]),
    ]
    t.loft([low, high], paint)


def gangway(
    t: Train,
    x: float,
    way: int,
    half: float,
    z: tuple[float, float],
    paint: Paint = BELLOWS,
    deep: float = 0.3,
    folds: int = 5,
) -> None:
    """The bellows between two cars, fold by fold."""
    ring = rect(-half, half, *z, 0.12, 3)
    small = _inset(_anticlockwise(ring), 0.05)
    sections = []
    for k in range(folds + 1):
        at = x + way * deep * k / folds
        sections.append([(at, y, h) for y, h in _anticlockwise(ring)])
        if k < folds:
            sections.append([(at + way * deep * 0.5 / folds, y, h) for y, h in small])
    t.loft(sections, paint)


def joint(
    t: Train,
    x: float,
    way: int,
    half: float,
    z: tuple[float, float],
    deep: float = 0.17,
    folds: int = 3,
    paint: Paint = BELLOWS,
) -> None:
    """The bellows from a body's end at x to where the next car's begin. Over the height of the couplings, where nothing is measured,
    they reach across the gap that the scene leaves between the two."""
    gangway(t, x, way, half, z, paint, deep, folds)
    end = x + way * deep
    over = sorted((end - way * 0.02, end + way * (MEET + 0.006)))
    t.box(over, (-half, half), (z[1] - 0.05, z[1]), paint)
    with t.both_sides():
        t.box(over, (half - 0.05, half), (1.31, z[1] - 0.03), paint)


def about_face(t: Train) -> Train:
    """Turns a car round, to face the other way."""
    t.faces = [([Vector((-p.x, -p.y, p.z)) for p in points], *rest) for points, *rest in t.faces]
    return t


def trailing(t: Train, red: bool = False) -> Train:
    """The leading car as the last one: turned round, its white lamps showing red and its red lenses dull, or, where it has red lamps of
    its own to light (`red`), those lit and the white ones out."""
    lit = Paint((226, 34, 28), "glass")
    out = []
    for corners, paint, fine in t.faces:
        if paint == LENS:
            paint = Paint((150, 146, 132), "glass") if red else lit
        elif paint.finish == "glass" and paint.rgb[0] > 150 and paint.rgb[1] < 60:
            paint = lit if red else Paint((96, 88, 84), "glass")
        out.append((corners, paint, fine))
    t.faces = out
    return about_face(t)


# Pantographs


def insulators(
    t: Train, spots: Sequence[tuple[float, float]], z: float, tall: float, paint: Paint
) -> None:
    for x, y in spots:
        step = tall / 3
        shape = []
        for k in range(3):
            shape += [
                (k * step, 0.035),
                (k * step + 0.01, 0.06),
                (k * step + step * 0.55, 0.045),
                (k * step + step * 0.6, 0.03),
            ]
        t.turned((x, y, z), (x, y, z + 1), shape, paint, 10, caps=False)


def shoe(t: Train, x: float, z: float, half: float, paint: Paint, apart: float = 0.3) -> None:
    """The head of a pantograph: two strips across the track, their horns bent down."""
    for s in (-1, 1):
        at = x + s * apart / 2
        line = [
            (at, -half, z - 0.2),
            (at, -half + 0.1, z - 0.06),
            (at, -half + 0.28, z),
            (at, half - 0.28, z),
            (at, half - 0.1, z - 0.06),
            (at, half, z - 0.2),
        ]
        t.bar(line, 0.05, 0.03, paint)
    with t.fine():
        for y in (-half * 0.5, half * 0.5):
            t.tube((x - apart / 2, y, z - 0.03), (x + apart / 2, y, z - 0.03), 0.014, paint, 6)


def diamond_pan(
    t: Train,
    x: float,
    z: float,
    up: float,
    paint: Paint,
    half: float = 0.62,
    long: float = 0.75,
    head: float = 0.95,
    brown: Paint = CLAY,
) -> None:
    """A pantograph of four arms on its frame, its head `up` over its foot at z."""
    insulators(
        t, [(x + a * long * 0.7, b * half) for a in (-1, 1) for b in (-1, 1)], z, 0.18, brown
    )
    foot = z + 0.22
    for s in (-1, 1):
        t.bar(
            [(x - long * 0.8, s * half, foot), (x + long * 0.8, s * half, foot)], 0.06, 0.05, paint
        )
        t.bar(
            [(x + s * long * 0.7, -half, foot), (x + s * long * 0.7, half, foot)], 0.06, 0.05, paint
        )
    knee, top = foot + (up - 0.22) * 0.5, z + up
    for a in (-1, 1):
        for b in (-1, 1):
            t.tube(
                (x + a * long * 0.28, b * half * 0.92, foot + 0.04),
                (x + a * long, b * half * 0.8, knee),
                0.022,
                paint,
                8,
            )
            t.tube(
                (x + a * long, b * half * 0.8, knee),
                (x + a * 0.06, b * half * 0.42, top - 0.04),
                0.018,
                paint,
                8,
            )
        t.tube((x + a * long, -half * 0.8, knee), (x + a * long, half * 0.8, knee), 0.018, paint, 8)
        t.tube(
            (x + a * long * 0.28, -half * 0.92, foot + 0.04),
            (x + a * long * 0.28, half * 0.92, foot + 0.04),
            0.03,
            paint,
            8,
        )
        with t.fine():
            t.tube(
                (x + a * long, -half * 0.8, knee),
                (x + a * 0.06, half * 0.42, top - 0.04),
                0.01,
                paint,
                6,
            )
    t.tube((x, -half * 0.45, top - 0.04), (x, half * 0.45, top - 0.04), 0.02, paint, 8)
    shoe(t, x, top, head, paint)


def arm_pan(
    t: Train,
    x: float,
    z: float,
    up: float,
    way: int,
    paint: Paint,
    long: float = 1.5,
    head: float = 0.95,
    brown: Paint = CLAY,
    arm: Paint | None = None,
) -> None:
    """A pantograph of one arm, its knee towards `way`, its head `up` over its foot at z."""
    metal = arm or paint
    insulators(
        t, [(x - way * 0.1, -0.45), (x - way * 0.1, 0.45), (x + way * 0.75, 0.0)], z, 0.2, brown
    )
    foot = z + 0.24
    t.bar([(x - way * 0.15, -0.5, foot), (x - way * 0.15, 0.5, foot)], 0.1, 0.07, paint)
    t.bar([(x - way * 0.15, -0.3, foot), (x + way * 0.8, 0.0, foot)], 0.07, 0.06, paint)
    t.bar([(x - way * 0.15, 0.3, foot), (x + way * 0.8, 0.0, foot)], 0.07, 0.06, paint)
    hinge = Vector((x - way * 0.1, 0, foot + 0.08))
    top = Vector((x - way * 0.1, 0, z + up))
    knee = Vector((x + way * long * 0.85, 0, foot + 0.08 + (up - 0.32) * 0.42))
    t.tube(hinge, knee, 0.045, metal, 10)
    t.tube(knee, top - Vector((0, 0, 0.06)), 0.032, metal, 10)
    t.tube(hinge - Vector((0, 0.3, 0)), hinge + Vector((0, 0.3, 0)), 0.05, paint, 10)
    t.tube(knee - Vector((0, 0.12, 0)), knee + Vector((0, 0.12, 0)), 0.045, metal, 10)
    with t.fine():
        t.tube(
            hinge + Vector((way * 0.35, 0.0, -0.02)),
            knee + Vector((-way * 0.12, 0, -0.12)),
            0.014,
            paint,
            6,
        )
        t.tube(knee + Vector((-way * 0.1, 0, 0.12)), top - Vector((0, 0, 0.12)), 0.01, paint, 6)
        t.coil(
            hinge + Vector((0.0, 0.22, 0.02)),
            hinge + Vector((way * 0.6, 0.22, 0.02)),
            0.045,
            10,
            0.009,
            paint,
        )
    t.tube(top - Vector((0, 0.3, 0.06)), top + Vector((0, 0.3, -0.06)), 0.02, metal, 8)
    shoe(t, top.x, top.z, head, paint)


def vivid(t: Train, more: float = 1.14, dim: float = 0.92) -> None:
    """Makes paint a little deeper and dark paint darker, as the scene's film tones wash colours out."""
    out = []
    for corners, paint, fine in t.faces:
        if paint.finish in ("matte", "paint", "gloss"):
            grey = 0.3 * paint.rgb[0] + 0.59 * paint.rgb[1] + 0.11 * paint.rgb[2]
            light = dim + (1 - dim) * min(1.0, grey / 220)
            paint = paint._replace(
                rgb=tuple(
                    max(0.0, min(255.0, (grey + (c - grey) * more) * light)) for c in paint.rgb
                )
            )
        out.append((corners, paint, fine))
    t.faces = out


def finish(t: Train, quick: bool = False, more: float = 1.14, dust: float = 0.28) -> Train:
    """Deepens the paint for the scene's film tones, lays dust on the gear and leaves out what cannot be seen."""
    vivid(t, more)
    t.grime(dust, 1.0)
    if not quick:
        flatten(t)
        t.drop_hidden(20.0)
    return t


def save_all(makes: dict[str, Callable[[], Train]]) -> None:
    """Builds and saves the models asked for by name after the folder, or all of them."""
    asked = [name for name in REST[1:] if name in makes]
    for name, make in makes.items():
        if not asked or name in asked:
            make().save(name)
