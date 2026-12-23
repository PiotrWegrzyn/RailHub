"""What the trial's stations are built of besides `building_kit`: walls of lapped boards, shingles, sash windows, platforms
and yards, and what stands and who waits on them, in metres.

A `Station` is a `Building`, so its walls are drawn the same way, each as if it faced the viewer. What stands on a platform is
drawn about the origin with its front to the viewer, -y, and people, horses and carts look along x; `moved` puts them in place.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from itertools import pairwise

import bmesh
from building_kit import (
    BRASS,
    FOLIAGE,
    IRON,
    RED_BRICK,
    STONE,
    WHITE,
    Building,
    Hole,
    clipped,
    cuts,
    small,
)
from mathutils import Vector, noise
from train_kit import Outline, Paint, Point, grain, patches
from train_people import FAIR, GREY_HAIR, SILK_HAT, STRAW, Look, person

PLANK = Paint((170, 130, 76), "matte")
"""The boards of a platform, weathered by feet and rain."""
PLANK_EDGE = Paint((138, 100, 60), "matte")
UNDER = Paint((84, 62, 42), "matte")
GRAVEL = Paint((172, 148, 102), "matte")
MEADOW = Paint((84, 108, 43), "matte")
"""What worn ground fades into at its edges."""
BLIND = Paint((214, 196, 146), "glass")
TIN = Paint((184, 178, 164), "matte")
DEAL = Paint((186, 130, 72), "matte")
"""Fresh sawn boards, such as a crate's."""
STAVES = Paint((132, 80, 40), "matte")
HOOP = Paint((52, 50, 52), "matte")
RED_WHEEL = Paint((164, 40, 24), "matte")
BROWN_LEATHER = Paint((124, 62, 28), "matte")
HARNESS = Paint((46, 34, 28), "matte")
SACKING = Paint((188, 152, 88), "matte")
LAMPGLASS = Paint((255, 226, 150), "glass")
CREOSOTE = Paint((96, 66, 42), "matte")
INSULATOR = Paint((150, 206, 190), "glass")
ROPE = Paint((186, 156, 104), "matte")


GROOVE = 0.021
"""How far the shade of a joint between two boards reaches over each: enough for a pixel at any zoom that shows it."""


WORN = 0.045
"""The same for the planks of a platform, which lie flat before the viewer, their edges worn round."""


def across(points: Sequence[Vector]) -> float:
    """How wide a face is, about, across its longest side."""
    twice = sum(
        ((q - points[0]).cross(r - points[0]) for q, r in pairwise(points[1:])), Vector()
    ).length
    longest = max((q - p).length for p, q in zip(points, [*points[1:], points[0]], strict=True))
    return twice / longest if longest else 0.0


def between(
    low: float, high: float, gaps: Sequence[tuple[float, float]]
) -> list[tuple[float, float]]:
    """What is left of a run with some gaps taken out of it."""
    left, at = [], low
    for a, b in sorted(gaps):
        if a > at + 1e-6:
            left.append((at, min(a, high)))
        at = max(at, b)
        if at >= high:
            break
    if at < high - 1e-6:
        left.append((at, high))
    return left


class Station(Building):
    """A station: its house, its platform and its yard."""

    def __init__(self) -> None:
        super().__init__()
        self._sheets: list[Paint] = []

    @contextmanager
    def seen(self, least: float = 0.02) -> Iterator[None]:
        """What is drawn in here, though made for up close, shows from afar too, all but its smallest faces."""
        start = len(self.faces)
        yield
        self.faces[start:] = [
            (points, paint, across(points) < least) for points, paint, _ in self.faces[start:]
        ]

    def drop_hidden(self, low: float = 5.0) -> None:
        """As the kit's own, but keeps the sheets under the roofs, which show only through a crack between two patches."""
        paints = {id(paint) for paint in self._sheets}
        sheets = [face for face in self.faces if id(face[1]) in paints]
        super().drop_hidden(low)
        kept = {id(face) for face in self.faces}
        self.faces += [face for face in sheets if id(face) not in kept]

    # Walls of boards

    def weatherboards(
        self,
        outline: Outline,
        paint: Paint,
        holes: Sequence[Hole] = (),
        seed: int = 1,
        course: float = 0.2,
        proud: float = 0.022,
        spread: float = 0.045,
    ) -> None:
        """Boards nailed along a wall to a convex outline (x, z), each lapping the one below it and a shade of its own.

        From afar every board darkens towards its top, where the next one shades it, so the courses show with no line to
        break into dots. Up close come that shade itself, the butts of the boards and their nails.
        """
        rng = random.Random(seed)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        for row in range(math.ceil((high - low) / course - 1e-6)):
            z0, z1 = low + row * course, min(high, low + (row + 1) * course)
            x = left - rng.uniform(0.0, 2.8)
            while x < right - 1e-6:
                end = x + rng.uniform(2.4, 4.6)
                board = paint.varied(rng, spread)
                xs = [m for h in holes if h[2] < z1 and h[3] > z0 for m in h[:2]]
                zs = [m for h in holes if h[0] < end and h[1] > x for m in h[2:]]
                for c, d in pairwise(cuts(z0, z1, 1.0, zs)):
                    for a, b in pairwise(cuts(max(x, left), min(end, right), 1.2, xs)):
                        u, v = (a + b) / 2, (c + d) / 2
                        if any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes):
                            continue
                        piece = clipped([(a, c), (b, c), (b, d), (a, d)], outline)
                        if piece:
                            climb = [(v - z0) / course for _, v in piece]
                            corners = [
                                (u, -proud * (1 - t), v)
                                for (u, v), t in zip(piece, climb, strict=True)
                            ]
                            tints = tuple(1.05 - 0.2 * t * t for t in climb)
                            self.face(corners, board._replace(tints=tints), (0, -1, 0))
                if left < x < right and not any(
                    h[0] < x < h[1] and h[2] < (z0 + z1) / 2 < h[3] for h in holes
                ):
                    self._butt(x, z0, z1, proud, outline, paint, rng)
                x = end
            with self.fine():
                gaps = [h[:2] for h in holes if h[2] < z1 - 0.004 < h[3]]
                for a, b in between(left, right, gaps) if row else ():
                    shade = clipped(
                        [(a, z0 - 0.02), (b, z0 - 0.02), (b, z0), (a, z0)],
                        outline,
                    )
                    if shade and not any(
                        h[0] < (a + b) / 2 < h[1] and h[2] < z0 < h[3] for h in holes
                    ):
                        tints = tuple(0.84 - 0.46 * (v - z0 + 0.02) / 0.02 for _, v in shade)
                        with self.even():
                            self.face(
                                [(u, -0.0035, v) for u, v in shade],
                                paint._replace(tints=tints),
                                (0, -1, 0),
                            )

    def _butt(
        self,
        x: float,
        z0: float,
        z1: float,
        proud: float,
        outline: Outline,
        paint: Paint,
        rng: random.Random,
    ) -> None:
        """Where two boards of a course meet, with their nails."""
        if not clipped([(x - 0.03, z0), (x + 0.03, z0), (x + 0.03, z1), (x - 0.03, z1)], outline):
            return
        with self.fine(), self.even():
            line = [(x - 0.003, z0), (x + 0.003, z0), (x + 0.003, z1), (x - 0.003, z1)]
            corners = [(u, -proud * (1 - (v - z0) / (z1 - z0)) - 0.001, v) for u, v in line]
            self.face(corners, paint.shaded(0.42), (0, -1, 0))
            for side in (-0.028, 0.028):
                self._stud((x + side, -proud - 0.0012, z0 + 0.03), 0.005, paint.shaded(0.5), 4)

    def upright_boards(
        self,
        outline: Outline,
        paint: Paint,
        holes: Sequence[Hole] = (),
        seed: int = 1,
        wide: float = 0.14,
        spread: float = 0.06,
        batten: Paint | None = None,
        groove: float = 0.4,
    ) -> None:
        """Upright boards to a convex outline (x, z), each a shade of its own, with grooves between them up close or, given a
        paint for them, battens over their joints."""
        rng = random.Random(seed)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        low, high = min(p[1] for p in outline), max(p[1] for p in outline)
        n = max(1, round((right - left) / wide))
        joints = [left + (right - left) * k / n for k in range(n + 1)]
        for k, (x0, x1) in enumerate(pairwise(joints)):
            board = paint.varied(rng, spread)
            xs = [m for h in holes for m in h[:2]]
            zs = [m for h in holes if h[0] < x1 and h[1] > x0 for m in h[2:]]
            for a, b in pairwise(cuts(x0, x1, 9.0, xs)):
                for c, d in pairwise(cuts(low, high, 0.7, zs)):
                    u, v = (a + b) / 2, (c + d) / 2
                    if any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes):
                        continue
                    piece = clipped([(a, c), (b, c), (b, d), (a, d)], outline)
                    if not piece:
                        continue
                    self.face([(u, 0.0, v) for u, v in piece], board, (0, -1, 0))
                    for joint, inward in ((x0, 1), (x1, -1)) if batten is None else ():
                        if joint in (a, b) and left < joint < right:
                            u0, u1 = sorted((joint, joint + inward * GROOVE))
                            edge = clipped([(u0, c), (u1, c), (u1, d), (u0, d)], outline)
                            tints = tuple(
                                1 - (1 - groove) * (1 - abs(u - joint) / GROOVE) for u, _ in edge
                            )
                            if edge:
                                corners = [(u, -0.0012, v) for u, v in edge]
                                with self.fine():
                                    self.face(corners, board._replace(tints=tints), (0, -1, 0))
            if not k or batten is None:
                continue
            open_ = between(low, high, [h[2:] for h in holes if h[0] < x0 < h[1]])
            for c, d in open_:
                line = clipped(
                    [(x0 - 0.006, c), (x0 + 0.006, c), (x0 + 0.006, d), (x0 - 0.006, d)], outline
                )
                if not line:
                    continue
                foot, top = min(v for _, v in line), max(v for _, v in line)
                with self.slight(), self.faint(paint, 0.45):
                    self.box(
                        (x0 - 0.032, x0 + 0.032),
                        (-0.024, -0.002),
                        (foot, top),
                        batten.varied(rng, 0.05),
                    )

    @small
    def trim(
        self,
        x: tuple[float, float],
        z: tuple[float, float],
        paint: Paint,
        proud: float = 0.045,
        chamfer: float = 0.0,
    ) -> None:
        """A flat board nailed on a wall: a corner's, a frieze's, a belt's."""
        for a, b in pairwise(cuts(*x, 2.4)) if x[1] - x[0] > 3 else (x,):
            self.box((a, b), (-proud, 0.0), z, paint, chamfer, paint.shaded(1.1))

    # Openings

    def sash_window(
        self,
        x: float,
        z: float,
        wide: float,
        tall: float,
        rng: random.Random,
        frame: Paint = WHITE,
        sash: Paint | None = None,
        bars: tuple[int, int] = (1, 0),
        casing: float = 0.14,
        proud: float = 0.05,
        deep: float = 0.075,
        blind: Paint | None = BLIND,
        apron: bool = True,
        cap: bool = True,
    ) -> Hole:
        """A sash window from z up, centred at x, in a casing of boards under a drip cap: the lower sash slides up behind the
        upper one, `bars` across and along each, and a roller blind hangs as low as somebody left it. Gives back the opening
        for the wall round it."""
        sash = sash or frame
        x0, x1, top = x - wide / 2, x + wide / 2, z + tall
        meet = z + 0.5 * tall
        if casing:
            for a, b in ((x0 - casing, x0), (x1, x1 + casing)):
                self.trim((a, b), (z - 0.01, top), frame, proud)
            self.trim((x0 - casing, x1 + casing), (top, top + casing), frame.shaded(0.98), proud)
            if cap:
                lip = (x0 - casing - 0.05, x1 + casing + 0.05)
                self.sill(lip, top + casing + 0.05, proud + 0.05, frame, thick=0.05)
        for side, way in ((x0, 1), (x1, -1)):
            cheek = [(side, -proud, z), (side, deep, z), (side, deep, top), (side, -proud, top)]
            self.face(cheek, frame.shaded(0.8), (way, 0, 0))
        self._pane((x0, x1), (z, top), deep, None)
        if blind is not None:
            foot = top - tall * rng.choice((0.14, 0.2, 0.27, 0.33, 0.42))
            corners = [(x0, deep - 0.003, foot), (x1, deep - 0.003, foot)]
            self.face(
                [*corners, (x1, deep - 0.003, top), (x0, deep - 0.003, top)], blind, (0, -1, 0)
            )
            with self.fine():
                self._strip(
                    (x0, foot + 0.02), (x1, foot + 0.02), 0.04, blind.shaded(0.8), deep - 0.004
                )
                pull = [(x, foot), (x, foot - 0.09)]
                self._strip(*pull, 0.006, blind.shaded(0.6), deep - 0.004)
                self.ball((x, deep - 0.01, foot - 0.1), 0.012, blind.shaded(0.7), 6)
        stile = 0.05
        for (c, d), y in (((meet - 0.03, top), 0.005), ((z, meet + 0.03), 0.036)):
            for a, b in ((x0, x0 + stile), (x1 - stile, x1)):
                self.box((a, b), (y, deep), (c, d), sash)
            foot = 0.075 if c == z else 0.055
            self.box((x0 + stile, x1 - stile), (y, deep), (c, c + foot), sash)
            self.box((x0 + stile, x1 - stile), (y, deep), (d - 0.05, d), sash.shaded(0.94))
            ups, overs = bars
            with self.faint(Paint((60, 72, 84), "matte"), 0.35):
                for k in range(ups):
                    at = x0 + wide * (k + 1) / (ups + 1)
                    self.box(
                        (at - 0.014, at + 0.014), (y + 0.012, deep), (c + 0.05, d - 0.05), sash
                    )
                for k in range(overs):
                    at = c + (d - c) * (k + 1) / (overs + 1)
                    self.box(
                        (x0 + stile, x1 - stile), (y + 0.014, deep), (at - 0.014, at + 0.014), sash
                    )
        self.sill(
            (x0 - casing - 0.04, x1 + casing + 0.04), z + 0.004, proud + 0.07, frame, deep, 0.06
        )
        if apron and casing:
            self.trim(
                (x0 - casing + 0.02, x1 + casing - 0.02),
                (z - 0.16, z - 0.056),
                frame,
                proud - 0.012,
            )
        return x0 - casing / 2, x1 + casing / 2, z - 0.05, top + casing / 2

    def depot_door(
        self,
        x: float,
        z: float,
        wide: float,
        tall: float,
        light: float,
        paint: Paint,
        frame: Paint = WHITE,
        casing: float = 0.14,
        proud: float = 0.05,
        deep: float = 0.08,
        glazed: bool = True,
        cap: bool = True,
    ) -> Hole:
        """A panelled door under a light of two panes `light` high, in the same casing as the windows. `tall` counts both."""
        x0, x1, top = x - wide / 2, x + wide / 2, z + tall
        head = top - light if light else top
        for a, b in ((x0 - casing, x0), (x1, x1 + casing)):
            self.trim((a, b), (z, top), frame, proud)
        self.trim((x0 - casing, x1 + casing), (top, top + casing), frame.shaded(0.98), proud)
        if cap:
            lip = (x0 - casing - 0.05, x1 + casing + 0.05)
            self.sill(lip, top + casing + 0.05, proud + 0.05, frame, thick=0.05)
        for side, way in ((x0, 1), (x1, -1)):
            cheek = [(side, -proud, z), (side, deep, z), (side, deep, top), (side, -proud, top)]
            self.face(cheek, frame.shaded(0.78), (way, 0, 0))
        if light:
            self._pane((x0, x1), (head, top), deep - 0.01, None)
            self.box((x0, x1), (-0.01, deep), (head - 0.05, head + 0.05), frame)
            with self.faint(Paint((60, 72, 84), "matte"), 0.35):
                self.box((x - 0.018, x + 0.018), (deep - 0.03, deep), (head + 0.05, top), frame)
        leaf = [(x0, deep, z), (x1, deep, z), (x1, deep, head), (x0, deep, head)]
        self.face(leaf, paint, (0, -1, 0))
        high = head - z
        rows = ((z + 0.18, z + 0.42 * high), (z + 0.42 * high + 0.14, head - 0.17))
        for row, (c, d) in enumerate(rows):
            if glazed and row:
                self._pane((x0 + 0.14, x1 - 0.14), (c, d), deep - 0.003, None)
                with self.fine():
                    self._sash((x0 + 0.13, x1 - 0.13), (c, d), deep - 0.014, deep, paint, 0.022)
                    self.box((x - 0.014, x + 0.014), (deep - 0.012, deep), (c, d), paint)
                continue
            for a, b in ((x0 + 0.12, x - 0.05), (x + 0.05, x1 - 0.12)):
                self.box((a, b), (deep - 0.0012, deep), (c, d), paint.shaded(0.66))
                with self.fine():
                    raised = ((a + 0.035, b - 0.035), (deep - 0.014, deep), (c + 0.035, d - 0.035))
                    self.box(*raised, paint.shaded(1.06), 0.012, paint.shaded(1.3))
        self._knob(x1 - 0.07, deep, z + 0.46 * high)
        self.face(
            [
                (x0, -0.06, z + 0.012),
                (x1, -0.06, z + 0.012),
                (x1, deep, z + 0.012),
                (x0, deep, z + 0.012),
            ],
            PLANK_EDGE.shaded(0.85),
            (0, 0, 1),
        )
        return x0 - casing / 2, x1 + casing / 2, z, top + casing / 2

    def sliding_door(
        self,
        x: float,
        z: float,
        wide: float,
        tall: float,
        paint: Paint,
        brace: Paint,
        seed: int,
    ) -> None:
        """A freight room's door of upright boards, framed and braced with a Z, hung by two straps from a rail it slides on."""
        x0, x1, top = x - wide / 2, x + wide / 2, z + tall
        with self.moved(0, -0.085, 0):
            self.upright_boards(
                [(x0, z), (x1, z), (x1, top), (x0, top)], paint, seed=seed, wide=0.16
            )
        for side, way in ((x0, -1), (x1, 1)):
            edge = [(side, -0.085, z), (side, 0.0, z), (side, 0.0, top), (side, -0.085, top)]
            self.face(edge, paint.shaded(0.7), (way, 0, 0))
        self.face(
            [(x0, -0.085, top), (x1, -0.085, top), (x1, 0, top), (x0, 0, top)], paint, (0, 0, 1)
        )
        with self.slight(), self.moved(0, -0.085, 0):
            w, face = 0.15, 0.03
            for a, b in ((x0, x0 + w), (x1 - w, x1)):
                self.box((a, b), (-face, 0.0), (z, top), brace, 0.006, brace.shaded(1.15))
            for c, d in (
                (z, z + 0.19),
                (z + 0.5 * tall - 0.08, z + 0.5 * tall + 0.08),
                (top - 0.17, top),
            ):
                self.box((x0 + w, x1 - w), (-face, 0.0), (c, d), brace, 0.006, brace.shaded(1.15))
            for c, d in ((z + 0.19, z + 0.5 * tall - 0.08), (z + 0.5 * tall + 0.08, top - 0.17)):
                p, q = Vector((x0 + w, -face / 2, c + 0.06)), Vector((x1 - w, -face / 2, d - 0.06))
                self.bar([p, q], 0.13, face, brace, up=(0, -1, 0))
            for a in (x0 + 0.3, x1 - 0.3):
                self.box(
                    (a - 0.035, a + 0.035), (-face - 0.012, 0.0), (top - 0.34, top + 0.09), IRON
                )
                with self.fine():
                    self.turned(
                        (a, -0.02, top + 0.11),
                        (a, 0.05, top + 0.11),
                        [(0, 0.055), (0.05, 0.055)],
                        IRON,
                        10,
                    )
                    for v in (top - 0.28, top - 0.1):
                        self._stud((a, -face - 0.014, v), 0.014, IRON.shaded(1.7))
            self.box((x + 0.04, x + 0.1), (-0.075, -face), (z + 0.9, z + 1.18), IRON)
        self.trim((x0 - 0.1, x1 + 0.55 * wide), (top + 0.06, top + 0.12), IRON.shaded(1.2), 0.06)
        self.trim((x0 - 0.14, x1 + 0.6 * wide), (top + 0.12, top + 0.3), brace, 0.12)

    # Under and over the eaves

    def chimney(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: tuple[float, float],
        paint: Paint = RED_BRICK,
        cap: Paint = STONE,
        head: float = 0.42,
    ) -> None:
        """A stack of brick from z to z, corbelled out under a slab of stone."""
        neck = z[1] - head
        rings = (
            (z[0], neck, 0.0),
            (neck, neck + 0.09, 0.04),
            (neck + 0.09, z[1] - 0.1, 0.08),
            (z[1] - 0.1, z[1], 0.04),
        )
        for low, high, out in rings:
            self.box((x[0] - out, x[1] + out), (y[0] - out, y[1] + out), (low, high), paint)
        slab = ((x[0] - 0.16, x[1] + 0.16), (y[0] - 0.16, y[1] + 0.16), (z[1], z[1] + 0.13))
        self.box(*slab, cap, 0.02, cap.shaded(1.15))

    @small
    def stick_bracket(self, out: float, drop: float, paint: Paint, thick: float = 0.12) -> None:
        """A straight wooden bracket on a wall at the origin, holding up what stands `out` from it: a post on the wall, an arm
        and a strut between them, their edges planed off."""
        t, light = thick / 2, paint.shaded(1.25)
        self.box((-t, t), (-thick, 0.0), (-drop, 0.0), paint, 0.014, light)
        self.box((-t, t), (-out, -thick), (-thick, 0.0), paint, 0.014, light)
        foot, tip = Vector((0, -0.7 * thick, 0.12 - drop)), Vector((0, 0.12 - out, -0.8 * thick))
        self.bar([foot, tip], 0.86 * thick, 0.8 * thick, paint.shaded(0.95), up=(0, 1, 0))
        with self.fine():
            for side in (-1, 1):
                for y, z in (
                    (-0.5 * thick, -0.5 * thick),
                    (-0.5 * thick, 0.2 - drop),
                    (0.2 - out, -0.5 * thick),
                ):
                    spot = Vector((side * (t + 0.001), y, z))
                    self.turned(
                        spot,
                        spot + Vector((side, 0, 0)),
                        [(0, 0.018), (0.012, 0.012), (0.013, 0)],
                        IRON,
                        6,
                    )
            tail = [(-t, -thick, -drop), (t, -thick, -drop), (t, 0, -drop), (-t, 0, -drop)]
            self.face(tail, paint.shaded(0.6), (0, 0, -1))

    def shingles(
        self,
        outline: Outline,
        paint: Paint,
        seed: int,
        course: float = 0.22,
        lift: float = 0.026,
        spread: float = 0.17,
        wide: tuple[float, float] = (0.11, 0.26),
        notch: tuple[float, float, int] | None = None,
    ) -> None:
        """Split wooden shingles over a slope drawn flat to a convex outline, no two as wide or as weathered. A `notch` leaves
        the slope open from one x to another over so many of its first courses, as where a small gable stands in it.

        From afar they are patches of a few shingles lying flat, each darker up its slope, where the next course would shade
        it, so that no butt a fraction of a pixel high breaks into dots. Up close come single ones of other shades, lapping the
        course below, some with a foot that slipped a little, the gaps between them and the shade under each course.
        """
        rng = random.Random(seed)
        left, right = min(p[0] for p in outline), max(p[0] for p in outline)
        high = max(p[1] for p in outline)

        def tone() -> float:
            by = rng.gauss(0.0, 0.55) * spread
            if rng.random() < 0.07:
                by += rng.choice((-1.6, 1.3)) * spread
            return 1.0 + max(-2.4 * spread, min(2.2 * spread, by))

        rows = math.ceil(high / course - 1e-6)
        under = paint.shaded(0.8)
        self._sheets.append(under)
        marks = {rows, notch[2] if notch else rows, *range(0, rows, 6)}
        for r0, r1 in pairwise(sorted(marks)):
            for lo, hi in between(left, right, [notch[:2]] if notch and r0 < notch[2] else []):
                for c, d in pairwise(cuts(lo, hi, 1.6)):
                    b0, b1 = r0 * course, r1 * course
                    sheet = clipped([(c, b0), (d, b0), (d, b1), (c, b1)], outline)
                    if sheet:
                        self.face([(a, b, -0.02) for a, b in sheet], under, (0, 0, 1))
        for row in range(rows):
            b0, b1 = row * course, (row + 1) * course
            gaps = [notch[:2]] if notch and row < notch[2] else []
            for lo, hi in between(left, right, gaps):
                whole = clipped([(lo, b0), (hi, b0), (hi, b1), (lo, b1)], outline)
                if not whole:
                    continue
                foot = sorted(a for a, b in whole if b < b0 + 1e-6)
                for c, d in pairwise(cuts(foot[0], foot[-1], 0.8)) if len(foot) > 1 else ():
                    ends = [(c, -0.02), (d, -0.02), (d, lift), (c, lift)]
                    with self.even(), self.fine():
                        self.face([(a, b0, h) for a, h in ends], paint.shaded(0.6), (0, -1, 0))
                a = lo - rng.uniform(0.0, wide[1])
                run, start = [], lo
                while a < hi:
                    b = a + rng.uniform(*wide)
                    if b > lo:
                        run.append((max(a, lo), min(b, hi)))
                    if run and (len(run) >= rng.choice((1, 2, 3, 3, 4)) or b >= hi):
                        shade, end = tone(), min(b, hi)
                        piece = clipped([(start, b0), (end, b0), (end, b1), (start, b1)], outline)
                        self._course(piece, b0, course, 0.0, paint, lambda u, v, t=shade: t)
                        self._few_shingles(run, b0, course, lift, paint, outline, rng, shade, tone)
                        run, start = [], end
                    a = b
                for c, d in pairwise(cuts(lo, hi, 0.8)) if row else ():
                    with self.fine(), self.even():
                        under = [(c, b0 - 0.05), (d, b0 - 0.05), (d, b0), (c, b0)]
                        under = clipped(under, outline)
                        corners = [(u, v, 0.004 + lift * (b0 - v) / course) for u, v in under]
                        tints = tuple(0.74 - 0.42 * (1 - (b0 - v) / 0.05) for _, v in under)
                        if under:
                            self.face(corners, paint._replace(tints=tints), (0, 0, 1))

    def _few_shingles(
        self,
        run: Sequence[tuple[float, float]],
        b0: float,
        course: float,
        lift: float,
        paint: Paint,
        outline: Outline,
        rng: random.Random,
        shade: float,
        tone: Callable[[], float],
    ) -> None:
        """The single shingles of one patch, as they show up close."""
        with self.fine(), self.even():
            for a, b in run:
                slip = rng.uniform(0.0, 0.022) if rng.random() < 0.35 else 0.0
                own = tone() * 0.6 + shade * 0.4
                one = [(a, b0 - slip), (b, b0 - slip), (b, b0 + course), (a, b0 + course)]
                self._course(
                    clipped(one, outline), b0, course, lift, paint, lambda u, v, t=own: t, 0.0012
                )
                soft = min(0.036, 0.3 * (b - a))
                gap = [
                    (a, b0 - slip),
                    (a + soft, b0 - slip),
                    (a + soft, b0 + course),
                    (a, b0 + course),
                ]

                def deepen(
                    u: float, v: float, a: float = a, soft: float = soft, t: float = own
                ) -> float:
                    return t * (0.42 + 0.58 * min(1.0, (u - a) / soft))

                self._course(clipped(gap, outline), b0, course, lift, paint, deepen, 0.0024)

    @small
    def saddle(
        self, a: Point, b: Point, paint: Paint, pitch: float, seed: int, wide: float = 0.17
    ) -> None:
        """The two boards nailed along a ridge from a to b, in lengths."""
        rng = random.Random(seed)
        start, end = Vector(a), Vector(b)
        along = (end - start).normalized()
        side = along.cross(Vector((0, 0, 1)))
        n = max(1, round((end - start).length / 3.4))
        spots = [
            start.lerp(end, (k + (rng.uniform(-0.1, 0.1) if 0 < k < n else 0)) / n)
            for k in range(n + 1)
        ]
        for way in (-1, 1):
            down = (side * way - Vector((0, 0, pitch))).normalized()
            out = (side * way * pitch + Vector((0, 0, 1))).normalized()
            for p, q in pairwise(spots):
                board = paint.varied(rng, 0.09)
                top = [p + out * 0.03, q + out * 0.03]
                with self.tinted(grain(along, 0.16, rng.uniform(0, 90))):
                    for c, d in pairwise(cuts(0.0, 1.0, 0.25)):
                        u, v = top[0].lerp(top[1], c), top[0].lerp(top[1], d)
                        self.face([u, v, v + down * wide, u + down * wide], board, out)
                rim = [top[0] + down * wide, top[1] + down * wide]
                with self.fine():
                    butt = [*rim, rim[1] - out * 0.04, rim[0] - out * 0.04]
                    self.face(butt, board.shaded(0.7), down)
                    joint = [q + out * 0.031 - along * 0.005, q + out * 0.031 + along * 0.005]
                    if q != spots[-1]:
                        self.face(
                            [*joint, joint[1] + down * wide, joint[0] + down * wide],
                            paint.shaded(0.4),
                            out,
                        )

    # The platform and the ground behind it

    def plank_deck(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        z: float,
        seed: int,
        paint: Paint = PLANK,
        joist: float = 1.5,
        spread: float = 0.1,
    ) -> None:
        """A floor of planks laid across the platform, each a shade of its own and some in two lengths, with the gaps between
        them and their nails up close."""
        rng = random.Random(seed)
        joists = [y[0] + 0.12 + k * joist for k in range(math.ceil((y[1] - y[0] - 0.12) / joist))]
        joists.append(y[1] - 0.12)
        a = x[0]
        while a < x[1] - 1e-6:
            b = a + rng.uniform(0.19, 0.27)
            b = x[1] if x[1] - b < 0.12 else b
            marks = [y[0], y[1]]
            if len(joists) > 3 and rng.random() < 0.5:
                marks.insert(1, rng.choice(joists[1:-1]))
            for c, d in pairwise(marks):
                plank = paint.varied(rng, spread)
                if rng.random() < 0.08:
                    plank = plank.shaded(rng.choice((0.84, 1.13)))
                streaks = grain((0, 1, 0), 0.24, rng.uniform(0, 90))
                for p, q in pairwise(cuts(c, d, 0.55)):
                    with self.tinted(streaks):
                        self.face([(a, p, z), (b, p, z), (b, q, z), (a, q, z)], plank, (0, 0, 1))
                    for joint, inward in ((a, WORN), (b, -WORN)):
                        rim = [(joint, p), (joint + inward, p), (joint + inward, q), (joint, q)]
                        tints = [
                            streaks(Vector((*r, z))) * (0.5 if r[0] == joint else 1.0) for r in rim
                        ]
                        with self.fine():
                            corners = [(*r, z + 0.0012) for r in rim]
                            if inward < 0:
                                corners, tints = corners[::-1], tints[::-1]
                            self.face(corners, plank._replace(tints=tuple(tints)))
                with self.fine(), self.even():
                    if d < y[1]:
                        self._flat((a, b), (d - 0.009, d + 0.009), z + 0.0014, paint.shaded(0.55))
                    for v in joists:
                        if c - 1e-6 <= v <= d + 1e-6:
                            for u in (a + 0.05, b - 0.05):
                                near = min(max(v, c + 0.03), d - 0.03)
                                self._flat(
                                    (u - 0.005, u + 0.005),
                                    (near - 0.005, near + 0.005),
                                    z + 0.0016,
                                    plank.shaded(0.66),
                                )
                    for _ in range(rng.choice((0, 1, 1, 2))):
                        u, p = rng.uniform(a + 0.04, b - 0.04), rng.uniform(c + 0.1, d - 0.9)
                        run = rng.uniform(0.25, 0.8)
                        crack = [
                            (u, p),
                            (u + 0.004, p + 0.4 * run),
                            (u, p + run),
                            (u - 0.003, p + 0.5 * run),
                        ]
                        self.face(
                            [(s, t, z + 0.0013) for s, t in crack], plank.shaded(0.55), (0, 0, 1)
                        )
            a = b

    def _flat(self, x: tuple[float, float], y: tuple[float, float], z: float, paint: Paint) -> None:
        self.face(
            [(x[0], y[0], z), (x[1], y[0], z), (x[1], y[1], z), (x[0], y[1], z)], paint, (0, 0, 1)
        )

    def wooden_platform(
        self,
        x: tuple[float, float],
        y: tuple[float, float],
        high: float,
        seed: int,
        ramp: float = 2.2,
        rim: float = 0.3,
        paint: Paint = PLANK,
        edge: Paint = PLANK_EDGE,
        under: Paint = UNDER,
    ) -> None:
        """A platform of planks on posts from x to x along the track, y from its edge to its back, sloping down to the ground at
        both ends, with a beam along its edge and boards nailed upright under it."""
        rng = random.Random(seed)
        (x0, x1), (y0, y1) = x, y
        a, b = x0 + ramp, x1 - ramp
        self.plank_deck((a, b), (y0 + rim, y1), high, seed, paint)
        for k, (foot, top) in enumerate(((x0, a), (x1, b))):

            def slope(p: Vector, foot: float = foot, top: float = top) -> Point:
                share = (p.x - foot) / (top - foot)
                return (
                    p.x,
                    p.y,
                    p.z * max(share, 0.04) if p.z < 0.5 else p.z + (share - 1) * (high - 0.03),
                )

            with self.bent(slope):
                self.plank_deck(
                    tuple(sorted((foot, top))), (y0 + rim, y1), high, seed + 5 + k, paint
                )
                self.timber(
                    tuple(sorted((foot, top))), (y0, y0 + rim), (high - 0.1, high + 0.02), edge.varied(rng, 0.06),
                    0.014, 0.18, rng.uniform(0, 90), 0.5,
                )  # fmt: skip
        at = a
        while at < b - 1e-6:
            end = at + rng.uniform(3.4, 4.6)
            end = b if b - end < 1.5 else end
            self.timber(
                (at, end), (y0, y0 + rim), (high - 0.26, high + 0.02), edge.varied(rng, 0.07),
                0.016, 0.18, rng.uniform(0, 90), 0.5,
            )  # fmt: skip
            at = end
        for turn, out in ((0.0, -y0 - 0.07), (180.0, y1 - 0.02)):
            way = 1 if turn == 0.0 else -1
            shape = [(x0 + 0.3, 0.0), (x1 - 0.3, 0.0), (b, high - 0.1), (a, high - 0.1)]
            if way < 0:
                shape = [(-u, v) for u, v in shape][::-1]
            with self.on_wall(turn, out):
                self.upright_boards(
                    shape, under, seed=seed + 11, wide=0.27, spread=0.14, groove=0.3
                )

    def yard(
        self,
        inside: Callable[[float, float], float],
        x: tuple[float, float],
        y: tuple[float, float],
        seed: int,
        paint: Paint = GRAVEL,
        meadow: Paint = MEADOW,
        step: float = 0.45,
        z: float = 0.04,
        worn: Sequence[tuple[Sequence[tuple[float, float]], float]] = (),
    ) -> None:
        """Ground worn bare: gravel where `inside` gives more than nothing at a spot (x, y), the metres in from its edge, going
        over into the grass round it with no edge, trodden darker along the lines `worn`, each with a width. Nothing else may
        lie flat as high as it does, at `z`, nor may it be moved afterwards."""
        rng = random.Random(seed)
        move = Vector((seed * 1.7, seed * 3.1, 0.0))

        def bare(u: float, v: float) -> float:
            p = Vector((u, v, 0.0)) + move
            deep = inside(u, v) + 1.0 * noise.noise(p * 0.4) + 0.75 * noise.noise(p * 1.1)
            share = max(0.0, min(1.0, (deep + 0.45 + 0.35 * noise.noise(p * 2.9)) / 1.0))
            return share * share * (3 - 2 * share)

        def overgrown(p: Vector, way: Vector, rgb: tuple[float, ...]) -> tuple[float, ...]:
            if abs(p.z - z) > 1e-4 or way.z < 0.999:
                return rgb
            share, tone = bare(p.x, p.y), 1.0 + 0.1 * noise.noise(p * 1.7 + move)
            return tuple(
                g * tone + (c - g * tone) * share for c, g in zip(rgb, meadow.rgb, strict=True)
            )

        def tint(p: Vector) -> float:
            here = 1.0 + 0.1 * noise.noise(p * 0.5 + move) + 0.09 * noise.noise(p * 2.3 + move)
            for line, wide in worn:
                off = min(
                    off_line(Vector((p.x, p.y)), Vector(s), Vector(t)) for s, t in pairwise(line)
                )
                here -= 0.14 * max(0.0, 1.0 - (off / wide) ** 2)
            return here

        self._grime = overgrown
        nx, ny = math.ceil((x[1] - x[0]) / step), math.ceil((y[1] - y[0]) / step)
        spots = {
            (i, j): (
                x[0] + step * (i + rng.uniform(-0.33, 0.33)),
                y[0] + step * (j + rng.uniform(-0.33, 0.33)),
            )
            for i in range(nx + 1)
            for j in range(ny + 1)
        }
        with self.slight(), self.tinted(tint):
            for i in range(nx):
                for j in range(ny):
                    a, b, c, d = spots[i, j], spots[i + 1, j], spots[i + 1, j + 1], spots[i, j + 1]
                    for three in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                        shares = [bare(*p) for p in three]
                        rim = max(shares) - min(shares) > 0.12
                        for one in quartered(three) if rim else (three,):
                            if max(shares) > 0.08 and (
                                not rim or any(bare(*p) > 0.04 for p in one)
                            ):
                                self.face([(*p, z) for p in one], paint, (0, 0, 1))
        area = (x[1] - x[0]) * (y[1] - y[0])
        with self.slight():
            for k in range(round(area * 7.0)):
                u, v = rng.uniform(*x), rng.uniform(*y)
                share = bare(u, v)
                if rng.random() > share - 0.12:
                    continue
                stone = paint.shaded(
                    rng.choice((0.72, 0.8, 0.88, 1.1, 1.18)) * tint(Vector((u, v, z)))
                )
                if k % 2:
                    self._scrap((u, v, z + 0.004), rng.uniform(0.045, 0.1), stone, rng)
                else:
                    with self.fine():
                        self._pebble((u, v, z), rng.uniform(0.018, 0.045), stone, rng)
        with self.fine():
            for _ in range(round(area * 1.1)):
                u, v = rng.uniform(*x), rng.uniform(*y)
                if 0.12 < bare(u, v) < 0.85:
                    self.tufts([(u, v)], rng.randrange(1 << 30), rng.uniform(0.07, 0.16), meadow, z)

    def _scrap(self, at: Point, r: float, paint: Paint, rng: random.Random) -> None:
        """A flat scrap lying on the ground, such as a trodden stone, on five uneven sides."""
        turn = rng.uniform(0, math.tau)
        rim = [
            (
                at[0] + math.cos(turn + math.tau * k / 5) * r * w,
                at[1] + math.sin(turn + math.tau * k / 5) * r * w,
                at[2],
            )
            for k, w in enumerate([rng.uniform(0.7, 1.2) for _ in range(5)])
        ]
        self.face(rim, paint, (0, 0, 1))

    def _pebble(self, at: Point, r: float, paint: Paint, rng: random.Random) -> None:
        """A loose stone: a low peak on four or five sides."""
        n = rng.choice((4, 5))
        turn = rng.uniform(0, math.tau)
        foot = Vector(at)
        rim = [
            foot
            + Vector((math.cos(turn + math.tau * k / n), math.sin(turn + math.tau * k / n), 0))
            * r
            * rng.uniform(0.7, 1.2)
            for k in range(n)
        ]
        tip = foot + Vector(
            (rng.uniform(-0.3, 0.3) * r, rng.uniform(-0.3, 0.3) * r, rng.uniform(0.5, 0.9) * r)
        )
        for p, q in zip(rim, [*rim[1:], rim[0]], strict=True):
            self.face([p, q, tip], paint.varied(rng, 0.12), (p + q) / 2 - foot + Vector((0, 0, r)))

    @small
    def tufts(
        self,
        spots: Sequence[tuple[float, float]],
        seed: int,
        tall: float = 0.22,
        paint: Paint = MEADOW,
        z: float = 0.0,
    ) -> None:
        """Tufts of grass at some spots on the ground, up close only."""
        rng = random.Random(seed)
        with self.fine():
            for u, v in spots:
                for _ in range(rng.randint(5, 9)):
                    turn, lean = rng.uniform(0, math.tau), rng.uniform(0.1, 0.55)
                    foot = Vector((u + rng.uniform(-0.06, 0.06), v + rng.uniform(-0.06, 0.06), z))
                    high = tall * rng.uniform(0.5, 1.15)
                    tip = foot + Vector((math.cos(turn) * lean, math.sin(turn) * lean, 1.0)) * high
                    side = Vector((-math.sin(turn), math.cos(turn), 0)) * 0.012
                    blade = paint.shaded(rng.uniform(1.0, 1.7))
                    self.face(
                        [foot - side, foot + side, tip],
                        blade,
                        (math.cos(turn), math.sin(turn), 0.6),
                    )

    def foliage(
        self,
        at: Point,
        r: float,
        paint: Paint,
        rng: random.Random,
        grain: float,
        squash: float = 1.0,
        spread: float = 0.16,
        loose: int = 0,
    ) -> None:
        """A clump of leaves as on a layout's trees: a rough ball of flat scraps about `grain` across, each a shade of its own
        and darker below, with so many `loose` leaves standing out of it up close."""
        n = max(20, round(14.5 * r * r / grain**2))
        golden = math.pi * (3 - math.sqrt(5))
        middle, seed = (
            Vector(at),
            Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99))),
        )
        ways = []
        for k in range(n):
            up = 1 - 2 * (k + 0.5) / n
            flat = math.sqrt(1 - up * up)
            way = Vector((math.cos(golden * k) * flat, math.sin(golden * k) * flat, up))
            off = Vector([rng.gauss(0, 0.9) for _ in range(3)]) / math.sqrt(n)
            ways.append((way + off).normalized())
        ball = bmesh.new()
        for way in ways:
            ball.verts.new(way)
        bmesh.ops.convex_hull(ball, input=ball.verts)
        ball.verts.index_update()
        far = [
            r * (1 + 0.16 * noise.noise(way * 1.9 + seed) + rng.uniform(-0.5, 0.5) * grain / r)
            for way in ways
        ]
        spots = [
            middle + Vector((way.x, way.y, way.z * squash)) * f
            for way, f in zip(ways, far, strict=True)
        ]
        for face in ball.faces:
            three = [spots[v.index] for v in face.verts]
            way = sum((ways[v.index] for v in face.verts), Vector()) / 3
            light = 0.8 + 0.24 * way.z
            if rng.random() < 0.12:
                light *= rng.choice((0.78, 1.2))
            if min(p.z for p in three) > 0.0:
                self.face(three, paint.shaded(light * rng.uniform(1 - spread, 1 + spread)), way)
        ball.free()
        with self.fine(), self.slight():
            for _ in range(loose):
                k = rng.randrange(n)
                spot = spots[k] + ways[k] * rng.uniform(0.0, 0.3) * grain
                if spot.z > 0.02:
                    tone = (0.85 + 0.25 * ways[k].z) * rng.uniform(0.8, 1.35)
                    self.leaf(spot, 0.3 * grain, ways[k], paint.shaded(tone), rng)

    def bush(self, size: float, seed: int, paint: Paint = FOLIAGE) -> None:
        """A low round bush about the origin, `size` high."""
        rng = random.Random(seed)
        clumps = [(0.0, 0.0, 0.55 * size, 0.45 * size)]
        for k in range(6):
            turn = math.tau * k / 6 + rng.uniform(-0.3, 0.3)
            out = rng.uniform(0.32, 0.46) * size
            low = rng.uniform(0.24, 0.42) * size
            clumps.append(
                (out * math.cos(turn), out * math.sin(turn), low, rng.uniform(0.26, 0.36) * size)
            )
        for u, v, w, r in clumps:
            tone = paint.shaded(rng.uniform(0.9, 1.08))
            self.foliage((u, v, w), r, tone, rng, 0.11, 0.92, loose=70)

    def broadleaf(
        self,
        high: float,
        wide: float,
        seed: int,
        leaves: Paint,
        bark: Paint,
        grain_: float = 0.235,
    ) -> None:
        """A grown broadleaved tree about the origin: a forked trunk and a crown of clumps of leaves, lit above and dark below,
        its leaves in scraps about `grain_` across."""
        rng = random.Random(seed)
        fork = 0.3 * high
        with self.tinted(grain((0, 0, 1), 0.22, seed)):
            r = 0.028 * high
            flare = [(0.0, 1.7 * r), (0.05 * high, 1.15 * r), (fork, 0.95 * r)]
            self.turned((0, 0, 0), (0, 0, 1), flare, bark, 9, caps=False)
            for k in range(5):
                turn = math.tau * k / 5 + rng.uniform(-0.3, 0.3)
                out, up = 0.27 * wide * rng.uniform(0.7, 1.1), rng.uniform(0.5, 0.66) * high
                limb = [
                    (0, 0, 0.85 * fork),
                    (0.35 * out * math.cos(turn), 0.35 * out * math.sin(turn), 0.5 * (fork + up)),
                    (out * math.cos(turn), out * math.sin(turn), up),
                ]
                self.pipe(limb, 0.5 * r, bark, 7, 0.4)
        crown = Vector((0, 0, 0.63 * high))
        half, tall = 0.5 * wide, 0.37 * high
        clumps = [(crown, 0.62 * half)]
        rows = ((-0.62, 6, 0.6), (-0.12, 8, 0.8), (0.38, 7, 0.66), (0.78, 4, 0.34))
        for rise, n, out in rows:
            for k in range(n):
                turn = math.tau * (k + 0.5 * (n % 2)) / n + rng.uniform(-0.25, 0.25)
                far = out * half * rng.uniform(0.85, 1.08)
                at = crown + Vector(
                    (
                        far * math.cos(turn),
                        far * math.sin(turn),
                        rise * tall * rng.uniform(0.9, 1.1),
                    )
                )
                clumps.append((at, half * rng.uniform(0.27, 0.38)))
        for at, r in clumps:
            tone = 0.86 + 0.22 * max(-1.0, min(1.0, (at.z - crown.z) / tall))
            self.foliage(
                at, r, leaves.shaded(tone * rng.uniform(0.93, 1.07)), rng, grain_, 0.86, loose=60
            )

    def pickets(
        self,
        a: tuple[float, float],
        b: tuple[float, float],
        z: float,
        seed: int,
        high: float = 1.0,
        paint: Paint = WHITE,
    ) -> None:
        """A fence of pointed pickets from a to b on posts, seen from both sides."""
        rng = random.Random(seed)
        start, end = Vector((*a, z)), Vector((*b, z))
        long = (end - start).length
        turn = math.degrees(math.atan2(end.y - start.y, end.x - start.x))
        with self.slight(), self.moved(*start, turn):
            for low in (0.24 * high, 0.7 * high):
                self.box((0.0, long), (0.0, 0.045), (low, low + 0.08), paint.shaded(0.88))
            n = max(1, round(long / 0.18))
            for k in range(n + 1):
                u = long * k / n
                tip = high + rng.uniform(-0.012, 0.012)
                shape = [
                    (u - 0.045, 0.05),
                    (u + 0.045, 0.05),
                    (u + 0.045, tip - 0.07),
                    (u, tip),
                    (u - 0.045, tip - 0.07),
                ]
                self.sheet("side", shape, (-0.024, 0.0), paint.varied(rng, 0.05))
            posts = max(1, round(long / 2.4))
            for k in range(posts + 1):
                u = long * k / posts
                self.box(
                    (u - 0.06, u + 0.06),
                    (0.0, 0.12),
                    (-0.05, high + 0.06),
                    paint.shaded(0.96),
                    0.01,
                    paint,
                )

    # What stands about

    @small
    def seat(
        self,
        long: float,
        paint: Paint,
        rng: random.Random,
        iron: Paint = IRON,
        chamfer: float = 0.007,
    ) -> None:
        """A slatted bench with a back on two cast-iron ends, its front to the viewer."""
        a, b = -long / 2, long / 2
        light = paint.shaded(1.25)
        for y, z in ((-0.24, 0.43), (-0.12, 0.42), (0.0, 0.425), (0.12, 0.44)):
            self.box(
                (a, b),
                (y - 0.05, y + 0.05),
                (z - 0.035, z),
                paint.varied(rng, 0.09),
                chamfer,
                light,
            )
        for z, y in ((0.58, 0.2), (0.71, 0.225), (0.84, 0.25)):
            self.box(
                (a, b),
                (y - 0.018, y + 0.018),
                (z - 0.05, z + 0.05),
                paint.varied(rng, 0.09),
                chamfer,
                light,
            )
        for u in (a + 0.18, b - 0.18):
            self.box((u - 0.025, u + 0.025), (-0.27, 0.2), (0.33, 0.39), iron)
            self.bar([(u, -0.25, 0.36), (u, -0.27, 0.0)], 0.05, 0.05, iron, up=(0, 1, 0))
            self.bar([(u, 0.16, 0.36), (u, 0.3, 0.0)], 0.05, 0.05, iron, up=(0, 1, 0))
            self.bar([(u, 0.17, 0.36), (u, 0.29, 0.92)], 0.05, 0.05, iron, up=(0, 1, 0))
            self.bar(
                [(u, 0.25, 0.63), (u, -0.12, 0.64), (u, -0.25, 0.6), (u, -0.25, 0.38)],
                0.045,
                0.03,
                iron,
                up=(0, 1, 0),
            )

    def name_board(
        self,
        words: str,
        long: float,
        board: Paint,
        letters: Paint,
        post: Paint,
        deep: float = 0.62,
        foot: float = 1.55,
        font: str = "block",
        frame: Paint | None = None,
    ) -> None:
        """A station's name on a board between two turned posts, to be read from either side."""
        half = long / 2
        frame = frame or post
        for u in (-half, half):
            self.box(
                (u - 0.075, u + 0.075),
                (-0.075, 0.075),
                (0.0, foot + deep + 0.16),
                post,
                0.018,
                post.shaded(1.25),
            )
            self.box(
                (u - 0.1, u + 0.1),
                (-0.1, 0.1),
                (0.0, 0.2),
                post.shaded(0.92),
                0.012,
                post.shaded(1.2),
            )
            top = foot + deep + 0.16
            self.box((u - 0.1, u + 0.1), (-0.1, 0.1), (top, top + 0.035), post.shaded(1.05))
            self.turned(
                (u, 0, top),
                (u, 0, 9),
                [(0.03, 0.045), (0.07, 0.035), (0.12, 0.075), (0.17, 0.07), (0.215, 0.0)],
                post,
                8,
            )
        self.box(
            (0.07 - half, half - 0.07),
            (-0.065, 0.065),
            (foot + deep, foot + deep + 0.045),
            frame,
            0.012,
            frame.shaded(1.25),
        )
        self.box((0.07 - half, half - 0.07), (-0.029, 0.029), (foot, foot + 0.05), frame)
        self.framed_words(words, long - 0.15, deep, foot, board, letters, frame, font)
        with self.moved(turn=180):
            self.framed_words(words, long - 0.15, deep, foot, board, letters, frame, font)

    def framed_words(
        self,
        words: str,
        long: float,
        deep: float,
        z: float,
        board: Paint,
        letters: Paint,
        frame: Paint,
        font: str = "block",
        y: float = -0.03,
        share: float = 0.88,
        chamfer: float = 0.008,
    ) -> None:
        """A name on one face of a board from z up, a moulding round it. From afar its letters are paler, so that strokes thinner
        than a pixel melt into the board instead of breaking into black dots."""
        half = long / 2
        self.face(
            [(-half, y, z), (half, y, z), (half, y, z + deep), (-half, y, z + deep)],
            board,
            (0, -1, 0),
        )
        with self.slight():
            rim = 0.055
            for c, d in ((z, z + rim), (z + deep - rim, z + deep)):
                self.box((-half, half), (y - 0.028, y), (c, d), frame, chamfer, frame.shaded(1.25))
            for a, b in ((-half, rim - half), (half - rim, half)):
                self.box(
                    (a, b),
                    (y - 0.028, y),
                    (z + rim, z + deep - rim),
                    frame,
                    chamfer,
                    frame.shaded(1.25),
                )
            soft = Paint(
                tuple(c + 0.32 * (d - c) for c, d in zip(letters.rgb, board.rgb, strict=True)),
                "matte",
            )
            for paint, proud in ((soft, 0.024), (letters, 0.034)):
                with self.fine() if paint is letters else nullcontext():
                    self.lettering(
                        words,
                        "right",
                        y,
                        (0.0, z + deep / 2),
                        0.62 * deep,
                        paint,
                        font,
                        share * long,
                        depth=proud,
                        bold=0.012,
                    )

    @small
    def lantern(self, high: float, post: Paint, glass: Paint = LAMPGLASS, sides: int = 10) -> None:
        """An oil lamp on a cast-iron post: four panes in a tapering frame under a little roof with a finial."""
        profile = [
            (0.0, 0.15),
            (0.06, 0.15),
            (0.09, 0.11),
            (0.42, 0.095),
            (0.47, 0.12),
            (0.52, 0.065),
            (0.58, 0.075),
            (0.63, 0.05),
        ]
        self.turned(
            (0, 0, 0),
            (0, 0, 1),
            [
                *profile,
                (high - 0.3, 0.036),
                (high - 0.27, 0.055),
                (high - 0.22, 0.036),
                (high, 0.036),
            ],
            post,
            sides,
        )
        self.turned(
            (0, 0, high),
            (0, 0, high + 1),
            [(0.0, 0.05), (0.03, 0.1), (0.05, 0.12)],
            post,
            4,
            start=45,
        )
        cage = [(0.05, 0.13), (0.46, 0.205)]
        self.turned((0, 0, high), (0, 0, high + 1), cage, glass, 4, start=45)
        for k in range(4):
            turn = math.radians(90 * k + 45)
            way = Vector((math.cos(turn), math.sin(turn), 0))
            foot, top = Vector((0, 0, high)), Vector((0, 0, high))
            self.bar(
                [
                    foot + way * 0.13 + Vector((0, 0, 0.05)),
                    top + way * 0.207 + Vector((0, 0, 0.47)),
                ],
                0.026,
                0.026,
                post,
                up=way,
            )
        roof = [
            (0.46, 0.25),
            (0.49, 0.25),
            (0.62, 0.1),
            (0.66, 0.085),
            (0.7, 0.1),
            (0.74, 0.03),
            (0.8, 0.045),
            (0.86, 0.0),
        ]
        self.turned((0, 0, high), (0, 0, high + 1), roof[:4], post, 4, start=45, caps=False)
        self.turned((0, 0, high), (0, 0, high + 1), roof[3:], post, 8, caps=False)
        with self.fine():
            for side in (-1, 1):
                self.tube((0, 0, high - 0.3), (side * 0.3, 0, high - 0.3), 0.014, post, 6)
                self.ball((side * 0.3, 0, high - 0.3), 0.026, post, 6)

    @small
    def churn(self, paint: Paint = TIN) -> None:
        """A milk churn: a wide body, sloping shoulders, a mushroom of a lid and two handles."""
        up = ((0, 0, 0), (0, 0, 1))
        self.turned(
            *up,
            [(0.0, 0.19), (0.015, 0.2), (0.6, 0.18), (0.76, 0.105), (0.86, 0.1), (0.9, 0.135)],
            paint,
            12,
            caps=False,
        )
        self.turned(
            *up,
            [(0.9, 0.135), (0.915, 0.14), (0.95, 0.12), (0.965, 0.05), (0.985, 0.045), (0.99, 0.0)],
            paint.shaded(1.12),
            12,
            caps=False,
        )
        for z in (0.04, 0.56):
            self.turned(
                *up,
                [(z - 0.02, 0.2), (z - 0.016, 0.207), (z + 0.016, 0.205), (z + 0.02, 0.195)],
                paint.shaded(0.78),
                12,
                caps=False,
            )
        with self.fine():
            for side in (-1, 1):
                self.pipe(
                    [
                        (side * 0.16, 0, 0.66),
                        (side * 0.215, 0, 0.74),
                        (side * 0.2, 0, 0.84),
                        (side * 0.11, 0, 0.84),
                    ],
                    0.013,
                    paint.shaded(0.8),
                    6,
                )

    @small
    def crate(
        self, size: tuple[float, float, float], rng: random.Random, paint: Paint = DEAL
    ) -> None:
        """A packing case of boards with battens round its edges."""
        x, y, z = (s / 2 for s in size)
        tall = 2 * z
        wood = paint.varied(rng, 0.08)
        for turn, long, deep in ((0, x, y), (90, y, x), (180, x, y), (270, y, x)):
            with self.on_wall(turn, deep):
                n = max(2, round(tall / 0.2))
                for k in range(n):
                    c, d = tall * k / n, tall * (k + 1) / n
                    self.face(
                        [(-long, 0, c), (long, 0, c), (long, 0, d), (-long, 0, d)],
                        wood.varied(rng, 0.1),
                        (0, -1, 0),
                    )
                    if k:
                        with self.fine():
                            self._strip((-long, c), (long, c), 0.01, wood.shaded(0.4))
                light = wood.shaded(1.12)
                for a, b in ((-long, 0.09 - long), (long - 0.09, long)):
                    self.box((a, b), (-0.022, 0.0), (0.0, tall), light, 0.005, wood.shaded(1.3))
                for c, d in ((0.0, 0.09), (tall - 0.09, tall)):
                    self.box(
                        (0.09 - long, long - 0.09),
                        (-0.022, 0.0),
                        (c, d),
                        light,
                        0.005,
                        wood.shaded(1.3),
                    )
        n = max(2, round(2 * x / 0.2))
        for k in range(n):
            a, b = -x + 2 * x * k / n, -x + 2 * x * (k + 1) / n
            self._flat((a, b), (-y - 0.02, y + 0.02), tall, wood.varied(rng, 0.12).shaded(1.05))
            if k:
                with self.fine():
                    self._flat((a - 0.005, a + 0.005), (-y, y), tall + 0.001, wood.shaded(0.4))

    @small
    def barrel(
        self, rng: random.Random, r: float = 0.32, tall: float = 0.9, paint: Paint = STAVES
    ) -> None:
        """A cask standing on its end, its staves each a shade of their own, within four hoops."""
        up = ((0, 0, 0), (0, 0, 1))
        rows = [(0.0, 0.82), (0.25, 0.95), (0.5, 1.0), (0.75, 0.95), (1.0, 0.82)]
        n = 14
        for k in range(n):
            stave = paint.varied(rng, 0.12)
            a, b = math.tau * k / n, math.tau * (k + 1) / n
            for (s, w), (t, v) in pairwise(rows):
                corners = [
                    (math.cos(a) * r * w, math.sin(a) * r * w, s * tall),
                    (math.cos(b) * r * w, math.sin(b) * r * w, s * tall),
                ]
                corners += [
                    (math.cos(b) * r * v, math.sin(b) * r * v, t * tall),
                    (math.cos(a) * r * v, math.sin(a) * r * v, t * tall),
                ]
                self.face(corners, stave, (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        for at in (0.06, 0.27, 0.73, 0.94):
            wide = r * (0.82 + 0.18 * math.sin(math.pi * at)) + 0.008
            self.turned(
                *up, [(at * tall - 0.028, wide), (at * tall + 0.028, wide)], HOOP, n, caps=False
            )
        self.turned(
            *up,
            [(tall, 0.83 * r), (tall, 0.74 * r), (tall - 0.035, 0.74 * r), (tall - 0.036, 0.0)],
            paint.shaded(1.12),
            n,
            caps=False,
        )

    @small
    def trunk(
        self, size: tuple[float, float, float], paint: Paint, strap: Paint | None = None
    ) -> None:
        """A traveller's trunk with a rounded lid, two straps, brass corners and a lock."""
        x, y, z = size[0] / 2, size[1] / 2, size[2]
        strap = strap or paint.shaded(0.5)
        lid = 0.72 * z
        shape = [
            (-y, 0.0),
            (y, 0.0),
            (y, lid),
            (0.9 * y, 0.9 * z),
            (0.6 * y, z),
            (-0.6 * y, z),
            (-0.9 * y, 0.9 * z),
            (-y, lid),
        ]
        self.sheet("front", shape, (-x, x), paint, edge=paint.shaded(1.06))
        for u in (-0.55 * x, 0.55 * x):
            wide = [(v * (1 + 0.012 / y), w + (0.01 if w > 0 else 0)) for v, w in shape]
            self.sheet("front", wide, (u - 0.032, u + 0.032), strap)
            with self.fine():
                self.box((u - 0.02, u + 0.02), (-y - 0.024, -y - 0.01), (0.55 * z, 0.66 * z), BRASS)
        with self.fine():
            self.box(
                (-x - 0.004, x + 0.004),
                (-y - 0.004, y + 0.004),
                (lid - 0.006, lid + 0.006),
                paint.shaded(0.45),
            )
            self.box((-0.04, 0.04), (-y - 0.014, -y), (lid - 0.07, lid + 0.03), BRASS)
            for u in (-x, x):
                for v in (-y, y):
                    self.box(
                        (u - 0.03, u + 0.03), (v - 0.03, v + 0.03), (0.0, 0.06), BRASS.shaded(0.8)
                    )

    @small
    def spoked_wheel(
        self,
        r: float,
        spokes: int,
        paint: Paint,
        wide: float = 0.06,
        hub: float = 0.09,
        tyre: Paint = HOOP,
        turn: float = 0.0,
        sides: int = 20,
    ) -> None:
        """A cart's wheel standing at the origin, rolling along x, the middle of its hub r high: an iron tyre round a wooden rim."""
        half = wide / 2
        a, b = Vector((0, -half, r)), Vector((0, half, r))
        rim = [(0.0, r - 0.075), (0.0, r - 0.014), (wide, r - 0.014), (wide, r - 0.075)]
        self.turned(a, b, rim, paint, sides, closed=True)
        self.turned(
            a - Vector((0, 0.004, 0)),
            b,
            [(0.0, r - 0.014), (0.0, r), (wide + 0.008, r), (wide + 0.008, r - 0.014)],
            tyre,
            sides,
            closed=True,
        )
        self.turned(
            (0, -half - 0.05, r),
            (0, 1, r),
            [
                (0.0, 0.55 * hub),
                (0.03, 0.8 * hub),
                (0.05, hub),
                (0.05 + wide, hub),
                (0.1 + wide, 0.7 * hub),
            ],
            paint.shaded(0.92),
            10,
        )
        for k in range(spokes):
            way = math.radians(turn + 360 * k / spokes)
            out = Vector((math.cos(way), 0, math.sin(way)))
            self.bar(
                [Vector((0, 0, r)) + out * 0.7 * hub, Vector((0, 0, r)) + out * (r - 0.05)],
                0.034,
                0.048,
                paint,
                up=(0, 1, 0),
            )
        with self.fine():
            self.turned(
                (0, -half - 0.052, r),
                (0, -1, r),
                [(0.0, 0.05), (0.03, 0.045), (0.034, 0.0)],
                tyre,
                8,
            )

    def trolley(
        self,
        rng: random.Random,
        frame: Paint,
        loads: Sequence[tuple[float, float, float, Paint, tuple[float, float, float]]],
        sides: int = 20,
        spokes: int = 8,
    ) -> None:
        """A luggage barrow on four wheels of so many `sides` and `spokes` with a rail at one end, its handle let down, and trunks
        on it, each (x, y, turn, paint, size)."""
        n = 7
        for k in range(n):
            y0, y1 = -0.56 + 1.12 * k / n, -0.56 + 1.12 * (k + 1) / n
            self.box(
                (-1.3, 1.3),
                (y0 + 0.006, y1 - 0.006),
                (0.66, 0.7),
                DEAL.shaded(0.86).varied(rng, 0.1),
            )
        for y in (-0.5, 0.5):
            self.box(
                (-1.34, 1.34), (y - 0.04, y + 0.04), (0.56, 0.66), frame, 0.008, frame.shaded(1.25)
            )
        with self.slight():
            for x in (-1.3, -0.45, 0.45, 1.3):
                self.box((x - 0.035, x + 0.035), (-0.52, 0.52), (0.57, 0.66), frame.shaded(0.85))
            for y in (-0.48, 0.0, 0.48):
                self.box(
                    (-1.33, -1.27),
                    (y - 0.03, y + 0.03),
                    (0.7, 1.42),
                    frame,
                    0.006,
                    frame.shaded(1.25),
                )
            for z in (0.98, 1.4):
                self.box(
                    (-1.335, -1.265),
                    (-0.54, 0.54),
                    (z - 0.035, z + 0.035),
                    frame,
                    0.006,
                    frame.shaded(1.25),
                )
            for x in (-0.85, 0.85):
                self.tube((x, -0.6, 0.31), (x, 0.6, 0.31), 0.028, IRON, 6)
                self.box((x - 0.05, x + 0.05), (-0.42, 0.42), (0.31, 0.56), frame.shaded(0.8))
                for y in (-0.6, 0.6):
                    with self.moved(x, y, 0):
                        self.spoked_wheel(
                            0.31,
                            spokes,
                            RED_WHEEL.shaded(0.85),
                            0.05,
                            0.055,
                            turn=rng.uniform(0, 45),
                            sides=sides,
                        )
            self.pipe([(1.32, 0, 0.56), (1.6, 0, 0.42), (2.2, 0, 0.1)], 0.02, IRON, 6)
            self.tube((2.2, -0.16, 0.1), (2.2, 0.16, 0.1), 0.02, IRON, 6)
        for x, y, turn, paint, size in loads:
            low = 0.7
            for u, v, _, _, other in loads:
                if (u, v) == (x, y):
                    break
                if abs(u - x) < 0.3 and abs(v - y) < 0.3:
                    low = max(low, 0.7 + other[2])
            with self.moved(x, y, low, turn):
                self.trunk(size, paint)

    def planter(
        self, flower: Paint, rng: random.Random, r: float = 0.36, tall: float = 0.46
    ) -> None:
        """Half a barrel full of flowers."""
        up = ((0, 0, 0), (0, 0, 1))
        n = 12
        for k in range(n):
            stave = STAVES.varied(rng, 0.13)
            a, b = math.tau * k / n, math.tau * (k + 1) / n
            low, high = 0.84 * r, r
            corners = [
                (math.cos(a) * low, math.sin(a) * low, 0),
                (math.cos(b) * low, math.sin(b) * low, 0),
            ]
            corners += [
                (math.cos(b) * high, math.sin(b) * high, tall),
                (math.cos(a) * high, math.sin(a) * high, tall),
            ]
            self.face(corners, stave, (math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        with self.slight():
            for z in (0.1, tall - 0.08):
                wide = r * (0.84 + 0.16 * z / tall) + 0.008
                self.turned(
                    *up, [(z - 0.025, wide), (z + 0.025, wide + 0.004)], HOOP, n, caps=False
                )
            for k in range(9):
                turn = math.tau * k / 9 + rng.uniform(-0.2, 0.2)
                out = 0.0 if k == 0 else 0.62 * r
                at = (
                    out * math.cos(turn),
                    out * math.sin(turn),
                    tall + rng.uniform(0.02, 0.07) + (0.1 if k == 0 else 0),
                )
                self.head(at, rng.uniform(0.15, 0.18), FOLIAGE.shaded(0.9), rng, 0.16)
            for _ in range(15):
                turn, out = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0.02, 1.0))
                at = (
                    out * math.cos(turn),
                    out * math.sin(turn),
                    tall + 0.24 - 0.16 * (out / r) ** 2 + rng.uniform(-0.02, 0.03),
                )
                self.head(at, rng.uniform(0.055, 0.075), flower.varied(rng, 0.1), rng)
            with self.fine():
                for _ in range(90):
                    turn, out = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0.0, 1.35))
                    at = (
                        out * math.cos(turn),
                        out * math.sin(turn),
                        tall + 0.25 - 0.2 * (out / r) ** 2,
                    )
                    paint = flower.varied(rng, 0.2) if rng.random() < 0.4 else FOLIAGE.shaded(1.15)
                    self.leaf(
                        at,
                        rng.uniform(0.022, 0.04),
                        (math.cos(turn) * 0.6, math.sin(turn) * 0.6, 1),
                        paint,
                        rng,
                    )

    @small
    def sack(self, rng: random.Random, long: float = 0.92, paint: Paint = SACKING) -> None:
        """A full sack lying along x, sewn flat at one end and tied at its neck at the other."""
        rows = []
        n = 12
        shape = (
            (-0.5, 0.235, 0.03), (-0.465, 0.265, 0.1), (-0.36, 0.285, 0.21), (-0.12, 0.3, 0.265), (0.12, 0.3, 0.27),
            (0.28, 0.265, 0.235), (0.375, 0.16, 0.17), (0.415, 0.06, 0.085), (0.45, 0.085, 0.09), (0.5, 0.13, 0.04),
        )  # fmt: skip
        for u, wide, tall in shape:
            sag = 0.5 * tall if -0.4 < u < 0.38 else 0.115
            row = []
            for k in range(n):
                a = math.tau * k / n
                c, s = math.cos(a), math.sin(a)
                bump = rng.uniform(0.95, 1.05)
                side = math.copysign(abs(c) ** 0.75, c) * wide * bump
                row.append(
                    (
                        u * long,
                        side,
                        max(0.0, sag + 0.5 * tall * math.copysign(abs(s) ** 0.8, s) * bump),
                    )
                )
            rows.append(row)
        self.loft(rows, paint.varied(rng, 0.09))
        with self.fine():
            self.tube(
                (0.4 * long, 0.0, 0.115), (0.435 * long, 0.0, 0.115), 0.064, ROPE.shaded(0.6), 8
            )
            seam = [(-0.495 * long, -0.225, 0.122), (-0.495 * long, 0.225, 0.122)]
            self.bar(seam, 0.012, 0.008, ROPE.shaded(0.7))

    def telegraph_pole(self, high: float, paint: Paint = CREOSOTE) -> None:
        """A telegraph pole with two arms of glass insulators, its butt let into the ground."""
        rows = [
            (0.0, 0.17),
            (0.25 * high, 0.155),
            (0.5 * high, 0.14),
            (0.75 * high, 0.125),
            (high, 0.11),
            (high + 0.09, 0.0),
        ]
        with self.tinted(grain((0, 0, 1), 0.2, 3)):
            self.turned((0, 0, 0), (0, 0, 1), rows, paint, 9, caps=False)
        with self.slight():
            for k in range(2):
                z = high - 0.45 - 0.7 * k
                self.box(
                    (0.1, 0.2),
                    (-1.1, 1.1),
                    (z - 0.06, z + 0.06),
                    paint.shaded(1.12),
                    0.01,
                    paint.shaded(1.3),
                )
                for v in (-0.95, -0.5, 0.5, 0.95):
                    self.tube((0.15, v, z + 0.05), (0.15, v, z + 0.13), 0.016, IRON, 6)
                    self.turned(
                        (0.15, v, z + 0.1),
                        (0.15, v, z + 1),
                        [(0.0, 0.05), (0.05, 0.055), (0.07, 0.036), (0.1, 0.045), (0.14, 0.0)],
                        INSULATOR,
                        8,
                    )
                for side in (-1, 1):
                    self.bar(
                        [(0.21, side * 0.52, z - 0.02), (0.13, side * 0.03, z - 0.42)],
                        0.045,
                        0.012,
                        IRON,
                        up=(1, 0, 0),
                    )
            with self.fine():
                for k in range(9):
                    z, side = 2.4 + 0.42 * k, 1 if k % 2 else -1
                    self.tube((0, side * 0.1, z), (0, side * 0.28, z), 0.011, IRON, 6)

    # Who is about

    @contextmanager
    def about(self, x: float, y: float, z: float, turn: float = 0.0) -> Iterator[None]:
        """Somebody drawn in here stands or sits at a spot looking `turn` degrees round from along x, and shows from afar."""
        start = len(self.faces)
        with self.moved(x, y, z, turn), self.slight(), self.seen(0.012):
            yield
        self.faces[start:] = [
            (points, paint._replace(finish="matte") if paint.finish == "gloss" else paint, fine)
            for points, paint, fine in self.faces[start:]
        ]

    def lady_with_parasol(self, look: Look, cloth: Paint, stripe: Paint) -> None:
        """A lady on her feet under an open parasol of eight gores."""
        hand = Vector((0.2, -0.17, 0.3))
        person(self, look, True, (tuple(hand), (0.13, 0.12, 0.12)), 14)
        grip = Vector((0.2, -0.17, 1.18))
        top = grip + Vector((-0.12, 0.05, 0.86))
        self.tube(grip - (top - grip) * 0.12, top + (top - grip) * 0.06, 0.011, IRON, 6)
        axis = (top - grip).normalized()
        first = axis.cross(Vector((0, 1, 0))).normalized()
        second = axis.cross(first)
        rows = [(0.0, 0.0), (-0.035, 0.2), (-0.1, 0.38), (-0.2, 0.53)]
        n = 8
        rings = [
            [
                top
                + axis * h
                + (first * math.cos(math.tau * k / n) + second * math.sin(math.tau * k / n)) * r
                for k in range(n)
            ]
            for h, r in rows
        ]
        for one, two in pairwise(rings):
            for k in range(n):
                j = (k + 1) % n
                paint = cloth if k % 2 else stripe
                corners = (
                    [one[k], one[j], two[j], two[k]]
                    if one is not rings[0]
                    else [one[k], two[j], two[k]]
                )
                self.face(corners, paint, axis + (corners[-1] - top) * 0.6)
                self.face([p - axis * 0.006 for p in corners], paint.shaded(0.6), -axis)

    def gentleman(self, look: Look, bag: Paint | None = None) -> None:
        """A man on his feet, a travelling bag in his left hand if given one."""
        person(self, look, True, ((0.05, -0.23, -0.06), (0.03, 0.24, -0.08)), -10)
        if bag:
            shape = [
                (-0.2, 0.42),
                (0.2, 0.42),
                (0.19, 0.6),
                (0.1, 0.69),
                (-0.1, 0.69),
                (-0.19, 0.6),
            ]
            self.sheet("side", shape, (0.2, 0.36), bag, edge=bag.shaded(1.1))
            self.pipe(
                [(-0.07, 0.28, 0.69), (-0.05, 0.28, 0.77), (0.05, 0.28, 0.77), (0.07, 0.28, 0.69)],
                0.012,
                bag.shaded(0.5),
                6,
            )
            self.box((-0.03, 0.03), (0.19, 0.37), (0.67, 0.7), BRASS)

    def stationmaster(self) -> None:
        """The station master: a stout man in a silk hat and a black tail coat over a cream waistcoat with a gold chain, his watch
        in his hand to see the train off by."""
        black, cream = Paint((40, 38, 42), "matte"), Paint((240, 214, 156), "matte")

        def stout(p: Vector) -> Point:
            girth = 0.34 * math.exp(-(((p.z - 1.06) / 0.24) ** 2))
            return (p.x * (1 + girth) + 0.12 * girth, p.y * (1 + 0.8 * girth), p.z)

        look = Look(
            black,
            "top",
            SILK_HAT,
            hair=GREY_HAIR,
            beard=True,
            legs=Paint((120, 120, 128), "matte"),
            skin=FAIR,
        )
        with self.bent(stout):
            person(self, look, True, ((0.03, -0.24, -0.02), (0.26, 0.1, 0.24)), 6, 8)
            front = [
                (-0.075, 0.93),
                (0.075, 0.93),
                (0.085, 1.08),
                (0.07, 1.22),
                (0.03, 1.32),
                (-0.03, 1.32),
                (-0.07, 1.22),
                (-0.085, 1.08),
            ]
            self.face([(0.127 - 0.35 * v * v, v, w) for v, w in front], cream, (1, 0, 0))
            chain = [
                (0.134, -0.08, 1.12),
                (0.138, -0.03, 1.085),
                (0.138, 0.03, 1.085),
                (0.134, 0.08, 1.12),
            ]
            self.pipe(chain, 0.007, BRASS, 5)
            for side in (-1, 1):
                tail = [
                    (-0.1, side * 0.02, 0.92),
                    (-0.12, side * 0.17, 0.92),
                    (-0.13, side * 0.13, 0.5),
                    (-0.12, side * 0.03, 0.5),
                ]
                self.face(tail, black, (-1, 0, 0))
                self.face(tail, black.shaded(0.7), (1, 0, 0))
        self.turned((0.33, 0.1, 1.17), (0.33, 0.1, 2), [(0.0, 0.03), (0.012, 0.03)], BRASS, 10)

    @small
    def limb(
        self,
        rows: Sequence[tuple[float, float, float, float]],
        paint: Paint | Callable[[int], Paint],
        y: float = 0.0,
        n: int = 8,
    ) -> None:
        """A part of an animal's body through rows of (x, z, half its depth, half its width), each set square to its run."""
        spots = [Vector((x, y, z)) for x, z, _, _ in rows]
        rings = []
        for i, (_, _, deep, wide) in enumerate(rows):
            way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
            out = Vector((-way.z, 0, way.x))
            rings.append(
                [
                    spots[i]
                    + out * deep * math.cos(math.tau * k / n)
                    + Vector((0, wide * math.sin(math.tau * k / n), 0))
                    for k in range(n)
                ]
            )
        for i, (one, two) in enumerate(pairwise(rings)):
            middle = (spots[i] + spots[i + 1]) / 2
            for k in range(n):
                j = (k + 1) % n
                corners = [one[k], one[j], two[j], two[k]]
                self.face(
                    corners,
                    paint(i) if callable(paint) else paint,
                    sum(corners, Vector()) / 4 - middle,
                )
        self.face(rings[0], paint(0) if callable(paint) else paint, spots[0] - spots[1])
        self.face(
            rings[-1], paint(len(rows) - 2) if callable(paint) else paint, spots[-1] - spots[-2]
        )

    def horse(self, coat: Paint, mane: Paint, sock: Paint, seed: int = 1) -> None:
        """A heavy horse on its feet, 1.65 m at the withers, looking along x, in a collar and harness."""
        rng = random.Random(seed)
        with self.slight():
            with self.tinted(patches(0.5, 0.07, seed)):
                trunk = [
                    (-1.08, 1.2, 0.12, 0.09),
                    (-1.0, 1.21, 0.27, 0.2),
                    (-0.78, 1.21, 0.35, 0.29),
                    (-0.42, 1.19, 0.35, 0.31),
                ]
                trunk += [
                    (0.0, 1.17, 0.38, 0.33),
                    (0.36, 1.2, 0.4, 0.3),
                    (0.62, 1.23, 0.35, 0.25),
                    (0.8, 1.24, 0.22, 0.17),
                    (0.87, 1.24, 0.1, 0.08),
                ]
                self.limb(trunk, coat, n=12)
                neck = [
                    (0.5, 1.36, 0.36, 0.2),
                    (0.72, 1.56, 0.27, 0.14),
                    (0.9, 1.76, 0.2, 0.105),
                    (1.03, 1.95, 0.15, 0.09),
                ]
                self.limb(neck, coat, n=10)
                head = [
                    (0.95, 2.05, 0.1, 0.07),
                    (1.06, 2.02, 0.15, 0.1),
                    (1.2, 1.9, 0.14, 0.092),
                    (1.34, 1.74, 0.1, 0.07),
                    (1.45, 1.61, 0.085, 0.062),
                    (1.5, 1.55, 0.05, 0.045),
                ]
                self.limb(head, lambda i: coat if i < 3 else coat.shaded(0.66), n=8)
                legs = (
                    (
                        0.55,
                        -0.15,
                        0.05,
                        (
                            (0.0, 1.05, 0.17, 0.1),
                            (0.0, 0.78, 0.09, 0.07),
                            (0.01, 0.52, 0.062, 0.055),
                            (0.0, 0.3, 0.043, 0.038),
                            (0.0, 0.17, 0.062, 0.055),
                            (0.035, 0.09, 0.075, 0.07),
                        ),
                    ),
                    (
                        0.52,
                        0.15,
                        -0.06,
                        (
                            (0.0, 1.05, 0.17, 0.1),
                            (0.0, 0.78, 0.09, 0.07),
                            (0.01, 0.52, 0.062, 0.055),
                            (0.0, 0.3, 0.043, 0.038),
                            (0.0, 0.17, 0.062, 0.055),
                            (0.035, 0.09, 0.075, 0.07),
                        ),
                    ),
                    (
                        -0.72,
                        -0.16,
                        -0.05,
                        (
                            (0.0, 1.1, 0.24, 0.13),
                            (-0.05, 0.82, 0.13, 0.085),
                            (-0.16, 0.56, 0.07, 0.058),
                            (-0.13, 0.3, 0.048, 0.042),
                            (-0.12, 0.17, 0.065, 0.058),
                            (-0.085, 0.09, 0.078, 0.072),
                        ),
                    ),
                    (
                        -0.7,
                        0.16,
                        0.07,
                        (
                            (0.0, 1.1, 0.24, 0.13),
                            (-0.05, 0.82, 0.13, 0.085),
                            (-0.16, 0.56, 0.07, 0.058),
                            (-0.13, 0.3, 0.048, 0.042),
                            (-0.12, 0.17, 0.065, 0.058),
                            (-0.085, 0.09, 0.078, 0.072),
                        ),
                    ),
                )
                for x, y, step, rows in legs:
                    placed = [
                        (x + u + step * (1.05 - z) / 1.05, z, deep, wide)
                        for u, z, deep, wide in rows
                    ]
                    self.limb(placed, lambda i: coat.shaded(0.96) if i < 3 else sock, y, 7)
                    hoof = placed[-1][0] + 0.02
                    foot = (hoof, y, 0.0), (hoof, y, 1.0)
                    self.turned(*foot, [(0.0, 0.1), (0.09, 0.075)], mane.shaded(0.8), 8)
            for side in (-1, 1):
                ear = [
                    (0.99, side * 0.035, 2.12),
                    (1.05, side * 0.075, 2.11),
                    (1.03, side * 0.06, 2.27),
                ]
                self.face(ear, coat.shaded(0.9), (1, side, 0))
                self.face(ear, coat.shaded(0.6), (-1, -side, 0))
                with self.fine():
                    self.ball((1.17, side * 0.094, 1.95), 0.019, Paint((24, 18, 16), "matte"), 6)
                    self.ball((1.475, side * 0.042, 1.6), 0.013, Paint((30, 20, 18), "matte"), 5)
            for i in range(9):
                t = i / 8
                spot = Vector((0.44, 0, 1.63)).lerp(Vector((0.95, 0, 2.12)), t)
                fall = Vector(
                    (rng.uniform(-0.05, 0.02), -0.1 - rng.uniform(0, 0.02), -0.26 + 0.08 * t)
                )
                along = Vector((0.045, 0, 0.045))
                lock = [spot - along, spot + along, spot + along + fall * 0.9, spot + fall]
                self.face(lock, mane.varied(rng, 0.15), (0, -1, 0.3))
                back = Vector((spot.x, 0.0, spot.z))
                self.face(
                    [
                        back - along,
                        back + along,
                        back + along + Vector((0, 0.08, -0.1)),
                        back + Vector((0, 0.08, -0.12)),
                    ],
                    mane.shaded(0.8),
                    (0, 1, 0.4),
                )
            self.limb(
                [
                    (-1.06, 1.4, 0.05, 0.05),
                    (-1.15, 1.3, 0.075, 0.07),
                    (-1.2, 1.0, 0.085, 0.085),
                    (-1.18, 0.7, 0.05, 0.05),
                    (-1.17, 0.55, 0.01, 0.01),
                ],
                mane,
                n=7,
            )
            self._harness()

    def _harness(self) -> None:
        """A horse's collar with its hames, a saddle and girth, a breeching and, up close, the bridle."""
        turns = [math.tau * k / 14 for k in range(14)]
        collar = [
            Vector((0.66 + 0.2 * math.cos(t) * 0.9, 0.245 * math.sin(t), 1.36 + 0.4 * math.cos(t)))
            for t in turns
        ]
        self.pipe(collar, 0.06, HARNESS, 7, 0, closed=True)
        for side in (-1, 1):
            hame = [
                (0.6, side * 0.2, 1.08),
                (0.72, side * 0.27, 1.36),
                (0.85, side * 0.14, 1.7),
                (0.9, side * 0.09, 1.84),
            ]
            self.pipe(hame, 0.02, BRASS.shaded(0.9), 6)
        a, b = 0.12, 0.24
        girth = [(0.345 * math.sin(t), 1.185 + 0.4 * math.cos(t)) for t in turns]
        for (v, w), (s, t) in zip(girth, [*girth[1:], girth[0]], strict=True):
            self.face(
                [(a, v, w), (b, v, w), (b, s, t), (a, s, t)], HARNESS, (0, v + s, w + t - 2.37)
            )
        self.box((0.08, 0.28), (-0.15, 0.15), (1.56, 1.61), HARNESS.shaded(1.3), 0.02)
        for side in (-1, 1):
            strap = [
                (0.74, side * 0.3, 1.18),
                (0.2, side * 0.36, 1.12),
                (-0.6, side * 0.33, 1.05),
                (-1.05, side * 0.16, 1.06),
            ]
            self.bar(strap, 0.015, 0.06, HARNESS)
            with self.fine():
                self.bar(
                    [(1.0, side * 0.09, 2.06), (1.27, side * 0.088, 1.76)], 0.006, 0.026, HARNESS
                )
                self.bar(
                    [(1.1, side * 0.105, 1.99), (1.24, side * 0.105, 1.97)], 0.008, 0.09, HARNESS
                )
                self.bar(
                    [(1.3, side * 0.08, 1.86), (1.38, side * 0.075, 1.6)], 0.006, 0.026, HARNESS
                )
                self.ball((1.37, side * 0.075, 1.64), 0.022, BRASS, 6)

    def dray(
        self, coat: Paint, mane: Paint, rng: random.Random, load: int = 6, wood: Paint = DEAL
    ) -> None:
        """A long flat dray on four red wheels behind a heavy horse, sacks on it, its driver on the box; its fore axle is near
        x = 0."""
        n = 7
        for k in range(n):
            y0, y1 = -0.8 + 1.6 * k / n, -0.8 + 1.6 * (k + 1) / n
            board = wood.shaded(0.8).varied(rng, 0.1)
            with self.tinted(grain((1, 0, 0), 0.2, rng.uniform(0, 90))):
                for a, b in pairwise(cuts(-2.9, 0.7, 0.6)):
                    self.face(
                        [(a, y0, 0.99), (b, y0, 0.99), (b, y1, 0.99), (a, y1, 0.99)],
                        board,
                        (0, 0, 1),
                    )
            with self.fine():
                self._flat((-2.9, 0.7), (y1 - 0.006, y1 + 0.006), 0.991, wood.shaded(0.3))
        light = wood.shaded(0.85)
        with self.slight():
            for y in (-0.82, 0.82):
                self.box(
                    (-2.95, 0.75),
                    (y - 0.045, y + 0.045),
                    (0.84, 1.08),
                    wood.shaded(0.62),
                    0.012,
                    light,
                )
                for x in (-2.7, -1.5, -0.3):
                    self.box(
                        (x - 0.03, x + 0.03),
                        (y - 0.07, y + 0.07),
                        (0.8, 1.4),
                        wood.shaded(0.5),
                        0.008,
                        light,
                    )
            for x in (-2.95, 0.75):
                self.box(
                    (x - 0.045, x + 0.045),
                    (-0.82, 0.82),
                    (0.84, 1.04),
                    wood.shaded(0.6),
                    0.012,
                    light,
                )
            for x, r in ((-2.2, 0.52), (0.1, 0.42)):
                self.tube((x, -0.95, r), (x, 0.95, r), 0.035, IRON, 7)
                self.box((x - 0.08, x + 0.08), (-0.7, 0.7), (r - 0.05, 0.86), wood.shaded(0.5))
                for y in (-0.94, 0.94):
                    with self.moved(x, y, 0, 180 if y > 0 else 0):
                        self.spoked_wheel(
                            r, 12 if x < -1 else 10, RED_WHEEL, 0.07, 0.1, turn=rng.uniform(0, 30)
                        )
            self.box((0.45, 0.85), (-0.6, 0.6), (1.04, 1.42), wood.shaded(0.62), 0.012, light)
            self.box((0.9, 1.15), (-0.55, 0.55), (0.92, 0.97), wood.shaded(0.62))
            for y in (-0.42, 0.42):
                shaft = [
                    (0.7, y * 1.05, 0.72),
                    (1.6, y * 1.05, 0.84),
                    (3.1, y * 0.94, 1.12),
                    (3.35, y * 0.9, 1.14),
                ]
                self.pipe(shaft, 0.036, wood.shaded(0.62), 7, 0)
        for k in range(load):
            row, side = divmod(k, 2)
            tier = 1 if k >= load - 2 and load > 4 else 0
            x = -2.35 + 0.98 * row if not tier else -1.85
            with self.moved(
                x + rng.uniform(-0.05, 0.05),
                -0.36 + 0.72 * side,
                0.99 + 0.27 * tier,
                rng.uniform(-7, 7),
            ):
                self.sack(rng)
        with self.moved(2.5, 0, 0):
            self.horse(coat, mane, WHITE.shaded(0.86))
        with self.about(0.62, 0.0, 1.42):
            coat = Paint((84, 74, 58), "matte")
            look = Look(
                coat, "straw", STRAW.shaded(0.8), hair=Paint((86, 58, 38), "matte"), beard=True
            )
            person(self, look, False, ((0.36, -0.12, 0.2), (0.36, 0.12, 0.2)), 0, 4)
            for side in (-1, 1):
                knee = [
                    (0.02, side * 0.09, 0.05),
                    (0.42, side * 0.11, 0.06),
                    (0.46, side * 0.11, -0.38),
                ]
                self.pipe(knee, 0.07, look.legs, 7, 0.05)
                self.box(
                    (0.4, 0.62),
                    (side * 0.11 - 0.045, side * 0.11 + 0.045),
                    (-0.46, -0.37),
                    SILK_HAT,
                )
        with self.fine():
            for side in (-1, 1):
                rein = [
                    (1.03, side * 0.12, 1.66),
                    (2.2, side * 0.17, 1.72),
                    (3.3, side * 0.17, 1.82),
                    (3.87, side * 0.078, 1.64),
                ]
                self.pipe(rein, 0.014, HARNESS, 5, 0)


def quartered(three: Sequence[tuple[float, float]]) -> list[tuple[tuple[float, float], ...]]:
    """A flat triangle cut into four by the middles of its sides."""
    a, b, c = three
    ab, bc, ca = (((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in ((a, b), (b, c), (c, a)))
    return [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]


def off_line(p: Vector, a: Vector, b: Vector) -> float:
    """How far a spot on the ground lies from a line from a to b."""
    along = b - a
    t = max(0.0, min(1.0, (p - a).dot(along) / along.dot(along)))
    return (p - a - along * t).length
