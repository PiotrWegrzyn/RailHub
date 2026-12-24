"""Takes the Python game's own drawings of its buildings apart into faces in metres, for `build_old.py` to make models of.

    uv run python godot/blender/old_art.py OUT_DIR NAME ...

NAME is a sprite of `art/registry.py`, such as `mega_bakery`. It gives `NAME.json`, the faces, and `NAME.png`, the old
picture, 24 pixels to an art pixel, to lay the new one beside.

Those drawings are models already: their walls, roofs and wheels stand in metres (`homes.Frame`), and only the last step
flattens them. Here the numbers that step gives remember the place in metres they came from (`N`), so what is drawn with
them is caught as it stood: a polygon by its corners, a bar as a bar, a round blot as a ball. The old picture is seen from
the very way the new camera looks, so of two things the one drawn later has to stand nearer along it. Where it does not,
as a pane laid on its wall or a shelf seen through a shop window, it is brought forward just as far as it needs
(`in_order`), so from the game's camera a model shows what the old picture did.

x runs along the lit wall, y back from it and z up, as in Blender. The light and the shade the drawings paint on are left
out (`undo_light`), as the new game has a sun of its own.

What is caught of one building alone is said in `old/MODULE.py`, by the module that draws it: `@catches(function)` over what
notes down (`note`) what that function draws, `in_plane("front", function)` for one that draws in one plane round a place, and `@mends(NAME, ...)` over what is given a building's faces once they are in
order and gives them back put right.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import math
import os
import pkgutil
import re
import sys
import traceback
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from functools import wraps
from itertools import pairwise
from pathlib import Path
from types import ModuleType
from typing import Self

import numpy as np
from PIL import Image, ImageDraw

from railroads.sim.constructions import BUILDING_RULES, CELL_SPACE, PORT_KINDS
from railroads.ui.pixel import art
from railroads.ui.pixel.art import (
    aircraft,
    arms_and_rails,
    built,
    grounds,
    homes,
    lit_scene,
    oil_parts,
    painter,
    parts,
    registry,
)
from railroads.ui.pixel.art.painter import Painter
from railroads.ui.pixel.art.parts import METRE
from railroads.ui.pixel.ground_palette import GROWN_FROM_LAND

type Vec = tuple[float, float, float]

M = METRE
TOWARDS = np.array([1.0, -1.0, 1.0]) / math.sqrt(3.0)
"""The way to the viewer: every point along it falls on the same spot of the picture."""
ROUND = math.sqrt(2.0)
FINENESS = 24 * parts.SCALE


class N(float):
    """A coordinate on the old picture that remembers which place in metres it came from: `p` is that place, or a sum of
    places each times a number, and `w` what those numbers come to."""

    __slots__ = ("p", "w")
    __array_ufunc__ = None

    def __new__(cls, value: float, p: Sequence[float], w: float = 1.0) -> Self:
        self = super().__new__(cls, value)
        self.p = tuple(float(c) for c in p)
        self.w = float(w)
        return self

    def _sum(self, other: float, sign: float, flip: bool = False) -> N:
        a, b = (-1.0 if flip else 1.0), sign
        value = a * float(self) + b * float(other)
        if isinstance(other, N):
            p = [a * c + b * d for c, d in zip(self.p, other.p, strict=True)]
            return N(value, p, a * self.w + b * other.w)
        return N(value, [a * c for c in self.p], a * self.w)

    def __add__(self, other: float) -> N:
        return self._sum(other, 1.0)

    __radd__ = __add__

    def __sub__(self, other: float) -> N:
        return self._sum(other, -1.0)

    def __rsub__(self, other: float) -> N:
        return self._sum(other, 1.0, flip=True)

    def __mul__(self, k: float) -> float:
        if isinstance(k, N):
            return float(self) * float(k)
        k = float(k)
        return N(float(self) * k, [c * k for c in self.p], self.w * k)

    __rmul__ = __mul__

    def __truediv__(self, k: float) -> float:
        return float(self) / float(k) if isinstance(k, N) else self * (1.0 / float(k))

    def __neg__(self) -> N:
        return self * -1.0

    def __pos__(self) -> N:
        return self


def shown(p: Sequence[float]) -> tuple[float, float]:
    """Where a place in metres falls on the old picture."""
    u, v, z = p
    return (u + v) * M, ((u - v) / 2 - z) * M


def on_ground(x: float, y: float) -> Vec:
    """The place on the ground under a point of the picture."""
    a, b = float(x) / M, 2 * float(y) / M
    return (a + b) / 2, (a - b) / 2, 0.0


PLANES = [""]
"""Which plane what is drawn stands in: that of the `front` walls or of the `side` ones, the `ground`, or across the view."""


def _whole(c: float) -> bool:
    return isinstance(c, N) and abs(c.w - 1.0) < 1e-6


def place(x: float, y: float, upright: bool = True) -> tuple[Vec, bool]:
    """The place in metres a point of the picture stands for, and whether that is known rather than guessed. What it was
    moved by since, in the picture's own units, moves it across the view and up, or over the ground if not `upright`."""
    known = [c.p for c in (x, y) if _whole(c)]
    if not known:
        return on_ground(x, y), False
    if len(known) == 2 and max(abs(a - b) for a, b in zip(*known, strict=True)) > 1e-3:
        # its two halves came from different places: whichever leaves less to move
        known.sort(key=lambda p: math.dist(shown(p), (float(x), float(y))))
    u, v, z = known[0]
    px, py = shown(known[0])
    dx, dy = (float(x) - px) / M, (float(y) - py) / M
    plane = PLANES[-1] if upright else "ground"
    if plane == "ground":
        return (u + dx / 2 + dy, v + dx / 2 - dy, z), True
    if plane == "front":
        return (u + dx, v, z + dx / 2 - dy), True
    if plane == "side":
        return (u, v + dx, z - dx / 2 - dy), True
    return (u + dx / 2, v + dx / 2, z - dy), True


def pinned(p: Sequence[float]) -> tuple[N, N]:
    x, y = shown(p)
    return N(x, p), N(y, p)


OPS: list[dict] = []
MUTED = [False]
FINE = [False]


@contextmanager
def muted() -> Iterator[None]:
    """What is drawn in here goes on the old picture alone."""
    MUTED.append(True)
    try:
        yield
    finally:
        MUTED.pop()


KEPT: dict[int, object] = {}


def _calls() -> tuple[int, ...]:
    """The calls of the drawings that led here, the first first: what one of them draws is one thing."""
    found = []
    frame = sys._getframe(2)
    while frame is not None:
        if "/pixel/art/" in frame.f_code.co_filename:
            KEPT[id(frame)] = frame
            found.append(id(frame))
        frame = frame.f_back
    return tuple(reversed(found))


SMOKE = re.compile(r"(^|_)(smoke|steam|puffs?|plumes?|haze)$")


def note(kind: str, **what: object) -> None:
    if MUTED[-1]:
        return
    calls = _calls()
    if not any(SMOKE.search(KEPT[c].f_code.co_name) for c in calls):
        if INSIDE:
            what["inside"] = [*INSIDE, *what.get("inside", ())]
        OPS.append({"op": kind, "calls": calls, **what})


INSIDE: list[np.ndarray] = []
"""The outlines, in metres, that what is drawn now shows only inside of, as through a door."""


def rgb(colour: Sequence[float]) -> list[int]:
    return [int(c) for c in colour[:3]]


SHADES = {(62, 84, 40), (92, 74, 54), (96, 80, 60)}
"""What the shade under a farm animal is painted in."""


class Recorder(Painter):
    """A Painter that also notes down where in metres everything it draws stands."""

    def layer(self) -> Painter:
        other = super().layer()
        other.__class__ = Recorder
        other.since = len(OPS)
        return other

    def polygon(self, points, fill, outline=None):
        points = list(points)
        if len(points) > 2 and (len(fill) < 4 or fill[3] > 200):
            spots = [place(*q) for q in points]
            note("poly", at=[p for p, _ in spots], known=all(k for _, k in spots), rgb=rgb(fill))
        with muted():
            super().polygon(points, fill, outline)

    def line(self, points, fill):
        points = list(points)
        for a, b in pairwise(points):
            pa, pb = place(*a)[0], place(*b)[0]
            note("bar", a=pa, b=pb, wide=0.09, rgb=rgb(fill))
        with muted():
            super().line(points, fill)

    def _blot(self, left, top, right, bottom, fill) -> None:
        if tuple(fill[:3]) in SHADES and sys._getframe(2).f_code.co_name in (
            "_cow",
            "_pig",
            "_hen",
        ):
            return
        (a, known), (b, _) = place(left, top), place(right, bottom)
        middle = [(c + d) / 2 for c, d in zip(a, b, strict=True)]
        half = abs(float(right) - float(left)) / (2 * ROUND * M)
        rise = abs(float(bottom) - float(top)) / (2 * M)
        note("ball", at=middle, r=half, rise=rise, known=known, rgb=rgb(fill))

    def rect(self, left, top, right, bottom, fill):
        corners = [(left, top), (right, top), (right, bottom), (left, bottom)]
        spots = [place(*q) for q in corners]
        note("poly", at=[p for p, _ in spots], known=all(k for _, k in spots), rgb=rgb(fill))
        with muted():
            super().rect(left, top, right, bottom, fill)

    def ellipse(self, left, top, right, bottom, fill):
        self._blot(left, top, right, bottom, fill)
        with muted():
            super().ellipse(left, top, right, bottom, fill)

    def blob(self, left, top, right, bottom, fill, alpha=255):
        if alpha > 200:
            self._blot(left, top, right, bottom, fill)
        with muted():
            super().blob(left, top, right, bottom, fill, alpha)

    def point(self, x, y, fill):
        note("ball", at=place(x, y)[0], r=0.25, rise=0.35, known=True, rgb=rgb(fill))
        with muted():
            super().point(x, y, fill)

    def prism(self, left, front, right, back, h, wall, roof):
        foot = [place(*q)[0] for q in (left, front, right, back)]
        note(
            "box",
            foot=foot,
            high=float(h) / M,
            rgb=rgb(wall),
            top=None if roof is None else rgb(roof),
        )
        with muted():
            return super().prism(left, front, right, back, h, wall, roof)

    def gable(self, top, rise, roof, wall):
        left, front, right, back = top
        ridge_back = ((left[0] + back[0]) / 2, (left[1] + back[1]) / 2 - rise)
        ridge_front = ((front[0] + right[0]) / 2, (front[1] + right[1]) / 2 - rise)
        for points, colour in (
            ([back, right, ridge_front, ridge_back], roof),
            ([left, front, ridge_front, ridge_back], roof),
            ([front, ridge_front, right], wall),
        ):
            note(
                "poly",
                at=[place(*q)[0] for q in points],
                known=True,
                rgb=rgb(colour),
                roof=colour is roof,
            )
        with muted():
            super().gable(top, rise, roof, wall)


# What the drawings are made of, caught as it stands rather than as it is painted ------------------


def frame_at(self: homes.Frame, u: float, v: float, z: float = 0) -> tuple[N, N]:
    u, v, z = float(u), float(v), float(z)
    if self.turn:
        a, b = u + v, u - v
        cos, sin = math.cos(self.turn), math.sin(self.turn)
        a, b = a * cos - b * sin, a * sin + b * cos
        u, v = (a + b) / 2, (a - b) / 2
    (ou, ov, oz), _ = place(self.x, self.y, upright=False)
    return pinned((ou + u, ov + v, oz + z))


def turned_about(x: float, y: float, dx: float, dy: float) -> tuple[N, N]:
    (u, v, z), _ = place(x, y)
    du, dv, _ = on_ground(dx, dy)
    return pinned((u + du, v + dv, z))


CAUGHT: dict[Callable, Callable] = {}


def catches(original: Callable) -> Callable:
    """Marks what notes down a thing `original` draws. The old picture still gets it, drawn by `original`."""

    def mark(noted: Callable) -> Callable:
        @wraps(original)
        def drawn(*args: object, **kwargs: object) -> object:
            if not MUTED[-1]:
                noted(*args, **kwargs)
            with muted():
                return original(*args, **kwargs)

        CAUGHT[original] = drawn
        return noted

    return mark


def in_plane(plane: str, *originals: Callable) -> None:
    """Says that what these functions draw round a place stands in one plane through it: that of the `front` walls or of the
    `side` ones, or the `ground`."""

    def standing(original: Callable) -> Callable:
        @wraps(original)
        def drawn(*args: object, **kwargs: object) -> object:
            PLANES.append(plane)
            try:
                return original(*args, **kwargs)
            finally:
                PLANES.pop()

        return drawn

    for original in originals:
        CAUGHT[original] = standing(original)


@catches(parts._legs)
def _legs(p, x, y, half, low, m, colour) -> None:
    for dx, dy in ((-0.78, -0.12), (0.62, -0.12), (-0.62, 0.12), (0.78, 0.12)):
        u, v, z = place(x + dx * half, y + dy * m, upright=False)[0]
        note("bar", a=(u, v, z), b=(u, v, z + low / M), wide=0.13 * m / M, rgb=rgb(colour))


@catches(parts._bar)
def _bar(p, a, b, wide, colour) -> None:
    note("bar", a=place(*a)[0], b=place(*b)[0], wide=float(wide) / M, rgb=rgb(colour))


@catches(parts._turned)
def _turned(p, x, y, profile, colour, cap=None) -> None:
    note(
        "lathe",
        at=place(x, y)[0],
        profile=[(float(h) / M, float(w) / (ROUND * M)) for h, w in profile],
        rgb=rgb(colour),
        cap=None if cap is None else rgb(cap),
    )


@catches(parts._heap)
def _heap(p, x, y, half, height, colour) -> None:
    r = half / (ROUND * M)
    note(
        "lathe",
        at=place(x, y)[0],
        profile=[(0.0, r), (height / M * 0.6, r * 0.5), (height / M, r * 0.06)],
        rgb=rgb(colour),
        cap=None,
    )


@catches(arms_and_rails._cylinder)
def _cylinder(p, f, a, b, r, colour, r1=None, cap=None, steps=16, gloss=0.0) -> None:
    note(
        "tube",
        a=place(*f.at(*a))[0],
        b=place(*f.at(*b))[0],
        r=float(r),
        r1=float(r if r1 is None else r1),
        rgb=rgb(colour),
        cap=None if cap is None else rgb(cap),
        sides=int(steps),
        gloss=float(gloss),
    )


@catches(arms_and_rails._block)
def _block(p, f, at, a, s, z, colour, top=None, edge=0.72) -> None:
    (a0, a1), (s0, s1), (z0, z1) = a, s, z
    corners = [
        place(*f.at(*at(x, y, h)))[0]
        for h in (z0, z1)
        for x, y in ((a0, s0), (a1, s0), (a1, s1), (a0, s1))
    ]
    note("block", at=corners, rgb=rgb(colour), top=None if top is None else rgb(top))


@catches(homes._tiles_on)
def _tiles_on(p, f, slope, colour, cover, rng) -> None:
    note(
        "tiles",
        at=[
            place(*f.spot(slope.spot(a, b)))[0]
            for a, b in ((0, 0), (slope.length, 0), *reversed(slope.top))
        ],
        cover=cover,
        rgb=rgb(colour),
    )


@catches(homes._caps)
def _caps(p, f, slope, colour) -> None:
    for (a0, b0), (a1, b1) in pairwise(slope.top):
        ends = [place(*f.spot(slope.spot(a, b)))[0] for a, b in ((a0, b0), (a1, b1))]
        note("caps", a=ends[0], b=ends[1], rgb=rgb(colour))


@catches(homes._brickwork)
def _brickwork(p, wall, z0, z1, brick, rng) -> None:
    lo, hi = wall.extent(z0)
    outline = [(lo, z0), (hi, z0)]
    if wall.apex is not None and z1 > wall.base:
        if z0 < wall.base:
            outline += [(wall.width, wall.base)]
        l1, h1 = wall.extent(z1)
        outline += [(h1, z1), (l1, z1)] if h1 - l1 > 0.05 else [(wall.width / 2, z1)]
        if z0 < wall.base:
            outline += [(0.0, wall.base)]
    else:
        outline += [(hi, z1), (lo, z1)]
    note(
        "poly",
        at=[place(*wall.face.at(s, z))[0] for s, z in outline],
        known=True,
        rgb=rgb(brick),
        finish="brick",
    )


@catches(homes._rod)
def _rod(p, face, start, end, wide, colour, o=0) -> None:
    """A strip along a wall, flat on it."""
    a, b = (np.array(place(*face.at(*spot, o))[0]) for spot in (start, end))
    way = np.array(end, dtype=float) - np.array(start, dtype=float)
    long = np.linalg.norm(way)
    if long < 1e-6:
        return
    right = np.array(place(*face.at(start[0] + 1.0, start[1], o))[0]) - a
    over = (-way[1] * right + way[0] * np.array([0.0, 0.0, 1.0])) / long * wide / 2
    out = np.array(place(*face.at(*start, o + 1.0))[0]) - a
    note(
        "strip",
        at=[tuple(q) for q in (a - over, b - over, b + over, a + over)],
        n=tuple(out),
        wide=float(wide),
        rgb=rgb(colour),
    )


def _nothing(*args: object, **kwargs: object) -> None:
    """Shade and stains are the new sun's and the new ground's business."""


SEEN_THROUGH = arms_and_rails._seen_through


@contextmanager
def _seen_through(p: Painter, window: list) -> Iterator[None]:
    """What is drawn in here stands behind an opening of the wall and shows only through it. The ground of the map has no
    openings, so what lies in a pit is brought up over it instead."""
    mouth = np.array([place(*q)[0] for q in window])
    if mouth[:, 2].max() > 0.3:
        note("hole", at=mouth.tolist(), rgb=[0, 0, 0])
    INSIDE.append(mouth)
    try:
        with SEEN_THROUGH(p, window):
            yield
    finally:
        INSIDE.pop()


def cut_to(layer: Recorder, outline: list) -> None:
    """Keeps of what was drawn on a layer only what lies inside an outline of the picture: for drawings that lay a layer over
    the rest through a mask of their own."""
    mouth = np.array([place(*q)[0] for q in outline])
    for op in OPS[layer.since :]:
        op["inside"] = [mouth, *op.get("inside", ())]


for unwanted in (
    homes._shadow,
    homes._verge_shadow,
    aircraft._air_cast,
    homes._foot,
):
    catches(unwanted)(_nothing)


@catches(grounds.lay_ground)
def _lay_ground(p, f, shape, surface, **how) -> None:
    note(
        "ground",
        at=[place(*f.at(*q))[0] for q in shape],
        surface=surface if isinstance(surface, str) else getattr(surface, "__name__", "earth"),
        kerb=bool(how.get("kerb")),
    )


@catches(grounds.lay)
def _lay(p, points, surface, **how) -> None:
    note(
        "ground",
        at=[place(*q, upright=False)[0] for q in points],
        surface=surface if isinstance(surface, str) else getattr(surface, "__name__", "earth"),
        kerb=bool(how.get("kerb")),
    )


@catches(oil_parts.worn_ground)
def _worn_ground(layers, room, seed=5) -> None:
    """Ground worn along ways across a yard, each a line and how far to either side of it."""
    for number, worn in enumerate(layers):
        finish = STUFFS.get(worn.paint.stuff.name, ("earth",))[0]
        for u0, v0, u1, v1, far in worn.along:
            way = math.atan2(-(v1 - v0), u1 - u0)
            rim = [(u1, -v1, way - math.pi / 2 + math.pi * k / 8) for k in range(9)]
            rim += [(u0, -v0, way + math.pi / 2 + math.pi * k / 8) for k in range(9)]
            at = [(x + far * math.cos(t), y + far * math.sin(t), 0.004 * number) for x, y, t in rim]
            note("ground", at=at, surface="", finish=finish, rgb=rgb(worn.paint.colour), kerb=False)


# The cell's hexagon --------------------------------------------------------------------------------

HEX_TURN = 15.0
"""How far round the cell's hexagon lies from where the old drawings have it, against the clock as seen from above: a cell of the
new game has a corner straight before every building's front."""


def turned(u: float, v: float, degrees: float = HEX_TURN) -> tuple[float, float]:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return u * c - v * s, u * s + v * c


def turned_on_picture(
    points: Sequence[Sequence[float]], degrees: float = HEX_TURN
) -> list[tuple[float, float]]:
    """Points of the picture turned on the ground about its middle."""
    return [shown((*turned(*on_ground(*q)[:2], degrees), 0.0)) for q in points]


def _along_hex(corners, middle=(0.0, 0.0)) -> list[tuple[float, float]]:
    spots = [turned(u - middle[0], v - middle[1]) for u, v in corners]
    return [(middle[0] + u, middle[1] + v) for u, v in spots]


def _turned_hexagons(module: ModuleType) -> None:
    """Has a module's own hexagons lie as the new game's do: those it gives as points of the picture, and the tests whether
    a spot is inside."""
    for name in ("_rw_hexagon", "_el_hexagon", "_shipyard_hexagon", "_air_yard"):
        made = getattr(module, name, None)
        if made is not None and made.__module__ == module.__name__:
            setattr(
                module,
                name,
                wraps(made)(lambda *a, made=made, **k: turned_on_picture(made(*a, **k))),
            )
    for name in ("_pw_inside", "_sg_inside"):
        inside = getattr(module, name, None)
        if inside is not None and inside.__module__ == module.__name__:
            setattr(
                module,
                name,
                wraps(inside)(
                    lambda u, v, *a, inside=inside, **k: inside(*turned(u, v, -HEX_TURN), *a, **k)
                ),
            )


def centred(parts: list[Part], reach: float = 31.0) -> tuple[float, float]:
    """How far to move a works that takes its whole cell for it to stand as far from every side of it as it can."""
    solid = np.concatenate([part.at for part in parts])
    solid = solid[solid[:, 2] > 0.35][:, :2]
    ways = np.array(
        [[math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))] for k in range(6)]
    )
    far = (solid @ ways.T).max(axis=0)
    spots = np.array(np.meshgrid(np.arange(-9, 9.1, 0.5), np.arange(-9, 9.1, 0.5))).reshape(2, -1).T
    worst = np.maximum((far[None] + spots @ ways.T).max(axis=1), reach)
    best = spots[np.argmin(worst + 0.02 * np.hypot(*spots.T))]
    return float(best[0]), float(best[1])


# The light the drawings paint on -------------------------------------------------------------------


def undo_light(modules: list) -> None:
    """Has every drawing give a face its own colour, whichever way that faces."""
    plain = {
        arms_and_rails._tone: lambda n: 1.0,
        aircraft._air_lit: lambda colour, n, gloss=0.0: rgb(colour) and tuple(colour),
    }
    for module in modules:
        for name, value in list(vars(module).items()):
            if name == "SHADED":
                setattr(module, name, 1.0)
            elif callable(value) and value in plain:
                setattr(module, name, plain[value])
        for name in ("_tone", "_shipyard_tone"):
            tone = getattr(module, name, None)
            if tone is not None and getattr(tone, "__module__", "") == module.__name__:
                count = tone.__code__.co_argcount
                if count == 2 and tone.__code__.co_varnames[0] == "colour":
                    setattr(module, name, lambda colour, normal: colour)
        for name in ("_car_lit", "_tank_lit", "_fg_tone", "_sf_lit"):
            if getattr(getattr(module, name, None), "__module__", "") == module.__name__:
                setattr(module, name, lambda colour, *rest, **more: tuple(colour[:3]))


OWN = Path(__file__).resolve().parent / "old"
"""What single buildings need besides: a file for each module of the old art that asks for it, by its name."""
MENDED: dict[str, Callable[[str, list[Part]], list[Part]]] = {}
"""What puts a building's faces right once they are in order, by the building's name."""


def mends(*names: str) -> Callable:
    """Marks what is given a building's name and its faces, once they are in order, and gives them back put right."""

    def mark(mend: Callable) -> Callable:
        for name in names:
            MENDED[name] = mend
        return mend

    return mark


STANDS: dict[str, float] = {}
"""How far round a building is turned as a whole, in degrees, where it is laid out along the sides of its cell."""


def stands(*names: str, turned: float) -> None:
    """Has buildings stand turned so far against the clock, once their faces are in order."""
    STANDS.update(dict.fromkeys(names, turned))


TURNS_ON_MAP: set[str] = set()
"""Models made as solids all round, of which nothing is left out for being unseen, as the map stands them whichever way it needs,
such as quays."""


def catch_all() -> None:
    sys.modules.setdefault("old_art", sys.modules[__name__])
    for path in sorted(OWN.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"old_{path.stem}", path)
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
    modules = []
    for info in pkgutil.iter_modules(art.__path__):
        modules.append(importlib.import_module(f"{art.__name__}.{info.name}"))
    homes.Frame.at = frame_at
    first = {
        Painter: Recorder,
        painter.turned_about: turned_about,
        painter.along_hex: _along_hex,
        lit_scene.lit: _lit,
        lit_scene.drawn: _not_painted,
        arms_and_rails._seen_through: _seen_through,
    }
    for module in modules:
        for name, value in list(vars(module).items()):
            if not callable(value) or getattr(value, "__hash__", None) is None:
                continue
            if value in first:
                setattr(module, name, first[value])
            elif value in CAUGHT:
                setattr(module, name, CAUGHT[value])
        _turned_hexagons(module)
    undo_light(modules)
    built.draw_model = _model_drawn(built.draw_model)


SCENES: list[tuple[lit_scene.Scene, float, bool]] = []
"""The lit scenes a building is drawn as: each with how far against the clock it stands turned here, and whether it is mirrored."""


def _lit(scene: lit_scene.Scene, heading: float, mirrored: bool = False) -> None:
    SCENES.append((scene, 45.0 - heading, mirrored))


def _not_painted(lighting: None, part: object, stand: tuple[int, int] = (0, 0)) -> painter.Sprite:
    """What stands in for a scene's picture, which nobody needs once the scene itself is caught."""
    return painter.Sprite(Image.new("RGBA", (4, 4), (90, 90, 90, 255)), (2, 2))


def _model_drawn(original: Callable) -> Callable:
    @wraps(original)
    def drawn(model, *args: object, **kwargs: object) -> object:
        for face in model.faces:
            if face.drawn(True):
                at = [tuple(c * lit_scene.CELL_METRES for c in q) for q in face.corners]
                note("poly", at=at, known=True, rgb=rgb(face.color), fine=face.fine)
        return original(model, *args, **kwargs)

    return drawn


# Setting what was caught in order ------------------------------------------------------------------

DOT = 0.07
"""How big the smallest thing showed in the old picture, whose pixels were that wide in metres: a petal, a bar in a window."""
THIN = 0.075
"""A bar thinner than this, or a blot smaller, shows only up close."""
OFF = 0.006
"""How far one thing laid on another stands off it, in metres."""
LOW = 0.35
"""Up to how high, in metres, what lies on the ground reaches, as a track or a puddle."""


class Part:
    """One flat face of what was caught: its corners in metres, the way it faces and what it is painted and covered with."""

    __slots__ = ("at", "fine", "finish", "n", "rgb", "soft", "uv")

    def __init__(self, at, rgb, finish="matte", fine=False, soft=False, uv=None, out=None) -> None:
        self.at = np.asarray(at, dtype=float)
        n = newell(self.at)
        if out is not None and n @ np.asarray(out, dtype=float) < 0:
            self.at, n = self.at[::-1], -n
            uv = None if uv is None else uv[::-1]
        self.n, self.rgb, self.finish, self.fine, self.soft, self.uv = (
            n,
            rgb,
            finish,
            fine,
            soft,
            uv,
        )

    def turn(self, degrees: float) -> None:
        self.at = np.array([(*turned(x, y, degrees), z) for x, y, z in self.at])
        self.n = np.array([*turned(self.n[0], self.n[1], degrees), self.n[2]])


def newell(points: np.ndarray) -> np.ndarray:
    a, b = points, np.roll(points, -1, axis=0)
    n = np.array(
        [
            ((a[:, 1] - b[:, 1]) * (a[:, 2] + b[:, 2])).sum(),
            ((a[:, 2] - b[:, 2]) * (a[:, 0] + b[:, 0])).sum(),
            ((a[:, 0] - b[:, 0]) * (a[:, 1] + b[:, 1])).sum(),
        ]
    )
    return n / (np.linalg.norm(n) or 1.0)


def bends_in(at: np.ndarray, n: np.ndarray) -> bool:
    """Whether an outline is not convex."""
    if len(at) < 4:
        return False
    side = np.roll(at, -1, axis=0) - at
    turns = np.cross(side, np.roll(side, -1, axis=0)) @ n
    return bool(turns.min() < -1e-5 * max(1e-9, np.abs(turns).max()) and turns.min() < -1e-7)


def in_pieces(part: Part) -> list[Part]:
    """A flat face in triangles if its outline bends inwards, cut ear by ear."""
    if not bends_in(part.at, part.n):
        return [part]
    ref = np.array([0.0, 0.0, 1.0]) if abs(part.n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    a = np.cross(ref, part.n)
    a /= np.linalg.norm(a)
    flat = np.c_[part.at @ a, part.at @ np.cross(part.n, a)]
    left = list(range(len(flat)))
    found = []

    def turn(i: int, j: int, k: int) -> float:
        p, q, r = flat[i], flat[j], flat[k]
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    while len(left) > 3:
        best = None
        for m in range(len(left)):
            i, j, k = left[m - 1], left[m], left[(m + 1) % len(left)]
            area = turn(i, j, k)
            if area <= 1e-12:
                continue
            others = [
                q
                for q in left
                if q not in (i, j, k)
                and min(np.abs(flat[q] - flat[c]).sum() for c in (i, j, k)) > 1e-7
            ]
            if any(min(turn(i, j, q), turn(j, k, q), turn(k, i, q)) > -1e-12 for q in others):
                continue
            size = area / (
                1e-9
                + max(
                    math.dist(flat[i], flat[j]),
                    math.dist(flat[j], flat[k]),
                    math.dist(flat[k], flat[i]),
                )
                ** 2
            )
            if best is None or size > best[0]:
                best = size, m, (i, j, k)
        if best is None:
            break
        _, m, ear = best
        found.append(ear)
        left.pop(m)
    if len(left) == 3:
        found.append(tuple(left))
    uv = None if part.uv is None else np.asarray(part.uv)
    return [
        Part(
            part.at[list(ear)],
            part.rgb,
            part.finish,
            part.fine,
            part.soft,
            None if uv is None else uv[list(ear)],
            part.n,
        )
        for ear in found
        if turn(*ear) > 1e-9
    ]


def hexahedron(low: np.ndarray, high: np.ndarray, colour, top, **how) -> list[Part]:
    """A block between two outlines, one over the other, corner by corner."""
    middle = np.concatenate([low, high]).mean(axis=0)
    found = [Part(high, top or colour, out=high.mean(axis=0) - middle, **how)]
    for k in range(len(low)):
        j = (k + 1) % len(low)
        side = np.array([low[k], low[j], high[j], high[k]])
        found.append(Part(side, colour, out=side.mean(axis=0) - middle, **how))
    return found


def round_body(
    rings: list[tuple[np.ndarray, float]], axis: np.ndarray, colour, cap, sides: int, fine=False
) -> list[Part]:
    """A round body along `axis` through rings, each a middle and a radius."""
    ref = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(axis, ref)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    turns = np.linspace(0, 2 * math.pi, sides + 1)[:-1] + math.pi / sides
    rim = np.cos(turns)[:, None] * e1 + np.sin(turns)[:, None] * e2
    loops = [at + r * rim for at, r in rings]
    found = []
    for (a, ra), (b, rb), la, lb in zip(rings, rings[1:], loops, loops[1:], strict=False):
        middle = (a + b) / 2
        for k in range(sides):
            j = (k + 1) % sides
            quad = [la[k], la[j], lb[j], lb[k]]
            if rb < 1e-6:
                quad = quad[:3]
            elif ra < 1e-6:
                quad = [la[k], lb[j], lb[k]]
            quad = np.array(quad)
            found.append(Part(quad, colour, soft=True, fine=fine, out=quad.mean(axis=0) - middle))
    if rings[-1][1] > 1e-6:
        found.append(Part(loops[-1], cap or colour, fine=fine, out=axis))
    if rings[0][1] > 1e-6 and axis @ TOWARDS < 0:
        found.append(Part(loops[0], cap or colour, fine=fine, out=-axis))
    return found


def ball(at: np.ndarray, r: float, rise: float, colour, fine: bool) -> list[Part]:
    """A round blot: a ball as wide and as tall as it shows, or a patch on the ground if that is how flat it looks."""
    tall = rise * rise - r * r / 2
    if tall <= (0.12 * r) ** 2:
        n = 14 if r > 0.5 else 8
        ring = [
            at + r * np.array([math.cos(t), math.sin(t), 0.0])
            for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]
        ]
        return [Part(ring, colour, fine=fine, out=(0, 0, 1))]
    up = math.sqrt(tall)
    sides, rows = (10, 6) if r > 0.45 else (8, 4) if r > 0.27 else (6, 3) if r > 0.14 else (5, 3)
    rings = []
    for k in range(rows + 1):
        t = -math.pi / 2 + math.pi * k / rows
        rings.append((at + np.array([0.0, 0.0, up * math.sin(t)]), max(0.0, r * math.cos(t))))
    found = round_body(rings, np.array([0.0, 0.0, 1.0]), colour, None, sides, fine)
    return [f for f in found if f.n @ TOWARDS > -0.35]


def bar(a: np.ndarray, b: np.ndarray, wide: float, colour) -> list[Part]:
    """A bar as thick as it is drawn: two sides of a thin one, all round a thick one."""
    along = b - a
    long = np.linalg.norm(along)
    if long < 1e-6:
        return []
    along /= long
    r = 0.4 * wide
    if wide > 0.2:
        rings = [(a, r), (b, r)]
        return round_body(rings, along, colour, None, 8 if wide > 0.45 else 6)
    side = np.cross(along, TOWARDS)
    if np.linalg.norm(side) < 1e-6:
        return []
    side *= r / np.linalg.norm(side)
    near = TOWARDS - (TOWARDS @ along) * along
    near *= r / np.linalg.norm(near)
    fine = wide < THIN
    return [
        Part([a - side, b - side, b + near, a + near], colour, fine=fine, out=near - side),
        Part([a + near, b + near, b + side, a + side], colour, fine=fine, out=near + side),
    ]


def bricky(rgb_: Sequence[float]) -> bool:
    """Whether a wall is the red or brown of bricks, neither painted red nor timber."""
    r, g, b = rgb_
    return 118 < r < 205 and 1.55 < r / max(1, g) < 2.7 and 1.05 < g / max(1, b) < 1.75


def roofing(rgb_: Sequence[float]) -> str:
    """What a pitched roof is covered with, by its colour: red ones with tiles, the rest with slates."""
    r, _, b = rgb_
    return "tiles" if r > 1.45 * b and r > 90 else "slates"


TAKES_MADE = True
"""Whether `note("made", parts=...)` takes faces ready made; the kits in `old/` ask."""


def _level(at: np.ndarray) -> np.ndarray:
    """An outline as it is, or brought level across the view if it reaches far along it and hardly any way across: nobody ever
    saw that far end in the old picture, and it stands where it does by mistake."""
    deep = at @ TOWARDS
    across = np.linalg.norm(np.ptp(at - deep[:, None] * TOWARDS, axis=0))
    if np.ptp(deep) < max(8.0, 8.0 * across):
        return at
    return at + (np.median(deep) - deep)[:, None] * TOWARDS


def parts_of(op: dict) -> list[Part]:
    kind, colour = op["op"], op.get("rgb")
    if kind == "made":
        return [Part(q.at.copy(), q.rgb, q.finish, q.fine, q.soft, q.uv, q.n) for q in op["parts"]]
    if kind == "poly":
        at = _level(np.array(op["at"], dtype=float))
        n = newell(at)
        size = np.linalg.norm(np.ptp(at, axis=0))
        fine = op.get("fine", False) or size < 0.16
        finish = op.get("finish") or (roofing(colour) if op.get("roof") else "matte")
        return in_pieces(
            Part(at, colour, finish, fine=fine, out=TOWARDS if n @ TOWARDS < 0 else None)
        )
    if kind == "box":
        low = np.array(op["foot"])
        high = low + np.array([0.0, 0.0, op["high"]])
        found = hexahedron(low, high, colour, op["top"])
        found = found if op["top"] is not None else found[1:]
        for part in found:
            if (
                part.rgb == colour
                and abs(part.n[2]) < 0.1
                and _area(part.at) > 9.0
                and bricky(colour)
            ):
                part.finish = "brick"
        return found
    if kind == "block":
        at = np.array(op["at"])
        return hexahedron(at[:4], at[4:], colour, op["top"])
    if kind == "bar":
        return bar(np.array(op["a"]), np.array(op["b"]), op["wide"] + 0.4 * DOT, colour)
    if kind == "strip":
        at = np.array(op["at"])
        if np.ptp(at, axis=0).max() > 40.0:
            # on a wall seen edgewise, where nobody ever saw it
            return []
        return [Part(at, colour, fine=op["wide"] < THIN, out=op["n"])]
    if kind == "ball":
        grown = 1.0 + DOT / (2.0 * op["r"] + 1e-6)
        return ball(np.array(op["at"]), op["r"] * grown, op["rise"] * grown, colour, op["r"] < THIN)
    if kind == "tube":
        a, b = np.array(op["a"]), np.array(op["b"])
        axis = b - a
        axis /= np.linalg.norm(axis) or 1.0
        big = max(op["r"], op["r1"])
        sides = max(5, min(28, round(8 + 6 * big))) if big > 0.12 else 5
        return round_body(
            [(a, op["r"]), (b, op["r1"])], axis, colour, op["cap"], sides, big < THIN / 2
        )
    if kind == "lathe":
        foot = np.array(op["at"])
        rings = [(foot + np.array([0.0, 0.0, h]), max(0.0, r)) for h, r in op["profile"]]
        big = max(r for _, r in rings)
        return round_body(
            rings, np.array([0.0, 0.0, 1.0]), colour, op["cap"], max(8, min(32, round(9 + 5 * big)))
        )
    return []


DOTS = 12.0
"""How many spots to a metre the picture is looked at in."""
ACROSS = np.array([1.0, 1.0, 0.0]) / math.sqrt(2.0)
UP = np.cross(TOWARDS, ACROSS)
UP = UP if UP[2] > 0 else -UP
GROUND = np.zeros(3)
ACROSS_VIEW = np.array([1.0, -1.0, 0.0]) / math.sqrt(2.0)
"""The way an upright face looks that stands square to the view."""
UP_TO_GROUND = UP - TOWARDS * UP[2] / TOWARDS[2]
"""How a spot of the ground moves for each metre up the picture."""
RIGID = 15.0
"""Up to what size, in metres, what one call draws is one thing, which moves as a whole."""


class Depths:
    """How near the viewer what is drawn so far stands over a part of the picture, and what stood there last."""

    def __init__(self, low: np.ndarray, high: np.ndarray) -> None:
        """From `low` to `high`, in spots."""
        self.low = low
        self.near = np.full((high[1] - low[1], high[0] - low[0]), -np.inf)
        self.front = self.near.copy()
        """The same with openings as they were painted, flat on their walls."""
        self.who = np.full(self.near.shape, -1)
        self.open = np.zeros(self.near.shape, bool)

    @staticmethod
    def spots(points: np.ndarray) -> np.ndarray:
        return np.c_[points @ ACROSS, points @ UP] * DOTS

    def cover(self, points: np.ndarray) -> tuple | None:
        """What of the picture a flat face covers, and how near it stands there."""
        q = self.spots(points) - self.low
        depth = points @ TOWARDS
        x0, y0 = np.maximum(np.floor(q.min(axis=0)).astype(int), 0)
        x1, y1 = np.ceil(q.max(axis=0)).astype(int) + 1
        x1, y1 = min(self.near.shape[1], x1), min(self.near.shape[0], y1)
        if x1 <= x0 or y1 <= y0:
            return None
        mask = Image.new("1", (int(x1 - x0), int(y1 - y0)), 0)
        ImageDraw.Draw(mask).polygon(
            [(float(x - x0 - 0.5), float(y - y0 - 0.5)) for x, y in q], fill=1
        )
        rows, cols = np.nonzero(np.asarray(mask))
        if len(rows) == 0:
            rows, cols = np.array([(y1 - y0) // 2]), np.array([(x1 - x0) // 2])
        plane = np.linalg.lstsq(np.c_[q, np.ones(len(q))], depth, rcond=None)[0]
        own = plane[0] * (cols + x0 + 0.5) + plane[1] * (rows + y0 + 0.5) + plane[2]
        return (rows + y0, cols + x0), np.clip(own, depth.min(), depth.max())


class Thing:
    """What one call of a drawing drew: other things and faces, in order."""

    def __init__(self) -> None:
        self.kids: list[Thing | Drawn] = []
        self.low = np.full(3, np.inf)
        self.high = np.full(3, -np.inf)

    def grow(self, low: np.ndarray, high: np.ndarray) -> None:
        self.low, self.high = np.minimum(self.low, low), np.maximum(self.high, high)

    @property
    def rigid(self) -> bool:
        return float((self.high - self.low).max()) < RIGID


class Drawn:
    """One thing caught: its faces, how far forward it was brought and how far back an opening lies."""

    def __init__(self, number: int, op: dict) -> None:
        self.number, self.op = number, op
        self.hole = op["op"] == "hole"
        flat = op["op"] in ("tiles", "caps", "hole", "ground")
        self.first = (
            [Part(op["at"], op.get("rgb"), out=TOWARDS)] if flat and "at" in op else parts_of(op)
        )
        for more in op.get("more", ()):
            self.first += parts_of(more)
        for outline in op.get("inside", ()):
            self.first = [q for part in self.first for q in seen_inside(part, outline)]
        self.lift = 0.0
        self.back = 0.0
        points = (
            np.concatenate([p.at for p in self.first])
            if self.first
            else np.array([op.get("a", (0, 0, 0)), op.get("b", (0, 0, 0))])
        )
        self.low, self.high = points.min(axis=0), points.max(axis=0)
        self.flat = op["op"] in ("poly", "tiles", "hole", "ground", "strip") or len(self.first) == 1
        self.lies = bool(self.high[2] < LOW)
        """Whether it lies on the ground, where nothing that stands can hide behind it."""

    @property
    def opens(self) -> bool:
        """Whether it may be the dark of an opening, which what is painted on it stands inside of."""
        if self.op["op"] != "poly" or self.op.get("shut") or self.high[2] < 0.3:
            return False
        r, g, b = self.op["rgb"]
        sides = np.sort(self.high - self.low)
        upright = bool(self.first) and abs(self.first[0].n[2]) < 0.3
        return self.flat and upright and 0.3 * r + 0.59 * g + 0.11 * b < 112 and sides[1] > 0.7


def _tree(drawn: list[Drawn]) -> Thing:
    root = Thing()
    known: dict[tuple, Thing] = {(): root}
    for one in drawn:
        path = one.op["calls"]
        for k in range(len(path) + 1):
            if path[:k] not in known:
                known[path[:k]] = Thing()
                known[path[: k - 1]].kids.append(known[path[:k]])
            known[path[:k]].grow(one.low, one.high)
        known[path].kids.append(one)
    return root


def _reach(op: dict) -> float:
    """How far something may be brought forward: not at all if it stands `still`, or up to so many metres."""
    still = op.get("still")
    return math.inf if not still else 0.0 if still is True else float(still)


class Orderer:
    """Goes through all that was drawn and brings forward what has to be."""

    COPLANAR = 0.25

    def __init__(self, drawn: list[Drawn]) -> None:
        self.drawn = drawn
        self.lying = np.array([bool(one.high[2] < 2 * LOW) for one in drawn] + [True])
        """What lies on the ground, by its number, and at last the bare ground: only over that does what lies there go."""
        self.alone: dict[int, Depths | None] = {}
        """What each thing shows by itself, as nothing that is brought forward changes that."""
        self.changed = False
        self.far: list[tuple[float, int, str]] = []

    def run(self) -> None:
        points = np.concatenate([part.at for one in self.drawn for part in one.first])
        root = _tree(self.drawn)
        for _ in range(4):
            self.changed = False
            self.far = []
            for one in self.drawn:
                one.lift = 0.0
            sheet = self._sheet(points)
            rows = np.arange(sheet.near.shape[0]) + sheet.low[1] + 0.5
            level = GROUND @ TOWARDS + rows[:, None] / DOTS * (UP_TO_GROUND @ TOWARDS)
            sheet.near[:] = sheet.front[:] = np.broadcast_to(level + 0.015, sheet.near.shape)
            self.go(root, sheet)
            if not self.changed:
                break

    @staticmethod
    def _sheet(points: np.ndarray) -> Depths:
        flat = Depths.spots(points)
        return Depths(
            np.floor(flat.min(axis=0)).astype(int) - 1, np.ceil(flat.max(axis=0)).astype(int) + 2
        )

    def go(self, thing: Thing, sheet: Depths) -> None:
        for kid in thing.kids:
            inside = (
                [kid] if isinstance(kid, Drawn) else list(self.all_of(kid)) if kid.rigid else None
            )
            if inside is None:
                self.go(kid, sheet)
            elif len(inside) == 1:
                self.lay(inside, self.one(inside[0]), sheet)
            else:
                spots = [part.at for one in inside for part in one.first]
                if spots:
                    own = self._sheet(np.concatenate(spots))
                    self.go(kid, own)
                    self.lay(inside, own, sheet)

    def all_of(self, thing: Thing) -> Iterator[Drawn]:
        for kid in thing.kids:
            if isinstance(kid, Drawn):
                yield kid
            else:
                yield from self.all_of(kid)

    def one(self, one: Drawn) -> Depths | None:
        """What a single caught thing shows by itself."""
        if one.number not in self.alone:
            self.alone[one.number] = self._alone(one)
        own = self.alone[one.number]
        if own is None:
            return None
        own.near = np.full_like(own.front, -np.inf) if one.hole else own.front - one.back
        own.open = np.isfinite(own.front) & bool(one.hole or one.back)
        return own

    def _alone(self, one: Drawn) -> Depths | None:
        seen = [part.at for part in one.first if part.n @ TOWARDS > 1e-3]
        if one.op["op"] == "ball" and len(one.first) > 1:
            # a ball is as good as a disc before it
            middle, r = np.array(one.op["at"]), max(one.op["r"], 0.7 * one.op["rise"])
            turns = np.linspace(0, 2 * math.pi, 11)[:-1]
            flat = np.cos(turns)[:, None] * ACROSS * one.op["r"] + np.sin(turns)[:, None] * UP * r
            seen = [middle + TOWARDS * 0.8 * r + flat]
        if not seen:
            return None
        own = self._sheet(np.concatenate(seen))
        for at in seen:
            covered = own.cover(at)
            if covered:
                where, depth = covered
                own.front[where] = np.maximum(own.front[where], depth)
                own.who[where] = one.number
        return own

    def lay(self, things: list[Drawn], own: Depths | None, sheet: Depths) -> None:
        if own is None:
            return
        if len(things) == 1 and self._flattened(things[0], sheet):
            own = self.one(things[0])
            if own is None:
                return
        x0, y0 = np.maximum(own.low - sheet.low, 0)
        a, b = np.maximum(sheet.low - own.low, 0)
        high = min(own.near.shape[0] - b, sheet.near.shape[0] - y0)
        wide = min(own.near.shape[1] - a, sheet.near.shape[1] - x0)
        if high <= 0 or wide <= 0:
            return
        here, room = np.s_[b : b + high, a : a + wide], np.s_[y0 : y0 + high, x0 : x0 + wide]
        front, near, who, opened = own.front[here], own.near[here], own.who[here], own.open[here]
        there = sheet.near[room]
        seen = np.isfinite(front)
        both = seen & np.isfinite(there)
        if all(one.lies for one in things):
            both &= self.lying[sheet.who[room]]
        lift = 0.0
        if both.any():
            gaps = there[both] - front[both]
            total = seen.sum()
            level = gaps[(gaps > -0.12) & (gaps < self.COPLANAR)]
            if (gaps > 0.03).sum() > 0.4 * total and np.quantile(gaps, 0.8) > self.COPLANAR:
                lift = self._behind(gaps, sheet.who[room][both], things)
            elif len(things) == 1 and not things[0].flat:
                # what is round stands out by itself, unless it lies inside what is there
                if (level > 0.004).sum() > 0.5 * total:
                    lift = float(np.quantile(level, 0.9)) + OFF
            elif len(level) > 0.08 * total:
                lift = max(0.0, float(np.quantile(level, 0.97)) + OFF)
        if lift > min((_reach(one.op) for one in things), default=math.inf):
            lift = 0.0
        if lift:
            for one in things:
                one.lift += lift
            if lift > 0.4:
                self.far.append((lift, len(things), _who(things[0].op["calls"])))
        # the wall an opening lies on is gone there
        wall = opened & both & (there < front + lift + 0.35)
        there[wall] = -np.inf
        sheet.front[room][wall] = -np.inf
        sheet.who[room][wall] = -1
        sheet.open[room][opened] = True
        nearer = seen & (near + lift >= there - 1e-6)
        there[nearer] = near[nearer] + lift
        # what shows through an opening leaves its mouth where that was painted
        mouth = sheet.open[room] & ~opened & (sheet.front[room] > front + lift)
        painted = nearer & ~mouth
        sheet.front[room][painted] = front[painted] + lift
        sheet.who[room][nearer] = who[nearer]

    def _flattened(self, one: Drawn, sheet: Depths) -> bool:
        """Lays what was painted round one spot of a wall flat on it, as a clock's face or a round window, where it would stand
        across the view and half inside the wall: whether it was such."""
        op = one.op
        blot = op["op"] == "ball" and not one.flat and op["r"] >= 0.2
        across = op["op"] == "poly" and one.first and one.first[0].n @ ACROSS_VIEW > 0.999
        if not (blot or across):
            return False
        at = np.array(op["at"], dtype=float)
        middle = at if blot else (at.min(axis=0) + at.max(axis=0)) / 2
        col, row = np.floor(Depths.spots(middle[None])[0] - sheet.low).astype(int)
        if not (0 <= row < sheet.near.shape[0] and 0 <= col < sheet.near.shape[1]):
            return False
        who = int(sheet.who[row, col])
        if who < 0 or abs(sheet.near[row, col] - middle @ TOWARDS) > 0.2:
            return False
        walls = [
            part.n
            for part in self.drawn[who].first
            if abs(part.n[2]) < 0.3
            and part.n @ TOWARDS > 0
            and abs((middle - part.at[0]) @ part.n) < 0.25
        ]
        if not walls:
            return False
        n = walls[0]
        if n @ ACROSS_VIEW > 0.999:
            return False
        along = np.array([-n[1], n[0], 0.0]) / math.hypot(n[0], n[1])
        if abs(along @ ACROSS) < 0.3:
            return False
        if blot:
            wide = op["r"] * ROUND
            high = math.sqrt(max((0.35 * wide) ** 2, op["rise"] ** 2 - wide**2 / 4))
            turns = np.linspace(0, 2 * math.pi, 21 if wide > 0.5 else 13)[:-1]
            spots = [(wide * math.cos(t), high * math.sin(t)) for t in turns]
        else:
            flat = np.c_[(at - middle) @ ACROSS, (at - middle) @ UP]
            spots = [
                (x / (along @ ACROSS), (y - x / (along @ ACROSS) * (along @ UP)) / UP[2])
                for x, y in flat
            ]
        ring = [middle + along * s + (0.0, 0.0, z) for s, z in spots]
        fine = max(abs(c) for q in spots for c in q) < 0.12
        one.first = in_pieces(Part(ring, op["rgb"], op.get("finish") or "matte", fine=fine, out=n))
        one.flat, one.op = True, op | {"op": "poly", "at": ring}
        self.alone.pop(one.number, None)
        return True

    def _behind(self, gaps: np.ndarray, names: np.ndarray, things: list[Drawn]) -> float:
        """What to do about a thing drawn over what stands before it: it shows through an opening, or comes forward."""
        deep = float(np.quantile(gaps, 0.96))
        hidden = names[gaps > 0.03]
        found, counts = np.unique(hidden[hidden >= 0], return_counts=True)
        if len(found):
            cover = self.drawn[int(found[counts.argmax()])]
            if counts.max() > 0.6 * len(hidden) and cover.opens and deep < 14.0:
                if deep + 0.12 > cover.back + 0.02:
                    if LOUD[0]:
                        size = cover.high - cover.low
                        print(
                            "      opening",
                            _who(cover.op["calls"]),
                            cover.op["rgb"],
                            np.round(size, 1),
                            f"back {deep:.1f} for",
                            _who(things[0].op["calls"]),
                            things[0].op["op"],
                            np.round(things[0].high - things[0].low, 1),
                        )
                    cover.back = deep + 0.12
                    self.changed = True
                return 0.0
            if LOUD[0] and deep > 0.4:
                print(
                    "     ",
                    _who(things[0].op["calls"]),
                    things[0].op["op"],
                    f"{deep:.1f} behind",
                    _who(cover.op["calls"]),
                    cover.op["op"],
                )
        return deep + OFF


LOUD = [bool(os.environ.get("LOUD"))]


def _runs(ops: list[dict]) -> list[dict]:
    """The same with bars drawn one after another in one paint, such as a line's lengths, as one thing."""
    found: list[dict] = []
    for op in ops:
        last = found[-1] if found else None
        same = op["op"] in ("bar", "strip") and last and last["op"] == op["op"]
        same = same and [id(o) for o in last.get("inside", ())] == [
            id(o) for o in op.get("inside", ())
        ]
        if same and all(last[k] == op[k] for k in ("calls", "rgb", "wide")):
            last.setdefault("more", []).append(op)
            continue
        found.append(op)
    return found


def in_order(ops: list[dict], round_: float = 0.0) -> tuple[list[Part], list[dict]]:
    """Every face in its place, and what is laid tile by tile, each brought forward as far as what was drawn before it asks, once
    all of it is turned so far round against the clock."""
    drawn = [Drawn(k, op) for k, op in enumerate(_runs(ops))]
    _set_back(drawn)
    order = Orderer(drawn)
    order.run()
    unseen = _poking_out(drawn)
    drawn = [one for one in drawn if one.number not in unseen]
    if round_:
        for part in (part for one in drawn for part in one.first):
            part.turn(round_)
    made: list[Part] = []
    laid: list[dict] = []
    opened = 0
    for one in drawn:
        move = TOWARDS * (one.lift - one.back)
        if one.hole or one.back:
            opened += 1
            for piece in one.first:
                made = cut_open(made, piece.at + TOWARDS * one.lift)
        if one.hole:
            continue
        if one.op["op"] == "tiles":
            if one.first and one.first[0].n @ TOWARDS > 0:
                laid.append(_told(one.op) | {"at": (one.first[0].at + move).tolist()})
            continue
        if one.op["op"] == "caps":
            laid.append(_turned_about(_told(one.op), round_))
            continue
        if one.op["op"] == "ground":
            continue
        for part in one.first:
            part.at = part.at + move
            made.append(part)
    most: dict[str, list[float]] = {}
    for lift, _many, who in order.far:
        most.setdefault(who, []).append(lift)
    ranked = sorted(most.items(), key=lambda kv: -len(kv[1]))
    print(
        "   openings",
        opened,
        "moved far",
        len(order.far),
        "; ".join(f"{who} {len(v)}x {max(v):.1f}" for who, v in ranked[:7]),
    )
    return made, laid


def _set_back(drawn: list[Drawn]) -> None:
    """Sets the dark that is painted over an opening before anything is drawn inside of it back behind all of that."""
    for k, one in enumerate(drawn):
        if not one.hole:
            continue
        mouth = np.array(one.op["at"])
        level, n = mouth[0], newell(mouth)
        for plate in drawn[max(0, k - 4) : k]:
            at = plate.op.get("at")
            if plate.op["op"] != "poly" or len(at) != len(mouth) or np.abs(at - mouth).max() > 0.05:
                continue
            deep = [0.6]
            for other in drawn[k + 1 :]:
                outlines = other.op.get("inside", ())
                if any(o.shape == mouth.shape and np.allclose(o, mouth) for o in outlines):
                    deep += [((level - p.at) @ n / (n @ TOWARDS)).max() for p in other.first]
                elif deep[1:]:
                    break
            plate.back = max(deep) + 0.12


def _turned_about(op: dict, degrees: float) -> dict:
    """What was caught, turned so far round against the clock."""
    found = dict(op)
    for where in ("at", "a", "b"):
        if where in op and degrees:
            spots = np.atleast_2d(op[where]).tolist()
            spots = [(*turned(x, y, degrees), z) for x, y, z in spots]
            found[where] = spots if where == "at" else spots[0]
    return found


def _told(op: dict) -> dict:
    """What of something caught `build_old.py` needs to know."""
    return {k: v for k, v in op.items() if k not in ("calls", "inside")}


def _poking_out(drawn: list[Drawn]) -> set[int]:
    """The things the old picture hid behind what it drew later that would show all the same, as a moulding through the eaves
    over it, by their numbers."""
    faces = [
        (one.number, part.at + TOWARDS * (one.lift - one.back))
        for one in drawn
        if not one.hole
        for part in one.first
        if part.n @ TOWARDS > 1e-3
    ]
    if not faces:
        return set()
    sheet = Orderer._sheet(np.concatenate([at for _, at in faces]))
    painted = sheet.who.copy()
    for number, at in faces:
        covered = sheet.cover(at)
        if covered is None:
            continue
        where, depth = covered
        painted[where] = number
        nearer = depth >= sheet.near[where] - 1e-6
        rows, cols = where
        sheet.near[rows[nearer], cols[nearer]] = depth[nearer]
        sheet.who[rows[nearer], cols[nearer]] = number
    most = len(drawn) + 1
    was = np.bincount(painted[painted >= 0], minlength=most)
    now = np.bincount(sheet.who[sheet.who >= 0], minlength=most)
    if LOUD[0]:
        for one in drawn:
            k = one.number
            if was[k] > 40 and now[k] < 0.5 * was[k]:
                print(
                    "      hidden",
                    _who(one.op["calls"]),
                    one.op["op"],
                    one.op.get("rgb"),
                    was[k],
                    "->",
                    now[k],
                )
    return {
        one.number
        for one in drawn
        if now[one.number] > 6 and was[one.number] < 0.03 * now[one.number]
    }


def _who(calls: tuple[int, ...]) -> str:
    return ">".join(KEPT[c].f_code.co_name for c in calls[1:][-3:])


def cut_open(faces: list[Part], outline: np.ndarray) -> list[Part]:
    """The faces with an opening cut through those that lie in its plane or close to it."""
    n = newell(outline)
    level = outline.mean(axis=0) @ n
    found = []
    for face in faces:
        if (
            abs(abs(face.n @ n) - 1.0) > 0.02
            or np.abs(face.at @ n - level).max() > 0.4
            or len(face.at) < 3
        ):
            found.append(face)
            continue
        found += outside(face, outline, n)
    return found


def outside(face: Part, outline: np.ndarray, n: np.ndarray) -> list[Part]:
    """What of a flat convex face lies outside a convex outline."""
    left = face.at
    middle = outline.mean(axis=0)
    pieces = []
    for a, b in zip(outline, np.roll(outline, -1, axis=0), strict=True):
        side = np.cross(n, b - a)
        if np.linalg.norm(side) < 1e-9:
            continue
        side = side / np.linalg.norm(side)
        if (middle - a) @ side > 0:
            side = -side
        beyond, left = halves(left, a, side)
        if len(beyond) > 2:
            pieces.append(beyond)
        if len(left) < 3:
            return (
                [face]
                if not pieces
                or len(pieces) == 1
                and len(pieces[0]) == len(face.at)
                and np.allclose(pieces[0], face.at)
                else [_like(face, p) for p in pieces]
            )
    return [_like(face, p) for p in pieces]


def halves(points: np.ndarray, a: np.ndarray, side: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """What of a face lies on the side of a line through `a` that `side` points to, and the rest."""
    off = (points - a) @ side
    out, back = [], []
    for k in range(len(points)):
        p, q, d, e = points[k], points[(k + 1) % len(points)], off[k], off[(k + 1) % len(points)]
        if d >= -1e-7:
            out.append(p)
        if d <= 1e-7:
            back.append(p)
        if d * e < -1e-14 and min(abs(d), abs(e)) > 1e-7:
            meet = p + (q - p) * d / (d - e)
            out.append(meet)
            back.append(meet)
    flat = np.abs(off).max()
    out = np.array(out) if len(out) > 2 and max(off) > 1e-4 else np.empty((0, 3))
    back = np.array(back) if len(back) > 2 and min(off) < -1e-4 or flat < 1e-4 else np.empty((0, 3))
    return out, back


def seen_inside(face: Part, outline: np.ndarray) -> list[Part]:
    """What of a flat convex face shows inside a convex outline that stands anywhere before or behind it."""
    middle = outline.mean(axis=0)
    left = face.at
    for a, b in zip(outline, np.roll(outline, -1, axis=0), strict=True):
        side = np.cross(TOWARDS, b - a)
        long = np.linalg.norm(side)
        if long < 1e-6:
            continue
        side /= long if (middle - a) @ side > 0 else -long
        left, _ = halves(left, a, side)
        if len(left) < 3:
            return []
    return [face if left is face.at else _like(face, left)]


def _like(face: Part, points: np.ndarray) -> Part:
    return Part(points, face.rgb, face.finish, face.fine, face.soft, out=face.n)


# Drawings that were built as a lit scene -----------------------------------------------------------

UNSEEN, SHADELESS, THIN_LINE, CLEAR = (
    lit_scene.UNSEEN,
    lit_scene.SHADELESS,
    lit_scene.THIN,
    lit_scene.CLEAR,
)
LYING = lit_scene.LYING

type Laid = tuple[str, Callable[[float, float], tuple[float, float]]]
"""What a stuff is covered with, and how many metres its picture takes along and up, by what the paint says of it."""

STUFFS: dict[str, Laid] = {
    "BRICK": ("brick", lambda w, h: (4.0, 4.0)),
    "TILES": ("pantiles", lambda w, h: (12 * 0.34, 10 * 0.42)),
    "SLATES": ("slates", lambda w, h: (10 * 0.46, 14 * 0.36)),
    "SHINGLES": ("shingles", lambda w, h: (14 * 0.30, 10 * 0.44)),
    "BOARDS": ("boards", lambda w, h: (16 * (w or 0.30), 4.0)),
    "PAINTED": ("boards", lambda w, h: (16 * (w or 0.28), 4.0)),
    "PLANKS": ("planks", lambda w, h: (4.2, 16 * (w or 0.32))),
    "CLAPBOARD": ("clapboard", lambda w, h: (5.0, 16 * (w or 0.26))),
    "ASHLAR": ("ashlar", lambda w, h: (4 * 1.35, 8 * 0.55)),
    "QUAY": ("ashlar", lambda w, h: (4 * 1.35, 8 * 0.55)),
    "RUBBLE": ("rubble", lambda w, h: (4.0, 4.0)),
    "CONCRETE": ("concrete", lambda w, h: (2 * (w or 5.0), 2 * (w or 5.0))),
    "RIBBED": ("ribbed", lambda w, h: (20 * (w or 0.42), 3.2)),
    "CONTAINER": ("ribbed", lambda w, h: (20 * 0.56, 3.2)),
    "COPPER": ("seams", lambda w, h: (7 * 0.6, 4.2)),
    "SEAMED": ("seams", lambda w, h: (7 * (w or 0.62), 4.2)),
    "LEAVES": ("leaves", lambda w, h: (4.0, 4.0)),
    "FLOWERS": ("leaves", lambda w, h: (3.0, 3.0)),
    "HAY": ("leaves", lambda w, h: (2.6, 4.0)),
    "COAL": ("coal", lambda w, h: (4.0, 4.0)),
    "SETTS": ("setts", lambda w, h: (6.0, 6.0)),
    "ASPHALT": ("asphalt", lambda w, h: (8.0, 8.0)),
    "EARTH": ("earth", lambda w, h: (8.0, 8.0)),
    "GRAVEL": ("gravel", lambda w, h: (6.0, 6.0)),
    "YARD": ("cinders", lambda w, h: (6.0, 6.0)),
}
FLAT = {"MIRROR": "paint", "POOL": "glass", "WATER": "glass", "PANE": "pane"}
GLASS_RGB = (52, 66, 84)
SHINING: set[tuple[int, int, int]] = set()
"""The colours a lit scene paints what gives light of its own."""


def scene_parts(scene: lit_scene.Scene, degrees: float = 0.0, mirrored: bool = False) -> list[Part]:
    """A lit scene's faces, its x along u and its y back from the viewer before all is turned so many degrees against the clock,
    each covered with what it is made of."""
    c, n, back = (
        math.cos(math.radians(degrees)),
        math.sin(math.radians(degrees)),
        1.0 if mirrored else -1.0,
    )
    turn = np.array([[c, n, 0.0], [-n * back, c * back, 0.0], [0.0, 0.0, 1.0]])
    found: list[Part] = []
    start = 0
    for i, count in enumerate(scene.counts):
        at = np.array(scene.corners[start : start + count]) @ turn
        start += count
        flags, paint = scene.flags[i], scene.paints[i]
        if flags & UNSEEN:
            continue
        out = np.array(scene.normals[i]) @ turn
        if not scene.sided[i] and out @ TOWARDS < 0:
            out = -out
        along, up = np.array(scene.along[i]) @ turn, np.array(scene.up[i]) @ turn
        origin = np.array(scene.origins[i]) @ turn
        s, t = (at - origin) @ along, (at - origin) @ up
        found += _covered(at, out, s, t, scene.sizes[i], paint, flags, (origin, along, up))
    for a, b, wide, paint in scene._strips:
        found += bar(np.array(a) @ turn, np.array(b) @ turn, wide * 1.2, paint.colour)
    return found


def _covered(at, out, s, t, size, paint, flags, frame) -> list[Part]:
    stuff, rgb_ = paint.stuff.name, paint.colour
    small = np.linalg.norm(np.ptp(at, axis=0)) < 0.2 or bool(flags & THIN_LINE) and min(size) < THIN
    how = {"fine": small, "out": out}
    if flags & CLEAR:
        return [Part(at, (190, 208, 218), "pane", **how)]
    if tuple(rgb_) in SHINING:
        return [Part(at, rgb_, "glow", **how)]
    if stuff in ("WINDOW", "LATTICE", "GLAZED"):
        square = len(at) == 4
        return (_window_parts if square else _arched_parts)(at, out, size, paint, frame, small)
    if stuff in STUFFS:
        finish, spans = STUFFS[stuff]
        wide, high = spans(paint.wide, paint.high)
        if (
            flags & LYING
            or stuff in ("SETTS", "ASPHALT", "EARTH", "GRAVEL", "YARD")
            and abs(out[2]) > 0.7
        ):
            uv = np.c_[at[:, 0] / wide, at[:, 1] / high]
        else:
            uv = np.c_[s / wide, t / high]
        return [Part(at, rgb_, finish, uv=uv, **how)]
    if stuff == "MIRROR":
        rgb_ = [0.55 * c + 0.45 * d for c, d in zip(rgb_, (238, 244, 248), strict=True)]
    return [Part(at, rgb_, FLAT.get(stuff, "matte"), **how)]


def _window_parts(at, out, size, paint, frame, small) -> list[Part]:
    """A window: its frame, the glass in it and the bars between its panes, close up."""
    origin, along, up = frame
    w, h = size
    face = [Part(at, paint.colour, "matte", fine=small, out=out)]
    roof = paint.stuff.name == "GLAZED"
    edge = min(0.07, 0.16 * min(w, h))
    glass = (150, 178, 188) if roof else GLASS_RGB

    def patch(s0, s1, t0, t1, rgb_, off, finish="matte", fine=False) -> Part:
        corners = [
            origin + along * a + up * b + out * off
            for a, b in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))
        ]
        return Part(corners, rgb_, finish, fine=fine, out=out)

    if w < 0.2 or h < 0.2:
        return face
    low, high = [c * 0.86 for c in glass], [min(255, c * 1.22) for c in glass]
    middle = h * 0.55
    face.append(patch(edge, w - edge, edge, middle, low, 0.006, "glass", small))
    face.append(patch(edge, w - edge, middle, h - edge, high, 0.006, "glass", small))
    if roof:
        across, rows = (
            max(1, round(w / (paint.wide or 0.62))),
            max(1, round(h / (paint.high or 1.7))),
        )
    else:
        across, rows = max(1, round(paint.wide)), max(1, round(paint.high))
    half = 0.03 if roof else 0.026
    if across * rows > 1 and across < 90:
        for k in range(1, across):
            face.append(
                patch(
                    w * k / across - half,
                    w * k / across + half,
                    edge,
                    h - edge,
                    paint.colour,
                    0.012,
                    fine=not roof,
                )
            )
        for k in range(1, rows):
            face.append(
                patch(
                    edge,
                    w - edge,
                    h * k / rows - half,
                    h * k / rows + half,
                    paint.colour,
                    0.013,
                    fine=True,
                )
            )
    return face


def _arched_parts(at, out, size, paint, frame, small) -> list[Part]:
    """A window whose head is no straight one: the same frame, glass and bars cut to its outline."""
    _, along, up = frame
    face = [Part(at, paint.colour, "matte", fine=small, out=out)]
    s, t = at @ along, at @ up
    w, h = np.ptp(s), np.ptp(t)
    if min(w, h) < 0.2 or bends_in(at, newell(at)):
        return face
    middle = (at.max(axis=0) + at.min(axis=0)) / 2
    edge = min(0.07, 0.16 * min(w, h))
    glass = middle + (at - middle) @ np.outer(along, along) * (1 - 2 * edge / w)
    glass = glass + (at - middle) @ np.outer(up, up) * (1 - 2 * edge / h)
    roof = paint.stuff.name == "GLAZED"
    shade = (150, 178, 188) if roof else GLASS_RGB

    def between(points, way, lo, hi):
        """What of the glass lies between two levels along `way`, measured from its middle."""
        points, _ = halves(points, middle + way * lo, way)
        return halves(points, middle + way * hi, -way)[0] if len(points) > 2 else points

    def patch(points, rgb_, off, finish="matte", fine=False):
        if len(points) > 2:
            face.append(Part(points + out * off, rgb_, finish, fine=fine, out=out))

    line = h * 0.05
    patch(between(glass, up, -h, line), [c * 0.86 for c in shade], 0.006, "glass", small)
    patch(between(glass, up, line, h), [min(255, c * 1.22) for c in shade], 0.006, "glass", small)
    if roof:
        across, rows = round(w / (paint.wide or 0.62)), round(h / (paint.high or 1.7))
    else:
        across, rows = round(paint.wide), round(paint.high)
    half = 0.03 if roof else 0.026
    for k in range(1, max(1, across)):
        spot = w * (k / across - 0.5)
        patch(between(glass, along, spot - half, spot + half), paint.colour, 0.012, fine=not roof)
    for k in range(1, max(1, rows)):
        spot = h * (k / rows - 0.5)
        patch(between(glass, up, spot - half, spot + half), paint.colour, 0.013, fine=True)
    return face


def shown_only(parts: list[Part], dots: float = 18.0, coplanar: bool = False) -> list[Part]:
    """The faces that show from where the game is seen, and those big enough for their shade to be missed. With `coplanar`,
    of two that lie in one plane the later one stands off it a little."""
    spots = np.concatenate([part.at for part in parts])
    flat = np.c_[spots @ ACROSS, spots @ UP] * dots
    low, high = (
        np.floor(flat.min(axis=0)).astype(int) - 1,
        np.ceil(flat.max(axis=0)).astype(int) + 2,
    )
    sheet = Depths(low, high)
    kept = []
    for k, part in enumerate(parts):
        faces = part.n @ TOWARDS > 2e-3
        covered = _cover(sheet, part.at, dots) if faces else None
        if covered is None:
            continue
        where, own = covered
        near = sheet.near[where]
        lift = 0.0
        if coplanar:
            same = np.abs(near - own) < 0.012
            if same.mean() > 0.05:
                lift = max(0.0, float(np.quantile((near - own)[same], 0.97)) + 0.0045)
                part.at = part.at + TOWARDS * lift
        if part.finish == "pane":
            continue
        wins = own + lift > near - 1e-5
        rows, cols = where
        sheet.near[rows[wins], cols[wins]] = own[wins] + lift
        sheet.who[rows[wins], cols[wins]] = k
    seen = np.zeros(len(parts), bool)
    seen[np.unique(sheet.who[sheet.who >= 0])] = True
    for k, part in enumerate(parts):
        size = np.linalg.norm(np.ptp(part.at, axis=0))
        if (
            seen[k]
            or part.finish == "pane"
            or size > 1.2
            and _area(part.at) > 0.8
            and not part.fine
        ):
            kept.append(part)
    return kept


def _area(points: np.ndarray) -> float:
    a = points - points[0]
    return float(np.linalg.norm(np.cross(a[1:-1], a[2:]).sum(axis=0)) / 2)


def _cover(sheet: Depths, points: np.ndarray, dots: float) -> tuple | None:
    before, globals()["DOTS"] = DOTS, dots
    try:
        return sheet.cover(points)
    finally:
        globals()["DOTS"] = before


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    catch_all()
    for name in sys.argv[2:]:
        try:
            take(name, out)
        except Exception:  # noqa: BLE001
            print("FAILED", name)
            traceback.print_exc()


WHOLE = {
    sprite
    for kind, rules in BUILDING_RULES.items()
    if rules.space == CELL_SPACE and kind not in GROWN_FROM_LAND | set(PORT_KINDS)
    for sprite in (kind.name.lower(),)
}
"""The works that take a whole cell, but for farms and ports."""


def take(name: str, out: Path) -> None:
    """Takes one drawing apart into OUT/NAME.json."""
    OPS.clear()
    KEPT.clear()
    SCENES.clear()
    draw = registry.MODELS.get(name, registry.SPRITES[name])
    with painter.drawn_at(FINENESS):
        sprite = draw()
    if not SCENES:
        sprite.image.save(out / f"{name}.png")
    round_ = STANDS.get(name, 0.0)
    if SCENES:
        scene, turn, mirrored = SCENES[0]
        found = scene_parts(scene, turn + round_, mirrored)
        made, laid = found if name in TURNS_ON_MAP else shown_only(found, coplanar=True), []
    elif name in TURNS_ON_MAP:
        made, laid = [part for op in OPS for part in parts_of(op)], []
    else:
        made, laid = in_order(OPS, round_)
        made = shown_only(made)
    if name in MENDED:
        made = MENDED[name](name, made)
    ground = [_turned_about(_told(op), round_) for op in OPS if op["op"] == "ground"]
    faces = {
        "name": name,
        "lit": bool(SCENES),
        "shift": centred(made) if name in WHOLE else (0.0, 0.0),
        "faces": [
            {
                "at": np.round(part.at, 4).tolist(),
                "rgb": [round(float(c)) for c in part.rgb],
                "finish": part.finish,
                "fine": bool(part.fine),
                "soft": bool(part.soft),
                "uv": None if part.uv is None else np.round(part.uv, 4).tolist(),
            }
            for part in made
        ],
        "laid": laid,
        "ground": ground,
    }
    (out / f"{name}.json").write_text(json.dumps(faces))
    guessed = sum(not op.get("known", True) for op in OPS)
    print(
        name,
        "caught",
        len(OPS),
        "guessed",
        guessed,
        "scene",
        len(SCENES[0][0].counts) if SCENES else 0,
        "faces",
        len(made),
        flush=True,
    )


if __name__ == "__main__":
    main()
