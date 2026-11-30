"""The fillers of a town's empty sixths, drawn like a model town on a layout: cottage gardens,
vegetable gardens, town parks, city squares round fountains and market squares of striped stalls,
and the poor yards of cells too sparse for a town, rough ground cluttered like a run-down
smallholding's; and the bare ground of the sixths buildings stand on among them, mown lawn, setts
or rough ground, so every building stands on the same ground as the fillers round it.

A filler is laid one sixth of a cell at a time, in the wedge between the cell's centre and one
of its edges, so the same six pieces of a kind fit each other and whatever stands in the cell's
other sixths. Its ground is a sprite of its own, drawn flat under everything that stands: it runs
out to the road's edge, into the cell's centre and a little past the wedge's sides under its
neighbours', and it is worked out from points measured from the cell's centre on one grid of
pixels for the whole cell, so the wedges of one surface join pixel for pixel and a cell of them
reads as one piece of ground. Where a paved surface meets another surface a kerb runs along
their common side (filler_kerbs). What stands on a wedge keeps clear of its sides, so the things
of neighbouring wedges never overlap. Along the cell's edge, inside the road, every wedge stands
behind a low wall of its kind, with a gap for its gate in the middle: a garden's wall of stone or
brick, hedged behind where it faces the viewer, a park's and a square's under iron railings, a
market's higher, and a poor yard's rickety fence of wattle or grey pickets. Whatever is
cultivated or planted in rows lies in plots square to that edge, never fanning out with the
wedge.

Everything is measured in metres on the ground (parts.METRE), at the scale of the buildings, and
drawn once at the finest resolution (registry.MASTER_RESOLUTION)."""

import math
import random
from collections.abc import Callable, Sequence
from functools import lru_cache, partial
from itertools import pairwise

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art.fences import FENCE_INSET
from railroads.ui.pixel.art.herds import (
    BLACK_HEN,
    COCKEREL,
    GOLDEN_HEN,
    LIGHT_TONE,
    RUSSET_HEN,
    SHADE_TONE,
    SPECKLED_HEN,
    SUSSEX_HEN,
    WHITE_HEN,
    Pose,
    Profile,
    _contact,
    _ear,
    _part,
    _set,
    _shifted,
    _smooth,
    hen,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, SCALE, _bar
from railroads.ui.pixel.noise import noise, table_hash

type Floats = npt.NDArray[np.float32]
type Slices = tuple[slice, slice]
type Draw = Callable[[Painter, Callable[..., Point]], None]
type Circle = tuple[float, float, float]

# Painter units to a metre, as in every building.
M = METRE

# How many metres apart the centres of neighbouring cells are, at the scale of the buildings.
CELL = PIXEL_CELL_WIDTH / (METRE * SCALE)
APOTHEM = CELL / 2
TAN30 = math.tan(math.pi / 6)
# How far in from a cell's edge its road and the kerb beside it reach, in metres
# (fences.FENCE_INSET): a filler's wall stands WALL_IN further in.
ROAD = FENCE_INSET * CELL
WALL_IN = 0.45
# How far in from a cell's edge the road's own edge lies, in cells: half its width and its kerb. A
# filler's ground runs out to it, past its wall, so no meadow shows between the two.
ROAD_EDGE = 0.072
# How far past each of its sides a wedge's ground runs on under the next wedge's, in metres, so the
# two meet with no seam however they are shrunk; the ground of the wedges round a cell's centre
# meets there. What is laid on the ground near a side fades out FADE metres before it, so it never
# shows on one wedge of a seam and not on the other.
OVERLAP = 0.3
FADE = 1.2
# How far short of a wedge's two sides, towards the cell's other sixths, what stands on it keeps,
# in metres, so the things of neighbouring wedges never overlap, and how round its corners are.
SIDE_GAP = 2.0
ROUND = 3.0
# How far in from a wedge's side the pier at the end of its wall stands, in metres.
PIER_IN = 0.55
# Where each wedge's sprites are anchored, by its side: its centroid on the ground, (cos, sin) of
# 60 degrees times the side over three cells from the cell's centre, rounded to whole art pixels
# across and down, so the wedges of a cell, laid at its centre plus these, share one grid of
# pixels at every zoom and their ground joins pixel for pixel.
FILLER_ANCHORS: dict[int, tuple[int, int]] = {
    side: (
        round(PIXEL_CELL_WIDTH / 3 * math.cos(math.radians(60 * side))),
        round(PIXEL_CELL_WIDTH / 6 * math.sin(math.radians(60 * side))),
    )
    for side in range(6)
}
# How far out from the cell's centre the buildings of its other sixths stand (the game's slots),
# in cells: tall things of a filler keep out of the ground just before them.
SLOT_RADIUS = 0.3

# The light falling on leaves: from the upper left and from above.
LIGHT = np.array((-0.62, -0.58, 0.53)) / np.linalg.norm((-0.62, -0.58, 0.53))


def _fill_ppm() -> float:
    """How many pixels a metre across takes in the sprites drawn now; a metre down the plane
    takes half that."""
    return M * fineness()


def _fill_at(X: float, Y: float, z: float = 0.0) -> Point:
    """Painter units of a point `z` metres up over (X, Y) on the plane, from the point (0, 0)."""
    return (X * M, Y * M / 2 - z * M)


def _fill_unit(deg: float) -> tuple[float, float]:
    """The way `deg` degrees round from across to the right, as a step of a metre on the plane."""
    a = math.radians(deg)
    return math.cos(a), math.sin(a)


def _fill_tone(nx: float, ny: float) -> float:
    """How bright an upright face is whose outward normal on the plane is (nx, ny)."""
    n = math.hypot(nx, ny) or 1.0
    nx, ny = nx / n, ny / n
    return 0.78 + 0.24 * max(0.0, -0.72 * nx + 0.69 * ny)


def _fill_smin(a, b, k: float):
    """The smaller of `a` and `b`, rounded off where they come within `k` of each other."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _fill_soft(sdf, soft: float):
    """How much of something is there `sdf` metres inside its edge, faded over `soft` metres."""
    return np.clip(sdf / soft + 0.5, 0, 1)


class _FillWedge:
    """The sixth of a cell between its centre and its edge `side`, on the plane in metres from
    the cell's centre, X across to the right and Y down towards the viewer: rho out along the
    middle of the wedge, lam across it, to its right as it is seen from the centre."""

    def __init__(self, side: int) -> None:
        self.side = side
        self.theta = 60.0 * side
        self.nx, self.ny = _fill_unit(self.theta)
        self.tx, self.ty = -self.ny, self.nx
        self.anchor = FILLER_ANCHORS[side]
        self.centroid = (self.anchor[0] * CELL / 32, self.anchor[1] * CELL / 16)
        self.edge = APOTHEM - ROAD
        self.wall = self.edge - WALL_IN
        self.reach = APOTHEM - ROAD_EDGE * CELL
        self.feet = self._feet()

    def point(self, rho: float, lam: float) -> tuple[float, float]:
        """The point of the plane `rho` metres out and `lam` across."""
        return (self.nx * rho + self.tx * lam, self.ny * rho + self.ty * lam)

    def local(self, X, Y):
        """How far out (rho) and across (lam) a point of the plane lies."""
        return X * self.nx + Y * self.ny, X * self.tx + Y * self.ty

    def half(self, rho: float, margin: float = 0.0) -> float:
        """How far across the wedge reaches either way `rho` out, `margin` short of its sides."""
        return rho * TAN30 - margin / math.cos(math.pi / 6)

    def sides(self, X, Y):
        """How far inside the wedge's two sides each point lies, in metres."""
        rho, lam = self.local(np.asarray(X, np.float64), np.asarray(Y, np.float64))
        return _fill_smin(0.5 * rho + 0.866 * lam, 0.5 * rho - 0.866 * lam, ROUND)

    def cut(self, X, Y):
        """How far inside the wedge's two sides each point lies, in metres, to their very lines."""
        rho, lam = self.local(np.asarray(X, np.float64), np.asarray(Y, np.float64))
        return np.minimum(0.5 * rho + 0.866 * lam, 0.5 * rho - 0.866 * lam)

    def ground_sd(self, X, Y):
        """How far inside the wedge's ground each point lies, in metres: out to the road's edge
        and OVERLAP past its sides."""
        rho, _ = self.local(np.asarray(X, np.float64), np.asarray(Y, np.float64))
        return np.minimum(self.reach - rho, self.cut(X, Y) + OVERLAP)

    def parts(self, X, Y):
        """How far inside the wedge's outer edge, where the road runs, and inside its sides less
        SIDE_GAP each point lies, in metres; below nought outside: where things stand."""
        rho, _ = self.local(np.asarray(X, np.float64), np.asarray(Y, np.float64))
        return self.edge - rho, self.sides(X, Y) - SIDE_GAP

    def sdf(self, X, Y):
        """How far inside the wedge's ground each point lies, in metres; below nought outside."""
        outer, side = self.parts(X, Y)
        return _fill_smin(outer, side, ROUND)

    def inside(self, X: float, Y: float, margin: float = 0.0) -> bool:
        """Whether a point lies at least `margin` metres inside the wedge's ground."""
        return float(self.sdf(X, Y)) >= margin

    def corners(self) -> list[tuple[float, float]]:
        """The wedge's three corners: the cell's centre and the ends of its edge."""
        r = APOTHEM / math.cos(math.pi / 6)
        a, b = _fill_unit(self.theta - 30), _fill_unit(self.theta + 30)
        return [(0.0, 0.0), (a[0] * r, a[1] * r), (b[0] * r, b[1] * r)]

    def scatter(
        self,
        rng: random.Random,
        n: int,
        margin: float,
        spacing: float,
        taken: list[Circle] | None = None,
        test: Callable[[float, float], bool] | None = None,
    ) -> list[tuple[float, float]]:
        """Up to `n` points spread over the wedge `margin` in from its edges, `spacing` apart and
        clear of the circles `taken` (X, Y, r), which they join."""
        taken = taken if taken is not None else []
        out: list[tuple[float, float]] = []
        tries = 0
        while len(out) < n and tries < n * 60:
            tries += 1
            rho = math.sqrt(rng.random()) * self.edge
            X, Y = self.point(rho, rng.uniform(-1, 1) * rho * TAN30)
            if not self.inside(X, Y, margin):
                continue
            if any(math.hypot(X - a, Y - b) < r + spacing * 0.5 for a, b, r in taken):
                continue
            if test is not None and not test(X, Y):
                continue
            out.append((X, Y))
            taken.append((X, Y, spacing * 0.5))
        return out

    def _feet(self) -> list[tuple[float, float]]:
        """Where the buildings of the cell's other sixths may stand: one in a sixth, or one over
        two sixths neither of which is this one."""
        out = []
        r = SLOT_RADIUS * CELL
        for j in range(6):
            if j != self.side:
                out.append((r * math.cos(math.radians(60 * j)), r * math.sin(math.radians(60 * j))))
            if self.side not in (j, (j + 1) % 6):
                a = math.radians(60 * j + 30)
                out.append((r * 0.866 * math.cos(a), r * 0.866 * math.sin(a)))
        return out

    def hides(self, X: float, Y: float, reach: float = 1.0) -> bool:
        """Whether something tall standing at (X, Y) would hide a building of the cell's other
        sixths behind it."""
        return any(0 < Y - by < 13 * reach and abs(X - bx) < 7.5 * reach for bx, by in self.feet)


class _FillThing:
    """Something standing at (X, Y) of its cell's plane, drawn as `sprite` with its foot at its
    anchor, laid over what is behind it by `sort` (its Y unless given)."""

    def __init__(self, X: float, Y: float, sprite: Sprite, sort: float | None = None) -> None:
        self.X, self.Y, self.sprite = X, Y, sprite
        self.sort = Y if sort is None else sort


class _FillCanvas:
    """The ground of a wedge and what stands on it, laid in layers at the fineness of drawn_at:
    its pixels know the points of the plane under them, from the cell's centre, and its anchor
    lies `anchor` art pixels from the cell's centre, so the pixels of every canvas of a cell lie
    on one grid. Over the `corners` of what it covers; near the sides of `wedge`, if given, what is
    laid on its ground fades out (FADE)."""

    def __init__(
        self,
        corners: list[tuple[float, float]],
        anchor: tuple[int, int],
        wedge: _FillWedge | None = None,
        headroom: float = 21.0,
        pad: float = 7.0,
    ) -> None:
        self.k = fineness()
        ppm = self.ppm = _fill_ppm()
        self.cx, self.cy = anchor[0] * CELL / 32, anchor[1] * CELL / 16
        art = self.k / SCALE
        ox, oy = anchor[0] * art, anchor[1] * art
        ox, oy = (round(v) if abs(v - round(v)) < 1e-6 else v for v in (ox, oy))
        xs = [q[0] for q in corners]
        ys = [q[1] for q in corners]
        left = math.floor((min(xs) - pad - self.cx) * ppm)
        right = math.ceil((max(xs) + pad - self.cx) * ppm)
        top = math.floor(((min(ys) - pad - self.cy) / 2 - headroom) * ppm)
        bottom = math.ceil(((max(ys) + pad - self.cy) / 2 + 2) * ppm)
        self.w, self.h = right - left, bottom - top
        self.ax, self.ay = -left, -top
        jj = np.arange(self.w, dtype=np.float64) - self.ax + ox
        ii = np.arange(self.h, dtype=np.float64) - self.ay + oy
        X = ((jj + 0.5) / ppm).astype(np.float32)
        Y = (2 * (ii + 0.5) / ppm).astype(np.float32)
        self.X = np.broadcast_to(X[None, :], (self.h, self.w))
        self.Y = np.broadcast_to(Y[:, None], (self.h, self.w))
        self.rgb = np.zeros((self.h, self.w, 3), np.float32)
        self.a = np.zeros((self.h, self.w), np.float32)
        self.things: list[_FillThing] = []
        self.fade = None
        if wedge is not None:
            cut = wedge.cut(self.X, self.Y)
            self.fade = np.clip((cut - OVERLAP) / FADE, 0, 1).astype(np.float32)

    def at(self, X: float, Y: float, z: float = 0.0) -> Point:
        """Painter units of a point over the plane from the canvas's anchor."""
        return _fill_at(X - self.cx, Y - self.cy, z)

    def region(self, x0: float, x1: float, y0: float, y1: float) -> tuple[Slices, Floats, Floats]:
        """The part of the canvas over the plane from x0 to x1 across and y0 to y1 down: its
        slices and its points of the plane."""
        ppm = self.ppm
        j0 = max(0, math.floor((x0 - self.cx) * ppm + self.ax))
        j1 = min(self.w, math.ceil((x1 - self.cx) * ppm + self.ax) + 1)
        i0 = max(0, math.floor((y0 - self.cy) * ppm / 2 + self.ay))
        i1 = min(self.h, math.ceil((y1 - self.cy) * ppm / 2 + self.ay) + 1)
        sl = (slice(i0, max(i0, i1)), slice(j0, max(j0, j1)))
        return sl, self.X[sl], self.Y[sl]

    def around(self, X: float, Y: float, rx: float, ry: float | None = None):
        """The part of the canvas over the plane `rx` by `ry` metres round (X, Y) (region)."""
        ry = rx if ry is None else ry
        return self.region(X - rx, X + rx, Y - ry, Y + ry)

    def ground(self, wedge: _FillWedge, pad: float = 2.0):
        """The part of the canvas over the wedge, `pad` metres round it."""
        xs = [q[0] for q in wedge.corners()]
        ys = [q[1] for q in wedge.corners()]
        return self.region(min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad)

    def lay(self, cover, colour, sl: Slices | None = None, base: bool = False) -> None:
        """`colour` (one colour or a picture of them) laid over what is drawn, `cover` opaque;
        faded out near the wedge's sides unless it is the `base` ground itself, which runs on
        into the next wedge's."""
        sl = sl if sl is not None else (slice(None), slice(None))
        a, rgb = self.a[sl], self.rgb[sl]
        c = np.clip(np.asarray(cover, np.float32), 0, 1)
        if self.fade is not None and not base:
            c = c * self.fade[sl]
        colour = np.asarray(colour, np.float32)
        if colour.ndim == 1:
            colour = colour[None, None, :]
        out_a = c + a * (1 - c)
        safe = np.where(out_a > 1e-6, out_a, 1)
        self.rgb[sl] = (colour * c[..., None] + rgb * (a * (1 - c))[..., None]) / safe[..., None]
        self.a[sl] = out_a

    def shade_over(self, cover, sl: Slices | None = None) -> None:
        """Shadow `cover` deep over what is drawn and over the map under the canvas."""
        self.lay(cover, (18, 24, 14), sl)

    def painter(self) -> Painter:
        """A painter over the whole canvas, its anchor on the canvas's, to lay with lay_painter."""
        return Painter(self.w / self.k, self.h / self.k, (self.ax / self.k, self.ay / self.k))

    def lay_painter(self, p: Painter) -> None:
        """What `p` drew laid over the ground."""
        box = p.image.getbbox()
        if box is None:
            return
        arr = np.asarray(p.image, np.float32) / 255
        sl = (slice(box[1], box[3]), slice(box[0], box[2]))
        self.lay(arr[sl][..., 3], arr[sl][..., :3] * 255, sl)

    def poly(self, pts: list[tuple[float, float]], blur: float = 0.0):
        """How much of each pixel a polygon of the plane covers, softened `blur` metres, with the
        slices it lies in."""
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        pad = blur * 2 + 0.5
        sl, X, Y = self.region(min(xs) - pad, max(xs) + pad, min(ys) - pad * 2, max(ys) + pad * 2)
        h, w = X.shape
        im = Image.new("L", (max(1, w), max(1, h)), 0)
        oj, oi = sl[1].start, sl[0].start
        ppm = self.ppm
        ImageDraw.Draw(im).polygon(
            [
                (self.ax + (x - self.cx) * ppm - oj, self.ay + (y - self.cy) * ppm / 2 - oi)
                for x, y in pts
            ],
            fill=255,
        )
        if blur > 0:
            im = im.filter(ImageFilter.GaussianBlur(blur * ppm / 2))
        return np.asarray(im, np.float32)[:h, :w] / 255, sl, X, Y

    def add(self, *things: _FillThing | None) -> None:
        """Things to stand on the ground, laid over it in depth when the sprite is made."""
        self.things += [t for t in things if t is not None]

    def _cut(self, image: Image.Image) -> Sprite:
        box = image.getbbox() or (0, 0, 1, 1)
        return Sprite(image.crop(box), (self.ax - box[0], self.ay - box[1]))

    def ground_sprite(self) -> Sprite:
        """The ground and everything laid flat on it, cut to what is drawn."""
        rgba = np.dstack([np.clip(self.rgb, 0, 255), np.clip(self.a * 255, 0, 255)])
        return self._cut(Image.fromarray(rgba.astype(np.uint8), "RGBA"))

    def things_sprite(self) -> Sprite:
        """Everything standing on the ground, laid over each other from the back to the front,
        cut to what is drawn."""
        image = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        ppm = self.ppm
        for t in sorted(self.things, key=lambda t: t.sort):
            x = self.ax + (t.X - self.cx) * ppm
            y = self.ay + (t.Y - self.cy) * ppm / 2
            _fill_paste(image, t.sprite, x, y)
        return self._cut(image)


def _fill_paste(dst: Image.Image, sprite: Sprite, x: float, y: float) -> None:
    """`sprite` laid over `dst` with its anchor at (x, y), cut to what fits."""
    im = sprite.image
    x0 = round(x - sprite.anchor[0])
    y0 = round(y - sprite.anchor[1])
    left, top = max(0, -x0), max(0, -y0)
    right = min(im.width, dst.width - x0)
    bottom = min(im.height, dst.height - y0)
    if right <= left or bottom <= top:
        return
    dst.alpha_composite(im, (x0 + left, y0 + top), (left, top, right, bottom))


def _fill_seg_dist(X, Y, pts):
    """Distance from each point to a polyline, and how far along it the nearest point lies."""
    best = np.full(np.shape(X), np.inf)
    along = np.zeros(np.shape(X))
    run = 0.0
    for (x0, y0), (x1, y1) in pairwise(pts):
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy or 1e-9
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / l2, 0, 1)
        d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy)
        closer = d < best
        best = np.where(closer, d, best)
        along = np.where(closer, run + t * math.sqrt(l2), along)
        run += math.sqrt(l2)
    return best, along


def _fill_near(X: float, Y: float, pts) -> float:
    """How far a point lies from a polyline, in metres."""
    return float(_fill_seg_dist(np.array(X), np.array(Y), pts)[0])


def _fill_bezier(a, c, b, n: int = 24) -> list[tuple[float, float]]:
    """`n` points along the quadratic curve from a to b drawn towards c."""
    return [
        (
            (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
            (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1],
        )
        for t in np.linspace(0, 1, n)
    ]


def _fill_curve(a, b, bend: float) -> list[tuple[float, float]]:
    """A gentle curve from a to b bowing `bend` metres to its left."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    d = math.dist(a, b) or 1
    nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return _fill_bezier(a, (mx + nx * bend * 2, my + ny * bend * 2), b)


def _fill_spline(pts, n: int = 10) -> list[tuple[float, float]]:
    """A smooth curve through `pts` (Catmull-Rom)."""
    ext = [pts[0], *pts, pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p1[j]
                        + (-p0[j] + p2[j]) * t
                        + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3
                    )
                    for j in (0, 1)
                )
            )
    out.append(pts[-1])
    return out


def _fill_length(pts) -> float:
    """How long a polyline is, in metres."""
    return sum(math.dist(a, b) for a, b in pairwise(pts))


def _fill_point_along(pts, s: float):
    """The point `s` metres along a polyline and the way it runs there."""
    for a, b in pairwise(pts):
        d = math.dist(a, b)
        if s <= d and d > 0:
            t = s / d
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (
                (b[0] - a[0]) / d,
                (b[1] - a[1]) / d,
            )
        s -= d
    a, b = pts[-2], pts[-1]
    d = math.dist(a, b) or 1
    return b, ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _fill_hash(a, b, seed: int):
    """A repeatable random number from 0 to 1 for each pair of whole parts of `a` and `b`."""
    return table_hash(np.floor(a).astype(np.int64), np.floor(b).astype(np.int64), seed)


# The mown grass of the fillers and of the ground under the buildings among them, one for all.
LAWN: RGB = (92, 134, 56)
# The width of a mown stripe, in metres, and how much lighter and darker its stripes are.
STRIPE = 2.6
STRIPES = 0.035
# The blades of mown grass, finer than the map's meadow: how wide a blade is across and how long
# it shows down the plane, in metres, and how strongly it is lit at its tip and shaded at its
# root, for short blades and for their tufts.
LAWN_BLADES = ((0.13, 0.55, 0.2), (0.27, 1.15, 0.12))
# Clover in the lawn: how big its patches are, in metres, and how much of the lawn they take;
# white clover flowers and daisies in it, one in how many squares of the plane of the given size,
# in metres across and down.
CLOVER = (1.3, 0.3)
CLOVER_FLOWERS = (0.06, (0.5, 1.0))
DAISIES = (0.025, (0.7, 1.4))
BUTTERCUPS = (0.01, (0.9, 1.8))


def _fill_specks(X, Y, share: float, cell: tuple[float, float], seed: int):
    """Small round flowers in the lawn, one in `share` of the squares `cell` metres across and
    down the plane: how much of each pixel a flower covers and how near its middle it lies."""
    cx, cy = cell
    i, j = np.floor(X / cx), np.floor(Y / cy)
    there = _fill_hash(i, j, seed) < share
    fx = (i + 0.25 + 0.5 * _fill_hash(i, j, seed + 1)) * cx
    fy = (j + 0.25 + 0.5 * _fill_hash(i, j, seed + 2)) * cy
    d = np.hypot((X - fx) / 0.12, (Y - fy) / 0.24)
    return np.clip((1.0 - d) * 3, 0, 1) * there, d


def _fill_lawn_colour(X, Y, base: RGB, stripes: float = 0.0, seed: int = 1):
    """Fine-cut grass, fixed to the plane: short blades in close rows, each lit at its tip and
    shaded at its root, gathered in tufts, a fine grain between them, darker and lighter patches,
    faint mown stripes, patches of clover with its white flowers, daisies and buttercups."""
    broad = noise(X, Y, 8.0, seed) - 0.5
    patch = noise(X, Y, 1.6, seed + 1) - 0.5
    band = np.floor((X * 0.5 + Y * 0.866) / STRIPE) % 2
    k = 1 + 0.13 * broad + 0.08 * patch + stripes * (band - 0.5) * 2
    k = k + (_fill_hash(X / 0.13, Y / 0.27, seed + 2) - 0.5) * 0.1
    for n, (wide, long, strength) in enumerate(LAWN_BLADES):
        column = np.floor(X / wide)
        run = Y / long + _fill_hash(column, column * 3 + 1, seed + 3 + n)
        blade = np.floor(run)
        shown = _fill_hash(column, blade, seed + 5 + n) > 0.35
        k = k + np.where(shown, (0.5 - (run - blade)) * strength * 2, -strength * 0.25)
    col = np.asarray(base, np.float32)[None, None, :] * k[..., None].astype(np.float32)
    col[..., 0] *= 1 + 0.1 * broad - 0.05 * patch
    col[..., 2] *= 1 - 0.06 * broad
    size, share = CLOVER
    clover = np.clip((noise(X, Y, size, seed + 7) - (1 - share)) * 7, 0, 1)
    leaf = _fill_hash(X / 0.16, Y / 0.3, seed + 8) > 0.7
    tint = np.where(leaf, 1.12, 0.9) * k
    clover_col = np.asarray((78, 128, 66), np.float32)[None, None, :] * tint[..., None]
    col = col + (clover_col - col) * (clover * 0.6)[..., None]
    for (share_, cell), colour, inside, seed_ in (
        (CLOVER_FLOWERS, (236, 234, 222), clover, seed + 9),
        (DAISIES, (246, 246, 238), 1.0, seed + 12),
        (BUTTERCUPS, (242, 212, 52), 1.0, seed + 15),
    ):
        cover, d = _fill_specks(X, Y, share_, cell, seed_)
        cover = cover * inside
        flower = np.asarray(colour, np.float32)[None, None, :] * np.ones_like(d)[..., None]
        if colour == (246, 246, 238):
            flower = np.where((d < 0.35)[..., None], np.asarray((236, 196, 52), np.float32), flower)
        col = col + (flower - col) * cover[..., None]
    return col


def _fill_gravel_colour(X, Y, base: RGB, seed: int = 3):
    """Raked gravel at points of the plane: pebbles lighter and darker in soft blots."""
    pix = _fill_hash(X * 40, Y * 40, seed)
    blot = noise(X, Y, 3.0, seed) - 0.5
    pebble = np.where(pix > 0.9, 1.16, np.where(pix < 0.1, 0.8, 1.0))
    k = (0.94 + 0.12 * _fill_hash(X * 14, Y * 14, seed + 1)) * pebble + 0.12 * blot
    return np.asarray(base, np.float32)[None, None, :] * k[..., None]


def _fill_earth_colour(X, Y, base: RGB, seed: int = 5, rows=None):
    """Trodden or dug earth at points of the plane, grained and blotched, shaded along `rows` of
    furrows if given."""
    pix = _fill_hash(X * 28, Y * 28, seed)
    blot = noise(X, Y, 2.0, seed) - 0.5
    k = 0.9 + 0.2 * pix + 0.2 * blot
    if rows is not None:
        k = k * rows
    return np.asarray(base, np.float32)[None, None, :] * k[..., None]


def _fill_setts_colour(X, Y, base: RGB, size: float, angle: float, seed: int = 7, **lay):
    """Setts `size` metres long in rows `deep` metres wide (as long if not given) laid along
    `angle`, the rows bowed into fans `fan` deep, or in rings round `centre` out to `ring`
    metres: each stone its own shade, domed, lit along its edges that face the light from the
    upper left and shaded along the others, set in dark joints."""
    fan, centre, ring = lay.get("fan", 0.0), lay.get("centre"), lay.get("ring")
    deep = lay.get("deep", size)
    ux, uy = _fill_unit(angle)
    u = X * ux + Y * uy
    v = -X * uy + Y * ux
    if fan:
        v = v + fan * np.abs(np.sin(np.pi * u / (size * 5)))
    row = np.floor(v / deep)
    along = u / size + 0.5 * (row % 2) + 0.3 * (_fill_hash(row, row * 7 + 3, seed + 3) - 0.5)
    stone = np.floor(along)
    fu, fv = along - stone, v / deep - row
    eu = (np.full(X.shape, ux), np.full(X.shape, uy))
    ev = (np.full(X.shape, -uy), np.full(X.shape, ux))
    if centre is not None:
        dx, dy = X - centre[0], Y - centre[1]
        rr = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        in_ring = rr < ring
        rrow = np.floor(rr / size)
        circ = th * np.maximum(rr, size) / size + 0.5 * (rrow % 2)
        rstone = np.floor(circ)
        row = np.where(in_ring, rrow + 1000, row)
        stone = np.where(in_ring, rstone, stone)
        fu = np.where(in_ring, circ - rstone, fu)
        fv = np.where(in_ring, rr / size - rrow, fv)
        eu = (np.where(in_ring, -np.sin(th), eu[0]), np.where(in_ring, np.cos(th), eu[1]))
        ev = (np.where(in_ring, np.cos(th), ev[0]), np.where(in_ring, np.sin(th), ev[1]))
    du, dv = fu - 0.5, fv - 0.5
    across = np.abs(du) >= np.abs(dv)
    sx = np.where(across, np.sign(du) * eu[0], np.sign(dv) * ev[0])
    sy = np.where(across, np.sign(du) * eu[1], np.sign(dv) * ev[1])
    facing = -(sx * 0.6 + sy * 0.8)
    edge = np.maximum(np.abs(du), np.abs(dv)) * 2
    bevel = np.clip((edge - 0.45) / 0.35, 0, 1)
    tone = 0.82 + 0.26 * _fill_hash(stone, row, seed)
    tone = tone * (1 + bevel * facing * 0.3 + (1 - edge) * 0.05)
    warm = _fill_hash(stone, row, seed + 1)
    col = np.asarray(base, np.float32)[None, None, :] * tone[..., None]
    col[..., 0] *= 1 + 0.07 * (warm - 0.5)
    col[..., 2] *= 1 - 0.07 * (warm - 0.5)
    joint = edge > 0.84
    col[joint] = np.asarray(base, np.float32) * 0.5
    return col * (0.95 + 0.08 * _fill_hash(X * 40, Y * 40, seed + 2))[..., None]


# Leafy things: crowns of overlapping round clumps of leaves, lit from the upper left, their
# leaves in clusters with dark hollows between, worked out pixel by pixel like the woods: their
# greens, from shaded to lit, by kind.
GREENS: dict[str, tuple[RGB, RGB, RGB]] = {
    "leafy": ((40, 62, 30), (78, 108, 50), (132, 160, 78)),
    "lime": ((44, 70, 32), (86, 120, 54), (146, 176, 84)),
    "fruit": ((46, 72, 34), (88, 118, 56), (140, 168, 82)),
    "dark": ((26, 46, 30), (50, 80, 50), (92, 124, 78)),
    "yew": ((22, 40, 28), (42, 70, 44), (80, 112, 70)),
    "box": ((32, 58, 30), (64, 98, 46), (112, 146, 70)),
    "poplar": ((40, 64, 32), (80, 112, 52), (138, 166, 80)),
    "copper": ((58, 30, 30), (108, 54, 50), (160, 96, 80)),
    "birch": ((52, 78, 34), (102, 132, 58), (170, 190, 96)),
    "nettle": ((28, 46, 24), (52, 80, 38), (92, 122, 58)),
}


def _fill_foliage(lumps, greens, seed: int, grain=0.32, ragged=0.22, trunk=None, extra=None):
    """A crown of `lumps` (X, Y, z, r in metres from the foot), each a clump of leaves, in
    `greens` (dark, middle, light), over a trunk (half-width, top, bark colour, whitewashed up
    to) if given. Returns a sprite with its anchor at the foot."""
    ppm = _fill_ppm()
    sx = [X * ppm for X, Y, z, r in lumps]
    sy = [(Y / 2 - z) * ppm for X, Y, z, r in lumps]
    rr = [r * ppm for X, Y, z, r in lumps]
    left = math.floor(min(x - r for x, r in zip(sx, rr, strict=True))) - 4
    right = math.ceil(max(x + r for x, r in zip(sx, rr, strict=True))) + 4
    top = math.floor(min(y - r for y, r in zip(sy, rr, strict=True))) - 4
    bottom = max(math.ceil(max(y + r for y, r in zip(sy, rr, strict=True))) + 4, 4)
    if trunk is not None:
        left = min(left, -int(trunk[0] * ppm) - 4)
        right = max(right, int(trunk[0] * ppm) + 4)
    w, h = right - left, bottom - top
    jj, ii = np.meshgrid(
        np.arange(w, dtype=np.float32) + left + 0.5, np.arange(h, dtype=np.float32) + top + 0.5
    )
    mx, my = jj / ppm, ii / ppm
    best = np.full((h, w), -np.inf, np.float32)
    nx = np.zeros((h, w), np.float32)
    ny = np.zeros((h, w), np.float32)
    nz = np.zeros((h, w), np.float32)
    hz = np.zeros((h, w), np.float32)
    solid = np.zeros((h, w), bool)
    rag = noise(mx + seed * 3.1, my, 0.55, seed) - 0.5
    rag2 = noise(mx + 7.7, my + seed, 0.22, seed + 1) - 0.5
    edge = 1 + ragged * (rag * 1.4 + rag2 * 0.9)
    zs = [z for X, Y, z, r in lumps]
    ztop, zbot = max(zs) + 1e-6, min(zs)
    for (_, Y, z, r), cx, cy, R in zip(lumps, sx, sy, rr, strict=True):
        x0, x1 = max(0, int(cx - R * 1.4 - left)), min(w, int(cx + R * 1.4 - left) + 1)
        y0, y1 = max(0, int(cy - R * 1.4 - top)), min(h, int(cy + R * 1.4 - top) + 1)
        sl = (slice(y0, y1), slice(x0, x1))
        dx, dy = (jj[sl] - cx) / R, (ii[sl] - cy) / R
        d2 = dx * dx + dy * dy
        e = edge[sl]
        inside = d2 < e * e
        hh = np.sqrt(np.clip(e * e - d2, 0, None)) / np.maximum(e, 0.3)
        key = Y * 0.45 + z * 0.15 + hh * r
        take = inside & (key > best[sl])
        best[sl] = np.where(take, key, best[sl])
        nx[sl] = np.where(take, dx, nx[sl])
        ny[sl] = np.where(take, dy, ny[sl])
        nz[sl] = np.where(take, hh, nz[sl])
        hz[sl] = np.where(take, (z - zbot) / (ztop - zbot + 0.5), hz[sl])
        solid[sl] |= take
    nrm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    cl = noise(mx * 2.0 + 13, my * 2.0 + seed, grain * 2, seed + 2) - 0.5
    cl2 = noise(mx + 3, my + 5 + seed, grain * 0.7, seed + 3) - 0.5
    lam = np.clip(
        (nx / nrm + cl * 0.9) * LIGHT[0] + (ny / nrm + cl2 * 0.9) * LIGHT[1] + nz / nrm * LIGHT[2],
        0,
        1,
    )
    t = np.clip(0.08 + 0.95 * lam + 0.35 * cl + 0.25 * cl2, 0, 1)
    t = t * (0.72 + 0.28 * np.sqrt(np.clip(nz, 0, 1))) * (0.78 + 0.3 * hz)
    dark, mid, light = (np.asarray(c, np.float32) for c in greens)
    lo = dark + (mid - dark) * np.clip(t * 2, 0, 1)[..., None]
    hi = mid + (light - mid) * np.clip(t * 2 - 1, 0, 1)[..., None]
    col = np.where((t > 0.5)[..., None], hi, lo)
    hollow = solid & (cl + cl2 * 0.6 < -0.32) & (nz < 0.85)
    col[hollow] *= 0.55
    col *= (0.93 + 0.12 * _fill_hash(jj * 0.9, ii * 0.9, seed + 4))[..., None]
    rgba = np.zeros((h, w, 4), np.float32)
    if trunk is not None:
        half, ztop_t, bark, whitewash = trunk
        tx = jj / ppm
        tz = -ii / ppm
        stem = (np.abs(tx) < half * (1 - 0.25 * np.clip(tz / ztop_t, 0, 1))) & (tz > -0.05)
        stem &= tz < ztop_t
        lit = np.where(tx < -half * 0.2, 1.12, np.where(tx > half * 0.35, 0.72, 0.92))
        bark_col = np.asarray(bark, np.float32) * lit[..., None]
        bark_col *= (0.9 + 0.2 * _fill_hash(ii / 2, jj / 3, seed + 5))[..., None]
        if whitewash:
            lime = np.asarray((236, 234, 224), np.float32) * lit[..., None]
            bark_col = np.where((tz < whitewash)[..., None], lime, bark_col)
        rgba[stem, :3] = bark_col[stem]
        rgba[stem, 3] = 1
    rgba[solid, :3] = col[solid]
    rgba[solid, 3] = 1
    rim = solid & ~np.roll(solid, 1, 0) | solid & ~np.roll(solid, -1, 1)
    rgba[rim, 3] = 0.85
    if extra is not None:
        extra(rgba, jj, ii, solid, lam)
    img = Image.fromarray(np.clip(rgba * [1, 1, 1, 255], 0, 255).astype(np.uint8), "RGBA")
    return Sprite(img, (-left, -top))


def _fill_dome(rng: random.Random, radius: float, height: float, lumps: int = 11, squash=1.0):
    """Clumps of leaves heaped into a rounded crown `radius` metres wide whose middle stands
    `height` up."""
    out = [(0.0, 0.0, height, radius * 0.72)]
    for _ in range(lumps):
        a = rng.uniform(0, math.tau)
        el = rng.uniform(-0.35, 1.0)
        rad = radius * rng.uniform(0.42, 0.62)
        reach = radius - rad * 0.8
        X = math.cos(a) * math.cos(el * 1.2) * reach
        Y = math.sin(a) * math.cos(el * 1.2) * reach
        out.append((X, Y, height + math.sin(el * 1.1) * reach * squash, rad))
    return out


def _fill_tree(rng: random.Random, kind: str = "leafy", size: float = 1.0, fruit=None) -> Sprite:
    """A broadleaved tree `size` times a full-grown park tree: a crown of about 12 metres on a
    trunk of 4; a fruit tree's trunk short and whitewashed, its crown dotted with `fruit`."""
    radius = 6.2 * size * rng.uniform(0.88, 1.1)
    stem = 3.6 * size * rng.uniform(0.9, 1.15) if kind != "fruit" else rng.uniform(1.4, 1.8)
    crown = _fill_dome(rng, radius, stem + radius * 0.85, lumps=int(9 + 6 * size), squash=0.85)
    bark = (88, 66, 46) if kind != "birch" else (214, 210, 200)
    extra = None
    if fruit is not None:
        spots = [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(int(36 * size * size + 9))]

        def extra(rgba, jj, ii, solid, lam):
            ppm = _fill_ppm()
            cy = -(stem + radius * 0.85) * ppm
            rad = max(1, round(0.17 * ppm))
            for u, v in spots:
                if u * u + v * v > 0.8:
                    continue
                j = round(u * radius * ppm * 0.9 - jj[0, 0])
                i = round(cy + v * radius * ppm * 0.85 - ii[0, 0])
                if 0 <= i < solid.shape[0] and 0 <= j < solid.shape[1] and solid[i, j]:
                    col = np.asarray(fruit, np.float32) * (0.75 + 0.5 * lam[i, j])
                    sl = (slice(max(0, i - rad), i + rad), slice(max(0, j - rad), j + rad))
                    rgba[sl][solid[sl], :3] = col
                    if rad >= 2:
                        rgba[max(0, i - rad), max(0, j - rad), :3] = np.minimum(col * 1.4, 255)

    whitewash = 0.9 if kind == "fruit" else 0.0
    trunk = (0.22 * max(size, 0.5), stem + radius * 0.6, bark, whitewash)
    return _fill_foliage(crown, GREENS[kind], rng.randrange(1000), trunk=trunk, extra=extra)


def _fill_poplar(rng: random.Random, size: float = 1.0) -> Sprite:
    """A Lombardy poplar: a slender column of leaves some 17 metres tall."""
    tall = 17 * size * rng.uniform(0.9, 1.1)
    lumps = []
    z = 2.5
    while z < tall:
        r = 1.9 * size * (0.55 + 0.9 * math.sin(math.pi * min(0.97, z / tall * 0.85 + 0.1)))
        for _ in range(2):
            lumps.append(
                (
                    rng.uniform(-0.4, 0.4) * r,
                    rng.uniform(-0.3, 0.3) * r,
                    z + rng.uniform(-0.5, 0.5),
                    r * rng.uniform(0.75, 1.0),
                )
            )
        z += 1.3 * size
    trunk = (0.22, 3.0, (92, 80, 62), 0.0)
    return _fill_foliage(lumps, GREENS["poplar"], rng.randrange(1000), grain=0.25, trunk=trunk)


def _fill_cone(rng: random.Random, tall: float, wide: float, greens: str = "yew") -> Sprite:
    """A clipped yew or juniper in a cone."""
    lumps = []
    z = wide * 0.5
    while z < tall:
        r = wide * (1 - z / tall) * 0.9 + 0.25
        lumps.append((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), z, r))
        z += max(0.35, r * 0.45)
    return _fill_foliage(lumps, GREENS[greens], rng.randrange(1000), grain=0.22, ragged=0.15)


def _fill_shrub(rng: random.Random, size: float = 1.0, greens: str = "box", flowers=None):
    """A shrub of three clumps of leaves about `size` metres across, dotted with `flowers` if
    given."""
    lumps = [
        (
            rng.uniform(-0.5, 0.5) * size,
            rng.uniform(-0.4, 0.4) * size,
            size * rng.uniform(0.55, 0.8),
            size * rng.uniform(0.6, 0.85),
        )
        for _ in range(3)
    ]
    extra = None
    if flowers is not None:
        dots = [(rng.uniform(-1, 1), rng.uniform(-1.2, 0.6)) for _ in range(int(30 * size + 8))]

        def extra(rgba, jj, ii, solid, lam):
            ppm = _fill_ppm()
            for u, v in dots:
                j = round(u * size * ppm - jj[0, 0])
                i = round((v - 0.8) * size * ppm - ii[0, 0])
                if 0 <= i < solid.shape[0] and 0 <= j < solid.shape[1] and solid[i, j]:
                    rgba[i, j, :3] = np.asarray(flowers, np.float32) * (0.8 + 0.4 * lam[i, j])

    return _fill_foliage(
        lumps, GREENS[greens], rng.randrange(1000), grain=0.2, ragged=0.25, extra=extra
    )


def _fill_hedge(rng: random.Random, a, b, high=1.0, thick=0.9, greens="box") -> list[_FillThing]:
    """A clipped hedge from a to b (plane points) in pieces laid in depth on their own."""
    out = []
    for q0, q1 in _fill_chunks(a, b, 3.5):
        d = math.dist(q0, q1)
        n = max(2, int(d / 0.55) + 1)
        lumps = []
        r = thick * 0.62
        for i in range(n):
            t = i / (n - 1)
            X, Y = (q1[0] - q0[0]) * t, (q1[1] - q0[1]) * t
            lumps.append((X, Y, high - r * 0.9, r))
            if high > 1.3:
                lumps.append((X, Y, r * 0.8, r))
        sp = _fill_foliage(lumps, GREENS[greens], rng.randrange(1000), grain=0.18, ragged=0.12)
        out.append(_FillThing(q0[0], q0[1], sp, (q0[1] + q1[1]) / 2))
    return out


def _fill_painted(X: float, Y: float, draw: Draw, half=6.0, tall=12.0, below=3.0) -> _FillThing:
    """Something drawn by `draw(p, at_)` round its foot at (X, Y), in a painter reaching `half`
    metres either side, `tall` up and `below` down; `at_` gives painter units of points of the
    plane."""
    p = Painter(2 * half * M, (tall + below) * M, (half * M, tall * M))

    def at_(x: float, y: float, z: float = 0.0) -> Point:
        return _fill_at(x - X, y - Y, z)

    draw(p, at_)
    return _FillThing(X, Y, p.sprite())


def _fill_prism(p: Painter, at_, base, z0: float, z1: float, colour: RGB, top=None, edge=None):
    """An upright block on the plane polygon `base` from z0 to z1, its faces lit by the way they
    face, with a top of `top` if given."""
    n = len(base)
    area = sum(
        base[i][0] * base[(i + 1) % n][1] - base[(i + 1) % n][0] * base[i][1] for i in range(n)
    )
    sign = 1 if area > 0 else -1
    faces = []
    for i in range(n):
        a, b = base[i], base[(i + 1) % n]
        nx, ny = (b[1] - a[1]) * sign, -(b[0] - a[0]) * sign
        if ny > 0.001:
            faces.append(((a[1] + b[1]) / 2, a, b, nx, ny))
    for _, a, b, nx, ny in sorted(faces, key=lambda f: f[0]):
        c = shade(colour, _fill_tone(nx, ny))
        p.polygon([at_(*a, z0), at_(*b, z0), at_(*b, z1), at_(*a, z1)], c, edge)
    if top is not None:
        p.polygon([at_(x, y, z1) for x, y in base], top, edge)


def _fill_rect(cx: float, cy: float, along: float, length: float, width: float):
    """The corners of an oblong `length` long along `along` degrees and `width` wide round
    (cx, cy)."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    hl, hw = length / 2, width / 2
    return [
        (cx + ux * hl + vx * hw, cy + uy * hl + vy * hw),
        (cx - ux * hl + vx * hw, cy - uy * hl + vy * hw),
        (cx - ux * hl - vx * hw, cy - uy * hl - vy * hw),
        (cx + ux * hl - vx * hw, cy + uy * hl - vy * hw),
    ]


def _fill_disc(cx: float, cy: float, r: float, n: int = 28):
    """`n` points round a circle of the plane."""
    return [
        (cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, math.tau, n, False)
    ]


def _fill_cylinder(p: Painter, at_, cx, cy, r, z0, z1, colour: RGB, top=None, n: int = 24):
    """An upright round post, drum or basin wall: its front half lit across from the left."""
    pts = _fill_disc(cx, cy, r, n)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
        if my > 0:
            colour_ = shade(colour, _fill_tone(mx, my))
            p.polygon([at_(*a, z0), at_(*b, z0), at_(*b, z1), at_(*a, z1)], colour_)
    if top is not None:
        p.polygon([at_(x, y, z1) for x, y in pts], top)


def _fill_gable_house(p: Painter, at_, cx, cy, along, size, wall: RGB, roof: RGB, door=None):
    """A small building of `size` (length, width, wall height, rise) in metres under a pitched
    roof whose ridge runs `along` degrees."""
    length, width, wall_h, rise = size
    _fill_prism(p, at_, _fill_rect(cx, cy, along, length, width), 0, wall_h, wall)
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    e = 0.25
    r0 = (cx - ux * (length / 2 + e), cy - uy * (length / 2 + e))
    r1 = (cx + ux * (length / 2 + e), cy + uy * (length / 2 + e))
    for end in (-1, 1):
        if uy * end > 0:
            a = (
                cx + ux * end * length / 2 + vx * width / 2,
                cy + uy * end * length / 2 + vy * width / 2,
            )
            b = (
                cx + ux * end * length / 2 - vx * width / 2,
                cy + uy * end * length / 2 - vy * width / 2,
            )
            m = (cx + ux * end * length / 2, cy + uy * end * length / 2)
            tone = _fill_tone(ux * end, uy * end)
            p.polygon([at_(*a, wall_h), at_(*b, wall_h), at_(*m, wall_h + rise)], shade(wall, tone))
    sides = []
    for s in (1, -1):
        eave0 = (r0[0] + vx * s * (width / 2 + e), r0[1] + vy * s * (width / 2 + e))
        eave1 = (r1[0] + vx * s * (width / 2 + e), r1[1] + vy * s * (width / 2 + e))
        sides.append((vy * s, s, eave0, eave1))
    for ny, s, e0, e1 in sorted(sides, key=lambda q: q[0]):
        k = 0.72 + 0.4 * max(0.0, -0.7 * vx * s + 0.7 * ny + 0.3)
        quad = [at_(*e0, wall_h - 0.15), at_(*e1, wall_h - 0.15)]
        p.polygon(
            [*quad, at_(*r1, wall_h + rise), at_(*r0, wall_h + rise)], shade(roof, min(1.15, k))
        )
    _bar(p, at_(*r0, wall_h + rise), at_(*r1, wall_h + rise), 0.12 * M, shade(roof, 1.25))
    if door is not None:
        s = 1 if vy > 0 else -1
        f0 = (cx + vx * s * width / 2 - ux * 0.45, cy + vy * s * width / 2 - uy * 0.45)
        f1 = (cx + vx * s * width / 2 + ux * 0.45, cy + vy * s * width / 2 + uy * 0.45)
        p.polygon([at_(*f0, 0), at_(*f1, 0), at_(*f1, 1.9), at_(*f0, 1.9)], door)


def _fill_shadow(cv: _FillCanvas, X, Y, rx, ry, depth=0.28, dx=None, dy=None) -> None:
    """A soft shadow on the ground cast by something round of `rx` by `ry` at (X, Y)."""
    dx = rx * 0.55 if dx is None else dx
    dy = ry * 0.35 if dy is None else dy
    sl, Xs, Ys = cv.around(X + dx, Y + dy, rx * 1.2, ry * 1.2)
    d = np.hypot((Xs - X - dx) / rx, (Ys - Y - dy) / ry)
    cv.shade_over(np.clip(1.15 - d, 0, 1) ** 0.8 * depth, sl)


# The cast iron, stone, skin and bench paint of the things standing in the fillers.
IRON: RGB = (44, 50, 48)
IRON_GREEN: RGB = (46, 72, 58)
STONE: RGB = (186, 180, 168)
GRANITE: RGB = (164, 160, 152)
SKIN: RGB = (226, 184, 150)
GREEN_BENCH: RGB = (62, 98, 66)
WOOD_BENCH: RGB = (120, 92, 62)
DARK_BENCH: RGB = (84, 62, 44)


def _fill_lamp(X: float, Y: float) -> _FillThing:
    """A cast-iron gas lamp on its post."""

    def draw(p: Painter, a) -> None:
        _fill_cylinder(p, a, X, Y, 0.22, 0, 0.45, IRON_GREEN, shade(IRON_GREEN, 1.2), n=10)
        _bar(p, a(X, Y, 0.4), a(X, Y, 3.4), 0.13 * M, IRON_GREEN)
        _bar(p, a(X - 0.03, Y, 0.4), a(X - 0.03, Y, 3.4), 0.05 * M, shade(IRON_GREEN, 1.5))
        _bar(p, a(X - 0.32, Y, 3.0), a(X + 0.32, Y, 3.0), 0.06 * M, IRON_GREEN)
        x, y = a(X, Y, 3.45)
        w = 0.24 * M
        top = y - 0.55 * M
        p.polygon(
            [(x - w, y), (x + w, y), (x + w * 1.25, top), (x - w * 1.25, top)], (250, 232, 168)
        )
        p.polygon([(x, y), (x + w, y), (x + w * 1.25, top), (x, top)], (226, 200, 130))
        _bar(p, (x, y), (x, top), 0.04 * M, IRON)
        p.polygon([(x - w * 1.5, top), (x + w * 1.5, top), (x, y - 0.85 * M)], IRON)
        _bar(p, (x, y - 0.85 * M), (x, y - 0.98 * M), 0.06 * M, IRON)

    return _fill_painted(X, Y, draw, 2, 6, 1)


def _fill_bench(X: float, Y: float, facing: float, colour: RGB = GREEN_BENCH) -> _FillThing:
    """A park bench of slats on cast-iron ends, its seat facing `facing` degrees."""
    fx, fy = _fill_unit(facing)
    ux, uy = -fy, fx
    half = 0.9

    def pt(s: float, o: float) -> tuple[float, float]:
        return (X + ux * s + fx * o, Y + uy * s + fy * o)

    def draw(p: Painter, a) -> None:
        def back() -> None:
            for z in (0.62, 0.78, 0.92):
                tone = 0.9 if fy > 0 else 0.75
                _bar(
                    p,
                    a(*pt(-half, -0.28), z),
                    a(*pt(half, -0.28), z),
                    0.09 * M,
                    shade(colour, tone),
                )

        def legs() -> None:
            for s in (-half + 0.1, half - 0.1):
                _bar(p, a(*pt(s, 0.2), 0), a(*pt(s, 0.1), 0.45), 0.07 * M, IRON)
                _bar(p, a(*pt(s, -0.25), 0), a(*pt(s, -0.28), 0.95), 0.07 * M, IRON)

        def seat() -> None:
            q = [pt(-half, -0.25), pt(half, -0.25), pt(half, 0.22), pt(-half, 0.22)]
            p.polygon([a(*c, 0.45) for c in q], shade(colour, 1.1))
            for o in (-0.1, 0.06):
                _bar(
                    p,
                    a(*pt(-half, o), 0.452),
                    a(*pt(half, o), 0.452),
                    0.025 * M,
                    shade(colour, 0.7),
                )
            e = 0.22 if fy > 0 else -0.25
            front = [a(*pt(-half, e), 0.45), a(*pt(half, e), 0.45)]
            p.polygon([*front, a(*pt(half, e), 0.39), a(*pt(-half, e), 0.39)], shade(colour, 0.75))

        for part in (back, legs, seat) if fy > 0 else (legs, seat, back):
            part()

    return _fill_painted(X, Y, draw, 2, 2.5, 1)


# The clothes of the townsfolk of the 1850s: coats and dresses, dark and in a few bright colours.
COATS: list[RGB] = [
    (52, 56, 74), (90, 52, 46), (60, 70, 58), (40, 40, 44), (110, 96, 74), (128, 46, 48),
    (70, 86, 120), (150, 128, 96), (176, 60, 48), (60, 96, 150),
]  # fmt: skip
DRESSES: list[RGB] = [
    (150, 54, 60), (60, 80, 130), (86, 110, 84), (184, 170, 140), (120, 70, 110), (200, 186, 150),
    (70, 60, 56), (170, 120, 60), (200, 50, 50), (230, 190, 70), (70, 120, 180), (220, 120, 150),
]  # fmt: skip


def _fill_person(X: float, Y: float, rng: random.Random, kind: str | None = None) -> _FillThing:
    """A figure of a townsman, woman or child of the 1850s, as on a layout: coat, hat or bonnet."""
    kind = kind or rng.choice(("man", "woman", "woman", "man", "child"))
    tall = 1.75 if kind == "man" else 1.62 if kind == "woman" else 1.15
    coat = rng.choice(COATS)
    dress = rng.choice(DRESSES)
    if kind == "man":
        hat = rng.choice(("top", "cap", "bowler", None))
    else:
        hat = rng.choice(("bonnet", "scarf", None, "bonnet"))
    turn = rng.choice((-1, 1))
    look = rng.random()
    hair = rng.choice(((70, 50, 34), (150, 110, 60), (40, 32, 28), (190, 160, 110)))
    cloth = rng.choice(((236, 230, 214), (200, 170, 120), (150, 60, 70), (190, 50, 50)))

    def draw(p: Painter, a) -> None:
        x, y = a(X, Y)
        m = M
        k = tall / 1.75
        p.blob(x - 0.15 * m, y - 0.08 * m, x + 0.55 * m, y + 0.14 * m, (20, 26, 16), 70)
        if kind == "woman":
            hem, waist = y, y - 0.9 * m * k
            p.polygon(
                [
                    (x - 0.32 * m, hem),
                    (x + 0.32 * m, hem),
                    (x + 0.17 * m, waist),
                    (x - 0.17 * m, waist),
                ],
                dress,
            )
            p.polygon(
                [
                    (x + 0.05 * m, hem),
                    (x + 0.32 * m, hem),
                    (x + 0.17 * m, waist),
                    (x + 0.05 * m, waist),
                ],
                shade(dress, 0.78),
            )
            body = dress if look < 0.5 else coat
        else:
            leg = (46, 44, 48) if look < 0.7 else (110, 100, 84)
            _bar(p, (x - 0.08 * m, y), (x - 0.07 * m, y - 0.85 * m * k), 0.13 * m, leg)
            _bar(p, (x + 0.08 * m, y), (x + 0.07 * m, y - 0.85 * m * k), 0.13 * m, shade(leg, 0.8))
            body = coat
        top_b = y - 1.42 * m * k
        mid_b = y - (0.9 if kind == "woman" else 0.82) * m * k
        p.polygon(
            [
                (x - 0.19 * m, mid_b),
                (x + 0.19 * m, mid_b),
                (x + 0.16 * m, top_b),
                (x - 0.16 * m, top_b),
            ],
            body,
        )
        p.polygon(
            [
                (x + 0.03 * m, mid_b),
                (x + 0.19 * m, mid_b),
                (x + 0.16 * m, top_b),
                (x + 0.03 * m, top_b),
            ],
            shade(body, 0.78),
        )
        _bar(
            p,
            (x - 0.2 * m, top_b + 0.05 * m),
            (x - 0.22 * m - turn * 0.04 * m, mid_b + 0.05 * m),
            0.09 * m,
            shade(body, 0.95),
        )
        _bar(
            p,
            (x + 0.2 * m, top_b + 0.05 * m),
            (x + 0.22 * m, mid_b + 0.05 * m),
            0.09 * m,
            shade(body, 0.75),
        )
        hr = 0.12 * m * (1 if kind != "child" else 0.9)
        hy = top_b - hr * 1.05
        p.blob(x - hr, hy - hr * 1.1, x + hr, hy + hr * 1.05, SKIN)
        p.blob(x + hr * 0.1, hy - hr * 0.9, x + hr, hy + hr * 0.9, shade(SKIN, 0.82))
        brim = hy - hr * 0.7
        if hat == "top":
            p.polygon(
                [
                    (x - 0.11 * m, brim),
                    (x + 0.11 * m, brim),
                    (x + 0.11 * m, brim - 0.24 * m),
                    (x - 0.11 * m, brim - 0.24 * m),
                ],
                (26, 26, 30),
            )
            _bar(p, (x - 0.17 * m, brim), (x + 0.17 * m, brim), 0.04 * m, (26, 26, 30))
        elif hat in ("cap", "bowler"):
            felt = (40, 40, 44) if hat == "bowler" else (80, 72, 60)
            p.blob(x - hr * 1.05, hy - hr * 1.35, x + hr * 1.05, hy - hr * 0.2, felt)
        elif hat in ("bonnet", "scarf"):
            big = 1.25 if hat == "bonnet" else 1.15
            p.blob(x - hr * big, hy - hr * 1.4, x + hr * 1.1, hy + hr * 0.45, cloth)
            p.blob(x - hr * 0.6, hy - hr * 0.6, x + hr * 0.6, hy + hr * 0.72, SKIN)
        else:
            p.blob(x - hr, hy - hr * 1.15, x + hr, hy - hr * 0.3, hair)

    return _fill_painted(X, Y, draw, 1, 2.4, 0.4)


def _fill_chunks(a, b, step: float):
    """The line from a to b cut into pieces about `step` metres long."""
    n = max(1, round(math.dist(a, b) / step))

    def at(i: int) -> tuple[float, float]:
        return (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)

    return [(at(i), at(i + 1)) for i in range(n)]


def _fill_spans(total: float, gaps) -> list[tuple[float, float]]:
    """The stretches of a line `total` metres long left between its `gaps` (from, to)."""
    spans, s = [], 0.0
    for g0, g1 in sorted(gaps):
        if g0 > s:
            spans.append((s, g0))
        s = max(s, g1)
    if s < total:
        spans.append((s, total))
    return spans


# The low wall along a filler's outer edge, by its look: its stone or brick, how high it stands to
# its coping, the coping's stone, and whether iron railings stand on it.
WALLS: dict[str, tuple[RGB, float, RGB, bool]] = {
    "park": ((92, 88, 82), 0.6, (128, 124, 116), True),
    "square": ((104, 100, 96), 0.55, (140, 136, 128), True),
    "garden_stone": ((108, 100, 88), 0.8, (134, 128, 118), False),
    "garden_brick": ((126, 64, 48), 0.8, (138, 130, 120), False),
    "market": ((128, 66, 50), 1.1, (142, 134, 122), False),
    "market_stone": ((104, 98, 90), 1.1, (138, 132, 122), False),
}
# The iron railings standing on the walls of parks and squares.
RAILING: RGB = (40, 46, 44)


def _fill_low_wall(a, b, rng: random.Random, look, gaps=()) -> list[_FillThing]:
    """A low wall from a to b of stone or brick under a coping, iron railings on it if its look
    has them, a pier with a cap at each end and each side of a gap: in pieces laid in depth on
    their own."""
    colour, high, coping, railing = look
    brick = colour[0] > colour[1] + 40
    total = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / total, (b[1] - a[1]) / total
    nx, ny = -uy, ux
    if ny < 0:
        nx, ny = -nx, -ny
    along = math.degrees(math.atan2(uy, ux))
    out = []
    seed = rng.randrange(1 << 16)
    for s0, s1 in _fill_spans(total, gaps):
        p0 = (a[0] + ux * s0, a[1] + uy * s0)
        p1 = (a[0] + ux * s1, a[1] + uy * s1)
        for q0, q1 in _fill_chunks(p0, p1, 3.0):

            def draw(p: Painter, at_, q0=q0, q1=q1) -> None:
                length = math.dist(q0, q1)
                w = 0.22
                base = [
                    (q0[0] - nx * w, q0[1] - ny * w),
                    (q1[0] - nx * w, q1[1] - ny * w),
                    (q1[0] + nx * w, q1[1] + ny * w),
                    (q0[0] + nx * w, q0[1] + ny * w),
                ]
                _fill_prism(p, at_, base, 0, high, colour, shade(colour, 1.05))
                k = _fill_tone(nx, ny)
                course = 0.16 if brick else 0.24
                r = random.Random(seed + int(q0[0] * 7 + q0[1] * 13))
                joint = shade(colour, 0.68 * k)

                def face(t: float, z: float) -> Point:
                    return at_(q0[0] + ux * t + nx * w, q0[1] + uy * t + ny * w, z)

                z = course
                while z < high - 0.02:
                    _bar(p, face(0, z), face(length, z), 0.025 * M, joint)
                    z += course
                for row in range(int(high / course) + 1):
                    z0, z1 = row * course, min(high, (row + 1) * course)
                    t = (0.0 if row % 2 else (0.22 if brick else 0.35)) + r.uniform(0, 0.1)
                    while t < length:
                        _bar(p, face(t, z0), face(t, z1), 0.025 * M, joint)
                        if not brick and r.random() < 0.5:
                            c = face(t + 0.2, (z0 + z1) / 2)
                            stone = shade(colour, k * r.uniform(0.9, 1.12))
                            p.blob(
                                c[0] - 0.12 * M,
                                c[1] - 0.07 * M,
                                c[0] + 0.12 * M,
                                c[1] + 0.07 * M,
                                stone,
                            )
                        t += 0.44 if brick else r.uniform(0.45, 0.8)
                cw = 0.32
                cap = [
                    (q0[0] - nx * cw, q0[1] - ny * cw),
                    (q1[0] - nx * cw, q1[1] - ny * cw),
                    (q1[0] + nx * cw, q1[1] + ny * cw),
                    (q0[0] + nx * cw, q0[1] + ny * cw),
                ]
                _fill_prism(p, at_, cap, high, high + 0.1, coping, shade(coping, 1.1))
                if railing:
                    top = high + 0.1
                    t = 0.08
                    while t < length:
                        x0, y0 = at_(q0[0] + ux * t, q0[1] + uy * t, top)
                        x1, y1 = at_(q0[0] + ux * t, q0[1] + uy * t, top + 0.95)
                        _bar(p, (x0, y0), (x1, y1), 0.035 * M, RAILING)
                        p.polygon(
                            [(x1 - 0.035 * M, y1), (x1 + 0.035 * M, y1), (x1, y1 - 0.12 * M)],
                            (70, 78, 74),
                        )
                        t += 0.2
                    for z in (top + 0.12, top + 0.82):
                        _bar(p, at_(*q0, z), at_(*q1, z), 0.04 * M, RAILING)

            mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
            out.append(_fill_painted(mx, my, draw, 3.5, 3.0, 2.0))
        for t in (s0, s1):
            cx, cy = a[0] + ux * t, a[1] + uy * t

            def pier(p: Painter, at_, cx=cx, cy=cy) -> None:
                tall = high + (0.45 if railing else 0.3)
                _fill_prism(p, at_, _fill_rect(cx, cy, along, 0.55, 0.55), 0, tall, colour)
                cap = _fill_rect(cx, cy, along, 0.7, 0.7)
                _fill_prism(p, at_, cap, tall, tall + 0.12, coping, shade(coping, 1.1))
                x, y = at_(cx, cy, tall + 0.12)
                p.blob(x - 0.17 * M, y - 0.3 * M, x + 0.17 * M, y + 0.04 * M, shade(coping, 1.05))

            out.append(_fill_painted(cx, cy, pier, 1.5, 2.8, 1))
    return out


def _fill_laundry(
    X: float, Y: float, along: float, rng: random.Random, wash: Sequence[RGB] | None = None
) -> _FillThing:
    """Washing hung out to dry on a line between two forked props, in the colours `wash` if
    given."""
    ux, uy = _fill_unit(along)
    half = 2.1
    a = (X - ux * half, Y - uy * half)
    b = (X + ux * half, Y + uy * half)
    wash = wash or [
        (244, 244, 240),
        (236, 236, 228),
        (130, 160, 206),
        (226, 96, 84),
        (240, 236, 214),
        (200, 210, 220),
    ]
    pieces = []
    t = 0.06
    while t < 0.92:
        w = rng.uniform(0.1, 0.22)
        pieces.append((t, w, rng.choice(wash), rng.uniform(0.45, 0.85)))
        t += w + rng.uniform(0.03, 0.08)

    def draw(p: Painter, at_) -> None:
        for q in (a, b):
            _bar(p, at_(*q, 0), at_(*q, 2.1), 0.1 * M, (120, 100, 78))
            fork = (
                at_(q[0] - uy * 0.3, q[1] + ux * 0.3, 2.0),
                at_(q[0] + uy * 0.3, q[1] - ux * 0.3, 2.0),
            )
            _bar(p, *fork, 0.06 * M, (120, 100, 78))
        line = [
            at_(
                a[0] + (b[0] - a[0]) * t,
                a[1] + (b[1] - a[1]) * t,
                2.0 - 0.18 * math.sin(math.pi * t),
            )
            for t in np.linspace(0, 1, 13)
        ]
        for q0, q1 in pairwise(line):
            _bar(p, q0, q1, 0.025 * M, (215, 215, 210))
        for t, w, c, drop in pieces:
            i0, i1 = int(t * 12), min(12, int((t + w) * 12))
            if i1 > i0:
                q0, q1 = line[i0], line[i1]
                d = drop * M
                p.polygon([q0, q1, (q1[0], q1[1] + d), (q0[0], q0[1] + d)], shade(c, 0.97))
                p.polygon(
                    [
                        (q0[0], q0[1] + d * 0.85),
                        (q1[0], q1[1] + d * 0.85),
                        (q1[0], q1[1] + d),
                        (q0[0], q0[1] + d),
                    ],
                    shade(c, 0.82),
                )

    return _fill_painted(X, Y, draw, 3.5, 3.5, 2.5)


def _fill_well(X: float, Y: float, along: float) -> _FillThing:
    """A village well under a sweep: a forked post with a long pole pivoting on it, its bucket
    hanging over the well's wooden curb."""
    ux, uy = _fill_unit(along)
    post = (X - ux * 2.6, Y - uy * 2.6)
    tail = (post[0] - ux * 2.4, post[1] - uy * 2.4)
    wood = (112, 90, 64)

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, _fill_rect(X, Y, along, 1.3, 1.3), 0, 0.85, (122, 96, 66), (98, 78, 54))
        p.polygon([at_(*c, 0.86) for c in _fill_rect(X, Y, along, 0.9, 0.9)], (30, 34, 40))
        _bar(p, at_(*post, 0), at_(*post, 3.9), 0.2 * M, wood)
        for s in (-0.18, 0.18):
            fork = at_(post[0] - uy * s * 1.6, post[1] + ux * s * 1.6, 4.3)
            _bar(p, at_(post[0] - uy * s, post[1] + ux * s, 3.6), fork, 0.1 * M, wood)
        _bar(p, at_(*tail, 1.9), at_(X, Y, 6.4), 0.12 * M, (150, 124, 90))
        x, y = at_(*tail, 1.8)
        p.blob(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.25 * M, (128, 124, 116))
        _bar(p, at_(X, Y, 6.4), at_(X, Y, 1.25), 0.05 * M, (100, 84, 64))
        x, y = at_(X, Y, 1.1)
        p.polygon(
            [
                (x - 0.18 * M, y - 0.25 * M),
                (x + 0.18 * M, y - 0.25 * M),
                (x + 0.14 * M, y + 0.1 * M),
                (x - 0.14 * M, y + 0.1 * M),
            ],
            (110, 86, 60),
        )

    return _fill_painted(X, Y, draw, 7, 8, 3)


def _fill_skeps(X: float, Y: float, along: float) -> _FillThing:
    """Straw beehives on a plank bench."""
    ux, uy = _fill_unit(along)
    straw = (204, 168, 96)

    def draw(p: Painter, at_) -> None:
        a, b = (X - ux * 1.4, Y - uy * 1.4), (X + ux * 1.4, Y + uy * 1.4)
        for q in (a, b):
            _bar(p, at_(*q, 0), at_(*q, 0.45), 0.08 * M, (90, 70, 50))
        _bar(p, at_(*a, 0.45), at_(*b, 0.45), 0.2 * M, (130, 104, 72))
        for t in (-1.0, 0.0, 1.0):
            x, y = at_(X + ux * t, Y + uy * t, 0.5)
            p.blob(x - 0.36 * M, y - 0.75 * M, x + 0.36 * M, y + 0.06 * M, straw)
            p.blob(x + 0.02 * M, y - 0.68 * M, x + 0.36 * M, y + 0.04 * M, shade(straw, 0.82))
            for z in (0.15, 0.32, 0.5):
                w = 0.33 * M * (1 - z * 0.5)
                _bar(p, (x - w, y - z * M), (x + w, y - z * M), 0.03 * M, shade(straw, 0.7))
            p.blob(x - 0.07 * M, y - 0.12 * M, x + 0.07 * M, y, (50, 40, 30))

    return _fill_painted(X, Y, draw, 2.5, 2, 1.5)


def _fill_shed(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A garden shed of boards under a pitched roof."""
    wall = rng.choice(((128, 96, 64), (112, 90, 70), (150, 120, 84)))
    roof = rng.choice(((84, 78, 74), (98, 70, 58), (176, 144, 86)))

    def draw(p: Painter, at_) -> None:
        _fill_gable_house(p, at_, X, Y, along, (3.2, 2.4, 2.1, 1.1), wall, roof, (70, 54, 40))

    return _fill_painted(X, Y, draw, 4, 5, 3)


def _fill_woodpile(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """Split logs stacked against a frame, their cut ends to the front."""
    tones = [rng.uniform(0.85, 1.1) for _ in range(45)]

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, _fill_rect(X, Y, along, 2.6, 0.8), 0, 1.1, (120, 92, 62), (110, 84, 58))
        ux, uy = _fill_unit(along)
        nx, ny = -uy, ux
        s = 1 if ny > 0 else -1
        for row in range(5):
            for i in range(9):
                t = -1.2 + i * 0.3 + (0.15 if row % 2 else 0)
                x, y = at_(X + ux * t + nx * 0.4 * s, Y + uy * t + ny * 0.4 * s, 0.12 + row * 0.21)
                r = 0.12 * M
                p.blob(x - r, y - r, x + r, y + r, shade((186, 146, 96), tones[row * 9 + i]))
                p.blob(x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35, (150, 110, 70))

    return _fill_painted(X, Y, draw, 3, 2.5, 2)


def _fill_hens(X: float, Y: float, rng: random.Random, n: int = 5) -> _FillThing:
    """Hens scratching about, drawn twice their size like every farm animal."""
    spots = [
        (
            rng.uniform(-2.5, 2.5),
            rng.uniform(-2, 2),
            rng.choice(((240, 236, 226), (176, 104, 56), (150, 80, 46), (236, 230, 220))),
            rng.choice((-1, 1)),
        )
        for _ in range(n)
    ]

    def draw(p: Painter, at_) -> None:
        for dx, dy, c, turn in sorted(spots, key=lambda q: q[1]):
            x, y = at_(X + dx, Y + dy)
            m = M * 2
            p.blob(x - 0.16 * m, y - 0.03 * m, x + 0.18 * m, y + 0.04 * m, (30, 36, 24), 60)
            p.blob(x - 0.17 * m, y - 0.3 * m, x + 0.15 * m, y - 0.08 * m, c)
            p.blob(x - 0.05 * m, y - 0.2 * m, x + 0.15 * m, y - 0.08 * m, shade(c, 0.82))
            hx = x + turn * 0.15 * m
            p.blob(hx - 0.06 * m, y - 0.4 * m, hx + 0.06 * m, y - 0.27 * m, c)
            p.blob(hx - 0.03 * m, y - 0.45 * m, hx + 0.03 * m, y - 0.38 * m, (210, 40, 36))
            beak = (hx + turn * 0.1 * m, y - 0.33 * m)
            _bar(p, (hx + turn * 0.05 * m, y - 0.34 * m), beak, 0.03 * m, (230, 170, 50))
            tx = x - turn * 0.17 * m
            tail = [
                (tx, y - 0.22 * m),
                (tx - turn * 0.08 * m, y - 0.38 * m),
                (tx + turn * 0.04 * m, y - 0.3 * m),
            ]
            p.polygon(tail, shade(c, 0.9))

    return _fill_painted(X, Y, draw, 4, 2, 3)


def _fill_tall_flowers(
    X: float, Y: float, along: float, rng: random.Random, kind: str, length: float = 4.0
) -> _FillThing:
    """Hollyhocks or sunflowers standing in a row along a wall or a bed."""
    ux, uy = _fill_unit(along)
    n = max(2, int(length / 0.6))
    stems = [
        (
            X + ux * (i / (n - 1) - 0.5) * length + rng.uniform(-0.15, 0.15),
            Y + uy * (i / (n - 1) - 0.5) * length + rng.uniform(-0.15, 0.15),
            rng.uniform(1.5, 2.2),
            rng.choice(
                ((226, 90, 140), (236, 200, 210), (180, 40, 70), (250, 232, 120), (200, 60, 50))
            ),
            [rng.uniform(0.85, 1.1) for _ in range(12)],
        )
        for i in range(n)
    ]

    def draw(p: Painter, at_) -> None:
        for sx, sy, tall, c, tones in sorted(stems, key=lambda q: q[1]):
            _bar(p, at_(sx, sy, 0), at_(sx, sy, tall), 0.05 * M, (70, 110, 50))
            for z in np.arange(0.3, tall * 0.7, 0.35):
                x, y = at_(sx, sy, z)
                p.blob(x - 0.16 * M, y - 0.08 * M, x + 0.16 * M, y + 0.08 * M, (64, 104, 48))
            if kind == "sunflower":
                x, y = at_(sx, sy, tall)
                p.blob(x - 0.2 * M, y - 0.2 * M, x + 0.2 * M, y + 0.2 * M, (240, 190, 40))
                p.blob(x - 0.08 * M, y - 0.08 * M, x + 0.08 * M, y + 0.08 * M, (90, 60, 30))
            else:
                for i, z in enumerate(np.arange(tall * 0.55, tall, 0.12)):
                    x, y = at_(sx, sy, z)
                    r = 0.1 * M * (1.2 - (z / tall) * 0.6)
                    p.blob(x - r, y - r, x + r, y + r, shade(c, tones[i % 12]))

    return _fill_painted(X, Y, draw, length / 2 + 1.5, 3, 2)


def _fill_bean_poles(
    X: float, Y: float, along: float, rng: random.Random, length: float = 4.0
) -> _FillThing:
    """Runner beans climbing a row of wigwams of poles."""
    ux, uy = _fill_unit(along)
    n = max(2, int(length / 0.9))
    tones = [rng.uniform(0.75, 1.15) for _ in range(n * 10)]

    def draw(p: Painter, at_) -> None:
        for i in range(n):
            t = (i / (n - 1) - 0.5) * length
            cx, cy = X + ux * t, Y + uy * t
            for dx, dy in ((-0.3, -0.2), (0.3, -0.2), (0, 0.3)):
                _bar(p, at_(cx + dx, cy + dy, 0), at_(cx, cy, 2.3), 0.05 * M, (140, 116, 80))
            for j, z in enumerate(np.arange(0.2, 2.1, 0.22)):
                x, y = at_(cx, cy, z)
                w = 0.32 * (1 - z / 2.6) * M
                p.blob(
                    x - w, y - 0.1 * M, x + w, y + 0.1 * M, shade((70, 116, 52), tones[i * 10 + j])
                )

    return _fill_painted(X, Y, draw, length / 2 + 1.5, 3, 2)


# What the market sells, each in a few colours.
GOODS: dict[str, list[RGB]] = {
    "apples": [(196, 40, 36), (220, 70, 40), (170, 30, 30)],
    "pears": [(196, 190, 80), (176, 172, 70)],
    "cabbage": [(120, 160, 100), (100, 146, 92)],
    "carrots": [(232, 120, 40), (214, 100, 30)],
    "potatoes": [(170, 136, 92), (150, 118, 80)],
    "bread": [(206, 150, 82), (186, 128, 66)],
    "cheese": [(240, 206, 100), (226, 190, 80)],
    "fish": [(180, 190, 196), (150, 160, 170)],
    "flowers": [(230, 60, 70), (250, 210, 60), (240, 240, 240), (200, 90, 190)],
    "plums": [(90, 50, 110), (70, 40, 90)],
    "eggs": [(240, 234, 220), (226, 210, 180)],
}
# The stripes of the stalls' awnings: a colour and the pale one between.
AWNINGS: list[tuple[RGB, RGB]] = [
    ((186, 46, 42), (238, 232, 220)),
    ((46, 100, 64), (236, 230, 216)),
    ((40, 70, 140), (236, 232, 222)),
    ((210, 160, 50), (150, 70, 40)),
    ((120, 60, 110), (236, 228, 210)),
    ((200, 96, 40), (240, 230, 200)),
]


def _fill_pile(
    p: Painter, at_, cx, cy, z, rx, ry, goods: str, rng: random.Random, size=0.14
) -> None:
    """A heap of `goods` `rx` by `ry` metres round (cx, cy), `z` up."""
    colours = GOODS[goods]
    n = int(rx * ry * 90) + 6
    pts = sorted(
        (
            (cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry), z + rng.uniform(0, 0.12))
            for _ in range(n)
        ),
        key=lambda q: q[1] - q[2],
    )
    for X, Y, zz in pts:
        x, y = at_(X, Y, zz)
        r = size * M * rng.uniform(0.8, 1.2)
        c = rng.choice(colours)
        p.blob(x - r, y - r * 0.85, x + r, y + r * 0.85, shade(c, 0.85))
        p.blob(x - r * 0.75, y - r * 0.8, x + r * 0.4, y + r * 0.3, c)


def _fill_crates(X: float, Y: float, rng: random.Random) -> _FillThing:
    """Three crates of produce, one stacked on the others."""
    seed = rng.randrange(1 << 16)

    def draw(p: Painter, at_) -> None:
        r = random.Random(seed)
        for dx, dy, z in ((0, 0, 0), (0.6, 0.1, 0), (0.25, 0.05, 0.45)):
            base = _fill_rect(X + dx, Y + dy, 20, 0.55, 0.42)
            _fill_prism(p, at_, base, z, z + 0.42, (176, 140, 90), (160, 126, 80))
            _fill_pile(p, at_, X + dx, Y + dy, z + 0.42, 0.18, 0.12, r.choice(list(GOODS)), r, 0.1)

    return _fill_painted(X, Y, draw, 1.5, 1.6, 1)


def _fill_barrel(X: float, Y: float) -> _FillThing:
    """A barrel standing on end, bound with iron hoops."""

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.32, 0, 0.9, (140, 96, 56), (120, 84, 50), n=14)
        for z in (0.12, 0.45, 0.78):
            pts = [
                at_(X + 0.33 * math.cos(t), Y + 0.33 * math.sin(t), z)
                for t in np.linspace(0, math.pi, 9)
            ]
            for a, b in pairwise(pts):
                _bar(p, a, b, 0.05 * M, (60, 56, 52))

    return _fill_painted(X, Y, draw, 1, 1.4, 0.8)


def _fill_sacks(X: float, Y: float, rng: random.Random) -> _FillThing:
    """Three full sacks of meal leaning together."""
    colours = [rng.choice(((200, 180, 140), (186, 164, 120))) for _ in range(3)]

    def draw(p: Painter, at_) -> None:
        for (dx, dy), c in zip(((0, 0), (0.55, 0.15), (0.25, 0.4)), colours, strict=True):
            x, y = at_(X + dx, Y + dy)
            p.blob(x - 0.26 * M, y - 0.75 * M, x + 0.26 * M, y + 0.05 * M, c)
            p.blob(x + 0.02 * M, y - 0.7 * M, x + 0.26 * M, y, shade(c, 0.8))
            p.blob(x - 0.1 * M, y - 0.85 * M, x + 0.1 * M, y - 0.68 * M, shade(c, 0.9))

    return _fill_painted(X, Y, draw, 1.5, 1.2, 1)


# The water of a fountain's basin.
WATER: RGB = (66, 108, 126)


def _fill_fountain(cv: _FillCanvas, X: float, Y: float, r: float) -> _FillThing:
    """A fountain of stone: a round basin of water round a pillar carrying a bowl that spills
    into it, with a jet on top. Lays its shadow on the ground."""
    _fill_shadow(cv, X, Y, r * 1.05, r * 1.05, 0.22, r * 0.25, r * 0.15)
    rim_h, water_h = 0.65, 0.45
    inner = r - 0.45

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(
            p, at_, X, Y, r + 0.35, 0, 0.18, shade(GRANITE, 0.95), shade(GRANITE, 1.05), n=40
        )
        _fill_cylinder(p, at_, X, Y, r, 0.18, rim_h, STONE, None, n=40)
        p.polygon([at_(*q, rim_h) for q in _fill_disc(X, Y, r, 48)], shade(STONE, 1.12))
        p.polygon([at_(*q, rim_h) for q in _fill_disc(X, Y, inner, 48)], shade(STONE, 0.7))
        top = [
            at_(X + inner * math.cos(t), Y - inner * math.sin(t), water_h)
            for t in np.linspace(0, math.pi, 25)
        ]
        bot = [
            at_(X + inner * math.cos(t), Y - inner * math.sin(t), rim_h)
            for t in np.linspace(math.pi, 2 * math.pi, 25)
        ]
        p.polygon(top + bot, WATER)
        for k in range(5):
            rr = inner * (0.35 + 0.13 * k)
            pts = [
                at_(X + rr * math.cos(t), Y + rr * math.sin(t), water_h + 0.01)
                for t in np.linspace(0.15 * math.pi, 0.85 * math.pi, 12)
            ]
            for a, b in pairwise(pts):
                _bar(p, a, b, 0.05 * M, (120, 170, 190) if k % 2 else (90, 138, 158))
        for t in np.linspace(1.1 * math.pi, 1.9 * math.pi, 6):
            q = at_(X + inner * 0.75 * math.cos(t), Y + inner * 0.75 * math.sin(t), water_h)
            p.blob(
                q[0] - 0.5 * M, q[1] - 0.06 * M, q[0] + 0.5 * M, q[1] + 0.06 * M, (150, 196, 214)
            )
        _fill_cylinder(p, at_, X, Y, 0.8, water_h, 0.8, STONE, shade(STONE, 1.08), n=18)
        _fill_cylinder(p, at_, X, Y, 0.32, 0.8, 2.2, STONE, None, n=14)
        bowl = min(1.7, r * 0.42)
        for i in range(6):
            _fill_cylinder(
                p,
                at_,
                X,
                Y,
                0.45 + (bowl - 0.45) * (i + 1) / 6,
                1.95 + i * 0.05,
                2.0 + i * 0.05,
                STONE,
                None,
            )
        p.polygon([at_(*q, 2.27) for q in _fill_disc(X, Y, bowl, 32)], shade(STONE, 1.1))
        p.polygon([at_(*q, 2.24) for q in _fill_disc(X, Y, bowl - 0.18, 32)], (78, 124, 142))
        for t in np.linspace(0.05 * math.pi, 0.95 * math.pi, 11):
            a = at_(X + bowl * math.cos(t), Y + bowl * math.sin(t), 2.22)
            b = at_(
                X + (bowl + 0.25) * math.cos(t), Y + (bowl + 0.25) * math.sin(t), water_h + 0.05
            )
            p.glaze(
                [
                    (a[0] - 0.12 * M, a[1]),
                    (a[0] + 0.12 * M, a[1]),
                    (b[0] + 0.16 * M, b[1]),
                    (b[0] - 0.16 * M, b[1]),
                ],
                (226, 240, 246),
                0.45,
            )
            p.blob(
                b[0] - 0.3 * M,
                b[1] - 0.1 * M,
                b[0] + 0.3 * M,
                b[1] + 0.12 * M,
                (214, 234, 242),
                150,
            )
        _fill_cylinder(p, at_, X, Y, 0.18, 2.27, 2.9, STONE, None, n=10)
        p.polygon([at_(*q, 2.92) for q in _fill_disc(X, Y, 0.45, 18)], shade(STONE, 1.08))
        x, y = at_(X, Y, 2.95)
        jet = y - 1.4 * M
        p.glaze(
            [(x - 0.07 * M, y), (x + 0.07 * M, y), (x + 0.03 * M, jet), (x - 0.03 * M, jet)],
            (240, 248, 250),
            0.85,
        )
        for k in range(10):
            ang = k / 10 * math.tau
            x1, y1 = at_(X + 0.5 * math.cos(ang), Y + 0.5 * math.sin(ang), 3.6)
            x2, y2 = at_(X + 0.55 * math.cos(ang), Y + 0.55 * math.sin(ang), 2.95)
            p.glaze([(x, jet), (x1, y1), (x2, y2), (x1 + 0.05 * M, y1)], (230, 242, 248), 0.35)

    return _fill_painted(X, Y, draw, r + 2, 5.5, r + 2)


# A statue's bronze, gone green.
BRONZE: RGB = (92, 144, 126)


def _fill_statue(cv: _FillCanvas, X: float, Y: float, tall: float = 2.2) -> _FillThing:
    """A bronze statue gone green, its arm raised, on a stepped granite plinth."""
    _fill_shadow(cv, X, Y, 1.8, 1.8, 0.22)

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 2.6, 2.6), 0, 0.3, GRANITE, shade(GRANITE, 1.1))
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 2.2, 2.2), 0.3, 0.55, GRANITE, shade(GRANITE, 1.1))
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 1.5, 1.5), 0.55, 2.5, STONE)
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 1.8, 1.8), 2.5, 2.75, STONE, shade(STONE, 1.12))
        plaque = [
            at_(X - 0.4, Y + 0.76, 1.2),
            at_(X + 0.4, Y + 0.76, 1.2),
            at_(X + 0.4, Y + 0.76, 1.8),
            at_(X - 0.4, Y + 0.76, 1.8),
        ]
        p.polygon(plaque, (170, 150, 110))
        x, y = at_(X, Y, 2.75)
        m = M * tall / 2.2
        p.polygon(
            [
                (x - 0.42 * m, y),
                (x + 0.42 * m, y),
                (x + 0.25 * m, y - 1.2 * m),
                (x - 0.25 * m, y - 1.2 * m),
            ],
            BRONZE,
        )
        p.polygon(
            [
                (x + 0.05 * m, y),
                (x + 0.42 * m, y),
                (x + 0.25 * m, y - 1.2 * m),
                (x + 0.05 * m, y - 1.2 * m),
            ],
            shade(BRONZE, 0.7),
        )
        p.polygon(
            [
                (x - 0.27 * m, y - 1.2 * m),
                (x + 0.27 * m, y - 1.2 * m),
                (x + 0.22 * m, y - 1.75 * m),
                (x - 0.22 * m, y - 1.75 * m),
            ],
            shade(BRONZE, 1.05),
        )
        p.polygon(
            [
                (x + 0.05 * m, y - 1.2 * m),
                (x + 0.27 * m, y - 1.2 * m),
                (x + 0.22 * m, y - 1.75 * m),
                (x + 0.05 * m, y - 1.75 * m),
            ],
            shade(BRONZE, 0.72),
        )
        _bar(
            p, (x - 0.24 * m, y - 1.7 * m), (x - 0.5 * m, y - 2.3 * m), 0.13 * m, shade(BRONZE, 1.1)
        )
        _bar(
            p,
            (x + 0.24 * m, y - 1.7 * m),
            (x + 0.3 * m, y - 1.15 * m),
            0.13 * m,
            shade(BRONZE, 0.75),
        )
        p.blob(x - 0.14 * m, y - 2.08 * m, x + 0.14 * m, y - 1.76 * m, shade(BRONZE, 1.08))
        p.blob(x + 0.0 * m, y - 2.04 * m, x + 0.14 * m, y - 1.78 * m, shade(BRONZE, 0.75))

    return _fill_painted(X, Y, draw, 2.5, 6, 2)


def _fill_pump(cv: _FillCanvas, X: float, Y: float, along: float) -> _FillThing:
    """A town pump of cast iron over a granite trough."""
    _fill_shadow(cv, X, Y, 1.4, 1.0, 0.2)
    ux, uy = _fill_unit(along)

    def draw(p: Painter, at_) -> None:
        tx, ty = X + ux * 0.9, Y + uy * 0.9
        _fill_prism(
            p, at_, _fill_rect(tx, ty, along, 1.8, 0.8), 0, 0.6, GRANITE, shade(GRANITE, 1.1)
        )
        p.polygon([at_(*c, 0.6) for c in _fill_rect(tx, ty, along, 1.5, 0.5)], (70, 108, 124))
        _fill_cylinder(p, at_, X, Y, 0.3, 0, 0.3, STONE, shade(STONE, 1.1), n=12)
        _fill_cylinder(p, at_, X, Y, 0.17, 0.3, 1.9, IRON_GREEN, None, n=12)
        _fill_cylinder(p, at_, X, Y, 0.24, 1.9, 2.05, IRON_GREEN, shade(IRON_GREEN, 1.3), n=12)
        x, y = at_(X, Y, 2.05)
        p.blob(x - 0.12 * M, y - 0.3 * M, x + 0.12 * M, y, shade(IRON_GREEN, 1.2))
        _bar(p, at_(X, Y, 1.3), at_(X + ux * 0.6, Y + uy * 0.6, 1.15), 0.09 * M, IRON_GREEN)
        grip = (X - ux * 0.3 - uy * 0.2, Y - uy * 0.3 + ux * 0.2)
        _bar(p, at_(X, Y, 1.9), at_(*grip, 2.6), 0.06 * M, IRON)
        _bar(
            p,
            at_(*grip, 2.6),
            at_(X - ux * 1.1 - uy * 0.2, Y - uy * 1.1 + ux * 0.2, 1.9),
            0.06 * M,
            IRON,
        )

    return _fill_painted(X, Y, draw, 2.5, 3.5, 2)


def _fill_bandstand(cv: _FillCanvas, X: float, Y: float, roof: RGB, r: float = 3.6) -> _FillThing:
    """An octagonal bandstand: a raised floor on a plinth, slender white columns with a railing
    between them and a pointed roof with a gilt finial."""
    _fill_shadow(cv, X, Y, r * 1.2, r * 1.2, 0.25, r * 0.5, r * 0.3)

    def ring(radius: float) -> list[tuple[float, float]]:
        return [
            (
                X + radius * math.cos(math.radians(22.5 + 45 * i)),
                Y + radius * math.sin(math.radians(22.5 + 45 * i)),
            )
            for i in range(8)
        ]

    white = (236, 234, 226)

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, ring(r), 0, 0.9, (226, 220, 206), (196, 170, 130))
        _fill_prism(
            p, at_, _fill_rect(X, Y + r + 0.4, 0, 1.6, 0.8), 0, 0.45, STONE, shade(STONE, 1.1)
        )
        cols = ring(r - 0.25)
        for c in sorted(cols, key=lambda q: q[1]):
            _bar(p, at_(*c, 0.9), at_(*c, 3.8), 0.12 * M, white)
        for i in range(8):
            a, b = cols[i], cols[(i + 1) % 8]
            if (a[1] + b[1]) / 2 > Y and not (a[1] > Y + r * 0.85 and b[1] > Y + r * 0.85):
                for z in (1.3, 1.85):
                    _bar(p, at_(*a, z), at_(*b, z), 0.05 * M, white)
                for t in np.linspace(0.1, 0.9, 6):
                    q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                    _bar(p, at_(*q, 1.3), at_(*q, 1.85), 0.03 * M, white)
        eave = ring(r + 0.4)
        apex = at_(X, Y, 6.4)
        facets = []
        for i in range(8):
            a, b = eave[i], eave[(i + 1) % 8]
            facets.append(((a[1] + b[1]) / 2 - Y, a, b, (a[0] + b[0]) / 2 - X))
        for my, a, b, mx in sorted(facets, key=lambda f: f[0]):
            k = 0.72 + 0.42 * max(0.0, (-0.7 * mx + 0.7 * my) / (r + 0.4) + 0.35)
            p.polygon([at_(*a, 3.85), at_(*b, 3.85), apex], shade(roof, min(1.2, k)))
        for i in range(8):
            a, b = eave[i], eave[(i + 1) % 8]
            if (a[1] + b[1]) / 2 > Y - 0.5:
                p.polygon(
                    [at_(*a, 3.85), at_(*b, 3.85), at_(*b, 3.6), at_(*a, 3.6)], (236, 232, 222)
                )
        _bar(p, apex, (apex[0], apex[1] - 0.6 * M), 0.08 * M, (220, 190, 90))
        p.blob(
            apex[0] - 0.12 * M,
            apex[1] - 0.75 * M,
            apex[0] + 0.12 * M,
            apex[1] - 0.5 * M,
            (230, 196, 90),
        )

    return _fill_painted(X, Y, draw, r + 2, 8, r + 2)


def _fill_column_ads(cv: _FillCanvas, X: float, Y: float) -> _FillThing:
    """An advertising column pasted with posters under a domed cap."""
    _fill_shadow(cv, X, Y, 0.8, 0.8, 0.22)
    posters = [(230, 220, 190), (200, 70, 50), (240, 200, 90), (90, 120, 170), (236, 236, 230)]

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.65, 0, 0.25, IRON_GREEN, None, n=18)
        n = 18
        pts = _fill_disc(X, Y, 0.58, n)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            mx, my = (a[0] + b[0]) / 2 - X, (a[1] + b[1]) / 2 - Y
            if my <= 0:
                continue
            for z0, z1 in ((0.25, 1.3), (1.3, 2.4), (2.4, 3.1)):
                c = posters[(i // 3 + int(z0 * 3)) % len(posters)]
                p.polygon(
                    [at_(*a, z0), at_(*b, z0), at_(*b, z1), at_(*a, z1)],
                    shade(c, _fill_tone(mx, my)),
                )
        _fill_cylinder(p, at_, X, Y, 0.7, 3.1, 3.25, IRON_GREEN, shade(IRON_GREEN, 1.2), n=18)
        x, y = at_(X, Y, 3.25)
        p.blob(x - 0.55 * M, y - 0.5 * M, x + 0.55 * M, y + 0.25 * M, shade(IRON_GREEN, 1.1))
        p.blob(x - 0.1 * M, y - 0.75 * M, x + 0.1 * M, y - 0.5 * M, (220, 190, 90))

    return _fill_painted(X, Y, draw, 1.5, 4.5, 1)


def _fill_urn(X: float, Y: float, rng: random.Random, flower: RGB) -> _FillThing:
    """A stone urn on a pedestal, spilling flowers."""
    dots = [(rng.uniform(-0.38, 0.38), rng.uniform(-0.38, 0.1)) for _ in range(16)]

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 0.7, 0.7), 0, 0.6, STONE, shade(STONE, 1.1))
        _fill_cylinder(p, at_, X, Y, 0.15, 0.6, 0.8, STONE, None, n=10)
        for i in range(5):
            _fill_cylinder(
                p, at_, X, Y, 0.2 + 0.07 * i, 0.8 + 0.08 * i, 0.88 + 0.08 * i, STONE, None, n=14
            )
        x, y = at_(X, Y, 1.2)
        p.blob(x - 0.45 * M, y - 0.4 * M, x + 0.45 * M, y + 0.15 * M, (64, 104, 48))
        for dx, dy in dots:
            cx, cy = x + dx * M, y + dy * M
            p.blob(cx - 0.08 * M, cy - 0.08 * M, cx + 0.08 * M, cy + 0.08 * M, flower)

    return _fill_painted(X, Y, draw, 1, 2, 1)


def _fill_tub(X: float, Y: float, rng: random.Random) -> _FillThing:
    """A wooden tub planted with a mound of flowers."""
    c = rng.choice(((220, 60, 70), (240, 190, 60), (230, 230, 240), (200, 90, 170)))
    dots = [(rng.uniform(-0.42, 0.42), rng.uniform(-0.4, 0.08)) for _ in range(14)]

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.45, 0, 0.6, (90, 110, 96), shade((90, 110, 96), 0.7), n=12)
        x, y = at_(X, Y, 0.6)
        p.blob(x - 0.5 * M, y - 0.45 * M, x + 0.5 * M, y + 0.15 * M, (66, 106, 50))
        for dx, dy in dots:
            cx, cy = x + dx * M, y + dy * M
            p.blob(cx - 0.08 * M, cy - 0.08 * M, cx + 0.08 * M, cy + 0.08 * M, c)

    return _fill_painted(X, Y, draw, 1, 1.5, 0.8)


def _fill_kiosk(cv: _FillCanvas, X: float, Y: float, rng: random.Random) -> _FillThing:
    """A little hexagonal kiosk selling newspapers and flowers under a pointed roof."""
    _fill_shadow(cv, X, Y, 1.6, 1.4, 0.25)
    wall = rng.choice(((70, 96, 80), (120, 60, 50), (60, 70, 100)))

    def draw(p: Painter, at_) -> None:
        hexa = _fill_disc(X, Y, 1.2, 6)
        _fill_prism(p, at_, hexa, 0, 2.3, wall)
        for i in range(6):
            a, b = hexa[i], hexa[(i + 1) % 6]
            if (a[1] + b[1]) / 2 > Y:
                m0 = (a[0] + (b[0] - a[0]) * 0.15, a[1] + (b[1] - a[1]) * 0.15)
                m1 = (a[0] + (b[0] - a[0]) * 0.85, a[1] + (b[1] - a[1]) * 0.85)
                p.polygon(
                    [at_(*m0, 1.0), at_(*m1, 1.0), at_(*m1, 1.95), at_(*m0, 1.95)], (236, 226, 190)
                )
                p.polygon(
                    [at_(*m0, 0.9), at_(*m1, 0.9), at_(*m1, 1.0), at_(*m0, 1.0)], shade(wall, 1.3)
                )
        eave = _fill_disc(X, Y, 1.55, 6)
        apex = at_(X, Y, 3.6)
        facets = sorted(
            (((a[1] + b[1]) / 2), a, b) for a, b in zip(eave, eave[1:] + eave[:1], strict=True)
        )
        for my, a, b in facets:
            mx = (a[0] + b[0]) / 2 - X
            k = 0.75 + 0.35 * max(0.0, (-0.7 * mx + 0.7 * (my - Y)) / 1.55 + 0.3)
            p.polygon([at_(*a, 2.3), at_(*b, 2.3), apex], shade((70, 110, 96), min(1.2, k)))
        _bar(p, apex, (apex[0], apex[1] - 0.5 * M), 0.07 * M, (220, 190, 90))

    return _fill_painted(X, Y, draw, 2.5, 5, 2)


def _fill_market_cross(cv: _FillCanvas, X: float, Y: float) -> _FillThing:
    """A stone market cross on three octagonal steps."""
    _fill_shadow(cv, X, Y, 2.4, 2.0, 0.22)

    def draw(p: Painter, at_) -> None:
        for r, z0 in ((2.2, 0.0), (1.6, 0.3), (1.0, 0.6)):
            pts = [
                (
                    X + r * math.cos(math.radians(22.5 + 45 * j)),
                    Y + r * math.sin(math.radians(22.5 + 45 * j)),
                )
                for j in range(8)
            ]
            _fill_prism(p, at_, pts, z0, z0 + 0.3, GRANITE, shade(GRANITE, 1.12))
        _fill_cylinder(p, at_, X, Y, 0.28, 0.9, 5.2, STONE, None, n=10)
        x, y = at_(X, Y, 4.5)
        _bar(p, (x - 0.75 * M, y), (x + 0.75 * M, y), 0.3 * M, shade(STONE, 1.02))
        _bar(
            p, (x - 0.75 * M, y + 0.1 * M), (x + 0.75 * M, y + 0.1 * M), 0.1 * M, shade(STONE, 0.8)
        )
        top = at_(X, Y, 5.2)
        p.blob(
            top[0] - 0.18 * M,
            top[1] - 0.22 * M,
            top[0] + 0.18 * M,
            top[1] + 0.08 * M,
            shade(STONE, 1.1),
        )

    return _fill_painted(X, Y, draw, 3, 7, 3)


# Market stalls and carts are drawn MARKET_SCALE times their true size so they read from the
# middle zoom, as the game draws what could not be read at its true size bigger.
MARKET_SCALE = 1.6
# What the stalls sell, in turn along a row.
THEMES = ("veg", "fruit", "bread", "cloth", "pots", "fish", "flowers", "cheese", "veg", "fruit")
BRIGHT: list[RGB] = [
    (196, 40, 44),
    (232, 196, 60),
    (60, 90, 170),
    (240, 240, 232),
    (150, 50, 120),
    (70, 130, 80),
    (230, 120, 40),
    (120, 60, 40),
]


def _fill_basket(
    p: Painter, at_, X, Y, z, r, goods: list[RGB], rng: random.Random, crate=False
) -> None:
    """A wicker basket or a wooden crate heaped with `goods` (a list of colours) at (X, Y, z)."""
    x, y = at_(X, Y, z)
    m = M
    if crate:
        p.polygon(
            [
                (x - r * m, y - 0.05 * m),
                (x + r * m, y - 0.05 * m),
                (x + r * m, y + 0.22 * m),
                (x - r * m, y + 0.22 * m),
            ],
            (170, 132, 86),
        )
        p.polygon(
            [
                (x - r * m, y - 0.05 * m),
                (x + r * m, y - 0.05 * m),
                (x + r * 0.8 * m, y - 0.25 * m),
                (x - r * 1.2 * m, y - 0.25 * m),
            ],
            (120, 92, 60),
        )
        _bar(p, (x - r * m, y + 0.08 * m), (x + r * m, y + 0.08 * m), 0.03 * m, (130, 100, 64))
    else:
        p.blob(x - r * m, y - 0.22 * m, x + r * m, y + 0.24 * m, (150, 112, 62))
        p.blob(x - r * 0.88 * m, y - 0.2 * m, x + r * 0.88 * m, y + 0.06 * m, (112, 82, 46))
        for i in range(3):
            row = y + (0.02 + 0.07 * i) * m
            _bar(p, (x - r * 0.95 * m, row), (x + r * 0.95 * m, row), 0.02 * m, (176, 136, 80))
    big = 1.4 if goods is GOODS["cabbage"] else 1
    for _ in range(int(r * r * 60) + 5):
        dx, dy = rng.uniform(-0.82, 0.82) * r, rng.uniform(-0.9, 0.2) * r * 0.55
        gr = rng.uniform(0.06, 0.1) * m * big
        c = rng.choice(goods)
        cx, cy = x + dx * m, y - 0.12 * m + dy * m
        p.blob(cx - gr, cy - gr, cx + gr, cy + gr * 0.9, shade(c, 0.82))
        p.blob(cx - gr * 0.8, cy - gr * 0.9, cx + gr * 0.4, cy + gr * 0.2, c)


def _fill_counter_goods(p: Painter, at_, P, W: float, theme: str, rng: random.Random) -> None:
    """What a stall sells, laid out along its counter from `P(s, o)`'s left to right."""
    z = 0.95
    if theme in ("veg", "fruit", "cheese"):
        kinds = {
            "veg": ["cabbage", "carrots", "potatoes", "cabbage", "carrots"],
            "fruit": ["apples", "pears", "plums", "apples"],
            "cheese": ["cheese", "eggs", "cheese", "eggs"],
        }[theme]
        n = max(3, int(W / 0.75))
        for i in range(n):
            s = -W / 2 + 0.45 + (W - 0.9) * i / max(1, n - 1)
            for o in (-0.15, 0.4):
                X, Y = P(s, o)
                g = GOODS[kinds[(i + int(o > 0)) % len(kinds)]]
                _fill_basket(p, at_, X, Y, z, 0.32, g, rng, crate=theme == "veg" and i % 2 == 0)
    elif theme == "bread":
        cloth = [
            P(-W / 2 + 0.1, -0.45),
            P(W / 2 - 0.1, -0.45),
            P(W / 2 - 0.1, 0.62),
            P(-W / 2 + 0.1, 0.62),
        ]
        p.polygon([at_(*q, z + 0.01) for q in cloth], (236, 230, 214))
        for _ in range(int(W * 9)):
            x, y = at_(*P(rng.uniform(-W / 2 + 0.3, W / 2 - 0.3), rng.uniform(-0.3, 0.5)), z + 0.05)
            c = rng.choice(((196, 136, 70), (170, 110, 56), (214, 164, 96), (140, 90, 50)))
            w = rng.uniform(0.14, 0.22) * M
            p.blob(x - w, y - w * 0.6, x + w, y + w * 0.5, shade(c, 0.8))
            p.blob(x - w * 0.8, y - w * 0.6, x + w * 0.5, y + w * 0.15, c)
            p.blob(x - w * 0.4, y - w * 0.5, x, y - w * 0.2, shade(c, 1.25))
    elif theme == "cloth":
        s = -W / 2 + 0.3
        while s < W / 2 - 0.3:
            c = rng.choice(BRIGHT)
            for j in range(rng.randint(2, 4)):
                a, b = P(s, -0.3), P(s, 0.5)
                zz = z + 0.02 + j * 0.13
                p.polygon(
                    [at_(*a, zz + 0.12), at_(*b, zz + 0.12), at_(*b, zz), at_(*a, zz)],
                    shade(c, 0.85),
                )
                fold = [P(s - 0.15, -0.3), P(s + 0.15, -0.3), P(s + 0.15, 0.5), P(s - 0.15, 0.5)]
                p.polygon([at_(*q, zz + 0.12) for q in fold], c)
                c = rng.choice(BRIGHT)
            s += 0.42
    elif theme == "pots":
        for _ in range(int(W * 4)):
            x, y = at_(*P(rng.uniform(-W / 2 + 0.3, W / 2 - 0.3), rng.uniform(-0.3, 0.5)), z)
            c = rng.choice(
                ((186, 100, 62), (176, 92, 56), (60, 90, 160), (230, 226, 214), (120, 84, 60))
            )
            h = rng.uniform(0.2, 0.36) * M
            w = rng.uniform(0.1, 0.16) * M
            p.polygon(
                [
                    (x - w, y),
                    (x + w, y),
                    (x + w * 1.3, y - h * 0.6),
                    (x + w * 0.7, y - h),
                    (x - w * 0.7, y - h),
                    (x - w * 1.3, y - h * 0.6),
                ],
                c,
            )
            p.polygon(
                [
                    (x + w * 0.2, y),
                    (x + w, y),
                    (x + w * 1.3, y - h * 0.6),
                    (x + w * 0.7, y - h),
                    (x + w * 0.2, y - h),
                ],
                shade(c, 0.78),
            )
            p.blob(x - w * 0.7, y - h - w * 0.3, x + w * 0.7, y - h + w * 0.3, shade(c, 0.6))
    elif theme == "fish":
        bed = [
            P(-W / 2 + 0.15, -0.4),
            P(W / 2 - 0.15, -0.4),
            P(W / 2 - 0.15, 0.6),
            P(-W / 2 + 0.15, 0.6),
        ]
        p.polygon([at_(*q, z + 0.06) for q in bed], (226, 236, 240))
        for _ in range(int(W * 12)):
            x, y = at_(
                *P(rng.uniform(-W / 2 + 0.2, W / 2 - 0.2), rng.uniform(-0.35, 0.55)), z + 0.07
            )
            p.blob(x - 0.04 * M, y - 0.03 * M, x + 0.04 * M, y + 0.03 * M, (200, 220, 232))
        for _ in range(int(W * 6)):
            s, o = rng.uniform(-W / 2 + 0.4, W / 2 - 0.4), rng.uniform(-0.3, 0.5)
            a, b = (
                at_(*P(s - 0.22, o), z + 0.1),
                at_(*P(s + 0.22, o + rng.uniform(-0.1, 0.1)), z + 0.1),
            )
            _bar(p, a, b, 0.11 * M, (168, 180, 188))
            _bar(p, (a[0], a[1] - 0.03 * M), (b[0], b[1] - 0.03 * M), 0.05 * M, (80, 96, 110))
            p.polygon(
                [b, (b[0] + 0.1 * M, b[1] - 0.07 * M), (b[0] + 0.1 * M, b[1] + 0.07 * M)],
                (130, 144, 156),
            )
    elif theme == "flowers":
        for i in range(int(W / 0.5)):
            s = -W / 2 + 0.35 + i * 0.5
            for o in (-0.2, 0.35):
                x, y = at_(*P(s, o), z)
                p.polygon(
                    [
                        (x - 0.13 * M, y),
                        (x + 0.13 * M, y),
                        (x + 0.16 * M, y - 0.3 * M),
                        (x - 0.16 * M, y - 0.3 * M),
                    ],
                    (110, 120, 128),
                )
                c = rng.choice(
                    (
                        (214, 40, 60),
                        (250, 210, 60),
                        (240, 240, 236),
                        (220, 110, 180),
                        (150, 70, 170),
                        (240, 140, 40),
                    )
                )
                p.blob(x - 0.24 * M, y - 0.62 * M, x + 0.24 * M, y - 0.26 * M, (62, 110, 50))
                for _ in range(7):
                    dx, dy = rng.uniform(-0.2, 0.2) * M, rng.uniform(-0.6, -0.32) * M
                    p.blob(
                        x + dx - 0.06 * M,
                        y + dy - 0.06 * M,
                        x + dx + 0.06 * M,
                        y + dy + 0.06 * M,
                        c,
                    )


def _fill_market_stall(
    X: float, Y: float, facing: float, rng: random.Random, theme: str
) -> _FillThing:
    """A market stall about four metres by three: a frame of posts and beams, a counter heaped
    with its goods, its keeper behind it, under a striped canvas awning with a scalloped
    valance, the counter in the awning's shade; it faces `facing` degrees."""
    k = MARKET_SCALE
    fx, fy = _fill_unit(facing)
    ux, uy = -fy, fx
    W = rng.uniform(3.0, 3.5) * k
    stripe, plain = rng.choice(AWNINGS)
    keeper = _fill_person(X - fx * 0.85 * k, Y - fy * 0.85 * k, rng)
    frame = (110, 82, 54)
    cloth = rng.choice(((236, 230, 214), (190, 60, 56), (70, 100, 150), (210, 190, 140)))
    seed = rng.randrange(1 << 16)
    hang = [rng.choice(BRIGHT) for _ in range(5)]

    def P(s: float, o: float) -> tuple[float, float]:
        return (X + ux * s + fx * o * k, Y + uy * s + fy * o * k)

    def draw(p: Painter, at_) -> None:
        r = random.Random(seed)
        f = fineness()

        def post(s: float, o: float, z: float) -> None:
            _bar(p, at_(*P(s, o), 0), at_(*P(s, o), z * k), 0.11 * M * k, frame)
            _bar(p, at_(*P(s, o), 0), at_(*P(s, o), z * k), 0.04 * M * k, shade(frame, 1.25))

        def keeper_paste() -> None:
            sp = keeper.sprite
            x, y = at_(keeper.X, keeper.Y)
            _fill_paste(p.image, sp, p.anchor[0] + x * f, p.anchor[1] + y * f)

        posts = [
            (-W / 2, -1.25, 2.45),
            (W / 2, -1.25, 2.45),
            (-W / 2, 0.95, 2.05),
            (W / 2, 0.95, 2.05),
        ]
        for q in posts:
            if P(q[0], q[1])[1] < Y:
                post(*q)
        if fy > 0:
            back = [P(-W / 2, -1.25), P(W / 2, -1.25)]
            p.polygon(
                [
                    at_(*back[0], 0.95 * k),
                    at_(*back[1], 0.95 * k),
                    at_(*back[1], 2.3 * k),
                    at_(*back[0], 2.3 * k),
                ],
                shade(plain, 0.7),
            )
            keeper_paste()
        counter = [
            P(-W / 2 + 0.1, -0.15),
            P(W / 2 - 0.1, -0.15),
            P(W / 2 - 0.1, 0.8),
            P(-W / 2 + 0.1, 0.8),
        ]
        _fill_prism(p, at_, counter, 0, 0.92 * k, (150, 112, 72), (176, 136, 90))
        if fy > 0:
            f0, f1 = P(-W / 2 + 0.1, 0.8), P(W / 2 - 0.1, 0.8)
            p.polygon(
                [at_(*f0, 0.92 * k), at_(*f1, 0.92 * k), at_(*f1, 0.45 * k), at_(*f0, 0.45 * k)],
                shade(cloth, 0.95),
            )
            for t in np.linspace(0.1, 0.9, 6):
                a = (f0[0] + (f1[0] - f0[0]) * t, f0[1] + (f1[1] - f0[1]) * t)
                _bar(p, at_(*a, 0.9 * k), at_(*a, 0.47 * k), 0.03 * M, shade(cloth, 0.8))

        def at_k(x: float, y: float, z: float = 0.0) -> Point:
            return at_(x, y, z * k)

        _fill_counter_goods(p, at_k, P, W, theme, r)
        top = [at_(*q, 0.95 * k) for q in counter]
        shaded = [top[0], top[1]]
        shaded += [
            (top[1][0] + (top[2][0] - top[1][0]) * 0.65, top[1][1] + (top[2][1] - top[1][1]) * 0.65)
        ]
        shaded += [
            (top[0][0] + (top[3][0] - top[0][0]) * 0.65, top[0][1] + (top[3][1] - top[0][1]) * 0.65)
        ]
        p.glaze(shaded, (20, 18, 30), 0.2)
        if fy <= 0:
            keeper_paste()
        for q in posts:
            if P(q[0], q[1])[1] >= Y:
                post(*q)
        for s in (-W / 2, W / 2):
            _bar(p, at_(*P(s, -1.25), 2.45 * k), at_(*P(s, 0.95), 2.05 * k), 0.08 * M * k, frame)
        n = int(W / 0.38)
        pitch = 0.78 + 0.32 * max(0.0, fy * 0.7 - fx * 0.3 + 0.35)

        def strip(i: int) -> tuple[float, float, RGB]:
            s0 = -W / 2 - 0.2 + (W + 0.4) * i / n
            s1 = -W / 2 - 0.2 + (W + 0.4) * (i + 1) / n
            return s0, s1, stripe if i % 2 == 0 else plain

        for i in range(n):
            s0, s1, c = strip(i)
            quad = [
                at_(*P(s0, -1.4), 2.55 * k),
                at_(*P(s1, -1.4), 2.55 * k),
                at_(*P(s1, 1.35), 2.0 * k),
                at_(*P(s0, 1.35), 2.0 * k),
            ]
            p.polygon(quad, shade(c, min(1.12, pitch)))
            _bar(p, quad[0], quad[3], 0.02 * M, shade(c, pitch * 0.85))
        if fy > -0.25:
            for i in range(n):
                s0, s1, c = strip(i)
                a0, a1 = at_(*P(s0, 1.35), 2.0 * k), at_(*P(s1, 1.35), 2.0 * k)
                drop = 0.32 * M * k
                pts = [a0, a1, (a1[0], a1[1] + drop)]
                for t in np.linspace(0, 1, 7)[1:-1][::-1]:
                    pts.append(
                        (
                            a0[0] + (a1[0] - a0[0]) * t,
                            a0[1]
                            + (a1[1] - a0[1]) * t
                            + drop
                            + math.sin(math.pi * t) * drop * 0.35,
                        )
                    )
                pts.append((a0[0], a0[1] + drop))
                p.polygon(pts, shade(c, 0.86))
        if fy < 0.25:
            for i in range(n):
                s0, s1, c = strip(i)
                a0, a1 = at_(*P(s0, -1.4), 2.55 * k), at_(*P(s1, -1.4), 2.55 * k)
                p.polygon(
                    [a0, a1, (a1[0], a1[1] + 0.2 * M * k), (a0[0], a0[1] + 0.2 * M * k)],
                    shade(c, 0.74),
                )
        if theme == "cloth" and fy > 0:
            for s, c in zip(np.linspace(-W / 2 + 0.3, W / 2 - 0.3, 5), hang, strict=True):
                a = at_(*P(s, 1.1), 2.0 * k)
                foot = a[1] + 0.9 * M * k
                p.polygon(
                    [
                        (a[0] - 0.12 * M, a[1]),
                        (a[0] + 0.12 * M, a[1]),
                        (a[0] + 0.14 * M, foot),
                        (a[0] - 0.1 * M, foot),
                    ],
                    c,
                )

    return _fill_painted(X, Y, draw, 4.5 * k, 4.5 * k, 3 * k)


def _fill_horse_cart(
    cv: _FillCanvas, X: float, Y: float, along: float, rng: random.Random
) -> _FillThing:
    """A farm cart on four wheels loaded with produce, a horse in its shafts; drawn as big as
    the stalls."""
    k = MARKET_SCALE
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy
    _fill_shadow(cv, X + ux * 1.5, Y + uy * 1.5, 3.6 * k, 1.6 * k, 0.25)
    coat = rng.choice(((122, 74, 42), (150, 88, 48), (186, 182, 172), (60, 50, 44)))
    load = rng.choice((GOODS["cabbage"], GOODS["potatoes"], GOODS["apples"]))
    heap = [(rng.uniform(-1.1, 1.1), rng.uniform(-0.6, 0.6), rng.choice(load)) for _ in range(26)]

    def P(a: float, b: float) -> tuple[float, float]:
        return (X + ux * a * k + vx * b * k, Y + uy * a * k + vy * b * k)

    def draw(p: Painter, at_) -> None:
        mk = M * k

        def wheel(a: float, side: float, r: float = 0.45) -> None:
            cx, cy = P(a, side)

            def rim(t: float, sign: float = 1.0) -> Point:
                return at_(
                    cx + ux * r * k * math.cos(t) * sign,
                    cy + uy * r * k * math.cos(t) * sign,
                    r * k + r * k * math.sin(t) * sign,
                )

            pts = [rim(t) for t in np.linspace(0, math.tau, 20)]
            for q0, q1 in pairwise(pts):
                _bar(p, q0, q1, 0.07 * mk, (60, 46, 34))
            for t in np.linspace(0, math.pi, 4, endpoint=False):
                _bar(p, rim(t), rim(t, -1.0), 0.03 * mk, (90, 70, 50))
            hub = at_(cx, cy, r * k)
            p.blob(
                hub[0] - 0.06 * mk,
                hub[1] - 0.06 * mk,
                hub[0] + 0.06 * mk,
                hub[1] + 0.06 * mk,
                (50, 40, 30),
            )

        def horse() -> None:
            for a in (1.95, 3.35):
                q = P(a, -0.22)
                _bar(p, at_(*q, 0), at_(*q, 0.95 * k), 0.12 * mk, shade(coat, 0.6))
            h0, s0 = at_(*P(1.9, 0), 1.25 * k), at_(*P(3.4, 0), 1.3 * k)
            _bar(p, h0, s0, 0.62 * mk, coat)
            for q in (h0, s0):
                p.blob(q[0] - 0.33 * mk, q[1] - 0.31 * mk, q[0] + 0.33 * mk, q[1] + 0.3 * mk, coat)
            _bar(
                p,
                (h0[0], h0[1] + 0.12 * mk),
                (s0[0], s0[1] + 0.12 * mk),
                0.3 * mk,
                shade(coat, 0.8),
            )
            neck = at_(*P(3.85, 0), 1.95 * k)
            _bar(p, s0, neck, 0.36 * mk, coat)
            _bar(
                p, (s0[0], s0[1] - 0.15 * mk), (neck[0], neck[1] - 0.1 * mk), 0.1 * mk, (40, 32, 28)
            )
            head = at_(*P(4.25, 0), 1.6 * k)
            _bar(p, neck, head, 0.24 * mk, coat)
            p.blob(
                head[0] - 0.12 * mk,
                head[1] - 0.1 * mk,
                head[0] + 0.12 * mk,
                head[1] + 0.12 * mk,
                shade(coat, 0.8),
            )
            for a in (1.95, 3.35):
                q = P(a, 0.22)
                _bar(p, at_(*q, 0), at_(*q, 1.0 * k), 0.13 * mk, coat)
                _bar(p, at_(*q, 0), at_(*q, 0.15 * k), 0.15 * mk, (40, 34, 30))
            tail = at_(*P(1.6, 0), 1.3 * k)
            _bar(p, tail, (tail[0] - ux * 0.1 * M, tail[1] + 0.7 * mk), 0.1 * mk, (40, 32, 28))
            collar = at_(*P(3.5, 0), 1.55 * k)
            p.blob(
                collar[0] - 0.2 * mk,
                collar[1] - 0.25 * mk,
                collar[0] + 0.2 * mk,
                collar[1] + 0.25 * mk,
                (70, 46, 30),
            )

        bed = [P(-1.3, -0.75), P(1.3, -0.75), P(1.3, 0.75), P(-1.3, 0.75)]
        horse_first = P(3, 0)[1] < Y
        if horse_first:
            horse()
        wheel(-0.8, -0.8)
        wheel(0.8, -0.8)
        _fill_prism(p, at_, bed, 0.8 * k, 1.25 * k, (128, 96, 62), (96, 74, 50))
        for a, b, c in heap:
            gx, gy = at_(*P(a, b), 1.3 * k)
            r = 0.17 * mk
            p.blob(gx - r, gy - r, gx + r, gy + r * 0.8, shade(c, 0.8))
            p.blob(gx - r * 0.8, gy - r * 0.9, gx + r * 0.4, gy + r * 0.2, c)
        for side in (-0.35, 0.35):
            _bar(
                p,
                at_(*P(1.3, side), 1.0 * k),
                at_(*P(3.3, side), 1.25 * k),
                0.06 * mk,
                (110, 84, 56),
            )
        wheel(-0.8, 0.8)
        wheel(0.8, 0.8)
        if not horse_first:
            horse()

    return _fill_painted(X, Y, draw, 7 * k, 4 * k, 4 * k)


# The ground of the fillers: trodden earth, a walk's gravel, a kitchen garden's dug soil, a
# square's and a market's setts, and the kerb round them.
TRODDEN: RGB = (150, 132, 96)
GRAVEL: RGB = (192, 178, 146)
SOIL: RGB = (96, 74, 52)
SETTS: RGB = (162, 154, 138)
MARKET_SETTS: RGB = (166, 152, 132)
KERB: RGB = (184, 180, 170)
# The seeds of the textures every wedge of a kind shares, so they run on from one to the next.
LAWN_SEED = 7
WALK_SEED = 13
SETTS_SEED = 17


def _fill_ground_lawn(cv: _FillCanvas, w: _FillWedge) -> None:
    """The mown lawn over the whole wedge, opaque, out to the road's edge and OVERLAP past its
    sides, where the lawn of the next wedge runs on from it unbroken."""
    sl, X, Y = cv.ground(w)
    cover = _fill_soft(w.ground_sd(X, Y), 0.08)
    cv.lay(cover, _fill_lawn_colour(X, Y, LAWN, STRIPES, LAWN_SEED), sl, base=True)


# The rough ground of a poor yard: unmown grass gone yellow, in tussocks, worn to bare earth and
# dried mud where feet and wheels go, with puddles in its hollows, and nettles and docks grown
# rank along its edges.
ROUGH_GRASS: RGB = (102, 112, 52)
ROUGH_HAY: RGB = (160, 142, 86)
ROUGH_EARTH: RGB = (124, 98, 68)
ROUGH_MUD: RGB = (92, 72, 52)
PUDDLE: RGB = (112, 128, 132)
NETTLE: RGB = (48, 76, 36)
DOCK: RGB = (78, 104, 48)
ROUGH_SEED = 19
# How much of the rough ground is worn bare, and how much more or less of it in broad stretches
# here and there.
ROUGH_BARE = (0.45, 0.16)
# How far in from the road's edge nettles and docks grow thick, in metres, and how big their clumps
# and the docks' rosettes of leaves are.
WEEDS = 7.0
WEED_CLUMP = 1.6
DOCK_LEAF = 0.55


def _fill_relief(X, Y, scale: float, seed: int):
    """Low humps of the ground `scale` metres across, from 0 to 1, and how brightly each point of
    them is lit from the upper left: above 1 on the slopes that face the light."""
    h = noise(X, Y, scale, seed)
    e = scale * 0.25
    gx = noise(X + e, Y, scale, seed) - noise(X - e, Y, scale, seed)
    gy = noise(X, Y + e, scale, seed) - noise(X, Y - e, scale, seed)
    return h, 1 - (gx * 0.72 + gy * 0.69) * 1.6


def _fill_rough_colour(X, Y, seed: int = ROUGH_SEED):
    """The rough ground of a poor yard at points of the plane, fixed to the plane like the lawn:
    long grass in lit tussocks, green going to straw in drifts, trodden through to bare earth in
    patches scattered over it, thicker in some stretches than others, with ragged edges where the
    blades reach in; dried mud cracked in the low places of the bare earth and puddles in the
    lowest, dark at their rims and pale with the sky; and along the road's edge clumps of nettles and docks, lit on their
    upper left and casting their shadows down to the right."""
    hump, lit = _fill_relief(X, Y, 1.2, seed)
    drift = noise(X, Y, 6.0, seed + 1)
    straw = (
        np.clip((drift - 0.42) * 2.4, 0, 1) * 0.75 + (_fill_hash(X / 0.5, Y, seed + 2) - 0.5) * 0.3
    )
    straw = np.clip(straw, 0, 1)[..., None]
    grass = np.asarray(ROUGH_GRASS, np.float32) * (1 - straw) + np.asarray(ROUGH_HAY) * straw
    k = 0.76 + 0.3 * hump + 0.4 * (lit - 1)
    for n, (wide, long, strength) in enumerate(((0.2, 0.9, 0.24), (0.34, 1.7, 0.16))):
        column = np.floor(X / wide)
        run = Y / long + _fill_hash(column, column * 5 + 2, seed + 3 + n)
        blade = np.floor(run)
        shown = _fill_hash(column, blade, seed + 5 + n) > 0.3
        k = k + np.where(shown, (0.5 - (run - blade)) * strength * 2, -strength * 0.3)
    col = grass * k[..., None]
    mean, swing = ROUGH_BARE
    share = mean + swing * (noise(X, Y, 15.0, seed + 24) - 0.5) * 2
    wear = noise(X, Y, 5.0, seed + 7) * 0.65 + noise(X, Y, 1.4, seed + 8) * 0.35
    sd, _ = _fill_hex_in(X, Y)
    share = share * np.clip(sd / WEEDS, 0.5, 1)
    t = _fill_tufts(X, Y, seed + 9)
    deep = share - wear
    bare = np.clip(deep * 7 + (t - 0.5) * 1.1, 0, 1)
    ground_hump, ground_lit = _fill_relief(X, Y, 0.45, seed + 10)
    earth = _fill_earth_colour(X, Y, ROUGH_EARTH, seed + 11) * (0.92 + 0.12 * ground_lit)[..., None]
    pebble = _fill_hash(X * 9, Y * 9, seed + 12)
    earth = earth * np.where(pebble > 0.965, 1.22, np.where(pebble < 0.03, 0.78, 1.0))[..., None]
    mud = np.clip((deep - 0.1) * 9, 0, 1)
    cracks = np.abs(noise(X, Y, 0.32, seed + 13) - 0.5) < 0.035
    dried = _fill_earth_colour(X, Y, ROUGH_MUD, seed + 14) * np.where(cracks, 0.72, 1.0)[..., None]
    earth = earth + (dried - earth) * mud[..., None]
    col = col + (earth - col) * bare[..., None]
    low = noise(X * 0.5, Y * 1.2, 2.2, seed + 15)
    wet = np.clip((deep - 0.12) * 10, 0, 1) * np.clip((0.26 - low) * 12, 0, 1)
    col = col * (1 - 0.3 * wet)[..., None]
    pool = np.clip((deep - 0.22) * 12, 0, 1) * np.clip((0.19 - low) * 30, 0, 1)
    sky = 0.84 + 0.3 * np.clip((0.19 - low) * 5, 0, 1) + 0.1 * (ground_hump - 0.5)
    water = np.asarray(PUDDLE, np.float32) * sky[..., None]
    col = col + (water - col) * pool[..., None]
    rank = np.clip(1 - (sd - 0.5) / WEEDS, 0, 1)
    clump, clump_lit = _fill_relief(X, Y, WEED_CLUMP, seed + 16)
    weeds = np.clip((clump + rank * 0.55 - 0.92) * 9, 0, 1)
    shaded, _ = _fill_relief(X - 0.35, Y - 0.6, WEED_CLUMP, seed + 16)
    cast = np.clip((shaded + rank * 0.55 - 0.92) * 9, 0, 1) * (1 - weeds)
    col = col * (1 - 0.35 * cast)[..., None]
    leaf = _fill_hash(X / 0.2, Y / 0.34, seed + 17)
    tip = _fill_hash(X / 0.11, Y / 0.2, seed + 18) > 0.82
    nettle = np.asarray(NETTLE, np.float32) * (0.7 + 0.45 * leaf + 0.28 * tip)[..., None]
    nettle = nettle * (0.85 + 0.3 * np.clip(clump_lit - 0.6, 0, 1))[..., None]
    col = col + (nettle - col) * weeds[..., None]
    cx, cy = np.floor(X / 2.2), np.floor(Y / 2.2)
    there = _fill_hash(cx, cy, seed + 19) < 0.22 + 0.5 * rank
    dx = X - (cx + 0.3 + 0.4 * _fill_hash(cx, cy, seed + 20)) * 2.2
    dy = Y - (cy + 0.3 + 0.4 * _fill_hash(cx, cy, seed + 21)) * 2.2
    rr = np.hypot(dx, dy)
    turn = _fill_hash(cx, cy, seed + 22) * math.tau
    th = np.arctan2(dy, dx) * 2.5 + turn
    reach = DOCK_LEAF * (0.4 + 0.6 * np.abs(np.cos(th)) ** 0.7)
    dock = np.clip((reach - rr) / 0.05, 0, 1) * there
    vein = np.abs(np.sin(th)) < 0.12
    face = np.clip(-(dx * 0.6 + dy * 0.8) / np.maximum(rr, 0.05), -1, 1)
    tone = 0.86 + 0.18 * face + 0.12 * (rr / DOCK_LEAF) + np.where(vein, 0.16, 0.0)
    rust = (_fill_hash(np.floor(th / math.pi * 2), cx * 7 + cy, seed + 23) < 0.2)[..., None]
    dock_col = np.where(rust, np.asarray((132, 84, 50), np.float32), np.asarray(DOCK, np.float32))
    dock_col = dock_col * tone[..., None]
    rim = np.clip((reach + 0.08 - rr) / 0.06, 0, 1) * there * (1 - dock) * (dy > 0)
    col = col * (1 - 0.3 * rim)[..., None]
    return col + (dock_col - col) * dock[..., None]


def _fill_ground_rough(cv: _FillCanvas, w: _FillWedge) -> None:
    """The rough ground of a poor yard over the whole wedge, opaque, out to the road's edge and
    OVERLAP past its sides, where that of the next wedge runs on from it unbroken."""
    sl, X, Y = cv.ground(w)
    cover = _fill_soft(w.ground_sd(X, Y), 0.08)
    cv.lay(cover, _fill_rough_colour(X, Y), sl, base=True)


def _fill_tufts(X, Y, seed: int):
    """Blades of long meadow grass: noise stretched down the plane, a blade about a third of a
    metre wide."""
    return noise(X / 0.35, Y / 2.6, 1.0, seed)


def _fill_lay_lawn(cv: _FillCanvas, sl, X, Y, cover, alpha: float, base: RGB, stripes: float = 0.0):
    """Mown grass over `cover`, its edge not a line but a blend of grass lengths: blades of the
    meadow's long grass reach into it and it runs out between them, streaked longer and paler
    where the mowing stops."""
    t = _fill_tufts(X, Y, LAWN_SEED)
    t2 = _fill_tufts(X + 7.3, Y + 1.1, LAWN_SEED + 1)
    ragged = np.clip((cover - 0.5) * 2.2 + (t - 0.5) * 1.7 + 0.5, 0, 1) * np.clip(cover * 4, 0, 1)
    col = _fill_lawn_colour(X, Y, base, stripes, LAWN_SEED)
    band = np.clip(1 - np.abs(cover - 0.5) / 0.5, 0, 1)
    col = col * (1 + (t2 - 0.5) * 0.8 * band)[..., None]
    col[..., 0] *= 1 + 0.1 * band
    col[..., 1] *= 1 + 0.05 * band
    cv.lay(ragged * alpha, col, sl)


def _fill_lay_path(cv: _FillCanvas, w: _FillWedge, pts, width: float, colour: RGB, **look) -> None:
    """A walk `width` metres wide along `pts` of gravel with a darker rim, or of trodden earth,
    cut off where the wedge's ground ends, at the road or OVERLAP past its sides, where the walk
    of the next wedge runs on from it."""
    soft, gravel = look.get("soft", 0.22), look.get("gravel", True)
    xs = [q[0] for q in pts]
    ys = [q[1] for q in pts]
    pad = width + soft * 2
    sl, X, Y = cv.region(min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad)
    d, _ = _fill_seg_dist(X, Y, pts)
    inside = _fill_soft(w.ground_sd(X, Y), 0.08)
    cover = np.clip((width / 2 - d) / soft + 0.5, 0, 1) * inside
    if gravel:
        tex = _fill_gravel_colour(X, Y, colour, WALK_SEED)
        rim = np.clip(1 - np.abs(d - width / 2 + 0.12) / 0.16, 0, 1)
        tex = tex * (1 - 0.25 * rim)[..., None]
    else:
        tex = _fill_earth_colour(X, Y, colour, WALK_SEED)
    cv.lay(cover, tex, sl, base=True)


def _fill_flower_bed(
    cv: _FillCanvas, X, Y, rx, ry, rng: random.Random, edge: RGB | None = (206, 200, 186)
) -> None:
    """A round bed of flowers laid out in rings of colour, edged with a curb of stone."""
    sl, Xs, Ys = cv.around(X, Y, rx + 0.5, ry + 0.5)
    d = np.hypot((Xs - X) / rx, (Ys - Y) / ry)
    cover = np.clip((1 - d) * min(rx, ry) / 0.2 + 0.5, 0, 1)
    rings = rng.choice(
        (
            [(214, 40, 48), (250, 214, 70), (240, 240, 236)],
            [(236, 128, 180), (150, 70, 160), (250, 214, 70)],
            [(240, 160, 50), (214, 40, 48), (110, 60, 150)],
            [(236, 236, 240), (214, 40, 48), (66, 120, 60)],
            [(70, 90, 170), (240, 240, 236), (214, 40, 48)],
        )
    )
    band = np.clip((d * len(rings)).astype(np.int64), 0, len(rings) - 1)
    base = np.asarray(rings, np.float32)[len(rings) - 1 - band]
    dots = _fill_hash(Xs * 9, Ys * 9, 31)
    col = np.where((dots < 0.4)[..., None], np.asarray((62, 104, 46), np.float32), base)
    col = col * (0.85 + 0.3 * _fill_hash(Xs * 18, Ys * 18, 32))[..., None]
    cv.lay(cover, col, sl)
    if edge is not None:
        rim = np.clip(1 - np.abs(d - 1) * min(rx, ry) / 0.22, 0, 1) * (d > 0.9)
        cv.lay(rim, edge, sl)


def _fill_flower_strip(cv: _FillCanvas, a, b, width: float, rng: random.Random) -> None:
    """A strip of cottage flowers in patches of colour along a wall."""
    xs, ys = (a[0], b[0]), (a[1], b[1])
    sl, X, Y = cv.region(min(xs) - width, max(xs) + width, min(ys) - width * 2, max(ys) + width * 2)
    d, _ = _fill_seg_dist(X, Y, [a, b])
    gate = noise(X, Y, 3.0, rng.randrange(99)) > 0.45
    cover = np.clip((width / 2 - d) / 0.3 + 0.5, 0, 1) * gate
    patch = (noise(X, Y, 1.2, rng.randrange(99)) * 5).astype(np.int64)
    pal = np.asarray(
        [
            (214, 50, 60),
            (250, 214, 80),
            (236, 236, 240),
            (200, 110, 190),
            (240, 150, 60),
            (70, 112, 52),
        ],
        np.float32,
    )
    col = pal[np.clip(patch, 0, 5)]
    dots = _fill_hash(X * 8, Y * 8, 41)
    col = np.where((dots < 0.5)[..., None], np.asarray((66, 108, 48), np.float32), col)
    cv.lay(cover * 0.95, col * (0.85 + 0.3 * dots)[..., None], sl)


def _fill_patch(cv: _FillCanvas, X, Y, rx, ry, colour: RGB, gravel=True, depth=1.0) -> None:
    """A worn patch of gravel or trodden earth round (X, Y)."""
    sl, Xs, Ys = cv.around(X, Y, rx + 0.3, ry + 0.3)
    d = np.hypot((Xs - X) / rx, (Ys - Y) / ry)
    tex = (
        _fill_gravel_colour(Xs, Ys, colour, 8) if gravel else _fill_earth_colour(Xs, Ys, colour, 9)
    )
    cv.lay(np.clip((1 - d) * 3, 0, 1) * depth, tex, sl)


def _fill_pond(cv: _FillCanvas, X, Y, rx, ry, rng: random.Random) -> None:
    """A pond with a muddy, reedy rim: dark water lit along its far edge, lily pads, a swan."""
    sl, Xs, Ys = cv.around(X, Y, rx + 2, ry + 2)
    d = (
        np.hypot((Xs - X) / rx, (Ys - Y) / ry)
        + (noise(Xs, Ys, 3.0, rng.randrange(99)) - 0.5) * 0.35
    )
    cv.lay(np.clip((1.12 - d) * 8, 0, 1) * 0.9, _fill_earth_colour(Xs, Ys, (110, 100, 70), 3), sl)
    depth = np.clip(1 - d, 0, 1)
    sheen = np.clip(1 - np.abs((Ys - Y) / ry + 0.55) * 2.2, 0, 1) * (Ys < Y)
    col = np.asarray((58, 94, 98), np.float32) * (0.82 + 0.25 * (1 - depth))[..., None]
    col = col + np.asarray((70, 80, 70), np.float32) * sheen[..., None] * 0.5
    col[np.sin((Ys - Y) * 9 + noise(Xs, Ys, 1.0, 5) * 6) > 0.92] *= 1.18
    cv.lay(np.clip((1 - d) * 10, 0, 1), col, sl)
    p = cv.painter()
    for _ in range(int(rx * ry * 0.5)):
        a, rr = rng.uniform(0, math.tau), rng.uniform(0.2, 0.75)
        x, y = cv.at(X + math.cos(a) * rx * rr, Y + math.sin(a) * ry * rr, 0.02)
        p.blob(x - 0.3 * M, y - 0.15 * M, x + 0.3 * M, y + 0.15 * M, (74, 120, 56))
    for _ in range(int((rx + ry) * 6)):
        a, rr = rng.uniform(0, math.tau), rng.uniform(0.95, 1.12)
        bx, by = X + math.cos(a) * rx * rr, Y + math.sin(a) * ry * rr
        for _ in range(3):
            x, y = cv.at(bx + rng.uniform(-0.3, 0.3), by + rng.uniform(-0.3, 0.3))
            tip = (x + rng.uniform(-0.1, 0.1) * M, y - rng.uniform(0.5, 1.1) * M)
            _bar(p, (x, y), tip, 0.05 * M, shade((96, 130, 60), rng.uniform(0.8, 1.2)))
    a = rng.uniform(0, math.tau)
    x, y = cv.at(X + math.cos(a) * rx * 0.5, Y + math.sin(a) * ry * 0.5)
    p.blob(x - 0.35 * M, y - 0.22 * M, x + 0.35 * M, y + 0.1 * M, (244, 244, 240))
    p.blob(x + 0.15 * M, y - 0.5 * M, x + 0.35 * M, y - 0.2 * M, (244, 244, 240))
    p.blob(x + 0.3 * M, y - 0.46 * M, x + 0.42 * M, y - 0.38 * M, (230, 150, 40))
    cv.lay_painter(p)


def _fill_tree_at(
    cv: _FillCanvas, w: _FillWedge, rng: random.Random, X, Y, kind="leafy", size=1.0, fruit=None
):
    """A tree standing at (X, Y) with its shadow on the ground, unless it would hide a building
    of the cell's other sixths."""
    if w.hides(X, Y, max(0.55, size)):
        return None
    sp = _fill_tree(rng, kind, size, fruit)
    r = 6.2 * size
    _fill_shadow(cv, X, Y, r * 0.85, r * 0.8, 0.3, r * 0.75, r * 0.25)
    return _FillThing(X, Y, sp)


def _fill_bush(cv: _FillCanvas, rng: random.Random, X, Y, size: float, greens: str, flowers=None):
    """A shrub standing at (X, Y) with its shadow on the ground."""
    _fill_shadow(cv, X, Y, size * 1.1, size, 0.2)
    return _FillThing(X, Y, _fill_shrub(rng, size, greens, flowers))


def _fill_yew(cv: _FillCanvas, rng: random.Random, X, Y, tall: float = 4.0):
    """A clipped yew standing at (X, Y) with its shadow on the ground."""
    _fill_shadow(cv, X, Y, 1.1, 1.0, 0.25, 1.2, 0.3)
    return _FillThing(X, Y, _fill_cone(rng, tall, 1.1))


def _fill_wall(
    cv: _FillCanvas, w: _FillWedge, rng: random.Random, look, gate: float, build=_fill_low_wall
):
    """The low wall along the wedge's outer edge, from pier to pier just short of its sides, with
    a gap `gate` metres wide in the middle, and its shadow on the ground: returns where it runs
    and its gaps. `build` puts it up in its look, a low wall unless given."""
    end = w.half(w.wall, PIER_IN)
    a, b = w.point(w.wall, -end), w.point(w.wall, end)
    gaps = [(end - gate / 2, end + gate / 2)]
    cv.add(*build(a, b, rng, look, gaps))
    sl, X, Y = cv.region(
        min(a[0], b[0]) - 2, max(a[0], b[0]) + 2, min(a[1], b[1]) - 3, max(a[1], b[1]) + 3
    )
    d, along = _fill_seg_dist(X, Y, [a, b])
    away = 1 if w.nx * 0.6 + w.ny * 0.8 > 0 else -1
    beside = ((X - a[0]) * w.nx + (Y - a[1]) * w.ny) * away
    open_ = (along > gaps[0][0] + 0.3) & (along < gaps[0][1] - 0.3)
    cv.shade_over(np.clip(1 - d / 0.75, 0, 1) * 0.28 * (beside > -0.3) * ~open_, sl)
    return a, b, gaps


def _fill_along_wall(
    w: _FillWedge, a, b, gaps, inset: float, step: tuple[float, float], rng: random.Random
):
    """Points along the inside of the wall from a to b, `inset` metres in, `step` (least, most)
    metres apart, clear of its gaps."""
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    out = []
    s = rng.uniform(1.2, step[0])
    while s < length - 1.2:
        if not any(g0 - 1.2 < s < g1 + 1.2 for g0, g1 in gaps):
            out.append((a[0] + ux * s - w.nx * inset, a[1] + uy * s - w.ny * inset))
        s += rng.uniform(*step)
    return out


# The seeds of a kind's wedges.
KIND_SEEDS = {
    "garden": 1,
    "park": 2,
    "square": 3,
    "market": 4,
    "vegetables": 5,
    "lawn": 6,
    "setts": 7,
    "rough": 8,
    "yard": 9,
}
# What fruit hangs in the orchards.
FRUITS: list[RGB] = [(200, 40, 36), (214, 70, 40), (196, 190, 80), (96, 50, 110), (150, 20, 40)]
# The crops of the kitchen beds: how far apart their rows lie and their plants stand along a row,
# in metres. Rows always run along the wall.
CROPS: dict[str, tuple[float, float]] = {
    "cabbage": (0.9, 0.85),
    "lettuce": (0.62, 0.55),
    "carrot": (0.62, 0.14),
    "onion": (0.55, 0.24),
    "beet": (0.6, 0.36),
    "potato": (0.85, 0.45),
    "pumpkin": (1.7, 1.5),
    "marrow": (1.6, 1.4),
    "strawberry": (0.62, 0.4),
    "beans": (1.4, 0.0),
}
# How far in from the wall the cultivated plots of gardens and vegetable gardens begin, in metres,
# past the strip of flowers along it.
PLOT_IN = 2.6
# Which part of a cottage garden each wedge holds, by its side, so a cell of gardens takes turns:
# a long bed along the wall with fruit bushes inside, an orchard and a yard.
GARDEN_LAYOUTS = ("beds", "orchard", "yard", "beds", "orchard", "yard")
# How many square plots of beds each wedge of a vegetable garden holds side by side along its
# wall, by its side, and how deep they are, in metres.
VEG_PLOTS = ((2, 12.0), (1, 13.0), (3, 8.0), (2, 12.0), (3, 8.0), (1, 13.0))


def _fill_plots(w: _FillWedge, count: int, depth: float, gap: float = 1.8):
    """`count` plots `depth` metres deep side by side along the wall, PLOT_IN inside it, square to
    the wedge's outer edge and as wide as the wedge allows at their inner edge, a gap of `gap`
    metres between them: (rho0, rho1, lam0, lam1) each."""
    rho1 = w.wall - PLOT_IN
    rho0 = rho1 - depth
    half = w.half(rho0, SIDE_GAP + 1.4)
    width = min((2 * half - (count - 1) * gap) / count, depth * 1.35)
    start = -(count * width + (count - 1) * gap) / 2
    return [
        (rho0, rho1, start + i * (width + gap), start + i * (width + gap) + width)
        for i in range(count)
    ]


def _fill_rect_points(w: _FillWedge, rect, grow: float = 0.0):
    """The corners of a rectangle (rho0, rho1, lam0, lam1) of the wedge on the plane, `grow`
    metres bigger all round."""
    rho0, rho1, lam0, lam1 = rect
    return [
        w.point(rho1 + grow, lam0 - grow),
        w.point(rho1 + grow, lam1 + grow),
        w.point(rho0 - grow, lam1 + grow),
        w.point(rho0 - grow, lam0 - grow),
    ]


def _fill_plant(p: Painter, x: float, y: float, crop: str, rng: random.Random) -> None:
    """One plant of `crop` with its foot at (x, y) in painter units, its shadow under it."""
    m = M * rng.uniform(0.88, 1.12)
    if crop == "cabbage":
        r = 0.4 * m
        p.blob(x - r * 1.1, y - r * 0.3, x + r * 1.3, y + r * 0.45, (36, 38, 24), 90)
        p.blob(x - r, y - r * 1.05, x + r, y + r * 0.4, (62, 104, 88))
        p.blob(x - r * 0.68, y - r * 1.0, x + r * 0.62, y + r * 0.05, (126, 166, 138))
        p.blob(x - r * 0.45, y - r * 0.9, x + r * 0.08, y - r * 0.42, (176, 206, 176))
    elif crop == "lettuce":
        r = 0.24 * m
        p.blob(x - r * 1.1, y - r * 0.2, x + r * 1.2, y + r * 0.4, (36, 38, 24), 70)
        p.blob(x - r, y - r * 0.9, x + r, y + r * 0.4, (92, 138, 50))
        p.blob(x - r * 0.62, y - r * 0.8, x + r * 0.45, y - r * 0.05, (172, 210, 100))
    elif crop == "carrot":
        for dx, dz in ((-0.07, 0.12), (0.07, 0.15), (0.0, 0.22)):
            cx, cy = x + dx * m, y - dz * m
            p.blob(cx - 0.09 * m, cy - 0.07 * m, cx + 0.09 * m, cy + 0.07 * m, (104, 164, 52))
        p.blob(x - 0.04 * m, y - 0.27 * m, x + 0.04 * m, y - 0.19 * m, (156, 204, 92))
    elif crop == "onion":
        p.blob(x - 0.08 * m, y - 0.07 * m, x + 0.08 * m, y + 0.05 * m, (228, 212, 172))
        for dx in (-0.05, 0.0, 0.05):
            _bar(p, (x, y - 0.03 * m), (x + dx * 2.0 * m, y - 0.32 * m), 0.03 * m, (98, 142, 118))
    elif crop == "beet":
        r = 0.26 * m
        p.blob(x - r * 1.1, y - r * 0.2, x + r * 1.2, y + r * 0.4, (36, 34, 24), 70)
        p.blob(x - r, y - r * 1.1, x + r, y + r * 0.3, (70, 88, 48))
        p.blob(x - r * 0.65, y - r * 1.0, x + r * 0.3, y - r * 0.35, (104, 78, 64))
        _bar(p, (x, y), (x - 0.06 * m, y - 0.24 * m), 0.04 * m, (164, 40, 62))
    elif crop == "potato":
        r = 0.34 * m
        p.blob(x - r * 1.1, y - r * 0.25, x + r * 1.25, y + r * 0.4, (34, 34, 22), 80)
        p.blob(x - r, y - r * 1.25, x + r, y + r * 0.3, (52, 92, 42))
        p.blob(x - r * 0.75, y - r * 1.2, x + r * 0.4, y - r * 0.2, (78, 124, 56))
        if rng.random() < 0.2:
            fx, fy = x + rng.uniform(-0.5, 0.5) * r, y - r * rng.uniform(0.8, 1.2)
            p.blob(fx - 0.05 * m, fy - 0.05 * m, fx + 0.05 * m, fy + 0.05 * m, (236, 230, 240))
    elif crop in ("pumpkin", "marrow"):
        for _ in range(4):
            lx, ly = x + rng.uniform(-0.55, 0.55) * m, y + rng.uniform(-0.3, 0.15) * m
            p.blob(lx - 0.36 * m, ly - 0.3 * m, lx + 0.36 * m, ly + 0.12 * m, (48, 90, 40))
            p.blob(lx - 0.26 * m, ly - 0.28 * m, lx + 0.14 * m, ly - 0.02 * m, (82, 128, 56))
        fx, fy = x + rng.uniform(-0.3, 0.3) * m, y + 0.05 * m
        if crop == "pumpkin":
            r = 0.3 * m * rng.uniform(0.85, 1.15)
            p.blob(fx - r * 1.2, fy - r * 1.3, fx + r * 1.2, fy + r * 0.2, (226, 124, 32))
            p.blob(fx - r * 0.2, fy - r * 1.3, fx + r * 1.2, fy + r * 0.2, (196, 96, 24))
            p.blob(fx - r * 0.9, fy - r * 1.15, fx - r * 0.2, fy - r * 0.55, (246, 170, 70))
            _bar(p, (fx, fy - r * 1.3), (fx + 0.04 * m, fy - r * 1.6), 0.05 * m, (90, 110, 50))
        else:
            _bar(
                p,
                (fx - 0.32 * m, fy - 0.12 * m),
                (fx + 0.32 * m, fy - 0.1 * m),
                0.26 * m,
                (92, 130, 56),
            )
            _bar(
                p,
                (fx - 0.3 * m, fy - 0.17 * m),
                (fx + 0.3 * m, fy - 0.16 * m),
                0.06 * m,
                (176, 196, 104),
            )
    elif crop == "strawberry":
        r = 0.22 * m
        p.blob(x - r, y - r * 0.9, x + r, y + r * 0.3, (64, 108, 44))
        p.blob(x - r * 0.6, y - r * 0.85, x + r * 0.3, y - r * 0.3, (92, 140, 60))
        if rng.random() < 0.5:
            fx, fy = x + rng.uniform(-0.6, 0.6) * r, y + rng.uniform(-0.2, 0.2) * r
            p.blob(fx - 0.05 * m, fy - 0.05 * m, fx + 0.05 * m, fy + 0.05 * m, (200, 34, 40))


def _fill_bed(
    cv: _FillCanvas, p: Painter, w: _FillWedge, rect, crop: str, rng: random.Random
) -> None:
    """A bed of `crop` over the rectangle `rect` (rho0, rho1, lam0, lam1) of the wedge: dug earth
    ridged along its rows, which run along the wall, its plants in them; runner beans on wigwams
    of poles."""
    rho0, rho1, lam0, lam1 = rect
    mask, sl, X, Y = cv.poly(_fill_rect_points(w, rect), 0.08)
    rho, _ = w.local(X, Y)
    gap, step = CROPS[crop]
    wave = np.cos(((rho1 - rho) / gap - 0.5) * math.tau)
    ridges = 0.94 + (0.16 if crop == "potato" else 0.07) * wave
    cv.lay(mask, _fill_earth_colour(X, Y, SOIL, 21, ridges), sl)
    along = math.degrees(math.atan2(w.ty, w.tx))
    rows = max(1, int((rho1 - rho0) / gap + 0.25))
    first = rho1 - ((rho1 - rho0) - (rows - 1) * gap) / 2
    if crop == "beans":
        for i in range(rows):
            X0, Y0 = w.point(first - i * gap, (lam0 + lam1) / 2)
            cv.add(_fill_bean_poles(X0, Y0, along, rng, lam1 - lam0 - 0.7))
        return
    plants = []
    for i in range(rows):
        n = max(1, int((lam1 - lam0 - 0.2) / step))
        for j in range(n):
            lam = lam0 + (lam1 - lam0) * (j + 0.5) / n
            plants.append(w.point(first - i * gap + rng.uniform(-0.04, 0.04), lam))
    for X0, Y0 in sorted(plants, key=lambda q: q[1]):
        _fill_plant(p, *cv.at(X0, Y0), crop, rng)


def _fill_veg_plot(
    cv: _FillCanvas, p: Painter, w: _FillWedge, rect, crops: list[str], rng: random.Random
) -> list:
    """A square plot of beds side by side over `rect`, each of its own crop from `crops`, with
    narrow paths of trodden earth between them and round them, and a wider one down the middle
    where the path from the gate runs through: returns its beds."""
    rho0, rho1, lam0, lam1 = rect
    mask, sl, X, Y = cv.poly(_fill_rect_points(w, rect, 0.5), 0.12)
    cv.lay(mask * 0.92, _fill_earth_colour(X, Y, TRODDEN, 22), sl)
    walk = 0.6
    rows = 2 if rho1 - rho0 > 9.5 else 1
    depth = (rho1 - rho0 - (rows - 1) * walk) / rows
    centred = lam0 < 0 < lam1
    cols = max(1, round((lam1 - lam0) / 4.2))
    if centred and cols % 2:
        cols += 1
    middle = 1.3 if centred else walk
    spans = []
    if centred:
        side = (lam1 - lam0 - middle) / 2
        each = cols // 2
        width = (side - (each - 1) * walk) / each
        for i in range(each):
            spans.append((lam0 + i * (width + walk), lam0 + i * (width + walk) + width))
            spans.append((lam1 - i * (width + walk) - width, lam1 - i * (width + walk)))
    else:
        width = (lam1 - lam0 - (cols - 1) * walk) / cols
        spans = [
            (lam0 + i * (width + walk), lam0 + i * (width + walk) + width) for i in range(cols)
        ]
    beds = []
    k = 0
    for r in range(rows):
        b1 = rho1 - r * (depth + walk)
        for a, b in sorted(spans):
            bed = (b1 - depth, b1, a, b)
            _fill_bed(cv, p, w, bed, crops[k % len(crops)], rng)
            beds.append(bed)
            k += 1
    return beds


def _fill_hoe(X: float, Y: float, along: float) -> _FillThing:
    """A hoe held at work: its handle sloping up to a gardener's hands, its blade on the earth."""
    ux, uy = _fill_unit(along)

    def draw(p: Painter, at_) -> None:
        foot = (X + ux * 0.55, Y + uy * 0.55 + 0.25)
        _bar(p, at_(*foot, 0.08), at_(X + ux * 0.12, Y + uy * 0.12, 1.25), 0.06 * M, (150, 118, 76))
        x, y = at_(*foot, 0.04)
        _bar(p, (x - 0.14 * M, y), (x + 0.14 * M, y), 0.09 * M, (70, 72, 74))

    return _fill_painted(X, Y, draw, 1.5, 2.0, 1.0)


def _fill_gardener(X: float, Y: float, along: float, rng: random.Random) -> list[_FillThing]:
    """A gardener at work in shirt sleeves and a hat, hoe in hand."""
    person = _fill_person(X, Y, rng, rng.choice(("man", "man", "woman")))
    hoe = _fill_hoe(X, Y, along)
    hoe.sort = Y + 0.01
    return [person, hoe]


def _fill_barrow(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A wooden wheelbarrow on its wheel, its handles resting on the ground, heaped with earth
    or greens."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    load = rng.choice(((96, 74, 52), (86, 132, 62), (200, 150, 80)))
    wood = (156, 116, 74)

    def P(a: float, b: float) -> tuple[float, float]:
        return (X + ux * a + vx * b, Y + uy * a + vy * b)

    def draw(p: Painter, at_) -> None:
        def wheel() -> None:
            cx, cy = P(0.7, 0)
            r = 0.24
            rim = [
                at_(cx + ux * r * math.cos(t), cy + uy * r * math.cos(t), r + r * math.sin(t))
                for t in np.linspace(0, math.tau, 16)
            ]
            for q0, q1 in pairwise(rim):
                _bar(p, q0, q1, 0.06 * M, (62, 50, 38))

        for b in (-0.28, 0.28):
            _bar(p, at_(*P(-0.2, b), 0), at_(*P(-0.2, b), 0.35), 0.05 * M, (100, 76, 50))
        if P(0.7, 0)[1] < Y:
            wheel()
        tray = [P(-0.35, -0.32), P(0.5, -0.26), P(0.5, 0.26), P(-0.35, 0.32)]
        _fill_prism(p, at_, tray, 0.3, 0.62, wood, None)
        p.polygon([at_(*q, 0.62) for q in tray], shade(wood, 0.62))
        x, y = at_(*P(0.05, 0), 0.62)
        p.blob(x - 0.36 * M, y - 0.22 * M, x + 0.36 * M, y + 0.12 * M, load)
        p.blob(x - 0.24 * M, y - 0.2 * M, x + 0.1 * M, y - 0.02 * M, shade(load, 1.2))
        for b in (-0.3, 0.3):
            _bar(
                p, at_(*P(-0.35, b), 0.58), at_(*P(-1.05, b * 1.3), 0.5), 0.06 * M, shade(wood, 0.8)
            )
        if P(0.7, 0)[1] >= Y:
            wheel()

    return _fill_painted(X, Y, draw, 2, 2, 1.5)


def _fill_watering_can(X: float, Y: float) -> _FillThing:
    """A galvanised watering can with its long spout and rose."""
    zinc = (168, 174, 176)

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.2, 0, 0.36, zinc, shade(zinc, 1.12), n=14)
        _bar(p, at_(X + 0.15, Y, 0.1), at_(X + 0.55, Y, 0.42), 0.05 * M, shade(zinc, 0.9))
        x, y = at_(X + 0.57, Y, 0.44)
        p.blob(x - 0.07 * M, y - 0.07 * M, x + 0.07 * M, y + 0.07 * M, shade(zinc, 1.15))
        _bar(p, at_(X - 0.18, Y, 0.36), at_(X + 0.1, Y, 0.5), 0.04 * M, shade(zinc, 0.8))

    return _fill_painted(X, Y, draw, 1, 1, 0.5)


def _fill_water_butt(X: float, Y: float) -> _FillThing:
    """A water butt on two bricks: a barrel painted green under its lid, its tap at the foot."""
    paint = (68, 92, 72)

    def draw(p: Painter, at_) -> None:
        _fill_prism(p, at_, _fill_rect(X, Y, 0, 0.9, 0.5), 0, 0.2, (150, 84, 62), (166, 96, 72))
        _fill_cylinder(p, at_, X, Y, 0.42, 0.2, 1.2, paint, shade(paint, 0.7), n=18)
        for z in (0.35, 0.7, 1.05):
            pts = [
                at_(X + 0.43 * math.cos(t), Y + 0.43 * math.sin(t), z)
                for t in np.linspace(0, math.pi, 10)
            ]
            for a, b in pairwise(pts):
                _bar(p, a, b, 0.04 * M, shade(paint, 0.6))
        _bar(
            p, at_(X - 0.1, Y + 0.42, 0.32), at_(X - 0.1, Y + 0.58, 0.28), 0.06 * M, (170, 150, 90)
        )

    return _fill_painted(X, Y, draw, 1.2, 2, 1)


GLASS: RGB = (204, 228, 232)
SASH: RGB = (236, 236, 228)


def _fill_cold_frame(X: float, Y: float, along: float) -> _FillThing:
    """A cold frame: a low box of boards with seedlings in it under two glazed lights."""

    def draw(p: Painter, at_) -> None:
        box = _fill_rect(X, Y, along, 2.4, 1.2)
        _fill_prism(p, at_, box, 0, 0.42, (132, 100, 66), None)
        p.polygon([at_(*q, 0.42) for q in box], (84, 70, 48))
        ux, uy = _fill_unit(along)
        for t in np.linspace(-0.95, 0.95, 7):
            x, y = at_(X + ux * t, Y + uy * t, 0.3)
            p.blob(x - 0.13 * M, y - 0.1 * M, x + 0.13 * M, y + 0.08 * M, (104, 160, 70))
        p.glaze([at_(*q, 0.44) for q in box], GLASS, 0.55)
        a, b, c, d = box
        for t in (0.0, 0.5, 1.0):
            q0 = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            q1 = (d[0] + (c[0] - d[0]) * t, d[1] + (c[1] - d[1]) * t)
            _bar(p, at_(*q0, 0.45), at_(*q1, 0.45), 0.07 * M, SASH)
        for q0, q1 in ((a, d), (b, c)):
            _bar(p, at_(*q0, 0.45), at_(*q1, 0.45), 0.07 * M, SASH)

    return _fill_painted(X, Y, draw, 2.5, 1.5, 1.5)


def _fill_glasshouse(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A small glasshouse on a brick base, white glazing bars and a span roof, its long side
    along `along`, tomatoes ripening on the staging inside."""
    length, width, base, eaves, ridge = 4.4, 2.6, 0.55, 2.0, 2.9
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    plants = [(rng.uniform(-1.8, 1.8), rng.uniform(-0.8, 0.8)) for _ in range(14)]

    def draw(p: Painter, at_) -> None:
        foot = _fill_rect(X, Y, along, length, width)
        _fill_prism(p, at_, foot, 0, base, (152, 82, 60), (176, 168, 156))
        for a, b in sorted(plants, key=lambda q: Y + uy * q[0] + vy * q[1]):
            x, y = at_(X + ux * a + vx * b, Y + uy * a + vy * b, 1.0)
            p.blob(x - 0.3 * M, y - 0.5 * M, x + 0.3 * M, y + 0.15 * M, (62, 110, 50))
            p.blob(x - 0.08 * M, y - 0.2 * M, x + 0.04 * M, y - 0.08 * M, (210, 50, 40))
        r0 = (X - ux * length / 2, Y - uy * length / 2)
        r1 = (X + ux * length / 2, Y + uy * length / 2)
        faces = []
        n = len(foot)
        for i in range(n):
            a, b = foot[i], foot[(i + 1) % n]
            my = (a[1] + b[1]) / 2 - Y
            if my > 0.01:
                faces.append((my, a, b))
        for _, a, b in sorted(faces, key=lambda f: f[0]):
            p.glaze([at_(*a, base), at_(*b, base), at_(*b, eaves), at_(*a, eaves)], GLASS, 0.5)
            for t in np.linspace(0, 1, max(2, round(math.dist(a, b) / 0.6)) + 1):
                q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                _bar(p, at_(*q, base), at_(*q, eaves), 0.05 * M, SASH)
            _bar(p, at_(*a, eaves), at_(*b, eaves), 0.07 * M, SASH)
            _bar(p, at_(*a, base + 0.05), at_(*b, base + 0.05), 0.07 * M, SASH)
        for end in (-1, 1):
            if uy * end > 0:
                c = r1 if end > 0 else r0
                a = (c[0] + vx * width / 2, c[1] + vy * width / 2)
                b = (c[0] - vx * width / 2, c[1] - vy * width / 2)
                p.glaze([at_(*a, eaves), at_(*b, eaves), at_(*c, ridge)], GLASS, 0.5)
        slopes = []
        for s in (1, -1):
            e0 = (r0[0] + vx * s * width / 2, r0[1] + vy * s * width / 2)
            e1 = (r1[0] + vx * s * width / 2, r1[1] + vy * s * width / 2)
            slopes.append((vy * s, e0, e1))
        for ny, e0, e1 in sorted(slopes, key=lambda q: q[0]):
            quad = [at_(*e0, eaves), at_(*e1, eaves), at_(*r1, ridge), at_(*r0, ridge)]
            p.glaze(quad, (226, 240, 244) if ny > 0 else GLASS, 0.6)
            for t in np.linspace(0, 1, 8):
                q = (e0[0] + (e1[0] - e0[0]) * t, e0[1] + (e1[1] - e0[1]) * t)
                rq = (r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t)
                _bar(p, at_(*q, eaves), at_(*rq, ridge), 0.04 * M, SASH)
        _bar(p, at_(*r0, ridge), at_(*r1, ridge), 0.09 * M, SASH)

    return _fill_painted(X, Y, draw, 4, 4.5, 3)


def _fill_scarecrow(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A scarecrow in an old coat and a battered hat, arms out on a crossbar, straw at its
    cuffs."""
    ux, uy = _fill_unit(along)
    coat = rng.choice(((96, 70, 52), (70, 74, 90), (110, 52, 46)))

    def draw(p: Painter, at_) -> None:
        _bar(p, at_(X, Y, 0), at_(X, Y, 1.95), 0.09 * M, (110, 86, 60))
        a, b = at_(X - ux * 0.75, Y - uy * 0.75, 1.5), at_(X + ux * 0.75, Y + uy * 0.75, 1.5)
        _bar(p, a, b, 0.2 * M, shade(coat, 0.9))
        for q in (a, b):
            p.blob(
                q[0] - 0.1 * M, q[1] - 0.05 * M, q[0] + 0.1 * M, q[1] + 0.18 * M, (220, 190, 110)
            )
        x, y = at_(X, Y, 0.85)
        top = y - 0.75 * M
        p.polygon(
            [(x - 0.26 * M, y), (x + 0.26 * M, y), (x + 0.2 * M, top), (x - 0.2 * M, top)], coat
        )
        p.polygon(
            [(x + 0.02 * M, y), (x + 0.26 * M, y), (x + 0.2 * M, top), (x + 0.02 * M, top)],
            shade(coat, 0.78),
        )
        x, y = at_(X, Y, 1.82)
        p.blob(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, (214, 196, 150))
        _bar(p, (x - 0.26 * M, y - 0.12 * M), (x + 0.26 * M, y - 0.1 * M), 0.05 * M, (60, 50, 40))
        p.polygon(
            [
                (x - 0.14 * M, y - 0.12 * M),
                (x + 0.14 * M, y - 0.12 * M),
                (x + 0.1 * M, y - 0.34 * M),
                (x - 0.12 * M, y - 0.32 * M),
            ],
            (60, 50, 40),
        )

    return _fill_painted(X, Y, draw, 1.5, 2.6, 1)


def _fill_fruit_bushes(
    cv: _FillCanvas, w: _FillWedge, rng: random.Random, n: int, rho_hi: float, taken, clear
) -> None:
    """A few fruit bushes and small fruit trees dotted over the lawn inside the wedge, nearer its
    centre than `rho_hi`."""

    def free(X: float, Y: float) -> bool:
        return clear(X, Y, 2.0) and w.local(X, Y)[0] < rho_hi and math.hypot(X, Y) > 6

    for X0, Y0 in w.scatter(rng, n, 2.6, 3.6, taken, free):
        if rng.random() < 0.45:
            tree = _fill_tree_at(
                cv, w, rng, X0, Y0, "fruit", rng.uniform(0.38, 0.48), rng.choice(FRUITS)
            )
            cv.add(tree)
        else:
            berries = rng.choice(((190, 30, 40), (40, 30, 50), (200, 40, 40), (150, 170, 60)))
            cv.add(_fill_bush(cv, rng, X0, Y0, rng.uniform(0.6, 0.85), "leafy", berries))


def _fill_flowers_along_wall(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A strip of cottage flowers inside the wall either side of the gate, hollyhocks or
    sunflowers by the gate."""
    along = math.degrees(math.atan2(w.ty, w.tx))
    end = w.half(w.wall - 0.9, SIDE_GAP + 0.6)
    for s in (-1, 1):
        a, b = w.point(w.wall - 0.9, s * 2.0), w.point(w.wall - 0.9, s * end)
        _fill_flower_strip(cv, a, b, 1.0, rng)
        if rng.random() < 0.85:
            q = w.point(w.wall - 1.0, s * rng.uniform(3.4, 5.0))
            kind = rng.choice(("hollyhock", "hollyhock", "sunflower"))
            cv.add(_fill_tall_flowers(q[0], q[1], along, rng, kind, rng.uniform(2.5, 4.0)))


def _fill_garden_wall(cv: _FillCanvas, w: _FillWedge, rng: random.Random, brick: bool) -> None:
    """A garden's low wall of stone or brick along its edge, with a clipped hedge behind it where
    it faces the viewer."""
    a, b, gaps = _fill_wall(cv, w, rng, WALLS["garden_brick" if brick else "garden_stone"], 2.2)
    if w.ny > 0.3:
        length = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        for s0, s1 in _fill_spans(length, [(g0 - 0.4, g1 + 0.4) for g0, g1 in gaps]):
            h0 = (a[0] + ux * (s0 + 0.4) - w.nx * 1.1, a[1] + uy * (s0 + 0.4) - w.ny * 1.1)
            h1 = (a[0] + ux * (s1 - 0.4) - w.nx * 1.1, a[1] + uy * (s1 - 0.4) - w.ny * 1.1)
            cv.add(*_fill_hedge(rng, h0, h1, 1.4, 1.0, "box"))


def _fill_garden(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A cottage garden behind its wall, by the wedge's side (GARDEN_LAYOUTS): a long bed along
    the wall of two crops in straight rows, a gardener at one end and a barrow at the other, fruit
    bushes and small trees dotted inside; an orchard of whitewashed fruit trees in straight rows
    along the wall, beehives and hens inside; or a yard with a row of currant bushes, washing out,
    a well under its sweep, a woodpile, a shed and hens. A path of trodden earth in from its gate,
    hollyhocks and a strip of flowers along the wall, the lawn round it all."""
    layout = GARDEN_LAYOUTS[w.side]
    _fill_ground_lawn(cv, w)
    along = math.degrees(math.atan2(w.ty, w.tx))
    inner = rng.uniform(11, 14)
    if layout == "yard":
        path = _fill_curve(
            w.point(w.reach + 0.4, 0.0), w.point(inner, rng.uniform(-2, 2)), rng.uniform(-2.5, 2.5)
        )
    else:
        path = [w.point(w.reach + 0.4, 0.0), w.point(inner, 0.0)]
    _fill_lay_path(cv, w, path, 1.3, TRODDEN, soft=0.5, gravel=False)
    taken: list[Circle] = [(*w.point(w.wall, 0.0), 2.5)]

    def clear(X: float, Y: float, need: float = 1.6) -> bool:
        return _fill_near(X, Y, path) > need

    _fill_flowers_along_wall(cv, w, rng)
    if layout == "beds":
        rho1 = w.wall - PLOT_IN
        rho0 = rho1 - 4.2
        end = w.half(rho0, SIDE_GAP + 1.4)
        crops = rng.sample(
            ["cabbage", "carrot", "onion", "potato", "lettuce", "beet", "strawberry"], 2
        )
        p = cv.painter()
        for lam0, lam1 in ((-end, -1.1), (1.1, end)):
            _fill_bed(cv, p, w, (rho1 - 1.9, rho1, lam0, lam1), crops[0], rng)
            _fill_bed(cv, p, w, (rho0, rho0 + 1.9, lam0, lam1), crops[1], rng)
        cv.lay_painter(p)
        taken.append((*w.point((rho0 + rho1) / 2, 0.0), 1.0))
        s = rng.choice((-1, 1))
        cv.add(*_fill_gardener(*w.point((rho0 + rho1) / 2 + 0.3, s * (end + 0.7)), along * s, rng))
        cv.add(_fill_barrow(*w.point(rho0 - 1.0, -s * (end - 1.2)), along + 180 * (s > 0), rng))
        if rng.random() < 0.6:
            cv.add(_fill_watering_can(*w.point(rho0 - 0.6, s * (end - 1.6))))
        for lam in (-end, 0.0, end):
            for rho in (rho0, rho1):
                taken.append((*w.point(rho, lam), 2.5))
        _fill_fruit_bushes(cv, w, rng, rng.randint(4, 6), rho0 - 3.0, taken, clear)
        q = w.point(rng.uniform(7.0, 9.0), rng.choice((-1, 1)) * 1.8)
        if w.inside(*q, 1.2):
            cv.add(_fill_skeps(q[0], q[1], along))
    elif layout == "orchard":
        rho1 = w.wall - PLOT_IN - 0.6
        rho0 = rho1 - 15.0
        half = w.half(rho0, SIDE_GAP + 2.6)
        cols = [c for c in np.arange(2.75, half + 0.01, 5.5)]
        fruit = rng.choice(FRUITS)
        for rho in np.arange(rho1, rho0 - 0.01, -5.2):
            for lam in [-c for c in cols] + cols:
                q = w.point(rho + rng.uniform(-0.2, 0.2), lam + rng.uniform(-0.2, 0.2))
                if rng.random() < 0.08:
                    continue
                if rng.random() < 0.3:
                    fruit = rng.choice(FRUITS)
                cv.add(
                    _fill_tree_at(cv, w, rng, q[0], q[1], "fruit", rng.uniform(0.44, 0.54), fruit)
                )
                taken.append((q[0], q[1], 2.8))
        q = w.point(rho0 - 3.5, rng.uniform(-3, 3))
        if w.inside(*q, 2) and clear(*q, 2):
            cv.add(_fill_skeps(q[0], q[1], along))
            taken.append((q[0], q[1], 2.0))
        found = w.scatter(
            rng, 1, 3.0, 3.0, taken, lambda X, Y: clear(X, Y, 3.0) and w.local(X, Y)[0] < rho0 - 2
        )
        if found:
            cv.add(_fill_hens(*found[0], rng, rng.randint(4, 6)))
        q = w.point(rho0 - 1.5, rng.choice((-1, 1)) * rng.uniform(4, 6))
        if w.inside(*q, 1.5):
            cv.add(_fill_barrow(*q, along, rng))
            taken.append((q[0], q[1], 1.5))
        _fill_fruit_bushes(cv, w, rng, 2, rho0 - 3.0, taken, clear)
    else:
        sl2, X2, Y2 = cv.ground(w)
        inner_, side = w.parts(X2, Y2)
        green = _fill_soft(inner_ - 3.0, 2.0) * _fill_soft(side - 1.0, 2.0)
        _fill_lay_lawn(cv, sl2, X2, Y2, green, 0.3, (104, 142, 62))
        rho = w.wall - 3.4
        half = w.half(rho, SIDE_GAP + 1.6)
        lam = -half
        while lam < half:
            q = w.point(rho, lam)
            lam += 1.4
            if clear(*q, 1.8):
                berries = rng.choice(((190, 30, 40), (40, 30, 50), (200, 40, 40), (150, 170, 60)))
                cv.add(_fill_bush(cv, rng, q[0], q[1], rng.uniform(0.55, 0.7), "leafy", berries))

        def free(X: float, Y: float) -> bool:
            rho_, _ = w.local(X, Y)
            return clear(X, Y, 3.0) and math.hypot(X, Y) > 8 and rho_ < w.wall - 6.5

        found = w.scatter(
            rng, 1, 4.0, 6.0, taken, lambda X, Y: free(X, Y) and w.local(X, Y)[0] > 18
        )
        if found:
            cv.add(_fill_laundry(*found[0], along + rng.uniform(-20, 20), rng))
        q = w.point(rng.uniform(13, 16), rng.uniform(-4, 4))
        if w.inside(*q, 4) and clear(*q, 4):
            cv.add(
                _fill_tree_at(
                    cv, w, rng, q[0], q[1], rng.choice(("leafy", "lime")), rng.uniform(0.7, 0.85)
                )
            )
            b = (q[0] + w.nx * 2.2, q[1] + w.ny * 2.2)
            cv.add(_fill_bench(b[0], b[1], w.theta, WOOD_BENCH))
            taken.append((q[0], q[1], 5))
        extras = ["well", "woodpile", "shed", "hens", "beds", "trees"]
        rng.shuffle(extras)
        for e in extras:
            found = w.scatter(rng, 1, 4.0, 5.0, taken, free)
            if not found:
                continue
            X0, Y0 = found[0]
            if e == "well":
                _fill_patch(cv, X0, Y0, 2.6, 2.6, TRODDEN, False, 0.8)
                cv.add(_fill_well(X0, Y0, along - 90))
            elif e == "woodpile":
                cv.add(_fill_woodpile(X0, Y0, along, rng))
            elif e == "shed":
                _fill_patch(cv, X0 + w.nx * 1.6, Y0 + w.ny * 1.6, 1.6, 1.2, TRODDEN, False, 0.6)
                _fill_shadow(cv, X0, Y0, 2.6, 2.0, 0.25)
                cv.add(_fill_shed(X0, Y0, along, rng))
            elif e == "hens":
                _fill_patch(cv, X0, Y0, 4.0, 3.0, TRODDEN, False, 0.55)
                cv.add(_fill_hens(X0, Y0, rng, rng.randint(4, 7)))
            elif e == "trees":
                for j in range(2):
                    q = (X0 + j * 5.5 * w.tx, Y0 + j * 5.5 * w.ty)
                    if w.inside(*q, 3):
                        cv.add(
                            _fill_tree_at(
                                cv,
                                w,
                                rng,
                                q[0],
                                q[1],
                                "fruit",
                                rng.uniform(0.45, 0.55),
                                rng.choice(FRUITS),
                            )
                        )
            else:
                _fill_flower_bed(cv, X0, Y0, 2.0, 1.4, rng, edge=(150, 120, 90))
            taken.append((X0, Y0, 3.5))
    for q in w.scatter(rng, rng.randint(1, 2), 2.0, 2.0, taken, lambda X, Y: clear(X, Y, 1.0)):
        cv.add(_fill_person(*q, rng, rng.choice(("woman", "man", "child"))))
    _fill_garden_wall(cv, w, rng, w.side in (1, 4))


def _fill_vegetables(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A vegetable garden behind its wall: one, two or three square plots side by side along the
    wall (VEG_PLOTS), each of beds of their own crops in straight rows along the wall, cabbages,
    carrots, onions, potatoes in ridges, pumpkins, marrows and runner beans on poles, with narrow
    paths between them; a glasshouse or a cold frame, a water butt, a wheelbarrow, a scarecrow
    and gardeners at work, fruit bushes on the lawn round it all."""
    _fill_ground_lawn(cv, w)
    along = math.degrees(math.atan2(w.ty, w.tx))
    count, depth = VEG_PLOTS[w.side]
    plots = _fill_plots(w, count, depth)
    rho0 = plots[0][0]
    path = [w.point(w.reach + 0.4, 0.0), w.point(rho0 - 7.0, 0.0)]
    _fill_lay_path(cv, w, path, 1.3, TRODDEN, soft=0.4, gravel=False)
    _fill_flowers_along_wall(cv, w, rng)

    def clear(X: float, Y: float, need: float = 1.6) -> bool:
        return _fill_near(X, Y, path) > need

    crops = [
        "cabbage",
        "carrot",
        "onion",
        "potato",
        "pumpkin",
        "beans",
        "lettuce",
        "beet",
        "marrow",
        "strawberry",
    ]
    rng.shuffle(crops)
    crops = [c for c in crops if c != "beans"][:5] + ["beans"]
    rng.shuffle(crops)
    p = cv.painter()
    beds = []
    for i, rect in enumerate(plots):
        k = i * 3
        beds += _fill_veg_plot(cv, p, w, rect, crops[k:] + crops[:k], rng)
    cv.lay_painter(p)
    taken: list[Circle] = []
    for rect in plots:
        for q in _fill_rect_points(w, rect, 0.5):
            taken.append((q[0], q[1], 1.5))
        mid = w.point((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2)
        taken.append((mid[0], mid[1], min(rect[1] - rect[0], rect[3] - rect[2]) / 2 + 0.5))
    workers = rng.sample(beds, min(len(beds), rng.choice((1, 2, 2))))
    for b in workers:
        s = rng.choice((-1, 1))
        lam = b[3] + 0.35 if s > 0 else b[2] - 0.35
        q = w.point(rng.uniform(b[0] + 0.5, b[1] - 0.5), lam)
        cv.add(*_fill_gardener(*q, along * -s, rng))
        if rng.random() < 0.5:
            cv.add(_fill_watering_can(*w.point(b[0] - 0.3, lam + s * 0.3)))
    end = plots[-1][3]
    cv.add(_fill_barrow(*w.point(rho0 - 1.2, end - 1.0), along, rng))
    if count > 1 or rng.random() < 0.6:
        b = rng.choice(beds)
        cv.add(_fill_scarecrow(*w.point((b[0] + b[1]) / 2, (b[2] + b[3]) / 2), along, rng))

    def free(X: float, Y: float) -> bool:
        return clear(X, Y, 2.6) and w.local(X, Y)[0] < rho0 - 2.5 and math.hypot(X, Y) > 7

    s = 1 if w.side % 2 else -1
    q = w.point(rho0 - 5.0, s * min(5.5, w.half(rho0 - 5.0, SIDE_GAP + 4.0)))
    if w.side in (0, 3) and w.inside(*q, 3.0):
        _fill_shadow(cv, q[0], q[1], 2.6, 1.8, 0.22)
        cv.add(_fill_glasshouse(*q, along, rng))
        taken.append((q[0], q[1], 3.5))
        cv.add(_fill_water_butt(*w.point(rho0 - 5.0, s * (abs(w.local(*q)[1]) - 2.9))))
    else:
        q = w.point(rho0 - 2.6, s * rng.uniform(3.5, 5.5))
        if w.inside(*q, 1.5):
            cv.add(_fill_cold_frame(*q, along))
            taken.append((q[0], q[1], 2.0))
        q = w.point(rho0 - 1.6, -end + 1.0)
        if w.inside(*q, 1.0):
            cv.add(_fill_water_butt(*q))
            taken.append((q[0], q[1], 1.0))
    _fill_fruit_bushes(cv, w, rng, rng.randint(3, 5), rho0 - 4.0, taken, clear)
    _fill_garden_wall(cv, w, rng, w.side in (0, 2, 4))


# What a poor yard's wedges hold (_fill_yard_plan): one big thing and two small ones each, behind
# a rickety fence of one of two looks.
YARD_BIG = ("shed", "privy", "goat", "patch", "washing")
YARD_SMALL = ("woodpile", "hens", "junk", "block", "barrel")
YARD_FENCES = ("wattle", "pickets")
# The odds and ends lying about a poor yard besides, a few of them in every wedge: a stack of old
# boards, a bucket, a sawhorse, a stray hen or two and a small heap of muck or dug earth.
YARD_BITS = ("boards", "bucket", "sawhorse", "hen", "heap")
# How far out from the cell's middle a poor yard keeps clear for the buildings of its other sixths,
# and how far in from the fence its paths are worn before they fade out, in metres.
YARD_CLEAR = 16.0
YARD_PATH = 14.0
# How wide the gap for a yard's gate is, in metres.
YARD_GATE = 2.6
# The timber of a poor yard gone silver-grey in the weather, its bark, its wattle of woven hazel,
# the rust of its corrugated iron, its tar paper and its tin.
GREY_BOARDS: RGB = (140, 134, 122)
BARK: RGB = (92, 72, 52)
SPLIT_WOOD: RGB = (204, 172, 124)
WATTLE: RGB = (126, 102, 72)
RUSTS: list[RGB] = [(150, 84, 50), (132, 74, 46), (166, 100, 60), (118, 70, 50)]
TIN: RGB = (156, 160, 158)
TAR_PAPER: RGB = (72, 70, 70)
MOSS: RGB = (96, 112, 58)
# The scrub grown up along a poor yard's fence: nettles, brambles in fruit and elder in flower,
# their leaves and their flowers or berries.
SCRUB: list[tuple[str, RGB | None]] = [
    ("nettle", None),
    ("nettle", None),
    ("dark", (40, 30, 50)),
    ("leafy", (236, 232, 206)),
]
# The washing of a poor yard: greyed linen, faded and patched.
DRAB_WASH: list[RGB] = [
    (226, 222, 208), (204, 198, 178), (150, 162, 180), (180, 120, 104), (132, 124, 108),
    (226, 222, 208), (170, 178, 150),
]  # fmt: skip
# The goats tethered in poor yards: their coats, the face and stockings on them, their horns.
GOATS: list[tuple[RGB, RGB, RGB]] = [
    ((236, 232, 220), (236, 232, 220), (180, 164, 132)),
    ((236, 232, 220), (236, 232, 220), (180, 164, 132)),
    ((176, 136, 92), (238, 232, 216), (120, 104, 84)),
    ((52, 48, 48), (226, 218, 200), (126, 112, 94)),
]


@lru_cache(maxsize=1)
def _fill_yard_plan() -> tuple[tuple[str, str, str, str], ...]:
    """What each wedge of a poor yard holds, by its side: its fence (YARD_FENCES), one big thing
    (YARD_BIG) and two small ones (YARD_SMALL), picked so that no wedge holds what the one before
    it does, nor the last what the first does, and every big thing stands once before one stands
    twice."""
    rng = random.Random(KIND_SEEDS["yard"])
    bigs = rng.sample(YARD_BIG, len(YARD_BIG))
    plan: list[tuple[str, str, str, str]] = []
    for side in range(6):
        near = set(plan[-1]) if plan else set()
        if side == 5:
            near |= set(plan[0])
        big = bigs[side] if side < len(bigs) else rng.choice([b for b in YARD_BIG if b not in near])
        small = [s for s in YARD_SMALL if s not in near]
        if len(small) < 2:
            small = [s for s in YARD_SMALL if s not in plan[-1]]
        first, second = rng.sample(small, 2)
        plan.append((rng.choice(YARD_FENCES), big, first, second))
    return tuple(plan)


def _fill_lerp(a, b, t: float):
    """The point `t` of the way from a to b, of any number of coordinates."""
    return tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))


def _fill_boards(p: Painter, q, a, b, za: float, zb: float, colour: RGB, normal, seed: int):
    """A wall of upright boards from a to b on the plane, `za` and `zb` high at its ends, laid out
    by `q` (x, y, z to painter units), lit by the way it faces (`normal`): each board its own
    shade of weathered grey with a ragged top, here and there one rotten dark, dark joints between
    them and damp green at their feet."""
    r = random.Random(seed)
    tone = _fill_tone(*normal)
    n = max(1, round(math.dist(a, b) / 0.2))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0, p1 = _fill_lerp(a, b, t0), _fill_lerp(a, b, t1)
        z0 = za + (zb - za) * t0 - r.uniform(0, 0.05)
        z1 = za + (zb - za) * t1 - r.uniform(0, 0.05)
        k = tone * (r.uniform(0.86, 1.08) if r.random() > 0.08 else 0.62)
        p.polygon([q(*p0, 0), q(*p1, 0), q(*p1, z1), q(*p0, z0)], shade(colour, k))
        if i:
            _bar(p, q(*p0, 0), q(*p0, z0), 0.035 * M, shade(colour, tone * 0.5))
    p.glaze([q(*a, 0), q(*b, 0), q(*b, 0.22), q(*a, 0.22)], (54, 70, 40), 0.3)


def _fill_tin_roof(p: Painter, q, b0, b1, f0, f1, rng: random.Random) -> None:
    """Sheets of corrugated iron from the back edge b0-b1 down to the front edge f0-f1 (points
    x, y, z laid out by `q`), each rusted to its own shade or still grey with zinc and streaked
    with rust down the slope, ridged across in light and shade, a dark lip along the front."""
    length = math.dist(b0[:2], b1[:2])
    n = max(2, round(length / 0.15))
    sheets = [
        TIN if rng.random() < 0.25 else rng.choice(RUSTS) for _ in range(int(length / 0.8) + 2)
    ]
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        base = sheets[int(t0 * length / 0.8)]
        ridge = 1.12 if i % 2 else 0.84
        for d0, d1 in ((0.0, 0.4), (0.4, 0.75), (0.75, 1.0)):
            c = base if base != TIN or d0 < 0.4 else rng.choice(RUSTS)
            k = ridge * rng.uniform(0.9, 1.06) * (1 - 0.08 * d0)
            quad = [
                _fill_lerp(_fill_lerp(b0, b1, t0), _fill_lerp(f0, f1, t0), d0),
                _fill_lerp(_fill_lerp(b0, b1, t1), _fill_lerp(f0, f1, t1), d0),
                _fill_lerp(_fill_lerp(b0, b1, t1), _fill_lerp(f0, f1, t1), d1),
                _fill_lerp(_fill_lerp(b0, b1, t0), _fill_lerp(f0, f1, t0), d1),
            ]
            p.polygon([q(*c_) for c_ in quad], shade(c, k))
    for j in range(1, len(sheets)):
        t = j * 0.8 / length
        if t < 1:
            _bar(
                p,
                q(*_fill_lerp(b0, b1, t)),
                q(*_fill_lerp(f0, f1, t)),
                0.04 * M,
                shade(RUSTS[3], 0.6),
            )
    _bar(p, q(*f0), q(*f1), 0.07 * M, shade(RUSTS[3], 0.5))


def _fill_tar_roof(p: Painter, q, b0, b1, f0, f1, rng: random.Random) -> None:
    """A roof of tar paper from the back edge b0-b1 down to the front edge f0-f1, laid in strips
    along the eaves with their laps showing, mossy in patches and torn at a corner."""
    p.polygon([q(*b0), q(*b1), q(*f1), q(*f0)], TAR_PAPER)
    for d in np.arange(0.2, 1.0, 0.26):
        _bar(
            p,
            q(*_fill_lerp(b0, f0, d)),
            q(*_fill_lerp(b1, f1, d)),
            0.03 * M,
            shade(TAR_PAPER, 1.35),
        )
    for _ in range(3):
        a, d = rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.8)
        x, y = q(*_fill_lerp(_fill_lerp(b0, b1, a), _fill_lerp(f0, f1, a), d))
        r = rng.uniform(0.12, 0.22) * M
        p.blob(x - r, y - r * 0.5, x + r, y + r * 0.5, shade(MOSS, rng.uniform(0.8, 1.05)))
    corner = rng.choice(((f0, b0, f1), (f1, b1, f0)))
    tip = corner[0]
    up = _fill_lerp(tip, corner[1], 0.3)
    side = _fill_lerp(tip, corner[2], 0.18)
    p.polygon([q(*tip), q(*up), q(*side)], (126, 116, 100))
    _bar(p, q(*f0), q(*f1), 0.06 * M, shade(TAR_PAPER, 0.6))


def _fill_hut(
    p: Painter, at_, X: float, Y: float, along: float, size, rng: random.Random, **look
) -> None:
    """A hut of upright weathered boards `size` (length along `along`, width, height at its back
    and at its front) round (X, Y), standing `raised` metres up on legs if given: its roof sloping
    down from the back to the front, which faces the viewer, of rusty corrugated iron or of tar
    paper (`roof`), its top pushed `lean` metres over where it sags, and a plank door in its front
    `door` metres wide, ajar, with a moon cut in it if `moon`, or a dark little pop-hole."""
    length, width, high, low = size
    raised, lean = look.get("raised", 0.0), look.get("lean", (0.0, 0.0))
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy
    hl, hw = length / 2, width / 2
    top = raised + high

    def P(s: float, t: float) -> tuple[float, float]:
        return (X + ux * s + vx * t, Y + uy * s + vy * t)

    def q(x: float, y: float, z: float) -> Point:
        k = max(0.0, z - raised) / top
        return at_(x + lean[0] * k, y + lean[1] * k, z)

    def h(t: float) -> float:
        return raised + high + (low - high) * (t + hw) / width

    corners = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
    faces = []
    for (s0, t0), (s1, t1) in zip(corners, corners[1:] + corners[:1], strict=True):
        ns, nt = (s0 + s1) / 2, (t0 + t1) / 2
        nx, ny = ux * ns / hl + vx * nt / hw, uy * ns / hl + vy * nt / hw
        if ny > 0.01:
            faces.append((P(ns, nt)[1], (s0, t0), (s1, t1), (nx, ny)))
    seed = rng.randrange(1 << 16)
    if raised:
        for s, t in corners:
            x, y = P(s * 0.85, t * 0.85)
            _bar(p, q(x, y, 0.0), q(x, y, raised + 0.05), 0.08 * M, shade(BARK, 0.8))
    for _, (s0, t0), (s1, t1), normal in sorted(faces):
        a, b = P(s0, t0), P(s1, t1)

        def raise_(x: float, y: float, z: float, base: float = raised) -> Point:
            return q(x, y, z + base)

        _fill_boards(p, raise_, a, b, h(t0) - raised, h(t1) - raised, GREY_BOARDS, normal, seed)
        seed += 1
    tone = _fill_tone(vx, vy)
    door = look.get("door", 0.0)
    if door:
        dc = rng.uniform(-hl + door / 2 + 0.1, hl - door / 2 - 0.1) if length > 2 else 0.0
        d0, d1 = P(dc - door / 2, hw), P(dc + door / 2, hw)
        lintel = h(hw) - 0.2
        dark = shade(GREY_BOARDS, tone * 0.42)
        leaf = shade(GREY_BOARDS, tone * (0.92 if look.get("moon") else 0.8))
        p.polygon([q(*d0, raised), q(*d1, raised), q(*d1, lintel), q(*d0, lintel)], leaf)
        for z in (raised + 0.3, lintel - 0.3):
            _bar(p, q(*d0, z), q(*d1, z), 0.06 * M, shade(GREY_BOARDS, tone * 0.66))
        _bar(
            p,
            q(*d0, raised + 0.3),
            q(*d1, lintel - 0.3),
            0.05 * M,
            shade(GREY_BOARDS, tone * 0.66),
        )
        if look.get("moon"):
            x, y = q(*P(dc, hw), lintel - 0.16)
            r = 0.13 * M
            p.blob(x - r, y - r, x + r, y + r, (30, 28, 26))
            p.blob(x - r * 0.1, y - r * 1.2, x + r * 1.4, y + r * 0.8, leaf)
        _bar(p, q(*d1, raised), q(*d1, lintel), 0.09 * M, dark)
        _bar(p, q(*d0, lintel), q(*d1, lintel), 0.06 * M, dark)
    hole = look.get("hole", 0.0)
    if hole:
        a, b = P(-hole / 2, hw), P(hole / 2, hw)
        z0, z1 = raised + 0.06, raised + 0.06 + hole
        p.polygon([q(*a, z0), q(*b, z0), q(*b, z1), q(*a, z1)], (28, 26, 24))
    e = 0.24
    slope = (high - low) / width
    zb, zf = raised + high + slope * e + 0.04, raised + low - slope * e + 0.04
    b0, b1 = (*P(-hl - e, -hw - e), zb), (*P(hl + e, -hw - e), zb)
    f0, f1 = (*P(-hl - e, hw + e), zf), (*P(hl + e, hw + e), zf)
    if look.get("roof") == "tin":
        _fill_tin_roof(p, q, b0, b1, f0, f1, rng)
    else:
        _fill_tar_roof(p, q, b0, b1, f0, f1, rng)


def _fill_lean_to(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A lean-to shed of grey weathered boards under rusty corrugated iron, its plank door ajar,
    its roof falling from the back to the front."""
    lean = (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06))

    def draw(p: Painter, at_) -> None:
        _fill_hut(p, at_, X, Y, along, (3.4, 2.3, 2.4, 1.85), rng, roof="tin", door=0.9, lean=lean)

    return _fill_painted(X, Y, draw, 4, 4.5, 3)


def _fill_privy(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A privy of grey boards gone out of true, sagging over to one side, a moon cut in its door
    and its roof of tar paper or of rusty tin."""
    a = rng.uniform(0, math.tau)
    lean = (math.cos(a) * 0.2, math.sin(a) * 0.14)
    roof = rng.choice(("tin", "tar"))

    def draw(p: Painter, at_) -> None:
        _fill_hut(
            p,
            at_,
            X,
            Y,
            along,
            (1.25, 1.35, 2.2, 1.95),
            rng,
            roof=roof,
            door=0.7,
            moon=True,
            lean=lean,
        )

    return _fill_painted(X, Y, draw, 2.5, 3.5, 2)


def _fill_coop(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A ramshackle hen coop of boards on short legs under tar paper, a plank ramp up to its
    pop-hole."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy

    def draw(p: Painter, at_) -> None:
        _fill_hut(p, at_, X, Y, along, (1.4, 1.0, 0.85, 0.7), rng, raised=0.35, hole=0.26)
        foot = (X + vx * 1.2, Y + vy * 1.2)
        _bar(
            p,
            at_(*foot, 0.0),
            at_(X + vx * 0.5, Y + vy * 0.5, 0.36),
            0.16 * M,
            shade(GREY_BOARDS, 0.85),
        )
        for t in (0.3, 0.6):
            x, y = at_(
                foot[0] + (X + vx * 0.5 - foot[0]) * t,
                foot[1] + (Y + vy * 0.5 - foot[1]) * t,
                0.36 * t,
            )
            _bar(p, (x - 0.07 * M, y), (x + 0.07 * M, y), 0.03 * M, shade(GREY_BOARDS, 0.55))

    return _fill_painted(X, Y, draw, 2, 2, 2)


def _fill_yard_hens(
    X: float, Y: float, rng: random.Random, n: int, spread: float = 1.0
) -> _FillThing:
    """Hens scratching about the yard `spread` times the usual few metres round, pecking, looking
    up or dust-bathing in a scrape, and sometimes the cockerel, drawn twice their size like every
    farm animal (railroads.ui.pixel.art.herds.hen)."""
    birds = [
        (
            rng.uniform(-2.2, 2.2) * spread,
            rng.uniform(-1.6, 1.6) * spread,
            rng.choice((RUSSET_HEN, WHITE_HEN, BLACK_HEN, GOLDEN_HEN, SPECKLED_HEN, SUSSEX_HEN)),
            rng.choice(("peck", "peck", "stand", "dust")),
            rng.uniform(0, math.tau),
        )
        for _ in range(n)
    ]
    if n > 2 and rng.random() < 0.5:
        birds[0] = (*birds[0][:2], COCKEREL, "cock", birds[0][4])
    seed = rng.randrange(1 << 16)

    def draw(p: Painter, at_) -> None:
        r = random.Random(seed)
        for dx, dy, plumage, pose, heading in sorted(birds, key=lambda b: b[1]):
            hen(p, *at_(X + dx, Y + dy), plumage, heading, pose, r, BEAST)

    return _fill_painted(X, Y, draw, 3.5, 2, 2.5)


GOAT_BODY: Profile = _smooth(
    [
        (-0.52, 0.64), (-0.32, 0.68), (-0.02, 0.66), (0.26, 0.7), (0.42, 0.68), (0.5, 0.56),
        (0.46, 0.44), (0.3, 0.38), (0.0, 0.36), (-0.28, 0.38), (-0.46, 0.44), (-0.56, 0.54),
    ],
    3,
)  # fmt: skip
GOAT_HEAD: Profile = _smooth(
    [
        (-0.05, 0.04), (0.1, 0.06), (0.22, 0.03), (0.3, -0.02), (0.31, -0.07), (0.24, -0.09),
        (0.1, -0.09), (0.0, -0.07), (-0.06, -0.02),
    ],
    2,
)  # fmt: skip
GOAT_BEARD: Profile = [(0.18, -0.07), (0.24, -0.08), (0.21, -0.22), (0.18, -0.17)]
GOAT_FRONT_LEG: Profile = [
    (0.3, 0.46), (0.4, 0.46), (0.39, 0.25), (0.38, 0.03), (0.4, 0.0), (0.32, 0.0), (0.33, 0.03),
    (0.32, 0.25),
]  # fmt: skip
GOAT_HIND_LEG: Profile = [
    (-0.32, 0.5), (-0.34, 0.32), (-0.41, 0.22), (-0.41, 0.03), (-0.39, 0.0), (-0.47, 0.0),
    (-0.48, 0.03), (-0.49, 0.24), (-0.52, 0.42), (-0.5, 0.56),
]  # fmt: skip
GOAT_HORN = [(0.0, 0.03), (-0.08, 0.08), (-0.16, 0.1), (-0.22, 0.07)]


def _fill_goat(
    p: Painter, x: float, y: float, heading: float, coat, grazing: bool, rng: random.Random
) -> Point:
    """A nanny goat on (x, y) in painter units, drawn twice her size (BEAST) like every farm
    animal: a lean barrel of a body on thin legs, her tail flicked up, her head held up or down in
    the grass, swept-back horns, a beard and ears out sideways, in `coat` (her body, her face and
    stockings, her horns). Returns where on her neck a tether is tied."""
    body, face, horn = coat
    b = Pose(x, y, heading, BEAST)
    _contact(p, b, -0.58, 0.55, 0.2, 0.3)
    poll, angle = ((0.66, 0.42), -1.45) if grazing else ((0.58, 0.98), -0.95)
    head = _set(GOAT_HEAD, poll, angle)
    throat = head[len(head) * 3 // 4]
    neck = [(0.22, 0.7), (poll[0] + 0.02, poll[1] + 0.05), throat, (0.46, 0.46)]
    under = [(-1.0, 0.5), (1.0, 0.5), (1.0, -0.3), (-1.0, -0.3)]
    belly = [(-1.0, 0.42), (1.0, 0.42), (1.0, -0.3), (-1.0, -0.3)]
    sunlit = [(-1.0, 1.4), (1.0, 1.4), (1.0, 0.64), (-1.0, 0.64)]
    sock = [(-1.0, 0.2), (1.0, 0.2), (1.0, -0.1), (-1.0, -0.1)]
    hoof = [(-1.0, 0.04), (1.0, 0.04), (1.0, -0.1), (-1.0, -0.1)]
    for leg in (GOAT_FRONT_LEG, GOAT_HIND_LEG):
        moved = _shifted(leg, 0.05)
        _part(
            p, b, moved, shade(body, 0.7), [(sock, shade(face, 0.7)), (hoof, (50, 44, 40))], y=-0.1
        )
    tail = [b.at(-0.54, 0.0, 0.62), b.at(-0.6, 0.0, 0.74)]
    _bar(p, *tail, 0.06 * BEAST, shade(body, 0.85))
    _part(
        p,
        b,
        GOAT_BODY,
        body,
        [],
        [(under, SHADE_TONE, 0.14), (belly, SHADE_TONE, 0.18), (sunlit, LIGHT_TONE, 0.1)],
    )
    _part(p, b, neck, body, [], [(under, SHADE_TONE, 0.12)])
    _ear(p, b, poll, angle, -1, face)
    turned = _set(GOAT_HORN, poll, angle)
    horns = [[b.at(hx, side * 0.04, hz) for hx, hz in turned] for side in (-1, 1)]
    for q0, q1 in pairwise(horns[0]):
        _bar(p, q0, q1, 0.045 * BEAST, shade(horn, 0.8))
    stripes = (
        [(_set([(0.0, 0.03), (0.3, -0.03), (0.3, -0.05), (0.0, 0.0)], poll, angle), face)]
        if face != body
        else []
    )
    _part(
        p,
        b,
        head,
        body,
        stripes,
        [
            (
                _set([(-0.2, -0.05), (0.4, -0.05), (0.4, -0.3), (-0.2, -0.3)], poll, angle),
                SHADE_TONE,
                0.12,
            )
        ],
    )
    _part(p, b, _set(GOAT_BEARD, poll, angle), shade(face, 0.9))
    for q0, q1 in pairwise(horns[1]):
        _bar(p, q0, q1, 0.05 * BEAST, horn)
    _ear(p, b, poll, angle, 1, face)
    for leg in (GOAT_FRONT_LEG, GOAT_HIND_LEG):
        _part(
            p,
            b,
            leg,
            body,
            [(sock, face), (hoof, (50, 44, 40))],
            [([(-1.0, 0.5), (1.0, 0.5), (1.0, 0.3), (-1.0, 0.3)], SHADE_TONE, 0.1)],
            y=0.1,
        )
    return b.at(0.36, 0.0, 0.68)


def _fill_tethered_goat(X: float, Y: float, rng: random.Random) -> _FillThing:
    """A goat tethered by a rope to a stake driven into the ground, grazing or looking up."""
    a = rng.uniform(0, math.tau)
    stake = (X + math.cos(a) * 1.6, Y + math.sin(a) * 1.2)
    heading = rng.uniform(-0.6, 0.6) + rng.choice((0.0, math.pi))
    coat = rng.choice(GOATS)
    grazing = rng.random() < 0.6
    seed = rng.randrange(1 << 16)

    def draw(p: Painter, at_) -> None:
        r = random.Random(seed)

        def post() -> None:
            _bar(p, at_(*stake, 0.0), at_(*stake, 0.4), 0.08 * M, shade(BARK, 1.1))
            x, y = at_(*stake, 0.4)
            p.blob(x - 0.05 * M, y - 0.03 * M, x + 0.05 * M, y + 0.03 * M, shade(SPLIT_WOOD, 0.9))

        def rope(neck: Point) -> None:
            top = at_(*stake, 0.32)
            sag = at_((stake[0] + X) / 2, (stake[1] + Y) / 2, 0.02)
            mid = ((top[0] + neck[0]) / 2, max(sag[1], (top[1] + neck[1]) / 2))
            for q0, q1 in pairwise(_fill_bezier(top, mid, neck, 12)):
                _bar(p, q0, q1, 0.035 * M, (176, 156, 112))

        behind = stake[1] < Y
        if behind:
            post()
            rope(Pose(*at_(X, Y), heading, BEAST).at(0.36, 0.0, 0.68))
        neck = _fill_goat(p, *at_(X, Y), heading, coat, grazing, r)
        if not behind:
            rope(neck)
            post()

    return _fill_painted(X, Y, draw, 4, 4, 3)


def _fill_log_pile(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A woodpile of split logs stacked in a rick with an uneven top, their pale split ends to the
    viewer and bark along its top, a few boards laid over it and some logs fallen at its foot."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy
    length, depth = 2.6, 0.6
    cols = int(length / 0.2)
    tops = [
        0.75 + 0.3 * math.sin(i * 0.5 + rng.uniform(0, 1)) * rng.uniform(0.6, 1)
        for i in range(cols)
    ]
    ends = [[rng.uniform(0.82, 1.12) for _ in range(8)] for _ in range(cols)]
    fallen = [
        (rng.uniform(-1.2, 1.2), rng.uniform(0.6, 1.2), rng.uniform(0, 180))
        for _ in range(rng.randint(2, 4))
    ]
    covered = rng.random() < 0.6

    def P(s: float, t: float) -> tuple[float, float]:
        return (X + ux * s + vx * t, Y + uy * s + vy * t)

    def draw(p: Painter, at_) -> None:
        for i in range(cols):
            s0 = -length / 2 + i * length / cols
            s1 = s0 + length / cols
            z = tops[i]
            p.polygon(
                [
                    at_(*P(s0, -depth / 2), z),
                    at_(*P(s1, -depth / 2), z),
                    at_(*P(s1, depth / 2), z),
                    at_(*P(s0, depth / 2), z),
                ],
                shade(BARK, ends[i][0]),
            )
            p.polygon(
                [
                    at_(*P(s0, depth / 2), 0),
                    at_(*P(s1, depth / 2), 0),
                    at_(*P(s1, depth / 2), z),
                    at_(*P(s0, depth / 2), z),
                ],
                shade(BARK, 0.55),
            )
            for j in range(int(z / 0.17)):
                c = at_(*P((s0 + s1) / 2, depth / 2), 0.09 + j * 0.17)
                r = 0.085 * M
                k = ends[i][j % 8]
                p.blob(c[0] - r, c[1] - r, c[0] + r, c[1] + r, shade(SPLIT_WOOD, k * 0.62))
                p.blob(
                    c[0] - r * 0.8,
                    c[1] - r * 0.85,
                    c[0] + r * 0.6,
                    c[1] + r * 0.6,
                    shade(SPLIT_WOOD, k),
                )
        if covered:
            z = max(tops) + 0.04
            for o in (-0.22, 0.0, 0.22):
                a = at_(*P(-length / 2 - 0.1, o), z + o * 0.1)
                b = at_(*P(length / 2 + 0.1, o), z + o * 0.1)
                _bar(p, a, b, 0.2 * M, shade(GREY_BOARDS, 1.05 - o))
        for s, t, turn in fallen:
            fx, fy = _fill_unit(turn)
            c = P(s, t)
            a = at_(c[0] - fx * 0.3, c[1] - fy * 0.3, 0.07)
            b = at_(c[0] + fx * 0.3, c[1] + fy * 0.3, 0.07)
            _bar(p, a, b, 0.14 * M, shade(BARK, 0.95))
            p.blob(b[0] - 0.07 * M, b[1] - 0.07 * M, b[0] + 0.07 * M, b[1] + 0.07 * M, SPLIT_WOOD)

    return _fill_painted(X, Y, draw, 2.5, 2.2, 2)


def _fill_chopping_block(X: float, Y: float, rng: random.Random) -> list[_FillThing]:
    """A chopping block, a sawn stump with its rings on top and an axe left stuck in it, split
    billets lying round it."""
    turn = rng.uniform(-40, 40)

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.32, 0, 0.48, BARK, None, n=18)
        for t in np.linspace(-0.9, 0.9, 6):
            x, y = at_(X + 0.3 * math.sin(t), Y + 0.3 * math.cos(t), 0)
            _bar(p, (x, y), (x, y - 0.46 * M), 0.025 * M, shade(BARK, 0.7))
        p.polygon([at_(*c, 0.48) for c in _fill_disc(X, Y, 0.32, 18)], shade(SPLIT_WOOD, 0.95))
        for rr in (0.22, 0.12):
            pts = [at_(*c, 0.48) for c in _fill_disc(X, Y, rr, 14)]
            for q0, q1 in zip(pts, pts[1:] + pts[:1], strict=True):
                _bar(p, q0, q1, 0.02 * M, shade(SPLIT_WOOD, 0.78))
        ux, uy = _fill_unit(180 + turn)
        head = (X + 0.04, Y)
        handle = (head[0] + ux * 0.55, head[1] + uy * 0.55)
        _bar(p, at_(*head, 0.5), at_(*handle, 0.95), 0.05 * M, (196, 168, 118))
        x, y = at_(*head, 0.48)
        p.polygon(
            [
                (x - 0.12 * M, y - 0.12 * M),
                (x + 0.1 * M, y - 0.12 * M),
                (x + 0.07 * M, y + 0.02 * M),
                (x - 0.09 * M, y + 0.02 * M),
            ],
            (96, 98, 100),
        )
        _bar(
            p, (x - 0.12 * M, y - 0.12 * M), (x + 0.1 * M, y - 0.12 * M), 0.03 * M, (150, 152, 154)
        )

    out = [_fill_painted(X, Y, draw, 1.2, 1.5, 1)]
    for _ in range(rng.randint(3, 5)):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.55, 1.1)
        bx, by = X + math.cos(a) * d, Y + math.sin(a) * d * 0.8
        turn_ = rng.uniform(0, 180)

        def billet(p: Painter, at_, bx=bx, by=by, turn_=turn_) -> None:
            fx, fy = _fill_unit(turn_)
            a_, b_ = (
                at_(bx - fx * 0.22, by - fy * 0.22, 0.05),
                at_(bx + fx * 0.22, by + fy * 0.22, 0.05),
            )
            _bar(p, a_, b_, 0.1 * M, shade(SPLIT_WOOD, 0.85))
            _bar(p, (a_[0], a_[1] - 0.03 * M), (b_[0], b_[1] - 0.03 * M), 0.04 * M, SPLIT_WOOD)

        out.append(_fill_painted(bx, by, billet, 0.6, 0.4, 0.4))
    return out


def _fill_rain_barrel(X: float, Y: float) -> _FillThing:
    """An old barrel set on two flat stones to catch the rain, its staves bound with rusty hoops,
    open at the top on dark water with the sky's glint in it."""
    wood = (122, 90, 58)

    def draw(p: Painter, at_) -> None:
        for dx in (-0.22, 0.22):
            _fill_prism(
                p,
                at_,
                _fill_rect(X + dx, Y, 0, 0.34, 0.6),
                0,
                0.14,
                (150, 146, 136),
                (172, 168, 158),
            )
        _fill_cylinder(p, at_, X, Y, 0.38, 0.14, 1.06, wood, None, n=18)
        for t in np.linspace(-1.2, 1.2, 7):
            x, y = at_(X + 0.38 * math.sin(t), Y + 0.38 * math.cos(t), 0.14)
            _bar(p, (x, y), (x, y - 0.92 * M), 0.02 * M, shade(wood, 0.66))
        for z in (0.28, 0.62, 0.98):
            pts = [
                at_(X + 0.39 * math.cos(t), Y + 0.39 * math.sin(t), z)
                for t in np.linspace(0, math.pi, 10)
            ]
            for q0, q1 in pairwise(pts):
                _bar(p, q0, q1, 0.05 * M, (104, 64, 42))
        p.polygon([at_(*c, 1.06) for c in _fill_disc(X, Y, 0.38, 18)], shade(wood, 0.9))
        p.polygon([at_(*c, 1.0) for c in _fill_disc(X, Y, 0.32, 18)], (40, 50, 54))
        x, y = at_(X - 0.1, Y - 0.12, 1.0)
        p.blob(x - 0.09 * M, y - 0.03 * M, x + 0.09 * M, y + 0.03 * M, (150, 170, 180))

    return _fill_painted(X, Y, draw, 1, 1.6, 0.8)


def _fill_cart_wheel(p: Painter, at_, X: float, Y: float, along: float, tilt: float) -> None:
    """An old spoked cart wheel 1.2 metres across with its iron tyre, standing on edge across
    `along` and leaning `tilt` radians over, or lying flat at a tilt of a right angle."""
    ux, uy = _fill_unit(along)
    nx, ny = -uy, ux
    r = 0.6
    zc = r * math.cos(tilt)

    def rim(t: float, k: float = 1.0) -> Point:
        c, s = math.cos(t) * r * k, math.sin(t) * r * k
        return at_(
            X + ux * c + nx * math.sin(tilt) * s,
            Y + uy * c + ny * math.sin(tilt) * s,
            zc + math.cos(tilt) * s + 0.04,
        )

    ts = np.linspace(0, math.tau, 25)
    for q0, q1 in pairwise([rim(t) for t in ts]):
        _bar(p, q0, q1, 0.12 * M, (118, 90, 62))
    hub = rim(0, 0)
    for t in np.linspace(0, math.tau, 11)[:-1]:
        _bar(p, hub, rim(t, 0.92), 0.05 * M, (140, 112, 78))
    for q0, q1 in pairwise([rim(t, 1.04) for t in ts]):
        _bar(p, q0, q1, 0.05 * M, (64, 56, 52))
    p.blob(hub[0] - 0.1 * M, hub[1] - 0.1 * M, hub[0] + 0.1 * M, hub[1] + 0.1 * M, (90, 70, 50))


def _fill_tin_bath(p: Painter, at_, X: float, Y: float, along: float) -> None:
    """A galvanised tin bath, a long tub with a rolled rim, dulled and rusting in patches."""
    ux, uy = _fill_unit(along)
    nx, ny = -uy, ux
    a, b, high = 0.65, 0.32, 0.4

    def ring(t: float, k: float, z: float) -> Point:
        return at_(
            X + ux * math.cos(t) * a * k + nx * math.sin(t) * b * k,
            Y + uy * math.cos(t) * a * k + ny * math.sin(t) * b * k,
            z,
        )

    ts = np.linspace(0, math.tau, 29)
    p.polygon([ring(t, 1.0, high) for t in ts], shade(TIN, 0.55))
    p.polygon([ring(t, 0.82, 0.04) for t in ts], shade(TIN, 0.7))
    for t0, t1 in pairwise(ts):
        my = uy * math.cos((t0 + t1) / 2) + ny * math.sin((t0 + t1) / 2)
        if my > 0:
            mx = ux * math.cos((t0 + t1) / 2) + nx * math.sin((t0 + t1) / 2)
            p.polygon(
                [ring(t0, 0.85, 0), ring(t1, 0.85, 0), ring(t1, 1.0, high), ring(t0, 1.0, high)],
                shade(TIN, _fill_tone(mx, my) * 0.95),
            )
    for q0, q1 in pairwise([ring(t, 1.0, high) for t in ts]):
        _bar(p, q0, q1, 0.05 * M, shade(TIN, 1.1))
    front = math.atan2(ny, uy)
    for t in (front - 0.7, front + 0.5):
        x, y = ring(t, 0.95, high * 0.45)
        p.blob(x - 0.1 * M, y - 0.07 * M, x + 0.1 * M, y + 0.07 * M, (136, 92, 60))


def _fill_lying_barrel(p: Painter, at_, X: float, Y: float, along: float) -> None:
    """A barrel lying on its side along `along`, its staves lit round its curve, iron hoops round
    it and its end to the viewer if it faces that way."""
    ux, uy = _fill_unit(along)
    nx, ny = -uy, ux
    if ny < 0:
        nx, ny = -nx, -ny
    r, half = 0.32, 0.45
    wood = (128, 92, 58)

    def pt(s: float, t: float, k: float = 1.0) -> Point:
        c = math.cos(t) * r * k
        return at_(X + ux * s + nx * c, Y + uy * s + ny * c, r + math.sin(t) * r * k)

    ts = np.linspace(-math.pi, math.pi, 21)
    strips = []
    for t0, t1 in pairwise(ts):
        t = (t0 + t1) / 2
        facing = ny * math.cos(t) * 0.5 + math.sin(t) * 0.87
        light = -0.62 * nx * math.cos(t) - 0.58 * ny * math.cos(t) + 0.53 * math.sin(t)
        strips.append((facing, t0, t1, 0.7 + 0.45 * max(0.0, light)))
    for _, t0, t1, lit in sorted(strips):
        p.polygon(
            [
                pt(-half, t0),
                pt(0, t0, 1.06),
                pt(half, t0),
                pt(half, t1),
                pt(0, t1, 1.06),
                pt(-half, t1),
            ],
            shade(wood, lit),
        )
    seen = math.atan2(0.87, 0.5 * ny)
    for s in (-0.32, -0.12, 0.12, 0.32):
        k = 1.06 - abs(s) * 0.15
        pts = [pt(s, t, k + 0.02) for t in np.linspace(seen - 1.45, seen + 1.45, 12)]
        for q0, q1 in pairwise(pts):
            _bar(p, q0, q1, 0.05 * M, (70, 60, 54))
    end = half if uy > 0 else -half
    if abs(uy) > 0.15:
        p.polygon([pt(end, t) for t in ts], shade(wood, 0.82))
        p.polygon([pt(end, t, 0.85) for t in ts], shade(wood, 0.68))


def _fill_junk(X: float, Y: float, along: float, rng: random.Random) -> list[_FillThing]:
    """A heap of junk: an old cart wheel leant up or lying flat, a broken barrow upturned, a
    barrel standing and one rolled on its side, a tin bath, some loose boards, and nettles
    growing up through it."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    if vy < 0:
        vx, vy = -vx, -vy
    spots = [(-1.3, -0.4), (-0.3, -0.7), (0.8, -0.5), (1.4, 0.4), (0.1, 0.5), (-1.0, 0.7)]
    rng.shuffle(spots)
    out = []

    def P(s: float, t: float) -> tuple[float, float]:
        return (X + ux * s + vx * t, Y + uy * s + vy * t)

    standing = P(*spots[0])
    out.append(_fill_barrel(*standing))
    wheel = P(*spots[1])
    tilt = rng.choice((0.25, 0.35, math.pi / 2))
    turn = along + rng.uniform(-30, 30)
    out.append(
        _fill_painted(
            *wheel, lambda p, at_: _fill_cart_wheel(p, at_, *wheel, turn, tilt), 1.2, 1.6, 1.2
        )
    )
    bath = P(*spots[2])
    turn_b = along + rng.uniform(-25, 25)
    out.append(
        _fill_painted(*bath, lambda p, at_: _fill_tin_bath(p, at_, *bath, turn_b), 1.2, 1, 1)
    )
    lying = P(*spots[3])
    turn_l = along + rng.uniform(-60, 60)
    out.append(
        _fill_painted(
            *lying, lambda p, at_: _fill_lying_barrel(p, at_, *lying, turn_l), 1.2, 1.2, 1
        )
    )
    barrow = P(*spots[4])
    out.append(_fill_upturned_barrow(*barrow, along + rng.uniform(-40, 40), rng))
    boards = P(*spots[5])
    planks = [
        (
            rng.uniform(-0.3, 0.3),
            rng.uniform(-0.3, 0.3),
            along + rng.uniform(-50, 50),
            rng.uniform(1.4, 2.0),
        )
        for _ in range(rng.randint(2, 3))
    ]

    def lay_boards(p: Painter, at_) -> None:
        for i, (ds, dt, turn_, long) in enumerate(planks):
            c = (boards[0] + ds, boards[1] + dt)
            _fill_prism(
                p,
                at_,
                _fill_rect(*c, turn_, long, 0.22),
                i * 0.03,
                i * 0.03 + 0.03,
                GREY_BOARDS,
                shade(GREY_BOARDS, 1.05 - i * 0.05),
            )

    out.append(_fill_painted(*boards, lay_boards, 1.5, 0.6, 1.2))
    for _ in range(rng.randint(2, 3)):
        s, t = rng.uniform(-1.6, 1.6), rng.uniform(-0.9, 0.9)
        q = P(s, t)
        out.append(_FillThing(*q, _fill_shrub(rng, rng.uniform(0.35, 0.5), "dark")))
    return out


def _fill_upturned_barrow(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A broken wheelbarrow tipped upside down, its tray on the ground, its handles in the air,
    one of them snapped, its wheel gone."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    wood = (132, 108, 80)
    snapped = rng.choice((-1, 1))

    def P(a: float, b: float) -> tuple[float, float]:
        return (X + ux * a + vx * b, Y + uy * a + vy * b)

    def draw(p: Painter, at_) -> None:
        mouth = [P(-0.45, -0.36), P(0.45, -0.3), P(0.45, 0.3), P(-0.45, 0.36)]
        floor = [P(-0.3, -0.24), P(0.3, -0.2), P(0.3, 0.2), P(-0.3, 0.24)]
        faces = []
        for i in range(4):
            a, b = mouth[i], mouth[(i + 1) % 4]
            c, d = floor[(i + 1) % 4], floor[i]
            my = (a[1] + b[1]) / 2 - Y
            mx = (a[0] + b[0]) / 2 - X
            faces.append(
                (my, [at_(*a, 0), at_(*b, 0), at_(*c, 0.34), at_(*d, 0.34)], _fill_tone(mx, my))
            )
        for my, quad, tone in sorted(faces, key=lambda f: f[0]):
            if my > -0.05:
                p.polygon(quad, shade(wood, tone))
        p.polygon([at_(*c, 0.34) for c in floor], shade(wood, 1.08))
        for b in (-0.3, 0.3):
            long = 0.5 if b * snapped > 0 else 1.0
            _bar(
                p,
                at_(*P(-0.3, b * 0.8), 0.34),
                at_(*P(-0.3 - long * 0.8, b * 1.2), 0.34 + long * 0.45),
                0.06 * M,
                shade(wood, 0.8),
            )
        _bar(p, at_(*P(0.35, -0.2), 0.34), at_(*P(0.75, -0.15), 0.55), 0.05 * M, shade(wood, 0.75))
        _bar(p, at_(*P(0.35, 0.2), 0.34), at_(*P(0.75, 0.15), 0.55), 0.05 * M, shade(wood, 0.75))

    return _fill_painted(X, Y, draw, 2, 1.5, 1.5)


# The crops left to bolt in a poor yard's patch: cabbages run up to yellow flower, lettuces gone to
# seed in pale spires, leeks and onions holding up round seed heads, among thistles and weeds.
GONE_TO_SEED = ("cabbage", "lettuce", "leek", "thistle")


def _fill_seed_heads(
    X: float, Y: float, along: float, length: float, rng: random.Random
) -> _FillThing:
    """A row of vegetables gone to seed among weeds, `length` metres along `along`."""
    ux, uy = _fill_unit(along)
    n = max(2, int(length / 0.5))
    plants = []
    for i in range(n):
        if rng.random() < 0.2:
            continue
        t = (i / (n - 1) - 0.5) * length + rng.uniform(-0.15, 0.15)
        plants.append(
            (
                X + ux * t + rng.uniform(-0.15, 0.15),
                Y + uy * t + rng.uniform(-0.2, 0.2),
                rng.choice(GONE_TO_SEED),
                rng.uniform(0.8, 1.2),
                rng.random(),
            )
        )

    def draw(p: Painter, at_) -> None:
        for x0, y0, kind, k, v in sorted(plants, key=lambda q: q[1]):
            x, y = at_(x0, y0)
            m = M * k
            p.blob(x - 0.3 * m, y - 0.12 * m, x + 0.35 * m, y + 0.1 * m, (40, 44, 28), 80)
            if kind == "cabbage":
                p.blob(x - 0.3 * m, y - 0.25 * m, x + 0.3 * m, y + 0.06 * m, (88, 118, 86))
                _bar(p, (x, y - 0.1 * m), (x + 0.05 * m, y - 1.1 * m), 0.06 * m, (110, 140, 90))
                for j in range(6):
                    fx = x + (v * 7 + j * 0.37) % 0.5 * m - 0.22 * m
                    fy = y - (0.75 + (j * 0.29 + v) % 0.45) * m
                    p.blob(
                        fx - 0.06 * m, fy - 0.05 * m, fx + 0.06 * m, fy + 0.05 * m, (206, 190, 84)
                    )
            elif kind == "lettuce":
                p.blob(x - 0.2 * m, y - 0.2 * m, x + 0.2 * m, y + 0.05 * m, (120, 150, 70))
                tip = (x + (v - 0.5) * 0.2 * m, y - 1.0 * m)
                _bar(p, (x, y - 0.1 * m), tip, 0.1 * m, (110, 140, 70))
                for j in range(5):
                    fy = y - (0.5 + j * 0.11) * m
                    p.blob(
                        x - 0.08 * m, fy - 0.04 * m, x + 0.08 * m, fy + 0.04 * m, (176, 176, 120)
                    )
            elif kind == "leek":
                for j in range(2):
                    dx = (j - 0.5) * 0.18 * m
                    _bar(p, (x + dx, y), (x + dx * 1.5, y - 1.15 * m), 0.04 * m, (120, 140, 96))
                    hx, hy = x + dx * 1.5, y - 1.2 * m
                    p.blob(
                        hx - 0.09 * m,
                        hy - 0.09 * m,
                        hx + 0.09 * m,
                        hy + 0.09 * m,
                        (168, 146, 156) if v > 0.5 else (204, 198, 178),
                    )
                p.blob(x - 0.15 * m, y - 0.3 * m, x + 0.15 * m, y + 0.02 * m, (90, 118, 70))
            else:
                p.blob(x - 0.25 * m, y - 0.5 * m, x + 0.25 * m, y + 0.04 * m, (92, 116, 76))
                p.blob(x - 0.15 * m, y - 0.45 * m, x + 0.1 * m, y - 0.2 * m, (120, 140, 96))
                for j in range(3):
                    fx = x + (j - 1) * 0.12 * m
                    _bar(p, (x, y - 0.3 * m), (fx, y - 0.85 * m), 0.03 * m, (100, 124, 80))
                    p.blob(fx - 0.05 * m, y - 0.92 * m, fx + 0.05 * m, y - 0.82 * m, (138, 96, 128))

    return _fill_painted(X, Y, draw, length / 2 + 1, 1.8, 1)


def _fill_weedy_patch(cv: _FillCanvas, w: _FillWedge, rect, rng: random.Random) -> None:
    """A small vegetable patch let go, over `rect` (rho0, rho1, lam0, lam1) of the wedge: dug
    earth ridged in rows along the wall, grass and weeds creeping back over it, what was sown
    there gone to seed, and a few bean canes leaning."""
    rho0, rho1, lam0, lam1 = rect
    mask, sl, X, Y = cv.poly(_fill_rect_points(w, rect), 0.3)
    rho, _ = w.local(X, Y)
    wave = np.cos((rho1 - rho) / 0.8 * math.tau)
    creep = np.clip((noise(X, Y, 1.2, 61) - 0.2) * 3, 0, 1)
    cv.lay(mask * creep, _fill_earth_colour(X, Y, SOIL, 21, 0.94 + 0.08 * wave), sl)
    along = math.degrees(math.atan2(w.ty, w.tx))
    rows = max(1, int((rho1 - rho0) / 0.9))
    for i in range(rows):
        rho_ = rho1 - 0.45 - i * (rho1 - rho0 - 0.9) / max(1, rows - 1)
        q = w.point(rho_, (lam0 + lam1) / 2)
        cv.add(_fill_seed_heads(*q, along, lam1 - lam0 - 0.6, rng))
    for _ in range(rng.randint(2, 3)):
        q = w.point(rng.uniform(rho0 + 0.5, rho1 - 0.5), rng.uniform(lam0 + 0.4, lam1 - 0.4))
        lean = rng.uniform(-0.5, 0.5)

        def cane(p: Painter, at_, q=q, lean=lean) -> None:
            _bar(p, at_(*q, 0), at_(q[0] + lean, q[1], 1.7), 0.04 * M, (176, 150, 104))

        cv.add(_fill_painted(*q, cane, 1.5, 2.2, 0.5))


def _fill_rickety_fence(a, b, rng: random.Random, look: str, gaps=()) -> list[_FillThing]:
    """A rickety fence from a to b, in pieces laid in depth on their own: a wattle of hazel rods
    woven between stakes, leaning this way and that, holed and ragged along its top; or grey
    weathered pickets on two rails between posts, some leaning, some broken short, some gone.
    Gateposts stand each side of a gap, and the gate hangs open from one of them, sagging."""
    total = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / total, (b[1] - a[1]) / total
    nx, ny = -uy, ux
    if ny < 0:
        nx, ny = -nx, -ny
    tone = _fill_tone(nx, ny)
    out = []
    seed = rng.randrange(1 << 16)
    for s0, s1 in _fill_spans(total, gaps):
        p0 = (a[0] + ux * s0, a[1] + uy * s0)
        p1 = (a[0] + ux * s1, a[1] + uy * s1)
        for q0, q1 in _fill_chunks(p0, p1, 3.0):
            seed += 1

            def draw(p: Painter, at_, q0=q0, q1=q1, seed=seed) -> None:
                r = random.Random(seed)
                length = math.dist(q0, q1)
                tilt = r.uniform(-0.16, 0.16)

                def pt(t: float, z: float, lean: float = 0.0) -> Point:
                    k = tilt * z
                    return at_(
                        q0[0] + ux * (t + lean * z) + nx * k,
                        q0[1] + uy * (t + lean * z) + ny * k,
                        z,
                    )

                if look == "wattle":
                    stakes = [0.0]
                    while stakes[-1] < length - 0.6:
                        stakes.append(min(length, stakes[-1] + r.uniform(0.8, 1.1)))
                    stakes[-1] = length
                    high = [r.uniform(0.85, 1.1) for _ in stakes]
                    hole = (
                        (r.uniform(0, length), r.uniform(0.4, 0.9), r.uniform(0.2, 0.6))
                        if r.random() < 0.5
                        else None
                    )
                    row = 0
                    z = 0.06
                    while z < max(high):
                        for i, (t0, t1) in enumerate(pairwise(stakes)):
                            if z > min(high[i], high[i + 1]) - r.uniform(0, 0.12):
                                continue
                            if hole and abs((t0 + t1) / 2 - hole[0]) < hole[1] and z > hole[2]:
                                continue
                            k = tone * (1.12 if (row + i) % 2 else 0.82) * r.uniform(0.9, 1.08)
                            sag = 0.03 * r.random()
                            _bar(
                                p, pt(t0, z), pt((t0 + t1) / 2, z - sag), 0.11 * M, shade(WATTLE, k)
                            )
                            _bar(
                                p,
                                pt((t0 + t1) / 2, z - sag),
                                pt(t1, z),
                                0.11 * M,
                                shade(WATTLE, k * 0.94),
                            )
                        row += 1
                        z += 0.12
                    for i, t in enumerate(stakes):
                        _bar(p, pt(t, 0), pt(t, high[i] + 0.14), 0.09 * M, shade(BARK, tone * 1.1))
                        if r.random() < 0.5:
                            x, y = pt(t + r.uniform(-0.3, 0.3), high[i])
                            _bar(
                                p,
                                (x, y),
                                (x + r.uniform(-0.1, 0.1) * M, y - 0.2 * M),
                                0.03 * M,
                                shade(WATTLE, tone),
                            )
                else:
                    posts = [0.0, length] if length < 2.6 else [0.0, length / 2, length]
                    for z in (0.3, 0.82):
                        _bar(
                            p,
                            pt(0, z),
                            pt(length, z - r.uniform(-0.05, 0.08)),
                            0.07 * M,
                            shade(GREY_BOARDS, tone * 0.72),
                        )
                    for t in posts:
                        _bar(p, pt(t, 0), pt(t, 1.1), 0.11 * M, shade(GREY_BOARDS, tone * 0.85))
                    t = 0.1
                    while t < length - 0.05:
                        roll = r.random()
                        if roll > 0.1:
                            lean = r.uniform(-0.18, 0.18) if roll < 0.24 else 0.0
                            tall = r.uniform(0.92, 1.02) if roll < 0.92 else r.uniform(0.45, 0.65)
                            k = tone * r.uniform(0.88, 1.08)
                            c = shade(GREY_BOARDS, k * 1.08)
                            _bar(p, pt(t, 0.04, lean), pt(t, tall, lean), 0.085 * M, c)
                            x, y = pt(t, tall, lean)
                            p.polygon(
                                [(x - 0.043 * M, y), (x + 0.043 * M, y), (x, y - 0.08 * M)], c
                            )
                        t += 0.17

            mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
            out.append(_fill_painted(mx, my, draw, 3.5, 2.5, 2.0))
    for g0, g1 in gaps:
        for t in (g0, g1):
            c = (a[0] + ux * t, a[1] + uy * t)

            def post(p: Painter, at_, c=c) -> None:
                _fill_prism(
                    p,
                    at_,
                    _fill_rect(*c, math.degrees(math.atan2(uy, ux)), 0.16, 0.16),
                    0,
                    1.3,
                    shade(GREY_BOARDS, 0.9),
                    shade(GREY_BOARDS, 1.1),
                )

            out.append(_fill_painted(*c, post, 1, 2, 1))
        hinge = (a[0] + ux * g0, a[1] + uy * g0)
        swing = math.radians(rng.uniform(55, 95))
        inward = (-nx, -ny) if (a[0] + b[0]) * nx + (a[1] + b[1]) * ny > 0 else (nx, ny)
        dx = ux * math.cos(swing) + inward[0] * math.sin(swing)
        dy = uy * math.cos(swing) + inward[1] * math.sin(swing)
        leaf = g1 - g0 - 0.3
        free = (hinge[0] + dx * leaf, hinge[1] + dy * leaf)

        def gate(p: Painter, at_, hinge=hinge, free=free) -> None:
            def g(t: float, z: float) -> Point:
                return at_(
                    hinge[0] + (free[0] - hinge[0]) * t,
                    hinge[1] + (free[1] - hinge[1]) * t,
                    z - 0.16 * t,
                )

            k = 0.95
            for z in (0.2, 0.62, 1.0):
                _bar(p, g(0.05, z), g(1.0, z), 0.09 * M, shade(GREY_BOARDS, k))
            for t in (0.05, 1.0):
                _bar(p, g(t, 0.16), g(t, 1.04), 0.08 * M, shade(GREY_BOARDS, k * 0.9))
            _bar(p, g(0.05, 0.22), g(1.0, 0.98), 0.07 * M, shade(GREY_BOARDS, k * 0.82))

        mid = ((hinge[0] + free[0]) / 2, (hinge[1] + free[1]) / 2)
        out.append(_fill_painted(*mid, gate, 2.5, 2, 2))
    return out


def _fill_worn_path(cv: _FillCanvas, w: _FillWedge, pts, width: float) -> None:
    """A footpath trodden into the rough ground along `pts` from the gate, its edges ragged where
    the grass reaches in, narrowing and fading out towards its end where the feet that wore it
    spread over the yard; cut off where the wedge's ground ends."""
    xs = [q[0] for q in pts]
    ys = [q[1] for q in pts]
    pad = width + 1.0
    sl, X, Y = cv.region(min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad)
    d, along = _fill_seg_dist(X, Y, pts)
    fade = np.clip((1 - along / _fill_length(pts)) / 0.5, 0, 1)
    half = width / 2 * (0.5 + 0.5 * fade)
    ragged = (_fill_tufts(X, Y, ROUGH_SEED + 30) - 0.5) * 0.9
    cover = np.clip((half - d) / 0.3 + ragged + 0.5, 0, 1) * fade**0.7
    cover = cover * _fill_soft(w.ground_sd(X, Y), 0.08)
    tex = _fill_earth_colour(X, Y, ROUGH_EARTH, WALK_SEED)
    cv.lay(cover, tex * (0.9 + 0.1 * fade)[..., None], sl, base=True)


def _fill_yard(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A poor smallholding's yard on rough ground behind a rickety fence of wattle or grey pickets
    with a gap for its sagging gate: in each wedge, by its side (_fill_yard_plan), one big thing, a
    lean-to shed of grey boards under rusty corrugated iron, a sagging privy, a goat tethered to a
    stake, a weedy vegetable patch gone to seed or washing on a line between two poles, a short
    path worn in from the gate bending towards it; two small ones, a woodpile, hens scratching by
    their coop, a heap of junk, a chopping block with its axe in it or a rain barrel, and often a
    third of these; odds and ends (YARD_BITS) lying about; now and then an old tree and someone
    about, and scrub grown up thick along the fence (SCRUB). The middle of the cell, out to
    YARD_CLEAR, is left free for the buildings of its other sixths."""
    fence, big, *small = _fill_yard_plan()[w.side]
    _fill_ground_rough(cv, w)
    along = math.degrees(math.atan2(w.ty, w.tx))
    gate = w.point(w.reach + 0.4, 0.0)
    path = [gate, w.point(w.wall - YARD_PATH, 0.0)]
    taken: list[Circle] = [(*w.point(w.wall, 0.0), 3.0)]

    def clear(X: float, Y: float, need: float = 1.6) -> bool:
        return _fill_near(X, Y, path) > need

    def spot(r: float, lo: float, hi: float) -> tuple[float, float] | None:
        found = w.scatter(
            rng,
            1,
            r + 0.6,
            r * 2 + 1.5,
            taken,
            lambda X, Y: (
                clear(X, Y, r + 1.4)
                and max(lo, YARD_CLEAR) < w.local(X, Y)[0] < hi
                and not w.hides(X, Y, 0.25)
            ),
        )
        return found[0] if found else None

    hut = None
    target = None
    if big == "patch":
        s = rng.choice((-1, 1))
        rho1 = w.wall - 2.4
        rho0 = rho1 - rng.uniform(4.0, 5.0)
        lam0 = 2.0
        lam1 = min(lam0 + rng.uniform(5.0, 6.5), w.half(rho0, SIDE_GAP + 1.0))
        rect = (rho0, rho1, lam0, lam1) if s > 0 else (rho0, rho1, -lam1, -lam0)
        _fill_weedy_patch(cv, w, rect, rng)
        for q in _fill_rect_points(w, rect, 0.6):
            taken.append((q[0], q[1], 1.6))
        target = w.point(rho0 - 1.0, (rect[2] + rect[3]) / 2)
        taken.append(
            (*w.point((rho0 + rho1) / 2, (rect[2] + rect[3]) / 2), (lam1 - lam0) / 2 + 0.6)
        )
    elif big == "washing":
        target = spot(2.6, 18, w.wall - 6)
        if target:
            cv.add(_fill_laundry(*target, along + rng.uniform(-25, 25), rng, DRAB_WASH))
            taken.append((*target, 3.0))
    elif big == "goat":
        target = spot(2.8, 18, w.wall - 5)
        if target:
            _fill_patch(cv, *target, 2.6, 2.2, ROUGH_EARTH, False, 0.5)
            cv.add(_fill_tethered_goat(*target, rng))
            taken.append((*target, 3.2))
    else:
        size = 2.4 if big == "shed" else 1.2
        target = spot(size, 18, w.wall - 4)
        if target:
            turn = along + rng.uniform(-12, 12)
            _fill_shadow(cv, *target, size + 0.6, size * 0.8, 0.26)
            if big == "shed":
                cv.add(_fill_lean_to(*target, turn, rng))
            else:
                cv.add(_fill_privy(*target, turn, rng))
            taken.append((*target, size + 0.8))
            hut = (target, turn, (3.4, 2.3) if big == "shed" else (1.25, 1.35))
    inward = (-w.nx, -w.ny)
    reach = rng.uniform(0.85, 1.0) * YARD_PATH
    way = inward
    if target is not None:
        tx, ty = target[0] - gate[0], target[1] - gate[1]
        far = math.hypot(tx, ty) or 1.0
        bx, by = inward[0] * 0.6 + tx / far * 0.4, inward[1] * 0.6 + ty / far * 0.4
        way = (bx / math.hypot(bx, by), by / math.hypot(bx, by))
        reach = min(reach, max(6.0, far - 3.0))
    end = (gate[0] + way[0] * reach, gate[1] + way[1] * reach)
    if not w.inside(*end, 1.5):
        end = w.point(w.local(*end)[0], 0.0)
    bend = rng.uniform(0.6, 1.6)
    if target is not None:
        cross = (end[0] - gate[0]) * (target[1] - gate[1]) - (end[1] - gate[1]) * (
            target[0] - gate[0]
        )
        bend = math.copysign(bend, cross)
    path = _fill_curve(gate, end, bend)
    _fill_worn_path(cv, w, path, 1.5)
    if rng.random() < 0.6:
        small.append(rng.choice([s for s in YARD_SMALL if s not in small]))
    for thing in small:
        if thing == "barrel" and hut is not None:
            (hx, hy), turn, (length, width) = hut
            ux, uy = _fill_unit(turn)
            vx, vy = (-uy, ux) if ux > 0 else (uy, -ux)
            s = rng.choice((-1, 1))
            q = (
                hx + ux * s * (length / 2 + 0.6) + vx * (width / 2 - 0.5),
                hy + uy * s * (length / 2 + 0.6) + vy * (width / 2 - 0.5),
            )
            if w.inside(*q, 0.6):
                cv.add(_fill_rain_barrel(*q))
                continue
        r = {"woodpile": 1.6, "hens": 2.6, "junk": 2.4, "block": 1.2, "barrel": 0.6}[thing]
        q = spot(r, 0, w.wall - 2.5)
        if q is None:
            continue
        taken.append((q[0], q[1], r + 0.5))
        if thing == "woodpile":
            _fill_shadow(cv, q[0], q[1], 1.6, 0.7, 0.24)
            cv.add(_fill_log_pile(*q, along + rng.uniform(-15, 15), rng))
        elif thing == "hens":
            _fill_patch(cv, q[0], q[1], 3.2, 2.4, ROUGH_EARTH, False, 0.6)
            c = (q[0] - w.nx * 1.8, q[1] - w.ny * 1.8)
            if rng.random() < 0.7 and w.inside(*c, 1.6):
                _fill_shadow(cv, c[0], c[1], 1.0, 0.7, 0.24)
                cv.add(_fill_coop(*c, along + rng.uniform(-10, 10), rng))
            cv.add(_fill_yard_hens(*q, rng, rng.randint(4, 6)))
        elif thing == "junk":
            _fill_patch(cv, q[0], q[1], 2.4, 1.6, ROUGH_MUD, False, 0.35)
            cv.add(*_fill_junk(*q, along + rng.uniform(-20, 20), rng))
        elif thing == "block":
            _fill_chips(cv, q[0], q[1], 1.3)
            cv.add(*_fill_chopping_block(*q, rng))
        else:
            cv.add(_fill_rain_barrel(*q))
    if rng.random() < 0.5:
        q = spot(3.5, 0, w.wall - 7)
        if q:
            cv.add(_fill_tree_at(cv, w, rng, *q, "leafy", rng.uniform(0.5, 0.7)))
    bits = rng.sample(YARD_BITS, rng.randint(3, 4)) + [rng.choice(YARD_BITS)]
    for bit in bits:
        r = {"boards": 1.3, "bucket": 0.3, "sawhorse": 0.9, "hen": 0.8, "heap": 0.8}[bit]
        q = spot(r, 0, w.wall - 1.8)
        if q is None:
            continue
        turn = along + rng.uniform(-30, 30)
        if bit == "boards":
            _fill_shadow(cv, *q, 1.4, 0.5, 0.2)
            cv.add(_fill_board_stack(*q, turn, rng))
        elif bit == "bucket":
            cv.add(_fill_bucket(*q, rng))
        elif bit == "sawhorse":
            _fill_chips(cv, *q, 0.9)
            cv.add(_fill_sawhorse(*q, turn, rng))
        elif bit == "hen":
            cv.add(_fill_yard_hens(*q, rng, rng.randint(1, 2), 0.4))
        else:
            cv.add(_fill_heap(*q, rng, rng.random() < 0.5))
    if rng.random() < 0.5:
        for q in w.scatter(
            rng, 1, 3.0, 2.0, taken, lambda X, Y: clear(X, Y, 1.0) and w.local(X, Y)[0] > YARD_CLEAR
        ):
            cv.add(_fill_person(*q, rng, rng.choice(("woman", "man", "child"))))
    a, b, gaps = _fill_wall(cv, w, rng, fence, YARD_GATE, _fill_rickety_fence)
    for q in _fill_along_wall(w, a, b, gaps, 1.5, (1.2, 2.8), rng):
        greens, flowers = rng.choice(SCRUB)
        for _ in range(rng.randint(2, 3)):
            size = rng.uniform(0.7, 1.3)
            c = (
                q[0] + w.tx * rng.uniform(-0.7, 0.7) - w.nx * rng.uniform(-0.3, 0.6),
                q[1] + w.ty * rng.uniform(-0.7, 0.7) - w.ny * rng.uniform(-0.3, 0.6),
            )
            if not w.inside(*c, size) or any(
                math.hypot(c[0] - x, c[1] - y) < r + size for x, y, r in taken
            ):
                continue
            cv.add(_fill_bush(cv, rng, *c, size, greens, flowers))


def _fill_board_stack(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A stack of old boards on two bearers, none quite square on the one below, grey with the
    weather."""
    ux, uy = _fill_unit(along)
    boards = [
        (
            rng.uniform(-0.15, 0.15),
            rng.uniform(-0.12, 0.12),
            along + rng.uniform(-8, 8),
            rng.uniform(1.8, 2.6),
            rng.uniform(0.85, 1.1),
        )
        for _ in range(rng.randint(5, 8))
    ]

    def draw(p: Painter, at_) -> None:
        for s in (-0.7, 0.7):
            c = (X + ux * s, Y + uy * s)
            _fill_prism(
                p, at_, _fill_rect(*c, along + 90, 0.7, 0.12), 0, 0.1, BARK, shade(BARK, 1.1)
            )
        for i, (dx, dy, turn, long, tone) in enumerate(boards):
            z = 0.1 + i * 0.035
            top = shade(GREY_BOARDS, tone * 1.06)
            _fill_prism(
                p, at_, _fill_rect(X + dx, Y + dy, turn, long, 0.22), z, z + 0.035, GREY_BOARDS, top
            )

    return _fill_painted(X, Y, draw, 2, 1, 1.2)


def _fill_bucket(X: float, Y: float, rng: random.Random) -> _FillThing:
    """A bucket of galvanised tin or of wooden staves, dark inside, its handle up."""
    colour = TIN if rng.random() < 0.6 else (128, 94, 60)

    def draw(p: Painter, at_) -> None:
        _fill_cylinder(p, at_, X, Y, 0.16, 0, 0.3, colour, None, n=12)
        p.polygon([at_(*c, 0.3) for c in _fill_disc(X, Y, 0.16, 12)], shade(colour, 0.45))
        arc = [
            at_(X + 0.16 * math.cos(t), Y, 0.3 + 0.14 * math.sin(t))
            for t in np.linspace(0, math.pi, 7)
        ]
        for q0, q1 in pairwise(arc):
            _bar(p, q0, q1, 0.025 * M, (70, 72, 74))

    return _fill_painted(X, Y, draw, 0.6, 0.7, 0.4)


def _fill_sawhorse(X: float, Y: float, along: float, rng: random.Random) -> _FillThing:
    """A sawhorse of two crossed pairs of legs with a log laid in their crotch, half sawn
    through, the bow saw left standing in the cut."""
    ux, uy = _fill_unit(along)
    vx, vy = -uy, ux
    cut = rng.uniform(-0.3, 0.3)

    def P(s: float, t: float) -> tuple[float, float]:
        return (X + ux * s + vx * t, Y + uy * s + vy * t)

    def legs(p: Painter, at_, s: float) -> None:
        for t in (-1, 1):
            a, b = at_(*P(s, t * 0.32), 0), at_(*P(s, -t * 0.22), 0.9)
            _bar(p, a, b, 0.07 * M, shade(SPLIT_WOOD, 0.62))

    def draw(p: Painter, at_) -> None:
        ends = sorted((-0.4, 0.4), key=lambda s: P(s, 0)[1])
        legs(p, at_, ends[0])
        _bar(p, at_(*P(-0.4, 0), 0.35), at_(*P(0.4, 0), 0.35), 0.06 * M, shade(SPLIT_WOOD, 0.55))
        a, b = at_(*P(-0.85, 0), 0.82), at_(*P(0.85, 0), 0.82)
        _bar(p, a, b, 0.24 * M, BARK)
        _bar(p, (a[0], a[1] - 0.07 * M), (b[0], b[1] - 0.07 * M), 0.06 * M, shade(BARK, 1.3))
        end = a if a[1] > b[1] else b
        p.blob(
            end[0] - 0.12 * M, end[1] - 0.12 * M, end[0] + 0.12 * M, end[1] + 0.12 * M, SPLIT_WOOD
        )
        blade = (at_(*P(cut, 0), 0.75), at_(*P(cut, 0), 1.25))
        _bar(p, *blade, 0.02 * M, (170, 172, 174))
        frame = at_(*P(cut + 0.5, 0), 1.0)
        _bar(p, blade[1], frame, 0.04 * M, (150, 110, 70))
        _bar(p, blade[0], frame, 0.04 * M, (150, 110, 70))
        legs(p, at_, ends[1])

    return _fill_painted(X, Y, draw, 1.5, 1.6, 1)


def _fill_heap(X: float, Y: float, rng: random.Random, dung: bool) -> _FillThing:
    """A small heap of muck forked out of the hen house, dark, with straw in it, or of earth dug
    out, a spade left stuck in it; lit on its upper left."""
    colour = (84, 64, 46) if dung else (128, 102, 72)
    specks = [(rng.uniform(-0.5, 0.5), rng.uniform(0.05, 0.4)) for _ in range(10)]

    def draw(p: Painter, at_) -> None:
        x, y = at_(X, Y)
        m = M
        p.blob(x - 0.75 * m, y - 0.35 * m, x + 0.8 * m, y + 0.25 * m, shade(colour, 0.7))
        p.blob(x - 0.6 * m, y - 0.5 * m, x + 0.55 * m, y + 0.1 * m, colour)
        p.blob(x - 0.45 * m, y - 0.55 * m, x + 0.2 * m, y - 0.15 * m, shade(colour, 1.18))
        if dung:
            for dx, dz in specks:
                fx, fy = x + dx * m, y - dz * m
                _bar(
                    p,
                    (fx - 0.06 * m, fy),
                    (fx + 0.06 * m, fy - 0.02 * m),
                    0.03 * m,
                    (206, 178, 108),
                )
        else:
            _bar(p, at_(X + 0.15, Y, 0.25), at_(X + 0.3, Y, 1.05), 0.05 * M, (170, 136, 90))
            hx, hy = at_(X + 0.31, Y, 1.08)
            _bar(p, (hx - 0.08 * M, hy), (hx + 0.08 * M, hy), 0.04 * M, (150, 116, 76))

    return _fill_painted(X, Y, draw, 1.2, 1.4, 0.6)


def _fill_chips(cv: _FillCanvas, X: float, Y: float, r: float) -> None:
    """Wood chips and bark strewn pale over the ground round a chopping block."""
    sl, Xs, Ys = cv.around(X, Y, r + 0.2, r + 0.2)
    d = np.hypot(Xs - X, Ys - Y) / r
    there = (_fill_hash(Xs * 7, Ys * 5, 71) > 0.55 + 0.4 * d) & (d < 1)
    tone = 0.8 + 0.35 * _fill_hash(Xs * 7, Ys * 5, 72)
    cv.lay(there * 0.9, np.asarray(SPLIT_WOOD, np.float32)[None, None, :] * tone[..., None], sl)


# Where a wedge's park, square or market has its middle, in metres out from the cell's centre,
# and where its walks meet those of the wedges beside it, along their common side.
HUB = 21.0
MEET = 19.0
# What stands in the middle of each wedge of a park, by its side.
PARK_CENTRES = ("statue", "bandstand", "urn", "statue", "urn", "bandstand")


def _fill_meet(w: _FillWedge, s: int) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where a walk leaves the wedge across its side `s` (-1 or 1), MEET metres out along it,
    and the way it leaves, square to the side."""
    a = math.radians(w.theta + s * 30)
    point = (MEET * math.cos(a), MEET * math.sin(a))
    out = math.radians(w.theta + s * 120)
    return point, (math.cos(out), math.sin(out))


def _fill_side_walk(w: _FillWedge, hub, ring: float, s: int):
    """A walk from the ring round the wedge's middle out across its side `s`, leaving square to
    it, so it runs on into the walk of the wedge beside it."""
    (mx, my), (ox, oy) = _fill_meet(w, s)
    hx, hy = hub
    d = math.hypot(mx - hx, my - hy)
    start = (hx + (mx - hx) / d * ring, hy + (my - hy) / d * ring)
    before = (mx - ox * 3.5, my - oy * 3.5)
    mid = ((start[0] + before[0]) / 2 - w.nx * 1.2, (start[1] + before[1]) / 2 - w.ny * 1.2)
    return _fill_spline(
        [start, mid, before, (mx - ox * 1.2, my - oy * 1.2), (mx + ox * 0.6, my + oy * 0.6)], 8
    )


def _fill_park_walk(side: int, s: int):
    """The walk of a park's wedge `side` out across its side `s`: drawn by both wedges of that
    side, so where their ground overlaps both show the same."""
    w = _FillWedge(side % 6)
    ring = 4.6 if PARK_CENTRES[side % 6] == "bandstand" else 3.4
    return _fill_side_walk(w, w.point(HUB, 0.0), ring, s)


def _fill_park(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A town park: a lawn crossed by gravel walks from its gate and from the wedges beside it to
    a round place in its middle with a statue, an urn among flowers or a bandstand (PARK_CENTRES);
    old trees in clumps, shrubs, flower beds or a pond with a swan, benches and lamps along the
    walks, yews by the gate and inside the wall, and townsfolk strolling."""
    _fill_ground_lawn(cv, w)
    centre = PARK_CENTRES[w.side]
    hub = w.point(HUB, 0.0)
    width = 2.5
    ring = 4.6 if centre == "bandstand" else 3.4
    plaza = ring + width / 2
    gate_walk = _fill_curve(
        w.point(w.reach + 0.4, 0.0),
        w.point(HUB + ring, 0.0),
        rng.uniform(1.5, 2.5) * rng.choice((-1, 1)),
    )
    walks = [gate_walk, _fill_park_walk(w.side, -1), _fill_park_walk(w.side, 1)]
    shared = sorted([(w.side, -1), (w.side, 1), ((w.side - 1) % 6, 1), ((w.side + 1) % 6, -1)])
    sl2, X2, Y2 = cv.around(hub[0], hub[1], plaza + 1)
    d = np.hypot(X2 - hub[0], Y2 - hub[1])
    tex = _fill_gravel_colour(X2, Y2, GRAVEL, WALK_SEED)
    tex = tex * (1 - 0.25 * np.clip(1 - np.abs(d - plaza + 0.12) / 0.16, 0, 1))[..., None]
    cv.lay(np.clip((plaza - d) / 0.22 + 0.5, 0, 1), tex, sl2)
    _fill_lay_path(cv, w, gate_walk, width, GRAVEL)
    for side, s in shared:
        _fill_lay_path(cv, w, _fill_park_walk(side, s), width, GRAVEL)

    def path_d(X: float, Y: float) -> float:
        best = math.hypot(X - hub[0], Y - hub[1]) - plaza
        for pts in walks:
            best = min(best, _fill_near(X, Y, pts) - width / 2)
        return best

    taken: list[Circle] = [(hub[0], hub[1], plaza + 1.5)]
    if centre == "bandstand":
        cv.add(_fill_bandstand(cv, hub[0], hub[1], rng.choice(((70, 120, 104), (150, 70, 56)))))
        for a in np.linspace(0, math.tau, 5, endpoint=False) + rng.uniform(0, 1):
            bx, by = hub[0] + (plaza - 0.8) * math.cos(a), hub[1] + (plaza - 0.8) * math.sin(a)
            if path_d(bx, by) < 0.5 and w.inside(bx, by, 0.5):
                cv.add(_fill_bench(bx, by, math.degrees(a) + 180))
    else:
        rr = plaza - width - 0.2
        _fill_flower_bed(cv, hub[0], hub[1], rr, rr, rng, edge=None)
        sl3, X3, Y3 = cv.around(hub[0], hub[1], rr + 0.8)
        dd = np.hypot(X3 - hub[0], Y3 - hub[1])
        cv.lay(np.clip(1 - np.abs(dd - rr) / 0.25, 0, 1), KERB, sl3)
        if centre == "statue":
            cv.add(_fill_statue(cv, hub[0], hub[1]))
        else:
            cv.add(_fill_urn(hub[0], hub[1], rng, rng.choice(((230, 60, 70), (240, 200, 60)))))
        for i in range(3):
            a = math.tau * (i + 0.5) / 3 + rng.uniform(0, 0.5)
            bx, by = hub[0] + (plaza - 0.7) * math.cos(a), hub[1] + (plaza - 0.7) * math.sin(a)
            if path_d(bx, by) < 0.5:
                cv.add(_fill_bench(bx, by, math.degrees(a) + 180))
    for i in range(2):
        a = math.tau * i / 2 + 0.8 + math.radians(w.theta)
        cv.add(
            _fill_lamp(hub[0] + (plaza + 0.6) * math.cos(a), hub[1] + (plaza + 0.6) * math.sin(a))
        )
    pond = rng.choice((-1, 1)) if centre == "urn" else 0
    for s in (-1, 1):
        if s == pond:
            q = w.point(31.0, s * 9.0)
            if path_d(*q) > 5.5:
                _fill_pond(cv, q[0], q[1], 4.6, 3.4, rng)
                taken.append((q[0], q[1], 6.0))
                continue
        q = w.point(rng.uniform(31, 34), s * rng.uniform(6, 9))
        if w.inside(*q, 3) and path_d(*q) > 3 and rng.random() < 0.6:
            rx = rng.uniform(1.8, 2.6)
            _fill_flower_bed(cv, q[0], q[1], rx, rx * rng.uniform(0.6, 1.0), rng)
            taken.append((q[0], q[1], rx + 1.5))
    for s in (-1, 1):
        g = w.point(w.wall - 2.4, s * 3.2)
        if rng.random() < 0.8:
            cv.add(_fill_yew(cv, rng, g[0], g[1]))
            taken.append((g[0], g[1], 1.5))
    clumps = w.scatter(rng, 9, 4.0, 8.5, list(taken), lambda X, Y: path_d(X, Y) > 4.0)
    for cx, cy in clumps:
        for j in range(rng.choice((1, 2, 2, 3))):
            a = rng.uniform(0, math.tau)
            q = (cx + math.cos(a) * 5.5 * (j > 0), cy + math.sin(a) * 5.5 * (j > 0))
            if not w.inside(*q, 3.0) or path_d(*q) < 3.2 or w.hides(*q):
                continue
            if any(math.hypot(q[0] - a_, q[1] - b_) < r_ + 3 for a_, b_, r_ in taken):
                continue
            kind = rng.choice(("leafy", "leafy", "lime", "leafy", "birch", "copper"))
            if kind == "leafy" and rng.random() < 0.15:
                _fill_shadow(cv, q[0], q[1], 2.5, 2.2, 0.28, 3.5, 0.8)
                cv.add(_FillThing(q[0], q[1], _fill_poplar(rng, rng.uniform(0.8, 1.0))))
            else:
                cv.add(_fill_tree_at(cv, w, rng, q[0], q[1], kind, rng.uniform(0.65, 1.0)))
            taken.append((q[0], q[1], 4.5))
    for X0, Y0 in w.scatter(
        rng, 7, 1.4, 2.4, taken, lambda X, Y: path_d(X, Y) > 1.5 and w.sdf(X, Y) < 6
    ):
        flowers = rng.choice((None, None, (236, 140, 180), (240, 240, 240)))
        cv.add(
            _fill_bush(
                cv,
                rng,
                X0,
                Y0,
                rng.uniform(0.8, 1.4),
                rng.choice(("box", "dark", "leafy")),
                flowers,
            )
        )
    for pts in walks:
        length = _fill_length(pts)
        s = rng.uniform(2, 5)
        while s < length - 3:
            (X0, Y0), (ux, uy) = _fill_point_along(pts, s)
            side = rng.choice((-1, 1))
            q = (X0 - uy * side * (width / 2 + 1.6), Y0 + ux * side * (width / 2 + 1.6))
            if w.inside(*q, 1.2) and all(
                math.hypot(q[0] - a_, q[1] - b_) > r_ + 0.8 for a_, b_, r_ in taken
            ):
                flowers = rng.choice((None, (236, 140, 180), (240, 240, 240), (230, 70, 80), None))
                cv.add(
                    _fill_bush(
                        cv,
                        rng,
                        q[0],
                        q[1],
                        rng.uniform(0.7, 1.1),
                        rng.choice(("box", "leafy", "birch")),
                        flowers,
                    )
                )
                taken.append((q[0], q[1], 1.2))
            s += rng.uniform(5, 9)
        (X0, Y0), (ux, uy) = _fill_point_along(pts, length * 0.45)
        side = 1 if w.side % 2 else -1
        bx, by = X0 - uy * side * (width / 2 + 0.6), Y0 + ux * side * (width / 2 + 0.6)
        if w.inside(bx, by, 1.0):
            _fill_patch(cv, bx, by, 1.3, 0.8, GRAVEL)
            cv.add(_fill_bench(bx, by, math.degrees(math.atan2(-ux * side, uy * side))))
        (X0, Y0), (ux, uy) = _fill_point_along(pts, length * 0.75)
        lx, ly = X0 + uy * side * (width / 2 + 0.45), Y0 - ux * side * (width / 2 + 0.45)
        if w.inside(lx, ly, 0.5):
            cv.add(_fill_lamp(lx, ly))
    for _ in range(rng.randint(3, 5)):
        pts = rng.choice(walks)
        (X0, Y0), _ = _fill_point_along(pts, _fill_length(pts) * rng.uniform(0.1, 0.85))
        cv.add(_fill_person(X0 + rng.uniform(-0.7, 0.7), Y0 + rng.uniform(-0.7, 0.7), rng))
    a, b, gaps = _fill_wall(cv, w, rng, WALLS["park"], 4.2)
    for q in _fill_along_wall(w, a, b, gaps, 1.9, (4.5, 8.5), rng):
        if w.hides(*q, 0.4) or any(math.hypot(q[0] - a_, q[1] - b_) < r_ for a_, b_, r_ in taken):
            continue
        if rng.random() < 0.45:
            cv.add(_fill_yew(cv, rng, q[0], q[1], rng.uniform(3.2, 4.4)))
        else:
            flowers = rng.choice((None, None, (236, 140, 180), (240, 240, 240)))
            cv.add(
                _fill_bush(
                    cv,
                    rng,
                    q[0],
                    q[1],
                    rng.uniform(0.8, 1.3),
                    rng.choice(("box", "leafy", "dark")),
                    flowers,
                )
            )


def _fill_hex_in(X, Y):
    """How far inside the cell's ground each point lies, in metres: from the nearest of the road
    edges along its six sides, and the way along that edge."""
    reach = APOTHEM - ROAD_EDGE * CELL
    best = along = None
    for j in range(6):
        nx, ny = _fill_unit(60 * j)
        d = reach - (X * nx + Y * ny)
        a = -X * ny + Y * nx
        if best is None:
            best, along = d, a
        else:
            along = np.where(d < best, a, along)
            best = np.minimum(best, d)
    return best, along


def _fill_kerb_colour(X, Y, along, seed: int = 5):
    """Granite kerb stones KERB_STONE metres long laid end to end, `along` metres along their
    line, each its own shade, with dark joints between them."""
    run = along / KERB_STONE
    stone = np.floor(run)
    col = (
        np.asarray(KERB, np.float32) * (0.9 + 0.14 * _fill_hash(stone, stone * 3, seed))[..., None]
    )
    col = col * (0.96 + 0.06 * _fill_hash(X * 30, Y * 30, seed + 1))[..., None]
    col[(run - stone) < 0.05] *= 0.6
    return col


def _fill_paving(cv: _FillCanvas, w: _FillWedge, centre, ring: float, colour: RGB, **lay) -> None:
    """Setts over the wedge's ground, in rows across the view as in every paved wedge, bowed
    into fans `fan` deep or in rings round `centre` out to `ring`, with bands of pale granite
    along `bands` (lines) and round the plaza `plaza` metres out, and along the road a border of
    slabs and a kerb where it meets the road."""
    fan, size = lay.get("fan", 0.0), lay.get("size", 0.9)
    bands, plaza = lay.get("bands", ()), lay.get("plaza", 0.0)
    sl, X, Y = cv.ground(w)
    sd, along = _fill_hex_in(X, Y)
    tex = _fill_setts_colour(X, Y, colour, size, 0.0, SETTS_SEED, fan=fan, centre=centre, ring=ring)
    pale = _fill_setts_colour(X, Y, (196, 190, 176), 0.55, 90.0, 23)
    dark = _fill_setts_colour(X, Y, (118, 112, 104), 0.5, 0.0, 29)
    band = np.zeros(X.shape, bool)
    for a, b in bands:
        d, _ = _fill_seg_dist(X, Y, [a, b])
        band |= d < 0.75
    if plaza:
        rr = np.hypot(X - centre[0], Y - centre[1])
        band |= np.abs(rr - plaza) < 0.6
        tex = np.where((np.abs(rr - plaza - 1.3) < 0.35)[..., None], dark, tex)
    tex = np.where(band[..., None], pale, tex)
    slab = _fill_setts_colour(X, Y, shade(colour, 1.08), 1.1, 0.0, 17)
    tex = np.where(((sd < 2.3) & (sd > KERB_WIDE))[..., None], slab, tex)
    tex = np.where(((sd < 2.8) & (sd >= 2.3))[..., None], dark, tex)
    tex = np.where((sd <= KERB_WIDE)[..., None], _fill_kerb_colour(X, Y, along), tex)
    tex = tex * np.where(np.abs(sd - KERB_WIDE) < 0.07, 0.6, 1.0)[..., None]
    cv.lay(_fill_soft(w.ground_sd(X, Y), 0.08), tex, sl, base=True)


def _fill_grate(cv: _FillCanvas, p: Painter, X: float, Y: float, along: float) -> None:
    """The iron grate round a tree planted in the setts."""
    mask, sl, _, _ = cv.poly(_fill_rect(X, Y, along, 1.8, 1.8), 0.05)
    cv.lay(mask, (52, 54, 52), sl)
    for k in range(1, 6):
        pts = _fill_disc(X, Y, 0.16 * k, 20)
        for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
            _bar(p, cv.at(*a), cv.at(*b), 0.04 * M, (92, 94, 90))
    sl, Xs, Ys = cv.around(X, Y, 0.6)
    cv.lay(np.clip(1 - np.hypot(Xs - X, Ys - Y) / 0.5, 0, 1), (70, 56, 40), sl)


# How wide the basin of a square's fountain is round, and how far its plaza reaches past it, in
# metres.
FOUNTAIN = 3.4
PLAZA = 4.2


def _fill_square_spoke(side: int, s: int):
    """The band of pale granite from the plaza of a square's wedge `side` out to its side `s`:
    laid by both wedges of that side, so where their ground overlaps both show the same."""
    w = _FillWedge(side)
    hub = w.point(HUB - 0.5, 0.0)
    meet, _ = _fill_meet(w, s)
    d = math.dist(meet, hub)
    plaza = FOUNTAIN + PLAZA
    return (
        (hub[0] + (meet[0] - hub[0]) / d * plaza, hub[1] + (meet[1] - hub[1]) / d * plaza),
        meet,
    )


# How far in from the road the rows of lime trees of a square stand, in metres: one along its
# wall and one before its fountain's plaza, both parallel to the outer edge; a square whose wall
# faces the viewer keeps only the first, so its trees hide less of it.
SQUARE_ROWS = (3.6, 10.6)


def _fill_square(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A city square of setts round a fountain: kerbed, edged with slabs, bands of pale granite
    from the fountain's plaza out to its gate and towards the squares beside it, rows of lime trees
    in iron grates along its wall, benches round the basin, lamps, a kiosk, an advertising column,
    tubs of flowers and townsfolk."""
    hub = w.point(HUB - 0.5, 0.0)
    r = FOUNTAIN
    plaza = r + PLAZA

    def toward(q):
        d = math.dist(q, hub)
        return (hub[0] + (q[0] - hub[0]) / d * plaza, hub[1] + (q[1] - hub[1]) / d * plaza)

    gate = w.point(w.wall + 0.3, 0.0)
    spokes = [(toward(gate), gate), _fill_square_spoke(w.side, -1), _fill_square_spoke(w.side, 1)]
    bands = [spokes[0], *(_fill_square_spoke((w.side + s) % 6, -s) for s in (-1, 1)), *spokes[1:]]
    _fill_paving(cv, w, hub, plaza + 1.0, SETTS, fan=0.9, size=0.9, bands=bands, plaza=plaza)
    cv.add(_fill_fountain(cv, hub[0], hub[1], r))
    p = cv.painter()

    def clear(X: float, Y: float, need: float) -> bool:
        return all(_fill_near(X, Y, [a, b]) >= need for a, b in spokes)

    taken: list[Circle] = [(hub[0], hub[1], plaza + 1.0)]
    for rho in SQUARE_ROWS[: 1 if w.ny > 0.3 else None]:
        half = w.half(w.edge - rho, SIDE_GAP + 3.0)
        for lam in np.arange(4.0, half + 0.01, 8.0):
            for X, Y in (w.point(w.edge - rho, lam), w.point(w.edge - rho, -lam)):
                if math.hypot(X - hub[0], Y - hub[1]) < plaza + 2.5 or not clear(X, Y, 2.6):
                    continue
                tree = _fill_tree_at(cv, w, rng, X, Y, "lime", rng.uniform(0.52, 0.6))
                if tree is None:
                    continue
                _fill_grate(cv, p, X, Y, w.theta)
                cv.add(tree)
                taken.append((X, Y, 3.5))
    cv.lay_painter(p)
    for i in range(3):
        a = math.tau * (i + 0.5) / 3 + math.radians(w.theta) + rng.uniform(-0.1, 0.1)
        bx, by = hub[0] + (r + 2.2) * math.cos(a), hub[1] + (r + 2.2) * math.sin(a)
        cv.add(_fill_bench(bx, by, math.degrees(a) + 180, DARK_BENCH))
    for i in range(3):
        a = math.tau * i / 3 + math.radians(w.theta) + math.pi / 3
        lx, ly = hub[0] + (plaza - 0.2) * math.cos(a), hub[1] + (plaza - 0.2) * math.sin(a)
        if w.inside(lx, ly, 1):
            cv.add(_fill_lamp(lx, ly))
            taken.append((lx, ly, 1))
    a, b = spokes[0]
    length = math.dist(a, b)
    q = (a[0] + (b[0] - a[0]) * 0.55, a[1] + (b[1] - a[1]) * 0.55)
    nx_, ny_ = -(b[1] - a[1]) / length * 1.4, (b[0] - a[0]) / length * 1.4
    for s in (-1, 1):
        cv.add(_fill_lamp(q[0] + nx_ * s, q[1] + ny_ * s))
        taken.append((q[0] + nx_ * s, q[1] + ny_ * s, 1))
    found = w.scatter(rng, 1, 4, 4, taken, lambda X, Y: clear(X, Y, 2.5))
    if found:
        cv.add(_fill_column_ads(cv, *found[0]))
    found = w.scatter(rng, 1, 4, 4, taken, lambda X, Y: clear(X, Y, 2.5) and not w.hides(X, Y, 0.3))
    if found:
        cv.add(_fill_kiosk(cv, *found[0], rng))
    for q in w.scatter(rng, 3, 2.5, 3, taken):
        cv.add(_fill_tub(*q, rng))
    for q in w.scatter(rng, 14, 1.5, 1.2, taken):
        cv.add(_fill_person(*q, rng))
    for a, b in spokes:
        for _ in range(rng.randint(1, 2)):
            f = rng.uniform(0.15, 0.85)
            q = (
                a[0] + (b[0] - a[0]) * f + rng.uniform(-0.5, 0.5),
                a[1] + (b[1] - a[1]) * f + rng.uniform(-0.5, 0.5),
            )
            if w.inside(*q, 0.8):
                cv.add(_fill_person(*q, rng))
    _fill_wall(cv, w, rng, WALLS["square"], 3.4)


def _fill_market(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """A market square: setts round an open place with a town pump and a market cross or a
    statue, big stalls under striped awnings along a lane from it to the gate, round it and in
    every corner left, set a little askew and spaced unevenly, baskets, crates and barrels by
    them, a horse cart by the wall, gas lamps, and a crowd thickest in the lane."""
    hub = w.point(HUB - 4.5, 0.0)
    R0 = 4.6
    sk = MARKET_SCALE
    _fill_paving(cv, w, hub, R0 + 1.0, MARKET_SETTS, size=0.9, plaza=R0 + 0.6)
    cv.add(_fill_pump(cv, hub[0], hub[1], rng.uniform(0, 360)))
    taken: list[Circle] = [(hub[0], hub[1], 2.5)]
    a = math.radians(w.theta + 180 + rng.uniform(-40, 40))
    cx, cy = hub[0] + math.cos(a) * (R0 - 2.6), hub[1] + math.sin(a) * (R0 - 2.6)
    cv.add(_fill_market_cross(cv, cx, cy) if w.side % 2 else _fill_statue(cv, cx, cy, 2.4))
    taken.append((cx, cy, 2.6))
    for i in range(3):
        a = math.tau * i / 3 + 0.7 + math.radians(w.theta)
        q = (hub[0] + (R0 + 0.4) * math.cos(a), hub[1] + (R0 + 0.4) * math.sin(a))
        if w.inside(*q, 1):
            cv.add(_fill_lamp(*q))
            taken.append((q[0], q[1], 0.8))
    half = 2.3

    def lane_to(end):
        dx, dy = end[0] - hub[0], end[1] - hub[1]
        dd = math.hypot(dx, dy) or 1
        start = (hub[0] + dx / dd * (R0 + 0.5), hub[1] + dy / dd * (R0 + 0.5))
        return _fill_curve(start, end, rng.uniform(-2.5, 2.5))

    lanes = [lane_to(w.point(w.wall - 0.3, 0.0))]

    def lane_d(X: float, Y: float) -> float:
        best = math.hypot(X - hub[0], Y - hub[1]) - R0
        for pts in lanes:
            best = min(best, _fill_near(X, Y, pts) - half)
        return best

    stalls = []
    occupied = list(taken)

    def place(X: float, Y: float, facing: float) -> None:
        r = 2.4 * sk
        if not w.inside(X, Y, 1.5 * sk) or lane_d(X, Y) < 0.9 * sk:
            return
        if any(math.hypot(X - a, Y - b) < rr + r * 0.85 for a, b, rr in occupied):
            return
        occupied.append((X, Y, r))
        stalls.append((X, Y, facing))

    for pts in lanes:
        length = _fill_length(pts)
        for side in (-1, 1):
            s = rng.uniform(1.0, 3.0)
            while s < length - 2:
                (px, py), (ux, uy) = _fill_point_along(pts, s)
                nx_, ny_ = -uy * side, ux * side
                off = half + 1.55 * sk + rng.uniform(-0.3, 0.5)
                face = math.degrees(math.atan2(-ny_, -nx_)) + rng.uniform(-9, 9)
                if rng.random() > 0.1:
                    place(px + nx_ * off, py + ny_ * off, face)
                s += 3.3 * sk + rng.uniform(0.4, 2.2)
    n_ring = int(math.tau * (R0 + 2.2 * sk) / (4.6 * sk))
    off = rng.uniform(0, math.tau)
    for i in range(n_ring):
        a = off + math.tau * i / n_ring
        X0, Y0 = hub[0] + (R0 + 2.1 * sk) * math.cos(a), hub[1] + (R0 + 2.1 * sk) * math.sin(a)
        place(X0, Y0, math.degrees(a) + 180 + rng.uniform(-8, 8))
    for _ in range(5):
        for X0, Y0 in w.scatter(
            rng, 8, 1.5 * sk, 5.4 * sk, list(occupied), lambda X, Y: lane_d(X, Y) > 1.0 * sk
        ):
            near = min(lanes, key=lambda pts: _fill_near(X0, Y0, pts))
            _, along_ = _fill_seg_dist(np.array(X0), np.array(Y0), near)
            (px, py), _ = _fill_point_along(near, float(along_))
            place(X0, Y0, math.degrees(math.atan2(py - Y0, px - X0)) + rng.uniform(-15, 15))
    carts = 0
    for s in (-1, 1):
        if carts or rng.random() < 0.3:
            continue
        q = w.point(w.wall - 3.4, s * rng.uniform(9, 13))
        if lane_d(*q) > 2.5 and not any(
            math.hypot(q[0] - a, q[1] - b) < rr + 3.5 for a, b, rr in occupied
        ):
            cv.add(
                _fill_horse_cart(
                    cv,
                    q[0],
                    q[1],
                    math.degrees(math.atan2(w.ty, w.tx)) + (180 if s > 0 else 0),
                    rng,
                )
            )
            occupied.append((q[0], q[1], 4.0))
            carts += 1
    for i, (X0, Y0, face) in enumerate(stalls):
        theme = THEMES[(i * 7 + w.side * 3 + rng.randrange(3)) % len(THEMES)]
        cv.add(_fill_market_stall(X0, Y0, face, rng, theme))
        fx, fy = _fill_unit(face)
        _fill_shadow(cv, X0 + fx * 0.3, Y0 + fy * 0.3, 2.4 * sk, 1.7 * sk, 0.32, 1.4 * sk, 0.5)
        _fill_patch(
            cv,
            X0 - fx * 1.6 * sk,
            Y0 - fy * 1.6 * sk,
            1.8 * sk,
            1.0 * sk,
            (120, 104, 76),
            False,
            0.35,
        )
        ux_, uy_ = -fy, fx
        for _ in range(rng.choice((1, 2, 2, 3))):
            side = rng.choice((-1, 1))
            spread = rng.uniform(2.3, 2.9) * sk
            q = (
                X0 + ux_ * side * spread + fx * rng.uniform(-0.4, 1.0),
                Y0 + uy_ * side * spread + fy * rng.uniform(-0.4, 1.0),
            )
            if not w.inside(*q, 0.8):
                continue
            r = rng.random()
            if r < 0.45:
                goods = GOODS[rng.choice(("apples", "cabbage", "potatoes", "pears", "carrots"))]
                more = GOODS[rng.choice(("plums", "eggs", "pears"))]
                crate = rng.random() < 0.5
                second = rng.random() < 0.5
                seed = rng.randrange(1 << 16)

                def draw(
                    p,
                    at_,
                    q=q,
                    goods=goods,
                    more=more,
                    crate=crate,
                    second=second,
                    seed=seed,
                    u=(ux_, uy_),
                ):
                    rr = random.Random(seed)
                    _fill_basket(p, at_, q[0], q[1], 0.0, 0.34 * sk, goods, rr, crate)
                    if second:
                        _fill_basket(
                            p,
                            at_,
                            q[0] + u[0] * 0.5,
                            q[1] + u[1] * 0.5 + 0.4,
                            0.0,
                            0.3 * sk,
                            more,
                            rr,
                            not crate,
                        )

                cv.add(_fill_painted(q[0], q[1], draw, 1.6, 1.6, 1.2))
            elif r < 0.7:
                cv.add(_fill_crates(q[0], q[1], rng))
            elif r < 0.85:
                cv.add(_fill_sacks(q[0], q[1], rng))
            else:
                cv.add(_fill_barrel(q[0], q[1]))
        for _ in range(rng.choice((0, 1, 1, 2))):
            q = (
                X0 + fx * rng.uniform(1.7, 2.6) * sk - fy * rng.uniform(-1.4, 1.4),
                Y0 + fy * rng.uniform(1.7, 2.6) * sk + fx * rng.uniform(-1.4, 1.4),
            )
            if w.inside(*q, 0.5):
                cv.add(_fill_person(*q, rng))
    for pts in lanes:
        length = _fill_length(pts)
        (X0, Y0), (ux, uy) = _fill_point_along(pts, length * 0.6)
        q = (X0 - uy * (half - 0.3), Y0 + ux * (half - 0.3))
        if w.inside(*q, 0.8):
            cv.add(_fill_lamp(*q))
        for _ in range(int(length / 2.2)):
            (X0, Y0), (ux, uy) = _fill_point_along(pts, rng.uniform(0, length))
            o = rng.uniform(-half * 0.85, half * 0.85)
            if w.inside(X0 - uy * o, Y0 + ux * o, 0.6):
                cv.add(_fill_person(X0 - uy * o, Y0 + ux * o, rng))
    for _ in range(12):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(2.5, R0 - 0.3)
        q = (hub[0] + math.cos(a) * rr, hub[1] + math.sin(a) * rr)
        if not any(math.hypot(q[0] - x, q[1] - y) < r * 0.8 for x, y, r in taken):
            cv.add(_fill_person(*q, rng))
    _fill_wall(cv, w, rng, WALLS["market" if w.side % 2 == 0 else "market_stone"], 2 * half)


# The setts of the paved ground under the buildings of a town's dense centre, laid in rows across
# the view, and how long a sett is along its row and how wide the rows are, in metres: drawn
# bigger than true, so that on the screen they are stones half as wide again as they are deep
# that read from the middle zoom.
STREET_SETTS: RGB = (154, 148, 138)
STREET_SETT = (1.0, 1.4)
# How wide the kerb is along the edge of paved ground, in metres, and how long its stones are.
KERB_WIDE = 0.4
KERB_STONE = 1.2


def _fill_lawn_ground(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """The mown lawn of the fillers over the wedge, out to the road and short of its sides, with
    nothing on it: the ground a building of a village or a town's edge stands on."""
    _fill_ground_lawn(cv, w)


def _fill_rough_ground(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """The rough ground of a poor yard over the wedge, out to the road and short of its sides,
    with nothing on it: the ground a building of a cell too sparse for a town stands on."""
    _fill_ground_rough(cv, w)


def _fill_setts_ground(cv: _FillCanvas, w: _FillWedge, rng: random.Random) -> None:
    """The wedge paved with setts in rows across the view, the same in every wedge, so they run
    on from one to the next, out to the road's edge, where a kerb of long stones edges them: the
    ground a building of a town's dense centre stands on."""
    sl, X, Y = cv.ground(w)
    sd, along = _fill_hex_in(X, Y)
    long, deep = STREET_SETT
    tex = _fill_setts_colour(X, Y, STREET_SETTS, long, 0.0, SETTS_SEED, deep=deep)
    tex = np.where((sd <= KERB_WIDE)[..., None], _fill_kerb_colour(X, Y, along), tex)
    tex = tex * np.where(np.abs(sd - KERB_WIDE) < 0.07, 0.6, 1.0)[..., None]
    cv.lay(_fill_soft(w.ground_sd(X, Y), 0.08), tex, sl, base=True)


# The kinds of filler and how each lays out its wedge: six with things standing on them, and three
# of bare ground for the sixths buildings stand on.
LAYOUTS: dict[str, Callable[[_FillCanvas, _FillWedge, random.Random], None]] = {
    "garden": _fill_garden,
    "park": _fill_park,
    "square": _fill_square,
    "market": _fill_market,
    "vegetables": _fill_vegetables,
    "yard": _fill_yard,
    "lawn": _fill_lawn_ground,
    "setts": _fill_setts_ground,
    "rough": _fill_rough_ground,
}


# The kinds whose wedges have things standing on them, drawn apart from their ground, and the
# surface each kind's ground is: the wedges of one surface join with no seam, and where a paved
# surface meets any other a kerb runs along their common side (filler_kerbs).
STANDING = ("garden", "vegetables", "park", "square", "market", "yard")
SURFACES = {
    "garden": "lawn",
    "vegetables": "lawn",
    "park": "lawn",
    "lawn": "lawn",
    "square": "square",
    "market": "market",
    "setts": "setts",
    "yard": "rough",
    "rough": "rough",
}
PAVED = ("square", "market", "setts")
# How wide the kerb along a side between two surfaces is, in metres: it hides where they overlap.
SEAM_KERB = 2 * OVERLAP + 0.1


@lru_cache(maxsize=4)
def _fill_drawn(kind: str, side: int, fine: float) -> tuple[Sprite, Sprite]:
    """The ground of the wedge of a filler of `kind` between a cell's centre and its edge
    `side`, and what stands on it, drawn at the fineness `fine`."""
    w = _FillWedge(side)
    cv = _FillCanvas(w.corners(), w.anchor, w)
    LAYOUTS[kind](cv, w, random.Random(KIND_SEEDS[kind] * 1009 + side * 7919))
    return cv.ground_sprite(), cv.things_sprite()


def _fill_module(kind: str, side: int) -> Sprite:
    """What stands on the wedge of a filler of `kind` at `side`: walls, trees, stalls, people;
    drawn in depth with the buildings, its anchor at FILLER_ANCHORS[side]."""
    return _fill_drawn(kind, side, fineness())[1]


def _fill_module_ground(kind: str, side: int) -> Sprite:
    """The ground of the wedge of a filler of `kind` at `side` and everything laid flat on it,
    drawn under everything that stands, its anchor at FILLER_ANCHORS[side]."""
    return _fill_drawn(kind, side, fineness())[0]


def _fill_kerb(line: int) -> Sprite:
    """The kerb along the side between the wedges `line` and `line + 1` of a cell, from its
    centre out to the road, where their surfaces differ: granite stones laid end to end, lit
    along their upper left edge, anchored on the cell's centre."""
    a = math.radians(60 * line + 30)
    ux, uy = math.cos(a), math.sin(a)
    length = (APOTHEM - ROAD_EDGE * CELL) / math.cos(math.pi / 6)
    end = (ux * length, uy * length)
    half = SEAM_KERB / 2
    corners = [(0.0, 0.0), end, (-uy * half, ux * half), (uy * half, -ux * half)]
    cv = _FillCanvas(corners, (0, 0), None, headroom=1.0, pad=1.0)
    sl, X, Y = cv.region(
        min(0.0, end[0]) - 1, max(0.0, end[0]) + 1, min(0.0, end[1]) - 1, max(0.0, end[1]) + 1
    )
    along = X * ux + Y * uy
    across = -X * uy + Y * ux
    inside = np.minimum(_fill_soft(half - np.abs(across), 0.06), _fill_soft(along + half, 0.06))
    inside = inside * _fill_soft(length - along, 0.06)
    col = _fill_kerb_colour(X, Y, along)
    lit = -uy * -0.6 + ux * -0.8
    rim = np.clip(1 - (half - np.abs(across)) / 0.08, 0, 1)
    side = np.sign(across) * lit
    col = col * (1 + rim * np.where(side > 0, 0.12, -0.3))[..., None]
    cv.lay(inside, col, sl, base=True)
    return cv.ground_sprite()


def filler_kerbs(kinds: Sequence[str | None]) -> list[str]:
    """The kerbs a cell needs between the ground of its six sixths, by side the kind of filler
    each holds, or None where the map's meadow shows: along each side between two different
    surfaces one of which is paved."""
    out = []
    for line in range(6):
        a = SURFACES.get(kinds[line]) if kinds[line] else None
        b = SURFACES.get(kinds[(line + 1) % 6]) if kinds[(line + 1) % 6] else None
        if a != b and (a in PAVED or b in PAVED):
            out.append(f"filler_kerb_{line}")
    return out


# Every filler sprite: what stands on each wedge of a kind, filler_{kind}_{side}, and its ground,
# filler_{kind}_{side}_ground; the bare ground under buildings, filler_lawn_{side},
# filler_setts_{side} and filler_rough_{side}; and the kerbs between surfaces, filler_kerb_{line}.
FILLERS: dict[str, Callable[[], Sprite]] = {
    **{
        f"filler_{kind}_{side}": partial(_fill_module, kind, side)
        for kind in STANDING
        for side in range(6)
    },
    **{
        f"filler_{kind}_{side}_ground": partial(_fill_module_ground, kind, side)
        for kind in STANDING
        for side in range(6)
    },
    **{
        f"filler_{kind}_{side}": partial(_fill_module_ground, kind, side)
        for kind in ("lawn", "setts", "rough")
        for side in range(6)
    },
    **{f"filler_kerb_{line}": partial(_fill_kerb, line) for line in range(6)},
}
